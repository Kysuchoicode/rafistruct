"""Dock with the model tree."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDockWidget, QTreeWidget, QTreeWidgetItem

from .document import Document
from .outline import Entry, outline


class ModelTree(QDockWidget):
    opened = Signal(str, str)  # action and name of the entry that was double clicked
    OPEN_AT_START = {"Project", "Properties", "Structural Objects", "Loads"}

    def __init__(self, parent=None):
        super().__init__("Model", parent)
        self.setObjectName("model_dock")
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setExpandsOnDoubleClick(False)
        self.tree.itemDoubleClicked.connect(self._open)
        self.setWidget(self.tree)
        self._shown = None
        self._expanded = set(self.OPEN_AT_START)

    def _open(self, item: QTreeWidgetItem) -> None:
        action, name = item.data(0, Qt.UserRole)
        if action:
            self.opened.emit(action, name)
        else:
            item.setExpanded(not item.isExpanded())

    @staticmethod
    def _key(item: QTreeWidgetItem) -> str:
        """Title without the number, which changes with the model."""
        return item.text(0).split(" (")[0]

    def show_model(self, doc: Document) -> None:
        entries = outline(doc)
        if entries == self._shown:
            return
        bar = self.tree.verticalScrollBar()
        at = bar.value()
        if self._shown is not None:
            self._expanded = set()
            stack = [self.tree.topLevelItem(k) for k in range(self.tree.topLevelItemCount())]
            while stack:
                it = stack.pop()
                if it.isExpanded():
                    self._expanded.add(self._key(it))
                stack += [it.child(k) for k in range(it.childCount())]
        self._shown = entries
        self.tree.clear()
        for e in entries:
            self._add(self.tree.invisibleRootItem(), e)
        bar.setValue(at)

    def _add(self, parent: QTreeWidgetItem, e: Entry) -> None:
        it = QTreeWidgetItem(parent, [e.text])
        it.setData(0, Qt.UserRole, (e.action, e.name))
        for c in e.children:
            self._add(it, c)
        it.setExpanded(self._key(it) in self._expanded)
