"""EN 1993-1-1 checks, step 3.3c: members in bending and axial compression, 6.3.3(4) (6.61) and
(6.62), with the interaction factors of Annex B (design/ec3.py).

References (all published; no reference value below is computed by RafiStruct):

[P364] SCI P364 "Steel Building Design: Worked Examples - Open Sections", The Steel Construction
       Institute, 2009 (UK National Annex, which allows Annex B for doubly symmetric sections).
       Example 11 (203x203x46 UKC S275, class 1, biaxial bending and compression, sheets 9-11 and
       the "Blue Book approach" of sheets 12-14); Example 12 (457x191x67 UKB S355, class 3,
       sheets 9-11).
[P374] SCI P374 "Steel Building Design: Worked Examples - Hollow Sections", The Steel
       Construction Institute, 2009. Example 5 sheets 6-7 and Example 6 sheets 7-8: Table B.1
       (sections not susceptible to torsional deformations); kyy and kzy = 0.6 kyy are the same
       rows for I-sections and hollow sections of class 1 and 2.
[P397] SCI P397 "Elastic Design of Single-Span Steel Portal Frame Buildings to Eurocode 3", The
       Steel Construction Institute, 2012, Appendix D: pages 150, 153, 155, 165 (Table B.2 kzy)
       and page 167 (Table B.3 with alpha_s < 0 and psi < 0, Table B.1 kyy).
[P399] SCI P399 "Design of Steel Portal Frame Buildings to Eurocode 3", The Steel Construction
       Institute, 2015: pages 144 and 148 (Table B.2 kzy).
[JRC]  "Eurocodes: Background & Applications - Design of Steel Buildings, Worked Examples",
       European Commission JRC, Report EUR 27346 EN, 2015, chapter 1 (L. Simoes da Silva and
       R. Simoes), recommended values of EN 1993-1-1: Example 6 (pages 68-71) and Example 7
       (pages 72-74). Values there are printed to 2 decimals (k factors to 3).

Values printed to 2 decimals are compared within one unit of the last digit (abs 0.01) when the
reference rounds its inputs (the docstring of the test says which), otherwise within 1 %.

Rows of Annex B that no published worked example found so far confirms are tested for the limits
and the continuity between the rows of Table B.3 and Tables B.1/B.2 (test names "..._continuity").
"""
import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design.ec3 import EC3, cm_linear, cm_table_b3, k_factors
from rafistruct.model import PINNED, FrameDesign

from test_design_ec3_buckling import HEB_320, IPE_360, UKC_305_305_97, _run, _sec, kN, kNm

I61, I62 = "interaction (6.61)", "interaction (6.62)"

# [P364] Example 11 sheet 2 and [P363] page B-8/B-9 (Iy, Iz consistent with the printed iy, iz)
UKC_203_203_46 = _sec(203.2, 203.6, 7.2, 11.0, 10.2, 58.7e2, 497e3, 450e3, 231e3, 152e3,
                      22.2e4, 4570e4, 1550e4, 0.143e12)


# --------------------------------------------------------------------- Table B.3 (Cm)
def test_cm_linear_diagrams():
    """Table B.3, linear diagram, Cm = 0.6 + 0.4 psi >= 0.4: [JRC] Ex 6 page 71 (psi = 0 -> 0.60,
    psi = 0.5 -> 0.80), Ex 7 page 74 (psi = -0.43 -> 0.43); [P364] Ex 11 sheet 10 (psi = 0 ->
    0.6); [P397] page 150 (psi = 870 / 1034 = 0.84 -> 0.937), page 153 (psi = 542 / 870 = 0.623 ->
    0.849)."""
    assert cm_linear(0.0) == pytest.approx(0.60)
    assert cm_linear(0.5) == pytest.approx(0.80)
    assert cm_linear(-0.43) == pytest.approx(0.43, abs=0.005)
    assert cm_linear(870 / 1034) == pytest.approx(0.937, abs=0.0005)
    assert cm_linear(542 / 870) == pytest.approx(0.849, abs=0.0005)
    assert cm_linear(-1.0) == 0.4                         # lower limit 0.4
    x = [0.0, 1.0, 2.0, 3.0]
    cm, note = cm_table_b3([-220.0, -110.0 * 4 / 3, -110.0 * 2 / 3, 0.0], x)
    assert cm == pytest.approx(0.6) and note == "Table B.3 linear diagram, psi = 0.000"
    cm, note = cm_table_b3([24.8, 13.0, 1.2, -10.6], x)       # [JRC] Ex 7: psi = -0.43
    assert cm == pytest.approx(0.43, abs=0.005) and "psi = -0.427" in note


