"""ACI CODE-318-19 (SI) checks of rectangular beams and columns (roadmap steps 3.7 and 3.8).

Published references (all in inches, pounds and psi; converted here):

- Dlubal: Knowledge Base article 001666, "Design of concrete beams per ACI 318-19 in RFEM" (11 x 25 in beam).
- SP-17: ACI SP-17(14), "The Reinforced Concrete Design Handbook", vol. 1, Beam Example 1, pages 146 to 152. It is for ACI 318-14; the
  clauses compared here did not change in 2019.
- StructurePoint, design examples for ACI 318-19: "Interaction Diagram - Tied Reinforced Concrete Column Design Strength" (IDC);
  "Biaxial Bending Interaction Diagrams for Rectangular Reinforced Concrete Column Design" (BIR) and "... for Square ..." (BIS);
  "Slender Concrete Column Design in Sway Frames - Moment Magnification Method" (SWAY); "Slenderness Effects for Columns in Non-Sway
  Frames" (NONSWAY); "Cantilever Retaining Wall" with spWall 10.50 (WALL).

The coefficients of the SI edition are rounded. Where a rounded one decides the result, the reference is first multiplied by the exact
ratio of the two coefficients (``SI``), and the tolerance is then 1 %.
"""
import math
from dataclasses import replace

import numpy as np
import pytest

from rafistruct import Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.design import FAIL, NOT_SUPPORTED, PASS, check_members
from rafistruct.design.aci318_19 import ACI318_19, PHI_V, _Beam, _Column, beta1
from rafistruct.design.framework import MemberData, StationForces
from rafistruct.design.rc_member import required_steel
from rafistruct.design.rc_section import Bar, RCSection, Strength
from rafistruct.design.results import NEEDS_STEEL
from rafistruct.design.units import DesignUnits

IN = 25.4
KIP = 4448.2216
PSI = KIP / 1000.0 / IN ** 2
KFT = KIP * 12.0 * IN
ROOT = math.sqrt(PSI)                       # coefficient of sqrt(fc') in MPa for 1 sqrt(fc') in psi
SI = {"2": 0.17 / (2.0 * ROOT), "8": 0.66 / (8.0 * ROOT), "0.75": 0.062 / (0.75 * ROOT), "3": 0.25 / (3.0 * ROOT)}
CODE = ACI318_19()


def close(got, ref, tol=0.01):
    assert abs(got / ref - 1.0) <= tol, f"{got} vs {ref}"


def test_coefficients_of_the_si_edition():
    """The factors used below: 2 -> 0.17 (+2.4 %), 8 -> 0.66 (-0.6 %), 0.75 -> 0.062 (-0.4 %), 3 -> 0.25 (+0.4 %)."""
    assert [round(100.0 * (v - 1.0), 1) for v in SI.values()] == [2.4, -0.6, -0.4, 0.4]


# ------------------------------------------------------------------------------------- bending of beams
@pytest.mark.parametrize("Mu, b, d, h, fc, As", [
    (267.0, 18.0, 27.5, 30.0, 5000.0, 2.23),               # SP-17, step 5
    (428.0, 18.0, 27.5, 30.0, 5000.0, 3.65),
    (389.0, 18.0, 27.5, 30.0, 5000.0, 3.30),
    (45.7, 12.0, 13.5, 16.0, 4500.0, 0.78),                # WALL, stem
    (24.3, 12.0, 14.5, 18.0, 4500.0, 0.38),                # WALL, toe
])
def test_required_tension_steel(Mu, b, d, h, fc, As):
    """The 1.33 in2 of Dlubal is left out: it is a program result printed without its calculation, only to find rho_w (the
    stress block gives 1.31 in2)."""
    g = CODE.data(h * IN, b * IN, fc * PSI, 60000.0 * PSI)
    s = required_steel(Mu * KFT / 0.9, 0.0, g.h, g.b, d * IN, g.h - d * IN, g.block, 0.003 / (0.006 + g.eps_ty))
    close(s.tension / IN ** 2, As, 0.015 if As < 1.0 else 0.01)           # two printed digits
    assert s.compression == 0.0


