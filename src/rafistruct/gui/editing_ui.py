"""Commands and dialogs of roadmap step 16.1: duplicates, copied assignments, labels, named property sets. The work is done in
selecting.py, editing.py and assigns.py; ``w`` is the main window."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from .. import APP_NAME as APP
from ..model import FREE, Model
from . import assigns as AS
from . import editing as ED
from . import selecting as SE
from .dialogs import DefineListDialog, ModifiersDialog, ReleasesDialog, buttons, hint_label, warn
from .document import Document, natsorted
from .modelling_ui import ShellModifiersDialog
from .transform import nodes_of

PREFIX = {"node": "N", "frame": "F", "shell": "S", "link": "K"}
KIND_TEXT = {"node": "Nodes", "frame": "Frames", "shell": "Shells", "link": "Links"}


def _fixed(text: str) -> QTableWidgetItem:
    it = QTableWidgetItem(text)
    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
    return it


# --- duplicates ----------------------------------------------------------------------------------------------------
def select_duplicates(w) -> None:
    """Select > Select Duplicates."""
    found = SE.duplicates(w.doc.model, w.doc.tolerance)
    if not found:
        return QMessageBox.information(w, APP, "No nodes, frames, shells or links lie on one another.")
    w.doc.selection = SE.extra_objects(found)
    w.doc.notify("selection")
    w.statusBar().showMessage(f"{len(found)} places with duplicates. Selected is everything there but one object. "
                              "Edit > Merge Duplicates joins them; Delete also deletes what is connected to a selected node", 20000)


class MergeDuplicatesDialog(QDialog):
    """Edit > Merge Duplicates: what lies on one another, what stays, what is different."""

    def __init__(self, found: Sequence[SE.Duplicate], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Merge Duplicates")
        self.resize(780, 460)
        self.found = list(found)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{len(self.found)} places with duplicates. Ticked: merge."))
        self.table = QTableWidget(len(self.found), 3)
        self.table.setHorizontalHeaderLabels(["Objects", "Stays", "Not the same"])
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.verticalHeader().hide()
        self.keep: List[QComboBox] = []
        for k, d in enumerate(self.found):
            it = _fixed(f"{KIND_TEXT[d.kind]} {', '.join(d.names)}")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if d.differences else Qt.Checked)
            self.table.setItem(k, 0, it)
            c = QComboBox()
            c.addItems(d.names)
            self.keep.append(c)
            self.table.setCellWidget(k, 1, c)
            text = _fixed("; ".join(d.differences))
            text.setToolTip(text.text())
            self.table.setItem(k, 2, text)
        head = self.table.horizontalHeader()
        head.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        head.setSectionResizeMode(2, QHeaderView.Stretch)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        for text, state in (("Tick All", Qt.Checked), ("Untick All", Qt.Unchecked)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, s=state: self.tick(s))
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(hint_label(
            "Objects that are not the same are not ticked: look at them first. An element that stays keeps its own section, loads and "
            "other data; those of the elements merged into it are deleted. A node that stays keeps its own supports, springs, masses "
            "and loads and gets those of the others too. Do not merge nodes that are apart on purpose, for example at a movement joint."))
        lay.addWidget(buttons(self, "Merge"))

    def tick(self, state) -> None:
        for k in range(len(self.found)):
            self.table.item(k, 0).setCheckState(state)

    def chosen(self) -> List[Tuple[SE.Duplicate, str]]:
        return [(d, self.keep[k].currentText()) for k, d in enumerate(self.found) if self.table.item(k, 0).checkState() == Qt.Checked]


def merge_duplicates(w) -> None:
    """Edit > Merge Duplicates, of the selection or of the whole model."""
    doc = w.doc
    only = doc.selection | {("node", n) for n in nodes_of(doc, doc.selection)} if doc.selection else None
    found = SE.duplicates(doc.model, doc.tolerance, only)
    if not found:
        return QMessageBox.information(w, APP, "No nodes, frames, shells or links lie on one another" +
                                       (" in the selection." if only else "."))
    d = MergeDuplicatesDialog(found, w)
    if d.exec() != QDialog.Accepted or not d.chosen():
        return
    left: List[str] = []

    def change():
        gone, reasons = ED.merge_duplicates(doc, d.chosen())
        left.extend(reasons)
        return f"{gone} duplicates merged"
    if w._change("Merge duplicates", change) and left:
        QMessageBox.information(w, APP, "Not merged:\n\n" + "\n".join(left[:10]) +
                                (f"\nand {len(left) - 10} more" if len(left) > 10 else ""))


# --- assignments ---------------------------------------------------------------------------------------------------
def copy_assigns(w) -> None:
    """Edit > Copy Assigns."""
    try:
        text = w.assign_clipboard.copy(w.doc, w.doc.selection)
    except ValueError as exc:
        return QMessageBox.information(w, APP, f"{exc}.")
    w.statusBar().showMessage(f"Copied the assignments of {text}. Select other objects, then Edit > Paste Assigns", 10000)


class PasteAssignsDialog(QDialog):
    """Edit > Paste Assigns: tick what to give to the selected objects."""

    def __init__(self, data: Dict[str, AS.Copied], counts: Dict[str, int], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Paste Assigns")
        lay = QVBoxLayout(self)
        self.boxes: Dict[Tuple[str, str], QCheckBox] = {}
        row = QHBoxLayout()
        lay.addLayout(row)
        for kind, n in counts.items():
            src = data[kind]
            box = QGroupBox(f"From {kind} {src.name} to {n} {kind}{'s' if n != 1 else ''}")
            grid = QGridLayout(box)
            for r, (key, text) in enumerate(AS.ITEMS[kind]):
                c = self.boxes[kind, key] = QCheckBox(text)
                has = src.texts[key]
                c.setChecked(bool(has) and key != "groups")
                shown = QLabel(has if len(has) <= 45 else has[:44] + "…")
                shown.setToolTip(has)
                shown.setStyleSheet("color:#607080")
                if not has:
                    shown.setText("none")
                grid.addWidget(c, r, 0)
                grid.addWidget(shown, r, 1)
            row.addWidget(box)
        self.add_loads = QCheckBox("Add the loads to those already there (otherwise they are replaced)")
        lay.addWidget(self.add_loads)
        lay.addWidget(hint_label("What is ticked and shows \"none\" is removed from the selected objects. Groups are only joined, never "
                                 "left."))
        lay.addWidget(buttons(self, "Paste"))

    def items(self) -> Dict[str, Set[str]]:
        out: Dict[str, Set[str]] = {}
        for (kind, key), c in self.boxes.items():
            if c.isChecked():
                out.setdefault(kind, set()).add(key)
        return out


def paste_assigns(w) -> None:
    """Edit > Paste Assigns."""
    data = w.assign_clipboard.data
    if not data:
        return QMessageBox.information(w, APP, "No assignments have been copied yet. Select one object, then Edit > Copy Assigns.")
    counts = {k: len(w.doc.selected(k)) for k in SE.KINDS if k in data and w.doc.selected(k)}
    if not counts:
        return QMessageBox.information(w, APP, f"Select the {' or '.join(k + 's' for k in data)} that get the assignments.")
    d = PasteAssignsDialog(data, counts, w)
    if d.exec() == QDialog.Accepted:
        objs = set(w.doc.selection)
        w._change("Paste assigns", lambda: "Assignments pasted on "
                  f"{w.assign_clipboard.paste(w.doc, objs, d.items(), d.add_loads.isChecked())} objects")


# --- labels --------------------------------------------------------------------------------------------------------
class ChangeLabelsDialog(QDialog):
    """Edit > Change Labels: number objects by their place, or type the new labels."""

    ORDERS = (("Z, then Y, then X", "ZYX"), ("Z, then X, then Y", "ZXY"), ("X, then Y, then Z", "XYZ"), ("Y, then X, then Z", "YXZ"))

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Change Labels")
        self.resize(460, 560)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.kind, self.scope, self.order = QComboBox(), QComboBox(), QComboBox()
        for k, text in KIND_TEXT.items():
            self.kind.addItem(text, k)
        self.prefix = QLineEdit()
        self.first, self.step = QSpinBox(), QSpinBox()
        self.first.setRange(0, 10 ** 8)
        self.first.setValue(1)
        self.step.setRange(1, 10 ** 6)
        for text, key in self.ORDERS:
            self.order.addItem(text, key)
        for text, x in (("Objects", self.kind), ("Which", self.scope), ("Prefix", self.prefix), ("First number", self.first),
                        ("Increment", self.step), ("Count along", self.order)):
            fl.addRow(text, x)
        b = QPushButton("Number the List")
        b.setAutoDefault(False)
        b.clicked.connect(self.number)
        fl.addRow(b)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Label now", "New label"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        lay.addWidget(self.table)
        lay.addWidget(hint_label("New labels can also be typed in the list. Loads, groups, supports and design data follow."))
        lay.addWidget(buttons(self))
        kinds = list(KIND_TEXT)
        self.kind.setCurrentIndex(next((i for i, k in enumerate(kinds) if k != "node" and doc.selected(k)), 0))
        self.kind.currentIndexChanged.connect(self._kind)
        self.scope.currentIndexChanged.connect(self._fill)
        self._kind()

    def _kind(self, *_) -> None:
        kind = self.kind.currentData()
        n = len(self.doc.selected(kind))
        self.scope.blockSignals(True)
        self.scope.clear()
        if n:
            self.scope.addItem(f"Selected ({n})", True)
        self.scope.addItem(f"All ({len(getattr(self.doc.model, SE.KINDS[kind]))})", False)
        self.scope.blockSignals(False)
        self.prefix.setText(PREFIX[kind])
        self._fill()

    def names(self) -> List[str]:
        kind = self.kind.currentData()
        return self.doc.selected(kind) if self.scope.currentData() else natsorted(getattr(self.doc.model, SE.KINDS[kind]))

    def _fill(self, *_, new: Optional[Dict[str, str]] = None) -> None:
        names = list(new) if new else self.names()
        self.table.setRowCount(len(names))
        for k, n in enumerate(names):
            self.table.setItem(k, 0, _fixed(n))
            self.table.setItem(k, 1, QTableWidgetItem(new[n] if new else n))

    def number(self) -> None:
        self._fill(new=ED.numbered(self.doc, self.kind.currentData(), self.names(), self.prefix.text().strip(), self.first.value(),
                                   self.step.value(), self.order.currentData()))

    def value(self) -> Tuple[str, Dict[str, str]]:
        return self.kind.currentData(), {self.table.item(k, 0).text(): self.table.item(k, 1).text()
                                         for k in range(self.table.rowCount())}


def change_labels(w) -> None:
    """Edit > Change Labels."""
    d = ChangeLabelsDialog(w.doc, w)
    while d.exec() == QDialog.Accepted:             # after a label that is not possible the list is still there
        kind, new = d.value()
        if all(a == b.strip() for a, b in new.items()):
            return
        # a view keeps the names of the objects hidden in it, which would now be others
        hidden = [v.hidden for v in w.views]
        for v in w.views:
            v.hidden = set()
        if w._change("Change labels", lambda: f"{ED.change_labels(w.doc, kind, new)} labels changed"):
            return
        for v, h in zip(w.views, hidden):
            v.hidden = h


# --- named property sets -------------------------------------------------------------------------------------------
def _insert(dlg: QDialog, label: str, field) -> None:
    """A row above the values of a dialog."""
    lay = dlg.layout()
    if isinstance(lay, QFormLayout):
        lay.insertRow(0, label, field)
    else:
        row = QFormLayout()
        row.addRow(label, field)
        lay.insertLayout(0, row)


def _show_values(dlg: QDialog, values) -> None:
    if isinstance(dlg, ReleasesDialog):
        dlg._set(*([k for k, r in enumerate(end) if r] for end in values))
    else:
        for x, v in zip(dlg.vals, values):
            x.setValue(v)


def with_sets(dlg: QDialog, m: Model, kind: str) -> QDialog:
    """Add the choice of a named property set to an Assign dialog; it fills in the values."""
    sets = m.property_sets[kind]
    if sets:
        c = dlg.sets = QComboBox()
        c.addItems(["(none)", *sets])
        c.currentIndexChanged.connect(lambda k: _show_values(dlg, sets[c.currentText()]) if k else None)
        _insert(dlg, "Fill in from the set", c)
    return dlg


class PropertySetsDialog(DefineListDialog):
    """Define > Named Property Sets."""

    title = "Named Property Sets"

    def __init__(self, main, parent=None):
        self.kind = QComboBox()
        for k, text in AS.SET_KINDS.items():
            self.kind.addItem(text, k)
        super().__init__(main, parent)
        self.buttons.insertWidget(0, self.kind)
        self.kind.currentIndexChanged.connect(lambda _: self.refresh())

    @property
    def sets(self) -> Dict[str, tuple]:
        return self.doc.model.property_sets[self.kind.currentData()]

    def names(self):
        return list(self.sets)

    def describe(self, name):
        if name not in self.sets:
            return ""
        kind = self.kind.currentData()
        n = len(AS.with_values(self.doc.model, kind, self.sets[name]))
        return f"{AS.set_text(kind, self.sets[name])}\n\n{n} {'shells' if kind == 'shell_modifiers' else 'frames'} have these values"

    def _ask(self, title: str, name: str, values) -> Optional[Tuple[str, tuple]]:
        kind = self.kind.currentData()
        d = ReleasesDialog(*(values or (FREE, FREE)), self) if kind == "frame_releases" else \
            (ModifiersDialog if kind == "frame_modifiers" else ShellModifiersDialog)(
                values or (1.0,) * (8 if kind == "frame_modifiers" else 10), self)
        d.setWindowTitle(title)
        field = QLineEdit(name)
        _insert(d, "Name", field)
        field.setFocus()
        return (field.text().strip(), d.value()) if d.exec() == QDialog.Accepted else None

    def _apply(self, label: str, change, select: Optional[str]) -> None:
        try:
            with self.doc.edit(label):
                change(self.doc.model)
        except ValueError as exc:
            return warn(self, f"{exc}.")
        self.refresh(select)

    def _new(self, title: str, name: str, values) -> None:
        kind, got = self.kind.currentData(), self._ask(title, name, values)
        if got is None:
            return
        if got[0] in self.sets:
            return warn(self, f"Property set '{got[0]}' already exists.")
        self._apply("Add property set", lambda m: m.set_property_set(kind, *got), got[0])

    def add(self):
        self._new("Add Property Set", self.doc.next_name("SET", self.sets), None)

    def copy(self):
        old = self.current()
        if old:
            self._new("Copy Property Set", old + "_copy", self.sets[old])

    def modify(self):
        old, kind = self.current(), self.kind.currentData()
        got = self._ask("Modify Property Set", old, self.sets[old]) if old else None
        if got is None or got == (old, self.sets[old]):
            return
        also = AS.with_values(self.doc.model, kind, self.sets[old]) if got[1] != self.sets[old] else []
        if also:
            what = ("shell" if kind == "shell_modifiers" else "frame") + ("s have" if len(also) > 1 else " has")
            shown = ", ".join(natsorted(also)[:10]) + (f" and {len(also) - 10} more" if len(also) > 10 else "")
            r = QMessageBox.question(self, APP, f"{len(also)} {what} the former values: {shown}.\n\nGive the new values there too?",
                                     QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if r == QMessageBox.Cancel:
                return
            also = also if r == QMessageBox.Yes else []
        self._apply("Modify property set", lambda m: AS.redefine(m, kind, old, *got, also=also), got[0])

    def delete(self):
        old, kind = self.current(), self.kind.currentData()
        if old:
            self._apply("Delete property set", lambda m: m.property_sets[kind].pop(old), None)
