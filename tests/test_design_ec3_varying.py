"""Stability of members whose section varies, EN 1993-1-1 6.3.4 (ROADMAP 13.17b), rafistruct/design/ec3_varying.py.

References, independent of RafiStruct:
- [D1447] Dlubal Software, Knowledge Base 001447 (from Kuhlmann et al., "Eurocode 3 - Bemessung und Konstruktion von Stahlbauten, Band 1",
  Beuth 2014, Example IV.10): column of 6 m, IS 220/300/15/25/0 to IS 620/300/15/25/0, S355, NEd = 1500 kN, MEd = 600 kNm at the deep end;
  alpha_ult,k = 2.097, alpha_cr,op = 3.23, lambda_op = 0.805, chi_op = 0.659 (curve c) and 0.684 (curve d), gamma_M1 = 1.1, ratio 0.80.
  The column is held along its tension flange. RafiStruct has no such brace, and with it the model of varying_buckling.py gives
  alpha_cr,op = 3.6, not 3.23; the page does not give enough of its model to explain that. So the formulas of the code are compared here
  with the published alpha_cr,op; the critical factors are compared with other references in test_varying_buckling.py;
- [P363], [P364]: SCI Blue Book and SCI P364 (full titles in test_design_ec3_buckling.py), uniform members, for which the general method must
  come back to 6.3.1 and 6.3.2.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, FIXED, Material, Model, Section
from rafistruct.design import check_members
from rafistruct.design.ec3 import ALPHA, EC3, IGeometry, chi_flexural, classify
from rafistruct.design.ec3_varying import BOW, alpha_ult
from rafistruct.design.results import NOT_SUPPORTED
from rafistruct.model import PINNED
from rafistruct.nonprismatic import Segment

from test_design_ec3_buckling import _example_10_model, _uniform_moment_beam

NAME = "member stability"


def _column(N=1500.0, M=600.0, h=(0.22, 0.62), tw=0.015, **design):
    m = Model("tapered column", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 0.0, fy=355e3))
    for name, d in zip(("low", "high"), h):
        m.add_section(Section.i_shape(name, "S355", d, 0.3, 0.025, tw))
    m.add_nonprismatic("T", [Segment("low", "high", ei33=2)])
    m.add_node("A", 0, 0, 0, PINNED)
    m.add_node("B", 0, 0, 6, (True, True, False, False, False, True))
    m.add_frame("C", "A", "B", "T")
    m.set_frame_design("C", **design)
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FZ=-N, MY=M)
    m.add_combination("U", {"Q": 1.0}, basis="EN1990")
    return m


def _check(m, frame="C", code=None, **kw):
    a = Analysis(m).run()
    return next(c for c in check_members(a, code or EC3(gamma_M1=1.1), **kw).members[frame].checks if c.name == NAME)


def test_published_tapered_column_formulas():
    g = IGeometry(620.0, 300.0, 25.0, 15.0, 0.0)
    A, W = 2 * 300 * 25 + 570 * 15.0, 300 * 25 * 595 + 15 * 570 ** 2 / 4
    assert classify(g, 355.0, A, 1.5e6, True, False).cls <= 2
    a = alpha_ult(1.5e6 / (A * 355), 6e8 / (W * 355), 0.0, math.inf)
    assert a == pytest.approx(2.097, abs=5e-4)
    lam = math.sqrt(a / 3.23)
    assert lam == pytest.approx(0.805, abs=1e-3)
    assert chi_flexural(lam, ALPHA["c"]) == pytest.approx(0.659, abs=1e-3)
    assert 1.1 / (chi_flexural(lam, ALPHA["c"]) * a) == pytest.approx(0.80, abs=5e-3)


def test_tapered_column_through_the_framework():
    """The same column without the brace along the flange: a lower alpha_cr,op, and the bow and second order effects in the plane, which the
    page leaves out (its alpha_cr in the plane is 18.9), both on the safe side of the published ratio."""
    c = _check(_column())
    v = c.values
    assert 0.80 < c.ratio < 1.0 and c.combination == "U" and c.member_check
    assert v["alpha_cr_op"] < 3.23 and v["alpha_ult_k"] < 2.097
    # by hand from the values shown: the section, the bow and the factor in the plane at the station
    x = c.station
    e0 = 6000 * BOW["b"][1] * math.sin(math.pi * x / 6000)
    assert v["e0"] == pytest.approx(e0) and v["NEd"] == pytest.approx(1.5e6) and v["My_Ed"] == pytest.approx(6e8 * x / 6000, rel=1e-6)
    s = v["alpha_ult_k"]
    assert s * 1.5e6 / v["NRk"] + s * (v["My_Ed"] + 1.5e6 * e0) / v["My_Rk"] / (1 - s / v["alpha_cr_in_plane"]) == pytest.approx(1.0, abs=1e-9)
    assert v["lambda_op"] == pytest.approx(math.sqrt(s / v["alpha_cr_op"]))
    assert c.ratio == pytest.approx(1.1 / (v["chi_op"] * s)) and v["chi_op"] == min(v["chi"], v["chi_LT"])
    assert "National Annex" in c.clause
    member = check_members(Analysis(_column()).run(), EC3(gamma_M1=1.1)).members["C"]
    assert member.status == "pass"


def _as_varying(m, frame):
    """The uniform member as a section that "varies" from itself to itself."""
    s = m.frames[frame].section
    m.add_nonprismatic("V", [Segment(s, s), Segment(s, s)])
    m.frames[frame].section = "V"
    return m


def test_uniform_beam_is_6_3_2():
    """[P363] page C-83: Mb,Rd = 194 kNm for method 6.3.2.3; the general method uses 6.3.2.2 with Mcr = pi / L sqrt(E Iz (G It + pi^2 E Iw / L^2)).
    chi_LT of (6.56), curve b (rolled, h/b > 2), is calculated here from the section properties of [P363]."""
    c = _check(_as_varying(_uniform_moment_beam(), "B1"), "B1", EC3())
    E, G, Iz, It, L = 210000.0, 81000.0, 1450e4, 37.1e4, 6000.0
    Iw = Iz * (453.4 - 12.7) ** 2 / 4
    Mcr = math.pi / L * math.sqrt(E * Iz * (G * It + math.pi ** 2 * E * Iw / L ** 2))
    lam = math.sqrt(1470e3 * 275 / Mcr)
    phi = 0.5 * (1 + 0.34 * (lam - 0.2) + lam ** 2)
    Mb = 1470e3 * 275 / (phi + math.sqrt(phi ** 2 - lam ** 2))
    assert c.ratio == pytest.approx(150e6 / Mb, rel=1e-4)
    assert 150 / 194 < c.ratio < 1.25 * 150 / 194


def test_uniform_column_is_6_3_1():
    """[P364] Example 10: Nb,z,Rd = 2943 kN with a brace at mid-height, NEd = 2850 kN. The general method also takes
    the bow in the plane into alpha_ult,k, so a column with hardly any bending comes out on the safe side of 6.3.1."""
    c = _check(_as_varying(_example_10_model(), "C1"), "C1", EC3())
    chi = chi_flexural(math.sqrt(123e2 * 275 / c.values["alpha_cr_op"] / 2850e3), 0.49)
    assert chi * 123e2 * 275 == pytest.approx(2943e3, rel=0.01)
    assert 2850 / 2943 < c.ratio < 1.3 * 2850 / 2943


def test_braces_and_load_shape():
    free, braced = _check(_column()), _check(_column(l_minor=0.25, l_ltb=0.25))
    assert braced.values["alpha_cr_op"] > 2 * free.values["alpha_cr_op"] and braced.ratio < free.ratio
    assert _check(_column(l_minor=1.0, l_ltb=0.25)).values["alpha_cr_op"] < braced.values["alpha_cr_op"]     # twist only at the quarter points
    held = _check(_column(ltb_restrained=True))
    assert "ltb_restrained" in held.clause and held.values["alpha_cr_op"] > free.values["alpha_cr_op"]
    assert _check(_column(k_major=2.0)).values["alpha_cr_in_plane"] == pytest.approx(free.values["alpha_cr_in_plane"] / 4)
    assert _check(_column(k_minor=0.7, k_ltb=0.7)).ratio == free.ratio                 # below 1: taken as 1
    beam = _check(_column(N=0.0))                                                       # bending only
    assert "alpha_cr_in_plane" not in beam.values and beam.values["e0"] > 0 and beam.values["chi"] == 1.0
    tension = _check(_column(N=-1500.0))
    assert tension.values["alpha_cr_op"] == pytest.approx(beam.values["alpha_cr_op"])  # tension does not help
    assert tension.ratio > beam.ratio


@pytest.mark.parametrize("change, reason", [
    (dict(tw=0.005), "class 4"), (dict(l_minor=0.4), "equal parts"), (dict(l_ltb=1.5), "longer member"), (dict(k_minor=2.0), "k_minor")])
def test_not_supported_design_data(change, reason):
    c = _check(_column(**change))
    assert c.status == NOT_SUPPORTED and reason in c.reason and "varies along the member" in c.reason


def test_not_supported_situations():
    m = _column()
    m.add_nodal_load("Q", "B", MX=5.0)
    assert "minor axis" in _check(m).reason
    m = _column()
    m.nodes["A"].restraint = FIXED
    m.nodes["B"].restraint = (True, True, False, False, False, False)
    m.add_nodal_load("Q", "B", MZ=5.0)
    assert "torsion" in _check(m).reason
    m.nodes["B"].restraint = (False,) * 6
    assert "free end" in _check(m).reason
    m = _column()
    m.add_section(Section.i_shape("step", "S355", 0.5, 0.3, 0.025, 0.015))
    m.add_nonprismatic("T2", [Segment("low", "high"), Segment("step", "high")])
    m.frames["C"].section = "T2"
    assert "depth of the section jumps" in _check(m).reason
    m.add_section(Section.pipe("P", "S355", 0.3, 0.01))
    m.add_nonprismatic("T3", [Segment("P", "P")])
    m.frames["C"].section = "T3"
    assert "I-section" in _check(m).reason


def _rafter(purlin):
    """A tapered member that goes on as a uniform one in a plane frame model."""
    m = _column()
    del m.frames["C"], m.nodes["B"]
    m.load_cases["Q"].nodal.clear()
    m.nodes["A"].restraint = (True, True, True, True, False, True)
    m.add_node("J", 3, 0, 0, (False, True, False, True, False, True))
    m.add_node("E", 9, 0, 0, (False, True, True, True, False, True))
    m.add_frame("H", "A", "J", "T")
    m.add_frame("R", "J", "E", "high")
    if purlin:
        m.add_node("Y", 3, 4, 0, FIXED)
        m.add_frame("P", "J", "Y", "low")
        m.nodes["J"].restraint = (False,) * 6
    m.add_distributed_load("Q", "R", "Gravity", 10.0)
    return m


def test_part_of_a_longer_member():
    c = _check(_rafter(False), "H")
    assert c.status == NOT_SUPPORTED and "only a part of a longer member" in c.reason
    a = Analysis(_rafter(True)).run()
    from rafistruct.design.framework import only_divided
    assert only_divided(a.model, "H") == (False, False) and only_divided(_rafter(False), "H") == (False, True)


def test_stations_do_not_change_the_result():
    """A load along the member: the moments between the stations are taken as linear, so more stations change the result a little."""
    m = _column(N=300.0, M=0.0, h=(0.22, 0.5))
    m.add_distributed_load("Q", "C", "X", 40.0)
    coarse, fine = _check(m), _check(m, n_stations=161)
    assert coarse.ratio == pytest.approx(fine.ratio, rel=5e-3)
    assert np.isfinite(coarse.ratio)


def _column_held_at_the_flange(n, pieces, beyond):
    """alpha_cr,op of the column of [D1447] with its tension flange held sideways at the n + 1 nodes, ``beyond`` mm outside the centre of
    the flange. pieces: a chain of n uniform pieces instead of the tapered member (v and phi continuous at the nodes)."""
    from rafistruct.design.varying_buckling import OutOfPlane, smallest_factor
    L, x = 6000.0, np.linspace(0.0, 6000.0, n + 1)

    def depth(s):
        return 195.0 + 400.0 * s / L

    def prop(h):
        A, Iz, Iy = 15000.0 + 15.0 * (h - 25), 25 * 300 ** 3 / 6, 7500 * h * h / 2 + 15 * (h - 25) ** 3 / 12
        return {"h": h, "Iz": Iz, "It": (2 * 300 * 25 ** 3 + h * 15 ** 3) / 3, "r02": (Iy + Iz) / A}
    K, V = np.zeros((2, 4 * n + 4, 4 * n + 4))
    for e in range(n):                          # one element at a time
        middle = depth(0.5 * (x[e] + x[e + 1]))
        el = OutOfPlane(np.array([0.0, L / n]), lambda s: prop(middle if pieces else depth(x[e] + s)), 210000.0, 81000.0, [])
        k = slice(4 * e, 4 * e + 8)
        K[k, k] += el.K
        V[k, k] += el.load_matrix(lambda s: np.full_like(s, 1.5e6), lambda s: 6e8 * (x[e] + s) / L)
    T = np.eye(4 * n + 4)
    for i in range(n + 1):                      # v = (h / 2 + beyond) phi
        T[4 * i, 4 * i + 2] = 0.5 * depth(x[i]) + beyond
    T = np.delete(T, [4 * i for i in range(n + 1)], axis=1)
    fixed = [1, 3 * n + 1]                      # phi at the two ends, in the columns that are left
    return smallest_factor(T.T @ K @ T, T.T @ V @ T, fixed)


def test_published_factor_comes_from_uniform_pieces():
    """[D1447] prints alpha_cr,op = 3.23. The tapered member gives 3.59 with the centre of the tension flange held and 3.50 with its
    outer face held; a chain of uniform pieces, which misses the terms with h' (see varying_buckling.py), gives 3.24 to 3.31 with the
    outer face held. The source does not describe its model, so this is the likely, not the confirmed, cause of the difference."""
    assert _column_held_at_the_flange(16, False, 0.0) == pytest.approx(3.59, abs=0.01)
    assert _column_held_at_the_flange(16, False, 12.5) == pytest.approx(3.50, abs=0.01)
    for n in (4, 10, 32):
        assert _column_held_at_the_flange(n, True, 12.5) == pytest.approx(3.23, rel=0.025)
