"""Tests of the shell element against analytical solutions."""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section

FREE_RZ_FIXED = (False, False, False, False, False, True)


def _plate_model(a=4.0, t=0.2, nu=0.3, n=16, reverse=False, q=10.0):
    m = Model()
    m.add_material(Material("C", 3e7, nu))
    m.add_shell_section("S", "C", t)
    corners = [(0, 0, 0), (a, 0, 0), (a, a, 0), (0, a, 0)]
    if reverse:
        corners = corners[::-1]
    m.mesh_quad("P", corners, n, n, "S")
    for nd in m.nodes.values():
        edge = min(abs(nd.x), abs(nd.x - a), abs(nd.y), abs(nd.y - a)) < 1e-9
        nd.restraint = (False, False, edge, False, False, True)
    m.nodes[m.find_node(0, 0, 0)].restraint = (True, True, True, False, False, True)
    m.nodes[m.find_node(a, 0, 0)].restraint = (False, True, True, False, False, True)
    m.add_load_case("Q")
    for s in m.shells:
        m.add_shell_load("Q", s, "Gravity", q)
    return m


@pytest.mark.parametrize("reverse", [False, True])
def test_navier_simply_supported_plate(reverse):
    a, t, nu, q = 4.0, 0.1, 0.3, 10.0
    m = _plate_model(a, t, nu, 16, reverse, q)
    res = Analysis(m).run()
    D = 3e7 * t ** 3 / (12 * (1 - nu ** 2))
    c = m.find_node(a / 2, a / 2, 0)
    # Navier (Timoshenko & Woinowsky-Krieger, table 8): w = 0.00406 q a^4 / D, M = 0.0479 q a^2
    assert res.displacement("Q", c)[2] == pytest.approx(-0.00406 * q * a ** 4 / D, rel=0.02)
    sh = next(s for s, v in m.shells.items() if c in v.nodes)
    f = res.shell_forces("Q", sh, m.shells[sh].nodes.index(c))
    sign = -1.0 if reverse else 1.0  # reversed node order: axis 3 points down
    assert sign * f["M11"] == pytest.approx(0.0479 * q * a ** 2, rel=0.03)
    assert sign * f["M22"] == pytest.approx(0.0479 * q * a ** 2, rel=0.03)
    # total reaction = total load
    assert res.base_reaction("Q")[2] == pytest.approx(q * a * a, rel=1e-9)


def _strip(load):
    m = Model()
    m.add_material(Material("C", 3e7, 0.0))
    m.add_shell_section("S", "C", 0.2)
    g = m.mesh_quad("P", [(0, 0, 0), (4, 0, 0), (4, 1, 0), (0, 1, 0)], 8, 2, "S")
    for row in g:
        m.nodes[row[0]].restraint = FIXED
    m.add_load_case("L")
    for row in g:
        w = 0.25 if row is g[0] or row is g[-1] else 0.5
        m.add_nodal_load("L", row[-1], **{k: v * w for k, v in load.items()})
    return m, Analysis(m).run()


def test_cantilever_strip_bending_and_shear():
    m, a = _strip({"FZ": -1.0})
    f = a.shell_forces("L", "P_3_0")  # element centre, x = 1.75
    assert f["M11"] == pytest.approx(-(4 - 1.75), rel=1e-3)  # negative moment: top fibre in tension
    assert f["V13"] == pytest.approx(-1.0, rel=1e-3)
    E, I = 3e7, 1.0 * 0.2 ** 3 / 12
    tip = m.find_node(4, 0.5, 0)
    shear = 1.0 * 4 / (3e7 / 2 * 0.2 * 5 / 6)
    assert a.displacement("L", tip)[2] == pytest.approx(-(4 ** 3 / (3 * E * I) + shear), rel=2e-3)


def test_cantilever_strip_membrane():
    m, a = _strip({"FX": 10.0})
    f = a.shell_forces("L", "P_3_0")
    assert f["F11"] == pytest.approx(10.0, rel=1e-3)
    assert abs(f["F22"]) < 1e-2 and abs(f["M11"]) < 1e-6
    tip = m.find_node(4, 0.5, 0)
    assert a.displacement("L", tip)[0] == pytest.approx(10.0 * 4 / (3e7 * 0.2), rel=1e-6)


