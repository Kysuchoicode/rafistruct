"""Masses, free vibration and response spectrum analysis, ROADMAP step 11.

References, all independent of RafiStruct:
- [1] A.K. Chopra, "Dynamics of Structures", 4th ed. 2012, 10.4: two-storey shear frame with masses 2m, m and storey
  stiffnesses 2k, k: w1^2 = k / 2m, w2^2 = 2k / m, shapes (1/2, 1) and (-1, 1). Effective masses by hand: 8m/3 and m/3.
- [2] cantilever with a mass at its end: w^2 = 3 E I / (m h^3) (no shear deformation).
- [3] rigid floor on columns: 3 x 3 matrices K and M of the floor written out here (statics and Koenig's theorem), solved by
  scipy.linalg.eigh.
- [4] E.L. Wilson, A. Der Kiureghian, E.P. Bayo, "A replacement for the SRSS method in seismic analysis", Earthquake
  Engineering and Structural Dynamics 9 (1981), pp. 187-194, Table I: CQC coefficients for 5% damping.
- [5] TCVN 9386-1:2025: Tables 3.2 and 3.3, (3.13) to (3.16), (4.5), (4.11), (4.17) to (4.19), worked out by hand.
- [6] OpenSees: the models of verification/dynamics.py and the five-storey building, compared in test_vs_opensees.py.
Equilibrium (reactions = inertia forces, relative error <= 1e-9) in every model.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pytest
from scipy.linalg import eigh

from rafistruct import FIXED, Analysis, Material, Model, Section, dynamics
from rafistruct.analysis import mode_name
from rafistruct.dynamics import correlation, node_masses
from rafistruct.spectra import Spectrum

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verification"))
import dynamics as models  # noqa: E402

G = 9.80665                     # m/s2
E, H = 3.0e7, 3.0
XY = [(0.0, 0.0), (8.0, 0.0), (8.0, 5.0), (0.0, 5.0)]
SIZE = [0.3, 0.3, 0.6, 0.4]
MASS = [10.0, 4.0, 7.0, 12.0]


def flat(name="S", a=0.2):
    return Spectrum(name, "table", points=[(0.0, a), (10.0, a)])


def balance(an):
    """Mode by mode: the base reaction is minus the resultant of the inertia forces w2 M phi."""
    w2 = an.modal.omega ** 2
    for k in range(len(w2)):
        U = an.modal.shapes[:, k]
        F = np.array([(an.modal.mass * U[d::6]).sum() for d in range(3)]) * w2[k]
        R = an.base_reaction(mode_name(k + 1), springs=True)[:3]
        size = np.abs(an.modal.mass[:, None] * U.reshape(-1, 6)[:, :3]).sum() * w2[k]
        assert np.abs(R + F).max() <= 1e-9 * size


def shear_frame(m=5.0, k=2000.0):
    """Two masses on springs along X [1]."""
    md = Model("shear", "kN-m")
    md.active_dofs = (True, False, False, False, False, False)
    for i, M in enumerate((0.0, 2 * m, m)):
        md.add_node(f"N{i}", float(i), 0.0, 0.0, FIXED if i == 0 else (False,) * 6, mass=M)
    for i, f in enumerate((2.0, 1.0)):
        md.add_link_property(f"P{i}", (True,) + (False,) * 5, (f * k, 0, 0, 0, 0, 0))
        md.add_link(f"L{i}", f"N{i}", f"N{i + 1}", f"P{i}")
    md.add_spectrum(flat())
    return md


def test_two_storey_shear_frame():
    m, k = 5.0, 2000.0
    md = shear_frame(m, k)
    md.add_spectrum_case("EX", {"X": "S"}, modal="SRSS", eccentricity=0.0)
    an = Analysis(md).run()
    assert an.modal.omega ** 2 == pytest.approx([k / (2 * m), 2 * k / m], rel=1e-12)
    ux = np.array([[an.displacement(mode_name(j), f"N{i}")[0] for i in (1, 2)] for j in (1, 2)])
    assert ux[0, 0] / ux[0, 1] == pytest.approx(0.5, rel=1e-12)
    assert ux[1, 0] / ux[1, 1] == pytest.approx(-1.0, rel=1e-12)
    assert an.modal.effective_mass[:, 0] == pytest.approx([8 * m / 3, m / 3], rel=1e-12)
    balance(an)
    # flat spectrum: base shear of a mode = effective mass x Sa
    V = 0.2 * G * m * math.hypot(8 / 3, 1 / 3)
    assert an.base_reaction("EX")[:, 0] == pytest.approx([V, -V], rel=1e-12)
    # top displacement = G1 phi Sa / w1^2: 4/3 of mode 1, -1/3 x 1 of mode 2 (shapes with 1 at the top)
    u = 0.2 * G * math.hypot(4 / 3 * 2 * m / k, -1 / 3 * m / (2 * k))
    assert an.displacement("EX", "N2")[:, 0] == pytest.approx([u, -u], rel=1e-12)


def cantilever():
    """Column of 3 m with 10 t at the top; without shear deformation [2]."""
    m = Model("cantilever", "kN-m")
    m.add_material(Material("C", E, 0.2, 25.0))
    s = Section.rectangle("S", "C", 0.3, 0.5)
    s.As2 = s.As3 = 0.0
    m.add_section(s)
    m.add_node("B", 0, 0, 0, FIXED)
    m.add_node("T", 0, 0, H, mass=10.0)
    m.add_frame("C", "B", "T", "S")
    m.materials["C"].weight = 0.0
    m.add_spectrum(flat())
    m.add_load_case("G", self_weight=0.0)
    m.add_nodal_load("G", "T", FZ=-100.0, FX=3.0)
    m.add_spectrum_case("EX", {"X": "S"}, eccentricity=0.0)
    m.add_spectrum_case("EY", {"Y": ("S", 0.5)}, eccentricity=0.0)
    m.add_spectrum_case("EZ", {"Z": ("S", 0.7)}, eccentricity=0.0)
    return m


def test_cantilever():
    m = cantilever()
    an = Analysis(m).run()
    s = m.sections["S"]
    w2 = sorted([3 * E * s.I2 / (10 * H ** 3), 3 * E * s.I3 / (10 * H ** 3), E * s.A / (H * 10)])
    assert an.modal.omega ** 2 == pytest.approx(w2, rel=1e-10)
    assert an.modal.periods == pytest.approx(2 * math.pi / np.sqrt(w2), rel=1e-10)
    balance(an)
    V = 0.2 * G * 10.0
    assert an.base_reaction("EX")[0][[0, 4]] == pytest.approx([V, V * H], rel=1e-10)
    assert an.base_reaction("EY")[0][1] == pytest.approx(0.5 * V, rel=1e-10)
    assert an.base_reaction("EZ")[0][2] == pytest.approx(0.7 * V, rel=1e-10)


def test_directions_and_combinations():
    m = cantilever()
    spectra = {"X": "S", "Y": ("S", 0.5), "Z": ("S", 0.7)}
    m.add_spectrum_case("SRSS", spectra, eccentricity=0.0)
    m.add_spectrum_case("E30", spectra, directional="100+30", eccentricity=0.0)
    m.add_combination("ADD", {"G": 1.35, "E30": 1.0})
    m.add_combination("MINUS", {"G": 1.35, "E30": -2.0})
    m.add_combination("ENV", {"ADD": 1.0, "G": 1.0}, "envelope")
    m.add_combination("NEG", {"ADD": -1.0, "G": 1.0}, "envelope")
    m.add_combination("SUM", {"ADD": 2.0, "G": -1.0})
    an = Analysis(m).run()
    # support moments and forces of the separate directions; by hand a shear and an axial force of one mass
    part = np.array([an.support_reaction(c, "B")[0] for c in ("EX", "EY", "EZ")])
    assert an.support_reaction("SRSS", "B")[0] == pytest.approx(np.sqrt((part ** 2).sum(axis=0)), rel=1e-12)
    e30 = np.max([part[i] + 0.3 * (part.sum(axis=0) - part[i]) for i in range(3)], axis=0)          # [5] (4.20) to (4.22)
    assert an.support_reaction("E30", "B")[0] == pytest.approx(e30, rel=1e-12)
    g = np.array([-3.0, 0, 100.0, 0, -9.0, 0])
    assert an.support_reaction("G", "B") == pytest.approx(g, abs=1e-9)
    for name, want in {"ADD": (1.35 * g + e30, 1.35 * g - e30), "MINUS": (1.35 * g + 2 * e30, 1.35 * g - 2 * e30),
                       "ENV": (np.maximum(1.35 * g + e30, g), np.minimum(1.35 * g - e30, g)),
                       "NEG": (np.maximum(-1.35 * g + e30, g), np.minimum(-1.35 * g - e30, g)),
                       "SUM": (1.7 * g + 2 * e30, 1.7 * g - 2 * e30)}.items():
        assert an.support_reaction(name, "B") == pytest.approx(np.array(want), rel=1e-9, abs=1e-9), name
        assert an.has_range(name) and an.uses_spectrum(name)
        with pytest.raises(ValueError, match="response spectrum"):
            an.linear_components(name)
    assert not an.uses_spectrum("G") and not an.has_range("G")


def floor_model():
    """Rigid floor on four cantilever columns with a mass over each [3]."""
    m = Model("floor", "kN-m")
    m.add_material(Material("C", E, 0.2, 0.0))
    for k, ((x, y), b, M) in enumerate(zip(XY, SIZE, MASS), 1):
        s = Section.rectangle(f"S{k}", "C", b, b)
        s.As2 = s.As3 = 0.0
        m.add_section(s)
        m.add_node(f"B{k}", x, y, 0.0, FIXED)
        m.add_node(f"T{k}", x, y, H, mass=M)
        m.add_frame(f"C{k}", f"B{k}", f"T{k}", f"S{k}")
    m.add_diaphragm("D1", [f"T{k}" for k in range(1, 5)])
    m.add_spectrum(flat())
    return m


def floor_matrices(m):
    """K and M of the floor for its motion (U, V, R) at the origin."""
    K, M = np.zeros((3, 3)), np.zeros((3, 3))
    for i, ((x, y), mass) in enumerate(zip(XY, MASS), 1):
        s = m.sections[f"S{i}"]
        B = np.array([[1.0, 0.0, -y], [0.0, 1.0, x]])
        K += 3 * E * s.I2 / H ** 3 * B.T @ B
        K[2, 2] += E / 2.4 * s.J / H
        M += mass * B.T @ B
    return K, M


def test_rigid_floor_with_unsymmetric_mass_and_stiffness():
    m = floor_model()
    m.add_spectrum(Spectrum("L", "table", points=[(0.0, 0.1), (1.0, 0.5)]))
    m.add_spectrum_case("EX", {"X": "L"}, eccentricity=0.0)
    m.set_modes(50)
    an = Analysis(m).run()
    K, M = floor_matrices(m)
    w2, Q = eigh(K, M)
    # the four vertical modes of the separate column heads are the others
    horizontal = an.modal.effective_mass[:, 2] < 1e-6
    assert an.modal.omega[horizontal] ** 2 == pytest.approx(w2, rel=1e-9)
    assert len(an.modal.omega) == 3 + 4 and an.modal.all_modes
    L = Q.T @ M @ np.eye(3)[:, :2]
    assert an.modal.effective_mass[horizontal][:, :2] == pytest.approx(L ** 2, rel=1e-8, abs=1e-8)
    assert an.modal.mass_ratios.sum(axis=0) == pytest.approx([1.0, 1.0, 1.0], abs=1e-9)
    balance(an)
    # CQC of the displacement of node T3 with the coefficients of [4], formula written out for 5% damping
    T = 2 * math.pi / np.sqrt(w2)
    y = L[:, 0] * (0.1 + 0.4 * T) * G / w2
    u = y * (Q[0] - XY[2][1] * Q[2])
    r = np.sqrt(w2)[:, None] / np.sqrt(w2)[None, :]
    rho = 8 * 0.05 ** 2 * (1 + r) * r ** 1.5 / ((1 - r ** 2) ** 2 + 4 * 0.05 ** 2 * r * (1 + r) ** 2)
    assert an.displacement("EX", "T3")[0][0] == pytest.approx(math.sqrt(u @ rho @ u), rel=1e-9)


def test_accidental_torsion_of_one_floor():
    m = floor_model()
    m.add_spectrum_case("E0", {"X": "S"}, eccentricity=0.0)
    m.add_spectrum_case("E5", {"X": "S"})
    m.add_spectrum_case("Y5", {"Y": ("S", 2.0)}, eccentricity=0.1)
    an = Analysis(m).run()
    K, _ = floor_matrices(m)
    for case, d, L, e, factor in (("E5", "X", 5.0, 0.05, 1.0), ("Y5", "Y", 8.0, 0.1, 2.0)):
        F = factor * 0.2 * G * sum(MASS)                    # (4.5) with lambda = 1: a table has no TC
        assert an.spectral[case].storey_forces[d]["D1"] == pytest.approx(F, rel=1e-12)
        q = np.linalg.solve(K, [0.0, 0.0, e * L * F])       # (4.17), statics [3]
        for k, (x, y) in enumerate(XY, 1):
            u = an.displacement(an.spectral[case].torsion[d], f"T{k}")
            assert u[[0, 1, 5]] == pytest.approx([q[0] - y * q[2], q[1] + x * q[2], q[2]], rel=1e-9, abs=1e-15)
    k = "T3"
    extra = np.abs(an.displacement(an.spectral["E5"].torsion["X"], k))
    assert an.displacement("E5", k)[0] == pytest.approx(an.displacement("E0", k)[0] + extra, rel=1e-9, abs=1e-15)


@pytest.mark.parametrize("ground, lam", [("A", 1.0), ("D", 0.85)])
def test_storey_forces_of_the_accidental_torsion(ground, lam):
    """[5] (4.5) and (4.11): three floors, heights 3, 6, 9 m above the base, masses 20, 20, 10 t."""
    m = Model("storeys", "kN-m")
    m.add_material(Material("C", E, 0.2, 0.0))
    m.add_section(Section.rectangle("S", "C", 0.4, 0.4))
    masses = (20.0, 20.0, 10.0)
    for i, x in enumerate((0.0, 6.0)):
        m.add_node(f"N{i}0", x, 0, 2.0, FIXED)
        for k in (1, 2, 3):
            m.add_node(f"N{i}{k}", x, 0, 2.0 + 3.0 * k, mass=masses[k - 1] / 2)
            m.add_frame(f"C{i}{k}", f"N{i}{k - 1}", f"N{i}{k}", "S")
    for k in (1, 2, 3):
        m.add_diaphragm(f"D{k}", [f"N0{k}", f"N1{k}"])
    m.add_spectrum(Spectrum("EC", ag=0.1, ground=ground, q=3.0))
    m.add_spectrum_case("E", {"Y": "EC"})
    m.set_modes(18)
    an = Analysis(m).run()
    T1 = an.modal.periods[np.argmax(an.modal.effective_mass[:, 1])]
    TC, TD, S = {"A": (0.4, 2.0, 1.0), "D": (0.8, 2.0, 1.35)}[ground]
    assert TC < T1 < TD and (T1 <= 2 * TC) == (lam == 0.85)
    Fb = max(0.1 * S * 2.5 / 3.0 * TC / T1, 0.2 * 0.1) * G * 50.0 * lam
    zm = np.array([3.0 * 20, 6.0 * 20, 9.0 * 10])
    assert list(an.spectral["E"].storey_forces["Y"].values()) == pytest.approx(Fb * zm / zm.sum(), rel=1e-9)
    assert an.base_reaction(an.spectral["E"].torsion["Y"])[5] == pytest.approx(-0.05 * 6.0 * Fb, rel=1e-9)


def test_cqc_coefficients():
    """[4] Table I, three decimals."""
    rho = correlation(np.array([13.869, 13.931, 43.995, 44.189, 54.418]), 0.05, "CQC")
    assert np.diag(rho) == pytest.approx(np.ones(5), abs=1e-15)
    want = [[1, 0.998, 0.006, 0.006, 0.004], [0.998, 1, 0.006, 0.006, 0.004], [0.006, 0.006, 1, 0.998, 0.180],
            [0.006, 0.006, 0.998, 1, 0.186], [0.004, 0.004, 0.180, 0.186, 1]]
    assert np.abs(rho - want).max() <= 0.00051
    assert np.array_equal(correlation(np.array([1.0, 1.01]), 0.05, "SRSS"), np.eye(2))


@pytest.mark.parametrize("shape, ground, S, TB, TC, TD", [
    (1, "A", 1.0, 0.15, 0.4, 2.0), (1, "B", 1.2, 0.15, 0.5, 2.0), (1, "C", 1.15, 0.2, 0.6, 2.0), (1, "D", 1.35, 0.2, 0.8, 2.0),
    (1, "E", 1.4, 0.15, 0.5, 2.0), (2, "A", 1.0, 0.05, 0.25, 1.2), (2, "B", 1.35, 0.05, 0.25, 1.2),
    (2, "C", 1.5, 0.1, 0.25, 1.2), (2, "D", 1.8, 0.1, 0.3, 1.2), (2, "E", 1.6, 0.05, 0.25, 1.2)])
def test_design_spectrum(shape, ground, S, TB, TC, TD):
    """[5] (3.13) to (3.16) at the corners and between them."""
    s = Spectrum("E", ag=0.12, ground=ground, shape=shape, q=2.0).check()
    a = 0.12 * S
    assert s.value(0.0) == pytest.approx(a * 2 / 3, rel=1e-12)
    assert s.value(TB / 2) == pytest.approx(a * (2 / 3 + 1.25) / 2, rel=1e-12)
    assert s.value(TB) == s.value(TC) == pytest.approx(a * 1.25, rel=1e-12)
    assert s.value(0.5 * (TC + TD)) == pytest.approx(max(a * 1.25 * TC / (0.5 * (TC + TD)), 0.024), rel=1e-12)
    assert s.value(TD) == pytest.approx(max(a * 1.25 * TC / TD, 0.024), rel=1e-12)
    assert s.value(1.1 * TD) == pytest.approx(max(a * 1.25 * TC / (1.21 * TD), 0.024), rel=1e-12)
    assert s.value(20.0) == pytest.approx(0.2 * 0.12, rel=1e-12)        # lower bound beta ag


def test_table_spectrum():
    s = Spectrum("T", "table", points=[(0.1, 0.2), (0.5, 0.4), (1.0, 0.1)]).check()
    assert [s.value(t) for t in (0.0, 0.1, 0.3, 0.5, 0.75, 1.0, 9.0)] == pytest.approx([0.2, 0.2, 0.3, 0.4, 0.25, 0.1, 0.1])


@pytest.mark.parametrize("make", list(models.MODELS.values()), ids=list(models.MODELS))
def test_masses_and_modes(make):
    """Total mass = weight / g, all modes together have all the mass, equilibrium."""
    m = make()
    m.set_modes(1000)
    an = Analysis(m).run()
    mass = node_masses(an)
    src = m.mass_source
    weight = sum(f * -an._case_loads(c)[0][2::6].sum() for c, f in src.loads.items())
    if src.elements:
        weight += G * sum(n.mass for n in m.nodes.values())
        for n, f in m.frames.items():
            s = m.sections[f.section]
            weight += s.A * an.elements[n].L * m.materials[s.material].weight * f.modifiers[6]
        for x in m.shells.values():                         # D3: rectangles of 2 m x 2 m
            s = m.shell_sections[x.section]
            weight += 4.0 * s.thickness * m.materials[s.material].weight
    assert mass.sum() == pytest.approx(weight / G, rel=1e-12)
    assert an.modal.all_modes
    assert an.modal.mass_ratios.sum(axis=0) == pytest.approx([1.0] * 3, abs=1e-9)
    balance(an)


def test_mass_of_a_trapezoidal_load():
    """Simple hand value: the total of the load, at the ends by the fixed-end reactions; upward loads take mass away."""
    m = cantilever()
    m.add_node("R", 4.0, 0, H, FIXED)
    m.add_frame("B1", "T", "R", "S")
    m.add_load_case("Q")
    m.add_distributed_load("Q", "B1", "Gravity", 12.0)
    m.add_nodal_load("Q", "T", FZ=8.0)
    m.set_mass_source(False, {"Q": 0.5})
    with pytest.warns(UserWarning, match="node masses are not used"):
        an = Analysis(m).run(modal=True, cases=[])
    assert node_masses_quiet(an) == pytest.approx(np.array([0.0, 24.0 - 8.0, 24.0]) * 0.5 / G, rel=1e-12)


def node_masses_quiet(an):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return node_masses(an)


def test_large_models_use_the_sparse_solver(monkeypatch):
    m = models.d3()
    m.set_modes(6)
    a = Analysis(m).run(cases=[], modal=True).modal
    monkeypatch.setattr(dynamics, "DENSE", 10)
    b = Analysis(m).run(cases=[], modal=True).modal
    assert not b.all_modes
    assert b.omega == pytest.approx(a.omega, rel=1e-10)
    assert b.effective_mass == pytest.approx(a.effective_mass, abs=1e-8 * a.total.max())


def test_too_few_modes_warn():
    m = floor_model()
    m.add_spectrum_case("EX", {"X": "S"}, eccentricity=0.0)
    m.set_modes(1)
    with pytest.warns(UserWarning, match=r"'EX': the 1 modes have .* along X, less than 90%"):
        Analysis(m).run()


def test_accidental_torsion_warning_and_error():
    m = cantilever()
    m.add_spectrum(Spectrum("EC", ag=0.1))
    m.add_spectrum_case("E1", {"X": "EC"}, eccentricity=0.0)
    with pytest.warns(UserWarning, match="without the accidental torsion"):
        Analysis(m).run(["E1"])
    m.add_spectrum_case("E2", {"X": "EC"})
    with pytest.raises(ValueError, match="'E2': the accidental eccentricity needs rigid floors"):
        Analysis(m).run(["E2"])


def test_save_and_open():
    m = models.d1()
    m.set_node_mass("N011", 5.0)
    m.add_spectrum(Spectrum("EC", ag=0.1, ground="C", shape=2, q=3.9))
    n = Model.from_dict(json.loads(json.dumps(m.to_dict())))
    assert json.dumps(n.to_dict()) == json.dumps(m.to_dict())
    assert n.mass_source == m.mass_source and n.n_modes == 9 and n.spectra == m.spectra and n.nodes["N011"].mass == 5.0
    assert n.spectrum_cases == m.spectrum_cases


def test_files_of_older_versions():
    """Format 9 has none of the new fields."""
    d = cantilever().to_dict()
    for k in ("mass_source", "n_modes", "spectra", "spectrum_cases"):
        d.pop(k, None)
    for n in d["nodes"]:
        del n["mass"]
    d["format"] = 9
    m = Model.from_dict(d)
    assert m.mass_source.elements and not m.mass_source.loads and m.n_modes == 12
    assert not m.spectra and not m.spectrum_cases and all(n.mass == 0.0 for n in m.nodes.values())


def test_input_errors():
    m = cantilever()
    for kw, text in (({"ag": None}, "ag/g is required"), ({"ag": 0.1, "ground": "S1"}, "ground type"), ({"ag": 0.1, "shape": 3}, "1 or 2"),
                     ({"ag": 0.1, "q": 0.5}, "q must be >= 1"), ({"ag": -0.1}, "ag must be > 0"), ({"kind": "x"}, "kind"),
                     ({"kind": "table", "points": [(0, 1)]}, "at least 2 points"),
                     ({"kind": "table", "points": [(1, 1), (1, 2)]}, "must increase"),
                     ({"kind": "table", "points": [(0, -1), (1, 2)]}, ">= 0")):
        with pytest.raises(ValueError, match=text):
            m.add_spectrum(Spectrum("BAD", **kw))
    m.add_spectrum(Spectrum("EC", ag=0.1))
    for args, kw, text in ((({},), {}, "at least one direction"), (({"W": "S"},), {}, "direction 'W'"),
                           (({"X": ("S", 0.0)},), {}, "factor of direction X"), (({"X": "S"},), {"modal": "ABS"}, "modal"),
                           (({"X": "S"},), {"directional": "ABS"}, "directional"), (({"X": "S"},), {"damping": 0.0}, "damping"),
                           (({"X": "S"},), {"eccentricity": 1.0}, "eccentricity"), (({"Z": "EC"},), {}, "vertical spectrum")):
        with pytest.raises(ValueError, match=text):
            m.add_spectrum_case("E", *args, **kw)
    with pytest.raises(KeyError, match="spectrum 'NO' does not exist"):
        m.add_spectrum_case("E", {"X": "NO"})
    for add in (lambda: m.add_spectrum_case("G", {"X": "S"}), lambda: m.add_load_case("EX"),
                lambda: m.add_combination("EX", {"G": 1.0})):
        with pytest.raises(ValueError, match="already a"):
            add()
    with pytest.raises(ValueError, match="mass"):
        m.set_node_mass("T", -1.0)
    with pytest.raises(ValueError, match="number of modes"):
        m.set_modes(0)
    with pytest.raises(KeyError):
        m.set_mass_source(True, {"NO": 1.0})
    m.units = None
    with pytest.raises(ValueError, match="units are not declared"):
        Analysis(m).run()


def test_model_without_mass():
    m = cantilever()
    m.set_node_mass("T", 0.0)
    with pytest.raises(ValueError, match="no node that can move has a mass"):
        Analysis(m).run()


def test_self_weight_counted_twice_warns():
    m = cantilever()
    m.load_cases["G"].self_weight = 1.0
    m.set_mass_source(True, {"G": 1.0})
    with pytest.warns(UserWarning, match="counted twice"):
        Analysis(m).run(["EX"])


def test_member_checks_never_pass_with_an_earthquake():
    """RafiStruct 1.0 has no member checks for these combinations: "not supported", never a ratio."""
    from rafistruct.design.framework import check_members
    from rafistruct.design.ec3 import EC3
    m = cantilever()
    m.add_combination("ULS", {"G": 1.35}, basis="EN1990")
    m.add_combination("SEIS", {"G": 1.0, "EX": 1.0}, basis="EN1990")
    an = Analysis(m).run()
    for combos in (None, ["SEIS"]):
        checks = check_members(an, EC3(), combinations=combos).members["C"].checks
        quake = [c for c in checks if c.combination == "SEIS"]
        assert quake and all(c.status == "not supported" and c.ratio is None for c in quake)


def _posts_and_slab(mass=None):
    m = Model("mass", "kN-m")
    m.add_material(Material("C", 3e7, 0.2, 25.0, mass=mass))
    m.add_section(Section.rectangle("S", "C", 0.4, 0.4))
    m.add_shell_section("SLAB", "C", 0.2)
    for j, (x, y) in enumerate(((0, 0), (4, 0), (4, 4), (0, 4))):
        m.add_node(f"A{j}", x, y, 0, FIXED)
        m.add_node(f"B{j}", x, y, 3)
        m.add_frame(f"C{j}", f"A{j}", f"B{j}", "S")
    m.add_shell("P", [f"B{j}" for j in range(4)], "SLAB")
    m.add_load_case("DEAD", 1.0)
    m.add_spectrum(flat())
    m.add_spectrum_case("EX", {"X": "S"}, eccentricity=0.0)
    return m


def test_mass_of_a_material_apart_from_its_weight():
    """By hand: volume 4 x 0.16 x 3 + 16 x 0.2 = 5.12 m3. The masses use the mass per volume, the self weight only the unit weight.
    Double the mass: every w^2 is the half, K phi = w^2 M phi."""
    rho = 2 * 25.0 / G
    a, b = (Analysis(_posts_and_slab(r)).run() for r in (None, rho))
    for an, r in ((a, 25.0 / G), (b, rho)):
        balance(an)
        assert node_masses(an).sum() == pytest.approx(5.12 * r, rel=1e-9)
        assert an.base_reaction("DEAD")[2] == pytest.approx(5.12 * 25.0, rel=1e-9)
    assert b.modal.omega ** 2 == pytest.approx(a.modal.omega ** 2 / 2, rel=1e-8)
    same = Analysis(_posts_and_slab(25.0 / G)).run()
    assert same.modal.omega == pytest.approx(a.modal.omega, rel=1e-8)


def test_mass_of_a_material_is_saved_and_checked():
    d = _posts_and_slab(2.4).to_dict()
    assert Model.from_dict(d).materials["C"].mass == 2.4
    old = _posts_and_slab().to_dict()
    assert "mass" not in old["materials"][0] and Model.from_dict(old).materials["C"].mass is None
    for bad in (-1.0, math.nan):
        with pytest.raises(ValueError, match="'C'.*mass"):
            Material("C", 3e7, mass=bad)
