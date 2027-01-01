"""Merge, align, join and divide in the interface, snapping, selection and hidden objects (ROADMAP 13.8).

References: a beam entered as one frame, against the same beam divided and joined again; closed forms of beams;
positions and counts by geometry.
"""
import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section
from rafistruct.gui import editing as ED, selecting as SE, snapping as SN
from rafistruct.gui.display import DisplayOptions, frame_assign_text, shell_assign_text
from rafistruct.gui.document import Document
from rafistruct.model import FrameDesign

L, E, B, D = 6.0, 3e7, 0.3, 0.6


def _model():
    m = Model("edit")
    m.add_material(Material("C", E, 0.2, 25.0))
    m.add_material(Material("S", 2e8, 0.3, 78.5))
    m.add_section(Section.rectangle("BM", "C", D, B))
    m.add_section(Section.rectangle("COL", "S", 0.4, 0.4))
    m.add_shell_section("SL", "C", 0.2, "thin")
    m.add_load_case("Q")
    return m


def _beam():
    m = _model()
    m.add_node("A", 0, 0, 0, restraint=(True, True, True, True, False, False))
    m.add_node("B", L, 0, 0, restraint=(False, True, True, False, False, False))
    m.add_frame("F", "A", "B", "BM")
    return Document(m)


def _state(doc):
    d = doc.model.to_dict()
    return {k: v for k, v in d.items() if k != "name"}


def _equilibrium(a, downward):
    """Total reaction = total load, given as its known sum."""
    assert np.allclose(a.base_reaction("Q")[:3], (0, 0, downward), rtol=1e-9, atol=1e-9 * downward)


# --- join --------------------------------------------------------------------------------------------------------
def test_divide_and_join_gives_the_entered_beam_back():
    """Every load, the group and the design data return to the values of the beam that was never divided."""
    doc = _beam()
    m = doc.model
    m.add_distributed_load("Q", "F", "Gravity", 10.0)
    m.add_distributed_load("Q", "F", "Gravity", 0.0, 0.0, 1.0, value_end=12.0)
    m.add_distributed_load("Q", "F", "2", 3.0, 0.5, 4.5, relative=False, value_end=9.0)
    m.add_point_load("Q", "F", "Gravity", 20.0, 2.5, relative=False)
    m.add_frame_temperature("Q", "F", 15.0, 0.0, 2.0)
    m.add_group("G")
    m.assign_to_group("G", "frames", ["F"])
    m.set_frame_design("F", FrameDesign(k_major=0.8, l_ltb=0.5, member_type="beam"))
    before, loads = _state(doc), Analysis(m).run().frame_forces("Q", "F", 7)[1]
    with doc.edit():
        pieces = doc.divide_frame("F", 5)
    with doc.edit():
        new, reasons = ED.join_frames(doc, pieces)
    assert (new, reasons) == (["F"], [])
    after = _state(doc)
    old, now = before["load_cases"], after["load_cases"]
    for key in before:
        if key != "load_cases":
            assert after[key] == before[key], key
    assert str(now).count("'frame': 'F'") == str(old).count("'frame': 'F'") == 5       # as many loads as before
    a = Analysis(doc.model).run()
    assert np.allclose(a.frame_forces("Q", "F", 7)[1], loads, rtol=1e-9, atol=1e-8)
    _equilibrium(a, 10 * L + 12 * L / 2 - (3 + 9) / 2 * 4 + 20)     # local axis 2 points upwards


def test_joined_beam_matches_closed_form():
    """Three frames drawn one after the other, joined: M = w L^2/8 at the middle."""
    m = _model()
    for k in range(4):
        m.add_node(f"N{k}", 2.0 * k, 0, 0)
    m.nodes["N0"].restraint, m.nodes["N3"].restraint = (True, True, True, True, False, False), (False, True, True) + (False,) * 3
    for k in range(3):
        m.add_frame(f"F{k + 1}", f"N{k}", f"N{k + 1}", "BM")
        m.add_distributed_load("Q", f"F{k + 1}", "Gravity", 10.0)
    doc = Document(m)
    with doc.edit():
        assert ED.join_frames(doc, ["F1", "F2", "F3"]) == (["F1"], [])
    m = doc.model
    assert list(m.nodes) == ["N0", "N3"] and len(m.load_cases["Q"].distributed) == 1
    a = Analysis(m).run()
    assert np.isclose(a.frame_forces_at("Q", "F1", 0.5)[5], 10 * L ** 2 / 8, rtol=1e-9)
    _equilibrium(a, 10 * L)


def _two(change=None):
    doc = _beam()
    with doc.edit():
        doc.divide_frame("F", 2)
    if change:
        with doc.edit():
            change(doc, doc.model)
    return doc


