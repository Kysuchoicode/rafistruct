"""rafistruct-gui --smoke-test <model>: start the interface, open the model, run the analysis, draw every
result view and check that the reactions balance the loads. Exit code 0 = passed, 1 = failed with the
reason on stderr. Used on every pull request (ROADMAP 10.3) and on the packaged program (10.4)."""
from __future__ import annotations

import os
import sys
import tempfile
import traceback

import numpy as np

TOLERANCE = 1e-9        # reaction against load, relative (CLAUDE.md, "Always check equilibrium")


class SmokeTestError(Exception):
    pass


def check_equilibrium(analysis) -> list:
    """One line per load case; SmokeTestError if a total reaction differs from the total load."""
    lines = []
    for case in analysis.model.load_cases:
        load, reaction = analysis.total_load(case), analysis.base_reaction(case, springs=True)[:3]
        error = float(np.abs(load + reaction).max())
        scale = float(np.abs(load).max())
        text = (f"case {case}: total load ({', '.join(f'{v:.6g}' for v in load)}), "
                f"total reaction ({', '.join(f'{v:.6g}' for v in reaction)})")
        # without a load (for example settlements only) the reactions must balance among themselves
        if not error <= TOLERANCE * (scale or max(1.0, float(np.abs(analysis.base_reaction(case, springs=True)).max()))):
            raise SmokeTestError(f"{text}: not in equilibrium, difference {error:.3g}")
        lines.append(text)
    return lines


def check_picture(view) -> str:
    """Save the view as the menu does and read the file again."""
    from PySide6.QtGui import QImage

    with tempfile.TemporaryDirectory() as folder:
        file = os.path.join(folder, "view.png")
        if not view.picture().save(file, "PNG"):
            raise SmokeTestError("the picture of the view could not be written")
        image = QImage(file)
    if [image.width(), image.height()] != list(view.window_size):
        raise SmokeTestError(f"picture of {image.width()} x {image.height()} pixels for a view of {view.window_size}")
    colours = {image.pixel(x, y) for x in range(0, image.width(), 5) for y in range(0, image.height(), 5)}
    if len(colours) < 20:
        raise SmokeTestError("the picture of the view is empty")
    return f"{image.width()} x {image.height()} pixels"


def check_printing(window, opengl: bool = True) -> str:
    """The active view and the table of the nodes as PDF files."""
    from .page_layout import PageSetup
    from .printing import make_printer, print_picture, print_tables
    from .results import build_table

    setup, sizes = PageSetup(), []
    with tempfile.TemporaryDirectory() as folder:
        for name in ("view", "tables") if opengl else ("tables",):
            path = os.path.join(folder, name + ".pdf")
            if name == "view":
                print_picture(make_printer(setup, path), window.doc, setup, window.active_view.print_image())
            else:
                print_tables(make_printer(setup, path), window.doc, setup, [("Nodes", build_table(window.doc, "Nodes", [], 5))])
            with open(path, "rb") as fh:
                data = fh.read()
            if not data.startswith(b"%PDF") or len(data) < 2000:
                raise SmokeTestError(f"the PDF of the {name} is empty")
            sizes.append(f"{name} {len(data)} bytes")
    return ", ".join(sizes)


def check_report(window) -> str:
    """The calculation report as PDF and Word, and the windows about the last run."""
    from docx import Document as WordFile

    from .report import ReportSetup
    from .report_ui import LastRunDialog, ReportSetupDialog, TextWindow, pictures, show_text, write_report

    doc, setup, sizes = window.doc, ReportSetup(), []
    camera, shown = window.active_view.camera_position, pictures(window)
    if window.active_view.camera_position != camera:
        raise SmokeTestError("the pictures of the report changed the view")
    with tempfile.TemporaryDirectory() as folder:
        for end in (".pdf", ".docx"):
            path = os.path.join(folder, "report" + end)
            write_report(path, doc, window._page(), setup, shown)
            with open(path, "rb") as fh:
                data = fh.read()
            if not data.startswith(b"%PDF" if end == ".pdf" else b"PK") or len(data) < 5000:
                raise SmokeTestError(f"the report {end} is empty")
            sizes.append(f"{end} {len(data)} bytes")
        word = WordFile(path)
        if len(word.tables) < 5 or len(word.inline_shapes) != len(shown):
            raise SmokeTestError("the Word report has no tables or not its pictures")
    dialog = ReportSetupDialog(doc, setup, window)
    if dialog.setup() != setup:
        raise SmokeTestError("Report Setup changes the settings without an input")
    text = show_text(window, TextWindow.LOG)
    if "Finished" not in text.text.toPlainText() or "Finished" not in LastRunDialog(doc, window).text.toPlainText():
        raise SmokeTestError("the details of the last run are not shown")
    text.kind.setCurrentText(TextWindow.INPUT)
    if "NODES" not in text.text.toPlainText():
        raise SmokeTestError("the input data are not shown")
    text.close()
    return ", ".join(sizes)


