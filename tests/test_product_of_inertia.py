"""Product of inertia I23: bending of angles about inclined principal axes (ROADMAP 13.15).

References: closed forms of unsymmetric bending and of the Euler load, and the same member described by its principal axes: a
section with Imax and Imin, without I23, turned by the axis angle. That one uses only the parts of the program that are compared
with OpenSees. Shear areas are 0 there, because a sum of two shear areas cannot be turned.
"""
import json
import math
from dataclasses import replace

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section, s2k, shapes
from rafistruct.compare_pynite import to_pynite
from rafistruct.gui import checks, results, transform, units
from rafistruct.gui.document import Document
from rafistruct.nonprismatic import Segment

E = 2.1e8
HINGE = (False,) * 4 + (True, True)


def _angle(shear=False) -> Section:
    s = Section.angle("L", "S355", 0.15, 0.1, 0.012, 0.01)
    return s if shear else replace(s, As2=0.0, As3=0.0)


def _principal(s: Section):
    big, small, turn = shapes.principal(s.I2, s.I3, s.I23)
    return replace(s, I2=small, I3=big, I23=0.0, shape=None, dims=None, Wel2=None, Wel3=None), turn


def _model(section, turn=0.0, n=3, **frame):
    """A skew cantilever of n frames with loads of every kind. turn: axis angle from the legs to the axes of the section."""
    m = Model("angle", "kN-m")
    m.add_material(Material("S355", E, 0.3, 78.5, alpha=1.2e-5))
    m.add_section(section)
    d = np.array([2.0, 1.0, 0.5])
    for k in range(n + 1):
        m.add_node(f"N{k}", *(d * k / n), **({"restraint": FIXED} if k == 0 else {}))
    for k in range(n):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", section.name, angle=20.0 + turn, **(frame if k == 1 else {}))
    m.add_load_case("Q", self_weight=1)
    m.add_nodal_load("Q", f"N{n}", FX=-40, FY=1, FZ=-2, MX=0.1, MZ=0.3)
    m.add_distributed_load("Q", "F1", "Gravity", 3.0)
    m.add_point_load("Q", "F1", "Y", 1.5, 0.3)
    m.add_load_case("PD", self_weight=1, analysis="nonlinear_static", geometry="p_delta")
    m.load_cases["PD"].nodal = list(m.load_cases["Q"].nodal)
    m.load_cases["PD"].distributed = list(m.load_cases["Q"].distributed)
    m.load_cases["PD"].point = list(m.load_cases["Q"].point)
    return m


def test_properties():
    """Principal values: F. P. Beer, E. R. Johnston, Vector Mechanics for Engineers: Statics, Sample Problem 9.7 (Z-section, in4):
    Ix = 10.38, Iy = 6.97, Ixy = -6.56 give Imax = 15.45, Imin = 1.897 and an axis inclined by 37.7 degrees."""
    big, small, turn = shapes.principal(6.97, 10.38, -6.56)
    assert (big, small) == (pytest.approx(15.45, abs=0.01), pytest.approx(1.897, abs=0.005))
    assert abs(turn) == pytest.approx(37.7, abs=0.05)
    # equal legs: the axis of symmetry is a principal axis; I about it from the two halves cut at 45 degrees
    s = Section.angle("L", "S", 0.1, 0.1, 0.01, 0.01)
    big, small, turn = shapes.principal(s.I2, s.I3, s.I23)
    assert abs(turn) == pytest.approx(45.0) and s.I23 > 0.0
    # I23 by a fine grid of points
    y2, y3 = np.meshgrid((np.arange(300) + 0.5) * 0.0005, (np.arange(200) + 0.5) * 0.0005, indexing="ij")
    there = (y2 < 0.012) | (y3 > 0.09)
    a, b = y2[there], y3[there]
    assert _angle().I23 == pytest.approx(((a - a.mean()) * (b - b.mean())).sum() * 0.0005 ** 2, rel=1e-9)
    for t in (Section.channel("U", "S", 0.2, 0.08, 0.011, 0.009), Section.tee("T", "S", 0.2, 0.15, 0.012, 0.008)):
        assert t.I23 == 0.0
    with pytest.raises(ValueError, match="product of inertia"):
        replace(s, I23=1.01 * s.I2)


