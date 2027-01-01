"""Joint patterns in the interface (ROADMAP 13.18): the load stays the same when the model is divided, copied or converted.

References: statics (the total load is the integral of the pressure) and the same wall entered in one step.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import editing as ED
from rafistruct.gui import transform as TR
from rafistruct.gui import units as GU
from rafistruct.gui.document import Document

H, B, Q = 3.0, 4.0, 10.0


def _wall(face="bottom"):
    """A wall in the plane XZ (axis 3 along -Y) under water up to its top."""
    m = Model("wall", units="kN-m")
    m.add_material(Material("C", 3.0e7, 0.2, 25.0))
    m.add_shell_section("W", "C", 0.3)
    m.add_section(Section.rectangle("F", "C", 0.3, 0.3))
    m.add_load_case("WATER")
    m.add_joint_pattern("P")
    doc = Document(m)
    with doc.edit():
        s = doc.add_shell([(0, 0, 0), (B, 0, 0), (B, 0, H), (0, 0, H)], "W")[0]
        assert doc.set_pattern("P", m.nodes, 0, 0, -Q, Q * H, "no_negative") == []
        m.add_shell_pressure("WATER", s, face, 1.0, "P")
    return doc, s


def _run(m):
    for n in m.nodes.values():
        if n.z == 0:
            n.restraint = FIXED
    return Analysis(m).run()


def _total(m):
    return _run(m).base_reaction("WATER")


def test_mesh_keeps_the_load():
    """Total g H^2 B / 2 along -Y, at H / 3 above the base."""
    doc, s = _wall()
    with doc.edit():
        new = doc.mesh_shell(s, 5, 6)
        doc.mesh_shell(new[7], 2, 2)
    m = doc.model
    assert len(m.load_cases["WATER"].shell_pressure) == 33
    for n in m.nodes.values():
        assert np.isclose(n.patterns["P"], Q * (H - n.z), rtol=1e-12, atol=1e-12)
    total = Q * H ** 2 / 2 * B
    # the four small shells hang on nodes in the middle of edges, so the loads are added by hand, without an analysis
    F = 0.0
    for l in m.load_cases["WATER"].shell_pressure:
        X = np.array([m.nodes[n].xyz for n in m.shells[l.shell].nodes])
        F += np.linalg.norm(np.cross(X[2] - X[0], X[3] - X[1])) / 2 * np.mean(m.pattern_values("P", m.shells[l.shell].nodes))
    assert np.isclose(F, total, rtol=1e-12)
    doc, s = _wall()
    with doc.edit():
        doc.mesh_shell(s, 5, 6)
    R = _total(doc.model)
    assert np.allclose(R[:3], (0, total, 0), rtol=0, atol=1e-9 * total)
    assert np.isclose(abs(R[3]), total * H / 3, rtol=1e-9)


def test_divided_frame_takes_the_value_between():
    doc = _wall()[0]
    m = doc.model
    with doc.edit():
        f = doc.add_frame((0, 0, 0), (0, 0, H), "F")
        doc.divide_frame(f, 3)
    assert np.isclose(m.nodes[m.find_node(0, 0, 1.0)].patterns["P"], Q * (H - 1.0))
    # a value that was given stays, also when it is 0
    doc = _wall()[0]
    m = doc.model
    with doc.edit():
        n = m.add_node("mid", 0, 0, 1.0)
        m.set_pattern_value("P", "mid", 0.0)
        doc.add_frame((0, 0, 0), (0, 0, H), "F")
    assert n.patterns["P"] == 0.0 and m.nodes["mid"].patterns["P"] == 0.0


def test_surface_that_crosses_shells_is_reported():
    doc, s = _wall()
    m = doc.model
    with doc.edit():
        doc.mesh_shell(s, 2, 3)          # lines at 0, 1, 2, 3
        assert doc.set_pattern("P", m.nodes, 0, 0, -Q, Q * 2.0, "no_negative") == []
        crossed = doc.set_pattern("P", m.nodes, 0, 0, -Q, Q * 1.5, "no_negative")
    assert len(crossed) == 2
    assert all({m.nodes[n].z for n in m.shells[x].nodes} == {1.0, 2.0} for x in crossed)


@pytest.mark.parametrize("face", ["top", "bottom"])
@pytest.mark.parametrize("motion", [TR.Motion.translation(0, 10, 0), TR.Motion.rotation(30, 20, 0), TR.Motion.mirror("Y", 5.0),
                                    TR.Motion.mirror("X", 10.0)])
def test_copies(face, motion):
    """The laws of mechanics do not depend on the axes: the displacements of the copy are the turned or mirrored ones."""
    doc, s = _wall(face)
    m = doc.model
    with doc.edit():
        old = doc.mesh_shell(s, 2, 2)
        nodes = {n: m.nodes[n].xyz for x in old for n in m.shells[x].nodes}
        TR.replicate(doc, {("shell", x) for x in old}, [motion])
    assert len(m.shells) == len(m.load_cases["WATER"].shell_pressure) == 8
    an = _run(m)
    for n, x in nodes.items():
        u = an.displacement("WATER", n)
        v = an.displacement("WATER", m.find_node(*motion.point(x)))
        assert np.allclose(v, motion.Q6 @ u, rtol=0, atol=1e-9 * 1e-3)


def test_units():
    doc, s = _wall()
    with doc.edit():
        doc.mesh_shell(s, 2, 2)
    R = _total(doc.model)
    with doc.edit():
        GU.convert(doc, ("N-mm", "C"))
    assert np.isclose(doc.model.load_cases["WATER"].shell_pressure[0].value, 1e-3)
    assert np.allclose(_total(doc.model)[:3], 1e3 * R[:3], rtol=1e-9, atol=1e-6 * np.abs(R).max())


def test_merging_nodes_with_different_values_is_refused():
    doc = _wall()[0]
    m = doc.model
    with doc.edit():
        a = m.find_node(0, 0, 0)
        m.add_node("x", 0, 0, 0)
        m.set_pattern_value("P", "x", 1.0)
    with pytest.raises(ValueError, match="different values of the joint pattern 'P'"):
        TR._merge(doc, "x", a)


# --- temperature by a pattern ------------------------------------------------------------------------------------
def _beam():
    """Cantilever along X, 6 m, temperature growing with X."""
    m = Model("beam", units="kN-m")
    m.add_material(Material("C", 3.0e7, 0.2, 25.0, alpha=1e-5))
    m.add_section(Section.rectangle("F", "C", 0.3, 0.5))
    m.add_node("I", 0, 0, 0, restraint=FIXED)
    m.add_node("J", 6, 0, 0)
    m.add_frame("B", "I", "J", "F")
    m.add_load_case("T")
    m.add_joint_pattern("P")
    m.set_pattern_values("P", m.nodes, a=2.0, d=1.0)
    m.add_frame_temperature("T", "B", 10.0, 30.0, -20.0, "P")
    return Document(m)


def _tip(m):
    return Analysis(m).run().displacement("T", m.find_node(6, 0, 0))


def test_temperature_of_a_divided_frame():
    doc = _beam()
    want = _tip(doc.model)
    with doc.edit():
        doc.divide_frame("B", 4)
    m = doc.model
    assert len(m.frames) == len(m.load_cases["T"].frame_temperature) == 4
    assert np.allclose(_tip(m), want, rtol=1e-10, atol=1e-15)


def test_joining_that_would_change_the_temperature_is_refused():
    doc = _beam()
    with doc.edit():
        doc.divide_frame("B", 2)
        assert "has a joint pattern value" in ED.join_frames(doc, doc.model.frames)[1][0]
        doc.model.clear_pattern_values("P", [doc.model.find_node(3, 0, 0)])     # now 0 there, 1 and 13 at the ends
        assert "not linear over both frames" in ED.join_frames(doc, doc.model.frames)[1][0]
    assert len(doc.model.frames) == 2


def test_temperature_of_a_meshed_and_a_copied_shell():
    doc, s = _wall()
    m = doc.model
    m.materials["C"].alpha = 1e-5
    m.add_load_case("T")
    m.add_shell_temperature("T", s, 2.0, 1.0, "P")
    with doc.edit():
        new = doc.mesh_shell(s, 2, 3)
        TR.replicate(doc, {("shell", x) for x in new}, [TR.Motion.mirror("Y", 5.0)])
    assert len(m.load_cases["T"].shell_temperature) == 12
    a = _run(m)
    for n in [x for x in m.nodes.values() if x.y == 0.0]:
        u, v = a.displacement("T", n.name), a.displacement("T", m.find_node(n.x, 10.0, n.z))
        assert np.allclose(v, TR.Motion.mirror("Y", 5.0).Q6 @ u, rtol=0, atol=1e-13)


def test_temperature_units():
    doc = _beam()
    want = _tip(doc.model)
    with doc.edit():
        GU.convert(doc, ("kip-in", "F"))
    l = doc.model.load_cases["T"].frame_temperature[0]
    assert l.pattern == "P" and np.isclose(l.uniform, 18.0) and doc.model.nodes["J"].patterns["P"] == 13.0
    tip = Analysis(doc.model).run().displacement("T", "J")
    assert np.allclose(tip[:3] * 0.0254, want[:3], rtol=1e-9, atol=1e-14)
