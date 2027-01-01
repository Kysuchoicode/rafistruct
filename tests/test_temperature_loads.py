"""Temperature loads on frames and shells (step 1.7.4b).

Independent references: closed forms of the theory of elasticity. Restrained bar: N = -E A a T; beam fixed at
both ends with a gradient g over the depth: M = E I a g, the warm side in compression; plate restrained along
its edges: N = -E t a T / (1 - nu), M = E t^3 a g / (12 (1 - nu)); no forces in statically determinate structures.
"""
import json

import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section
from rafistruct.compare_pynite import to_pynite
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table, frame_deflection

E, A, I3, I2, AL = 3.0e7, 0.18, 5.4e-3, 1.35e-3, 1.0e-5
L, T, G2, G3 = 5.0, 30.0, 40.0, -25.0
FREE = (False,) * 6
# direction cosines of frames in space: along X, inclined, vertical
ENDS = [(L, 0, 0), (3.0, 2.0, 2.0), (0, 0, L)]


def _frame(end=(L, 0, 0), rj=FIXED, As=0.15, angle=0.0, **mat):
    m = Model("frame")
    m.add_material(Material("C", E, 0.2, **(mat or {"alpha": AL})))
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=3.7e-3, As2=As, As3=As))
    m.add_node("I", 0, 0, 0, restraint=FIXED)
    m.add_node("J", *end, restraint=rj)
    m.add_frame("F", "I", "J", "B", angle)
    m.add_load_case("T")
    return m


def _run(m, case="T"):
    """Without other loads the reactions are in equilibrium with each other."""
    a = Analysis(m).run()
    R = np.array([a.reaction(case, n) for n in m.nodes])
    X = np.array([n.xyz for n in m.nodes.values()])
    scale = max(1.0, np.abs(R).max())
    assert R[:, :3].sum(0) == pytest.approx(np.zeros(3), abs=1e-9 * scale)
    assert (R[:, 3:] + np.cross(X, R[:, :3])).sum(0) == pytest.approx(np.zeros(3), abs=1e-8 * scale)
    return a


@pytest.mark.parametrize("end", ENDS)
@pytest.mark.parametrize("angle", [0.0, 35.0])
def test_restrained_frame(end, angle):
    """N = -E A a T, M3 = E I3 a g2, M2 = E I2 a g3 (tension on the cold side: M3 positive
    = tension on the -2 side, M2 positive = tension on the -3 side), no shear."""
    m = _frame(end, angle=angle)
    m.add_frame_temperature("T", "F", T, G2, G3)
    a = _run(m)
    want = [-E * A * AL * T, 0, 0, 0, E * I2 * AL * G3, E * I3 * AL * G2]
    for x in (0.0, 0.4, 1.0):
        assert a.frame_forces_at("T", "F", x) == pytest.approx(want, rel=1e-9, abs=1e-8)
    assert a.displacement("T", "J") == pytest.approx(np.zeros(6), abs=1e-15)


@pytest.mark.parametrize("end", ENDS)
def test_cantilever_moves_freely(end):
    """No forces; the tip moves by a T L along the axis and a g L^2 / 2 away from the warm side."""
    m = _frame(end, rj=FREE)
    m.add_frame_temperature("T", "F", T, G2, G3)
    a = _run(m)
    assert a.frame_forces_at("T", "F", 0.3) == pytest.approx(np.zeros(6), abs=1e-7)
    R = a.elements["F"].R
    length = np.linalg.norm(end)
    u, r = R @ a.displacement("T", "J")[:3], R @ a.displacement("T", "J")[3:]
    assert u == pytest.approx([AL * T * length, -AL * G2 * length ** 2 / 2, -AL * G3 * length ** 2 / 2], rel=1e-9)
    assert r == pytest.approx([0, AL * G3 * length, -AL * G2 * length], rel=1e-9, abs=1e-15)


