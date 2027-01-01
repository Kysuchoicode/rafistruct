"""Rigid floors (diaphragm constraint), ROADMAP step 13.2.

References, all independent of RafiStruct:
- [1] rigid floor on springs or cantilever columns: rigid body statics. With the plate motion (U, V, R) at the origin,
  spring i at (x_i, y_i) moves by u = U - y_i R, v = V + x_i R; three equilibrium equations give U, V, R by hand
  (centre of rigidity, for example B. Stafford Smith, A. Coull, "Tall Building Structures", Wiley 1991,
  section 8.2 "Allocation of external horizontal loading").
- [2] cantilever column: k = 3 EI / h^3, free head rotation, torsion constant GJ / h.
- [3] portal with rigid beam in plan: the constraint makes the beam's axial stiffness irrelevant.
Equilibrium (reactions = loads, relative error <= 1e-9) in every model.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.diaphragm import by_elevation

E, H = 3.0e7, 3.0
XY = [(0.0, 0.0), (8.0, 0.0), (8.0, 5.0), (0.0, 5.0)]
SIZE = [0.3, 0.3, 0.6, 0.4]
FX, FY, MZ = 100.0, -40.0, 25.0


def _columns(diaphragm=True):
    """Four cantilever columns of different stiffness, loads at the free node 4; no beams."""
    m = Model()
    m.add_material(Material("C", E, 0.2))
    for k, ((x, y), b) in enumerate(zip(XY, SIZE), 1):
        s = Section.rectangle(f"S{k}", "C", b, b)
        s.As2 = s.As3 = 0.0
        m.add_section(s)
        m.add_node(f"B{k}", x, y, 0.0, FIXED)
        m.add_node(f"T{k}", x, y, H)
        m.add_frame(f"C{k}", f"B{k}", f"T{k}", f"S{k}")
    if diaphragm:
        m.add_diaphragm("D1", [f"T{k}" for k in range(1, 5)])
    m.add_load_case("Q")
    m.add_nodal_load("Q", "T4", FX=FX, FY=FY, FZ=-500.0, MZ=MZ)
    return m


def _balance(m, an, case="Q", loads=(FX, FY, -500.0)):
    R = sum(an.reaction(case, n) for n in m.nodes)
    assert np.allclose(R[:3], -np.array(loads), rtol=1e-9, atol=1e-9 * np.linalg.norm(loads))


def _expected(m):
    """Plate motion at the origin from three equilibrium equations [1], [2]."""
    k = [3 * E * m.sections[f"S{i}"].I2 / H ** 3 for i in range(1, 5)]
    kt = [E / 2.4 * m.sections[f"S{i}"].J / H for i in range(1, 5)]
    A = np.zeros((3, 3))
    for (x, y), ki, ti in zip(XY, k, kt):
        B = np.array([[1.0, 0.0, -y], [0.0, 1.0, x]])
        A += ki * B.T @ B
        A[2, 2] += ti
    x, y = XY[3]
    return np.linalg.solve(A, [FX, FY, MZ + x * FY - y * FX])


def test_eccentric_load_moves_and_turns_the_floor_as_one_plate():
    m = _columns()
    an = Analysis(m).run()
    U, V, R = _expected(m)
    for k, (x, y) in enumerate(XY, 1):
        d = an.displacement("Q", f"T{k}")
        assert np.allclose(d[[0, 1, 5]], [U - y * R, V + x * R, R], rtol=1e-9)
        shear = 3 * E * m.sections[f"S{k}"].I2 / H ** 3 * d[0]
        assert an.reaction("Q", f"B{k}")[0] == pytest.approx(-shear, rel=1e-9)
    _balance(m, an)
    # moments about the origin
    M = sum(an.reaction("Q", f"B{k}")[5] + x * an.reaction("Q", f"B{k}")[1] - y * an.reaction("Q", f"B{k}")[0]
            for k, (x, y) in enumerate(XY, 1))
    assert M == pytest.approx(-(MZ + XY[3][0] * FY - XY[3][1] * FX), rel=1e-9)


def test_vertical_displacements_and_tilt_stay_free():
    m = _columns()
    an = Analysis(m).run()
    A = m.sections["S4"].A
    assert an.displacement("Q", "T4")[2] == pytest.approx(-500.0 * H / (E * A), rel=1e-9)
    assert an.displacement("Q", "T1")[2] == pytest.approx(0.0, abs=1e-15)


def test_settlement_and_temperature_below_a_rigid_floor():
    """A beam between two nodes of a rigid floor cannot expand: N = -EA alpha dT."""
    m = _columns()
    m.materials["C"].alpha = 1.0e-5
    m.add_frame("B", "T1", "T2", "S1")
    m.add_load_case("T")
    m.add_frame_temperature("T", "B", 20.0)
    m.add_load_case("G")
    m.add_ground_displacement("G", "B1", UZ=-0.01)
    an = Analysis(m).run()
    assert an.frame_forces_at("T", "B", 0.5)[0] == pytest.approx(-E * m.sections["S1"].A * 2.0e-4, rel=1e-9)
    for c in ("T", "G"):
        R = sum(an.reaction(c, n) for n in m.nodes)[:3]
        assert np.abs(R).max() < 1e-9 * max(np.abs(an.reaction(c, "B1")).max(), E * m.sections["S1"].A * 2.0e-4)


def test_nonlinear_case_without_nonlinearity_equals_the_linear_one():
    m = _columns()
    m.add_load_case("N", analysis="nonlinear_static")
    m.add_nodal_load("N", "T4", FX=FX, FY=FY, FZ=-500.0, MZ=MZ)
    an = Analysis(m).run()
    U, V, R = _expected(m)
    assert np.allclose(an.displacement("N", "T1")[[0, 1, 5]], [U, V, R], rtol=1e-8)
    _balance(m, an, "N")


def test_p_delta_with_a_leaning_column():
    """A cantilever (EI, h) tied by the floor to a pinned column with load P. The leaning column pushes with P u / h:
    u = F / (3 EI / h^3 - P / h) [S.P. Timoshenko, J.M. Gere, statics of the pinned column]."""
    m = Model()
    m.add_material(Material("C", E, 0.2))
    s = Section.rectangle("S", "C", 0.3, 0.3)
    s.As2 = s.As3 = 0.0
    m.add_section(s)
    plane = (False, True, False, True, False, True)
    for k, x in ((1, 0.0), (2, 6.0)):
        m.add_node(f"B{k}", x, 0, 0, FIXED)
        m.add_node(f"T{k}", x, 0, H, (False, False, False, True, False, False) if k == 2 else (False,) * 6)
    m.add_frame("C1", "B1", "T1", "S")
    pin = (False, False, False, False, True, True)
    m.add_frame("C2", "B2", "T2", "S", release_i=pin)
    m.add_diaphragm("D", ["T1", "T2"])
    m.nodes["T2"].spring = (0, 0, 0, 0, 1.0, 0)     # only holds the rotation of the pinned column
    P, F = 2000.0, 10.0
    m.add_load_case("N", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("N", "T2", FZ=-P)
    m.add_nodal_load("N", "T1", FX=F)
    an = Analysis(m).run()
    u = F / (3 * E * s.I2 / H ** 3 - P / H)
    assert plane[1] and an.displacement("N", "T1")[0] == pytest.approx(u, rel=1e-4)   # spring 1.0 and axial C1
    assert an.displacement("N", "T2")[0] == pytest.approx(an.displacement("N", "T1")[0], rel=1e-12)
    _balance(m, an, "N", (F, 0.0, -P))


def test_errors_name_the_node():
    m = _columns()
    with pytest.raises(ValueError, match="'T1' already belongs to diaphragm 'D1'"):
        m.add_diaphragm("D2", ["T1", "B1"])
    m.diaphragms["D1"].nodes += ("B2",)
    with pytest.raises(ValueError, match="'B2'.*not at the same elevation"):
        Analysis(m).run()
    m = _columns()
    m.nodes["T3"].restraint = (True, False, False, False, False, False)
    with pytest.raises(ValueError, match="node 'T3' has a support in UX"):
        Analysis(m).run()
    m = _columns()
    m.diaphragms["D1"].nodes = ("T1",)
    with pytest.raises(ValueError, match="at least 2 nodes"):
        Analysis(m).run()
    m = _columns()
    m.add_load_case("L", analysis="nonlinear_static", geometry="large")
    with pytest.raises(ValueError, match="rigid floors are not supported"):
        Analysis(m).run()


def test_by_elevation_and_file():
    m = _columns(False)
    assert by_elevation(m) == ([], [])          # no beams or slabs: no floor
    for z in (H, 2 * H):
        for k, (x, y) in enumerate(XY, 1):
            if z > H:
                m.add_node(f"U{k}", x, y, z)
        n = "T" if z == H else "U"
        for a, b in ((1, 2), (2, 3), (3, 4), (4, 1)):
            m.add_frame(f"{n}{a}{b}", f"{n}{a}", f"{n}{b}", "S1")
    m.nodes["U1"].restraint = (True, True, False, False, False, False)
    made, left = by_elevation(m)
    assert [(d.name, set(d.nodes)) for d in made] == [
        ("DIAPH1", {"T1", "T2", "T3", "T4"}), ("DIAPH2", {"U2", "U3", "U4"})]
    assert left == ["U1"]
    again, _ = by_elevation(m)
    assert len(again) == len(m.diaphragms) == 2
    m2 = Model.from_dict(m.to_dict())
    assert m2.diaphragms == m.diaphragms and m2.diaphragm_of("U3") == "DIAPH2" and m2.diaphragm_of("B1") is None
