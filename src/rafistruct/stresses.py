"""Stresses of frame sections and shells from their internal forces, for the display of results. The member checks do not use
them: they follow the formulas of their codes.

Frames: "Frame Stress Calculation", technical note S-TN-FRA-001 of Computers and Structures, Inc., January 2024, called "the note" below. The numbers of the stress points are those of its figures, seen from +1:
axis 2 up, axis 3 to the left. The note gives S11 at every point,

    S11 = P/A - M2 (I33 a3 - I23 a2) / D - M3 (I22 a2 - I23 a3) / D,    D = I22 I33 - I23^2,

(a2, a3) = position of the point, and the shear stresses of its tables

    S12 = T/J f12T + V2/I33 f12V2 + V3/I22 f12V3,    S13 = T/J f13T + V2/I33 f13V2 + V3/I22 f13V3.

They are V Q / (I t) and the torsion stress of Saint Venant; warping is not in them. The tables take the flange of a channel with
the same sign at top and bottom, so there S13 is not the exact shear flow. Differences from the note:

- it has no shear stresses for angles and general sections, so there are none here. S11 of an angle is given at its real corners, not
  at the four corners of the box around it, of which one is outside the steel. A general section has no outline: only its
  centroid can be given.
- Table 10, point 6, prints (t3 - tw) / 2 where points 7, 10 and 11 have (t2 - tw) / 2. The latter is used, by symmetry.
- Tables 3 and 4, point 6 (middle of the web of a channel), print the first moment of the half web without its factor 1/2:
  tw h^2 instead of tw h^2 / 2, h = half the clear height. The latter is used, as in Table 1 for the web of an I section; only with
  it do the stresses of the web add up to V2.
- Table 3, points 5 and 7 (ends of the web of a channel) for V3: the signs of the table are used, the shear stresses of V3 in the web are opposite above and below the axis of symmetry.
- centroid of a tee inside its flange: Q / t of the flange there; the formula of Table 2 is for a centroid in the web.

The section properties are those without property modifiers.

Shells: "Shell Element Internal Forces/Stresses Output Convention" and the CSI Analysis Reference Manual,
chapter "The Shell Element": S = F / t -/+ 6 M / t^2 at the top (+3) / bottom (-3) face, S13 = V13 / t, S23 = V23 / t (mean values
over the thickness). VMax = sqrt(V13^2 + V23^2); the principal values are those of
Mohr's circle and FVM, SVM the von Mises value in plane stress.
"""
from __future__ import annotations

import math
from typing import Dict, NamedTuple, Optional, Tuple

import numpy as np

from .shapes import plate_properties, plates

FRAME_LINEAR = ("S11", "S12", "S13")
FRAME_STRESSES = (*FRAME_LINEAR, "SMax", "SMin", "SVM")

SHELL_MEMBRANE = ("F11", "F22", "F12", "FMax", "FMin", "FVM")
SHELL_BENDING = ("M11", "M22", "M12", "MMax", "MMin")
SHELL_SHEAR = ("V13", "V23", "VMax")
SHELL_FORCE_COMPONENTS = (*SHELL_MEMBRANE, *SHELL_BENDING, *SHELL_SHEAR)
SHELL_FACE_STRESSES = ("S11", "S22", "S12", "SMax", "SMin", "SVM")          # at the top or the bottom face
SHELL_STRESS_COMPONENTS = (*SHELL_FACE_STRESSES, "S13", "S23", "SMaxV")
# not a sum of load cases: without a meaning for the largest and smallest values of an envelope
NOT_LINEAR = {"FMax", "FMin", "FVM", "MMax", "MMin", "VMax", "SMax", "SMin", "SVM", "SMaxV"}


class Point(NamedTuple):
    a2: float
    a3: float
    # factors f12, f13 of V2, V3 and T; None: the note has no shear stresses for this shape
    v2: Optional[Tuple[float, float]] = (0.0, 0.0)
    v3: Optional[Tuple[float, float]] = (0.0, 0.0)
    t: Optional[Tuple[float, float]] = (0.0, 0.0)


