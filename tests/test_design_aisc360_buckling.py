"""AISC 360-22 checks, step 3.4b: compression, Chapter E (design/aisc360_22.py).

Reference (published; none of the reference values below is computed by RafiStruct):

[DE16] "Companion to the AISC Steel Construction Manual, Volume 1: Design Examples", Version 16.0,
       American Institute of Steel Construction, 2023 (keyed to ANSI/AISC 360-22). LRFD values of
       Examples E.1C, E.1D, E.1E, E.2, E.3 and H.1B; page numbers quoted per test. [DE16] prints 3
       significant figures, so strengths are compared within 1 % (ROADMAP 3.4 acceptance).

Section properties: the values printed in the example where it prints them; the others from the
AISC Shapes Database v14.1 (the same values as the AISC Manual Table 1-1 for these shapes),
entered here. Units: kip, in, ksi; E = 29,000 ksi, G = 11,200 ksi (as in [DE16]).
"""
import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, DesignUnits, MemberData, StationForces, check_members
from rafistruct.design.aisc360_22 import AISC360_22, IShape, classify_compression, fe_torsional
from rafistruct.model import PINNED, FrameDesign

CODE = AISC360_22()
U = DesignUnits.of("kip-in")
KIP = U.force
KSI = U.stress
E_KSI, G_KSI = 29000.0, 11200.0
STEEL = Material("A992", E_KSI, E_KSI / (2 * G_KSI) - 1.0, 0.0, fy=50.0, fu=65.0)

# name: (d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw)  [in, in2, in3, in4, in6]
SHAPES = {
    "W14X132": (14.7, 14.7, 0.645, 1.03, 0.6, 38.8, 1530.0, 209.0, 234.0, 548.0, 74.5, 113.0, 12.3, 25500.0),
    "W14X90": (14.0, 14.5, 0.44, 0.71, 0.6, 26.5, 999.0, 143.0, 157.0, 362.0, 49.9, 75.6, 4.06, 16000.0),
    "W14X99": (14.2, 14.6, 0.485, 0.780, 0.600, 29.1, 1110.0, 157.0, 173.0, 402.0, 55.2, 83.6, 5.37, 18000.0),
    "W16X31": (15.9, 5.53, 0.275, 0.44, 0.402, 9.13, 375.0, 47.2, 54.0, 12.4, 4.49, 7.03, 0.461, 739.0),
}


def _section(name):
    d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw = SHAPES[name]
    dims = {"depth": d, "flange_width": bf, "flange_thickness": tf, "web_thickness": tw,
            "root_radius": r}
    return Section(name, "A992", A, Iy, Ix, J, shape="I", dims=dims, Wel2=Sy, Wel3=Sx, Wpl2=Zy,
                   Wpl3=Zx, Iw=Cw)


def _compression(sec, Pu, length_ft, design=None):
    """Compression check of a member of length_ft with axial force -Pu (kips) at its stations."""
    L = length_ft * 12.0
    st = [StationForces("C", x * U.length, np.array([-Pu * KIP, 0, 0, 0, 0, 0]))
          for x in np.linspace(0.0, L, 5)]
    md = MemberData("C1", L * U.length, U.section(sec), U.material(STEEL), design or FrameDesign(),
                    ["C"], st)
    return {c.name: c for c in CODE.check_member(md)}["compression"]


def test_e1c_w14x132_pinned_30ft():
    """[DE16] Example E.1C, pages E-8, E-9: W14x132, Lc = 30 ft about both axes; flanges and web
    nonslender (Table B4.1a Cases 1 and 5: lambda_r = 13.5 and 35.9); Lc/ry = 95.7;
    phi_c Pn = 892 kips (from Manual Table 4-14, phi_c Fcr = 23.0 ksi)."""
    r = _compression(_section("W14X132"), 840.0, 30.0)
    v = r.values
    assert v["lambda_r flange (B4.1a)"] == pytest.approx(13.5, rel=0.005)
    assert v["lambda_r web (B4.1a)"] == pytest.approx(35.9, rel=0.005)
    assert v["Lcy/ry"] == pytest.approx(95.7, rel=0.005)
    assert r.capacity == pytest.approx(892 * KIP, rel=0.01)
    assert r.member_check and "y-y" in v["governing mode"]


def test_e1d_w14x90_braced_at_midheight():
    """[DE16] Example E.1D, pages E-10 to E-12: W14x90, Lcx = 30 ft, Lcy = Lcz = 15 ft;
    Lcx/rx = 58.6 governs, Fe = 83.3 ksi (E3-4), Fn = 38.9 ksi (E3-2), Pn = 1,030 kips,
    phi_c Pn = 927 kips."""
    r = _compression(_section("W14X90"), 840.0, 30.0,
                     FrameDesign(l_minor=0.5, l_ltb=0.5))
    v = r.values
    assert v["Lcx/rx"] == pytest.approx(58.6, rel=0.005)
    assert v["Fe"] == pytest.approx(83.3 * KSI, rel=0.005)
    assert v["Fn"] == pytest.approx(38.9 * KSI, rel=0.005)
    assert v["Pn"] == pytest.approx(1030 * KIP, rel=0.01)
    assert r.capacity == pytest.approx(927 * KIP, rel=0.01)
    assert "x-x" in v["governing mode"] and "(E3-2)" in r.clause


