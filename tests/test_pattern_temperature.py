"""Temperatures that follow a joint pattern (ROADMAP 13.18, part B).

References: closed forms. A beam fixed at both ends whose free curvature a g(x) is linear carries M = E I a g(x),
because a linear moment cancels it everywhere; N = -E A a x mean temperature. A free rectangular plate under a
temperature linear in the plane has no stress (S. Timoshenko, J. N. Goodier, Theory of Elasticity, 3rd ed., chapter 13:
a plane field with zero Laplacian and compatible strains), with u = a c (x^2 - y^2) / 2, v = a c x y for T = c x.
"""
import json

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section, s2k
from rafistruct.gui.document import Document
from rafistruct.gui.results import frame_deflection
from rafistruct.wall import bar_temperature

E, A, I3, I2, AL, L = 3.0e7, 0.18, 5.4e-3, 1.35e-3, 1.0e-5, 5.0


def _frame(end=(L, 0, 0), rj=FIXED, As=0.0, vi=1.0, vj=3.0):
    m = Model("F", units="kN-m")
    m.add_material(Material("C", E, 0.2, alpha=AL))
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=3.7e-3, As2=As, As3=As))
    m.add_node("I", 0, 0, 0, restraint=FIXED)
    m.add_node("J", *end, restraint=rj)
    m.add_frame("F", "I", "J", "B")
    m.add_load_case("T")
    m.add_joint_pattern("P")
    m.set_pattern_value("P", "I", vi)
    m.set_pattern_value("P", "J", vj)
    return m


def _run(m):
    """The reactions of a temperature are in equilibrium with each other."""
    a = Analysis(m).run()
    R = np.array([a.support_reaction("T", n) for n in m.nodes])
    X = np.array([n.xyz for n in m.nodes.values()])
    scale = max(1.0, np.abs(R).max())
    assert np.allclose(R[:, :3].sum(0), 0, atol=1e-9 * scale)
    assert np.allclose((R[:, 3:] + np.cross(X, R[:, :3])).sum(0), 0, atol=1e-8 * scale)
    return a


# --- frames ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("end", [(L, 0, 0), (3.0, 2.0, 12.0 ** 0.5), (0, 0, L)])
def test_restrained_frame(end):
    m = _frame(end)
    m.add_frame_temperature("T", "F", 30.0, 40.0, -25.0, "P")
    a = _run(m)
    for t in (0.0, 0.3, 1.0):
        p = 1.0 + 2.0 * t
        f = a.frame_forces_at("T", "F", t)
        assert f[0] == pytest.approx(-E * A * AL * 30.0 * 2.0, rel=1e-9)
        assert f[4:] == pytest.approx([-E * I2 * AL * 25.0 * p, E * I3 * AL * 40.0 * p], rel=1e-9)
        # shear = change of the moment along the member
        assert abs(f[1:3]) == pytest.approx([E * I3 * AL * 40.0 * 2 / L, E * I2 * AL * 25.0 * 2 / L], rel=1e-9)


@pytest.mark.parametrize("As", [0.0, 0.15])
@pytest.mark.parametrize("offsets", [(0.0, 0.0, 0.0), (0.5, 0.8, 1.0)])
def test_cantilever(As, offsets):
    """No forces; tip: integral of the free curvature, and of it times the distance to the tip, over the part that bends."""
    m = _frame(rj=(False,) * 6, As=As)
    if any(offsets):
        m.set_end_offsets("F", *offsets)
    m.add_frame_temperature("T", "F", 30.0, 40.0, -25.0, "P")
    a = _run(m)
    assert np.abs([a.frame_forces_at("T", "F", t) for t in (0, 0.5, 1)]).max() < 1e-7
    p, q = offsets[0], L - offsets[1]
    x = np.linspace(p, q, 20001)
    k = AL * (1.0 + 2.0 * x / L)
    turn, shift = np.trapezoid(k, x), np.trapezoid(k * (L - x), x)
    e = a.elements["F"].R
    u = a.displacement("T", "J")
    assert e @ u[:3] == pytest.approx([AL * 60.0 * L, -40.0 * shift, 25.0 * shift], rel=1e-8)
    assert e @ u[3:] == pytest.approx([0.0, -25.0 * turn, -40.0 * turn], rel=1e-8, abs=1e-15)


