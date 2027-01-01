"""P-Delta in nonlinear static cases (ROADMAP step 9.3a).

References, all independent of RafiStruct:
- [TG] S.P. Timoshenko, J.M. Gere, "Theory of Elastic Stability", 2nd ed., McGraw-Hill 1961:
  - section 1.11 / problem: cantilever with axial compression P and lateral force H at the top,
    k = sqrt(P / EI): tip deflection H (tan kL - kL) / (P k), base moment H tan(kL) / k;
    with axial tension the hyperbolic counterparts H (kL - tanh kL) / (P k), H tanh(kL) / k;
  - section 1.10: simply supported beam-column with uniform lateral load w and axial
    compression P, u = kL / 2: midspan deflection 5 w L^4 / (384 EI) * 12 (2 sec u - 2 - u^2)
    / (5 u^4).
  - section 2.17: the same with shear deformation, where the shear force on the section of a bent bar includes P times the slope.
- [P] J.S. Przemieniecki, "Theory of Matrix Structural Analysis", McGraw-Hill 1968, sections 5.6 and 15.2: elastic and geometric
  stiffness of one beam element without shear deformation.
Model PD1 of verification/models.py is compared with OpenSees in test_vs_opensees.py.
Equilibrium (support forces = applied load, <= 1e-9) is checked in every model; it
holds in the undeformed geometry (the base shear equals H).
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

E, I, L = 2.0e8, 1.0e-5, 3.0
PCR = math.pi ** 2 * E * I / (4 * L ** 2)
PLANE = (False, True, False, True, False, True)


def _cantilever(n, P, H=1.0, As=0.0):
    m = Model()
    m.add_material(Material("M", E, 0.3))
    # As = 0: no shear deformation
    m.add_section(Section("C", "M", A=0.01, I2=I, I3=I, J=I, As2=As, As3=As))
    names = [f"N{i}" for i in range(n + 1)]
    for i, nm in enumerate(names):
        m.add_node(nm, 0.0, 0.0, L * i / n, restraint=FIXED if i == 0 else PLANE)
    for i in range(n):
        m.add_frame(f"F{i}", names[i], names[i + 1], "C")
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", names[-1], FX=H, FZ=-P)
    return m, names[-1]


def _equilibrium(m, a, case, applied):
    tot = sum(a.support_reaction(case, n)[:3] for n in m.nodes)
    assert np.allclose(tot, -np.asarray(applied, float), rtol=0,
                       atol=1e-9 * max(1.0, np.abs(applied).max()))


def test_one_element_by_hand():
    """[P] One element, unknowns: tip displacement u and rotation t. K = EI / L^3 [[12, -6 L], [-6 L, 4 L^2]] - P / (30 L) [[36, -3 L],
    [-3 L, 4 L^2]]. The moment at x is H (L - x) + P (u - v(x)) with the cubic v(x) = u (3 s^2 - 2 s^3) + L t (s^3 - s^2), s = x / L."""
    P = 0.5 * PCR
    K = E * I / L ** 3 * np.array([[12, -6 * L], [-6 * L, 4 * L * L]]) - P / (30 * L) * np.array([[36, -3 * L], [-3 * L, 4 * L * L]])
    u, t = np.linalg.solve(K, [1.0, 0.0])
    m, top = _cantilever(1, P)
    a = Analysis(m).run()
    d = a.displacement("PD", top)
    assert (d[0], d[4]) == (pytest.approx(u, rel=1e-9), pytest.approx(t, rel=1e-9))
    assert -a.reaction("PD", "N0")[4] == pytest.approx(L + P * u, rel=1e-9)
    for s in np.linspace(0.0, 1.0, 9):
        out = a.frame_forces_at("PD", "F0", s)
        v = u * (3 * s ** 2 - 2 * s ** 3) + L * t * (s ** 3 - s ** 2)
        assert out[5] == pytest.approx(L * (1 - s) + P * (u - v), rel=0, abs=1e-9 * L)
        assert out[1] == pytest.approx(1.0, rel=1e-12)          # V2 = H (undeformed geometry)
    _equilibrium(m, a, "PD", [1.0, 0.0, -P])


@pytest.mark.parametrize("n", (1, 4, 16, 64))
def test_shear_deformable_cantilever(n):
    """[TG] 2.17. With the rotation t of the section, EI t' = M, GA (u' - t) = H + P u' and M' = -(H + P u'), so
    t = H / P (cos kx + tan kL sin kx - 1), k^2 = P / (EI (1 - P / GA)). Base moment EI t'(0), tip displacement from
    M(0) = H L + P u. Four times closer with twice the elements."""
    limit = 0.0125 / n ** 2
    P, As = 0.5 * PCR, 1.0e-4
    GA = E / 2.6 * As
    k = math.sqrt(P / (E * I * (1 - P / GA)))
    M = lambda x: E * I * k / P * (math.tan(k * L) * math.cos(k * x) - math.sin(k * x))
    m, top = _cantilever(n, P, As=As)
    a = Analysis(m).run()
    assert a.displacement("PD", top)[0] == pytest.approx((M(0) - L) / P, rel=limit)
    assert a.displacement("PD", top)[4] == pytest.approx((1 / math.cos(k * L) - 1) / P, rel=limit)
    for i in range(n):
        for s in (0.0, 0.4, 1.0):
            assert a.frame_forces_at("PD", f"F{i}", s)[5] == pytest.approx(M(L * (i + s) / n), rel=0, abs=limit * M(0))
    _equilibrium(m, a, "PD", [1.0, 0.0, -P])


def test_pinned_members_follow_the_chord():
    """Statics of model PD1, case PD: the leaning column LEAN (pinned both ends, compression ~600
    kN) has zero moment along its length, and the pinned link beam LINK (tension,
    self weight) has exactly w L^2 / 8 at midspan: the released end rotations follow the chord
    and the member load is not included in the P-Delta shape."""
    m = MODELS["PD1"]()
    a = Analysis(m).run()
    for x in np.linspace(0.0, 4.0, 9):
        assert abs(a.frame_forces_at("PD", "LEAN", x, relative=False)[5]) < 1e-9
    out = a.frame_forces_at("PD", "LINK", 2.0, relative=False)
    f = m.frames["LINK"]
    sec = m.sections[f.section]
    w = sec.A * m.materials[sec.material].weight
    assert out[5] == pytest.approx(w * a.elements["LINK"].L ** 2 / 8.0, rel=1e-9)
    # the leaning column is held by the link: the shear P u / h of its inclined chord is the tension of the link
    assert out[0] > 0.0 and a.frame_forces_at("PD", "LEAN", 0.0)[1] == pytest.approx(-out[0], rel=1e-9)


@pytest.mark.parametrize("ratio", [0.2, 0.5, 0.8])
def test_cantilever_converges_to_timoshenko_gere(ratio):
    """[TG] 1.11: compression. 16 elements: tip deflection and base moment within 1e-6."""
    P, H = ratio * PCR, 1.0
    m, top = _cantilever(16, P, H)
    a = Analysis(m).run()
    k = math.sqrt(P / (E * I))
    assert a.displacement("PD", top)[0] == pytest.approx(H * (math.tan(k * L) - k * L) / (P * k),
                                                         rel=1e-6)
    assert -a.reaction("PD", "N0")[4] == pytest.approx(H * math.tan(k * L) / k, rel=1e-6)
    _equilibrium(m, a, "PD", [H, 0.0, -P])


def test_cantilever_in_tension_is_stiffer():
    """[TG] tension counterpart: H (kL - tanh kL) / (P k), base moment H tanh(kL) / k."""
    P, H = 2.0 * PCR, 1.0
    m, top = _cantilever(16, -P, H)          # FZ = +P: tension
    a = Analysis(m).run()
    k = math.sqrt(P / (E * I))
    assert a.displacement("PD", top)[0] == pytest.approx(H * (k * L - math.tanh(k * L)) / (P * k),
                                                         rel=1e-6)
    assert -a.reaction("PD", "N0")[4] == pytest.approx(H * math.tanh(k * L) / k, rel=1e-6)


def test_simply_supported_beam_column_uniform_load():
    """[TG] 1.10: beam L = 6 m, EI = 2000, w = 2 kN/m, axial compression 0.6 Pe (Pe = pi^2 EI
    / L^2) applied at the roller end; 40 elements, midspan deflection within 1e-6."""
    Lb, w = 6.0, 2.0
    Pe = math.pi ** 2 * E * I / Lb ** 2
    P = 0.6 * Pe
    n = 40
    m = Model()
    m.add_material(Material("M", E, 0.3))
    m.add_section(Section("B", "M", A=0.01, I2=I, I3=I, J=I))
    names = [f"N{i}" for i in range(n + 1)]
    for i, nm in enumerate(names):
        r = (True, True, True, True, False, True) if i == 0 else \
            (False, True, True, True, False, True) if i == n else PLANE
        m.add_node(nm, Lb * i / n, 0.0, 0.0, restraint=r)
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    for i in range(n):
        m.add_frame(f"F{i}", names[i], names[i + 1], "B")
        m.add_distributed_load("PD", f"F{i}", "Gravity", w)
    m.add_nodal_load("PD", names[-1], FX=-P)
    a = Analysis(m).run()
    u = math.sqrt(P / (E * I)) * Lb / 2
    eta = 12 * (2 / math.cos(u) - 2 - u ** 2) / (5 * u ** 4)
    d0 = 5 * w * Lb ** 4 / (384 * E * I)
    assert -a.displacement("PD", names[n // 2])[2] == pytest.approx(d0 * eta, rel=1e-6)
    _equilibrium(m, a, "PD", [-P, 0.0, -w * Lb])


def test_pd1_equilibrium_and_initial_case():
    """Verification model PD1: equilibrium in every case; PD2 continues from PD (its lateral
    loads add to those of PD); with P-Delta the sway exceeds the linear sway."""
    m = MODELS["PD1"]()
    a = Analysis(m).run()
    for case in ("PD", "PD2", "LIN"):
        lc = m.load_cases[case]
        cases = [case] + ([lc.initial_case] if lc.initial_case else [])
        tot = np.zeros(3)
        for c in cases:
            for ld in m.load_cases[c].nodal:
                tot += np.asarray(ld.values[:3])
        if case != "LIN":     # self weight and the beam load of PD
            sw = 0.0
            for name, f in m.frames.items():
                s = m.sections[f.section]
                mat = m.materials[s.material]
                sw += mat.weight * s.A * a.elements[name].L
            tot[2] -= sw + 60.0 * 6.0
        _equilibrium(m, a, case, tot)
    assert a.displacement("PD", "C")[0] > a.displacement("LIN", "C")[0]


def test_input_checks_and_json():
    with pytest.raises(ValueError, match="P-Delta"):
        Model().add_load_case("X", geometry="p_delta")
    with pytest.raises(ValueError, match="geometry"):
        Model().add_load_case("X", analysis="nonlinear_static", geometry="bogus")
    m = MODELS["PD1"]()
    d = m.to_dict()
    assert Model.from_dict(d).load_cases["PD"].geometry == "p_delta"
    for lc in d["load_cases"]:            # file from an older version: no key
        lc.pop("geometry")
    assert Model.from_dict(d).load_cases["PD"].geometry == "none"


def _bearing():
    """A joint on a support that is flexible sideways and against rotation, with a vertical and a horizontal load."""
    m = Model("bearing")
    m.add_material(Material("S", 2.1e8, 0.3, weight=0.0))
    m.add_section(Section("STIFF", "S", A=1.0, I2=1.0, I3=1.0, J=1.0))
    m.add_node("J", 0, 0, 0, restraint=(False, True, False, True, False, True))
    m.add_node("T", 0, 0, 1.0, restraint=(False, True, False, True, False, True))
    m.add_frame("F", "J", "T", "STIFF")                              # without load: only follows the joint
    m.add_link_property("B", (True,) * 6, (1e6, 500.0, 500.0, 1e3, 800.0, 800.0))
    m.add_link("L", "J", None, "B", angle=25.0)
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "J", FX=10.0, FZ=-200.0)
    m.add_combination("TWICE", {"PD": 2.0})
    return m


def test_one_joint_link_adds_half_of_p_times_u():
    """Statics of the displaced bearing: the vertical load P acts at a distance u from the ground, so P u is shared by the
    joint and the ground, half each, and a rotation t gives the shear P t / 2 (the symmetric counterpart):
        k u + s t = H,  s u + kr t = 0,  s = P / 2 in absolute value."""
    a = Analysis(_bearing()).run()
    H, P, k, kr = 10.0, 200.0, 500.0, 800.0
    u, t = np.linalg.solve([[k, P / 2.0], [P / 2.0, kr]], [H, 0.0])
    d = a.displacement("PD", "J")
    assert d[0] == pytest.approx(u, rel=1e-6) and abs(d[4]) == pytest.approx(abs(t), rel=1e-6)
    r = a.support_reaction("PD", "J")
    assert r[[0, 2]] == pytest.approx([-H, P], rel=1e-9)            # total reaction = total load
    assert abs(r[4]) < 1e-9 * P                                      # no moment is applied to the joint
    assert a.support_reaction("TWICE", "J") == pytest.approx(2.0 * r, abs=1e-9)
    assert a.base_reaction("PD", springs=True)[:3] == pytest.approx([-H, 0.0, P], rel=1e-9, abs=1e-9)


# ---------------------------------------------------------------- two-joint links (step 15.2)
def _link_post(L, P, H, ks=300.0, kr=80.0, angle=0.0):
    """A link of length L that stands on a fixed node, with the loads P (down) and H (X) at its top."""
    m = Model("link post")
    m.add_node("G", 0, 0, 0, restraint=FIXED)
    m.add_node("T", 0, 0, L)
    m.add_link_property("P", (True,) * 6, (1.0e5, ks, ks, 1.0e3, kr, kr))
    m.add_link("K", "G", "T", "P", angle=angle)
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "T", FX=H, FZ=-P)
    return m


@pytest.mark.parametrize("ratio", (-0.5, 0.3, 0.9))
@pytest.mark.parametrize("angle", (0.0, 35.0))
def test_rigid_bar_with_a_lateral_spring(ratio, angle):
    """A link with its shear spring at joint j is a rigid bar pinned at the base with a lateral spring k at the top. Its critical load is
    P_cr = k L (Timoshenko & Gere, Theory of Elastic Stability, 2nd ed. 1961, 2.2, buckling of bars with elastic supports), and with a
    lateral load H the top moves H / (k (1 - P / P_cr))."""
    k, L, H = 300.0, 2.5, 3.0
    P = ratio * k * L
    a = Analysis(_link_post(L, P, H, ks=k, angle=angle)).run()
    u = a.displacement("PD", "T")
    assert u[0] == pytest.approx(H / (k * (1.0 - ratio)), rel=1e-9)
    assert abs(u[1]) < 1e-12 and np.abs(u[3:]).max() < 1e-12
    r = a.reaction("PD", "G")
    assert r[:3] == pytest.approx([-H, 0.0, P], rel=1e-9, abs=1e-9)
    assert r[4] == pytest.approx(-(H * L + P * u[0]), rel=1e-9)       # equilibrium in the displaced position


def test_close_to_the_critical_load():
    """At 0.999 k L the top moves 1000 times as much as without P."""
    k, L = 300.0, 2.5
    a = Analysis(_link_post(L, 0.999 * k * L, 1e-3, ks=k)).run()
    assert a.displacement("PD", "T")[0] == pytest.approx(1e-3 / k * 1000.0, rel=1e-6)


@pytest.mark.parametrize("P", (-60.0, 40.0, 120.0))
def test_bearing_of_zero_length(P):
    """Bearing of zero length with the shear stiffness k and the rotational stiffness c. Moment equilibrium of the bearing in the displaced
    position: the moments of the two joints together balance P u. Half goes to each joint, so
    k u + P t / 2 = H and c t + P u / 2 = 0 for the top joint (t about the axis Y, P u tips the joint towards +X)."""
    k, c, H = 300.0, 80.0, 3.0
    a = Analysis(_link_post(0.0, P, H, ks=k, kr=c)).run()
    u = a.displacement("PD", "T")
    ux = H / (k - P ** 2 / (4.0 * c))
    assert u[0] == pytest.approx(ux, rel=1e-9)
    assert u[4] == pytest.approx(P * ux / (2.0 * c), rel=1e-9)
    r = a.reaction("PD", "G")
    assert r[:3] == pytest.approx([-H, 0.0, P], rel=1e-9, abs=1e-9)
    assert r[4] == pytest.approx(-P * ux, rel=1e-9)                 # the load P stands u off the fixed node
    # the forces of the link stay those of its springs
    f = a.results["PD"].link_forces["K"]
    assert f[0] == pytest.approx(-P) and np.abs(f[1:3]).max() == pytest.approx(k * ux)


def test_pd2_equilibrium_of_the_links():
    """Verification model PD2 : total reaction = total load."""
    m = MODELS["PD2"]()
    a = Analysis(m).run()
    for case in ("PD", "PD2", "LIN"):
        total = sum(np.asarray(ld.values[:3], float) for c in {case, m.load_cases[case].initial_case} - {None} for ld in m.load_cases[c].nodal)
        assert np.abs(a.base_reaction(case)[:3] + total).max() <= 1e-9 * np.abs(total).max()
