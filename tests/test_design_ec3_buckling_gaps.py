"""Mutation-gap tests for the EC3 member checks of step 3.3b (design/ec3.py).

These close gaps found by mutmut (verification/mutation/README.md). Expected values are the rows
of the EN 1993-1-1 tables and the published formulas named in each test (no RafiStruct result is
used as a reference), or behaviour: which record is made, with which inputs, and when a check is
not supported or skipped.
"""
import json
import math

import numpy as np
import pytest

from rafistruct import Material, Model
from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces
from rafistruct.design.ec3 import (EC3, IGeometry, c1_end_moments, chi_flexural, chi_lt_rolled,
                                      f_factor, flexural_curves, ltb_curve, mcr_doubly_symmetric)
from rafistruct.model import FrameDesign

from test_design_ec3_buckling import (E, G, IPE_400, UKB_457_191_67, UKC_305_305_97, _run)

kN, kNm = 1e3, 1e6
LTB = "lateral-torsional buckling"
COMP = ("flexural buckling major", "flexural buckling minor", "torsional buckling")


def _g(h, b, tf, r=10.0, tw=10.0):
    return IGeometry(h, b, tf, tw, r)


# ------------------------------------------------------------------ tables
def test_table_6_2_every_row_and_limit():
    """EN 1993-1-1 Table 6.2, I-sections, S235 to S420 columns."""
    # rolled, h/b > 1.2
    assert flexural_curves(_g(400, 200, 40.0)) == ("a", "b")
    assert flexural_curves(_g(400, 200, 40.5)) == ("b", "c")
    assert flexural_curves(_g(400, 200, 100.0)) == ("b", "c")
    assert flexural_curves(_g(400, 200, 100.5)) is None
    # rolled, h/b <= 1.2 (h/b = 1.2 exactly belongs here)
    assert flexural_curves(_g(240, 200, 40.0)) == ("b", "c")
    assert flexural_curves(_g(240, 200, 100.0)) == ("b", "c")
    assert flexural_curves(_g(240, 200, 100.5)) == ("d", "d")
    # welded
    assert flexural_curves(_g(400, 200, 40.0, r=0.0)) == ("b", "c")
    assert flexural_curves(_g(400, 200, 40.5, r=0.0)) == ("c", "d")


def test_tables_6_4_and_6_5_every_row_and_limit():
    """Table 6.4 (general case) and Table 6.5 (rolled method, recommended values); h/b = 2
    exactly belongs to the h/b <= 2 rows."""
    rolled_stocky, rolled_slender = _g(400, 200, 15), _g(401, 200, 15)
    welded_stocky, welded_slender = _g(400, 200, 15, r=0.0), _g(401, 200, 15, r=0.0)
    assert [ltb_curve(x, "general") for x in (rolled_stocky, rolled_slender, welded_stocky,
                                              welded_slender)] == ["a", "b", "c", "d"]
    assert [ltb_curve(x, "rolled") for x in (rolled_stocky, rolled_slender, welded_stocky,
                                             welded_slender)] == ["b", "c", "c", "d"]


def test_reduction_factor_limits():
    """(6.49) chi <= 1 (lam < 0.2 gives a value above 1 before the limit); (6.57) chi_LT <= 1 and
    chi_LT <= 1 / lam^2; (6.58) f <= 1."""
    assert chi_flexural(0.1, 0.49) == 1.0
    assert chi_lt_rolled(0.3, 0.34, 0.4, 0.75) == 1.0
    assert chi_lt_rolled(3.0, 0.13, 0.2, 0.05) == pytest.approx(1.0 / 9.0, rel=1e-12)
    assert f_factor(0.86, 1.6) == 1.0          # 1 - 2 (lam - 0.8)^2 < 0: f would exceed 1


def test_c1_outside_the_table_takes_the_end_values():
    """SN003b Table 3.1 covers -1 <= psi <= 1; psi is a ratio of end moments, so values outside
    the range do not occur, and the end values are used."""
    assert c1_end_moments(1.5) == 1.00 and c1_end_moments(-1.5) == 2.55
    assert c1_end_moments(-0.875) == pytest.approx((2.57 + 2.55) / 2, rel=1e-12)


