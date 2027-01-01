"""Frame core tests added from the mutation testing report (ROADMAP 2.5.4).

Each test closes a gap found by mutmut (see verification/mutation/README.md). The references are
independent of RafiStruct:

- statics of a free body (cantilever, simply supported beam);
- Euler-Bernoulli / Timoshenko cantilever formulas: tip deflection of a point load P at distance a
  from the support, P a^2 (3L - a) / (6 EI); of a point moment M at a, M a (2L - a) / (2 EI); shear
  deflection P a / (G As); twist T a / (G J); axial N a / (E A) (for example Gere & Goodno,
  "Mechanics of Materials", tables of beam deflections, Appendix G);
- fixed-end moments of a point load P at a on a fixed-fixed beam, P a b^2 / L^2 and P a^2 b / L^2
  (Hibbeler, "Structural Analysis", fixed-end moment table), integrated in closed form for a
  partial uniform load;
- default local axes: a frame element is vertical when the sine of the angle between its
  local 1 axis and the global Z axis is below 1e-3 (CSI Analysis Reference Manual, chapter "The
  Frame Element", section "Default Orientation").

Every model checks equilibrium (total reaction = total load, relative error <= 1e-9).
"""
import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, AnalysisError, Material, Model, Section
from rafistruct.element import FrameElement, LocalLoads, local_axes

E = 2.0e8
NU = 0.3
G = E / (2 * (1 + NU))
REL = 1e-9
A, I2, I3, J = 0.01, 2e-5, 8e-5, 1e-5


def _model(weight=0.0):
    m = Model()
    m.add_material(Material("S", E, NU, weight=weight))
    m.add_section(Section("SEC", "S", A=A, I2=I2, I3=I3, J=J))
    return m


def _cantilever(L=5.0, weight=0.0):
    m = _model(weight)
    m.add_node("N0", 0, 0, 0, restraint=FIXED)
    m.add_node("N1", L, 0, 0)
    m.add_frame("F", "N0", "N1", "SEC")
    return m


def _total_reaction(a, case):
    return sum(a.reaction(case, n)[:3] for n in a.model.nodes)


# --- element geometry and properties -------------------------------------------------------
def test_zero_length_element_is_rejected():
    m = _model()
    m.add_node("A", 1, 2, 3, restraint=FIXED)
    m.add_node("B", 1, 2, 3)
    m.add_frame("F", "A", "B", "SEC")
    m.add_load_case("P")
    with pytest.raises(ValueError, match="zero length"):
        Analysis(m).run()


def test_vertical_member_rule_uses_sine_below_1e3():
    """sin = 7e-4: vertical member, local 2 = +X. sin = 2e-3: not vertical, local 2 points up
    in the vertical plane through the member, which is about -X for this member."""
    for s, e2_expected in ((7e-4, np.array([1.0, 0.0, 0.0])), (2e-3, None)):
        c = np.sqrt(1 - s * s)
        R, L = local_axes((0, 0, 0), (2 * s, 0, 2 * c))
        assert L == pytest.approx(2.0, rel=1e-12)
        if e2_expected is not None:
            np.testing.assert_allclose(R[1], e2_expected, atol=1e-12)
        else:
            np.testing.assert_allclose(R[1], [-c, 0.0, s], atol=1e-12)
            np.testing.assert_allclose(R[2], [0.0, -1.0, 0.0], atol=1e-12)


def test_small_rigidities_are_not_treated_as_rigid():
    """Rigidities below 1 (E A, G As, E I, G J < 1 in the user's units) are real values."""
    E1, nu1 = 1.0, 0.25
    G1 = E1 / (2 * (1 + nu1))
    A1, As1, I1, J1, L, P = 0.5, 0.4, 0.25, 0.3, 2.0, 1e-3
    m = Model()
    m.add_material(Material("M", E1, nu1))
    m.add_section(Section("S", "M", A=A1, I2=I1, I3=I1, J=J1, As2=As1, As3=As1))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0)
    m.add_frame("F", "A", "B", "S")
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FX=P, FZ=-P, MX=P)
    a = Analysis(m).run()
    u = a.displacement("P", "B")
    assert u[0] == pytest.approx(P * L / (E1 * A1), rel=REL)
    assert u[2] == pytest.approx(-(P * L ** 3 / (3 * E1 * I1) + P * L / (G1 * As1)), rel=REL)
    assert u[3] == pytest.approx(P * L / (G1 * J1), rel=REL)
    np.testing.assert_allclose(_total_reaction(a, "P"), [-P, 0.0, P], rtol=REL, atol=1e-15)


