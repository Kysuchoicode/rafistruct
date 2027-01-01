"""Large displacements in nonlinear static cases (ROADMAP step 9.3b).

References, all independent of RafiStruct:
- [ARC] Pure bending: a cantilever of length L under an end moment M bends into a circular arc
  of radius R = EI / M (Euler-Bernoulli, exact at any rotation); the tip at angle theta = M L /
  EI is at x = R (1 - cos theta), z = R sin theta. Elements with straight chords of unchanged
  length turn by theta / n from one to the next: the tip is at the sum of (L / n) (sin, cos) of (i + 1/2) theta / n, exact for any n.
- [ELASTICA] Cantilever with a tip load P perpendicular to its axis: EI theta'' = -P cos theta,
  theta(0) = 0, theta'(L) = 0 (inextensible elastica), solved here by shooting with
  scipy.integrate.solve_ivp. For P L^2 / EI = 2 it gives tip deflection 0.49346 L, shortening
  0.16064 L and tip rotation 0.78175, the values tabulated by K. Mattiasson, "Numerical results
  from large deflection beam and frame problems analysed by means of elliptic integrals",
  International Journal for Numerical Methods in Engineering 17 (1981) 145-153, Table 1.
- [TORSION] Uniform torsion: the end rotation is T L / (G J) at any angle (circular shaft, no
  warping).
  The same equation with a uniform load w, EI theta'' = -w (L - s) cos theta, and with an axial load P next to the lateral load H,
  EI theta'' = -(H cos theta + P sin theta).
Equilibrium of forces (sum of support reactions = applied loads, <= 1e-9) is checked in every
model. Moments are not checked in the deformed geometry: the elements carry the
shear (Mi + Mj) / L0 on their original length (see corotational.py).
"""
import math
import os
import sys

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from rafistruct import FIXED, Analysis, AnalysisError, Material, Model, Section
from rafistruct.corotational import rot_exp, rot_log
from rafistruct.nonlinear import NonlinearError, solve_static

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "verification"))

from models import MODELS  # noqa: E402

E, I, L = 2.0e8, 1.0e-5, 3.0
EI = E * I
G = E / 2.6
PLANE = (False, True, False, True, False, True)


def _model(n, along=(0.0, 0.0, 1.0), restraint=PLANE, n_steps=10, J=I, A=0.01):
    m = Model()
    m.add_material(Material("M", E, 0.3, weight=0.0))
    m.add_section(Section("C", "M", A=A, I2=I, I3=I, J=J))
    d = np.asarray(along, float) / np.linalg.norm(along)
    names = [f"N{i}" for i in range(n + 1)]
    for i, nm in enumerate(names):
        p = d * L * i / n
        m.add_node(nm, *p, restraint=FIXED if i == 0 else restraint)
    for i in range(n):
        m.add_frame(f"F{i}", names[i], names[i + 1], "C")
    m.add_load_case("LD", analysis="nonlinear_static", geometry="large", n_steps=n_steps)
    return m, names[-1]


def _equilibrium(m, a, case, applied):
    tot = sum(a.support_reaction(case, n)[:3] for n in m.nodes)
    applied = np.asarray(applied, float)
    assert np.allclose(tot, -applied, rtol=0, atol=1e-9 * max(1.0, np.abs(applied).max()))


def _chords(n, theta):
    """[ARC] Tip of n straight chords: (sideways, along)."""
    angles = (np.arange(n) + 0.5) * theta / n
    return L / n * np.sin(angles).sum(), L / n * np.cos(angles).sum()


@pytest.mark.parametrize("n", (1, 4, 16))
def test_end_moment_gives_the_arc(n):
    """[ARC] end moment turning the tip by pi / 2; the 16-element tip lies within (theta / n)^2 / 24 of the circle."""
    m, top = _model(n)
    M = 0.5 * math.pi * EI / L
    m.add_nodal_load("LD", top, MY=M)
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    side, along = _chords(n, 0.5 * math.pi)
    assert d[0] == pytest.approx(side, rel=1e-9)
    assert L + d[2] == pytest.approx(along, rel=1e-9)
    assert d[4] == pytest.approx(0.5 * math.pi, rel=1e-9)
    assert -a.reaction("LD", "N0")[4] == pytest.approx(M, rel=1e-9)
    if n == 16:
        R = EI / M
        err = (0.5 * math.pi / n) ** 2 / 24
        assert d[0] == pytest.approx(R, rel=1.2 * err)
        assert L + d[2] == pytest.approx(R, rel=1.2 * err)
    _equilibrium(m, a, "LD", [0.0, 0.0, 0.0])


