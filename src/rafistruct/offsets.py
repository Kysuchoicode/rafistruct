"""End length offsets of frames (roadmap step 13.2).

A beam is drawn from column axis to column axis, but it bends only between the column faces. The end offset is the
distance from the node to the face; the rigid zone factor is the part of it that does not bend or shear, 0 (default)
to 1. Forces are given between the faces, and loads and self weight act on the whole length. The element is in
``rafistruct/element.py``.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

import numpy as np

from .model import Model
from .wall import _axes, _depth

STEEP = 0.71        # |vertical component of axis 1| from which a frame is a column (45 degrees)


def from_sections(model: Model, frames: Iterable[str]) -> Tuple[Dict[str, Tuple[float, float]], List[str]]:
    """End offsets (i, j) from the sizes of the connected sections: a beam ends at the face of the largest column at
    the node, a column at the face of the deepest beam, each member lying on its axis (half its depth). Beams on
    beams get no offset. Measured along the frame, also for an inclined one.

    Returns {frame: (offset_i, offset_j)} and the connected frames whose section has no dimensions (not used)."""
    at: Dict[str, List[str]] = {}
    for n, f in model.frames.items():
        at.setdefault(f.node_i, []).append(n)
        at.setdefault(f.node_j, []).append(n)
    axes = {n: _axes(model, n) for n in model.frames}
    out: Dict[str, Tuple[float, float]] = {}
    unknown: Dict[str, None] = {}

    def length(name: str, node: str) -> float:
        e = axes[name][0]
        best = 0.0
        for other in at[node]:
            g = axes[other][0]
            if (abs(g[2]) > STEEP) == (abs(e[2]) > STEEP):
                continue
            p = e - (e @ g) * g
            size = float(np.linalg.norm(p))
            depth = _depth(model, other, p / size, axes[other])
            if depth is None:
                unknown[other] = None
                continue
            best = max(best, depth / 2.0 / size)
        return best

    for name in frames:
        f = model.frames[name]
        out[name] = (length(name, f.node_i), length(name, f.node_j))
    return out, list(unknown)
