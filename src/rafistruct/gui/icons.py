"""RafiStruct's own icons, drawn with QPainter (no artwork from other software); the application icon
is the logo in logo/rafistruct.ico."""
from __future__ import annotations

import os
from functools import lru_cache

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap, \
    QPolygonF
from PySide6.QtSvg import QSvgRenderer

from .ribbon_icons import DRAWINGS, svg

LOGO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo")

BLUE = QColor("#2F5D8A")
TEAL = QColor("#1E8C7E")
ORANGE = QColor("#E07B24")
RED = QColor("#C0392B")
GRAY = QColor("#5A6470")
LIGHT = QColor("#DDE6F0")


def _pen(c, w=2.0):
    p = QPen(c, w)
    p.setCapStyle(Qt.RoundCap)
    p.setJoinStyle(Qt.RoundJoin)
    return p


def _canvas(size=32):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 32.0, size / 32.0)
    return pm, p


def _dot(p, x, y, c=BLUE, r=2.6):
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(x, y), r, r)


def _arrow(p, x1, y1, x2, y2, c, w=2.2):
    import math
    p.setPen(_pen(c, w))
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    a = math.atan2(y2 - y1, x2 - x1)
    h = 6
    pts = [QPointF(x2, y2),
           QPointF(x2 - h * math.cos(a - 0.45), y2 - h * math.sin(a - 0.45)),
           QPointF(x2 - h * math.cos(a + 0.45), y2 - h * math.sin(a + 0.45))]
    p.setBrush(c)
    p.setPen(Qt.NoPen)
    p.drawPolygon(QPolygonF(pts))


def _text(p, rect, s, c=BLUE, size=11, bold=True):
    f = QFont("Segoe UI", 1)
    f.setPixelSize(size)
    f.setBold(bold)
    p.setFont(f)
    p.setPen(c)
    p.drawText(QRectF(*rect), Qt.AlignCenter, s)