def test_cm_span_moment_diagrams():
    """Table B.3 with a span moment, concentrated load column: [P364] Ex 12 sheet 10 (Cmy:
    Mh = 0, Ms = 146 kNm, alpha_h = 0 -> 0.9 + 0.1 alpha_h = 0.9; CmLT over the 3 m segment:
    Mh = 146, Ms = 79 kNm, alpha_s = 0.54 -> 0.2 + 0.8 alpha_s = 0.63); [P374] Ex 6 sheet 7
    (Mh = 10.1, Ms = -10.1 kNm, psi = 1, alpha_s = -1 -> -0.8 alpha_s = 0.8). Uniform load column:
    [P397] page 167 (Mh = 1101, other end -618, Ms = -216 kNm: psi = -0.56, alpha_s = -0.20,
    0.1 (1 - psi) - 0.8 alpha_s = 0.32 -> 0.4)."""
    cm, note = cm_table_b3([0.0, 146.0, 0.0], [0.0, 3.0, 6.0], load="point")
    assert cm == pytest.approx(0.9) and note.startswith("Table B.3 alpha_h = 0.000")
    cm, note = cm_table_b3([0.0, 79.0, 146.0], [0.0, 1.5, 3.0], load="point")
    assert cm == pytest.approx(0.63, abs=0.005) and "alpha_s = 0.541" in note
    cm, _ = cm_table_b3([10.1, -10.1, 10.1], [0.0, 1.0, 2.0], load="point")
    assert cm == pytest.approx(0.8)
    t = np.linspace(0.0, 1.0, 21)
    m = 1101.0 + (-618.0 - 1101.0) * t + (-216.0 - 241.5) * 4.0 * t * (1.0 - t)
    cm, note = cm_table_b3(m, t, load="uniform")
    assert cm == 0.4 and "alpha_s = -0.196, psi = -0.561, uniform load" in note


def test_cm_table_b3_continuity():
    """Rows of Table B.3 without a published worked example (uniform load with alpha_h, alpha_s < 0
    with psi >= 0, and alpha_h (1 + 2 psi)) meet the confirmed rows where |Ms| = |Mh|
    (alpha_s = alpha_h = +-1) and give 1.0 for a uniform moment."""
    x = [0.0, 1.0, 2.0]
    for load in ("uniform", "point"):
        for psi in (1.0, 0.5, 0.0, -0.5, -1.0):
            for sign in (1.0, -1.0):
                ms = sign * 1.0
                lo = cm_table_b3([1.0, ms * (1 - 1e-9), psi], x, load)[0]    # alpha_s side
                hi = cm_table_b3([1.0, ms * (1 + 1e-9), psi], x, load)[0]    # alpha_h side
                if abs(ms - (1.0 + psi) / 2.0) > 1e-6:                       # not linear
                    assert lo == pytest.approx(hi, abs=1e-6), (load, psi, sign)
    assert cm_table_b3([1.0, 1.0, 1.0], x)[0] == 1.0
    assert cm_table_b3([0.0, 1.0, 0.0], x, "uniform")[0] == pytest.approx(0.95)
    # the load type is not known: the larger of the two columns
    assert cm_table_b3([0.0, 1.0, 0.0], x)[0] == pytest.approx(0.95)
    assert cm_table_b3([1.0, -0.5, 1.0], x)[0] == pytest.approx(0.5)


def test_cm_diagram_that_does_not_fit():
    """Span moments on both sides of the chord do not fit Table B.3 (None, with the reason); one
    station only or no moment: 1.0."""
    cm, note = cm_table_b3([0.0, 1.0, -1.0, 0.0], [0.0, 1.0, 2.0, 3.0])
    assert cm is None and "does not fit Table B.3" in note
    assert cm_table_b3([5.0], [0.0])[0] == 1.0
    assert cm_table_b3([0.0, 0.0], [0.0, 1.0]) == (1.0, "1.0: no moment")


