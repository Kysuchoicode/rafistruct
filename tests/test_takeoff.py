"""Material list (ROADMAP 16.3). Reference: volumes of prisms and of a truncated wedge by geometry, and the total reaction under self weight."""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.nonprismatic import Segment
from rafistruct.takeoff import FRAME, SHELL, material_list


def _model():
    """Two columns of 4 m (0.4 x 0.4), a beam of 6 m whose depth goes from 0.3 to 0.9 m (0.3 wide), a wall of 6 x 4 m, 0.2 m thick."""
    m = Model("take-off", "kN-m")
    m.add_material(Material("C", 30e6, 0.2, 25.0))
    m.add_material(Material("W", 30e6, 0.2, 24.0))
    for name, depth, width in (("COL", 0.4, 0.4), ("LOW", 0.3, 0.3), ("HIGH", 0.9, 0.3)):
        m.add_section(Section.rectangle(name, "C", depth, width))
    m.add_nonprismatic("TAPER", [Segment("LOW", "HIGH", 1.0)])
    m.add_shell_section("WALL", "W", 0.2)
    for name, x, z in (("A", 0, 0), ("B", 6, 0), ("C", 6, 4), ("D", 0, 4)):
        m.add_node(name, float(x), 0.0, float(z), FIXED if z == 0 else (False,) * 6)
    m.add_frame("C1", "A", "D", "COL")
    m.add_frame("C2", "B", "C", "COL")
    m.add_frame("B1", "D", "C", "TAPER")
    m.add_shell("S1", ["A", "B", "C", "D"], "WALL")
    m.add_load_case("G", self_weight=1.0)
    return m


def test_volumes_by_geometry():
    rows = {(r.kind, r.section): r for r in material_list(_model())}
    col, beam, wall = rows[FRAME, "COL"], rows[FRAME, "TAPER"], rows[SHELL, "WALL"]
    assert (col.pieces, col.length, col.area) == (2, pytest.approx(8.0), None)
    assert col.volume == pytest.approx(0.4 * 0.4 * 8.0) and col.weight == pytest.approx(25.0 * 1.28)
    assert beam.volume == pytest.approx(0.3 * (0.3 + 0.9) / 2 * 6.0)
    assert (wall.pieces, wall.length, wall.area) == (1, None, pytest.approx(24.0))
    assert wall.volume == pytest.approx(4.8) and wall.weight == pytest.approx(24.0 * 4.8)


def test_weight_is_the_reaction_under_self_weight():
    m = _model()
    m.frames["C1"].modifiers = (0.5, 1, 1, 1, 1, 1, 1, 2.0)          # the area factor does not change the weight, the weight factor does
    a = Analysis(m).run()
    total, reaction = sum(r.weight for r in material_list(m)), a.base_reaction("G")
    assert reaction[2] == pytest.approx(total, rel=1e-9)
    assert np.abs(a.total_load("G") + reaction[:3]).max() <= 1e-9 * total
    assert sum(r.weight for r in material_list(m, frames=["C1"], shells=[])) == pytest.approx(2.0 * 25.0 * 0.64)
