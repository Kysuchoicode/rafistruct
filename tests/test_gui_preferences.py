"""Preferences, moment diagrams on the tension side, value under the mouse, merge tolerance (ROADMAP 13.13)."""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import units as GU
from rafistruct.gui.document import Document
from rafistruct.gui.preferences import Preferences, diagram_sign, is_dark, readable
from rafistruct.gui.results import diagram_position, frame_value_text


def test_saved_and_read_again():
    p = Preferences("dark", "#102030", 150, 80, False, 9, 20)
    assert Preferences.from_json(p.to_json()) == p
    for bad in (None, "", "{", "[]", '{"theme": "pink"}', '{"font_percent": 9999}', '{"background": "red"}'):
        assert Preferences.from_json(bad) == Preferences()
    assert Preferences.from_json('{"theme": "dark", "of_a_newer_version": 1}').dark


@pytest.mark.parametrize("color", ["#203040", "#000000", "black", "#2F5D8A", "#8B1A10", "#555555"])
def test_text_can_be_read_on_a_dark_background(color):
    assert readable(color, "#FFFFFF") in (color, "#000000")
    assert is_dark(Preferences("dark").view_background()[0]) and not is_dark(readable(color, "#1B2026"))


@pytest.mark.parametrize("axis, comp", [(2, "M3"), (3, "M2")])
def test_moments_are_drawn_on_the_tension_side(axis, comp):
    """Cantilever along X, tip force along +2 or +3: the fibres on the side from which the force pushes (-2, -3) are in
    tension at the support. The side is known from statics, not from the sign convention."""
    m = Model("c", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section.rectangle("R", "S", 0.3, 0.2))
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 2, 0, 0)
    m.add_frame("F", "A", "B", "R")
    m.add_load_case("Q")
    a = Analysis(m)
    a._build_elements()
    direction = a.elements["F"].R[axis - 1]
    m.add_nodal_load("Q", "B", *(10 * direction))
    doc = Document(m)
    doc.run_analysis()
    k = {"M2": 4, "M3": 5}[comp]
    M = doc.analysis.frame_forces_at("Q", "F", 0.0)[k]
    assert np.isclose(abs(M), 20.0, rtol=1e-12)
    assert M * diagram_sign(comp) < 0                    # drawn towards -2 / -3: the side in tension
    assert diagram_sign(comp, False) == 1.0 == diagram_sign("V2") == diagram_sign("P")
    text = frame_value_text(doc, "Q", "F", comp, 0.5)
    assert text == f"F, x = 0.500 m\n{comp} = {M * 0.75:.5g} kN.m"


def test_position_under_the_mouse():
    """Member from (0, 0) to (100, 0) on the screen, 10 m long, triangular diagram up to 50 pixels at the right end."""
    xs = np.linspace(0, 10, 11)
    B = np.column_stack([xs * 10, np.zeros(11)])
    C = B + np.column_stack([np.zeros(11), xs * 5])
    D = [("F", xs, B, C)]
    assert diagram_position(np.array([42.0, 3.0]), D, 6) == ("F", pytest.approx(4.2))
    assert diagram_position(np.array([83.0, 30.0]), D, 6) == ("F", pytest.approx(8.3))
    assert diagram_position(np.array([42.0, 30.0]), D, 6) is None         # above the curve
    assert diagram_position(np.array([83.0, -30.0]), D, 6) is None
    # a member that is nearer wins over a diagram that covers it
    D.append(("G", xs, B + [0, 20], B + [0, 20]))
    assert diagram_position(np.array([83.0, 21.0]), D, 6) == ("G", pytest.approx(8.3))


def test_merge_tolerance(tmp_path):
    doc = Document(Model("t", "kN-m"))
    with doc.edit():
        doc.model.add_material(Material("S", 2.1e8, 0.3))
        doc.model.add_section(Section.rectangle("R", "S", 0.3, 0.2))
        doc.add_frame((0, 0, 0), (5, 0, 0), "R")
    with doc.edit():
        doc.add_frame((5.004, 0, 0), (5, 0, 4), "R")
    assert len(doc.model.nodes) == 4                    # automatic: 5 mm apart is another node
    doc.undo()
    doc.set_merge_tolerance(0.01)
    with doc.edit():
        doc.add_frame((5.004, 0, 0), (5, 0, 4), "R")
    assert len(doc.model.nodes) == 3
    with doc.edit():
        GU.convert(doc, ("N-mm", "C"))
    assert doc.tolerance == pytest.approx(10.0)
    doc.save(str(tmp_path / "a.scm"))
    assert Document.open(str(tmp_path / "a.scm")).tolerance == doc.tolerance
    doc.undo()
    assert doc.tolerance == 0.01
    with pytest.raises(ValueError, match="at most"):
        doc.set_merge_tolerance(1.0)
    doc.set_merge_tolerance(None)
    assert doc.tolerance == doc.automatic_tolerance
