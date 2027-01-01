"""Steel member checks to TCVN 5575:2024 (roadmap steps 13.1c to 13.1e).

References (TCVN 5575:2024 takes its formulas from SP 16.13330.2017):

[1] Nguyen Van Cuong et al., "Tap chi KHCN Xay dung" 4/2025, pp. 10-19, DOI 10.59382/j-ibst.2025.vi.vol4-2:
    resisting moments of 15 welded beams to TCVN 5575:2024 (one lateral restraint at midspan).
[2] Bentley STAAD.Pro v21 verification example SP16 2017, HE 600 B column, 310 kN and 50 kN/m,
    https://docs.bentley.com/LiveContent/web/STAAD.Pro%20Help-v21/en/GUID-E11B0200-3DC5-42EF-B068-C4E8D2155D9D.html
[3] the same, HE 650 A, 80 kN, 30 and 2 kN/m, .../GUID-8D14A1A5-2971-4832-827B-A1E7ED6153BD.html
[4] TCVN 5575:2024 Table D.1, printed values of phi.
[5] ENV 1993-1-1:1992 Annex F: elastic critical moment with the load at a distance zg from the shear centre
    (F.2), C1 and C2 of Table F.1.2 (k = 1).
[6] S. Timoshenko, J. Gere, "Theory of elastic stability", 2nd ed. 1961, section 5.11: flexural-torsional buckling of
    a column with an eccentric load.
"""
import dataclasses
import math

import numpy as np
import pytest

from rafistruct import Analysis, LoadAction, Material, Model, Section
from rafistruct.combinations_tcvn2737 import replace_combinations
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design import tcvn5575_2024 as T
from rafistruct.design.ec3 import IGeometry
from rafistruct.design.framework import MemberData, StationForces, free_ends
from rafistruct.design.units import DesignUnits
from rafistruct.model import FrameDesign


def _member(dims, L, grade=None, fy=None, E=206000.0, design=None, free=(False, False), **forces):
    """Member data in N, mm; forces: P, V2, V3, T, M2, M3 as functions of x / L or numbers."""
    m = Model("m", "N-mm")
    m.add_material(Material("S", E, 0.3, fy=fy, grade=grade))
    m.add_section(Section.i_shape("I", "S", *dims))
    u = DesignUnits.of("N-mm")
    xs = sorted({*np.linspace(0, 1, 11), *T.TCVN5575.station_fractions(None)})
    sts = [StationForces("C", x * L, np.array([(lambda f: f(x) if callable(f) else f)(forces.get(k, 0.0))
                                               for k in ("P", "V2", "V3", "T", "M2", "M3")], float)) for x in xs]
    return MemberData("F", L, u.section(m.sections["I"]), u.material(m.materials["S"]), design or FrameDesign(), ["C"],
                      sts, free_ends=free)


def _checks(md, **kw):
    return {r.name: r for r in T.TCVN5575(**kw).check_member(md)}


# ------------------------------------------------------------------ phi, Table D.1
PHI = {"a": {0.6: .994, 0.8: .981, 1.0: .968, 1.6: .920, 2.0: .877, 2.6: .786, 3.0: .704, 3.6: .572, 4.0: .475, 5.0: .304,
             6.0: .211, 8.0: .119},
       "b": {0.6: .986, 0.8: .967, 1.0: .948, 1.6: .881, 2.0: .826, 2.6: .723, 3.0: .643, 3.6: .524, 4.0: .453, 4.4: .392,
             5.0: .304},
       "c": {0.4: .984, 0.6: .956, 1.0: .901, 1.6: .811, 2.0: .744, 2.6: .635, 3.0: .562, 3.6: .460, 4.0: .402, 5.0: .289,
             5.8: .226, 7.0: .155}}