def check_result_dialogs(window, case: str) -> None:
    """Every result dialog with its default settings, then the stresses, and one picture of the animation."""
    view = window.active_view
    for kind in ("deformed", "forces", *(["shell"] if window.doc.model.shells else [])):
        window.display_dialog(kind)
        dialog = window.result_dialog
        dialog.case.setCurrentText(case)
        for stress in ((False, True) if kind != "deformed" else (False,)):
            if kind != "deformed":
                dialog.type.set(stress)
            if not dialog.apply() or view.draw_error is not None:
                raise SmokeTestError(f"dialog '{kind}' could not be drawn: {view.draw_error}")
        if kind == "deformed":
            view.animate(True)
            view.show_phase(0.5)
            view.animate(False)
        dialog.close()


def check_loads_dialog(window, case: str) -> None:
    """Every type of load that the case has, shell loads also as contours."""
    from . import load_display as LD
    view = window.active_view
    window.display_dialog("loads")
    dialog = window.result_dialog
    dialog.case.setCurrentText(case)
    for kind in sorted(dialog.found):
        for contours in ((False, True) if kind in LD.SHELL_TYPES else (False,)):
            dialog.type.set(kind)
            dialog.style.set(contours)
            for box in (dialog.direction, dialog.face):
                box.setCurrentIndex(box.count() - 1)
            if not dialog.apply() or view.draw_error is not None or (contours and "load_contours" not in view.renderer.actors):
                raise SmokeTestError(f"loads '{kind}' could not be drawn: {view.draw_error}")
    dialog.close()


def check_claude_button(window) -> str:
    """The connection with Claude Desktop is off at the start; its button switches it on and off again."""
    window.assistant.name += f"-smoke-test-{os.getpid()}"       # not the channel of a program that is in use
    for k, on in enumerate((False, True, False)):
        if k:
            window.a_claude.trigger()
        if (window.assistant.is_on(), window.a_claude.isChecked(), not window.lb_claude.isHidden()) != (on,) * 3:
            raise SmokeTestError(f"the connection with Claude Desktop is not {'on' if on else 'off'}")
    return "off, on, off"


def check_proposal(window) -> str:
    """A proposal of the assistant: shown but not applied, then applied by the button of the panel, then undone."""
    from ..assistant.editing import WAITING, propose
    doc = window.doc
    before = doc._state()
    lines = [[0.0, 0.0, 1000.0, 1.0, 0.0, 1000.0]]
    propose(doc, "Smoke test", [{"op": "add_frames", "section": doc.model.frame_sections()[0], "lines": lines}])
    dock = window.proposal_dock
    drawn = [n for n in window.views[0].renderer.actors if n.startswith("proposal_")]
    if doc._state() != before or doc.proposal.status != WAITING or dock.isHidden() or not dock.table.rowCount() or not drawn:
        raise SmokeTestError("the proposal is not shown, or it changed the model before Apply")
    dock.bt_apply.click()
    if len(doc.model.frames) != len(before["model"]["frames"]) + 1 or not dock.isHidden():
        raise SmokeTestError("Apply did not make the proposed change")
    window.a_undo.trigger()
    if doc._state() != before:
        raise SmokeTestError("Undo did not take the proposal back")
    return "shown, applied, undone"


def check_start(window, path: str) -> str:
    """The program begins with New Model over an empty grid; a model file it is started with is opened without it."""
    from PySide6.QtWidgets import QDialog

    from .dialogs import NewModelDialog

    asked = []
    exec_ = NewModelDialog.exec
    NewModelDialog.exec = lambda d: asked.append(d) or QDialog.Rejected
    try:
        window.start()
        if len(asked) != 1 or window.doc.model.nodes:
            raise SmokeTestError("the program does not begin with New Model and an empty grid")
        window.start(path)
        if len(asked) != 1 or window.doc.path != path:
            raise SmokeTestError(f"started with {path}, the program does not open just this file")
    finally:
        NewModelDialog.exec = exec_
    return "New Model, or the model file"


