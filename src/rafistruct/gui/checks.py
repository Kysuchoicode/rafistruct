"""Messages about the model: checks before the analysis, warnings and errors of the analysis (no Qt here).

Every message names the elements it is about, so that the message list can select them.
"""
from __future__ import annotations

import re
import time
import warnings
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from .. import input_check
from ..analysis import AnalysisError
from ..constraints import check as check_constraint, check_all, warnings as constraint_warnings
from ..diaphragm import check as check_diaphragm
from ..model import FILE_FORMAT, Model
from ..storey_drift import open_levels
from .document import Document, Obj
from .run_details import capture

ERROR, WARNING, INFO = "error", "warning", "info"
EQUILIBRIUM = 1e-9      # largest difference of total reaction and total load, relative (CLAUDE.md, "Always check equilibrium")
_NAMED = re.compile(r"\b(node|frame|shell|link)s? (?:'([^']+)'|(\S+))", re.IGNORECASE)


@dataclass
class Message:
    kind: str  # ERROR: the analysis cannot run (or failed); WARNING; INFO
    text: str
    objects: Tuple[Obj, ...] = ()


def objects_in(text: str, model: Model) -> Tuple[Obj, ...]:
    """Elements named in a message of the program: node 'N5', frame B1, ..."""
    tables = {"node": model.nodes, "frame": model.frames, "shell": model.shells, "link": model.links}
    out = []
    for kind, quoted, plain in _NAMED.findall(text):
        name, kind = quoted or plain.strip(".,;:()"), kind.lower()
        if name in tables[kind] and (kind, name) not in out:
            out.append((kind, name))
    return tuple(out)


def find_problems(doc: Document) -> List[Message]:
    """What is wrong or doubtful in the model, errors first. One message per place."""
    m, out = doc.model, []

    def add(kind, text, *objects):
        out.append(Message(kind, text, tuple(objects)))

    if not m.frames and not m.shells and not m.links:
        add(ERROR, "The model has no frames, shells or links.")
    if not (any(any(n.restraint) or any(n.spring) or n.spring_coupled is not None for n in m.nodes.values())
            or m.line_springs or m.area_springs or any(lk.node_j is None for lk in m.links.values())):
        add(ERROR, "No node has a restraint (support) assigned.")
    if not m.load_cases:
        add(ERROR, "No load cases defined.")
    for text, objects in input_check.problems(m):
        add(ERROR, f"{text}.", *objects)
    for f in m.diaphragms.values():
        try:
            check_diaphragm(m, f)
        except ValueError as exc:
            add(ERROR, f"{exc}.", *(("node", n) for n in f.nodes if n in m.nodes))
    for c in m.constraints.values():
        try:
            check_constraint(m, c)
        except ValueError as exc:
            add(ERROR, f"{exc}.", *(("node", n) for n in c.nodes))
    if m.constraints and not blocking(out):
        try:
            check_all(m)
        except ValueError as exc:
            add(ERROR, f"{exc}.", *objects_in(str(exc), m))
    for text, nodes in constraint_warnings(m):
        add(WARNING, f"{text}.", *(("node", n) for n in nodes))
    for kind, names in m.repeated_elements():
        listed = ", ".join(names[:10]) + (" ..." if len(names) > 10 else "")
        add(WARNING, f"{len(names)} {kind}s are drawn on the same nodes: {listed}. Their stiffness, weight and loads count "
                     f"{len(names)} times.", *((kind, n) for n in names))
    for a, b in m.nodes_at_one_place():
        add(WARNING, f"Nodes {a} and {b} are at the same place but are not connected: no force passes between them.",
            ("node", a), ("node", b))
    for n in doc.orphan_nodes():
        add(WARNING, f"Node {n} is not connected to any element. It is deleted when the analysis runs.", ("node", n))
    for n, f in doc.unconnected_nodes():
        add(WARNING, f"Node {n} lies on frame {f} but is not connected to it: no force passes. "
                     "Run Analysis offers to connect it.", ("node", n), ("frame", f))
    for n, s in m.nodes_on_shell_edges():
        add(WARNING, f"Node {n} lies on an edge of shell {s} but is not connected to it. Mesh the shell so that the "
                     "nodes meet.", ("node", n), ("shell", s))
    for f, e in doc.pinned_wall_ends():
        add(WARNING, f"End {e} of frame {f} is almost pinned to a wall in its plane: almost no moment passes. "
                     "Run Analysis offers to connect it.", ("frame", f))
    out += _storey_messages(m)
    return out


