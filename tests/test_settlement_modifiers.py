"""Support settlement (ground displacement) and frame property modifiers (roadmap step 7.6, 7.7).

References: slope-deflection equations for a prismatic Euler-Bernoulli member with end
displacement Delta and end rotation theta (fixed-end moments 6EI.Delta/L^2, 4EI.theta/L and
2EI.theta/L), for example Hibbeler, "Structural Analysis", chapter "Displacement method of
analysis: slope-deflection equations"; mid-span deflection of a simply supported beam under a
central load, P (2L)^3 / (48 EI); cantilever tip deflection P L^3 / (3 EI) and axial
shortening N L / (E A). Every model also checks equilibrium of the reactions (<= 1e-9).
"""
import numpy as np
import pytest

from rafistruct.analysis import Analysis
from rafistruct.model import FIXED, Material, Model, Section

E, I, A, L = 2.0e8, 3.0e-4, 1.2e-2, 5.0


def _fixed_fixed(n_el=1):
    m = Model()
    m.add_material(Material("S", E=E, nu=0.3))
    m.add_section(Section("B", "S", A=A, I2=I, I3=I, J=2 * I))   # no shear deformation
    for i in range(n_el + 1):
        m.add_node(f"N{i}", L * i / n_el, 0, 0)
    m.nodes["N0"].restraint = FIXED
    m.nodes[f"N{n_el}"].restraint = FIXED
    for i in range(n_el):
        m.add_frame(f"F{i}", f"N{i}", f"N{i + 1}", "B")
    m.add_load_case("SET")
    return m


def test_settlement_fixed_fixed_beam():
    """End j of a fixed-fixed beam settles by Delta: end moments 6EI.Delta/L^2, shear 12EI.Delta/L^3,
    mid-span deflection Delta/2 (antisymmetric deflected shape)."""
    D = -0.02
    m = _fixed_fixed(4)
    m.add_ground_displacement("SET", "N4", UZ=D)
    an = Analysis(m).run()
    assert an.displacement("SET", "N4")[2] == pytest.approx(D, rel=1e-12)
    assert an.displacement("SET", "N2")[2] == pytest.approx(D / 2, rel=1e-9)
    V = 12 * E * I * abs(D) / L ** 3
    M = 6 * E * I * abs(D) / L ** 2
    Ri, Rj = an.reaction("SET", "N0"), an.reaction("SET", "N4")
    # the settled support has to pull end j down (Rj < 0), end i pushes up
    assert Ri[2] == pytest.approx(V, rel=1e-9) and Rj[2] == pytest.approx(-V, rel=1e-9)
    assert abs(Ri[4]) == pytest.approx(M, rel=1e-9) and abs(Rj[4]) == pytest.approx(M, rel=1e-9)
    assert abs(an.frame_forces_at("SET", "F0", 0.0)[5]) == pytest.approx(M, rel=1e-9)
    tot = an.base_reaction("SET")
    assert np.max(np.abs(tot[:3])) < 1e-9 * V


def test_settlement_imposed_rotation():
    """Rotation theta imposed at end i: M_i = 4EI.theta/L, M_j = 2EI.theta/L."""
    th = 1e-3
    m = _fixed_fixed(1)
    m.add_ground_displacement("SET", "N0", RY=th)
    an = Analysis(m).run()
    assert abs(an.reaction("SET", "N0")[4]) == pytest.approx(4 * E * I * th / L, rel=1e-9)
    assert abs(an.reaction("SET", "N1")[4]) == pytest.approx(2 * E * I * th / L, rel=1e-9)


def test_settlement_middle_support_two_span_beam_and_combination():
    """Two equal spans, middle support settles Delta: the middle reaction is the force that
    deflects a simply supported beam of span 2L by Delta, R = 48EI.Delta/(2L)^3 = 6EI.Delta/L^3
    (pulling down), ends 3EI.Delta/L^3 each."""
    D = -0.01
    m = Model()
    m.add_material(Material("S", E=E, nu=0.3))
    m.add_section(Section("B", "S", A=A, I2=I, I3=I, J=2 * I))
    m.add_node("A", 0, 0, 0, restraint=(True, True, True, True, False, False))
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_node("C", 2 * L, 0, 0, restraint=(False, True, True, True, False, False))
    m.add_frame("F1", "A", "B", "B")
    m.add_frame("F2", "B", "C", "B")
    m.add_load_case("SET")
    m.add_ground_displacement("SET", "B", UZ=D)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Gravity", 10.0)
    m.add_combination("C", {"SET": 1.5, "Q": 1.0})
    an = Analysis(m).run()
    R = 6 * E * I * abs(D) / L ** 3
    assert an.reaction("SET", "B")[2] == pytest.approx(-R, rel=1e-9)
    assert an.reaction("SET", "A")[2] == pytest.approx(R / 2, rel=1e-9)
    np.testing.assert_allclose(an.reaction("C", "B"),
                               1.5 * an.reaction("SET", "B") + an.reaction("Q", "B"), rtol=1e-12)
    assert an.displacement("C", "B")[2] == pytest.approx(1.5 * D, rel=1e-12)


