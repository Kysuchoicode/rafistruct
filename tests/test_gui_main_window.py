"""The commands of the main window with their dialogs, filled in as a user would. No window is shown; the settings, the clipboard
and the files of the user are not touched."""
import numpy as np
import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)

from PySide6.QtCore import QSettings, Qt  # noqa: E402
from PySide6.QtGui import QDesktopServices, QImage  # noqa: E402
from PySide6.QtWidgets import (QApplication, QColorDialog, QDialog, QFileDialog, QInputDialog, QMenu, QMessageBox,  # noqa: E402
                               QWidget)

from rafistruct.analysis import Analysis  # noqa: E402
from rafistruct.gui import dialogs as D  # noqa: E402
from rafistruct.gui import editing_ui as EU  # noqa: E402
from rafistruct.gui import main_window as MW  # noqa: E402
from rafistruct.gui import modelling_ui as MU  # noqa: E402
from rafistruct.gui import templates as T  # noqa: E402
from rafistruct.gui.design_data import load_units  # noqa: E402
from rafistruct.gui.viewer import ModelView  # noqa: E402
from rafistruct.model import LinkProperty, Model  # noqa: E402


class Clipboard:
    content = ""

    def text(self):
        return self.content

    def setText(self, text):
        self.content = text

    def setImage(self, image):
        self.content = image


class User:
    """Answers the dialogs: fill(dialog) enters the values, then OK; without fill every dialog is cancelled."""

    def __init__(self):
        self.fill = None
        self.seen, self.said = [], []
        self.number = self.path = None

    def exec(self, dialog):
        self.seen.append(type(dialog).__name__)
        if isinstance(dialog, QMessageBox):
            self.said.append(dialog.text())
            return QMessageBox.Cancel
        if self.fill is None:
            dialog.reject()
        else:
            self.fill(dialog)
            dialog.accept()
        return dialog.result()

    def message(self, kind):
        def show(parent, title, text, *rest):
            self.said.append(f"{kind}: {text}")
            return QMessageBox.Cancel
        return show


@pytest.fixture
def user(monkeypatch):
    app = QApplication.instance() or QApplication([])
    u, clipboard = User(), Clipboard()
    monkeypatch.setattr(QDialog, "exec", lambda self: u.exec(self))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: u.exec(self))
    monkeypatch.setattr(QMenu, "exec", lambda self, *a: None)
    monkeypatch.setattr(QWidget, "show", lambda self: None)
    for kind in ("information", "warning", "question", "critical"):
        monkeypatch.setattr(QMessageBox, kind, u.message(kind))
    for name in ("getInt", "getDouble", "getText", "getItem"):
        monkeypatch.setattr(QInputDialog, name, lambda *a, **k: (u.number, u.number is not None))
    for name in ("getOpenFileName", "getSaveFileName"):
        monkeypatch.setattr(QFileDialog, name, lambda *a, **k: (u.path or "", ""))
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a, **k: pytest.fail("not expected"))
    monkeypatch.setattr(ModelView, "picture", lambda self, *a: QImage(8, 8, QImage.Format_RGB32))  # needs a window on the screen
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda *a: True)
    monkeypatch.setattr(QApplication, "clipboard", lambda *a: clipboard)
    u.app = app
    return u


@pytest.fixture
def main(user, tmp_path, monkeypatch):
    monkeypatch.setattr(MW, "QSettings", lambda *a: QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat))
    w = MW.MainWindow()
    w.set_document(T.frame_3d(2, 6.0, 1, 5.0, 2, 3.6, True, 2), fit=True)      # kN, m; frames, slabs, supports, load cases
    yield w
    w.doc.dirty = False
    w.close()
    user.app.removeEventFilter(w.form_help)
    w.deleteLater()


def commands(menu):
    for a in menu.actions():
        if a.menu():
            yield from commands(a.menu())
        elif not a.isSeparator():
            yield a


def select(main, kind, n=None):
    names = list(getattr(main.doc.model, {"node": "nodes", "frame": "frames", "shell": "shells"}[kind]))[:n]
    main.doc.selection = {(kind, x) for x in names}
    main.doc.notify("selection")
    return names