def test_propped_beam_and_hinge():
    """Fixed-pinned beam with a gradient: M = 3/2 E I a g at the fixed end, zero at the pin, also when
    the hinge is an end release."""
    for release in (False, True):
        m = _frame(rj=FIXED if release else PINNED, As=0.0)
        if release:
            m.frames["F"].release_j = (False,) * 5 + (True,)
        m.add_frame_temperature("T", "F", 0.0, G2)
        a = _run(m)
        M = [a.frame_forces_at("T", "F", x)[5] for x in (0.0, 0.5, 1.0)]
        assert M == pytest.approx([1.5 * E * I3 * AL * G2 * k for k in (1.0, 0.5, 0.0)], rel=1e-9, abs=1e-9)


def test_two_bars_in_series():
    """Different materials between rigid supports: N = -(a1 L1 T1 + a2 L2 T2) / (L1 / E1 A + L2 / E2 A)."""
    m = _frame()
    m.add_material(Material("S", 2.1e8, 0.3, fy=355e3))
    m.add_section(Section("S", "S", A=0.01, I3=1e-4, I2=1e-4, J=1e-4))
    m.nodes["J"].restraint = FREE
    m.add_node("K", L + 3.0, 0, 0, restraint=FIXED)
    m.add_frame("G", "J", "K", "S")
    m.add_frame_temperature("T", "F", 20.0)
    m.add_frame_temperature("T", "G", 50.0)
    N = -(AL * L * 20 + 12e-6 * 3 * 50) / (L / (E * A) + 3 / (2.1e8 * 0.01))
    a = _run(m)
    assert [a.frame_forces_at("T", f, 0.5)[0] for f in "FG"] == pytest.approx([N, N], rel=1e-9)


def test_property_modifiers_scale_the_forces():
    """Cracked section: E I a g and E A a T with the reduced stiffness."""
    m = _frame()
    m.frames["F"].modifiers = (0.6, 1.0, 1.0, 1.0, 1.0, 0.35, 1.0, 1.0)
    m.add_frame_temperature("T", "F", T, G2)
    F = _run(m).frame_forces_at("T", "F", 0.5)
    assert (F[0], F[5]) == (pytest.approx(-0.6 * E * A * AL * T), pytest.approx(0.35 * E * I3 * AL * G2))


def test_deflected_shape_of_a_heated_beam():
    """Simply supported beam with a gradient: a g L^2 / 8 at midspan towards the warm (top) side."""
    doc = Document()
    doc.model = m = _frame(rj=(False, True, True, True, False, False))
    m.nodes["I"].restraint = PINNED[:3] + (True, False, False)
    m.add_frame_temperature("T", "F", 0.0, G2)
    doc.run_analysis()
    xs, u = frame_deflection(doc, "T", "F", 41)
    assert u[20][2] == pytest.approx(AL * G2 * L ** 2 / 8, rel=1e-3)


def test_combinations_and_nonlinear_cases():
    m = _frame()
    m.add_frame_temperature("T", "F", T, G2)
    m.add_load_case("W")
    m.add_distributed_load("W", "F", "Gravity", 10.0)
    m.add_load_case("N1", analysis="nonlinear_static")
    m.add_frame_temperature("N1", "F", T, G2)
    m.add_load_case("N2", analysis="nonlinear_static", initial_case="N1")
    m.add_distributed_load("N2", "F", "Gravity", 10.0)
    m.add_combination("C", {"T": -1.5, "W": 1.2})
    m.add_combination("D", {"T": 1.0, "W": 1.0})
    a = Analysis(m).run()
    f = {c: a.frame_forces_at(c, "F", 0.3) for c in ("T", "W", "C", "D", "N2")}
    assert f["C"] == pytest.approx(-1.5 * f["T"] + 1.2 * f["W"], rel=1e-9, abs=1e-9)
    assert f["N2"] == pytest.approx(f["D"], rel=1e-9, abs=1e-8)
    assert a.frame_free_strain("C", "F") == pytest.approx(-1.5 * AL * np.array([T, G2, 0.0]))


