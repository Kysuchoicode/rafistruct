"""Tests of the parts of the interface that need no screen: document, frame division, tables, Excel."""
import json

import numpy as np
import pytest

from rafistruct import Analysis
from rafistruct.gui import templates
from rafistruct.gui.document import Document, Grid
from rafistruct.gui.results import (INPUT_TABLES, RESULT_TABLES, build_table, export_excel,
                                       frame_deflection)


def _beam(n_spans=1, span=6.0):
    return templates.continuous_beam(n_spans, span)


def test_draw_undo_redo():
    doc = templates.blank(Grid.from_spacing(2, 4.0, 1, 4.0, 1, 3.0))
    with doc.edit():
        doc.add_frame((0, 0, 0), (0, 0, 3), "COL40x40")
        doc.add_frame((0, 0, 3), (4, 0, 3), "BEAM30x60")
        assert doc.add_frame((4, 0, 3), (0, 0, 3), "BEAM30x60") is None  # duplicate
    assert len(doc.model.frames) == 2 and len(doc.model.nodes) == 3
    doc.undo()
    assert len(doc.model.frames) == 0
    doc.redo()
    assert len(doc.model.frames) == 2


def test_delete_removes_loads_and_orphans():
    doc = _beam(2)
    with doc.edit():
        doc.model.add_distributed_load("LIVE", "F1", "Gravity", 5.0)
        doc.delete({("frame", "F1")})
    assert "F1" not in doc.model.frames
    assert doc.model.load_cases["LIVE"].distributed == []
    assert not doc.orphan_nodes()


def test_divide_frame_keeps_results():
    """Dividing a frame with a partial distributed load and a point load: results unchanged."""
    ref = _beam(1)
    m = ref.model
    m.add_distributed_load("LIVE", "F1", "Gravity", 10.0, 0.2, 0.7)
    m.add_point_load("LIVE", "F1", "Gravity", 30.0, 0.55)
    a_ref = Analysis(m).run()
    doc = _beam(1)
    doc.model.add_distributed_load("LIVE", "F1", "Gravity", 10.0, 0.2, 0.7)
    doc.model.add_point_load("LIVE", "F1", "Gravity", 30.0, 0.55)
    with doc.edit():
        new = doc.divide_frame("F1", 4)
    assert len(new) == 4
    a = doc.run_analysis()
    R0 = sum(a_ref.reaction("LIVE", n)[2] for n in m.nodes)
    R1 = sum(a.reaction("LIVE", n)[2] for n in doc.model.nodes)
    assert R1 == pytest.approx(R0) == pytest.approx(10 * 6 * 0.5 + 30)
    # midspan moment (x = 3 m) is the same
    M_ref = a_ref.frame_forces_at("LIVE", "F1", 0.5)[5]
    M_new = a.frame_forces_at("LIVE", "F1-2", 1.0)[5]
    assert M_new == pytest.approx(M_ref, rel=1e-9)


def test_slab_mesh_splits_beams():
    doc = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.5, slabs=True, mesh=3)
    # each beam is split at the slab mesh nodes lying on it
    beams = [f for f in doc.model.frames.values()
             if doc.model.nodes[f.node_i].z == doc.model.nodes[f.node_j].z]
    assert len(beams) == 4 * 3
    used = doc.used_nodes()
    assert set(doc.model.nodes) == used
    a = doc.run_analysis()
    total = a.base_reaction("DEAD")[2]
    m = doc.model
    w = 0.6 * 0.3 * 25 * 22 + 0.4 * 0.4 * 25 * 3.5 * 4 + 6 * 5 * 0.15 * 25
    assert total == pytest.approx(w, rel=1e-9)


def test_frame_deflection_matches_beam_theory():
    doc = _beam(1)
    doc.model.add_distributed_load("LIVE", "F1", "Gravity", 10.0)
    doc.run_analysis()
    s = doc.model.sections["BEAM30x60"]
    E = doc.model.materials["C30"].E
    xs, u = frame_deflection(doc, "LIVE", "F1", n=41)
    mid = u[np.argmin(np.abs(xs - 3.0)), 2]
    exact = -5 * 10 * 6 ** 4 / (384 * E * s.I3)
    assert mid == pytest.approx(exact, rel=0.02)  # differs due to shear deformation and numerical integration


