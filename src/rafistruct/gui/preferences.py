"""Options > Preferences, Dimensions/Tolerances and Set Colors: how the program looks and how close the mouse must be (Qt-free).
They belong to the user and are not saved in the model."""
from __future__ import annotations

import colorsys
import json
import re
from dataclasses import asdict, dataclass, field, fields, replace
from typing import Dict

from . import colors as CO
from ..design.units import LENGTH_TO_MM

THEMES = ("light", "dark")
_LIMITS = {"font_percent": (50, 300), "symbol_percent": (20, 500), "pick_radius": (2, 40), "snap_radius": (3, 60),
           "cutting_plane": (0.0, 100.0), "fine_grid": (0.001, 100.0), "nudge": (0.001, 100.0), "screen_line": (1, 20),
           "print_line": (1, 20), "max_font": (4, 100), "min_font": (4, 100), "zoom_percent": (1, 200), "shrink_percent": (10, 100),
           "text_width": (80, 1000)}
FRAME_LINE = 3      # pixels: a frame of the model with the default thickness; every other line follows it in proportion


def length_factor(unit: str) -> float:
    """Metres -> the length unit of a model."""
    return 1000.0 / LENGTH_TO_MM[unit]


def _rgb(color: str) -> tuple:
    return tuple(int(color[k:k + 2], 16) / 255.0 for k in (1, 3, 5))


def is_dark(color: str) -> bool:
    r, g, b = _rgb(color)
    return 0.299 * r + 0.587 * g + 0.114 * b < 0.5


def readable(color: str, background: str) -> str:
    """The colour, made light if the background is dark: dark blue becomes light blue. Names of colours (such as
    "red") are kept, except black."""
    color = "#000000" if color == "black" else color
    if not is_dark(background) or not re.fullmatch("#[0-9A-Fa-f]{6}", color):
        return color
    h, l, s = colorsys.rgb_to_hls(*_rgb(color))
    return "#" + "".join(f"{round(255 * v):02x}" for v in colorsys.hls_to_rgb(h, max(l, 0.95 - 0.7 * l), s))


@dataclass
class Preferences:
    theme: str = "light"
    background: str = ""            # of the view windows, "#rrggbb"; "" = of the theme
    font_percent: int = 100         # text in the view windows
    symbol_percent: int = 100       # supports, loads, springs, releases ...
    tension_side: bool = True       # moment diagrams on the side of the member that is in tension
    pick_radius: int = 6            # pixels: a click selects a line that is not farther away
    snap_radius: int = 14           # pixels: drawing catches a point that is not farther away
    # Dimensions/Tolerances; lengths in metres, because they serve models of every unit
    cutting_plane: float = 0.0      # plans and elevations show what lies this far from their plane
    fine_grid: float = 0.25         # Draw > Snap to > Fine Grid
    nudge: float = 0.25             # Edit > Nudge
    screen_line: int = FRAME_LINE
    print_line: int = FRAME_LINE
    max_font: int = 36              # text in the view windows, after font_percent
    min_font: int = 4
    zoom_percent: int = 25          # one step of Zoom In
    shrink_percent: int = 76        # what Shrink Objects leaves of an object
    text_width: int = 240           # characters in a line of a SAP2000 text file
    colors: Dict[str, dict] = field(default_factory=dict)       # what differs from the defaults, see colors.py
    print_in_color: bool = True

    def check(self) -> "Preferences":
        if self.theme not in THEMES:
            raise ValueError(f"Preferences: theme '{self.theme}' is not one of {THEMES}")
        if self.background and not re.fullmatch("#[0-9A-Fa-f]{6}", self.background):
            raise ValueError(f"Preferences: background '{self.background}' is not a colour #rrggbb")
        for k, (lo, hi) in _LIMITS.items():
            if not lo <= getattr(self, k) <= hi:
                raise ValueError(f"Preferences: {k} must be from {lo} to {hi}")
        if self.min_font > self.max_font:
            raise ValueError("Preferences: the minimum font size must not be greater than the maximum")
        CO.check(self.colors)
        return self

    @property
    def dark(self) -> bool:
        return self.theme == "dark"

    def view_background(self) -> tuple:
        """(bottom, top) colours of the view windows."""
        if self.background:
            return self.background, self.background
        return ("#1B2026", "#2C343E") if self.dark else ("#FFFFFF", "#E3EAF2")

    def color_set(self, device: str = CO.SCREEN) -> CO.ColorSet:
        """The colours of a device. The background of the screen has a field of its own."""
        changes = dict(self.colors.get(device, {}))
        if device == CO.SCREEN and self.background:
            changes["background"] = self.background
        return CO.ColorSet(device, changes)

    def with_color_set(self, s: CO.ColorSet) -> "Preferences":
        changes = dict(s.changes)
        p = self if s.device != CO.SCREEN else replace(self, background=changes.pop("background", ""))
        kept = {d: c for d, c in self.colors.items() if d != s.device}
        return replace(p, colors={**kept, **({s.device: changes} if changes else {})})

    def for_printer(self) -> "Preferences":
        """What a view on paper is drawn with: white background, colours and line thickness of the printer."""
        device = CO.COLOR if self.print_in_color else CO.GRAY
        s = self.color_set(device)
        changes = {k: s[k] for k in (CO.DISPLAY_KEYS | CO.OUTPUT_KEYS if device == CO.GRAY else s.changes) if k != "background"}
        return replace(self, theme="light", background="#FFFFFF", screen_line=self.print_line, colors={CO.SCREEN: changes})

    def font(self, size: float) -> int:
        """Size of a text in the views."""
        return max(self.min_font, min(self.max_font, round(size * self.font_percent / 100.0)))

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @staticmethod
    def from_json(text) -> "Preferences":
        """Preferences of another version, or unreadable ones, give defaults for what cannot be used."""
        try:
            d = json.loads(text)
            names = {f.name for f in fields(Preferences)}
            d = {k: v for k, v in d.items() if k in names}
            return Preferences(**{**d, "colors": CO.known(d.get("colors", {}))}).check()
        except (TypeError, ValueError, AttributeError):
            return Preferences()


def diagram_sign(component: str, tension_side: bool = True) -> float:
    """Factor of a value along the local axis (2 for V2 and M3, 3 for V3 and M2) in a diagram. A positive moment
    compresses the +2 (+3) face, so its tension side is the negative direction."""
    return -1.0 if component in ("M2", "M3") and tension_side else 1.0
