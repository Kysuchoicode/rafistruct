"""Duplicates, labels, copied assignments and property sets in the interface (ROADMAP 16.1).

References: closed forms of beams; for labels, the same model with every occurrence of a name exchanged in its file; for pasted
assignments, a model in which they were entered directly.
"""
import json

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.gui import assigns as AS, editing as ED, selecting as SE
from rafistruct.gui.document import Document
from rafistruct.model import FrameDesign

L, E = 4.0, 3e7
FREE6, FIX6 = (False,) * 6, (True,) * 6
PIN = (False,) * 4 + (True, True)


def _model():
    m = Model("dup", "kN-m")
    m.add_material(Material("C", E, 0.2, 25.0))
    m.add_section(Section("R", "C", 0.18, 1.35e-3, 5.4e-3, 1e-3, 0.0, 0.0))     # no shear deformation
    m.add_section(Section.rectangle("BIG", "C", 0.8, 0.4))
    m.add_shell_section("SL", "C", 0.2)
    m.add_load_case("Q")
    m.add_load_case("W")
    return m


def _cantilevers(second="R"):
    """Two equal cantilevers on one another with their own nodes, each with 10 kN at the end and 3 kN/m."""
    m = _model()
    for a, b, f, s in (("A1", "B1", "F1", "R"), ("A2", "B2", "F2", second)):
        m.add_node(a, 0, 0, 0, restraint=FIX6)
        m.add_node(b, L, 0, 0)
        m.add_frame(f, a, b, s)
        m.add_distributed_load("Q", f, "Gravity", 3.0)
    m.add_nodal_load("Q", "B1", FZ=-10.0)
    return Document(m)


def _groups(doc, only=None):
    return {(d.kind, d.names): d.differences for d in SE.duplicates(doc.model, doc.tolerance, only)}


# --- duplicates --------------------------------------------------------------------------------------------------
def test_equal_cantilevers_become_one():
    """Deflection P L^3/3EI + q L^4/8EI and reaction P + q L of one cantilever."""
    doc = _cantilevers()
    doc.model.add_group("G", frames=["F2"])
    found = SE.duplicates(doc.model, doc.tolerance)
    assert _groups(doc) == {("node", ("A1", "A2")): (), ("node", ("B1", "B2")): (), ("frame", ("F1", "F2")): ()}
    assert SE.extra_objects(found) == {("node", "A2"), ("node", "B2"), ("frame", "F2")}
    with doc.edit():
        assert ED.merge_duplicates(doc, [(d, d.names[0]) for d in found]) == (3, [])
    m = doc.model
    assert (list(m.nodes), list(m.frames), m.groups["G"].frames) == (["A1", "B1"], ["F1"], ("F1",))
    a = Analysis(m).run()
    EI = E * 5.4e-3
    assert a.displacement("Q", "B1")[2] == pytest.approx(-(10 * L ** 3 / 3 + 3 * L ** 4 / 8) / EI, rel=1e-9)
    assert a.base_reaction("Q")[2] == pytest.approx(10 + 3 * L, rel=1e-9)
    assert not SE.duplicates(m, doc.tolerance)
    doc.undo()
    assert list(doc.model.frames) == ["F1", "F2"] and len(doc.model.load_cases["Q"].distributed) == 2


def test_differences_are_named_and_the_chosen_one_stays():
    doc = _cantilevers("BIG")
    m = doc.model
    m.add_point_load("W", "F2", "Gravity", 5.0)
    m.frames["F1"].release_j = PIN
    m.set_frame_design("F2", FrameDesign(k_major=0.7))
    m.add_line_spring("F2", "Z", 100.0)
    d = next(x for x in SE.duplicates(m, doc.tolerance) if x.kind == "frame")
    assert d.names == ("F2", "F1")                      # the one with more loads first
    assert d.differences == ("section BIG / R", "end releases", "line springs", "design data", "loads in case W")
    with doc.edit():
        ED.merge_duplicates(doc, [(x, "F1" if x.kind == "frame" else x.names[0]) for x in SE.duplicates(m, doc.tolerance)])
    m = doc.model
    assert list(m.frames) == ["F1"] and m.frames["F1"].section == "R" and m.frames["F1"].release_j == PIN
    assert not (m.load_cases["W"].point or m.line_springs or m.frame_design)
    assert [x.frame for x in m.load_cases["Q"].distributed] == ["F1"]