def test_p_delta_with_thermal_compression():
    """Restrained heated column with a lateral load: deflection larger by about 1 / (1 - N / Ncr)."""
    m = _frame((0, 0, L), rj=FIXED, As=0.0)
    m.nodes["J"].restraint = (False, False, True, True, True, True)         # guided top: Ncr = pi^2 E I / L^2
    ncr = np.pi ** 2 * E * I3 / L ** 2
    dT = 0.3 * ncr / (E * A * AL)
    m.add_load_case("P", analysis="nonlinear_static", geometry="p_delta")
    for c in ("T", "P"):
        m.add_frame_temperature(c, "F", dT)
        m.add_nodal_load(c, "J", FX=50.0)
    doc = Document()
    doc.model = m
    doc.divide_frame("F", 6)
    a = Analysis(m).run()
    assert a.frame_forces_at("P", "F-1", 0.0)[0] == pytest.approx(-0.3 * ncr, rel=1e-6)
    assert a.displacement("P", "J")[0] / a.displacement("T", "J")[0] == pytest.approx(1 / 0.7, rel=0.01)


# --- shells ---------------------------------------------------------------------------------
THK = 0.2
# corners of a plate: horizontal, vertical, inclined
PLATES = {"horizontal": [(0, 0, 0), (4, 0, 0), (4, 3, 0), (0, 3, 0)],
          "vertical": [(0, 0, 0), (4, 0, 0), (4, 0, 3), (0, 0, 3)],
          "skew": [(0, 0, 0), (4, 0, 0), (4.5, 2.4, 1.8), (0.2, 2.08, 1.56)]}


def _plate(kind="horizontal", shell_type="thin", restraint=FIXED):
    m = Model("plate")
    m.add_material(Material("C", E, 0.2, alpha=AL))
    m.add_shell_section("S", "C", THK, shell_type)
    grid = m.mesh_quad("P", PLATES[kind], 4, 3, "S")
    if kind == "horizontal":            # distorted elements: move an inner node
        m.nodes[grid[1][1]].x += 0.2
        m.nodes[grid[1][1]].y -= 0.15
    edge = {n for row in (grid[0], grid[-1]) for n in row} | {n for row in grid for n in (row[0], row[-1])}
    for n in edge:
        m.nodes[n].restraint = restraint
    m.add_load_case("T")
    return m, grid


@pytest.mark.parametrize("shell_type", ["thin", "thick"])
@pytest.mark.parametrize("kind", list(PLATES))
def test_restrained_plate(kind, shell_type):
    m, _ = _plate(kind, shell_type)
    for s in m.shells:
        m.add_shell_temperature("T", s, T, G2)
    a = _run(m)
    N, M = -E * THK * AL * T / 0.8, E * THK ** 3 * AL * G2 / (12 * 0.8)
    for s in m.shells:
        for where in ("center", 0, 2):
            f = a.shell_forces("T", s, where)
            assert [f[k] for k in ("F11", "F22", "M11", "M22")] == pytest.approx([N, N, M, M], rel=1e-7)
            assert [f[k] for k in ("F12", "M12", "V13", "V23")] == pytest.approx([0] * 4, abs=1e-6 * abs(N))


@pytest.mark.parametrize("shell_type", ["thin", "thick"])
@pytest.mark.parametrize("kind", list(PLATES))
def test_free_plate_has_no_forces(kind, shell_type):
    """Held at one node, and against turning in its plane: expands by a T in every direction and bends to a
    sphere of curvature a g (uniform temperature only for the skew plate, whose stop is not in its plane)."""
    g = 0.0 if kind == "skew" else G2
    m, grid = _plate(kind, shell_type, FREE)
    o = grid[0][0]
    m.nodes[o].restraint = FIXED
    m.nodes[grid[0][-1]].restraint = (False, kind != "vertical", kind == "vertical") + FREE[:3]
    for s in m.shells:
        m.add_shell_temperature("T", s, T, g)
    a = _run(m)
    for s in m.shells:
        f = a.shell_forces("T", s)
        assert list(f.values()) == pytest.approx([0] * 8, abs=1e-5)
    n = a.shell_elements[next(iter(m.shells))].R_s[2]
    d = np.array(m.nodes[grid[-1][-1]].xyz) - np.array(m.nodes[o].xyz)
    u = a.displacement("T", grid[-1][-1])[:3]
    assert u == pytest.approx(AL * T * d - AL * g * (d @ d) / 2 * n, rel=1e-6)


