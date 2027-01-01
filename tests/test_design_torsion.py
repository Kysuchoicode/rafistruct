"""Torsion of I/H sections to EN 1993-1-1 6.2.7 (ROADMAP 3.3d).

References:
[P385] A.F. Hughes, D.C. Iles, A.S. Malik, "Design of steel beams in torsion", SCI publication P385,
       2011: Appendix C Table C.1 (closed-form solutions, pages 71-75), Appendix E Example 1 (pages
       87-95, 254x254x73 UKC S275, point torque at midspan) and Example 2 (pages 96-105, crane beam
       533x210x101 UKB S275, two torques).
[EC3-22] EN 1993-1-1:2022, 8.2.7(7) (8.29) and Annex C.2 (C.8).

P385 reads the rotation of Example 1 from a graph (0.053 rad for 0.0520 by its own formula, Table
C.1 Case 3) and prints a rotation of Example 2 (0.0146) that its formula does not give with a = 2.16 m
(0.0148; one of the terms is printed with 2.116). The rotations are therefore compared with the
Table C.1 formulas, and the printed values of Mw, Tt, resistances and ratios with the examples.
"""
import math
from math import cosh, sinh, tanh

import numpy as np
import pytest

from rafistruct import Material, Model, Section
from rafistruct.analysis import Analysis
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design.ec3 import EC3
from rafistruct.design.torsion import TorsionLine, _held_line
from rafistruct.model import FrameDesign

E, G = 210e6, 81e6                       # kN/m2, P385
BT, BU = "bending + torsion", "buckling + torsion"


def _section(name, h, b, tw, tf, r, A, I3, I2, J, Iw, Wpl3, Wpl2, Wel3, Wel2):
    """Section in m from mm, cm and dm6 values as printed in P385 / SCI P363."""
    return Section(name, "S275", A=A * 1e-4, I2=I2 * 1e-8, I3=I3 * 1e-8, J=J * 1e-8, As2=0.0, As3=0.0,
                   shape="I", dims={"depth": h / 1e3, "flange_width": b / 1e3, "flange_thickness": tf / 1e3,
                                    "web_thickness": tw / 1e3, "root_radius": r / 1e3},
                   Iw=Iw * 1e-6, Wpl3=Wpl3 * 1e-6, Wpl2=Wpl2 * 1e-6, Wel3=Wel3 * 1e-6, Wel2=Wel2 * 1e-6)


UKC73 = _section("UKC73", 254.1, 254.6, 8.6, 14.2, 12.7, 93.1, 11400, 3910, 57.6, 0.562, 992, 465, 898, 307)
UKB101 = _section("UKB101", 536.7, 210.0, 10.8, 17.4, 12.7, 129, 61500, 2690, 101, 1.81, 2610, 399, 2290, 256)


def _beam(section, L, xs, fy=275e3, warping="free", flip=(), axial=0.0, torques=(), loads=(), w=0.0,
          material=None, lateral=()):
    """Beam on fork supports (twist and deflections held, free to bend) with joints at xs (fractions
    of L). torques, loads (down), lateral (Y): {x fraction: value} pairs at joints. flip: indices of
    frames drawn from right to left."""
    m = Model("beam", units="kN-m")
    m.add_material(material or Material("S275", E, E / (2 * G) - 1.0, 0.0, fy=fy))
    m.add_section(section)
    xs = [0.0, *xs, 1.0]
    for k, x in enumerate(xs):
        m.add_node(f"N{k}", x * L, 0.0, 0.0)
    m.nodes["N0"].restraint = (True, True, True, True, False, False)
    m.nodes[f"N{len(xs) - 1}"].restraint = (False, True, True, True, False, False)
    m.add_load_case("G")
    for k in range(len(xs) - 1):
        ij = (f"N{k + 1}", f"N{k}") if k in flip else (f"N{k}", f"N{k + 1}")
        m.add_frame(f"F{k}", *ij, section.name)
        if w:
            m.add_distributed_load("G", f"F{k}", "Z", -w)
    at = {round(x, 9): f"N{k}" for k, x in enumerate(xs)}
    for x, v in torques:
        m.add_nodal_load("G", at[round(x, 9)], MX=v)
    for x, v in loads:
        m.add_nodal_load("G", at[round(x, 9)], FZ=-v)
    for x, v in lateral:
        m.add_nodal_load("G", at[round(x, 9)], FY=v)
    if axial:
        m.add_nodal_load("G", f"N{len(xs) - 1}", FX=axial)
    m.add_combination("ULS", {"G": 1.0}, basis="EN1990")
    if warping != "auto":
        for k, end in ((0, "i"), (len(xs) - 2, "j")):
            end = {"i": "j", "j": "i"}[end] if k in flip else end
            m.set_frame_design(f"F{k}", **{f"warping_{end}": warping})
    return m


def _run(m, code=None):
    a = Analysis(m).run()
    # equilibrium: reactions + loads = 0
    P = sum((np.array(l.values if hasattr(l, "values") else l.forces)[:3] for l in m.load_cases["G"].nodal),
            np.zeros(3))
    P[2] += sum(d.value * a.elements[d.frame].L for d in m.load_cases["G"].distributed)
    P = P + sum((np.eye(3)["XYZ".index(p.direction)] * p.value for p in m.load_cases["G"].point
                 if not p.moment), np.zeros(3))
    R = sum(a.reaction("G", n)[:3] for n, nd in m.nodes.items() if any(nd.restraint))
    assert np.abs(R + P).max() <= 1e-9 * max(np.abs(P).max(), 1.0)
    rep = check_members(a, code or EC3(eta=1.0))
    return {f: {c.name: c for c in r.checks} for f, r in rep.members.items()}


