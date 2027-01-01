"""Steel member checks to ANSI/AISC 360-22 "Specification for Structural Steel Buildings", LRFD,
roadmap step 3.4.

Step 3.4a: classification and the strengths of doubly symmetric I-shaped members
(``Section.shape == "I"``) that do not involve member buckling under axial force:

- classification of the flanges and the web for flexure, Table B4.1b (Cases 10 and 15);
- tension, D2(a): tensile yielding in the gross section. The model has no hole data, so tensile
  rupture in the net section, D2(b), is not checked and the check says so;
- major axis flexure: F2 (compact web and flanges: yielding, lateral-torsional buckling with Cb
  from (F1-1)) and F3 (compact web, noncompact flanges of a rolled shape: lateral-torsional
  buckling and compression flange local buckling (F3-1));
- minor axis flexure: F6 (yielding (F6-1), flange local buckling of noncompact rolled flanges
  (F6-2));
- shear parallel to the web, G2.1 (a) and (b) for webs without transverse stiffeners
  (kv = 5.34), and parallel to the flanges, G6 with Cv2 from G2.2.

Outside this scope the check is "not supported" with the reason, never "pass": webs that are
noncompact or slender in flexure (F4, F5), slender flanges (F3-2, F6-4), noncompact flanges of
welded shapes (they need kc of Table B4.1b Case 11).

Step 3.4b: compression, for each design combination with the largest compression along the
member (a member check):

- classification for compression, Table B4.1a (Case 1 rolled flanges, Case 2 welded flanges with
  kc of note [a], Case 5 webs);
- flexural buckling about both axes, E3 (E3-1) to (E3-4), Lc = K x l x L from the frame design
  data (k_major, l_major; k_minor, l_minor);
- torsional buckling, E4 (E4-2) for doubly symmetric members, Lcz = k_ltb x l_ltb x L. E4 applies
  to doubly symmetric members when the torsional unbraced length exceeds the lateral one; it is
  computed in every case here, which is never less safe;
- members with slender elements, E7: only when every slender element is fully effective,
  E7.1(a) lambda <= lambda_r sqrt(Fy/Fn), so that Ae = Ag in (E7-1). Effective widths, E7.1(b),
  are not supported.

Step 3.4c: combined axial force and flexure, H1.1 (H1-1a) / (H1-1b), for each combination (a
member check): Pr is the largest compression along the member (else the largest tension), Mrx and
Mry the largest moments along the member (safe side), Pc from Chapter E or D2(a), Mcx the smallest
available flexural strength along the member; under tension Cb is increased by
sqrt(1 + alpha Pr / Pey), H1.2. The alternative H1.3 (out-of-plane buckling) is not used. Flexure
about both axes without axial force is checked with (H1-1b) for Pr = 0.

Step 3.4d: torsion of I-shapes, H3.3, by elastic stresses as in AISC Design Examples v16.0, Example H.6
(approved by the user on 2026-12-23). The torque is split into St Venant and warping torsion by elastic
theory (``design/torsion.py``); phi_T = 0.90 (H3). H1.1 and the other checks stay as they are.

- "torsion", shear stress at the middle of the flange and in the web: St Venant torsion, warping, V2 and
  V3, against 0.6 Fy (H3-8), times Cv2 of G2.2 where the plate buckles in shear (H3-9);
- "bending + torsion", normal stress at the flange edge: axial force, both moments and warping. The
  minor axis moment has the component phi Mx of the rotated section, which Example H.6 leaves out (safe
  side). Limits: Fy (H3-7) and the buckling stresses (H3-9). Example H.6 has no axial force. Each part is
  divided by its own strength and the parts are added (decision of the user): not a printed
  AISC formula for axial force with torsion, and the result says so. See ``_torsion``.
- Not supported: a torque without the torsion analysis of the member, unknown warping conditions, and the
  sections whose flexural or compressive strength is not supported above.

Step 13.17c: members whose section varies along them, AISC Design Guide 25, see ``aisc360_22_varying.py``. Only there are
noncompact and slender webs, flange local buckling of welded shapes and the effective widths of E7.1(b) covered.

Second-order effects: AISC 360-22 Chapter C requires the required strengths to include them. The
checks use the member forces as analysed (decision of the user, 2026-12-21); every result states
that they must come from a second-order analysis (for example a P-Delta case, step 9.3a) for the
direct analysis method of C2, or be amplified by the user.

Conventions (as everywhere in RafiStruct): axis 3 is the major axis (AISC x-x), axis 2 the
minor axis (y-y). M3 = Mx, M2 = My, V2 is the shear parallel to the web, V3 the shear parallel to
the flanges. P > 0 is tension.

Units: N, mm, MPa (converted in ``design/units.py`` only). Rolled or welded: a section with a root
radius r > 0 is treated as rolled, r = 0 as welded (as in ``ec3.py``).

Resistance factors: AISC 360-22 gives fixed values (they are not nationally determined parameters
like the Eurocode NDPs); they are the named constants below, each with its section.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Dict, List, Optional, Tuple

from ..model import FrameDesign
from .framework import MemberData, StationForces
from .results import CheckResult

PHI_T = 0.90         # D2(a): tensile yielding in the gross section
PHI_B = 0.90         # F1(a): flexure
PHI_V_ROLLED = 1.00  # G2.1(a): webs of rolled I-shaped members with h/tw <= 2.24 sqrt(E/Fy)
PHI_V = 0.90         # G1(a): shear, all other cases
KV_UNSTIFFENED = 5.34   # G2.1(b)(2)(i): webs without transverse stiffeners
KV_FLANGE = 1.2         # G6: kv for the flanges in minor axis shear
PHI_C = 0.90            # E1(a): compression
PHI_TORSION = 0.90      # H3: torsion
ALPHA_LRFD = 1.0        # H1.2: alpha = 1.0 for LRFD
PART_TOL = 1e-6            # l_ltb above 1 + PART_TOL: the frame is a part of a longer unbraced beam
CB_SEGMENT_POINTS = (0.25, 0.5, 0.75)   # F1(b): quarter point, centerline, three-quarter point

SECOND_ORDER = ("required strengths as analysed: they must include second-order effects "
                "(AISC 360-22 C1, C2: e.g. a P-Delta case) or be amplified by the user")

# A force or moment smaller than this fraction of the matching yield strength is numerical noise
# of the analysis and is treated as zero (it decides only whether a check is needed).
ZERO = 1e-9


@dataclass(frozen=True)
class IShape:
    """Dimensions of a doubly symmetric I-shape in mm."""

    d: float
    bf: float
    tf: float
    tw: float
    r: float

    @property
    def rolled(self) -> bool:
        return self.r > 0.0

    @property
    def h(self) -> float:
        """Web height of Table B4.1b note (B4.1b(a)): for rolled shapes the clear distance between
        the flanges less the fillet radius at each flange; for built-up (welded) shapes the clear
        distance between the flanges (welds not known)."""
        return self.d - 2.0 * self.tf - 2.0 * self.r

    @property
    def ho(self) -> float:
        """Distance between the flange centroids, F2.2 (symbols): ho = d - tf."""
        return self.d - self.tf

    @property
    def lam_f(self) -> float:
        """Flange slenderness b/t with b = bf / 2, B4.1a(a)."""
        return self.bf / (2.0 * self.tf)

    @property
    def lam_w(self) -> float:
        """Web slenderness h/tw, B4.1b(a)."""
        return self.h / self.tw


@dataclass(frozen=True)
class FlexureClass:
    """Table B4.1b classification for flexure."""

    flange: str          # "compact", "noncompact" or "slender"
    web: str
    lam_f: float
    lam_pf: float
    lam_rf: float
    lam_w: float
    lam_pw: float
    lam_rw: float

    def values(self) -> Dict[str, float]:
        return {"bf/2tf": self.lam_f, "lambda_pf": self.lam_pf, "lambda_rf": self.lam_rf,
                "h/tw": self.lam_w, "lambda_pw": self.lam_pw, "lambda_rw": self.lam_rw}


def _class(lam: float, lam_p: float, lam_r: float) -> str:
    """B4.1(b): compact when lambda <= lambda_p, noncompact up to lambda_r, slender above."""
    if lam <= lam_p:
        return "compact"
    return "noncompact" if lam <= lam_r else "slender"


def classify_flexure(g: IShape, E: float, Fy: float) -> FlexureClass:
    """Table B4.1b, Case 10 (flanges of rolled I-shaped sections: lambda_p = 0.38 sqrt(E/Fy),
    lambda_r = 1.0 sqrt(E/Fy)) and Case 15 (webs of doubly symmetric I-shaped sections:
    lambda_p = 3.76 sqrt(E/Fy), lambda_r = 5.70 sqrt(E/Fy)). For a welded flange lambda_p is the
    same (Case 11); its lambda_r needs kc and FL and is not used: a welded flange that is not
    compact is reported as not supported."""
    k = math.sqrt(E / Fy)
    lpf, lrf = 0.38 * k, 1.0 * k
    lpw, lrw = 3.76 * k, 5.70 * k
    return FlexureClass(_class(g.lam_f, lpf, lrf), _class(g.lam_w, lpw, lrw),
                        g.lam_f, lpf, lrf, g.lam_w, lpw, lrw)


@dataclass(frozen=True)
class CompressionClass:
    """Table B4.1a classification for compression (nonslender or slender elements)."""

    flange_slender: bool
    web_slender: bool
    lam_f: float
    lam_rf: float
    lam_w: float
    lam_rw: float
    kc: Optional[float]

    def values(self) -> Dict[str, object]:
        v: Dict[str, object] = {"bf/2tf": self.lam_f, "lambda_r flange (B4.1a)": self.lam_rf,
                                "h/tw": self.lam_w, "lambda_r web (B4.1a)": self.lam_rw}
        if self.kc is not None:
            v["kc"] = self.kc
        return v


def classify_compression(g: IShape, E: float, Fy: float) -> CompressionClass:
    """Table B4.1a: Case 1, flanges of rolled I-shaped sections, lambda_r = 0.56 sqrt(E/Fy);
    Case 2, flanges of built-up I-shaped sections, lambda_r = 0.64 sqrt(kc E/Fy) with
    kc = 4 / sqrt(h/tw), 0.35 <= kc <= 0.76 (note [a]); Case 5, webs of doubly symmetric
    I-shaped sections, lambda_r = 1.49 sqrt(E/Fy)."""
    if g.rolled:
        kc = None
        lrf = 0.56 * math.sqrt(E / Fy)
    else:
        kc = min(max(4.0 / math.sqrt(g.lam_w), 0.35), 0.76)
        lrf = 0.64 * math.sqrt(kc * E / Fy)
    lrw = 1.49 * math.sqrt(E / Fy)
    return CompressionClass(g.lam_f > lrf, g.lam_w > lrw, g.lam_f, lrf, g.lam_w, lrw, kc)


def fe_flexural(E: float, Lc: float, r: float) -> float:
    """Elastic buckling stress, E3 (E3-4): Fe = pi^2 E / (Lc/r)^2."""
    return math.pi ** 2 * E / (Lc / r) ** 2


def fe_torsional(E: float, G: float, Cw: float, J: float, Ix: float, Iy: float, Lcz: float) -> float:
    """Elastic torsional buckling stress of doubly symmetric members, E4(a) (E4-2):
    Fe = (pi^2 E Cw / Lcz^2 + G J) / (Ix + Iy)."""
    return (math.pi ** 2 * E * Cw / Lcz ** 2 + G * J) / (Ix + Iy)


def fn_compression(Fy: float, Fe: float) -> Tuple[float, str]:
    """Nominal stress, E3: (E3-2) Fn = 0.658^(Fy/Fe) Fy when Fy/Fe <= 2.25 (Lc/r <= 4.71
    sqrt(E/Fy)); (E3-3) Fn = 0.877 Fe otherwise."""
    if Fy / Fe <= 2.25:
        return 0.658 ** (Fy / Fe) * Fy, "(E3-2)"
    return 0.877 * Fe, "(E3-3)"


def cb_factor(m_max: float, m_a: float, m_b: float, m_c: float) -> float:
    """Lateral-torsional buckling modification factor, AISC 360-22 F1 (F1-1):
    Cb = 12.5 Mmax / (2.5 Mmax + 3 MA + 4 MB + 3 MC), absolute values of the moments in the
    unbraced segment (MA, MB, MC at its quarter point, centerline and three-quarter point)."""
    m_max, m_a, m_b, m_c = (abs(v) for v in (m_max, m_a, m_b, m_c))
    return 12.5 * m_max / (2.5 * m_max + 3.0 * m_a + 4.0 * m_b + 3.0 * m_c)


def lp_f2(ry: float, E: float, Fy: float) -> float:
    """Limiting laterally unbraced length for yielding, F2.2 (F2-5): Lp = 1.76 ry sqrt(E/Fy)."""
    return 1.76 * ry * math.sqrt(E / Fy)


def rts_f2(Iy: float, Cw: float, Sx: float) -> float:
    """Effective radius of gyration, F2.2 (F2-7): rts^2 = sqrt(Iy Cw) / Sx."""
    return math.sqrt(math.sqrt(Iy * Cw) / Sx)


def lr_f2(rts: float, E: float, Fy: float, J: float, Sx: float, ho: float, c: float = 1.0) -> float:
    """Limiting unbraced length for inelastic lateral-torsional buckling, F2.2 (F2-6):
    Lr = 1.95 rts E/(0.7 Fy) sqrt(Jc/(Sx ho) + sqrt((Jc/(Sx ho))^2 + 6.76 (0.7 Fy/E)^2))."""
    a = J * c / (Sx * ho)
    return 1.95 * rts * E / (0.7 * Fy) * math.sqrt(a + math.sqrt(a * a + 6.76 * (0.7 * Fy / E) ** 2))


def fcr_f2(Cb: float, E: float, Lb: float, rts: float, J: float, Sx: float, ho: float,
           c: float = 1.0) -> float:
    """Critical stress for elastic lateral-torsional buckling, F2.2 (F2-4):
    Fcr = Cb pi^2 E / (Lb/rts)^2 sqrt(1 + 0.078 Jc/(Sx ho) (Lb/rts)^2)."""
    s = Lb / rts
    return Cb * math.pi ** 2 * E / s ** 2 * math.sqrt(1.0 + 0.078 * J * c / (Sx * ho) * s ** 2)


def mn_ltb(Mp: float, Fy: float, Sx: float, E: float, Lb: float, Cb: float, Lp: float, Lr: float,
           rts: float, J: float, ho: float) -> Tuple[float, str]:
    """Nominal flexural strength for lateral-torsional buckling, F2.2 (c = 1 for doubly symmetric
    I-shapes, (F2-8a)): (a) Lb <= Lp: no limit; (b) Lp < Lb <= Lr: (F2-2); (c) Lb > Lr: (F2-3)."""
    if Lb <= Lp:
        return Mp, "F2.2(a): Lb <= Lp, lateral-torsional buckling does not apply"
    if Lb <= Lr:
        mn = Cb * (Mp - (Mp - 0.7 * Fy * Sx) * (Lb - Lp) / (Lr - Lp))
        return min(mn, Mp), "F2.2(b) (F2-2)"
    return min(fcr_f2(Cb, E, Lb, rts, J, Sx, ho) * Sx, Mp), "F2.2(c) (F2-3), (F2-4)"


def cv1_web(lam_w: float, E: float, Fy: float, kv: float = KV_UNSTIFFENED) -> Tuple[float, str]:
    """Web shear strength coefficient, G2.1(b)(1): (G2-3) Cv1 = 1.0 when h/tw <= 1.10 sqrt(kv E/Fy),
    else (G2-4) Cv1 = 1.10 sqrt(kv E/Fy) / (h/tw)."""
    lim = 1.10 * math.sqrt(kv * E / Fy)
    if lam_w <= lim:
        return 1.0, "(G2-3)"
    return lim / lam_w, "(G2-4)"


def cv2(lam: float, E: float, Fy: float, kv: float) -> Tuple[float, str]:
    """Web shear buckling coefficient, G2.2: (G2-9) 1.0 for h/tw <= 1.10 sqrt(kv E/Fy);
    (G2-10) 1.10 sqrt(kv E/Fy)/(h/tw) up to 1.37 sqrt(kv E/Fy); (G2-11) 1.51 kv E/((h/tw)^2 Fy)
    above."""
    k = math.sqrt(kv * E / Fy)
    if lam <= 1.10 * k:
        return 1.0, "(G2-9)"
    if lam <= 1.37 * k:
        return 1.10 * k / lam, "(G2-10)"
    return 1.51 * kv * E / (lam ** 2 * Fy), "(G2-11)"


class AISC360_22:
    """ANSI/AISC 360-22 LRFD member checks of doubly symmetric I-shaped members (step 3.4a:
    classification, tension D2(a), flexure F2, F3, F6 and shear G2.1, G6). No parameters: the
    resistance factors are fixed by the Specification."""

    name = "ANSI/AISC 360-22 (LRFD)"
    basis = "ASCE7"
    needs_torsion = True        # the framework gives the split of T (torsion.py)

    @staticmethod
    def parameters() -> Dict[str, object]:
        """Resistance factors in use (fixed by the Specification), for the design report."""
        return {"phi_t (D2(a))": PHI_T, "phi_c (E1)": PHI_C, "phi_b (F1)": PHI_B, "phi_v (G2.1(a))": PHI_V_ROLLED,
                "phi_v (G1, other cases)": PHI_V, "phi_T (H3)": PHI_TORSION, "second-order effects": SECOND_ORDER}

    # ----------------------------------------------------------------- stations
    @staticmethod
    def segments(d: FrameDesign) -> List[Tuple[float, float]]:
        """Unbraced segments for lateral-torsional buckling, as fractions of the member length:
        lateral braces at every l_ltb from end i (the last segment is shorter when 1 / l_ltb is
        not a whole number). l_ltb > 1: the frame is one part of a longer unbraced beam and is one
        segment here; its Lb is l_ltb x L (``_ltb_strengths``)."""
        out, a = [], 0.0
        while a < 1.0 - 1e-9:
            b = min(a + d.l_ltb, 1.0)
            out.append((a, b))
            a = b
        return out

    def station_fractions(self, d: FrameDesign) -> List[float]:
        """Stations needed for Cb (F1-1): the quarter points of every unbraced segment."""
        return [a + t * (b - a) for a, b in self.segments(d) for t in (0.0, *CB_SEGMENT_POINTS, 1.0)]

    def check_varying(self, md: MemberData, section) -> List[CheckResult]:
        """Stability of a member whose section varies along it, AISC Design Guide 25 (``aisc360_22_varying.py``)."""
        from .aisc360_22_varying import check_varying
        return check_varying(self, md, section)

    # -------------------------------------------------------------------- input
    @staticmethod
    def _inputs(md: MemberData):
        s, m = md.section, md.material
        if s.get("shape") != "I" or not s.get("dims"):
            return None
        Fy, E = m.get("fy"), m.get("E")
        if Fy is None or not Fy > 0.0:
            raise ValueError(f"Frame '{md.frame}': material '{m.get('name')}' has no yield strength "
                             "fy; AISC 360-22 checks need it")
        missing = [k for k in ("A", "I2", "Wel2", "Wel3", "Wpl2", "Wpl3", "J") if s.get(k) is None]
        if missing:
            raise ValueError(f"Frame '{md.frame}': section '{s.get('name')}' has no "
                             f"{', '.join(missing)}; AISC 360-22 checks need them")
        dd = s["dims"]
        try:
            g = IShape(dd["depth"], dd["flange_width"], dd["flange_thickness"], dd["web_thickness"],
                       dd.get("root_radius", 0.0) or 0.0)
        except KeyError as e:
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has no dimension "
                             f"{e.args[0]}") from None
        if not (g.d > 2 * g.tf > 0.0 and g.bf > g.tw > 0.0 and g.h > 0.0):
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has inconsistent "
                             f"dimensions {dd}")
        return g, float(Fy), float(E)

    # ------------------------------------------------------------------- checks
    def check_member(self, md: MemberData) -> List[CheckResult]:
        inp = self._inputs(md)
        if inp is None:
            return [CheckResult.not_supported(
                "section", "AISC 360-22 B4",
                f"section shape {md.section.get('shape')!r} is not supported by the AISC 360-22 "
                "checks (only doubly symmetric I-shapes with their dimensions, shape 'I')")]
        g, Fy, E = inp
        s, d = md.section, md.design
        if md.section_only:         # F2.1 only; "member stability" reports that F2.2 is not checked
            d = replace(d, ltb_restrained=True)
            md = replace(md, design=d)
        A, Iy, Sx, Zx, Sy, Zy, J = (s[k] for k in ("A", "I2", "Wel3", "Wpl3", "Wel2", "Wpl2", "J"))
        L = md.length
        fc = classify_flexure(g, E, Fy)
        common = {"Fy": Fy, "E": E}

        # strengths that do not depend on the station
        Pn_t = Fy * A                                            # D2(a) (D2-1)
        Mp_x = Fy * Zx                                           # F2.1 (F2-1)
        Mp_y = min(Fy * Zy, 1.6 * Fy * Sy)                       # F6.1 (F6-1)
        ry = math.sqrt(Iy / A)
        if s.get("Iw") is not None:
            Cw, cw_note = s["Iw"], "Cw of the section"
        else:
            # F2.2 User Note: Cw = Iy ho^2 / 4 for doubly symmetric I-shapes with rectangular flanges
            Cw, cw_note = Iy * g.ho ** 2 / 4.0, "Cw = Iy ho^2/4 (F2.2 User Note)"
        rts = rts_f2(Iy, Cw, Sx)
        Lp = lp_f2(ry, E, Fy)
        Lr = lr_f2(rts, E, Fy, J, Sx, g.ho)

        # shear parallel to the web, G2.1
        Aw = g.d * g.tw                                          # G2.1: Aw = d tw
        if g.rolled and g.lam_w <= 2.24 * math.sqrt(E / Fy):
            phi_v2, Cv1, v2_eq = PHI_V_ROLLED, 1.0, "G2.1(a), Cv1 = 1.0 (G2-2)"
        else:
            Cv1, eq = cv1_web(g.lam_w, E, Fy)
            phi_v2, v2_eq = PHI_V, f"G2.1(b) {eq}, kv = {KV_UNSTIFFENED} (no transverse stiffeners)"
        Vn2 = 0.6 * Fy * Aw * Cv1                                # (G2-1)
        # shear parallel to the flanges, G6 (two flanges), Cv2 from G2.2 with h/tw = bf/(2 tf)
        Cv2, cv2_eq = cv2(g.lam_f, E, Fy, KV_FLANGE)
        Vn3 = 2.0 * 0.6 * Fy * g.bf * g.tf * Cv2                 # (G6-1) for each flange

        # major axis flexure: yielding / flange local buckling (independent of Lb)
        mx_note: Optional[str] = None       # reason when not supported
        if fc.web != "compact":
            mx_note = (f"web {fc.web} in flexure (h/tw = {g.lam_w:.1f} > lambda_pw = "
                       f"{fc.lam_pw:.1f}, Table B4.1b Case 15): AISC 360-22 F4/F5 are not supported")
        elif fc.flange == "slender":
            mx_note = (f"slender flange (bf/2tf = {g.lam_f:.2f} > lambda_rf = {fc.lam_rf:.2f}): "
                       "F3.2(b) (F3-2) is not supported")
        elif fc.flange == "noncompact" and not g.rolled:
            mx_note = ("noncompact flange of a welded shape: lambda_rf of Table B4.1b Case 11 needs "
                       "kc and FL, not supported")
        if mx_note is None and not d.ltb_restrained and d.k_ltb != 1.0:
            mx_note = (f"k_ltb = {d.k_ltb}: AISC 360-22 F2 has no effective length factor for "
                       "lateral-torsional buckling (Lb is the length between braces, l_ltb); "
                       "set k_ltb = 1")
        if mx_note is None and (md.cantilever or any(md.free_ends)) and d.Cb is None and not d.ltb_restrained and not md.section_only:
            mx_note = ("one end is free (cantilever): Cb of (F1-1) is for a length braced at both ends. Give Cb in Assign > Frame > Design Data, "
                       "with the height of the load taken into account, or mark the member as restrained")
        if fc.flange == "compact":
            Mn_x_local, local_eq = Mp_x, "F2.1 (F2-1) yielding"
        else:
            # F3.2(a) (F3-1): compression flange local buckling, noncompact flanges
            Mn_x_local = Mp_x - (Mp_x - 0.7 * Fy * Sx) * (g.lam_f - fc.lam_pf) / (fc.lam_rf - fc.lam_pf)
            local_eq = "F3.2(a) (F3-1) flange local buckling"
        if md.section_only:
            from .aisc360_22_varying import mn_section
            from .varying_buckling import NotCovered
            try:
                Mn_x_local, local_eq = mn_section(g, Sx, Zx, E, Fy)
                mx_note, mx_clause = None, f"AISC Design Guide 25 (2nd ed.) 5.4.2, 5.4.4: {local_eq}"
            except NotCovered as exc:
                mx_note = str(exc)

        # minor axis flexure, F6
        my_note: Optional[str] = None
        if fc.flange == "compact":
            Mn_y, my_eq = Mp_y, "F6.1 (F6-1) yielding"
        elif fc.flange == "noncompact" and g.rolled:
            # F6.2(b) (F6-2)
            Mn_y = Mp_y - (Mp_y - 0.7 * Fy * Sy) * (g.lam_f - fc.lam_pf) / (fc.lam_rf - fc.lam_pf)
            my_eq = "F6.2(b) (F6-2) flange local buckling"
        else:
            Mn_y, my_eq = Mp_y, ""
            my_note = (f"{fc.flange} flange of a {'rolled' if g.rolled else 'welded'} shape in minor "
                       "axis bending: F6.2(c) (F6-4) / Table B4.1b Case 11 not supported")

        T_ref = Fy / math.sqrt(3.0) * J / max(g.tf, g.tw)   # only to tell noise from a real torque

        best: Dict[str, CheckResult] = {}
        unsupported: Dict[str, CheckResult] = {}

        def keep(r: CheckResult):
            if r.ratio is None:
                unsupported.setdefault(r.name, r)
            elif r.name not in best or r.ratio > best[r.name].ratio:
                best[r.name] = r

        # lateral-torsional buckling per combination and unbraced segment
        ltb = self._ltb_strengths(md, d, L, Mp_x, Fy, Sx, E, Lp, Lr, rts, J, g.ho, Iy)

        for st in md.stations:
            P, V2, V3, M2, M3 = (st[k] for k in ("P", "V2", "V3", "M2", "M3"))
            kw = {"combination": st.combination, "station": st.x}
            N = 0.0 if abs(P) <= ZERO * Pn_t else P
            Mx = 0.0 if abs(M3) <= ZERO * Mp_x else abs(M3)
            My = 0.0 if abs(M2) <= ZERO * Mp_y else abs(M2)
            if N > 0.0:
                keep(CheckResult("tension", "D2(a) (D2-1), gross section; tensile rupture D2(b) "
                                 "not checked (no net area data)", N / (PHI_T * Pn_t), N,
                                 PHI_T * Pn_t, dict(common, A=A, phi_t=PHI_T, Pn=Pn_t,
                                                    note=SECOND_ORDER), quantity="force", **kw))
            keep(CheckResult("shear V2", v2_eq, abs(V2) / (phi_v2 * Vn2), abs(V2), phi_v2 * Vn2,
                             dict(common, Aw=Aw, Cv1=Cv1, phi_v=phi_v2, Vn=Vn2,
                                  **{"h/tw": g.lam_w}), quantity="force", **kw))
            keep(CheckResult("shear V3", f"G6 (G6-1), Cv2 G2.2 {cv2_eq}, kv = {KV_FLANGE}",
                             abs(V3) / (PHI_V * Vn3), abs(V3), PHI_V * Vn3,
                             dict(common, Cv2=Cv2, phi_v=PHI_V, Vn=Vn3, **{"bf/2tf": g.lam_f}),
                             quantity="force", **kw))
            # major axis flexure
            if mx_note is not None:
                if Mx > 0.0:
                    keep(CheckResult.not_supported("bending M3", "AISC 360-22 F", mx_note, **kw))
            else:
                Mn_l, l_eq, l_vals = ltb(st)
                if Mn_l < Mn_x_local:
                    Mn, eq = Mn_l, l_eq
                else:
                    Mn, eq = Mn_x_local, local_eq
                keep(CheckResult("bending M3", mx_clause if md.section_only else f"F{'2' if fc.flange == 'compact' else '3'}: {eq}",
                                 Mx / (PHI_B * Mn), Mx, PHI_B * Mn,
                                 dict(common, **fc.values(), Mp=Mp_x, Sx=Sx, Zx=Zx, phi_b=PHI_B,
                                      Mn=Mn, Mn_local=Mn_x_local, **l_vals, Lp=Lp, Lr=Lr, rts=rts,
                                      ho=g.ho, Cw_source=cw_note, note=SECOND_ORDER),
                                 quantity="moment", **kw))
            # minor axis flexure
            if my_note is not None:
                if My > 0.0:
                    keep(CheckResult.not_supported("bending M2", "AISC 360-22 F6", my_note, **kw))
            else:
                keep(CheckResult("bending M2", my_eq, My / (PHI_B * Mn_y), My, PHI_B * Mn_y,
                                 dict(common, **fc.values(), Mp=Mp_y, Sy=Sy, Zy=Zy, phi_b=PHI_B,
                                      Mn=Mn_y, note=SECOND_ORDER), quantity="moment", **kw))

        comp = None
        if not md.section_only:             # else compression and combined forces are in "member stability"
            comp = self._compression(md, g, Fy, E, Pn_t, keep)
            self._interaction(md, comp, Pn_t, Mp_x, Mp_y, mx_note, my_note, Mn_x_local, local_eq,
                              Mn_y, ltb, keep)
        self._torsion(md, g, Fy, E, comp, Pn_t, 1e-6 * T_ref, mx_note, my_note, Mn_x_local, Mn_y, ltb, keep)

        order = ["section", "torsion", "tension", "compression", "shear V2", "shear V3",
                 "bending M3", "bending M2", "axial + bending", "bending + torsion"]
        out: List[CheckResult] = []
        for name in order:
            if name in unsupported:
                out.append(unsupported[name])
            elif name in best:
                out.append(best[name])
        return out

    # ---------------------------------------------------------------- helpers
    def compression_strength(self, md: MemberData, g: IShape, Fy: float, E: float):
        """Nominal compressive strength Pn (N) and the values of the calculation, or a reason
        string when it is not supported. Chapter E for doubly symmetric I-shapes."""
        s, d, L = md.section, md.design, md.length
        G = md.material.get("G")
        if G is None or not G > 0.0:
            raise ValueError(f"Frame '{md.frame}': material '{md.material.get('name')}' has no "
                             "shear modulus G; AISC 360-22 E4 needs it")
        A, Ix, Iy, J = s["A"], s["I3"], s["I2"], s["J"]
        Cw = s["Iw"] if s.get("Iw") is not None else Iy * g.ho ** 2 / 4.0   # E4 User Note
        rx, ry = math.sqrt(Ix / A), math.sqrt(Iy / A)
        Lcx = d.k_major * d.l_major * L
        Lcy = d.k_minor * d.l_minor * L
        Lcz = d.k_ltb * d.l_ltb * L
        cc = classify_compression(g, E, Fy)
        modes = [("flexural buckling x-x, E3 (E3-4)", fe_flexural(E, Lcx, rx)),
                 ("flexural buckling y-y, E3 (E3-4)", fe_flexural(E, Lcy, ry)),
                 ("torsional buckling, E4 (E4-2)", fe_torsional(E, G, Cw, J, Ix, Iy, Lcz))]
        mode, Fe = min(modes, key=lambda m: m[1])
        Fn, eq = fn_compression(Fy, Fe)
        vals: Dict[str, object] = {"Fy": Fy, "E": E, "G": G, "A": A, "Lcx": Lcx, "Lcy": Lcy,
                                   "Lcz": Lcz, "Lcx/rx": Lcx / rx, "Lcy/ry": Lcy / ry,
                                   "Fe_x": modes[0][1], "Fe_y": modes[1][1], "Fe_z": modes[2][1],
                                   "Fe": Fe, "Fn": Fn, "phi_c": PHI_C, **cc.values(),
                                   "governing mode": mode, "note": SECOND_ORDER}
        if max(Lcx / rx, Lcy / ry) > 200.0:
            vals["slenderness"] = "Lc/r > 200, above the recommendation of the E2 User Note"
        clause = f"{mode}; Fn {eq}; Pn = Fn Ag (E3-1)"
        if cc.flange_slender or cc.web_slender:
            # E7.1(a): a slender element is fully effective when lambda <= lambda_r sqrt(Fy/Fn)
            lim = math.sqrt(Fy / Fn)
            for slender, lam, lr, part in ((cc.flange_slender, cc.lam_f, cc.lam_rf, "flange"),
                                           (cc.web_slender, cc.lam_w, cc.lam_rw, "web")):
                if slender and lam > lr * lim:
                    return (f"slender {part} (Table B4.1a) not fully effective: lambda = {lam:.2f} > "
                            f"lambda_r sqrt(Fy/Fn) = {lr * lim:.2f}; effective widths E7.1(b) are "
                            "not supported"), vals
            clause = f"{mode}; Fn {eq}; slender elements fully effective, E7.1(a); Pn = Fn Ae " \
                     "(E7-1), Ae = Ag"
        return (Fn * A, clause), vals

    def _compression(self, md: MemberData, g: IShape, Fy: float, E: float, Pn_t: float, keep):
        """Compression check E for each combination: largest compression along the member."""
        worst: Dict[str, StationForces] = {}
        for st in md.stations:
            if st["P"] < -ZERO * Pn_t and (st.combination not in worst
                                           or st["P"] < worst[st.combination]["P"]):
                worst[st.combination] = st
        if not worst:
            return None
        res, vals = self.compression_strength(md, g, Fy, E)
        for combo, st in worst.items():
            kw = {"combination": combo, "station": st.x, "member_check": True}
            if isinstance(res, str):
                keep(CheckResult.not_supported("compression", "AISC 360-22 E7", res, **kw))
                continue
            Pn, clause = res
            Pu = -st["P"]
            keep(CheckResult("compression", clause, Pu / (PHI_C * Pn), Pu, PHI_C * Pn,
                             dict(vals, Pn=Pn), quantity="force", **kw))
        return res

    def _interaction(self, md, comp, Pn_t, Mp_x, Mp_y, mx_note, my_note, Mn_x_local, local_eq,
                     Mn_y, ltb, keep):
        """H1.1 (H1-1a), (H1-1b) for each combination with axial force and flexure, or with
        flexure about both axes and Pr = 0: Pr is the largest compression along the member (else
        the largest tension, else 0), Mrx and Mry the largest
        moments along the member, Mcx the smallest available flexural strength over the stations
        (with the H1.2 increase of Cb under tension), Pc = phi_c Pn (Chapter E) or phi_t Pn
        (D2(a))."""
        by_combo: Dict[str, List[StationForces]] = {}
        for st in md.stations:
            by_combo.setdefault(st.combination, []).append(st)
        for combo, sts in by_combo.items():
            pmin = min(st["P"] for st in sts)
            pmax = max(st["P"] for st in sts)
            compression = pmin < -ZERO * Pn_t
            axial = compression or pmax > ZERO * Pn_t
            Mrx = max(abs(st["M3"]) for st in sts)
            Mry = max(abs(st["M2"]) for st in sts)
            Mrx = 0.0 if Mrx <= ZERO * Mp_x else Mrx
            Mry = 0.0 if Mry <= ZERO * Mp_y else Mry
            if (Mrx == 0.0 or Mry == 0.0) if not axial else (Mrx == 0.0 and Mry == 0.0):
                continue
            at = (min(sts, key=lambda st: st["P"]) if compression
                  else max(sts, key=lambda st: st["P"]) if axial
                  else max(sts, key=lambda st: abs(st["M3"])))
            kw = {"combination": combo, "station": at.x, "member_check": True}
            name, clause = "axial + bending", "AISC 360-22 H1.1"
            reasons = []
            if compression and (comp is None or isinstance(comp, str)):
                reasons.append("the compression strength is not supported")
            if Mrx > 0.0 and mx_note is not None:
                reasons.append("major axis flexure is not supported")
            if Mry > 0.0 and my_note is not None:
                reasons.append("minor axis flexure is not supported")
            if reasons:
                keep(CheckResult.not_supported(name, clause, "; ".join(reasons), **kw))
                continue
            if compression:
                Pr, Pc, pc_note = -pmin, PHI_C * comp[0], "phi_c Pn (Chapter E)"
            else:
                Pr, Pc, pc_note = pmax if axial else 0.0, PHI_T * Pn_t, "phi_t Pn (D2(a))"
            tension = 0.0 if compression else Pr
            Mcx, mcx_eq, mcx_vals = None, "", {}
            if Mrx > 0.0:
                for st in sts:
                    Mn_l, l_eq, l_vals = ltb(st, tension)
                    Mn, eq = (Mn_l, l_eq) if Mn_l < Mn_x_local else (Mn_x_local, local_eq)
                    if Mcx is None or PHI_B * Mn < Mcx:
                        Mcx, mcx_eq, mcx_vals = PHI_B * Mn, eq, l_vals
            Mcy = PHI_B * Mn_y
            mx = Mrx / Mcx if Mrx > 0.0 else 0.0
            my = Mry / Mcy if Mry > 0.0 else 0.0
            ratio_p = Pr / Pc
            if ratio_p >= 0.2:
                r, eq = ratio_p + 8.0 / 9.0 * (mx + my), "(H1-1a)"      # H1.1(a)
            else:
                r, eq = ratio_p / 2.0 + (mx + my), "(H1-1b)"           # H1.1(b)
            vals = {"Pr": Pr, "Pc": Pc, "Pc_source": pc_note, "Pr/Pc": ratio_p, "Mrx": Mrx,
                    "Mry": Mry, "Mcx": Mcx if Mcx is not None else 0.0, "Mcx_limit_state": mcx_eq,
                    **{f"Mcx {k}": v for k, v in mcx_vals.items()}, "Mcy": Mcy,
                    "note": "Pr, Mrx, Mry: largest values along the member (safe side); "
                            + SECOND_ORDER}
            load = ("compression and flexure" if compression else "tension and flexure" if axial
                    else "flexure about both axes, Pr = 0")
            keep(CheckResult(name, f"H1.1 {eq}, {load}", r, None, None, vals, **kw))

    def _ltb_strengths(self, md: MemberData, d: FrameDesign, L: float, Mp: float, Fy: float,
                       Sx: float, E: float, Lp: float, Lr: float, rts: float, J: float, ho: float,
                       Iy: float):
        """Return a function (station, tension) -> (Mn for lateral-torsional buckling, equation,
        values) of the unbraced segment that holds the station, for the station's combination.
        tension > 0: required axial tension Pr acting with the flexure; Cb is then multiplied by
        sqrt(1 + alpha Pr / Pey), H1.2, with alpha = 1.0 (LRFD) and Pey = pi^2 E Iy / Lb^2 (H1-2)."""
        if d.ltb_restrained:
            def restrained(st, tension=0.0):
                return Mp, "F2.2: continuously braced (ltb_restrained), no lateral-torsional " \
                           "buckling", {"Lb": 0.0}
            return restrained
        segs = self.segments(d)
        part = d.l_ltb > 1.0 + PART_TOL
        cache: Dict[Tuple[str, int, float], Tuple[float, str, Dict[str, object]]] = {}

        def seg_of(x: float) -> int:
            for k, (a, b) in enumerate(segs):
                if x <= b * L * (1.0 + 1e-12) + 1e-9:
                    return k
            return len(segs) - 1

        def value(sts: List[StationForces], k: int, tension: float):
            a, b = segs[k]
            x0, x1 = a * L, b * L
            # l_ltb > 1: the unbraced length is longer than this frame
            Lb = max(x1 - x0, d.l_ltb * L) if part else x1 - x0
            tol = 1e-6 * L
            inside = [st for st in sts if x0 - tol <= st.x <= x1 + tol]
            m_max = max(abs(st["M3"]) for st in inside)
            if d.Cb is not None:
                Cb, cb_note = d.Cb, "given in the design data"
            elif part:
                # (F1-1) needs the diagram of the whole unbraced length, which this frame does not
                # have. 1.0 is the smallest value (F1-1) can give (MA = MB = MC = Mmax).
                Cb, cb_note = 1.0, ("1.0: the unbraced length is longer than this frame (safe side); "
                                    "give Cb of the whole beam in the design data")
            elif m_max == 0.0:
                Cb, cb_note = 1.0, "no moment in the segment"
            else:
                ms = []
                for t in CB_SEGMENT_POINTS:
                    x = x0 + t * Lb
                    near = [st for st in inside if abs(st.x - x) <= tol]
                    ms.append(abs(near[0]["M3"]) if near else None)
                if None in ms:
                    Cb, cb_note = 1.0, "1.0: no station at the segment quarter points (safe side)"
                else:
                    Cb, cb_note = cb_factor(m_max, *ms), "(F1-1)"
            vals: Dict[str, object] = {"Lb": Lb, "Cb": Cb, "Cb_source": cb_note}
            if tension > 0.0 and not part:       # part: tension along the other frames not known
                Pey = math.pi ** 2 * E * Iy / Lb ** 2                    # H1.2 (H1-2)
                Cb *= math.sqrt(1.0 + ALPHA_LRFD * tension / Pey)       # H1.2
                vals.update(Pey=Pey, Cb=Cb, Cb_source=f"{cb_note}, x sqrt(1 + alpha Pr/Pey) (H1.2)")
            Mn, eq = mn_ltb(Mp, Fy, Sx, E, Lb, Cb, Lp, Lr, rts, J, ho)
            return Mn, eq, vals

        by_combo: Dict[str, List[StationForces]] = {}
        for st in md.stations:
            by_combo.setdefault(st.combination, []).append(st)

        def ltb(st: StationForces, tension: float = 0.0):
            k = seg_of(st.x)
            key = (st.combination, k, tension)
            if key not in cache:
                cache[key] = value(by_combo[st.combination], k, tension)
            return cache[key]
        return ltb

    def _torsion(self, md, g: IShape, Fy, E, comp, Pn_t, T_noise, mx_note, my_note, Mn_x_local, Mn_y, ltb,
                 keep) -> None:
        """Torsion of I-shapes, H3.3, at every station of a combination with torque anywhere along the
        straight line of frames (a bimoment also acts beside the part with the torque).

        Stresses (AISC Design Examples v16.0, Example H.6, after AISC Design Guide 9 (4.1) to (4.6)),
        with ho = d - tf:

        - St Venant: Tt t / J in the flange and the web;
        - warping, one flange as a rectangle bf x tf with the shear Tw / ho and the moment B / ho:
          1.5 Tw / (ho bf tf) (= E Sw1 theta''' / tf) and 6 B / (ho tf bf^2) (= E Wno theta'');
        - V2: V2 Q / (Ix t), Qf = (bf - tw) / 2 tf ho / 2, Qw = bf tf ho / 2 + tw (d / 2 - tf)^2 / 2;
        - V3: 1.5 V3 / (2 bf tf) at the middle of the flanges;
        - P / A, Mx / Sx, (My + phi Mx) / Sy.

        Normal stress: fa / (phi Fn,a) + fbx / (phi Fn,x) + (fby + fw) / (phi Fn,y) <= 1, with
        fa from the largest compression along the member (else the tension at the station), Fn,a = Pn / A
        (Chapter E; Fy in tension), Fn,x = min(Fy, Mn / Sx) with Mn of F2 or F3, Fn,y = min(Fy, Mn / Sy)
        with Mn of F6. With Fn = Fy for all of them this is (H3-7)."""
        s, tor = md.section, md.torsion
        A, Ix, Sx, Sy, J = (s[k] for k in ("A", "I3", "Wel3", "Wel2", "J"))
        shear, normal = "torsion", "bending + torsion"
        Qf = (g.bf - g.tw) / 2.0 * g.tf * g.ho / 2.0
        Qw = g.bf * g.tf * g.ho / 2.0 + g.tw * (g.d / 2.0 - g.tf) ** 2 / 2.0
        Cv_f, _ = cv2(g.lam_f, E, Fy, KV_FLANGE)
        Cv_w, _ = cv2(g.lam_w, E, Fy, KV_UNSTIFFENED)
        T_line = dict(tor.T_max) if tor is not None else {}
        p_min: Dict[str, float] = {}
        for st in md.stations:
            c = st.combination
            T_line[c] = max(T_line.get(c, 0.0), abs(st["T"]))
            p_min[c] = min(p_min.get(c, 0.0), st["P"])
        for st in md.stations:
            combo = st.combination
            if T_line[combo] <= T_noise:
                continue
            kw = {"combination": combo, "station": st.x}
            if tor is None or tor.problem:
                why = tor.problem if tor is not None else ("the split into St Venant and warping torsion is not "
                                                           "available")
                keep(CheckResult.not_supported(shear, "AISC 360-22 H3.3", f"torsion (T != 0): {why}", **kw))
                continue
            t = tor.stations[(combo, st.x)]
            common = {"Fy": Fy, "E": E, "phi_T": PHI_TORSION, "T": abs(st["T"]), "Tt": t.Tt, "Tw": t.Tw,
                      "B": t.B, "phi": t.phi, "warping": tor.ends}

            V2, V3 = abs(st["V2"]), abs(st["V3"])
            flange = (t.Tt * g.tf / J, 1.5 * t.Tw / (g.ho * g.bf * g.tf), V2 * Qf / (Ix * g.tf),
                      1.5 * V3 / (2.0 * g.bf * g.tf))
            web = (t.Tt * g.tw / J, 0.0, V2 * Qw / (Ix * g.tw), 0.0)
            for part, f, Cv in (("flange", flange, Cv_f), ("web", web, Cv_w)):
                Fnv = PHI_TORSION * 0.6 * Fy * Cv
                eq = "0.6 Fy (H3-8)" if Cv == 1.0 else "shear buckling (H3-9), Fcr = 0.6 Fy Cv2 (G2.2)"
                keep(CheckResult(
                    shear, f"H3.3, shear stress in the {part}, {eq}; split of T by elastic theory",
                    sum(f) / Fnv, sum(f), Fnv,
                    dict(common, Cv2=Cv, **{"tau St Venant": f[0], "tau warping": f[1], "tau V2": f[2],
                                            "tau V3": f[3]}), **kw))

            Mx = 0.0 if abs(st["M3"]) <= ZERO * Fy * Sx else abs(st["M3"])
            compression = p_min[combo] < -ZERO * Pn_t
            reasons = []
            if compression and (comp is None or isinstance(comp, str)):
                reasons.append("the compression strength is not supported")
            if Mx > 0.0 and mx_note is not None:
                reasons.append(f"major axis flexure is not supported: {mx_note}")
            if my_note is not None:
                reasons.append(f"flange bending is not supported: {my_note}")
            if reasons:
                keep(CheckResult.not_supported(normal, "AISC 360-22 H3.3", "; ".join(reasons), **kw))
                continue
            if compression:
                fa, Fna = -p_min[combo] / A, comp[0] / A
            else:
                fa, Fna = max(st["P"], 0.0) / A, Fy
            Fnx = min(Fy, min(ltb(st)[0], Mn_x_local) / Sx) if Mx > 0.0 else Fy
            Fny = min(Fy, Mn_y / Sy)
            fbx = Mx / Sx
            fby = (abs(st["M2"]) + t.phi * Mx) / Sy
            fw = 6.0 * t.B / (g.ho * g.tf * g.bf ** 2)
            ratio = (fa / Fna + fbx / Fnx + (fby + fw) / Fny) / PHI_TORSION
            clause = "H3.3, normal stress at the flange edge, "
            clause += "Fy (H3-7)" if min(Fna, Fnx, Fny) == Fy else "Fy (H3-7) and buckling (H3-9)"
            if fa > ZERO * Fy:
                clause += "; each stress over its own strength, a sum that AISC does not print for axial force"
            keep(CheckResult(
                normal, clause, ratio, None, None,
                dict(common, fa=fa, fbx=fbx, fby=fby, fw=fw, **{"Fn axial": Fna, "Fn major": Fnx,
                     "Fn minor and warping": Fny}, note=SECOND_ORDER), member_check=compression, **kw))
