"""Shear centre of channels (ROADMAP 13.4, added 2026-12-24).

References: closed forms of beams with shear deformation, with the loads moved to the shear centre and the torque that belongs to that move
(cantilevers of 3 m, simply supported beam of 6 m); the coupled differential equation of bending and torsion under an axial force.
"""
import json
import math
from dataclasses import replace

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section, s2k
from rafistruct.gui import checks, results, units
from rafistruct.gui.document import Document

J = {"U": 1.1e-07, "T": 1.2e-07}      # given values, not those of the dimensions
E, G = 2.1e8, 2.1e8 / 2.6
# channel 200 x 80 x 11 x 9: web and flanges as lines of the middle planes; shear centre to web 3 b^2 tf / (h tw + 6 b tf), centroid to web
_B, _H = 0.08 - 0.0045, 0.2 - 0.011
E_U = 3 * _B ** 2 * 0.011 / (_H * 0.009 + 6 * _B * 0.011) \
    + (0.2 * 0.009 * 0.0045 + 2 * 0.071 * 0.011 * 0.0445) / (0.2 * 0.009 + 2 * 0.071 * 0.011) - 0.0045
def _model(shape="U", length=3.0):
    m = Model("shear centre", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3))
    s = Section.channel("U", "S355", 0.2, 0.08, 0.011, 0.009) if shape == "U" else Section.tee("T", "S355", 0.2, 0.15, 0.012, 0.008)
    m.add_section(replace(s, J=J[shape]))
    m.add_node("A", 0, 0, 0, FIXED)
    m.add_node("B", length, 0, 0)
    return m


def _loads(m, frames, node="B"):
    m.add_load_case("DEAD", self_weight=1)
    for case, load in (("F2", dict(FZ=-10)), ("F3", dict(FY=10)), ("MX", dict(MX=1))):
        m.add_load_case(case)
        m.add_nodal_load(case, node, **load)
    m.add_load_case("Q")
    for f in frames:
        m.add_distributed_load("Q", f, "Gravity", 5.0)


def _close(got, want, tol=1e-9):
    want = np.array(want, float)
    assert np.allclose(got, want, rtol=0, atol=tol * np.abs(want).max()), (got, want)


def _tip(a, name, x, case, L):
    """Displacements at x of a cantilever of length L: bending and shear of the shear centre, twist, and the centroid that follows it."""
    s, R = a.model.sections[a.model.frames[name].section], a.elements[name].R
    e = E_U if s.name == "U" else 0.0
    q = s.A * 78.5 if case == "DEAD" else 5.0 if case == "Q" else 0.0
    P = {"F2": np.array([0.0, 0.0, -10.0]), "F3": np.array([0.0, 10.0, 0.0])}.get(case, np.zeros(3))
    down = np.array([0.0, 0.0, -1.0])
    u, r = np.zeros(3), np.zeros(3)
    for k, sign, I, As in ((1, 1.0, s.I3, s.As2), (2, -1.0, s.I2, s.As3)):      # displacement along axis k + 1, rotation about the other one
        F, w = P @ R[k], q * (down @ R[k])
        d = F * x ** 2 * (3 * L - x) / (6 * E * I) + w * x ** 2 * (6 * L ** 2 - 4 * L * x + x ** 2) / (24 * E * I) + (F * x + w * (L * x - x ** 2 / 2)) / (G * As)
        t = F * x * (2 * L - x) / (2 * E * I) + w * x * (3 * L ** 2 - 3 * L * x + x ** 2) / (6 * E * I)
        u, r = u + d * R[k], r + sign * t * R[3 - k]
    # torque about the shear centre, which is at +e on axis 3: r x F with r = -e axis 3
    torque = np.cross(-e * R[2], P) @ R[0] + (1.0 if case == "MX" else 0.0)
    along = np.cross(-e * R[2], q * down) @ R[0]
    twist = (torque * x + along * (L * x - x ** 2 / 2)) / (G * s.J) * R[0]
    return np.concatenate([u + np.cross(twist, -e * R[2]), r + twist])


