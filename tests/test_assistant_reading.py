"""Tools with which an assistant program (Claude Desktop) reads the open model.

References: statics of a simply supported beam (M = w L^2 / 8, V = w L / 2, reactions = load), and SCI P364 "Steel Building
Design: Worked Examples - Open Sections", The Steel Construction Institute, 2009, Example 11 (sheet 14, ratio 0.97).
"""
import json

import numpy as np
import pytest

from rafistruct import FIXED, Material, Model, Section
from rafistruct.assistant import reading
from rafistruct.design import CheckResult, DesignReport, MemberResult
from rafistruct.gui.document import Document
from test_gui_design_results import _ex11_doc

W, L = 10.0, 6.0


def _beams(run=True) -> Document:
    """Two simply supported beams along X; B2 has twice the load of B1. An envelope of G and 1.5 G."""
    m = Model("Beams", units="kN-m")
    m.add_material(Material("S", E=2.1e8, nu=0.3))
    m.add_section(Section.rectangle("R", "S", 0.4, 0.2))
    m.add_load_case("G")
    for k in (1, 2):
        m.add_node(f"A{k}", 0, 5.0 * k, 0, (True, True, True, True, False, False))
        m.add_node(f"C{k}", L, 5.0 * k, 0, (False, True, True, False, False, False))
        m.add_frame(f"B{k}", f"A{k}", f"C{k}", "R")
        m.add_distributed_load("G", f"B{k}", "Gravity", W * k)
    m.add_combination("U", {"G": 1.5})
    m.add_combination("ENV", {"G": 1.0, "U": 1.0}, "envelope")
    doc = Document(m)
    if run:
        doc.run_analysis()
    return doc


def _rows(answer):
    return [dict(zip(answer["columns"], r)) for r in answer["rows"]]


def test_largest_moment_and_equilibrium():
    doc = _beams()
    first = _rows(reading.call(doc, "read_table", {"table": "Frame forces", "cases": ["G"], "largest": "M3"}))[0]
    assert (first["Frame"], first["Station"]) == ("B2", L / 2)
    assert first["M3"] == pytest.approx(2 * W * L ** 2 / 8, rel=1e-6)
    total, = _rows(reading.call(doc, "read_table", {"table": "Base reactions", "cases": ["G"]}))
    assert total["Total FZ"] == pytest.approx(3 * W * L, rel=1e-9)       # reaction = load
    reactions = _rows(reading.call(doc, "read_table", {"table": "Support reactions", "cases": ["G"], "objects": ["A1"]}))
    assert [r["FZ"] for r in reactions] == pytest.approx([W * L / 2])


def test_envelope_has_max_and_min():
    rows = _rows(reading.call(_beams(), "read_table", {"table": "Frame forces", "cases": ["ENV"], "objects": ["B1"], "stations": 3}))
    middle = {r["Step"]: r["M3"] for r in rows if r["Station"] == L / 2}
    assert middle == pytest.approx({"Max": 1.5 * W * L ** 2 / 8, "Min": W * L ** 2 / 8}, rel=1e-6)


def test_rows_left_out_are_stated():
    doc = _beams()
    args = {"table": "Frame forces", "stations": 11}
    full = reading.call(doc, "read_table", {**args, "limit": 200})
    part = reading.call(doc, "read_table", {**args, "offset": 5, "limit": 7})
    assert "note" not in full and full["total_rows"] == part["total_rows"] == len(full["rows"])
    assert part["rows"] == full["rows"][5:12] and part["note"].startswith(f"Rows 6 to 12 of {full['total_rows']}.")
    assert "No rows" in reading.call(doc, "read_table", {**args, "offset": 10 ** 6})["note"]


def test_no_results_is_an_error_not_zero():
    doc = _beams(run=False)
    o = reading.call(doc, "model_overview")
    assert o["analysis"]["run"] is False and o["result_tables"] == [] and o["design_check"]["run"] is False
    with pytest.raises(ValueError, match="analysis has not been run"):
        reading.call(doc, "read_table", {"table": "Frame forces"})
    with pytest.raises(ValueError, match="has not been run"):
        reading.call(doc, "member_check", {"frame": "B1"})
    doc = _beams()
    with doc.edit("move"):
        doc.model.nodes["C1"].x = 7.0
    with pytest.raises(ValueError, match="analysis has not been run"):      # old results are never read
        reading.call(doc, "read_table", {"table": "Base reactions"})


def test_undeclared_units_are_not_guessed():
    doc = _beams()
    assert reading.call(doc, "model_overview")["units"].startswith("force kN, length m, moment kN*m")
    doc.model.units = None
    assert "not declared" in reading.call(doc, "model_overview")["units"]


