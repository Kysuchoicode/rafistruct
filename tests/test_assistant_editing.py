"""Changes that an assistant proposes and the user approves.

References: statics of a simply supported beam (M = w L^2 / 8), and the tip of a cantilever, P L^3 / (3 E I) + P L / (G As)
(Timoshenko beam; S. Timoshenko, Strength of Materials, Part I, 3rd ed., 1955, chapter on deflection due to shear).
"""
import copy

import pytest

from rafistruct import Model
from rafistruct.assistant import changes, editing, reading
from rafistruct.assistant.editing import APPLIED, DISCARDED, OUTDATED, REPLACED, WAITING, apply, discard, propose
from rafistruct.gui.document import Document
from rafistruct.gui.templates import frame_3d
from test_assistant_reading import L, W, _beams

E_, NU, B, H = 2.1e8, 0.3, 0.2, 0.4
BASE = [{"op": "set_material", "name": "S", "E": E_, "nu": NU},
        {"op": "set_section", "name": "R", "material": "S", "shape": "rectangle", "dimensions": {"depth": H, "width": B}},
        {"op": "set_load_case", "name": "G", "self_weight": 0}]


def _empty():
    return Document(Model("New", units="kN-m"))


def _reactions(doc, case):
    return doc.analysis.base_reaction(case)[:3]


# --- models built through the operations ------------------------------------------------------
def test_beam_from_nothing_matches_statics():
    doc = _empty()
    p = propose(doc, "Beam", [*BASE,
                {"op": "add_frames", "section": "R", "lines": [[0, 0, 0, L, 0, 0]], "tag": "beam"},
                {"op": "set_supports", "points": [[0, 0, 0]], "restrained": ["UX", "UY", "UZ", "RX"]},
                {"op": "set_supports", "points": [[L, 0, 0]], "restrained": ["UY", "UZ"]},
                {"op": "load_frames", "case": "G", "mode": "add", "frames": ["@beam"], "direction": "Gravity", "value": W}])
    assert not p.new_problems and not doc.model.frames
    apply(doc, p)
    doc.run_analysis()
    name, = doc.model.frames
    assert doc.analysis.frame_forces_at("G", name, 0.5)[5] == pytest.approx(W * L ** 2 / 8, rel=1e-9)
    assert _reactions(doc, "G") == pytest.approx([0.0, 0.0, W * L], rel=1e-9, abs=1e-9 * W * L)
    assert not doc.model.groups                 # the tag was only for the proposal


def test_cantilever_with_node_load_matches_the_closed_form():
    doc, P = _empty(), 7.0
    apply(doc, propose(doc, "Cantilever", [*BASE,
          {"op": "add_frames", "section": "R", "lines": [[0, 0, 0, L, 0, 0]]},
          {"op": "set_supports", "points": [[0, 0, 0]], "restrained": ["UX", "UY", "UZ", "RX", "RY", "RZ"]},
          {"op": "load_nodes", "case": "G", "mode": "add", "points": [[L, 0, 0]], "FZ": -P}]))
    doc.run_analysis()
    tip = doc.model.find_node(L, 0, 0)
    inertia, shear = B * H ** 3 / 12, 5 / 6 * B * H
    expected = -(P * L ** 3 / (3 * E_ * inertia) + P * L / (E_ / (2 * (1 + NU)) * shear))
    assert doc.analysis.displacement("G", tip)[2] == pytest.approx(expected, rel=1e-9)
    assert _reactions(doc, "G") == pytest.approx([0.0, 0.0, P], rel=1e-9, abs=1e-9 * P)


def test_storeys_by_copy_equal_the_template():
    """A storey drawn once and copied twice has the same members and total load as the frame drawn by the template."""
    want = frame_3d(1, 6.0, 1, 5.0, 3, 3.6)
    doc = Document(copy.deepcopy(want.model))
    doc.delete([("frame", n) for n in doc.model.frames])
    C = [(x, y) for x in (0, 6) for y in (0, 5)]
    apply(doc, propose(doc, "Frame", [
        {"op": "add_frames", "section": "COL40x40", "lines": [[x, y, 0, x, y, 3.6] for x, y in C], "tag": "c"},
        {"op": "add_frames", "section": "BEAM30x60", "lines": [[0, y, 3.6, 6, y, 3.6] for y in (0, 5)]
         + [[x, 0, 3.6, x, 5, 3.6] for x in (0, 6)], "tag": "b"},
        {"op": "copy_elements", "frames": ["@c", "@b"], "step": [0, 0, 3.6], "copies": 2},
        {"op": "set_supports", "points": [[x, y, 0] for x, y in C], "restrained": ["UX", "UY", "UZ", "RX", "RY", "RZ"]}]))

    def members(d):
        at = d.model.nodes
        return sorted((f.section, *sorted(tuple(round(v, 9) for v in at[n].xyz) for n in (f.node_i, f.node_j)))
                      for f in d.model.frames.values())
    assert members(doc) == members(want)
    doc.run_analysis()
    volume = 4 * 3 * 3.6 * 0.4 * 0.4 + 3 * 2 * (6 + 5) * 0.3 * 0.6
    assert _reactions(doc, "DEAD")[2] == pytest.approx(25.0 * volume, rel=1e-9)


