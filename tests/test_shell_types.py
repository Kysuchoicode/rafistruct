"""Shell types Thin (Kirchhoff, DKQ) and Thick (Mindlin, MITC4) against analytical solutions.

References:
- Navier series for a simply supported rectangular plate under uniform load:
  S. Timoshenko, S. Woinowsky-Krieger, "Theory of Plates and Shells", 2nd ed., McGraw-Hill 1959,
  section 30, eqs. (131)-(133) and the shear forces of section 21.
- Mindlin plate with hard simple supports (rotation about the edge normal held): the deflection is
  the Kirchhoff deflection plus the Marcus moment divided by the shear stiffness, the moments and
  shear forces equal the Kirchhoff ones:
  C. M. Wang, J. N. Reddy, K. H. Lee, "Shear Deformable Beams and Plates: Relationships with
  Classical Solutions", Elsevier 2000, chapter 5, eq. (5.2.31) w_M = w_K + M_K / (K_s G h).
- Pure in-plane bending of a cantilever (plane stress):
  S. Timoshenko, J. N. Goodier, "Theory of Elasticity", 3rd ed., McGraw-Hill 1970, section 21
  (bending of a cantilever loaded at the end; pure bending case, linear stress distribution).
"""
import json
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model
from rafistruct.shell import ShellElement

E, NU = 3.25e7, 0.2


def _navier(a, b, t, q, x, y, terms=199):
    """Kirchhoff Navier series (T&W-K section 30) and the Mindlin hard-support deflection.

    Returns (w_Kirchhoff, w_Mindlin, Mx, My, Qx) with w positive downward (load direction)."""
    D = E * t ** 3 / (12 * (1 - NU ** 2))
    G, ks = E / (2 * (1 + NU)), 5.0 / 6.0
    w = mx = my = qx = 0.0
    for m in range(1, terms + 1, 2):
        for n in range(1, terms + 1, 2):
            am, bn = m * math.pi / a, n * math.pi / b
            k2 = am ** 2 + bn ** 2
            wmn = 16 * q / (math.pi ** 2 * m * n) / (D * k2 ** 2)
            s = math.sin(am * x) * math.sin(bn * y)
            c = math.cos(am * x) * math.sin(bn * y)
            w += wmn * s
            mx += D * wmn * (am ** 2 + NU * bn ** 2) * s
            my += D * wmn * (bn ** 2 + NU * am ** 2) * s
            qx += D * wmn * am * k2 * c
    return w, w + (mx + my) / (1 + NU) / (ks * G * t), mx, my, qx


def _hard_plate(kind, n1, n2, a=6.0, b=5.0, t=0.2, q=10.0):
    m = Model()
    m.add_material(Material("C", E, NU))
    m.add_shell_section("S", "C", t, kind)
    m.mesh_quad("P", [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)], n1, n2, "S")
    for nd in m.nodes.values():
        on_x = min(abs(nd.x), abs(nd.x - a)) < 1e-9     # edges along Y: hold RX
        on_y = min(abs(nd.y), abs(nd.y - b)) < 1e-9     # edges along X: hold RY
        nd.restraint = (False, False, on_x or on_y, on_x, on_y, False)
    for xy, ux, uy in (((0, 0), True, True), ((a, 0), False, True), ((0, b), True, False)):
        nd = m.nodes[m.find_node(xy[0], xy[1], 0)]
        nd.restraint = (ux, uy, True) + tuple(nd.restraint[3:])
    m.add_load_case("Q")
    for s in m.shells:
        m.add_shell_load("Q", s, "Gravity", q)
    return m


def test_thick_plate_matches_mindlin_exact_solution():
    a, b, t, q, n1, n2 = 6.0, 5.0, 0.2, 10.0, 24, 20
    m = _hard_plate("thick", n1, n2, a, b, t, q)
    r = Analysis(m).run()
    assert r.base_reaction("Q")[2] == pytest.approx(q * a * b, rel=1e-9)
    c = m.find_node(a / 2, b / 2, 0)
    _, w_mindlin, mx, my, _ = _navier(a, b, t, q, a / 2, b / 2)
    assert -r.displacement("Q", c)[2] == pytest.approx(w_mindlin, rel=2e-3)
    sh = next(s for s, v in m.shells.items() if c in v.nodes)
    f = r.shell_forces("Q", sh, m.shells[sh].nodes.index(c))
    assert f["M11"] == pytest.approx(mx, rel=1e-2)
    assert f["M22"] == pytest.approx(my, rel=1e-2)
    # Shear force next to the support x = 0, at mid span: Mindlin hard support = Kirchhoff Qx.
    # T&W-K Qx acts downward on the +x face; V13 acts along +3 (up): V13 = -Qx.
    j = n2 // 2
    qx = _navier(a, b, t, q, 0.5 * a / n1, (j + 0.5) * b / n2)[4]
    assert r.shell_forces("Q", f"P_0_{j}")["V13"] == pytest.approx(-qx, rel=5e-3)


