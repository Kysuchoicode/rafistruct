"""Structural model: materials, sections, nodes, frame elements, loads, combinations.

Units: the program does not enforce units; the user keeps them consistent
(for example kN, m, kN/m2). The examples and tests use kN-m.

Global axes: X, Y horizontal, Z up.
Degrees of freedom of each node: UX, UY, UZ, RX, RY, RZ.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from scipy.spatial import cKDTree

from . import nonprismatic, shapes
from .input_check import i_shape_problem
from .spectra import Spectrum
from .nonprismatic import NonprismaticSection

DOF_NAMES = ("UX", "UY", "UZ", "RX", "RY", "RZ")


# ---------------------------------------------------------------------------
# Materials and sections
# ---------------------------------------------------------------------------
UNIT_FORCES = ("N", "kN", "kgf", "tonf", "lb", "kip")
UNIT_LENGTHS = ("mm", "cm", "m", "in", "ft")
UNIT_TEMPERATURES = ("C", "F")


def check_units(units: Optional[str]) -> Optional[str]:
    """Check a model unit label "<force>-<length>" (for example "kN-m", "N-mm").

    The analysis core does not use the label; design modules (step 3) read it to convert
    to N, mm, MPa, and refuse to run when it is None.
    """
    if units is None:
        return None
    parts = str(units).split("-")
    if len(parts) != 2 or parts[0] not in UNIT_FORCES or parts[1] not in UNIT_LENGTHS:
        raise ValueError(f"Model units '{units}' are not valid: use '<force>-<length>' with force in "
                         f"{UNIT_FORCES} and length in {UNIT_LENGTHS}, for example 'kN-m'")
    return f"{parts[0]}-{parts[1]}"


# Version of the model file format, written as "format". Raise it by 1 whenever a field is added or its meaning changes,
# so that an older program refuses the file instead of reading it wrongly. Files without the field are older than
# version 1. Older versions always open.
# 13 (version 1.0): "property_sets": named property sets; "views" of the interface data: saved views;
# "constraints": joint constraints other than rigid floors; "angle" of the shells: rotation of their local axes.
FILE_FORMAT = 13


def check_format(d: dict) -> None:
    """ValueError if the file was written by a newer version of the program."""
    v = d.get("format", 0)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise ValueError(f"The model file has an invalid format version {v!r}")
    if v > FILE_FORMAT:
        raise ValueError(f"The model file was saved by a newer version of RafiStruct (file format {v}; this version reads "
                         f"formats up to {FILE_FORMAT}). Install the newer version to open it")


def write_json(path: str, data: dict, indent: Optional[int]) -> None:
    """Write data to a JSON file so that an interrupted save cannot damage an existing file: the new
    content goes to a temporary file in the same folder, which then replaces the old file in one step."""
    import json
    import os
    import shutil
    text = json.dumps(data, ensure_ascii=False, indent=indent)
    path = os.path.realpath(path)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.exists(path):
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _positive_or_none(owner: str, name: str, v) -> Optional[float]:
    if v is None:
        return None
    v = float(v)
    if not (math.isfinite(v) and v > 0.0):
        raise ValueError(f"{owner}: {name} must be > 0, got {v}")
    return v


CONCRETE_EXPANSION = 10.0e-6     # EN 1992-1-1 3.1.3(5)
STEEL_EXPANSION = 12.0e-6        # EN 1993-1-1 3.2.6


@dataclass
class Material:
    """Isotropic material.

    Optional design strengths (stress units of the model, for example kN/m2), used only by the
    design checks of step 3; None = not given:
    fy, fu: steel yield and ultimate strength; fc: concrete cylinder strength
    (EC2 fck = ACI f'c); fyr: yield strength of the longitudinal reinforcement; fyw: yield strength of the
    stirrups and ties (None: the same as fyr).

    alpha: coefficient of thermal expansion (per degree), used by temperature loads; None = the
    default for the kind of material, see ``thermal_expansion``.

    grade: name of a steel grade of TCVN 5575:2024 (``design/steel_grades.py``) or None. Only the
    checks to TCVN 5575 read it: they take the yield strength by the thickness of each part.

    concrete_class ("B25"), rebar_grade and tie_grade ("CB400-V"): names of the tables of TCVN 5574:2018
    (``design/concrete_grades.py``) or None. Only the checks to TCVN 5574 read them; they do not use fc, fyr and fyw,
    because the class B is a cube strength. tie_grade None: the same as rebar_grade.

    mass: mass per volume (force s2 / length^4; in kN and m: t/m3), used only by the free vibration; None = weight / g.
    Self weight always comes from ``weight``.
    """

    name: str
    E: float
    nu: float = 0.2
    weight: float = 0.0  # unit weight (force / volume)
    fy: Optional[float] = None
    fu: Optional[float] = None
    fc: Optional[float] = None
    fyr: Optional[float] = None
    fyw: Optional[float] = None
    alpha: Optional[float] = None
    grade: Optional[str] = None
    concrete_class: Optional[str] = None
    rebar_grade: Optional[str] = None
    tie_grade: Optional[str] = None
    mass: Optional[float] = None

    def __post_init__(self):
        for k in ("grade", "concrete_class", "rebar_grade", "tie_grade"):
            v = getattr(self, k)
            if v is not None and not (isinstance(v, str) and v.strip()):
                raise ValueError(f"Material '{self.name}': {k} must be a name or None, got {v!r}")
        if self.alpha is not None and not math.isfinite(self.alpha):
            raise ValueError(f"Material '{self.name}': alpha must be a finite number, got {self.alpha!r}")
        if self.mass is not None and not (math.isfinite(self.mass) and self.mass >= 0.0):
            raise ValueError(f"Material '{self.name}': the mass per volume must be a number >= 0 or None, got {self.mass!r}")
        for k in ("fy", "fu", "fc", "fyr", "fyw"):
            setattr(self, k, _positive_or_none(f"Material '{self.name}'", k, getattr(self, k)))

    @property
    def G(self) -> float:
        return self.E / (2.0 * (1.0 + self.nu))

    @property
    def thermal_expansion(self) -> Optional[float]:
        """``alpha``, or the Eurocode value: concrete 10e-6 (EN 1992-1-1 3.1.3(5)), steel 12e-6
        (EN 1993-1-1 3.2.6). Concrete is a material with fc, steel one with fy or fu; without strengths
        Poisson's ratio decides (0.2 concrete, EN 1992-1-1 3.1.3(4); 0.3 steel, EN 1993-1-1 3.2.6).
        None when the kind of material is not known."""
        if self.alpha is not None:
            return self.alpha
        if self.fc is not None:
            return CONCRETE_EXPANSION
        if self.fy is not None or self.fu is not None:
            return STEEL_EXPANSION
        return {0.2: CONCRETE_EXPANSION, 0.3: STEEL_EXPANSION}.get(self.nu)


REBAR_KINDS = ("column", "beam")
REBAR_AREAS = ("top_i", "top_m", "top_j", "bottom_i", "bottom_m", "bottom_j")


@dataclass
class RebarLayout:
    """Reinforcement of a rectangular concrete section.

    kind "column": bars spread around the perimeter; n_bars_2 / n_bars_3 = number of bars along
    the faces parallel to local axis 2 / 3 (corner bars counted on both faces); cover = distance
    from the concrete face to the bar centre.
    kind "beam": cover_top / cover_bottom = distance from the top / bottom face (local +2 / -2)
    to the centre of the longitudinal bars; the design computes the steel area that is needed. Areas that are
    provided can be given to check them: top_i, top_m, top_j and bottom_i, bottom_m, bottom_j = area near end i
    (first quarter of the length), in the middle half and near end j (last quarter); None = not given.
    Stirrups and ties, both kinds, None = not given: tie_diameter, tie_spacing along the member, and
    tie_legs_2 / tie_legs_3 = number of legs parallel to local axis 2 / 3 (they carry V2 / V3).
    Lengths in model units.
    """

    kind: str
    bar_diameter: float
    cover: Optional[float] = None
    n_bars_2: Optional[int] = None
    n_bars_3: Optional[int] = None
    cover_top: Optional[float] = None
    cover_bottom: Optional[float] = None
    top_i: Optional[float] = None
    top_m: Optional[float] = None
    top_j: Optional[float] = None
    bottom_i: Optional[float] = None
    bottom_m: Optional[float] = None
    bottom_j: Optional[float] = None
    tie_diameter: Optional[float] = None
    tie_spacing: Optional[float] = None
    tie_legs_2: Optional[int] = None
    tie_legs_3: Optional[int] = None

    def check(self, section: str) -> "RebarLayout":
        who = f"Section '{section}' reinforcement"
        if self.kind not in REBAR_KINDS:
            raise ValueError(f"{who}: kind '{self.kind}' is not one of {REBAR_KINDS}")
        self.bar_diameter = _positive_or_none(who, "bar_diameter", self.bar_diameter)
        if self.bar_diameter is None:
            raise ValueError(f"{who}: bar_diameter is required")
        if self.kind == "column":
            self.cover = _positive_or_none(who, "cover", self.cover)
            if self.cover is None or self.n_bars_2 is None or self.n_bars_3 is None:
                raise ValueError(f"{who}: a column layout needs cover, n_bars_2 and n_bars_3")
            for k in ("n_bars_2", "n_bars_3"):
                v = getattr(self, k)
                if int(v) != v or int(v) < 2:
                    raise ValueError(f"{who}: {k} must be an integer >= 2, got {v}")
                setattr(self, k, int(v))
        else:
            self.cover_top = _positive_or_none(who, "cover_top", self.cover_top)
            self.cover_bottom = _positive_or_none(who, "cover_bottom", self.cover_bottom)
            if self.cover_top is None or self.cover_bottom is None:
                raise ValueError(f"{who}: a beam layout needs cover_top and cover_bottom")
        for k in REBAR_AREAS + ("tie_diameter", "tie_spacing"):
            setattr(self, k, _positive_or_none(who, k, getattr(self, k)))
        for k in ("tie_legs_2", "tie_legs_3"):
            v = getattr(self, k)
            if v is not None:
                if isinstance(v, bool) or int(v) != v or int(v) < 2:
                    raise ValueError(f"{who}: {k} must be an integer >= 2, got {v}")
                setattr(self, k, int(v))
        if self.kind == "column" and any(getattr(self, k) is not None for k in REBAR_AREAS):
            raise ValueError(f"{who}: areas of top and bottom steel belong to a beam layout")
        return self


# structure types: the active degrees of freedom of a structure in the global planes
STRUCTURE_TYPES = {
    "Space frame": (True, True, True, True, True, True),
    "Plane frame (XZ)": (True, False, True, False, True, False),
    "Plane grid (XY)": (False, False, True, True, True, False),
    "Space truss": (True, True, True, False, False, False),
    "Plane truss (XZ)": (True, False, True, False, False, False),
}

SECTION_SHAPES = ("rectangle", "circle", "I", "pipe", "box", "channel", "tee", "angle")


@dataclass
class Section:
    """Frame section.

    I3 (I33) about axis 3 -> bending in the 1-2 plane (moment M3).
    I2 (I22) about axis 2 -> bending in the 1-3 plane (moment M2).
    As2, As3: shear areas; set 0 to ignore shear deformation.

    Design data (step 3), None for a general section:
    shape, dims: how the section was made (one of SECTION_SHAPES) and its dimensions;
    Wel2/Wel3: elastic section moduli about axis 2/3;
    Wpl2/Wpl3: plastic section moduli; Iw: warping constant;
    rebar: reinforcement layout (rectangular concrete sections).
    """

    name: str
    material: str
    A: float
    I2: float
    I3: float
    J: float
    As2: float = 0.0
    As3: float = 0.0
    shape: Optional[str] = None
    dims: Optional[Dict[str, float]] = None
    Wel2: Optional[float] = None
    Wel3: Optional[float] = None
    Wpl2: Optional[float] = None
    Wpl3: Optional[float] = None
    Iw: Optional[float] = None
    rebar: Optional[RebarLayout] = None
    source: Optional[str] = None   # published table the properties come from (section library)
    # (y2, y3) of the shear centre from the centroid. The nodes are at the centroid; the shear
    # forces act through the shear centre, so a load through the centroid also twists the frame.
    shear_centre: Tuple[float, float] = (0.0, 0.0)
    # product of inertia, the integral of y2 y3 over the section: not 0 when axes 2 and 3 are not principal
    # axes, as for an angle. Bending about one of them then also deflects the member along the other.
    I23: float = 0.0

    def __post_init__(self):
        self.I23 = float(self.I23)
        if self.I23 and not self.I23 ** 2 < self.I2 * self.I3:
            raise ValueError(f"Section '{self.name}': the product of inertia I23 = {self.I23:g} must be smaller than sqrt(I2 I3)")
        self.shear_centre = tuple(float(v) for v in self.shear_centre)
        if len(self.shear_centre) != 2 or not all(math.isfinite(v) for v in self.shear_centre):
            raise ValueError(f"Section '{self.name}': shear_centre needs two numbers (y2, y3)")
        if self.shape is not None and self.shape not in SECTION_SHAPES:
            raise ValueError(f"Section '{self.name}': shape '{self.shape}' is not one of {SECTION_SHAPES}")
        if isinstance(self.rebar, dict):
            self.rebar = RebarLayout(**self.rebar)
        if self.rebar is not None:
            if self.shape != "rectangle":
                raise ValueError(f"Section '{self.name}': reinforcement is only supported on "
                                 "rectangular sections")
            self.rebar.check(self.name)

    @staticmethod
    def rectangle(name: str, material: str, depth: float, width: float,
                  rebar: Optional[RebarLayout] = None) -> "Section":
        """Rectangular section: depth (t3) along axis 2, width (t2) along axis 3."""
        A = depth * width
        I3 = width * depth ** 3 / 12.0
        I2 = depth * width ** 3 / 12.0
        b, t = max(depth, width), min(depth, width)
        J = b * t ** 3 * (1.0 / 3.0 - 0.21 * (t / b) * (1.0 - t ** 4 / (12.0 * b ** 4)))
        return Section(name, material, A, I2, I3, J, As2=5.0 / 6.0 * A, As3=5.0 / 6.0 * A,
                       shape="rectangle", dims={"depth": depth, "width": width},
                       Wel2=depth * width ** 2 / 6.0, Wel3=width * depth ** 2 / 6.0,
                       Wpl2=depth * width ** 2 / 4.0, Wpl3=width * depth ** 2 / 4.0,
                       # warping of a solid rectangle is neglected (Iw = 0 is on the safe
                       # side for lateral-torsional buckling)
                       Iw=0.0, rebar=rebar)

    @staticmethod
    def circle(name: str, material: str, diameter: float) -> "Section":
        r = diameter / 2.0
        A = math.pi * r ** 2
        I = math.pi * r ** 4 / 4.0
        return Section(name, material, A, I, I, 2.0 * I, As2=0.9 * A, As3=0.9 * A,
                       shape="circle", dims={"diameter": diameter},
                       Wel2=I / r, Wel3=I / r, Wpl2=diameter ** 3 / 6.0, Wpl3=diameter ** 3 / 6.0,
                       Iw=0.0)

    @staticmethod
    def pipe(name: str, material: str, diameter: float, thickness: float) -> "Section":
        """Circular hollow section (outside diameter). For the analysis; the member checks do not support it."""
        return Section(name, material, **shapes.pipe_properties(diameter, thickness), shape="pipe",
                       dims={"diameter": diameter, "thickness": thickness})

    @staticmethod
    def _of_plates(name: str, material: str, shape: str, dims: Dict[str, float]) -> "Section":
        p = shapes.plate_properties(shapes.plates(shape, dims))
        p.pop("centroid")
        p["As2"], p["As3"] = shapes.shear_areas(shape, dims)
        return Section(name, material, **p, J=shapes.torsion_constant(shape, dims), shape=shape, dims=dims,
                       shear_centre=shapes.shear_centre(shape, dims), I23=shapes.product_of_inertia(shape, dims))

    @staticmethod
    def box(name: str, material: str, depth: float, width: float, flange_thickness: float,
            web_thickness: float) -> "Section":
        """Rectangular hollow section: depth along axis 2, width along axis 3, sharp corners. See rafistruct/shapes.py for
        the formulas of box, channel, tee and angle; the member checks do not support them."""
        return Section._of_plates(name, material, "box", {
            "depth": depth, "width": width, "flange_thickness": flange_thickness, "web_thickness": web_thickness})

    @staticmethod
    def channel(name: str, material: str, depth: float, flange_width: float, flange_thickness: float,
                web_thickness: float) -> "Section":
        """Channel with the web along axis 2, on the side of +3."""
        return Section._of_plates(name, material, "channel", {
            "depth": depth, "flange_width": flange_width, "flange_thickness": flange_thickness,
            "web_thickness": web_thickness})

    @staticmethod
    def tee(name: str, material: str, depth: float, flange_width: float, flange_thickness: float,
            web_thickness: float) -> "Section":
        """Tee with the flange at the top (+2)."""
        return Section._of_plates(name, material, "tee", {
            "depth": depth, "flange_width": flange_width, "flange_thickness": flange_thickness,
            "web_thickness": web_thickness})

    @staticmethod
    def angle(name: str, material: str, depth: float, width: float, flange_thickness: float,
              web_thickness: float) -> "Section":
        """Angle with the legs at the bottom (width, flange_thickness) and on the side of +3 (depth, web_thickness).
        I2, I3 and I23 are about the axes parallel to the legs, not the principal axes."""
        return Section._of_plates(name, material, "angle", {
            "depth": depth, "width": width, "flange_thickness": flange_thickness, "web_thickness": web_thickness})

    @staticmethod
    def from_library(designation: str, material: str, length_unit: str,
                     standard: Optional[str] = None, name: Optional[str] = None) -> "Section":
        """Rolled I/H section from the section library (``rafistruct.sections``) with the published
        A, I2, I3, J, Wel, Wpl and Iw (for the table
        "Summary of H section": computed from the dimensions).

        length_unit: the model length unit ("mm", "cm", "m", "in", "ft"); the library is stored
        in mm and converted here. Shear areas As2 = h tw and As3 = 5/3 b tf as in ``i_shape``.
        """
        from . import sections
        rec = sections.find(designation, standard)
        k = sections.length_scale(length_unit)
        h, b, tw, tf, r = (v * k for v in (rec.h, rec.b, rec.tw, rec.tf, rec.r))
        dims = {"depth": h, "flange_width": b, "flange_thickness": tf, "web_thickness": tw,
                "root_radius": r}
        return Section(name or rec.designation, material, rec.A * k ** 2, rec.I2 * k ** 4,
                       rec.I3 * k ** 4, rec.J * k ** 4, As2=h * tw, As3=5.0 / 3.0 * b * tf,
                       shape="I", dims=dims, Wel2=rec.Wel2 * k ** 3, Wel3=rec.Wel3 * k ** 3,
                       Wpl2=rec.Wpl2 * k ** 3, Wpl3=rec.Wpl3 * k ** 3, Iw=rec.Iw * k ** 6,
                       source=f"{rec.standard} {rec.designation}: {rec.source}")

    @staticmethod
    def i_shape(name: str, material: str, depth: float, flange_width: float,
                flange_thickness: float, web_thickness: float,
                root_radius: float = 0.0) -> "Section":
        """Doubly symmetric I-section. Axis 3 is the major axis (parallel to the flanges).

        root_radius = 0 (default): plate model without fillets (welded sections, and the
        behaviour of all earlier versions). root_radius > 0: rolled section with four web-flange
        fillets of radius r included in A, I2, I3, J, Wel, Wpl as in the steel section tables.
        The A, I and Wpl terms of the fillets are exact geometry (the same terms as the
        ArcelorMittal sales programme formulas, version 2026-3, page 176): each fillet (spandrel) has area (1 - pi/4) r^2 with its centroid 0.2234 r from the
        corner and its own second moment of area about 0.0075 r^4 (exact: (1 - 5 pi/16) r^4 - (1 - pi/4) r^2 e^2). Shear areas As2 = h tw,
        As3 = 5/3 b tf are used for the analysis in both cases.
        """
        h, b, tf, tw, r = depth, flange_width, flange_thickness, web_thickness, root_radius
        if not (r >= 0.0 and math.isfinite(r)):
            raise ValueError(f"Section '{name}': root_radius must be >= 0, got {r}")
        problem = i_shape_problem(name, {"depth": h, "flange_width": b, "flange_thickness": tf, "web_thickness": tw})
        if problem:
            raise ValueError(problem)
        hw = h - 2 * tf
        af = (1.0 - math.pi / 4.0) * r ** 2   # area of one fillet
        e = (10.0 - 3.0 * math.pi) / (12.0 - 3.0 * math.pi) * r   # fillet centroid from the corner
        i0 = (1.0 - 5.0 * math.pi / 16.0) * r ** 4 - af * e ** 2   # own I of one fillet
        A = 2 * b * tf + hw * tw + 4 * af
        I3 = (b * h ** 3 - (b - tw) * hw ** 3) / 12.0 + 4 * (i0 + af * (hw / 2 - e) ** 2)
        I2 = (2 * tf * b ** 3 + hw * tw ** 3) / 12.0 + 4 * (i0 + af * (tw / 2 + e) ** 2)
        Wpl3 = tw * h ** 2 / 4.0 + (b - tw) * (h - tf) * tf + 4 * af * (hw / 2 - e)
        Wpl2 = b ** 2 * tf / 2.0 + hw * tw ** 2 / 4.0 + 4 * af * (tw / 2 + e)
        if r > 0:
            # St Venant torsion constant of a rolled I-section with fillets, formula of the
            # ArcelorMittal "Sections and Merchant Bars" sales programme, version 2026-3,
            # notations page 176
            D = ((r + tw / 2.0) ** 2 + (r + tf) ** 2 - r ** 2) / (2 * r + tf)
            alpha = (-0.042 + 0.2204 * tw / tf + 0.1355 * r / tf - 0.0865 * r * tw / tf ** 2
                     - 0.0725 * (tw / tf) ** 2)
            J = (2.0 / 3.0 * (b - 0.63 * tf) * tf ** 3 + 1.0 / 3.0 * hw * tw ** 3
                 + 2.0 * alpha * D ** 4)
        else:
            J = (2 * b * tf ** 3 + (h - tf) * tw ** 3) / 3.0
        dims = {"depth": h, "flange_width": b, "flange_thickness": tf, "web_thickness": tw,
                "root_radius": r}
        return Section(name, material, A, I2, I3, J, As2=h * tw, As3=5.0 / 3.0 * b * tf,
                       shape="I", dims=dims, Wel2=I2 / (b / 2.0), Wel3=I3 / (h / 2.0),
                       Wpl2=Wpl2, Wpl3=Wpl3,
                       # two flanges a distance h - tf apart; web and fillets ignored, as in
                       # the section tables
                       Iw=tf * b ** 3 * (h - tf) ** 2 / 24.0)


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
@dataclass
class Node:
    name: str
    x: float
    y: float
    z: float
    # True = restrained. Order UX, UY, UZ, RX, RY, RZ
    restraint: Tuple[bool, bool, bool, bool, bool, bool] = (False,) * 6
    # Nodal spring (stiffness per global degree of freedom)
    spring: Tuple[float, float, float, float, float, float] = (0.0,) * 6
    # Optional coupled spring: full symmetric 6x6 stiffness matrix in global axes
    # (rows/columns UX, UY, UZ, RX, RY, RZ), added to `spring`. (Coupled joint springs.)
    spring_coupled: Optional[Tuple[Tuple[float, ...], ...]] = None
    # Mass added at the node (force s2 / length, for example tonnes with kN-m), the same along X, Y and Z
    mass: float = 0.0
    # Joint pattern -> value at the node (step 13.18); a pattern without an entry has the value 0 here, and
    # the node takes the value between its neighbours when it comes to lie on a divided object
    patterns: Dict[str, float] = field(default_factory=dict)

    @property
    def xyz(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


def _mass(node: str, mass: float) -> float:
    mass = float(mass)
    if not (math.isfinite(mass) and mass >= 0.0):
        raise ValueError(f"Node '{node}': the mass must be >= 0, got {mass}")
    return mass


def _coupled_spring(node: str, k) -> Optional[Tuple[Tuple[float, ...], ...]]:
    """Check a coupled 6x6 spring matrix (symmetric, finite) and return it as a tuple of tuples."""
    if k is None:
        return None
    rows = tuple(tuple(float(v) for v in r) for r in k)
    if len(rows) != 6 or any(len(r) != 6 for r in rows):
        raise ValueError(f"Node '{node}': the coupled spring must be a 6x6 matrix")
    for i in range(6):
        for j in range(6):
            if not math.isfinite(rows[i][j]):
                raise ValueError(f"Node '{node}': the coupled spring has a non-finite term")
            if abs(rows[i][j] - rows[j][i]) > 1e-12 * max(abs(rows[i][j]), abs(rows[j][i]), 1e-300):
                raise ValueError(f"Node '{node}': the coupled spring matrix is not symmetric "
                                 f"(term {i + 1},{j + 1})")
    return rows


def _frame_modifiers(frame: str, mods) -> Tuple[float, ...]:
    if mods is None:
        return (1.0,) * 8
    vals = tuple(float(v) for v in mods)
    if len(vals) != 8:
        raise ValueError(f"Frame '{frame}': 8 property modifiers are needed "
                         "(A, As2, As3, J, I2, I3, mass, weight)")
    for n, v in zip(FRAME_MODIFIER_NAMES, vals):
        if not (math.isfinite(v) and v >= 0.0):
            raise ValueError(f"Frame '{frame}': modifier {n} must be >= 0, got {v}")
    for n, v in zip(FRAME_MODIFIER_NAMES[:6], vals[:6]):
        if v == 0.0 and n in ("A", "J", "I2", "I3"):
            raise ValueError(f"Frame '{frame}': modifier {n} must be > 0")
    return vals


def _property_set(kind: str, name: str, values) -> tuple:
    """Checked values of a named property set, see Model.property_sets."""
    who = f"Property set '{name}'"
    if kind == "frame_releases":
        ends = tuple(tuple(e) for e in values)
        if len(ends) != 2 or any(len(e) != 6 or not all(isinstance(v, bool) for v in e) for e in ends):
            raise ValueError(f"{who}: 6 values True or False are needed for each of the two ends (P, V2, V3, T, M2, M3)")
        return ends
    try:
        return (_frame_modifiers if kind == "frame_modifiers" else _shell_modifiers)(name, values)
    except ValueError as exc:
        raise ValueError(f"{who}: {str(exc).split(': ', 1)[-1]}") from None


FIXED = (True,) * 6
PINNED = (True, True, True, False, False, False)
ROLLER_Z = (False, False, True, False, False, False)
FREE = (False,) * 6


@dataclass
class Frame:
    """Frame element (beam/column) connecting node i and node j.

    angle: rotation of the local axes about axis 1 (degrees).
    release_i/j: end releases at the two ends, order P, V2, V3, T, M2, M3.
    """

    name: str
    node_i: str
    node_j: str
    section: str
    angle: float = 0.0
    release_i: Tuple[bool, bool, bool, bool, bool, bool] = (False,) * 6
    release_j: Tuple[bool, bool, bool, bool, bool, bool] = (False,) * 6
    # Property modifiers, order:
    # A, As2, As3, J, I2, I3, mass, weight (multipliers of the section values)
    modifiers: Tuple[float, float, float, float, float, float, float, float] = (1.0,) * 8
    # Tension / compression force limits, magnitudes >= 0 or
    # None for no limit; used in nonlinear static cases only (step 9.2b)
    limit_compression: Optional[float] = None
    limit_tension: Optional[float] = None
    # End joined over its depth to the wall it frames into, in the plane of the wall (rafistruct/wall.py)
    wall_i: bool = False
    wall_j: bool = False
    # End length offsets: distance from the node to the face of the
    # support at end i / j, and the rigid zone factor 0..1, the part of each offset that is rigid for bending
    # and shear. See rafistruct/offsets.py
    offset_i: float = 0.0
    offset_j: float = 0.0
    rigid_zone: float = 0.0

    @property
    def has_offsets(self) -> bool:
        return self.offset_i > 0.0 or self.offset_j > 0.0


FRAME_MODIFIER_NAMES = ("A", "As2", "As3", "J", "I2", "I3", "mass", "weight")

MEMBER_TYPES = ("beam", "column")
WARPING = ("auto", "free", "fixed")
LOAD_FLANGES = ("top", "bottom")


@dataclass
class FrameDesign:
    """Design data of one frame object for the member checks of step 3 (design
    overwrites). Each frame object is one design member.

    member_type: "beam" or "column" (None = not given; the design module decides or refuses).
    k_major, k_minor: effective length factors for buckling about axis 3 (major) and axis 2 (minor).
    l_major, l_minor, l_ltb: unbraced length ratios (fraction of the frame length) for buckling
    about axis 3, axis 2 and for lateral-torsional buckling.
    k_ltb: effective length factor for lateral-torsional buckling.
    C1 (EN 1993-1-1 Mcr) and Cb (AISC 360-22 F1): moment diagram factors; None = computed by the
    design module from the moment diagram.
    ltb_restrained: True when the compression flange is continuously restrained against lateral
    movement and twist over the whole member (a laterally restrained beam): lateral-torsional
    buckling is then not checked and the result says so. Default False (checked).
    braced_major, braced_minor: True when the member is known to be braced against sway for
    buckling about axis 3 (major) or axis 2 (minor), so that a sway buckling mode is excluded.
    Default False (not known): EN 1993-1-1 Annex B then takes Cmy or Cmz at least 0.9, the
    sway-mode value of Table B.3.
    warping_i, warping_j: warping of the flanges at end i and end j of a steel I-section under torsion:
    "free", "fixed" (prevented, for example by a rigid connection of both flanges) or "auto" (not known:
    the checks use the less favourable of the two; default).
    Only for TCVN 5575:2024: gamma_c, the working condition factor (Table 1); ltb_load_flange, the flange on which
    the loads act in the stability check of a beam, "top" (+2 side, unfavourable, default) or "bottom"; psi_b, the
    factor psi of Annex F (None = from the moment diagram with Table F.1).
    phi_ef: effective creep ratio of a concrete column, EN 1992-1-1 5.8.4 (final creep coefficient times the
    share of the first order moment that is quasi-permanent); None = not given.
    compatibility_torsion: True when the torsion of a concrete member comes only from compatibility and the
    structure does not need it to stand (EN 1992-1-1 6.3.1(2)): the checks then leave it out and say so (ACI 318-19
    does not allow this and does not use it).
    Only for concrete columns to ACI CODE-318-19: delta_s_major, delta_s_minor, the moment magnifier of the storey for
    sway about axis 3 and axis 2 (6.6.4.6.2; 1 when the analysis has the P-Delta effect of the sway; None = not given);
    beta_dns, the sustained share of the axial force (6.6.4.4.4; None = 1, the unfavourable limit).
    Only for concrete columns to TCVN 5574:2018: long_term_share, the ratio ML1 / ML of (48), the share of the moment about
    the tension steel that comes from permanent and long-term loads (None = 1, the unfavourable limit).
    """

    k_major: float = 1.0
    k_minor: float = 1.0
    k_ltb: float = 1.0
    l_major: float = 1.0
    l_minor: float = 1.0
    l_ltb: float = 1.0
    member_type: Optional[str] = None
    C1: Optional[float] = None
    Cb: Optional[float] = None
    ltb_restrained: bool = False
    braced_major: bool = False
    braced_minor: bool = False
    warping_i: str = "auto"
    warping_j: str = "auto"
    gamma_c: float = 1.0
    ltb_load_flange: str = "top"
    psi_b: Optional[float] = None
    phi_ef: Optional[float] = None
    compatibility_torsion: bool = False
    delta_s_major: Optional[float] = None
    delta_s_minor: Optional[float] = None
    beta_dns: Optional[float] = None
    long_term_share: Optional[float] = None

    def check(self, frame: str) -> "FrameDesign":
        who = f"Frame '{frame}' design data"
        for k in ("ltb_restrained", "braced_major", "braced_minor", "compatibility_torsion"):
            if not isinstance(getattr(self, k), bool):
                raise ValueError(f"{who}: {k} must be True or False, got {getattr(self, k)!r}")
        if self.member_type is not None and self.member_type not in MEMBER_TYPES:
            raise ValueError(f"{who}: member_type '{self.member_type}' is not one of {MEMBER_TYPES}")
        for k in ("warping_i", "warping_j"):
            if getattr(self, k) not in WARPING:
                raise ValueError(f"{who}: {k} '{getattr(self, k)}' is not one of {WARPING}")
        if self.ltb_load_flange not in LOAD_FLANGES:
            raise ValueError(f"{who}: ltb_load_flange '{self.ltb_load_flange}' is not one of {LOAD_FLANGES}")
        for k in ("k_major", "k_minor", "k_ltb", "l_major", "l_minor", "l_ltb", "gamma_c"):
            v = _positive_or_none(who, k, getattr(self, k))
            if v is None:
                raise ValueError(f"{who}: {k} is required")
            setattr(self, k, v)
        for k in ("C1", "Cb", "psi_b"):
            setattr(self, k, _positive_or_none(who, k, getattr(self, k)))
        if self.phi_ef is not None:
            v = float(self.phi_ef)
            if not (math.isfinite(v) and v >= 0.0):
                raise ValueError(f"{who}: phi_ef must be a number >= 0, got {self.phi_ef}")
            self.phi_ef = v
        for k, low, high in (("delta_s_major", 1.0, math.inf), ("delta_s_minor", 1.0, math.inf), ("beta_dns", 0.0, 1.0),
                             ("long_term_share", 0.0, 1.0)):
            if getattr(self, k) is not None:
                v = float(getattr(self, k))
                if not (math.isfinite(v) and low <= v <= high):
                    raise ValueError(f"{who}: {k} must be {'at least 1' if low else 'between 0 and 1'}, got {getattr(self, k)}")
                setattr(self, k, v)
        return self


@dataclass
class ShellSection:
    """Homogeneous shell section (slab, wall)."""

    name: str
    material: str
    thickness: float
    # "thin": DKQ bending, Kirchhoff plate without shear deformation;
    # "thick": MITC4 bending with transverse shear (Mindlin plate)
    shell_type: str = "thin"


SHELL_TYPES = ("thin", "thick")


@dataclass
class Shell:
    """Four-node shell element. Nodes go around the element; the normal
    (axis 3) follows the right-hand rule."""

    name: str
    nodes: Tuple[str, str, str, str]
    section: str
    # Property modifiers, order SHELL_MODIFIER_NAMES (multipliers of the
    # membrane, bending and transverse shear stiffness in local axes 1 and 2, of the mass and of the weight)
    modifiers: Tuple[float, ...] = (1.0,) * 10
    # rotation of local axes 1 and 2 about axis 3 (degrees)
    angle: float = 0.0


SHELL_MODIFIER_NAMES = ("f11", "f22", "f12", "m11", "m22", "m12", "v13", "v23", "mass", "weight")


def _shell_modifiers(shell: str, mods) -> Tuple[float, ...]:
    if mods is None:
        return (1.0,) * 10
    vals = tuple(float(v) for v in mods)
    if len(vals) != 10:
        raise ValueError(f"Shell '{shell}': 10 property modifiers are needed ({', '.join(SHELL_MODIFIER_NAMES)})")
    for n, v in zip(SHELL_MODIFIER_NAMES, vals):
        if not (math.isfinite(v) and v >= 0.0):
            raise ValueError(f"Shell '{shell}': modifier {n} must be >= 0, got {v}")
        if v == 0.0 and n not in ("mass", "weight"):
            raise ValueError(f"Shell '{shell}': modifier {n} must be > 0 (use a small value such as 0.001)")
    return vals


def _shell_angle(shell: str, angle: float) -> float:
    a = float(angle)
    if not math.isfinite(a):
        raise ValueError(f"Shell '{shell}': the local axis angle must be a finite number, got {angle}")
    return a


SPRING_DIRECTIONS_FRAME = ("1", "2", "3", "X", "Y", "Z")
SPRING_DIRECTIONS_SHELL = ("1", "2", "3", "X", "Y", "Z")


@dataclass
class FrameLineSpring:
    """Linear spring distributed along a frame element (simple spring resisting tension and compression).

    direction: "1", "2", "3" (frame local axes) or "X", "Y", "Z" (global).
    stiffness: force / length / length (for example kN/m/m).

    The distributed spring is converted to equivalent joint springs at the
    element's joints using the tributary length (L/2 at each end). Divide the frame into
    shorter elements to represent a beam on an elastic foundation accurately.
    """

    frame: str
    direction: str
    stiffness: float


@dataclass
class ShellAreaSpring:
    """Linear spring distributed over a shell element (simple spring resisting tension and compression), for example a Winkler foundation.

    direction: "1", "2", "3" (shell local axes; "3" is the normal) or "X", "Y", "Z" (global).
    stiffness: force / length / area (for example kN/m/m2, the modulus of subgrade reaction).

    The distributed spring is converted to equivalent joint springs at the
    element's corner joints using the tributary area of each corner (the integral of the
    bilinear shape function of the corner over the element, which is A/4 for a parallelogram).
    """

    shell: str
    direction: str
    stiffness: float


LINK_KINDS = ("linear", "gap", "hook", "multilinear_elastic")
LINK_DOF_NAMES = ("U1", "U2", "U3", "R1", "R2", "R3")


@dataclass
class LinkProperty:
    """Link / support property.

    kind: "linear", "gap", "hook" or "multilinear_elastic". Other nonlinear link types (plastic, dampers, isolators): later.
    dofs: active degrees of freedom U1, U2, U3, R1, R2, R3 (link local axes); an inactive
    degree of freedom carries no force.
    ke: effective stiffness per degree of freedom (force/length for U, moment/radian for R).
    ce: effective damping per degree of freedom; kept for the exchange of files, not used
    (the response spectrum analysis has one damping ratio for the whole model).
    fixed: rigid degrees of freedom; not supported yet (raises ValueError), give a large ke.
    dj2, dj3: distance from joint j to the U2 / U3 shear spring (length units).
    nonlinear: degrees of freedom with nonlinear behaviour (gap / hook only).
    Linear load cases use ke for every degree of freedom; nonlinear load cases use, for a
    nonlinear degree of freedom, only the gap / hook law with stiffness k and opening dis
    (CSI Analysis Reference Manual, "The Link/Support Element - Basic", "Gap Property" and
    "Hook Property"):
        gap:  f = k (d + dis) if d + dis < 0, else 0   (compression only, opens by dis)
        hook: f = k (d - dis) if d - dis > 0, else 0   (tension only, slack dis)
    curves: multilinear elastic only: force-deformation points ((d, f), ...) per nonlinear degree
    of freedom, deformations strictly increasing, one point at the origin (0, 0). Loading and
    unloading follow the same curve (CSI Analysis Reference Manual, "Multi-Linear Elasticity
    Property"). Beyond the first / last point the end segment is extended (assumption; keep
    deformations inside the curve).
    """

    name: str
    dofs: Tuple[bool, bool, bool, bool, bool, bool] = (True, False, False, False, False, False)
    ke: Tuple[float, float, float, float, float, float] = (0.0,) * 6
    ce: Tuple[float, float, float, float, float, float] = (0.0,) * 6
    dj2: float = 0.0
    dj3: float = 0.0
    kind: str = "linear"
    fixed: Tuple[bool, bool, bool, bool, bool, bool] = (False,) * 6
    nonlinear: Tuple[bool, bool, bool, bool, bool, bool] = (False,) * 6
    k: Tuple[float, float, float, float, float, float] = (0.0,) * 6
    dis: Tuple[float, float, float, float, float, float] = (0.0,) * 6
    curves: Tuple[Tuple[Tuple[float, float], ...], ...] = ((),) * 6

    def check(self) -> "LinkProperty":
        who = f"Link property '{self.name}'"
        if self.kind not in LINK_KINDS:
            raise ValueError(f"{who}: kind '{self.kind}' is not supported (supported: {LINK_KINDS})")
        for fld in ("dofs", "ke", "ce", "fixed", "nonlinear", "k", "dis"):
            v = tuple(getattr(self, fld))
            if len(v) != 6:
                raise ValueError(f"{who}: {fld} needs 6 values (U1, U2, U3, R1, R2, R3)")
            setattr(self, fld, tuple(bool(x) for x in v) if fld in ("dofs", "fixed", "nonlinear")
                    else tuple(float(x) for x in v))
        for n, active, nl, k, d in zip(LINK_DOF_NAMES, self.dofs, self.nonlinear, self.k, self.dis):
            if nl and self.kind == "linear":
                raise ValueError(f"{who}: a linear link cannot have nonlinear degrees of freedom "
                                 f"({n})")
            if nl and not active:
                raise ValueError(f"{who}: nonlinear degree of freedom {n} is not active")
            if not (math.isfinite(k) and k >= 0.0):
                raise ValueError(f"{who}: nonlinear stiffness k for {n} must be >= 0, got {k}")
            if not (math.isfinite(d) and d >= 0.0):
                raise ValueError(f"{who}: opening dis for {n} must be >= 0, got {d}")
        curves = tuple(self.curves)
        if len(curves) != 6:
            raise ValueError(f"{who}: curves needs 6 entries (U1, U2, U3, R1, R2, R3)")
        norm = []
        for n, nl, pts in zip(LINK_DOF_NAMES, self.nonlinear, curves):
            pts = tuple((float(a), float(b)) for a, b in pts)
            if pts and not (self.kind == "multilinear_elastic" and nl):
                raise ValueError(f"{who}: a force-deformation curve for {n} is only used by a "
                                 "nonlinear degree of freedom of a multilinear_elastic link")
            if self.kind == "multilinear_elastic" and nl:
                if len(pts) < 2:
                    raise ValueError(f"{who}: the curve for {n} needs at least 2 points")
                if not all(math.isfinite(a) and math.isfinite(b) for a, b in pts):
                    raise ValueError(f"{who}: the curve for {n} has a non-finite value")
                if any(b[0] <= a[0] for a, b in zip(pts, pts[1:])):
                    raise ValueError(f"{who}: curve deformations for {n} must be strictly "
                                     "increasing")
                if (0.0, 0.0) not in pts:
                    raise ValueError(f"{who}: the curve for {n} must contain the origin (0, 0)")
            norm.append(pts)
        self.curves = tuple(norm)
        for n, active, k, c in zip(LINK_DOF_NAMES, self.dofs, self.ke, self.ce):
            if not (math.isfinite(k) and k >= 0.0):
                raise ValueError(f"{who}: ke for {n} must be >= 0, got {k}")
            if not (math.isfinite(c) and c >= 0.0):
                raise ValueError(f"{who}: ce for {n} must be >= 0, got {c}")
        for n, active, fx in zip(LINK_DOF_NAMES, self.dofs, self.fixed):
            if active and fx:
                raise ValueError(f"{who}: fixed (rigid) degree of freedom {n} is not supported yet; "
                                 "give a large stiffness instead")
        for n in ("dj2", "dj3"):
            v = float(getattr(self, n))
            if not (math.isfinite(v) and v >= 0.0):
                raise ValueError(f"{who}: {n} must be >= 0, got {v}")
            setattr(self, n, v)
        return self

    def stiffness(self) -> Tuple[float, ...]:
        """The six spring stiffnesses used by the analysis (0 for inactive degrees of freedom)."""
        return tuple(k if a else 0.0 for a, k in zip(self.dofs, self.ke))


@dataclass
class Link:
    """Link object. Two-joint link from node_i to node_j, or one-joint
    (grounded) link when node_j is None: it connects node_i to the ground (one joint). In the element formulation the ground is the
    i end and the joint the j end (see rafistruct.link).

    angle: rotation of local axes 2 and 3 about axis 1 (degrees), as for frames.
    """

    name: str
    node_i: str
    node_j: Optional[str]
    prop: str
    angle: float = 0.0


GROUP_KINDS = ("nodes", "frames", "shells", "links")


@dataclass
class Group:
    """Named set of objects. Groups
    only organise the model (selection, display, files); they do not change the analysis.
    The group "ALL" (every object) is implicit and cannot be defined."""

    name: str
    nodes: Tuple[str, ...] = ()
    frames: Tuple[str, ...] = ()
    shells: Tuple[str, ...] = ()
    links: Tuple[str, ...] = ()

    def members(self) -> List[Tuple[str, str]]:
        """(kind, name) pairs, kind one of "node", "frame", "shell", "link"."""
        return [(k[:-1], n) for k in GROUP_KINDS for n in getattr(self, k)]


@dataclass
class Diaphragm:
    """Rigid floor: its nodes, all at one elevation,
    move in plan and turn about the vertical axis as one rigid plate. Vertical displacements and the other
    rotations stay free."""

    name: str
    nodes: Tuple[str, ...] = ()


CONSTRAINT_KINDS = ("body", "diaphragm", "plate", "rod", "beam", "equal", "local", "weld", "line")
CONSTRAINT_AXES = ("X", "Y", "Z", "Auto")
AXIS_KINDS = ("diaphragm", "plate", "rod", "beam")      # defined by an axis; the others by the DOFs


@dataclass
class Constraint:
    """Joint constraint, see rafistruct/constraints.py. A Diaphragm about Z with all its
    nodes at one elevation is a rigid floor and is kept as Diaphragm: only those count as floors for the storey drifts and
    the accidental torsion.

    kind: one of CONSTRAINT_KINDS. axis: of the kinds AXIS_KINDS, one of CONSTRAINT_AXES: normal of a Diaphragm or Plate, direction
    of a Rod or Beam. dofs: UX, UY, UZ, RX, RY, RZ held by the other kinds. tolerance: of a Weld, a length."""

    name: str
    kind: str
    nodes: Tuple[str, ...] = ()
    axis: str = "Z"
    dofs: Tuple[bool, ...] = (True,) * 6
    tolerance: float = 0.0


# ---------------------------------------------------------------------------
# Loads
# ---------------------------------------------------------------------------
@dataclass
class NodalLoad:
    node: str
    # FX, FY, FZ, MX, MY, MZ in global axes
    values: Tuple[float, float, float, float, float, float]


@dataclass
class FrameDistributedLoad:
    """Distributed load on the segment [start, end] of the element: uniform, or trapezoidal with
    ``value`` at start and ``value_end`` at end (None: uniform).

    direction: "1", "2", "3" (local axes), "X", "Y", "Z" (global),
    or "Gravity" (= -Z). Loads in global directions act on the true length
    of the element (not projected).
    start, end: relative distances 0..1 if relative=True.
    """

    frame: str
    direction: str
    value: float
    start: float = 0.0
    end: float = 1.0
    relative: bool = True
    value_end: Optional[float] = None

    @property
    def varies(self) -> bool:
        return self.value_end is not None and self.value_end != self.value

    @property
    def end_value(self) -> float:
        return self.value if self.value_end is None else self.value_end


@dataclass
class FramePointLoad:
    frame: str
    direction: str
    value: float
    position: float = 0.5
    relative: bool = True
    moment: bool = False  # True: concentrated moment about the direction axis


@dataclass
class ShellUniformLoad:
    """Uniform load on the shell surface (force / area).

    direction: "1", "2", "3" (local axes; "3" is the normal, positive along +3), "X", "Y", "Z",
    or "Gravity" (= -Z, positive value points down).
    """

    shell: str
    direction: str
    value: float


SHELL_FACES = ("top", "bottom")


@dataclass
class ShellPressureLoad:
    """Pressure on a face of a shell, force / area.

    face: "top" (the +3 side) or "bottom" (the -3 side). A positive value presses on the face, so on the
    top it acts along -3 and on the bottom along +3. pattern: joint pattern; the pressure at each corner is
    then value times the pattern value of the node, bilinear in between. None = uniform.
    """

    shell: str
    face: str
    value: float
    pattern: Optional[str] = None

    @property
    def along_3(self) -> float:
        """Load per area along local axis 3, before the pattern."""
        return self.value if self.face == "bottom" else -self.value


@dataclass
class FrameTemperatureLoad:
    """Temperature change of a frame.

    uniform: change of the whole section. gradient_2, gradient_3: change per unit length along
    local axis 2 / 3, zero at the centroid; positive = warmer on the +2 / +3 side. pattern: joint pattern that
    multiplies the three values, linear between the ends (None = constant).
    """

    frame: str
    uniform: float = 0.0
    gradient_2: float = 0.0
    gradient_3: float = 0.0
    pattern: Optional[str] = None


@dataclass
class ShellTemperatureLoad:
    """Temperature change of a shell. uniform: change of the whole thickness. gradient: change per unit
    length along local axis 3, zero at mid-thickness; positive = warmer on the +3 face. pattern: joint pattern
    that multiplies both values, bilinear between the corners (None = constant)."""

    shell: str
    uniform: float = 0.0
    gradient: float = 0.0
    pattern: Optional[str] = None


@dataclass
class GroundDisplacement:
    """Imposed displacement of the ground at a restrained node (support settlement), global axes.

    values: UX, UY, UZ, RX, RY, RZ in global axes. A value is only allowed on a restrained degree
    of freedom; ground displacement at the ground end of a spring is not supported.
    """

    node: str
    values: Tuple[float, float, float, float, float, float]


ACTION_TYPES = ("permanent", "long_term", "short_term", "special")


@dataclass
class LoadAction:
    """What a load case is in TCVN 2737:2023, for the combination generator (``combinations_tcvn2737.py``).

    type: "permanent" G (5.3), "long_term" QL (5.4), "short_term" Qt (5.5) or "special" A (5.6).
    gamma_f: load factor (reliability factor of the load); for a special load it multiplies the load
    of the case, 1.0 when the case already holds the design value Ad.
    gamma_fav: factor of a permanent load that acts favourably (7.3).
    group: cases with the same group name are alternatives of one load, of which at most one acts at a
    time (6.6a), for example the wind directions; None = a load of its own.
    reduced: ratio of the reduced value of a short-term load to its full value (4.1, 8.3.3, 8.5.4);
    None = the load has no reduced value.
    """

    type: str
    gamma_f: float
    gamma_fav: float = 0.9
    group: Optional[str] = None
    reduced: Optional[float] = None

    def check(self, case: str) -> "LoadAction":
        who = f"Load case '{case}' action"
        if self.type not in ACTION_TYPES:
            raise ValueError(f"{who}: type '{self.type}' is not one of {ACTION_TYPES}")
        for k in ("gamma_f", "gamma_fav"):
            v = _positive_or_none(who, k, getattr(self, k))
            if v is None:
                raise ValueError(f"{who}: {k} is required")
            setattr(self, k, v)
        self.group = (self.group or "").strip() or None
        if self.group is not None and self.type == "permanent":
            raise ValueError(f"{who}: a permanent load cannot be in a group of alternatives")
        self.reduced = _positive_or_none(who, "reduced", self.reduced)
        if self.reduced is not None and (self.type != "short_term" or self.reduced > 1.0):
            raise ValueError(f"{who}: only a short-term load has a reduced value, between 0 and 1 of the full value")
        return self


def _alternatives(who: str, action, permanent: str) -> None:
    action.group = (action.group or "").strip() or None
    if action.group is not None and action.type == permanent:
        raise ValueError(f"{who}: a permanent load cannot be in a group of alternatives")


EN1990_TYPES = ("permanent", "imposed", "roof", "snow", "wind", "other")


@dataclass
class ActionEN1990:
    """What a load case is in EN 1990:2002+A1, for the combination generator (``combinations_en1990.py``).

    type: "permanent" G, or a variable action Q: "imposed", "roof" (imposed load on a roof, category H), "snow", "wind", "other".
    psi0, psi1, psi2: factors for the combination, frequent and quasi-permanent value (Table A1.1), only for variable actions.
    group: cases with the same group name are alternatives of one load, of which at most one acts at a time, for example
    the wind directions; None = a load of its own.
    """

    type: str
    psi0: float = 1.0
    psi1: float = 1.0
    psi2: float = 1.0
    group: Optional[str] = None

    def check(self, case: str) -> "ActionEN1990":
        who = f"Load case '{case}' action (EN 1990)"
        if self.type not in EN1990_TYPES:
            raise ValueError(f"{who}: type '{self.type}' is not one of {EN1990_TYPES}")
        for k in ("psi0", "psi1", "psi2"):
            v = getattr(self, k)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 <= v <= 1.0:
                raise ValueError(f"{who}: {k} must be between 0 and 1, got {v}")
            setattr(self, k, float(v))
        _alternatives(who, self, "permanent")
        return self


ASCE7_TYPES = ("dead", "live", "roof_live", "snow", "rain", "wind")


@dataclass
class ActionASCE7:
    """What a load case is in ASCE/SEI 7-16, for the combination generator (``combinations_asce7.py``).

    type: "dead" D, "live" L, "roof_live" Lr, "snow" S, "rain" R or "wind" W (strength level).
    group: as in ActionEN1990.
    live_factor: factor on L in combinations 3 and 4 of 2.3.1: 1.0, or 0.5 where Exception 1 allows it.
    """

    type: str
    group: Optional[str] = None
    live_factor: float = 1.0

    def check(self, case: str) -> "ActionASCE7":
        who = f"Load case '{case}' action (ASCE 7)"
        if self.type not in ASCE7_TYPES:
            raise ValueError(f"{who}: type '{self.type}' is not one of {ASCE7_TYPES}")
        if self.live_factor not in (0.5, 1.0) or (self.type != "live" and self.live_factor != 1.0):
            raise ValueError(f"{who}: live_factor is 1.0, or 0.5 for a live load (ASCE 7-16 2.3.1 Exception 1), got {self.live_factor}")
        self.live_factor = float(self.live_factor)
        _alternatives(who, self, "dead")
        return self


PATTERN_RESTRICTIONS = ("none", "no_negative", "no_positive")
CASE_ANALYSES = ("linear", "nonlinear_static")
CASE_GEOMETRY = ("none", "p_delta", "large")


@dataclass
class LoadCase:
    """Load case.

    analysis: "linear" (linear static) or "nonlinear_static" (gap / hook / multilinear links, frame tension / compression limits).
    Nonlinear only:
    initial_case: None (start unstressed) or the name of another nonlinear static case whose
    final state this case continues from; the loads of this case are
    added to the loads already acting.
    n_steps: equal load steps (halved automatically when a step does not converge).
    max_iter: Newton-Raphson iterations per step.
    tol: convergence tolerance, relative unbalanced force (norm of the residual / norm of the
    applied forces).
    geometry: "none", "p_delta" or "large" (geometric stiffness of the frames from their axial forces, step 9.3a; "P-Delta
    plus Large Displacements", co-rotational frames, step 9.3b).
    action: type and load factors for the combination generator to TCVN 2737:2023, see LoadAction;
    None = not given. The analysis does not use it.
    action_en1990, action_asce7: the same for EN 1990 (ActionEN1990) and ASCE 7-16 (ActionASCE7).
    """

    name: str
    self_weight: float = 0.0  # self-weight multiplier (along -Z)
    nodal: List[NodalLoad] = field(default_factory=list)
    distributed: List[FrameDistributedLoad] = field(default_factory=list)
    point: List[FramePointLoad] = field(default_factory=list)
    shell: List[ShellUniformLoad] = field(default_factory=list)
    ground: List["GroundDisplacement"] = field(default_factory=list)
    analysis: str = "linear"
    initial_case: Optional[str] = None
    n_steps: int = 10
    max_iter: int = 50
    tol: float = 1e-10
    geometry: str = "none"
    frame_temperature: List[FrameTemperatureLoad] = field(default_factory=list)
    shell_temperature: List[ShellTemperatureLoad] = field(default_factory=list)
    shell_pressure: List[ShellPressureLoad] = field(default_factory=list)
    action: Optional[LoadAction] = None
    action_en1990: Optional[ActionEN1990] = None
    action_asce7: Optional[ActionASCE7] = None

    def check(self) -> "LoadCase":
        who = f"Load case '{self.name}'"
        if self.analysis not in CASE_ANALYSES:
            raise ValueError(f"{who}: analysis '{self.analysis}' is not one of {CASE_ANALYSES}")
        if self.analysis == "linear" and self.initial_case is not None:
            raise ValueError(f"{who}: only a nonlinear case can start from an initial case")
        if self.initial_case == self.name:
            raise ValueError(f"{who}: cannot start from itself")
        self.n_steps, self.max_iter = int(self.n_steps), int(self.max_iter)
        if self.n_steps < 1 or self.max_iter < 1:
            raise ValueError(f"{who}: n_steps and max_iter must be >= 1")
        self.tol = float(self.tol)
        if not (math.isfinite(self.tol) and 0.0 < self.tol < 1.0):
            raise ValueError(f"{who}: tol must be between 0 and 1, got {self.tol}")
        if self.geometry not in CASE_GEOMETRY:
            raise ValueError(f"{who}: geometry '{self.geometry}' is not one of {CASE_GEOMETRY}")
        if self.geometry != "none" and self.analysis != "nonlinear_static":
            what = "P-Delta" if self.geometry == "p_delta" else "Large displacements"
            raise ValueError(f"{who}: {what} needs a nonlinear static case")
        return self


DESIGN_BASES = ("EN1990", "ASCE7", "TCVN2737")


@dataclass
class Combination:
    """Load combination.

    kind = "linear": linear sum.  kind = "envelope": max/min.
    factors: load case name (or another combination) -> factor.
    basis: design basis of the load factors, "EN1990", "ASCE7" or "TCVN2737" (None = not for design).
    The member checks only use combinations whose basis matches the code (EN 1990 with the
    Eurocodes, ASCE 7 with AISC 360 / ACI 318, TCVN 2737 with TCVN 5575), so load and resistance factors are never mixed.
    """

    name: str
    factors: Dict[str, float]
    kind: str = "linear"
    basis: Optional[str] = None


@dataclass
class MassSource:
    """Masses for the free vibration.

    elements: the weight of the frames and shells (with their mass modifiers) divided by g, and the masses of the nodes.
    loads: load case -> factor; the downward loads of these cases divided by g, for example {"DEAD": 1.0, "LIVE": 0.3}.
    """

    elements: bool = True
    loads: Dict[str, float] = field(default_factory=dict)


N_MODES = 12            # default number of modes of the free vibration
SPECTRUM_DIRECTIONS = ("X", "Y", "Z")
MODAL_RULES = ("CQC", "SRSS")
DIRECTIONAL_RULES = ("SRSS", "100+30")
NONSTRUCTURAL = ("brittle", "ductile", "none")       # TCVN 9386-1:2025 4.4.3.2(1) a), b), c)


@dataclass
class SpectrumCase:
    """Response spectrum case. Its results are the largest absolute values, given as (max, min) = (+E, -E).

    spectra: direction "X", "Y", "Z" -> (name of a spectrum, factor).
    modal: "CQC" or "SRSS"; damping: damping ratio of the CQC rule.
    directional: "SRSS", or "100+30": 100% of one direction and 30% of the others, the largest of all.
    eccentricity: accidental eccentricity of the rigid floors / floor dimension (TCVN 9386-1:2025 4.3.2: 0.05); 0: none.
    For the storey drifts (storey_drift.py): qd: displacement behaviour factor of 4.3.4, None: q of the spectrum; nu: reduction
    factor of 4.4.3.2(2), 0.5 for the consequence classes C1 and C2, 0.4 for C3; nonstructural: "brittle", "ductile" or "none",
    the elements of 4.4.3.2(1).
    """

    name: str
    spectra: Dict[str, Tuple[str, float]]
    modal: str = "CQC"
    damping: float = 0.05
    directional: str = "SRSS"
    eccentricity: float = 0.05
    qd: Optional[float] = None
    nu: float = 0.5
    nonstructural: str = "brittle"

    def check(self) -> "SpectrumCase":
        who = f"Response spectrum case '{self.name}'"
        if not self.spectra:
            raise ValueError(f"{who}: give a spectrum for at least one direction")
        for d in self.spectra:
            if d not in SPECTRUM_DIRECTIONS:
                raise ValueError(f"{who}: direction '{d}' is not one of {SPECTRUM_DIRECTIONS}")
        self.spectra = {d: (str(self.spectra[d][0]), float(self.spectra[d][1])) for d in SPECTRUM_DIRECTIONS if d in self.spectra}
        for d, (_, f) in self.spectra.items():
            if not (math.isfinite(f) and f > 0.0):
                raise ValueError(f"{who}: the factor of direction {d} must be > 0, got {f}")
        if self.modal not in MODAL_RULES:
            raise ValueError(f"{who}: modal combination '{self.modal}' is not one of {MODAL_RULES}")
        if self.directional not in DIRECTIONAL_RULES:
            raise ValueError(f"{who}: directional combination '{self.directional}' is not one of {DIRECTIONAL_RULES}")
        self.damping, self.eccentricity = float(self.damping), float(self.eccentricity)
        if not 0.0 < self.damping < 1.0:
            raise ValueError(f"{who}: the damping ratio must be between 0 and 1, got {self.damping:g}")
        if not 0.0 <= self.eccentricity < 1.0:
            raise ValueError(f"{who}: the eccentricity must be between 0 and 1, got {self.eccentricity:g}")
        self.qd, self.nu = None if self.qd is None else float(self.qd), float(self.nu)
        if self.qd is not None and not (math.isfinite(self.qd) and self.qd >= 1.0):
            raise ValueError(f"{who}: the displacement factor qd must be >= 1, got {self.qd:g}")
        if not 0.0 < self.nu <= 1.0:
            raise ValueError(f"{who}: the reduction factor nu must be > 0 and <= 1, got {self.nu:g}")
        if self.nonstructural not in NONSTRUCTURAL:
            raise ValueError(f"{who}: non-structural elements '{self.nonstructural}' is not one of {NONSTRUCTURAL}")
        return self


@dataclass
class ProjectInfo:
    """Texts for the title block of printed pages. The analysis does not use them."""
    project: str = ""
    client: str = ""
    part: str = ""          # part of the works
    designed_by: str = ""
    checked_by: str = ""


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
PROPERTY_SETS = ("frame_modifiers", "shell_modifiers", "frame_releases")


class Model:
    def __init__(self, name: str = "Model", units: Optional[str] = None):
        self.name = name
        self.units = units
        self.temperature_unit = "C"
        self.active_dofs = (True,) * 6
        self.project = ProjectInfo()
        # design data per frame object (step 3); frames without an entry use FrameDesign()
        self.frame_design: Dict[str, FrameDesign] = {}
        self.materials: Dict[str, Material] = {}
        self.sections: Dict[str, Section] = {}
        self.nonprismatic: Dict[str, NonprismaticSection] = {}      # sections that vary along the frame; names as in sections
        self.nodes: Dict[str, Node] = {}
        self.frames: Dict[str, Frame] = {}
        self.shell_sections: Dict[str, ShellSection] = {}
        self.shells: Dict[str, Shell] = {}
        self.load_cases: Dict[str, LoadCase] = {}
        self.combinations: Dict[str, Combination] = {}
        self.groups: Dict[str, Group] = {}
        self.diaphragms: Dict[str, Diaphragm] = {}
        self.constraints: Dict[str, Constraint] = {}        # joint constraints that are not rigid floors
        self.line_springs: List[FrameLineSpring] = []
        self.area_springs: List[ShellAreaSpring] = []
        self.link_properties: Dict[str, LinkProperty] = {}
        self.links: Dict[str, Link] = {}
        self.joint_patterns: Tuple[str, ...] = ()       # names; the values are at the nodes
        # named values to assign: kind -> name -> values. Frames and shells hold the
        # values themselves, so the sets have no effect on the analysis
        self.property_sets: Dict[str, Dict[str, tuple]] = {k: {} for k in PROPERTY_SETS}
        self.mass_source = MassSource()
        self.n_modes = N_MODES  # number of modes of the free vibration
        self.spectra: Dict[str, Spectrum] = {}
        self.spectrum_cases: Dict[str, SpectrumCase] = {}

    @property
    def units(self) -> Optional[str]:
        """Unit label "<force>-<length>", for example "kN-m"; None = not declared.
        The analysis does not use it; the design checks need it."""
        return self._units

    @units.setter
    def units(self, value: Optional[str]) -> None:
        self._units = check_units(value)

    @property
    def temperature_unit(self) -> str:
        """Unit of temperature changes and of the coefficients of thermal expansion, "C" or "F". It only decides which
        default coefficient a material without ``alpha`` gets."""
        return self._temperature_unit

    @temperature_unit.setter
    def temperature_unit(self, value: str) -> None:
        if value not in UNIT_TEMPERATURES:
            raise ValueError(f"Temperature unit '{value}' is not one of {UNIT_TEMPERATURES}")
        self._temperature_unit = value

    @property
    def active_dofs(self) -> Tuple[bool, ...]:
        """Degrees of freedom UX ... RZ that the analysis uses, for the whole structure (Set Analysis
        Options). The others are zero at every node; loads along them do nothing (the analysis warns)."""
        return self._active_dofs

    @active_dofs.setter
    def active_dofs(self, value: Sequence[bool]) -> None:
        value = tuple(bool(v) for v in value)
        if len(value) != 6 or not any(value):
            raise ValueError("active_dofs needs six values (UX, UY, UZ, RX, RY, RZ), at least one of them True")
        self._active_dofs = value

    def default_expansion(self, material: Material) -> Optional[float]:
        """``Material.thermal_expansion`` per degree of ``temperature_unit``: the default values of the Eurocodes are
        per degree Celsius, and a change of 1 degree F is 5/9 of that."""
        a = material.thermal_expansion
        if a is None or material.alpha is not None or self.temperature_unit == "C":
            return a
        return a * 5.0 / 9.0

    def set_frame_design(self, frame: str, design: Optional[FrameDesign] = None, **values) -> FrameDesign:
        """Assign design data to a frame: a FrameDesign, or field values changed from the current
        data (for example k_minor=0.7, l_ltb=0.5). set_frame_design(frame, None) with no values
        restores the defaults."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        if design is None:
            base = self.frame_design.get(frame, FrameDesign()) if values else FrameDesign()
            design = FrameDesign(**{**asdict(base), **values})
        elif values:
            raise ValueError(f"Frame '{frame}': give either a FrameDesign or field values, not both")
        self.frame_design[frame] = design.check(frame)
        return design

    def design_data(self, frame: str) -> FrameDesign:
        """Design data of a frame (defaults if none was assigned)."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        return self.frame_design.get(frame) or FrameDesign()

    # --- add objects ------------------------------------------------------
    def add_material(self, m: Material) -> Material:
        self.materials[m.name] = m
        return m

    def add_section(self, s: Section) -> Section:
        if s.material not in self.materials:
            raise KeyError(f"Section '{s.name}': material '{s.material}' does not exist")
        if s.name in self.nonprismatic:
            raise ValueError(f"Section '{s.name}': there is already a section with this name")
        self.sections[s.name] = s
        return s

    def add_nonprismatic(self, name: str, segments: Sequence) -> NonprismaticSection:
        """Section that varies along the frame, see ``rafistruct/nonprismatic.py``. segments: Segment objects or dicts."""
        s = NonprismaticSection(str(name), list(segments))
        nonprismatic.check(s, self.sections)
        self.nonprismatic[s.name] = s
        return s

    def frame_sections(self) -> List[str]:
        """Names of all sections a frame can have."""
        return [*self.sections, *self.nonprismatic]

    def section_material(self, section: str) -> str:
        """Material of a frame section, also of one that varies."""
        if section in self.nonprismatic:
            section = self.nonprismatic[section].segments[0].start
        return self.sections[section].material

    def add_node(self, name: str, x: float, y: float, z: float,
                 restraint: Sequence[bool] = FREE,
                 spring: Sequence[float] = (0.0,) * 6,
                 spring_coupled: Optional[Sequence[Sequence[float]]] = None, mass: float = 0.0) -> Node:
        n = Node(str(name), float(x), float(y), float(z), tuple(restraint), tuple(spring),
                 _coupled_spring(str(name), spring_coupled), _mass(str(name), mass))
        self.nodes[n.name] = n
        return n

    def set_node_mass(self, node: str, mass: float) -> None:
        """Mass added at a node (force s2 / length), the same along X, Y and Z."""
        node = str(node)
        if node not in self.nodes:
            raise KeyError(f"Node '{node}' does not exist")
        self.nodes[node].mass = _mass(node, mass)

    # --- named property sets (step 16.1) -----------------------------------
    def set_property_set(self, kind: str, name: str, values: Sequence) -> None:
        """Define or redefine a named set. kind "frame_modifiers", "shell_modifiers": the factors in the order of
        set_frame_modifiers, set_shell_modifiers; "frame_releases": (release_i, release_j)."""
        if kind not in PROPERTY_SETS:
            raise ValueError(f"Property set '{name}': kind '{kind}' is not one of {PROPERTY_SETS}")
        name = str(name).strip()
        if not name:
            raise ValueError("The property set needs a name")
        self.property_sets[kind][name] = _property_set(kind, name, values)

    # --- joint patterns (step 13.18) ---------------------------------------
    def add_joint_pattern(self, name: str) -> str:
        """A value at every node that multiplies loads, see ShellPressureLoad."""
        name = str(name).strip()
        if not name:
            raise ValueError("The joint pattern needs a name")
        if name in self.joint_patterns:
            raise ValueError(f"Joint pattern '{name}' already exists")
        self.joint_patterns += (name,)
        return name

    def _pattern(self, name: str, where: str = "") -> str:
        name = str(name)
        if name not in self.joint_patterns:
            raise KeyError(f"{where + ': ' if where else ''}joint pattern '{name}' does not exist")
        return name

    def pattern_loads(self, name: str) -> List[Tuple[str, object]]:
        """(load case, load) of every load that uses a joint pattern."""
        return [(lc.name, x) for lc in self.load_cases.values()
                for x in lc.shell_pressure + lc.frame_temperature + lc.shell_temperature if x.pattern == name]

    def remove_joint_pattern(self, name: str) -> None:
        name = self._pattern(name)
        used = self.pattern_loads(name)
        if used:
            raise ValueError(f"Joint pattern '{name}' is used by {len(used)} load(s), for example in load case '{used[0][0]}'; "
                             "delete them first")
        self.joint_patterns = tuple(p for p in self.joint_patterns if p != name)
        for n in self.nodes.values():
            n.patterns = {k: v for k, v in n.patterns.items() if k != name}

    def rename_joint_pattern(self, name: str, new: str) -> None:
        name, new = self._pattern(name), str(new).strip()
        if new == name:
            return
        if not new or new in self.joint_patterns:
            raise ValueError(f"Joint pattern '{new}' already exists" if new else "The joint pattern needs a name")
        for _, x in self.pattern_loads(name):
            x.pattern = new
        self.joint_patterns = tuple(new if p == name else p for p in self.joint_patterns)
        for n in self.nodes.values():
            n.patterns = {new if k == name else k: v for k, v in n.patterns.items()}

    def set_pattern_value(self, pattern: str, node: str, value: float) -> None:
        """Value of a joint pattern at one node."""
        pattern, node, value = self._pattern(pattern), str(node), float(value)
        if node not in self.nodes:
            raise KeyError(f"Joint pattern '{pattern}': node '{node}' does not exist")
        if not math.isfinite(value):
            raise ValueError(f"Joint pattern '{pattern}': the value at node '{node}' must be finite, got {value}")
        n = self.nodes[node]
        n.patterns = {**n.patterns, pattern: value}

    def set_pattern_values(self, pattern: str, nodes: Sequence[str], a: float = 0.0, b: float = 0.0, c: float = 0.0,
                           d: float = 0.0, restriction: str = "none", add: bool = False) -> None:
        """Pattern value a X + b Y + c Z + d at the nodes.

        restriction: "none", "no_negative" (negative values become 0) or "no_positive". It acts before the
        value is added to the one already there (add=True) or replaces it."""
        if restriction not in PATTERN_RESTRICTIONS:
            raise ValueError(f"Joint pattern '{pattern}': restriction '{restriction}' is not one of {PATTERN_RESTRICTIONS}")
        for node in map(str, nodes):
            if node not in self.nodes:
                raise KeyError(f"Joint pattern '{pattern}': node '{node}' does not exist")
            n = self.nodes[node]
            v = a * n.x + b * n.y + c * n.z + d
            v = max(v, 0.0) if restriction == "no_negative" else min(v, 0.0) if restriction == "no_positive" else v
            self.set_pattern_value(pattern, node, v + (n.patterns.get(pattern, 0.0) if add else 0.0))

    def clear_pattern_values(self, pattern: str, nodes: Sequence[str]) -> None:
        pattern = self._pattern(pattern)
        for n in map(str, nodes):
            self.nodes[n].patterns = {k: v for k, v in self.nodes[n].patterns.items() if k != pattern}

    def pattern_values(self, pattern: str, nodes: Sequence[str]) -> List[float]:
        """Values of a joint pattern at the nodes, 0 where none is given."""
        pattern = self._pattern(pattern)
        return [self.nodes[n].patterns.get(pattern, 0.0) for n in nodes]

    def set_coupled_spring(self, node: str, k: Optional[Sequence[Sequence[float]]]) -> None:
        """Assign a coupled 6x6 spring (global axes) to a node, or remove it with None."""
        node = str(node)
        if node not in self.nodes:
            raise KeyError(f"Node '{node}' does not exist")
        self.nodes[node].spring_coupled = _coupled_spring(node, k)

    def add_line_spring(self, frame: str, direction: str, stiffness: float) -> FrameLineSpring:
        """Distributed spring along a frame (stiffness per unit length), see FrameLineSpring."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Line spring: frame '{frame}' does not exist")
        d = str(direction).strip().upper()
        if d not in SPRING_DIRECTIONS_FRAME:
            raise ValueError(f"Line spring on frame '{frame}': direction '{direction}' is not one of "
                             f"{SPRING_DIRECTIONS_FRAME}")
        if not (math.isfinite(stiffness) and stiffness >= 0.0):
            raise ValueError(f"Line spring on frame '{frame}': stiffness must be >= 0, got {stiffness}")
        ls = FrameLineSpring(frame, d, float(stiffness))
        self.line_springs.append(ls)
        return ls

    def add_area_spring(self, shell: str, direction: str, stiffness: float) -> ShellAreaSpring:
        """Distributed spring over a shell (stiffness per unit area), see ShellAreaSpring."""
        shell = str(shell)
        if shell not in self.shells:
            raise KeyError(f"Area spring: shell '{shell}' does not exist")
        d = str(direction).strip().upper()
        if d not in SPRING_DIRECTIONS_SHELL:
            raise ValueError(f"Area spring on shell '{shell}': direction '{direction}' is not one of "
                             f"{SPRING_DIRECTIONS_SHELL}")
        if not (math.isfinite(stiffness) and stiffness >= 0.0):
            raise ValueError(f"Area spring on shell '{shell}': stiffness must be >= 0, got {stiffness}")
        a = ShellAreaSpring(shell, d, float(stiffness))
        self.area_springs.append(a)
        return a

    def add_frame(self, name: str, node_i: str, node_j: str, section: str,
                  angle: float = 0.0,
                  release_i: Sequence[bool] = FREE,
                  release_j: Sequence[bool] = FREE,
                  modifiers: Optional[Sequence[float]] = None) -> Frame:
        node_i, node_j = str(node_i), str(node_j)
        for nn in (node_i, node_j):
            if nn not in self.nodes:
                raise KeyError(f"Frame '{name}': node '{nn}' does not exist")
        if section not in self.sections and section not in self.nonprismatic:
            raise KeyError(f"Frame '{name}': section '{section}' does not exist")
        f = Frame(str(name), node_i, node_j, section, angle, tuple(release_i), tuple(release_j),
                  _frame_modifiers(str(name), modifiers))
        self.frames[f.name] = f
        return f

    def set_frame_modifiers(self, frame: str, modifiers: Sequence[float]) -> None:
        """Property modifiers A, As2, As3, J, I2, I3, mass, weight."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        self.frames[frame].modifiers = _frame_modifiers(frame, modifiers)

    def set_frame_tc_limits(self, frame: str, compression: Optional[float] = None,
                            tension: Optional[float] = None) -> None:
        """Tension / compression force limits of a frame : magnitudes >= 0, None = no limit. Used only in nonlinear
        static cases: the axial force stays within [-compression, tension]."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        vals = []
        for what, v in (("compression", compression), ("tension", tension)):
            if v is not None:
                v = float(v)
                if not math.isfinite(v) or v < 0.0:
                    raise ValueError(f"Frame '{frame}': the {what} limit must be a number >= 0 "
                                     f"(got {v})")
            vals.append(v)
        f = self.frames[frame]
        f.limit_compression, f.limit_tension = vals

    def set_wall_connection(self, frame: str, i: Optional[bool] = None, j: Optional[bool] = None) -> None:
        """Join an end of a frame over its depth to the wall it frames into, in the plane of the
        wall; without it such an end is almost pinned (``rafistruct/wall.py``). None = no change."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        f = self.frames[frame]
        for v in (i, j):
            if v is not None and not isinstance(v, bool):
                raise ValueError(f"Frame '{frame}': a wall connection is True or False, got {v!r}")
        f.wall_i = f.wall_i if i is None else i
        f.wall_j = f.wall_j if j is None else j

    def set_end_offsets(self, frame: str, offset_i: float = 0.0, offset_j: float = 0.0,
                        rigid_zone: float = 0.0) -> None:
        """End length offsets of a frame, see
        ``rafistruct/offsets.py``. ``offsets.from_sections`` gives the lengths from the connected sections."""
        frame = str(frame)
        if frame not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        a, b, rz = float(offset_i), float(offset_j), float(rigid_zone)
        for what, v in (("offset at end i", a), ("offset at end j", b)):
            if not (math.isfinite(v) and v >= 0.0):
                raise ValueError(f"Frame '{frame}': the {what} must be a number >= 0, got {v}")
        if not 0.0 <= rz <= 1.0:
            raise ValueError(f"Frame '{frame}': the rigid zone factor must be between 0 and 1, got {rz}")
        f = self.frames[frame]
        L = math.dist(self.nodes[f.node_i].xyz, self.nodes[f.node_j].xyz)
        if a + b > 0.0 and a + b >= L * (1.0 - 1e-6):
            raise ValueError(f"Frame '{frame}': the end offsets {a:g} + {b:g} leave no clear length (length {L:g})")
        f.offset_i, f.offset_j, f.rigid_zone = a, b, rz

    def set_shell_modifiers(self, shell: str, modifiers: Sequence[float]) -> None:
        """Property modifiers f11, f22, f12, m11, m22, m12, v13, v23, mass, weight."""
        shell = str(shell)
        if shell not in self.shells:
            raise KeyError(f"Shell '{shell}' does not exist")
        self.shells[shell].modifiers = _shell_modifiers(shell, modifiers)

    def set_shell_angle(self, shell: str, angle: float) -> None:
        """Rotation of local axes 1 and 2 about axis 3 (degrees)."""
        shell = str(shell)
        if shell not in self.shells:
            raise KeyError(f"Shell '{shell}' does not exist")
        self.shells[shell].angle = _shell_angle(shell, angle)

    def add_diaphragm(self, name: str, nodes: Sequence[str]) -> Diaphragm:
        """Define (or redefine) a rigid floor, see Diaphragm. ValueError if a node belongs to another one."""
        name = str(name).strip()
        if not name:
            raise ValueError("Diaphragm name cannot be empty")
        nodes = tuple(dict.fromkeys(str(n) for n in nodes))
        for n in nodes:
            if n not in self.nodes:
                raise KeyError(f"Diaphragm '{name}': node '{n}' does not exist")
        if name in self.constraints:
            raise ValueError(f"Diaphragm '{name}': a joint constraint has this name already")
        for d in self.diaphragms.values():
            both = [] if d.name == name else [n for n in nodes if n in set(d.nodes)]
            if both:
                raise ValueError(f"Diaphragm '{name}': node '{both[0]}' already belongs to diaphragm '{d.name}'")
        self.diaphragms[name] = Diaphragm(name, nodes)
        return self.diaphragms[name]

    def add_constraint(self, name: str, kind: str, nodes: Sequence[str] = (), axis: str = "Z",
                       dofs: Sequence[bool] = (True,) * 6, tolerance: float = 0.0) -> Constraint:
        """Define (or redefine) a joint constraint, see Constraint. Rigid floors: add_diaphragm."""
        name, kind = str(name).strip(), str(kind).lower()
        if not name:
            raise ValueError("Constraint name cannot be empty")
        if name in self.diaphragms:
            raise ValueError(f"Constraint '{name}': a rigid floor has this name already")
        if kind not in CONSTRAINT_KINDS:
            raise ValueError(f"Constraint '{name}': kind '{kind}' is not one of {', '.join(CONSTRAINT_KINDS)}")
        axis = str(axis).capitalize()
        if axis not in CONSTRAINT_AXES:
            raise ValueError(f"Constraint '{name}': axis '{axis}' is not one of {', '.join(CONSTRAINT_AXES)}")
        dofs = tuple(bool(v) for v in dofs)
        if len(dofs) != 6:
            raise ValueError(f"Constraint '{name}': 6 values are needed for the degrees of freedom, got {len(dofs)}")
        if kind not in AXIS_KINDS and not any(dofs):
            raise ValueError(f"Constraint '{name}': at least one degree of freedom must be chosen")
        tolerance = float(tolerance)
        if not np.isfinite(tolerance) or tolerance < 0.0:
            raise ValueError(f"Constraint '{name}': the tolerance must be a number that is not negative")
        nodes = tuple(dict.fromkeys(str(n) for n in nodes))
        for n in nodes:
            if n not in self.nodes:
                raise KeyError(f"Constraint '{name}': node '{n}' does not exist")
        self.constraints[name] = Constraint(name, kind, nodes, axis, dofs, tolerance)
        return self.constraints[name]

    def constraints_of(self, node: str) -> List[str]:
        """Names of the joint constraints that hold the node, without its rigid floor."""
        return [c.name for c in self.constraints.values() if node in c.nodes]

    def diaphragm_of(self, node: str) -> Optional[str]:
        """Name of the diaphragm that holds the node, or None."""
        return next((d.name for d in self.diaphragms.values() if node in d.nodes), None)

    def add_shell_section(self, name: str, material: str, thickness: float,
                          shell_type: str = "thin") -> ShellSection:
        if material not in self.materials:
            raise KeyError(f"Shell section '{name}': material '{material}' does not exist")
        if shell_type not in SHELL_TYPES:
            raise ValueError(f"Shell section '{name}': shell type '{shell_type}' is not one of {SHELL_TYPES}")
        ss = ShellSection(name, material, float(thickness), shell_type)
        self.shell_sections[name] = ss
        return ss

    def add_shell(self, name: str, nodes: Sequence[str], section: str,
                  modifiers: Optional[Sequence[float]] = None, angle: float = 0.0) -> Shell:
        nodes = tuple(str(n) for n in nodes)
        if len(nodes) != 4 or len(set(nodes)) != 4:
            raise ValueError(f"Shell '{name}': needs exactly 4 distinct nodes")
        for nn in nodes:
            if nn not in self.nodes:
                raise KeyError(f"Shell '{name}': node '{nn}' does not exist")
        if section not in self.shell_sections:
            raise KeyError(f"Shell '{name}': shell section '{section}' does not exist")
        sh = Shell(str(name), nodes, section, _shell_modifiers(str(name), modifiers), _shell_angle(str(name), angle))
        self.shells[sh.name] = sh
        return sh

    def add_link_property(self, name: str, dofs: Sequence[bool], ke: Sequence[float],
                          ce: Optional[Sequence[float]] = None, dj2: float = 0.0, dj3: float = 0.0,
                          kind: str = "linear",
                          fixed: Optional[Sequence[bool]] = None,
                          nonlinear: Optional[Sequence[bool]] = None,
                          k: Optional[Sequence[float]] = None,
                          dis: Optional[Sequence[float]] = None,
                          curves: Optional[Sequence[Sequence[Sequence[float]]]] = None
                          ) -> LinkProperty:
        """Link property, see LinkProperty."""
        p = LinkProperty(str(name), tuple(dofs), tuple(ke),
                         tuple(ce) if ce is not None else (0.0,) * 6, dj2, dj3, kind,
                         tuple(fixed) if fixed is not None else (False,) * 6,
                         tuple(nonlinear) if nonlinear is not None else (False,) * 6,
                         tuple(k) if k is not None else (0.0,) * 6,
                         tuple(dis) if dis is not None else (0.0,) * 6,
                         tuple(tuple(c) for c in curves) if curves is not None
                         else ((),) * 6).check()
        self.link_properties[p.name] = p
        return p

    def add_link(self, name: str, node_i: str, node_j: Optional[str], prop: str,
                 angle: float = 0.0) -> Link:
        """Two-joint link node_i -> node_j, or one-joint (grounded) link with node_j=None."""
        name = str(name)
        node_i = str(node_i)
        node_j = None if node_j is None else str(node_j)
        for nn in (node_i, node_j):
            if nn is not None and nn not in self.nodes:
                raise KeyError(f"Link '{name}': node '{nn}' does not exist")
        if node_i == node_j:
            raise ValueError(f"Link '{name}': node_i and node_j are the same node "
                             "(use node_j=None for a one-joint link)")
        if prop not in self.link_properties:
            raise KeyError(f"Link '{name}': link property '{prop}' does not exist")
        a = float(angle)
        if not math.isfinite(a):
            raise ValueError(f"Link '{name}': angle must be finite")
        lk = Link(name, node_i, node_j, str(prop), a)
        self.links[name] = lk
        return lk

    def add_group(self, name: str, nodes: Sequence[str] = (), frames: Sequence[str] = (),
                  shells: Sequence[str] = (), links: Sequence[str] = ()) -> Group:
        """Define (or redefine) a group with the given members; every member must exist."""
        name = str(name).strip()
        if not name:
            raise ValueError("Group name cannot be empty")
        if name.upper() == "ALL":
            raise ValueError("Group 'ALL' is built in (every object) and cannot be defined")
        g = Group(name)
        self.groups[name] = g
        try:
            for kind, names in zip(GROUP_KINDS, (nodes, frames, shells, links)):
                self.assign_to_group(name, kind, names)
        except KeyError:
            del self.groups[name]
            raise
        return g

    def assign_to_group(self, group: str, kind: str, names: Sequence[str],
                        remove: bool = False) -> None:
        """Add (or with remove=True take out) objects of one kind ("nodes", "frames", "shells",
        "links") to / from a group, keeping the order and no duplicates."""
        if group not in self.groups:
            raise KeyError(f"Group '{group}' does not exist")
        if kind not in GROUP_KINDS:
            raise ValueError(f"Group '{group}': kind '{kind}' is not one of {GROUP_KINDS}")
        table = {"nodes": self.nodes, "frames": self.frames, "shells": self.shells,
                 "links": self.links}[kind]
        names = [str(n) for n in names]
        for n in names:
            if n not in table:
                raise KeyError(f"Group '{group}': {kind[:-1]} '{n}' does not exist")
        g = self.groups[group]
        cur = list(getattr(g, kind))
        if remove:
            cur = [n for n in cur if n not in set(names)]
        else:
            cur += [n for n in dict.fromkeys(names) if n not in set(cur)]
        setattr(g, kind, tuple(cur))

    def groups_of(self, kind: str, name: str) -> List[str]:
        """Groups that contain the object (kind: "node", "frame", "shell" or "link")."""
        return [g.name for g in self.groups.values() if name in getattr(g, kind + "s")]

    def find_node(self, x: float, y: float, z: float, tol: float = 1e-6) -> Optional[str]:
        for n in self.nodes.values():
            if abs(n.x - x) <= tol and abs(n.y - y) <= tol and abs(n.z - z) <= tol:
                return n.name
        return None

    def nodes_inside_frames(self, frames: Optional[Iterable[str]] = None,
                            nodes: Optional[Iterable[str]] = None,
                            tol: Optional[float] = None) -> List[Tuple[str, str, float]]:
        """Nodes that lie on a frame between its ends: [(node, frame, distance from end i)].

        A frame is connected at its two end nodes only, so nothing passes between the frame and such a
        node. frames,
        nodes: names to look at (default all). tol: largest distance from the frame axis, by
        default 1e-6 of the model size (at least 1e-6).
        """
        frame_names = list(self.frames) if frames is None else list(frames)
        node_names = list(self.nodes) if nodes is None else list(nodes)
        if not frame_names or not node_names:
            return []
        ends = [(self.frames[f].node_i, self.frames[f].node_j) for f in frame_names]
        return [(n, frame_names[k], x) for n, k, x in self._nodes_on_lines(node_names, ends, tol)]

    def nodes_on_shell_edges(self, tol: Optional[float] = None, near: Optional[Iterable[str]] = None) -> List[Tuple[str, str]]:
        """(node, shell) for nodes of other elements that lie on the edge of a shell between two corners: the shell
        is not connected there (meshes that do not fit, or a beam divided differently from the slab).
        near: only at the edges and the corners of these shells."""
        used = {n for s in self.shells.values() for n in s.nodes}
        used |= {n for f in self.frames.values() for n in (f.node_i, f.node_j)}
        edges: Dict[Tuple[str, str], str] = {}
        for s in self.shells.values():
            for k in range(4):
                a, b = s.nodes[k - 1], s.nodes[k]
                edges.setdefault((min(a, b), max(a, b)), s.name)
        lines = list(edges)
        found = self._nodes_on_lines(sorted(used), lines, tol)
        if near is not None:
            near = [self.shells[s].nodes for s in near]
            corners = {n for c in near for n in c}
            sides = {(min(a, b), max(a, b)) for c in near for a, b in zip(c, c[1:] + c[:1])}
            found = [x for x in found if x[0] in corners or lines[x[1]] in sides]
        return [(n, edges[lines[k]]) for n, k, _ in found]

    def _nodes_on_lines(self, node_names: List[str], lines: List[Tuple[str, str]],
                        tol: Optional[float]) -> List[Tuple[str, int, float]]:
        """(node, index of the line, distance from its first end) for nodes on lines between their ends."""
        if not node_names or not lines:
            return []
        if tol is None:
            P_all = np.array([n.xyz for n in self.nodes.values()])
            tol = 1e-6 * max(1.0, float(np.linalg.norm(np.ptp(P_all, axis=0))))
        P = np.array([self.nodes[n].xyz for n in node_names])
        A = np.array([self.nodes[a].xyz for a, _ in lines])
        B = np.array([self.nodes[b].xyz for _, b in lines])
        lengths = np.linalg.norm(B - A, axis=1)
        # only nodes inside the sphere around a frame can lie on it
        near = cKDTree(P).query_ball_point((A + B) / 2.0, lengths / 2.0 + tol)
        out = []
        for k, ends in enumerate(lines):
            L, idx = float(lengths[k]), np.array(sorted(near[k]), int)
            if L < tol or not idx.size:
                continue
            e = (B[k] - A[k]) / L
            t = (P[idx] - A[k]) @ e
            off = np.linalg.norm(P[idx] - A[k] - np.outer(t, e), axis=1)
            out += [(node_names[i], k, float(x))
                    for i, x, d in zip(idx, t, off)
                    if d < tol and tol < x < L - tol and node_names[i] not in ends]
        return out

    def nodes_at_one_place(self, tol: Optional[float] = None) -> List[Tuple[str, str]]:
        """Pairs of nodes with the same coordinates (tol: by default 1e-6 of the model size, at least 1e-6). Two nodes that a
        link or a joint constraint joins are left out: links of no length and Weld constraints need them."""
        names = list(self.nodes)
        if len(names) < 2:
            return []
        P = np.array([n.xyz for n in self.nodes.values()])
        if tol is None:
            tol = 1e-6 * max(1.0, float(np.linalg.norm(np.ptp(P, axis=0))))
        joined = {frozenset((lk.node_i, lk.node_j)) for lk in self.links.values()}
        held = {n: set(self.constraints_of(n)) for c in self.constraints.values() for n in c.nodes}
        return [(names[a], names[b]) for a, b in sorted(cKDTree(P).query_pairs(tol)) if frozenset((names[a], names[b])) not in joined
                and not held.get(names[a], set()) & held.get(names[b], set())]

    def repeated_elements(self) -> List[Tuple[str, List[str]]]:
        """Frames between the same two nodes and shells on the same nodes: [("frame", names), ("shell", names)]. Their stiffness,
        weight and loads count more than once."""
        out = []
        for kind, items in (("frame", ((f.name, (f.node_i, f.node_j)) for f in self.frames.values())),
                            ("shell", ((s.name, s.nodes) for s in self.shells.values()))):
            places: Dict[frozenset, List[str]] = {}
            for name, nodes in items:
                places.setdefault(frozenset(nodes), []).append(name)
            out += [(kind, names) for names in places.values() if len(names) > 1]
        return out

    def mesh_quad(self, prefix: str, corners: Sequence[Sequence[float]], n1: int, n2: int,
                  section: str, tol: float = 1e-6) -> List[List[str]]:
        """Divide a quadrilateral (4 corners in order around it) into n1 x n2 shell elements.

        Nodes that coincide with existing nodes are reused (connecting to beams, columns, walls).
        Returns a grid of node names of size (n2+1) x (n1+1).
        """
        P = [tuple(map(float, c)) for c in corners]
        if len(P) != 4:
            raise ValueError("4 corners are required")
        grid: List[List[str]] = []
        for j in range(n2 + 1):
            row = []
            b = j / n2
            for i in range(n1 + 1):
                a = i / n1
                xyz = [(1 - a) * (1 - b) * P[0][k] + a * (1 - b) * P[1][k]
                       + a * b * P[2][k] + (1 - a) * b * P[3][k] for k in range(3)]
                name = self.find_node(*xyz, tol=tol)
                if name is None:
                    name = f"{prefix}_{i}_{j}"
                    self.add_node(name, *xyz)
                row.append(name)
            grid.append(row)
        for j in range(n2):
            for i in range(n1):
                self.add_shell(f"{prefix}_{i}_{j}",
                               (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]),
                               section)
        return grid

    def add_load_case(self, name: str, self_weight: float = 0.0, analysis: str = "linear",
                      initial_case: Optional[str] = None, n_steps: int = 10, max_iter: int = 50,
                      tol: float = 1e-10, geometry: str = "none") -> LoadCase:
        """Load case; analysis="nonlinear_static" for a static nonlinear case, see LoadCase."""
        lc = LoadCase(name, self_weight, analysis=analysis, initial_case=initial_case,
                      n_steps=n_steps, max_iter=max_iter, tol=tol, geometry=geometry).check()
        if name in self.spectrum_cases:
            raise ValueError(f"Load case '{name}': there is already a response spectrum case with this name")
        self.load_cases[name] = lc
        return lc

    def add_combination(self, name: str, factors: Dict[str, float], kind: str = "linear",
                        basis: Optional[str] = None) -> Combination:
        if kind not in ("linear", "envelope"):
            raise ValueError("kind must be 'linear' or 'envelope'")
        if basis is not None and basis not in DESIGN_BASES:
            raise ValueError(f"Combination '{name}': basis '{basis}' is not one of {DESIGN_BASES}")
        if name in self.spectrum_cases:
            raise ValueError(f"Combination '{name}': there is already a response spectrum case with this name")
        c = Combination(name, dict(factors), kind, basis)
        self.combinations[name] = c
        return c

    # --- earthquake -------------------------------------------------------
    def set_mass_source(self, elements: bool = True, loads: Optional[Dict[str, float]] = None) -> MassSource:
        """What the masses come from, see MassSource."""
        loads = {str(c): float(f) for c, f in (loads or {}).items()}
        for c, f in loads.items():
            self._case(c)
            if not (math.isfinite(f) and f >= 0.0):
                raise ValueError(f"Mass source: the factor of load case '{c}' must be >= 0, got {f}")
        self.mass_source = MassSource(bool(elements), loads)
        return self.mass_source

    def set_modes(self, n: int) -> None:
        """Number of modes of the free vibration (the model may have fewer)."""
        if int(n) != n or n < 1:
            raise ValueError(f"The number of modes must be an integer >= 1, got {n}")
        self.n_modes = int(n)

    def add_spectrum(self, spectrum: Spectrum) -> Spectrum:
        self.spectra[spectrum.name] = spectrum.check()
        return spectrum

    def add_spectrum_case(self, name: str, spectra: Dict[str, Sequence], modal: str = "CQC", damping: float = 0.05,
                          directional: str = "SRSS", eccentricity: float = 0.05, qd: Optional[float] = None,
                          nu: float = 0.5, nonstructural: str = "brittle") -> SpectrumCase:
        """Response spectrum case, see SpectrumCase. spectra: direction -> spectrum name, or (name, factor)."""
        name = str(name)
        c = SpectrumCase(name, {d: (v, 1.0) if isinstance(v, str) else tuple(v) for d, v in spectra.items()}, modal, damping,
                         directional, eccentricity, qd, nu, nonstructural).check()
        for d, (s, _) in c.spectra.items():
            if s not in self.spectra:
                raise KeyError(f"Response spectrum case '{name}': spectrum '{s}' does not exist")
            if d == "Z" and self.spectra[s].kind != "table":
                raise ValueError(f"Response spectrum case '{name}': '{s}' is a horizontal spectrum; the vertical spectrum of "
                                 f"{self.spectra[s].code} is not supported, use a table for direction Z")
        if name in self.load_cases or name in self.combinations:
            raise ValueError(f"Response spectrum case '{name}': there is already a load case or combination with this name")
        self.spectrum_cases[name] = c
        return c

    def set_load_action(self, case: str, action: Optional[LoadAction]) -> None:
        """Type and load factors of a load case for the combinations to TCVN 2737:2023 (None removes them)."""
        lc = self._case(case)
        lc.action = None if action is None else action.check(case)

    def set_action_en1990(self, case: str, action: Optional[ActionEN1990]) -> None:
        """Type and combination factors of a load case for the combinations to EN 1990 (None removes them)."""
        lc = self._case(case)
        lc.action_en1990 = None if action is None else action.check(case)

    def set_action_asce7(self, case: str, action: Optional[ActionASCE7]) -> None:
        """Type of a load case for the combinations to ASCE 7-16 (None removes it)."""
        lc = self._case(case)
        lc.action_asce7 = None if action is None else action.check(case)

    def _case(self, name: str) -> LoadCase:
        if name not in self.load_cases:
            raise KeyError(f"Load case '{name}' does not exist")
        return self.load_cases[name]

    def add_nodal_load(self, case: str, node: str, FX=0.0, FY=0.0, FZ=0.0, MX=0.0, MY=0.0, MZ=0.0):
        if str(node) not in self.nodes:
            raise KeyError(f"Node '{node}' does not exist")
        self._case(case).nodal.append(NodalLoad(str(node), (FX, FY, FZ, MX, MY, MZ)))

    def add_distributed_load(self, case: str, frame: str, direction: str, value: float,
                             start: float = 0.0, end: float = 1.0, relative: bool = True,
                             value_end: Optional[float] = None):
        """Uniform load ``value``, or trapezoidal from ``value`` at start to ``value_end`` at end."""
        if str(frame) not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        self._case(case).distributed.append(
            FrameDistributedLoad(str(frame), direction, value, start, end, relative, value_end))

    def add_point_load(self, case: str, frame: str, direction: str, value: float,
                       position: float = 0.5, relative: bool = True, moment: bool = False):
        if str(frame) not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        self._case(case).point.append(
            FramePointLoad(str(frame), direction, value, position, relative, moment))

    def add_ground_displacement(self, case: str, node: str, UX=0.0, UY=0.0, UZ=0.0,
                                RX=0.0, RY=0.0, RZ=0.0):
        """Support settlement: imposed displacement of a restrained node, see GroundDisplacement."""
        node = str(node)
        if node not in self.nodes:
            raise KeyError(f"Ground displacement: node '{node}' does not exist")
        vals = (float(UX), float(UY), float(UZ), float(RX), float(RY), float(RZ))
        r = self.nodes[node].restraint
        for k, v in enumerate(vals):
            if v != 0.0 and not r[k]:
                raise ValueError(f"Ground displacement at node '{node}': {DOF_NAMES[k]} is not "
                                 "restrained (only restrained degrees of freedom can be displaced)")
        self._case(case).ground.append(GroundDisplacement(node, vals))

    def add_shell_load(self, case: str, shell: str, direction: str, value: float):
        if str(shell) not in self.shells:
            raise KeyError(f"Shell '{shell}' does not exist")
        self._case(case).shell.append(ShellUniformLoad(str(shell), direction, value))

    def add_shell_pressure(self, case: str, shell: str, face: str, value: float, pattern: Optional[str] = None) -> None:
        """Pressure on a face of a shell, uniform or by a joint pattern, see ShellPressureLoad. Several loads add up."""
        shell, face = str(shell), str(face).strip().lower()
        if shell not in self.shells:
            raise KeyError(f"Shell '{shell}' does not exist")
        if face not in SHELL_FACES:
            raise ValueError(f"Pressure on shell '{shell}': face '{face}' is not one of {SHELL_FACES}")
        if pattern is not None:
            pattern = self._pattern(pattern, f"Pressure on shell '{shell}'")
        self._case(case).shell_pressure.append(ShellPressureLoad(shell, face, float(value), pattern))

    def add_frame_temperature(self, case: str, frame: str, uniform: float = 0.0, gradient_2: float = 0.0,
                              gradient_3: float = 0.0, pattern: Optional[str] = None):
        """Temperature change of a frame, see FrameTemperatureLoad. Several loads add up."""
        if str(frame) not in self.frames:
            raise KeyError(f"Frame '{frame}' does not exist")
        if pattern is not None:
            pattern = self._pattern(pattern, f"Temperature of frame '{frame}'")
        self._case(case).frame_temperature.append(
            FrameTemperatureLoad(str(frame), float(uniform), float(gradient_2), float(gradient_3), pattern))

    def add_shell_temperature(self, case: str, shell: str, uniform: float = 0.0, gradient: float = 0.0,
                              pattern: Optional[str] = None):
        """Temperature change of a shell, see ShellTemperatureLoad. Several loads add up."""
        if str(shell) not in self.shells:
            raise KeyError(f"Shell '{shell}' does not exist")
        if pattern is not None:
            pattern = self._pattern(pattern, f"Temperature of shell '{shell}'")
        self._case(case).shell_temperature.append(
            ShellTemperatureLoad(str(shell), float(uniform), float(gradient), pattern))

    def expansion(self, material: str, where: str) -> float:
        """Coefficient of thermal expansion of a material; ValueError if it is not known."""
        a = self.default_expansion(self.materials[material])
        if a is None:
            raise ValueError(f"{where}: temperature load, but material '{material}' has no coefficient of "
                             "thermal expansion (alpha)")
        return a

    # --- save / load ------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "format": FILE_FORMAT,
            "name": self.name,
            "units": self.units,
            "temperature_unit": self.temperature_unit,
            "active_dofs": list(self.active_dofs),
            "project": asdict(self.project),
            "materials": [{k: v for k, v in asdict(m).items() if k != "mass" or v is not None} for m in self.materials.values()],
            "sections": [asdict(s) for s in self.sections.values()],
            "nonprismatic": [asdict(s) for s in self.nonprismatic.values()],
            "joint_patterns": list(self.joint_patterns),
            **({"property_sets": {k: dict(v) for k, v in self.property_sets.items() if v}} if any(self.property_sets.values()) else {}),
            "nodes": [{k: v for k, v in asdict(n).items() if k != "patterns" or v} for n in self.nodes.values()],
            "frames": [asdict(f) for f in self.frames.values()],
            "shell_sections": [asdict(x) for x in self.shell_sections.values()],
            "shells": [asdict(x) for x in self.shells.values()],
            "load_cases": [asdict(lc) for lc in self.load_cases.values()],
            "combinations": [asdict(c) for c in self.combinations.values()],
            "line_springs": [asdict(x) for x in self.line_springs],
            "area_springs": [asdict(x) for x in self.area_springs],
            "frame_design": {k: asdict(v) for k, v in self.frame_design.items()},
            "link_properties": [asdict(x) for x in self.link_properties.values()],
            "links": [asdict(x) for x in self.links.values()],
            "groups": [asdict(x) for x in self.groups.values()],
            "diaphragms": [asdict(x) for x in self.diaphragms.values()],
            **({"constraints": [asdict(x) for x in self.constraints.values()]} if self.constraints else {}),
            # the mass source and the number of modes only when they are not the default values
            **({"mass_source": asdict(self.mass_source)} if self.mass_source != MassSource() else {}),
            **({"n_modes": self.n_modes} if self.n_modes != N_MODES else {}),
            "spectra": [asdict(x) for x in self.spectra.values()],
            "spectrum_cases": [asdict(x) for x in self.spectrum_cases.values()],
        }

    @staticmethod
    def from_dict(d: dict) -> "Model":
        check_format(d)
        m = Model(d.get("name", "Model"), d.get("units"))
        m.temperature_unit = d.get("temperature_unit", "C")
        m.active_dofs = d.get("active_dofs", (True,) * 6)
        m.project = ProjectInfo(**d.get("project", {}))
        for x in d.get("materials", []):
            m.add_material(Material(**x))
        for x in d.get("sections", []):
            if "shear_centre" not in x and x.get("shape") == "channel":    # files of format 4 and older
                x = {**x, "shear_centre": shapes.shear_centre(x["shape"], x["dims"])}
            if "I23" not in x and x.get("shape") == "angle":                # files of format 8 and older
                x = {**x, "I23": shapes.product_of_inertia(x["shape"], x["dims"])}
            m.add_section(Section(**x))
        for x in d.get("nonprismatic", []):
            m.add_nonprismatic(x["name"], x["segments"])
        for x in d.get("joint_patterns", []):
            m.add_joint_pattern(x)
        for kind, sets in d.get("property_sets", {}).items():
            for name, values in sets.items():
                m.set_property_set(kind, name, values)
        for x in d.get("nodes", []):
            m.add_node(x["name"], x["x"], x["y"], x["z"], x.get("restraint", FREE),
                       x.get("spring", (0.0,) * 6), x.get("spring_coupled"), x.get("mass", 0.0))
            for k, v in x.get("patterns", {}).items():
                m.set_pattern_value(k, x["name"], v)
        for x in d.get("frames", []):
            m.add_frame(x["name"], x["node_i"], x["node_j"], x["section"], x.get("angle", 0.0),
                        x.get("release_i", FREE), x.get("release_j", FREE), x.get("modifiers"))
            if x.get("limit_compression") is not None or x.get("limit_tension") is not None:
                m.set_frame_tc_limits(x["name"], x.get("limit_compression"),
                                      x.get("limit_tension"))
            m.set_wall_connection(x["name"], x.get("wall_i", False), x.get("wall_j", False))
            m.set_end_offsets(x["name"], x.get("offset_i", 0.0), x.get("offset_j", 0.0), x.get("rigid_zone", 0.0))
        for x in d.get("shell_sections", []):
            m.add_shell_section(x["name"], x["material"], x["thickness"], x.get("shell_type", "thin"))
        for x in d.get("shells", []):
            m.add_shell(x["name"], x["nodes"], x["section"], x.get("modifiers"), x.get("angle", 0.0))
        for x in d.get("load_cases", []):
            lc = m.add_load_case(x["name"], x.get("self_weight", 0.0), x.get("analysis", "linear"),
                                 x.get("initial_case"), x.get("n_steps", 10),
                                 x.get("max_iter", 50), x.get("tol", 1e-10),
                                 x.get("geometry", "none"))
            lc.nodal = [NodalLoad(l["node"], tuple(l["values"])) for l in x.get("nodal", [])]
            lc.distributed = [FrameDistributedLoad(**l) for l in x.get("distributed", [])]
            lc.point = [FramePointLoad(**l) for l in x.get("point", [])]
            lc.shell = [ShellUniformLoad(**l) for l in x.get("shell", [])]
            lc.frame_temperature = [FrameTemperatureLoad(**l) for l in x.get("frame_temperature", [])]
            lc.shell_temperature = [ShellTemperatureLoad(**l) for l in x.get("shell_temperature", [])]
            for l in x.get("shell_pressure", []):
                m.add_shell_pressure(lc.name, l["shell"], l["face"], l["value"], l.get("pattern"))
            lc.ground = [GroundDisplacement(l["node"], tuple(l["values"])) for l in x.get("ground", [])]
            if x.get("action") is not None:
                m.set_load_action(x["name"], LoadAction(**x["action"]))
            if x.get("action_en1990") is not None:
                m.set_action_en1990(x["name"], ActionEN1990(**x["action_en1990"]))
            if x.get("action_asce7") is not None:
                m.set_action_asce7(x["name"], ActionASCE7(**x["action_asce7"]))
        for x in d.get("combinations", []):
            m.add_combination(x["name"], x["factors"], x.get("kind", "linear"), x.get("basis"))
        for x in d.get("line_springs", []):
            m.add_line_spring(x["frame"], x["direction"], x["stiffness"])
        for x in d.get("area_springs", []):
            m.add_area_spring(x["shell"], x["direction"], x["stiffness"])
        for frame, x in d.get("frame_design", {}).items():
            m.set_frame_design(frame, FrameDesign(**x))
        for x in d.get("link_properties", []):
            m.add_link_property(x["name"], x["dofs"], x["ke"], x.get("ce"), x.get("dj2", 0.0),
                                x.get("dj3", 0.0), x.get("kind", "linear"), x.get("fixed"),
                                x.get("nonlinear"), x.get("k"), x.get("dis"), x.get("curves"))
        for x in d.get("links", []):
            m.add_link(x["name"], x["node_i"], x.get("node_j"), x["prop"], x.get("angle", 0.0))
        for x in d.get("groups", []):
            m.add_group(x["name"], x.get("nodes", ()), x.get("frames", ()), x.get("shells", ()),
                        x.get("links", ()))
        for x in d.get("diaphragms", []):
            m.add_diaphragm(x["name"], x.get("nodes", ()))
        for x in d.get("constraints", []):
            m.add_constraint(x["name"], x["kind"], x.get("nodes", ()), x.get("axis", "Z"), x.get("dofs", (True,) * 6),
                             x.get("tolerance", 0.0))
        source = d.get("mass_source", {})
        m.set_mass_source(source.get("elements", True), source.get("loads"))
        m.set_modes(d.get("n_modes", N_MODES))
        for x in d.get("spectra", []):
            m.add_spectrum(Spectrum(**x))
        for x in d.get("spectrum_cases", []):
            c = SpectrumCase(**x)
            m.add_spectrum_case(c.name, c.spectra, c.modal, c.damping, c.directional, c.eccentricity, c.qd, c.nu,
                                c.nonstructural)
        return m

    def save(self, path: str) -> None:
        write_json(path, self.to_dict(), indent=2)

    @staticmethod
    def load(path: str) -> "Model":
        import json
        with open(path, encoding="utf-8") as fh:
            return Model.from_dict(json.load(fh))
