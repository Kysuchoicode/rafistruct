"""Parts of the concrete member checks that do not depend on the code (roadmap steps 3.5 to 3.8): needed areas of a section in
bending, and the run along a beam that collects the needed and checks the given reinforcement by zones.

The code modules (``ec2``, ``aci318_19``, ``tcvn5574_2018``) give the material model, the limits and the clauses. Units N, mm, MPa; compression positive for N,
M3 > 0 puts the bottom face in tension.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .framework import MemberData, StationForces
from .rc_section import Bar, Interaction, RCSection, Reduce, StressBlock, Strength
from .results import CheckResult

ZERO = 1e-9              # forces below this part of the resistance are noise of the analysis
ZONES = ("i", "m", "j")
ZONE_TEXT = {"i": "near end i", "m": "in the middle", "j": "near end j"}


@dataclass(frozen=True)
class Steel:
    """Steel of a section in bending: needed area on the tension and on the compression face."""

    tension: float
    compression: float
    x: float
    z: float


def required_steel(M: float, N: float, h: float, b: float, d: float, d2: float, block: StressBlock, xi_lim: float) -> Steel:
    """Areas needed for the moment M >= 0 with the axial force N (compression positive) at mid-depth.

    Rectangular stress block, equilibrium of the section. Up to x/d = xi_lim the section needs tension steel only; above it
    the concrete is used up to xi_lim and compression steel carries the rest. d2 = depth of the compression steel.
    The concrete displaced by the compression steel is subtracted."""
    f, fyd, lam = block.stress, block.fyd, block.depth
    Ms = M + N * (d - h / 2.0)                 # about the tension steel
    if Ms <= 0.0:                              # tension over the whole section: both faces carry it
        zs = d - d2
        t = (-N * (d - h / 2.0) - M) / zs      # force of the upper steel, moments about the lower steel
        return Steel((-N - t) / fyd, t / fyd, 0.0, zs)
    x_lim = xi_lim * d
    M_lim = f * b * lam * x_lim * (d - lam * x_lim / 2.0)
    if Ms <= M_lim:
        k = Ms / (b * d * d * f)
        z = d * (1.0 + math.sqrt(1.0 - 2.0 * k)) / 2.0
        x = (d - z) * 2.0 / lam
        return Steel(max(Ms / z - N, 0.0) / fyd, 0.0, x, z)
    strain = block.eps_cu * (1.0 - d2 / x_lim)
    fsc = min(block.Es * strain, fyd) - (f if d2 < lam * x_lim else 0.0)
    if fsc <= 0.0:
        return Steel(math.inf, math.inf, x_lim, d - lam * x_lim / 2.0)
    comp = (Ms - M_lim) / (d - d2)
    z = d - lam * x_lim / 2.0
    return Steel((M_lim / z + comp - N) / fyd, comp / fsc, x_lim, z)


class Unsupported(Exception):
    """A member outside the scope: name and clause of the check and the reason."""

    def __init__(self, name: str, clause: str, reason: str):
        super().__init__(reason)
        self.name, self.clause = name, clause


def tie_area(rebar: dict, legs: str) -> Tuple[Optional[float], Optional[float]]:
    """Area of the legs per mm and their spacing (None, None when the ties are not given)."""
    n, dia, s = rebar[legs], rebar["tie_diameter"], rebar["tie_spacing"]
    if n is None or dia is None or s is None:
        return None, None
    return n * math.pi * dia ** 2 / 4.0 / s, s


class RCBeam:
    """Bending of a beam about axis 3 with the reinforcement by zones. A code module derives its beam from this and gives
    ``steel``, ``least``, ``shear`` and ``stirrups``, the scope, the torsion check and the clauses."""

    FACES = ("bottom", "top")
    BENDING = AREA = AREA_MIN = AREA_MAX = ""       # clauses
    SYMBOLS = ("MEd", "NEd", "MEd shifted")

    def __init__(self, md: MemberData, h: float, b: float, block: StressBlock, reduce: Optional[Reduce] = None,
                 as_max: float = math.inf):
        self.md, self.h, self.b, self.block, self.reduce, self.as_max = md, h, b, block, reduce, as_max
        self.rebar = md.section["rebar"]
        self.noise_M = ZERO * h * b * max(h, b) * block.stress
        self.noise_V = ZERO * h * b * block.stress
        self.d = {"bottom": h - self.rebar["cover_bottom"], "top": h - self.rebar["cover_top"]}
        for face, d in self.d.items():
            if not d > h / 2.0:
                raise Unsupported("section", self.AREA, f"cover_{face} is not smaller than half the depth of the section")
        self.asw, self.s = tie_area(self.rebar, "tie_legs_2")
        self.needs_compression = False

    # --- given by the code
    def scope(self) -> List[CheckResult]:
        raise NotImplementedError

    def steel(self, M: float, N: float, d: float, d2: float) -> Steel:
        raise NotImplementedError

    def least(self, d: float, needed: float, N: float = 0.0) -> float:
        """Least area of tension steel where ``needed`` is calculated, with the axial force N."""
        raise NotImplementedError

    def shear(self, st: StationForces, V: float, N: float, d: float, Asl: float) -> Tuple[object, float, CheckResult, float]:
        """(resistance, needed area of legs per mm, check with the legs that are given, shift of the moment line)."""
        raise NotImplementedError

    def stirrups(self, need: tuple, best: Optional[CheckResult]) -> List[CheckResult]:
        raise NotImplementedError

    def torsion(self) -> Optional[CheckResult]:
        raise NotImplementedError

    def ductility(self, face: str, A: float, A2: float, st: StationForces) -> Optional[CheckResult]:
        """Limit of the given tension steel by the strain, if the code has one."""
        return None

    # --- run
    def zone(self, st: StationForces) -> str:
        r = st.x / self.md.length
        return "i" if r < 0.25 else "j" if r > 0.75 else "m"

    def given(self, face: str, st: StationForces) -> Optional[float]:
        return self.rebar[f"{face}_{self.zone(st)}"]

    def run(self) -> List[CheckResult]:
        out = self.scope()
        if any(r.name == "axial force" for r in out):
            return out
        need: Dict[str, Dict[str, Tuple[float, StationForces, float]]] = {f: {} for f in self.FACES}
        checked: Dict[str, Dict[str, Tuple[float, Optional[CheckResult]]]] = {f: {} for f in self.FACES}
        shear_need = None
        shear_best = None
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            peak = {face: self._peak(combo, sign, [sign * q["M3"] for q in sts]) for face, sign in (("bottom", 1.0), ("top", -1.0))}
            for st in sts:
                V, N, M = abs(st["V2"]), -st["P"], st["M3"]
                face = "bottom" if M >= -self.noise_M else "top"
                r = self.shear(st, V, N, self.d[face], self.given(face, st) or 0.0)
                if shear_need is None or r[1] > shear_need[1]:
                    shear_need = r
                if self.asw is not None and (shear_best is None or r[2].ratio > shear_best.ratio):
                    shear_best = r[2]
                for face, sign in (("bottom", 1.0), ("top", -1.0)):
                    Md = min(sign * M + V * r[3], max(peak[face], sign * M))
                    self._bending(st, face, Md, N, need, checked)
        for face in self.FACES:
            out += self._face(face, need[face], checked[face])
        if shear_need is not None:
            out += self.stirrups(shear_need, shear_best)
        t = self.torsion()
        return out + ([] if t is None else [t])

    def _peak(self, combo: str, sign: float, m: List[float]) -> float:
        """Largest moment with tension on one face that a section of this frame can be designed for: the largest one of the frame and, where the
        beam goes on in the next frame, of the part of the beam that its inclined sections reach (2 h, more than any shift of the moment line)
        and of the rest of the same stretch of moments of this sign."""
        peak = max(max(m), 0.0)
        if self.md.beyond is None:                      # the next frame is not known: no limit where the moment may still grow
            grows = any(goes and end >= peak * (1.0 - 1e-6) for goes, end in zip(self.md.runs_on, (m[0], m[-1])))
            return math.inf if grows else peak
        for end, rows in zip((m[0], m[-1]), self.md.beyond[combo]):
            same = end > 0.0
            for x, M in rows:
                same &= sign * M > 0.0
                peak = max(peak, sign * M)
                if not same and x > 2.0 * self.h:
                    break
        return peak

    def _bending(self, st, face, Md, N, need, checked) -> None:
        other = "top" if face == "bottom" else "bottom"
        d, d2 = self.d[face], self.h - self.d[other]
        if Md <= self.noise_M and N >= -self.noise_V:
            return
        s = self.steel(max(Md, 0.0), N, d, d2)
        zone = self.zone(st)
        self.needs_compression |= s.x > 0.0 and s.compression > 0.0
        least = self.least(d, s.tension, N) if s.tension > 0.0 else 0.0
        for f, a, low in ((face, max(s.tension, least), least), (other, s.compression, 0.0)):
            if a > 0.0:
                old = need[f].get(zone)
                if old is None or a > old[0]:
                    need[f][zone] = (a, st, max(low, 0.0 if old is None else old[2]))
                elif low > old[2]:
                    need[f][zone] = (old[0], old[1], low)
        A, A2 = self.given(face, st), self.given(other, st)
        if A is None or Md <= self.noise_M:
            return
        # compression steel counts only when its area is given
        MRd = self.resistance(face, A, A2 or 0.0, N, st["M3"] if face == "bottom" else -st["M3"])
        r = Md / MRd if MRd > 0.0 else math.inf
        if "bending" not in checked[face] or r > checked[face]["bending"][0]:
            m, n, shifted = self.SYMBOLS
            c = None if math.isinf(r) else CheckResult(
                f"bending M3, {face} steel", self.BENDING, r, Md, MRd,
                {"d": d, "As": A, "As compression face": A2 or 0.0, m: abs(st["M3"]), shifted: Md, n: N, **self.strengths()},
                st.combination, st.x, quantity="moment")
            checked[face]["bending"] = (r, c)
        c = self.ductility(face, A, A2 or 0.0, st)
        if c is not None and ("ductility" not in checked[face] or c.ratio > checked[face]["ductility"][0]):
            checked[face]["ductility"] = (c.ratio, c)

    def strengths(self) -> Dict[str, float]:
        """Design strengths listed with the bending check."""
        return {}

    def strength(self, face: str, A: float, A2: float) -> Strength:
        """Section with the tension steel A on the face and A2 on the other face."""
        y = {"bottom": self.rebar["cover_bottom"] - self.h / 2.0, "top": self.h / 2.0 - self.rebar["cover_top"]}
        other = "top" if face == "bottom" else "bottom"
        bars = tuple(Bar(y[f], 0.0, a) for f, a in ((face, A), (other, A2)) if a > 0.0)
        return Strength(RCSection(self.h, self.b, bars, self.block), self.reduce)

    def resistance(self, face: str, A: float, A2: float, N: float, M: float = 0.0) -> float:
        """Design moment resistance for the axial force N. M: moment of the analysis with tension on the face (not used here)."""
        s = self.strength(face, A, A2)
        if not s.tension.N < N < s.squash.N:
            return 0.0
        p = s.moment_at(N, 0.0 if face == "bottom" else math.pi)
        return max(p.M3 if face == "bottom" else -p.M3, 0.0)

    def _face(self, face: str, need: Dict[str, Tuple[float, StationForces, float]], checked) -> List[CheckResult]:
        if not need:
            return []
        name = f"{face} steel"
        area, st, _ = max(need.values(), key=lambda v: v[0])
        kw = dict(combination=st.combination, station=st.x)
        values = {f"As,req {k}": need[k][0] for k in ZONES if k in need and math.isfinite(need[k][0])}
        values.update({"As,min": max(v[2] for v in need.values()), "d": self.d[face]})
        if math.isfinite(self.as_max):
            values["As,max"] = self.as_max
        if math.isinf(area):
            return [CheckResult.not_supported(name, self.AREA, "the compression steel lies outside the compressed zone of the concrete: "
                                              "the section is too shallow for this moment", **kw)]
        if area > self.as_max:
            return [CheckResult(name, self.AREA_MAX, area / self.as_max, area, self.as_max, values, quantity="area", **kw)]
        out = []
        if checked:
            _, c = checked["bending"]
            out.append(c if c is not None else CheckResult.not_supported(
                f"bending M3, {face} steel", self.AREA, "the axial force alone is above the resistance of the section", **kw))
            if "ductility" in checked:
                out.append(checked["ductility"][1])
            limits = []
            for k in ZONES:
                A = self.rebar[f"{face}_{k}"]
                if A is not None and k in need:
                    limits += [(need[k][2] / A, self.AREA_MIN, need[k][2], A, A, need[k][1]),
                               (A / self.as_max, self.AREA_MAX, A, self.as_max, A, need[k][1])]
            r, clause, demand, capacity, A, at = max(limits, key=lambda q: q[0])
            out.append(CheckResult(f"{face} steel area", clause, r, demand, capacity, {**values, "As": A},
                                   combination=at.combination, station=at.x, quantity="area"))
        missing = [k for k in ZONES if k in need and self.rebar[f"{face}_{k}"] is None]
        if missing:
            zones = ", ".join(f"{need[k][0]:.0f} mm² {ZONE_TEXT[k]}" for k in missing)
            out.append(CheckResult(name, self.AREA, None, values=values, to_reinforce=True, reason=f"{face} {zones}", **kw))
        return out


def governing_row(strength: Strength, rows: Sequence[Tuple[Tuple[float, float, float], dict]]) -> tuple:
    """(ratio, point reached, (N, M2, M3), what the row is) of the design forces with the largest ratio."""
    est = strength.estimate(np.array([f for f, _ in rows]))
    best = None
    # the estimate is within about 1 % of the ratio: check every row that could be the largest
    for k in np.flatnonzero(est >= 0.97 * est.max()):
        forces, info = rows[k]
        r, p = strength.ratio(*forces)
        if best is None or r > best[0]:
            best = (r, p, forces, info)
    return best


def end_moments(stations: Sequence[StationForces], k: str, noise: float) -> Tuple[float, float, bool]:
    """(M1, M2, transverse) from the moments ``k`` along a member: M2 >= 0 the larger end moment, M1 the other one, positive when both
    bend the member to the same side. transverse: the moment is not linear along the member; M1 = M2 = the largest moment."""
    m = [q[k] for q in stations]
    x = [q.x for q in stations]
    L = x[-1] - x[0]
    line = [m[0] + (m[-1] - m[0]) * (v - x[0]) / L if L > 0.0 else a for a, v in zip(m, x)]
    big = max(abs(v) for v in m)
    if max(abs(a - b) for a, b in zip(m, line)) > 1e-6 * big + noise:
        return big, big, True
    a, b = (m[0], m[-1]) if abs(m[0]) <= abs(m[-1]) else (m[-1], m[0])
    return (a if b >= 0.0 else -a), abs(b), False


def column_interaction(code, md: MemberData, column: Callable) -> Interaction:
    """Interaction diagram of a column with its design forces. code: the design code; column: its class for a column, called with
    (code, md, inputs). ValueError when there is no diagram."""
    g, kind, reason = code._inputs(md)
    if g is None or kind != "column":
        raise ValueError(reason or f"Frame '{md.frame}' has a beam layout")
    try:
        member = column(code, md, g)
    except Unsupported as exc:
        raise ValueError(str(exc)) from None
    member.run()
    return Interaction.of(member.strength, [r[0] for r in member.rows], member.governing[1])
