"""Multilinear elastic links in nonlinear static cases (ROADMAP step 9.2).

References, all independent of RafiStruct:
- CSI Analysis Reference Manual, chapter "The Link/Support Element - Basic", "Multi-Linear
  Elasticity Property": the force follows the given piecewise-linear force-deformation curve,
  for loading and unloading alike; linear load cases use the effective stiffness ke;
- statics / compatibility of springs: a node on a spring with curve f(u) under load P has
  f(u) = P, so u is read off the inverted curve; a node on a linear spring k1 in parallel with
  the curve has k1 u + f(u) = P, solved segment by segment in closed form.
Equilibrium (support forces = applied load, <= 1e-9) is checked in every model.
"""
import numpy as np
import pytest

from rafistruct import Analysis, AnalysisError, Model

U1 = (True, False, False, False, False, False)
NONE = ((),) * 6
# force-deformation points (d, f): stiff, then softer, then stiffer again; compression side too
CURVE = ((-0.03, -450.0), (-0.01, -300.0), (0.0, 0.0), (0.01, 200.0), (0.03, 300.0),
         (0.05, 500.0))


def _node_on_curve(curve=CURVE, k1=None, ke=1.0e4):
    m = Model()
    m.add_node("N", 0, 0, 0, restraint=(True, True, False, True, True, True))
    m.add_link_property("ML", U1, (ke, 0, 0, 0, 0, 0), kind="multilinear_elastic", nonlinear=U1,
                        curves=(curve,) + NONE[1:])
    m.add_link("S", "N", None, "ML")
    if k1:
        m.add_link_property("LIN", U1, (k1, 0, 0, 0, 0, 0))
        m.add_link("K", "N", None, "LIN")
    return m


def _invert(curve, P):
    """u with f(u) = P on a monotonic piecewise-linear curve (hand inversion of the points)."""
    D = [p[0] for p in curve]
    F = [p[1] for p in curve]
    for a in range(len(D) - 1):
        if F[a] <= P <= F[a + 1]:
            return D[a] + (P - F[a]) * (D[a + 1] - D[a]) / (F[a + 1] - F[a])
    raise ValueError("outside the curve")


@pytest.mark.parametrize("P", [50.0, 200.0, 250.0, 420.0, -150.0, -380.0])
def test_node_on_multilinear_spring_follows_the_curve(P):
    """One-joint link (axis 1 = +Z) under FZ = P: link force P, deformation from the curve."""
    m = _node_on_curve()
    m.add_load_case("P", analysis="nonlinear_static", n_steps=4)
    m.add_nodal_load("P", "N", FZ=P)
    an = Analysis(m).run()
    u = _invert(CURVE, P)
    assert an.displacement("P", "N")[2] == pytest.approx(u, rel=1e-10, abs=1e-14)
    assert an.link_forces("P", "S")[0] == pytest.approx(P, rel=1e-10)
    assert an.support_reaction("P", "N")[2] == pytest.approx(-P, rel=1e-10)


def test_unloading_follows_the_same_curve():
    """Elastic: loading to 420 (third segment) then a continued case removing 300 ends at the
    deformation of 120 on the curve (no residual deformation)."""
    m = _node_on_curve()
    m.add_load_case("UP", analysis="nonlinear_static")
    m.add_load_case("DOWN", analysis="nonlinear_static", initial_case="UP")
    m.add_nodal_load("UP", "N", FZ=420.0)
    m.add_nodal_load("DOWN", "N", FZ=-300.0)
    an = Analysis(m).run()
    assert an.displacement("UP", "N")[2] == pytest.approx(_invert(CURVE, 420.0), rel=1e-10)
    assert an.displacement("DOWN", "N")[2] == pytest.approx(_invert(CURVE, 120.0), rel=1e-10)
    assert an.support_reaction("DOWN", "N")[2] == pytest.approx(-120.0, rel=1e-10)


def test_parallel_linear_spring_closed_form():
    """k1 u + f(u) = P. With k1 = 5000, P = 400: on segment (0.01, 200)-(0.03, 300) the slope is
    5000, so 5000 u + 200 + 5000 (u - 0.01) = 400 -> u = 0.025 (inside the segment)."""
    m = _node_on_curve(k1=5000.0)
    m.add_load_case("P", analysis="nonlinear_static")
    m.add_nodal_load("P", "N", FZ=400.0)
    an = Analysis(m).run()
    assert an.displacement("P", "N")[2] == pytest.approx(0.025, rel=1e-10)
    assert an.link_forces("P", "S")[0] == pytest.approx(275.0, rel=1e-10)
    assert an.link_forces("P", "K")[0] == pytest.approx(125.0, rel=1e-10)
    assert an.support_reaction("P", "N")[2] == pytest.approx(-400.0, rel=1e-10)


def test_linear_case_uses_effective_stiffness():
    m = _node_on_curve(ke=2.0e4)
    m.add_load_case("L")
    m.add_nodal_load("L", "N", FZ=420.0)
    an = Analysis(m).run()
    assert an.displacement("L", "N")[2] == pytest.approx(420.0 / 2.0e4, rel=1e-12)


def test_softening_curve_past_the_peak_fails_with_a_clear_error():
    """Curve rising to 300 then falling: a load of 250 is carried on the rising branch (closed
    form 0.0125); a load of 350 exceeds the peak and cannot be carried in load control."""
    soft = ((-0.02, -300.0), (0.0, 0.0), (0.01, 200.0), (0.03, 300.0), (0.06, 100.0))
    m = _node_on_curve(soft)
    m.add_load_case("OK", analysis="nonlinear_static")
    m.add_nodal_load("OK", "N", FZ=250.0)
    an = Analysis(m).run()
    assert an.displacement("OK", "N")[2] == pytest.approx(0.02, rel=1e-10)
    m.add_load_case("BAD", analysis="nonlinear_static")
    m.add_nodal_load("BAD", "N", FZ=350.0)
    with pytest.raises(AnalysisError, match="Nonlinear case 'BAD'"):
        Analysis(m).run()


