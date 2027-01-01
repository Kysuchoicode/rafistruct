"""The calculation report as a PDF file or on a printer: cover, contents with page numbers, title block on every page."""
from __future__ import annotations

from functools import lru_cache
from typing import Callable, List, Optional, Sequence, Tuple

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtPrintSupport import QPrinter

from .. import APP_NAME
from . import report as RP
from .document import Document
from .page_layout import PageSetup, fit
from .printing import INK, MM, Pages, font, metrics

SIZE = 7                        # of the tables, points
PAD = 1.2 * MM
GAP = 5 * MM                    # between the columns of a narrow table that is put side by side
LINE, HEAD, STRIPE = QColor("#A0ACB8"), QColor("#DDE6F0"), QColor("#F6F8FA")
BLUE, GRAY, AMBER = QColor("#2F5D8A"), QColor("#506070"), QColor("#8A5300")
TITLES = {0: (18, 16 * MM), 1: (13, 10 * MM), 2: (9, 7.5 * MM)}     # level -> size of the text, height

Draw = Callable[[QPainter, float], None]                            # draws at a height y of the page


class Measure:
    """Sizes of texts in points, and drawing them, both with an enlarged font: at 7 points Qt rounds the letters to whole pixels, and a
    text that seems to fit would be broken on paper."""
    ENLARGED = 40

    def __init__(self, points: float, bold: bool = False):
        self.font, self.m = font(points * self.ENLARGED, bold), metrics(points * self.ENLARGED, bold)

    @lru_cache(maxsize=100000)
    def width(self, text: str) -> float:
        return self.m.horizontalAdvance(text) / self.ENLARGED

    def wrap(self, text: str, width: float) -> int:
        """Lines are broken between words; only a word that is wider than the line is broken itself."""
        return int(Qt.TextWordWrap if max((self.width(t) for t in text.replace("\n", " ").split(" ")), default=0.0) <= width else Qt.TextWrapAnywhere)

    @lru_cache(maxsize=100000)
    def height(self, text: str, width: float) -> float:
        if "\n" not in text and self.width(text) <= width:
            return self.m.height() / self.ENLARGED
        box = QRectF(0, 0, width * self.ENLARGED, 1e7)
        return self.m.boundingRect(box, self.wrap(text, width), text).height() / self.ENLARGED


    def draw(self, p: QPainter, x: float, y: float, width: float, height: float, text: str, align=Qt.AlignLeft) -> None:
        """Texts in the colour of the pen, broken as in ``height``."""
        e = self.ENLARGED
        p.save()
        p.translate(x, y)
        p.scale(1.0 / e, 1.0 / e)
        p.setFont(self.font)
        p.drawText(QRectF(0, 0, width * e, height * e), self.wrap(text, width) | int(align), text)
        p.restore()


@lru_cache(maxsize=None)
def measure(points: float, bold: bool = False) -> Measure:
    return Measure(points, bold)