def test_mcr_effective_length_factor_k():
    """SN003b Eq. (1) with kw = 1: Mcr = C1 pi^2 E Iz / (kL)^2 sqrt(k^2 Iw/Iz + (kL)^2 G It /
    (pi^2 E Iz)); k = 0.5 changes both terms."""
    s = UKB_457_191_67
    Iz, It, Iw, L, k = s["I2"], s["J"], s["Iw"], 6000.0, 0.5
    ref = math.pi ** 2 * E * Iz / (k * L) ** 2 * math.sqrt(
        k ** 2 * Iw / Iz + (k * L) ** 2 * G * It / (math.pi ** 2 * E * Iz))
    assert mcr_doubly_symmetric(E, G, Iz, It, Iw, L, 1.0, k=k) == pytest.approx(ref, rel=1e-12)


# --------------------------------------------------------------------- parameters and data
def test_parameters_are_validated_and_recorded():
    for k in ("gamma_M1", "lambda_LT0", "beta_LT"):
        with pytest.raises(ValueError, match=f"EC3: {k} must be a positive number, got 0"):
            EC3(**{k: 0.0})
    with pytest.raises(ValueError, match="EC3: ltb_method 'x' is not one of"):
        EC3(ltb_method="x")
    code = EC3(gamma_M1=1.1, ltb_method="rolled", lambda_LT0=0.3, beta_LT=0.8)
    assert (code.gamma_M1, code.ltb_method, code.lambda_LT0, code.beta_LT) == (1.1, "rolled",
                                                                               0.3, 0.8)
    r = _run(UKC_305_305_97, 275.0, 9000.0, FrameDesign(),
             [(-300 * kN, 0, 0, 0, 0, 150 * kNm)] * 3, code)
    for name in COMP + (LTB,):
        assert r[name].values["gamma_M1"] == 1.1 and r[name].values["fy"] == 275.0, name
    assert r[LTB].values["beta_LT"] == 0.8 and r[LTB].values["lambda_LT0"] == 0.3


def test_ltb_restrained_field():
    """FrameDesign.ltb_restrained: validated, saved in JSON, and old files without it open with
    False (CLAUDE.md: new fields get a default)."""
    with pytest.raises(ValueError, match="ltb_restrained must be True or False"):
        FrameDesign(ltb_restrained=1).check("F1")
    m = Model("m", "kN-m")
    m.add_material(Material("S", 2e8))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 1, 0, 0)
    from rafistruct import Section
    m.add_section(Section("s", "S", 1.0, 1.0, 1.0, 1.0))
    m.add_frame("F1", "A", "B", "s")
    m.set_frame_design("F1", ltb_restrained=True)
    d = json.loads(json.dumps(m.to_dict()))
    assert d["frame_design"]["F1"]["ltb_restrained"] is True
    del d["frame_design"]["F1"]["ltb_restrained"]
    assert Model.from_dict(d).design_data("F1").ltb_restrained is False
    r = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(ltb_restrained=True),
             [(0, 0, 0, 0, 0, 100 * kNm)] * 3, EC3())
    assert LTB not in r and "bending M3" in r


@pytest.mark.parametrize("drop", ["E", "G", "I3", "I2"])
def test_missing_member_data_is_not_supported(drop):
    """Member buckling without E, G, I3 or I2 is not supported (never skipped), with the missing
    item named; the records carry the combination, station, fy and gamma factors."""
    sec = dict(UKB_457_191_67)
    mat = {"name": "steel", "fy": 275.0, "E": E, "G": G}
    if drop in ("E", "G"):
        mat[drop] = None
    else:
        sec[drop] = None
    st = [StationForces("C", x, np.array([-100 * kN, 0, 0, 0, 0, m * kNm]))
          for x, m in ((0.0, 10.0), (500.0, 50.0), (1000.0, 20.0))]
    st[0].forces[0] = -200 * kN
    md = MemberData("F1", 1000.0, sec, mat, FrameDesign(), ["C"], st)
    r = {c.name: c for c in EC3().check_member(md)}
    label = f"material {drop}" if drop in ("E", "G") else drop
    for name in COMP:
        assert r[name].status == NOT_SUPPORTED and r[name].clause == "EN 1993-1-1 6.3.1"
        assert r[name].reason == (f"member buckling needs {label}, which the member data does "
                                  "not have")
        assert (r[name].combination, r[name].station) == ("C", 0.0)
        assert r[name].values["gamma_M1"] == 1.0
    assert r[LTB].status == NOT_SUPPORTED and r[LTB].clause == "EN 1993-1-1 6.3.2"
    assert r[LTB].station == 500.0
    md.design = FrameDesign(ltb_restrained=True)
    assert LTB not in {c.name for c in EC3().check_member(md)}