@pytest.mark.parametrize("kind", PHI)
def test_phi_against_table_d1(kind):
    for lam, ref in PHI[kind].items():
        # 3 printed digits; type b at 4.4 is 0.39253 and printed as 0.392
        assert T.phi_compression(lam, kind) == pytest.approx(ref, abs=0.00055), lam
    assert T.phi_compression(0.0, kind) == 1.0
    assert T.phi_compression(0.59, "b") == 1.0


# ------------------------------------------------------------------ beams
# [1]: L (m), h, bf, tw, tf (mm), resisting moment (kNm) for a point load at midspan and for a uniform load.
# B10 and B13 (flanges above 16 mm) are left out: the paper uses fy of the thinner band for them.
BEAMS = {"B1": (6, 1000, 300, 10, 12, 1020.0, 1020.0), "B2": (6, 500, 200, 8, 10, 252.9, 252.9),
         "B3": (6, 330, 150, 6, 8, 94.9, 94.9), "B4": (7.5, 1250, 300, 12, 14, 1622.1, 1622.1),
         "B5": (7.5, 625, 200, 8, 10, 339.0, 339.0), "B6": (7.5, 420, 200, 6, 8, 161.9, 161.9),
         "B7": (9, 1500, 350, 14, 16, 2647.4, 2647.4), "B8": (9, 750, 250, 8, 12, 575.9, 575.9),
         "B9": (9, 500, 200, 8, 10, 252.9, 241.8), "B11": (12, 1000, 300, 10, 12, 1020.0, 1000.6),
         "B12": (12, 670, 200, 8, 10, 335.4, 255.7), "B14": (15, 1250, 300, 12, 14, 1551.4, 1395.1),
         "B15": (15, 830, 300, 8, 12, 754.1, 677.7)}


@pytest.mark.parametrize("name", BEAMS)
def test_welded_beams_of_the_paper(name):
    """[1]: E = 210000 MPa, S235, gamma_m 1.05, gamma_c 0.9, one restraint at midspan, load on the top flange."""
    L, h, bf, tw, tf, point, uniform = BEAMS[name]
    d = FrameDesign(l_ltb=0.5, gamma_c=0.9)
    for M, shape, row in ((point, lambda x: 1 - abs(2 * x - 1), "point load at midspan"),
                          (uniform, lambda x: 4 * x * (1 - x), "uniform load")):
        r = _checks(_member((h, bf, tf, tw), L * 1000.0, grade="S235", E=210000.0, design=d,
                            M3=lambda x: M * 1e6 * shape(x)))["lateral-torsional buckling"]
        assert r.ratio == pytest.approx(1.0, abs=0.003), (row, r.ratio)
        assert row in r.clause and r.values["fyd"] == pytest.approx(235 / 1.05)


# [5] ENV 1993-1-1 Table F.1.2 (k = 1): C1, C2
ENV_F12 = {"uniform load": (1.132, 0.459), "point load at midspan": (1.365, 0.553)}


def _mcr(g, E, Iy, It, L, c1, c2zg):
    """[5] (F.2) with k = kw = 1, doubly symmetric section, Iw = Iy (h - tf)^2 / 4."""
    n = math.pi ** 2 * E * Iy / L ** 2
    Iw = Iy * (g.h - g.tf) ** 2 / 4.0
    return c1 * n * (math.sqrt(Iw / Iy + It * E / 2.6 / n + c2zg ** 2) - c2zg)


