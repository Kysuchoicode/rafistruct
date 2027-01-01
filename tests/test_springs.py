"""Springs: coupled joint springs, line springs on frames, area springs on shells (roadmap step 7).

References are independent of RafiStruct:
- linear algebra (a node held only by a coupled spring: u = K^-1 P);
- Hetenyi, M., "Beams on Elastic Foundation", University of Michigan Press, 1946, Art. 12
  (finite beam with free ends, concentrated load at the centre), closed form;
- Hertz (1884) solution for an infinite thin plate on a Winkler foundation under a point load,
  w_max = P / (8 sqrt(k D)): Timoshenko & Woinowsky-Krieger, "Theory of Plates and Shells",
  2nd ed., McGraw-Hill, 1959, Art. 57, eq. (h) p. 263;
- rigid-body translation of a free beam / plate on a uniform foundation under uniform load
  (w = q / k exactly, no bending), from statics.
Every model also checks equilibrium: restraint reactions + spring forces = - applied load.
"""
import math

import numpy as np
import pytest

from rafistruct.analysis import Analysis, AnalysisError
from rafistruct.model import Material, Model, Section


def _spd(seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(6, 6))
    return A @ A.T + 6.0 * np.eye(6)


def _total_support(an, case, model):
    """Sum of restraint reactions and spring forces (forces and moments about the origin)."""
    tot = np.zeros(6)
    for name, n in model.nodes.items():
        r = an.support_reaction(case, name)
        tot[:3] += r[:3]
        tot[3:] += r[3:] + np.cross(np.array(n.xyz), r[:3])
    return tot