def test_unsymmetric_bending():
    """Cantilever, force F along -2 at the end: u2 = -F L^3 I2 / (3 E D), u3 = +F L^3 I23 / (3 E D), D = I2 I3 - I23^2.
    (No moment about axis 2: I23 u2'' + I2 u3'' = 0, from the stress -E (y2 u2'' + y3 u3'').)"""
    s, F, L = _angle(), 10.0, 3.0
    m = Model("c", "kN-m")
    m.add_material(Material("S355", E, 0.3, 0.0))
    m.add_section(s)
    m.add_node("A", 0, 0, 0, FIXED)
    m.add_node("B", L, 0, 0)
    m.add_frame("F", "A", "B", "L")
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-F)
    a = Analysis(m).run()
    D = s.I2 * s.I3 - s.I23 ** 2
    u = a.displacement("P", "B")                    # axis 2 = Z, axis 3 = -Y
    assert u[2] == pytest.approx(-F * L ** 3 * s.I2 / (3 * E * D), rel=1e-12)
    assert -u[1] == pytest.approx(F * L ** 3 * s.I23 / (3 * E * D), rel=1e-12)
    assert np.allclose(a.frame_forces_at("P", "F", 0.0), (0, -F, 0, 0, 0, -F * L), atol=1e-9)
    assert np.allclose(a.base_reaction("P"), (0, 0, F, 0, -F * L, 0), atol=1e-9 * F)
    # between the nodes: u(x) = u(L) (3 x^2 L - x^3) / (2 L^3)
    doc = Document(m)
    doc.analysis = a
    xs, d = results.frame_deflection(doc, "P", "F", 201)
    assert np.allclose(d, np.outer((3 * xs ** 2 * L - xs ** 3) / (2 * L ** 3), u[:3]), atol=2e-4 * abs(u[2]))


CASES = {"plain": {}, "hinge_i": {"release_i": HINGE}, "hinge_j": {"release_j": HINGE}}


@pytest.mark.parametrize("frame", CASES.values(), ids=CASES)
@pytest.mark.parametrize("offsets", [False, True])
def test_equals_principal_axes(frame, offsets):
    """Linear and P-Delta, with releases of both moments and end offsets, against the turned section."""
    s = _angle()
    p, turn = _principal(s)
    runs = []
    for section, t in ((s, 0.0), (p, turn)):
        m = _model(section, t, **frame)
        if frame:           # a hinge inside the cantilever: hold the end
            m.nodes["N3"].restraint = (True, True, True, False, False, False)
        if offsets:
            m.set_end_offsets("F1", 0.1, 0.05, 0.6)
        runs.append(Analysis(m).run())
    a, b = runs
    c, z = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for case in ("Q", "PD"):
        for n in ("N1", "N2", "N3"):
            assert np.allclose(a.displacement(case, n), b.displacement(case, n), rtol=0, atol=1e-9 * 0.1)
        assert np.allclose(a.base_reaction(case)[:3], b.base_reaction(case)[:3], atol=1e-8)
        for x in (0.0, 0.4, 1.0):
            P, V2, V3, T, M2, M3 = b.frame_forces_at(case, "F1", x)
            # axes 2, 3 of b are those of a turned by `turn` about axis 1; M2 has the opposite sign of a moment about +2
            want = (P, V2 * c - V3 * z, V2 * z + V3 * c, T, M2 * c + M3 * z, M3 * c - M2 * z)
            assert np.allclose(a.frame_forces_at(case, "F1", x), want, atol=1e-7)
    if not frame:
        assert np.linalg.norm(a.displacement("PD", "N3")[:3]) > 1.02 * np.linalg.norm(a.displacement("Q", "N3")[:3])
    assert np.allclose(a.base_reaction("Q")[:3] + _applied(s), 0, atol=1e-9 * 10)


def _applied(s):
    L = math.sqrt(4 + 1 + 0.25)
    return np.array([-40.0, 1.0 + 1.5, -2.0 - 3.0 * L / 3 - 78.5 * s.A * L])


