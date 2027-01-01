"""View > Show Floating Property Window: what the selected objects have, to change it directly (ROADMAP 16.6). A field in which the
objects differ is empty or half ticked; it changes only when the user gives a value."""
from __future__ import annotations

from typing import Callable, Dict, List, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDockWidget, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

from .. import APP_NAME as APP
from ..model import DOF_NAMES, FIXED, FREE, PINNED
from . import properties as PR
from .dialogs import SciEdit
from .results import FRAME_COMPONENTS

KIND_TEXT = {"node": "Nodes", "frame": "Frames", "shell": "Shells", "link": "Links"}
DIFFERENT = "different"


class _Combo(QComboBox):
    """A choice that the mouse wheel does not change: the wheel scrolls the window."""

    def __init__(self):
        super().__init__()
        self.setPlaceholderText(DIFFERENT)
        self.setMinimumContentsLength(8)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)

    def wheelEvent(self, ev) -> None:
        ev.ignore()

    def show_value(self, names: Sequence[str], value) -> None:
        names = list(names)
        if [self.itemText(k) for k in range(self.count())] != names:
            self.clear()
            self.addItems(names)
        self.setCurrentIndex(-1 if value is PR.MIXED else self.findText(value))


class _Flag(QCheckBox):
    """Half ticked where the objects differ; a click then ticks it for all."""

    def __init__(self, text: str, changed: Callable[[bool], None]):
        super().__init__(text)
        self.value: object = False
        self.clicked.connect(lambda _=False: changed(self.value is not True))

    def show_value(self, value) -> None:
        self.value = value
        self.setTristate(value is PR.MIXED)
        self.setCheckState(Qt.PartiallyChecked if value is PR.MIXED else Qt.Checked if value else Qt.Unchecked)


class _Angle(SciEdit):
    def __init__(self, changed: Callable[[float], None], failed: Callable[[str], None]):
        super().__init__(0.0)
        self.changed, self.failed = changed, failed
        self.editingFinished.connect(self._finished)

    def show_value(self, value) -> None:
        self.setValue(0.0 if value is PR.MIXED else value)
        if value is PR.MIXED:
            self.clear()
        self.setPlaceholderText(DIFFERENT)
        self.setModified(False)

    def _finished(self) -> None:
        if not self.isModified():
            return
        self.setModified(False)             # a question below takes the focus, which finishes the editing again
        try:
            value = self.value()
        except ValueError:
            return self.failed(f"'{self.text()}' is not a number")
        self.changed(value)


