"""Load combinations to TCVN 2737:2023 "Loads and actions" (roadmap step 13.1b).

Every load case with an ``action`` (``model.LoadAction``) takes part. The generator writes linear
combinations, clause 6.2:

- basic (1): Cm = gamma_n (sum gamma_f G + sum gamma_f psi_L QL + sum gamma_f psi_t Qt);
- special (2): Ca = sum gamma_f G + sum gamma_f psi_L QL + sum gamma_f psi_t Qt + Ad, with one special
  load at a time and without gamma_n;
- serviceability: (1) with gamma_f = 1.0 (4.2b) and gamma_n = 1.0 (H.3), and the same with the
  short-term loads at their reduced values as long-term loads (5.4h). Not for the strength checks.

Combination factors: psi_L = 1.0 for the leading long-term load, 0.95 for the others (6.3);
psi_t = 1.0, 0.9, 0.7, 0.7 ... in basic (6.4) and 0.5, 0.3, 0.3 ... in special combinations (6.5).
Which load leads depends on the member, so every load is tried in every place. Each variable load is
also left out, because it may act favourably. Permanent loads: all with gamma_f, or all with the
factor for favourable action (0.9, 7.3).

The full and the reduced value of a short-term load never act together (6.2, NOTE 2). The reduced value is
only tried where it can be larger than psi_t times the full value.

Not covered: the factors psi_t of several cranes (9.18), the area reductions phi_1 to phi_4 (6.7, 6.8;
to be included in the loads), and seismic combinations, which 6.3 leaves to TCVN 9386.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from . import combinations_common as common
from .model import Combination, LoadAction, Model

BASIS = "TCVN2737"

PSI_L = (1.0, 0.95)                      # 6.3
PSI_T_BASIC = (1.0, 0.9, 0.7)            # 6.4
PSI_T_SPECIAL = (0.5, 0.3)               # 6.5

GAMMA_N = {"C1": 0.87, "C2": 1.00, "C3": 1.15}      # Table H.1, smallest values by consequence class

# Usual loads: label -> (action, clause of the load factor)
LOAD_KINDS: Dict[str, Tuple[LoadAction, str]] = {
    "Self-weight: steel": (LoadAction("permanent", 1.05), "Table 1, 1a"),
    "Self-weight: concrete (above 1600 kg/m³), masonry, wood": (LoadAction("permanent", 1.1), "Table 1, 1b"),
    "Finishes, light concrete: made in a factory": (LoadAction("permanent", 1.2), "Table 1, 1c"),
    "Finishes, light concrete: made on site": (LoadAction("permanent", 1.3), "Table 1, 1c"),
    "Soil: natural": (LoadAction("permanent", 1.1), "Table 1, 2a"),
    "Soil: fill": (LoadAction("permanent", 1.15), "Table 1, 2b"),
    "Temporary partitions": (LoadAction("long_term", 1.2), "8.3.5b"),
    "Fixed equipment": (LoadAction("long_term", 1.05), "Table 3, 1"),
    "Stored materials, book stores": (LoadAction("long_term", 1.2), "Table 3, 5 and 6"),
    "Floor and roof live load, areas of Table 4": (LoadAction("short_term", 1.3, reduced=0.35), "8.3.5a, 8.3.3"),
    "Live load, areas B5 and H (maintenance)": (LoadAction("short_term", 1.3), "8.3.5a, 8.3.3"),
    "Car park, area F (vehicles up to 30 kN)": (LoadAction("short_term", 1.2, reduced=0.6), "8.5.5, 8.5.4"),
    "Car park, area G (30 to 160 kN)": (LoadAction("short_term", 1.2, reduced=0.35), "8.5.5, 8.5.4"),
    "Horizontal load on handrails": (LoadAction("short_term", 1.2), "8.3.5c"),
    "Crane": (LoadAction("short_term", 1.2), "9.8"),
    "Wind": (LoadAction("short_term", 2.1, group="WIND"), "10.1.6, 6.6a"),
    "Special load given as design value": (LoadAction("special", 1.0), "4.3"),
}


@dataclass(frozen=True)
class CombinationSettings:
    """gamma_n: importance factor (Annex H), used once, here, and not again in the member checks.
    favourable: also write the combinations with favourable permanent loads (7.3).
    serviceability: also write the combinations of the second group of limit states.
    limit: largest number of combinations."""

    gamma_n: float = 1.0
    favourable: bool = True
    serviceability: bool = True
    limit: int = 2000

    def check(self) -> "CombinationSettings":
        # Table H.1 gives smallest values; 0.87 is the smallest of them
        if not GAMMA_N["C1"] <= self.gamma_n <= 2.0:
            raise ValueError(f"gamma_n must be between {GAMMA_N['C1']} (TCVN 2737:2023 Table H.1) and 2, "
                             f"got {self.gamma_n}")
        return self


Load = Tuple[Tuple[str, float], ...]     # alternatives (case, factor), of which one acts


def _psi(values: Sequence[float], rank: int) -> float:
    return values[min(rank, len(values) - 1)]


def _ranked(loads: Sequence[Load], psi: Sequence[float]) -> Iterator[Dict[str, float]]:
    """Every choice of acting loads, of their alternatives, and of the loads in the places with their own
    factor; the loads of the remaining places have the last factor of psi."""
    places = len(psi) - 1
    for n in range(len(loads) + 1):
        for acting in itertools.combinations(range(len(loads)), n):
            for lead in itertools.permutations(acting, min(places, n)):
                for alt in itertools.product(*(loads[i] for i in acting)):
                    yield {case: factor * _psi(psi, lead.index(i) if i in lead else places)
                           for i, (case, factor) in zip(acting, alt)}


def _loads(model: Model, kind: str) -> List[List[Tuple[str, LoadAction]]]:
    """Loads of one type; the cases of a group are one load."""
    out: Dict[object, List[Tuple[str, LoadAction]]] = {}
    for name, lc in model.load_cases.items():
        if lc.action is not None and lc.action.type == kind:
            out.setdefault(("group", lc.action.group) if lc.action.group else ("case", name), []).append(
                (name, lc.action))
    return list(out.values())


def cases_without_action(model: Model) -> List[str]:
    """Load cases that are in no generated combination."""
    return [n for n, lc in model.load_cases.items() if lc.action is None]


def _check(model: Model) -> None:
    kinds: Dict[str, str] = {}
    for name, lc in model.load_cases.items():
        a = lc.action
        if a is None:
            continue
        a.check(name)
        if lc.analysis != "linear":
            raise ValueError(f"Load case '{name}': the results of a nonlinear case cannot be combined with factors")
        if a.group and kinds.setdefault(a.group, a.type) != a.type:
            raise ValueError(f"Load case '{name}': group '{a.group}' holds loads of different types")


def generate(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """The combinations of the load cases with an action. They are not added to the model."""
    s = (settings or CombinationSettings()).check()
    _check(model)
    G = [x for load in _loads(model, "permanent") for x in load]
    QL, QT, A = (_loads(model, k) for k in ("long_term", "short_term", "special"))
    if not (G or QL or QT or A):
        raise ValueError("No load case has a load type of TCVN 2737:2023")
    out: List[Combination] = []

    def write(prefix: str, basis: Optional[str], rows: Iterator[Dict[str, float]]) -> None:
        seen, k = set(), 0
        for factors in rows:
            key = tuple(sorted(factors.items()))
            if not factors or key in seen:
                continue
            seen.add(key)
            k += 1
            out.append(Combination(f"{prefix}{k}", {c: factors[c] for c in model.load_cases if c in factors},
                                   "linear", basis))
            if len(out) > s.limit:
                raise ValueError(f"More than {s.limit} combinations. Put loads that always act together in one load "
                                 "case, and alternatives of one load in a group")

    def variable(psi_t: Sequence[float], ultimate: bool) -> Iterator[Dict[str, float]]:
        """Long-term and short-term loads with their combination factors."""
        def load(cases, reduced=False) -> Load:
            return tuple((n, (a.gamma_f if ultimate else 1.0) * (a.reduced if reduced else 1.0)) for n, a in cases)
        # the reduced value (a long-term load, 5.4h) can only govern if it is above the smallest psi_t
        smallest = _psi(psi_t, len(QT) - 1)
        low = [i for i, cases in enumerate(QT) if all(a.reduced for _, a in cases)
               and max(a.reduced for _, a in cases) > smallest]
        for n in range(len(low) + 1):
            for reduced in itertools.combinations(low, n):
                long = [load(c) for c in QL] + [load(QT[i], True) for i in reduced]
                short = [load(c) for i, c in enumerate(QT) if i not in reduced]
                for ql in _ranked(long, PSI_L):
                    if any(not any(case in ql for case, _ in QT[i]) for i in reduced):
                        continue                    # the same as without this load
                    for qt in _ranked(short, psi_t):
                        yield {**ql, **qt}

    permanent = [{n: a.gamma_f for n, a in G}]
    if s.favourable and G:
        permanent.append({n: min(a.gamma_fav, a.gamma_f) for n, a in G})        # 7.3

    write("TCVN-B", BASIS, ({c: s.gamma_n * f for c, f in {**g, **q}.items()}               # (1)
                            for g in permanent for q in variable(PSI_T_BASIC, True)))
    write("TCVN-S", BASIS, ({**g, **q, case: a.gamma_f}                                     # (2)
                            for load in A for case, a in load
                            for g in permanent for q in variable(PSI_T_SPECIAL, True)))
    if s.serviceability:
        dead = {n: 1.0 for n, _ in G}
        write("TCVN-SLS", None, ({**dead, **q} for q in variable(PSI_T_BASIC, False)))
        low = [tuple((n, a.reduced) for n, a in cases if a.reduced) for cases in QT]
        long = [tuple((n, 1.0) for n, _ in c) for c in QL] + [x for x in low if x]
        write("TCVN-SLSL", None, ({**dead, **q} for q in _ranked(long, PSI_L)))
    return out


GENERATED = re.compile(r"TCVN-(B|S|SLS|SLSL)\d+")


def replace_combinations(model: Model, settings: Optional[CombinationSettings] = None) -> List[Combination]:
    """Write the generated combinations into the model, in place of those of an earlier run (names
    TCVN-B1, TCVN-S1, TCVN-SLS1, TCVN-SLSL1 ...). Other combinations stay."""
    return common.replace(model, generate(model, settings), GENERATED)
