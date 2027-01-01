"""Rigid floors, end offsets, shell modifiers and new areas follow the edits of the interface (ROADMAP 13.2).

References: a model turned by 90 degrees must give the turned displacements (the laws of mechanics do not depend on the
axes); a mesh or a divided beam must give the same reactions as the entered model; counts and positions by geometry.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.floor import add_slab_loads, panels
from rafistruct.gui import transform as TR
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table, frame_deflection, frame_diagram, input_tables

H = 3.0


def _doc():
    m = Model("floor")
    m.add_material(Material("C", 3e7, 0.2, 25.0))
    m.add_section(Section.rectangle("COL", "C", 0.4, 0.4))
    m.add_section(Section.rectangle("BM", "C", 0.6, 0.3))
    m.add_shell_section("SL", "C", 0.2, "thin")
    m.add_load_case("Q")
    doc = Document(m)
    P = [(0, 0), (6, 0), (6, 5), (0, 5)]
    with doc.edit():
        for x, y in P:
            doc.add_frame((x, y, 0), (x, y, H), "COL")
            m.nodes[m.find_node(x, y, 0)].restraint = FIXED
        for a, b in zip(P, P[1:] + P[:1]):
            doc.add_frame((*a, H), (*b, H), "BM")
    return doc


def _at(doc, x, y, z=H):
    n = doc.model.find_node(x, y, z)
    assert n is not None
    return n


def _beam(doc, a, b):
    return next(n for n, f in doc.model.frames.items() if {f.node_i, f.node_j} == {_at(doc, *a), _at(doc, *b)})


def test_floor_by_elevation_follows_divided_beams_meshes_and_deleted_nodes():
    doc = _doc()
    with doc.edit():
        text = doc.assign_diaphragms_by_elevation()
    m = doc.model
    assert "1 rigid floor: DIAPH1 (Z = 3, 4 nodes)" in text
    with doc.edit():
        doc.divide_frame(_beam(doc, (0, 0), (6, 0)), 3)
        doc.add_shell([(0, 0, H), (6, 0, H), (6, 5, H), (0, 5, H)], "SL", 3, 2)
    assert set(m.diaphragms["DIAPH1"].nodes) == {n.name for n in m.nodes.values() if n.z == H}
    assert len(m.diaphragms["DIAPH1"].nodes) == 12
    with doc.edit():
        doc.delete({("node", _at(doc, 2, 0))})
    assert len(m.diaphragms["DIAPH1"].nodes) == 11 and Analysis(m)
    doc.undo()
    assert len(doc.model.diaphragms["DIAPH1"].nodes) == 12
    with doc.edit():
        doc.assign_diaphragm([_at(doc, 0, 0), _at(doc, 6, 0)], "STRIP")
        assert len(doc.model.diaphragms["DIAPH1"].nodes) == 10
        doc.leave_floors([_at(doc, 0, 0)])
    assert list(doc.model.diaphragms) == ["DIAPH1"]
    assert "Rigid floors" in input_tables(doc) and len(build_table(doc, "Rigid floors")[1]) == 10
    with pytest.raises(ValueError, match="same elevation"):
        with doc.edit():
            doc.assign_diaphragm([_at(doc, 0, 0), _at(doc, 0, 0, 0)], "BAD")


def test_copied_storey_gets_its_own_floor_and_a_copied_bay_joins():
    doc = _doc()
    with doc.edit():
        doc.assign_diaphragms_by_elevation()
        TR.replicate(doc, {("frame", f) for f in doc.model.frames}, TR.linear(0, 0, H, 2))
    m = doc.model
    assert sorted((d.name, len(d.nodes), m.nodes[d.nodes[0]].z) for d in m.diaphragms.values()) == [
        ("DIAPH1", 4, H), ("DIAPH2", 4, 2 * H), ("DIAPH3", 4, 3 * H)]
    with doc.edit():
        TR.replicate(doc, {("frame", _beam(doc, (0, 0), (6, 0)))}, TR.linear(6, 0, 0, 1))
    assert m.diaphragm_of(_at(doc, 12, 0)) == "DIAPH1"
    top, mid = _at(doc, 0, 0, 3 * H), _at(doc, 0, 0, 2 * H)
    with pytest.raises(ValueError, match="different rigid floors"):
        with doc.edit():
            TR.move_nodes(doc, {top: doc.model.nodes[mid].xyz})


def test_end_offsets_follow_division_and_refuse_impossible_edits():
    doc = _doc()
    b = _beam(doc, (0, 0), (6, 0))
    with doc.edit():
        text = doc.set_end_offsets(list(doc.model.frames), None, None, 0.5)
    m = doc.model
    assert text == "8 of 8 frames have end offsets"
    assert (m.frames[b].offset_i, m.frames[b].offset_j, m.frames[b].rigid_zone) == pytest.approx((0.2, 0.2, 0.5))
    with doc.edit():
        parts = doc.divide_frame(b, 3)
    assert [(m.frames[p].offset_i, m.frames[p].offset_j) for p in parts] == [(0.2, 0.0), (0.0, 0.0), (0.0, 0.2)]
    with pytest.raises(ValueError, match="inside its end offset"):
        with doc.edit():
            doc.add_frame((0.1, 5, H), (0.1, 2, H), "BM")
    far = _beam(doc, (6, 0), (6, 5))
    with pytest.raises(ValueError, match="shorter than its end offsets"):
        with doc.edit():
            TR.move_nodes(doc, {_at(doc, 6, 5): (6, 0.3, H)})
    assert len(build_table(doc, "Frame end offsets")[1]) == 9 and far in doc.model.frames


def test_division_of_a_beam_with_offsets_does_not_change_the_results():
    def run(n):
        doc = _doc()
        with doc.edit():
            doc.set_end_offsets(list(doc.model.frames), None, None, 1.0)
            for p in panels(doc.model, doc.model.frames)[0]:
                add_slab_loads(doc.model, "Q", [p], 8.0)
            if n > 1:
                doc.divide_frame(_beam(doc, (0, 0), (6, 0)), n)
        doc.run_analysis()
        return doc
    a, b = run(1), run(4)
    for x, y in ((0, 0), (6, 5)):
        assert np.allclose(a.analysis.reaction("Q", _at(a, x, y, 0)), b.analysis.reaction("Q", _at(b, x, y, 0)),
                           rtol=1e-8, atol=1e-7)
    assert a.analysis.base_reaction("Q")[2] == pytest.approx(8.0 * 30, rel=1e-9)
    # deflected shape: the point found by integration along the undivided beam = the node of the divided one
    f = _beam(a, (0, 0), (6, 0))
    for s in a.model.sections.values():
        s.As2 = s.As3 = 0.0
    for s in b.model.sections.values():
        s.As2 = s.As3 = 0.0
    a.run_analysis(), b.run_analysis()
    xs, u = frame_deflection(a, "Q", f, 201)
    k = int(np.argmin(np.abs(xs - 1.5)))
    assert u[k][2] == pytest.approx(b.analysis.displacement("Q", _at(b, 1.5, 0))[2], rel=2e-3)
    xs, _ = frame_diagram(a, "Q", f, "M3")
    assert (xs[0], xs[-1]) == pytest.approx((0.2, 5.8))


def test_shell_factors_follow_meshes_and_turned_copies():
    """A cracked slab strip turned by 90 degrees must deflect the same: factors 1 and 2 change places."""
    mods = (0.9, 0.4, 0.5, 0.2, 0.7, 0.3, 1.0, 1.0, 1.0, 0.8)
    doc = _doc()
    m = doc.model
    with doc.edit():
        (s,) = doc.add_shell([(20, 0, 0), (23, 0, 0), (23, 2, 0), (20, 2, 0)], "SL")
        m.set_shell_modifiers(s, mods)
        new = doc.mesh_shell_to_size(s, 1.0)
        assert len(new) == 6 and all(m.shells[x].modifiers == mods for x in new)
        for y in (0, 1, 2):
            m.nodes[_at(doc, 20, y, 0)].restraint = FIXED
            m.add_nodal_load("Q", _at(doc, 23, y, 0), FX=50.0, FY=20.0, FZ=-5.0)
        rep = TR.replicate(doc, {("shell", x) for x in new}, TR.radial(90.0, 0.0, 0.0, 1))
    turned = [n for k, n in rep.objects if k == "shell"]
    assert m.shells[turned[0]].modifiers == (0.4, 0.9, 0.5, 0.7, 0.2, 0.3, 1.0, 1.0, 1.0, 0.8)
    doc.run_analysis()
    mo = TR.Motion.rotation(90.0)
    for x, y in ((23, 0), (23, 2), (21, 1)):
        u = doc.analysis.displacement("Q", _at(doc, x, y, 0))
        v = doc.analysis.displacement("Q", _at(doc, -y, x, 0))
        assert np.allclose(v, mo.Q6 @ u, rtol=1e-7, atol=1e-7 * np.abs(u).max())
    with pytest.raises(ValueError, match="use a multiple of 90 degrees"):
        with doc.edit():
            TR.replicate(doc, {("shell", new[0])}, TR.radial(30.0, 0.0, 0.0, 1))
    assert len(build_table(doc, "Shell property modifiers")[1]) == 12


def test_polygon_connects_to_the_beams_around_it():
    doc = _doc()
    with doc.edit():
        new = doc.add_polygon([(0, 0, H), (6, 0, H), (6, 5, H), (3, 5, H), (0, 2, H)], "SL", 1.0)
    m = doc.model
    assert m.nodes_inside_frames() == [] and m.nodes_on_shell_edges() == [] and len(new) > 20
    for n in new:
        m.add_shell_load("Q", n, "Gravity", 4.0)
    doc.run_analysis()
    assert doc.analysis.base_reaction("Q")[2] == pytest.approx(4.0 * (30 - 4.5), rel=1e-9)


def test_meshes_that_do_not_fit_are_found():
    doc = _doc()
    with doc.edit():
        doc.add_shell([(10, 0, 0), (12, 0, 0), (12, 2, 0), (10, 2, 0)], "SL", 2, 2)
        (s,) = doc.add_shell([(12, 0, 0), (14, 0, 0), (14, 2, 0), (12, 2, 0)], "SL")
    assert doc.model.nodes_on_shell_edges() == [(_at(doc, 12, 1, 0), s)]


def test_extrude():
    doc = _doc()
    m = doc.model
    base = {("node", _at(doc, x, y)) for x, y in ((0, 0), (6, 0))}
    beam = _beam(doc, (0, 0), (6, 0))
    with doc.edit():
        rep = TR.extrude(doc, base, (0, 0, H), 2, "COL", None)
    assert rep.text().startswith("Created 4 frames, 4 new nodes")
    with doc.edit():
        rep = TR.extrude(doc, {("frame", beam)}, (0, 2.5, 0), 2, None, "SL")
    assert len(rep.objects) == 2 and m.nodes_inside_frames() == []         # side beams divided at 2.5 m
    n = m.shells[next(n for k, n in rep.objects)]
    assert len({m.nodes[x].z for x in n.nodes}) == 1
    with doc.edit():
        TR.extrude(doc, {("frame", beam)}, (0, 0, -H), 1, None, "SL", delete_source=True)
    assert beam not in m.frames
    for args, text in ((((0, 0, 0), 1), "must not be zero"), (((1, 0, 0), 1), "parallel"), (((0, 1, 0), 0), "at least 1")):
        f = _beam(doc, (0, 5), (6, 5))
        with pytest.raises(ValueError, match=text):
            with doc.edit():
                TR.extrude(doc, {("frame", f)}, *args, None, "SL")