def test_large_displacements_equal_principal_axes():
    s = _angle()
    p, turn = _principal(s)
    u = []
    for section, t in ((s, 0.0), (p, turn)):
        m = _model(section, t, n=6)
        m.add_load_case("LD", analysis="nonlinear_static", geometry="large")
        m.add_nodal_load("LD", "N6", FX=-20, FY=20, FZ=-30)
        a = Analysis(m).run(["LD"])
        u.append(a.displacement("LD", "N6"))
    assert np.linalg.norm(u[0][:3]) > 0.1           # large compared with the length of 2.3 m
    assert np.allclose(u[0], u[1], rtol=0, atol=1e-9)


def test_temperature_gradient():
    """A free strain has no bending moment in a cantilever, whatever the section: u = g alpha L^2 / 2."""
    m = _model(_angle(), n=2)
    m.add_load_case("T")
    m.add_frame_temperature("T", "F0", gradient_2=30.0)
    m.add_frame_temperature("T", "F1", gradient_2=30.0)
    a = Analysis(m).run(["T"])
    L = 2 * a.elements["F0"].L
    local = a.elements["F0"].R @ a.displacement("T", "N2")[:3]
    assert np.allclose(np.abs(local), (0, 30 * 1.2e-5 * L ** 2 / 2, 0), atol=1e-12)
    assert np.allclose(a.frame_forces_at("T", "F0", 0.5), 0, atol=1e-9)


@pytest.mark.parametrize("factor", [0.5, 0.9, 1.1])
def test_euler_load_uses_the_smallest_inertia(factor):
    """Pinned strut: pi^2 E Imin / L^2, less than pi^2 E I2 / L^2 that the axes parallel to the legs would give."""
    s, L, n = _angle(), 4.0, 8
    m = Model("strut", "kN-m")
    m.add_material(Material("S355", E, 0.3, 0.0))
    m.add_section(s)
    for k in range(n + 1):
        m.add_node(f"N{k}", 0, 0, L * k / n, {0: (True, True, True, False, False, True), n: (True, True, False, False, False, False)}.get(
            k, (False,) * 6))
    for k in range(n):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", "L")
    small = shapes.principal(s.I2, s.I3, s.I23)[1]
    assert small < 0.6 * s.I2
    Pcr = math.pi ** 2 * E * small / L ** 2
    H = 0.01
    m.add_load_case("H")
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta", max_iter=200)
    for case in ("H", "PD"):
        m.add_nodal_load(case, f"N{n // 2}", FX=H, FY=H)
    m.add_nodal_load("PD", f"N{n}", FZ=-factor * Pcr)
    a = Analysis(m).run()
    # deflection along the weak direction: H' L^3 / (48 E I) * 3 (tan k - k) / k^3, k = pi / 2 sqrt(P / Pcr)  (Timoshenko, Gere 1961, 1.3)
    k = math.pi / 2 * math.sqrt(factor)
    u0, u1 = (a.displacement(c, f"N{n // 2}")[:2] for c in ("H", "PD"))
    big, _, turn = shapes.principal(s.I2, s.I3, s.I23)
    R = a.elements["F0"].R
    t = math.radians(turn)
    weak = (R[2] * math.cos(t) - R[1] * math.sin(t))[:2]    # along the axis of Imax: bending about the axis of Imin
    strong = (R[1] * math.cos(t) + R[2] * math.sin(t))[:2]
    assert u0 @ weak == pytest.approx(H * weak.sum() * L ** 3 / (48 * E * small), rel=1e-9)
    assert u0 @ strong == pytest.approx(H * strong.sum() * L ** 3 / (48 * E * big), rel=1e-9)
    # the closed form changes its sign at the critical load
    assert (u1 @ weak) * (u0 @ weak) * (1.0 - factor) > 0.0
    assert u1 @ weak == pytest.approx(u0 @ weak * 3 * (math.tan(k) - k) / k ** 3, rel=2e-3)