def test_missing_data_with_small_forces_and_non_positive_values():
    """A compression of 0.5 N and a moment of 0.6 N mm (above the noise threshold) still report
    the missing data; a value of 0 counts as missing, a small positive value does not."""
    md = MemberData("F1", 1000.0, dict(UKB_457_191_67, I2=None), {"fy": 275.0, "E": E, "G": G},
                    FrameDesign(), ["C"],
                    [StationForces("C", 0.0, np.array([-0.5, 0, 0, 0, 0, 0.6]))])
    r = {c.name: c for c in EC3().check_member(md)}
    assert all(r[n].status == NOT_SUPPORTED for n in COMP + (LTB,))
    md.section = dict(UKB_457_191_67, I2=0.0)
    r = {c.name: c for c in EC3().check_member(md)}
    assert r[LTB].reason.startswith("member buckling needs I2,")
    md.section = dict(UKC_305_305_97, I3=0.5)
    r = {c.name: c for c in EC3().check_member(md)}
    assert r["flexural buckling major"].ratio is not None


def test_missing_data_lists_every_item_and_tension_has_no_buckling():
    sec = dict(UKB_457_191_67, I2=None, I3=None)
    md = MemberData("F1", 1000.0, sec, {"fy": 275.0}, FrameDesign(), ["C"],
                    [StationForces("C", 0.0, np.array([-1 * kN, 0, 0, 0, 0, 0]))])
    r = {c.name: c for c in EC3().check_member(md)}
    assert r["torsional buckling"].reason.startswith(
        "member buckling needs material E, material G, I3, I2, which")
    assert LTB not in r
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(), [(100 * kN, 0, 0, 0, 0, 0)] * 3, EC3())
    assert not set(COMP + (LTB, "interaction (6.61)", "interaction (6.62)")) & set(r)


def test_iw_from_sn003_when_the_section_has_none():
    """SN003b Eq. (4): Iw = Iz (h - tf)^2 / 4 gives 0.704 dm6 for 457x191x67 (P363: 0.705 dm6), so
    Mcr is within 0.2 % of the value with the tabulated Iw; the clause says where Iw came from."""
    f = [(-50 * kN, 0, 0, 0, 0, 150 * kNm)] * 3
    a = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(), f, EC3())
    b = _run(dict(UKB_457_191_67, Iw=None), 275.0, 6000.0, FrameDesign(), f, EC3())
    c = _run(dict(UKC_305_305_97, Iw=None), 275.0, 6000.0, FrameDesign(), f, EC3())
    assert b[LTB].values["Mcr"] == pytest.approx(a[LTB].values["Mcr"], rel=0.002)
    assert b[LTB].values["Mcr"] != a[LTB].values["Mcr"]
    assert "Iw = Iz (h - tf)^2 / 4 (NCCI SN003b Eq. (4))" in b[LTB].clause
    assert a[LTB].clause.endswith("section Iw")
    assert c["torsional buckling"].clause.endswith("Ncr,T NCCI SN001, Iw = Iz (h - tf)^2 / 4 "
                                                   "(NCCI SN003b Eq. (4))")
    assert "SN001" not in c["flexural buckling minor"].clause


# --------------------------------------------------------------------- 6.3.1 records
def test_compression_records_and_gamma_m1():
    """(6.47) Nb,Rd = chi A fy / gamma_M1 with gamma_M1 = 1.1; the records keep A, Ncr, Lcr."""
    r1 = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), [(-1000 * kN, 0, 0, 0, 0, 0)] * 3,
              EC3())
    r2 = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), [(-1000 * kN, 0, 0, 0, 0, 0)] * 3,
              EC3(gamma_M1=1.1))
    for name in COMP:
        c1, c2 = r1[name], r2[name]
        assert c2.capacity == pytest.approx(c1.values["chi"] * 123e2 * 275.0 / 1.1, rel=1e-12)
        assert c2.ratio == pytest.approx(c2.demand / c2.capacity, rel=1e-12)
        assert c2.demand == 1000 * kN and c2.values["A"] == 123e2
        assert c2.values["Lcr"] == 6000.0 and c2.values["Ncr"] > 0.0
        assert (c2.combination, c2.station) == ("C", 0.0)
    assert r1["flexural buckling major"].values["Ncr"] == pytest.approx(
        math.pi ** 2 * E * 22200e4 / 6000.0 ** 2, rel=1e-12)     # Euler, EN 1993-1-1 6.3.1.3


