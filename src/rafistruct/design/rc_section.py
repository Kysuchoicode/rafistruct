"""Strength of rectangular reinforced concrete sections from strain compatibility (roadmap steps 3.5 to 3.8).

Shared by the concrete code modules. It holds only geometry and equilibrium: plane sections, a uniform
concrete stress over the part of the section near the most compressed point, elastic-perfectly plastic
bars. The concrete stress may also be a parabola followed by a constant. Every number that belongs to a code (stress block, strain limits, strength of the steel, reduction
of the resistance) comes from the code module as a ``StressBlock`` and a ``reduce`` function, with its clause
stated there.

Conventions: origin at the centroid of the concrete rectangle, coordinates (y2, y3) along the local axes 2
and 3, mm. In this module N is positive in COMPRESSION; M3 > 0 compresses the +2 face and M2 > 0 the +3
face. Stresses in MPa, forces in N, moments in N mm.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property
from typing import Callable, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import brentq
from scipy.spatial import ConvexHull


@dataclass(frozen=True)
class StressBlock:
    """What a code gives about the materials at the ultimate limit state.

    stress: uniform concrete stress; depth: depth of the block / depth of the neutral axis;
    eps_cu: strain of the most compressed fibre when part of the section is in tension;
    eps_c: greatest strain under pure compression, reached at the depth (1 - eps_c / eps_cu) h when the whole
    section is compressed (None: eps_cu is kept at the most compressed fibre);
    fyd, Es: strength and modulus of the bars; net_bars: subtract the concrete displaced by the bars.
    narrowing: factor on ``stress`` when the compressed zone gets narrower towards the most compressed fibre;
    parabola: strain where a second-degree parabola reaches ``stress`` and stays constant; None: the uniform
    block. With a parabola the whole compressed zone counts and ``depth`` and ``narrowing`` are not used.
    bilinear: the same with a straight line up to ``stress`` in place of the parabola;
    fyc: strength of the bars in compression (None: fyd); eps_su: greatest strain of the bars in tension (None: no limit);
    even: with the whole section compressed, the strain limit goes linearly with the ratio of the strains of the two edges
    from eps_cu (ratio 0) to eps_c (ratio 1).
    """

    stress: float
    depth: float
    eps_cu: float
    fyd: float
    Es: float
    eps_c: Optional[float] = None
    net_bars: bool = True
    narrowing: float = 1.0
    parabola: Optional[float] = None
    bilinear: Optional[float] = None
    fyc: Optional[float] = None
    eps_su: Optional[float] = None
    even: bool = False

    def __post_init__(self):
        if self.eps_su is not None and self.knee is None:
            raise ValueError("a strain limit of the bars needs a stress-strain relation of the concrete, not a uniform block")

    @property
    def knee(self) -> Optional[float]:
        """Strain from which the concrete stress is constant (None: uniform block)."""
        return self.parabola if self.bilinear is None else self.bilinear

    @property
    def compression(self) -> float:
        """Strength of the bars in compression."""
        return self.fyd if self.fyc is None else self.fyc

    def concrete(self, strain: float) -> float:
        """Stress of the parabola (or line) and constant relation (compression positive)."""
        if strain <= 0.0:
            return 0.0
        if self.bilinear is not None:
            return self.stress * min(strain / self.bilinear, 1.0)
        r = 1.0 - min(strain / self.parabola, 1.0)
        return self.stress * (1.0 - r * r)


class Bar(NamedTuple):
    y2: float
    y3: float
    area: float


class Point(NamedTuple):
    """Resistance for one position of the neutral axis. eps_t: strain of the bar farthest from the compressed
    fibre, tension positive; c: neutral axis depth; theta: direction of the compressed fibre (0 = face +2)."""

    N: float
    M2: float
    M3: float
    eps_t: float
    c: float
    theta: float


_GAUSS = ((-math.sqrt(0.6), 5.0 / 9.0), (0.0, 8.0 / 9.0), (math.sqrt(0.6), 5.0 / 9.0))
Reduce = Callable[[Point], Point]


def column_bars(depth: float, width: float, cover: float, n2: int, n3: int, diameter: float) -> List[Bar]:
    """Bars around the perimeter: n2 along each face parallel to axis 2, n3 along each face parallel to axis 3,
    corner bars counted on both; cover to the bar centre (``RebarLayout``)."""
    a = depth / 2.0 - cover
    b = width / 2.0 - cover
    if a <= 0.0 or b <= 0.0:
        raise ValueError(f"cover {cover:g} mm is not smaller than half the section ({depth:g} x {width:g} mm)")
    area = math.pi * diameter ** 2 / 4.0
    bars = [Bar(y2, y3, area) for y3 in (-b, b) for y2 in np.linspace(-a, a, n2)]
    bars += [Bar(y2, y3, area) for y2 in (-a, a) for y3 in np.linspace(-b, b, n3)[1:-1]]
    return [Bar(float(p), float(q), s) for p, q, s in bars]


@dataclass(frozen=True)
class RCSection:
    """Rectangle depth (axis 2) x width (axis 3) with bars."""

    depth: float
    width: float
    bars: Tuple[Bar, ...]
    block: StressBlock

    @cached_property
    def _corners(self) -> List[Tuple[float, float]]:
        a, b = self.depth / 2.0, self.width / 2.0
        return [(-a, -b), (a, -b), (a, b), (-a, b)]

    @property
    def Ag(self) -> float:
        return self.depth * self.width

    @cached_property
    def As(self) -> float:
        return sum(b.area for b in self.bars)

    def height(self, theta: float) -> float:
        """Size of the section across the neutral axis."""
        return self.depth * abs(math.cos(theta)) + self.width * abs(math.sin(theta))

    def _compressed(self, cs: float, sn: float, limit: float) -> Tuple[float, float, float]:
        """Area and first moments of the part of the rectangle with cs y2 + sn y3 >= limit."""
        poly = []
        pts = self._corners
        s = [cs * p + sn * q - limit for p, q in pts]
        for k in range(4):
            (p0, q0), (p1, q1) = pts[k], pts[(k + 1) % 4]
            s0, s1 = s[k], s[(k + 1) % 4]
            if s0 >= 0.0:
                poly.append((p0, q0))
            if (s0 >= 0.0) != (s1 >= 0.0):
                t = s0 / (s0 - s1)
                poly.append((p0 + t * (p1 - p0), q0 + t * (q1 - q0)))
        A = S2 = S3 = 0.0
        for k in range(len(poly)):
            (p0, q0), (p1, q1) = poly[k], poly[(k + 1) % len(poly)]
            w = p0 * q1 - p1 * q0
            A += w
            S2 += w * (p0 + p1)
            S3 += w * (q0 + q1)
        return A / 2.0, S2 / 6.0, S3 / 6.0

    def _integrate(self, cs: float, sn: float, limit: float, curvature: float) -> Tuple[float, float, float]:
        """Resultant and first moments of the parabola (or line) and constant stress over the part of the rectangle with
        u = cs y2 + sn y3 above the neutral axis u = limit. Between the corners and the end of the parabola the
        integrands are polynomials of degree 4 at most, for which three Gauss points are exact."""
        a, b = self.depth / 2.0, self.width / 2.0
        top = a * abs(cs) + b * abs(sn)
        inner = abs(a * abs(cs) - b * abs(sn))
        start = max(limit, -top)
        cuts = {start, top}
        cuts.update(u for u in (-inner, inner, limit + self.block.knee / curvature) if start < u < top)
        us = sorted(cuts)
        R = S2 = S3 = 0.0
        for u0, u1 in zip(us, us[1:]):
            half = 0.5 * (u1 - u0)
            for g, w in _GAUSS:
                u = 0.5 * (u0 + u1) + g * half
                # chord y = u (cs, sn) + v (-sn, cs) inside the rectangle
                v0, v1 = -math.inf, math.inf
                for y, d, r in ((u * cs, -sn, a), (u * sn, cs, b)):
                    if abs(d) > 1e-12:
                        p, q = (-r - y) / d, (r - y) / d
                        v0, v1 = max(v0, min(p, q)), min(v1, max(p, q))
                f = self.block.concrete(curvature * (u - limit)) * w * half * max(v1 - v0, 0.0)
                v = 0.5 * (v0 + v1)
                R += f
                S2 += f * (u * cs - v * sn)
                S3 += f * (u * sn + v * cs)
        return R, S2, S3

    def point(self, theta: float, c: float) -> Point:
        """Nominal resistance with the neutral axis at depth c (> 0) from the most compressed point."""
        if not c > 0.0:
            raise ValueError(f"The neutral axis depth must be positive, got {c}")
        k = self.block
        cs, sn = math.cos(theta), math.sin(theta)
        h = self.height(theta)
        top = h / 2.0
        if k.even and k.eps_c is not None and c > h:
            curvature = (k.eps_cu - (k.eps_cu - k.eps_c) * (c - h) / c) / c
        elif k.eps_c is not None and c > h:
            curvature = k.eps_c / (c - (1.0 - k.eps_c / k.eps_cu) * h)
        else:
            curvature = k.eps_cu / c
        if k.eps_su is not None and self.bars:
            far = top - min(cs * b.y2 + sn * b.y3 for b in self.bars) - c       # from the neutral axis to the farthest bar
            if curvature * far > k.eps_su:
                curvature = k.eps_su / far
        stress = k.stress
        if k.knee is None:
            limit = top - k.depth * c
            if k.narrowing != 1.0 and min(abs(cs), abs(sn)) > 1e-9:
                stress *= k.narrowing
            A, S2, S3 = self._compressed(cs, sn, limit)
            N, M3, M2 = stress * A, stress * S2, stress * S3
        else:
            limit = top - c
            N, M3, M2 = self._integrate(cs, sn, limit, curvature)
        low = math.inf
        for b in self.bars:
            u = cs * b.y2 + sn * b.y3
            strain = curvature * (u - top + c)
            low = min(low, strain)
            f = max(-k.fyd, min(k.compression, k.Es * strain))
            if k.net_bars and u > limit:
                f -= stress if k.knee is None else k.concrete(strain)
            N += f * b.area
            M3 += f * b.area * b.y2
            M2 += f * b.area * b.y3
        return Point(N, M2, M3, -low, c, theta)

    @cached_property
    def squash(self) -> Point:
        """Uniform compression. The strain is the limit of ``point`` for a very deep neutral axis."""
        k = self.block
        fs = min(k.compression, k.Es * (k.eps_cu if k.eps_c is None else k.eps_c)) - (k.stress if k.net_bars else 0.0)
        return Point(k.stress * self.Ag + fs * self.As, fs * sum(b.area * b.y3 for b in self.bars),
                     fs * sum(b.area * b.y2 for b in self.bars), -math.inf, math.inf, 0.0)

    @cached_property
    def tension(self) -> Point:
        """All bars yield in tension."""
        f = -self.block.fyd
        return Point(f * self.As, f * sum(b.area * b.y3 for b in self.bars),
                     f * sum(b.area * b.y2 for b in self.bars), math.inf, 0.0, 0.0)


class Strength:
    """Design resistance surface N, M2, M3 of a section.

    reduce: turns a nominal resistance into a design resistance (None: they are equal, as with material factors
    in ``block``); N_max: greatest design compression (None: no cap).
    """

    _DEPTHS = np.concatenate([np.linspace(0.02, 1.4, 44), [1.6, 2.0, 3.0, 6.0, 20.0]])

    def __init__(self, section: RCSection, reduce: Optional[Reduce] = None, N_max: Optional[float] = None):
        self.section = section
        self.reduce = reduce or (lambda p: p)
        self.N_max = N_max
        self.squash = self.reduce(section.squash)
        self.tension = self.reduce(section.tension)

    def point(self, theta: float, c: float) -> Point:
        return self.reduce(self.section.point(theta, c))

    # ---------------------------------------------------------------- resistance at a given axial force
    def _at_axial(self, theta: float, N: float) -> Point:
        """Point of the direction theta with the axial force N; None is never returned: N is inside the range."""
        lo, hi = 1e-6 * self.section.height(theta), 1e4 * self.section.height(theta)
        f = lambda t: self.point(theta, math.exp(t)).N - N
        a, b = math.log(lo), math.log(hi)
        if f(a) >= 0.0:
            return self.point(theta, lo)
        if f(b) <= 0.0:
            return self.point(theta, hi)
        # N jumps slightly where a bar enters the stress block: brentq then closes in on the jump
        return self.point(theta, math.exp(brentq(f, a, b, xtol=1e-12, rtol=1e-14)))

    def moment_at(self, N: float, theta: float) -> Point:
        """Resistance for the axial force N (compression positive) with the most compressed point towards theta.
        ValueError when the section cannot carry N."""
        top = self.squash.N if self.N_max is None else min(self.N_max, self.squash.N)
        if not self.tension.N < N < top:
            raise ValueError(f"axial force {N:g} N is outside the resistance {self.tension.N:g} to {top:g} N")
        return self._at_axial(theta, N)

    # ---------------------------------------------------------------- ratio along the ray from the origin
    @cached_property
    def _scale(self) -> np.ndarray:
        s, k = self.section, self.section.block
        F = k.stress * s.Ag + k.fyd * s.As
        return np.array([F, F * s.width, F * s.depth])

    @cached_property
    def _planes(self) -> np.ndarray:
        """Planes of the convex hull of points of the surface, only to find the governing forces quickly."""
        pts = [self.squash[:3], self.tension[:3]]
        for theta in np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False):
            h = self.section.height(theta)
            pts += [self.point(theta, r * h)[:3] for r in self._DEPTHS]
        eq = ConvexHull(np.array(pts) / self._scale).equations
        return np.unique(np.round(eq, 12), axis=0)

    def estimate(self, forces: np.ndarray) -> np.ndarray:
        """Approximate ratios of rows (N, M2, M3): for choosing the rows to check with ``ratio``."""
        x = np.atleast_2d(np.asarray(forces, dtype=float)) / self._scale
        eq = self._planes
        r = np.maximum((x @ eq[:, :3].T / -eq[:, 3]).max(axis=1), 0.0)
        return r if self.N_max is None else np.maximum(r, x[:, 0] * self._scale[0] / self.N_max)

    def _on_ray(self, theta: float, N: float, M: float, cs: float, sn: float) -> Point:
        """Point of direction theta whose N and moment along (cs, sn) are in the proportion N : M (M > 0)."""
        # going from pure tension to pure compression the angle of (N, moment) turns past the ray once
        def f(t):
            p = self.point(theta, math.exp(t))
            return (p.N * M - (p.M3 * cs + p.M2 * sn) * N) / self._scale[0] / M
        h = self.section.height(theta)
        a, b = math.log(1e-6 * h), math.log(1e4 * h)
        fa, fb = f(a), f(b)
        if fa >= 0.0 or fb <= 0.0:
            return self.point(theta, math.exp(a if fa >= 0.0 else b))
        return self.point(theta, math.exp(brentq(f, a, b, xtol=1e-12, rtol=1e-14)))

    def ratio(self, N: float, M2: float, M3: float) -> Tuple[float, Point]:
        """Demand / resistance along the ray from the origin through (N, M2, M3), and the point reached."""
        F, W, D = self._scale
        cap = 0.0 if self.N_max is None or N <= 0.0 else N / self.N_max
        M = math.hypot(M2, M3)
        if M <= 1e-9 * min(W, D):
            if abs(N) <= 1e-12 * F:
                return 0.0, self.squash
            end = self.squash if N > 0.0 else self.tension
            return max(N / end.N, cap), end
        cs, sn = M3 / M, M2 / M

        def across(theta):
            p = self._on_ray(theta, N, M, cs, sn)
            return p, p.M2 * cs - p.M3 * sn

        # the moment turns with the neutral axis: find the direction where it is parallel to the demand
        theta0 = math.atan2(sn, cs)
        p, e0 = across(theta0)
        if abs(e0) > 1e-9 * max(W, D):
            step = math.copysign(math.pi / 36.0, -e0)
            a, ea, b, eb = theta0, e0, theta0, e0
            for _ in range(36):
                a, ea, b = b, eb, b + step
                p, eb = across(b)
                if (eb > 0.0) != (ea > 0.0):
                    break
            else:
                raise ValueError("no neutral axis direction found for the moments "
                                 f"M2 = {M2:g}, M3 = {M3:g} N mm")
            p, _ = across(brentq(lambda t: across(t)[1], a, b, xtol=1e-10))
        along = p.M3 * cs + p.M2 * sn
        # length of the ray, from the moment or the axial force, whichever is the larger part
        r = N / p.N if abs(N) / F > M / min(W, D) and p.N else M / along
        return max(r, cap), p


@dataclass(frozen=True)
class Interaction:
    """Curves of the interaction diagram of a column and its design forces, in N and N mm (compression positive)."""

    axis3: List[Tuple[float, float]]                  # closed curve (N, M3) for bending with the neutral axis parallel to axis 3
    axis2: List[Tuple[float, float]]                  # closed curve (N, M2)
    contour: List[Tuple[float, float]]                # closed curve (M2, M3) at the axial force of the governing design forces
    rows: List[Tuple[float, float, float]]            # design forces (N, M2, M3)
    governing: Tuple[float, float, float]

    @staticmethod
    def of(strength: Strength, rows: Sequence[Tuple[float, float, float]], governing: Tuple[float, float, float],
           levels: int = 30, directions: int = 48) -> "Interaction":
        low = strength.tension.N
        top = strength.squash.N if strength.N_max is None else min(strength.N_max, strength.squash.N)
        forces = np.linspace(low, top, levels)
        inside = (forces[1:-1], (1.0 - 1e-9) * top)

        def curve(theta: float, k: int) -> List[Tuple[float, float]]:
            sides = [[(p.N, p[k]) for p in (strength.moment_at(float(N), t) for N in np.append(*inside))]
                     for t in (theta, theta + math.pi)]
            ends = [(strength.tension.N, strength.tension[k])]
            return ends + sides[0] + sides[1][::-1] + ends

        N = governing[0]
        contour = [] if not low < N < top else [
            (p.M2, p.M3) for p in (strength.moment_at(N, t) for t in np.linspace(0.0, 2.0 * math.pi, directions + 1))]
        return Interaction(curve(0.0, 2), curve(math.pi / 2.0, 1), contour, [tuple(map(float, r)) for r in rows],
                           tuple(map(float, governing)))
