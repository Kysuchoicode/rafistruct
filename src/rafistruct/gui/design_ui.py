"""Windows of the Design menu: code settings and summary table (roadmap step 4.6b)."""
from __future__ import annotations

from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QTableView, QVBoxLayout, QWidget)

from .. import APP_NAME
from ..design import FAIL, NEEDS_STEEL, NOT_SUPPORTED, DesignReport
from . import design_results as DR
from .dialogs import OptionalEdit, SciEdit, buttons, num, warn
from .icons import icon
from .tables_ui import TableModel


class DesignSettingsDialog(QDialog):
    """Design > Design Settings."""

    LTB = {"general": "General case, 6.3.2.2", "rolled": "Rolled or equivalent welded sections, 6.3.2.3"}

    EC2 = (("gamma_c", "Partial factor of concrete γc, 2.4.2.4"), ("gamma_s", "Partial factor of reinforcement γs, 2.4.2.4"),
           ("alpha_cc", "αcc, 3.1.6(1)"), ("alpha_ct", "αct, 3.1.6(2)"), ("cot_theta_max", "Largest cot θ of the struts, 6.2.3(2)"),
           ("C_Rdc", "CRd,c, 6.2.2(1)"), ("k1_shear", "k1, 6.2.2(1)"), ("v_min", "Factor of vmin (6.3N)"),
           ("nu", "Factor of ν (6.6N)"), ("k1_red", "k1, 5.5(4)"), ("k2_red", "k2, 5.5(4)"),
           ("theta_0", "Basic inclination θ0, 5.2(5)"), ("lambda_lim", "Factor of λlim (5.13N)"), ("c_curvature", "c, 5.8.8.2(4)"))

    def __init__(self, settings: DR.DesignSettings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Design Settings")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.code = QComboBox()
        for key, cls in DR.CODES.items():
            self.code.addItem(cls.name, key)
        fl.addRow("Design code", self.code)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack)
        page = QWidget()
        f = QFormLayout(page)
        self.edits = {}
        for key, label in (("gamma_M0", "Partial factor γM0, 6.1(1)"), ("gamma_M1", "Partial factor γM1, 6.1(1)"),
                           ("lambda_LT0", "λLT,0, 6.3.2.3(1)"), ("beta_LT", "β, 6.3.2.3(1)")):
            self.edits[key] = SciEdit()
            f.addRow(label, self.edits[key])
        self.edits["eta"] = OptionalEdit(None, "1.20 up to fy = 460 MPa, 1.00 above")
        f.addRow("Shear area factor η, EN 1993-1-5 5.1(2)", self.edits["eta"])
        self.ltb = QComboBox()
        for key in DR.LTB_METHODS:
            self.ltb.addItem(self.LTB[key], key)
        f.addRow("Lateral-torsional buckling", self.ltb)
        b = QPushButton("Recommended Values")
        b.setAutoDefault(False)
        b.clicked.connect(lambda: self._show(DR.recommended_ec3()))
        f.addRow(b)
        note = QLabel("The National Annex of the country may give other values than the recommended ones.")
        note.setWordWrap(True)
        f.addRow(note)
        self.stack.addWidget(page)
        aisc = QLabel("\n".join(f"{k}: {v}" for k, v in DR.CODES["AISC360_22"].parameters().items())
                      + "\n\nThe resistance factors are fixed by the Specification.")
        aisc.setWordWrap(True)
        aisc.setAlignment(Qt.AlignTop)
        self.stack.addWidget(aisc)
        page = QWidget()
        f = QFormLayout(page)
        self.gamma_m = OptionalEdit(settings.tcvn["gamma_m"], "Table 3 by steel grade; 1.10 without a grade")
        f.addRow("Partial factor of the steel γm, Table 3", self.gamma_m)
        note = QLabel("Elastic checks. The working condition factor γc (Table 1) is given for each frame in Assign > Frame > "
                      "Design Data. The importance factor γn belongs to the load combinations (TCVN 2737:2023, Annex H) "
                      "and is not used again here.")
        note.setWordWrap(True)
        f.addRow(note)
        self.stack.addWidget(page)
        page = QWidget()
        f = QFormLayout(page)
        self.ec2 = {}
        for key, label in self.EC2:
            self.ec2[key] = OptionalEdit(settings.ec2[key], "0.18 / γc") if key == "C_Rdc" else SciEdit(settings.ec2[key])
            f.addRow(label, self.ec2[key])
        b = QPushButton("Recommended Values")
        b.setAutoDefault(False)
        b.clicked.connect(lambda: [self.ec2[k].setValue(v) for k, v in DR.recommended_ec2().items()])
        f.addRow(b)
        note = QLabel("The National Annex of the country may give other values than the recommended ones. The reinforcement "
                      "is given in Define > Frame Sections.")
        note.setWordWrap(True)
        f.addRow(note)
        self.stack.addWidget(page)
        aci = QLabel("\n".join(f"{k}: {v}" for k, v in DR.CODES["ACI318_19"].parameters().items())
                     + "\n\nThe strength reduction factors are fixed by the Code (members with ties). The reinforcement is given in "
                       "Define > Frame Sections.")
        aci.setWordWrap(True)
        aci.setAlignment(Qt.AlignTop)
        self.stack.addWidget(aci)
        page = QWidget()
        f = QFormLayout(page)
        self.tcvn5574 = {}
        for key, label in (("gamma_b1", "Factor γb1 of Rb and Rbt, 6.1.2.3 a)"), ("gamma_b3", "Factor γb3 of Rb of columns, 6.1.2.3 c)")):
            self.tcvn5574[key] = SciEdit(settings.tcvn5574[key])
            f.addRow(label, self.tcvn5574[key])
        note = QLabel("Beams: bending, inclined sections under moment and shear (8.1.3), and 15% more steel in a section that is weaker than its "
                      "cracking moment (8.1.2.1.3). Columns: two-line diagram, 8.1.2.7; φL from the long-term share in the design data, else 2.\n\n"
                      "γb1: 0.9 for long-term loads, 1.0 for short-term loads; the value is used for every combination. γb3: 0.85 for columns that "
                      "are cast in lifts above 1.5 m, else 1.0. The concrete class and the grades of the reinforcement are given in Define > "
                      "Materials, the reinforcement in Define > Frame Sections. The importance factor γn belongs to the load combinations "
                      "(TCVN 2737:2023, Annex H).")
        note.setWordWrap(True)
        f.addRow(note)
        self.stack.addWidget(page)
        lay.addWidget(buttons(self))
        self.code.currentIndexChanged.connect(self.stack.setCurrentIndex)
        self.code.setCurrentIndex(list(DR.CODES).index(settings.code))
        self._show(settings.ec3)

    def _show(self, ec3) -> None:
        for key, e in self.edits.items():
            e.setValue(ec3[key])
        self.ltb.setCurrentIndex(self.ltb.findData(ec3["ltb_method"]))

    def settings(self) -> DR.DesignSettings:
        ec3 = {}
        for key, e in self.edits.items():
            try:
                ec3[key] = e.value()
            except ValueError:
                raise ValueError(f"{key}: '{e.text()}' is not a number") from None
        try:
            gamma_m = self.gamma_m.value()
        except ValueError:
            raise ValueError(f"gamma_m: '{self.gamma_m.text()}' is not a number") from None
        ec2 = {}
        for key, e in self.ec2.items():
            try:
                ec2[key] = e.value()
            except ValueError:
                raise ValueError(f"{key}: '{e.text()}' is not a number") from None
        tcvn5574 = {}
        for key, e in self.tcvn5574.items():
            try:
                tcvn5574[key] = e.value()
            except ValueError:
                raise ValueError(f"{key}: '{e.text()}' is not a number") from None
        s = DR.DesignSettings(self.code.currentData(), {**ec3, "ltb_method": self.ltb.currentData()},
                              {"gamma_m": gamma_m}, ec2, tcvn5574)
        s.make()
        return s

    def accept(self):
        try:
            self.settings()
        except ValueError as exc:
            return warn(self, str(exc))
        super().accept()


