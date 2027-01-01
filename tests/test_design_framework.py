"""Tests of the shared design framework (roadmap step 3.2): unit conversion, design combinations,
stations, result types.

References:
- Unit factors: NIST Special Publication 811 (2008), Appendix B.8/B.9 (exact definitions;
  1 ksi = 6.894 757 MPa, 1 kip ft = 1.355 818 kN m as listed there).
- Simply supported beam, uniform load q over the left half of the span L: R_A = 3qL/8, maximum
  moment 9qL^2/128 at x = 3L/8. Point load P at a: M_max = P a b / L, V = P b / L left of the load
  and -P a / L right of it (any structural analysis textbook, for example Hibbeler, Structural
  Analysis, beam deflection/moment tables).
"""
import json
import math

import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import (FAIL, NOT_SUPPORTED, PASS, CheckResult, DesignUnits, MemberResult,
                                  check_members, design_combinations, member_data, station_positions)
from rafistruct.model import PINNED

L, Q, P, A_POS = 6.0, 12.0, 30.0, 2.0      # m, kN/m, kN, m


def _beam(units="kN-m") -> Model:
    m = Model("Beam", units)
    m.add_material(Material("S355", 2.1e8, 0.3, 0.0, fy=355e3))
    # published values, typed: ArcelorMittal Sections and Merchant Bars 2026-3, pages 58/59
    m.add_section(Section("IPE 300", "S355", 53.8e-4, 603.7e-8, 8356e-8, 19.91e-8,
                          As2=0.300 * 0.0071, As3=5 / 3 * 0.150 * 0.0107, shape="I",
                          dims={"depth": 0.300, "flange_width": 0.150, "flange_thickness": 0.0107,
                                "web_thickness": 0.0071, "root_radius": 0.015},
                          Wel2=80.50e-6, Wel3=557e-6, Wpl2=125.2e-6, Wpl3=628.3e-6, Iw=125.9e-9))
    m.add_section(Section("GEN", "S355", 5e-3, 1e-5, 8e-5, 1e-7))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("F1", "A", "B", "IPE 300")
    m.add_node("C", 0, 3, 0, restraint=PINNED)
    m.add_node("D", L, 3, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("F2", "C", "D", "GEN")
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", Q, 0.0, 0.5)
    m.add_distributed_load("Q", "F2", "Gravity", Q, 0.0, 0.5)
    m.add_load_case("P")
    m.add_point_load("P", "F1", "Gravity", P, A_POS, relative=False)
    m.add_point_load("P", "F2", "Gravity", P, A_POS, relative=False)
    m.add_combination("ULS-Q", {"Q": 1.5}, basis="EN1990")
    m.add_combination("ULS-P", {"P": 1.35}, basis="EN1990")
    m.add_combination("ENV", {"ULS-Q": 1.0, "ULS-P": 1.0}, kind="envelope", basis="EN1990")
    m.add_combination("LRFD", {"Q": 1.6}, basis="ASCE7")
    m.add_combination("SLS", {"Q": 1.0, "P": 1.0})
    return m


class ElasticStressCode:
    """Test-only "code": sigma = |P|/A + |M3|/Wel3 against fy at every station; not supported
    without Wel3. Not a real design rule; it only exercises the framework."""

    name = "test elastic stress"
    basis = "EN1990"

    def check_member(self, md):
        s, mat = md.section, md.material
        if s["Wel3"] is None:
            return [CheckResult.not_supported("stress", "test", "section has no elastic modulus")]
        out = []
        for st in md.stations:
            sig = abs(st["P"]) / s["A"] + abs(st["M3"]) / s["Wel3"]
            out.append(CheckResult("stress", "test", sig / mat["fy"], sig, mat["fy"],
                                   {"M3": st["M3"]}, st.combination, st.x))
        return out


@pytest.fixture(scope="module")
def analysis():
    return Analysis(_beam()).run()


def test_equilibrium(analysis):
    m = analysis.model
    total = 2 * (Q * L / 2)
    for case, load in (("Q", total), ("P", 2 * P)):
        rz = sum(analysis.reaction(case, n)[2] for n in ("A", "B", "C", "D"))
        assert abs(rz - load) <= 1e-9 * load


def test_unit_factors_nist_sp811():
    u = DesignUnits.of("kN-m")
    assert (u.force, u.length, u.stress, u.moment) == (1e3, 1e3, 1e-3, 1e6)
    k = DesignUnits.of("kip-in")
    assert k.stress == pytest.approx(6.894757, rel=1e-7)          # 1 ksi in MPa
    assert DesignUnits.of("kip-ft").moment == pytest.approx(1.355818e6, rel=1e-7)   # kip ft in N mm
    assert DesignUnits.of("kgf-cm").stress == pytest.approx(9.80665e-2, rel=1e-15)
    assert DesignUnits.of("tonf-m").force == 9806.65
    with pytest.raises(ValueError, match="Model 'x': units are not declared"):
        DesignUnits.of(None, "x")


def test_section_and_material_in_mm_mpa(analysis):
    u = DesignUnits.from_model(analysis.model)
    s = u.section(analysis.model.sections["IPE 300"])
    assert s["Wpl3"] == pytest.approx(628.3e3, rel=1e-12)       # mm3, ArcelorMittal table value
    assert s["Iw"] == pytest.approx(125.9e9, rel=1e-12)
    assert s["dims"]["depth"] == pytest.approx(300.0, rel=1e-12)
    mat = u.material(analysis.model.materials["S355"])
    assert mat["fy"] == pytest.approx(355.0, rel=1e-12) and mat["E"] == pytest.approx(210000.0, rel=1e-12)
    assert mat["fu"] is None


def test_design_combinations_basis_and_envelopes(analysis):
    m = analysis.model
    combos = design_combinations(m, analysis, "EN1990")
    assert [c.label for c in combos] == ["ULS-Q", "ULS-P", "ENV (ULS-Q)", "ENV (ULS-P)"]
    assert [c.label for c in design_combinations(m, analysis, "ASCE7")] == ["LRFD"]
    with pytest.raises(ValueError, match="Combination 'LRFD' has basis 'ASCE7'"):
        design_combinations(m, analysis, "EN1990", ["LRFD"])
    with pytest.raises(ValueError, match="Combination 'SLS' has basis None"):
        design_combinations(m, analysis, "EN1990", ["SLS"])
    with pytest.raises(ValueError, match="'Q' is a load case"):
        design_combinations(m, analysis, "EN1990", ["Q"])
    m2 = Model("NoBasis", "kN-m")
    with pytest.raises(ValueError, match="no load combination has basis 'EN1990'"):
        design_combinations(m2, analysis, "EN1990")
    with pytest.raises(ValueError, match="basis 'EC'"):
        m2.add_combination("X", {"Q": 1.0}, basis="EC")


def test_stations_include_load_positions(analysis):
    xs = station_positions(analysis.model, analysis, "F1", n_stations=5)
    for x in (0.0, 1.5, 3.0, 4.5, 6.0):                        # equal spacing
        assert any(abs(s - x) < 1e-12 for s in xs)
    assert sum(1 for s in xs if abs(s - A_POS) < 1e-6) == 2    # both sides of the point load
    with pytest.raises(ValueError, match="at least 2 stations"):
        station_positions(analysis.model, analysis, "F1", 1)


def test_scan_finds_closed_form_extremes(analysis):
    """With only 5 equally spaced stations the framework still finds the exact maximum moment of
    the half-span load (zero-shear point 3L/8) and the moment and shear jump at the point load."""
    rep = check_members(analysis, ElasticStressCode(), frames=["F1"], n_stations=5)
    checks = rep.members["F1"].checks

    def best(combo):
        return max((c for c in checks if c.combination == combo), key=lambda c: abs(c.values["M3"]))

    q = best("ULS-Q")
    assert abs(q.values["M3"]) == pytest.approx(9 * 1.5 * Q * L ** 2 / 128 * 1e6, rel=1e-9)   # N mm
    assert q.station == pytest.approx(3 * L / 8 * 1e3, rel=1e-9)
    p = best("ULS-P")
    assert abs(p.values["M3"]) == pytest.approx(1.35 * P * A_POS * (L - A_POS) / L * 1e6, rel=1e-6)
    assert p.station == pytest.approx(A_POS * 1e3, rel=1e-6)
    md = member_data(analysis.model, analysis, "F1",
                     design_combinations(analysis.model, analysis, "EN1990", ["ULS-P"]),
                     DesignUnits.from_model(analysis.model), 5)
    v = sorted(abs(s["V2"]) for s in md.forces("ULS-P") if abs(s.x - A_POS * 1e3) < 1e-3)
    assert v == pytest.approx(sorted([1.35 * P * A_POS / L * 1e3, 1.35 * P * (L - A_POS) / L * 1e3]), rel=1e-6)


def test_governing_check_and_statuses(analysis):
    rep = check_members(analysis, ElasticStressCode())
    f1, f2 = rep.members["F1"], rep.members["F2"]
    # governing: the larger of 9 x 1.5qL^2/128 = 9.11 kNm and 1.35 P ab/L = 36 kNm
    m_gov = max(9 * 1.5 * Q * L ** 2 / 128, 1.35 * P * A_POS * (L - A_POS) / L) * 1e6
    assert f1.ratio == pytest.approx(m_gov / 557e3 / 355.0, rel=1e-6)
    assert f1.status == PASS and f1.governing.combination in ("ULS-P", "ENV (ULS-P)")
    assert f2.status == NOT_SUPPORTED and f2.ratio is None
    assert f2.reason == "section has no elastic modulus"
    d = json.loads(rep.to_json())
    assert d["model_units"] == "kN-m" and d["design_units"] == "N, mm, MPa"
    assert d["members"][1]["status"] == "not supported" and d["members"][1]["ratio"] is None
    assert d["members"][0]["governing_check"] == "stress"


def test_result_rules():
    ok = CheckResult("a", "c1", 0.4)
    bad = CheckResult("b", "c2", 1.2)
    ns = CheckResult.not_supported("c", "c3", "class 4 section")
    assert (ok.status, bad.status, ns.status) == (PASS, FAIL, NOT_SUPPORTED)
    assert CheckResult("edge", "c", 1.0).status == PASS
    assert MemberResult("F", "x", [ok, bad]).status == FAIL
    m = MemberResult("F", "x", [ok, ns])
    assert m.status == NOT_SUPPORTED and m.ratio == 0.4 and m.reason == "class 4 section"
    with pytest.raises(ValueError, match="ratio must be a finite number"):
        CheckResult("n", "c", math.nan)
    with pytest.raises(ValueError, match="ratio must be a finite number"):
        CheckResult("n", "c", -0.1)
    with pytest.raises(ValueError, match="must give the reason"):
        CheckResult("n", "c", None)
    with pytest.raises(ValueError, match="no check was made"):
        MemberResult("F", "x", [])


def test_units_required():
    m = _beam(units=None)
    a = Analysis(m).run()
    with pytest.raises(ValueError, match="units are not declared"):
        check_members(a, ElasticStressCode())


def test_old_json_combination_without_basis():
    m = Model.from_dict({"name": "x", "combinations": [{"name": "C", "factors": {}, "kind": "linear"}]})
    assert m.combinations["C"].basis is None
    m.add_combination("D", {}, basis="ASCE7")
    assert Model.from_dict(m.to_dict()).combinations["D"].basis == "ASCE7"
