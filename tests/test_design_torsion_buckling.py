"""Member buckling with torsion (ROADMAP 3.3e), "buckling + torsion" of design/ec3.py.

References:
[P385] SCI P385 "Design of steel beams in torsion", 2011: section 3.2 (criterion EN 1993-6 (A.1)),
       Example 1 (pages 94-95) and Example 2 (pages 103-105). The examples take Mcr from LTBeam; it
       is entered here through C1.
[EC3-22] EN 1993-1-1:2022 Annex C.2(6) (C.7).
"""
import math

import numpy as np
import pytest

from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces
from rafistruct.design.ec3 import EC3, INTERACTION, mcr_doubly_symmetric
from rafistruct.design.torsion import MemberTorsion, StationTorsion, TorsionLine
from rafistruct.model import FrameDesign

from test_design_ec3_buckling import UKC_305_305_97, _sec
from test_design_torsion import E, G, UKB101, UKC73, _beam, _example_1, _run

BU, LTB = "buckling + torsion", "lateral-torsional buckling"
UK = EC3(eta=1.0, ltb_method="rolled")


def _with_mcr(m, sec, L, Mcr):
    """The whole beam between its supports is one unbraced length, with the published Mcr."""
    C1 = Mcr / mcr_doubly_symmetric(E, G, sec.I2, sec.J, sec.Iw, L, 1.0)
    for f in m.frames:
        l = m.nodes[m.frames[f].node_j].x - m.nodes[m.frames[f].node_i].x
        m.set_frame_design(f, l_ltb=L / l, C1=C1, braced_minor=True)
    return m


def _p385_example_1_in_one_frame():
    m = _beam(UKC73, 4.0, [], w=0.97)
    m.add_point_load("G", "F0", "Z", -100.0, 0.5)
    m.add_point_load("G", "F0", "X", 7.5, 0.5, moment=True)
    return m


# --------------------------------------------------------------------------- (A.1), published
def test_p385_example_1():
    """[P385] Example 1: Mcr = 1049, Mb,Rd = 259, My = 102, Mz = 5.4, Mw = 21.1 kNm; kw = 0.63, kzw = 0.96,
    kalpha = 1.11; 0.39 + 0.04 + 0.23 = 0.66. Cmz from Table B.3 is 0.95 (load type not known); the
    book takes 0.9 for a point load, 0.002 less in the ratio."""
    r = _run(_with_mcr(_p385_example_1_in_one_frame(), UKC73, 4.0, 1049.0), UK)["F0"]
    v = r[BU].values
    assert v["chi_LT"] * v["My_Rk"] == pytest.approx(259e6, rel=0.01)
    assert v["My_Ed"] == pytest.approx(102e6, rel=0.005)
    assert v["Mz_Ed"] == pytest.approx(5.4e6, rel=0.02)            # the book reads phi from a graph
    assert v["Mw"] == pytest.approx(21.1e6, rel=0.005)
    assert v["Mz_Rk"] == pytest.approx(128e6, rel=0.005)
    assert v["Mw_Rk"] == pytest.approx(64e6, rel=0.015)            # the book: half of Mz,Rd
    assert v["kw"] == pytest.approx(0.63, abs=0.005)
    assert v["kzw"] == pytest.approx(0.96, abs=0.005)
    assert v["kalpha"] == pytest.approx(1.11, abs=0.005)
    assert v["Cmz"] == pytest.approx(0.95)
    assert r[BU].ratio == pytest.approx(0.66, rel=0.01)
    assert r[BU].clause.startswith("EN 1993-6 Annex A (A.1), SCI P385 section 3.2") and r[BU].member_check
    # My < 0.16 Mcr: 6.3.2.2(4) ignores lateral-torsional buckling alone, (A.1) keeps the calculated chi_LT
    assert "6.3.2.2(4)" in r[LTB].clause and v["chi_LT"] < 1.0


