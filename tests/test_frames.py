"""Tests against problems with analytical solutions."""
import math

import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, AnalysisError, Material, Model, Section

E = 2.0e8      # kN/m2
NU = 0.3
REL = 1e-9


def beam_model(L=6.0, shear=False, restraint_i=FIXED, restraint_j=None, n_seg=1,
               along=(1.0, 0.0, 0.0)):
    m = Model()
    m.add_material(Material("STEEL", E, NU, weight=78.5))
    s = Section("SEC", "STEEL", A=0.01, I2=2e-5, I3=8e-5, J=1e-5,
                As2=0.006 if shear else 0.0, As3=0.006 if shear else 0.0)
    m.add_section(s)
    d = np.array(along) / np.linalg.norm(along)
    for k in range(n_seg + 1):
        p = d * L * k / n_seg
        r = restraint_i if k == 0 else (restraint_j if (k == n_seg and restraint_j) else
                                         (False,) * 6)
        m.add_node(f"N{k}", *p, restraint=r)
    for k in range(n_seg):
        m.add_frame(f"F{k}", f"N{k}", f"N{k+1}", "SEC")
    return m, s


def test_cantilever_tip_load_bending_only():
    L, P = 5.0, 10.0
    m, s = beam_model(L)
    m.add_load_case("P")
    m.add_nodal_load("P", "N1", FZ=-P)
    a = Analysis(m).run()
    u = a.displacement("P", "N1")
    assert u[2] == pytest.approx(-P * L ** 3 / (3 * E * s.I3), rel=REL)
    assert u[4] == pytest.approx(P * L ** 2 / (2 * E * s.I3), rel=REL)  # RY
    r = a.reaction("P", "N0")
    assert r[2] == pytest.approx(P, rel=REL)
    assert r[4] == pytest.approx(-P * L, rel=REL)  # MY: lever arm +X, force -Z


def test_cantilever_with_shear_deformation():
    L, P = 2.0, 50.0
    m, s = beam_model(L, shear=True)
    m.add_load_case("P")
    m.add_nodal_load("P", "N1", FY=P)
    a = Analysis(m).run()
    G = E / (2 * (1 + NU))
    expected = P * L ** 3 / (3 * E * s.I2) + P * L / (G * s.As3)
    assert a.displacement("P", "N1")[1] == pytest.approx(expected, rel=REL)


def test_simply_supported_uniform_load_with_shear():
    L, w = 8.0, 12.0
    m, s = beam_model(L, shear=True, restraint_i=PINNED,
                      restraint_j=(False, True, True, True, False, False), n_seg=2)
    m.add_load_case("W")
    for f in ("F0", "F1"):
        m.add_distributed_load("W", f, "Gravity", w)
    a = Analysis(m).run()
    G = E / (2 * (1 + NU))
    mid = -(5 * w * L ** 4 / (384 * E * s.I3) + w * L ** 2 / (8 * G * s.As2))
    assert a.displacement("W", "N1")[2] == pytest.approx(mid, rel=REL)
    # Positive midspan moment (bottom fibre in tension)
    assert a.frame_forces_at("W", "F0", 1.0)[5] == pytest.approx(w * L ** 2 / 8, rel=REL)
    # Shear at the left support
    assert abs(a.frame_forces_at("W", "F0", 0.0)[1]) == pytest.approx(w * L / 2, rel=REL)
    # Moment at quarter span (middle of element F0)
    x = L / 4
    assert a.frame_forces_at("W", "F0", 0.5)[5] == pytest.approx(w * x * (L - x) / 2, rel=REL)


def test_fixed_fixed_uniform_and_point_load():
    L, w, P, aa = 6.0, 10.0, 30.0, 2.0
    m, _ = beam_model(L, restraint_j=FIXED)
    m.add_load_case("W")
    m.add_distributed_load("W", "F0", "Gravity", w)
    m.add_load_case("P")
    m.add_point_load("P", "F0", "Gravity", P, position=aa, relative=False)
    a = Analysis(m).run()
    assert a.frame_forces_at("W", "F0", 0.0)[5] == pytest.approx(-w * L ** 2 / 12, rel=REL)
    assert a.frame_forces_at("W", "F0", 0.5)[5] == pytest.approx(w * L ** 2 / 24, rel=REL)
    b = L - aa
    assert a.frame_forces_at("P", "F0", 0.0)[5] == pytest.approx(-P * aa * b ** 2 / L ** 2, rel=REL)
    assert a.frame_forces_at("P", "F0", 1.0)[5] == pytest.approx(-P * aa ** 2 * b / L ** 2, rel=REL)


