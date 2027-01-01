"""Shell tests added from the mutation testing report (ROADMAP 2.5.4).

References:
- default local axes of an area element (CSI Analysis Reference Manual, chapter "The Shell
  Element", section "Default Orientation"): local 3 is normal to the element by the right-hand
  rule; for a warped element it is normal to the plane through the midpoints of the four sides;
  the 3-2 plane is vertical with local 2 upward, and when the element is horizontal (sine of the
  angle between local 3 and Z below 1e-3) local 2 is +Y.
- The midpoints of the sides of any quadrilateral form a parallelogram whose sides are parallel to
  the diagonals (Varignon's theorem), so that normal is diagonal x diagonal.
- Consistent nodal loads of a uniform pressure q on a bilinear element reproduce the resultant
  q A and its first moments q A x_c, q A y_c, because the shape functions reproduce x and y
  exactly; trapezoid area (a + b) h / 2 and centroid h (2b + a) / (3 (a + b)) from the base a
  (geometry).
- Pure in-plane bending of a cantilever (plane stress): S. Timoshenko, J. N. Goodier, "Theory of
  Elasticity", 3rd ed., McGraw-Hill 1970, section 21: sigma_x = -M y / I, linear in y.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, Material, Model
from rafistruct.shell import ShellElement, shell_local_axes

E, NU = 3.25e7, 0.2
KINDS = ["thin", "thick"]


def test_local_axes_of_an_inclined_element():
    xyz = np.array([(0, 0, 0), (2, 0, 0), (2, 1, 1), (0, 1, 1)], float)
    R = shell_local_axes(xyz)
    s = 1 / math.sqrt(2)
    np.testing.assert_allclose(R, [[1, 0, 0], [0, s, s], [0, -s, s]], atol=1e-14)


def test_local_axes_of_a_warped_element_use_the_mid_side_plane():
    xyz = np.array([(0, 0, 0), (3, 0, 0.2), (3.5, 2, -0.1), (0.2, 2.5, 0.3)], float)
    mids = [(xyz[k] + xyz[(k + 1) % 4]) / 2 for k in range(4)]
    n = np.cross(mids[1] - mids[0], mids[2] - mids[1])
    R = shell_local_axes(xyz)
    np.testing.assert_allclose(R[2], n / np.linalg.norm(n), atol=1e-14)
    np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-14)


@pytest.mark.parametrize("sine", [7e-4, 2e-3])
def test_local_axes_of_nearly_horizontal_elements(sine):
    """Element tilted about the Y axis, local 3 = (-sin, 0, cos). Below 1e-3 the horizontal rule
    gives local 2 = +Y; above it local 2 is upward in the element plane, (cos, 0, sin)."""
    c = math.sqrt(1 - sine ** 2)
    xyz = np.array([(0, 0, 0), (2 * c, 0, 2 * sine), (2 * c, 2, 2 * sine), (0, 2, 0)])
    R = shell_local_axes(xyz)
    np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-14)
    np.testing.assert_allclose(R[2], [-sine, 0, c], atol=1e-14)
    e2 = [0, 1, 0] if sine < 1e-3 else [c, 0, sine]
    np.testing.assert_allclose(R[1], e2, atol=1e-14)
    # tilted about X instead: local 2 stays in the element plane and the axes stay orthonormal
    xyz = np.array([(0, 0, 0), (2, 0, 0), (2, 2 * c, 2 * sine), (0, 2 * c, 2 * sine)])
    R = shell_local_axes(xyz)
    np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-14)
    np.testing.assert_allclose(R[1], [0, c, sine], atol=1e-14)


@pytest.mark.parametrize("kind", KINDS)
def test_general_quadrilateral_pressure_resultant_and_first_moments(kind):
    """Irregular convex quadrilateral: area and centroid from the shoelace formulas."""
    q = 5.0
    pts = [(0.0, 0.0), (4.0, 0.5), (3.2, 3.0), (0.7, 2.2)]
    xyz = [(x, y, 0.0) for x, y in pts]
    el = ShellElement(xyz, E, NU, 0.2, kind)
    fz = el.surface_load(np.array([0.0, 0.0, -q]))[2::6][:4]
    cross = [pts[k][0] * pts[(k + 1) % 4][1] - pts[(k + 1) % 4][0] * pts[k][1] for k in range(4)]
    area = sum(cross) / 2
    xc = sum((pts[k][0] + pts[(k + 1) % 4][0]) * cross[k] for k in range(4)) / (6 * area)
    yc = sum((pts[k][1] + pts[(k + 1) % 4][1]) * cross[k] for k in range(4)) / (6 * area)
    assert el.area == pytest.approx(area, rel=1e-12)
    assert fz.sum() == pytest.approx(-q * area, rel=1e-12)
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    assert fz @ xs == pytest.approx(-q * area * xc, rel=1e-12)
    assert fz @ ys == pytest.approx(-q * area * yc, rel=1e-12)


@pytest.mark.parametrize("kind", KINDS)
def test_thickness_and_area_validation(kind):
    square = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    with pytest.raises(ValueError, match="thickness must be positive"):
        ShellElement(square, E, NU, 0.0, kind)
    with pytest.raises(ValueError, match="Unknown shell type 'THIN'"):
        ShellElement(square, E, NU, 0.2, "THIN")
    assert ShellElement(square, E, NU, 0.2).shell_type == "thin"
    assert ShellElement(square, E, NU, 0.2, kind).shell_type == kind


@pytest.mark.parametrize("kind", KINDS)
def test_warping_measure(kind):
    """Flat element away from the origin: 0. Corners 2 and 4 raised by h: deviation h / 2 from the
    mean plane divided by sqrt(area), area = 4 + O(h^2)."""
    flat = [(10, 10, 5), (12, 10, 5), (12, 12, 5), (10, 12, 5)]
    assert ShellElement(flat, E, NU, 0.2, kind).warping == pytest.approx(0.0, abs=1e-15)
    h = 1e-4
    warped = [(0, 0, 0), (2, 0, h), (2, 2, 0), (0, 2, h)]
    assert ShellElement(warped, E, NU, 0.2, kind).warping == pytest.approx(h / 2 / 2.0, rel=1e-6)


def _in_plane_bending(kind):
    """Cantilever 4 x 1 m bent in its plane by a linear end traction (same model as
    tests/test_shell_types.py::test_membrane_pure_in_plane_bending_is_exact)."""
    L, h, t, M = 4.0, 1.0, 0.2, 30.0
    m = Model()
    m.add_material(Material("C", E, 0.0))
    m.add_shell_section("S", "C", t, kind)
    g = m.mesh_quad("P", [(0, -h / 2, 0), (L, -h / 2, 0), (L, h / 2, 0), (0, h / 2, 0)], 8, 2, "S")
    for row in g:
        nd = m.nodes[row[0]]
        nd.restraint = (True, abs(nd.y) < 1e-9, True, True, True, True)
    for row in g[1:]:
        for name in row[1:]:
            m.nodes[name].restraint = (False, False, True, True, True, True)
    I = t * h ** 3 / 12
    m.add_load_case("M")
    ys = [m.nodes[row[-1]].y for row in g]
    for k, row in enumerate(g):
        fx = 0.0
        if k > 0:
            s0, s1 = -M * ys[k - 1] / I * t, -M * ys[k] / I * t
            fx += (ys[k] - ys[k - 1]) * (s0 / 6 + s1 / 3)
        if k < len(g) - 1:
            s0, s1 = -M * ys[k] / I * t, -M * ys[k + 1] / I * t
            fx += (ys[k + 1] - ys[k]) * (s0 / 3 + s1 / 6)
        m.add_nodal_load("M", row[-1], FX=fx)
    m.add_combination("ENV", {"M": 2.0}, kind="envelope")
    return m, M, I, t


@pytest.mark.parametrize("kind", KINDS)
def test_shell_forces_at_centre_and_envelope_factor(kind):
    m, M, I, t = _in_plane_bending(kind)
    r = Analysis(m).run()
    np.testing.assert_allclose(r.base_reaction("M")[:3], 0.0, atol=1e-9 * M)
    sh = "P_3_1"                                    # top row: y from 0 to 0.5
    yc = np.mean([m.nodes[n].y for n in m.shells[sh].nodes])
    f = r.shell_forces("M", sh)
    assert f["F11"] == pytest.approx(-M * yc / I * t, rel=1e-9)
    assert r.shell_forces("M", sh, "center") == f
    y3 = m.nodes[m.shells[sh].nodes[3]].y
    hi, lo = r.shell_forces("ENV", sh, 3)
    assert hi["F11"] == pytest.approx(-2.0 * M * y3 / I * t, rel=1e-9) and lo["F11"] == hi["F11"]
    hi_c, lo_c = r.shell_forces("ENV", sh)
    assert hi_c["F11"] == pytest.approx(-2.0 * M * yc / I * t, rel=1e-9) and lo_c == hi_c


@pytest.mark.parametrize("kind", KINDS)
def test_shell_self_weight_factor(kind):
    a, b, t, gamma = 3.0, 2.0, 0.25, 25.0
    m = Model()
    m.add_material(Material("C", E, NU, weight=gamma))
    m.add_shell_section("S", "C", t, kind)
    m.mesh_quad("P", [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)], 2, 2, "S")
    for nd in m.nodes.values():
        nd.restraint = (True,) * 6
    m.add_load_case("DEAD2", self_weight=2.0)
    r = Analysis(m).run()
    assert r.base_reaction("DEAD2")[2] == pytest.approx(2.0 * gamma * t * a * b, rel=1e-12)


# --- MacNeal-Harder patch tests ---------------------------------------------------------------
# R. H. MacNeal, R. L. Harder, "A proposed standard set of problems to test finite element
# accuracy", Finite Elements in Analysis and Design 1 (1985) 3-20, section 2 (patch test):
# rectangle 0.24 x 0.12 with four distorted interior nodes, E = 1e6, nu = 0.25, t = 0.001;
# displacements of the boundary nodes from a field of constant strain or constant curvature.
# Membrane: u = 1e-3 (x + y/2), v = 1e-3 (y + x/2) -> sigma_x = sigma_y = 1333, tau_xy = 400.
# Bending: w = 1e-3 (1 + x + 2y + x^2 + xy + y^2) / 2, rotations from the slopes -> surface
# stresses sigma_x = sigma_y = 0.667, tau_xy = 0.200 (moments = stress t^2 / 6), no shear force.
MH_E, MH_NU, MH_T = 1.0e6, 0.25, 0.001
MH_NODES = {"1": (0.0, 0.0), "2": (0.24, 0.0), "3": (0.24, 0.12), "4": (0.0, 0.12),
            "5": (0.04, 0.02), "6": (0.18, 0.03), "7": (0.16, 0.08), "8": (0.08, 0.08)}
MH_ELEMENTS = {"E1": "1265", "E2": "2376", "E3": "3487", "E4": "4158", "E5": "5678"}
MH_BOUNDARY = ("1", "2", "3", "4")


def _mh_patch(kind, case):
    m = Model()
    m.add_material(Material("M", MH_E, MH_NU))
    m.add_shell_section("S", "M", MH_T, kind)
    for n, (x, y) in MH_NODES.items():
        m.add_node(n, x, y, 0.0)
    for e, nodes in MH_ELEMENTS.items():
        m.add_shell(e, list(nodes), "S")
    m.add_load_case("G")
    for n, (x, y) in MH_NODES.items():
        bnd = n in MH_BOUNDARY
        if case == "membrane":
            m.nodes[n].restraint = (bnd, bnd, True, True, True, True)
            if bnd:
                m.add_ground_displacement("G", n, UX=1e-3 * (x + y / 2), UY=1e-3 * (y + x / 2))
        else:
            m.nodes[n].restraint = (True, True, bnd, bnd, bnd, True)
            if bnd:
                w = 1e-3 * (1 + x + 2 * y + x * x + x * y + y * y) / 2
                dwdx = 1e-3 * (1 + 2 * x + y) / 2
                dwdy = 1e-3 * (2 + x + 2 * y) / 2
                # right-hand rule, Z up: RX = dw/dy, RY = -dw/dx
                m.add_ground_displacement("G", n, UZ=w, RX=dwdy, RY=-dwdx)
    return m


@pytest.mark.parametrize("kind", KINDS)
def test_macneal_harder_membrane_patch(kind):
    m = _mh_patch(kind, "membrane")
    r = Analysis(m).run()
    np.testing.assert_allclose(r.base_reaction("G")[:3], 0.0, atol=1e-9)
    sx = MH_E / (1 - MH_NU) * 1e-3                   # 1333.3
    txy = MH_E / (2 * (1 + MH_NU)) * 1e-3            # 400
    for e in MH_ELEMENTS:
        for where in ("center", 0, 1, 2, 3):
            f = r.shell_forces("G", e, where)
            assert f["F11"] == pytest.approx(sx * MH_T, rel=1e-6), (e, where)
            assert f["F22"] == pytest.approx(sx * MH_T, rel=1e-6), (e, where)
            assert f["F12"] == pytest.approx(txy * MH_T, rel=1e-6), (e, where)


@pytest.mark.parametrize("kind", KINDS)
def test_macneal_harder_bending_patch(kind):
    m = _mh_patch(kind, "bending")
    r = Analysis(m).run()
    np.testing.assert_allclose(r.base_reaction("G")[:3], 0.0, atol=1e-12)
    D = MH_E * MH_T ** 3 / (12 * (1 - MH_NU ** 2))
    mxx = D * (1e-3 + MH_NU * 1e-3)                  # surface stress 0.667
    mxy = D * (1 - MH_NU) * 0.5e-3                   # surface stress 0.200
    assert 6 * mxx / MH_T ** 2 == pytest.approx(0.6667, rel=1e-4)
    assert 6 * mxy / MH_T ** 2 == pytest.approx(0.2, rel=1e-12)
    for e in MH_ELEMENTS:
        for where in ("center", 0, 1, 2, 3):
            f = r.shell_forces("G", e, where)
            # w curves upward (bowl): bottom fibre in tension, M11, M22 positive
            assert f["M11"] == pytest.approx(mxx, rel=1e-6), (e, where)
            assert f["M22"] == pytest.approx(mxx, rel=1e-6), (e, where)
            assert abs(f["M12"]) == pytest.approx(mxy, rel=1e-6), (e, where)
            assert abs(f["V13"]) < 1e-6 * mxx / 0.12 and abs(f["V23"]) < 1e-6 * mxx / 0.12


@pytest.mark.parametrize("kind", KINDS)
def test_forces_default_to_the_element_centre(kind):
    m = _mh_patch(kind, "membrane")
    r = Analysis(m).run()
    el = r.shell_elements["E1"]
    U = r.results["G"].U[r._shell_dofs("E1")]
    assert el.forces(U) == el.forces(U, 0.0, 0.0)


def test_thick_rejects_a_concave_quadrilateral():
    arrow = [(0, 0, 0), (2, 0, 0), (0.5, 0.5, 0), (0, 2, 0)]
    with pytest.raises(ValueError, match="distorted"):
        ShellElement(arrow, E, NU, 0.2, "thick")


@pytest.mark.parametrize("kind", KINDS)
def test_in_plane_bending_along_y_forces_at_nodes(kind):
    """Cantilever along +Y bent in its plane: F22 = -M x t / I varies along local 1 (element xi
    direction); exact at the nodes and at the centre. The element forces default to the centre."""
    L, h, t, M = 4.0, 1.0, 0.2, 30.0
    m = Model()
    m.add_material(Material("C", E, 0.0))
    m.add_shell_section("S", "C", t, kind)
    g = m.mesh_quad("P", [(-h / 2, 0, 0), (h / 2, 0, 0), (h / 2, L, 0), (-h / 2, L, 0)], 2, 8, "S")
    for name in g[0]:
        nd = m.nodes[name]
        nd.restraint = (abs(nd.x) < 1e-9, True, True, True, True, True)
    for row in g[1:]:
        for name in row:
            m.nodes[name].restraint = (False, False, True, True, True, True)
    I = t * h ** 3 / 12
    m.add_load_case("M")
    xs = [m.nodes[n].x for n in g[-1]]
    for k, name in enumerate(g[-1]):
        fy = 0.0
        if k > 0:
            s0, s1 = -M * xs[k - 1] / I * t, -M * xs[k] / I * t
            fy += (xs[k] - xs[k - 1]) * (s0 / 6 + s1 / 3)
        if k < len(xs) - 1:
            s0, s1 = -M * xs[k] / I * t, -M * xs[k + 1] / I * t
            fy += (xs[k + 1] - xs[k]) * (s0 / 3 + s1 / 6)
        m.add_nodal_load("M", name, FY=fy)
    r = Analysis(m).run()
    np.testing.assert_allclose(r.base_reaction("M")[:3], 0.0, atol=1e-9 * M)
    sh = "P_1_3"                                    # x from 0 to 0.5
    for k, n in enumerate(m.shells[sh].nodes):
        f = r.shell_forces("M", sh, k)
        assert f["F22"] == pytest.approx(-M * m.nodes[n].x / I * t, rel=1e-9), k
    xc = np.mean([m.nodes[n].x for n in m.shells[sh].nodes])
    assert r.shell_forces("M", sh)["F22"] == pytest.approx(-M * xc / I * t, rel=1e-9)
    el = r.shell_elements[sh]
    U = r.results["M"].U[r._shell_dofs(sh)]
    assert el.forces(U) == el.forces(U, 0.0, 0.0)
    assert el.forces(U)["F22"] == pytest.approx(-M * xc / I * t, rel=1e-9)