class Flow:
    """Puts pieces below each other on pages."""

    def __init__(self, width: float, height: float):
        self.width, self.height = width, height
        self.pages: List[List[Tuple[float, Draw]]] = [[]]
        self.entries: List[Tuple[str, str, int, int]] = []          # number, title, level, page
        self.y = 0.0

    def new_page(self) -> None:
        if self.pages[-1]:
            self.pages.append([])
        self.y = 0.0

    def room(self, height: float) -> bool:
        return self.y + height <= self.height + 1e-6

    def put(self, height: float, draw: Draw) -> None:
        if not self.room(height):
            self.new_page()
        self.pages[-1].append((self.y, draw))
        self.y += height

    # --- blocks
    def heading(self, x: RP.Heading, number: str, below: float = 32 * MM) -> None:
        """below: height that must be free below the heading, so that it never stands alone at the foot of a page."""
        size, height = TITLES[x.level]
        if x.level == 0 or not self.room(height + below):
            self.new_page()
        text = f"{number}  {x.text}" if number else x.text

        def draw(p, y):
            p.setFont(font(size, True))
            p.setPen(BLUE if x.level < 2 else INK)
            p.drawText(QRectF(0, y, self.width, height - 1.5 * MM), Qt.AlignLeft | Qt.AlignBottom, text)
            if x.level < 2:
                p.setPen(QPen(BLUE, 0.8))
                p.drawLine(0, y + height - MM, self.width if x.level == 0 else 40 * MM, y + height - MM)
        self.put(height, draw)
        self.entries.append((number, x.text, x.level, len(self.pages)))

    def text(self, text: str, style: str = "") -> None:
        m = measure(8)
        height = m.height(text, self.width) + 1.5 * MM

        def draw(p, y):
            p.setPen({RP.NOTE: GRAY, RP.WARNING: AMBER}.get(style, INK))
            m.draw(p, 0, y, self.width, height, text)
        self.put(height, draw)

    def picture(self, x: RP.Picture) -> None:
        image = QImage.fromData(x.png)
        if image.isNull():
            raise ValueError(f"The picture '{x.caption}' cannot be read")
        _, _, w, h = fit(image.width(), image.height(), self.width, self.picture_height())
        caption = 6 * MM

        def draw(p, y):
            box = QRectF((self.width - w) / 2, y, w, h)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(box, image)
            p.setPen(QPen(LINE, 0.5))
            p.drawRect(box)
            p.setFont(font(8))
            p.setPen(GRAY)
            p.drawText(QRectF(0, y + h, self.width, caption), Qt.AlignCenter, x.caption)
        self.put(h + caption + 2 * MM, draw)

    def picture_height(self) -> float:
        return min(120 * MM, self.height - 45 * MM)

    def pairs(self, rows: Sequence[Tuple[str, str]]) -> None:
        left = min(max(measure(SIZE, True).width(k) for k, _ in rows) + 2 * PAD, 0.35 * self.width)
        self.rows([[k, v] for k, v in rows], [0, 1], [left, self.width - left], set(), None, first_bold=True)
        self.y += 2 * MM

    def grid(self, x: RP.Grid) -> None:
        normal, bold = measure(SIZE).width, measure(SIZE, True).width
        natural, smallest = [], []
        for c, h in enumerate(x.header):
            texts = {r[c] for r in x.rows}
            lines = {t for v in texts for t in v.split("\n")}
            words = {t for v in lines for t in v.split(" ")}
            natural.append(max([bold(h)] + [normal(t) for t in lines]) + 2 * PAD + 0.5)
            smallest.append(max([bold(t) for t in h.split(" ")] + [normal(t) for t in words]) + 2 * PAD + 0.5)
        for columns, widths in RP.table_parts(natural, smallest, self.width):
            self.rows(x.rows, columns, widths, x.right, x.header)
            self.y += 2.5 * MM

    def rows(self, rows, columns: List[int], widths: List[float], right, header: Optional[List[str]], first_bold: bool = False) -> None:
        """Rows of a table; the header comes again on every page. A row is not divided. A long narrow table is put side by side."""
        inner = [w - 2 * PAD for w in widths]

        def height_of(texts, bold):
            return max(measure(SIZE, bold or (first_bold and k == 0)).height(texts[c], w) for k, (c, w) in enumerate(zip(columns, inner))) + 1.2 * MM

        def drawer(texts, height, head, stripe, left=0.0):
            def draw(p, y):
                x = left
                if head or stripe:
                    p.fillRect(QRectF(x, y, sum(widths), height), HEAD if head else STRIPE)
                for k, (c, w) in enumerate(zip(columns, widths)):
                    p.setPen(INK)
                    measure(SIZE, head or (first_bold and k == 0)).draw(p, x + PAD, y + 0.6 * MM, w - 2 * PAD, height, texts[c],
                                                                      Qt.AlignRight if c in right else Qt.AlignLeft)
                    p.setPen(QPen(LINE, 0.3))
                    p.drawRect(QRectF(x, y, w, height))
                    x += w
            return draw

        top = height_of(header, True) if header else 0.0
        heights = [height_of(r, False) for r in rows]
        if top + max(heights, default=0.0) > self.height:
            raise ValueError("A row of a table is higher than a page: choose a larger paper or smaller margins")
        if not self.room(top + sum(heights[:3])):
            self.new_page()
        side = int((self.width + GAP) / (sum(widths) + GAP)) if header and len(rows) > 12 else 1
        if side > 1:
            step, first = max(heights), 0
            while first < len(rows):
                if not self.room(top + step):
                    self.new_page()
                fits = int((self.height - self.y - top) / step + 1e-6)
                n = min(fits, -(-(len(rows) - first) // side))                      # rows below each other
                parts = [rows[first + k * n:first + (k + 1) * n] for k in range(side)]
                for k, part in enumerate(parts):
                    left = k * (sum(widths) + GAP)
                    if part:
                        self.pages[-1].append((self.y, drawer(header, top, True, False, left)))
                    for j, r in enumerate(part):
                        self.pages[-1].append((self.y + top + j * step, drawer(r, step, False, j % 2 == 1, left)))
                self.y += top + n * step
                first += side * n
            return

        def head():
            if header:
                self.put(top, drawer(header, top, True, False))
        head()
        for n, (r, h) in enumerate(zip(rows, heights)):
            if not self.room(h):
                self.new_page()
                head()
            self.put(h, drawer(r, h, False, header is not None and n % 2 == 1))


def _cover(pages: Pages, doc: Document, setup: RP.ReportSetup, date: str) -> List[Tuple[float, Draw]]:
    info = doc.model.project
    rows = [("Project", info.project), ("Client", info.client), ("Part of the works", info.part), ("Model", doc.model.name),
            ("Designed by", info.designed_by), ("Checked by", info.checked_by), ("Date", date)]

    def draw(p, y):
        p.setPen(BLUE)
        p.setFont(font(24, True))
        p.drawText(QRectF(0, y, pages.width, 40 * MM), Qt.AlignLeft | Qt.AlignBottom | Qt.TextWordWrap, setup.title)
        p.setPen(QPen(BLUE, 2))
        p.drawLine(0, y + 43 * MM, pages.width, y + 43 * MM)
        for k, (label, text) in enumerate(rows):
            at = y + (52 + 10 * k) * MM
            p.setPen(GRAY)
            p.setFont(font(10))
            p.drawText(QRectF(0, at, 42 * MM, 10 * MM), Qt.AlignLeft | Qt.AlignVCenter, label)
            p.setPen(INK)
            p.setFont(font(11, k == 0))
            box = QRectF(42 * MM, at, pages.width - 42 * MM, 10 * MM)
            p.drawText(box, Qt.AlignLeft | Qt.AlignVCenter, metrics(11, k == 0).elidedText(text, Qt.ElideRight, box.width()))
            p.setPen(QPen(LINE, 0.3))
            p.drawLine(0, at + 10 * MM, pages.width, at + 10 * MM)
        p.setPen(GRAY)
        p.setFont(font(8))
        p.drawText(QRectF(0, y + 126 * MM, pages.width, 12 * MM), Qt.TextWordWrap, f"Calculated with {APP_NAME} {RP.__version__}. {RP.DISCLAIMER}")
    return [(0.05 * pages.height, draw)]


def _contents(entries, width: float, height: float, offset: int) -> List[List[Tuple[float, Draw]]]:
    """Pages of the list of contents. offset: number of pages before the first one of the text."""
    row, top = 5 * MM, 14 * MM
    each = int((height - top) / row)

    def line(number, title, level, page):
        def draw(p, y):
            x = {0: 0.0, 1: 0.0, 2: 8 * MM}[level]
            p.setFont(font(9, level < 2))
            p.setPen(BLUE if level == 0 else INK)
            text = f"{number}  {title}" if number else title
            p.drawText(QRectF(x, y, width - x - 12 * MM, row), Qt.AlignLeft | Qt.AlignVCenter, metrics(9, level < 2).elidedText(text, Qt.ElideRight, width - x - 14 * MM))
            p.drawText(QRectF(width - 12 * MM, y, 12 * MM, row), Qt.AlignRight | Qt.AlignVCenter, str(page + offset))
        return draw

    def title(p, y):
        p.setFont(font(18, True))
        p.setPen(BLUE)
        p.drawText(QRectF(0, y, width, 10 * MM), Qt.AlignLeft | Qt.AlignVCenter, "Contents")
    out = []
    for k in range(0, len(entries), each):
        out.append([(0.0, title)] + [(top + n * row, line(*e)) for n, e in enumerate(entries[k:k + each])])
    return out


def write(printer: QPrinter, doc: Document, page: PageSetup, setup: RP.ReportSetup, blocks: list) -> int:
    """Print the report; returns the number of pages. The page must have the orientation of the setup."""
    from PySide6.QtCore import QDate, QLocale

    pages = Pages(printer, doc, page)
    if pages.width < 100 * MM or pages.height < 150 * MM and not page.landscape or pages.height < 100 * MM:
        raise ValueError("The page is too small for the report: choose smaller margins in File > Page Setup")
    flow = Flow(pages.width, pages.height)
    for k, (x, number) in enumerate(RP.numbered(blocks)):
        if isinstance(x, RP.Heading):
            picture = any(isinstance(b, RP.Picture) for b in blocks[k + 1:k + 2 + (x.level == 0)])
            flow.heading(x, number, 32 * MM + (flow.picture_height() if picture else 0.0) - (22 * MM if picture else 0.0))
        elif isinstance(x, RP.Text):
            flow.text(x.text, x.style)
        elif isinstance(x, RP.Pairs):
            flow.pairs(x.rows)
        elif isinstance(x, RP.Grid):
            flow.grid(x)
        else:
            flow.picture(x)
    date = QLocale(QLocale.English).toString(QDate.currentDate(), "d MMMM yyyy")
    entries = flow.entries if len(flow.entries) < 150 else [e for e in flow.entries if e[2] < 2]
    before = 1 + len(_contents(entries, pages.width, pages.height, 0))
    every = [_cover(pages, doc, setup, date), *_contents(entries, pages.width, pages.height, before), *flow.pages]

    def content(p, k):
        for y, draw in every[k]:
            draw(p, y)
    pages.draw(len(every), content)
    return len(every)
