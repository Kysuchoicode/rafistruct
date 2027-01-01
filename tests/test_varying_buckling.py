"""Critical load factors of I-section members whose section varies (ROADMAP 13.17b), rafistruct/design/varying_buckling.py.

References, independent of RafiStruct:
- [A07] A. Andrade, D. Camotim, P. Borges Dinis, "Lateral-torsional buckling of singly symmetric web-tapered thin-walled I-beams: 1D model
  vs. shell FEA", Computers and Structures 85 (2007) 1343-1359: Fig. 3 (p. 1351), Tables 1, 3, 4 and 5, critical loads in kN by their line
  model (1D) and by ABAQUS shell elements (FEM);
- [P397] SCI P397, 2012, Appendix C.1 and C.2: closed forms for a member held along its tension flange;
- closed forms: Euler, NCCI SN003b (uniform moment), and the pinned column with I growing with x^2 (test_nonprismatic_p_delta.py).
"""
import math

import numpy as np
import pytest

from rafistruct.design.varying_buckling import OutOfPlane, in_plane_factor, mesh, smallest_factor

E, G = 210000.0, 210000.0 / 2.6


def zero(x):
    return 0.0 * x


def _prop(h, b, tf, tw):
    def prop(x):
        hx = h(x)
        A, Iz, Iy = 2 * b * tf + hx * tw, b ** 3 * tf / 6, b * tf * hx ** 2 / 2 + tw * hx ** 3 / 12
        return {"h": hx, "Iz": Iz, "It": (2 * b * tf ** 3 + hx * tw ** 3) / 3, "r02": (Iy + Iz) / A}
    return prop


def _cantilever(L, h_tip, b, tf, tw, height):
    """Tip load of 1 kN that acts ``height`` above the centroid; the bottom flange is in compression."""
    m = OutOfPlane(mesh(L, []), _prop(lambda x: 600.0 + (h_tip - 600.0) * x / L, b, tf, tw), E, G, [(0.0, "clamp")])
    return m.factor(zero, lambda x: -1e3 * (L - x), [(L, 1e3 * height)])


@pytest.mark.parametrize("L, line", [(2, 253.90), (4, 43.68), (6, 18.46), (8, 10.75), (10, 7.23)])
def test_prismatic_cantilevers(L, line):
    """[A07] Table 1, equal flanges, load on the top flange."""
    assert _cantilever(1e3 * L, 600.0, 180.0, 10.0, 8.0, 300.0) == pytest.approx(line, rel=1e-3)


@pytest.mark.parametrize("L, fem, line", [(4, 42.68, 47.42), (6, 22.15, 23.45), (8, 13.79, 14.21), (10, 9.26, 9.41)])
def test_tapered_cantilevers(L, fem, line):
    """[A07] Table 3, equal flanges, depth 600 to 300 mm, load on the top flange. The line model of the paper also has the slope of the flanges to
    the axis; without it the result lies between the paper's line model and its shell elements."""
    q = _cantilever(1e3 * L, 300.0, 180.0, 10.0, 8.0, 150.0)
    assert fem < q <= line and q == pytest.approx(line, rel=0.04)


@pytest.mark.parametrize("height, fem, line", [(60.0, 38.31, 38.70), (0.0, 44.36, 44.40), (-60.0, 48.40, 48.50)])
def test_strongly_tapered_cantilever_and_height_of_the_load(height, fem, line):
    """[A07] Table 4: depth 600 to 120 mm, L = 6 m, load on the top flange, at the centroid, on the bottom flange."""
    assert _cantilever(6000.0, 120.0, 150.0, 12.7, 9.5, height) == pytest.approx(line, rel=3e-3)


TABLE_5 = [(6, .4, 59.28, 65.84, 100.74, 109.75), (6, .6, 69.22, 72.55, 112.31, 118.42), (6, .8, 83.28, 85.07, 126.73, 133.26),
           (6, 1., 99.30, 100.75, 141.27, 151.28), (9, .4, 29.59, 31.03, 43.78, 45.45), (9, .6, 32.05, 32.81, 46.58, 47.55),
           (9, .8, 35.65, 36.06, 50.42, 51.31), (9, 1., 39.93, 40.24, 54.78, 55.99), (12, .4, 17.73, 18.22, 24.18, 24.67),
           (12, .6, 18.75, 19.03, 25.32, 25.61), (12, .8, 20.20, 20.36, 26.87, 27.10), (12, 1., 21.92, 22.03, 28.67, 28.94)]


@pytest.mark.parametrize("L, a, fem_top, line_top, fem, line", TABLE_5)
def test_simply_supported_beams_deepest_at_midspan(L, a, fem_top, line_top, fem, line):
    """[A07] Table 5: depth 600 mm at midspan and a 600 mm at the supports, load at midspan. The slope of the depth changes there."""
    L *= 1e3
    m = OutOfPlane(mesh(L, [L / 2]), _prop(lambda x: 600.0 * (a + (1 - a) * (1 - abs(2 * x / L - 1))), 150.0, 12.7, 9.5), E, G,
                   [(0.0, "fork"), (L, "fork")])

    def M(x):
        return 500.0 * np.minimum(x, L - x)
    for q, shell, paper in ((m.factor(zero, M, [(L / 2, 3e5)]), fem_top, line_top), (m.factor(zero, M), fem, line)):
        assert shell < q < 1.0002 * paper and q == pytest.approx(paper, rel=0.045)
        assert q == pytest.approx(shell, rel=0.08)


