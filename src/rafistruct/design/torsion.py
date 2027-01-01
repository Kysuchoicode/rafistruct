"""Elastic torsion of straight members with open I/H sections: the split of the analysed torque T
into St Venant torsion and warping torsion (roadmap step 3.3d).

The frame element carries torsion by its St Venant stiffness only, so the analysis gives the total
torque T(x). This module splits it with the elastic theory of uniform members (V.Z. Vlasov; SCI P385
"Design of steel beams in torsion", 2011, section 2.3):

    T = Tt + Tw,    Tt = G It phi',    Tw = -E Iw phi''',    B = E Iw phi''

which with psi = phi' is  E Iw psi'' - G It psi = -T(x). Between two torque points T is linear
(constant for the loads the model has), and the solution is exact:

    psi = T / (G It) + A sinh((l - s) / a) / sinh(l / a) + C sinh(s / a) / sinh(l / a),
    a = sqrt(E Iw / (G It))                                                  (SCI P385 section 2.3)

psi and the bimoment B are continuous along the member, which gives one linear equation per torque
point. This is allowed by EN 1993-1-1:2005 6.2.7(3) (Tt,Ed and Tw,Ed by elastic analysis). The
bimoment is reported as |B| = E Iw |phi''|; the moment in one flange is Mw = |B| / (h - tf).

Two things the model does not know, and what is done (safe when unsure):

- Whether the ends of a member are held against warping. ``FrameDesign.warping_i`` / ``warping_j``
  say "free", "fixed" or "auto" (default). For "auto" both are calculated, in every combination of
  the two ends, and the largest |Tt|, |Tw|, |B| and |phi| of all of them is used at each station.
- Whether a frame is a whole member. A member drawn as several frames in a straight line with the
  same section is solved as one (a chain): at a joint inside it the flanges are continuous, and
  a torque applied there gives its largest bimoment exactly at that joint. A chain ends at an end
  release of T, M2 or M3 and at an end declared "free" or "fixed". Where a straight line continues
  in another I-section the warping condition is not known: not supported until it is declared.

The rotation phi used for the second-order minor axis moment phi My (SCI P385 section 3.1.1) is the
rotation about the member axis found by the analysis, corrected for the warping stiffness.

Everything is in N and mm. No resistance is calculated here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.linalg import solve_banded

from ..analysis import Analysis
from ..model import Model
from .framework import DesignCombination, station_positions
from .units import DesignUnits

STRAIGHT = 0.9999       # cosine above which two frames are in one line (as the interface warning)
_RELEASES = (3, 4, 5)   # T, M2, M3: a release of one of them interrupts the flanges


@dataclass(frozen=True)
class StationTorsion:
    """Torsion at one station, magnitudes in N and mm: St Venant torque Tt, warping torque Tw,
    bimoment B, rotation phi (radians). For "auto" ends each is the largest of its cases."""

    Tt: float
    Tw: float
    B: float
    phi: float


@dataclass
class MemberTorsion:
    """Torsion of one frame. stations: by (combination, x in mm). T_max, B_max: largest |T| and largest
    bimoment along the chain (not only at the stations of the frame), by combination. ends: the warping
    conditions used, for the records. problem: why the split is not known (empty when it is)."""

    frames: Tuple[str, ...]
    ends: str
    T_max: Dict[str, float] = field(default_factory=dict)
    stations: Dict[Tuple[str, float], StationTorsion] = field(default_factory=dict)
    problem: str = ""
    B_max: Dict[str, float] = field(default_factory=dict)


class TorsionLine:
    """A uniform member under a piecewise linear torque T(x).

    segments: (length, T at its start, T at its end), in order; the torque may jump between two of
    them. fixed: True where warping is prevented (psi = 0), False where it is free (psi' = 0)."""

    def __init__(self, segments: Sequence[Tuple[float, float, float]], EIw: float, GIt: float,
                 fixed: Tuple[bool, bool]):
        if not segments or any(not s[0] > 0.0 for s in segments):
            raise ValueError("Torsion: a member needs segments of positive length")
        if not (EIw > 0.0 and GIt > 0.0):
            raise ValueError(f"Torsion: E Iw = {EIw} and G It = {GIt} must be positive")
        self.EIw, self.GIt = EIw, GIt
        self.k = k = math.sqrt(GIt / EIw)                     # 1 / a
        l = np.array([s[0] for s in segments], float)
        self.T0 = np.array([s[1] for s in segments], float)
        self.T1 = np.array([s[2] for s in segments], float)
        self.x = np.concatenate([[0.0], np.cumsum(l)])
        self.l = l
        n = len(l)
        p0, p1, dp = self.T0 / GIt, self.T1 / GIt, (self.T1 - self.T0) / (GIt * l)
        coth = 1.0 / np.tanh(k * l)
        csch = 2.0 * np.exp(-k * l) / -np.expm1(-2.0 * k * l)
        # psi' at the start and the end of a segment, with A = psi0 - p0 and C = psi1 - p1:
        #   psi'(0) = dp - k A coth + k C csch,   psi'(l) = dp - k A csch + k C coth
        main, off, rhs = np.zeros(n + 1), -k * csch, np.zeros(n + 1)
        main[:-1] += k * coth
        main[1:] += k * coth
        rhs[:-1] += dp + k * coth * p0 - k * csch * p1        # - psi'(0) = 0 or minus the previous
        rhs[1:] += -dp - k * csch * p0 + k * coth * p1
        ab = np.zeros((3, n + 1))
        ab[0, 1:], ab[1], ab[2, :-1] = off, main, off
        for end, col in ((0, 1), (n, n - 1)):
            if fixed[0 if end == 0 else 1]:
                ab[1, end], rhs[end] = 1.0, 0.0
                ab[0 if end == 0 else 2, col] = 0.0
        self.psi = solve_banded((1, 1), ab, rhs)
        self.A, self.C, self.dp = self.psi[:-1] - p0, self.psi[1:] - p1, dp
        # rotation at the joints: integral of psi
        self.phi = np.concatenate([[0.0], np.cumsum(
            0.5 * (p0 + p1) * l + (self.A + self.C) * np.tanh(0.5 * k * l) / k)])

    def _ratio(self, s, l):
        """sinh(k s) / sinh(k l) for 0 <= s <= l without overflow."""
        k = self.k
        return np.exp(k * (s - l)) * np.expm1(-2.0 * k * s) / np.expm1(-2.0 * k * l)

    def largest_bimoment(self) -> float:
        """Largest |B| along the member: at the joints, or inside a segment where B' = E Iw psi'' = 0,
        that is A sinh(k (l - s)) + C sinh(k s) = 0; the only root exists for A C < 0."""
        x = list(self.x)
        for x0, l, A, C in zip(self.x, self.l, self.A, self.C):
            if A * C < 0.0:
                e = math.exp(-self.k * l)
                s = 0.5 * (l + math.log((A - C * e) / (A * e - C)) / self.k)
                if 0.0 < s < l:
                    x.append(x0 + s)
        return max(abs(self.at(v)[1]) for v in x)

    def at(self, x: float) -> Tuple[float, float, float]:
        """St Venant torque G It phi', bimoment E Iw phi'' and rotation from the start, at x."""
        i = int(np.clip(np.searchsorted(self.x, x) - 1, 0, len(self.l) - 1))
        l, k = self.l[i], self.k
        s = min(max(x - self.x[i], 0.0), l)
        A, C, dp, p0 = self.A[i], self.C[i], self.dp[i], self.T0[i] / self.GIt
        psi = p0 + dp * s + A * self._ratio(l - s, l) + C * self._ratio(s, l)
        den = -math.expm1(-2.0 * k * l)                       # cosh(k s) / sinh(k l)
        ch = lambda u: math.exp(k * (u - l)) * (1.0 + math.exp(-2.0 * k * u)) / den
        dpsi = dp + k * (C * ch(s) - A * ch(l - s))
        phi = (self.phi[i] + p0 * s + 0.5 * dp * s * s
               + (A * (ch(l) - ch(l - s)) + C * (ch(s) - ch(0.0))) / k)
        return float(self.GIt * psi), float(self.EIw * dpsi), float(phi)

    def st_venant_rotation(self, x: float) -> float:
        """Rotation from the start when St Venant torsion carries all of T (as the analysis)."""
        i = int(np.clip(np.searchsorted(self.x, x) - 1, 0, len(self.l) - 1))
        s = min(max(x - self.x[i], 0.0), self.l[i])
        full = 0.5 * (self.T0 + self.T1) * self.l
        return float((full[:i].sum() + self.T0[i] * s
                      + 0.5 * (self.T1[i] - self.T0[i]) * s * s / self.l[i]) / self.GIt)


# --- chains of frames -----------------------------------------------------------------------
class TorsionModel:
    """Torsion of the frames of one analysed model. Chains are solved once and shared by their
    frames, so keep one object for a whole run of the checks."""

    def __init__(self, analysis: Analysis, combos: Sequence[DesignCombination], units: DesignUnits):
        self.analysis, self.model, self.units = analysis, analysis.model, units
        self.combos = list(combos)
        self.at_node: Dict[str, List[Tuple[str, int]]] = {}
        for name, f in self.model.frames.items():
            self.at_node.setdefault(f.node_i, []).append((name, 0))
            self.at_node.setdefault(f.node_j, []).append((name, 1))
        self._chains: Dict[Tuple[str, ...], dict] = {}

    def _next(self, frame: str, end: int) -> Tuple[Optional[Tuple[str, int]], str, str]:
        """What is beyond an end of a frame (0 = i, 1 = j): (the frame that continues the chain and
        its end at the joint, or None; the warping condition of a chain end; the problem)."""
        m: Model = self.model
        f = m.frames[frame]
        d = m.design_data(frame)
        own = d.warping_i if end == 0 else d.warping_j
        if own != "auto":
            return None, own, ""
        if any((f.release_i if end == 0 else f.release_j)[k] for k in _RELEASES):
            return None, "auto", ""
        node = f.node_i if end == 0 else f.node_j
        out = self.analysis.elements[frame].R[0] * (1.0 if end == 0 else -1.0)      # into the frame
        found = []
        for name, e in self.at_node[node]:
            if name == frame:
                continue
            other = self.analysis.elements[name].R[0] * (1.0 if e == 0 else -1.0)
            g = m.frames[name]
            if float(out @ other) < -STRAIGHT and \
                    (g.section in m.nonprismatic or m.sections[g.section].shape == "I"):
                found.append((name, e))
        if not found:
            return None, "auto", ""
        name, e = found[0]
        g, dg = m.frames[name], m.design_data(name)
        declared = dg.warping_i if e == 0 else dg.warping_j
        if len(found) == 1 and declared != "auto":
            return None, declared, ""
        if len(found) == 1 and any((g.release_i if e == 0 else g.release_j)[k] for k in _RELEASES):
            return None, "auto", ""
        webs = abs(float(self.analysis.elements[frame].R[1] @ self.analysis.elements[name].R[1]))
        if len(found) > 1 or g.section != f.section or webs < STRAIGHT:
            what = ("several frames" if len(found) > 1 else
                    f"section '{g.section}'" if g.section != f.section else "another section angle")
            return None, "auto", (
                f"frame '{frame}' continues in a straight line at node '{node}' with {what} "
                f"('{name}'): the warping condition there is not known. Declare it "
                f"(FrameDesign.warping_{'ij'[end]} = 'free' or 'fixed')")
        return (name, e), "auto", ""

    def _chain(self, frame: str):
        """Frames of the chain in order as (name, reversed), the conditions of its two ends and the
        problems. reversed: the frame runs from end j to end i along the chain."""
        def walk(end):
            out, seen, cur = [], {frame}, (frame, end)
            while True:
                nxt, cond, problem = self._next(*cur)
                if nxt is None or nxt[0] in seen:
                    return out, cond, problem
                name, e = nxt
                seen.add(name)
                out.append((name, e))
                cur = (name, 1 - e)
        back, c0, p0 = walk(0)
        fwd, c1, p1 = walk(1)
        # going forward a frame entered at its end i runs i -> j; going back it is left at that end
        chain = [(n, e == 0) for n, e in reversed(back)] + [(frame, False)] + [
            (n, e == 1) for n, e in fwd]
        ends, problem = (c0, c1), "; ".join(p for p in (p0, p1) if p)
        if chain[0][0] > chain[-1][0]:                        # one orientation for all its frames
            chain = [(n, not r) for n, r in reversed(chain)]
            ends = ends[::-1]
        elif len(chain) == 1:
            chain = [(frame, False)]
        return chain, ends, problem

    def _solve(self, chain, ends, problem) -> dict:
        key = tuple(n for n, _ in chain)
        if key in self._chains:
            return self._chains[key]
        an, u, m = self.analysis, self.units, self.model
        f = m.frames[key[0]]
        sec, mat = u.section(m.sections[f.section]), u.material(m.materials[m.sections[f.section].material])
        dims, It = sec["dims"], sec["J"]
        Iw = sec["Iw"]
        if Iw is None:                                        # NCCI SN003b-EN-EU section 2, Eq. (4)
            Iw = sec["I2"] * (dims["depth"] - dims["flange_thickness"]) ** 2 / 4.0
        res = {"problem": problem, "ends": ends, "analysed": {}, "lines": {}, "T_max": {}, "B_max": {}, "start": {}}
        x0 = 0.0
        points = []
        for name, rev in chain:
            L = an.elements[name].L
            res["start"][name] = (x0, rev, L * u.length)
            x0 += L * u.length
            points.append((name, rev, L, station_positions(m, an, name, 2)))
        for c in self.combos:
            segments = []
            for name, rev, L, xs in points:
                T = [float(an.frame_forces_at(c.case, name, x, relative=False)[3]) * c.factor * u.moment
                     for x in xs]
                # the short intervals across a point load (a jump of T) are not segments
                segs = [((b - a) * u.length, Ta, Tb) for a, b, Ta, Tb in zip(xs, xs[1:], T, T[1:])
                        if b - a > 1e-6 * L]
                # reversing the axis turns both phi and x: the internal torque keeps its sign
                segments += [(l, Tb, Ta) for l, Ta, Tb in reversed(segs)] if rev else segs
            res["T_max"][c.label] = max(max(abs(a), abs(b)) for _, a, b in segments)
            cases = [(a, b) for a in _options(ends[0]) for b in _options(ends[1])]
            res["analysed"][c.label] = TorsionLine(segments, mat["E"] * Iw, mat["G"] * It, (False, False))
            res["lines"][c.label] = [_held_line(segments, mat["E"] * Iw, mat["G"] * It, fx)
                                     for fx in cases]
            res["B_max"][c.label] = max(ln.largest_bimoment() for ln, _ in res["lines"][c.label])
        self._chains[key] = res
        return res

    def member(self, frame: str, stations) -> Optional[MemberTorsion]:
        """Torsion of a frame at its stations (StationForces); None when the section is not an I
        with the data the split needs."""
        m, an = self.model, self.analysis
        s = m.sections[m.frames[frame].section]
        if s.shape != "I" or not s.dims or (s.Iw is None and not s.I2):
            return None
        chain, ends, problem = self._chain(frame)
        res = self._solve(chain, ends, problem)
        x0, rev, L = res["start"][frame]
        names = res["ends"]
        out = MemberTorsion(tuple(n for n, _ in chain), f"{names[0]} / {names[1]}", res["T_max"],
                            problem=res["problem"], B_max=res["B_max"])
        el, fr = an.elements[frame], m.frames[frame]
        by_label = {c.label: c for c in self.combos}
        for st in stations:
            c = by_label[st.combination]
            x = x0 + (L - st.x if rev else st.x)
            sign = -1.0 if rev else 1.0
            lines = res["lines"][st.combination]
            # rotation of the analysis: that of an end of the frame not released for torsion, plus
            # the St Venant twist up to the station with the rigidity of the element
            node, xe = (fr.node_j, L) if fr.release_i[3] else (fr.node_i, 0.0)
            phi0 = float(el.R[0] @ an.displacement(c.case, node)[3:6]) * c.factor
            GJ = el.c[3] * self.units.force * self.units.length ** 2
            ln = res["analysed"][st.combination]
            xe = x0 + (L - xe if rev else xe)
            twist = sign * (ln.st_venant_rotation(x) - ln.st_venant_rotation(xe)) * ln.GIt / GJ
            Tt = Tw = B = phi = 0.0
            for line, dT in lines:
                t, b, r = line.at(x)
                Tt, B = max(Tt, abs(t)), max(B, abs(b))
                Tw = max(Tw, abs(st["T"] + dT - t))
                phi = max(phi, abs(phi0 + twist + sign * (r - ln.st_venant_rotation(x))))
            out.stations[(st.combination, st.x)] = StationTorsion(Tt, Tw, B, phi)
        return out


def _held_line(segments, EIw: float, GIt: float, fixed) -> Tuple[TorsionLine, float]:
    """The torsion line of a member and the constant torque dT added to T.

    The analysis shares a torque applied between two supports by the St Venant stiffness alone. With
    warping prevented at one end only that share changes (as the reactions of a propped cantilever). dT
    restores the end rotations: the torque is divided into its mean, which turns one end against the
    other and is kept as analysed, and the rest, which must not turn them. dT = 0 when both ends
    are free, and when the member and its loads are symmetric."""
    line = TorsionLine(segments, EIw, GIt, fixed)
    if not any(fixed):
        return line, 0.0
    L = line.x[-1]
    mean = sum(0.5 * (a + b) * l for l, a, b in segments) / L
    unit = TorsionLine([(l, 1.0, 1.0) for l, _, _ in segments], EIw, GIt, fixed).phi[-1]
    dT = mean - line.phi[-1] / unit
    if abs(dT) <= 1e-9 * max(max(abs(a), abs(b)) for _, a, b in segments):
        return line, 0.0
    return TorsionLine([(l, a + dT, b + dT) for l, a, b in segments], EIw, GIt, fixed), float(dT)


def _options(condition: str) -> Tuple[bool, ...]:
    return {"free": (False,), "fixed": (True,), "auto": (False, True)}[condition]