@pytest.mark.parametrize("reverse", [False, True])
def test_pure_twist_corner_load(reverse):
    """Plate supported at 3 corners, point load at the fourth corner: pure twist M12 = -P/2."""
    m = Model()
    m.add_material(Material("C", 3e7, 0.25))
    m.add_shell_section("S", "C", 0.1)
    corners = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0)]
    if reverse:
        corners = [corners[0], corners[3], corners[2], corners[1]]
    m.mesh_quad("P", corners, 4, 4, "S")
    for nd in m.nodes.values():
        nd.restraint = FREE_RZ_FIXED
    m.nodes[m.find_node(0, 0, 0)].restraint = (True, True, True, False, False, True)
    m.nodes[m.find_node(2, 0, 0)].restraint = (False, True, True, False, False, True)
    m.nodes[m.find_node(0, 2, 0)].restraint = (True, False, True, False, False, True)
    m.add_load_case("P")
    m.add_nodal_load("P", m.find_node(2, 2, 0), FZ=-1.0)
    a = Analysis(m).run()
    f = a.shell_forces("P", "P_1_1")
    assert f["M12"] == pytest.approx(-0.5, rel=5e-3)
    assert abs(f["M11"]) < 1e-3 and abs(f["M22"]) < 1e-3


def test_shear_wall_in_plane():
    """Cantilever wall with a horizontal load at the top: reactions and normal stress at the base."""
    m = Model()
    m.add_material(Material("C", 3e7, 0.2))
    m.add_shell_section("W", "C", 0.25)
    B, H, P = 3.0, 6.0, 120.0
    g = m.mesh_quad("W", [(0, 0, 0), (B, 0, 0), (B, 0, H), (0, 0, H)], 12, 24, "W")
    for name in g[0]:
        m.nodes[name].restraint = FIXED
    m.add_load_case("H")
    top = g[-1]
    for k, name in enumerate(top):
        w = 0.5 if k in (0, len(top) - 1) else 1.0
        m.add_nodal_load("H", name, FX=P * w / (len(top) - 1))
    a = Analysis(m).run()
    base = a.base_reaction("H")
    assert base[0] == pytest.approx(-P, rel=1e-9)
    # Vertical wall: axis 2 points up (+Z), F22 is the vertical axial force.
    # At height H/2, by beam theory: F22 = ± M / (B^2/6) at the edge.
    k = 6  # element row at mid height (z = 3.125 at the centre)
    edge = a.shell_forces("H", f"W_0_{k}", 3)   # top-left node of the element
    z = m.nodes[m.shells[f"W_0_{k}"].nodes[3]].z
    M = P * (H - z)
    assert abs(edge["F22"]) == pytest.approx(M / (B ** 2 / 6), rel=0.03)
    tip = m.find_node(B, 0, H)
    E, G, t = 3e7, 3e7 / 2.4, 0.25
    I = t * B ** 3 / 12
    expected = P * H ** 3 / (3 * E * I) + P * H / (G * t * B * 5 / 6)
    assert a.displacement("H", tip)[0] == pytest.approx(expected, rel=0.03)


def test_slab_on_beams_equilibrium_and_combos():
    m = Model()
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("B", "C30", 0.5, 0.25))
    m.add_section(Section.rectangle("COL", "C30", 0.3, 0.3))
    m.add_shell_section("SLAB", "C30", 0.15)
    m.mesh_quad("S", [(0, 0, 3), (6, 0, 3), (6, 5, 3), (0, 5, 3)], 6, 5, "SLAB")
    for k, (x, y) in enumerate([(0, 0), (6, 0), (6, 5), (0, 5)]):
        m.add_node(f"F{k}", x, y, 0, restraint=FIXED)
        m.add_frame(f"C{k}", f"F{k}", m.find_node(x, y, 3), "COL")
    # edge beams divided along the shell mesh
    for y in (0, 5):
        xs = [i for i in range(7)]
        for i in range(6):
            m.add_frame(f"BX{y}_{i}", m.find_node(xs[i], y, 3), m.find_node(xs[i + 1], y, 3), "B")
    for x in (0, 6):
        for j in range(5):
            m.add_frame(f"BY{x}_{j}", m.find_node(x, j, 3), m.find_node(x, j + 1, 3), "B")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 4.0)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    m.add_combination("ENV", {"DEAD": 1.0, "ULS": 1.0}, kind="envelope")
    a = Analysis(m).run()
    W_slab = 25 * 0.15 * 30
    W_beam = 25 * 0.125 * 22
    W_col = 25 * 0.09 * 3 * 4
    assert a.base_reaction("DEAD")[2] == pytest.approx(W_slab + W_beam + W_col, rel=1e-9)
    assert a.base_reaction("LIVE")[2] == pytest.approx(4.0 * 30, rel=1e-9)
    f1, fd, fl = (a.shell_forces(c, "S_3_2") for c in ("ULS", "DEAD", "LIVE"))
    for k in f1:
        assert f1[k] == pytest.approx(1.35 * fd[k] + 1.5 * fl[k], abs=1e-9)
    mx, mn = a.shell_forces("ENV", "S_3_2")
    assert mx["M11"] >= mn["M11"]


def test_shell_save_load(tmp_path):
    m = _plate_model(n=4)
    p = tmp_path / "p.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    a1, a2 = Analysis(m).run(), Analysis(m2).run()
    c = m.find_node(2, 2, 0)
    np.testing.assert_allclose(a1.displacement("Q", c), a2.displacement("Q", c))
