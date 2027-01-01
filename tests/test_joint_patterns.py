"""Joint patterns (ROADMAP 13.18): pressures on shells that vary over the nodes.

References: statics (resultants of the pressure by an independent integration), the closed form of a cantilever
under a triangular load, and the double sine series of Navier for a simply supported plate under hydrostatic
pressure (S. Timoshenko, S. Woinowsky-Krieger, Theory of Plates and Shells, 2nd ed., chapter 5).
"""
import json

import numpy as np
import pytest

from rafistruct import Analysis, Model, s2k
from rafistruct.model import FIXED, Material

GAMMA = 10.0


def _model(nu=0.0, t=0.2, kind="thin"):
    m = Model("JP", units="kN-m")
    m.add_material(Material("C", E=3.0e7, nu=nu, weight=25.0))
    m.add_shell_section("S", "C", t, kind)
    m.add_load_case("W")
    m.add_joint_pattern("WATER")
    return m


def _equilibrium(an, case, total):
    R = an.base_reaction(case)[:3]
    assert np.allclose(R, -np.asarray(total), rtol=0, atol=1e-9 * np.abs(total).max())


@pytest.mark.parametrize("kind", ["thin", "thick"])
@pytest.mark.parametrize("face, sign", [("top", -1.0), ("bottom", 1.0)])
def test_a_constant_pattern_is_the_uniform_load(kind, face, sign):
    m = _model(0.2, kind=kind)
    m.mesh_quad("P", [(0, 0, 0), (4, 0, 0), (5, 3, 0), (0, 2, 0)], 3, 2, "S")
    for n in m.nodes.values():
        if n.x == 0.0:
            n.restraint = FIXED
    m.set_pattern_values("WATER", m.nodes, d=2.0)
    m.add_load_case("U")
    m.add_load_case("N")
    for s in m.shells:
        m.add_shell_pressure("W", s, face, 3.0, "WATER")
        m.add_shell_pressure("U", s, face, 6.0)
        m.add_shell_load("N", s, "Z", sign * 6.0)         # axis 3 is +Z here
    an = Analysis(m).run()
    U = [np.array([an.displacement(c, n) for n in m.nodes]) for c in ("W", "U", "N")]
    assert np.abs(U[2]).max() > 0
    for u in U[:2]:
        assert np.allclose(u, U[2], rtol=0, atol=1e-12 * np.abs(U[2]).max())


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_resultant_and_its_position_on_an_irregular_shell(kind):
    """Force and moment of the pressure against a 6 x 6 point integration over the bilinear surface."""
    m = _model(kind=kind)
    X = np.array([(0, 0, 0), (3, 0.4, 0), (3.5, 2.6, 0), (-0.3, 2.0, 0)], float)
    p = np.array([1.0, -2.0, 5.0, 3.0])
    for k in range(4):
        m.add_node(k + 1, *X[k], restraint=FIXED)
        m.set_pattern_value("WATER", str(k + 1), p[k])
    m.add_shell("A", ["1", "2", "3", "4"], "S")
    m.add_shell_pressure("W", "A", "bottom", 1.5, "WATER")
    g, w = np.polynomial.legendre.leggauss(6)
    F = M = 0.0
    for a, wa in zip(g, w):
        for b, wb in zip(g, w):
            N = 0.25 * np.array([(1 - a) * (1 - b), (1 + a) * (1 - b), (1 + a) * (1 + b), (1 - a) * (1 + b)])
            da = 0.25 * np.array([-(1 - b), 1 - b, 1 + b, -(1 + b)]) @ X
            db = 0.25 * np.array([-(1 - a), -(1 + a), 1 + a, 1 - a]) @ X
            f = 1.5 * (N @ p) * np.cross(da, db) * wa * wb
            F, M = F + f, M + np.cross(N @ X, f)
    an = Analysis(m).run()
    R = an.base_reaction("W")
    assert np.allclose(R[:3], -F, rtol=1e-12, atol=1e-12)
    assert np.allclose(R[3:], -M, rtol=1e-12, atol=1e-12)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_basement_wall_under_water(kind):
    """Cantilever wall, height h, water to the top, nu = 0: base moment g h^3 / 6, base shear g h^2 / 2, deflection
    of the top g h^5 / (30 E I), with the shear part g h^3 / (6 G A 5/6) for thick shells."""
    h, b, t, n = 3.0, 1.0, 0.3, 24
    m = _model(0.0, t, kind)
    m.mesh_quad("W", [(0, 0, 0), (b, 0, 0), (b, 0, h), (0, 0, h)], 2, n, "S")     # axis 3 is -Y
    for x in m.nodes.values():
        if x.z == 0.0:
            x.restraint = FIXED
    m.set_pattern_values("WATER", m.nodes, c=-GAMMA, d=GAMMA * h, restriction="no_negative")
    for s in m.shells:
        m.add_shell_pressure("W", s, "bottom", 1.0, "WATER")
    an = Analysis(m).run()
    total = GAMMA * h ** 2 / 2 * b
    _equilibrium(an, "W", (0.0, -total, 0.0))
    R = an.base_reaction("W")
    assert np.isclose(abs(R[3]), GAMMA * h ** 3 / 6 * b, rtol=1e-9)
    EI = 3.0e7 * t ** 3 / 12
    w = GAMMA * h ** 5 / (30 * EI)
    if kind == "thick":
        w += GAMMA * h ** 3 / 6 / (1.5e7 * t * 5 / 6)
    top = [abs(an.displacement("W", x.name)[1]) for x in m.nodes.values() if x.z == h]
    assert np.allclose(top, w, rtol=2e-3)