def test_compression_skip_uses_gamma_m0_and_the_limits():
    """6.3.1.2(4): NEd <= 0.04 Ncr (boundary included) -> cross-section resistance A fy / gamma_M0;
    above it the buckling resistance."""
    r = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), [(-100 * kN, 0, 0, 0, 0, 0)] * 3,
             EC3(gamma_M0=1.1))
    for name in COMP:
        ncr = r[name].values["Ncr"]
        at = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), [(-0.04 * ncr, 0, 0, 0, 0, 0)] * 3,
                  EC3(gamma_M0=1.1))[name]
        assert at.clause.startswith("6.3.1.2(4): buckling effects may be ignored; cross-section "
                                    "check 6.2.4"), name
        assert at.capacity == pytest.approx(123e2 * 275.0 / 1.1, rel=1e-12)
        assert at.ratio == pytest.approx(0.04 * ncr / (123e2 * 275.0 / 1.1), rel=1e-12)
        assert at.demand == pytest.approx(0.04 * ncr, rel=1e-12)
        assert at.values["A"] == 123e2 and at.values["Ncr"] == ncr
        above = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(),
                     [(-0.0401 * ncr, 0, 0, 0, 0, 0)] * 3, EC3(gamma_M0=1.1))[name]
        assert above.clause.startswith("6.3.1.1 (6.46), (6.47)"), name


def test_compression_slenderness_limit_0_2():
    """6.3.1.2(4): lambda <= 0.2 -> buckling ignored. With NEd <= Npl this coincides with
    NEd <= 0.04 Ncr, so the limit on its own shows only above Npl: 305x305x97, 2.2 m,
    NEd = 1.2 Npl (lambda_y = 0.19, NEd > 0.04 Ncr,y)."""
    r = _run(UKC_305_305_97, 275.0, 2200.0, FrameDesign(), [(-4060 * kN, 0, 0, 0, 0, 0)] * 3,
             EC3())
    y = r["flexural buckling major"]
    assert y.values["lambda_bar"] < 0.2 and 4060 * kN > 0.04 * y.values["Ncr"]
    assert y.clause.startswith("6.3.1.2(4)")


def test_compression_clauses_and_not_supported_reasons():
    r = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), [(-1000 * kN, 0, 0, 0, 0, 0)] * 3,
             EC3())
    assert r["flexural buckling major"].clause == ("6.3.1.1 (6.46), (6.47); 6.3.1.3 (6.50); "
                                                   "6.3.1.2 (6.49), Table 6.2 curve b")
    assert r["flexural buckling minor"].clause == ("6.3.1.1 (6.46), (6.47); 6.3.1.3 (6.50); "
                                                   "6.3.1.2 (6.49), Table 6.2 curve c")
    assert r["torsional buckling"].clause == ("6.3.1.1 (6.46), (6.47); 6.3.1.4 (6.52); 6.3.1.2 "
                                              "(6.49), Table 6.2 curve c; Ncr,T NCCI SN001, "
                                              "section Iw")
    # class 4 under compression (457x191x67 S355: web c/t 48 > 42 eps): every mode, all records
    r = _run(UKB_457_191_67, 355.0, 6000.0, FrameDesign(), [(-500 * kN, 0, 0, 0, 0, 0)] * 3,
             EC3())
    for name in COMP:
        assert r[name].status == NOT_SUPPORTED and r[name].clause == "6.3.1.1(3) (6.48)"
        assert r[name].reason == ("class 4 cross-section in compression: Aeff (EN 1993-1-5) is not "
                                  "supported")
        assert (r[name].combination, r[name].station) == ("C", 0.0)
        assert r[name].values["gamma_M1"] == 1.0 and r[name].values["fy"] == 355.0
    # rolled, h/b > 1.2, tf > 100 mm: no curve in Table 6.2, every mode reported
    thick = dict(UKB_457_191_67, dims={"depth": 600.0, "flange_width": 400.0,
                                       "flange_thickness": 105.0, "web_thickness": 60.0,
                                       "root_radius": 20.0})
    r = _run(thick, 275.0, 6000.0, FrameDesign(), [(-500 * kN, 0, 0, 0, 0, 0)] * 3, EC3())
    for name in COMP:
        assert r[name].status == NOT_SUPPORTED and r[name].clause == "6.3.1.2 Table 6.2"
        assert r[name].reason == ("rolled I-section with h/b > 1.2 and tf > 100 mm has no "
                                  "buckling curve in Table 6.2")
        assert (r[name].combination, r[name].station) == ("C", 0.0)
        assert r[name].values["gamma_M1"] == 1.0 and r[name].values["fy"] == 275.0


