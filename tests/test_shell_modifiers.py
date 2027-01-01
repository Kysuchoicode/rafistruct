"""Property modifiers of shells, ROADMAP step 13.2.

References, independent of RafiStruct:
- [1] simply supported orthotropic plate, Navier series: S. Timoshenko, S. Woinowsky-Krieger, "Theory of Plates and
  Shells", 2nd ed. 1959, section 85: w_mn = 16 q / (pi^6 m n (Dx m^4 / a^4 + 2 H m^2 n^2 / (a^2 b^2) + Dy n^4 / b^4)),
  H = D1 + 2 Dxy;
- [2] plane stress strip in tension: u = N L / (E t f);
- [3] pure shear of a plate strip: deflection V L / (k G t f) (thick shell, bending made very stiff).
Equilibrium (reactions = loads, relative error <= 1e-9) in the models with loads.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model
from rafistruct.shell import ShellElement

E, NU, T = 3.0e7, 0.2, 0.2


def _model(kind, corners, n1, n2, nu=NU, **mods):
    m = Model()
    m.add_material(Material("C", E, nu, 25.0))
    m.add_shell_section("S", "C", T, kind)
    m.mesh_quad("P", corners, n1, n2, "S")
    names = ("f11", "f22", "f12", "m11", "m22", "m12", "v13", "v23", "mass", "weight")
    for s in m.shells:
        m.set_shell_modifiers(s, [mods.get(k, 1.0) for k in names])
    m.add_load_case("Q")
    return m


@pytest.mark.parametrize("kind", ["thin", "thick"])
@pytest.mark.parametrize("turned", [False, True])
def test_orthotropic_plate(kind, turned):
    """m11 = 0.3 along X, m22 = 0.7 along Y [1]; turned: the nodes start at another corner, so that the axes of the
    element used internally differ from the local axes 1, 2."""
    a, b, q = 6.0, 5.0, 10.0
    f1, f2, f12 = 0.3, 0.7, 0.5
    P = [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)]
    m = _model(kind, P[1:] + P[:1] if turned else P, 16, 16, m11=f1, m22=f2, m12=f12, v13=100, v23=100)
    for nd in m.nodes.values():
        x = min(abs(nd.x), abs(nd.x - a)) < 1e-9
        y = min(abs(nd.y), abs(nd.y - b)) < 1e-9
        nd.restraint = (True, True, x or y, x, y, False)
    for s in m.shells:
        m.add_shell_load("Q", s, "Gravity", q)
    an = Analysis(m).run()
    D = E * T ** 3 / 12 / (1 - NU ** 2)
    Dx, Dy, H = f1 * D, f2 * D, NU * math.sqrt(f1 * f2) * D + 2 * f12 * D * (1 - NU) / 2
    w = sum(16 * q / (math.pi ** 6 * i * j * (Dx * i ** 4 / a ** 4 + 2 * H * (i * j / a / b) ** 2 + Dy * j ** 4 / b ** 4))
            * math.sin(i * math.pi / 2) * math.sin(j * math.pi / 2) for i in range(1, 60, 2) for j in range(1, 60, 2))
    assert -an.displacement("Q", m.find_node(a / 2, b / 2, 0))[2] == pytest.approx(w, rel=6e-3)
    assert an.base_reaction("Q")[2] == pytest.approx(q * a * b, rel=1e-9)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_membrane_factor_works_along_its_own_axis(kind):
    """Wall 1 wide, 3 high in tension: local axis 2 is vertical, so f22 counts and f11 does not [2]."""
    m = _model(kind, [(0, 0, 0), (1, 0, 0), (1, 0, 3), (0, 0, 3)], 1, 2, nu=0.0, f22=0.4, f11=0.01)
    for nd in m.nodes.values():
        nd.restraint = FIXED if nd.z == 0 else (False, True, False, True, True, True)
    top = [n.name for n in m.nodes.values() if n.z == 3.0]
    for n in top:
        m.add_nodal_load("Q", n, FZ=50.0)
    an = Analysis(m).run()
    assert an.displacement("Q", top[0])[2] == pytest.approx(100.0 * 3 / (E * T * 0.4), rel=1e-9)
    assert an.shell_forces("Q", next(iter(m.shells)))["F22"] == pytest.approx(100.0, rel=1e-9)
    assert an.base_reaction("Q")[2] == pytest.approx(-100.0, rel=1e-9)


def test_transverse_shear_factor():
    """Strip along X, bending 1e8 times stiffer, end force V: shear deflection only [3]."""
    L, V, f = 4.0, 30.0, 0.25
    m = _model("thick", [(0, 0, 0), (L, 0, 0), (L, 1, 0), (0, 1, 0)], 4, 1, nu=0.0, m11=1e8, m22=1e8, m12=1e8, v13=f)
    for nd in m.nodes.values():
        nd.restraint = FIXED if nd.x == 0 else (True, True, False, True, False, True)
    end = [n.name for n in m.nodes.values() if n.x == L]
    for n in end:
        m.add_nodal_load("Q", n, FZ=-V / 2)
    an = Analysis(m).run()
    assert -an.displacement("Q", end[0])[2] == pytest.approx(V * L / (5 / 6 * E / 2 * T * f), rel=1e-4)
    assert an.base_reaction("Q")[2] == pytest.approx(V, rel=1e-9)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_equal_factors_scale_the_element_and_weight_is_separate(kind):
    xyz = [(0, 0, 0), (2, 0.3, 0.5), (2.2, 1.7, 0.6), (0.1, 1.5, 0.1)]
    a = ShellElement(xyz, E, NU, T, kind).K_global
    b = ShellElement(xyz, E, NU, T, kind, (0.35,) * 8 + (1.0, 1.0)).K_global
    assert np.allclose(b, 0.35 * a, rtol=1e-10, atol=1e-10 * np.abs(a).max())
    m = _model(kind, [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 1, 1, weight=0.5, f11=0.1)
    m.load_cases["Q"].self_weight = 1.0
    for nd in m.nodes.values():
        nd.restraint = FIXED
    assert Analysis(m).run().base_reaction("Q")[2] == pytest.approx(25.0 * T * 0.5, rel=1e-12)


def test_errors_and_file():
    m = _model("thin", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 1, 1)
    s = next(iter(m.shells))
    with pytest.raises(ValueError, match=f"'{s}': modifier m11 must be > 0"):
        m.set_shell_modifiers(s, (1, 1, 1, 0, 1, 1, 1, 1, 1, 1))
    with pytest.raises(ValueError, match="10 property modifiers"):
        m.set_shell_modifiers(s, (1, 1))
    m.set_shell_modifiers(s, (0.5,) * 10)
    assert Model.from_dict(m.to_dict()).shells[s].modifiers == (0.5,) * 10
