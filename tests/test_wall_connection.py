"""Frames framing into a wall in the plane of the wall, joined over their depth (step 1.7.3).

Independent reference: plane-stress models of wall and beam in PyNite, both meshed 0.05 m at the joint
(``verification/wall_connection_pynite.py``, run 2026-12-23 with PyNiteFEA 3.3), and beam theory.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pytest

VERIF = os.path.join(os.path.dirname(__file__), "..", "verification")
sys.path.insert(0, VERIF)

from models import w1_beam_into_wall  # noqa: E402

from rafistruct import FIXED, Analysis, Material, Model, Section  # noqa: E402
from rafistruct.compare_pynite import to_pynite  # noqa: E402
from rafistruct.gui.document import Document  # noqa: E402
from rafistruct.wall import pinned_ends, rigid_bars  # noqa: E402

# (beam depth, height of its axis): PyNite moment at the wall edge, kNm. The wall is 3.6 m high.
PYNITE = {(0.5, 2.4): -48.49, (0.8, 2.4): -41.51,      # between the storeys
          (0.5, 3.35): -43.39, (0.8, 3.2): -35.22,     # top of the beam at the top of the wall
          (0.5, 3.6): -25.93}                          # axis at the top of the wall
FIXED_END = -20.0 * 6.0 ** 2 / 12.0


def _run(m):
    """Analysis with the equilibrium check of every case."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(m).run()
    total = sum(a.reaction("Q", n)[:3] for n in m.nodes)
    assert total == pytest.approx([0.0, 0.0, 120.0], abs=120e-9)
    return a


def _edge_moment(m):
    return _run(m).frame_forces_at("Q", "BEAM", 0.0)[5]


@pytest.mark.parametrize("size", [0.3, 0.15, 0.1])
@pytest.mark.parametrize("depth", [0.5, 0.8])
def test_moment_between_storeys_within_10_percent(depth, size):
    """Wall elements up to 0.3 m: within 10% of the plane-stress model."""
    M = _edge_moment(w1_beam_into_wall(size, depth))
    assert M == pytest.approx(PYNITE[depth, 2.4], rel=0.10)


@pytest.mark.parametrize("size", [0.3, 0.15, 0.1])
@pytest.mark.parametrize("depth, axis", [(0.5, 3.35), (0.8, 3.2)])
def test_moment_beam_flush_with_wall_top(depth, axis, size):
    """Beam axis at its real height below the top of the wall: within 12% of the plane-stress model."""
    M = _edge_moment(w1_beam_into_wall(size, depth, axis))
    assert M == pytest.approx(PYNITE[depth, axis], rel=0.12)


@pytest.mark.parametrize("size", [0.3, 0.15])
def test_axis_at_wall_top_is_only_approximate(size):
    """Beam axis drawn at the top edge of the wall: only the lower half is held. The moment lies between
    the plane-stress models with the axis at the top and with the beam flush with the top (README)."""
    M = _edge_moment(w1_beam_into_wall(size, 0.5, 3.6))
    assert PYNITE[0.5, 3.35] < M < PYNITE[0.5, 3.6]


@pytest.mark.parametrize("size", [1.2, 0.6])
def test_coarse_mesh_is_between_fine_model_and_fixed_end(size):
    M = _edge_moment(w1_beam_into_wall(size))
    assert FIXED_END < M < PYNITE[0.5, 2.4]


def test_without_connection_almost_pinned_and_reported():
    """Default as before: M at the wall about zero, at the far end q L^2 / 8, now with a warning."""
    m = w1_beam_into_wall(connect=False)
    a = _run(m)
    assert abs(a.frame_forces_at("Q", "BEAM", 0.0)[5]) < 0.5
    assert a.frame_forces_at("Q", "BEAM", 1.0)[5] == pytest.approx(-90.0, rel=0.03)
    assert rigid_bars(m) == [] and pinned_ends(m) == [("BEAM", "i")]
    with pytest.warns(UserWarning, match="almost pinned there: frame 'BEAM' end i"):
        Analysis(m).run()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        Analysis(w1_beam_into_wall()).run()


def test_beam_between_two_walls():
    """Symmetric: a beam between two equal walls has equal end moments, near the fixed-end value but
    not above it; shears q L / 2."""
    m = w1_beam_into_wall()
    m.nodes["END"].restraint = (False,) * 6
    m.mesh_quad("V", [(10.8, 0, 0), (15.6, 0, 0), (15.6, 0, 2.4), (10.8, 0, 2.4)], 16, 8, "W")
    m.mesh_quad("U", [(10.8, 0, 2.4), (15.6, 0, 2.4), (15.6, 0, 3.6), (10.8, 0, 3.6)], 16, 4, "W")
    for n in m.nodes.values():
        if n.z < 1e-9:
            n.restraint = FIXED
    assert pinned_ends(m) == [("BEAM", "j")]
    m.set_wall_connection("BEAM", j=True)
    a = _run(m)
    Fi, Fj = (a.frame_forces_at("Q", "BEAM", x) for x in (0.0, 1.0))
    assert Fi[5] == pytest.approx(Fj[5], rel=1e-8)
    assert FIXED_END < Fi[5] < 0.7 * FIXED_END
    assert (Fi[1], Fj[1]) == (pytest.approx(-60.0, rel=1e-8), pytest.approx(60.0, rel=1e-8))