@pytest.mark.parametrize("shell_type, limit", [("thin", 0.005), ("thick", 0.015)])
def test_simply_supported_slab_with_a_gradient(shell_type, limit):
    """Straight simply supported edges: M_n = 0 and w = 0 there give laplacian(w) = -(1 + nu) a g on the
    edges, and it is harmonic (no load), so constant: M11 + M22 = E t^3 a g / 12 everywhere (thin plate).
    The largest deviation is at (1.25, 1.25): thin 0.4% on this 0.5 m mesh, 0.02% on 0.125 m; thick 1.3% and
    0.3% (MITC4 is stiffer on coarse meshes)."""
    m = Model("slab")
    m.add_material(Material("C", E, 0.2, alpha=AL))
    m.add_shell_section("S", "C", THK, shell_type)
    grid = m.mesh_quad("S", [(0, 0, 0), (6, 0, 0), (6, 5, 0), (0, 5, 0)], 12, 10, "S")
    for n in m.nodes.values():
        if n.x in (0, 6) or n.y in (0, 5):
            n.restraint = (False, False, True, n.x in (0, 6), n.y in (0, 5), False)
    m.nodes[grid[0][0]].restraint = (True, True, True, True, True, False)
    m.nodes[grid[0][-1]].restraint = (False, True, True, True, True, False)
    m.add_load_case("T")
    for s in m.shells:
        m.add_shell_temperature("T", s, 0.0, G2)
    a = _run(m)
    for x, y in ((2.75, 2.25), (1.25, 1.25), (4.25, 3.75)):
        s = next(k for k, v in m.shells.items()
                 if np.allclose(np.mean([m.nodes[n].xyz for n in v.nodes], axis=0), (x, y, 0)))
        f = a.shell_forces("T", s)
        assert f["M11"] + f["M22"] == pytest.approx(E * THK ** 3 * AL * G2 / 12, rel=limit)


def test_shell_loads_add_up_and_combine():
    m, _ = _plate()
    m.add_load_case("Q")
    for s in m.shells:
        m.add_shell_temperature("T", s, 10.0)
        m.add_shell_temperature("T", s, 5.0, 8.0)
        m.add_shell_load("Q", s, "Gravity", 5.0)
    m.add_combination("C", {"T": 2.0, "Q": 1.0})
    m.add_load_case("N", analysis="nonlinear_static")
    m.load_cases["N"].shell_temperature = list(m.load_cases["T"].shell_temperature)
    m.load_cases["N"].shell = list(m.load_cases["Q"].shell)
    a = Analysis(m).run()
    s = next(iter(m.shells))
    f = {c: np.array(list(a.shell_forces(c, s).values())) for c in ("T", "Q", "C", "N")}
    assert f["T"][0] == pytest.approx(-E * THK * AL * 15 / 0.8)
    assert f["C"] == pytest.approx(2 * f["T"] + f["Q"], abs=1e-7)
    assert f["N"] == pytest.approx(f["T"] + f["Q"], abs=1e-7)


def test_heated_wall_with_a_connected_beam():
    """The bars that join a beam to a wall expand with the wall: a uniformly heated wall and beam, held at
    one point, stay free of forces."""
    m = Model("wall")
    m.add_material(Material("C", E, 0.2, alpha=AL))
    m.add_shell_section("S", "C", THK)
    m.add_section(Section.rectangle("B", "C", 0.5, 0.3))
    m.mesh_quad("W", [(0, 0, 0), (3, 0, 0), (3, 0, 3), (0, 0, 3)], 10, 10, "S")
    m.nodes[m.find_node(0, 0, 0)].restraint = FIXED
    m.add_node("E", 7, 0, 1.5)
    m.add_frame("B", m.find_node(3, 0, 1.5), "E", "B")
    m.set_wall_connection("B", i=True)
    m.add_load_case("T")
    for s in m.shells:
        m.add_shell_temperature("T", s, T)
    m.add_frame_temperature("T", "B", T)
    a = _run(m)
    assert max(abs(v) for s in m.shells for v in a.shell_forces("T", s).values()) < 1e-5
    assert a.displacement("T", "E")[:3] == pytest.approx([AL * T * 7, 0, AL * T * 1.5], rel=1e-6, abs=1e-12)


