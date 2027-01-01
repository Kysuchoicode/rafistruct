"""Commands of the main window for quick drawing, templates, reshaping and views (ROADMAP 16.2)."""
from __future__ import annotations

from typing import List, Tuple

from PySide6.QtWidgets import QDialog, QMessageBox

from .. import APP_NAME as APP
from . import drawing_tools as DT
from . import transform as TR
from .drawing_ui import AddTemplateDialog
from .view_ui import LimitsDialog, NamedViewsDialog


class DrawViewCommands:
    """Part of MainWindow."""

    # --- drawing ---------------------------------------------------------------------------------------------------
    def draw_in_cells(self, cells) -> None:
        """Quick Draw Secondary Beams or Braces in grid cells."""
        sec, box, beams = self.cb_frame_sec.currentText(), self.quick_box, self.mode == "quick_beam"
        if not sec:
            QMessageBox.information(self, APP, "No frame sections defined yet")
            return
        if beams:
            try:
                lines = [x for c in cells for x in DT.secondary_beams(c, *box.beam_values())]
            except ValueError as exc:
                QMessageBox.warning(self, APP, f"{exc}.")
                return
            if not lines:
                self.statusBar().showMessage("The cell is not wider than the spacing: no secondary beam is needed", 8000)
                return
        else:
            lines = [x for c in cells for x in DT.braces(c, box.kind.currentData())]

        def change():
            drawn = DT.draw_members(self.doc, lines, sec, box.pinned.isChecked())
            return drawn.text("secondary beams" if beams else "braces")
        self._change("Draw secondary beams" if beams else "Draw braces", change)

    def reshape_node(self, name: str, to) -> None:
        """Reshape: the mouse has dropped a node at another point."""
        m = self.doc.model
        if max(abs(a - b) for a, b in zip(m.nodes[name].xyz, to)) > self.doc.tolerance:
            self._change("Reshape", lambda: TR.move_nodes(self.doc, {name: tuple(map(float, to))}).text().rstrip("."))

    def add_template(self) -> None:
        d = AddTemplateDialog(self.doc, self)
        if d.exec() == QDialog.Accepted:
            planes = [v.level_value() for v in self.views]
            if self._change("Add template", lambda: d.add().text()):
                for v, plane in zip(self.views, planes):
                    v.stay_at(plane)

    # --- views -----------------------------------------------------------------------------------------------------
    def previous_zoom(self) -> None:
        if not self.active_view.previous_zoom():
            self.statusBar().showMessage("There is no previous zoom in this window", 5000)

    def set_limits(self) -> None:
        d = LimitsDialog(self.doc, self.active_view.limits, self)
        if d.exec() == QDialog.Accepted:
            for v in self.views if d.apply_all.isChecked() else [self.active_view]:
                v.limits = d.value()
                v.zoom_all()

    def named_views(self) -> None:
        NamedViewsDialog(self).exec()

    def views_changed(self) -> None:
        """The list of saved views has changed: the file must be saved, but model and results stay."""
        self.doc.dirty = True
        if self.autosave is not None:
            self.autosave.changed()
        self._update_title()

    def shown_planes(self) -> List[Tuple[int, float]]:
        """Show Bounding Plane: (axis, coordinate) of the plan and elevation windows that are open."""
        if not self.a_plane.isChecked():
            return []
        return [(v._axis(), v.level_value()) for f, v in zip(self.frames, self.views)
                if v.view != "3D" and v.doc is not None and not f.isHidden()]

    def update_planes(self) -> None:
        for v in self.views:
            if v.view == "3D" and v.doc is not None:
                v.update_planes()