def _turned(m, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    for n in m.nodes.values():
        n.x, n.y = c * n.x - s * n.y, s * n.x + c * n.y
    return m


def test_direction_of_wall_and_section_angle():
    """Same result for a wall turned in plan, and for the section turned by 90 degrees with its
    dimensions exchanged (bending about axis 2)."""
    ref = _edge_moment(w1_beam_into_wall())
    assert _edge_moment(_turned(w1_beam_into_wall(), 30.0)) == pytest.approx(ref, rel=1e-6)
    m = w1_beam_into_wall()
    m.add_section(Section.rectangle("T", "C", 0.3, 0.5))
    m.frames["BEAM"].section, m.frames["BEAM"].angle = "T", 90.0
    assert abs(_run(m).frame_forces_at("Q", "BEAM", 0.0)[4]) == pytest.approx(abs(ref), rel=1e-6)


def test_bars_cover_the_depth():
    """Nodes nearest to half the depth on each side, at least one; one side only at the top."""
    def heights(*args):
        m = w1_beam_into_wall(*args)
        return sorted({round(m.nodes[n].z, 6) for b in rigid_bars(m) for n in (b.node_i, b.node_j)})
    assert heights(0.6) == [1.8, 2.4, 3.0]
    assert heights(0.3) == [2.1, 2.4, 2.7]
    assert heights(0.1, 0.8) == pytest.approx([2.0 + 0.1 * k for k in range(9)])
    assert heights(0.3, 0.5, 3.6) == [3.3, 3.6]


def test_errors_name_the_frame():
    m = w1_beam_into_wall()
    m.sections["B"].dims = {}
    with pytest.raises(ValueError, match="Frame 'BEAM' end i.*section 'B' has no dimensions"):
        Analysis(m).run()
    m = w1_beam_into_wall(connect=False)
    m.set_wall_connection("BEAM", j=True)
    with pytest.raises(ValueError, match="Frame 'BEAM' end j.*node 'END'.*no wall"):
        rigid_bars(m)
    with pytest.raises(KeyError, match="'X' does not exist"):
        m.set_wall_connection("X", i=True)
    with pytest.raises(ValueError, match="True or False"):
        m.set_wall_connection("BEAM", i=1)
    m = w1_beam_into_wall()
    m.sections["B"].As2 = m.sections["B"].As3 = 0.0
    with pytest.raises(ValueError, match="Wall connections"):
        to_pynite(m)


@pytest.mark.parametrize("change", ["released", "restrained", "continues", "across", "slab"])
def test_ends_that_are_not_reported(change):
    """A hinge, a node held otherwise, a beam that continues into the wall (neither of its ends), a beam at right angles to
    the wall and a slab in the plane of the beam (its normal rotation is not the beam bending)."""
    m = w1_beam_into_wall(connect=False)
    node = m.frames["BEAM"].node_i
    if change == "released":
        m.frames["BEAM"].release_i = (False,) * 5 + (True,)
    elif change == "restrained":
        m.nodes[node].restraint = (False,) * 3 + (True,) * 3
    elif change == "continues":
        m.add_frame("IN", m.find_node(4.5, 0.0, 2.4), node, "B")
    elif change == "across":
        m.nodes["END"].x, m.nodes["END"].y = 4.8, 6.0
    else:
        for n in m.nodes.values():
            n.y, n.z = n.z, 0.0
    assert pinned_ends(m) == []


def test_saved_and_old_files():
    m = w1_beam_into_wall()
    again = Model.from_dict(json.loads(json.dumps(m.to_dict())))
    assert (again.frames["BEAM"].wall_i, again.frames["BEAM"].wall_j) == (True, False)
    old = m.to_dict()
    for f in old["frames"]:
        del f["wall_i"], f["wall_j"]
    f = Model.from_dict(old).frames["BEAM"]
    assert (f.wall_i, f.wall_j) == (False, False)


def test_dividing_the_beam_keeps_the_connection():
    doc = Document()
    doc.model = w1_beam_into_wall()
    doc.model.set_wall_connection("BEAM", i=True, j=True)
    parts = [doc.model.frames[n] for n in doc.divide_frame("BEAM", 3)]
    assert [(f.wall_i, f.wall_j) for f in parts] == [(True, False), (False, False), (False, True)]
    doc.model.set_wall_connection(parts[2].name, j=False)
    ref = _edge_moment(w1_beam_into_wall())
    assert _run(doc.model).frame_forces_at("Q", parts[0].name, 0.0)[5] == pytest.approx(ref, rel=1e-8)


def test_document_connects_only_what_can_be_connected():
    doc = Document()
    doc.model = w1_beam_into_wall(connect=False)
    ends = doc.pinned_wall_ends()
    assert ends == [("BEAM", "i")]
    doc.connect_to_walls(ends)
    assert doc.model.frames["BEAM"].wall_i and doc.pinned_wall_ends() == []
    doc.model = w1_beam_into_wall(connect=False)
    doc.model.sections["B"].dims = {}
    assert doc.pinned_wall_ends() == [] and pinned_ends(doc.model) == ends


def test_bars_have_no_weight():
    """The bars of the connection have no weight, and the model itself is unchanged."""
    m = w1_beam_into_wall()
    m.materials["C"].weight = 25.0
    before = json.dumps(m.to_dict())
    assert len(Analysis(m).run()._wall_bars) == 2 and json.dumps(m.to_dict()) == before
    m.load_cases["Q"].self_weight = 1.0
    W = 25.0 * (4.8 * 3.6 * 0.2 + 6.0 * 0.5 * 0.3) + 120.0
    a = Analysis(m).run()
    assert sum(a.reaction("Q", n)[2] for n in m.nodes) == pytest.approx(W, rel=1e-9)
    assert np.isfinite(a.frame_forces_at("Q", "BEAM", 0.0)).all()
