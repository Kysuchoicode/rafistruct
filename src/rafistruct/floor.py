"""Slab loads carried to the beams around each panel (roadmap step 13.2).

The slab itself is not in the model; its load per area becomes
ordinary distributed loads on the beams:

- two-way: every point of the panel goes to the nearest side. For a rectangle these are the 45 degree lines, so the
  short beams get triangles and the long ones trapezoids; any convex panel works (the lines bisect its corners);
- one-way: a panel with four sides spans between two opposite sides, which take half of each strip.

The sum of the beam loads is checked against load times area for every panel.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

from .model import FrameDistributedLoad, Model

METHODS = ("two-way", "one-way")
SPANS = ("short", "X", "Y")
STRAIGHT = 1e-6             # sine of the angle below which two beams form one side

Piece = Tuple[float, float, float, float]       # (s0, s1, w0, w1): width w linear from s0 to s1 along a side


@dataclass
class Panel:
    """Slab panel: its corners (nodes, counter-clockwise from above) and the beams along each side, in the same
    sense, as (frame, True if the frame runs against it). Side k goes from corner k to corner k + 1."""

    corners: List[str]
    sides: List[List[Tuple[str, bool]]]
    area: float

    def points(self, model: Model) -> np.ndarray:
        return np.array([model.nodes[n].xyz[:2] for n in self.corners])

    @property
    def name(self) -> str:
        return "-".join(self.corners)


def _cross(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def _inside(p, poly) -> bool:
    c, n = False, len(poly)
    for k in range(n):
        (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % n]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def _check_crossings(model: Model, frames: Sequence[str], tol: float) -> None:
    """ValueError if two beams cross without a common node: the panels between them are not defined."""
    ends = [(model.frames[f].node_i, model.frames[f].node_j) for f in frames]
    A = np.array([model.nodes[a].xyz[:2] for a, _ in ends])
    D = np.array([model.nodes[b].xyz[:2] for _, b in ends]) - A
    L = np.linalg.norm(D, axis=1)
    for i in range(len(frames)):
        den = D[i, 0] * D[:, 1] - D[i, 1] * D[:, 0]
        ok = np.abs(den) > 1e-9 * L[i] * L
        ok[:i + 1] = False
        r = A - A[i]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (r[:, 0] * D[:, 1] - r[:, 1] * D[:, 0]) / den
            u = (r[:, 0] * D[i, 1] - r[:, 1] * D[i, 0]) / den
        ei, ej = tol / L[i], tol / L
        hit = ok & (t > -ei) & (t < 1 + ei) & (u > -ej) & (u < 1 + ej)
        for j in np.where(hit)[0]:
            if not set(ends[i]) & set(ends[j]):
                raise ValueError(f"Frames '{frames[i]}' and '{frames[j]}' cross without a common node; divide them "
                                 "at the crossing first")


def panels(model: Model, frames: Iterable[str]) -> Tuple[List[Panel], List[str]]:
    """Closed panels between the horizontal frames among ``frames``, on every elevation, and the reasons why some
    closed areas cannot be used (not convex, other beams inside)."""
    P = np.array([n.xyz for n in model.nodes.values()]) if model.nodes else np.zeros((1, 3))
    tol = 1e-6 * max(1.0, float(np.linalg.norm(np.ptp(P, axis=0))))
    levels: List[Tuple[float, List[str]]] = []
    for name in sorted(frames, key=lambda f: model.nodes[model.frames[f].node_i].z):
        f = model.frames[name]
        zi, zj = model.nodes[f.node_i].z, model.nodes[f.node_j].z
        if abs(zi - zj) > tol:
            continue
        if levels and zi - levels[-1][0] <= tol:
            levels[-1][1].append(name)
        else:
            levels.append((zi, [name]))
    out: List[Panel] = []
    bad: List[str] = []
    for _, names in levels:
        _check_crossings(model, names, tol)
        a, b = _faces(model, names)
        out += a
        bad += b
    return out, bad


def _faces(model: Model, names: Sequence[str]) -> Tuple[List[Panel], List[str]]:
    xy = {n: np.array(model.nodes[n].xyz[:2]) for f in names
          for n in (model.frames[f].node_i, model.frames[f].node_j)}
    near: Dict[str, Dict[str, Tuple[str, bool]]] = {n: {} for n in xy}
    for name in names:
        f = model.frames[name]
        if f.node_j in near[f.node_i]:
            raise ValueError(f"Frames '{near[f.node_i][f.node_j][0]}' and '{name}' lie on each other")
        near[f.node_i][f.node_j] = (name, False)
        near[f.node_j][f.node_i] = (name, True)
    ends = [n for n in near if len(near[n]) == 1]           # beams that close no panel
    while ends:
        n = ends.pop()
        if len(near[n]) != 1:
            continue
        (other, _), = near.pop(n).items()
        near[n] = {}
        del near[other][n]
        if len(near[other]) == 1:
            ends.append(other)
    # around each node counter-clockwise; the next side of a face is the clockwise neighbour of the way back
    turn = {n: sorted(near[n], key=lambda o, n=n: math.atan2(*(xy[o] - xy[n])[::-1])) for n in near}
    seen, loops = set(), []
    for a in near:
        for b in near[a]:
            if (a, b) in seen:
                continue
            loop, u, v = [], a, b
            while (u, v) not in seen:
                seen.add((u, v))
                loop.append(u)
                around = turn[v]
                u, v = v, around[(around.index(u) - 1) % len(around)]
            loops.append(loop)
    good, bad = [], []
    used = [n for n in near if near[n]]
    for loop in loops:
        X = np.array([xy[n] for n in loop])
        area = 0.5 * sum(_cross(X[k - 1], X[k]) for k in range(len(X)))
        if area <= 0.0:                                     # the outside of the floor
            continue
        d = [X[(k + 1) % len(X)] - X[k] for k in range(len(X))]
        d = [v / np.linalg.norm(v) for v in d]
        bend = [_cross(d[k - 1], d[k]) for k in range(len(X))]
        straight = [abs(s) < STRAIGHT and float(d[k - 1] @ d[k]) > 0 for k, s in enumerate(bend)]
        corner = [k for k in range(len(X)) if not straight[k]]
        label = "-".join(loop[k] for k in corner)
        if any(bend[k] < 0 for k in corner) or len(set(loop)) < len(loop):
            bad.append(f"Panel {label} is not convex")
            continue
        inner = next((n for n in used if n not in loop and _inside(xy[n], X)), None)
        if inner is not None:
            bad.append(f"Panel {label} has beams inside that are not connected to its sides (node '{inner}')")
            continue
        sides = []
        for c, k in enumerate(corner):
            stop = corner[(c + 1) % len(corner)]
            side, i = [], k
            while True:
                j = (i + 1) % len(X)
                side.append(near[loop[i]][loop[j]])
                i = j
                if i == stop:
                    break
            sides.append(side)
        good.append(Panel([loop[k] for k in corner], sides, float(area)))
    return good, bad


def _two_way(X: np.ndarray) -> List[List[Piece]]:
    """Width of the area next to each side, perpendicular to it. A point s of side k carries the area up to the
    point where another side j is as near: t = d_j / (1 - n_j . n_k), with d_j the distance of s from side j and n
    the inward normals. The width is the smallest of these linear functions of s."""
    n = len(X)
    e = [X[(k + 1) % n] - X[k] for k in range(n)]
    L = [float(np.linalg.norm(v)) for v in e]
    e = [v / l for v, l in zip(e, L)]
    normal = [np.array([-v[1], v[0]]) for v in e]
    out = []
    for k in range(n):
        lines = []                                          # t = a + b s
        for j in range(n):
            if j != k:
                c = 1.0 - float(normal[j] @ normal[k])
                lines.append((float((X[k] - X[j]) @ normal[j]) / c, float(e[k] @ normal[j]) / c))
        cuts = {0.0, L[k]}
        for i, (a0, b0) in enumerate(lines):
            for a1, b1 in lines[:i]:
                if abs(b0 - b1) > 1e-12:
                    s = (a1 - a0) / (b0 - b1)
                    if 1e-9 * L[k] < s < (1 - 1e-9) * L[k]:
                        cuts.add(s)
        s = sorted(cuts)
        w = [max(0.0, min(a + b * x for a, b in lines)) for x in s]
        keep = [0]
        for i in range(1, len(s) - 1):                      # leave out crossings above the smallest line
            p, q = keep[-1], i + 1
            if abs(w[i] - (w[p] + (w[q] - w[p]) * (s[i] - s[p]) / (s[q] - s[p]))) > 1e-9 * max(w):
                keep.append(i)
        keep.append(len(s) - 1)
        out.append([(s[a], s[b], w[a], w[b]) for a, b in zip(keep[:-1], keep[1:])])
    return out


def _one_way(X: np.ndarray, span: str) -> List[List[Piece]]:
    """Half of each strip between points at the same fraction of the two supporting sides A(t), B(t). The area
    element of (1 - v) A + v B is ((1 - v) A' + v B') x (B - A), so the half next to A gives
    (3 A' + B') x (B - A) / 8 per unit of t: linear in t."""
    mid = [(X[k] + X[(k + 1) % 4]) / 2 for k in range(4)]
    d = [mid[2] - mid[0], mid[3] - mid[1]]
    if span == "short":
        k = 0 if np.linalg.norm(d[0]) <= np.linalg.norm(d[1]) * (1 + 1e-9) else 1
    else:
        axis = 0 if span == "X" else 1
        k = int(np.argmax([abs(v[axis]) / np.linalg.norm(v) for v in d]))
    out: List[List[Piece]] = [[], [], [], []]
    p, q, r, s = (X[(k + i) % 4] for i in range(4))
    da, db = q - p, r - s
    la, lb = float(np.linalg.norm(da)), float(np.linalg.norm(db))
    D = (s - p, r - q)                                      # B - A at t = 0 and t = 1
    a = [(3 * _cross(da, v) + _cross(db, v)) / 8 / la for v in D]
    b = [(_cross(da, v) + 3 * _cross(db, v)) / 8 / lb for v in D]
    out[k] = [(0.0, la, a[0], a[1])]
    out[k + 2] = [(0.0, lb, b[1], b[0])]                    # side k + 2 runs from r to s
    return out


def slab_loads(model: Model, panel: Panel, value: float, method: str = "two-way",
               span: str = "short") -> List[FrameDistributedLoad]:
    """Beam loads (direction Gravity) of the uniform load ``value`` (force / area) on a panel."""
    if method not in METHODS:
        raise ValueError(f"Slab load: method '{method}' is not one of {METHODS}")
    if span not in SPANS:
        raise ValueError(f"Slab load: span '{span}' is not one of {SPANS}")
    if not math.isfinite(value):
        raise ValueError(f"Slab load: the value must be a finite number, got {value}")
    X = panel.points(model)
    if method == "one-way" and len(X) != 4:
        raise ValueError(f"Panel {panel.name} has {len(X)} sides; a one-way slab needs 4")
    widths = _two_way(X) if method == "two-way" else _one_way(X, span)
    out: List[FrameDistributedLoad] = []
    total = 0.0
    for side, pieces in zip(panel.sides, widths):
        x0 = 0.0
        for name, against in side:
            f = model.frames[name]
            L = math.dist(model.nodes[f.node_i].xyz, model.nodes[f.node_j].xyz)
            for s0, s1, w0, w1 in pieces:
                a, b = max(s0, x0), min(s1, x0 + L)
                if b - a <= 1e-9 * L:
                    continue
                q0, q1 = (value * (w0 + (w1 - w0) * (s - s0) / (s1 - s0)) for s in (a, b))
                total += 0.5 * (q0 + q1) * (b - a)
                u, v = (a - x0) / L, (b - x0) / L
                if against:
                    u, v, q0, q1 = 1.0 - v, 1.0 - u, q1, q0
                u, v = (0.0 if u < 1e-9 else u), (1.0 if v > 1 - 1e-9 else v)
                same = abs(q1 - q0) <= 1e-9 * max(abs(q0), abs(q1))
                out.append(FrameDistributedLoad(name, "Gravity", float(q0), float(u), float(v), True,
                                                None if same else float(q1)))
            x0 += L
    if abs(total - value * panel.area) > 1e-9 * abs(value * panel.area):
        raise ValueError(f"Panel {panel.name}: the beams get {total:g}, but the slab load is {value * panel.area:g}")
    return out


@dataclass
class SlabReport:
    panels: int
    area: float
    total: float
    loads: int


def add_slab_loads(model: Model, case: str, chosen: Sequence[Panel], value: float, method: str = "two-way",
                   span: str = "short") -> SlabReport:
    """Add the beam loads of a uniform slab load on the panels to a load case."""
    new: List[FrameDistributedLoad] = []
    for p in chosen:
        new += slab_loads(model, p, value, method, span)
    model._case(case).distributed.extend(new)
    area = sum(p.area for p in chosen)
    return SlabReport(len(chosen), area, value * area, len(new))
