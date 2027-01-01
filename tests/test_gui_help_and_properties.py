"""F1, index and tool tips of the forms, Floating Property Window (ROADMAP 16.6).

References: the source of the windows (names of classes and labels), the guide, and models changed by hand."""
import ast
import glob
import os

import pytest

from rafistruct import Analysis
from rafistruct.gui import form_help as FH, properties as PR, templates
from rafistruct.gui.guide import FILE, chapters, index

GUI = os.path.dirname(FH.__file__)
TREES = {os.path.basename(p): ast.parse(open(p, encoding="utf-8").read()) for p in glob.glob(os.path.join(GUI, "*.py"))}
CLASSES = {n.name: [b.id for b in n.bases if isinstance(b, ast.Name)] for t in TREES.values() for n in ast.walk(t)
           if isinstance(n, ast.ClassDef)}
TEXT = open(FILE, encoding="utf-8").read()
HEADINGS = {t for _, t in chapters(TEXT)}


def _bases(name):
    return [name] + [x for b in CLASSES.get(name, []) for x in _bases(b)]


# --- help ----------------------------------------------------------------------------------------------------------
def test_every_dialog_has_a_chapter():
    dialogs = [c for c in CLASSES if "QDialog" in _bases(c) and c not in ("DefineListDialog", "ResultDialog")]
    assert len(dialogs) > 75
    assert [c for c in dialogs if FH.topic(_bases(c)) is None] == []
    assert set(FH.TOPICS) <= set(CLASSES)
    assert {*FH.TOPICS.values(), *FH.TITLES.values(), *FH.WORDS.values()} <= HEADINGS


def test_chapter_by_title_and_by_base_class():
    assert FH.topic(["PickNameDialog", "QDialog"], "Assign Frame Section") == "5. Materials and sections"
    assert FH.topic(_bases("En1990Dialog")) == "7. Loads"
    assert FH.topic(["QMessageBox", "QDialog"], "RafiStruct") is None


def test_index():
    entries = index(TEXT, FH.WORDS)
    assert entries == sorted(entries, key=lambda e: (e[0].lower(), e[1])) and len(set(entries)) == len(entries) > 120
    assert {h for _, h in entries} <= HEADINGS
    assert ("Merge Duplicates", "Editing") in entries and ("Hinge", "6. Supports and connections") in entries
    small = "# T\n## 1. A\n**File > Save** and **not a command**\n### B\n**Edit > Edit\nNodes**, **File > Save**\n"
    assert index(small, {"Zebra": "B"}) == [("Edit Nodes", "B"), ("Save", "1. A"), ("Save", "B"), ("Zebra", "B")]


# --- tool tips -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("label, key", [
    ("Depth t3 (m) - along axis 2", "Depth t3"), ("<b>Opening dis (m, rad)</b>", "Opening dis"), ("M3 - Moment (1-2 plane)", "M3"),
    ("Reinforcement...", "Reinforcement"), ("2 nodes into frames", "nodes into frames"), ("αcc, 3.1.6(1)", "αcc, 3.1.6"),
    ("FX (kN) - in global axes", "FX"), ("&Name:", "Name")])
def test_label_without_units(label, key):
    assert FH.clean(label) == key


def _strings():
    """Every text of the source; what an f-string fills in is left out."""
    out = set()
    for t in TREES.values():
        for n in ast.walk(t):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                out.add(n.value)
            elif isinstance(n, ast.JoinedStr):
                out.add("".join(v.value if isinstance(v, ast.Constant) else "0" for v in n.values))
    return {FH.clean(x) for x in out}


def test_tips_belong_to_labels_that_exist():
    from rafistruct.model import DOF_NAMES
    known = _strings() | set(DOF_NAMES) | {f"{a}{b}" for a in "FM" for b in "XYZ"}
    known |= {f"{a} {b}" for a in ("Translation", "Rotation about") for b in "XYZ"}
    assert set(FH.TIPS) - {"*"} <= set(CLASSES)
    assert [(c, k) for c, d in FH.TIPS.items() for k in d if k not in known or FH.clean(k) != k] == []
    assert all(t.endswith(".") and len(t) < 260 for d in FH.TIPS.values() for t in d.values())


def test_the_nearest_class_and_label_count():
    shell = ["ShellModifiersDialog", "ModifiersDialog", "QDialog"]
    assert FH.tip(shell, ["Weight"]) == FH.TIPS["ModifiersDialog"]["Weight"]
    assert "Thin" in FH.tip(shell, ["", "Shear v13"])
    assert FH.tip(["SettlementDialog"], ["Load case"]) == FH.TIPS["*"]["Load case"]
    assert FH.tip(["SettlementDialog"], ["Something"]) is None


# --- property window -----------------------------------------------------------------------------------------------
@pytest.fixture
def doc():
    """2 x 1 bays, 2 storeys, slabs: sections COL40x40, BEAM30x60 and one shell section, all of concrete."""
    return templates.frame_3d(2, 6.0, 1, 5.0, 2, 3.6, True, 2)


def _select(doc, kind, names):
    doc.selection = {(kind, n) for n in names}


