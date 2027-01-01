"""Steel member checks to TCVN 5575:2024 "Design of steel structures" (roadmap steps 13.1c to 13.1e).

The standard follows SP 16.13330.2017 and has its own formulas; nothing here comes from Eurocode 3.
Scope: doubly symmetric I and H sections (``Section.shape == "I"``), one steel, fy <= 440 MPa.

Strength, elastic (members of class 1; classes 2 and 3 need transverse stiffeners in the plastic
zones, 8.5.9, which the model does not know; decision of the user, 2026-12-24):

- axial force 7.1.1.1 (4), gross section (the model has no holes);
- bending 8.2.1 (40), (42); axial force with bending 9.1.1 (105);
- shear 8.2.1 (41); web under bending and shear 8.2.1 (43a), at the edge of the web.

Stability of the member:

- compression 7.1.2.1 (6) to (8), Table 7;
- beams 8.4.1 (68), (69) with phi_b of Annex F: (F.1) to (F.5) and Table F.1;
- compression with bending 9.2: in the plane of the moment (108) with Tables D.2, D.3; out of the plane
  (110) with (111) to (113), Table 22 and c_max (D.1); about the minor axis (108); about both axes
  (115), (116). The moment is the largest one along the member (9.2.3, columns of frames); the
  reductions for pinned members (Tables 21, D.5) are left out, on the safe side;
- slenderness 10.4.1, Tables 33 and 34.

Local stability of web and flange: 7.3.2, 7.3.8, 8.5.1, 8.5.9, 8.5.18, 9.4.2, 9.4.7. The ratio is slenderness /
limit. A web above its limit, or one that needs stiffeners, is "not supported": the reduced section of
7.3.5 and stiffened webs are not covered.

Choices on the safe side where the standard leaves one or the data are missing:

- c of (111) to (113) has no lower limit; the sentence "if c < 0.3 take c = 0.3" of 9.2.5 would raise the
  resistance;
- the load acts on the top flange (+2 side) unless the design data say otherwise (``ltb_load_flange``);
- in the plane of bending phi_e of Table D.3 at slenderness 0.5 is used below 0.5;
- fyd of the whole section is that of the thicker part.

"Not supported" with the reason: torsion, fy > 440 MPa, a moment diagram outside Table F.1 (unless the user gives psi),
values outside Table D.3, other shapes. Not checked at all: local stress under concentrated loads (8.2.2;
transverse stiffeners are assumed there, 8.5.9), fatigue, crane girders, connections.

Conventions: axis 3 is x-x of the standard (major), axis 2 is y-y. P > 0 is tension. Units N, mm, MPa.
A section with a root radius is rolled, without one welded with continuous welds on both sides of the web.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .ec3 import IGeometry
from .framework import MemberData, StationForces
from .results import CheckResult
from .steel_grades import GAMMA_M_FOREIGN, part_strength, steel_grade

ZERO = 1e-9             # share of the elastic resistance below which a force is numerical noise
FY_MAX = 440.0          # 7.1.1.1, 9.1.1
STD = "TCVN 5575:2024"

NAMES = ("section", "torsion", "tension", "compression", "shear V2", "shear V3", "bending M3", "bending M2",
         "axial + bending", "web bending + shear", "flange slenderness", "web slenderness",
         "flexural buckling major", "flexural buckling minor", "lateral-torsional buckling",
         "buckling in plane", "buckling out of plane", "buckling about both axes", "member slenderness")
MEMBER_CHECKS = NAMES[12:]


# ------------------------------------------------------------------ compression, 7.1.2.1
TABLE_7 = {"a": (0.03, 0.06, 3.8), "b": (0.04, 0.09, 4.4), "c": (0.04, 0.14, 5.8)}     # alpha, beta, limit of the cap


def phi_compression(lam: float, kind: str) -> float:
    """Stability factor in axial compression, TCVN 5575:2024 7.1.2.1 (7), (8), Table 7.
    lam: conventional slenderness (L / i) sqrt(fyd / E); kind: section type a, b or c."""
    alpha, beta, cap = TABLE_7[kind]
    if lam < 0.6 and kind != "c":
        return 1.0
    if lam <= 0.0:
        return 1.0
    d = 9.87 * (1.0 - alpha + beta * lam) + lam ** 2                                    # (8)
    phi = 0.5 * (d - math.sqrt(d ** 2 - 39.48 * lam ** 2)) / lam ** 2                   # (7)
    if lam >= cap:                      # at the limit itself Table D.1 prints the capped value
        phi = min(phi, 7.6 / lam ** 2)
    return min(phi, 1.0)


def section_types(g: IGeometry) -> Tuple[str, str]:
    """Section types for buckling about the major and the minor axis of an I-section, Table 7; rolled sections
    deeper than 500 mm are type a in the plane of the web (NOTE 1)."""
    return ("a" if g.rolled and g.h > 500.0 else "b"), "c"


# ------------------------------------------------------------------ beams, Annex F
def torsion_constant(g: IGeometry) -> float:
    """It = (k / 3) sum(b t^3), k = 1.29 for doubly symmetric I-sections, D.6.1."""
    return 1.29 / 3.0 * (2.0 * g.b * g.tf ** 3 + g.hw * g.tw ** 3)


def alpha_ltb(g: IGeometry, Iy: float, Lef: float, restrained: bool) -> float:
    """Parameter alpha of F.3. restrained: the compression flange has restraints within the span.
    Rolled (F.4): alpha = k It / Iy (Lef / h)^2, k = 1.0, or 1.54 when restrained.
    Welded (F.5): alpha = k (Lef tf / (hm bf))^2 (1 + 0.5 hm tw^3 / (bf tf^3)), k = 4, or 8 when
    restrained; hm = h without and h - tf with restraints."""
    if g.rolled:
        return (1.54 if restrained else 1.0) * torsion_constant(g) / Iy * (Lef / g.h) ** 2
    hm = g.h - g.tf if restrained else g.h
    return (8.0 if restrained else 4.0) * (Lef * g.tf / (hm * g.b)) ** 2 * (
        1.0 + 0.5 * hm * g.tw ** 3 / (g.b * g.tf ** 3))


ALPHA_MAX = 400.0       # end of Table F.1; psi grows with alpha, so a larger alpha is taken as 400


def psi_loaded(alpha: float, c1: float, c2: float, top: bool) -> float:
    """Table F.1, no restraint, loads between the supports: psi = C1 (sqrt(0.95 alpha + 6.09 C2^2 + 5.78)
    -/+ 2.47 C2), minus for loads on the top flange (NOTE 1)."""
    a = min(alpha, ALPHA_MAX)
    return c1 * (math.sqrt(0.95 * a + 6.09 * c2 ** 2 + 5.78) + (-2.47 if top else 2.47) * c2)


def psi_end_moments(alpha: float, c1: float) -> float:
    """Table F.1, no restraint, end moments only: psi = C1 sqrt(0.95 alpha + 5.78)."""
    return c1 * math.sqrt(0.95 * min(alpha, ALPHA_MAX) + 5.78)


def psi_restrained(alpha: float) -> float:
    """psi_1, Table F.1 row 2: two or more restraints that divide the span into equal parts, any load."""
    a = min(alpha, ALPHA_MAX)
    return 2.25 + 0.07 * a if a <= 40.0 else 3.6 + 0.04 * a - 3.5e-5 * a ** 2


def phi_bending(g: IGeometry, Ix: float, Iy: float, Lef: float, psi: float, E: float, fyd: float
                ) -> Tuple[float, float]:
    """phi_b and phi_1 of F.2: phi_1 = psi Iy / Ix (h / Lef)^2 E / fyd (F.3), h = full depth of a rolled section,
    distance of the flange axes of a welded one; phi_b = phi_1 up to 0.85 (F.1), above it
    0.68 + 0.21 phi_1 <= 1 (F.2)."""
    h = g.h if g.rolled else g.h - g.tf
    phi1 = psi * Iy / Ix * (h / Lef) ** 2 * E / fyd
    return (phi1 if phi1 <= 0.85 else min(0.68 + 0.21 * phi1, 1.0)), phi1


@dataclass(frozen=True)
class DiagramRow:
    """A row of Table F.1 with loads between the supports: moment diagram over the span, largest value 1."""

    label: str
    c1: float
    c2: float
    shape: Callable[[np.ndarray], np.ndarray]


TABLE_F1 = (
    DiagramRow("point load at midspan", 1.37, 0.55, lambda x: 1.0 - np.abs(2.0 * x - 1.0)),
    DiagramRow("point load at L/4", 1.49, 0.41, lambda x: np.minimum(4.0 * x, (1.0 - x) / 0.75)),
    DiagramRow("point load at L/4", 1.49, 0.41, lambda x: np.minimum(4.0 * (1.0 - x), x / 0.75)),
    DiagramRow("point loads at the third points", 1.10, 0.50,
               lambda x: np.minimum(np.minimum(3.0 * x, 3.0 * (1.0 - x)), 1.0)),
    DiagramRow("point load at midspan, end moments", 1.73, 1.40, lambda x: 1.0 - 2.0 * np.abs(2.0 * x - 1.0)),
    DiagramRow("uniform load", 1.13, 0.46, lambda x: 4.0 * x * (1.0 - x)),
    DiagramRow("uniform load, end moments", 1.25, 1.01, lambda x: 8.0 * x * (1.0 - x) - 1.0),
)
SHAPE_TOL = 1e-3


def diagram_row(x: np.ndarray, m: np.ndarray, rows: Sequence[DiagramRow] = TABLE_F1) -> Optional[DiagramRow]:
    """Row for a moment diagram m(x) with x = 0..1 and largest value 1 (F.3): the row of the nearest shape
    in which the diagram can be inscribed; None if there is none."""
    best, area = None, math.inf
    for row in rows:
        over = row.shape(x) - m
        if over.min() >= -SHAPE_TOL:
            a = float(np.trapezoid(over, x))
            if a < area - 1e-9:
                best, area = row, a
    return best


# ------------------------------------------------------------------ compression with bending, Annex D
def eta_strong(ratio: float, m: float, lam: float) -> float:
    """Shape factor eta of Table D.2, type 5: I-section, moment in the plane of the web.
    ratio = Af / Aw (one flange to the web), linear between the rows; 0.25 is used below 0.25 (safe side)."""
    m = min(max(m, 0.1), 20.0)
    if lam > 5.0:
        rows = (1.20, 1.25, 1.30)
    elif m > 5.0:
        rows = (1.20, 1.25, 1.4 - 0.02 * lam)
    else:
        rows = ((1.45 - 0.05 * m) - 0.01 * (5.0 - m) * lam, (1.75 - 0.1 * m) - 0.02 * (5.0 - m) * lam,
                (1.90 - 0.1 * m) - 0.02 * (6.0 - m) * lam)
    # (np.interp keeps the end values outside 0.25 .. 1.0; the table has ">= 1.00")
    return float(np.interp(ratio, (0.25, 0.50, 1.00), rows))


def eta_weak(ratio: float, m: float, lam: float) -> float:
    """Shape factor eta of Table D.2, type 8: I-section, moment in the plane of the flanges.
    ratio = web area / area of both flanges (Af and Aw of the drawing), linear between the rows; 1.0 at ratio 0
    (type 1, solid rectangle)."""
    m = max(m, 0.1)
    if lam > 5.0 or m > 5.0:
        return 1.0
    rows = (1.0, (0.75 + 0.05 * m) + 0.01 * (5.0 - m) * lam, (0.5 + 0.1 * m) + 0.02 * (5.0 - m) * lam,
            (0.25 + 0.15 * m) + 0.03 * (5.0 - m) * lam)
    return float(np.interp(ratio, (0.0, 0.25, 0.50, 1.00), rows))


D3_M = (0.1, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 8.0, 9.0,
        10.0, 12.0, 14.0, 17.0, 20.0)
D3_LAM = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 8.0, 9.0)
# Table D.3, phi_e in 1/1000; rows: slenderness, columns: m_ef. The table has no values at the end of the last rows.
D3 = (
    (967, 922, 850, 782, 722, 669, 620, 577, 538, 469, 417, 370, 337, 307, 280, 260, 237, 222, 210, 183, 164, 150, 125, 106, 90, 77),
    (925, 854, 778, 711, 653, 600, 563, 520, 484, 427, 382, 341, 307, 283, 259, 240, 225, 209, 196, 175, 157, 142, 121, 103, 86, 74),
    (875, 804, 716, 647, 593, 548, 507, 470, 439, 388, 347, 312, 283, 262, 240, 223, 207, 195, 182, 163, 148, 134, 114, 99, 82, 70),
    (813, 742, 653, 587, 536, 496, 457, 425, 397, 352, 315, 286, 260, 240, 222, 206, 193, 182, 170, 153, 138, 125, 107, 94, 79, 67),
    (742, 672, 587, 526, 480, 442, 410, 383, 357, 317, 287, 262, 238, 220, 204, 190, 178, 168, 158, 144, 130, 118, 101, 90, 76, 65),
    (667, 597, 520, 465, 425, 395, 365, 342, 320, 287, 260, 238, 217, 202, 187, 175, 166, 156, 147, 135, 123, 112, 97, 86, 73, 63),
    (587, 522, 455, 408, 375, 350, 325, 303, 287, 258, 233, 216, 198, 183, 172, 162, 153, 145, 137, 125, 115, 106, 92, 82, 69, 60),
    (505, 447, 394, 356, 330, 309, 289, 270, 256, 232, 212, 197, 181, 168, 158, 149, 140, 135, 127, 118, 108, 98, 88, 78, 66, 57),
    (418, 382, 342, 310, 288, 272, 257, 242, 229, 208, 192, 178, 165, 155, 146, 137, 130, 125, 118, 110, 101, 93, 83, 75, 64, 55),
    (354, 326, 295, 273, 253, 239, 225, 215, 205, 188, 175, 162, 150, 143, 135, 126, 120, 117, 111, 103, 95, 88, 79, 72, 62, 53),
    (302, 280, 256, 240, 224, 212, 200, 192, 184, 170, 158, 148, 138, 132, 124, 117, 112, 108, 104, 95, 89, 84, 75, 69, 60, 51),
    (258, 244, 223, 210, 198, 190, 178, 172, 166, 153, 145, 137, 128, 120, 115, 109, 104, 100),
    (223, 213, 196, 185, 176, 170, 160, 155, 149, 140, 132, 125, 117, 112, 106, 101, 97, 94),
    (194, 186, 173, 163, 157, 152, 145, 141, 136, 127, 121, 115, 108, 102, 98, 94, 91, 87),
    (152, 146, 138, 133, 128, 121, 117, 115, 113, 106, 100, 95, 91, 87, 83, 81, 78, 76),
    (122, 117, 112, 107, 103, 100, 98, 96, 93),
)


def phi_eccentric(lam: float, mef: float) -> Optional[float]:
    """phi_e of Table D.3, linear in slenderness and m_ef; None outside the table. Below slenderness 0.5 and
    m_ef 0.1 the first row and column are used (safe side)."""
    lam, mef = max(lam, D3_LAM[0]), max(mef, D3_M[0])
    if lam > D3_LAM[-1] or mef > D3_M[-1]:
        return None
    i = min(int(np.searchsorted(D3_LAM, lam, side="right")) - 1, len(D3_LAM) - 2)
    j = min(int(np.searchsorted(D3_M, mef, side="right")) - 1, len(D3_M) - 2)
    t = (lam - D3_LAM[i]) / (D3_LAM[i + 1] - D3_LAM[i])
    u = (mef - D3_M[j]) / (D3_M[j + 1] - D3_M[j])
    total = 0.0
    for di, dj, w in ((0, 0, (1 - t) * (1 - u)), (1, 0, t * (1 - u)), (0, 1, (1 - t) * u), (1, 1, t * u)):
        if w <= 1e-12:
            continue
        if j + dj >= len(D3[i + di]):
            return None
        total += w * D3[i + di][j + dj]
    return total / 1000.0


def c_max(g: IGeometry, A: float, Ix: float, Iy: float, lam_y: float, ex: float) -> float:
    """c_max of a doubly symmetric I-section, D.6.1 (D.1), (D.2) and Table D.6 type 1 (omega = 0.25, alpha = beta = 0):
    lam_y = Lef,y / iy; ex = Mx / N; h = distance of the flange axes (Table D.6)."""
    h = g.h - g.tf
    rho = (Ix + Iy) / (A * h ** 2)
    mu = 8.0 * 0.25 + 0.156 * torsion_constant(g) * lam_y ** 2 / (A * h ** 2)
    delta = 4.0 * rho / mu
    return 2.0 / (1.0 + delta + math.sqrt((1.0 - delta) ** 2 + 16.0 / mu * (ex / h) ** 2))


def c_out_of_plane(mx: float, lam_y: float, phi_y: float, phi_b: float) -> float:
    """Factor c of (110) before the limit c_max: 9.2.5 (111), (112), (113) with Table 22, types 1 and 2.
    lam_y: conventional slenderness about the minor axis; phi_b as for a beam with two or more restraints."""
    beta = 1.0 if lam_y <= 3.14 else math.sqrt(phi_compression(3.14, "c") / phi_y)

    def c111(m):
        return beta / (1.0 + (0.7 if m <= 1.0 else 0.65 + 0.05 * m) * m)

    def c112(m):
        return 1.0 / (1.0 + m * phi_y / phi_b)
    if mx <= 5.0:
        return c111(mx)
    if mx >= 10.0:
        return c112(mx)
    return c111(5.0) * (2.0 - 0.2 * mx) + c112(10.0) * (0.2 * mx - 1.0)


# ------------------------------------------------------------------ local stability
CCR_18 = ((1.0, 1.2, 1.4, 1.6, 1.8, 2.0), (10.2, 12.7, 15.5, 20.0, 25.5, 30.0))       # Table 18
WEB_BENDING = 3.2       # 8.5.1 (welds on one side), and 8.5.9: above it transverse stiffeners are needed
WEB_COLUMN = 2.3        # 7.3.3, 9.4.4: from here on transverse stiffeners are needed


def web_limit_compression(lam: float) -> float:
    """Table 9 (22), (23): I-section in axial compression; lam = conventional slenderness of the member."""
    return 1.30 + 0.15 * lam ** 2 if lam <= 2.0 else min(1.20 + 0.35 * lam, 2.3)


def web_limit_in_plane(lam_x: float) -> float:
    """Table 23 (124), (125): I-section, moment in the plane of the web, buckling in this plane governs."""
    return 1.3 + 0.15 * lam_x ** 2 if lam_x < 2.0 else min(1.2 + 0.35 * lam_x, 3.1)


def web_limit_out_of_plane(alpha: float, s1: float, tau: float, strength: float) -> float:
    """Table 23 (126), 1 <= alpha <= 2: s1 = largest compression at the edge of the web, alpha = (s1 - s2) / s1,
    strength = fyd gamma_c."""
    a = min(max(alpha, 1.0), 2.0)
    ccr = float(np.interp(a, *CCR_18))
    beta = 0.15 * ccr * tau / s1
    v = 1.42 * math.sqrt(ccr * strength / (s1 * (2.0 - a + math.sqrt(a ** 2 + 4.0 * beta ** 2))))
    return min(v, 0.7 + 2.4 * a)


def flange_limit_compression(lam: float) -> float:
    """Table 10 (36), slenderness of the member within 0.8 .. 4."""
    return 0.36 + 0.10 * min(max(lam, 0.8), 4.0)


def _between(x, x0, x1, y0, y1):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


class TCVN5575:
    """TCVN 5575:2024 member checks of doubly symmetric I and H sections.

    gamma_m: partial factor of the steel; None = Table 3 by the steel grade of the material, and
    1.10 (the largest value) for a material without a grade.
    The working condition factor gamma_c is design data of each member (``FrameDesign.gamma_c``);
    the importance factor gamma_n belongs to the load combinations (TCVN 2737:2023, Annex H) and is not
    used here."""

    name = STD
    basis = "TCVN2737"

    def __init__(self, gamma_m: Optional[float] = None):
        if gamma_m is not None and not (math.isfinite(gamma_m) and gamma_m >= 1.0):
            raise ValueError(f"TCVN 5575: gamma_m must be at least 1.0, got {gamma_m}")
        self.gamma_m = None if gamma_m is None else float(gamma_m)

    def parameters(self) -> Dict[str, object]:
        return {"gamma_m": self.gamma_m if self.gamma_m is not None else
                "Table 3 by steel grade; 1.10 without a grade",
                "gamma_c": "design data of each member",
                "gamma_n": "in the load combinations (TCVN 2737:2023 Annex H)",
                "strength": "elastic (class 1)",
                "not checked": "local stress under concentrated loads (8.2.2): transverse stiffeners assumed there; "
                               "fatigue; connections"}

    @staticmethod
    def station_fractions(design) -> List[float]:
        """Middle third (9.2.6) and the points where the diagrams of Table F.1 have their corners."""
        return [1 / 4, 1 / 3, 1 / 2, 2 / 3, 3 / 4]

    # ------------------------------------------------------------------ input
    def _inputs(self, md: MemberData) -> Tuple[Optional[IGeometry], Dict[str, float], str]:
        s, m = md.section, md.material
        if s.get("shape") != "I" or not s.get("dims"):
            return None, {}, (f"section shape {s.get('shape')!r} is not supported by the TCVN 5575 checks (only doubly "
                              "symmetric I/H sections with their dimensions, shape 'I')")
        missing = [k for k in ("A", "I2", "I3", "Wel2", "Wel3", "Wpl2", "Wpl3", "J") if not s.get(k)]
        if missing or not m.get("E"):
            raise ValueError(f"Frame '{md.frame}': section '{s.get('name')}' has no {', '.join(missing) or 'E'}; "
                             "TCVN 5575 checks need it")
        d = s["dims"]
        try:
            g = IGeometry(d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"],
                          d.get("root_radius", 0.0) or 0.0)
        except KeyError as e:
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has no dimension {e.args[0]}") from None
        if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has inconsistent dimensions {d}")
        fy_f, fy_w = part_strength(m, g.tf, md.frame), part_strength(m, g.tw, md.frame)
        if max(fy_f, fy_w) > FY_MAX:
            return None, {}, f"fy = {max(fy_f, fy_w):g} MPa is above 440 MPa (7.1.1.1, 9.1.1)"
        gm = self.gamma_m
        if gm is None:
            gm = GAMMA_M_FOREIGN if m.get("grade") is None else steel_grade(m["grade"]).gamma_m      # Table 3
        gc = md.design.gamma_c
        return g, {"fy": min(fy_f, fy_w), "gamma_m": gm, "gamma_c": gc,
                   "fyd": min(fy_f, fy_w) / gm,                        # Table 2, 1a
                   "fyd flange": fy_f / gm, "fyd web": fy_w / gm,
                   "fv web": 0.58 * fy_w / gm, "fv flange": 0.58 * fy_f / gm}, ""     # Table 2, 2

    # ------------------------------------------------------------------ checks
    def check_member(self, md: MemberData) -> List[CheckResult]:
        g, f, reason = self._inputs(md)
        if g is None:
            return [CheckResult.not_supported("section", STD, reason)]
        best: Dict[str, CheckResult] = {}
        unsupported: Dict[str, CheckResult] = {}

        def keep(r: CheckResult):
            if r.ratio is None:
                unsupported.setdefault(r.name, r)
            elif r.name not in best or r.ratio > best[r.name].ratio:
                best[r.name] = r

        s = md.section
        noise = {"P": ZERO * s["A"] * f["fyd"], "M3": ZERO * s["Wel3"] * f["fyd"], "M2": ZERO * s["Wel2"] * f["fyd"],
                 # 1e-6 of the St Venant resistance, as in the EC3 module
                 "T": 1e-6 * f["fv web"] * s["J"] / max(g.tf, g.tw), "V2": 0.0, "V3": 0.0}

        def force(st: StationForces, k: str) -> float:
            return st[k] if abs(st[k]) > noise[k] else 0.0

        for combo in md.combinations:
            sts = md.forces(combo)
            if not sts:
                continue
            twisted = [st for st in sts if force(st, "T")]
            if twisted:
                st = max(twisted, key=lambda q: abs(q["T"]))
                keep(CheckResult.not_supported("torsion", "8.2.1 (42), 9.1.1 (105)", "torsion (T != 0) and its bimoment are "
                                               "not supported by the TCVN 5575 checks", combination=combo, station=st.x))
            for st in sts:
                self._strength(md, g, f, st, force, keep)
            if not md.section_only:         # section that varies: the framework reports "member stability"
                self._member(md, g, f, combo, sts, force, keep)

        out = [unsupported.get(n) or best.get(n) for n in NAMES]
        out = [r for r in out if r is not None]
        for r in out:
            r.member_check = r.name in MEMBER_CHECKS
            if r.demand is not None:
                r.quantity = {"bending M3": "moment", "bending M2": "moment", "axial + bending": "stress",
                              "web bending + shear": "stress", "flange slenderness": "number",
                              "web slenderness": "number", "member slenderness": "number"}.get(r.name, "force")
                if r.name == "lateral-torsional buckling":
                    r.quantity = "moment" if "(68)" in r.clause else "stress"
        return out

    def _strength(self, md: MemberData, g: IGeometry, f, st: StationForces, force, keep) -> None:
        s = md.section
        P, V2, V3, M2, M3 = (abs(force(st, k)) for k in ("P", "V2", "V3", "M2", "M3"))
        kw = {"combination": st.combination, "station": st.x}
        gc = f["gamma_c"]
        R = f["fyd"] * gc
        common = {"fy": f["fy"], "gamma_m": f["gamma_m"], "gamma_c": gc, "fyd": f["fyd"]}
        A, W3, W2 = s["A"], s["Wel3"], s["Wel2"]
        if P:
            keep(CheckResult("tension" if st["P"] > 0.0 else "compression", "7.1.1.1 (4), gross section; holes not known",
                             P / (A * R), P, A * R, dict(common, A=A), **kw))
        if M3:
            held = "; overall stability not checked, flange held along its length (8.4.4a)" if md.design.ltb_restrained else ""
            keep(CheckResult("bending M3", "8.2.1 (40)" + held, M3 / (W3 * R), M3, W3 * R, dict(common, W=W3), **kw))
        if M2:
            keep(CheckResult("bending M2", "8.2.1 (40)", M2 / (W2 * R), M2, W2 * R, dict(common, W=W2), **kw))
        if (P and (M2 or M3)) or (M2 and M3):
            sx = P / A + M3 / W3 + M2 / W2
            keep(CheckResult("axial + bending", "9.1.1 (105)" if P else "8.2.1 (42)", sx / R, sx, R,
                             dict(common, N=P, Mx=M3, My=M2), **kw))
        # 8.2.1 (41) tau = V S / (I t): S = half the plastic modulus, at the neutral axis
        Rv = f["fv web"] * gc
        tau = V2 * s["Wpl3"] / 2.0 / (s["I3"] * g.tw)
        cap = Rv * s["I3"] * g.tw / (s["Wpl3"] / 2.0)
        keep(CheckResult("shear V2", "8.2.1 (41)", tau / Rv, V2, cap, dict(common, fv=f["fv web"], tau=tau), **kw))
        Rf = f["fv flange"] * gc
        tau = V3 * s["Wpl2"] / 2.0 / (s["I2"] * 2.0 * g.tf)
        cap = Rf * s["I2"] * 2.0 * g.tf / (s["Wpl2"] / 2.0)
        keep(CheckResult("shear V3", "8.2.1 (41)", tau / Rf, V3, cap, dict(common, fv=f["fv flange"], tau=tau), **kw))
        if V2 and M3:
            # 8.2.1 (43a) at the edge of the web, sigma_y = 0; an axial force adds to sigma_x
            sx = M3 * g.hw / 2.0 / s["I3"] + P / A
            txy = V2 * g.b * g.tf * (g.h - g.tf) / 2.0 / (s["I3"] * g.tw)
            s_eq, Rw = 0.87 * math.sqrt(sx ** 2 + 3.0 * txy ** 2), f["fyd web"] * gc
            keep(CheckResult("web bending + shear", "8.2.1 (43a), without local stress", s_eq / Rw, s_eq, Rw,
                             dict(common, sigma_x=sx, tau_xy=txy), **kw))

    # ------------------------------------------------------------------ member
    def _member(self, md: MemberData, g: IGeometry, f, combo: str, sts, force, keep) -> None:
        s, d, E = md.section, md.design, md.material["E"]
        A, Ix, Iy, Wx, Wy = s["A"], s["I3"], s["I2"], s["Wel3"], s["Wel2"]
        gc, fyd = f["gamma_c"], f["fyd"]
        R = fyd * gc
        L = md.length
        N = max(0.0, *(-force(st, "P") for st in sts))
        k3, k2 = (max(range(len(sts)), key=lambda k, c=c: abs(sts[k][c])) for c in ("M3", "M2"))
        Mx, My = abs(force(sts[k3], "M3")), abs(force(sts[k2], "M2"))
        x_m = sts[k3 if Mx else k2].x
        root = math.sqrt(fyd / E)
        ix, iy = math.sqrt(Ix / A), math.sqrt(Iy / A)
        Lx, Ly = d.k_major * d.l_major * L, d.k_minor * d.l_minor * L
        lx, ly = Lx / ix, Ly / iy
        lamx, lamy = lx * root, ly * root
        base = {"fy": f["fy"], "gamma_m": f["gamma_m"], "gamma_c": gc, "fyd": fyd}
        kw = {"combination": combo, "station": x_m}
        Mlim = f["fyd flange"]

        def stress_limit() -> float:
            """8.5.18 (96), sigma_c <= fyd; an axial compression is added to sigma_c (safe side)."""
            sc = min((Mx / Wx + My / Wy + N / A) / gc, Mlim)
            return 0.5 * math.sqrt(Mlim / sc)

        lam_w = g.c_web / g.tw * math.sqrt(f["fyd web"] / E)          # 7.3.1, 7.3.2
        lam_f = g.c_flange / g.tf * math.sqrt(f["fyd flange"] / E)    # 7.3.7, 7.3.8

        def plates(web, web_clause, flange, flange_clause, column: bool) -> None:
            if lam_w > web:
                keep(CheckResult.not_supported("web slenderness", web_clause, f"web slenderness {lam_w:.2f} is above the limit "
                     f"{web:.2f}; stiffeners and the reduced section of 7.3.5 are not supported",
                     values=dict(base, lambda_w=lam_w, lambda_uw=web), **kw))
            elif column and lam_w >= WEB_COLUMN:
                keep(CheckResult.not_supported("web slenderness", "7.3.3, 9.4.4", f"web slenderness {lam_w:.2f} >= 2.3 needs "
                     "transverse stiffeners, which the model does not know",
                     values=dict(base, lambda_w=lam_w, lambda_uw=web), **kw))
            else:
                keep(CheckResult("web slenderness", web_clause, lam_w / web, lam_w, web,
                                 dict(base, lambda_w=lam_w, lambda_uw=web), **kw))
            keep(CheckResult("flange slenderness", flange_clause, lam_f / flange, lam_f, flange,
                             dict(base, lambda_f=lam_f, lambda_uf=flange), **kw))

        if N <= 0.0:
            if Mx or My:
                # beams, also with tension (9.4.10)
                if Mx:
                    plates(WEB_BENDING, "8.5.1, 8.5.9", stress_limit(), "8.5.18 (96)", False)
                    self._beam(md, g, f, sts, Mx, My, k3, base, keep, kw)
                else:
                    keep(CheckResult("flange slenderness", "8.5.18 (96)", lam_f / stress_limit(), lam_f, stress_limit(),
                                     dict(base, lambda_f=lam_f), **kw))
            if any(force(st, "P") > 0.0 for st in sts):
                lam = max(lx, ly)
                keep(CheckResult("member slenderness", "10.4.1, Table 34, static loads", lam / 400.0, lam, 400.0,
                                 dict(base, lambda_x=lx, lambda_y=ly), **kw))
            return

        # ---- compression, (6)
        tx, ty = section_types(g)
        phx, phy = phi_compression(lamx, tx), phi_compression(lamy, ty)
        k_n = min(range(len(sts)), key=lambda k: sts[k]["P"])
        kn = {"combination": combo, "station": sts[k_n].x}
        use = {}
        for name, lam, bar, ph, kind in (("flexural buckling major", lx, lamx, phx, tx),
                                         ("flexural buckling minor", ly, lamy, phy, ty)):
            cap = ph * A * R
            use[name[-5:]] = N / cap
            keep(CheckResult(name, f"7.1.2.1 (6) to (8), section type {kind}", N / cap, N, cap,
                             dict(base, slenderness=lam, lambda_bar=bar, phi=ph), **kn))

        ref = lamx if phx < phy else lamy                       # slenderness that governs in axial compression
        mx, my = Mx * A / (N * Wx), My * A / (N * Wy)           # 9.2.2, (117), (118)
        etx = eta_strong(g.b * g.tf / (g.hw * g.tw), mx, lamx)
        ety = eta_weak(g.hw * g.tw / (2.0 * g.b * g.tf), my, lamy)
        mefx, mefy = etx * mx, ety * my                         # (109)
        web, web_cl = web_limit_compression(ref), "7.3.2, Table 9 (22), (23)"
        ufc = flange_limit_compression(ref)
        flange, fl_cl = ufc, "7.3.8, Table 10 (36)"

        if Mx or My:
            # moment for the check out of the plane, 9.2.6: largest value in the middle third, at least half the
            # largest one; the largest one for a member with a free end or with restraints within its length
            middle = [abs(force(st, "M3")) for st in sts if L / 3.0 * (1 - 1e-6) <= st.x <= 2.0 * L / 3.0 * (1 + 1e-6)]
            Mx6 = Mx if any(md.free_ends) or abs(d.l_minor - 1.0) > 1e-6 or not middle else max(*middle, Mx / 2.0)
            mx6 = Mx6 * A / (N * Wx)
            L_b = max(Ly, d.k_ltb * d.l_ltb * L)
            ph_b, ph1 = phi_bending(g, Ix, Iy, L_b, psi_restrained(alpha_ltb(g, Iy, L_b, True)), E, fyd)
            c = c_out_of_plane(mx6, lamy, phy, ph_b)
            cm = c_max(g, A, Ix, Iy, ly, Mx6 / N) if lamy > 3.14 else math.inf
            c = min(c, cm)
            vals = dict(base, N=N, Mx=Mx, My=My, m_x=mx, m_y=my, eta_x=etx, eta_y=ety, m_ef_x=mefx, m_ef_y=mefy,
                        lambda_bar_x=lamx, lambda_bar_y=lamy, phi_x=phx, phi_y=phy, c=c, phi_b=ph_b)
            outside = "the slenderness and eccentricity are outside Table D.3"

            def in_plane(axis: str, lam: float, mef: float, ph: float) -> Optional[float]:
                pe = phi_eccentric(lam, mef)
                if pe is None:
                    keep(CheckResult.not_supported("buckling in plane", "9.2.2 (108), Table D.3", outside, values=vals, **kw))
                    return None
                pe = min(pe, ph)                                 # NOTE of Table D.3
                cap = pe * A * R
                use[axis] = max(use[axis], N / cap)
                keep(CheckResult("buckling in plane", f"9.2.2 (108), Tables D.2, D.3, {axis} axis", N / cap, N, cap,
                                 dict(vals, phi_e=pe), **kw))
                return pe

            def out_of_plane() -> None:
                cap = c * phy * A * R
                use["minor"] = max(use["minor"], N / cap)
                keep(CheckResult("buckling out of plane", "9.2.4 (110), 9.2.5", N / cap, N, cap, dict(vals, M_x_926=Mx6), **kw))

            pex = None
            as_beam = bool(Mx) and mefx > 20.0                   # 9.2.2: checked as a beam
            if Mx and not My:
                if not as_beam:
                    pex = in_plane("major", lamx, mefx, phx)
                    out_of_plane()
            elif My and not Mx:
                if mefy <= 20.0:
                    in_plane("minor", lamy, mefy, phy)
            else:
                if mefy <= 20.0:
                    pe = phi_eccentric(lamy, mefy)
                    if pe is None:
                        keep(CheckResult.not_supported("buckling about both axes", "9.2.9 (115), Table D.3", outside,
                                                       values=vals, **kw))
                    else:
                        pe = min(pe, phy)
                        pexy = pe * (0.6 * c ** (1.0 / 3.0) + 0.4 * c ** 0.25)      # (116)
                        cap = pexy * A * R
                        use["minor"] = max(use["minor"], N / cap)
                        keep(CheckResult("buckling about both axes", "9.2.9 (115), (116)", N / cap, N, cap,
                                         dict(vals, phi_ey=pe, phi_exy=pexy), **kw))
                if not as_beam and (mefy < mx or lx > ly):
                    pex = in_plane("major", lamx, mefx, phx)
                    if mefy < mx:
                        out_of_plane()
            if as_beam or (My and mefy > 20.0):
                self._beam(md, g, f, sts, Mx, My, k3, base, keep, kw)

            # ---- plates, 9.4
            if Mx:
                own = web_limit_in_plane(lamx)
                pe = pex if pex is not None else (phi_eccentric(lamx, mefx) or 0.0)
                cl = "9.4.2, Table 23 (124), (125)"
                if mx < 20.0 and c * phy <= pe:
                    st = sts[k3]
                    s_n, s_b = N / A, Mx * g.c_web / 2.0 / Ix
                    s1, al = s_n + s_b, 2.0 * s_b / (s_n + s_b)
                    tau = abs(st["V2"]) / (g.tw * g.hw)
                    low = min(web, own)                          # NOTE 2
                    v126 = web_limit_out_of_plane(al, s1, tau, f["fyd web"] * gc)
                    own = low if al <= 0.5 else v126 if al >= 1.0 else _between(al, 0.5, 1.0, low, v126)
                    cl = "9.4.2, Table 23 (126)"
                elif mx < 1.0:
                    own = _between(mx, 0.0, 1.0, web, own)       # NOTE 1
                elif mx > 10.0:
                    own = WEB_BENDING if mx >= 20.0 else _between(mx, 10.0, 20.0, own, WEB_BENDING)
                w_x, cl_x = own, cl
                lam = min(max(lamx, 0.8), 4.0)
                f_x = ufc - 0.01 * (1.5 + 0.7 * lam) * min(mx, 5.0)                       # Table 24 (131)
                if mx > 5.0:
                    f_x = stress_limit() if mx >= 20.0 else _between(mx, 5.0, 20.0, f_x, stress_limit())
            if My:
                own = min(2.0 * math.sqrt(A * f["fyd web"] * gc / N), 5.5)                # Table 23 (129)
                w_y = own if my >= 1.0 else _between(my, 0.0, 1.0, web, own)              # NOTE 4
                f_y = 0.36 + 0.1 * min(max(lamy, 0.8), 4.0)                              # Table 24 (134)
            if Mx and (not My or w_x <= w_y):
                web, web_cl = w_x, cl_x
            else:
                web, web_cl = w_y, "9.4.2, Table 23 (129)"
            if Mx and (not My or f_x <= f_y):
                flange, fl_cl = f_x, "9.4.7, Table 24 (131)"
            else:
                flange, fl_cl = f_y, "9.4.7, Table 24 (134)"
        plates(web, web_cl, flange, fl_cl, min(mefx, 20.1) <= 20.0)

        # ---- slenderness, 10.4.1, Table 33: main columns 180 - 60 alpha; beams 210 - 60 alpha
        k0 = 210.0 if d.member_type == "beam" else 180.0
        for axis, lam in (("major", lx), ("minor", ly)):
            al = min(max(use[axis], 0.5), 1.0)
            lim = k0 - 60.0 * al
            keep(CheckResult("member slenderness", f"10.4.1, Table 33 row {5 if k0 == 210.0 else 4}, {axis} axis", lam / lim, lam, lim,
                             dict(base, alpha=al), **kn))

    # ------------------------------------------------------------------ overall stability of beams, 8.4
    def _beam(self, md: MemberData, g: IGeometry, f, sts, Mx, My, k3, base, keep, kw) -> None:
        d = md.design
        name = "lateral-torsional buckling"
        if not Mx or d.ltb_restrained:             # 8.4.4a: the flange is held along its whole length
            return
        psi, Lef, note, vals = self._psi(md, g, sts, k3)
        if psi is None:
            keep(CheckResult.not_supported(name, "8.4.1, Annex F, Table F.1", note, values=dict(base, **vals), **kw))
            return
        s = md.section
        ph_b, ph1 = phi_bending(g, s["I3"], s["I2"], Lef, psi, md.material["E"], f["fyd"])
        R = f["fyd"] * f["gamma_c"]
        vals = dict(base, **vals, psi=psi, L_ef=Lef, phi_1=ph1, phi_b=ph_b)
        if My:
            sx = Mx / (ph_b * s["Wel3"]) + My / s["Wel2"]
            keep(CheckResult(name, f"8.4.1 (69), Annex F; {note}", sx / R, sx, R, vals, **kw))
        else:
            cap = ph_b * s["Wel3"] * R
            keep(CheckResult(name, f"8.4.1 (68), Annex F; {note}", Mx / cap, Mx, cap, vals, **kw))

    @staticmethod
    def _psi(md: MemberData, g: IGeometry, sts, k3) -> Tuple[Optional[float], float, str, Dict[str, float]]:
        """psi of Table F.1, Lef (8.4.2), a note on the row, and values for the report. psi is None with the
        reason in the note when the table does not cover the case."""
        d, L, Iy = md.design, md.length, md.section["I2"]
        Lef = d.k_ltb * d.l_ltb * L
        restrained = d.l_ltb < 1.0 - 1e-6
        alpha = alpha_ltb(g, Iy, Lef, restrained)
        vals = {"alpha": alpha}
        if d.psi_b is not None:
            return d.psi_b, Lef, "psi given by the user", vals
        ask = "; give psi (Table F.1 or F.2) in the design data"
        if md.cantilever or any(md.free_ends):
            return None, Lef, "cantilevers (Table F.2) are not supported" + ask, vals
        if d.l_ltb > 1.0 + 1e-6:
            return None, Lef, "the unbraced length is longer than the frame, so its moment diagram is not known" + ask, vals
        M = np.array([st["M3"] for st in sts])
        x = np.array([st.x for st in sts]) / L
        m = M / M[k3]                              # largest value 1
        # a load on the top flange (+2) of a beam that hogs, or an uplift, is taken as unfavourable too
        top = not (d.ltb_load_flange == "bottom" and M[k3] > 0.0)
        side = "load on the top flange" if top else "load on the bottom flange"
        line = m[0] + (m[-1] - m[0]) * (x - x[0]) / (x[-1] - x[0])
        straight = float(np.abs(m - line).max()) <= 1e-6
        if restrained:
            p1 = psi_restrained(alpha)
            if abs(d.l_ltb - 0.5) <= 1e-6 and not straight:
                row = diagram_row(x, m, TABLE_F1[:3] + TABLE_F1[5:6])
                if row is not None:                # Table F.1 row 3: one restraint at midspan
                    k = {"point load at midspan": (1.75, 1.75), "point load at L/4": (1.14, 1.60),
                         "uniform load": (1.14, 1.30)}[row.label][0 if top else 1]
                    return k * p1, Lef, f"Table F.1 row 3, {row.label}, {side}", vals
            return p1, Lef, "Table F.1 row 2, any load", vals
        if straight:
            r = m[-1] if abs(m[0]) >= abs(m[-1]) else m[0]            # the diagrams with a larger r enclose it
            c1 = 2.77 if r <= -1.0 + 1e-6 else 1.88 if r <= 1e-9 else 1.00
            return psi_end_moments(alpha, c1), Lef, "Table F.1 row 1, end moments", vals
        row = diagram_row(x, m)
        if row is None:
            return None, Lef, "the moment diagram cannot be inscribed in a diagram of Table F.1" + ask, vals
        return psi_loaded(alpha, row.c1, row.c2, top), Lef, f"Table F.1 row 1, {row.label}, {side}", vals
