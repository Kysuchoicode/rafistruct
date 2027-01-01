"""Design framework tests added from the mutation testing report (ROADMAP 2.5.4).

References:
- Unit factors: NIST Special Publication 811 (2008), Appendix B.8/B.9 (exact definitions:
  1 cm = 10 mm, 1 m = 1000 mm, 1 kN = 1000 N).
- Simply supported beam of span L (any structural analysis textbook, for example Hibbeler,
  "Structural Analysis", beam tables): full uniform load q, maximum moment q L^2 / 8 at L / 2;
  uniform load q over the left half, maximum moment 9 q L^2 / 128 at 3L / 8; point load P at a,
  shear P b / L left of the load and -P a / L right of it.
"""
import json

import numpy as np
import pytest

from rafistruct import Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.design import (CheckResult, DesignReport, DesignUnits, MemberResult, check_members,
                                  design_combinations, member_data, station_positions)
from rafistruct.model import PINNED

ROLLER = (False, True, True, True, False, False)


# --- units ------------------------------------------------------------------------------------
def test_units_error_names_the_model():
    with pytest.raises(ValueError, match="Model 'model': units are not declared"):
        DesignUnits.of(None)
    with pytest.raises(ValueError, match="Model 'Frame A': units are not declared"):
        DesignUnits.from_model(Model("Frame A"))
    assert DesignUnits.from_model(Model("B", "kN-cm")) == DesignUnits("kN-cm", 1000.0, 10.0)


def test_length_power():
    u = DesignUnits.of("kN-cm")
    assert [u.length_power(n) for n in (1, 2, 3, 4, 6)] == pytest.approx([10.0, 1e2, 1e3, 1e4, 1e6],
                                                                          rel=1e-15)


def test_every_section_property_is_converted_with_its_length_power():
    """kN-cm model: a property of dimension length^n is multiplied by 10^n (1 cm = 10 mm)."""
    u = DesignUnits.of("kN-cm")
    s = Section("S", "C", A=2.0, I2=3.0, I3=4.0, J=5.0, As2=6.0, As3=7.0)
    s.shape, s.dims, s.source = "custom", {"depth": 30.0, "width": 20.0}, "test source"
    s.Wel2, s.Wel3, s.Wpl2, s.Wpl3, s.Iw = 8.0, 9.0, 10.0, 11.0, 12.0
    d = u.section(s)
    assert d["name"] == "S" and d["shape"] == "custom" and d["source"] == "test source"
    assert d["dims"] == pytest.approx({"depth": 300.0, "width": 200.0}, rel=1e-15)
    expected = {"A": 2e2, "As2": 6e2, "As3": 7e2, "I2": 3e4, "I3": 4e4, "J": 5e4, "Wel2": 8e3,
                "Wel3": 9e3, "Wpl2": 10e3, "Wpl3": 11e3, "Iw": 12e6}
    for k, v in expected.items():
        assert d[k] == pytest.approx(v, rel=1e-15), k
    assert d["rebar"] is None
    empty = u.section(Section("E", "C", A=1.0, I2=1.0, I3=1.0, J=1.0))
    assert empty["dims"] is None and empty["Wel3"] is None and empty["Iw"] is None


def test_rebar_lengths_are_converted_and_bar_counts_are_not():
    u = DesignUnits.of("kN-cm")
    s = Section.rectangle("R", "C", 30.0, 50.0)
    s.rebar = RebarLayout("beam", bar_diameter=2.0, cover=4.0, n_bars_2=3, n_bars_3=2,
                          cover_top=5.0, cover_bottom=6.0)
    r = u.section(s)["rebar"]
    assert r["kind"] == "beam" and r["n_bars_2"] == 3 and r["n_bars_3"] == 2
    assert (r["bar_diameter"], r["cover"], r["cover_top"], r["cover_bottom"]) == pytest.approx(
        (20.0, 40.0, 50.0, 60.0), rel=1e-15)


