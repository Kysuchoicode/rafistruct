"""P-Delta of frame sections that vary along the member (ROADMAP 13.17).

References, all independent of RafiStruct:
- closed form of a pinned column with EI = E I1 (x / a)^2 from x = a to x = b: the equation x^2 y'' + k^2 y = 0 with k^2 = P a^2 / (E I1)
  has the solutions sqrt(x) sin(beta ln x), sqrt(x) cos(beta ln x), beta^2 = k^2 - 1/4, so that
  Pcr = (E I1 / a^2) (1/4 + pi^2 / ln(b / a)^2) (the bars of variable cross-section of S.P. Timoshenko, J.M. Gere, "Theory of
  Elastic Stability", 2nd ed., McGraw-Hill 1961, chapter 2);
- portal frames of the paper "Mapping web-tapered member to a prismatic member for buckling analysis", Proceedings of the SSRC Annual
  Stability Conference 2013, Examples 1 and 2, Tables 2, 4, 5 and 6 (p. 179): critical loads by ABAQUS, bending stiffness only;
- the same structure with many short prismatic frames, whose difference falls with the square of their length;
- the geometric stiffness of a prismatic frame (Przemieniecki 1968, section 15.2);
- the differential equation of a tapered cantilever, M = F (L - x) + P (v(L) - v(x)) = EI v'', solved by scipy.integrate.solve_bvp;
- a portal frame with tapered columns and rafters is compared with OpenSees in test_vs_opensees.py (T-p-delta of verification/taper_models.py).
"""
import math
import os
import sys

import numpy as np
import pytest
import scipy.integrate
import scipy.linalg

from rafistruct import Analysis, Material, Model, Section
from rafistruct.element import FrameElement, geometric_stiffness
from rafistruct.nonprismatic import Profile, Segment, split

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verification"))
from taper_models import p_delta as taper_model  # noqa: E402

E = 2.0e8
IN_PLANE = (False, True, False, True, False, True)
HINGE = (True, True, True, True, False, True)


def _section(name, I):
    return Section(name, "M", A=1.0, I2=I, I3=I, J=I)        # As = 0: no shear deformation; hardly any axial deformation


def _model():
    m = Model("t", "kN-m")
    m.add_material(Material("M", E, 0.3))
    return m


def _member(m, name, i, j, section, n):
    """The member i-j in n frames that keep its shape."""
    p, q = np.array(m.nodes[i].xyz), np.array(m.nodes[j].xyz)
    xs = [float(x) for x in np.linspace(0.0, np.linalg.norm(q - p), n + 1)]
    names = split(m, section, xs[-1], xs) if section in m.nonprismatic else [section] * n
    nodes = [i] + [m.add_node(f"{name}-{k}", *(p + (q - p) * k / n), IN_PLANE).name for k in range(1, n)] + [j]
    return [m.add_frame(f"{name}-{k}", nodes[k], nodes[k + 1], names[k]).name for k in range(n)]


def _critical_load(m, compressed):
    """Smallest load factor at which K + factor KG is singular, with an axial force of -1 in the frames ``compressed``."""
    m.add_load_case("0")
    a = Analysis(m).run()
    KG = np.zeros((a.n_dof, a.n_dof))
    for f in compressed:
        el, fr = a.elements[f], m.frames[f]
        dofs = np.concatenate([a._dofs(fr.node_i), a._dofs(fr.node_j)])
        KG[np.ix_(dofs, dofs)] += el.Tr.T @ el.K_geometric_local(-1.0) @ el.Tr
    K = a.K.toarray()[np.ix_(a.free, a.free)]
    mu = scipy.linalg.eigh(-KG[np.ix_(a.free, a.free)], K, eigvals_only=True)      # -KG x = mu K x, factor = 1 / mu
    return 1.0 / mu[-1]


@pytest.mark.parametrize("ratio", [1.5, 3.0])
def test_pinned_column_closed_form(ratio):
    """I from I1 to ratio^2 I1, parabolic (its square root is linear)."""
    I1, L = 1.0e-5, 4.0
    a = L / (ratio - 1.0)
    exact = E * I1 / a ** 2 * (0.25 + (math.pi / math.log(ratio)) ** 2)
    err = []
    for n in (2, 4, 8):
        m = _model()
        m.add_section(_section("1", I1))
        m.add_section(_section("2", ratio ** 2 * I1))
        m.add_nonprismatic("T", [Segment("1", "2", ei33=2, ei22=2)])
        m.add_node("A", 0, 0, 0, HINGE)
        m.add_node("B", 0, 0, L, (True, True, False, True, False, True))
        err.append(_critical_load(m, _member(m, "C", "A", "B", "T", n)) / exact - 1.0)
    assert 0.0 < err[2] < 3e-4                               # from above, as every consistent displacement field
    assert err[1] / err[2] == pytest.approx(16, rel=0.15)     # fourth order


