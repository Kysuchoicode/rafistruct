"""Reinforced concrete member checks to EN 1992-1-1:2004+A1:2014 (roadmap steps 3.5 beams, 3.6 columns).

Scope: rectangular sections of normal weight concrete up to C50/60 with a reinforcement layout
(``RebarLayout``); ribbed bars with fyk = 400 to 600 MPa (3.2.2(3)). Not checked at all, and stated in the
guide: cracking, deflection, anchorage and laps, the least steel at supports of 9.2.1.2(1) and 9.2.1.4, cover, fire, seismic detailing, torsion design, punching.

Beams (3.5):
- bending about axis 3, with the axial force: rectangular stress block 3.1.7(3), equilibrium 6.1. The
  moment includes the tension that the inclined struts add, 9.2.1.3(2) and 6.2.2(5): |M| + |V2| a_l, not above
  the largest moment of the same sign along the member. The area that is needed on each face, with
  compression steel when x/d is above the limit of 5.5(4) for no redistribution; minimum and maximum areas
  9.2.1.1. Areas that are given in the layout are checked against the moment resistance;
- shear V2: without calculated stirrups 6.2.2(1), with vertical stirrups 6.2.3(3) and the strut angle
  that gives the greatest resistance within 6.2.3(2); minimum ratio and spacing 9.2.2(5), (6), (8).

Columns (3.6):
- axial force with bending about both axes: strain compatibility 6.1 with the parabola-rectangle diagram
  3.1.7(1), minimum eccentricity 6.1(4). The ratio is demand / resistance along the ray from the origin
  through (N, M2, M3);
- imperfections as an eccentricity 5.2(7)a, in the one direction where they are worst, 5.8.9(2);
- slenderness limit 5.8.3.1; second order moments with the nominal curvature 5.8.8, both axes, 5.8.9(4);
- limits of the longitudinal steel and the ties 9.5.2, 9.5.3; shear along both axes as for beams.

Effective lengths l0 = k l L come from the frame design data (k_major, l_major for bending about axis 3,
k_minor, l_minor about axis 2). A column that is not marked as braced (braced_major, braced_minor) is taken as
unbraced: C = 0.7 in 5.8.3.1 and the whole second order moment is added to the larger end moment.

Choices of RafiStruct where the code gives no rule, all on the safe side, are marked "RafiStruct:" below.

Nationally determined parameters are arguments of ``EC2``; the defaults are the recommended values.
Units N, mm, MPa. Axis 3 is the major axis of the model; P > 0 is tension.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from .framework import MemberData, StationForces
from .rc_member import RCBeam, Steel, Unsupported, ZERO, column_interaction, end_moments, governing_row, required_steel, tie_area
from .rc_section import Interaction, RCSection, StressBlock, Strength, column_bars
from .results import CheckResult

STD = "EN 1992-1-1"
ES = 200000.0            # 3.2.7(4)
FCK_MAX = 50.0           # scope: above it lambda, eta, the strains and the exponent of 3.1.7 change
FYK_RANGE = (400.0, 600.0)   # 3.2.2(3)
EPS_CU = 0.0035          # Table 3.1, eps_cu2 = eps_cu3 up to C50/60
EPS_C2 = 0.0020          # Table 3.1, up to C50/60
LAMBDA, ETA = 0.8, 1.0   # (3.19), (3.21)
BEAM_AXIAL = 0.1         # RafiStruct: a member with NEd above 0.1 Ac fcd is not designed as a beam
BIAXIAL = 0.2            # (5.38b): the smaller relative eccentricity may be neglected up to this ratio


def fctm(fck: float) -> float:
    """Table 3.1: fctm = 0.30 fck^(2/3) up to C50/60."""
    return 0.30 * fck ** (2.0 / 3.0)


@dataclass(frozen=True)
class RCData:
    """Rectangle with its materials, mm and MPa. b is parallel to axis 3, h to axis 2."""

    h: float
    b: float
    fck: float
    fcd: float
    fctd: float
    fyk: float
    fyd: float
    fywk: float
    fywd: float

    @property
    def Ac(self) -> float:
        return self.h * self.b


@dataclass(frozen=True)
class Shear:
    """Shear resistance of one direction, 6.2."""

    VRdc: float
    VRds: float           # 0 without stirrups
    VRdmax: float         # at cot_theta
    cot_theta: float

    @property
    def VRd(self) -> float:
        return max(self.VRdc, min(self.VRds, self.VRdmax))


class EC2:
    """EN 1992-1-1:2004+A1:2014 checks of rectangular beams and columns.

    Nationally determined parameters (defaults: the recommended values):
    gamma_c, gamma_s: partial factors, 2.4.2.4(1) Table 2.1N (1.5, 1.15); alpha_cc: 3.1.6(1) (1.0);
    alpha_ct: 3.1.6(2) (1.0); C_Rdc: factor of 6.2.2(1), None = 0.18 / gamma_c; k1_shear: 6.2.2(1) (0.15);
    v_min: factor of (6.3N) (0.035); nu: factor of (6.6N) (0.6), used for nu_1 too, 6.2.3(3) NOTE 1;
    cot_theta_max: 6.2.3(2) (2.5); k1_red, k2_red: 5.5(4) (0.44, 1.25);
    theta_0: 5.2(5) (1/200); lambda_lim: factor of (5.13N) (20); c_curvature: 5.8.8.2(4) (10).
    """

    name = "EN 1992-1-1:2004+A1:2014"
    basis = "EN1990"
    needs_beyond = True      # moments of the next frames of a divided beam
    PARAMETERS = ("gamma_c", "gamma_s", "alpha_cc", "alpha_ct", "C_Rdc", "k1_shear", "v_min", "nu", "cot_theta_max",
                  "k1_red", "k2_red", "theta_0", "lambda_lim", "c_curvature")

    def __init__(self, gamma_c: float = 1.5, gamma_s: float = 1.15, alpha_cc: float = 1.0, alpha_ct: float = 1.0,
                 C_Rdc: Optional[float] = None, k1_shear: float = 0.15, v_min: float = 0.035, nu: float = 0.6,
                 cot_theta_max: float = 2.5, k1_red: float = 0.44, k2_red: float = 1.25, theta_0: float = 1.0 / 200.0,
                 lambda_lim: float = 20.0, c_curvature: float = 10.0):
        given = dict(gamma_c=gamma_c, gamma_s=gamma_s, alpha_cc=alpha_cc, alpha_ct=alpha_ct, k1_shear=k1_shear,
                     v_min=v_min, nu=nu, cot_theta_max=cot_theta_max, k1_red=k1_red, k2_red=k2_red, theta_0=theta_0,
                     lambda_lim=lambda_lim, c_curvature=c_curvature)
        for k, v in given.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not (math.isfinite(v) and v > 0.0):
                raise ValueError(f"{self.name}: {k} must be a number > 0, got {v!r}")
        if C_Rdc is not None and not (isinstance(C_Rdc, (int, float)) and math.isfinite(C_Rdc) and C_Rdc > 0.0):
            raise ValueError(f"{self.name}: C_Rdc must be a number > 0 or None, got {C_Rdc!r}")
        if cot_theta_max < 1.0:
            raise ValueError(f"{self.name}: cot_theta_max must be at least 1, got {cot_theta_max}")
        if k1_red >= 1.0:
            raise ValueError(f"{self.name}: k1_red must be below 1, got {k1_red}")
        if not 8.0 <= c_curvature <= 10.0:
            raise ValueError(f"{self.name}: c_curvature must be between 8 and 10, 5.8.8.2(4), got {c_curvature}")
        for k, v in given.items():
            setattr(self, k, float(v))
        self.C_Rdc = 0.18 / self.gamma_c if C_Rdc is None else float(C_Rdc)

    def parameters(self) -> Dict[str, float]:
        return {k: getattr(self, k) for k in self.PARAMETERS}

    # ------------------------------------------------------------------ input
    def data(self, h: float, b: float, fck: float, fyk: float, fywk: Optional[float] = None) -> RCData:
        fywk = fyk if fywk is None else fywk
        return RCData(h, b, fck,
                      self.alpha_cc * fck / self.gamma_c,                    # (3.15)
                      self.alpha_ct * 0.7 * fctm(fck) / self.gamma_c,        # (3.16), fctk,0.05 of Table 3.1
                      fyk, fyk / self.gamma_s, fywk, fywk / self.gamma_s)

    def _inputs(self, md: MemberData) -> Tuple[Optional[RCData], str, str]:
        """Section data, the kind of member and the reason why it is not supported."""
        s, m = md.section, md.material
        if s["shape"] != "rectangle" or not s["dims"]:
            return None, "", f"only rectangular concrete sections are supported (section '{s['name']}')"
        if m["fc"] is None:
            return None, "", f"material '{m['name']}' has no concrete strength fc (fck)"
        if s["rebar"] is None:
            return None, "", f"section '{s['name']}' has no reinforcement layout"
        if m["fyr"] is None:
            return None, "", f"material '{m['name']}' has no yield strength of the reinforcement fyr (fyk)"
        if md.section_only:
            return None, "", "the section varies along the member, which is not supported for concrete"
        kind = s["rebar"]["kind"]
        if md.design.member_type not in (None, kind):
            return None, "", (f"the design data say '{md.design.member_type}', but the reinforcement layout of section "
                              f"'{s['name']}' is for a {kind}")
        if m["fc"] > FCK_MAX * (1.0 + 1e-9):
            return None, "", f"fck = {m['fc']:.4g} MPa is above C50/60"
        for k, t in (("fyr", "fyk"), ("fyw", "fywk")):
            if not FYK_RANGE[0] * (1.0 - 1e-6) <= m[k] <= FYK_RANGE[1] * (1.0 + 1e-6):
                return None, "", f"{t} = {m[k]:.4g} MPa is outside 400 to 600 MPa, 3.2.2(3)"
        return self.data(s["dims"]["depth"], s["dims"]["width"], m["fc"], m["fyr"], m["fyw"]), kind, ""

    # ------------------------------------------------------------------ shear, 6.2
    def shear(self, g: RCData, V: float, d: float, bw: float, z: float, Asl: float, N: float = 0.0,
              asw: float = 0.0) -> Shear:
        """Resistance to the shear V of a section bw x d. Asl: tension steel that is anchored beyond the section;
        N: compression positive; asw: area of the legs per mm."""
        sc = N / g.Ac
        k = min(1.0 + math.sqrt(200.0 / d), 2.0)
        rho = min(Asl / (bw * d), 0.02)
        s1 = self.k1_shear * min(sc, 0.2 * g.fcd)
        v = max(self.C_Rdc * k * (100.0 * rho * g.fck) ** (1.0 / 3.0),                 # (6.2.a)
                self.v_min * k ** 1.5 * math.sqrt(g.fck)) + s1                          # (6.2.b), (6.3N)
        VRdc = max(v, 0.0) * bw * d
        crush = self._strut(g, sc) * bw * z
        if asw > 0.0:
            # VRd,s grows with cot theta and VRd,max falls: the best angle is where they meet
            q = crush / (asw * z * g.fywd) - 1.0
            cot = min(max(math.sqrt(q) if q > 0.0 else 1.0, 1.0), self.cot_theta_max)
        else:                                      # the flattest strut that still carries V
            q = crush / V if V > 0.0 else math.inf          # V (cot + 1 / cot) = crush
            cot = 1.0 if q <= 2.0 else min((q + math.sqrt(q * q - 4.0)) / 2.0, self.cot_theta_max)
        return Shear(VRdc, asw * z * g.fywd * cot, crush / (cot + 1.0 / cot), cot)      # (6.8), (6.9)

    def _strut(self, g: RCData, sc: float) -> float:
        """alpha_cw nu_1 fcd of (6.9). RafiStruct: tension does not reduce alpha_cw in the code; with net tension
        alpha_cw = 1 as for members that are not prestressed."""
        nu = self.nu * (1.0 - g.fck / 250.0)                                            # (6.6N)
        r = sc / g.fcd
        if r <= 0.0:
            a = 1.0
        elif r <= 0.25:
            a = 1.0 + r                                                                 # (6.11.aN)
        elif r <= 0.5:
            a = 1.25                                                                    # (6.11.bN)
        else:
            a = max(2.5 * (1.0 - r), 0.0)                                               # (6.11.cN)
        return a * nu * g.fcd

    def rho_w_min(self, g: RCData) -> float:
        return 0.08 * math.sqrt(g.fck) / g.fywk                                         # (9.5N)

    def torsion_cracking(self, g: RCData, a: float) -> float:
        """TRd,c with the shear stress fctd, (6.26). a: distance from the edge to the centre of the longitudinal bars."""
        u = 2.0 * (g.h + g.b)
        t = max(g.Ac / u, 2.0 * a)                                                      # 6.3.2(1)
        if t >= min(g.h, g.b):
            return 0.0
        return 2.0 * (g.h - t) * (g.b - t) * t * g.fctd

    # ------------------------------------------------------------------ member
    def check_member(self, md: MemberData) -> List[CheckResult]:
        g, kind, reason = self._inputs(md)
        if g is None:
            return [CheckResult.not_supported("section", STD, reason)]
        try:
            member = _Beam(self, md, g) if kind == "beam" else _Column(self, md, g)
            out = member.run()
        except Unsupported as exc:
            return [CheckResult.not_supported(exc.name, exc.clause, str(exc))]
        if member.torsion_left_out:
            for r in out:
                r.clause += "; torsion left out as compatibility torsion, 6.3.1(2)"
        return out


    def interaction(self, md: MemberData) -> Interaction:
        """Curves of the interaction diagram of a column with its design forces (ValueError when there is none)."""
        return column_interaction(self, md, _Column)


class _Common:
    def __init__(self, code: EC2, md: MemberData, g: RCData):
        self.code, self.md, self.g = code, md, g
        self.rebar = md.section["rebar"]
        self.torsion_left_out = False
        self.noise_T = ZERO * g.Ac * min(g.h, g.b) * g.fctd
        self.noise_M = ZERO * g.Ac * max(g.h, g.b) * g.fcd
        self.noise_V = ZERO * g.Ac * g.fcd

    def _torsion(self, a: float, VRdc: Callable[[StationForces], float]) -> Optional[CheckResult]:
        """(6.31): only minimum reinforcement is needed when T and V are small."""
        worst = None
        TRdc = self.code.torsion_cracking(self.g, a)
        for st in self.md.stations:
            T = abs(st["T"])
            if T <= self.noise_T:
                continue
            if self.md.design.compatibility_torsion:
                self.torsion_left_out = True
                return None
            r = (T / TRdc if TRdc > 0.0 else math.inf) + VRdc(st)
            if worst is None or r > worst[0]:
                worst = (r, st)
        if worst is None:
            return None
        r, st = worst
        kw = dict(combination=st.combination, station=st.x)
        if r > 1.0:
            return CheckResult.not_supported("torsion", f"{STD} 6.3.2(5) (6.31)", f"TEd / TRd,c + VEd / VRd,c = {r:.3g} > 1: the "
                                             "member needs a design for torsion, which is not supported (torsion that comes only "
                                             "from compatibility, 6.3.1(2), can be marked in the design data)", **kw)
        return CheckResult("torsion", f"{STD} 6.3.2(5) (6.31)", r, abs(st["T"]), TRdc, quantity="moment", values={"TRd,c": TRdc}, **kw)


# ---------------------------------------------------------------------------------------- beams (3.5)
class _Beam(_Common, RCBeam):
    BENDING = f"{STD} 6.1, 3.1.7(3); moment shifted by a_l, 9.2.1.3(2)"
    AREA, AREA_MIN, AREA_MAX = f"{STD} 6.1, 9.2.1.1", f"{STD} 9.2.1.1 (As,min)", f"{STD} 9.2.1.1(3)"

    def __init__(self, code: EC2, md: MemberData, g: RCData):
        _Common.__init__(self, code, md, g)
        RCBeam.__init__(self, md, g.h, g.b, StressBlock(ETA * g.fcd, LAMBDA, EPS_CU, g.fyd, ES), as_max=0.04 * g.Ac)   # 9.2.1.1(3)
        self.xi_lim = min((1.0 - code.k1_red) / code.k2_red, 1.0)      # (5.10a) with delta = 1

    def least(self, d: float, needed: float, N: float = 0.0) -> float:
        return max(0.26 * fctm(self.g.fck) / self.g.fyk, 0.0013) * self.g.b * d          # (9.1N)

    def steel(self, M: float, N: float, d: float, d2: float) -> Steel:
        return required_steel(M, N, self.h, self.b, d, d2, self.block, self.xi_lim)      # 3.1.7(3), 6.1

    def strengths(self) -> Dict[str, float]:
        return {"fcd": self.g.fcd, "fyd": self.g.fyd}

    def torsion(self) -> Optional[CheckResult]:
        return self._torsion(max(self.rebar["cover_top"], self.rebar["cover_bottom"]), self._shear_part)

    def scope(self) -> List[CheckResult]:
        out, g = [], self.g
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            st = min(sts, key=lambda q: q["P"])
            if -st["P"] > BEAM_AXIAL * g.Ac * g.fcd:
                out.append(CheckResult.not_supported("axial force", f"{STD} 5.8", f"NEd = {-st['P'] / 1000.0:.4g} kN is above 0.1 Ac fcd: "
                                                     "the member must be designed as a column", combination=combo, station=st.x))
            m2, m3 = max(abs(q["M2"]) for q in sts), max(abs(q["M3"]) for q in sts)
            if m2 > self.noise_M and m2 / g.b > BIAXIAL * m3 / g.h:
                st = max(sts, key=lambda q: abs(q["M2"]))
                out.append(CheckResult.not_supported("bending M2", f"{STD} 5.8.9(3) (5.38b)", "the bending about axis 2 is too large to be "
                                                     "neglected (M2 / b > 0.2 M3 / h) and is not supported for beams",
                                                     combination=combo, station=st.x))
            st = max(sts, key=lambda q: abs(q["V3"]))
            V3 = abs(st["V3"])
            if V3 > self.noise_V:
                d = g.b - self.rebar["cover_bottom"]
                R = self.code.shear(g, V3, d, g.h, 0.9 * d, 0.0, -st["P"]).VRdc if d > 0.0 else 0.0
                if V3 > R:
                    out.append(CheckResult.not_supported("shear V3", f"{STD} 6.2.2(1)", "the shear along axis 3 is above VRd,c and its "
                                                         "stirrups are not supported for beams", combination=combo, station=st.x))
        return list({r.name: r for r in reversed(out)}.values())

    def shear(self, st: StationForces, V: float, N: float, d: float, Asl: float) -> Tuple[Shear, float, CheckResult, float]:
        g, code = self.g, self.code
        z = 0.9 * d                                                                      # 6.2.3(1)
        s = code.shear(g, V, d, g.b, z, Asl, N, self.asw or 0.0)
        plain = s if self.asw is None else code.shear(g, V, d, g.b, z, Asl, N)
        need = code.rho_w_min(g) * g.b                                                   # 9.2.2(5)
        if V > plain.VRdc:
            need = max(need, V / (z * g.fywd * plain.cot_theta))                         # (6.8)
        values = {"d": d, "z": z, "rho_l": min(Asl / (g.b * d), 0.02), "VRd,c": s.VRdc, "VRd,max": s.VRdmax,
                  "cot theta": s.cot_theta, "NEd": N}
        if self.asw is not None:
            values.update({"asw": self.asw, "VRd,s": s.VRds})
        r = V / s.VRd if s.VRd > 0.0 else 0.0
        check = CheckResult("shear V2", f"{STD} 6.2.3(3) (6.8), (6.9)" if s.VRd > s.VRdc else f"{STD} 6.2.2(1)", r, V, s.VRd, values,
                            st.combination, st.x, quantity="force")
        shift = z * s.cot_theta / 2.0 if V > s.VRdc else d                               # 9.2.1.3(2) (9.2); 6.2.2(5)
        return s, need, check, shift

    def stirrups(self, need, best) -> List[CheckResult]:
        g, d = self.g, min(self.d.values())
        s_max = 0.75 * d                                                                 # (9.6N)
        _, asw, check, _ = need
        kw = dict(combination=check.combination, station=check.station)
        if self.asw is None:
            worst = self._crushing()
            if worst is not None and worst.ratio > 1.0:
                return [worst]
            values = {**check.values, "asw,req": asw, "asw,min": self.code.rho_w_min(g) * g.b, "s,max": s_max}
            return [CheckResult("stirrups", f"{STD} 6.2.3(3), 9.2.2", None, values=values, to_reinforce=True,
                                reason=f"stirrups {asw * 1000.0:.0f} mm²/m, spacing at most {s_max:.0f} mm", **kw)]
        limits = _tie_limits(self.code, g.b, d, self.asw, self.s, self.rebar["tie_legs_2"],
                             min(self.rebar["cover_top"], self.rebar["cover_bottom"]), self.code.rho_w_min(g))
        limits.values["asw,req"] = asw
        return [best, limits]

    def _crushing(self) -> Optional[CheckResult]:
        """Largest VEd / VRd,max with the steepest strut that is needed (cot theta = 1 is the limit)."""
        worst = None
        for st in self.md.stations:
            V, N, face = abs(st["V2"]), -st["P"], "bottom" if st["M3"] >= 0.0 else "top"
            d = self.d[face]
            s = self.code.shear(self.g, V, d, self.g.b, 0.9 * d, 0.0, N)
            if V > s.VRdc and (worst is None or V / s.VRdmax > worst.ratio):
                worst = CheckResult("shear V2", f"{STD} 6.2.3(3) (6.9)", V / s.VRdmax, V, s.VRdmax, {"cot theta": s.cot_theta, "d": d},
                                    st.combination, st.x, quantity="force")
        return worst

    def _shear_part(self, st: StationForces) -> float:
        face = "bottom" if st["M3"] >= 0.0 else "top"
        d = self.d[face]
        V = abs(st["V2"])
        R = self.code.shear(self.g, V, d, self.g.b, 0.9 * d, self.given(face, st) or 0.0, -st["P"]).VRdc
        return V / R if R > 0.0 else math.inf


def _tie_limits(code: EC2, bw: float, d: float, asw: float, s: float, legs: int, cover: float, rho_min: float) -> CheckResult:
    """Minimum ratio, spacing along the member and between the legs, 9.2.2(5), (6), (8)."""
    across = (bw - 2.0 * cover) / (legs - 1)
    rows = [(rho_min * bw / asw, "(9.5N)", rho_min * bw, asw), (s / (0.75 * d), "(9.6N)", s, 0.75 * d),
            (across / min(0.75 * d, 600.0), "(9.8N)", across, min(0.75 * d, 600.0))]
    r, eq, demand, capacity = max(rows, key=lambda q: q[0])
    return CheckResult("stirrup limits", f"{STD} 9.2.2 {eq}", max(r, 0.0), demand, capacity,
                       {"asw": asw, "asw,min": rho_min * bw, "s": s, "s,max": 0.75 * d, "distance of legs": across})


# ---------------------------------------------------------------------------------------- columns (3.6)
@dataclass(frozen=True)
class Slenderness:
    """Second order effects about one axis for one combination, 5.8.3 and 5.8.8."""

    l0: float
    lam: float
    lam_lim: float
    ei: float               # imperfection, 5.2(7)
    e2: Optional[float]     # deflection (0 when the effects may be neglected; None: phi_ef is needed)
    K_r: float
    K_phi: float
    M02: float              # larger end moment with the imperfection
    M0e: float              # (5.32) with the imperfection


class _Column(_Common):
    def __init__(self, code: EC2, md: MemberData, g: RCData):
        super().__init__(code, md, g)
        r = self.rebar
        if max(g.h, g.b) > 4.0 * min(g.h, g.b) * (1.0 + 1e-9):
            raise Unsupported("section", f"{STD} 9.5.1(1)", "the larger dimension is more than 4 times the smaller one: this is a wall")
        try:
            self.bars = tuple(column_bars(g.h, g.b, r["cover"], r["n_bars_2"], r["n_bars_3"], r["bar_diameter"]))
        except ValueError as exc:
            raise Unsupported("section", STD, str(exc)) from None
        self.section = RCSection(g.h, g.b, self.bars, StressBlock(g.fcd, 1.0, EPS_CU, g.fyd, ES, eps_c=EPS_C2, parabola=EPS_C2))
        self.strength = Strength(self.section)
        self.As = self.section.As
        self.rows: List[Tuple[Tuple[float, float, float], dict]] = []          # design forces (N, M2, M3) and what they are
        self.governing: Optional[Tuple[float, Tuple[float, float, float]]] = None

    def slenderness(self, axis: str, N: float, M01: float, M02: float, transverse: bool) -> Slenderness:
        """axis "3" or "2"; N > 0 compression; M02 >= |M01| end moments of the analysis, M01 with its sign relative
        to M02; transverse: the moment is not linear along the member."""
        g, dd, code = self.g, self.md.design, self.code
        major = axis == "3"
        h = g.h if major else g.b
        l0 = self.md.length * (dd.k_major * dd.l_major if major else dd.k_minor * dd.l_minor)
        braced = dd.braced_major if major else dd.braced_minor
        i = h / math.sqrt(12.0)
        lam = l0 / i                                                                     # (5.14)
        length = self.md.length * (dd.l_major if major else dd.l_minor)
        ah = min(max(2.0 / math.sqrt(length / 1000.0), 2.0 / 3.0), 1.0)                  # 5.2(5), l in m
        ei = code.theta_0 * ah * l0 / 2.0                                                # (5.1), (5.2), m = 1
        w = self.As * g.fyd / (g.Ac * g.fcd)
        n = N / (g.Ac * g.fcd)
        A = 0.7 if dd.phi_ef is None else 1.0 / (1.0 + 0.2 * dd.phi_ef)
        B = math.sqrt(1.0 + 2.0 * w)
        m02, m01 = M02 + N * ei, M01 + N * ei
        if braced and not transverse and M02 > N * ei:
            C = 1.7 - m01 / m02
        else:                                                                            # 5.8.3.1(1), rm = 1.0
            C = 0.7
        lim = code.lambda_lim * A * B * C / math.sqrt(n)                                 # (5.13N)
        m0e = m02 if transverse or not braced else max(0.6 * m02 + 0.4 * m01, 0.4 * m02)  # (5.32)
        if lam <= lim:
            return Slenderness(l0, lam, lim, ei, 0.0, 0.0, 0.0, m02, m0e)
        is2 = sum(b.area * (b.y2 if major else b.y3) ** 2 for b in self.bars) / self.As
        d = h / 2.0 + math.sqrt(is2)                                                     # (5.35)
        K_r = min(max((1.0 + w - n) / (1.0 + w - 0.4), 0.0), 1.0)                        # (5.36)
        if dd.phi_ef is None:
            return Slenderness(l0, lam, lim, ei, None, K_r, 0.0, m02, m0e)
        K_phi = max(1.0 + (0.35 + g.fck / 200.0 - lam / 150.0) * dd.phi_ef, 1.0)         # (5.37)
        r = K_r * K_phi * g.fyd / ES / (0.45 * d)                                        # (5.34)
        return Slenderness(l0, lam, lim, ei, r * l0 ** 2 / code.c_curvature, K_r, K_phi, m02, m0e)   # (5.33)

    def run(self) -> List[CheckResult]:
        g = self.g
        out: List[CheckResult] = []
        rows: List[Tuple[Tuple[float, float, float], dict]] = []        # (N, M2, M3) and what it is
        slender: Dict[str, CheckResult] = {}
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            Nmax = max(-q["P"] for q in sts)
            sl: Dict[str, Slenderness] = {}
            if Nmax > self.noise_V:
                for axis, k in (("3", "M3"), ("2", "M2")):
                    s = self.slenderness(axis, Nmax, *end_moments(sts, k, self.noise_M))
                    if s.e2 is None:
                        slender[axis] = CheckResult.not_supported(
                            f"second order M{axis}", f"{STD} 5.8.4", f"lambda = {s.lam:.1f} is above lambda_lim = {s.lam_lim:.1f}: the effective "
                            "creep ratio phi_ef is needed (Frame Design Data)", combination=combo)
                    sl[axis] = s
            e0 = {"3": max(g.h / 30.0, 20.0), "2": max(g.b / 30.0, 20.0)}                # 6.1(4)
            for st in sts:
                N, m = -st["P"], {"3": abs(st["M3"]), "2": abs(st["M2"])}
                for worst in ("3", "2"):
                    if N <= self.noise_V:
                        rows.append(((N, m["2"], m["3"]), dict(st=st, where="section")))
                        break
                    other = "2" if worst == "3" else "3"
                    ei = sl[worst].ei if sl else 0.0
                    f = {worst: max(m[worst] + N * ei, N * e0[worst]), other: m[other]}
                    rows.append(((N, f["2"], f["3"]), dict(st=st, where="section", imperfection=worst)))
            if any(s.e2 for s in sl.values()):
                for worst in ("3", "2"):
                    f = {}
                    for axis, s in sl.items():
                        off = 0.0 if axis == worst else Nmax * s.ei
                        first = s.M0e - off
                        f[axis] = first + Nmax * (s.e2 or 0.0)                           # (5.31)
                        if axis == worst:
                            f[axis] = max(f[axis], Nmax * e0[axis])
                    st = max(sts, key=lambda q: -q["P"])
                    rows.append(((Nmax, f["2"], f["3"]), dict(st=st, where="second order", imperfection=worst, sl=sl)))
        self.rows = rows
        out += slender.values()
        out += self._interaction(rows)
        out.append(self._steel_area())
        out += self._shear()
        t = self._torsion(self.rebar["cover"], lambda st: self._shear_sum(st, self._plain))
        return out + ([] if t is None else [t])

    def _sway_note(self) -> str:
        """Reminder for a column that is not marked as braced and still has the effective length factor 1."""
        dd = self.md.design
        axes = [a for a, braced, k in (("3", dd.braced_major, dd.k_major), ("2", dd.braced_minor, dd.k_minor)) if not braced and k == 1.0]
        return f"; not braced about {'axes' if len(axes) > 1 else 'axis'} {' and '.join(axes)} with k = 1: in a sway frame k is above 1, 5.8.3.2" if axes else ""

    def _interaction(self, rows) -> List[CheckResult]:
        out = []
        for where, name in (("section", "axial + bending"), ("second order", "axial + bending, second order")):
            part = [r for r in rows if r[1]["where"] == where]
            if not part:
                continue
            r, p, (N, M2, M3), info = governing_row(self.strength, part)
            if self.governing is None or r > self.governing[0]:
                self.governing = (r, (N, M2, M3))
            st = info["st"]
            values = {"NEd": N, "MEd2": M2, "MEd3": M3, "NRd": p.N, "MRd2": p.M2, "MRd3": p.M3, "As": self.As, "fcd": self.g.fcd,
                      "fyd": self.g.fyd}
            for axis, s in info.get("sl", {}).items():
                values.update({f"l0 {axis}": s.l0, f"lambda {axis}": s.lam, f"lambda_lim {axis}": s.lam_lim, f"ei {axis}": s.ei,
                               f"M0e {axis}": s.M0e, f"e2 {axis}": s.e2 or 0.0, f"Kr {axis}": s.K_r, f"Kphi {axis}": s.K_phi})
            clause = (f"{STD} 6.1, 5.2(7), 6.1(4)" if where == "section" else f"{STD} 5.8.8, 5.8.9, 6.1") + self._sway_note()
            out.append(CheckResult(name, clause, r, values=values, combination=st.combination, station=st.x,
                                   member_check=where == "second order"))
        return out

    def _steel_area(self) -> CheckResult:
        """Bar diameter and total area, 9.5.2."""
        g = self.g
        N = max([-q["P"] for q in self.md.stations] + [0.0])
        low, high = max(0.10 * N / g.fyd, 0.002 * g.Ac), 0.04 * g.Ac                     # (9.12N), 9.5.2(3)
        dia = self.rebar["bar_diameter"]
        rows = [(low / self.As, "9.5.2(2) (9.12N)", low, self.As), (self.As / high, "9.5.2(3)", self.As, high),
                (8.0 / dia, "9.5.2(1)", 8.0, dia)]
        r, clause, demand, capacity = max(rows, key=lambda q: q[0])
        return CheckResult("longitudinal steel", f"{STD} {clause}", r, demand, capacity,
                           {"As": self.As, "As,min": low, "As,max": high, "bar diameter": dia},
                           quantity="" if "(1)" in clause else "area")

    # --- shear
    def _direction(self, st: StationForces, k: str, ties: bool) -> Tuple[Shear, float, float, float]:
        """(resistance, V, bw, d) for V2 or V3."""
        g, a = self.g, self.rebar["cover"]
        h, bw = (g.h, g.b) if k == "V2" else (g.b, g.h)
        n = self.rebar["n_bars_3"] if k == "V2" else self.rebar["n_bars_2"]
        d = h - a
        asw = (tie_area(self.rebar, "tie_legs_2" if k == "V2" else "tie_legs_3")[0] or 0.0) if ties else 0.0
        # RafiStruct: z = 0.9 d is given for members without axial force only; it is not taken above the distance of the steel
        z = min(0.9 * d, d - a)
        V = abs(st[k])
        Asl = n * math.pi * self.rebar["bar_diameter"] ** 2 / 4.0
        return self.code.shear(g, V, d, bw, z, Asl, -st["P"], asw), V, bw, d

    @staticmethod
    def _plain(s: Shear) -> float:
        return s.VRdc

    def _shear_sum(self, st: StationForces, which: Callable[[Shear], float], ties: bool = False) -> float:
        """RafiStruct: the code has no rule for shear along both axes at once; the two ratios are added."""
        out = 0.0
        for k in ("V2", "V3"):
            s, V, _, _ = self._direction(st, k, ties)
            if V > self.noise_V:
                R = which(s)
                out += V / R if R > 0.0 else 1e9
        return out

    def _shear(self) -> List[CheckResult]:
        """Shear along both axes and the ties, 6.2, 9.5.3."""
        g, r = self.g, self.rebar
        s_max = min(20.0 * r["bar_diameter"], g.h, g.b, 400.0)                           # 9.5.3(3)
        dia_min = max(6.0, r["bar_diameter"] / 4.0)                                      # 9.5.3(1)
        given = r["tie_diameter"] is not None and r["tie_spacing"] is not None and r["tie_legs_2"] is not None \
            and r["tie_legs_3"] is not None
        clause = f"{STD} 6.2.2, 6.2.3; V2 and V3 added"
        st = max(self.md.stations, key=lambda q: self._shear_sum(q, self._plain))
        plain = self._shear_sum(st, self._plain)
        limits = {"s,max": s_max, "s,max near beams": 0.6 * s_max, "tie diameter,min": dia_min}
        if not given:
            need = {}
            if plain > 1.0:
                for k, legs in (("V2", "2"), ("V3", "3")):
                    worst = 0.0
                    for q in self.md.stations:
                        s, V, bw, d = self._direction(q, k, False)
                        if V > s.VRdmax:
                            return [CheckResult(f"shear {k}", f"{STD} 6.2.3(3) (6.9)", V / s.VRdmax if s.VRdmax > 0.0 else 1e9, V, s.VRdmax,
                                                {"cot theta": s.cot_theta}, q.combination, q.x, quantity="force")]
                        worst = max(worst, V / (min(0.9 * d, d - r["cover"]) * g.fywd * s.cot_theta))
                    need[f"asw,req {legs}"] = worst
            if need:                    # the two ratios are added: with the sum of the areas in both directions their sum is 1
                need = {k: sum(need.values()) for k, v in need.items() if v > 0.0}
            text = "".join(f", {v * 1000.0:.0f} mm²/m of legs parallel to axis {k[-1]}" for k, v in need.items())
            return [CheckResult("ties", f"{STD} 9.5.3, 6.2", None, values={**limits, **need, "V / VRd,c": plain}, to_reinforce=True,
                                reason=f"ties of at least {dia_min:.0f} mm at most every {s_max:.0f} mm ({0.6 * s_max:.0f} mm near beams)" + text,
                                combination=st.combination, station=st.x)]
        best = max(self.md.stations, key=lambda q: self._shear_sum(q, lambda s: s.VRd, True))
        total = self._shear_sum(best, lambda s: s.VRd, True)
        values = {}
        for k in ("V2", "V3"):
            s, V, _, _ = self._direction(best, k, True)
            values.update({f"{k}Ed": V, f"VRd,c {k}": s.VRdc, f"VRd,s {k}": s.VRds, f"VRd,max {k}": s.VRdmax, f"cot theta {k}": s.cot_theta})
        out = [CheckResult("shear", clause, total, values=values, combination=best.combination, station=best.x)]
        rows = [(r["tie_spacing"] / s_max, "9.5.3(3)", r["tie_spacing"], s_max),
                (dia_min / r["tie_diameter"], "9.5.3(1)", dia_min, r["tie_diameter"])]
        x, c, demand, capacity = max(rows, key=lambda q: q[0])
        return out + [CheckResult("tie limits", f"{STD} {c}", x, demand, capacity, limits)]
