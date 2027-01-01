"""Design input data of the interface: units, material strengths, section shapes and the design
data of frames (roadmap step 4.6a).

Qt-free, so that it can be tested, and without design formulas: it only reads and writes the
fields of the model that the member checks use.
"""
from __future__ import annotations

import dataclasses
import math
import re
from typing import Dict, Iterable, Optional

from ..design.units import LENGTH_TO_MM
from ..model import DESIGN_BASES, LOAD_FLANGES, REBAR_AREAS, WARPING, FrameDesign, Material, Model, RebarLayout, Section

# The interface was written for kN and m; models created in it declare these units.
DEFAULT_UNITS = "kN-m"

BASIS_LABELS = {None: "Not for design", "EN1990": "EN 1990 (Eurocode checks)",
                "ASCE7": "ASCE 7 (AISC, ACI checks)", "TCVN2737": "TCVN 2737 (TCVN checks)"}
assert set(BASIS_LABELS) == {None, *DESIGN_BASES}


class _Varies:
    """Value of a field that differs between the selected frames."""

    def __repr__(self) -> str:
        return "varies"


VARIES = _Varies()

# FrameDesign fields shown in Assign > Frame > Design Data
DESIGN_NUMBERS = ("k_major", "l_major", "k_minor", "l_minor", "k_ltb", "l_ltb", "gamma_c")
DESIGN_FACTORS = ("C1", "Cb", "psi_b", "phi_ef", "delta_s_major", "delta_s_minor", "beta_dns", "long_term_share")           # None = from the moment diagram or not given
DESIGN_FLAGS = ("ltb_restrained", "braced_major", "braced_minor", "compatibility_torsion")
DESIGN_CHOICES = ("warping_i", "warping_j", "ltb_load_flange")
DESIGN_FIELDS = DESIGN_NUMBERS + DESIGN_FACTORS + DESIGN_FLAGS + DESIGN_CHOICES
WARPING_LABELS = {"auto": "Not known (less favourable case)", "free": "Free", "fixed": "Prevented"}
LOAD_FLANGE_LABELS = {"top": "Top flange (less favourable)", "bottom": "Bottom flange"}
CHOICE_LABELS = {"warping_i": WARPING_LABELS, "warping_j": WARPING_LABELS, "ltb_load_flange": LOAD_FLANGE_LABELS}
assert set(WARPING_LABELS) == set(WARPING) and set(LOAD_FLANGE_LABELS) == set(LOAD_FLANGES)


# --- numbers as text ------------------------------------------------------------------------
def number_text(value) -> str:
    """Text of a number field: 6 significant digits, empty for None."""
    if value is None or value is VARIES:
        return "" if value is None else repr(VARIES)
    return f"{value:.6g}"


def parse_number(text: str, original: Optional[float] = None) -> float:
    """Number typed by the user (decimal point or comma). Text that still shows the original
    value gives the original value itself, so opening and closing a dialog does not round it."""
    text = text.strip()
    if original is not None and text == number_text(original):
        return original
    v = float(text.replace(",", "."))
    if not math.isfinite(v):            # Python reads "nan", "inf" and "1e400" as numbers
        raise ValueError(f"'{text}' is not a finite number")
    return v


def parse_optional(text: str, original: Optional[float] = None) -> Optional[float]:
    """As parse_number; empty text means None (not given)."""
    return parse_number(text, original) if text.strip() else None


# --- units ----------------------------------------------------------------------------------
def unit_labels(model: Model) -> Dict[str, str]:
    """Names of the model units for the labels of input fields. A model without declared units is
    labelled kN, m, as the interface always did; nothing is declared by this."""
    force, length = (model.units or DEFAULT_UNITS).split("-")
    return {"force": force, "length": length, "stress": f"{force}/{length}²",
            "unit_weight": f"{force}/{length}³"}


def load_units(model: Model) -> Dict[str, str]:
    """Units of loads, stiffnesses and lengths for the labels of the dialogs, from unit_labels()."""
    u = unit_labels(model)
    f, l = u["force"], u["length"]
    return {"force": f, "length": l, "moment": f"{f}.{l}", "per_length": f"{f}/{l}",
            "per_area": f"{f}/{l}²", "rotational": f"{f}.{l}/rad", "line_spring": f"{f}/{l}/{l}",
            "area_spring": f"{f}/{l}/{l}²", "temperature": f"°{model.temperature_unit}",
            "gradient": f"°{model.temperature_unit}/{l}"}


def units_text(model: Model) -> str:
    """Text of the status bar."""
    if model.units is None:
        return "Units: not declared"
    return "Units: " + model.units.replace("-", ", ")


# --- materials ------------------------------------------------------------------------------
def edited_material(original: Optional[Material], **values) -> Material:
    """Material with the values of the dialog; fields the dialog does not show are kept."""
    if original is None:
        return Material(**values)
    return dataclasses.replace(original, **values)


# --- sections -------------------------------------------------------------------------------
_SHAPE_KEYS = {"rectangle": "rect", "circle": "circle", "I": "i", **{k: k for k in ("pipe", "box", "channel", "tee", "angle")}}


