"""The model edited as tables, also pasted from Excel (ROADMAP 16.4).

References: closed forms of beams, and models with the same content that are built directly with the functions of ``Model``."""
import numpy as np
import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.gui import table_editing as T
from rafistruct.gui.document import Document
from rafistruct.model import FIXED, PINNED, RebarLayout

L, E = 4.0, 3e7
PIN = (False,) * 4 + (True, True)


def _model():
    """A portal frame F1, F2 with a slab strip and loads of every kind."""
    m = Model("tables", "kN-m")
    m.add_material(Material("C", E, 0.2, 25.0))
    m.add_material(Material("S", 2.1e8, 0.3, 78.5, fy=355e3))
    m.add_section(Section.rectangle("R", "C", 0.6, 0.3))
    m.add_section(Section("G", "C", 1 / 3, 1 / 700, 2 / 700, 1e-3))
    m.add_shell_section("SL", "C", 0.2)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 0, 0, 3)
    m.add_node("C", L, 0, 3)
    m.add_node("D", L, 2, 3)
    m.add_node("E", 0, 2, 3, restraint=PINNED, spring=(0, 0, 0, 0, 0, 50.0))
    m.add_frame("F1", "A", "B", "R")
    m.add_frame("F2", "B", "C", "G", angle=30.0, release_j=PIN)
    m.add_shell("S1", ["B", "C", "D", "E"], "SL")
    m.set_frame_modifiers("F2", (1, 1, 1, 1, 0.5, 0.5, 1, 1))
    m.add_load_case("Q")
    m.add_load_case("W")
    m.add_nodal_load("Q", "C", FZ=-10.0)
    m.add_distributed_load("Q", "F2", "Gravity", 3.0)
    m.add_distributed_load("W", "F2", "Z", 1.0, 0.5, 2.0, False, 1 / 3)
    m.add_point_load("W", "F1", "X", 5.0, 0.25)
    return m


@pytest.fixture
def doc():
    return Document(_model())


def _edit(doc, table, change, decimal="."):
    """Change the cells with a function and apply them."""
    rows = T.cells(doc, table, decimal)
    change(rows)
    c = T.check(doc, table, rows, decimal)
    assert not c.faults, c.faults
    T.apply(doc, table, c)
    return c


def _refused(doc, table, change, *where, decimal="."):
    """The faults, and nothing changed. where: (row, column title) of every fault."""
    before, rows = doc._state(), T.cells(doc, table, decimal)
    change(rows)
    c = T.check(doc, table, rows, decimal)
    assert doc._state() == before and not doc.can_undo()
    with pytest.raises(ValueError, match="faults"):
        T.apply(doc, table, c)
    titles = [x.title for x in T.TABLES[table].columns]
    found = [(f.row, None if f.column is None else titles[f.column]) for f in c.faults]
    assert found == list(where), c.faults
    return " | ".join(f.text for f in c.faults)


def _set(row, column, text):
    return lambda rows: rows[row].__setitem__(column, text)


# --- there and back ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("decimal", [".", ","])
@pytest.mark.parametrize("table", T.TABLES)
def test_a_table_that_goes_to_excel_and_back_changes_nothing(doc, table, decimal):
    text = T.to_clipboard([T.header(doc, table), *T.cells(doc, table, decimal)])
    c = T.check(doc, table, T.whole_table(doc, table, text.replace("\n", "\r\n")), decimal)
    assert (c.faults, c.changes, c.after["model"]) == ([], [], doc.model.to_dict())


def test_digits_that_excel_does_not_show_are_kept(doc):
    """Excel shows 1/700 = 0.00142857142857... with 10 digits."""
    def shorter(rows):
        assert rows[1][T.P0 + 1] == "0.00142857142857"
        rows[1][T.P0 + 1] = "0.001428571"
    rows = T.cells(doc, "Frame sections")
    shorter(rows)
    assert not T.check(doc, "Frame sections", rows).changes
    rows[1][T.P0 + 1] = "0.00143"               # typed: less than 6 digits
    c = T.check(doc, "Frame sections", rows)
    assert c.after["model"]["sections"][1]["I2"] == 0.00143