def check_snap_ring(view, app, p) -> None:
    """Moving the mouse near the node p draws a red circle around it, and only there; it goes when the mouse leaves."""
    from PySide6.QtCore import QEvent

    def red() -> np.ndarray:
        app.processEvents()
        a = view.screenshot(return_img=True)[:, :, :3].astype(int)
        return np.argwhere((a[:, :, 0] > 180) & (a[:, :, 1] < 90) & (a[:, :, 2] < 90))[:, ::-1]

    view._update_temp(None)
    before = {tuple(q) for q in red()}
    at = view.project(np.array([p], float))[0]
    view._hover(at[0] + 5, at[1] - 4)
    ring = np.array([q for q in red() if tuple(q) not in before]).reshape(-1, 2)
    r = np.linalg.norm(ring / view.devicePixelRatioF() - at, axis=1)
    if len(ring) < 20 or r.min() < 1.5 or r.max() > 7:
        raise SmokeTestError(f"no red circle around the point {p} that the mouse catches: {len(ring)} red pixels")
    if "hover_text" not in view.renderer.actors:
        raise SmokeTestError("the point that the mouse catches has no name beside it")
    view.leaveEvent(QEvent(QEvent.Leave))
    if "hover" in view.renderer.actors:
        raise SmokeTestError("the red circle stays after the mouse has left the view")


def check_draw_and_view(window, app) -> str:
    """Quick drawing, Reshape and Measure with the mouse in a model of their own, then a saved view, limits and Previous Zoom."""
    import numpy as np
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    from .templates import frame_3d

    opened, view = window.doc, window.views[1]
    window.set_document(frame_3d(2, 6.0, 1, 5.0, 2, 3.6))
    doc, m = window.doc, lambda: window.doc.model
    window.set_active_view(view)

    def drag(a, b) -> None:
        app.processEvents()
        at = [QPointF(*x) for x in view.project(np.array([a, b], float))]
        steps = [(view.mousePressEvent, QEvent.MouseButtonPress, at[0]), (view.mouseMoveEvent, QEvent.MouseMove, at[1]),
                 (view.mouseReleaseEvent, QEvent.MouseButtonRelease, at[1])]
        for handler, kind, p in steps:
            handler(QMouseEvent(kind, p, view.mapToGlobal(p), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))

    def expect(what: str, ok: bool) -> None:
        if not ok:
            raise SmokeTestError(f"{what} does not work: {window.statusBar().currentMessage()}")

    n = len(m().frames)
    view.set_view("XY", 1)
    window.a_qbeam.trigger()
    drag((3, 2.5, 3.6), (3, 2.5, 3.6))              # two beams, each divides two main beams
    expect("Quick Draw Secondary Beams", len(m().frames) == n + 2 + 4 and not window.draw_dock.isHidden())
    view.set_view("XZ", 0)
    window.a_qbrace.trigger()
    drag((9, 0, 5.4), (9, 0, 5.4))
    expect("Quick Draw Braces", len(m().frames) == n + 2 + 4 + 2)
    window.a_reshape.trigger()
    node = m().find_node(0, 0, 7.2)
    drag((0, 0, 7.2), (3, 0, 7.2))                  # to the middle of the beam, which moves too: nothing to catch there
    expect("Reshape", m().nodes[node].xyz == (0.0, 0.0, 7.2))
    doc.grid.z.append(9.0)
    doc.grid.normalize()
    view.set_view("XZ", 0)
    drag((0, 0, 7.2), (0, 0, 9.0))
    expect("Reshape", np.allclose(m().nodes[node].xyz, (0, 0, 9.0)))
    window.a_undo.trigger()
    expect("Undo of Reshape", m().nodes[node].xyz == (0.0, 0.0, 7.2))
    window.a_measure.trigger()
    check_snap_ring(view, app, (6, 0, 3.6))
    for command in (window.a_reshape, window.a_select):
        command.trigger()
        check_snap_ring(view, app, (6, 0, 3.6))
    view._hover(*(view.project(np.array([(3.0, 0, 3.6)]))[0]))     # middle of a beam: a click selects the beam, not a point
    expect("Select without a point under the mouse", "hover" not in view.renderer.actors)
    window.a_measure.trigger()
    for p in ((0, 0, 0), (6, 0, 0), (6, 0, 3.6)):
        drag(p, p)
    expect("Measure", len(view._draw_pts) == 3 and "measured" in view.renderer.actors)
    window.a_select.trigger()
    window.a_plane.trigger()
    expect("Show Bounding Plane", "plane_0" in window.views[0].renderer.actors)
    window.a_plane.trigger()
    start = view.camera_state()
    window.a_zoom_in.trigger()
    window.a_zoom_prev.trigger()
    expect("Previous Zoom", view.camera_state() == start)
    view.limits = ((-1.0, 7.0), (-1.0, 6.0), (-1.0, 4.0))
    view.zoom_all()
    shown, saved = len(view._pick_frames), view.saved_view("Part")
    window.a_show_all.trigger()
    everything = len(view._pick_frames)
    view.set_view("XY", 1)
    view.show_saved_view(saved)
    expect("Show Named View", view.view == "XZ" and view.camera_state() == saved.camera and
           len(view._pick_frames) == shown < everything)
    window.a_show_all.trigger()
    window.set_document(opened)
    return "beams, braces, reshape, circle at the caught point, measure, limits, saved view"