def test_tables_and_excel(tmp_path):
    doc = templates.frame_3d(2, 6.0, 1, 5.0, 2, 3.5, slabs=True, mesh=2)
    m = doc.model
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 2.0)
    m.add_combination("COMB1", {"DEAD": 1.1, "LIVE": 1.2})
    m.add_combination("ENV", {"DEAD": 1.0, "COMB1": 1.0}, "envelope")
    doc.run_analysis()
    for name in list(INPUT_TABLES) + list(RESULT_TABLES):
        h, rows = build_table(doc, name)
        assert rows and all(len(r) == len(h) for r in rows), name
    h, rows = build_table(doc, "Joint displacements", ["ENV"])
    assert {r[2] for r in rows} == {"Max", "Min"}
    p = tmp_path / "results.xlsx"
    export_excel(str(p), doc, list(INPUT_TABLES) + list(RESULT_TABLES))
    from openpyxl import load_workbook
    wb = load_workbook(p)
    assert "Frame forces" in wb.sheetnames and wb["Nodes"].max_row == len(m.nodes) + 1


def test_save_open_roundtrip(tmp_path):
    doc = templates.frame_2d(2, 6.0, 2, 3.5)
    doc.model.add_nodal_load("LIVE", "N3", FX=10.0)
    p = tmp_path / "m.scm"
    doc.save(str(p))
    d2 = Document.open(str(p))
    assert d2.grid.x == doc.grid.x and d2.grid.z == doc.grid.z
    assert d2.section_shapes == doc.section_shapes
    a1, a2 = doc.run_analysis(), d2.run_analysis()
    assert np.allclose(a1.displacement("LIVE", "N3"), a2.displacement("LIVE", "N3"))


@pytest.mark.parametrize("name", ["structcalc", "Rafitra"])
def test_file_saved_under_an_old_name_opens(tmp_path, name):
    """The software was called structcalc before ROADMAP 10.1c and Rafitra before 10.1d."""
    doc = templates.frame_2d(2, 6.0, 2, 3.5)
    p = tmp_path / "m.scm"
    doc.save(str(p))
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["gui"]["app"] == "RafiStruct"
    d["gui"]["app"] = name
    old = tmp_path / "old.scm"
    old.write_text(json.dumps(d), encoding="utf-8")
    d2 = Document.open(str(old))
    assert d2.model.to_dict() == doc.model.to_dict() and d2.grid.to_dict() == doc.grid.to_dict()


def test_rename_updates_references():
    doc = _beam(1)
    with doc.edit():
        doc.rename_section("BEAM30x60", "D1")
        doc.rename_material("C30", "B25")
        doc.model.add_combination("C1", {"LIVE": 1.0})
        doc.rename_case("LIVE", "IMPOSED")
    m = doc.model
    assert m.frames["F1"].section == "D1"
    assert m.sections["D1"].material == "B25"
    assert m.combinations["C1"].factors == {"IMPOSED": 1.0}


def test_line_and_area_springs_follow_divide_mesh_delete():
    """Dividing a frame / meshing a shell keeps the springs per unit length / area on every new
    element, so the total spring stiffness is unchanged: a uniform load q on a beam with uniform
    springs k and end rotations held translates it rigidly, u = q / k (statics), whatever the
    division. Deleting removes the springs."""
    from rafistruct.model import Material, Model, Section
    m = Model()
    m.add_material(Material("C", 3e7, 0.2))
    m.add_section(Section.rectangle("S", "C", 0.5, 0.3))
    m.add_shell_section("SL", "C", 0.2)
    m.add_node("A", 0, 0, 5, restraint=(True, True, False, True, True, True))
    m.add_node("B", 6, 0, 5, restraint=(True, True, False, True, True, True))
    m.add_frame("F", "A", "B", "S")
    m.mesh_quad("P", [(0, 0, 0), (4, 0, 0), (4, 3, 0), (0, 3, 0)], 1, 1, "SL")
    for n in ("P_0_0", "P_1_0", "P_1_1", "P_0_1"):
        m.nodes[n].restraint = (True, True, False, False, False, True)
    m.add_load_case("L")
    m.add_distributed_load("L", "F", "Gravity", 10.0)
    doc = Document(m)
    with doc.edit():
        doc.set_line_springs(["F"], {"Z": 100.0, "X": 0.0})
        doc.set_area_springs(["P_0_0"], {"3": 1000.0})
        doc.divide_frame("F", 3)
        doc.mesh_shell("P_0_0", 2, 2)
    assert len(doc.model.line_springs) == 3 and len(doc.model.area_springs) == 4
    for x in doc.model.line_springs:
        assert x.direction == "Z" and x.stiffness == 100.0
    a = Analysis(doc.model).run()
    # q = 10 kN/m, k = 100 kN/m/m: u = 0.1 at every joint of the divided beam
    for n in doc.model.nodes:
        if doc.model.nodes[n].z == 5:
            assert a.displacement("L", n)[2] == pytest.approx(-0.1, rel=1e-9)
    with doc.edit():
        doc.delete([("frame", f) for f in list(doc.model.frames)])
    assert doc.model.line_springs == [] and len(doc.model.area_springs) == 4