def beams(main):
    m = main.doc.model
    return [n for n, f in m.frames.items() if m.nodes[f.node_i].z == m.nodes[f.node_j].z]


def loaded(main):
    """An empty load case T without self weight, for loads whose total is known by hand."""
    main.doc.model.add_load_case("T", 0.0)
    main._last_case = "T"
    return main.doc.model.load_cases["T"]


def frame_length(m, name):
    f = m.frames[name]
    return float(np.linalg.norm(np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz)))


def fields(widgets, values):
    for w, v in zip(widgets, values, strict=True):
        w.setValue(v)


def total_reaction(main):
    res = Analysis(main.doc.model).run()
    return np.sum([res.reaction("T", n)[:3] for n, x in main.doc.model.nodes.items() if any(x.restraint)], axis=0)


# --- every command ------------------------------------------------------------------------------------------------
CHANGES = {"Cut", "Delete Selected Objects", "Nudge Left", "Nudge Right", "Nudge Up", "Nudge Down", "Lock Model",
           "Divide Selected Frames at Crossings", "Join Selected Frames"}
NOT_RUN = {"Exit", "Connect to Claude Desktop"}


@pytest.mark.parametrize("chosen", ["nothing", "everything"])
def test_every_command_opens_and_cancel_changes_nothing(main, user, chosen):
    doc = main.doc
    ran = 0
    for a in [a for top in main.menu_bar.actions() for a in commands(top.menu())]:
        text = a.text()
        if text in NOT_RUN or chosen == "everything" and text in CHANGES or not a.isEnabled():
            continue
        if chosen == "everything":
            doc.selection = {(k, x) for k, names in (("node", doc.model.nodes), ("frame", doc.model.frames),
                                                     ("shell", doc.model.shells)) for x in names}
        else:
            doc.selection = set()
        before = doc._state()
        a.trigger()
        ran += 1
        assert main.doc is doc and doc._state() == before, text
        wrong = [s for s in user.said if s.startswith(("critical", "Error"))]
        assert not wrong, (text, wrong)
    assert ran > 130
    if chosen == "everything":
        assert len(set(user.seen)) > 50                             # different dialogs


# --- loads: the reactions are the total typed in -------------------------------------------------------------------
def test_joint_loads(main, user):
    lc = loaded(main)
    names = select(main, "node", 4)
    user.fill = lambda d: fields(d.vals, (1.0, 2.0, -3.0, 0.0, 0.0, 0.0))
    main.assign_nodal_load()
    assert {x.node for x in lc.nodal} == set(names)
    assert total_reaction(main) == pytest.approx((-4.0, -8.0, 12.0), rel=1e-9)
    user.fill = lambda d: (fields(d.vals, (1.0, 0.0, 0.0, 0.0, 0.0, 0.0)), d.opt.add.setChecked(True))
    main.assign_nodal_load()
    assert total_reaction(main) == pytest.approx((-8.0, -8.0, 12.0), rel=1e-9)
    user.fill = lambda d: d.opt.delete.setChecked(True)
    main.assign_nodal_load()
    assert main.doc.model.load_cases["T"].nodal == []


def test_distributed_and_point_loads_on_beams(main, user):
    loaded(main)
    names = beams(main)
    main.doc.selection = {("frame", n) for n in names}
    m = main.doc.model
    length = sum(frame_length(m, n) for n in names)

    def trapezoidal(d):
        d.value.setValue(4.0)
        d.vary.setChecked(True)
        assert d.value2.isEnabled()
        d.value2.setValue(8.0)
    user.fill = trapezoidal
    main.assign_dist_load()
    assert total_reaction(main) == pytest.approx((0.0, 0.0, 6.0 * length), rel=1e-9, abs=1e-9 * length)
    user.fill = lambda d: d.value.setValue(5.0)
    main.assign_point_load()
    assert total_reaction(main) == pytest.approx((0.0, 0.0, 6.0 * length + 5.0 * len(names)), rel=1e-9, abs=1e-9 * length)