@pytest.mark.parametrize("text, decimal, value", [("1.5", ".", 1.5), ("1,5", ",", 1.5), ("-2.5E-03", ".", -0.0025), (".5", ".", 0.5), ("7", ",", 7.0)])
def test_numbers(text, decimal, value):
    assert T.read_number(text, decimal) == value


@pytest.mark.parametrize("text, decimal", [("1,234", "."), ("1.234", ","), ("1 234", "."), ("1.234,5", ","), ("1,234.5", "."), ("nan", "."),
                                           ("inf", "."), ("1e999", "."), ("####", "."), ("1_0", "."), ("", "."), ("12 kN", ".")])
def test_text_that_is_not_clearly_a_number_is_refused(text, decimal):
    with pytest.raises(ValueError):
        T.read_number(text, decimal)


# --- the whole table or nothing ------------------------------------------------------------------------------------
def test_one_wrong_row_changes_nothing_and_every_fault_is_named(doc):
    def change(rows):
        rows[1][1] = "5"                        # right
        rows[2][3] = "3,0"
        rows[3][4] = "UX UW"
    text = _refused(doc, "Nodes", change, (2, "Z"), (3, "Restraint"))
    assert "'3,0' is not a number; the decimal separator is '.'" in text and "'UW' is not one of" in text


def test_one_undo(doc):
    before = doc.model.to_dict()
    _edit(doc, "Frames", lambda rows: [r.__setitem__(3, "R") for r in rows])
    assert {f.section for f in doc.model.frames.values()} == {"R"}
    doc.undo()
    assert doc.model.to_dict() == before and not doc.can_undo()


def test_a_checked_table_is_refused_after_another_change(doc):
    rows = T.cells(doc, "Frames")
    rows[0][3] = "G"
    c = T.check(doc, "Frames", rows)
    with doc.edit():
        doc.model.frames["F2"].angle = 0.0
    with pytest.raises(ValueError, match="changed after"):
        T.apply(doc, "Frames", c)


# --- results of edited models ------------------------------------------------------------------------------------
def test_cantilever_made_of_tables():
    """Pasted from nothing: tip deflection P L^3 / 3EI + q L^4 / 8EI, reaction P + q L."""
    doc = Document(Model("empty", "kN-m"))
    doc.model.add_load_case("Q")
    paste = {"Materials": "C\t3E7\t0.2\t0",
             "Frame sections": "R\tC\tGeneral\t\t\t\t\t\t0.18\t0.00135\t0.0054\t\t0.001",
             "Nodes": "1\t0\t0\t0\tfixed\n2\t4\t0\t0",
             "Frames": "B1\t1\t2\tR", "Nodal loads": "Q\t2\t\t\t-10",
             "Frame distributed loads": "Q\tB1\tgravity\t3\t\t0\t1\trelative"}
    for table, text in paste.items():
        rows = T.paste(doc, table, T.cells(doc, table), text, 0, 0)
        c = T.check(doc, table, rows)
        assert not c.faults, c.faults
        T.apply(doc, table, c)
    a = Analysis(doc.model).run()
    EI = E * 0.0054
    assert a.displacement("Q", "2")[2] == pytest.approx(-(10 * L ** 3 / 3 + 3 * L ** 4 / 8) / EI, rel=1e-9)
    assert a.reaction("Q", "1")[2] == pytest.approx(10 + 3 * L, rel=1e-9)
    assert np.abs(a.total_load("Q") + a.base_reaction("Q")[:3]).max() <= 1e-9 * 22


