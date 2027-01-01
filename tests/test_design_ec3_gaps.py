"""EN 1993-1-1 step 3.3a: tests added after the mutation run on design/ec3.py (see
verification/mutation/README.md, section "design/ec3.py").

Every reference here is either a published value from tests/test_design_ec3.py ([P364] SCI P364
worked examples, [P363] SCI Blue Book) or the text of EN 1993-1-1 itself, used as an identity of
the clause (for example Table 5.2 limits evaluated exactly at the printed limit, or the 1/gamma_M0
factor of every resistance in 6.2). None of the values is a RafiStruct result.
"""
import math

import numpy as np
import pytest

from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces
from rafistruct.design.ec3 import (EC3, IGeometry, classify, classify_flange, classify_web, epsilon,
                                      web_alpha, web_psi)
from rafistruct.model import FrameDesign
from test_design_ec3 import (P363_MN, UK, UKB_457_191_67, UKB_533_210_92, UKC_203_203_46, _geom,
                             _run, _sec, kN, kNm)


# ------------------------------------------------------------- Table 5.2 limits, exactly
FY = 355.0
EPS = epsilon(FY)


def _web(ct, tw=10.0):
    """Geometry with a web of the given c/t (welded, r = 0) and a stocky flange."""
    return IGeometry(h=ct * tw + 40.0, b=100.0, tf=20.0, tw=tw, r=0.0)


@pytest.mark.parametrize("limits,compressed", [((9.0, 10.0, 14.0), True)])
def test_flange_outstand_limits_table_5_2(limits, compressed):
    """Table 5.2 sheet 2, outstand in compression: 9 eps, 10 eps, 14 eps."""
    for cls, k in enumerate(limits, start=1):
        for f, expected in ((1 - 1e-6, cls), (1 + 1e-6, cls + 1)):
            ct = k * EPS * f
            g = IGeometry(h=300.0, b=2 * ct * 10.0 + 8.0, tf=10.0, tw=8.0, r=0.0)
            assert classify_flange(g, EPS, compressed) == (expected, pytest.approx(ct, rel=1e-12))
    g = IGeometry(h=300.0, b=1000.0, tf=10.0, tw=8.0, r=0.0)            # c/t = 49.6
    assert classify_flange(g, EPS, False)[0] == 1                      # not compressed


def test_web_uniform_compression_limits_table_5_2():
    """Table 5.2 sheet 1, part subject to compression: 33 eps, 38 eps, 42 eps."""
    for cls, k in enumerate((33.0, 38.0, 42.0), start=1):
        for f, expected in ((1 - 1e-6, cls), (1 + 1e-6, cls + 1)):
            g = _web(k * EPS * f)
            assert classify_web(g, EPS, 1.0, False, FY, 1e4)[0] == expected
    # a web that carries 1 N of compression and no major-axis bending is uniformly compressed
    assert classify_web(_web(42 * EPS * 1.01), EPS, 1.0, False, FY, 1e4)[0] == 4
    assert classify_web(_web(200.0), EPS, -1.0, False, FY, 1e4)[0] == 1


def _bending_compression(ct, alpha, area):
    """Web of c/t = ct with the axial force that gives the plastic compressed fraction alpha."""
    g = _web(ct)
    n_comp = (2.0 * alpha - 1.0) * FY * g.tw * g.c_web
    return classify_web(g, EPS, n_comp, True, FY, area)


@pytest.mark.parametrize("alpha", [0.75, 1.0])
def test_web_bending_and_compression_alpha_above_half(alpha):
    """Table 5.2 sheet 1, alpha > 0.5: class 1 c/t <= 396 eps / (13 alpha - 1), class 2 <=
    456 eps / (13 alpha - 1). A very large area keeps psi near -1 (class 3 limit about 124 eps)."""
    for cls, k in ((1, 396.0), (2, 456.0)):
        lim = k * EPS / (13.0 * alpha - 1.0)
        assert _bending_compression(lim * (1 - 1e-6), alpha, 1e12)[0] == cls
        assert _bending_compression(lim * (1 + 1e-6), alpha, 1e12)[0] == cls + 1


