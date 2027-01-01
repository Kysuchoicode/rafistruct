"""Bending about both axes without axial force: EC3 (6.2.9.1, 6.2.9.2, 6.3.3 with NEd = 0) and AISC
360-22 (H1-1b with Pr = 0).

References (printed values; none is computed by RafiStruct):
[P385] SCI P385 "Design of steel beams in torsion", 2011, Example 1 (page 94) and Example 2 (pages
       103-105): beams without axial force. EN 1993-6 (A.1) is printed term by term, so its two
       bending terms My,Ed / Mb,Rd + Cmz Mz,Ed / Mz,Rd can be compared without the warping term.
[P364] SCI P364, 2009: resistances Mc,y,Rd and Mc,z,Rd of the sections below follow from the printed
       moduli of the examples; see each test.
[DE16] AISC Design Examples v16.0, 2023, Example H.1B page H-4: W14x99, Lb = 14 ft,
       phi_b Mnx = 642 kip-ft, phi_b Mny = 311 kip-ft.
[HAMA] S.M. Hama, "Design of Steel Structure", course notes 2018-2019, University of Anbar, College of
       Engineering, Chapter Six "Biaxial Bending", Example 6-1, pages 5-6 (LRFD, AISC Specification,
       edition not stated; F2, F6 and the interaction for Pr = 0 are the same in AISC 360-22).

No published example of the complete cross-section check (6.41) with zero axial force was available.
Its test puts published resistances into the formula of the code clause and checks that the result is
the limit of the case with a very small axial force, which is compared with [P364] Example 11 in
test_design_ec3.py.
"""
import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces, check_members
from rafistruct.design.ec3 import EC3, mcr_doubly_symmetric
from rafistruct.model import PINNED, FrameDesign

import test_design_aisc360_interaction as aisc
from test_design_ec3 import UKC_203_203_46 as _UKC46, _run as _station
from test_design_ec3_buckling import (E, G, LTB, UKB_457_191_67,
                                      UKC_305_305_97, _run, _sec, kN, kNm)

AB, I61, I62 = "axial + bending", "interaction (6.61)", "interaction (6.62)"
UK = EC3(eta=1.0, ltb_method="rolled")

# [P385] Example 1 (254x254x73 UKC) and Example 2 (533x210x101 UKB), properties as printed (mm)
UKC73 = _sec(254.1, 254.6, 8.6, 14.2, 12.7, 93.1e2, 992e3, 898e3, 465e3, 307e3, 57.6e4, 11400e4,
             3910e4, 0.562e12)
UKB101 = _sec(536.7, 210.0, 10.8, 17.4, 12.7, 129e2, 2610e3, 2290e3, 399e3, 256e3, 101e4, 61500e4,
              2690e4, 1.81e12)


def _biaxial(sec, fy, L, my, mz, mcr=None, N=0.0, shape=None, code=UK, **design):
    """Checks with My and Mz (N mm) of the same diagram along the member; mcr: published Mcr,
    entered through C1."""
    xs = np.linspace(0.0, 1.0, 9)
    k = shape(xs) if shape else 4.0 * xs * (1.0 - xs)
    if mcr:
        design["C1"] = mcr / mcr_doubly_symmetric(E, G, sec["I2"], sec["J"], sec["Iw"], L, 1.0)
    f = [(N, 0, 0, 0, mz * v, my * v) for v in k]
    return _run(sec, fy, L, FrameDesign(braced_major=True, braced_minor=True, **design), f, code)


# --------------------------------------------------------------------------- EC3, member
def test_p385_example_1_bending_terms():
    """[P385] Example 1 pages 94-95: Mcr = 1049, Mb,Rd = 259, Mz,Rk = 128 kNm, terms My,Ed / 259 and
    Cmz Mz,Ed / 128. The book uses Cmz = 0.9 (concentrated load); RafiStruct does not know the load type
    and takes the larger Table B.3 value, 0.95. The moments of the example (102 and 5.4 kNm) are
    doubled: My,Ed = 102 is below 0.16 Mcr, where 6.3.2.2(4) lets lateral-torsional buckling be ignored
    (chi_LT = 1), which the book does not use."""
    r = _biaxial(UKC73, 275.0, 4000.0, 204 * kNm, 10.8 * kNm, mcr=1049 * kNm,
                 shape=lambda x: 1.0 - abs(2.0 * x - 1.0))
    assert r[LTB].capacity == pytest.approx(259 * kNm, rel=0.01)
    v = r[I62].values
    assert v["Mz_Rk"] == pytest.approx(128 * kNm, rel=0.01)
    assert v["Cmz"] == pytest.approx(0.95) and v["kzy"] == 1.0
    assert r[I62].ratio == pytest.approx(204 / 259 + 0.95 * 10.8 / 128, rel=0.01)
    assert "EN 1993-6 (A.1)" in r[I62].clause and r[I62].member_check
    assert r[I61].ratio < r[I62].ratio
    assert "chi_y" not in v and v["NEd"] == 0.0


