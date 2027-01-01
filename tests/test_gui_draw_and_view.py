"""Quick drawing, templates in the open model, reshape, measure, limits and saved views (ROADMAP 16.2). No screen is needed.

References: plane geometry, closed forms of beams and trusses (statics), and the same structure entered member by member.
"""
import json
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis
from rafistruct.gui import drawing_tools as DT, named_views as NV, templates as T, transform as TR, units as GU
from rafistruct.gui.display import DisplayOptions
from rafistruct.gui.document import Document, Grid

PLAN = np.array([[0, 0, 3], [6, 0, 3], [6, 4, 3], [0, 4, 3]], float)        # 6 along X, 4 along Y
WALL = np.array([[0, 0, 0], [6, 0, 0], [6, 0, 4], [0, 0, 4]], float)        # 6 wide, 4 high


def _points(lines):
    return [[tuple(np.round(p, 12)) for p in line] for line in lines]


def _balance(a: Analysis, case: str, load):
    """Total of the support forces against the load applied (FX, FY, FZ)."""
    m = a.model
    total = sum(a.support_reaction(case, n)[:3] for n in m.nodes if any(m.nodes[n].restraint))
    assert np.linalg.norm(total + np.array(load)) <= 1e-9 * np.linalg.norm(load)


# --- secondary beams ---------------------------------------------------------------------------------------------
def test_secondary_beams_by_number():
    assert _points(DT.secondary_beams(PLAN, "X", number=1)) == [[(0, 2, 3), (6, 2, 3)]]
    assert _points(DT.secondary_beams(PLAN, "Y", number=2)) == [[(2, 0, 3), (2, 4, 3)], [(4, 0, 3), (4, 4, 3)]]
    assert _points(DT.secondary_beams(PLAN, "short", number=2)) == _points(DT.secondary_beams(PLAN, "Y", number=2))
    turned = PLAN[[0, 3, 2, 1]]         # the cell given with Y first is another cell: 4 along its first axis
    assert _points(DT.secondary_beams(turned, "short", number=1)) == [[(3, 0, 3), (3, 4, 3)]]


@pytest.mark.parametrize("spacing, n", [(1.0, 5), (1.5, 3), (2.0, 2), (2.5, 2), (3.0, 1), (5.9, 1), (6.0, 0), (9.0, 0)])
def test_secondary_beams_by_spacing(spacing, n):
    """n beams divide 6 into n + 1 parts, none larger than the spacing, and n - 1 beams would not do."""
    lines = DT.secondary_beams(PLAN, "Y", spacing=spacing)
    assert len(lines) == n and 6 / (n + 1) <= spacing * (1 + 1e-9) and (n == 0 or 6 / n > spacing)


@pytest.mark.parametrize("spacing, text", [(0.0, "greater than 0"), (-1.0, "greater than 0"), (0.002, "unit of the spacing")])
def test_impossible_spacing(spacing, text):
    with pytest.raises(ValueError, match=text):
        DT.secondary_beams(PLAN, "Y", spacing=spacing)


def _floor() -> Document:
    doc = T.blank(Grid.from_spacing(1, 6.0, 1, 4.0, 1, 3.0))
    with doc.edit():
        for a, b in zip(PLAN, np.roll(PLAN, -1, axis=0)):
            doc.add_frame(a, b, "BEAM30x60")
        for p in PLAN:
            doc.model.nodes[doc.node_at(p)].restraint = FIXED
    return doc


def test_secondary_beams_are_joined_to_the_main_beams():
    """Pinned secondary beam of 4 with 12 per length: M = q L^2 / 8 = 24 at the middle, no moment at the ends, and its
    reactions reach the supports through the main beams."""
    doc = _floor()
    with doc.edit():
        drawn = DT.draw_members(doc, DT.secondary_beams(PLAN, "Y", number=1), "BEAM30x60", pinned=True)
        name, = drawn.frames
        doc.model.load_cases["LIVE"].self_weight = 0.0
        doc.model.add_distributed_load("LIVE", name, "Gravity", 12.0)
    m = doc.model
    assert len(m.frames) == 4 + 2 + 1 and not drawn.loose        # both beams along X are in two parts
    assert not m.nodes_inside_frames(None, None, 1e-9)
    a = doc.run_analysis(["LIVE"])
    f = [a.frame_forces_at("LIVE", name, x) for x in (0.0, 0.5, 1.0)]
    assert abs(f[1][5]) == pytest.approx(24.0, rel=1e-9)
    assert abs(f[0][5]) < 1e-9 and abs(f[2][5]) < 1e-9
    _balance(a, "LIVE", (0, 0, -48.0))