@pytest.mark.parametrize("shape, angle", [("U", 0), ("U", 30), ("T", 0), ("T", 30)])
def test_cantilevers(shape, angle):
    m = _model(shape)
    m.add_frame("F", "A", "B", shape, angle=angle)
    _loads(m, ["F"])
    a = Analysis(m).run()
    for case in m.load_cases:
        _close(a.displacement(case, "B"), _tip(a, "F", 3.0, case, 3.0))
    _close(a.base_reaction("Q"), (0, 0, 15, 0, -22.5, 0))          # equilibrium
    if (shape, angle) == ("U", 0):                                # T about the shear centre
        _close(a.frame_forces_at("F2", "F", 1.5, False), (0, -10, 0, -10 * E_U, 0, -15))
        _close(a.frame_forces_at("Q", "F", 0.0, False), (0, -15, 0, -15 * E_U, 0, -22.5))
    if shape == "T":
        assert a.frame_forces_at("F2", "F", 1.5, False)[3] == pytest.approx(0, abs=1e-12)


def test_two_segments():
    m = _model()
    m.add_node("D", 1, 0, 0)
    m.add_frame("F1", "A", "D", "U")
    m.add_frame("F2", "D", "B", "U")
    _loads(m, ["F1", "F2"])
    a = Analysis(m).run()
    for case in m.load_cases:
        _close(a.displacement(case, "B"), _tip(a, "F1", 3.0, case, 3.0))
        _close(a.displacement(case, "D"), _tip(a, "F1", 1.0, case, 3.0))


def test_simply_supported():
    m = _model(length=6.0)
    m.nodes["A"].restraint = (True, True, True, True, False, False)
    m.nodes["B"].restraint = (False, True, True, True, False, False)
    m.add_frame("F", "A", "B", "U")
    for case in ("Q", "PT"):
        m.add_load_case(case)
    m.add_distributed_load("Q", "F", "Gravity", 5.0)
    m.add_point_load("PT", "F", "Gravity", 10.0, 0.4)
    a = Analysis(m).run()
    s, q, L = m.sections["U"], 5.0, 6.0
    EI = E * s.I3                                               # end rotations q L^3 / 24 EI, P a b (L + b) / 6 L EI, P a b (L + a) / 6 L EI
    assert a.displacement("Q", "A")[4] == pytest.approx(q * L ** 3 / (24 * EI), rel=1e-9)
    assert a.displacement("PT", "A")[4] == pytest.approx(10 * 2.4 * 3.6 * (L + 3.6) / (6 * L * EI), rel=1e-9)
    assert a.displacement("PT", "B")[4] == pytest.approx(-10 * 2.4 * 3.6 * (L + 2.4) / (6 * L * EI), rel=1e-9)
    _close(a.frame_forces_at("Q", "F", 1.5, False), (0, -7.5, 0, -7.5 * E_U, 0, 16.875))
    _close(a.frame_forces_at("PT", "F", 1.0, False), (0, -6, 0, -6 * E_U, 0, 6))
    _close(a.frame_forces_at("PT", "F", 4.5, False), (0, 4, 0, 4 * E_U, 0, 6))
    _close(a.base_reaction("PT")[:3], (0, 0, 10))
    # deflected shape between the nodes: closed form of a beam bent about axis 3 (with shear), plus e times the twist
    doc = Document(m)
    doc.analysis = a
    xs, d = results.frame_deflection(doc, "Q", "F", 41)
    w = 5 * q * L ** 4 / (384 * EI) + E_U ** 2 * q * L ** 2 / (8 * G * s.J)
    assert -d[20, 2] == pytest.approx(w, rel=2e-3)          # the drawing leaves out the shear deformation