@pytest.mark.parametrize("L", [6000.0, 9000.0, 14000.0])
@pytest.mark.parametrize("flange", ["top", "bottom"])
@pytest.mark.parametrize("load", ENV_F12)
def test_unrestrained_beam_against_the_elastic_critical_moment(load, flange, L):
    """phi_1 W fyd is the elastic critical moment. Welded section 500 x 200 x 8 x 12, load on a flange:
    (F.3) with Table F.1 row 1 against [5]. The standard is 3 to 6 % lower: W of (68) belongs to the full depth and
    (F.3) to the distance of the flange axes (factor (h - tf) / h = 0.976), alpha (F.5) uses the full depth, and
    its warping constant is 5.78 instead of pi^4 / 16 = 6.09. It must never be higher."""
    g = IGeometry(500.0, 200.0, 12.0, 8.0, 0.0)
    shape = {"uniform load": lambda x: 4 * x * (1 - x), "point load at midspan": lambda x: 1 - abs(2 * x - 1)}[load]
    r = _checks(_member((500.0, 200.0, 12.0, 8.0), L, fy=235.0, design=FrameDesign(ltb_load_flange=flange),
                        M3=lambda x: 1e7 * shape(x)))["lateral-torsional buckling"]
    assert load in r.clause and flange in r.clause
    s = Section.i_shape("I", "S", 500.0, 200.0, 12.0, 8.0)
    It = (2 * 200 * 12 ** 3 + 476 * 8 ** 3) / 3
    c1, c2 = ENV_F12[load]
    ref = _mcr(g, 206000.0, s.I2, It, L, c1, c2 * (244.0 if flange == "top" else -244.0))
    assert 0.94 < r.values["phi_1"] * s.Wel3 * r.values["fyd"] / ref < 0.97


@pytest.mark.parametrize("load", ENV_F12)
def test_psi_against_the_elastic_critical_moment(load):
    """Table F.1 alone: [5] written as 2 psi E Iy h / L^2 gives psi = C1 (sqrt(pi^4/16 (1 + C2^2) + 0.949 alpha)
    -/+ pi^2/4 C2), alpha = It L^2 / (Iy h^2). Where St Venant torsion governs, the constant 5.78 has no effect."""
    row = next(r for r in T.TABLE_F1 if r.label == load)
    c1, c2 = ENV_F12[load]
    for alpha in (40.0, 100.0, 400.0):
        for top, s in ((True, -1.0), (False, 1.0)):
            ref = c1 * (math.sqrt(math.pi ** 4 / 16 * (1 + c2 ** 2) + 4 * math.pi ** 2 / 16 / 2.6 * alpha)
                        + s * math.pi ** 2 / 4 * c2)
            assert T.psi_loaded(alpha, row.c1, row.c2, top) == pytest.approx(ref, rel=0.01)


def test_end_moments_against_the_elastic_critical_moment():
    """Uniform moment, M / 0 and M / -M: C1 = 1.0, 1.879, 2.752 of [5] Table F.1.1."""
    g = IGeometry(500.0, 200.0, 12.0, 8.0, 0.0)
    s = Section.i_shape("I", "S", 500.0, 200.0, 12.0, 8.0)
    It = (2 * 200 * 12 ** 3 + 476 * 8 ** 3) / 3
    for end, c1 in ((1.0, 1.0), (0.0, 1.879), (-1.0, 2.752)):
        r = _checks(_member((500.0, 200.0, 12.0, 8.0), 9000.0, fy=235.0, V2=1.0,
                            M3=lambda x: 1e7 * (1 + (end - 1) * x)))["lateral-torsional buckling"]
        # lower than the theory for the same reasons as above
        assert 0.94 < r.values["phi_1"] * s.Wel3 * r.values["fyd"] / _mcr(g, 206000.0, s.I2, It, 9000.0, c1, 0.0) < 0.97
    # between the rows: the diagram that encloses it, on the safe side
    r = _checks(_member((500.0, 200.0, 12.0, 8.0), 9000.0, fy=235.0, M3=lambda x: 1e7 * (1 - 1.5 * x)))
    assert r["lateral-torsional buckling"].values["psi"] == pytest.approx(T.psi_end_moments(
        r["lateral-torsional buckling"].values["alpha"], 1.88))


def test_two_or_more_restraints_never_above_uniform_moment():
    """Table F.1 row 2 (any load) is a lower bound: not above the uniform moment between the restraints, [5]."""
    for alpha0 in (0.5, 2.0, 10.0, 25.0, 60.0, 180.0):       # alpha without restraints; with them 1.54 times (F.4)
        assert T.psi_restrained(1.54 * alpha0) < math.sqrt(6.09 + 0.946 * alpha0) * 1.02
    assert T.psi_restrained(40.0) == pytest.approx(5.05) and T.psi_restrained(1000.0) == T.psi_restrained(400.0)