def test_two_links_sharing_a_rigid_bar():
    """Stiff bar on two different multilinear supports 4 m apart, load P at the middle: by
    statics (simply supported bar) each support carries P/2 = 210, so each deforms by its own
    curve. E = 1e9 keeps the bar stiff without round-off from huge stiffness x displacement."""
    from rafistruct import Material, Section
    m = Model()
    m.add_material(Material("R", 1.0e9, 0.3))
    m.add_section(Section("R", "R", A=1.0, I2=1.0, I3=1.0, J=1.0))
    m.add_node("L", 0, 0, 0, restraint=(True, True, False, True, False, True))
    m.add_node("C", 2, 0, 0, restraint=(False, True, False, True, False, True))
    m.add_node("R", 4, 0, 0, restraint=(False, True, False, True, False, True))
    m.add_frame("B1", "L", "C", "R")
    m.add_frame("B2", "C", "R", "R")
    other = ((-0.02, -400.0), (0.0, 0.0), (0.02, 150.0), (0.04, 300.0))
    for name, c in (("A", CURVE), ("B", other)):
        m.add_link_property(name, U1, (1e4, 0, 0, 0, 0, 0), kind="multilinear_elastic",
                            nonlinear=U1, curves=(c,) + NONE[1:])
    m.add_link("SL", "L", None, "A")
    m.add_link("SR", "R", None, "B")
    m.add_load_case("P", analysis="nonlinear_static")
    m.add_nodal_load("P", "C", FZ=-420.0)
    an = Analysis(m).run()
    assert an.link_forces("P", "SL")[0] == pytest.approx(-210.0, rel=1e-9)
    assert an.link_forces("P", "SR")[0] == pytest.approx(-210.0, rel=1e-9)
    mirror = lambda c: tuple(sorted((-d, -f) for d, f in c))  # noqa: E731
    assert an.displacement("P", "L")[2] == pytest.approx(-_invert(mirror(CURVE), 210.0), rel=1e-9)
    assert an.displacement("P", "R")[2] == pytest.approx(-_invert(mirror(other), 210.0), rel=1e-9)
    tot = sum(an.support_reaction("P", n)[2] for n in m.nodes)
    assert tot == pytest.approx(420.0, rel=1e-9)


def test_multilinear_input_errors_and_json(tmp_path):
    m = Model()
    m.add_node("N", 0, 0, 0)
    for curve, msg in ((((0.0, 0.0),), "at least 2"),
                       (((0.0, 0.0), (0.0, 1.0)), "strictly increasing"),
                       (((0.01, 1.0), (0.02, 2.0)), "origin"),
                       (((0.0, 0.0), (float("nan"), 1.0)), "non-finite")):
        with pytest.raises(ValueError, match=msg):
            m.add_link_property("X", U1, (1,) * 6, kind="multilinear_elastic", nonlinear=U1,
                                curves=(curve,) + NONE[1:])
    with pytest.raises(ValueError, match="only used"):
        m.add_link_property("X", U1, (1,) * 6, curves=(CURVE,) + NONE[1:])
    m.add_link_property("ML", U1, (1e4, 0, 0, 0, 0, 0), kind="multilinear_elastic",
                        nonlinear=U1, curves=(CURVE,) + NONE[1:])
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert m2.to_dict() == m.to_dict()
    assert m2.link_properties["ML"].curves[0] == CURVE
    d = m.to_dict()
    d["link_properties"][0]["kind"] = "linear"
    for key in ("nonlinear", "k", "dis", "curves"):
        d["link_properties"][0].pop(key)
    assert Model.from_dict(d).link_properties["ML"].curves == NONE    # older file


def _on_curve(curve, d):
    D = [p[0] for p in curve]
    F = [p[1] for p in curve]
    assert D[0] <= d <= D[-1], "deformation outside the curve"
    return float(np.interp(d, D, F))


def test_nl2_verification_model_equilibrium_and_curves():
    """Model NL2 of verification/models.py: equilibrium of every case, and every
    multilinear link force lies on its curve at its own deformation (inside the points)."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                    "verification"))
    from models import MODELS
    m = MODELS["NL2"]()
    an = Analysis(m).run()
    w = 90.0 * 6.0 + sum(m.sections[f.section].A * 78.5 * an.elements[n].L
                         for n, f in m.frames.items())
    for c, fx, fz in (("DEAD", 0.0, w), ("LAT", -180.0, w), ("LIN", -10.0, 0.0)):
        tot = sum(an.support_reaction(c, n)[:3] for n in m.nodes)
        assert tot[0] == pytest.approx(fx, abs=1e-9 * w)
        assert tot[2] == pytest.approx(fz, abs=1e-9 * w)
    p = m.link_properties["BASE"]
    for c in ("DEAD", "LAT"):
        for name in ("SA", "SB"):
            d, f = an.link_deformations(c, name), an.link_forces(c, name)
            for i in (0, 5):
                assert f[i] == pytest.approx(_on_curve(p.curves[i], d[i]), rel=1e-9, abs=1e-9)
            assert f[1] == pytest.approx(2.0e5 * d[1], rel=1e-9, abs=1e-9)
    # the lateral case moves both bases onto later segments of the rotational curve
    assert abs(an.link_deformations("LAT", "SB")[5]) > 0.004
