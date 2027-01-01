"""Dialogs of drawing: File > Import > DXF Drawing, Edit > Add to Model From Template; options of quick drawing."""
from __future__ import annotations

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QLabel, QSpinBox, QStackedWidget, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ..dxf import Drawing, layer_names
from . import templates as T
from .design_data import unit_labels
from .dialogs import SciEdit, buttons, hint_label, warn
from .document import Document
from .drawing import METRES, PLANES, ImportReport, add_drawing
from .drawing_tools import BRACES, DIRECTIONS, Added, add_template

LEAVE = "(leave out)"


class ImportDrawingDialog(QDialog):
    def __init__(self, doc: Document, drawing: Drawing, parent=None):
        super().__init__(parent)
        self.doc, self.drawing = doc, drawing
        self.setWindowTitle("Import DXF Drawing")
        self.resize(640, 460)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.unit = QComboBox()
        self.unit.addItems(list(METRES))
        self.unit.setCurrentText(drawing.unit or "mm")
        fl.addRow("Unit of the drawing", self.unit)
        self.said = QLabel(f"The drawing says {drawing.unit}." if drawing.unit else
                           "The drawing does not say its unit: check the size below.")
        fl.addRow("", self.said)
        self.size_label = QLabel()
        fl.addRow("Size", self.size_label)
        self.plane = QComboBox()
        self.plane.addItems(list(PLANES))
        fl.addRow("Plane", self.plane)
        self.origin = QCheckBox("Move the lowest corner of the drawing to the origin")
        fl.addRow("", self.origin)
        layers = drawing.layers()
        t = self.table = QTableWidget(len(layers), 5)
        t.setHorizontalHeaderLabels(["Layer", "Lines", "Frame section", "3D faces", "Shell section"])
        t.verticalHeader().hide()
        self.choice = {}
        m = doc.model
        for r, (layer, (n, f)) in enumerate(layers.items()):
            for c, text in ((0, layer), (1, str(n)), (3, str(f))):
                t.setItem(r, c, QTableWidgetItem(text))
            for c, count, sections in ((2, n, m.frame_sections()), (4, f, m.shell_sections)):
                if count:
                    w = QComboBox()
                    w.addItems([LEAVE, *sections])
                    # a layer named after a section, as our own export does; else the first section
                    same = [s for s, name in layer_names(sections).items() if name == layer.upper() or
                            f"{name}_SHELL" == layer.upper()]
                    w.setCurrentText(same[0] if same else next(iter(sections), LEAVE))
                    t.setCellWidget(r, c, w)
                    self.choice[(layer, c)] = w
        t.resizeColumnsToContents()
        lay.addWidget(t, 1)
        n = sum(drawing.skipped.values())
        what = ", ".join(sorted({w for w, _ in drawing.skipped}))
        lay.addWidget(hint_label((f"Not read: {n} objects ({what}). " if n else "") +
                                 "The drawing is added to the open model. Lines become frames, 3D faces become shells. "
                                 "Points closer than the merge tolerance become one node."))
        lay.addWidget(buttons(self, "Import"))
        self.unit.currentTextChanged.connect(self._show_size)
        self._show_size()

    def _show_size(self, *_) -> None:
        P = [p for x in self.drawing.lines for p in x[1:]] + [p for _, f in self.drawing.faces for p in f]
        k = METRES[self.unit.currentText()]
        size = [k * (max(p[a] for p in P) - min(p[a] for p in P)) for a in range(3)]
        self.size_label.setText(" x ".join(f"{s:.4g}" for s in size) + " m")

    def add(self) -> ImportReport:
        def of(column):
            return {layer: (None if w.currentText() == LEAVE else w.currentText())
                    for (layer, c), w in self.choice.items() if c == column}
        return add_drawing(self.doc, self.drawing, self.unit.currentText(), of(2), of(4), self.plane.currentText(),
                           self.origin.isChecked())


class QuickDrawBox(QWidget):
    """Drawing properties of Quick Draw Secondary Beams and Quick Draw Braces."""

    def __init__(self, parent=None):
        super().__init__(parent)
        fl = self.form = QFormLayout(self)
        fl.setContentsMargins(0, 0, 0, 0)
        self.by = QComboBox()
        self.by.addItems(["Number of beams", "Largest spacing"])
        self.number = QSpinBox(minimum=1, maximum=100, value=2)
        self.spacing = SciEdit(0.0)
        self.direction = QComboBox()
        for text, key in DIRECTIONS:
            self.direction.addItem(text, key)
        self.kind = QComboBox()
        for text, key in BRACES:
            self.kind.addItem(text, key)
        self.kind.setToolTip("X: the two braces cross without being connected. V: they meet at the middle of the lower edge, "
                             "inverted V at the middle of the upper edge.")
        self.pinned = QCheckBox("Pinned at both ends (M2, M3)")
        self.pinned.setChecked(True)
        fl.addRow("Beams per cell by", self.by)
        fl.addRow("Number", self.number)
        fl.addRow("Largest spacing", self.spacing)
        fl.addRow("Beams parallel to", self.direction)
        fl.addRow("Brace type", self.kind)
        fl.addRow(self.pinned)
        self.by.currentIndexChanged.connect(lambda _: self.set_mode("quick_beam"))
        self.set_mode("")

    def set_mode(self, mode: str) -> None:
        beams = mode == "quick_beam"
        for w, on in ((self.by, beams), (self.number, beams and self.by.currentIndex() == 0),
                      (self.spacing, beams and self.by.currentIndex() == 1), (self.direction, beams),
                      (self.kind, mode == "quick_brace")):
            self.form.setRowVisible(w, on)
        self.setVisible(mode in ("quick_beam", "quick_brace"))

    def beam_values(self):
        """(direction, number, spacing) for drawing_tools.secondary_beams."""
        by_number = self.by.currentIndex() == 0
        return self.direction.currentData(), self.number.value() if by_number else 0, 0.0 if by_number else self.spacing.value()