def test_h1b_w14x99_14ft():
    """[DE16] Example H.1B, page H-4: W14x99, Lc = 14 ft: phi_c Pn = 1,130 kips (Manual Table
    6-1)."""
    assert _compression(_section("W14X99"), 400.0, 14.0).capacity == pytest.approx(1130 * KIP,
                                                                                   rel=0.01)


def test_e1e_w16x31_slender_web():
    """[DE16] Example E.1E, pages E-13 to E-18: W16x31, h/tw = 51.6 > 35.9 (slender web).
    (b) Lc = 10 ft: Fn = 23.0 ksi (E3-2), lambda_r sqrt(Fy/Fn) = 52.9 > 51.6, the web is fully
    effective, phi_c Pn = 189 kips. (c) Lc = 15 ft: Fe = 12.1 ksi, Fn = 10.6 ksi (E3-3), fully
    effective (78.0), phi_c Pn = 87.1 kips. (a) Lc = 5 ft: the web is not fully effective
    (E7-3 needed): not supported."""
    s = _section("W16X31")
    b = _compression(s, 100.0, 10.0)
    assert b.values["h/tw"] == pytest.approx(51.6, rel=0.005)
    assert b.values["Fn"] == pytest.approx(23.0 * KSI, rel=0.005)
    assert b.capacity == pytest.approx(189 * KIP, rel=0.01) and "E7.1(a)" in b.clause
    c = _compression(s, 50.0, 15.0)
    assert c.values["Fe"] == pytest.approx(12.1 * KSI, rel=0.01)    # [DE16] uses ry = 1.17 in.
    assert c.values["Fn"] == pytest.approx(10.6 * KSI, rel=0.01) and "(E3-3)" in c.clause
    assert c.capacity == pytest.approx(87.1 * KIP, rel=0.01)
    a = _compression(s, 100.0, 5.0)
    assert a.status == NOT_SUPPORTED and "E7.1(b)" in a.reason


def test_e2_torsional_buckling_stress():
    """[DE16] Example E.2, pages E-20 to E-22: built-up I, Cw = 5,470 in.6, J = 5.41 in.4,
    Ix = 1,100 in.4, Iy = 85.4 in.4, Lcz = 15 ft: Fe = 91.9 ksi (E4-2). The web (h/tw = 60.0) is
    slender and not fully effective (E7-3 in the example), so the member check is not supported."""
    fe = fe_torsional(E_KSI, G_KSI, 5470.0, 5.41, 1100.0, 85.4, 15.0 * 12)
    assert fe == pytest.approx(91.9, rel=0.005)
    g = Section.i_shape("E2", "A992", 17.0, 8.0, 1.0, 0.25)
    r = _compression(g, 420.0, 15.0)
    assert r.status == NOT_SUPPORTED and "slender web" in r.reason


def test_e3_welded_flange_classification():
    """[DE16] Example E.3, pages E-26, E-27: built-up I, d = 8 in., bf = 10 1/2 in., tf = 3/8 in.,
    tw = 1/4 in., h = 7 1/4 in.: kc = 0.743 (Table B4.1a note [a]), lambda_r = 13.3 (Case 2),
    b/t = 14.0: slender flanges."""
    c = classify_compression(IShape(8.0, 10.5, 0.375, 0.25, 0.0), E_KSI, 50.0)
    assert c.kc == pytest.approx(0.743, rel=0.005)
    assert c.lam_rf == pytest.approx(13.3, rel=0.005)
    assert c.lam_f == pytest.approx(14.0, rel=0.005) and c.flange_slender and not c.web_slender


def test_column_model_through_the_framework():
    """[DE16] Example E.1D as a model: W14x90 column 30 ft, pinned, braced about y-y and against
    twist at mid-height (l_minor = l_ltb = 0.5), Pu = 1.2 (140) + 1.6 (420) = 840 kips
    (Example E.1A, page E-4): phi_c Pn = 927 kips. Equilibrium: reaction = load."""
    m = Model("E.1D", "kip-in")
    m.add_material(STEEL)
    m.add_section(_section("W14X90"))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 0, 0, 360.0, restraint=(True, True, False, False, False, True))
    m.add_frame("C1", "A", "B", "W14X90")
    m.set_frame_design("C1", l_minor=0.5, l_ltb=0.5)
    m.add_load_case("D")
    m.add_load_case("L")
    m.add_nodal_load("D", "B", FZ=-140.0)
    m.add_nodal_load("L", "B", FZ=-420.0)
    m.add_combination("LRFD2", {"D": 1.2, "L": 1.6}, basis="ASCE7")
    a = Analysis(m).run()
    for case, p in (("D", 140.0), ("L", 420.0)):
        assert abs(a.reaction(case, "A")[2] - p) <= 1e-9 * p
    mr = check_members(a, CODE).members["C1"]
    c = {x.name: x for x in mr.checks}["compression"]
    assert c.demand == pytest.approx(840 * KIP, rel=1e-9)
    assert c.capacity == pytest.approx(927 * KIP, rel=0.01)
    assert mr.status == "pass" and mr.governing.name == "compression"


def test_input_error_no_shear_modulus():
    s = _section("W14X90")
    st = [StationForces("C", 0.0, np.array([-1e5, 0, 0, 0, 0, 0]))]
    md = MemberData("C1", 3000.0, U.section(s), {"name": "steel", "E": 2e5, "G": None, "fy": 345.0},
                    FrameDesign(), ["C"], st)
    with pytest.raises(ValueError, match="Frame 'C1': material 'steel' has no shear modulus G"):
        CODE.check_member(md)
