"""EN 1992-1-1:2004+A1:2014 checks of rectangular beams and columns (roadmap steps 3.5 and 3.6).

Published references:

- JRC: Biasioli et al., "Eurocode 2: Background & Applications. Design of Concrete Buildings. Worked examples",
  JRC Scientific and Policy Report EUR 26566 EN, 2014 (alpha_cc = 1.0, C25/30 beams, C30/37 columns, B500).
- CSI: Computers and Structures Inc., Software Verification, "EN 2-2004 Example 001, Shear and flexural
  reinforcement design of a singly reinforced rectangular beam" (independent hand calculation of the document).
- ECP: European Concrete Platform, "Eurocode 2 Worked Examples", May 2008, examples 6.1 (page 6-1) and 6.4
  (page 6-5). alpha_cc = 0.85 and nu_1 = 0.7 (1 - fck / 250), an earlier value than that of the 2010 text.
- Toniolo: G. Toniolo, M. di Prisco, "Reinforced Concrete Design to Eurocode 2", Springer, 2017 (fcd = 14.2 MPa,
  fyd = 391 MPa, Es = 205000 MPa). The concrete displaced by the bars is not subtracted there.
- Eurocodes Plus: S. Bhattacharya, S. Jalbi, "Worked example for Eurocode 2" (University of Surrey), column X.

Some printed results do not follow from the numbers printed next to them; they are named where they are left out.
"""
import math

import numpy as np
import pytest

from rafistruct import Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.design import FAIL, NOT_SUPPORTED, PASS, DesignReport, check_members, summary_rows, to_html
from rafistruct.design.ec2 import EC2, _Column
from rafistruct.design.framework import MemberData, StationForces, design_combinations, member_data
from rafistruct.design.rc_member import required_steel
from rafistruct.design.rc_section import Bar, Interaction, RCSection, StressBlock, Strength, column_bars
from rafistruct.design.results import NEEDS_STEEL
from rafistruct.design.units import DesignUnits
from rafistruct.nonprismatic import Segment

XI_LIM = (1.0 - 0.44) / 1.25          # 5.5(4) (5.10a), delta = 1


def close(got, ref, tol=0.01):
    assert abs(got / ref - 1.0) <= tol, f"{got} vs {ref}"


# ------------------------------------------------------------------------------------- bending of beams
@pytest.mark.parametrize("M, h, b, d, fck, fyk, As", [
    (165e6, 550.0, 230.0, 490.0, 30.0, 460.0, 916.0),       # CSI Example 001
    (89.3e6, 400.0, 2611.2, 372.0, 25.0, 500.0, 556.0),     # JRC 3.2.1.3, page 57, the flange is wide enough
    (132.9e6, 400.0, 250.0, 372.0, 25.0, 500.0, 947.0),     # JRC 3.2.1.3, page 58, at the support
])
def test_required_tension_steel(M, h, b, d, fck, fyk, As):
    g = EC2(gamma_s=1.15).data(h, b, fck, fyk)
    s = required_steel(M, 0.0, h, b, d, h - d, StressBlock(g.fcd, 0.8, 0.0035, g.fyd, 2e5), XI_LIM)
    close(s.tension, As, 0.002)
    assert s.compression == 0.0


def test_limit_of_singly_reinforced_section():
    """JRC page 57: compression steel is needed above K = 0.295 (x/d = 0.45)."""
    g = EC2().data(400.0, 250.0, 25.0, 500.0)
    k = lambda K: required_steel(K * 250 * 372 ** 2 * g.fcd, 0.0, 400.0, 250.0, 372.0, 28.0, StressBlock(g.fcd, 0.8, 0.0035, g.fyd, 2e5), XI_LIM)
    assert k(0.292).compression == 0.0 and k(0.297).compression > 0.0


@pytest.mark.parametrize("b, h, d, As, As2, MRd", [
    (400.0, 550.0, 500.0, 1206.0, 0.0, 216.0),     # 4.4.3 section 2, page 330
    (400.0, 550.0, 500.0, 804.0, 0.0, 148.38),     # 4.4.3 section 1, page 331
    (1400.0, 240.0, 200.0, 3418.0, 2212.0, 229.53),   # 5.4.2 section 2, page 415, compression steel is elastic
])
def test_moment_resistance_toniolo(b, h, d, As, As2, MRd):
    """The sections 1 and a of 5.4.2 are left out: the printed terms give 149.8 and not 151.49 kNm (22.12 cm2 x 391 x
    18.02 cm = 155.9), and x = 4.24 cm and not 4.47 cm."""
    bars = [Bar(h / 2 - d, 0.0, As)] + ([Bar(h / 2 - 40.0, 0.0, As2)] if As2 else [])
    s = Strength(RCSection(h, b, tuple(bars), StressBlock(14.2, 0.8, 0.0035, 391.0, 205000.0, net_bars=False)))
    close(s.moment_at(0.0, 0.0).M3, MRd * 1e6, 0.002)