def test_every_material_property_is_converted():
    """kN-m model: stress x 1e-3 (kN/m2 -> N/mm2); unit weight x 1e-6 (kN/m3 -> N/mm3)."""
    u = DesignUnits.of("kN-m")
    m = Material("C", 3.0e7, 0.2, 25.0, fy=4.0e5, fu=5.0e5, fc=3.0e4, fyr=5.5e5)
    d = u.material(m)
    assert d["name"] == "C" and d["nu"] == 0.2
    expected = {"E": 3.0e4, "G": 3.0e7 / 2.4 * 1e-3, "weight": 25.0e-6, "fy": 400.0, "fu": 500.0,
                "fc": 30.0, "fyr": 550.0}
    for k, v in expected.items():
        assert d[k] == pytest.approx(v, rel=1e-12), k
    assert u.material(Material("X", 1.0, 0.3))["fc"] is None


# --- results ----------------------------------------------------------------------------------
def test_not_supported_keeps_every_field():
    c = CheckResult.not_supported("LTB", "EN 1993-1-1 6.3.2", "slender web", combination="C1",
                                  station=12.5)
    assert (c.name, c.clause, c.ratio, c.reason, c.combination, c.station) == (
        "LTB", "EN 1993-1-1 6.3.2", None, "slender web", "C1", 12.5)


def test_member_and_report_dictionaries():
    ok = CheckResult("bending", "6.2.5", 0.7, 7.0, 10.0, {"M": 7.0}, "C1", 250.0)
    ns = CheckResult.not_supported("torsion", "6.2.7", "torsion not supported")
    m = MemberResult("F1", "EC3", [ok, ns])
    d = m.to_dict()
    assert d["frame"] == "F1" and d["code"] == "EC3" and d["status"] == "not supported"
    assert (d["ratio"], d["governing_check"], d["clause"], d["combination"], d["station"]) == (
        0.7, "bending", "6.2.5", "C1", 250.0)
    assert d["reason"] == "torsion not supported"
    assert d["checks"][0] == {"name": "bending", "clause": "6.2.5", "ratio": 0.7, "demand": 7.0,
                              "capacity": 10.0, "values": {"M": 7.0}, "combination": "C1",
                              "station": 250.0, "reason": "", "status": "pass"}
    assert d["checks"][1]["status"] == "not supported"
    none = MemberResult("F2", "EC3", [ns]).to_dict()
    assert none["governing_check"] is None and none["clause"] is None
    assert none["combination"] is None and none["station"] is None
    rep = DesignReport("EN 1993-1-1 γM0", "kN-m", {"F1": m})
    assert rep.to_dict()["code"] == "EN 1993-1-1 γM0"
    text = rep.to_json(indent=2)
    assert "γM0" in text and "\n  " in text          # not escaped; keyword arguments passed on
    assert json.loads(text)["members"][0]["frame"] == "F1"


# --- framework --------------------------------------------------------------------------------
class M3Code:
    """Test-only "code": ratio = |M3| / 1e9 N mm at every station (exercises the framework)."""

    name = "test M3"
    basis = "EN1990"

    def check_member(self, md):
        return [CheckResult("M3", "test", abs(st["M3"]) / 1e9, abs(st["M3"]), 1e9,
                            {"M3": st["M3"], "M2": st["M2"]}, st.combination, st.x)
                for st in md.stations]


def _beam(L=6.0, units="kN-m"):
    m = Model("Beam", units)
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section("GEN", "S", 5e-3, 1e-5, 8e-5, 1e-7))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", L, 0, 0, restraint=ROLLER)
    m.add_frame("F1", "A", "B", "GEN")
    m.add_node("C", 0, 3, 0, restraint=PINNED)
    m.add_node("D", L, 3, 0, restraint=ROLLER)
    m.add_frame("F2", "C", "D", "GEN")
    return m


def _check_equilibrium(a, case, load):
    rz = sum(a.reaction(case, n)[2] for n in a.model.nodes)
    assert abs(rz - load) <= 1e-9 * abs(load)