def test_distributed_load_that_ends_before_it_starts_is_refused(main, user):
    loaded(main)
    select(main, "frame", 1)
    before = main.doc._state()
    user.fill = lambda d: (d.start.setValue(0.8), d.end.setValue(0.2))
    main._safe(main.assign_dist_load)
    assert "end point must be greater" in user.said[-1] and main.doc._state() == before


def test_shell_loads(main, user):
    loaded(main)
    select(main, "shell")                                           # two floors of 12 m x 5 m
    user.fill = lambda d: d.value.setValue(2.5)
    main.assign_shell_load()
    assert total_reaction(main) == pytest.approx((0.0, 0.0, 2.5 * 120.0), rel=1e-9, abs=1e-7)


def test_support_settlement(main, user):
    lc = loaded(main)
    m = main.doc.model
    support = next(n for n, x in m.nodes.items() if all(x.restraint))
    main.doc.selection = {("node", support)}
    user.fill = lambda d: fields(d.vals, (0.0, 0.0, -0.01, 0.0, 0.0, 0.0))
    main.assign_settlement()
    assert lc is m.load_cases["T"]
    assert Analysis(m).run().displacement("T", support)[2] == pytest.approx(-0.01, rel=1e-12)
    assert np.abs(total_reaction(main)).max() < 1e-6


def test_temperature_of_frames_and_shells(main, user):
    lc = loaded(main)
    names = select(main, "frame", 2)
    user.fill = lambda d: d.vals[0].setValue(20.0)
    main.assign_temperature(False)
    assert [(x.frame, x.uniform) for x in lc.frame_temperature] == [(n, 20.0) for n in names]
    shells = select(main, "shell", 1)
    main.assign_temperature(True)
    assert [x.shell for x in lc.shell_temperature] == shells


def test_joint_pattern_gives_a_hydrostatic_pressure(main, user):
    m = main.doc.model
    m.add_joint_pattern("WATER")
    select(main, "node")

    def water(d):
        d.level.setValue(7.2)
        d.rate.setValue(10.0)
    user.fill = water
    main.assign_pattern_values()
    m = main.doc.model
    for n in m.nodes.values():
        assert n.patterns.get("WATER", 0.0) == pytest.approx(10.0 * (7.2 - n.z), abs=1e-9)


# --- assignments ---------------------------------------------------------------------------------------------------
def test_sections_angles_and_modifiers(main, user):
    m = main.doc.model
    names = select(main, "frame", 3)
    other = next(s for s in m.frame_sections() if s != m.frames[names[0]].section)
    user.fill = lambda d: d.list.setCurrentItem(d.list.findItems(other, Qt.MatchExactly)[0])
    main.assign_frame_section()
    assert {m.frames[n].section for n in names} == {other}
    user.number = 30.0
    main.assign_angle()
    assert {m.frames[n].angle for n in names} == {30.0}
    shells = select(main, "shell", 2)
    main.assign_shell_angle()
    assert {m.shells[n].angle for n in shells} == {30.0}


def test_end_offsets_and_wall_connection(main, user):
    names = select(main, "frame", 2)

    def lengths(d):
        d.choice.button(1).click()
        fields((d.i, d.j, d.factor), (0.2, 0.3, 1.0))
    user.fill = lengths
    main.assign_end_offsets()
    m = main.doc.model
    assert {(m.frames[n].offset_i, m.frames[n].offset_j, m.frames[n].rigid_zone) for n in names} == {(0.2, 0.3, 1.0)}
    user.fill = lambda d: d.cj.setChecked(True)
    main.assign_wall_connection()
    assert {(m.frames[n].wall_i, m.frames[n].wall_j) for n in names} == {(False, True)}


def test_design_data_keeps_what_varies(main, user):
    names = select(main, "frame", 2)
    main.doc.selection = {("frame", names[0])}
    user.fill = lambda d: d.edits["k_major"].setValue(0.7)
    main.assign_design_data()
    main.doc.selection = {("frame", n) for n in names}
    user.fill = lambda d: (d.edits["k_minor"].setValue(0.8), d.flags["ltb_restrained"].setChecked(True))
    main.assign_design_data()
    data = [main.doc.model.frame_design[n] for n in names]
    assert [x.k_major for x in data] == [0.7, 1.0] and [x.k_minor for x in data] == [0.8, 0.8]
    assert all(x.ltb_restrained for x in data)
    user.fill = lambda d: d.edits["C1"].setText("abc")
    before = main.doc._state()
    main.assign_design_data()
    assert "C1: 'abc' is not a number" in user.said[-1] and main.doc._state() == before
    user.fill = lambda d: d.remove.setChecked(True)
    main.assign_design_data()
    assert not set(names) & set(main.doc.model.frame_design)