def test_required_steel_is_what_the_section_needs():
    """Consistency of the two calculations: a section with the needed areas has the resistance asked for (tension,
    compression and double reinforcement, with axial force)."""
    g = EC2().data(500.0, 300.0, 30.0, 500.0)
    for M in (40e6, 150e6, 330e6, 450e6):
        for N in (-150e3, 0.0, 200e3):
            r = required_steel(M, N, 500.0, 300.0, 450.0, 50.0, StressBlock(g.fcd, 0.8, 0.0035, g.fyd, 2e5), XI_LIM)
            bars = tuple(Bar(y, 0.0, a) for y, a in ((-200.0, r.tension), (200.0, r.compression)) if a > 0.0)
            s = Strength(RCSection(500.0, 300.0, bars, StressBlock(g.fcd, 0.8, 0.0035, g.fyd, 2e5)))
            if r.tension > 0.0:
                close(s.moment_at(N, 0.0).M3, M, 1e-6)
            else:
                assert s.moment_at(N, 0.0).M3 > M


# ------------------------------------------------------------------------------------- shear
@pytest.mark.parametrize("b, d, Asl, VRdc", [
    (250.0, 372.0, 565.0, 47.90),                        # JRC 3.2.1.4, page 59
    (240.0, 190.0, 0.02 * 240 * 190, 40.2),              # JRC 3.2.3 lightweight slab ribs, equation after (3.12)
])
def test_shear_without_stirrups(b, d, Asl, VRdc):
    """ECP example 6.7 (VRd,c = 82.0 kN) is left out: it uses k = 1.63 for d = 450 mm, and 1 + sqrt(200/450) = 1.667."""
    e = EC2()
    close(e.shear(e.data(d + 30.0, b, 25.0, 500.0), 1.0, d, b, 0.9 * d, Asl).VRdc, VRdc * 1e3, 0.003)


def test_shear_with_stirrups_jrc_and_csi():
    """JRC page 60: 317 mm2/m, VRd,max = 259.8 kN and 200 mm2/m at least. CSI Example 001: 249.5 mm2/m."""
    e = EC2()
    g = e.data(400.0, 250.0, 25.0, 500.0)
    s = e.shear(g, 115.52e3, 372.0, 250.0, 0.9 * 372.0, 565.0)
    assert s.cot_theta == 2.5
    close(s.VRdmax, 259.8e3, 0.001)
    close(115.52e3 / (0.9 * 372.0 * g.fywd * s.cot_theta) * 1e3, 317.0, 0.002)
    close(e.rho_w_min(g) * 250.0 * 1e3, 200.0, 0.001)
    g = e.data(550.0, 230.0, 30.0, 460.0)
    s = e.shear(g, 110e3, 490.0, 230.0, 0.9 * 490.0, 0.0)
    close(110e3 / (0.9 * 490.0 * g.fywd * s.cot_theta) * 1e3, 249.5, 0.001)


@pytest.mark.parametrize("fyk, cot, VRd", [(450.0, 1.29, 380.0), (500.0, 1.18, 387.0)])
def test_strut_angle_of_given_stirrups(fyk, cot, VRd):
    """ECP examples 6.4 and 6.4b: bw = 150 mm, d = 550 mm, z = 500 mm, two legs of 12 mm (226 mm2) every 150 mm, C30/37."""
    e = EC2(alpha_cc=0.85, nu=0.7)
    s = e.shear(e.data(600.0, 150.0, 30.0, fyk), 1.0, 550.0, 150.0, 500.0, 0.0, 0.0, 226.0 / 150.0)
    close(s.cot_theta, cot, 0.005)
    close(s.VRd, VRd * 1e3, 0.002)


# ------------------------------------------------------------------------------------- axial force with bending
@pytest.mark.parametrize("N, x, MRd", [(600.0, 105.0, 2031.0), (2000.0, 294.0, 2524.0), (5000.0, 666.0, 2606.0)])
def test_interaction_ecp(N, x, MRd):
    """ECP example 6.1, table 6.2: 500 x 1000 mm, d = 950 mm, 5000 mm2 on each face (the area follows from the printed
    NRd4 = 12410 kN), fcd = 17 MPa, fyd = 391 MPa. The fourth row (N = 10000 kN) is an approximation of the book."""
    s = Strength(RCSection(1000.0, 500.0, (Bar(-450.0, 0.0, 5000.0), Bar(450.0, 0.0, 5000.0)),
                           StressBlock(17.0, 0.8, 0.0035, 450.0 / 1.15, 2e5, eps_c=0.00175, net_bars=False)))
    p = s.moment_at(N * 1e3, 0.0)
    close(p.c, x, 0.005)
    close(p.M3, MRd * 1e6, 0.003)