# --------------------------------------------------------------- Tables B.1 and B.2
def test_k_factors_class_1_and_2_table_b2():
    """Table B.1 kyy, kzz, kyz and Table B.2 kzy, class 1 and 2.
    [P364] Ex 11 sheets 10-11: Cmy = Cmz = CmLT = 0.6, lambda_y = 0.66, lambda_z = 1.13,
    chi_y = 0.8, chi_z = 0.47, NRk = 1614.3 kN, NEd = 590 kN: kyy = 0.73, kzz = 1.25,
    kyz = 0.75, kzy = 0.78.
    [JRC] Ex 6 page 71: Cmy = 0.60, CmLT = 0.80, lambda_y = 0.53, lambda_z = 1.04, chi_y = 0.90,
    chi_z = 0.58, NRk = 2581.9 kN, NEd = 280 kN: kyy = 0.624, kzy = 0.966.
    [JRC] Ex 7 page 74: Cmy = CmLT = 0.43, lambda_y = 0.42, lambda_z = 0.75, chi_y = 0.92,
    chi_z = 0.69, NRk = 5726.2 kN, NEd = 1704 kN: kyy = 0.46, kzy = 0.82."""
    k = k_factors(1, 0.6, 0.6, 0.6, 0.66, 1.13, 590 / (0.8 * 1614.3), 590 / (0.47 * 1614.3), True)
    assert k["kyy"] == pytest.approx(0.73, abs=0.005)
    assert k["kzz"] == pytest.approx(1.25, abs=0.005)
    assert k["kyz"] == pytest.approx(0.75, abs=0.005)
    assert k["kzy"] == pytest.approx(0.78, abs=0.005)
    k = k_factors(2, 0.6, 1.0, 0.8, 0.53, 1.04, 280 / (0.9 * 2581.9), 280 / (0.58 * 2581.9), True)
    assert k["kyy"] == pytest.approx(0.624, abs=0.0005)
    assert k["kzy"] == pytest.approx(0.966, abs=0.0005)
    k = k_factors(1, 0.43, 1.0, 0.43, 0.42, 0.75, 1704 / (0.92 * 5726.2), 1704 / (0.69 * 5726.2),
                  True)
    assert k["kyy"] == pytest.approx(0.46, abs=0.005)
    assert k["kzy"] == pytest.approx(0.82, abs=0.005)


def test_kzy_table_b2_class_1_and_2_portal_frames():
    """Table B.2 kzy = max(1 - 0.1 lambda_z nz / (CmLT - 0.25), 1 - 0.1 nz / (CmLT - 0.25)),
    nz = NEd / Nb,z,Rd: [P397] page 150 (CmLT 0.937, lambda_z 0.480, 271 / 4898 kN: 0.996),
    page 153 (CmLT 0.849, 271 / 3414 kN: 0.987; the sheet prints lambda_z = 0.480 in the formula
    but its value 0.987 and the segment's own lambda_z are 0.960), page 155 (CmLT 0.6, lambda_z
    1.588, 271 / 1710 kN: the lower bound 0.955 governs), page 165 (CmLT 0.6, lambda_z 0.739,
    109 / 3389 kN: 0.993); [P399] page 144 (CmLT 0.918, lambda_z 0.636, 338.5 / 5284 kN: 0.994),
    page 148 (CmLT 0.806, lambda_z 1.08, 338.5 / 3548 kN: 0.983)."""
    for cmlt, lam, n, ref in ((0.937, 0.480, 271 / 4898, 0.996), (0.849, 0.960, 271 / 3414, 0.987),
                              (0.6, 1.588, 271 / 1710, 0.955), (0.6, 0.739, 109 / 3389, 0.993),
                              (0.918, 0.636, 338.5 / 5284, 0.994),
                              (0.806, 1.08, 338.5 / 3548, 0.983)):
        assert k_factors(1, 1.0, 1.0, cmlt, 0.5, lam, 0.1, n, True)["kzy"] == pytest.approx(
            ref, abs=0.0005), (cmlt, lam)