def test_links_in_document():
    """One-joint links keep their joint when unused nodes are pruned, follow node deletion, and
    appear in the input / result tables. A column on a one-joint axial link under load P
    settles u = P/k + P L/EA (springs in series, statics)."""
    from rafistruct.model import Material, Model, Section
    E, A, L, k, P = 3.0e7, 0.16, 3.0, 2.0e5, 100.0
    m = Model()
    m.add_material(Material("C", E, 0.2))
    m.add_section(Section("COL", "C", A=A, I2=1e-3, I3=1e-3, J=1e-3))
    m.add_node("A", 0, 0, 0, restraint=(True, True, False, True, True, True))
    m.add_node("B", 0, 0, L, restraint=(True, True, False, True, True, True))
    m.add_frame("C1", "A", "B", "COL")
    m.add_load_case("L")
    m.add_nodal_load("L", "B", FZ=-P)
    doc = Document(m)
    with doc.edit():
        doc.model.add_link_property("ISO", (True, False, False, False, False, False),
                                    (k, 0, 0, 0, 0, 0))
        new = doc.set_one_joint_links(["A"], "ISO")
    assert new == ["K1"]
    with doc.edit():
        assert doc.prune() == []                     # the link keeps node A in use
    a = doc.run_analysis()
    assert a.displacement("L", "B")[2] == pytest.approx(-(P / k + P * L / (E * A)), rel=1e-12)
    h, rows = build_table(doc, "Support reactions")
    assert [r[0] for r in rows] == ["A", "B"]
    assert sum(r[5] for r in rows) == pytest.approx(P, rel=1e-12)
    h, rows = build_table(doc, "Link forces")
    assert rows[0][0] == "K1" and rows[0][3] == pytest.approx(-P, rel=1e-12)
    h, rows = build_table(doc, "Links")
    assert rows == [["K1", "A", "(ground)", "ISO", 0.0]]
    with doc.edit():
        name = doc.add_link_between("A", "B", "ISO")
        doc.rename_link_property("ISO", "ISO2")
    assert doc.model.links[name].prop == "ISO2" and doc.link_property_users("ISO2") == 2
    with doc.edit():
        doc.set_one_joint_links(["A"], None)         # remove the one-joint link
        doc.delete({("node", "B")})
    assert doc.model.links == {}
    doc.undo()
    assert set(doc.model.links) == {"K1", name}


def test_nonlinear_cases_in_document():
    """Renaming a load case updates the cases that start from it; the load case table shows
    the analysis type. Gap support under load P: u = -P/k (spring law, statics)."""
    from rafistruct.model import Model
    k, P = 1.0e4, 10.0
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=(True, True, False, True, True, True))
    u1 = (True, False, False, False, False, False)
    m.add_link_property("GAP", u1, (0,) * 6, kind="gap", nonlinear=u1, k=(k, 0, 0, 0, 0, 0))
    m.add_link("G", "N", None, "GAP")
    m.add_load_case("A", analysis="nonlinear_static")
    m.add_load_case("B", analysis="nonlinear_static", initial_case="A")
    m.add_nodal_load("A", "N", FZ=-P)
    doc = Document(m)
    with doc.edit():
        doc.rename_case("A", "A2")
    assert doc.model.load_cases["B"].initial_case == "A2"
    a = doc.run_analysis()
    assert a.displacement("B", "N")[2] == pytest.approx(-P / k, rel=1e-12)
    h, rows = build_table(doc, "Load cases")
    assert {r[0]: r[:4] for r in rows}["B"] == ["B", "Nonlinear Static", "A2", 10]
    h, rows = build_table(doc, "Link properties")
    assert rows[0][1] == "gap" and rows[0][-3:] == ["U1", f"{k:g}", "0"]