@pytest.mark.parametrize("I_beam, abaqus", [(220300e-8, 6547), (47660e-8, 2447)])
def test_published_portal_frames(I_beam, abaqus):
    """Hinged portal, span 24 m, height 8 m, a load P on each column; columns from I = 47660 to 220300 cm4, parabolic; E = 200 GPa."""
    m = _model()
    for name, I in (("base", 47660e-8), ("top", 220300e-8), ("beam", I_beam)):
        m.add_section(_section(name, I))
    m.add_nonprismatic("T", [Segment("base", "top", ei33=2, ei22=2)])
    for name, x, z, r in (("A", 0, 0, HINGE), ("B", 0, 8, IN_PLANE), ("C", 24, 8, IN_PLANE), ("D", 24, 0, HINGE)):
        m.add_node(name, x, 0, z, r)
    columns = _member(m, "L", "A", "B", "T", 4) + _member(m, "R", "D", "C", "T", 4)
    _member(m, "BEAM", "B", "C", "beam", 1)
    P = _critical_load(m, columns)
    assert P == pytest.approx(abaqus, rel=0.011)            # 8 steps for a column


def _tapered(m):
    m.add_section(Section.i_shape("I6", "M", 0.6, 0.2, 0.012, 0.008))
    m.add_section(Section.i_shape("I3", "M", 0.3, 0.2, 0.012, 0.008))
    m.add_nonprismatic("T", [Segment("I3", "I6", ei33=2)])


def _prismatic_steps(m, name, i, j, n):
    p, q = np.array(m.nodes[i].xyz), np.array(m.nodes[j].xyz)
    L = float(np.linalg.norm(q - p))
    prof, last, out = Profile(m.nonprismatic["T"], m.sections, L), i, []
    for k in range(n):
        s = prof.parts[0].section_at(L * (k + 0.5) / n)
        if s.name not in m.sections:
            m.add_section(s)
        node = j if k == n - 1 else m.add_node(f"{name}-{k}", *(p + (q - p) * (k + 1) / n)).name
        out.append(m.add_frame(f"{name}-{k}", last, node, s.name).name)
        last = node
    return out