def test_same_model_as_entered_directly(doc):
    _edit(doc, "Materials", _set(0, 1, "3.2e7"))
    _edit(doc, "Frame sections", lambda rows: rows[0].__setitem__(T.D0, "0.8"))         # its A and I are still the old ones
    _edit(doc, "Nodes", lambda rows: (rows[2].__setitem__(1, "5"), rows[3].__setitem__(1, "5")))
    _edit(doc, "Frame point loads", lambda rows: rows.append(["Q", "F2", "moment", "z", "7", "1.5", "absolute"]))
    _edit(doc, "Frame distributed loads", lambda rows: rows.pop(0))
    m = _model()
    m.materials["C"].E = 3.2e7
    m.add_section(Section.rectangle("R", "C", 0.8, 0.3))
    m.nodes["C"].x = m.nodes["D"].x = 5.0
    m.add_point_load("Q", "F2", "Z", 7.0, 1.5, False, True)
    m.load_cases["Q"].distributed = []
    assert doc.model.to_dict() == m.to_dict()
    assert doc.section_shapes["R"] == {"shape": "rect", "depth": 0.8, "width": 0.3}
    a = Analysis(doc.model).run()
    for case in ("Q", "W"):
        load = a.total_load(case)
        assert np.abs(load + a.base_reaction(case, springs=True)[:3]).max() <= 1e-9 * np.abs(load).max()


# --- names --------------------------------------------------------------------------------------------------------
def test_a_new_name_keeps_loads_and_connections(doc):
    _edit(doc, "Nodes", _set(2, 0, "corner"))
    _edit(doc, "Frames", _set(1, 0, "beam"))
    _edit(doc, "Materials", _set(0, 0, "C30"))
    _edit(doc, "Frame sections", _set(1, 0, "I0"))
    m = doc.model
    assert (m.frames["beam"].node_j, m.frames["beam"].section, m.shells["S1"].nodes[1]) == ("corner", "I0", "corner")
    assert m.load_cases["Q"].nodal[0].node == "corner" and m.load_cases["Q"].distributed[0].frame == "beam"
    assert m.sections["R"].material == m.shell_sections["SL"].material == "C30" and m.frames["beam"].modifiers[4] == 0.5


def test_names_moved_by_one_row_are_refused(doc):
    """F1 -> F2, F2 -> F3 typed in the name column: as data this would give the loads of F2 to another member."""
    def change(rows):
        rows[0][0], rows[1][0] = "F2", "F3"
    assert "Change Labels" in _refused(doc, "Frames", change, (1, "Frame"))


@pytest.mark.parametrize("table, row, text", [("Nodes", 1, "frame 'F1', frame 'F2', shell 'S1'"), ("Materials", 0, "section R, G, SL"),
                                              ("Frame sections", 1, "frame 'F2'")])
def test_what_is_used_cannot_be_deleted(doc, table, row, text):
    assert text in _refused(doc, table, lambda rows: rows.pop(row), (None, None))


def test_deleted_frame_takes_its_loads_along_and_the_changes_say_so(doc):
    c = _edit(doc, "Frames", lambda rows: rows.pop(0))
    assert {(x.action, x.what, x.names) for x in c.changes} == {
        ("Delete", "Node", ("A",)), ("Delete", "Frame", ("F1",)), ("Delete", "Point load on frame", ("F1",))}
    assert any("restraint" in p.text or "support" in p.text for p in c.problems) == (not any(any(n.restraint) for n in doc.model.nodes.values()))