def test_p385_example_2():
    """[P385] Example 2: Mcr = 320, Mb,Rd = 277, My = 133.5, Mz = 9.2 kNm, Mz,Rd = 106, Mw = 2.33 (2.28 on
    page 101), Mw,Rd = 50.8 kNm, Cmz = 0.95, kzw = 0.91, kalpha = 1.72; printed 0.48 + 0.09 + 0.05 = 0.62. That
    is the sum of rounded terms: the printed inputs give 0.611. The ratio is compared with 0.611, and
    each term with its printed value. The book writes kw = 0.65, its own formula gives 0.69 (0.003 in
    the ratio)."""
    m = _beam(UKB101, 7.5, [], fy=265e3, w=2.0)
    for x in (0.4, 0.8):
        m.add_point_load("G", "F0", "Z", -50.0, x)
        m.add_point_load("G", "F0", "Y", 3.0, x)
        m.add_point_load("G", "F0", "X", 1.0, x, moment=True)
    r = _run(_with_mcr(m, UKB101, 7.5, 320.0), UK)["F0"][BU]
    v = r.values
    my = v["My_Ed"] / (v["chi_LT"] * v["My_Rk"])
    mz = v["Mz_Ed"] / v["Mz_Rk"]
    assert my == pytest.approx(133.5 / 277, rel=0.01)
    assert mz == pytest.approx(9.2 / 106, rel=0.01)
    assert v["Mw"] == pytest.approx(2.28e6, rel=0.005) and v["Mw_Rk"] == pytest.approx(50.8e6, rel=0.005)
    assert v["Cmz"] == pytest.approx(0.95)
    assert v["kzw"] == pytest.approx(0.91, abs=0.005) and v["kalpha"] == pytest.approx(1.72, abs=0.005)
    assert r.ratio - my - 0.95 * mz == pytest.approx(0.05, abs=0.005)
    printed = 133.5 / 277 + 0.95 * 9.2 / 106 + 0.65 * 0.91 * 1.72 * 2.33 / 50.8
    assert r.ratio == pytest.approx(printed, rel=0.01)


def test_beam_drawn_in_pieces():
    """Example 1 in four frames of one unbraced length: the frame at the support uses the bimoment at
    midspan; the largest ratio is that of the single frame, with Cmz = 1.0 (part of a longer length)."""
    whole = _run(_with_mcr(_p385_example_1_in_one_frame(), UKC73, 4.0, 1049.0), UK)["F0"][BU]
    m = _with_mcr(_example_1(xs=[0.25, 0.5, 0.75]), UKC73, 4.0, 1049.0)
    for f in m.frames:
        m.set_frame_design(f, l_minor=4.0)
    r = {f: c[BU] for f, c in _run(m, UK).items()}
    for c in r.values():
        assert c.values["B"] == pytest.approx(whole.values["B"], rel=1e-6) and c.values["Cmz"] == 1.0
    w = whole.values
    assert max(c.ratio for c in r.values()) == pytest.approx(
        whole.ratio + (1.0 - 0.95) * w["Mz_Ed"] / w["Mz_Rk"], rel=1e-4)
    assert r["F0"].values["My_Ed"] < 0.6 * w["My_Ed"]


def test_largest_bimoment():
    """Against dense sampling: torque jumps, uniform torque, warping free or held."""
    EI, GI = 1.2e14, 4.7e10
    for seg in ([(3000.0, 5e6, 5e6), (1000.0, -2e6, -2e6)], [(4000.0, 6e6, -6e6)],
                [(1500.0, 6e6, 1e6), (2500.0, 1e6, -7e6)], [(60000.0, 6e6, -3e6)]):
        L = sum(l for l, _, _ in seg)
        for fixed in ((False, False), (True, False), (False, True), (True, True)):
            ln = TorsionLine(seg, EI, GI, fixed)
            dense = max(abs(ln.at(x)[1]) for x in np.linspace(0.0, L, 4001))
            assert dense <= ln.largest_bimoment() * (1 + 1e-12)
            assert ln.largest_bimoment() == pytest.approx(dense, rel=1e-3)


