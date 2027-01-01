"""The title bar with the buttons used most, in the manner of AutoCAD (ROADMAP 14.3): Save, Undo, Redo, the buttons the user
chooses, and the arrow that shows or hides the parts of the window.

On Windows the row takes the place of the title bar and has its own buttons Minimise, Maximise and Close, see window_frame.
Anywhere else it is a row directly under the title bar."""
from __future__ import annotations

import os
from typing import Dict, List

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPalette, QPen
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QSizePolicy, QToolButton,
                               QVBoxLayout)

from . import ribbon_layout as RL
from .icons import icon
from .ribbon import action_of

HEIGHT = 36
CAPTION_WIDTH = 46              # of each of the buttons Minimise, Maximise and Close
PARTS = (("menu", "Show Menu Bar"), ("quick", "Show Toolbar Buttons"), ("draw", "Show Draw Toolbar"),
         ("ribbon", "Show Ribbon (Ctrl+F1)"))


def can_use_title_bar() -> bool:
    """RAFISTRUCT_TITLE_BAR=0 keeps the title bar of Windows, for a computer where the other one gives trouble."""
    return QApplication.platformName() == "windows" and os.environ.get("RAFISTRUCT_TITLE_BAR", "1") != "0"


class CaptionButton(QToolButton):
    """Minimise, maximise (or restore) or close, drawn like those of Windows."""

    def __init__(self, what: str, window):
        super().__init__()
        self.what, self.window_ = what, window
        self.setObjectName("captionButton")
        self.setFixedSize(CAPTION_WIDTH, HEIGHT)
        self.setToolTip(what)
        self.setAccessibleName(what)
        self.clicked.connect({"Minimise": window.showMinimized, "Maximise": self._maximise, "Close": window.close}[what])

    def _maximise(self) -> None:
        self.window_.showNormal() if self.window_.isMaximized() else self.window_.showMaximized()

    def paintEvent(self, ev) -> None:
        p = QPainter(self)
        close, over = self.what == "Close", self.underMouse()
        if over:
            shade = QColor(self.palette().color(QPalette.WindowText))
            shade.setAlpha(50 if self.isDown() else 26)
            p.fillRect(self.rect(), QColor("#B3261E" if self.isDown() else "#C42B1C") if close else shade)
        p.setPen(QPen(QColor("white") if close and over else self.palette().color(QPalette.WindowText), 1.0))
        x, y = self.width() // 2 - 5, self.height() // 2 - 5
        if self.what == "Minimise":
            p.drawLine(x, y + 5, x + 10, y + 5)
        elif close:
            p.setRenderHint(QPainter.Antialiasing)
            p.drawLine(x, y, x + 10, y + 10)
            p.drawLine(x + 10, y, x, y + 10)
        elif self.window_.isMaximized():
            p.drawRect(x, y + 2, 8, 8)
            p.drawPolyline([QPoint(x + 2, y + 2), QPoint(x + 2, y), QPoint(x + 10, y), QPoint(x + 10, y + 8), QPoint(x + 8, y + 8)])
        else:
            p.drawRect(x, y, 10, 10)


class TitleLabel(QLabel):
    """The name of the file, with ... at the end if there is too little room."""

    def paintEvent(self, ev) -> None:
        p = QPainter(self)
        p.setPen(self.palette().color(QPalette.WindowText))
        room = self.rect().adjusted(8, 0, -8, 0)
        p.drawText(room, Qt.AlignCenter, self.fontMetrics().elidedText(self.text(), Qt.ElideRight, room.width()))


def _line() -> QFrame:
    line = QFrame()
    line.setFixedSize(9, 20)
    line.setFrameShape(QFrame.VLine)
    line.setFrameShadow(QFrame.Plain)
    line.setStyleSheet("color: #A9B8C8")
    return line