def check_colors(window, app) -> str:
    """Colours, line thickness, cutting plane and nudge of Options: found in the view, and gone after a reset."""
    from dataclasses import replace

    from .colors import GRAY, SCREEN
    from .colors_ui import DisplayColorsDialog, OutputColorsDialog
    from .preferences import Preferences
    from .preferences_ui import DimensionsDialog
    from .templates import frame_3d

    opened, before, view = window.doc, window.prefs, window.views[1]
    window.set_document(frame_3d(1, 6.0, 1, 5.0, 1, 3.6))
    window.set_active_view(view)
    view.set_view("XY", 1)
    view.opts.color_by = "objects"
    window.set_preferences(Preferences())

    def expect(what: str, ok: bool) -> None:
        if not ok:
            raise SmokeTestError(f"{what} does not work")

    def drawn(name: str) -> tuple:
        p = view.renderer.actors[name].prop
        return p.color.hex_rgb.upper(), p.line_width, round(p.opacity, 6)

    def pixels(image, color: tuple) -> int:
        a = np.array([[image.pixelColor(x, y).getRgb()[:3] for x in range(0, image.width(), 2)] for y in range(0, image.height(), 2)])
        return int((np.abs(a - color).max(axis=2) < 12).sum())

    start = drawn("frames_0")
    dialog = DisplayColorsDialog(window.prefs, True, window)
    expect("Set Display Colors without an input", dialog.preferences() == window.prefs)
    dialog._ask = lambda color, title: "#00C8FF"
    dialog.swatches["frames"][1].click()
    dialog.fractions["line_transparency"].setValue(0.25)
    dialog.devices.button(1).click()
    dialog.swatches["frames"][1].click()
    expect("a device of its own", dialog.sets[GRAY]["frames"] == "#00C8FF" and dialog.sets[SCREEN]["line_transparency"] == 0.25 and
           not dialog.swatches["background"][1].isEnabled())
    dims = DimensionsDialog(dialog.preferences(), None, "m", 0.001, window)
    dims.numbers["screen_line"].setValue(6)
    dims.lengths["cutting_plane"].setText("0.1")
    window.set_preferences(dims.preferences())
    expect("Set Display Colors", drawn("frames_0") == ("#00C8FF", 6.0, 0.75) and start == ("#2F5D8A", 3.0, 1.0))
    window.set_preferences(replace(Preferences(theme="dark"), colors={SCREEN: {"frames": "#101010"}}))
    expect("a chosen colour on a dark background", drawn("frames_0")[0] == "#101010" and drawn("nodes")[0] != "#33414F")

    m = window.doc.model                        # a node 5 cm above the plan: only a cutting plane of 10 cm shows its beams
    node = m.find_node(0, 0, 3.6)
    m.nodes[node].z += 0.05
    window.set_preferences(Preferences())
    few = len(view._pick_frames)
    window.set_preferences(Preferences(cutting_plane=0.1))
    expect("the cutting plane", (few, len(view._pick_frames)) == (2, 4))
    m.nodes[node].z = 3.6
    window.set_preferences(Preferences(nudge=0.5))
    window.doc.selection = {("node", node)}
    window.a_nudge_right.trigger()
    expect("Nudge", window.doc.model.nodes[node].xyz == (0.5, 0.0, 3.6))
    window.a_undo.trigger()
    expect("Undo of Nudge", window.doc.model.nodes[node].xyz == (0.0, 0.0, 3.6))
    window.doc.selection = set()

    out = OutputColorsDialog(window.prefs, window)
    expect("Set Output Colors without an input", out.preferences() == window.prefs)
    out._ask = lambda color, title: "#FF00FF"
    out.pick_step("contours", 0)
    out.limits[0].setValue(0.6)
    colors = out.preferences().colors[SCREEN]
    expect("Set Output Colors", colors["contours"][0] == "#FF00FF" and colors["ratio_limits"] == [0.6, 0.7, 0.9])
    window.set_preferences(out.preferences())
    out.reset()
    expect("the reset of the output colours", out.preferences().colors == {})
    if app.platformName() != "offscreen":
        window.set_preferences(Preferences(colors={SCREEN: {"frames": "#FF0000"}}))
        app.processEvents()
        expect("the colour on the screen", pixels(view.picture(), (255, 0, 0)) > 50)
        red = pixels(view.print_image(), (255, 0, 0))
        window.set_preferences(replace(window.prefs, print_in_color=False))
        image = view.print_image()
        gray = all(len(set(image.pixelColor(x, y).getRgb()[:3])) == 1 for x in range(0, image.width(), 9)
                   for y in range(0, image.height(), 9))
        expect("printing", red < 50 and gray)
    view.opts.color_by = "sections"
    window.set_preferences(before)
    window.set_document(opened)
    return "colours, devices, line thickness, cutting plane, nudge"


