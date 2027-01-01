"""Define / Assign / Display dialogs."""
from __future__ import annotations

import dataclasses
import math
import warnings
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QDoubleSpinBox, QFormLayout, QGridLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                               QRadioButton, QSpinBox, QStackedWidget, QTableWidget,
                               QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from ..design import DesignUnits, member_html
from ..design.concrete_grades import CONCRETE_CLASSES, REBAR_GRADES, class_values
from ..design.steel_grades import STEEL_GRADES, grade_values
from ..dynamics import mass_per_volume
from ..model import DOF_NAMES, FIXED, FREE, LINK_DOF_NAMES, PINNED, SHELL_MODIFIER_NAMES, ActionASCE7, ActionEN1990, LinkProperty, LoadAction, Material, RebarLayout, Section
from ..nonprismatic import VARIATIONS, NonprismaticSection, Segment
from .. import APP_NAME, combinations_asce7 as ASCE7, combinations_en1990 as EN1990, combinations_tcvn2737 as TCVN2737, nonprismatic, sections as section_library, shapes
from . import design_data as DD
from . import design_results
from . import units as GU
from . import transform as TR
from .templates import TRUSS_KINDS
from .preferences import diagram_sign
from .document import Document, Grid, natsorted
from .selecting import choices, find
from .results import FRAME_COMPONENTS, MODIFIER_NAMES, SHELL_COMPONENTS, frame_diagram

DIRECTIONS_FRAME = ["Gravity", "X", "Y", "Z", "1", "2", "3"]
DIRECTIONS_SHELL = ["Gravity", "3", "X", "Y", "Z", "1", "2"]
COMP_NAMES = {
    "P": "P - Axial force", "V2": "V2 - Shear (1-2 plane)", "V3": "V3 - Shear (1-3 plane)",
    "T": "T - Torsion", "M2": "M2 - Moment (1-3 plane)", "M3": "M3 - Moment (1-2 plane)",
}


def num(value=0.0, lo=-1e12, hi=1e12, decimals=4, step=1.0) -> QDoubleSpinBox:
    w = QDoubleSpinBox()
    w.setRange(lo, hi)
    w.setDecimals(decimals)
    w.setSingleStep(step)
    w.setValue(value)
    w.setMinimumWidth(110)
    w.setKeyboardTracking(False)
    return w


class SciEdit(QLineEdit):
    """Number field for very large / very small values (E, I, ...)."""

    def __init__(self, value: float = 0.0):
        super().__init__(DD.number_text(value))
        self.original = value
        self.setMinimumWidth(110)

    def value(self) -> float:
        return DD.parse_number(self.text(), self.original)

    def setValue(self, v: float) -> None:
        self.original = v
        self.setText(DD.number_text(v))


class OptionalEdit(SciEdit):
    """Number field that may be empty (None = not given)."""

    def __init__(self, value: Optional[float] = None, placeholder: str = "not given"):
        super().__init__(value)
        self.setPlaceholderText(placeholder)

    def value(self) -> Optional[float]:
        return DD.parse_optional(self.text(), self.original)


def buttons(dlg: QDialog, ok_text="OK") -> QDialogButtonBox:
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(ok_text)
    bb.button(QDialogButtonBox.Cancel).setText("Cancel")
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    return bb


def hint_label(text: str) -> QLabel:
    w = QLabel(text)
    w.setWordWrap(True)
    w.setStyleSheet("color:#607080")
    return w


def warn(parent, text: str) -> None:
    QMessageBox.warning(parent, APP_NAME, text)


def case_combo(names: Sequence[str], current: Optional[str] = None) -> QComboBox:
    c = QComboBox()
    c.addItems(list(names))
    if current in names:
        c.setCurrentText(current)
    return c


# ---------------------------------------------------------------------------
# New model
# ---------------------------------------------------------------------------
class NewModelDialog(QDialog):
    """Template, dimensions and units. The templates are made in kN and m and then converted."""

    def __init__(self, units=GU.DEFAULT, parent=None):
        super().__init__(parent)
        self.lengths = []
        self.setWindowTitle("New Model")
        lay = QHBoxLayout(self)
        self.list = QListWidget()
        for t in ("Blank grid", "Continuous beam", "2D plane frame", "3D space frame", "2D truss"):
            self.list.addItem(t)
        self.list.setFixedWidth(180)
        lay.addWidget(self.list)
        right = QVBoxLayout()
        lay.addLayout(right)
        self.stack = QStackedWidget()
        right.addWidget(self.stack)
        row = QHBoxLayout()
        self.units = QComboBox()
        for x in GU.SYSTEMS:
            self.units.addItem(GU.text(*x), x)
        self.units.setCurrentIndex(GU.SYSTEMS.index(GU.DEFAULT))
        self._shown = GU.DEFAULT
        self.keep_units = QCheckBox("Use for all new models")
        row.addWidget(QLabel("Units"))
        row.addWidget(self.units, 1)
        row.addWidget(self.keep_units)
        right.addLayout(row)
        right.addWidget(hint_label("The template contains the materials C30 and steel, a column 40x40 cm, a beam 30x60 cm "
                                   "and a slab of 15 cm."))
        right.addWidget(buttons(self, "Create"))
        self.f = {}

        def page(fields):
            w = QWidget()
            fl = QFormLayout(w)
            for key, label, widget in fields:
                self.f[key] = widget
                fl.addRow(label, widget)
            self.stack.addWidget(w)

        page([("g_nx", "Number of bays along X", QSpinBox(minimum=1, maximum=50, value=3)),
              ("g_dx", "Spacing X", self._length(6.0)),
              ("g_ny", "Number of bays along Y", QSpinBox(minimum=0, maximum=50, value=2)),
              ("g_dy", "Spacing Y", self._length(5.0)),
              ("g_nz", "Number of storeys", QSpinBox(minimum=0, maximum=100, value=3)),
              ("g_dz", "Storey height", self._length(3.6))])
        page([("b_n", "Number of spans", QSpinBox(minimum=1, maximum=50, value=3)),
              ("b_L", "Span length", self._length(6.0))])
        page([("f_n", "Number of bays", QSpinBox(minimum=1, maximum=50, value=3)),
              ("f_L", "Bay width", self._length(6.0)),
              ("f_s", "Number of storeys", QSpinBox(minimum=1, maximum=100, value=3)),
              ("f_H", "Storey height", self._length(3.6))])
        page([("k_nx", "Number of bays along X", QSpinBox(minimum=1, maximum=50, value=3)),
              ("k_dx", "Bay X", self._length(6.0)),
              ("k_ny", "Number of bays along Y", QSpinBox(minimum=1, maximum=50, value=2)),
              ("k_dy", "Bay Y", self._length(5.0)),
              ("k_nz", "Number of storeys", QSpinBox(minimum=1, maximum=100, value=3)),
              ("k_dz", "Storey height", self._length(3.6)),
              ("k_slab", "With slabs (shells)", QCheckBox()),
              ("k_mesh", "Divide each slab panel into n x n", QSpinBox(minimum=1, maximum=20, value=4))])
        kind = QComboBox()
        kind.addItems(TRUSS_KINDS)
        page([("t_kind", "Truss", kind),
              ("t_n", "Number of panels", QSpinBox(minimum=2, maximum=100, value=6)),
              ("t_L", "Panel length", self._length(2.0)),
              ("t_H", "Height", self._length(2.0))])
        self.units.currentIndexChanged.connect(self._units_changed)
        self.units.setCurrentIndex(GU.SYSTEMS.index(tuple(units)) if tuple(units) in GU.SYSTEMS else 5)
        self.list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.list.setCurrentRow(3)

    def _length(self, metres: float) -> SciEdit:
        w = SciEdit(metres)
        self.lengths.append(w)
        return w

    def _units_changed(self, *_):
        """The dimensions typed so far stay the same lengths."""
        new = self.units.currentData()
        c = GU.Factors.between(self._shown, new)
        for w in self.lengths:
            w.setValue(c(w.value(), 0, 1))
        self._shown = new

    def build(self):
        doc = self._template()
        if self._shown != GU.DEFAULT:
            GU.convert(doc, self._shown)
        return doc

    def _template(self):
        from . import templates as T
        metres = GU.Factors.between(self._shown, GU.DEFAULT)

        def v(k):
            w = self.f[k]
            if w not in self.lengths:
                return w.value()
            if not w.value() > 0.0:
                raise ValueError("The lengths must be greater than 0")
            return metres(w.value(), 0, 1)
        i = self.list.currentRow()
        if i == 0:
            return T.blank(Grid.from_spacing(v("g_nx"), v("g_dx"), v("g_ny"), v("g_dy"),
                                             v("g_nz"), v("g_dz")))
        if i == 1:
            return T.continuous_beam(v("b_n"), v("b_L"))
        if i == 2:
            return T.frame_2d(v("f_n"), v("f_L"), v("f_s"), v("f_H"))
        if i == 4:
            return T.truss_2d(self.f["t_kind"].currentText(), v("t_n"), v("t_L"), v("t_H"))
        return T.frame_3d(v("k_nx"), v("k_dx"), v("k_ny"), v("k_dy"), v("k_nz"), v("k_dz"),
                          self.f["k_slab"].isChecked(), v("k_mesh"))


# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------
class GridDialog(QDialog):
    def __init__(self, length: str, grid: Grid, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Define Grid")
        self.resize(720, 460)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        lay.addLayout(row)
        self.tables = {}
        for ax, title in (("x", "Grid lines along X"), ("y", "Grid lines along Y"), ("z", "Elevations Z")):
            box = QGroupBox(title)
            bl = QVBoxLayout(box)
            t = QTableWidget(0, 2)
            t.setHorizontalHeaderLabels(["Name", "Coordinate"])
            t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            t.verticalHeader().setVisible(False)
            for v, lab in zip(getattr(grid, ax), getattr(grid, ax + "_labels")):
                self._add_row(t, lab, v)
            bl.addWidget(t)
            h = QHBoxLayout()
            add = QPushButton("Add")
            add.clicked.connect(lambda _=False, t=t: self._add_after(t))
            rem = QPushButton("Delete")
            rem.clicked.connect(lambda _=False, t=t: self._remove(t))
            h.addWidget(add); h.addWidget(rem)
            bl.addLayout(h)
            row.addWidget(box)
            self.tables[ax] = t
        lay.addWidget(QLabel(f"Coordinates in {length}. Grid lines are sorted by coordinate; "
                             "nodes and elements already drawn do not move with the grid."))
        lay.addWidget(buttons(self))

    def _add_row(self, t, lab, v):
        r = t.rowCount()
        t.insertRow(r)
        t.setItem(r, 0, QTableWidgetItem(str(lab)))
        t.setItem(r, 1, QTableWidgetItem(f"{v:g}"))

    def _add_after(self, t):
        vals = self._values(t)
        if len(vals) >= 2:
            nv = vals[-1][1] + (vals[-1][1] - vals[-2][1])
        elif vals:
            nv = vals[-1][1] + 3.0
        else:
            nv = 0.0
        self._add_row(t, "", nv)

    def _remove(self, t):
        r = t.currentRow()
        if r >= 0 and t.rowCount() > 1:
            t.removeRow(r)

    def _values(self, t):
        out = []
        for r in range(t.rowCount()):
            lab = t.item(r, 0).text().strip() if t.item(r, 0) else ""
            try:
                v = float(t.item(r, 1).text().replace(",", "."))
            except (AttributeError, ValueError):
                continue
            if math.isfinite(v):
                out.append((lab, v))
        return out

    def accept(self):
        """A line whose coordinate cannot be read is named, not dropped; a row without any text is not a line."""
        for ax, t in self.tables.items():
            for r in range(t.rowCount()):
                lab, text = (t.item(r, c).text().strip() if t.item(r, c) else "" for c in (0, 1))
                try:
                    good = math.isfinite(float(text.replace(",", "."))) if text or lab else True
                except ValueError:
                    good = False
                if not good:
                    return warn(self, f"Grid {ax.upper()}, row {r + 1}" + (f" ('{lab}')" if lab else "") + f": '{text}' is not a number")
        super().accept()

    def grid(self) -> Grid:
        g = Grid()
        for ax, t in self.tables.items():
            vals = self._values(t) or [("", 0.0)]
            setattr(g, ax, [v for _, v in vals])
            setattr(g, ax + "_labels", [lab for lab, _ in vals])
        g.normalize()
        return g


# ---------------------------------------------------------------------------
# Common definition list (materials, sections, ...)
# ---------------------------------------------------------------------------
class DefineListDialog(QDialog):
    """Common frame: list on the left, Add / Modify / Delete buttons on the right."""

    title = ""

    @classmethod
    def edit_one(cls, main, name: str) -> None:
        """Modify one entry without showing the list (double click in the model tree)."""
        d = cls(main)
        d.refresh(name)
        if d.current() == name:
            d.modify()
        d.deleteLater()

    def __init__(self, main, parent=None):
        super().__init__(parent or main)
        self.main = main
        self.doc: Document = main.doc
        self.setWindowTitle(self.title)
        self.resize(520, 360)
        lay = QHBoxLayout(self)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _: self.modify())
        lay.addWidget(self.list, 1)
        col = self.buttons = QVBoxLayout()
        lay.addLayout(col)
        for text, fn in (("Add New...", self.add), ("Modify...", self.modify),
                         ("Copy...", self.copy), ("Delete", self.delete)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            col.addWidget(b)
        col.addStretch(1)
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.detail.setStyleSheet("color:#405060")
        col.addWidget(self.detail)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        col.addWidget(close)
        self.list.currentTextChanged.connect(self._show_detail)
        self.refresh()

    def names(self) -> List[str]:
        return []

    def refresh(self, select: Optional[str] = None):
        self.doc = self.main.doc
        cur = select or (self.list.currentItem().text() if self.list.currentItem() else None)
        self.list.clear()
        self.list.addItems(self.names())
        items = self.list.findItems(cur, Qt.MatchExactly) if cur else []
        if items:
            self.list.setCurrentItem(items[0])
        elif self.list.count():
            self.list.setCurrentRow(0)

    def current(self) -> Optional[str]:
        it = self.list.currentItem()
        return it.text() if it else None

    def _show_detail(self, name):
        self.detail.setText(self.describe(name) if name else "")

    def describe(self, name) -> str:
        return ""

    def add(self):
        pass

    def modify(self):
        pass

    def copy(self):
        pass

    def delete(self):
        pass


class MaterialDialog(QDialog):
    STRENGTHS = (("fy", "Steel: yield strength fy"), ("fu", "Steel: ultimate strength fu"),
                 ("fc", "Concrete: cylinder strength fck / f'c"),
                 ("fyr", "Reinforcement: yield strength fyk / fy"),
                 ("fyw", "Stirrups and ties, if different: fywk / fyt"))

    def __init__(self, doc: Document, mat: Optional[Material], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Material")
        self.mat, self.model = mat, doc.model
        u = DD.unit_labels(doc.model)
        fl = QFormLayout(self)
        self.name = QLineEdit(mat.name if mat else "VL1")
        self.E = SciEdit(mat.E if mat else GU.from_default(doc.model, 3.0e7, 1, -2))
        self.nu = SciEdit(mat.nu if mat else 0.2)
        self.w = SciEdit(mat.weight if mat else GU.from_default(doc.model, 25.0, 1, -3))
        fl.addRow("Name", self.name)
        fl.addRow(f"Modulus of elasticity E ({u['stress']})", self.E)
        fl.addRow("Poisson ratio", self.nu)
        fl.addRow(f"Unit weight ({u['unit_weight']})", self.w)
        self.mass = OptionalEdit(mat.mass if mat else None)
        self.mass.setToolTip("Only for the periods and the earthquake; the self weight comes from the unit weight.\n"
                             "Empty: unit weight / g, as shown in grey. In kN and m the unit is t/m³.")
        fl.addRow(f"Mass per volume ({u['force']}·s²/{u['length']}⁴)", self.mass)
        self.w.textChanged.connect(self._show_default_mass)
        self._show_default_mass()
        self.alpha = OptionalEdit(mat.alpha if mat else None)
        self.alpha_given = self.alpha.text() != ""      # else the default of the kind of material
        self.alpha.textEdited.connect(lambda text: setattr(self, "alpha_given", bool(text.strip())))
        fl.addRow(f"Thermal expansion coefficient (1/°{doc.model.temperature_unit})", self.alpha)
        box = QGroupBox("Design strengths (empty = not given)")
        bl = QFormLayout(box)
        self.strengths = {k: OptionalEdit(getattr(mat, k) if mat else None) for k, _ in self.STRENGTHS}
        for k, label in self.STRENGTHS:
            bl.addRow(f"{label} ({u['stress']})", self.strengths[k])
        self.grade = QComboBox()
        self.grade.addItem("None", None)
        for key, g in STEEL_GRADES.items():
            self.grade.addItem(g.label, key)
        old = mat.grade if mat else None
        if old is not None and old not in STEEL_GRADES:     # typed in Python: shown and kept
            self.grade.addItem(f"{old} (not in the tables)", old)
        self.grade.setCurrentIndex(self.grade.findData(old))
        self.grade.setToolTip("Fills the values above with those of TCVN 5575:2024. The checks to TCVN 5575 take the\n"
                              "yield strength by the thickness of each part, never more than the fy above; the other\n"
                              "codes use the fy above.")
        self.grade.activated.connect(self._fill_grade)
        bl.addRow("Steel grade, TCVN 5575:2024", self.grade)
        self.concrete = {}
        for key, table, label in (("concrete_class", CONCRETE_CLASSES, "Concrete class, TCVN 5574:2018"),
                                  ("rebar_grade", REBAR_GRADES, "Reinforcement grade, TCVN 5574:2018"),
                                  ("tie_grade", REBAR_GRADES, "Stirrups and ties, TCVN 5574:2018")):
            cb = QComboBox()
            cb.addItem("The same as the reinforcement" if key == "tie_grade" else "None", None)
            for name in table:
                cb.addItem(name, name)
            old = getattr(mat, key) if mat else None
            if old is not None and old not in table:        # typed in Python: shown and kept
                cb.addItem(f"{old} (not in the tables)", old)
            cb.setCurrentIndex(cb.findData(old))
            self.concrete[key] = cb
            bl.addRow(label, cb)
        self.concrete["concrete_class"].setToolTip("Fills E, the Poisson ratio and the thermal expansion with the values of TCVN 5574:2018. The checks to\n"
                                                   "TCVN 5574 take the strengths from this class and these grades, not from fc, fyr and fyw above;\n"
                                                   "the other codes use fc, fyr and fyw.")
        self.concrete["concrete_class"].activated.connect(self._fill_class)
        fl.addRow(box)
        E1, E2, fy = (GU.from_default(doc.model, v, 1, -2) for v in (3.0e7, 2.0e8, 355000.0))
        hint = (f"Example: concrete C25 E = {E1:g}, steel E = {E2:g} {u['stress']}. S355: fy = {fy:g} {u['stress']}.\n"
                "Thermal expansion per °C: steel 12e-6 (EN 1993-1-1), concrete 10e-6 (EN 1992-1-1).")
        hint = QLabel(hint)
        hint.setStyleSheet("color:#607080")
        fl.addRow(hint)
        fl.addRow(buttons(self))
        for e in (self.nu, *self.strengths.values()):
            e.textChanged.connect(self._show_default_alpha)
        self._show_default_alpha()

    def _show_default_mass(self, *_):
        """The mass that follows from the unit weight, in grey while the field is empty."""
        try:
            usual = mass_per_volume(self.model, Material("", 1.0, weight=self.w.value()))
        except ValueError:                              # a number is being typed, or the units are not declared
            return self.mass.setPlaceholderText("unit weight / g")
        self.mass.setPlaceholderText(f"{usual:.4g} (unit weight / g)")

    def _fill_grade(self, *_):
        """Show the values of the grade that the user has just chosen."""
        if self.grade.currentData() not in STEEL_GRADES:
            return
        v = grade_values(self.grade.currentData(), DesignUnits.of(self.model.units or DD.DEFAULT_UNITS),
                         self.model.temperature_unit)
        self.alpha_given = True
        self.alpha.setValue(v["alpha"])
        for e, k in ((self.E, "E"), (self.nu, "nu"), (self.w, "weight")):
            e.setValue(v[k])
        self.mass.clear()                               # weight / g of the grade
        for k in ("fy", "fu"):
            self.strengths[k].setValue(v[k])

    def _fill_class(self, *_):
        """Show the values of the concrete class that the user has just chosen."""
        if self.concrete["concrete_class"].currentData() not in CONCRETE_CLASSES:
            return
        v = class_values(self.concrete["concrete_class"].currentData(), DesignUnits.of(self.model.units or DD.DEFAULT_UNITS),
                         self.model.temperature_unit)
        self.alpha_given = True
        self.alpha.setValue(v["alpha"])
        self.E.setValue(v["E"])
        self.nu.setValue(v["nu"])

    def _show_default_alpha(self, *_):
        """Until a coefficient is typed, show the default that follows from the other fields."""
        if self.alpha_given:
            return
        try:
            kind = Material("", 1.0, self.nu.value(), **{k: e.value() for k, e in self.strengths.items()})
        except ValueError:                              # a number is being typed
            return
        a = self.model.default_expansion(kind)
        self.alpha.setText(DD.number_text(a))

    def material(self) -> Material:
        nu, w = self.nu.value(), self.w.value()
        if not 0.0 <= nu < 0.5:
            raise ValueError(f"the Poisson ratio must be at least 0 and below 0.5, got {nu:g}")
        if not w >= 0.0:
            raise ValueError(f"the unit weight cannot be negative, got {w:g}")
        return DD.edited_material(self.mat, name=self.name.text().strip(), E=self.E.value(), nu=nu,
                                  weight=w, mass=self.mass.value(), alpha=self.alpha.value() if self.alpha_given else None,
                                  grade=self.grade.currentData(), **{k: cb.currentData() for k, cb in self.concrete.items()},
                                  **{k: e.value() for k, e in self.strengths.items()})


class MaterialsDialog(DefineListDialog):
    title = "Define Materials"

    def names(self):
        return list(self.doc.model.materials)

    def describe(self, name):
        m = self.doc.model.materials.get(name)
        if not m:
            return ""
        return f"E = {m.E:.4g}\nν = {m.nu:g}\nγ = {m.weight:g}" + ("" if m.mass is None else f"\nρ = {m.mass:g}") + (
            "" if m.thermal_expansion is None else
            f"\nα = {self.doc.model.default_expansion(m):g} /°{self.doc.model.temperature_unit}") + "".join(
            f"\n{k} = {getattr(m, k):g}" for k in ("fy", "fu", "fc", "fyr", "fyw") if getattr(m, k) is not None) + (
            f"\nSteel grade {m.grade}" if m.grade else "") + (
            f"\nConcrete class {m.concrete_class}" if m.concrete_class else "") + (
            f"\nReinforcement {m.rebar_grade}" + (f", stirrups {m.tie_grade}" if m.tie_grade else "") if m.rebar_grade else "")

    def _edit(self, mat, old=None):
        d = MaterialDialog(self.doc, mat, self)
        if d.exec() != QDialog.Accepted:
            return
        try:
            new = d.material()
        except ValueError as e:
            return warn(self, f"Invalid data: {e}")
        if not new.name:
            return warn(self, "The material name cannot be empty")
        if new.name != old and new.name in self.doc.model.materials:
            return warn(self, f"Material '{new.name}' already exists")
        with self.doc.edit("Material"):
            if old and old != new.name:
                self.doc.rename_material(old, new.name)
            self.doc.model.materials[new.name] = new
        self.refresh(new.name)

    def add(self):
        self._edit(None)

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.materials[n], n)

    def copy(self):
        n = self.current()
        if n:
            m = self.doc.model.materials[n]
            self._edit(dataclasses.replace(m, name=n + "_copy"))

    def delete(self):
        n = self.current()
        if not n:
            return
        users = self.doc.material_users(n)
        if users:
            return warn(self, f"Material '{n}' is used by: {', '.join(users)}")
        with self.doc.edit("Delete material"):
            del self.doc.model.materials[n]
        self.refresh()


SHAPES = [("rect", "Rectangular"), ("circle", "Solid circle"), ("i", "I-section (rolled or welded steel)"),
          ("pipe", "Pipe"), ("box", "Box / tube"), ("channel", "Channel"), ("tee", "Tee"), ("angle", "Angle"),
          ("general", "General (enter properties)")]


# dimensions of the shapes that are only for the analysis: (field of the section, label, suggested value in m)
_PLATES = (("depth", "Depth t3", 0.2), ("flange_width", "Flange width t2", 0.1),
           ("flange_thickness", "Flange thickness tf", 0.01), ("web_thickness", "Web thickness tw", 0.008))
_LEGS = (("depth", "Depth t3", 0.1), ("width", "Width t2", 0.1),
         ("flange_thickness", "Thickness tf (top and bottom)", 0.01), ("web_thickness", "Thickness tw (sides)", 0.01))
PLATE_SHAPES = {"pipe": (("diameter", "Outside diameter", 0.2), ("thickness", "Wall thickness", 0.01)), "box": _LEGS,
                "channel": _PLATES, "tee": _PLATES, "angle": _LEGS}


class ReinforcementDialog(QDialog):
    """Reinforcement of a rectangular concrete section, typed in mm (or in). Steel areas can be typed as bars, "3D20"."""

    def __init__(self, doc: Document, rebar: Optional[RebarLayout], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reinforcement")
        self.doc, self.rebar = doc, rebar
        u = DD.rebar_unit(doc.model)[0]
        shown = DD.rebar_shown(doc.model, rebar) if rebar is not None else {}
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.kind = QComboBox()
        for key, text in ((None, "None"), ("beam", "Beam"), ("column", "Column")):
            self.kind.addItem(text, key)
        fl.addRow("Design as", self.kind)
        self.dia = OptionalEdit(shown.get("bar_diameter"))
        fl.addRow(f"Diameter of the longitudinal bars ({u})", self.dia)
        self.edits: Dict[str, OptionalEdit] = {}

        def field(form, name, label, placeholder="not given"):
            self.edits[name] = OptionalEdit(shown.get(name), placeholder)
            form.addRow(label, self.edits[name])

        self.beam, self.column = QGroupBox("Beam"), QGroupBox("Column")
        f = QFormLayout(self.beam)
        field(f, "cover_top", f"Top face to the centre of the top bars ({u})")
        field(f, "cover_bottom", f"Bottom face to the centre of the bottom bars ({u})")
        g = QGridLayout()
        for c, text in enumerate(("End i (first quarter)", "Middle half", "End j (last quarter)"), start=1):
            g.addWidget(QLabel(text), 0, c)
        self.areas: Dict[str, QLineEdit] = {}
        for r, face in enumerate(("top", "bottom"), start=1):
            g.addWidget(QLabel(f"{face.capitalize()} bars ({u}²)"), r, 0)
            for c, z in enumerate(("i", "m", "j"), start=1):
                e = self.areas[f"{face}_{z}"] = QLineEdit(DD.number_text(shown.get(f"{face}_{z}")))
                e.setPlaceholderText("not given")
                g.addWidget(e, r, c)
        f.addRow(g)
        f.addRow(hint_label("An area or a number of bars, for example 942 or 3D20 or 2D20+1D16. Without it the check gives the "
                            "area that is needed."))
        f = QFormLayout(self.column)
        field(f, "cover", f"Faces to the centres of the bars ({u})")
        field(f, "n_bars_2", "Bars along each face parallel to axis 2, with the corners")
        field(f, "n_bars_3", "Bars along each face parallel to axis 3, with the corners")
        lay.addWidget(self.beam)
        lay.addWidget(self.column)
        self.ties = QGroupBox("Stirrups and ties")
        f = self.ties_form = QFormLayout(self.ties)
        field(f, "tie_diameter", f"Diameter ({u})")
        field(f, "tie_spacing", f"Spacing along the member ({u})")
        field(f, "tie_legs_2", "Number of legs parallel to axis 2 (depth)")
        field(f, "tie_legs_3", "Number of legs parallel to axis 3 (width)")
        lay.addWidget(self.ties)
        lay.addWidget(buttons(self))
        self.kind.currentIndexChanged.connect(self._kind_changed)
        self.kind.setCurrentIndex(self.kind.findData(rebar.kind if rebar is not None else None))
        self._kind_changed()

    def _kind_changed(self, *_):
        k = self.kind.currentData()
        self.beam.setVisible(k == "beam")
        self.column.setVisible(k == "column")
        self.ties.setVisible(k is not None)
        self.ties_form.setRowVisible(self.edits["tie_legs_3"], k == "column")
        self.dia.setEnabled(k is not None)
        self.adjustSize()

    def layout_data(self) -> Optional[RebarLayout]:
        k = self.kind.currentData()
        if k is None:
            return None
        names = (("cover_top", "cover_bottom", "tie_diameter", "tie_spacing", "tie_legs_2") if k == "beam"
                 else ("cover", "n_bars_2", "n_bars_3", "tie_diameter", "tie_spacing", "tie_legs_2", "tie_legs_3"))
        v: Dict[str, object] = {"kind": k, "bar_diameter": self.dia.value()}
        for n in names:
            try:
                v[n] = self.edits[n].value()
            except ValueError:
                raise ValueError(f"'{self.edits[n].text()}' is not a number") from None
        if k == "beam":
            for n, e in self.areas.items():
                old = getattr(self.rebar, n) if self.rebar is not None else None
                shown = None if old is None else DD.rebar_shown(self.doc.model, self.rebar)[n]
                v[n] = shown if e.text().strip() == DD.number_text(shown) else DD.steel_area(e.text())
        return DD.rebar_layout(self.doc.model, v)

    def accept(self):
        try:
            self.layout_data()
        except ValueError as exc:
            return warn(self, f"Invalid data: {exc}")
        super().accept()


class SectionDialog(QDialog):
    def __init__(self, doc: Document, sec: Optional[Section], shape: Optional[dict], parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Frame Section")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.name = QLineEdit(sec.name if sec else "TD1")
        self.mat = QComboBox()
        self.mat.addItems(list(doc.model.materials))
        if sec:
            self.mat.setCurrentText(sec.material)
        self.shape = QComboBox()
        for k, t in SHAPES:
            self.shape.addItem(t, k)
        fl.addRow("Name", self.name)
        fl.addRow("Material", self.mat)
        fl.addRow("Shape", self.shape)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack)
        self.sec, self._initial = sec, None
        shape = DD.section_shape_info(sec, shape)
        u = DD.unit_labels(doc.model)["length"]
        g = lambda k, d: float(shape[k]) if k in shape else GU.from_default(doc.model, d, 0, 1)
        self.rect_h = SciEdit(g("depth", 0.5))
        self.rect_b = SciEdit(g("width", 0.3))
        self.circ_d = SciEdit(g("diameter", 0.4))
        self.i_h = SciEdit(g("depth", 0.4))
        self.i_b = SciEdit(g("flange_width", 0.2))
        self.i_tf = SciEdit(g("flange_thickness", 0.013))
        self.i_tw = SciEdit(g("web_thickness", 0.008))
        self.i_r = SciEdit(g("root_radius", 0.0))
        s0 = sec or Section("x", "x", GU.from_default(doc.model, 0.1, 0, 2),
                            *(GU.from_default(doc.model, 1e-3, 0, 4) for _ in range(3)))
        self.gen = {k: SciEdit(getattr(s0, k)) for k in ("A", "I2", "I3", "I23", "J", "As2", "As3")}
        self.plate = {s: {k: SciEdit(g(k, v)) for k, _, v in dims} for s, dims in PLATE_SHAPES.items()}
        plate_rows = [[(f"{label} ({u})", self.plate[s][k]) for k, label, _ in dims] for s, dims in PLATE_SHAPES.items()]
        for rows in ([(f"Depth t3 ({u}) - along axis 2", self.rect_h),
                      (f"Width t2 ({u}) - along axis 3", self.rect_b)],
                     [(f"Diameter ({u})", self.circ_d)],
                     [(f"Depth ({u})", self.i_h), (f"Flange width ({u})", self.i_b),
                      (f"Flange thickness ({u})", self.i_tf), (f"Web thickness ({u})", self.i_tw),
                      (f"Root radius ({u}), 0 = welded", self.i_r)],
                     *plate_rows,
                     [(f"{k}", w) for k, w in self.gen.items()]):
            w = QWidget()
            f = QFormLayout(w)
            for lab, wid in rows:
                f.addRow(lab, wid)
                wid.textChanged.connect(self._update)
            self.stack.addWidget(w)
        self.props = QLabel()
        self.props.setStyleSheet("color:#304050; font-family: Consolas, monospace")
        lay.addWidget(self.props)
        self.note = hint_label("")
        lay.addWidget(self.note)
        self.rebar = sec.rebar if sec is not None else None
        self.rebar_row = QWidget()
        h = QHBoxLayout(self.rebar_row)
        h.setContentsMargins(0, 0, 0, 0)
        b = QPushButton("Reinforcement...")
        b.setAutoDefault(False)
        b.clicked.connect(self._edit_rebar)
        h.addWidget(b)
        self.rebar_text = QLabel()
        h.addWidget(self.rebar_text, 1)
        lay.addWidget(self.rebar_row)
        lay.addWidget(buttons(self))
        self.shape.currentIndexChanged.connect(self._shape_changed)
        self.shape.setCurrentIndex([k for k, _ in SHAPES].index(shape.get("shape", "general")))
        self._initial = self._inputs()
        self._shape_changed()

    def _inputs(self) -> tuple:
        """Shape and the text of its fields, to know whether the user changed them."""
        page = self.stack.widget(self.shape.currentIndex())
        return (self.shape.currentData(), *(w.text() for w in page.findChildren(QLineEdit)))

    def _shape_changed(self):
        self.stack.setCurrentIndex(self.shape.currentIndex())
        k = self.shape.currentData()
        self.note.setVisible(k in PLATE_SHAPES)
        self.rebar_row.setVisible(k == "rect")
        self._show_rebar()
        self.note.setText("For the analysis only: the steel checks do not support this shape. Sharp corners, without root "
                          "radii." + (" Axes 2 and 3 stay parallel to the legs. The analysis includes I23."
                                      if k == "angle" else ""))
        self._update()

    def _edit_rebar(self) -> None:
        d = ReinforcementDialog(self.doc, self.rebar, self)
        if d.exec() == QDialog.Accepted:
            self.rebar = d.layout_data()
            self._show_rebar()

    def _show_rebar(self) -> None:
        r = self.rebar
        if r is None:
            text = "none: needed for the concrete design only"
        else:
            u, shown = DD.rebar_unit(self.doc.model)[0], DD.rebar_shown(self.doc.model, r)
            bars = f"{2 * (r.n_bars_2 + r.n_bars_3) - 4} bars " if r.kind == "column" else "bars "
            text = f"{r.kind}, {bars}D{shown['bar_diameter']:g} {u}"
        self.rebar_text.setText(text)

    def section(self) -> Section:
        s = DD.edited_section(self.sec, self._new_section(), self._inputs() != self._initial)
        if s.shape == "rectangle" and s.rebar != self.rebar:
            s = dataclasses.replace(s, rebar=self.rebar)
        return s

    def _new_section(self) -> Section:
        k = self.shape.currentData()
        page = self.stack.currentWidget().findChildren(SciEdit)
        if k != "general" and not all(w.value() > 0.0 for w in page if w is not self.i_r):
            raise ValueError("The dimensions must be greater than 0")
        n, m = self.name.text().strip(), self.mat.currentText()
        if k == "rect":
            return Section.rectangle(n, m, self.rect_h.value(), self.rect_b.value())
        if k == "circle":
            return Section.circle(n, m, self.circ_d.value())
        if k == "i":
            return Section.i_shape(n, m, self.i_h.value(), self.i_b.value(), self.i_tf.value(),
                                   self.i_tw.value(), self.i_r.value())
        if k in PLATE_SHAPES:
            return getattr(Section, k)(n, m, **{key: w.value() for key, w in self.plate[k].items()})
        kept = self.sec.shear_centre if self.sec is not None and self.sec.shape is None else (0.0, 0.0)
        return Section(n, m, **{k2: w.value() for k2, w in self.gen.items()}, shear_centre=kept)

    def shape_info(self) -> dict:
        k = self.shape.currentData()
        if k == "rect":
            return {"shape": k, "depth": self.rect_h.value(), "width": self.rect_b.value()}
        if k == "circle":
            return {"shape": k, "diameter": self.circ_d.value()}
        if k == "i":
            return {"shape": k, "depth": self.i_h.value(), "flange_width": self.i_b.value(),
                    "flange_thickness": self.i_tf.value(), "web_thickness": self.i_tw.value(),
                    "root_radius": self.i_r.value()}
        if k in PLATE_SHAPES:
            return {"shape": k, **{key: w.value() for key, w in self.plate[k].items()}}
        return {"shape": "general"}

    def _update(self, *_):
        try:
            s = self.section()
        except (ValueError, ZeroDivisionError):
            self.props.setText("Invalid data")
            return
        inclined = ""
        if s.I23:
            big, small, angle = shapes.principal(s.I2, s.I3, s.I23)
            inclined = (f"I23 = {s.I23:.5g}\nImax = {big:.5g}    Imin = {small:.5g}\n"
                        f"Axis of Imax: {angle:.2f} degrees from axis 3\n")
        self.props.setText(f"A   = {s.A:.5g}\nI2  = {s.I2:.5g}    I3  = {s.I3:.5g}\n{inclined}"
                           f"J   = {s.J:.5g}\nAs2 = {s.As2:.5g}    As3 = {s.As3:.5g}")


class LibraryDialog(QDialog):
    """Choose sections from the section library (built-in tables and the user's CSV files)."""

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import Sections from Library")
        self.length_unit = DD.unit_labels(doc.model)["length"]
        self.resize(520, 520)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.table = QComboBox()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Type a part of the name, for example 300x150")
        self.mat = QComboBox()
        self.mat.addItems(list(doc.model.materials))
        fl.addRow("Table", self.table)
        fl.addRow("Search", self.search)
        fl.addRow("Material", self.mat)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        lay.addWidget(self.list, 1)
        self.props = QLabel()
        self.props.setStyleSheet("color:#304050; font-family: Consolas, monospace")
        lay.addWidget(self.props)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.PlainText)
        self.message.setStyleSheet("color:#B03020")
        lay.addWidget(self.message)
        row = QHBoxLayout()
        for text, fn in (("Open Sections Folder", self.open_folder), ("Reload", self.reload)):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(buttons(self, "Import"))
        self.records: Dict[str, section_library.SectionRecord] = {}
        self.table.currentTextChanged.connect(self._load)
        self.search.textChanged.connect(self._filter)
        self.list.currentItemChanged.connect(lambda *_: self._show())
        self._fill_tables()

    def _fill_tables(self):
        cur = self.table.currentText()
        error = ""
        try:
            names = section_library.table_names()
        except (OSError, ValueError) as e:
            names, error = [section_library.H_TABLE, *section_library.STANDARDS], str(e)
        self.table.blockSignals(True)
        self.table.clear()
        self.table.addItems(names)
        if cur in names:
            self.table.setCurrentText(cur)
        self.table.blockSignals(False)
        self._load()
        if error:
            self.message.setText(error)

    def _load(self, *_):
        self.records, notes = {}, []
        name = self.table.currentText()
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                self.records = {r.designation: r for r in section_library.list_sections(name)}
            notes = [str(w.message) for w in caught]
        except (OSError, KeyError, ValueError) as e:
            notes = [str(e.args[0]) if isinstance(e, KeyError) else str(e)]
        self.message.setText("\n".join(notes))
        self._filter()

    def _filter(self, *_):
        key = self.search.text().replace(" ", "").upper()
        self.list.clear()
        self.list.addItems([n for n, r in self.records.items()
                            if key in (n + "|" + r.alias).replace(" ", "").upper()])
        self._show()

    def _show(self):
        it = self.list.currentItem()
        r = self.records.get(it.text()) if it else None
        self.props.setText("" if r is None else
                           f"h x b x tw x tf = {r.h:g} x {r.b:g} x {r.tw:g} x {r.tf:g} mm, r = {r.r:g} mm\n"
                           f"A = {r.A / 1e2:.5g} cm2   I3 = {r.I3 / 1e4:.5g} cm4   I2 = {r.I2 / 1e4:.5g} cm4")

    def open_folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        try:
            folder = section_library.create_user_folder()
        except OSError as e:
            return warn(self, f"The sections folder cannot be created: {e}")
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(folder)):
            warn(self, f"Copy your CSV files into this folder:\n{folder}")

    def reload(self):
        section_library.reload()
        self._fill_tables()

    def sections(self) -> List[Section]:
        """The selected sections, in model units."""
        return [Section.from_library(it.text(), self.mat.currentText(), self.length_unit,
                                     self.table.currentText()) for it in self.list.selectedItems()]


