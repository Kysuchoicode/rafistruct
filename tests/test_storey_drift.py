"""Storey drifts and P-Delta sensitivity to TCVN 9386-1:2025, ROADMAP step 15.3.

References, all independent of RafiStruct:
- [1] A.K. Chopra, "Dynamics of Structures", 4th ed. 2012, 10.4 and 13.8: two-storey shear frame with masses 2m, m and storey
  stiffnesses 2k, k. With a flat spectrum A the storey drifts of the modes are written out in
  ``shear_drifts``.
- [2] rigid floor on cantilever columns: 3 x 3 matrices of tests/test_dynamics.py, solved by scipy.
- [3] TCVN 9386-1:2025 4.3.4, 4.4.2.2 and 4.4.3.2, worked out by hand.
"""
import math
import os
import sys

import numpy as np
import pytest
from scipy.linalg import eigh

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.spectra import Spectrum
from rafistruct.gui.checks import find_problems
from rafistruct.gui.document import Document
from rafistruct.storey_drift import SECOND_ORDER, open_levels, storey_drifts, storey_stability

HERE = os.path.dirname(__file__)
sys.path[:0] = [HERE, os.path.join(HERE, "..", "verification")]
from test_dynamics import G, XY, balance, flat, floor_matrices, floor_model  # noqa: E402

A = 0.2 * G


def shear_building(m=5.0, k=2000.0, h=(4.0, 3.0), P=(0.0, 0.0), **case):
    """Two rigid floors of 2 nodes on posts that only have a shear stiffness along X [1]. P: vertical load of the floors."""
    md = Model("shear", "kN-m")
    z = (0.0, h[0], h[0] + h[1])
    for i, M in enumerate((0.0, 2 * m, m)):
        for j, y in enumerate((-2.0, 2.0)):
            md.add_node(f"N{i}{j}", 0.0, y, z[i], FIXED if i == 0 else (False, False, True, True, True, False), mass=M / 2)
    for i, f in enumerate((2.0, 1.0)):
        md.add_link_property(f"P{i}", (False, True, False, False, False, False), (0, f * k / 2, 0, 0, 0, 0))      # local 2 = global X
        for j in range(2):
            md.add_link(f"L{i}{j}", f"N{i}{j}", f"N{i + 1}{j}", f"P{i}")
        md.add_diaphragm(f"F{i + 1}", [f"N{i + 1}0", f"N{i + 1}1"])
    md.active_dofs = (True, False, True, True, True, False)
    md.add_spectrum(flat())
    md.add_load_case("G")
    for i in (1, 2):
        for j in range(2):
            md.add_nodal_load("G", f"N{i}{j}", FZ=-P[i - 1] / 2)
    md.add_spectrum_case("EX", {"X": "S"}, **{"modal": "SRSS", "eccentricity": 0.0, "qd": 1.0, **case})
    md.add_combination("SEIS", {"G": 1.0, "EX": 1.0})
    return md


def shear_drifts(m, k):
    """Drifts of storeys 1 and 2 by hand [1]: u_n = Gamma_n phi_n A / w_n^2 with Gamma phi = (2/3, 4/3) and (1/3, -1/3)."""
    u1 = np.array([2 / 3, 4 / 3]) * A * 2 * m / k
    u2 = np.array([1 / 3, -1 / 3]) * A * m / (2 * k)
    return math.hypot(u1[0], u2[0]), math.hypot(u1[1] - u1[0], u2[1] - u2[0])


def test_shear_frame_drifts_of_the_modes_not_of_the_combined_displacements():
    m, k = 5.0, 2000.0
    an = Analysis(shear_building(m, k, qd=2.5, nu=0.4, nonstructural="ductile")).run()
    balance(an)
    d1, d2 = shear_drifts(m, k)
    top, first = (r for r in storey_drifts(an, "EX") if r.direction == "X")
    assert (top.floor, top.below, first.floor, first.below) == ("F2", "F1", "F1", "supports")
    assert (top.height, first.height) == (3.0, 4.0)
    assert first.drift == pytest.approx(2.5 * d1, rel=1e-9) and top.drift == pytest.approx(2.5 * d2, rel=1e-9)
    assert top.average == pytest.approx(top.drift, rel=1e-9)
    # the difference of the combined displacements is another, smaller number
    u = [an.displacement("EX", f"N{i}0")[0][0] for i in (1, 2)]
    assert 2.5 * (u[1] - u[0]) < 0.99 * top.drift
    assert top.reduced == pytest.approx(0.4 * 2.5 * d2 / 3.0, rel=1e-9) and top.limit == 0.0075
    assert top.ratio == pytest.approx(top.reduced / 0.0075) and top.status == ("pass" if top.ratio <= 1 else "fail")


