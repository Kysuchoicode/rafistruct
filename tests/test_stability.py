"""Mechanisms and equilibria above the critical load are named and not used for member checks.

References: Euler load of a cantilever pi^2 E I / (4 L^2) and the large deflections of the buckled bar ("elastica"): Timoshenko, S.P.,
Gere, J.M., "Theory of Elastic Stability", 2nd ed., McGraw-Hill 1961, sections 2.2 and 2.7 (Table 2-4: P / Pcr = 1.293 turns the tip by 80 degrees
and moves it sideways by 0.719 L). A rigid bar pinned at its base with a lateral spring k at the top buckles at k L (section 2.2).
Mechanisms are counted by statics: a portal frame with four hinges can sway.
"""
import math
import warnings

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design.ec3 import EC3

E, I, L = 2.0e8, 8.0e-5, 5.0
PCR = math.pi ** 2 * E * I / (4.0 * L ** 2)
HINGE = (False, False, False, False, True, True)
PLANE = (False, True, False, True, False, True)


def _column(P, H, geometry, n=8):
    """Cantilever along Z that stays in the plane X-Z."""
    m = Model("column", "kN-m")
    m.add_material(Material("S", E, 0.3))
    m.add_section(Section("C", "S", A=0.01, I2=I, I3=I, J=I))
    for k in range(n + 1):
        m.add_node(f"N{k}", 0, 0, L * k / n, restraint=FIXED if k == 0 else PLANE)
    for k in range(n):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", "C")
    m.add_load_case("P", analysis="nonlinear_static", geometry=geometry, max_iter=400, n_steps=20 if geometry == "large" else 1)
    m.add_nodal_load("P", f"N{n}", FX=H, FZ=-P)
    return m, f"N{n}"


def _run(m):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        a = Analysis(m).run()
    return a, [str(w.message) for w in caught]


def _balance(a, case, load):
    assert np.abs(a.base_reaction(case)[:3] + np.array(load)).max() <= 1e-9 * np.abs(load).max()


@pytest.mark.parametrize("H", [0.0, 1.0])
@pytest.mark.parametrize("ratio, stable", [(0.5, True), (0.99, True), (1.01, False), (1.2, False), (3.0, False), (12.0, False)])
def test_p_delta_above_the_euler_load(ratio, stable, H):
    m, _ = _column(ratio * PCR, H, "p_delta")
    a, texts = _run(m)
    _balance(a, "P", (H, 0.0, -ratio * PCR))
    assert ("P" not in a.unstable) == stable
    assert any("above the critical load" in t for t in texts) != stable


def test_buckled_bar_is_stable_and_the_others_are_not():
    """At 1.293 Pcr the bent bar is the stable equilibrium. Without a lateral load the calculation stays on the straight one, and
    with a very small one it can end at a bar that leans against the load."""
    m, tip = _column(1.293 * PCR, 0.01 * PCR, "large")
    a, _ = _run(m)
    assert not a.unstable
    assert a.displacement("P", tip)[0] == pytest.approx(0.719 * L, rel=0.01)
    _balance(a, "P", (0.01 * PCR, 0.0, -1.293 * PCR))
    for H in (0.0, 1e-3 * PCR):
        m, tip = _column(1.293 * PCR, H, "large", n=4)
        a, texts = _run(m)
        bent = a.displacement("P", tip)[0] > 0.7 * L
        assert bent != ("P" in a.unstable) and bent != any("above the critical load" in t for t in texts)


def _portal(hinges, geometry=None):
    """Two columns on hinges and a beam: with hinges at the beam too it can sway, and a vertical load does not move it."""
    m = Model("portal", "kN-m")
    m.add_material(Material("S", E, 0.3, fy=275e3, fu=430e3))
    m.add_section(Section.i_shape("HEB240", "S", 0.24, 0.24, 0.017, 0.010))
    for name, x, z in (("A", 0, 0), ("B", 0, 4), ("C", 6, 4), ("D", 6, 0)):
        m.add_node(name, x, 0, z, restraint=(True, True, True, True, False, True) if z == 0 else PLANE)
    m.add_frame("COL1", "A", "B", "HEB240")
    m.add_frame("COL2", "D", "C", "HEB240")
    m.add_frame("BEAM", "B", "C", "HEB240")
    if hinges:
        m.frames["BEAM"].release_i = m.frames["BEAM"].release_j = HINGE
    m.add_load_case("Q", **({} if geometry is None else {"analysis": "nonlinear_static", "geometry": geometry}))
    for n in "BC":
        m.add_nodal_load("Q", n, FZ=-100.0)
    m.add_combination("ULS", {"Q": 1.35}, basis="EN1990")
    return m


@pytest.mark.parametrize("geometry", [None, "p_delta"])
@pytest.mark.parametrize("hinges", [False, True])
def test_mechanism_that_the_load_does_not_move(hinges, geometry):
    """The equations have a solution without residual, so only the check of the stiffness shows the mechanism."""
    m = _portal(hinges, geometry)
    a, texts = _run(m)
    _balance(a, "Q", (0.0, 0.0, -200.0))
    assert ("Q" in a.unstable) == hinges and any("unstable" in t for t in texts) == hinges
    assert (a.unstable_part("ULS") is not None) == hinges
    report = check_members(a, EC3())
    for r in report.members.values():
        assert (r.status == NOT_SUPPORTED) == hinges
        assert ("Q" in r.reason) == hinges


def test_case_that_goes_on_from_an_unstable_one():
    m, tip = _column(1.2 * PCR, 1.0, "p_delta")
    m.add_load_case("NEXT", analysis="nonlinear_static", geometry="p_delta", initial_case="P")
    m.add_nodal_load("NEXT", tip, FZ=PCR)
    a, _ = _run(m)
    assert set(a.unstable) == {"P", "NEXT"}