def test_moment_diagrams_of_table_f1():
    x = np.linspace(0, 1, 61)
    for row in T.TABLE_F1:
        assert T.diagram_row(x, row.shape(x)).label == row.label
        assert row.shape(np.array([0.0, 0.25, 1 / 3, 0.5, 0.75, 1.0])).max() == pytest.approx(1.0)
    # self-weight with a point load at midspan lies inside the parabola
    assert T.diagram_row(x, 0.8 * (1 - abs(2 * x - 1)) + 0.2 * 4 * x * (1 - x)).label == "uniform load"
    # continuous beam: end moments of 0.4 of the span moment make it narrower than the parabola
    assert T.diagram_row(x, 1.4 * 4 * x * (1 - x) - 0.4).label == "uniform load"
    # fixed beam: the end moments govern
    assert T.diagram_row(x, 1 - 1.5 * 4 * x * (1 - x)) is None


# ------------------------------------------------------------------ compression and bending, [2] and [3]
HE600B, HE650A = (600.0, 300.0, 30.0, 15.5, 27.0), (640.0, 300.0, 26.0, 13.5, 27.0)


def test_staad_he600b():
    """[2]: S235, L = 6.87 m, N = 310 kN, 50 kN/m: strength 0.28, in the plane 0.24, m_x 4.51, m_ef 6.41, c 0.204.
    Out of the plane STAAD gives 0.38 with phi_y = 0.66 = section type a. TCVN 5575:2024 Table 7 gives type c for
    buckling about the minor axis (NOTE 1: type a only in the plane of the web), so the ratio is higher here."""
    M = 50.0 * 6870.0 ** 2 / 8
    r = _checks(_member(HE600B, 6870.0, fy=235.0, P=-310e3, V2=lambda x: 50 * 6870 * (0.5 - x),
                        M3=lambda x: M * 4 * x * (1 - x)), gamma_m=1.05)
    v = r["buckling in plane"].values
    assert r["axial + bending"].ratio == pytest.approx(0.28, abs=0.005)
    assert r["buckling in plane"].ratio == pytest.approx(0.24, abs=0.005)
    assert v["m_x"] == pytest.approx(4.51, abs=0.005) and v["m_ef_x"] == pytest.approx(6.41, abs=0.005)
    assert v["c"] == pytest.approx(0.204, abs=0.0005)
    assert v["phi_y"] == T.phi_compression(v["lambda_bar_y"], "c")
    assert T.phi_compression(v["lambda_bar_y"], "a") == pytest.approx(0.66, abs=0.005)
    assert r["buckling out of plane"].ratio * v["phi_y"] / 0.66 == pytest.approx(0.38, abs=0.005)


def test_staad_he650a():
    """[3]: S235, L = 5 m, N = 80 kN, 30 and 2 kN/m: 0.127, 0.073; m_x 5.172, m_ef 7.18; phi_ey 0.333 (STAAD takes
    eta = 1.0 about the minor axis) and phi_exy / phi_ey = 0.198 / 0.333 at c = 0.176."""
    Mx, My = 30.0 * 5000.0 ** 2 / 8, 2.0 * 5000.0 ** 2 / 8
    r = _checks(_member(HE650A, 5000.0, fy=235.0, P=-80e3, M3=lambda x: Mx * 4 * x * (1 - x),
                        M2=lambda x: My * 4 * x * (1 - x)), gamma_m=1.05)
    v = r["buckling about both axes"].values
    assert r["axial + bending"].ratio == pytest.approx(0.127, abs=0.001)
    assert r["buckling in plane"].ratio == pytest.approx(0.073, abs=0.001)
    assert v["m_x"] == pytest.approx(5.172, abs=0.002) and v["m_ef_x"] == pytest.approx(7.18, rel=0.005)
    assert T.phi_eccentric(v["lambda_bar_y"], v["m_y"]) == pytest.approx(0.333, abs=0.001)
    assert v["phi_exy"] / v["phi_ey"] == pytest.approx(0.6 * v["c"] ** (1 / 3) + 0.4 * v["c"] ** 0.25)
    assert 0.6 * 0.176 ** (1 / 3) + 0.4 * 0.176 ** 0.25 == pytest.approx(0.198 / 0.333, abs=0.002)