def test_drift_limits():
    """4.4.3.2(1): the same drift against 0.005, 0.0075 and 0.010 h (4.31) to (4.33), placed between the second and the third."""
    d2 = shear_drifts(5.0, 2000.0)[1]
    qd = 0.009 * 3.0 / 0.5 / d2
    for kind, limit, status in (("brittle", 0.005, "fail"), ("ductile", 0.0075, "fail"), ("none", 0.010, "pass")):
        r = storey_drifts(Analysis(shear_building(qd=qd, nonstructural=kind)).run(), "EX")[0]
        assert r.reduced == pytest.approx(0.009, rel=1e-9) and (r.limit, r.status) == (limit, status)


@pytest.mark.parametrize("theta, status, words", [(0.08, "pass", ""), (0.15, SECOND_ORDER, "= 1.176"), (0.25, SECOND_ORDER, "> 0.2"),
                                                  (0.35, "fail", "0.3")])
def test_sensitivity_coefficient(theta, status, words):
    """(4.28) with the storey shears by hand: mode 1 has 8/3 m A at the base, 4/3 m A in storey 2; mode 2 1/3 and -1/3 m A.
    The total load of the floors is chosen for theta in storey 1; storey 2 carries only the top floor."""
    m, k, qd = 5.0, 2000.0, 2.0
    d1, d2 = shear_drifts(m, k)
    V1, V2 = m * A * math.hypot(8 / 3, 1 / 3), m * A * math.hypot(4 / 3, 1 / 3)
    total = theta * V1 * 4.0 / (qd * d1)
    an = Analysis(shear_building(m, k, P=(0.7 * total, 0.3 * total), qd=qd)).run()
    assert an.base_reaction("G")[2] == pytest.approx(total, rel=1e-9)
    top, first = storey_stability(an, "SEIS")
    assert (first.gravity, first.shear, first.drift) == pytest.approx((total, V1, qd * d1), rel=1e-9)
    assert (top.gravity, top.shear, top.drift) == pytest.approx((0.3 * total, V2, qd * d2), rel=1e-9)
    assert first.theta == pytest.approx(theta, rel=1e-9)
    assert top.theta == pytest.approx(0.3 * total * qd * d2 / (V2 * 3.0), rel=1e-9)
    assert first.status == status and words in first.note


def test_turning_floor_and_accidental_torsion():
    """Drift at the corners and in the middle of an unsymmetric floor [2], CQC and 5% eccentricity, both directions at once."""
    m = floor_model()
    m.add_spectrum_case("E", {"X": "S", "Y": ("S", 0.5)}, qd=3.0)
    an = Analysis(m).run()
    balance(an)
    K, M = floor_matrices(m)
    w2, Q = eigh(K, M)
    w = np.sqrt(w2)
    r = w[:, None] / w[None, :]
    rho = 8 * 0.05 ** 2 * (1 + r) * r ** 1.5 / ((1 - r ** 2) ** 2 + 4 * 0.05 ** 2 * r * (1 + r) ** 2)
    points = np.array([*XY, (4.0, 2.5)])

    def at(q):
        return np.array([[q[0] - y * q[2], q[1] + x * q[2]] for x, y in points])
    parts = []
    for i, (f, b) in enumerate(((1.0, 5.0), (0.5, 8.0))):
        y = (Q.T @ M)[:, i] * f * A / w2
        R = np.array([y[n] * at(Q[:, n]) for n in range(3)])
        torsion = np.linalg.solve(K, [0.0, 0.0, 0.05 * b * f * A * 33.0])        # mass of the floor 33 t
        parts.append(np.sqrt(np.einsum("ij,iab,jab->ab", rho, R, R)) + np.abs(at(torsion)))
    d = 3.0 * np.sqrt(parts[0] ** 2 + parts[1] ** 2)
    x, y = storey_drifts(an, "E")
    assert (x.drift, y.drift) == pytest.approx(tuple(d[:4].max(axis=0)), rel=1e-8)
    assert (x.average, y.average) == pytest.approx(tuple(d[4]), rel=1e-8)
    assert x.drift > 1.05 * x.average and x.note == ""