# --------------------------------------------------------------------- elastic theory, P385 Table C.1
GI, EI, L4, T0 = G * 57.6e-8, E * 0.562e-6, 4.0, 7.5
A = math.sqrt(EI / GI)


@pytest.mark.parametrize("al", [0.2, 0.5, 0.7])
def test_case_3_point_torque_free_warping(al):
    """[P385] Table C.1 Case 3: point torque at alpha L, both ends held against twist, free to warp."""
    ln, dT = _held_line([(al * L4, T0 * (1 - al), T0 * (1 - al)), (L4 - al * L4, -T0 * al, -T0 * al)],
                        EI, GI, (False, False))
    assert dT == 0.0
    k = sinh(al * L4 / A) / tanh(L4 / A) - cosh(al * L4 / A)
    for x in (0.0, 0.1 * L4, al * L4):
        Tt, B, phi = ln.at(x)
        assert Tt == pytest.approx(T0 * ((1 - al) + k * cosh(x / A)), rel=1e-10)
        assert B == pytest.approx(T0 * A * k * sinh(x / A), rel=1e-10, abs=1e-10)
        assert phi == pytest.approx(T0 * A / GI * ((1 - al) * x / A + k * sinh(x / A)), rel=1e-10, abs=1e-12)


def test_case_5_point_torque_warping_prevented():
    """[P385] Table C.1 Case 5 for x >= alpha L (K1, K2, K5 of the table foot), alpha = 0.3: the two
    end torques are not shared as by St Venant torsion alone."""
    al, l = 0.3, L4 / A
    c, s, cl = cosh(al * l), sinh(al * l), cosh(l)
    K1 = (((1 - c) / tanh(l) + (c - 1) / sinh(l) + s - al * l)
          / ((cl + c * cl - c - 1) / sinh(l) + (al - 1) * l - s))
    K2 = (c - 1) / (K1 * sinh(l)) + (c - cl + l * sinh(l)) / sinh(l)
    K5 = (1 - c) / (K1 * tanh(l)) + (1 - c * cl) / sinh(l)
    q = (c - 1) / K1 + c
    ln, dT = _held_line([(al * L4, T0 * (1 - al), T0 * (1 - al)), (L4 - al * L4, -T0 * al, -T0 * al)],
                        EI, GI, (True, True))
    assert abs(dT) > 0.01 * T0
    for x in (al * L4, 2.0, 3.0, L4):
        X = x / A
        Tt, B, phi = ln.at(x)
        assert Tt == pytest.approx(T0 * (K5 * sinh(X) + q * cosh(X) - 1) / (1 + 1 / K1), rel=1e-9, abs=1e-9)
        assert B == pytest.approx(T0 * A * (K5 * cosh(X) + q * sinh(X)) / (1 + 1 / K1), rel=1e-9)
        assert phi == pytest.approx(T0 * A / GI * (K2 + K5 * cosh(X) + q * sinh(X) - X) / (1 + 1 / K1),
                                    rel=1e-9, abs=1e-12)


def test_case_7_cantilever():
    """[P385] Table C.1 Case 7: torque at the tip, warping prevented at the support only."""
    ln, dT = _held_line([(1.0, T0, T0), (3.0, T0, T0)], EI, GI, (True, False))
    assert dT == pytest.approx(0.0, abs=1e-9)
    t = tanh(L4 / A)
    for x in (0.0, 0.5, 2.5, 4.0):
        X = x / A
        Tt, B, phi = ln.at(x)
        assert Tt == pytest.approx(T0 * (t * sinh(X) - cosh(X) + 1), rel=1e-10, abs=1e-10)
        assert B == pytest.approx(T0 * A * (t * cosh(X) - sinh(X)), rel=1e-10, abs=1e-10)
        assert phi == pytest.approx(T0 * A / GI * (t * (cosh(X) - 1) - sinh(X) + X), rel=1e-10, abs=1e-12)


def test_cases_4_6_and_9_uniform_torque():
    """[P385] Table C.1 Cases 4, 6 and 9: uniformly distributed torque with warping free, prevented,
    and prevented at one end."""
    seg, l = [(1.0, T0 / 2, T0 / 4), (3.0, T0 / 4, -T0 / 2)], L4 / A
    free, both, one = (_held_line(seg, EI, GI, f)[0] for f in ((False, False), (True, True), (True, False)))
    K10 = (l * l / 2 - 1 + 1 / cosh(l)) / (tanh(l) - l)
    for x in (0.0, 0.7, 1.0, 2.0, 3.5):
        X = x / A
        assert free.at(x)[1] == pytest.approx(EI * T0 / (GI * L4) * (-1 + cosh(X) - tanh(l / 2) * sinh(X)),
                                              rel=1e-9, abs=1e-9)
        assert both.at(x)[1] == pytest.approx(
            T0 * A / 2 * ((1 + cosh(l)) * cosh(X) / sinh(l) - 2 / l - sinh(X)), rel=1e-9)
        assert one.at(x)[1] == pytest.approx(
            T0 * A / l * (K10 * (-tanh(l) * cosh(X) + sinh(X)) + cosh(X) / cosh(l) - 1), rel=1e-9)


