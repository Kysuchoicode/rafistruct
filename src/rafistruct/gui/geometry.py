"""Display geometry only (no structural formulas): section outlines and extruded solids for the
extruded view.

Section outlines are in the section plane, coordinates (y2, y3) along the local axes 2 and 3 of
the frame, centroid at the origin. The depth of a rectangle or I-section is along
local axis 2 and the width / flanges along local axis 3. Local axes come from
rafistruct.element.local_axes (the same function as the analysis), so the drawing cannot
disagree with the analysis axes.
"""
from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

import numpy as np

from ..element import local_axes
from ..model import Section
from ..nonprismatic import Profile
from ..shapes import plate_properties, plates

CIRCLE_SEGMENTS = 24


def turntable(position, focus, right: float, up: float) -> Tuple[np.ndarray, np.ndarray]:
    """(position, up vector) of a camera after the model was turned by angles in degrees: ``right`` about the
    vertical through the focus, ``up`` tilts it towards a view from below. Z stays upright: the camera stops just before it
    looks along Z."""
    d = np.asarray(position, float) - np.asarray(focus, float)
    r = float(np.linalg.norm(d))
    azimuth = math.atan2(d[1], d[0]) - math.radians(right)
    height = math.asin(max(-1.0, min(1.0, d[2] / r))) + math.radians(up)
    limit = math.radians(89.0)
    height = max(-limit, min(limit, height))
    d = r * np.array([math.cos(height) * math.cos(azimuth), math.cos(height) * math.sin(azimuth), math.sin(height)])
    return np.asarray(focus, float) + d, np.array([0.0, 0.0, 1.0])


def rectangle(a, b, axis: Optional[int] = None) -> Optional[List[np.ndarray]]:
    """Corners of the rectangle with sides along the global axes and opposite corners a, b, or None if the points
    do not define one. axis: the axis normal to the view (0, 1, 2); None (3D view): the axis on which a and b
    agree."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    same = np.abs(a - b) <= 1e-9 * max(1.0, float(np.abs(a).max()), float(np.abs(b).max()))
    if same.sum() != 1 or (axis is not None and not same[axis]):
        return None
    u, v = [k for k in range(3) if not same[k]]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    out = []
    for x, y in ((lo[u], lo[v]), (hi[u], lo[v]), (hi[u], hi[v]), (lo[u], hi[v])):
        p = a.copy()
        p[u], p[v] = x, y
        out.append(p)
    return out


def section_outline(sec: Section) -> Tuple[np.ndarray, str]:
    """Closed outline (n, 2) of the section in (y2, y3) and how it was obtained:
    "exact" for rectangle / circle / I with dimensions, "equivalent" for a general section
    (rectangle with the same A and I3: depth sqrt(12 I3 / A), width A / depth), "none" if the
    section has no area."""
    d = sec.dims or {}
    if sec.shape == "rectangle" and d:
        h, b = d["depth"], d["width"]
        return np.array([[-h / 2, -b / 2], [h / 2, -b / 2], [h / 2, b / 2], [-h / 2, b / 2]]), "exact"
    if sec.shape == "circle" and d:
        r = d["diameter"] / 2
        t = np.linspace(0.0, 2 * math.pi, CIRCLE_SEGMENTS, endpoint=False)
        return np.column_stack([r * np.cos(t), r * np.sin(t)]), "exact"
    if sec.shape == "I" and d:
        h, b, tf, tw = d["depth"], d["flange_width"], d["flange_thickness"], d["web_thickness"]
        y, z = h / 2, b / 2
        yi, zi = h / 2 - tf, tw / 2
        pts = [(-y, -z), (-y, z), (-yi, z), (-yi, zi), (yi, zi), (yi, z), (y, z), (y, -z),
               (yi, -z), (yi, -zi), (-yi, -zi), (-yi, -z)]
        return np.array(pts, float), "exact"
    if sec.shape == "pipe" and d:
        r = d["diameter"] / 2
        t = np.linspace(0.0, 2 * math.pi, CIRCLE_SEGMENTS, endpoint=False)
        return np.column_stack([r * np.cos(t), r * np.sin(t)]), "exact"
    if sec.shape in ("box", "channel", "tee", "angle") and d:
        c = np.array(plate_properties(plates(sec.shape, d))["centroid"])
        h, tf, tw = d["depth"], d["flange_thickness"], d["web_thickness"]
        b = d.get("width", d.get("flange_width"))
        pts = {"box": [(0, 0), (h, 0), (h, b), (0, b)],
               "channel": [(0, 0), (tf, 0), (tf, b - tw), (h - tf, b - tw), (h - tf, 0), (h, 0), (h, b), (0, b)],
               "tee": [(0, (b - tw) / 2), (h - tf, (b - tw) / 2), (h - tf, 0), (h, 0), (h, b), (h - tf, b),
                       (h - tf, (b + tw) / 2), (0, (b + tw) / 2)],
               "angle": [(0, 0), (tf, 0), (tf, b - tw), (h, b - tw), (h, b), (0, b)]}[sec.shape]
        return np.array(pts, float) - c, "exact"
    if sec.A > 0 and sec.I3 > 0:
        h = math.sqrt(12.0 * sec.I3 / sec.A)
        b = sec.A / h
        return np.array([[-h / 2, -b / 2], [h / 2, -b / 2], [h / 2, b / 2], [-h / 2, b / 2]]), \
            "equivalent"
    return np.zeros((0, 2)), "none"


def section_hole(sec: Section) -> Optional[np.ndarray]:
    """Inner outline of a pipe or box, with as many points as the outer one; None for the other shapes."""
    d = sec.dims or {}
    if sec.shape not in ("pipe", "box") or not d:
        return None
    outer = section_outline(sec)[0]
    if sec.shape == "pipe":
        return outer * (1.0 - 2.0 * d["thickness"] / d["diameter"])
    return outer - np.sign(outer) * [d["flange_thickness"], d["web_thickness"]]


def release_marks(xi, xj, release_i, release_j, offset: float) -> List[Tuple[np.ndarray, str]]:
    """Marks of the released frame ends: (position, released components such as "M2 M3"). The position
    is ``offset`` from the end, at most a tenth of the length, so both ends of short frames stay apart."""
    xi, xj = np.asarray(xi, float), np.asarray(xj, float)
    L = float(np.linalg.norm(xj - xi))
    e = (xj - xi) / L * min(offset, 0.1 * L)
    out = []
    for p, rel in ((xi + e, release_i), (xj - e, release_j)):
        names = " ".join(n for n, r in zip(("P", "V2", "V3", "T", "M2", "M3"), rel) if r)
        if names:
            out.append((p, names))
    return out


def extrude_outline(xi: Sequence[float], xj: Sequence[float], outline: np.ndarray,
                    angle: float = 0.0, shrink: float = 0.0,
                    hole: Optional[np.ndarray] = None, end: Optional[np.ndarray] = None,
                    hole_end: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Prism of the outline swept from xi to xj along local axis 1 (frame local axes with the
    section rotation angle, degrees). shrink: fraction of the length removed at each end (for
    the "Shrink Objects" option). hole: inner outline of a hollow section.
    end, hole_end: outlines at xj with as many points, for a section that varies along the frame. Returns (points (2n, 3), faces in VTK format)."""
    xi, xj = np.asarray(xi, float), np.asarray(xj, float)
    R, L = local_axes(xi, xj, angle)
    a = xi + shrink * (xj - xi)
    b = xj - shrink * (xj - xi)
    n = len(outline)
    ring = outline[:, :1] * R[1] + outline[:, 1:2] * R[2]
    ring_b = ring if end is None else end[:, :1] * R[1] + end[:, 1:2] * R[2]
    if hole is not None:                # four rings: outer and inner at each end, joined by quadrilaterals
        inner = hole[:, :1] * R[1] + hole[:, 1:2] * R[2]
        inner_b = inner if hole_end is None else hole_end[:, :1] * R[1] + hole_end[:, 1:2] * R[2]
        pts, faces = np.vstack([a + ring, b + ring_b, b + inner_b, a + inner]), []
        for j in range(4):
            p, q = j * n, (j + 1) % 4 * n
            for k in range(n):
                k1 = (k + 1) % n
                faces += [4, p + k, p + k1, q + k1, q + k]
        return pts, np.array(faces, dtype=np.int64)
    pts = np.vstack([a + ring, b + ring_b])
    faces = [n, *range(n)] + [n, *range(2 * n - 1, n - 1, -1)]
    for k in range(n):
        k1 = (k + 1) % n
        faces += [4, k, k1, n + k1, n + k]
    return pts, np.array(faces, dtype=np.int64)