def _support(doc, m):
    m.nodes["N3"].restraint = PINNED


def _other_frame(doc, m):
    doc.add_frame((L / 2, 0, 0), (L / 2, 2, 0), "BM")


@pytest.mark.parametrize("change, reason", [
    (_support, "has a support"),
    (_other_frame, "another frame"),
    (lambda d, m: m.add_nodal_load("Q", "N3", FZ=-1.0), "has a load"),
    (lambda d, m: setattr(m.frames["F-2"], "section", "COL"), "different sections"),
    (lambda d, m: setattr(m.frames["F-2"], "angle", 90.0), "local axis angles"),
    (lambda d, m: setattr(m.frames["F-1"], "release_j", (False,) * 5 + (True,)), "released"),
    (lambda d, m: d.set_modifiers(["F-1"], (1, 1, 1, 1, 0.5, 0.5, 1, 1)), "property modifiers"),
    (lambda d, m: m.set_frame_tc_limits("F-1", 0.0), "limits"),
    (lambda d, m: d.set_line_springs(["F-1", "F-2"], {"Z": 100.0}), "line springs"),
    (lambda d, m: m.add_frame_temperature("Q", "F-1", 5.0), "temperature"),
    (lambda d, m: m.set_frame_design("F-1", FrameDesign(k_major=0.7)), "design data"),
    (lambda d, m: m.set_end_offsets("F-1", 0.0, 0.2, 1.0), "end offset"),
    (lambda d, m: d.model.__setattr__("frames", {**m.frames, "F-2": type(m.frames["F-2"])("F-2", "B", "N3", "BM")}),
     "opposite"),
    (lambda d, m: (m.add_group("G"), m.assign_to_group("G", "frames", ["F-1"])), "group"),
])
def test_frames_that_are_not_one_member_are_left(change, reason):
    doc = _two(change)
    before = _state(doc)
    with doc.edit():
        new, reasons = ED.join_frames(doc, ["F-1", "F-2"])
    assert new == [] and len(reasons) == 1 and reason in reasons[0], reasons
    assert _state(doc) == before


def test_corner_is_not_joined():
    doc = _beam()
    with doc.edit():
        doc.add_frame((L, 0, 0), (L, 0, 3), "BM")
    with doc.edit():
        new, reasons = ED.join_frames(doc, list(doc.model.frames))
    assert new == []


def test_unbraced_length_never_becomes_shorter():
    """Two frames with ratio 1 (their own length) become one member with ratio 1: the full length."""
    doc = _two(lambda d, m: [m.set_frame_design(f, FrameDesign(k_major=0.9)) for f in ("F-1", "F-2")])
    with doc.edit():
        new, _ = ED.join_frames(doc, ["F-1", "F-2"])
    d = doc.model.frame_design[new[0]]
    assert (d.l_major, d.l_minor, d.l_ltb, d.k_major) == (1.0, 1.0, 1.0, 0.9)


# --- merge, align ------------------------------------------------------------------------------------------------
def test_merge_nodes_connects_frames_that_almost_meet():
    """Cantilever of two frames with a gap of 5 mm: connected after the merge, M = P L at the support."""
    m = _model()
    for n, x in (("A", 0.0), ("B", 3.0), ("C", 3.005), ("D", 6.0)):
        m.add_node(n, x, 0, 0)
    m.nodes["A"].restraint = FIXED
    m.add_frame("F1", "A", "B", "BM")
    m.add_frame("F2", "C", "D", "BM")
    m.add_nodal_load("Q", "D", FZ=-10.0)
    doc = Document(m)
    with doc.edit():
        assert ED.merge_nodes(doc, list(m.nodes), 0.01) == 1
    m = doc.model
    assert len(m.nodes) == 3 and m.frames["F1"].node_j == m.frames["F2"].node_i
    a = Analysis(m).run()
    assert np.isclose(abs(a.support_reaction("Q", "A")[4]), 60.0, rtol=1e-9)
    _equilibrium(a, 10.0)
    with doc.edit():
        assert ED.merge_nodes(doc, list(m.nodes), 0.01) == 0
    with pytest.raises(ValueError, match="greater than 0"):
        ED.merge_nodes(doc, list(m.nodes), 0.0)


def test_merge_keeps_the_supported_node():
    m = _model()
    m.add_node("A", 0, 0, 0)
    m.add_node("S", 0.004, 0, 0, restraint=FIXED)
    m.add_node("B", 3, 0, 0)
    m.add_node("T", 0.004, 0, -2)
    m.add_frame("F1", "A", "B", "BM")
    m.add_frame("F2", "S", "T", "BM")
    doc = Document(m)
    with doc.edit():
        ED.merge_nodes(doc, ["A", "S"], 0.01)
    assert "A" not in doc.model.nodes and doc.model.frames["F1"].node_i == "S"


