"""Slab loads on beams, ROADMAP step 13.2.

References, independent of RafiStruct:
- [1] rectangular panel a >= b, two-way with 45 degree lines: triangle q b / 2 on the short beams, trapezoid q b / 2
  with ramps b / 2 long on the long beams (for example R. Park, W.L. Gamble, "Reinforced Concrete Slabs", 2nd ed.
  2000, tributary areas of beams); simply supported beams: Mmax = q b^3 / 24 (triangle) and
  q b (3 a^2 - b^2) / 48 (trapezoid), by statics;
- [2] geometry of the panel: areas of triangles and trapezoids, incircle of a triangle.
Equilibrium (reactions = q x area, relative error <= 1e-9) in the analysed models.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.floor import add_slab_loads, panels, slab_loads

Q = 8.0
PIN = (False, False, False, False, True, True)


def _floor(points, beams, supports=(), **k):
    m = Model()
    m.add_material(Material("C", 3e7, 0.2))
    m.add_section(Section.rectangle("B", "C", 0.5, 0.25))
    for n, (x, y) in points.items():
        m.add_node(n, x, y, 3.0, FIXED if n in supports else (False,) * 6)
    for b in beams:
        m.add_frame(b, b[0], b[1], "B", **k)
    m.add_load_case("Q")
    return m


RECT = {"A": (0, 0), "B": (6, 0), "C": (6, 4), "D": (0, 4)}


def _simple(method, span="short"):
    # CB and DC run against the others on purpose
    m = _floor(RECT, ("AB", "CB", "CD", "DA"), "ABCD", release_i=PIN, release_j=(False,) * 4 + (True, True))
    found, bad = panels(m, m.frames)
    assert len(found) == 1 and not bad and found[0].area == pytest.approx(24.0)
    rep = add_slab_loads(m, "Q", found, Q, method, span)
    assert rep.total == pytest.approx(Q * 24)
    an = Analysis(m).run()
    assert an.base_reaction("Q")[2] == pytest.approx(Q * 24, rel=1e-9)
    return m, an


def _mid(an, f):
    return an.frame_forces_at("Q", f, 0.5)[5]


def test_two_way_rectangle():
    m, an = _simple("two-way")
    a, b = 6.0, 4.0
    for f in ("AB", "CD"):
        assert _mid(an, f) == pytest.approx(Q * b * (3 * a * a - b * b) / 48, rel=1e-9)
    for f in ("CB", "DA"):
        assert _mid(an, f) == pytest.approx(Q * b ** 3 / 24, rel=1e-9)
    long = [l for l in m.load_cases["Q"].distributed if l.frame == "AB"]
    assert [(round(l.start * a, 9), round(l.end * a, 9)) for l in long] == [(0, 2), (2, 4), (4, 6)]
    assert max(l.value for l in long) == pytest.approx(Q * b / 2)


@pytest.mark.parametrize("span,loaded,free,l,w", [("short", "AB", "DA", 6.0, 2.0), ("Y", "CD", "CB", 6.0, 2.0),
                                                  ("X", "CB", "AB", 4.0, 3.0)])
def test_one_way_rectangle(span, loaded, free, l, w):
    m, an = _simple("one-way", span)
    assert _mid(an, loaded) == pytest.approx(Q * w * l * l / 8, rel=1e-9)
    assert _mid(an, free) == pytest.approx(0.0, abs=1e-9)
    assert not [x for x in m.load_cases["Q"].distributed if x.frame == free]


def _per_side(m, p, **k):
    out = {}
    for l in slab_loads(m, p, 1.0, **k):
        f = m.frames[l.frame]
        L = math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz)
        out[l.frame] = out.get(l.frame, 0.0) + (l.value + l.end_value) / 2 * (l.end - l.start) * L
    return out


def test_triangle_goes_to_the_incentre():
    """3-4-5 triangle: inradius 1, so the sides carry side x 1 / 2 [2]."""
    m = _floor({"A": (0, 0), "B": (4, 0), "C": (0, 3)}, ("AB", "BC", "CA"))
    (p,), _ = panels(m, m.frames)
    got = _per_side(m, p)
    assert got == pytest.approx({"AB": 2.0, "BC": 2.5, "CA": 1.5}, rel=1e-12)
    with pytest.raises(ValueError, match="3 sides; a one-way slab needs 4"):
        slab_loads(m, p, 1.0, "one-way")


def test_two_way_equals_counting_nearest_sides_in_an_irregular_panel():
    pts = {"A": (0, 0), "B": (7, -1), "C": (9, 3), "D": (5, 6), "E": (-1, 4)}
    m = _floor(pts, ("AB", "BC", "CD", "DE", "EA"))
    (p,), _ = panels(m, m.frames)
    X = p.points(m)
    names = [s[0][0] for s in p.sides]
    h = 0.01
    gx, gy = np.meshgrid(np.arange(-1, 9, h) + h / 2, np.arange(-1, 6, h) + h / 2)
    G = np.column_stack([gx.ravel(), gy.ravel()])
    e = np.roll(X, -1, 0) - X
    e /= np.linalg.norm(e, axis=1)[:, None]
    dist = np.column_stack([(G - x) @ np.array([-v[1], v[0]]) for x, v in zip(X, e)])
    near = dist[dist.min(1) > 0].argmin(1)
    got = _per_side(m, p)
    for k, n in enumerate(names):
        assert got[n] == pytest.approx((near == k).sum() * h * h, rel=2e-3)


def test_one_way_trapezoid_shares_the_area():
    m = _floor({"A": (0, 0), "B": (6, 0), "C": (4, 3), "D": (1, 3)}, ("AB", "BC", "CD", "DA"))
    (p,), _ = panels(m, m.frames)
    got = _per_side(m, p, method="one-way", span="Y")
    # halves of the trapezoid at mid height: width 4.5 there
    assert got == pytest.approx({"AB": (6 + 4.5) / 2 * 1.5, "CD": (4.5 + 3) / 2 * 1.5}, rel=1e-12)


def test_floor_with_divided_beams_and_loose_ends():
    """Two panels; the common beam E-F, a side divided at G (collinear), and a cantilever beam A-H."""
    pts = {"A": (0, 0), "G": (2, 0), "E": (5, 0), "B": (9, 0), "C": (9, 4), "F": (5, 4), "D": (0, 4), "H": (-2, 0)}
    m = _floor(pts, ("AG", "GE", "EB", "BC", "CF", "FD", "DA", "EF", "HA"), "ABCD")
    found, bad = panels(m, m.frames)
    assert not bad and sorted(round(p.area, 9) for p in found) == [16.0, 20.0]
    assert all(len(p.corners) == 4 for p in found)
    add_slab_loads(m, "Q", found, Q)
    assert not [l for l in m.load_cases["Q"].distributed if l.frame == "HA"]
    ef = [l for l in m.load_cases["Q"].distributed if l.frame == "EF"]
    assert len(ef) == 4                    # a triangle from each panel
    an = Analysis(m).run()
    assert an.base_reaction("Q")[2] == pytest.approx(Q * 36, rel=1e-9)


def test_areas_that_cannot_be_used_are_reported():
    ell = {"A": (0, 0), "B": (6, 0), "C": (6, 3), "D": (3, 3), "E": (3, 6), "F": (0, 6)}
    m = _floor(ell, ("AB", "BC", "CD", "DE", "EF", "FA"))
    found, bad = panels(m, m.frames)
    assert not found and "not convex" in bad[0]
    ring = {**{k: (3 * x, 3 * y) for k, (x, y) in RECT.items()}, "P": (5, 5), "R": (7, 5), "S": (7, 7), "T": (5, 7)}
    m = _floor(ring, ("AB", "BC", "CD", "DA", "PR", "RS", "ST", "TP"))
    found, bad = panels(m, m.frames)
    assert [p.area for p in found] == [4.0] and "beams inside" in bad[0]
    m = _floor({**RECT, "P": (3, -1), "R": (3, 5)}, ("AB", "BC", "CD", "DA", "PR"))
    with pytest.raises(ValueError, match="'AB' and 'PR' cross without a common node"):
        panels(m, m.frames)


def test_input_errors():
    m = _floor(RECT, ("AB", "BC", "CD", "DA"))
    (p,), _ = panels(m, m.frames)
    for args in ((1.0, "three-way"), (1.0, "one-way", "Z"), (float("nan"),)):
        with pytest.raises(ValueError, match="Slab load"):
            slab_loads(m, p, *args)
    with pytest.raises(KeyError):
        add_slab_loads(m, "NONE", [p], 1.0)