# --- nothing changes without Apply, and Undo takes everything back ------------------------------
def test_only_apply_changes_the_model_and_undo_is_one_step():
    doc = _beams()
    doc.grid.normalize()                        # as after opening a file
    doc.locked = True
    before = doc._state()
    seen = []
    doc.listeners.append(seen.append)
    answer = reading.call(doc, "propose_changes", {"title": "More load", "operations": [
        {"op": "load_frames", "case": "G", "mode": "replace", "frames": ["B1", "B2"], "direction": "Gravity", "value": 5},
        {"op": "assign_frames", "frames": ["B1"], "angle": 90},
        {"op": "set_combination", "name": "U", "factors": [{"case": "G", "factor": 1.35}], "basis": "EN1990"}]})
    assert answer["status"] == WAITING and "NOT changed" in answer["note"]
    assert doc._state() == before and doc.analysis is not None and doc.locked and not doc.can_undo()
    assert seen == ["proposal"]
    apply(doc, doc.proposal)
    assert doc.analysis is None and not doc.locked
    assert reading.call(doc, "proposal_status")["status"] == APPLIED
    assert [x.value for x in doc.model.load_cases["G"].distributed] == [5.0, 5.0] and doc.model.frames["B1"].angle == 90.0
    doc.undo()
    assert doc._state() == before and not doc.can_undo()


def test_no_tool_applies_a_proposal():
    assert [n for n, t in reading.TOOLS.items() if not t.read_only] == ["propose_changes"]
    doc = _beams()
    before = doc._state()
    propose(doc, "x", [{"op": "delete_elements", "frames": ["B1"]}])
    for name, arguments in (("proposal_status", {}), ("model_overview", {}), ("check_model", {}), ("select_elements", {"frames": ["B1"]})):
        reading.call(doc, name, arguments)
    assert doc._state() == before and doc.proposal.status == WAITING


def test_discarded_outdated_and_replaced_proposals_cannot_be_applied():
    doc = _beams()
    ops = [{"op": "assign_frames", "frames": ["B1"], "angle": 90}]
    first = propose(doc, "first", ops)
    second = propose(doc, "second", ops)
    assert first.status == REPLACED
    with pytest.raises(ValueError, match="replaced"):
        apply(doc, first)
    with doc.edit():
        doc.model.frames["B2"].angle = 10.0
    assert reading.call(doc, "proposal_status")["status"] == OUTDATED
    with pytest.raises(ValueError, match="out of date"):
        apply(doc, second)
    assert doc.model.frames["B1"].angle == 0.0
    doc.undo()                                  # the model is again the one that the proposal was made for
    assert second.status_now(doc) == WAITING
    discard(doc, second)
    with pytest.raises(ValueError, match="discarded"):
        apply(doc, second)
    assert reading.call(doc, "proposal_status")["status"] == DISCARDED


def test_a_failing_operation_leaves_no_proposal():
    doc = _beams()
    before = doc._state()
    with pytest.raises(ValueError, match=r"Operation 2 \(assign_frames\).*'B9'"):
        propose(doc, "x", [{"op": "delete_elements", "frames": ["B1"]}, {"op": "assign_frames", "frames": ["B9"], "angle": 1}])
    assert doc.proposal is None and doc._state() == before


def test_run_alone_keeps_the_model_and_its_undo():
    doc = _beams(run=False)
    p = propose(doc, "Run", run=editing.ANALYSIS)
    assert not p.changes and p.run == "analysis"
    apply(doc, p)
    assert p.status == APPLIED and not doc.can_undo() and doc.analysis is None      # the interface runs it after Apply


# --- the table shows what really changes ----------------------------------------------------------
def _rows(p):
    return {(c.action, c.what): c for c in p.changes}


def test_divided_frame_is_in_the_table():
    """A column drawn to the middle of a beam divides the beam: the user sees it although nobody said so."""
    doc = _beams(run=False)
    p = propose(doc, "Column", [{"op": "add_frames", "section": "R", "lines": [[L / 2, 5, 0, L / 2, 5, -3]], "tag": "col"},
                                {"op": "assign_frames", "frames": ["@col"], "angle": 30}])
    rows = {}
    for c in p.changes:
        rows.setdefault((c.action, c.what), []).append(c)
    assert rows["Delete", "Frame"][0].names == ("B1",)
    added = {c.text: c.names for c in rows["Add", "Frame"]}
    assert len(added["section R; angle 30"]) == 1 and len(added["section R"]) == 2       # the tag holds the column only
    assert {a: {k: len(x) for k, x in kinds.items()} for a, kinds in p.preview.items()} == {
        "Add": {"node": 2, "frame": 3}, "Delete": {"frame": 1}}


