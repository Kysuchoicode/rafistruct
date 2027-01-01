"""Stability of members whose section varies along them, ANSI/AISC 360-22 (LRFD), roadmap step 13.17c.

Chapters E and F of the Specification are written for uniform members. The method is the one of AISC Design Guide 25, "Frame Design Using
Nonprismatic Members", 2nd edition (R.C. Kaehler, D.W. White, Y.D. Kim et al.), written as [DG25] below. It was written for ANSI/AISC
360-16 and is used here with the equations of 360-22. Doubly symmetric I-sections. For each design combination:

- Elastic buckling, [DG25] 5.3.2 and 5.4.3: gamma_e is the factor on the loads at which an unbraced length buckles. It comes from the line
  models of ``varying_buckling.py``, each unbraced length alone with simply supported ends ([DG25] 5.3.1, 5.4.3; continuity over the braces is
  left out): flexure about x-x (l_major), about y-y (l_minor), torsion and lateral-torsional buckling (l_ltb), with the
  actual moment diagram, load at the centroid. J = 0 for lateral-torsional buckling where the web is slender anywhere in the unbraced
  length ([DG25] 5.4.3.3).
- Compression, at every station: Fe = gamma_e Pr / Ag, with the smallest gamma_e of the unbraced lengths at the station ([DG25] 5.3.2);
  Fn from E3; effective widths of slender elements E7.1; Pn = Fn Ae.
- Flexure, at every station: the smallest of compression flange yielding ([DG25] 5.4.2), lateral-torsional buckling with
  gamma_e fr ([DG25] 5.4.3.1, for general nonprismatic lengths) and flange local buckling ([DG25] 5.4.4). For compact webs these are the values
  of F2 and F3, else of F4 and F5.
- Combined, for each unbraced length of l_ltb: H1.1 with the largest Pr/Pc and the largest Mr/Mc in it ([DG25] 5.3.1.5, 5.5.1).

Not supported, with the reason: outside the scope of [DG25] 1.2 (taper above 15 degrees, bf/2tf > 18, tf < tw, bf < h/7,
h/tw > 0.40 E/Fy or 260), torsion, other shapes, a jump of the depth, k_minor above 1 and k_ltb other than 1, cantilevers, parts of a longer
member, minor axis bending with slender flanges or noncompact flanges of welded sections.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import aisc360_22 as aisc
from .framework import MemberData, VaryingSection
from .results import CheckResult
from .varying_buckling import NotCovered, OutOfPlane, in_plane_factor, mesh

if TYPE_CHECKING:
    from .aisc360_22 import AISC360_22

NAME = "member stability"
CLAUSE = "AISC 360-22 E, F, H1.1 with AISC Design Guide 25 (2nd ed.)"
FL_FY = 0.7                         # (F4-6a): FL = 0.7 Fy, doubly symmetric sections
MAX_TAPER = 15.0                    # [DG25] 1.2(3), degrees
MAX_FLANGE = 18.0                   # [DG25] (1-1)
MIN_FLANGE_WIDTH = 1.0 / 7.0        # [DG25] (1-2), bf / h
MAX_WEB = 260.0                     # F13.2, webs without transverse stiffeners
E71 = {"web": (0.18, 1.31), "flange": (0.22, 1.49)}     # Table E7.1: c1, c2
ELEMENTS = 12                       # smallest number of elements in an unbraced length


def effective_area(g: aisc.IShape, A: float, E: float, Fy: float, Fn: float) -> float:
    """Ae of E7.1: (E7-2) be = b when lambda <= lambda_r sqrt(Fy/Fn), else (E7-3) be = b (1 - c1 sqrt(Fel/Fn)) sqrt(Fel/Fn), with
    (E7-5) Fel = (c2 lambda_r / lambda)^2 Fy. lambda_r of Table B4.1a."""
    cc = aisc.classify_compression(g, E, Fy)

    def lost(part: str, b: float, lam: float, lam_r: float) -> float:
        if lam <= lam_r * math.sqrt(Fy / Fn):
            return 0.0
        c1, c2 = E71[part]
        q = c2 * lam_r / lam * math.sqrt(Fy / Fn)
        return b - min(b * (1.0 - c1 * q) * q, b)
    return A - 2.0 * g.tf * lost("flange", g.bf, cc.lam_f, cc.lam_rf) - g.tw * lost("web", g.h, cc.lam_w, cc.lam_rw)


def web_factors(g: aisc.IShape, Sx: float, Zx: float, E: float, Fy: float) -> Tuple[float, float]:
    """(Rpc, Rpg): web plastification factor (F4-9a), (F4-9b), 1.0 for slender webs, and bending strength reduction factor (F5-6),
    1.0 for compact and noncompact webs ([DG25] 5.4.1). Mp = Fy Zx <= 1.6 Fy Sx."""
    fc = aisc.classify_flexure(g, E, Fy)
    shape = min(Zx / Sx, 1.6)
    if fc.web == "compact":
        return shape, 1.0
    if fc.web == "noncompact":
        return min(shape - (shape - 1.0) * (fc.lam_w - fc.lam_pw) / (fc.lam_rw - fc.lam_pw), shape), 1.0
    aw = g.h * g.tw / (g.bf * g.tf)                                                              # (F4-12)
    if aw > 10.0:
        raise NotCovered(f"aw = hc tw / (bfc tfc) = {aw:.1f} is above 10 (F5.2)")
    return 1.0, min(1.0 - aw / (1200.0 + 300.0 * aw) * (fc.lam_w - 5.7 * math.sqrt(E / Fy)), 1.0)     # (F5-6)


def mn_section(g: aisc.IShape, Sx: float, Zx: float, E: float, Fy: float) -> Tuple[float, str]:
    """Nominal flexural strength without lateral-torsional buckling: compression flange yielding, [DG25] (5-21) = (F2-1), (F4-1), (F5-1), and
    flange local buckling, [DG25] (5-42) = (F3-1), (F4-13), (F5-8) and (5-43) = (F3-2), (F4-14), (F5-9)."""
    Rpc, Rpg = web_factors(g, Sx, Zx, E, Fy)
    fc, My = aisc.classify_flexure(g, E, Fy), Fy * Sx
    top = Rpc * Rpg * My
    kc = min(max(4.0 / math.sqrt(g.lam_w), 0.35), 0.76)                                         # Table B4.1b note [a]
    lam_rf = fc.lam_rf if g.rolled else 0.95 * math.sqrt(kc * E / (FL_FY * Fy))                 # Table B4.1b Cases 10 and 11
    if fc.lam_f <= fc.lam_pf:
        return top, "compression flange yielding"
    if fc.lam_f < lam_rf:
        mn = Rpg * (Rpc * My - (Rpc * My - FL_FY * My) * (fc.lam_f - fc.lam_pf) / (lam_rf - fc.lam_pf))
    else:
        mn = 0.9 * Rpg * E * kc * Sx / fc.lam_f ** 2
    return min(mn, top), "flange local buckling"


def mn_ltb(Rpc: float, Rpg: float, Fy: float, Sx: float, Fe: float) -> float:
    """Nominal flexural strength for lateral-torsional buckling with the elastic buckling stress Fe = gamma_e fr of the compression flange,
    [DG25] 5.4.3.1: no reduction for Fe / Fy >= pi^2 / 1.1^2; (5-23), in the place of (F4-2) and (F5-3); (5-24) for Fe <= FL."""
    top, q = Rpc * Rpg * Fy * Sx, Fe / Fy
    if q >= (math.pi / 1.1) ** 2:
        return top
    if q > FL_FY:
        s = (math.pi / math.sqrt(q) - 1.1) / (math.pi / math.sqrt(FL_FY) - 1.1)
        return min(top * (1.0 - (1.0 - FL_FY / Rpc) * s), top)
    return min(Rpg * Fe * Sx, top)


def h1_1(p: float, m: float) -> float:
    """H1.1 for p = Pr/Pc and m = Mrx/Mcx + Mry/Mcy: (H1-1a), (H1-1b); not below one of the two alone."""
    return max(p, m, p + 8.0 / 9.0 * m if p >= 0.2 else p / 2.0 + m)


def unbraced(ratio: float, what: str) -> List[Tuple[float, float]]:
    """Unbraced lengths as fractions of the member, braces at every ``ratio`` from end i as for uniform members (``AISC360_22.segments``)."""
    if ratio > 1.0 + aisc.PART_TOL:
        raise NotCovered(f"the unbraced length ratio {what} = {ratio:g} is above 1 (part of a longer member)")
    out, a = [], 0.0
    while a < 1.0 - 1e-9:
        b = min(a + ratio, 1.0)
        out.append((a, b))
        a = b
    return out


def _in_scope(g: aisc.IShape, E: float, Fy: float, x: float) -> None:
    """[DG25] 1.2; F13.2."""
    for wrong, text in ((g.lam_f > MAX_FLANGE, f"bf/2tf = {g.lam_f:.1f} is above {MAX_FLANGE:g}"),
                        (g.tf < g.tw, "the flange is thinner than the web"),
                        (g.bf < MIN_FLANGE_WIDTH * g.h, f"bf = {g.bf:.0f} mm is below h/7"),
                        (g.lam_w > min(0.40 * E / Fy, MAX_WEB), f"h/tw = {g.lam_w:.0f} is above 0.40 E/Fy or {MAX_WEB:g} (F13.2)")):
        if wrong:
            raise NotCovered(f"{text} at {x:.0f} mm from end i, outside the scope of AISC Design Guide 25, 1.2")


def check_varying(code: "AISC360_22", md: MemberData, section: VaryingSection) -> List[CheckResult]:
    try:
        return _Member(code, md, section).check()
    except NotCovered as exc:
        return [CheckResult.not_supported(NAME, CLAUSE, f"the section varies along the member: {exc}", member_check=True)]


class _Member:
    def __init__(self, code: "AISC360_22", md: MemberData, section: VaryingSection):
        self.code, self.md, self.section = code, md, section
        d, L = md.design, md.length
        self.cuts = {x: [self._geometry(s) for s in section.at(x)] for x in sorted({st.x for st in md.stations} | set(section.breaks))}
        self.E, self.G = md.material.get("E"), md.material.get("G")
        if self.G is None or not self.G > 0.0:
            raise ValueError(f"Frame '{md.frame}': material '{md.material.get('name')}' has no shear modulus G; AISC 360-22 E4 needs it")
        self.Fy = md.material["fy"]
        if md.cantilever or any(md.free_ends):
            raise NotCovered("a free end (cantilever) is not supported")
        if any(md.runs_on):
            raise NotCovered("the frame is only a part of a longer member: nothing holds the node where the next frame goes on. Model the member "
                             "between its supports as one frame with a section of several segments, or model the members that brace it")
        if d.k_minor > 1.0 + 1e-9:
            raise NotCovered(f"the effective length factor k_minor = {d.k_minor:g} is above 1")
        if d.k_ltb != 1.0 and not d.ltb_restrained:
            raise NotCovered(f"k_ltb = {d.k_ltb:g}: the method has no effective length factor for lateral-torsional buckling; set k_ltb = 1")
        self._shape()
        self.lengths = {k: [(a * L, b * L) for a, b in unbraced(getattr(d, k), k)] for k in ("l_major", "l_minor", "l_ltb")}
        self.cache: Dict[float, tuple] = {}
        self.nodes = {seg: self._mesh(*seg) for segs in self.lengths.values() for seg in segs}
        self.models: Dict[tuple, OutOfPlane] = {}

    def _geometry(self, s: dict):
        from dataclasses import replace
        inp = self.code._inputs(replace(self.md, section=s))
        if inp is None:
            raise NotCovered(f"section '{s.get('name')}' is not a doubly symmetric I-section with dimensions")
        return s, inp[0]

    def _shape(self) -> None:
        last: Optional[Tuple[float, float]] = None
        for x, here in self.cuts.items():
            for _, g in here:
                _in_scope(g, self.E, self.Fy, x)
            hs = [g.ho for _, g in here]
            if max(hs) - min(hs) > 1e-6 * max(hs):
                raise NotCovered(f"the depth of the section jumps at {x:.0f} mm from end i")
            if last is not None and x - last[0] > 1e-6 * self.md.length \
                    and abs(hs[0] - last[1]) > math.tan(math.radians(MAX_TAPER)) * (x - last[0]) * (1.0 + 1e-6):
                raise NotCovered(f"the taper before {x:.0f} mm from end i is above {MAX_TAPER:g} degrees")
            last = (x, hs[0])

    def _mesh(self, a: float, b: float) -> np.ndarray:
        n = a + mesh(b - a, [x - a for x in self.section.breaks if a < x < b], ELEMENTS)
        n[-1] = b
        return n

    def _one(self, x: float) -> tuple:
        if x not in self.cache:
            self.cache[x] = self._geometry(self.section.at(x)[0])       # only read inside the elements
        return self.cache[x]

    def _out_of_plane(self, seg: tuple, ltb: bool) -> OutOfPlane:
        """Unbraced length with fork ends; for torsion alone (ltb False) the axis is held sideways."""
        key = (seg, ltb)
        if key not in self.models:
            a, b = seg
            slender = any(aisc.classify_flexure(g, self.E, self.Fy).web == "slender" for x, here in self.cuts.items() if a <= x <= b
                          for _, g in here)

            def prop(x: float) -> Dict[str, float]:
                s, g = self._one(x)
                return {"h": g.ho, "Iz": s["I2"], "It": 0.0 if ltb and slender else s["J"], "r02": (s["I2"] + s["I3"]) / s["A"]}
            held = [(x, "fork") for x in seg] + ([] if ltb else [(x, "lateral") for x in self.nodes[seg]])
            self.models[key] = OutOfPlane(self.nodes[seg], prop, self.E, self.G, held)
        return self.models[key]

    def check(self) -> List[CheckResult]:
        best: Optional[CheckResult] = None
        for combo in self.md.combinations:
            r = self._combination(combo)
            if r is not None and (best is None or r.ratio > best.ratio):
                best = r
        return [] if best is None else [best]

    def _forces(self, sts) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """P, Mx, My with the noise removed."""
        every = [s for here in self.cuts.values() for s, _ in here]
        out = []
        for k, prop in (("P", "A"), ("M3", "Wpl3"), ("M2", "Wpl2")):
            v = np.array([st[k] for st in sts])
            v[np.abs(v) <= aisc.ZERO * min(s[prop] for s in every) * self.Fy] = 0.0
            out.append(v)
        return tuple(out)

    def _gammas(self, xs, comp) -> List[Tuple[str, tuple, float]]:
        """(mode, unbraced length, gamma_e) under the compression alone."""
        N, d = (lambda x: np.interp(x, xs, comp)), self.md.design
        out = []
        for mode, k, I, factor in (("flexural buckling x-x", "l_major", "I3", max(d.k_major, 1.0)), ("flexural buckling y-y", "l_minor", "I2", 1.0)):
            for seg in self.lengths[k]:
                out.append((mode, seg, in_plane_factor(self.nodes[seg], lambda x: self.E * self._one(x)[0][I], N, seg) / factor ** 2))
        for seg in self.lengths["l_ltb"]:
            out.append(("torsional buckling", seg, self._out_of_plane(seg, False).factor(N, np.zeros_like)))
        return out

    def _combination(self, combo: str) -> Optional[CheckResult]:
        md, E, Fy = self.md, self.E, self.Fy
        sts = md.forces(combo)
        if any(abs(st["T"]) > 1e-6 * Fy / math.sqrt(3.0) * s["J"] / max(g.tf, g.tw) for st in sts for s, g in self.cuts[st.x]):
            raise NotCovered("torsion is not supported")
        P, M, My = self._forces(sts)
        if not (P.any() or M.any() or My.any()):
            return None
        xs, comp, tol = np.array([st.x for st in sts]), np.maximum(-P, 0.0), 1e-6 * md.length
        inside = lambda x, seg: seg[0] - tol <= x <= seg[1] + tol
        gammas = self._gammas(xs, comp) if comp.any() else []
        minor = [self._minor(st.x, m) for st, m in zip(sts, My)]

        worst = None
        for seg in self.lengths["l_ltb"]:
            here = [k for k, x in enumerate(xs) if inside(x, seg)]
            g_ltb = math.inf
            if M[here].any() and not md.design.ltb_restrained:
                g_ltb = self._out_of_plane(seg, True).factor(np.zeros_like, lambda x: np.interp(x, xs, M))
            # a station at a brace belongs to both sides, each with its own buckling lengths
            own = [g for g in gammas if min(g[1][1], seg[1]) - max(g[1][0], seg[0]) > tol]
            axial = {k: self._axial(xs[k], P[k], [g for g in own if inside(xs[k], g[1])]) for k in here}
            major = {k: self._major(xs[k], M[k], g_ltb) for k in here}
            kp, km = max(here, key=lambda k: axial[k][0]), max(here, key=lambda k: major[k][0])
            p, mx, my = axial[kp][0], major[km][0], max(minor[k] for k in here)
            r = h1_1(p, mx + my)
            if worst is None or r > worst[0]:
                worst = (r, seg, kp, km, axial[kp], major[km], my, g_ltb)
        r, seg, kp, km, ax, mj, my, g_ltb = worst
        p, mx = ax[0], mj[0]
        vals = {"Fy": Fy, "E": E, "Lb from": seg[0], "Lb to": seg[1], "Pr/Pc": p, "Mrx/Mcx": mx, "Mry/Mcy": my}
        if p > 0.0:
            vals.update({"Pr": abs(P[kp]), "Pr at": xs[kp]}, **ax[1])
        if mx > 0.0:
            vals.update({"Mrx": abs(M[km]), "Mrx at": xs[km]}, **mj[1])
            if math.isfinite(g_ltb):
                vals["gamma_e LTB"] = g_ltb
        vals["note"] = aisc.SECOND_ORDER
        eq = "(H1-1a)" if p >= 0.2 else "(H1-1b)"
        how = f"H1.1 {eq}" if p > 0.0 and mx + my > 0.0 else "compression" if p > 0.0 and P[kp] < 0.0 else "tension" if p > 0.0 else "flexure"
        parts = [t for t in (ax[1].get("axial limit state"), mj[1].get("flexural limit state")) if t]
        return CheckResult(NAME, f"{how}, AISC Design Guide 25 (2nd ed.) 5.3.2, 5.4.3.1, 5.5.1" + (f"; {', '.join(parts)}" if parts else ""),
                           r, None, None, vals, combo, xs[km] if mx > 0.0 else xs[kp], member_check=True)

    def _axial(self, x: float, P: float, gammas: Sequence) -> Tuple[float, dict]:
        """Pr / Pc at a station and the values behind it."""
        if P == 0.0:
            return 0.0, {}
        if P > 0.0:
            A = min(s["A"] for s, _ in self.cuts[x])
            return P / (aisc.PHI_T * self.Fy * A), {"A": A, "Pn": self.Fy * A, "axial limit state": "tensile yielding D2(a)"}
        mode, _, gamma = min(gammas, key=lambda g: g[2])
        out = (0.0, {})
        for s, g in self.cuts[x]:
            Fe = gamma * -P / s["A"]
            Fn, eq = aisc.fn_compression(self.Fy, Fe)
            Ae = effective_area(g, s["A"], self.E, self.Fy, Fn)
            r = -P / (aisc.PHI_C * Fn * Ae)
            if r > out[0]:
                out = (r, {"A": s["A"], "Ae": Ae, "gamma_e": gamma, "Fe": Fe, "Fn": Fn, "Pn": Fn * Ae, "axial limit state": f"{mode} {eq}"})
        return out

    def _major(self, x: float, M: float, gamma: float) -> Tuple[float, dict]:
        """Mrx / Mcx at a station and the values behind it."""
        out = (0.0, {})
        for s, g in self.cuts[x] if M != 0.0 else ():
            Sx, Zx = s["Wel3"], s["Wpl3"]
            Rpc, Rpg = web_factors(g, Sx, Zx, self.E, self.Fy)
            Mn, what = mn_section(g, Sx, Zx, self.E, self.Fy)
            ltb = mn_ltb(Rpc, Rpg, self.Fy, Sx, gamma * abs(M) / Sx)
            if ltb < Mn:
                Mn, what = ltb, "lateral-torsional buckling"
            r = abs(M) / (aisc.PHI_B * Mn)
            if r > out[0]:
                out = (r, {"Sx": Sx, "Zx": Zx, "Rpc": Rpc, "Rpg": Rpg, "Mn LTB": ltb, "Mn": Mn, "flexural limit state": what})
        return out

    def _minor(self, x: float, M: float) -> float:
        """Mry / Mcy at a station, F6.1 (F6-1) and F6.2(b) (F6-2)."""
        if M == 0.0:
            return 0.0
        Mn = []
        for s, g in self.cuts[x]:
            fc = aisc.classify_flexure(g, self.E, self.Fy)
            Mp, low = min(s["Wpl2"], 1.6 * s["Wel2"]) * self.Fy, FL_FY * self.Fy * s["Wel2"]
            if fc.flange != "compact" and not (fc.flange == "noncompact" and g.rolled):
                raise NotCovered(f"minor axis bending with a {fc.flange} flange at {x:.0f} mm from end i")
            Mn.append(Mp if fc.flange == "compact" else Mp - (Mp - low) * (fc.lam_f - fc.lam_pf) / (fc.lam_rf - fc.lam_pf))
        return abs(M) / (aisc.PHI_B * min(Mn))
