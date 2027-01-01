"""Move, copy, replicate, node coordinates (ROADMAP 12.3).

Reference for turned and mirrored copies: the laws of mechanics do not depend on the axes, so the displacements of a
copy (stiffness, supports and loads turned together) are the turned displacements of the original. The reference
for linear replication is the same frame entered node by node and member by member through `Model`.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.gui import transform as TR
from rafistruct.gui.document import Document, Grid
from rafistruct.model import Shell, ShellSection

FIXED = (True,) * 6


def _definitions(m: Model) -> Model:
    m.add_material(Material("C", 3.0e7, 0.2, 25.0, alpha=1e-5))
    m.add_section(Section.rectangle("COL", "C", 0.5, 0.3))
    m.add_section(Section.rectangle("BM", "C", 0.6, 0.25))
    m.shell_sections["SL"] = ShellSection("SL", "C", 0.2, "thick")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    return m


# --- linear replication = frame entered member by member ----------------------------------------------------------
NX, NZ, LX, H, Q, P = 4, 3, 5.0, 3.2, 18.0, 40.0


def _entered() -> Model:
    m = _definitions(Model("entered"))
    for i in range(NX + 1):
        for k in range(NZ + 1):
            m.add_node(f"{i}.{k}", i * LX, 0, k * H, FIXED if k == 0 else (False,) * 6)
    for i in range(NX + 1):
        for k in range(NZ):
            m.add_frame(f"C{i}.{k}", f"{i}.{k}", f"{i}.{k + 1}", "COL", 90.0)
    for i in range(NX):
        for k in range(1, NZ + 1):
            m.add_frame(f"B{i}.{k}", f"{i}.{k}", f"{i + 1}.{k}", "BM", release_j=(False,) * 5 + (True,),
                        modifiers=(1, 1, 1, 1, 1, 0.35, 1, 1))
            m.add_distributed_load("LIVE", f"B{i}.{k}", "Gravity", Q)
            m.add_point_load("LIVE", f"B{i}.{k}", "Z", -P, 0.3)
    return m


def _replicated() -> Document:
    """One column and one beam, then along X, then the storey upwards, then the last column line."""
    doc = Document(_definitions(Model("replicated")), Grid([0.0], [0.0], [0.0]))
    m = doc.model
    with doc.edit():
        c = doc.add_frame((0, 0, 0), (0, 0, H), "COL")
        b = doc.add_frame((0, 0, H), (LX, 0, H), "BM")
        m.nodes[m.frames[c].node_i].restraint = FIXED
        m.frames[c].angle = 90.0
        m.frames[b].release_j = (False,) * 5 + (True,)
        doc.set_modifiers([b], (1, 1, 1, 1, 1, 0.35, 1, 1))
        m.add_distributed_load("LIVE", b, "Gravity", Q)
        m.add_point_load("LIVE", b, "Z", -P, 0.3)
    with doc.edit():
        TR.replicate(doc, {("frame", c), ("frame", b)}, TR.linear(LX, 0, 0, NX - 1))
    with doc.edit():
        TR.replicate(doc, {("frame", c)}, TR.linear(NX * LX, 0, 0, 1))
    with doc.edit():
        rep = TR.replicate(doc, {("frame", f) for f in m.frames}, TR.linear(0, 0, H, NZ - 1))
    # the feet of the copied columns stand on the storey below: no new supports there
    assert rep.kept_nodes == (NX + 1) * (NZ - 1)
    return doc


def test_replicated_frame_equals_the_frame_entered_member_by_member():
    ref, doc = _entered(), _replicated()
    m = doc.model
    assert (len(m.nodes), len(m.frames)) == (len(ref.nodes), len(ref.frames))
    ar, a = Analysis(ref).run(), doc.run_analysis()
    for case in ("DEAD", "LIVE"):
        load = 0.0
        for n in ref.nodes.values():
            mine = m.find_node(*n.xyz)
            u, v = np.array(ar.displacement(case, n.name)), np.array(a.displacement(case, mine))
            assert np.allclose(u, v, rtol=0, atol=1e-10 * max(1e-3, np.max(np.abs(u))))
            if any(n.restraint):
                load += a.reaction(case, mine)[2]
        weight = 25.0 * (15 * H * 0.15 + 12 * LX * 0.15)
        assert load == pytest.approx(weight if case == "DEAD" else 12 * (Q * LX + P), rel=1e-9)


# --- turned and mirrored copies ------------------------------------------------------------------------------------
def _part(doc: Document, skew: bool) -> list:
    """A part without any symmetry: inclined members, turned sections, a slab panel and every kind of
    load. skew=True leaves out what cannot be turned by an arbitrary angle (supports and springs in one horizontal
    direction)."""
    m = doc.model
    for name, x, y, z in (("a", 0, 0, 0), ("b", 0.4, 0.2, 3), ("c", 4, 1, 3.5), ("d", 3.6, 3, 3.5),
                          ("e", 4, 1, 0), ("f", 0.1, 3.1, 3), ("g", 4.0, 1.0, 5.0)):
        m.add_node(name, x, y, z)
    for n in "ae":
        m.nodes[n].restraint = FIXED
    m.nodes["d"].restraint = (True, True, True, False, False, False)
    m.nodes["f"].restraint = (False, False, True, False, False, False)
    m.nodes["b"].spring = (200.0, 350.0, 0, 0, 70.0, 0)
    k = np.random.default_rng(1).normal(size=(6, 6))
    m.set_coupled_spring("c", (k @ k.T * 50.0).tolist())
    m.add_frame("ab", "a", "b", "COL", 20.0)
    m.add_frame("bc", "b", "c", "BM", 15.0, release_j=(False, False, False, False, True, False))
    m.add_frame("ec", "e", "c", "COL")
    m.add_frame("cd", "c", "d", "BM")
    m.add_frame("cg", "c", "g", "COL", 35.0)
    m.add_frame("bf", "b", "f", "BM")
    m.shells["s"] = Shell("s", ("b", "c", "d", "f"), "SL")
    m.nodes["c"].z = m.nodes["d"].z = 3.0
    m.add_link_property("L", (True,) * 6, (900.0, 300.0, 150.0, 40.0, 60.0, 80.0), dj2=0.1, dj3=0.2)
    m.add_link("k", "g", "f", "L", 25.0)
    m.add_link("k1", "d", None, "L", 10.0)
    m.add_nodal_load("LIVE", "b", 3, -7, 2, 1.5, -2.5, 4)
    m.add_ground_displacement("LIVE", "e", 0.001, -0.002, -0.004, 0.0005, 0.001, -0.002)
    for d, v in (("1", 2.0), ("2", -3.0), ("3", 4.0), ("X", 5.0), ("Y", -6.0), ("Z", 1.0), ("Gravity", 7.0)):
        m.add_distributed_load("LIVE", "bc", d, v, 0.1, 0.8, value_end=2.5 * v)
        m.add_point_load("LIVE", "ec", d, v, 0.4)
        m.add_point_load("LIVE", "ab", d, 0.5 * v, 1.1, relative=False, moment=True)
        if d not in "12":
            m.add_shell_load("LIVE", "s", d, v)
    m.add_frame_temperature("LIVE", "bc", 12.0, 30.0, -45.0)
    m.add_frame_temperature("LIVE", "ec", 8.0, -20.0, 25.0)
    m.add_shell_temperature("LIVE", "s", 9.0, 35.0)
    for d, v in (("1", 11.0), ("2", 120.0), ("3", 260.0), ("Z", 90.0)):
        m.add_line_spring("bc", d, v)
    m.add_area_spring("s", "3", 75.0)
    m.set_frame_design("bc", k_minor=0.7, member_type="beam")
    if skew:
        # the small artificial drilling stiffness of the thick element depends on the direction of the global axes
        # (up to 8% of itself, 1e-6 of the reactions here); that of the thin element does not
        m.shell_sections["SL"].shell_type = "thin"
    else:
        m.nodes["d"].restraint = (True, False, True, False, False, True)
        m.add_line_spring("bc", "X", 33.0)
        m.add_area_spring("s", "1", 21.0)
        m.add_area_spring("s", "Y", 13.0)
    return [("frame", f) for f in m.frames] + [("shell", "s"), ("link", "k"), ("link", "k1")]


def _shell() -> Model:
    m = _definitions(Model("x"))
    for i, (x, y) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        m.add_node(str(i), x, y, 0)
    m.add_shell("s", ["0", "1", "2", "3"], "SL")
    return m


@pytest.mark.parametrize("motion, skew", [
    (TR.Motion.translation(20.0, -3.0, 1.5), False),
    (TR.Motion.rotation(90.0, 20.0, 5.0), False),
    (TR.Motion.rotation(37.0, 30.0, 5.0), True),
    (TR.Motion.mirror("X", -10.0), False),
    (TR.Motion.mirror("Y", 12.0), False)], ids=["move", "turn 90", "turn 37", "mirror X", "mirror Y"])
def test_turned_copy_gives_the_turned_result(motion, skew):
    doc = Document(_definitions(Model("part")), Grid([0.0], [0.0], [0.0]))
    with doc.edit():
        objs = _part(doc, skew)
    old = {n.name: n.xyz for n in doc.model.nodes.values()}
    with doc.edit():
        rep = TR.replicate(doc, objs, [motion])
    m = doc.model
    assert (rep.new_nodes, len(rep.objects), rep.skipped, rep.kept_nodes) == (7, 9, 0, 0)
    a = doc.run_analysis()
    for case in ("DEAD", "LIVE"):
        size = max(np.max(np.abs(a.displacement(case, n))) for n in old)
        force = max(np.max(np.abs(a.reaction(case, n))) for n in ("a", "e"))
        assert size > 1e-6
        for n, xyz in old.items():
            twin = m.find_node(*motion.point(xyz))
            assert np.allclose(motion.Q6 @ np.array(a.displacement(case, n)), a.displacement(case, twin), rtol=0,
                               atol=1e-9 * size), (case, n)
            if any(m.nodes[n].restraint):
                assert np.allclose(motion.Q6 @ np.array(a.reaction(case, n)), a.reaction(case, twin), rtol=0,
                                   atol=1e-9 * force), (case, n)
    assert len(m.frame_design) == 2


def test_mirrored_half_gives_symmetric_forces():
    """Half a portal mirrored in the plane of symmetry; the closed form of the whole is not needed: the two column
    feet carry the same vertical force, half the load, and opposite thrusts."""
    doc = Document(_definitions(Model("portal")), Grid([0.0], [0.0], [0.0]))
    m = doc.model
    with doc.edit():
        c = doc.add_frame((0, 0, 0), (0, 0, 4), "COL")
        b = doc.add_frame((0, 0, 4), (3, 0, 4), "BM")
        m.nodes[m.frames[c].node_i].restraint = FIXED
        m.add_distributed_load("LIVE", b, "2", -20.0, value_end=-35.0)
        m.add_point_load("LIVE", c, "X", 8.0, 0.5)
    with doc.edit():
        rep = TR.replicate(doc, {("frame", c), ("frame", b)}, [TR.Motion.mirror("X", 3.0)])
    assert rep.kept_nodes == 1  # the node at midspan is its own mirror image
    a = doc.run_analysis()
    left, right = (a.reaction("LIVE", m.find_node(x, 0, 0)) for x in (0, 6))
    assert left[2] == pytest.approx(27.5 * 3, rel=1e-9) and right[2] == pytest.approx(27.5 * 3, rel=1e-9)
    assert left[0] == pytest.approx(-right[0], rel=1e-9) and left[4] == pytest.approx(-right[4], rel=1e-9)
    assert abs(left[0]) > 1.0


def test_what_cannot_be_turned_is_refused_and_the_model_is_kept():
    for change, text in (
            (lambda m: setattr(m.nodes["d"], "restraint", (True, False, True, False, False, False)), "Node 'd'"),
            (lambda m: m.add_line_spring("bc", "X", 5.0), "Frame 'bc'"),
            (lambda m: m.add_area_spring("s", "1", 5.0), "Shell 's'")):
        doc = Document(_definitions(Model("part")), Grid([0.0], [0.0], [0.0]))
        with doc.edit():
            objs = _part(doc, True)
            change(doc.model)
        before = doc.model.to_dict()
        with pytest.raises(ValueError, match=text):
            with doc.edit():
                TR.replicate(doc, objs, [TR.Motion.rotation(30.0)])
        assert doc.model.to_dict() == before


def test_one_sided_link_in_a_mirrored_copy():
    """A gap along axis 1 can be mirrored; a gap across axes 2 and 3 cannot be reversed."""
    doc = Document(_definitions(Model("gap")), Grid([0.0], [0.0], [0.0]))
    m = doc.model
    m.add_node("p", 0, 0, 0)
    m.add_node("q", 1, 1, 0)
    on = (True, True, True, False, False, False)
    m.add_link_property("G1", on, (9.0,) * 6, kind="gap", nonlinear=(True,) + (False,) * 5, k=(9.0,) * 6)
    m.add_link_property("G23", on, (9.0,) * 6, kind="gap", nonlinear=(False, True, True) + (False,) * 3, k=(9.0,) * 6)
    m.add_link("k", "p", "q", "G1")
    TR.replicate(doc, {("link", "k")}, [TR.Motion.mirror("X", 5.0)])
    m.links["k"].prop = "G23"
    with pytest.raises(ValueError, match="Link 'k'"):
        TR.replicate(doc, {("link", "k")}, [TR.Motion.mirror("X", 9.0)])


# --- merging, skipping, connecting ---------------------------------------------------------------------------------
def _beam(length=6.0):
    doc = Document(_definitions(Model("beam")), Grid([0.0], [0.0], [0.0]))
    with doc.edit():
        f = doc.add_frame((0, 0, 0), (length, 0, 0), "BM")
    return doc, f


def test_copy_over_existing_objects_adds_nothing():
    doc, f = _beam()
    doc.model.add_distributed_load("LIVE", f, "Gravity", 5.0)
    before = doc.model.to_dict()
    with pytest.raises(ValueError, match="already there"):
        with doc.edit():
            TR.replicate(doc, {("frame", f)}, [TR.Motion.translation(0, 0, 0)])
    assert doc.model.to_dict() == before and not doc.can_redo()


def test_long_beam_copied_over_two_short_ones_is_not_doubled():
    doc, f = _beam()
    m = doc.model
    with doc.edit():
        doc.add_frame((0, 2, 0), (3, 2, 0), "BM")
        doc.add_frame((3, 2, 0), (6, 2, 0), "BM")
        doc.add_frame((6, 2, 0), (9, 2, 0), "BM")
        m.add_distributed_load("LIVE", f, "Gravity", 5.0)
    with doc.edit():
        rep = TR.replicate(doc, {("frame", f)}, [TR.Motion.translation(3, 2, 0), TR.Motion.translation(8, 2, 0)])
    # first copy 3 to 9, second copy 8 to 14: only 9 to 14 is new; the other four pieces (cut at 6, 8, 9) are skipped
    lengths = sorted(round(doc.model.nodes[x.node_j].x - doc.model.nodes[x.node_i].x, 9)
                     for x in m.frames.values() if m.nodes[x.node_i].y == 2)
    assert lengths == [1.0, 2.0, 3.0, 3.0, 5.0]
    assert sum(1 for k, _ in rep.objects if k == "frame") == 1 and rep.skipped == 4
    assert [round((x.end - x.start) * 5.0, 9) if x.relative else round(x.end - x.start, 9)
            for x in m.load_cases["LIVE"].distributed if x.frame != f] == [5.0]


def test_copied_beam_connects_to_the_beam_it_ends_on():
    doc, f = _beam()
    with doc.edit():
        g = doc.add_frame((3, 5, 0), (3, 9, 0), "BM")
    with doc.edit():
        TR.replicate(doc, {("frame", g)}, [TR.Motion.translation(0, -5, 0)])
    assert f not in doc.model.frames and doc.unconnected_nodes() == []


# --- cut and paste ---------------------------------------------------------------------------------------------------
def test_cut_and_paste_in_place_restores_the_results():
    doc = _replicated()
    m = doc.model
    top = {("frame", n) for n, f in m.frames.items()
           if max(m.nodes[f.node_i].z, m.nodes[f.node_j].z) > (NZ - 0.5) * H}
    tip = m.find_node(NX * LX, 0, NZ * H)
    m.add_nodal_load("LIVE", tip, FX=30.0)
    before = np.array(doc.run_analysis().displacement("LIVE", tip))
    clip = TR.Clipboard()
    clip.copy(doc, top)
    with doc.edit():
        doc.delete(top)
    assert m.find_node(NX * LX, 0, NZ * H) is None
    with doc.edit():
        rep = clip.paste(doc, 0, 0, 0)
    assert len(rep.objects) == len(top) and rep.new_nodes == NX + 1
    after = np.array(doc.run_analysis().displacement("LIVE", doc.model.find_node(NX * LX, 0, NZ * H)))
    assert np.allclose(before, after, rtol=1e-10)
    doc.undo()
    doc.undo()
    assert tip in doc.model.nodes and len(doc.model.frames) == 27


def test_paste_needs_the_sections_and_cases_of_the_original():
    doc, f = _beam()
    clip = TR.Clipboard()
    with pytest.raises(ValueError, match="Nothing"):
        clip.paste(doc, 1, 0, 0)
    doc.model.add_distributed_load("LIVE", f, "Gravity", 5.0)
    clip.copy(doc, {("frame", f)})
    del doc.model.load_cases["LIVE"]
    with pytest.raises(ValueError, match="Load case 'LIVE'"):
        clip.paste(doc, 0, 1, 0)
    del doc.model.sections["BM"]
    with pytest.raises(ValueError, match="Section 'BM'"):
        clip.paste(doc, 0, 1, 0)


# --- move and node coordinates ---------------------------------------------------------------------------------------
def test_moved_tip_against_the_closed_form():
    """Cantilever of 6 m whose end node is given X = 4 m: tip deflection P L^3 / 3EI + P L / GAs (Timoshenko beam)."""
    doc, f = _beam()
    m = doc.model
    i, j = m.frames[f].node_i, m.frames[f].node_j
    m.nodes[i].restraint = FIXED
    m.add_nodal_load("LIVE", j, FZ=-10.0)
    with doc.edit():
        TR.move_nodes(doc, {j: (4.0, 0.0, 0.0)})
    EI, GAs = 3e7 * 0.25 * 0.6 ** 3 / 12, 3e7 / 2.4 * 5 / 6 * 0.25 * 0.6
    a = doc.run_analysis()
    assert a.displacement("LIVE", j)[2] == pytest.approx(-10 * (4.0 ** 3 / 3 / EI + 4.0 / GAs), rel=1e-9)
    assert a.reaction("LIVE", i)[2] == pytest.approx(10.0, rel=1e-9)
    doc.undo()
    assert doc.model.nodes[j].x == 6.0


def test_node_moved_onto_another_joins_it_and_keeps_both_loads():
    doc, f = _beam()
    m = doc.model
    with doc.edit():
        g = doc.add_frame((6, 1, 0), (6, 5, 0), "BM")
        n, into = m.frames[g].node_i, m.frames[f].node_j
        m.add_nodal_load("LIVE", n, FZ=-3.0)
        m.add_nodal_load("LIVE", into, FZ=-4.0)
        m.nodes[n].restraint = (True,) + (False,) * 5
        m.nodes[into].restraint = (False, True) + (False,) * 4
        m.nodes[n].spring = m.nodes[into].spring = (0, 0, 50.0, 0, 0, 0)
    with doc.edit():
        rep = TR.move_nodes(doc, {n: (6.0, 0.0, 0.0)})
    assert rep.merged == 1 and n not in m.nodes and m.frames[g].node_i == into
    assert m.nodes[into].restraint == (True, True) + (False,) * 4 and m.nodes[into].spring[2] == 100.0
    assert sum(x.values[2] for x in m.load_cases["LIVE"].nodal if x.node == into) == -7.0


@pytest.mark.parametrize("target, text", [((0.0, 0.0, 0.0), "zero length"), ((math.nan, 0, 0), "finite")])
def test_impossible_moves_are_refused(target, text):
    doc, f = _beam()
    before = doc.model.to_dict()
    with pytest.raises(ValueError, match=text):
        with doc.edit():
            TR.move_nodes(doc, {doc.model.frames[f].node_j: target})
    assert doc.model.to_dict() == before


def test_moves_that_would_double_members_lose_loads_or_break_shells_are_refused():
    doc, f = _beam()
    m = doc.model
    with doc.edit():
        g = doc.add_frame((0, 2, 0), (6, 2, 0), "BM")
        m.add_point_load("LIVE", f, "Z", -1.0, 5.0, relative=False)
    move = {m.frames[g].node_i: (0, 0, 0), m.frames[g].node_j: (6, 0, 0)}
    with pytest.raises(ValueError, match="lie on each other"):
        with doc.edit():
            TR.move_nodes(doc, move)
    with pytest.raises(ValueError, match="shorter than the position"):
        with doc.edit():
            TR.move_nodes(doc, {doc.model.frames[f].node_j: (4, 0, 0)})
    doc = Document(_shell())
    with pytest.raises(ValueError, match="convex"):
        with doc.edit():
            TR.move_nodes(doc, {"2": (0.2, 0.2, 0.0)})


@pytest.mark.parametrize("lean", [(0.3, 0.0), (0.0, 0.3), (0.2, -0.3)])
def test_inclined_column_keeps_the_direction_of_its_section(lean):
    """The default axis 2 of a vertical member is +X, of any other member the upward direction. Without a new angle
    a column inclined along Y would turn its section by 90 degrees."""
    doc = Document(_definitions(Model("col")), Grid([0.0], [0.0], [0.0]))
    with doc.edit():
        c = doc.add_frame((0, 0, 0), (0, 0, 4), "COL")
    m = doc.model
    top = m.frames[c].node_j

    def axis2():
        f = m.frames[c]
        return TR.local_axes(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz, f.angle)[0][1]

    with doc.edit():
        rep = TR.move_nodes(doc, {top: (*lean, 4.0)})
    assert rep.turned == [c] and axis2()[0] > 0.99 * math.cos(math.atan2(lean[0], 4.0))
    with doc.edit():
        TR.move_nodes(doc, {top: (0.0, 0.0, 4.0)})
    assert np.allclose(axis2(), (1, 0, 0), atol=1e-9) and m.frames[c].angle == pytest.approx(0.0, abs=1e-6)


def test_moving_a_whole_part_keeps_its_forces():
    doc = Document(_definitions(Model("part")), Grid([0.0], [0.0], [0.0]))
    with doc.edit():
        objs = _part(doc, False)
    before = np.array(doc.run_analysis().reaction("LIVE", "a"))
    with doc.edit():
        rep = TR.move_nodes(doc, {n: tuple(np.add(doc.model.nodes[n].xyz, (3, -40, 7)))
                                  for n in TR.nodes_of(doc, objs)})
    assert rep.moved == 7 and not rep.turned
    assert np.allclose(before, doc.run_analysis().reaction("LIVE", "a"), rtol=1e-9)


@pytest.mark.parametrize("kind", ["linear", "p_delta"])
@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("shape", ["channel", "tee"])
def test_mirrored_channel_is_the_mirror_image(shape, axis, kind):
    """A channel is symmetric about axis 3 only: the web of the copy must be on the mirrored side, or a load through the
    centroid twists the copy the wrong way. By symmetry the copy moves as the mirror image of the original."""
    m = Model("U", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 78.5, alpha=1.2e-5))
    dims = (0.2, 0.08, 0.011, 0.009) if shape == "channel" else (0.2, 0.15, 0.012, 0.008)
    m.add_section(getattr(Section, shape)("U", "S", *dims))
    pts = [(1.0, 1.0, 0.0), (2.5, 1.7, 0.4), (4.0, 2.4, 0.8)]
    for k, p in enumerate(pts):
        m.add_node(f"N{k}", *p, **({"restraint": (True,) * 6} if k == 0 else {}))
    for k in range(2):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", "U", angle=20.0)
    m.add_line_spring("F1", "2", 50.0)
    nonlinear = {} if kind == "linear" else {"analysis": "nonlinear_static", "geometry": kind}
    cases = ["DEAD", "END"] + [f"{d}{k}" for d in ("1", "2", "3", "X", "Gravity") for k in ("Q", "P", "M")] + ["G2", "G3"]
    for c in cases:
        m.add_load_case(c, self_weight=1.0 if c == "DEAD" else 0.0, **nonlinear)
        if kind == "p_delta":
            m.add_nodal_load(c, "N2", FX=-10.0)
    m.add_nodal_load("END", "N2", FX=1.0, FY=2.0, FZ=-5.0, MX=0.2, MY=0.3, MZ=0.1)
    for d in ("1", "2", "3", "X", "Gravity"):
        m.add_distributed_load(d + "Q", "F1", d, 2.0, value_end=3.0)
        m.add_point_load(d + "P", "F1", d, 4.0, 0.3)
        m.add_point_load(d + "M", "F1", d, 0.5, 0.6, moment=True)
    m.add_frame_temperature("G2", "F1", gradient_2=20.0)
    m.add_frame_temperature("G3", "F1", gradient_3=20.0)
    doc = Document(m)
    k = "XY".index(axis)
    TR.replicate(doc, {("frame", "F0"), ("frame", "F1")}, [TR.Motion.mirror(axis, -3.0)])
    a = Analysis(m).run()
    sign = np.array([1.0, 1.0, 1.0, -1.0, -1.0, -1.0])
    sign[[k, k + 3]] *= -1.0
    for i, p in enumerate(pts):
        q = np.array(p)
        q[k] = -6.0 - q[k]
        copy = next(n for n, x in m.nodes.items() if np.allclose(x.xyz, q))
        for c in cases:
            u, v = a.displacement(c, f"N{i}"), a.displacement(c, copy)
            assert np.allclose(v, sign * u, rtol=0, atol=1e-9 * max(np.abs(u).max(), 1e-6)), c
            assert i or np.allclose(a.support_reaction(c, copy), sign * a.support_reaction(c, "N0"), atol=1e-7), c
    assert np.abs(a.displacement("GravityQ", "N2")[:3]).max() > 1e-4


def test_section_without_symmetry_is_not_mirrored():
    m = Model("U", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 78.5))
    m.add_section(Section("G", "S", 0.01, 1e-5, 2e-5, 1e-7, shear_centre=(0.02, 0.03)))
    m.add_node("A", 0, 0, 0)
    m.add_node("B", 3, 0, 0)
    m.add_frame("F", "A", "B", "G")
    with pytest.raises(ValueError, match="Frame 'F'.*cannot be mirrored"):
        TR.replicate(Document(m), {("frame", "F")}, [TR.Motion.mirror("X", 5.0)])
