"""Earthquake input and results in the interface (ROADMAP step 11). The interface only shows results of ``rafistruct``; the numbers
themselves are checked in tests/test_dynamics.py."""
import pytest

from rafistruct import FIXED, Material, Model, Section, s2k
from rafistruct.gui import transform as TR
from rafistruct.gui import units as GU
from rafistruct.gui.document import Document
from rafistruct.gui.outline import outline
from rafistruct.gui.results import build_table, frame_deflection, input_tables, result_tables
from rafistruct.spectra import Spectrum


def _doc():
    """Portal frame with a rigid floor, TCVN spectrum along X."""
    m = Model("portal", "kN-m")
    m.add_material(Material("C", 3e7, 0.2, 25.0))
    m.add_section(Section.rectangle("S", "C", 0.4, 0.4))
    for i, x in enumerate((0.0, 6.0)):
        m.add_node(f"B{i}", x, 0, 0, FIXED)
        m.add_node(f"T{i}", x, 0, 4, mass=5.0)
        m.add_frame(f"C{i}", f"B{i}", f"T{i}", "S")
    m.add_frame("R", "T0", "T1", "S")
    m.add_diaphragm("D", ["T0", "T1"])
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_distributed_load("LIVE", "R", "Gravity", 10.0)
    m.set_mass_source(True, {"LIVE": 0.3})
    m.add_spectrum(Spectrum("SP", ag=0.1, q=3.0))
    m.add_spectrum_case("EX", {"X": "SP"})
    m.add_spectrum_case("EY", {"Y": "SP"})
    m.add_combination("SEIS", {"DEAD": 1.0, "EX": 1.0})
    return Document(m)


def test_results_tables_and_modes():
    doc = _doc()
    a = doc.run_analysis()
    assert doc.result_cases() == ["DEAD", "LIVE", "EX", "EY", "SEIS"]
    assert [doc.is_envelope(c) for c in doc.result_cases()] == [False, False, True, True, True]
    assert set(doc.case_status) == {"DEAD", "LIVE", "EX", "EY"}
    assert doc.mode_cases()[0] == "Mode 1" and len(doc.mode_cases()) == len(a.modal.periods)
    names = result_tables(doc)
    for n in names:
        h, rows = build_table(doc, n)
        assert all(len(r) == len(h) for r in rows)
    modes = build_table(doc, "Modes and mass ratios")[1]
    assert [r[1] for r in modes] == pytest.approx(list(a.modal.periods))
    assert modes[-1][6:] == pytest.approx([1.0, 1.0, 1.0], abs=1e-9)
    # masses: 5 t, half of the weights of a column and the beam, 0.3 x half of the load
    mass = dict(build_table(doc, "Masses in the free vibration")[1])
    assert mass["T0"] == pytest.approx(5.0 + (25 * 0.16 * (2 + 3) + 0.3 * 10 * 3) / 9.80665, rel=1e-12)
    torsion = build_table(doc, "Accidental torsion")[1]
    assert [r[:3] for r in torsion] == [["EX", "X", "D"], ["EY", "Y", "D"]]
    assert torsion[0][4] == 0.0 and torsion[1][4] == pytest.approx(0.05 * 6.0 * torsion[1][3])       # the floor has no width along Y
    base = [r for r in build_table(doc, "Base reactions")[1] if r[0] == "EX"]
    assert [r[1] for r in base] == ["Max", "Min"] and base[0][2] == -base[1][2] > 0
    for n in ("Joint masses", "Mass source", "Response spectra", "Response spectrum cases"):
        assert n in input_tables(doc) and build_table(doc, n)[1]
    xs, u = frame_deflection(doc, "Mode 1", "C0")
    assert u[-1] == pytest.approx(a.displacement("Mode 1", "T0")[:3], abs=1e-12)
    # a combination with a spectrum also keeps the stations of its point loads
    build_table(doc, "Frame forces", ["SEIS"])