def test_nodes_keep_the_data_of_both_and_say_so():
    doc = _cantilevers()
    m = doc.model
    m.add_nodal_load("Q", "B2", FZ=-7.0)
    m.nodes["B1"].spring = m.nodes["B2"].spring = (0, 0, 0, 0, 0, 50.0)        # about Z: carries no vertical load
    m.nodes["A2"].restraint = (True, True, True, True, True, False)
    found = _groups(doc)
    assert found["node", ("A1", "A2")] == ("restraints: all of them are kept",)
    assert found["node", ("B1", "B2")] == ("springs are added", "loads in case Q are added")
    before = Analysis(m).run().base_reaction("Q")[2]
    with doc.edit():
        ED.merge_duplicates(doc, [(d, d.names[0]) for d in SE.duplicates(m, doc.tolerance) if d.kind == "node"])
    m = doc.model
    assert m.nodes["B1"].spring[5] == 100.0 and m.nodes["A1"].restraint == FIX6
    assert before == pytest.approx(10 + 7 + 2 * 3 * L, rel=1e-9)
    assert Analysis(m).run().base_reaction("Q")[2] == pytest.approx(before, rel=1e-9)


def test_elements_of_nodes_that_stay_apart_are_left():
    doc = _cantilevers()
    d = [x for x in SE.duplicates(doc.model, doc.tolerance) if x.kind == "frame"]
    with doc.edit():
        gone, left = ED.merge_duplicates(doc, [(d[0], "F1")])
    assert gone == 0 and len(doc.model.frames) == 2 and "their nodes were not merged" in left[0]


def test_what_is_not_a_duplicate():
    """The ends of a link of no length, also with a third node there, and different links side by side."""
    m = _model()
    for n, x in (("A", 0), ("B", 0), ("C", 0), ("D", 3)):
        m.add_node(n, x, 0, 0)
    for p in ("P1", "P2"):
        m.add_link_property(p, (True,) + (False,) * 5, (100.0,) + (0.0,) * 5)
    m.add_link("K1", "A", "B", "P1")
    m.add_link("K2", "A", "D", "P1")
    m.add_link("K3", "D", "A", "P2")
    doc = Document(m)
    assert _groups(doc) == {("node", ("A", "C")): ()}
    m.add_link("K4", "D", "C", "P1")
    assert _groups(doc)["link", ("K2", "K4")] == ("order of the nodes (local axes)",)


def test_shells_and_selection():
    m = _model()
    for k, (x, y) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        m.add_node(f"N{k}", x, y, 0)
    m.add_shell("S1", ["N0", "N1", "N2", "N3"], "SL")
    m.add_shell("S2", ["N0", "N3", "N2", "N1"], "SL")
    m.add_shell_load("Q", "S2", "Gravity", 2.0)
    doc = Document(m)
    want = {("shell", ("S2", "S1")): ("order of the nodes (local axes)", "loads in case Q")}
    assert _groups(doc) == want == _groups(doc, {("shell", "S1")})
    assert _groups(doc, {("node", "N0")}) == {}


# --- labels ------------------------------------------------------------------------------------------------------
def _everything():
    """Every kind of reference to a node, frame, shell or link."""
    m = _model()
    for k, (x, y) in enumerate(((0, 0), (4, 0), (4, 4), (0, 4))):
        m.add_node(f"low{k}", x, y, 0, restraint=FIX6)
        m.add_node(f"top{k}", x, y, 3)
        m.add_frame(f"col{k}", f"low{k}", f"top{k}", "R")
    for k in range(4):
        m.add_frame(f"bm{k}", f"top{k}", f"top{(k + 1) % 4}", "R")
    m.add_node("mast", 4, 4, 5)
    m.add_shell("slab", [f"top{k}" for k in range(4)], "SL")
    m.add_link_property("LP", (True,) * 6, (1e3,) * 6)
    m.add_link("lk", "top2", "mast", "LP")
    m.add_diaphragm("D", [f"top{k}" for k in range(4)])
    m.add_joint_pattern("P")
    m.set_pattern_value("P", "top1", 2.0)
    m.add_nodal_load("Q", "mast", FX=5.0)
    m.add_ground_displacement("W", "low1", UZ=-0.01)
    m.add_distributed_load("Q", "bm0", "Gravity", 4.0)
    m.add_point_load("Q", "bm1", "Gravity", 6.0)
    m.add_frame_temperature("W", "bm2", 10.0)
    m.materials["C"].alpha = 1e-5
    m.add_shell_load("Q", "slab", "Gravity", 2.0)
    m.add_shell_pressure("Q", "slab", "top", 1.0, "P")
    m.add_shell_temperature("W", "slab", 5.0)
    m.add_line_spring("bm3", "Z", 10.0)
    m.add_area_spring("slab", "Z", 10.0)
    m.set_frame_design("col0", FrameDesign(k_major=0.9))
    m.add_group("G", ["top0", "mast"], ["col0", "bm0"], ["slab"], ["lk"])
    return Document(m)


def _exchange(x, names):
    if isinstance(x, dict):
        return {names.get(k, k): _exchange(v, names) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_exchange(v, names) for v in x]
    return names.get(x, x) if isinstance(x, str) else x