def test_web_bending_and_tension_alpha_below_half():
    """Table 5.2 sheet 1, alpha <= 0.5: class 1 c/t <= 36 eps / alpha, class 2 <= 41.5 eps / alpha
    (alpha = 0.3: the axial force is tension). psi = -1.2 keeps the class 3 limit at
    62 eps (1 - psi) sqrt(-psi) = 149 eps."""
    alpha = 0.3
    for cls, k in ((1, 36.0), (2, 41.5)):
        lim = k * EPS / alpha
        for f, expected in ((1 - 1e-6, cls), (1 + 1e-6, cls + 1)):
            g = _web(lim * f)
            n_comp = (2.0 * alpha - 1.0) * FY * g.tw * g.c_web          # tension
            area = -10.0 * n_comp / FY                                  # psi = -1.2
            assert classify_web(g, EPS, n_comp, True, FY, area)[0] == expected


def test_web_class_3_limits_psi():
    """Table 5.2 sheet 1, class 3: psi > -1: 42 eps / (0.67 + 0.33 psi); psi <= -1:
    62 eps (1 - psi) sqrt(-psi). psi = 0 (alpha = 1, class 2 limit 38 eps) and psi = -1.5
    (alpha = 0.25, class 2 limit 166 eps)."""
    for psi, lim in ((0.0, 42.0 * EPS / 0.67),
                     (-1.5, 62.0 * EPS * 2.5 * math.sqrt(1.5))):
        for f, expected in ((1 - 1e-6, 3), (1 + 1e-6, 4)):
            g = _web(lim * f)
            area = 2.0 * g.tw * g.c_web
            n_comp = (psi + 1.0) * area * FY / 2.0
            cls, ct, a, p = classify_web(g, EPS, n_comp, True, FY, area)
            assert p == pytest.approx(psi, abs=1e-12)
            assert cls == expected


def test_alpha_psi_limits():
    g = _web(40.0)
    assert web_alpha(1e12, FY, g) == 1.0 and web_alpha(-1e12, FY, g) == 0.0
    assert web_psi(1e12, FY, 1e4) == 1.0
    assert web_psi(0.0, FY, 1e4) == -1.0


def test_classification_values_for_the_report():
    c = classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 1100 * kN, True, False)
    v = c.values()
    assert v == {"class": 3.0, "flange class": 1.0, "web class": 3.0, "epsilon": c.eps,
                 "flange c/t": c.flange_ct, "web c/t": c.web_ct, "alpha": c.alpha, "psi": c.psi}
    v = classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 0.0, False, True).values()
    assert "alpha" not in v and "psi" not in v and v["web class"] == 1.0
    assert classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 0.0, False, False).flange == 1
    assert classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 1.0, False, False).flange == 1
    assert classify(_geom(UKB_457_191_67), 355.0, 85.5e2, 0.0, False, True).eps == epsilon(355.0)


# ---------------------------------------------------------------------- gamma_M0 != 1
G11 = EC3(gamma_M0=1.1, eta=1.0)


def test_gamma_M0_divides_every_resistance_p364():
    """EN 1993-1-1 (6.6), (6.10), (6.13), (6.14), (6.18), (6.42) all divide by gamma_M0: the [P364]
    resistances with gamma_M0 = 1.1 are the published ones / 1.1."""
    r = _run(UKB_533_210_92, 275.0, (0, 269.5 * kN, 0, 0, 0, 539.5 * kNm), code=G11)
    assert r["shear V2"].capacity == pytest.approx(909 * kN / 1.1, rel=0.005)
    assert r["bending M3"].capacity == pytest.approx(649.0 * kNm / 1.1, rel=0.001)
    assert r["bending M3"].values["gamma_M0"] == 1.1
    r = _run(UKB_457_191_67, 355.0, (-1100 * kN, 0, 0, 0, 0, 146.1 * kNm), code=G11)
    assert r["axial + bending"].capacity == pytest.approx(355 / 1.1, rel=1e-12)
    assert r["compression"].capacity == pytest.approx(85.5e2 * 355 / 1.1, rel=1e-12)
    r = _run(UKC_203_203_46, 275.0, (590 * kN, 0, 0, 0, 0, 0), code=G11)
    assert r["tension"].capacity == pytest.approx(1614.3 * kN / 1.1, rel=1e-4)
    assert r["tension"].demand == pytest.approx(590 * kN, rel=1e-12)
    r = _run(UKC_203_203_46, 275.0, (0, 0, 0, 0, 1 * kNm, 0), code=G11)
    assert r["bending M2"].capacity == pytest.approx(231e3 * 275 / 1.1, rel=1e-12)