def beam(b, d, h, fc, rebar=None, **kw):
    u = DesignUnits.of("N-mm")
    rebar = rebar or RebarLayout("beam", 20.0, cover_top=(h - d) * IN, cover_bottom=(h - d) * IN)
    sec = Section.rectangle("S", "M", h * IN, b * IN, rebar=rebar)
    md = MemberData("1", 6000.0, u.section(sec), u.material(Material("M", 3e4, fc=fc * PSI, fyr=60000.0 * PSI)), FrameDesign(**kw), ["U"])
    return _Beam(CODE, md, CODE.data(h * IN, b * IN, fc * PSI, 60000.0 * PSI))


def test_least_tension_steel():
    """SP-17 step 5: 1.75 in2 for 18 x 27.5 in; WALL heel: 4/3 of the needed 0.47 in2 is above the least 0.54 in2, and the toe
    (needed 0.38 in2) is not checked here because the document does not print its least area."""
    m = beam(18.0, 27.5, 30.0, 5000.0)
    close(m.least(27.5 * IN, 1e9) / IN ** 2, 1.75 * SI["3"])
    close(beam(12.0, 13.5, 16.0, 4500.0).least(13.5 * IN, 1e9) / IN ** 2, 0.54 * 1.4 / (200.0 * PSI))        # 200 psi -> 1.4 MPa
    assert m.least(27.5 * IN, 300.0) == pytest.approx(400.0)                # 9.6.1.3


def test_required_steel_is_what_the_section_needs():
    """Consistency of the two calculations: with the needed areas the design strength is the moment asked for and the section is
    tension-controlled."""
    g = CODE.data(500.0, 300.0, 30.0, 420.0)
    xi = 0.003 / (0.006 + g.eps_ty)
    for M in (40e6, 150e6, 330e6, 450e6):
        for N in (-150e3, 0.0, 200e3):
            r = required_steel(M / 0.9, N / 0.9, 500.0, 300.0, 450.0, 50.0, g.block, xi)
            bars = tuple(Bar(y, 0.0, a) for y, a in ((-200.0, r.tension), (200.0, r.compression)) if a > 0.0)
            p = Strength(RCSection(500.0, 300.0, bars, g.block), g.reduce).moment_at(N, 0.0)
            if r.tension > 0.0:
                close(p.M3, M, 1e-6)
                assert p.eps_t >= (g.eps_ty + 0.003) * (1.0 - 1e-6)
            else:
                assert p.M3 > M


# ------------------------------------------------------------------------------------- shear
def test_shear_dlubal():
    """Vc = 35.0 kip, needed 0.41 in2/ft for Vu = 61.10 kip, least 0.12 in2/ft, limit of the section 175.0 kip (= Vc + 8 sqrt(fc') bw d),
    Vc,max = 5 sqrt(fc') bw d = 87.5 kip."""
    g = CODE.data(25.0 * IN, 11.0 * IN, 5000.0 * PSI, 60000.0 * PSI)
    d, b = 22.5 * IN, 11.0 * IN
    s = CODE.shear(g, d, b, 0.0, enough=True)
    close(s.Vc / KIP, 35.0 * SI["2"], 0.001)
    close((s.Vc / SI["2"] + s.limit / SI["8"]) / KIP, 175.0, 0.001)
    close(0.42 * math.sqrt(g.fc) * b * d / KIP, 87.5 * 0.42 / (5.0 * ROOT), 0.001)
    # Vc is larger by the rounding of the coefficient: the needed area is compared for the shear that leaves the same Vs
    V = 61.10 * KIP + PHI_V * (s.Vc - s.Vc / SI["2"])
    close(CODE.needed_ties(g, V, d, b, 0.0, 0.0) * 12.0 / IN, 0.41)
    close(CODE.least_ties(g, b) * 12.0 / IN, 0.12 * SI["0.75"], 0.03)            # printed with two digits: 50 bw / fyt = 0.110, 0.75: 0.1167


def test_shear_handbook():
    """SP-17 step 6: Vc = 70 kip, phi Vc = 52.5 kip, largest shear of the section 263 kip, least stirrups 0.016 in2/in."""
    g = CODE.data(30.0 * IN, 18.0 * IN, 5000.0 * PSI, 60000.0 * PSI)
    s = CODE.shear(g, 27.5 * IN, 18.0 * IN, 0.0, enough=True)
    close(PHI_V * s.Vc / KIP, 52.5 * SI["2"])
    close(PHI_V * (s.Vc / SI["2"] + s.limit / SI["8"]) / KIP, 263.0)
    close(CODE.least_ties(g, 18.0 * IN) / IN, 0.016 * SI["0.75"], 0.01)