def test_long_member_without_overflow():
    """L = 2000 a: B = T a / 2 next to a torque in a very long member."""
    ln = TorsionLine([(1000 * A, T0 / 2, T0 / 2), (1000 * A, -T0 / 2, -T0 / 2)], EI, GI, (False, False))
    assert ln.at(1000 * A)[1] == pytest.approx(-T0 * A / 2, rel=1e-9)
    assert ln.at(500 * A)[0] == pytest.approx(T0 / 2, rel=1e-9)
    for bad in ([], [(0.0, 1.0, 1.0)]):
        with pytest.raises(ValueError, match="positive length"):
            TorsionLine(bad, EI, GI, (False, False))
    with pytest.raises(ValueError, match="must be positive"):
        TorsionLine([(1.0, 1.0, 1.0)], 0.0, GI, (False, False))


# --------------------------------------------------------------------- P385 worked examples
def _example_1(**kw):
    """[P385] Example 1: L = 4 m, 100 kN at 75 mm eccentricity at midspan, 0.97 kN/m."""
    return _beam(UKC73, 4.0, kw.pop("xs", [0.5]), torques=[(0.5, 7.5)], loads=[(0.5, 100.0)], w=0.97, **kw)


def test_p385_example_1():
    """[P385] Example 1: Tt = 1.78 kNm at the support, Mw = 21.1 kNm, My = 102 kNm at midspan, tau_t =
    26.6 MPa in the web, Vpl,T,Rd = 378 kN, interaction 0.14 + 0.33 + 0.04 = 0.51."""
    r = _run(_example_1())["F0"]
    v = r[BT].values
    assert r[BT].station == pytest.approx(2000.0)
    assert v["My"] == pytest.approx(102e6, rel=0.005)
    assert v["Mw"] == pytest.approx(21.1e6, rel=0.005)
    k = sinh(2 / A) / tanh(4 / A) - cosh(2 / A)                    # Table C.1 Case 3 at midspan
    assert v["phi"] == pytest.approx(7.5 * A / GI * (1 / A + k * sinh(2 / A)), rel=1e-6)
    assert v["My_Rd"] == pytest.approx(273e6, rel=0.005)
    assert v["Mpl_f_Rd"] == pytest.approx(64e6, rel=0.015)         # P385: half of Mpl,z,Rd = 128 kNm
    assert r[BT].ratio == pytest.approx(0.51, rel=0.0105)
    t = r["torsion"]
    assert t.station == 0.0 and t.values["Tt"] == pytest.approx(1.78e6, rel=0.005)
    assert t.values["Tw"] == pytest.approx(3.75e6 - t.values["Tt"], rel=1e-6)
    # the torsion check takes the thicker flange; the web stress of the example is tw / tf of it
    assert t.demand * 8.6 / 14.2 == pytest.approx(26.6, rel=0.005)
    assert r["shear V2"].capacity == pytest.approx(378e3, rel=0.005)
    assert r["shear V2"].demand == pytest.approx(52e3, rel=0.005)
    assert r[BU].ratio is not None                                 # step 3.3e


def test_p385_example_2():
    """[P385] Example 2: torques 1.0 kNm at 0.4 L and 0.8 L (L = 7.5 m) with 50 kN down and 3 kN
    sideways each, 2 kN/m: at the left wheel My = 133.5 kNm, Mz = 7.2 kNm, Mw = 2.28 kNm; Mpl,f,Rd = 50.8
    kNm, My,Rd = 692 kNm (fy = 265 MPa), Tt = 0.6 kNm at the right support."""
    m = _beam(UKB101, 7.5, [0.4, 0.8], fy=265e3, torques=[(0.4, 1.0), (0.8, 1.0)], w=2.0,
              loads=[(0.4, 50.0), (0.8, 50.0)], lateral=[(0.4, 3.0), (0.8, 3.0)])
    r = _run(m)
    v = r["F0"][BT].values
    assert r["F0"][BT].station == pytest.approx(3000.0)
    assert v["My"] == pytest.approx(133.5e6, rel=0.005)
    assert v["Mz"] == pytest.approx(7.2e6, rel=1e-6)
    assert v["Mw"] == pytest.approx(2.28e6, rel=0.005)
    assert v["Mpl_f_Rd"] == pytest.approx(50.8e6, rel=0.005)
    assert v["My_Rd"] == pytest.approx(692e6, rel=0.005)
    a, GI2 = math.sqrt(E * 1.81e-6 / (G * 101e-8)), G * 101e-8
    phi = 0.0
    for al in (0.4, 0.8):                                          # Table C.1 Case 3, superposed
        k = sinh(al * 7.5 / a) / tanh(7.5 / a) - cosh(al * 7.5 / a)
        phi += a / GI2 * ((1 - al) * 3.0 / a + k * sinh(3.0 / a))
    assert v["phi"] == pytest.approx(phi, rel=1e-6)
    assert v["Mz_total"] == pytest.approx(7.2e6 + phi * v["My"], rel=1e-6)
    assert r["F2"]["torsion"].values["Tt"] == pytest.approx(0.6e6, abs=0.05e6)      # one printed digit