def test_table_d3():
    """Printed values at the corners of the parts of the table, order, and the end of the rows."""
    for lam, m, ref in ((0.5, 0.1, .967), (9.0, 2.0, .093), (0.5, 2.5, .469), (8.0, 6.5, .076), (0.5, 7.0, .210),
                        (5.5, 20.0, .051), (3.0, 1.5, .365), (4.0, 10.0, .098)):
        assert T.phi_eccentric(lam, m) == pytest.approx(ref)
    assert T.phi_eccentric(3.25, 1.0) == pytest.approx((0.425 + 0.375) / 2)
    for row in T.D3:
        assert list(row) == sorted(row, reverse=True)
    for a, b in zip(T.D3, T.D3[1:]):
        assert all(p > q for p, q in zip(a, b))
    assert T.phi_eccentric(9.1, 1.0) is None and T.phi_eccentric(6.0, 7.0) is None and T.phi_eccentric(9.0, 3.0) is None
    assert T.phi_eccentric(1.0, 21.0) is None and T.phi_eccentric(0.1, 0.0) == pytest.approx(0.967)


def test_c_max_against_flexural_torsional_buckling():
    """[6]: (Py - P)(Pt - P) i0^2 = P^2 e^2 for hinged ends. Long member with thick flanges, so that the St Venant
    term governs (for warping the standard has twice the term of free ends, mu = 8 omega + ...)."""
    g = IGeometry(220.0, 200.0, 40.0, 20.0, 0.0)
    s = Section.i_shape("I", "S", 220.0, 200.0, 40.0, 20.0)
    E, L, h = 206000.0, 30000.0, 180.0
    Py = math.pi ** 2 * E * s.I2 / L ** 2
    i0 = (s.I2 + s.I3) / s.A
    Pt = (E / 2.6 * T.torsion_constant(g) + math.pi ** 2 * E * s.I2 * h ** 2 / 4 / L ** 2) / i0
    for e in (0.0, 100.0, 400.0):
        a, b, c = 1.0 - e ** 2 / i0, -(Py + Pt), Py * Pt
        P = min(p for p in np.roots([a, b, c]).real if p > 0.0)
        assert T.c_max(g, s.A, s.I3, s.I2, L / math.sqrt(s.I2 / s.A), e) == pytest.approx(P / Py, rel=0.01)


def test_c_out_of_plane_is_continuous():
    for lam in (1.0, 3.14, 4.5):
        ph = T.phi_compression(lam, "c")
        for m in (1.0, 5.0, 10.0):
            assert T.c_out_of_plane(m - 1e-9, lam, ph, 0.9) == pytest.approx(T.c_out_of_plane(m + 1e-9, lam, ph, 0.9), rel=1e-6)
    # (112) is a straight interaction line: N / (phi_y A f) + M / (phi_b W f)
    assert 1 / T.c_out_of_plane(15.0, 2.0, 0.744, 0.8) == pytest.approx(1 + 15 * 0.744 / 0.8)


