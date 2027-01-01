"""Frame tension / compression limits (ROADMAP step 9.2b).

References, all independent of RafiStruct:
- statics of two collinear bars in series between fixed supports with a load at the common
  joint: the bars share the load in proportion to their stiffness, N1 - N2 = P, until one bar
  reaches its limit; then that bar keeps the limit force plus r k (beyond-limit deformation),
  r = 1e-6 (analysis.TC_RESIDUAL);
- elasticity: unloading follows the loading curve (no residual displacement); linear cases
  ignore the limits;
- method of joints for a pin-jointed square panel with one tension-only diagonal (the
  compression diagonal is inactive): diagonal N = F / cos(theta), top chord -F, column -F tan.
Equilibrium (support forces = applied load, <= 1e-9) is checked in every model.
"""
import math
import os
import sys

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "verification"))

from models import MODELS  # noqa: E402

R = 1e-6                      # stiffness left past a limit, fraction of EA/L
E, A, L = 2.0e8, 0.001, 2.0   # k = EA/L = 1e5
K = E * A / L


def _series(limit_c=None, limit_t=None):
    m = Model()
    m.add_material(Material("M", E, 0.3))
    m.add_section(Section("BAR", "M", A=A, I2=1.0, I3=1.0, J=1.0))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, True, True))
    m.add_node("C", 2 * L, 0, 0, restraint=FIXED)
    m.add_frame("AB", "A", "B", "BAR")
    m.add_frame("BC", "B", "C", "BAR")
    m.set_frame_tc_limits("BC", limit_c, limit_t)
    return m


def _check_equilibrium(m, a, case, applied):
    tot = sum(a.support_reaction(case, n)[:3] for n in m.nodes)
    assert np.allclose(tot, -np.asarray(applied, float), rtol=0,
                       atol=1e-9 * max(1.0, np.abs(applied).max()))


@pytest.mark.parametrize("P", [5.0, 19.0, 30.0, 80.0])
def test_series_bars_compression_limit(P):
    """Load P at B compresses BC; BC limited to 10 in compression. Below 2 x 10 the bars share
    P equally; above, N_BC = -10 - r (k u - 10), N_AB = k u, N_AB - N_BC = P, so
    u = (P - 10 + r 10) / (k (1 + r))."""
    lc = 10.0
    m = _series(limit_c=lc)
    m.add_load_case("NL", analysis="nonlinear_static")
    m.add_nodal_load("NL", "B", FX=P)
    a = Analysis(m).run()
    u = P / (2 * K) if P <= 2 * lc else (P - lc + R * lc) / (K * (1 + R))
    n_bc = -K * u if P <= 2 * lc else -lc - R * (K * u - lc)
    assert a.displacement("NL", "B")[0] == pytest.approx(u, rel=1e-12)
    assert a.frame_forces_at("NL", "AB", 0.5)[0] == pytest.approx(K * u, rel=1e-12)
    assert a.frame_forces_at("NL", "BC", 0.5)[0] == pytest.approx(n_bc, rel=1e-12)
    _check_equilibrium(m, a, "NL", [P, 0, 0])


def test_series_bars_tension_limit_and_both_limits():
    """Load -P at B stretches BC beyond its tension limit 8: N_BC = 8 + r (k u' - 8) with
    u' = -u the elongation of BC; the compression limit (5) is not reached by AB, which has
    none."""
    m = _series(limit_c=5.0, limit_t=8.0)
    m.add_load_case("NL", analysis="nonlinear_static")
    m.add_nodal_load("NL", "B", FX=-30.0)
    a = Analysis(m).run()
    lt = 8.0
    up = (30.0 - lt + R * lt) / (K * (1 + R))       # elongation of BC = shortening of AB
    assert a.displacement("NL", "B")[0] == pytest.approx(-up, rel=1e-12)
    assert a.frame_forces_at("NL", "BC", 0.0)[0] == pytest.approx(lt + R * (K * up - lt),
                                                                  rel=1e-12)
    assert a.frame_forces_at("NL", "AB", 1.0)[0] == pytest.approx(-K * up, rel=1e-12)
    _check_equilibrium(m, a, "NL", [-30.0, 0, 0])


def test_unloading_follows_the_loading_curve_and_linear_cases_ignore_limits():
    """TC1 (+30) then TC2 starting from TC1 (-30) returns to zero force and zero
    displacement (nonlinear elastic). A linear case shares the load equally (limits unused)."""
    m = _series(limit_c=10.0)
    m.add_load_case("TC1", analysis="nonlinear_static")
    m.add_nodal_load("TC1", "B", FX=30.0)
    m.add_load_case("TC2", analysis="nonlinear_static", initial_case="TC1")
    m.add_nodal_load("TC2", "B", FX=-30.0)
    m.add_load_case("LIN")
    m.add_nodal_load("LIN", "B", FX=30.0)
    a = Analysis(m).run()
    assert abs(a.displacement("TC2", "B")[0]) <= 1e-15
    assert abs(a.frame_forces_at("TC2", "BC", 0.0)[0]) <= 1e-9
    assert a.frame_forces_at("LIN", "BC", 0.0)[0] == pytest.approx(-15.0, rel=1e-12)
    assert a.frame_forces_at("LIN", "AB", 0.0)[0] == pytest.approx(15.0, rel=1e-12)
    _check_equilibrium(m, a, "TC2", [0, 0, 0])
    _check_equilibrium(m, a, "LIN", [30.0, 0, 0])