# --- data -----------------------------------------------------------------------------------
def test_default_coefficients():
    """EN 1992-1-1 3.1.3(5): 10e-6; EN 1993-1-1 3.2.6: 12e-6; a given value wins."""
    def a(nu=0.25, **k):
        return Material("M", 1.0, nu, **k).thermal_expansion
    assert a(fc=30.0) == a(fc=30.0, fyr=500.0) == a(nu=0.2) == 10e-6
    assert a(fy=355.0) == a(fu=490.0) == a(nu=0.3) == 12e-6
    assert a(fy=355.0, alpha=1.17e-5) == 1.17e-5 and a(nu=0.2, alpha=0.0) == 0.0
    assert a() is None
    with pytest.raises(ValueError, match="alpha must be a finite number"):
        a(alpha=float("nan"))


def test_unsupported_cases_are_refused():
    m = _frame()
    m.materials["C"] = Material("C", E, 0.25)
    m.add_frame_temperature("T", "F", T)
    with pytest.raises(ValueError, match="Frame 'F': temperature load, but material 'C' has no coefficient"):
        Analysis(m).run()
    m = _frame()
    m.add_frame_temperature("T", "F", T)
    m.sections["B"].As2 = m.sections["B"].As3 = 0.0
    with pytest.raises(ValueError, match="Temperature loads"):
        to_pynite(m)
    m.load_cases["T"].analysis = "nonlinear_static"
    m.set_frame_tc_limits("F", 10.0, None)
    with pytest.raises(ValueError, match="Frame 'F' has tension / compression limits and a temperature"):
        Analysis(m).run()
    m.set_frame_tc_limits("F", None, None)
    m.load_cases["T"].geometry = "large"
    with pytest.raises(ValueError, match="temperature loads are not supported"):
        Analysis(m).run()
    m.load_cases["T"].geometry = "p_delta"
    m.add_load_case("L", analysis="nonlinear_static", geometry="large", initial_case="T")
    with pytest.raises(ValueError, match="temperature loads are not supported"):
        Analysis(m).run()
    with pytest.raises(KeyError, match="Frame 'X'"):
        m.add_frame_temperature("T", "X", 1.0)
    with pytest.raises(KeyError, match="Shell 'X'"):
        m.add_shell_temperature("T", "X", 1.0)


def test_files_tables_and_editing():
    doc = Document()
    doc.model, _ = _plate()
    m = doc.model
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=1e-3))
    m.add_node("A", 0, 0, 5, restraint=FIXED)
    m.add_node("Z", 4, 0, 5, restraint=FIXED)
    m.add_frame("F", "A", "Z", "B")
    s = next(iter(m.shells))
    m.add_frame_temperature("T", "F", T, G2, G3)
    m.add_shell_temperature("T", s, T, G2)
    d = json.loads(json.dumps(m.to_dict()))
    assert Model.from_dict(d).to_dict() == m.to_dict()
    for k in ("frame_temperature", "shell_temperature"):
        del d["load_cases"][0][k]
    del d["materials"][0]["alpha"]
    old = Model.from_dict(d)
    assert old.load_cases["T"].frame_temperature == [] and old.materials["C"].thermal_expansion == 10e-6
    assert [r[1] for r in build_table(doc, "Loads")[1]] == [
        "Frame temperature", "Frame temperature gradient 2", "Frame temperature gradient 3",
        "Shell temperature", "Shell temperature gradient 3"]
    before = Analysis(m).run().frame_forces_at("T", "F", 0.1)
    names = doc.divide_frame("F", 3)
    assert Analysis(m).run().frame_forces_at("T", names[0], 0.1) == pytest.approx(before, abs=1e-7)
    new = doc.mesh_shell(s, 2, 2)
    assert [l.shell for l in m.load_cases["T"].shell_temperature] == new
    doc.delete({("frame", names[0]), ("shell", new[0])})
    assert len(m.load_cases["T"].frame_temperature) == 2 and len(m.load_cases["T"].shell_temperature) == 3
