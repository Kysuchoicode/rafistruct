"""Design input data of the interface (roadmap 4.6a), the parts that need no screen: number fields,
units, materials, section shapes, frame design data and their tables.

Reference for the checks made with data entered this way: SCI P364 "Steel Building Design: Worked
Examples - Open Sections", The Steel Construction Institute, 2009, Example 11 (sheet 14: interaction
ratios 0.62 and 0.97 of the "Blue Book approach").
"""
import dataclasses
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rafistruct import Analysis, Material, Model, Section
from rafistruct.design import check_members
from rafistruct.design.ec3 import EC3
from rafistruct.gui import design_data as DD
from rafistruct.gui import templates
from rafistruct.gui.document import Document, Grid
from rafistruct.gui.results import build_table, input_tables
from rafistruct.model import FrameDesign, RebarLayout
from test_design_ec3_interaction import I61, I62, _ex11_model


def test_number_fields_keep_the_original_value():
    """A field shows 6 digits; leaving the text as it is gives back the exact value."""
    nu = 0.2962962962962963
    assert DD.number_text(nu) == "0.296296"
    assert DD.parse_number("0.296296", nu) == nu
    assert DD.parse_number(" 0,3 ", nu) == 0.3
    assert DD.parse_number("7.85e-5") == 7.85e-5
    assert DD.number_text(None) == "" and DD.parse_optional("  ", 5.0) is None
    assert DD.parse_optional("355000") == 355000.0
    assert DD.parse_number("varies", DD.VARIES) is DD.VARIES
    with pytest.raises(ValueError):
        DD.parse_optional("abc")


def test_units():
    """New models of the interface declare kN-m; a model without units stays undeclared."""
    for doc in (templates.blank(Grid()), templates.continuous_beam(1, 6.0),
                templates.frame_2d(1, 6.0, 1, 3.0), templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.0)):
        assert doc.model.units == "kN-m" and doc.dirty is False
    assert DD.units_text(doc.model) == "Units: kN, m"
    old = Model("old")
    assert DD.units_text(old) == "Units: not declared"
    assert DD.unit_labels(old) == {"force": "kN", "length": "m", "stress": "kN/m²", "unit_weight": "kN/m³"}
    assert old.units is None
    assert DD.unit_labels(Model("mm", "N-mm"))["stress"] == "N/mm²"


def test_edited_material_keeps_the_other_fields():
    """Before 4.6a, Modify and Copy lost fy, fu, fc and fyr."""
    s355 = Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=470e3)
    new = DD.edited_material(s355, name="S355", E=2.1e8, nu=0.3, weight=77.0)
    assert new == dataclasses.replace(s355, weight=77.0) and s355.weight == 78.5
    assert DD.edited_material(None, name="C", E=3e7, nu=0.2, weight=25.0, fc=30e3).fc == 30e3
    with pytest.raises(ValueError, match="fy must be > 0"):
        DD.edited_material(s355, fy=0.0)


def test_section_shape_info():
    i = Section.i_shape("I", "S", 0.3, 0.15, 0.0107, 0.0071, 0.015)
    dims = {"depth": 0.3, "flange_width": 0.15, "flange_thickness": 0.0107, "web_thickness": 0.0071,
            "root_radius": 0.015}
    assert DD.section_shape_info(None) == {"shape": "rect"}
    assert DD.section_shape_info(i) == {"shape": "i", **dims}
    assert DD.section_shape_info(Section("G", "S", 1.0, 1.0, 1.0, 1.0)) == {"shape": "general"}
    # stored by the interface before 4.6a, without a root radius
    old = {"shape": "i", **{k: v for k, v in dims.items() if k != "root_radius"}}
    welded = Section.i_shape("I", "S", 0.3, 0.15, 0.0107, 0.0071)
    assert DD.section_shape_info(welded, old) == {**old, "root_radius": 0.0}
    rect = {"shape": "rect", "depth": 0.6, "width": 0.3}
    assert DD.section_shape_info(Section.rectangle("R", "C", 0.6, 0.3), rect) == rect


def test_edited_section():
    table = dataclasses.replace(Section.i_shape("I", "S", 0.3, 0.15, 0.0107, 0.0071, 0.015), Wpl3=1.0)
    redone = Section.i_shape("J", "S2", 0.3, 0.15, 0.0107, 0.0071, 0.015)
    # nothing but name and material changed: the properties of the section are kept
    assert DD.edited_section(table, redone, False) == dataclasses.replace(table, name="J", material="S2")
    assert DD.edited_section(table, redone, True) is redone
    assert DD.edited_section(None, redone, True) is redone
    # old file: the section has no shape, the dialog gives it one
    bare = Section("I", "S", redone.A, redone.I2, redone.I3, redone.J)
    assert DD.edited_section(bare, redone, False) is redone
    general = Section("G", "S2", 1.0, 1.0, 1.0, 1.0)
    assert DD.edited_section(dataclasses.replace(general, material="S", Wel3=2.0), general, False).Wel3 == 2.0
    # reinforcement stays when the size of a rectangle changes
    rc = Section.rectangle("R", "C", 0.6, 0.3, RebarLayout("beam", 0.02, cover_top=0.05, cover_bottom=0.05))
    assert DD.edited_section(rc, Section.rectangle("R", "C", 0.7, 0.3), True).rebar == rc.rebar