def test_p385_example_2_bending_terms():
    """[P385] Example 2 pages 103-105: My,Ed = 133.5, Mz,Ed = 9.2 kNm, fy = 265, Mcr = 320,
    Mb,Rd = 277, Mz,Rd = 106 kNm, Cmz = 0.95: 0.482 + 0.95 x 0.09, printed 0.48 + 0.09."""
    r = _biaxial(UKB101, 265.0, 7500.0, 133.5 * kNm, 9.2 * kNm, mcr=320 * kNm)
    assert r[LTB].capacity == pytest.approx(277 * kNm, rel=0.01)
    assert r[I62].ratio == pytest.approx(133.5 / 277 + 0.95 * 9.2 / 106, rel=0.01)
    assert r[I62].ratio == pytest.approx(0.48 + 0.09, abs=0.01)


def test_member_ratio_is_the_limit_of_a_very_small_compression():
    """lambda_z >= 0.4: the same (6.61) and (6.62) for N = 0 and N = -1 N. Tension: as N = 0."""
    a, b, t = (_biaxial(UKC73, 275.0, 6000.0, 102 * kNm, 5.4 * kNm, N=n) for n in (0.0, -10.0, 1e5))
    assert b[I62].values["lambda_z"] > 0.4
    for name in (I61, I62):
        assert a[name].ratio == pytest.approx(b[name].ratio, rel=1e-4)
        assert t[name].ratio == pytest.approx(a[name].ratio, rel=1e-12)
    assert "flexural buckling minor" not in a and "flexural buckling minor" not in t


def test_member_no_reduction_of_kzy_for_a_stocky_member():
    """Table B.2 allows kzy = 0.6 + lambda_z for lambda_z < 0.4; EN 1993-6 (A.1) has no reduction of
    the My term, so kzy = 1 without compression (never less than with a very small one)."""
    a, b = (_biaxial(UKC73, 275.0, 1500.0, 102 * kNm, 5.4 * kNm, N=n) for n in (0.0, -1e2))
    assert b[I62].values["lambda_z"] < 0.4 and b[I62].values["kzy"] < 1.0
    assert a[I62].values["kzy"] == 1.0 and a[I62].ratio > b[I62].ratio


def test_member_restrained_missing_data_and_single_axis():
    r = _biaxial(UKC73, 275.0, 4000.0, 102 * kNm, 5.4 * kNm, ltb_restrained=True)
    assert "Table B.1" in r[I62].clause and "(A.1)" not in r[I62].clause and "NEd = 0" in r[I62].clause
    assert r[I61].ratio == pytest.approx(0.95 * 102e6 / (992e3 * 275) + 0.6 * 0.95 * 5.4e6 / (465e3 * 275))
    for my, mz in ((102.0, 0.0), (0.0, 5.4)):
        r = _biaxial(UKC73, 275.0, 4000.0, my * kNm, mz * kNm)
        assert not {AB, I61, I62} & set(r)
    r = _biaxial(dict(UKC73, I2=None), 275.0, 4000.0, 102 * kNm, 5.4 * kNm)
    for name in (LTB, I61, I62):
        assert r[name].status == NOT_SUPPORTED
    slender = _sec(1030.0, 200.0, 6.0, 5.0, 0.0, 8.0e3, 3.0e6, 2.6e6, 0.1e6, 0.07e6, 1e5, 1.3e9, 6.7e6, 1.7e12)
    r = _biaxial(slender, 355.0, 4000.0, 10 * kNm, 1 * kNm)
    for name in (AB, I61, I62):
        assert r[name].status == NOT_SUPPORTED and "class 4" in r[name].reason