def test_reduced_bending_resistance_en_1993_1_1_2022():
    """[EC3-22] (8.29): Mc,B,Rd = sqrt(1 - BEd / BRd) Mpl,Rd with BRd = 0.25 tf b^2 (h - tf) fy / gamma_M0.
    Without a minor axis moment the check is the same limit: the ratio is 1 for My = Mc,B,Rd."""
    from rafistruct.design import MemberData, StationForces
    from rafistruct.design.torsion import MemberTorsion, StationTorsion
    h, b, tf, fy = 254.1, 254.6, 14.2, 275.0
    BRd = 0.25 * tf * b ** 2 * (h - tf) * fy
    sec = {"name": "UKC73", "shape": "I", "dims": {k: v * 1e3 for k, v in UKC73.dims.items()}, "A": 9310.0,
           "J": 57.6e4, "Iw": 0.562e12, "I2": 3910e4, "I3": 11400e4, "Wpl3": 992e3, "Wpl2": 465e3,
           "Wel3": 898e3, "Wel2": 307e3}
    for share in (0.05, 0.3, 0.8):
        My = math.sqrt(1.0 - share) * 992e3 * fy
        st = StationForces("C", 0.0, np.array([0.0, 0.0, 0.0, 1e6, 0.0, My]))
        md = MemberData("F", 4000.0, sec, {"fy": fy, "E": 210e3, "G": 81e3}, FrameDesign(), ["C"], [st],
                        MemberTorsion(("F",), "free / free", {"C": 1e6},
                                      {("C", 0.0): StationTorsion(0.0, 1e6, share * BRd, 0.0)}))
        r = {c.name: c for c in EC3().check_member(md)}
        assert r[BT].ratio == pytest.approx(1.0, rel=1e-12)
        # (6.25), (6.26) with no St Venant torque: no reduction; the flanges carry Tw / (h - tf)
        assert r["shear V3"].demand == pytest.approx(2.0 * 1e6 / (h - tf))
        # with axial force: never above the linear criterion (C.8), never below without torsion
        for n in (0.05, 0.4):
            st.forces[:] = (-n * 9310.0 * fy, 0.0, 0.0, 1e6, 0.1 * 465e3 * fy, 0.3 * 992e3 * fy)
            c = {c.name: c for c in EC3().check_member(md)}[BT]
            assert c.values["load_ratio"] + share == pytest.approx(c.ratio)
            assert max(n, 0.3) + share < c.ratio <= n + 0.3 + 0.1 + share + 1e-12
            st.forces[:] = (0.0, 0.0, 0.0, 1e6, 0.0, My)


def test_load_ratio_is_on_the_6_2_9_1_limit():
    """The load ratio u of the axial + torsion check: the forces divided by u satisfy 6.2.9.1(2) for one
    axis with ratio 1, compared with the "axial + bending" check of step 3.3a (verified there with SCI
    P363 and P364): N / u and MN,y,Rd at N / u."""
    a, web = 0.25, 0.22
    for n, my in ((0.5, 0.5), (0.3, 0.2), (0.7, 0.05)):
        u = EC3._section_load_ratio(n, my, 0.0, a, web)
        assert (my / u) == pytest.approx((1 - n / u) / (1 - 0.5 * a), rel=1e-9)      # (6.36)
    assert EC3._section_load_ratio(0.0, 0.6, 0.0, a, web) == pytest.approx(0.6)
    assert EC3._section_load_ratio(0.1, 0.0, 0.6, a, web) == pytest.approx(0.6)      # (6.37)
    assert EC3._section_load_ratio(0.0, 0.0, 0.0, a, web) == 0.0
    assert EC3._section_load_ratio(1.2, 0.0, 0.0, a, web) == pytest.approx(1.2)


def test_load_ratio_agrees_with_the_axial_and_bending_check():
    """Forces N, My, Mz divided by the load ratio u give the ratio 1 in the "axial + bending" check of step
    3.3a (6.2.9.1, verified there with SCI P363 and P364), for small and large axial force."""
    from rafistruct.design import MemberData, StationForces
    sec = {"name": "UKC73", "shape": "I", "dims": {k: v * 1e3 for k, v in UKC73.dims.items()}, "A": 9310.0,
           "J": 57.6e4, "Wpl3": 992e3, "Wpl2": 465e3, "Wel3": 898e3, "Wel2": 307e3}
    hw_tw, code = (254.1 - 2 * 14.2) * 8.6, EC3(gamma_M0=1.1)
    a = min((9310.0 - 2 * 254.6 * 14.2) / 9310.0, 0.5)
    Npl, Mpl3, Mpl2 = (v * 275.0 / 1.1 for v in (9310.0, 992e3, 465e3))
    for n, my, mz in ((0.05, 0.5, 0.4), (0.2, 0.3, 0.4), (0.3, 0.3, 0.5), (0.6, 0.2, 0.2), (0.8, 0.0, 0.1),
                      (0.02, 0.9, 0.0), (0.16, 0.4, 0.2)):
        u = EC3._section_load_ratio(n, my, mz, a, hw_tw / 9310.0)
        st = StationForces("C", 0.0, np.array([-n * Npl, 0.0, 0.0, 0.0, mz * Mpl2, my * Mpl3]) / u)
        r = {c.name: c for c in code.check_member(
            MemberData("F", 4000.0, sec, {"fy": 275.0}, FrameDesign(), ["C"], [st]))}
        assert r["axial + bending"].ratio == pytest.approx(1.0, rel=1e-6), (n, my, mz)


