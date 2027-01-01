"""Settings of Display > Assigned Loads and the numbers it draws (Qt-free, so they can be tested).

Loads of the same kind on the same object act together, so they are added before they are drawn: one value
stands for all loads of a case in one direction.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from ..model import SHELL_FACES, LoadCase, Model
from .design_data import load_units
from .document import Document
from .results import frame_axes

ALL = "all"
JOINT = "joint"
FRAME_FORCES, FRAME_MOMENTS = "frame_forces", "frame_moments"
SHELL_UNIFORM, SHELL_PRESSURE = "shell_uniform", "shell_pressure"
SHELL_TEMPERATURE, SHELL_GRADIENT = "shell_temperature", "shell_gradient"
# what can be shown -> name in the window and in the title of the view
FRAME_TYPES = {FRAME_FORCES: "Span forces", FRAME_MOMENTS: "Span moments", "frame_temperature": "Temperature",
               "frame_gradient_2": "Temperature gradient 2-2", "frame_gradient_3": "Temperature gradient 3-3"}
SHELL_TYPES = {SHELL_UNIFORM: "Uniform load", SHELL_PRESSURE: "Surface pressure", SHELL_TEMPERATURE: "Temperature",
               SHELL_GRADIENT: "Temperature gradient 3-3"}
TYPES = {ALL: "All loads", JOINT: "Joint loads and settlements", **FRAME_TYPES, **SHELL_TYPES}
FRAME_TEMPERATURES = {"frame_temperature": "uniform", "frame_gradient_2": "gradient_2", "frame_gradient_3": "gradient_3"}
SHELL_TEMPERATURES = {SHELL_TEMPERATURE: "uniform", SHELL_GRADIENT: "gradient"}
Corners = Tuple[float, float, float, float]


@dataclass
class LoadDisplay:
    type: str = ALL
    direction: Optional[str] = None     # of the uniform shell loads; None = all
    face: Optional[str] = None          # of the surface pressures: "top", "bottom"; None = both
    contours: bool = False              # shell loads as colours; False: arrows
    values: bool = True
    corners: bool = False               # loads that vary over a shell: values at its corners, not at its centre
    joint_loads: bool = True            # with the span forces and moments of the frames

    def check(self) -> "LoadDisplay":
        if self.type not in TYPES:
            raise ValueError(f"Load type '{self.type}' is not one of {tuple(TYPES)}")
        if self.face is not None and self.face not in SHELL_FACES:
            raise ValueError(f"Face '{self.face}' is not one of {SHELL_FACES}")
        if self.contours and self.type not in SHELL_TYPES:
            raise ValueError("Contours show one type of shell load: choose the type")
        return self

    def shows(self, kind: str) -> bool:
        return self.type in (ALL, kind) or (kind == JOINT and self.joint_loads and self.type in (FRAME_FORCES, FRAME_MOMENTS))

    def title(self) -> str:
        if self.type == ALL:
            return ""
        t = f"{'Frames: ' if self.type in FRAME_TYPES else 'Shells: ' if self.type in SHELL_TYPES else ''}{TYPES[self.type]}"
        if self.type == SHELL_UNIFORM and self.direction:
            t += f" ({self.direction})"
        elif self.type == SHELL_PRESSURE and self.face:
            t += f", {self.face} face"
        return t


def unit_of(kind: str, m: Model) -> str:
    u = load_units(m)
    if kind == FRAME_FORCES:
        return u["per_length"]
    if kind == FRAME_MOMENTS:
        return u["moment"]
    if kind in (SHELL_UNIFORM, SHELL_PRESSURE):
        return u["per_area"]
    return u["gradient"] if "gradient" in kind else u["temperature"]


# --- loads added per object ----------------------------------------------------------------------------------------
def _direction_groups(loads: Iterable, name: str) -> Dict[Tuple[str, str], List[Tuple[float, object]]]:
    """(object, direction) -> [(sign, load)]. Z and Gravity are one direction; if an object has both, it is called Gravity."""
    groups: Dict[Tuple[str, str], list] = {}
    for l in loads:
        d = l.direction.strip().upper()
        groups.setdefault((getattr(l, name), "Z" if d == "GRAVITY" else d), []).append((d, l))
    out = {}
    for (obj, d), found in groups.items():
        gravity = any(x == "GRAVITY" for x, _ in found)
        out[obj, "Gravity" if gravity else d] = [(-1.0 if gravity and x == "Z" else 1.0, l) for x, l in found]
    return out


def _is_zero(total: float, parts: Iterable[float]) -> bool:
    return abs(total) <= 1e-12 * sum(abs(p) for p in parts)


@dataclass(frozen=True)
class Segment:
    """Load per length from a to b (0..1 of the frame), linear from va to vb."""
    a: float
    b: float
    va: float
    vb: float


def line_loads(doc: Document, lc: LoadCase) -> Dict[Tuple[str, str], List[Segment]]:
    """(frame, direction) -> the sum of its distributed loads, from end i to end j."""
    out = {}
    for (f, d), loads in _direction_groups(lc.distributed, "frame").items():
        L = frame_axes(doc, f)[1]
        parts = []
        for sign, l in loads:
            a, b = (l.start, l.end) if l.relative else (l.start / L, l.end / L)
            if b - a > 1e-9:
                parts.append((a, b, sign * l.value, sign * l.end_value))
        cuts: List[float] = []
        for x in sorted(x for a, b, _, _ in parts for x in (a, b)):
            if not cuts or x - cuts[-1] > 1e-9:
                cuts.append(x)
        segments: List[Segment] = []
        for x0, x1 in zip(cuts[:-1], cuts[1:]):
            mid = (x0 + x1) / 2
            here = [p for p in parts if p[0] < mid < p[1]]
            ends = [[va + (vb - va) * (x - a) / (b - a) for a, b, va, vb in here] for x in (x0, x1)]
            v0, v1 = (0.0 if _is_zero(sum(v), v) else sum(v) for v in ends)
            if not v0 and not v1:
                continue
            last = segments[-1] if segments else None
            size = max(abs(v0), abs(v1))
            if last and abs(last.b - x0) < 1e-9 and abs(last.vb - v0) <= 1e-9 * size and \
                    abs((last.vb - last.va) / (last.b - last.a) - (v1 - v0) / (x1 - x0)) * (x1 - last.a) <= 1e-9 * size:
                segments[-1] = Segment(last.a, x1, last.va, v1)         # one straight line
            else:
                segments.append(Segment(x0, x1, v0, v1))
        if segments:
            out[f, d] = segments
    return out


def point_loads(doc: Document, lc: LoadCase, moment: bool) -> List[Tuple[str, str, float, float]]:
    """(frame, direction, position 0..1, sum of the loads there)."""
    out = []
    for (f, d), loads in _direction_groups([l for l in lc.point if l.moment == moment], "frame").items():
        L = frame_axes(doc, f)[1]
        at: Dict[float, List[float]] = {}
        for sign, l in loads:
            at.setdefault(round(l.position if l.relative else l.position / L, 9), []).append(sign * l.value)
        out += [(f, d, x, sum(v)) for x, v in sorted(at.items()) if not _is_zero(sum(v), v)]
    return out


def joint_loads(lc: LoadCase) -> Dict[str, List[float]]:
    """Node -> FX, FY, FZ, MX, MY, MZ."""
    parts: Dict[str, list] = {}
    for l in lc.nodal:
        parts.setdefault(l.node, []).append(l.values)
    out = {}
    for n, rows in parts.items():
        total = [0.0 if _is_zero(sum(c), c) else sum(c) for c in zip(*rows)]
        if any(total):
            out[n] = total
    return out


def uniform_loads(lc: LoadCase) -> Dict[str, Dict[str, float]]:
    """Shell -> {direction: load per area}."""
    out: Dict[str, Dict[str, float]] = {}
    for (s, d), loads in _direction_groups(lc.shell, "shell").items():
        v = [sign * l.value for sign, l in loads]
        if not _is_zero(sum(v), v):
            out.setdefault(s, {})[d] = sum(v)
    return out


def _corner_sum(m: Model, rows: Iterable[Tuple[str, float, Optional[str]]]) -> Dict[str, Corners]:
    """Shell -> values at its four corners, from (shell, value, joint pattern)."""
    parts: Dict[str, list] = {}
    for s, value, pattern in rows:
        p = m.pattern_values(pattern, m.shells[s].nodes) if pattern else (1.0,) * 4
        parts.setdefault(s, []).append([value * x for x in p])
    out = {}
    for s, found in parts.items():
        total = tuple(0.0 if _is_zero(sum(c), c) else sum(c) for c in zip(*found))
        if any(total):
            out[s] = total
    return out


def pressures(m: Model, lc: LoadCase) -> Dict[str, Dict[str, Corners]]:
    """Shell -> {face: pressure at the four corners}, positive on the face."""
    out: Dict[str, Dict[str, Corners]] = {}
    for face in SHELL_FACES:
        for s, q in _corner_sum(m, ((l.shell, l.value, l.pattern) for l in lc.shell_pressure if l.face == face)).items():
            out.setdefault(s, {})[face] = q
    return out


def shell_temperatures(m: Model, lc: LoadCase, kind: str) -> Dict[str, Corners]:
    attr = SHELL_TEMPERATURES[kind]
    return _corner_sum(m, ((l.shell, getattr(l, attr), l.pattern) for l in lc.shell_temperature))


def frame_temperatures(m: Model, lc: LoadCase, kind: str) -> Dict[str, Tuple[float, float]]:
    """Frame -> values at end i and end j."""
    attr, out = FRAME_TEMPERATURES[kind], {}
    for l in lc.frame_temperature:
        f = m.frames[l.frame]
        p = m.pattern_values(l.pattern, (f.node_i, f.node_j)) if l.pattern else (1.0, 1.0)
        old = out.get(l.frame, (0.0, 0.0))
        out[l.frame] = tuple(o + getattr(l, attr) * x for o, x in zip(old, p))
    return {f: v for f, v in out.items() if any(v)}


# --- what a case has -----------------------------------------------------------------------------------------------
def types_in(doc: Document, case: str) -> Set[str]:
    """The types of load that the case has."""
    m, lc = doc.model, doc.model.load_cases[case]
    found = {JOINT: joint_loads(lc) or lc.ground, FRAME_FORCES: line_loads(doc, lc) or point_loads(doc, lc, False),
             FRAME_MOMENTS: point_loads(doc, lc, True), SHELL_UNIFORM: uniform_loads(lc), SHELL_PRESSURE: pressures(m, lc),
             **{k: frame_temperatures(m, lc, k) for k in FRAME_TEMPERATURES},
             **{k: shell_temperatures(m, lc, k) for k in SHELL_TEMPERATURES}}
    return {ALL, *(k for k, v in found.items() if v)}


def directions_in(lc: LoadCase) -> List[str]:
    return sorted({d for v in uniform_loads(lc).values() for d in v})


def faces_in(m: Model, lc: LoadCase) -> List[str]:
    have = {f for v in pressures(m, lc).values() for f in v}
    return [f for f in SHELL_FACES if f in have]


def contour_values(m: Model, lc: LoadCase, o: LoadDisplay) -> Dict[str, Corners]:
    """Shell -> the values at its corners that the contours show."""
    if o.type in SHELL_TEMPERATURES:
        return shell_temperatures(m, lc, o.type)
    uniform = o.type == SHELL_UNIFORM
    have = directions_in(lc) if uniform else faces_in(m, lc)
    chosen = o.direction if uniform else o.face
    if chosen is None:
        if len(have) > 1:
            raise ValueError(f"contours show one {'direction' if uniform else 'face'}: choose {' or '.join(have)}")
        chosen = have[0] if have else ""
    if uniform:
        return {s: (v[chosen],) * 4 for s, v in uniform_loads(lc).items() if chosen in v}
    return {s: v[chosen] for s, v in pressures(m, lc).items() if chosen in v}


def varies(q: Iterable[float]) -> bool:
    q = list(q)
    return max(q) - min(q) > 1e-9 * max(map(abs, q))


def centre(q: Corners) -> float:
    """Value at the centre of a shell: the loads are bilinear between the corners."""
    return math.fsum(q) / 4.0