@pytest.mark.parametrize("which", ["A", "I2", "I3", "J"])
def test_frame_element_rejects_zero_property(which):
    props = dict(A=A, I2=I2, I3=I3, J=J)
    props[which] = 0.0
    with pytest.raises(ValueError, match="must be positive"):
        FrameElement((0, 0, 0), (3, 0, 0), E, G, props["A"], props["I2"], props["I3"], props["J"])


def test_frame_element_direct_api_with_loads():
    """FrameElement used directly: no load gives zero fixed-end forces; internal forces include
    the loads left of the station (cantilever under a uniform load w, statics)."""
    L, w = 4.0, 3.0
    el = FrameElement((0, 0, 0), (L, 0, 0), E, G, A, I2, I3, J)
    # defaults: no shear deformation (Euler-Bernoulli 12 E I / L^3), no rotation of the section
    assert el.K_local[1, 1] == pytest.approx(12 * E * I3 / L ** 3, rel=1e-12)
    assert el.K_local[2, 2] == pytest.approx(12 * E * I2 / L ** 3, rel=1e-12)
    np.testing.assert_allclose(el.R, [[1, 0, 0], [0, 0, 1], [0, -1, 0]], atol=1e-15)
    np.testing.assert_array_equal(el.fixed_end_forces(LocalLoads()), np.zeros(12))
    loads = LocalLoads(dists=[(0.0, L, np.array([0.0, -w, 0.0]))])
    # end forces of the cantilever fixed at i: support reaction w L up, moment w L^2 / 2
    end = np.zeros(12)
    end[1] = w * L
    end[5] = w * L ** 2 / 2
    x = 1.5
    f = el.internal_forces(end, loads, x)
    # free body of the part right of x: V2 = -w (L - x) on the positive face, M3 = -w (L - x)^2 / 2
    np.testing.assert_allclose(f, [0, -w * (L - x), 0, 0, 0, -w * (L - x) ** 2 / 2], atol=1e-12)


# --- loads on elements -----------------------------------------------------------------------
def test_partial_uniform_load_ending_before_one_length_unit():
    """Fixed-fixed beam, uniform load w on [0, a] with a = 0.5 (absolute):
    M_A = w a^2 (6L^2 - 8aL + 3a^2) / (12 L^2), M_B = w a^3 (4L - 3a) / (12 L^2)."""
    L, w, aa = 6.0, 10.0, 0.5
    m = _cantilever(L)
    m.nodes["N1"].restraint = FIXED
    m.add_load_case("W")
    m.add_distributed_load("W", "F", "Gravity", w, start=0.0, end=aa, relative=False)
    a = Analysis(m).run()
    MA = w * aa ** 2 * (6 * L ** 2 - 8 * aa * L + 3 * aa ** 2) / (12 * L ** 2)
    MB = w * aa ** 3 * (4 * L - 3 * aa) / (12 * L ** 2)
    assert a.frame_forces_at("W", "F", 0.0)[5] == pytest.approx(-MA, rel=REL)
    assert a.frame_forces_at("W", "F", 1.0)[5] == pytest.approx(-MB, rel=REL)
    assert _total_reaction(a, "W")[2] == pytest.approx(w * aa, rel=REL)


def _cantilever_many_point_loads():
    """Cantilever along +X fixed at x = 0, two loads of each kind (global directions)."""
    L = 5.0
    m = _cantilever(L)
    m.add_load_case("P")
    loads = [  # (direction, value, x, moment)
        ("X", 3.0, 1.2, False), ("X", -1.0, 4.1, False),
        ("Z", -10.0, 1.0, False), ("Z", -4.0, 3.0, False),
        ("Y", 6.0, 2.0, False), ("Y", -3.0, 4.5, False),
        ("X", 2.0, 2.2, True), ("X", 1.5, 4.4, True),
        ("Y", 5.0, 1.5, True), ("Y", -2.0, 4.0, True),
        ("Z", 3.0, 2.5, True), ("Z", 1.0, 3.5, True),
    ]
    for d, v, x, mom in loads:
        m.add_point_load("P", "F", d, v, position=x, relative=False, moment=mom)
    return m, L, loads


