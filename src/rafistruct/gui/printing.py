"""File > Page Setup, Print View, Print Tables: to a printer or to a PDF file."""
from __future__ import annotations

import os
from typing import Callable, List, Optional, Tuple

from PySide6.QtCore import QDate, QLocale, QMarginsF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPen
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QLineEdit, QVBoxLayout)

from ..model import ProjectInfo
from . import units as GU
from .dialogs import buttons, hint_label
from .document import Document
from .page_layout import PAPERS, PageSetup, fit, paginate, title_rows
from .results import Table, value_text

MM = 72.0 / 25.4            # one millimetre in points; everything is drawn in points
BLOCK_ROW = 6.5 * MM
INK = QColor("#102030")


class ProjectDialog(QDialog):
    LABELS = (("project", "Project"), ("client", "Client"), ("part", "Part of the works"), ("designed_by", "Designed by"),
              ("checked_by", "Checked by"))

    def __init__(self, info: ProjectInfo, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Project Information")
        self.resize(460, 0)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.edits = {}
        for key, label in self.LABELS:
            self.edits[key] = QLineEdit(getattr(info, key))
            fl.addRow(label, self.edits[key])
        lay.addWidget(hint_label("Saved in the model and printed in the title block."))
        lay.addWidget(buttons(self))

    def info(self) -> ProjectInfo:
        return ProjectInfo(**{k: w.text().strip() for k, w in self.edits.items()})


class PageSetupDialog(QDialog):
    def __init__(self, setup: PageSetup, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Page Setup")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.paper = QComboBox()
        self.paper.addItems(list(PAPERS))
        self.paper.setCurrentText(setup.paper)
        self.orientation = QComboBox()
        self.orientation.addItems(["Portrait", "Landscape"])
        self.orientation.setCurrentIndex(int(setup.landscape))
        self.margin = QDoubleSpinBox(minimum=0, maximum=50, decimals=0, value=setup.margin, suffix=" mm")
        self.block = QCheckBox("Title block with the project information")
        self.block.setChecked(setup.title_block)
        for label, w in (("Paper", self.paper), ("Orientation", self.orientation), ("Margins", self.margin), ("", self.block)):
            fl.addRow(label, w)
        lay.addWidget(buttons(self))

    def setup(self) -> PageSetup:
        return PageSetup(self.paper.currentText(), self.orientation.currentIndex() == 1, self.margin.value(),
                         self.block.isChecked()).check()


def make_printer(setup: PageSetup, pdf: Optional[str] = None) -> QPrinter:
    p = QPrinter(QPrinter.HighResolution)
    if pdf:
        p.setOutputFormat(QPrinter.PdfFormat)
        p.setOutputFileName(pdf)
    p.setPageLayout(QPageLayout(QPageSize(getattr(QPageSize, setup.paper)),
                                QPageLayout.Landscape if setup.landscape else QPageLayout.Portrait, QMarginsF(0, 0, 0, 0)))
    p.setFullPage(True)
    return p


def ask_printer(setup: PageSetup, parent) -> Optional[QPrinter]:
    """The printer that the user chooses in the dialog of the system."""
    p = make_printer(setup)
    return p if QPrintDialog(p, parent).exec() == QDialog.Accepted else None


class Pages:
    """Draws pages with a title block. Coordinates in points from the corner inside the margins."""

    def __init__(self, printer: QPrinter, doc: Document, setup: PageSetup):
        self.printer, self.setup = printer, setup
        w, h = setup.size()
        self.width = (w - 2 * setup.margin) * MM
        m = doc.model
        name = os.path.basename(doc.path) if doc.path else ""
        date = QLocale(QLocale.English).toString(QDate.currentDate(), "d MMM yyyy")
        self.rows = title_rows(m.project, m.name, name, date, GU.text(m.units, m.temperature_unit)) \
            if setup.title_block else []
        self.full = (h - 2 * setup.margin) * MM
        self.height = self.full - BLOCK_ROW * (len(self.rows) or 0.8) - 2 * MM      # for the content

    def draw(self, count: int, content: Callable[[QPainter, int], None]) -> None:
        p = QPainter()
        if not p.begin(self.printer):
            raise OSError("The pages could not be printed. If the PDF file is open in another program, close it")
        try:
            for k in range(count):
                if k and not self.printer.newPage():
                    raise OSError(f"Page {k + 1} could not be printed")
                p.resetTransform()
                s = self.printer.resolution() / 72.0
                p.scale(s, s)
                p.translate(self.setup.margin * MM, self.setup.margin * MM)
                p.save()
                content(p, k)
                p.restore()
                self._block(p, k + 1, count)
        finally:
            ok = p.end()
        if not ok or self.printer.printerState() == QPrinter.Error:
            raise OSError("The printer reported an error")

    def _block(self, p: QPainter, page: int, count: int) -> None:
        y0 = self.full - BLOCK_ROW * len(self.rows)
        number = f"Page {page} of {count}"
        p.setPen(INK)
        if not self.rows:
            p.setFont(font(8))
            return p.drawText(QRectF(0, self.full - BLOCK_ROW, self.width, BLOCK_ROW), Qt.AlignRight | Qt.AlignVCenter, number)
        side = 28 * MM
        w = self.width - side
        for r, cells in enumerate(self.rows):
            for c, (label, text) in enumerate(cells):
                box = QRectF(c * w / len(cells), y0 + r * BLOCK_ROW, w / len(cells), BLOCK_ROW)
                p.setPen(QPen(INK, 0.5))
                p.drawRect(box)
                p.setFont(font(6))
                p.setPen(QColor("#506070"))
                at = 15 * MM
                p.drawText(box.adjusted(1.5 * MM, 0, 0, 0), Qt.AlignLeft | Qt.AlignVCenter, label)
                p.setFont(font(8))
                p.setPen(INK)
                inner = box.adjusted(1.5 * MM + at, 0, -MM, 0)
                p.drawText(inner, Qt.AlignLeft | Qt.AlignVCenter,
                           metrics(8).elidedText(text, Qt.ElideRight, inner.width()))
        box = QRectF(w, y0, side, BLOCK_ROW * len(self.rows))
        p.setPen(QPen(INK, 0.5))
        p.drawRect(box)
        p.setFont(font(8))
        p.drawText(box, Qt.AlignCenter, number)


def font(points: float, bold: bool = False) -> QFont:
    """Font for a painter whose unit is one point."""
    f = QFont()
    f.setPixelSize(max(1, round(points)))
    f.setBold(bold)
    if hasattr(f, "setFeature"):        # Qt 6.7. Inter swaps "-", "+" and ":" between digits for glyphs without a character code: text
        f.setFeature(QFont.Tag("calt"), 0)      # copied from the PDF would lose its minus signs
    return f


def metrics(points: float, bold: bool = False) -> QFontMetricsF:
    return QFontMetricsF(font(points, bold))


def print_picture(printer: QPrinter, doc: Document, setup: PageSetup, image: QImage) -> None:
    pages = Pages(printer, doc, setup)

    def content(p, _):
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(QRectF(*fit(image.width(), image.height(), pages.width, pages.height)), image)
        p.setPen(QPen(INK, 0.5))
        p.drawRect(QRectF(0, 0, pages.width, pages.height))

    pages.draw(1, content)


def print_tables(printer: QPrinter, doc: Document, setup: PageSetup, tables: List[Tuple[str, Table]]) -> int:
    """Print the tables one after another; returns the number of pages."""
    pages = Pages(printer, doc, setup)
    size, row, title = 7, 4.2 * MM, 6.5 * MM
    normal, bold, pad = metrics(size), metrics(size, True), 1.2 * MM
    texts = [[[value_text(v) for v in r] for r in rows] for _, (_, rows) in tables]
    most = pages.width / 2                  # one very long text must not push the other columns away
    widths = [[min(most, max([bold.horizontalAdvance(h)] + [normal.horizontalAdvance(r[c]) for r in body]) + 2 * pad)
               for c, h in enumerate(head)] for (_, (head, _)), body in zip(tables, texts)]
    layout = paginate([(len(b), w) for b, w in zip(texts, widths)], pages.width, pages.height, row, title)

    def content(p, k):
        for part in layout[k]:
            name, (head, rows) = tables[part.table]
            y = part.y
            p.setPen(INK)
            p.setFont(font(9, True))
            p.drawText(QRectF(0, y, pages.width, title), Qt.AlignLeft | Qt.AlignVCenter,
                       name + (" (continued)" if part.continued else ""))
            y += title
            for r in range(part.first - 1, part.last):
                header = r < part.first
                x = 0.0
                w = sum(widths[part.table][c] for c in part.columns)
                if header:
                    p.fillRect(QRectF(0, y, w, row), QColor("#DDE6F0"))
                p.setFont(font(size, header))
                for c in part.columns:
                    cell = QRectF(x, y, widths[part.table][c], row)
                    right = bool(rows) and isinstance(rows[0][c], (int, float)) and not isinstance(rows[0][c], bool)
                    text = head[c] if header else texts[part.table][r][c]
                    inner = cell.adjusted(pad, 0, -pad, 0)
                    p.setPen(INK)
                    p.drawText(inner, (Qt.AlignRight if right else Qt.AlignLeft) | Qt.AlignVCenter,
                               (bold if header else normal).elidedText(text, Qt.ElideRight, inner.width() + 0.5))
                    p.setPen(QPen(QColor("#A0ACB8"), 0.3))
                    p.drawRect(cell)
                    x += widths[part.table][c]
                y += row

    pages.draw(len(layout), content)
    return len(layout)
