"""Linear link / support elements (ROADMAP step 8.4).

The element definition (six springs, internal deformations with the shear spring distances
dj2 / dj3, default local axes) is the one of the CSI Analysis Reference Manual,
chapter "The Link/Support Element - Basic". The references below are
closed-form solutions independent of RafiStruct:

- springs in series / a node held by springs only: u = F / k (statics);
- link with a shear spring at distance dj2 from joint j and a rotational spring, fixed at
  joint i, end load P: virtual work gives u2j = P/k2 + dj2^2 P/k6, r3j = dj2 P/k6;
- symmetric two-bar truss of axial springs, vertical load P at the apex, bars at angle a
  from the horizontal: v = P / (2 k sin^2 a) (statics + compatibility);
- beam fixed at A, simply supported at B with a rotational spring k at B, uniform load w:
  slope-deflection method (Hibbeler, "Structural Analysis", 10th ed., Pearson 2018, ch. 11,
  eq. 11-8): M_AB = 2EI/L (2 th_A + th_B) - wL^2/12, M_BA = 2EI/L (2 th_B + th_A) + wL^2/12,
  th_A = 0, M_BA = -k th_B  =>  th_B = -(wL^2/12) / (4EI/L + k),  spring moment = k |th_B|.
Every model also checks equilibrium: restraint reactions + spring and grounded-link forces
= - applied load (relative error <= 1e-9).
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section
from rafistruct.analysis import AnalysisError

ALL = (True,) * 6


def _equilibrium(model, an, case):
    """Total support force + applied nodal loads (forces and moments about the origin)."""
    tot = np.zeros(6)
    for name, n in model.nodes.items():
        r = an.support_reaction(case, name)
        tot[:3] += r[:3]
        tot[3:] += r[3:] + np.cross(np.array(n.xyz), r[:3])
    load = np.zeros(6)
    for ld in model.load_cases[case].nodal:
        v = np.asarray(ld.values, float)
        xyz = np.array(model.nodes[ld.node].xyz)
        load[:3] += v[:3]
        load[3:] += v[3:] + np.cross(xyz, v[:3])
    scale = max(np.abs(load).max(), 1e-30)
    return np.abs(tot + load).max() / scale


# ---------------------------------------------------------------------------
# One-joint links (supports)
# ---------------------------------------------------------------------------
def test_one_joint_link_axes_and_stiffness():
    """A node held only by a one-joint link: default local axes 1 = +Z, 2 = +X, 3 = +Y."""
    m = Model()
    m.add_node("A", 1.0, 2.0, 3.0)
    k = (100.0, 200.0, 300.0, 400.0, 500.0, 600.0)
    m.add_link_property("ISO", ALL, k)
    m.add_link("L1", "A", None, "ISO")
    m.add_load_case("P")
    F = np.array([7.0, -11.0, 13.0, 3.0, -5.0, 2.0])
    m.add_nodal_load("P", "A", *F)
    an = Analysis(m).run()
    u = an.displacement("P", "A")
    # global X = local 2, Y = local 3, Z = local 1 (same for rotations)
    expected = np.array([F[0] / k[1], F[1] / k[2], F[2] / k[0], F[3] / k[4], F[4] / k[5], F[5] / k[3]])
    assert np.allclose(u, expected, rtol=1e-12, atol=0)
    # internal deformations (ground = i end, the joint = j end) and spring forces
    d = an.link_deformations("P", "L1")
    assert np.allclose(d, [u[2], u[0], u[1], u[5], -u[3], u[4]], rtol=1e-12, atol=0)
    f = an.link_forces("P", "L1")
    assert np.allclose(f, np.array(k) * d, rtol=1e-12, atol=0)
    # the grounded link force is part of the joint reaction
    assert np.allclose(an.support_reaction("P", "A"), -F, rtol=1e-12, atol=1e-12)
    assert an.reaction("P", "A") == pytest.approx(np.zeros(6))
    assert _equilibrium(m, an, "P") <= 1e-9


def test_one_joint_link_angle():
    """Angle 90 degrees about axis 1 (= +Z): axis 2 -> +Y, axis 3 -> -X."""
    m = Model()
    m.add_node("A", 0.0, 0.0, 0.0)
    m.add_link_property("P", (False, True, True, False, False, False), (0, 50.0, 80.0, 0, 0, 0))
    m.add_link("L", "A", None, "P", angle=90.0)
    m.nodes["A"].restraint = (False, False, True, True, True, True)
    m.add_load_case("C")
    m.add_nodal_load("C", "A", FX=8.0, FY=5.0)
    an = Analysis(m).run()
    u = an.displacement("C", "A")
    assert u[0] == pytest.approx(8.0 / 80.0, rel=1e-12)   # X carried by axis 3 (k3)
    assert u[1] == pytest.approx(5.0 / 50.0, rel=1e-12)   # Y carried by axis 2 (k2)
    f = an.link_forces("C", "L")
    assert f[1] == pytest.approx(5.0, rel=1e-12)
    assert f[2] == pytest.approx(-8.0, rel=1e-12)
    assert _equilibrium(m, an, "C") <= 1e-9


def test_inactive_dof_carries_nothing():
    m = Model()
    m.add_node("A", 0, 0, 0)
    m.add_link_property("P", (True, False, False, False, False, False), (100.0, 999.0, 0, 0, 0, 0))
    m.add_link("L", "A", None, "P")
    m.add_load_case("C")
    m.add_nodal_load("C", "A", FX=1.0)
    with pytest.raises(AnalysisError):
        Analysis(m).run()          # X is free: the ke of an inactive DOF is not used


# ---------------------------------------------------------------------------
# Two-joint links
# ---------------------------------------------------------------------------
def test_axial_link_in_series_with_bar():
    """Axial link (k) in series with an axial bar (EA/L): u = P (1/k + L/EA)."""
    E, A, L, k, P = 2.0e8, 0.01, 3.0, 5.0e4, 120.0
    m = Model()
    m.add_material(Material("S", E, 0.3))
    m.add_section(Section("BAR", "S", A=A, I2=1e-4, I3=1e-4, J=1e-4))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 1.5, 0, 0, restraint=(False, True, True, True, True, True))
    m.add_node("C", 1.5 + L, 0, 0, restraint=(False, True, True, True, True, True))
    m.add_link_property("AX", (True, False, False, False, False, False), (k, 0, 0, 0, 0, 0))
    m.add_link("L1", "A", "B", "AX")
    m.add_frame("F", "B", "C", "BAR")
    m.add_load_case("C")
    m.add_nodal_load("C", "C", FX=P)
    an = Analysis(m).run()
    assert an.displacement("C", "C")[0] == pytest.approx(P * (1 / k + L / (E * A)), rel=1e-12)
    assert an.link_forces("C", "L1")[0] == pytest.approx(P, rel=1e-12)       # tension positive
    assert an.link_deformations("C", "L1")[0] == pytest.approx(P / k, rel=1e-12)
    assert _equilibrium(m, an, "C") <= 1e-9


@pytest.mark.parametrize("dj2", [0.0, 0.7, 2.0])
def test_shear_spring_position_dj2(dj2):
    """Cantilever link of length 2 along X, fixed at i, load P along local 2 (= +Z) at j:
    u2j = P/k2 + dj2^2 P / k6, r3j = dj2 P / k6 (virtual work)."""
    L, k2, k6, P = 2.0, 3.0e3, 4.0e3, 10.0
    m = Model()
    m.add_node("I", 0, 0, 0, restraint=FIXED)
    m.add_node("J", L, 0, 0, restraint=(True, True, False, True, False, True))
    m.add_link_property("SH", (False, True, False, False, False, True),
                        (0, k2, 0, 0, 0, k6), dj2=dj2)
    m.add_link("L", "I", "J", "SH")
    m.add_load_case("C")
    m.add_nodal_load("C", "J", FZ=P)
    an = Analysis(m).run()
    u = an.displacement("C", "J")
    # local axes of a horizontal member along +X: 1 = +X, 2 = +Z, 3 = -Y, so r3 = -RY
    assert u[2] == pytest.approx(P / k2 + dj2 ** 2 * P / k6, rel=1e-12)
    assert -u[4] == pytest.approx(dj2 * P / k6, rel=1e-12, abs=1e-15)
    f = an.link_forces("C", "L")
    assert f[1] == pytest.approx(P, rel=1e-12)
    assert f[5] == pytest.approx(dj2 * P, rel=1e-12, abs=1e-12)
    assert _equilibrium(m, an, "C") <= 1e-9


def test_shear_spring_position_dj3():
    """Same with the U3 spring: link along X with angle 90 (axis 2 -> -Y, axis 3 -> -Z),
    load P along +Z = -local 3: |u3j| = P/k3 + dj3^2 P / k5, V3 = -P."""
    L, k3, k5, P, dj3 = 2.0, 2.0e3, 5.0e3, 7.0, 1.3
    m = Model()
    m.add_node("I", 0, 0, 0, restraint=FIXED)
    m.add_node("J", L, 0, 0, restraint=(True, True, False, True, False, True))
    m.add_link_property("SH", (False, False, True, False, True, False),
                        (0, 0, k3, 0, k5, 0), dj3=dj3)
    m.add_link("L", "I", "J", "SH", angle=90.0)
    m.add_load_case("C")
    m.add_nodal_load("C", "J", FZ=P)
    an = Analysis(m).run()
    assert an.displacement("C", "J")[2] == pytest.approx(P / k3 + dj3 ** 2 * P / k5, rel=1e-12)
    assert an.link_forces("C", "L")[2] == pytest.approx(-P, rel=1e-12)
    assert _equilibrium(m, an, "C") <= 1e-9


def test_rigid_body_motion_gives_no_force():
    """A link with all springs active, moved as a rigid body (inclined, angle 30): zero forces."""
    m = Model()
    m.add_node("I", 0.3, -0.2, 0.1)
    m.add_node("J", 2.1, 1.4, 1.9)
    m.add_link_property("P", ALL, (1e3, 2e3, 3e3, 4e3, 5e3, 6e3), dj2=0.4, dj3=1.1)
    m.add_link("L", "I", "J", "P", angle=30.0)
    an = Analysis(m)
    an._build_elements()
    el = an.link_elements["L"]
    t = np.array([0.01, -0.02, 0.03])
    w = np.array([0.002, -0.001, 0.003])
    d = []
    for nn in ("I", "J"):
        x = np.array(m.nodes[nn].xyz)
        d.extend(list(t + np.cross(w, x)) + list(w))
    assert np.abs(el.forces(np.array(d))).max() < 1e-9
    assert np.abs(el.K_global @ np.array(d)).max() < 1e-9


def test_two_bar_truss_of_links():
    """Symmetric two-bar truss of axial links: v = P / (2 k sin^2 a)."""
    k, P, span, h = 4.0e4, 30.0, 6.0, 2.0
    a = math.atan2(h, span / 2)
    m = Model()
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", span, 0, 0, restraint=FIXED)
    m.add_node("C", span / 2, 0, h, restraint=(False, True, False, True, True, True))
    m.add_link_property("AX", (True, False, False, False, False, False), (k, 0, 0, 0, 0, 0))
    m.add_link("L1", "A", "C", "AX")
    m.add_link("L2", "B", "C", "AX")
    m.add_load_case("C")
    m.add_nodal_load("C", "C", FZ=-P)
    an = Analysis(m).run()
    assert an.displacement("C", "C")[2] == pytest.approx(-P / (2 * k * math.sin(a) ** 2), rel=1e-12)
    # each bar in compression P / (2 sin a)
    assert an.link_forces("C", "L1")[0] == pytest.approx(-P / (2 * math.sin(a)), rel=1e-12)
    assert _equilibrium(m, an, "C") <= 1e-9


@pytest.mark.parametrize("k", [0.0, 2.0e3, 3.0e4, 1.0e9])
def test_semi_rigid_beam_end(k):
    """Beam fixed at A, pinned at B through a zero-length rotational link (k): the moment in
    the link is k (wL^2/12) / (4EI/L + k) (slope-deflection)."""
    E, I, L, w = 3.0e7, 2.0e-3, 6.0, 12.0
    m = Model()
    m.add_material(Material("C", E, 0.2))
    m.add_section(Section("B", "C", A=0.2, I2=1e-3, I3=I, J=1e-3))   # no shear deformation
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0, restraint=(True, True, True, True, False, True))
    m.add_node("S", L, 0, 0, restraint=FIXED)                         # support side of the link
    m.add_frame("F", "A", "B", "B")
    # zero-length link: axis 1 = Z, 2 = X, 3 = Y; beam bending about global Y = link R3
    m.add_link_property("ROT", (False, False, False, False, False, True), (0, 0, 0, 0, 0, k))
    m.add_link("L", "S", "B", "ROT")
    m.add_load_case("W")
    m.add_distributed_load("W", "F", "Gravity", w)
    an = Analysis(m).run()
    M_link = k * (w * L ** 2 / 12) / (4 * E * I / L + k)
    assert abs(an.link_forces("W", "L")[5]) == pytest.approx(M_link, rel=1e-10, abs=1e-12)
    # beam end moment at B equals the link moment
    assert abs(an.frame_forces_at("W", "F", 1.0)[5]) == pytest.approx(M_link, rel=1e-10, abs=1e-9)
    tot = np.zeros(3)
    for nn in m.nodes:
        tot += an.support_reaction("W", nn)[:3]
    assert tot[2] == pytest.approx(w * L, rel=1e-12)


# ---------------------------------------------------------------------------
# Combinations, JSON, input errors
# ---------------------------------------------------------------------------
def test_combinations_and_envelope():
    m = Model()
    m.add_node("A", 0, 0, 0)
    m.add_link_property("P", ALL, (10.0, 20.0, 30.0, 40.0, 50.0, 60.0))
    m.add_link("L", "A", None, "P")
    m.add_load_case("C1")
    m.add_load_case("C2")
    m.add_nodal_load("C1", "A", FZ=5.0)
    m.add_nodal_load("C2", "A", FZ=-3.0)
    m.add_combination("LIN", {"C1": 2.0, "C2": 1.0})
    m.add_combination("ENV", {"C1": 1.0, "C2": 1.0}, kind="envelope")
    an = Analysis(m).run()
    assert an.link_forces("LIN", "L")[0] == pytest.approx(7.0, rel=1e-12)
    mx, mn = an.link_forces("ENV", "L")
    assert mx[0] == pytest.approx(5.0, rel=1e-12) and mn[0] == pytest.approx(-3.0, rel=1e-12)
    mx, mn = an.support_reaction("ENV", "A")
    assert mx[2] == pytest.approx(3.0, rel=1e-12) and mn[2] == pytest.approx(-5.0, rel=1e-12)


def test_json_round_trip_and_old_files(tmp_path):
    m = Model()
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 1, 0, 0)
    m.add_link_property("P", (True, True, False, False, False, True), (1.0, 2.0, 0, 0, 0, 3.0),
                        ce=(0.1, 0, 0, 0, 0, 0), dj2=0.25)
    m.add_link("L1", "A", "B", "P", angle=15.0)
    m.add_link("L2", "B", None, "P")
    path = tmp_path / "m.json"
    m.save(str(path))
    m2 = Model.load(str(path))
    assert m2.to_dict() == m.to_dict()
    assert m2.links["L2"].node_j is None
    d = m.to_dict()
    del d["links"], d["link_properties"]          # file from an older version
    old = Model.from_dict(d)
    assert old.links == {} and old.link_properties == {}


def test_input_errors():
    m = Model()
    m.add_node("A", 0, 0, 0)
    with pytest.raises(ValueError, match="'P'.*U2"):
        m.add_link_property("P", ALL, (1, -2, 3, 4, 5, 6))
    with pytest.raises(ValueError, match="fixed"):
        m.add_link_property("P", ALL, (1,) * 6, fixed=(True, False, False, False, False, False))
    with pytest.raises(ValueError, match="kind"):
        m.add_link_property("P", ALL, (1,) * 6, kind="damper")
    with pytest.raises(ValueError, match="6 values"):
        m.add_link_property("P", ALL[:5], (1,) * 5)
    with pytest.raises(ValueError, match="dj2"):
        m.add_link_property("P", ALL, (1,) * 6, dj2=-1.0)
    m.add_link_property("P", ALL, (1,) * 6)
    with pytest.raises(KeyError, match="'L'.*'X'"):
        m.add_link("L", "A", "X", "P")
    with pytest.raises(KeyError, match="link property 'Q'"):
        m.add_link("L", "A", None, "Q")
    with pytest.raises(ValueError, match="same node"):
        m.add_link("L", "A", "A", "P")


@pytest.mark.parametrize("name", ["LK1", "LK2"])
def test_link_models_equilibrium(name):
    """The models of step 8.4 are stable and in equilibrium: total support
    force (restraints + grounded links) = total gravity, nodal and frame load."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verification"))
    from models import MODELS
    m = MODELS[name]()
    an = Analysis(m).run()
    for case, lc in m.load_cases.items():
        load = np.zeros(3)
        for f in m.frames.values():
            s = m.sections[f.section]
            L = an.elements[f.name].L
            load[2] -= lc.self_weight * m.materials[s.material].weight * s.A * L
        for ld in lc.distributed:
            assert ld.direction == "Gravity" and (ld.start, ld.end) == (0.0, 1.0)
            load[2] -= ld.value * an.elements[ld.frame].L
        for ld in lc.point:
            assert ld.direction == "Gravity"
            load[2] -= ld.value
        for ld in lc.nodal:
            load += np.asarray(ld.values[:3], float)
        tot = sum(an.support_reaction(case, nn)[:3] for nn in m.nodes)
        assert np.abs(tot + load).max() <= 1e-9 * np.abs(load).max()
