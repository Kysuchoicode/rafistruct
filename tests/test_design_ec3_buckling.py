"""EN 1993-1-1 checks, step 3.3b: member buckling 6.3.1 and 6.3.2 (design/ec3.py).

References (all published; no reference value below is computed by RafiStruct):

[P364] SCI P364 "Steel Building Design: Worked Examples - Open Sections", The Steel Construction
       Institute, 2009 (UK National Annex). Example 3 (unrestrained beam, sheets 6-8), Example 9
       (pinned column, sheets 3-7), Example 10 (pinned column with intermediate restraint,
       sheets 4-7).
[P363] SCI P363 "Steel Building Design: Design Data" ("Blue Book"), SCI / Tata Steel / BCSA,
       reprinted March 2015. Section properties pages B-2/B-3 (UKB) and B-8/B-9 (UKC);
       compression resistance Nb,y,Rd, Nb,z,Rd, Nb,T,Rd for UKC in S275 (page C-12); buckling
       resistance moment Mb,Rd for C1 = 1.00 (UKB S275 page C-83, UKC S275 page C-95). The
       explanatory notes 6.1(b) and 8.1(b) say these use Table 6.2, Ncr,T from NCCI SN001 and
       6.3.2.3 with lambda_LT,0 = 0.4, beta = 0.75 (the recommended values); with C1 = 1.0 the
       factor f is 1 for both the UK NA and EN 1993-1-1 Table 6.6, so these rows are valid
       references for the recommended values. Resistances are rounded to 3 significant figures and
       computed from exact section properties: compared within 1 %.
[JRC]  "Eurocodes: Background & Applications - Design of Steel Buildings, Worked Examples",
       European Commission JRC, Report EUR 27346 EN, 2015, chapter 1 (L. Simoes da Silva and
       R. Simoes), recommended values of EN 1993-1-1: Example 4 b) (page 59), Example 5 (page 61),
       Example 6 (pages 68-71), Example 7 (pages 72-74). Values there are printed to 2 decimals.
[SN003] NCCI SN003b-EN-EU "Elastic critical moment for lateral torsional buckling", Access Steel
       (steelconstruction.info), Table 3.1, and SCI P364 Example 3 sheet 8 (Mcr from LTBeam).

Section properties are those printed in the references. Properties a reference does not print and
that do not enter the asserted values (elastic moduli needed only by the input check) are marked.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces, check_members
from rafistruct.design.ec3 import (EC3, C1_END_MOMENTS, IGeometry, c1_end_moments, chi_flexural,
                                      chi_lt_rolled, f_factor, flexural_curves, kc_linear, ltb_curve,
                                      mcr_doubly_symmetric, ncr_torsional)
from rafistruct.model import PINNED, FrameDesign

kN, kNm = 1e3, 1e6
E, G = 210000.0, 81000.0          # all references: E = 210 000 N/mm2, G = 81 000 N/mm2
UK = EC3(gamma_M0=1.0, eta=1.0)   # [P363]/[P364]: gamma_M0 = gamma_M1 = 1.0


def _sec(h, b, tw, tf, r, A, Wpl3, Wel3, Wpl2, Wel2, J, I3, I2, Iw, name="S"):
    """Section dict in mm as DesignUnits.section() returns it."""
    return {"name": name, "shape": "I", "A": A, "Wpl3": Wpl3, "Wel3": Wel3, "Wpl2": Wpl2,
            "Wel2": Wel2, "J": J, "I3": I3, "I2": I2, "Iw": Iw,
            "dims": {"depth": h, "flange_width": b, "flange_thickness": tf, "web_thickness": tw,
                     "root_radius": r}}


def _run(sec, fy, L, design, forces, code):
    """Checks of one member of length L (mm) with equally spaced stations carrying forces
    (P, V2, V3, T, M2, M3) in N and N mm."""
    n = len(forces)
    st = [StationForces("C", L * k / (n - 1), np.array(f, dtype=float))
          for k, f in enumerate(forces)]
    md = MemberData("F1", L, sec, {"name": "steel", "fy": fy, "E": E, "G": G}, design, ["C"], st)
    return {c.name: c for c in code.check_member(md)}


def _geom(sec):
    d = sec["dims"]
    return IGeometry(d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"],
                     d["root_radius"])


# [P363] pages B-2/B-3 and B-8/B-9 (cm units converted to mm)
UKC_305_305_97 = _sec(307.9, 305.3, 9.9, 15.4, 15.2, 123e2, 1590e3, 1450e3, 726e3, 479e3,
                      91.2e4, 22200e4, 7310e4, 1.56e12)
UKC_356_368_129 = _sec(355.6, 368.6, 10.4, 17.5, 15.2, 164e2, 2480e3, 2260e3, 1200e3, 793e3,
                       153e4, 40200e4, 14600e4, 4.18e12)
UKB_457_191_67 = _sec(453.4, 189.9, 8.5, 12.7, 10.2, 85.5e2, 1470e3, 1300e3, 237e3, 153e3,
                      37.1e4, 29400e4, 1450e4, 0.705e12)
# [JRC] Example 6 page 68 (IPE 360) and Example 4 page 58 (IPE 400; Wel3, Wpl2, Wel2 not printed
# there: Euronorm 19-57 values, not used by the asserted values)
IPE_360 = _sec(360.0, 170.0, 8.0, 12.7, 18.0, 72.73e2, 1019e3, 903.6e3, 191.1e3, 122.8e3,
               37.32e4, 16270e4, 1043e4, 313.6e9)
IPE_400 = _sec(400.0, 180.0, 8.6, 13.5, 21.0, 84.46e2, 1307e3, 1156e3, 229e3, 146e3,
               51.08e4, 23130e4, 1318e4, 490e9)
# [JRC] Example 7 page 72 (HEB 320; Wel3, Wpl2, Wel2 and r not printed there: Euronorm 53-62
# values, not used by the asserted values)
HEB_320 = _sec(320.0, 300.0, 11.5, 20.5, 27.0, 161.3e2, 2149e3, 1926e3, 939.1e3, 615.9e3,
               225.1e4, 30820e4, 9239e4, 2069e9)

COMP = ("flexural buckling major", "flexural buckling minor", "torsional buckling")
LTB = "lateral-torsional buckling"


# --------------------------------------------------------------------------- 6.3.1
def test_p364_example_9_pinned_column_class_3():
    """[P364] Example 9: 356x368x129 UKC S355 (fy = 345), L = 6 m pinned, NEd = 3500 kN.
    Sheet 4-5: lambda_z = 0.82, curve c, chi_z = 0.65, Nb,z,Rd = 3678 kN (ratio 0.95).
    Sheet 6: lambda_T = 0.72, chi_T = 0.71, Nb,T,Rd = 4017 kN (ratio 0.87).
    Sheet 7 (Blue Book): Nb,y,Rd = 5010 kN, Nb,z,Rd = 3670 kN, Nb,T,Rd = 4040 kN."""
    r = _run(UKC_356_368_129, 345.0, 6000.0, FrameDesign(), [(-3500 * kN, 0, 0, 0, 0, 0)] * 3, UK)
    z, t, y = r["flexural buckling minor"], r["torsional buckling"], r["flexural buckling major"]
    assert z.values["lambda_bar"] == pytest.approx(0.82, abs=0.005)
    assert z.values["alpha"] == 0.49 and "curve c" in z.clause
    assert z.values["chi"] == pytest.approx(0.65, abs=0.005)
    assert z.capacity == pytest.approx(3678 * kN, rel=0.01)
    assert z.ratio == pytest.approx(0.95, abs=0.005)
    assert t.values["lambda_bar"] == pytest.approx(0.72, abs=0.005)
    assert t.values["chi"] == pytest.approx(0.71, abs=0.005)
    assert t.capacity == pytest.approx(4017 * kN, rel=0.01)
    assert t.ratio == pytest.approx(0.87, abs=0.005)
    assert y.capacity == pytest.approx(5010 * kN, rel=0.01)
    assert t.values["class"] == 3.0


def test_p364_example_10_column_with_intermediate_restraint():
    """[P364] Example 10: 305x305x97 UKC S275, L = 6 m, tie at mid-height restraining z-z buckling
    and twist, NEd = 2850 kN. Lcr,y = 6 m, Lcr,z = 3 m: lambda_z = 0.45, lambda_y = 0.52,
    chi_z = 0.88, chi_y = 0.87, Nb,Rd = 2943 kN (y-y governs in the example);
    torsional lambda_T = 0.43, chi_T = 0.88.
    The example rounds epsilon to 0.92 and Phi to 2 decimals; with exact values chi_y and chi_z
    swap order (0.878 and 0.871), so both resistances are compared with 2943 kN within 1 %,
    chi_y within 1 %, and chi_z (printed 0.88 from Phi rounded to 0.66) is not compared."""
    r = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(l_minor=0.5, l_ltb=0.5),
             [(-2850 * kN, 0, 0, 0, 0, 0)] * 3, UK)
    y, z, t = (r[k] for k in COMP)
    assert z.values["lambda_bar"] == pytest.approx(0.45, abs=0.005)
    # lambda_y = 0.52 is not compared: the example rounds epsilon to 0.92 (exact 0.924), which
    # moves lambda_y by 0.5 %, enough to cross the printed rounding step (exact 0.514)
    assert y.values["chi"] == pytest.approx(0.87, rel=0.01)
    assert y.capacity == pytest.approx(2943 * kN, rel=0.01)
    assert z.capacity == pytest.approx(2943 * kN, rel=0.01)
    assert t.values["lambda_bar"] == pytest.approx(0.43, abs=0.005)
    assert t.values["chi"] == pytest.approx(0.88, abs=0.005)
    assert (y.values["Lcr"], z.values["Lcr"], t.values["Lcr"]) == (6000.0, 3000.0, 3000.0)


P363_UKC_305_305_97_S275 = {      # [P363] page C-12, buckling lengths 2 to 14 m (kN)
    "flexural buckling major": (3380, 3310, 3210, 3090, 2970, 2830, 2670, 2500, 2320, 2140, 1950,
                                1770, 1610),
    "flexural buckling minor": (3210, 2950, 2660, 2350, 2030, 1730, 1470, 1250, 1070, 917, 795,
                                695, 611),
    "torsional buckling": (3210, 2980, 2770, 2590, 2450, 2320, 2230, 2150, 2090, 2040, 1990, 1960,
                           1930),
}


@pytest.mark.parametrize("i,L", list(enumerate(range(2, 15))))
def test_p363_compression_resistance_table(i, L):
    """[P363] page C-12, 305x305x97 UKC S275: Nb,y,Rd, Nb,z,Rd, Nb,T,Rd for buckling lengths
    2 to 14 m (the same length for every mode). NEd = 0.9 of the tabulated value, so that
    6.3.1.2(4) does not skip the check."""
    for name, row in P363_UKC_305_305_97_S275.items():
        r = _run(UKC_305_305_97, 275.0, L * 1000.0, FrameDesign(),
                 [(-0.9 * row[i] * kN, 0, 0, 0, 0, 0)] * 3, UK)
        assert r[name].capacity == pytest.approx(row[i] * kN, rel=0.01), name


def test_jrc_example_7_flexural_buckling_heb_320():
    """[JRC] Example 7 page 74: HEB 320 S355, Lcr,y = Lcr,z = 4.335 m. Curves b (y) and c (z)
    (h/b = 1.07 < 1.2); lambda_y = 0.42, chi_y = 0.92, lambda_z = 0.75, chi_z = 0.69
    (the example prints iy = 13.58 cm in the slenderness, 13.82 cm in the properties: lambda_y is
    compared to 0.42 within 0.01)."""
    r = _run(HEB_320, 355.0, 4335.0, FrameDesign(), [(-1704 * kN, 0, 0, 0, 0, 0)] * 3, EC3())
    y, z = r["flexural buckling major"], r["flexural buckling minor"]
    assert y.values["alpha"] == 0.34 and z.values["alpha"] == 0.49
    assert y.values["lambda_bar"] == pytest.approx(0.42, abs=0.01)
    assert y.values["chi"] == pytest.approx(0.92, abs=0.005)
    assert z.values["lambda_bar"] == pytest.approx(0.75, abs=0.005)
    assert z.values["chi"] == pytest.approx(0.69, abs=0.005)


def test_buckling_curves_table_6_2():
    """EN 1993-1-1 Table 6.2 as applied in the references: IPE 360 (h/b > 1.2, tf <= 40) a / b
    [JRC] Ex. 6; HEB 320 and 356x368x129 (h/b <= 1.2) b / c [JRC] Ex. 7, [P364] Ex. 9."""
    assert flexural_curves(_geom(IPE_360)) == ("a", "b")
    assert flexural_curves(_geom(HEB_320)) == ("b", "c")
    assert flexural_curves(_geom(UKC_356_368_129)) == ("b", "c")


def test_buckling_ignored_below_the_limits_6_3_1_2_4():
    """6.3.1.2(4): for NEd <= 0.04 Ncr the buckling effects are ignored and the cross-section
    resistance applies ([P364] Example 9 sheet 4 states the same test)."""
    r = _run(UKC_305_305_97, 275.0, 2000.0, FrameDesign(), [(-50 * kN, 0, 0, 0, 0, 0)] * 3, UK)
    for name in COMP:
        assert "6.3.1.2(4)" in r[name].clause
        assert r[name].capacity == pytest.approx(123e2 * 275.0, rel=1e-12)


# --------------------------------------------------------------------------- 6.3.2
def test_c1_table_sn003():
    """[SN003] Table 3.1 values at the tabulated psi, and between them [JRC] Example 6 page 70:
    psi = 0.50 gives C1 = 1.31."""
    for psi, c1 in C1_END_MOMENTS:
        assert c1_end_moments(psi) == c1
    assert c1_end_moments(0.5) == pytest.approx(1.31)
    assert C1_END_MOMENTS[0] == (1.00, 1.00) and C1_END_MOMENTS[4] == (0.00, 1.77)
    assert C1_END_MOMENTS[-1] == (-1.00, 2.55)


def test_mcr_p364_example_3_and_jrc_example_4():
    """Mcr by the SN003 formula against published values:
    [P364] Example 3 sheet 8: 457x191x67 UKB, L = 9 m, uniform moment, LTBeam Mcr = 134.2 kNm
    (the formula is exact for this case; 1 % for the rounded section properties);
    [JRC] Example 4 b) page 59: IPE 400, L = 3 m, C1 = 2.60, Mcr = 1778.8 kNm."""
    s = UKB_457_191_67
    assert mcr_doubly_symmetric(E, G, s["I2"], s["J"], s["Iw"], 9000.0, 1.0) == pytest.approx(
        134.2 * kNm, rel=0.01)
    s = IPE_400
    assert mcr_doubly_symmetric(E, G, s["I2"], s["J"], s["Iw"], 3000.0, 2.60) == pytest.approx(
        1778.8 * kNm, rel=0.001)


def test_jrc_example_4b_general_method_ipe_400():
    """[JRC] Example 4 b) page 59: IPE 400 S355, segment 3 m with a linear diagram -93.7 / 114.3
    kNm, C1 = 2.60 (given), general method 6.3.2.2, curve b (h/b > 2): Mcr = 1778.8 kNm,
    lambda_LT = 0.51. The printed chi_LT = 0.89 and Mb,Rd = 412.9 kNm are not compared: (6.56)
    with the printed lambda_LT = 0.51 and Phi = 0.68 gives 0.88 (1/(0.68 + sqrt(0.68^2 - 0.51^2)),
    so the printed value is a rounding slip in the example; chi_LT of the general method is
    compared with Examples 4 a) and 5 below.
    The example checks LTB although MEd = 114.3 <= 0.16 Mcr (6.3.2.2(4) allows skipping it), so
    here the same diagram is scaled by 3 (Mb,Rd does not depend on MEd)."""
    f = [(0, 0, 0, 0, 0, 3 * (-93.7 + (114.3 + 93.7) * k / 10) * kNm) for k in range(11)]
    r = _run(IPE_400, 355.0, 3000.0, FrameDesign(C1=2.60), f, EC3())
    c = r[LTB]
    assert c.values["Mcr"] == pytest.approx(1778.8 * kNm, rel=0.001)
    assert c.values["lambda_LT"] == pytest.approx(0.51, abs=0.005)
    assert c.values["alpha_LT"] == 0.34 and "6.3.2.2" in c.clause and "curve b" in c.clause
    assert c.capacity == pytest.approx(c.values["chi_LT"] * 1307e3 * 355.0, rel=1e-12)
    # unscaled: MEd <= lambda_LT0^2 Mcr, so 6.3.2.2(4) lets LTB be ignored
    f1 = [(p, v2, v3, t, m2, m3 / 3) for p, v2, v3, t, m2, m3 in f]
    r = _run(IPE_400, 355.0, 3000.0, FrameDesign(C1=2.60), f1, EC3())
    assert "6.3.2.2(4)" in r[LTB].clause
    assert r[LTB].capacity == pytest.approx(1307e3 * 355.0, rel=1e-12)


def test_chi_lt_general_jrc_examples_4a_and_5():
    """6.3.2.2 (6.56) reduction curve, [JRC] Example 4 a) page 58: lambda_LT = 1.68, curve b,
    chi_LT = 0.28; Example 5 page 61: lambda_LT = 1.87, curve b, chi_LT = 0.24."""
    assert chi_flexural(1.68, 0.34) == pytest.approx(0.28, abs=0.005)
    assert chi_flexural(1.87, 0.34) == pytest.approx(0.24, abs=0.005)
    assert ltb_curve(_geom(IPE_400), "general") == "b"


def test_jrc_example_6_rolled_method_with_f():
    """[JRC] Example 6 pages 68-71: IPE 360 S355 column, upper 3 m segment between lateral
    restraints with a linear moment diagram -110 / -220 kNm (psi = 0.50), method 6.3.2.3
    (lambda_LT,0 = 0.4, beta = 0.75), curve c (h/b > 2): C1 = 1.31, Mcr = 649.9 kNm,
    lambda_LT = 0.75, chi_LT = 0.79, kc = 0.86 (Table 6.6), f = 0.93, chi_LT,mod = 0.85.
    The segment is modelled as a 3 m member (Lcr,y = 6 m through k_major = 2)."""
    f = [(-280 * kN, 0, 0, 0, 0, -(110 + 110 * k / 10) * kNm) for k in range(11)]
    r = _run(IPE_360, 355.0, 3000.0, FrameDesign(k_major=2.0), f, EC3(ltb_method="rolled"))
    c = r[LTB]
    assert c.values["C1"] == pytest.approx(1.31) and "SN003b Table 3.1" in c.clause
    assert c.values["Mcr"] == pytest.approx(649.9 * kNm, rel=0.001)
    assert c.values["lambda_LT"] == pytest.approx(0.75, abs=0.005)
    assert c.values["alpha_LT"] == 0.49 and "curve c" in c.clause
    assert c.values["chi_LT_6_57"] == pytest.approx(0.79, abs=0.01)    # printed 0.79, exact 0.797
    assert c.values["kc"] == pytest.approx(0.86, abs=0.005)
    assert c.values["f"] == pytest.approx(0.93, abs=0.005)
    assert c.values["chi_LT"] == pytest.approx(0.85, abs=0.01)         # printed 0.85, exact 0.858
    # IPE 360 classified under compression alone is class 4 (the example notes this, page 69):
    # flexural buckling is not supported, so the member interaction (6.3.3) is not either
    assert r["flexural buckling minor"].status == NOT_SUPPORTED
    assert "class 4" in r["flexural buckling minor"].reason
    for name in ("interaction (6.61)", "interaction (6.62)"):
        assert r[name].status == NOT_SUPPORTED
        assert "flexural buckling (6.3.1)" in r[name].reason


def test_kc_and_f_jrc_example_7():
    """[JRC] Example 7 page 74: psi = -0.43, kc = 0.68 (Table 6.6), lambda_LT = 0.39, f = 0.89;
    Example 6 page 71: psi = 0.50, kc = 0.86, lambda_LT = 0.75, f = 0.93."""
    assert kc_linear(-0.43) == pytest.approx(0.68, abs=0.005)
    assert f_factor(kc_linear(-0.43), 0.39) == pytest.approx(0.89, abs=0.005)
    assert kc_linear(0.5) == pytest.approx(0.86, abs=0.005)
    assert f_factor(kc_linear(0.5), 0.75) == pytest.approx(0.93, abs=0.005)
    assert kc_linear(1.0) == 1.0


def test_p364_example_3_rolled_method_c1_given():
    """[P364] Example 3 sheets 7-8: 457x191x67 UKB S275, L = 9 m, C1 = 2.65 (from LTBeam),
    Mcr = 355.7 kNm, lambda_LT = 1.07, curve c, chi_LT = 0.60 (before f, which uses the UK NA
    kc = 1/sqrt(C1) and is therefore not compared). Moment diagram of sheet 3 (260 / 134 / 78 /
    223 kNm at A, B, C, D, sagging between): not linear, so f = 1 here."""
    m = [-260, -134, 78, -223]       # hogging at the ends, as Figure 3.2 (sign only for the shape)
    xs = [0.0, 3000.0, 6000.0, 9000.0]
    f = [(0, 0, 0, 0, 0, np.interp(x, xs, m) * kNm) for x in np.linspace(0.0, 9000.0, 13)]
    r = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(C1=2.65), f, EC3(eta=1.0,
                                                                      ltb_method="rolled"))
    c = r[LTB]
    assert c.demand == pytest.approx(260 * kNm)
    assert c.values["Mcr"] == pytest.approx(355.7 * kNm, rel=0.01)
    assert c.values["lambda_LT"] == pytest.approx(1.07, abs=0.005)
    assert c.values["chi_LT_6_57"] == pytest.approx(0.60, abs=0.005)
    assert c.values["f"] == 1.0 and c.values["chi_LT"] == c.values["chi_LT_6_57"]
    assert chi_lt_rolled(1.07, 0.49, 0.4, 0.75) == pytest.approx(0.60, abs=0.005)


def test_p364_example_5_class_3_section_uses_wel():
    """[P364] Example 5 sheets 6-8: 305x305x97 UKC S355 (fy = 355, tf < 16 mm), class 3 (flange
    c/t = 8.6), L = 9 m, Wy = Wel,y = 1450 cm3; LTBeam Mcr = 460.5 kNm for uniform moment and
    607.7 kNm for the actual diagram (C1 = 1.32); lambda_LT = 0.92. The printed chi_LT = 0.74 is
    not compared: it comes from Phi rounded to 0.91 (exact 0.906, which gives 0.748). Moments of
    sheet 2: 330 / 320 / 250 / 280 kNm at A, B, C, D."""
    s = UKC_305_305_97
    assert mcr_doubly_symmetric(E, G, s["I2"], s["J"], s["Iw"], 9000.0, 1.0) == pytest.approx(
        460.5 * kNm, rel=0.01)
    m = [-330, 320, 250, -280]
    xs = [0.0, 3000.0, 6000.0, 9000.0]
    f = [(0, 0, 0, 0, 0, np.interp(x, xs, m) * kNm) for x in np.linspace(0.0, 9000.0, 13)]
    r = _run(s, 355.0, 9000.0, FrameDesign(C1=1.32), f, EC3(eta=1.0, ltb_method="rolled"))
    c = r[LTB]
    assert c.values["class"] == 3.0 and c.values["W"] == 1450e3
    assert c.values["Mcr"] == pytest.approx(607.7 * kNm, rel=0.01)
    assert c.values["lambda_LT"] == pytest.approx(0.92, abs=0.005)
    assert c.values["alpha_LT"] == 0.34 and "curve b" in c.clause


P363_MB_C1_1 = {   # [P363] Mb,Rd for C1 = 1.00, lengths 2 to 14 m (kNm)
    "457x191x67 (page C-83)": (UKB_457_191_67, (385, 331, 278, 231, 194, 165, 143, 125, 112, 101,
                                                 91.6, 82.9, 75.8)),
    "305x305x97 (page C-95)": (UKC_305_305_97, (438, 437, 417, 396, 375, 354, 333, 313, 294, 277,
                                                 260, 246, 232)),
}


@pytest.mark.parametrize("key", list(P363_MB_C1_1))
def test_p363_buckling_resistance_moment_table(key):
    """[P363] Mb,Rd for C1 = 1.0 (uniform moment, so C1 = 1.00 also from the moment diagram),
    method 6.3.2.3, lengths 2 to 14 m. MEd = 0.9 of the tabulated value."""
    sec, row = P363_MB_C1_1[key]
    for i, L in enumerate(range(2, 15)):
        r = _run(sec, 275.0, L * 1000.0, FrameDesign(), [(0, 0, 0, 0, 0, 0.9 * row[i] * kNm)] * 3,
                 EC3(ltb_method="rolled"))
        assert r[LTB].capacity == pytest.approx(row[i] * kNm, rel=0.01), L
        assert r[LTB].values["C1"] == 1.0


def test_ncr_torsional_p364_example_9():
    """[P364] Example 9 sheet 6: Ncr,T = 11 x 10^6 N (printed to 2 digits) for 356x368x129,
    Lcr = 6 m."""
    s = UKC_356_368_129
    n = ncr_torsional(E, G, s["A"], s["I3"], s["I2"], s["J"], s["Iw"], 6000.0)
    assert n == pytest.approx(11e6, rel=0.05)


# ----------------------------------------------------------- full model through the framework
def _example_10_model():
    """[P364] Example 10 as a model: 305x305x97 UKC S275 column, 6 m, pinned, tie at mid-height
    (l_minor = l_ltb = 0.5), axial load 2850 kN at the top."""
    s = UKC_305_305_97
    m = Model("P364 Example 10", "kN-m")
    m.add_material(Material("S275", 2.1e8, 0.2962962962962963, 0.0, fy=275e3))   # G = 81 000 MPa
    d = {k: v / 1e3 for k, v in s["dims"].items()}
    m.add_section(Section("305x305x97", "S275", s["A"] * 1e-6, s["I2"] * 1e-12, s["I3"] * 1e-12,
                          s["J"] * 1e-12, shape="I", dims=d, Wel2=s["Wel2"] * 1e-9,
                          Wel3=s["Wel3"] * 1e-9, Wpl2=s["Wpl2"] * 1e-9, Wpl3=s["Wpl3"] * 1e-9,
                          Iw=s["Iw"] * 1e-18))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 0, 0, 6.0, restraint=(True, True, False, False, False, True))
    m.add_frame("C1", "A", "B", "305x305x97")
    m.set_frame_design("C1", l_minor=0.5, l_ltb=0.5)
    m.add_load_case("N")
    m.add_nodal_load("N", "B", FZ=-2850.0)
    m.add_combination("ULS", {"N": 1.0}, basis="EN1990")
    return m


def test_p364_example_10_through_the_framework():
    """Example 10 through check_members: Nb,z,Rd = 2943 kN (ratio 2850 / 2943); no bending, so no
    lateral-torsional buckling or member interaction record. Equilibrium: reaction = load."""
    a = Analysis(_example_10_model()).run()
    rz = a.reaction("N", "A")[2] + a.reaction("N", "B")[2]
    assert abs(rz - 2850.0) <= 1e-9 * 2850.0
    mr = check_members(a, UK).members["C1"]
    ch = {c.name: c for c in mr.checks}
    assert ch["flexural buckling minor"].capacity == pytest.approx(2943 * kN, rel=0.01)
    assert ch["flexural buckling minor"].demand == pytest.approx(2850 * kN, rel=1e-9)
    assert LTB not in ch and "interaction (6.61)" not in ch and "interaction (6.62)" not in ch
    assert mr.status == "pass" and mr.governing.name == "flexural buckling minor"


def _uniform_moment_beam():
    """457x191x67 UKB S275, 6 m simply supported (fork supports), equal and opposite end moments
    of 150 kNm (uniform moment): [P363] page C-83 gives Mb,Rd = 194 kNm for C1 = 1.0, L = 6 m."""
    s = UKB_457_191_67
    m = Model("uniform moment", "kN-m")
    m.add_material(Material("S275", 2.1e8, 0.2962962962962963, 0.0, fy=275e3))
    d = {k: v / 1e3 for k, v in s["dims"].items()}
    m.add_section(Section("457x191x67", "S275", s["A"] * 1e-6, s["I2"] * 1e-12, s["I3"] * 1e-12,
                          s["J"] * 1e-12, shape="I", dims=d, Wel2=s["Wel2"] * 1e-9,
                          Wel3=s["Wel3"] * 1e-9, Wpl2=s["Wpl2"] * 1e-9, Wpl3=s["Wpl3"] * 1e-9,
                          Iw=s["Iw"] * 1e-18))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 6.0, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("B1", "A", "B", "457x191x67")
    m.add_load_case("M")
    m.add_nodal_load("M", "A", MY=150.0)
    m.add_nodal_load("M", "B", MY=-150.0)
    m.add_combination("ULS", {"M": 1.0}, basis="EN1990")
    return m


def test_uniform_moment_beam_through_the_framework():
    """C1 = 1.00 found from the linear (uniform) diagram by the framework stations; Mb,Rd =
    194 kNm [P363]. Equilibrium: no applied force, reactions sum to zero."""
    a = Analysis(_uniform_moment_beam()).run()
    rz = a.reaction("M", "A")[2] + a.reaction("M", "B")[2]
    assert abs(rz) <= 1e-9 * 150.0 / 6.0
    mr = check_members(a, EC3(ltb_method="rolled")).members["B1"]
    c = {c.name: c for c in mr.checks}[LTB]
    assert c.demand == pytest.approx(150 * kNm, rel=1e-9)
    assert c.values["C1"] == pytest.approx(1.0) and "psi = 1.000" in c.clause
    assert c.capacity == pytest.approx(194 * kNm, rel=0.01)
    assert c.values["kc"] == 1.0 and c.values["f"] == 1.0