def test_merge_that_would_collapse_a_frame_changes_nothing():
    doc = _two()
    before = _state(doc)
    with pytest.raises(ValueError, match="zero length"):
        with doc.edit():
            ED.merge_nodes(doc, list(doc.model.nodes), 3.5)
    assert _state(doc) == before


def test_align():
    m = _model()
    for k, p in enumerate(((0, 0, 0), (2, 0.1, 0.02), (4, -0.1, 0.01), (6, 0, 3))):
        m.add_node(f"N{k}", *p)
    for k in range(3):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", "BM")
    doc = Document(m)
    with doc.edit():
        rep = ED.align_nodes(doc, ["N1", "N2"], 1, 0.0)
    assert rep.moved == 2 and [doc.model.nodes[n].y for n in ("N1", "N2")] == [0.0, 0.0]
    with doc.edit():
        rep = ED.align_nodes(doc, list(doc.model.nodes), None)
    X = np.array([n.xyz for n in doc.model.nodes.values()])
    assert np.allclose(np.cross(X[1:3] - X[0], X[3] - X[0]), 0.0, atol=1e-12)
    assert tuple(X[0]) == (0, 0, 0) and tuple(X[3]) == (6, 0, 3) and rep.moved == 2
    # nearest point of the line: (p . e) e, by hand geometry for N1 = (2, 0, 0.02)
    e = np.array([6, 0, 3]) / np.sqrt(45)
    assert np.allclose(X[1], (np.array([2, 0, 0.02]) @ e) * e)


# --- crossings ---------------------------------------------------------------------------------------------------
def test_divide_at_crossings_makes_a_grillage():
    """Two equal simply supported beams that cross at their middles share a load P there: P/4 at each end."""
    m = _model()
    for n, p in (("A", (0, 3, 0)), ("B", (6, 3, 0)), ("C", (3, 0, 0)), ("D", (3, 6, 0))):
        m.add_node(n, *p, restraint=PINNED)
    m.add_frame("X", "A", "B", "BM")
    m.add_frame("Y", "C", "D", "BM")
    doc = Document(m)
    with doc.edit():
        assert ED.divide_at_crossings(doc, ["X", "Y"]) == (2, 1)
    m = doc.model
    assert len(m.frames) == 4 and len(m.nodes) == 5
    m.add_nodal_load("Q", m.find_node(3, 3, 0), FZ=-100.0)
    a = Analysis(m).run()
    assert np.allclose([a.support_reaction("Q", n)[2] for n in "ABCD"], 25.0, rtol=1e-9)
    _equilibrium(a, 100.0)
    with doc.edit():
        assert ED.divide_at_crossings(doc, list(m.frames)) == (0, 0)


def test_crossings_geometry():
    P = np.array([[(0, 0, 0), (4, 0, 0)], [(2, -1, 0), (2, 1, 0)],          # cross at (2, 0, 0)
                  [(1, 0, 0), (1, 0, 3)],                                   # touches the first at (1, 0, 0)
                  [(3, -1, 0.5), (3, 1, 0.5)],                              # passes above
                  [(0, 0, 0), (0, 2, 0)],                                   # shares an end: no crossing
                  [(1, 0, 0), (3, 0, 0)]], float)                           # on the first: parallel, no crossing
    got = {tuple(np.round(p, 9)) for p in ED.crossings(P[:5], 1e-6)}
    assert got == {(2, 0, 0), (1, 0, 0)}
    assert len(ED.crossings(P[[0, 5]], 1e-6)) == 0


# --- snapping ----------------------------------------------------------------------------------------------------
def test_snap_points():
    S = np.array([[(0, 0, 0), (4, 0, 0)], [(2, -1, 0), (2, 3, 0)]], float)
    pts = dict(SN.fixed_points(S, ("middles", "crossings"), 1e-6))
    assert np.allclose(pts["middles"], [(2, 0, 0), (2, 1, 0)]) and np.allclose(pts["crossings"], [(2, 0, 0)])
    assert np.allclose(SN.perpendicular_points(S, (1, 2, 0), 1e-6), [(1, 0, 0), (2, 2, 0)])
    assert len(SN.perpendicular_points(S[:1], (5, 2, 0), 1e-6)) == 0            # beyond the end
    # seen along -Z from above (3, 0.1): the point (3, 0, 0) of the first frame
    assert np.allclose(SN.nearest_on_line(*S[0], np.array([3, 0.1, 9.0]), np.array([0, 0, -1.0])), (3, 0, 0))
    # seen obliquely, the line of sight through (1, 0, 0) meets it there
    assert np.allclose(SN.nearest_on_line(*S[0], np.array([1, 5, 5.0]), np.array([0, -1, -1.0])), (1, 0, 0))


