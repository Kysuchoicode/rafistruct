"""Dialogs Options > Preferences and Dimensions/Tolerances, and the colours of the program."""
from __future__ import annotations

from dataclasses import replace

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QLabel, QSpinBox, QVBoxLayout

from .dialogs import OptionalEdit, SciEdit, buttons, hint_label, warn
from .icons import set_dark
from .preferences import _LIMITS, THEMES, Preferences, length_factor


_LIGHT = []     # the palette the program started with


def apply_theme(app, dark: bool) -> None:
    set_dark(dark)
    if not _LIGHT:
        _LIGHT.append(QPalette(app.palette()))
    if not dark:
        return app.setPalette(_LIGHT[0])
    p = QPalette()
    text, off = QColor("#E4E8EC"), QColor("#7C8790")
    for role, c in ((QPalette.Window, "#2B3138"), (QPalette.Base, "#20252B"), (QPalette.AlternateBase, "#262C33"),
                    (QPalette.Button, "#353C45"), (QPalette.ToolTipBase, "#353C45"), (QPalette.Highlight, "#3A7BC8"),
                    (QPalette.Link, "#7FB2E5"), (QPalette.Mid, "#1A1E23"), (QPalette.Dark, "#15181C"),
                    (QPalette.Light, "#4A535E")):
        p.setColor(role, QColor(c))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.ToolTipText, QPalette.HighlightedText):
        p.setColor(role, text)
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, off)
    p.setColor(QPalette.PlaceholderText, off)
    app.setPalette(p)


class PreferencesDialog(QDialog):
    def __init__(self, prefs: Preferences, parent=None):
        super().__init__(parent)
        self.before = prefs
        self.setWindowTitle("Preferences")
        lay = QVBoxLayout(self)
        fl = QFormLayout()
        lay.addLayout(fl)
        self.theme = QComboBox()
        for t in THEMES:
            self.theme.addItem(t.capitalize(), t)
        fl.addRow("Theme", self.theme)
        self.numbers = {}
        for key, label, unit in (("font_percent", "Text size in the views", " %"),
                                 ("symbol_percent", "Symbol size in the views", " %")):
            w = self.numbers[key] = QSpinBox(minimum=_LIMITS[key][0], maximum=_LIMITS[key][1], suffix=unit, singleStep=10)
            fl.addRow(label, w)
        self.tension = QCheckBox("Draw moment diagrams on the tension side")
        fl.addRow(self.tension)
        lay.addWidget(hint_label("Distances of the mouse, line thickness, limits of the text size and the merge tolerance: Options > "
                                 "Dimensions/Tolerances. Background and other colors: Options > Set Display Colors."))
        box = buttons(self)
        reset = box.addButton("Defaults", QDialogButtonBox.ResetRole)
        reset.clicked.connect(lambda: self._show(Preferences()))
        lay.addWidget(box)
        self._show(prefs)

    def _show(self, p: Preferences) -> None:
        self.theme.setCurrentIndex(THEMES.index(p.theme))
        for k, w in self.numbers.items():
            w.setValue(getattr(p, k))
        self.tension.setChecked(p.tension_side)

    def preferences(self) -> Preferences:
        return replace(self.before, theme=self.theme.currentData(), tension_side=self.tension.isChecked(),
                       **{k: w.value() for k, w in self.numbers.items()}).check()


class DimensionsDialog(QDialog):
    """Options > Dimensions/Tolerances. Lengths are shown in the unit of the model and kept in metres."""

    LENGTHS = (("cutting_plane", "2D View Cutting Planes +/-"), ("fine_grid", "Fine Grid Spacing"), ("nudge", "Nudge Value"))
    NUMBERS = ((("pick_radius", "Screen Selection Tolerance", "pixels"), ("snap_radius", "Screen Snap To Tolerance", "pixels")),
               (("screen_line", "Screen Line Thickness", "pixels"), ("print_line", "Printer Line Thickness", "pixels")),
               (("max_font", "Maximum Graphic Font Size", "points"), ("min_font", "Minimum Graphic Font Size", "points")),
               (("zoom_percent", "Auto Zoom Step", "percent"), ("shrink_percent", "Shrink Factor", "percent")),
               (("text_width", "Max Line Length in Text File", "characters"),))

    def __init__(self, prefs: Preferences, tolerance, length_unit: str, automatic: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Dimensions/Tolerances")
        self.before, self.factor = prefs, length_factor(length_unit)
        lay = QVBoxLayout(self)
        grid = QGridLayout()
        lay.addLayout(grid)

        def row(label: str, field, unit: str) -> None:
            r = grid.rowCount()
            for c, w in enumerate((QLabel(label), field, QLabel(unit))):
                grid.addWidget(w, r, c)

        def gap() -> None:
            grid.setRowMinimumHeight(grid.rowCount(), 8)

        self.tolerance = OptionalEdit(tolerance, f"automatic: {automatic:.3g}")
        row("Auto Merge Tolerance", self.tolerance, length_unit)
        self.lengths, self.numbers = {}, {}
        for key, label in self.LENGTHS:
            self.lengths[key] = SciEdit()
            row(label, self.lengths[key], length_unit)
        for block in self.NUMBERS:
            gap()
            for key, label, unit in block:
                self.numbers[key] = QSpinBox(minimum=_LIMITS[key][0], maximum=_LIMITS[key][1])
                row(label, self.numbers[key], unit)
        lay.addWidget(hint_label("The merge tolerance is saved in the model: points closer than it are the same node. "
                                 "Everything else is kept for all models."))
        box = buttons(self)
        reset = box.addButton("Reset to Defaults", QDialogButtonBox.ResetRole)
        reset.clicked.connect(self._reset)
        lay.addWidget(box)
        self._show(prefs)

    def _show(self, p: Preferences) -> None:
        for k, w in self.lengths.items():
            w.setValue(getattr(p, k) * self.factor)
        for k, w in self.numbers.items():
            w.setValue(getattr(p, k))

    def _reset(self) -> None:
        self._show(Preferences())
        self.tolerance.clear()

    def preferences(self) -> Preferences:
        lengths = {}
        for (k, label), w in zip(self.LENGTHS, self.lengths.values()):
            v = w.value()
            old = getattr(self.before, k)
            lo, hi = (x * self.factor for x in _LIMITS[k])
            if not lo <= v <= hi:
                raise ValueError(f"{label} must be from {lo:g} to {hi:g}")
            lengths[k] = old if v == old * self.factor else v / self.factor
        return replace(self.before, **lengths, **{k: w.value() for k, w in self.numbers.items()}).check()

    def accept(self) -> None:
        try:
            self.tolerance.value()
            self.preferences()
        except ValueError as exc:
            return warn(self, f"{exc}.")
        super().accept()
