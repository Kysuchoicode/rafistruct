"""Member checks in the interface (roadmap step 4.6b): code settings, running the checks, colours
by utilisation ratio, summary table and warnings.

Qt-free, so that it can be tested, and without design formulas: every number comes from
``rafistruct.design``.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field, replace
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from ..analysis import Analysis
from ..design import (FAIL, NEEDS_STEEL, NOT_SUPPORTED, DesignReport, DesignUnits, MemberResult, check_members,
                      design_combinations, member_data, ratio_text,
                      reinforcement_rows, summary_rows)
from ..design.aci318_19 import ACI318_19
from ..design.aisc360_22 import AISC360_22
from ..design.ec2 import EC2
from ..design.ec3 import EC3, LTB_METHODS
from ..design.tcvn5574_2018 import TCVN5574
from ..design.tcvn5575_2024 import TCVN5575
from ..model import Model
from .design_data import BASIS_LABELS

CODES = {"EC3": EC3, "AISC360_22": AISC360_22, "TCVN5575_2024": TCVN5575, "EC2": EC2, "ACI318_19": ACI318_19,
         "TCVN5574_2018": TCVN5574}

# --- settings -------------------------------------------------------------------------------


@dataclass
class DesignSettings:
    """Design code and its nationally determined parameters. The defaults are those of the code
    module (the recommended values)."""

    code: str = "EC3"
    ec3: Dict[str, object] = field(default_factory=lambda: recommended_ec3())
    tcvn: Dict[str, object] = field(default_factory=lambda: {"gamma_m": None})     # None = Table 3 by steel grade
    ec2: Dict[str, object] = field(default_factory=lambda: recommended_ec2())
    tcvn5574: Dict[str, object] = field(default_factory=lambda: default_tcvn5574())

    def make(self):
        """The design code object (ValueError for a parameter the code does not accept)."""
        if self.code not in CODES:
            raise ValueError(f"Design code '{self.code}' is not one of {tuple(CODES)}")
        values = {"EC3": self.ec3, "TCVN5575_2024": self.tcvn, "EC2": self.ec2, "TCVN5574_2018": self.tcvn5574}.get(self.code, {})
        return CODES[self.code](**values)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    @staticmethod
    def from_dict(d: Optional[dict]) -> "DesignSettings":
        """Settings of a saved file; missing values take their default."""
        d = d or {}
        # keys of versions before 1.0, which had a second method for beams and columns to TCVN 5574
        tcvn5574 = {k: v for k, v in d.get("tcvn5574", {}).items() if k not in ("beam_method", "column_method")}
        s = DesignSettings(d.get("code", "EC3"), {**recommended_ec3(), **d.get("ec3", {})},
                           {"gamma_m": None, **d.get("tcvn", {})}, {**recommended_ec2(), **d.get("ec2", {})},
                           {**default_tcvn5574(), **tcvn5574})
        try:
            s.make()
        except TypeError as exc:
            raise ValueError(f"Design settings of the file: {exc}") from None
        return s


def recommended_ec3() -> Dict[str, object]:
    code = EC3()
    return {k: getattr(code, k) for k in ("gamma_M0", "gamma_M1", "eta", "ltb_method", "lambda_LT0",
                                          "beta_LT")}


def default_tcvn5574() -> Dict[str, object]:
    return TCVN5574().parameters()


def recommended_ec2() -> Dict[str, object]:
    code = EC2()
    return {k: None if k == "C_Rdc" else getattr(code, k) for k in EC2.PARAMETERS}      # None = 0.18 / gamma_c


# --- run ------------------------------------------------------------------------------------
def run_checks(analysis: Analysis, settings: DesignSettings, frames: Optional[Sequence[str]] = None
               ) -> DesignReport:
    """Check the frames (None: all) with the code of the settings."""
    code, m = settings.make(), analysis.model
    if not m.frames:
        raise ValueError("The model has no frames to check.")
    if not any(c.basis == code.basis for c in m.combinations.values()):
        raise ValueError(f"No load combination has the design basis {BASIS_LABELS[code.basis]}. Set it "
                         "in Define > Load Combinations.")
    lost = [n for n, c in m.combinations.items()
            if c.basis == code.basis and n not in analysis.results and not analysis.has_range(n)]
    if lost:
        raise ValueError(f"Combinations without results, because not all their load cases were run: {', '.join(lost)}. "
                         "Run these load cases first.")
    return check_members(analysis, code, frames)


def continued_frames(model: Model, frames: Iterable[str]) -> List[str]:
    """Steel I-section frames without design data that continue in a straight line into another frame of
    the same section. Their buckling length is taken as their own length, which is unsafe when the
    joint between the two is not a braced point."""
    at_node: Dict[str, List[Tuple[str, np.ndarray]]] = {}
    for name, f in model.frames.items():
        d = np.subtract(model.nodes[f.node_j].xyz, model.nodes[f.node_i].xyz)
        d = d / np.linalg.norm(d)
        at_node.setdefault(f.node_i, []).append((name, d))        # directions away from the node
        at_node.setdefault(f.node_j, []).append((name, -d))
    out = []
    for name in frames:
        f = model.frames[name]
        if name in model.frame_design or f.section in model.nonprismatic or model.sections[f.section].shape != "I":
            continue
        for node in (f.node_i, f.node_j):
            own = next(d for n, d in at_node[node] if n == name)
            if any(n != name and model.frames[n].section == f.section and float(own @ d) < -0.9999
                   for n, d in at_node[node]):
                out.append(name)
                break
    return out


def continued_warning(names: Sequence[str]) -> str:
    """Text of the warning for ``continued_frames`` (empty if there is none)."""
    if not names:
        return ""
    shown = ", ".join(names[:8]) + (f" and {len(names) - 8} more" if len(names) > 8 else "")
    return (f"{len(names)} frames continue in a straight line into another frame of the same section and have "
            f"no design data: {shown}. Each was checked with its own length as buckling length. This "
            "is unsafe if the joint between them is not braced. Give the unbraced lengths in Assign > "
            "Frame > Design Data.")


def unbraced_columns(report: DesignReport) -> List[str]:
    """Concrete columns that are not marked as braced and still have the effective length factor 1 about that axis."""
    out = []
    for name, m in report.members.items():
        inputs = m.inputs or {}
        rebar, d = (inputs.get("section") or {}).get("rebar") or {}, inputs.get("design") or {}
        if rebar.get("kind") == "column" and any(not d.get(f"braced_{a}") and d.get(f"k_{a}") == 1.0 for a in ("major", "minor")):
            out.append(name)
    return out


def unbraced_warning(names: Sequence[str]) -> str:
    """Text of the reminder for ``unbraced_columns`` (empty if there is none)."""
    if not names:
        return ""
    shown = ", ".join(names[:8]) + (f" and {len(names) - 8} more" if len(names) > 8 else "")
    return ("Concrete columns that are not marked as braced and still have the default effective length factor "
            f"K = 1: {shown}. In a frame that can sway K is larger than 1. Give K, or mark the columns as braced, in Assign > "
            "Frame > Design Data.")


def interaction(analysis: Analysis, settings: DesignSettings, frame: str):
    """Curves of the interaction diagram of a concrete column (``rc_section.Interaction``), None for other members."""
    code, m = settings.make(), analysis.model
    if not hasattr(code, "interaction"):
        return None
    static = [n for n, c in m.combinations.items() if c.basis == code.basis and not analysis.uses_spectrum(n)]
    if not static:
        return None
    md = member_data(m, analysis, frame, design_combinations(m, analysis, code.basis, static), DesignUnits.from_model(m))
    try:
        return code.interaction(md)
    except ValueError:
        return None


# --- colours --------------------------------------------------------------------------------
@dataclass(frozen=True)
class Band:
    key: str
    color: str
    label: str
    upper: Optional[float] = None      # largest ratio of the band (included)


BANDS = (Band("050", "#2B6CB0", "up to 0.50", 0.50), Band("070", "#2E9E4F", "0.50 to 0.70", 0.70),
         Band("090", "#E6C200", "0.70 to 0.90", 0.90), Band("100", "#F07818", "0.90 to 1.00", 1.00),
         Band("fail", "#C81E1E", "above 1.00: fails", float("inf")))
NS_BAND = Band("ns", "#555B61", "N/S: not supported")
STEEL_BAND = Band("steel", "#7B4FA6", "needs reinforcement: not given")
UNCHECKED_BAND = Band("unchecked", "#C9CED3", "not checked")
LEGEND = (*BANDS, NS_BAND, UNCHECKED_BAND)


@dataclass(frozen=True)
class BandSet:
    ratios: Tuple[Band, ...] = BANDS
    not_supported: Band = NS_BAND
    needs_steel: Band = STEEL_BAND
    not_checked: Band = UNCHECKED_BAND


DEFAULT_BANDS = BandSet()


def band_set(colors) -> BandSet:
    """The bands with the colours and limits of Options > Set Output Colors (``colors.ColorSet``). The last limit is always 1."""
    a, b, c = colors["ratio_limits"]
    labels = (f"up to {a:.2f}", f"{a:.2f} to {b:.2f}", f"{b:.2f} to {c:.2f}", f"{c:.2f} to 1.00", BANDS[-1].label)
    return BandSet(tuple(Band(x.key, colors[f"ratio_{k}"], text, upper) for k, (x, text, upper) in
                         enumerate(zip(BANDS, labels, (a, b, c, 1.0, float("inf"))), 1)),
                   *(replace(x, color=colors[key]) for x, key in ((NS_BAND, "not_supported"), (STEEL_BAND, "needs_steel"),
                                                                  (UNCHECKED_BAND, "not_checked"))))


def legend(report: Optional[DesignReport], bands: BandSet = DEFAULT_BANDS) -> Tuple[Band, ...]:
    """Entries of the legend: the one for reinforcement only when a member needs it."""
    needs = report is not None and any(m.status == NEEDS_STEEL for m in report.members.values())
    return (*bands.ratios, *([bands.needs_steel] if needs else []), bands.not_supported, bands.not_checked)


def member_band(member: Optional[MemberResult], bands: BandSet = DEFAULT_BANDS) -> Band:
    """Colour of a member. A "not supported" member never gets the colour of a ratio, also when
    the checks that could be made pass."""
    if member is None:
        return bands.not_checked
    if member.status == NEEDS_STEEL:
        return bands.needs_steel
    if member.status == NOT_SUPPORTED or member.ratio is None:
        return bands.not_supported
    return next(b for b in bands.ratios if member.ratio <= b.upper)


def member_label(member: Optional[MemberResult]) -> str:
    """Text next to a member: the ratio (3 decimals, rounded up), N/S or "steel?" (reinforcement not given)."""
    if member is None:
        return ""
    if member.status == NEEDS_STEEL:
        return "steel?"
    if member_band(member) is NS_BAND:
        fails = any(c.status == FAIL for c in member.checks)
        return f"N/S ({ratio_text(member.ratio)} fails)" if fails else "N/S"
    return ratio_text(member.ratio)


# --- summary --------------------------------------------------------------------------------
SUMMARY_HEADER = ["Frame", "Section", "Status", "Ratio", "Governing check", "Clause", "Combination",
                  "Location", "Note"]


def summary_table(report: DesignReport, min_ratio: float = 0.0) -> Tuple[List[str], List[list]]:
    """One row per member. min_ratio hides members below it, but never one that is not supported or needs reinforcement.
    The ratio is rounded up to 3 decimals as in the report."""
    rows = []
    for r in summary_rows(report):
        if r["status"] in (NOT_SUPPORTED, NEEDS_STEEL):
            note = ("Needed: " if r["status"] == NEEDS_STEEL else "") + str(r["reason"])
            if r["partial_ratio"] is not None:
                note += (f". Largest ratio of the checks that could be made: {ratio_text(r['partial_ratio'])}"
                         + (" (fails)" if r["partial_ratio"] > 1.0 else ""))
            rows.append([r["frame"], r["section"] or "", r["status"], "", "", "", "", "", note])
        elif r["ratio"] >= min_ratio:
            rows.append([r["frame"], r["section"] or "", r["status"], float(ratio_text(r["ratio"])),
                         r["check"] or "",
                         # the notes after the clause number are in the member details
                         str(r["clause"] or "").split(";")[0], r["combination"] or "",
                         r["location"] or "", ""])
    return list(SUMMARY_HEADER), rows


REINFORCEMENT_HEADER = ["Frame", "Section", "Reinforcement", "Needed", "Given", "Unit", "Result"]


def reinforcement_table(report: DesignReport) -> Tuple[List[str], List[list]]:
    """Needed and given reinforcement of the concrete members (``design.reinforcement_rows``)."""
    return list(REINFORCEMENT_HEADER), [["" if v is None else round(v) if isinstance(v, float) else v
                                         for v in r.values()] for r in reinforcement_rows(report)]


def summary_text(report: DesignReport, n_frames: int) -> str:
    """One line: how many members pass, fail, are not supported or were not checked."""
    n = {s: sum(m.status == s for m in report.members.values()) for s in ("pass", "fail", NOT_SUPPORTED, NEEDS_STEEL)}
    left = n_frames - len(report.members)
    return (f"{report.code}: {len(report.members)} members checked, {n['pass']} pass, {n['fail']} fail, "
            f"{n[NOT_SUPPORTED]} not supported"
            + (f", {n[NEEDS_STEEL]} need reinforcement" if n[NEEDS_STEEL] else "") + (f"; {left} frames not checked" if left else ""))


__all__ = ["CODES", "LTB_METHODS", "DesignSettings", "recommended_ec3", "run_checks", "continued_frames",
           "continued_warning", "Band", "BANDS", "NS_BAND", "UNCHECKED_BAND", "LEGEND", "member_band",
           "member_label", "STEEL_BAND", "BandSet", "band_set", "legend", "recommended_ec2", "unbraced_columns", "unbraced_warning", "interaction",
           "REINFORCEMENT_HEADER", "reinforcement_table", "SUMMARY_HEADER", "summary_table", "summary_text"]
