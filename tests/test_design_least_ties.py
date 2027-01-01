"""Least stirrups and ties to TCVN 5574:2018, (96): 0.25 Rbt b / Rsw with Rbt of Table 7 and Rsw = 0.7 Rs, the text of 6.2.2.3, at most the
300 MPa of Table 14. gamma_b1 is left out, on the safe side.
"""
import math

import numpy as np
import pytest

from rafistruct import FrameDesign, Material, RebarLayout, Section
from rafistruct.design.framework import MemberData, StationForces
from rafistruct.design.results import FAIL, PASS
from rafistruct.design.tcvn5574_2018 import TCVN5574
from rafistruct.design.units import DesignUnits

LEAST = 0.25 * 1.05 / (0.7 * 210.0)              # per mm of width; B25, CB240-T: Rbt of Table 7, Rs of Table 13


def checks(kind, V2, V3=0.0, ties="CB240-T", code=None, **rebar):
    u = DesignUnits.of("N-mm")
    lay = RebarLayout("beam", 20.0, cover_top=50.0, cover_bottom=50.0, **rebar) if kind == "beam" else RebarLayout("column", 20.0, 45.0, 3, 3, **rebar)
    mat = Material("M", 30000.0, concrete_class="B25", rebar_grade="CB400-V", tie_grade=ties)
    f = np.array([0.0 if kind == "beam" else -200e3, V2, V3, 0.0, 0.0, 50e6])
    sts = [StationForces("U", x, f) for x in (0.0, 6000.0)]
    md = MemberData("1", 6000.0, u.section(Section.rectangle("S", "M", 600.0, 300.0, rebar=lay)), u.material(mat), FrameDesign(), ["U"], sts)
    return {c.name: c for c in (code or TCVN5574()).check_member(md)}


@pytest.mark.parametrize("gamma_b1", [0.9, 1.0])
def test_beam_that_needs_the_least_stirrups(gamma_b1):
    """Just above Qb = 0.5 Rbt b h0 the least area governs; it does not depend on gamma_b1."""
    Qb = 0.5 * gamma_b1 * 1.05 * 300.0 * 550.0
    code = TCVN5574(gamma_b1=gamma_b1)
    r = checks("beam", 1.02 * Qb, code=code)["stirrups"]
    assert r.values["asw,req"] == pytest.approx(LEAST * 300.0) and f"{LEAST * 3e5:.0f} mm²/m" in r.reason
    assert "asw,req" not in checks("beam", 0.98 * Qb, code=code)["stirrups"].values


def test_large_shear_is_not_changed():
    """Where the shear asks for more than the least, the needed area still has exactly the resistance asked for."""
    code = TCVN5574()
    a = checks("beam", 300e3)["stirrups"].values["asw,req"]
    assert a > 1.5 * LEAST * 300.0
    assert code.shear(code.data(600.0, 300.0, "B25", "CB400-V", "CB240-T"), 300e3, 550.0, 300.0, 1.0, a).Q == pytest.approx(300e3)


def test_given_stirrups_below_the_least_fail():
    """Two legs of 6 mm at 200 mm, 283 mm2/m, are below 536 mm2/m; two of 10 mm at 200 mm, 785 mm2/m, are enough."""
    V = 1.02 * 0.5 * 0.9 * 1.05 * 300.0 * 550.0
    r = checks("beam", V, tie_diameter=6.0, tie_spacing=200.0, tie_legs_2=2)["stirrup limits"]
    assert r.status == FAIL and "(96)" in r.clause and r.ratio == pytest.approx(LEAST * 300.0 / (2.0 * math.pi * 9.0 / 200.0))
    assert checks("beam", V, tie_diameter=10.0, tie_spacing=200.0, tie_legs_2=2)["stirrup limits"].status == PASS


def test_column_ties():
    """Each direction has its own width: 300 mm for V2, 600 mm for V3. The text and the values say the same."""
    r = checks("column", 60e3, 60e3)["ties"]
    a2, a3 = r.values["asw,req 2"], r.values["asw,req 3"]
    assert a2 == pytest.approx(LEAST * 300.0) and a3 == pytest.approx(LEAST * 600.0)
    assert f"{a2 * 1e3:.0f} mm²/m of legs parallel to axis 2" in r.reason and f"{a3 * 1e3:.0f} mm²/m of legs parallel to axis 3" in r.reason
    given = dict(tie_diameter=8.0, tie_spacing=150.0, tie_legs_2=2, tie_legs_3=2)
    r = checks("column", 60e3, 60e3, **given)["tie limits"]
    assert r.status == FAIL and r.ratio == pytest.approx(LEAST * 600.0 / (2.0 * math.pi * 16.0 / 150.0))


def test_strength_of_the_stirrups_has_the_limit_of_table_14():
    """CB500-V: 0.7 Rs = 304.5 MPa is above the 300 MPa of 6.2.2.3."""
    code = TCVN5574()
    assert code.least_ties(code.data(600.0, 300.0, "B25", "CB400-V", "CB500-V"), 300.0) == pytest.approx(0.25 * 1.05 * 300.0 / 300.0)