def _three_beams():
    return templates.continuous_beam(3, 6.0)


def test_design_data_of_several_frames():
    m = _three_beams().model
    m.set_frame_design("F1", k_minor=0.7, C1=1.2, braced_major=True)
    cur = DD.common_design(m, ["F1", "F2"])
    assert cur["k_minor"] is DD.VARIES and cur["C1"] is DD.VARIES and cur["braced_major"] is DD.VARIES
    assert cur["k_major"] == 1.0 and cur["ltb_restrained"] is False
    # only l_ltb is changed: the varying fields stay as they are on each frame
    DD.assign_design(m, ["F1", "F2"], {**cur, "l_ltb": 0.5})
    assert m.frame_design["F1"] == FrameDesign(k_minor=0.7, C1=1.2, braced_major=True, l_ltb=0.5)
    assert m.frame_design["F2"] == FrameDesign(l_ltb=0.5) and "F3" not in m.frame_design
    DD.assign_design(m, ["F3"], DD.common_design(m, ["F3"]))
    assert m.frame_design["F3"] == FrameDesign()             # confirmed defaults are an entry
    DD.remove_design(m, ["F1", "F2"])
    assert list(m.frame_design) == ["F3"]
    with pytest.raises(ValueError, match="Frame 'F1' design data: k_major is required"):
        DD.assign_design(m, ["F1"], {"k_major": None})
    with pytest.raises(KeyError, match="unknown field kmajor"):
        DD.assign_design(m, ["F1"], {"kmajor": 1.0})
    with pytest.raises(ValueError, match="no frame"):
        DD.common_design(m, [])


def test_tables_show_the_design_data(tmp_path):
    doc = _three_beams()
    assert "Frame design data" not in input_tables(doc)
    with doc.edit():
        doc.model.materials["STEEL"].fy = 355e3
        doc.model.add_combination("ULS", {"DEAD": 1.35}, basis="EN1990")
        doc.model.add_combination("SLS", {"DEAD": 1.0})
        DD.assign_design(doc.model, ["F2"], {"l_ltb": 0.5, "ltb_restrained": True, "Cb": 1.3})
    doc.save(str(tmp_path / "m.scm"))
    doc = Document.open(str(tmp_path / "m.scm"))
    h, rows = build_table(doc, "Materials")
    assert {r[0]: r[h.index("fy")] for r in rows} == {"C30": "", "STEEL": 355e3}
    h, rows = build_table(doc, "Load combinations")
    assert {r[0]: r[h.index("Design basis")] for r in rows} == {
        "ULS": "EN 1990 (Eurocode checks)", "SLS": "Not for design"}
    assert "Frame design data" in input_tables(doc)
    h, rows = build_table(doc, "Frame design data")
    assert rows == [["F2", 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, "", 1.3, "Yes", "", ""]]


def test_p364_example_11_with_data_entered_in_the_interface():
    """[P364] Example 11 without its design data, then with fy, the design basis and the bracing set
    the way the dialogs do: ratios 0.62 and 0.97; reaction = load."""
    m = _ex11_model()
    m.materials["S275"].fy = None
    m.frame_design.clear()
    m.add_combination("ULS", {"L": 1.0})
    doc = Document(m)
    with doc.edit():
        mat = doc.model.materials["S275"]
        doc.model.materials["S275"] = DD.edited_material(
            mat, E=DD.parse_number(DD.number_text(mat.E), mat.E),
            nu=DD.parse_number(DD.number_text(mat.nu), mat.nu), fy=DD.parse_optional("275e3"))
        doc.model.add_combination("ULS", {"L": 1.0}, basis="EN1990")
        DD.assign_design(doc.model, ["C1"], {"braced_major": True, "braced_minor": True})
    a = Analysis(doc.model).run()
    assert abs(a.reaction("L", "A")[2] - 590.0) <= 1e-9 * 590.0
    ch = {c.name: c.ratio for c in check_members(a, EC3(ltb_method="rolled")).members["C1"].checks}
    assert ch[I61] == pytest.approx(0.62, rel=0.01) and ch[I62] == pytest.approx(0.97, rel=0.01)