# --------------------------------------------------------------------------- EC3, cross-section
def test_section_class_1_6_41():
    """6.2.9.1(6) (6.41) with n = 0: alpha = 2, beta = 1, MN = Mpl. [P364] Example 11 section
    (203x203x46 UKC S275): Mpl,y = 497 x 0.275 = 136.7, Mpl,z = 231 x 0.275 = 63.5 kNm."""
    f = lambda n: (n, 0, 0, 0, 0.5 * 63.525 * kNm, 0.9 * 136.675 * kNm)
    r = _station(_UKC46, 275.0, f(0.0))
    assert r[AB].ratio == pytest.approx(0.9 ** 2 + 0.5, rel=1e-9)
    assert r[AB].values["beta_641"] == 1.0 and "(6.41)" in r[AB].clause
    assert r["bending M3"].ratio < 1.0 and r["bending M2"].ratio < 1.0 and r[AB].status == "fail"
    assert _station(_UKC46, 275.0, f(-1.0))[AB].ratio == pytest.approx(r[AB].ratio, rel=1e-5)


def test_section_class_3_6_42_and_high_shear():
    """6.2.9.2(1) (6.42) without N: sum of the elastic bending stresses. [P364] Example 5: class 3,
    Mc,y,Rd = 515 kNm; Wel,z = 479 cm3 (P363)."""
    r = _station(UKC_305_305_97, 355.0, (0, 0, 0, 0, 34 * kNm, 330 * kNm))
    assert r[AB].ratio == pytest.approx(330 / 515 + 34e6 / (479e3 * 355), rel=0.005)
    assert "(6.42)" in r[AB].clause and r[AB].quantity == "stress"
    r = _station(UKC_305_305_97, 355.0, (0, 600 * kN, 0, 0, 34 * kNm, 330 * kNm))
    assert r[AB].status == NOT_SUPPORTED and r[AB].reason.startswith("bending about both axes and shear")


# --------------------------------------------------------------------------- AISC
def _w14(P, mx, my, k=None):
    xs = np.linspace(0.0, 1.0, 9)
    k = np.ones(9) if k is None else k
    return aisc._member(aisc._section("W14X99"), 14.0, [(P, 0, 0, 0, my * 12 * v, mx * 12 * v) for v in k], xs)


def test_aisc_biaxial_example_w21x68():
    """[HAMA] Example 6-1: W21x68, A992, 12 ft, braced at the ends, uniform moments Mux = 288 and
    Muy = 36 kip-ft: Mnx = 548.6, Mny = 101.7 kip-ft, 288 / (0.9 x 548.6) + 36 / (0.9 x 101.7) = 0.977.
    Properties: Zx, Sx, Zy, Sy as printed, the others from the AISC Shapes Database v14.1."""
    dims = {"depth": 21.1, "flange_width": 8.27, "flange_thickness": 0.685, "web_thickness": 0.43,
            "root_radius": 0.505}
    s = Section("W21X68", "A992", 20.0, 64.7, 1480.0, 2.45, shape="I", dims=dims, Wel2=15.7, Wel3=140.0,
                Wpl2=24.4, Wpl3=160.0, Iw=6760.0)
    r = aisc._member(s, 12.0, [(0, 0, 0, 0, 36.0 * 12, 288.0 * 12)] * 9, np.linspace(0.0, 1.0, 9))
    assert r["bending M3"].capacity == pytest.approx(0.9 * 548.6 * aisc.KIP_FT, rel=0.01)
    assert r["bending M2"].capacity == pytest.approx(0.9 * 101.7 * aisc.KIP_FT, rel=0.01)
    assert r[AB].ratio == pytest.approx(0.977, rel=0.01)


def test_aisc_h1_1b_without_axial_force():
    """(H1-1b) with Pr = 0: Mrx / Mcx + Mry / Mcy with the strengths of [DE16] H.1B, 642 and 311 kip-ft."""
    r = _w14(0.0, 250.0, 80.0)[AB]
    assert r.ratio == pytest.approx(250 / 642 + 80 / 311, rel=0.01)
    assert "(H1-1b), flexure about both axes, Pr = 0" in r.clause and r.values["Pr"] == 0.0
    assert r.member_check
    for P in (-0.01, 0.01):
        assert _w14(P, 250.0, 80.0)[AB].ratio == pytest.approx(r.ratio, rel=1e-4)
    r = _w14(0.0, 600.0, 290.0)
    assert r["bending M3"].ratio < 1.0 and r["bending M2"].ratio < 1.0 and r[AB].status == "fail"
    assert AB not in _w14(0.0, 250.0, 0.0) and AB not in _w14(0.0, 0.0, 80.0)