@pytest.mark.parametrize("N, MRd", [(436.0, 68.0), (711.0, 81.5)])
def test_interaction_toniolo(N, MRd):
    """6.4.3, table on page 506, column 300 x 400 mm with mechanical ratio 0.0516 on each face, 40 mm to the bars.
    Of the lower storeys the printed MRd does not follow from the printed terms (first storey: 77.4 and not 82.0 kNm)."""
    A = 0.0516 * 14.2 * 300.0 * 400.0 / 391.0
    s = Strength(RCSection(300.0, 400.0, (Bar(-110.0, 0.0, A), Bar(110.0, 0.0, A)),
                           StressBlock(14.2, 0.8, 0.0035, 391.0, 205000.0, net_bars=False)))
    close(s.moment_at(N * 1e3, 0.0).M3, MRd * 1e6, 0.002)


def test_biaxial_point_toniolo():
    """6.2.3, pages 465 to 467: four bars, omega_t = 0.40, covers 0.10 a and 0.15 b, neutral axis through 0.9 a and 1.5 b.
    nu = 0.4609, mu_z = 0.093. The printed sum for mu_y has an error: its terms -0.1037 + 0.0005 - 0.0100 - 0.0059 + 0.0166 +
    0.0900 give -0.0125 and not -0.0133, so mu_y = -0.0125 + 0.4609 / 2 = 0.218 and not 0.221 as printed."""
    a = 1000.0
    bars = tuple(Bar(p, q, 0.1 * a * a / 400.0) for p in (-400.0, 400.0) for q in (-350.0, 350.0))
    s = RCSection(a, a, bars, StressBlock(1.0, 0.8, 0.0035, 400.0, 400.0 / 0.0019, net_bars=False))
    p = s.point(math.atan2(1 / 1.5, 1 / 0.9), a / math.hypot(1 / 0.9, 1 / 1.5))
    close(p.N / a ** 2, 0.4609, 0.0005)
    close(p.M2 / a ** 3, 0.093, 0.004)
    close(p.M3 / a ** 3, 0.4609 / 2 - 0.0125, 0.002)


@pytest.mark.parametrize("nu, alpha", [(0.10, 2.620), (0.20, 1.978), (0.40, 1.599), (0.50, 1.549), (0.70, 1.627)])
def test_biaxial_concrete_toniolo_table(nu, alpha):
    """Table 6.10, page 528, first column (concrete alone, parabola-rectangle): square section, resistance about the
    diagonal MRk = sqrt(2) 2^(-1/alpha) MRy. The columns with bars are fitted by the book to within 2.1 % for all its
    sections and are not used."""
    s = Strength(RCSection(500.0, 500.0, (Bar(0.0, 0.0, 1e-6),), StressBlock(20.0, 1.0, 0.0035, 435.0, 2e5, eps_c=0.002, parabola=0.002)))
    N = nu * 20.0 * 500.0 ** 2
    p = s.moment_at(N, math.pi / 4)
    close(math.hypot(p.M2, p.M3), math.sqrt(2.0) * 2.0 ** (-1.0 / alpha) * s.moment_at(N, 0.0).M3, 0.008)


def test_parabola_integral_closed_form():
    """Full parabola-rectangle over a compressed rectangle: resultant 17/21 fcd b x (0.8095) at 0.4160 x from the edge
    (EN 1992-1-1 3.1.7(1) with n = 2, eps_c2 / eps_cu2 = 4/7: area 1 - 4/21, centroid 99/238)."""
    s = RCSection(600.0, 300.0, (Bar(-250.0, 0.0, 1e-9),), StressBlock(20.0, 1.0, 0.0035, 435.0, 2e5, eps_c=0.002, parabola=0.002))
    p = s.point(0.0, 400.0)
    assert p.N == pytest.approx(17.0 / 21.0 * 20.0 * 300.0 * 400.0, rel=1e-6)
    assert p.M3 / p.N == pytest.approx(300.0 - 99.0 / 238.0 * 400.0, rel=1e-6)