class AddTemplateDialog(QDialog):
    """Edit > Add to Model From Template. Lengths are in the unit of the model, sections are those of the model."""

    ROLE_TEXT = {"column": "Columns", "beam": "Beams", "chord": "Truss chords", "web": "Truss web", "slab": "Slabs"}

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Add to Model From Template")
        m, unit = doc.model, unit_labels(doc.model)["length"]
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.kind = QComboBox()
        fl.addRow("Template", self.kind)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack)
        per_metre = 1.0 / METRES[m.units.split("-")[1]] if m.units else 1.0

        def count(value, highest=50):
            return QSpinBox(minimum=1, maximum=highest, value=value)

        def length(metres):
            return SciEdit(float(f"{metres * per_metre:.6g}"))

        self.truss = QComboBox()
        self.truss.addItems(T.TRUSS_KINDS)
        self.slabs = QCheckBox("With slabs (shells)")
        # name, function that makes the template, fields in the order of its arguments, roles
        self.pages = (
            ("3D space frame", T.frame_3d_template, (
                ("Number of bays along X", count(3)), (f"Bay X ({unit})", length(6.0)), ("Number of bays along Y", count(2)),
                (f"Bay Y ({unit})", length(5.0)), ("Number of storeys", count(3, 100)), (f"Storey height ({unit})", length(3.6)),
                ("", self.slabs), ("Divide each slab panel into n x n", count(4, 20))), ("column", "beam", "slab")),
            ("2D plane frame", T.frame_2d_template, (
                ("Number of bays", count(3)), (f"Bay width ({unit})", length(6.0)), ("Number of storeys", count(3, 100)),
                (f"Storey height ({unit})", length(3.6))), ("column", "beam")),
            ("Continuous beam", T.continuous_beam_template, (
                ("Number of spans", count(3)), (f"Span length ({unit})", length(6.0))), ("beam",)),
            ("2D truss", T.truss_template, (
                ("Truss", self.truss), ("Number of panels", count(6, 100)), (f"Panel length ({unit})", length(2.0)),
                (f"Height ({unit})", length(2.0))), ("chord", "web")))
        for name, _, fields, _ in self.pages:
            self.kind.addItem(name)
            w = QWidget()
            form = QFormLayout(w)
            for label, widget in fields:
                form.addRow(label, widget)
            self.stack.addWidget(w)
        self.form = QFormLayout()
        lay.addLayout(self.form)
        self.sections = {}
        for role, text in self.ROLE_TEXT.items():
            w = self.sections[role] = QComboBox()
            w.addItems(list(m.shell_sections) if role == "slab" else m.frame_sections())
            usual = T.NEW_SECTIONS[role]
            if w.findText(usual) >= 0:
                w.setCurrentText(usual)
            self.form.addRow(text, w)
        self.at = [SciEdit(0.0) for _ in range(3)]
        for ax, w in zip("XYZ", self.at):
            self.form.addRow(f"Origin {ax} ({unit})", w)
        self.angle = SciEdit(0.0)
        self.form.addRow("Turned about Z (degrees)", self.angle)
        self.supports = QCheckBox("Supports at its base")
        self.supports.setToolTip("Not where the base meets a node or a frame of the model")
        self.grid = QCheckBox("Grid lines through it")
        self.grid.setToolTip("Only when it is parallel to X and Y")
        for w in (self.supports, self.grid):
            w.setChecked(True)
            self.form.addRow("", w)
        lay.addWidget(hint_label("The template is added to the open model and connected where nodes meet. Plane frames, beams and "
                                 "trusses stand in the XZ plane before they are turned. In a 3D model they need members that "
                                 "hold them sideways."))
        box = buttons(self, "Add")
        lay.addWidget(box)
        self.kind.currentIndexChanged.connect(self._kind_changed)
        self.slabs.toggled.connect(lambda _: self._kind_changed(self.kind.currentIndex()))
        self._kind_changed(0)

    def _kind_changed(self, k: int) -> None:
        self.stack.setCurrentIndex(k)
        for role, w in self.sections.items():
            self.form.setRowVisible(w, role in self.pages[k][3] and (role != "slab" or self.slabs.isChecked()))

    def template(self) -> T.Template:
        values = []
        _, make, fields, _ = self.pages[self.kind.currentIndex()]
        for label, w in fields:
            v = w.currentText() if isinstance(w, QComboBox) else w.isChecked() if isinstance(w, QCheckBox) else w.value()
            if isinstance(w, SciEdit) and not v > 0.0:
                raise ValueError(f"{label} must be greater than 0")
            values.append(v)
        return make(*values)

    def accept(self) -> None:
        try:
            self.template(), [w.value() for w in (*self.at, self.angle)]
        except ValueError as exc:
            return warn(self, f"{exc}.")
        super().accept()

    def add(self) -> Added:
        """Call inside Document.edit."""
        return add_template(self.doc, self.template(), {r: w.currentText() for r, w in self.sections.items()},
                            [w.value() for w in self.at], self.angle.value(), self.supports.isChecked(), self.grid.isChecked())