# --------------------------------------------------------------------- members drawn as several frames
@pytest.mark.parametrize("warping", ["free", "fixed", "auto"])
def test_result_does_not_depend_on_the_subdivision(warping):
    """The largest torsion ratios of Example 1 drawn as 2, 4 or 5 frames, some from right to left, and
    as one frame with the load inside it, are the same. (A frame of its own would give B = 0.)"""
    ref = _run(_example_1(warping=warping))
    want = {n: max(r[n].ratio for r in ref.values()) for n in ("torsion", BT, "shear V2")}
    assert want[BT] > 0.3
    for xs, flip in (([0.25, 0.5, 0.75], (1, 3)), ([0.1, 0.5, 0.6, 0.9], (0, 4)), ([0.5], (1,))):
        r = _run(_example_1(warping=warping, xs=xs, flip=flip))
        # the station of the largest St Venant stress must be a station of both models
        for n in (want if warping == "free" else (BT,)):
            assert max(x[n].ratio for x in r.values()) == pytest.approx(want[n], rel=1e-7), (xs, n)
    m = _beam(UKC73, 4.0, [], w=0.97, warping=warping)
    m.add_point_load("G", "F0", "Z", -100.0, 0.5)
    m.add_point_load("G", "F0", "X", 7.5, 0.5, moment=True)
    assert _run(m)["F0"][BT].ratio == pytest.approx(want[BT], rel=1e-5)


def test_auto_is_the_least_favourable_of_the_end_conditions():
    """Ends not declared: at least the results of free and prevented warping, and the support bimoment of
    a beam prevented from warping at one end (P385 Case 7 theory; for St Venant stiffness -> 0 it is
    3 T L / 16, the propped cantilever), which neither of them gives."""
    r = {w: _run(_example_1(warping=w))["F0"] for w in ("free", "fixed", "auto")}
    for n in ("torsion", BT, "shear V2", "shear V3"):
        assert r["auto"][n].ratio >= max(r["free"][n].ratio, r["fixed"][n].ratio) * (1 - 1e-12)
    assert r["auto"]["torsion"].values["warping"] == "auto / auto"
    assert r["free"]["torsion"].values["B"] == pytest.approx(0.0, abs=1.0)       # both at the support
    assert r["auto"]["torsion"].station == 0.0 and r["auto"]["torsion"].values["B"] > r["fixed"][
        BT].values["B"]
    seg = [(2.0, T0 / 2, T0 / 2), (2.0, -T0 / 2, -T0 / 2)]
    ln, _ = _held_line(seg, EI, GI * 1e-6, (True, False))
    assert ln.at(0.0)[1] == pytest.approx(3 * T0 * L4 / 16, rel=1e-4)


def _inner_load(flip, warping_i="auto", warping_j="auto", **frame):
    """One frame of 4 m with a load and a torque inside it at 1.2 m from the left support."""
    m = _beam(UKC73, 4.0, [], warping="auto", flip=(0,) if flip else ())
    x = 0.7 if flip else 0.3
    m.add_point_load("G", "F0", "Z", -100.0, x)
    m.add_point_load("G", "F0", "X", 7.5, x, moment=True)
    if flip:
        warping_i, warping_j = warping_j, warping_i
    m.set_frame_design("F0", warping_i=warping_i, warping_j=warping_j)
    return m


@pytest.mark.parametrize("ends", [("free", "free"), ("fixed", "free"), ("free", "fixed"), ("auto", "auto")])
def test_direction_of_the_frame_does_not_matter(ends):
    """A frame drawn from right to left: the same values at the same points for an unsymmetric torque, with
    unsymmetric warping conditions; at every point |Tt| + |Tw| >= |T|, and B against Table C.1 Case 3."""
    from rafistruct.design import DesignUnits, StationForces, design_combinations
    from rafistruct.design.torsion import TorsionModel
    got = []
    for flip in (False, True):
        m = _inner_load(flip, *ends)
        an = Analysis(m).run()
        u, combos = DesignUnits.of("kN-m"), design_combinations(m, an, "EN1990")
        xs = [0.0, 0.5, 1.1, 2.0, 3.3, 4.0]
        pos = [4.0 - x if flip else x for x in xs]
        st = [StationForces("ULS", x * 1e3, an.frame_forces_at("ULS", "F0", x, relative=False) * 1e6)
              for x in pos]
        t = TorsionModel(an, combos, u).member("F0", st)
        assert t.frames == ("F0",)
        rows = [t.stations[("ULS", s.x)] for s in st]
        for s, r in zip(st, rows):
            assert r.Tt + r.Tw >= abs(s["T"]) * (1 - 1e-9) or "fixed" in ends
        got.append([(r.Tt, r.Tw, r.B, r.phi) for r in rows])
    np.testing.assert_allclose(got[0], got[1], rtol=1e-6, atol=1e-3)
    if ends == ("free", "free"):
        k = sinh(1.2 / A) / tanh(4.0 / A) - cosh(1.2 / A)
        for x, r in zip(xs[:3], got[0]):
            assert r[2] == pytest.approx(abs(7.5 * A * k * sinh(x / A)) * 1e9, rel=1e-5, abs=1.0)
            assert r[3] == pytest.approx(7.5 * A / GI * (0.7 * x / A + k * sinh(x / A)), rel=1e-5, abs=1e-9)
    if ends == ("fixed", "free"):                  # prevented at the left end only
        assert got[0][0][2] > 1e9 and got[0][-1][2] == pytest.approx(0.0, abs=1.0)
        assert got[0][0][0] == pytest.approx(0.0, abs=1.0)
        assert got[0][0][1] > 0.7 * 7.5e6          # the held end takes more than (1 - alpha) T