@pytest.mark.parametrize("F", [25.0, -25.0])
def test_pin_jointed_panel_with_tension_only_diagonals(F):
    """Square panel 4 m x 3 m, supports A, B, pin-jointed members, both diagonals
    tension-only (compression limit 0). Under F at C the diagonal in compression carries only
    r k e (tiny); the tension diagonal, the top chord and the columns follow the method of
    joints for the panel without the inactive diagonal (statically determinate): diagonal
    N = |F| / cos(theta), top chord N = -F, column at the loaded diagonal end N = -|F| tan."""
    Lx, H = 4.0, 3.0
    m = Model()
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section("BIG", "S", A=0.01, I2=1e-4, I3=1e-4, J=1e-4))
    m.add_section(Section("ROD", "S", A=5e-4, I2=1e-8, I3=1e-8, J=1e-8))
    # supports fixed: every member end is pinned, so they act as pins (and the support
    # rotations, connected to no bending stiffness, stay defined)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", Lx, 0, 0, restraint=FIXED)
    top = (False, True, False, True, True, True)     # node rotation restrained (all pins)
    m.add_node("C", 0, 0, H, restraint=top)
    m.add_node("D", Lx, 0, H, restraint=top)
    pin = (False, False, False, False, True, True)
    for name, i, j, s in (("AC", "A", "C", "BIG"), ("BD", "B", "D", "BIG"),
                          ("CD", "C", "D", "BIG"), ("AD", "A", "D", "ROD"),
                          ("BC", "B", "C", "ROD")):
        m.add_frame(name, i, j, s, release_i=pin, release_j=(False, False, False, True, True,
                                                              True))
    m.set_frame_tc_limits("AD", compression=0.0)
    m.set_frame_tc_limits("BC", compression=0.0)
    m.add_load_case("NL", analysis="nonlinear_static")
    m.add_nodal_load("NL", "C", FX=F)
    a = Analysis(m).run()
    cos, tan = Lx / math.hypot(Lx, H), H / Lx
    act, idle = ("AD", "BC") if F > 0 else ("BC", "AD")
    n = lambda fr: a.frame_forces_at("NL", fr, 0.5)[0]   # noqa: E731
    # the inactive diagonal's r k e changes the other forces by O(r): relative 1e-5 covers it
    assert n(act) == pytest.approx(abs(F) / cos, rel=1e-5)
    assert abs(n(idle)) <= 1e-5 * abs(F)
    assert n("CD") == pytest.approx(-F if F > 0 else 0.0, rel=1e-5, abs=1e-5 * abs(F))
    col = "BD" if F > 0 else "AC"
    assert n(col) == pytest.approx(-abs(F) * tan, rel=1e-5)
    _check_equilibrium(m, a, "NL", [F, 0, 0])


def test_tc1_equilibrium_and_limits_respected():
    """Verification model TC1: in every nonlinear case each limited brace stays within its
    limits (plus the r k e allowance) and the supports carry the applied load (<= 1e-9)."""
    m = MODELS["TC1"]()
    a = Analysis(m).run()
    applied = {"DEAD": [0, 0, -(20.0 + 15.0) * 6.0], "LAT": [120.0, 0, -210.0],
               "BACK": [0, 0, -210.0], "LIN": [10.0, 0, 0]}
    for case, load in applied.items():
        _check_equilibrium(m, a, case, load)
    for case in ("DEAD", "LAT", "BACK"):
        for br in ("BR1", "BR2", "BR3", "BR4"):
            f = m.frames[br]
            N = a.frame_forces_at(case, br, 0.0)[0]
            assert N >= -f.limit_compression - 1e-3
            if f.limit_tension is not None:
                assert N <= f.limit_tension + 1e-3
    # LAT really uses the limits: BR2 (tension-only) idle, BR4 at its compression limit
    assert abs(a.frame_forces_at("LAT", "BR2", 0.0)[0]) < 1e-3
    assert a.frame_forces_at("LAT", "BR4", 0.0)[0] == pytest.approx(-40.0, abs=1e-3)


def test_input_checks_json_and_unsupported_axial_loads():
    m = _series(limit_c=10.0)
    with pytest.raises(ValueError, match="BC"):
        m.set_frame_tc_limits("BC", compression=-1.0)
    with pytest.raises(KeyError):
        m.set_frame_tc_limits("XX", compression=1.0)
    d = m.to_dict()
    m2 = Model.from_dict(d)
    assert (m2.frames["BC"].limit_compression, m2.frames["BC"].limit_tension) == (10.0, None)
    for f in d["frames"]:                    # a file from an older version has no limit keys
        f.pop("limit_compression"); f.pop("limit_tension")
    m3 = Model.from_dict(d)
    assert m3.frames["BC"].limit_compression is None
    # a load along the axis of a limited member: the axial force would vary, not supported
    m.add_load_case("NL", analysis="nonlinear_static")
    m.add_distributed_load("NL", "BC", "1", 2.0)
    with pytest.raises(ValueError, match="BC"):
        Analysis(m).run()
