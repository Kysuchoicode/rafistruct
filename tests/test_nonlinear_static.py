"""Static nonlinear load cases with gap and hook links (ROADMAP step 9.1).

References, all independent of RafiStruct:
- OpenSees results of models M1-M3 and SP4 (verification/reference/opensees): a model without
  nonlinear elements analysed as nonlinear static cases must give the linear results of OpenSees;
- gap / hook laws of the CSI Analysis Reference Manual, chapter "The Link/Support Element -
  Basic" (gap: f = k (d + open) if d + open < 0; hook: f = k (d - open) if d - open > 0);
- Euler-Bernoulli beam theory: simply supported beam, uniform load w, midspan deflection
  5 w L^4 / (384 E I); midspan point load R: R L^3 / (48 E I) (Timoshenko & Gere, "Mechanics of
  Materials", or any strength of materials text). A midspan gap support with opening g and
  stiffness k takes R = (5wL^4/(384EI) - g) / (L^3/(48EI) + 1/k) once it closes (compatibility);
- statics of a rigid bar on two compression-only supports (uplift of one support).
Equilibrium (support forces = applied load, <= 1e-9) is checked in every model.
"""
import os
import sys

import pytest

from rafistruct import FIXED, Analysis, AnalysisError, Material, Model, Section

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "verification"))

import opensees_benchmark as bench  # noqa: E402
from models import MODELS  # noqa: E402

U1 = (True, False, False, False, False, False)


def _total_support(model, an, case):
    return sum(an.support_reaction(case, n)[:3] for n in model.nodes)


def _beam_on_mid_gap(g, k, E=2.0e8, I=8.0e-5, L=8.0):
    m = Model()
    m.add_material(Material("S", E, 0.3))
    m.add_section(Section("B", "S", A=0.01, I2=1e-5, I3=I, J=1e-5))   # no shear deformation
    plane = (False, True, False, True, False, True)
    m.add_node("A", 0, 0, 0, restraint=(True, True, True, True, False, True))
    m.add_node("M", L / 2, 0, 0, restraint=plane)
    m.add_node("B", L, 0, 0, restraint=(False, True, True, True, False, True))
    m.add_node("G", L / 2, 0, -1.0, restraint=FIXED)
    m.add_frame("F1", "A", "M", "B")
    m.add_frame("F2", "M", "B", "B")
    # gap link from the ground node G up to the beam: axis 1 = +Z, compression when M goes down
    m.add_link_property("GAP", U1, (k, 0, 0, 0, 0, 0), kind="gap", nonlinear=U1,
                        k=(k, 0, 0, 0, 0, 0), dis=(g, 0, 0, 0, 0, 0))
    m.add_link("K", "G", "M", "GAP")
    return m


@pytest.mark.parametrize("name", ["X-M1", "X-M2", "X-M3", "X-SP4"])
def test_linear_model_as_nonlinear_cases_matches_opensees(name):
    def change(m):
        assert m.load_cases
        for lc in m.load_cases.values():
            lc.analysis = "nonlinear_static"
    found = bench.compare(name, change)
    assert found and all(d <= bench.LIMIT for d, _, _ in found.values()), found


@pytest.mark.parametrize("g", [0.0, 0.004, 0.02, 0.05])
def test_beam_with_midspan_gap_support(g):
    E, I, L, k, w = 2.0e8, 8.0e-5, 8.0, 5.0e4, 20.0
    m = _beam_on_mid_gap(g, k, E, I, L)
    m.add_load_case("W", analysis="nonlinear_static")
    for f in ("F1", "F2"):
        m.add_distributed_load("W", f, "Gravity", w)
    an = Analysis(m).run()
    d_free = 5 * w * L ** 4 / (384 * E * I)
    R = max(0.0, (d_free - g) / (L ** 3 / (48 * E * I) + 1 / k))
    assert -an.link_forces("W", "K")[0] == pytest.approx(R, rel=1e-9, abs=1e-9)
    assert -an.displacement("W", "M")[2] == pytest.approx(d_free - R * L ** 3 / (48 * E * I),
                                                          rel=1e-9)
    tot = _total_support(m, an, "W")
    assert tot[2] == pytest.approx(w * L, rel=1e-9)
    # the same beam in a linear case uses the effective stiffness ke for the gap DOF
    m.add_load_case("WL")
    for f in ("F1", "F2"):
        m.add_distributed_load("WL", f, "Gravity", w)
    an = Analysis(m).run()
    R_lin = d_free / (L ** 3 / (48 * E * I) + 1 / k)
    assert -an.link_forces("WL", "K")[0] == pytest.approx(R_lin, rel=1e-9)


