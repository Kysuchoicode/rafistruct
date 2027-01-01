"""Calculation report (ROADMAP 16.3): contents, settings, layout, Word file, details of the last run. The PDF is written in the smoke test.

Reference: the results of Analysis, read directly; sums and widths by hand; the Word file is read again with python-docx."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from rafistruct import Combination, Material, Section
from rafistruct.combinations_common import definition
from rafistruct.design import FAIL, DesignReport, to_html
from rafistruct.gui import checks as CH
from rafistruct.gui import report as RP
from rafistruct.gui import run_details as RD
from rafistruct.gui import templates
from rafistruct.gui.document import Document
from rafistruct.gui.page_layout import PageSetup
from rafistruct.model import Group


@pytest.fixture(scope="module")
def doc():
    d = templates.frame_3d(2, 6.0, 1, 5.0, 2, 3.6)
    m = d.model
    m.name = "Report <test> & more"
    cases = list(m.load_cases)
    m.combinations.clear()
    m.combinations["U1"] = Combination("U1", {cases[0]: 1.35, cases[1]: 1.5}, basis="EN1990")
    m.combinations["U2"] = Combination("U2", {cases[0]: 1.0, cases[1]: -1.5}, basis="EN1990")
    m.combinations["ENV"] = Combination("ENV", {"U1": 1.0, "U2": 1.0}, "envelope")
    assert CH.run(d) is None
    return d


def _titles(blocks):
    return [x.text for x in blocks if isinstance(x, RP.Heading)]


def _after(blocks, title, kind=RP.Grid):
    k = next(k for k, x in enumerate(blocks) if isinstance(x, RP.Heading) and x.text == title)
    return next(x for x in blocks[k + 1:] if isinstance(x, kind))


def _texts(blocks):
    return " ".join(x.text for x in blocks if isinstance(x, RP.Text))


def test_definition_of_a_combination():
    assert definition(Combination("C", {"DEAD": 1.35, "LIVE": 1.5, "WIND": -0.9})) == "1.35 DEAD + 1.5 LIVE - 0.9 WIND"
    assert definition(Combination("C", {"DEAD": 1.0, "WIND": -1.0})) == "DEAD - WIND"
    assert definition(Combination("C", {"WIND": -1.0, "DEAD": 0.9})) == "-WIND + 0.9 DEAD"
    assert definition(Combination("E", {"C1": 1.0, "C2": 1.2}, "envelope")) == "largest and smallest of: C1; 1.2 C2"


def test_combinations_are_listed_with_their_factors(doc):
    rows = _after(RP.build(doc, RP.ReportSetup()), "Definition of the load combinations").rows
    a, b = list(doc.model.load_cases)[:2]
    assert [r[:2] for r in rows] == [["U1", f"1.35 {a} + 1.5 {b}"], ["U2", f"{a} - 1.5 {b}"], ["ENV", "largest and smallest of: U1; U2"]]


def test_largest_reactions_equal_those_of_the_analysis(doc):
    names = ["U1", "U2"]
    grid = _after(RP.build(doc, RP.ReportSetup(cases=names)), "Reactions at the supports")
    supports = [n for n, x in doc.model.nodes.items() if any(x.restraint)]
    assert len(grid.rows) == 2 * len(supports)
    for row in grid.rows:
        values = np.array([doc.analysis.support_reaction(c, row[0]) for c in names])
        for k in range(6):
            text, case = row[k + 2].split("\n")
            wanted = values[:, k].max() if row[1] == "Max" else values[:, k].min()
            assert float(text) == pytest.approx(wanted, rel=1e-3, abs=1e-6 * np.abs(values).max())
            assert doc.analysis.support_reaction(case, row[0])[k] == pytest.approx(wanted, abs=1e-6 * np.abs(values).max())


def test_every_value_and_envelopes(doc):
    grid = _after(RP.build(doc, RP.ReportSetup(cases=["U1", "ENV"], values=RP.EVERY)), "Reactions at the supports")
    n = sum(any(x.restraint) for x in doc.model.nodes.values())
    assert len(grid.rows) == 3 * n and [r[2] for r in grid.rows[:n + 2]] == [""] * n + ["Max", "Min"]


def test_extremes_by_hand():
    rows = [["N1", "A", "", 1.0, -5.0], ["N1", "B", "", 3.0, 2.0], ["N2", "A", "", 0.0, 7.0]]
    assert RP.extremes(rows, 1, 1) == [["N1", "Max", (3.0, "B"), (2.0, "B")], ["N1", "Min", (1.0, "A"), (-5.0, "A")],
                                       ["N2", "Max", (0.0, "A"), (7.0, "A")], ["N2", "Min", (0.0, "A"), (7.0, "A")]]


def test_groups_limit_the_elements_and_the_report_says_so(doc):
    m = doc.model
    frame = next(iter(m.frames))
    m.groups["G1"] = Group("G1", frames=(frame,))
    try:
        blocks = RP.build(doc, RP.ReportSetup(groups=["G1"]))
        assert [r[0] for r in _after(blocks, "Frames").rows] == [frame]
        assert {r[0] for r in _after(blocks, "Nodes and supports").rows} == {m.frames[frame].node_i, m.frames[frame].node_j}
        assert dict(blocks[1].rows)["Elements in this report"].startswith("only groups G1: 2 nodes, 1 frames")
    finally:
        del m.groups["G1"]


def test_what_is_missing_is_said(doc):
    d = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6)
    blocks = RP.build(d, RP.ReportSetup())
    assert "The analysis was not run" in _texts(blocks) and "The members were not checked" in _texts(blocks)
    assert dict(blocks[1].rows)["Member checks"] == "not run"
    left = dict(RP.build(doc, RP.ReportSetup(sections=["materials"]))[1].rows)["Left out of this report"]
    assert "Load combinations" in left and "Member checks" in left and "Storey drifts" not in left


def test_cases_that_were_not_run_are_named(doc):
    d = Document(doc.model)
    first, second = list(d.model.load_cases)[:2]
    assert CH.run(d, [first]) is None
    blocks = RP.build(d, RP.ReportSetup(cases=[first, "U1", second]))
    assert f"Without results, because not all load cases were run: {second}, U1." in _texts(blocks)
    assert {r[2].split("\n")[1] for r in _after(blocks, "Reactions at the supports").rows} == {first}


def test_setup_is_checked_and_saved_with_the_model(doc, tmp_path):
    for bad, text in ((RP.ReportSetup(cases=["X"]), "X"), (RP.ReportSetup(groups=["Y"]), "Y"), (RP.ReportSetup(sections=[]), "section"),
                      (RP.ReportSetup(cases=[]), "at least one"), (RP.ReportSetup(sections=["zz"]), "zz"), (RP.ReportSetup(details="?"), "?")):
        with pytest.raises(ValueError, match=text.replace("?", r"\?")):
            RP.build(doc, bad)
    setup = RP.ReportSetup("My title", ["materials"], ["U1"], [], RP.EVERY, RP.NO_DETAILS, True)
    doc.report_setup = setup.to_dict()
    path = str(tmp_path / "m.scm")
    doc.save(path)
    again = Document.open(path)
    assert RP.ReportSetup.from_dict(again.report_setup) == setup and again.last_run == doc.last_run
    data = json.load(open(path, encoding="utf-8"))
    del data["gui"]["report"], data["gui"]["last_run"]              # a file of an older version
    json.dump(data, open(path, "w", encoding="utf-8"))
    old = Document.open(path)
    assert RP.ReportSetup.from_dict(old.report_setup) == RP.ReportSetup() and old.last_run is None
    doc.report_setup = {}


def test_details_of_the_last_run(doc):
    run, m = doc.last_run, doc.model
    fixed = sum(sum(n.restraint) for n in m.nodes.values())
    floors = len(m.diaphragms)
    assert (run.status, run.nodes, run.dofs) == (RD.FINISHED, len(m.nodes), 6 * len(m.nodes))
    if not floors:
        assert run.unknowns == 6 * len(m.nodes) - fixed
    assert run.seconds > 0.0 and run.largest_error <= 1e-9 and run.combinations == 3
    text = RD.log_text(run)
    assert "Equations solved" in text and all(c in text for c in m.load_cases)
    assert RD.RunDetails.from_dict(json.loads(json.dumps(run.to_dict()))) == run


def test_a_failed_run_is_kept_with_its_reason():
    d = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6)
    for n in d.model.nodes.values():
        n.restraint = (False,) * 6
    assert CH.run(d) is not None
    assert d.last_run.status == RD.FAILED and d.last_run.error and d.last_run.unknowns is None
    assert d.last_run.error in RD.log_text(d.last_run)


def test_input_text_has_the_tables(doc):
    text = RD.input_text(doc)
    assert "NODES (" in text and "LOAD COMBINATIONS (" in text and "Units" in text


def test_name_list():
    assert RP.name_list(["C1", "C2", "C3", "D", "E7", "E8", "F01", "F02"]) == "C1 to C3, D, E7, E8, F01, F02"
    assert RP.name_list(["A1", "A3", "B1", "2", "3", "4"]) == "A1, A3, B1, 2 to 4"
    assert RP.name_list([]) == ""


def test_numbers():
    assert [RP.number(v) for v in (0.0, 1.0, 12.3456789, 123456.7, 1.5e7, 2.5e-5, None, True, 7, "x")] == \
        ["0", "1", "12.346", "123457", "1.5000e+07", "2.5000e-05", "", "Yes", "7", "x"]
    assert [r[1] for r in RP.grid((["N", "V"], [["a", 123.4567], ["b", -0.5], ["c", 0.0]])).rows] == ["123.46", "-0.50", "0"]


def test_column_widths():
    assert RP.fit_columns([10, 20], [5, 5], 40) == [10, 20]
    widths = RP.fit_columns([10, 90], [10, 20], 60)
    assert widths == pytest.approx([10, 50]) and RP.fit_columns([50, 50], [40, 40], 60) is None
    parts = RP.table_parts([30] * 5, [30] * 5, 100)
    assert [c for c, _ in parts] == [[0, 1, 2], [0, 3, 4]] and all(sum(w) <= 100 + 1e-9 for _, w in parts)


@pytest.fixture(scope="module")
def checked():
    """A steel frame with one beam that fails."""
    s = templates.frame_3d(1, 5.0, 1, 5.0, 1, 3.5)
    m = s.model
    m.materials["S"] = Material("S", 2.1e8, 0.3, 78.5, fy=275000.0, fu=430000.0)
    m.sections["IPE"] = Section.i_shape("IPE", "S", 0.3, 0.15, 0.0071, 0.0107)
    for f in m.frames.values():
        f.section = "IPE"
    case = next(iter(m.load_cases))
    m.combinations.clear()
    m.combinations["ULS"] = Combination("ULS", {case: 1.35}, basis="EN1990")
    beam = max(m.frames, key=lambda f: abs(m.nodes[m.frames[f].node_i].x - m.nodes[m.frames[f].node_j].x))
    m.add_distributed_load(case, beam, "Gravity", 500.0)
    assert CH.run(s) is None
    s.run_design()
    return s, beam


def test_member_checks_name_every_result(checked):
    d, beam = checked
    r, blocks = d.design, RP.build(d, RP.ReportSetup())
    assert r.members[beam].ratio > 1.0
    assert len(_after(blocks, "Summary of the member checks").rows) == len(r.members)
    assert f"Member {beam}: {r.members[beam].status}" in _titles(blocks)
    failing = {f for f, x in r.members.items() if any(c.status == FAIL for c in x.checks)}
    assert failing <= set(RP.detailed(r, list(r.members), RP.WORST)) and RP.detailed(r, list(r.members), RP.NO_DETAILS) == []
    assert RP.detailed(r, list(r.members), RP.ALL_DETAILS) == list(r.members)
    counts = RP.count_text(r, d.model)
    assert counts.startswith(f"{len(r.members)} of {len(d.model.frames)} frames checked")


def test_design_report_has_the_factors(checked):
    r = checked[0].design
    case = next(iter(checked[0].model.load_cases))
    assert r.definitions == {"ULS": f"1.35 {case}"} and f"1.35 {case}" in to_html(r)
    assert DesignReport.from_json(r.to_json()).definitions == r.definitions
    old = json.loads(r.to_json())
    del old["definitions"]
    assert "ULS" in to_html(DesignReport.from_dict(old))


def test_word_file(checked, tmp_path):
    docx = pytest.importorskip("docx")
    from rafistruct.gui import report_word
    d, _ = checked
    d.model.project.project = "Bridge <A> & B"
    blocks = RP.build(d, RP.ReportSetup())
    path = str(tmp_path / "r.docx")
    report_word.write(path, d, PageSetup(landscape=False), RP.ReportSetup("Title & more"), blocks)
    w = docx.Document(path)
    numbers = [f"{n}  {x.text}" if n else x.text for x, n in RP.numbered(blocks) if isinstance(x, RP.Heading)]
    assert [p.text for p in w.paragraphs if p.style.name.startswith("Heading")] == numbers
    assert w.paragraphs[0].text == "Title & more"
    tables = [[[c.text for c in r.cells] for r in t.rows] for t in w.tables]
    grids = [[x.header, *x.rows] for x in blocks if isinstance(x, RP.Grid)]
    whole = [g for g in grids if g in tables]                       # a table that is too wide is divided
    assert len(whole) > 0.7 * len(grids) and any(len(g) == len(d.design.members) + 1 for g in whole)
    assert "Bridge <A> & B" in "".join(c.text for t in w.sections[0].footer.tables for r in t.rows for c in r.cells)
    marks = {b.get(docx.oxml.ns.qn("w:name")) for b in w.element.iter(docx.oxml.ns.qn("w:bookmarkStart"))}
    links = {h.get(docx.oxml.ns.qn("w:anchor")) for h in w.element.iter(docx.oxml.ns.qn("w:hyperlink"))}
    assert len(links) == len(numbers) and links <= marks


def test_tables_of_the_sample_building():
    """Material list against the geometry of the model; the total reactions against the loads (statics); the printed joint reactions add up
    to the printed totals, with their moments about the origin. The results themselves are compared with OpenSees in test_vs_opensees.py."""
    sys.path.insert(0, str(Path(__file__).parents[1] / "verification" / "sample_building"))
    try:
        from building import building
    finally:
        sys.path.pop(0)
    d = Document(building())
    m = d.model
    m.spectrum_cases.clear()
    m.combinations.clear()
    assert CH.run(d) is None
    for c in m.load_cases:
        assert d.analysis.equilibrium_error(c) < 1e-9
    blocks = RP.build(d, RP.ReportSetup(values=RP.EVERY))
    rows = {r[0]: r for r in _after(blocks, "Material list by section property").rows}
    want = {}
    for f in m.frames.values():
        s, L = m.sections[f.section], math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz)
        w = want.setdefault(f.section, [0, 0.0, 0.0])
        w[0], w[1], w[2] = w[0] + 1, w[1] + L, w[2] + L * s.A * m.materials[s.material].weight
    assert want
    for name, (pieces, length, weight) in want.items():
        got = [float(rows[name][k]) for k in (3, 4, 6)]
        assert got == pytest.approx([pieces, length, weight], rel=1e-4), name
    grid = _after(blocks, "Total reactions of the load cases")
    first = grid.header.index("Total FX")
    total = {r[0]: np.array([float(x) for x in r[first:first + 6]]) for r in grid.rows}
    assert set(total) == set(m.load_cases)
    grid = _after(blocks, "Reactions at the supports")
    first = grid.header.index("FX")
    sums = {c: np.zeros(6) for c in total}
    for r in grid.rows:
        F = np.array([float(x) for x in r[first:first + 6]])
        F[3:] += np.cross(m.nodes[r[0]].xyz, F[:3])
        sums[r[1]] += F
    for c in total:
        size = np.abs(total[c]).max()
        assert size > 0 and np.abs(sums[c] - total[c]).max() < 2e-4 * size, c
        load = d.analysis.total_load(c)
        assert np.abs(total[c][:3] + load[:3]).max() < 1e-4 * np.abs(load[:3]).max(), c


PDF_TEXT = """
import sys
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import QApplication
from rafistruct.gui import report as RP
from rafistruct.gui.document import Document
from rafistruct.gui.page_layout import PageSetup
from rafistruct.gui.report_ui import write_report
app = QApplication([])
model, path = sys.argv[1:]
write_report(path, Document.open(model), PageSetup(), RP.ReportSetup(), {})
pdf = QPdfDocument()
assert pdf.load(path) == QPdfDocument.Error.None_
sys.stdout.buffer.write("".join(pdf.getAllText(k).text() for k in range(pdf.pageCount())).encode("utf-8"))
"""


def test_text_copied_from_the_pdf_keeps_its_signs(doc, tmp_path):
    """In a process of its own: on Windows only the normal platform of Qt has fonts, "offscreen", used by other tests, has none."""
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    model = str(tmp_path / "m.scm")
    doc.save(model)
    env = {k: v for k, v in os.environ.items() if k != "QT_QPA_PLATFORM"}
    if sys.platform != "win32":
        env["QT_QPA_PLATFORM"] = "offscreen"
    r = subprocess.run([sys.executable, "-c", PDF_TEXT, model, str(tmp_path / "r.pdf")], env=env, capture_output=True, timeout=120)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    text = r.stdout.decode("utf-8")
    assert "- 1.5 " in text                                       # U2 = 1.0 dead - 1.5 live
    assert not [c for c in text if "\ue000" <= c <= "\uf8ff"]      # glyphs without a character


def test_pictures_are_numbered(doc):
    blocks = RP.build(doc, RP.ReportSetup(), {RP.MODEL: RP.Picture(b"", "The model"), RP.RESULTS: RP.Picture(b"", "Deformed shape")})
    assert [x.caption for x in blocks if isinstance(x, RP.Picture)] == ["Figure 1: The model", "Figure 2: Deformed shape"]
