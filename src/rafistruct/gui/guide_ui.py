"""Help > Contents and Index: the text of guide/guide.md with its chapters, an index and a search field."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor, QTextDocument
from PySide6.QtWidgets import (QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QSplitter, QTabWidget, QTextBrowser,
                               QVBoxLayout, QWidget)

from .form_help import WORDS
from .guide import FILE, chapters, index


class GuideWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("User Guide")
        self.resize(980, 720)
        with open(FILE, encoding="utf-8") as fh:
            text = fh.read()
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.find = QLineEdit(placeholderText="Search")
        self.find.returnPressed.connect(self.search)
        b = QPushButton("Find Next")
        b.clicked.connect(self.search)
        row.addWidget(self.find, 1)
        row.addWidget(b)
        lay.addLayout(row)
        split = QSplitter()
        lay.addWidget(split, 1)
        self.tabs = QTabWidget()
        self.list = QListWidget()
        self.tabs.addTab(self.list, "Contents")
        w = QWidget()
        col = QVBoxLayout(w)
        col.setContentsMargins(0, 4, 0, 0)
        self.filter = QLineEdit(placeholderText="Type a word", clearButtonEnabled=True)
        self.filter.textChanged.connect(self._filter)
        self.index = QListWidget()
        col.addWidget(self.filter)
        col.addWidget(self.index)
        self.tabs.addTab(w, "Index")
        self.page = QTextBrowser()
        self.page.document().setDefaultStyleSheet("td, th { padding: 3px 8px; }")
        self.page.setMarkdown(text)
        split.addWidget(self.tabs)
        split.addWidget(self.page)
        split.setSizes([290, 690])
        for level, title in chapters(text):
            it = QListWidgetItem("    " * (level - 2) + title)
            it.setData(Qt.UserRole, title)
            self.list.addItem(it)
        entries = index(text, WORDS)
        names = [name for name, _ in entries]
        for name, title in entries:
            it = QListWidgetItem(name if names.count(name) == 1 else f"{name} ({title})")
            it.setData(Qt.UserRole, (name, title))
            it.setToolTip(title)
            self.index.addItem(it)
        self.list.currentItemChanged.connect(lambda it, _: it and self.go_to(it.data(Qt.UserRole)))
        self.index.currentItemChanged.connect(lambda it, _: it and self.go_to_entry(*it.data(Qt.UserRole)))

    def open_at(self, title: str) -> None:
        """Show a chapter and mark it in the contents."""
        self.tabs.setCurrentIndex(0)
        for k in range(self.list.count()):
            if self.list.item(k).data(Qt.UserRole) == title:
                self.list.setCurrentRow(k)
        self.go_to(title)

    def go_to(self, title: str) -> None:
        block = self.page.document().begin()
        while block.isValid():
            if block.blockFormat().headingLevel() and block.text() == title:
                self.page.setTextCursor(QTextCursor(block))
                bar = self.page.verticalScrollBar()
                bar.setValue(bar.value() + self.page.cursorRect().top())
                return
            block = block.next()

    def go_to_entry(self, name: str, title: str) -> None:
        """The chapter of an entry of the index, with the first place of the word in it marked."""
        self.go_to(title)
        self.page.find(name)            # not found: the start of the chapter stays

    def _filter(self, text: str) -> None:
        for k in range(self.index.count()):
            it = self.index.item(k)
            it.setHidden(text.strip().lower() not in it.text().lower())

    def search(self) -> None:
        """Next place with the text; from the start again after the last one."""
        text = self.find.text()
        if text and not self.page.find(text):
            self.page.moveCursor(QTextCursor.Start)
            self.page.find(text, QTextDocument.FindFlags())