def frame_3d(spectrum, floors=(4.0, 7.0), **case):
    m = Model("frame", "kN-m")
    m.add_material(Material("C", 3e7, 0.2, 0.0))
    m.add_section(Section.rectangle("S", "C", 0.4, 0.4))
    for j, (x, y) in enumerate(((0, 0), (6, 0), (6, 5), (0, 5))):
        m.add_node(f"N0{j}", x, y, 0, FIXED)
        for i, z in enumerate(floors, 1):
            m.add_node(f"N{i}{j}", x, y, z, mass=5.0)
            m.add_frame(f"C{i}{j}", f"N{i - 1}{j}", f"N{i}{j}", "S")
    for i in range(1, len(floors) + 1):
        m.add_diaphragm(f"F{i}", [f"N{i}{j}" for j in range(4)])
    m.add_load_case("G")
    m.add_nodal_load("G", f"N{len(floors)}0", FZ=-100.0)
    m.add_spectrum(spectrum)
    m.set_modes(24)
    m.add_spectrum_case("E", {"X": spectrum.name, "Y": spectrum.name}, **case)
    m.add_combination("SEIS", {"G": 1.0, "E": 1.0})
    return m


def test_qd_is_q_and_the_note_for_short_periods():
    """4.3.4(1): qd = q unless given; a note when T1 < TC."""
    code = Spectrum("EC", ag=0.1, ground="D", q=3.0)            # TC = 0.8 s
    m = frame_3d(code)
    an = Analysis(m).run()
    T1 = an.modal.periods[0]
    a = storey_drifts(an, "E")
    m.spectrum_cases["E"].qd = 6.0
    b = storey_drifts(an, "E")
    assert [2.0 * r.drift for r in a] == pytest.approx([r.drift for r in b], rel=1e-12)
    assert T1 < 0.8 and all("T1" in r.note for r in a) and all(r.note == "" for r in b)
    assert len(a) == 4


def test_unsupported_cases_are_not_a_pass():
    table = flat("S", 0.1)
    an = Analysis(frame_3d(table)).run()                        # q of a table is not known
    for r in (*storey_drifts(an, "E"), *storey_stability(an, "SEIS")):
        assert r.status == "not supported" and "qd" in r.note
    m = frame_3d(table, qd=2.0, eccentricity=0.0)
    m.diaphragms.clear()
    an = Analysis(m).run()
    for r in (*storey_drifts(an, "E"), *storey_stability(an, "SEIS")):
        assert r.status == "not supported" and "rigid floors" in r.note
    # two earthquakes in one combination, and no gravity
    m = frame_3d(table, qd=2.0)
    m.add_spectrum_case("E2", {"X": "S"}, qd=2.0)
    m.add_combination("BOTH", {"G": 1.0, "E": 1.0, "E2": 0.3})
    m.add_combination("ONLY", {"E": 1.0})
    m.add_combination("INNER", {"SEIS": 1.0, "G": 0.5})
    an = Analysis(m).run()
    assert "more than one" in storey_stability(an, "BOTH")[0].note
    assert "no gravity" in storey_stability(an, "ONLY")[0].note
    assert {r.gravity for r in storey_stability(an, "INNER")} == {150.0}
    with pytest.raises(KeyError):
        storey_drifts(an, "G")
    with pytest.raises(KeyError):
        storey_stability(an, "E")


def test_supports_that_move_or_hold_a_storey():
    table = flat("S", 0.1)
    m = frame_3d(table, qd=2.0)
    m.nodes["N10"].spring = (500.0, 0, 0, 0, 0, 0)              # a spring at floor 1 takes a part of the shear of storey 1
    an = Analysis(m).run()
    rows = {(r.floor, r.direction): r for r in storey_stability(an, "SEIS")}
    assert rows["F1", "X"].status == "not supported" and "springs along X" in rows["F1", "X"].note
    assert rows["F1", "Y"].status == rows["F2", "X"].status == "pass"
    m = frame_3d(table, qd=2.0)
    m.nodes["N00"].restraint = (False, True, True, True, True, True)
    m.nodes["N00"].spring = (1e4, 0, 0, 0, 0, 0)
    an = Analysis(m).run()
    rows = {(r.floor, r.direction): r for r in storey_drifts(an, "E")}
    assert rows["F1", "X"].status == "not supported" and "can move along X" in rows["F1", "X"].note
    assert rows["F1", "Y"].drift > 0 and rows["F2", "X"].drift > 0