def _mean(p: Point, q: Point, a2: float, a3: float) -> Point:
    return Point(a2, a3, *(tuple((x + y) / 2.0 for x, y in zip(p[k], q[k])) for k in (2, 3, 4)))


def rectangle_torsion(ratio: float) -> Tuple[float, float]:
    """tau J / (T s) at the middle of the long and of the short sides of a rectangle, s = short side, ratio = long / short side: F12(a, 0) / 2a
    and F13(0, b) / 2a of the note, page 11 (Tables 8 and 9)."""
    k = 2.0 * np.arange(200) + 1.0
    x = k * math.pi / 2.0 * ratio
    sign = np.where(np.arange(200) % 2, -1.0, 1.0)
    long_side = 1.0 - 8.0 / math.pi ** 2 * float(np.sum(1.0 / (k ** 2 * np.cosh(np.minimum(x, 600.0)))))
    return long_side, 8.0 / math.pi ** 2 * float(np.sum(sign * np.tanh(x) / k ** 2))


def _i_shape(d: dict) -> Dict[int, Point]:                                   # Figure 2, Table 1
    h, b, tf, tw = d["depth"] / 2.0, d["flange_width"], d["flange_thickness"], d["web_thickness"]
    h1 = h - tf
    q = b * tf * (h1 + tf / 2.0)
    edge = {"v2": (0.0, q / (2.0 * tf)), "v3": (0.0, b * b / 8.0)}
    return {0: Point(0.0, 0.0, ((q + tw * h1 * h1 / 2.0) / tw, 0.0), t=(tw, 0.0)),
            1: Point(-h, -b / 2.0, t=(0.0, -tf)), 2: Point(-h, 0.0, **edge, t=(0.0, -tf)), 3: Point(-h, b / 2.0, t=(0.0, -tf)),
            4: Point(-h1, 0.0, (q / tw, 0.0), t=(tw, 0.0)), 5: Point(h1, 0.0, (q / tw, 0.0), t=(tw, 0.0)),
            6: Point(h, -b / 2.0, t=(0.0, tf)), 7: Point(h, 0.0, **edge, t=(0.0, tf)), 8: Point(h, b / 2.0, t=(0.0, tf))}


def _tee(d: dict) -> Dict[int, Point]:                                       # Figure 4, Table 2
    h, b, tf, tw = d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"]
    top = h - plate_properties(plates("tee", d))["centroid"][0]
    h1 = top - tf
    q = b * tf * (h1 + tf / 2.0)
    centre = (q + tw * h1 * h1 / 2.0) / tw if h1 >= 0.0 else top ** 2 / 2.0
    return {0: Point(0.0, 0.0, (centre, 0.0), t=(tw, 0.0)), 1: Point(top - h, 0.0, t=(tw, 0.0)),
            2: Point(h1, 0.0, (q / tw, 0.0), t=(tw, 0.0)), 3: Point(top, -b / 2.0, t=(0.0, tf)),
            4: Point(top, 0.0, (0.0, q / (2.0 * tf)), (0.0, b * b / 8.0), (0.0, tf)), 5: Point(top, b / 2.0, t=(0.0, tf))}