def test_gamma_M0_in_reduced_moments_p363():
    """[P363] 203x203x46 S275 MN,y,Rd, MN,z,Rd with gamma_M0 = 1.1: at the same n = NEd / Npl,Rd the
    values are the table values / 1.1 (the criteria (6.33)-(6.35) use fy / gamma_M0 as well)."""
    npl, mny, mnz = P363_MN[275.0]
    Npl = UKC_203_203_46["A"] * 275.0 / 1.1
    for k, n in enumerate(np.arange(0.1, 1.0, 0.1), start=1):
        ry = _run(UKC_203_203_46, 275.0, (-n * Npl, 0, 0, 0, 0, 1 * kNm), code=G11)
        rz = _run(UKC_203_203_46, 275.0, (-n * Npl, 0, 0, 0, 1 * kNm, 0), code=G11)
        assert ry["axial + bending"].capacity == pytest.approx(mny[k] * kNm / 1.1, rel=0.01)
        assert rz["axial + bending"].capacity == pytest.approx(mnz[k] * kNm / 1.1, rel=0.01)


# --------------------------------------------------------------------- eta, shear areas
def test_eta_in_shear_area_and_web_shear_buckling():
    """6.2.6(3)(a): rolled Av = A - 2btf + (tw + 2r) tf but not less than eta hw tw; (d) welded
    Av = eta hw tw; 6.2.6(6): no shear buckling check up to hw/tw = 72 eps / eta."""
    g = _geom(UKB_533_210_92)
    # [P364] Ex. 2: 5723.6 mm2 governs with eta = 1.0; with eta = 1.2, eta hw tw = 6083 governs
    assert EC3(eta=1.2).shear_area_v2(g, 117e2, 275.0) == pytest.approx(1.2 * 501.9 * 10.1, rel=1e-12)
    assert EC3(eta=1.0).shear_area_v2(g, 117e2, 275.0) == pytest.approx(5723.6, rel=1e-4)
    w = IGeometry(h=533.1, b=209.3, tf=15.6, tw=10.1, r=0.0)
    assert EC3(eta=1.2).shear_area_v2(w, 117e2, 275.0) == pytest.approx(1.2 * 501.9 * 10.1, rel=1e-12)
    assert EC3(eta=1.0).shear_area_v2(w, 117e2, 275.0) == pytest.approx(501.9 * 10.1, rel=1e-12)
    assert EC3().plastic_shear(1000.0, 300.0) == pytest.approx(1000.0 * 300.0 / math.sqrt(3.0))
    assert EC3().shear_area_v3(g) == pytest.approx(2 * 209.3 * 15.6, rel=1e-12)
    for eta in (1.0, 1.2):
        lim = 72.0 * EPS / eta
        for f, supported in ((1 - 1e-6, True), (1 + 1e-6, False)):
            tw = 6.0
            hw = lim * f * tw
            s = _sec(hw + 30.0, 200.0, tw, 15.0, 0.0, 9e3, 3e6, 2.6e6, 0.3e6, 0.2e6)
            r = _run(s, FY, (0, 50 * kN, 0, 0, 0, 0), code=EC3(eta=eta))
            assert (r["shear V2"].ratio is not None) == supported, (eta, f)
            if not supported:
                assert f"72 eps/eta = {lim:.1f}" in r["shear V2"].reason
                assert f"hw/tw = {hw / tw:.1f}" in r["shear V2"].reason
            else:
                assert r["shear V2"].values["eta"] == eta
                assert r["shear V2"].clause.endswith("6.2.6(3)d")


def test_default_eta_boundary():
    """EN 1993-1-5 5.1(2) NOTE 2: 1.20 up to S460, 1.00 above."""
    assert EC3().eta_for(460.5) == 1.0
    assert EC3().eta_for(459.9) == 1.2


# ------------------------------------------------------------------- noise thresholds
def test_numerical_noise_is_not_a_force():
    s = dict(UKB_533_210_92, J=75.7e4)
    tiny = 1e-12 * 117e2 * 275.0
    r = _run(s, 275.0, (tiny, 0, 0, 0, 0, 0))
    assert "tension" not in r and "compression" not in r
    r = _run(s, 275.0, (-tiny, 0, 0, 0, 0, 0))
    assert "compression" not in r
    # 1e-12 Mpl of major-axis moment does not make the web a bending web: compression class
    r = _run(s, 275.0, (-1000 * kN, 0, 0, 0, 1e-12 * 649 * kNm, 1e-12 * 649 * kNm))
    assert r["compression"].status == NOT_SUPPORTED           # web c/t 47.2 > 42 eps: class 4
    r = _run(s, 275.0, (-1000 * kN, 0, 0, 0, 0, 1 * kNm))
    assert r["compression"].ratio is not None                 # bending + compression: class 3
    assert r["axial + bending"].clause == "6.2.9.2(1) (6.42)"
    # torque: T_ref = fy / sqrt(3) J / tf = 1.2e8 N mm here; 1e-6 T_ref is the noise level
    T_ref = 275.0 / math.sqrt(3.0) * 75.7e4 / 15.6
    assert "torsion" not in _run(s, 275.0, (0, 0, 0, 0.5e-6 * T_ref, 0, 0))
    assert _run(s, 275.0, (0, 0, 0, 2e-6 * T_ref, 0, 0))["torsion"].status == NOT_SUPPORTED
    assert _run(s, 275.0, (0, 0, 0, -2e-6 * T_ref, 0, 0))["torsion"].reason


