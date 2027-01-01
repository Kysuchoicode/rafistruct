"""EN 1993-1-1 checks, step 3.3a: classification and cross-section resistance (design/ec3.py).

References (all published; none of the reference values below is computed by RafiStruct):

[P364] SCI P364 "Steel Building Design: Worked Examples - Open Sections", The Steel Construction
       Institute, 2009 (in accordance with Eurocodes and the UK National Annexes; free download from
       steelconstruction.info). Examples 2, 5, 9, 11 and 12, sheet numbers quoted per test.
[P363] SCI P363 "Steel Building Design: Design Data" ("Blue Book"), SCI / Tata Steel / BCSA,
       reprinted March 2015. Section property tables (pages B-2/B-3 for UKB, B-8/B-9 for UKC),
       "Axial force & bending" tables (pages C-166 ff. for S275, D-... for S355) and "Web bearing
       and buckling" tables (Vc,Rd column). Resistances there are rounded to 3 significant figures
       and computed from exact section properties, so they are compared within 1 %.
[UKB74] U. Ubani, "Design of Steel Beams for Combined Bending and Shear", structville.com, September 2020: 406x178x74 UKB S275,
       span 1.5 m, 900 kN in the middle, high shear, 6.2.8(5).
[SOF13] SOFiSTiK AG, Verification Manual, Service Pack 2026-7, benchmark DCE-EN13 "Design of a
       Steel I-section for Bending and Shear", Table 2 page 4 (reference column, shear areas from
       Schneider, "Bautabellen fuer Ingenieure", 21st edition 2014); pages 5 to 7: high shear, 6.2.8(3).

Both SCI publications use the UK National Annex values gamma_M0 = 1.0 and eta = 1.0 (BS EN
1993-1-5 NA.2.4), so these tests set eta = 1.0. Section properties are those printed in the
examples (or in the P363 tables), not the RafiStruct section library.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces, check_members
from rafistruct.design.ec3 import EC3, IGeometry, classify, epsilon
from rafistruct.model import PINNED, FrameDesign

UK = EC3(gamma_M0=1.0, eta=1.0)      # UK National Annex values used by [P364] and [P363]


def _sec(h, b, tw, tf, r, A, Wpl3, Wel3, Wpl2, Wel2, J=1.0e6, name="S"):
    """Section dict in mm as DesignUnits.section() returns it."""
    return {"name": name, "shape": "I", "A": A, "Wpl3": Wpl3, "Wel3": Wel3, "Wpl2": Wpl2,
            "Wel2": Wel2, "J": J, "dims": {"depth": h, "flange_width": b, "flange_thickness": tf,
                                          "web_thickness": tw, "root_radius": r}}


def _run(sec, fy, *forces, code=UK):
    """Checks of one member with the given stations: forces (P, V2, V3, T, M2, M3) in N, N mm."""
    st = [StationForces("C", 100.0 * k, np.array(f, dtype=float)) for k, f in enumerate(forces)]
    md = MemberData("F1", 1000.0, sec, {"name": "steel", "fy": fy}, FrameDesign(), ["C"], st)
    return {c.name: c for c in code.check_member(md)}


def _geom(sec):
    d = sec["dims"]
    return IGeometry(d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"],
                     d["root_radius"])


kN, kNm = 1e3, 1e6

# [P364] section properties as printed in the examples (P363 tables), mm units
UKB_533_210_92 = _sec(533.1, 209.3, 10.1, 15.6, 12.7, 117e2, 2360e3, 2070e3, 355e3, 228e3)
UKC_305_305_97 = _sec(307.9, 305.3, 9.9, 15.4, 15.2, 123e2, 1590e3, 1450e3, 726e3, 476e3)
UKC_356_368_129 = _sec(355.6, 368.6, 10.4, 17.5, 15.2, 164e2, 2480e3, 2260e3, 1200e3, 793e3)
UKC_203_203_46 = _sec(203.2, 203.6, 7.2, 11.0, 10.2, 58.7e2, 497e3, 450e3, 231e3, 152e3)
UKB_457_191_67 = _sec(453.4, 189.9, 8.5, 12.7, 10.2, 85.5e2, 1470e3, 1300e3, 237e3, 153e3)


# --------------------------------------------------------------------------- classification
def test_epsilon_table_5_2():
    # [P364] Ex. 2 sheet 4 (S275: 0.92), Ex. 5 sheet 3 (S355: 0.81), Ex. 9 sheet 2 (fy 345: 0.83)
    assert epsilon(275) == pytest.approx(0.92, abs=0.005)
    assert epsilon(355) == pytest.approx(0.81, abs=0.005)
    assert epsilon(345) == pytest.approx(0.83, abs=0.005)


def test_classification_p364_example_2_class_1_bending():
    """[P364] Example 2 sheet 4: 533x210x92 UKB S275, flange c/t = 5.57 (class 1), web in bending
    c/t = 47.18 (class 1)."""
    c = classify(_geom(UKB_533_210_92), 275.0, 117e2, 0.0, True, False)
    assert c.flange_ct == pytest.approx(5.57, rel=0.01)
    assert c.web_ct == pytest.approx(47.18, rel=0.01)
    assert (c.flange, c.web, c.cls) == (1, 1, 1)


def test_classification_p364_example_5_class_3_flange():
    """[P364] Example 5 sheets 3-4: 305x305x97 UKC S355, flange c/t = 8.6 between 10 eps = 8.1
    and 14 eps = 11.3 (class 3); web c/t = 24.92 (class 1); section class 3."""
    c = classify(_geom(UKC_305_305_97), 355.0, 123e2, 0.0, True, False)
    assert c.flange_ct == pytest.approx(8.6, rel=0.01)
    assert c.web_ct == pytest.approx(24.92, rel=0.01)
    assert (c.flange, c.web, c.cls) == (3, 1, 3)


def test_classification_p364_example_9_compression():
    """[P364] Example 9 sheets 2-3: 356x368x129 UKC, fy = 345, pure compression: flange c/t 9.37
    (class 3), web c/t = 27.90 between 33 eps = 27.39 and 38 eps = 31.54 (class 2)."""
    c = classify(_geom(UKC_356_368_129), 345.0, 164e2, 3500 * kN, False, False)
    assert c.flange_ct == pytest.approx(9.37, rel=0.01)
    assert c.web_ct == pytest.approx(27.90, rel=0.01)
    assert (c.flange, c.web, c.cls) == (3, 2, 3)


def test_classification_p364_example_11_bending_and_compression():
    """[P364] Example 11 sheets 2-3: 203x203x46 UKC S275, NEd = 590 kN with bending: alpha = 1.43
    limited to 1.0, class 1 limit 396 eps / (13 alpha - 1) = 30.36 > c/t = 22.33; flange c/t = 8
    (class 1)."""
    c = classify(_geom(UKC_203_203_46), 275.0, 58.7e2, 590 * kN, True, True)
    assert c.alpha == 1.0
    assert c.web_ct == pytest.approx(22.33, rel=0.01)
    assert c.flange_ct == pytest.approx(8.0, rel=0.01)
    assert c.cls == 1


def test_classification_p364_example_12_class_3_web():
    """[P364] Example 12 sheets 3-4: 457x191x67 UKB S355, NEd = 1100 kN with major axis bending:
    alpha = 0.95, class 2 limit 32.54 < c/t = 47.95; psi = -0.28, class 3 limit 58.90: web class 3;
    flange c/t = 6.34 (class 1)."""
    c = classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 1100 * kN, True, False)
    assert c.alpha == pytest.approx(0.95, abs=0.005)
    assert c.psi == pytest.approx(-0.28, abs=0.005)
    assert c.web_ct == pytest.approx(47.95, rel=0.01)
    assert c.flange_ct == pytest.approx(6.34, rel=0.01)
    assert (c.flange, c.web, c.cls) == (1, 3, 3)


# [P363] "Axial force & bending" tables: n = NEd/Npl,Rd up to which the section is class 2 / 3
# (P363 dimensions, pages B-2 and B-8).
P363_CLASS_LIMITS = [
    # section, fy, class 2 limit, class 3 limit
    (UKB_533_210_92, 275.0, 0.217, 0.734),
    (UKB_533_210_92, 355.0, 0.150, 0.586),
    (UKB_457_191_67, 275.0, 0.205, 0.714),
    (UKB_457_191_67, 355.0, 0.139, 0.569),
]


@pytest.mark.parametrize("sec,fy,n2,n3", P363_CLASS_LIMITS)
def test_class_limits_under_axial_force_p363(sec, fy, n2, n3):
    """Class 2 and class 3 limits of n under compression + major axis bending, within 1 % on n."""
    g, A = _geom(sec), sec["A"]

    def cls(n):
        return classify(g, fy, A, n * A * fy, True, False).cls

    assert cls(0.99 * n2) == 2 and cls(1.01 * n2) == 3
    assert cls(0.99 * n3) == 3 and cls(1.01 * n3) == 4


@pytest.mark.parametrize("sec,fy", [(UKC_203_203_46, 275.0), (UKC_203_203_46, 355.0)])
def test_class_1_or_2_at_any_axial_force_p363(sec, fy):
    """[P363] axial force & bending tables, 203x203x46 UKC: Class 2 limit "1.00" (S275 and S355,
    the section stays class 1 or 2 up to n = 1)."""
    g, A = _geom(sec), sec["A"]
    assert all(classify(g, fy, A, n * A * fy, True, True).cls <= 2 for n in np.linspace(0, 1, 21))


def test_web_tension_and_pure_bending_limits():
    """Table 5.2 sheet 1 itself: pure bending limits 72 / 83 / 124 eps are reached for alpha = 0.5,
    psi = -1 (no axial force), and a web in tension (alpha <= 0) is not a compression part."""
    eps = epsilon(355.0)
    for ct, expected in ((72 * eps * 0.999, 1), (72 * eps * 1.001, 2), (83 * eps * 1.001, 3),
                         (124 * eps * 0.999, 3), (124 * eps * 1.001, 4)):
        tw = 10.0
        g = IGeometry(h=ct * tw + 2 * 15.0, b=150.0, tf=15.0, tw=tw, r=0.0)
        assert classify(g, 355.0, 1e4, 0.0, True, False).web == expected
    g = IGeometry(h=1030.0, b=150.0, tf=15.0, tw=6.0, r=0.0)           # c/t = 166.7: class 4
    assert classify(g, 355.0, 1e4, 0.0, True, False).web == 4
    big_tension = -2.0 * 355.0 * 6.0 * 1000.0
    assert classify(g, 355.0, 1e4, big_tension, True, False).web == 1
    assert classify(g, 355.0, 1e4, 0.0, False, True).web == 1         # minor axis bending only


# ----------------------------------------------------------------------- section resistance
def test_p364_example_2_shear_and_bending():
    """[P364] Example 2 sheets 4-6: Av = 5723.6 mm2 (> hw tw = 5069.2), Vc,Rd = 909 kN, VEd/Vc,Rd =
    0.30; hw/tw = 49.7 < 72 eps/eta = 66.2 (no shear buckling); at mid-span Vc,Ed = 62.5 kN <
    Vc,Rd/2, Mc,Rd = Mpl,Rd = 649.0 kNm, MEd/Mc,Rd = 0.83."""
    assert UK.shear_area_v2(_geom(UKB_533_210_92), 117e2, 275.0) == pytest.approx(5723.6, rel=1e-3)
    r = _run(UKB_533_210_92, 275.0, (0, 269.5 * kN, 0, 0, 0, 0), (0, 62.5 * kN, 0, 0, 0, 539.5 * kNm))
    assert r["shear V2"].capacity == pytest.approx(909 * kN, rel=0.005)
    assert r["shear V2"].ratio == pytest.approx(0.30, abs=0.005)
    assert r["shear V2"].values["hw/tw"] == pytest.approx(49.7, rel=0.005)
    assert r["bending M3"].capacity == pytest.approx(649.0 * kNm, rel=0.001)
    assert r["bending M3"].ratio == pytest.approx(0.83, abs=0.005)
    assert r["bending M3"].values["class"] == 1.0
    assert "VEd <= 0.5 Vpl,Rd" in r["bending M3"].clause


def test_p364_example_5_class_3_bending_and_shear():
    """[P364] Example 5 sheets 4-5: Av = 3517.38 mm2, Vc,Rd = 721 kN, ratio 0.31 at A
    (VEd = 225 kN < Vc,Rd/2: no reduction); class 3: Mc,Rd = Wel,y fy = 515 kNm, MA,Ed/Mc,Rd = 0.64."""
    r = _run(UKC_305_305_97, 355.0, (0, 225 * kN, 0, 0, 0, 330 * kNm))
    assert r["shear V2"].values["Av"] == pytest.approx(3517.38, rel=1e-3)
    assert r["shear V2"].capacity == pytest.approx(721 * kN, rel=0.005)
    assert r["shear V2"].ratio == pytest.approx(0.31, abs=0.005)
    assert r["bending M3"].capacity == pytest.approx(515 * kNm, rel=0.005)
    assert r["bending M3"].ratio == pytest.approx(0.64, abs=0.005)
    assert r["bending M3"].values["class"] == 3.0


def test_p364_example_9_compression_class_3():
    """[P364] Example 9 sheet 3: Nc,Rd = A fy / gamma_M0 = 5658 kN, NEd/Nc,Rd = 0.62."""
    r = _run(UKC_356_368_129, 345.0, (-3500 * kN, 0, 0, 0, 0, 0))
    assert r["compression"].capacity == pytest.approx(5658 * kN, rel=0.001)
    assert r["compression"].ratio == pytest.approx(0.62, abs=0.005)
    assert r["compression"].values["class"] == 3.0
    assert "tension" not in r and "axial + bending" not in r


def test_p364_example_11_biaxial_bending_and_compression():
    """[P364] Example 11 sheets 3-5: Nc,Rd = 1614.3 kN (ratio 0.37); n = 0.37, a = 0.24,
    MN,y,Rd = 97.9 kNm, MN,z,Rd = 61.6 kNm (n > a), beta = 5n = 1.85, criterion (6.41)
    (30/97.9)^2 + (1/61.6)^1.85, printed as 0.09 (rounded)."""
    r = _run(UKC_203_203_46, 275.0, (-590 * kN, 0, 0, 0, 1 * kNm, 30 * kNm))
    assert r["compression"].capacity == pytest.approx(1614.3 * kN, rel=1e-4)
    assert r["compression"].ratio == pytest.approx(0.37, abs=0.005)
    v = r["axial + bending"].values
    assert v["n"] == pytest.approx(0.37, abs=0.005)
    assert v["a"] == pytest.approx(0.24, abs=0.005)
    assert v["MN_y_Rd"] == pytest.approx(97.9 * kNm, rel=0.005)
    assert v["MN_z_Rd"] == pytest.approx(61.6 * kNm, rel=0.005)
    # printed beta = 5 x 0.37 = 1.85 uses n rounded to two decimals (+-0.005, so beta +-0.025)
    assert v["beta_641"] == pytest.approx(5.0 * v["n"], rel=1e-12)
    assert v["beta_641"] == pytest.approx(1.85, abs=0.025)
    published = (30 / 97.9) ** 2 + (1 / 61.6) ** 1.85
    assert r["axial + bending"].ratio == pytest.approx(published, rel=0.01)
    assert round(r["axial + bending"].ratio, 2) == 0.09
    assert r["axial + bending"].clause.startswith("6.2.9.1(6) (6.41)")


def test_p364_example_12_class_3_bending_and_compression():
    """[P364] Example 12 sheets 4-5: Av = 4094 mm2 (sheet 5 first prints 4024, a typo: the next line
    and Vpl,Rd use 4094), Vpl,Rd = 839 kN, VEd = 51.4 kN (ratio 0.06); VB,Ed = 46 kN < Vpl,Rd/2;
    class 3: sigma_x,Ed = NEd/A + MEd/Wel,y = 241 N/mm2 < fy = 355 N/mm2 (6.42)."""
    r = _run(UKB_457_191_67, 355.0, (0, 51.4 * kN, 0, 0, 0, 0),
             (-1100 * kN, 46.0 * kN, 0, 0, 0, 146.1 * kNm))
    assert r["shear V2"].values["Av"] == pytest.approx(4094, rel=1e-3)
    assert r["shear V2"].capacity == pytest.approx(839 * kN, rel=0.005)
    assert r["shear V2"].ratio == pytest.approx(0.06, abs=0.005)
    ab = r["axial + bending"]
    assert ab.values["class"] == 3.0
    assert ab.demand == pytest.approx(241, rel=0.005)
    assert ab.capacity == pytest.approx(355, rel=1e-12)
    assert ab.clause == "6.2.9.2(1) (6.42)"


# [P363] axial force & bending tables, 203x203x46 UKC: Npl,Rd and MN,y,Rd, MN,z,Rd (kNm) at
# n = 0.0, 0.1, ..., 0.9 (n = 1.0 gives 0)
P363_MN = {
    275.0: (1610, [137, 137, 124, 109, 93.1, 77.6, 62.1, 46.6, 31.0, 15.5],
            [63.5, 63.5, 63.5, 63.0, 60.6, 55.9, 49.1, 40.1, 28.9, 15.5]),
    355.0: (2080, [177, 177, 160, 140, 120, 100, 80.1, 60.1, 40.1, 20.0],
            [81.9, 81.9, 81.9, 81.4, 78.2, 72.2, 63.4, 51.8, 37.3, 20.1]),
}


@pytest.mark.parametrize("fy", [275.0, 355.0])
def test_reduced_moment_resistance_p363_203x203x46(fy):
    """MN,y,Rd (6.2.9.1(4), (6.36)) and MN,z,Rd ((6.37), (6.38)) against the Blue Book table, 1 %."""
    npl, mny, mnz = P363_MN[fy]
    Npl = UKC_203_203_46["A"] * fy
    assert Npl == pytest.approx(npl * kN, rel=0.005)
    for k, n in enumerate(np.arange(0.0, 1.0, 0.1)):
        P = -n * Npl if n > 0 else 0.0
        ry = _run(UKC_203_203_46, fy, (P, 0, 0, 0, 0, 1 * kNm))
        rz = _run(UKC_203_203_46, fy, (P, 0, 0, 0, 1 * kNm, 0))
        if n == 0.0:
            cy, cz = ry["bending M3"].capacity, rz["bending M2"].capacity
        else:
            cy, cz = ry["axial + bending"].capacity, rz["axial + bending"].capacity
        assert cy == pytest.approx(mny[k] * kNm, rel=0.01), (fy, n)
        assert cz == pytest.approx(mnz[k] * kNm, rel=0.01), (fy, n)


@pytest.mark.parametrize("fy", [275.0, 355.0])
def test_tension_gross_section_p363(fy):
    """[P363] note 10: the axial force & bending tables also apply to tension; Npl,Rd = A fy
    (203x203x46: 1610 / 2080 kN; 533x210x92: 3220 / 4150 kN). The net section is not checked
    and the check says so."""
    for sec, npl in ((UKC_203_203_46, {275.0: 1610, 355.0: 2080}),
                     (UKB_533_210_92, {275.0: 3220, 355.0: 4150})):
        r = _run(sec, fy, (500 * kN, 0, 0, 0, 0, 0))
        assert r["tension"].capacity == pytest.approx(npl[fy] * kN, rel=0.005)
        assert "net section 6.2.3(2)b not checked" in r["tension"].clause
        assert "compression" not in r


@pytest.mark.parametrize("sec,fy,mcy,mcz", [
    (UKB_533_210_92, 275.0, 570, 62.7), (UKB_533_210_92, 355.0, 736, 80.9),
    (UKB_457_191_67, 275.0, 356, 42.1), (UKB_457_191_67, 355.0, 460, 54.3)])
def test_class_3_moment_resistance_under_axial_force_p363(sec, fy, mcy, mcz):
    """[P363] axial force & bending tables: once n passes the class 2 limit the section is class 3
    and Mc,y,Rd, Mc,z,Rd drop to Wel fy (n = 0.3 for these sections). The table classifies the
    web for compression + major axis bending (P363 note 10, 5.5.2(8)), so both moments act here;
    with compression and minor axis bending only, the web is a uniformly compressed part (Table
    5.2: c/t <= 42 eps) and these webs are class 4."""
    P = -0.3 * sec["A"] * fy
    ry = _run(sec, fy, (P, 0, 0, 0, 1 * kNm, 1 * kNm))
    rz = ry
    assert _run(sec, fy, (P, 0, 0, 0, 1 * kNm, 0))["bending M2"].status == NOT_SUPPORTED
    assert ry["bending M3"].values["class"] == 3.0
    assert ry["bending M3"].capacity == pytest.approx(mcy * kNm, rel=0.01)
    assert rz["bending M2"].capacity == pytest.approx(mcz * kNm, rel=0.01)


@pytest.mark.parametrize("sec,vc", [
    (UKB_533_210_92, {275.0: 909, 355.0: 1170}), (UKB_457_191_67, {275.0: 650, 355.0: 839}),
    (UKC_203_203_46, {275.0: 269, 355.0: 347})])
def test_shear_resistance_p363(sec, vc):
    """[P363] web bearing and buckling tables, Vc,Rd column (rolled I, Av = A - 2btf + (tw + 2r) tf
    >= eta hw tw, eta = 1.0)."""
    for fy, v in vc.items():
        r = _run(sec, fy, (0, 100 * kN, 0, 0, 0, 0))
        assert r["shear V2"].capacity == pytest.approx(v * kN, rel=0.01)


HEA_200 = _sec(190.0, 200.0, 6.5, 10.0, 18.0, 53.8e2, 429.5e3, 389e3, 203.8e3, 134e3)


def test_shear_both_directions_sofistik_dce_en13():
    """[SOF13] Table 2: HEA 200, S235: Vpl,Rd,y (parallel to the flanges, Av = 2 b tf = 40 cm2) =
    542.71 kN, Vpl,Rd,z (parallel to the web, Av = 18.08 cm2) = 245.32 kN; utilisation of
    Vy = 200 kN: 0.369, Vy = 300 kN: 0.553. (Wel values of the section are not used here.)
    The benchmark prints A = 53.8 cm2 and Av,z = 53.8 - 40 + 4.25 = 18.08 cm2 (the exact sum is
    18.05: its A is rounded), so Av,z and Vpl,Rd,z agree within 0.2 %."""
    code = EC3(eta=1.0)
    r = _run(HEA_200, 235.0, (0, 100 * kN, 200 * kN, 0, 0, 0), code=code)
    assert r["shear V3"].values["Av"] == pytest.approx(40e2, rel=1e-12)
    assert r["shear V3"].capacity == pytest.approx(542.71 * kN, rel=1e-4)
    assert r["shear V3"].ratio == pytest.approx(0.369, abs=0.0005)
    assert r["shear V2"].values["Av"] == pytest.approx(18.08e2, rel=0.002)
    assert r["shear V2"].capacity == pytest.approx(245.32 * kN, rel=0.002)
    r = _run(HEA_200, 235.0, (0, 0, 300 * kN, 0, 0, 0), code=code)
    assert r["shear V3"].ratio == pytest.approx(0.553, abs=0.0005)


# --------------------------------------------------------------- scope: not supported
def test_out_of_scope_is_not_supported_never_pass():
    # torsion
    r = _run(UKB_533_210_92, 275.0, (0, 0, 0, 5 * kNm, 0, 100 * kNm))
    assert r["torsion"].status == NOT_SUPPORTED and "torsion" in r["torsion"].reason
    # class 4 web in compression (c/t = 166.7 > 42 eps)
    slender = _sec(1030.0, 200.0, 6.0, 15.0, 0.0, 12.0e3, 9.0e6, 8.0e6, 0.4e6, 0.2e6)
    r = _run(slender, 355.0, (-100 * kN, 10 * kN, 0, 0, 0, 50 * kNm))
    for name in ("compression", "bending M3", "bending M2", "axial + bending"):
        assert r[name].status == NOT_SUPPORTED and "class 4" in r[name].reason
    # web shear buckling 6.2.6(6): hw/tw = 166.7 > 72 eps / eta
    assert r["shear V2"].status == NOT_SUPPORTED and "6.2.6(6)" in r["shear V2"].clause
    # other shapes
    rect = {"name": "R", "shape": "rectangle", "dims": {"depth": 300.0, "width": 200.0}}
    res = EC3().check_member(MemberData("R1", 1000.0, rect, {"fy": 355.0}, FrameDesign(), ["C"],
                                        [StationForces("C", 0.0, np.zeros(6))]))
    assert len(res) == 1 and res[0].status == NOT_SUPPORTED and "'rectangle'" in res[0].reason
    # axial + bending with high shear (6.2.10) and class 3 with high major-axis shear
    r = _run(UKC_305_305_97, 355.0, (-100 * kN, 600 * kN, 0, 0, 0, 100 * kNm))
    assert r["axial + bending"].status == NOT_SUPPORTED and "6.2.10" in r["axial + bending"].clause
    assert r["bending M3"].status == NOT_SUPPORTED


def test_input_errors():
    with pytest.raises(ValueError, match="Frame 'F1': material 'steel' has no yield strength"):
        _run(UKB_533_210_92, None, (0, 0, 0, 0, 0, 0))
    bad = dict(UKB_533_210_92, Wpl3=None)
    with pytest.raises(ValueError, match="section 'S' has no Wpl3"):
        _run(bad, 275.0, (0, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="gamma_M0 must be a positive number"):
        EC3(gamma_M0=0.0)


def test_eta_recommended_value():
    """EN 1993-1-5 5.1(2) NOTE 2: eta = 1.20 up to S460, 1.00 above."""
    assert EC3().eta_for(355.0) == 1.2 and EC3().eta_for(460.0) == 1.2
    assert EC3().eta_for(500.0) == 1.0 and EC3(eta=1.0).eta_for(355.0) == 1.0


# ----------------------------------------------------------- full model through the framework
def _example_2_model():
    """[P364] Example 2: simply supported 533x210x92 UKB S275, L = 6.5 m, ULS UDL F1,d = 63.7 kN/m
    and central point load F2,d = 125.0 kN (sheet 3), given here as two load cases combined with
    factor 1.0."""
    s = UKB_533_210_92
    m = Model("P364 Example 2", "kN-m")
    m.add_material(Material("S275", 2.1e8, 0.3, 0.0, fy=275e3))
    d = {k: v / 1e3 for k, v in s["dims"].items()}
    m.add_section(Section("533x210x92", "S275", s["A"] * 1e-6, 2390e-8, 55200e-8, 75.7e-8,
                          As2=0.0, As3=0.0, shape="I", dims=d, Wel2=s["Wel2"] * 1e-9,
                          Wel3=s["Wel3"] * 1e-9, Wpl2=s["Wpl2"] * 1e-9, Wpl3=s["Wpl3"] * 1e-9,
                          Iw=1.60e-6))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 6.5, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("B1", "A", "B", "533x210x92")
    # Example 2 is a "laterally restrained beam" (sheet 1): no lateral-torsional buckling
    m.set_frame_design("B1", ltb_restrained=True)
    m.add_load_case("UDL")
    m.add_distributed_load("UDL", "B1", "Gravity", 63.7, 0.0, 1.0)
    m.add_load_case("PT")
    m.add_point_load("PT", "B1", "Gravity", 125.0, 0.5)
    m.add_combination("ULS", {"UDL": 1.0, "PT": 1.0}, basis="EN1990")
    return m


def test_p364_example_2_through_the_framework():
    """Example 2 run as a model: MEd = 539.5 kNm, VEd = 269.5 kN (sheet 3); ratios 0.83 bending and
    0.30 shear; the moment check is at mid-span. Equilibrium: total reaction = total load."""
    a = Analysis(_example_2_model()).run()
    load = 63.7 * 6.5 + 125.0
    rz = sum(a.reaction("UDL", n)[2] + a.reaction("PT", n)[2] for n in ("A", "B"))
    assert abs(rz - load) <= 1e-9 * load
    rep = check_members(a, UK)
    mr = rep.members["B1"]
    ch = {c.name: c for c in mr.checks}
    assert ch["bending M3"].demand == pytest.approx(539.5 * kNm, rel=0.001)
    assert ch["bending M3"].ratio == pytest.approx(0.83, abs=0.005)
    assert ch["bending M3"].station == pytest.approx(3250.0, abs=1e-6)
    assert ch["shear V2"].demand == pytest.approx(269.5 * kN, rel=0.001)
    assert ch["shear V2"].ratio == pytest.approx(0.30, abs=0.005)
    assert mr.status == "pass" and mr.governing.name == "bending M3"
    assert "tension" not in ch and "compression" not in ch


# ------------------------------------------------- high shear, 6.2.8
UKB_406_178_74 = _sec(412.8, 179.5, 9.5, 16.0, 10.2, 9450.0, 1501e3, 1323e3, 267e3, 172e3)      # [UKB74]; Wel, Wpl2: [P363]


def test_high_shear_major_axis():
    """[UKB74] VEd = 450 kN > 0.5 Vpl,Rd, Vpl,Rd = 664.3 kN (Av = 4184 mm2), rho = 0.126, MEd = 337.5 kNm, My,V,Rd = 400.84 kNm. Half the load:
    no reduction, Mpl,Rd = 1501 x 0.275 = 412.8 kNm."""
    m = Model("EC3 high shear", "kN-m")
    m.add_material(Material("S275", 2.1e8, 0.3, 0.0, fy=275e3, fu=430e3))
    m.add_section(Section("UKB", "S275", 9450e-6, 1545e-8, 27310e-8, 62.8e-8, shape="I",
                          dims={"depth": 0.4128, "flange_width": 0.1795, "flange_thickness": 0.016, "web_thickness": 0.0095,
                                "root_radius": 0.0102}, Wel2=172e-6, Wel3=1323e-6, Wpl2=267e-6, Wpl3=1501e-6))
    for f, y, load in (("HI", 0.0, 900.0), ("LO", 3.0, 450.0)):
        m.add_node(f + "_i", 0, y, 0, restraint=(True, True, True, True, False, False))
        m.add_node(f + "_j", 1.5, y, 0, restraint=(False, True, True, False, False, False))
        m.add_frame(f, f + "_i", f + "_j", "UKB")
        m.add_load_case(f)
        m.add_point_load(f, f, "Gravity", load, 0.5)
    m.add_combination("ULS", {"HI": 1.0, "LO": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    assert a.base_reaction("HI")[2] == pytest.approx(900.0, rel=1e-9) and a.base_reaction("LO")[2] == pytest.approx(450.0, rel=1e-9)
    rep = check_members(a, UK)
    hi, lo = ({c.name: c for c in rep.members[f].checks} for f in ("HI", "LO"))
    assert hi["shear V2"].capacity == pytest.approx(664.3 * kN, rel=2e-4)
    assert hi["shear V2"].ratio == pytest.approx(450.0 / 664.3, rel=2e-4)
    b3 = hi["bending M3"]
    assert b3.clause.startswith("6.2.8(5) (6.30)")
    assert b3.demand == pytest.approx(337.5 * kNm, rel=1e-7)
    assert b3.values["rho"] == pytest.approx(0.126, abs=5e-4)
    assert b3.values["Aw"] == pytest.approx((412.8 - 2 * 16.0) * 9.5, rel=1e-12)
    assert b3.capacity == pytest.approx(400.84 * kNm, rel=1e-4)
    assert lo["bending M3"].capacity == pytest.approx(1501e3 * 275.0, rel=1e-9)


def test_high_shear_minor_axis_sofistik_dce_en13():
    """[SOF13] pages 5 to 7: HEA 200, S235, Vpl,Rd,y = 542.71 kN. Vy = 300 kN: rho = 0.011143, Mz,V,Rd = 47.35 kNm, utilisation of
    Mz = 20 kNm: 0.4223. Vy = 200 kN: 47.89 kNm, 0.418."""
    r = _run(HEA_200, 235.0, (0, 0, 300 * kN, 0, 20 * kNm, 0))
    m2 = r["bending M2"]
    assert m2.clause.startswith("6.2.8(3), (6.29)")
    assert m2.values["rho"] == pytest.approx(0.011143, rel=1e-3)
    assert m2.capacity == pytest.approx(47.35 * kNm, rel=5e-4)
    assert m2.ratio == pytest.approx(0.4223, abs=2e-4)
    m2 = _run(HEA_200, 235.0, (0, 0, 200 * kN, 0, 20 * kNm, 0))["bending M2"]
    assert m2.capacity == pytest.approx(47.89 * kNm, rel=2e-4) and m2.ratio == pytest.approx(0.418, abs=5e-4)