def test_member_check_p364_example_11():
    doc = _ex11_doc()
    doc.run_design()
    answer = reading.call(doc, "member_check", {"frame": "C1"})
    assert answer["ratio"] == pytest.approx(0.97, rel=0.01) and answer["status"] == "pass" and answer["units"] == "N, mm, MPa"
    assert "note" not in answer
    assert all(c["clause"] for c in answer["checks"])


def test_not_supported_member_is_not_a_pass():
    doc = _beams()
    member = MemberResult("B1", "EC3", [CheckResult("bending", "6.2.5", 0.4), CheckResult("torsion", "6.2.7", reason="torsion")])
    doc._design = (doc.analysis, DesignReport("EC3", "kN-m", {"B1": member}))
    answer = reading.call(doc, "member_check", {"frame": "B1"})
    assert answer["status"] == "not supported" and answer["reason"] == "torsion" and "not verified" in answer["note"]
    with pytest.raises(ValueError, match="'B2' was not checked"):
        reading.call(doc, "member_check", {"frame": "B2"})


def test_check_model_names_the_elements():
    doc = _beams(run=False)
    assert reading.call(doc, "check_model")["problems"] == []
    doc.model.add_node("X", 3.0, 5.0, 0.0)          # on beam B1, not connected
    found = reading.call(doc, "check_model")["problems"]
    assert ["node X", "frame B1"] in [p["elements"] for p in found]


def test_selection_is_shown_and_read():
    doc = _beams()
    seen = []
    doc.listeners.append(seen.append)
    assert reading.call(doc, "select_elements", {"frames": ["B2"], "nodes": ["A1"]}) == reading.call(doc, "selection")
    assert doc.selection == {("frame", "B2"), ("node", "A1")} and seen == ["selection"]
    with pytest.raises(ValueError, match="frame 'B9'"):
        reading.call(doc, "select_elements", {"frames": ["B9"]})
    assert doc.selection == {("frame", "B2"), ("node", "A1")}


def test_user_guide():
    doc = _beams()
    titles = reading.call(doc, "user_guide")["chapters"]
    texts = {t: reading.call(doc, "user_guide", {"chapter": t})["text"] for t in titles}
    assert all(t in texts[t].splitlines()[0] and len(texts[t]) > len(t) + 5 for t in titles)
    assert texts["Signs of the frame forces"] in texts["9. Results"] and "## 10." not in texts["9. Results"]


@pytest.mark.parametrize("name, arguments, text", [
    ("delete_model", {}, "no tool"),
    ("read_table", {}, "'table' is missing"),
    ("read_table", {"table": "Nodes", "rows": 3}, "unknown argument 'rows'"),
    ("read_table", {"table": "Nodes", "limit": "3"}, "of type integer"),
    ("read_table", {"table": "Nodes", "limit": 10 ** 6}, "limit from 1"),
    ("read_table", {"table": "Nodes", "objects": "A1"}, "a list of texts"),
    ("read_table", {"table": "Nodes", "objects": ["Q"]}, "no node 'Q'"),
    ("read_table", {"table": "Nodes", "cases": ["G"]}, "has no load cases"),
    ("read_table", {"table": "Base reactions", "objects": ["A1"]}, "has no elements"),
    ("read_table", {"table": "Frame forces", "cases": ["Q"]}, "'Q'"),
    ("read_table", {"table": "Frame forces", "largest": "M9"}, "no column 'M9'"),
    ("read_table", {"table": "Frame forces", "stations": 1}, "stations"),
    ("read_table", {"table": "Loads of the moon"}, "no table"),
    ("user_guide", {"chapter": "Moon"}, "no chapter"),
    ("member_check", {"frame": "Q"}, "no frame 'Q'")])
def test_wrong_arguments_are_named(name, arguments, text):
    with pytest.raises(ValueError, match=text):
        reading.call(_beams(), name, arguments)


def test_reading_changes_nothing_and_gives_json():
    """Every table can be read and written as JSON with the numbers of the analysis; the model and its results stay."""
    doc = _beams()
    before, analysis = json.dumps(doc.file_data(), sort_keys=True), doc.analysis
    o = reading.call(doc, "model_overview")
    for t in (*o["input_tables"], *o["result_tables"]):
        json.dumps(reading.call(doc, "read_table", {"table": t}), allow_nan=False)
    for r in _rows(reading.call(doc, "read_table", {"table": "Joint displacements", "cases": ["U"]})):
        exact = doc.analysis.displacement("U", r["Node"])
        shown = np.array([r[k] for k in ("UX", "UY", "UZ", "RX", "RY", "RZ")])
        assert np.all(np.abs(shown - exact) <= 1e-6 * np.abs(exact).max())
    for t in reading.TOOLS.values():
        json.dumps(t.schema())
        assert set(t.required) <= set(t.properties)
    for name in ("check_model", "selection", "user_guide"):
        reading.call(doc, name)
    assert json.dumps(doc.file_data(), sort_keys=True) == before
    assert doc.analysis is analysis and not doc.dirty and not doc.can_undo()