# -------------------------------------------------------------- checks and their records
def test_governing_station_and_records():
    st = [(0, 100 * kN, 0, 0, 0, 300 * kNm), (0, 50 * kN, 0, 0, 0, 500 * kNm),
          (0, 200 * kN, 0, 0, 0, 100 * kNm), (0, 200 * kN, 0, 0, 0, 100 * kNm)]
    r = _run(UKB_533_210_92, 275.0, *st)
    assert r["bending M3"].station == 100.0 and r["bending M3"].demand == 500 * kNm
    assert r["shear V2"].station == 200.0          # first of two equal maxima is kept
    assert r["bending M3"].combination == "C"
    assert r["bending M3"].values["W"] == 2360e3 and r["bending M3"].values["V2"] == 50 * kN
    assert r["bending M3"].values["Vpl_Rd"] == pytest.approx(909 * kN, rel=0.005)
    assert r["shear V2"].values["Av"] == pytest.approx(5723.6, rel=1e-4)
    assert r["bending M2"].values["W"] == 355e3
    assert list(r) == ["shear V2", "shear V3", "bending M3", "bending M2",
                       "lateral-torsional buckling"]
    r = _run(UKB_457_191_67, 355.0, (-1100 * kN, 0, 0, 0, 0, 146.1 * kNm))
    ab = r["axial + bending"]
    assert ab.values["N"] == 1100 * kN and ab.values["My"] == 146.1 * kNm and ab.values["Mz"] == 0.0
    assert r["compression"].demand == 1100 * kN and r["compression"].values["A"] == 85.5e2
    assert r["bending M3"].values["W"] == 1300e3                # class 3: Wel


def test_class_3_biaxial_stress_6_42():
    """6.2.9.2(1) (6.42) with both moments: sigma = NEd/A + My/Wel,y + Mz/Wel,z. [P364] Ex. 12
    sigma = 241 N/mm2 plus 5 kNm about z-z on Wel,z = 153 cm3 (published section value)."""
    r = _run(UKB_457_191_67, 355.0, (-1100 * kN, 0, 0, 0, 5 * kNm, 146.1 * kNm))
    assert r["axial + bending"].demand == pytest.approx(241 + 5e6 / 153e3, rel=0.005)
    assert r["axial + bending"].values["Mz"] == 5 * kNm


def test_biaxial_class_1_and_full_axial_force_p364_p363():
    """6.2.9.1(6) (6.41) with only Mz and n >= 1: [P363] MN,z,Rd at n = 0.5 is 55.9 kNm (S275);
    NEd >= Npl,Rd gives MN = 0, so the linear criterion 6.2.1(7) (6.2) is reported."""
    Npl = UKC_203_203_46["A"] * 275.0
    r = _run(UKC_203_203_46, 275.0, (-0.5 * Npl, 0, 0, 0, 20 * kNm, 0))
    assert r["axial + bending"].ratio == pytest.approx(20 / 55.9, rel=0.01)
    assert "(6.37)/(6.38)" in r["axial + bending"].clause
    r = _run(UKC_203_203_46, 275.0, (-1.0 * Npl, 0, 0, 0, 10 * kNm, 20 * kNm))
    ab = r["axial + bending"]
    assert ab.clause.startswith("6.2.1(7) (6.2)")
    assert ab.ratio == pytest.approx(1.0 + 20e6 / (497e3 * 275) + 10e6 / (231e3 * 275), rel=1e-12)
    r = _run(UKC_203_203_46, 275.0, (-0.5 * Npl, 0, 0, 0, 10 * kNm, 20 * kNm))
    v = r["axial + bending"].values
    assert v["alpha_641"] == 2.0 and v["beta_641"] == 2.5
    assert r["axial + bending"].ratio == pytest.approx((20 / 77.6) ** 2 + (10 / 55.9) ** 2.5, rel=0.02)


