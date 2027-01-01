"""File > Report Setup and Create Report; Analyze > Show Last Run Details and Show Input/Log Files."""
from __future__ import annotations

import os
from dataclasses import replace
from typing import Dict, List, Sequence

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase, QImage
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from .. import APP_NAME
from . import report as RP
from . import run_details as RD
from .dialogs import buttons, hint_label
from .display import DisplayOptions
from .document import Document
from .page_layout import PageSetup

PDF, WORD = "PDF (*.pdf)", "Word (*.docx)"


def _check_list(rows: Sequence[tuple], on) -> QListWidget:
    """rows: (key, text); a key of None is a title."""
    w = QListWidget()
    for key, text in rows:
        it = QListWidgetItem(text if key is None else "   " + text)
        if key is None:
            it.setFlags(Qt.NoItemFlags)
        else:
            it.setData(Qt.UserRole, key)
            it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            it.setCheckState(Qt.Checked if key in on else Qt.Unchecked)
        w.addItem(it)
    return w


def _checked(w: QListWidget) -> List[str]:
    items = [w.item(k) for k in range(w.count())]
    return [it.data(Qt.UserRole) for it in items if it.data(Qt.UserRole) is not None and it.checkState() == Qt.Checked]


class ReportSetupDialog(QDialog):
    def __init__(self, doc: Document, setup: RP.ReportSetup, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Report Setup")
        self.resize(860, 620)
        m = doc.model
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.title = QLineEdit(setup.title)
        fl.addRow("Title", self.title)
        row = QHBoxLayout()
        lay.addLayout(row, 1)

        rows, part_now = [], ""
        for key, part, title in RP.SECTIONS:
            if part != part_now:
                rows.append((None, part.upper()))
                part_now = part
            rows.append((key, title))
        self.sections = _check_list(rows, setup.sections)
        self._column(row, QLabel("Sections"), self.sections)

        self.automatic = QCheckBox("All combinations" if m.combinations else "All load cases")
        self.automatic.setChecked(setup.cases is None)
        names = [(c, c) for c in (*m.load_cases, *m.spectrum_cases, *m.combinations)]
        self.cases = _check_list(names, RP.result_names(doc, replace(setup, cases=None)) if setup.cases is None else setup.cases)
        self.cases.setEnabled(setup.cases is not None)
        self.automatic.toggled.connect(lambda on: self.cases.setEnabled(not on))
        pick = QHBoxLayout()
        for text, state in (("All", Qt.Checked), ("None", Qt.Unchecked)):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, s=state: self._all_cases(s))
            pick.addWidget(b)
        self._column(row, QLabel("Results for these load cases and combinations"), self.automatic, self.cases, pick)

        self.groups = _check_list([(g, g) for g in m.groups], setup.groups)
        self._column(row, QLabel("Only the elements of these groups (none checked: all elements)"), self.groups)

        fl = QFormLayout()
        lay.addLayout(fl)
        self.values, self.details = QComboBox(), QComboBox()
        for w, texts, now in ((self.values, RP.VALUES, setup.values), (self.details, RP.DETAILS, setup.details)):
            for k, t in texts.items():
                w.addItem(t, k)
            w.setCurrentIndex(w.findData(now))
        self.orientation = QComboBox()
        self.orientation.addItems(["Portrait", "Landscape"])
        self.orientation.setCurrentIndex(int(setup.landscape))
        for label, w in (("Reactions, displacements, forces", self.values), ("Details of the member checks", self.details), ("Orientation", self.orientation)):
            fl.addRow(label, w)
        lay.addWidget(hint_label("Saved with the model. Paper, margins and title block: File > Page Setup. Names on the cover: File > Project "
                                 "Information. The report says which sections were left out."))
        lay.addWidget(buttons(self))

    @staticmethod
    def _column(row: QHBoxLayout, *widgets) -> None:
        col = QVBoxLayout()
        for w in widgets:
            if isinstance(w, QLabel):
                w.setWordWrap(True)
            col.addLayout(w) if isinstance(w, QHBoxLayout) else col.addWidget(w)
        row.addLayout(col, 1)

    def _all_cases(self, state) -> None:
        self.automatic.setChecked(False)
        for k in range(self.cases.count()):
            self.cases.item(k).setCheckState(state)

    def setup(self) -> RP.ReportSetup:
        return RP.ReportSetup(self.title.text().strip() or RP.ReportSetup().title, _checked(self.sections),
                              None if self.automatic.isChecked() else _checked(self.cases), _checked(self.groups), self.values.currentData(),
                              self.details.currentData(), self.orientation.currentIndex() == 1)