def test_invalid_basis_and_undefined_combination():
    m = _beam()
    m.add_load_case("Q")
    m.add_combination("U", {"Q": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    with pytest.raises(ValueError, match="'EC2'"):
        design_combinations(m, a, "EC2")
    with pytest.raises(ValueError, match="'GHOST' is not defined"):
        design_combinations(m, a, "EN1990", ["GHOST"])


def test_envelope_component_factor_in_label_and_forces():
    """Envelope component with factor 2: label "ENV (2 x U)" and forces twice those of U."""
    L, q = 6.0, 10.0
    m = _beam(L)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", q)
    m.add_combination("U", {"Q": 1.0}, basis="EN1990")
    m.add_combination("ENV", {"U": 2.0}, kind="envelope", basis="EN1990")
    a = Analysis(m).run()
    _check_equilibrium(a, "Q", q * L)
    combos = design_combinations(m, a, "EN1990", ["ENV"])
    assert [(c.label, c.case, c.factor) for c in combos] == [("ENV (2 x U)", "U", 2.0)]
    md = member_data(m, a, "F1", combos, DesignUnits.from_model(m), 3)
    mid = [s for s in md.stations if abs(s.x - L / 2 * 1e3) < 1e-6][0]
    assert mid["M3"] == pytest.approx(2.0 * q * L ** 2 / 8 * 1e6, rel=1e-9)


def test_member_data_fields_and_default_station_count():
    L, q = 6.0, 10.0
    m = _beam(L)
    m.set_frame_design("F1", k_major=0.8, l_ltb=0.5)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", q)
    m.add_combination("U", {"Q": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    combos = design_combinations(m, a, "EN1990")
    md = member_data(m, a, "F1", combos, DesignUnits.from_model(m))
    assert md.frame == "F1" and md.length == pytest.approx(6000.0, rel=1e-15)
    assert md.combinations == ["U"]
    assert isinstance(md.design, FrameDesign) and md.design.k_major == 0.8 and md.design.l_ltb == 0.5
    assert md.section["name"] == "GEN" and md.material["name"] == "S"
    # 11 equally spaced stations (the zero-shear point L/2 is one of them)
    assert [s.x for s in md.stations] == pytest.approx(np.linspace(0, 6000.0, 11).tolist(), abs=1e-9)


def test_check_members_passes_frames_combinations_and_station_count():
    L, q = 6.0, 10.0
    m = _beam(L)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", q)
    m.add_distributed_load("Q", "F2", "Gravity", q)
    m.add_combination("U1", {"Q": 1.0}, basis="EN1990")
    m.add_combination("U2", {"Q": 1.5}, basis="EN1990")
    a = Analysis(m).run()
    _check_equilibrium(a, "Q", 2 * q * L)
    code = M3Code()
    rep = check_members(a, code, frames=["F1"], combinations=["U2"], n_stations=3)
    assert list(rep.members) == ["F1"] and rep.code == "test M3" and rep.units == "kN-m"
    f1 = rep.members["F1"]
    assert f1.frame == "F1" and f1.code == "test M3"
    assert {c.combination for c in f1.checks} == {"U2"}
    assert len(f1.checks) == 3
    assert f1.ratio == pytest.approx(1.5 * q * L ** 2 / 8 * 1e6 / 1e9, rel=1e-9)
    full = check_members(a, code)
    assert list(full.members) == ["F1", "F2"]
    assert len(full.members["F1"].checks) == 2 * 11
    with pytest.raises(KeyError, match="'F9'"):
        check_members(a, code, frames=["F9"])


def test_station_positions_relative_loads_other_frames_and_rounding():
    """Relative point and distributed loads give stations; loads on other frames do not; a load
    end that equals an equally spaced station up to rounding (0.2 x 6 = 1.2000000000000002) gives
    no extra station."""
    L = 6.0
    m = _beam(L)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", 1.0, 0.2, 0.7)          # 1.2 and 4.2: on the grid
    m.add_point_load("Q", "F1", "Gravity", 1.0, 0.3)                    # 1.8
    m.add_point_load("Q", "F1", "Gravity", 1.0, 0.5, relative=False)    # 0.5, below 1 length unit
    m.add_distributed_load("Q", "F1", "Gravity", 1.0, 0.25, 0.9, relative=False)
    m.add_point_load("Q", "F2", "Gravity", 1.0, 5.1, relative=False)     # other frame
    m.add_distributed_load("Q", "F2", "Gravity", 1.0, 0.33, 0.77)
    a = Analysis(m).run()
    xs = station_positions(m, a, "F1")
    eps = 1e-9 * L
    expected = sorted(np.linspace(0, L, 11).tolist() + [1.8 - eps, 1.8 + eps, 0.5 - eps, 0.5 + eps,
                                                        0.25, 0.9])
    assert xs == pytest.approx(expected, abs=1e-12)
    assert min(np.diff(xs)) > 0.5 * eps


def test_station_positions_two_stations_and_coincident_load_points():
    """Two stations are allowed; a point load and a distributed load starting at the same point
    give three stations there (a - eps, a, a + eps)."""
    L = 6.0
    m = _beam(L)
    m.add_load_case("Q")
    m.add_point_load("Q", "F1", "Gravity", 1.0, 2.0, relative=False)
    m.add_distributed_load("Q", "F1", "Gravity", 1.0, 2.0, 6.0, relative=False)
    a = Analysis(m).run()
    eps = 1e-9 * L
    assert station_positions(m, a, "F1", 2) == pytest.approx([0.0, 2.0 - eps, 2.0, 2.0 + eps, L],
                                                              abs=1e-13)


def test_zero_shear_point_in_last_interval_and_with_a_station_after_it():
    """Full uniform load, 2 and 4 stations: the maximum moment q L^2 / 8 at L / 2 is found."""
    L, q = 6.0, 10.0
    m = _beam(L)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", q)
    m.add_combination("U", {"Q": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    for n in (2, 4):
        rep = check_members(a, M3Code(), frames=["F1"], n_stations=n)
        g = rep.members["F1"].governing
        assert g.values["M3"] == pytest.approx(q * L ** 2 / 8 * 1e6, rel=1e-9)
        assert g.station == pytest.approx(L / 2 * 1e3, rel=1e-9)


def test_zero_shear_point_of_v3():
    """Horizontal load (local 3 direction) over the left half: maximum M2 = 9 q L^2 / 128 at 3L/8."""
    L, q = 6.0, 10.0
    m = _beam(L)
    m.add_load_case("H")
    m.add_distributed_load("H", "F1", "Y", q, 0.0, 0.5)
    m.add_combination("U", {"H": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    ry = sum(a.reaction("H", n)[1] for n in m.nodes)
    assert abs(ry + q * L / 2) <= 1e-9 * q * L / 2
    md = member_data(m, a, "F1", design_combinations(m, a, "EN1990"), DesignUnits.from_model(m), 5)
    best = max(md.stations, key=lambda s: abs(s["M2"]))
    assert abs(best["M2"]) == pytest.approx(9 * q * L ** 2 / 128 * 1e6, rel=1e-9)
    assert best.x == pytest.approx(3 * L / 8 * 1e3, rel=1e-9)


def test_no_extra_station_across_a_point_load_in_millimetre_models():
    """kN-mm model (L = 6000): the 2 x 1e-9 L interval across a point load is a jump, not a zero
    of the shear; only the two stations a -/+ eps are there."""
    L, P, a_pos = 6000.0, 30.0, 2000.0
    m = _beam(L, "kN-mm")
    m.add_load_case("P")
    m.add_point_load("P", "F1", "Gravity", P, a_pos, relative=False)
    m.add_combination("U", {"P": 1.0}, basis="EN1990")
    a = Analysis(m).run()
    _check_equilibrium(a, "P", P)
    md = member_data(m, a, "F1", design_combinations(m, a, "EN1990"), DesignUnits.from_model(m), 5)
    near = [s for s in md.stations if abs(s.x - a_pos) < 1e-3]
    assert len(near) == 2
    v = sorted(abs(s["V2"]) for s in near)
    b = L - a_pos
    assert v == pytest.approx(sorted([P * b / L * 1e3, P * a_pos / L * 1e3]), rel=1e-6)