def test_shear_without_stirrups_size_effect():
    """WALL, stem: fc' = 4500 psi, d = 13.5 in, As = 0.90 in2/ft, Nu = 3078 lb on 192 in2: lambda_s = 0.92, Vc = 14.64 kip."""
    g = CODE.data(16.0 * IN, 12.0 * IN, 4500.0 * PSI, 60000.0 * PSI)
    s = CODE.shear(g, 13.5 * IN, 12.0 * IN, 0.90 * IN ** 2, 3.078 * KIP)
    close(s.Vc / KIP, 14.64 * SI["8"])
    assert s.Vs == 0.0 and s.Vc < CODE.shear(g, 13.5 * IN, 12.0 * IN, 0.90 * IN ** 2, 3.078 * KIP, enough=True).Vc


# ------------------------------------------------------------------------------------- strength of columns
def idc():
    """16 x 16 in, 4 No. 9 bars (1.00 in2 each) at 2.5 in from two faces, 5000 psi."""
    g = CODE.data(16.0 * IN, 16.0 * IN, 5000.0 * PSI, 60000.0 * PSI)
    bars = tuple(Bar(y * IN, 0.0, 4.0 * IN ** 2) for y in (-5.5, 5.5))
    return g, RCSection(g.h, g.b, bars, g.block)


@pytest.mark.parametrize("Pn, Mn, c, phiPn, phiMn", [
    (957.4, 261.33, 13.50, 622.3, 169.86),       # zero stress in the tension bars
    (649.1, 338.54, 10.04, 421.9, 220.05),       # half the yield stress
    (416.8, 385.81, 7.99, 270.9, 250.77),        # balanced
    (190.7, 318.61, 5.02, 171.6, 286.75),        # limit of tension control
    (0.0, 237.73, 3.25, 0.0, 213.96),            # pure bending
])
def test_interaction_structurepoint(Pn, Mn, c, phiPn, phiMn):
    """IDC, comparison table."""
    g, s = idc()
    p = s.point(0.0, c * IN)
    close(p.M3 / KFT, Mn)
    assert abs(p.N / KIP - Pn) <= 0.01 * max(Pn, 100.0)
    close(Strength(s, g.reduce).moment_at(phiPn * KIP, 0.0).M3 / KFT, phiMn)


def test_axial_strength_structurepoint():
    """IDC: Po = 1534.0, phi Po = 997.1, phi Pn,max = 797.7, phi Pnt = 432.0 kip."""
    g, s = idc()
    close(s.squash.N / KIP, 1534.0, 0.001)
    close(Strength(s, g.reduce).tension.N / KIP, -432.0, 0.001)
    u = _column(16.0, 16.0, 5000.0, RebarLayout("column", 1.0 * IN * math.sqrt(4.0 / math.pi), 2.5 * IN, 2, 4))
    close(u.strength.N_max / KIP, 797.7, 0.001)
    r, _ = u.strength.ratio(797.7 * KIP, 0.0, 1e6)
    close(r, 1.0, 0.001)


@pytest.mark.parametrize("h, b, fc, bars, angle, c, Pn, Mx, My, phi", [
    (20.0, 16.0, 6000.0, [(y, x) for x in (-5.5, 5.5) for y in (-7.5, -2.5, 2.5, 7.5)] + [(-7.5, 0.0), (7.5, 0.0)],
     43.9, 12.50, 425.37, 321.28, 200.64, 0.667),                                                    # BIR
    (16.0, 16.0, 4000.0, [(y, x) for x in (-5.6, 0.0, 5.6) for y in (-5.6, 0.0, 5.6) if x or y],
     30.0, 12.66, 485.54, 197.11, 95.56, 0.65),                                                      # BIS
])
def test_biaxial_structurepoint(h, b, fc, bars, angle, c, Pn, Mx, My, phi):
    """No. 8 bars (0.79 in2). The point with the printed neutral axis. beta1 is that of the edition in psi (0.75 for 6000 psi, where the SI
    edition gives 0.754); fc' of BIS follows from its table: 44.71 kip = 0.79 in2 x (60 ksi - 0.85 fc')."""
    g = CODE.data(h * IN, b * IN, fc * PSI, 60000.0 * PSI)
    block = replace(g.block, depth=0.85 - 0.05 * (fc / 1000.0 - 4.0))
    close(g.block.depth, block.depth)
    s = RCSection(g.h, g.b, tuple(Bar(y * IN, x * IN, 0.79 * IN ** 2) for y, x in bars), block)
    p = s.point(math.radians(angle), c * IN)
    close(p.N / KIP, Pn)
    close(p.M3 / KFT, Mx)
    close(p.M2 / KFT, My)
    close(g.phi(p.eps_t), phi)


