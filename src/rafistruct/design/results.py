"""Common result types of the member checks (roadmap step 3.2).

Status rules ("safe when unsure", CLAUDE.md):
- a check that is outside the supported scope has status "not supported", ratio None and a reason;
  it is never reported as ratio 0 or "pass";
- a member is "not supported" as soon as one of its checks is, even if the others pass;
- a check that finds how much reinforcement is needed, but was given none to check, has status "needs
  reinforcement" and no ratio; the member then has this status, unless it fails or is not supported;
- otherwise a member passes when its largest utilisation ratio is <= 1.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field, fields
from typing import Dict, List, Optional

PASS, FAIL, NOT_SUPPORTED = "pass", "fail", "not supported"
NEEDS_STEEL = "needs reinforcement"
QUANTITIES = ("", "force", "moment", "stress", "number", "area")   # what demand and capacity are ("" = not stated)


@dataclass
class CheckResult:
    """One check of one member at one combination and station (all values in N, mm, MPa).

    name: short name of the check (for example "bending M3"); clause: code clause and equation;
    ratio = demand / capacity (None when not supported); values: intermediate values for hand
    checking; combination: design combination ("ENV (COMB2)" for a component of an envelope);
    station: distance from end i in mm (None for a member-level check).
    For the design report: quantity = kind of demand and capacity (QUANTITIES); member_check = True
    for a check of the whole member (buckling, interaction), whose station is only where the record
    is placed; forces = internal forces of the combination at the station (filled in by
    ``check_members``).
    to_reinforce: True for a check of a concrete member whose reinforcement is not given: no ratio, ``values``
    has what is needed and ``reason`` says it.
    """

    name: str
    clause: str
    ratio: Optional[float] = None
    demand: Optional[float] = None
    capacity: Optional[float] = None
    values: Dict[str, float] = field(default_factory=dict)
    combination: Optional[str] = None
    station: Optional[float] = None
    reason: str = ""
    quantity: str = ""
    member_check: bool = False
    forces: Optional[Dict[str, float]] = None
    to_reinforce: bool = False

    def __post_init__(self):
        if self.quantity not in QUANTITIES:
            raise ValueError(f"Check '{self.name}' ({self.clause}): quantity '{self.quantity}' is not "
                             f"one of {QUANTITIES}")
        if self.ratio is not None:
            r = float(self.ratio)
            if not math.isfinite(r) or r < 0.0:
                raise ValueError(f"Check '{self.name}' ({self.clause}): ratio must be a finite number "
                                 f">= 0, got {self.ratio}")
            self.ratio = r
        elif not self.reason:
            raise ValueError(f"Check '{self.name}' ({self.clause}): a check without a ratio must give "
                             "the reason why it is not supported")

    @staticmethod
    def not_supported(name: str, clause: str, reason: str, **kw) -> "CheckResult":
        return CheckResult(name, clause, None, reason=reason, **kw)

    @property
    def status(self) -> str:
        if self.ratio is None:
            return NEEDS_STEEL if self.to_reinforce else NOT_SUPPORTED
        return PASS if self.ratio <= 1.0 else FAIL

    def to_dict(self) -> dict:
        d = dict(asdict(self), status=self.status)
        for k, default in (("quantity", ""), ("member_check", False), ("forces", None), ("to_reinforce", False)):
            if d[k] == default:
                del d[k]
        return d

    @staticmethod
    def from_dict(d: dict) -> "CheckResult":
        names = {f.name for f in fields(CheckResult)}
        return CheckResult(**{k: v for k, v in d.items() if k in names})


@dataclass
class MemberResult:
    """Result of all checks of one member. inputs: the data the checks used, in N, mm, MPa
    (length, section, material, design), filled in by ``check_members``."""

    frame: str
    code: str
    checks: List[CheckResult]
    inputs: Optional[Dict[str, object]] = None

    def __post_init__(self):
        if not self.checks:
            raise ValueError(f"Frame '{self.frame}' ({self.code}): no check was made")

    @property
    def status(self) -> str:
        if any(c.status == NOT_SUPPORTED for c in self.checks):
            return NOT_SUPPORTED
        if any(c.status == FAIL for c in self.checks):
            return FAIL
        return NEEDS_STEEL if any(c.status == NEEDS_STEEL for c in self.checks) else PASS

    @property
    def governing(self) -> Optional[CheckResult]:
        """Check with the largest ratio (None if no check could be made)."""
        done = [c for c in self.checks if c.ratio is not None]
        return max(done, key=lambda c: c.ratio) if done else None

    @property
    def ratio(self) -> Optional[float]:
        g = self.governing
        return None if g is None else g.ratio

    @property
    def reason(self) -> str:
        """Reasons of the checks that are not supported (empty if all were made)."""
        out = []
        for c in self.checks:
            if c.status == NOT_SUPPORTED and c.reason not in out:
                out.append(c.reason)
        return "; ".join(out)

    @property
    def needed(self) -> str:
        """The reinforcement that the checks ask for (empty when all of it was given)."""
        return "; ".join(dict.fromkeys(c.reason for c in self.checks if c.status == NEEDS_STEEL))

    def to_dict(self) -> dict:
        g = self.governing
        d = {
            "frame": self.frame, "code": self.code, "status": self.status, "ratio": self.ratio,
            "governing_check": None if g is None else g.name,
            "clause": None if g is None else g.clause,
            "combination": None if g is None else g.combination,
            "station": None if g is None else g.station,
            "reason": self.reason,
            "checks": [c.to_dict() for c in self.checks],
        }
        if self.inputs is not None:
            d["inputs"] = self.inputs
        return d

    @staticmethod
    def from_dict(d: dict) -> "MemberResult":
        return MemberResult(d["frame"], d["code"], [CheckResult.from_dict(c) for c in d["checks"]],
                            d.get("inputs"))


@dataclass
class DesignReport:
    """Results of one design code for the checked members, in model order.

    model, basis, parameters (nationally determined parameters or resistance factors of the code),
    combinations (checked design combinations), version and date: header of the design report.
    definitions: name of each of these combinations -> its load cases with their factors, as text; also of the combinations
    that they contain."""

    code: str
    units: str
    members: Dict[str, MemberResult]
    model: str = ""
    basis: str = ""
    parameters: Dict[str, object] = field(default_factory=dict)
    combinations: List[str] = field(default_factory=list)
    version: str = ""
    date: str = ""
    definitions: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"code": self.code, "model_units": self.units, "design_units": "N, mm, MPa",
                "model": self.model, "basis": self.basis, "parameters": dict(self.parameters),
                "combinations": list(self.combinations), "definitions": dict(self.definitions), "version": self.version, "date": self.date,
                "members": [m.to_dict() for m in self.members.values()]}

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)

    @staticmethod
    def from_dict(d: dict) -> "DesignReport":
        """Inverse of ``to_dict`` (statuses and governing checks are worked out again)."""
        return DesignReport(d["code"], d["model_units"],
                            {m["frame"]: MemberResult.from_dict(m) for m in d["members"]},
                            **{k: d[k] for k in ("model", "basis", "parameters", "combinations",
                                                 "version", "date", "definitions") if k in d})

    @staticmethod
    def from_json(text: str) -> "DesignReport":
        return DesignReport.from_dict(json.loads(text))
