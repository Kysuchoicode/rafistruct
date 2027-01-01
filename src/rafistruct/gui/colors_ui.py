"""Dialogs Options > Set Display Colors and Set Output Colors."""
from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                               QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QRadioButton, QVBoxLayout)

from . import colors as CO
from .dialogs import buttons, hint_label, warn
from .preferences import Preferences

SWATCH = QSize(72, 18)


def swatch(entry: CO.Entry, color: str, edge: str = "#506070") -> QPixmap:
    """The colour as the views use it: a point, a line, a filled field or a text. An automatic colour is shown in words."""
    pix = QPixmap(SWATCH * 2)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.white)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    c, box = QColor(color or "#506070"), QRectF(0, 0, SWATCH.width(), SWATCH.height())
    if not color:
        font = p.font()
        font.setPixelSize(10)
        p.setFont(font)
        p.setPen(c)
        p.drawText(box, Qt.AlignCenter, CO.AUTOMATIC[entry.key])
    elif entry.shape == "text":
        p.setPen(c)
        p.drawText(box, Qt.AlignCenter, "xyz")
    elif entry.shape == "dot":
        p.setBrush(c)
        p.setPen(QPen(QColor("#303030"), 0.8))
        p.drawEllipse(QPointF(box.center()), 6, 6)
    elif entry.shape == "line":
        p.setPen(QPen(c, 2.5))
        p.drawLine(QPointF(4, 9), QPointF(SWATCH.width() - 4, 9))
    else:
        p.setBrush(c)
        p.setPen(QPen(QColor(edge), 1.2))
        p.drawRect(box.adjusted(1, 1, -1, -1))
    p.end()
    return pix


class ColorsDialog(QDialog):
    """What both dialogs share: a colour set for each device, of which one is shown."""

    KEYS: frozenset = frozenset()

    def __init__(self, prefs: Preferences, parent=None):
        super().__init__(parent)
        self.before = prefs
        self.sets = {d: prefs.color_set(d) for d, _ in CO.DEVICES}
        self.device = CO.SCREEN
        self.swatches, self.fractions = {}, {}          # key -> (entry, button)
        self.lay = QVBoxLayout(self)
        self.columns = QHBoxLayout()
        self.lay.addLayout(self.columns)

    @property
    def colors(self) -> CO.ColorSet:
        return self.sets[self.device]

    # parts
    def _color_button(self, entry: CO.Entry, slot=None) -> QPushButton:
        b = QPushButton()
        b.setIconSize(SWATCH)
        b.setToolTip(entry.label)
        b.clicked.connect(slot or (lambda: self.pick(entry)))
        self.swatches[entry.key] = (entry, b)
        return b

    def _color_rows(self, title: str, entries) -> QGroupBox:
        box, grid = QGroupBox(title), QGridLayout()
        box.setLayout(grid)
        for r, e in enumerate(entries):
            grid.addWidget(QLabel(e.label), r, 0)
            grid.addWidget(self._color_button(e), r, 1)
        grid.setRowStretch(len(entries), 1)
        return box

    def _fraction(self, key: str) -> QDoubleSpinBox:
        w = self.fractions[key] = QDoubleSpinBox(minimum=0.0, maximum=1.0, singleStep=0.1, decimals=2)
        w.valueChanged.connect(lambda v: self.colors.set(key, round(v, 2)))
        return w

    def _device_box(self) -> QGroupBox:
        box, col = QGroupBox("Device Type"), QVBoxLayout()
        box.setLayout(col)
        self.devices = QButtonGroup(self)
        for k, (device, label) in enumerate(CO.DEVICES):
            b = QRadioButton(label)
            b.setChecked(device == self.device)
            self.devices.addButton(b, k)
            col.addWidget(b)
        self.devices.idClicked.connect(lambda k: self.show_device(CO.DEVICES[k][0]))
        self.in_color = QCheckBox("Use Color Printer")
        self.in_color.setChecked(self.before.print_in_color)
        col.addWidget(self.in_color)
        return box

    def _finish(self, reset_text: str, hint: str) -> None:
        self.lay.addWidget(hint_label(hint))
        box = buttons(self)
        box.addButton(reset_text, QDialogButtonBox.ResetRole).clicked.connect(self.reset)
        self.lay.addWidget(box)
        self.refresh()

    # actions
    def _ask(self, color: str, title: str):
        c = QColorDialog.getColor(QColor(color or "#FFFFFF"), self, title)
        return c.name().upper() if c.isValid() else None

    def pick(self, entry: CO.Entry) -> None:
        color = self._ask(self.colors[entry.key], entry.label or "Color")
        if color:
            self.colors.set(entry.key, color)
            self.refresh()

    def show_device(self, device: str) -> None:
        self.device = device
        self.refresh()

    def reset(self) -> None:
        """Every device, but only the colours of this dialog."""
        for s in self.sets.values():
            s.reset(self.KEYS)
        self.refresh()

    def refresh(self) -> None:
        for key, (entry, b) in self.swatches.items():
            b.setIcon(QIcon(swatch(entry, self.colors[key])))
        for key, w in self.fractions.items():
            w.blockSignals(True)
            w.setValue(self.colors[key])
            w.blockSignals(False)

    def preferences(self) -> Preferences:
        p = replace(self.before, print_in_color=self.in_color.isChecked())
        for s in self.sets.values():
            p = p.with_color_set(s)
        return p.check()

    def accept(self) -> None:
        try:
            self.preferences()
        except ValueError as exc:
            return warn(self, f"{exc}.")
        super().accept()