# --- geometry ------------------------------------------------------------------------------------------------------
def test_move_undo_and_node_coordinates(main, user):
    m = main.doc.model
    name = select(main, "node", 1)[0]
    x, y, z = m.nodes[name].xyz
    before = main.doc._state()

    def offset(d):
        assert not any(d.values())
        fields(d.findChildren(D.SciEdit), (0.25, -0.5, 0.0))
    user.fill = offset
    main.move_selected()
    assert main.doc.model.nodes[name].xyz == pytest.approx((x + 0.25, y - 0.5, z))
    main.a_undo.trigger()
    assert main.doc._state() == before
    main.doc.selection = {("node", name)}
    user.fill = lambda d: d.w[2].setValue(1.0)                      # only Z is given
    main.edit_coordinates()
    assert main.doc.model.nodes[name].xyz == pytest.approx((x, y, 1.0))


@pytest.mark.parametrize("tab,copies", [(0, 3), (1, 1), (2, 1)])
def test_replicate(main, user, tab, copies):
    nodes, frames, shells = (len(x) for x in (main.doc.model.nodes, main.doc.model.frames, main.doc.model.shells))
    main.select_all()

    def far_away(d):
        d.tabs.setCurrentIndex(tab)
        d.d[1].setValue(100.0)
        d.n_linear.setValue(3)
        fields(d.centre, (100.0, 100.0))
        d.position.setValue(-50.0)
    user.fill = far_away
    main.replicate()
    m = main.doc.model
    assert (len(m.nodes), len(m.frames), len(m.shells)) == tuple((copies + 1) * n for n in (nodes, frames, shells))


def test_divide_and_join_give_the_frame_back(main, user):
    m = main.doc.model
    name = beams(main)[0]
    count, length = len(m.frames), frame_length(m, name)
    main.doc.selection = {("frame", name)}
    user.number = 4
    main.divide_frames()
    m = main.doc.model
    parts = main.doc.selected("frame")
    assert len(m.frames) == count + 3 and [frame_length(m, n) for n in parts] == pytest.approx([length / 4] * 4)
    main.join_frames()
    m = main.doc.model
    assert len(m.frames) == count and any(frame_length(m, n) == pytest.approx(length) for n in main.doc.selected("frame"))


def test_mesh_shells_warns_of_the_loose_edge(main, user):
    count = len(main.doc.model.shells)
    select(main, "shell", 1)
    user.fill = lambda d: fields((d.n1, d.n2), (2, 3))
    main.mesh_shells()
    assert len(main.doc.model.shells) == count + 5
    assert user.said[-1].startswith("warning: Nodes on the edge of a shell are not connected")


# --- definitions ---------------------------------------------------------------------------------------------------
def test_combination_dialog(main, user):
    a, b = list(main.doc.model.load_cases)[:2]
    d = D.ComboEditDialog(main.doc, None)
    assert d.factors() == {a: 1.0, b: 1.0}
    d.table.cellWidget(0, 1).setValue(1.35)
    d._add(a, 0.15)                                                 # the same case twice: the factors are added
    assert d.factors() == pytest.approx({a: 1.5, b: 1.0})


def test_link_property_dialog_reads_back_what_it_shows(user):
    kn = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    p = LinkProperty("G", (True, True, False, False, False, False), (100.0, 5.0, 0.0, 0.0, 0.0, 0.0), kind="gap",
                     nonlinear=(True, False, False, False, False, False), k=(200.0, *kn[1:]), dis=(0.01, *kn[1:]), dj2=0.4)
    d = D.LinkPropertyDialog(load_units(Model("m", units="kN-m")), p)
    v = d.values()
    assert {k: v[k] for k in ("dofs", "ke", "nonlinear", "k", "dis", "dj2", "kind")} == {
        k: getattr(p, k) for k in ("dofs", "ke", "nonlinear", "k", "dis", "dj2", "kind")}
    d.kind.setCurrentIndex(3)
    assert d.curve[0].isEnabled() and not d.k[0].isEnabled()
    d.curve[0].setText("-1 -2; 0 0; 1 3")
    assert d.values()["curves"][0] == ((-1.0, -2.0), (0.0, 0.0), (1.0, 3.0))
    d.curve[0].setText("-1 -2 5; 0 0")
    with pytest.raises(ValueError, match="Curve for U1"):
        d.values()


