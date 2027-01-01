"""Concrete beams divided into several frames, for example by secondary beams (EC2, ACI 318-19 and TCVN 5574:2018).

The moment line is shifted for the inclined sections, but never above the largest moment of the beam. At a joint that only divides the beam that
moment is in the next frame. References: the closed form of a beam with fixed ends and the beam entered as one frame.
"""
import pytest

from rafistruct import FIXED, Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.design import check_members
from rafistruct.design.aci318_19 import ACI318_19
from rafistruct.design.ec2 import EC2
from rafistruct.design.tcvn5574_2018 import TCVN5574, needed_steel

CODES = {"EC2": (EC2, "EN1990"), "ACI": (ACI318_19, "ASCE7"), "TCVN": (TCVN5574, "TCVN2737")}
L, H, B, COVER, Q, P = 7.2, 0.6, 0.3, 0.05, 15.0, 150.0


def beam(basis, cuts, steel=None, turned=()):
    """Fixed ends, uniform load Q, point load P at midspan, divided at ``cuts``; the frames ``turned`` run from end j to end i."""
    m = Model("divided", "kN-m")
    m.add_material(Material("C25", 30e6, 0.2, 0.0, fc=25e3, fyr=420e3, fyw=420e3, concrete_class="B25", rebar_grade="CB400-V", tie_grade="CB240-T"))
    given = {} if steel is None else {f"{f}_{z}": steel for f in ("top", "bottom") for z in "imj"}
    m.add_section(Section.rectangle("B", "C25", H, B, rebar=RebarLayout("beam", 0.02, cover_top=COVER, cover_bottom=COVER, **given)))
    xs = [0.0, *cuts, L]
    for k, x in enumerate(xs):
        m.add_node(f"N{k}", x, 0.0, 0.0, FIXED if k in (0, len(xs) - 1) else (False,) * 6)
    m.add_load_case("G")
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        i, j = (f"N{k + 1}", f"N{k}") if k in turned else (f"N{k}", f"N{k + 1}")
        m.add_frame(f"F{k}", i, j, "B")
        m.set_frame_design(f"F{k}", FrameDesign(member_type="beam"))
        m.add_distributed_load("G", f"F{k}", "Gravity", Q)
        if a < L / 2.0 < b:
            s = (L / 2.0 - a) / (b - a)
            m.add_point_load("G", f"F{k}", "Gravity", P, 1.0 - s if k in turned else s)
    if L / 2.0 in cuts:
        m.add_nodal_load("G", f"N{xs.index(L / 2.0)}", FZ=-P)
    m.add_combination("U", {"G": 1.0}, basis=basis)
    a = Analysis(m).run()
    assert a.base_reaction("G")[2] == pytest.approx(Q * L + P, rel=1e-9)
    return a


def needed(report, face):
    return max((v for m in report.members.values() for c in m.checks if c.name == f"{face} steel" for k, v in c.values.items()
                if k.startswith("As,req")), default=0.0)


def ratio(report, face):
    return max(c.ratio for m in report.members.values() for c in m.checks if c.name == f"bending M3, {face} steel")


CUTS = {"middle": ((L / 2.0,), ()), "middle, one frame turned": ((L / 2.0,), (1,)), "thirds": ((L / 3.0, 2.0 * L / 3.0), ()),
        "four": ((1.0, L / 2.0, 6.0), (1, 3))}


@pytest.mark.parametrize("cuts, turned", CUTS.values(), ids=CUTS)
@pytest.mark.parametrize("code, basis", CODES.values(), ids=CODES)
def test_divided_beam_has_the_steel_of_the_whole_beam(code, basis, cuts, turned):
    whole, parts = (check_members(beam(basis, c, turned=t), code()) for c, t in (((), ()), (cuts, turned)))
    for face in ("top", "bottom"):
        assert needed(whole, face) > 300.0
        assert needed(parts, face) == pytest.approx(needed(whole, face), rel=1e-6)
    whole, parts = (check_members(beam(basis, c, 1500e-6, t), code()) for c, t in (((), ()), (cuts, turned)))
    for face in ("top", "bottom"):
        assert ratio(parts, face) == pytest.approx(ratio(whole, face), rel=1e-6)


def test_midspan_steel_from_the_closed_form():
    """Fixed ends: q L^2 / 24 + P L / 8 at midspan, q L^2 / 12 + P L / 8 at the ends."""
    r = check_members(beam("TCVN2737", (L / 2.0,)), TCVN5574())
    for face, M in (("bottom", Q * L ** 2 / 24.0 + P * L / 8.0), ("top", Q * L ** 2 / 12.0 + P * L / 8.0)):
        As = needed_steel(M * 1e6, 0.0, 600.0, 300.0, 550.0, 50.0, 0.9 * 14.5, 350.0, 350.0).tension
        assert needed(r, face) == pytest.approx(As, rel=2e-3)       # stiffness with shear deformation: the end moments are the same by symmetry


def test_moment_that_grows_in_the_next_frame_is_followed():
    """Cut 0.6 m before midspan: the inclined sections of the first frame reach moments above its own largest one."""
    r = check_members(beam("TCVN2737", (3.0,)), TCVN5574()).members["F0"]
    at = next(c for c in r.checks if c.name == "bottom steel").values["As,req j"]
    M_cut = Q * L * 3.0 / 2.0 - Q * 9.0 / 2.0 + P * 3.0 / 2.0 - Q * L ** 2 / 12.0 - P * L / 8.0
    M_mid = Q * L ** 2 / 24.0 + P * L / 8.0
    own, middle = (needed_steel(M * 1e6, 0.0, 600.0, 300.0, 550.0, 50.0, 0.9 * 14.5, 350.0, 350.0).tension for M in (M_cut, M_mid))
    assert 1.02 * own < at <= middle * (1.0 + 1e-9)