def test_continuous_ends_and_existing_lines():
    doc = _floor()
    lines = DT.secondary_beams(PLAN, "Y", number=1)
    with doc.edit():
        first = DT.draw_members(doc, lines, "BEAM30x60", pinned=False)
        again = DT.draw_members(doc, lines, "BEAM30x60", pinned=False)
    f = doc.model.frames[next(iter(first.frames))]
    assert not any(f.release_i) and not any(f.release_j)
    assert again.frames == set() and again.loose == []


# --- braces ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kind, lines", [
    ("x", [[(0, 0, 0), (6, 0, 4)], [(6, 0, 0), (0, 0, 4)]]),
    ("v", [[(0, 0, 4), (3, 0, 0)], [(6, 0, 4), (3, 0, 0)]]),
    ("inverted", [[(0, 0, 0), (3, 0, 4)], [(6, 0, 0), (3, 0, 4)]])])
def test_shapes_of_braces(kind, lines):
    assert _points(DT.braces(WALL, kind)) == lines


def test_unknown_brace():
    with pytest.raises(ValueError, match="'k'"):
        DT.braces(WALL, "k")


@pytest.mark.parametrize("kind, frames, loose", [("x", 2, 0), ("v", 2, 1), ("inverted", 2, 0)])
def test_braces_in_a_portal(kind, frames, loose):
    """A V in the lowest storey meets no beam at its foot: that node is reported. An inverted V divides the beam."""
    doc = T.frame_2d(1, 6.0, 1, 4.0)
    with doc.edit():
        drawn = DT.draw_members(doc, DT.braces(WALL, kind), "BEAM30x60", pinned=True)
    m = doc.model
    assert len(drawn.frames) == frames and len(drawn.loose) == loose
    assert all(m.frames[f].release_i == m.frames[f].release_j == T.PINNED_ENDS for f in drawn.frames)
    assert len(m.frames) == 3 + frames + (kind == "inverted")
    if loose:
        assert m.nodes[drawn.loose[0]].xyz == (3.0, 0.0, 0.0)
        assert f"node {drawn.loose[0]}" in drawn.text("braces")


def test_names_of_divided_frames():
    assert DT.origin("F3-1-2", {"F3", "F4"}) == "F3" and DT.origin("F3-1", {"F3-1", "F3"}) == "F3-1"
    assert DT.origin("F33", {"F3"}) is None and DT.origin("F4", {"F4"}) == "F4"


# --- templates in the open model ---------------------------------------------------------------------------------
SECTIONS = {"column": "COL40x40", "beam": "BEAM30x60", "slab": "SLAB150", "chord": "BEAM30x60", "web": "COL40x40"}


def _shape(doc, turn=lambda p: p):
    m = doc.model
    at = lambda n: tuple(np.round(turn(m.nodes[n].xyz), 6) + 0.0)
    return ({(frozenset((at(f.node_i), at(f.node_j))), f.section) for f in m.frames.values()},
            {frozenset(map(at, s.nodes)) for s in m.shells.values()},
            {(at(n.name), tuple(n.restraint)) for n in m.nodes.values() if any(n.restraint)})


def test_template_in_an_empty_model_is_the_new_model():
    new, doc = T.frame_3d(2, 6.0, 1, 5.0, 2, 3.0, slabs=True, mesh=2), T.blank(Grid())
    with doc.edit():
        rep = DT.add_template(doc, T.frame_3d_template(2, 6.0, 1, 5.0, 2, 3.0, True, 2), SECTIONS)
    assert _shape(doc) == _shape(new)
    assert (rep.frames, rep.shells, rep.supports, rep.standing) == (len(new.model.frames), len(new.model.shells), 6, 0)
    assert (doc.grid.x, doc.grid.y, doc.grid.z) == (new.grid.x, new.grid.y, new.grid.z)
    doc.undo()
    assert not doc.model.frames and doc.grid.x == [0.0]


@pytest.mark.parametrize("angle", [0.0, 90.0, 180.0, 270.0, 30.0])
def test_template_turned_and_moved(angle):
    t, doc, base = T.frame_2d_template(2, 6.0, 1, 3.0), T.blank(Grid()), T.blank(Grid())
    for d, args in ((base, {}), (doc, {"at": (10.0, -2.0, 1.0), "angle": angle})):
        with d.edit():
            DT.add_template(d, t, SECTIONS, **args)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    assert _shape(doc) == _shape(base, lambda p: np.array([c * p[0] - s * p[1] + 10, s * p[0] + c * p[1] - 2, p[2] + 1]))
    assert (len(doc.grid.x) > 1) == (angle != 30.0)


