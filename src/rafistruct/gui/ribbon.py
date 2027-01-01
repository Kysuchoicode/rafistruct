"""The Ribbon of the main window (ROADMAP 14.3): tabs with groups of buttons, laid out by ribbon_layout. It holds no command of
its own: every button shows an action of the main window, with its state, tooltip and shortcut."""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QSizePolicy, QStackedWidget,
                               QToolButton, QVBoxLayout, QWidget)

from shiboken6 import isValid

from . import ribbon_layout as RL
from .icons import icon

BODY_HEIGHT = 98
SMALL_ROWS = 3
COLORS = {      # light, dark
    "tabs": ("#EEF2F6", "#232930"), "body": ("#FFFFFF", "#2B3138"), "line": ("#D3DAE2", "#434C57"),
    "text": ("#1F2933", "#E4E8EC"), "faint": ("#55616E", "#A9B4C0"), "off": ("#A0A9B3", "#6C7680"),
    "accent": ("#2F5D8A", "#3A7BC8"), "on": ("#CFE0F1", "#3B5673"), "hover": ("#E6EEF6", "#3A434E"),
    "title": ("#DDE6F0", "#1B2026")}


def style_sheet(dark: bool) -> str:
    c = {k: v[dark] for k, v in COLORS.items()}
    return """
    #ribbonTabs {{ background: {tabs}; border-bottom: 1px solid {line}; }}
    #ribbonTabs QToolButton {{ border: 0; border-bottom: 3px solid transparent; padding: 3px 13px 1px 13px; color: {text};
        background: transparent; }}
    #ribbonTabs QToolButton:hover {{ background: {hover}; }}
    #ribbonTabs QToolButton:checked {{ background: {body}; border-bottom: 3px solid {accent}; font-weight: 600; }}
    #ribbonTabs QToolButton#fileButton {{ background: {accent}; color: white; padding: 3px 17px 1px 17px; }}
    #ribbonTabs QToolButton::menu-indicator {{ image: none; }}
    #ribbonBody {{ background: {body}; border-bottom: 1px solid {line}; }}
    #ribbonBody QToolButton {{ border: 1px solid transparent; border-radius: 4px; padding: 2px; color: {text};
        background: transparent; }}
    #ribbonBody QToolButton:hover:enabled {{ background: {hover}; }}
    #ribbonBody QToolButton:checked, #ribbonBody QToolButton:pressed {{ background: {on}; }}
    #ribbonBody QToolButton:focus {{ border: 1px solid {accent}; }}
    #ribbonBody QToolButton:disabled {{ color: {off}; }}
    #ribbonBody QLabel {{ color: {faint}; }}
    #ribbonBody QFrame#groupLine {{ background: {line}; }}
    #titleBar {{ background: {title}; }}
    #titleBar QToolButton {{ border: 0; border-radius: 4px; padding: 3px; background: transparent; }}
    #titleBar QToolButton:hover:enabled {{ background: {hover}; }}
    #titleBar QToolButton:checked, #titleBar QToolButton:pressed {{ background: {on}; }}
    #titleBar QToolButton::menu-indicator {{ image: none; }}
    #titleBar QLabel {{ color: {text}; }}
    """.format(**c)


def action_of(window, command: str) -> QAction:
    """The action of the main window for a name of ribbon_layout; KeyError if there is none."""
    kind, _, key = command.partition(":")
    if kind == "option":
        return window.option_actions[key]
    if kind == "snap":
        return next(a for a in window.snap_actions if a.data() == key)
    if kind == "dock":
        return getattr(window, key).toggleViewAction()
    action = getattr(window, command, None)
    if not isinstance(action, QAction):
        raise KeyError(f"the Ribbon names '{command}', which is not a command of the main window")
    return action


def small_font(widget: QWidget, step: float = -1.0) -> None:
    font = widget.font()
    if font.pointSizeF() > 0:
        font.setPointSizeF(font.pointSizeF() + step)
    widget.setFont(font)


