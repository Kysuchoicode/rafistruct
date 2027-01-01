"""Window for input / result data tables and Excel export; Edit > Interactive Database Editing (step 16.4)."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QAbstractTableModel, QLocale, QModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox,
                               QHBoxLayout, QHeaderView, QLabel, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QSpinBox, QStyledItemDelegate, QTableView,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import APP_NAME
from ..assistant.changes import DELETE
from . import table_editing as TE
from .dialogs import buttons, hint_label, warn
from .document import Document, EditCancelled
from .icons import icon
from .results import build_table, input_tables, result_tables, value_text


class TableModel(QAbstractTableModel):
    def __init__(self, headers, rows):
        super().__init__()
        self.headers, self.rows = headers, rows

    def rowCount(self, parent=QModelIndex()):
        return len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def data(self, index, role=Qt.DisplayRole):
        v = self.rows[index.row()][index.column()]
        if role == Qt.DisplayRole:
            return value_text(v)
        if role == Qt.UserRole:
            return v
        if role == Qt.TextAlignmentRole and isinstance(v, (int, float)):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            return self.headers[section] if orientation == Qt.Horizontal else str(section + 1)
        return None


class TablesDialog(QDialog):
    """Choose the tables to view / export (like Display Tables)."""

    def __init__(self, doc: Document, parent=None, export=False, print_them=False):
        super().__init__(parent)
        self.setWindowTitle("Export Tables to Excel" if export else "Print Tables" if print_them else "Choose Tables")
        self.resize(560, 460)
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        lay.addLayout(left, 3)
        self.tables = QListWidget()
        results = result_tables(doc)
        for group, names, enabled in (("INPUT", input_tables(doc), True),
                                      ("RESULTS", results, doc.analysis is not None)):
            head = QListWidgetItem(group + ("" if enabled else " (not analysed)"))
            head.setFlags(Qt.NoItemFlags)
            self.tables.addItem(head)
            for n in names:
                it = QListWidgetItem("   " + n)
                it.setData(Qt.UserRole, n)
                it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled if enabled else Qt.NoItemFlags)
                checked = enabled and (n in results or not doc.analysis)
                it.setCheckState(Qt.Checked if checked else Qt.Unchecked)
                self.tables.addItem(it)
        left.addWidget(QLabel("Tables"))
        left.addWidget(self.tables)
        right = QVBoxLayout()
        lay.addLayout(right, 2)
        right.addWidget(QLabel("Load cases / combinations"))
        self.cases = QListWidget()
        for c in doc.result_cases():
            it = QListWidgetItem(c)
            it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            it.setCheckState(Qt.Checked)
            self.cases.addItem(it)
        right.addWidget(self.cases)
        h = QHBoxLayout()
        h.addWidget(QLabel("Stations per frame"))
        self.stations = QSpinBox(minimum=2, maximum=51, value=5)
        h.addWidget(self.stations)
        right.addLayout(h)
        right.addWidget(buttons(self, "Export Excel..." if export else "OK" if print_them else "Show Tables"))

    def selected_tables(self) -> List[str]:
        return [self.tables.item(i).data(Qt.UserRole) for i in range(self.tables.count())
                if self.tables.item(i).data(Qt.UserRole)
                and self.tables.item(i).checkState() == Qt.Checked]

    def selected_cases(self) -> List[str]:
        return [self.cases.item(i).text() for i in range(self.cases.count())
                if self.cases.item(i).checkState() == Qt.Checked]


class TablesWindow(QWidget):
    def __init__(self, doc: Document, names, cases, n_stations, parent=None):
        super().__init__(parent, Qt.Window)
        self.doc, self.names, self.cases, self.n_stations = doc, names, cases, n_stations
        self.design = doc.design          # the main window closes the window when it is outdated
        self.setWindowTitle(f"Data Tables - {APP_NAME}")
        self.setWindowIcon(icon("tables"))
        self.resize(980, 560)
        lay = QVBoxLayout(self)
        h = QHBoxLayout()
        lay.addLayout(h)
        h.addWidget(QLabel("Table:"))
        self.combo = QComboBox()
        self.combo.addItems(names)
        h.addWidget(self.combo, 1)
        h.addWidget(QLabel("Filter:"))
        from PySide6.QtWidgets import QLineEdit
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("type a node / frame / case name...")
        h.addWidget(self.filter, 1)
        copy = QPushButton("Copy")
        copy.setToolTip("Copy the table shown to paste into Excel")
        copy.clicked.connect(self.copy)
        h.addWidget(copy)
        xls = QPushButton(icon("excel"), "Export Excel...")
        xls.clicked.connect(self.export)
        h.addWidget(xls)
        self.view = QTableView()
        self.view.setSortingEnabled(True)
        self.view.setAlternatingRowColors(True)
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        lay.addWidget(self.view)
        self.info = QLabel()
        lay.addWidget(self.info)
        self.proxy = QSortFilterProxyModel()
        self.proxy.setFilterKeyColumn(-1)
        self.proxy.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.proxy.setSortRole(Qt.UserRole)
        self.view.setModel(self.proxy)
        self.filter.textChanged.connect(self._filter)
        self.combo.currentTextChanged.connect(self.show_table)
        self.show_table(self.combo.currentText())

    def _filter(self, text):
        self.proxy.setFilterFixedString(text)
        self.info.setText(f"{self.proxy.rowCount()} rows")

    def show_table(self, name):
        if not name:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            h, rows = build_table(self.doc, name, self.cases, self.n_stations)
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, APP_NAME, str(exc))
            return
        QApplication.restoreOverrideCursor()
        self.model = TableModel(h, rows)
        self.proxy.setSourceModel(self.model)
        self.view.resizeColumnsToContents()
        self.info.setText(f"{len(rows)} rows")

    def copy(self):
        m = self.proxy
        lines = ["\t".join(self.model.headers)]
        for r in range(m.rowCount()):
            lines.append("\t".join(str(m.data(m.index(r, c), Qt.UserRole))
                                   for c in range(m.columnCount())))
        QApplication.clipboard().setText("\n".join(lines))
        self.info.setText(f"Copied {m.rowCount()} rows, ready to paste into Excel")

    def export(self):
        main = self.parent()
        main.export_excel(self.names, self.cases, self.n_stations)


# --- Interactive Database Editing ----------------------------------------------------------------------------------
class EditModel(QAbstractTableModel):
    """The cells as text. The model of the structure is not touched here."""

    def __init__(self, headers: List[str], rows: TE.Cells, numbers: Sequence[bool]):
        super().__init__()
        self.headers, self.rows, self.numbers = headers, rows, numbers
        self.wrong: Dict[Tuple[int, Optional[int]], str] = {}
        self.steps: List[TE.Cells] = []         # for Undo inside the table

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headers)

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

    def data(self, index, role=Qt.DisplayRole):
        r, c = index.row(), index.column()
        if role in (Qt.DisplayRole, Qt.EditRole):
            return self.rows[r][c]
        fault = self.wrong.get((r, c), self.wrong.get((r, None)))
        if fault and role == Qt.BackgroundRole:
            return QColor("#F4B6B0")
        if fault and role == Qt.ForegroundRole:
            return QColor("#401010")
        if fault and role == Qt.ToolTipRole:
            return fault
        if role == Qt.TextAlignmentRole and self.numbers[c]:
            return int(Qt.AlignRight | Qt.AlignVCenter)
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            return self.headers[section] if orientation == Qt.Horizontal else str(section + 1)
        return None

    def setData(self, index, value, role=Qt.EditRole):
        if role != Qt.EditRole or self.rows[index.row()][index.column()] == str(value):
            return False
        self.change([(index.row(), index.column())], str(value))
        return True

    def change(self, at: Sequence[Tuple[int, int]], text: str) -> None:
        self.steps.append([list(r) for r in self.rows])
        for r, c in at:
            self.rows[r][c] = text
            self.wrong.pop((r, c), None)
            self.wrong.pop((r, None), None)
        self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(self.headers) - 1))

    def set_rows(self, rows: TE.Cells, step: bool = True) -> None:
        if step:
            self.steps.append(self.rows)
        self.beginResetModel()
        self.rows, self.wrong = rows, {}
        self.endResetModel()

    def undo(self) -> None:
        if self.steps:
            self.set_rows(self.steps.pop(), step=False)

    def show_faults(self, faults: Sequence[TE.Fault]) -> None:
        self.wrong = {}
        for f in faults:
            if f.row is not None:
                self.wrong.setdefault((f.row, f.column), f.text)
        if self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(self.headers) - 1))


class CellView(QTableView):
    """Table with its own keys for copy, paste, delete and undo."""

    def __init__(self, keys):
        super().__init__()
        self.keys = keys

    def keyPressEvent(self, event):
        for key, fn in self.keys:
            if event.matches(key):
                event.accept()
                return fn()
        super().keyPressEvent(event)


class ChoiceDelegate(QStyledItemDelegate):
    """A list to choose from in the columns whose texts are known; typing works too."""

    def __init__(self, dialog: "EditTablesDialog"):
        super().__init__(dialog)
        self.dialog = dialog

    def createEditor(self, parent, option, index):
        choices = TE.TABLES[self.dialog.table].columns[index.column()].choices
        if choices is None:
            return super().createEditor(parent, option, index)
        box = QComboBox(parent)
        box.setEditable(True)
        box.setInsertPolicy(QComboBox.NoInsert)
        box.addItems(list(choices(self.dialog.doc.model)))
        return box

    def setEditorData(self, editor, index):
        if isinstance(editor, QComboBox):
            return editor.setEditText(index.data(Qt.EditRole))
        super().setEditorData(editor, index)

    def setModelData(self, editor, model, index):
        if isinstance(editor, QComboBox):
            return model.setData(index, editor.currentText())
        super().setModelData(editor, model, index)


class ChangesDialog(QDialog):
    """What the table would change in the model, before it does."""

    MOST = 1000

    def __init__(self, c: TE.Check, results: bool, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Changes of the Model")
        self.resize(820, 460)
        lay = QVBoxLayout(self)
        gone = sum(len(x.names) for x in c.changes if x.action == DELETE)
        text = f"{sum(len(x.names) for x in c.changes)} changes"
        if gone:
            text += f", <b>{gone} of them delete something</b>"
        lay.addWidget(QLabel(text + ". Edit > Undo takes all of them back in one step."))
        shown = c.changes[:self.MOST]
        self.view = QTableWidget(len(shown), 4)
        self.view.setHorizontalHeaderLabels(["Action", "What", "Names", "Values"])
        self.view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.view.verticalHeader().hide()
        self.view.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        for r, x in enumerate(shown):
            n = len(x.names)
            for k, value in enumerate((x.action, x.what if n == 1 else f"{x.what} ({n})", x.names_text(), x.text)):
                it = QTableWidgetItem(value)
                it.setToolTip(", ".join(x.names[:200]) if k == 2 else value)
                if x.action == DELETE:
                    font = it.font()
                    font.setBold(True)
                    it.setFont(font)
                self.view.setItem(r, k, it)
        for k, width in enumerate((60, 170, 180)):
            self.view.setColumnWidth(k, width)
        lay.addWidget(self.view)
        notes = [f"{x.kind.capitalize()}: {x.text}" for x in c.problems[:8]]
        if len(c.problems) > 8:
            notes.append(f"{len(c.problems) - 8} more; Analyze > Check Model shows all of them.")
        if len(c.changes) > self.MOST:
            notes.insert(0, f"The list shows {self.MOST} of {len(c.changes)} rows.")
        if results:
            notes.append("The analysis results will be deleted.")
        if notes:
            lay.addWidget(hint_label("\n".join(notes)))
        bb = buttons(self, "Change the Model")
        bb.button(QDialogButtonBox.Cancel if gone else QDialogButtonBox.Ok).setDefault(True)
        lay.addWidget(bb)


class EditTablesDialog(QDialog):
    """Edit > Interactive Database Editing. One table at a time; the model changes only with Apply, all rows or none."""

    def __init__(self, doc: Document, parent=None):
        super().__init__(parent, Qt.Window)
        self.doc, self.table = doc, next(iter(TE.TABLES))
        self.setWindowTitle(f"Interactive Database Editing - {APP_NAME}")
        self.setWindowIcon(icon("tables"))
        self.resize(1040, 640)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        lay.addLayout(top)
        top.addWidget(QLabel("Table"))
        self.combo = QComboBox()
        self.combo.addItems(list(TE.TABLES))
        top.addWidget(self.combo, 1)
        top.addWidget(QLabel("Decimal separator"))
        self.decimal = QComboBox()
        for text, sign in (("Point: 1.5", "."), ("Comma: 1,5", ",")):
            self.decimal.addItem(text, sign)
        self.decimal.setCurrentIndex(int(QLocale.system().decimalPoint() == ","))
        self.decimal.setToolTip("As in your Excel. Thousands are written without a separator.")
        top.addWidget(self.decimal)
        row = QHBoxLayout()
        lay.addLayout(row)
        for text, tip, fn in (("Copy Table", "The whole table with its header, to paste into Excel", self.copy_table),
                              ("Paste Whole Table", "Replace all rows by a table copied in Excel together with its header", self.paste_table),
                              ("Add Row", "An empty row at the end", self.add_row), ("Delete Rows", "The rows with selected cells", self.delete_rows),
                              ("Undo", "The last change in this table (Ctrl+Z)", lambda: self.model.undo()),
                              ("Reload", "The table as the model is now", self.reload)):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, fn=fn: fn())
            row.addWidget(b)
        row.addStretch(1)
        self.view = CellView(((QKeySequence.Copy, self.copy), (QKeySequence.Paste, self.paste), (QKeySequence.Delete, self.clear),
                              (QKeySequence.Undo, lambda: self.model.undo())))
        self.view.setAlternatingRowColors(True)
        self.view.setSelectionMode(QAbstractItemView.ContiguousSelection)
        self.view.setItemDelegate(ChoiceDelegate(self))
        lay.addWidget(self.view, 1)
        self.list = QListWidget()
        self.list.setMaximumHeight(130)
        self.list.setToolTip("Click a line to go to its cell")
        self.list.itemClicked.connect(self._go)
        self.list.hide()
        lay.addWidget(self.list)
        self.info = QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        lay.addWidget(hint_label(
            "Ctrl+C and Ctrl+V work with cells of Excel. The name in the first column says which object a row is: a new name makes an object, "
            "a missing one deletes it with its loads, and a row in which only the name is new renames the object. In the load tables "
            "every row is one load. What a table does not show stays as it is."))
        bb = QDialogButtonBox()
        self.bt_check = bb.addButton("Check", QDialogButtonBox.ActionRole)
        self.bt_apply = bb.addButton("Apply...", QDialogButtonBox.ActionRole)
        close = bb.addButton("Close", QDialogButtonBox.RejectRole)
        for b in (self.bt_check, self.bt_apply, close):
            b.setAutoDefault(False)
        self.bt_check.clicked.connect(lambda: self.check())
        self.bt_apply.clicked.connect(lambda: self.apply())
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._sign = self.decimal.currentData()
        self.load()
        self.combo.currentTextChanged.connect(self._other_table)
        self.decimal.currentIndexChanged.connect(self._other_decimal)

    # --- the cells
    def load(self) -> None:
        """The chosen table as it is in the model."""
        self.loaded = TE.cells(self.doc, self.table, self._sign)
        self.model = EditModel(TE.header(self.doc, self.table), [list(r) for r in self.loaded],
                               [c.kind != "text" for c in TE.TABLES[self.table].columns])
        self.view.setModel(self.model)
        self.view.resizeColumnsToContents()
        self._show([])
        self.info.setText(f"{len(self.loaded)} rows")

    def edited(self) -> bool:
        return [r for r in self.model.rows if not TE.blank(r)] != self.loaded

    def _leave(self) -> bool:
        """Ask before typed cells are lost."""
        self._finish_cell()
        return not self.edited() or QMessageBox.question(
            self, APP_NAME, f"The changes in the table '{self.table}' were not applied. Discard them?") == QMessageBox.Yes

    def _finish_cell(self) -> None:
        """A cell in which the user still types gets its text."""
        self.view.setFocus()

    def _other_table(self, name: str) -> None:
        if name == self.table:
            return
        if self._leave():
            self.table = name
            return self.load()
        self.combo.setCurrentText(self.table)

    def _other_decimal(self, *_) -> None:
        self._finish_cell()
        old, self._sign = self._sign, self.decimal.currentData()
        swap = lambda rows: [[t.replace(old, self._sign) if n else t for t, n in zip(r, self.model.numbers)] for r in rows]
        self.loaded = swap(self.loaded)
        self.model.steps = [swap(rows) for rows in self.model.steps]
        self.model.set_rows(swap(self.model.rows), step=False)
        self._show([])

    def reload(self) -> None:
        if self._leave():
            self.load()

    def _box(self) -> Optional[Tuple[int, int, int, int]]:
        """First and last row, first and last column of the selected cells."""
        at = self.view.selectionModel().selectedIndexes()
        if not at:
            return None
        r, c = [i.row() for i in at], [i.column() for i in at]
        return min(r), max(r), min(c), max(c)

    def copy(self) -> None:
        box = self._box()
        if box:
            a, b, c, d = box
            QApplication.clipboard().setText(TE.to_clipboard(r[c:d + 1] for r in self.model.rows[a:b + 1]))

    def copy_table(self) -> None:
        self._finish_cell()
        QApplication.clipboard().setText(TE.to_clipboard([self.model.headers, *self.model.rows]))
        self.info.setText(f"Copied {len(self.model.rows)} rows with their header, ready to paste into Excel")

    def paste(self) -> None:
        box = self._box() or (0, 0, 0, 0)
        try:
            rows = TE.paste(self.doc, self.table, self.model.rows, QApplication.clipboard().text(), box[0], box[2])
        except ValueError as exc:
            return warn(self, str(exc))
        self._new_rows(rows, box[0], box[2])

    def paste_table(self) -> None:
        self._finish_cell()
        try:
            rows = TE.whole_table(self.doc, self.table, QApplication.clipboard().text())
        except ValueError as exc:
            return warn(self, str(exc))
        self._new_rows(rows)
        self.info.setText(f"{len(rows)} rows from the clipboard, {len(self.loaded)} in the model. Check shows what is wrong, Apply what would change.")

    def _new_rows(self, rows: TE.Cells, row: int = 0, column: int = 0) -> None:
        self.model.set_rows(rows)
        self._show([])
        self.view.setCurrentIndex(self.model.index(row, column))

    def add_row(self) -> None:
        self._finish_cell()
        self._new_rows([*self.model.rows, [""] * len(self.model.headers)], len(self.model.rows))
        self.view.scrollToBottom()

    def delete_rows(self) -> None:
        self._finish_cell()
        box = self._box()
        if box:
            self._new_rows(self.model.rows[:box[0]] + self.model.rows[box[1] + 1:], min(box[0], len(self.model.rows) - 1))

    def clear(self) -> None:
        box = self._box()
        if box:
            self.model.change([(r, c) for r in range(box[0], box[1] + 1) for c in range(box[2], box[3] + 1)], "")

    # --- check and apply
    def _show(self, faults: Sequence[TE.Fault]) -> None:
        self.model.show_faults(faults)
        self.list.clear()
        for f in faults:
            it = QListWidgetItem(f.text if f.row is None else f"Row {f.row + 1}: {f.text}")
            it.setData(Qt.UserRole, (f.row, f.column or 0))
            self.list.addItem(it)
        self.list.setVisible(bool(faults))

    def _go(self, item: QListWidgetItem) -> None:
        row, column = item.data(Qt.UserRole)
        if row is not None and row < len(self.model.rows):
            index = self.model.index(row, column)
            self.view.setCurrentIndex(index)
            self.view.scrollTo(index)

    def check(self) -> Optional[TE.Check]:
        """None if something is wrong."""
        self._finish_cell()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            c = TE.check(self.doc, self.table, self.model.rows, self._sign)
        finally:
            QApplication.restoreOverrideCursor()
        self._show(c.faults)
        n = len(c.faults)
        if n:
            self.info.setText(f"{n} fault{'s' if n > 1 else ''}. The model was not changed.")
            self._go(self.list.item(0))
            return None
        self.info.setText("Nothing is wrong. " + ("Apply shows the changes first." if c.changes else "The table changes nothing in the model."))
        return c

    def apply(self) -> bool:
        c = self.check()
        if c is None or not c.changes:
            return False
        if ChangesDialog(c, self.doc.analysis is not None, self).exec() != QDialog.Accepted:
            self.info.setText("The model was not changed.")
            return False
        try:
            TE.apply(self.doc, self.table, c)
        except EditCancelled:
            self.info.setText("The model is locked and was not changed.")
            return False
        self.load()
        self.info.setText(f"The model was changed: {sum(len(x.names) for x in c.changes)} changes. {len(self.loaded)} rows.")
        return True

    def reject(self) -> None:
        if self._leave():
            super().reject()