# --- files, analysis and results -----------------------------------------------------------------------------------
def test_save_and_open_give_the_same_model(main, user, tmp_path):
    user.path = str(tmp_path / "frame.scm")
    assert main.save_as()
    before = main.doc.model.to_dict()
    select(main, "frame", 1)
    main.delete_selected()
    assert main.doc.model.to_dict() != before and main.doc.dirty
    main.doc.dirty = False
    main.open_model(user.path)
    assert main.doc.model.to_dict() == before and not main.doc.dirty


def test_export_and_import_of_sap2000_text(main, user, tmp_path):
    user.path = str(tmp_path / "frame.s2k")
    main.export_s2k()
    old = main.doc.model
    main.doc.dirty = False
    main.import_s2k()
    m = main.doc.model
    assert m is not old and (len(m.nodes), len(m.frames), len(m.shells)) == (len(old.nodes), len(old.frames), len(old.shells))
    assert frame_length(m, next(iter(m.frames))) == pytest.approx(frame_length(old, next(iter(old.frames))))


def test_run_analysis_then_the_windows_of_the_results(main, user):
    loaded(main)
    select(main, "shell")
    user.fill = lambda d: d.value.setValue(2.5)
    main.assign_shell_load()
    user.fill = None
    main.run_analysis()
    doc = main.doc
    assert doc.analysis is not None
    supports = [n for n, x in doc.model.nodes.items() if any(x.restraint)]
    assert sum(doc.analysis.reaction("T", n)[2] for n in supports) == pytest.approx(300.0, rel=1e-9)
    for kind, name in (("frame", beams(main)[0]), ("node", supports[0]), ("shell", next(iter(doc.model.shells)))):
        d = D.InfoDialog(doc, kind, name, "T")
        d.resize(700, 500)
        assert not d.grab().isNull()                                # draws the diagrams
        assert name in d.windowTitle()
    for a in main.menu_bar.actions():
        if a.text() in ("Dis&play", "Desi&gn"):
            for c in commands(a.menu()):
                c.trigger()
    assert not [s for s in user.said if s.startswith("critical")]


# --- lists of definitions ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("dialog,attr", [(D.MaterialsDialog, "materials"), (D.ShellSectionsDialog, "shell_sections"),
                                         (D.LinkPropertiesDialog, "link_properties"), (MU.ConstraintsDialog, "constraints")])
def test_add_modify_copy_and_delete_a_definition(main, user, dialog, attr):
    d = dialog(main)
    if dialog is MU.ConstraintsDialog:
        d.kind.setCurrentIndex(d.kind.findData("body"))
    names = lambda: list(getattr(main.doc.model, attr))
    before = names()
    user.fill = lambda x: x.name.setText("NEW1")
    d.add()
    assert names() == [*before, "NEW1"] and d.current() == "NEW1" and d.describe("NEW1")
    user.fill = lambda x: x.name.setText("NEW2")
    d.modify()
    assert names() == [*before, "NEW2"]
    user.fill = lambda x: x.name.setText("NEW3")
    d.copy()
    assert names() == [*before, "NEW2", "NEW3"]
    d.delete()
    assert names() == [*before, "NEW2"]


def test_a_definition_in_use_or_without_a_name_is_refused(main, user):
    d = D.ShellSectionsDialog(main)
    before = main.doc._state()
    d.delete()
    assert "is in use" in user.said[-1]
    user.fill = lambda x: x.name.setText("  ")
    d.add()
    assert "cannot be empty" in user.said[-1]
    used = d.names()[0]
    user.fill = lambda x: x.name.setText(used)
    d.add()
    assert "already exists" in user.said[-1] and main.doc._state() == before