class CommandButton(QToolButton):
    """Shows an action with a label of its own. (setDefaultAction would show one label in the Ribbon and in the menus.)"""

    about_to_run = Signal()

    def __init__(self, item: RL.Item, actions: List[QAction], large: bool):
        super().__init__()
        self.item, self.actions_ = item, actions
        self.setText(RL.two_lines(item.label) if large else item.label)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon if large else Qt.ToolButtonTextBesideIcon)
        self.setIconSize(QSize(30, 30) if large else QSize(18, 18))
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(item.label)
        if large:
            self.setMinimumWidth(56)
            self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        else:
            self.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        if len(actions) > 1 or item.icon:
            menu = QMenu(self)
            menu.addActions(actions)
            menu.aboutToHide.connect(self.about_to_run)
            self.setMenu(menu)
            self.setPopupMode(QToolButton.InstantPopup)
            self.setToolTip(item.label)
        else:
            self.clicked.connect(self._trigger)
            actions[0].changed.connect(self.follow)
        self.follow()

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        if self.item.icon:              # room for the arrow of the menu, which Qt draws over the end of the label
            hint.setWidth(hint.width() + (18 if self.item.size == RL.LARGE else 6))
        return hint

    def _trigger(self) -> None:
        self.about_to_run.emit()    # closes a Ribbon that lies over the window, before a dialog opens
        self.actions_[0].trigger()
        self.follow()               # the click has toggled the button; it must show what the action says

    def follow(self) -> None:
        if self.item.icon:
            return self.setIcon(icon(self.item.icon))
        a = self.actions_[0]
        if not isValid(a):              # the program ends: Qt deletes the actions before the buttons
            return
        self.setIcon(a.icon())
        self.setEnabled(a.isEnabled())
        self.setCheckable(a.isCheckable())
        self.setChecked(a.isChecked())
        key = a.shortcut().toString(QKeySequence.NativeText)
        name = a.text().replace("&", "").removesuffix("...")
        about = "" if a.toolTip().removesuffix("...") == name else "\n" + a.toolTip()
        self.setToolTip(name + (f" ({key})" if key else "") + about)


class GroupBox(QWidget):
    """A group: its buttons, or one button with a menu when the window is too narrow."""

    def __init__(self, group: RL.Group, window):
        super().__init__()
        self.group = group
        self.buttons: List[CommandButton] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.full = QWidget()
        column = QVBoxLayout(self.full)
        column.setContentsMargins(5, 3, 5, 2)
        column.setSpacing(1)
        grid = QGridLayout()
        grid.setSpacing(1)
        for r in range(SMALL_ROWS):
            grid.setRowStretch(r, 1)
            grid.setRowMinimumHeight(r, 22)
        column.addLayout(grid, 1)
        title = QLabel(group.title, alignment=Qt.AlignCenter)
        small_font(title)
        column.addWidget(title)
        x = y = 0
        actions: List[Optional[QAction]] = []
        for item in group.items:
            own = [action_of(window, k) for k in item.commands]
            actions += own
            large = item.size == RL.LARGE
            b = CommandButton(item, own, large)
            self.buttons.append(b)
            if large:
                x, y = (x + 1, 0) if y else (x, 0)
                grid.addWidget(b, 0, x, SMALL_ROWS, 1)
                x += 1
            else:
                grid.addWidget(b, y, x)
                x, y = (x + 1, 0) if y == SMALL_ROWS - 1 else (x, y + 1)
        self.compact = QToolButton(text=RL.two_lines(group.title))
        self.compact.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.compact.setIconSize(QSize(30, 30))
        self.compact.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.compact.setMinimumWidth(62)
        self.compact.setPopupMode(QToolButton.InstantPopup)
        self.compact.setToolTip(group.title)
        menu = QMenu(self.compact)
        menu.addActions(actions)
        self.compact.setMenu(menu)
        self.compact.hide()
        line = QFrame()
        line.setObjectName("groupLine")
        line.setFixedWidth(1)
        lay.addWidget(self.full)
        lay.addWidget(self.compact)
        lay.addWidget(line)
        self.refresh()

    def refresh(self) -> None:
        for b in self.buttons:
            b.follow()
        self.compact.setIcon(self.buttons[0].icon())

    def widths(self) -> tuple:
        return self.full.sizeHint().width() + 1, self.compact.sizeHint().width() + 1

    def set_full(self, full: bool) -> None:
        self.full.setVisible(full)
        self.compact.setVisible(not full)


class Page(QWidget):
    def __init__(self, tab: RL.Tab, window):
        super().__init__()
        self.groups = [GroupBox(g, window) for g in tab.groups]
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 0, 2, 0)
        lay.setSpacing(0)
        for g in self.groups:
            lay.addWidget(g)
        lay.addStretch(1)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, BODY_HEIGHT)            # the groups shrink, the window may be narrower than all of them

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self.fit()

    def fit(self) -> None:
        widths = [g.widths() for g in self.groups]
        n = RL.fitting([w for w, _ in widths], [c for _, c in widths], self.width() - 4)
        for k, g in enumerate(self.groups):
            g.set_full(k < n)