def test_several_point_loads_and_moments_on_one_element_tip_displacement():
    m, L, loads = _cantilever_many_point_loads()
    a = Analysis(m).run()
    ux = sum(v * x / (E * A) for d, v, x, mom in loads if d == "X" and not mom)
    rx = sum(v * x / (G * J) for d, v, x, mom in loads if d == "X" and mom)
    # local 2 = +Z (bending with I3), local 3 = -Y (bending with I2)
    uz = (sum(v * x ** 2 * (3 * L - x) / (6 * E * I3) for d, v, x, mom in loads if d == "Z" and not mom)
          - sum(v * x * (2 * L - x) / (2 * E * I3) for d, v, x, mom in loads if d == "Y" and mom))
    uy = (sum(v * x ** 2 * (3 * L - x) / (6 * E * I2) for d, v, x, mom in loads if d == "Y" and not mom)
          + sum(v * x * (2 * L - x) / (2 * E * I2) for d, v, x, mom in loads if d == "Z" and mom))
    u = a.displacement("P", "N1")
    assert u[0] == pytest.approx(ux, rel=REL)
    assert u[1] == pytest.approx(uy, rel=REL)
    assert u[2] == pytest.approx(uz, rel=REL)
    assert u[3] == pytest.approx(rx, rel=REL)
    F = np.zeros(3)
    for d, v, x, mom in loads:
        if not mom:
            F["XYZ".index(d)] += v
    np.testing.assert_allclose(_total_reaction(a, "P"), -F, rtol=REL, atol=1e-12)


@pytest.mark.parametrize("x", [0.5, 2.7, 4.2])
def test_several_point_loads_and_moments_internal_forces_by_statics(x):
    """Internal forces on the positive face at x = loads on the free part right of x, reduced to
    the section (force sum, moment sum about the section), in local axes; the results have M2
    with the opposite sign."""
    m, L, loads = _cantilever_many_point_loads()
    a = Analysis(m).run()
    F = np.zeros(3)
    M = np.zeros(3)
    for d, v, xp, mom in loads:
        if xp <= x:
            continue
        vec = np.zeros(3)
        vec["XYZ".index(d)] = v
        if mom:
            M += vec
        else:
            F += vec
            M += np.cross(np.array([xp - x, 0.0, 0.0]), vec)
    R = a.elements["F"].R
    expected = np.concatenate([R @ F, R @ M])
    expected[4] = -expected[4]
    np.testing.assert_allclose(a.frame_forces_at("P", "F", x, relative=False), expected,
                               rtol=1e-9, atol=1e-9)


def test_load_position_validation():
    m = _cantilever(4.0)
    m.add_load_case("ZERO")
    m.add_distributed_load("ZERO", "F", "Gravity", 1.0, start=1.0, end=1.0, relative=False)
    with pytest.raises(ValueError, match="'F'"):
        Analysis(m).run()
    m = _cantilever(4.0)
    m.add_load_case("LONG")
    m.add_distributed_load("LONG", "F", "Gravity", 1.0, start=0.0, end=4.5, relative=False)
    with pytest.raises(ValueError, match="'F'"):
        Analysis(m).run()
    m = _cantilever(4.0)
    m.add_load_case("OUT")
    m.add_point_load("OUT", "F", "Gravity", 1.0, position=4.5, relative=False)
    with pytest.raises(ValueError, match="'F'"):
        Analysis(m).run()


def test_point_load_at_the_element_end_is_accepted():
    L, P = 4.0, 7.0
    m = _cantilever(L)
    m.add_load_case("TIP")
    m.add_point_load("TIP", "F", "Gravity", P, position=1.0)
    a = Analysis(m).run()
    assert a.displacement("TIP", "N1")[2] == pytest.approx(-P * L ** 3 / (3 * E * I3), rel=REL)
    assert _total_reaction(a, "TIP")[2] == pytest.approx(P, rel=REL)


def test_self_weight_factor_scales_frame_weight():
    L, gamma = 5.0, 78.5
    m = _cantilever(L, weight=gamma)
    m.add_load_case("DEAD2", self_weight=2.0)
    a = Analysis(m).run()
    assert a.base_reaction("DEAD2")[2] == pytest.approx(2.0 * gamma * A * L, rel=REL)


