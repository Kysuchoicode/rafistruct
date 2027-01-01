"""What the last run of the analysis did: times, size of the problem, load cases, equilibrium, messages (no Qt here).

Analyze > Show Last Run Details shows it, the calculation report prints it. It is kept in the model file, so that it can still be
read after the results are gone.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from typing import List, Optional

from .. import APP_NAME, __version__
from .document import Document

FINISHED, FAILED = "Finished", "Failed"
CASE_COLUMNS = ("Load case", "Type", "Status", "Load steps", "Reaction - load")


@dataclass
class RunDetails:
    started: str = ""                       # date and time, ISO 8601
    seconds: float = 0.0
    version: str = ""                       # of RafiStruct
    status: str = FINISHED
    error: str = ""                         # why the run failed
    nodes: int = 0
    frames: int = 0
    shells: int = 0
    links: int = 0
    dofs: int = 0                           # six at every node
    unknowns: Optional[int] = None          # equations that were solved: without supports, with rigid floors; None: run failed
    modes: int = 0
    combinations: int = 0                   # with results
    cases: List[list] = field(default_factory=list)     # rows of CASE_COLUMNS
    messages: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d) -> Optional["RunDetails"]:
        """None if the file has no run."""
        if not isinstance(d, dict):
            return None
        names = {f.name for f in fields(RunDetails)}
        return RunDetails(**{k: v for k, v in d.items() if k in names})

    @property
    def largest_error(self) -> Optional[float]:
        """Largest relative difference between total reaction and total load."""
        return max((r[4] for r in self.cases if isinstance(r[4], float)), default=None)


def capture(doc: Document, started: datetime, seconds: float, error: str, balance: dict) -> RunDetails:
    """Details of the run that has just ended. balance: load case -> relative difference of total reaction and total load."""
    m, an, cases = doc.model, doc.analysis, []
    for name in (*m.load_cases, *m.spectrum_cases):
        lc = m.load_cases.get(name)
        kind = "Response spectrum" if lc is None else "Linear static" if lc.analysis == "linear" else "Nonlinear static"
        difference = balance.get(name)
        cases.append([name, kind, doc.case_status.get(name, "Not run"),
                      lc.n_steps if lc is not None and lc.analysis != "linear" else "",
                      "" if difference is None else float(difference)])
    return RunDetails(
        started.isoformat(sep=" ", timespec="seconds"), float(seconds), __version__, FAILED if error else FINISHED, error,
        len(m.nodes), len(m.frames), len(m.shells), len(m.links), 6 * len(m.nodes), None if an is None else len(an._unknown),
        0 if an is None or an.modal is None else len(an.modal.omega),
        0 if an is None else sum(c in m.combinations for c in doc.result_cases()), cases, [x.text for x in doc.messages])


def summary(run: RunDetails) -> List[tuple]:
    """(label, text) rows."""
    elements = ", ".join(f"{n} {k}" for n, k in ((run.frames, "frames"), (run.shells, "shells"), (run.links, "links")) if n)
    rows = [("Status", run.status + (f": {run.error}" if run.error else "")), ("Started", run.started),
            ("Duration", f"{run.seconds:.2f} s"), ("Program", f"{APP_NAME} {run.version}"),
            ("Model", f"{run.nodes} nodes" + (f", {elements}" if elements else "")),
            ("Degrees of freedom", str(run.dofs)),
            ("Equations solved", "–" if run.unknowns is None else str(run.unknowns))]
    if run.status == FINISHED:
        rows += [("Modes", str(run.modes)), ("Combinations with results", str(run.combinations)),
                 ("Largest difference of total reaction and total load",
                  "–" if run.largest_error is None else f"{run.largest_error:.1e} of the loads")]
    return rows


def case_rows(run: RunDetails) -> List[list]:
    """The load cases, with the difference of reaction and load as text ("–": cannot be compared)."""
    return [[*r[:4], f"{r[4]:.1e}" if isinstance(r[4], float) else "–"] for r in run.cases]


def columns(header, rows) -> List[str]:
    """Lines of a table with columns of equal width."""
    texts = [[str(v) for v in r] for r in (header, *rows)]
    widths = [max(len(r[k]) for r in texts) for k in range(len(header))]
    lines = ["  ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip() for r in texts]
    return [lines[0], "  ".join("-" * w for w in widths), *lines[1:]]


def log_text(run: RunDetails) -> str:
    """The run as plain text."""
    rows = summary(run)
    width = max(len(k) for k, _ in rows)
    out = ["LAST RUN OF THE ANALYSIS", ""] + [f"{k.ljust(width)}  {v}" for k, v in rows]
    out += ["", "LOAD CASES", "", *columns(CASE_COLUMNS, case_rows(run)), "", f"MESSAGES ({len(run.messages)})", ""]
    return "\n".join(out + (run.messages or ["None"])) + "\n"


def input_text(doc: Document) -> str:
    """All input tables of the model as plain text."""
    from . import units as GU
    from .results import build_table, input_tables, value_text

    m = doc.model
    out = [f"INPUT DATA OF {m.name}", "", f"File     {doc.path or 'not saved'}", f"Units    {GU.text(m.units, m.temperature_unit)}",
           f"Program  {APP_NAME} {__version__}"]
    for name in input_tables(doc):
        header, rows = build_table(doc, name)
        if rows:
            out += ["", f"{name.upper()} ({len(rows)})", "", *columns(header, [[value_text(v) for v in r] for r in rows])]
    return "\n".join(out) + "\n"