class Ribbon(QWidget):
    collapsed_changed = Signal(bool)

    def __init__(self, window, file_menu: QMenu):
        super().__init__(window)
        self.collapsed = False
        self.popup: Optional[QFrame] = None         # holds the body while a collapsed Ribbon is open
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.tab_row = QFrame()
        self.tab_row.setObjectName("ribbonTabs")
        row = QHBoxLayout(self.tab_row)
        row.setContentsMargins(0, 0, 6, 0)
        row.setSpacing(0)
        self.file_button = QToolButton(text="File")
        self.file_button.setObjectName("fileButton")
        self.file_button.setMenu(file_menu)
        self.file_button.setPopupMode(QToolButton.InstantPopup)
        row.addWidget(self.file_button)
        self.tab_buttons: List[QToolButton] = []
        self.pages: List[Page] = []
        self.body = QStackedWidget()
        self.body.setObjectName("ribbonBody")
        self.body.setFixedHeight(BODY_HEIGHT)
        self.shortcuts = [QShortcut(QKeySequence(f"Alt+{RL.FILE_KEY}"), window, self.file_button.showMenu)]
        for k, tab in enumerate(RL.TABS):
            b = QToolButton(text=tab.title, checkable=True)
            b.clicked.connect(lambda _=False, k=k: self._clicked(k))
            b.installEventFilter(self)
            row.addWidget(b)
            self.tab_buttons.append(b)
            page = Page(tab, window)
            for group in page.groups:
                group.compact.menu().aboutToHide.connect(self._command_done)
                for button in group.buttons:
                    button.about_to_run.connect(self._command_done)
            self.pages.append(page)
            self.body.addWidget(page)
            self.shortcuts.append(QShortcut(QKeySequence(f"Alt+{tab.key}"), window, lambda k=k: self.open_tab(k)))
        for b in (self.file_button, *self.tab_buttons):
            b.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            b.setFixedHeight(31)
            b.setFocusPolicy(Qt.TabFocus)
        row.addStretch(1)
        help_button = QToolButton()
        help_button.setDefaultAction(window.a_help)
        help_button.setToolButtonStyle(Qt.ToolButtonIconOnly)
        row.addWidget(help_button)
        lay.addWidget(self.tab_row)
        lay.addWidget(self.body)
        self.select(0)

    # ---------------------------------------------------------------- tabs
    def current(self) -> int:
        return self.body.currentIndex()

    def select(self, k: int) -> None:
        self.body.setCurrentIndex(k)
        for i, b in enumerate(self.tab_buttons):
            b.setChecked(i == k and (not self.collapsed or self.popup is not None))

    def open_tab(self, k: int) -> None:
        self.select(k)
        if self.collapsed:
            self._show_popup()

    def _clicked(self, k: int) -> None:
        self.open_tab(k)

    def eventFilter(self, watched, ev) -> bool:
        if ev.type() == QEvent.MouseButtonDblClick and watched in self.tab_buttons and ev.button() == Qt.LeftButton:
            self.set_collapsed(not self.collapsed)
            return True
        if watched is self.popup and ev.type() == QEvent.Hide:
            self._take_back()
        return super().eventFilter(watched, ev)

    # ---------------------------------------------------------------- collapsed: a click on a tab lays the body over the window
    def set_collapsed(self, collapsed: bool) -> None:
        if self.popup is not None:
            self.popup.hide()
        if collapsed == self.collapsed:
            return
        self.collapsed = collapsed
        self.body.setVisible(not collapsed)
        self.select(self.current())
        self.collapsed_changed.emit(collapsed)

    def _show_popup(self) -> None:
        if self.popup is None:
            self.popup = QFrame(self, Qt.Popup)
            lay = QVBoxLayout(self.popup)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.addWidget(self.body)
            self.popup.installEventFilter(self)
        self.popup.setFixedWidth(self.width())
        self.popup.move(self.mapToGlobal(QPoint(0, self.tab_row.height())))
        self.body.show()
        self.popup.show()
        self.select(self.current())

    def _command_done(self) -> None:
        if self.popup is not None:
            self.popup.hide()

    def _take_back(self) -> None:
        popup, self.popup = self.popup, None
        self.body.setParent(self)
        self.layout().addWidget(self.body)
        self.body.setVisible(not self.collapsed)
        popup.removeEventFilter(self)
        popup.deleteLater()
        self.select(self.current())

    # ---------------------------------------------------------------- appearance
    def set_tab_keys(self, on: bool) -> None:
        """Alt + letter opens the tabs. Off while the menu bar shows: the same keys open its menus."""
        for s in self.shortcuts:
            s.setEnabled(on)

    def refresh(self) -> None:
        """After a change of the theme: the icons are drawn again."""
        for page in self.pages:
            for g in page.groups:
                g.refresh()


def file_menu(window, recent: QMenu) -> QMenu:
    """The menu of the File button."""
    menu = QMenu(window)
    for title, names in RL.FILE:
        actions = [action_of(window, k) for k in names]
        if title in ("Import", "Export"):
            menu.addMenu(title).addActions(actions)
            continue
        if title != "Model":
            menu.addSeparator()
        menu.addActions(actions)
        if title == "Model":
            menu.insertMenu(actions[2], recent)
            menu.addSeparator()
    return menu
