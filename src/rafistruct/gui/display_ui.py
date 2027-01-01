"""Display > Assigned Loads, Deformed Shape, Frame Forces/Stresses and Shell Forces/Stresses: dialogs that stay open next to the model.

They only edit the settings of a view window (``result_display``, ``load_display``). ``Apply`` shows them at once, so any command that opens
one of the dialogs (menu, toolbar, ribbon) needs nothing else than the view.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGridLayout, QGroupBox,
                               QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QRadioButton, QSpinBox, QVBoxLayout,
                               QWidget)

from ..stresses import FRAME_STRESSES, SHELL_BENDING, SHELL_FACE_STRESSES, SHELL_MEMBRANE, SHELL_SHEAR
from .dialogs import SciEdit, case_combo, warn
from .document import Document
from . import load_display as LD
from .result_display import (DEFORMED_COMPONENTS, DeformedOptions, FrameOptions, ShellOptions, available, point_numbers)

MODES = "MODAL (mode shapes)"
FORCE_NAMES = {"P": "Axial Force", "V2": "Shear 2-2", "V3": "Shear 3-3", "T": "Torsion", "M2": "Moment 2-2", "M3": "Moment 3-3"}


class Choice:
    """Radio buttons with a value each."""

    def __init__(self, parent: QWidget):
        self.group = QButtonGroup(parent)
        self.buttons: Dict[object, QAbstractButton] = {}

    def add(self, value, text: str, tip: str = "") -> QRadioButton:
        b = QRadioButton(text)
        b.setToolTip(tip)
        self.group.addButton(b)
        self.buttons[value] = b
        return b

    def value(self):
        return next((v for v, b in self.buttons.items() if b.isChecked()), None)

    def set(self, value) -> None:
        self.buttons[value].setChecked(True)


class ResultDialog(QDialog):
    """Common part: case, buttons. A subclass builds its groups in ``_build``, writes options into the widgets (``_show``) and
    reads them back (``_read``)."""

    TITLE = ""
    ATTRIBUTE = ""              # of the view: the settings
    DISPLAY = ""                # of the view: the display they belong to
    OPTIONS: Callable = None
    CASES = ("Case/Combo", "Case/Combo Name")

    def __init__(self, doc: Document, view, applied: Callable[[], None], parent=None):
        super().__init__(parent)
        self.doc, self.view, self._applied = doc, view, applied
        self.setWindowTitle(self.TITLE)
        self.setAttribute(Qt.WA_DeleteOnClose)
        lay = QVBoxLayout(self)
        columns = QHBoxLayout()
        lay.addLayout(columns)
        self.left, self.right = QVBoxLayout(), QVBoxLayout()
        columns.addLayout(self.left)
        columns.addLayout(self.right)
        box, g = self._group(self.CASES[0], self.left)
        self.modes = self._mode_names()
        self.case = case_combo([*self._cases(), *([MODES] if self.modes else [])],
                               MODES if view.disp_case in self.modes else view.disp_case)
        g.addWidget(QLabel(self.CASES[1]), 0, 0)
        g.addWidget(self.case, 0, 1)
        self._build()
        self.left.addStretch()
        self.right.addStretch()
        for text, options in (("Reset Form to Default Values", self.OPTIONS),
                              ("Reset Form to Current Window Settings", lambda: getattr(self.view, self.ATTRIBUTE))):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, o=options: self._show(o()))
            lay.addWidget(b, alignment=Qt.AlignHCenter)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Close | QDialogButtonBox.Apply)
        bb.button(QDialogButtonBox.Ok).clicked.connect(lambda: self.apply() and self.close())
        bb.button(QDialogButtonBox.Apply).clicked.connect(self.apply)
        bb.rejected.connect(self.close)
        lay.addWidget(bb)
        self._show(getattr(view, self.ATTRIBUTE))
        self.case.currentTextChanged.connect(lambda _: self._enable())

    # ---- parts of a subclass
    def _cases(self):
        return self.doc.result_cases()

    def _mode_names(self):
        return []

    def _build(self) -> None:
        raise NotImplementedError

    def _show(self, o) -> None:
        raise NotImplementedError

    def _read(self):
        raise NotImplementedError

    def _enable(self) -> None:
        """Which widgets make sense for the case and the choices."""

    # ---- helpers
    @staticmethod
    def _group(title: str, column) -> Tuple[QGroupBox, QGridLayout]:
        box = QGroupBox(title)
        g = QGridLayout(box)
        column.addWidget(box)
        return box, g

    def _scaling(self, title: str, column) -> None:
        _, g = self._group(title, column)
        self.scaling = Choice(self)
        g.addWidget(self.scaling.add("auto", "Automatic"), 0, 0)
        g.addWidget(self.scaling.add("user", "User Defined"), 0, 1)
        self.scale = SciEdit(1.0)
        g.addWidget(self.scale, 0, 2)
        self.scaling.group.buttonToggled.connect(lambda *_: self._enable())

    def _show_scale(self, scale: Optional[float], automatic: float) -> None:
        self.scale.setValue(scale or automatic)
        self.scaling.set("user" if scale else "auto")

    def _read_scale(self) -> Optional[float]:
        return self.scale.value() if self.scaling.value() == "user" else None

    def _range(self, g: QGridLayout, row: int) -> None:
        self.ranging = Choice(self)
        g.addWidget(self.ranging.add("auto", "Automatic"), row, 0)
        g.addWidget(self.ranging.add("user", "User Defined"), row, 1)
        self.lo, self.hi = SciEdit(0.0), SciEdit(1.0)
        for k, (text, w) in enumerate((("Minimum Value for User Contour Range", self.lo),
                                       ("Maximum Value for User Contour Range", self.hi)), start=1):
            g.addWidget(QLabel(text), row + k, 0)
            g.addWidget(w, row + k, 1)
        self.ranging.group.buttonToggled.connect(lambda *_: self._enable())

    def _show_range(self, r) -> None:
        if r is not None:
            self.lo.setValue(r[0])
            self.hi.setValue(r[1])
        self.ranging.set("auto" if r is None else "user")

    def _read_range(self):
        return (self.lo.value(), self.hi.value()) if self.ranging.value() == "user" else None

    def envelope(self) -> bool:
        return self.case.currentText() != MODES and self.doc.is_envelope(self.case.currentText())

    def _case_name(self) -> str:
        return self.case.currentText()

    def apply(self) -> bool:
        """Show the settings in the view. False (with a message) if a number is not possible."""
        try:
            o = self._read().check()
        except ValueError as exc:
            warn(self, str(exc))
            return False
        setattr(self.view, self.ATTRIBUTE, o)
        self.view.disp_case = self._case_name()
        self.view.display = self.DISPLAY
        self.view.rebuild()
        self._applied()
        return True


class DeformedDialog(ResultDialog):
    TITLE = "Display Deformed Shape"
    ATTRIBUTE = DISPLAY = "deformed"
    OPTIONS = DeformedOptions

    def _cases(self):       # largest and smallest displacements do not occur together
        return [c for c in self.doc.result_cases() if not self.doc.is_envelope(c)]

    def _mode_names(self):
        return self.doc.mode_cases()

    def _build(self) -> None:
        self.steps, g = self._group("Multivalued Options", self.left)
        g.addWidget(QLabel("Mode"), 0, 0)
        self.step = QSpinBox(minimum=1, maximum=max(1, len(self.modes)))
        if self.view.disp_case in self.modes:
            self.step.setValue(self.modes.index(self.view.disp_case) + 1)
        g.addWidget(self.step, 0, 1)
        self._scaling("Scaling", self.left)
        _, g = self._group("Contour Options", self.left)
        self.contours = QCheckBox("Draw Contours on Objects")
        g.addWidget(self.contours, 0, 0, 1, 2)
        g.addWidget(QLabel("Contour Component"), 1, 0)
        self.component = QComboBox()
        for c in DEFORMED_COMPONENTS:
            self.component.addItem("Resultant" if c == "U" else c, c)
        g.addWidget(self.component, 1, 1)
        self.continuous = QCheckBox("Show Continuous Contours")
        g.addWidget(self.continuous, 2, 0, 1, 2)
        self._range(g, 3)
        _, g = self._group("Options", self.right)
        self.shadow, self.cubic = QCheckBox("Wire Shadow"), QCheckBox("Cubic Curve")
        self.shadow.setToolTip("The undeformed model")
        self.cubic.setToolTip("The bent shape of the frames; otherwise straight lines between the nodes")
        g.addWidget(self.shadow, 0, 0)
        g.addWidget(self.cubic, 0, 1)
        _, g = self._group("Animation Controls", self.right)
        g.addWidget(QLabel("Cyclic Increments"), 0, 0)
        self.increments = QComboBox()
        for n in (1, 2, 3, 5, 6, 9, 15, 30):
            self.increments.addItem(f"{n} ({90 // n} degrees)", n)
        g.addWidget(self.increments, 0, 1)
        self.positive = QCheckBox("Positive Only")
        g.addWidget(self.positive, 1, 0, 1, 2)
        self.run = QPushButton("Start Animation")
        self.run.setAutoDefault(False)
        self.run.clicked.connect(self._animate)
        g.addWidget(self.run, 2, 0, 1, 2)
        self.contours.toggled.connect(lambda _: self._enable())

    def _show(self, o: DeformedOptions) -> None:
        self._show_scale(o.scale, self.view._last_scale)
        self.contours.setChecked(o.contours)
        self.component.setCurrentIndex(self.component.findData(o.component))
        self.continuous.setChecked(o.continuous)
        self._show_range(o.range)
        self.shadow.setChecked(o.shadow)
        self.cubic.setChecked(o.cubic)
        self.increments.setCurrentIndex(max(0, self.increments.findData(o.increments)))
        self.positive.setChecked(o.positive_only)
        self._enable()

    def _enable(self) -> None:
        self.steps.setEnabled(self.case.currentText() == MODES)
        self.scale.setEnabled(self.scaling.value() == "user")
        on = self.contours.isChecked()
        for w in (self.component, self.continuous, *self.ranging.buttons.values()):
            w.setEnabled(on)
        for w in (self.lo, self.hi):
            w.setEnabled(on and self.ranging.value() == "user")
        self.run.setText("Stop Animation" if self.view.animated else "Start Animation")

    def _read(self) -> DeformedOptions:
        return DeformedOptions(self._read_scale(), self.shadow.isChecked(), self.cubic.isChecked(), self.contours.isChecked(),
                               self.component.currentData(), self._read_range() if self.contours.isChecked() else None,
                               self.continuous.isChecked(), self.increments.currentData(), self.positive.isChecked())

    def _case_name(self) -> str:
        c = self.case.currentText()
        return self.modes[self.step.value() - 1] if c == MODES else c

    def _animate(self) -> None:
        if self.view.animated:
            self.view.animate(False)
        elif self.apply():
            self.view.animate(True)
        self._applied()
        self._enable()


class FrameDialog(ResultDialog):
    TITLE = "Display Frame Forces/Stresses"
    ATTRIBUTE = DISPLAY = "forces"
    OPTIONS = FrameOptions

    def _build(self) -> None:
        self.steps, g = self._group("Multivalued Options", self.left)
        self.step = Choice(self)
        for k, (v, text) in enumerate((("both", "Envelope (Max and Min)"), ("max", "Max"), ("min", "Min"))):
            g.addWidget(self.step.add(v, text), 0, k)
        _, g = self._group("Display Type", self.left)
        self.type = Choice(self)
        g.addWidget(self.type.add(False, "Force"), 0, 0)
        g.addWidget(self.type.add(True, "Stress"), 0, 1)
        self.force_box, g = self._group("Component", self.left)
        self.force = Choice(self)
        for k, (c, text) in enumerate(FORCE_NAMES.items()):
            g.addWidget(self.force.add(c, f"{text} ({c})"), k % 3, k // 3)
        self.stress_box, g = self._group("Component", self.left)
        self.stress = Choice(self)
        tips = {"S11": "Axial stress", "S12": "Shear stress along axis 2", "S13": "Shear stress along axis 3",
                "SMax": "Largest principal stress", "SMin": "Smallest principal stress", "SVM": "Von Mises stress"}
        for k, c in enumerate(FRAME_STRESSES):
            g.addWidget(self.stress.add(c, c, tips[c]), k % 3, k // 3)
        g.addWidget(QLabel("Stress Point"), 3, 0)
        self.point = QComboBox()
        for v, text in (("maxmin", "Stress Max/Min"), ("max", "Stress Max"), ("min", "Stress Min"),
                        *((n, f"{n}" + (" (centroid)" if n == 0 else "")) for n in point_numbers(self.doc))):
            self.point.addItem(text, v)
        self.point.setToolTip("Numbers from the bottom right to the top left of the section, axis 2 up, axis 3 to the left")
        g.addWidget(self.point, 3, 1)
        self._scaling("Scaling for Diagram", self.left)
        _, g = self._group("Options for Diagram", self.left)
        self.fill = Choice(self)
        for k, (v, text) in enumerate((("fill", "Fill Diagram"), ("contours", "Fill Diagram Contours"), ("none", "Outline Only"))):
            g.addWidget(self.fill.add(v, text), 0, k)
        self.values = QCheckBox("Show Values")
        g.addWidget(self.values, 1, 0)
        self.type.group.buttonToggled.connect(lambda *_: self._type_changed())

    def _type_changed(self) -> None:
        self.scaling.set("auto")            # a scale for forces does not fit stresses
        self._enable()

    def _show(self, o: FrameOptions) -> None:
        self.step.set(o.step)
        self.type.set(o.stress)
        self.force.set(o.component)
        self.stress.set(o.stress_component)
        self.point.setCurrentIndex(max(0, self.point.findData(o.point)))
        self._show_scale(o.scale, self.view._last_force_scale)
        self.fill.set(o.fill)
        self.values.setChecked(o.values)
        self._enable()

    def _enable(self) -> None:
        stress, env = self.type.value(), self.envelope()
        self.force_box.setVisible(not stress)
        self.stress_box.setVisible(bool(stress))
        for c, b in self.stress.buttons.items():
            b.setEnabled(available(c, env))
        if not available(self.stress.value(), env):
            self.stress.set("S11")
        self.steps.setEnabled(env)
        self.scale.setEnabled(self.scaling.value() == "user")

    def _read(self) -> FrameOptions:
        return FrameOptions(self.type.value(), self.force.value(), self.stress.value(), self.point.currentData(), self.step.value(),
                            self._read_scale(), self.fill.value(), self.values.isChecked())


class ShellDialog(ResultDialog):
    TITLE = "Display Shell Forces/Stresses"
    ATTRIBUTE = DISPLAY = "shell"
    OPTIONS = ShellOptions

    def _build(self) -> None:
        self.steps, g = self._group("Multivalued Options", self.left)
        self.step = Choice(self)
        g.addWidget(self.step.add("max", "Envelope Max"), 0, 0)
        g.addWidget(self.step.add("min", "Envelope Min"), 0, 1)
        _, g = self._group("Contour Range", self.left)
        self._range(g, 0)
        _, g = self._group("Stress Averaging", self.left)
        self.averaging = Choice(self)
        g.addWidget(self.averaging.add("none", "None"), 0, 0)
        g.addWidget(self.averaging.add("all", "At All Joints"), 1, 0)
        g.addWidget(self.averaging.add("groups", "Over Groups", "Only between shells of the same chosen group; other shells are not averaged"),
                    2, 0)
        self.groups = QListWidget()
        self.groups.setMaximumHeight(90)
        for n, group in self.doc.model.groups.items():
            if group.shells:
                it = QListWidgetItem(n, self.groups)
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Unchecked)
        g.addWidget(self.groups, 0, 1, 3, 1)
        _, g = self._group("Miscellaneous Options", self.left)
        self.deformed, self.continuous = QCheckBox("Show Deformed Shape"), QCheckBox("Show Continuous Contours")
        g.addWidget(self.deformed, 0, 0)
        g.addWidget(self.continuous, 1, 0)
        _, g = self._group("Component Type", self.right)
        self.type = Choice(self)
        g.addWidget(self.type.add(False, "Resultant Forces"), 0, 0)
        g.addWidget(self.type.add(True, "Shell Stresses"), 1, 0)
        self.force_box, g = self._group("Component", self.right)
        self.force = Choice(self)
        for col, names in enumerate((SHELL_MEMBRANE, SHELL_BENDING, SHELL_SHEAR)):
            for row, c in enumerate(names):
                g.addWidget(self.force.add(c, c), row, col)
        self.stress_box, g = self._group("Component", self.right)
        self.stress = Choice(self)
        for col, names in enumerate((SHELL_FACE_STRESSES, ("S13", "S23", "SMaxV"))):
            for row, c in enumerate(names):
                g.addWidget(self.stress.add(c, c), row, col)
        self.face_box, g = self._group("Face", self.right)
        self.face = Choice(self)
        g.addWidget(self.face.add(True, "Top (+3)"), 0, 0)
        g.addWidget(self.face.add(False, "Bottom (-3)"), 0, 1)
        for c in (self.type, self.stress, self.averaging):
            c.group.buttonToggled.connect(lambda *_: self._enable())

    def _show(self, o: ShellOptions) -> None:
        self.step.set(o.step)
        self._show_range(o.range)
        self.averaging.set(o.averaging)
        for k in range(self.groups.count()):
            it = self.groups.item(k)
            it.setCheckState(Qt.Checked if it.text() in o.groups else Qt.Unchecked)
        self.deformed.setChecked(o.deformed)
        self.continuous.setChecked(o.continuous)
        self.type.set(o.stress)
        self.force.set(o.component)
        self.stress.set(o.stress_component)
        self.face.set(o.top)
        self._enable()

    def _enable(self) -> None:
        stress, env = bool(self.type.value()), self.envelope()
        self.force_box.setVisible(not stress)
        self.stress_box.setVisible(stress)
        self.face_box.setVisible(stress)
        self.face_box.setEnabled(self.stress.value() in SHELL_FACE_STRESSES)
        for choice, default in ((self.force, "M11"), (self.stress, "S11")):
            for c, b in choice.buttons.items():
                b.setEnabled(available(c, env))
            if choice.value() is not None and not available(choice.value(), env):
                choice.set(default)
        self.steps.setEnabled(env)
        self.deformed.setEnabled(not env)
        self.groups.setEnabled(self.averaging.value() == "groups")
        for w in (self.lo, self.hi):
            w.setEnabled(self.ranging.value() == "user")

    def _read(self) -> ShellOptions:
        groups = tuple(it.text() for it in map(self.groups.item, range(self.groups.count())) if it.checkState() == Qt.Checked)
        if self.averaging.value() == "groups" and not groups:
            raise ValueError("Stress averaging over groups: choose at least one group with shells")
        return ShellOptions(self.type.value(), self.force.value(), self.stress.value(), self.face.value(), self.step.value(),
                            self._read_range(), self.averaging.value(), groups, self.deformed.isChecked() and not self.envelope(),
                            self.continuous.isChecked())


class LoadsDialog(ResultDialog):
    """The types that the load case does not have are grey."""

    TITLE = "Display Assigned Loads"
    ATTRIBUTE = DISPLAY = "loads"
    OPTIONS = LD.LoadDisplay
    CASES = ("Load Case", "Load Case Name")

    def _cases(self):
        return list(self.doc.model.load_cases)

    def _build(self) -> None:
        self.type = Choice(self)
        _, g = self._group("Load Type", self.left)
        for row, t in enumerate((LD.ALL, LD.JOINT)):
            g.addWidget(self.type.add(t, LD.TYPES[t]), row, 0)
        _, g = self._group("Frames", self.left)
        for row, (t, text) in enumerate(LD.FRAME_TYPES.items()):
            g.addWidget(self.type.add(t, text), row, 0)
        self.joints = QCheckBox("Show Joint Loads with Span Loads")
        g.addWidget(self.joints, len(LD.FRAME_TYPES), 0)
        _, g = self._group("Shells", self.right)
        for row, (t, text) in enumerate(LD.SHELL_TYPES.items()):
            g.addWidget(self.type.add(t, text), row, 0)
        self.direction, self.face = QComboBox(), QComboBox()
        g.addWidget(QLabel("Direction"), 0, 1)
        g.addWidget(self.direction, 0, 2)
        g.addWidget(QLabel("Face"), 1, 1)
        g.addWidget(self.face, 1, 2)
        self.style_box, g = self._group("Shell Loads as", self.right)
        self.style = Choice(self)
        g.addWidget(self.style.add(False, "Arrows"), 0, 0)
        g.addWidget(self.style.add(True, "Contours"), 0, 1)
        _, g = self._group("Values", self.right)
        self.values, self.corners = QCheckBox("Show Values"), QCheckBox("At the Corners of Shells")
        g.addWidget(self.values, 0, 0)
        g.addWidget(self.corners, 1, 0)
        self.type.group.buttonToggled.connect(lambda *_: self._enable())
        self.style.group.buttonToggled.connect(lambda *_: self._enable())
        self.values.toggled.connect(lambda _: self._enable())
        self.case.currentTextChanged.connect(lambda _: self._fill())
        self._fill()

    def _fill(self) -> None:
        """The types, directions and faces of the loads of the case."""
        m, case = self.doc.model, self.case.currentText()
        lc = m.load_cases[case]
        self.found = LD.types_in(self.doc, case)
        for box, names in ((self.direction, LD.directions_in(lc)), (self.face, LD.faces_in(m, lc))):
            old = box.currentData()
            box.clear()
            if len(names) != 1:
                box.addItem("All" if box is self.direction else "Both", None)
            for n in names:
                box.addItem(n.capitalize() if box is self.face else n, n)
            box.setCurrentIndex(max(0, box.findData(old)))

    def _show(self, o: LD.LoadDisplay) -> None:
        self.type.set(o.type)
        self.direction.setCurrentIndex(max(0, self.direction.findData(o.direction)))
        self.face.setCurrentIndex(max(0, self.face.findData(o.face)))
        self.style.set(o.contours)
        self.values.setChecked(o.values)
        self.corners.setChecked(o.corners)
        self.joints.setChecked(o.joint_loads)
        self._enable()

    def _enable(self) -> None:
        if self.type.value() not in self.found:
            self.type.set(LD.ALL)
        t = self.type.value()
        for k, b in self.type.buttons.items():
            b.setEnabled(k in self.found)
        self.joints.setEnabled(t in (LD.FRAME_FORCES, LD.FRAME_MOMENTS))
        self.direction.setEnabled(t == LD.SHELL_UNIFORM)
        self.face.setEnabled(t == LD.SHELL_PRESSURE)
        self.style_box.setEnabled(t in LD.SHELL_TYPES)
        self.corners.setEnabled(self.values.isChecked() and bool(self.found & (set(LD.SHELL_TYPES) - {LD.SHELL_UNIFORM})))

    def _read(self) -> LD.LoadDisplay:
        t = self.type.value()
        direction = self.direction.currentData() if t == LD.SHELL_UNIFORM else None
        face = self.face.currentData() if t == LD.SHELL_PRESSURE else None
        o = LD.LoadDisplay(t, direction, face, bool(self.style.value()) and t in LD.SHELL_TYPES, self.values.isChecked(),
                           self.corners.isChecked(), self.joints.isChecked())
        if o.contours:
            LD.contour_values(self.doc.model, self.doc.model.load_cases[self.case.currentText()], o)     # one direction, one face
        return o


RESULT_DIALOGS = {"loads": LoadsDialog, "deformed": DeformedDialog, "forces": FrameDialog, "shell": ShellDialog}