def frame_solids(m, name: str, xi, xj, shrink: float = 0.0) -> List[Tuple[np.ndarray, np.ndarray]]:
    """Solids (points, faces) of a frame with its section; one for each segment of a section that varies. Empty if the section has
    no outline."""
    f = m.frames[name]
    if f.section in m.sections:
        s = m.sections[f.section]
        outline = section_outline(s)[0]
        return [extrude_outline(xi, xj, outline, f.angle, shrink, section_hole(s))] if len(outline) else []
    xi, xj, out = np.asarray(xi, float), np.asarray(xj, float), []
    try:
        prof = Profile(m.nonprismatic[f.section], m.sections, float(np.linalg.norm(xj - xi)))
    except ValueError:                  # its absolute lengths do not fit: the analysis says so
        return []
    a, d = xi + shrink * (xj - xi), (1.0 - 2.0 * shrink) * (xj - xi) / prof.L
    for p in prof.parts:
        o0, o1 = (section_outline(s)[0] for s in (p.a, p.b))
        h0, h1 = section_hole(p.a), section_hole(p.b)
        if not len(o0) or not len(o1):
            continue
        if len(o0) != len(o1) or (h0 is None) != (h1 is None):       # two shapes: half the segment with each
            c = 0.5 * (p.x0 + p.x1)
            out += [extrude_outline(a + d * p.x0, a + d * c, o0, f.angle, 0.0, h0),
                    extrude_outline(a + d * c, a + d * p.x1, o1, f.angle, 0.0, h1)]
        else:
            out.append(extrude_outline(a + d * p.x0, a + d * p.x1, o0, f.angle, 0.0, h0, o1, h1))
    return out


def shell_slab(corners: np.ndarray, thickness: float) -> Tuple[np.ndarray, np.ndarray]:
    """Slab of a four-node shell: the mid-surface quad offset by +-thickness/2 along the normal
    of the quad (cross product of its diagonals). Returns (points (8, 3), faces)."""
    P = np.asarray(corners, float)
    nrm = np.cross(P[2] - P[0], P[3] - P[1])
    nn = np.linalg.norm(nrm)
    nrm = nrm / nn if nn > 0 else np.array([0.0, 0.0, 1.0])
    h = 0.5 * thickness * nrm
    pts = np.vstack([P - h, P + h])
    faces = [4, 0, 3, 2, 1, 4, 4, 5, 6, 7]
    for k in range(4):
        k1 = (k + 1) % 4
        faces += [4, k, k1, 4 + k1, 4 + k]
    return pts, np.array(faces, dtype=np.int64)


def shrink_points(P: np.ndarray, factor: float, center: Optional[np.ndarray] = None) -> np.ndarray:
    """Points moved toward their centroid by factor (0 = unchanged)."""
    c = P.mean(0) if center is None else center
    return c + (1.0 - factor) * (P - c)