def _channel(d: dict) -> Dict[int, Point]:                                   # Figure 5, Table 3: web on the side of +3
    t3, t2, tf, tw = d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"]
    w2 = plate_properties(plates("channel", d))["centroid"][1]
    w1 = t2 - tw - w2
    h, arm = t3 / 2.0, (t3 - tf) / 2.0
    out: Dict[int, Point] = {}
    for s, (tip, mid, corner, flange, web) in ((-1.0, (1, 2, 3, 4, 5)), (1.0, (9, 10, 11, 8, 7))):
        out[tip] = Point(s * h, -w2, t=(0.0, tf))
        out[mid] = Point(s * h, 0.0, (0.0, w2 * arm), (0.0, w2 ** 2 / 2.0), (0.0, tf))
        out[flange] = Point(s * arm, w1, (0.0, (t2 - tw) * arm), (0.0, t3 * tw * (w1 + tw / 2.0) / (2.0 * tf)), (0.0, tf))
        out[web] = Point(s * (h - tf), w1 + tw / 2.0, (t2 * tf * arm / tw, 0.0),
                         (-s * (t3 - 2.0 * tf) * (w1 + tw / 2.0) / 2.0, 0.0), (tw, 0.0))
        out[corner] = _mean(out[flange], out[web], s * h, w1 + tw)
    out[6] = Point(0.0, w1 + tw, ((t2 * tf * arm + tw * (h - tf) ** 2 / 2.0) / tw, 0.0), t=(tw, 0.0))
    return out


def _box(d: dict) -> Dict[int, Point]:                                       # Figure 10, Table 10
    t3, t2, tf, tw = d["depth"], d["width"], d["flange_thickness"], d["web_thickness"]
    h, b, a2, a3 = t3 / 2.0, t2 / 2.0, (t3 - tf) / 2.0, (t2 - tw) / 2.0
    am = (t2 - tw) * (t3 - tf)
    J = 4.0 * am ** 2 / (2.0 * (t3 - tf) / tw + 2.0 * (t2 - tw) / tf)       # as shapes.torsion_constant
    ft, fw = J / (2.0 * tf * am), J / (2.0 * tw * am)
    out: Dict[int, Point] = {}
    # s: bottom / top, r: right (-3) / left (+3)
    for s, r, corner, flange, web in ((-1, -1, 1, 4, 6), (-1, 1, 3, 5, 7), (1, -1, 14, 12, 10), (1, 1, 16, 13, 11)):
        out[flange] = Point(s * a2, r * (b - tw), (0.0, -s * r * (t2 - 2.0 * tw) * a2 / 2.0), (0.0, t3 * tw * a3 / (2.0 * tf)),
                            (0.0, s * ft))
        out[web] = Point(s * (h - tf), r * a3, (t2 * tf * a2 / (2.0 * tw), 0.0), (-s * r * (t3 - 2.0 * tf) * a3 / 2.0, 0.0),
                         (-r * fw, 0.0))
        out[corner] = _mean(out[flange], out[web], s * h, r * b)
    for s, k in ((-1, 2), (1, 15)):
        out[k] = Point(s * h, 0.0, v3=(0.0, (t3 * tw * a3 + tf * (b - tw) ** 2) / (2.0 * tf)), t=(0.0, s * ft))
    for r, k in ((-1, 8), (1, 9)):
        out[k] = Point(0.0, r * b, ((t2 * tf * a2 + tw * (h - tf) ** 2) / (2.0 * tw), 0.0), t=(-r * fw, 0.0))
    return out


def _round(R: float, r: float) -> Dict[int, Point]:                          # Figures 7 and 8, Tables 5 and 6
    c = R / math.sqrt(2.0)
    full = (R * R + R * r + r * r) / 3.0
    part = (R * math.sqrt(2.0 * r * r - R * R) + 2.0 * r * r) / 6.0 if r > c else R * R / 6.0
    out = {1: Point(-R, 0.0, v3=(0.0, full), t=(0.0, -R)), 4: Point(0.0, -R, (full, 0.0), t=(R, 0.0)),
           5: Point(0.0, R, (full, 0.0), t=(-R, 0.0)), 8: Point(R, 0.0, v3=(0.0, full), t=(0.0, R))}
    for k, s, q in ((2, -1, -1), (3, -1, 1), (6, 1, -1), (7, 1, 1)):
        out[k] = Point(s * c, q * c, (part, 0.0), (0.0, part), (-q * c, s * c))
    if r == 0.0:
        out[0] = Point(0.0, 0.0, (full, 0.0), (0.0, full))
    return out


