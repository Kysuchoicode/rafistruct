"""Gap tests of step 3.3c (EN 1993-1-1 6.3.3 with Annex B) found by mutation testing: branch
limits, which row of a table is used, the values recorded for hand checking, and the "not
supported" records. They check the code against the structure of the clauses (bounds, branch
choice, parameter use), not against numbers computed by RafiStruct. The numerical references are
in tests/test_design_ec3_interaction.py."""
import pytest

from rafistruct.design import NOT_SUPPORTED, MemberData, StationForces
from rafistruct.design.ec3 import EC3, cm_table_b3, k_factors
from rafistruct.model import FrameDesign

from test_design_ec3_buckling import E, G, UKB_457_191_67, UKC_305_305_97, _run, kN, kNm
from test_design_ec3_interaction import UKC_203_203_46, _ex11_forces

import numpy as np

I61, I62 = "interaction (6.61)", "interaction (6.62)"


# --------------------------------------------------------------------------- Table B.3
def test_cm_rows_and_notes():
    x = [1000.0, 2000.0, 3000.0]          # positions need not start at 0
    # concentrated load, alpha_s < 0 and psi < 0: 0.2 (-psi) - 0.8 alpha_s
    cm, note = cm_table_b3([1.0, -0.5, -0.5], x, "point")
    assert cm == pytest.approx(0.2 * 0.5 + 0.8 * 0.5)
    assert note == "Table B.3 alpha_s = -0.500, psi = -0.500, concentrated load"
    # alpha_h = Mh / Ms (not the product)
    cm, note = cm_table_b3([0.5, 2.0, 0.5], x, "uniform")
    assert cm == pytest.approx(0.95 + 0.05 * 0.25)
    assert note == "Table B.3 alpha_h = 0.250, psi = 1.000, uniform load"
    cm, note = cm_table_b3([0.0, 146.0, 0.0], x)
    assert note == ("Table B.3 alpha_h = 0.000, psi = 0.000, the larger of uniform and "
                    "concentrated load") and cm == pytest.approx(0.95)
    # the chord uses the positions relative to the first station
    cm, note = cm_table_b3([0.0, 0.5, 1.0], x)
    assert cm == pytest.approx(0.6) and note == "Table B.3 linear diagram, psi = 0.000"
    assert cm_table_b3([5.0], [0.0]) == (
        1.0, "1.0: one station only, the diagram is not known (safe side)")
    assert cm_table_b3([0.0, 1.0, -1.0, 0.0], [0.0, 1.0, 2.0, 3.0]) == (
        None, "moment diagram does not fit Table B.3 (span moments on both sides of the chord)")


# ------------------------------------------------------------------------ Tables B.1/B.2
def test_k_factor_bounds_and_branches():
    """Each expression is used up to its upper bound and the bound beyond it."""
    for cls, cy, cz, b_y, b_z in ((1, (1.5 - 0.2), (3.0 - 0.6), 0.8, 1.4),
                                   (3, 0.6 * 1.5, 0.6 * 1.5, 0.6, 0.6)):
        low = k_factors(cls, 0.7, 0.8, 0.6, 0.5, 0.5, 0.5, 0.5, False)
        if cls == 1:
            assert low["kyy"] == pytest.approx(0.7 * (1.0 + 0.3 * 0.5))
            assert low["kzz"] == pytest.approx(0.8 * (1.0 + 0.4 * 0.5))
        else:
            assert low["kyy"] == pytest.approx(0.7 * (1.0 + 0.3 * 0.5))
            assert low["kzz"] == pytest.approx(0.8 * (1.0 + 0.3 * 0.5))
        high = k_factors(cls, 0.7, 0.8, 0.6, 1.5, 1.5, 0.5, 0.5, False)
        assert cy > b_y and cz > b_z
        assert high["kyy"] == pytest.approx(0.7 * (1.0 + b_y * 0.5))
        assert high["kzz"] == pytest.approx(0.8 * (1.0 + b_z * 0.5))
    # class 2 is a "class 1 and 2" row, also for lambda_z < 0.4
    assert k_factors(2, 1.0, 1.0, 0.6, 0.5, 0.1, 0.05, 0.05, True)["kzy"] == pytest.approx(0.7)


# --------------------------------------------------------------------------- member level
def test_cm_rules_of_the_design_data():
    code = EC3()
    # a diagram that does not fit Table B.3 gives 1.0 with the reason
    f = [(-100 * kN, 0, 0, 0, 0, m * kNm) for m in (0.0, 10.0, -10.0, 0.0)]
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True), f, code)[I61]
    assert r.values["Cmy"] == 1.0
    assert ("Cmy 1.0: moment diagram does not fit Table B.3 (span moments on both sides of the "
            "chord) (safe side)") in r.clause
    # not braced: a Table B.3 value above 0.9 is kept
    f = [(-100 * kN, 0, 0, 0, 0, 10 * kNm)] * 3
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), f, code)[I61]
    assert r.values["Cmy"] == 1.0 and "Cmy Table B.3 linear diagram, psi = 1.000;" in r.clause


