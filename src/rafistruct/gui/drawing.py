"""Put a DXF drawing into the open model (no Qt here)."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from scipy.spatial import cKDTree

from ..dxf import Drawing
from ..mesh import polygon_quads
from .document import Document

METRES = {"m": 1.0, "cm": 0.01, "mm": 0.001, "in": 0.0254, "ft": 0.3048}
PLANES = {"as drawn": (0, 1, 2), "drawing Y becomes Z (elevation XZ)": (0, 2, 1), "drawing X, Y become Y, Z (elevation YZ)": (2, 0, 1)}


@dataclass
class ImportReport:
    frames: int = 0
    shells: int = 0
    skipped: Counter = field(default_factory=Counter)

    def text(self) -> str:
        out = f"{self.frames} frames and {self.shells} shells made from the drawing"
        if self.skipped:
            out += ".\n\nNot imported:\n" + "\n".join(f"{n} x {what}, layer {layer}"
                                                      for (what, layer), n in sorted(self.skipped.items()))
        return out


def add_drawing(doc: Document, d: Drawing, unit: str, frames: Dict[str, Optional[str]], shells: Dict[str, Optional[str]],
                plane: str = "as drawn", to_origin: bool = False) -> ImportReport:
    """Frames from the lines and shells from the faces. Call inside ``Document.edit``.

    unit: length unit of the drawing. frames / shells: {layer: section}, None or missing: leave the layer out.
    to_origin: the lowest corner of what is imported comes to the origin. Points closer than the tolerance are one node."""
    m, rep = doc.model, ImportReport(skipped=Counter(d.skipped))
    model_unit = (m.units or "kN-m").split("-")[1]
    scale, order = METRES[unit] / METRES[model_unit], list(PLANES[plane])
    lines, faces = [], []
    for layer, a, b in d.lines:
        if frames.get(layer):
            lines.append((frames[layer], [a, b]))
        else:
            rep.skipped[("line of a layer left out", layer)] += 1
    for layer, pts in d.faces:
        if shells.get(layer):
            faces.append((shells[layer], pts, layer))
        else:
            rep.skipped[("face of a layer left out", layer)] += 1
    if not lines and not faces:
        raise ValueError("Nothing to import: give at least one layer a section")
    everything = np.array([p for x in (*lines, *faces) for p in x[1]], float)[:, order] * scale
    shift = everything.min(0) if to_origin else np.zeros(3)

    def place(pts):
        return np.array(pts, float)[:, order] * scale - shift

    ends = [place(p) for _, p in lines]
    parts: List[tuple] = []                 # section, layer, corners, elements
    for section, pts, layer in faces:
        P = place(pts)
        try:
            X, cells = polygon_quads(P)
        except ValueError as exc:
            rep.skipped[(f"face ({exc})", layer)] += 1
            continue
        parts.append((section, layer, X, cells))
    size = float(np.linalg.norm(np.ptp(everything, axis=0)))
    tol = max(doc.tolerance, 1e-6 * size) if doc.merge_tolerance is None else doc.merge_tolerance
    old = list(m.nodes)
    P = np.vstack([[m.nodes[n].xyz for n in old] or np.zeros((0, 3)), *ends, *(x[2] for x in parts)])
    names: List[str] = []
    number: Dict[int, str] = {}
    tree = cKDTree(P)
    for i, near in enumerate(tree.query_ball_point(P, tol)):
        k = min(near)                       # the first point at this place
        k = k if k in number else i
        if k not in number:
            number[k] = old[k] if k < len(old) else m.add_node(doc.next_name("N", m.nodes), *map(float, P[k])).name
        names.append(number[k])
    at = len(old)
    there = {frozenset((f.node_i, f.node_j)) for f in m.frames.values()}
    made = []
    for (section, _), layer in zip(lines, (x[0] for x in d.lines if frames.get(x[0]))):
        a, b = names[at], names[at + 1]
        at += 2
        if a == b or frozenset((a, b)) in there:
            rep.skipped[("line of zero length" if a == b else "line drawn twice", layer)] += 1
            continue
        there.add(frozenset((a, b)))
        made.append(m.add_frame(doc.next_name("F", m.frames), a, b, section).name)
    have = {frozenset(s.nodes) for s in m.shells.values()}
    new_shells = []
    for section, layer, X, cells in parts:
        mine = names[at:at + len(X)]
        at += len(X)
        corners = [[mine[j] for j in c] for c in cells]
        if any(len(set(c)) < 4 for c in corners) or any(frozenset(c) in have for c in corners):
            rep.skipped[("face drawn twice or smaller than the tolerance", layer)] += 1
            continue
        for c in corners:
            have.add(frozenset(c))
            new_shells.append(m.add_shell(doc.next_name("S", m.shells), c, section).name)
    rep.frames, rep.shells = len(made), len(new_shells)
    used = doc.used_nodes()
    for n in list(m.nodes)[len(old):]:
        if n not in used:
            del m.nodes[n]
    doc.auto_split()
    doc.selection = {("frame", n) for n in made if n in m.frames} | {("shell", n) for n in new_shells}
    return rep
