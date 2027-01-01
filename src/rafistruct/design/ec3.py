"""Steel member checks to EN 1993-1-1:2005+A1:2014 (Eurocode 3), roadmap step 3.3.

Step 3.3a: cross-section classification and cross-section resistance of doubly symmetric I and H
sections (``Section.shape == "I"``):

- classification, Table 5.2 (flange outstand; web in bending, compression, bending + compression);
- tension 6.2.3 (gross section only: the model has no hole data, so the net section
  6.2.3(2)b is not checked and the check says so);
- compression 6.2.4; bending 6.2.5 about both axes; shear 6.2.6 for V2 and V3;
- bending and shear 6.2.8; bending and axial force 6.2.9.1 (classes 1, 2) and 6.2.9.2 (class 3).

Outside this scope the check is "not supported" with the reason, never "pass": class 4 sections,
shear buckling of the web (6.2.6(6) -> EN 1993-1-5 section 5), bending + shear +
axial force with high shear (6.2.10), high shear on a class 3 section, other
shapes.

Step 3.3b: member buckling for each design combination, with the buckling lengths of the frame
design data (``FrameDesign``):

- flexural buckling about both axes and torsional buckling, 6.3.1 (class under compression alone;
  class 4 not supported);
- lateral-torsional buckling, 6.3.2.2 (general case) or 6.3.2.3 (rolled sections, with f of
  (6.58)), Mcr from NCCI SN003b with the load at the shear centre, C1 from the user, from SN003b
  Table 3.1 for a linear diagram, or 1.0; not checked when ``FrameDesign.ltb_restrained``;
- compression together with bending: step 3.3c below.

Step 3.3c: uniform members in bending and axial compression, 6.3.3(4) (6.61) and (6.62), with
the interaction factors of Annex B (method 2): Table B.2 (members susceptible to torsional
deformations), or Table B.1 for a member declared laterally restrained; Cm from Table B.3 over
the whole member (1.0 with intermediate braced points), at least 0.9 for an axis not declared
braced against sway (``FrameDesign.braced_major``, ``braced_minor``). The class is the least
favourable over the stations under N + M; class 4 is not supported. Tension with bending has no
interaction check with the axial force (EN 1993-1-1 6.3.3 covers compression).

Bending about both axes without compression (approved by the user on 2026-12-23): the
cross-section is checked with 6.2.9 for N = 0, and the member with (6.61) and (6.62) for NEd = 0.
Clause 6.3.3 is written for members in compression; for NEd = 0, (6.62) is EN 1993-6:2007 (A.1)
without torsion: My,Ed / (chi_LT My,Rk / gamma_M1) + Cmz Mz,Ed / (Mz,Rk / gamma_M1) <= 1. A tension
force is left out of this member check (safe side); the cross-section check includes it.

Step 3.3d: cross-section resistance with torsion, 6.2.7. The torque is split into St Venant and
warping torsion by elastic theory (``design/torsion.py``, 6.2.7(3)). Sources beside EN 1993-1-1:2005,
approved by the user on 2026-12-23: SCI P385 "Design of steel beams in torsion" (2011) and
EN 1993-1-1:2022 (8.2.7 and Annex C.2, used only where the 2005 edition has no rule):

- St Venant shear stress against fy / sqrt(3), and Vpl,T,Rd (6.26), also in the bending and shear
  interaction 6.2.8(4); the flanges also carry the shear Tw / (h - tf) of the warping torque;
- bending with the flange moments of warping torsion, Mw = B / (h - tf), and with the minor axis
  moment phi My of the rotated section: class 1 and 2 without axial force SCI P385 section 3.1.2;
  with axial force the load ratio of 6.2.9.1 plus Mw / Mpl,f (see ``_section_load_ratio``);
  class 3 elastic stresses 6.2.9.2;
- not supported: a torque without the torsion analysis of the member, unknown warping conditions, high
  shear with torsion in the cases given in ``_bending_torsion``.

Step 3.3e: member buckling with torsion ("buckling + torsion", ``_buckling_torsion``). Without
compression EN 1993-6:2007 Annex A (A.1), as given in SCI P385 section 3.2. With compression the
warping term is disregarded when B / (B_Rk / gamma_M1) <= 0.035 (EN 1993-1-1:2022 C.2(6) (C.7)) and
(6.61), (6.62) are checked with the minor axis moment of the rotated section; a larger bimoment with
compression is not supported (decision of the user, 2026-12-23).

Conventions (as everywhere in RafiStruct): axis 3 is the major axis of the I-section
(EN 1993 y-y), axis 2 the minor axis (z-z). M3 = My, M2 = Mz, V2 is the shear parallel to the web
(Vz in EN 1993 notation), V3 the shear parallel to the flanges. P > 0 is tension.

Units: N, mm, MPa (converted in ``design/units.py`` only).

Rolled or welded: a section with a root radius r > 0 is treated as rolled, r = 0 as welded
(``Section.i_shape`` uses r = 0 for welded plate girders). For welded sections the weld throat is
not known, so the flat widths c are taken without it (on the safe side).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple

import numpy as np

from .framework import MemberData, StationForces
from .torsion import StationTorsion
from .results import CheckResult

# A force or moment smaller than this fraction of the matching plastic resistance is numerical
# noise of the analysis and is treated as zero (it decides only whether a part is in compression
# or whether a check is needed, never a resistance).
ZERO = 1e-9


@dataclass(frozen=True)
class IGeometry:
    """Dimensions of a doubly symmetric I-section in mm."""

    h: float
    b: float
    tf: float
    tw: float
    r: float

    @property
    def hw(self) -> float:
        """Web depth between the flanges, EN 1993-1-1 6.2.6(3) and Figure 6.8: hw = h - 2 tf."""
        return self.h - 2.0 * self.tf

    @property
    def c_web(self) -> float:
        """Flat width of the web, Table 5.2 sheet 1 (rolled: c = h - 2 tf - 2 r)."""
        return self.h - 2.0 * self.tf - 2.0 * self.r

    @property
    def c_flange(self) -> float:
        """Flat width of the flange outstand, Table 5.2 sheet 2 (rolled: c = (b - tw - 2 r) / 2)."""
        return (self.b - self.tw - 2.0 * self.r) / 2.0

    @property
    def rolled(self) -> bool:
        return self.r > 0.0


@dataclass(frozen=True)
class Classification:
    """Result of Table 5.2 for one set of forces."""

    cls: int                 # section class 1..4 (the worse of flange and web)
    flange: int
    web: int
    eps: float
    flange_ct: float         # c/t of the flange outstand
    web_ct: float            # c/t of the web
    alpha: Optional[float]   # plastic compressed fraction of the web (bending + compression)
    psi: Optional[float]     # elastic stress ratio of the web (bending + compression)

    def values(self) -> Dict[str, float]:
        out = {"class": float(self.cls), "flange class": float(self.flange),
               "web class": float(self.web), "epsilon": self.eps,
               "flange c/t": self.flange_ct, "web c/t": self.web_ct}
        if self.alpha is not None:
            out["alpha"] = self.alpha
        if self.psi is not None:
            out["psi"] = self.psi
        return out


def epsilon(fy: float) -> float:
    """EN 1993-1-1 Table 5.2: epsilon = sqrt(235 / fy), fy in N/mm2."""
    return math.sqrt(235.0 / fy)


def classify_flange(g: IGeometry, eps: float, compressed: bool) -> Tuple[int, float]:
    """Outstand flange, Table 5.2 sheet 2, part subject to compression: class 1 c/t <= 9 eps,
    class 2 <= 10 eps, class 3 <= 14 eps.

    The limits for uniform compression are used for every stress distribution. For an outstand
    with its tip in compression (minor axis bending) Table 5.2 allows 9 eps/alpha, 10 eps/alpha and
    21 eps sqrt(k_sigma), which are never smaller, so this is on the safe side."""
    ct = g.c_flange / g.tf
    if not compressed:
        return 1, ct
    for cls, k in ((1, 9.0), (2, 10.0), (3, 14.0)):
        if ct <= k * eps:
            return cls, ct
    return 4, ct


def web_alpha(n_comp: float, fy: float, g: IGeometry) -> float:
    """Plastic neutral axis of the web under bending + compression (Table 5.2 sheet 1, alpha c is
    the compressed part): the axial force is carried by a central strip of the web,
    alpha = 0.5 (1 + NEd / (fy tw c)), limited to [0, 1].

    Source: SCI P362 "Steel Building Design: Concise Eurocodes" (2009), Table 5.1, applied in
    SCI P364 "Steel Building Design: Worked Examples - Open Sections" (2009), Examples 11 and 12.
    n_comp > 0 is compression."""
    a = 0.5 * (1.0 + n_comp / (fy * g.tw * g.c_web))
    return min(max(a, 0.0), 1.0)


def web_psi(n_comp: float, fy: float, area: float) -> float:
    """Elastic stress ratio of the web under bending + compression with the most compressed fibre
    at fy: psi = 2 NEd / (A fy) - 1, limited to <= 1.

    Source: SCI P362 (2009), Table 5.1, applied in SCI P364 (2009), Example 12, sheet 3."""
    return min(2.0 * n_comp / (area * fy) - 1.0, 1.0)


def classify_web(g: IGeometry, eps: float, n_comp: float, bending_major: bool, fy: float,
                 area: float) -> Tuple[int, float, Optional[float], Optional[float]]:
    """Internal compression part (the web), Table 5.2 sheet 1. Returns class, c/t, alpha, psi.

    - major axis bending (with or without axial force): class 1 / 2 from alpha
      (alpha > 0.5: 396 eps / (13 alpha - 1), 456 eps / (13 alpha - 1);
       alpha <= 0.5: 36 eps / alpha, 41.5 eps / alpha), class 3 from psi
      (psi > -1: 42 eps / (0.67 + 0.33 psi); psi <= -1: 62 eps (1 - psi) sqrt(-psi));
      with no axial force alpha = 0.5 and psi = -1 give 72, 83 and 124 eps (pure bending);
    - compression without major axis bending: 33 eps, 38 eps, 42 eps;
    - otherwise the web has no compression (minor axis bending puts it on the neutral axis):
      class 1.
    """
    ct = g.c_web / g.tw
    if bending_major:
        alpha = web_alpha(n_comp, fy, g)
        psi = web_psi(n_comp, fy, area)
        if alpha <= 0.0:          # the whole web is in tension
            return 1, ct, alpha, psi
        if alpha > 0.5:
            lim1, lim2 = 396.0 * eps / (13.0 * alpha - 1.0), 456.0 * eps / (13.0 * alpha - 1.0)
        else:
            lim1, lim2 = 36.0 * eps / alpha, 41.5 * eps / alpha
        if psi > -1.0:
            lim3 = 42.0 * eps / (0.67 + 0.33 * psi)
        else:
            lim3 = 62.0 * eps * (1.0 - psi) * math.sqrt(-psi)
        limits = (lim1, lim2, lim3)
    elif n_comp > 0.0:
        alpha = psi = None
        limits = (33.0 * eps, 38.0 * eps, 42.0 * eps)
    else:
        return 1, ct, None, None
    for cls, lim in enumerate(limits, start=1):
        if ct <= lim:
            return cls, ct, alpha, psi
    return 4, ct, alpha, psi


def classify(g: IGeometry, fy: float, area: float, n_comp: float, bending_major: bool,
             bending_minor: bool) -> Classification:
    """Cross-section class, EN 1993-1-1 5.5.2(6): the highest (least favourable) class of its
    compression parts. n_comp > 0 is compression (N)."""
    eps = epsilon(fy)
    flange_compressed = n_comp > 0.0 or bending_major or bending_minor
    fc, fct = classify_flange(g, eps, flange_compressed)
    wc, wct, alpha, psi = classify_web(g, eps, n_comp, bending_major, fy, area)
    return Classification(max(fc, wc), fc, wc, eps, fct, wct, alpha, psi)


# ------------------------------------------------------------------ member buckling (6.3)
PART_TOL = 1e-6      # l_ltb (or l_major, l_minor) above 1 + PART_TOL: part of a longer unbraced length
LTB_METHODS = ("general", "rolled")

# Imperfection factors, EN 1993-1-1 Table 6.1 (flexural buckling) and Table 6.3 (lateral-torsional
# buckling, the same values for curves a to d).
ALPHA = {"a0": 0.13, "a": 0.21, "b": 0.34, "c": 0.49, "d": 0.76}

# NCCI SN003b-EN-EU "Elastic critical moment for lateral torsional buckling" (Access Steel),
# Table 3.1: C1 for end moment loading, k = 1 (psi from +1 to -1 in steps of 0.25).
C1_END_MOMENTS = ((1.00, 1.00), (0.75, 1.14), (0.50, 1.31), (0.25, 1.52), (0.00, 1.77),
                  (-0.25, 2.05), (-0.50, 2.33), (-0.75, 2.57), (-1.00, 2.55))


def flexural_curves(g: IGeometry) -> Optional[Tuple[str, str]]:
    """Buckling curves (y-y, z-z) of an I-section, EN 1993-1-1 Table 6.2.

    Rolled: h/b > 1.2 and tf <= 40 mm: a, b; h/b > 1.2 and 40 < tf <= 100 mm: b, c;
    h/b <= 1.2 and tf <= 100 mm: b, c; h/b <= 1.2 and tf > 100 mm: d, d.
    Welded: tf <= 40 mm: b, c; tf > 40 mm: c, d.
    The S235 to S420 columns are used for every grade: the S460 column is never less favourable,
    so this is on the safe side. Rolled with h/b > 1.2 and tf > 100 mm is not in Table 6.2: None."""
    if not g.rolled:
        return ("b", "c") if g.tf <= 40.0 else ("c", "d")
    if g.h / g.b > 1.2:
        if g.tf <= 40.0:
            return "a", "b"
        return ("b", "c") if g.tf <= 100.0 else None
    return ("b", "c") if g.tf <= 100.0 else ("d", "d")


def ltb_curve(g: IGeometry, method: str) -> str:
    """Lateral-torsional buckling curve of an I-section.
    general (6.3.2.2) Table 6.4: rolled h/b <= 2: a, h/b > 2: b; welded h/b <= 2: c, h/b > 2: d.
    rolled (6.3.2.3) Table 6.5 (recommended values): rolled h/b <= 2: b, h/b > 2: c;
    welded h/b <= 2: c, h/b > 2: d."""
    slender = g.h / g.b > 2.0
    if not g.rolled:
        return "d" if slender else "c"
    if method == "general":
        return "b" if slender else "a"
    return "c" if slender else "b"


def chi_flexural(lam: float, alpha: float) -> float:
    """EN 1993-1-1 6.3.1.2(1) (6.49): chi = 1 / (Phi + sqrt(Phi^2 - lam^2)) <= 1,
    Phi = 0.5 (1 + alpha (lam - 0.2) + lam^2). Also 6.3.2.2(1) (6.56) for chi_LT."""
    phi = 0.5 * (1.0 + alpha * (lam - 0.2) + lam ** 2)
    return min(1.0 / (phi + math.sqrt(phi ** 2 - lam ** 2)), 1.0)


def chi_lt_rolled(lam: float, alpha: float, lam0: float, beta: float) -> float:
    """EN 1993-1-1 6.3.2.3(1) (6.57): chi_LT = 1 / (Phi + sqrt(Phi^2 - beta lam^2)),
    chi_LT <= 1 and <= 1 / lam^2, Phi = 0.5 (1 + alpha (lam - lam0) + beta lam^2)."""
    phi = 0.5 * (1.0 + alpha * (lam - lam0) + beta * lam ** 2)
    return min(1.0 / (phi + math.sqrt(phi ** 2 - beta * lam ** 2)), 1.0, 1.0 / lam ** 2)


def kc_linear(psi: float) -> float:
    """Correction factor kc for a linear moment diagram, EN 1993-1-1 Table 6.6:
    -1 <= psi <= 1: kc = 1 / (1.33 - 0.33 psi) (the row psi = 1, kc = 1.0, is the same value)."""
    return 1.0 / (1.33 - 0.33 * psi)


def f_factor(kc: float, lam: float) -> float:
    """EN 1993-1-1 6.3.2.3(2) (6.58): f = 1 - 0.5 (1 - kc) (1 - 2 (lam - 0.8)^2), but f <= 1."""
    return min(1.0 - 0.5 * (1.0 - kc) * (1.0 - 2.0 * (lam - 0.8) ** 2), 1.0)


def c1_end_moments(psi: float) -> float:
    """C1 for a linear moment diagram with end moment ratio psi (-1 <= psi <= 1): NCCI SN003b-EN-EU
    Table 3.1 (k = 1), linear interpolation between the tabulated values."""
    ps, cs = zip(*reversed(C1_END_MOMENTS))       # psi increasing, as np.interp needs
    return float(np.interp(psi, ps, cs))           # psi outside [-1, 1] takes the end value


def mcr_doubly_symmetric(E: float, G: float, Iz: float, It: float, Iw: float, L: float, C1: float,
                         k: float = 1.0) -> float:
    """Elastic critical moment of a doubly symmetric section, load at the shear centre (zg = 0):
    NCCI SN003b-EN-EU section 2, Eq. (1) with C2 zg = 0 and kw = 1 (no warping fixity, as SN003b
    recommends "unless special provision for warping fixity is made"),
    Mcr = C1 pi^2 E Iz / (k L)^2 sqrt(k^2 Iw / Iz + (k L)^2 G It / (pi^2 E Iz)).
    EN 1993-1-1 gives no formula for Mcr."""
    kl2 = (k * L) ** 2
    return C1 * math.pi ** 2 * E * Iz / kl2 * math.sqrt(
        k ** 2 * Iw / Iz + kl2 * G * It / (math.pi ** 2 * E * Iz))


def ncr_torsional(E: float, G: float, A: float, Iy: float, Iz: float, It: float, Iw: float,
                  L: float) -> float:
    """Elastic torsional buckling force of a doubly symmetric section (shear centre at the
    centroid): Ncr,T = (G It + pi^2 E Iw / Lcr,T^2) / i0^2, i0^2 = (Iy + Iz) / A.
    Source: NCCI SN001 (Access Steel), as quoted in SCI P363 (2015) note 6.1(b)(ii)."""
    return (G * It + math.pi ** 2 * E * Iw / L ** 2) * A / (Iy + Iz)


# ------------------------------------------------------------------ member interaction (6.3.3)
INTERACTION = ("interaction (6.61)", "interaction (6.62)")
BUCKLING_TORSION = "buckling + torsion"
# EN 1993-1-1:2022 C.2(6) (C.7): up to this share of the bimoment resistance the warping term may be
# disregarded in the interaction criteria of a member in bending, compression and torsion
BIMOMENT_LIMIT = 0.035


def cm_linear(psi: float) -> float:
    """EN 1993-1-1 Annex B Table B.3, linear moment diagram: Cm = 0.6 + 0.4 psi >= 0.4."""
    return max(0.6 + 0.4 * psi, 0.4)


def cm_table_b3(m, x, load: Optional[str] = None) -> Tuple[Optional[float], str]:
    """Equivalent uniform moment factor Cm, EN 1993-1-1 Annex B Table B.3, from the signed moments
    m at positions x (increasing) of one segment between braced points.

    Linear diagram (end moments M and psi M): Cm = 0.6 + 0.4 psi >= 0.4. Otherwise the diagram
    must be a chord between the end moments plus a span moment on one side of it (the shape of a
    distributed or concentrated load); Ms is the moment where it is farthest from the chord, Mh
    the larger end moment, psi the ratio of the end moments. load = "uniform" or "point" picks
    the column of Table B.3; None (the load type is not known) takes the larger of the two.
    Returns (Cm, note); Cm is None when the diagram does not fit Table B.3."""
    m = np.asarray(m, dtype=float)
    x = np.asarray(x, dtype=float)
    peak = float(np.max(np.abs(m)))
    if peak == 0.0:
        return 1.0, "1.0: no moment"
    if x[-1] <= x[0]:
        return 1.0, "1.0: one station only, the diagram is not known (safe side)"
    m0, m1 = m[0], m[-1]
    dev = m - (m0 + (m1 - m0) * (x - x[0]) / (x[-1] - x[0]))
    tol = 1e-6 * peak
    mh, other = (m0, m1) if abs(m0) >= abs(m1) else (m1, m0)
    psi = other / mh + 0.0 if mh != 0.0 else 0.0     # + 0.0: no "-0.000" in the note
    if np.max(np.abs(dev)) <= tol:
        return cm_linear(float(psi)), f"Table B.3 linear diagram, psi = {psi:.3f}"
    if np.max(dev) > tol and np.min(dev) < -tol:
        return None, "moment diagram does not fit Table B.3 (span moments on both sides of the chord)"
    ms = float(m[int(np.argmax(np.abs(dev)))])
    if abs(ms) <= abs(mh):
        a = ms / mh
        txt = f"alpha_s = {a:.3f}"
        if a >= 0.0:
            uniform = point = 0.2 + 0.8 * a
        elif psi >= 0.0:
            uniform, point = 0.1 - 0.8 * a, -0.8 * a
        else:
            uniform, point = 0.1 * (1.0 - psi) - 0.8 * a, 0.2 * (-psi) - 0.8 * a
        uniform, point = max(uniform, 0.4), max(point, 0.4)
    else:
        a = mh / ms
        txt = f"alpha_h = {a:.3f}"
        f = a * (1.0 + 2.0 * psi) if (a < 0.0 and psi < 0.0) else a
        uniform, point = 0.95 + 0.05 * f, 0.90 + 0.10 * f
    if load == "uniform":
        cm, which = uniform, "uniform load"
    elif load == "point":
        cm, which = point, "concentrated load"
    else:
        cm, which = max(uniform, point), "the larger of uniform and concentrated load"
    return float(cm), f"Table B.3 {txt}, psi = {psi:.3f}, {which}"


def k_factors(cls: int, Cmy: float, Cmz: float, CmLT: float, lam_y: float, lam_z: float,
              ny: float, nz: float, torsion: bool) -> Dict[str, float]:
    """Interaction factors of EN 1993-1-1 Annex B for doubly symmetric I-sections, with
    ny = NEd / (chi_y NRk / gamma_M1) and nz = NEd / (chi_z NRk / gamma_M1).

    Table B.1 (members not susceptible to torsional deformations), class 1 and 2:
    kyy = Cmy (1 + (lam_y - 0.2) ny) <= Cmy (1 + 0.8 ny); kzz = Cmz (1 + (2 lam_z - 0.6) nz)
    <= Cmz (1 + 1.4 nz) (I-sections); kyz = 0.6 kzz; kzy = 0.6 kyy.
    Class 3: kyy = Cmy (1 + 0.6 lam_y ny) <= Cmy (1 + 0.6 ny); kzz = Cmz (1 + 0.6 lam_z nz)
    <= Cmz (1 + 0.6 nz); kyz = kzz; kzy = 0.8 kyy.
    Table B.2 (members susceptible to torsional deformations, torsion=True): kyy, kyz, kzz as
    Table B.1; kzy = 1 - c lam_z nz / (CmLT - 0.25) >= 1 - c nz / (CmLT - 0.25), with c = 0.1
    for class 1 and 2 and c = 0.05 for class 3; for class 1 and 2 with lam_z < 0.4:
    kzy = 0.6 + lam_z <= 1 - 0.1 lam_z nz / (CmLT - 0.25)."""
    if cls <= 2:
        kyy = Cmy * min(1.0 + (lam_y - 0.2) * ny, 1.0 + 0.8 * ny)
        kzz = Cmz * min(1.0 + (2.0 * lam_z - 0.6) * nz, 1.0 + 1.4 * nz)
        kyz, kzy, c = 0.6 * kzz, 0.6 * kyy, 0.1
    else:
        kyy = Cmy * min(1.0 + 0.6 * lam_y * ny, 1.0 + 0.6 * ny)
        kzz = Cmz * min(1.0 + 0.6 * lam_z * nz, 1.0 + 0.6 * nz)
        kyz, kzy, c = kzz, 0.8 * kyy, 0.05
    if torsion:
        first = 1.0 - c * lam_z * nz / (CmLT - 0.25)
        if cls <= 2 and lam_z < 0.4:
            kzy = min(0.6 + lam_z, first)
        else:
            kzy = max(first, 1.0 - c * nz / (CmLT - 0.25))
    return {"kyy": kyy, "kyz": kyz, "kzy": kzy, "kzz": kzz}


class EC3:
    """EN 1993-1-1:2005+A1:2014 member checks of doubly symmetric I and H sections (steps 3.3a:
    classification and cross-section resistance, 3.3b: member buckling, and 3.3c: member
    interaction 6.3.3 with Annex B; 3.3d: cross-section resistance with torsion 6.2.7; 3.3e: member
    buckling with torsion, EN 1993-6 (A.1)).

    Nationally determined parameters (defaults: the recommended values):
    gamma_M0: partial factor for resistance of cross-sections, 6.1(1) NOTE 2B (1.00);
    eta: shear area factor of EN 1993-1-5 5.1(2) NOTE 2, used in 6.2.6(3) and 6.2.6(6)
    (None: 1.20 for fy <= 460 N/mm2 and 1.00 above, as recommended there);
    gamma_M1: partial factor for resistance of members to instability, 6.1(1) NOTE 2B (1.00);
    ltb_method: "general" (6.3.2.2, Table 6.4, any section) or "rolled" (6.3.2.3, Table 6.5,
    rolled or equivalent welded sections, with the modification factor f of (6.58));
    lambda_LT0, beta_LT: 6.3.2.3(1) NOTE (recommended 0.4 and 0.75); lambda_LT0 is also the limit
    of 6.3.2.2(4) below which lateral-torsional buckling may be ignored.
    """

    name = "EN 1993-1-1:2005+A1:2014"
    basis = "EN1990"
    needs_torsion = True        # the framework gives the split of T (torsion.py)

    def __init__(self, gamma_M0: float = 1.0, eta: Optional[float] = None,
                 gamma_M1: float = 1.0, ltb_method: str = "general", lambda_LT0: float = 0.4,
                 beta_LT: float = 0.75):
        for k, v in (("gamma_M0", gamma_M0), ("eta", eta), ("gamma_M1", gamma_M1),
                     ("lambda_LT0", lambda_LT0), ("beta_LT", beta_LT)):
            if v is not None and not (math.isfinite(v) and v > 0.0):
                raise ValueError(f"EC3: {k} must be a positive number, got {v}")
        if ltb_method not in LTB_METHODS:
            raise ValueError(f"EC3: ltb_method '{ltb_method}' is not one of {LTB_METHODS}")
        self.gamma_M0 = float(gamma_M0)
        self.eta = None if eta is None else float(eta)
        self.gamma_M1 = float(gamma_M1)
        self.ltb_method = ltb_method
        self.lambda_LT0 = float(lambda_LT0)
        self.beta_LT = float(beta_LT)

    def parameters(self) -> Dict[str, object]:
        """Nationally determined parameters in use, for the design report."""
        return {"gamma_M0": self.gamma_M0, "gamma_M1": self.gamma_M1,
                "eta": "1.20 for fy <= 460 MPa, 1.00 above" if self.eta is None else self.eta,
                "ltb_method": self.ltb_method, "lambda_LT0": self.lambda_LT0, "beta_LT": self.beta_LT}

    def eta_for(self, fy: float) -> float:
        """EN 1993-1-5 5.1(2) NOTE 2: eta = 1.20 for steel grades up to S460, 1.00 above."""
        if self.eta is not None:
            return self.eta
        return 1.2 if fy <= 460.0 else 1.0

    # ------------------------------------------------------------------ input
    @staticmethod
    def _inputs(md: MemberData):
        s, m = md.section, md.material
        if s.get("shape") != "I" or not s.get("dims"):
            return None
        fy = m.get("fy")
        if fy is None or not fy > 0.0:
            raise ValueError(f"Frame '{md.frame}': material '{m.get('name')}' has no yield strength "
                             "fy; EN 1993-1-1 checks need it")
        missing = [k for k in ("A", "Wel2", "Wel3", "Wpl2", "Wpl3", "J") if s.get(k) is None]
        if missing:
            raise ValueError(f"Frame '{md.frame}': section '{s.get('name')}' has no "
                             f"{', '.join(missing)}; EN 1993-1-1 checks need them")
        d = s["dims"]
        try:
            g = IGeometry(d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"],
                          d.get("root_radius", 0.0) or 0.0)
        except KeyError as e:
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has no dimension "
                             f"{e.args[0]}") from None
        if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):
            raise ValueError(f"Frame '{md.frame}': I-section '{s.get('name')}' has inconsistent "
                             f"dimensions {d}")
        return g, float(fy)

    # ------------------------------------------------------------ resistances
    def shear_area_v2(self, g: IGeometry, area: float, fy: float) -> float:
        """Shear area for a load parallel to the web, EN 1993-1-1 6.2.6(3):
        (a) rolled I and H sections: Av = A - 2 b tf + (tw + 2 r) tf, but not less than eta hw tw;
        (d) welded I and H sections: Av = eta hw tw."""
        eta = self.eta_for(fy)
        if g.rolled:
            return max(area - 2.0 * g.b * g.tf + (g.tw + 2.0 * g.r) * g.tf, eta * g.hw * g.tw)
        return eta * g.hw * g.tw

    @staticmethod
    def shear_area_v3(g: IGeometry) -> float:
        """Shear area for a load parallel to the flanges: EN 1993-1-1 6.2.6(3)(f)
        Av = A - sum(hw tw), taken as the two flanges only, Av = 2 b tf (the fillets of rolled
        sections are left out, on the safe side; the same area as Schneider, "Bautabellen fuer
        Ingenieure", 21st edition 2014, used in SOFiSTiK verification benchmark DCE-EN13)."""
        return 2.0 * g.b * g.tf

    def plastic_shear(self, av: float, fy: float) -> float:
        """EN 1993-1-1 6.2.6(2) (6.18): Vpl,Rd = Av (fy / sqrt(3)) / gamma_M0."""
        return av * fy / math.sqrt(3.0) / self.gamma_M0

    def check_varying(self, md: MemberData, section) -> List[CheckResult]:
        """Stability of a member whose section varies along it, 6.3.4 (``ec3_varying.py``)."""
        from .ec3_varying import check_varying
        return check_varying(self, md, section)

    # ---------------------------------------------------------- member buckling
    def _member_checks(self, md: MemberData, g: IGeometry, fy: float, keep) -> None:
        """Member checks of EN 1993-1-1 6.3 for each design combination: flexural buckling about
        both axes and torsional buckling (6.3.1), lateral-torsional buckling (6.3.2), and uniform
        members in bending and axial compression (6.3.3, Annex B)."""
        s, m, d = md.section, md.material, md.design
        A, gm0, gm1 = s["A"], self.gamma_M0, self.gamma_M1
        E, G = m.get("E"), m.get("G")
        Iy, Iz, It = s.get("I3"), s.get("I2"), s["J"]
        missing = [k for k, v in (("material E", E), ("material G", G), ("I3", Iy), ("I2", Iz))
                   if v is None or not v > 0.0]
        no_data = (f"member buckling needs {', '.join(missing)}, which the member data does "
                   "not have")
        Iw = s.get("Iw")
        iw_note = "section Iw"
        if Iw is None and Iz is not None:
            Iw = Iz * (g.h - g.tf) ** 2 / 4.0        # NCCI SN003b-EN-EU section 2, Eq. (4)
            iw_note = "Iw = Iz (h - tf)^2 / 4 (NCCI SN003b Eq. (4))"
        Npl0 = A * fy / gm0
        Mpl_y = s["Wpl3"] * fy / gm0
        L = md.length
        Lcr_y = d.k_major * d.l_major * L
        Lcr_z = d.k_minor * d.l_minor * L
        L_lt = d.l_ltb * L                   # length between lateral restraints
        Lcr_T = d.k_ltb * L_lt               # torsional buckling length (restraint against twist)
        curves = flexural_curves(g)
        base = {"fy": fy, "gamma_M0": gm0, "gamma_M1": gm1}

        for combo in md.combinations:
            sts = md.forces(combo)
            if not sts:
                continue
            N = [st["P"] if abs(st["P"]) > ZERO * Npl0 else 0.0 for st in sts]
            My = [abs(st["M3"]) if abs(st["M3"]) > ZERO * Mpl_y else 0.0 for st in sts]
            Mz = [abs(st["M2"]) if abs(st["M2"]) > ZERO * s["Wpl2"] * fy / gm0 else 0.0
                  for st in sts]
            k_n = min(range(len(sts)), key=lambda k: N[k])     # most compressed station
            NEd = -N[k_n]
            k_m = max(range(len(sts)), key=lambda k: My[k])    # largest major axis moment
            MEd = My[k_m]
            # 6.3.3: compression together with bending about either axis, or bending about both
            # axes without compression (NEd = 0); the record is placed at the station of the
            # largest major (else minor) axis moment
            biaxial = MEd > 0.0 and max(Mz) > 0.0
            interaction = biaxial or (NEd > 0.0 and (MEd > 0.0 or max(Mz) > 0.0))
            k_i = k_m if MEd > 0.0 else max(range(len(sts)), key=lambda k: Mz[k])
            tor = md.torsion
            twisted = ((NEd > 0.0 or MEd > 0.0) and tor is not None and not tor.problem
                       and tor.T_max.get(combo, 0.0) > self._torque_noise(g, s, fy))

            if missing:
                names = (("flexural buckling major", "flexural buckling minor",
                          "torsional buckling") if NEd > 0.0 else ())
                for name in names:
                    keep(CheckResult.not_supported(name, "EN 1993-1-1 6.3.1", no_data,
                                                   values=dict(base), combination=combo,
                                                   station=sts[k_n].x))
                if MEd > 0.0 and not d.ltb_restrained:
                    keep(CheckResult.not_supported("lateral-torsional buckling",
                                                   "EN 1993-1-1 6.3.2", no_data,
                                                   values=dict(base), combination=combo,
                                                   station=sts[k_m].x))
                if interaction:
                    for name in INTERACTION:
                        keep(CheckResult.not_supported(name, "EN 1993-1-1 6.3.3", no_data,
                                                       values=dict(base), combination=combo,
                                                       station=sts[k_i].x))
                if twisted:
                    keep(CheckResult.not_supported(BUCKLING_TORSION, "EN 1993-6 Annex A", no_data,
                                                   values=dict(base), combination=combo,
                                                   station=sts[k_i].x))
                continue
            buckling = {}
            if NEd > 0.0:
                buckling = self._buckling_in_compression(g, fy, A, Iy, Iz, It, Iw, E, G, NEd,
                                                         Lcr_y, Lcr_z, Lcr_T, curves, base,
                                                         iw_note, keep, combo, sts[k_n].x)
            chi_lt: Optional[float] = 1.0
            chi_full, Mcr = 1.0, math.inf
            if MEd > 0.0 and not d.ltb_restrained:
                # (with ltb_restrained the user declared the member laterally restrained over its
                # whole length: 6.3.2 does not apply)
                chi_lt, chi_full, Mcr = self._ltb(md, s, d, g, fy, A, N, MEd, k_m, sts, E, G, Iz, It,
                                                  Iw, L_lt, iw_note, base, keep, combo)
            if interaction:
                self._interaction(md, g, fy, sts, N, My, Mz, NEd if NEd > 0.0 else 0.0, buckling,
                                  chi_lt, base, keep, combo, sts[k_i].x)
            if twisted:
                self._buckling_torsion(md, g, fy, sts, N, My, Mz, NEd if NEd > 0.0 else 0.0, buckling,
                                       chi_lt, chi_full, Mcr, base, keep, combo, sts[k_i].x)

    @staticmethod
    def _torque_noise(g: IGeometry, s, fy: float) -> float:
        """Torque below which T is numerical noise: 1e-6 of the elastic St Venant torsional resistance
        of the thin-walled open section."""
        return 1e-6 * fy / math.sqrt(3.0) * s["J"] / max(g.tf, g.tw)

    def _buckling_torsion(self, md, g: IGeometry, fy, sts, N, My, Mz, NEd, buckling, chi_lt, chi_full,
                          Mcr, base, keep, combo, x) -> None:
        """Member buckling together with torsion, for one combination.

        My,Ed: the largest along the member; Mz,Ed: the largest of Mz + phi My (SCI P385 section 3.2: the
        rotated section); Mw,Ed = B / (h - tf) with the largest bimoment along the whole straight line
        of frames. Mw,Rk = tf b^2 / 4 fy (class 1, 2) or tf b^2 / 6 fy (class 3) of one flange.

        - NEd = 0 (a tension force is left out, safe side), EN 1993-6:2007 (A.1) as SCI P385 section
          3.2: My / (chi_LT My,Rk / gamma_M1) + Cmz Mz / (Mz,Rk / gamma_M1)
          + kw kzw kalpha Mw / (Mw,Rk / gamma_M1) <= 1, with kw = 0.7 - 0.2 Mw / (Mw,Rk / gamma_M1),
          kzw = 1 - Mz / (Mz,Rk / gamma_M1), kalpha = 1 / (1 - My / Mcr). chi_LT is the calculated value
          also where 6.3.2.2(4) would let lateral-torsional buckling be ignored, as in SCI P385
          Example 1. The factors are kept at the values they have at full utilisation (kw >= 0.5,
          kzw >= 0) beyond it; My >= Mcr always fails.
        - NEd > 0: the warping term is disregarded for B / (B_Rk / gamma_M1) <= 0.035 (EN 1993-1-1:2022
          C.2(6) (C.7)); then the larger of (6.61) and (6.62) with the Mz above. Larger bimoments
          with compression are not supported."""
        s, d, gm1, tor = md.section, md.design, self.gamma_M1, md.torsion
        name = BUCKLING_TORSION
        kw = {"combination": combo, "station": x}
        a1 = "EN 1993-6 Annex A (A.1), SCI P385 section 3.2"
        c2 = "EN 1993-1-1:2022 C.2(6) (C.7)"
        clause = c2 if NEd > 0.0 else a1
        cls = max(classify(g, fy, s["A"], -N[k], My[k] > 0.0, True).cls for k in range(len(sts)))
        if cls == 4:
            keep(CheckResult.not_supported(name, clause, "class 4 cross-section at a station of the "
                                           "member: effective properties to EN 1993-1-5 are not "
                                           "supported", values=dict(base), **kw))
            return
        plastic = cls <= 2
        phi_my = [tor.stations[(combo, st.x)].phi * m for st, m in zip(sts, My)]
        Mz_t = [a + b for a, b in zip(Mz, phi_my)]
        Mw_Rk = g.tf * g.b ** 2 / (4.0 if plastic else 6.0) * fy
        B = max([tor.B_max.get(combo, 0.0)] + [tor.stations[(combo, st.x)].B for st in sts])
        Mw = B / (g.h - g.tf)
        mw = Mw / (Mw_Rk / gm1)
        # Cmz: the larger of the factors of the two parts of Mz + phi My
        xs = [st.x for st in sts]
        cms = [self._cm(m, xs, d.l_minor, d.braced_minor, "braced_minor") for m in (
            [st["M2"] for st in sts] if max(Mz) > 0.0 else None,
            [tor.stations[(combo, st.x)].phi * st["M3"] for st in sts] if max(phi_my) > 0.0 else None)
            if m is not None]
        cmz, note_z = max(cms, default=(1.0, "1.0: no moment"))
        vals = dict(base, **{"class": float(cls)}, B=B, Mw=Mw, Mw_Rk=Mw_Rk, warping=tor.ends)
        if NEd > 0.0:
            vals["bimoment limit"] = BIMOMENT_LIMIT
            vals["B / (B_Rk / gamma_M1)"] = mw
            if mw > BIMOMENT_LIMIT:
                keep(CheckResult.not_supported(
                    name, clause, f"compression with a bimoment of {100.0 * mw:.1f}% of its resistance, above "
                    f"the {100.0 * BIMOMENT_LIMIT:.1f}% that may be disregarded", values=vals, **kw))
                return
            found: List[CheckResult] = []
            self._interaction(md, g, fy, sts, N, My, Mz_t, NEd, buckling, chi_lt, base, found.append,
                              combo, x, cmz=(cmz, note_z))
            refused = [r for r in found if r.ratio is None]
            if refused:
                keep(CheckResult.not_supported(name, refused[0].clause, refused[0].reason, values=vals, **kw))
                return
            r = max(found, key=lambda r: r.ratio)
            keep(CheckResult(name, f"{r.clause}; Mz + phi My; warping term disregarded, {clause}", r.ratio,
                             None, None, dict(r.values, **vals), **kw))
            return
        MyRk = (s["Wpl3"] if plastic else s["Wel3"]) * fy
        MzRk = (s["Wpl2"] if plastic else s["Wel2"]) * fy
        MyEd, MzEd = max(My), max(Mz_t)
        my, mz = MyEd / (chi_full * MyRk / gm1), MzEd / (MzRk / gm1)
        kww, kzw = max(0.7 - 0.2 * mw, 0.5), max(1.0 - mz, 0.0)
        vals.update(My_Ed=MyEd, Mz_Ed=MzEd, My_Rk=MyRk, Mz_Rk=MzRk, chi_LT=chi_full, Cmz=cmz, kw=kww, kzw=kzw)
        if MyEd >= Mcr:
            ratio, note = max(my, MyEd / Mcr) + cmz * mz + mw, "; My,Ed >= Mcr: kalpha has no value, not stable"
        else:
            ka = 1.0 / (1.0 - MyEd / Mcr)
            ratio, note = my + cmz * mz + kww * kzw * ka * mw, ""
            vals["kalpha"] = ka
        if math.isfinite(Mcr):
            vals["Mcr"] = Mcr
        keep(CheckResult(name, f"{clause}{note}; Cmz {note_z}", ratio, None, None, vals, **kw))

    def _ltb(self, md, s, d, g, fy, A, N, MEd, k_m, sts, E, G, Iz, It, Iw, L_lt, iw_note, base,
             keep, combo) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """Lateral-torsional buckling, 6.3.2, of one combination. Returns chi_LT (chi_LT,mod for
        6.3.2.3), 1.0 when 6.3.2.2(4) lets it be ignored; the calculated chi_LT in every case; and
        Mcr. All None when not supported."""
        gm0, gm1 = self.gamma_M0, self.gamma_M1
        kw = {"combination": combo, "station": sts[k_m].x}
        name = "lateral-torsional buckling"
        # minor axis bending would only mark the flange as compressed, which major axis
        # bending already does
        c = classify(g, fy, A, -N[k_m], True, False)
        if c.cls == 4:
            keep(CheckResult.not_supported(
                name, "6.3.2.1(3)", "class 4 cross-section: Weff,y (EN 1993-1-5) is not "
                "supported", values=dict(base), **kw))
            return None, None, None
        if (md.cantilever or any(md.free_ends)) and d.C1 is None:
            keep(CheckResult.not_supported(
                name, "6.3.2.2(2)", "one end is free (cantilever): Mcr of NCCI SN003b is for a length held laterally at both ends. "
                "Give C1 and the length for it (l_ltb) in Assign > Frame > Design Data, with the height of the load taken into account, or "
                "mark the member as restrained",
                values=dict(base), **kw))
            return None, None, None
        Wy = s["Wpl3"] if c.cls <= 2 else s["Wel3"]          # 6.3.2.1(3)
        C1, c1_note, psi = self._c1(d, sts)
        Mcr = mcr_doubly_symmetric(E, G, Iz, It, Iw, L_lt, C1, k=d.k_ltb)
        lam = math.sqrt(Wy * fy / Mcr)                     # 6.3.2.2(1)
        vals = dict(base, **c.values(), W=Wy, Mcr=Mcr, C1=C1, L=L_lt, k=d.k_ltb,
                    lambda_LT=lam, lambda_LT0=self.lambda_LT0)
        curve = ltb_curve(g, self.ltb_method)
        alpha, more = ALPHA[curve], {}
        if self.ltb_method == "general":
            chi = chi_flexural(lam, alpha)                 # 6.3.2.2(1) (6.56)
            clause = f"6.3.2.1 (6.54), (6.55); 6.3.2.2 (6.56), Table 6.4 curve {curve}"
        else:
            chi0 = chi_lt_rolled(lam, alpha, self.lambda_LT0, self.beta_LT)
            # Table 6.6 kc only for a linear diagram between lateral restraints; for any
            # other diagram f = 1 (no modification, on the safe side)
            kc = kc_linear(psi) if psi is not None else 1.0
            f = f_factor(kc, lam)
            chi = min(chi0 / f, 1.0)                       # 6.3.2.3(2) (6.58)
            more = dict(chi_LT_6_57=chi0, kc=kc, f=f, beta_LT=self.beta_LT)
            clause = (f"6.3.2.1 (6.54), (6.55); 6.3.2.3 (6.57), (6.58), Table 6.5 "
                      f"curve {curve}")
        if lam <= self.lambda_LT0 or MEd <= self.lambda_LT0 ** 2 * Mcr:
            Mc = Wy * fy / gm0
            keep(CheckResult(name, "6.3.2.2(4): lateral-torsional buckling may be "
                             f"ignored; cross-section check 6.2.5; Mcr NCCI SN003b Eq. "
                             f"(1), C1 {c1_note}, {iw_note}", MEd / Mc, MEd, Mc, vals, **kw))
            return 1.0, chi, Mcr
        Mb = chi * Wy * fy / gm1                           # 6.3.2.1(3) (6.55)
        vals.update(more, alpha_LT=alpha, chi_LT=chi)
        keep(CheckResult(name, f"{clause}; Mcr NCCI SN003b Eq. (1), C1 {c1_note}, "
                         f"{iw_note}", MEd / Mb, MEd, Mb, vals, **kw))
        return chi, chi, Mcr

    def _interaction(self, md, g, fy, sts, N, My, Mz, NEd, buckling, chi_lt, base, keep, combo,
                     x, cmz: Optional[Tuple[float, str]] = None) -> None:
        """Uniform members in bending and axial compression, 6.3.3(4) (6.61) and (6.62), with
        the interaction factors of Annex B (method 2) for one combination.

        NEd, My,Ed, Mz,Ed: the largest values along the member. Class: the least favourable
        class over the stations under their own N + M (EN 1993-1-1 gives no rule for a class
        that varies along the member). chi_y, chi_z: flexural buckling 6.3.1 (1.0 where
        6.3.1.2(4) lets buckling be ignored); chi_LT: 6.3.2 (1.0 where 6.3.2.2(4) lets it be
        ignored, and for a member declared laterally restrained, which uses Table B.1).

        NEd = 0 (no compression, bending about both axes): the terms in NEd vanish and flexural
        buckling is not needed. (6.62) with kzy = 1 is then EN 1993-6:2007 (A.1) without torsion;
        kzy = 1 is used at every slenderness, not the lower Table B.2 value for lambda_z < 0.4, as
        (A.1) has no such reduction.

        cmz: Cmz and its note when Mz is not the moment M2 of the stations (torsion)."""
        s, d, A, gm1 = md.section, md.design, md.section["A"], self.gamma_M1
        kw = {"combination": combo, "station": x}
        clause = "6.3.3(4) (6.61), (6.62), Annex B"
        axial = NEd > 0.0

        def refuse(reason):
            for name in INTERACTION:
                keep(CheckResult.not_supported(name, clause, reason, values=dict(base), **kw))

        cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] > 0.0).cls
                  for k in range(len(sts)))
        if cls == 4:
            return refuse("class 4 cross-section at a station of the member under its N + M: "
                          "Aeff, Weff and the additional moments of 6.3.3(4) (EN 1993-1-5) are "
                          "not supported")
        # without compression every term with chi or lambda is multiplied by NEd = 0; lambda = 1.0
        # only keeps k_factors out of its row for lambda_z < 0.4 (see the docstring)
        chi_y, lam_y = buckling["flexural buckling major"] if axial else (1.0, 1.0)
        chi_z, lam_z = buckling["flexural buckling minor"] if axial else (1.0, 1.0)
        # both flexural modes are refused together (class 4 in compression, or no curve in
        # Table 6.2); chi_LT is never None here: lateral-torsional buckling is refused only for
        # class 4 at the station of the largest moment, which the class above already refuses
        if chi_y is None:
            return refuse("flexural buckling (6.3.1) of this member is not supported, so chi_y "
                          "and chi_z are not known")
        xs = [st.x for st in sts]
        torsion = not d.ltb_restrained
        cmy, note_y = self._cm([st["M3"] for st in sts], xs, d.l_major, d.braced_major,
                               "braced_major")
        cmz, note_z = cmz or self._cm([st["M2"] for st in sts], xs, d.l_minor, d.braced_minor,
                                      "braced_minor")
        cmlt, note_lt = self._cm([st["M3"] for st in sts], xs, d.l_ltb, True, "")
        NRk = A * fy                                                    # Table 6.7
        plastic = cls <= 2
        MyRk = (s["Wpl3"] if plastic else s["Wel3"]) * fy
        MzRk = (s["Wpl2"] if plastic else s["Wel2"]) * fy
        ny = NEd / (chi_y * NRk / gm1)
        nz = NEd / (chi_z * NRk / gm1)
        k = k_factors(cls, cmy, cmz, cmlt, lam_y, lam_z, ny, nz, torsion)
        MyEd, MzEd = max(My), max(Mz)
        my = MyEd / (chi_lt * MyRk / gm1)
        mz = MzEd / (MzRk / gm1)
        vals = dict(base, **{"class": float(cls)}, NEd=NEd, My_Ed=MyEd, Mz_Ed=MzEd, NRk=NRk,
                    My_Rk=MyRk, Mz_Rk=MzRk, chi_LT=chi_lt, n_y=ny, n_z=nz, Cmy=cmy, Cmz=cmz, **k)
        if axial:
            vals.update(chi_y=chi_y, chi_z=chi_z, lambda_y=lam_y, lambda_z=lam_z)
        table = "Table B.2" if torsion else "Table B.1 (laterally restrained member)"
        notes = f"Cmy {note_y}; Cmz {note_z}"
        if not axial:
            notes = "NEd = 0" + (", EN 1993-6 (A.1) without torsion" if torsion else "") + "; " + notes
        if torsion:
            vals["CmLT"] = cmlt
            notes += f"; CmLT {note_lt}"
        for name, eq, ratio in (
                ("interaction (6.61)", "(6.61)", ny + k["kyy"] * my + k["kyz"] * mz),
                ("interaction (6.62)", "(6.62)", nz + k["kzy"] * my + k["kzz"] * mz)):
            keep(CheckResult(name, f"6.3.3(4) {eq}; Annex B {table}; {notes}", ratio, None, None,
                             vals, **kw))

    @staticmethod
    def _cm(m, xs, l_ratio, braced, field) -> Tuple[float, str]:
        """Cm of Table B.3 over the segment between braced points: the whole member when the
        unbraced length ratio is 1; 1.0 (the largest value of Table B.3) when the member has
        intermediate braced points, whose positions the design data do not give, when it is only a
        part of a longer unbraced length (ratio > 1), or when the diagram does not fit Table B.3. Not braced against sway (braced False): at least 0.9,
        the Table B.3 value for a sway buckling mode."""
        if l_ratio < 1.0:
            cm, note = 1.0, "1.0: intermediate braced points (safe side)"
        elif l_ratio > 1.0 + PART_TOL:
            cm, note = 1.0, "1.0: the unbraced length is longer than this frame (safe side)"
        else:
            cm, note = cm_table_b3(m, xs)
            if cm is None:
                cm, note = 1.0, f"1.0: {note} (safe side)"
        if not braced and cm < 0.9:
            cm, note = 0.9, (f"0.9: sway buckling mode not excluded (FrameDesign.{field} "
                             f"False), Table B.3; {note}")
        return cm, note

    def _buckling_in_compression(self, g, fy, A, Iy, Iz, It, Iw, E, G, NEd, Lcr_y, Lcr_z, Lcr_T,
                                 curves, base, iw_note, keep, combo, x) -> Dict[str, tuple]:
        """Flexural buckling about both axes and torsional buckling, 6.3.1, of one combination.
        Returns (chi, lambda_bar) for each mode: chi = 1.0 where 6.3.1.2(4) lets buckling be
        ignored, (None, None) where the mode is not supported."""
        kw = {"combination": combo, "station": x}
        c = classify(g, fy, A, NEd, False, False)          # class under compression alone
        cv = c.values()
        modes = (("flexural buckling major", math.pi ** 2 * E * Iy / Lcr_y ** 2, Lcr_y, 0,
                  "6.3.1.3 (6.50)"),
                 ("flexural buckling minor", math.pi ** 2 * E * Iz / Lcr_z ** 2, Lcr_z, 1,
                  "6.3.1.3 (6.50)"),
                 ("torsional buckling", ncr_torsional(E, G, A, Iy, Iz, It, Iw, Lcr_T), Lcr_T, 1,
                  "6.3.1.4 (6.52)"))
        out: Dict[str, tuple] = {}
        for name, Ncr, Lcr, axis, lam_eq in modes:
            out[name] = (None, None)
            if c.cls == 4:
                keep(CheckResult.not_supported(
                    name, "6.3.1.1(3) (6.48)", "class 4 cross-section in compression: Aeff "
                    "(EN 1993-1-5) is not supported", values=dict(base), **kw))
                continue
            if curves is None:
                keep(CheckResult.not_supported(
                    name, "6.3.1.2 Table 6.2", "rolled I-section with h/b > 1.2 and tf > 100 mm "
                    "has no buckling curve in Table 6.2", values=dict(base), **kw))
                continue
            lam = math.sqrt(A * fy / Ncr)
            vals = dict(base, **cv, A=A, Ncr=Ncr, Lcr=Lcr, lambda_bar=lam)
            src = f"; Ncr,T NCCI SN001, {iw_note}" if name == "torsional buckling" else ""
            if lam <= 0.2 or NEd <= 0.04 * Ncr:
                Nc = A * fy / self.gamma_M0
                keep(CheckResult(name, "6.3.1.2(4): buckling effects may be ignored; "
                                 f"cross-section check 6.2.4{src}", NEd / Nc, NEd, Nc, vals,
                                 **kw))
                out[name] = (1.0, lam)
                continue
            curve = curves[axis]          # 6.3.1.4(1): torsional buckling uses the z-z curve
            chi = chi_flexural(lam, ALPHA[curve])
            Nb = chi * A * fy / self.gamma_M1                  # 6.3.1.1(3) (6.47)
            vals.update(alpha=ALPHA[curve], chi=chi)
            keep(CheckResult(name, f"6.3.1.1 (6.46), (6.47); {lam_eq}; 6.3.1.2 (6.49), "
                             f"Table 6.2 curve {curve}{src}", NEd / Nb, NEd, Nb, vals, **kw))
            out[name] = (chi, lam)
        return out

    @staticmethod
    def _c1(d, sts: List[StationForces]) -> Tuple[float, str, Optional[float]]:
        """C1 and the end moment ratio psi of the major axis moment diagram of one combination.
        psi is returned only when the diagram is linear over the length between lateral
        restraints (here: the whole member, l_ltb = 1); it is also used for kc (Table 6.6). With
        l_ltb > 1 the frame is a part of a longer unbraced beam whose diagram is not known here.
        C1: the user's value; else NCCI SN003b Table 3.1 for a linear diagram; else 1.0, which
        SCI P363 (2015) note 8.1(b) states is conservative."""
        psi = None
        part = d.l_ltb > 1.0 + PART_TOL
        if d.l_ltb >= 1.0 and not part and len(sts) >= 2:
            x0, x1 = sts[0].x, sts[-1].x
            m0, m1 = sts[0]["M3"], sts[-1]["M3"]
            peak = max(abs(st["M3"]) for st in sts)      # > 0: called only when MEd > 0
            linear = all(
                abs(st["M3"] - (m0 + (m1 - m0) * (st.x - x0) / (x1 - x0))) <= 1e-6 * peak
                for st in sts)
            if linear:
                big, small = (m0, m1) if abs(m0) >= abs(m1) else (m1, m0)
                psi = small / big
        if d.C1 is not None:
            return d.C1, "given in the design data", psi
        if psi is not None:
            return c1_end_moments(psi), f"NCCI SN003b Table 3.1, psi = {psi:.3f}", psi
        if part:
            return 1.0, ("1.0: the unbraced length is longer than this frame (safe side, SCI P363 note "
                         "8.1(b)); give C1 of the whole beam in the design data"), psi
        if d.l_ltb < 1.0:
            return 1.0, "1.0: intermediate lateral restraints (safe side, SCI P363 note 8.1(b))", psi
        return 1.0, "1.0: moment diagram not linear (safe side, SCI P363 note 8.1(b))", psi

    # --------------------------------------------------------- bending and torsion, 6.2.7
    @staticmethod
    def _section_load_ratio(n: float, my: float, mz: float, a: float, web_n: float) -> float:
        """Load ratio u of a class 1 or 2 section under axial force and biaxial bending: the forces
        divided by u just satisfy 6.2.9.1 ((6.41) with (6.33) to (6.38)). n = NEd / Npl,Rd,
        my = My / Mpl,y,Rd, mz = Mz / Mpl,z,Rd; a as 6.2.9.1(5); web_n = hw tw fy / (gamma_M0
        Npl,Rd). Never above the linear sum 6.2.1(7) (6.2), which is always allowed."""
        def allowed(u):
            nn, y, z = n / u, my / u, mz / u
            if nn >= 1.0:
                return False
            my_n = 1.0 if nn <= min(0.25, 0.5 * web_n) else min((1.0 - nn) / (1.0 - 0.5 * a), 1.0)
            mz_n = 1.0 if nn <= max(web_n, a) else 1.0 - ((nn - a) / (1.0 - a)) ** 2
            return (y / my_n) ** 2 + (z / mz_n) ** max(5.0 * nn, 1.0) <= 1.0

        hi = n + my + mz                                  # 6.2.1(7) (6.2)
        lo = max(n, my, mz)
        if hi <= 0.0:
            return 0.0
        for _ in range(60):                               # hi stays on the allowed side
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if allowed(mid) else (mid, hi)
        return hi

    def _bending_torsion(self, g: IGeometry, s, fy, A, a, N, My, Mz, tor: StationTorsion, c, class4,
                         high_z, high_y, web_buckling, My_c, common, kw) -> CheckResult:
        """Bending, axial force and the bimoment of warping torsion at one station.

        The section is turned by phi, so My has the component phi My about the minor axis (SCI P385
        section 3.1.1). The moment in one flange is Mw = B / (h - tf).

        - Class 1 and 2, N = 0, SCI P385 section 3.1.2, from 6.2.9.1(6) (6.41):
          (My / My,Rd)^2 + Mz / Mpl,z,Rd + Mw / Mpl,f,Rd <= 1, Mpl,f,Rd = tf b^2 / 4 fy / gamma_M0
          (EN 1993-1-1:2022 8.2.7(7), W_pl,B = 0.25 tf b^2 (h - tf)). For Mz = 0 this is
          EN 1993-1-1:2022 (8.29). With high shear My,Rd = My,V,Rd of 6.2.8(5), as (8.38), (8.39)
          of the 2022 edition.
        - Class 1 and 2, N != 0: u + Mw / Mpl,f,Rd <= 1 with u the load ratio of 6.2.9.1. Not a
          printed formula: by the static theorem of plasticity the section carries the sum of two force
          sets each reduced so that the two shares add up to 1 (the set of forces a section
          carries is convex), so it is as safe as 6.2.9.1 itself. It is never more severe than the linear criterion
          EN 1993-1-1:2022 (C.8). Approved by the user 2026-12-23.
        - Class 3: elastic stress at the flange tip, 6.2.7(5) and 6.2.9.2(1) (6.42), with
          Mw / (tf b^2 / 6) (SCI P385 section 3.1.1); St Venant and warping shear are zero there."""
        name = "bending + torsion"
        gm0 = self.gamma_M0
        Mz_t = Mz + tor.phi * My
        Mw = tor.B / (g.h - g.tf)
        vals = dict(common, N=abs(N), My=My, Mz=Mz, phi=tor.phi, Mz_total=Mz_t, B=tor.B, Mw=Mw,
                    **c.values())
        if c.cls == 4:
            return CheckResult.not_supported(name, "6.2.7", class4, **kw)
        if web_buckling or high_y or (high_z and (N != 0.0 or c.cls == 3)):
            why = ("a web prone to shear buckling (6.2.6(6))" if web_buckling else
                   "VEd > 0.5 Vpl,T,Rd parallel to the flanges" if high_y else
                   "VEd > 0.5 Vpl,T,Rd and axial force or a class 3 section")
            return CheckResult.not_supported(
                name, "6.2.7, 6.2.10", f"bending with torsion and {why} is not supported", **kw)
        if c.cls == 3:
            Wf = g.tf * g.b ** 2 / 6.0
            sx = abs(N) / A + My / s["Wel3"] + Mz_t / s["Wel2"] + Mw / Wf
            return CheckResult(name, "6.2.7(5), 6.2.9.2(1) (6.42) with the warping stress, SCI P385 "
                               "section 3.1.1", sx / (fy / gm0), sx, fy / gm0,
                               dict(vals, W_flange=Wf), **kw)
        Mpl_f = g.tf * g.b ** 2 / 4.0 * fy / gm0
        Mpl_z = s["Wpl2"] * fy / gm0
        vals["Mpl_f_Rd"] = Mpl_f
        if N == 0.0:
            r = (My / My_c) ** 2 + Mz_t / Mpl_z + Mw / Mpl_f
            return CheckResult(name, "6.2.7(6), 6.2.9.1(6) (6.41) with the flange moment of warping, "
                               "SCI P385 section 3.1.2", r, None, None, dict(vals, My_Rd=My_c), **kw)
        Npl = A * fy / gm0
        u = self._section_load_ratio(abs(N) / Npl, My / (s["Wpl3"] * fy / gm0), Mz_t / Mpl_z, a,
                                     g.hw * g.tw / A)
        return CheckResult(name, "6.2.7(6), load ratio of 6.2.9.1 plus Mw / Mpl,f,Rd (static theorem "
                           "of plasticity; EN 1993-1-1:2022 (C.8) is the linear form)",
                           u + Mw / Mpl_f, None, None, dict(vals, load_ratio=u), **kw)

    # ------------------------------------------------------------------ checks
    def check_member(self, md: MemberData) -> List[CheckResult]:
        inp = self._inputs(md)
        if inp is None:
            return [CheckResult.not_supported(
                "section", "EN 1993-1-1 6.2",
                f"section shape {md.section.get('shape')!r} is not supported by the EC3 checks "
                "(only doubly symmetric I/H sections with their dimensions, shape 'I')")]
        g, fy = inp
        r = self._resistances(md.section, g, fy)
        best: Dict[str, CheckResult] = {}
        unsupported: Dict[str, CheckResult] = {}

        def keep(res: CheckResult):
            if res.ratio is None:
                unsupported.setdefault(res.name, res)
            elif res.name not in best or res.ratio > best[res.name].ratio:
                best[res.name] = res

        for st in md.stations:
            self._station(md, r, st, keep)
        if not md.section_only:
            self._member_checks(md, g, fy, keep)
        return self._in_order(best, unsupported)

    def _resistances(self, s, g, fy: float) -> SimpleNamespace:
        """Values of the cross-section that are the same at every station."""
        A, gm0 = s["A"], self.gamma_M0
        eta = self.eta_for(fy)
        eps = epsilon(fy)

        Npl = A * fy / gm0                                   # 6.2.3(2)a (6.6), 6.2.4(2) (6.10)
        Mpl_y, Mel_y = s["Wpl3"] * fy / gm0, s["Wel3"] * fy / gm0   # 6.2.5(2) (6.13), (6.14)
        Mpl_z, Mel_z = s["Wpl2"] * fy / gm0, s["Wel2"] * fy / gm0
        Av2, Av3 = self.shear_area_v2(g, A, fy), self.shear_area_v3(g)
        Vpl2_0, Vpl3_0 = self.plastic_shear(Av2, fy), self.plastic_shear(Av3, fy)
        Aw = g.hw * g.tw
        a = min((A - 2.0 * g.b * g.tf) / A, 0.5)             # 6.2.9.1(5)
        web_shear_buckling = g.hw / g.tw > 72.0 * eps / eta  # 6.2.6(6) (6.22)
        T_noise = self._torque_noise(g, s, fy)
        common = {"fy": fy, "gamma_M0": gm0}
        return SimpleNamespace(g=g, fy=fy, s=s, A=A, gm0=gm0, eta=eta, eps=eps, Npl=Npl, Mpl_y=Mpl_y, Mel_y=Mel_y,
                               Mpl_z=Mpl_z, Mel_z=Mel_z, Av2=Av2, Av3=Av3, Vpl2_0=Vpl2_0, Vpl3_0=Vpl3_0,
                               Aw=Aw, a=a, web_shear_buckling=web_shear_buckling, T_noise=T_noise, common=common)

    def _station(self, md: MemberData, r, st, keep) -> None:
        """Cross-section checks 6.2 at one station."""
        g, fy, s, A, Npl, Mpl_y, Mpl_z, Vpl2_0, Vpl3_0 = r.g, r.fy, r.s, r.A, r.Npl, r.Mpl_y, r.Mpl_z, r.Vpl2_0, r.Vpl3_0
        a, web_shear_buckling = r.a, r.web_shear_buckling
        common = r.common
        P, V2, V3, M2, M3 = (st[k] for k in ("P", "V2", "V3", "M2", "M3"))
        kw = {"combination": st.combination, "station": st.x}
        N = 0.0 if abs(P) <= ZERO * Npl else P
        My = 0.0 if abs(M3) <= ZERO * Mpl_y else abs(M3)
        Mz = 0.0 if abs(M2) <= ZERO * Mpl_z else abs(M2)
        Vz, Vy = abs(V2), abs(V3)
        tor, red2, red3, Vy = self._torsion(md, r, st, Vy, keep, kw)
        Vpl2, Vpl3 = red2 * Vpl2_0, red3 * Vpl3_0
        # the flange moments of warping torsion bend the flanges as Mz does
        c = classify(g, fy, A, -N, My > 0.0, Mz > 0.0 or tor is not None)
        cv = c.values()
        class4 = (f"class 4 cross-section (Table 5.2: {'web' if c.web == 4 else 'flange'} "
                  "c/t above the class 3 limit); effective properties to EN 1993-1-5 are not "
                  "supported")

        # axial force
        if N > 0.0:
            keep(CheckResult("tension", "6.2.3(2)a (6.6), gross section; net section "
                             "6.2.3(2)b not checked (no hole data)", N / Npl, N, Npl,
                             dict(common, A=A), **kw))
        elif N < 0.0:
            if c.cls == 4:
                keep(CheckResult.not_supported("compression", "6.2.4(2) (6.11)", class4, **kw))
            else:
                keep(CheckResult("compression", "6.2.4(2) (6.10)", -N / Npl, -N, Npl,
                                 dict(common, A=A, **cv), **kw))

        if min(red2, red3) <= 0.0:
            for name in ("shear V2", "shear V3", "bending + torsion"):
                keep(CheckResult.not_supported(
                    name, "6.2.7(9) (6.26)", "the St Venant shear stress exceeds "
                    "1.25 fy / sqrt(3): no shear resistance is left", **kw))
            return
        self._shear(r, Vz, Vy, Vpl2, Vpl3, tor, keep, kw)
        high_z = Vz > 0.5 * Vpl2 and not web_shear_buckling
        high_y = Vy > 0.5 * Vpl3
        My_c = self._bending_major(r, c, class4, My, Vz, Vpl2, high_z, keep, kw)
        self._bending_minor(r, c, class4, Mz, Vy, Vpl3, high_y, keep, kw)
        if tor is not None:
            keep(self._bending_torsion(g, s, fy, A, a, N, My, Mz, tor, c, class4, high_z, high_y,
                                       web_shear_buckling and Vz > 0.0, My_c, common, kw))

        if (My > 0.0 and Mz > 0.0) or (N != 0.0 and (My > 0.0 or Mz > 0.0)):
            self._axial_bending(r, c, class4, N, My, Mz, Vz, high_z or high_y, keep, kw)

    def _torsion(self, md: MemberData, r, st, Vy, keep, kw):
        """Torsion 6.2.7: (torsion at the station or None, factors of the shear resistances for V2 and V3, V3 with the flange shear of the
        warping torque)."""
        g, fy, s, gm0, T_noise = r.g, r.fy, r.s, r.gm0, r.T_noise
        common = r.common
        T = st["T"]
        tor = None
        # torsion at a station, also where only the bimoment of a neighbouring torque acts
        T_line = 0.0 if md.torsion is None else md.torsion.T_max.get(st.combination, 0.0)
        if max(abs(T), T_line) > T_noise:
            if md.torsion is None:
                keep(CheckResult.not_supported(
                    "torsion", "EN 1993-1-1 6.2.7",
                    "torsion (T != 0) is not supported by the EC3 checks", **kw))
            elif md.torsion.problem:
                keep(CheckResult.not_supported(
                    "torsion", "EN 1993-1-1 6.2.7(3)",
                    f"torsion (T != 0): {md.torsion.problem}", **kw))
            else:
                tor = md.torsion.stations[(st.combination, st.x)]
        if tor is not None:
            # 6.2.7(5): yield criterion 6.2.1(5) (6.1) for the St Venant shear stress alone,
            # tau = Tt t / It (SCI P385 example 1, section 1.6.2)
            fvd = fy / math.sqrt(3.0) / gm0
            tau_f, tau_w = tor.Tt * g.tf / s["J"], tor.Tt * g.tw / s["J"]
            tau = max(tau_f, tau_w)
            keep(CheckResult(
                "torsion", "6.2.7(5), 6.2.1(5) (6.1), St Venant shear stress; split of T "
                "6.2.7(3), elastic theory (SCI P385)", tau / fvd, tau, fvd,
                dict(common, T=abs(T), Tt=tor.Tt, Tw=tor.Tw, B=tor.B, phi=tor.phi,
                     warping=md.torsion.ends), **kw))
            # 6.2.7(9) (6.25), (6.26) with tau in the web for V2, in the flanges for V3
            red2 = math.sqrt(max(1.0 - tau_w / (1.25 * fvd), 0.0))
            red3 = math.sqrt(max(1.0 - tau_f / (1.25 * fvd), 0.0))
            # each flange carries the shear Tw / (h - tf) of the warping torque
            Vy = Vy + 2.0 * tor.Tw / (g.h - g.tf)
        else:
            red2 = red3 = 1.0
        return tor, red2, red3, Vy

    def _shear(self, r, Vz, Vy, Vpl2, Vpl3, tor, keep, kw) -> None:
        """Shear 6.2.6."""
        g, eta, eps, Av2, Av3, web_shear_buckling = r.g, r.eta, r.eps, r.Av2, r.Av3, r.web_shear_buckling
        common = r.common
        red_eq = "; Vpl,T,Rd 6.2.7(9) (6.25), (6.26)" if tor is not None else ""
        if web_shear_buckling:
            keep(CheckResult.not_supported(
                "shear V2", "6.2.6(6) (6.22)",
                f"hw/tw = {g.hw / g.tw:.1f} > 72 eps/eta = {72.0 * eps / eta:.1f}: shear "
                "buckling of the web (EN 1993-1-5 section 5) is not supported", **kw))
        else:
            keep(CheckResult("shear V2", "6.2.6(1) (6.17), (6.18); Av 6.2.6(3)"
                             + ("a" if g.rolled else "d") + red_eq, Vz / Vpl2, Vz, Vpl2,
                             dict(common, Av=Av2, eta=eta, **{"hw/tw": g.hw / g.tw}), **kw))
        keep(CheckResult("shear V3", "6.2.6(1) (6.17), (6.18); Av 6.2.6(3)f" + red_eq
                         + (", with the flange shear of the warping torque" if tor is not None
                            else ""), Vy / Vpl3, Vy, Vpl3, dict(common, Av=Av3), **kw))

    def _bending_major(self, r, c, class4, My, Vz, Vpl2, high_z, keep, kw) -> Optional[float]:
        """Bending M3 with shear, 6.2.5 and 6.2.8: the resistance, or None where it is not supported."""
        g, fy, s, gm0, Mpl_y, Mel_y, Aw, web_shear_buckling = r.g, r.fy, r.s, r.gm0, r.Mpl_y, r.Mel_y, r.Aw, r.web_shear_buckling
        common = r.common
        if c.cls == 4:
            keep(CheckResult.not_supported("bending M3", "6.2.5(2) (6.15)", class4, **kw))
            return None
        rho_z = (2.0 * Vz / Vpl2 - 1.0) ** 2 if high_z else 0.0     # 6.2.8(4)
        cv = c.values()
        plastic = c.cls <= 2
        Mc_y = Mpl_y if plastic else Mel_y
        eq = "(6.13)" if plastic else "(6.14)"
        My_c: Optional[float] = None
        if web_shear_buckling and Vz > 0.0 and My > 0.0:
            keep(CheckResult.not_supported(
                "bending M3", "6.2.8", "bending with shear when the web is prone to shear "
                "buckling (6.2.6(6)) is not supported", **kw))
        elif high_z and not plastic:
            keep(CheckResult.not_supported(
                "bending M3", "6.2.8(3)", "major axis bending of a class 3 section with "
                "VEd > 0.5 Vpl,Rd is not supported", **kw))
        elif high_z:
            # 6.2.8(5) (6.30), I-section with equal flanges, major axis bending
            My_c = min((s["Wpl3"] - rho_z * Aw ** 2 / (4.0 * g.tw)) * fy / gm0, Mc_y)
            keep(CheckResult("bending M3", "6.2.8(5) (6.30), VEd > 0.5 Vpl,Rd (6.2.8(2))",
                             My / My_c, My, My_c,
                             dict(common, rho=rho_z, Aw=Aw, V2=Vz, Vpl_Rd=Vpl2, **cv), **kw))
        else:
            My_c = Mc_y
            keep(CheckResult("bending M3", f"6.2.5(2) {eq}; VEd <= 0.5 Vpl,Rd (6.2.8(2))",
                             My / My_c, My, My_c,
                             dict(common, W=s["Wpl3"] if plastic else s["Wel3"], V2=Vz,
                                  Vpl_Rd=Vpl2, **cv), **kw))
        return My_c

    def _bending_minor(self, r, c, class4, Mz, Vy, Vpl3, high_y, keep, kw) -> None:
        """Bending M2 with shear, 6.2.5 and 6.2.8."""
        g, fy, s, gm0, Mpl_z, Mel_z = r.g, r.fy, r.s, r.gm0, r.Mpl_z, r.Mel_z
        common = r.common
        if c.cls == 4:
            keep(CheckResult.not_supported("bending M2", "6.2.5(2) (6.15)", class4, **kw))
            return
        rho_y = (2.0 * Vy / Vpl3 - 1.0) ** 2 if high_y else 0.0     # 6.2.8(4)
        cv = c.values()
        plastic = c.cls <= 2
        Mc_z = Mpl_z if plastic else Mel_z
        eq = "(6.13)" if plastic else "(6.14)"
        if high_y and not plastic:
            keep(CheckResult.not_supported(
                "bending M2", "6.2.8(3)", "minor axis bending of a class 3 section with "
                "VEd > 0.5 Vpl,Rd is not supported", **kw))
        elif high_y:
            # 6.2.8(3): reduced yield strength (1 - rho) fy for the shear area, here the
            # two flanges (Av = 2 b tf, see shear_area_v3): their part of the modulus,
            # tf b^2 / 2, is reduced (SOFiSTiK DCE-EN13, tests/test_design_ec3.py)
            W_f = g.tf * g.b ** 2 / 2.0
            Mz_c = Mc_z - rho_y * W_f * fy / gm0
            keep(CheckResult("bending M2", f"6.2.8(3), (6.29); 6.2.5(2) {eq}", Mz / Mz_c,
                             Mz, Mz_c, dict(common, rho=rho_y, W_flanges=W_f, V3=Vy,
                                            Vpl_Rd=Vpl3, **cv),
                             **kw))
        else:
            Mz_c = Mc_z
            keep(CheckResult("bending M2", f"6.2.5(2) {eq}; VEd <= 0.5 Vpl,Rd (6.2.8(2))",
                             Mz / Mz_c, Mz, Mz_c,
                             dict(common, W=s["Wpl2"] if plastic else s["Wel2"], V3=Vy,
                                  Vpl_Rd=Vpl3, **cv), **kw))

    def _axial_bending(self, r, c, class4, N, My, Mz, Vz, high_shear: bool, keep, kw) -> None:
        """Bending and axial force, 6.2.9; also bending about both axes without axial force."""
        g, fy, s, A, gm0, Npl, Mpl_y, Mpl_z, a = r.g, r.fy, r.s, r.A, r.gm0, r.Npl, r.Mpl_y, r.Mpl_z, r.a
        web_shear_buckling = r.web_shear_buckling
        common = r.common
        cv = c.values()
        name = "axial + bending"
        if c.cls == 4:
            keep(CheckResult.not_supported(name, "6.2.9.3", class4, **kw))
        elif high_shear or (web_shear_buckling and Vz > 0.0):
            keep(CheckResult.not_supported(
                name, "6.2.10", ("bending, shear and axial force" if N != 0.0 else
                                 "bending about both axes and shear")
                + " with VEd > 0.5 Vpl,Rd (6.2.10(3)) is not supported", **kw))
        elif c.cls == 3:
            sx = abs(N) / A + My / s["Wel3"] + Mz / s["Wel2"]       # 6.2.9.2(1) (6.42)
            keep(CheckResult(name, "6.2.9.2(1) (6.42)", sx / (fy / gm0), sx, fy / gm0,
                             dict(common, N=abs(N), My=My, Mz=Mz, **cv), **kw))
        else:
            n = abs(N) / Npl
            vals = dict(common, n=n, a=a, N=abs(N), My=My, Mz=Mz, **cv)
            if n >= 1.0:
                # MN,Rd = 0: the linear criterion 6.2.1(7) (6.2) keeps the ratio finite
                ratio = n + My / Mpl_y + Mz / Mpl_z
                keep(CheckResult(name, "6.2.1(7) (6.2), NEd >= Npl,Rd", ratio, None, None,
                                 vals, **kw))
                return
            # 6.2.9.1(4) (6.33), (6.34): allowance for N about y-y
            if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:
                MN_y = Mpl_y
            else:
                MN_y = min(Mpl_y * (1.0 - n) / (1.0 - 0.5 * a), Mpl_y)   # (6.36)
            # 6.2.9.1(4) (6.35): allowance for N about z-z
            if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:
                MN_z = Mpl_z                                            # (6.37)
            else:
                MN_z = Mpl_z * (1.0 - ((n - a) / (1.0 - a)) ** 2)       # (6.38)
            vals.update(MN_y_Rd=MN_y, MN_z_Rd=MN_z)
            if My > 0.0 and Mz > 0.0:
                beta = max(5.0 * n, 1.0)                                 # 6.2.9.1(6)
                ratio = (My / MN_y) ** 2 + (Mz / MN_z) ** beta              # (6.41)
                vals.update(alpha_641=2.0, beta_641=beta)
                keep(CheckResult(name, "6.2.9.1(6) (6.41)", ratio, None, None, vals, **kw))
            elif My > 0.0:
                keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,y,Rd (6.36)", My / MN_y,
                                 My, MN_y, vals, **kw))
            else:
                keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,z,Rd (6.37)/(6.38)",
                                 Mz / MN_z, Mz, MN_z, vals, **kw))

    @staticmethod
    def _in_order(best: Dict[str, CheckResult], unsupported: Dict[str, CheckResult]) -> List[CheckResult]:
        """The governing result of every check, in the order of the report."""
        order = ["section", "torsion", "tension", "compression", "shear V2", "shear V3",
                 "bending M3", "bending M2", "axial + bending", "bending + torsion",
                 BUCKLING_TORSION, "flexural buckling major",
                 "flexural buckling minor", "torsional buckling", "lateral-torsional buckling",
                 *INTERACTION]
        out: List[CheckResult] = []
        for name in order:
            if name in unsupported:
                out.append(unsupported[name])
            elif name in best:
                out.append(best[name])
        for r in out:
            r.member_check = "buckling" in r.name or r.name in INTERACTION
            if r.demand is not None:
                if r.name in ("torsion", "bending + torsion"):
                    r.quantity = "stress"
                elif r.name == "axial + bending":     # (6.42) compares stresses, (6.31) moments
                    r.quantity = "stress" if "(6.42)" in r.clause else "moment"
                else:
                    r.quantity = "moment" if r.name in ("bending M3", "bending M2",
                                                        "lateral-torsional buckling") else "force"
        return out