def test_aisc_station_of_the_largest_moment():
    k = np.array([0.0, 0.3, 0.6, 0.8, 0.9, 1.0, 0.7, 0.3, 0.0])
    r = _w14(0.0, 250.0, 80.0, k)[AB]
    assert r.station == pytest.approx(5 / 8 * 14 * 12 * aisc.U.length)


# --------------------------------------------------------------------------- through the framework
@pytest.mark.parametrize("ec3", [True, False])
def test_inclined_beam_loaded_about_both_axes(ec3):
    """Simply supported beam with uniform loads in both directions: M = w L^2 / 8 (analytical), the two
    moments are checked together, and the reactions equal the loads."""
    s = UKB_457_191_67
    m, L, wz, wy = Model("beam", "kN-m"), 6.0, 60.0, 5.0
    m.add_material(Material("S275", E * 1e3, E / (2 * G) - 1.0, 0.0, fy=275e3, fu=430e3))
    m.add_section(Section("UKB", "S275", s["A"] * 1e-6, s["I2"] * 1e-12, s["I3"] * 1e-12, s["J"] * 1e-12,
                          shape="I", dims={k: v / 1e3 for k, v in s["dims"].items()}, Iw=s["Iw"] * 1e-18,
                          **{w: s[w] * 1e-9 for w in ("Wel2", "Wel3", "Wpl2", "Wpl3")}))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("B1", "A", "B", "UKB")
    m.add_load_case("W")
    m.add_distributed_load("W", "B1", "Z", -wz)
    m.add_distributed_load("W", "B1", "Y", -wy)
    m.add_combination("U", {"W": 1.0}, basis="EN1990" if ec3 else "ASCE7")
    a = Analysis(m).run()
    R = a.reaction("W", "A") + a.reaction("W", "B")
    assert abs(R[1] - wy * L) <= 1e-9 * wy * L and abs(R[2] - wz * L) <= 1e-9 * wz * L
    code = UK if ec3 else aisc.CODE
    r = {c.name: c for c in check_members(a, code).members["B1"].checks}
    my, mz = wz * L ** 2 / 8 * kNm, wy * L ** 2 / 8 * kNm
    if ec3:
        assert r[AB].ratio == pytest.approx((my / (1470e3 * 275)) ** 2 + mz / (237e3 * 275), rel=1e-9)
        assert r[I62].ratio > r[LTB].ratio
    else:
        assert r[AB].ratio == pytest.approx(r["bending M3"].ratio + r["bending M2"].ratio, rel=1e-6)


# --------------------------------------------------------------------------- AISC H1.1, every branch
def _member(sec, rows, length_ft=14.0, **design):
    """rows: {combination: [(P, M2, M3) in kip, kip-ft at equal stations]}."""
    U, st = aisc.U, []
    L = length_ft * 12 * U.length
    for combo, r in rows.items():
        for x, (P, my, mx) in zip(np.linspace(0.0, L, len(r)), r):
            st.append(StationForces(combo, x, np.array([P * aisc.KIP, 0, 0, 0, my * aisc.KIP_FT, mx * aisc.KIP_FT])))
    md = MemberData("M1", L, U.section(aisc._section(sec)), U.material(aisc.STEEL), FrameDesign(**design),
                    list(rows), st)
    return {c.name: c for c in aisc.CODE.check_member(md)}


def test_aisc_noise_is_not_a_force():
    """Forces below 1e-9 of the strengths are zero: no interaction, and Pr = 0 in the record."""
    for row in [(0.0, 1e-7, 250.0), (0.0, 80.0, 1e-7), (1e-7, 0.0, 250.0), (-1e-7, 80.0, 0.0), (-300.0, 1e-7, 1e-7)]:
        assert AB not in _member("W14X99", {"C": [row] * 9})
    for P in (1e-7, -1e-7):
        c = _member("W14X99", {"C": [(P, 80.0, 250.0)] * 9})[AB]
        assert c.values["Pr"] == 0.0 and "Pr = 0" in c.clause


