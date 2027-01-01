"""Nodes that lie on a frame between its ends: connected when drawn, reported otherwise.

Independent reference: PyNite, and beam theory for the simply supported main beam.
"""
import warnings

import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.compare_pynite import pynite_results
from rafistruct.gui.document import Document

MAIN = ((0.0, 0.0, 3.0), (6.0, 0.0, 3.0))
SECONDARY = ((2.0, 4.0, 3.0), (2.0, 0.0, 3.0))        # ends on the main beam, 2 m from its end
ENDS = (MAIN[0], MAIN[1], SECONDARY[0])


def _doc(*beams):
    doc = Document()
    m = doc.model
    m.add_material(Material("S", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section("B", "S", A=8e-3, I3=2e-4, I2=1.5e-5, J=5e-7))
    m.add_load_case("Q")
    for p, q in beams:
        doc.add_frame(p, q, "B")
    return doc


def _support_and_load(doc):
    m = doc.model
    for p in ENDS:
        m.nodes[m.find_node(*p)].restraint = FIXED
    m.add_nodal_load("Q", m.find_node(*SECONDARY[1]), FZ=-100.0)
    return m.find_node(*SECONDARY[1])


@pytest.mark.parametrize("order", [(MAIN, SECONDARY), (SECONDARY, MAIN), (MAIN, SECONDARY[::-1])])
def test_drawing_order_does_not_matter(order):
    """The main beam is divided at the secondary beam whichever is drawn first; PyNite agrees."""
    doc = _doc(*order)
    assert len(doc.model.frames) == 3 and len(doc.model.nodes) == 4
    assert doc.unconnected_nodes() == []
    c = _support_and_load(doc)
    a = doc.run_analysis()
    ref = pynite_results(doc.model)["Q"]["U"][c]
    assert a.displacement("Q", c) == pytest.approx(ref, rel=1e-6, abs=1e-12)
    total = sum(a.reaction("Q", k)[:3] for k in doc.model.nodes)
    assert total == pytest.approx([0.0, 0.0, 100.0], abs=1e-7)


def test_divided_main_beam_keeps_loads_releases_and_design_data():
    """Simply supported main beam with a uniform load, divided by a beam drawn later. The secondary beam
    is a free cantilever stub without load, so M at 2 m = q a (L - a) / 2 and R = q L / 2."""
    doc = _doc(MAIN)
    m = doc.model
    f = m.frames["F1"]
    f.release_i = f.release_j = (False, False, False, False, False, True)
    m.set_frame_design("F1", l_ltb=0.5, C1=1.2)
    m.add_distributed_load("Q", "F1", "Gravity", 10.0)
    for p in MAIN:
        m.nodes[m.find_node(*p)].restraint = FIXED
    doc.add_frame(*SECONDARY, "B")
    parts = sorted((x for x in m.frames.values() if x.name.startswith("F1-")), key=lambda x: x.name)
    assert [x.name for x in parts] == ["F1-1", "F1-2"]
    assert parts[0].release_i[5] and not parts[0].release_j[5]
    assert parts[1].release_j[5] and not parts[1].release_i[5]
    # the unbraced length stays 0.5 x 6 m = 3 m on both parts
    assert m.frame_design["F1-1"].l_ltb * 2.0 == pytest.approx(3.0)
    assert m.frame_design["F1-2"].l_ltb * 4.0 == pytest.approx(3.0)
    assert m.frame_design["F1-2"].C1 == 1.2
    a = doc.run_analysis()
    assert a.frame_forces_at("Q", "F1-1", 1.0)[5] == pytest.approx(10.0 * 2.0 * 4.0 / 2.0, rel=1e-9)
    R = [a.reaction("Q", m.find_node(*p))[2] for p in MAIN]
    assert R == pytest.approx([30.0, 30.0], rel=1e-9)


def test_crossing_frames_without_a_common_node_stay_apart():
    doc = _doc(MAIN, ((3.0, -4.0, 3.0), (3.0, 4.0, 3.0)))
    assert len(doc.model.frames) == 2 and doc.unconnected_nodes() == []


def _old_file():
    """A model as saved by the interface before the fix: node C lies on MAIN, not connected."""
    m = Model("old")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section("B", "S", A=8e-3, I3=2e-4, I2=1.5e-5, J=5e-7))
    for name, p in zip("ABDC", (*ENDS, SECONDARY[1])):
        m.add_node(name, *p, restraint=(False,) * 6 if name == "C" else FIXED)
    m.add_frame("MAIN", "A", "B", "B")
    m.add_frame("SEC", "D", "C", "B")
    m.add_load_case("Q")
    m.add_nodal_load("Q", "C", FZ=-100.0)
    return m


def test_analysis_warns_and_does_not_change_the_model():
    m = _old_file()
    with pytest.warns(UserWarning, match="node 'C' on frame 'MAIN'"):
        a = Analysis(m).run()
    assert list(m.frames) == ["MAIN", "SEC"]
    assert a.reaction("Q", "D")[2] == pytest.approx(100.0)


def test_warning_shortens_a_long_list():
    m = Model("many")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section.rectangle("R", "S", 0.3, 0.2))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 13, 0, 0)
    m.add_frame("F", "A", "B", "R")
    m.add_load_case("Q")
    for k in range(1, 13):
        m.add_node(f"P{k}", k, 0, 0, restraint=FIXED)
    with pytest.warns(UserWarning, match="node 'P10' on frame 'F' and 2 more"):
        Analysis(m).run()


def test_old_file_connected_by_auto_split():
    doc = Document()
    doc.model = _old_file()
    assert doc.unconnected_nodes() == [("C", "MAIN")]
    assert doc.auto_split() == 1
    assert doc.unconnected_nodes() == []
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        a = doc.run_analysis()
    assert a.reaction("Q", "A")[2] > 0.0 and a.reaction("Q", "B")[2] > 0.0
    assert sum(a.reaction("Q", n)[2] for n in "ABD") == pytest.approx(100.0, rel=1e-9)


def test_nodes_inside_frames_positions_and_tolerance():
    m = Model("inclined")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section.rectangle("R", "S", 0.3, 0.2))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 3, 4, 12)                                 # length 13
    m.add_node("ON", 0.75, 1.0, 3.0)                          # 13 / 4 from A
    m.add_node("OFF", 0.75, 1.0, 3.001)
    m.add_node("AT_END", 3, 4, 12)                            # same place as B, not inside
    m.add_node("BEYOND", 6, 8, 24)
    m.add_frame("F", "A", "B", "R")
    [(node, frame, x)] = m.nodes_inside_frames()
    assert (node, frame) == ("ON", "F") and x == pytest.approx(3.25, rel=1e-12)
    assert {n for n, _, _ in m.nodes_inside_frames(tol=0.01)} == {"ON", "OFF"}
    assert m.nodes_inside_frames(nodes=["OFF"]) == [] == m.nodes_inside_frames(frames=[])
