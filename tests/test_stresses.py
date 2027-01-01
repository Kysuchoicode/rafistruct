"""Stresses of frames and shells (ROADMAP 14.2b, 14.2c) against closed forms, geometry and published tables.

References:
- S-TN-FRA-001 "Frame Stress Calculation", Computers and Structures, Inc., January 2024, Tables 8 and 9 (torsion of a rectangle);
- J. M. Gere, B. J. Goodno, Mechanics of Materials: 3.3 (torsion of circular bars), 3.11 (thin-walled tubes, tau = T / (2 t Am)),
  5.8 to 5.10 (shear stresses in rectangular, circular and wide-flange beams), 7.4 (Mohr's circle), 6.5 (unsymmetric bending);
- S. P. Timoshenko, S. Woinowsky-Krieger, Theory of Plates and Shells: 6 M / t^2 at the faces of a plate.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.shapes import plate_properties, plates, principal
from rafistruct.stresses import (frame_stress_matrix, frame_stresses_at, rectangle_torsion, shell_components, shell_stresses,
                                 shell_value, stress_points)

H, B, TF, TW = 0.4, 0.2, 0.016, 0.01


def _stress(section, point, **force):
    """(S11, S12, S13) at a point for given P, V2, V3, T, M2, M3."""
    points, M = frame_stress_matrix(section)
    return M[points.index(point)] @ [force.get(k, 0.0) for k in ("P", "V2", "V3", "T", "M2", "M3")]


def _sections():
    return [Section.rectangle("R", "S", 0.6, 0.3), Section.rectangle("W", "S", 0.3, 0.6), Section.circle("C", "S", 0.4),
            Section.pipe("P", "S", 0.4, 0.01), Section.i_shape("I", "S", H, B, TF, TW), Section.box("X", "S", H, B, TF, TW),
            Section.channel("U", "S", H, B, TF, TW), Section.tee("T", "S", H, B, TF, TW), Section.angle("L", "S", H, B, TF, TW)]


@pytest.mark.parametrize("section", _sections(), ids=lambda s: s.name)
def test_normal_stress_at_the_outer_fibres(section):
    """The largest |S11| of a moment is M / W with W of the farthest fibre (unsymmetric bending in principal axes for the angle)."""
    pts = stress_points(section)
    assert np.allclose([_stress(section, k, P=5.0)[0] for k in pts], 5.0 / section.A, rtol=1e-12)
    if section.I23:
        return
    for k, (moment, W) in {"M3": ("M3", section.Wel3), "M2": ("M2", section.Wel2)}.items():
        s = [_stress(section, p, **{moment: 7.0})[0] for p in pts]
        assert np.isclose(max(np.abs(s)), 7.0 / W, rtol=1e-12)
    # M3 > 0 compresses the +2 side, M2 > 0 the +3 side
    top = max(pts, key=lambda p: pts[p].a2)
    left = max(pts, key=lambda p: pts[p].a3)
    assert _stress(section, top, M3=1.0)[0] < 0 and _stress(section, left, M2=1.0)[0] < 0


def test_angle_bends_about_its_principal_axes():
    s = Section.angle("L", "S", H, B, TF, TW)
    Imax, Imin, deg = principal(s.I2, s.I3, s.I23)
    c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    # fibre strain is linear: solve for it with the moment equilibrium of the plates themselves
    ps = plates("angle", s.dims)
    c2, c3 = plate_properties(ps)["centroid"]
    for M2, M3 in ((3.0, 0.0), (0.0, 4.0), (2.0, -5.0)):
        def moments(k2, k3):
            """M2, M3 of the stress k2 y2 + k3 y3, integrated over the plates with 2 x 2 Gauss points (exact)."""
            m2 = m3 = 0.0
            for a, b, e, f in ps:
                for u in (-1, 1):
                    for v in (-1, 1):
                        y = (a + b) / 2 + u * (b - a) / 2 / math.sqrt(3) - c2
                        z = (e + f) / 2 + v * (f - e) / 2 / math.sqrt(3) - c3
                        dA = (b - a) * (f - e) / 4
                        m3 -= (k2 * y + k3 * z) * y * dA
                        m2 -= (k2 * y + k3 * z) * z * dA
            return np.array([m2, m3])
        K = np.column_stack([moments(1.0, 0.0), moments(0.0, 1.0)])
        k = np.linalg.solve(K, [M2, M3])
        for n, p in stress_points(s).items():
            assert np.isclose(_stress(s, n, M2=M2, M3=M3)[0], k @ [p.a2, p.a3], rtol=1e-9, atol=1e-9)
    assert np.isclose(Imax * c * c + Imin * q * q, s.I3, rtol=1e-12)


def test_shear_of_solid_sections():
    """Rectangle 1.5 V/A, circle 4V/(3A) at the centroid; 0 at the outer fibres."""
    r = Section.rectangle("R", "S", 0.6, 0.3)
    assert np.allclose(_stress(r, 0, V2=9.0), [0, 1.5 * 9.0 / 0.18, 0], rtol=1e-12)
    assert np.allclose(_stress(r, 0, V3=9.0), [0, 0, 1.5 * 9.0 / 0.18], rtol=1e-12)
    assert not _stress(r, 7, V2=9.0).any() and not _stress(r, 1, V2=9.0, V3=9.0, T=1.0).any()
    c = Section.circle("C", "S", 0.4)
    assert np.isclose(_stress(c, 0, V2=9.0)[1], 4.0 / 3.0 * 9.0 / c.A, rtol=1e-12)


def test_shear_of_a_pipe_and_of_a_wide_flange():
    """Pipe: 4V/(3A) (R^2 + R r + r^2) / (R^2 + r^2). Wide flange: V (b h^2 - b h1^2 + t h1^2) / (8 I t) at the middle and
    V b (h^2 - h1^2) / (8 I t) at the ends of the web; (h - tf) b V / (4 I) in the flange next to the web."""
    p, R, r = Section.pipe("P", "S", 0.4, 0.01), 0.2, 0.19
    assert np.isclose(_stress(p, 4, V2=3.0)[1], 4 * 3.0 / (3 * p.A) * (R * R + R * r + r * r) / (R * R + r * r), rtol=1e-12)
    s, h1 = Section.i_shape("I", "S", H, B, TF, TW), H - 2 * TF
    k = 50.0 / (8 * s.I3 * TW)
    assert np.isclose(_stress(s, 0, V2=50.0)[1], k * (B * H ** 2 - B * h1 ** 2 + TW * h1 ** 2), rtol=1e-12)
    for n in (4, 5):
        assert np.isclose(_stress(s, n, V2=50.0)[1], k * B * (H ** 2 - h1 ** 2), rtol=1e-12)
    for n in (2, 7):
        assert np.isclose(_stress(s, n, V2=50.0)[2], 50.0 * (H - TF) * B / (4 * s.I3), rtol=1e-12)


def _resultant(section, V):
    """V2 carried by the web(s) of the shapes with a parabolic shear stress, from the values at the ends and the middle (Simpson)."""
    v = {k: _stress(section, k, V2=V)[1] for k in stress_points(section)}
    h = H - 2 * TF
    ends, middle, webs = {"I": ((4, 5), 0, 1), "box": ((6, 10), 8, 2), "channel": ((5, 7), 6, 1)}[section.shape]
    return webs * TW * h * (v[ends[0]] + 4 * v[middle] + v[ends[1]]) / 6


@pytest.mark.parametrize("name", ["i_shape", "box", "channel"])
def test_webs_carry_the_shear_force(name):
    """Equilibrium: the vertical shear stresses add up to V2. The webs carry it but for the integral of V Q / I over the thickness of
    the two flanges, V b tf^2 (h / 2 - tf / 3) / I."""
    s = getattr(Section, name)("S", "S", H, B, TF, TW)
    rest = B * TF ** 2 * (H / 2 - TF / 3) / s.I3
    assert np.isclose(_resultant(s, 1.0) + rest, 1.0, rtol=1e-12)


def test_torsion_of_circular_and_closed_sections():
    """T R / J for circles, T / (2 t Am) for a box, with the direction of a positive torque about axis 1."""
    for s, R in ((Section.circle("C", "S", 0.4), 0.2), (Section.pipe("P", "S", 0.4, 0.01), 0.2)):
        for n, p in stress_points(s).items():
            tau = _stress(s, n, T=6.0)[1:]
            # axis 1 = 2 x 3: the stress at (a2, a3) is along (-a3, a2)
            assert np.allclose(tau, 6.0 / s.J * np.array([-p.a3, p.a2]), rtol=1e-12, atol=1e-12)
        assert np.isclose(max(abs(_stress(s, n, T=6.0)[1:]).max() for n in stress_points(s)), 6.0 * R / s.J, rtol=1e-12)
    x = Section.box("X", "S", H, B, TF, TW)
    am = (H - TF) * (B - TW)
    assert np.allclose(_stress(x, 8, T=6.0), [0, 6.0 / (2 * TW * am), 0], rtol=1e-12)
    assert np.allclose(_stress(x, 9, T=6.0), [0, -6.0 / (2 * TW * am), 0], rtol=1e-12)
    assert np.allclose(_stress(x, 15, T=6.0), [0, 0, 6.0 / (2 * TF * am)], rtol=1e-12)
    assert np.allclose(_stress(x, 2, T=6.0), [0, 0, -6.0 / (2 * TF * am)], rtol=1e-12)


@pytest.mark.parametrize("ratio, long_side, short_side", [(1.0, 0.675314, 0.675318), (1.5, 0.847562, 0.728024), (2.0, 0.930060, 0.739436),
                                                          (3.0, 0.985438, 0.742327), (4.0, 0.996973, 0.742452), (10.0, 1.0, 0.742458)])
def test_torsion_of_a_rectangle(ratio, long_side, short_side):
    """Tables 8 and 9 of the note; its second table is up to 7e-6 above the sum of its series, 8 G / pi^2 = 0.742454 for a long
    rectangle (G = Catalan's constant)."""
    got = rectangle_torsion(ratio)
    assert np.isclose(got[0], long_side, atol=1e-6) and np.isclose(got[1], short_side, atol=1.2e-5)


def test_torsion_of_a_rectangle_follows_its_sides():
    tall, wide = Section.rectangle("R", "S", 0.6, 0.3), Section.rectangle("W", "S", 0.3, 0.6)
    assert np.isclose(_stress(tall, 4, T=1.0)[1], 0.930060 * 0.3 / tall.J, rtol=1e-5)
    assert np.isclose(_stress(tall, 7, T=1.0)[2], 0.739436 * 0.3 / tall.J, rtol=2e-5)
    assert np.isclose(_stress(wide, 7, T=1.0)[2], _stress(tall, 4, T=1.0)[1], rtol=1e-12)
    assert np.isclose(_stress(wide, 4, T=1.0)[1], _stress(tall, 7, T=1.0)[2], rtol=1e-12)


def test_channel_and_tee_by_statics():
    """V Q / (I t) in the web of a channel at the middle and at its ends, and in a tee at the axis, with Q of the plates beyond the point."""
    u = Section.channel("U", "S", H, B, TF, TW)
    flange = B * TF * (H - TF) / 2
    half = H / 2 - TF
    assert np.isclose(_stress(u, 6, V2=50.0)[1], 50.0 * (flange + TW * half ** 2 / 2) / (u.I3 * TW), rtol=1e-12)
    for n in (5, 7):
        assert np.isclose(_stress(u, n, V2=50.0)[1], 50.0 * flange / (u.I3 * TW), rtol=1e-12)
    t = Section.tee("T", "S", H, B, TF, TW)
    low = -min(p.a2 for p in stress_points(t).values())              # from the axis to the end of the stem
    assert np.isclose(_stress(t, 0, V2=50.0)[1], 50.0 * low ** 2 / 2 / t.I3, rtol=1e-12)


def test_no_values_where_the_section_has_none():
    general = Section("G", "S", 0.01, 1e-5, 2e-5, 1e-6)
    assert list(stress_points(general)) == [0]
    assert np.isnan(_stress(general, 0, V2=1.0)[1:]).all() and _stress(general, 0, P=2.0)[0] == 200.0
    assert all(np.isnan(_stress(Section.angle("L", "S", H, B, TF, TW), k, V2=1.0)[1:]).all() for k in range(6))


def _cantilever(section):
    m = Model("c", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(section)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 2, 0, 0)
    m.add_frame("F", "A", "B", section.name)
    m.add_load_case("Q")
    m.add_load_case("N")
    m.add_nodal_load("Q", "B", 0, 0, -10, 3, 0, 0)
    m.add_nodal_load("N", "B", 100, 0, 0, 0, 0, 0)
    m.add_combination("SUM", {"Q": 1.0, "N": 1.0})
    m.add_combination("ENV", {"Q": 1.0, "N": -1.0}, "envelope")
    return Analysis(m).run()


def test_stresses_of_a_member():
    """Tip load 10 and torque 3 on 2 m, axial force 100: M = 20 at the support, top in tension."""
    s = Section.circle("C", "S", 0.2)
    a = _cantilever(s)
    assert np.allclose(a.base_reaction("SUM")[:3], [-100, 0, 10], rtol=1e-9, atol=1e-9)
    bending, axial, tau = 20.0 / s.Wel3, 100.0 / s.A, 3.0 * 0.1 / s.J
    top = frame_stresses_at(a, "SUM", "F", 0.0)[8]
    assert np.isclose(top[0], bending + axial, rtol=1e-9)
    assert np.isclose(np.hypot(top[1], top[2]), tau, rtol=1e-9)
    sigma = bending + axial
    assert np.isclose(top[3], sigma / 2 + math.hypot(sigma / 2, tau), rtol=1e-9)
    assert np.isclose(top[4], sigma / 2 - math.hypot(sigma / 2, tau), rtol=1e-9)
    assert np.isclose(top[5], math.sqrt(sigma ** 2 + 3 * tau ** 2), rtol=1e-9)
    hi, lo = frame_stresses_at(a, "ENV", "F", 0.0)[8]
    assert np.allclose([hi[0], lo[0]], [bending, -axial], rtol=1e-9)
    assert np.isnan(hi[3:]).all() and np.isnan(lo[3:]).all()


# --- shells ------------------------------------------------------------------------------------------------------
def test_principal_values_of_plane_states():
    zero = dict.fromkeys(("F11", "F22", "F12", "M11", "M22", "M12", "V13", "V23"), 0.0)
    c = shell_components({**zero, "F12": 4.0, "V13": 3.0, "V23": -4.0})             # pure shear
    assert np.allclose([c["FMax"], c["FMin"], c["FVM"], c["VMax"]], [4, -4, 4 * math.sqrt(3), 5], rtol=1e-12)
    c = shell_components({**zero, "F11": 6.0, "M11": 1.0, "M22": 1.0})              # tension, equal bending
    assert np.allclose([c["FMax"], c["FMin"], c["FVM"], c["MMax"], c["MMin"]], [6, 0, 6, 1, 1], rtol=1e-12)
    # uniaxial tension 10 seen in axes turned by 30 degrees
    q = math.radians(30)
    c = shell_components({**zero, "F11": 10 * math.cos(q) ** 2, "F22": 10 * math.sin(q) ** 2, "F12": -10 * math.sin(q) * math.cos(q)})
    assert np.allclose([c["FMax"], c["FMin"], c["FVM"]], [10, 0, 10], atol=1e-12)
    s = shell_stresses({**zero, "F11": 2.0, "M11": 3.0, "V13": 0.4}, 0.2, top=False)
    assert np.allclose([s["S11"], s["S13"], s["SMaxV"], s["SVM"]], [10 + 450, 2, 2, 460], rtol=1e-12)
    assert np.isclose(shell_stresses({**zero, "M11": 3.0}, 0.2, True)["S11"], -450, rtol=1e-12)


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_faces_of_a_cantilever_plate(kind):
    """Strip 4 m x 1 m, t = 0.2 m, nu = 0, 5 kN down and 30 kN along X at the free edge. M = 5 (4 - x), so the faces have
    F / t +/- 6 M / t^2; the top face (+3, up) is in tension."""
    m = Model("p", "kN-m")
    m.add_material(Material("C", 3e7, 0.0))
    m.add_shell_section("SL", "C", 0.2, kind)
    for i in range(9):
        for j in range(2):
            m.add_node(f"{i}{j}", 0.5 * i, j, 0, restraint=FIXED if i == 0 else (False,) * 6)
    for i in range(8):
        m.add_shell(f"S{i}", [f"{i}0", f"{i + 1}0", f"{i + 1}1", f"{i}1"], "SL")
    m.add_load_case("Q")
    for j in range(2):
        m.add_nodal_load("Q", f"8{j}", 15, 0, -2.5, 0, 0, 0)
    m.add_load_case("UP")
    for j in range(2):
        m.add_nodal_load("UP", f"8{j}", 0, 0, 2.5, 0, 0, 0)
    m.add_combination("ENV", {"Q": 1.0, "UP": 1.0}, "envelope")
    a = Analysis(m).run()
    assert np.allclose(a.base_reaction("Q")[:3], [-30, 0, 5], rtol=1e-9, atol=1e-9)
    assert a.shell_elements["S3"].R_s[2][2] > 0
    for i in (0, 3, 6):
        M = 5.0 * (4.0 - 0.5 * i - 0.25)
        bend = 6 * M / 0.04
        for top, sign in ((True, 1), (False, -1)):
            s = 30 / 0.2 + sign * bend
            axis = "S11" if abs(a.shell_elements[f"S{i}"].R_s[0][0]) > 0.5 else "S22"
            assert np.isclose(shell_value(a, "Q", f"S{i}", "center", axis, True, top), s, rtol=1e-6)
            assert np.isclose(shell_value(a, "Q", f"S{i}", "center", "SVM", True, top), abs(s), rtol=1e-6)
            hi, lo = shell_value(a, "ENV", f"S{i}", "center", axis, True, top)
            assert np.isclose(hi, max(s, -sign * bend), rtol=1e-6) and np.isclose(lo, min(s, -sign * bend), rtol=1e-6)
        assert np.isclose(shell_value(a, "Q", f"S{i}", "center", "SMaxV", True), 5 / 0.2, rtol=1e-6)
    with pytest.raises(ValueError, match="SVM is not available"):
        shell_value(a, "ENV", "S0", "center", "SVM", True)