def test_ratio_follows_the_ray():
    """Points of the surface scaled by f have the ratio f, also with the cap on the axial force."""
    s = Strength(RCSection(600.0, 400.0, tuple(column_bars(600.0, 400.0, 50.0, 4, 3, 25.0)),
                           StressBlock(20.0, 1.0, 0.0035, 435.0, 2e5, eps_c=0.002, parabola=0.002)))
    rng = np.random.default_rng(3)
    rows, want = [], []
    for _ in range(25):
        t = rng.uniform(0.0, 2.0 * math.pi)
        p, f = s.point(t, rng.uniform(0.1, 1.5) * 600.0), rng.uniform(0.3, 2.0)
        rows.append([f * v for v in p[:3]])
        want.append(f)
        assert s.ratio(*rows[-1])[0] == pytest.approx(f, rel=1e-8)
    assert np.abs(s.estimate(np.array(rows)) / want - 1.0).max() < 0.015
    assert s.ratio(s.squash.N / 2, 0.0, 0.0)[0] == pytest.approx(0.5)
    assert s.ratio(s.tension.N / 4, 0.0, 0.0)[0] == pytest.approx(0.25)


# ------------------------------------------------------------------------------------- slenderness, 5.8
def _column(h, L, fck, As_ratio=None, bars=None, **design):
    """Checker of a square column of B500 with bars on the faces across axis 2."""
    u = DesignUnits.of("N-mm")
    dia = 20.0
    if As_ratio is not None:                   # four bars with the given total mechanical ratio
        fcd = design.pop("fcd")
        dia = math.sqrt(As_ratio * h * h * fcd / (500.0 / 1.15) / math.pi)
    c = design.pop("cover", 50.0)
    sec = Section.rectangle("C", "M", h, h, rebar=RebarLayout("column", dia, c, 2, 2))
    e = design.pop("code", EC2())
    md = MemberData("1", L, u.section(sec), u.material(Material("M", 30000.0, fc=fck, fyr=500.0)), FrameDesign(**design), ["U"])
    g = e.data(h, h, fck, 500.0)
    return _Column(e, md, g)


def test_slenderness_eurocodes_plus():
    """Column X, pages 13 to 18: 300 x 300 mm, fck = 32, alpha_cc = 0.85, l0 = 2.1 m, NEd = 2000 kN, first order moments 40.5 and
    -40.5 kNm: ei = 5.25 mm, n = 1.225, lambda = 24.13, lambda_lim = 22.12 with A = 0.7 and B = 1.1 (omega = 0.105), K_phi = 1.55 for
    phi_ef = 1.56, K_r = 0.27 for omega = 0.537, e2 = 3.4 mm. The book takes Es = 210000 MPa: e2 is compared for that value.
    It also writes C = 1 + 30/51 where 5.8.3.1(1) has 1.7 - rm = 1.7 + 30/51, so lambda_lim is compared for its C."""
    e = EC2(alpha_cc=0.85)
    fcd = 0.85 * 32.0 / 1.5
    kw = dict(fcd=fcd, code=e, k_major=0.6, braced_major=True)
    s = _column(300.0, 3500.0, 32.0, 0.105, **kw).slenderness("3", 2e6, -40.5e6, 40.5e6, False)
    close(s.ei, 5.25)
    close(s.lam, 24.13)
    close(s.lam_lim * (1.0 + 30.0 / 51.0) / (1.7 + 30.0 / 51.0), 22.12)
    close(s.M02, 51e6)
    s = _column(300.0, 3500.0, 32.0, 0.537, phi_ef=1.56, **kw).slenderness("3", 2e6, -40.5e6, 40.5e6, False)
    close(s.M0e, 20.4e6)                                            # (5.32), 0.4 M02 governs
    # omega = 0.537 raises lambda_lim above lambda; a longer column shows K_r, K_phi and e2
    kw["k_major"] = 1.0
    s = _column(300.0, 3500.0, 32.0, 0.537, phi_ef=1.56, **kw).slenderness("3", 2e6, 0.0, 40.5e6, True)
    close(s.K_r, 0.2744, 0.002)
    close(s.K_phi, 1.0 + 1.56 * (0.35 + 0.16 - s.lam / 150.0), 1e-9)
    close(s.e2 * 200.0 / 210.0 * (2100.0 / 3500.0) ** 2 * 1.546 / s.K_phi, 3.4, 0.015)     # 3.4 is printed with two digits