def test_k_factors_table_b1():
    """Table B.1 (not susceptible to torsional deformations), class 1 and 2, kyy and kzy = 0.6 kyy:
    [P374] Ex 5 sheets 6-7 (Cmy = 0.6, lambda_y = 0.79, chi_y = 0.81, NRk = 1271 kN, NEd = 600 kN:
    kyy = 0.81, kzy = 0.49, which the sheet takes as 0.6 x the rounded kyy 0.81: compared within
    0.01); Ex 6 sheets 7-8 (Cmy = 0.8, lambda_y = 0.8, chi_y = 0.8,
    NRk = 1019 kN, NEd = 525 kN: kyy = 1.11, kzy = 0.67); [P397] page 167 (Cmy = 0.4,
    lambda_y = 0.889, Nb,y,Rd = 3300 kN, NEd = 109 kN: kyy = 0.41)."""
    k = k_factors(2, 0.6, 0.6, 1.0, 0.79, 0.79, 600 / (0.81 * 1271), 600 / (0.81 * 1271), False)
    assert k["kyy"] == pytest.approx(0.81, abs=0.005)
    assert k["kzy"] == pytest.approx(0.49, abs=0.01)
    k = k_factors(1, 0.8, 1.0, 1.0, 0.8, 0.8, 525 / (0.8 * 1019), 525 / (0.8 * 1019), False)
    assert k["kyy"] == pytest.approx(1.11, abs=0.005)
    assert k["kzy"] == pytest.approx(0.67, abs=0.005)
    assert k_factors(1, 0.4, 1.0, 1.0, 0.889, 1.0, 109 / 3300, 0.1, False)["kyy"] == \
        pytest.approx(0.41, abs=0.005)


def test_k_factors_class_3():
    """Class 3, [P364] Ex 12 sheets 10-11: Cmy = 0.9, CmLT = 0.63, lambda_y = 0.43,
    lambda_z = 0.96, chi_y = 0.94, chi_z = 0.62, NRk = 3035.3 kN, NEd = 1100 kN: kyy = 0.99
    (Table B.1), kzy = 0.93 (Table B.2, with 0.05)."""
    k = k_factors(3, 0.9, 1.0, 0.63, 0.43, 0.96, 1100 / (0.94 * 3035.3), 1100 / (0.62 * 3035.3),
                  True)
    assert k["kyy"] == pytest.approx(0.99, abs=0.005)
    assert k["kzy"] == pytest.approx(0.93, abs=0.005)


def test_k_factors_continuity():
    """Rows without a published worked example (class 3 kzz, kyz = kzz and Table B.1
    kzy = 0.8 kyy; Table B.2 kzy for lambda_z < 0.4) meet their limits: the class 3 expressions
    reach their upper bound at lambda = 1, the class 1-2 kzz at lambda_z = 1, the two kzy rows of
    Table B.2 agree at lambda_z = 0.4, and nothing changes with n = 0 except Cm."""
    for cls in (1, 3):
        k = k_factors(cls, 0.7, 0.8, 0.6, 1.0, 1.0, 0.5, 0.5, False)
        assert k["kyy"] == pytest.approx(0.7 * (1.0 + (0.8 if cls == 1 else 0.6) * 0.5))
        assert k["kzz"] == pytest.approx(0.8 * (1.0 + (1.4 if cls == 1 else 0.6) * 0.5))
        assert k["kyz"] == pytest.approx((0.6 if cls == 1 else 1.0) * k["kzz"])
        assert k["kzy"] == pytest.approx((0.6 if cls == 1 else 0.8) * k["kyy"])
        k0 = k_factors(cls, 0.7, 0.8, 0.6, 1.3, 1.3, 0.0, 0.0, True)
        assert (k0["kyy"], k0["kzz"], k0["kzy"]) == pytest.approx((0.7, 0.8, 1.0))
    below = k_factors(1, 1.0, 1.0, 0.6, 0.5, 0.4 - 1e-12, 0.5, 0.5, True)["kzy"]
    above = k_factors(1, 1.0, 1.0, 0.6, 0.5, 0.4, 0.5, 0.5, True)["kzy"]
    assert below == pytest.approx(above, abs=1e-9)
    assert k_factors(1, 1.0, 1.0, 0.6, 0.5, 0.1, 0.05, 0.05, True)["kzy"] == pytest.approx(0.7)
    # class 3 has one kzy row for every lambda_z
    k3 = k_factors(3, 1.0, 1.0, 0.6, 0.5, 0.1, 0.5, 0.5, True)["kzy"]
    assert k3 == pytest.approx(1.0 - 0.05 * 0.1 * 0.5 / 0.35)