def test_modified_shell_section_keeps_its_shells(main, user):
    d = D.ShellSectionsDialog(main)
    count = main.doc.shell_section_users(d.current())

    def change(x):
        x.name.setText("S200")
        x.t.setValue(0.2)
        x.kind.setCurrentIndex(1)
    user.fill = change
    d.modify()
    s = main.doc.model.shell_sections["S200"]
    assert (s.thickness, s.shell_type) == (0.2, "thick") and main.doc.shell_section_users("S200") == count > 0


def test_combinations_to_tcvn_2737(main, user):
    m = main.doc.model
    first, second = list(m.load_cases)[:2]
    d = D.Tcvn2737Dialog(main.doc)
    for r, kind in ((0, "permanent"), (1, "short_term")):
        types = d.table.cellWidget(r, 2)
        types.setCurrentIndex(types.findData(kind))
        d.table.cellWidget(r, 3).setValue(1.1 if r == 0 else 1.3)
    d.table.cellWidget(1, 3).setText("much")
    before = main.doc._state()
    d.accept()
    assert d.result() == 0 and "must be numbers" in user.said[-1] and main.doc._state() == before
    d.table.cellWidget(1, 3).setValue(1.3)
    d.accept()
    made = {n: c for n, c in main.doc.model.combinations.items() if n.startswith("TCVN-")}
    assert d.result() == QDialog.Accepted and made
    assert any(c.factors == pytest.approx({first: 1.1, second: 1.3}) for c in made.values())


# --- duplicates, assignments, labels -------------------------------------------------------------------------------
def test_merge_duplicates(main, user):
    m = main.doc.model
    f = m.frames[beams(main)[0]]
    count = len(m.frames)
    m.add_frame("twin", f.node_i, f.node_j, f.section)
    main.doc.selection = set()
    EU.select_duplicates(main)
    assert main.doc.selection == {("frame", "twin")} or main.doc.selection == {("frame", f.name)}
    main.doc.selection = set()
    user.fill = lambda d: d.tick(Qt.Checked)
    EU.merge_duplicates(main)
    assert user.seen[-1] == "MergeDuplicatesDialog" and len(main.doc.model.frames) == count


def test_copy_and_paste_assigns(main, user):
    m = main.doc.model
    a, b, c = beams(main)[:3]
    m.frames[a].angle = 45.0
    main.doc.selection = {("frame", a)}
    EU.copy_assigns(main)
    main.doc.selection = {("frame", b)}
    user.fill = lambda d: None
    EU.paste_assigns(main)
    m = main.doc.model
    assert [m.frames[n].angle for n in (a, b, c)] == [45.0, 45.0, 0.0]


def test_change_labels(main, user):
    old = len(main.doc.model.nodes)
    main.doc.selection = set()

    def number(d):
        d.prefix.setText("J")
        d.first.setValue(10)
        d.step.setValue(10)
        d.number()
    user.fill = number
    EU.change_labels(main)
    m = main.doc.model
    assert set(m.nodes) == {f"J{10 * (k + 1)}" for k in range(old)}
    by_label = [m.nodes[f"J{10 * (k + 1)}"] for k in range(old)]
    assert [n.z for n in by_label] == sorted(n.z for n in by_label)
    assert Analysis(m)


# --- output --------------------------------------------------------------------------------------------------------
def test_export_dxf_holds_every_frame(main, user, tmp_path):
    user.path = str(tmp_path / "frame.dxf")
    main.export_dxf()
    text = (tmp_path / "frame.dxf").read_text(encoding="utf-8", errors="replace").split("\n")
    assert sum(x.strip() == "LINE" for x in text) >= len(main.doc.model.frames)


def test_property_and_chart_windows_draw(main, user):
    for name in list(main.doc.model.shells)[:1]:
        assert not D.InfoDialog(main.doc, "shell", name, None).grab().isNull()
    for kind, name in (("frame", beams(main)[0]), ("node", next(iter(main.doc.model.nodes)))):
        assert D.InfoDialog(main.doc, kind, name, None).windowTitle().endswith(name)
