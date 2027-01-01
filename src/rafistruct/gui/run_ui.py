"""Dialogs of the Analyze menu and the message list."""
from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDockWidget, QFormLayout, QHBoxLayout,
                               QListWidget, QListWidgetItem, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ..model import DOF_NAMES, STRUCTURE_TYPES
from .checks import ERROR, INFO, Message
from .dialogs import buttons, hint_label
from .document import Document
from .preferences import readable

NOT_RUN = "Not run"


class RunDialog(QDialog):
    """Analyze > Run Analysis: which load cases to run."""

    KINDS = {"linear": "Linear static", "nonlinear_static": "Nonlinear static"}

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Load Cases to Run")
        self.resize(560, 380)
        self.cases = [*doc.model.load_cases, *doc.model.spectrum_cases]
        lay = QVBoxLayout(self)
        t = self.table = QTableWidget(len(self.cases), 4)
        t.setHorizontalHeaderLabels(["Load case", "Type", "Status", "Run"])
        t.verticalHeader().hide()
        t.setSelectionBehavior(QTableWidget.SelectRows)
        t.setEditTriggers(QTableWidget.NoEditTriggers)
        for r, name in enumerate(self.cases):
            lc = doc.model.load_cases.get(name)
            kind = "Response spectrum" if lc is None else \
                self.KINDS[lc.analysis] + (f", continues {lc.initial_case}" if lc.initial_case else "")
            for c, text in enumerate((name, kind, doc.case_status.get(name, NOT_RUN))):
                t.setItem(r, c, QTableWidgetItem(text))
            it = QTableWidgetItem()
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
            it.setCheckState(Qt.Unchecked if name in doc.not_run else Qt.Checked)
            t.setItem(r, 3, it)
        t.resizeColumnsToContents()
        t.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(t)
        row = QHBoxLayout()
        for text, state in (("Run All", True), ("Run None", False)):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, s=state: self._set_all(s))
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        self.modes = QCheckBox("Free vibration (periods and mode shapes) also without a response spectrum case")
        self.modes.setChecked(doc.run_modes)
        lay.addWidget(self.modes)
        lay.addWidget(hint_label("Combinations of cases that are not run have no results. The case that a nonlinear case "
                                 "continues is always run with it. The model is locked after the run."))
        self.box = buttons(self, "Run Now")
        lay.addWidget(self.box)
        t.itemChanged.connect(lambda *_: self._enable())
        self._enable()

    def _enable(self) -> None:
        self.box.button(QDialogButtonBox.Ok).setEnabled(len(self.not_run()) < len(self.cases))

    def _set_all(self, run: bool) -> None:
        for r in range(len(self.cases)):
            self.table.item(r, 3).setCheckState(Qt.Checked if run else Qt.Unchecked)

    def not_run(self) -> List[str]:
        return [n for r, n in enumerate(self.cases) if self.table.item(r, 3).checkState() != Qt.Checked]


class AnalysisOptionsDialog(QDialog):
    """Analyze > Set Analysis Options: structure type (active degrees of freedom)."""

    OTHER = "Other"

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Analysis Options")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.kind = QComboBox()
        self.kind.addItems([*STRUCTURE_TYPES, self.OTHER])
        fl.addRow("Structure type", self.kind)
        row = QHBoxLayout()
        self.dofs = []
        for name, on in zip(DOF_NAMES, doc.model.active_dofs):
            w = QCheckBox(name)
            w.setChecked(on)
            row.addWidget(w)
            self.dofs.append(w)
        fl.addRow("Active degrees of freedom", row)
        lay.addWidget(hint_label(
            "Degrees of freedom without a check mark are zero at every node of the model, and loads along them do nothing. "
            "In the truss types the nodes cannot turn, but the frames can still bend between them: release the end "
            "moments of the members, or load only the nodes."))
        lay.addWidget(buttons(self))
        self.kind.textActivated.connect(self._pick)
        for w in self.dofs:
            w.toggled.connect(self._show_kind)
        self._show_kind()

    def _pick(self, name: str) -> None:
        for w, on in zip(self.dofs, STRUCTURE_TYPES.get(name, self.active_dofs())):
            w.blockSignals(True)
            w.setChecked(on)
            w.blockSignals(False)

    def _show_kind(self, *_) -> None:
        now = self.active_dofs()
        self.kind.setCurrentText(next((k for k, v in STRUCTURE_TYPES.items() if v == now), self.OTHER))

    def active_dofs(self) -> tuple:
        return tuple(w.isChecked() for w in self.dofs)


class MessagesDock(QDockWidget):
    """Problems of the model and messages of the analysis; a click selects the elements of a message."""

    picked = Signal(object)  # the objects of the message
    COLORS = {ERROR: "#B3261E", INFO: "#607080"}

    def __init__(self, parent=None):
        super().__init__("Messages", parent)
        self.setObjectName("messages_dock")
        self.list = QListWidget()
        self.list.setWordWrap(True)
        self.list.itemClicked.connect(lambda it: self.picked.emit(it.data(Qt.UserRole)))
        self.list.itemActivated.connect(lambda it: self.picked.emit(it.data(Qt.UserRole)))
        self.setWidget(self.list)

    def show_messages(self, messages: List[Message]) -> None:
        self.list.clear()
        for x in messages:
            it = QListWidgetItem(f"{x.kind.capitalize()}: {x.text}")
            it.setData(Qt.UserRole, x.objects)
            if x.kind in self.COLORS:
                it.setForeground(QColor(readable(self.COLORS[x.kind], QApplication.palette().base().color().name())))
            if x.objects:
                it.setToolTip("Click to select: " + ", ".join(f"{k} {n}" for k, n in x.objects[:10]))
            self.list.addItem(it)
        self.setWindowTitle(f"Messages ({len(messages)})" if messages else "Messages")