# ------------------------------------------------------------------ member checks
def _ex11_forces(n=11):
    """[P364] Example 11: 590 kN, My = 30 kNm and Mz = 1 kNm at the top, 0 at the base (psi = 0
    about both axes), L = 5 m."""
    return [(-590 * kN, 0, 0, 0, 1 * kNm * k / (n - 1), 30 * kNm * k / (n - 1)) for k in range(n)]


def test_p364_example_11_member():
    """[P364] Example 11, braced column (braced_major = braced_minor = True): chi_y = 0.80,
    chi_z = 0.47, Cm = 0.6, k factors as test_k_factors_class_1_and_2_table_b2 (the sheet rounds
    chi_y to 0.80 and lambda_y to 0.66; exact 0.81 and 0.653). The final ratios are compared with
    the "Blue Book approach" of sheet 14 (Nb,y,Rd = 1310 kN, Nb,z,Rd = 762 kN from P363, Mb,Rd =
    135 kNm for C1 = 1.78): 0.62 and 0.97. The ratios of sheet 11 (0.64, 0.98) use chi_LT = 0.94
    from the simplified slenderness of SCI P362, which the sheet calls conservative; RafiStruct
    computes Mcr (C1 = 1.77) and 6.3.2.2(4) lets lateral-torsional buckling be ignored
    (chi_LT = 1)."""
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True, braced_minor=True),
             _ex11_forces(), EC3(ltb_method="rolled"))
    c = r[I62]
    v = c.values
    assert v["chi_y"] == pytest.approx(0.80, abs=0.01) and v["chi_z"] == pytest.approx(0.47,
                                                                                       abs=0.005)
    assert v["Cmy"] == v["Cmz"] == v["CmLT"] == pytest.approx(0.6)
    assert v["kyy"] == pytest.approx(0.73, abs=0.01)
    assert v["kzz"] == pytest.approx(1.25, abs=0.005)
    assert v["kyz"] == pytest.approx(0.75, abs=0.005)
    assert v["kzy"] == pytest.approx(0.78, abs=0.005)
    assert v["class"] == 1.0 and v["chi_LT"] == 1.0
    assert v["NEd"] == 590 * kN and v["My_Ed"] == pytest.approx(30 * kNm)
    assert v["Mz_Ed"] == pytest.approx(1 * kNm)
    assert r[I61].ratio == pytest.approx(0.62, rel=0.01)
    assert c.ratio == pytest.approx(0.97, rel=0.01)
    assert c.combination == "C" and c.station == 5000.0
    assert "Annex B Table B.2" in c.clause and "CmLT Table B.3 linear diagram" in c.clause
    assert r[I61].clause.startswith("6.3.3(4) (6.61)") and c.clause.startswith("6.3.3(4) (6.62)")


def test_jrc_example_7_member():
    """[JRC] Example 7 pages 72-74: HEB 320 S355, L = 4.335 m, NEd = 1704 kN, My = 24.8 kNm at the
    base and -10.6 kNm at the top (linear), non-sway (braced_major = True), method 6.3.2.3:
    chi_y = 0.92, chi_z = 0.69, chi_LT,mod = 1.00, Cmy = CmLT = 0.43, kyy = 0.46, kzy = 0.82,
    (6.61) = 0.34, (6.62) = 0.46. (The example uses iy = 13.58 cm in lambda_y, the section has
    13.82 cm; chi_y is 0.92 either way.)"""
    f = [(-1704 * kN, 0, 0, 0, 0, (24.8 - 35.4 * k / 10) * kNm) for k in range(11)]
    r = _run(HEB_320, 355.0, 4335.0, FrameDesign(braced_major=True), f, EC3(ltb_method="rolled"))
    v = r[I61].values
    assert v["chi_y"] == pytest.approx(0.92, abs=0.005)
    assert v["chi_z"] == pytest.approx(0.69, abs=0.005)
    assert v["chi_LT"] == 1.0
    assert v["Cmy"] == pytest.approx(0.43, abs=0.005) and v["CmLT"] == v["Cmy"]
    assert v["kyy"] == pytest.approx(0.46, abs=0.005)
    assert v["kzy"] == pytest.approx(0.82, abs=0.005)
    assert r[I61].ratio == pytest.approx(0.34, abs=0.005)
    assert r[I62].ratio == pytest.approx(0.46, abs=0.005)
    assert r[I61].station == 0.0                 # station of the largest moment