def test_linear_torque_rotation_and_missing_warping_constant():
    """Between two points of a linear torque diagram: the rotation of P385 Table C.1 Case 4, and Iw =
    Iz (h - tf)^2 / 4 (NCCI SN003b Eq. (4)) when the section does not give it."""
    ln, l = TorsionLine([(1.0, T0 / 2, T0 / 4), (3.0, T0 / 4, -T0 / 2)], EI, GI, (False, False)), L4 / A
    for x in (0.4, 1.7, 3.1):
        X = x / A
        assert ln.at(x)[2] == pytest.approx(T0 * A * A / (GI * L4) * (
            (x * L4 - x * x) / (2 * A * A) + cosh(X) - tanh(l / 2) * sinh(X) - 1), rel=1e-9)
        assert ln.at(x)[0] == pytest.approx(T0 * A / L4 * (l / 2 - X + sinh(X) - tanh(l / 2) * cosh(X)), rel=1e-9)
        assert ln.st_venant_rotation(x) == pytest.approx(T0 / GI * (x / 2 - x * x / (2 * L4)), rel=1e-12)
    import dataclasses
    given = dataclasses.replace(UKC73, Iw=3910e-8 * (0.2541 - 0.0142) ** 2 / 4)
    r = [_run(_beam(s, 4.0, [0.5], torques=[(0.5, 7.5)], loads=[(0.5, 100.0)]))["F0"][BT]
         for s in (given, dataclasses.replace(UKC73, Iw=None))]
    assert r[0].values["Mw"] == pytest.approx(r[1].values["Mw"], rel=1e-12)


def test_axial_force_with_torsion():
    """Compression, major axis moment and bimoment of a member, gamma_M0 = 1.1: for n above the flat part
    of (6.36) and no minor axis moment the load ratio is n + (1 - 0.5 a) My / Mpl,y,Rd (from (6.36) by hand),
    plus Mw / Mpl,f,Rd. The torque without a bending moment at the end: My = 0, only n."""
    m = _beam(UKC73, 4.0, [0.5], torques=[(0.5, 2.0)], axial=-1000.0, warping="auto")
    m.add_nodal_load("G", "N0", MY=60.0)
    r = _run(m, EC3(eta=1.0, gamma_M0=1.1))["F0"][BT]
    v = r.values
    n, a = 1000 / (93.1e-4 * 275e3 / 1.1), (93.1e2 - 2 * 254.6 * 14.2) / 93.1e2
    assert r.station == 0.0 and v["My"] == pytest.approx(60e6) and v["N"] == pytest.approx(1000e3)
    assert v["phi"] == pytest.approx(0.0, abs=1e-12) and v["gamma_M0"] == 1.1 and v["Mw"] > 0.0
    u = n + (1 - 0.5 * a) * 60 / (992e-6 * 275e3 / 1.1)
    assert v["load_ratio"] == pytest.approx(u, rel=1e-6)
    assert r.ratio == pytest.approx(u + v["Mw"] / (14.2 * 254.6 ** 2 / 4 * 275 / 1.1), rel=1e-6)
    assert r.combination == "ULS" and "(C.8)" in r.clause


def test_a_member_across_the_joint_changes_nothing():
    """Only frames in the straight line belong to the chain, not one that frames in from the side."""
    want = _run(_example_1(warping="auto"))
    m = _example_1(warping="auto")
    m.add_node("X", 2.0, 0.0, -3.0)
    m.add_frame("H", "N1", "X", "UKC73")                          # hangs free, no load
    r = _run(m)
    assert r["F0"][BT].ratio == pytest.approx(want["F0"][BT].ratio, rel=1e-9)
    assert "torsion" not in r["H"]


def test_factored_component_of_an_envelope():
    """An envelope component with a factor: forces, bimoment and rotation all scale (governing in F0 and in
    F1, whose rotation starts from the joint)."""
    for frame, flip in (("F0", ()), ("F0", (0,)), ("F1", ())):
        _factored(frame, flip)


def _factored(frame, flip):
    m = _example_1(flip=flip)
    m.add_combination("ENV", {"G": 1.5}, kind="envelope", basis="EN1990")
    r = {c.combination: c for n in ("ENV", "ULS")
         for c in check_members(Analysis(m).run(), EC3(), combinations=[n]).members[frame].checks if c.name == BT}
    a, b = r.values()
    a, b = (a, b) if a.values["B"] > b.values["B"] else (b, a)
    assert a.values["B"] == pytest.approx(1.5 * b.values["B"], rel=1e-9)
    assert a.values["phi"] == pytest.approx(1.5 * b.values["phi"], rel=1e-9)