def test_two_nodal_loads_on_one_node_add_up():
    L = 5.0
    m = _cantilever(L)
    m.add_load_case("P")
    m.add_nodal_load("P", "N1", FZ=-3.0)
    m.add_nodal_load("P", "N1", FZ=-2.0)
    a = Analysis(m).run()
    assert a.displacement("P", "N1")[2] == pytest.approx(-5.0 * L ** 3 / (3 * E * I3), rel=REL)
    assert _total_reaction(a, "P")[2] == pytest.approx(5.0, rel=REL)


def test_two_ground_displacements_on_one_node_add_up():
    """Fixed-fixed beam, end j settles by 0.01 + 0.02: end moment 6 E I Delta / L^2."""
    L = 5.0
    m = _cantilever(L)
    m.nodes["N1"].restraint = FIXED
    m.add_load_case("SET")
    m.add_ground_displacement("SET", "N1", UZ=-0.01)
    m.add_ground_displacement("SET", "N1", UZ=-0.02)
    a = Analysis(m).run()
    assert abs(a.frame_forces_at("SET", "F", 0.0)[5]) == pytest.approx(6 * E * I3 * 0.03 / L ** 2,
                                                                         rel=REL)
    assert abs(a.reaction("SET", "N1")[2]) == pytest.approx(12 * E * I3 * 0.03 / L ** 3, rel=REL)
    np.testing.assert_allclose(_total_reaction(a, "SET"), 0.0, atol=1e-9)


def test_torsion_and_shear_area_modifiers():
    """Modifiers J x 2, As2 x 2, As3 x 3."""
    L, P, T, As = 2.0, 50.0, 4.0, 0.006
    m = Model()
    m.add_material(Material("S", E, NU))
    m.add_section(Section("SEC", "S", A=A, I2=I2, I3=I3, J=J, As2=As, As3=As))
    m.add_node("N0", 0, 0, 0, restraint=FIXED)
    m.add_node("N1", L, 0, 0)
    m.add_frame("F", "N0", "N1", "SEC", modifiers=(1, 2, 3, 2, 1, 1, 1, 1))
    m.add_load_case("P")
    m.add_nodal_load("P", "N1", FY=P, FZ=P, MX=T)
    a = Analysis(m).run()
    u = a.displacement("P", "N1")
    # local 2 = +Z uses I3 and As2; local 3 = -Y uses I2 and As3
    assert u[2] == pytest.approx(P * L ** 3 / (3 * E * I3) + P * L / (G * 2 * As), rel=REL)
    assert u[1] == pytest.approx(P * L ** 3 / (3 * E * I2) + P * L / (G * 3 * As), rel=REL)
    assert u[3] == pytest.approx(T * L / (G * 2 * J), rel=REL)


# --- results ---------------------------------------------------------------------------------
def test_base_reaction_moment_about_origin():
    """Fixed-fixed beam away from the origin: the total reaction balances the load, and its
    moment about the origin balances the moment of the load, -(r x F)."""
    m = _model()
    m.add_node("A", 1.0, 2.0, 0.5, restraint=FIXED)
    m.add_node("B", 7.0, 2.0, 0.5, restraint=FIXED)
    m.add_frame("F", "A", "B", "SEC")
    m.add_load_case("P")
    P, xp = 30.0, 2.0
    m.add_point_load("P", "F", "Gravity", P, position=xp, relative=False)
    a = Analysis(m).run()
    r_load = np.array([1.0 + xp, 2.0, 0.5])
    F_load = np.array([0.0, 0.0, -P])
    base = a.base_reaction("P")
    np.testing.assert_allclose(base[:3], -F_load, rtol=REL, atol=1e-9)
    np.testing.assert_allclose(base[3:], -np.cross(r_load, F_load), rtol=REL, atol=1e-9)
    # the support moments are part of it (fixed ends): check they are not zero
    assert abs(a.reaction("P", "A")[4]) > 1.0


