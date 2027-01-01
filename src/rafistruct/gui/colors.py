"""Options > Set Display Colors and Set Output Colors (Qt-free). Each device, the screen and the two kinds of printer, has a set of its
own. Only what differs from the default is kept, in ``Preferences.colors``: {device: {key: value}}."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Dict, List, NamedTuple, Tuple

SCREEN, GRAY, COLOR = "screen", "gray", "color"
DEVICES = ((SCREEN, "Screen"), (GRAY, "Gray-scale Printer"), (COLOR, "Color Printer"))


class Entry(NamedTuple):
    key: str
    label: str
    shape: str          # how the dialog shows it: dot, line, fill or text
    color: str          # default; "" = see AUTOMATIC


AUTOMATIC = {"text": "each its own", "background": "of the theme"}
DISPLAY = (Entry("points", "Points", "dot", "#33414F"), Entry("frames", "Frames", "line", "#2F5D8A"),
           Entry("frame_edges", "Frame Edges", "line", "#30363C"), Entry("loads", "Loads", "line", "#D35400"),
           Entry("links", "Links", "line", "#7D3C98"), Entry("springs", "Springs", "dot", "#8E44AD"),
           Entry("restraints", "Restraints", "dot", "#2E9E4F"), Entry("releases", "Releases", "dot", "#17A2B8"),
           Entry("axes", "Axes", "line", "#000000"), Entry("text", "Text", "text", ""),
           Entry("shadow", "Shadow Lines", "line", "#B0B8C0"), Entry("guides", "Guide Lines", "line", "#9AA8B8"),
           Entry("selection", "Highlight", "line", "#FFB000"), Entry("areas", "Area Fill", "fill", "#9EC5E8"),
           Entry("area_edges", "Area Edge", "line", "#7A8896"), Entry("background", "Background", "fill", ""))
RATIOS = (Entry("ratio_1", "", "fill", "#2B6CB0"), Entry("ratio_2", "", "fill", "#2E9E4F"),
          Entry("ratio_3", "", "fill", "#E6C200"), Entry("ratio_4", "", "fill", "#F07818"),
          Entry("ratio_5", "", "fill", "#C81E1E"))
STATUS = (Entry("not_checked", "Not Checked", "fill", "#C9CED3"), Entry("not_supported", "Not Supported (N/S)", "fill", "#555B61"),
          Entry("needs_steel", "Needs Reinforcement", "fill", "#7B4FA6"))
DIAGRAM = (Entry("positive", "Positive", "fill", "#3A7BC8"), Entry("negative", "Negative", "fill", "#D9534F"))
OUTPUT = (*RATIOS, *STATUS, *DIAGRAM)
_ENTRIES = {e.key: e for e in (*DISPLAY, *OUTPUT)}

FRACTIONS = {"darkness": 0.0, "line_transparency": 0.0, "area_transparency": 0.25, "selection_transparency": 0.55,
             "diagram_transparency": 0.45}
LIMITS = (0.5, 0.7, 0.9)            # of the ratios; the last one is always 1: above it the member fails
CONTOURS = {"contours": "turbo", "shell_contours": "RdYlBu_r"}      # key -> colour map of the default
# steps of gray that can be told apart; the grays of the colours above cannot
GRAYS = {"ratio_1": "#E2E2E2", "ratio_2": "#C2C2C2", "ratio_3": "#9C9C9C", "ratio_4": "#747474", "ratio_5": "#000000",
         "not_checked": "#F2F2F2", "not_supported": "#525252", "needs_steel": "#383838", "positive": "#C8C8C8", "negative": "#707070"}
CONTOUR_COLORS = 14                 # result_display.BANDS

DISPLAY_KEYS = frozenset(e.key for e in DISPLAY) | set(FRACTIONS) - {"diagram_transparency"}
OUTPUT_KEYS = frozenset(e.key for e in OUTPUT) | {"diagram_transparency", "ratio_limits", *CONTOURS}

# quick schemes: what they change of the default
SCHEMES: Dict[str, Dict[str, object]] = {
    "RafiStruct": {},
    "Blue and Red": {"points": "#0000FF", "frames": "#0000FF", "frame_edges": "#000000", "loads": "#0000FF", "links": "#00FF00",
                "springs": "#00FF00", "restraints": "#00FF00", "releases": "#00FF00", "axes": "#00FFFF", "text": "#000000",
                "shadow": "#808080", "guides": "#808080", "selection": "#FF0000", "areas": "#FF0000", "area_edges": "#800000",
                "background": "#FFFFFF", "line_transparency": 0.0, "area_transparency": 0.5, "selection_transparency": 0.5},
    "Black and White": {**{e.key: "#000000" for e in DISPLAY}, "shadow": "#A0A0A0", "guides": "#C0C0C0", "selection": "#707070",
                        "areas": "#F4F4F4", "background": "#FFFFFF"}}


def is_color(value) -> bool:
    return isinstance(value, str) and re.fullmatch("#[0-9A-Fa-f]{6}", value) is not None


def gray(color: str) -> str:
    """The gray of the same brightness (the weights of ITU-R BT.601, as in pictures of Qt)."""
    r, g, b = (int(color[k:k + 2], 16) for k in (1, 3, 5))
    return "#" + 3 * f"{round(0.299 * r + 0.587 * g + 0.114 * b):02X}"


def darker(color: str, share: float) -> str:
    """The colour moved towards black: 0 = unchanged, 1 = black."""
    return color if share == 0.0 else "#" + "".join(f"{round(int(color[k:k + 2], 16) * (1.0 - share)):02X}" for k in (1, 3, 5))


@lru_cache(maxsize=None)
def _contour_default(device: str, key: str) -> Tuple[str, ...]:
    if device == GRAY:              # from light to dark; the maps would give the same gray twice
        return tuple("#" + 3 * f"{round(235 - 215 * k / (CONTOUR_COLORS - 1)):02X}" for k in range(CONTOUR_COLORS))
    from matplotlib import colormaps, colors
    return tuple(colors.to_hex(colormaps[CONTOURS[key]](k / (CONTOUR_COLORS - 1))).upper() for k in range(CONTOUR_COLORS))


def default(device: str, key: str):
    if key in FRACTIONS:
        return FRACTIONS[key]
    if key == "ratio_limits":
        return list(LIMITS)
    if key in CONTOURS:
        return list(_contour_default(device, key))
    color = _ENTRIES[key].color
    if key == "background" and device != SCREEN:
        return "#FFFFFF"
    return GRAYS.get(key) or (gray(color) if color else "") if device == GRAY else color


class ColorSet:
    """The colours of one device: the defaults and what the user has changed."""

    def __init__(self, device: str = SCREEN, changes: Dict[str, object] = {}):
        self.device, self.changes = device, dict(changes)

    def __getitem__(self, key: str):
        return self.changes.get(key, default(self.device, key))

    def set(self, key: str, value) -> None:
        self.changes[key] = value
        if value == default(self.device, key):
            del self.changes[key]

    def reset(self, keys) -> None:
        self.changes = {k: v for k, v in self.changes.items() if k not in keys}

    def use_scheme(self, name: str) -> None:
        """A quick scheme replaces every display colour and leaves the output colours."""
        self.reset(DISPLAY_KEYS)
        for k, v in SCHEMES[name].items():
            if k != "background" or self.device == SCREEN:
                self.set(k, gray(v) if self.device == GRAY and is_color(v) else v)

    def color_map(self, key: str) -> Tuple[str, List[str]]:
        """(name of a colour map or "", colours) of a contour. The name only while the user has changed nothing."""
        return (CONTOURS[key] if self.device != GRAY and key not in self.changes else ""), self[key]


def known(changes) -> Dict[str, Dict[str, object]]:
    """Without the devices and keys of a newer version."""
    names = {d for d, _ in DEVICES}
    return {d: {k: v for k, v in c.items() if k in DISPLAY_KEYS | OUTPUT_KEYS} for d, c in changes.items() if d in names}


def check(changes: Dict[str, Dict[str, object]]) -> None:
    for device, names in DEVICES:
        c = changes.get(device, {})
        for key, v in c.items():
            if key in FRACTIONS:
                ok = isinstance(v, (int, float)) and 0.0 <= v <= 1.0
            elif key == "ratio_limits":
                ok = len(v) == 3 and 0.0 < v[0] < v[1] < v[2] < 1.0
                if not ok:
                    raise ValueError(f"{names}: the limits of the ratios must rise and lie between 0 and 1")
            elif key in CONTOURS:
                ok = len(v) == CONTOUR_COLORS and all(map(is_color, v))
            else:
                ok = is_color(v) or (v == "" and key in AUTOMATIC)
            if not ok:
                raise ValueError(f"{names}: {v!r} cannot be used for {key.replace('_', ' ')}")
        s = ColorSet(device, c)
        # a member that is not checked, not supported or fails must not look like one that passes
        passing = {s[e.key].upper() for e in RATIOS[:-1]}
        for e in (*STATUS, RATIOS[-1]):
            if s[e.key].upper() in passing:
                raise ValueError(f"{names}: the color of '{e.label or 'above 1.00: fails'}' is also the color of members that pass. "
                                 "Choose another one")


__all__ = ["SCREEN", "GRAY", "COLOR", "DEVICES", "Entry", "AUTOMATIC", "DISPLAY", "RATIOS", "STATUS", "DIAGRAM", "OUTPUT", "FRACTIONS",
           "LIMITS", "CONTOURS", "CONTOUR_COLORS", "DISPLAY_KEYS", "OUTPUT_KEYS", "SCHEMES", "ColorSet", "check", "known", "gray",
           "darker", "is_color", "default"]