def test_p_delta():
    """Cantilever with the lateral force V and the compression P at the centroid, no shear deformation. With s = slope of the centroid line, whose
    displacement is v + e t (v of the shear centre, t twist): G J t' = e (V + P s) and E I v'' = V (L - x) + P (d - v - e t), d = displacement of
    the tip. So a E I s'' + P s = -V with a = 1 - P e^2 / G J, s'(L) = 0 and s(0) = e^2 V / (a G J), because v' = 0 at the support.
    The P-Delta matrix takes the rotation of the section for the slope of the centroid line, which leaves out e t': 0.07 % more displacement and 0.25 % more twist
    with any mesh, on the safe side."""
    m = _model()
    m.sections["U"].As2 = m.sections["U"].As3 = 0.0
    n, L, V, P = 12, 3.0, 10.0, 50.0
    for k in range(1, n):
        m.add_node(f"N{k}", L * k / n, 0, 0)
    ends = ["A"] + [f"N{k}" for k in range(1, n)] + ["B"]
    for k in range(n):
        m.add_frame(f"F{k}", ends[k], ends[k + 1], "U")
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "B", FX=-P, FZ=-V)
    a = Analysis(m).run()
    GJ = G * J["U"]
    f = 1.0 - P * E_U ** 2 / GJ
    k = math.sqrt(P / (f * E * m.sections["U"].I3))
    D = E_U ** 2 * V / (f * GJ) + V / P                        # s = C sin kx + D cos kx - V / P
    C = D * math.tan(k * L)
    d = (C * (1.0 - math.cos(k * L)) + D * math.sin(k * L)) / k - V * L / P
    u = a.displacement("PD", "B")
    assert d <= -u[2] <= 1.001 * d
    assert 1.0 <= -u[3] / (E_U * (V * L + P * d) / GJ) <= 1.003
    _close(a.support_reaction("PD", "A")[:3], (P, 0, V))
    assert -a.support_reaction("PD", "A")[4] == pytest.approx(V * L - P * u[2], rel=1e-9)


def test_not_supported():
    m = _model()
    m.add_frame("F", "A", "B", "U")
    m.add_load_case("L", analysis="nonlinear_static", geometry="large")
    m.add_nodal_load("L", "B", FZ=-1)
    with pytest.raises(ValueError, match="'F'.*shear centre"):
        Analysis(m).run()
    m = _model()
    m.add_frame("F", "A", "B", "U", release_i=(False, False, False, True, False, False))
    with pytest.raises(ValueError, match="'F'.*torsion release"):
        m.add_load_case("Q")
        Analysis(m).run()


def test_older_files(tmp_path):
    """A file of format 4 has no shear centre: it is calculated and the user is told; angles that can bend get a warning."""
    m = _model()
    m.add_section(Section.angle("L", "S355", 0.1, 0.1, 0.01, 0.01))
    m.add_frame("F", "A", "B", "U")
    m.add_frame("G", "A", "B", "L")
    m.add_frame("H", "A", "B", "L", release_i=(False,) * 4 + (True, True), release_j=(False,) * 4 + (True, True))
    d = m.to_dict()
    assert Model.from_dict(d).sections["U"] == m.sections["U"]
    new = Document(Model.from_dict(d))
    assert not checks.changed_results(new)
    for s in d["sections"]:
        s.pop("shear_centre", None)
    d["format"] = 4
    path = tmp_path / "old.json"
    path.write_text(json.dumps(d), encoding="utf-8")
    old = Document.open(str(path))
    assert old.model.sections["U"].shear_centre == pytest.approx((0, E_U), rel=1e-12)
    msg, angles = checks.changed_results(old)
    assert "1 frames are channels" in msg.text and msg.objects == (("frame", "F"),)
    assert "1 frames are angles" in angles.text and angles.objects == (("frame", "G"),)


def test_units_and_s2k(tmp_path):
    doc = Document(_model())
    doc.model.add_frame("F", "A", "B", "U")
    before = doc.model.sections["U"].shear_centre[1]
    path = str(tmp_path / "u.s2k")
    s2k.write(path, doc.model, "KN, m, C")
    text = open(path, encoding="utf-8").read()
    # the J given here is not the one of the dimensions, so the section is General there and loses the shear centre
    assert "Shape=General" in text
    s = Section.channel("U", "S355", 0.2, 0.08, 0.011, 0.009)
    doc.model.sections["U"] = s
    s2k.write(path, doc.model, "KN, m, C")
    text = open(path, encoding="utf-8").read()
    assert "Shape=Channel" in text and "IncludeSCAn=Yes" in text
    assert before == pytest.approx(E_U, rel=1e-12)


def test_reactions_with_springs():
    """Joint springs and one-joint links count in the base reactions with springs=True."""
    m = _model()
    m.add_frame("F", "A", "B", "U")
    m.nodes["B"].spring = (0, 0, 500.0, 0, 0, 0)
    _loads(m, ["F"])
    a = Analysis(m).run()
    assert a.base_reaction("F2")[2] < 9.9
    _close(a.base_reaction("F2", springs=True), (0, 0, 10, 0, -30, 0))