# ---------------------------------------------------------------------------
# Joint springs
# ---------------------------------------------------------------------------
def test_coupled_joint_spring_alone():
    """A free node held only by a coupled 6x6 spring: u = K^-1 P, spring force = -P."""
    K = _spd(1)
    m = Model()
    m.add_node("A", 1.0, 2.0, 3.0, spring_coupled=K.tolist())
    m.add_load_case("L")
    P = np.array([10.0, -5.0, 3.0, 1.0, -2.0, 0.5])
    m.add_nodal_load("L", "A", *P)
    an = Analysis(m).run()
    u = an.displacement("L", "A")
    np.testing.assert_allclose(u, np.linalg.solve(K, P), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(an.spring_forces("L", "A"), -P, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(an.reaction("L", "A"), np.zeros(6))


def test_coupled_spring_adds_to_uncoupled_spring():
    """Diagonal spring + coupled spring act as one matrix (diag(k) + K)."""
    K = _spd(2)
    k = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    m = Model()
    m.add_node("A", 0, 0, 0, spring=tuple(k), spring_coupled=K)
    m.add_load_case("L")
    P = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    m.add_nodal_load("L", "A", *P)
    an = Analysis(m).run()
    np.testing.assert_allclose(an.displacement("L", "A"), np.linalg.solve(K + np.diag(k), P),
                               rtol=1e-12)


def test_coupled_spring_cantilever_tip():
    """Cantilever whose base is a coupled spring instead of a fixed support.

    Reference: the tip displacement is the sum of the base flexibility (K^-1 applied to the base
    force and moment, rigid-body motion carried to the tip) and the cantilever deflection
    P L^3 / (3 EI) (Euler-Bernoulli, shear deformation off)."""
    E, I, L, P = 2e8, 1e-4, 3.0, 12.0
    K = np.diag([1e5, 2e5, 3e5, 4e4, 5e4, 6e4]).astype(float)
    K[2, 4] = K[4, 2] = 2e4     # UZ-RY coupling
    m = Model()
    m.add_material(Material("S", E=E, nu=0.3))
    m.add_section(Section("B", "S", A=1e-2, I2=I, I3=I, J=2 * I))
    m.add_node("A", 0, 0, 0, spring_coupled=K)
    m.add_node("B", L, 0, 0)
    m.add_frame("F", "A", "B", "B")
    m.add_load_case("L")
    m.add_nodal_load("L", "B", FZ=-P)
    an = Analysis(m).run()
    # base force/moment on the spring: FZ = -P, MY = -P*L (moment of the tip load about A, +Y)
    Fb = np.array([0, 0, -P, 0, P * L, 0.0])
    ub = np.linalg.solve(K, Fb)
    uz_tip = ub[2] - ub[4] * L - P * L ** 3 / (3 * E * I)
    assert an.displacement("L", "B")[2] == pytest.approx(uz_tip, rel=1e-10)
    np.testing.assert_allclose(_total_support(an, "L", m)[:3], [0, 0, P], atol=1e-9 * P)


def test_coupled_spring_validation_and_json(tmp_path):
    m = Model()
    bad = np.eye(6)
    bad[0, 1] = 1.0
    with pytest.raises(ValueError, match="not symmetric"):
        m.add_node("A", 0, 0, 0, spring_coupled=bad)
    with pytest.raises(ValueError, match="6x6"):
        m.add_node("A", 0, 0, 0, spring_coupled=np.eye(5))
    m.add_node("A", 0, 0, 0, spring_coupled=_spd(3))
    with pytest.raises(KeyError):
        m.set_coupled_spring("nope", np.eye(6))
    p = tmp_path / "c.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    np.testing.assert_array_equal(np.array(m2.nodes["A"].spring_coupled), _spd(3))


def test_old_json_without_spring_fields_opens():
    d = {"name": "old", "materials": [], "sections": [],
         "nodes": [{"name": "A", "x": 0, "y": 0, "z": 0, "restraint": [True] * 6,
                    "spring": [0] * 6}]}
    m = Model.from_dict(d)
    assert m.nodes["A"].spring_coupled is None
    assert m.line_springs == [] and m.area_springs == []


# ---------------------------------------------------------------------------
# Line springs on frames
# ---------------------------------------------------------------------------
def _hetenyi_center(P, k, EI, L):
    """Hetenyi (1946) Art. 12: free-free beam of length L on a Winkler foundation k (force/length^2),
    load P at the centre. Returns (deflection, bending moment) at the centre."""
    b = (k / (4.0 * EI)) ** 0.25
    bL = b * L
    den = math.sinh(bL) + math.sin(bL)
    w = P * b / (2.0 * k) * (2.0 + math.cosh(bL) + math.cos(bL)) / den
    M = P / (4.0 * b) * (math.cosh(bL) - math.cos(bL)) / den
    return w, M


def _beam_on_foundation(n, axis, angle=0.0, spring_dir="2", load_dir="2",
                        L=10.0, EI=2e4, k=4e3, P=100.0):
    """Beam along unit vector `axis`, divided into n frames, line spring on every frame,
    point load -P along local `load_dir` at the centre (applied as a frame point load)."""
    E = 3e7
    I = EI / E
    m = Model()
    m.add_material(Material("C", E=E, nu=0.2))
    m.add_section(Section("S", "C", A=0.5, I2=I, I3=I, J=I))  # As2 = As3 = 0: Euler-Bernoulli
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    for i in range(n + 1):
        m.add_node(f"N{i}", *(axis * L * i / n))
    for i in range(n):
        m.add_frame(f"F{i}", f"N{i}", f"N{i + 1}", "S", angle=angle)
        m.add_line_spring(f"F{i}", spring_dir, k)
    m.add_load_case("P")
    m.add_point_load("P", f"F{n // 2}", load_dir, -P, position=0.0)
    return m


@pytest.mark.parametrize("axis,angle", [((1, 0, 0), 0.0), ((1, 2, 0.5), 30.0)])
def test_line_spring_beam_on_elastic_foundation(axis, angle):
    """Centre deflection and moment converge to Hetenyi's closed form at rate h^2
    (spring lumped by tributary length). The inclined case checks the local
    axes of the spring (direction 2 with a 30 degree section rotation)."""
    L, EI, k, P = 10.0, 2e4, 4e3, 100.0
    w_ref, M_ref = _hetenyi_center(P, k, EI, L)
    errs = []
    for n in (50, 100):
        m = _beam_on_foundation(n, axis, angle)
        an = Analysis(m).run()
        el = an.elements[f"F{n // 2}"]
        w = -(el.R[1] @ an.displacement("P", f"N{n // 2}")[:3])   # along -local 2
        M = an.frame_forces_at("P", f"F{n // 2}", 0.0)[5]
        errs.append((w / w_ref - 1.0, M / M_ref - 1.0))
        # equilibrium: springs carry the whole load
        Ptot = -P * el.R[1]
        tot = sum(an.support_reaction("P", nn)[:3] for nn in m.nodes)
        np.testing.assert_allclose(tot, -Ptot, atol=1e-9 * P)
    (ew1, em1), (ew2, em2) = errs
    assert abs(ew2) < 1e-4 and abs(em2) < 1e-3
    # second-order convergence: halving h divides the error by ~4
    assert 3.5 < ew1 / ew2 < 4.5 and 3.5 < em1 / em2 < 4.5


def test_line_spring_lumped_by_tributary_length():
    """Each end joint receives stiffness k L / 2 along the spring direction (CSI test problem
    'Line and area springs': equivalent joint springs from the tributary length)."""
    m = Model()
    m.add_material(Material("C", E=3e7))
    m.add_section(Section.rectangle("S", "C", 0.5, 0.3))
    m.add_node("A", 0, 0, 0, restraint=(False, False, False, True, True, True))
    m.add_node("B", 3, 4, 0, restraint=(False, False, False, True, True, True))
    m.add_frame("F", "A", "B", "S")
    m.add_line_spring("F", "1", 200.0)  # along the member axis
    m.add_line_spring("F", "Z", 50.0)
    m.add_line_spring("F", "3", 80.0)   # horizontal, perpendicular to the member
    m.add_load_case("L")
    m.add_nodal_load("L", "A", FX=3.0, FY=4.0, FZ=-10.0)
    m.add_nodal_load("L", "B", FX=3.0, FY=4.0, FZ=-10.0)
    an = Analysis(m).run()
    # L = 5: each joint gets 200*2.5 = 500 axially and 50*2.5 = 125 vertically;
    # the frame moves as a rigid body (equal loads), so u = F / k at each joint
    ua = an.displacement("L", "A")
    np.testing.assert_allclose(ua[:3], [3.0 / 500, 4.0 / 500, -10.0 / 125], rtol=1e-9)
    np.testing.assert_allclose(an.spring_forces("L", "B")[:3], [-3.0, -4.0, 10.0], rtol=1e-9)


def test_line_spring_validation():
    m = Model()
    m.add_material(Material("C", E=3e7))
    m.add_section(Section.rectangle("S", "C", 0.5, 0.3))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 1, 0, 0)
    m.add_frame("F", "A", "B", "S")
    with pytest.raises(KeyError, match="frame 'G'"):
        m.add_line_spring("G", "2", 1.0)
    with pytest.raises(ValueError, match="direction"):
        m.add_line_spring("F", "Gravity", 1.0)
    with pytest.raises(ValueError, match="stiffness"):
        m.add_line_spring("F", "2", -1.0)


# ---------------------------------------------------------------------------
# Area springs on shells
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("shell_type", ["thin", "thick"])
def test_area_spring_rigid_translation_irregular_mesh(shell_type):
    """Free slab of irregular quadrilaterals on a uniform foundation under uniform load:
    it translates as a rigid body, w = q / k at every node, no moments (statics)."""
    q, k = 12.0, 3000.0
    m = Model()
    m.add_material(Material("C", E=3e7, nu=0.2))
    m.add_shell_section("SL", "C", 0.25, shell_type)
    m.mesh_quad("P", [(0, 0, 0), (7, 0.5, 0), (6, 5, 0), (-1, 4, 0)], 5, 4, "SL")
    for nd in m.nodes.values():
        nd.restraint = (True, True, False, False, False, True)
    m.add_load_case("Q")
    for s in m.shells:
        m.add_area_spring(s, "3", k)
        m.add_shell_load("Q", s, "Gravity", q)
    an = Analysis(m).run()
    for nn in m.nodes:
        u = an.displacement("Q", nn)
        assert u[2] == pytest.approx(-q / k, rel=1e-9)
        assert np.max(np.abs(u[3:5])) < 1e-12
    f = an.shell_forces("Q", "P_2_2")
    assert max(abs(f[x]) for x in ("M11", "M22", "M12")) < 1e-8 * q
    # equilibrium: total spring force = q * plan area (shoelace formula)
    xy = np.array([(0, 0), (7, 0.5), (6, 5), (-1, 4)], float)
    area = 0.5 * abs(np.dot(xy[:, 0], np.roll(xy[:, 1], -1)) - np.dot(xy[:, 1], np.roll(xy[:, 0], -1)))
    tot = _total_support(an, "Q", m)
    assert tot[2] == pytest.approx(q * area, rel=1e-9)


def test_area_spring_wall_global_and_local_directions():
    """Vertical wall in the X-Z plane with springs in global X and along its local axis 3
    (normal = -Y or +Y): uniform loads translate it rigidly, u = q / k."""
    m = Model()
    m.add_material(Material("C", E=3e7, nu=0.2))
    m.add_shell_section("W", "C", 0.2)
    m.mesh_quad("W", [(0, 0, 0), (4, 0, 0), (4, 0, 3), (0, 0, 3)], 4, 3, "W")
    for nd in m.nodes.values():
        nd.restraint = (False, False, True, False, False, False)
    m.add_load_case("L")
    for s in m.shells:
        m.add_area_spring(s, "X", 500.0)
        m.add_area_spring(s, "3", 800.0)
        m.add_shell_load("L", s, "X", 5.0)
        m.add_shell_load("L", s, "3", -8.0)
    an = Analysis(m).run()
    n3 = an.shell_elements["W_0_0"].R_s[2]
    for nn in m.nodes:
        u = an.displacement("L", nn)
        assert u[0] == pytest.approx(5.0 / 500.0, rel=1e-9)
        assert u[:3] @ n3 == pytest.approx(-8.0 / 800.0, rel=1e-9)
    tot = _total_support(an, "L", m)
    applied = 5.0 * 12.0 * np.array([1.0, 0.0, 0.0]) - 8.0 * 12.0 * n3
    np.testing.assert_allclose(tot[:3], -applied, atol=1e-9 * 100)


def _hertz_quarter_plate(n, size_l=8.0):
    """Quarter of a square thin plate (side 2*size_l*l) on a Winkler foundation, point load at
    the centre, symmetry conditions on the two cut edges."""
    E, nu, t, k, P = 3e7, 0.2, 0.2, 2e4, 100.0
    D = E * t ** 3 / (12 * (1 - nu ** 2))
    a = size_l * (D / k) ** 0.25
    m = Model()
    m.add_material(Material("C", E=E, nu=nu))
    m.add_shell_section("SL", "C", t, "thin")
    g = m.mesh_quad("P", [(0, 0, 0), (a, 0, 0), (a, a, 0), (0, a, 0)], n, n, "SL")
    for nd in m.nodes.values():
        r = [True, True, False, False, False, True]
        if abs(nd.x) < 1e-9:
            r[4] = True     # symmetry about x = 0: slope dw/dx = 0
        if abs(nd.y) < 1e-9:
            r[3] = True     # symmetry about y = 0
        nd.restraint = tuple(r)
    for s in m.shells:
        m.add_area_spring(s, "3", k)
    m.add_load_case("P")
    m.add_nodal_load("P", g[0][0], FZ=-P / 4)
    an = Analysis(m).run()
    w = -an.displacement("P", g[0][0])[2]
    tot = _total_support(an, "P", m)
    return w / (P / (8 * math.sqrt(k * D))) - 1.0, tot[2], P / 4


def test_area_spring_plate_point_load_hertz():
    """Thin plate on a Winkler foundation under a point load converges to Hertz's
    w_max = P / (8 sqrt(k D)) (Timoshenko & Woinowsky-Krieger 1959, Art. 57)."""
    e1, _, _ = _hertz_quarter_plate(24)
    e2, Fz, P4 = _hertz_quarter_plate(48)
    assert 0.0 < e2 < 0.005
    assert e2 < 0.5 * e1
    assert Fz == pytest.approx(P4, rel=1e-9)


def test_area_spring_validation():
    m = Model()
    m.add_material(Material("C", E=3e7))
    m.add_shell_section("SL", "C", 0.2)
    m.mesh_quad("P", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 1, 1, "SL")
    with pytest.raises(KeyError, match="shell 'Q'"):
        m.add_area_spring("Q", "3", 1.0)
    with pytest.raises(ValueError, match="direction"):
        m.add_area_spring("P_0_0", "4", 1.0)


# ---------------------------------------------------------------------------
# Mixed model: equilibrium, combinations, JSON
# ---------------------------------------------------------------------------
def _mixed_model():
    m = Model()
    m.add_material(Material("C", E=3e7, nu=0.2, weight=25.0))
    m.add_section(Section.rectangle("B", "C", 0.5, 0.3))
    m.add_shell_section("SL", "C", 0.2)
    m.mesh_quad("S", [(0, 0, 0), (4, 0, 0), (4, 3, 0), (0, 3, 0)], 4, 3, "SL")
    m.add_node("T", 4, 3, 3)
    m.add_frame("C1", "S_4_3", "T", "B")
    m.add_node("U", 4, 6, 3)
    m.add_frame("G1", "T", "U", "B")
    m.add_line_spring("G1", "Z", 2e3)
    m.add_line_spring("G1", "X", 1e3)
    m.add_line_spring("G1", "Y", 1e3)
    m.nodes["U"].restraint = (False, False, False, True, True, True)
    for s in m.shells:
        m.add_area_spring(s, "3", 1e4)
        m.add_area_spring(s, "X", 1e3)
        m.add_area_spring(s, "Y", 1e3)
    m.set_coupled_spring("S_0_0", np.diag([0, 0, 0, 0, 0, 1e4]))
    m.nodes["S_0_0"].restraint = (False, False, False, False, False, False)
    m.nodes["S_4_0"].restraint = (False, False, False, False, False, True)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 2.0)
    m.add_distributed_load("LIVE", "G1", "Gravity", 5.0)
    m.add_nodal_load("LIVE", "T", FX=7.0, FY=-3.0, MZ=2.0)
    m.add_combination("C", {"DEAD": 1.35, "LIVE": 1.5})
    m.add_combination("ENV", {"DEAD": 1.0, "C": 1.0}, kind="envelope")
    return m