def test_initial_case_continues_the_state():
    """Load in two nonlinear cases, the second starting from the first: same as the total load
    in one case (the closed form above for the total load)."""
    E, I, L, k, g = 2.0e8, 8.0e-5, 8.0, 5.0e4, 0.01
    m = _beam_on_mid_gap(g, k, E, I, L)
    m.add_load_case("W1", analysis="nonlinear_static")
    m.add_load_case("W2", analysis="nonlinear_static", initial_case="W1")
    for f in ("F1", "F2"):
        # W1 alone: 5 w L^4 / (384 E I) = 6.7 mm < g = 10 mm, the gap stays open
        m.add_distributed_load("W1", f, "Gravity", 2.0)
        m.add_distributed_load("W2", f, "Gravity", 18.0)
    an = Analysis(m).run()
    assert an.link_forces("W1", "K")[0] == 0.0
    d_free = 5 * 20.0 * L ** 4 / (384 * E * I)
    R = (d_free - g) / (L ** 3 / (48 * E * I) + 1 / k)
    assert -an.link_forces("W2", "K")[0] == pytest.approx(R, rel=1e-9)
    # frame forces include the loads of the initial case: midspan moment of the total
    M_mid = 20.0 * L ** 2 / 8 - R * L / 4
    assert an.frame_forces_at("W2", "F1", 1.0)[5] == pytest.approx(M_mid, rel=1e-9)
    assert _total_support(m, an, "W2")[2] == pytest.approx(20.0 * L, rel=1e-9)
    assert len(an.nonlinear_steps["W2"]) == m.load_cases["W2"].n_steps


def _bar_on_gaps(MY, k=1.0e5, P=50.0, a=4.0):
    m = Model()
    m.add_material(Material("R", 1.0e12, 0.3))
    m.add_section(Section("R", "R", A=1.0, I2=1.0, I3=1.0, J=1.0))
    m.add_node("L", 0, 0, 0, restraint=(True, True, False, True, False, True))
    m.add_node("R", a, 0, 0, restraint=(False, True, False, True, False, True))
    m.add_node("C", a / 2, 0, 0, restraint=(False, True, False, True, False, True))
    m.add_frame("B1", "L", "C", "R")
    m.add_frame("B2", "C", "R", "R")
    m.add_link_property("SUP", U1, (k, 0, 0, 0, 0, 0), kind="gap", nonlinear=U1,
                        k=(k, 0, 0, 0, 0, 0))
    m.add_link("SL", "L", None, "SUP")
    m.add_link("SR", "R", None, "SUP")
    m.add_load_case("C", analysis="nonlinear_static")
    m.add_nodal_load("C", "C", FZ=-P, MY=MY)
    return m


def test_rigid_bar_on_gap_supports():
    """Stiff bar on two one-joint gap supports a = 4 m apart, load P = 50 at the middle and a
    moment MY. Statics (upward support forces F_L, F_R; moment about the middle):
    F_L + F_R = P, F_L a/2 - F_R a/2 + MY = 0. MY = 40: F_L = 15, F_R = 35 (both supports in
    compression). MY = 150: F_L would be -12.5 (tension), the gap opens and one support cannot
    hold the bar: the analysis must stop with an error naming the case."""
    m = _bar_on_gaps(40.0)
    an = Analysis(m).run()
    # one-joint link: axis 1 = +Z, compression gives a negative link force and an upward
    # force -P on the joint
    assert -an.link_forces("C", "SL")[0] == pytest.approx(15.0, rel=1e-9)
    assert -an.link_forces("C", "SR")[0] == pytest.approx(35.0, rel=1e-9)
    assert _total_support(m, an, "C")[2] == pytest.approx(50.0, rel=1e-9)
    with pytest.raises(AnalysisError, match="Nonlinear case 'C'"):
        Analysis(_bar_on_gaps(150.0)).run()