def test_end_moment_full_circle():
    """[ARC] M = 2 pi EI / L rolls the cantilever into a full circle: the tip comes back to
    the support (by symmetry also for straight chords) and turns by 2 pi."""
    m, top = _model(16, n_steps=40)
    m.add_nodal_load("LD", top, MY=2.0 * math.pi * EI / L)
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    assert abs(d[0]) < 1e-9 and d[2] == pytest.approx(-L, rel=1e-9)
    assert d[4] == pytest.approx(2.0 * math.pi, rel=1e-9)


def test_a_node_turned_by_exactly_pi_does_not_stop_the_iterations():
    """[ARC] In the full circle a node turns by exactly pi at the load factors 0.5, 0.8 and 1. The
    iterations stalled there and the steps were halved, or the case failed, depending on round-off."""
    m, top = _model(16, n_steps=40)
    m.add_nodal_load("LD", top, MY=2.0 * math.pi * EI / L)
    a = Analysis(m).run()
    assert len(a.nonlinear_steps["LD"]) == 40           # no step was halved
    _equilibrium(m, a, "LD", (0.0, 0.0, 0.0))


@pytest.mark.parametrize("small", [1e-9, 1e-7, 1e-6, 1e-5, 1e-3, 2e-3, 0.5])
def test_rotation_vector_near_zero_and_pi(small):
    """The logarithm gives back the rotation vector the matrix was made from."""
    for axis in ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.6, 0.0, -0.8), (-0.48, 0.6, 0.64)):
        for angle in (small, math.pi - small):
            v = angle * np.array(axis)
            assert np.allclose(rot_log(rot_exp(v)), v, rtol=0, atol=1e-11)


def _elastica(alpha, axial=0.0, uniform=0.0):
    """P L^2 / EI, N L^2 / EI (compression) and w L^3 / EI: deflection / L, shortening / L, rotation of the tip, base moment L / EI."""
    def tip(k0):
        s = solve_ivp(lambda s, y: [y[1], -(alpha + uniform * (1.0 - s)) * math.cos(y[0]) - axial * math.sin(y[0]),
                                    math.sin(y[0]), math.cos(y[0])],
                      [0.0, 1.0], [0.0, k0, 0.0, 0.0], rtol=1e-12, atol=1e-14)
        return s.y[:, -1]
    k0 = brentq(lambda k: tip(k)[1], 0.1, 5.0, xtol=1e-14)
    y = tip(k0)
    return y[2], 1.0 - y[3], y[0], k0


def test_elastica_reference():
    """The shooting solution reproduces Mattiasson (1981) Table 1 for P L^2 / EI = 2."""
    v, u, th, _ = _elastica(2.0)
    assert (round(v, 5), round(u, 5), round(th, 5)) == (0.49346, 0.16064, 0.78175)


LIMIT_TIP, LIMIT_UNIFORM, LIMIT_AXIAL = 0.19, 0.25, 0.2      # largest error times n^2, the same for every n
STIFF = 10.0        # m2: an area without axial strain (P / EA ~ 2e-7), as in the elastica


def _near(n, limit, got, exact):
    """All values within limit / n^2 of the exact ones."""
    assert np.abs(np.divide(got, exact) - 1.0).max() < limit / n ** 2, np.divide(got, exact) - 1.0


@pytest.mark.parametrize("n", (1, 4, 16))
def test_tip_load_gives_the_elastica(n):
    """[ELASTICA] lateral tip load P L^2 / EI = 2."""
    m, top = _model(n, A=STIFF)
    P = 2.0 * EI / L ** 2
    m.add_nodal_load("LD", top, FX=P)
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    v, u, th, k0 = _elastica(2.0)
    _near(n, LIMIT_TIP, (d[0], -d[2], d[4], -a.reaction("LD", "N0")[4]), (v * L, u * L, th, k0 * EI / L))
    _equilibrium(m, a, "LD", [P, 0.0, 0.0])


def test_member_forces_on_current_axes():
    """Statics of the displaced member: the forces act along and across its current chord, and M = P (height above the point) at both
    ends, for one element and for the first of four."""
    P = 2.0 * EI / L ** 2
    for n in (1, 4):
        m, top = _model(n, A=STIFF)
        m.add_nodal_load("LD", top, FX=P)
        a = Analysis(m).run()
        d, end = a.displacement("LD", "N1"), a.displacement("LD", top)
        chord = np.array([d[0], L / n + d[2]]) / math.hypot(d[0], L / n + d[2])
        for x, height in ((0.0, L + end[2]), (1.0, L + end[2] - (L / n + d[2]))):
            f = a.frame_forces_at("LD", "F0", x)
            assert f[0] == pytest.approx(P * chord[0], rel=1e-6)
            assert f[1] == pytest.approx(P * chord[1], rel=1e-6)
            assert f[5] == pytest.approx(P * height, rel=1e-6, abs=1e-6 * P * L)