def test_deflected_shape():
    """Simply supported, free curvature a g x / L: w = a g x (L^2 - x^2) / (6 L)."""
    m = _frame(rj=(False, True, True, True, False, False), vi=0.0, vj=1.0)
    m.nodes["I"].restraint = (True, True, True, True, False, False)
    m.add_frame_temperature("T", "F", 0.0, 40.0, 0.0, "P")
    a = _run(m)
    doc = Document(m)
    doc.analysis = a
    xs, u = frame_deflection(doc, "T", "F", 41)[:2]
    want = AL * 40.0 * xs * (L ** 2 - xs ** 2) / (6 * L)       # the warm side +2 bows out
    assert np.allclose(u @ a.elements["F"].R[1], want, rtol=0, atol=2e-3 * want.max())


# --- shells ------------------------------------------------------------------------------------------------------
def _plate(kind, n1=4, n2=3, nu=0.2, a=4.0, b=3.0, t=0.2, corners=None):
    m = Model("S", units="kN-m")
    m.add_material(Material("C", E, nu, alpha=AL))
    m.add_shell_section("S", "C", t, kind)
    m.mesh_quad("P", corners or [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)], n1, n2, "S")
    m.add_load_case("T")
    m.add_joint_pattern("P")
    return m


def _all_forces(a, m):
    return np.array([list(a.shell_forces("T", s, w).values()) for s in m.shells for w in ("center", 0, 1, 2, 3)])


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_free_plate_linear_temperature_has_no_stress(kind):
    c = 7.0
    m = _plate(kind)
    m.set_pattern_values("P", m.nodes, a=1.0)
    m.nodes[m.find_node(0, 0, 0)].restraint = (True, True, True, True, True, False)
    m.nodes[m.find_node(4.0, 0, 0)].restraint = (False, True, False, False, False, False)
    for s in m.shells:
        m.add_shell_temperature("T", s, c, pattern="P")
    a = _run(m)
    held = E * 0.2 * AL * c * 4.0
    assert np.abs(_all_forces(a, m)).max() < 1e-9 * held
    for n in m.nodes.values():
        u = a.displacement("T", n.name)
        assert u[:2] == pytest.approx([AL * c * (n.x ** 2 - n.y ** 2) / 2, AL * c * n.x * n.y], rel=1e-9, abs=1e-15)


@pytest.mark.parametrize("kind", ["thin", "thick"])
@pytest.mark.parametrize("quad", [None, [(0, 0, 1), (4, 0.4, 1), (4.5, 3.2, 1), (-0.3, 2.6, 1)]])
def test_restrained_plate(kind, quad):
    """All nodes held: M11 = M22 = E t^3 a g / (12 (1 - nu)) with g at the place, exact on any mesh; the mean membrane
    force -E t a T / (1 - nu) of each parallelogram with the mean temperature."""
    m = _plate(kind, corners=quad)
    for n in m.nodes.values():
        n.restraint = FIXED
    m.set_pattern_values("P", m.nodes, a=0.7, b=-0.4, d=0.5)
    for s in m.shells:
        m.add_shell_temperature("T", s, 20.0, 30.0, "P")
    a = _run(m)
    for name, s in m.shells.items():
        P = np.array([m.nodes[n].xyz for n in s.nodes])
        for w, x in [("center", P.mean(0)), *enumerate(P)]:
            g = 30.0 * (0.7 * x[0] - 0.4 * x[1] + 0.5)
            f = a.shell_forces("T", name, w)
            M = E * 0.2 ** 3 * AL * g / (12 * 0.8)
            assert [f["M11"], f["M22"], f["M12"]] == pytest.approx([M, M, 0.0], rel=1e-9, abs=1e-9)
        if quad is None:
            T = 20.0 * (0.7 * P[:, 0].mean() - 0.4 * P[:, 1].mean() + 0.5)
            f = a.shell_forces("T", name)
            assert [f["F11"], f["F22"], f["F12"]] == pytest.approx([-E * 0.2 * AL * T / 0.8] * 2 + [0.0], rel=1e-9, abs=1e-8)