def test_template_on_a_building():
    """A second building on the roof of the first: no supports on it, and both together equal one building."""
    doc, whole = T.frame_3d(2, 6.0, 1, 5.0, 1, 3.0), T.frame_3d(2, 6.0, 1, 5.0, 3, 3.0)
    with doc.edit():
        rep = DT.add_template(doc, T.frame_3d_template(2, 6.0, 1, 5.0, 2, 3.0), SECTIONS, at=(0, 0, 3.0))
    assert (rep.supports, rep.standing) == (0, 6) and "6 base points" in rep.text()
    assert _shape(doc) == _shape(whole)
    assert doc.selection == {("frame", f) for f in list(doc.model.frames)[-rep.frames:]}


def test_column_of_a_template_on_the_middle_of_a_beam():
    doc = T.frame_2d(1, 6.0, 1, 3.0)
    with doc.edit():
        rep = DT.add_template(doc, T.frame_2d_template(1, 3.0, 1, 3.0), SECTIONS, at=(3.0, 0, 3.0))
    assert (rep.frames, rep.supports, rep.standing) == (3, 0, 2)     # the parts of the old beam are not counted
    assert len(doc.model.frames) == 3 + 1 + 3 and not doc.unconnected_nodes()


def test_new_grid_lines_keep_the_old_names():
    doc = T.blank(Grid.from_spacing(2, 6.0, 1, 5.0, 1, 3.0))
    with doc.edit():
        DT.add_template(doc, T.frame_2d_template(2, 3.0, 1, 3.0), SECTIONS, at=(0, -1.0, 0))
    assert dict(zip(doc.grid.x, doc.grid.x_labels)) == {0.0: "1", 3.0: "4", 6.0: "2", 12.0: "3"}
    assert dict(zip(doc.grid.y, doc.grid.y_labels)) == {-1.0: "C", 0.0: "A", 5.0: "B"}


def test_template_without_a_section():
    doc = T.blank(Grid())
    with pytest.raises(ValueError, match="slab"), doc.edit():
        DT.add_template(doc, T.frame_3d_template(1, 6.0, 1, 5.0, 1, 3.0, True, 1), {**SECTIONS, "slab": ""})
    assert not doc.model.nodes


@pytest.mark.parametrize("kind", T.TRUSS_KINDS)
def test_truss_in_a_space_model(kind):
    """Six panels of 2, height 2, 60 at the middle of the lower chord, held sideways: it can be analysed (nodes do not turn
    freely) and the supports carry 30 each. The web has no moment at its ends."""
    doc = T.blank(Grid())
    with doc.edit():
        DT.add_template(doc, T.truss_template(kind, 6, 2.0, 2.0), SECTIONS)
        m = doc.model
        for n in m.nodes.values():
            n.restraint = (n.restraint[0], True, *n.restraint[2:])
        m.add_nodal_load("LIVE", m.find_node(6.0, 0, 0), FZ=-60.0)
    a = doc.run_analysis(["LIVE"])
    for x in (0.0, 12.0):
        assert a.support_reaction("LIVE", m.find_node(x, 0, 0))[2] == pytest.approx(30.0, rel=1e-9)
    _balance(a, "LIVE", (0, 0, -60.0))
    web = [f.name for f in m.frames.values() if f.section == SECTIONS["web"]]
    assert web and all(abs(a.frame_forces_at("LIVE", f, x)[5]) < 1e-9 for f in web for x in (0.0, 1.0))


# --- reshape -----------------------------------------------------------------------------------------------------
def test_reshaped_frame_equals_the_frame_entered_so():
    """What the mouse does: one node to a new place. The span grows from 6 to 8."""
    doc, ref = T.continuous_beam(2, 6.0), T.continuous_beam(1, 6.0)
    with doc.edit():
        TR.move_nodes(doc, {doc.model.find_node(12.0, 0, 0): (14.0, 0.0, 0.0)})
    with ref.edit():
        n = ref.model.nodes[ref.node_at((14.0, 0, 0))]
        ref.add_frame((6.0, 0, 0), (14.0, 0, 0), "BEAM30x60")
        n.restraint = T.ROLLER_BEAM
    r = [d.run_analysis(["DEAD"]).support_reaction("DEAD", d.model.find_node(6.0, 0, 0)) for d in (doc, ref)]
    assert np.allclose(*r, rtol=1e-10)
    doc.unlock()
    doc.undo()
    assert doc.model.find_node(12.0, 0, 0) and not doc.model.find_node(14.0, 0, 0)