def test_jrc_example_6_class_4_at_the_base():
    """[JRC] Example 6 page 69 notes that the IPE 360 S355 column is class 4 at its base, where it
    is in compression alone: the class is the least favourable along the member, so the
    interaction is not supported (the example takes the class at the section with the largest
    utilisation; EN 1993-1-1 gives no rule)."""
    f = [(-280 * kN, 0, 0, 0, 0, -(220 * k / 20) * kNm) for k in range(21)]
    r = _run(IPE_360, 355.0, 6000.0, FrameDesign(braced_major=True, l_minor=0.5, l_ltb=0.5), f,
             EC3(ltb_method="rolled"))
    for name in (I61, I62):
        assert r[name].status == NOT_SUPPORTED
        assert r[name].reason.startswith("class 4 cross-section at a station of the member")
        assert r[name].clause == "6.3.3(4) (6.61), (6.62), Annex B"


def test_sway_intermediate_bracing_and_restrained_member():
    """Cm rules of the design data: not braced against sway (default) -> Cmy, Cmz at least 0.9
    (Table B.3, sway buckling mode); intermediate braced points (l < 1) -> 1.0; a laterally
    restrained member uses Table B.1 (kzy = 0.6 kyy) with chi_LT = 1 and has no CmLT."""
    code = EC3(ltb_method="rolled")
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), _ex11_forces(), code)[I61]
    assert r.values["Cmy"] == r.values["Cmz"] == 0.9 and r.values["CmLT"] == pytest.approx(0.6)
    assert "0.9: sway buckling mode not excluded (FrameDesign.braced_major False)" in r.clause
    assert "FrameDesign.braced_minor False" in r.clause
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True, braced_minor=True,
                                                        l_minor=0.5, l_ltb=0.5),
             _ex11_forces(), code)[I61]
    assert r.values["Cmy"] == pytest.approx(0.6)
    assert r.values["Cmz"] == r.values["CmLT"] == 1.0
    assert "Cmz 1.0: intermediate braced points (safe side)" in r.clause
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True, braced_minor=True,
                                                        ltb_restrained=True),
             _ex11_forces(), code)
    v = r[I62].values
    assert "CmLT" not in v and v["chi_LT"] == 1.0
    assert v["kzy"] == pytest.approx(0.6 * v["kyy"])
    assert "Table B.1 (laterally restrained member)" in r[I62].clause
    assert "lateral-torsional buckling" not in r


def test_class_3_member_uses_elastic_moduli():
    """A class 3 member (305x305x97 UKC S355, flange c/t = 8.6 > 9 eps = 7.3 x ... class 3, as
    [P364] Example 5) uses Wel in My,Rk and Mz,Rk and the class 3 rows."""
    f = [(-500 * kN, 0, 0, 0, 0, 100 * kNm * k / 4) for k in range(5)]
    r = _run(UKC_305_305_97, 355.0, 4000.0, FrameDesign(braced_major=True), f, EC3())
    v = r[I61].values
    assert v["class"] == 3.0
    assert v["My_Rk"] == pytest.approx(1450e3 * 355.0) and v["Mz_Rk"] == pytest.approx(479e3 * 355.0)


