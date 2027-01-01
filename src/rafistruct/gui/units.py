"""Change of the units of a model (roadmap step 13.9): every number of the model, the grid and the stored section
dimensions is converted, so that the input and the results are always in the unit shown. Qt-free.

The core keeps no units and converts nothing; this is a command of the interface. The factors are those of
``rafistruct.design.units`` (NIST SP 811); a temperature change of 1 degree C is a change of 1.8 degrees F.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Dict, Optional, Tuple

from ..design.units import FORCE_TO_N, LENGTH_TO_MM
from ..model import (REBAR_AREAS, Constraint, Frame, FrameDesign, FrameDistributedLoad, FrameLineSpring, FramePointLoad, FrameTemperatureLoad,
                     GroundDisplacement, LinkProperty, LoadAction, LoadCase, Material, Model, NodalLoad, Node, RebarLayout, Section,
                     Shell, ShellAreaSpring, ShellPressureLoad, ShellSection, ShellTemperatureLoad, ShellUniformLoad, SpectrumCase)
from ..spectra import Spectrum
from .document import Document

NAMES = {"kN": "KN", "kgf": "Kgf", "tonf": "Tonf", "kip": "Kip"}
# the unit systems, in the order given by the user: (Model.units, Model.temperature_unit)
SYSTEMS = tuple((f"{f}-{l}", t) for f, l, t in (
    ("lb", "in", "F"), ("lb", "ft", "F"), ("kip", "in", "F"), ("kip", "ft", "F"), ("kN", "mm", "C"), ("kN", "m", "C"),
    ("kgf", "mm", "C"), ("kgf", "m", "C"), ("N", "mm", "C"), ("N", "m", "C"), ("tonf", "mm", "C"), ("tonf", "m", "C"),
    ("kN", "cm", "C"), ("kgf", "cm", "C"), ("N", "cm", "C"), ("tonf", "cm", "C")))
DEFAULT = ("kN-m", "C")
Units = Tuple[str, str]


def text(units: Optional[str], temperature: str) -> str:
    """For example "KN, m, C"."""
    if units is None:
        return "not declared"
    f, l = units.split("-")
    return f"{NAMES.get(f, f)}, {l}, {temperature}"


def units_of(m: Model) -> Optional[Units]:
    return None if m.units is None else (m.units, m.temperature_unit)


@dataclass(frozen=True)
class Factors:
    """new number = old number x force^f x length^l x degree^t. Multiplies and divides by round numbers instead of by a
    rounded quotient, so that 3600 mm become exactly 3.6 m."""

    force: Tuple[float, float]
    length: Tuple[float, float]
    degree: Tuple[float, float]

    @staticmethod
    def between(old: Units, new: Units) -> "Factors":
        (f0, l0), (f1, l1) = old[0].split("-"), new[0].split("-")
        per_c = {"C": 1.0, "F": 1.8}
        return Factors(_ratio(FORCE_TO_N[f0], FORCE_TO_N[f1]), _ratio(LENGTH_TO_MM[l0], LENGTH_TO_MM[l1]),
                       _ratio(per_c[new[1]], per_c[old[1]]))

    def __call__(self, v, f: int = 0, l: int = 0, t: int = 0):
        """None stays None; 0 and infinite stay as they are."""
        if v is None or v == 0.0:
            return v
        num = den = 1.0
        for (a, b), p in ((self.force, f), (self.length, l), (self.degree, t)):
            num, den = (num * a ** p, den * b ** p) if p >= 0 else (num * b ** -p, den * a ** -p)
        return v * num / den


def _ratio(a: float, b: float) -> Tuple[float, float]:
    """a / b as a quotient of whole numbers where one divides the other (1000 / 1 instead of 9806.65 / 9.80665)."""
    for x, y, flip in ((a, b, False), (b, a, True)):
        q = x / y
        if abs(q - round(q)) < 1e-9 * q:
            return (1.0, float(round(q))) if flip else (float(round(q)), 1.0)
    return a, b


# Dimensions of every number of the model: field -> powers of (force, length, degree). Fields without a unit are in
# UNITLESS. tests/test_gui_units.py fails when a new field of the model is in neither of the two.
L, S = (0, 1, 0), (1, -2, 0)
DIMENSIONS: Dict[type, Dict[str, Tuple[int, int, int]]] = {
    Material: {"E": S, "fy": S, "fu": S, "fc": S, "fyr": S, "fyw": S, "weight": (1, -3, 0), "mass": (1, -4, 0), "alpha": (0, 0, -1)},
    RebarLayout: {**{k: L for k in ("bar_diameter", "cover", "cover_top", "cover_bottom", "tie_diameter", "tie_spacing")},
                  **{k: (0, 2, 0) for k in REBAR_AREAS}},
    Section: {**{k: (0, 2, 0) for k in ("A", "As2", "As3")}, **{k: (0, 4, 0) for k in ("I2", "I3", "J", "I23")},
              **{k: (0, 3, 0) for k in ("Wel2", "Wel3", "Wpl2", "Wpl3")}, "Iw": (0, 6, 0)},
    Node: {"x": L, "y": L, "z": L, "mass": (1, -1, 0)},      # force s2 / length
    Constraint: {"tolerance": L},
    Frame: {"limit_compression": (1, 0, 0), "limit_tension": (1, 0, 0), "offset_i": L, "offset_j": L},
    ShellSection: {"thickness": L},
    FrameLineSpring: {"stiffness": (1, -2, 0)},
    ShellAreaSpring: {"stiffness": (1, -3, 0)},
    LinkProperty: {"dj2": L, "dj3": L},
    FrameDistributedLoad: {"value": (1, -1, 0), "value_end": (1, -1, 0)},
    FramePointLoad: {},
    ShellUniformLoad: {"value": S},
    ShellPressureLoad: {"value": S},     # the values of a joint pattern have no unit
    FrameTemperatureLoad: {"uniform": (0, 0, 1), "gradient_2": (0, -1, 1), "gradient_3": (0, -1, 1)},
    ShellTemperatureLoad: {"uniform": (0, 0, 1), "gradient": (0, -1, 1)},
    NodalLoad: {}, GroundDisplacement: {}, Shell: {}, LoadCase: {}, LoadAction: {}, FrameDesign: {}, Spectrum: {}, SpectrumCase: {},
}
# converted by the code below, because the unit depends on the degree of freedom or on another field
SPECIAL = {Section: {"dims", "rebar", "shear_centre"}, Node: {"spring", "spring_coupled"},
           LinkProperty: {"ke", "ce", "k", "dis", "curves"}, NodalLoad: {"values"}, GroundDisplacement: {"values"},
           FrameDistributedLoad: {"start", "end"}, FramePointLoad: {"value", "position"}}
UNITLESS = {Node: {"patterns"}, Material: {"nu"}, RebarLayout: {"n_bars_2", "n_bars_3", "tie_legs_2", "tie_legs_3"}, Frame: {"angle", "modifiers", "rigid_zone"},
            Shell: {"modifiers", "angle"}, LoadCase: {"self_weight", "n_steps", "max_iter", "tol"}, LoadAction: {"gamma_f", "gamma_fav", "reduced"},
            Spectrum: {"ag", "shape", "q", "beta", "points", "soil", "SDS", "SD1", "TL"}, SpectrumCase: {"spectra", "damping", "eccentricity", "qd", "nu"},     # ag, Sa: parts of g
            FrameDesign: {"k_major", "k_minor", "k_ltb", "l_major", "l_minor", "l_ltb", "C1", "Cb", "gamma_c", "psi_b", "phi_ef",
                          "delta_s_major", "delta_s_minor", "beta_dns", "long_term_share"}}


def _plain(x, c: Factors):
    for name, (f, l, t) in DIMENSIONS[type(x)].items():
        setattr(x, name, c(getattr(x, name), f, l, t))


def _six(v, c: Factors, u: Tuple[int, int], r: Tuple[int, int]) -> Tuple[float, ...]:
    """Three values for translations and three for rotations, with their powers of force and length."""
    return tuple(c(x, *(u if k < 3 else r)) for k, x in enumerate(v))


def convert(doc: Document, new: Units) -> None:
    """Convert the open model to new units. Call inside ``Document.edit``. The model must declare its units."""
    m = doc.model
    old = units_of(m)
    if old is None:
        raise ValueError("The units of the model are not declared, so they cannot be converted")
    c = Factors.between(old, new)
    m.units, m.temperature_unit = new
    for x in m.materials.values():
        _plain(x, c)
    for s in m.sections.values():
        _plain(s, c)
        s.shear_centre = tuple(c(v, 0, 1) for v in s.shear_centre)
        s.dims = None if s.dims is None else {k: c(v, 0, 1) for k, v in s.dims.items()}
        if s.rebar is not None:
            _plain(s.rebar, c)
    for s in m.nonprismatic.values():
        for x in s.segments:
            x.length = x.length if x.relative else c(x.length, 0, 1)
    for n in m.nodes.values():
        _plain(n, c)
        n.spring = _six(n.spring, c, (1, -1), (1, 1))
        if n.spring_coupled is not None:
            n.spring_coupled = tuple(tuple(c(v, 1, (i > 2) + (j > 2) - 1) for j, v in enumerate(row))
                                     for i, row in enumerate(n.spring_coupled))
    for table in (m.frames, m.shell_sections, m.constraints):
        for x in table.values():
            _plain(x, c)
    for x in m.line_springs + m.area_springs:
        _plain(x, c)
    for p in m.link_properties.values():
        _plain(p, c)
        p.ke, p.ce, p.k = (_six(v, c, (1, -1), (1, 1)) for v in (p.ke, p.ce, p.k))
        p.dis = _six(p.dis, c, (0, 1), (0, 0))
        p.curves = tuple(tuple((c(a, 0, int(k < 3)), c(b, 1, int(k > 2))) for a, b in pts)
                         for k, pts in enumerate(p.curves))
    for lc in m.load_cases.values():
        for x in lc.nodal:
            x.values = _six(x.values, c, (1, 0), (1, 1))
        for x in lc.ground:
            x.values = _six(x.values, c, (0, 1), (0, 0))
        for x in lc.distributed + lc.shell + lc.shell_pressure + lc.frame_temperature + lc.shell_temperature:
            _plain(x, c)
        for x in lc.distributed:
            if not x.relative:
                x.start, x.end = c(x.start, 0, 1), c(x.end, 0, 1)
        for x in lc.point:
            x.value = c(x.value, 1, int(x.moment))
            if not x.relative:
                x.position = c(x.position, 0, 1)
    if doc.merge_tolerance is not None:
        doc.merge_tolerance = c(doc.merge_tolerance, 0, 1)
    g = doc.grid
    doc.grid = replace(g, **{ax: [c(v, 0, 1) for v in getattr(g, ax)] for ax in "xyz"})
    doc.section_shapes = {n: {k: c(v, 0, 1) if isinstance(v, (int, float)) else v for k, v in d.items()}
                          for n, d in doc.section_shapes.items()}


def from_default(m: Model, value: float, force: int = 0, length: int = 0) -> float:
    """A suggested value given in kN and m, in the units of the model, rounded to 3 digits after a conversion."""
    if m.units in (None, DEFAULT[0]):
        return value
    v = Factors.between(DEFAULT, (m.units, m.temperature_unit))(value, force, length)
    return float(f"{v:.3g}")
