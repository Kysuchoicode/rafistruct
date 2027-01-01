"""Trapezoidal distributed loads on frames (step 1.7.4a).

Independent references: PyNite, and beam theory for triangular loads (fixed-end moments w L^2 / 30 and
w L^2 / 20; simply supported beam: largest moment w L^2 / (9 sqrt 3) at L / sqrt 3).
"""
import json
import math

import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section
from rafistruct.compare_pynite import pynite_results
from rafistruct.design.framework import DesignCombination, DesignUnits, member_data
from rafistruct.element import FrameElement, LocalLoads, local_axes
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table

L, W = 6.0, 12.0


def _beam(ends=FIXED, As=0.0, release=False):
    m = Model("beam")
    m.units = "kN-m"
    m.add_material(Material("C", 3.0e7, 0.2, weight=25.0))
    m.add_section(Section("B", "C", A=0.18, I3=5.4e-3, I2=1.35e-3, J=3.7e-3, As2=As, As3=As))
    m.add_node("A", 0, 0, 0, restraint=ends)
    m.add_node("E", L, 0, 0, restraint=ends)
    pin = (False,) * 5 + (True,)
    m.add_frame("F", "A", "E", "B", release_i=pin if release else (False,) * 6,
                release_j=pin if release else (False,) * 6)
    m.add_load_case("Q")
    return m


def _run(m, total):
    a = Analysis(m).run()
    R = sum(a.reaction("Q", n)[:3] for n in m.nodes)
    assert R == pytest.approx(-np.asarray(total, float), abs=1e-9 * max(1.0, np.abs(total).max()))
    return a


def test_triangular_load_on_fixed_beam():
    """w from 0 to W: M = w L^2 / 30 and w L^2 / 20, V = 3 w L / 20 and 7 w L / 20."""
    m = _beam()
    m.add_distributed_load("Q", "F", "Gravity", 0.0, value_end=W)
    a = _run(m, [0, 0, -W * L / 2])
    i, j = (a.frame_forces_at("Q", "F", x) for x in (0.0, 1.0))
    assert (i[5], j[5]) == (pytest.approx(-W * L ** 2 / 30, rel=1e-9), pytest.approx(-W * L ** 2 / 20, rel=1e-9))
    assert (i[1], j[1]) == (pytest.approx(-3 * W * L / 20, rel=1e-9), pytest.approx(7 * W * L / 20, rel=1e-9))


def test_simply_supported_diagram():
    """V = W L (3 x^2 - 1) / 6 and M = W L^2 (x - x^3) / 6 with x = relative position."""
    m = _beam(release=True)
    m.add_distributed_load("Q", "F", "Gravity", 0.0, value_end=W)
    a = _run(m, [0, 0, -W * L / 2])
    for x in np.linspace(0, 1, 9):
        F = a.frame_forces_at("Q", "F", x)
        assert F[1] == pytest.approx(W * L * (3 * x ** 2 - 1) / 6, abs=1e-9)
        assert F[5] == pytest.approx(W * L ** 2 * (x - x ** 3) / 6, abs=1e-9)


@pytest.mark.parametrize("direction", ["Gravity", "X", "Y", "1", "2", "3"])
@pytest.mark.parametrize("v0, v1, a, b", [(5.0, 20.0, 0.0, 1.0), (20.0, 5.0, 0.25, 0.7), (-8.0, 12.0, 0.1, 0.9)])
def test_inclined_frame_matches_pynite(direction, v0, v1, a, b):
    """PyNite takes global directions only: local ones are given to it as X, Y, Z components."""
    m = _inclined()
    axes = {"Gravity": (0, 0, -1), "X": (1, 0, 0), "Y": (0, 1, 0)}
    ref, total = _inclined(), np.zeros(3)
    for f in ("F1", "F2"):
        R, length = local_axes(m.nodes[m.frames[f].node_i].xyz, m.nodes[m.frames[f].node_j].xyz, m.frames[f].angle)
        e = np.array(axes[direction] if direction in axes else R[int(direction) - 1], float)
        m.add_distributed_load("Q", f, direction, v0, a, b, value_end=v1)
        for k, d in enumerate("XYZ"):
            ref.add_distributed_load("Q", f, d, v0 * e[k], a, b, value_end=v1 * e[k])
        total += e * 0.5 * (v0 + v1) * (b - a) * length
    an = Analysis(m).run()
    assert an.displacement("Q", "K") == pytest.approx(pynite_results(ref)["Q"]["U"]["K"], rel=1e-6, abs=1e-12)
    assert sum(an.reaction("Q", n)[:3] for n in m.nodes) == pytest.approx(-total, abs=1e-8)


def _inclined():
    m = Model("inclined")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section("B", "S", A=8e-3, I3=2e-4, I2=1.5e-5, J=5e-7))
    for n, p, r in (("A", (0, 0, 0), FIXED), ("K", (1, 0.5, 4), None), ("B", (6, 1.5, 5), FIXED)):
        m.add_node(n, *p, restraint=r or (False,) * 6)
    m.add_frame("F1", "A", "K", "B")
    m.add_frame("F2", "K", "B", "B", 25.0)
    m.add_load_case("Q")
    return m