# --- measure -----------------------------------------------------------------------------------------------------
def test_measure():
    assert DT.measure([]) == DT.measure([(1, 2, 3)]) == []
    assert DT.measure([(1, 1, 1), (4, 5, 1)], "m") == ["Distance 5 m   (dX 3, dY 4, dZ 0)"]
    text = DT.measure([(0, 0, 0), (3, 0, 0), (3, 4, 0)], "m")
    assert text[1:] == ["Length of all 2 lines 7 m", "Angle at the last corner 90°", "Area enclosed 6 m²"]


@pytest.mark.parametrize("points, area, flat", [
    ([(5, 5, 5), (7, 5, 5), (7, 5, 8), (5, 5, 8)], 6.0, True),
    ([(0, 0, 0), (4, 0, 0), (4, 1, 0), (1, 1, 0), (1, 3, 0), (0, 3, 0)], 6.0, True),            # L shape
    ([(0, 0, 0), (1, 1, 1), (2, 2, 2)], 0.0, True),
    ([(0, 0, 0), (1, 0, 0), (1, 1, 1), (0, 1, 0)], None, False)])
def test_area(points, area, flat):
    found, is_flat = DT.enclosed_area(points)
    assert is_flat == flat and (area is None or found == pytest.approx(area, abs=1e-12))


# --- limits, saved views -----------------------------------------------------------------------------------------
INF = math.inf


def test_limits():
    lim = NV.check_limits([(0, 6), (-INF, INF), (-INF, 3)])
    P = np.array([[0, 99, 3], [6, -99, -99], [6.1, 0, 0], [0, 0, 3.1]])
    assert NV.inside(lim, P, 1e-6).tolist() == [True, True, False, False]
    assert NV.inside(None, P, 1e-6).all() and NV.check_limits(NV.NO_LIMITS) is None
    assert NV.scaled(lim, 1000.0) == ((0, 6000), (-INF, INF), (-INF, 3000)) and NV.scaled(None, 2.0) is None
    with pytest.raises(ValueError, match="Limits of Y"):
        NV.check_limits([(0, 1), (2, 1), (0, 1)])


def _view(name="Front", length="m"):
    cam = NV.Camera((3.0, -20.0, 4.0), (3.0, 0.0, 4.0), (0.0, 0.0, 1.0), True, 5.0, 30.0)
    return NV.NamedView(name, "XZ", cam, 2.5, ((0.0, 6.0), (-INF, INF), (-INF, INF)), DisplayOptions(frame_labels=True), length)


def test_saved_views_are_in_the_model_file(tmp_path):
    doc = T.frame_2d(1, 6.0, 1, 3.0)
    doc.views = [_view(), NV.NamedView("Whole", "3D", _view().camera)]
    doc.save(tmp_path / "m.scm")
    json.loads((tmp_path / "m.scm").read_text(), parse_constant=lambda c: pytest.fail(f"{c} is not JSON"))
    assert Document.open(tmp_path / "m.scm").views == doc.views


def test_files_without_views_open(tmp_path):
    doc = T.frame_2d(1, 6.0, 1, 3.0)
    d = doc.file_data()
    del d["gui"]["views"]
    d["format"] = 12
    (tmp_path / "old.scm").write_text(json.dumps(d))
    assert Document.open(tmp_path / "old.scm").views == []


@pytest.mark.parametrize("change", [{"view": "ZZ"}, {"camera": {}}, {"level": None}, {"name": ""}, {"length": "yard"},
                                    {"limits": [[1, 0], [0, 1], [0, 1]]}, {"limits": [[0, 1]]}])
def test_invalid_saved_view(change):
    with pytest.raises(ValueError, match="invalid saved view"):
        NV.NamedView.from_dict({**_view().to_dict(), **change})


def test_views_with_the_same_name_replace_each_other():
    views = [_view("A"), _view("B")]
    new = _view("A", "mm")
    NV.put(views, new)
    NV.put(views, _view("C"))
    assert [v.name for v in views] == ["A", "B", "C"] and views[0] is new


def test_saved_view_follows_the_units_of_the_model():
    v = _view().in_unit("mm")
    assert (v.level, v.camera.position, v.camera.scale, v.camera.angle) == (2500.0, (3000.0, -20000.0, 4000.0), 5000.0, 30.0)
    assert v.camera.up == (0.0, 0.0, 1.0) and v.limits[0] == (0.0, 6000.0)
    assert v.in_unit("m") == _view() and _view().in_unit(None).level == 2.5
    doc = T.frame_2d(1, 6.0, 1, 3.0)
    doc.views = [_view()]
    with doc.edit():
        GU.convert(doc, ("kN-mm", "C"))
    assert doc.views[0].in_unit("mm").level == 2500.0
    doc.undo()                                          # saving a view is not undone, and its unit is its own
    assert doc.views[0].in_unit("m").level == 2.5
