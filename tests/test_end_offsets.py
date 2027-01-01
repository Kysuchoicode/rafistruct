"""End length offsets and rigid zones of frames, ROADMAP step 13.2.

References, all independent of RafiStruct:
- [1] member with rigid ends: the stiffness of the clear member (closed form, W. McGuire, R.H. Gallagher, R.D. Ziemian,
  "Matrix Structural Analysis", 2nd ed. 2000, eq. 4.34) moved to the nodes with the rigid link relation
  u_face = u_node + a r_node, K = H' k H;
- [2] fixed beam with uniform load: w L^2 / 12 on the clear length, plus the statics of the rigid ends;
- [3] hinge at the column face: a pin at the face gives the shear w l / 2 there and zero moment;
- [4] the same member modelled with separate elements, the rigid parts 1e6 times stiffer.
Equilibrium (reactions = loads, relative error <= 1e-9) in the models with loads.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.element import FrameElement, geometric_stiffness
from rafistruct.offsets import from_sections

E, G, A, I2, I3, J, L = 2.0e8, 8.0e7, 0.01, 2.0e-5, 9.0e-5, 1.0e-6, 6.0
W = 12.0
PIN = (False, False, False, False, True, True)


def _element(offsets, rz, As=0.0, **k):
    return FrameElement((0, 0, 0), (L, 0, 0), E, G, A, I2, I3, J, As, As, offsets=offsets, rigid_zone=rz, **k)


def test_stiffness_equals_clear_member_with_rigid_links():
    a, b = 0.4, 0.25
    k = _element((a, b), 1.0).K_local
    l = L - a - b
    for EI, (u, r, s) in ((E * I3, (1, 5, 1.0)), (E * I2, (2, 4, -1.0))):
        c = EI / l ** 3 * np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * l * l, -6 * l, 2 * l * l],
                                    [-12, -6 * l, 12, -6 * l], [6 * l, 2 * l * l, -6 * l, 4 * l * l]])
        H = np.array([[1, a, 0, 0], [0, 1, 0, 0], [0, 0, 1, -b], [0, 0, 0, 1.0]])
        S = np.diag([1, s, 1, s])
        idx = [u, r, u + 6, r + 6]
        assert np.allclose(k[np.ix_(idx, idx)], S @ H.T @ c @ H @ S, rtol=1e-12)
    assert k[0, 0] == pytest.approx(E * A / L, rel=1e-12)       # axial and torsion: the whole length
    assert k[3, 3] == pytest.approx(G * J / L, rel=1e-12)


def test_factor_scales_the_rigid_length_and_zero_changes_nothing():
    assert np.allclose(_element((0.5, 0.3), 0.6, 0.004).K_local, _element((0.3, 0.18), 1.0, 0.004).K_local, rtol=1e-12)
    assert np.allclose(_element((0.5, 0.3), 0.0, 0.004).K_local, _element((0.0, 0.0), 0.0, 0.004).K_local, rtol=1e-12)


def test_geometric_stiffness_reduces_to_the_known_matrix():
    """With factor 0 the numerical integration must give the matrix of Przemieniecki 1968, section 15.2."""
    for As in (0.0, 0.0005):
        el = _element((0.5, 0.3), 0.0, As)
        assert np.allclose(el.K_geometric_local(7.0), geometric_stiffness(L, 7.0, *el.shear_phi),
                           rtol=1e-10, atol=1e-10)
        plain = _element((0.0, 0.0), 0.0, As)
        d = np.linspace(-1, 2, 12) ** 3
        assert np.allclose(el.transverse_offsets(d, 2.3), plain.transverse_offsets(d, 2.3), rtol=1e-10)


def _beam(offsets=(0.0, 0.0), rz=0.0, split=False, As=0.004, case=None, **k):
    """Beam between two fixed nodes; split: the rigid parts as separate, very stiff elements [4]."""
    m = Model()
    m.add_material(Material("S", E, E / (2 * G) - 1, 78.5, alpha=1.2e-5))
    m.add_section(Section("B", "S", A, I2, I3, J, As, As))
    m.add_node("I", 0, 0, 0, FIXED)
    m.add_node("J", L, 0, 0, FIXED)
    m.add_load_case("Q", **(case or {}))
    if split:
        a, b = offsets
        m.add_section(Section("R", "S", A, 1e6 * I2, 1e6 * I3, J))
        m.add_node("P", a, 0, 0)
        m.add_node("Q", L - b, 0, 0)
        parts = [("F1", "I", "P", "R", 0.0, a), ("F", "P", "Q", "B", a, L - b), ("F3", "Q", "J", "R", L - b, L)]
        for n, i, j, s, *_ in parts:
            m.add_frame(n, i, j, s, **(k if n == "F" else {}))
    else:
        parts = [("F", "I", "J", "B", 0.0, L)]
        m.add_frame("F", "I", "J", "B", **k)
        m.set_end_offsets("F", *offsets, rz)
    for n, *_, x0, x1 in parts:
        m.add_distributed_load("Q", n, "Gravity", W + x0, value_end=W + x1)
        m.add_distributed_load("Q", n, "Y", 3.0)
        m.add_frame_temperature("Q", n, gradient_2=15.0 if n == "F" else 0.0)
    return m


def _balance(an, FZ, FY):
    R = an.reaction("Q", "I") + an.reaction("Q", "J")
    assert np.allclose(R[:3], [0.0, FY, FZ], rtol=1e-9, atol=1e-9 * abs(FZ))


def test_fixed_beam_with_uniform_load():
    m = _beam((0.4, 0.4), 1.0)
    lc = m.load_cases["Q"]
    lc.distributed, lc.frame_temperature = [], []
    m.add_distributed_load("Q", "F", "Gravity", W)
    an = Analysis(m).run()
    l = L - 0.8
    xs, F = an.frame_forces("Q", "F", 3)
    assert np.allclose(xs, [0.4, L / 2, L - 0.4])                       # face to face
    assert np.allclose(F[:, 5], [-W * l * l / 12, W * l * l / 24, -W * l * l / 12], rtol=1e-9)
    # at the node: the face moment, the shear at the face over the rigid part and the load on it
    M = W * l * l / 12 + W * l / 2 * 0.4 + W * 0.4 ** 2 / 2
    assert an.frame_forces_at("Q", "F", 0.0)[5] == pytest.approx(-M, rel=1e-9)
    _balance(an, W * L, 0.0)


@pytest.mark.parametrize("k", [{}, {"release_i": PIN}, {"release_i": PIN, "release_j": PIN},
                               {"release_j": (False, True, False, False, False, False)}])
def test_equals_separate_rigid_elements(k):
    a = Analysis(_beam((0.5, 0.3), 1.0, **k)).run()
    b = Analysis(_beam((0.5, 0.3), split=True, **k)).run()
    for n in "IJ":
        assert np.allclose(a.reaction("Q", n), b.reaction("Q", n), rtol=1e-5, atol=1e-4)
    for x in (0.5, 2.0, 5.7):
        assert np.allclose(a.frame_forces_at("Q", "F", x, False), b.frame_forces_at("Q", "F", x - 0.5, False),
                           rtol=1e-5, atol=1e-4)
    _balance(a, W * L + L * L / 2, -3.0 * L)


def test_release_acts_at_the_face_with_any_factor():
    for rz in (0.0, 0.5, 1.0):
        m = _beam((0.4, 0.4), rz, release_i=PIN, release_j=PIN)
        m.load_cases["Q"].distributed = []
        m.add_distributed_load("Q", "F", "Gravity", W)
        an = Analysis(m).run()
        l = L - 0.8
        assert an.frame_forces_at("Q", "F", 0.4, False)[5] == pytest.approx(0.0, abs=1e-9 * W * L * L)
        assert an.frame_forces_at("Q", "F", 0.5)[5] == pytest.approx(W * l * l / 8, rel=1e-9)
        _balance(an, W * L, 0.0)


def test_p_delta_equals_separate_rigid_elements():
    """Column with axial load and a sideways load at the free node, end offsets at both ends."""
    def run(split, **k):
        m = _beam((0.5, 0.3), 1.0, split, case={"analysis": "nonlinear_static", "geometry": "p_delta"}, **k)
        lc = m.load_cases["Q"]
        lc.distributed, lc.frame_temperature = [], []
        m.nodes["J"].restraint = (False,) * 3 + (True, False, False)
        m.nodes["J"].spring = (0, 0, 0, 0, 500.0, 500.0)
        lc.tol = 1e-8
        if split:       # 1e6 times stiffer parts leave too much round-off for the iterations
            m.sections["R"].I2, m.sections["R"].I3 = 1e4 * I2, 1e4 * I3
        m.add_nodal_load("Q", "J", FX=-60.0, FY=2.0, FZ=3.0)
        return Analysis(m).run()

    for k in ({}, {"release_j": PIN}):
        a, b = run(False, **k), run(True, **k)
        assert np.allclose(a.displacement("Q", "J")[1:3], b.displacement("Q", "J")[1:3], rtol=2e-3)
        assert np.allclose(a.frame_forces_at("Q", "F", 0.5, False)[4:], b.frame_forces_at("Q", "F", 0.0)[4:], rtol=2e-3)
        # moment at the support by statics in the displaced position
        v = a.displacement("Q", "J")[1:3]
        R = a.reaction("Q", "I")
        Mj = a.spring_forces("Q", "J")
        assert R[5] == pytest.approx(-(2.0 * L + 60.0 * v[0]) - Mj[5], rel=1e-8)
        assert R[4] == pytest.approx((3.0 * L + 60.0 * v[1]) - Mj[4], rel=1e-8)


def _portal():
    m = Model()
    m.add_material(Material("C", 3e7, 0.2))
    m.add_section(Section.rectangle("COL", "C", 0.6, 0.3))      # depth 0.6 along axis 2 = X
    m.add_section(Section.rectangle("BEAM", "C", 0.5, 0.25))
    m.add_section(Section("GEN", "C", 0.1, 1e-3, 1e-3, 1e-3))
    for n, xyz in {"A": (0, 0, 0), "B": (0, 0, 4), "C": (6, 0, 4), "D": (6, 0, 0), "Y": (0, 5, 4)}.items():
        m.add_node(n, *xyz, FIXED if n in "AD" else (False,) * 6)
    m.add_frame("C1", "A", "B", "COL")
    m.add_frame("C2", "D", "C", "COL", 90.0)
    m.add_frame("BX", "B", "C", "BEAM")
    m.add_frame("BY", "B", "Y", "BEAM")
    return m


def test_lengths_from_the_connected_sections():
    m = _portal()
    got, unknown = from_sections(m, m.frames)
    assert not unknown
    assert got["BX"] == pytest.approx((0.30, 0.15))     # half of 0.6; the turned column shows 0.3
    assert got["BY"] == pytest.approx((0.15, 0.0))
    assert got["C1"] == pytest.approx((0.0, 0.25))      # half the beam depth
    m.frames["C1"].section = "GEN"
    got, unknown = from_sections(m, ["BX"])
    assert unknown == ["C1"] and got["BX"] == pytest.approx((0.0, 0.15))


def test_input_errors_and_file():
    m = _portal()
    with pytest.raises(ValueError, match="'BX'.*no clear length"):
        m.set_end_offsets("BX", 3.0, 3.0, 0.5)
    with pytest.raises(ValueError, match="between 0 and 1"):
        m.set_end_offsets("BX", 0.3, 0.3, 1.2)
    m.set_end_offsets("BX", 0.3, 0.15, 0.5)
    f = Model.from_dict(m.to_dict()).frames["BX"]
    assert (f.offset_i, f.offset_j, f.rigid_zone) == (0.3, 0.15, 0.5)
    m.add_load_case("L", analysis="nonlinear_static", geometry="large")
    with pytest.raises(ValueError, match="end offsets are not supported .frame 'BX'"):
        Analysis(m).run()
