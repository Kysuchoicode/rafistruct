"""Frame sections that vary along the member (ROADMAP 13.16).

A section is a row of segments from end i to end j. Each goes from a start section to an end section. A, As2, As3 and J vary linearly
between them; EI33 and EI22 so that their first, second or third root varies linearly (CSI Analysis Reference Manual, "The Frame
Element", "Non-Prismatic Sections"). Checked with closed forms and OpenSees
(tests/test_nonprismatic.py, tests/test_vs_opensees.py). Lengths are absolute, or relative: these share what is left of the member.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Dict, List, Sequence

import numpy as np

if TYPE_CHECKING:
    from .model import Model, Section

DEGREES = (1, 2, 3)
VARIATIONS = ("Linear", "Parabolic", "Cubic")
_PROPS = ("A", "As2", "As3", "J", "I2", "I3")


@dataclass
class Segment:
    start: str                  # names of prismatic sections
    end: str
    length: float = 1.0
    relative: bool = True       # length is a share of what the absolute lengths leave
    ei33: int = 1               # 1 linear, 2 parabolic, 3 cubic
    ei22: int = 1

    def __post_init__(self):
        self.length = float(self.length)
        if not (math.isfinite(self.length) and self.length > 0.0):
            raise ValueError(f"the length of a segment must be > 0, got {self.length}")
        for k in ("ei33", "ei22"):
            v = getattr(self, k)
            if v not in DEGREES:
                raise ValueError(f"the variation of {k.upper()} must be 1, 2 or 3, got {v!r}")
            setattr(self, k, int(v))


@dataclass
class NonprismaticSection:
    name: str
    segments: List[Segment] = field(default_factory=list)

    def __post_init__(self):
        try:
            self.segments = [s if isinstance(s, Segment) else Segment(**s) for s in self.segments]
        except ValueError as exc:
            raise ValueError(f"Section '{self.name}': {exc}") from None
        if not self.segments:
            raise ValueError(f"Section '{self.name}': a section that varies needs at least one segment")

    def used(self) -> List[str]:
        """Names of the prismatic sections in it."""
        return list(dict.fromkeys(n for s in self.segments for n in (s.start, s.end)))


def check(sec: NonprismaticSection, sections: Dict[str, "Section"]) -> None:
    who = f"Section '{sec.name}'"
    if sec.name in sections:
        raise ValueError(f"{who}: there is already a section with this name")
    for n in sec.used():
        if n not in sections:
            raise KeyError(f"{who}: section '{n}' does not exist")
    parts = [sections[n] for n in sec.used()]
    if len({s.material for s in parts}) > 1:
        raise ValueError(f"{who}: its sections have different materials")
    for s in parts:
        if any(s.shear_centre):
            raise ValueError(f"{who}: section '{s.name}' has its shear centre away from the centroid (channel): not supported here")
        if s.I23:
            raise ValueError(f"{who}: section '{s.name}' has a product of inertia I23 (angle): not supported here")
    for g in sec.segments:
        a, b = sections[g.start], sections[g.end]
        if any((getattr(a, k) > 0.0) != (getattr(b, k) > 0.0) for k in ("As2", "As3")):
            raise ValueError(f"{who}: only one of the sections '{a.name}' and '{b.name}' has a shear area")


@dataclass
class Part:
    """One segment on a member: from x0 to x1."""

    x0: float
    x1: float
    a: "Section"
    b: "Section"
    n3: int
    n2: int

    def at(self, x: float) -> float:
        return min(max((x - self.x0) / (self.x1 - self.x0), 0.0), 1.0)

    def values(self, x: float) -> np.ndarray:
        """A, As2, As3, J, I2, I3."""
        t = self.at(x)

        def law(k, n):
            p, q = getattr(self.a, k), getattr(self.b, k)
            return p if p == q else (p ** (1.0 / n) * (1.0 - t) + q ** (1.0 / n) * t) ** n
        return np.array([law(k, {"I2": self.n2, "I3": self.n3}.get(k, 1)) for k in _PROPS])

    def shape_at(self, x: float) -> "Section":
        """The section with the dimensions at x, for the drawing and the design. Without dimensions, or between two different
        shapes: one that has the properties only."""
        t, a, b = self.at(x), self.a, self.b
        if t == 0.0 or a is b:
            return a
        if t == 1.0:
            return b
        name = f"{a.name} - {b.name} ({t:.4g})"
        if a.shape == b.shape and a.dims and b.dims and set(a.dims) == set(b.dims):
            make = getattr(type(a), {"I": "i_shape"}.get(a.shape, a.shape))
            return make(name, a.material, **{k: (1.0 - t) * v + t * b.dims[k] for k, v in a.dims.items()})
        return type(a)(name, a.material, **{k: float(v) for k, v in zip(_PROPS, self.values(x))})

    def section_at(self, x: float) -> "Section":
        """As shape_at, with the properties the analysis uses there."""
        s = self.shape_at(x)
        if s is self.a or s is self.b:
            return s
        return replace(s, **{k: float(v) for k, v in zip(_PROPS, self.values(x))})


class Profile:
    """The section on a member of length L."""

    def __init__(self, sec: NonprismaticSection, sections: Dict[str, "Section"], L: float):
        fixed = sum(s.length for s in sec.segments if not s.relative)
        share = sum(s.length for s in sec.segments if s.relative)
        rest = L - fixed
        if rest < -1e-9 * L or (share and rest <= 1e-9 * L) or (not share and rest > 1e-9 * L):
            raise ValueError(f"section '{sec.name}': its absolute lengths add up to {fixed:g}, which does not fit the length {L:g} of the "
                             "frame")
        self.name, self.L, self.parts = sec.name, L, []
        x = 0.0
        for k, s in enumerate(sec.segments):
            x1 = L if k == len(sec.segments) - 1 else x + (s.length / share * rest if s.relative else s.length)
            self.parts.append(Part(x, x1, sections[s.start], sections[s.end], s.ei33, s.ei22))
            x = x1

    @property
    def breaks(self) -> List[float]:
        return [p.x0 for p in self.parts] + [self.L]

    def parts_at(self, x: float) -> List[Part]:
        """The segment at x; both where two segments meet."""
        eps = 1e-9 * self.L
        return [p for p in self.parts if p.x0 - eps <= x <= p.x1 + eps]

    def values(self, x: float) -> np.ndarray:
        return self.parts_at(x)[0].values(x)

    def grid(self) -> List[float]:
        """Positions between which no property changes by more than a factor of 2, for the numerical integration."""
        def halves(p, a, b, depth):
            u, v = p.values(a), p.values(b)
            on = u > 0.0
            if depth == 0 or np.all(np.maximum(u[on], v[on]) <= 2.0 * np.minimum(u[on], v[on])):
                return [b]
            m = 0.5 * (a + b)
            return halves(p, a, m, depth - 1) + halves(p, m, b, depth - 1)
        return [0.0] + [x for p in self.parts for x in halves(p, p.x0, p.x1, 30)]


def split(model: "Model", name: str, L: float, xs: Sequence[float]) -> List[str]:
    """Sections for the pieces of a member of length L cut at xs = [0, ..., L], so that every piece keeps its shape. Adds what is
    missing to the model and returns the names."""
    prof, out = Profile(model.nonprismatic[name], model.sections, L), []
    eps = 1e-9 * L

    def end(p: Part, x: float) -> str:
        s = p.section_at(x)
        old = model.sections.get(s.name)
        if old is not None and old is not s and replace(old) != s:
            k = 2
            while f"{s.name} #{k}" in model.sections:
                k += 1
            s = replace(s, name=f"{s.name} #{k}")
        if s.name not in model.sections:
            model.add_section(s)
        return s.name
    for a, b in zip(xs[:-1], xs[1:]):
        segs = []
        for p in prof.parts:
            lo, hi = max(a, p.x0), min(b, p.x1)
            if hi - lo > eps:
                segs.append(Segment(end(p, lo), end(p, hi), hi - lo, True, p.n3, p.n2))
        if all(s.start == s.end == segs[0].start for s in segs):
            out.append(segs[0].start)
            continue
        same = [n for n, x in model.nonprismatic.items() if x.segments == segs]
        k = 1
        while f"{name}-{k}" in model.nonprismatic or f"{name}-{k}" in model.sections:
            k += 1
        out.append(same[0] if same else model.add_nonprismatic(f"{name}-{k}", segs).name)
    return out