# --- faults of every table --------------------------------------------------------------------------------------
@pytest.mark.parametrize("table, row, column, text, title", [
    ("Nodes", 0, 0, "", "Node"), ("Nodes", 0, 0, "B", "Node"), ("Nodes", 1, 1, "", "X"), ("Nodes", 4, 10, "-1", "Spring RZ"),
    ("Nodes", 1, 11, "-1", "Mass"), ("Frames", 1, 1, "Z9", "Node i"), ("Frames", 1, 1, "C", "Node j"), ("Frames", 1, 3, "XX", "Section"),
    ("Frames", 1, 5, "M4", "Release i"), ("Shells", 0, 1, "C", "Node 1"), ("Shells", 0, 5, "R", "Section"),
    ("Materials", 0, 1, "0", "E"), ("Materials", 0, 2, "0.5", "Poisson ratio"), ("Materials", 0, 3, "-1", "Unit weight"),
    ("Materials", 1, 6, "0", "fy"), ("Materials", 1, 11, "S999", "Steel grade"), ("Frame sections", 0, 1, "X", "Material"),
    ("Frame sections", 0, 2, "Star", "Shape"), ("Frame sections", 0, 3, "0", "Depth t3"), ("Frame sections", 0, 5, "0.1", "Flange thickness tf"),
    ("Frame sections", 0, 8, "0.5", "A"), ("Frame sections", 1, 9, "0", "I2"), ("Frame sections", 0, 2, "I", "Flange thickness tf"),
    ("Nodal loads", 0, 0, "X", "Load case"), ("Nodal loads", 0, 1, "X", "Node"), ("Nodal loads", 0, 4, "a", "FZ"),
    ("Frame distributed loads", 0, 2, "4", "Direction"), ("Frame distributed loads", 0, 5, "1", "Start"),
    ("Frame distributed loads", 0, 6, "1.1", "End"), ("Frame distributed loads", 1, 6, "4.1", "End"), ("Frame distributed loads", 0, 7, "", "Distances are"),
    ("Frame point loads", 0, 2, "Couple", "Type"), ("Frame point loads", 0, 5, "1.2", "Position"), ("Frame point loads", 0, 4, "", "Value")])
def test_wrong_cell(doc, table, row, column, text, title):
    rows = T.cells(doc, table)
    rows[row][column] = text
    before = doc._state()
    faults = T.check(doc, table, rows).faults
    where = [(f.row, T.TABLES[table].columns[f.column].title) for f in faults if f.column is not None]
    assert (1 if (table, text) == ("Nodes", "B") else row, title) in where, faults
    assert doc._state() == before


def test_geometry_that_is_not_possible(doc):
    assert "place of node 'B'" in _refused(doc, "Nodes", _set(2, 1, "0"), (2, "X"))
    assert "lie on frame 'F1'" in _refused(doc, "Frames", lambda rows: rows.append(["F9", "B", "A", "R", "", "", ""]), (2, "Node i"))
    assert "around a quadrilateral" in _refused(doc, "Shells", lambda rows: rows[0].__setitem__(slice(1, 5), ["B", "D", "C", "E"]), (0, "Node 1"))
    doc.model.set_end_offsets("F1", 1.0, 1.0, 0.0)
    assert "shorter than its end offsets" in _refused(doc, "Nodes", _set(0, 3, "1.5"), (None, None))


def test_support_under_a_settlement_and_on_a_rigid_floor(doc):
    doc.model.add_ground_displacement("Q", "A", UZ=-0.01)
    assert "settlement" in _refused(doc, "Nodes", _set(0, 4, "UX UY"), (0, "Restraint"))
    doc.model.add_diaphragm("FL", ["B", "C", "D"])
    assert "Diaphragm 'FL'" in _refused(doc, "Nodes", _set(2, 4, "UX"), (2, None))


def test_a_node_moved_onto_a_frame_divides_it(doc):
    """As every other way to draw or move: frames are connected to the nodes that lie on them."""
    c = _edit(doc, "Nodes", lambda rows: rows.append(["M", "0", "0", "1", *[""] * 8]))
    assert {f.name for f in doc.model.frames.values()} == {"F1-1", "F1-2", "F2"}
    assert ("Add", "Frame", ("F1-1", "F1-2")) in {(x.action, x.what, x.names) for x in c.changes}


# --- sections and materials ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("shape, dims, section", [
    ("Rectangle", ("0.5", "0.2", "", "", ""), Section.rectangle("N", "S", 0.5, 0.2)), ("Circle", ("0.4", "", "", "", ""), Section.circle("N", "S", 0.4)),
    ("I", ("0.4", "0.2", "0.013", "0.008", "0.02"), Section.i_shape("N", "S", 0.4, 0.2, 0.013, 0.008, 0.02)),
    ("Pipe", ("0.2", "", "", "0.01", ""), Section.pipe("N", "S", 0.2, 0.01)), ("Box", ("0.2", "0.1", "0.01", "0.008", ""), Section.box("N", "S", 0.2, 0.1, 0.01, 0.008)),
    ("Channel", ("0.2", "0.1", "0.01", "0.008", ""), Section.channel("N", "S", 0.2, 0.1, 0.01, 0.008)),
    ("Tee", ("0.2", "0.1", "0.01", "0.008", ""), Section.tee("N", "S", 0.2, 0.1, 0.01, 0.008)),
    ("Angle", ("0.2", "0.1", "0.01", "0.008", ""), Section.angle("N", "S", 0.2, 0.1, 0.01, 0.008))])