def test_pure_compression():
    """HE 300 B, S355, 5 m: N / (phi A fyd gamma_c) with phi of [4] at the slenderness of both axes."""
    d = FrameDesign(gamma_c=0.95)
    md = _member((300.0, 300.0, 19.0, 11.0, 27.0), 5000.0, grade="S355", P=-2e6, design=d)
    r = _checks(md)
    v = r["flexural buckling minor"].values
    fyd = 345.0 / 1.05                      # flange 19 mm
    A, I2 = md.section["A"], md.section["I2"]
    lam = 5000.0 / math.sqrt(I2 / A) * math.sqrt(fyd / 206000.0)
    assert v["fyd"] == pytest.approx(fyd) and v["lambda_bar"] == pytest.approx(lam)
    table = PHI["c"]
    lo, hi = 2.6, 3.0
    if not lo <= lam <= hi:
        lo, hi = 2.0, 2.6
    phi = table[lo] + (table[hi] - table[lo]) * (lam - lo) / (hi - lo)
    assert r["flexural buckling minor"].ratio == pytest.approx(2e6 / (phi * A * fyd * 0.95), rel=0.01)
    assert r["compression"].ratio == pytest.approx(2e6 / (A * fyd * 0.95))
    assert {n for n in r} == {"compression", "shear V2", "shear V3", "web slenderness", "flange slenderness",
                              "flexural buckling major", "flexural buckling minor", "member slenderness"}
    a = max(r["flexural buckling minor"].ratio, 0.5)
    assert r["member slenderness"].capacity == pytest.approx(180 - 60 * a)
    assert _checks(dataclasses.replace(md, design=dataclasses.replace(d, member_type="beam")))[
        "member slenderness"].capacity == pytest.approx(210 - 60 * a)


# ------------------------------------------------------------------ strength
def test_strength_by_elastic_theory():
    """Stresses of beam theory: N / A, M / W, shear V S / (I t) at the neutral axis, and von Mises at the web edge."""
    h, b, tf, tw = 600.0, 200.0, 14.0, 10.0
    r = _checks(_member((h, b, tf, tw), 4000.0, fy=235.0, design=FrameDesign(ltb_restrained=True),
                        P=1e5, V2=2e5, V3=3e4, M2=5e6, M3=3e8), gamma_m=1.0)
    A = 2 * b * tf + (h - 2 * tf) * tw
    I3 = (b * h ** 3 - (b - tw) * (h - 2 * tf) ** 3) / 12
    I2 = (2 * tf * b ** 3 + (h - 2 * tf) * tw ** 3) / 12
    sx = 1e5 / A + 3e8 * h / 2 / I3 + 5e6 * b / 2 / I2
    assert r["axial + bending"].ratio == pytest.approx(sx / 235)
    assert r["tension"].ratio == pytest.approx(1e5 / A / 235)
    S = b * tf * (h - tf) / 2 + tw * (h / 2 - tf) ** 2 / 2
    assert r["shear V2"].ratio == pytest.approx(2e5 * S / I3 / tw / (0.58 * 235))
    S2 = 2 * tf * b ** 2 / 8 + (h - 2 * tf) * tw ** 2 / 8
    assert r["shear V3"].ratio == pytest.approx(3e4 * S2 / I2 / (2 * tf) / (0.58 * 235))
    s_w = 3e8 * (h / 2 - tf) / I3 + 1e5 / A
    t_w = 2e5 * b * tf * (h - tf) / 2 / I3 / tw
    assert r["web bending + shear"].ratio == pytest.approx(0.87 * math.sqrt(s_w ** 2 + 3 * t_w ** 2) / 235)
    assert "lateral-torsional buckling" not in r and "8.4.4a" in r["bending M3"].clause


def test_partial_factors():
    """Table 3: 1.05 for a TCVN grade, 1.10 for a foreign one and without a grade."""
    for kw, gm in (({"grade": "S355"}, 1.05), ({"grade": "S355JR"}, 1.10), ({"fy": 355.0}, 1.10)):
        v = _checks(_member(HE600B, 3000.0, P=1e5, **kw))["tension"].values
        assert v["gamma_m"] == gm and v["fy"] == (355.0 if "fy" in kw else 345.0)
    with pytest.raises(ValueError, match="gamma_m must be at least 1.0"):
        T.TCVN5575(gamma_m=0.9)


