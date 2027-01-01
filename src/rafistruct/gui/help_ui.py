"""F1 in every window and the tool tips of the forms (ROADMAP 16.6). The texts are in ``form_help``."""
from __future__ import annotations

import shiboken6
from typing import List, Optional

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QAbstractButton, QApplication, QBoxLayout, QDialog, QFormLayout, QGridLayout, QGroupBox, QHeaderView,
                               QLabel, QTableView, QToolTip, QWidget)

from .form_help import TIPS, tip, topic
from .guide_ui import GuideWindow


def class_names(w: QObject) -> List[str]:
    return [c.__name__ for c in type(w).__mro__]


def _form_of(w: QWidget) -> Optional[QWidget]:
    """The dialog, or the panel with tips, that holds the widget."""
    while w is not None and not isinstance(w, QDialog) and type(w).__name__ not in TIPS:
        w = w.parentWidget()
    return w


def _text(w) -> str:
    if isinstance(w, QGroupBox):
        return w.title()
    return w.text() if isinstance(w, (QLabel, QAbstractButton)) else ""


def _layouts(layout):
    yield layout
    for k in range(layout.count()):
        if layout.itemAt(k).layout() is not None:
            yield from _layouts(layout.itemAt(k).layout())


def _beside(w: QWidget) -> List[str]:
    """Texts that stand at the left of a widget or above it in the layout of its parent, the nearest first."""
    parent = w.parentWidget()
    if parent is None or parent.layout() is None:
        return []
    for lay in _layouts(parent.layout()):
        at = lay.indexOf(w)
        if at < 0:
            continue
        if isinstance(lay, QFormLayout):
            label = lay.labelForField(w)
            return [_text(label)] if label is not None else []
        if isinstance(lay, QGridLayout):
            row, column, _, _ = lay.getItemPosition(at)
            cells = [(row, c) for c in range(column - 1, -1, -1)] + [(r, column) for r in range(row - 1, -1, -1)]
            found = [lay.itemAtPosition(r, c) for r, c in cells]
            return [x.widget().text() for x in found if x is not None and isinstance(x.widget(), QLabel)]
        if isinstance(lay, QBoxLayout) and at and isinstance(lay.itemAt(at - 1).widget(), QLabel):
            return [lay.itemAt(at - 1).widget().text()]
        return []
    return []


def _header(w: QWidget, pos) -> List[str]:
    """The header of the column of a table under the mouse."""
    table = w.parentWidget()
    if isinstance(table, QHeaderView) and table.orientation() == Qt.Horizontal:
        section, model = table.logicalIndexAt(pos), table.model()
    elif isinstance(table, QTableView):
        section, model = table.columnAt(pos.x()), table.model()
    else:
        return []
    return [str(model.headerData(section, Qt.Horizontal) or "")] if model is not None and section >= 0 else []


def tip_of(w: QWidget, pos=None) -> Optional[str]:
    """Tool tip of ``form_help`` for the widget under the mouse, or for the field that it is a part of."""
    form = _form_of(w)
    if form is None:
        return None
    classes, found = class_names(form), _header(w, pos) if pos is not None else []
    while w is not None and w is not form:
        found += [_text(w), *_beside(w)]
        text = tip(classes, found)
        if text:
            return text
        w, found = w.parentWidget(), []
    return None


class FormHelp(QObject):
    """Event filter of the application: F1 opens the guide at the chapter of the active window; a field without its own tool tip
    gets the one of ``form_help``. ``tips`` False: no tool tips in forms."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.tips = True
        self.dialog_guide: Optional[GuideWindow] = None

    def eventFilter(self, obj, ev) -> bool:
        kind = ev.type()
        if kind == QEvent.ToolTip and isinstance(obj, QWidget):
            return self._tool_tip(obj, ev)
        if kind == QEvent.KeyPress and ev.key() == Qt.Key_F1 and ev.modifiers() == Qt.NoModifier and isinstance(obj, QWidget):
            w = obj.window()
            if w is not self.window and not isinstance(w, GuideWindow):
                self.show_guide(w)
                return True
        return False

    def _tool_tip(self, w: QWidget, ev) -> bool:
        if _form_of(w) is None:
            return False                # the main window: menus, Ribbon, views
        if not self.tips:
            return True
        if w.toolTip():
            return False
        text = tip_of(w, ev.pos())
        if text:
            QToolTip.showText(ev.globalPos(), f"<p>{text}</p>", w)       # a paragraph is broken into lines
        return bool(text)

    def show_guide(self, w: Optional[QWidget] = None) -> GuideWindow:
        """The guide at the chapter of the window ``w``. While a dialog waits for an answer it blocks all other windows except its own, so
        the guide then belongs to the dialog and closes with it."""
        title = None
        at = w
        while at is not None and title is None:         # a message box: the window that shows it
            title = topic(class_names(at), at.windowTitle())
            at = at.parentWidget()
        modal = QApplication.activeModalWidget()
        if modal is None:
            guide = self.window.main_guide()
        else:
            guide = self.dialog_guide
            if guide is None or not shiboken6.isValid(guide) or guide.parentWidget() is not modal:
                guide = self.dialog_guide = GuideWindow(modal)
        guide.show()
        guide.raise_()
        guide.activateWindow()
        if title:
            guide.open_at(title)
        return guide