def test_plate_under_hydrostatic_pressure():
    """Simply supported square plate, pressure q0 x / a: w = sum of 8 q0 (-1)^(m+1) / (pi^2 m n) / (D pi^4 (m2 + n2)^2 / a^4)
    sin sin, n odd (Navier)."""
    a, t, nu, q0, n = 4.0, 0.1, 0.3, 20.0, 16
    m = _model(nu, t)
    m.mesh_quad("P", [(0, 0, 0), (a, 0, 0), (a, a, 0), (0, a, 0)], n, n, "S")
    for x in m.nodes.values():
        ex, ey = x.x in (0.0, a), x.y in (0.0, a)
        x.restraint = (True, True, ex or ey, ex, ey, True)
    m.set_pattern_values("WATER", m.nodes, a=1.0 / a)
    for s in m.shells:
        m.add_shell_pressure("W", s, "top", q0, "WATER")
    an = Analysis(m).run()
    _equilibrium(an, "W", (0.0, 0.0, -q0 * a * a / 2))
    D = 3.0e7 * t ** 3 / (12 * (1 - nu ** 2))
    i, j = np.arange(1, 80)[:, None], np.arange(1, 80, 2)[None, :]
    amp = 8 * q0 * (-1.0) ** (i + 1) / (np.pi ** 2 * i * j) * a ** 4 / (D * np.pi ** 4 * (i ** 2 + j ** 2) ** 2)
    for x in (0.25, 0.5, 0.75):
        w = float((amp * np.sin(i * np.pi * x) * np.sin(j * np.pi / 2)).sum())
        node = m.find_node(x * a, a / 2, 0.0)
        assert np.isclose(-an.displacement("W", node)[2], w, rtol=5e-3)


def test_restrictions_and_adding():
    m = _model()
    for k, z in enumerate((0.0, 1.0, 3.0)):
        m.add_node(k, 0, 0, z)
    m.set_pattern_values("WATER", "012", c=-10.0, d=20.0)
    assert m.pattern_values("WATER", "012") == [20.0, 10.0, -10.0]
    m.set_pattern_values("WATER", "012", c=-10.0, d=20.0, restriction="no_negative")
    assert m.pattern_values("WATER", "012") == [20.0, 10.0, 0.0]
    m.set_pattern_values("WATER", "012", c=-10.0, d=20.0, restriction="no_positive", add=True)     # before adding
    assert m.pattern_values("WATER", "012") == [20.0, 10.0, -10.0]


def test_wrong_input():
    m = _model()
    m.mesh_quad("P", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 1, 1, "S")
    s, n = next(iter(m.shells)), next(iter(m.nodes))
    with pytest.raises(KeyError, match=f"Pressure on shell '{s}': joint pattern 'X'"):
        m.add_shell_pressure("W", s, "top", 1.0, "X")
    with pytest.raises(ValueError, match="face 'left'"):
        m.add_shell_pressure("W", s, "left", 1.0)
    with pytest.raises(KeyError, match="Shell 'Q'"):
        m.add_shell_pressure("W", "Q", "top", 1.0)
    with pytest.raises(KeyError, match="node 'Q'"):
        m.set_pattern_value("WATER", "Q", 1.0)
    with pytest.raises(ValueError, match="must be finite"):
        m.set_pattern_value("WATER", n, float("nan"))
    with pytest.raises(ValueError, match="restriction"):
        m.set_pattern_values("WATER", [n], d=1.0, restriction="positive")
    with pytest.raises(ValueError, match="already exists"):
        m.add_joint_pattern("WATER")
    m.add_shell_pressure("W", s, "top", 1.0, "WATER")
    with pytest.raises(ValueError, match="used by 1 load.*'W'"):
        m.remove_joint_pattern("WATER")


