"""Options > Connect to Claude Desktop: lets the extension of Claude Desktop read the open model, and the panel where the user
applies or discards the changes that Claude proposes.

Only programs of the same user of this computer can connect. The connection is off when the program starts.
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDockWidget, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import APP_NAME
from ..assistant.channel import MAX_REQUEST, answer, channel_name
from ..assistant.editing import ANALYSIS, DESIGN, NO_RUN, OUTDATED, WAITING
from .document import Document
from .preferences import readable

ACTION_COLORS = {"Add": "#0B7A33", "Change": "#A85B00", "Delete": "#8E24AA"}    # as in the views, darker for text
RUNS = {ANALYSIS: "Apply also runs the analysis.", DESIGN: "Apply also runs the analysis and the design check of all frames."}


class AssistantServer(QObject):
    """Answers the requests of the extension. document: gives the model that is open now."""

    def __init__(self, document: Callable[[], Document], parent: Optional[QObject] = None, name: str = ""):
        super().__init__(parent)
        self.document, self.name = document, name or channel_name()
        self.sockets = set()
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.newConnection.connect(self._connected)

    def is_on(self) -> bool:
        return self.server.isListening()

    def start(self) -> None:
        """RuntimeError if the channel cannot be opened."""
        if self.is_on():
            return
        probe = QLocalSocket()
        probe.connectToServer(self.name)
        if probe.waitForConnected(300):
            probe.abort()
            raise RuntimeError(f"Another window of {APP_NAME} is connected to Claude Desktop. Switch it off there first")
        QLocalServer.removeServer(self.name)        # left behind by a program that was stopped
        if not self.server.listen(self.name):
            raise RuntimeError(f"The connection for Claude Desktop could not be opened: {self.server.errorString()}")

    def stop(self) -> None:
        self.server.close()
        for s in list(self.sockets):
            s.abort()
        self.sockets.clear()

    def _connected(self) -> None:
        while self.server.hasPendingConnections():
            s = self.server.nextPendingConnection()
            self.sockets.add(s)
            s.readyRead.connect(lambda s=s: self._read(s))
            s.disconnected.connect(lambda s=s: self._gone(s))
            self._read(s)

    def _gone(self, s: QLocalSocket) -> None:
        self.sockets.discard(s)
        s.deleteLater()

    def _read(self, s: QLocalSocket) -> None:
        while s.canReadLine():
            line = bytes(s.readLine())
            s.write(answer(self.document(), line, QApplication.activeModalWidget() is not None))
            s.flush()
        if s.bytesAvailable() > MAX_REQUEST:
            s.abort()


class ProposalDock(QDockWidget):
    """The changes that Claude proposes, with Apply and Discard. The table is worked out from the two models, see
    ``rafistruct.assistant.changes``."""

    applied, discarded = Signal(), Signal()

    def __init__(self, parent=None):
        super().__init__("Proposal of Claude", parent)
        self.setObjectName("proposal_dock")
        w = QWidget()
        lay = QVBoxLayout(w)
        self.title, self.notes = QLabel(), QLabel()
        for label in (self.title, self.notes):
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)           # the text comes from outside the program
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        font = self.title.font()
        font.setBold(True)
        self.title.setFont(font)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Action", "What", "Names", "Values"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        for k, width in enumerate((58, 100, 80)):
            self.table.setColumnWidth(k, width)
        self.bt_apply, self.bt_discard = QPushButton("Apply"), QPushButton("Discard")
        self.bt_apply.clicked.connect(self.applied)
        self.bt_discard.clicked.connect(self.discarded)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.bt_apply)
        row.addWidget(self.bt_discard)
        lay.addWidget(self.title)
        lay.addWidget(self.table, 1)
        lay.addWidget(self.notes)
        lay.addLayout(row)
        self.setWidget(w)
        self._shown = None
        self.show_proposal(None)

    def show_proposal(self, doc: Optional[Document]) -> None:
        p = doc.proposal if doc is not None else None
        status = p.status_now(doc) if p is not None else None
        waiting = status == WAITING
        self.bt_apply.setEnabled(waiting)
        self.bt_discard.setEnabled(status in (WAITING, OUTDATED))
        if status not in (WAITING, OUTDATED):
            self._shown = None
            self.title.setText("No proposal is waiting." if p is None else f"{p.title}: {status}.")
            self.table.setRowCount(0)
            self.notes.setText("")
            return self.hide()
        if p is not self._shown:
            self._shown = p
            self._fill(p)
        self.title.setText(p.title)
        self.notes.setText("\n".join(self._notes(doc, p, waiting)))

    @staticmethod
    def _notes(doc: Document, p, waiting: bool) -> list:
        if not waiting:
            return ["The model was changed after this proposal, so it can no longer be applied. Ask Claude to propose again."]
        out = [f"{x.kind.capitalize()}: {x.text}" for x in p.new_problems[:8]]
        if len(p.new_problems) > 8:
            out.append(f"{len(p.new_problems) - 8} more problems; Analyze shows all of them.")
        if p.changes and doc.analysis is not None:
            out.append("The analysis results will be deleted.")
        if p.run != NO_RUN:
            out.append(RUNS[p.run])
        if p.changes:
            out.append("In the views: green is new, orange is changed, purple is deleted. Undo takes everything back in one step.")
        return out

    def _fill(self, p) -> None:
        self.table.setRowCount(len(p.changes))
        back = QApplication.palette().base().color().name()
        for r, c in enumerate(p.changes):
            n = len(c.names)
            for k, text in enumerate((c.action, c.what if n == 1 else f"{c.what} ({n})", c.names_text(), c.text)):
                it = QTableWidgetItem(text)
                it.setToolTip(", ".join(c.names) if k == 2 else text)
                if k == 0:
                    it.setForeground(QColor(readable(ACTION_COLORS[c.action], back)))
                self.table.setItem(r, k, it)
        self.table.resizeRowsToContents()