def test_slenderness_jrc_column_b2():
    """JRC 3.2.2.4, pages 78 to 81: 500 x 500 mm, C30/37, l0 = 3.1 m of 4.0 m (22.5 printed for lambda with 3.46 l0 / h = 21.5
    from 3.1 m; 3.2 m gives 22.1, the value used for K_phi), NEd = 4384 kN: lambda_lim = 11.5, K_phi = 1.14, K_r = 0.62 for
    rho = 0.03. The printed e2 = 14 mm is left out: it was found with 0.25 d in place of 0.45 d."""
    e = EC2()
    s = _column(500.0, 4000.0, 30.0, 0.105, fcd=20.0, k_major=0.8).slenderness("3", 4384e3, 42e6, 42e6, False)
    close(s.lam, 22.1, 0.005)
    close(s.lam_lim, 11.5, 0.005)
    s = _column(500.0, 4000.0, 30.0, 0.03 * 500.0 / 1.15 / 20.0, fcd=20.0, k_major=0.8, phi_ef=0.4, cover=46.0
                ).slenderness("3", 4384e3, 42e6, 42e6, False)
    close(s.K_phi, 1.14, 0.005)
    close(s.K_r, 0.62, 0.01)
    assert s.e2 == pytest.approx(s.K_r * s.K_phi * 500.0 / 1.15 / 2e5 / (0.45 * 454.0) * 3200.0 ** 2 / 10.0)


# ------------------------------------------------------------------------------------- whole members
def beam_model(rebar, L=6.0, q=36.67, **design):
    m = Model("beam", units="kN-m")
    m.add_material(Material("C30", 30e6, fc=30e3, fyr=460e3))
    m.add_section(Section.rectangle("B", "C30", 0.55, 0.23, rebar=rebar))
    m.add_node("1", 0, 0, 0, restraint=(1, 1, 1, 1, 0, 0))
    m.add_node("2", L, 0, 0, restraint=(0, 1, 1, 0, 0, 0))
    m.add_frame("1", "1", "2", "B")
    m.add_load_case("G", self_weight=0.0)
    m.add_distributed_load("G", "1", "gravity", q)
    m.add_combination("ULS", {"G": 1.0}, basis="EN1990")
    if design:
        m.set_frame_design("1", FrameDesign(**design))
    a = Analysis(m).run()
    assert a.base_reaction("G")[2] == pytest.approx(q * L, rel=1e-9)
    return a


def test_beam_without_given_steel_csi_example():
    """CSI Example 001: 6 m span, 36.67 kN/m, 230 x 550 mm, d = 490 mm: As = 916 mm2 and Asw/s = 249.5 mm2/m at the support."""
    r = check_members(beam_model(RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06)), EC2())
    m = r.members["1"]
    assert m.status == NEEDS_STEEL and m.ratio is None
    by = {c.name: c for c in m.checks}
    close(by["bottom steel"].values["As,req m"], 916.0, 0.002)
    close(by["stirrups"].values["asw,req"] * 1e3, 249.5, 0.002)
    assert "top steel" not in by                                   # no top moment along the beam
    assert "bottom" in m.needed and "stirrups" in m.needed
    back = DesignReport.from_json(r.to_json())
    assert back.members["1"].status == NEEDS_STEEL
    row = summary_rows(r)[0]
    assert row["status"] == NEEDS_STEEL and row["ratio"] is None and "bottom" in row["reason"]
    assert "needs reinforcement" in to_html(r)


def test_divided_beam_needs_the_same_steel():
    """The beam of CSI Example 001 drawn as four frames: the area of the whole beam at every station, never less (the shift of
    the moment must not stop at the joint between two frames)."""
    m = beam_model(RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06)).model
    del m.frames["1"]
    m.load_cases["G"].distributed.clear()
    for k in range(1, 4):
        m.add_node(f"m{k}", 1.5 * k, 0, 0)
    for k, (i, j) in enumerate((("1", "m1"), ("m1", "m2"), ("m2", "m3"), ("m3", "2"))):
        m.add_frame(f"P{k}", i, j, "B")
        m.add_distributed_load("G", f"P{k}", "gravity", 36.67)
    a = Analysis(m).run()
    assert a.base_reaction("G")[2] == pytest.approx(6.0 * 36.67, rel=1e-9)
    r = check_members(a, EC2()).members
    areas = [max(v for k, v in next(c for c in x.checks if c.name == "bottom steel").values.items() if k.startswith("As,req")) for x in r.values()]
    x = 1.5 + 0.9 * 0.49 * 2.5 / 2.0                              # end of the outer frame and the shift a_l, 9.2.1.3(2)
    outer = required_steel(36.67e6 * x * (6.0 - x) / 2.0, 0.0, 550.0, 230.0, 490.0, 60.0, StressBlock(20.0, 0.8, 0.0035, 400.0, 2e5), XI_LIM).tension
    assert outer <= areas[0] <= 1.05 * outer and outer <= areas[3] <= 1.05 * outer
    assert 916.0 * 0.998 <= max(areas) <= 916.0 * 1.05