def test_buckling_lengths_from_the_design_data():
    """Lcr,y = k_major l_major L, Lcr,z = k_minor l_minor L, Lcr,T = k_ltb l_ltb L."""
    d = FrameDesign(k_major=0.7, l_major=0.8, k_minor=0.9, l_minor=0.5, k_ltb=1.2, l_ltb=0.25)
    r = _run(UKC_305_305_97, 275.0, 10000.0, d, [(-1000 * kN, 0, 0, 0, 0, 0)] * 3, EC3())
    assert r["flexural buckling major"].values["Lcr"] == pytest.approx(0.7 * 0.8 * 10000.0)
    assert r["flexural buckling minor"].values["Lcr"] == pytest.approx(0.9 * 0.5 * 10000.0)
    assert r["torsional buckling"].values["Lcr"] == pytest.approx(1.2 * 0.25 * 10000.0)


# --------------------------------------------------------------------- 6.3.2 records
def test_ltb_records_and_gamma_m1():
    """(6.55) Mb,Rd = chi_LT W fy / gamma_M1; the record keeps W, L, k, lambda_LT0."""
    d = FrameDesign(k_ltb=0.9, l_ltb=0.5)
    r = _run(UKB_457_191_67, 275.0, 12000.0, d, [(0, 0, 0, 0, 0, 150 * kNm)] * 3,
             EC3(gamma_M1=1.1))
    c = r[LTB]
    assert c.capacity == pytest.approx(c.values["chi_LT"] * 1470e3 * 275.0 / 1.1, rel=1e-12)
    assert c.ratio == pytest.approx(150 * kNm / c.capacity, rel=1e-12)
    assert (c.values["W"], c.values["L"], c.values["k"]) == (1470e3, 6000.0, 0.9)
    assert c.values["lambda_LT0"] == 0.4 and c.values["C1"] == 1.0
    assert c.values["Mcr"] == pytest.approx(mcr_doubly_symmetric(
        E, G, 1450e4, 37.1e4, 0.705e12, 6000.0, 1.0, k=0.9), rel=1e-12)
    assert c.clause == ("6.3.2.1 (6.54), (6.55); 6.3.2.2 (6.56), Table 6.4 curve b; Mcr NCCI "
                        "SN003b Eq. (1), C1 1.0: intermediate lateral restraints (safe side, SCI "
                        "P363 note 8.1(b)), section Iw")


def test_ltb_skip_limits_and_gamma_m0():
    """6.3.2.2(4): MEd <= lambda_LT0^2 Mcr (boundary included) -> cross-section resistance
    W fy / gamma_M0; also lambda_LT <= lambda_LT0."""
    code = EC3(gamma_M0=1.1)
    r = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(), [(0, 0, 0, 0, 0, 50 * kNm)] * 3, code)
    mcr = r[LTB].values["Mcr"]
    at = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(),
              [(0, 0, 0, 0, 0, 0.4 ** 2 * mcr)] * 3, code)[LTB]
    assert at.clause.startswith("6.3.2.2(4): lateral-torsional buckling may be ignored; "
                                "cross-section check 6.2.5; Mcr NCCI SN003b Eq. (1), C1 ")
    assert at.capacity == pytest.approx(1470e3 * 275.0 / 1.1, rel=1e-12)
    assert at.ratio == pytest.approx(0.16 * mcr / at.capacity, rel=1e-12)
    assert at.demand == pytest.approx(0.16 * mcr, rel=1e-12) and at.values["Mcr"] == mcr
    assert at.values["lambda_LT"] > 0.4
    above = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(),
                 [(0, 0, 0, 0, 0, 0.161 * mcr)] * 3, code)[LTB]
    assert above.clause.startswith("6.3.2.1")
    # lambda_LT <= 0.4 alone (MEd above 0.16 Mcr needs MEd > Mc,Rd): 1.6 m, MEd = 1.2 Wpl fy
    short = _run(UKB_457_191_67, 275.0, 1600.0, FrameDesign(),
                 [(0, 0, 0, 0, 0, 1.2 * 1470e3 * 275.0)] * 3, code)[LTB]
    assert short.values["lambda_LT"] < 0.4 and short.clause.startswith("6.3.2.2(4)")
    assert 1.2 * 1470e3 * 275.0 > 0.16 * short.values["Mcr"]