def _storey_messages(m: Model) -> List[Message]:
    """Levels without a rigid floor in a model with a horizontal earthquake: the storey drift tables cannot check them."""
    if not any(d in c.spectra for c in m.spectrum_cases.values() for d in ("X", "Y")):
        return []
    what = "the storey drifts and the P-Delta sensitivity (TCVN 9386-1:2025 4.4)"
    if not m.diaphragms:
        return [Message(WARNING, f"The model has a response spectrum case but no rigid floors: {what} are not checked. "
                                 "Assign > Joint > Joint Constraints.")]
    levels = open_levels(m)
    if not levels:
        return []
    heights = [f"{z:g}" for z in dict.fromkeys(x.z for x in levels)]
    listed = ", ".join(heights[:10]) + (f" and {len(heights) - 10} more" if len(heights) > 10 else "")
    return [Message(WARNING, f"No rigid floor at Z = {listed}: {what} are not checked there. "
                             "Assign > Joint > Joint Constraints, if there is a floor.",
                    tuple(("node", n) for x in levels for n in x.nodes))]


def _bends(m: Model, f) -> bool:
    """False for a bar with hinges at both ends (M2, M3) and no loads on it other than its weight."""
    loaded = any(x.frame == f.name for lc in m.load_cases.values() for x in (*lc.distributed, *lc.point))
    return loaded or not all((*f.release_i[4:], *f.release_j[4:]))


def blocking(messages: Iterable[Message]) -> bool:
    return any(x.kind == ERROR for x in messages)


def run(doc: Document, cases: Optional[Iterable[str]] = None) -> Optional[Exception]:
    """Run the analysis and fill ``doc.messages`` and ``doc.last_run``. Returns the error that stopped it, or None."""
    before = find_problems(doc)
    error = None
    started, t0 = datetime.now(), time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", UserWarning)
        try:
            doc.run_analysis(cases)
        except (AnalysisError, ValueError, KeyError) as exc:
            error = exc
    seconds = time.perf_counter() - t0
    text = None if error is None else str(error.args[0] if isinstance(error, KeyError) and error.args else error)
    messages = [] if error is None else [Message(ERROR, f"Analysis failed: {text}", objects_in(text, doc.model))]
    for w in caught:
        t = str(w.message)
        # these two are listed place by place in find_problems, and the warnings of joint constraints in the same words
        if (issubclass(w.category, UserWarning) and not t.startswith(("Nodes on a frame between", "Frames framing into"))
                and t not in {x.text for x in before}):
            messages.append(Message(WARNING, t, objects_in(t, doc.model)))
    if error is None:
        messages += equilibrium_messages(doc)
    doc.messages = messages + before
    doc.last_run = capture(doc, started, seconds, text or "", equilibrium_errors(doc))
    doc.notify("messages")
    return error


def equilibrium_errors(doc: Document) -> Dict[str, float]:
    """Solved load cases -> relative difference between the total reaction and the total load (large displacements: left out)."""
    an = doc.analysis
    errors = {} if an is None else {c: an.equilibrium_error(c) for c in doc.model.load_cases if c in an.results}
    return {c: e for c, e in errors.items() if e is not None}


def equilibrium_messages(doc: Document) -> List[Message]:
    """A warning for every load case whose reactions do not balance its loads. A nonlinear case may be off by its own
    convergence tolerance."""
    out = []
    for c, e in equilibrium_errors(doc).items():
        lc = doc.model.load_cases[c]
        limit = EQUILIBRIUM if lc.analysis == "linear" else max(EQUILIBRIUM, lc.tol)
        if not e <= limit:
            out.append(Message(WARNING, f"Load case {c}: the total reaction differs from the total load by {e:.1e} of the loads. The results are "
                                        "not reliable. Look for very stiff elements next to very soft ones and for parts that can almost move freely."))
    return out


def changed_results(doc: Document) -> List[Message]:
    """After opening a file of an older version: what gives other results in this one."""
    m = doc.model
    version = getattr(doc, "file_format", FILE_FORMAT)
    out = []

    def add(before: int, frames: List[str], text: str) -> None:
        if version < before and frames:
            out.append(Message(WARNING, f"{len(frames)} frames are {text}", tuple(("frame", n) for n in frames)))

    one = [(f, m.sections[f.section]) for f in m.frames.values() if f.section in m.sections]
    add(5, [f.name for f, s in one if any(s.shear_centre)],
        "channels. The program now includes their shear centre: their deflection, twist and torque differ from "
        "those of the version that saved this file.")
    add(9, [f.name for f, s in one if s.shape == "angle" and _bends(m, f)],
        "angles that can bend. The program now includes their inclined principal axes (I23): they deflect more, "
        "and also sideways, than in the version that saved this file.")
    return out