# ------------------------------------------------------------------------------------- slender columns
def _column(h, b, fc, rebar, L=100.0, forces=(), gross=None, fyr=60000.0 * PSI, **design):
    u = DesignUnits.of("N-mm")
    sec = Section.rectangle("C", "M", h * IN, b * IN, rebar=rebar)
    sts = [StationForces("U", x, np.array([f.get(k, 0.0) for k in ("P", "V2", "V3", "T", "M2", "M3")]), gross) for x, f in forces]
    md = MemberData("1", L * IN, u.section(sec), u.material(Material("M", 3e4, fc=fc * PSI, fyr=fyr)), FrameDesign(**design), ["U"], sts)
    return _Column(CODE, md, CODE.data(h * IN, b * IN, fc * PSI, fyr))


SQUARE = RebarLayout("column", 0.75 * IN, 2.5 * IN, 3, 3)       # 8 No. 6 bars


def test_sway_column_structurepoint():
    """SWAY: 18 x 18 in, 4000 psi, lu = 15.5 ft, k = 1.282: k lu / r = 45.90 (r = 5.196 in). delta_s = 1.057 gives
    M2 = 50.2 + 1.057 x 53.8 = 107.1 ft-kip. EI = 5.02e6 kip-in2 with beta_dns = 0.899, delta = 1."""
    kw = dict(k_major=1.282, delta_s_major=1.057, beta_dns=0.899)
    c = _column(18.0, 18.0, 4000.0, SQUARE, 186.0, **kw)
    s = c.slenderness("3", 381.8 * KIP, -(47.6 + 46.3) * KFT, (50.2 + 53.8) * KFT, False, 53.8 * KFT)
    close(s.slenderness, 45.90, 0.001)
    assert s.limit == 22.0 and s.delta == 1.0
    a, b = c.stiffness("3")
    close(b / KIP / IN ** 2, 5.02e6)                # the document uses (6.6.4.4.4b); the larger (6.6.4.4.4a) is also permitted
    assert s.EI == a > b
    close(s.Mc / KFT, 107.12, 0.001)
    s = _column(18.0, 18.0, 4000.0, SQUARE, 186.0, k_major=1.282).slenderness("3", 381.8 * KIP, 0.0, 1e6, False)
    assert s.delta_s is None and not s.neglected


def test_strength_of_the_sway_column():
    """SWAY: phi Mn = 178.8 ft-kip at Pu = 381.8 kip."""
    c = _column(18.0, 18.0, 4000.0, SQUARE)
    p = c.strength.moment_at(381.8 * KIP, 0.0)
    close(p.c / IN, 10.68)
    close(p.M3 / KFT, 178.8)


def test_nonsway_column_structurepoint():
    """NONSWAY (Wang et al., Example 13.17.3): 17 x 17 in, 10 No. 9 bars on two faces, 3000 psi, Pu = 525 kip, beta_dns = 0.40: EI = 10.56e6
    kip-in2, Pc = 7871 kip, Cm = 0.6, delta = 0.66 and so 1.0, M2,min = 48.56 ft-kip. The effective length follows from the printed Pc
    (the printed k lu / r does not agree with it)."""
    cover = (8.5 - math.sqrt(360.0 / 10.0)) * IN                 # Ise = 360 in4
    c = _column(17.0, 17.0, 3000.0, RebarLayout("column", math.sqrt(4.0 / math.pi) * IN, cover, 2, 5), braced_major=True, beta_dns=0.40)
    length = math.sqrt(math.pi ** 2 * 10.56e6 / 7871.0) * IN
    EI, Pc, Cm, delta = c.magnifier("3", 525.0 * KIP, length, 0.0, False)
    close(EI / KIP / IN ** 2, 10.56e6)
    close(Pc / KIP, 7871.0)
    assert Cm == 0.6 and delta == 1.0
    # delta above 1 has no printed value: the same terms give 0.66 / 0.6 of it for Cm = 1
    close(c.magnifier("3", 525.0 * KIP, length, 0.0, True)[3], 0.66 / 0.6)
    s = c.slenderness("3", 525.0 * KIP, 100.0 * KFT, 100.0 * KFT, False)
    assert s.limit == 22.0