def test_storey_tables():
    doc = _doc()
    a = doc.run_analysis()
    assert {"Storey drifts", "Storey P-Delta sensitivity"} <= set(result_tables(doc))
    h, rows = build_table(doc, "Storey drifts")
    assert [r[:4] for r in rows] == [[c, "D", "supports", d] for c in ("EX", "EY") for d in "XY"]
    # q = 3, storey of 4 m, no torsion along X for a floor on one line
    assert rows[0][h.index("Drift dr")] == pytest.approx(3.0 * a.displacement("EX", "T0")[0][0], rel=1e-9)
    assert rows[0][h.index("Storey height")] == 4.0
    h, rows = build_table(doc, "Storey P-Delta sensitivity")
    assert [r[:5] for r in rows] == [["SEIS", "EX", "D", "supports", "X"]] and rows[0][h.index("Status")] == "pass"
    assert rows[0][h.index("Ptot")] == pytest.approx(25 * 0.16 * (4 + 6), rel=1e-9)     # half of the two columns and the beam
    doc.not_run = {"EX", "EY"}
    doc.run_modes = True
    doc.run_analysis(doc.cases_to_run())
    assert not {"Storey drifts", "Storey P-Delta sensitivity"} & set(result_tables(doc))


def test_run_a_part_and_free_vibration_only():
    doc = _doc()
    doc.not_run = {"EX", "EY"}
    a = doc.run_analysis(doc.cases_to_run())
    assert a.modal is None and doc.mode_cases() == [] and doc.result_cases() == ["DEAD", "LIVE"]
    assert "Modes and mass ratios" not in result_tables(doc)
    doc.run_modes = True
    doc.run_analysis(doc.cases_to_run())
    assert doc.mode_cases() and doc.result_cases() == ["DEAD", "LIVE"]


def test_save_and_open_keeps_the_run_options(tmp_path):
    doc = _doc()
    doc.not_run, doc.run_modes = {"EY"}, True
    doc.save(str(tmp_path / "a.json"))
    d = Document.open(str(tmp_path / "a.json"))
    assert d.not_run == {"EY"} and d.run_modes and list(d.model.spectrum_cases) == ["EX", "EY"]


def test_renaming():
    doc = _doc()
    with doc.edit():
        doc.rename_case("LIVE", "Q")
        doc.rename_case("EX", "E1")
        doc.rename_spectrum("SP", "TCVN")
    m = doc.model
    assert m.mass_source.loads == {"Q": 0.3} and m.combinations["SEIS"].factors == {"DEAD": 1.0, "E1": 1.0}
    assert {s for c in m.spectrum_cases.values() for s, _ in c.spectra.values()} == {"TCVN"} and m.spectrum_cases["E1"].name == "E1"
    assert doc.case_users("Q") == ["Mass Source"] and doc.case_users("E1") == ["SEIS"]
    assert sorted(doc.spectrum_users("TCVN")) == ["E1", "EY"]
    doc.run_analysis()


def test_units_keep_the_periods():
    """The periods do not depend on the units; g and the masses follow them."""
    doc = _doc()
    T = doc.run_analysis().modal.periods.copy()
    R = doc.analysis.base_reaction("EX")[0][0]
    for units, force in ((("N-mm", "C"), 1000.0), (("kip-in", "F"), 1 / 4.4482216152605)):
        with doc.edit():
            GU.convert(doc, units)
        a = doc.run_analysis()
        assert a.modal.periods == pytest.approx(T, rel=1e-9)
        assert a.base_reaction("EX")[0][0] == pytest.approx(R * force, rel=1e-9)


def test_copies_and_merged_nodes_keep_the_masses():
    doc = _doc()
    n = len(doc.model.nodes)
    frames = {("frame", "C0"), ("frame", "C1"), ("frame", "R")}
    with doc.edit():
        TR.replicate(doc, frames, TR.linear(0.0, 5.0, 0.0, 1))
    assert len(doc.model.nodes) == 2 * n
    assert sum(x.mass for x in doc.model.nodes.values()) == pytest.approx(20.0)