def _rectangle(d: dict) -> Dict[int, Point]:                                 # Figure 9, Table 7
    t3, t2 = d["depth"], d["width"]
    h, b, short = t3 / 2.0, t2 / 2.0, min(t2, t3)
    on_long, on_short = (short * f for f in rectangle_torsion(max(t2, t3) / short))
    side, edge = (on_long, on_short) if t3 >= t2 else (on_short, on_long)    # sides at +/-3, edges at +/-2
    v2, v3 = (t3 ** 2 / 8.0, 0.0), (0.0, t2 ** 2 / 8.0)
    return {0: Point(0.0, 0.0, v2, v3), 1: Point(-h, -b), 2: Point(-h, 0.0, v3=v3, t=(0.0, -edge)), 3: Point(-h, b),
            4: Point(0.0, -b, v2, t=(side, 0.0)), 5: Point(0.0, b, v2, t=(-side, 0.0)),
            6: Point(h, -b), 7: Point(h, 0.0, v3=v3, t=(0.0, edge)), 8: Point(h, b)}


def _angle(d: dict) -> Dict[int, Point]:
    h, b, tf, tw = d["depth"], d["width"], d["flange_thickness"], d["web_thickness"]
    c2, c3 = plate_properties(plates("angle", d))["centroid"]
    at = [(c2, c3), (0.0, 0.0), (0.0, b), (h, b), (h, b - tw), (tf, 0.0)]
    return {k: Point(y - c2, z - c3, None, None, None) for k, (y, z) in enumerate(at)}


def stress_points(section) -> Dict[int, Point]:
    """Stress points of a section; only the centroid (0) if the section has no outline."""
    d = section.dims or {}
    if section.shape == "I":
        out = _i_shape(d)
    elif section.shape == "tee":
        out = _tee(d)
    elif section.shape == "channel":
        out = _channel(d)
    elif section.shape == "box":
        out = _box(d)
    elif section.shape in ("pipe", "circle"):
        R = d["diameter"] / 2.0
        out = _round(R, R - d["thickness"] if section.shape == "pipe" else 0.0)
    elif section.shape == "rectangle":
        out = _rectangle(d)
    elif section.shape == "angle":
        out = _angle(d)
    else:
        out = {0: Point(0.0, 0.0, None, None, None)}
    return dict(sorted(out.items()))


def frame_stress_matrix(section) -> Tuple[Tuple[int, ...], np.ndarray]:
    """(numbers of the points, B): S11, S12, S13 at point k are B[k] @ (P, V2, V3, T, M2, M3). Rows of shear stresses that are not
    available are NaN."""
    points = stress_points(section)
    A, I22, I33, I23, J = section.A, section.I2, section.I3, section.I23, section.J
    D = I22 * I33 - I23 ** 2
    B = np.zeros((len(points), 3, 6))
    for b, p in zip(B, points.values()):
        b[0, 0] = 1.0 / A
        b[0, 4] = -(I33 * p.a3 - I23 * p.a2) / D
        b[0, 5] = -(I22 * p.a2 - I23 * p.a3) / D
        if p.v2 is None:
            b[1:] = np.nan
        else:
            b[1:, 1], b[1:, 2], b[1:, 3] = np.divide(p.v2, I33), np.divide(p.v3, I22), np.divide(p.t, J)
    return tuple(points), B


def frame_principal(S: np.ndarray) -> np.ndarray:
    """(SMax, SMin, SVM) from (S11, S12, S13) in the last axis: pages 2 and 3 of the note."""
    s, tau2 = S[..., 0], S[..., 1] ** 2 + S[..., 2] ** 2
    r = np.sqrt(s * s / 4.0 + tau2)
    return np.stack([s / 2.0 + r, s / 2.0 - r, np.sqrt(s * s + 3.0 * tau2)], axis=-1)