@pytest.mark.parametrize("kind, names", [
    ("node", {"top0": "top1", "top1": "top0", "low1": "J 7", "mast": "x"}), ("frame", {"col0": "bm0", "bm0": "col0", "bm3": "B,3", "bm1": "9", "bm2": "8"}),
    ("shell", {"slab": "S1"}), ("link", {"lk": "K1"})])
def test_everything_follows_a_new_label(kind, names):
    doc = _everything()
    doc.selection = {("node", "mast"), ("frame", "col0")}
    before = json.loads(json.dumps(doc.model.to_dict()))
    old = Analysis(doc.model).run()
    reactions = {c: old.base_reaction(c) for c in ("Q", "W")}
    with doc.edit():
        assert ED.change_labels(doc, kind, names) == len(names)
    after = json.loads(json.dumps(doc.model.to_dict()))
    assert after == _exchange(before, names)
    assert doc.selection == {(k, names.get(n, n) if k == kind else n) for k, n in (("node", "mast"), ("frame", "col0"))}
    b = Analysis(doc.model).run()
    for c in ("Q", "W"):
        assert np.array_equal(reactions[c], b.base_reaction(c))
    assert b.equilibrium_error("Q") < 1e-9
    doc.undo()
    assert json.loads(json.dumps(doc.model.to_dict())) == before


@pytest.mark.parametrize("names, text", [({"col0": "col1"}, "would be given to two frames"), ({"col0": " "}, "needs a label"),
                                         ({"col0": "a", "col1": "a "}, "would be given to two")])
def test_labels_that_are_not_possible(names, text):
    doc = _everything()
    before = doc.model.to_dict()
    with pytest.raises(ValueError, match=text), doc.edit():
        ED.change_labels(doc, "frame", names)
    assert doc.model.to_dict() == before


def test_numbers_follow_the_place():
    """Storey by storey, then along Y, then along X; a difference far below the merge tolerance does not count."""
    doc = _everything()
    doc.model.nodes["top1"].z += 1e-9
    new = ED.numbered(doc, "node", list(doc.model.nodes), "N", 10, 5)
    assert new == {"low0": "N10", "low1": "N15", "low3": "N20", "low2": "N25", "top0": "N30", "top1": "N35", "top3": "N40",
                   "top2": "N45", "mast": "N50"}
    assert list(ED.numbered(doc, "node", ["top0", "top1", "top2", "top3"], "", order="XYZ")) == ["top0", "top3", "top1", "top2"]
    assert ED.numbered(doc, "frame", ["bm0", "col0"], "C") == {"col0": "C1", "bm0": "C2"}


# --- assignments -------------------------------------------------------------------------------------------------
def _assign(m, n, f, s):
    """Everything that can be assigned to a node, a frame and a shell."""
    x = m.nodes[n]
    x.restraint, x.spring, x.mass = (True, True, False, False, False, False), (0, 0, 20.0, 0, 0, 0), 3.0
    m.set_pattern_value("P", n, 1.5)
    m.add_nodal_load("Q", n, FZ=-2.0)
    m.add_ground_displacement("W", n, UX=0.01)
    y = m.frames[f]
    y.section, y.angle, y.release_j = "BIG", 30.0, PIN
    m.set_frame_modifiers(f, (1, 1, 1, 0.1, 0.35, 0.35, 1, 1))
    m.set_frame_tc_limits(f, 0.0, None)
    m.set_end_offsets(f, 0.1, 0.2, 0.5)
    m.set_wall_connection(f, True, False)
    m.add_line_spring(f, "Z", 7.0)
    m.set_frame_design(f, FrameDesign(k_minor=0.6))
    m.add_distributed_load("Q", f, "Gravity", 4.0)
    m.add_point_load("W", f, "2", 6.0, 1.0, relative=False)
    m.add_frame_temperature("W", f, 12.0)
    m.set_shell_modifiers(s, (1,) * 3 + (0.25,) * 3 + (1,) * 4)
    m.add_area_spring(s, "3", 9.0)
    m.add_shell_load("Q", s, "Gravity", 2.0)
    m.add_shell_pressure("Q", s, "top", 1.0, "P")
    m.add_shell_temperature("W", s, 5.0)
    for kind, name in (("nodes", n), ("frames", f), ("shells", s)):
        m.assign_to_group("G", kind, [name])


def _bare():
    m = _model()
    m.add_joint_pattern("P")
    m.add_group("G")
    for k, y in enumerate((0, 5)):
        for j, (a, b) in enumerate(((0, 0), (3, 0), (3, 3), (0, 3))):
            m.add_node(f"N{k}{j}", a, y + b, 0)
        m.add_frame(f"F{k}", f"N{k}0", f"N{k}1", "R")
        m.add_shell(f"S{k}", [f"N{k}{j}" for j in range(4)], "SL")
    return m