def test_aisc_axial_force_with_bending_about_one_axis():
    """(H1-1a) / (H1-1b) with one moment only; strengths of [DE16] H.1B (phi_c Pn = 1130 kips)."""
    for P, load in ((-400.0, "compression and flexure"), (400.0, "tension and flexure")):
        x = _member("W14X99", {"C": [(P, 0.0, 250.0)] * 9})[AB]
        y = _member("W14X99", {"C": [(P, 80.0, 0.0)] * 9})[AB]
        Pc = 1130.0 if P < 0 else 0.9 * 50 * 29.1
        assert x.values["Mry"] == 0.0 and y.values["Mrx"] == 0.0 and y.values["Mcx"] == 0.0
        assert y.ratio == pytest.approx(400 / Pc + 8 / 9 * 80 / 311, rel=0.01)
        if P < 0:                      # under tension Cb, and so Mcx, is increased (H1.2)
            assert x.ratio == pytest.approx(400 / Pc + 8 / 9 * 250 / 642, rel=0.01)
        for c in (x, y):
            assert load in c.clause and c.clause.startswith("H1.1 (H1-1a), ")
    # a small moment is still a moment
    c = _member("W14X99", {"C": [(-100.0, 0.01, 250.0)] * 9})[AB]
    assert c.values["Mry"] == pytest.approx(0.01 * aisc.KIP_FT)


def test_aisc_every_combination_and_the_station_of_the_axial_force():
    """The combinations are separate (forces of different combinations are not mixed), one without an
    interaction does not stop the next, and the record stands at the largest axial force."""
    zero, both = [(0.0, 0.0, 0.0)] * 9, [(0.0, 80.0, 250.0)] * 9
    c = _member("W14X99", {"A": zero, "B": both, "C": [(-400.0, 0.0, 0.0)] * 9})[AB]
    assert c.combination == "B" and c.ratio == pytest.approx(250 / 642 + 80 / 311, rel=0.01)
    for sign in (-1.0, 1.0):
        rows = [(sign * 40.0 * k, 10.0, 25.0 * (9 - k)) for k in range(1, 9)]
        c = _member("W14X99", {"C": rows})[AB]
        assert c.station == pytest.approx(14 * 12 * aisc.U.length)
        assert c.values["Pr"] == pytest.approx(320.0 * aisc.KIP)


def test_aisc_flexural_strength_of_the_interaction():
    """Mcx is the smaller of the lateral-torsional and flange local buckling strengths, and Cb is increased
    only by tension: equal to the strength of the bending check of the same member (checked against
    [DE16] in test_design_aisc360.py) for compression and for Pr = 0."""
    for L in (4.0, 14.0, 30.0):
        for P in (0.0, -50.0):
            r = _member("W14X99", {"C": [(P, 20.0, 100.0)] * 9}, length_ft=L)
            assert r[AB].values["Mcx"] == pytest.approx(r["bending M3"].capacity, rel=1e-12)


def test_aisc_not_supported_parts_and_reasons():
    """k_ltb != 1 is not supported for major axis flexure: the interaction says which axis, and only when
    that axis carries a moment."""
    r = _member("W14X99", {"C": [(-100.0, 0.0, 250.0)] * 9}, k_ltb=0.8)
    assert r["bending M3"].status == NOT_SUPPORTED
    c = r[AB]
    assert c.status == NOT_SUPPORTED and c.reason == "major axis flexure is not supported"
    assert c.clause == "AISC 360-22 H1.1" and c.combination == "C"
    c = _member("W14X99", {"C": [(-100.0, 80.0, 0.0)] * 9}, k_ltb=0.8)[AB]
    assert c.status != NOT_SUPPORTED


def test_aisc_mcx_is_the_smallest_over_the_unbraced_segments():
    """Braced at midspan: one half with a uniform moment (Cb = 1.0), the other with a moment falling to
    zero (Cb = 1.67). Mcx is the strength of the uniform half, whichever comes first: that of a member
    of half the length under a uniform moment."""
    k = [1.0] * 9 + [1.0 - j / 8 for j in range(1, 9)]
    half = _member("W14X82", {"C": [(0.0, 20.0, 100.0)] * 9}, length_ft=20.0)[AB].values["Mcx"]
    for shape in (k, k[::-1]):
        rows = {"C": [(0.0, 20.0 * v, 100.0 * v) for v in shape]}
        c = _member("W14X82", rows, length_ft=40.0, l_ltb=0.5)[AB]
        assert c.values["Mcx"] == pytest.approx(half, rel=1e-9)