def test_settlement_validation_and_json(tmp_path):
    m = _fixed_fixed(2)
    with pytest.raises(ValueError, match="not restrained"):
        m.add_ground_displacement("SET", "N1", UZ=-0.01)
    with pytest.raises(KeyError):
        m.add_ground_displacement("SET", "X9", UZ=-0.01)
    m.add_ground_displacement("SET", "N2", UZ=-0.01, RY=0.001)
    p = tmp_path / "g.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert m2.load_cases["SET"].ground[0].values == (0.0, 0.0, -0.01, 0.0, 0.001, 0.0)
    # restraint removed after the load was assigned: the analysis refuses it
    m2.nodes["N2"].restraint = (False,) * 6
    m2.nodes["N1"].restraint = FIXED
    with pytest.raises(ValueError, match="not restrained"):
        Analysis(m2).run()


# ---------------------------------------------------------------------------
# Property modifiers
# ---------------------------------------------------------------------------
def _cantilever(mods=None, weight=0.0):
    m = Model()
    m.add_material(Material("S", E=E, nu=0.3, weight=weight))
    m.add_section(Section("B", "S", A=A, I2=I, I3=2 * I, J=I))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0)
    m.add_frame("F", "A", "B", "B", modifiers=mods)
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FX=-50.0, FY=10.0, FZ=-20.0)
    return m


def test_frame_modifiers_scale_stiffness():
    mods = (0.5, 1.0, 1.0, 1.0, 0.35, 0.7, 1.0, 1.0)
    an = Analysis(_cantilever(mods)).run()
    u = an.displacement("P", "B")
    assert u[0] == pytest.approx(-50.0 * L / (E * A * 0.5), rel=1e-10)
    # horizontal beam along X: local 2 = +Z (bending with I3), local 3 horizontal (bending with I2)
    assert abs(u[2]) == pytest.approx(20.0 * L ** 3 / (3 * E * 2 * I * 0.7), rel=1e-10)
    assert abs(u[1]) == pytest.approx(10.0 * L ** 3 / (3 * E * I * 0.35), rel=1e-10)


def test_frame_weight_modifier_only_changes_self_weight():
    """Self weight = unit weight x A x weight modifier x L; stiffness modifiers do not change it."""
    m = _cantilever((0.5, 1, 1, 1, 0.35, 0.7, 1.0, 1.3), weight=78.5)
    m.add_load_case("DEAD", self_weight=1.0)
    an = Analysis(m).run()
    assert an.base_reaction("DEAD")[2] == pytest.approx(78.5 * A * 1.3 * L, rel=1e-12)


def test_frame_modifiers_validation_and_json(tmp_path):
    with pytest.raises(ValueError, match="8 property modifiers"):
        _cantilever((1.0, 1.0))
    with pytest.raises(ValueError, match="I3 must be > 0"):
        _cantilever((1, 1, 1, 1, 1, 0.0, 1, 1))
    m = _cantilever()
    m.set_frame_modifiers("F", (1, 1, 1, 0.1, 1, 0.35, 1, 1))
    p = tmp_path / "m.json"
    m.save(str(p))
    assert Model.load(str(p)).frames["F"].modifiers == (1, 1, 1, 0.1, 1, 0.35, 1, 1)
    old = {"materials": [{"name": "S", "E": E}], "sections": [
        {"name": "B", "material": "S", "A": A, "I2": I, "I3": I, "J": I}],
        "nodes": [{"name": "A", "x": 0, "y": 0, "z": 0}, {"name": "B", "x": 1, "y": 0, "z": 0}],
        "frames": [{"name": "F", "node_i": "A", "node_j": "B", "section": "B"}]}
    assert Model.from_dict(old).frames["F"].modifiers == (1.0,) * 8