def test_table_names_old_and_new_values():
    doc = _beams(run=False)
    p = propose(doc, "x", [
        {"op": "set_section", "name": "R", "material": "S", "shape": "rectangle", "dimensions": {"depth": 0.5, "width": 0.2}},
        {"op": "set_supports", "nodes": ["C1"], "restrained": ["UZ"]},
        {"op": "remove_loads", "case": "G", "frames": ["B2"]}])
    rows = _rows(p)
    assert "A: 0.08 -> 0.1" in rows["Change", "Frame section"].text
    assert rows["Change", "Node"].text == "restraint: UY UZ -> UZ"
    lost = rows["Delete", "Distributed load on frame"]
    assert lost.names == ("B2",) and lost.text == "case G: direction Gravity, value 20"
    assert len(p.preview["Change"]["frame"]) == 1


def test_every_part_of_a_model_is_compared():
    """A difference in any entry of the model file gives a row, also in a part that has no operation."""
    a = frame_3d(1, 6.0, 1, 5.0, 1, 3.0, True, 1).model.to_dict()
    assert changes.compare(a, copy.deepcopy(a)) == []
    for key, v in a.items():
        b = copy.deepcopy(a)
        if isinstance(v, list) and v and isinstance(v[0], dict):
            del b[key][0]
        elif isinstance(v, list):
            b[key] = [*v, {"name": "Q", "frame": "F1", "shell": "S1"}]
        elif isinstance(v, dict):
            b[key] = {**v, "Q": {"x": 1.0}}
        else:
            b[key] = "Q"
        assert changes.compare(a, b), key


# --- wrong operations -------------------------------------------------------------------------------
@pytest.mark.parametrize("operation, text", [
    ({"op": "save"}, "no operation 'save'"),
    ({"op": "assign_frames"}, "'frames' is missing"),
    ({"op": "assign_frames", "frames": ["B1"]}, "give section"),
    ({"op": "assign_frames", "frames": ["B1"], "colour": 1}, "unknown argument 'colour'"),
    ({"op": "assign_frames", "frames": ["B1"], "angle": "90"}, "of type number"),
    ({"op": "assign_frames", "frames": ["B1"], "angle": float("nan")}, "of type number"),
    ({"op": "assign_frames", "frames": ["@new"], "angle": 1}, "no tag '@new'"),
    ({"op": "add_frames", "section": "R", "lines": [[0, 0, 0, 1, 1]]}, "must have 6 entries"),
    ({"op": "add_frames", "section": "R", "lines": [[0, 5, 0, L, 5, 0]]}, "already a frame"),
    ({"op": "add_frames", "section": "Q", "lines": [[0, 0, 0, 1, 1, 1]]}, "no frame section 'Q'"),
    ({"op": "set_material", "name": "New", "nu": 0.2}, "needs E"),
    ({"op": "set_material", "name": "S", "E": -1}, "E must be greater than 0"),
    ({"op": "set_section", "name": "N", "material": "S", "shape": "circle", "dimensions": {"depth": 1}}, "needs the dimensions diameter"),
    ({"op": "set_supports", "points": [[9, 9, 9]], "restrained": []}, "no node at"),
    ({"op": "load_frames", "case": "Q", "mode": "add", "frames": ["B1"], "direction": "Z", "value": 1}, "no load case 'Q'"),
    ({"op": "load_frames", "case": "G", "mode": "add", "frames": ["B1"], "direction": "down", "value": 1}, "must be one of"),
    ({"op": "set_combination", "name": "U", "factors": [{"case": "U", "factor": 1}]}, "no other case"),
    ({"op": "delete_definitions", "kind": "load case", "names": ["G"]}, "is used by U, ENV"),
    ({"op": "delete_definitions", "kind": "frame section", "names": ["R"]}, "is used by B1, B2"),
    ({"op": "delete_elements"}, "give nodes, frames or shells"),
    ({"op": "remove_loads", "case": "G", "nodes": ["A1"]}, "change nothing")])
def test_wrong_operations_are_named(operation, text):
    doc = _beams(run=False)
    before = doc._state()
    with pytest.raises(ValueError, match=text):
        propose(doc, "x", [operation])
    assert doc._state() == before


def test_new_problems_are_told():
    doc = _beams(run=False)
    answer = reading.call(doc, "propose_changes", {"title": "x", "operations": [
        {"op": "set_supports", "nodes": ["A1", "A2", "C1", "C2"], "restrained": []}]})
    assert any("restraint" in x for x in answer["new_problems"])


def test_library_section_needs_declared_units():
    doc = _beams(run=False)
    doc.model.units = None
    with pytest.raises(ValueError, match="units of the model are not declared"):
        propose(doc, "x", [{"op": "set_section", "name": "N", "material": "S", "library": "HE200B"}])
