"""Display options and extruded-view geometry (ROADMAP step 8.2). Display only: no structural
result changes.

References: conventions (CSI Analysis Reference Manual, frame element local axes: for a
horizontal member axis 2 points up (+Z), for a vertical member axis 2 is +X, the section rotation
angle turns axes 2 and 3 about axis 1; section depth t3 along axis 2, width t2 along axis 3);
plane geometry (area of an I outline 2 b tf + (h - 2 tf) tw; rectangle A = b h, I = b h^3 / 12).
"""
import math

import numpy as np
import pytest

from rafistruct import Material, Section
from rafistruct.gui.display import DisplayOptions
from rafistruct.gui.geometry import extrude_outline, section_outline, shell_slab, shrink_points


def _area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def test_section_outlines():
    h, b, tf, tw = 0.4, 0.18, 0.0135, 0.0086
    out, how = section_outline(Section.i_shape("I", "S", h, b, tf, tw))
    assert how == "exact" and len(out) == 12
    assert np.ptp(out[:, 0]) == pytest.approx(h) and np.ptp(out[:, 1]) == pytest.approx(b)
    assert _area(out) == pytest.approx(2 * b * tf + (h - 2 * tf) * tw, rel=1e-12)
    out, _ = section_outline(Section.rectangle("R", "C", 0.6, 0.3))
    assert np.ptp(out[:, 0]) == pytest.approx(0.6) and np.ptp(out[:, 1]) == pytest.approx(0.3)
    out, _ = section_outline(Section.circle("C", "C", 0.5))
    assert np.allclose(np.hypot(out[:, 0], out[:, 1]), 0.25)
    # general section: rectangle with the same A and I3
    A, I3 = 0.02, 4.0e-4
    out, how = section_outline(Section("G", "S", A=A, I2=1e-4, I3=I3, J=1e-4))
    hh, bb = np.ptp(out[:, 0]), np.ptp(out[:, 1])
    assert how == "equivalent" and hh * bb == pytest.approx(A) and bb * hh ** 3 / 12 == \
        pytest.approx(I3)


@pytest.mark.parametrize("xi, xj, angle, e2", [
    ((0, 0, 0), (5, 0, 0), 0.0, (0, 0, 1)),        # horizontal beam: axis 2 up
    ((0, 0, 0), (0, 0, 3), 0.0, (1, 0, 0)),        # column: axis 2 = +X
    ((0, 0, 0), (0, 4, 0), 90.0, (1, 0, 0)),       # beam along Y turned 90 deg: axis 2 = old axis 3
    ((0, 0, 0), (5, 0, 0), 30.0, (0, -0.5, math.sqrt(3) / 2)),
])
def test_extrusion_follows_the_local_axes(xi, xj, angle, e2):
    """The depth of a rectangle (along local 2) must point along the local axis 2."""
    out = np.array([[0.5, 0.0], [0.5, 0.1], [-0.5, 0.1], [-0.5, 0.0]])   # depth 1 along y2
    pts, faces = extrude_outline(xi, xj, out, angle)
    assert np.allclose(pts[0] - np.asarray(xi, float), 0.5 * np.asarray(e2), atol=1e-12)
    assert np.allclose(pts[4] - pts[0], np.asarray(xj, float) - np.asarray(xi, float))
    # VTK face list: 2 caps of 4 points + 4 side quads
    assert len(faces) == 2 * 5 + 4 * 5
    pts_s, _ = extrude_outline(xi, xj, out, angle, shrink=0.1)
    L = np.linalg.norm(np.subtract(xj, xi))
    assert np.linalg.norm(pts_s[4] - pts_s[0]) == pytest.approx(0.8 * L)


def test_shell_slab_and_shrink():
    quad = np.array([[0, 0, 0], [4, 0, 0], [4, 3, 0], [0, 3, 0]], float)
    pts, faces = shell_slab(quad, 0.2)
    assert np.allclose(pts[:4, 2], -0.1) and np.allclose(pts[4:, 2], 0.1)
    assert len(faces) == 6 * 5
    q = shrink_points(quad, 0.5)
    assert np.allclose(q.mean(0), quad.mean(0)) and np.ptp(q[:, 0]) == pytest.approx(2.0)


def test_display_options_round_trip_and_errors():
    o = DisplayOptions(view_type="extrude", color_by="groups", frame_labels=True)
    assert DisplayOptions.from_dict(o.to_dict()) == o
    assert DisplayOptions.from_dict({"view_type": "extrude", "unknown": 1}).view_type == "extrude"
    assert DisplayOptions.from_dict({}) == DisplayOptions()
    with pytest.raises(ValueError, match="view_type"):
        DisplayOptions(view_type="offset").check()
    with pytest.raises(ValueError, match="color_by"):
        DisplayOptions.from_dict({"color_by": "rainbow"})


def test_rectangle_from_two_corners():
    """Two opposite corners, in any order, in a horizontal or vertical plane."""
    from rafistruct.gui.geometry import rectangle
    got = [tuple(p) for p in rectangle((5, 1, 3), (0, 4, 3))]
    assert got == [(0, 1, 3), (5, 1, 3), (5, 4, 3), (0, 4, 3)]
    assert [tuple(p) for p in rectangle((2, 0, 0), (2, 4, 3), 0)] == [(2, 0, 0), (2, 4, 0), (2, 4, 3), (2, 0, 3)]
    assert rectangle((0, 0, 0), (5, 0, 0)) is None          # on one line
    assert rectangle((0, 0, 0), (5, 4, 3)) is None          # not in a horizontal or vertical plane
    assert rectangle((0, 0, 0), (5, 4, 0), 1) is None       # not in the plane of an elevation
