"""An error in a slot of a dialog is shown to the user. Qt only passes it to ``sys.excepthook``, which writes to a console, and the
packaged program has none: the button then seemed to do nothing."""
from __future__ import annotations

import threading
import time
import traceback

from PySide6.QtWidgets import QApplication, QMessageBox

from .. import APP_NAME
from .document import EditCancelled


class ErrorBox:
    """Replaces ``sys.excepthook``. ``before``: the former hook, which still writes to the console."""

    QUIET = 3.0         # seconds after a box in which the same error (of a timer or a repaint) is not shown again

    def __init__(self, before):
        self.before = before
        self.open = False
        self.last, self.closed = "", 0.0

    def __call__(self, kind, exc, tb) -> None:
        if issubclass(kind, EditCancelled):
            return                  # a change refused because the model stays locked is not an error
        self.before(kind, exc, tb)
        if (not issubclass(kind, Exception) or self.open or QApplication.instance() is None
                or threading.current_thread() is not threading.main_thread()):
            return
        details = "".join(traceback.format_exception(kind, exc, tb))
        if details == self.last and time.monotonic() - self.closed < self.QUIET:
            return
        self.open = True
        try:
            self.show(f"The last action was stopped by an error: {kind.__name__}: {exc}\n\nIf it changed the model, look at the model "
                      "before you go on. Edit > Undo takes back the last finished change.", details)
        finally:
            self.open, self.last, self.closed = False, details, time.monotonic()

    def show(self, text: str, details: str) -> None:
        box = QMessageBox(QMessageBox.Critical, APP_NAME, text, QMessageBox.Close, QApplication.activeWindow())
        box.setDetailedText(details)
        box.exec()