def test_shear_deformable_partial_load_equals_many_point_loads():
    """Shear deformation, partial load: fixed-end forces are the integral of those of point loads
    (4-point Gauss rule on 200 parts)."""
    el = FrameElement((0, 0, 0), (L, 0, 0), 3e7, 1.25e7, 0.18, 1.35e-3, 5.4e-3, 3.7e-3, 0.15, 0.15)
    a, b, v0, v1 = 0.8, 4.6, 7.0, -3.0
    e = np.array([0.4, 1.0, -0.6])
    got = el.fixed_end_forces(LocalLoads(dists=[(a, b, v0 * e)], ramps=[(a, b, (v1 - v0) * e)]))
    gp, gw = np.polynomial.legendre.leggauss(4)
    points = []
    for k in range(200):
        x0, h = a + (b - a) * k / 200, (b - a) / 200
        points += [(x, w * h / 2 * (v0 + (v1 - v0) * (x - a) / (b - a)) * e, np.zeros(3))
                   for x, w in zip(x0 + h * (gp + 1) / 2, gw)]
    assert got == pytest.approx(el.fixed_end_forces(LocalLoads(points=points)), abs=1e-9)


def test_equal_end_value_is_the_uniform_load():
    out = []
    for end in (None, W):
        m = _beam(As=0.15)
        m.add_distributed_load("Q", "F", "Gravity", W, 0.2, 0.8, value_end=end)
        out.append(_run(m, [0, 0, -W * 0.6 * L]).frame_forces_at("Q", "F", 0.4))
    assert (out[0] == out[1]).all()


def test_dividing_a_frame_keeps_the_result():
    doc = Document()
    doc.model = _beam(As=0.15)
    doc.model.add_distributed_load("Q", "F", "Gravity", 3.0, 0.9, 5.1, relative=False, value_end=15.0)
    total = [0, 0, -9.0 * 4.2]
    ref = _run(doc.model, total).frame_forces_at("Q", "F", 3.7, relative=False)
    names = doc.divide_frame("F", 4)
    loads = doc.model.load_cases["Q"].distributed
    assert [l.end_value for l in loads[:-1]] == pytest.approx([l.value for l in loads[1:]])
    a = _run(doc.model, total)
    assert a.frame_forces_at("Q", names[2], 0.7, relative=False) == pytest.approx(ref, abs=1e-9)


@pytest.mark.parametrize("v0, v1, x", [(0.0, W, 1 / math.sqrt(3)), (W, 0.0, 1 - 1 / math.sqrt(3))])
@pytest.mark.parametrize("n_stations", [2, 3, 11])
def test_design_stations_catch_the_largest_moment(v0, v1, x, n_stations):
    """Largest moment w L^2 / (9 sqrt 3), also with few stations."""
    m = _beam(release=True)
    m.add_distributed_load("Q", "F", "Gravity", v0, value_end=v1)
    a = Analysis(m).run()
    units = DesignUnits.from_model(m)
    d = member_data(m, a, "F", [DesignCombination("Q", "Q", 1.0)], units, n_stations)
    best = max(d.stations, key=lambda s: s["M3"])
    assert best["M3"] == pytest.approx(W * L ** 2 / (9 * math.sqrt(3)) * units.moment, rel=1e-9)
    assert best.x == pytest.approx(x * L * units.length, rel=1e-9)


@pytest.mark.parametrize("geometry", ["none", "p_delta", "large"])
def test_nonlinear_cases_use_the_load(geometry):
    """Loads small enough for every geometry to give the linear result."""
    m = _beam()
    m.add_node("T", 0, 0, 3)
    m.add_frame("C", "A", "T", "B")
    m.add_load_case("NL", analysis="nonlinear_static", geometry=geometry)
    for c in ("Q", "NL"):
        for f, d in (("F", "2"), ("C", "X")):
            m.add_distributed_load(c, f, d, 4.0, value_end=16.0)
    a = Analysis(m).run()
    assert a.displacement("NL", "T") == pytest.approx(a.displacement("Q", "T"), abs=1e-3 * abs(a.displacement("Q", "T")).max())
    for f in "FC":
        assert a.frame_forces_at("NL", f, 0.3) == pytest.approx(a.frame_forces_at("Q", f, 0.3), rel=1e-3, abs=2e-2)


def test_files_and_table():
    m = _beam()
    m.add_distributed_load("Q", "F", "Gravity", 4.0, value_end=9.0)
    m.add_distributed_load("Q", "F", "Gravity", 2.0)
    d = json.loads(json.dumps(m.to_dict()))
    assert [l.end_value for l in Model.from_dict(d).load_cases["Q"].distributed] == [9.0, 2.0]
    for l in d["load_cases"][0]["distributed"]:
        del l["value_end"]                      # a file of an older version: uniform
    assert [l.varies for l in Model.from_dict(d).load_cases["Q"].distributed] == [False, False]
    doc = Document()
    doc.model = m
    rows = build_table(doc, "Loads")[1]
    assert "end value 9" in rows[0][5] and "end value" not in rows[1][5]