def test_closed_forms_of_a_uniform_member():
    L, h = 6000.0, 400.0
    prop = _prop(lambda x: h, 200.0, 15.0, 9.0)
    p = prop(0.0)
    Iw = p["Iz"] * h ** 2 / 4
    m = OutOfPlane(mesh(L, []), prop, E, G, [(0.0, "fork"), (L, "fork")])
    Nz = math.pi ** 2 * E * p["Iz"] / L ** 2
    NT = (math.pi ** 2 * E * Iw / L ** 2 + G * p["It"]) / p["r02"]
    assert m.factor(lambda x: 0 * x + 1.0, zero) == pytest.approx(min(Nz, NT), rel=1e-5)
    held = OutOfPlane(mesh(L, []), prop, E, G, [(0.0, "fork"), (L, "fork")] + [(x, "lateral") for x in mesh(L, [])])
    assert held.factor(lambda x: 0 * x + 1.0, zero) == pytest.approx(NT, rel=1e-5)
    Mcr = math.sqrt(Nz * p["r02"] * NT)
    for sign in (1.0, -1.0):
        assert m.factor(zero, lambda x: 0 * x + sign) == pytest.approx(Mcr, rel=1e-5)
    # uniform moment with compression: (1 - N/Nz)(1 - N/NT) = (M/Mcr)^2
    N, M = 0.4 * Nz, 0.3 * Mcr
    f = m.factor(lambda x: 0 * x + N, lambda x: 0 * x + M)
    assert (1 - f * N / Nz) * (1 - f * N / NT) == pytest.approx((f * M / Mcr) ** 2, rel=1e-4)
    # braced at mid-length; no twist at all; nothing that could buckle
    half = OutOfPlane(mesh(L, [L / 2]), prop, E, G, [(x, "fork") for x in (0.0, L / 2, L)])
    assert half.factor(lambda x: 0 * x + 1.0, zero) == pytest.approx(min(4 * Nz, (4 * math.pi ** 2 * E * Iw / L ** 2 + G * p["It"]) / p["r02"]), rel=1e-5)
    stiff = OutOfPlane(mesh(L, []), prop, E, G, [(0.0, "lateral"), (L, "lateral")], no_twist=True)
    assert stiff.factor(lambda x: 0 * x + 1.0, zero) == pytest.approx(Nz, rel=1e-5) and math.isinf(stiff.factor(zero, lambda x: 0 * x + 1.0))


def test_member_held_along_its_tension_flange():
    """[P397] C.1: NcrT = (pi^2 E Iz a^2 / L^2 + pi^2 E Iw / L^2 + G It) / is^2; C.2.2: Mcr0 = is^2 NcrT / (2 a), a = h / 2 to the held axis."""
    L, h = 6000.0, 595.0
    prop = _prop(lambda x: h, 300.0, 25.0, 15.0)
    p, a = prop(0.0), h / 2
    m = OutOfPlane(mesh(L, []), prop, E, G, [])
    n = len(m.nodes)
    T = np.zeros((4 * n, 2 * n))                 # v = a phi: the b flange stays
    for k in range(n):
        T[4 * k:4 * k + 4, 2 * k:2 * k + 2] = [[a, 0], [0, a], [1, 0], [0, 1]]
    is2 = p["r02"] + a * a
    NT = (math.pi ** 2 * E * p["Iz"] * (a * a + h * h / 4) / L ** 2 + G * p["It"]) / is2

    def factor(N, M):
        return smallest_factor(T.T @ m.K @ T, T.T @ m.load_matrix(N, M) @ T, [0, 2 * n - 2])
    assert factor(lambda x: 0 * x + 1.0, zero) == pytest.approx(NT, rel=1e-5)
    assert factor(zero, lambda x: 0 * x + 1.0) == pytest.approx(NT * is2 / (2 * a), rel=1e-5)


def test_in_plane():
    L, I1, r = 4000.0, 1e7, 3.0
    a = L / (r - 1)
    exact = E * I1 / a ** 2 * (0.25 + (math.pi / math.log(r)) ** 2)

    def EI(x):
        return E * I1 * (1 + x / a) ** 2
    assert in_plane_factor(mesh(L, []), EI, lambda x: 0 * x + 1.0, [0.0, L]) == pytest.approx(exact, rel=1e-5)
    third = in_plane_factor(mesh(L, [L / 3, 2 * L / 3]), lambda x: E * I1, lambda x: 0 * x + 1.0, [0.0, L / 3, 2 * L / 3, L])
    assert third == pytest.approx(9 * math.pi ** 2 * E * I1 / L ** 2, rel=1e-4)         # 8 elements for each half-wave
    assert math.isinf(in_plane_factor(mesh(L, []), EI, zero, [0.0, L]))


def test_wrong_input():
    with pytest.raises(ValueError, match="depth"):
        OutOfPlane(mesh(1000.0, [500.0]), _prop(lambda x: 300.0 if x < 500.0 else 400.0, 150.0, 10.0, 8.0), E, G, [(0.0, "fork")])
    with pytest.raises(ValueError, match="no node"):
        OutOfPlane(mesh(1000.0, []), _prop(lambda x: 300.0, 150.0, 10.0, 8.0), E, G, [(333.0, "fork")])