def test_floors_side_by_side():
    """Two towers on one podium: a drift for each tower, no theta, because the loads of one tower are not known."""
    m = Model("towers", "kN-m")
    m.add_material(Material("C", 3e7, 0.2, 0.0))
    m.add_section(Section.rectangle("S", "C", 0.4, 0.4))
    for j, x in enumerate((0.0, 5.0, 12.0, 17.0)):
        for y in (0, 5):
            m.add_node(f"A{j}{y}", x, y, 0, FIXED)
            m.add_node(f"B{j}{y}", x, y, 4, mass=5.0)
            m.add_node(f"C{j}{y}", x, y, 7, mass=3.0 + j)
            m.add_frame(f"P{j}{y}", f"A{j}{y}", f"B{j}{y}", "S")
            m.add_frame(f"Q{j}{y}", f"B{j}{y}", f"C{j}{y}", "S")
    m.add_diaphragm("Podium", [n for n in m.nodes if n[0] == "B"])
    m.add_diaphragm("T1", [n for n in m.nodes if n[0] == "C" and n[1] in "01"])
    m.add_diaphragm("T2", [n for n in m.nodes if n[0] == "C" and n[1] in "23"])
    m.add_spectrum(flat())
    m.add_load_case("G")
    m.add_nodal_load("G", "C00", FZ=-10.0)
    m.add_spectrum_case("E", {"X": "S"}, qd=2.0)
    m.add_combination("SEIS", {"G": 1.0, "E": 1.0})
    an = Analysis(m).run()
    drifts = [r for r in storey_drifts(an, "E") if r.direction == "X"]
    assert [(r.floor, r.below) for r in drifts] == [("T1", "Podium"), ("T2", "Podium"), ("Podium", "supports")]
    assert drifts[1].drift > drifts[0].drift > 0               # more mass on the same columns
    assert [r.status for r in storey_stability(an, "SEIS")] == ["not supported", "not supported", "pass"]


def test_fields_are_saved_and_checked():
    m = frame_3d(flat("S", 0.1), qd=2.0, nu=0.4, nonstructural="none")
    d = m.to_dict()
    c = Model.from_dict(d).spectrum_cases["E"]
    assert (c.qd, c.nu, c.nonstructural) == (2.0, 0.4, "none")
    for k in ("qd", "nu", "nonstructural"):                     # a file from before step 15.3
        del d["spectrum_cases"][0][k]
    c = Model.from_dict(d).spectrum_cases["E"]
    assert (c.qd, c.nu, c.nonstructural) == (None, 0.5, "brittle")
    for bad in ({"qd": 0.5}, {"nu": 0.0}, {"nu": 1.5}, {"nonstructural": "glass"}):
        with pytest.raises(ValueError, match="'X'"):
            m.add_spectrum_case("X", {"X": "S"}, **bad)


def with_beams(m, *levels):
    """Beams around the plan of frame_3d at the levels, which are then floors of the structure."""
    for i in levels:
        for j in range(4):
            m.add_frame(f"B{i}{j}", f"N{i}{j}", f"N{i}{(j + 1) % 4}", "S")
    return m


def test_every_level_with_a_rigid_floor_is_silent():
    m = with_beams(frame_3d(flat("S", 0.1), floors=(4.0, 7.0, 10.0), qd=2.0), 1, 2, 3)
    assert open_levels(m) == []
    assert not [x for x in find_problems(Document(m)) if "rigid floor" in x.text]
    # ground beams on the supports and a grid of beams on springs are not storeys
    with_beams(m, 0)
    for j, (x, y) in enumerate(((20, 0), (26, 0))):
        m.add_node(f"G{j}", x, y, 1.0, spring=(1e3, 1e3, 1e3, 0, 0, 0))
    m.add_frame("G", "G0", "G1", "S")
    assert open_levels(m) == []