def test_tension_and_no_moment_give_no_interaction():
    """6.3.3 is for compression with bending: tension with bending and compression alone give no
    interaction record."""
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), [(100 * kN, 0, 0, 0, 0, 10 * kNm)] * 3,
             EC3())
    assert I61 not in r and I62 not in r
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), [(-100 * kN, 0, 0, 0, 0, 0)] * 3, EC3())
    assert I61 not in r and I62 not in r


def _ex11_model():
    """[P364] Example 11 as a model: 5 m column, pinned base, top held laterally, 590 kN with
    30 kNm about the major axis and 1 kNm about the minor axis at the top."""
    s = UKC_203_203_46
    m = Model("P364 Example 11", "kN-m")
    m.add_material(Material("S275", 2.1e8, 0.2962962962962963, 0.0, fy=275e3))   # G = 81 000 MPa
    d = {k: v / 1e3 for k, v in s["dims"].items()}
    m.add_section(Section("203x203x46", "S275", s["A"] * 1e-6, s["I2"] * 1e-12, s["I3"] * 1e-12,
                          s["J"] * 1e-12, shape="I", dims=d, Wel2=s["Wel2"] * 1e-9,
                          Wel3=s["Wel3"] * 1e-9, Wpl2=s["Wpl2"] * 1e-9, Wpl3=s["Wpl3"] * 1e-9,
                          Iw=s["Iw"] * 1e-18))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 0, 0, 5.0, restraint=(True, True, False, False, False, True))
    m.add_frame("C1", "A", "B", "203x203x46")
    m.set_frame_design("C1", braced_major=True, braced_minor=True)
    m.add_load_case("L")
    m.add_nodal_load("L", "B", FZ=-590.0, MY=30.0, MX=1.0)
    m.add_combination("ULS", {"L": 1.0}, basis="EN1990")
    return m


def test_p364_example_11_through_the_framework():
    """Example 11 through the analysis and check_members: the same ratios as the Blue Book approach
    (0.62, 0.97); equilibrium: reactions = load, and the reaction moments balance the applied
    moments with the lateral reactions."""
    a = Analysis(_ex11_model()).run()
    ra, rb = a.reaction("L", "A"), a.reaction("L", "B")
    assert abs(ra[2] + rb[2] - 590.0) <= 1e-9 * 590.0
    assert abs(ra[0] + rb[0]) <= 1e-9 * 590.0 and abs(ra[1] + rb[1]) <= 1e-9 * 590.0
    # moment about A: 5 m lever of the top reactions against the applied moments
    assert abs(30.0 + 5.0 * rb[0]) <= 1e-9 * 30.0 and abs(1.0 - 5.0 * rb[1]) <= 1e-9 * 30.0
    mr = check_members(a, EC3(ltb_method="rolled")).members["C1"]
    ch = {c.name: c for c in mr.checks}
    assert ch[I61].ratio == pytest.approx(0.62, rel=0.01)
    assert ch[I62].ratio == pytest.approx(0.97, rel=0.01)
    assert ch[I62].values["Cmy"] == pytest.approx(0.6) and ch[I62].values["Cmz"] == \
        pytest.approx(0.6)
    assert mr.governing.name == I62 and mr.status == "pass"


def test_braced_fields():
    """FrameDesign.braced_major / braced_minor: validated, saved in JSON, and old files without
    them open with False (CLAUDE.md: new fields get a default)."""
    import json
    for k in ("braced_major", "braced_minor"):
        with pytest.raises(ValueError, match=f"Frame 'F1' design data: {k} must be True or False"):
            FrameDesign(**{k: "yes"}).check("F1")
    m = Model("m", "kN-m")
    m.add_material(Material("S", 2e8))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 1, 0, 0)
    m.add_section(Section("s", "S", 1.0, 1.0, 1.0, 1.0))
    m.add_frame("F1", "A", "B", "s")
    m.set_frame_design("F1", braced_major=True, braced_minor=True)
    d = json.loads(json.dumps(m.to_dict()))
    assert d["frame_design"]["F1"]["braced_major"] is True
    assert d["frame_design"]["F1"]["braced_minor"] is True
    del d["frame_design"]["F1"]["braced_major"], d["frame_design"]["F1"]["braced_minor"]
    fd = Model.from_dict(d).design_data("F1")
    assert fd.braced_major is False and fd.braced_minor is False
