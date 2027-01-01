"""Table "Summary of H section" (roadmap step 10.1b, part b).

Reference: the workbook of the project owner (sheet "UB", 490 sizes), printed values typed by hand. The
file of RafiStruct has only its dimensions; the properties are computed, so comparing them with the
printed ones checks both. No manufacturer table is needed here; the comparison of every row with
the published tables is in tests/test_section_library.py.
"""
import csv
import os

import pytest

from rafistruct import Analysis, Material, Model, Section, sections
from rafistruct.model import FIXED

H = sections.H_TABLE

# designation, mass kg/m, (h, b, tf, tw, r) mm, A cm2, I3, I2 cm4, Wel3, Wel2, Wpl3, Wpl2 cm3, J cm4, Iw dm6
PRINTED = [
    ("200x200x50", 49.9, (200, 200, 12, 8, 13), 63.5, 4716, 1602, 472, 160, 525, 244, 29.8, 0.142),
    ("305x165x40", 40.3, (303.4, 165, 10.2, 6, 8.9), 51.3, 8503, 764, 560, 92.7, 623, 142, 14.7, 0.164),
    ("1016x305x535", 535, (1046, 311.4, 58.9, 33, 30), 681, 1131000, 29970, 21620, 1925, 25570, 3126, 5576, 73),
    # printed as 152x76x18, mass 18, and 178x89x15, mass 15: renamed after the mass of their dimensions
    # (user, 2026-12-23), which the printed areas confirm: 21.6 and 28.2 cm2 x 0.785 = 17.0, 22.1 kg/m
    ("152x76x17", 21.6 * 0.785, (155, 75, 8.5, 6, 8), 21.6, 841, 60.2, 109, 16, 126, 25.4, 4.81, 0.00323),
    ("178x89x22", 28.2 * 0.785, (179, 90, 10, 6, 8.9), 28.2, 1529, 122, 171, 27.1, 195, 42.3, 8.16, 0.00871),
]


@pytest.mark.parametrize("row", PRINTED, ids=[r[0] for r in PRINTED])
def test_computed_properties_match_the_printed_ones(row):
    name, mass, dims, A, I3, I2, Wel3, Wel2, Wpl3, Wpl2, J, Iw = row
    r = sections.find(name, H)
    assert (r.h, r.b, r.tf, r.tw, r.r) == dims
    assert r.mass == pytest.approx(mass, rel=0.01)
    got = (r.A, r.I3, r.I2, r.Wel3, r.Wel2, r.Wpl3, r.Wpl2)
    want = (A * 1e2, I3 * 1e4, I2 * 1e4, Wel3 * 1e3, Wel2 * 1e3, Wpl3 * 1e3, Wpl2 * 1e3)
    assert got == pytest.approx(want, rel=0.01)
    assert (r.J, r.Iw) == pytest.approx((J * 1e4, Iw * 1e12), rel=0.02)


def test_contents():
    rows = sections.list_sections(H)
    names = {sections._key(r.designation) for r in rows}
    assert len(rows) == len(names) == 490
    assert not names & {"152X76X18", "178X89X15"}      # the names before the correction
    assert all(r.h > 2 * r.tf and r.b > r.tw and r.r > 0 for r in rows)
    with open(os.path.join(sections.DATA_DIR, "summary_h_sections.csv"), encoding="utf-8") as fh:
        assert next(csv.reader(fh)) == ["designation", "h", "b", "tw", "tf", "r"]


def test_mass_in_the_name_fits_the_dimensions():
    """The last number of a name is the mass in kg/m: within 1 kg/m or 1%."""
    off = {r.designation for r in sections.list_sections(H)
           if abs(float(r.designation.split("-")[0].split("x")[2]) - r.mass) > max(1.0, 0.01 * r.mass)}
    assert off == set()


@pytest.mark.parametrize("name, published_mass, tw, tf", [("533x312x370", 369, 27.9, 50.5),
                                                          ("914x305x426", 425, 26.9, 49.0)])
def test_corrected_thicknesses(name, published_mass, tw, tf):
    """Typing errors of the workbook (tw 26.2, tf 48), corrected by the user on 2026-12-23. Reference:
    ArcelorMittal Sections and Merchant Bars 2026-3, UB 533 x 312 x 369 and UB 914 x 305 x 425."""
    for table in (H, None):
        r = sections.find(name, table)
        assert (r.tw, r.tf) == (tw, tf)
        assert r.mass == pytest.approx(published_mass, rel=0.005)


def test_lookup_uses_the_table_last(monkeypatch, tmp_path):
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(tmp_path))
    assert sections.table_names()[0] == H and H not in sections.standard_names()
    assert sections.find("178x89x22").standard == H
    with pytest.raises(KeyError, match="'178x89x15' is not in standard 'Summary of H section'"):
        sections.find("178x89x15", H)
    # the public version has no published table
    monkeypatch.setattr(sections, "STANDARDS", {})
    assert sections.table_names() == [H]
    assert sections.find("200 x 200 x 50").standard == H


def test_user_file_cannot_take_the_name(monkeypatch, tmp_path):
    (tmp_path / f"{H}.csv").write_text("x", encoding="utf-8")
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(tmp_path))
    with pytest.raises(ValueError, match="already used by a built-in table"):
        sections.standard_names()
    assert len(sections.list_sections(H)) == 490       # still readable


def test_cantilever_with_a_section_of_the_table(tmp_path):
    """Tip deflection P L^3 / (3 E I) + P L / (G As) with the printed I3 = 4716 cm4 of 200x200x50."""
    E, nu, L, P = 2.1e8, 0.3, 4.0, 10.0
    m = Model("H", "kN-m")
    m.add_material(Material("S355", E, nu, 0.0))
    s = Section.from_library("200x200x50", "S355", "m", H)
    assert s.source == f"{H} 200x200x50: {H}, properties computed from the dimensions"
    m.add_section(s)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", L, 0, 0)
    m.add_frame("F", "A", "B", s.name)
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-P)
    p = tmp_path / "m.json"
    m.save(str(p))
    m = Model.load(str(p))
    assert m.sections[s.name] == s
    a = Analysis(m).run()
    assert a.base_reaction("P")[2] == pytest.approx(P, rel=1e-9)
    want = P * L ** 3 / (3 * E * 4716e-8) + P * L / (E / (2 * (1 + nu)) * 0.2 * 0.008)
    assert -a.displacement("P", "B")[2] == pytest.approx(want, rel=2e-3)


def test_import_dialog_lists_the_table(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(tmp_path))
    try:
        from PySide6.QtWidgets import QApplication
        from rafistruct.gui import dialogs, templates
    except ImportError as e:
        pytest.skip(f"no Qt libraries: {e}")
    app = QApplication.instance() or QApplication([])
    d = dialogs.LibraryDialog(templates.continuous_beam(2, 6.0))
    assert d.table.currentText() == H and d.list.count() == 490
    d.search.setText("178x89x22")
    d.list.setCurrentRow(0)
    s, = d.sections()
    assert s.name == "178x89x22" and s.dims["flange_thickness"] == pytest.approx(0.010)
    d.deleteLater()
    app.processEvents()
