"""ACI CODE-318-19, SI edition (ACI 318M-19): beams and columns with a rectangular section (roadmap steps 3.7 and 3.8).

Beams: needed longitudinal steel on both faces and needed stirrups, and the check of the steel that is given.
Columns: axial force with bending about both axes from strain compatibility, second-order effects by moment
magnification, shear along both axes, ties.

Scope: normalweight concrete with fc' from 17 to 55 MPa, bars with fy up to 550 MPa, tied members that are not
prestressed. Not covered and reported as "not supported": design for torsion above the threshold, bending and shear of
beams about the weak axis, sway columns without the magnifier of the storey. Not covered at all: seismic detailing (chapter 18),
deflection, crack control (24.3), anchorage and splices, structural integrity (9.7.7), openings.

Units N, mm, MPa; forces from the framework with the signs (P > 0 tension, M3 > 0 bottom face in tension). The clause
numbers are those of ACI CODE-318-19.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .framework import MemberData, StationForces
from .rc_member import RCBeam, Steel, Unsupported, ZERO, column_interaction, end_moments, governing_row, required_steel, tie_area
from .rc_section import Interaction, Point, RCSection, StressBlock, Strength, column_bars
from .results import CheckResult

STD = "ACI 318-19"
ES = 200000.0                    # 20.2.2.2
EPS_CU = 0.003                   # 22.2.2.1
PHI_C, PHI_T, PHI_V = 0.65, 0.90, 0.75       # Table 21.2.2 (compression-controlled with ties, tension-controlled); Table 21.2.1(b), (c)
FC_RANGE = (17.0, 55.0)          # Table 19.2.1.1; upper limit of this module
FY_RANGE = (280.0, 550.0)        # 9.6.1.2, 22.4.2.1: 550 MPa
FYT_MAX = 420.0                  # Table 20.2.2.4(a), shear
K_STIFF = 0.75                   # 6.6.4.5.2
BEAM_AXIAL = 0.10                # 9.3.3.1
BIAXIAL = 0.2                    # RafiStruct: M2 / b up to this part of M3 / h is neglected in beams (the code has no rule)
SECOND_ORDER_MAX = 1.4           # 6.2.5.3
NOTE = "beams: moments of sway frames must include the second-order effects (6.6.4.6.3)"


def beta1(fc: float) -> float:
    """Table 22.2.2.4.3."""
    return min(max(0.85 - 0.05 * (fc - 28.0) / 7.0, 0.65), 0.85)


@dataclass(frozen=True)
class RCData:
    """Rectangle with its materials, mm and MPa. b is parallel to axis 3, h to axis 2."""

    h: float
    b: float
    fc: float
    fy: float
    fyt: float           # used for shear, at most 420 MPa

    @property
    def Ag(self) -> float:
        return self.h * self.b

    @property
    def eps_ty(self) -> float:
        return self.fy / ES                                                              # 21.2.2.1

    @property
    def block(self) -> StressBlock:
        return StressBlock(0.85 * self.fc, beta1(self.fc), EPS_CU, self.fy, ES)          # 22.2.2.4.1

    def phi(self, eps_t: float) -> float:
        """Table 21.2.2, ties."""
        return PHI_C + (PHI_T - PHI_C) * min(max((eps_t - self.eps_ty) / 0.003, 0.0), 1.0)

    def reduce(self, p: Point) -> Point:
        f = self.phi(p.eps_t)
        return p._replace(N=f * p.N, M2=f * p.M2, M3=f * p.M3)


@dataclass(frozen=True)
class Shear:
    """Nominal strengths, N. limit: greatest Vs, 22.5.1.2."""

    Vc: float
    Vs: float
    limit: float

    @property
    def design(self) -> float:
        return PHI_V * (self.Vc + min(self.Vs, self.limit))                              # (22.5.1.1)


class ACI318_19:
    """ACI CODE-318-19 beams and columns. No parameters: the strength reduction factors are fixed by the Code."""

    name = "ACI CODE-318-19 (SI)"
    basis = "ASCE7"
    needs_beyond = True      # moments of the next frames of a divided beam

    @staticmethod
    def parameters() -> Dict[str, object]:
        """Factors in use (fixed by the Code), for the design report."""
        return {"phi, compression-controlled (Table 21.2.2)": PHI_C, "phi, tension-controlled (Table 21.2.2)": PHI_T,
                "phi, shear and torsion (Table 21.2.1)": PHI_V, "second-order effects": NOTE}

    # ------------------------------------------------------------------ input
    @staticmethod
    def data(h: float, b: float, fc: float, fy: float, fyt: Optional[float] = None) -> RCData:
        return RCData(h, b, fc, fy, min(fy if fyt is None else fyt, FYT_MAX))

    def _inputs(self, md: MemberData) -> Tuple[Optional[RCData], str, str]:
        """Section data, the kind of member and the reason why it is not supported."""
        s, m = md.section, md.material
        if s["shape"] != "rectangle" or not s["dims"]:
            return None, "", f"only rectangular concrete sections are supported (section '{s['name']}')"
        if m["fc"] is None:
            return None, "", f"material '{m['name']}' has no concrete strength fc (fc')"
        if s["rebar"] is None:
            return None, "", f"section '{s['name']}' has no reinforcement layout"
        if m["fyr"] is None:
            return None, "", f"material '{m['name']}' has no yield strength of the reinforcement fyr (fy)"
        if md.section_only:
            return None, "", "the section varies along the member, which is not supported for concrete"
        kind = s["rebar"]["kind"]
        if md.design.member_type not in (None, kind):
            return None, "", (f"the design data say '{md.design.member_type}', but the reinforcement layout of section "
                              f"'{s['name']}' is for a {kind}")
        # the 0.5 % is for values converted from psi (8000 psi = 55.2 MPa, 80 ksi = 551.6 MPa)
        for k, t, (low, high), clause in (("fc", "fc'", FC_RANGE, "19.2.1.1"), ("fyr", "fy", FY_RANGE, "20.2.2"), ("fyw", "fyt", FY_RANGE, "20.2.2")):
            if not low * 0.995 <= m[k] <= high * 1.005:
                return None, "", f"{t} = {m[k]:.4g} MPa is outside {low:.0f} to {high:.0f} MPa ({clause} and the scope of this check)"
        return self.data(s["dims"]["depth"], s["dims"]["width"], m["fc"], m["fyr"], m["fyw"]), kind, ""

    # ------------------------------------------------------------------ shear, 22.5
    @staticmethod
    def least_ties(g: RCData, bw: float) -> float:
        """Av,min / s, Table 9.6.3.4 and 10.6.2.2."""
        return max(0.062 * math.sqrt(g.fc), 0.35) * bw / g.fyt

    def shear(self, g: RCData, d: float, bw: float, As: float, N: float = 0.0, av: float = 0.0, enough: Optional[bool] = None) -> Shear:
        """Strength of a section bw x d. As: tension steel; N: compression positive; av: area of the legs per mm;
        enough: Vc for a section with the least stirrups (None: from ``av``)."""
        root = math.sqrt(g.fc)                                                           # 22.5.3.1: at most 8.3 MPa
        if enough is None:
            enough = av >= self.least_ties(g, bw) * (1.0 - 1e-9)
        axial = min(N / (6.0 * g.Ag), 0.05 * g.fc)                                       # 22.5.5.1.2
        steel = 0.66 * (As / (bw * d)) ** (1.0 / 3.0) * root
        if enough:
            v = max(0.17 * root, steel) + axial                                          # Table 22.5.5.1 (a), (b)
        else:
            v = min(math.sqrt(2.0 / (1.0 + 0.004 * d)), 1.0) * steel + axial             # Table 22.5.5.1 (c), 22.5.5.1.3
        v = min(max(v, 0.0), 0.42 * root)                                                # 22.5.5.1.1
        # RafiStruct: legs below the least area are not counted
        return Shear(v * bw * d, av * g.fyt * d if enough else 0.0, 0.66 * root * bw * d)          # (22.5.8.5.3), (22.5.1.2)

    def needed_ties(self, g: RCData, V: float, d: float, bw: float, As: float, N: float, share: float = 1.0) -> float:
        """Av / s for phi Vn = V / share."""
        s = self.shear(g, d, bw, As, N, enough=True)
        return max((V / (PHI_V * share) - s.Vc) / (g.fyt * d), 0.0)                      # 22.5.8.1

    @staticmethod
    def spacing(g: RCData, Vs: float, d: float, bw: float) -> Tuple[float, float]:
        """Greatest distance of the legs along and across the member, Tables 9.7.6.2.2 and 10.7.6.5.2."""
        if Vs > 0.33 * math.sqrt(g.fc) * bw * d:
            return min(d / 4.0, 300.0), min(d / 2.0, 300.0)
        return min(d / 2.0, 600.0), min(d, 600.0)

    @staticmethod
    def threshold_torsion(g: RCData, N: float) -> float:
        """phi Tth, Table 22.7.4.1(a) (a), (c)."""
        root = math.sqrt(g.fc)
        return PHI_V * 0.083 * root * g.Ag ** 2 / (2.0 * (g.h + g.b)) * math.sqrt(max(1.0 + N / (0.33 * g.Ag * root), 0.0))

    # ------------------------------------------------------------------ member
    def check_member(self, md: MemberData) -> List[CheckResult]:
        g, kind, reason = self._inputs(md)
        if g is None:
            return [CheckResult.not_supported("section", STD, reason)]
        try:
            return (_Beam(self, md, g) if kind == "beam" else _Column(self, md, g)).run()
        except Unsupported as exc:
            return [CheckResult.not_supported(exc.name, exc.clause, str(exc))]

    def interaction(self, md: MemberData) -> Interaction:
        """Curves of the interaction diagram of a column with its design forces (ValueError when there is none)."""
        return column_interaction(self, md, _Column)


def _torsion(code: ACI318_19, md: MemberData, g: RCData) -> Optional[CheckResult]:
    """Torsion is neglected below phi Tth, 9.5.4.1 and 10.5.4.1."""
    worst = None
    for st in md.stations:
        T = abs(st["T"])
        if T <= ZERO * g.Ag * min(g.h, g.b) * g.fc:
            continue
        R = code.threshold_torsion(g, -st["P"])
        r = T / R if R > 0.0 else math.inf
        if worst is None or r > worst[0]:
            worst = (r, st, R)
    if worst is None:
        return None
    r, st, R = worst
    kw = dict(combination=st.combination, station=st.x)
    clause = f"{STD} 9.5.4.1, 22.7.4.1"
    if r >= 1.0:
        return CheckResult.not_supported("torsion", clause, f"Tu / (phi Tth) = {r:.3g}: the torsion is not below the threshold and the member needs "
                                         "a design for torsion, which is not supported (also where the torsion comes only from "
                                         "compatibility, 22.7.3.2)", **kw)
    return CheckResult("torsion", clause, r, abs(st["T"]), R, quantity="moment", values={"phi Tth": R}, **kw)


# ---------------------------------------------------------------------------------------- beams (3.7)
class _Beam(RCBeam):
    BENDING = f"{STD} 22.2, 9.5.1.1; moment shifted by d, 9.7.3.3"
    AREA, AREA_MIN = f"{STD} 22.2, 9.3.3.1, 9.6.1", f"{STD} 9.6.1.2, 9.6.1.3"
    SYMBOLS = ("Mu", "Pu", "Mu shifted")

    def __init__(self, code: ACI318_19, md: MemberData, g: RCData):
        super().__init__(md, g.h, g.b, g.block, g.reduce)
        self.code, self.g = code, g
        self.xi_lim = EPS_CU / (EPS_CU + g.eps_ty + 0.003)                               # 9.3.3.1, tension-controlled

    def strengths(self) -> Dict[str, float]:
        return {"fc'": self.g.fc, "fy": self.g.fy}

    def steel(self, M: float, N: float, d: float, d2: float) -> Steel:
        return required_steel(M / PHI_T, N / PHI_T, self.h, self.b, d, d2, self.block, self.xi_lim)      # 22.2

    def least(self, d: float, needed: float, N: float = 0.0) -> float:
        low = max(0.25 * math.sqrt(self.g.fc), 1.4) / min(self.g.fy, 550.0) * self.b * d       # 9.6.1.2
        return min(low, 4.0 / 3.0 * needed)                                              # 9.6.1.3

    def ductility(self, face: str, A: float, A2: float, st: StationForces) -> Optional[CheckResult]:
        s = self.strength(face, A, A2)
        N = -st["P"]
        if not s.tension.N < N < s.squash.N:
            return None
        p = s.moment_at(N, 0.0 if face == "bottom" else math.pi)
        x = p.c / self.d[face]
        return CheckResult(f"ductility, {face} steel", f"{STD} 9.3.3.1", x / self.xi_lim, x, self.xi_lim,
                           {"c": p.c, "eps_t": p.eps_t, "eps_t,min": self.g.eps_ty + 0.003, "As": A, "As compression face": A2},
                           st.combination, st.x)

    def torsion(self) -> Optional[CheckResult]:
        return _torsion(self.code, self.md, self.g)

    def scope(self) -> List[CheckResult]:
        out, g = {}, self.g
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            st = min(sts, key=lambda q: q["P"])
            if -st["P"] >= BEAM_AXIAL * g.fc * g.Ag:
                out.setdefault("axial force", CheckResult.not_supported(
                    "axial force", f"{STD} 9.3.3.1", f"Pu = {-st['P'] / 1000.0:.4g} kN is not below 0.1 fc' Ag: the member must be designed as a "
                    "column", combination=combo, station=st.x))
            m2, m3 = max(abs(q["M2"]) for q in sts), max(abs(q["M3"]) for q in sts)
            if m2 > self.noise_M and m2 / g.b > BIAXIAL * m3 / g.h:
                st = max(sts, key=lambda q: abs(q["M2"]))
                out.setdefault("bending M2", CheckResult.not_supported(
                    "bending M2", f"{STD} 22.2", "the bending about axis 2 is too large to be neglected (M2 / b > 0.2 M3 / h, limit of RafiStruct) and "
                    "is not supported for beams", combination=combo, station=st.x))
            st = max(sts, key=lambda q: abs(q["V3"]))
            V3 = abs(st["V3"])
            # shear below 0.083 phi sqrt(fc') bw d needs no stirrups (9.6.3.1); half of it may be neglected with V2 (22.5.1.10)
            if V3 > max(self.noise_V, 0.5 * PHI_V * 0.083 * math.sqrt(g.fc) * g.h * max(g.b - self.rebar["cover_bottom"], 0.0)):
                out.setdefault("shear V3", CheckResult.not_supported(
                    "shear V3", f"{STD} 9.6.3.1, 22.5.1.10", "the shear along axis 3 is too large to be neglected and is not supported for beams",
                    combination=combo, station=st.x))
        return list(out.values())

    # --- shear
    def _needs_ties(self, V: float, plain: Shear, d: float) -> bool:
        """9.6.3.1, Table 9.6.3.1. (The exception for beams cast with a slab is not used.)"""
        if V <= self.noise_V:
            return False
        if V > PHI_V * plain.Vc:
            return True
        return self.h > 250.0 and V > 0.083 * PHI_V * math.sqrt(self.g.fc) * self.b * d

    def shear(self, st: StationForces, V: float, N: float, d: float, Asl: float) -> Tuple[Shear, float, CheckResult, float]:
        g, code = self.g, self.code
        need = 0.0
        if self._needs_ties(V, code.shear(g, d, self.b, Asl, N), d):
            need = max(code.least_ties(g, self.b), code.needed_ties(g, V, d, self.b, Asl, N))
        s = code.shear(g, d, self.b, Asl, N, self.asw or 0.0)
        r = 0.0 if V <= self.noise_V else V / s.design if s.design > 0.0 else 1e9
        values = {"d": d, "rho_w": Asl / (self.b * d), "Vc": s.Vc, "Vs": s.Vs, "Vs,max": s.limit, "phi": PHI_V, "Pu": N}
        if self.asw is not None:
            values["Av / s"] = self.asw
        check = CheckResult("shear V2", f"{STD} 22.5.1.1, 22.5.1.2, Table 22.5.5.1", r, V, s.design, values, st.combination, st.x, quantity="force")
        return s, need, check, d                                                         # 9.7.3.3

    def _section_shear(self, st: StationForces) -> Tuple[float, float, float, float]:
        """(V, N, d, tension steel that is given)."""
        face = "bottom" if st["M3"] >= -self.noise_M else "top"
        return abs(st["V2"]), -st["P"], self.d[face], self.given(face, st) or 0.0

    def stirrups(self, need: tuple, best: Optional[CheckResult]) -> List[CheckResult]:
        g, code = self.g, self.code
        _, asw, check, _ = need
        kw = dict(combination=check.combination, station=check.station)
        tight, across, crushing, plain = math.inf, math.inf, None, None
        for st in self.md.stations:
            V, N, d, As = self._section_shear(st)
            s = code.shear(g, d, self.b, As, N, enough=True)
            top = PHI_V * (s.Vc + s.limit)
            if crushing is None or V / top > crushing.ratio:
                crushing = CheckResult("shear V2", f"{STD} 22.5.1.2", V / top, V, top, {"d": d, "Vc": s.Vc, "Vs,max": s.limit, "phi": PHI_V},
                                       st.combination, st.x, quantity="force")
            _, a, c, _ = self.shear(st, V, N, d, As)
            if a > 0.0:
                along, side = code.spacing(g, V / PHI_V - s.Vc, d, self.b)
                tight, across = min(tight, along), min(across, side)
            if plain is None or c.ratio > plain.ratio:
                plain = c
        if self.needs_compression:                                                       # 9.7.6.4.3 (b), (c); (a) is in the clause
            tight = min(tight, self.h, self.b, 48.0 * (self.rebar["tie_diameter"] or math.inf))
        note = ", 9.7.6.4 (also at most 16 bar diameters of the compression steel)" if self.needs_compression else ""
        if self.asw is None:
            if crushing.ratio > 1.0:
                return [crushing]
            if asw == 0.0 and not self.needs_compression:
                return [plain]
            values = {**check.values, "asw,req": asw, "asw,min": code.least_ties(g, self.b), "s,max": tight}
            return [CheckResult("stirrups", f"{STD} 22.5.8, 9.6.3, 9.7.6.2{note}", None, values=values, to_reinforce=True,
                                reason=f"stirrups {asw * 1000.0:.0f} mm²/m, spacing at most {tight:.0f} mm", **kw)]
        out = [best]
        if asw > 0.0 or self.needs_compression:
            legs = (self.b - 2.0 * min(self.rebar["cover_top"], self.rebar["cover_bottom"])) / (self.rebar["tie_legs_2"] - 1)
            least = code.least_ties(g, self.b) if asw > 0.0 else 0.0
            rows = [(least / self.asw, "9.6.3.4", least, self.asw), (self.s / tight, "9.7.6.2.2", self.s, tight),
                    (legs / across, "9.7.6.2.2 (across)", legs, across)]
            r, clause, demand, capacity = max(rows, key=lambda q: q[0])
            out.append(CheckResult("stirrup limits", f"{STD} {clause}{note}", r, demand, capacity,
                                   {"asw": self.asw, "asw,req": asw, "asw,min": least, "s": self.s, "s,max": tight, "distance of legs": legs}))
        return out


# ---------------------------------------------------------------------------------------- columns (3.8)
@dataclass(frozen=True)
class Slenderness:
    """Second-order effects about one axis for one combination, 6.2.5 and 6.6.4."""

    lu: float
    slenderness: float      # k lu / r
    limit: float
    neglected: bool
    delta_s: Optional[float] = 1.0     # None: needed and not given
    EI: float = 0.0
    Pc: float = math.inf
    Cm: float = 1.0
    delta: float = 1.0      # inf: Pu >= 0.75 Pc
    M2: float = 0.0         # larger end moment, with the sway part magnified
    M2min: float = 0.0

    @property
    def Mc(self) -> float:
        return self.delta * max(self.M2, self.M2min)                                     # (6.6.4.5.1)


class _Column:
    def __init__(self, code: ACI318_19, md: MemberData, g: RCData):
        self.code, self.md, self.g = code, md, g
        r = self.rebar = md.section["rebar"]
        try:
            self.bars = tuple(column_bars(g.h, g.b, r["cover"], r["n_bars_2"], r["n_bars_3"], r["bar_diameter"]))
        except ValueError as exc:
            raise Unsupported("section", STD, str(exc)) from None
        self.section = RCSection(g.h, g.b, self.bars, g.block)
        self.As = self.section.As
        Po = 0.85 * g.fc * (g.Ag - self.As) + g.fy * self.As                             # (22.4.2.2)
        self.strength = Strength(self.section, g.reduce, PHI_C * 0.80 * Po)              # Table 22.4.2.1(a)
        self.noise_M = ZERO * g.Ag * max(g.h, g.b) * g.fc
        self.noise_V = ZERO * g.Ag * g.fc
        self.rows: List[Tuple[Tuple[float, float, float], dict]] = []          # design forces (N, M2, M3) and what they are
        self.governing: Optional[Tuple[float, Tuple[float, float, float]]] = None

    def stiffness(self, axis: str) -> Tuple[float, float]:
        """(EI)eff of (6.6.4.4.4a) and (6.6.4.4.4b). Either may be used: the larger one is."""
        g, major = self.g, axis == "3"
        Ec = 4700.0 * math.sqrt(g.fc)                                                    # (19.2.2.1.b)
        Ig = g.Ag * (g.h if major else g.b) ** 2 / 12.0
        Ise = sum(b.area * (b.y2 if major else b.y3) ** 2 for b in self.bars)
        creep = 1.0 + (1.0 if self.md.design.beta_dns is None else self.md.design.beta_dns)
        return 0.4 * Ec * Ig / creep, (0.2 * Ec * Ig + ES * Ise) / creep

    def magnifier(self, axis: str, Pu: float, length: float, ratio: float, transverse: bool) -> Tuple[float, float, float, float]:
        """((EI)eff, Pc, Cm, delta). length = k lu; ratio = M1 / M2 with the sign of the Code; delta = inf when Pu >= 0.75 Pc."""
        EI = max(self.stiffness(axis))
        Pc = math.pi ** 2 * EI / length ** 2                                             # (6.6.4.4.2)
        Cm = 1.0 if transverse else 0.6 - 0.4 * ratio                                    # (6.6.4.5.3a), (6.6.4.5.3b)
        delta = max(Cm / (1.0 - Pu / (K_STIFF * Pc)), 1.0) if Pu < K_STIFF * Pc else math.inf     # (6.6.4.5.2)
        return EI, Pc, Cm, delta

    def slenderness(self, axis: str, Pu: float, M1: float, M2: float, transverse: bool, gross: float = 0.0) -> Slenderness:
        """axis "3" or "2"; Pu > 0 compression; M2 >= |M1| end moments of the analysis, M1 positive when both bend the column to the
        same side (the sign of the Code is the opposite); transverse: the moment is not linear along the member;
        gross: upper limit of the sway part of the moment."""
        g, dd = self.g, self.md.design
        major = axis == "3"
        h = g.h if major else g.b
        lu = self.md.length * (dd.l_major if major else dd.l_minor)
        k = dd.k_major if major else dd.k_minor
        braced = dd.braced_major if major else dd.braced_minor
        given = dd.delta_s_major if major else dd.delta_s_minor
        k = k if braced else max(k, 1.0)                                                 # 6.6.4.4.3
        lam = k * lu / (h / math.sqrt(12.0))                                             # (6.2.5.2)
        ratio = -M1 / M2 if M2 > self.noise_M else -1.0                                  # M1 / M2 of the Code
        limit = min(34.0 + 12.0 * ratio, 40.0) if braced else 22.0                       # (6.2.5.1a) to (6.2.5.1c)
        if lam <= limit:
            return Slenderness(lu, lam, limit, True, M2=M2)
        ds = 1.0 if braced else given
        if ds is None:
            return Slenderness(lu, lam, limit, False, None, M2=M2)
        M2 += (ds - 1.0) * gross                                                         # (6.6.4.6.1b)
        # along the length of a sway column (6.6.4.6.4) its ends are held: k = 1, 6.6.4.4.3
        EI, Pc, Cm, delta = self.magnifier(axis, Pu, (k if braced else 1.0) * lu, ratio, transverse)
        return Slenderness(lu, lam, limit, False, ds, EI, Pc, Cm, delta, M2, Pu * (15.0 + 0.03 * h))      # (6.6.4.5.4)

    def run(self) -> List[CheckResult]:
        out: List[CheckResult] = []
        limits: Dict[str, CheckResult] = {}
        rows = self.rows
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            rows += [((-st["P"], abs(st["M2"]), abs(st["M3"])), dict(st=st, where="section")) for st in sts]
            Pu = max(-q["P"] for q in sts)
            if Pu <= self.noise_V:
                continue
            sl: Dict[str, Slenderness] = {}
            for axis, k in (("3", "M3"), ("2", "M2")):
                gross = max((q.gross[k] for q in sts if q.gross is not None), default=0.0)
                s = self.slenderness(axis, Pu, *end_moments(sts, k, self.noise_M), gross)
                c = self._limits(axis, s, Pu, combo)
                old = limits.get(axis)
                if c is not None and (old is None or old.ratio is not None and (c.ratio is None or c.ratio > old.ratio)):
                    limits[axis] = c
                sl[axis] = s
            if all(s.neglected for s in sl.values()) or any(s.delta_s is None or math.isinf(s.delta) for s in sl.values()):
                continue
            for q in sts:                      # moments of a sway frame at each station
                more = {a: (s.delta_s - 1.0) * (q.gross[k] if q.gross is not None else 0.0) for (a, s), k in zip(sl.items(), ("M3", "M2"))}
                if any(more.values()):
                    rows.append(((-q["P"], abs(q["M2"]) + more["2"], abs(q["M3"]) + more["3"]), dict(st=q, where="second order", sl=sl)))
            st = max(sts, key=lambda q: -q["P"])
            for worst in ("3", "2"):           # the least moment about each axis separately, 6.6.4.5.4
                f = {a: s.Mc if a == worst else s.delta * s.M2 for a, s in sl.items()}
                rows.append(((Pu, f["2"], f["3"]), dict(st=st, where="second order", sl=sl)))
        out += limits.values()
        out += self._interaction()
        out.append(self._steel_area())
        out += self._shear()
        t = _torsion(self.code, self.md, self.g)
        return out + ([] if t is None else [t])

    def _limits(self, axis: str, s: Slenderness, Pu: float, combo: str) -> Optional[CheckResult]:
        """The column fails or cannot be checked before its strength is compared with the magnified moments (None: neither)."""
        name = f"second order M{axis}"
        if s.delta_s is None:
            return CheckResult.not_supported(name, f"{STD} 6.2.5.1, 6.6.4.6", f"k lu / r = {s.slenderness:.1f} is above 22 and the column is not marked as "
                                             "braced: the moment magnifier of the storey delta_s is needed (Frame Design Data)", combination=combo)
        if s.neglected:
            return None
        values = {"k lu / r": s.slenderness, "limit of k lu / r": s.limit, "Pc": s.Pc, "Cm": s.Cm, "delta_s": s.delta_s}
        if math.isinf(s.delta):
            R = K_STIFF * s.Pc
            return CheckResult(name, f"{STD} 6.6.4.5.2", Pu / R, Pu, R, values, combo, quantity="force", member_check=True)
        total = s.delta * s.delta_s
        if total <= SECOND_ORDER_MAX:
            return None
        return CheckResult(name, f"{STD} 6.2.5.3", total / SECOND_ORDER_MAX, total, SECOND_ORDER_MAX, {**values, "delta": s.delta}, combo, member_check=True)

    def _sway_note(self) -> str:
        """Reminder for a column that is not marked as braced and still has the effective length factor 1."""
        dd = self.md.design
        axes = [a for a, braced, k in (("3", dd.braced_major, dd.k_major), ("2", dd.braced_minor, dd.k_minor)) if not braced and k == 1.0]
        return f"; not braced about {'axes' if len(axes) > 1 else 'axis'} {' and '.join(axes)} with k = 1: in a sway frame k is above 1, 6.6.4.4.3" if axes else ""

    def _interaction(self) -> List[CheckResult]:
        out = []
        for where, name in (("section", "axial + bending"), ("second order", "axial + bending, second order")):
            part = [r for r in self.rows if r[1]["where"] == where]
            if not part:
                continue
            r, p, forces, info = governing_row(self.strength, part)
            if self.governing is None or r > self.governing[0]:
                self.governing = (r, forces)
            N, M2, M3 = forces
            st = info["st"]
            values = {"Pu": N, "Mu2": M2, "Mu3": M3, "phi Pn": p.N, "phi Mn2": p.M2, "phi Mn3": p.M3, "phi": self.g.phi(p.eps_t),
                      "phi Pn,max": self.strength.N_max, "As": self.As, "fc'": self.g.fc, "fy": self.g.fy}
            for axis, s in info.get("sl", {}).items():
                values.update({f"k lu / r {axis}": s.slenderness, f"limit {axis}": s.limit, f"delta {axis}": s.delta, f"delta_s {axis}": s.delta_s})
                if not s.neglected:
                    values.update({f"Pc {axis}": s.Pc, f"Cm {axis}": s.Cm, f"M2,min {axis}": s.M2min, f"Mc {axis}": s.Mc})
            clause = (f"{STD} 22.4, Table 21.2.2" if where == "section" else f"{STD} 6.6.4.5, 6.6.4.6, 22.4") + self._sway_note()
            out.append(CheckResult(name, clause, r, values=values, combination=st.combination, station=st.x, member_check=where == "second order"))
        return out

    def _steel_area(self) -> CheckResult:
        low, high = 0.01 * self.g.Ag, 0.08 * self.g.Ag                                   # 10.6.1.1
        r, demand, capacity = max((low / self.As, low, self.As), (self.As / high, self.As, high))
        return CheckResult("longitudinal steel", f"{STD} 10.6.1.1", r, demand, capacity,
                           {"As": self.As, "As,min": low, "As,max": high, "bar diameter": self.rebar["bar_diameter"]}, quantity="area")

    # --- shear
    def _direction(self, k: str) -> Tuple[float, float, float, Optional[float]]:
        """(d, bw, steel of the tension face, area of the legs per mm) for V2 or V3."""
        g, r = self.g, self.rebar
        h, bw, n, legs = (g.h, g.b, r["n_bars_3"], "tie_legs_2") if k == "V2" else (g.b, g.h, r["n_bars_2"], "tie_legs_3")
        return h - r["cover"], bw, n * math.pi * r["bar_diameter"] ** 2 / 4.0, tie_area(r, legs)[0]

    @staticmethod
    def _together(a: float, b: float) -> float:
        """Shear along both axes: each ratio at most 1, and their sum at most 1.5 when both are above 0.5, 22.5.1.10, 22.5.1.11."""
        return max(a, b, (a + b) / 1.5 if min(a, b) > 0.5 else 0.0)

    def _ratios(self, st: StationForces, ties: bool) -> Tuple[Tuple[float, float], Dict[str, float]]:
        out, values = [], {}
        for k in ("V2", "V3"):
            d, bw, As, av = self._direction(k)
            s = self.code.shear(self.g, d, bw, As, -st["P"], (av or 0.0) if ties else 0.0)
            V = abs(st[k])
            out.append(0.0 if V <= self.noise_V else V / s.design if s.design > 0.0 else 1e9)
            values.update({f"{k}u": V, f"Vc {k}": s.Vc, f"Vs {k}": s.Vs, f"Vs,max {k}": s.limit})
        return (out[0], out[1]), values

    def _needs(self, st: StationForces) -> Tuple[Dict[str, float], float]:
        """Needed area of the legs along V2 and V3 per mm and their greatest distance along the member at a station."""
        g, code = self.g, self.code
        plain, _ = self._ratios(st, False)
        need, s_max = {"V2": 0.0, "V3": 0.0}, math.inf
        used = {}
        for share in (1.0, 0.75):              # 0.75 + 0.75 = 1.5
            for k, r in zip(("V2", "V3"), plain):
                d, bw, As, _ = self._direction(k)
                V, N = abs(st[k]), -st["P"]
                used[k] = r
                if r > 0.5:                                                              # 10.6.2.1
                    need[k] = max(code.least_ties(g, bw), code.needed_ties(g, V, d, bw, As, N, share))
                    s = code.shear(g, d, bw, As, N, need[k])
                    used[k] = V / s.design
                    s_max = min(s_max, code.spacing(g, V / (PHI_V * share) - s.Vc, d, bw)[0])       # 10.7.6.5.2
            if self._together(used["V2"], used["V3"]) <= 1.0 + 1e-9:
                break
        return need, s_max

    def _shear(self) -> List[CheckResult]:
        """Shear along both axes and the ties, 10.5.3, 10.6.2, 25.7.2."""
        g, r = self.g, self.rebar
        # No. 10 (9.5 mm) for bars up to No. 32 (32.3 mm), No. 13 (12.7 mm) above, 25.7.2.2
        dia_min = 9.5 if r["bar_diameter"] <= 32.3 else 12.7
        given = None not in (r["tie_diameter"], r["tie_spacing"], r["tie_legs_2"], r["tie_legs_3"])
        s_max = min(16.0 * r["bar_diameter"], 48.0 * (r["tie_diameter"] or dia_min), g.h, g.b)       # 25.7.2.1
        need = {"V2": 0.0, "V3": 0.0}
        crushing = None
        for st in self.md.stations:
            a, s = self._needs(st)
            s_max = min(s_max, s)
            need = {k: max(need[k], a[k]) for k in need}
            q = []
            for k in ("V2", "V3"):
                d, bw, As, _ = self._direction(k)
                c = self.code.shear(g, d, bw, As, -st["P"], enough=True)
                q.append(abs(st[k]) / (PHI_V * (c.Vc + c.limit)))
            t = self._together(*q)
            if crushing is None or t > crushing[0]:
                crushing = (t, st)
        limits = {"s,max": s_max, "tie diameter,min": dia_min}
        areas = {f"asw,req {k[1]}": v for k, v in need.items() if v > 0.0}
        clause = f"{STD} 22.5, 22.5.1.10, 22.5.1.11"
        if not given:
            t, st = crushing
            if t > 1.0:
                return [CheckResult("shear", f"{STD} 22.5.1.2, 22.5.1.11", t, values=self._ratios(st, False)[1], combination=st.combination, station=st.x)]
            text = "".join(f", {v * 1000.0:.0f} mm²/m of legs parallel to axis {k[-1]}" for k, v in areas.items())
            st = max(self.md.stations, key=lambda q: self._together(*self._ratios(q, False)[0]))
            return [CheckResult("ties", f"{STD} 25.7.2, 10.6.2, 10.7.6.5", None, values={**limits, **areas}, to_reinforce=True,
                                reason=f"ties of at least {dia_min:.1f} mm at most every {s_max:.0f} mm" + text, combination=st.combination, station=st.x)]
        best = max(self.md.stations, key=lambda q: self._together(*self._ratios(q, True)[0]))
        ratios, values = self._ratios(best, True)
        out = [CheckResult("shear", clause, self._together(*ratios), values={**values, "phi": PHI_V}, combination=best.combination, station=best.x)]
        rows = [(r["tie_spacing"] / s_max, "25.7.2.1, 10.7.6.5.2", r["tie_spacing"], s_max),
                (dia_min / r["tie_diameter"], "25.7.2.2", dia_min, r["tie_diameter"])]
        for k in ("V2", "V3"):
            if need[k] > 0.0:                                                            # 10.6.2.2
                _, bw, _, av = self._direction(k)
                least = self.code.least_ties(g, bw)
                rows.append((least / av, "10.6.2.2", least, av))
        x, c, demand, capacity = max(rows, key=lambda q: q[0])
        return out + [CheckResult("tie limits", f"{STD} {c}", x, demand, capacity, {**limits, **areas})]