def test_partial_uniform_load_equilibrium():
    L, w = 7.0, 9.0
    m, _ = beam_model(L, restraint_j=FIXED)
    m.add_load_case("W")
    m.add_distributed_load("W", "F0", "Gravity", w, start=0.2, end=0.6)
    a = Analysis(m).run()
    total = a.reaction("W", "N0")[2] + a.reaction("W", "N1")[2]
    assert total == pytest.approx(w * 0.4 * L, rel=REL)


def test_release_gives_propped_cantilever():
    """Fixed - pinned via M3 release at end j: fixed-end M = wL^2/8."""
    L, w = 5.0, 4.0
    m = Model()
    m.add_material(Material("S", E, NU))
    m.add_section(Section("SEC", "S", A=0.01, I2=2e-5, I3=8e-5, J=1e-5))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0, restraint=FIXED)
    m.add_frame("F", "A", "B", "SEC", release_j=(False, False, False, False, False, True))
    m.add_load_case("W")
    m.add_distributed_load("W", "F", "Gravity", w)
    a = Analysis(m).run()
    assert a.frame_forces_at("W", "F", 0.0)[5] == pytest.approx(-w * L ** 2 / 8, rel=REL)
    assert a.frame_forces_at("W", "F", 1.0)[5] == pytest.approx(0.0, abs=1e-9)
    assert a.reaction("W", "B")[4] == pytest.approx(0.0, abs=1e-9)


def portal(h=4.0, L=6.0, Ic=1e-4, Ib=2e-4):
    m = Model()
    m.add_material(Material("S", E, NU))
    m.add_section(Section("COL", "S", A=1e3, I2=Ic, I3=Ic, J=1e-4))
    m.add_section(Section("BEAM", "S", A=1e3, I2=Ib, I3=Ib, J=1e-4))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 0, 0, h)
    m.add_node("C", L, 0, h)
    m.add_node("D", L, 0, 0, restraint=FIXED)
    m.add_frame("C1", "A", "B", "COL")
    m.add_frame("B1", "B", "C", "BEAM")
    m.add_frame("C2", "D", "C", "COL")
    return m


def test_fixed_portal_lateral_load_kleinlogel():
    h, L, Ic, Ib, H = 4.0, 6.0, 1e-4, 2e-4, 20.0
    m = portal(h, L, Ic, Ib)
    m.add_load_case("H")
    m.add_nodal_load("H", "B", FX=H)
    a = Analysis(m).run()
    k = (Ib / L) / (Ic / h)
    MA = H * h / 2 * (3 * k + 1) / (6 * k + 1)
    MB = H * h / 2 * 3 * k / (6 * k + 1)
    rel = 1e-6  # A large but finite
    assert abs(a.reaction("H", "A")[4]) == pytest.approx(MA, rel=rel)
    assert abs(a.reaction("H", "D")[4]) == pytest.approx(MA, rel=rel)
    assert abs(a.frame_forces_at("H", "C1", 1.0)[5]) == pytest.approx(MB, rel=rel)
    base = a.base_reaction("H")
    assert base[0] == pytest.approx(-H, rel=REL)


def test_local_axes_convention():
    m = portal()
    a = Analysis(m)
    a._build_elements()
    col = a.elements["C1"].R
    beam = a.elements["B1"].R
    np.testing.assert_allclose(col[1], [1, 0, 0], atol=1e-12)   # column: axis 2 = +X
    np.testing.assert_allclose(beam[1], [0, 0, 1], atol=1e-12)  # beam: axis 2 points up
    np.testing.assert_allclose(beam[2], [0, -1, 0], atol=1e-12)