def _steel(doc):
    from rafistruct.model import Material
    with doc.edit("material"):
        doc.model.add_material(Material("S", E=2.1e8, nu=0.3, weight=77.0))


def test_read_equal_and_different_values(doc):
    m = doc.model
    a, b = list(m.frames)[:2]
    other = next(f for f in m.frames.values() if f.section != m.frames[a].section).name
    m.frames[b].release_i = (False,) * 5 + (True,)
    m.frames[other].angle = 90.0
    _select(doc, "frame", [a, b])
    got = PR.read(doc)
    assert set(got) == {"frame"} and got["frame"]["names"] == [a, b] and got["frame"]["section"] == m.frames[a].section
    assert got["frame"]["release_i"] == (False,) * 5 + (PR.MIXED,) and got["frame"]["release_j"] == (False,) * 6
    _select(doc, "frame", [a, other])
    got = PR.read(doc)["frame"]
    assert got["section"] is PR.MIXED and got["angle"] is PR.MIXED and got["material"] == m.section_material(m.frames[a].section)
    doc.selection = set()
    assert PR.read(doc) == {}


def test_flags_keep_the_other_directions(doc):
    m = doc.model
    a, b = list(m.frames)[:2]
    m.frames[a].release_j = (False, False, False, False, True, False)
    with doc.edit():
        PR.set_flag(doc, "frame", [a, b], "release_j", 5, True)
    m = doc.model
    assert m.frames[a].release_j == (False,) * 4 + (True, True) and m.frames[b].release_j == (False,) * 5 + (True,)
    base = [n for n, v in m.nodes.items() if any(v.restraint)][:2]
    with doc.edit():
        PR.set_restraint(doc, base, (True, True, True, False, False, False))
        PR.set_flag(doc, "node", base[:1], "restraint", 5, True)
    assert [doc.model.nodes[n].restraint for n in base] == [(True,) * 3 + (False, False, True), (True,) * 3 + (False,) * 3]


def test_unknown_values_are_refused(doc):
    f = next(iter(doc.model.frames))
    before = doc._state()
    for field, value in (("section", "NONE"), ("angle", float("nan"))):
        with pytest.raises(ValueError):
            with doc.edit():
                PR.set_value(doc, "frame", [f], field, value)
    with pytest.raises(ValueError):
        with doc.edit():
            PR.set_material(doc, "frame", [f], "NONE", True)
    assert doc._state() == before


def test_material_of_the_selected_only(doc):
    """The other frames keep their section and their weight. Weight by hand: half the beam of 6 m, 0.3 x 0.6 m, goes from 25 to 77 kN/m3."""
    _steel(doc)
    m = doc.model
    beam = next(n for n, f in m.frames.items() if f.section != "COL40x40" and
                abs(m.nodes[f.node_i].x - m.nodes[f.node_j].x) == pytest.approx(3.0))
    sec = m.frames[beam].section
    users = [n for n, f in m.frames.items() if f.section == sec]
    area = m.sections[sec].A
    assert area == pytest.approx(0.18)
    before = Analysis(m).run().total_load("DEAD")[2]
    use, = PR.sections_to_change(doc, "frame", [beam], "S")
    assert (use.section, use.others, use.shared) == (sec, len(users) - 1, True)
    with doc.edit():
        assert PR.set_material(doc, "frame", [beam], "S", True) == f"New section {sec}_S"
    m = doc.model
    assert m.frames[beam].section == f"{sec}_S" and [n for n, f in m.frames.items() if f.section == sec] == [n for n in users if n != beam]
    assert m.sections[sec].material != "S" and doc.section_shapes[f"{sec}_S"] == doc.section_shapes[sec]
    a = Analysis(m).run()
    assert a.total_load("DEAD")[2] - before == pytest.approx(-0.18 * 3.0 * (77.0 - 25.0), rel=1e-9)
    assert a.base_reaction("DEAD")[2] == pytest.approx(-a.total_load("DEAD")[2], rel=1e-9)
    doc.undo()
    assert f"{sec}_S" not in doc.model.sections and f"{sec}_S" not in doc.section_shapes


def test_material_of_the_whole_section(doc):
    _steel(doc)
    f = next(iter(doc.model.frames))
    sec, count = doc.model.frames[f].section, len(doc.model.sections)
    with doc.edit():
        assert PR.set_material(doc, "frame", [f], "S", False) is None
    assert doc.model.sections[sec].material == "S" and len(doc.model.sections) == count
    s = next(iter(doc.model.shells))
    everything = list(doc.model.shells)
    assert not PR.sections_to_change(doc, "shell", everything, "S")[0].shared
    with doc.edit():
        assert PR.set_material(doc, "shell", everything, "S", True) is None      # nobody else uses it: no copy
    assert doc.model.shell_sections[doc.model.shells[s].section].material == "S"