class DesignSummaryWindow(QWidget):
    """Design > Design Summary Table. Clicking a row selects the frame in the views. The main window
    closes it when its results are no longer valid."""

    def __init__(self, main, report: DesignReport, warning: str = ""):
        super().__init__(main, Qt.Window)
        self.main, self.report = main, report
        self.setWindowTitle(f"Design Summary - {APP_NAME}")
        self.setWindowIcon(icon("tables"))
        self.resize(1080, 480)
        lay = QVBoxLayout(self)
        head = QLabel(DR.summary_text(report, len(main.doc.model.frames))
                      + "\nCombinations: " + ", ".join(report.combinations))
        head.setWordWrap(True)
        lay.addWidget(head)
        if warning:
            w = QLabel(warning)
            w.setWordWrap(True)
            w.setStyleSheet("color:#8a5300")
            lay.addWidget(w)
        h = QHBoxLayout()
        h.addWidget(QLabel("Show ratios from"))
        self.min_ratio = num(0.0, 0.0, 1000.0, 2, 0.1)
        h.addWidget(self.min_ratio)
        h.addWidget(QLabel("(members that are not supported or need reinforcement are always shown)"))
        h.addStretch(1)
        lay.addLayout(h)
        self.view = QTableView()
        self.view.setSortingEnabled(True)
        self.view.setAlternatingRowColors(True)
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.proxy = QSortFilterProxyModel()
        self.proxy.setSortRole(Qt.UserRole)
        self.view.setModel(self.proxy)
        self.view.clicked.connect(self._select)
        lay.addWidget(self.view)
        self.info = QLabel()
        lay.addWidget(self.info)
        self.min_ratio.valueChanged.connect(self.refresh)
        self.refresh()

    def refresh(self, *_):
        header, rows = DR.summary_table(self.report, self.min_ratio.value())
        self.model = _SummaryModel(header, rows)
        self.proxy.setSourceModel(self.model)
        self.view.resizeColumnsToContents()
        for c in range(len(header)):
            self.view.setColumnWidth(c, min(self.view.columnWidth(c), 360))
        self.info.setText(f"{len(rows)} of {len(self.report.members)} checked members shown")

    def _select(self, index):
        name = self.proxy.data(self.proxy.index(index.row(), 0), Qt.UserRole)
        self.main.doc.selection = {("frame", name)}
        self.main.doc.notify("selection")


class _SummaryModel(TableModel):
    """Table with the ratio in 3 decimals (already rounded up) and coloured status text."""

    def data(self, index, role=Qt.DisplayRole):
        name, v = self.headers[index.column()], self.rows[index.row()][index.column()]
        if role == Qt.DisplayRole and name == "Ratio" and v != "":
            return f"{v:.3f}"
        if role == Qt.ToolTipRole:
            return str(v)
        if role == Qt.ForegroundRole and name == "Status":
            from PySide6.QtGui import QColor
            return QColor({FAIL: "#B3261E", NOT_SUPPORTED: "#8A5300", NEEDS_STEEL: "#6B3FA0"}.get(v, "#14653A"))
        return super().data(index, role)