class LibrarySectionDialog(QDialog):
    """Name and material of a library section; its properties stay as in the table."""

    def __init__(self, doc: Document, sec: Section, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Library Section")
        self.sec = sec
        fl = QFormLayout(self)
        self.name = QLineEdit(sec.name)
        self.mat = QComboBox()
        self.mat.addItems(list(doc.model.materials))
        self.mat.setCurrentText(sec.material)
        fl.addRow("Name", self.name)
        fl.addRow("Material", self.mat)
        src = QLabel(f"Properties from: {sec.source}")
        src.setWordWrap(True)
        src.setTextFormat(Qt.PlainText)
        fl.addRow(src)
        fl.addRow(buttons(self))

    def section(self) -> Section:
        return dataclasses.replace(self.sec, name=self.name.text().strip(),
                                   material=self.mat.currentText())


class NonprismaticDialog(QDialog):
    """Section that varies along the frame: one row for each segment, from end i to end j."""

    HEADS = ("Start section", "End section", "Length", "Length is", "EI33 varies", "EI22 varies")
    LENGTHS = ("Relative", "Absolute")

    def __init__(self, doc: Document, sec: Optional[NonprismaticSection] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nonprismatic Section")
        self.resize(760, 360)
        self.names = list(doc.model.sections)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        self.name = QLineEdit(sec.name if sec else doc.new_section_name("VAR"))
        fl.addRow("Name", self.name)
        lay.addLayout(fl)
        note = QLabel("Segments from end i to end j of the frame. Relative lengths share what the absolute lengths "
                      f"({DD.unit_labels(doc.model)['length']}) leave. Area, shear areas and J vary linearly. For an I-section of "
                      "varying depth choose Parabolic for EI33 and Linear for EI22.")
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(0, len(self.HEADS))
        self.table.setHorizontalHeaderLabels(self.HEADS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        for text, fn in (("Add Segment", lambda: self.add_row()), ("Delete Segment", self.delete_row)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(buttons(self))
        for s in sec.segments if sec else [Segment(self.names[0], self.names[-1], ei33=2)]:
            self.add_row(s)

    def add_row(self, s: Optional[Segment] = None):
        r = self.table.rowCount()
        if s is None:                   # go on where the last segment ends
            last = self.table.cellWidget(r - 1, 1).currentText() if r else self.names[0]
            s = Segment(last, last)
        self.table.insertRow(r)
        for c, (items, now) in enumerate(((self.names, s.start), (self.names, s.end), (None, f"{s.length:.10g}"),
                                          (self.LENGTHS, self.LENGTHS[not s.relative]), (VARIATIONS, VARIATIONS[s.ei33 - 1]),
                                          (VARIATIONS, VARIATIONS[s.ei22 - 1]))):
            if items is None:
                w = QLineEdit(now)
            else:
                w = QComboBox()
                w.addItems(list(items))
                w.setCurrentText(now)
            self.table.setCellWidget(r, c, w)

    def delete_row(self):
        r = self.table.currentRow()
        if self.table.rowCount() > 1:
            self.table.removeRow(r if r >= 0 else self.table.rowCount() - 1)

    def section(self) -> NonprismaticSection:
        out = []
        for r in range(self.table.rowCount()):
            start, end, length, kind, n3, n2 = (self.table.cellWidget(r, c) for c in range(len(self.HEADS)))
            out.append(Segment(start.currentText(), end.currentText(), float(length.text()), kind.currentIndex() == 0,
                               n3.currentIndex() + 1, n2.currentIndex() + 1))
        return NonprismaticSection(self.name.text().strip(), out)


class SectionsDialog(DefineListDialog):
    title = "Define Frame Sections"

    def __init__(self, main, parent=None):
        super().__init__(main, parent)
        b = QPushButton("Import from Library...")
        b.clicked.connect(self.import_library)
        self.layout().itemAt(1).layout().insertWidget(1, b)
        b = QPushButton("Add Nonprismatic...")
        b.setToolTip("A section that varies along the frame, for example a tapered rafter")
        b.clicked.connect(lambda: self._edit_varying(None))
        self.layout().itemAt(1).layout().insertWidget(2, b)

    def _edit_varying(self, sec, old=None):
        if not self.doc.model.sections:
            return warn(self, "Define the start and end sections first")
        d = NonprismaticDialog(self.doc, sec, self)
        if d.exec() != QDialog.Accepted:
            return
        m = self.doc.model
        try:
            new = d.section()
            if not new.name:
                raise ValueError("The section name cannot be empty")
            if new.name != old and new.name in m.frame_sections():
                raise ValueError(f"Section '{new.name}' already exists")
            with self.doc.edit("Section"):
                if old and old != new.name:
                    self.doc.rename_section(old, new.name)
                self.doc.model.add_nonprismatic(new.name, new.segments)
        except (KeyError, ValueError) as e:
            return warn(self, f"Invalid data: {e.args[0] if isinstance(e, KeyError) else e}")
        self.refresh(new.name)

    def import_library(self):
        if not self.doc.model.materials:
            return warn(self, "Define a material first")
        d = LibraryDialog(self.doc, self)
        if d.exec() != QDialog.Accepted:
            return
        try:
            new = d.sections()
        except (OSError, KeyError, ValueError) as e:
            return warn(self, str(e.args[0]) if isinstance(e, KeyError) else str(e))
        if not new:
            return warn(self, "Select at least one section in the list")
        exist = [s.name for s in new if s.name in self.doc.model.frame_sections()]
        if exist:
            return warn(self, f"Already in the model: {', '.join(exist)}")
        with self.doc.edit("Import sections"):
            for s in new:
                self.doc.model.sections[s.name] = s
        self.refresh(new[-1].name)

    def names(self):
        return self.doc.model.frame_sections()

    def describe(self, name):
        v = self.doc.model.nonprismatic.get(name)
        if v:
            return ("Nonprismatic\n" + "\n".join(f"{x.start} to {x.end}: {x.length:g} ({'relative' if x.relative else 'absolute'})"
                                                 for x in v.segments) + f"\nFrames using it: {self.doc.section_users(name)}")
        s = self.doc.model.sections.get(name)
        if not s:
            return ""
        sh = self.doc.section_shapes.get(name, {})
        dims, u = "", DD.unit_labels(self.doc.model)["length"]
        if sh.get("shape") == "rect":
            dims = f"Rectangular {sh['width']:g} x {sh['depth']:g} {u}\n"
        elif sh.get("shape") == "circle":
            dims = f"Circle D = {sh['diameter']:g} {u}\n"
        elif sh.get("shape") == "i":
            dims = f"I-section depth {sh['depth']:g} {u}\n"
        elif sh.get("shape") in PLATE_SHAPES:
            dims = dict(SHAPES)[sh["shape"]] + " " + " x ".join(f"{v:g}" for k, v in sh.items() if k != "shape") + \
                f" {u}\n"
        elif s.source:
            dims = "From library:\n" + s.source.replace(": ", "\n", 1) + "\n"
        return (f"{dims}Material: {s.material}\nA = {s.A:.4g}\nI3 = {s.I3:.4g}\nI2 = {s.I2:.4g}\n"
                f"Frames using it: {self.doc.section_users(name)}")

    def _edit(self, sec, old=None, shape=None):
        if not self.doc.model.materials:
            return warn(self, "Define a material first")
        library = sec is not None and bool(sec.source)
        d = LibrarySectionDialog(self.doc, sec, self) if library else \
            SectionDialog(self.doc, sec, shape, self)
        if d.exec() != QDialog.Accepted:
            return
        try:
            new = d.section()
        except (ValueError, ZeroDivisionError) as e:
            return warn(self, f"Invalid data: {e}")
        if not new.name:
            return warn(self, "The section name cannot be empty")
        if new.name != old and new.name in self.doc.model.frame_sections():
            return warn(self, f"Section '{new.name}' already exists")
        try:
            with self.doc.edit("Section"):
                if old and old != new.name:
                    self.doc.rename_section(old, new.name)
                self.doc.model.sections[new.name] = new
                for n in self.doc.varying_users(new.name):          # still possible with the new data?
                    nonprismatic.check(self.doc.model.nonprismatic[n], self.doc.model.sections)
                if not library:
                    self.doc.section_shapes[new.name] = d.shape_info()
        except ValueError as e:
            return warn(self, str(e))
        self.refresh(new.name)

    def add(self):
        self._edit(None)

    def modify(self):
        n = self.current()
        if n in self.doc.model.nonprismatic:
            self._edit_varying(self.doc.model.nonprismatic[n], n)
        elif n:
            self._edit(self.doc.model.sections[n], n, self.doc.section_shapes.get(n))

    def copy(self):
        n = self.current()
        if n in self.doc.model.nonprismatic:
            self._edit_varying(dataclasses.replace(self.doc.model.nonprismatic[n], name=n + "_copy"))
        elif n:
            import copy as _c
            s = _c.copy(self.doc.model.sections[n])
            s.name = n + "_copy"
            self._edit(s, None, self.doc.section_shapes.get(n))

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.section_users(n):
            return warn(self, f"Section '{n}' is used by {self.doc.section_users(n)} frames")
        if self.doc.varying_users(n):
            return warn(self, f"Section '{n}' is used by the nonprismatic section '{self.doc.varying_users(n)[0]}'")
        with self.doc.edit("Delete section"):
            if n in self.doc.model.nonprismatic:
                del self.doc.model.nonprismatic[n]
            else:
                del self.doc.model.sections[n]
            self.doc.section_shapes.pop(n, None)
        self.refresh()


class ShellSectionDialog(QDialog):
    def __init__(self, doc, ss, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Shell Section")
        fl = QFormLayout(self)
        self.name = QLineEdit(ss.name if ss else "SLAB1")
        self.mat = QComboBox()
        self.mat.addItems(list(doc.model.materials))
        if ss:
            self.mat.setCurrentText(ss.material)
        self.t = SciEdit(ss.thickness if ss else GU.from_default(doc.model, 0.15, 0, 1))
        fl.addRow("Name", self.name)
        fl.addRow("Material", self.mat)
        fl.addRow(f"Thickness ({DD.unit_labels(doc.model)['length']})", self.t)
        self.kind = QComboBox()
        self.kind.addItem("Thin (Kirchhoff, no shear deformation)", "thin")
        self.kind.addItem("Thick (Mindlin, with shear deformation)", "thick")
        self.kind.setCurrentIndex(1 if ss and ss.shell_type == "thick" else 0)
        fl.addRow("Type", self.kind)
        info = QLabel("Four-node shell element (bending + membrane). Thin: DKQ. Thick: MITC4.")
        info.setStyleSheet("color:#607080")
        info.setWordWrap(True)
        fl.addRow(info)
        fl.addRow(buttons(self))


class ShellSectionsDialog(DefineListDialog):
    title = "Define Shell Sections (slabs, walls)"

    def names(self):
        return list(self.doc.model.shell_sections)

    def describe(self, name):
        s = self.doc.model.shell_sections.get(name)
        unit = DD.unit_labels(self.doc.model)["length"]
        return (f"Material: {s.material}\nThickness: {s.thickness:g} {unit}\nType: {s.shell_type}\n"
                f"Shells using it: {self.doc.shell_section_users(name)}") if s else ""

    def _edit(self, ss, old=None):
        if not self.doc.model.materials:
            return warn(self, "Define a material first")
        d = ShellSectionDialog(self.doc, ss, self)
        if d.exec() != QDialog.Accepted:
            return
        name = d.name.text().strip()
        if not name:
            return warn(self, "The name cannot be empty")
        if name != old and name in self.doc.model.shell_sections:
            return warn(self, f"Section '{name}' already exists")
        with self.doc.edit("Shell section"):
            if old and old != name:
                self.doc.rename_shell_section(old, name)
            self.doc.model.add_shell_section(name, d.mat.currentText(), d.t.value(),
                                             d.kind.currentData())
        self.refresh(name)

    def add(self):
        self._edit(None)

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.shell_sections[n], n)

    def copy(self):
        n = self.current()
        if n:
            import copy as _c
            s = _c.copy(self.doc.model.shell_sections[n])
            s.name = n + "_copy"
            self._edit(s)

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.shell_section_users(n):
            return warn(self, f"Section '{n}' is in use")
        with self.doc.edit("Delete shell section"):
            del self.doc.model.shell_sections[n]
        self.refresh()


# ---------------------------------------------------------------------------
# Link / support properties
# ---------------------------------------------------------------------------
class LinkPropertyDialog(QDialog):
    """Link property: type (Linear, Gap, Hook), active degrees of freedom, effective stiffness
    and damping, nonlinear stiffness and opening, shear spring distances."""

    KINDS = (("linear", "Linear"), ("gap", "Gap (compression only)"), ("hook", "Hook (tension only)"),
             ("multilinear_elastic", "MultiLinear Elastic"))

    def __init__(self, u: Dict[str, str], prop: Optional[LinkProperty], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Link/Support Property")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        self.name = QLineEdit(prop.name if prop else "LIN1")
        fl.addRow("Name", self.name)
        self.kind = QComboBox()
        for key, label in self.KINDS:
            self.kind.addItem(label, key)
        self.kind.setCurrentIndex([k for k, _ in self.KINDS].index(prop.kind if prop else "linear"))
        fl.addRow("Link type", self.kind)
        lay.addLayout(fl)
        g = QGridLayout()
        for c, t in enumerate(("Direction", "Active", "Stiffness Ke", "Damping Ce", "Nonlinear",
                               "Nonlinear k", f"Opening dis ({u['length']}, rad)",
                               "Multilinear curve: d f; d f; ...")):
            g.addWidget(QLabel(f"<b>{t}</b>"), 0, c)
        self.active, self.ke, self.ce, self.nl, self.k, self.dis = [], [], [], [], [], []
        self.curve = []
        for k, n in enumerate(LINK_DOF_NAMES):
            unit = u["per_length"] if k < 3 else u["rotational"]
            g.addWidget(QLabel(f"{n} ({unit})"), k + 1, 0)
            cb = QCheckBox()
            cb.setChecked(prop.dofs[k] if prop else k == 0)
            ke = SciEdit(prop.ke[k] if prop else 0.0)
            ce = SciEdit(prop.ce[k] if prop else 0.0)
            nl = QCheckBox()
            nl.setChecked(prop.nonlinear[k] if prop else False)
            kn = SciEdit(prop.k[k] if prop else 0.0)
            dis = SciEdit(prop.dis[k] if prop else 0.0)
            cv = QLineEdit("; ".join(f"{a:g} {b:g}" for a, b in prop.curves[k]) if prop else "")
            cv.setMinimumWidth(220)
            for c, w in enumerate((cb, ke, ce, nl, kn, dis, cv)):
                g.addWidget(w, k + 1, c + 1)
            self.active.append(cb); self.ke.append(ke); self.ce.append(ce)
            self.nl.append(nl); self.k.append(kn); self.dis.append(dis); self.curve.append(cv)
        lay.addLayout(g)
        fl2 = QFormLayout()
        self.dj2 = SciEdit(prop.dj2 if prop else 0.0)
        self.dj3 = SciEdit(prop.dj3 if prop else 0.0)
        fl2.addRow(f"Distance from end j to U2 shear spring, dj2 ({u['length']})", self.dj2)
        fl2.addRow(f"Distance from end j to U3 shear spring, dj3 ({u['length']})", self.dj3)
        lay.addLayout(fl2)
        info = QLabel("Six independent springs in the link local axes (axis 1 from joint i to j; "
                      "one-joint and zero-length links: axis 1 = +Z, axis 2 = +X). Inactive "
                      "directions carry no force. Linear load cases use Ke for every direction; "
                      "nonlinear static cases use the gap / hook law with k and dis, or the "
                      "multilinear curve (deformation force pairs including 0 0), for the "
                      "directions marked Nonlinear. Damping is stored but not used yet.")
        info.setStyleSheet("color:#607080")
        info.setWordWrap(True)
        lay.addWidget(info)
        lay.addWidget(buttons(self))
        self.kind.currentIndexChanged.connect(self._update)
        self._update()

    def _update(self):
        kind = self.kind.currentData()
        for w in self.nl:
            w.setEnabled(kind != "linear")
        for w in self.k + self.dis:
            w.setEnabled(kind in ("gap", "hook"))
        for w in self.curve:
            w.setEnabled(kind == "multilinear_elastic")

    @staticmethod
    def _parse_curve(text: str, dof: str):
        pts = []
        for chunk in text.replace(",", " ").split(";"):
            if chunk.strip():
                v = chunk.split()
                if len(v) != 2:
                    raise ValueError(f"Curve for {dof}: write points as 'd f; d f; ...'")
                pts.append((float(v[0]), float(v[1])))
        return tuple(pts)

    def values(self) -> dict:
        """Raises ValueError for a curve that cannot be read."""
        kind = self.kind.currentData()
        nl = tuple(cb.isChecked() and kind != "linear" for cb in self.nl)
        ml = kind == "multilinear_elastic"
        curves = tuple(self._parse_curve(w.text(), n) if ml and on else ()
                       for w, n, on in zip(self.curve, LINK_DOF_NAMES, nl))
        return {"dofs": tuple(cb.isChecked() for cb in self.active),
                "ke": tuple(w.value() for w in self.ke), "ce": tuple(w.value() for w in self.ce),
                "dj2": self.dj2.value(), "dj3": self.dj3.value(), "kind": kind, "nonlinear": nl,
                "k": tuple(w.value() if kind in ("gap", "hook") else 0.0 for w in self.k),
                "dis": tuple(w.value() if kind in ("gap", "hook") else 0.0 for w in self.dis),
                "curves": curves}


class LinkPropertiesDialog(DefineListDialog):
    title = "Define Link/Support Properties"

    def names(self):
        return list(self.doc.model.link_properties)

    def describe(self, name):
        p = self.doc.model.link_properties.get(name)
        if not p:
            return ""
        act = ", ".join(f"{n} = {k:g}" for n, a, k in zip(LINK_DOF_NAMES, p.dofs, p.ke) if a)
        return (f"Type: {p.kind}\nActive: {act or 'none'}\ndj2 = {p.dj2:g}, dj3 = {p.dj3:g}\n"
                f"Links using it: {self.doc.link_property_users(name)}")

    def _edit(self, prop, old=None):
        d = LinkPropertyDialog(DD.load_units(self.doc.model), prop, self)
        if d.exec() != QDialog.Accepted:
            return
        name = d.name.text().strip()
        if not name:
            return warn(self, "The name cannot be empty")
        if name != old and name in self.doc.model.link_properties:
            return warn(self, f"Link property '{name}' already exists")
        try:
            vals = d.values()
            LinkProperty(name, **vals).check()
        except ValueError as exc:
            return warn(self, str(exc))
        with self.doc.edit("Link property"):
            if old and old != name:
                self.doc.rename_link_property(old, name)
            self.doc.model.add_link_property(name, **vals)
        self.refresh(name)

    def add(self):
        self._edit(None)

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.link_properties[n], n)

    def copy(self):
        n = self.current()
        if n:
            import copy as _c
            p = _c.copy(self.doc.model.link_properties[n])
            p.name = n + "_copy"
            self._edit(p)

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.link_property_users(n):
            return warn(self, f"Link property '{n}' is in use")
        with self.doc.edit("Delete link property"):
            del self.doc.model.link_properties[n]
        self.refresh()


class GroupsDialog(DefineListDialog):
    """Define > Groups: add a group from the current selection, rename, copy,
    delete. Groups only organise the model; they do not change the analysis."""

    title = "Define Groups"

    def names(self):
        return list(self.doc.model.groups)

    def describe(self, name):
        g = self.doc.model.groups.get(name)
        if not g:
            return ""
        return (f"Nodes: {len(g.nodes)}\nFrames: {len(g.frames)}\nShells: {len(g.shells)}\n"
                f"Links: {len(g.links)}")

    def _ask_name(self, title, default):
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, title, "Group name:", text=default)
        return name.strip() if ok else None

    def add(self):
        name = self._ask_name("Add Group", self.doc.next_name("GROUP", self.doc.model.groups))
        if not name:
            return
        if name in self.doc.model.groups:
            return warn(self, f"Group '{name}' already exists")
        sel = self.doc.selection
        try:
            with self.doc.edit("Add group"):
                self.doc.model.add_group(name, *[natsorted(n for k, n in sel if k == kind)
                                                 for kind in ("node", "frame", "shell", "link")])
        except (ValueError, KeyError) as exc:
            return warn(self, str(exc))
        self.refresh(name)

    def modify(self):
        old = self.current()
        if not old:
            return
        name = self._ask_name("Rename Group", old)
        if not name or name == old:
            return
        if name in self.doc.model.groups or name.upper() == "ALL":
            return warn(self, f"Group name '{name}' is not available")
        with self.doc.edit("Rename group"):
            self.doc.rename_group(old, name)
        self.refresh(name)

    def copy(self):
        n = self.current()
        if not n:
            return
        g = self.doc.model.groups[n]
        name = self._ask_name("Copy Group", n + "_copy")
        if not name:
            return
        if name in self.doc.model.groups:
            return warn(self, f"Group '{name}' already exists")
        try:
            with self.doc.edit("Copy group"):
                self.doc.model.add_group(name, g.nodes, g.frames, g.shells, g.links)
        except (ValueError, KeyError) as exc:
            return warn(self, str(exc))
        self.refresh(name)

    def delete(self):
        n = self.current()
        if not n:
            return
        with self.doc.edit("Delete group"):
            del self.doc.model.groups[n]
        self.refresh()


class GroupAssignDialog(QDialog):
    """Assign > Assign to Group: add the selected objects to a group, or remove them."""

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign to Group")
        lay = QFormLayout(self)
        self.group = QComboBox()
        self.group.addItems(list(doc.model.groups))
        lay.addRow("Group", self.group)
        self.remove = QCheckBox("Remove the selected objects from the group")
        lay.addRow(self.remove)
        lay.addRow(buttons(self))


class GroupSelectDialog(QDialog):
    """Select > Select Group: select every object of the chosen groups."""

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Groups")
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.addItems(list(doc.model.groups))
        lay.addWidget(self.list)
        lay.addWidget(buttons(self))

    def groups(self) -> List[str]:
        return [it.text() for it in self.list.selectedItems()]


class LinkAssignDialog(QDialog):
    """Choose a link property and axis angle (one-joint links on the selected nodes, or a
    two-joint link between two selected nodes)."""

    def __init__(self, doc: Document, title: str, allow_none: bool, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        fl = QFormLayout(self)
        self.prop = QComboBox()
        if allow_none:
            self.prop.addItem("None (remove one-joint links)", None)
        for n in doc.model.link_properties:
            self.prop.addItem(n, n)
        if allow_none and doc.model.link_properties:
            self.prop.setCurrentIndex(1)
        self.angle = num(0.0, -360, 360, 2, 15)
        fl.addRow("Link property", self.prop)
        fl.addRow("Axis angle (degrees)", self.angle)
        fl.addRow(buttons(self))


# ---------------------------------------------------------------------------
# Load cases, combinations
# ---------------------------------------------------------------------------
class LoadCasesDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.doc = main.doc
        self.setWindowTitle("Define Load Cases")
        self.resize(760, 340)
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Load case name", "Self-weight multiplier",
                                              "Analysis type", "Initial case (nonlinear)",
                                              "Load steps (nonlinear)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        self._orig = []
        for c in self.doc.model.load_cases.values():
            kind = {"p_delta": "nonlinear_pdelta", "large": "nonlinear_large"}.get(c.geometry,
                                                                                  c.analysis)
            self._add(c.name, c.self_weight, c.name, kind, c.initial_case, c.n_steps)
        h = QHBoxLayout()
        b1 = QPushButton("Add")
        b1.clicked.connect(lambda: self._add(self._new_name(), 0.0, None))
        b2 = QPushButton("Delete")
        b2.clicked.connect(self._remove)
        h.addWidget(b1); h.addWidget(b2); h.addStretch(1)
        lay.addLayout(h)
        tip = QLabel("Usually set a multiplier of 1 for the dead load (DEAD) to include the self weight "
                     "of beams, columns and slabs; set 0 for the other cases. Nonlinear static cases "
                     "use the nonlinear laws of the links and the frame tension / compression "
                     "limits, optionally with P-Delta or large displacements (frames only), "
                     "and can continue from the end state of "
                     "another nonlinear case (Initial case; empty = unstressed).")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#607080")
        lay.addWidget(tip)
        lay.addWidget(buttons(self))

    def _new_name(self):
        k = self.table.rowCount() + 1
        names = {self.table.item(r, 0).text() for r in range(self.table.rowCount())}
        while f"TH{k}" in names:
            k += 1
        return f"TH{k}"

    ANALYSES = (("linear", "Linear Static"), ("nonlinear_static", "Nonlinear Static"),
                ("nonlinear_pdelta", "Nonlinear Static + P-Delta"),
                ("nonlinear_large", "Nonlinear Static + P-Delta + Large Displacements"))

    def _add(self, name, sw, orig, analysis="linear", initial=None, n_steps=10):
        r = self.table.rowCount()
        self.table.insertRow(r)
        it = QTableWidgetItem(name)
        it.setData(Qt.UserRole, orig)
        self.table.setItem(r, 0, it)
        self.table.setItem(r, 1, QTableWidgetItem(f"{sw:g}"))
        cb = QComboBox()
        for key, label in self.ANALYSES:
            cb.addItem(label, key)
        cb.setCurrentIndex([k for k, _ in self.ANALYSES].index(analysis))
        self.table.setCellWidget(r, 2, cb)
        self.table.setItem(r, 3, QTableWidgetItem(initial or ""))
        self.table.setItem(r, 4, QTableWidgetItem(str(n_steps)))

    def _remove(self):
        r = self.table.currentRow()
        if r < 0:
            return
        orig = self.table.item(r, 0).data(Qt.UserRole)
        if orig and self.doc.case_users(orig):
            return warn(self, f"'{orig}' is used in: {', '.join(self.doc.case_users(orig))}")
        self.table.removeRow(r)

    def accept(self):
        rows = []
        for r in range(self.table.rowCount()):
            name = self.table.item(r, 0).text().strip()
            try:
                sw = DD.parse_number(self.table.item(r, 1).text())
            except ValueError:
                return warn(self, f"Invalid factor for '{name}'")
            if not name:
                return warn(self, "The load case name cannot be empty")
            analysis = self.table.cellWidget(r, 2).currentData()
            geometry = {"nonlinear_pdelta": "p_delta",
                        "nonlinear_large": "large"}.get(analysis, "none")
            if geometry != "none":
                analysis = "nonlinear_static"
            initial = self.table.item(r, 3).text().strip() or None
            try:
                n_steps = int(self.table.item(r, 4).text())
            except ValueError:
                return warn(self, f"Invalid number of load steps for '{name}'")
            if analysis == "linear":
                initial = None
            rows.append((name, sw, self.table.item(r, 0).data(Qt.UserRole),
                         analysis, initial, n_steps, geometry))
        names = [r[0] for r in rows]
        if len(set(names)) != len(names):
            return warn(self, "Duplicate load case name")
        if set(names) & {*self.doc.model.combinations, *self.doc.model.spectrum_cases}:
            return warn(self, "The load case name is the same as the name of a combination or response spectrum case")
        from ..model import LoadCase
        renamed = {r[2]: r[0] for r in rows if r[2]}
        old = self.doc.model.load_cases
        # an initial case that was not touched follows the case it means, also when two cases swap their names
        rows = [(n, sw, o, a, renamed.get(i, i) if i not in names or (o in old and i == old[o].initial_case) else i, st, g)
                for n, sw, o, a, i, st, g in rows]
        for name, sw, orig, analysis, initial, n_steps, geometry in rows:
            if initial is not None and initial not in names:
                return warn(self, f"Load case '{name}': initial case '{initial}' does not exist")
            try:
                LoadCase(name, sw, analysis=analysis, initial_case=initial, n_steps=n_steps,
                         geometry=geometry).check()
            except ValueError as exc:
                return warn(self, str(exc))
        m = self.doc.model
        with self.doc.edit("Load cases"):
            keep = {r[2] for r in rows if r[2]}
            for old in list(m.load_cases):
                if old not in keep:
                    del m.load_cases[old]
            self.doc.rename_cases({r[2]: r[0] for r in rows if r[2]})
            for name, sw, orig, analysis, initial, n_steps, geometry in rows:
                if name not in m.load_cases:
                    m.add_load_case(name, sw)
                lc = m.load_cases[name]
                lc.self_weight, lc.analysis, lc.n_steps = sw, analysis, n_steps
                lc.initial_case = initial
                lc.geometry = geometry
            # keep the order of the table
            m.load_cases = {n: m.load_cases[n] for n in names}
        super().accept()


class ComboEditDialog(QDialog):
    def __init__(self, doc, combo, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Load Combination")
        self.resize(460, 380)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.name = QLineEdit(combo.name if combo else "TOHOP1")
        self.kind = QComboBox()
        self.kind.addItem("Linear add", "linear")
        self.kind.addItem("Envelope (Max, Min)", "envelope")
        if combo and combo.kind == "envelope":
            self.kind.setCurrentIndex(1)
        fl.addRow("Combination name", self.name)
        fl.addRow("Type", self.kind)
        self.basis = QComboBox()
        for key, label in DD.BASIS_LABELS.items():
            self.basis.addItem(label, key)
        self.basis.setCurrentIndex(list(DD.BASIS_LABELS).index(combo.basis if combo else None))
        self.basis.setToolTip("Which code the load factors come from. The member checks only use "
                              "combinations of the same system.")
        fl.addRow("Design basis", self.basis)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Case / combination", "Factor"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        self.choices = [*doc.model.load_cases, *doc.model.spectrum_cases] + [c for c in doc.model.combinations
                                                     if not combo or c != combo.name]
        for k, v in (combo.factors.items() if combo else []):
            self._add(k, v)
        if not combo:
            for c in self.choices[:2]:
                self._add(c, 1.0)
        h = QHBoxLayout()
        b1 = QPushButton("Add row")
        b1.clicked.connect(lambda: self._add(self.choices[0] if self.choices else "", 1.0))
        b2 = QPushButton("Delete row")
        b2.clicked.connect(lambda: self.table.removeRow(self.table.currentRow()))
        h.addWidget(b1); h.addWidget(b2); h.addStretch(1)
        lay.addLayout(h)
        lay.addWidget(buttons(self))

    def _add(self, case, factor):
        r = self.table.rowCount()
        self.table.insertRow(r)
        cb = QComboBox()
        cb.addItems(self.choices)
        cb.setCurrentText(case)
        self.table.setCellWidget(r, 0, cb)
        self.table.setCellWidget(r, 1, SciEdit(factor))      # keeps every digit of a generated factor

    def factors(self) -> Dict[str, float]:
        out = {}
        for r in range(self.table.rowCount()):
            k = self.table.cellWidget(r, 0).currentText()
            if k:
                out[k] = out.get(k, 0.0) + self.table.cellWidget(r, 1).value()
        return out


class Tcvn2737Dialog(QDialog):
    """Define > Load Combinations > TCVN 2737:2023: load types and factors of the load cases, and the
    generated combinations."""

    TYPES = {None: "Not in the combinations", "permanent": "Permanent", "long_term": "Long-term",
             "short_term": "Short-term", "special": "Special"}

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Load Combinations to TCVN 2737:2023")
        self.resize(1060, 420)
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["Load case", "Usual loads", "Load type", "Load factor γf",
                                              "γf if favourable", "Reduced / full value", "One at a time in group"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        for lc in doc.model.load_cases.values():
            self._add(lc)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.gamma_n = QComboBox()
        self.gamma_n.setEditable(True)
        self.gamma_n.setToolTip("Smallest values of Table H.1. At least 1.2 for buildings above 250 m and roof spans above 120 m.")
        for c, v in TCVN2737.GAMMA_N.items():
            self.gamma_n.addItem(f"{v:.2f} (class {c})", v)
        self.gamma_n.setCurrentIndex(self.gamma_n.findData(1.0))
        fl.addRow("Importance factor γn", self.gamma_n)
        self.favourable = QCheckBox("Also with favourable permanent loads (7.3)")
        self.sls = QCheckBox("Also serviceability combinations (factors γf = γn = 1, not for the member checks)")
        for b in (self.favourable, self.sls):
            b.setChecked(True)
            fl.addRow(b)
        lay.addWidget(hint_label(
            "γn is used here only and not again in the member checks. Cases of the same group, for example the wind "
            "directions, never act together. The factors for several cranes (9.18) and the area reductions of floor loads "
            "(6.7, 6.8) are not applied: include them in the loads. Earthquake combinations are not covered. "
            "Combinations TCVN-... of an earlier run are replaced."))
        lay.addWidget(buttons(self, "Generate"))

    def _add(self, lc) -> None:
        r, a = self.table.rowCount(), lc.action
        self.table.insertRow(r)
        it = QTableWidgetItem(lc.name)
        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        self.table.setItem(r, 0, it)
        kind = QComboBox()
        kind.addItem("Choose...")
        kind.addItems(list(TCVN2737.LOAD_KINDS))
        for k, (_, clause) in enumerate(TCVN2737.LOAD_KINDS.values()):
            kind.setItemData(k + 1, clause, Qt.ToolTipRole)
        self.table.setCellWidget(r, 1, kind)
        types = QComboBox()
        for key, label in self.TYPES.items():
            types.addItem(label, key)
        self.table.setCellWidget(r, 2, types)
        for c in (3, 4, 5):
            self.table.setCellWidget(r, c, OptionalEdit(None, ""))
        self.table.setCellWidget(r, 6, QLineEdit())
        self._show(r, a)
        kind.activated.connect(lambda k, r=r, w=kind: k and self._show(r, TCVN2737.LOAD_KINDS[w.currentText()][0]))

    def _show(self, r: int, a: Optional[LoadAction]) -> None:
        types = self.table.cellWidget(r, 2)
        types.setCurrentIndex(types.findData(a.type if a else None))
        for c, v in ((3, a and a.gamma_f), (4, a.gamma_fav if a and a.type == "permanent" else None),
                     (5, a and a.reduced)):
            self.table.cellWidget(r, c).setValue(v)
        self.table.cellWidget(r, 6).setText((a.group if a else None) or "")

    def actions(self) -> Dict[str, Optional[LoadAction]]:
        out = {}
        for r in range(self.table.rowCount()):
            name, kind = self.table.item(r, 0).text(), self.table.cellWidget(r, 2).currentData()
            if kind is None:
                out[name] = None
                continue
            try:
                gf, fav, red = (self.table.cellWidget(r, c).value() for c in (3, 4, 5))
            except ValueError:
                raise ValueError(f"Load case '{name}': the factors must be numbers") from None
            old = self.doc.model.load_cases[name].action or LoadAction(kind, 1.0)
            out[name] = LoadAction(kind, gf, old.gamma_fav if fav is None else fav,
                                   self.table.cellWidget(r, 6).text(), red).check(name)
        return out

    def settings(self) -> "TCVN2737.CombinationSettings":
        text = self.gamma_n.currentText().split("(")[0]
        try:
            gn = DD.parse_number(text)
        except ValueError:
            raise ValueError(f"The importance factor '{text.strip()}' is not a number") from None
        return TCVN2737.CombinationSettings(gn, self.favourable.isChecked(), self.sls.isChecked()).check()

    def accept(self):
        import copy
        try:
            actions, settings = self.actions(), self.settings()
            trial = copy.deepcopy(self.doc.model)               # nothing changes if this is refused
            for name, a in actions.items():
                trial.set_load_action(name, a)
            self.written = TCVN2737.replace_combinations(trial, settings)
        except ValueError as exc:
            return warn(self, str(exc))
        with self.doc.edit("Load combinations to TCVN 2737:2023"):
            for name, a in actions.items():
                self.doc.model.set_load_action(name, a)
            TCVN2737.replace_combinations(self.doc.model, settings)
        super().accept()


class _ActionsDialog(QDialog):
    """Define > Load Combinations > EN 1990 / ASCE 7-16: load types of the load cases, and the generated combinations."""

    code = ""                           # name in the title and in the undo list
    rules = None                        # module of the generator
    attribute = ""                      # field of LoadCase, set by Model.set_<attribute>
    types: Dict[Optional[str], str] = {}
    columns: Tuple[str, ...] = ()       # headers of the columns between the load type and the group
    note = ""

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle(f"Load Combinations to {self.code}")
        self.resize(980, 600)
        lay = QVBoxLayout(self)
        headers = ["Load case", "Usual loads", "Load type", *self.columns, "One at a time in group"]
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        for lc in doc.model.load_cases.values():
            self._add(lc)
        self.form = QFormLayout()
        lay.addLayout(self.form)
        self.build_settings()
        lay.addWidget(hint_label(self.note))
        lay.addWidget(buttons(self, "Generate"))

    def build_settings(self) -> None:
        """Add the widgets of the settings to self.form."""

    def settings(self):
        return self.rules.CombinationSettings()

    def _add(self, lc) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        it = QTableWidgetItem(lc.name)
        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        self.table.setItem(r, 0, it)
        kind = QComboBox()
        kind.addItem("Choose...")
        for k, (label, (_, clause)) in enumerate(self.rules.LOAD_KINDS.items()):
            kind.addItem(label)
            kind.setItemData(k + 1, clause, Qt.ToolTipRole)
        self.table.setCellWidget(r, 1, kind)
        types = QComboBox()
        for key, label in self.types.items():
            types.addItem(label, key)
        self.table.setCellWidget(r, 2, types)
        for c in range(len(self.columns)):
            self.table.setCellWidget(r, 3 + c, OptionalEdit(None, ""))
        self.table.setCellWidget(r, 3 + len(self.columns), QLineEdit())
        self._show(r, getattr(lc, self.attribute))
        kind.activated.connect(lambda k, r=r, w=kind: k and self._show(r, self.rules.LOAD_KINDS[w.currentText()][0]))

    def _show(self, r: int, a) -> None:
        types = self.table.cellWidget(r, 2)
        types.setCurrentIndex(types.findData(a.type if a else None))
        for c, v in enumerate(self.values_of(a) if a else [None] * len(self.columns)):
            self.table.cellWidget(r, 3 + c).setValue(v)
        self.table.cellWidget(r, 3 + len(self.columns)).setText((a.group if a else None) or "")

    def values_of(self, action) -> List[Optional[float]]:
        """The numbers of an action in the order of the columns."""
        raise NotImplementedError

    def make(self, case: str, kind: str, values: List[Optional[float]], group: str):
        """The action of one row."""
        raise NotImplementedError

    def actions(self) -> Dict[str, object]:
        out: Dict[str, object] = {}
        for r in range(self.table.rowCount()):
            name, kind = self.table.item(r, 0).text(), self.table.cellWidget(r, 2).currentData()
            if kind is None:
                out[name] = None
                continue
            try:
                values = [self.table.cellWidget(r, 3 + c).value() for c in range(len(self.columns))]
            except ValueError:
                raise ValueError(f"Load case '{name}': the factors must be numbers") from None
            out[name] = self.make(name, kind, values, self.table.cellWidget(r, 3 + len(self.columns)).text()).check(name)
        return out

    def _write(self, model, actions, settings):
        for name, a in actions.items():
            getattr(model, f"set_{self.attribute}")(name, a)
        return self.rules.replace_combinations(model, settings)

    def accept(self):
        import copy
        try:
            actions, settings = self.actions(), self.settings()
            self.written = self._write(copy.deepcopy(self.doc.model), actions, settings)    # nothing changes if this is refused
        except ValueError as exc:
            return warn(self, str(exc))
        with self.doc.edit(f"Load combinations to {self.code}"):
            self._write(self.doc.model, actions, settings)
        super().accept()


class En1990Dialog(_ActionsDialog):
    code, rules, attribute = "EN 1990", EN1990, "action_en1990"
    types = {None: "Not in the combinations", "permanent": "Permanent", "imposed": "Imposed", "roof": "Imposed on a roof (H)",
             "snow": "Snow", "wind": "Wind", "other": "Other variable"}
    columns = ("ψ0", "ψ1", "ψ2")
    note = ("Recommended values of EN 1990; change them where the National Annex gives others. Cases of the same group, for example the wind "
            "directions, never act together. Imposed loads on roofs do not act together with snow or wind. Not covered: equilibrium "
            "(EQU), foundations, accidental and earthquake combinations. Combinations EN-... of an earlier run are replaced.")

    def build_settings(self) -> None:
        self.expression = QComboBox()
        self.expression.addItem("(6.10)", "6.10")
        self.expression.addItem("Less favourable of (6.10a) and (6.10b)", "6.10a/b")
        self.form.addRow("Expression", self.expression)
        d = EN1990.CombinationSettings()
        self.factors = {}
        for key, label in (("gamma_g_sup", "γG,sup, unfavourable permanent"), ("gamma_g_inf", "γG,inf, favourable permanent"),
                           ("gamma_q", "γQ, variable"), ("xi", "ξ, only in (6.10b)")):
            self.factors[key] = OptionalEdit(getattr(d, key), "")
            self.form.addRow(label, self.factors[key])
        self.favourable = QCheckBox("Also with favourable permanent loads")
        self.sls = QCheckBox("Also serviceability combinations: characteristic, frequent, quasi-permanent (not for the member checks)")
        for b in (self.favourable, self.sls):
            b.setChecked(True)
            self.form.addRow(b)

    def settings(self):
        values = {}
        for key, w in self.factors.items():
            try:
                values[key] = w.value()
            except ValueError:
                values[key] = None
            if values[key] is None:
                raise ValueError(f"{self.form.labelForField(w).text()}: give a number")
        return EN1990.CombinationSettings(self.expression.currentData(), **values, favourable=self.favourable.isChecked(),
                                          serviceability=self.sls.isChecked()).check()

    def values_of(self, action):
        return [None] * 3 if action.type == "permanent" else [action.psi0, action.psi1, action.psi2]

    def make(self, case, kind, values, group):
        if kind == "permanent":
            return ActionEN1990(kind, group=group)
        if None in values:
            raise ValueError(f"Load case '{case}': a variable load needs ψ0, ψ1 and ψ2")
        return ActionEN1990(kind, *values, group=group)


class Asce7Dialog(_ActionsDialog):
    code, rules, attribute = "ASCE 7-16", ASCE7, "action_asce7"
    types = {None: "Not in the combinations", "dead": "Dead D", "live": "Live L", "roof_live": "Roof live Lr", "snow": "Snow S",
             "rain": "Rain R", "wind": "Wind W"}
    columns = ("Factor on L in 3 and 4",)
    note = ("Strength design, ASCE 7-16 2.3.1, combinations 1 to 5. The factor on L in combinations 3 and 4 is 1.0, or 0.5 for live loads up to "
            "100 psf (4.79 kPa) that are not garages or public assembly (Exception 1). Wind is the strength level load. Cases of the same "
            "group, for example the wind directions, never act together. Not covered: earthquake, soil, fluids, flood, ice, self-straining. "
            "Combinations ASCE-U... of an earlier run are replaced.")

    def values_of(self, action):
        return [action.live_factor if action.type == "live" else None]

    def make(self, case, kind, values, group):
        return ActionASCE7(kind, group, 1.0 if values[0] is None else values[0])


class CombinationsDialog(DefineListDialog):
    title = "Define Load Combinations"

    def __init__(self, main, parent=None):
        super().__init__(main, parent)
        b = QPushButton("TCVN 2737:2023...")
        b.setToolTip("Write the combinations of TCVN 2737:2023 from the types of the load cases")
        b.clicked.connect(self.generate)
        self.buttons.insertWidget(4, b)
        for k, dialog in enumerate((En1990Dialog, Asce7Dialog)):
            b = QPushButton(f"{dialog.code}...")
            b.setToolTip(f"Write the combinations of {dialog.code} from the types of the load cases")
            b.clicked.connect(lambda _=False, dialog=dialog: self.generate(dialog=dialog))
            self.buttons.insertWidget(5 + k, b)

    def generate(self, _=False, dialog=Tcvn2737Dialog):
        if not self.doc.model.load_cases:
            return warn(self, "Define a load case first")
        d = dialog(self.doc, self)
        if d.exec() == QDialog.Accepted:
            self.refresh(d.written[0].name)

    def names(self):
        return list(self.doc.model.combinations)

    def describe(self, name):
        c = self.doc.model.combinations.get(name)
        if not c:
            return ""
        kind = "Linear add" if c.kind == "linear" else "Envelope"
        return (f"{kind}\nDesign: {DD.BASIS_LABELS[c.basis]}\n"
                + "\n".join(f"{v:g} x {k}" for k, v in c.factors.items()))

    def _edit(self, combo, old=None):
        if not self.doc.model.load_cases:
            return warn(self, "Define a load case first")
        d = ComboEditDialog(self.doc, combo, self)
        if d.exec() != QDialog.Accepted:
            return
        name = d.name.text().strip()
        try:
            f = d.factors()
        except ValueError:
            return warn(self, "Every factor must be a number")
        if not name or not f:
            return warn(self, "A combination name and at least one component are required")
        if name != old and any(name in t for t in (self.doc.model.combinations, self.doc.model.load_cases,
                                                self.doc.model.spectrum_cases)):
            return warn(self, f"The name '{name}' is already used")
        with self.doc.edit("Combination"):
            if old and old != name:
                self.doc.rename_case(old, name)
            self.doc.model.add_combination(name, f, d.kind.currentData(),
                                           d.basis.currentData())
        self.refresh(name)

    def add(self):
        self._edit(None)

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.combinations[n], n)

    def copy(self):
        n = self.current()
        if n:
            import copy as _c
            c = _c.deepcopy(self.doc.model.combinations[n])
            c.name = n + "_copy"
            self._edit(c)

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.case_users(n):
            return warn(self, f"'{n}' is used in: {', '.join(self.doc.case_users(n))}")
        with self.doc.edit("Delete combination"):
            del self.doc.model.combinations[n]
        self.refresh()


# ---------------------------------------------------------------------------
# Assign
# ---------------------------------------------------------------------------
class RestraintDialog(QDialog):
    def __init__(self, current=FREE, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Joint Restraints")
        lay = QVBoxLayout(self)
        box = QGroupBox("Restrained degrees of freedom (global)")
        g = QGridLayout(box)
        self.checks = []
        for k, n in enumerate(DOF_NAMES):
            c = QCheckBox({"UX": "Translation X", "UY": "Translation Y", "UZ": "Translation Z",
                           "RX": "Rotation about X", "RY": "Rotation about Y", "RZ": "Rotation about Z"}[n])
            c.setChecked(bool(current[k]))
            g.addWidget(c, k % 3, k // 3)
            self.checks.append(c)
        lay.addWidget(box)
        q = QHBoxLayout()
        for text, val in (("Fixed", FIXED), ("Pinned", PINNED),
                          ("Roller (Z)", (False, False, True, False, False, False)),
                          ("Free", FREE)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, v=val: self._set(v))
            q.addWidget(b)
        lay.addWidget(QLabel("Quick set:"))
        lay.addLayout(q)
        lay.addWidget(buttons(self))

    def _set(self, v):
        for c, b in zip(self.checks, v):
            c.setChecked(bool(b))

    def value(self):
        return tuple(c.isChecked() for c in self.checks)


class SpringDialog(QDialog):
    def __init__(self, u: Dict[str, str], current=(0.0,) * 6, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Joint Springs")
        fl = QFormLayout(self)
        self.vals = []
        for k, n in enumerate(DOF_NAMES):
            w = SciEdit(current[k])
            unit = u["per_length"] if k < 3 else u["rotational"]
            fl.addRow(f"{n} ({unit})", w)
            self.vals.append(w)
        fl.addRow(buttons(self))

    def value(self):
        return tuple(w.value() for w in self.vals)


class DistributedSpringDialog(QDialog):
    """Line springs on frames (kind="frame") or area springs on shells (kind="shell"):
    one stiffness per direction, 0 = no spring. Replaces the springs of the selected objects."""

    def __init__(self, u: Dict[str, str], kind: str, current: Dict[str, float], count: int, parent=None):
        super().__init__(parent)
        frame = kind == "frame"
        self.setWindowTitle("Assign Frame Line Springs" if frame else "Assign Area Springs")
        fl = QFormLayout(self)
        fl.addRow(QLabel(f"{count} {'frames' if frame else 'shells'} selected. Simple springs "
                         "resisting tension and compression;<br>lumped to the joints by tributary "
                         f"{'length' if frame else 'area'}. 0 = no spring."))
        unit = u["line_spring"] if frame else u["area_spring"]
        labels = {"1": "Local 1", "2": "Local 2", "3": "Local 3 (normal)" if not frame else "Local 3",
                  "X": "Global X", "Y": "Global Y", "Z": "Global Z"}
        self.vals = {}
        for d in ("1", "2", "3", "X", "Y", "Z"):
            w = SciEdit(current.get(d, 0.0))
            fl.addRow(f"{labels[d]} ({unit})", w)
            self.vals[d] = w
        fl.addRow(buttons(self))

    def value(self) -> Dict[str, float]:
        return {d: w.value() for d, w in self.vals.items()}


class PickNameDialog(QDialog):
    def __init__(self, title, label, names, current=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(label))
        self.list = QListWidget()
        self.list.addItems(list(names))
        items = self.list.findItems(current, Qt.MatchExactly) if current else []
        if items:
            self.list.setCurrentItem(items[0])
        elif self.list.count():
            self.list.setCurrentRow(0)
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        lay.addWidget(self.list)
        lay.addWidget(buttons(self))

    def value(self):
        it = self.list.currentItem()
        return it.text() if it else None


class ReleasesDialog(QDialog):
    def __init__(self, ri=FREE, rj=FREE, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Frame End Releases")
        lay = QVBoxLayout(self)
        g = QGridLayout()
        lay.addLayout(g)
        g.addWidget(QLabel("<b>End i</b>"), 0, 1)
        g.addWidget(QLabel("<b>End j</b>"), 0, 2)
        self.ci, self.cj = [], []
        for k, n in enumerate(FRAME_COMPONENTS):
            g.addWidget(QLabel(COMP_NAMES[n]), k + 1, 0)
            a, b = QCheckBox(), QCheckBox()
            a.setChecked(bool(ri[k])); b.setChecked(bool(rj[k]))
            g.addWidget(a, k + 1, 1); g.addWidget(b, k + 1, 2)
            self.ci.append(a); self.cj.append(b)
        h = QHBoxLayout()
        b1 = QPushButton("Pin both ends (M2, M3)")
        b1.clicked.connect(lambda: self._set((4, 5), (4, 5)))
        b2 = QPushButton("Clear all")
        b2.clicked.connect(lambda: self._set((), ()))
        h.addWidget(b1); h.addWidget(b2)
        lay.addLayout(h)
        lay.addWidget(buttons(self))

    def _set(self, ki, kj):
        for k in range(6):
            self.ci[k].setChecked(k in ki)
            self.cj[k].setChecked(k in kj)

    def value(self):
        return tuple(c.isChecked() for c in self.ci), tuple(c.isChecked() for c in self.cj)


class TCLimitsDialog(QDialog):
    """Assign > Frame > Tension/Compression Limits: limits on the axial force, used in
    nonlinear static cases only."""

    def __init__(self, compression=None, tension=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Frame Tension/Compression Limits")
        lay = QVBoxLayout(self)
        g = QGridLayout()
        lay.addLayout(g)
        self.cc, self.vc = QCheckBox("Compression limit"), SciEdit(compression or 0.0)
        self.ct, self.vt = QCheckBox("Tension limit"), SciEdit(tension or 0.0)
        self.cc.setChecked(compression is not None)
        self.ct.setChecked(tension is not None)
        for r, (c, v) in enumerate(((self.cc, self.vc), (self.ct, self.vt))):
            g.addWidget(c, r, 0); g.addWidget(v, r, 1)
        lay.addWidget(QLabel("Magnitudes (force units). Used in nonlinear static cases only."))
        lay.addWidget(buttons(self))

    def value(self):
        return (self.vc.value() if self.cc.isChecked() else None,
                self.vt.value() if self.ct.isChecked() else None)


class ModifiersDialog(QDialog):
    """Assign > Frame > Property Modifiers: factors on the section properties."""

    LABELS = ("Cross-section (axial) area", "Shear area in 2 direction", "Shear area in 3 direction",
              "Torsional constant", "Moment of inertia about 2 axis", "Moment of inertia about 3 axis",
              "Mass", "Weight")
    TITLE = "Frame Property Modifiers"
    HINT = ("Factors for the analysis only; the member checks use the unmodified section. "
            "Mass changes only the masses of the free vibration.")

    def __init__(self, current=(1.0,) * 8, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.TITLE)
        fl = QFormLayout(self)
        self.vals = [SciEdit(v) for v in current]
        for label, w in zip(self.LABELS, self.vals):
            fl.addRow(label, w)
        reset = QPushButton("Reset All to 1")
        reset.clicked.connect(self.reset)
        fl.addRow(reset)
        fl.addRow(hint_label(self.HINT))
        fl.addRow(buttons(self))

    def reset(self):
        for w in self.vals:
            w.setValue(1.0)

    def value(self):
        return tuple(w.value() for w in self.vals)


class OffsetDialog(QDialog):
    """Edit > Move, Edit > Paste: distances along the global axes."""

    def __init__(self, title: str, unit: str, note: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.d = [SciEdit(0.0) for _ in range(3)]
        for ax, w in zip("XYZ", self.d):
            fl.addRow(f"Change of {ax} ({unit})", w)
        lay.addWidget(hint_label(note))
        lay.addWidget(buttons(self))

    def values(self):
        return tuple(w.value() for w in self.d)


class ReplicateDialog(QDialog):
    """Edit > Replicate: copies along a line, around a vertical axis or mirrored in a vertical plane."""

    def __init__(self, unit: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Replicate")
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)

        def page(title):
            w = QWidget()
            self.tabs.addTab(w, title)
            return QFormLayout(w)

        def count():
            w = QSpinBox()
            w.setRange(1, 1000)
            return w

        fl = page("Linear")
        self.d = [SciEdit(0.0) for _ in range(3)]
        for ax, w in zip("XYZ", self.d):
            fl.addRow(f"Change of {ax} per copy ({unit})", w)
        self.n_linear = count()
        fl.addRow("Number of copies", self.n_linear)
        fl = page("Radial")
        self.centre = [SciEdit(0.0), SciEdit(0.0)]
        for ax, w in zip("XY", self.centre):
            fl.addRow(f"Vertical axis at {ax} ({unit})", w)
        self.angle = SciEdit(90.0)
        fl.addRow("Angle per copy (degrees)", self.angle)
        self.n_radial = count()
        fl.addRow("Number of copies", self.n_radial)
        fl = page("Mirror")
        self.plane = QComboBox()
        self.plane.addItems(["X = constant", "Y = constant"])
        self.position = SciEdit(0.0)
        fl.addRow("Mirror plane", self.plane)
        fl.addRow(f"Position of the plane ({unit})", self.position)
        lay.addWidget(hint_label(
            "Copies keep sections, releases, supports, springs, loads and design data. Where a copy meets a node "
            "that is already there, that node keeps its own supports, springs and loads. Copies of objects that are "
            "already there are skipped. Radial angles are counter-clockwise seen from above."))
        lay.addWidget(buttons(self))

    def motions(self):
        k = self.tabs.currentIndex()
        if k == 0:
            return TR.linear(*(w.value() for w in self.d), self.n_linear.value())
        if k == 1:
            return TR.radial(self.angle.value(), *(w.value() for w in self.centre), self.n_radial.value())
        return [TR.Motion.mirror("XY"[self.plane.currentIndex()], self.position.value())]


class NodeCoordinatesDialog(QDialog):
    """Edit > Node Coordinates. With several nodes, an empty field keeps the coordinate of each node."""

    def __init__(self, unit: str, nodes, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Node Coordinates")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Node {nodes[0].name}" if len(nodes) == 1 else f"{len(nodes)} nodes selected"))
        fl = QFormLayout()
        lay.addLayout(fl)
        self.nodes, self.w = nodes, []
        for k, ax in enumerate("XYZ"):
            v = {n.xyz[k] for n in nodes}
            w = OptionalEdit(v.pop() if len(v) == 1 else None, "not changed")
            fl.addRow(f"{ax} ({unit})", w)
            self.w.append(w)
        lay.addWidget(hint_label("Members stay attached to the nodes. A node placed on another node joins it."))
        lay.addWidget(buttons(self))

    def values(self):
        new = [w.value() for w in self.w]
        return {n.name: tuple(a if v is None else v for v, a in zip(new, n.xyz)) for n in self.nodes}


class SettlementDialog(QDialog):
    """Assign > Joint Loads > Support Settlement: imposed displacements of restrained joints."""

    def __init__(self, u: Dict[str, str], cases, current_case=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Support Settlement")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        fl.addRow("Load case", self.case)
        self.vals = []
        for k, n in enumerate(DOF_NAMES):
            w = SciEdit(0.0)
            fl.addRow(f"{n} ({u['length'] if k < 3 else 'rad'}) - in global axes", w)
            self.vals.append(w)
        hint = QLabel("Settlement downward: negative UZ. Only restrained directions can be displaced.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#607080")
        lay.addWidget(hint)
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))

    def values(self):
        return tuple(w.value() for w in self.vals)


class WallConnectionDialog(QDialog):
    """Assign > Frame > Connect to Wall: join frame ends over the frame depth to the wall they frame
    into, in the plane of the wall."""

    def __init__(self, wall_i=False, wall_j=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connect Frame to Wall")
        lay = QVBoxLayout(self)
        self.ci, self.cj = QCheckBox("Connect end i"), QCheckBox("Connect end j")
        self.ci.setChecked(wall_i)
        self.cj.setChecked(wall_j)
        lay.addWidget(self.ci)
        lay.addWidget(self.cj)
        note = QLabel("The end is joined to the wall over the depth of the frame, so it can take moment in "
                      "the plane of the wall. Without it the end is almost pinned. Use wall elements not "
                      "larger than about half the frame depth.")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addWidget(buttons(self))

    def value(self):
        return self.ci.isChecked(), self.cj.isChecked()


class FrameDesignDialog(QDialog):
    """Assign > Frame > Design Data: buckling lengths, moment factors and restraints used by the
    member checks. A field that differs between the selected frames shows "varies" and is left as
    it is on each frame unless it is changed."""

    def __init__(self, doc: Document, frames: Sequence[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Frame Design Data")
        cur = DD.common_design(doc.model, frames)
        lay = QVBoxLayout(self)
        given = sum(f in doc.model.frame_design for f in frames)
        lay.addWidget(QLabel(f"{len(frames)} frames selected, design data given for {given}."))
        box = QGroupBox("Buckling lengths: Lcr = K x (unbraced length / frame length) x frame length")
        g = QGridLayout(box)
        for c, text in enumerate(("K", "Unbraced length / frame length"), start=1):
            g.addWidget(QLabel(text), 0, c)
        self.edits = {}
        for r, (key, label) in enumerate((("major", "Major axis (3)"), ("minor", "Minor axis (2)"),
                                          ("ltb", "Lateral-torsional buckling")), start=1):
            g.addWidget(QLabel(label), r, 0)
            for c, name in enumerate((f"k_{key}", f"l_{key}"), start=1):
                self.edits[name] = SciEdit(cur[name])
                g.addWidget(self.edits[name], r, c)
        lay.addWidget(box)
        fl = QFormLayout()
        for name, label in (("C1", "Moment factor C1 (EN 1993-1-1)"), ("Cb", "Moment factor Cb (AISC 360)"),
                            ("psi_b", "Factor ψ of Annex F (TCVN 5575)")):
            self.edits[name] = OptionalEdit(cur[name], "from the moment diagram")
            fl.addRow(label, self.edits[name])
        self.edits["phi_ef"] = OptionalEdit(cur["phi_ef"], "not given: slender columns are not supported")
        fl.addRow("Effective creep ratio φef of concrete columns (EN 1992-1-1, 5.8.4)", self.edits["phi_ef"])
        for name, label, empty in (
                ("delta_s_major", "Storey sway magnifier δs, axis 3 (ACI 318-19, 6.6.4.6.2)", "not given: slender sway columns are not supported"),
                ("delta_s_minor", "Storey sway magnifier δs, axis 2 (ACI 318-19, 6.6.4.6.2)", "not given: slender sway columns are not supported"),
                ("beta_dns", "Sustained share βdns of the axial force (ACI 318-19, 6.6.4.4.4)", "1.0, on the safe side"),
                ("long_term_share", "Long-term share ML1 / ML of the moment (TCVN 5574, 8.1.2.4.2)", "1.0, on the safe side")):
            self.edits[name] = OptionalEdit(cur[name], empty)
            fl.addRow(label, self.edits[name])
        self.edits["gamma_c"] = SciEdit(cur["gamma_c"])
        fl.addRow("Working condition factor γc (TCVN 5575, Table 1)", self.edits["gamma_c"])
        lay.addLayout(fl)
        self.flags = {}
        for name, label in (
                ("ltb_restrained", "Laterally restrained: compression flange held over the whole length "
                                   "(no lateral-torsional buckling check)"),
                ("braced_major", "Braced against sway for buckling about the major axis (3)"),
                ("braced_minor", "Braced against sway for buckling about the minor axis (2)"),
                ("compatibility_torsion", "Concrete: the torsion comes only from compatibility and is left out of the design "
                                          "(EN 1992-1-1, 6.3.1(2); TCVN 5574; not used by ACI 318)")):
            cb = QCheckBox(label)
            if cur[name] is DD.VARIES:
                cb.setTristate(True)
                cb.setCheckState(Qt.PartiallyChecked)
            else:
                cb.setChecked(cur[name])
            self.flags[name] = cb
            lay.addWidget(cb)
        fl = QFormLayout()
        self.choices = {}
        for name, label in (("warping_i", "Flange warping at end I (torsion of I-sections)"),
                            ("warping_j", "Flange warping at end J"),
                            ("ltb_load_flange", "Loads act on (beam stability, TCVN 5575)")):
            cb = QComboBox()
            if cur[name] is DD.VARIES:
                cb.addItem(repr(DD.VARIES), DD.VARIES)
            for key, text in DD.CHOICE_LABELS[name].items():
                cb.addItem(text, key)
            if cur[name] is not DD.VARIES:
                cb.setCurrentIndex(cb.findData(cur[name]))
            self.choices[name] = cb
            fl.addRow(label, cb)
        lay.addLayout(fl)
        self.remove = QCheckBox("Remove the design data of these frames")
        self.remove.toggled.connect(lambda on: [w.setEnabled(not on) for w in
                                                (*self.edits.values(), *self.flags.values(),
                                                 *self.choices.values())])
        lay.addWidget(self.remove)
        hint = QLabel("Each frame object is checked as one member. When a beam is made of several frames "
                      "in a row, give the unbraced length of the whole beam divided by the length "
                      "of the frame (for example 3 for one of three equal parts). Without C1 or Cb of the "
                      "whole beam such a frame is checked with 1.0, which is on the safe side. TCVN 5575 "
                      "needs ψ for such a frame.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#607080")
        lay.addWidget(hint)
        lay.addWidget(buttons(self))

    def values(self) -> Dict[str, object]:
        out: Dict[str, object] = {}
        for name, e in self.edits.items():
            try:
                out[name] = e.value()
            except ValueError:
                raise ValueError(f"{name}: '{e.text()}' is not a number") from None
        for name, cb in self.flags.items():
            out[name] = DD.VARIES if cb.checkState() == Qt.PartiallyChecked else cb.isChecked()
        for name, cb in self.choices.items():
            out[name] = cb.currentData()
        return out


class LoadOptions(QGroupBox):
    def __init__(self):
        super().__init__("Assignment option")
        h = QHBoxLayout(self)
        self.add = QRadioButton("Add to existing")
        self.replace = QRadioButton("Replace existing loads")
        self.delete = QRadioButton("Delete existing loads")
        self.replace.setChecked(True)
        for w in (self.add, self.replace, self.delete):
            h.addWidget(w)

    def value(self) -> str:
        return "add" if self.add.isChecked() else "delete" if self.delete.isChecked() else "replace"


class NodalLoadDialog(QDialog):
    def __init__(self, u: Dict[str, str], cases, current_case=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Joint Loads")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        fl.addRow("Load case", self.case)
        self.vals = []
        for n, unit in zip(("FX", "FY", "FZ", "MX", "MY", "MZ"), (u["force"],) * 3 + (u["moment"],) * 3):
            w = SciEdit(0.0)
            fl.addRow(f"{n} ({unit}) - in global axes", w)
            self.vals.append(w)
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))

    def values(self):
        return tuple(w.value() for w in self.vals)


class FrameLoadDialog(QDialog):
    def __init__(self, u: Dict[str, str], cases, current_case=None, point=False, parent=None):
        super().__init__(parent)
        self.point = point
        self.setWindowTitle("Assign Frame Point Loads" if point else "Assign Frame Distributed Loads")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        self.dir = QComboBox()
        self.dir.addItems(DIRECTIONS_FRAME)
        self.value = SciEdit(10.0)
        fl.addRow("Load case", self.case)
        fl.addRow("Direction", self.dir)
        if point:
            self.kind = QComboBox()
            self.kind.addItems([f"Force ({u['force']})", f"Moment ({u['moment']})"])
            fl.addRow("Type", self.kind)
            fl.addRow("Value", self.value)
            self.pos = SciEdit(0.5)
            self.rel = QCheckBox("Relative distance (0..1)")
            self.rel.setChecked(True)
            fl.addRow("Distance from end i", self.pos)
            fl.addRow("", self.rel)
        else:
            fl.addRow(f"Value ({u['per_length']})", self.value)
            self.vary = QCheckBox("Different value at the end (trapezoidal)")
            self.value2 = SciEdit(0.0)
            self.value2.setEnabled(False)
            self.vary.toggled.connect(self.value2.setEnabled)
            fl.addRow("", self.vary)
            fl.addRow(f"End value ({u['per_length']})", self.value2)
            self.start = SciEdit(0.0)
            self.end = SciEdit(1.0)
            self.rel = QCheckBox("Relative distance (0..1)")
            self.rel.setChecked(True)
            fl.addRow("From", self.start)
            fl.addRow("To", self.end)
            fl.addRow("", self.rel)
        hint = QLabel("Gravity: downward (-Z), positive value. X, Y, Z: global axes. "
                      "1, 2, 3: local axes of the frame.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#607080")
        lay.addWidget(hint)
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))

    def end_value(self):
        """Value at the end of the segment; None for a uniform load."""
        return self.value2.value() if self.vary.isChecked() else None


class ShellLoadDialog(QDialog):
    def __init__(self, u: Dict[str, str], cases, current_case=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Shell Uniform Loads")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        self.dir = QComboBox()
        self.dir.addItems(DIRECTIONS_SHELL)
        self.value = SciEdit(5.0)
        fl.addRow("Load case", self.case)
        fl.addRow("Direction", self.dir)
        fl.addRow(f"Value ({u['per_area']})", self.value)
        hint = QLabel("Gravity: downward, positive value. 3: along the shell normal.")
        hint.setStyleSheet("color:#607080")
        lay.addWidget(hint)
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))


class TemperatureLoadDialog(QDialog):
    """Assign > Frame / Shell Loads > Temperature: uniform change and gradients. pattern: combo box of the joint patterns."""

    def __init__(self, u: Dict[str, str], cases, current_case=None, shell=False, pattern: Optional[QComboBox] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Shell Temperature Loads" if shell else "Assign Frame Temperature Loads")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        fl.addRow("Load case", self.case)
        labels = [f"Uniform temperature change ({u['temperature']})"]
        labels += [f"Gradient along local axis 3 ({u['gradient']})"] if shell else \
            [f"Gradient along local axis {k} ({u['gradient']})" for k in (2, 3)]
        self.vals = [SciEdit(0.0) for _ in labels]
        for label, w in zip(labels, self.vals):
            fl.addRow(label, w)
        self.pattern = pattern
        if pattern is not None:
            fl.addRow("Multiplied by the joint pattern", pattern)
        hint = QLabel("Gradient: temperature difference between the two faces divided by the distance between "
                      "them; positive = warmer on the + side of the axis. A joint pattern multiplies all values and varies "
                      "between the nodes.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#607080")
        lay.addWidget(hint)
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))

    def values(self):
        return tuple(w.value() for w in self.vals)


# ---------------------------------------------------------------------------
# Result display
# ---------------------------------------------------------------------------
class DisplayDialog(QDialog):
    """Load case of the support reactions."""

    def __init__(self, doc: Document, view, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Display Reactions")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(doc.result_cases(), view.disp_case)
        fl.addRow("Case / combination", self.case)
        lay.addWidget(buttons(self))


class DiagramWidget(QWidget):
    """Force diagram of one frame (drawn with QPainter)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.xs = np.zeros(0)
        self.curves: List[np.ndarray] = []
        self.label = ""
        self.length = "m"               # unit of the x axis
        self.up = 1.0                   # -1: positive values are drawn downwards
        self.cursor_x = None
        self.setMinimumHeight(200)
        self.setMouseTracking(True)

    def set_data(self, xs, curves, label):
        self.xs, self.curves, self.label = np.asarray(xs), [np.asarray(c) for c in curves], label
        self.update()

    def mouseMoveEvent(self, ev):
        self.cursor_x = ev.position().x()
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        if not len(self.xs):
            return
        W, H = self.width(), self.height()
        ml, mr, mt, mb = 60, 60, 20, 30
        L = self.xs[-1] if self.xs[-1] > 0 else 1
        vmax = max([np.abs(c).max() for c in self.curves] + [1e-12])
        X = lambda x: ml + (W - ml - mr) * x / L
        Y = lambda v: mt + (H - mt - mb) * (0.5 - 0.45 * self.up * v / vmax)
        p.setPen(QPen(QColor("#999"), 1))
        p.drawLine(QPointF(X(0), Y(0)), QPointF(X(L), Y(0)))
        cols = [QColor(58, 123, 200, 110), QColor(217, 83, 79, 110)]
        for ci, c in enumerate(self.curves):
            path = QPainterPath(QPointF(X(0), Y(0)))
            for x, v in zip(self.xs, c):
                path.lineTo(X(x), Y(v))
            path.lineTo(X(L), Y(0))
            path.closeSubpath()
            p.setPen(QPen(QColor("#203040"), 1.5))
            p.setBrush(cols[ci % 2])
            p.drawPath(path)
        f = QFont()
        f.setPointSize(8)
        p.setFont(f)
        p.setPen(QColor("#203040"))
        for c in self.curves:
            for k in {int(np.argmax(c)), int(np.argmin(c))}:
                p.drawText(QPointF(X(self.xs[k]) + 3, Y(c[k]) - 3), f"{c[k]:.3g}")
        p.drawText(QPointF(4, 14), self.label)
        p.drawText(QPointF(X(0), H - 8), "0")
        p.drawText(QPointF(X(L) - 30, H - 8), f"{L:.3g} {self.length}")
        if self.cursor_x is not None and ml <= self.cursor_x <= W - mr:
            x = (self.cursor_x - ml) / (W - ml - mr) * L
            p.setPen(QPen(QColor("#E07B24"), 1, Qt.DashLine))
            p.drawLine(QPointF(self.cursor_x, mt), QPointF(self.cursor_x, H - mb))
            vals = [float(np.interp(x, self.xs, c)) for c in self.curves]
            p.setPen(QColor("#8B3A00"))
            p.drawText(QPointF(self.cursor_x + 4, mt + 12),
                       f"x = {x:.3f}:  " + " / ".join(f"{v:.4g}" for v in vals))


class InteractionWidget(QWidget):
    """Interaction diagram of a concrete column with its design forces, in kN and kNm (drawn with QPainter)."""

    PLOTS = (("N - M3", "M3 (kNm)", "N (kN)"), ("N - M2", "M2 (kNm)", "N (kN)"), ("M2 - M3", "M2 (kNm)", "M3 (kNm)"))

    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.data, self.plot = data, 0
        self.setMinimumHeight(300)

    def set_plot(self, k: int) -> None:
        self.plot = k
        self.update()

    def curve(self):
        """(curve, design forces, governing forces) of the plot as arrays of (x, y)."""
        d = self.data
        rows, g = np.array(d.rows), np.array(d.governing)
        if self.plot == 2:
            at = np.abs(rows[:, 0] - g[0]) <= 1e-6 * max(abs(g[0]), 1.0)
            return np.array(d.contour).reshape(-1, 2) * 1e-6, rows[at][:, 1:] * 1e-6, g[1:] * 1e-6
        col, points = (2, d.axis3) if self.plot == 0 else (1, d.axis2)
        scale = np.array([1e-6, 1e-3])
        return np.array(points)[:, ::-1] * scale, rows[:, [col, 0]] * scale, g[[col, 0]] * scale

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        curve, rows, g = self.curve()
        W, H = self.width(), self.height()
        ml, mr, mt, mb = 70, 30, 30, 34
        everything = np.vstack([curve, rows, g[None], [[0.0, 0.0]]])
        lo, hi = everything.min(0), everything.max(0)
        span = np.maximum(hi - lo, 1e-9)
        lo, hi = lo - 0.04 * span, hi + 0.04 * span
        X = lambda v: ml + (W - ml - mr) * (v - lo[0]) / (hi[0] - lo[0])
        Y = lambda v: H - mb - (H - mt - mb) * (v - lo[1]) / (hi[1] - lo[1])
        font = QFont()
        font.setPointSize(8)
        p.setFont(font)
        for axis in (0, 1):
            step = 10.0 ** np.floor(np.log10((hi - lo)[axis] / 4.0))
            step *= next(k for k in (1.0, 2.0, 5.0, 10.0) if (hi - lo)[axis] / (k * step) <= 8.0)
            for v in np.arange(np.ceil(lo[axis] / step), np.floor(hi[axis] / step) + 1.0) * step:
                p.setPen(QPen(QColor("#8895A2" if v == 0.0 else "#E3E8ED"), 1))
                if axis == 0:
                    p.drawLine(QPointF(X(v), mt), QPointF(X(v), H - mb))
                else:
                    p.drawLine(QPointF(ml, Y(v)), QPointF(W - mr, Y(v)))
                p.setPen(QColor("#405060"))
                if axis == 0:
                    p.drawText(QRectF(X(v) - 40, H - mb + 2, 80, 14), Qt.AlignCenter, f"{v:g}")
                else:
                    p.drawText(QRectF(2, Y(v) - 8, ml - 8, 16), Qt.AlignRight | Qt.AlignVCenter, f"{v:g}")
        if len(curve):
            p.setPen(QPen(QColor("#203040"), 1.8))
            p.setBrush(QColor(58, 123, 200, 45))
            p.drawPolygon(QPolygonF([QPointF(X(x), Y(y)) for x, y in curve]))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#E07B24"))
        for x, y in np.unique(np.round(rows, 6), axis=0):
            p.drawEllipse(QPointF(X(x), Y(y)), 2.5, 2.5)
        p.setBrush(QColor("#C81E1E"))
        p.drawEllipse(QPointF(X(g[0]), Y(g[1])), 5, 5)
        p.setPen(QColor("#203040"))
        name, xlabel, ylabel = self.PLOTS[self.plot]
        p.drawText(QPointF(6, 16), ylabel + (", compression positive" if self.plot < 2 else f", at N = {self.data.governing[0] * 1e-3:.4g} kN"))
        p.drawText(QRectF(ml, H - 18, W - ml - mr, 16), Qt.AlignRight, xlabel)


class InfoDialog(QDialog):
    """Information about one object (right click)."""

    def __init__(self, doc: Document, kind: str, name: str, case: Optional[str], parent=None,
                 show_design: bool = False, tension_side: bool = True):
        super().__init__(parent)
        self.tension_side = tension_side
        self.doc, self.kind, self.name = doc, kind, name
        self.length = DD.unit_labels(doc.model)["length"]
        title = {"node": "Node", "frame": "Frame", "shell": "Shell", "link": "Link"}[kind]
        self.setWindowTitle(f"{title} {name}")
        self.resize(640, 460)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)
        tabs.addTab(self._text_tab(self._props()), "Properties")
        tabs.addTab(self._text_tab(self._loads()), "Assigned loads")
        if doc.analysis is not None:
            cases = doc.result_cases()
            if kind == "frame":
                w = QWidget()
                v = QVBoxLayout(w)
                h = QHBoxLayout()
                self.case = case_combo(cases, case)
                self.comp = QComboBox()
                for c in FRAME_COMPONENTS:
                    self.comp.addItem(COMP_NAMES[c], c)
                self.comp.setCurrentIndex(5)
                h.addWidget(QLabel("Case")); h.addWidget(self.case)
                h.addWidget(QLabel("Component")); h.addWidget(self.comp, 1)
                v.addLayout(h)
                self.diag = DiagramWidget()
                self.diag.length = self.length
                v.addWidget(self.diag, 1)
                self.table = QTableWidget()
                v.addWidget(self.table, 1)
                self.case.currentTextChanged.connect(self._diagram)
                self.comp.currentIndexChanged.connect(self._diagram)
                tabs.addTab(w, "Force diagram")
                tabs.setCurrentWidget(w)
                self._diagram()
            else:
                w = QWidget()
                v = QVBoxLayout(w)
                h = QHBoxLayout()
                self.case = case_combo(cases, case)
                h.addWidget(QLabel("Case")); h.addWidget(self.case, 1)
                v.addLayout(h)
                self.res = QTextBrowser()
                v.addWidget(self.res)
                self.case.currentTextChanged.connect(self._results)
                tabs.addTab(w, "Results")
                tabs.setCurrentWidget(w)
                self._results()
        if kind == "frame" and doc.design is not None:
            t = self._text_tab(self._design())
            tabs.addTab(t, "Design")
            curves = design_results.interaction(doc.analysis, doc.design_settings, name) if name in doc.design.members else None
            if curves is not None:
                w = QWidget()
                v = QVBoxLayout(w)
                h = QHBoxLayout()
                self.plot = QComboBox()
                self.plot.addItems([p[0] for p in InteractionWidget.PLOTS])
                h.addWidget(self.plot)
                h.addWidget(hint_label("Curve: design resistance. Small points: design forces of all combinations and stations. Large point: "
                                       "the governing ones. The check follows the whole surface N, M2, M3, so a point inside the curves "
                                       "of N - M3 and N - M2 can still fail with both moments."), 1)
                v.addLayout(h)
                self.interaction = InteractionWidget(curves)
                v.addWidget(self.interaction, 1)
                self.plot.currentIndexChanged.connect(self.interaction.set_plot)
                tabs.addTab(w, "Interaction diagram")
            if show_design:
                tabs.setCurrentWidget(t)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lay.addWidget(close, alignment=Qt.AlignRight)

    def _text_tab(self, html):
        t = QTextBrowser()
        t.setHtml(html)
        return t

    def _design(self) -> str:
        """Every check of the member with its clause and intermediate values, as in the report."""
        if self.name not in self.doc.design.members:
            return "This frame was not part of the last design check."
        return ("<style>th { text-align: left; padding-right: 10px; } .pass { color: #14653a; } "
                ".fail { color: #b3261e; } .ns { color: #8a5300; } .steel { color: #6b3fa0; }</style>"
                + member_html(self.doc.design, self.name).replace("</span><span>", "</span>; <span>"))

    def _props(self) -> str:
        m = self.doc.model
        if self.kind == "node":
            n = m.nodes[self.name]
            r = ", ".join(DOF_NAMES[k] for k in range(6) if n.restraint[k]) or "none"
            sp = ", ".join(f"{DOF_NAMES[k]} = {v:g}" for k, v in enumerate(n.spring) if v) or "none"
            return (f"<b>Node {n.name}</b><br>X = {n.x:g}, Y = {n.y:g}, Z = {n.z:g}<br>"
                    f"Restraint: {r}<br>Spring: {sp}<br>Mass: {n.mass:g}<br>Rigid floor: {m.diaphragm_of(n.name) or 'none'}"
                    + (f"<br>Joint constraints: {', '.join(m.constraints_of(n.name))}" if m.constraints_of(n.name) else ""))
        if self.kind == "frame":
            f = m.frames[self.name]
            L = float(np.linalg.norm(np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz)))
            mod = ", ".join(f"{k} = {v:g}" for k, v in zip(MODIFIER_NAMES, f.modifiers) if v != 1.0) or "none"
            rel = lambda r: ", ".join(c for c, b in zip(FRAME_COMPONENTS, r) if b) or "none"
            return (f"<b>Frame {f.name}</b><br>Node i: {f.node_i}, node j: {f.node_j}<br>"
                    f"Length: {L:.4g} {self.length}<br>Section: {f.section}<br>Axis angle: {f.angle:g}°<br>"
                    f"Release at end i: {rel(f.release_i)}<br>Release at end j: {rel(f.release_j)}<br>"
                    f"Property modifiers: {mod}" +
                    (f"<br>End offsets: {f.offset_i:g} at i, {f.offset_j:g} at j ({self.length}), rigid zone factor "
                     f"{f.rigid_zone:g}" if f.has_offsets else ""))
        if self.kind == "link":
            lk = m.links[self.name]
            ends = (f"Joint: {lk.node_i} (one-joint link to the ground)" if lk.node_j is None
                    else f"Joint i: {lk.node_i}, joint j: {lk.node_j}")
            return (f"<b>Link {lk.name}</b><br>{ends}<br>Property: {lk.prop}<br>"
                    f"Axis angle: {lk.angle:g}°")
        s = m.shells[self.name]
        mod = ", ".join(f"{k} = {v:g}" for k, v in zip(SHELL_MODIFIER_NAMES, s.modifiers) if v != 1.0) or "none"
        return (f"<b>Shell {s.name}</b><br>Nodes: {', '.join(s.nodes)}<br>Section: {s.section}<br>Axis angle: {s.angle:g}°<br>"
                f"Property modifiers: {mod}")

    def _loads(self) -> str:
        m = self.doc.model
        out = []
        for c in m.load_cases.values():
            if self.kind == "node":
                for l in c.nodal:
                    if l.node == self.name:
                        out.append(f"{c.name}: " + ", ".join(
                            f"{k}={v:g}" for k, v in zip(("FX", "FY", "FZ", "MX", "MY", "MZ"), l.values) if v))
                for g in c.ground:
                    if g.node == self.name:
                        out.append(f"{c.name}: support settlement " + ", ".join(
                            f"{k}={v:g}" for k, v in zip(DOF_NAMES, g.values) if v))
            elif self.kind == "frame":
                for l in c.distributed:
                    if l.frame == self.name:
                        out.append(f"{c.name}: distributed {l.value:g}"
                                   f"{f' to {l.value_end:g}' if l.varies else ''} direction {l.direction}, "
                                   f"segment {l.start:g}-{l.end:g}")
                for l in c.point:
                    if l.frame == self.name:
                        out.append(f"{c.name}: point {'moment' if l.moment else 'force'} "
                                   f"{l.value:g} direction {l.direction} at {l.position:g}")
                for l in c.frame_temperature:
                    if l.frame == self.name:
                        out.append(f"{c.name}: temperature {l.uniform:g}, gradient 2: {l.gradient_2:g}, "
                                   f"gradient 3: {l.gradient_3:g}" + (f", pattern {l.pattern}" if l.pattern else ""))
            elif self.kind == "shell":
                for l in c.shell_temperature:
                    if l.shell == self.name:
                        out.append(f"{c.name}: temperature {l.uniform:g}, gradient {l.gradient:g}"
                                   + (f", pattern {l.pattern}" if l.pattern else ""))
                for l in c.shell:
                    if l.shell == self.name:
                        out.append(f"{c.name}: {l.value:g} direction {l.direction}")
                for l in c.shell_pressure:
                    if l.shell == self.name:
                        out.append(f"{c.name}: pressure {l.value:g} on the {l.face} face"
                                   + (f", joint pattern {l.pattern}" if l.pattern else ""))
        return "<br>".join(out) or "No assigned loads."

    def _diagram(self, *_):
        c = self.case.currentText()
        comp = self.comp.currentData()
        r = frame_diagram(self.doc, c, self.name, comp, n=41)
        self.diag.up = diagram_sign(comp, self.tension_side)
        self.diag.set_data(r[0], r[1:], f"{comp} - {c}")
        xs, vals = self.doc.analysis.frame_forces(c, self.name, 5) if not self.doc.is_envelope(c) \
            else (None, None)
        if xs is None:
            self.table.clear()
            self.table.setRowCount(0)
            return
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([f"x ({self.length})"] + list(FRAME_COMPONENTS))
        self.table.setRowCount(len(xs))
        for i, (x, row) in enumerate(zip(xs, vals)):
            self.table.setItem(i, 0, QTableWidgetItem(f"{x:.3f}"))
            for k, v in enumerate(row):
                self.table.setItem(i, k + 1, QTableWidgetItem(f"{v:.3f}"))
        self.table.resizeColumnsToContents()

    def _results(self, *_):
        a = self.doc.analysis
        c = self.case.currentText()
        env = self.doc.is_envelope(c)
        if self.kind == "node":
            d = a.displacement(c, self.name)
            r = a.reaction(c, self.name)
            rows = [("Displacement", DOF_NAMES, d), ("Reaction", ("FX", "FY", "FZ", "MX", "MY", "MZ"), r)]
            html = ""
            for title, labels, v in rows:
                html += f"<b>{title}</b><table cellpadding=3>"
                if env:
                    html += "<tr><td></td><td>Max</td><td>Min</td></tr>"
                    for k, lab in enumerate(labels):
                        html += f"<tr><td>{lab}</td><td>{v[0][k]:.5g}</td><td>{v[1][k]:.5g}</td></tr>"
                else:
                    for k, lab in enumerate(labels):
                        html += f"<tr><td>{lab}</td><td>{v[k]:.5g}</td></tr>"
                html += "</table><br>"
            self.res.setHtml(html)
        elif self.kind == "link":
            rows = [("Internal deformations", LINK_DOF_NAMES, a.link_deformations(c, self.name)),
                    ("Internal forces", ("P", "V2", "V3", "T", "M2", "M3"),
                     a.link_forces(c, self.name))]
            html = ""
            for title, labels, v in rows:
                html += f"<b>{title}</b><table cellpadding=3>"
                if env:
                    html += "<tr><td></td><td>Max</td><td>Min</td></tr>"
                    for k, lab in enumerate(labels):
                        html += f"<tr><td>{lab}</td><td>{v[0][k]:.5g}</td><td>{v[1][k]:.5g}</td></tr>"
                else:
                    for k, lab in enumerate(labels):
                        html += f"<tr><td>{lab}</td><td>{v[k]:.5g}</td></tr>"
                html += "</table><br>"
            self.res.setHtml(html)
        else:
            s = self.doc.model.shells[self.name]
            html = "<table cellpadding=3><tr><td></td>" + "".join(
                f"<td><b>{k}</b></td>" for k in SHELL_COMPONENTS) + "</tr>"
            for where, lab in [("center", "Center")] + [(k, s.nodes[k]) for k in range(4)]:
                r = a.shell_forces(c, self.name, where)
                dd = [("Max", r[0]), ("Min", r[1])] if env else [("", r)]
                for step, d in dd:
                    html += f"<tr><td>{lab} {step}</td>" + "".join(
                        f"<td>{d[k]:.4g}</td>" for k in SHELL_COMPONENTS) + "</tr>"
            self.res.setHtml(html + "</table>")


class SelectByDialog(QDialog):
    """Select > Select by Property: tick what to select, or to take out of the selection."""

    def __init__(self, doc: Document, parent=None, deselect: bool = False):
        super().__init__(parent)
        self.setWindowTitle("Deselect by Property" if deselect else "Select by Property")
        self.resize(380, 460)
        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search")
        lay.addWidget(self.search)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        for text, key in choices(doc.model, DD.unit_labels(doc.model)["length"]):
            it = QListWidgetItem(text)
            it.setData(Qt.UserRole, key)
            self.list.addItem(it)
        self.search.textChanged.connect(self._filter)
        self.list.itemDoubleClicked.connect(lambda *_: self.accept())
        lay.addWidget(self.list)
        lay.addWidget(hint_label("Ctrl or Shift + click for several lines. Objects that fit any of them are taken."))
        lay.addWidget(buttons(self, "Deselect" if deselect else "Select"))

    def _filter(self, text: str) -> None:
        for k in range(self.list.count()):
            it = self.list.item(k)
            it.setHidden(text.lower() not in it.text().lower())
            if it.isHidden():
                it.setSelected(False)

    def objects(self, doc: Document):
        return find(doc.model, [it.data(Qt.UserRole) for it in self.list.selectedItems()])