# ------------------------------------------------------------------ local stability
def test_plate_limits():
    """Printed limits: 8.5.18 (96) 0.5 at full stress; Table 23 (126) with sigma_1 = fyd: 1.42 sqrt(30 / 2) at
    alpha = 2, 0.7 + 2.4 = 3.1 at alpha = 1; Table 9 joins 1.9 at slenderness 2; Table 23 (125) at most 3.1."""
    assert T.web_limit_compression(2.0) == pytest.approx(1.9) and T.web_limit_compression(5.0) == 2.3
    assert T.web_limit_in_plane(2.0) == pytest.approx(1.9) and T.web_limit_in_plane(9.0) == 3.1
    assert T.web_limit_out_of_plane(2.0, 200.0, 0.0, 200.0) == pytest.approx(1.42 * math.sqrt(30 / 2), rel=1e-9)
    assert T.web_limit_out_of_plane(1.0, 200.0, 0.0, 200.0) == pytest.approx(3.1)
    assert T.flange_limit_compression(0.1) == pytest.approx(0.44) and T.flange_limit_compression(9.0) == pytest.approx(0.76)
    r = _checks(_member((500.0, 300.0, 10.0, 8.0), 3000.0, fy=235.0, design=FrameDesign(ltb_restrained=True),
                        M3=lambda x: 4.2e8), gamma_m=1.05)
    assert r["flange slenderness"].ratio == pytest.approx(146 / 10 * math.sqrt(235 / 1.05 / 206000) / 0.5)


@pytest.mark.parametrize("what, clause, kw", [
    ("web slenderness", "8.5.1, 8.5.9", dict(dims=(1200.0, 300.0, 16.0, 8.0), M3=lambda x: 1e8 * 4 * x * (1 - x))),
    ("web slenderness", "7.3.2", dict(dims=(1000.0, 400.0, 20.0, 10.0), P=-1e6)),
    ("torsion", "8.2.1 (42)", dict(dims=HE600B, T=1e7, M3=1e8)),
    ("lateral-torsional buckling", "Table F.1", dict(dims=HE600B, M3=lambda x: 1e8 * (6 * x * (1 - x) - 1))),
    ("buckling in plane", "Table D.3", dict(dims=(200.0, 100.0, 8.0, 5.6, 12.0), L=5500.0, P=-1e4, M2=6e5,
                                            design=FrameDesign(k_minor=2.0))),
])
def test_not_supported(what, clause, kw):
    kw = dict(kw)
    r = _checks(_member(kw.pop("dims"), kw.pop("L", 6000.0), grade="S235", **kw))
    assert r[what].status == NOT_SUPPORTED and r[what].ratio is None and clause in r[what].clause and r[what].reason


def test_section_not_supported():
    r = _checks(_member(HE600B, 6000.0, grade="S460N", P=1e5))          # 440 MPa at 30 mm, 460 at 15.5 mm
    assert r["section"].status == NOT_SUPPORTED and "above 440 MPa" in r["section"].reason
    md = _member(HE600B, 6000.0, grade="S355", P=1e5)
    r = _checks(dataclasses.replace(md, section={**md.section, "shape": "channel"}))
    assert "'channel' is not supported" in r["section"].reason
    with pytest.raises(ValueError, match="neither a steel grade nor a yield strength"):
        _checks(_member(HE600B, 6000.0, P=1e5))


def test_unknown_lateral_restraint():
    """Cantilever, and an unbraced length longer than the frame: not supported unless the user gives psi."""
    kw = dict(grade="S235", M3=lambda x: -1e8 * (1 - x), V2=-1.6e4)
    for d, free, text in ((FrameDesign(), (False, True), "cantilevers"), (FrameDesign(l_ltb=2.0), (False, False), "longer than")):
        r = _checks(_member(HE600B, 6000.0, design=d, free=free, **kw))["lateral-torsional buckling"]
        assert r.ratio is None and text in r.reason
        r = _checks(_member(HE600B, 6000.0, design=dataclasses.replace(d, psi_b=2.0), free=free, **kw))
        v = r["lateral-torsional buckling"].values
        assert v["psi"] == 2.0 and v["L_ef"] == d.l_ltb * 6000.0


