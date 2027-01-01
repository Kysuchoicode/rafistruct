"""File > Create Report: the contents of the calculation report (no Qt here, and no calculation: every number comes from the model,
the analysis or the member checks).

``build(doc, setup, pictures)`` gives a list of blocks (Heading, Text, Pairs, Grid, Picture). ``report_pdf`` and ``report_word`` write the same
blocks, so that both files have the same contents. What the user leaves out, and what was not calculated, is said in the report.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

from .. import APP_NAME, __version__
from ..combinations_common import definition
from ..design import FAIL, NEEDS_STEEL, NOT_SUPPORTED, PASS, member_details, ratio_text, reinforcement_rows
from ..design.report import DISCLAIMER
from ..model import REBAR_AREAS, FrameDesign
from ..takeoff import material_list
from . import results as R
from . import run_details as RD
from . import units as GU
from .design_data import BASIS_LABELS
from .design_results import continued_frames, continued_warning, unbraced_columns, unbraced_warning
from .document import Document, natsorted

NOTE, WARNING = "note", "warning"


# --- blocks ---------------------------------------------------------------------------------
@dataclass
class Heading:
    text: str
    level: int = 1                  # 0: part, on a new page, without a number; 1, 2: numbered


@dataclass
class Text:
    text: str
    style: str = ""                 # "", NOTE or WARNING


@dataclass
class Pairs:
    """Two columns: label and text."""
    rows: List[Tuple[str, str]]


@dataclass
class Grid:
    """A table with texts that are ready to print; right: the columns with numbers."""
    header: List[str]
    rows: List[List[str]]
    right: Set[int] = field(default_factory=set)


@dataclass
class Picture:
    png: bytes
    caption: str


# --- settings -------------------------------------------------------------------------------
MODEL, RESULTS, DESIGN = "Model", "Analysis results", "Design"
# (key, part, title) in the order of the report
SECTIONS = (("geometry", MODEL, "Model geometry"), ("materials", MODEL, "Materials"), ("sections", MODEL, "Section properties"),
            ("cases", MODEL, "Load cases"), ("loads", MODEL, "Assigned loads"), ("earthquake", MODEL, "Masses and response spectra"),
            ("combinations", MODEL, "Load combinations"),
            ("run", RESULTS, "Analysis and equilibrium"), ("structure", RESULTS, "Results of the structure"),
            ("drifts", RESULTS, "Storey drifts"), ("joints", RESULTS, "Support reactions"),
            ("displacements", RESULTS, "Displacements of the nodes"), ("frames", RESULTS, "Frame forces"), ("shells", RESULTS, "Shell forces"),
            ("takeoff", DESIGN, "Material list"), ("preferences", DESIGN, "Design settings"), ("design", DESIGN, "Member checks"))
TITLES = {k: t for k, _, t in SECTIONS}
NOT_AT_FIRST = ("loads", "displacements", "frames", "shells")         # long tables
EXTREMES, EVERY = "extremes", "all"
VALUES = {EXTREMES: "Largest and smallest value only", EVERY: "Every load case and combination"}
NO_DETAILS, WORST, ALL_DETAILS = "none", "worst", "all"
DETAILS = {NO_DETAILS: "None, only the summary", WORST: "The member with the largest ratio of each section, and members that fail",
           ALL_DETAILS: "Every member (long)"}


@dataclass
class ReportSetup:
    """What the report contains. Saved with the model."""

    title: str = "Structural calculation report"
    sections: List[str] = field(default_factory=lambda: [k for k in TITLES if k not in NOT_AT_FIRST])
    cases: Optional[List[str]] = None       # load cases and combinations of the results; None: see result_names
    groups: List[str] = field(default_factory=list)     # only the elements of these groups; empty: all
    values: str = EXTREMES
    details: str = WORST
    landscape: bool = False

    def check(self, doc: Document) -> "ReportSetup":
        m, known = doc.model, TITLES
        for k in self.sections:
            if k not in known:
                raise ValueError(f"Report Setup: section '{k}' is not one of {tuple(known)}")
        if not self.sections:
            raise ValueError("Report Setup: choose at least one section")
        if self.values not in VALUES or self.details not in DETAILS:
            raise ValueError(f"Report Setup: '{self.values}', '{self.details}' are not known settings")
        names = {*m.load_cases, *m.spectrum_cases, *m.combinations}
        for what, lost in (("load cases or combinations", [c for c in self.cases or () if c not in names]),
                           ("groups", [g for g in self.groups if g not in m.groups])):
            if lost:
                raise ValueError(f"Report Setup names {what} that are not in the model: {', '.join(lost)}. Choose again in File > Report Setup")
        if self.cases is not None and not self.cases:
            raise ValueError("Report Setup: choose at least one load case or combination")
        return self

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d) -> "ReportSetup":
        names = {f.name for f in fields(ReportSetup)}
        return ReportSetup(**{k: v for k, v in (d or {}).items() if k in names})


def result_names(doc: Document, setup: ReportSetup) -> List[str]:
    """Load cases and combinations of the results, in model order: those chosen, or else all combinations (without any: the load cases)."""
    m = doc.model
    if setup.cases is not None:
        chosen = set(setup.cases)
        return [c for c in (*m.load_cases, *m.spectrum_cases, *m.combinations) if c in chosen]
    return list(m.combinations) or [*m.load_cases, *m.spectrum_cases]


# --- elements of the chosen groups ----------------------------------------------------------
@dataclass
class Chosen:
    """Names of the elements in the report. everything: no groups are chosen."""
    everything: bool
    nodes: Set[str]
    frames: Set[str]
    shells: Set[str]
    links: Set[str]


def chosen_elements(doc: Document, groups: Sequence[str]) -> Chosen:
    """The members of the groups, with the nodes of their elements."""
    m = doc.model
    if not groups:
        return Chosen(True, set(m.nodes), set(m.frames), set(m.shells), set(m.links))
    of: Dict[str, Set[str]] = {k: set() for k in ("node", "frame", "shell", "link")}
    for g in groups:
        for k, n in m.groups[g].members():
            of[k].add(n)
    for f in of["frame"]:
        of["node"] |= {m.frames[f].node_i, m.frames[f].node_j}
    for s in of["shell"]:
        of["node"] |= set(m.shells[s].nodes)
    for k in of["link"]:
        of["node"] |= {n for n in (m.links[k].node_i, m.links[k].node_j) if n is not None}
    return Chosen(False, of["node"], of["frame"], of["shell"], of["link"])


# --- numbers --------------------------------------------------------------------------------
def number(v) -> str:
    """Five significant digits, whole numbers from 1e5 on; other values as text."""
    if isinstance(v, (bool, np.bool_)):
        return "Yes" if v else "No"
    if v is None:
        return ""
    if not isinstance(v, (int, float)):
        return str(v)
    if v == 0:
        return "0"
    if isinstance(v, int):
        return str(v)
    if not 1e-3 <= abs(v) < 1e6:
        return f"{v:.4e}"
    if abs(v) >= 1e5:
        return f"{v:.0f}"
    return np.format_float_positional(v, precision=5, unique=False, fractional=False, trim="-")


def grid(table: R.Table, keep: Optional[Sequence[int]] = None) -> Grid:
    """A table as texts. Numbers of one column of results have the same number of decimals when that loses nothing important."""
    header, rows = table
    keep = list(range(len(header))) if keep is None else list(keep)
    out, right = [[""] * len(keep) for _ in rows], set()
    for c, k in enumerate(keep):
        column = [r[k] for r in rows]
        if any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in column):
            right.add(c)
        text = _column_format([v for v in column if isinstance(v, float)])
        for r, v in enumerate(column):
            out[r][c] = text(v) if isinstance(v, float) else number(v)
    return Grid([header[k] for k in keep], out, right)


def _column_format(values: List[float]) -> Callable[[float], str]:
    sizes = [abs(v) for v in values if v]
    if not sizes or not 1e-3 <= min(sizes) or max(sizes) >= 1e6 or max(sizes) > 1e4 * min(sizes):
        return number
    decimals = next((d for d in range(4) if all(abs(v - round(v, d)) <= 1e-9 * abs(v) for v in values)),
                    max(0, 4 - int(np.floor(np.log10(max(sizes))))))
    return lambda v: "0" if v == 0.0 else f"{v:.{decimals}f}"


# --- largest and smallest values ------------------------------------------------------------
def extremes(rows: Iterable[list], keys: int, case: int) -> List[list]:
    """Rows (keys..., case, step, values...) -> for each key one row with the largest and one with the smallest value of every column,
    each with its load case or combination. The values of one row belong to different combinations."""
    best: Dict[tuple, list] = {}
    for r in rows:
        key, values = tuple(r[:keys]), r[case + 2:]
        now = best.setdefault(key, [[None] * len(values), [None] * len(values)])
        for k, v in enumerate(values):
            if now[0][k] is None or v > now[0][k][0]:
                now[0][k] = (v, r[case])
            if now[1][k] is None or v < now[1][k][0]:
                now[1][k] = (v, r[case])
    return [[*key, what, *values] for key, pair in best.items() for what, values in (("Max", pair[0]), ("Min", pair[1]))]


def extreme_grid(header: List[str], rows: List[list], keys: int) -> Grid:
    """The table of ``extremes``: value and, below it, the combination it comes from."""
    plain = grid((header, [[*r[:keys + 1], *(v for v, _ in r[keys + 1:])] for r in rows]))
    for text, r in zip(plain.rows, rows):
        for k, (_, case) in enumerate(r[keys + 1:], keys + 1):
            text[k] += f"\n{case}"
    return plain


# --- sections -------------------------------------------------------------------------------
class _Report:
    def __init__(self, doc: Document, setup: ReportSetup, pictures: Dict[str, Picture]):
        self.doc, self.m, self.setup, self.pictures = doc, doc.model, setup, dict(pictures)
        self.only = chosen_elements(doc, setup.groups)
        self.names = result_names(doc, setup)
        self.blocks: list = []
        self.figures = 0

    def add(self, *blocks) -> None:
        self.blocks += blocks

    def table(self, title: str, table: R.Table, names: Optional[Set[str]] = None, column: int = 0, note: str = "") -> bool:
        """A table under its own heading; names: only the rows with these names. A table without rows is left out."""
        header, rows = table
        if names is not None and not self.only.everything:
            rows = [r for r in rows if r[column] in names]
        if not rows:
            return False
        self.add(Heading(title, 2))
        if note:
            self.add(Text(note, NOTE))
        empty = {k for k in range(2, len(header)) if all(r[k] in ("", None) for r in rows)}      # a column without any value
        self.add(grid((header, rows), [k for k in range(len(header)) if k not in empty]))
        return True

    # each section adds its blocks below its heading
    def picture(self, key: str) -> None:
        if key in self.pictures:
            p = self.pictures[key]
            self.figures += 1
            self.add(Picture(p.png, f"Figure {self.figures}: {p.caption}"))

    def geometry(self):
        d, o = self.doc, self.only
        self.picture(MODEL)
        self.table("Nodes and supports", R.t_nodes(d), o.nodes)
        self.table("Frames", R.t_frames(d), o.frames)
        self.table("Frame property modifiers", R.t_frame_modifiers(d), o.frames, note="Frames that are not listed: all factors 1.")
        self.table("Frame end offsets", R.t_end_offsets(d), o.frames)
        self.table("Shells", R.t_shells(d), o.shells)
        self.table("Shell property modifiers", R.t_shell_modifiers(d), o.shells, note="Shells that are not listed: all factors 1.")
        self.table("Links", R.t_links(d), o.links)
        floors: Dict[str, List[str]] = {}
        for floor, node in R.t_diaphragms(d)[1]:
            floors.setdefault(floor, []).append(node)
        self.table("Rigid floors", (["Rigid floor", "Nodes"], [[k, ", ".join(v)] for k, v in floors.items()]))
        self.table("Joint constraints", (["Joint constraint", "Type", "Holds", "Nodes"],
                                         [[c.name, c.kind.capitalize(), R.constraint_text(c), ", ".join(c.nodes)]
                                          for c in self.m.constraints.values()]))
        self.table("Joint patterns", R.t_joint_patterns(d), o.nodes, 1)
        self.table("Groups", (["Group", "Nodes", "Frames", "Shells", "Links"],
                              [[g.name, len(g.nodes), len(g.frames), len(g.shells), len(g.links)] for g in self.m.groups.values()]))

    def materials(self):
        self.table("Material properties", R.t_materials(self.doc))

    def sections(self):
        d = self.doc
        self.table("Frame sections", R.t_sections(d))
        self.table("Reinforcement of the concrete sections", _rebar_table(self.m), note="Areas and distances in the units of the model. "
                   "An empty field was not given.")
        self.table("Nonprismatic sections", R.t_nonprismatic(d))
        self.table("Shell sections", R.t_shell_sections(d))
        self.table("Link properties", R.t_link_properties(d))

    def cases(self):
        self.table("Definition of the load cases", R.t_load_cases(self.doc))

    def combinations(self):
        combos = [[c.name, definition(c), BASIS_LABELS[c.basis]] for c in self.m.combinations.values()]
        if not self.table("Definition of the load combinations", (["Combination", "Load cases and factors", "Design basis"], combos)):
            self.add(Text("The model has no load combinations.", NOTE))

    def loads(self):
        header, rows = R.t_loads(self.doc)
        o = self.only
        if not o.everything:
            kinds = {"Nodal": o.nodes, "Support": o.nodes, "Frame": o.frames, "Point": o.frames, "Shell": o.shells}
            rows = [r for r in rows if r[2] in kinds[r[1].split(" ")[0]]]
        if not self.table("Loads on nodes and elements", (header, rows), note="The weight of the elements is not listed: see the self-weight "
                          "multiplier of the load cases."):
            self.add(Text("No loads are assigned to these elements.", NOTE))

    def run(self):
        run = self.doc.last_run
        if run is None:
            self.add(Text("The program has no details of the last run.", NOTE))
        else:
            self.add(Pairs(RD.summary(run)), Heading("Load cases that were run", 2),
                     Text("The last column is the difference between the total reaction and the total load, relative to the loads.", NOTE),
                     Grid(list(RD.CASE_COLUMNS), [[str(v) for v in r] for r in RD.case_rows(run)], {3, 4}))
            if run.messages:
                self.add(Heading("Messages of the program", 2), *(Text(x, WARNING) for x in run.messages))

    def earthquake(self):
        d = self.doc
        self.table("Mass source", R.t_mass_source(d))
        self.table("Masses given to nodes", R.t_node_masses(d), self.only.nodes)
        self.table("Response spectra", R.t_spectra(d))
        self.table("Response spectrum cases", R.t_spectrum_cases(d))

    def structure(self):
        if not self.calculated():
            return
        d = self.doc
        self.picture(RESULTS)
        if d.analysis.modal is not None:
            self.table("Periods and mass ratios", R.t_modes(d), note="Masses as parts of the mass that can move.")
        solved = [c for c in (*self.m.load_cases, *self.m.spectrum_cases) if c in d.result_cases()]
        self.table("Total reactions of the load cases", R.build_table(d, "Base reactions", solved), note="Moments about the origin.")

    def drifts(self):
        d = self.doc
        if not self.calculated():
            return
        spectral = [c for c in self.m.spectrum_cases if c in d.analysis.spectral]
        ranges = [c for c in self.m.combinations if c in d.analysis.ranges]
        found = self.table("Storey drifts", R.t_storey_drifts(d, spectral) if spectral else ([], []),
                           note="All response spectrum cases, checked to TCVN 9386-1:2025 4.4.3.2.")
        found |= self.table("P-Delta sensitivity of the storeys", R.t_storey_stability(d, ranges) if ranges else ([], []),
                            note="All combinations with an earthquake, checked to TCVN 9386-1:2025 4.4.2.2.")
        if not found:
            self.add(Text("There are no storeys to check.", NOTE))

    def joints(self):
        if self.calculated():
            self.values("Reactions at the supports", "Support reactions", self.only.nodes)

    def displacements(self):
        if self.calculated():
            self.values("Displacements", "Joint displacements", self.only.nodes)

    def frames(self):
        if self.calculated():
            self.values("Forces in the frames", "Frame forces", self.only.frames)

    def shells(self):
        if self.calculated():
            self.values("Forces in the shells", "Shell forces", self.only.shells)

    def takeoff(self):
        rows = material_list(self.m, self.only.frames, self.only.shells)
        self.table("Material list by section property", (
            ["Section", "Object", "Material", "Pieces", "Total length", "Total area", "Volume", "Weight"],
            [[r.section, r.kind, r.material, r.pieces, r.length, r.area, r.volume, r.weight] for r in rows]),
            note="Lengths from node to node: the parts that beams and columns share at a joint are counted twice, as in the self weight of the "
                 "analysis. Reinforcement is not included.")

    def preferences(self):
        s = self.doc.design_settings
        r = self.doc.design
        if r is None:
            self.add(Text("The members were not checked: Design > Start Design Check was not run on these results. The code that is set is "
                          f"{s.make().name}.", WARNING))
        else:
            self.add(Pairs([("Code", r.code), ("Design basis", str(r.basis)),
                            ("Parameters", ", ".join(f"{k} = {number(v)}" for k, v in r.parameters.items()) or "–"),
                            ("Checked combinations", f"{len(r.combinations)}: " + name_list(r.combinations))]))
        self.table("Design data of the frames", design_data(self.m, self.only.frames), note="Only what differs from the default values. Frames that are "
                   "not listed use the default values. K: factor of the effective length; L ratio: unbraced length / length.")

    def values(self, title: str, name: str, names: Set[str]) -> None:
        """A result table for the chosen load cases and combinations: every row, or the largest and smallest values."""
        header, rows = R.build_table(self.doc, name, self.names)
        rows = [r for r in rows if r[0] in names]
        if not rows:
            return self.add(Heading(title, 2), Text("None of the chosen elements has these results.", NOTE))
        self.add(Heading(title, 2))
        if self.setup.values == EVERY:
            return self.add(grid((header, rows)))
        first = header.index("Step") + 1 + (name in ("Frame forces", "Shell forces"))      # the station or point is not a result
        rows = extremes([[r[0], r[1], r[2], *r[first:]] for r in rows], 1, 1)
        self.add(Text("Largest and smallest value of each component, with the load case or combination below it. The values of one row do not "
                      "act together.", WARNING), extreme_grid([header[0], "", *header[first:]], rows, 1))

    def design(self):
        r = self.doc.design
        if r is None:
            return self.add(Text("The members were not checked: Design > Start Design Check was not run on these results.", WARNING))
        self.add(Pairs([("Code", r.code), ("Members", count_text(r, self.m)),
                        *([("Members in this report", str(sum(f in self.only.frames for f in r.members)))] if not self.only.everything else [])]))
        for text in (continued_warning(continued_frames(self.m, r.members)), unbraced_warning(unbraced_columns(r))):
            if text:
                self.add(Text(text, WARNING))
        shown = [f for f in r.members if f in self.only.frames]
        if not shown:
            return self.add(Text("None of the chosen elements was checked.", WARNING))
        header, rows = R.t_design_summary(self.doc)
        self.table("Summary of the member checks", (header, [[*x[:5], str(x[5]).split(";")[0], *x[6:]] for x in rows]), self.only.frames)
        for title, table in reinforcement_tables(r):
            self.table(title, table, self.only.frames, note="Needed / given. Bars and stirrups: mm², mm²/m; largest and given spacing: mm. "
                                                            "–: not given.")
        chosen = detailed(r, shown, self.setup.details)
        if chosen:
            self.add(Text("Details of single members follow. Numbers without a unit: N, mm, MPa.", NOTE))
        for f in chosen:
            self.member(f)

    def member(self, frame: str) -> None:
        d = member_details(self.doc.design, frame)
        self.add(Heading(f"Member {frame}: {d['status']}", 2))
        for label, text in (("Not checked completely: ", d["reason"]), ("Needed: ", d["needed"])):
            if text:
                self.add(Text(label + text, WARNING))
        if d["inputs"]:
            self.add(Pairs(input_rows(d["inputs"])))
        rows = []
        for c in d["checks"]:
            rows.append([c["name"] + (" (governing)" if c["name"] == d["governing"] else ""), str(c["clause"]),
                         ", ".join(x.replace(" ", "\u00a0") for x in (c["combination"], c["location"]) if x), quantity(c["demand"]), quantity(c["capacity"]),
                         "–" if c["ratio"] is None else ratio_text(c["ratio"]), c["status"] + (f": {c['reason']}" if c["reason"] else "")])
        self.add(Grid(["Check", "Clause", "Combination, location", "Demand", "Capacity", "Ratio", "Result"], rows, {3, 4, 5}))
        for c in d["checks"]:
            if c["name"] == d["governing"] and c["ratio"] is not None:
                at = "" if c["forces_at"] is None else f" at {quantity(c['forces_at'])}"
                size = max((abs(v["value"]) for v in (c["forces"] or {}).values()), default=0.0)
                forces = {k: v if abs(v["value"]) > 1e-9 * size else {**v, "value": 0.0} for k, v in (c["forces"] or {}).items()}     # round-off
                self.add(Pairs([*([(f"Forces{at}", ", ".join(f"{k} = {quantity(v)}" for k, v in forces.items()))] if c["forces"] else []),
                                *([("Values of the governing check (N, mm, MPa)", ", ".join(f"{k} = {number(v)}" for k, v in c["values"].items()))]
                                  if c["values"] else [])]))
                break

    def calculated(self) -> bool:
        """False, with a note in the report, if the results that the section needs are missing."""
        if self.doc.analysis is None:
            self.add(Text("The analysis was not run: there are no results.", WARNING))
            return False
        lost = [c for c in self.names if c not in self.doc.result_cases()]
        if lost:
            self.add(Text(f"Without results, because not all load cases were run: {name_list(lost)}.", WARNING))
        self.names = [c for c in self.names if c not in lost]
        return bool(self.names)

    def build(self) -> list:
        m, s = self.m, self.setup
        design = self.doc.design
        self.add(Heading("Contents and scope"), Pairs([
            ("Model", m.name), ("File", self.doc.path or "not saved"), ("Units", GU.text(m.units, m.temperature_unit)), ("Program", f"{APP_NAME} {__version__}"),
            ("Size", ", ".join(f"{len(t)} {k}" for k, t in (("nodes", m.nodes), ("frames", m.frames), ("shells", m.shells), ("links", m.links)) if t)),
            ("Active degrees of freedom", " ".join(n for n, on in zip(R.DOF_NAMES, m.active_dofs) if on)),
            ("Elements in this report", "all" if self.only.everything else f"only groups {', '.join(s.groups)}: {len(self.only.nodes)} nodes, "
             f"{len(self.only.frames)} frames, {len(self.only.shells)} shells, {len(self.only.links)} links"),
            ("Results for", f"{len(self.names)} load cases and combinations: {name_list(self.names)}"),
            ("Member checks", "not run" if design is None else f"{design.code}. {count_text(design, m)}"),
            ("Left out of this report", ", ".join(t for k, t in TITLES.items() if k not in s.sections and self.applies(k)) or "nothing")]))
        self.add(Text(DISCLAIMER, NOTE))
        now = ""
        for key, part, title in SECTIONS:
            if key in s.sections and self.applies(key):
                if part != now:
                    self.add(Heading(part, 0))
                    now = part
                names = list(self.names)
                self.add(Heading(title))
                getattr(self, key)()
                self.names = names
        return self.blocks

    def applies(self, key: str) -> bool:
        """False for a section about something that the model does not have."""
        m = self.m
        return bool({"earthquake": m.spectrum_cases or self.doc.run_modes, "drifts": m.spectrum_cases, "frames": m.frames, "shells": m.shells,
                     "preferences": m.frames, "design": m.frames}.get(key, True))


def design_data(m, frames: Set[str]) -> R.Table:
    """Design data that differs from the default, one row for all frames with the same data."""
    usual, same = FrameDesign(), {}
    for name in natsorted(f for f in m.frame_design if f in frames):
        d = m.frame_design[name]
        text = ", ".join(f"{DATA_LABELS.get(f.name, f.name.replace('_', ' '))} = {number(getattr(d, f.name))}" for f in fields(FrameDesign)
                         if getattr(d, f.name) != getattr(usual, f.name))
        if text:
            same.setdefault(text, []).append(name)
    return ["Frames", "Design data"], [[name_list(v), k] for k, v in same.items()]


DATA_LABELS = {"k_major": "K major", "k_minor": "K minor", "k_ltb": "K LTB", "l_major": "L ratio major", "l_minor": "L ratio minor",
               "l_ltb": "L ratio LTB", "gamma_c": "working condition factor"}


def name_list(names: Sequence[str]) -> str:
    """Names in words, numbered ones that follow each other as "COMB1 to COMB9"."""
    runs: List[list] = []                   # [first, last, text before the number, last number]
    for n in names:
        stem = n.rstrip("0123456789")
        digits = n[len(stem):]
        k = int(digits) if digits and str(int(digits)) == digits else None
        if runs and k is not None and runs[-1][2:] == [stem, k - 1]:
            runs[-1][1], runs[-1][3] = n, k
        else:
            runs.append([n, n, stem, k])
    return ", ".join(a if a == b else f"{a}, {b}" if k == int(a[len(stem):]) + 1 else f"{a} to {b}" for a, b, stem, k in runs)


def reinforcement_tables(report) -> List[Tuple[str, R.Table]]:
    """The reinforcement of the checked members, one row for a member and a column for each place; beams and columns apart."""
    members: Dict[str, Dict[str, dict]] = {}
    for x in reinforcement_rows(report):
        members.setdefault(x["frame"], {})[x["reinforcement"]] = x
    out = []
    for kind, title in (("beam", "Reinforcement of the beams"), ("column", "Reinforcement of the columns")):
        chosen = {f: v for f, v in members.items() if report.members[f].inputs["section"]["rebar"]["kind"] == kind}
        places = list(dict.fromkeys(p for v in chosen.values() for p in v))
        rows = []
        for f, v in chosen.items():
            lacking = [f"{p}: {x['result']}" for p, x in v.items() if x["result"] != "enough"]
            cells = [f"{v[p]['needed']:.0f}\u00a0/\u00a0" + ("–" if v[p]["given"] is None else f"{v[p]['given']:.0f}") if p in v else "" for p in places]
            rows.append([f, report.members[f].inputs["section"]["name"], *cells, "; ".join(lacking) or "enough"])
        out.append((title, (["Frame", "Section", *(p[0].upper() + p[1:] for p in places), "Result"], rows)))
    return out


def _rebar_table(m) -> R.Table:
    keys = ("bar_diameter", "cover", "cover_top", "cover_bottom", "n_bars_2", "n_bars_3", *REBAR_AREAS, "tie_diameter", "tie_spacing",
            "tie_legs_2", "tie_legs_3")
    return (["Section", "Kind", *(k.replace("_", " ").capitalize() for k in keys)],
            [[s.name, s.rebar.kind, *("" if getattr(s.rebar, k) is None else getattr(s.rebar, k) for k in keys)]
             for s in m.sections.values() if s.rebar is not None])


def count_text(report, model) -> str:
    """How many members of the model were checked, and with which result."""
    n = {s: sum(x.status == s for x in report.members.values()) for s in (PASS, FAIL, NOT_SUPPORTED, NEEDS_STEEL)}
    text = f"{len(report.members)} of {len(model.frames)} frames checked: {n[PASS]} pass, {n[FAIL]} fail, {n[NOT_SUPPORTED]} not supported"
    return text + (f", {n[NEEDS_STEEL]} need reinforcement" if n[NEEDS_STEEL] else "")


def detailed(report, frames: Sequence[str], details: str) -> List[str]:
    """The members with a page of details. WORST: of every section the one with the largest ratio of the checks that could be made, and all
    members with a check that fails."""
    if details == NO_DETAILS:
        return []
    if details == ALL_DETAILS:
        return list(frames)
    worst: Dict[object, str] = {}
    for f in frames:
        x = report.members[f]
        key = ((x.inputs or {}).get("section") or {}).get("name")
        if key not in worst or (x.ratio or 0.0) > (report.members[worst[key]].ratio or 0.0):
            worst[key] = f
    chosen = set(worst.values())
    return [f for f in frames if f in chosen or any(c.status == FAIL for c in report.members[f].checks)]


def quantity(q) -> str:
    """Value and unit; without a unit for the quantities that the check module does not name (N, mm, MPa)."""
    if q is None:
        return "–"
    return number(q["value"]) + ("" if q["unit"] in ("", "N, mm, MPa") else f"\u00a0{q['unit']}")


def input_rows(inputs: dict) -> List[Tuple[str, str]]:
    """Input data of a check, in N, mm, MPa."""
    def text(d) -> str:
        return ", ".join(f"{k.replace('_', ' ')} = {number(v)}" for k, v in (d or {}).items()
                         if v is not None and v is not False and not isinstance(v, (dict, list, tuple)))
    sec = inputs.get("section") or {}
    rows = [("Length (mm)", number(inputs.get("length"))), ("Section (N, mm, MPa)", text({**sec, **(sec.get("dims") or {})})),
            ("Reinforcement (mm, mm²)", text(sec.get("rebar"))), ("Material (N, mm, MPa)", text(inputs.get("material"))),
            ("Design data", text(inputs.get("design")))]
    return [r for r in rows if r[1]]


def build(doc: Document, setup: ReportSetup, pictures: Optional[Dict[str, Picture]] = None) -> list:
    """The blocks of the report. pictures: MODEL and RESULTS -> the picture at the start of that part. ValueError if the setup does not fit the model."""
    return _Report(doc, setup.check(doc), pictures or {}).build()


# --- layout shared by PDF and Word ----------------------------------------------------------
def numbered(blocks: Iterable[object]) -> List[Tuple[object, str]]:
    """The blocks with the number of each heading ("3", "3.2"; "" for other blocks)."""
    out, a, b = [], 0, 0
    for x in blocks:
        n = ""
        if isinstance(x, Heading) and x.level:
            a, b = (a + 1, 0) if x.level == 1 else (a, b + 1)
            n = f"{a}" if x.level == 1 else f"{a}.{b}"
        out.append((x, n))
    return out


def fit_columns(natural: Sequence[float], smallest: Sequence[float], available: float) -> Optional[List[float]]:
    """Column widths: natural where they fit, otherwise the wide columns give way and their texts are broken into lines.
    None if even the smallest widths (the longest word of each column) do not fit."""
    if sum(natural) <= available:
        return list(natural)
    room = available - sum(smallest)
    if room < 0.0:
        return None
    k = room / sum(n - s for n, s in zip(natural, smallest))
    return [s + k * (n - s) for n, s in zip(natural, smallest)]


def table_parts(natural: Sequence[float], smallest: Sequence[float], available: float, repeat: int = 1) -> List[Tuple[List[int], List[float]]]:
    """(columns, widths) of the parts of a table: one part, or several below each other for a table that is too wide."""
    from .page_layout import column_groups
    widths = fit_columns(natural, smallest, available)
    if widths is not None:
        return [(list(range(len(natural))), widths)]
    capped = [min(s, available / 2.0) for s in smallest]
    return [(g, fit_columns([max(natural[c], capped[c]) for c in g], [capped[c] for c in g], available) or [available / len(g)] * len(g))
            for g in column_groups(capped, available, repeat)]
