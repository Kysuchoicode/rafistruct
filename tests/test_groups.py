"""Groups (ROADMAP step 8.1): Groups organise the model only.

References: cantilever tip deflection P L^3 / (3 E I) (Euler-Bernoulli, any strength of
materials text) to show that groups leave the analysis unchanged; equilibrium <= 1e-9.
"""
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table, input_tables


def _model():
    m = Model()
    m.add_material(Material("S", 2.0e8, 0.3))
    m.add_section(Section("B", "S", A=0.01, I2=1e-5, I3=8e-5, J=1e-5, As2=0.0, As3=0.0))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 4, 0, 0)
    m.add_frame("F1", "A", "B", "B")
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-10.0)
    return m


def test_groups_do_not_change_the_analysis():
    m = _model()
    m.add_group("TIP", nodes=["B"], frames=["F1"])
    an = Analysis(m).run()
    assert an.displacement("P", "B")[2] == pytest.approx(-10.0 * 4 ** 3 / (3 * 2.0e8 * 8e-5),
                                                         rel=1e-12)
    assert an.support_reaction("P", "A")[2] == pytest.approx(10.0, rel=1e-12)


def test_group_definition_assignment_and_errors(tmp_path):
    m = _model()
    g = m.add_group("G1", nodes=["A", "B", "A"])
    assert g.nodes == ("A", "B")                         # no duplicates, order kept
    m.assign_to_group("G1", "frames", ["F1"])
    m.assign_to_group("G1", "nodes", ["A"], remove=True)
    assert g.members() == [("node", "B"), ("frame", "F1")]
    assert m.groups_of("frame", "F1") == ["G1"]
    with pytest.raises(ValueError, match="built in"):
        m.add_group("all")
    with pytest.raises(ValueError, match="empty"):
        m.add_group("  ")
    with pytest.raises(KeyError, match="frame 'F9'"):
        m.add_group("G2", frames=["F9"])
    assert "G2" not in m.groups                          # a failed definition leaves nothing
    with pytest.raises(KeyError, match="Group 'NO'"):
        m.assign_to_group("NO", "nodes", ["A"])
    with pytest.raises(ValueError, match="kind"):
        m.assign_to_group("G1", "solids", [])
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert m2.to_dict() == m.to_dict() and m2.groups["G1"].frames == ("F1",)
    d = m.to_dict()
    d.pop("groups")
    assert Model.from_dict(d).groups == {}               # file from an older version


def test_groups_follow_divide_mesh_delete_and_undo():
    m = _model()
    m.add_shell_section("S20", "S", 0.2)
    for n, x, y in (("C", 0, 2, ), ("D", 4, 2)):
        m.add_node(n, x, y, 0, restraint=FIXED)
    m.add_shell("SH", ("A", "B", "D", "C"), "S20")
    m.add_group("G", nodes=["A", "B"], frames=["F1"], shells=["SH"])
    doc = Document(m)
    with doc.edit():
        new_f = doc.divide_frame("F1", 2)
    assert doc.model.groups["G"].frames == tuple(new_f) and len(new_f) == 2
    with doc.edit():
        new_s = doc.mesh_shell("SH", 2, 2)
    g = doc.model.groups["G"]
    assert set(g.shells) == set(new_s) and len(new_s) == 4
    assert set(g.nodes) == {"A", "B"}
    with doc.edit():
        doc.delete({("frame", new_f[0])})
    assert doc.model.groups["G"].frames == (new_f[1],)
    with doc.edit():
        doc.delete({("node", "B")})                      # takes its frames and shells along
    g = doc.model.groups["G"]
    assert "B" not in g.nodes and all(s in doc.model.shells for s in g.shells)
    assert all(f in doc.model.frames for f in g.frames)
    doc.undo()
    assert "B" in doc.model.groups["G"].nodes
    with doc.edit():
        doc.rename_group("G", "H")
    assert set(doc.model.groups) == {"H"}
    assert doc.group_objects("H") >= {("node", "A"), ("node", "B")}


def test_group_table():
    m = _model()
    m.add_group("G", nodes=["B"], frames=["F1"])
    doc = Document(m)
    assert "Groups" in input_tables(doc)
    h, rows = build_table(doc, "Groups")
    assert rows == [["G", "Joint", "B"], ["G", "Frame", "F1"]]
    assert "Groups" not in input_tables(Document(_model()))