def test_fully_restrained_model_and_unconnected_last_node():
    """All nodes restrained: reactions equal minus the applied nodal loads. The last node has no
    element at all."""
    m = _model()
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 3, 0, 0, restraint=FIXED)
    m.add_frame("F", "A", "B", "SEC")
    m.add_node("LONE", 9, 9, 9, restraint=FIXED)
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-5.0, MX=2.0)
    m.add_nodal_load("P", "LONE", FX=1.0)
    a = Analysis(m).run()
    np.testing.assert_allclose(a.reaction("P", "B"), [0, 0, 5.0, -2.0, 0, 0], atol=1e-12)
    np.testing.assert_allclose(a.reaction("P", "LONE"), [-1.0, 0, 0, 0, 0, 0], atol=1e-12)
    np.testing.assert_allclose(a.displacement("P", "B"), 0.0, atol=0.0)


def test_frame_forces_table_simply_supported_beam():
    """frame_forces: 11 equally spaced stations by default, M3 = w x (L - x) / 2 (sagging
    positive)."""
    L, w = 8.0, 12.0
    m = _model()
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("F", "A", "B", "SEC")
    m.add_load_case("W")
    m.add_distributed_load("W", "F", "Gravity", w)
    a = Analysis(m).run()
    xs, f = a.frame_forces("W", "F")
    np.testing.assert_allclose(xs, np.linspace(0.0, L, 11), rtol=0, atol=1e-12)
    assert f.shape == (11, 6)
    np.testing.assert_allclose(f[:, 5], w * xs * (L - xs) / 2, rtol=1e-9, atol=1e-9)
    xs5, f5 = a.frame_forces("W", "F", n_stations=5)
    np.testing.assert_allclose(f5[:, 5], w * xs5 * (L - xs5) / 2, rtol=1e-9, atol=1e-9)
    assert _total_reaction(a, "W")[2] == pytest.approx(w * L, rel=REL)


def _two_case_cantilever_with_spring(k=2.0e3):
    L = 4.0
    m = _cantilever(L)
    m.nodes["N1"].spring = (0.0, 0.0, k, 0.0, 0.0, 0.0)
    m.add_load_case("A")
    m.add_nodal_load("A", "N1", FZ=-10.0)
    m.add_load_case("B")
    m.add_nodal_load("B", "N1", FZ=4.0)
    m.add_combination("ENV", {"A": 2.0, "B": 1.5}, kind="envelope")
    m.add_combination("ENV2", {"ENV": 2.0}, kind="envelope")
    return m, L, k


def test_envelope_factors_scale_every_result():
    """Envelope factors other than 1 multiply every result. Cantilever with a tip spring k:
    tip deflection = P / (k + 3 E I / L^3)."""
    m, L, k = _two_case_cantilever_with_spring()
    a = Analysis(m).run()
    kb = 3 * E * I3 / L ** 3
    dA, dB = -10.0 / (k + kb), 4.0 / (k + kb)
    vals = {"A": 2.0 * dA, "B": 1.5 * dB}
    for env, f in (("ENV", 1.0), ("ENV2", 2.0)):
        hi, lo = max(vals.values()) * f, min(vals.values()) * f
        d = a.displacement(env, "N1")
        assert d[0][2] == pytest.approx(hi, rel=REL)
        assert d[1][2] == pytest.approx(lo, rel=REL)
        # spring force = -k u
        s = a.spring_forces(env, "N1")
        assert s[0][2] == pytest.approx(-k * lo, rel=REL)
        assert s[1][2] == pytest.approx(-k * hi, rel=REL)
        s2 = a.support_reaction(env, "N1")
        assert s2[0][2] == pytest.approx(-k * lo, rel=REL)
        # support reaction at the fixed end: load share carried by the beam, kb u
        r = a.reaction(env, "N0")
        assert r[0][2] == pytest.approx(-kb * lo, rel=REL)
        assert r[1][2] == pytest.approx(-kb * hi, rel=REL)
        assert r[0][4] == pytest.approx(kb * hi * L, rel=REL)
        assert r[1][4] == pytest.approx(kb * lo * L, rel=REL)
        sr = a.support_reaction(env, "N0")
        np.testing.assert_allclose(sr, r, rtol=REL)
        # M3 at the support = shear carried by the beam x L
        ff = a.frame_forces_at(env, "F", 0.0)
        assert ff[0][5] == pytest.approx(kb * hi * L, rel=REL)
        assert ff[1][5] == pytest.approx(kb * lo * L, rel=REL)
        ff = a.frame_forces_at(env, "F", 0.25)
        assert ff[0][5] == pytest.approx(kb * hi * 0.75 * L, rel=REL)
        assert ff[1][5] == pytest.approx(kb * lo * 0.75 * L, rel=REL)
    assert sorted(a.linear_components("ENV2")) == [("A", 4.0), ("B", 3.0)]
    assert a.linear_components("A") == [("A", 1.0)]
    with pytest.raises(KeyError, match="NOPE"):
        a.linear_components("NOPE")