def test_hook_with_slack_and_parallel_spring():
    """Node held by a linear spring k1 and a hook (tension only, slack s, stiffness k2):
    u = P/k1 while u < s, then u = (P + k2 s) / (k1 + k2)."""
    k1, k2, s = 1.0e3, 9.0e3, 0.02
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=(True, True, False, True, True, True))
    m.add_link_property("LIN", U1, (k1, 0, 0, 0, 0, 0))
    m.add_link_property("HOOK", U1, (0, 0, 0, 0, 0, 0), kind="hook", nonlinear=U1,
                        k=(k2, 0, 0, 0, 0, 0), dis=(s, 0, 0, 0, 0, 0))
    m.add_link("S", "N", None, "LIN")
    m.add_link("H", "N", None, "HOOK")
    for P in (10.0, 100.0, -60.0):
        m.add_load_case(f"P{P:g}", analysis="nonlinear_static")
        m.add_nodal_load(f"P{P:g}", "N", FZ=P)
    an = Analysis(m).run()
    assert an.displacement("P10", "N")[2] == pytest.approx(10.0 / k1, rel=1e-12)
    assert an.link_forces("P10", "H")[0] == 0.0
    u = (100.0 + k2 * s) / (k1 + k2)
    assert an.displacement("P100", "N")[2] == pytest.approx(u, rel=1e-12)
    assert an.link_forces("P100", "H")[0] == pytest.approx(k2 * (u - s), rel=1e-12)
    assert an.displacement("P-60", "N")[2] == pytest.approx(-60.0 / k1, rel=1e-12)
    for c in ("P10", "P100", "P-60"):
        assert an.support_reaction(c, "N")[2] == pytest.approx(-float(c[1:]), rel=1e-12)


def test_combination_of_nonlinear_cases_adds_results():
    """A linear combination of nonlinear cases adds their results (it does not
    re-solve): link forces of the combination = sum of the case link forces."""
    k1, k2, s = 1.0e3, 9.0e3, 0.02
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=(True, True, False, True, True, True))
    m.add_link_property("LIN", U1, (k1, 0, 0, 0, 0, 0))
    m.add_link_property("HOOK", U1, (0,) * 6, kind="hook", nonlinear=U1,
                        k=(k2, 0, 0, 0, 0, 0), dis=(s, 0, 0, 0, 0, 0))
    m.add_link("S", "N", None, "LIN")
    m.add_link("H", "N", None, "HOOK")
    m.add_load_case("A", analysis="nonlinear_static")
    m.add_load_case("B", analysis="nonlinear_static")
    m.add_nodal_load("A", "N", FZ=100.0)
    m.add_nodal_load("B", "N", FZ=-60.0)
    m.add_combination("AB", {"A": 1.0, "B": 1.0})
    an = Analysis(m).run()
    assert an.link_forces("AB", "H")[0] == pytest.approx(
        an.link_forces("A", "H")[0] + an.link_forces("B", "H")[0], rel=1e-12)
    assert an.support_reaction("AB", "N")[2] == pytest.approx(-40.0, rel=1e-12)


def test_gap_only_support_in_linear_case_with_zero_ke_is_unstable_but_nonlinear_runs():
    """A gap with ke = 0 carries nothing in a linear case (ke is used there): the model is
    unstable for linear cases, but a model with only nonlinear cases still runs."""
    k = 1.0e4
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=(True, True, False, True, True, True))
    m.add_link_property("GAP", U1, (0,) * 6, kind="gap", nonlinear=U1, k=(k, 0, 0, 0, 0, 0))
    m.add_link("G", "N", None, "GAP")
    m.add_load_case("NL", analysis="nonlinear_static")
    m.add_nodal_load("NL", "N", FZ=-10.0)
    an = Analysis(m).run()
    assert an.displacement("NL", "N")[2] == pytest.approx(-10.0 / k, rel=1e-12)
    m.add_load_case("LIN")
    m.add_nodal_load("LIN", "N", FZ=-10.0)
    with pytest.raises(AnalysisError, match="unstable"):
        Analysis(m).run()


