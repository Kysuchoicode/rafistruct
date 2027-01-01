"""Torsion of I-shapes to AISC 360-22 H3.3 (design/aisc360_22.py, ROADMAP 3.4d).

References (published; none of the reference values below is computed by RafiStruct):

[DE16] "Companion to the AISC Steel Construction Manual, Volume 1: Design Examples", Version 16.0,
       American Institute of Steel Construction, 2023. Example H.6, pages H-25 to H-32: W10x49, 15 ft, 15.0
       kips (LRFD) at midspan, 6 in. eccentric, ends pinned and free to warp. Also Examples F.1-3B (pages
       F-14, F-15) and H.1B (pages H-3, H-4) for buckling strengths.
[P385] SCI publication P385 "Design of steel beams in torsion", 2011, Table C.1 Case 3.

Example H.6 reads the torsion functions from the graphs of AISC Design Guide 9 with two digits (0.44, 0.28,
0.22, 0.50, 0.09). The exact values are 0.448, 0.276, 0.224, 0.500 and 0.0957. So the stresses are compared in two
ways: with the torsion that follows from the printed readings, each printed stress within 1%; and from a
model, the total normal stress within 1%. The printed rotation (0.0624 rad, 6% below the exact value because
of the reading 0.09) is not compared; the rotation is compared with [P385].
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, DesignUnits, MemberData, StationForces, check_members
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.design.torsion import MemberTorsion, StationTorsion
from rafistruct.model import FrameDesign

CODE = AISC360_22()
U = DesignUnits.of("kip-in")
KIP, KIP_IN, KSI = U.force, U.force * U.length, U.stress
E, G = 29000.0, 11200.0
STEEL = Material("A992", E, E / (2 * G) - 1.0, 0.0, fy=50.0, fu=65.0)
SH, BT = "torsion", "bending + torsion"

# (d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw) in inches. W10x49: Ix, Sx, Zx, J, Cw, tw, tf as printed in
# Example H.6; the others from the AISC Shapes Database v14.1, as in test_design_aisc360.py.
SHAPES = {
    "W10X49": (10.0, 10.0, 0.340, 0.560, 0.500, 14.4, 272.0, 54.6, 60.4, 93.4, 18.7, 28.3, 1.39, 2070.0),
    "W18X50": (18.0, 7.50, 0.355, 0.570, 0.402, 14.7, 800.0, 88.9, 101.0, 40.1, 10.7, 16.6, 1.24, 3040.0),
    "W14X99": (14.2, 14.6, 0.485, 0.780, 0.600, 29.1, 1110.0, 157.0, 173.0, 402.0, 55.2, 83.6, 5.37, 18000.0),
}


def _section(name):
    d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw = SHAPES[name]
    return Section(name, "A992", A, Iy, Ix, J, shape="I", Wel2=Sy, Wel3=Sx, Wpl2=Zy, Wpl3=Zx, Iw=Cw,
                   dims={"depth": d, "flange_width": bf, "flange_thickness": tf, "web_thickness": tw,
                         "root_radius": r})


def _member(sec, rows, tors, L=180.0, design=None, xs=(0.0,), combos=None, problem="", T_line=0.0):
    """Checks of a member with given forces (kip, kip-in; P, V2, V3, T, M2, M3) and torsion (Tt, Tw in
    kip-in, B in kip-in2, phi) at the stations xs. tors None: no torsion analysis. T_line: largest torque
    along the line of frames, when it is not at a station."""
    combos = combos or ["C"] * len(xs)
    st = [StationForces(c, x * U.length, np.array(f, float) * np.array([KIP] * 3 + [KIP_IN] * 3))
          for c, x, f in zip(combos, xs, rows)]
    md = MemberData("F1", L * U.length, U.section(sec), U.material(STEEL), design or FrameDesign(),
                    sorted(set(combos)), st)
    if tors is not None:
        t = {(s.combination, s.x): StationTorsion(a * KIP_IN, b * KIP_IN, B * KIP_IN * U.length, phi)
             for s, (a, b, B, phi) in zip(st, tors)}
        T_max = {c: max([T_line] + [abs(f[3]) for k, f in zip(combos, rows) if k == c]) * KIP_IN for c in combos}
        md.torsion = MemberTorsion(("F1",), "free / free", T_max, t, problem)
    return {c.name: c for c in CODE.check_member(md)}


def _beam(warping="free", axial=0.0, mx=90.0):
    """Example H.6 as a model: two frames, fork supports, load and torque at midspan; Cb = 1.32 (page H-31)."""
    m = Model("H.6", units="kip-in")
    m.add_material(STEEL)
    m.add_section(_section("W10X49"))
    for n, x in (("A", 0.0), ("B", 90.0), ("C", 180.0)):
        m.add_node(n, x, 0.0, 0.0)
    m.nodes["A"].restraint = (True, True, True, True, False, False)
    m.nodes["C"].restraint = (False, True, True, True, False, False)
    m.add_frame("AB", "A", "B", "W10X49")
    m.add_frame("BC", "B", "C", "W10X49")
    m.add_load_case("L")
    m.add_nodal_load("L", "B", FZ=-15.0, MX=mx)
    m.add_nodal_load("L", "C", FX=axial)
    m.add_combination("U", {"L": 1.0}, basis="ASCE7")
    data = {} if warping == "auto" else {"warping_i": warping}
    m.set_frame_design("AB", l_ltb=2.0, l_minor=2.0, l_major=2.0, Cb=1.32, **data)
    data = {} if warping == "auto" else {"warping_j": warping}
    m.set_frame_design("BC", l_ltb=2.0, l_minor=2.0, l_major=2.0, Cb=1.32, **data)
    a = Analysis(m).run()
    R = a.reaction("L", "A") + a.reaction("L", "C")
    assert R[2] == pytest.approx(15.0, rel=1e-9) and R[3] == pytest.approx(-mx, rel=1e-9)
    assert R[0] == pytest.approx(-axial, rel=1e-9, abs=1e-9)
    rep = check_members(a, CODE)
    return [{c.name: c for c in rep.members[f].checks} for f in ("AB", "BC")]


# ------------------------------------------------------------------------------------- Example H.6
T, a = 90.0, 62.1                         # Tu (page H-26) and a (Design Guide 9 Eq. 3.6, page H-26)


def _printed():
    """Torsion from the printed readings: Tt = GJ theta', Tw = E Cw theta''', B = E Cw theta''; with E Cw =
    GJ a^2 these are 0.28 T, 0.22 T at the support and 0.44 T a, 0.50 T at midspan (page H-27)."""
    return [(0.28 * T, 0.22 * T, 0.0, 0.0), (0.0, 0.50 * T, 0.44 * T * a, 0.0)]


def test_h6_each_printed_stress():
    """[DE16] Example H.6, Table H.6-1A, page H-29 (ksi)."""
    at_support = _member(_section("W10X49"), [(0, 7.5, 0, 45.0, 0, 0)], _printed()[:1])[SH]
    v = at_support.values
    for key, printed in (("tau St Venant", 10.2), ("tau warping", 0.563), ("tau V2", 0.630)):
        assert v[key] == pytest.approx(printed * KSI, rel=0.01), key
    assert at_support.demand == pytest.approx(11.4 * KSI, rel=0.01)
    assert at_support.capacity == pytest.approx(27.0 * KSI, rel=1e-9)          # page H-32
    assert at_support.ratio == pytest.approx(11.4 / 27.0, rel=0.01)
    assert "flange" in at_support.clause and "(H3-8)" in at_support.clause

    mid = _member(_section("W10X49"), [(0, 7.5, 0, 45.0, 0, 675.0)], _printed()[1:],
                  design=FrameDesign(Cb=1.32))                              # Cb: page H-31
    assert mid[SH].values["Cv2"] == 1.0
    v = mid[BT].values
    assert v["fbx"] == pytest.approx(12.4 * KSI, rel=0.01)
    assert v["fw"] == pytest.approx(28.0 * KSI, rel=0.01)
    assert v["fby"] == v["fa"] == 0.0
    assert mid[BT].ratio == pytest.approx(40.4 / 45.0, rel=0.01)               # pages H-29, H-31
    assert mid[BT].clause.endswith("Fy (H3-7)")


def test_h6_web_shear_stress():
    """[DE16] Example H.6, Table H.6-1A: in the web 2.42 ksi from V2, 6.16 ksi St Venant, 8.58 ksi in total.
    The web governs here because the flange stresses of the example are left out (Tt = 0)."""
    r = _member(_section("W10X49"), [(0, 7.5, 0, 45.0, 0, 0)], [(0.0, 0.0, 0.0, 0.0)])[SH]
    assert "in the web" in r.clause and r.demand == pytest.approx(2.42 * KSI, rel=0.01)
    # V2 large enough that the web governs with torsion: 10 x 2.42 + 6.16
    r = _member(_section("W10X49"), [(0, 75.0, 0, 45.0, 0, 0)], [(0.28 * T, 0.0, 0.0, 0.0)])[SH]
    assert "in the web" in r.clause and r.demand == pytest.approx((24.2 + 6.16) * KSI, rel=0.01)
    assert r.values["tau St Venant"] == pytest.approx(6.16 * KSI, rel=0.01)


def test_h6_from_a_model():
    """[DE16] Example H.6 from the analysis: total normal stress 40.4 ksi at midspan and design strengths. The
    part phi Mx / Sy, which the example leaves out, is taken off for the comparison and compared
    with the rotation of [P385] Table C.1 Case 3 at midspan."""
    for r in _beam():
        v = r[BT].values
        assert v["fbx"] + v["fw"] == pytest.approx(40.4 * KSI, rel=0.01)
        assert v["Fn major"] == v["Fn axial"] == v["Fn minor and warping"] == pytest.approx(50.0 * KSI)
        al = math.sqrt(E * 2070.0 / (G * 1.39))
        x = 90.0 / al
        k = math.sinh(x) / math.tanh(2 * x) - math.cosh(x)
        phi = T * al / (G * 1.39) * (0.5 * x + k * math.sinh(x))
        assert v["phi"] == pytest.approx(phi, rel=1e-3)
        assert v["fby"] == pytest.approx(phi * 675.0 / 18.7 * KSI, rel=1e-3)
        assert r[BT].ratio == pytest.approx((v["fbx"] + v["fw"] + v["fby"]) / (45.0 * KSI), rel=1e-12)
        assert r[BT].status == r[SH].status == "pass"          # page H-31, H-32: o.k.
        assert v["warping"] == "free / free" and not r[BT].member_check
        assert "bending M3" in r and "axial + bending" not in r


def test_warping_not_known_uses_the_larger_stresses():
    """"auto" ends: both conditions are calculated; neither check is below that of a declared one."""
    auto, free, fixed = (_beam(w)[0] for w in ("auto", "free", "fixed"))
    for name in (SH, BT):
        assert auto[name].ratio >= max(free[name].ratio, fixed[name].ratio) * (1 - 1e-9)
    assert free[BT].values["B"] > fixed[BT].values["B"] > 0.0


def test_without_torque_nothing_is_added():
    r = _beam(mx=0.0)[0]
    assert SH not in r and BT not in r and r["bending M3"].status == "pass"


# --------------------------------------------------------------------------------- each strength
def test_axial_part_uses_the_buckling_strength():
    """[DE16] Example H.1B: W14x99, Lc = 14 ft, phi_c Pn = 1,130 kips, Pu = 400 kips (page H-3, H-4). With no
    moment the ratio is that of the compression check. In tension: phi Fy A."""
    s, t = _section("W14X99"), [(5.0, 0.0, 0.0, 0.0)]
    r = _member(s, [(-400.0, 0, 0, 5.0, 0, 0)], t, L=168.0)[BT]
    assert r.ratio == pytest.approx(400.0 / 1130.0, rel=0.01)
    assert r.member_check and "(H3-9)" in r.clause and "does not print" in r.clause
    r = _member(s, [(400.0, 0, 0, 5.0, 0, 0)], t, L=168.0)[BT]
    assert r.ratio == pytest.approx(400.0 / (0.9 * 50.0 * 29.1), rel=1e-9)
    assert not r.member_check and r.clause.split(";")[0].endswith("Fy (H3-7)") and "does not print" in r.clause


def test_largest_compression_of_the_same_combination():
    """fa is the largest compression along the member, in each combination by itself; a tension at another
    station does not reduce it."""
    s = _section("W14X99")
    rows = [(-400.0, 0, 0, 5.0, 0, 0), (50.0, 0, 0, 5.0, 0, 785.0), (30.0, 0, 0, 5.0, 0, 785.0)]
    r = _member(s, rows, [(5.0, 0.0, 0.0, 0.0)] * 3, L=168.0, xs=(0.0, 84.0, 84.0), combos=["C", "C", "D"])[BT]
    assert (r.combination, r.station) == ("C", 84.0 * U.length)
    assert r.ratio == pytest.approx(400.0 / 1130.0 + 785.0 / 157.0 / 45.0, rel=0.01)


def test_major_axis_part_uses_lateral_torsional_buckling():
    """[DE16] Example F.1-3B: W18x50, Lb = 17.5 ft, Cb = 1.30, Fcr = 43.2 ksi (page F-15)."""
    r = _member(_section("W18X50"), [(0, 0, 0, 5.0, 0, 1000.0)], [(5.0, 0.0, 0.0, 0.0)], L=210.0,
                design=FrameDesign(Cb=1.30))[BT]
    assert r.values["Fn major"] == pytest.approx(43.2 * KSI, rel=0.01)
    assert r.ratio == pytest.approx(1000.0 / 88.9 / (0.9 * 43.2), rel=0.01)
    assert "(H3-9)" in r.clause


def test_minor_axis_and_warping_part_of_a_noncompact_flange():
    """AISC 360-22 F6.2(b) (F6-2): at bf/2tf = lambda_rf = 1.0 sqrt(E/Fy) the strength is 0.7 Fy Sy, so the
    limit is 0.7 Fy for minor axis bending and for warping. Rectangular flanges: Sy = tf bf^2 / 3, and
    a bimoment B gives 6 B / (ho tf bf^2)."""
    bf, d = 20.0, 20.0
    tf = bf / (2.0 * math.sqrt(E / 50.0)) * (1 + 1e-12)
    Sy, ho = tf * bf ** 2 / 3.0, d - tf
    s = Section("N", "A992", 40.0, Sy * bf / 2, 3000.0, 5.0, shape="I", Wel2=Sy, Wel3=300.0, Wpl2=1.5 * Sy,
                Wpl3=330.0, Iw=1e5, dims={"depth": d, "flange_width": bf, "flange_thickness": tf,
                                          "web_thickness": 0.5, "root_radius": 0.5})
    r = _member(s, [(0, 0, 0, 5.0, 10.0 * Sy, 0)], [(5.0, 0.0, 8.0 * ho * tf * bf ** 2 / 6.0, 0.0)])[BT]
    assert r.values["fw"] == pytest.approx(8.0 * KSI, rel=1e-9)
    assert r.values["Fn minor and warping"] == pytest.approx(35.0 * KSI, rel=1e-6)
    assert r.ratio == pytest.approx(18.0 / (0.9 * 35.0), rel=1e-6)
    assert "(H3-9)" in r.clause


def test_shear_parallel_to_the_flanges_and_plate_buckling():
    """V3: largest stress 1.5 V / A of two rectangles. A web with h/tw above 1.10 sqrt(5.34 E/Fy) is limited
    by the buckling stress of G2.2: Example G.8A of [DE16] has h/tw = 106 and 1.10 sqrt(kv E/Fy) = 61.2 (pages
    G-17, G-18), so (G2-11) Cv2 = 1.51 x 5.34 x 29000 / (106^2 x 50)."""
    r = _member(_section("W10X49"), [(0, 0, 60.0, 5.0, 0, 0)], [(0.0, 0.0, 0.0, 0.0)])[SH]
    assert r.demand == pytest.approx(1.5 * 60.0 / (2 * 10.0 * 0.56) * KSI, rel=1e-9)
    assert r.values["tau V3"] == pytest.approx(r.demand)
    w = Section.i_shape("G", "A992", 36.0, 16.0, 1.5, 33.0 / 106.0)
    r = _member(w, [(0, 100.0, 0, 5.0, 0, 0)], [(0.0, 0.0, 0.0, 0.0)])[SH]
    cv = 1.51 * 5.34 * E / (106.0 ** 2 * 50.0)
    assert r.capacity == pytest.approx(0.9 * 0.6 * 50.0 * cv * KSI, rel=1e-6)
    assert "in the web" in r.clause and "(H3-9)" in r.clause


# --------------------------------------------------------------------------------- not supported
def test_not_supported():
    s, t = _section("W10X49"), [(5.0, 0.0, 0.0, 0.0)]
    r = _member(s, [(0, 0, 0, 5.0, 0, 0)], None)
    assert r[SH].status == NOT_SUPPORTED and "not available" in r[SH].reason and BT not in r
    r = _member(s, [(0, 0, 0, 5.0, 0, 0)], t, problem="warping condition not known")
    assert r[SH].status == NOT_SUPPORTED and "warping condition not known" in r[SH].reason and BT not in r
    # major axis flexure refused (k_ltb): only when there is a moment about that axis
    d = FrameDesign(k_ltb=0.7)
    r = _member(s, [(0, 0, 0, 5.0, 0, 100.0)], t, design=d)
    assert r[BT].status == NOT_SUPPORTED and "k_ltb" in r[BT].reason and r[SH].status == "pass"
    assert _member(s, [(0, 0, 0, 5.0, 0, 0)], t, design=d)[BT].status == "pass"
    # noncompact flange of a welded shape: no strength for bending of the flanges
    w = Section.i_shape("W", "A992", 20.0, 12.0, 0.5, 0.5)
    r = _member(w, [(0, 0, 0, 5.0, 0, 0)], t)[BT]
    assert r.status == NOT_SUPPORTED and "Case 11" in r.reason
    # compression strength refused: slender web that is not fully effective
    r = _member(_section("W18X50"), [(-100.0, 0, 0, 5.0, 0, 0)], t, L=120.0)[BT]
    assert r.status == NOT_SUPPORTED and "compression strength" in r.reason


def test_bimoment_where_the_torque_is_zero():
    """A frame without torque beside one with torque: the bimoment acts there too and is checked."""
    r = _member(_section("W10X49"), [(0, 0, 0, 0, 0, 0)], [(0.0, 0.0, 0.44 * T * a, 0.0)], T_line=T / 2)
    assert r[BT].ratio == pytest.approx(28.0 / 45.0, rel=0.01)


def test_resistance_factor_in_the_report():
    assert CODE.parameters()["phi_T (H3)"] == 0.90


def test_every_combination_is_checked():
    """A combination without torque, or one that is refused, does not end the checks of the others."""
    s, d = _section("W10X49"), FrameDesign(k_ltb=0.7)
    rows = [(0, 0, 0, 0, 0, 0), (0, 0, 0, 5.0, 0, 100.0), (0, 0, 0, 5.0, 45.0, 0)]
    tors = [(0.0, 0.0, 0.0, 0.0), (5.0, 0.0, 0.0, 0.0), (9.0, 0.0, 0.0, 0.0)]
    st = _member(s, rows[:1] + rows[2:], [tors[0], tors[2]], xs=(0.0, 60.0), combos=["C", "D"])
    assert st[BT].combination == st[SH].combination == "D" and st[BT].station == st[SH].station == 60.0 * U.length
    assert st[BT].ratio == pytest.approx(45.0 / 18.7 / 45.0, rel=1e-9)
    r = _member(s, rows[1:2], tors[1:2], xs=(60.0,), design=d)[BT]
    assert (r.status, r.combination, r.station) == (NOT_SUPPORTED, "C", 60.0 * U.length) and "H3.3" in r.clause
    # a refused station first: the shear stress of the later station (the larger one) is still found
    r = _member(s, rows[1:], tors[1:], xs=(0.0, 60.0), design=d)
    assert r[BT].status == NOT_SUPPORTED and r[BT].station == 0.0
    assert r[SH].station == 60.0 * U.length and r[SH].values["Tt"] == pytest.approx(9.0 * KIP_IN)
    r = _member(s, rows[2:], None, xs=(60.0,))
    assert r[SH].station == 60.0 * U.length and "H3.3" in r[SH].clause


def test_numerical_noise_is_not_a_force():
    """A moment or compression of the size of rounding does not make a member "not supported"."""
    t = [(5.0, 0.0, 0.0, 0.0)]
    r = _member(_section("W10X49"), [(0, 0, 0, 5.0, 0, 1e-7)], t, design=FrameDesign(k_ltb=0.7))[BT]
    assert r.status == "pass" and r.values["fbx"] == 0.0
    r = _member(_section("W18X50"), [(-1e-8, 0, 0, 5.0, 0, 0)], t, L=120.0)[BT]
    assert r.status == "pass" and "does not print" not in r.clause and not r.member_check


def test_records_of_the_calculation():
    """The report shows the split of the torque, the strengths, the clause and the source of the forces."""
    r = _member(_section("W10X49"), [(0, 7.5, 0, 45.0, 0, 100.0)], [(20.0, 30.0, 500.0, 0.01)],
                design=FrameDesign(Cb=1.32))
    for c in (r[SH], r[BT]):
        v = c.values
        assert v["Fy"] == pytest.approx(50.0 * KSI) and v["E"] == pytest.approx(E * KSI) and v["phi_T"] == 0.90
        assert [v[k] / KIP_IN for k in ("T", "Tt", "Tw")] == pytest.approx([45.0, 20.0, 30.0])
        assert v["B"] / (KIP_IN * U.length) == pytest.approx(500.0) and v["phi"] == 0.01
        assert v["warping"] == "free / free"
    assert "second-order" in r[BT].values["note"]
    assert r[SH].clause == ("H3.3, shear stress in the flange, 0.6 Fy (H3-8); split of T by elastic theory")
    assert r[BT].clause == "H3.3, normal stress at the flange edge, Fy (H3-7)"