def section_shape_info(sec: Optional[Section], stored: Optional[dict] = None) -> dict:
    """Shape and dimensions shown by the section dialog: those stored by the interface, else those
    of the section itself (a section made in Python), else "general"."""
    dims = dict(sec.dims or {}) if sec is not None else {}
    if stored:
        # files saved before step 4.6a have no root radius among the stored dimensions
        return {**({"root_radius": dims["root_radius"]} if stored.get("shape") == "i"
                   and "root_radius" in dims else {}), **stored}
    if sec is None:
        return {"shape": "rect"}
    if sec.shape in _SHAPE_KEYS and dims:
        return {"shape": _SHAPE_KEYS[sec.shape], **dims}
    return {"shape": "general"}


def edited_section(original: Optional[Section], new: Section, changed: bool) -> Section:
    """Section after the dialog. When neither the shape nor a dimension or property was changed,
    the original is kept with the new name and material, so its design properties (Wel, Wpl, Iw,
    reinforcement, ...) are not lost. A section of an old file without a stored shape gets the
    one of the dialog."""
    if original is None:
        return new
    if not changed and (original.shape is not None or new.shape is None):
        return dataclasses.replace(original, name=new.name, material=new.material)
    if new.shape == "rectangle" and original.rebar is not None:
        return dataclasses.replace(new, rebar=original.rebar)
    return new


# --- reinforcement --------------------------------------------------------------------------
REBAR_LENGTHS = ("bar_diameter", "cover", "cover_top", "cover_bottom", "tie_diameter", "tie_spacing")
REBAR_COUNTS = ("n_bars_2", "n_bars_3", "tie_legs_2", "tie_legs_3")
_BARS = re.compile(r"(\d+)\s*[dDøØφΦ]\s*(\d+(?:[.,]\d+)?)")


def rebar_unit(model: Model) -> tuple:
    """(unit in which reinforcement is typed, model length units in one of it): mm, or in for a model in in or ft."""
    length = (model.units or DEFAULT_UNITS).split("-")[1]
    unit = "in" if length in ("in", "ft") else "mm"
    return unit, LENGTH_TO_MM[unit] / LENGTH_TO_MM[length]


def steel_area(text: str) -> Optional[float]:
    """Area typed as a number or as bars, for example "3D20 + 2D16" (diameters in the unit of the dialog)."""
    if not text.strip():
        return None
    total = 0.0
    for part in text.split("+"):
        bars = _BARS.fullmatch(part.strip())
        try:
            total += int(bars[1]) * math.pi * float(bars[2].replace(",", ".")) ** 2 / 4.0 if bars else float(part.replace(",", "."))
        except ValueError:
            raise ValueError(f"'{text}' is not an area or a number of bars such as 3D20") from None
    return total


def rebar_shown(model: Model, layout: RebarLayout) -> Dict[str, object]:
    """Values of a layout in the unit of the dialog."""
    k = rebar_unit(model)[1]
    out = dataclasses.asdict(layout)
    for name, power in (*((n, 1) for n in REBAR_LENGTHS), *((n, 2) for n in REBAR_AREAS)):
        if out[name] is not None:
            out[name] = float(f"{out[name] / k ** power:.10g}")          # 0.02 m is shown as 20 mm, not 20.000000000000004
    return out


def rebar_layout(model: Model, values: Dict[str, object]) -> RebarLayout:
    """Layout from the values of the dialog; numbers of bars must be whole."""
    k = rebar_unit(model)[1]
    v = dict(values)
    for name, power in (*((n, 1) for n in REBAR_LENGTHS), *((n, 2) for n in REBAR_AREAS)):
        if v.get(name) is not None:
            v[name] = float(f"{v[name] * k ** power:.10g}")
    if v.get("bar_diameter") is None:
        raise ValueError("the bar diameter is needed")
    return RebarLayout(**v).check("of the dialog")


# --- frame design data ----------------------------------------------------------------------
def common_design(model: Model, frames: Iterable[str]) -> Dict[str, object]:
    """Design data of the frames: the common value of each field, or VARIES."""
    data = [model.design_data(f) for f in frames]
    if not data:
        raise ValueError("Design data: no frame was given")
    out = {}
    for k in DESIGN_FIELDS:
        first = getattr(data[0], k)
        out[k] = first if all(getattr(d, k) == first for d in data) else VARIES
    return out


def assign_design(model: Model, frames: Iterable[str], values: Dict[str, object]) -> None:
    """Set design data fields on the frames; a field that is VARIES keeps the value of each frame.
    Every frame gets its own entry, also when all its values are the defaults (the user has then
    confirmed them)."""
    unknown = set(values) - set(DESIGN_FIELDS)
    if unknown:
        raise KeyError(f"Design data: unknown field {', '.join(sorted(unknown))}")
    changes = {k: v for k, v in values.items() if v is not VARIES}
    for f in frames:
        model.set_frame_design(f, FrameDesign(**{**dataclasses.asdict(model.design_data(f)), **changes}))


def remove_design(model: Model, frames: Iterable[str]) -> None:
    """Remove the design data of the frames (back to "not given")."""
    for f in frames:
        model.frame_design.pop(f, None)
