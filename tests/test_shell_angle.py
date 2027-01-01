"""Local axis angle of shells and loads along their axes 1, 2 (ROADMAP 16.12).

References, independent of RafiStruct:
- axes: written down by hand from the rule of the guide (axes 1 and 2 turn about axis 3, counterclockwise when axis 3 points to you);
- [1] uniform force n per width along X, seen from axes turned by t: 11 = n cos2 t, 22 = n sin2 t, 12 = -n sin t cos t; the shear
  force v along X: 13 = v cos t, 23 = -v sin t (transformation of a plane tensor and of a vector);
- [2] strip in tension: u = N L / (E t f);
- statics: total reaction = - total load, relative error <= 1e-9.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model
from rafistruct.gui import assigns, transform as TR
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table
from rafistruct.shell import shell_local_axes

E, T, L = 3.0e7, 0.2, 3.0
KINDS = pytest.mark.parametrize("kind", ["thin", "thick"])


def _strip(kind, angle, mods=None):
    """Strip along X, 3 x 1 m, fixed at x = 0, without lateral contraction (nu = 0)."""
    m = Model()
    m.add_material(Material("C", E, 0.0, 25.0))
    m.add_shell_section("S", "C", T, kind)
    m.mesh_quad("P", [(0, 0, 0), (L, 0, 0), (L, 1, 0), (0, 1, 0)], 3, 1, "S")
    for s in m.shells:
        m.set_shell_angle(s, angle)
        if mods:
            m.set_shell_modifiers(s, mods)
    for nd in m.nodes.values():
        if nd.x == 0:
            nd.restraint = FIXED
    m.add_load_case("Q")
    return m, [n.name for n in m.nodes.values() if n.x == L]


def _balanced(a, case="Q"):
    load, reaction = a.total_load(case), a.base_reaction(case)[:3]
    assert np.abs(load).max() > 0 and np.abs(load + reaction).max() <= 1e-9 * np.abs(load).max()


@pytest.mark.parametrize("corners, angle, e1, e2, e3", [
    ([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 90, (0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    ([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], -90, (0, -1, 0), (1, 0, 0), (0, 0, 1)),
    ([(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], 90, (0, 1, 0), (1, 0, 0), (0, 0, -1)),            # axis 3 down
    ([(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], 90, (0, 0, 1), (-1, 0, 0), (0, -1, 0)),            # wall
    ([(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], 30, (math.sqrt(0.75), 0, 0.5), (-0.5, 0, math.sqrt(0.75)), (0, -1, 0)),
])
def test_axes(corners, angle, e1, e2, e3):
    assert np.allclose(shell_local_axes(np.array(corners, float), angle), [e1, e2, e3], atol=1e-14)


@KINDS
@pytest.mark.parametrize("angle", [0.0, 30.0, -90.0, 135.0])
def test_forces_follow_the_angle(kind, angle):
    """Tension 120 kN/m, moment 40 kNm/m or shear 25 kN/m along X [1]."""
    n, mb, v = 120.0, 40.0, 25.0
    m, end = _strip(kind, angle)
    m.add_load_case("M")
    m.add_load_case("V")
    for x in end:
        m.add_nodal_load("Q", x, FX=n / 2)
        m.add_nodal_load("M", x, MY=mb / 2)
        m.add_nodal_load("V", x, FZ=-v / 2)
    a = Analysis(m).run()
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    tensor = np.array([c * c, s * s, -s * c])
    for sh in m.shells:
        f = a.shell_forces("Q", sh)
        assert np.allclose([f[k] for k in ("F11", "F22", "F12")], n * tensor, atol=1e-7 * n)
        # MY > 0 pulls the top face, which is a negative M11 (S11 = F11 / t - 12 M11 z / t^3)
        f = a.shell_forces("M", sh)
        assert np.allclose([f[k] for k in ("M11", "M22", "M12")], -mb * tensor, atol=1e-7 * mb)
        f = a.shell_forces("V", sh)
        assert np.allclose([f["V13"], f["V23"]], [-v * c, v * s], atol=1e-6 * v)
    assert a.displacement("Q", end[0])[0] == pytest.approx(n * L / (E * T), rel=1e-9)
    assert a.base_reaction("M")[4] == pytest.approx(-mb, rel=1e-9)
    _balanced(a, "Q")
    _balanced(a, "V")


@KINDS
def test_modifiers_work_along_the_turned_axes(kind):
    """At 90 degrees axis 2 lies along the strip: f22 counts, f11 does not [2]."""
    m, end = _strip(kind, 90.0, (0.01, 0.4, 1, 1, 1, 1, 1, 1, 1, 1))
    for x in end:
        m.add_nodal_load("Q", x, FX=50.0)
    a = Analysis(m).run()
    assert a.displacement("Q", end[0])[0] == pytest.approx(100.0 * L / (E * T * 0.4), rel=1e-9)
    _balanced(a)


@KINDS
@pytest.mark.parametrize("direction, angle, unit", [("1", 0, (1, 0, 0)), ("2", 0, (0, 1, 0)), ("1", 30, (math.sqrt(0.75), 0.5, 0)),
                                                    ("2", 30, (-0.5, math.sqrt(0.75), 0)), ("3", 30, (0, 0, 1))])
def test_loads_along_the_local_axes(kind, direction, angle, unit):
    m, _ = _strip(kind, angle)
    for s in m.shells:
        m.add_shell_load("Q", s, direction, 7.0)
    a = Analysis(m).run()
    assert np.allclose(a.total_load("Q"), 7.0 * L * np.array(unit), rtol=1e-12, atol=1e-12)
    _balanced(a)


def test_file_and_errors():
    m, _ = _strip("thin", 0.0)
    s, other = list(m.shells)[:2]
    m.set_shell_angle(s, -90)
    d = m.to_dict()
    assert Model.from_dict(d).shells[s].angle == -90.0
    for x in d["shells"]:
        x.pop("angle")                                          # a file of an older version
    assert Model.from_dict(d).shells[s].angle == 0.0
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError, match=other):
            m.set_shell_angle(other, bad)
    with pytest.raises(KeyError, match="nothing"):
        m.set_shell_angle("nothing", 10)


def _doc(angle):
    """A shell 2 x 1 m in an inclined plane, held at its lower edge, with loads along all local axes."""
    m = Model("shell", units="kN-m")
    m.add_material(Material("C", E, 0.2, 25.0))
    m.add_shell_section("S", "C", T, "thin")
    m.add_load_case("Q")
    doc = Document(m)
    with doc.edit():
        (s,) = doc.add_shell([(5, 0, 0), (7, 0, 0), (7, 1, 1), (5, 1, 1)], "S")
    m = doc.model
    m.set_shell_angle(s, angle)
    m.set_shell_modifiers(s, (0.9, 0.4, 0.5, 0.2, 0.7, 0.3, 1, 1, 1, 1))
    for n in m.shells[s].nodes[:2]:
        m.nodes[n].restraint = FIXED
    for d, q in (("1", 3.0), ("2", 5.0), ("3", -4.0)):
        m.add_shell_load("Q", s, d, q)
    return doc, s


MIRROR = TR.Motion(np.diag([-1.0, 1.0, 1.0]), np.zeros(3))


@pytest.mark.parametrize("motion", [TR.Motion.rotation(90.0), TR.Motion.rotation(35.0), MIRROR])
def test_a_turned_or_mirrored_copy_acts_like_the_original(motion):
    """Statics of the copy: its displacements are the turned (mirrored) displacements of the original."""
    doc, s = _doc(20.0)
    with doc.edit():
        rep = TR.replicate(doc, {("shell", s)}, [motion])
    m = doc.model
    (c,) = [n for k, n in rep.objects if k == "shell"]
    for n in m.shells[c].nodes:                                 # the supports are not the matter here
        if m.nodes[n].z == 0:
            m.nodes[n].restraint = FIXED
    a = Analysis(m).run()
    _balanced(a)
    for n in m.shells[s].nodes:
        p = m.find_node(*(motion.Q @ np.array(m.nodes[n].xyz) + motion.t))
        u, v = a.displacement("Q", n), a.displacement("Q", p)
        assert np.allclose(v, motion.Q6 @ u, atol=1e-9 * max(np.abs(a.displacement("Q", x)).max() for x in m.nodes))


def test_mesh_copied_assignments_and_table_keep_the_angle():
    doc, s = _doc(-90.0)
    with doc.edit():
        (t,) = doc.add_shell([(10, 0, 0), (12, 0, 0), (12, 1, 1), (10, 1, 1)], "S")
        clip = assigns.AssignClipboard()
        clip.copy(doc, {("shell", s)})
        clip.paste(doc, {("shell", t)}, {"shell": {"angle"}})
        assert doc.model.shells[t].angle == -90.0
        new = doc.mesh_shell(s, 2, 1)
        assert [doc.model.shells[x].angle for x in new] == [-90.0, -90.0]
    head, rows = build_table(doc, "Shells (slabs, walls)")
    assert head[-1] == "Angle" and [r[-1] for r in rows] == [-90.0] * 3
