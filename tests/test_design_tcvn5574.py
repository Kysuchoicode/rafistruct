"""TCVN 5574:2018 checks of rectangular beams and columns (roadmap step 13.3).

Published references. TCVN 5574:2018 has the formulas of the Russian SP 63.13330, so Russian examples are used where no Vietnamese one
was found; the strengths printed in each example are given directly, because Rs of A400 is 355 MPa there and 350 MPa in TCVN.

- NUCE: Nguyen Viet Phuong, Vongchith Sykhamphab, Nguyen Truong Thang, "Determination of load bearing capacity of reinforced concrete
  columns using materials' non-linear models of TCVN 5574:2018", Journal of Science and Technology in Civil Engineering (NUCE) 14(3V), 2020,
  pages 93 to 107: example 1, page 103, results in Table 3, page 106.
- Guide: "Guide to the design of concrete and reinforced concrete structures of heavy concrete without prestressed reinforcement"
  (to SP 52-101-2003), TsNIIPromzdaniy and NIIZhB, Moscow, 2005: examples 3, 4, 5 (bending), 12, 13, 17 (shear).
- KGASU: K. A. Fabrichnaya, "Calculation of compressed and tensioned reinforced concrete elements", Kazan State University of
  Architecture and Engineering, 2016 (SP 63.13330.2012): examples 1, 2.1, 2.3.

Left out: example 6 of the Guide uses a rule for x > xi_R h0 that TCVN does not have; Qsw of examples 12 and 17 has a projection below h0,
which TCVN (91) does not allow; the steel areas of KGASU 2.1 and 2.2 do not follow from the numbers printed next to them.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.design import FAIL, NOT_SUPPORTED, PASS, check_members
from rafistruct.design.concrete_grades import CONCRETE_CLASSES, REBAR_GRADES
from rafistruct.design.framework import MemberData, StationForces
from rafistruct.design.rc_section import Strength
from rafistruct.design.results import NEEDS_STEEL
from rafistruct.design.tcvn5574_2018 import (TCVN5574, _Beam, _Column, compressed_depth, inclined_section, moment_resistance, needed_steel, xi_R)
from rafistruct.design.units import DesignUnits


def close(got, ref, tol=0.01):
    assert abs(got / ref - 1.0) <= tol, f"{got} vs {ref}"


# ------------------------------------------------------------------------------------- materials
def test_strengths_follow_from_the_characteristic_values():
    """Table 7 = Table 6 / 1.3 and / 1.5 (6.1.2.2), Table 13 = Table 12 / 1.15 (6.2.2.2), all rounded in the
    code. Rb,n from Table 6. The values of Table 14 are 0.8 Rs up to 300 MPa, as in SP 63.13330; the text of 6.2.2.3 says 0.7 Rs."""
    for (name, c), rbn in zip(CONCRETE_CLASSES.items(), (11.0, 15.0, 18.5, 22.0, 25.5, 29.0, 32.0, 36.0, 39.5, 43.0)):
        assert abs(c.Rb - rbn / 1.3) <= 0.5 and abs(c.Rbt - c.Rbt_ser / 1.5) <= 0.05, name
    for g in REBAR_GRADES.values():
        close(g.Rs, g.Rsn / 1.15, 0.007)
        assert abs(g.Rsw - min(0.8 * g.Rs, 300.0)) <= 5.0 and g.Rsc == min(g.Rs, 400.0)


# ------------------------------------------------------------------------------------- bending of beams
def test_bending_guide():
    close(xi_R(355.0), 0.531, 0.001)                                                # Table 3.2 of the Guide
    x = xi_R(355.0)
    close(x * (1.0 - 0.5 * x), 0.39, 0.002)
    close(moment_resistance(0.0, 2945.0, 0.0, 800.0, 300.0, 730.0, 70.0, 14.5, 355.0, 355.0), 636.8e6, 0.002)      # example 3
    # example 4: alpha_m = 0.544 > alpha_R, both steels are needed; the bars chosen are the next larger ones, 942 and 4021 mm2
    s = needed_steel(780e6, 0.0, 800.0, 300.0, 750.0, 30.0, 8.5, 355.0, 355.0)
    assert 0.9 * 942.0 < s.compression <= 942.0 and 0.9 * 4021.0 < s.tension <= 4021.0
    assert moment_resistance(0.0, 4021.0, 942.0, 800.0, 300.0, 750.0, 30.0, 8.5, 355.0, 355.0) >= 780e6
    # example 5: As = 3054 mm2 with 942 mm2 in compression carries 580 kNm; alpha_m = 0.173
    close((580e6 - 355.0 * 942.0 * 620.0) / (17.0 * 300.0 * 650.0 ** 2), 0.173, 0.002)
    assert moment_resistance(0.0, 3054.0, 942.0, 700.0, 300.0, 650.0, 30.0, 17.0, 355.0, 355.0) >= 580e6


def test_needed_steel_is_what_the_section_needs():
    """Consistency of the two calculations with tension, compression and double reinforcement, with axial force of both signs."""
    kw = dict(h=500.0, b=300.0, h0=450.0, a2=50.0, Rb=13.05, Rs=350.0, Rsc=350.0)
    for M in (40e6, 150e6, 330e6, 450e6):
        for N in (-150e3, 0.0, 150e3):
            s = needed_steel(M, N, **kw)
            close(moment_resistance(N, s.tension, s.compression, **kw), M, 1e-6)
    s = needed_steel(5e6, -200e3, **kw)                                             # tension over the whole section, (54) and (56)
    assert s.tension + s.compression == pytest.approx(200e3 / 350.0) and (s.tension - s.compression) * 350.0 * 200.0 == pytest.approx(5e6)


@pytest.mark.parametrize("N", [1.6e6, 2.0e6, 2.6e6])
def test_small_eccentricity_equilibrium(N):
    """(43) is the equilibrium with the stress of the tension steel Rs (2 (1 - xi) / (1 - xi_R) - 1), SP 63.13330.2012 8.1.18."""
    As, A2, b, h0, Rb, Rs = 760.0, 900.0, 500.0, 350.0, 15.3, 350.0
    x = compressed_depth(N, As, A2, b, h0, Rb, Rs, Rs)
    assert x > xi_R(Rs) * h0
    sigma = Rs * (2.0 * (1.0 - x / h0) / (1.0 - xi_R(Rs)) - 1.0)
    assert Rb * b * x + Rs * A2 - sigma * As == pytest.approx(N, rel=1e-9)


# ------------------------------------------------------------------------------------- shear
def test_shear_guide():
    code = TCVN5574(gamma_b1=1.0)
    g = code.data(350.0, 85.0, "B15", "CB400-V")
    close(code.shear(g, 1.0, 315.0, 85.0, 1.0).strut, 68276.0, 0.001)               # example 12
    qsw = 170.0 * 101.0 / 150.0                                                     # example 13, B25
    close(qsw, 114.5, 0.001)
    Qb, Qsw = inclined_section(1.0 * 370.0, 1.05, 200.0, 370.0, qsw)
    close(Qb * 370.0, 4.312e7, 0.001)                                               # Mb = 1.5 Rbt b h0^2
    close(inclined_section(1161.0, 1.05, 200.0, 370.0, qsw)[1], 63548.0, 0.001)
    # Qb = 37.14 kN is printed for C = 1161 mm; the lower limit 0.5 Rbt b h0 of (90) is 38.85 kN
    assert inclined_section(1161.0, 1.05, 200.0, 370.0, qsw)[0] == pytest.approx(38850.0)
    close(inclined_section(469.0, 0.75, 200.0, 478.0, 85.85)[0], 109.6e3, 0.001)    # example 17


def test_worst_projection_and_needed_stirrups():
    """The resistance is the least over all projections, and the needed stirrups have the resistance asked for."""
    code = TCVN5574(gamma_b1=1.0)
    g = code.data(400.0, 200.0, "B25", "CB400-V", "CB240-T")
    h0 = 370.0
    for asw in (0.1, 0.4, 0.7, 2.0):
        for n in (0.7, 1.0, 1.25):
            s = code.shear(g, 1.0, h0, 200.0, n, asw)
            scan = min(sum(inclined_section(c, 1.05, 200.0, h0, 170.0 * asw, n)) for c in np.linspace(h0, 4.0 * h0, 3001))
            assert s.Q == pytest.approx(scan, rel=1e-6)
    for Q in (45e3, 90e3, 200e3):
        a = code.needed_ties(g, Q, h0, 200.0, 1.0)
        s = code.shear(g, Q, h0, 200.0, 1.0, a)
        assert s.Q >= Q * (1.0 - 1e-9) and (s.Q == pytest.approx(Q) or a == pytest.approx(0.25 * 1.05 * 200.0 / 170.0))
    assert code.needed_ties(g, 38.8e3, h0, 200.0, 1.0) == 0.0
    # stirrups too far apart do not count: 10.3.4.3 (0.5 h0) and (98)
    assert code.shear(g, 60e3, h0, 200.0, 1.0, 0.7, 186.0).qsw == 0.0 and code.shear(g, 60e3, h0, 200.0, 1.0, 0.7, 184.0).qsw > 0.0
    Q = 200e3
    assert code.spacing(g, Q, h0, 200.0, 1.0) == pytest.approx(1.05 * 200.0 * h0 ** 2 / Q)


def test_axial_force_in_shear():
    """8.1.3.3.2 at the ends of its ranges."""
    code = TCVN5574(gamma_b1=1.0)
    g = code.data(400.0, 200.0, "B25", "CB400-V")
    A = 400.0 * 200.0
    for s, n in ((0.0, 1.0), (0.25, 1.25), (0.5, 1.25), (0.75, 1.25), (0.9, 0.5), (1.0, 0.0)):
        assert code.phi_n(g, s * 14.5 * A) == pytest.approx(n)
    assert code.phi_n(g, -1.05 * A) == pytest.approx(0.5)


# ------------------------------------------------------------------------------------- columns
def column(h, b, concrete, steel, rebar, code=None, L=3000.0, **design):
    u = DesignUnits.of("N-mm")
    sec = Section.rectangle("C", "M", h, b, rebar=rebar)
    mat = Material("M", 30000.0, concrete_class=concrete, rebar_grade=steel)
    code = code or TCVN5574()
    md = MemberData("1", L, u.section(sec), u.material(mat), FrameDesign(**design), ["U"])
    g, kind, reason = code._inputs(md)
    assert kind == "column", reason
    return _Column(code, md, g)


@pytest.mark.parametrize("N, M", [(0.0, 82.37), (265.76, 119.05), (401.44, 127.40), (620.98, 117.80), (838.13, 91.76), (1071.10, 60.46)])
def test_nonlinear_model_nuce_example_1(N, M):
    """220 x 400 mm, B20, 6 bars 20 mm CB300-V, cover 25 mm to the bars, two-line diagram, no working condition factors: Mx of Table 3."""
    c = column(400.0, 220.0, "B20", "CB300-V", RebarLayout("column", 20.0, 35.0, 2, 3), TCVN5574(1.0, 1.0))
    close(c.strength.ratio(N * 1e3, 0.0, M * 1e6)[0], 1.0)


def test_nonlinear_model_against_fibres():
    """Independent sum over small fibres with the strains of 8.1.2.7.11 for bending about both axes, also with the whole section compressed
    (86) and with the strain of the bars at 0.025."""
    c = column(500.0, 300.0, "B30", "CB500-V", RebarLayout("column", 25.0, 45.0, 4, 3), TCVN5574(1.0, 1.0))
    n = 500
    y = (np.arange(n) + 0.5) / n - 0.5
    Y, Z = np.meshgrid(y * 500.0, y * 300.0, indexing="ij")
    for theta, x in ((0.4, 15.0), (0.4, 200.0), (1.1, 330.0), (0.8, 900.0)):
        cs, sn = math.cos(theta), math.sin(theta)
        H = 500.0 * cs + 300.0 * sn
        top = H / 2.0
        eps = 0.0035 if x <= H else 0.0035 - (0.0035 - 0.002) * (x - H) / x         # (86): eps_1 / eps_2 = (x - H) / x
        far = max(top - x - 0.0, 0.0) and max(-(cs * b.y2 + sn * b.y3) for b in c.bars) + top - x
        k = min(eps / x, 0.025 / far if far > 0.0 else math.inf)
        strain = lambda u: k * (u - top + x)
        stress = lambda e: 17.0 * np.clip(e / 0.0015, 0.0, 1.0)
        f = stress(strain(cs * Y + sn * Z)) * 500.0 * 300.0 / n ** 2
        N, M3, M2 = f.sum(), (f * Y).sum(), (f * Z).sum()
        for b in c.bars:
            e = strain(cs * b.y2 + sn * b.y3)
            F = (max(-435.0, min(400.0, 2e5 * e)) - float(stress(e))) * b.area
            N, M3, M2 = N + F, M3 + F * b.y2, M2 + F * b.y3
        p = c.section.point(theta, x)
        assert (p.N, p.M2, p.M3) == pytest.approx((N, M2, M3), rel=2e-3)
    assert c.section.squash.N == pytest.approx(17.0 * 150000.0 + (400.0 - 17.0) * c.As)


def test_second_order_kgasu():
    """Example 2.3: 400 x 400 mm, 8 bars 16 mm, B30, l0 = 0.7 x 4450 = 3115 mm, N = 401 kN, M = 53 and 51 kNm, phi_L = 2: ea = 13.33 mm,
    Ncr = 13340 and 13480 kN, eta = 1.03 and 1.031. Example 2.1: M1 = 400 and M1l = 322 kNm: phi_L = 1.805, kb = 0.184."""
    c = column(400.0, 400.0, "B30", "CB400-V", RebarLayout("column", 16.0, 30.0, 3, 3), L=4450.0, k_major=0.7, k_minor=0.7)
    for axis, e0, Ncr, eta in (("3", 132.17, 13340e3, 1.03), ("2", 127.82, 13480e3, 1.031)):       # printed e0 = M / N
        s = c.second_order(axis, 401e3, 401e3 * e0)
        close(s.L0, 3115.0, 1e-6)
        close(s.ea, 13.33, 0.001)
        close(s.Ncr, Ncr, 0.003)
        close(s.eta, eta, 0.002)
    assert c.second_order("3", 401e3, 0.0).e0 == pytest.approx(400.0 / 30.0)
    phi_L = column(400.0, 500.0, "B30", "CB400-V", RebarLayout("column", 22.0, 50.0, 2, 2), long_term_share=322.0 / 400.0).phi_L
    close(phi_L, 1.805, 0.001)
    _, D = TCVN5574.critical_force(1.0, 1.0, 0.0, 1.0, 400.0, 50.0, phi_L)
    close(D, 0.184, 0.005)


def test_accidental_eccentricity():
    e = TCVN5574.accidental_eccentricity                                            # 8.1.2.2.4
    assert e(9000.0, 300.0) == 15.0 and e(3000.0, 600.0) == 20.0
    assert e(3000.0, 300.0) == 10.0                                                 # KGASU example 1


# ------------------------------------------------------------------------------------- whole members
def with_forces(md_forces, rebar=None, dims=(550.0, 250.0), L=6000.0, concrete="B25", steel="CB400-V", ties="CB240-T", code=None, **design):
    u = DesignUnits.of("N-mm")
    rebar = rebar or RebarLayout("beam", 20.0, cover_top=50.0, cover_bottom=50.0)
    mat = Material("M", 30000.0, concrete_class=concrete, rebar_grade=steel, tie_grade=ties)
    sts = [StationForces("U", x, np.array([f.get(k, 0.0) for k in ("P", "V2", "V3", "T", "M2", "M3")])) for x, f in md_forces]
    md = MemberData("1", L, u.section(Section.rectangle("S", "M", *dims, rebar=rebar)), u.material(mat), FrameDesign(**design), ["U"], sts)
    return {c.name: c for c in (code or TCVN5574()).check_member(md)}


def beam_model(rebar, q=30.0, L=6.0, **design):
    m = Model("beam", units="kN-m")
    m.add_material(Material("B25", 30e6, concrete_class="B25", rebar_grade="CB400-V", tie_grade="CB240-T"))
    m.add_section(Section.rectangle("B", "B25", 0.55, 0.25, rebar=rebar))
    m.add_node("1", 0, 0, 0, restraint=(1, 1, 1, 1, 0, 0))
    m.add_node("2", L, 0, 0, restraint=(0, 1, 1, 0, 0, 0))
    m.add_frame("1", "1", "2", "B")
    m.add_load_case("G", self_weight=0.0)
    m.add_distributed_load("G", "1", "gravity", q)
    m.add_combination("ULS", {"G": 1.0}, basis="TCVN2737")
    if design:
        m.set_frame_design("1", FrameDesign(**design))
    a = Analysis(m).run()
    assert a.base_reaction("G")[2] == pytest.approx(q * L, rel=1e-9)
    return a


GIVEN = dict(bottom_i=760e-6, bottom_m=1140e-6, bottom_j=760e-6, tie_diameter=0.008, tie_spacing=0.15, tie_legs_2=2)


def layout(**kw):
    return RebarLayout("beam", 0.02, cover_top=0.05, cover_bottom=0.05, **kw)


def test_beam_without_and_with_given_steel():
    """M = 135 kNm: As from (34), (35) by hand with Rb = 0.9 x 14.5 MPa."""
    m = check_members(beam_model(layout()), TCVN5574()).members["1"]
    assert m.status == NEEDS_STEEL and m.ratio is None
    by = {c.name: c for c in m.checks}
    x = 500.0 * (1.0 - math.sqrt(1.0 - 2.0 * 135e6 / (13.05 * 250.0 * 500.0 ** 2)))
    close(by["bottom steel"].values["As,req m"], 13.05 * 250.0 * x / 350.0, 1e-6)
    assert "top steel" not in by and by["stirrups"].values["s,max"] == pytest.approx(250.0)
    m = check_members(beam_model(layout(**GIVEN)), TCVN5574()).members["1"]
    assert m.status == PASS, [(c.name, c.ratio, c.reason) for c in m.checks]
    by = {c.name: c for c in m.checks}
    assert by["stirrup limits"].ratio == pytest.approx(0.75)                       # 6 mm of 8 mm, 10.3.4.2
    for change, name in ((dict(bottom_m=700e-6), "bending M3, bottom steel"), (dict(bottom_i=250e-6), "bending M3, bottom steel"),
                         (dict(tie_spacing=0.30), "shear V2"), (dict(tie_diameter=0.005), None)):
        m = check_members(beam_model(layout(**{**GIVEN, **change})), TCVN5574()).members["1"]
        assert m.status == (NOT_SUPPORTED if name is None else FAIL), change
        assert name is None or m.governing.name == name or change == dict(tie_spacing=0.30)
    m = check_members(beam_model(layout(), q=360.0, L=3.0), TCVN5574()).members["1"]
    assert m.status == FAIL and m.governing.clause.endswith("(88)")


def test_least_steel_of_beams():
    """10.3.3.1 and 8.1.2.1.3: 0.1 %, and 15 % more steel below the cracking moment 1.3 b h^2 / 6 Rbt,ser (25.4 kNm)."""
    code = TCVN5574()
    md = MemberData("1", 6000.0, section=DesignUnits.of("N-mm").section(
        Section.rectangle("S", "M", 550.0, 250.0, rebar=RebarLayout("beam", 20.0, cover_top=50.0, cover_bottom=50.0))),
        material={}, design=FrameDesign(), combinations=["U"])
    b = _Beam(code, md, code.data(550.0, 250.0, "B25", "CB400-V"))
    Mcrc = 1.3 * 250.0 * 550.0 ** 2 / 6.0 * 1.55
    crack = b.steel(Mcrc, 0.0, 500.0, 50.0).tension
    assert b.least(500.0, crack * 1.01) == pytest.approx(125.0)
    assert b.least(500.0, crack * 0.95) == pytest.approx(crack)
    assert b.least(500.0, crack * 0.8) == pytest.approx(0.92 * crack)
    assert b.least(500.0, 10.0) == pytest.approx(125.0)


def test_outside_the_scope():
    ns = lambda c: c.status == NOT_SUPPORTED and c.ratio is None and c.reason
    f = {"M3": 100e6, "V2": 50e3}
    assert ns(with_forces([(0, f), (6000, {**f, "P": -500e3})])["axial force"])
    assert ns(with_forces([(0, f), (6000, {**f, "M2": 20e6})])["bending M2"])
    assert ns(with_forces([(0, f), (6000, {**f, "V3": 40e3})])["shear V3"])
    assert ns(with_forces([(0, f), (6000, {**f, "T": 5e6})])["torsion"])
    assert with_forces([(0, f), (6000, {**f, "T": 1e6})])["torsion"].ratio < 1.0
    left_out = with_forces([(0, f), (6000, {**f, "T": 5e6})], compatibility_torsion=True)
    assert "torsion" not in left_out and all("torsion left out" in c.clause for c in left_out.values())
    assert ns(with_forces([(0, f), (6000, {**f, "P": 200e3})])["shear"])            # mean tension above Rbt
    for kw in (dict(concrete=None), dict(concrete="B70"), dict(steel="CB600-V"), dict(member_type="column")):
        assert ns(with_forces([(0, f)], **kw)["section"])


COL = RebarLayout("column", 20.0, 45.0, 3, 3)
TIES = dict(tie_diameter=8.0, tie_spacing=150.0, tie_legs_2=2, tie_legs_3=2)


def test_column_member():
    r = with_forces([(0, {"P": -1000e3}), (3000, {"P": -1000e3})], COL, (400.0, 400.0), L=3000.0)
    v = r["axial + bending"].values
    e = 400.0 / 30.0 * v["eta 3"]                                                   # ea about both axes, 8.1.2.2.4
    assert v["M2"] == pytest.approx(1000e3 * e) and v["M3"] == pytest.approx(1000e3 * e) and v["eta 3"] > 1.0
    assert v["Rb"] == pytest.approx(14.5 * 0.9 * 0.85) and v["phi_L"] == 2.0
    assert r["ties"].status == NEEDS_STEEL and r["ties"].values["s,max"] == pytest.approx(0.75 * 355.0)
    assert "k = 1" in r["axial + bending"].clause
    f = {"P": -1000e3, "M3": 60e6, "M2": 20e6, "V2": 60e3, "V3": 20e3}
    r = with_forces([(0, f), (3000, f)], RebarLayout("column", 20.0, 45.0, 3, 3, **TIES), (400.0, 400.0), L=3000.0, braced_major=True, braced_minor=True)
    assert all(c.status == PASS for c in r.values()), {k: (c.ratio, c.reason) for k, c in r.items()}
    assert "k = 1" not in r["axial + bending"].clause
    s = r["shear"].values
    assert r["shear"].ratio == pytest.approx(60e3 / max(s["Qb V2"], s["Qb + Qsw V2"]) + 20e3 / max(s["Qb V3"], s["Qb + Qsw V3"]))


def test_column_that_buckles_fails():
    f = {"P": -1500e3}
    r = with_forces([(0, f), (9000, f)], RebarLayout("column", 16.0, 40.0, 2, 2, **TIES), (250.0, 250.0), L=9000.0)
    assert r["critical force, axis 3"].status == FAIL and r["slenderness, axis 3"].status == FAIL and "axial + bending" not in r
    assert r["longitudinal steel"].values["As,min"] == pytest.approx(0.005 * 250.0 ** 2)       # L0 / h above 25, 10.3.3.1


def test_column_ties_that_are_needed():
    """The ties that are asked for carry both shear forces together."""
    f = {"P": -200e3, "M3": 50e6, "V2": 130e3, "V3": 90e3}
    need = with_forces([(0, f), (3000, f)], COL, (400.0, 400.0), L=3000.0)["ties"]
    a2, a3, s = need.values["asw,req 2"], need.values["asw,req 3"], need.values["s,max"]
    code = TCVN5574()
    g = code.data(400.0, 400.0, "B25", "CB400-V", "CB240-T", column=True)
    n = code.phi_n(g, 200e3, COL.n_bars_2 and 8 * math.pi * 100.0)
    total = sum(Q / code.shear(g, Q, 355.0, 400.0, n, a, s).design for Q, a in ((130e3, a2), (90e3, a3)))
    assert total <= 1.0 + 1e-9


def test_tension_column():
    f = {"P": 100e3, "M3": 20e6}
    r = with_forces([(0, f), (3000, f)], RebarLayout("column", 20.0, 45.0, 3, 3, **TIES), (400.0, 400.0), L=3000.0)
    assert r["axial + bending"].status == PASS and "slenderness, axis 3" not in r
    r = with_forces([(0, {"P": 1.0e6}), (3000, {"P": 1.0e6})], RebarLayout("column", 20.0, 45.0, 3, 3, **TIES), (400.0, 400.0), L=3000.0)
    assert r["shear"].status == NOT_SUPPORTED


def test_column_model_and_interaction():
    """Column under axial force and a horizontal load, from the analysis; the curves contain the governing forces."""
    m = Model("column", units="kN-m")
    m.add_material(Material("B30", 32.5e6, concrete_class="B30", rebar_grade="CB400-V"))
    m.add_section(Section.rectangle("C", "B30", 0.4, 0.4, rebar=RebarLayout(
        "column", 0.022, 0.05, 3, 3, tie_diameter=0.008, tie_spacing=0.15, tie_legs_2=2, tie_legs_3=2)))
    m.add_node("1", 0, 0, 0, restraint=(1,) * 6)
    m.add_node("2", 0, 0, 3.0)
    m.add_frame("1", "1", "2", "C")
    m.add_load_case("G", self_weight=0.0)
    m.add_nodal_load("G", "2", FX=30.0, FZ=-800.0)
    m.add_combination("U", {"G": 1.0}, basis="TCVN2737")
    m.set_frame_design("1", FrameDesign(k_major=2.0, k_minor=2.0, long_term_share=0.7))
    a = Analysis(m).run()
    assert a.base_reaction("G")[:3] == pytest.approx([-30.0, 0.0, 800.0], rel=1e-9, abs=1e-9)
    r = check_members(a, TCVN5574()).members["1"]
    assert r.status == PASS, [(c.name, c.ratio, c.reason) for c in r.checks]
    v = next(c for c in r.checks if c.name == "axial + bending").values
    ea = 400.0 / 30.0                                                               # added: a cantilever is statically determinate, 8.1.2.2.4
    assert sorted((v["M2"] / v["eta 2"], v["M3"] / v["eta 3"])) == pytest.approx([800e3 * ea, 90e6 + 800e3 * ea])
    back = Model.from_dict(m.to_dict())
    assert back.materials["B30"].concrete_class == "B30" and back.frame_design["1"].long_term_share == 0.7


def test_parameters():
    for kw in (dict(gamma_b1=0.0), dict(gamma_b1=1.1), dict(gamma_b3=True), dict(gamma_b3="x")):
        with pytest.raises(ValueError, match="gamma_b"):
            TCVN5574(**kw)
    with pytest.raises(ValueError, match="long_term_share"):
        FrameDesign(long_term_share=1.2).check("1")
    with pytest.raises(ValueError, match="rebar_grade"):
        Material("M", 1.0, rebar_grade=" ")