# ------------------------------------------------------------------------------------- members
def beam_model(rebar, L=6.0, q=40.0, h=0.55, **design):
    m = Model("beam", units="kN-m")
    m.add_material(Material("C30", 30e6, fc=30e3, fyr=420e3))
    m.add_section(Section.rectangle("B", "C30", h, 0.30, rebar=rebar))
    m.add_node("1", 0, 0, 0, restraint=(1, 1, 1, 1, 0, 0))
    m.add_node("2", L, 0, 0, restraint=(0, 1, 1, 0, 0, 0))
    m.add_frame("1", "1", "2", "B")
    m.add_load_case("D", self_weight=0.0)
    m.add_distributed_load("D", "1", "gravity", q)
    m.add_combination("U", {"D": 1.0}, basis="ASCE7")
    if design:
        m.set_frame_design("1", FrameDesign(**design))
    a = Analysis(m).run()
    assert a.base_reaction("D")[2] == pytest.approx(q * L, rel=1e-9)
    return a


def layout(**kw):
    a = {**dict(bottom_i=1000e-6, bottom_m=1100e-6, bottom_j=1000e-6, tie_diameter=0.010, tie_spacing=0.2, tie_legs_2=2), **kw}
    return RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06, **a)


def checked(analysis):
    m = check_members(analysis, CODE).members["1"]
    return m, {c.name: c for c in m.checks}


def test_beam_with_and_without_given_steel():
    m, by = checked(beam_model(layout()))
    assert m.status == PASS, [(c.name, c.ratio, c.reason) for c in m.checks]
    assert by["ductility, bottom steel"].ratio < 1.0 and by["stirrup limits"].ratio == pytest.approx(0.2 / 0.245)
    m, by = checked(beam_model(RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06)))
    assert m.status == NEEDS_STEEL and m.ratio is None
    # q L^2 / 8 = 180 kNm at the middle
    g = CODE.data(550.0, 300.0, 30.0, 420.0)
    need = required_steel(180e6 / 0.9, 0.0, 550.0, 300.0, 490.0, 60.0, g.block, 0.003 / (0.006 + g.eps_ty)).tension
    assert by["bottom steel"].values["As,req m"] == pytest.approx(need, rel=1e-6)
    assert by["stirrups"].values["asw,req"] == pytest.approx(0.35 * 300.0 / 420.0) and by["stirrups"].values["s,max"] == 245.0
    assert checked(beam_model(layout(bottom_m=900e-6)))[0].governing.name == "bending M3, bottom steel"
    m, by = checked(beam_model(layout(bottom_m=5000e-6)))
    assert m.status == FAIL and by["ductility, bottom steel"].ratio > 1.0                # not tension-controlled, 9.3.3.1
    assert checked(beam_model(layout(tie_spacing=0.4)))[0].governing.name == "stirrup limits"


def test_shallow_beam_without_stirrups():
    """Table 9.6.3.1: no stirrups for h <= 250 mm while Vu <= phi Vc."""
    a = beam_model(RebarLayout("beam", 0.02, cover_top=0.05, cover_bottom=0.05, bottom_i=700e-6, bottom_m=700e-6, bottom_j=700e-6), L=3.0, q=15.0, h=0.25)
    m, by = checked(a)
    assert m.status == PASS and "stirrups" not in by and by["shear V2"].values["Vs"] == 0.0 and by["shear V2"].ratio > 0.0


def test_beam_crushing_fails_also_without_given_steel():
    m, _ = checked(beam_model(RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06), L=2.0, q=1200.0))
    assert m.status == FAIL and m.governing.name == "shear V2" and m.ratio > 1.0