class PropertiesPanel(QWidget):
    """One box for each kind of object in the selection."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        self.names: Dict[str, List[str]] = {}
        lay = QVBoxLayout(self)
        self.head = QLabel()
        self.head.setWordWrap(True)
        lay.addWidget(self.head)
        self.boxes: Dict[str, QGroupBox] = {}
        self.texts: Dict[str, QLabel] = {}
        self.forms: Dict[str, QFormLayout] = {}
        for kind in PR.KINDS:
            box = self.boxes[kind] = QGroupBox()
            col = QVBoxLayout(box)
            self.texts[kind] = QLabel()
            self.texts[kind].setWordWrap(True)
            col.addWidget(self.texts[kind])
            self.forms[kind] = QFormLayout()
            col.addLayout(self.forms[kind])
            lay.addWidget(box)
        lay.addStretch(1)

        self.fields: Dict[tuple, QWidget] = {}
        self._combo("frame", "section", "Frame section")
        self._combo("frame", "material", "Material")
        self._angle("frame")
        self._combo("shell", "section", "Shell section")
        self._combo("shell", "material", "Material")
        self._angle("shell")
        self._combo("link", "prop", "Link property")
        self._angle("link")

        col = self.boxes["node"].layout()
        col.addWidget(QLabel("Restraints"))
        grid = QGridLayout()
        self.restraint = [_Flag(n, lambda on, k=k: self._flag("node", "restraint", k, on)) for k, n in enumerate(DOF_NAMES)]
        for k, w in enumerate(self.restraint):
            grid.addWidget(w, k // 3, k % 3)
        col.addLayout(grid)
        row = QHBoxLayout()
        for text, value in (("Fixed", FIXED), ("Pinned", PINNED), ("Free", FREE)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, v=value: self._change("Assign restraints",
                                                                    lambda n: PR.set_restraint(self.main.doc, n, v), "node"))
            row.addWidget(b)
        col.addLayout(row)

        col = self.boxes["frame"].layout()
        grid = QGridLayout()
        grid.addWidget(QLabel("Releases"), 0, 0)
        self.release = {}
        for c, (field, text) in enumerate((("release_i", "End i"), ("release_j", "End j")), start=1):
            grid.addWidget(QLabel(text), 0, c)
            self.release[field] = [_Flag("", lambda on, f=field, k=k: self._flag("frame", f, k, on)) for k in range(6)]
            for k, w in enumerate(self.release[field]):
                grid.addWidget(w, k + 1, c)
        for k, name in enumerate(FRAME_COMPONENTS):
            grid.addWidget(QLabel(name), k + 1, 0)
        col.addLayout(grid)

    # --- fields ------------------------------------------------------------------------------------------------------
    def _combo(self, kind: str, field: str, label: str) -> None:
        w = self.fields[kind, field] = _Combo()
        w.activated.connect(lambda _: self._chosen(kind, field, w.currentText()))
        self.forms[kind].addRow(label, w)

    def _angle(self, kind: str) -> None:
        w = self.fields[kind, "angle"] = _Angle(lambda v: self._value(kind, "angle", v), self._wrong)
        self.forms[kind].addRow("Angle (degrees)", w)

    def show_document(self) -> None:
        """The values of the selection as they are in the model."""
        doc, m = self.main.doc, self.main.doc.model
        found = self.found = PR.read(doc)
        self.names = {k: v["names"] for k, v in found.items()}
        self.head.setText("" if found else "Nothing is selected. Click an object in a view to see and change its properties here.")
        self.head.setVisible(not found)
        for kind, box in self.boxes.items():
            box.setVisible(kind in found)
            if kind in found:
                names = self.names[kind]
                box.setTitle(f"{KIND_TEXT[kind][:-1]} {names[0]}" if len(names) == 1 else f"{len(names)} {KIND_TEXT[kind].lower()}")
                self.texts[kind].setText(found[kind].get("text", ""))
                self.texts[kind].setVisible("text" in found[kind])
        choices = {("frame", "section"): m.frame_sections(), ("shell", "section"): m.shell_sections, ("link", "prop"): m.link_properties,
                   ("frame", "material"): m.materials, ("shell", "material"): m.materials}
        for (kind, field), w in self.fields.items():
            if kind in found:
                value = found[kind][field]
                w.show_value(choices[kind, field], value) if field != "angle" else w.show_value(value)
        if "frame" in found:
            self.fields["frame", "material"].setEnabled(not found["frame"]["varies"])
            for field, flags in self.release.items():
                for w, value in zip(flags, found["frame"][field]):
                    w.show_value(value)
        if "node" in found:
            for w, value in zip(self.restraint, found["node"]["restraint"]):
                w.show_value(value)

    # --- changes -----------------------------------------------------------------------------------------------------
    def _change(self, label: str, change: Callable[[List[str]], object], kind: str) -> None:
        """One step of Undo; whatever happens, the fields then show the model."""
        names = list(self.names[kind])
        try:
            self.main._safe(lambda: self.main._change(label, lambda: change(names)))
        finally:
            self.show_document()

    def _wrong(self, text: str) -> None:
        self.main.statusBar().showMessage(f"{text}. The model was not changed", 8000)
        self.show_document()

    def _flag(self, kind: str, field: str, k: int, on: bool) -> None:
        self._change("Assign restraints" if kind == "node" else "End releases",
                     lambda names: PR.set_flag(self.main.doc, kind, names, field, k, on), kind)

    def _value(self, kind: str, field: str, value) -> None:
        if self.found[kind][field] == value:
            return self.show_document()
        self._change({"section": "Assign section", "prop": "Assign link property", "angle": "Local axis angle"}[field],
                     lambda names: PR.set_value(self.main.doc, kind, names, field, value), kind)

    def _chosen(self, kind: str, field: str, value: str) -> None:
        if field != "material":
            return self._value(kind, field, value)
        doc, names = self.main.doc, self.names[kind]
        shared = [u for u in PR.sections_to_change(doc, kind, names, value) if u.shared]
        only_selected = False
        if shared:
            answer = self.ask_shared(kind, value, shared, len(names))
            if answer is None:
                return self.show_document()
            only_selected = answer
        if self.found[kind]["material"] == value:
            return self.show_document()
        self._change("Material", lambda n: PR.set_material(doc, kind, n, value, only_selected), kind)

    def ask_shared(self, kind: str, material: str, shared: Sequence[PR.SectionUse], count: int):
        """True: only the selected objects, False: the whole section, None: no change."""
        what = KIND_TEXT[kind].lower()
        lines = [f"Section {u.section} is also used by " + " and ".join(
            ([f"{u.others} {what} that are not selected"] if u.others else []) +
            ([f"the varying section {', '.join(u.varying)}"] if u.varying else [])) + "." for u in shared[:6]]
        box = QMessageBox(QMessageBox.Question, APP, "\n".join(lines) + f"\n\nThe material belongs to the section. Give {material} to:",
                          parent=self.main)
        only = box.addButton(f"Only the Selected ({count}), New Section", QMessageBox.AcceptRole)
        everywhere = box.addButton("All With This Section", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(only)
        box.exec()
        return {only: True, everywhere: False}.get(box.clickedButton())


class PropertiesDock(QDockWidget):
    """Stands at the right; its title bar can be dragged to make it a window of its own."""

    def __init__(self, main):
        super().__init__("Properties", main)
        self.setObjectName("properties_dock")
        self.panel = PropertiesPanel(main)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(self.panel)
        area.setMinimumWidth(240)
        self.setWidget(area)

    def refresh(self) -> None:
        if not self.isHidden():
            self.panel.show_document()
