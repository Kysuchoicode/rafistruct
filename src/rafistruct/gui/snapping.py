"""Points that the mouse catches while drawing (Draw > Snap to; roadmap step 13.8). Qt-free: positions on the screen come in
as arrays."""
from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

import numpy as np

from .editing import crossings

SNAPS = (("points", "Nodes and Grid Intersections"), ("middles", "Middle of Frames"),
         ("crossings", "Crossings of Frames"), ("perpendicular", "Perpendicular to Frames"),
         ("lines", "Any Point on Frames"), ("fine", "Fine Grid"))
LABELS = {"points": "Grid intersection", "middles": "Middle of a frame", "crossings": "Crossing of frames",
          "perpendicular": "Perpendicular", "lines": "On a frame", "fine": "Fine grid"}
DEFAULT = ("points", "middles", "crossings")


def fixed_points(segments: np.ndarray, snaps: Iterable[str], tol: float) -> List[Tuple[str, np.ndarray]]:
    """Snap points that depend only on the frames: middles and crossings."""
    S = np.asarray(segments, float).reshape(-1, 2, 3)
    out = []
    if "middles" in snaps and len(S):
        out.append(("middles", S.mean(axis=1)))
    if "crossings" in snaps and len(S):
        out.append(("crossings", crossings(S, tol)))
    return out


def perpendicular_points(segments: np.ndarray, start: Sequence[float], tol: float) -> np.ndarray:
    """Feet of the perpendiculars from start to the frames, where the foot lies on the frame and is not start."""
    S = np.asarray(segments, float).reshape(-1, 2, 3)
    if not len(S):
        return np.zeros((0, 3))
    d = S[:, 1] - S[:, 0]
    t = ((np.asarray(start) - S[:, 0]) * d).sum(axis=1) / (d * d).sum(axis=1)
    F = S[:, 0] + t[:, None] * d
    return F[(t >= 0.0) & (t <= 1.0) & (np.linalg.norm(F - start, axis=1) > tol)]


def fine_point(p: Sequence[float], axis: int, spacing: float) -> np.ndarray:
    """The point of the fine grid nearest to p, in the plane across axis. The fine grid starts at the origin."""
    q = np.asarray(p, float)
    out = np.round(q / spacing) * spacing
    out[axis] = q[axis]
    return out + 0.0                        # no -0


def nearest_on_line(a: np.ndarray, b: np.ndarray, p: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Point of segment a-b nearest to the line of sight through p with direction u."""
    d = b - a
    u = u / np.linalg.norm(u)
    dn = d - (d @ u) * u                    # the segment as seen along the line of sight
    den = float(dn @ dn)
    t = 0.5 if den < 1e-24 * float(d @ d) else float((p - a) @ dn) / den
    return a + min(max(t, 0.0), 1.0) * d
