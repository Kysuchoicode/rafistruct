"""Dialogs of the earthquake analysis: masses, response spectra, response spectrum cases."""
from __future__ import annotations

import copy
from typing import List, Optional, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..model import DIRECTIONAL_RULES, MODAL_RULES, NONSTRUCTURAL, SPECTRUM_DIRECTIONS, SpectrumCase
from ..spectra import CODES, GROUND, Spectrum
from . import design_data as DD
from .dialogs import DefineListDialog, SciEdit, buttons, hint_label, warn
from .document import Document

DIRECTIONAL_LABELS = {"SRSS": "SRSS", "100+30": "100% + 30%"}
NONSTRUCTURAL_LABELS = {"brittle": "brittle, fixed to the structure (0.005 h)", "ductile": "ductile (0.0075 h)",
                        "none": "none, or not disturbed by the drift (0.010 h)"}


class MassSourceDialog(QDialog):
    """Define > Mass Source and Modes."""

    def __init__(self, main):
        super().__init__(main)
        self.doc: Document = main.doc
        m = self.doc.model
        self.setWindowTitle("Mass Source and Modes")
        self.resize(460, 420)
        lay = QVBoxLayout(self)
        self.elements = QCheckBox("Weight of frames and shells, and joint masses")
        self.elements.setChecked(m.mass_source.elements)
        lay.addWidget(self.elements)
        lay.addWidget(QLabel("Downward loads of these load cases, divided by g:"))
        self.table = QTableWidget(len(m.load_cases), 2)
        self.table.setHorizontalHeaderLabels(["Load case", "Factor (0: not a mass)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for r, name in enumerate(m.load_cases):
            it = QTableWidgetItem(name)
            it.setFlags(Qt.ItemIsEnabled)
            self.table.setItem(r, 0, it)
            self.table.setCellWidget(r, 1, SciEdit(m.mass_source.loads.get(name, 0.0)))
        lay.addWidget(self.table)
        fl = QFormLayout()
        self.modes = QSpinBox(minimum=1, maximum=10000, value=m.n_modes)
        fl.addRow("Number of modes", self.modes)
        lay.addLayout(fl)
        lay.addWidget(hint_label(
            "A load case with a self-weight multiplier already contains the weight of the elements: use either that case or the check "
            "mark above, not both. TCVN 9386-1:2025 3.2.4: permanent loads with factor 1, variable loads with factor ψE. "
            "The modes must have at least 90% of the mass in each direction; the analysis warns if they do not."))
        lay.addWidget(buttons(self))

    def accept(self):
        try:
            loads = {self.table.item(r, 0).text(): self.table.cellWidget(r, 1).value() for r in range(self.table.rowCount())}
            with self.doc.edit("Mass source") as m:
                m.set_mass_source(self.elements.isChecked(), {k: f for k, f in loads.items() if f})
                m.set_modes(self.modes.value())
        except ValueError as exc:
            return warn(self, str(exc))
        super().accept()


class NodeMassDialog(QDialog):
    """Assign > Joint > Joint Masses."""

    def __init__(self, doc: Document, names: Sequence[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assign Joint Masses")
        u = DD.unit_labels(doc.model)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.mass = SciEdit(doc.model.nodes[names[0]].mass)
        fl.addRow(f"Mass ({u['force']}·s²/{u['length']})", self.mass)
        lay.addWidget(hint_label(f"{len(names)} nodes selected. The mass acts along X, Y and Z and replaces the old one; 0 removes it. "
                                 "It has no weight. In kN and m the unit is the tonne."))
        lay.addWidget(buttons(self))

    def accept(self):
        try:
            if self.mass.value() < 0.0:
                return warn(self, "The mass must be >= 0")
        except ValueError:
            return warn(self, "The mass must be a number")
        super().accept()


class SpectrumDialog(QDialog):
    def __init__(self, spectrum: Spectrum, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Response Spectrum")
        self.resize(480, 500)
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.name = QLineEdit(spectrum.name)
        fl.addRow("Name", self.name)
        self.kind = QComboBox()
        for kind, code in CODES.items():
            self.kind.addItem(f"Design spectrum of {code}, horizontal", kind)
        self.kind.addItem("Table of periods and accelerations", "table")
        self.kind.setCurrentIndex(self.kind.findData(spectrum.kind))
        fl.addRow("Kind", self.kind)
        self.code = QWidget()
        f = QFormLayout(self.code)
        f.setContentsMargins(0, 0, 0, 0)
        self.ag = SciEdit(spectrum.ag or 0.0)
        f.addRow("Design ground acceleration ag / g", self.ag)
        self.ground = QComboBox()
        self.ground.addItems(list(GROUND[1]))
        self.ground.setCurrentText(spectrum.ground)
        f.addRow("Ground type", self.ground)
        self.shape = QComboBox()
        for k in GROUND:
            self.shape.addItem(f"Type {k}", k)
        self.shape.setCurrentIndex(self.shape.findData(spectrum.shape))
        f.addRow("Spectrum type", self.shape)
        self.q = SciEdit(spectrum.q)
        f.addRow("Behaviour factor q", self.q)
        self.beta = SciEdit(spectrum.beta)
        f.addRow("Lower bound factor β", self.beta)
        self.own = QCheckBox("Own values of the National Annex:")
        self.own.setChecked(spectrum.soil is not None)
        self.soil = [SciEdit(v) for v in spectrum.soil or GROUND[1]["B"]]
        self.soil_box = QWidget()
        grid = QGridLayout(self.soil_box)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(self.own, 0, 0, 1, 4)
        for k, (text, box) in enumerate(zip(("S", "TB (s)", "TC (s)", "TD (s)"), self.soil)):
            grid.addWidget(QLabel(text), 1, k)
            grid.addWidget(box, 2, k)
        f.addRow(self.soil_box)
        f.addRow(hint_label("ag = γI·agR, with the importance factor γI, on ground type A. The factor q depends on the structural "
                            "system and its ductility class; the program does not check the detailing that goes with it."))
        lay.addWidget(self.code)
        self.asce = QWidget()
        f = QFormLayout(self.asce)
        f.setContentsMargins(0, 0, 0, 0)
        self.SDS, self.SD1, self.TL = (SciEdit(v or 0.0) for v in (spectrum.SDS, spectrum.SD1, spectrum.TL))
        f.addRow("Design acceleration SDS / g, short periods", self.SDS)
        f.addRow("Design acceleration SD1 / g, period 1 s", self.SD1)
        f.addRow("Long-period transition period TL (s)", self.TL)
        f.addRow(hint_label("SDS and SD1 of 11.4.5, with the site class already in them; 11.4.8 says where a study of the site is needed. The "
                            "spectrum is not divided by R / Ie: give Ie / R as the factor in the response spectrum case (12.9.1.2). "
                            "The program does not scale the results to the base shear of 12.8 (12.9.1.4)."))
        lay.addWidget(self.asce)
        self.points = QWidget()
        p = QVBoxLayout(self.points)
        p.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Period T (s)", "Sa / g"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for t, a in spectrum.points or [(0.0, 0.0)]:
            self._add(t, a)
        p.addWidget(self.table)
        row = QHBoxLayout()
        for text, fn in (("Add row", lambda: self._add(0.0, 0.0)), ("Delete row", lambda: self.table.removeRow(self.table.currentRow())),
                         ("Paste", self.paste)):
            b = QPushButton(text)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, fn=fn: fn())
            row.addWidget(b)
        row.addStretch(1)
        p.addLayout(row)
        p.addWidget(hint_label("Straight lines between the points; before the first and after the last point the value stays constant. "
                               "Paste takes two columns copied from a spreadsheet."))
        lay.addWidget(self.points)
        lay.addStretch(1)
        lay.addWidget(buttons(self))
        self.kind.currentIndexChanged.connect(self._show_kind)
        for signal in (self.ground.currentIndexChanged, self.shape.currentIndexChanged, self.own.toggled):
            signal.connect(self._show_soil)
        self._show_kind()
        self._show_soil()

    def _show_kind(self, *_) -> None:
        kind = self.kind.currentData()
        self.points.setVisible(kind == "table")
        self.asce.setVisible(kind == "asce7-16")
        self.code.setVisible(kind in ("tcvn9386", "en1998"))
        self.soil_box.setVisible(kind == "en1998")

    def _show_soil(self, *_) -> None:
        """Without own values the boxes show the recommended ones of the ground type."""
        for box, v in zip(self.soil, GROUND[self.shape.currentData()][self.ground.currentText()]):
            box.setEnabled(self.own.isChecked())
            if not self.own.isChecked():
                box.setValue(v)

    def _add(self, t: float, a: float) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate((t, a)):
            self.table.setItem(r, c, QTableWidgetItem(DD.number_text(v)))

    def paste(self, text: Optional[str] = None) -> None:
        """Replace the points by two columns of numbers from the clipboard."""
        text = QApplication.clipboard().text() if text is None else text
        try:
            rows = [[DD.parse_number(x) for x in (line.split("\t") if "\t" in line else line.split())]
                    for line in text.splitlines() if line.strip()]
        except ValueError:
            rows = []
        if not rows or any(len(r) != 2 for r in rows):
            return warn(self, "The clipboard does not contain two columns of numbers")
        self.table.setRowCount(0)
        for r in rows:
            self._add(*r)

    def spectrum(self) -> Spectrum:
        """ValueError if the input is not valid."""
        name = self.name.text().strip()
        if not name:
            raise ValueError("The name cannot be empty")
        kind = self.kind.currentData()
        if kind == "table":
            try:
                points = [tuple(DD.parse_number(self.table.item(r, c).text()) for c in (0, 1)) for r in range(self.table.rowCount())]
            except (ValueError, AttributeError):
                raise ValueError("Every period and acceleration must be a number") from None
            return Spectrum(name, "table", points=points).check()
        if kind == "asce7-16":
            return Spectrum(name, kind, SDS=self.SDS.value(), SD1=self.SD1.value(), TL=self.TL.value()).check()
        soil = tuple(box.value() for box in self.soil) if kind == "en1998" and self.own.isChecked() else None
        return Spectrum(name, kind, ag=self.ag.value(), ground=self.ground.currentText(), shape=self.shape.currentData(), q=self.q.value(),
                        beta=self.beta.value(), soil=soil).check()

    def accept(self):
        try:
            self.spectrum()
        except ValueError as exc:
            return warn(self, str(exc))
        super().accept()


class SpectraDialog(DefineListDialog):
    title = "Define Response Spectra"

    def names(self) -> List[str]:
        return list(self.doc.model.spectra)

    def describe(self, name) -> str:
        s = self.doc.model.spectra.get(name)
        if s is None:
            return ""
        if s.kind == "table":
            return f"Table, {len(s.points)} points"
        if s.kind == "asce7-16":
            return f"{s.code}\nSDS / g = {s.SDS:g}\nSD1 / g = {s.SD1:g}\nTL = {s.TL:g} s"
        ground = f"Ground {s.ground}, type {s.shape}" if s.soil is None else "S, TB, TC, TD: " + ", ".join(f"{v:g}" for v in s.soil)
        return f"{s.code}\nag / g = {s.ag:g}\n{ground}\nq = {s.q:g}"

    def _edit(self, spectrum: Spectrum, old: Optional[str] = None) -> None:
        d = SpectrumDialog(spectrum, self)
        if d.exec() == QDialog.Accepted:
            self.store(d.spectrum(), old)

    def store(self, s: Spectrum, old: Optional[str] = None) -> None:
        m = self.doc.model
        if s.name != old and s.name in m.spectra:
            return warn(self, f"The name '{s.name}' is already used")
        if s.kind != "table" and any("Z" in c.spectra and c.spectra["Z"][0] == old for c in m.spectrum_cases.values()):
            return warn(self, f"'{old}' is used for direction Z; the spectrum of the code is a horizontal one")
        with self.doc.edit("Response spectrum"):
            if old and old != s.name:
                self.doc.rename_spectrum(old, s.name)
            m.add_spectrum(s)
        self.refresh(s.name)

    def add(self):
        k = len(self.doc.model.spectra) + 1
        while f"SPEC{k}" in self.doc.model.spectra:
            k += 1
        self._edit(Spectrum(f"SPEC{k}"))

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.spectra[n], n)

    def copy(self):
        n = self.current()
        if n:
            s = copy.deepcopy(self.doc.model.spectra[n])
            s.name = n + "_copy"
            self._edit(s)

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.spectrum_users(n):
            return warn(self, f"'{n}' is used in: {', '.join(self.doc.spectrum_users(n))}")
        with self.doc.edit("Delete response spectrum"):
            del self.doc.model.spectra[n]
        self.refresh()


class SpectrumCaseDialog(QDialog):
    NONE = "none"

    def __init__(self, doc: Document, case: SpectrumCase, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.setWindowTitle("Response Spectrum Case")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.name = QLineEdit(case.name)
        fl.addRow("Name", self.name)
        grid = QGridLayout()
        for c, text in enumerate(("Direction", "Spectrum", "Factor")):
            grid.addWidget(QLabel(text), 0, c)
        self.rows = {}
        for r, d in enumerate(SPECTRUM_DIRECTIONS, start=1):
            box, factor = QComboBox(), SciEdit(case.spectra.get(d, ("", 1.0))[1])
            box.addItems([self.NONE, *(n for n, s in doc.model.spectra.items() if d != "Z" or s.kind == "table")])
            box.setCurrentText(case.spectra.get(d, (self.NONE,))[0])
            for c, w in enumerate((QLabel(d), box, factor)):
                grid.addWidget(w, r, c)
            self.rows[d] = (box, factor)
        lay.addLayout(grid)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.modal = QComboBox()
        self.modal.addItems(MODAL_RULES)
        self.modal.setCurrentText(case.modal)
        fl.addRow("Combination of the modes", self.modal)
        self.damping = SciEdit(case.damping)
        fl.addRow("Damping ratio (for CQC)", self.damping)
        self.directional = QComboBox()
        for k in DIRECTIONAL_RULES:
            self.directional.addItem(DIRECTIONAL_LABELS[k], k)
        self.directional.setCurrentIndex(self.directional.findData(case.directional))
        fl.addRow("Combination of the directions", self.directional)
        self.eccentricity = SciEdit(case.eccentricity)
        fl.addRow("Accidental eccentricity / floor dimension", self.eccentricity)
        self.qd = QLineEdit("" if case.qd is None else f"{case.qd:g}")
        self.qd.setPlaceholderText("q of the spectrum")
        fl.addRow("Storey drift: displacement factor qd (4.3.4)", self.qd)
        self.nu = SciEdit(case.nu)
        fl.addRow("Storey drift: reduction factor nu (4.4.3.2)", self.nu)
        self.nonstructural = QComboBox()
        for k in NONSTRUCTURAL:
            self.nonstructural.addItem(NONSTRUCTURAL_LABELS[k], k)
        self.nonstructural.setCurrentIndex(self.nonstructural.findData(case.nonstructural))
        fl.addRow("Storey drift: non-structural elements", self.nonstructural)
        lay.addWidget(hint_label(
            "Results are the largest and smallest values (+E and -E). The eccentricity (0.05 in TCVN 9386-1:2025 and EN 1998-1 4.3.2 and in ASCE 7-16 12.8.4.2) needs rigid "
            "floors; 0 leaves the accidental torsion out. The storey drifts are in Display > Data Tables: nu is 0.5 for the consequence "
            "classes C1 and C2, 0.4 for C3; a spectrum given as a table needs qd. The damping does not change the spectrum. The member checks do not "
            "cover combinations with these cases: they report them as not supported."))
        lay.addWidget(buttons(self))

    def case(self) -> dict:
        """Arguments of ``Model.add_spectrum_case``. ValueError if a number is missing."""
        name = self.name.text().strip()
        if not name:
            raise ValueError("The name cannot be empty")
        spectra = {d: (box.currentText(), f.value()) for d, (box, f) in self.rows.items() if box.currentText() != self.NONE}
        text = self.qd.text().strip()
        try:
            qd = float(text) if text else None
        except ValueError:
            raise ValueError(f"qd: '{text}' is not a number") from None
        return dict(name=name, spectra=spectra, modal=self.modal.currentText(), damping=self.damping.value(),
                    directional=self.directional.currentData(), eccentricity=self.eccentricity.value(),
                    qd=qd, nu=self.nu.value(), nonstructural=self.nonstructural.currentData())

    def accept(self):
        try:
            SpectrumCase(**self.case()).check()
        except ValueError as exc:
            return warn(self, str(exc))
        super().accept()


class SpectrumCasesDialog(DefineListDialog):
    title = "Define Response Spectrum Cases"

    def names(self) -> List[str]:
        return list(self.doc.model.spectrum_cases)

    def describe(self, name) -> str:
        c = self.doc.model.spectrum_cases.get(name)
        if c is None:
            return ""
        return "\n".join([*(f"{d}: {f:g} x {s}" for d, (s, f) in c.spectra.items()), f"Modes: {c.modal}",
                          f"Directions: {DIRECTIONAL_LABELS[c.directional]}", f"Eccentricity: {c.eccentricity:g}"])

    def _edit(self, case: SpectrumCase, old: Optional[str] = None) -> None:
        if not self.doc.model.spectra:
            return warn(self, "Define a response spectrum first (Define > Response Spectra)")
        d = SpectrumCaseDialog(self.doc, case, self)
        if d.exec() == QDialog.Accepted:
            self.store(d.case(), old)

    def store(self, args: dict, old: Optional[str] = None) -> None:
        m, name = self.doc.model, args["name"]
        if name != old and any(name in t for t in (m.load_cases, m.combinations, m.spectrum_cases)):
            return warn(self, f"The name '{name}' is already used")
        try:
            with self.doc.edit("Response spectrum case"):
                if old and old != name:
                    self.doc.rename_case(old, name)
                m.add_spectrum_case(**args)
        except (ValueError, KeyError) as exc:
            return warn(self, str(exc.args[0]))
        self.refresh(name)

    def add(self):
        spectra, k = list(self.doc.model.spectra), len(self.doc.model.spectrum_cases) + 1
        while f"EQ{k}" in self.doc.model.spectrum_cases:
            k += 1
        self._edit(SpectrumCase(f"EQ{k}", {d: (spectra[0], 1.0) for d in "XY"} if spectra else {},
                                eccentricity=0.05 if self.doc.model.diaphragms else 0.0))

    def modify(self):
        n = self.current()
        if n:
            self._edit(self.doc.model.spectrum_cases[n], n)

    def copy(self):
        n = self.current()
        if n:
            c = copy.deepcopy(self.doc.model.spectrum_cases[n])
            c.name = n + "_copy"
            self._edit(c)

    def delete(self):
        n = self.current()
        if not n:
            return
        if self.doc.case_users(n):
            return warn(self, f"'{n}' is used in: {', '.join(self.doc.case_users(n))}")
        with self.doc.edit("Delete response spectrum case"):
            del self.doc.model.spectrum_cases[n]
        self.refresh()