def with_forces(forces, rebar=None, fc=30.0, dims=(550.0, 300.0), L=6000.0, gross=None, **design):
    u = DesignUnits.of("N-mm")
    rebar = rebar or RebarLayout("beam", 20.0, cover_top=60.0, cover_bottom=60.0)
    sec = Section.rectangle("S", "M", dims[0], dims[1], rebar=rebar)
    sts = [StationForces("U", x, np.array([f.get(k, 0.0) for k in ("P", "V2", "V3", "T", "M2", "M3")]), gross) for x, f in forces]
    md = MemberData("1", L, u.section(sec), u.material(Material("M", 30000.0, fc=fc, fyr=420.0)), FrameDesign(**design), ["U"], sts)
    return {c.name: c for c in CODE.check_member(md)}


def test_beam_outside_the_scope():
    ns = lambda c: c.status == NOT_SUPPORTED and c.ratio is None and c.reason
    f = {"M3": 100e6, "V2": 50e3}
    two = lambda **more: with_forces([(0, f), (6000, {**f, **more})])
    assert ns(two(P=-600e3)["axial force"])
    assert ns(two(M2=30e6)["bending M2"]) and "bending M2" not in two(M2=5e6)
    assert ns(two(V3=40e3)["shear V3"]) and "shear V3" not in two(V3=5e3)
    assert ns(two(T=15e6)["torsion"]) and two(T=2e6)["torsion"].ratio < 1.0
    assert ns(with_forces([(0, {"T": 15e6})], compatibility_torsion=True)["torsion"])      # 22.7.3.2
    assert ns(with_forces([(0, f)], fc=60.0)["section"]) and ns(with_forces([(0, f)], member_type="column")["section"])


COL = RebarLayout("column", 25.0, 60.0, 3, 3, tie_diameter=10.0, tie_spacing=300.0, tie_legs_2=3, tie_legs_3=3)


def column(P=-1500e3, top=80e6, bottom=-80e6, L=3000.0, rebar=COL, V2=0.0, V3=0.0, **kw):
    ends = [(x, {"P": P, "M3": bottom + (top - bottom) * x / L, "V2": V2, "V3": V3}) for x in (0.0, L / 2, L)]
    return with_forces(ends, rebar, dims=(400.0, 400.0), L=L, **kw)


BRACED = dict(braced_major=True, braced_minor=True)


def test_column_short_and_slender():
    ok = column(L=2500.0, **BRACED)                 # k lu / r = 21.7
    assert all(c.status == PASS for c in ok.values()) and "axial + bending, second order" not in ok
    long = column(L=6500.0, bottom=80e6, **BRACED)["axial + bending, second order"]        # single curvature
    assert long.values["delta 3"] > 1.0 and long.values["limit 3"] == pytest.approx(22.0)
    assert long.ratio > column(L=6500.0, bottom=80e6, beta_dns=0.0, **BRACED)["axial + bending, second order"].ratio
    buckled = column(P=-3000e3, L=14000.0, **BRACED)["second order M3"]
    assert buckled.ratio > 1.0 and "6.6.4.5.2" in buckled.clause


def test_sway_column_needs_the_storey_magnifier():
    r = column()
    assert r["second order M3"].status == NOT_SUPPORTED and "delta_s" in r["second order M3"].reason
    kw = dict(delta_s_major=1.2, delta_s_minor=1.0, gross={"M2": 0.0, "M3": 100e6})
    r = column(**kw)["axial + bending, second order"]
    assert r.values["Mu3"] == pytest.approx(80e6 + 0.2 * 100e6) and r.values["delta 3"] == 1.0
    assert column(**{**kw, "delta_s_major": 1.5})["second order M3"].status == FAIL             # 6.2.5.3
    r = column(P=200e3)                                                                        # tension: no second-order effect
    assert "second order M3" not in r