ALL = {k: {key for key, _ in v} for k, v in AS.ITEMS.items()}


def test_pasted_assignments_equal_those_entered():
    want = _bare()
    _assign(want, "N00", "F0", "S0")
    _assign(want, "N10", "F1", "S1")
    m = _bare()
    _assign(m, "N00", "F0", "S0")
    m.add_distributed_load("W", "F1", "Gravity", 99.0)          # replaced
    m.add_line_spring("F1", "X", 99.0)
    doc, clip = Document(m), AS.AssignClipboard()
    assert clip.copy(doc, {("node", "N00"), ("frame", "F0"), ("shell", "S0")}) == "node N00, frame F0, shell S0"
    m.frames["F0"].angle = 77.0                                 # a later change is not pasted
    with doc.edit():
        assert clip.paste(doc, {("node", "N10"), ("frame", "F1"), ("shell", "S1")}, ALL) == 3
    doc.model.frames["F0"].angle = 30.0
    assert doc.model.to_dict() == want.to_dict()
    doc.undo()
    assert doc.model.frames["F1"].section == "R" and doc.model.load_cases["W"].distributed[0].value == 99.0


def test_only_what_is_chosen_is_pasted_and_loads_can_be_added():
    m = _bare()
    _assign(m, "N00", "F0", "S0")
    m.add_distributed_load("Q", "F1", "Gravity", 1.0)
    doc, clip = Document(m), AS.AssignClipboard()
    clip.copy(doc, {("frame", "F0")})
    with doc.edit():
        clip.paste(doc, {("frame", "F1"), ("node", "N10")}, {"frame": {"distributed"}}, add_loads=True)
    m = doc.model
    assert [x.value for x in m.load_cases["Q"].distributed if x.frame == "F1"] == [1.0, 4.0]
    assert m.frames["F1"].section == "R" and not m.nodes["N10"].mass and m.frames["F1"].release_j == FREE6


def test_paste_that_is_refused_changes_nothing():
    m = _bare()
    _assign(m, "N00", "F0", "S0")
    m.add_node("E", 0.5, 0, 9)
    m.add_node("E2", 0, 0, 9)
    m.add_frame("SHORT", "E", "E2", "R")
    doc, clip = Document(m), AS.AssignClipboard()
    with pytest.raises(ValueError, match="No assignments"):
        clip.paste(doc, {("frame", "F1")}, ALL)
    with pytest.raises(ValueError, match="frames: more than one"):
        clip.copy(doc, {("frame", "F0"), ("frame", "F1")})
    clip.copy(doc, {("node", "N00"), ("frame", "F0")})
    before = m.to_dict()
    for objs, items, text in (({("frame", "SHORT")}, {"frame": {"point"}}, "is 0.5 long"),
                              ({("node", "N10")}, {"node": {"settlements"}}, "not restrained"),
                              ({("shell", "S1")}, ALL, "Nothing was pasted")):
        with pytest.raises(ValueError, match=text), doc.edit():
            clip.paste(doc, objs, items)
        assert doc.model.to_dict() == before
    del doc.model.sections["BIG"]
    with pytest.raises(ValueError, match="Section 'BIG' of the copied frame"):
        clip.paste(doc, {("frame", "F1")}, {"frame": {"section"}})
    doc.model.units = "N-mm"
    with pytest.raises(ValueError, match="units of the model have changed"):
        clip.paste(doc, {("frame", "F1")}, {"frame": {"angle"}})


# --- property sets -----------------------------------------------------------------------------------------------
def test_changed_set_and_the_frames_that_had_it():
    m = _bare()
    old, new = (1, 1, 1, 0.1, 0.35, 0.35, 1, 1), (1, 1, 1, 0.1, 0.5, 0.5, 1, 1)
    for name, v in (("A", old), ("B", new)):
        m.set_property_set("frame_modifiers", name, v)
    AS.give(m, "frame_modifiers", ["F1"], old)
    assert AS.with_values(m, "frame_modifiers", old) == ["F1"]
    with pytest.raises(ValueError, match="'B' already exists"):
        AS.redefine(m, "frame_modifiers", "A", "B", new)
    AS.redefine(m, "frame_modifiers", "A", "A2", new, ["F1"])
    assert m.property_sets["frame_modifiers"] == {"A2": new, "B": new} and list(m.property_sets["frame_modifiers"]) == ["A2", "B"]
    assert m.frames["F1"].modifiers == new and m.frames["F0"].modifiers == (1.0,) * 8
    m.set_property_set("frame_releases", "Pin", (FREE6, PIN))
    AS.give(m, "frame_releases", ["F0"], m.property_sets["frame_releases"]["Pin"])
    assert m.frames["F0"].release_j == PIN and AS.set_text("frame_releases", (FREE6, PIN)) == "end j: M2, M3"