def given(**kw):
    a = {**dict(bottom_i=804e-6, bottom_m=942e-6, bottom_j=804e-6, tie_diameter=0.008, tie_spacing=0.2, tie_legs_2=2), **kw}
    return RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06, **a)


def test_beam_with_given_steel():
    m = check_members(beam_model(given()), EC2()).members["1"]
    assert m.status == PASS, [(c.name, c.ratio, c.reason) for c in m.checks]
    by = {c.name: c for c in m.checks}
    b = by["bending M3, bottom steel"]
    assert 0.9 < b.ratio <= 1.0 and b.quantity == "moment" and by["bottom steel area"].quantity == "area"
    assert by["stirrup limits"].ratio == pytest.approx(0.2 / (0.75 * 0.49))
    m = check_members(beam_model(given(bottom_m=700e-6)), EC2()).members["1"]
    assert m.status == FAIL and m.governing.name == "bending M3, bottom steel"
    m = check_members(beam_model(given(bottom_j=None)), EC2()).members["1"]
    assert m.status == NEEDS_STEEL and "near end j" in m.needed and m.ratio is not None
    m = check_members(beam_model(given(tie_spacing=0.4)), EC2()).members["1"]
    assert m.status == FAIL and m.governing.name == "stirrup limits"
    m = check_members(beam_model(given(bottom_i=150e-6, bottom_m=1200e-6)), EC2()).members["1"]
    assert m.status == FAIL                                        # tension of the struts at the support, 9.2.1.3(2)


def test_beam_crushing_fails_also_without_given_steel():
    a = beam_model(RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06), L=2.0, q=1200.0)
    m = check_members(a, EC2()).members["1"]
    assert m.status == FAIL and m.governing.name == "shear V2" and m.ratio > 1.0


def with_forces(md_forces, kind="beam", rebar=None, fck=30.0, dims=(550.0, 230.0), L=6000.0, **design):
    u = DesignUnits.of("N-mm")
    rebar = rebar or RebarLayout("beam", 20.0, cover_top=60.0, cover_bottom=60.0)
    sec = Section.rectangle("S", "M", dims[0], dims[1], rebar=rebar)
    sts = [StationForces("U", x, np.array([f.get(k, 0.0) for k in ("P", "V2", "V3", "T", "M2", "M3")])) for x, f in md_forces]
    md = MemberData("1", L, u.section(sec), u.material(Material("M", 30000.0, fc=fck, fyr=500.0)), FrameDesign(**design), ["U"], sts)
    return {c.name: c for c in EC2().check_member(md)}


def test_beam_outside_the_scope():
    ns = lambda c: c.status == NOT_SUPPORTED and c.ratio is None and c.reason
    f = {"M3": 100e6, "V2": 50e3}
    assert ns(with_forces([(0, f), (6000, {**f, "P": -500e3})])["axial force"])
    assert ns(with_forces([(0, f), (6000, {**f, "M2": 20e6})])["bending M2"])
    assert "bending M2" not in with_forces([(0, f), (6000, {**f, "M2": 5e6})])
    assert ns(with_forces([(0, f), (6000, {**f, "V3": 90e3})])["shear V3"])
    assert ns(with_forces([(0, f), (6000, {**f, "T": 5e6})])["torsion"])
    left_out = with_forces([(0, f), (6000, {**f, "T": 5e6})], compatibility_torsion=True)
    assert "torsion" not in left_out and all("6.3.1(2)" in c.clause for c in left_out.values())
    assert with_forces([(0, f), (6000, {"M3": 100e6, "V2": 5e3, "T": 0.5e6})])["torsion"].ratio < 1.0
    assert ns(with_forces([(0, f)], fck=55.0)["section"])
    assert ns(with_forces([(0, f)], member_type="column")["section"])


COL = RebarLayout("column", 20.0, 50.0, 3, 3)


def test_column_short():
    """The minimum eccentricity 6.1(4) governs a column without moments; ties are asked for."""
    r = with_forces([(0, {"P": -2000e3}), (3000, {"P": -2000e3})], rebar=COL, dims=(400.0, 400.0), L=3000.0, k_major=0.5, k_minor=0.5)
    c = r["axial + bending"]
    assert max(c.values["MEd2"], c.values["MEd3"]) == pytest.approx(2000e3 * 20.0)
    assert "axial + bending, second order" not in r
    assert "not braced" not in c.clause               # k = 0.5 was given
    assert r["ties"].status == NEEDS_STEEL and r["ties"].values["s,max"] == 400.0
    assert r["longitudinal steel"].ratio < 1.0
    tied = RebarLayout("column", 20.0, 50.0, 3, 3, tie_diameter=8.0, tie_spacing=200.0, tie_legs_2=2, tie_legs_3=2)
    r = with_forces([(0, {"P": -2000e3, "V2": 50e3, "V3": 40e3}), (3000, {"P": -2000e3, "V2": 50e3, "V3": 40e3})], rebar=tied,
                    dims=(400.0, 400.0), L=3000.0, k_major=0.5, k_minor=0.5)
    assert all(c.status == PASS for c in r.values())
    assert r["tie limits"].ratio == pytest.approx(0.75)            # 6 / 8 mm against 200 / 400 mm