def check_table_editing(window) -> str:
    """Edit > Interactive Database Editing: a wrong cell changes nothing, a new angle is applied and undone."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from .tables_ui import EditTablesDialog

    doc = window.doc
    before = doc._state()
    dialog = EditTablesDialog(doc, window)
    dialog.combo.setCurrentText("Frames")
    cell = dialog.model.index(0, 4)
    dialog.model.setData(cell, "wrong")
    if dialog.apply() or doc._state() != before or dialog.list.count() != 1:
        raise SmokeTestError("a table with a wrong cell was not refused")
    dialog.model.setData(cell, "12")
    QTimer.singleShot(0, lambda: QApplication.activeModalWidget().accept())         # the list of the changes
    if not dialog.apply() or doc.model.frames[dialog.model.rows[0][0]].angle != 12.0:
        raise SmokeTestError("the table was not applied")
    dialog.reject()
    window.a_undo.trigger()
    if doc._state() != before:
        raise SmokeTestError("Undo did not take the table back")
    return "refused, applied, undone"


def check_help_and_properties(window, app) -> str:
    """F1 in a dialog opens its chapter, and typing in the property window changes the model."""
    from PySide6.QtCore import QEvent, Qt, QTimer
    from PySide6.QtGui import QKeyEvent

    doc, chapter = window.doc, []

    def press_f1() -> None:
        dialog = app.activeModalWidget()
        app.sendEvent(dialog, QKeyEvent(QEvent.KeyPress, Qt.Key_F1, Qt.NoModifier))
        guide = window.form_help.dialog_guide
        chapter.append(guide.page.textCursor().block().text() if guide is not None and guide.isVisible() else "")
        dialog.reject()

    QTimer.singleShot(0, press_f1)
    window.a_cases.trigger()
    if chapter != ["7. Loads"]:
        raise SmokeTestError(f"F1 in Define Load Cases opened the chapter {chapter}")
    name, shown, selected = next(iter(doc.model.frames)), window.a_props.isChecked(), set(doc.selection)
    doc.selection = {("frame", name)}
    if not shown:
        window.a_props.trigger()
    before = doc._state()
    field = window.properties_dock.panel.fields["frame", "angle"]
    field.setText("15")
    field.setModified(True)
    field.editingFinished.emit()
    if doc.model.frames[name].angle != 15.0:
        raise SmokeTestError("the property window did not change the angle")
    window.a_undo.trigger()
    if doc._state() != before:
        raise SmokeTestError("Undo did not take the change of the property window back")
    doc.selection = selected
    doc.notify("selection")
    if not shown:
        window.a_props.trigger()
    return "F1 opens the chapter, angle changed, undone"


def check_ribbon(window, app) -> str:
    """Every command of the menus is in the Ribbon, the File menu or the title bar, and the reverse; the buttons run their
    commands; the parts of the window can be hidden, and the shortcuts work without them."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QToolButton

    from . import ribbon_layout as RL
    from .ribbon import action_of
    from .titlebar import PARTS

    def commands(menu):
        for a in menu.actions():
            if a.menu() is window.recent_menu or a.isSeparator():
                continue
            yield from commands(a.menu()) if a.menu() else [a]

    placed = {id(action_of(window, k)) for k in RL.commands()}
    of_menus = [a for top in window.menu_bar.actions() for a in commands(top.menu())]
    missing = [a.text() for a in of_menus if id(a) not in placed]
    if missing:
        raise SmokeTestError(f"commands of the menus that are not in the Ribbon: {', '.join(missing)}")
    in_menus = {id(a) for a in of_menus}
    missing = [k for k in RL.commands() if id(action_of(window, k)) not in in_menus]
    if missing:
        raise SmokeTestError(f"commands of the Ribbon that are not in the menus: {', '.join(missing)}")
    ribbon, buttons = window.ribbon, [b for p in window.ribbon.pages for g in p.groups for b in g.buttons]
    without = [b.text() for b in buttons if b.icon().isNull()]
    if without:
        raise SmokeTestError(f"buttons of the Ribbon without an icon: {', '.join(without)}")
    show_grid = lambda: window.active_view.opts.grid
    button = next(b for b in buttons if b.actions_ == [window.a_show_grid])
    before = show_grid()
    button.click()
    if show_grid() == before or button.isChecked() != window.a_show_grid.isChecked() or button.isChecked() != show_grid():
        raise SmokeTestError("the button Grid of the Ribbon does not show or hide the grid")
    for key, _ in PARTS:
        window.show_part(key, False)
    if any(window.parts_shown().values()) or window.title_bar.visible_buttons() or not ribbon.body.isHidden():
        raise SmokeTestError(f"the parts of the window could not be hidden: {window.parts_shown()}")
    window.activateWindow()
    app.processEvents()
    QTest.keyClick(window, Qt.Key_D, Qt.ControlModifier)        # Show Grid, on a tab that does not show
    if show_grid() != before:
        raise SmokeTestError("a shortcut does not work while the menu bar and the Ribbon are hidden")
    ribbon.open_tab(len(RL.TABS) - 1)
    app.processEvents()
    if ribbon.popup is None or not ribbon.pages[-1].isVisible():     # on a small screen the button itself is in a menu
        raise SmokeTestError("a tab of the collapsed Ribbon does not open")
    button.click()
    button.click()
    app.processEvents()
    if ribbon.popup is not None or not ribbon.body.isHidden():
        raise SmokeTestError("the collapsed Ribbon does not close after a command")
    for key, _ in PARTS:
        window.show_part(key, True)
    window.show_button("a_run", False)
    hidden = "a_run" not in window.title_bar.visible_buttons()
    window.show_button("a_run", True)
    if not hidden or not all(window.parts_shown().values()) or not isinstance(window.title_bar.fixed[0], QToolButton):
        raise SmokeTestError("the parts or buttons of the window do not come back")
    return f"{len(of_menus)} commands of the menus, {len(buttons)} buttons"


