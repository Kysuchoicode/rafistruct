"""Sections that vary along the frame in the interface logic (ROADMAP 13.16)."""
import copy

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import editing, geometry, results, selecting, units
from rafistruct.gui.document import Document
from rafistruct.nonprismatic import Segment


def _doc():
    m = Model("taper", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3))
    m.add_section(Section.i_shape("I600", "S", 0.6, 0.2, 0.012, 0.008))
    m.add_section(Section.i_shape("I300", "S", 0.3, 0.2, 0.012, 0.008))
    m.add_nonprismatic("V", [Segment("I600", "I300", 2.0, False, ei33=2), Segment("I300", "I300"), Segment("I300", "I600", 2.0, ei33=3)])
    m.add_node("A", 0, 0, 0, FIXED)
    m.add_node("B", 7, 0, 1)
    m.add_frame("F", "A", "B", "V")
    m.add_load_case("Q", self_weight=1.0)
    m.add_distributed_load("Q", "F", "Gravity", 5.0)
    m.add_nodal_load("Q", "B", FY=2, FZ=-10, MX=1)
    return Document(m)


@pytest.mark.parametrize("n", [2, 10])
def test_a_divided_frame_keeps_its_shape(n):
    """The parts together give the displacements and reactions of the frame before it was divided."""
    doc = _doc()
    a = Analysis(copy.deepcopy(doc.model)).run()
    with doc.edit():
        parts = doc.divide_frame("F", n)
    assert len(parts) == n
    b = Analysis(doc.model).run()
    assert np.allclose(b.displacement("Q", "B"), a.displacement("Q", "B"), rtol=1e-9, atol=1e-13)
    assert np.allclose(b.base_reaction("Q"), a.base_reaction("Q"), rtol=1e-9, atol=1e-9)
    if n == 10:          # the part inside the uniform segment gets the uniform section
        assert "I300" in [doc.model.frames[p].section for p in parts]
    with doc.edit():
        joined, reasons = editing.join_frames(doc, parts[:2])
    assert not joined and "section" in reasons[0]


def test_rename_use_and_units():
    doc = _doc()
    with doc.edit():
        doc.rename_section("I300", "SMALL")
        doc.rename_section("V", "RAFTER")
    s = doc.model.nonprismatic["RAFTER"]
    assert s.name == "RAFTER" and s.used() == ["I600", "SMALL"] and doc.model.frames["F"].section == "RAFTER"
    assert doc.varying_users("SMALL") == ["RAFTER"] and doc.section_users("RAFTER") == 1
    assert ("frame", "F") in selecting.find(doc.model, [("frame_section", "RAFTER")]) & selecting.find(doc.model, [("material", "S")])
    assert len(results.t_nonprismatic(doc)[1]) == 3
    with doc.edit():
        units.convert(doc, ("N-mm", "C"))
    assert [x.length for x in doc.model.nonprismatic["RAFTER"].segments] == [2000.0, 1.0, 2.0]


def test_solids():
    """The volume of the drawn solids: the flanges are uniform, the web follows the depth."""
    doc = _doc()
    P = [np.array(doc.model.nodes[n].xyz) for n in "AB"]
    made = geometry.frame_solids(doc.model, "F", *P)
    assert len(made) == 3
    L = 50 ** 0.5
    rest = L - 2.0
    want = 2 * (0.007008 + 0.009408) / 2 + rest / 3 * 0.007008 + rest * 2 / 3 * (0.007008 + 0.009408) / 2
    def area(ring):
        return np.linalg.norm(sum(np.cross(p, q) for p, q in zip(ring, np.roll(ring, -1, axis=0)))) / 2

    vol = 0.0
    axis = (P[1] - P[0]) / L
    for pts, _ in made:             # prismatoids
        a, b = np.split(pts, 2)
        vol += (b[0] - a[0]) @ axis / 6 * (area(a) + 4 * area((a + b) / 2) + area(b))
    assert vol == pytest.approx(want, rel=1e-9)


def test_deflected_shape_between_the_nodes():
    """Against the same frame divided into 8."""
    doc = _doc()
    doc.run_analysis()
    x, d = results.frame_deflection(doc, "Q", "F", 81)
    fine = _doc()
    with fine.edit():
        parts = fine.divide_frame("F", 8)
    fine.run_analysis()
    L = 50 ** 0.5
    for k, p in enumerate(parts[:-1], 1):
        want = fine.analysis.displacement("Q", fine.model.frames[p].node_j)[:3]
        got = [np.interp(L * k / 8, x, d[:, c]) for c in range(3)]
        assert np.allclose(got, want, atol=0.02 * np.abs(d).max())