def test_shapes(doc, shape, dims, section):
    _edit(doc, "Frame sections", lambda rows: rows.append(["N", "S", shape, *dims, *[""] * 7]))
    assert doc.model.sections["N"] == section
    rows = T.cells(doc, "Frame sections")
    assert not T.check(doc, "Frame sections", rows).changes
    rows.append(["N2", *rows[-1][1:]])          # a copy of the row with all its properties
    assert not T.check(doc, "Frame sections", rows).faults


def test_reinforcement_and_library_sections(doc):
    m = doc.model
    m.sections["R"].rebar = RebarLayout("column", n_bars_2=3, n_bars_3=3, bar_diameter=0.02, cover=0.04)
    m.add_section(Section.from_library("200x200x50", "S", "m", name="H"))
    _edit(doc, "Frame sections", _set(0, T.D0, "0.7"))
    assert doc.model.sections["R"].rebar.n_bars_2 == 3 and doc.model.sections["R"].A == pytest.approx(0.21)
    published = doc.model.sections["H"]
    _edit(doc, "Frame sections", _set(2, 1, "C"))
    h = doc.model.sections["H"]
    assert (h.material, h.Wpl3, h.source) == ("C", published.Wpl3, published.source)
    rows = T.cells(doc, "Frame sections")
    rows[2][T.D0] = "0.3"
    assert "library" in T.check(doc, "Frame sections", rows).faults[0].text


# --- clipboard ---------------------------------------------------------------------------------------------------
def test_whole_table_from_the_clipboard(doc):
    h, rows = T.header(doc, "Shells"), T.cells(doc, "Shells")
    assert T.whole_table(doc, "Shells", T.to_clipboard([h[::-1], rows[0][::-1]])) == rows       # columns in another order
    with pytest.raises(ValueError, match="Missing: Section"):
        T.whole_table(doc, "Shells", T.to_clipboard([h[:-1], rows[0][:-1]]))
    with pytest.raises(ValueError, match="no column 'Remark'"):
        T.whole_table(doc, "Shells", T.to_clipboard([[*h, "Remark"], [*rows[0], "x"]]))
    with pytest.raises(ValueError, match="twice"):
        T.whole_table(doc, "Shells", T.to_clipboard([[*h, "Section"], [*rows[0], "x"]]))


def test_a_table_in_other_units_does_not_fit(doc):
    text = T.to_clipboard([T.header(doc, "Nodes"), *T.cells(doc, "Nodes")])
    doc.model.units = "kN-mm"
    with pytest.raises(ValueError, match=r"X \(mm\)"):
        T.whole_table(doc, "Nodes", text)


def test_paste_of_cells(doc):
    rows = T.cells(doc, "Nodes")
    out = T.paste(doc, "Nodes", rows, "9\t8\r\n7\t6\r\n", 4, 1)
    assert out[4][:4] == ["E", "9", "8", "3"] and out[5] == ["", "7", "6", *[""] * 9]
    assert rows == T.cells(doc, "Nodes")        # the table that was given is not changed
    out = T.paste(doc, "Nodes", rows, "X (m)\tY (m)\n1\t2\n", 0, 1)
    assert out[0][:4] == ["A", "1", "2", "0"]
    with pytest.raises(ValueError, match="only 1 fit"):
        T.paste(doc, "Nodes", rows, "1\t2", 0, 11)


def test_names_with_quotes_and_tabs_survive():
    rows = [['a"b', "x y", '"q"'], ["1", "", "é"]]
    assert T.from_clipboard(T.to_clipboard(rows)) == rows
