"""What the view windows show: display options, and the field of the status bar that selects by name."""
from __future__ import annotations

import math
from typing import Callable, Optional

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QListWidget, QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from .. import APP_NAME
from .design_data import unit_labels
from .dialogs import OptionalEdit, buttons, hint_label, warn
from .display import DisplayOptions
from .named_views import NO_LIMITS, Limits, check_limits, put


class NameSelector(QWidget):
    """Status bar: type of object and names to add to the selection. Enter selects, Ctrl+Enter also zooms to them.
    ``select(kind, text, zoom)`` does the work."""

    KINDS = (("Node", "node"), ("Frame", "frame"), ("Shell", "shell"), ("Link", "link"))

    def __init__(self, select: Callable[[str, str, bool], None], parent=None):
        super().__init__(parent)
        self._select = select
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.addWidget(QLabel("Select"))
        self.kind = QComboBox()
        for text, key in self.KINDS:
            self.kind.addItem(text, key)
        self.kind.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.names = QLineEdit()
        self.names.setPlaceholderText("12, 15-20, B*")
        self.names.setClearButtonEnabled(True)
        self.names.setFixedWidth(150)
        self.names.setToolTip("Names to add to the selection: 12, 15-20, B*. Enter selects, Ctrl+Enter also zooms to them.")
        self.names.textEdited.connect(lambda _: self.set_missing(False))
        self.names.installEventFilter(self)
        lay.addWidget(self.kind)
        lay.addWidget(self.names)

    def eventFilter(self, widget, ev):
        if ev.type() == QEvent.KeyPress and ev.key() in (Qt.Key_Return, Qt.Key_Enter):
            if self.names.text().strip():
                self._select(self.kind.currentData(), self.names.text(), bool(ev.modifiers() & Qt.ControlModifier))
                self.names.selectAll()
            return True
        return super().eventFilter(widget, ev)

    def set_missing(self, missing: bool) -> None:
        """Red text while a typed name is not in the model."""
        self.names.setStyleSheet("color: #C0392B" if missing else "")