def test_torsion_release_at_the_start():
    """A frame released for torsion at end i carries no torque and turns with its other end: the phi
    of a frame with the torque in it is taken from that end."""
    m = _beam(UKC73, 4.0, [0.5], torques=[(0.5, 7.5)], loads=[(0.5, 100.0)], warping="free")
    m.frames["F0"].release_i = (False, False, False, True, False, False)
    m.add_point_load("G", "F0", "X", 1.0, 0.5, moment=True)
    r = _run(m)
    # the whole torque goes to the right support: phi at the joint from both frames
    a, b = r["F0"][BT], r["F1"][BT]
    assert a.values["phi"] == pytest.approx(b.values["phi"], rel=1e-6) and a.values["phi"] > 0.1


def test_partial_factor():
    """gamma_M0 divides every resistance of the torsion checks."""
    one, two = (_run(_example_1(), EC3(eta=1.0, gamma_M0=g))["F0"] for g in (1.0, 1.25))
    v1, v2 = one[BT].values, two[BT].values
    assert v2["Mpl_f_Rd"] == pytest.approx(v1["Mpl_f_Rd"] / 1.25)
    want = (v1["My"] / v1["My_Rd"] * 1.25) ** 2 + 1.25 * (v1["Mz_total"] / (465e-6 * 275e9) + v1["Mw"] / v1[
        "Mpl_f_Rd"])
    assert two[BT].ratio == pytest.approx(want, rel=1e-9)
    assert two["torsion"].ratio == pytest.approx(1.25 * one["torsion"].ratio)


def test_unknown_warping_condition_is_not_supported():
    """A line of frames that changes its section, or its section angle, at a joint: refused until the end
    is declared, on both sides. A torsion release ends the member."""
    m = _example_1(warping="auto", xs=[0.25, 0.5])
    other = _section("OTHER", 254.1, 254.6, 8.6, 14.2, 12.7, 93.1, 11400, 3910, 57.6, 0.562, 992, 465, 898, 307)
    m.add_section(other)
    m.frames["F2"].section = "OTHER"
    r = _run(m)
    for f in ("F0", "F1", "F2"):
        assert r[f]["torsion"].status == NOT_SUPPORTED and BT not in r[f]
        assert "warping condition there is not known" in r[f]["torsion"].reason
    assert "'F1' continues in a straight line at node 'N2' with section 'OTHER' ('F2')" in r["F0"][
        "torsion"].reason and "FrameDesign.warping_j" in r["F0"]["torsion"].reason
    m.set_frame_design("F1", warping_j="fixed")
    r = _run(m)
    assert all(r[f][BT].ratio is not None for f in r)
    assert r["F0"]["torsion"].values["warping"] == "auto / fixed"
    assert r["F2"]["torsion"].values["warping"] == "fixed / auto"
    m.frames["F2"].section = "UKC73"
    m.set_frame_design("F1", FrameDesign())
    m.frames["F2"].angle = 90.0
    assert "another section angle" in _run(m)["F2"]["torsion"].reason
    m.add_node("X", 6.0, 0.0, 0.0, restraint=(True,) * 6)         # two frames beyond the joint
    m.add_frame("F9", "N2", "X", "UKC73")
    assert "with several frames" in _run(m)["F1"]["torsion"].reason
    del m.frames["F9"], m.nodes["X"]
    m.frames["F2"].angle = 180.0                                  # the same section
    assert _run(m)["F2"]["torsion"].ratio is not None


def test_release_ends_the_member():
    """Two spans hinged at the middle support: the flanges are interrupted, so the torque in one span gives
    no bimoment in the other."""
    def two_spans(release):
        m = _beam(UKC73, 8.0, [0.25, 0.5], torques=[(0.25, 7.5)], warping="free")
        m.nodes["N2"].restraint = (False, True, True, True, False, False)
        if release:
            m.frames["F2"].release_i = (False, False, False, False, True, True)
        return _run(m)["F2"]
    assert "torsion" not in two_spans(True)
    r = two_spans(False)                       # continuous: T = 0 in the second span, B is not
    assert r[BT].values["Mw"] > 0.0 and r["torsion"].values["T"] == pytest.approx(0.0, abs=1.0)
    assert r["torsion"].values["Tt"] == pytest.approx(r["torsion"].values["Tw"], rel=1e-6)


# --------------------------------------------------------------------- classes, shear, scope
def test_class_3_elastic_stress():
    """Class 3: stress at the flange tip N/A + My/Wel,y + (Mz + phi My)/Wel,z + Mw / (tf b^2 / 6) (P385 section
    3.1.1), against the stress put together from the P385 Case 3 formulas."""
    s = _section("SLIM", 250.0, 254.6, 10.0, 11.0, 0.0, 78.8, 9300, 3030, 30.0, 0.432, 830, 360, 744, 238)
    m = _beam(s, 4.0, [0.5], torques=[(0.5, 3.0)], loads=[(0.5, 80.0)], axial=100.0)
    c = _run(m)["F0"][BT]
    a, gi = math.sqrt(E * 0.432e-6 / (G * 30e-8)), G * 30e-8
    k = sinh(2 / a) / tanh(4 / a) - cosh(2 / a)
    B, phi = -3.0 * a * k * sinh(2 / a), 3.0 * a / gi * (1 / a + k * sinh(2 / a))
    want = 100 / 78.8e-4 + 80 / 744e-6 + phi * 80 / 238e-6 + B / 0.239 / (0.011 * 0.2546 ** 2 / 6)
    assert c.values["class"] == 3.0
    assert c.demand == pytest.approx(want / 1e3, rel=1e-6)
    assert c.ratio == pytest.approx(want / 275e3, rel=1e-6)
    assert c.capacity == pytest.approx(275.0) and c.quantity == "stress" and c.combination == "ULS"
    c2 = _run(m, EC3(gamma_M0=1.1))["F0"][BT]
    assert c2.ratio == pytest.approx(1.1 * c.ratio) and c2.capacity == pytest.approx(250.0)
    # class 3 with high shear is not supported (6.2.8(3) is not either)
    m = _beam(s, 1.0, [0.5], torques=[(0.5, 1.0)], loads=[(0.5, 500.0)])
    r = _run(m)["F0"][BT]
    assert r.status == NOT_SUPPORTED and "class 3" in r.reason and r.combination == "ULS"


