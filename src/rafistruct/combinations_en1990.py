"""Load combinations to EN 1990:2002+A1 (roadmap step 15.4).

Every load case with an ``action_en1990`` (``model.ActionEN1990``) takes part. Linear combinations:

- ultimate limit state, persistent and transient situations, strength (STR, Table A1.2(B)): (6.10), or the less favourable
  of (6.10a) and (6.10b), 6.4.3.2(3):
      (6.10)   sum gamma_G G + gamma_Q Q1 + sum gamma_Q psi_0 Qi
      (6.10a)  sum gamma_G G + gamma_Q psi_0 Q1 + sum gamma_Q psi_0 Qi
      (6.10b)  sum xi gamma_G G + gamma_Q Q1 + sum gamma_Q psi_0 Qi         (xi on unfavourable permanent actions only)
- serviceability (6.5.3, Table A1.4), not for the member checks: characteristic (6.14b) G + Q1 + sum psi_0 Qi, frequent
  (6.15b) G + psi_1 Q1 + sum psi_2 Qi, quasi-permanent (6.16b) G + sum psi_2 Qi.

Every variable action is tried as the leading one Q1 and is also left out, because it may act favourably (gamma_Q = 0).
Permanent actions: all with gamma_G,sup, or all with gamma_G,inf. Imposed loads on roofs do not act together with snow or
wind (EN 1991-1-1 3.3.2(1)). gamma, xi and psi are nationally determined; the defaults are the recommended values.

Not covered: loss of equilibrium (EQU, Table A1.2(A)) and geotechnical sets (Table A1.2(C)), accidental (6.11) and seismic
(6.12) situations, prestress, the reduction factors of imposed loads (EN 1991-1-1 6.3.1.2; to be included in the loads).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Tuple

from . import combinations_common as common
from .model import ActionEN1990, Combination, Model

BASIS = "EN1990"
EXPRESSIONS = ("6.10", "6.10a/b")

# Usual loads: label -> (action, source of the values). Recommended psi of EN 1990:2002 Table A1.1
LOAD_KINDS: Dict[str, Tuple[ActionEN1990, str]] = {
    "Permanent": (ActionEN1990("permanent"), "4.1.1"),
    "Imposed, A: domestic, residential": (ActionEN1990("imposed", 0.7, 0.5, 0.3), "Table A1.1"),
    "Imposed, B: offices": (ActionEN1990("imposed", 0.7, 0.5, 0.3), "Table A1.1"),
    "Imposed, C: congregation areas": (ActionEN1990("imposed", 0.7, 0.7, 0.6), "Table A1.1"),
    "Imposed, D: shopping": (ActionEN1990("imposed", 0.7, 0.7, 0.6), "Table A1.1"),
    "Imposed, E: storage": (ActionEN1990("imposed", 1.0, 0.9, 0.8), "Table A1.1"),
    "Traffic, F: vehicles up to 30 kN": (ActionEN1990("imposed", 0.7, 0.7, 0.6), "Table A1.1"),
    "Traffic, G: vehicles 30 to 160 kN": (ActionEN1990("imposed", 0.7, 0.5, 0.3), "Table A1.1"),
    "Imposed, H: roofs": (ActionEN1990("roof", 0.0, 0.0, 0.0), "Table A1.1"),
    "Snow, altitude up to 1000 m": (ActionEN1990("snow", 0.5, 0.2, 0.0), "Table A1.1"),
    "Snow, altitude above 1000 m; Nordic countries": (ActionEN1990("snow", 0.7, 0.5, 0.2), "Table A1.1"),
    "Wind": (ActionEN1990("wind", 0.6, 0.2, 0.0, group="WIND"), "Table A1.1"),
    "Temperature (not fire)": (ActionEN1990("other", 0.6, 0.5, 0.0), "Table A1.1"),
}


@dataclass(frozen=True)
class CombinationSettings:
    """expression: "6.10" or "6.10a/b" (6.4.3.2(3)). gamma_g_sup, gamma_g_inf, gamma_q, xi: recommended values of Table A1.2(B).
    favourable: also write the combinations with favourable permanent actions. serviceability: also write the
    serviceability combinations. limit: largest number of combinations."""

    expression: str = "6.10"
    gamma_g_sup: float = 1.35
    gamma_g_inf: float = 1.0
    gamma_q: float = 1.5
    xi: float = 0.85
    favourable: bool = True
    serviceability: bool = True
    limit: int = 2000

    def check(self) -> "CombinationSettings":
        if self.expression not in EXPRESSIONS:
            raise ValueError(f"Expression '{self.expression}' is not one of {EXPRESSIONS}")
        for name, low, high in (("gamma_g_sup", 1.0, 3.0), ("gamma_g_inf", 0.0, 1.0), ("gamma_q", 1.0, 3.0), ("xi", 0.0, 1.0)):
            v = getattr(self, name)
            if not low <= v <= high or v == 0.0:
                raise ValueError(f"{name} must be between {low:g} and {high:g}, and not zero, got {v}")
        return self


def _choices(variable: List[common.Cases]) -> Iterator[Tuple[Optional[str], common.Cases]]:
    """(leading case, acting loads) of every combination of variable actions; no leading case when none acts."""
    for chosen in common.acting(variable):
        types = {a.type for _, a in chosen}
        if "roof" in types and types & {"snow", "wind"}:            # EN 1991-1-1 3.3.2(1)
            continue
        if not chosen:
            yield None, chosen
        for lead, _ in chosen:
            yield lead, chosen


def generate(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """The combinations of the load cases with an action. They are not added to the model."""
    s = (settings or CombinationSettings()).check()
    common.check_cases(model, "action_en1990")
    permanent = [n for n, lc in model.load_cases.items() if lc.action_en1990 and lc.action_en1990.type == "permanent"]
    variable = common.loads(model, "action_en1990", "imposed", "roof", "snow", "wind", "other")
    if not (permanent or variable):
        raise ValueError("No load case has a load type of EN 1990")
    choices = list(_choices(variable))

    def ultimate(xi: float, leading: bool) -> Iterator[Dict[str, float]]:
        """(6.10) with xi = 1; (6.10b) with xi; (6.10a) without a leading action (psi_0 on every variable action)."""
        for g in [xi * s.gamma_g_sup] + ([s.gamma_g_inf] if s.favourable and permanent else []):
            for lead, chosen in choices:
                yield {**{n: g for n in permanent},
                       **{n: s.gamma_q * (1.0 if leading and n == lead else a.psi0) for n, a in chosen}}

    def service(leading: Optional[str], other: str) -> Iterator[Dict[str, float]]:
        for lead, chosen in choices:
            yield {**{n: 1.0 for n in permanent},
                   **{n: (1.0 if leading == "full" else a.psi1) if leading and n == lead else getattr(a, other) for n, a in chosen}}

    out: List[Combination] = []
    if s.expression == "6.10":
        common.write(out, model, "EN-ULS", BASIS, ultimate(1.0, True), s.limit)                 # (6.10)
    else:
        common.write(out, model, "EN-ULSA", BASIS, ultimate(1.0, False), s.limit)               # (6.10a)
        common.write(out, model, "EN-ULSB", BASIS, ultimate(s.xi, True), s.limit)               # (6.10b)
    if s.serviceability:
        common.write(out, model, "EN-CHAR", None, service("full", "psi0"), s.limit)             # (6.14b)
        common.write(out, model, "EN-FREQ", None, service("psi1", "psi2"), s.limit)             # (6.15b)
        common.write(out, model, "EN-QP", None, service(None, "psi2"), s.limit)                 # (6.16b)
    return out


GENERATED = re.compile(r"EN-(ULS|ULSA|ULSB|CHAR|FREQ|QP)\d+")


def replace_combinations(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """Write the generated combinations into the model, in place of those of an earlier run (names EN-ULS1,
    EN-ULSA1, EN-ULSB1, EN-CHAR1, EN-FREQ1, EN-QP1 ...). Other combinations stay."""
    return common.replace(model, generate(model, settings), GENERATED)