def test_ltb_class_3_uses_wel_and_class_4_is_not_supported():
    """6.3.2.1(3): Wy = Wel,y for class 3 (305x305x97 S355, flange class 3), not supported for
    class 4 (flange c/t above 14 eps)."""
    r = _run(UKC_305_305_97, 355.0, 9000.0, FrameDesign(), [(0, 0, 0, 0, 0, 200 * kNm)] * 3,
             EC3())
    assert r[LTB].values["class"] == 3.0 and r[LTB].values["W"] == 1450e3
    wide = dict(UKC_305_305_97, dims=dict(UKC_305_305_97["dims"], flange_width=500.0))
    r = _run(wide, 355.0, 9000.0, FrameDesign(), [(0, 0, 0, 0, 0, 200 * kNm)] * 3, EC3())
    assert r[LTB].status == NOT_SUPPORTED and r[LTB].clause == "6.3.2.1(3)"
    assert r[LTB].reason == "class 4 cross-section: Weff,y (EN 1993-1-5) is not supported"
    assert (r[LTB].combination, r[LTB].station) == ("C", 0.0)
    assert r[LTB].values["gamma_M1"] == 1.0 and r[LTB].values["fy"] == 355.0


def test_ltb_class_uses_the_axial_force_at_the_moment_station():
    """The class for 6.3.2 is taken with the axial force at the station of MEd: 457x191x67 S355
    is class 3 in bending with 1100 kN (P364 Example 12 forces), class 1 without."""
    f = [(-1100 * kN, 0, 0, 0, 0, 146.1 * kNm), (0, 0, 0, 0, 0, 100 * kNm), (0, 0, 0, 0, 0, 0)]
    r = _run(UKB_457_191_67, 355.0, 6000.0, FrameDesign(), f, EC3())
    assert r[LTB].values["class"] == 3.0
    f = [(0, 0, 0, 0, 0, 146.1 * kNm), (-1100 * kN, 0, 0, 0, 0, 100 * kNm), (0, 0, 0, 0, 0, 0)]
    r = _run(UKB_457_191_67, 355.0, 6000.0, FrameDesign(), f, EC3())
    assert r[LTB].values["class"] == 1.0


def test_rolled_method_with_a_non_linear_diagram_has_kc_1():
    """Table 6.6 kc is used only for a linear diagram; otherwise kc = 1 and f = 1."""
    f = [(0, 0, 0, 0, 0, m * kNm) for m in (-100, 50, 80, 50, -100)]
    r = _run(UKB_457_191_67, 275.0, 9000.0, FrameDesign(), f, EC3(ltb_method="rolled"))
    assert r[LTB].values["kc"] == 1.0 and r[LTB].values["f"] == 1.0
    assert r[LTB].values["C1"] == 1.0


def test_rolled_method_chi_mod_is_limited_to_1():
    """(6.58): chi_LT,mod = chi_LT / f <= 1 (JRC EUR 27346 Eq. (1.59)). Double curvature
    (psi = -1, kc = 0.60) and lambda_LT just above 0.4: chi_LT / f > 1."""
    f = [(0, 0, 0, 0, 0, (-1.0 + 2.0 * k / 10) * 400 * kNm) for k in range(11)]
    r = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), f, EC3(ltb_method="rolled"))
    c = r[LTB]
    assert c.values["chi_LT_6_57"] / c.values["f"] > 1.0
    assert c.values["chi_LT"] == 1.0


# ------------------------------------------------------------------------- C1
def _ltb(f, design, L=6000.0, x0=0.0):
    n = len(f)
    st = [StationForces("C", x0 + (L - x0) * k / (n - 1), np.array(v, dtype=float))
          for k, v in enumerate(f)]
    md = MemberData("F1", L, UKB_457_191_67, {"fy": 275.0, "E": E, "G": G}, design, ["C"], st)
    return {c.name: c for c in EC3().check_member(md)}[LTB]


