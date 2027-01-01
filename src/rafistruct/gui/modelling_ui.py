"""Dialogs of building modelling (roadmap step 13.2): joint constraints, end offsets, slab loads, extrude, mesh."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QRadioButton, QSpinBox, QVBoxLayout)

from ..constraints import warnings as constraint_warnings
from ..floor import Panel
from ..model import AXIS_KINDS, CONSTRAINT_AXES, CONSTRAINT_KINDS, DOF_NAMES, Constraint
from . import design_data as DD
from .dialogs import DefineListDialog, ModifiersDialog, SciEdit, buttons, case_combo, hint_label, warn
from .results import constraint_text


def _choices(dlg: QDialog, lay: QVBoxLayout, texts: Sequence[str], current: int = 0) -> QButtonGroup:
    group = QButtonGroup(dlg)
    for k, t in enumerate(texts):
        b = QRadioButton(t)
        b.setChecked(k == current)
        group.addButton(b, k)
        lay.addWidget(b)
    return group


def _count(value: int, highest: int) -> QSpinBox:
    w = QSpinBox()
    w.setRange(1, highest)
    w.setValue(value)
    return w


KIND_TEXT = {
    "body": "The nodes move as one rigid body, wherever they are. For floors with steps or slopes and for eccentric connections.",
    "diaphragm": "The nodes move in their plane as one rigid plate; movement out of the plane stays free. For floors. The axis is normal "
                 "to the plane.",
    "plate": "The nodes stay in one flat plane, which can move and tilt; movement in the plane stays free. The axis is normal to the plane.",
    "rod": "The nodes move along the axis by the same distance: no change of length. Everything else stays free.",
    "beam": "The nodes stay on one straight line, without bending; movement along the axis and twist stay free.",
    "equal": "The chosen displacements and rotations are the same at all nodes. For nodes at one place, hinges, joints of a building "
             "and symmetry.",
    "local": "As Equal, in the local axes of the nodes. Nodes have no own axes in RafiStruct, so 1, 2, 3 are X, Y, Z.",
    "weld": "Nodes that are closer to each other than the tolerance become one rigid body, in groups. Joins parts drawn separately.",
    "line": "Three nodes on a straight line: the one in the middle follows the other two linearly. Joins a fine mesh to a coarse one.",
}


class ConstraintDialog(QDialog):
    """Name and values of one joint constraint."""

    def __init__(self, kind: str, name: str, axis: str, dofs: Sequence[bool], tolerance: float, unit: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setWindowTitle(f"{kind.capitalize()} Constraint")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.name = QLineEdit(name)
        fl.addRow("Name", self.name)
        self.axis = QComboBox()
        self.axis.addItems(CONSTRAINT_AXES)
        self.axis.setCurrentText(axis)
        self.checks = [QCheckBox(n) for n in (("U1", "U2", "U3", "R1", "R2", "R3") if kind == "local" else DOF_NAMES)]
        self.tolerance = SciEdit(tolerance)
        if kind in AXIS_KINDS:
            fl.addRow("Constraint axis", self.axis)
        else:
            row = QGridLayout()
            for k, c in enumerate(self.checks):
                c.setChecked(bool(dofs[k]))
                row.addWidget(c, k // 3, k % 3)
            fl.addRow("Constrained DOFs", row)
        if kind == "weld":
            fl.addRow(f"Tolerance ({unit})", self.tolerance)
        lay.addWidget(hint_label(KIND_TEXT[kind]))
        lay.addWidget(buttons(self))

    def value(self) -> Tuple[str, str, Tuple[bool, ...], float]:
        """(name, axis, degrees of freedom, tolerance)"""
        return (self.name.text().strip(), self.axis.currentText(), tuple(c.isChecked() for c in self.checks),
                self.tolerance.value() if self.kind == "weld" else 0.0)


class ConstraintsDialog(DefineListDialog):
    """Define > Joint Constraints: rigid floors and all other constraints."""

    title = "Define Joint Constraints"

    def __init__(self, main, parent=None):
        self.kind = QComboBox()
        for k in CONSTRAINT_KINDS:
            self.kind.addItem(k.capitalize(), k)
        super().__init__(main, parent)
        self.buttons.insertWidget(0, self.kind)
        self.buttons.insertWidget(0, QLabel("Type to add"))

    def names(self):
        return self.doc.constraint_names()

    def _get(self, name: str) -> Constraint:
        m = self.doc.model
        return Constraint(name, "diaphragm", m.diaphragms[name].nodes) if name in m.diaphragms else m.constraints[name]

    def describe(self, name):
        if name not in self.names():
            return ""
        c = self._get(name)
        out = f"{c.kind.capitalize()}, {constraint_text(c)}\n{len(c.nodes)} nodes"
        if name in self.doc.model.diaphragms:
            z = self.doc.model.nodes[c.nodes[0]].z if c.nodes else 0.0
            return f"{out}\nRigid floor at Z = {z:g}"
        return "\n\n".join([out, *(text for text, nodes in constraint_warnings(self.doc.model) if f"'{name}'" in text and c.nodes)])

    def _edit(self, label: str, old: Optional[str], c: Constraint) -> None:
        d = ConstraintDialog(c.kind, c.name, c.axis, c.dofs, c.tolerance, DD.unit_labels(self.doc.model)["length"], self)
        while d.exec() == QDialog.Accepted:
            try:
                name, *values = d.value()
                with self.doc.edit(label):
                    self.doc.define_constraint(old, name, c.kind, *values)
                return self.refresh(name)
            except (KeyError, ValueError) as exc:
                warn(self, f"{exc}.")

    def _name(self, kind: str) -> str:
        return self.doc.new_constraint_name({"diaphragm": "DIAPH"}.get(kind, kind.upper()))

    def add(self):
        kind = self.kind.currentData()
        self._edit("Add joint constraint", None, Constraint(self._name(kind), kind))

    def modify(self):
        old = self.current()
        if old:
            self._edit("Modify joint constraint", old, self._get(old))

    def copy(self):
        old = self.current()
        if old:
            c = self._get(old)
            self._edit("Copy joint constraint", None, Constraint(self._name(c.kind), c.kind, (), c.axis, c.dofs, c.tolerance))

    def delete(self):
        old = self.current()
        if old:
            with self.doc.edit("Delete joint constraint"):
                m = self.doc.model
                (m.diaphragms if old in m.diaphragms else m.constraints).pop(old)
            self.refresh()


class AssignConstraintsDialog(QDialog):
    """Assign > Joint > Joint Constraints."""

    ELEVATION, ONE, REMOVE = range(3)

    def __init__(self, main, selected: int, parent=None):
        super().__init__(parent or main)
        self.main = main
        self.setWindowTitle("Assign Joint Constraints")
        lay = QVBoxLayout(self)
        what = f"the {selected} selected nodes" if selected else "all nodes"
        self.choice = _choices(self, lay, (f"One rigid floor (Diaphragm) per elevation, for {what}",
                                           "Put the selected nodes in the constraint:",
                                           "Take the selected nodes out of their constraints"))
        self.name = QComboBox()
        self.define = QPushButton("Define Constraints...")
        self.define.setAutoDefault(False)
        self.define.clicked.connect(self._define)
        fl = QFormLayout()
        fl.addRow("Constraint", self.name)
        fl.addRow("", self.define)
        lay.addLayout(fl)
        for k in (self.ONE, self.REMOVE):
            self.choice.button(k).setEnabled(selected > 0)
        self.choice.idClicked.connect(lambda _: self._enable())
        lay.addWidget(hint_label(
            "The nodes of a rigid floor move in plan and turn about the vertical axis as one plate; vertical movement stays free, and beams "
            "between them get no axial force from loads in the floor plane. The other types are in Define Constraints. A node with a "
            "support cannot belong to a constraint that holds the same direction."))
        lay.addWidget(buttons(self))
        self._fill()

    def _fill(self, select: str = "") -> None:
        doc = self.main.doc
        self.name.clear()
        new = doc.new_constraint_name("DIAPH")
        self.name.addItem(f"New Diaphragm {new}", (new, True))
        for n in doc.constraint_names():
            kind = doc.model.constraints[n].kind if n in doc.model.constraints else "diaphragm"
            self.name.addItem(f"{n} ({kind.capitalize()})", (n, False))
            if n == select:
                self.name.setCurrentIndex(self.name.count() - 1)
        self._enable()

    def _enable(self) -> None:
        self.name.setEnabled(self.choice.checkedId() == self.ONE)

    def _define(self) -> None:
        d = ConstraintsDialog(self.main, self)
        d.exec()
        chosen = d.current() or ""
        if chosen and self.choice.button(self.ONE).isEnabled():
            self.choice.button(self.ONE).setChecked(True)
        self._fill(chosen)

    def value(self) -> Tuple[int, str, bool]:
        """(choice, name, True for a new Diaphragm)"""
        return (self.choice.checkedId(), *self.name.currentData())


class EndOffsetsDialog(QDialog):
    """Assign > Frame > End Length Offsets."""

    def __init__(self, unit: str, offset_i: float, offset_j: float, rigid_zone: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Frame End Length Offsets")
        lay = QVBoxLayout(self)
        given = offset_i > 0.0 or offset_j > 0.0
        self.choice = _choices(self, lay, ("Lengths from the connected sections (beam to column face, column to beam "
                                           "face)", "Lengths given here (0 = no offset):"), int(given))
        fl = QFormLayout()
        lay.addLayout(fl)
        self.i, self.j, self.factor = SciEdit(offset_i), SciEdit(offset_j), SciEdit(rigid_zone if given else 0.5)
        fl.addRow(f"End i ({unit})", self.i)
        fl.addRow(f"End j ({unit})", self.j)
        fl.addRow("Rigid zone factor (0 to 1)", self.factor)
        for w in (self.i, self.j):
            w.setEnabled(given)
        self.choice.idClicked.connect(lambda k: [w.setEnabled(k == 1) for w in (self.i, self.j)])
        lay.addWidget(hint_label(
            "The factor is the part of each offset that does not bend: 0 none, 1 all of it. Forces are given between "
            "the faces, and end releases act at the faces. Loads and self weight act on the whole length. The lengths "
            "are stored: assign them again after changing sections."))
        lay.addWidget(buttons(self))

    def value(self) -> Tuple[Optional[float], Optional[float], float]:
        if self.choice.checkedId() == 0:
            return None, None, self.factor.value()
        return self.i.value(), self.j.value(), self.factor.value()


class ShellModifiersDialog(ModifiersDialog):
    """Assign > Shell > Property Modifiers."""

    TITLE = "Shell Property Modifiers"
    LABELS = ("Membrane f11", "Membrane f22", "Membrane f12", "Bending m11", "Bending m22", "Bending m12",
              "Shear v13", "Shear v23", "Mass", "Weight")
    HINT = ("Factors on the stiffness in the local axes 1 and 2 of the shell, for example 0.25 on m11, m22 and m12 for "
            "a cracked slab. v13 and v23 have no effect on Thin shells. Mass changes only the masses of the free vibration.")


class SlabLoadDialog(QDialog):
    """Assign > Frame Loads > Slab Load to Beams."""

    SPANS = (("Shorter side", "short"), ("Along X", "X"), ("Along Y", "Y"))

    def __init__(self, u: Dict[str, str], cases, current_case, panels: List[Panel], bad: Sequence[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Slab Load to Beams")
        self.panels = panels
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.case = case_combo(cases, current_case)
        self.value = SciEdit(5.0)
        self.method = QComboBox()
        self.method.addItem("Two-way (45 degree lines)", "two-way")
        self.method.addItem("One-way", "one-way")
        self.span = QComboBox()
        for text, key in self.SPANS:
            self.span.addItem(text, key)
        self.span.setEnabled(False)
        self.method.currentIndexChanged.connect(lambda k: self.span.setEnabled(k == 1))
        fl.addRow("Load case", self.case)
        fl.addRow(f"Load, downward ({u['per_area']})", self.value)
        fl.addRow("Distribution", self.method)
        fl.addRow("One-way slab spans", self.span)
        lay.addWidget(QLabel(f"Panels between the selected beams ({len(panels)}); untick openings:"))
        self.list = QListWidget()
        for p in panels:
            it = QListWidgetItem(f"{' - '.join(p.corners)}   {p.area:.4g} {u['length']}²")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            self.list.addItem(it)
        lay.addWidget(self.list)
        if bad:
            lay.addWidget(hint_label("Not used: " + "; ".join(bad[:5]) + (f" and {len(bad) - 5} more" if len(bad) > 5
                                                                          else "")))
        self.clear = QCheckBox("First delete the distributed loads of this case on the selected beams")
        lay.addWidget(self.clear)
        lay.addWidget(hint_label(
            "The slab load becomes distributed loads on the beams, which can be seen and changed like any other. They do "
            "not follow later changes of the slab. Do not use it for a slab that is also in the model as shells with "
            "the same load."))
        lay.addWidget(buttons(self))

    def chosen(self) -> List[Panel]:
        return [p for k, p in enumerate(self.panels) if self.list.item(k).checkState() == Qt.Checked]


class ExtrudeDialog(QDialog):
    """Edit > Extrude: nodes into frames, frames into shells."""

    def __init__(self, unit: str, nodes: int, frames: int, sections, shell_sections, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Extrude")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.nodes, self.frames = QCheckBox(f"{nodes} nodes into frames of section"), \
            QCheckBox(f"{frames} frames into shells of section")
        self.sec, self.ssec = QComboBox(), QComboBox()
        self.sec.addItems(list(sections))
        self.ssec.addItems(list(shell_sections))
        # frames selected together with their nodes: the usual wish is the shells
        for box, n, combo, on in ((self.nodes, nodes, self.sec, not frames), (self.frames, frames, self.ssec, True)):
            ok = n > 0 and combo.count() > 0
            box.setEnabled(ok)
            combo.setEnabled(ok)
            box.setChecked(ok and on)
            fl.addRow(box, combo)
        self.d = [SciEdit(0.0) for _ in range(3)]
        for ax, w in zip("XYZ", self.d):
            fl.addRow(f"Change of {ax} per step ({unit})", w)
        self.n = _count(1, 1000)
        fl.addRow("Number of steps", self.n)
        self.delete = QCheckBox("Delete the extruded frames")
        lay.addWidget(self.delete)
        lay.addWidget(buttons(self))

    def values(self) -> dict:
        return {"step": tuple(w.value() for w in self.d), "copies": self.n.value(),
                "frame_section": self.sec.currentText() if self.nodes.isChecked() else None,
                "shell_section": self.ssec.currentText() if self.frames.isChecked() else None,
                "delete_source": self.delete.isChecked()}


class MeshDialog(QDialog):
    """Edit > Mesh Selected Shells."""

    def __init__(self, unit: str, shells: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Mesh Shells")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{shells} shells selected"))
        self.choice = _choices(self, lay, ("Number of elements", "Largest element size"))
        fl = QFormLayout()
        lay.addLayout(fl)
        self.n1, self.n2, self.size = _count(2, 200), _count(2, 200), SciEdit(1.0)
        fl.addRow("Along edge 1 (node 1 to 2)", self.n1)
        fl.addRow("Along edge 2 (node 2 to 3)", self.n2)
        fl.addRow(f"Size ({unit})", self.size)
        self.size.setEnabled(False)

        def switch(k):
            self.size.setEnabled(k == 1)
            self.n1.setEnabled(k == 0)
            self.n2.setEnabled(k == 0)
        self.choice.idClicked.connect(switch)
        lay.addWidget(hint_label("Shells that share an edge must be divided equally along it."))
        lay.addWidget(buttons(self))

    def by_size(self) -> bool:
        return self.choice.checkedId() == 1


class MergeDialog(QDialog):
    """Edit > Merge Nodes."""

    def __init__(self, unit: str, nodes: int, distance: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Merge Nodes")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{nodes} nodes selected"))
        fl = QFormLayout()
        lay.addLayout(fl)
        self.distance = SciEdit(distance)
        fl.addRow(f"Merge nodes closer than ({unit})", self.distance)
        lay.addWidget(hint_label(
            "A supported node stays in place, otherwise the node with the most elements. The others move onto it and "
            "their members change length a little. Supports, springs and loads of both are kept."))
        lay.addWidget(buttons(self))


class AlignDialog(QDialog):
    """Edit > Align Nodes."""

    def __init__(self, unit: str, xyz: Sequence[float], nodes: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Align Nodes")
        self.xyz = xyz
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{nodes} nodes selected"))
        self.choice = _choices(self, lay, ("Same X", "Same Y", "Same Z",
                                           "On the straight line between the two nodes farthest apart"))
        self.choice.button(3).setEnabled(nodes > 2)
        self.at = SciEdit(xyz[0])
        fl = QFormLayout()
        lay.addLayout(fl)
        fl.addRow(f"Coordinate ({unit})", self.at)
        self.choice.idClicked.connect(self._pick)
        lay.addWidget(hint_label("Members stay attached. The coordinate given first is the average of the nodes."))
        lay.addWidget(buttons(self))

    def _pick(self, k: int) -> None:
        self.at.setEnabled(k < 3)
        if k < 3:
            self.at.setValue(self.xyz[k])

    def value(self) -> Tuple[Optional[int], float]:
        k = self.choice.checkedId()
        return (None, 0.0) if k == 3 else (k, self.at.value())
