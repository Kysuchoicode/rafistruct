"""Steps shared by the combination generators (TCVN 2737, EN 1990, ASCE 7); no rule of a code is here."""
from __future__ import annotations

import itertools
from typing import Dict, Iterable, Iterator, List, Optional, Pattern, Sequence, Tuple

from .model import Combination, Model

Cases = List[Tuple[str, object]]         # (load case, its action): alternatives of one load, of which one acts


def check_cases(model: Model, attribute: str) -> None:
    """Every case with an action can be combined, and the cases of a group are of one type."""
    kinds: Dict[str, str] = {}
    for name, lc in model.load_cases.items():
        a = getattr(lc, attribute)
        if a is None:
            continue
        a.check(name)
        if lc.analysis != "linear":
            raise ValueError(f"Load case '{name}': the results of a nonlinear case cannot be combined with factors")
        if a.group and kinds.setdefault(a.group, a.type) != a.type:
            raise ValueError(f"Load case '{name}': group '{a.group}' holds loads of different types")


def definition(c: Combination) -> str:
    """The combination written out: "1.35 DEAD + 1.5 LIVE - 0.9 WIND", "largest and smallest of: C1; 1.2 C2"."""
    terms = [(f, "" if abs(f) == 1.0 else f"{abs(f):.6g} ", name) for name, f in c.factors.items()]
    if c.kind == "envelope":
        return "largest and smallest of: " + "; ".join(("-" if f < 0.0 else "") + k + name for f, k, name in terms)
    text = " ".join(("- " if f < 0.0 else "+ ") + k + name for f, k, name in terms)
    return text[2:] if text.startswith("+") else "-" + text[2:]


def loads(model: Model, attribute: str, *types: str) -> List[Cases]:
    """Loads of the given types; the cases of a group are one load."""
    out: Dict[object, Cases] = {}
    for name, lc in model.load_cases.items():
        a = getattr(lc, attribute)
        if a is not None and a.type in types:
            out.setdefault(("group", a.group) if a.group else ("case", name), []).append((name, a))
    return list(out.values())


def acting(items: Sequence[Cases]) -> Iterator[Cases]:
    """Every choice of acting loads and of their alternatives, the empty choice first."""
    for n in range(len(items) + 1):
        for chosen in itertools.combinations(items, n):
            for alternatives in itertools.product(*chosen):
                yield list(alternatives)


def write(out: List[Combination], model: Model, prefix: str, basis: Optional[str], rows: Iterable[Dict[str, float]], limit: int) -> None:
    """Add the different rows of factors to out as prefix1, prefix2 ...; factors of zero are left out."""
    seen, k = set(), 0
    for row in rows:
        factors = {c: row[c] for c in model.load_cases if row.get(c)}
        key = tuple(factors.items())
        if not factors or key in seen:
            continue
        seen.add(key)
        k += 1
        out.append(Combination(f"{prefix}{k}", factors, "linear", basis))
        if len(out) > limit:
            raise ValueError(f"More than {limit} combinations. Put loads that always act together in one load case, and "
                             "alternatives of one load in a group")


def replace(model: Model, new: List[Combination], generated: Pattern) -> List[Combination]:
    """Write new combinations into the model in place of those of an earlier run, whose names match generated.
    Other combinations stay."""
    names = {c.name for c in new}
    kept = {n: c for n, c in model.combinations.items() if not generated.fullmatch(n)}
    for c in kept.values():
        lost = [n for n in c.factors if generated.fullmatch(n) and n not in names]
        if lost:
            raise ValueError(f"Combination '{c.name}' uses '{lost[0]}', which would no longer exist")
    clash = names & set(model.load_cases)
    if clash:
        raise ValueError(f"The name '{sorted(clash)[0]}' is already used by a load case")
    model.combinations = kept
    for c in new:
        model.add_combination(c.name, c.factors, c.kind, c.basis)
    return new