def test_column_slender():
    forces = [(0, {"P": -1500e3, "M3": 60e6, "M2": 30e6}), (6000, {"P": -1500e3, "M3": 60e6, "M2": 30e6})]
    kw = dict(rebar=COL, dims=(400.0, 400.0), L=6000.0)
    r = with_forces(forces, **kw)
    assert "not braced about axes 3 and 2 with k = 1" in r["axial + bending"].clause
    assert r["second order M3"].status == NOT_SUPPORTED and "phi_ef" in r["second order M3"].reason
    r = with_forces(forces, phi_ef=1.0, **kw)
    c = r["axial + bending, second order"]
    v = c.values
    # unbraced: the whole second order moment is added to the larger end moment; imperfection in one direction only
    a, b = ("3", "2") if v["MEd3"] > 60e6 + 1500e3 * v["e2 3"] + 1.0 else ("2", "3")
    first = {"3": 60e6, "2": 30e6}
    assert v[f"MEd{a}"] == pytest.approx(max(first[a] + 1500e3 * (v[f"ei {a}"] + v[f"e2 {a}"]), 1500e3 * 20.0))
    assert v[f"MEd{b}"] == pytest.approx(first[b] + 1500e3 * v[f"e2 {b}"])
    assert c.ratio > r["axial + bending"].ratio
    braced = with_forces(forces, phi_ef=1.0, braced_major=True, braced_minor=True, **kw)
    assert "not braced" not in braced["axial + bending"].clause
    assert braced["axial + bending, second order"].ratio == pytest.approx(c.ratio)      # equal end moments: no reduction
    forces[1] = (6000, {"P": -1500e3, "M3": -60e6, "M2": -30e6})
    double = with_forces(forces, phi_ef=1.0, braced_major=True, braced_minor=True, **kw)
    assert "axial + bending, second order" not in double             # lambda_lim is 1.7 + 0.7 against 0.7
    assert with_forces(forces, phi_ef=1.0, **kw)["axial + bending, second order"].ratio == pytest.approx(c.ratio)


def test_column_shear_needs_ties_and_tension():
    r = with_forces([(0, {"P": 100e3, "V2": 200e3, "M3": 50e6}), (3000, {"P": 100e3, "V2": 200e3})], rebar=COL, dims=(400.0, 400.0), L=3000.0)
    assert r["ties"].values["asw,req 2"] > 0.0
    assert r["axial + bending"].values["NEd"] == pytest.approx(-100e3)
    # the area asked for is just enough when it is given
    forces = [(x, {"P": -100e3, "V2": 200e3, "V3": 80e3}) for x in (0, 3000)]
    kw = dict(dims=(400.0, 400.0), L=3000.0, k_major=0.5, k_minor=0.5)
    need = with_forces(forces, rebar=COL, **kw)["ties"].values
    assert need["asw,req 2"] == need["asw,req 3"]
    tied = RebarLayout("column", 20.0, 50.0, 3, 3, tie_diameter=math.sqrt(need["asw,req 2"] * 100.0 / 2 * 4.0 / math.pi), tie_spacing=100.0,
                       tie_legs_2=2, tie_legs_3=2)
    assert with_forces(forces, rebar=tied, **kw)["shear"].ratio == pytest.approx(1.0)
    r = with_forces([(0, {"P": -100.0})], rebar=COL, dims=(1700.0, 400.0), L=3000.0)
    assert "wall" in r["section"].reason


def test_parameters_are_checked():
    for bad in (dict(gamma_c=0.0), dict(cot_theta_max=0.9), dict(c_curvature=12.0), dict(k1_red=1.2), dict(C_Rdc=-1.0)):
        with pytest.raises(ValueError):
            EC2(**bad)
    assert EC2(gamma_c=1.4).parameters()["C_Rdc"] == pytest.approx(0.18 / 1.4)