def test_values_recorded_and_gamma_m1():
    code = EC3(gamma_M1=1.1)
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True, braced_minor=True),
             _ex11_forces(), code)
    v = r[I61].values
    assert (v["fy"], v["gamma_M0"], v["gamma_M1"]) == (275.0, 1.0, 1.1)
    assert v["NRk"] == pytest.approx(58.7e2 * 275.0)
    assert v["lambda_y"] == r["flexural buckling major"].values["lambda_bar"]
    assert v["lambda_z"] == r["flexural buckling minor"].values["lambda_bar"]
    assert v["n_y"] == pytest.approx(590 * kN * 1.1 / (v["chi_y"] * v["NRk"]))
    assert v["n_z"] == pytest.approx(590 * kN * 1.1 / (v["chi_z"] * v["NRk"]))
    my = 30 * kNm * 1.1 / (v["chi_LT"] * v["My_Rk"])
    mz = 1 * kNm * 1.1 / v["Mz_Rk"]
    assert r[I61].ratio == pytest.approx(v["n_y"] + v["kyy"] * my + v["kyz"] * mz)
    assert r[I62].ratio == pytest.approx(v["n_z"] + v["kzy"] * my + v["kzz"] * mz)
    r = _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(braced_major=True, braced_minor=True,
                                                        ltb_restrained=True),
             _ex11_forces(), code)
    assert "; Annex B Table B.1 (laterally restrained member); Cmy" in r[I61].clause


def test_class_2_uses_plastic_moduli():
    """305x305x97 UKC S275: flange c/t = 8.6 between 9 eps and 10 eps, class 2."""
    f = [(-500 * kN, 0, 0, 0, 10 * kNm, 100 * kNm)] * 3
    v = _run(UKC_305_305_97, 275.0, 4000.0, FrameDesign(), f, EC3())[I61].values
    assert v["class"] == 2.0
    assert v["My_Rk"] == pytest.approx(1590e3 * 275.0) and v["Mz_Rk"] == pytest.approx(726e3 * 275.0)


def test_buckling_ignored_gives_chi_1():
    """6.3.1.2(4): NEd <= 0.04 Ncr, buckling ignored: chi = 1 in the interaction."""
    f = [(-5 * kN, 0, 0, 0, 0, 10 * kNm)] * 3
    r = _run(UKC_203_203_46, 275.0, 1000.0, FrameDesign(), f, EC3())
    assert r["flexural buckling minor"].clause.startswith("6.3.1.2(4)")
    assert r[I61].values["chi_y"] == 1.0 and r[I61].values["chi_z"] == 1.0


def test_station_and_not_supported_records():
    # minor axis moment only: the record is at the station of the largest Mz
    f = [(-100 * kN, 0, 0, 0, m * kNm, 0) for m in (1.0, 3.0, 2.0)]
    assert _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), f, EC3())[I61].station == 2500.0
    # a major axis moment just above the noise threshold (but below 1 N mm) places it at its own
    # station
    f = [(-100 * kN, 0, 0, 0, 1 * kNm, 0.6), (-100 * kN, 0, 0, 0, 3 * kNm, 0),
         (-100 * kN, 0, 0, 0, 2 * kNm, 0)]
    assert _run(UKC_203_203_46, 275.0, 5000.0, FrameDesign(), f, EC3())[I61].station == 0.0
    # class 4 anywhere along the member
    f = [(-100 * kN, 0, 0, 0, 0, 0), (-100 * kN, 0, 0, 0, 0, 10 * kNm)]
    r = _run(UKB_457_191_67, 355.0, 5000.0, FrameDesign(), f, EC3())
    assert r[I62].reason == ("class 4 cross-section at a station of the member under its N + M: "
                             "Aeff, Weff and the additional moments of 6.3.3(4) (EN 1993-1-5) "
                             "are not supported")
    # missing member data
    md = MemberData("F1", 1000.0, dict(UKC_203_203_46, I2=None), {"fy": 275.0, "E": E, "G": G},
                    FrameDesign(), ["C"],
                    [StationForces("C", 0.0, np.array([-1 * kN, 0, 0, 0, 0, 1 * kNm]))])
    r = {c.name: c for c in EC3().check_member(md)}
    for name in (I61, I62):
        assert r[name].status == NOT_SUPPORTED and r[name].clause == "EN 1993-1-1 6.3.3"
        assert r[name].reason.startswith("member buckling needs I2,")
