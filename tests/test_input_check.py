"""Impossible input values are named before the analysis. Limits: G = E / (2 (1 + nu)) > 0 and K = E / (3 (1 - 2 nu)) > 0 or infinite
(Timoshenko and Goodier, "Theory of Elasticity", 3rd ed., articles 6 and 7), so E > 0 and -1 < nu <= 0.5."""
import math

import pytest

from rafistruct import Analysis, Model
from rafistruct import input_check as IC
from rafistruct import sections
from rafistruct.model import Material, Section


def cantilever(material=None, section=None) -> Model:
    m = Model("m")
    m.add_material(material or Material("steel", 210e6, 0.3))
    m.add_section(section or Section.rectangle("R", "steel", 0.3, 0.2))
    m.add_node("a", 0, 0, 0, restraint=(True,) * 6)
    m.add_node("b", 2, 0, 0)
    m.add_frame("F", "a", "b", "R")
    m.add_load_case("Q")
    m.add_nodal_load("Q", "b", FZ=-10.0)
    return m


@pytest.mark.parametrize("E, nu, word", [(0.0, 0.3, "modulus"), (-1.0, 0.3, "modulus"), (math.nan, 0.3, "E is not"), (math.inf, 0.3, "E is not"),
                                         (210e6, 0.7, "Poisson"), (210e6, -1.0, "Poisson"), (210e6, math.nan, "nu is not")])
def test_impossible_material_is_named(E, nu, word):
    m = cantilever(Material("steel", E, nu))
    with pytest.raises(ValueError, match=f"Material 'steel': .*{word}"):
        Analysis(m).run()
    assert IC.problems(m)[0][1] == (("frame", "F"),)


@pytest.mark.parametrize("nu", [-0.5, 0.0, 0.5])
def test_possible_material_is_analysed(nu):
    m = cantilever(Material("steel", 210e6, nu))
    a = Analysis(m).run()
    # Timoshenko cantilever with a load at the end: F L^3 / (3 E I) + F L / (G As)
    s, G = m.sections["R"], 210e6 / (2 * (1 + nu))
    assert a.displacement("Q", "b")[2] == pytest.approx(-10 * (8 / (3 * 210e6 * s.I3) + 2 / (G * s.As2)), rel=1e-9)
    assert a.equilibrium_error("Q") <= 1e-9


def test_material_that_nothing_uses_does_not_stop_the_analysis():
    m = cantilever()
    m.add_material(Material("draft", 0.0))
    Analysis(m).run()


@pytest.mark.parametrize("dims", [(0.3, 0.2, 0.15, 0.01), (0.3, 0.2, 0.2, 0.01), (0.3, 0.2, 0.01, 0.2), (0.3, 0.2, 0.0, 0.01), (-0.3, 0.2, 0.01, 0.01),
                                  (math.nan, 0.2, 0.01, 0.01)])
def test_impossible_i_section(dims):
    with pytest.raises(ValueError, match="Section 'I1'"):
        Section.i_shape("I1", "steel", *dims)


def test_impossible_i_section_of_an_older_file():
    s = Section.i_shape("R", "steel", 0.3, 0.2, 0.01, 0.01)
    s.dims["flange_thickness"] = 0.2
    d = cantilever(section=s).to_dict()
    with pytest.raises(ValueError, match="Section 'R': the plates are thicker"):
        Analysis(Model.from_dict(d)).run()


def test_every_section_of_the_library_is_possible():
    for r in sections.list_sections():
        s = Section.from_library(r.designation, "steel", "m", r.standard)
        assert IC.i_shape_problem(s.name, s.dims) is None


def test_load_and_coordinate_that_are_not_numbers():
    m = cantilever()
    m.add_nodal_load("Q", "b", FX=math.inf)
    with pytest.raises(ValueError, match="Load case 'Q': a load on node 'b'"):
        Analysis(m).run()
    m = cantilever()
    m.add_distributed_load("Q", "F", "Gravity", math.nan)
    with pytest.raises(ValueError, match="Load case 'Q': a load on frame 'F'"):
        Analysis(m).run()
    m = cantilever()
    m.nodes["b"].x = math.nan
    assert IC.problems(m) == [("Node 'b': x is not a finite number", (("node", "b"),))]


def test_shell_thickness_and_the_number_of_problems():
    m = Model("m")
    m.add_material(Material("c", 30e6, 0.9))
    m.add_shell_section("S", "c", 0.0)
    for n, x, y in (("a", 0, 0), ("b", 1, 0), ("c", 1, 1), ("d", 0, 1)):
        m.add_node(n, x, y, 0)
    m.add_shell("W", ["a", "b", "c", "d"], "S")
    m.add_load_case("Q")
    with pytest.raises(ValueError, match=r"Shell section 'S': the thickness .* \(1 more problems"):
        Analysis(m).run()
    assert [o for _, o in IC.problems(m)] == [(("shell", "W"),)] * 2