def test_material_of_a_varying_section(doc):
    """The ends of a section that varies have one material: a change of one of them alone is refused and nothing changes."""
    from rafistruct.model import Section
    from rafistruct.nonprismatic import Segment
    _steel(doc)
    sec = next(s for s in doc.model.sections if s != "COL40x40")
    with doc.edit():
        m = doc.model
        m.add_section(Section.rectangle("DEEP", m.sections[sec].material, 0.9, 0.3))
        m.add_nonprismatic("VAR", [Segment(sec, "DEEP")])
        a, b = [n for n, f in m.frames.items() if f.section == sec][:2]
        m.frames[a].section = "VAR"
    _select(doc, "frame", [a])
    assert PR.read(doc)["frame"]["varies"]
    with pytest.raises(ValueError, match="VAR"):
        PR.sections_to_change(doc, "frame", [a], "S")
    assert PR.sections_to_change(doc, "frame", [b], "S")[0].varying == ("VAR",)
    before = doc._state()
    with pytest.raises(ValueError, match="different materials"):
        with doc.edit():
            PR.set_material(doc, "frame", [b], "S", False)
    assert doc._state() == before
    with doc.edit():
        PR.set_material(doc, "frame", [b], "S", True)
    assert doc.model.frames[b].section == f"{sec}_S"


# --- widgets -------------------------------------------------------------------------------------------------------
class _Main:
    """What the panel needs of the main window."""

    def __init__(self, doc):
        self.doc, self.said = doc, []

    def statusBar(self):
        return self

    def showMessage(self, text, *_):
        self.said.append(text)

    def _safe(self, slot):
        slot()

    def _change(self, label, change):
        with self.doc.edit(label):
            change()


@pytest.fixture
def app(monkeypatch):
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_panel(app, doc):
    from PySide6.QtCore import Qt
    from rafistruct.gui.properties_ui import PropertiesPanel
    _steel(doc)
    main = _Main(doc)
    panel = PropertiesPanel(main)
    cols = [n for n, f in doc.model.frames.items() if f.section == "COL40x40"][:2]
    doc.model.frames[cols[0]].release_i = (False,) * 5 + (True,)
    _select(doc, "frame", cols)
    panel.show_document()
    m3 = panel.release["release_i"][5]
    assert m3.checkState() == Qt.PartiallyChecked and panel.fields["frame", "section"].currentText() == "COL40x40"
    steps = len(doc._undo)
    m3.click()                                                  # different: the first click ticks it for all
    assert [doc.model.frames[n].release_i[5] for n in cols] == [True, True] and m3.checkState() == Qt.Checked
    m3.click()
    assert not any(doc.model.frames[n].release_i[5] for n in cols)
    angle = panel.fields["frame", "angle"]
    angle.setText("abc")
    angle.setModified(True)
    angle.editingFinished.emit()
    assert "not a number" in main.said[-1] and angle.value() == 0.0
    angle.setText("30")
    angle.setModified(True)
    angle.editingFinished.emit()
    angle.editingFinished.emit()                                # leaving the field does not do it again
    assert [doc.model.frames[n].angle for n in cols] == [30.0, 30.0] and len(doc._undo) == steps + 3
    panel.ask_shared = lambda *a: None                          # Cancel
    material = panel.fields["frame", "material"]
    material.setCurrentText("S")
    material.activated.emit(0)
    assert len(doc._undo) == steps + 3 and material.currentText() != "S"
    panel.ask_shared = lambda *a: True
    material.setCurrentText("S")
    material.activated.emit(0)
    assert {doc.model.frames[n].section for n in cols} == {"COL40x40_S"}
    assert panel.fields["frame", "section"].currentText() == "COL40x40_S"


def test_tips_are_found_beside_the_fields(app, doc):
    from PySide6.QtCore import QPoint
    from rafistruct.gui import dialogs as D
    from rafistruct.gui.design_data import load_units
    from rafistruct.gui.help_ui import tip_of
    d = D.SpringDialog(load_units(doc.model))
    assert tip_of(d.vals[2]) == FH.TIPS["SpringDialog"]["UZ"]
    d = D.ReleasesDialog()
    assert tip_of(d.cj[5]) == FH.TIPS["ReleasesDialog"]["M3"]
    d = D.RestraintDialog()
    assert tip_of(d.checks[2]) == FH.TIPS["RestraintDialog"]["Translation Z"]
    d = D.OffsetDialog("Move", "m", "")
    assert tip_of(d.d[0]) is None
    d = D.NonprismaticDialog(doc)
    d.show()
    header = d.table.horizontalHeader()
    at = QPoint(header.sectionViewportPosition(4) + 5, 5)
    assert tip_of(header.viewport(), at) == FH.TIPS["NonprismaticDialog"]["EI33 varies"]
    d.close()


def test_guide_window(app):
    from PySide6.QtCore import Qt
    from rafistruct.gui.guide_ui import GuideWindow
    g = GuideWindow()
    g.open_at("Local axes")
    assert g.list.currentItem().data(Qt.UserRole) == "Local axes" and g.page.textCursor().block().text() == "Local axes"
    g.filter.setText("merge dup")
    shown = [g.index.item(k) for k in range(g.index.count()) if not g.index.item(k).isHidden()]
    assert [i.text() for i in shown] == ["Merge Duplicates"]
    g.index.setCurrentItem(shown[0])
    assert g.page.textCursor().selectedText() == "Merge Duplicates"