# --------------------------------------------------------------------------- one member, given forces
SEC = _sec(254.1, 254.6, 8.6, 14.2, 12.7, 93.1e2, 992e3, 898e3, 465e3, 307e3, 57.6e4, 11400e4, 3910e4, 0.562e12)
FY, H0 = 275.0, 254.1 - 14.2
BRK = 0.25 * 14.2 * 254.6 ** 2 * H0 * FY


def _member(N, My, Mz, share, phi=0.0, sec=SEC, fy=FY, L=4000.0, code=UK, problem="", E_=210e3, T=1e6, **design):
    """Uniform forces (N, N mm) at five stations; the bimoment is share x B_Rk (class 1 of SEC)."""
    xs = np.linspace(0.0, L, 5)
    st = [StationForces("C", x, np.array([N, 0.0, 0.0, T, Mz, My], float)) for x in xs]
    tor = MemberTorsion(("F",), "free / free", {"C": abs(T)},
                        {("C", x): StationTorsion(0.0, 0.0, 0.0, phi) for x in xs}, problem, {"C": share * BRK})
    design = {"braced_major": True, "braced_minor": True, **design}
    md = MemberData("F", L, sec, {"fy": fy, "E": E_, "G": 81e3}, FrameDesign(**design), ["C"], st, tor)
    return {c.name: c for c in code.check_member(md)}


def test_a1_formula_and_gamma_m1():
    """(A.1) written out again from [P385] section 3.2, gamma_M1 = 1.1; uniform moments: Cmz = 1.0."""
    code = EC3(eta=1.0, gamma_M1=1.1)
    My, Mz, share, phi = 100e6, 8e6, 0.2, 0.03
    r = _member(0.0, My, Mz, share, phi, code=code)
    v = r[BU].values
    lam = math.sqrt(992e3 * FY / v["Mcr"])
    P = 0.5 * (1 + 0.21 * (lam - 0.2) + lam ** 2)                  # (6.56), curve a (h / b <= 2)
    chi = 1 / (P + math.sqrt(P ** 2 - lam ** 2))
    mz, mw = (Mz + phi * My) / (465e3 * FY / 1.1), share * 1.1
    ratio = (My / (chi * 992e3 * FY / 1.1) + mz
             + (0.7 - 0.2 * mw) * (1 - mz) / (1 - My / v["Mcr"]) * mw)
    assert r[BU].ratio == pytest.approx(ratio, rel=1e-9)
    # a tension force is left out (safe side)
    assert _member(5e5, My, Mz, share, phi, code=code)[BU].ratio == pytest.approx(ratio, rel=1e-9)


def test_restrained_member_and_moment_above_mcr():
    r = _member(0.0, 100e6, 0.0, 0.2, ltb_restrained=True)[BU]
    assert r.values["chi_LT"] == 1.0 and r.values["kalpha"] == 1.0 and "Mcr" not in r.values
    assert r.ratio == pytest.approx(100e6 / (992e3 * FY) + (0.7 - 0.04) * 0.2, rel=1e-9)
    r = _member(0.0, 100e6, 0.0, 0.01, C1=0.1, L=9000.0)[BU]
    assert r.values["Mcr"] < 100e6 and r.ratio > 1.0 and r.status == "fail"
    assert "kalpha" not in r.values and "My,Ed >= Mcr" in r.clause
    # the factors do not turn a very large bimoment into a small ratio
    assert _member(0.0, 100e6, 0.0, 5.0)[BU].ratio > _member(0.0, 100e6, 0.0, 1.0)[BU].ratio > 0.8
    assert _member(0.0, 1e6, 200e6, 0.1)[BU].values["kzw"] == 0.0


