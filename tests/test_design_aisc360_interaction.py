"""AISC 360-22 checks, step 3.4c: combined axial force and flexure, H1.1 (design/aisc360_22.py).

Reference (published; none of the reference values below is computed by RafiStruct):

[DE16] "Companion to the AISC Steel Construction Manual, Volume 1: Design Examples", Version 16.0,
       American Institute of Steel Construction, 2023 (keyed to ANSI/AISC 360-22). LRFD values of
       Examples H.1B and H.3; page numbers quoted per test. The ratios are compared within 1 %
       (ROADMAP 3.4 acceptance; [DE16] prints 3 significant figures).

Section properties: the values printed in the example where it prints them; the others from the
AISC Shapes Database v14.1 (the same values as the AISC Manual Table 1-1 for these shapes),
entered here. Units: kip, in, ksi; E = 29,000 ksi, G = 11,200 ksi.
"""
import numpy as np
import pytest

from rafistruct import Material, Section
from rafistruct.design import NOT_SUPPORTED, DesignUnits, MemberData, StationForces
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.model import FrameDesign

CODE = AISC360_22()
U = DesignUnits.of("kip-in")
KIP, KIP_IN = U.force, U.force * U.length
KIP_FT = 12.0 * KIP_IN
E_KSI, G_KSI = 29000.0, 11200.0
STEEL = Material("A992", E_KSI, E_KSI / (2 * G_KSI) - 1.0, 0.0, fy=50.0, fu=65.0)

# name: (d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw)  [in, in2, in3, in4, in6]
SHAPES = {
    "W14X99": (14.2, 14.6, 0.485, 0.780, 0.600, 29.1, 1110.0, 157.0, 173.0, 402.0, 55.2, 83.6, 5.37, 18000.0),
    "W14X82": (14.3, 10.1, 0.51, 0.855, 0.595, 24.0, 881.0, 123.0, 139.0, 148.0, 29.3, 44.8, 5.07, 6710.0),
}


def _section(name):
    d, bf, tw, tf, r, A, Ix, Sx, Zx, Iy, Sy, Zy, J, Cw = SHAPES[name]
    dims = {"depth": d, "flange_width": bf, "flange_thickness": tf, "web_thickness": tw,
            "root_radius": r}
    return Section(name, "A992", A, Iy, Ix, J, shape="I", dims=dims, Wel2=Sy, Wel3=Sx, Wpl2=Zy,
                   Wpl3=Zx, Iw=Cw)


def _member(sec, length_ft, rows, xs):
    L = length_ft * 12.0
    scale = np.array([KIP] * 3 + [KIP_IN] * 3)
    st = [StationForces("C", x * L * U.length, np.array(f, float) * scale) for x, f in zip(xs, rows)]
    md = MemberData("M1", L * U.length, U.section(sec), U.material(STEEL), FrameDesign(), ["C"], st)
    return {c.name: c for c in CODE.check_member(md)}


def test_h1b_compression_and_biaxial_bending():
    """[DE16] Example H.1B, pages H-4, H-5: W14x99, Lc = Lb = 14 ft, pinned; Pu = 400 kips,
    Mux = 250 kip-ft, Muy = 80.0 kip-ft from a second-order analysis; Pr/Pc = 0.354 >= 0.2, so
    (H1-1a) gives 0.929. Uniform moments along the member (Cb = 1, as Manual Table 6-1)."""
    xs = np.linspace(0.0, 1.0, 9)
    r = _member(_section("W14X99"), 14.0, [(-400.0, 0, 0, 0, 80.0 * 12, 250.0 * 12)] * 9, xs)
    c = r["axial + bending"]
    assert c.values["Pr/Pc"] == pytest.approx(0.354, rel=0.01)
    assert c.ratio == pytest.approx(0.929, rel=0.01)
    assert "(H1-1a)" in c.clause and c.member_check


def test_h3_tension_and_biaxial_bending():
    """[DE16] Example H.3, pages H-8 to H-11: W14x82, 30 ft, pinned, uniformly distributed loads;
    Pu = 174 kips tension, Mux = 192 kip-ft, Muy = 67.6 kip-ft at midspan. Cb = 1.14, increased to
    1.41 by H1.2 (Pey = 327 kips, (H1-2)); phi_b Mnx = 492 kip-ft, phi_b Mny = 168 kip-ft,
    phi_t Pn = 1,080 kips; Pr/Pc = 0.161 < 0.2, so (H1-1b) gives 0.873."""
    xs = np.linspace(0.0, 1.0, 9)          # stations at L/8: the quarter points are among them
    shape = [4.0 * x * (1.0 - x) for x in xs]
    rows = [(174.0, 0, 0, 0, 67.6 * 12 * k, 192.0 * 12 * k) for k in shape]
    c = _member(_section("W14X82"), 30.0, rows, xs)["axial + bending"]
    v = c.values
    assert v["Mcx Pey"] == pytest.approx(327 * KIP, rel=0.01)
    assert v["Mcx Cb"] == pytest.approx(1.41, rel=0.01)
    assert v["Mcx"] == pytest.approx(492 * KIP_FT, rel=0.01)
    assert v["Mcy"] == pytest.approx(168 * KIP_FT, rel=0.01)
    assert v["Pc"] == pytest.approx(1080 * KIP, rel=0.01)
    assert v["Pr/Pc"] == pytest.approx(0.161, rel=0.01)
    assert c.ratio == pytest.approx(0.873, rel=0.01) and "(H1-1b)" in c.clause


def test_interaction_not_supported_when_a_part_is():
    """A combination whose compression strength is not supported (slender web not fully
    effective, E7.1(b)) gives an interaction that is not supported, never a pass."""
    g = Section.i_shape("E2", "A992", 17.0, 8.0, 1.0, 0.25)       # [DE16] Example E.2 column
    r = _member(g, 15.0, [(-100.0, 0, 0, 0, 0, 100.0)] * 3, [0.0, 0.5, 1.0])
    assert r["axial + bending"].status == NOT_SUPPORTED
    assert "compression strength" in r["axial + bending"].reason