def test_cantilever_with_axial_load_and_bending_about_both_axes():
    """Shear deformation included; tip displacement and moments along the member against prismatic steps."""
    def run(n, steps):
        m = _model()
        _tapered(m)
        m.add_node("A", 0, 0, 0)
        m.add_node("B", 0, 0, 8.0, (True,) * 6)
        frames = _prismatic_steps(m, "C", "A", "B", n) if steps else _member_free(m, "A", "B", n)
        m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
        m.add_nodal_load("PD", "A", FX=10, FY=2, FZ=-75)          # 60 % of the critical load about axis 2
        a = Analysis(m).run()
        assert np.allclose(a.reaction("PD", "B")[:3], (-10, -2, 75), rtol=1e-9)
        mid = a.frame_forces_at("PD", frames[n // 2], 0.0)[4:] if n > 1 else a.frame_forces_at("PD", frames[0], 0.5)[4:]
        return np.concatenate([a.displacement("PD", "A")[[0, 1, 3, 4]], a.reaction("PD", "B")[3:5], mid])

    def _member_free(m, i, j, n):
        xs = [8.0 * k / n for k in range(n + 1)]
        names = split(m, "T", 8.0, xs)
        nodes = [i] + [m.add_node(f"N{k}", 0, 0, xs[k]).name for k in range(1, n)] + [j]
        return [m.add_frame(f"F{k}", nodes[k], nodes[k + 1], names[k]).name for k in range(n)]
    fine = run(20, False)
    e1, e2 = (np.abs(run(n, True) / fine - 1.0) for n in (20, 40))
    assert e2.max() < 1e-3 and np.abs(e2 - e1 / 4.0).max() < 1e-6        # second order: the limit is ``fine``
    one = run(1, False)
    assert np.abs(one / fine - 1.0).max() < 0.01                                      # one frame for the whole member


def test_constant_section_and_release():
    """Through the integration for a section that varies, a constant section gives the closed form, also with released ends."""
    c = np.array([2e6, 7e4, 5e4, 1e3, 3e3, 9e3])
    args = ((0, 0, 0), (5, 0, 0), 1, 1, 2e6, 3e3, 9e3, 1e3, 7e4, 5e4)
    rel = dict(release_j=(False, False, False, False, True, True))
    d = np.array([0.0, 0.01, -0.02, 0, 0.003, 0.004, 0, 0.03, 0.01, 0, -0.002, 0.001])
    for kw in ({}, rel):
        a, b = FrameElement(*args, varying=([0.0, 2.0, 5.0], lambda x: c), **kw), FrameElement(*args, **kw)
        assert np.allclose(a.K_geometric_local(-40.0), b.K_geometric_local(-40.0), rtol=0, atol=1e-9)
        for x in (0.0, 1.3, 2.0, 5.0):
            assert np.allclose(a.transverse_offsets(a.local_end_displacements(d, -40.0), x),
                               b.transverse_offsets(b.local_end_displacements(d, -40.0), x), rtol=0, atol=1e-13)
        assert np.allclose(a.geometric_shear(d, -40.0), b.geometric_shear(d, -40.0), rtol=1e-10)
    assert np.allclose(FrameElement(*args, varying=([0.0, 5.0], lambda x: c))._geometric_unit,
                       geometric_stiffness(5.0, 1.0, *FrameElement(*args).shear_phi), rtol=0, atol=1e-12)


def test_pinned_leaning_column():
    """A tapered column hinged at both ends leans on a cantilever: it carries no moment and pushes with N times its slope."""
    m = _model()
    _tapered(m)
    m.add_node("A", 0, 0, 0, (True,) * 6)
    m.add_node("B", 0, 0, 5)
    m.add_node("C", 4, 0, 0, (True,) * 6)
    m.add_node("D", 4, 0, 5)
    m.add_frame("CANT", "A", "B", "I6")
    m.add_frame("TIE", "B", "D", "I3")
    m.frames["TIE"].release_i = m.frames["TIE"].release_j = (False,) * 4 + (True, True)
    lean = m.add_frame("LEAN", "C", "D", "T")
    lean.release_i = lean.release_j = (False,) * 4 + (True, True)
    m.nodes["D"].restraint = (False, True, False, True, True, True)          # both frames are hinged there
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "D", FZ=-300)
    m.add_nodal_load("PD", "B", FX=5)
    a = Analysis(m).run()
    u = a.displacement("PD", "D")[0]
    assert a.reaction("PD", "C")[0] == pytest.approx(300 * u / 5, rel=1e-6) and u > 0      # pushes the frame over
    for x in (0.0, 0.4, 1.0):
        assert abs(a.frame_forces_at("PD", "LEAN", x)[4:]).max() < 1e-8
    assert a.reaction("PD", "A")[0] + a.reaction("PD", "C")[0] == pytest.approx(-5, rel=1e-9)


def _cantilever(a, name):
    """UX, UY, -RX, RY of the free end; MX, -MY at the base."""
    u, r = a.displacement("PD", name + "B"), a.reaction("PD", name + "A")
    return np.array([u[0], u[1], -u[3], u[4], r[3], -r[4]])


def _exact_cantilever(k):
    """Values as in _cantilever from the differential equation; EI^(1/k) linear, E = 2.1e8, L = 6, P = 1000."""
    L, P, out = 6.0, 1000.0, []
    for F, i, j in ((10.0, 9e-4, 1e-4), (4.0, 4e-4, 1e-4)):
        EI = lambda x: 2.1e8 * (i ** (1 / k) * (1 - x / L) + j ** (1 / k) * x / L) ** k
        s = scipy.integrate.solve_bvp(lambda x, y: np.vstack([y[1], (F * (L - x) + P * (y[2] - y[0])) / EI(x), 0 * x]),
                                      lambda p, q: np.array([p[0], p[1], q[0] - p[2]]), np.linspace(0, L, 200), np.zeros((3, 200)), tol=1e-10)
        out.append((s.y[0, -1], s.y[1, -1], F * L + P * s.y[0, -1]))
    (u1, r1, m1), (u2, r2, m2) = out
    return np.array([u1, u2, r2, r1, m2, m1])


@pytest.mark.parametrize("k", (1, 2, 3))
def test_cantilevers_exact(k):
    """One frame for each cantilever, against the differential equation."""
    a = Analysis(taper_model()).run()
    assert np.allclose(a.reaction("PD", f"T{k}A")[:3], (-10, -4, 1000), rtol=1e-9)
    assert np.abs(_cantilever(a, f"T{k}") / _exact_cantilever(k) - 1).max() < 0.0014