def test_model_tree():
    doc = _doc()
    top = {e.text: e for e in outline(doc)}
    assert [c.text for c in top["Earthquake"].children] == ["Mass source: elements and joint masses + 0.3 LIVE", "Response Spectra (1)",
                                                            "Response Spectrum Cases (2)"]


def test_s2k_export_names_what_is_left_out():
    tables, rep = s2k.export_tables(_doc().model, "KN, m, C")
    text = rep.text()
    assert "Response spectrum cases" in text and "EX" in text and "SEIS" in text
    assert not any(r.get("ComboName") == "SEIS" for _, rows in tables for r in rows)


@pytest.fixture
def window(monkeypatch):
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QWidget
    app = QApplication.instance() or QApplication([])
    w = QWidget()
    w.doc = _doc()
    yield w
    w.deleteLater()
    app.processEvents()


def test_dialogs(window, monkeypatch):
    from rafistruct.gui import dynamics_ui as DY
    said = []
    monkeypatch.setattr(DY, "warn", lambda parent, text: said.append(text))
    doc = window.doc
    before = doc.model.to_dict()
    # opening and closing changes nothing
    DY.MassSourceDialog(window).accept()
    for name, s in list(doc.model.spectra.items()):
        assert DY.SpectrumDialog(s).spectrum() == s
        DY.SpectraDialog(window).store(DY.SpectrumDialog(s).spectrum(), name)
    for name, c in list(doc.model.spectrum_cases.items()):
        DY.SpectrumCasesDialog(window).store(DY.SpectrumCaseDialog(doc, c).case(), name)
    assert doc.model.to_dict() == before and not said

    d = DY.MassSourceDialog(window)
    d.elements.setChecked(False)
    d.table.cellWidget(0, 1).setText("1")
    d.table.cellWidget(1, 1).setText("0,24")
    d.modes.setValue(5)
    d.accept()
    m = doc.model
    assert (m.mass_source.elements, m.mass_source.loads, m.n_modes) == (False, {"DEAD": 1.0, "LIVE": 0.24}, 5)

    d = DY.SpectrumDialog(Spectrum("NEW", "table"))
    d.paste("0\t0,1\n1\t0,3\n")
    assert d.spectrum().points == [(0.0, 0.1), (1.0, 0.3)]
    d.table.item(1, 0).setText("0")
    d.accept()
    assert "periods must increase" in said.pop()
    d.paste("no numbers")
    assert "two columns" in said.pop()

    c = DY.SpectrumCaseDialog(doc, m.spectrum_cases["EX"])
    assert c.rows["Z"][0].count() == 1          # only "none": the spectrum of the code is horizontal
    c.rows["X"][0].setCurrentText("none")
    c.accept()
    assert "at least one direction" in said.pop()
    cases = DY.SpectrumCasesDialog(window)
    cases.store({**DY.SpectrumCaseDialog(doc, m.spectrum_cases["EX"]).case(), "name": "DEAD"})
    assert "already used" in said.pop()
    cases.refresh("EX")
    cases.delete()
    assert "'EX' is used in: SEIS" in said.pop() and "EX" in doc.model.spectrum_cases
    spectra = DY.SpectraDialog(window)
    spectra.refresh("SP")
    spectra.delete()
    assert "'SP' is used in" in said.pop()

    d = DY.NodeMassDialog(doc, ["T0"])
    assert d.mass.value() == 5.0
    d.mass.setText("-1")
    d.accept()
    assert "must be >= 0" in said.pop()
    from rafistruct.gui.run_ui import RunDialog
    r = RunDialog(doc)
    assert [r.table.item(k, 1).text() for k in range(4)] == ["Linear static"] * 2 + ["Response spectrum"] * 2
