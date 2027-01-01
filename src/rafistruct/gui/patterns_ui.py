"""Dialogs of the joint patterns (step 13.18): names, values at the nodes, pressures on shells."""
from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple

from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QInputDialog, QVBoxLayout

from ..model import SHELL_FACES
from . import design_data as DD
from . import units as GU
from .dialogs import DefineListDialog, LoadOptions, SciEdit, buttons, case_combo, hint_label, warn
from .document import Document

NO_PATTERN = "None (uniform)"
RESTRICTION_LABELS = {"none": "Use all values", "no_negative": "Negative values become 0", "no_positive": "Positive values become 0"}
FACE_LABELS = {"top": "Top (the +3 side), acts along -3", "bottom": "Bottom (the -3 side), acts along +3"}


def pattern_combo(doc: Document, current: Optional[str] = None) -> QComboBox:
    c = QComboBox()
    c.addItem(NO_PATTERN, None)
    for p in doc.model.joint_patterns:
        c.addItem(p, p)
    c.setCurrentIndex(max(0, c.findData(current)))
    return c


class JointPatternsDialog(DefineListDialog):
    """Define > Joint Patterns."""

    title = "Joint Patterns"

    def names(self):
        return list(self.doc.model.joint_patterns)

    def describe(self, name):
        m = self.doc.model
        if name not in m.joint_patterns:
            return ""
        v = [n.patterns[name] for n in m.nodes.values() if name in n.patterns]
        out = f"Values at {len(v)} nodes" + (f", {min(v):g} to {max(v):g}" if v else "")
        return out + f"\nUsed by {len(m.pattern_loads(name))} loads"

    def _ask(self, title: str, text: str) -> Optional[str]:
        name, ok = QInputDialog.getText(self, title, "Pattern name:", text=text)
        return name.strip() if ok else None

    def _edit(self, label: str, change, select: Optional[str] = None) -> None:
        try:
            with self.doc.edit(label):
                change(self.doc.model)
        except (ValueError, KeyError) as exc:
            return warn(self, str(exc.args[0]))
        self.refresh(select)

    def add(self):
        name = self._ask("Add Joint Pattern", self.doc.next_name("PATTERN", self.doc.model.joint_patterns))
        if name is not None:
            self._edit("Add joint pattern", lambda m: m.add_joint_pattern(name), name)

    def modify(self):
        old = self.current()
        name = self._ask("Rename Joint Pattern", old) if old else None
        if name is not None:
            self._edit("Rename joint pattern", lambda m: m.rename_joint_pattern(old, name), name)

    def copy(self):
        old = self.current()
        name = self._ask("Copy Joint Pattern", self.doc.next_name("PATTERN", self.doc.model.joint_patterns)) if old else None

        def change(m):
            m.add_joint_pattern(name)
            for n in m.nodes.values():
                if old in n.patterns:
                    m.set_pattern_value(name, n.name, n.patterns[old])
        if name is not None:
            self._edit("Copy joint pattern", change, name)

    def delete(self):
        old = self.current()
        if old:
            self._edit("Delete joint pattern", lambda m: m.remove_joint_pattern(old))


class PatternValuesDialog(QDialog):
    """Assign > Joint > Joint Pattern Values."""

    def __init__(self, doc: Document, names: Sequence[str], current: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Joint Pattern Values")
        self.u = u = DD.load_units(doc.model)
        lay = QVBoxLayout(self)
        fl = self.form = QFormLayout()
        lay.addLayout(fl)
        self.pattern = case_combo(doc.model.joint_patterns, current)
        fl.addRow("Joint pattern", self.pattern)
        self.how = QComboBox()
        self.how.addItem("Water or soil: zero level and increase with depth", "depth")
        self.how.addItem("Formula: A X + B Y + C Z + D", "formula")
        fl.addRow("Values from", self.how)
        top = max(doc.model.nodes[n].z for n in names)
        self.level, self.rate, self.extra = SciEdit(top), SciEdit(GU.from_default(doc.model, 10.0, 1, -3)), SciEdit(0.0)
        fl.addRow(f"Level Z of the surface ({u['length']})", self.level)
        fl.addRow(f"Increase per depth ({u['per_area']} per {u['length']})", self.rate)
        fl.addRow(f"Added constant, for example a surcharge ({u['per_area']})", self.extra)
        self.abcd = [SciEdit(0.0) for _ in range(4)]
        for k, w in zip("ABCD", self.abcd):
            fl.addRow(k, w)
        self.restriction = QComboBox()
        for k, text in RESTRICTION_LABELS.items():
            self.restriction.addItem(text, k)
        self.restriction.setCurrentIndex(1)
        fl.addRow("Restriction", self.restriction)
        lay.addWidget(hint_label(
            f"{len(names)} nodes selected. The values have no unit: a load multiplies them. For water or soil, assign the pressure with "
            "the value 1. For soil, the increase per depth is the earth pressure coefficient times the unit weight; the program does "
            "not calculate the coefficient. The mesh should have a line at the level of the surface."))
        self.opt = LoadOptions()
        self.opt.setTitle("Assignment option")
        for b, text in ((self.opt.add, "Add to existing values"), (self.opt.replace, "Replace existing values"),
                        (self.opt.delete, "Delete existing values")):
            b.setText(text)
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))
        self.how.currentIndexChanged.connect(self._show)
        self._show()

    def _show(self, *_):
        depth = self.how.currentData() == "depth"
        for w in (self.level, self.rate, self.extra):
            self.form.setRowVisible(w, depth)
        for w in self.abcd:
            self.form.setRowVisible(w, not depth)

    def values(self) -> Tuple[float, float, float, float]:
        """A, B, C, D."""
        if self.how.currentData() == "formula":
            return tuple(w.value() for w in self.abcd)
        r = self.rate.value()
        return 0.0, 0.0, -r, r * self.level.value() + self.extra.value()

    def accept(self):
        try:
            self.values()
        except ValueError:
            return warn(self, "Every value must be a number")
        super().accept()


class ShellPressureDialog(QDialog):
    """Assign > Shell Loads > Shell Surface Pressure."""

    def __init__(self, doc: Document, u: Dict[str, str], cases, current_case=None, pattern=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Shell Surface Pressure")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        fl.addRow("Load case", self.case)
        self.face = QComboBox()
        for f in SHELL_FACES:
            self.face.addItem(FACE_LABELS[f], f)
        fl.addRow("Face", self.face)
        self.value = SciEdit(1.0)
        fl.addRow(f"Pressure ({u['per_area']})", self.value)
        self.pattern = pattern_combo(doc, pattern)
        fl.addRow("Multiplied by the joint pattern", self.pattern)
        lay.addWidget(hint_label("A positive pressure presses on the face. Display > Assigned to the Model > Shell Local Axes shows axis 3. "
                                 "After the assignment, check the arrows and the values at the corners in the view."))
        self.opt = LoadOptions()
        lay.addWidget(self.opt)
        lay.addWidget(buttons(self))

    def accept(self):
        try:
            self.value.value()
        except ValueError:
            return warn(self, "The pressure must be a number")
        super().accept()