@pytest.mark.parametrize("gamma", [1.0, 1.1])
def test_compression_with_a_small_or_a_large_bimoment(gamma):
    """[EC3-22] C.2(6) (C.7): the warping term is disregarded for B / (B_Rk / gamma_M1) <= 0.035. The check is then
    the larger of (6.61) and (6.62); with phi = 0 these are the checks without torsion. Above: not supported."""
    code = EC3(eta=1.0, gamma_M1=gamma)
    r = _member(-600e3, 60e6, 8e6, 0.0349 / gamma, code=code)
    assert r[BU].ratio == pytest.approx(max(r[i].ratio for i in INTERACTION), rel=1e-12)
    assert "C.2(6) (C.7)" in r[BU].clause and "(6.6" in r[BU].clause and "Mz + phi My" in r[BU].clause
    turned = _member(-600e3, 60e6, 8e6, 0.0349 / gamma, phi=0.05, code=code)[BU]
    same = _member(-600e3, 60e6, 11e6, 0.0, code=code)
    assert turned.ratio == pytest.approx(max(same[i].ratio for i in INTERACTION), rel=1e-9)
    assert turned.ratio > r[BU].ratio
    r = _member(-600e3, 60e6, 8e6, 0.0351 / gamma, code=code)[BU]
    assert r.status == NOT_SUPPORTED and "3.5%" in r.reason
    # compression and torsion without bending: flexural buckling
    r = _member(-600e3, 0.0, 0.0, 0.01, code=code)
    assert r[BU].ratio == pytest.approx(r["flexural buckling minor"].ratio, rel=1e-12)


def test_cmz_of_the_rotated_section():
    """Mz + phi My: the larger Cmz of the two diagrams, here a linear M2 (0.6) and a uniform M3 (1.0)."""
    xs = np.linspace(0.0, 4000.0, 5)
    for phi, cmz in ((0.0, 0.6), (0.02, 1.0)):
        st = [StationForces("C", x, np.array([0, 0, 0, 1e6, 8e6 * x / 4000.0, 100e6], float)) for x in xs]
        tor = MemberTorsion(("F",), "free / free", {"C": 1e6},
                            {("C", x): StationTorsion(0.0, 0.0, 0.0, phi) for x in xs}, "", {"C": 0.1 * BRK})
        md = MemberData("F", 4000.0, SEC, {"fy": FY, "E": 210e3, "G": 81e3}, FrameDesign(braced_minor=True), ["C"], st, tor)
        v = {c.name: c for c in UK.check_member(md)}[BU].values
        assert v["Cmz"] == pytest.approx(cmz) and v["Mz_Ed"] == pytest.approx(8e6 + phi * 100e6)


def test_class_3_and_scope():
    """Class 3 ([P385] section 3.1.1): elastic moduli and tf b^2 / 6 of a flange. Class 4, missing data, and a
    bending member without torque or without a known split."""
    My = 100e6
    r = _member(0.0, My, 0.0, 0.1, sec=UKC_305_305_97, fy=355.0, ltb_restrained=True)[BU]
    assert r.values["class"] == 3.0
    mw = 0.1 * BRK / (307.9 - 15.4) / (15.4 * 305.3 ** 2 / 6 * 355)
    assert r.ratio == pytest.approx(My / (1450e3 * 355) + (0.7 - 0.2 * mw) * mw, rel=1e-9)
    slender = _sec(1030.0, 200.0, 6.0, 5.0, 0.0, 8.0e3, 3.0e6, 2.6e6, 0.1e6, 0.07e6, 1e5, 1.3e9, 6.7e6, 1.7e12)
    for N in (0.0, -1e4):
        r = _member(N, 10e6, 0.0, 0.0, sec=slender, fy=355.0)[BU]
        assert r.status == NOT_SUPPORTED and "class 4" in r.reason
    r = _member(0.0, My, 0.0, 0.1, E_=None)[BU]
    assert r.status == NOT_SUPPORTED and "material E" in r.reason
    assert BU not in _member(0.0, My, 0.0, 0.0, T=1e-3)            # numerical noise
    r = _member(0.0, My, 0.0, 0.1, problem="not known")
    assert BU not in r and r["torsion"].status == NOT_SUPPORTED     # the member is not supported as a whole
    assert BU not in _member(0.0, 0.0, 8e6, 0.1)                    # minor axis bending: no buckling