def _draw(name, p):  # noqa: C901 - list of drawings
    if name == "new":
        p.setPen(_pen(GRAY, 1.6))
        p.setBrush(QColor("white"))
        p.drawPolygon(QPolygonF([QPointF(7, 3), QPointF(20, 3), QPointF(26, 9),
                                 QPointF(26, 29), QPointF(7, 29)]))
        p.drawLine(20, 3, 20, 9)
        p.drawLine(20, 9, 26, 9)
        p.setPen(_pen(TEAL, 2.4))
        p.drawLine(16, 14, 16, 24)
        p.drawLine(11, 19, 21, 19)
    elif name == "open":
        p.setPen(_pen(QColor("#9A6B12"), 1.6))
        p.setBrush(QColor("#F2C14E"))
        p.drawPolygon(QPolygonF([QPointF(3, 8), QPointF(12, 8), QPointF(14, 11),
                                 QPointF(28, 11), QPointF(28, 26), QPointF(3, 26)]))
        p.setBrush(QColor("#F8D77E"))
        p.drawPolygon(QPolygonF([QPointF(3, 26), QPointF(8, 15), QPointF(31, 15),
                                 QPointF(28, 26)]))
    elif name == "save":
        p.setPen(_pen(BLUE, 1.6))
        p.setBrush(LIGHT)
        p.drawRoundedRect(QRectF(4, 4, 24, 24), 3, 3)
        p.setBrush(BLUE)
        p.drawRect(QRectF(9, 4, 14, 8))
        p.setBrush(QColor("white"))
        p.drawRect(QRectF(8, 17, 16, 11))
    elif name == "print":
        p.setPen(_pen(GRAY, 1.6))
        p.setBrush(QColor("white"))
        p.drawRect(QRectF(9, 4, 14, 9))
        p.setBrush(LIGHT)
        p.drawRoundedRect(QRectF(4, 12, 24, 11), 2, 2)
        p.setBrush(QColor("white"))
        p.drawRect(QRectF(9, 19, 14, 9))
        p.setPen(_pen(BLUE, 1.4))
        p.drawLine(QPointF(12, 22.5), QPointF(20, 22.5))
        p.drawLine(QPointF(12, 25.5), QPointF(20, 25.5))
    elif name == "lock":
        p.setPen(_pen(GRAY, 2.4))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(10, 4, 12, 16), 0, 180 * 16)
        p.drawLine(QPointF(10, 12), QPointF(10, 15))
        p.drawLine(QPointF(22, 12), QPointF(22, 15))
        p.setPen(_pen(BLUE, 1.6))
        p.setBrush(QColor(ORANGE))
        p.drawRoundedRect(QRectF(7, 14, 18, 13), 2, 2)
    elif name in ("undo", "redo"):
        p.setPen(_pen(BLUE, 2.4))
        p.setBrush(Qt.NoBrush)
        path = QPainterPath()
        if name == "undo":
            path.moveTo(9, 13)
            path.cubicTo(QPointF(17, 6), QPointF(29, 10), QPointF(25, 23))
            p.drawPath(path)
            _arrow(p, 13, 15, 7, 11, BLUE)
        else:
            path.moveTo(23, 13)
            path.cubicTo(QPointF(15, 6), QPointF(3, 10), QPointF(7, 23))
            p.drawPath(path)
            _arrow(p, 19, 15, 25, 11, BLUE)
    elif name == "select":
        p.setPen(_pen(GRAY, 1.4))
        p.setBrush(QColor("white"))
        p.drawPolygon(QPolygonF([QPointF(8, 4), QPointF(8, 25), QPointF(13, 20),
                                 QPointF(17, 28), QPointF(21, 26), QPointF(17, 18),
                                 QPointF(24, 18)]))
    elif name == "frame":
        p.setPen(_pen(BLUE, 2.6))
        p.drawLine(6, 26, 26, 6)
        _dot(p, 6, 26, ORANGE, 3.2)
        _dot(p, 26, 6, ORANGE, 3.2)
    elif name == "quick_frame":
        p.setPen(_pen(LIGHT.darker(130), 1.2))
        for v in (6, 16, 26):
            p.drawLine(v, 3, v, 29)
            p.drawLine(3, v, 29, v)
        p.setPen(_pen(BLUE, 3))
        p.drawLine(6, 16, 26, 16)
        _arrow(p, 22, 27, 17, 18, ORANGE, 1.8)
    elif name == "shell":
        p.setPen(_pen(TEAL.darker(130), 1.8))
        p.setBrush(QColor(30, 140, 126, 110))
        p.drawPolygon(QPolygonF([QPointF(4, 22), QPointF(14, 28), QPointF(28, 10),
                                 QPointF(16, 4)]))
        for x, y in ((4, 22), (14, 28), (28, 10), (16, 4)):
            _dot(p, x, y, ORANGE, 2.6)
    elif name in ("rect_shell", "poly_shell"):
        X = ((5, 7), (27, 7), (27, 25), (5, 25)) if name == "rect_shell" else \
            ((4, 14), (14, 4), (28, 9), (24, 27), (15, 19), (7, 26))
        p.setPen(_pen(TEAL.darker(130), 1.8))
        p.setBrush(QColor(30, 140, 126, 110))
        p.drawPolygon(QPolygonF([QPointF(*q) for q in X]))
        for x, y in (X[::2] if name == "rect_shell" else X):
            _dot(p, x, y, ORANGE, 2.6)
    elif name == "quick_shell":
        p.setPen(_pen(LIGHT.darker(130), 1.2))
        for v in (6, 16, 26):
            p.drawLine(v, 3, v, 29)
            p.drawLine(3, v, 29, v)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(30, 140, 126, 140))
        p.drawRect(QRectF(6, 6, 10, 10))
        _arrow(p, 25, 26, 13, 13, ORANGE, 1.8)
    elif name == "view3d":
        p.setPen(_pen(BLUE, 1.6))
        p.setBrush(LIGHT)
        p.drawPolygon(QPolygonF([QPointF(5, 11), QPointF(16, 5), QPointF(27, 11),
                                 QPointF(16, 17)]))
        p.setBrush(QColor("#B8CBE0"))
        p.drawPolygon(QPolygonF([QPointF(5, 11), QPointF(16, 17), QPointF(16, 29),
                                 QPointF(5, 23)]))
        p.setBrush(QColor("#93AFCF"))
        p.drawPolygon(QPolygonF([QPointF(27, 11), QPointF(16, 17), QPointF(16, 29),
                                 QPointF(27, 23)]))
    elif name == "rotate3d":
        p.setPen(_pen(BLUE, 1.6))
        p.setBrush(LIGHT)
        p.drawPolygon(QPolygonF([QPointF(9, 11), QPointF(16, 7), QPointF(23, 11), QPointF(23, 19), QPointF(16, 23), QPointF(9, 19)]))
        p.drawPolyline(QPolygonF([QPointF(9, 11), QPointF(16, 15), QPointF(23, 11)]))
        p.drawLine(16, 15, 16, 23)
        p.setBrush(Qt.NoBrush)
        p.setPen(_pen(ORANGE, 2.2))
        p.drawArc(QRectF(3, 12, 26, 15), 190 * 16, 150 * 16)
        _arrow(p, 25, 25, 29, 18, ORANGE, 2.2)
    elif name == "animate":
        p.setPen(_pen(BLUE, 1.8))
        p.setBrush(Qt.NoBrush)
        for lift in (0, 6, 12):
            path = QPainterPath(QPointF(4, 22))
            path.quadTo(QPointF(16, 22 - 2 * lift), QPointF(28, 22))
            p.drawPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(ORANGE)
        p.drawPolygon(QPolygonF([QPointF(13, 5), QPointF(13, 15), QPointF(21, 10)]))
    elif name == "display_options":
        for y, x, c in ((8, 21, BLUE), (16, 11, ORANGE), (24, 18, TEAL)):
            p.setPen(_pen(GRAY, 2.0))
            p.drawLine(4, y, 28, y)
            _dot(p, x, y, c, 3.6)
    elif name in ("viewxy", "viewxz", "viewyz"):
        p.setPen(_pen(GRAY, 1.2))
        p.setBrush(QColor("white"))
        p.drawRect(QRectF(3, 3, 26, 26))
        _text(p, (3, 3, 26, 26), name[4:].upper(), BLUE, 12)
    elif name == "level_up":
        _arrow(p, 16, 26, 16, 6, BLUE, 2.6)
        p.setPen(_pen(GRAY, 1.6))
        p.drawLine(5, 28, 27, 28)
    elif name == "level_down":
        _arrow(p, 16, 6, 16, 26, BLUE, 2.6)
        p.setPen(_pen(GRAY, 1.6))
        p.drawLine(5, 4, 27, 4)
    elif name == "zoom_all":
        p.setPen(_pen(GRAY, 1.8))
        for (x, y, dx, dy) in ((4, 4, 1, 1), (28, 4, -1, 1), (4, 28, 1, -1), (28, 28, -1, -1)):
            p.drawLine(x, y, x + 6 * dx, y)
            p.drawLine(x, y, x, y + 6 * dy)
        p.setPen(_pen(BLUE, 2.2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(15, 15), 6, 6)
        p.drawLine(19, 19, 24, 24)
    elif name == "undeformed":
        p.setPen(_pen(BLUE, 2.4))
        p.drawLine(5, 27, 5, 9)
        p.drawLine(27, 27, 27, 9)
        p.drawLine(5, 9, 27, 9)
    elif name == "deformed":
        p.setPen(_pen(LIGHT.darker(140), 1.4))
        p.drawLine(5, 27, 5, 9)
        p.drawLine(27, 27, 27, 9)
        p.drawLine(5, 9, 27, 9)
        p.setPen(_pen(ORANGE, 2.4))
        p.setBrush(Qt.NoBrush)
        path = QPainterPath(QPointF(5, 27))
        path.cubicTo(QPointF(5, 18), QPointF(9, 12), QPointF(10, 8))
        path.cubicTo(QPointF(17, 13), QPointF(24, 12), QPointF(31, 8))
        path.moveTo(27, 27)
        path.cubicTo(QPointF(27, 18), QPointF(30, 12), QPointF(31, 8))
        p.drawPath(path)
    elif name == "forces":
        p.setPen(_pen(GRAY, 2))
        p.drawLine(3, 12, 29, 12)
        p.setPen(_pen(BLUE, 1.4))
        p.setBrush(QColor(47, 93, 138, 120))
        path = QPainterPath(QPointF(3, 12))
        path.quadTo(QPointF(16, 40), QPointF(29, 12))
        p.drawPath(path)
    elif name == "shellforces":
        grad = [QColor("#2C7BB6"), QColor("#ABD9E9"), QColor("#FFFFBF"), QColor("#FDAE61"),
                QColor("#D7191C")]
        for k, c in enumerate(grad):
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawRect(QRectF(4 + k * 4.8, 6, 4.9, 20))
        p.setPen(_pen(GRAY, 1.2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(4, 6, 24, 20))
    elif name == "reactions":
        p.setPen(_pen(GRAY, 1.6))
        p.setBrush(LIGHT)
        p.drawPolygon(QPolygonF([QPointF(16, 14), QPointF(9, 24), QPointF(23, 24)]))
        p.drawLine(6, 27, 26, 27)
        _arrow(p, 16, 31, 16, 3, RED, 2.2)
    elif name == "loads":
        p.setPen(_pen(GRAY, 2.4))
        p.drawLine(3, 27, 29, 27)
        for x in (7, 16, 25):
            _arrow(p, x, 5, x, 24, RED, 1.8)
    elif name == "run":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#2E9E4F"))
        p.drawEllipse(QRectF(2, 2, 28, 28))
        p.setBrush(QColor("white"))
        p.drawPolygon(QPolygonF([QPointF(12, 9), QPointF(24, 16), QPointF(12, 23)]))
    elif name == "tables":
        p.setPen(_pen(GRAY, 1.2))
        p.setBrush(QColor("white"))
        p.drawRect(QRectF(3, 5, 26, 22))
        p.setBrush(BLUE)
        p.drawRect(QRectF(3, 5, 26, 6))
        for y in (16, 21):
            p.drawLine(3, y, 29, y)
        for x in (12, 21):
            p.drawLine(x, 5, x, 27)
    elif name == "excel":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1D6F42"))
        p.drawRoundedRect(QRectF(3, 3, 26, 26), 4, 4)
        _text(p, (3, 3, 26, 26), "XLS", QColor("white"), 10)
    elif name == "claude":          # a speech bubble with a frame in it
        path = QPainterPath()
        path.addRoundedRect(QRectF(3, 4, 26, 19), 4, 4)
        tail = QPainterPath()
        tail.addPolygon(QPolygonF([QPointF(8, 21), QPointF(8, 29), QPointF(16, 22)]))
        p.setPen(_pen(BLUE, 1.8))
        p.setBrush(LIGHT)
        p.drawPath(path.united(tail))
        p.setPen(_pen(ORANGE, 2.2))
        p.drawPolyline(QPolygonF([QPointF(10, 19), QPointF(10, 9), QPointF(22, 9), QPointF(22, 19)]))
    elif name == "restraint":
        p.setPen(_pen(GRAY, 1.6))
        p.setBrush(LIGHT)
        p.drawPolygon(QPolygonF([QPointF(16, 8), QPointF(7, 22), QPointF(25, 22)]))
        p.setPen(_pen(GRAY, 1.6))
        for x in (6, 11, 16, 21, 26):
            p.drawLine(x, 26, x - 3, 30)
        p.drawLine(4, 26, 28, 26)
        _dot(p, 16, 8, BLUE, 3)
    elif name == "delete":
        p.setPen(_pen(RED, 3))
        p.drawLine(8, 8, 24, 24)
        p.drawLine(24, 8, 8, 24)
    elif name in ("node", "link1", "link2"):
        purple = QColor("#7D3C98")
        if name == "node":
            _dot(p, 16, 16, BLUE, 5)
        else:
            X = ((16, 5), (16, 9), (11, 12), (21, 16), (11, 20), (16, 23), (16, 27)) if name == "link1" else \
                ((4, 16), (9, 16), (12, 10), (16, 22), (20, 10), (23, 16), (28, 16))
            p.setPen(_pen(purple, 2))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(QPolygonF([QPointF(*q) for q in X]))
            _dot(p, *X[0], BLUE, 3)
            if name == "link2":
                _dot(p, *X[-1], BLUE, 3)
            else:
                p.setPen(_pen(QColor("#2E9E4F"), 2.4))
                p.drawLine(9, 28, 23, 28)
    elif name in ("zoom_box", "zoom_in", "zoom_out"):
        p.setPen(_pen(BLUE, 2.2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(13, 13), 8, 8)
        p.drawLine(19, 19, 27, 27)
        p.setPen(_pen(GRAY, 1.8))
        if name == "zoom_box":
            p.drawRect(QRectF(9.5, 10, 7, 6))
        else:
            p.drawLine(9, 13, 17, 13)
            if name == "zoom_in":
                p.drawLine(13, 9, 13, 17)
    elif name.startswith("snap_"):
        what = name[5:]
        p.setPen(_pen(LIGHT.darker(140) if what == "points" else GRAY, 1.8))
        if what == "points":
            for v in (8, 24):
                p.drawLine(v, 3, v, 29)
                p.drawLine(3, v, 29, v)
        elif what == "crossings":
            p.drawLine(4, 4, 28, 28)
            p.drawLine(28, 4, 4, 28)
        elif what == "perpendicular":
            p.drawLine(4, 24, 28, 24)
            p.drawLine(16, 4, 16, 24)
        elif what == "fine":
            for v in (6, 16, 26):
                p.drawLine(v, 3, v, 29)
                p.drawLine(3, v, 29, v)
        else:
            p.drawLine(4, 24, 28, 8)
        x, y = {"fine": (16, 16), "points": (8, 24), "crossings": (16, 16), "perpendicular": (16, 24), "middles": (16, 16),
                "lines": (22, 12)}[what]
        p.setPen(_pen(ORANGE, 2.2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(x, y), 4.5, 4.5)
        if what == "middles":
            _dot(p, 4, 24, BLUE, 2.6)
            _dot(p, 28, 8, BLUE, 2.6)
    elif name.startswith("sel_"):
        what = name[4:]
        p.setPen(_pen(ORANGE, 2.0))
        p.setBrush(QColor(255, 176, 0, 90) if what != "clear" else Qt.NoBrush)
        p.drawRect(QRectF(4, 6, 16, 16))
        if what == "clear":
            p.setPen(_pen(RED, 2.4))
            p.drawLine(16, 17, 27, 28)
            p.drawLine(27, 17, 16, 28)
        elif what == "previous":
            _arrow(p, 28, 26, 13, 26, BLUE, 2.4)
        elif what == "all":
            p.drawRect(QRectF(11, 12, 16, 16))
        elif what == "by":
            p.setPen(_pen(BLUE, 2.0))
            for y in (18, 23, 28):
                p.drawLine(15, y, 28, y)
        elif what == "less":
            p.setPen(_pen(RED, 2.8))
            p.drawLine(17, 25, 28, 25)
    elif name in ("show_only", "show_remove", "show_all"):
        solid, faint = QPen(_pen(BLUE, 2.4)), QPen(_pen(LIGHT.darker(120), 1.6))
        faint.setStyle(Qt.DotLine)
        p.setPen(solid if name != "show_only" else faint)
        p.drawLine(5, 27, 5, 8)
        p.drawLine(5, 8, 27, 8)
        p.setPen(solid if name != "show_remove" else faint)
        p.drawLine(27, 8, 27, 27)
    elif name == "labels":
        _text(p, (2, 2, 28, 28), "N1", BLUE, 13)
    elif name == "grid":
        p.setPen(_pen(GRAY, 1.4))
        for v in (6, 16, 26):
            p.drawLine(v, 3, v, 29)
            p.drawLine(3, v, 29, v)
        for v, s in ((6, "1"), (16, "2"), (26, "3")):
            pass
    else:
        _text(p, (0, 0, 32, 32), name[:2].upper(), GRAY, 12)


_dark = [False]


def set_dark(dark: bool) -> None:
    """Lighter lines for a dark toolbar. Icons made before keep their colours: ask for them again."""
    _dark[0] = dark
    BLUE.setRgba(QColor("#7FB2E5" if dark else "#2F5D8A").rgba())
    GRAY.setRgba(QColor("#A9B4C0" if dark else "#5A6470").rgba())
    icon.cache_clear()


@lru_cache(maxsize=None)
def icon(name: str) -> QIcon:
    if name == "app":
        return QIcon(os.path.join(LOGO_DIR, "rafistruct.ico"))
    ic = QIcon()
    drawing = QSvgRenderer(QByteArray(svg(name, _dark[0]).encode())) if name in DRAWINGS else None
    for size in (16, 24, 32, 48, 64):
        pm, p = _canvas(size)
        if drawing is not None:
            drawing.render(p, QRectF(0, 0, 32, 32))
        else:
            _draw(name, p)
        p.end()
        ic.addPixmap(pm)
    return ic
