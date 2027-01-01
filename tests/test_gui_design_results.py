"""Member checks in the interface (roadmap 4.6b), the parts that need no screen: settings, running the
checks, colours, summary table, warnings and outdated results.

Reference: SCI P364 "Steel Building Design: Worked Examples - Open Sections", The Steel Construction
Institute, 2009, Example 11 (sheet 14: interaction ratios 0.62 and 0.97 of the "Blue Book approach").
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.design import CheckResult, DesignReport, MemberResult, check_members, member_html, ratio_text
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.design.ec3 import EC3
from rafistruct.gui import design_results as DR
from rafistruct.gui.document import Document
from rafistruct.gui.results import DESIGN_SUMMARY, build_table, export_excel, result_tables
from test_design_ec3_interaction import I61, I62, _ex11_model


def _ex11_doc():
    doc = Document(_ex11_model())
    doc.set_design_settings(DR.DesignSettings("EC3", {**DR.recommended_ec3(), "ltb_method": "rolled"}))
    a = doc.run_analysis()
    assert abs(a.reaction("L", "A")[2] - 590.0) <= 1e-9 * 590.0      # reaction = load
    return doc


def _member(*ratios, name="F"):
    """Member with one check per ratio; None = a check that is not supported."""
    return MemberResult(name, "code", [CheckResult(f"c{k}", "1", r, reason="" if r is not None else "why")
                                       for k, r in enumerate(ratios)])


def test_p364_example_11_numbers_shown():
    """Table, label and colour show the ratio of check_members, 0.97 in [P364] Example 11."""
    doc = _ex11_doc()
    report = doc.run_design()
    ref = check_members(doc.analysis, EC3(ltb_method="rolled")).members["C1"]
    assert report.members["C1"] == ref
    ch = {c.name: c.ratio for c in ref.checks}
    assert ch[I61] == pytest.approx(0.62, rel=0.01) and ch[I62] == pytest.approx(0.97, rel=0.01)
    h, (row,) = build_table(doc, DESIGN_SUMMARY)
    row = dict(zip(h, row))
    assert row["Ratio"] == pytest.approx(ref.ratio, abs=1e-3) and row["Ratio"] >= ref.ratio
    assert (row["Frame"], row["Section"], row["Status"], row["Governing check"], row["Combination"],
            row["Location"], row["Note"]) == ("C1", "203x203x46", "pass", I62, "ULS", "whole member", "")
    assert DR.member_label(ref) == ratio_text(ref.ratio) == f"{row['Ratio']:.3f}"
    assert DR.member_band(ref).key == "100"
    html = member_html(report, "C1")
    assert ratio_text(ref.ratio) in html and I61 in html and "1614.2 kN" in html
    with pytest.raises(KeyError, match="Frame 'X' is not in the design report"):
        member_html(report, "X")


def test_bands():
    """Limits belong to the lower band; only a ratio above 1 has the colour of failure."""
    keys = [DR.member_band(_member(r)).key for r in (0.0, 0.5, 0.5001, 0.7, 0.71, 0.9, 0.91, 1.0, 1.0001, 50.0)]
    assert keys == ["050", "050", "070", "070", "090", "090", "100", "100", "fail", "fail"]
    assert DR.member_label(_member(1.0001)) == "1.001"
    assert DR.member_band(None) is DR.UNCHECKED_BAND and DR.member_label(None) == ""
    assert len({b.color for b in DR.LEGEND}) == len(DR.LEGEND) == 7


def test_not_supported_never_looks_like_a_pass():
    for m, label in ((_member(None), "N/S"), (_member(0.2, None), "N/S"),
                     (_member(1.2, None), "N/S (1.200 fails)")):
        assert DR.member_band(m) is DR.NS_BAND and DR.member_label(m) == label
    report = DesignReport("code", "kN-m", {"A": _member(0.2, None, name="A"), "B": _member(0.6, name="B"),
                                           "C": _member(1.2, None, name="C"), "D": _member(1.3, name="D")})
    h, rows = DR.summary_table(report, min_ratio=0.8)
    k = h.index("Ratio")
    assert [(r[0], r[2], r[k]) for r in rows] == [
        ("A", "not supported", ""), ("C", "not supported", ""), ("D", "fail", 1.3)]
    assert rows[0][-1] == "why. Largest ratio of the checks that could be made: 0.200"
    assert rows[1][-1].endswith("1.200 (fails)")
    assert [r[0] for r in DR.summary_table(report)[1]] == ["A", "B", "C", "D"]
    assert DR.summary_text(report, 6) == ("code: 4 members checked, 1 pass, 1 fail, 2 not supported; "
                                          "2 frames not checked")


def test_results_are_dropped_when_anything_changes():
    doc = _ex11_doc()
    assert doc.design is None and DESIGN_SUMMARY not in result_tables(doc)
    seen = []
    doc.listeners.append(seen.append)
    doc.run_design()
    assert seen == ["design"] and doc.design is not None and DESIGN_SUMMARY in result_tables(doc)
    with doc.edit():
        doc.model.materials["S275"].fy = 235e3
    assert doc.design is None and DESIGN_SUMMARY not in result_tables(doc)
    with pytest.raises(RuntimeError, match="Analysis has not been run"):
        doc.run_design()
    doc.run_analysis()
    assert doc.design is None                              # a new analysis has no checks yet
    with pytest.raises(RuntimeError, match="The design check has not been run"):
        build_table(doc, DESIGN_SUMMARY)
    doc.run_design()
    doc.undo()
    assert doc.design is None
    doc.run_analysis()
    doc.run_design()
    doc.set_design_settings(doc.design_settings)            # nothing changed
    assert doc.design is not None
    doc.set_design_settings(DR.DesignSettings())
    assert doc.design is None and doc.analysis is not None
    # a check that cannot run leaves no older results
    doc.run_design()
    doc.model.combinations["ULS"].basis = None
    with pytest.raises(ValueError, match="No load combination has the design basis EN 1990"):
        doc.run_design()
    assert doc.design is None


def test_settings(tmp_path):
    s = DR.DesignSettings()
    assert s.make().parameters() == EC3().parameters()
    assert isinstance(DR.DesignSettings("AISC360_22").make(), AISC360_22)
    with pytest.raises(ValueError, match="gamma_M1 must be a positive number"):
        DR.DesignSettings("EC3", {**DR.recommended_ec3(), "gamma_M1": 0.0}).make()
    with pytest.raises(ValueError, match="Design code 'X' is not one of"):
        DR.DesignSettings("X").make()
    with pytest.raises(ValueError, match="Design settings of the file"):
        DR.DesignSettings.from_dict({"ec3": {"gamma_M9": 1.0}})
    # saved with the model; a file without them opens with the recommended values
    doc = Document(_ex11_model())
    doc.set_design_settings(DR.DesignSettings("EC3", {**DR.recommended_ec3(), "gamma_M1": 1.1, "eta": 1.0}))
    assert doc.dirty
    p = tmp_path / "m.scm"
    doc.save(str(p))
    assert Document.open(str(p)).design_settings == doc.design_settings
    d = json.loads(p.read_text(encoding="utf-8"))
    del d["gui"]["design"]
    p.write_text(json.dumps(d), encoding="utf-8")
    assert Document.open(str(p)).design_settings == DR.DesignSettings()


def _portal():
    """Two-span steel beam B1, B2 in a line on three columns (the last one concrete)."""
    m = Model("portal", "kN-m")
    m.add_material(Material("S235", 2.1e8, 0.3, 78.5, fy=235e3))
    m.add_material(Material("C30", 3.2e7, 0.2, 25.0))
    m.add_section(Section.i_shape("IPE", "S235", 0.3, 0.15, 0.0107, 0.0071, 0.015))
    m.add_section(Section.i_shape("HE", "S235", 0.2, 0.2, 0.015, 0.009, 0.018))
    m.add_section(Section.rectangle("RC", "C30", 0.3, 0.3))
    for k, x in enumerate((0.0, 6.0, 12.0)):
        m.add_node(f"A{k}", x, 0, 0, restraint=FIXED)
        m.add_node(f"T{k}", x, 0, 4.0)
    for k, sec in enumerate(("HE", "HE", "RC")):
        m.add_frame(f"C{k}", f"A{k}", f"T{k}", sec)
    m.add_frame("B1", "T0", "T1", "IPE")
    m.add_frame("B2", "T1", "T2", "IPE")
    m.add_load_case("Q")
    for f in ("B1", "B2"):
        m.add_distributed_load("Q", f, "Gravity", 10.0)
    m.add_combination("ULS", {"Q": 1.5}, basis="EN1990")
    return m


def test_selected_frames_and_excel(tmp_path):
    doc = Document(_portal())
    a = doc.run_analysis()
    assert abs(a.base_reaction("Q")[2] - 120.0) <= 1e-9 * 120.0      # reaction = load
    r = doc.run_design(["B1", "C2"])
    assert list(r.members) == ["B1", "C2"]
    assert DR.member_band(r.members.get("B2")) is DR.UNCHECKED_BAND
    assert r.members["C2"].status == "not supported"                 # concrete column
    p = tmp_path / "d.xlsx"
    export_excel(str(p), doc, [DESIGN_SUMMARY])
    from openpyxl import load_workbook
    ws = load_workbook(p)[DESIGN_SUMMARY]
    head = [c.value for c in ws[1]]
    ratio = ws.cell(2, head.index("Ratio") + 1)
    assert ratio.value == pytest.approx(r.members["B1"].ratio, abs=1e-3) and ratio.number_format == "0.000"
    assert ws.cell(3, head.index("Status") + 1).value == "not supported"
    assert ws.cell(3, head.index("Ratio") + 1).value in (None, "")


def test_warning_for_frames_that_continue():
    m = _portal()
    names = list(m.frames)
    assert DR.continued_frames(m, names) == ["B1", "B2"]             # the columns stand alone
    assert DR.continued_frames(m, ["B2"]) == ["B2"]
    m.set_frame_design("B1", l_ltb=2.0)
    assert DR.continued_frames(m, names) == ["B2"]
    m.frames["B1"].section = "HE"                                    # another section
    assert DR.continued_frames(m, names) == []
    m.frames["B1"].section = "IPE"
    m.nodes["T2"].z = 5.0                                            # not in a line
    assert DR.continued_frames(m, names) == []
    assert DR.continued_warning([]) == ""
    text = DR.continued_warning([f"F{k}" for k in range(10)])
    assert text.startswith("10 frames continue") and "F7 and 2 more" in text and "F8" not in text


def test_model_without_frames():
    m = Model("empty", "kN-m")
    with pytest.raises(ValueError, match="no frames to check"):
        DR.run_checks(Analysis(m), DR.DesignSettings())


def test_tcvn_settings_and_check(tmp_path):
    """TCVN 5575 in the interface: settings saved with the model, checks with TCVN 2737 combinations."""
    from rafistruct.design.tcvn5575_2024 import TCVN5575
    m = _portal()
    m.combinations["ULS"].basis = "TCVN2737"
    doc = Document(m)
    s = DR.DesignSettings("TCVN5575_2024", tcvn={"gamma_m": 1.05})
    doc.set_design_settings(s)
    p = tmp_path / "m.scm"
    doc.save(str(p))
    assert Document.open(str(p)).design_settings == s
    assert DR.DesignSettings.from_dict({"code": "EC3"}).tcvn == {"gamma_m": None}      # older file
    doc.run_analysis()
    r = doc.run_design()
    assert r.code == TCVN5575.name and r.parameters["gamma_m"] == 1.05
    b1 = {c.name: c for c in r.members["B1"].checks}
    assert b1["shear V2"].ratio > 0.0 and r.members["C2"].status == "not supported"
    with pytest.raises(ValueError, match="gamma_m must be at least 1.0"):
        DR.DesignSettings("TCVN5575_2024", tcvn={"gamma_m": 0.5}).make()