def test_largest_bimoment_inside_a_short_segment():
    """A torque that grows along the first part and is constant in the second, k L = 1.4: B' = 0 inside the segment, found to
    1e-9 against the zero of the numerical derivative."""
    EI, GI = 1.0e14, 1.0e8
    ln = TorsionLine([(1000.0, 0.0, 5e6), (400.0, 5e6, 5e6)], EI, GI, (False, False))
    lo, hi = 1.0, 999.0
    for _ in range(80):                                            # golden section on |B| (one maximum)
        a, b = lo + 0.381966 * (hi - lo), lo + 0.618034 * (hi - lo)
        lo, hi = (lo, b) if abs(ln.at(a)[1]) > abs(ln.at(b)[1]) else (a, hi)
    assert ln.largest_bimoment() == pytest.approx(abs(ln.at(0.5 * (lo + hi))[1]), rel=1e-12)
    assert 550.0 < lo < 950.0


def test_records():
    """Combination, station, clause and values of the records, supported or not."""
    base = {"fy", "gamma_M0", "gamma_M1", "class", "B", "Mw", "Mw_Rk", "warping"}
    r = _member(0.0, 100e6, 0.0, 0.1)[BU]
    assert base | {"My_Ed", "Mz_Ed", "My_Rk", "Mz_Rk", "chi_LT", "Cmz", "kw", "kzw", "kalpha", "Mcr"} == set(r.values)
    assert (r.combination, r.station, r.values["warping"]) == ("C", 0.0, "free / free")
    assert r.values["B"] == pytest.approx(0.1 * BRK) and r.values["Mw"] == pytest.approx(0.1 * BRK / H0)
    assert r.clause == "EN 1993-6 Annex A (A.1), SCI P385 section 3.2; Cmz 1.0: no moment"
    for share in (0.01, 0.2):
        r = _member(-600e3, 100e6, 0.0, share)[BU]
        assert base | {"bimoment limit", "B / (B_Rk / gamma_M1)"} <= set(r.values)
        assert r.values["B / (B_Rk / gamma_M1)"] == pytest.approx(share) and r.values["bimoment limit"] == 0.035
        assert (r.combination, r.station) == ("C", 0.0)
        assert ("NEd" in r.values) == (share == 0.01)
    assert r.clause == "EN 1993-1-1:2022 C.2(6) (C.7)"
    assert r.reason == ("compression with a bimoment of 20.0% of its resistance, above the 3.5% that may be "
                        "disregarded")
    r = _member(0.0, 100e6, 0.0, 0.1, E_=None)[BU]
    assert (r.combination, r.station, r.clause) == ("C", 0.0, "EN 1993-6 Annex A") and r.values["fy"] == FY


def test_flexural_buckling_not_supported():
    """533x210x101 UKB: class 1 in bending, class 4 in compression alone, so chi_y and chi_z are not known:
    the reason of the interaction is given, never a ratio."""
    s = _sec(536.7, 210.0, 10.8, 17.4, 12.7, 129e2, 2610e3, 2290e3, 399e3, 256e3, 101e4, 61500e4, 2690e4, 1.81e12)
    r = _member(-10e3, 300e6, 0.0, 0.0, phi=0.01, sec=s, fy=265.0)
    c = r[BU]
    assert c.status == NOT_SUPPORTED and "flexural buckling (6.3.1)" in c.reason and "6.3.3(4)" in c.clause
    assert (c.combination, c.station, c.values["class"]) == ("C", 0.0, 1.0)


