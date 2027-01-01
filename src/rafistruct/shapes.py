"""Section properties of hollow, channel, tee and angle sections (roadmap step 13.10), from plates without root radii.

Area and second moments of area are exact for the plates. The formulas that are not plain geometry:

- shear areas of box, channel, tee and angle: the plates parallel to the shear force over the full outside dimension,
  as Section.i_shape does for h tw. Flange of a tee: a rectangle, 5/6 b tf. The elastic shear energy gives up to 12% less.
- shear area of a pipe: the same energy with nu = 0, As = A 6 (1 + m^2)^2 / (7 (1 + m^2)^2 + 20 m^2), m = inner / outer
  radius (G. R. Cowper, The Shear Coefficient in Timoshenko's Beam Theory, J. Appl. Mech. 33 (1966), hollow circle).
  A / 2 for a thin wall.
- torsion constant: closed thin-walled section J = 4 Am^2 / sum(s / t) (R. Bredt); open section J = sum(s t^3 / 3).

Axis 2 points upwards in the section and axis 3 to the left when axis 1 points to the reader. The shear centre of
channels, tees and angles is not at the centroid. ``shear_centre`` gives it for channels, from the centre lines of the plates:
e = 3 b^2 tf / (h tw + 6 b tf) from the middle of the web (S. P. Timoshenko, J. M. Gere, Theory of Elastic Stability, 2nd ed.
1961, section 5.2). For tees and angles the element has it at the
centroid: their twist by a load that does not act through the shear centre is not included. Angles keep
axes 2 and 3 parallel to the legs, and have the product of inertia I23 = integral of y2 y3 (``product_of_inertia``).
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

Plate = Tuple[float, float, float, float]       # y2 from, y2 to, y3 from, y3 to


def _one_axis(lines: Sequence[Tuple[float, float, float]]) -> Tuple[float, float, float]:
    """Plates as (from, to, width) along one axis: centroid, I, distance to the farthest fibre."""
    A = sum((b - a) * w for a, b, w in lines)
    c = sum((b * b - a * a) / 2.0 * w for a, b, w in lines) / A
    I = sum(((b - c) ** 3 - (a - c) ** 3) / 3.0 * w for a, b, w in lines)
    return c, I, max(max(b for _, b, _ in lines) - c, c - min(a for a, _, _ in lines))


def plate_properties(plates: Sequence[Plate]) -> dict:
    """A, I2, I3, Wel2, Wel3 (the smaller one of the two edges) and the centroid (c2, c3) of plates that do
    not overlap."""
    c2, I3, e2 = _one_axis([(a, b, d - c) for a, b, c, d in plates])
    c3, I2, e3 = _one_axis([(c, d, b - a) for a, b, c, d in plates])
    A = sum((b - a) * (d - c) for a, b, c, d in plates)
    return {"A": A, "I2": I2, "I3": I3, "Wel2": I2 / e3, "Wel3": I3 / e2, "centroid": (c2, c3)}


def product_of_inertia(shape: str, d: dict) -> float:
    """I23, the integral of y2 y3 about the centroid; 0 for the shapes with an axis of symmetry."""
    if shape != "angle":
        return 0.0
    ps = plates(shape, d)
    c2, c3 = plate_properties(ps)["centroid"]
    return sum((b - a) * (f - e) * ((a + b) / 2 - c2) * ((e + f) / 2 - c3) for a, b, e, f in ps)


def principal(I2: float, I3: float, I23: float) -> Tuple[float, float, float]:
    """(Imax, Imin, angle): principal second moments of area and the angle in degrees (-90 to 90] from axis 3 to the axis of
    Imax, positive in the direction of a positive rotation about axis 1 (Mohr's circle)."""
    m, r = (I2 + I3) / 2.0, math.hypot((I3 - I2) / 2.0, I23)
    a = math.degrees(0.5 * math.atan2(2.0 * I23, I3 - I2)) + 0.0
    return m + r, m - r, a


def plates(shape: str, d: dict) -> List[Plate]:
    """The plates of a box, channel, tee or angle; the corner of the bounding box with the lowest y2 and y3 is 0, 0."""
    h, tf, tw = d["depth"], d["flange_thickness"], d["web_thickness"]
    b = d["width"] if shape in ("box", "angle") else d["flange_width"]
    name = {"box": "Box", "channel": "Channel", "tee": "Tee", "angle": "Angle"}[shape]
    if min(h, b, tf, tw) <= 0.0:
        raise ValueError(f"{name} section: all dimensions must be greater than 0")
    if tf * (2 if shape in ("box", "channel") else 1) >= h or tw * (2 if shape == "box" else 1) >= b:
        raise ValueError(f"{name} section: the plates are thicker than the section")
    if shape == "box":
        return [(0, tf, 0, b), (h - tf, h, 0, b), (tf, h - tf, 0, tw), (tf, h - tf, b - tw, b)]
    if shape == "channel":
        return [(0, tf, 0, b), (h - tf, h, 0, b), (tf, h - tf, b - tw, b)]
    if shape == "tee":
        return [(h - tf, h, 0, b), (0, h - tf, (b - tw) / 2, (b + tw) / 2)]
    return [(0, tf, 0, b), (tf, h, b - tw, b)]


def shear_areas(shape: str, d: dict) -> Tuple[float, float]:
    """As2, As3 of a box, channel, tee or angle (see the top of this file)."""
    web = d["depth"] * d["web_thickness"]
    flange = (d["width"] if shape in ("box", "angle") else d["flange_width"]) * d["flange_thickness"]
    return {"box": (2.0 * web, 2.0 * flange), "channel": (web, 2.0 * flange), "tee": (web, 5.0 / 6.0 * flange),
            "angle": (web, flange)}[shape]


def shear_centre(shape: str, d: dict) -> Tuple[float, float]:
    """(y2, y3) of the shear centre from the centroid; (0, 0) for the shapes other than the channel."""
    if shape != "channel":
        return 0.0, 0.0
    h, b, tf, tw = d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"]
    bm, hm = b - tw / 2.0, h - tf
    return 0.0, bm + 3.0 * bm ** 2 * tf / (hm * tw + 6.0 * bm * tf) - plate_properties(plates(shape, d))["centroid"][1]


def torsion_constant(shape: str, d: dict) -> float:
    h, tf, tw = d["depth"], d["flange_thickness"], d["web_thickness"]
    b = d["width"] if shape in ("box", "angle") else d["flange_width"]
    if shape == "box":
        hm, bm = h - tf, b - tw
        return 4.0 * (hm * bm) ** 2 / (2.0 * hm / tw + 2.0 * bm / tf)
    if shape == "channel":
        s = [(b - tw / 2, tf), (b - tw / 2, tf), (h - tf, tw)]
    elif shape == "tee":
        s = [(b, tf), (h - tf / 2, tw)]
    else:
        s = [(b - tw / 2, tf), (h - tf / 2, tw)]
    return sum(l * t ** 3 for l, t in s) / 3.0


def pipe_properties(diameter: float, thickness: float) -> dict:
    ro, ri = diameter / 2.0, diameter / 2.0 - thickness
    if diameter <= 0.0 or thickness <= 0.0 or ri <= 0.0:
        raise ValueError("Pipe section: the thickness must be greater than 0 and less than half the diameter")
    A, I, m2 = math.pi * (ro ** 2 - ri ** 2), math.pi * (ro ** 4 - ri ** 4) / 4.0, (ri / ro) ** 2
    As = A * 6.0 * (1 + m2) ** 2 / (7.0 * (1 + m2) ** 2 + 20.0 * m2)
    return {"A": A, "I2": I, "I3": I, "J": 2.0 * I, "As2": As, "As3": As, "Wel2": I / ro, "Wel3": I / ro}