# --- selection, hidden objects -----------------------------------------------------------------------------------
def _storey():
    m = _model()
    doc = Document(m)
    with doc.edit():
        for x, y in ((0, 0), (4, 0), (4, 4), (0, 4)):
            doc.add_frame((x, y, 0), (x, y, 3), "COL")
        doc.add_frame((0, 0, 3), (4, 0, 3), "BM")
        doc.add_frame((0, 0, 0), (4, 0, 3), "BM")
        doc.add_shell([(0, 0, 3), (4, 0, 3), (4, 4, 3), (0, 4, 3)], "SL")
        doc.add_shell([(0, 4, 0), (4, 4, 0), (4, 4, 3), (0, 4, 3)], "SL")
        m = doc.model
        m.add_link_property("K", (True,) + (False,) * 5, (1.0,) + (0.0,) * 5)
        m.add_link("L1", m.find_node(0, 0, 0), None, "K")
    return doc


@pytest.mark.parametrize("key, count", [
    (("vertical", ""), 4), (("horizontal", ""), 1), (("inclined", ""), 1), (("material", "C"), 4), (("material", "S"), 4),
    (("slabs", ""), 1), (("walls", ""), 1), (("level", 3.0), 4 + 1 + 1), (("level", 0.0), 4 + 1),
    (("link_property", "K"), 1), (("frame_section", "COL"), 4), (("all", "node"), 8)])
def test_find(key, count):
    doc = _storey()
    assert key in [k for _, k in SE.choices(doc.model)]
    got = SE.find(doc.model, [key])
    assert len(got) == count and all(doc.exists(o) for o in got)


def test_hidden_objects():
    doc = _storey()
    m = doc.model
    beam = next(("frame", n) for n, f in m.frames.items() if f.section == "BM" and
                m.nodes[f.node_i].z == m.nodes[f.node_j].z)
    left = SE.all_objects(m) - SE.hidden_by_only(m, {beam})
    f = m.frames[beam[1]]
    assert left == {beam, ("node", f.node_i), ("node", f.node_j)}
    cols = SE.find(m, [("vertical", "")])
    hidden = SE.hidden_by_removal(m, set(), cols)
    # the nodes at the feet of three columns still hold the brace, the wall and the link; one column stands alone
    assert hidden - cols == {("node", m.find_node(4, 0, 0))}
    assert SE.hidden_by_removal(m, hidden, SE.all_objects(m)) == SE.all_objects(m)


def test_previous_selection():
    doc = _storey()
    a, b, c = [("frame", n) for n in list(doc.model.frames)[:3]]
    assert not doc.previous_selection()
    for new in ({a}, {a, b}, set(), {c}):
        doc.selection = set(new)
        doc.notify("selection")
    assert doc.previous_selection() and doc.selection == {a, b}
    assert doc.previous_selection() and doc.selection == {c}
    with doc.edit():
        doc.delete([a, b])
    assert not doc.previous_selection() and doc.selection == {c}


def test_single_node_stays_until_the_analysis():
    doc = _beam()
    with doc.edit():
        n = doc.add_node((1, 1, 1))
        mid = doc.add_node((2, 0, 0))
    assert len(doc.model.frames) == 2 and mid in doc.used_nodes()       # a node on a frame divides it
    with doc.edit():
        doc.delete([("frame", "F-1")])
    assert n in doc.model.nodes and "A" not in doc.model.nodes
    with doc.edit():
        doc.delete([("node", n)])
    assert n not in doc.model.nodes


def test_assigned_values_as_text():
    doc = _storey()
    m, o = doc.model, DisplayOptions(frame_modifiers=True, frame_limits=True, frame_springs=True, shell_modifiers=True,
                                     shell_springs=True)
    f, s = list(m.frames)[0], list(m.shells)[0]
    assert frame_assign_text(m, f, o) == "" and shell_assign_text(m, s, o) == ""
    doc.set_modifiers([f], (1, 1, 1, 1, 0.35, 0.35, 1, 1))
    m.set_frame_tc_limits(f, 0.0)
    doc.set_line_springs([f], {"Z": 200.0})
    m.set_shell_modifiers(s, (1, 1, 1, 0.25, 0.25, 0.25, 1, 1, 1, 1))
    doc.set_area_springs([s], {"3": 5000.0})
    assert frame_assign_text(m, f, o) == "I2=0.35, I3=0.35, C max 0, kZ=200"
    assert shell_assign_text(m, s, o) == "m11=0.25, m22=0.25, m12=0.25, k3=5000"
    assert frame_assign_text(m, f, DisplayOptions()) == ""