def check_title_bar(window, app) -> str:
    """On Windows: what Windows finds under the mouse in the title bar, and the buttons Maximise and Restore."""
    bar = window.title_bar
    if not bar.in_title_bar:
        return "of the system"
    import ctypes
    import ctypes.wintypes

    from PySide6.QtCore import QPoint

    from .window_frame import CAPTION, CLIENT, TOP

    def hit(widget, x, y) -> int:
        at, scale = widget.mapTo(window, QPoint(x, y)), window.devicePixelRatioF()
        corner = ctypes.wintypes.POINT(0, 0)
        ctypes.windll.user32.ClientToScreen(ctypes.c_void_p(int(window.winId())), ctypes.byref(corner))
        x, y = corner.x + round(at.x() * scale), corner.y + round(at.y() * scale)
        return ctypes.windll.user32.SendMessageW(ctypes.c_void_p(int(window.winId())), 0x84, None,
                                                 ctypes.c_void_p((y & 0xFFFF) << 16 | x & 0xFFFF))

    middle = bar.height() // 2
    found = [hit(bar.fixed[0], 14, 14), hit(bar.arrow, 12, 14), *(hit(b, 23, middle) for b in bar.caption),
             hit(bar.title, bar.title.width() // 2, middle), hit(bar.title, bar.title.width() // 2, 1 - bar.title.y())]
    if found != [CLIENT] * 5 + [CAPTION, TOP]:
        raise SmokeTestError(f"title bar: Windows finds {found} under the buttons, the title and the upper edge")
    for maximised in (True, False):
        bar.caption[1].click()
        app.processEvents()
        if window.isMaximized() != maximised:
            raise SmokeTestError("title bar: the button Maximise does not work")
        if maximised:
            area, top = window.screen().availableGeometry(), window.mapToGlobal(QPoint(0, 0))
            if abs(top.y() - area.y()) > 1 or abs(window.width() - area.width()) > 2 or window.height() > area.height() + 1:
                raise SmokeTestError(f"the maximised window is at {top}, {window.size()}; the screen has {area}")
    return "of RafiStruct"


def run(path: str) -> list:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .main_window import MainWindow

    def stop(box, *args):
        # nobody can answer a message box here; its text is the reason of the failure
        text = args[-1] if args and isinstance(args[-1], str) else \
            box.text() if isinstance(box, QMessageBox) else str([a for a in args if isinstance(a, str)])
        raise SmokeTestError(f"message box: {text}")

    for name in ("critical", "warning", "information", "question"):
        setattr(QMessageBox, name, staticmethod(lambda *a: stop(None, *a[1:3])))
    QMessageBox.exec = stop

    app = QApplication.instance() or QApplication(["rafistruct"])
    window = MainWindow()
    window.settings = QSettings(os.path.join(tempfile.gettempdir(), "rafistruct-smoke-test.ini"), QSettings.IniFormat)
    window.show()
    app.processEvents()
    start = check_start(window, path)
    window.run_analysis()
    analysis = window.doc.analysis
    if analysis is None:
        raise SmokeTestError("the analysis has no results")
    lines = check_equilibrium(analysis)
    case = next(iter(window.doc.model.load_cases))
    shown = ["model", "loads", "deformed", "forces", "reactions"]
    if window.doc.model.shells:
        shown.append("shell")
    for display in shown:
        for view in window.views:
            view.display, view.disp_case = display, case
            view.rebuild()
            if view.draw_error is not None:
                raise SmokeTestError(f"view '{display}' could not be drawn: {view.draw_error}")
        app.processEvents()
    check_result_dialogs(window, case)
    for name in window.doc.model.load_cases:
        check_loads_dialog(window, name)
    # the "offscreen" platform of Qt has no OpenGL to read a picture from
    picture = "not checked, no OpenGL" if app.platformName() == "offscreen" else check_picture(window.active_view)
    printed = check_printing(window, app.platformName() != "offscreen")
    report = check_report(window)
    ribbon = check_ribbon(window, app)
    title_bar = check_title_bar(window, app)
    claude = check_claude_button(window)
    proposal = check_proposal(window)
    # without OpenGL nothing is projected on the screen, so the mouse has no place to click
    tools = "not checked, no OpenGL" if app.platformName() == "offscreen" else check_draw_and_view(window, app)
    colors = check_colors(window, app)
    tables = check_table_editing(window)
    helped = check_help_and_properties(window, app)
    window.doc.dirty = False
    window.close()
    return lines + [f"start: {start}", f"printed: {printed}", f"report: {report}", f"views drawn: {', '.join(shown)}", f"picture: {picture}", f"Ribbon: {ribbon}", f"title bar: {title_bar}",
                    f"connection with Claude Desktop: {claude}", f"proposal of Claude: {proposal}",
                    f"drawing and viewing: {tools}", f"colours and dimensions: {colors}", f"editing in tables: {tables}",
                    f"help and property window: {helped}"]


def main(argv) -> int:
    k = argv.index("--smoke-test")
    if len(argv) != k + 2:
        print("Usage: rafistruct-gui --smoke-test <model file>", file=sys.stderr)
        return 2
    try:
        for line in run(argv[k + 1]):
            print(line)
    except SmokeTestError as exc:
        print(f"SMOKE TEST FAILED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        traceback.print_exc()
        print(f"SMOKE TEST FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print("smoke test passed")
    return 0