def test_layout_and_design_fields():
    m = beam_model(given(), phi_ef=1.5, compatibility_torsion=True).model
    back = Model.from_dict(m.to_dict())
    assert back.sections["B"].rebar == m.sections["B"].rebar and back.frame_design["1"].phi_ef == 1.5
    old = m.to_dict()
    old["format"] = 6
    for k in ("top_i", "top_m", "top_j", "bottom_i", "bottom_m", "bottom_j", "tie_diameter", "tie_spacing", "tie_legs_2", "tie_legs_3"):
        del old["sections"][0]["rebar"][k]
    del old["materials"][0]["fyw"], old["frame_design"]["1"]["phi_ef"], old["frame_design"]["1"]["compatibility_torsion"]
    back = Model.from_dict(old)
    assert back.sections["B"].rebar.tie_diameter is None and back.frame_design["1"].phi_ef is None
    for bad in (dict(bottom_m=0.0), dict(tie_legs_2=1), dict(tie_spacing=-1.0)):
        with pytest.raises(ValueError):
            Section.rectangle("X", "C30", 0.5, 0.3, rebar=given(**bad))
    with pytest.raises(ValueError, match="beam layout"):
        Section.rectangle("X", "C30", 0.5, 0.3, rebar=RebarLayout("column", 0.02, 0.05, 3, 3, top_i=1e-4))
    with pytest.raises(ValueError, match="phi_ef"):
        m.set_frame_design("1", FrameDesign(phi_ef=-1.0))


def test_interaction_curves():
    """The curves pass through resistances of ECP example 6.1 (N = 2000 kN), are symmetric and hold the design forces."""
    s = Strength(RCSection(1000.0, 500.0, (Bar(-450.0, 0.0, 5000.0), Bar(450.0, 0.0, 5000.0)),
                           StressBlock(17.0, 0.8, 0.0035, 450.0 / 1.15, 2e5, eps_c=0.00175, net_bars=False)))
    i = Interaction.of(s, [(1e6, 0.0, 1e8)], (2000e3, 0.0, 1e8), levels=101)
    N, M = np.array(i.axis3).T
    half = slice(0, len(N) // 2)
    close(np.interp(2000e3, N[half], M[half]), 2524e6, 0.003)
    assert M.max() == pytest.approx(-M.min()) and N[0] == s.tension.N and N.max() == pytest.approx(s.squash.N)
    assert max(m3 for _, m3 in i.contour) == pytest.approx(s.moment_at(2000e3, 0.0).M3)
    assert i.contour[0] == pytest.approx(i.contour[-1], abs=1.0)


def test_column_through_the_model():
    """Cantilever column with a horizontal and a vertical force: the checks, the interaction diagram, and a tapered member."""
    m = Model("column", units="kN-m")
    m.add_material(Material("C30", 30e6, fc=30e3, fyr=500e3))
    m.add_section(Section.rectangle("C", "C30", 0.5, 0.4, rebar=RebarLayout("column", 0.02, 0.05, 4, 3)))
    m.add_node("1", 0, 0, 0, restraint=(1,) * 6)
    m.add_node("2", 0, 0, 3)
    m.add_frame("1", "1", "2", "C")
    m.add_load_case("G", self_weight=0.0)
    m.add_nodal_load("G", "2", FX=30.0, FY=20.0, FZ=-1200.0)
    m.add_combination("ULS", {"G": 1.0}, basis="EN1990")
    m.set_frame_design("1", FrameDesign(phi_ef=1.0, k_major=2.0, k_minor=2.0))
    a = Analysis(m).run()
    assert np.allclose(a.base_reaction("G")[:3], (-30.0, -20.0, 1200.0), rtol=1e-9)
    code = EC2()
    r = check_members(a, code).members["1"]
    assert r.status == NEEDS_STEEL and r.governing.name == "axial + bending, second order"
    assert "ties of at least 6 mm" in r.needed and 0.3 < r.ratio < 1.0
    i = code.interaction(member_data(m, a, "1", design_combinations(m, a, code.basis), DesignUnits.from_model(m)))
    v = r.governing.values
    assert i.governing == pytest.approx((v["NEd"], v["MEd2"], v["MEd3"])) and i.governing in i.rows
    with pytest.raises(ValueError, match="beam layout"):
        b = beam_model(given())
        code.interaction(member_data(b.model, b, "1", design_combinations(b.model, b, code.basis), DesignUnits.from_model(b.model)))
    m.add_section(Section.rectangle("C2", "C30", 0.8, 0.4, rebar=RebarLayout("column", 0.025, 0.05, 4, 3)))
    m.add_nonprismatic("T", [Segment("C", "C2")])
    m.frames["1"].section = "T"
    r = check_members(Analysis(m).run(), code).members["1"]
    assert r.status == NOT_SUPPORTED and "varies along the member" in r.reason
