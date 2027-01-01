"""Joint constraints in the interface (ROADMAP 16.10): they follow the edits of the model."""
import numpy as np
import pytest

from rafistruct import FIXED, Material, Model, Section
from rafistruct.gui import units as GU
from rafistruct.gui.checks import ERROR, WARNING, find_problems, run
from rafistruct.gui.document import Document
from rafistruct.gui.editing import change_labels
from rafistruct.gui.outline import objects_of
from rafistruct.gui.results import build_table, input_tables
from rafistruct.gui.transform import Motion


@pytest.fixture
def doc():
    m = Model("split floor", units="kN-m")
    m.add_material(Material("C", 3e7, 0.2))
    m.add_section(Section.rectangle("S", "C", 0.3, 0.3))
    for k, (x, y, z) in enumerate(((0, 0, 3), (4, 0, 3), (4, 5, 4), (0, 5, 4))):
        m.add_node(f"B{k}", x, y, 0, FIXED)
        m.add_node(f"T{k}", x, y, z)
        m.add_frame(f"C{k}", f"B{k}", f"T{k}", "S")
    m.add_load_case("Q")
    return Document(m)


ALL = ["T0", "T1", "T2", "T3"]


def test_define_assign_leave(doc):
    with doc.edit():
        doc.define_constraint(None, "K", "body", dofs=(1, 1, 1, 0, 0, 0))
    m = doc.model
    assert any(x.kind == WARNING and "fewer than 2 nodes" in x.text for x in find_problems(doc))
    with doc.edit():
        doc.assign_constraint(ALL, "K")
    with doc.edit():
        doc.define_constraint("K", "BODY", "body")
    m = doc.model
    assert list(m.constraints) == ["BODY"] and m.constraints["BODY"].nodes == tuple(ALL) and all(m.constraints["BODY"].dofs)
    assert objects_of(doc, "select_constraint", "BODY") == {("node", n) for n in ALL}
    assert "Joint constraints" in input_tables(doc) and len(build_table(doc, "Joint constraints")[1]) == 4
    with pytest.raises(ValueError, match="node 'B0' has a support"):
        with doc.edit():
            doc.assign_constraint(["B0"], "BODY")
    assert "B0" not in doc.model.constraints["BODY"].nodes
    with doc.edit():
        doc.delete({("node", "T3"), ("frame", "C3")})
    assert doc.model.constraints["BODY"].nodes == ("T0", "T1", "T2")
    with doc.edit():
        doc.leave_constraints(["T0"])
    assert doc.model.constraints["BODY"].nodes == ("T1", "T2")


def test_diaphragm_over_two_elevations(doc):
    """It is allowed; it is then no rigid floor, and Check Model warns."""
    with doc.edit():
        doc.define_constraint(None, "D", "diaphragm")
        doc.assign_constraint(["T0", "T1"], "D")
    assert "D" in doc.model.diaphragms
    with doc.edit():
        doc.assign_constraint(["T2", "T3"], "D")
    m = doc.model
    assert not m.diaphragms and m.constraints["D"].nodes == tuple(ALL)
    problems = find_problems(doc)
    assert any(x.kind == WARNING and "apart by up to 1 " in x.text for x in problems) and not any(x.kind == ERROR for x in problems)
    with doc.edit():
        doc.define_constraint(None, "E", "equal", dofs=(1, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="UX is held by two constraints"):
        with doc.edit():
            doc.assign_constraint(["T0", "T1"], "E")
    with pytest.raises(ValueError, match="used by another"):
        with doc.edit():
            doc.define_constraint(None, "D", "body")


def test_labels_and_units(doc):
    with doc.edit():
        doc.define_constraint(None, "W", "weld", tolerance=0.25)
        doc.assign_constraint(ALL, "W")
        change_labels(doc, "node", {"T0": "N9"})
        GU.convert(doc, ("N-mm", "C"))
    c = doc.model.constraints["W"]
    assert c.nodes[0] == "N9" and c.tolerance == pytest.approx(250.0)


def test_copies(doc):
    from rafistruct.gui.transform import replicate
    with doc.edit():
        doc.define_constraint(None, "K", "equal", dofs=(1, 0, 0, 0, 1, 0))
        doc.assign_constraint(ALL, "K")
    doc.selection = {("frame", f"C{k}") for k in range(4)}
    with doc.edit():
        replicate(doc, doc.selection, [Motion.rotation(90.0, 20.0, 20.0)])
    new = [c for n, c in doc.model.constraints.items() if n != "K"]
    assert len(new) == 1 and new[0].dofs == (False, True, False, True, False, False) and not set(new[0].nodes) & set(ALL)
    assert np.allclose(sorted(doc.model.nodes[n].z for n in new[0].nodes), [3, 3, 4, 4])
    with pytest.raises(ValueError, match="multiple of 90 degrees"):
        with doc.edit():
            replicate(doc, {("frame", f"C{k}") for k in range(4)}, [Motion.rotation(30.0, 50.0, 50.0)])


def test_a_warning_is_listed_once_after_a_run(doc):
    with doc.edit():
        doc.define_constraint(None, "D", "diaphragm")
        doc.assign_constraint(ALL, "D")
    assert run(doc) is None
    assert sum("Diaphragm constraint 'D'" in x.text for x in doc.messages) == 1