def test_inconsistent_dimensions_are_input_errors():
    for dims in ((30.0, 200.0, 8.0, 15.0, 0.0),      # h <= 2 tf
                 (300.0, 8.0, 10.0, 15.0, 0.0),      # b <= tw
                 (300.0, 200.0, 8.0, 15.0, 140.0),   # web flat width <= 0
                 (300.0, 40.0, 8.0, 15.0, 17.0)):    # flange flat width <= 0
        with pytest.raises(ValueError, match="Frame 'F1': I-section 'S' has inconsistent dimensions"):
            _run(_sec(*dims, 9e3, 1e6, 1e6, 1e5, 1e5), 355.0, (0, 0, 0, 0, 0, 0))
    s = _sec(300.0, 200.0, 8.0, 15.0, 0.0, 9e3, 1e6, 1e6, 1e5, 1e5)
    del s["dims"]["web_thickness"]
    with pytest.raises(ValueError, match="I-section 'S' has no dimension web_thickness"):
        _run(s, 355.0, (0, 0, 0, 0, 0, 0))
    s = _sec(300.0, 200.0, 8.0, 15.0, 0.0, 9e3, 1e6, 1e6, 1e5, 1e5)
    del s["dims"]["root_radius"]                   # missing root radius: welded section, r = 0
    assert _run(s, 355.0, (0, 10 * kN, 0, 0, 0, 0))["shear V2"].clause.endswith("(3)d")
    with pytest.raises(ValueError, match="no yield strength"):
        _run(s, 0.0, (0, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="has no Wel2, J"):
        _run(dict(s, Wel2=None, J=None), 355.0, (0, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="EC3: eta must be a positive number, got -1"):
        EC3(eta=-1.0)
    s = _sec(300.0, 200.0, 8.0, 15.0, 0.0, 9e3, 1e6, 1e6, 1e5, 1e5)
    md = MemberData("G1", 1.0, dict(s, shape=None), {"fy": 355.0}, FrameDesign(), ["C"],
                    [StationForces("C", 0.0, np.zeros(6))])
    (res,) = EC3().check_member(md)
    assert (res.name, res.clause) == ("section", "EN 1993-1-1 6.2") and "None" in res.reason


# ------------------------------------------------------------ second mutation run
def test_every_check_records_inputs_station_and_combination():
    """Each check (made or not supported) carries its combination and station, and each made check
    the fy and gamma_M0 it used (needed by the design report, roadmap 3.9)."""
    cases = [
        (UKB_533_210_92, 275.0, (500 * kN, 100 * kN, 50 * kN, 0, 5 * kNm, 50 * kNm)),
        (UKB_457_191_67, 355.0, (-1100 * kN, 40 * kN, 0, 0, 0, 146.1 * kNm)),        # class 3
        (UKC_203_203_46, 275.0, (-590 * kN, 0, 0, 0, 1 * kNm, 30 * kNm)),            # (6.41)
        (UKC_203_203_46, 275.0, (-300 * kN, 0, 0, 0, 0, 30 * kNm)),                  # (6.31) y
        (UKC_203_203_46, 275.0, (-900 * kN, 0, 0, 0, 10 * kNm, 0)),                  # (6.31) z
        (UKC_203_203_46, 275.0, (-2000 * kN, 0, 0, 0, 1 * kNm, 1 * kNm)),            # n >= 1
    ]
    for sec, fy, f in cases:
        r = _run(sec, fy, (0, 0, 0, 0, 0, 0), f)
        for c in r.values():
            assert c.combination == "C", (c.name, f)
            assert c.station == 100.0 or (c.ratio == 0.0 and c.station == 0.0), (c.name, f)
            assert c.values["fy"] == fy and c.values["gamma_M0"] == 1.0, (c.name, f)
            assert c.clause and c.name in ("tension", "compression", "shear V2", "shear V3",
                                           "bending M3", "bending M2", "axial + bending",
                                           "flexural buckling major", "flexural buckling minor",
                                           "torsional buckling", "lateral-torsional buckling",
                                           "interaction (6.61)", "interaction (6.62)")
    r = _run(UKB_533_210_92, 275.0, (500 * kN, 100 * kN, 50 * kN, 0, 5 * kNm, 50 * kNm))
    assert r["tension"].ratio == pytest.approx(500 * kN / (117e2 * 275.0), rel=1e-12)
    assert r["tension"].values["A"] == 117e2
    assert r["shear V3"].demand == 50 * kN and r["shear V3"].clause.endswith("6.2.6(3)f")
    assert r["shear V2"].clause.endswith("6.2.6(3)a")
    assert r["bending M2"].clause == "6.2.5(2) (6.13); VEd <= 0.5 Vpl,Rd (6.2.8(2))"
    assert r["bending M2"].values["V3"] == 50 * kN
    assert r["bending M2"].values["Vpl_Rd"] == pytest.approx(2 * 209.3 * 15.6 * 275 / 3 ** 0.5)
    assert r["bending M2"].demand == 5 * kNm
    r = _run(UKC_203_203_46, 275.0, (-300 * kN, 0, 0, 0, 0, 30 * kNm))
    ab = r["axial + bending"]
    assert ab.clause == "6.2.9.1(2) (6.31), MN,y,Rd (6.36)"
    assert ab.ratio == pytest.approx(ab.demand / ab.capacity) and ab.demand == 30 * kNm
    assert (ab.values["N"], ab.values["My"], ab.values["Mz"]) == (300 * kN, 30 * kNm, 0.0)
    r = _run(UKC_203_203_46, 275.0, (-900 * kN, 0, 0, 0, 10 * kNm, 0))
    ab = r["axial + bending"]
    assert ab.ratio == pytest.approx(ab.demand / ab.capacity) and ab.demand == 10 * kNm
    assert ab.values["n"] == pytest.approx(900e3 / (58.7e2 * 275))
    r = _run(UKC_203_203_46, 275.0, (-2000 * kN, 0, 0, 0, 1 * kNm, 1 * kNm))
    ab = r["axial + bending"]
    assert ab.demand is None and ab.capacity is None and ab.values["n"] > 1.0
    assert r["compression"].demand == 2000 * kN


def test_stations_after_full_axial_force_are_still_checked():
    """A station with NEd >= Npl,Rd must not end the scan of the member."""
    r = _run(UKC_203_203_46, 275.0, (-2000 * kN, 0, 0, 0, 1 * kNm, 1 * kNm),
             (0, 250 * kN, 0, 0, 0, 0))
    assert r["shear V2"].station == 100.0 and r["shear V2"].demand == 250 * kN


def test_not_supported_records_and_reasons():
    slender_web = _sec(1030.0, 200.0, 6.0, 15.0, 0.0, 12.0e3, 9.0e6, 8.0e6, 0.4e6, 0.2e6)
    r = _run(slender_web, 355.0, (0, 0, 0, 0, 0, 0), (-100 * kN, 10 * kN, 0, 0, 0, 50 * kNm))
    for c in r.values():
        if c.ratio is None and c.name != "shear V2":       # web buckling is flagged at x = 0
            assert (c.combination, c.station) == ("C", 100.0), c.name
    assert r["shear V2"].combination == "C" and r["shear V2"].station == 0.0
    assert "Table 5.2: web c/t" in r["bending M3"].reason
    slender_flange = _sec(300.0, 400.0, 10.0, 10.0, 0.0, 10e3, 1e6, 1e6, 1e5, 1e5)   # c/t = 19.5
    r = _run(slender_flange, 355.0, (0, 0, 0, 0, 0, 10 * kNm))
    assert "Table 5.2: flange c/t" in r["bending M3"].reason
    r = _run(UKB_533_210_92, 275.0, (0, 0, 0, 0, 0, 0), (0, 0, 0, 50 * kNm, 0, 0))
    assert (r["torsion"].combination, r["torsion"].station) == ("C", 100.0)
    r = _run(dict(UKB_457_191_67), 355.0, (0, 0, 0, 0, 0, 0),
             (-100 * kN, 700 * kN, 0, 0, 0, 100 * kNm))
    assert (r["axial + bending"].combination, r["axial + bending"].station) == ("C", 100.0)
    # web prone to shear buckling (hw/tw = 100 eps > 72 eps / eta) but class 3 in bending
    tw = 6.0
    hw = 100.0 * EPS * tw
    s = _sec(hw + 30.0, 150.0, tw, 15.0, 0.0, 9e3, 3e6, 2.6e6, 0.3e6, 0.2e6)
    r = _run(s, FY, (0, 0, 0, 0, 0, 0), (0, 10 * kN, 0, 0, 0, 100 * kNm))
    assert r["bending M3"].ratio is None and r["bending M3"].clause == "6.2.8"
    assert (r["bending M3"].combination, r["bending M3"].station) == ("C", 100.0)
    assert (r["shear V2"].combination, r["shear V2"].station) == ("C", 0.0)
    r = _run(s, FY, (0, 0, 0, 0, 0, 100 * kNm))
    assert r["bending M3"].ratio is not None and r["bending M3"].values["class"] == 3.0
    r = _run(s, FY, (0, 10 * kN, 0, 0, 0, 0))
    assert r["bending M3"].ratio == 0.0
    r = _run(s, FY, (-100 * kN, 10 * kN, 0, 0, 0, 100 * kNm))
    assert r["axial + bending"].clause == "6.2.10" and r["axial + bending"].ratio is None


def test_noise_minor_moment_and_torque_thresholds():
    s = dict(UKB_533_210_92, J=75.7e4)
    tiny = 1e-12 * 355e3 * 275.0
    r = _run(s, 275.0, (-500 * kN, 0, 0, 0, tiny, 0))
    assert "axial + bending" not in r
    T_ref = 275.0 / math.sqrt(3.0) * 75.7e4 / 15.6
    assert "torsion" not in _run(s, 275.0, (0, 0, 0, 0.95e-6 * T_ref, 0, 0))
    assert "torsion" in _run(s, 275.0, (0, 0, 0, 1.05e-6 * T_ref, 0, 0))


def test_default_eta_and_class_3_moments_with_gamma_M0():
    """Default EC3(): eta = 1.2 (S275); class 3 Mc,Rd = Wel fy / gamma_M0 ([P364] Ex. 5:
    Wel,y fy = 515 kNm; Wel,z = 476 cm3)."""
    r = _run(UKB_533_210_92, 275.0, (0, 100 * kN, 0, 0, 0, 0), code=EC3())
    assert r["shear V2"].values["Av"] == pytest.approx(1.2 * 501.9 * 10.1, rel=1e-12)
    from test_design_ec3 import UKC_305_305_97
    r = _run(UKC_305_305_97, 355.0, (0, 0, 0, 0, 1 * kNm, 1 * kNm), code=G11)
    assert r["bending M3"].capacity == pytest.approx(515 * kNm / 1.1, rel=0.005)
    assert r["bending M2"].capacity == pytest.approx(476e3 * 355 / 1.1, rel=1e-12)


def test_a_limited_to_one_half_6_2_9_1_5():
    """6.2.9.1(5): a = (A - 2 b tf) / A but a <= 0.5 (a web-heavy welded section, a = 0.6)."""
    s = _sec(1030.0, 100.0, 12.0, 10.0, 0.0, 2 * 100 * 10 / 0.4, 4e6, 3.5e6, 0.1e6, 0.05e6)
    Npl = s["A"] * 235.0
    r = _run(s, 235.0, (0.6 * Npl, 0, 0, 0, 0, 10 * kNm))
    assert r["axial + bending"].values["a"] == 0.5
    assert r["axial + bending"].capacity == pytest.approx(4e6 * 235.0 * 0.4 / 0.75, rel=1e-12)


def test_clauses_of_not_supported_and_class_3_records():
    slender = _sec(1030.0, 200.0, 6.0, 15.0, 0.0, 12.0e3, 9.0e6, 8.0e6, 0.4e6, 0.2e6)
    r = _run(slender, 355.0, (-100 * kN, 0, 0, 5 * kNm, 1 * kNm, 50 * kNm))
    assert r["torsion"].clause == "EN 1993-1-1 6.2.7"
    assert r["compression"].clause == "6.2.4(2) (6.11)"
    assert r["bending M3"].clause == r["bending M2"].clause == "6.2.5(2) (6.15)"
    assert r["axial + bending"].clause == "6.2.9.3"
    from test_design_ec3 import UKC_305_305_97
    r = _run(UKC_305_305_97, 355.0, (0, 0, 0, 0, 0, 0), (0, 600 * kN, 0, 0, 0, 100 * kNm))
    assert r["bending M3"].clause == "6.2.8(3)" and r["bending M3"].station == 100.0
    r = _run(UKC_305_305_97, 355.0, (0, 0, 0, 0, 10 * kNm, 10 * kNm))      # class 3 (flange)
    assert r["bending M2"].clause.startswith("6.2.5(2) (6.14)")
    assert r["bending M3"].clause.startswith("6.2.5(2) (6.14)")
    assert r["bending M2"].values["W"] == 476e3 and r["bending M2"].values["class"] == 3.0
    r = _run(UKB_457_191_67, 355.0, (-1100 * kN, 0, 0, 0, 0, 146.1 * kNm), code=G11)
    ab = r["axial + bending"]
    assert ab.ratio == pytest.approx(ab.demand / (355 / 1.1), rel=1e-12)
    r = _run(UKC_203_203_46, 275.0, (-590 * kN, 0, 0, 0, 1 * kNm, 30 * kNm))
    assert r["axial + bending"].values["class"] == 1.0


def test_high_shear_records_and_gamma_M0():
    """Published reduced resistances of test_design_ec3.py ([UKB74], [SOF13]) with gamma_M0 = 1.1: with VEd / Vpl,Rd kept (VEd / 1.1)
    rho is unchanged and (6.29), (6.30) give the published values / 1.1."""
    from test_design_ec3 import HEA_200, UKB_406_178_74
    g11 = EC3(gamma_M0=1.1, eta=1.0)
    V = 450.0 * kN / 1.1
    r = _run(UKB_406_178_74, 275.0, (0, 0, 0, 0, 0, 0), (0, V, 0, 0, 0, 337.5 * kNm), code=g11)
    b3 = r["bending M3"]
    assert b3.capacity == pytest.approx(400.84 * kNm / 1.1, rel=1e-4)
    assert b3.ratio == pytest.approx(b3.demand / b3.capacity) and b3.demand == 337.5 * kNm
    assert (b3.combination, b3.station) == ("C", 100.0)
    assert b3.values["V2"] == V and b3.values["gamma_M0"] == 1.1
    assert b3.values["Vpl_Rd"] == pytest.approx(664.3 * kN / 1.1, rel=2e-4)
    V = 300.0 * kN / 1.1
    r = _run(HEA_200, 235.0, (0, 0, 0, 0, 0, 0), (0, 0, V, 0, 20 * kNm, 0), code=g11)
    m2 = r["bending M2"]
    assert m2.capacity == pytest.approx(47.35 * kNm / 1.1, rel=5e-4)
    assert m2.ratio == pytest.approx(m2.demand / m2.capacity) and m2.demand == 20 * kNm
    assert (m2.combination, m2.station) == ("C", 100.0)
    assert m2.values["W_flanges"] == pytest.approx(10.0 * 200 ** 2 / 2)
    assert m2.values["Vpl_Rd"] == pytest.approx(542.71 * kN / 1.1, rel=1e-4)
    assert m2.values["V3"] == V and m2.values["gamma_M0"] == 1.1
    assert m2.values["class"] == 1.0
    # class 3 with high shear parallel to the flanges: not supported
    from test_design_ec3 import UKC_305_305_97
    vpl = EC3(eta=1.0).plastic_shear(2 * 305.3 * 15.4, 355.0)
    r = _run(UKC_305_305_97, 355.0, (0, 0, 0.8 * vpl, 0, 10 * kNm, 0))
    assert r["bending M2"].ratio is None and r["bending M2"].clause == "6.2.8(3)"
    assert r["bending M2"].station == 0.0 and "minor axis" in r["bending M2"].reason


def test_minor_axis_low_shear_ratio_and_compression_values():
    r = _run(UKB_533_210_92, 275.0, (0, 0, 10 * kN, 0, 20 * kNm, 0))
    m2 = r["bending M2"]
    assert m2.ratio == pytest.approx(20e6 / (355e3 * 275.0), rel=1e-12)
    assert m2.values["class"] == 1.0 and m2.values["flange c/t"] > 0
    v = classify(_geom(UKB_533_210_92), 275.0, 117e2, 100 * kN, False, False).values()
    assert "alpha" not in v and "psi" not in v


def test_zero_thickness_and_zero_flat_width_are_input_errors():
    for dims in ((300.0, 200.0, 8.0, 0.0, 0.0),      # tf = 0
                 (300.0, 200.0, 0.0, 15.0, 0.0),     # tw = 0
                 (300.0, 300.0, 8.0, 15.0, 135.0),   # c = h - 2 tf - 2 r = 0
                 (300.0, 38.0, 8.0, 15.0, 15.0)):    # c = (b - tw - 2 r) / 2 = 0
        with pytest.raises(ValueError, match="inconsistent dimensions"):
            _run(_sec(*dims, 9e3, 1e6, 1e6, 1e5, 1e5), 355.0, (0, 0, 0, 0, 0, 0))