@pytest.mark.parametrize("n", (4, 16))
def test_uniform_load_keeps_direction_and_magnitude(n):
    """[ELASTICA] horizontal cantilever, gravity load w = 2 EI / L^3 per original length."""
    m, top = _model(n, along=(1.0, 0.0, 0.0), A=STIFF)
    w = 2.0 * EI / L ** 3
    for i in range(n):
        m.add_distributed_load("LD", f"F{i}", "Gravity", w)
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    v, u, th, k0 = _elastica(0.0, uniform=2.0)
    _near(n, LIMIT_UNIFORM, (-d[2], -d[0], d[4], -a.reaction("LD", "N0")[4]), (v * L, u * L, th, k0 * EI / L))
    _equilibrium(m, a, "LD", [0.0, 0.0, -w * L])


@pytest.mark.parametrize("n", (4, 16))
def test_p_delta_case_continued_with_large_displacements(n):
    """[ELASTICA] P-Delta case PDC (axial load 0.5 Pcr: only the shortening P L / EA), then large-displacement case LDC from its end state
    with a lateral tip load."""
    m, top = _model(n, A=STIFF)
    m.add_load_case("PDC", analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("LDC", analysis="nonlinear_static", geometry="large", initial_case="PDC")
    P = 0.5 * math.pi ** 2 * EI / (4 * L ** 2)
    m.add_nodal_load("PDC", top, FZ=-P)
    m.add_nodal_load("LDC", top, FX=100.0)
    a = Analysis(m).run()
    assert a.displacement("PDC", top)[2] == pytest.approx(-P * L / (E * STIFF), rel=1e-9)
    d = a.displacement("LDC", top)
    v, u, th, k0 = _elastica(100.0 * L ** 2 / EI, axial=P * L ** 2 / EI)
    _near(n, LIMIT_AXIAL, (d[0], -d[2], d[4], -a.reaction("LDC", "N0")[4]), (v * L, u * L, th, k0 * EI / L))
    _equilibrium(m, a, "LDC", [100.0, 0.0, -P])


def test_inclined_member_in_space_gives_the_plane_result():
    """[ARC] 4 elements along an inclined axis in space, with the end moment about an inclined axis normal to it."""
    axis = np.array([1.0, 2.0, 2.0]) / 3.0
    normal = np.array([2.0, -2.0, 1.0]) / 3.0            # bending axis, normal to the member
    m, top = _model(4, along=axis, restraint=(False,) * 6)
    M = 0.5 * math.pi * EI / L
    m.add_nodal_load("LD", top, *(0.0, 0.0, 0.0), *(M * normal))
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    side, along = _chords(4, 0.5 * math.pi)
    assert d[:3] @ np.cross(normal, axis) == pytest.approx(side, rel=1e-9)
    assert d[:3] @ axis == pytest.approx(along - L, rel=1e-9)
    assert abs(d[:3] @ normal) < 1e-9
    assert d[3:] == pytest.approx(0.5 * math.pi * normal, rel=0, abs=1e-9)


def test_large_twist_is_linear_in_torque():
    """[TORSION] torque turning the free end by 2.5 rad about the member axis."""
    m, top = _model(2, along=(1.0, 0.0, 0.0), restraint=(False,) * 6, J=2 * I)
    T = 2.5 * G * 2 * I / L
    m.add_nodal_load("LD", top, MX=T)
    a = Analysis(m).run()
    d = a.displacement("LD", top)
    assert d[3] == pytest.approx(2.5, rel=1e-9)
    assert np.abs(d[[0, 1, 2, 4, 5]]).max() < 1e-9


def test_ld1_equilibrium():
    """Verification model LD1: force equilibrium in every case."""
    m = MODELS["LD1"]()
    a = Analysis(m).run()
    for case, applied in (("LD", [444.44444444444446 + 150.0, 0.0,
                                  -2.0 * EI / L ** 3 * L - 20.0 * 6.0]),
                          ("LDC", [100.0, 0.0, -0.5 * math.pi ** 2 * EI / (4 * L ** 2)]),
                          ("LIN", [20.0, 0.0, 0.0])):
        _equilibrium(m, a, case, applied)


def test_input_checks_and_json():
    with pytest.raises(ValueError, match="Large displacements needs a nonlinear static case"):
        Model().add_load_case("X", geometry="large")
    # shells, links and tension / compression limits are not supported
    m, top = _model(1)
    m.add_nodal_load("LD", top, FX=1.0)
    m.set_frame_tc_limits("F0", compression=10.0)
    with pytest.raises(ValueError, match="tension / compression limits.*F0"):
        Analysis(m).run()
    # a case without large displacements cannot continue from one with them
    m, top = _model(1)
    m.add_nodal_load("LD", top, FX=1.0)
    m.add_load_case("NEXT", analysis="nonlinear_static", initial_case="LD")
    with pytest.raises(ValueError, match="continues from the large-displacement case"):
        Analysis(m).run()
    d = MODELS["LD1"]().to_dict()
    assert Model.from_dict(d).load_cases["LD"].geometry == "large"


# ---------------------------------------------------------------- loads tiny relative to the stiffness
# Concrete beam 0.3 m x 0.5 m, 6 m long. The displacements are so small that the closed forms of linear
# Timoshenko beam theory hold (no other reference is needed): w L^4 / 8 EI + w L^2 / 2 G As at the tip of a
# cantilever, w L^4 / 384 EI + w L^2 / 8 G As in the middle of a beam fixed at both ends.

def _concrete_beam(w, angle, n, ends, offset=0.0):
    m = Model()
    m.add_material(Material("C", 3.0e7, 0.2, weight=0.0))
    s = m.add_section(Section.rectangle("R", "C", 0.5, 0.3))
    for i in range(n + 1):
        x = 6.0 * i / n
        fixed = i == 0 or (i == n and ends == 2)
        m.add_node(f"N{i}", offset + x * math.cos(angle), offset, x * math.sin(angle),
                   restraint=FIXED if fixed else (False,) * 6)
    m.add_load_case("LD", analysis="nonlinear_static", geometry="large", n_steps=2)
    # load perpendicular to the axis, in global directions
    for i in range(n):
        m.add_frame(f"F{i}", f"N{i}", f"N{i + 1}", "R")
        m.add_distributed_load("LD", f"F{i}", "X", w * math.sin(angle))
        m.add_distributed_load("LD", f"F{i}", "Z", -w * math.cos(angle))
    EI_, GA = 3.0e7 * 0.3 * 0.5 ** 3 / 12.0, 3.0e7 / 2.4 * 0.3 * 0.5 * 5.0 / 6.0
    assert s.I3 == pytest.approx(0.3 * 0.5 ** 3 / 12.0)
    if ends == 2:
        return m, f"N{n // 2}", w * 6.0 ** 4 / (384.0 * EI_) + w * 6.0 ** 2 / (8.0 * GA)
    return m, f"N{n}", w * 6.0 ** 4 / (8.0 * EI_) + w * 6.0 ** 2 / (2.0 * GA)


@pytest.mark.parametrize("angle", [0.0, 0.5, 1.2])
@pytest.mark.parametrize("ends", [1, 2])
@pytest.mark.parametrize("w, offset", [(0.1, 0.0), (0.1, 50.0), (0.01, 0.0)])
def test_tiny_loads_converge(w, offset, ends, angle):
    """Loads of 0.1 and 0.01 kN/m stopped with "no convergence": the round-off of the elongation,
    multiplied by EA / L, was larger than the convergence tolerance."""
    m, node, expected = _concrete_beam(w, angle, 4, ends, offset)
    a = Analysis(m).run()
    ux, _, uz = a.displacement("LD", node)[:3]
    assert ux * math.sin(angle) - uz * math.cos(angle) == pytest.approx(expected, rel=1e-5)
    tot = sum(a.support_reaction("LD", n)[:3] for n in m.nodes)
    applied = 6.0 * w * np.array([math.sin(angle), 0.0, -math.cos(angle)])
    assert np.allclose(tot, -applied, rtol=0, atol=1e-9 * 6.0 * w)


def test_loads_below_round_off_give_a_clear_error():
    m, _, _ = _concrete_beam(1e-9, 0.5, 4, 1)
    with pytest.raises(AnalysisError, match="too small relative to the stiffness"):
        Analysis(m).run()


def test_round_off_is_accepted_only_when_it_is_small():
    """One spring of stiffness 1 under the load 1, with a constant error in the internal force that no
    iteration can remove: accepted below 1e-6 of the load, an error above it or without an estimate."""
    def solve(noise, estimate):
        state = {"sign": 1.0}

        def assemble(U):
            state["sign"] = -state["sign"]
            return U + state["sign"] * noise, sp.identity(1, format="csr"), ()
        return solve_static(assemble, np.array([0]), np.array([], dtype=int), np.zeros(1), np.ones(1),
                            np.zeros(1), np.zeros(1), 1, 20, 1e-10, energy_tol=1e-20, roundoff=estimate)[0]

    assert solve(1e-8, lambda U: 1e-7)[0] == pytest.approx(1.0, abs=1e-7)
    with pytest.raises(NonlinearError, match="too small relative"):
        solve(1e-4, lambda U: 1e-3)
    with pytest.raises(NonlinearError, match="no convergence"):
        solve(1e-8, None)
    with pytest.raises(NonlinearError, match="no convergence"):
        solve(1e-8, lambda U: 1e-12)