def test_c1_from_the_diagram_and_its_notes():
    lin = [(0, 0, 0, 0, 0, m * kNm) for m in (100.0, 50.0, 0.0)]              # psi = 0
    c = _ltb(lin, FrameDesign())
    assert c.values["C1"] == 1.77 and "C1 NCCI SN003b Table 3.1, psi = 0.000" in c.clause
    c = _ltb(lin[:1] + lin[2:], FrameDesign())                               # two stations
    assert c.values["C1"] == 1.77
    c = _ltb([(0, 0, 0, 0, 0, m * kNm) for m in (0.0, 50.0, 100.0)], FrameDesign())
    assert c.values["C1"] == 1.77                                            # larger end at j
    c = _ltb([(0, 0, 0, 0, 0, m * kNm) for m in (-100.0, 0.0, 100.0)], FrameDesign())
    assert c.values["C1"] == 2.55                                            # psi = -1
    c = _ltb(lin, FrameDesign(C1=1.5))
    assert c.values["C1"] == 1.5 and "C1 given in the design data" in c.clause
    c = _ltb(lin, FrameDesign(l_ltb=0.5))
    assert c.values["C1"] == 1.0 and ("C1 1.0: intermediate lateral restraints (safe side, SCI "
                                      "P363 note 8.1(b))") in c.clause
    c = _ltb([(0, 0, 0, 0, 0, m * kNm) for m in (100.0, 60.0, 0.0)], FrameDesign())
    assert c.values["C1"] == 1.0 and ("C1 1.0: moment diagram not linear (safe side, SCI P363 "
                                      "note 8.1(b))") in c.clause


def test_c1_linearity_tolerance_and_offset_stations():
    """Rounding noise of 1e-9 of the peak keeps a diagram linear; 1e-3 does not. Stations that do
    not start at x = 0 are handled."""
    base = [100.0, 75.0, 50.0, 25.0, 0.0]
    noisy = [(0, 0, 0, 0, 0, (m + (1e-7 if k == 2 else 0.0)) * kNm) for k, m in enumerate(base)]
    assert _ltb(noisy, FrameDesign()).values["C1"] == 1.77
    bent = [(0, 0, 0, 0, 0, (m + (0.1 if k == 2 else 0.0)) * kNm) for k, m in enumerate(base)]
    assert _ltb(bent, FrameDesign()).values["C1"] == 1.0
    lin = [(0, 0, 0, 0, 0, m * kNm) for m in base]
    assert _ltb(lin, FrameDesign(), L=6000.0, x0=1500.0).values["C1"] == 1.77


# ------------------------------------------------------------------- combinations
def test_every_combination_is_checked_and_the_largest_ratio_kept():
    """Member checks run for each combination (one without stations is skipped); the governing
    one is kept, whichever branch the earlier combinations took."""
    sec = UKC_305_305_97
    mat = {"fy": 275.0, "E": E, "G": G}

    def st(c, f):
        return [StationForces(c, x, np.array(f, dtype=float)) for x in (0.0, 3000.0, 6000.0)]

    small = (-1 * kN, 0, 0, 0, 0, 1 * kNm)          # buckling and LTB skipped by the limits
    big = (-300 * kN, 0, 0, 0, 0, 150 * kNm)
    md = MemberData("F1", 6000.0, sec, mat, FrameDesign(), ["E", "A", "B"],
                    st("A", small) + st("B", big))
    r = {c.name: c for c in EC3().check_member(md)}
    for name in COMP + (LTB,):
        assert r[name].combination == "B", name
    assert r["interaction (6.61)"].combination == "B"
    # earlier combination ends in "not supported" branches: later ones are still checked
    md = MemberData("F1", 6000.0, UKB_457_191_67, dict(mat, fy=355.0), FrameDesign(), ["A", "B"],
                    st("A", (-1100 * kN, 0, 0, 0, 0, 0)) + st("B", (-10 * kN, 0, 0, 0, 0, 0)))
    r = {c.name: c for c in EC3().check_member(md)}
    assert r["flexural buckling major"].status == NOT_SUPPORTED          # class 4 in "A" kept
    md = MemberData("F1", 6000.0, dict(sec, I2=None), mat, FrameDesign(), ["A", "B"],
                    st("A", (0, 0, 0, 0, 0, 10 * kNm)) + st("B", (-10 * kN, 0, 0, 0, 0, 0)))
    r = {c.name: c for c in EC3().check_member(md)}
    assert r["torsional buckling"].combination == "B"
    md = MemberData("F1", 6000.0, sec, mat, FrameDesign(ltb_restrained=True), ["A", "B"],
                    st("A", (0, 0, 0, 0, 0, 10 * kNm)) + st("B", (-300 * kN, 0, 0, 0, 0, 0)))
    r = {c.name: c for c in EC3().check_member(md)}
    assert r["flexural buckling minor"].combination == "B"
    wide = dict(UKC_305_305_97, dims=dict(UKC_305_305_97["dims"], flange_width=500.0))
    md = MemberData("F1", 6000.0, wide, dict(mat, fy=355.0), FrameDesign(), ["A", "B"],
                    st("A", (0, 0, 0, 0, 0, 10 * kNm)) + st("B", (-10 * kN, 0, 0, 0, 0, 0)))
    r = {c.name: c for c in EC3().check_member(md)}
    assert r[LTB].status == NOT_SUPPORTED and r[LTB].combination == "A"
    assert r["flexural buckling major"].combination == "B"