def test_thick_includes_shear_deformation_thin_does_not():
    """Same hard-supported plate: Thin converges to Kirchhoff, Thick to Mindlin (w_M > w_K)."""
    a, b, t, q = 6.0, 5.0, 0.2, 10.0
    w_k, w_m, *_ = _navier(a, b, t, q, a / 2, b / 2)
    for kind, expected in (("thin", w_k), ("thick", w_m)):
        m = _hard_plate(kind, 48, 40, a, b, t, q)
        r = Analysis(m).run()
        w = -r.displacement("Q", m.find_node(a / 2, b / 2, 0))[2]
        assert w == pytest.approx(expected, rel=1e-3), kind
        assert r.base_reaction("Q")[2] == pytest.approx(q * a * b, rel=1e-9)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_membrane_pure_in_plane_bending_is_exact(kind):
    """Cantilever 4 x 1 m in its plane, end moment as a linear traction (T&G section 21).

    Exact: sigma_x = -M y / I with I = t h^3 / 12, so F11 = -M y t / I per unit length;
    tip deflection v = M L^2 / (2 E I). Rectangular QM6 elements represent this exactly."""
    L, h, t, M = 4.0, 1.0, 0.2, 30.0
    m = Model()
    m.add_material(Material("C", E, 0.0))
    m.add_shell_section("S", "C", t, kind)
    g = m.mesh_quad("P", [(0, -h / 2, 0), (L, -h / 2, 0), (L, h / 2, 0), (0, h / 2, 0)], 8, 2, "S")
    for row in g:
        nd = m.nodes[row[0]]
        # root: hold u1 everywhere, u2 at the mid node only (no restraint on the Poisson effect)
        nd.restraint = (True, abs(nd.y) < 1e-9, True, True, True, True)
    for row in g[1:]:
        for name in row[1:]:
            m.nodes[name].restraint = (False, False, True, True, True, True)
    I = t * h ** 3 / 12
    m.add_load_case("M")
    # linear end traction sigma = -M y / I (compression on top for M > 0 turning +x into +y)
    # lumped exactly for a linear traction on each element edge
    ys = [m.nodes[row[-1]].y for row in g]
    for k, row in enumerate(g):
        fx = 0.0
        for y0, y1, own in ((ys[k - 1], ys[k], 1) if k > 0 else (None, None, 0),
                            (ys[k], ys[k + 1], 0) if k < len(g) - 1 else (None, None, 0)):
            if y0 is None:
                continue
            s0, s1 = -M * y0 / I * t, -M * y1 / I * t
            le = y1 - y0
            fx += le * ((s0 / 3 + s1 / 6) if own == 0 else (s0 / 6 + s1 / 3))
        m.add_nodal_load("M", row[-1], FX=fx)
    r = Analysis(m).run()
    assert np.allclose(r.base_reaction("M")[:3], 0.0, atol=1e-9 * M)
    tip = m.find_node(L, 0.0, 0)
    assert r.displacement("M", tip)[1] == pytest.approx(M * L ** 2 / (2 * E * I), rel=1e-9)
    f = r.shell_forces("M", "P_3_1", 3)      # top-left node of an element on the top row
    y = m.nodes[m.shells["P_3_1"].nodes[3]].y
    assert f["F11"] == pytest.approx(-M * y / I * t, rel=1e-9)
    assert abs(f["F22"]) < 1e-9 * M and abs(f["F12"]) < 1e-9 * M


def test_shell_type_default_validation_and_json(tmp_path):
    m = Model()
    m.add_material(Material("C", E, NU))
    assert m.add_shell_section("A", "C", 0.2).shell_type == "thin"
    m.add_shell_section("B", "C", 0.2, "thick")
    with pytest.raises(ValueError, match="shell type"):
        m.add_shell_section("X", "C", 0.2, "medium")
    with pytest.raises(ValueError, match="shell type"):
        ShellElement([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], E, NU, 0.2, "medium")
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert {k: v.shell_type for k, v in m2.shell_sections.items()} == {"A": "thin", "B": "thick"}
    # files from older versions have no shell_type field: they open as Thin
    d = json.loads(p.read_text())
    for s in d["shell_sections"]:
        s.pop("shell_type")
    p.write_text(json.dumps(d))
    assert all(s.shell_type == "thin" for s in Model.load(str(p)).shell_sections.values())