@pytest.mark.parametrize("kind, tol", [("thin", 1e-9), ("thick", 3e-3)])
def test_strip_with_a_gradient_that_grows_along_it(kind, tol):
    """Simply supported strip kept from bending across, nu = 0: M11 = 0, M22 = E t^3 a g / 12,
    w = a c x (a^2 - x^2) / 6 for g = c x (warm side up: it bows up)."""
    c, a_, t = 25.0, 4.0, 0.2
    m = _plate(kind, 16, 1, nu=0.0, b=0.5, t=t)
    for n in m.nodes.values():
        n.restraint = (n.x == 0.0, True, n.x in (0.0, a_), True, False, True)
    m.set_pattern_values("P", m.nodes, a=1.0)
    for s in m.shells:
        m.add_shell_temperature("T", s, 0.0, c, "P")
    a = _run(m)
    D = E * t ** 3 / 12
    for s in m.shells:
        x = np.mean([m.nodes[n].x for n in m.shells[s].nodes])
        f = a.shell_forces("T", s)
        assert abs(f["M11"]) < 1e-9 * D * AL * c * a_
        assert f["M22"] == pytest.approx(D * AL * c * x, rel=1e-9)
    top = AL * c * a_ ** 3 / (9 * 3 ** 0.5)
    for n in m.nodes.values():
        w = AL * c * n.x * (a_ ** 2 - n.x ** 2) / 6
        assert a.displacement("T", n.name)[2] == pytest.approx(w, abs=tol * top)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_a_constant_pattern_is_the_constant_load(kind):
    """Also on a warped, reversed mesh, with property modifiers, in combinations and in nonlinear chains."""
    m = _plate(kind, 4, 1, corners=[(0, 3, 0.1), (4, 3, 0.2), (4, 0, 0), (0, 0, 0)])
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=3.7e-3))
    for n in m.nodes.values():
        if n.x == 0.0:
            n.restraint = FIXED
    m.add_frame("F", m.find_node(4, 0, 0), m.find_node(4, 3, 0.2), "B")
    m.set_pattern_values("P", m.nodes, d=2.5)
    m.add_load_case("U")
    for s in m.shells:
        m.set_shell_modifiers(s, [0.8, 0.9, 0.7, 0.6, 0.5, 0.4, 1, 1, 1, 1])
        m.add_shell_temperature("T", s, 10.0, 4.0, "P")
        m.add_shell_temperature("U", s, 25.0, 10.0)
    m.add_frame_temperature("T", "F", 10.0, 4.0, 2.0, "P")
    m.add_frame_temperature("U", "F", 25.0, 10.0, 5.0)
    m.add_combination("D", {"T": 1.0, "U": -1.0})
    a = Analysis(m).run()
    big = max(abs(v) for s in m.shells for v in a.shell_forces("U", s).values())
    assert big > 1.0
    for s in m.shells:
        assert np.allclose(list(a.shell_forces("D", s, 1).values()), 0.0, atol=1e-9 * big)
    assert np.allclose(a.frame_forces_at("D", "F", 0.4), 0.0, atol=1e-9 * big)


def test_nonlinear_case_is_the_linear_one_without_nonlinearity():
    m = _plate("thin")
    for n in m.nodes.values():
        if n.x == 0.0:
            n.restraint = FIXED
    m.set_pattern_values("P", m.nodes, a=1.0, b=0.5)
    m.add_load_case("N", analysis="nonlinear_static")
    for s in m.shells:
        for c in ("T", "N"):
            m.add_shell_temperature(c, s, 10.0, 4.0, "P")
    a = Analysis(m).run()
    for s in m.shells:
        x, y = (np.array(list(a.shell_forces(c, s, 2).values())) for c in ("T", "N"))
        assert np.allclose(x, y, rtol=0, atol=1e-8 * np.abs(x).max())


