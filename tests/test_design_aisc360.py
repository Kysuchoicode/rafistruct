"""AISC 360-22 checks, step 3.4a: classification, tension, flexure and shear (design/aisc360_22.py).

Reference (published; none of the reference values below is computed by RafiStruct):

[DE16] "Companion to the AISC Steel Construction Manual, Volume 1: Design Examples", Version 16.0,
       American Institute of Steel Construction, 2023 (keyed to ANSI/AISC 360-22). LRFD values of
       Examples D.1, F.1-1B, F.1-2B, F.1-3B, F.3B, F.5, G.1B, G.6, G.8A and H.1B; page numbers
       quoted per test. [DE16] prints 3 significant figures, so strengths are compared within 1 %
       (ROADMAP 3.4 acceptance: deviation < 1 %).

Section properties: the values printed in the example where it prints them; the others (A, I, S,
Z, J, Cw, d, bf, tw, tf and the fillet radius r = kdes - tf) from the AISC Shapes Database v14.1,
the same values as the AISC Manual Table 1-1 for these shapes. They are entered here, not read
from the RafiStruct section library. Units: kip, in, ksi, E = 29,000 ksi (as in [DE16]).
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, DesignUnits, MemberData, StationForces, check_members
from rafistruct.design.aisc360_22 import AISC360_22, cb_factor
from rafistruct.model import PINNED, FrameDesign

CODE = AISC360_22()
U = DesignUnits.of("kip-in")
KIP = U.force                     # N
KIP_IN = U.force * U.length       # N mm
KIP_FT = 12.0 * KIP_IN
E_KSI, G_KSI = 29000.0, 11200.0
STEEL = Material("A992", E_KSI, E_KSI / (2 * G_KSI) - 1.0, 0.0, fy=50.0, fu=65.0)

# name: (d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw)  [in, in2, in3, in4, in6]
SHAPES = {
    "W8X21": (8.28, 5.27, 0.250, 0.400, 0.300, 6.16, 75.3, 18.2, 20.4, 9.77, 3.71, 5.69, 0.282, 152.0),
    "W18X50": (18.0, 7.50, 0.355, 0.570, 0.402, 14.7, 800.0, 88.9, 101.0, 40.1, 10.7, 16.6, 1.24, 3040.0),
    "W21X48": (20.6, 8.14, 0.350, 0.430, 0.500, 14.1, 959.0, 93.0, 107.0, 38.7, 9.52, 14.9, 0.803, 3950.0),
    "W12X58": (12.2, 10.0, 0.360, 0.640, 0.600, 17.0, 475.0, 78.0, 86.4, 107.0, 21.4, 32.5, 2.10, 3570.0),
    "W24X62": (23.7, 7.04, 0.430, 0.590, 0.500, 18.2, 1550.0, 131.0, 153.0, 34.5, 9.80, 15.7, 1.71, 4620.0),
    "W14X99": (14.2, 14.6, 0.485, 0.780, 0.600, 29.1, 1110.0, 157.0, 173.0, 402.0, 55.2, 83.6, 5.37, 18000.0),
}


def _section(name):
    d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw = SHAPES[name]
    dims = {"depth": d, "flange_width": bf, "flange_thickness": tf, "web_thickness": tw,
            "root_radius": r}
    return Section(name, "A992", A, Iy, Ix, J, shape="I", dims=dims, Wel2=Sy, Wel3=Sx, Wpl2=Zy,
                   Wpl3=Zx, Iw=Cw)


def _run(sec, forces, length_in=120.0, design=None, xs=None):
    """Checks of one member with given station forces (kip, kip-in; P, V2, V3, T, M2, M3)."""
    scale = np.array([KIP] * 3 + [KIP_IN] * 3)
    xs = xs or [0.0]
    st = [StationForces("C", x * U.length, np.array(f, float) * scale)
          for x, f in zip(xs, forces if xs != [0.0] else [forces])]
    md = MemberData("F1", length_in * U.length, U.section(sec), U.material(STEEL),
                    design or FrameDesign(), ["C"], st)
    return {c.name: c for c in CODE.check_member(md)}


def test_d1_tension_yielding():
    """[DE16] Example D.1, pages D-2, D-3: W8x21, Pu = 180 kips; tensile yielding phi_t Pn = 277
    kips (AISC Manual Table 5-1, quoted there). Rupture D2(b) is reported as not checked."""
    r = _run(_section("W8X21"), (180.0, 0, 0, 0, 0, 0))["tension"]
    assert r.capacity == pytest.approx(277 * KIP, rel=0.01)
    assert r.demand == pytest.approx(180 * KIP, rel=1e-12)
    assert "D2(a)" in r.clause and "D2(b) not checked" in r.clause


def test_f1_1b_continuously_braced():
    """[DE16] Example F.1-1B, page F-8: W18x50 continuously braced, compact; Mp = 5,050 kip-in,
    phi_b Mn = 379 kip-ft >= Mu = 266 kip-ft."""
    r = _run(_section("W18X50"), (0, 0, 0, 0, 0, 266.0 * 12),
             design=FrameDesign(ltb_restrained=True))["bending M3"]
    assert r.values["Mp"] == pytest.approx(5050 * KIP_IN, rel=0.01)
    assert r.capacity == pytest.approx(379 * KIP_FT, rel=0.01)
    assert r.values["lambda_pf"] == pytest.approx(9.15, rel=0.01)   # Case 10, as in F.3B


def _beam_35ft(l_ltb):
    """Simply supported W18x50, span 35 ft, wu = 1.2 (0.45) + 1.6 (0.75) = 1.74 kip/ft (the LRFD
    load of [DE16] Example F.1-1A, page F-6), braced laterally at every l_ltb of the span."""
    m = Model("F.1 beam", "kip-in")
    m.add_material(STEEL)
    m.add_section(_section("W18X50"))
    L = 35.0 * 12
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("B1", "A", "B", "W18X50")
    m.set_frame_design("B1", l_ltb=l_ltb)
    m.add_load_case("D")
    m.add_load_case("L")
    m.add_distributed_load("D", "B1", "Z", -0.45 / 12)
    m.add_distributed_load("L", "B1", "Z", -0.75 / 12)
    m.add_combination("LRFD2", {"D": 1.2, "L": 1.6}, basis="ASCE7")
    a = Analysis(m).run()
    for case, w in (("D", 0.45), ("L", 0.75)):     # equilibrium: reactions = load
        rz = a.reaction(case, "A")[2] + a.reaction(case, "B")[2]
        assert abs(rz - w * 35.0) <= 1e-9 * w * 35.0
    return check_members(a, CODE).members["B1"]


def test_f1_2b_braced_at_third_points():
    """[DE16] Example F.1-2B, pages F-10, F-11: braced at the ends and third points, Lb = 11.7 ft;
    Cb = 1.01 in the middle segment (F1-1), Lp = 5.83 ft, Lr = 16.9 ft (rts = 1.98 in.,
    ho = 17.4 in.); phi_b Mn = 304 kip-ft (F2-2) for Mu = 266 kip-ft at midspan."""
    mr = _beam_35ft(1.0 / 3.0)
    r = {c.name: c for c in mr.checks}["bending M3"]
    v = r.values
    assert r.demand == pytest.approx(266 * KIP_FT, rel=0.01)
    assert v["Lb"] == pytest.approx(11.7 * 12 * U.length, rel=0.01)
    assert v["Cb"] == pytest.approx(1.01, abs=0.005) and v["Cb_source"] == "(F1-1)"
    assert v["Lp"] == pytest.approx(5.83 * 12 * U.length, rel=0.01)
    assert v["Lr"] == pytest.approx(16.9 * 12 * U.length, rel=0.01)
    assert v["rts"] == pytest.approx(1.98 * U.length, rel=0.01)
    assert v["ho"] == pytest.approx(17.4 * U.length, rel=0.01)
    assert r.capacity == pytest.approx(304 * KIP_FT, rel=0.01)
    assert "(F2-2)" in r.clause and mr.status == "pass"


def test_f1_2b_cb_of_the_end_segment():
    """[DE16] Example F.1-2B, page F-10: Cb of the end segments from the printed moment ratios
    Mmax = 0.889, MA = 0.306, MB = 0.556, MC = 0.750 is 1.46 (and 1.01 for 1.00, 0.972, 1.00,
    0.972 in the middle segment)."""
    assert cb_factor(0.889, 0.306, 0.556, 0.750) == pytest.approx(1.46, abs=0.005)
    assert cb_factor(1.00, 0.972, 1.00, 0.972) == pytest.approx(1.01, abs=0.005)


def test_f1_3b_braced_at_midspan():
    """[DE16] Example F.1-3B, pages F-14, F-15: braced at the ends and midspan, Lb = 17.5 ft > Lr;
    Cb = 1.30, Fcr = 43.2 ksi (F2-4), Mn = 3,840 kip-in (F2-3), phi_b Mn = 288 kip-ft."""
    r = {c.name: c for c in _beam_35ft(0.5).checks}["bending M3"]
    assert r.values["Cb"] == pytest.approx(1.30, abs=0.005)
    assert r.values["Mn"] == pytest.approx(3840 * KIP_IN, rel=0.01)
    assert r.capacity == pytest.approx(288 * KIP_FT, rel=0.01)
    assert "(F2-3), (F2-4)" in r.clause


def test_f3b_noncompact_flanges():
    """[DE16] Example F.3B, pages F-24, F-25: W21x48, continuously braced; bf/2tf = 9.47,
    lambda_pf = 9.15, lambda_rf = 24.1 (Table B4.1b Case 10): noncompact flange; Mn = 5,310 kip-in
    (F3-1), phi_b Mn = 398 kip-ft."""
    r = _run(_section("W21X48"), (0, 0, 0, 0, 0, 396.0 * 12),
             design=FrameDesign(ltb_restrained=True))["bending M3"]
    v = r.values
    assert v["bf/2tf"] == pytest.approx(9.47, rel=0.005)
    assert v["lambda_pf"] == pytest.approx(9.15, rel=0.005)
    assert v["lambda_rf"] == pytest.approx(24.1, rel=0.005)
    assert v["Mn"] == pytest.approx(5310 * KIP_IN, rel=0.01)
    assert r.capacity == pytest.approx(398 * KIP_FT, rel=0.01)
    assert "(F3-1)" in r.clause


def test_f5_minor_axis_compact():
    """[DE16] Example F.5, pages F-28, F-29: W12x58, minor axis; Mn = Mp = 1,630 kip-in (F6-1,
    1.6 Fy Sy = 1,710 kip-in not governing), phi_b Mn = 122 kip-ft for Mu = 113 kip-ft."""
    r = _run(_section("W12X58"), (0, 0, 0, 0, 113.0 * 12, 0))["bending M2"]
    assert r.values["Mn"] == pytest.approx(1630 * KIP_IN, rel=0.01)
    assert r.capacity == pytest.approx(122 * KIP_FT, rel=0.01)
    assert "(F6-1)" in r.clause


def test_h1b_flexural_strengths_of_w14x99():
    """[DE16] Example H.1B, page H-4: W14x99, unbraced length 14 ft (Cb = 1, AISC Manual Table
    6-1): phi_b Mnx = 642 kip-ft (F2-2) and phi_b Mny = 311 kip-ft (noncompact flanges in minor
    axis bending, F6-2). Uniform moments give Cb = 1.0 from (F1-1)."""
    L = 14.0 * 12
    xs = list(np.linspace(0.0, L, 9))
    rows = [(0, 0, 0, 0, 80.0 * 12, 250.0 * 12)] * len(xs)
    r = _run(_section("W14X99"), rows, length_in=L, xs=xs)
    assert r["bending M3"].values["Cb"] == pytest.approx(1.0, rel=1e-12)
    assert r["bending M3"].capacity == pytest.approx(642 * KIP_FT, rel=0.01)
    assert r["bending M2"].capacity == pytest.approx(311 * KIP_FT, rel=0.01)
    assert "(F2-2)" in r["bending M3"].clause and "(F6-2)" in r["bending M2"].clause


def test_g1b_major_axis_shear():
    """[DE16] Example G.1B, page G-4: W24x62, G2.1(a), Cv1 = 1.0, Aw = 10.2 in.2,
    phi_v Vn = 1.00 x 306 kips for Vu = 290 kips."""
    r = _run(_section("W24X62"), (0, 290.0, 0, 0, 0, 0))["shear V2"]
    assert r.values["Aw"] == pytest.approx(10.2 * U.length ** 2, rel=0.01)
    assert r.values["phi_v"] == 1.0 and r.values["Cv1"] == 1.0
    assert r.capacity == pytest.approx(306 * KIP, rel=0.01)
    assert "G2.1(a)" in r.clause


def test_g6_minor_axis_shear():
    """[DE16] Example G.6, pages G-13, G-14: W21x48, minor axis shear; Cv2 = 1.0 (G2-9),
    Vn = 210 kips, phi_v Vn = 189 kips for Vu = 120 kips."""
    r = _run(_section("W21X48"), (0, 0, 120.0, 0, 0, 0))["shear V3"]
    assert r.values["Cv2"] == 1.0 and "(G2-9)" in r.clause
    assert r.values["Vn"] == pytest.approx(210 * KIP, rel=0.01)
    assert r.capacity == pytest.approx(189 * KIP, rel=0.01)


def _girder_g8a():
    """[DE16] Example G.8A girder: built-up (welded), d = 36 in., PL 1 1/2 x 16 flanges, 5/16 in.
    web (h = 33.0 in.); properties other than the dimensions from the plate geometry (they do not
    enter the shear strength)."""
    return Section.i_shape("G8A", "A992", 36.0, 16.0, 1.5, 5.0 / 16.0)


def test_g8a_unstiffened_web_shear():
    """[DE16] Example G.8A, pages G-17, G-18: h/tw = 106 > 1.10 sqrt(kv E/Fy) = 61.2 with kv = 5.34
    (no stiffeners): Cv1 = 0.577 (G2-4), Vn = 196 kips, phi_v = 0.90. The web is noncompact in
    flexure (h/tw > 3.76 sqrt(E/Fy) = 90.6), so major axis bending is not supported (F4)."""
    r = _run(_girder_g8a(), (0, 150.0, 0, 0, 0, 100.0))
    v = r["shear V2"]
    assert v.values["h/tw"] == pytest.approx(106, rel=0.005)
    assert v.values["Cv1"] == pytest.approx(0.577, rel=0.005) and "(G2-4)" in v.clause
    assert v.values["Vn"] == pytest.approx(196 * KIP, rel=0.01)
    assert v.capacity == pytest.approx(0.90 * 196 * KIP, rel=0.01)
    b = r["bending M3"]
    assert b.status == NOT_SUPPORTED and "F4/F5" in b.reason


def test_not_supported_cases():
    """Outside the supported scope: compression with a slender web that is not fully effective
    (E7.1(b)), axial + bending with such a compression, torsion, non-I shapes, k_ltb != 1, noncompact welded
    flanges. Never a pass."""
    s = _section("W18X50")
    r = _run(s, (-100.0, 0, 0, 0, 0, 0))
    assert r["compression"].status == NOT_SUPPORTED and "E7.1(b)" in r["compression"].reason
    r = _run(s, (-50.0, 0, 0, 0, 0, 500.0))
    assert r["axial + bending"].status == NOT_SUPPORTED
    assert "compression strength is not supported" in r["axial + bending"].reason
    assert _run(s, (50.0, 0, 0, 0, 0, 500.0))["tension"].status == "pass"
    r = _run(s, (0, 0, 0, 10.0, 0, 0))
    assert r["torsion"].status == NOT_SUPPORTED
    r = _run(s, (0, 0, 0, 0, 0, 500.0), design=FrameDesign(k_ltb=0.7))
    assert r["bending M3"].status == NOT_SUPPORTED and "k_ltb" in r["bending M3"].reason
    # welded shape whose flange is noncompact (bf/2tf = 12 > 9.15)
    w = Section.i_shape("W", "A992", 20.0, 12.0, 0.5, 0.5)
    r = _run(w, (0, 0, 0, 0, 100.0, 100.0))
    assert r["bending M3"].status == NOT_SUPPORTED and "Case 11" in r["bending M3"].reason
    assert r["bending M2"].status == NOT_SUPPORTED
    rect = Section.rectangle("R", "A992", 10.0, 20.0)
    md = MemberData("R1", 1000.0, U.section(rect), U.material(STEEL), FrameDesign(), ["C"],
                    [StationForces("C", 0.0, np.zeros(6))])
    res = CODE.check_member(md)
    assert len(res) == 1 and res[0].status == NOT_SUPPORTED and "'rectangle'" in res[0].reason


def test_input_errors():
    s = _section("W18X50")
    md = MemberData("F1", 1000.0, U.section(s), {"name": "steel", "E": 2e5, "fy": None},
                    FrameDesign(), ["C"], [StationForces("C", 0.0, np.zeros(6))])
    with pytest.raises(ValueError, match="Frame 'F1': material 'steel' has no yield strength"):
        CODE.check_member(md)
    sec = dict(U.section(s), Wpl3=None)
    md = MemberData("F1", 1000.0, sec, U.material(STEEL), FrameDesign(), ["C"], [])
    with pytest.raises(ValueError, match="Frame 'F1': section 'W18X50' has no Wpl3"):
        CODE.check_member(md)
    # EN 1990 combinations are not used with AISC 360-22 (CLAUDE.md: do not mix factors)
    m = Model("mix", "kip-in")
    m.add_material(STEEL)
    m.add_section(s)
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 120, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("B1", "A", "B", "W18X50")
    m.add_load_case("D")
    m.add_distributed_load("D", "B1", "Z", -0.1)
    m.add_combination("ULS", {"D": 1.35}, basis="EN1990")
    with pytest.raises(ValueError, match="ASCE7"):
        check_members(Analysis(m).run(), CODE)


def test_cb_stations_requested_from_the_framework():
    """The framework adds the quarter points of every unbraced segment (station_fractions)."""
    fr = CODE.station_fractions(FrameDesign(l_ltb=0.5))
    assert sorted(set(round(f, 12) for f in fr)) == [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75,
                                                     0.875, 1.0]
    assert CODE.segments(FrameDesign(l_ltb=0.4))[-1] == pytest.approx((0.8, 1.0))


def test_design_report_fields():
    """The design report (step 3.9) gets the resistance factors and the kind of each quantity."""
    p = CODE.parameters()
    assert p["phi_b (F1)"] == 0.90 and p["phi_v (G2.1(a))"] == 1.00
    r = _run(_section("W18X50"), (10.0, 5.0, 2.0, 0, 20.0, 0))
    assert r["tension"].quantity == "force" and r["shear V2"].quantity == "force"
    assert r["bending M2"].quantity == "moment"
