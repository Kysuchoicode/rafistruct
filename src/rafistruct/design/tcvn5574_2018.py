"""Reinforced concrete member checks to TCVN 5574:2018 (roadmap step 13.3).

Scope: rectangular beams and columns of heavy concrete B15 to B60 with bars CB240-T to CB500-V (``concrete_grades``) and a
reinforcement layout (``RebarLayout``). Not checked at all, and stated in the guide: cracking, deflection, anchorage and laps,
cover and clear distance of the bars, fire, seismic detailing, torsion design, punching, local compression.

Beams:
- bending about axis 3 with a small axial force: limit forces 8.1.2.2 to 8.1.2.4, 8.1.2.6; compression steel above the limit
  xi_R; least area 10.3.3.1 and 15 % more steel in a section that is weaker than its cracking moment, 8.1.2.1.3;
- inclined sections under moment 8.1.3.4: |M| + |Q| C - 0.5 q_sw C^2 with the worst C from h0 to 2 h0, not above the
  largest moment of the same sign along the member;
- shear Q (V2): concrete strut (88), inclined section (89) with the worst projection C, axial force 8.1.3.3.2, spacing of the
  stirrups (98), 10.3.4.3, 10.3.4.4.

Columns:
- axial force with bending about both axes: nonlinear deformation model 8.1.2.7, two-line diagrams 6.1.4.3 and 6.2.4.2 with the
  short-term strains (6.1.4.5). The ratio is demand / resistance along the ray from the origin through (N, M2, M3);
- accidental eccentricity 8.1.2.2.4, about both axes at once: e0 = M / N, not less than ea (statically indeterminate structures);
  e0 = M / N + ea for a column with a free end. Other statically determinate columns are not recognised, which the guide says;
- second order effects with the factor eta 8.1.2.4.2 on every section and about each axis;
- slenderness 10.2.2, least steel 10.3.3.1, distance of the bars 10.3.3.3, ties 10.3.4; shear along both axes as for beams.

Effective lengths L0 = k l L come from the frame design data (k_major, l_major for bending about axis 3; k_minor, l_minor about
axis 2). Load combinations: TCVN 2737:2023.

Choices of RafiStruct where the code gives no rule, all on the safe side, are marked "RafiStruct:" below.
Units N, mm, MPa. Axis 3 is the major axis of the model; P > 0 is tension; N below is positive in compression.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from scipy.optimize import brentq

from .concrete_grades import CONCRETE_CLASSES, ES, REBAR_GRADES, ConcreteClass, RebarGrade
from .framework import MemberData, StationForces
from .rc_member import RCBeam, Steel, Unsupported, ZERO, governing_row, tie_area
from .rc_section import Interaction, RCSection, StressBlock, Strength, column_bars
from .results import CheckResult

STD = "TCVN 5574:2018"
EPS_B2 = 0.0035          # 6.1.4.2, short-term loads, up to B60
EPS_B0 = 0.0020          # 6.1.3.2, short-term loads
EPS_B1_RED = 0.0015      # 6.1.4.3, short-term loads, heavy concrete
EPS_SU = 0.025           # 8.1.2.7.11, bars with a yield plateau
PHI_B1 = 0.3             # (88)
PHI_B2 = 1.5             # (90)
PHI_SW = 0.75            # (91)
K_S = 0.7                # (46)
K_SW = 0.7               # 6.2.2.3, the text: Rsw = 0.7 Rs (Table 14 has 0.8 Rs); used for the least stirrups only
PLASTIC = 1.3            # (159), rectangle
LAMBDA_MAX = 120.0       # 10.2.2, columns of buildings
BEAM_AXIAL = 0.1         # RafiStruct: a member with N above 0.1 Rb A is not designed as a beam
BIAXIAL = 0.2            # RafiStruct: M2 / b up to 0.2 M3 / h is neglected in beams (the limit of EN 1992-1-1 (5.38b))


@dataclass(frozen=True)
class RCData:
    """Rectangle with its materials, mm and MPa. b is parallel to axis 3, h to axis 2. Rb and Rbt include the factors gamma_b."""

    h: float
    b: float
    Rb: float
    Rbt: float
    concrete: ConcreteClass
    steel: RebarGrade
    ties: RebarGrade

    @property
    def A(self) -> float:
        return self.h * self.b


def xi_R(Rs: float) -> float:
    """(31), (32): limit of x / h0 for which the tension steel reaches Rs."""
    return 0.8 / (1.0 + Rs / ES / EPS_B2)


def needed_steel(M: float, N: float, h: float, b: float, h0: float, a2: float, Rb: float, Rs: float, Rsc: float) -> Steel:
    """Areas needed for the moment M >= 0 and the axial force N (compression positive) at mid-depth, from (34), (35), (40), (42),
    (55) to (58) with x <= xi_R h0. a2 = depth of the compression steel."""
    zs, lever = h0 - a2, h0 - h / 2.0
    Ms = M + N * lever                                    # about the tension steel
    if Ms <= 0.0:                                         # tension between the two steels, 8.1.2.6 a): (55), (56)
        t = -Ms / zs
        return Steel((-N - t) / Rs, t / Rs, 0.0, zs)
    x_lim = xi_R(Rs) * h0
    M_lim = Rb * b * x_lim * (h0 - 0.5 * x_lim)
    if Ms <= M_lim:
        z = h0 * (1.0 + math.sqrt(max(1.0 - 2.0 * Ms / (Rb * b * h0 * h0), 0.0))) / 2.0
        return Steel(max(Ms / z - N, 0.0) / Rs, 0.0, 2.0 * (h0 - z), z)
    if x_lim < 2.0 * a2:                                  # the compression steel does not reach Rsc, 8.1.2.3.6
        return Steel(math.inf, math.inf, x_lim, h0 - 0.5 * x_lim)
    A2 = (Ms - M_lim) / (Rsc * zs)
    return Steel((Rb * b * x_lim + Rsc * A2 - N) / Rs, A2, x_lim, h0 - 0.5 * x_lim)


def compressed_depth(N: float, As: float, A2: float, b: float, h0: float, Rb: float, Rs: float, Rsc: float) -> float:
    """x of a section with an axial force N >= 0: (42), and (43) above xi_R h0."""
    x = (N + Rs * As - Rsc * A2) / (Rb * b)
    k = xi_R(Rs)
    if x <= k * h0:
        return x
    return (N + Rs * As * (1.0 + k) / (1.0 - k) - Rsc * A2) / (Rb * b + 2.0 * Rs * As / (h0 * (1.0 - k)))


def moment_resistance(N: float, As: float, A2: float, h: float, b: float, h0: float, a2: float, Rb: float, Rs: float, Rsc: float) -> float:
    """Greatest moment at mid-depth with the axial force N, by limit forces: (34), (40), (57); As in tension, A2 in compression."""
    lever, zs = h0 - h / 2.0, h0 - a2
    F = Rs * As + N
    if F <= 0.0:
        return 0.0
    if N > 0.0:
        x = compressed_depth(N, As, A2, b, h0, Rb, Rs, Rsc)
    else:                                                 # 8.1.2.3.5; (58)
        x = min((F - Rsc * A2) / (Rb * b), xi_R(Rs) * h0)
    if A2 > 0.0 and x >= 2.0 * a2:
        return Rb * b * x * (h0 - 0.5 * x) + Rsc * A2 * zs - N * lever
    x = compressed_depth(N, As, 0.0, b, h0, Rb, Rs, Rsc) if N > 0.0 else min(F / (Rb * b), xi_R(Rs) * h0)
    plain = Rb * b * x * (h0 - 0.5 * x)
    # 8.1.2.3.6: with x < 2 a' the moment is taken about the compression steel, unless the section without it is stronger
    return max(plain, F * zs if A2 > 0.0 else 0.0) - N * lever


@dataclass(frozen=True)
class Shear:
    """Shear resistance of one direction, 8.1.3."""

    Qb: float              # of the concrete alone, (89) with Qsw = 0
    Q: float               # of the inclined section with the stirrups that count, (89)
    strut: float           # (88)
    C: float               # worst projection of the inclined section
    phi_n: float           # 8.1.3.3.2
    qsw: float             # (92), 0 when the stirrups do not count

    @property
    def design(self) -> float:
        return min(max(self.Qb, self.Q), self.strut)


def inclined_section(C: float, Rbt: float, b: float, h0: float, qsw: float, phi_n: float = 1.0) -> Tuple[float, float]:
    """(Qb, Qsw) of the inclined section with the projection C, (90), (91), (97)."""
    r = Rbt * b if qsw <= 0.0 else min(Rbt * b, 4.0 * qsw)                               # (96), (97)
    Qb = min(max(PHI_B2 * r * h0 * h0 / C, 0.5 * r * h0), 2.5 * r * h0) * phi_n          # (90)
    return Qb, PHI_SW * qsw * min(max(C, h0), 2.0 * h0)                                  # (91)


class TCVN5574:
    """TCVN 5574:2018 checks of rectangular reinforced concrete beams and columns.

    gamma_b1: factor of Rb and Rbt for the duration of the load, 6.1.2.3 a): 0.9 for long-term loads (default, used for every
    combination, on the safe side), 1.0 for short-term loads; gamma_b3: factor of Rb of columns, 6.1.2.3 c): 0.85 for concrete
    that is cast vertically in lifts above 1.5 m (default, on the safe side), else 1.0.
    """

    name = "TCVN 5574:2018"
    basis = "TCVN2737"
    needs_beyond = True      # moments of the next frames of a divided beam
    PARAMETERS = ("gamma_b1", "gamma_b3")

    def __init__(self, gamma_b1: float = 0.9, gamma_b3: float = 0.85):
        for k, v in (("gamma_b1", gamma_b1), ("gamma_b3", gamma_b3)):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 < v <= 1.0:
                raise ValueError(f"{self.name}: {k} must be a number above 0 and at most 1, got {v!r}")
            setattr(self, k, float(v))

    def parameters(self) -> Dict[str, object]:
        return {k: getattr(self, k) for k in self.PARAMETERS}

    # ------------------------------------------------------------------ input
    def data(self, h: float, b: float, concrete: str, steel: str, ties: Optional[str] = None, column: bool = False) -> RCData:
        c = CONCRETE_CLASSES[concrete]
        return RCData(h, b, c.Rb * self.gamma_b1 * (self.gamma_b3 if column else 1.0), c.Rbt * self.gamma_b1, c,
                      REBAR_GRADES[steel], REBAR_GRADES[ties or steel])

    def _inputs(self, md: MemberData) -> Tuple[Optional[RCData], str, str]:
        """Section data, the kind of member and the reason why it is not supported."""
        s, m = md.section, md.material
        if s["shape"] != "rectangle" or not s["dims"]:
            return None, "", f"only rectangular concrete sections are supported (section '{s['name']}')"
        for k, table, what in (("concrete_class", CONCRETE_CLASSES, "concrete class"), ("rebar_grade", REBAR_GRADES, "reinforcement grade"),
                               ("tie_grade", REBAR_GRADES, "stirrup grade")):
            if m.get(k) is None:
                return None, "", f"material '{m['name']}' has no {what} of TCVN 5574:2018"
            if m[k] not in table:
                return None, "", f"material '{m['name']}': the {what} '{m[k]}' is not one of {', '.join(table)}"
        r = s["rebar"]
        if r is None:
            return None, "", f"section '{s['name']}' has no reinforcement layout"
        if md.section_only:
            return None, "", "the section varies along the member, which is not supported for concrete"
        kind = r["kind"]
        if md.design.member_type not in (None, kind):
            return None, "", (f"the design data say '{md.design.member_type}', but the reinforcement layout of section "
                              f"'{s['name']}' is for a {kind}")
        for d, k in ((r["bar_diameter"], "rebar_grade"), (r["tie_diameter"], "tie_grade")):
            g = REBAR_GRADES[m[k]]
            if d is not None and not 6.0 * (1.0 - 1e-6) <= d <= g.d_max * (1.0 + 1e-6):
                return None, "", f"bars {g.name} of {d:.4g} mm are outside 6 to {g.d_max:g} mm, Table 12"
        return self.data(s["dims"]["depth"], s["dims"]["width"], m["concrete_class"], m["rebar_grade"], m["tie_grade"], kind == "column"), kind, ""

    # ------------------------------------------------------------------ shear, 8.1.3
    @staticmethod
    def phi_n(g: RCData, N: float, As: float = 0.0) -> float:
        """Effect of the axial force (compression positive), 8.1.3.3.2. As: all bars, counted when they are above 3 % of A."""
        s = N / (g.A + (ES / g.concrete.Eb * As if As > 0.03 * g.A else 0.0))
        if s >= 0.0:
            r = s / g.Rb
            return 1.0 + r if r <= 0.25 else 1.25 if r <= 0.75 else max(5.0 * (1.0 - r), 0.0)
        if -s > g.Rbt:
            raise Unsupported("shear", f"{STD} 8.1.3.3.2", f"the mean tension {-s:.3g} MPa from the axial force is above Rbt = {g.Rbt:.3g} MPa: "
                              "the code gives no factor for the shear resistance")
        return 1.0 + s / (2.0 * g.Rbt)

    @staticmethod
    def spacing(g: RCData, Q: float, h0: float, b: float, phi_n: float) -> float:
        """Greatest spacing of stirrups that count, 10.3.4.3 and (98). RafiStruct: tension reduces Rbt in (98) too."""
        return min(0.5 * h0, 300.0, g.Rbt * min(phi_n, 1.0) * b * h0 * h0 / Q if Q > 0.0 else math.inf)

    def shear(self, g: RCData, Q: float, h0: float, b: float, phi_n: float, asw: float = 0.0, s: Optional[float] = None) -> Shear:
        """Resistance to the shear Q of a section b x h0. asw: area of the legs per mm; s: their spacing (None: not checked here).
        RafiStruct: Q is the shear at the section, without the reduction by the load within the projection C."""
        qsw = asw * g.ties.Rsw                                                           # (92)
        if s is not None and s > self.spacing(g, Q, h0, b, phi_n) * (1.0 + 1e-9):
            qsw = 0.0                                                                    # 8.1.3.3.1, after (98)
        Qb = 0.5 * g.Rbt * b * h0 * phi_n
        best, C = Qb, 3.0 * h0
        if qsw > 0.0:
            # between h0 and 2 h0 the sum is least where its derivative is zero; beyond 2 h0 only Qb falls, down to C = 3 h0
            r = min(g.Rbt * b, 4.0 * qsw)
            C0 = h0 * math.sqrt(PHI_B2 * r * phi_n / (PHI_SW * qsw))
            best, C = min((sum(inclined_section(c, g.Rbt, b, h0, qsw, phi_n)), c) for c in (min(max(C0, h0), 2.0 * h0), 3.0 * h0))
        return Shear(Qb, best, PHI_B1 * g.Rb * b * h0 * phi_n, C, phi_n, qsw)

    def needed_ties(self, g: RCData, Q: float, h0: float, b: float, phi_n: float) -> float:
        """Area of the legs per mm for the shear Q (0 when the concrete carries it), at least (96)."""
        if Q <= 0.5 * g.Rbt * b * h0 * phi_n:
            return 0.0
        low = 0.25 * g.Rbt * b / g.ties.Rsw                                              # (96)
        short = lambda a: self.shear(g, Q, h0, b, phi_n, a).Q - Q
        if short(low) >= 0.0:
            return low
        return brentq(short, low, Q / (PHI_SW * h0 * g.ties.Rsw) + low, xtol=1e-12, rtol=1e-12)

    @staticmethod
    def least_ties(g: RCData, b: float) -> float:
        """Least area of the legs per mm where stirrups are needed for shear, (96) (decision of the user, 2026-12-26). RafiStruct: Rsw = 0.7 Rs, the
        text of 6.2.2.3, at most the value of Table 14, and Rbt of Table 7 without gamma_b1; both are on the safe side."""
        return 0.25 * g.concrete.Rbt * b / min(K_SW * g.ties.Rs, g.ties.Rsw)

    # ------------------------------------------------------------------ second order effects, 8.1.2.4.2
    @staticmethod
    def critical_force(Eb: float, I: float, Is: float, L0: float, h: float, e0: float, phi_L: float) -> Tuple[float, float]:
        """(Ncr, D) from (45) to (47)."""
        delta = min(max(e0 / h, 0.15), 1.5)
        D = 0.15 / (phi_L * (0.3 + delta)) * Eb * I + K_S * ES * Is                      # (46), (47)
        return math.pi ** 2 * D / L0 ** 2, D                                             # (45)

    @staticmethod
    def accidental_eccentricity(L: float, h: float) -> float:
        return max(L / 600.0, h / 30.0, 10.0)                                            # 8.1.2.2.4

    # ------------------------------------------------------------------ member
    def check_member(self, md: MemberData) -> List[CheckResult]:
        g, kind, reason = self._inputs(md)
        if g is None:
            return [CheckResult.not_supported("section", STD, reason)]
        try:
            out = (_Beam if kind == "beam" else _Column)(self, md, g).run()
        except Unsupported as exc:
            return [CheckResult.not_supported(exc.name, exc.clause, str(exc))]
        if md.design.compatibility_torsion and any(abs(q["T"]) > ZERO * g.A * min(g.h, g.b) * g.Rbt for q in md.stations):
            # RafiStruct: the code has no rule for this; the user takes the responsibility in the design data
            for r in out:
                r.clause += "; torsion left out by the design data (compatibility torsion)"
        return out

    def interaction(self, md: MemberData) -> Interaction:
        """Curves of the interaction diagram of a column with its design forces (ValueError when there is none)."""
        g, kind, reason = self._inputs(md)
        if g is None or kind != "column":
            raise ValueError(reason or f"Frame '{md.frame}' has a beam layout")
        try:
            member = _Column(self, md, g)
            member.run()
        except Unsupported as exc:
            raise ValueError(str(exc)) from None
        if member.governing is None:
            raise ValueError(f"Frame '{md.frame}': the axial force is above the critical force")
        return Interaction.of(member.strength, [r[0] for r in member.rows], member.governing[1])


def _torsion(md: MemberData, g: RCData) -> Optional[CheckResult]:
    """TCVN 5574:2018 gives no torsion below which it may be neglected. RafiStruct takes the threshold of ACI CODE-318-19 22.7.1.1 and
    22.7.4.1, a quarter of the cracking torsion ft Acp^2 / pcp (22.7.5.1), with ft = Rbt."""
    limit = 0.25 * g.Rbt * g.A ** 2 / (2.0 * (g.h + g.b))
    if not md.stations or md.design.compatibility_torsion:
        return None
    st = max(md.stations, key=lambda q: abs(q["T"]))
    T = abs(st["T"])
    if T <= ZERO * g.A * min(g.h, g.b) * g.Rbt:
        return None
    kw = dict(combination=st.combination, station=st.x)
    clause = f"{STD} 8.1.4; small torsion by ACI CODE-318-19 22.7.4.1 with Rbt"
    if T > limit:
        return CheckResult.not_supported("torsion", clause, f"T = {T / 1e6:.3g} kNm is above {limit / 1e6:.3g} kNm: the member needs a design for "
                                         "torsion, which is not supported (torsion that comes only from compatibility can be marked "
                                         "in the design data)", **kw)
    return CheckResult("torsion", clause, T / limit, T, limit, {"small T": limit}, quantity="moment", **kw)


# ---------------------------------------------------------------------------------------- beams
class _Beam(RCBeam):
    BENDING = f"{STD} 8.1.2.3, 8.1.2.4, 8.1.2.6; inclined section 8.1.3.4"
    AREA, AREA_MIN = f"{STD} 8.1.2.3, 10.3.3.1", f"{STD} 10.3.3.1, 8.1.2.1.3 (least area)"
    SYMBOLS = ("M", "N", "M inclined section")

    def __init__(self, code: TCVN5574, md: MemberData, g: RCData):
        super().__init__(md, g.h, g.b, StressBlock(g.Rb, 0.8, EPS_B2, g.steel.Rs, ES))
        self.code, self.g = code, g

    def strengths(self) -> Dict[str, float]:
        return {"Rb": self.g.Rb, "Rs": self.g.steel.Rs, "Rsc": self.g.steel.Rsc, "xi_R": xi_R(self.g.steel.Rs)}

    def steel(self, M: float, N: float, d: float, d2: float) -> Steel:
        g = self.g
        s = needed_steel(M, N, g.h, g.b, d, d2, g.Rb, g.steel.Rs, g.steel.Rsc)
        return s if s.compression <= 0.0 else Steel(s.tension, max(s.compression, 0.001 * g.b * d), s.x, s.z)      # 10.3.3.1

    def least(self, d: float, needed: float, N: float = 0.0) -> float:
        g = self.g
        low = 0.001 * g.b * d                                                            # 10.3.3.1
        W = g.b * g.h ** 2 / 6.0                                                         # 8.2.2.2.5, without the bars
        Mcrc = PLASTIC * W * g.concrete.Rbt_ser + N * W / g.A                            # (158), (159), (161)
        if Mcrc > 0.0:
            crack = needed_steel(Mcrc, N, g.h, g.b, d, g.h - d, g.Rb, g.steel.Rs, g.steel.Rsc).tension
            if needed < crack:
                low = max(low, min(1.15 * needed, crack))                                # 8.1.2.1.3
        return low

    def resistance(self, face: str, A: float, A2: float, N: float, M: float = 0.0) -> float:
        g, h0 = self.g, self.d[face]
        a2 = g.h - self.d["top" if face == "bottom" else "bottom"]
        if N < 0.0 and -N * (h0 - g.h / 2.0) - M > g.steel.Rs * A2 * (h0 - a2):          # (54), (56): the steel of the other face
            return 0.0
        return max(moment_resistance(0.0 if abs(N) <= self.noise_V else N, A, A2, g.h, g.b, h0, a2, g.Rb, g.steel.Rs, g.steel.Rsc), 0.0)

    def torsion(self) -> Optional[CheckResult]:
        return _torsion(self.md, self.g)

    def scope(self) -> List[CheckResult]:
        out, g = {}, self.g
        for combo in self.md.combinations:
            sts = self.md.forces(combo)
            if not sts:
                continue
            st = min(sts, key=lambda q: q["P"])
            if -st["P"] > BEAM_AXIAL * g.Rb * g.A:
                out.setdefault("axial force", CheckResult.not_supported(
                    "axial force", f"{STD} 8.1.2.4", f"N = {-st['P'] / 1000.0:.4g} kN is above 0.1 Rb A: the member must be designed as a column",
                    combination=combo, station=st.x))
            m2, m3 = max(abs(q["M2"]) for q in sts), max(abs(q["M3"]) for q in sts)
            if m2 > self.noise_M and m2 / g.b > BIAXIAL * m3 / g.h:
                st = max(sts, key=lambda q: abs(q["M2"]))
                out.setdefault("bending M2", CheckResult.not_supported(
                    "bending M2", f"{STD} 8.1.2.7.7", "the bending about axis 2 is too large to be neglected (M2 / b > 0.2 M3 / h, limit of "
                    "RafiStruct) and is not supported for beams", combination=combo, station=st.x))
            st = max(sts, key=lambda q: abs(q["V3"]))
            # RafiStruct: half of the shear that the concrete carries alone may be neglected with V2
            if abs(st["V3"]) > max(self.noise_V, 0.25 * g.Rbt * g.h * max(g.b - self.rebar["cover_bottom"], 0.0)):
                out.setdefault("shear V3", CheckResult.not_supported(
                    "shear V3", f"{STD} 8.1.3.3", "the shear along axis 3 is too large to be neglected and is not supported for beams",
                    combination=combo, station=st.x))
        return list(out.values())

    # --- shear
    def shear(self, st: StationForces, V: float, N: float, d: float, Asl: float) -> Tuple[Shear, float, CheckResult, float]:
        g, code = self.g, self.code
        n = code.phi_n(g, N)
        need = code.needed_ties(g, V, d, self.b, n) if V > self.noise_V else 0.0
        s = code.shear(g, V, d, self.b, n, self.asw or 0.0, self.s)
        r = 0.0 if V <= self.noise_V else V / s.design if s.design > 0.0 else 1e9
        values = {"h0": d, "Qb": s.Qb, "Qb + Qsw": s.Q, "strut": s.strut, "C": s.C, "phi_n": n, "N": N, "Rbt": g.Rbt}
        if self.asw is not None:
            values.update({"asw": self.asw, "qsw": s.qsw})
        clause = "8.1.3.2 (88)" if s.strut <= max(s.Qb, s.Q) else "8.1.3.3.1 (89)"
        check = CheckResult("shear V2", f"{STD} {clause}", r, V, s.design, values, st.combination, st.x, quantity="force")
        qsw = s.qsw if self.asw is not None else need * g.ties.Rsw
        if V <= self.noise_V:
            return s, need, check, 0.0
        C = min(max(V / qsw, d), 2.0 * d) if qsw > 0.0 else 2.0 * d                      # (99), (101): worst C
        return s, need, check, C - 0.5 * qsw * C * C / V

    def stirrups(self, need: tuple, best: Optional[CheckResult]) -> List[CheckResult]:
        g, code, r = self.g, self.code, self.rebar
        _, asw, check, _ = need
        kw = dict(combination=check.combination, station=check.station)
        d_min = min(self.d.values())
        tight, clause = min((0.75 * d_min, "10.3.4.3"), (500.0, "10.3.4.3"))
        crush = None
        for st in self.md.stations:
            V, N, d = abs(st["V2"]), -st["P"], self.d["bottom" if st["M3"] >= -self.noise_M else "top"]
            n = code.phi_n(g, N)
            s = code.shear(g, V, d, self.b, n)
            if V > max(s.Qb, self.noise_V):
                tight, clause = min((tight, clause), (code.spacing(g, V, d, self.b, n), "10.3.4.3, 8.1.3.3.1 (98)"))
            if V > s.strut and (crush is None or V / s.strut > crush.ratio):
                crush = CheckResult("shear V2", f"{STD} 8.1.3.2 (88)", V / s.strut, V, s.strut, {"h0": d, "phi_n": n}, st.combination, st.x,
                                    quantity="force")
        if self.needs_compression:                                                       # 10.3.4.4
            dia = r["bar_diameter"]
            full = max((r[f"{f}_{z}"] or 0.0) for f in self.FACES for z in ("i", "m", "j")) > 0.015 * self.b * d_min
            tight, clause = min((tight, clause), (min(10.0 * dia, 300.0) if full else min(15.0 * dia, 500.0), "10.3.4.4"))
        values = {"s,max": tight, "tie diameter,min": 6.0}                               # 10.3.4.2
        least = code.least_ties(g, self.b) if asw > 0.0 else 0.0
        if asw > 0.0:
            asw = max(asw, least)
            values.update({"asw,req": asw, "asw,min": least})
        if self.asw is None:
            if crush is not None:
                return [crush]
            if self.h < 150.0 and asw == 0.0 and not self.needs_compression:             # 10.3.4.3: a shallow beam needs none
                return [check]
            area = f"stirrups {asw * 1000.0:.0f} mm²/m" if asw > 0.0 else "stirrups of at least 6 mm"
            return [CheckResult("stirrups", f"{STD} 8.1.3.3, 10.3.4", None, values={**check.values, **values}, to_reinforce=True,
                                reason=f"{area}, spacing at most {tight:.0f} mm", **kw)]
        rows = [(self.s / tight, clause, self.s, tight), (6.0 / r["tie_diameter"], "10.3.4.2", 6.0, r["tie_diameter"]),
                (least / self.asw, "8.1.3.3.1 (96)", least, self.asw)]
        x, c, demand, capacity = max(rows, key=lambda q: q[0])
        return [best, CheckResult("stirrup limits", f"{STD} {c}", x, demand, capacity, {**values, "asw": self.asw, "s": self.s})]


# ---------------------------------------------------------------------------------------- columns
@dataclass(frozen=True)
class SecondOrder:
    """Eccentricity and the factor eta about one axis at one section, 8.1.2.2.4 and 8.1.2.4.2."""

    L0: float
    lam: float
    ea: float
    e0: float
    Ncr: float             # inf when L0 / i <= 14
    eta: float             # inf when N >= Ncr
    phi_L: float           # (48)


class _Column:
    INTERACTION = f"{STD} 8.1.2.7, 8.1.2.2.4, 8.1.2.4.2"
    SLENDER = 14.0           # L0 / i up to which there is no second order effect, 8.1.2.1.2

    def __init__(self, code: TCVN5574, md: MemberData, g: RCData):
        self.code, self.md, self.g = code, md, g
        r = self.rebar = md.section["rebar"]
        try:
            self.bars = tuple(column_bars(g.h, g.b, r["cover"], r["n_bars_2"], r["n_bars_3"], r["bar_diameter"]))
        except ValueError as exc:
            raise Unsupported("section", STD, str(exc)) from None
        # RafiStruct: the concrete displaced by the bars is subtracted (safe side; the code does not say it)
        self.section = RCSection(g.h, g.b, self.bars, self.block())
        self.strength = Strength(self.section)
        self.As = self.section.As
        self.noise_V = ZERO * g.A * g.Rb
        self.rows: List[Tuple[Tuple[float, float, float], dict]] = []          # design forces (N, M2, M3) and what they are
        self.governing: Optional[Tuple[float, Tuple[float, float, float]]] = None
        share = md.design.long_term_share
        self.phi_L = 1.0 + (1.0 if share is None else share)                             # (48)
        self.axes = {}
        for axis in ("3", "2"):
            major = axis == "3"
            h, b = (g.h, g.b) if major else (g.b, g.h)
            k, l = (md.design.k_major, md.design.l_major) if major else (md.design.k_minor, md.design.l_minor)
            Is = sum(x.area * (x.y2 if major else x.y3) ** 2 for x in self.bars)
            self.axes[axis] = (h, b * h ** 3 / 12.0, Is, k * l * md.length, code.accidental_eccentricity(l * md.length, h))

    def block(self) -> StressBlock:
        g = self.g
        return StressBlock(g.Rb, 1.0, EPS_B2, g.steel.Rs, ES, eps_c=EPS_B0, bilinear=EPS_B1_RED, fyc=g.steel.Rsc, eps_su=EPS_SU, even=True)

    def second_order(self, axis: str, N: float, M: float) -> SecondOrder:
        """axis "3" or "2"; N > 0 compression; M >= 0 from the analysis."""
        h, I, Is, L0, ea = self.axes[axis]
        lam = L0 * math.sqrt(12.0) / h
        # 8.1.2.2.4: added in statically determinate structures (a column with a free end), else the least value
        e0 = M / N + ea if any(self.md.free_ends) else max(M / N, ea)
        if lam <= self.SLENDER:                                                          # 8.1.2.1.2
            return SecondOrder(L0, lam, ea, e0, math.inf, 1.0, self.phi_L)
        Ncr, _ = self.code.critical_force(self.g.concrete.Eb, I, Is, L0, h, e0, self.phi_L)
        return SecondOrder(L0, lam, ea, e0, Ncr, 1.0 / (1.0 - N / Ncr) if N < Ncr else math.inf, self.phi_L)      # (44)

    def run(self) -> List[CheckResult]:
        out: List[CheckResult] = []
        self.rows = rows = []
        lost = None
        for st in self.md.stations:
            N, M2, M3 = -st["P"], abs(st["M2"]), abs(st["M3"])
            if N <= self.noise_V:
                rows.append(((N, M2, M3), dict(st=st)))
                continue
            so = {a: self.second_order(a, N, M) for a, M in (("3", M3), ("2", M2))}
            for axis, s in so.items():
                if math.isinf(s.eta) and (lost is None or N / s.Ncr > lost[0]):
                    lost = (N / s.Ncr, axis, s, st, N)
            if all(math.isfinite(s.eta) for s in so.values()):
                rows.append(((N, N * so["2"].e0 * so["2"].eta, N * so["3"].e0 * so["3"].eta), dict(st=st, so=so)))
        if lost is not None:
            r, axis, s, st, N = lost
            out.append(CheckResult(f"critical force, axis {axis}", f"{STD} 8.1.2.4.2 (44), (45)", r, N, s.Ncr, {"L0": s.L0, "e0": s.e0, "phi_L": s.phi_L},
                                   st.combination, st.x, quantity="force", member_check=True))
        if rows:
            out.append(self._interaction(rows))
        out += self._limits()
        out += self._shear()
        t = _torsion(self.md, self.g)
        return out + ([] if t is None else [t])

    def _interaction(self, rows) -> CheckResult:
        r, p, (N, M2, M3), info = governing_row(self.strength, rows)
        self.governing = (r, (N, M2, M3))
        st = info["st"]
        values = {"N": N, "M2": M2, "M3": M3, "Nu": p.N, "Mu2": p.M2, "Mu3": p.M3, "As": self.As, "Rb": self.g.Rb, "Rs": self.g.steel.Rs,
                  "Rsc": self.g.steel.Rsc}
        so = info.get("so", {})
        values["phi_L"] = self.phi_L
        for axis, s in so.items():
            values.update({f"L0 {axis}": s.L0, f"L0 / i {axis}": s.lam, f"ea {axis}": s.ea, f"e0 {axis}": s.e0, f"eta {axis}": s.eta})
            if math.isfinite(s.Ncr):
                values[f"Ncr {axis}"] = s.Ncr
        dd = self.md.design
        free = [a for a, braced, k in (("3", dd.braced_major, dd.k_major), ("2", dd.braced_minor, dd.k_minor)) if not braced and k == 1.0]
        note = f"; not braced about {'axes' if len(free) > 1 else 'axis'} {' and '.join(free)} with k = 1: see 8.1.2.4.4 for sway frames" if free else ""
        return CheckResult("axial + bending", f"{self.INTERACTION}{note}", r, values=values, combination=st.combination, station=st.x)

    def _limits(self) -> List[CheckResult]:
        g, r = self.g, self.rebar
        out = []
        ratio = 0.0
        if any(-q["P"] > self.noise_V for q in self.md.stations):
            lam, axis = max((L0 * math.sqrt(12.0) / h, a) for a, (h, _, _, L0, _) in self.axes.items())
            out.append(CheckResult(f"slenderness, axis {axis}", f"{STD} 10.2.2", lam / LAMBDA_MAX, lam, LAMBDA_MAX, quantity="number", member_check=True))
            ratio = max(L0 / h for h, _, _, L0, _ in self.axes.values())
        mu = 2.0 * (0.001 + 0.0015 * min(max((ratio - 5.0) / 20.0, 0.0), 1.0))           # 10.3.3.1: twice, for bars along the perimeter
        low = mu * g.A
        gap = max((g.h - 2.0 * r["cover"]) / (r["n_bars_2"] - 1), (g.b - 2.0 * r["cover"]) / (r["n_bars_3"] - 1))
        # RafiStruct: 400 mm along both faces (500 mm in the plane of bending)
        rows = [(low / self.As, "10.3.3.1", low, self.As, "area"), (gap / 400.0, "10.3.3.3", gap, 400.0, "")]
        x, clause, demand, capacity, q = max(rows, key=lambda v: v[0])
        out.append(CheckResult("longitudinal steel", f"{STD} {clause}", x, demand, capacity,
                               {"As": self.As, "As,min": low, "distance of bars": gap, "bar diameter": r["bar_diameter"]}, quantity=q))
        return out

    # --- shear
    def _parts(self, st: StationForces, ties: bool) -> Dict[str, Tuple[float, Shear, float, float]]:
        """{direction: (Q, resistance, h0, b)} for V2 and V3."""
        g, a, n = self.g, self.rebar["cover"], self.code.phi_n(self.g, -st["P"], self.As)
        out = {}
        for k, h, b, legs in (("V2", g.h, g.b, "tie_legs_2"), ("V3", g.b, g.h, "tie_legs_3")):
            asw, s = tie_area(self.rebar, legs) if ties else (None, None)
            Q = abs(st[k])
            out[k] = (Q if Q > self.noise_V else 0.0, self.code.shear(g, Q, h - a, b, n, asw or 0.0, s), h - a, b)
        return out

    @staticmethod
    def _sum(parts, which) -> float:
        """RafiStruct: the code has no rule for shear along both axes at once; the two ratios are added."""
        return sum(0.0 if Q == 0.0 else Q / which(s) if which(s) > 0.0 else 1e9 for Q, s, _, _ in parts.values())

    def _shear(self) -> List[CheckResult]:
        """Shear along both axes and the ties, 8.1.3, 10.3.4."""
        g, r, dia = self.g, self.rebar, self.rebar["bar_diameter"]
        face = max(r["n_bars_2"] / (g.h * (g.b - r["cover"])), r["n_bars_3"] / (g.b * (g.h - r["cover"]))) * math.pi * dia ** 2 / 4.0
        s_max = min(10.0 * dia, 300.0) if face > 0.015 else min(15.0 * dia, 500.0)       # 10.3.4.4
        clause = "10.3.4.4"
        d_min = max(6.0, 0.25 * dia)                                                     # 10.3.4.2
        plain, crush = (0.0, None), (0.0, None)
        need = {"V2": 0.0, "V3": 0.0}
        for st in self.md.stations:
            parts = self._parts(st, False)
            total, strut = self._sum(parts, lambda s: s.Qb), self._sum(parts, lambda s: s.strut)
            plain, crush = max(plain, (total, st), key=lambda q: q[0]), max(crush, (strut, st), key=lambda q: q[0])
            for k, (Q, s, h0, b) in parts.items():
                s_max, clause = min((s_max, clause), (min(0.75 * h0, 500.0), "10.3.4.3"))
                if Q > 0.0 and total > 1.0:
                    s_max, clause = min((s_max, clause), (self.code.spacing(g, Q, h0, b, s.phi_n), "10.3.4.3, 8.1.3.3.1 (98)"))
                    # with the resistance total x Qb in each direction the sum of the two ratios is 1
                    need[k] = max(need[k], self.code.needed_ties(g, total * s.Qb, h0, b, s.phi_n))
        limits = {"s,max": s_max, "tie diameter,min": d_min}
        least = {k: self.code.least_ties(g, b) for k, b in (("V2", g.b), ("V3", g.h)) if need[k] > 0.0}
        need = {k: max(v, least.get(k, 0.0)) for k, v in need.items()}
        limits.update({f"asw,req {k[1]}": need[k] for k in least})
        out = []
        if crush[0] > 1.0:
            st = crush[1]
            out.append(CheckResult("shear, concrete strut", f"{STD} 8.1.3.2 (88); V2 and V3 added", crush[0], combination=st.combination, station=st.x))
        if None in (r["tie_diameter"], r["tie_spacing"], r["tie_legs_2"], r["tie_legs_3"]):
            text = "".join(f", {v * 1000.0:.0f} mm²/m of legs parallel to axis {k[1]}" for k, v in need.items() if v > 0.0)
            kw = {} if plain[1] is None else dict(combination=plain[1].combination, station=plain[1].x)
            return out + [CheckResult("ties", f"{STD} 10.3.4, 8.1.3.3", None, values={**limits, "Q / Qb": plain[0]}, to_reinforce=True,
                                      reason=f"ties of at least {math.ceil(d_min):.0f} mm at most every {s_max:.0f} mm" + text, **kw)]
        best = max(self.md.stations, key=lambda q: self._sum(self._parts(q, True), lambda s: s.design), default=None)
        if best is not None:
            parts = self._parts(best, True)
            values = {}
            for k, (Q, s, h0, _) in parts.items():
                values.update({f"Q {k}": Q, f"h0 {k}": h0, f"Qb {k}": s.Qb, f"Qb + Qsw {k}": s.Q, f"strut {k}": s.strut, f"phi_n {k}": s.phi_n, f"qsw {k}": s.qsw})
            # ties that are too far apart for (98) in one direction still count as concrete alone there
            out.append(CheckResult("shear", f"{STD} 8.1.3.2, 8.1.3.3; V2 and V3 added", self._sum(parts, lambda s: s.design), values=values,
                                   combination=best.combination, station=best.x))
        rows = [(r["tie_spacing"] / s_max, clause, r["tie_spacing"], s_max), (d_min / r["tie_diameter"], "10.3.4.2", d_min, r["tie_diameter"])]
        for k, low in least.items():
            given = tie_area(r, "tie_legs_2" if k == "V2" else "tie_legs_3")[0]
            rows.append((low / given, "8.1.3.3.1 (96)", low, given))
        x, c, demand, capacity = max(rows, key=lambda q: q[0])
        return out + [CheckResult("tie limits", f"{STD} {c}", x, demand, capacity, limits)]