def test_opposite_sway_and_gravity_moments_are_not_reduced():
    """A cantilever column under two horizontal loads in opposite directions, P-Delta left to delta_s: the sum of the absolute
    moments bounds the sway part, although the moments of the two cases nearly cancel."""
    m = Model("cantilever", units="kN-m")
    m.add_material(Material("C30", 30e6, fc=30e3, fyr=420e3))
    m.add_section(Section.rectangle("C", "C30", 0.4, 0.4, rebar=RebarLayout("column", 0.025, 0.06, 3, 3)))
    m.add_node("1", 0, 0, 0, restraint=(1,) * 6)
    m.add_node("2", 0, 0, 4)
    m.add_frame("1", "1", "2", "C")
    for case, F in (("D", (20.0, 0.0, -500.0)), ("W", (-15.0, 0.0, 0.0))):
        m.add_load_case(case, self_weight=0.0)
        m.add_nodal_load(case, "2", *F)
    m.add_combination("G", {"D": 1.2}, basis=None)
    m.add_combination("U", {"G": 1.0, "W": 1.0}, basis="ASCE7")
    m.set_frame_design("1", FrameDesign(k_major=2.1, k_minor=2.1, delta_s_major=1.1, delta_s_minor=1.1))
    a = Analysis(m).run()
    assert a.base_reaction("U")[2] == pytest.approx(600.0, rel=1e-9) and a.base_reaction("U")[0] == pytest.approx(-9.0, rel=1e-9)
    _, by = checked(a)
    v = by["axial + bending, second order"].values
    big = max(v["Mu2"], v["Mu3"])
    assert big >= (9.0 * 4.0 + 0.1 * (24.0 + 15.0) * 4.0) * 1e6 * (1.0 - 1e-9)


def test_column_shear_and_ties():
    r = column(V2=250e3, **BRACED)
    assert r["shear"].ratio > 0.0 and r["tie limits"].values["s,max"] == pytest.approx(170.0) and r["tie limits"].status == FAIL
    one, both = column(V2=250e3, **BRACED)["shear"].ratio, column(V2=250e3, V3=250e3, **BRACED)["shear"].ratio
    assert both == pytest.approx(2.0 * one / 1.5)                                              # 22.5.1.11
    bare = RebarLayout("column", 25.0, 60.0, 3, 3)
    r = column(V2=250e3, rebar=bare, **BRACED)["ties"]
    assert r.status == NEEDS_STEEL and r.values["asw,req 2"] > 0.0 and "asw,req 3" not in r.values
    # with the needed areas the column passes, also with shear along both axes
    r = column(V2=250e3, V3=250e3, rebar=bare, **BRACED)["ties"].values
    s, area = 100.0, math.pi * 100.0 / 4.0
    legs = max(2, math.ceil(r["asw,req 2"] * s / area))
    dia = 10.0 * math.sqrt(r["asw,req 2"] * s / area / legs)
    given = RebarLayout("column", 25.0, 60.0, 3, 3, tie_diameter=dia, tie_spacing=s, tie_legs_2=legs, tie_legs_3=legs)
    assert column(V2=250e3, V3=250e3, rebar=given, **BRACED)["shear"].ratio == pytest.approx(1.0, abs=1e-6)
    assert column(V2=1500e3, rebar=bare, **BRACED)["shear"].status == FAIL


def test_column_steel_limits_and_interaction():
    thin = RebarLayout("column", 12.0, 60.0, 2, 2)
    assert column(P=-100e3, top=5e6, bottom=5e6, rebar=thin, **BRACED)["longitudinal steel"].status == FAIL
    u = DesignUnits.of("N-mm")
    sts = [StationForces("U", 0.0, np.array([-1500e3, 0, 0, 0, 30e6, 80e6]))]
    md = MemberData("1", 3000.0, u.section(Section.rectangle("S", "M", 400.0, 400.0, rebar=COL)),
                    u.material(Material("M", 30000.0, fc=30.0, fyr=420.0)), FrameDesign(**BRACED), ["U"], sts)
    d = CODE.interaction(md)
    assert max(p[0] for p in d.axis3) <= 0.65 * 0.8 * (0.85 * 30.0 * 160000.0 + 420.0 * 8.0 * 491.0) and d.governing[0] == 1500e3


def test_design_fields_are_saved_and_checked():
    m = beam_model(layout(), delta_s_major=1.2, beta_dns=0.6).model
    back = Model.from_dict(m.to_dict())
    assert back.frame_design["1"] == m.frame_design["1"]
    for kw in (dict(delta_s_major=0.9), dict(delta_s_minor=0.0), dict(beta_dns=1.2)):
        with pytest.raises(ValueError, match=next(iter(kw))):
            m.set_frame_design("1", FrameDesign(**kw))
    assert [beta1(f) for f in (20.0, 28.0, 35.0, 55.0, 60.0)] == pytest.approx([0.85, 0.85, 0.80, 0.85 - 0.05 * 27 / 7, 0.65], rel=1e-9)
