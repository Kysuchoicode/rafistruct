"""Tools with which an assistant program reads the open model (no Qt here), and the list of all tools.

Changes are in ``editing``: an assistant can only propose them.

No number is worked out here: input and results come from the tables of ``rafistruct.gui.results``, which the interface
shows and exports, member checks from ``rafistruct.design``. A tool answers what is missing (no analysis, no check, rows left
out) in words, so that nothing missing can be taken for a zero or for a check that passes.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Sequence

from .. import APP_NAME
from ..design import NEEDS_STEEL, NOT_SUPPORTED
from ..gui.checks import find_problems
from ..gui.document import Document, natsorted
from ..gui.guide import FILE as GUIDE
from ..gui.guide import chapters
from ..gui.outline import structure_type
from ..gui.results import build_table, input_tables, result_tables
from . import editing
from .schema import check

MAX_ROWS = 200              # rows of one answer
MAX_STATIONS = 21
DIGITS = 7                  # significant digits of the numbers
OBJECT_COLUMNS = ("Node", "Frame", "Shell", "Link", "Object")
KINDS = ("node", "frame", "shell", "link")


def _plain(v):
    """Value for JSON: numbers to DIGITS significant digits, anything that is not a number, text or list as text."""
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set)):
        return [_plain(x) for x in v]
    if v is None or isinstance(v, (bool, int, str)):
        return v
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    return float(f"{x:.{DIGITS}g}") if math.isfinite(x) else str(x)


def _units(doc: Document) -> str:
    u = doc.model.units
    if u is None:
        return "not declared: do not assume any, ask the user"
    force, length = u.split("-")
    return (f"force {force}, length {length}, moment {force}*{length}, rotation rad, shell forces per {length}, "
            f"temperature {doc.model.temperature_unit}")


def _table_of(doc: Document, kind: str) -> dict:
    m = doc.model
    return {"node": m.nodes, "frame": m.frames, "shell": m.shells, "link": m.links}[kind]


# --- tools ----------------------------------------------------------------------------------
def model_overview(doc: Document) -> dict:
    m = doc.model
    out = {"name": m.name, "file": os.path.basename(doc.path) if doc.path else "not saved yet",
           "unsaved_changes": doc.dirty, "units": _units(doc), "structure_type": structure_type(m.active_dofs),
           "nodes": len(m.nodes), "supports": sum(any(n.restraint) for n in m.nodes.values()),
           "frames": len(m.frames), "shells": len(m.shells), "links": len(m.links),
           "materials": list(m.materials), "frame_sections": m.frame_sections(), "shell_sections": list(m.shell_sections),
           "load_cases": list(m.load_cases), "response_spectrum_cases": list(m.spectrum_cases),
           "combinations": [{"name": c.name, "kind": c.kind, "design_basis": c.basis} for c in m.combinations.values()],
           "groups": list(m.groups), "selected_elements": len(doc.selection)}
    if m.nodes:
        out["extent"] = {ax: [min(v), max(v)] for ax, v in zip("XYZ", zip(*(n.xyz for n in m.nodes.values())))}
    out["analysis"] = ({"run": True, "cases_with_results": doc.result_cases()} if doc.analysis is not None else
                       {"run": False, "note": "There are no results. They are deleted when the model changes."})
    out["design_check"] = ({"run": True, "code": doc.design.code, "members": len(doc.design.members)} if doc.design is not None
                           else {"run": False, "note": "No member has been checked. This does not mean that members pass."})
    out["input_tables"] = list(input_tables(doc))
    out["result_tables"] = list(result_tables(doc)) if doc.analysis is not None else []
    return out


def read_table(doc: Document, table: str, objects: Optional[Sequence[str]] = None, cases: Optional[Sequence[str]] = None,
               largest: Optional[str] = None, stations: int = 5, offset: int = 0, limit: int = 50) -> dict:
    is_input = table in input_tables(doc)
    if not is_input:
        if doc.analysis is None:
            raise ValueError(f"There is no input table '{table}', and there are no results: the analysis has not been run. "
                             f"Input tables: {', '.join(input_tables(doc))}")
        if table not in result_tables(doc):
            raise ValueError(f"There is no table '{table}'. Tables: {', '.join([*input_tables(doc), *result_tables(doc)])}")
    if not 2 <= stations <= MAX_STATIONS:
        raise ValueError(f"stations must be from 2 to {MAX_STATIONS}, got {stations}")
    if offset < 0 or not 1 <= limit <= MAX_ROWS:
        raise ValueError(f"offset must be 0 or more and limit from 1 to {MAX_ROWS}, got {offset} and {limit}")
    if cases:
        known = [*doc.model.load_cases, *doc.model.spectrum_cases, *doc.model.combinations] if is_input else doc.result_cases()
        lost = [c for c in cases if c not in known]
        if lost:
            raise ValueError(f"No {'load case' if is_input else 'results for the case'} or combination "
                             f"{', '.join(map(repr, lost))}. Known: {', '.join(known)}")
    header, rows = build_table(doc, table, cases or None, stations)
    if cases:
        if "Case" not in header:
            raise ValueError(f"The table '{table}' has no load cases: leave 'cases' out")
        rows = [r for r in rows if r[header.index("Case")] in cases]
    if objects:
        column = next((k for k, h in enumerate(header) if h in OBJECT_COLUMNS), None)
        if column is None:
            raise ValueError(f"The table '{table}' has no elements: leave 'objects' out")
        kinds = KINDS if header[column] == "Object" else (header[column].lower(),)
        lost = [o for o in objects if not any(o in _table_of(doc, k) for k in kinds)]
        if lost:
            raise ValueError(f"The model has no {' or '.join(kinds)} {', '.join(map(repr, lost))}")
        rows = [r for r in rows if r[column] in objects]
    if largest is not None:
        if largest not in header:
            raise ValueError(f"The table '{table}' has no column '{largest}'. Columns: {', '.join(header)}")
        k = header.index(largest)
        rows = [r for r in rows if isinstance(r[k], (int, float)) and not isinstance(r[k], bool)]
        rows = sorted(rows, key=lambda r: -abs(r[k]))
    shown = rows[offset:offset + limit]
    out = {"table": table, "units": _units(doc), "columns": header, "rows": _plain(shown), "total_rows": len(rows)}
    if len(shown) < len(rows):
        out["note"] = (f"Rows {offset + 1} to {offset + len(shown)} of {len(rows)}." if shown else
                       f"No rows from offset {offset}: the table has {len(rows)}.") + " The others are not in this answer."
    if largest is not None and "Station" in header:
        out["stations_note"] = (f"Values at {stations} equally spaced stations of each frame: the largest value between two "
                                "stations can be higher.")
    return out


def check_model(doc: Document) -> dict:
    """The checks before the analysis, made now, and the messages of the last run."""
    def entry(x) -> dict:
        return {"kind": x.kind, "text": x.text, "elements": [f"{k} {n}" for k, n in x.objects]}
    problems = [entry(x) for x in find_problems(doc)]
    last = [e for e in map(entry, doc.messages) if e not in problems]
    out = {"problems": problems[:MAX_ROWS], "messages_of_the_last_run": last[:MAX_ROWS],
           "case_status": dict(doc.case_status)}
    left = max(len(problems) - MAX_ROWS, 0) + max(len(last) - MAX_ROWS, 0)
    if left:
        out["note"] = f"{left} more messages are not in this answer."
    if not problems:
        out["result"] = "The checks before the analysis found nothing. They do not show that loads and supports are right."
    return out


def selection(doc: Document) -> dict:
    out = {k: natsorted(doc.selected(k)) for k in KINDS}
    n = sum(map(len, out.values()))
    return {"selected": {k: v for k, v in out.items() if v}, "total": n}


def member_check(doc: Document, frame: str) -> dict:
    if frame not in doc.model.frames:
        raise ValueError(f"The model has no frame '{frame}'")
    if doc.design is None:
        raise ValueError("The design check has not been run for the present model and results: no member is known to pass")
    member = doc.design.members.get(frame)
    if member is None:
        raise ValueError(f"Frame '{frame}' was not checked: it is not known to pass")
    out = member.to_dict()
    out["units"] = "N, mm, MPa"
    out["parameters"] = dict(doc.design.parameters)
    if member.status == NOT_SUPPORTED:
        out["note"] = ("The member is not verified: at least one check is outside what the program supports. 'ratio' is only the "
                       "largest of the checks that could be made. Do not say that the member passes.")
    elif member.status == NEEDS_STEEL:
        out["note"] = "The member is not verified: reinforcement is needed and none was given."
        out["needed"] = member.needed
    return _plain(out)


def user_guide(doc: Document, chapter: Optional[str] = None) -> dict:
    with open(GUIDE, encoding="utf-8") as fh:
        text = fh.read()
    titles = chapters(text)
    if chapter is None:
        return {"chapters": [t for _, t in titles]}
    level = next((n for n, t in titles if t == chapter), None)
    if level is None:
        raise ValueError(f"The user guide has no chapter '{chapter}'. Chapters: {'; '.join(t for _, t in titles)}")
    body = text[re.search(rf"^{'#' * level} {re.escape(chapter)}[ \t]*$", text, re.MULTILINE).start():]
    end = re.search(rf"^#{{1,{level}}} ", body[1 + level:], re.MULTILINE)       # the next heading that is not below it
    return {"chapter": chapter, "text": body[:end.start() + 1 + level].strip() if end else body.strip()}


def select_elements(doc: Document, nodes: Sequence[str] = (), frames: Sequence[str] = (), shells: Sequence[str] = (),
                    links: Sequence[str] = ()) -> dict:
    """Replace the selection of the interface. The model does not change."""
    wanted = [(k, n) for k, names in zip(KINDS, (nodes, frames, shells, links)) for n in names]
    lost = [f"{k} '{n}'" for k, n in wanted if n not in _table_of(doc, k)]
    if lost:
        raise ValueError(f"The model has no {', '.join(lost)}")
    doc.selection = set(wanted)
    doc.notify("selection")
    return selection(doc)


# --- list of the tools ----------------------------------------------------------------------
@dataclass(frozen=True)
class Tool:
    """A tool as it is described to the assistant. properties: JSON schema of each argument."""
    run: Callable[..., dict]
    description: str
    properties: Dict[str, dict]
    required: Sequence[str] = ()
    read_only: bool = True
    details: Optional[Dict[str, dict]] = None   # fuller properties for the assistant only

    @property
    def name(self) -> str:
        return self.run.__name__

    def schema(self, full: bool = False) -> dict:
        """full: with the details, as the assistant gets it."""
        return {"type": "object", "properties": self.details if full and self.details else self.properties, "required": list(self.required),
                "additionalProperties": False}


def _names(what: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": what}


_TOOLS = (
    Tool(model_overview, f"What the model open in {APP_NAME} contains, its units, whether results and member checks exist, and the "
         "names of the tables for read_table. Call it first.", {}),
    Tool(read_table, "Read a table of input or results of the open model. All forces, displacements and ratios you state must "
         "come from this tool or member_check; do not work them out yourself. Envelopes and response spectrum cases have two "
         "rows, Step Max and Min. The signs of frame forces are in the user guide, chapter 'Signs of the frame forces'.",
         {"table": {"type": "string", "description": "Name of the table, from model_overview"},
          "objects": _names("Only these nodes, frames, shells or links"),
          "cases": _names("Only these load cases or combinations"),
          "largest": {"type": "string", "description": "Column to sort by, largest absolute value first, for example M3"},
          "stations": {"type": "integer", "description": f"Stations of each frame in 'Frame forces', 2 to {MAX_STATIONS}, default 5"},
          "offset": {"type": "integer", "description": "Rows to leave out at the start, default 0"},
          "limit": {"type": "integer", "description": f"Rows of the answer, 1 to {MAX_ROWS}, default 50"}}, ("table",)),
    Tool(check_model, "Errors and warnings of the open model: the checks made before an analysis and the messages of the last "
         "run, with the elements they are about.", {}),
    Tool(selection, f"The elements that the user has selected in {APP_NAME}.", {}),
    Tool(member_check, "All design checks of one frame: status, ratios, clauses and intermediate values, in N, mm, MPa. A "
         "status 'not supported' or 'needs reinforcement' is never a pass.",
         {"frame": {"type": "string", "description": "Name of the frame"}}, ("frame",)),
    Tool(user_guide, f"The user guide of {APP_NAME}: the list of chapters, or the text of one chapter.",
         {"chapter": {"type": "string", "description": "Title of the chapter; leave out for the list"}}),
    Tool(select_elements, f"Select elements in the window of {APP_NAME} to show them to the user. Replaces the selection; the model "
         "does not change.",
         {"nodes": _names("Nodes"), "frames": _names("Frames"), "shells": _names("Shells"), "links": _names("Links")}),
    Tool(editing.propose_changes, f"Propose changes of the open model, a run of the analysis, or both. {APP_NAME} tries them on a copy "
         "and shows the user a table of what changes; nothing changes until the user presses Apply there. All numbers are in the "
         "units of the model. The answer lists the real changes and new problems: compare them with what was asked for, and propose "
         "again if they differ (a new proposal replaces one that waits). If one operation fails, nothing is proposed.",
         editing.PROPERTIES, ("title",), False, editing.tool_schema()),
    Tool(editing.proposal_status, "Whether the user has applied or discarded the last proposal.", {}),
)
TOOLS: Dict[str, Tool] = {t.name: t for t in _TOOLS}


def call(doc: Document, name: str, arguments: Optional[dict] = None) -> dict:
    """Answer of a tool. ValueError, with a text for the assistant, for a wrong name or argument or when what was asked for
    does not exist."""
    if name not in TOOLS:
        raise ValueError(f"There is no tool '{name}'. Tools: {', '.join(TOOLS)}")
    arguments = dict(arguments or {})
    check(arguments, TOOLS[name].schema(), name)
    return _plain(TOOLS[name].run(doc, **arguments))