def test_nonlinear_case_input_errors_and_json(tmp_path):
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=FIXED)
    with pytest.raises(ValueError, match="analysis"):
        m.add_load_case("X", analysis="dynamic")
    with pytest.raises(ValueError, match="initial case"):
        m.add_load_case("X", initial_case="A")
    with pytest.raises(ValueError, match="tol"):
        m.add_load_case("X", analysis="nonlinear_static", tol=0.0)
    with pytest.raises(ValueError, match="linear link"):
        m.add_link_property("P", U1, (1,) * 6, nonlinear=U1)
    with pytest.raises(ValueError, match="not active"):
        m.add_link_property("P", U1, (1,) * 6, kind="gap",
                            nonlinear=(False, True, False, False, False, False))
    with pytest.raises(ValueError, match="dis"):
        m.add_link_property("P", U1, (1,) * 6, kind="hook", nonlinear=U1, dis=(-1, 0, 0, 0, 0, 0))
    m.add_load_case("LIN")
    m.add_load_case("B", analysis="nonlinear_static", initial_case="LIN")
    with pytest.raises(ValueError, match="not a nonlinear"):
        Analysis(m).run()
    m.load_cases["B"].initial_case = "C"
    m.add_load_case("C", analysis="nonlinear_static", initial_case="B")
    with pytest.raises(ValueError, match="circular"):
        Analysis(m).run()
    m.add_link_property("G", U1, (1,) * 6, kind="gap", nonlinear=U1, k=(5, 0, 0, 0, 0, 0),
                        dis=(0.1, 0, 0, 0, 0, 0))
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert m2.to_dict() == m.to_dict()
    assert m2.load_cases["C"].analysis == "nonlinear_static"
    d = m.to_dict()
    for lc in d["load_cases"]:
        for key in ("analysis", "initial_case", "n_steps", "max_iter", "tol"):
            lc.pop(key)
    for lp in d["link_properties"]:
        for key in ("nonlinear", "k", "dis"):
            lp.pop(key)
    old = Model.from_dict(d)                     # file from an older version
    assert all(lc.analysis == "linear" for lc in old.load_cases.values())


def test_nl1_verification_model_equilibrium_and_link_laws():
    """Model NL1 of verification/models.py: equilibrium of every case, and every
    gap / hook force obeys its law (CSI Analysis Reference Manual) for its own deformation.
    Under LAT the base gap of column B opens (zero force, upward deformation) and the hook is taut."""
    m = MODELS["NL1"]()
    an = Analysis(m).run()
    for c in ("DEAD", "LAT", "LIN", "C1"):
        tot = _total_support(m, an, c)
        assert abs(tot[1]) <= 1e-9
    w = 10.0 * 6.0 + sum(an.model.sections[f.section].A * 78.5 * an.elements[n].L
                         for n, f in m.frames.items())
    for c, fx in (("DEAD", 0.0), ("LAT", 90.0), ("LIN", -10.0)):
        tot = _total_support(m, an, c)
        assert tot[0] == pytest.approx(fx, abs=1e-9 * w)
        assert tot[2] == pytest.approx(w if c != "LIN" else 0.0, abs=1e-9 * w)
    for c in ("DEAD", "LAT"):
        for name in ("SA", "SB"):
            d, f = an.link_deformations(c, name)[0], an.link_forces(c, name)[0]
            assert f == pytest.approx(5.0e5 * d if d < 0 else 0.0, rel=1e-9, abs=1e-9)
        d, f = an.link_deformations(c, "BR")[0], an.link_forces(c, "BR")[0]
        assert f == pytest.approx(3.0e4 * (d - 0.001) if d > 0.001 else 0.0, rel=1e-9, abs=1e-9)
    assert an.link_forces("LAT", "SB")[0] == 0.0 and an.link_deformations("LAT", "SB")[0] > 0
    assert an.link_forces("LAT", "BR")[0] > 0