def test_storey_without_a_rigid_floor_is_named_and_not_a_pass():
    """Three storeys, the middle floor (Z = 7) without a rigid floor: only the storey between supports and Z = 4 can be checked."""
    m = with_beams(frame_3d(flat("S", 0.001), floors=(4.0, 7.0, 10.0), qd=1.0), 1, 2, 3)
    del m.diaphragms["F2"]
    (level,) = open_levels(m)
    assert level.z == 7.0 and sorted(level.nodes) == ["N20", "N21", "N22", "N23"]
    an = Analysis(m).run()
    balance(an)
    for rows in (storey_drifts(an, "E"), storey_stability(an, "SEIS")):
        gap = [r for r in rows if r.floor == "none (Z = 7)"]
        assert len(gap) == 1 and gap[0].status == "not supported" and "no rigid floor" in gap[0].note
        top = [r for r in rows if r.floor == "F3"]
        assert len(top) == 2 and all(r.status == "not supported" and "goes past Z = 7" in r.note and r.drift is None for r in top)
        assert [r.status for r in rows if r.floor == "F1"] == ["pass", "pass"]
    (msg,) = [x for x in find_problems(Document(m)) if "rigid floor" in x.text]
    assert msg.kind == "warning" and "Z = 7:" in msg.text and ("node", "N20") in msg.objects
    # above the limit over both storeys: then one of the two is above it as well
    m.spectrum_cases["E"].qd = 1e6
    assert {r.status for r in storey_drifts(an, "E") if r.floor == "F3"} == {"fail"}
    # without an earthquake there is nothing to check
    m.combinations.clear()
    m.spectrum_cases.clear()
    assert not [x for x in find_problems(Document(m)) if "rigid floor" in x.text]


def test_no_rigid_floor_at_all_and_open_top():
    m = with_beams(frame_3d(flat("S", 0.001), floors=(4.0, 7.0), qd=1.0, eccentricity=0.0), 1, 2)
    del m.diaphragms["F2"]                                      # the highest level: no storey goes past it
    an = Analysis(m).run()
    assert [(r.floor, r.status) for r in storey_drifts(an, "E")] == [("none (Z = 7)", "not supported"), ("F1", "pass"), ("F1", "pass")]
    m.diaphragms.clear()
    assert [x.z for x in open_levels(m)] == [7.0, 4.0]
    assert any("no rigid floors" in x.text for x in find_problems(Document(m)))


def test_landing_and_inclined_roof():
    """A beam between two columns at half height only gets a row and a note; an inclined roof above the last floor is named."""
    m = with_beams(frame_3d(flat("S", 0.001), floors=(4.0, 5.5, 7.0), qd=1.0), 1, 3)
    del m.diaphragms["F2"]
    m.add_frame("LANDING", "N20", "N21", "S")
    m.add_node("RIDGE", 3.0, 2.5, 9.0)
    for j in range(4):
        m.add_frame(f"R{j}", f"N3{j}", "RIDGE", "S")
    assert [(x.z, x.nodes) for x in open_levels(m)] == [(9.0, ["RIDGE"]), (5.5, ["N20", "N21"])]
    an = Analysis(m).run()
    for rows in (storey_drifts(an, "E"), storey_stability(an, "SEIS")):
        assert [r.floor for r in rows if r.status == "not supported"] == ["none (Z = 9)", "none (Z = 5.5)"]
        assert all(r.status == "pass" and "Z = 5.5" in r.note for r in rows if r.floor == "F3")


def test_tower_without_a_rigid_floor_beside_one_with():
    m = with_beams(frame_3d(flat("S", 0.001), qd=1.0), 1, 2)
    for j, (x, y) in enumerate(((20, 0), (26, 0), (26, 5), (20, 5))):
        m.add_node(f"T0{j}", x, y, 0, FIXED)
        m.add_node(f"T1{j}", x, y, 7, mass=5.0)
        m.add_frame(f"TC{j}", f"T0{j}", f"T1{j}", "S")
    for j in range(4):
        m.add_frame(f"TB{j}", f"T1{j}", f"T1{(j + 1) % 4}", "S")
    (level,) = open_levels(m)
    assert level.z == 7.0 and {n[0] for n in level.nodes} == {"T"}
    rows = storey_drifts(Analysis(m).run(), "E")
    assert [r.status for r in rows] == ["not supported"] + ["pass"] * 4 and all("goes past" not in r.note for r in rows)
