"""Concrete design in the interface (roadmap 3.5 to 3.8): reinforcement input, settings, colours, tables and saved files.

The numbers come from ``rafistruct.design`` (compared with published examples in test_design_ec2.py and test_design_aci318.py); here only their way to the screen is
tested. Reference of the beam: CSI Software Verification, EN 2-2004 Example 001 (As = 916 mm2, Asw/s = 249.5 mm2/m).
"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rafistruct import FrameDesign, Model, RebarLayout, Section
from rafistruct.design.results import FAIL, NEEDS_STEEL, NOT_SUPPORTED, PASS
from rafistruct.gui import design_data as DD
from rafistruct.gui import design_results as DR
from rafistruct.gui.document import Document
from rafistruct.gui.results import DESIGN_SUMMARY, REINFORCEMENT, build_table, result_tables
from test_design_aci318 import beam_model as aci_beam_model
from test_design_ec2 import beam_model, given
from test_gui_design_results import _member

BEAM = RebarLayout("beam", 0.02, cover_top=0.06, cover_bottom=0.06)


def _doc(rebar=BEAM, **design):
    doc = Document(beam_model(rebar, **design).model)
    doc.set_design_settings(DR.DesignSettings("EC2"))
    a = doc.run_analysis()
    assert abs(a.base_reaction("G")[2] - 6.0 * 36.67) <= 1e-9 * 220.0
    return doc


def test_beam_without_steel_never_looks_like_a_pass():
    doc = _doc()
    m = doc.run_design().members["1"]
    assert m.status == NEEDS_STEEL
    assert DR.member_band(m) is DR.STEEL_BAND and DR.member_label(m) == "steel?"
    assert DR.STEEL_BAND in DR.legend(doc.design) and DR.STEEL_BAND.color not in {b.color for b in DR.LEGEND}
    h, (row,) = DR.summary_table(doc.design, min_ratio=5.0)                 # never hidden
    row = dict(zip(h, row))
    assert row["Status"] == NEEDS_STEEL and row["Ratio"] == "" and row["Note"].startswith("Needed: bottom")
    assert DR.summary_text(doc.design, 1).endswith("0 pass, 0 fail, 0 not supported, 1 need reinforcement")
    h, rows = build_table(doc, REINFORCEMENT)
    by = {r[2]: dict(zip(h, r)) for r in rows}
    assert by["bottom bars, middle"]["Needed"] == 916 and by["bottom bars, middle"]["Result"] == "not given"
    assert by["stirrup legs"]["Needed"] == pytest.approx(249.5, abs=0.6)
    assert by["largest spacing of stirrups or ties"]["Needed"] == pytest.approx(0.75 * 490.0, abs=0.6)


def test_given_steel_in_table_and_colours():
    doc = _doc(given())
    m = doc.run_design().members["1"]
    assert m.status == PASS and DR.member_band(m).key == "100" and DR.legend(doc.design) == DR.LEGEND
    h, rows = build_table(doc, REINFORCEMENT)
    by = {r[2]: dict(zip(h, r)) for r in rows}
    assert by["bottom bars, middle"]["Given"] == 942 and {r["Result"] for r in by.values()} == {"enough"}
    assert by["stirrup legs"]["Given"] == round(2 * math.pi * 16.0 / 0.2)
    doc = _doc(given(bottom_m=700e-6, tie_spacing=0.4))
    assert doc.run_design().members["1"].status == FAIL
    by = {r[2]: r[-1] for r in build_table(doc, REINFORCEMENT)[1]}
    assert by["bottom bars, middle"] == by["largest spacing of stirrups or ties"] == "not enough"


def test_aci_beam_and_column_from_the_settings():
    """ACI 318-19 uses the ASCE 7 combinations only, and its results have the same names in the table."""
    doc = Document(aci_beam_model(BEAM).model)
    doc.set_design_settings(DR.DesignSettings("ACI318_19"))
    assert DR.DesignSettings.from_dict(doc.design_settings.to_dict()) == doc.design_settings
    a = doc.run_analysis()
    assert a.base_reaction("D")[2] == pytest.approx(240.0, rel=1e-9)
    report = doc.run_design()
    assert report.code.startswith("ACI CODE-318-19") and report.members["1"].status == NEEDS_STEEL
    by = {r[2]: r for r in build_table(doc, REINFORCEMENT)[1]}
    assert {"bottom bars, middle", "stirrup legs", "largest spacing of stirrups or ties"} <= set(by)
    values = {c.name: c for c in report.members["1"].checks}["bottom steel"].values
    assert dict(zip(build_table(doc, REINFORCEMENT)[0], by["bottom bars, middle"]))["Needed"] == round(values["As,req m"])
    doc = _doc()                                                             # a model with EN 1990 combinations only
    doc.set_design_settings(DR.DesignSettings("ACI318_19"))
    with pytest.raises(ValueError, match="ASCE"):
        doc.run_design()


def test_mixed_status_of_a_member():
    """Not supported and fail are stronger than "needs reinforcement"."""
    need = _member(0.5)
    need.checks[0].ratio, need.checks[0].reason, need.checks[0].to_reinforce = None, "bars", True
    both = _member(0.5, None)
    both.checks += need.checks
    assert need.status == NEEDS_STEEL and both.status == NOT_SUPPORTED and DR.member_band(both) is DR.NS_BAND
    fails = _member(1.5)
    fails.checks += need.checks
    assert fails.status == FAIL and DR.member_band(fails).key == "fail"


def test_table_only_for_concrete():
    doc = _doc()
    assert REINFORCEMENT not in result_tables(doc)
    doc.run_design()
    assert {DESIGN_SUMMARY, REINFORCEMENT} <= set(result_tables(doc))
    doc.set_design_settings(DR.DesignSettings("EC3"))
    assert REINFORCEMENT not in result_tables(doc)


def test_settings_are_saved_and_checked(tmp_path):
    s = DR.DesignSettings("EC2", ec2={**DR.recommended_ec2(), "alpha_cc": 0.85, "gamma_c": 1.4})
    code = s.make()
    assert code.alpha_cc == 0.85 and code.C_Rdc == pytest.approx(0.18 / 1.4)
    doc = _doc()
    doc.set_design_settings(s)
    doc.save(str(tmp_path / "a.scm"))
    assert Document.open(str(tmp_path / "a.scm")).design_settings == s
    old = s.to_dict()
    del old["ec2"]                                                           # a file of an earlier version
    assert DR.DesignSettings.from_dict(old).ec2 == DR.recommended_ec2()
    with pytest.raises(ValueError, match="gamma_c"):
        DR.DesignSettings("EC2", ec2={**DR.recommended_ec2(), "gamma_c": 0.0}).make()


def test_steel_area_text():
    assert DD.steel_area("942") == 942.0 and DD.steel_area(" ") is None
    assert DD.steel_area("3D20") == pytest.approx(3 * math.pi * 100.0)
    assert DD.steel_area("2d20 + 1Ø16") == pytest.approx(math.pi * (200.0 + 64.0))
    assert DD.steel_area("4D9,5") == pytest.approx(math.pi * 9.5 ** 2)
    for bad in ("3D", "D20", "3x20", "2D20+"):
        with pytest.raises(ValueError, match="number of bars"):
            DD.steel_area(bad)


@pytest.mark.parametrize("units, unit, one", [("kN-m", "mm", 1e-3), ("N-mm", "mm", 1.0), ("kip-ft", "in", 1.0 / 12.0), (None, "mm", 1e-3)])
def test_reinforcement_in_the_units_of_the_dialog(units, unit, one):
    m = Model("m", units=units)
    name, k = DD.rebar_unit(m)
    assert name == unit and k == pytest.approx(one)
    values = dict(kind="beam", bar_diameter=20.0, cover_top=50.0, cover_bottom=45.0, bottom_m=942.0, tie_diameter=8.0, tie_spacing=150.0, tie_legs_2=2)
    r = DD.rebar_layout(m, values)
    assert r.cover_top == pytest.approx(50.0 * one) and r.bottom_m == pytest.approx(942.0 * one ** 2) and r.tie_legs_2 == 2
    shown = DD.rebar_shown(m, r)
    assert {k: shown[k] for k in values} == values
    assert DD.rebar_layout(m, shown) == r                                    # opening and closing the dialog changes nothing
    with pytest.raises(ValueError, match="bar diameter"):
        DD.rebar_layout(m, {**values, "bar_diameter": None})
    with pytest.raises(ValueError, match="tie_legs_2"):
        DD.rebar_layout(m, {**values, "tie_legs_2": 2.5})


def test_column_reminder_and_interaction():
    column = RebarLayout("column", 0.02, 0.05, 3, 3, tie_diameter=0.008, tie_spacing=0.2, tie_legs_2=2, tie_legs_3=2)
    doc = _doc(column)
    report = doc.run_design()
    assert DR.unbraced_columns(report) == ["1"] and "1" in DR.unbraced_warning(["1"])
    curves = DR.interaction(doc.analysis, doc.design_settings, "1")
    assert len(curves.axis3) > 20 and curves.governing in curves.rows
    doc = _doc(column, k_major=1.5, braced_minor=True)
    assert DR.unbraced_columns(doc.run_design()) == [] and DR.unbraced_warning([]) == ""
    doc = _doc()
    doc.run_design()
    assert DR.interaction(doc.analysis, doc.design_settings, "1") is None
    assert DR.interaction(doc.analysis, DR.DesignSettings("EC3"), "1") is None


def test_design_data_fields():
    m = beam_model(BEAM).model
    DD.assign_design(m, ["1"], {"phi_ef": 1.2, "compatibility_torsion": True})
    assert m.frame_design["1"] == FrameDesign(phi_ef=1.2, compatibility_torsion=True)
    assert DD.common_design(m, ["1"])["phi_ef"] == 1.2


def test_dialogs(qapp_or_skip):
    from rafistruct.gui import dialogs as D
    from rafistruct.gui.design_ui import DesignSettingsDialog
    doc = _doc(given())
    d = D.ReinforcementDialog(doc, doc.model.sections["B"].rebar)
    assert d.layout_data() == doc.model.sections["B"].rebar
    d.areas["bottom_m"].setText("4D20")
    assert d.layout_data().bottom_m == pytest.approx(4 * math.pi * 1e-4)
    d.areas["bottom_m"].setText("")
    assert d.layout_data().bottom_m is None
    d.kind.setCurrentIndex(d.kind.findData(None))
    assert d.layout_data() is None
    s = D.SectionDialog(doc, doc.model.sections["B"], None)
    assert s.section() == doc.model.sections["B"]
    s.rect_h.setText("0.6")
    assert s.section().rebar == doc.model.sections["B"].rebar and s.section().dims["depth"] == 0.6
    s.rebar = None
    assert s.section().rebar is None and isinstance(s.section(), Section)
    e = DesignSettingsDialog(doc.design_settings)
    assert e.settings() == doc.design_settings
    e.ec2["alpha_cc"].setText("0.85")
    assert e.settings().ec2["alpha_cc"] == 0.85


@pytest.fixture
def qapp_or_skip(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ModuleNotFoundError)
    return widgets.QApplication.instance() or widgets.QApplication([])


def test_tcvn_5574_from_the_dialogs(qapp_or_skip, tmp_path):
    """Class and grades chosen in the material dialog, factors in the settings, needed steel in the table, saved file."""
    from rafistruct.gui import dialogs as D
    from rafistruct.gui.design_ui import DesignSettingsDialog
    from test_design_tcvn5574 import beam_model as tcvn_beam_model
    doc = Document(tcvn_beam_model(RebarLayout("beam", 0.02, cover_top=0.05, cover_bottom=0.05)).model)
    d = D.MaterialDialog(doc, doc.model.materials["B25"])
    assert d.material() == doc.model.materials["B25"]
    d.concrete["concrete_class"].setCurrentText("B30")
    d._fill_class()
    d.concrete["rebar_grade"].setCurrentText("CB500-V")
    m = d.material()
    assert (m.concrete_class, m.rebar_grade, m.tie_grade, m.nu, m.alpha) == ("B30", "CB500-V", "CB240-T", 0.2, 1e-5)
    assert m.E == pytest.approx(32.5e6)                                      # Table 10, kN/m2
    e = DesignSettingsDialog(DR.DesignSettings("TCVN5574_2018"))
    assert e.settings() == DR.DesignSettings("TCVN5574_2018") and e.settings().make().gamma_b3 == 0.85
    e.tcvn5574["gamma_b1"].setText("1.0")
    s = e.settings()
    assert s.make().gamma_b1 == 1.0
    old = s.to_dict()
    del old["tcvn5574"]                                                      # a file of an earlier version
    assert DR.DesignSettings.from_dict(old).tcvn5574 == {"gamma_b1": 0.9, "gamma_b3": 0.85}
    old["tcvn5574"] = {"gamma_b1": 1.0, "beam_method": "SAP2000", "column_method": "SAP2000"}      # two keys that version 1.0 no longer has
    assert DR.DesignSettings.from_dict(old) == s
    doc.set_design_settings(s)
    a = doc.run_analysis()
    assert a.base_reaction("G")[2] == pytest.approx(180.0, rel=1e-9)
    report = doc.run_design()
    assert report.parameters == {"gamma_b1": 1.0, "gamma_b3": 0.85} and report.members["1"].status == NEEDS_STEEL
    by = {r[2]: r for r in build_table(doc, REINFORCEMENT)[1]}
    assert {"bottom bars, middle", "stirrup legs", "largest spacing of stirrups or ties"} <= set(by)
    doc.save(str(tmp_path / "a.scm"))
    back = Document.open(str(tmp_path / "a.scm"))
    assert back.design_settings == s and back.model.materials["B25"].concrete_class == "B25"
    DD.assign_design(doc.model, ["1"], {"long_term_share": 0.6})
    assert doc.model.frame_design["1"].long_term_share == 0.6 and DD.common_design(doc.model, ["1"])["long_term_share"] == 0.6