def test_results_requested_before_run_raise_key_error():
    m, _, _ = _two_case_cantilever_with_spring()
    a = Analysis(m)
    with pytest.raises(KeyError):
        a.displacement("A", "N1")
    with pytest.raises(KeyError):
        a.reaction("A", "N0")
    with pytest.raises(KeyError):
        a.support_reaction("A", "N0")
    with pytest.raises(KeyError):
        a.linear_components("A")


def test_linear_combination_defined_before_its_component():
    m = _cantilever(4.0)
    m.add_load_case("D")
    m.add_nodal_load("D", "N1", FZ=-1.0)
    m.add_combination("OUTER", {"INNER": 2.0, "D": 0.5})
    m.add_combination("INNER", {"D": 1.5})
    a = Analysis(m).run()
    d = a.displacement("D", "N1")[2]
    assert a.displacement("OUTER", "N1")[2] == pytest.approx(3.5 * d, rel=REL)
    assert d == pytest.approx(-4.0 ** 3 / (3 * E * I3), rel=REL)


def test_combination_errors():
    m = _cantilever(4.0)
    m.add_load_case("D")
    m.add_combination("BAD", {"D": 1.0, "GHOST": 1.0})
    with pytest.raises(AnalysisError, match=r"'BAD' refers to missing cases: \['GHOST'\]$"):
        Analysis(m).run()
    m = _cantilever(4.0)
    m.add_load_case("D")
    m.add_combination("C1", {"C2": 1.0})
    m.add_combination("C2", {"C1": 1.0})
    with pytest.raises(AnalysisError, match="Circular"):
        Analysis(m).run()


def test_instability_message_names_the_first_ten_free_dofs():
    """Two nodes without any element or restraint: 12 free degrees of freedom with no stiffness;
    the message lists the first ten in UX..RZ order."""
    m = _cantilever(4.0)
    m.add_node("P1", 9, 0, 0)
    m.add_node("P2", 9, 9, 0)
    m.add_load_case("D")
    with pytest.raises(AnalysisError) as exc:
        Analysis(m).run()
    msg = str(exc.value)
    labels = [f"node P1 ({d})" for d in ("UX", "UY", "UZ", "RX", "RY", "RZ")]
    labels += [f"node P2 ({d})" for d in ("UX", "UY", "UZ", "RX")]
    assert msg == "The structure is unstable at: " + ", ".join(labels)


def test_support_reaction_envelope_with_a_coupled_spring_on_a_restrained_node():
    """Node free in UX only, coupled spring (kxx = k, kxz = c). The restraint carries c u in Z and
    the spring -c u, so the total Z reaction of every case is 0 (no Z load): the envelope of the
    support reaction is the envelope of the sums, 0, not the sum of the two envelopes."""
    k, c, P, Q = 1.0e3, 4.0e2, 10.0, 6.0
    m = Model()
    K = np.zeros((6, 6))
    K[0, 0], K[0, 2], K[2, 0] = k, c, c
    m.add_node("N", 0, 0, 0, restraint=(False, True, True, True, True, True), spring_coupled=K)
    m.add_load_case("A")
    m.add_nodal_load("A", "N", FX=P)
    m.add_load_case("B")
    m.add_nodal_load("B", "N", FX=-Q)
    m.add_combination("ENV", {"A": 1.0, "B": 1.0}, kind="envelope")
    a = Analysis(m).run()
    assert a.displacement("A", "N")[0] == pytest.approx(P / k, rel=REL)
    hi, lo = a.support_reaction("ENV", "N")
    assert hi[2] == pytest.approx(0.0, abs=1e-9) and lo[2] == pytest.approx(0.0, abs=1e-9)
    assert hi[0] == pytest.approx(Q, rel=REL) and lo[0] == pytest.approx(-P, rel=REL)