class DisplayColorsDialog(ColorsDialog):
    KEYS = CO.DISPLAY_KEYS

    def __init__(self, prefs: Preferences, by_objects: bool, parent=None):
        super().__init__(prefs, parent)
        self.setWindowTitle("Set Display Colors")
        half = 8
        self.columns.addWidget(self._color_rows("Objects", CO.DISPLAY[:half]))
        self.columns.addWidget(self._color_rows("Views, Areas", CO.DISPLAY[half:]))
        right = QVBoxLayout()
        self.columns.addLayout(right)
        dark = QGroupBox("Darkness")
        QFormLayout(dark).addRow("Value", self._fraction("darkness"))
        right.addWidget(dark)
        clear = QGroupBox("Transparency")
        form = QFormLayout(clear)
        for what in ("Line", "Area", "Selection"):
            form.addRow(what, self._fraction(f"{what.lower()}_transparency"))
        right.addWidget(clear)
        right.addWidget(self._device_box())
        quick = QGroupBox("Quick Color Scheme")
        self.scheme = QComboBox()
        self.scheme.addItems(["Select scheme", *CO.SCHEMES])
        self.scheme.activated.connect(self._use_scheme)
        QVBoxLayout(quick).addWidget(self.scheme)
        right.addWidget(quick)
        right.addStretch(1)
        self.by_objects = QCheckBox("Color frames and areas by these colors, not by their sections, materials or groups")
        self.by_objects.setChecked(by_objects)
        self.lay.addWidget(self.by_objects)
        self._finish("Reset All Display Defaults", "View > Set Display Options > View by Colors of chooses the same for one window. "
                                                   "Printers always have a white background.")

    def pick(self, entry: CO.Entry) -> None:
        before = self.colors[entry.key]
        super().pick(entry)
        if entry.key in ("frames", "areas") and self.colors[entry.key] != before:
            self.by_objects.setChecked(True)            # else the new colour would not be seen

    def _use_scheme(self, k: int) -> None:
        if k:
            name = self.scheme.itemText(k)
            self.colors.use_scheme(name)
            self.by_objects.setChecked(name != "RafiStruct")
            self.refresh()
            self.scheme.setCurrentIndex(0)

    def refresh(self) -> None:
        super().refresh()
        self.swatches["background"][1].setEnabled(self.device == CO.SCREEN)


class OutputColorsDialog(ColorsDialog):
    KEYS = CO.OUTPUT_KEYS

    def __init__(self, prefs: Preferences, parent=None):
        super().__init__(prefs, parent)
        self.setWindowTitle("Set Output Colors")
        contours, grid = QGroupBox("Contours"), QGridLayout()
        contours.setLayout(grid)
        grid.setVerticalSpacing(0)
        self.steps = {}
        for c, (key, title) in enumerate((("contours", "Frames, Displacements"), ("shell_contours", "Shells")), 1):
            grid.addWidget(QLabel(title), 0, c)
            self.steps[key] = []
            for k in range(CO.CONTOUR_COLORS):
                b = QPushButton()
                b.setIconSize(SWATCH)
                b.clicked.connect(lambda _=False, key=key, k=k: self.pick_step(key, k))
                self.steps[key].append(b)
                grid.addWidget(b, 1 + k, c)
        grid.addWidget(QLabel("Minimum"), 1, 0)
        grid.addWidget(QLabel("Maximum"), CO.CONTOUR_COLORS, 0)
        self.columns.addWidget(contours)

        middle = QVBoxLayout()
        self.columns.addLayout(middle)
        ratios, grid = QGroupBox("Interaction Ratios"), QGridLayout()
        ratios.setLayout(grid)
        grid.addWidget(QLabel("Colors"), 0, 0)
        grid.addWidget(QLabel("Values up to"), 0, 1)
        self.limits = []
        for r, e in enumerate(CO.RATIOS, 1):
            grid.addWidget(self._color_button(e), r, 0)
            if r <= len(CO.LIMITS):
                w = QDoubleSpinBox(minimum=0.01, maximum=0.99, singleStep=0.05, decimals=2)
                w.valueChanged.connect(self._limits_changed)
                self.limits.append(w)
            else:
                w = QLabel("1.00" if r == 4 else "above 1.00: fails")
            grid.addWidget(w, r, 1)
        middle.addWidget(ratios)
        middle.addWidget(self._color_rows("Design Status", CO.STATUS))
        middle.addStretch(1)

        right = QVBoxLayout()
        self.columns.addLayout(right)
        fill = self._color_rows("Diagram Fill", CO.DIAGRAM)
        fill.layout().addWidget(QLabel("Transparency"), 2, 0)
        fill.layout().addWidget(self._fraction("diagram_transparency"), 2, 1)
        right.addWidget(fill)
        right.addWidget(self._device_box())
        right.addStretch(1)
        self._finish("Reset All Output Defaults", "A continuous contour runs through these colors. The colors of members that are not "
                                                  "checked, not supported or fail must differ from those of members that pass.")

    def pick_step(self, key: str, k: int) -> None:
        values = list(self.colors[key])
        color = self._ask(values[k], "Contour")
        if color:
            values[k] = color
            self.colors.set(key, values)
            self.refresh()

    def _limits_changed(self) -> None:
        self.colors.set("ratio_limits", [round(w.value(), 2) for w in self.limits])

    def refresh(self) -> None:
        super().refresh()
        for key, row in self.steps.items():
            for color, b in zip(self.colors[key], row):
                b.setIcon(QIcon(swatch(CO.Entry(key, "", "fill", ""), color, color)))
        for w, v in zip(self.limits, self.colors["ratio_limits"]):
            w.blockSignals(True)
            w.setValue(v)
            w.blockSignals(False)
