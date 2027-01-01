"""Lateral-torsional buckling of steel cantilevers: the moment factors of a length held at both ends are not used for them.

Reference for the elastic critical moment of a cantilever (doubly symmetric section, free to warp and turn at the tip) under a moment at
the tip: that of a simply supported beam of twice the length, Mcr = pi / (2 L) sqrt(E Iz G It (1 + pi^2 E Iw / (4 G It L^2))),
Timoshenko, S.P., Gere, J.M., "Theory of Elastic Stability", 2nd ed., McGraw-Hill 1961, sections 6.2 and 6.3.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.design.ec3 import EC3
from rafistruct.design.tcvn5575_2024 import TCVN5575
from rafistruct.model import FrameDesign

L, P = 6.0, 5.0
CODES = {"EN1990": EC3, "ASCE7": AISC360_22, "TCVN2737": TCVN5575}


def _beam(basis, parts=1, held=False, **design):
    """Cantilever along X in one or more frames, load at the tip; held: the tip is held sideways."""
    m = Model("cantilever", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, fy=275e3, fu=430e3))
    m.add_section(Section.i_shape("IPE", "S", 0.4, 0.18, 0.0135, 0.0086, root_radius=0.021))
    for k in range(parts + 1):
        m.add_node(f"N{k}", L * k / parts, 0, 0, restraint=FIXED if k == 0 else (False, held and k == parts, False, held and k == parts, False, False))
    for k in range(parts):
        m.add_frame(f"F{k}", f"N{k}", f"N{k + 1}", "IPE")
        if design:
            m.set_frame_design(f"F{k}", FrameDesign(**design))
    m.add_load_case("Q")
    m.add_nodal_load("Q", f"N{parts}", FZ=-P)
    m.add_combination("ULS", {"Q": 1.5}, basis=basis)
    a = Analysis(m).run()
    assert np.abs(a.base_reaction("Q")[:3] - (0, 0, P)).max() <= 1e-9 * P
    return check_members(a, CODES[basis]())


@pytest.mark.parametrize("parts", [1, 3])
@pytest.mark.parametrize("basis", list(CODES))
def test_cantilever_is_not_supported(basis, parts):
    """Every frame of the cantilever, also those that do not touch the tip."""
    for r in _beam(basis, parts).members.values():
        assert r.status == NOT_SUPPORTED and "cantilever" in r.reason


@pytest.mark.parametrize("basis, given", [("EN1990", {"C1": 1.0, "l_ltb": 2.0}), ("ASCE7", {"Cb": 1.0}), ("EN1990", {"ltb_restrained": True}),
                                          ("ASCE7", {"ltb_restrained": True})])
def test_with_the_factor_or_restraints_given_it_is_checked(basis, given):
    r = _beam(basis, **given).members["F0"]
    assert r.status != NOT_SUPPORTED and r.ratio > 0.0


@pytest.mark.parametrize("basis", ["EN1990", "ASCE7"])
def test_held_at_the_tip_it_is_no_cantilever(basis):
    assert _beam(basis, held=True).members["F0"].status != NOT_SUPPORTED


def test_critical_moment_of_a_cantilever_with_given_factors():
    """C1 = 1 with twice the length gives the exact critical moment under a moment at the tip."""
    r = _beam("EN1990", C1=1.0, l_ltb=2.0)
    c = next(c for c in r.members["F0"].checks if c.name == "lateral-torsional buckling")
    s, G = r.members["F0"].inputs["section"], 2.1e5 / 2.6
    GIt, EIw, l = G * s["J"], 2.1e5 * s["Iw"], 1e3 * L
    want = math.pi / (2.0 * l) * math.sqrt(2.1e5 * s["I2"] * GIt * (1.0 + math.pi ** 2 * EIw / (4.0 * GIt * l ** 2)))
    assert c.values["Mcr"] == pytest.approx(want, rel=1e-6)