def test_class_from_the_bending_of_the_flanges():
    """The flange moments of torsion compress a flange tip also in a member with no other compression in it,
    and compression counts for the class of the web."""
    thin = _sec(300.0, 300.0, 10.0, 8.0, 0.0, 78e2, 900e3, 820e3, 360e3, 240e3, 2e5, 12e7, 3.6e7, 7.6e11)
    assert _member(-1e4, 0.0, 0.0, 0.0, sec=thin, fy=355.0)[BU].status == NOT_SUPPORTED    # c / tf = 18 > 14 eps
    web = _sec(536.7, 210.0, 10.8, 17.4, 12.7, 129e2, 2610e3, 2290e3, 399e3, 256e3, 101e4, 61500e4, 2690e4, 1.81e12)
    r = _member(-3000e3, 50e6, 0.0, 0.0, sec=web, fy=265.0)[BU]
    assert r.status == NOT_SUPPORTED and r.reason == ("class 4 cross-section at a station of the member: effective "
                                                      "properties to EN 1993-1-5 are not supported")
    assert (r.combination, r.station, r.clause) == ("C", 0.0, "EN 1993-1-1:2022 C.2(6) (C.7)")
    assert r.values["fy"] == 265.0


def test_cmz_with_compression_and_class_3_minor_axis():
    """(6.61), (6.62) use Cmz of the rotated section, not that of M2 alone: M2 = 0 and phi My falling to
    zero, Cmz = 0.6 of Table B.3. Class 3: Mz,Rk = Wel,z fy."""
    xs = np.linspace(0.0, 4000.0, 5)
    st = [StationForces("C", x, np.array([-600e3, 0, 0, 1e6, 0.0, 100e6 * x / 4000.0], float)) for x in xs]
    tor = MemberTorsion(("F",), "free / free", {"C": 1e6},
                        {("C", x): StationTorsion(0.0, 0.0, 0.0, 0.04) for x in xs}, "", {"C": 0.01 * BRK})
    md = MemberData("F", 4000.0, SEC, {"fy": FY, "E": 210e3, "G": 81e3},
                    FrameDesign(braced_minor=True, braced_major=True), ["C"], st, tor)
    r = {c.name: c for c in UK.check_member(md)}[BU]
    assert r.values["Cmz"] == pytest.approx(0.6) and r.values["Mz_Ed"] == pytest.approx(4e6)
    assert r.station == 4000.0
    r = _member(0.0, 100e6, 9e6, 0.0, sec=UKC_305_305_97, fy=355.0, ltb_restrained=True)[BU]
    assert r.ratio == pytest.approx(100e6 / (1450e3 * 355) + 9e6 / (479e3 * 355), rel=1e-9)


def test_ratio_above_mcr():
    """My >= Mcr: the larger of My / Mb,Rd and My / Mcr, plus the other two terms without reduction."""
    r = _member(0.0, 100e6, 8e6, 0.1, C1=0.1, L=9000.0)[BU]
    v = r.values
    first = max(100e6 / (v["chi_LT"] * v["My_Rk"]), 100e6 / v["Mcr"])
    assert r.ratio == pytest.approx(first + 8e6 / v["Mz_Rk"] + 0.1, rel=1e-9)


def test_class_2_uses_the_plastic_moduli():
    """Flange c / tf = 9.2 (9 eps = 8.3 < 9.2 < 10 eps = 9.24, S275): class 2. Minor axis not braced: Cmz >= 0.9."""
    s = _sec(200.0, 200.0, 8.0, 10.0, 4.0, 54.5e2, 445e3, 402e3, 203e3, 133e3, 1.6e5, 4.02e7, 1.33e7, 1.2e11)
    r = _member(0.0, 50e6, 0.0, 0.0, sec=s, phi=0.01, braced_minor=False)[BU]
    assert r.values["class"] == 2.0 and r.values["My_Rk"] == 445e3 * FY and r.values["Mz_Rk"] == 203e3 * FY
    assert r.values["Mw_Rk"] == pytest.approx(10.0 * 200.0 ** 2 / 4.0 * FY)