def test_no_jump_from_zero():
    """With shear areas: a very small I23 gives the results without I23, also where other formulas are used for it."""
    s = _angle(shear=True)
    a, b = (Analysis(_model(replace(s, I23=v))).run() for v in (0.0, 1e-9 * s.I2))
    for case in ("Q", "PD"):
        assert np.allclose(a.displacement(case, "N3"), b.displacement(case, "N3"), rtol=1e-7)
        assert np.allclose(a.frame_forces_at(case, "F1", 0.3), b.frame_forces_at(case, "F1", 0.3), atol=1e-6)


def test_not_supported():
    m = _model(_angle(), modifiers=[1, 1, 1, 1, 0.5, 0.5, 1, 1])
    Analysis(m).run(["Q"])
    m.frames["F1"].release_i = (False,) * 5 + (True,)
    m.nodes["N3"].restraint = (True, True, True, False, False, False)
    Analysis(m).run(["Q"])
    m.set_end_offsets("F1", 0.1, 0.0, 0.5)
    with pytest.raises(ValueError, match="Frame 'F1'.*end offsets"):
        Analysis(m).run()
    with pytest.raises(ValueError, match="I23"):
        m.add_nonprismatic("NP", [Segment("L", "L", 1.0)])
    with pytest.raises(ValueError, match="I23"):
        to_pynite(_model(_angle()))


def test_files_of_older_versions(tmp_path):
    m = _model(_angle(shear=True))
    m.add_frame("BRACE", "N0", "N3", "L", release_i=HINGE, release_j=HINGE)
    d = m.to_dict()
    assert Model.from_dict(d).sections["L"] == m.sections["L"]
    for s in d["sections"]:
        s.pop("I23")
    d["format"] = 8
    path = tmp_path / "old.json"
    path.write_text(json.dumps(d), encoding="utf-8")
    old = Document.open(str(path))
    assert old.model.sections["L"].I23 == pytest.approx(m.sections["L"].I23, rel=1e-12)
    (msg,) = checks.changed_results(old)
    assert "3 frames are angles" in msg.text and ("frame", "BRACE") not in msg.objects
    assert not checks.changed_results(Document(m))


def test_units_and_s2k(tmp_path):
    m = _model(_angle(shear=True))
    m.add_section(Section("GEN", "S355", 0.01, 2e-5, 3e-5, 1e-6, I23=-1e-5))
    m.frames["F2"].section = "GEN"
    doc = Document(m)
    path = str(tmp_path / "l.s2k")
    s2k.write(path, m, "KN, m, C")
    assert "Shape=Angle" in open(path, encoding="utf-8").read()
    back, rep = s2k.read(path)
    assert not rep.differs
    for n in ("L", "GEN"):
        assert back.sections[n].I23 == pytest.approx(m.sections[n].I23, rel=1e-12)
    a, b = Analysis(m).run(), Analysis(back).run()
    assert np.allclose(a.displacement("PD", "N3"), b.displacement("PD", "N3"), rtol=1e-9)
    units.convert(doc, ("N-mm", "C"))
    assert m.sections["L"].I23 == pytest.approx(_angle().I23 * 1e12, rel=1e-12)


@pytest.mark.parametrize("centre", [(0.0, 0.0), (0.0, 0.03), (0.02, 0.03)])
def test_mirrored_copy(centre):
    """The copy deflects as the mirror image of the original; a second copy uses the same mirrored section."""
    m = _model(replace(_angle(shear=True), shear_centre=centre))
    doc = Document(m)
    objs = {("frame", f) for f in m.frames}
    for x in (5.0, 9.0):
        transform.replicate(doc, objs, [transform.Motion.mirror("X", x)])
    assert list(m.sections) == ["L", "L_mirrored"] and m.sections["L_mirrored"].I23 == -m.sections["L"].I23
    a = Analysis(m).run()
    end = np.array(m.nodes["N3"].xyz)
    image = next(n for n, k in m.nodes.items() if np.allclose(k.xyz, end * (-1, 1, 1) + (10, 0, 0)))
    for case in ("Q", "PD"):
        u, v = a.displacement(case, "N3"), a.displacement(case, image)
        assert np.allclose(v, u * (-1, 1, 1, 1, -1, -1), rtol=0, atol=1e-10)