# --- model, files, script ----------------------------------------------------------------------------------------
def _both():
    m = _plate("thin", 2, 2)
    for n in m.nodes.values():
        if n.x == 0.0:
            n.restraint = FIXED
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=3.7e-3))
    m.add_frame("F", m.find_node(4, 0, 0), m.find_node(4, 1.5, 0), "B")
    m.set_pattern_values("P", m.nodes, a=1.0, b=0.5)
    for s in m.shells:
        m.add_shell_temperature("T", s, 10.0, pattern="P")
    m.add_frame_temperature("T", "F", 10.0, 4.0, 2.0, "P")
    return m


def _displacements(m):
    a = Analysis(m).run()
    return np.array([a.displacement("T", n) for n in m.nodes])


def test_json_and_s2k(tmp_path):
    m = _both()
    U = _displacements(m)
    back = Model.from_dict(json.loads(json.dumps(m.to_dict())))
    assert back.to_dict() == m.to_dict() and np.array_equal(_displacements(back), U)
    f = str(tmp_path / "x.s2k")
    out = s2k.write(f, m, "KN, m, C")
    read, rep = s2k.read(f)
    assert not out.differs and not rep.differs
    assert np.allclose(_displacements(read), U, rtol=0, atol=1e-12 * np.abs(U).max())


def test_pattern_in_use_and_errors():
    m = _both()
    assert len(m.pattern_loads("P")) == 5
    with pytest.raises(ValueError, match="used by 5"):
        m.remove_joint_pattern("P")
    m.rename_joint_pattern("P", "SUN")
    assert m.load_cases["T"].frame_temperature[0].pattern == "SUN"
    with pytest.raises(KeyError, match="Temperature of frame 'F'"):
        m.add_frame_temperature("T", "F", 1.0, pattern="NONE")
    with pytest.raises(KeyError, match="Temperature of shell"):
        m.add_shell_temperature("T", next(iter(m.shells)), 1.0, pattern="NONE")


def test_bars_of_a_wall_connection_expand_with_the_wall(tmp_path):
    """The bars have the temperature of the wall at their place, also in the .s2k file, in which they are frames."""
    m = _plate("thin", 4, 6, corners=[(0, 0, 0), (2, 0, 0), (2, 0, 3), (0, 0, 3)])
    for n in m.nodes.values():
        if n.z == 0.0:
            n.restraint = FIXED
    m.add_section(Section("B", "C", A=A, I3=I3, I2=I2, J=3.7e-3, dims={"depth": 1.0, "width": 0.18}))
    m.add_node("E", 5, 0, 1.5)
    m.add_frame("F", m.find_node(2, 0, 1.5), "E", "B")
    m.set_wall_connection("F", i=True)
    m.set_pattern_values("P", m.nodes, c=1.0, d=1.0)
    for s in m.shells:
        m.add_shell_temperature("T", s, 10.0, pattern="P")
    a = Analysis(m).run()
    # forces only: the weak spring of a wall against rotation about its normal takes a small moment out of the balance
    R = np.array([a.support_reaction("T", n)[:3] for n in m.nodes])
    assert np.allclose(R.sum(0), 0, atol=1e-9 * np.abs(R).max())
    assert a._wall_bars
    for b in a._wall_bars:
        z = 0.5 * (m.nodes[b.node_i].z + m.nodes[b.node_j].z)
        assert bar_temperature(m, "T", b) == pytest.approx(10.0 * (z + 1.0), rel=1e-12)
    f = str(tmp_path / "w.s2k")
    s2k.write(f, m, "KN, m, C")
    U = _displacements(m)
    assert np.allclose(_displacements(s2k.read(f)[0]), U, rtol=0, atol=1e-8 * np.abs(U).max())
