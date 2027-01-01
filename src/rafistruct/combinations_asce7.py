"""Load combinations for strength design to ASCE/SEI 7-16, 2.3.1 "Basic Combinations" (roadmap step 15.4).

Every load case with an ``action_asce7`` (``model.ActionASCE7``) takes part:

    1. 1.4 D
    2. 1.2 D + 1.6 L + 0.5 (Lr or S or R)
    3. 1.2 D + 1.6 (Lr or S or R) + (L or 0.5 W)
    4. 1.2 D + 1.0 W + L + 0.5 (Lr or S or R)
    5. 0.9 D + 1.0 W

Exception 1: the factor on L in combinations 3 and 4 may be 0.5 where the unreduced design live load is not above 100 psf
(4.79 kPa), except garages and areas of public assembly; it is a value of each live load, 1.0 unless given. W is the wind load at
strength level. As 2.3.1 asks, combinations in which one or more of the loads do not act are written too, except those
without the load that gives the combination its purpose (2: L; 3: the roof load; 4 and 5: W), which the others cover.

Not covered: fluids F (their factor is that of D in 1 to 5: give them the type of D), soil H (2.3.1), self-straining T
(2.3.4), flood and ice (2.3.2, 2.3.3), earthquake (2.3.6), general structural integrity (2.6) and allowable stress design (2.4).
ASCE 7 gives no load combinations for deflection limits in its mandatory part (commentary, Appendix CC); none are written.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Tuple

from . import combinations_common as common
from .model import ActionASCE7, Combination, Model

BASIS = "ASCE7"

LOAD_KINDS: Dict[str, Tuple[ActionASCE7, str]] = {
    "Dead load D": (ActionASCE7("dead"), "3.1"),
    "Live load L": (ActionASCE7("live"), "4.3"),
    "Live load L up to 100 psf (4.79 kPa), no garage or public assembly": (ActionASCE7("live", live_factor=0.5), "2.3.1 Exception 1"),
    "Roof live load Lr": (ActionASCE7("roof_live"), "4.8"),
    "Snow load S": (ActionASCE7("snow"), "7"),
    "Rain load R": (ActionASCE7("rain"), "8"),
    "Wind load W (strength level)": (ActionASCE7("wind", group="WIND"), "26 to 31"),
}


@dataclass(frozen=True)
class CombinationSettings:
    """limit: largest number of combinations."""

    limit: int = 2000


def generate(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """The combinations of the load cases with an action. They are not added to the model."""
    s = settings or CombinationSettings()
    common.check_cases(model, "action_asce7")
    dead = [n for n, lc in model.load_cases.items() if lc.action_asce7 and lc.action_asce7.type == "dead"]
    live = list(common.acting(common.loads(model, "action_asce7", "live")))
    wind = list(common.acting(common.loads(model, "action_asce7", "wind")))
    # Lr or S or R: loads of one of the three types
    roof = [[]] + [c for kind in ("roof_live", "snow", "rain") for c in common.acting(common.loads(model, "action_asce7", kind)) if c]
    if not (dead or len(live) > 1 or len(wind) > 1 or len(roof) > 1):
        raise ValueError("No load case has a load type of ASCE 7")

    def D(f: float) -> Dict[str, float]:
        return {n: f for n in dead}

    def times(f: float, cases: common.Cases) -> Dict[str, float]:
        return {n: f for n, _ in cases}

    def companion_live(cases: common.Cases) -> Dict[str, float]:
        return {n: a.live_factor for n, a in cases}                 # 1.0, or 0.5 by Exception 1

    def rows() -> Iterator[Dict[str, float]]:
        yield D(1.4)                                                                            # 1
        for l in live[1:]:
            for r in roof:
                yield {**D(1.2), **times(1.6, l), **times(0.5, r)}                              # 2
        for r in roof[1:]:
            for l in live:
                yield {**D(1.2), **times(1.6, r), **companion_live(l)}                          # 3 with L
            for w in wind[1:]:
                yield {**D(1.2), **times(1.6, r), **times(0.5, w)}                              # 3 with W
        for w in wind[1:]:
            for l in live:
                for r in roof:
                    yield {**D(1.2), **times(1.0, w), **companion_live(l), **times(0.5, r)}     # 4
        for w in wind[1:]:
            yield {**D(0.9), **times(1.0, w)}                                                   # 5

    out: List[Combination] = []
    common.write(out, model, "ASCE-U", BASIS, rows(), s.limit)
    return out


GENERATED = re.compile(r"ASCE-U\d+")


def replace_combinations(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """Write the generated combinations into the model, in place of those of an earlier run (names ASCE-U1 ...).
    Other combinations stay."""
    return common.replace(model, generate(model, settings), GENERATED)