def test_space_frame_rotation_invariance():
    """Rotate the whole model about Z: displacements rotate along, internal forces unchanged."""
    def build(theta):
        c, s = math.cos(theta), math.sin(theta)
        rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        m = Model()
        m.add_material(Material("C", 3e7, 0.2, weight=25))
        m.add_section(Section.rectangle("R", "C", 0.5, 0.3))
        # square column: the local axes of a vertical column always follow +X, so a symmetric section is needed
        m.add_section(Section.rectangle("SQ", "C", 0.4, 0.4))
        pts = {"A": (0, 0, 0), "B": (0, 0, 3), "C": (4, 0, 3), "D": (4, 0, 0),
               "E": (4, 5, 3), "F": (4, 5, 0)}
        for n, p in pts.items():
            q = rot @ np.array(p, float)
            m.add_node(n, *q, restraint=FIXED if p[2] == 0 else (False,) * 6)
        for name, (i, j) in {"c1": ("A", "B"), "c2": ("D", "C"), "c3": ("F", "E"),
                             "b1": ("B", "C"), "b2": ("C", "E")}.items():
            m.add_frame(name, i, j, "SQ" if name.startswith("c") else "R")
        m.add_load_case("DEAD", self_weight=1.0)
        m.add_distributed_load("DEAD", "b2", "Gravity", 15.0)
        m.add_point_load("DEAD", "b1", "2", -40.0, position=0.3)
        return m, rot

    m0, _ = build(0.0)
    m1, rot = build(0.7)
    a0, a1 = Analysis(m0).run(), Analysis(m1).run()
    for n in ("B", "C", "E"):
        u0, u1 = a0.displacement("DEAD", n), a1.displacement("DEAD", n)
        np.testing.assert_allclose(rot @ u0[:3], u1[:3], atol=1e-12)
        np.testing.assert_allclose(rot @ u0[3:], u1[3:], atol=1e-12)
    for f in ("c1", "c2", "c3", "b1", "b2"):
        for x in (0.0, 0.3, 1.0):
            f0, f1 = a0.frame_forces_at("DEAD", f, x), a1.frame_forces_at("DEAD", f, x)
            if f.startswith("c"):  # column: compare the magnitude of moments/shears in both directions
                for p_ in ((1, 2), (4, 5)):
                    assert np.hypot(*f0[list(p_)]) == pytest.approx(np.hypot(*f1[list(p_)]),
                                                                    abs=1e-8)
                np.testing.assert_allclose(f0[[0, 3]], f1[[0, 3]], atol=1e-8)
            else:
                np.testing.assert_allclose(f0, f1, atol=1e-8)
    # Total vertical reaction = total load
    W = 25 * (0.16 * 3 * 3 + 0.15 * (4 + 5)) + 15.0 * 5 + 40.0
    assert a0.base_reaction("DEAD")[2] == pytest.approx(W, rel=1e-10)


def test_member_equilibrium_internal_forces_continuity():
    """Internal forces at the element end match the end j forces."""
    m, _ = beam_model(6.0, restraint_j=FIXED, along=(1, 2, 0.5))
    m.add_load_case("W")
    m.add_distributed_load("W", "F0", "Gravity", 5.0, 0.1, 0.9)
    m.add_point_load("W", "F0", "3", 7.0, 0.4)
    a = Analysis(m).run()
    end = a.results["W"].end_forces["F0"][6:].copy()
    end[4] = -end[4]  # M2 sign convention
    np.testing.assert_allclose(a.frame_forces_at("W", "F0", 1.0), end, atol=1e-9)


def test_combinations_linear_and_envelope():
    m, _ = beam_model(5.0)
    m.add_load_case("D")
    m.add_nodal_load("D", "N1", FZ=-10)
    m.add_load_case("L")
    m.add_nodal_load("L", "N1", FZ=-4)
    m.add_combination("ULS", {"D": 1.35, "L": 1.5})
    m.add_combination("ENV", {"ULS": 1.0, "D": 1.0}, kind="envelope")
    a = Analysis(m).run()
    uD, uL = a.displacement("D", "N1"), a.displacement("L", "N1")
    np.testing.assert_allclose(a.displacement("ULS", "N1"), 1.35 * uD + 1.5 * uL)
    env = a.displacement("ENV", "N1")
    assert env[1][2] == pytest.approx((1.35 * uD + 1.5 * uL)[2])
    assert env[0][2] == pytest.approx(uD[2])
    Mi = a.frame_forces_at("ULS", "F0", 0.0)[5]
    assert Mi == pytest.approx(-(1.35 * 10 + 1.5 * 4) * 5.0, rel=REL)


def test_mechanism_detected():
    m = Model()
    m.add_material(Material("S", E, NU))
    m.add_section(Section("SEC", "S", A=0.01, I2=2e-5, I3=8e-5, J=1e-5))
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 4, 0, 0)
    m.add_frame("F", "A", "B", "SEC")
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-1)
    with pytest.raises(AnalysisError):
        Analysis(m).run()


def test_save_load_roundtrip(tmp_path):
    m = portal()
    m.add_load_case("H")
    m.add_nodal_load("H", "B", FX=5)
    m.add_distributed_load("H", "B1", "Gravity", 3)
    m.add_combination("C", {"H": 1.2})
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    a1, a2 = Analysis(m).run(), Analysis(m2).run()
    np.testing.assert_allclose(a1.displacement("C", "C"), a2.displacement("C", "C"))