def test_member_interaction_record_and_noise():
    """Compression with bending about either axis, however small but above the noise threshold
    (1e-9 of the plastic resistance), gives the interaction records; noise does not."""
    def run(P, M2, M3):
        return _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(), [(P, 0, 0, 0, M2, M3)] * 3,
                    EC3())
    npl, mply, mplz = 85.5e2 * 275.0, 1470e3 * 275.0, 237e3 * 275.0
    r = run(-0.5, 0.0, 0.6)
    mi = r["interaction (6.61)"]       # 457x191x67 S275 is class 4 in compression
    assert mi.status == NOT_SUPPORTED and mi.clause == "6.3.3(4) (6.61), (6.62), Annex B"
    assert mi.reason == ("flexural buckling (6.3.1) of this member is not supported, so chi_y "
                         "and chi_z are not known")
    assert (mi.combination, mi.station) == ("C", 0.0) and mi.values["gamma_M1"] == 1.0
    assert "interaction (6.61)" in run(-0.5, 0.6, 0.0)
    assert "interaction (6.61)" not in run(-0.5 * 1e-9 * npl, 0.0, 10 * kNm)
    assert "interaction (6.61)" not in run(-10 * kN, 0.5e-9 * mplz, 0.5e-9 * mply)
    assert "interaction (6.61)" not in run(10 * kN, 0.0, 10 * kNm)
    # noise in P and M3 does not start the member checks
    r = run(-1e-9 * npl, 0.0, 1e-9 * mply)
    assert not set(COMP + (LTB,)) & set(r)
    r = run(-1.01e-9 * npl, 0.0, 1.01e-9 * mply)
    assert set(COMP + (LTB,)) <= set(r)
    # Mz noise is relative to Wpl,z fy / gamma_M0
    code = EC3(gamma_M0=1.1)
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(),
             [(-10 * kN, 0, 0, 0, 1.01e-9 * mplz / 1.1, 0)] * 3, code)
    assert "interaction (6.61)" in r
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(),
             [(-10 * kN, 0, 0, 0, 0.99e-9 * mplz / 1.1, 0)] * 3, code)
    assert "interaction (6.61)" not in r
    at = 1e-9 * 237e3 * 275.0 / 1.1          # exactly the threshold: still noise
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(), [(-10 * kN, 0, 0, 0, at, 0)] * 3, code)
    assert "interaction (6.61)" not in r


def test_noise_thresholds_use_gamma_m0():
    """The P and M3 noise thresholds are 1e-9 of A fy / gamma_M0 and Wpl,y fy / gamma_M0."""
    code = EC3(gamma_M0=1.1)
    npl, mply = 85.5e2 * 275.0 / 1.1, 1470e3 * 275.0 / 1.1
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(),
             [(-1.01e-9 * npl, 0, 0, 0, 0, 1.01e-9 * mply)] * 3, code)
    assert set(COMP + (LTB,)) <= set(r)
    r = _run(UKB_457_191_67, 275.0, 6000.0, FrameDesign(),
             [(-0.99e-9 * npl, 0, 0, 0, 0, 0.99e-9 * mply)] * 3, code)
    assert not set(COMP + (LTB,)) & set(r)


def test_station_of_the_most_compressed_and_largest_moment():
    f = [(-100 * kN, 0, 0, 0, 0, 20 * kNm), (-300 * kN, 0, 0, 0, 0, 50 * kNm),
         (-200 * kN, 0, 0, 0, 0, 90 * kNm)]
    r = _run(UKC_305_305_97, 275.0, 6000.0, FrameDesign(), f, EC3())
    assert r["flexural buckling minor"].station == 3000.0
    assert r["flexural buckling minor"].demand == 300 * kN
    assert r[LTB].station == 6000.0 and r[LTB].demand == 90 * kNm
    assert r["interaction (6.61)"].station == 6000.0      # station of the largest moment
