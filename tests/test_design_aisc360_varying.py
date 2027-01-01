"""Stability of members whose section varies, AISC 360-22 with AISC Design Guide 25 (ROADMAP 13.17c), design/aisc360_22_varying.py.

References, independent of RafiStruct:
- [DG25] AISC Design Guide 25, "Frame Design Using Nonprismatic Members", 2nd edition. Page numbers are the printed ones. LRFD values. Examples
  5.2a to 5.2c: 144 in. long, welded, flanges 1/4 x 6 in., web 1/8 in. thick and 12 to 24 in. deep, Fy = 55 ksi, braces at 90 in. from
  the bottom, Pr = 11.3 kips, Mr = 0 to 1,800 kip-in. The guide prints three figures; its strength ratios carry the rounding of several
  steps, so ratios are compared within 1 %. "SABRE2" is the finite element program used by the guide.
- [DE16] AISC Design Examples v16.0 (full title in test_design_aisc360.py): uniform members, to which the method must come back.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, FIXED, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design import aisc360_22 as aisc
from rafistruct.design.aisc360_22_varying import effective_area, h1_1, mn_ltb, mn_section, unbraced, web_factors
from rafistruct.model import PINNED
from rafistruct.nonprismatic import Segment

from test_design_aisc360_buckling import STEEL, _section

NAME = "member stability"
E, FY = 29000.0, 55.0
KIP, KSI, INCH = 4448.2216152605, 6.894757293168, 25.4
CODE = aisc.AISC360_22()


def _shape(h, bf=6.0, tf=0.25, tw=0.125):
    """IShape (in.), A, Sx, Zx of a welded section with the web depth h."""
    d = h + 2 * tf
    I = (bf * d ** 3 - (bf - tw) * h ** 3) / 12
    return aisc.IShape(d, bf, tf, tw, 0.0), 2 * bf * tf + h * tw, 2 * I / d, bf * tf * (h + tf) + tw * h ** 2 / 4


def _member(P=11.3, M=1800.0, h=(12.0, 24.0), tw=0.125, bf=6.0, tf=0.25, L=144.0, M0=0.0, **design):
    m = Model("DG25 Example 5.2", "kip-in")
    m.add_material(Material("A572", E, 0.3, 0.0, fy=FY))
    for name, v in zip(("low", "high"), h):
        m.add_section(Section.i_shape(name, "A572", v + 2 * tf, bf, tf, tw))
    m.add_nonprismatic("T", [Segment("low", "high", ei33=3)])
    m.add_node("A", 0, 0, 0, PINNED)
    m.add_node("B", 0, 0, L, (True, True, False, False, False, True))
    m.add_frame("C", "A", "B", "T")
    m.set_frame_design("C", **{**dict(l_minor=90 / 144, l_ltb=90 / 144), **design})
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FZ=-P, MY=M)
    if M0:
        m.add_nodal_load("Q", "A", MY=M0)
    m.add_combination("U", {"Q": 1.0}, basis="ASCE7")
    return m


def _check(m, frame="C"):
    return next(c for c in check_members(Analysis(m).run(), CODE).members[frame].checks if c.name == NAME)


# ------------------------------------------------------------------ the formulas
@pytest.mark.parametrize("h, Pe, Fn, Ae, Pn", [      # Example 5.2a, pages 59 to 70; Pe is the printed elastic buckling load
    (12.0, 318, 39.7, 3.62, 144), (16.4, 318, 38.2, 3.55, 136), (19.5, 318, 37.1, 3.60, 134), (19.5, 883, 47.7, 3.30, 157),
    (24.0, 883, 47.0, 3.32, 156)])
def test_example_5_2a_strengths(h, Pe, Fn, Ae, Pn):
    g, A, _, _ = _shape(h)
    fn, _ = aisc.fn_compression(FY, Pe / A)
    ae = effective_area(g, A, E, FY, fn)
    assert fn == pytest.approx(Fn, rel=5e-3) and ae == pytest.approx(Ae, rel=5e-3) and fn * ae == pytest.approx(Pn, rel=5e-3)


def test_fully_effective_section():
    g, A, _, _ = _shape(6.0, tw=0.25, tf=0.5)
    assert effective_area(g, A, E, FY, 50.0) == A


def test_example_5_2b_strengths():
    """Pages 86 to 105: Rpc, Rpg, compression flange yielding and flange local buckling."""
    g, _, S, Z = _shape(15.75)                                        # B1, web 126: noncompact
    assert web_factors(g, S, Z, E, FY) == (pytest.approx(1.01, abs=5e-3), 1.0)
    for h, rpg in ((19.5, 0.976), (21.75, 0.955), (24.0, 0.932)):
        g, _, S, Z = _shape(h)
        assert web_factors(g, S, Z, E, FY) == (1.0, pytest.approx(rpg, abs=1e-3))
    g, _, S, Z = _shape(19.5)
    Mn, what = mn_section(g, S, Z, E, FY)
    assert Mn == pytest.approx(1690, rel=5e-3) and what == "flange local buckling"
    g, _, S, Z = _shape(24.0)
    assert 1800 / (0.9 * mn_section(g, S, Z, E, FY)[0]) == pytest.approx(0.957, rel=5e-3)     # Table 5-7


def test_equation_5_23():
    """Page 214: Rpg = 0.972, 433 kip-ft, stress ratio 1.82: 363 kip-ft. (Page 250 prints 734 kip-ft for Rpc = 0.92, 1,080 kip-ft and
    0.846, with Rpc = 1.00 inside the bracket; the equation itself gives 786. A doubly symmetric section never has Rpc below 1.)"""
    assert mn_ltb(1.0, 0.972, FY, 433 / FY, 1.82 * FY) == pytest.approx(363, rel=3e-3)


def test_ltb_ranges_join():
    """(5-23) gives the plateau at pi^2 / 1.1^2 and Rpg FL Sx at FL, where (5-24) takes over."""
    top = 1.1 * 0.95 * FY
    assert mn_ltb(1.1, 0.95, FY, 1.0, (math.pi / 1.1) ** 2 * FY * (1 - 1e-9)) == pytest.approx(top) == mn_ltb(1.1, 0.95, FY, 1.0, 9 * FY)
    for q in (0.7 - 1e-9, 0.7 + 1e-9):
        assert mn_ltb(1.1, 0.95, FY, 1.0, q * FY) == pytest.approx(0.95 * 0.7 * FY)
    assert mn_ltb(1.1, 0.95, FY, 1.0, 0.3 * FY) == pytest.approx(0.95 * 0.3 * FY)


def test_flange_local_buckling_of_slender_flange():
    """(5-43) = (F3-2), and it joins (5-42) at lambda_rf, but for the rounding in the code (0.95^2 = 0.9025, not 0.9)."""
    k = 0.35                                                       # web above 131
    lam_rf = 0.95 * math.sqrt(k * E / (0.7 * FY))
    values = []
    for lam in (lam_rf * (1 - 1e-9), lam_rf * (1 + 1e-9), 17.5):
        g, _, S, Z = _shape(20.0, bf=2 * lam * 0.25)
        values.append(mn_section(g, S, Z, E, FY)[0] / S / web_factors(g, S, Z, E, FY)[1])
    assert values[0] == pytest.approx(values[1], rel=3e-3) and values[2] == pytest.approx(0.9 * E * k / 17.5 ** 2)


def test_interaction_and_unbraced_lengths():
    assert h1_1(0.0935, 0.741) == pytest.approx(0.788, abs=1e-3) and h1_1(0.0803, 0.959) == pytest.approx(0.999, abs=1e-3)   # page 109
    assert h1_1(0.3, 0.45) == pytest.approx(0.7) and h1_1(0.19, 0.0) == 0.19
    assert unbraced(0.625, "l_ltb") == [(0.0, 0.625), (0.625, 1.0)]


# ------------------------------------------------------------------ whole members
def test_example_5_2_as_a_model():
    """Page 109: 0.999 for the upper length (0.0803 / 2 + 0.959), which governs. gamma_e: page 59, Pey = 318 and 883 kips, SABRE2 28.2 and
    78.2; pages 90, 99: lateral-torsional buckling, SABRE2 with 8 elements 4.45 and 6.61."""
    m = _member()
    a = Analysis(m).run()
    assert a.reaction("Q", "A")[2] == pytest.approx(11.3, rel=1e-9)
    assert a.reaction("Q", "A")[0] == pytest.approx(-a.reaction("Q", "B")[0], rel=1e-9)
    r = check_members(a, CODE).members["C"]
    c = next(c for c in r.checks if c.name == NAME)
    v = c.values
    assert c.ratio == pytest.approx(0.999, rel=0.01) and c.member_check and c.combination == "U"
    assert v["Lb from"] == pytest.approx(90 * INCH) and c.station == pytest.approx(144 * INCH)
    assert v["Pr/Pc"] == pytest.approx(0.0803, rel=0.01) and v["Mrx/Mcx"] == pytest.approx(0.957, rel=0.01)
    assert v["gamma_e"] == pytest.approx(78.2, rel=5e-3) and v["gamma_e LTB"] == pytest.approx(6.61, rel=0.01)
    assert "y-y (E3-2)" in c.clause and "flange local buckling" in c.clause and "second-order" in v["note"]
    assert not [x for x in r.checks if x.status == NOT_SUPPORTED]
    assert next(x for x in r.checks if x.name == "bending M3").ratio == pytest.approx(0.957, rel=0.01)


def test_example_5_2_lower_length():
    """The lower length alone, 90 in., web 12 to 19.5 in., Mr = 1,120 kip-in: 0.0935 / 2 + 0.741 = 0.788 (page 109)."""
    c = _check(_member(M=1125.0, h=(12.0, 19.5), L=90.0, l_minor=1.0, l_ltb=1.0))
    v = c.values
    assert v["gamma_e"] == pytest.approx(28.2, rel=5e-3) and v["gamma_e LTB"] == pytest.approx(4.45, rel=0.01)
    assert v["Pr/Pc"] == pytest.approx(0.0935, rel=0.01) and c.ratio == pytest.approx(0.788, rel=0.01)


def test_compression_alone():
    """Page 71: phi Pn = 121 kips (inelastic buckling analysis: 123 kips). Page 57 and Appendix D.2.1: PeLx = 3,980 kips in the plane."""
    c = _check(_member(M=0.0))
    assert c.ratio == pytest.approx(11.3 / 121, rel=0.01) and c.values["Pn"] == pytest.approx(134 * KIP, rel=0.01)
    c = _check(_member(M=0.0, l_minor=0.05, l_ltb=0.05))
    assert "x-x" in c.clause and c.values["gamma_e"] * 11.3 == pytest.approx(3980, rel=3e-3)
    twice = _check(_member(M=0.0, l_minor=0.05, l_ltb=0.05, k_major=2.0))
    assert twice.values["gamma_e"] == pytest.approx(c.values["gamma_e"] / 4)


def _uniform(sec, L, P, Mx=0.0, My=0.0, **design):
    """A uniform member given as a section that "varies" from itself to itself, uniform moments."""
    m = Model("uniform", "kip-in")
    m.add_material(STEEL)
    m.add_section(sec)
    m.add_nonprismatic("V", [Segment(sec.name, sec.name), Segment(sec.name, sec.name)])
    m.add_node("A", 0, 0, 0, PINNED)
    m.add_node("B", 0, 0, L, (True, True, False, False, False, True))
    m.add_frame("C", "A", "B", "V")
    m.set_frame_design("C", **design)
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FZ=-P, MY=Mx, MX=My)
    m.add_nodal_load("Q", "A", MY=-Mx, MX=-My)
    m.add_combination("U", {"Q": 1.0}, basis="ASCE7")
    return m


def test_uniform_member_is_chapters_e_f_h():
    """[DE16] Example H.1B, page H-4: W14x99, Lc = Lb = 14 ft, Pu = 400 kips, Mux = 250 kip-ft, Muy = 80 kip-ft: phi Pn = 1,130 kips,
    phi Mnx = 642 kip-ft, phi Mny = 311 kip-ft, ratio 0.928. [DG25] 5.4 has the plateau of lateral-torsional buckling end at
    Lp = 1.1 rt sqrt(E/Fy) for all sections, where F2 allows 1.76 ry sqrt(E/Fy), so the flexural strength is a few per cent lower."""
    c = _check(_uniform(_section("W14X99"), 168.0, 400.0, 3000.0, 960.0))
    v = c.values
    assert v["Pr/Pc"] == pytest.approx(400 / 1130, rel=0.01) and 1.0 <= v["Mrx/Mcx"] / (250 / 642) < 1.07
    assert v["Mry/Mcy"] == pytest.approx(80 / 311, rel=0.01) and 0.928 <= c.ratio < 1.03 * 0.928 and "(H1-1a)" in c.clause


def test_uniform_member_torsional_buckling():
    """[DE16] Example E.2, pages E-20 to E-22: Fe = 91.9 ksi (E4-2) for Lcz = 15 ft, with flexure about y-y held at closer points."""
    c = _check(_uniform(Section.i_shape("E2", "A992", 17.0, 8.0, 1.0, 0.25), 180.0, 100.0, l_minor=0.25))
    assert "torsional buckling" in c.clause and c.values["Fe"] == pytest.approx(91.9 * KSI, rel=5e-3)


def test_design_data():
    base = _check(_member(P=0.0, bf=8.0, tf=0.5, L=300.0, l_minor=1.0, l_ltb=1.0, M=3500.0))
    assert "lateral-torsional buckling" in base.clause and base.values["Mrx/Mcx"] == base.ratio
    for data in (dict(l_ltb=0.25), dict(ltb_restrained=True)):
        c = _check(_member(P=0.0, bf=8.0, tf=0.5, L=300.0, M=3500.0, **{**dict(l_minor=1.0, l_ltb=1.0), **data}))
        assert c.ratio < 0.5 * base.ratio
    assert "lateral-torsional" not in c.clause and "gamma_e LTB" not in c.values
    # reversed curvature is better than single curvature
    ltb = {s: _check(_member(P=0.0, bf=8.0, tf=0.5, L=300.0, l_minor=1.0, l_ltb=1.0, M=3500.0, M0=s * 1500.0)).values["gamma_e LTB"]
           for s in (-1, 1)}
    assert ltb[1] > base.values["gamma_e LTB"] > ltb[-1]
    pull = _check(_member(P=-11.3))
    assert "tensile yielding" in pull.clause and pull.values["Pr/Pc"] == pytest.approx(11.3 / (0.9 * 55 * 5.4375), rel=1e-3)


@pytest.mark.parametrize("change, reason", [
    (dict(tw=0.08, tf=0.25), "h/tw"), (dict(tf=0.15, bf=6.0), "bf/2tf"), (dict(tw=0.3), "thinner than the web"), (dict(bf=3.0), "h/7"),
    (dict(L=40.0), "15 degrees"), (dict(l_ltb=1.5), "longer member"), (dict(k_minor=2.0), "k_minor"), (dict(k_ltb=0.7), "k_ltb")])
def test_not_supported_design_data(change, reason):
    c = _check(_member(**change))
    assert c.status == NOT_SUPPORTED and reason in c.reason and "varies along the member" in c.reason


def test_not_supported_situations():
    m = _member()
    m.add_nodal_load("Q", "B", MX=5.0)
    assert "minor axis" in _check(m).reason                        # welded noncompact flange
    m = _member()
    m.nodes["A"].restraint = FIXED
    m.nodes["B"].restraint = (True, True, False, False, False, False)
    m.add_nodal_load("Q", "B", MZ=5.0)
    assert "torsion" in _check(m).reason
    m.nodes["B"].restraint = (False,) * 6
    assert "free end" in _check(m).reason
    m = _member()
    m.add_section(Section.i_shape("step", "A572", 20.0, 6.0, 0.25, 0.125))
    m.add_nonprismatic("T2", [Segment("low", "high"), Segment("step", "high")])
    m.frames["C"].section = "T2"
    assert "jumps" in _check(m).reason
    assert np.isfinite(_check(_member(P=1e-12)).ratio)