def test_mixed_model_equilibrium_and_combination(tmp_path):
    m = _mixed_model()
    an = Analysis(m).run()
    # applied totals, computed from the inputs
    Wd = 25.0 * (0.2 * 12.0 + 0.15 * (3.0 + 3.0))
    live = np.array([7.0, -3.0, -(2.0 * 12.0 + 5.0 * 3.0)])
    for case, F in (("DEAD", np.array([0, 0, -Wd])), ("LIVE", live)):
        tot = _total_support(an, case, m)
        np.testing.assert_allclose(tot[:3], -F, atol=1e-9 * np.abs(F).max())
    # linear combination of spring forces
    for nn in ("S_2_1", "U", "S_0_0"):
        np.testing.assert_allclose(an.spring_forces("C", nn),
                                   1.35 * an.spring_forces("DEAD", nn)
                                   + 1.5 * an.spring_forces("LIVE", nn), rtol=1e-12, atol=1e-12)
    mx, mn = an.spring_forces("ENV", "S_2_1")
    assert np.all(mx >= mn)
    # JSON round trip gives the same answer
    p = tmp_path / "m.json"
    m.save(str(p))
    an2 = Analysis(Model.load(str(p))).run()
    np.testing.assert_allclose(an2.displacement("C", "T"), an.displacement("C", "T"), rtol=1e-12)


def test_springs_do_not_hide_instability():
    """A line spring in Z only does not stabilise a free beam horizontally."""
    m = Model()
    m.add_material(Material("C", E=3e7))
    m.add_section(Section.rectangle("S", "C", 0.5, 0.3))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 4, 0, 0)
    m.add_frame("F", "A", "B", "S")
    m.add_line_spring("F", "Z", 1e3)
    m.add_load_case("L")
    m.add_nodal_load("L", "B", FZ=-1.0)
    with pytest.raises(AnalysisError):
        Analysis(m).run()