def test_uplift_and_bottom_flange():
    """The favourable sign is used only for a load given on the bottom flange of a sagging beam."""
    def psi(flange, sign):
        return _checks(_member(HE600B, 8000.0, grade="S235", design=FrameDesign(ltb_load_flange=flange),
                               M3=lambda x: sign * 1e8 * 4 * x * (1 - x)))["lateral-torsional buckling"].values["psi"]
    assert psi("bottom", 1) > psi("top", 1) == psi("top", -1) == psi("bottom", -1)


# ------------------------------------------------------------------ a whole model
def test_frame_model():
    """Portal frame through the combinations of TCVN 2737:2023: equilibrium, basis, free ends, and the moment of a
    pinned beam q L^2 / 8 in the check."""
    m = Model("m", "kN-m")
    m.add_material(Material("S", 2.06e8, 0.3, 77.0, fy=355e3, grade="S355"))
    m.add_section(Section.i_shape("B", "S", 0.4, 0.18, 0.0135, 0.0086, 0.021))
    for n, x, z in (("A", 0, 0), ("B", 0, 4), ("C", 6, 4), ("D", 6, 0), ("E", 8, 4)):
        m.add_node(n, x, 0, z, (True,) * 6 if z == 0 else (False, True, False, True, False, True))
    m.add_frame("C1", "A", "B", "B")
    m.add_frame("B1", "B", "C", "B", release_i=(False,) * 5 + (True,), release_j=(False,) * 5 + (True,))
    m.add_frame("C2", "D", "C", "B")
    m.nodes["E"].restraint = (False,) * 6
    m.add_frame("T", "C", "E", "B")
    m.add_load_case("G", self_weight=1.0)
    m.add_load_case("L")
    m.add_distributed_load("L", "B1", "Gravity", 20.0)
    m.add_nodal_load("L", "B", FX=10.0)
    m.set_load_action("G", LoadAction("permanent", 1.05))
    m.set_load_action("L", LoadAction("short_term", 1.3))
    replace_combinations(m)
    a = Analysis(m).run()
    assert a.base_reaction("L")[2] == pytest.approx(120.0, rel=1e-9)
    assert a.base_reaction("L")[0] == pytest.approx(-10.0, rel=1e-9)
    assert free_ends(m, "T") == (False, True) and free_ends(m, "B1") == (False, False)
    rep = check_members(a, T.TCVN5575())
    assert rep.basis == "TCVN2737" and rep.code == "TCVN 5575:2024"
    b = {c.name: c for c in rep.members["B1"].checks}
    w = 77.0 * m.sections["B"].A
    assert b["bending M3"].demand == pytest.approx((1.05 * w + 1.3 * 20.0) * 36 / 8 * 1e6, rel=1e-9)
    assert "uniform load" in b["lateral-torsional buckling"].clause
    assert rep.members["T"].status == NOT_SUPPORTED
    assert "buckling out of plane" in {c.name for c in rep.members["C1"].checks}


# ------------------------------------------------------------------ sections that vary
def test_section_only():
    """Member whose section varies: the framework asks for the resistance of the section, without the stability checks."""
    md = _member(HE600B, 6000.0, fy=235.0, P=-3e5, M3=lambda x: 1e8 * 4 * x * (1 - x))
    names = set(_checks(dataclasses.replace(md, section_only=True)))
    assert "axial + bending" in names and not names & {"buckling in plane", "buckling out of plane", "flexural buckling minor",
                                                       "lateral-torsional buckling", "member slenderness"}