def report_setup(main) -> None:
    doc = main.doc
    dialog = ReportSetupDialog(doc, RP.ReportSetup.from_dict(doc.report_setup), main)
    while dialog.exec() == QDialog.Accepted:
        try:
            chosen = dialog.setup().check(doc).to_dict()
        except ValueError as exc:
            QMessageBox.warning(main, APP_NAME, str(exc))
            continue
        if chosen != RP.ReportSetup.from_dict(doc.report_setup).to_dict():
            doc.report_setup, doc.dirty = chosen, True      # the results stay valid: not an edit of the model
            main._update_title()
        return


# --- pictures -------------------------------------------------------------------------------
def _png(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise OSError("The picture of the model could not be made")
    return bytes(data)


def pictures(main) -> Dict[str, RP.Picture]:
    """The whole model and, with results, its deformed shape, drawn in the active view, which is then as before."""
    view, doc = main.active_view, main.doc
    if QApplication.instance().platformName() == "offscreen":
        return {}                                           # no OpenGL to draw with
    keep = {k: getattr(view, k) for k in ("view", "level", "display", "disp_case", "hidden", "opts", "deformed")}
    camera, selection, animated = view.camera_position, doc.selection, view.animated
    out = {}
    try:
        doc.selection = set()
        view.view, view.hidden, view.display, view._camera_set = "3D", set(), "model", False
        view.opts = DisplayOptions(color_by="sections", grid=False, joint_diaphragms=False)
        out[RP.MODEL] = RP.Picture(_png(view.print_image()), "The model")
        case = next((c for c in doc.result_cases() if not doc.is_envelope(c)), None)
        if case is not None:
            view.display, view.disp_case, view.deformed = "deformed", case, replace(view.deformed, scale=None, range=None)
            out[RP.RESULTS] = RP.Picture(_png(view.print_image()), f"Deformed shape, {case}, {view._last_scale:.3g} times enlarged")
    finally:
        doc.selection = selection
        for k, v in keep.items():
            setattr(view, k, v)
        view._camera_set = False
        view.rebuild()                                      # the projection of the view, then its camera
        view.camera_position = camera
        view.render()
        if animated:
            view.animate(True)
    return out


# --- create ---------------------------------------------------------------------------------
def write_report(path: str, doc: Document, page: PageSetup, setup: RP.ReportSetup, shown: Dict[str, RP.Picture]) -> str:
    """Write the report as .pdf or .docx, by the ending of the path. Returns a text about the file."""
    blocks = RP.build(doc, setup, shown)
    page = replace(page, landscape=setup.landscape)
    if path.lower().endswith(".docx"):
        from . import report_word
        try:
            report_word.write(path, doc, page, setup, blocks)
        except PermissionError:
            raise OSError(f"{path} could not be written. If it is open in Word, close it") from None
        return "To see the page numbers in the list of contents, right click the list in Word and choose Update Field."
    from . import report_pdf
    from .printing import make_printer
    return f"{report_pdf.write(make_printer(page, path), doc, page, setup, blocks)} pages."


def create_report(main) -> None:
    doc = main.doc
    setup = RP.ReportSetup.from_dict(doc.report_setup).check(doc)
    if doc.analysis is None:
        answer = QMessageBox.question(main, APP_NAME, "There are no results. Run the analysis first? Without it the report has only the input data.",
                                      QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        if answer == QMessageBox.Cancel:
            return
        if answer == QMessageBox.Yes:
            main.run_analysis()
            if doc.analysis is None:
                return
    path, kind = QFileDialog.getSaveFileName(main, "Create Report", os.path.join(main._last_dir(), main._base_name() + "_report.pdf"), f"{PDF};;{WORD}")
    if not path:
        return
    if not path.lower().endswith((".pdf", ".docx")):
        path += ".docx" if kind == WORD else ".pdf"
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        about = write_report(path, doc, main._page(), setup, pictures(main))
    finally:
        QApplication.restoreOverrideCursor()
    main.statusBar().showMessage(f"Saved {path}", 10000)
    box = QMessageBox(QMessageBox.Information, "Create Report", f"Saved {path}\n{about}", parent=main)
    show = box.addButton("Open", QMessageBox.AcceptRole)
    box.addButton(QMessageBox.Close)
    box.exec()
    if box.clickedButton() is show and not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
        QMessageBox.warning(main, APP_NAME, f"No program was found that opens {path}")


# --- last run, input and log ----------------------------------------------------------------
NO_RUN = "The analysis of this model has not been run."


class TextWindow(QWidget):
    """Texts to read, copy and save: the input data and the log of the last run."""

    INPUT, LOG = "Input data", "Log of the last run"

    def __init__(self, doc: Document, first: str, parent=None):
        super().__init__(parent, Qt.Window)
        self.doc = doc
        self.setWindowTitle(f"Input and Log Files: {doc.model.name}")
        self.resize(900, 640)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.kind = QComboBox()
        self.kind.addItems([self.INPUT, self.LOG])
        self.kind.setCurrentText(first)
        self.kind.currentTextChanged.connect(self.refresh)
        row.addWidget(self.kind, 1)
        for text, slot in (("Copy", self.copy), ("Save As...", self.save)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        self.text = QPlainTextEdit(readOnly=True, lineWrapMode=QPlainTextEdit.NoWrap)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        lay.addWidget(self.text)
        self.refresh()

    def refresh(self) -> None:
        self.text.setPlainText(RD.input_text(self.doc) if self.kind.currentText() == self.INPUT else last_run_text(self.doc))

    def copy(self) -> None:
        QApplication.clipboard().setText(self.text.toPlainText())

    def save(self) -> None:
        main = self.parent()
        end = "input" if self.kind.currentText() == self.INPUT else "log"
        path, _ = QFileDialog.getSaveFileName(self, "Save As", os.path.join(main._last_dir(), f"{main._base_name()}_{end}.txt"), "Text (*.txt)")
        if path:
            try:
                with open(path + ("" if os.path.splitext(path)[1] else ".txt"), "w", encoding="utf-8") as fh:
                    fh.write(self.text.toPlainText())
            except OSError as exc:
                QMessageBox.warning(self, APP_NAME, f"The file could not be written: {exc}")


def last_run_text(doc: Document) -> str:
    if doc.last_run is None:
        return NO_RUN
    note = "" if doc.analysis is not None or doc.last_run.status != RD.FINISHED else \
        "\nThe results of this run are no longer open: the model was changed, or opened again, after it.\n"
    return RD.log_text(doc.last_run) + note


def show_text(main, first: str) -> TextWindow:
    """Open the window, or show the text in the one that is open."""
    old = getattr(main, "text_window", None)
    if old is not None:
        old.close()
    main.text_window = TextWindow(main.doc, first, main)
    main.text_window.show()
    return main.text_window


class LastRunDialog(QDialog):
    def __init__(self, doc: Document, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Last Run Details")
        self.resize(760, 520)
        lay = QVBoxLayout(self)
        self.text = QPlainTextEdit(last_run_text(doc), readOnly=True, lineWrapMode=QPlainTextEdit.NoWrap)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        lay.addWidget(self.text)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lay.addWidget(close, 0, Qt.AlignRight)