class DisplayOptionsDialog(QDialog):
    """View > Set Display Options: object options per object type and
    general options (colours, Standard / Extrude view, shrink, fill, edges). ``apply(dialog)`` shows the options in the view
    while the dialog stays open."""

    OBJECTS = (("Joints", (("joint_labels", "Labels"), ("joint_restraints", "Restraints"),
                           ("joint_springs", "Springs"),
                           ("joint_diaphragms", "Joint Constraints"), ("joint_invisible", "Invisible"))),
               ("Frames", (("frame_labels", "Labels"), ("frame_sections", "Sections"),
                           ("frame_local_axes", "Local Axes"), ("frame_releases", "Releases"),
                           ("frame_end_offsets", "End Offsets"), ("frame_modifiers", "Modifiers"),
                           ("frame_limits", "T/C Limits"), ("frame_springs", "Line Springs"),
                           ("frames_visible", "Show"))),
               ("Areas", (("shell_labels", "Labels"), ("shell_sections", "Sections"),
                          ("shell_local_axes", "Local Axes"), ("shell_modifiers", "Modifiers"),
                          ("shell_springs", "Area Springs"),
                          ("shells_visible", "Show"))),
               ("Links", (("link_labels", "Labels"), ("link_sections", "Properties"),
                          ("links_visible", "Show"))))
    COLORS = (("objects", "Objects"), ("sections", "Sections"), ("materials", "Materials"),
              ("groups", "Selected Groups"), ("white", "White Background, Black Objects"))

    def __init__(self, opts, apply, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Display Options for Active Window")
        lay = QVBoxLayout(self)
        grid = QGridLayout()
        self.boxes = {}
        for c, (title, items) in enumerate(self.OBJECTS):
            grid.addWidget(QLabel(f"<b>{title}</b>"), 0, c)
            for r, (key, label) in enumerate(items):
                cb = QCheckBox(label)
                cb.setChecked(bool(getattr(opts, key)))
                grid.addWidget(cb, r + 1, c)
                self.boxes[key] = cb
        lay.addLayout(grid)
        fl = QFormLayout()
        self.color = QComboBox()
        for key, label in self.COLORS:
            self.color.addItem(label, key)
        self.color.setCurrentIndex([k for k, _ in self.COLORS].index(opts.color_by))
        fl.addRow("View by Colors of", self.color)
        self.view_type = QComboBox()
        self.view_type.addItem("Standard", "standard")
        self.view_type.addItem("Extrude", "extrude")
        self.view_type.setCurrentIndex(0 if opts.view_type == "standard" else 1)
        fl.addRow("View Type", self.view_type)
        lay.addLayout(fl)
        for key, label in (("grid", "Show Grid"), ("shrink", "Shrink Objects"), ("fill", "Fill Objects"),
                           ("edges", "Show Edges")):
            cb = QCheckBox(label)
            cb.setChecked(bool(getattr(opts, key)))
            lay.addWidget(cb)
            self.boxes[key] = cb
        self.apply_all = QCheckBox("Apply to All Windows")
        lay.addWidget(self.apply_all)
        box = buttons(self)
        box.addButton(QDialogButtonBox.Apply).clicked.connect(lambda: apply(self))
        lay.addWidget(box)

    def options(self):
        d = {k: cb.isChecked() for k, cb in self.boxes.items()}
        d["color_by"] = self.color.currentData()
        d["view_type"] = self.view_type.currentData()
        return DisplayOptions.from_dict(d)


class LimitsDialog(QDialog):
    """View > Set Limits: only what lies inside a box is shown."""

    def __init__(self, doc, limits: Optional[Limits], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Limits")
        self.doc = doc
        lay = QVBoxLayout(self)
        grid = QGridLayout()
        lay.addLayout(grid)
        grid.addWidget(QLabel("Lowest"), 0, 1)
        grid.addWidget(QLabel("Highest"), 0, 2)
        unit = unit_labels(doc.model)["length"]
        self.edits = []
        for r, (axis, pair) in enumerate(zip("XYZ", limits or NO_LIMITS), 1):
            grid.addWidget(QLabel(f"{axis} ({unit})"), r, 0)
            row = [OptionalEdit(v if math.isfinite(v) else None, "no limit") for v in pair]
            for c, w in enumerate(row, 1):
                grid.addWidget(w, r, c)
            self.edits.append(row)
        row = QHBoxLayout()
        lay.addLayout(row)
        self.bt_selection, self.bt_clear = QPushButton("From the Selection"), QPushButton("No Limits")
        self.bt_selection.setEnabled(bool(doc.selection))
        self.bt_selection.clicked.connect(self._from_selection)
        self.bt_clear.clicked.connect(lambda: [w.setValue(None) for r in self.edits for w in r])
        row.addWidget(self.bt_selection)
        row.addWidget(self.bt_clear)
        self.apply_all = QCheckBox("Apply to All Windows")
        lay.addWidget(self.apply_all)
        lay.addWidget(hint_label("Objects with a node outside the limits are not shown and cannot be selected in the window. The "
                                 "model and its results do not change."))
        lay.addWidget(buttons(self))

    def _from_selection(self) -> None:
        P = self.doc.points_of(self.doc.selection)
        for row, lo, hi in zip(self.edits, P.min(0), P.max(0)):
            row[0].setValue(float(lo))
            row[1].setValue(float(hi))

    def value(self) -> Optional[Limits]:
        return check_limits([[d if w.value() is None else w.value() for w, d in zip(row, (-math.inf, math.inf))]
                             for row in self.edits])

    def accept(self) -> None:
        try:
            self.value()
        except ValueError as exc:
            return warn(self, f"{exc}.")
        super().accept()


class NamedViewsDialog(QDialog):
    """View > Show Named View: the views saved in the model file."""

    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle("Show Named View")
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        lay.addWidget(self.list)
        row = QHBoxLayout()
        lay.addLayout(row)
        self.bt_show, self.bt_delete = QPushButton("Show"), QPushButton("Delete")
        self.bt_show.clicked.connect(self.show_view)
        self.bt_delete.clicked.connect(self.delete)
        self.list.itemDoubleClicked.connect(lambda _: self.show_view())
        self.list.currentRowChanged.connect(self._row_changed)
        row.addWidget(self.bt_show)
        row.addWidget(self.bt_delete)
        row = QHBoxLayout()
        lay.addLayout(row)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Name for the view of the active window")
        self.bt_save = QPushButton("Save View")
        self.bt_save.clicked.connect(self.save)
        row.addWidget(self.name, 1)
        row.addWidget(self.bt_save)
        lay.addWidget(hint_label("A named view keeps the direction, zoom, plane, limits and display options of a window. It is "
                                 "stored in the model file. Results and objects hidden by Remove Selection from View are not "
                                 "part of it."))
        box = QDialogButtonBox(QDialogButtonBox.Close)
        box.rejected.connect(self.reject)
        lay.addWidget(box)
        for b in (self.bt_show, self.bt_delete, box.button(QDialogButtonBox.Close)):
            b.setAutoDefault(False)
        self.bt_save.setDefault(True)
        self.fill()

    def fill(self, current: int = 0) -> None:
        views = self.main.doc.views
        self.list.clear()
        self.list.addItems([v.name for v in views])
        self.list.setCurrentRow(min(current, len(views) - 1))
        self._row_changed(self.list.currentRow())

    def _row_changed(self, k: int) -> None:
        self.bt_show.setEnabled(k >= 0)
        self.bt_delete.setEnabled(k >= 0)

    def show_view(self) -> None:
        try:
            self.main.active_view.show_saved_view(self.main.doc.views[self.list.currentRow()])
        except ValueError as exc:
            return warn(self, f"{exc}.")
        self.main._sync_label_actions()
        self.accept()

    def save(self) -> None:
        name, views = self.name.text().strip(), self.main.doc.views
        if not name:
            return warn(self, "Type a name for the view.")
        if any(v.name == name for v in views) and \
                QMessageBox.question(self, APP_NAME, f"Replace the saved view '{name}'?") != QMessageBox.Yes:
            return
        put(views, self.main.active_view.saved_view(name))
        self.main.views_changed()
        self.name.clear()
        self.fill([v.name for v in views].index(name))

    def delete(self) -> None:
        k = self.list.currentRow()
        del self.main.doc.views[k]
        self.main.views_changed()
        self.fill(k)