class CustomizePanel(QFrame):
    """What the arrow opens: the parts of the window and the buttons of the title bar, each with a tick. It stays open."""

    def __init__(self, bar: "TitleBar"):
        super().__init__(bar, Qt.Popup)
        self.setFrameShape(QFrame.StyledPanel)
        lay = QVBoxLayout(self)
        self.parts: Dict[str, QCheckBox] = {}
        for key, text in PARTS:
            box = self.parts[key] = QCheckBox(text)
            box.toggled.connect(lambda on, key=key: bar.window_.show_part(key, on))
            lay.addWidget(box)
        lay.addWidget(QLabel("Toolbar buttons"))
        grid = QGridLayout()
        lay.addLayout(grid)
        self.boxes: Dict[str, QCheckBox] = {}
        for n, key in enumerate(k for k in RL.QUICK if k):
            a = action_of(bar.window_, key)
            shortcut = a.shortcut().toString(QKeySequence.NativeText)
            box = self.boxes[key] = QCheckBox(a.text().replace("&", "").removesuffix("...") + (f" ({shortcut})" if shortcut else ""))
            box.toggled.connect(lambda on, key=key: bar.window_.show_button(key, on))
            grid.addWidget(box, n // 2, n % 2)

    def fill(self, shown: Dict[str, bool], hidden: set) -> None:
        for key, box in self.parts.items():
            box.blockSignals(True)
            box.setChecked(shown[key])
            box.blockSignals(False)
        for key, box in self.boxes.items():
            box.blockSignals(True)
            box.setIcon(action_of(self.parent().window_, key).icon())
            box.setChecked(key not in hidden)
            box.setEnabled(shown["quick"])
            box.blockSignals(False)


class TitleBar(QFrame):
    def __init__(self, window, in_title_bar: bool):
        super().__init__(window)
        self.window_, self.in_title_bar = window, in_title_bar
        self.setObjectName("titleBar")
        self.setFixedHeight(HEIGHT)
        # the window may be narrower than all buttons: those that do not fit are in the menu of the button >>
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(8, 0, 0, 0)
        self.row.setSpacing(1)
        self.sign = QLabel()
        self.sign.setPixmap(icon("app").pixmap(22, 22))
        self.sign.setVisible(in_title_bar)
        self.row.addWidget(self.sign)
        self.row.addSpacing(6)
        self.fixed = [self._button(k) for k in RL.FIXED]
        self.items: List[tuple] = []            # (command or None, widget)
        line = True                             # one stands before the first button
        for key in RL.QUICK:
            if key is None:
                line = True
                continue
            if line:
                w = _line()
                self.row.addWidget(w)
                self.items.append((None, w))
                line = False
            self.items.append((key, self._button(key)))
        self.more = QToolButton(text="»", popupMode=QToolButton.InstantPopup)
        self.more.setToolTip("More buttons")
        self.more.setMenu(QMenu(self.more))
        self.row.addWidget(self.more)
        self.arrow = QToolButton(text="\u25BE")
        self.arrow.setToolTip("Customize: show or hide the menu bar, the toolbars and their buttons")
        self.arrow.setAccessibleName("Customize")
        self.arrow.clicked.connect(self.customize)
        self.row.addWidget(self.arrow)
        for b in (self.more, self.arrow):
            b.setFixedSize(24, 28)
        self.title = TitleLabel()
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.row.addWidget(self.title, 1)
        self.title.setVisible(in_title_bar)
        self.caption: List[CaptionButton] = []
        if in_title_bar:
            self.caption = [CaptionButton(what, window) for what in ("Minimise", "Maximise", "Close")]
            for b in self.caption:
                self.row.addWidget(b)
        else:
            self.row.addStretch(1)
        self.panel = CustomizePanel(self)
        self.hidden: set = set()
        self.buttons_on = True
        window.windowTitleChanged.connect(self.title.setText)
        self.title.setText(window.windowTitle())

    def _button(self, command: str) -> QToolButton:
        b = QToolButton()
        b.setDefaultAction(action_of(self.window_, command))
        b.setToolButtonStyle(Qt.ToolButtonIconOnly)
        b.setIconSize(QSize(20, 20))
        b.setFixedSize(28, 28)
        self.row.addWidget(b)
        return b

    # ---------------------------------------------------------------- which buttons show
    def set_buttons(self, on: bool, hidden: set) -> None:
        self.buttons_on, self.hidden = on, set(hidden)
        self.fit()

    def visible_buttons(self) -> List[str]:
        return [k for k, w in self.items if k and not w.isHidden()]

    def fit(self) -> None:
        room = self.width() - 8 - 30 - 3 * 29 - 2 * 25 - len(self.caption) * (CAPTION_WIDTH + 1) - (90 if self.caption else 0)
        rest, line = [], None
        for key, w in self.items:
            if key is None:
                line = w
                w.hide()
                continue
            show = self.buttons_on and key not in self.hidden
            need = 29 + (10 if line is not None else 0)
            if show and (rest or need > room):
                rest.append(key)
                show = False
            w.setVisible(show)
            if show:
                room -= need
                if line is not None:
                    line.show()
                    line = None
        self.more.menu().clear()
        self.more.menu().addActions([action_of(self.window_, k) for k in rest])
        self.more.setVisible(bool(rest))

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self.fit()

    def showEvent(self, ev) -> None:
        super().showEvent(ev)
        self.fit()

    def customize(self) -> None:
        self.panel.fill(self.window_.parts_shown(), self.hidden)
        self.panel.adjustSize()
        at, screen = self.arrow.mapToGlobal(QPoint(0, self.arrow.height())), self.screen().availableGeometry()
        self.panel.move(max(screen.left(), min(at.x(), screen.right() - self.panel.width())), at.y())
        self.panel.show()

    def is_empty_at(self, x: int, y: int) -> bool:
        """Is this point of the window a place of the title bar without a button? There the mouse moves the window."""
        at = self.mapFrom(self.window_, QPoint(x, y))
        return self.rect().contains(at) and not isinstance(self.childAt(at), QToolButton)