def _section(analysis, frame: str, x: float):
    """The section at a distance x from end i."""
    if frame in analysis.profiles:
        return analysis.profiles[frame].parts_at(x)[0].section_at(x)
    m = analysis.model
    return m.sections[m.frames[frame].section]


def frame_stresses_at(analysis, case: str, frame: str, x: float) -> Dict[int, np.ndarray]:
    """{point: (S11, S12, S13, SMax, SMin, SVM)} at a distance x from end i; NaN where a value is not available. For an
    envelope or a response spectrum result every entry is (max, min) x 6, with NaN for SMax, SMin and SVM."""
    points, B = frame_stress_matrix(_section(analysis, frame, x))

    def linear(name: str) -> np.ndarray:
        return (B @ analysis.frame_forces_at(name, frame, x, relative=False)).ravel()

    if analysis.has_range(case):
        S = np.asarray(analysis._range(case, linear)).reshape(2, len(points), 3)
        S = np.concatenate([S, np.full_like(S, np.nan)], axis=2)
        return {p: S[:, k] for k, p in enumerate(points)}
    S = linear(case).reshape(len(points), 3)
    S = np.hstack([S, frame_principal(S)])
    return {p: S[k] for k, p in enumerate(points)}


# --- shells ------------------------------------------------------------------------------------------------------
def _mohr(a: float, b: float, c: float) -> Tuple[float, float, float]:
    """Largest, smallest and von Mises value of a plane state (a, b, shear c)."""
    m, r = (a + b) / 2.0, math.hypot((a - b) / 2.0, c)
    return m + r, m - r, math.sqrt(max(a * a - a * b + b * b + 3.0 * c * c, 0.0))


def shell_components(f: Dict[str, float]) -> Dict[str, float]:
    """The resultant forces of ``Analysis.shell_forces`` with FMax, FMin, FVM, MMax, MMin and VMax."""
    out = dict(f)
    out["FMax"], out["FMin"], out["FVM"] = _mohr(f["F11"], f["F22"], f["F12"])
    out["MMax"], out["MMin"], _ = _mohr(f["M11"], f["M22"], f["M12"])
    out["VMax"] = math.hypot(f["V13"], f["V23"])
    return out


def shell_stress_linear(f: Dict[str, float], thickness: float, top: bool) -> Dict[str, float]:
    """S11, S22, S12 at one face and the mean S13, S23. M11 > 0 puts the bottom (-3) face in tension."""
    t, k = thickness, (-6.0 if top else 6.0) / thickness ** 2
    return {**{f"S{ij}": f[f"F{ij}"] / t + k * f[f"M{ij}"] for ij in ("11", "22", "12")},
            "S13": f["V13"] / t, "S23": f["V23"] / t}


def shell_stresses(f: Dict[str, float], thickness: float, top: bool) -> Dict[str, float]:
    out = shell_stress_linear(f, thickness, top)
    out["SMax"], out["SMin"], out["SVM"] = _mohr(out["S11"], out["S22"], out["S12"])
    out["SMaxV"] = math.hypot(out["S13"], out["S23"])
    return out


def shell_value(analysis, case: str, shell: str, where, component: str, stress: bool = False, top: bool = True):
    """One component at a point of a shell (``where`` as in ``Analysis.shell_forces``), (max, min) for an envelope or a response
    spectrum result. ValueError for a component that has no meaning there."""
    t = analysis.shell_elements[shell].t

    def value(forces: Dict[str, float]) -> float:
        return (shell_stresses(forces, t, top) if stress else shell_components(forces))[component]

    if not analysis.has_range(case):
        return value(analysis.shell_forces(case, shell, where))
    if component in NOT_LINEAR:
        raise ValueError(f"{component} is not available for '{case}': the largest and smallest forces do not act together")
    hi, lo = analysis._range(case, lambda k: np.array([value(analysis.shell_forces(k, shell, where))]))
    return float(hi[0]), float(lo[0])