def test_file_and_names():
    m = _model()
    m.mesh_quad("P", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 1, 1, "S")
    m.set_pattern_values("WATER", m.nodes, a=2.0)
    s = next(iter(m.shells))
    m.add_shell_pressure("W", s, "top", 1.0, "WATER")
    m.rename_joint_pattern("WATER", "SOIL")
    d = json.loads(json.dumps(m.to_dict()))
    again = Model.from_dict(d)
    assert again.to_dict() == m.to_dict()
    assert again.pattern_values("SOIL", again.nodes) == m.pattern_values("SOIL", m.nodes) and again.load_cases["W"].shell_pressure[0].pattern == "SOIL"
    for x in d["load_cases"]:                   # a file of an older version
        del x["shell_pressure"]
    del d["joint_patterns"]
    for x in d["nodes"]:
        x.pop("patterns", None)
    d["format"] = 10
    old = Model.from_dict(d)
    assert old.joint_patterns == () and old.load_cases["W"].shell_pressure == []


# ---------------------------------------------------------------------------
# .s2k files
# Fields of the tables, from the file "Table and Field Keys.xml" of SAP2000
S2K_FIELDS = {"JOINT PATTERN DEFINITIONS": {"Pattern", "AutoBridge", "BridgeObj", "BridgePType"},
              "JOINT PATTERN ASSIGNMENTS": {"Joint", "Pattern", "Value"},
              "AREA LOADS - SURFACE PRESSURE": {"LoadPat", "Area", "Face", "JtPattern", "Pressure"}}


def _tank():
    m = _model(0.2)
    m.mesh_quad("P", [(0, 0, 0), (4, 0, 0), (4, 0, 3), (0, 0, 3)], 2, 3, "S")
    for n in m.nodes.values():
        if n.z == 0.0:
            n.restraint = FIXED
    m.set_pattern_values("WATER", m.nodes, c=-1.0, d=2.0, restriction="no_negative")
    for k, s in enumerate(m.shells):
        m.add_shell_pressure("W", s, "top" if k % 2 else "bottom", GAMMA, "WATER")
        m.add_shell_pressure("W", s, "top", 0.7)
    return m


def test_s2k_file_keeps_patterns_and_pressures(tmp_path):
    m, f = _tank(), str(tmp_path / "x.s2k")
    out = s2k.write(f, m, "KN, m, C")
    tables = dict(s2k.export_tables(m, "KN, m, C")[0])
    for t, fields in S2K_FIELDS.items():
        assert tables[t] and all(set(r) <= fields for r in tables[t]), t
    back, rep = s2k.read(f)
    assert not out.differs and not rep.differs
    assert back.joint_patterns == m.joint_patterns
    assert {n: x.patterns for n, x in back.nodes.items()} == {n: x.patterns for n, x in m.nodes.items()}

    def loads(x):
        return sorted((p.shell, p.face, p.value, p.pattern or "") for p in x.load_cases["W"].shell_pressure)
    assert loads(back) == loads(m)
    a, b = Analysis(m).run(), Analysis(back).run()
    for n in m.nodes:
        assert np.allclose(a.displacement("W", n), b.displacement("W", n), rtol=0, atol=1e-13)


def test_s2k_pressure_that_cannot_be_read_is_named(tmp_path):
    """A pressure on an edge, or by a pattern that the file does not define, is reported and not guessed."""
    f = tmp_path / "x.s2k"
    s2k.write(str(f), _tank(), "KN, m, C")
    text = f.read_text(encoding="utf-8")
    for old, new in (("Face=Top", "Face=1"), ("JtPattern=WATER", "JtPattern=OTHER")):
        assert old in text
        f.write_text(text.replace(old, new), encoding="utf-8")
        _, rep = s2k.read(str(f))
        assert any("Surface pressures" in k for k in rep.differs)