def _shear_model(**kw):
    return _beam(UKC73, 1.0, [0.5], torques=[(0.5, kw.pop("T", 4.0))], **kw)


def test_scope_with_high_shear_and_class_4():
    # web shear above 0.5 Vpl,T,Rd without axial force: My,V,Rd of 6.2.8(5) in the interaction
    r = _run(_shear_model(loads=[(0.5, 600.0)]))["F0"]
    assert r["bending M3"].clause.startswith("6.2.8(5)") and r[BT].values["My_Rd"] < 272e6
    v = r["bending M3"].values                      # rho with Vpl,T,Rd (6.26), 6.2.8(4)
    assert v["rho"] == pytest.approx((2 * 300e3 / v["Vpl_Rd"] - 1) ** 2, rel=1e-9)
    assert v["Vpl_Rd"] == pytest.approx(406.8e3, rel=1e-3)       # Tt = 0 at midspan (symmetry)
    assert r["shear V2"].station == 0.0 and r["shear V2"].capacity < 406e3         # Tt at the support
    r = _run(_shear_model(loads=[(0.5, 600.0)], axial=50.0))["F0"]
    assert r[BT].status == NOT_SUPPORTED and "axial force" in r[BT].reason
    r = _run(_shear_model(loads=[(0.5, 100.0)], lateral=[(0.5, 1500.0)]))["F0"]
    assert r[BT].status == NOT_SUPPORTED and "parallel to the flanges" in r[BT].reason
    # class 4 flanges
    s = _section("C4", 200.0, 400.0, 10.0, 6.0, 0.0, 66.8, 5000, 6400, 10.0, 0.6, 550, 480, 500, 320)
    r = _run(_beam(s, 4.0, [0.5], torques=[(0.5, 0.5)], loads=[(0.5, 10.0)]))["F0"]
    assert r[BT].status == NOT_SUPPORTED and "class 4" in r[BT].reason
    # St Venant stress above 1.25 fy / sqrt(3): fails, and no shear resistance is reported
    s = _section("THIN", 200.0, 100.0, 10.0, 10.0, 0.0, 38.0, 2500, 170, 13.0, 1e-6, 290, 55, 250, 34)
    r = _run(_beam(s, 4.0, [0.5], torques=[(0.5, 10.0)], loads=[(0.5, 1.0)]))["F0"]
    assert r["torsion"].ratio > 1.25 and r["shear V2"].status == NOT_SUPPORTED


def test_member_without_torque_is_unchanged():
    """No torque: no torsion, bending + torsion or buckling + torsion record, and no reduced shear."""
    r = _run(_beam(UKC73, 4.0, [0.5], loads=[(0.5, 100.0)], warping="auto"))["F0"]
    assert not {"torsion", BT, BU} & set(r)
    assert "6.2.7" not in r["shear V2"].clause
    assert r["shear V2"].capacity == pytest.approx(406e3, rel=0.005)       # [P385] Example 1, Vpl,Rd


def test_warping_fields():
    """FrameDesign.warping_i / warping_j: validated, saved in JSON; files without them open as auto."""
    m = _example_1(warping="fixed")
    d = m.to_dict()
    assert d["frame_design"]["F0"]["warping_i"] == "fixed" and d["frame_design"]["F0"]["warping_j"] == "auto"
    assert Model.from_dict(d).frame_design["F0"].warping_i == "fixed"
    del d["frame_design"]["F0"]["warping_i"], d["frame_design"]["F0"]["warping_j"]
    assert Model.from_dict(d).frame_design["F0"] == FrameDesign()
    with pytest.raises(ValueError, match="Frame 'F0' design data: warping_i 'yes' is not one of"):
        m.set_frame_design("F0", warping_i="yes")


def test_warping_in_the_interface():
    """The interface shows and assigns the warping conditions and lists them in a table."""
    from rafistruct.gui import design_data as DD
    from rafistruct.gui.document import Document
    from rafistruct.gui.results import build_table
    doc = Document(_example_1(warping="free"))
    cur = DD.common_design(doc.model, ["F0", "F1"])
    assert cur["warping_i"] is DD.VARIES and cur["warping_j"] is DD.VARIES
    with doc.edit():
        DD.assign_design(doc.model, ["F0"], {**cur, "warping_j": "fixed"})
    assert (doc.model.frame_design["F0"].warping_i, doc.model.frame_design["F0"].warping_j) == ("free", "fixed")
    assert build_table(doc, "Frame warping conditions") == (
        ["Frame", "Warping end I", "Warping end J"],
        [["F0", "Free", "Prevented"], ["F1", "Not known (less favourable case)", "Free"]])
