"""Quick drawing in grid cells, templates in the open model, measuring (ROADMAP 16.2). Qt-free. What changes the model is
called inside ``Document.edit``."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

from ..model import FREE
from .document import Document
from .templates import PINNED_ENDS, Template, build

Line = Tuple[np.ndarray, np.ndarray]
MOST_BEAMS = 100            # in one grid cell: more is a spacing typed in another unit
DIRECTIONS = (("Shorter side of the cell", "short"), ("X", "X"), ("Y", "Y"))
BRACES = (("X", "x"), ("V", "v"), ("Inverted V", "inverted"))


# --- quick drawing in a grid cell ---------------------------------------------------------------------------------
# A cell is a rectangle of four corners: the origin, along the first axis, the opposite corner, along the second axis.
def secondary_beams(cell: np.ndarray, along: str = "short", number: int = 0, spacing: float = 0.0) -> List[Line]:
    """Beams at equal distances inside a cell in plan, from edge to edge. number: how many; 0: as few as needed so that no
    distance is larger than spacing."""
    c = np.asarray(cell, float)
    a, b = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
    along_first = a <= b * (1.0 + 1e-9) if along == "short" else along == "X"
    width = float(b if along_first else a)
    if number < 1:
        if not spacing > 0.0:
            raise ValueError("Give the number of secondary beams or a spacing greater than 0")
        if width / spacing > MOST_BEAMS + 1:
            raise ValueError(f"A spacing of {spacing:g} gives more than {MOST_BEAMS} beams in a cell {width:g} wide. Check the "
                             "unit of the spacing")
        number = math.ceil(width / spacing * (1.0 - 1e-9)) - 1
    start, end = ((c[0], c[3]), (c[1], c[2])) if along_first else ((c[0], c[1]), (c[3], c[2]))
    return [tuple(p + (q - p) * k / (number + 1) for p, q in (start, end)) for k in range(1, number + 1)]


def braces(cell: np.ndarray, kind: str) -> List[Line]:
    """Two braces in a cell in elevation (its second axis is Z). V: they meet at the middle of the lower edge; inverted V: at
    the middle of the upper edge; X: they cross without being connected."""
    low_1, low_2, up_2, up_1 = np.asarray(cell, float)
    if kind == "x":
        return [(low_1, up_2), (low_2, up_1)]
    if kind == "v":
        apex = (low_1 + low_2) / 2.0
        return [(up_1, apex), (up_2, apex)]
    if kind == "inverted":
        apex = (up_1 + up_2) / 2.0
        return [(low_1, apex), (low_2, apex)]
    raise ValueError(f"Braces '{kind}' are not one of {[k for _, k in BRACES]}")


def origin(name: str, names: Iterable[str]) -> Optional[str]:
    """The member of names that a frame is, or was divided from ("F3-1-2" from "F3"); None: from none of them."""
    names = set(names)
    while name not in names:
        name, dash, _ = name.rpartition("-")
        if not dash:
            return None
    return name


@dataclass
class Drawn:
    frames: Set[str]                # with the parts of frames that were divided on the way
    loose: List[str]                # end nodes that nothing else holds: no other element, no support

    def text(self, what: str) -> str:
        out = f"Drew {len(self.frames)} {what}"
        if self.loose:
            shown = ", ".join(self.loose[:5]) + (f" and {len(self.loose) - 5} more" if len(self.loose) > 5 else "")
            out += f". Connected to no other element or support: node{'s' if len(self.loose) > 1 else ''} {shown}"
        return out


def draw_members(doc: Document, lines: Sequence[Line], section: str, pinned: bool) -> Drawn:
    """Frames along lines. Their ends divide the frames they meet, so both are connected. pinned: M2 and M3 are released at
    both ends. A line that already has a frame is left out."""
    m, ends = doc.model, PINNED_ENDS if pinned else FREE
    made = {doc.add_frame(a, b, section, ends, ends) for a, b in lines} - {None}
    if not made:
        return Drawn(set(), [])
    frames = {f for f in m.frames if origin(f, made)}
    nodes = {m.find_node(*p, tol=doc.tolerance) for line in lines for p in line}
    held = {n for f in m.frames.values() if f.name not in frames for n in (f.node_i, f.node_j)}
    held |= {n for s in m.shells.values() for n in s.nodes} | {n for k in m.links.values() for n in (k.node_i, k.node_j)}
    held |= {n for n in nodes if n is not None and (any(m.nodes[n].restraint) or any(m.nodes[n].spring)
                                                    or m.nodes[n].spring_coupled is not None)}
    used = {n for f in frames for n in (m.frames[f].node_i, m.frames[f].node_j)}
    return Drawn(frames, sorted((nodes & used) - held))


# --- template in the open model -----------------------------------------------------------------------------------
@dataclass
class Added:
    frames: int
    shells: int
    supports: int
    standing: int               # base points on something that was there

    def text(self) -> str:
        out = f"Added {self.frames} frames and {self.shells} shells, {self.supports} supports"
        if self.standing:
            out += f". {self.standing} base points stand on the model that was there and got no support"
        return out


def add_template(doc: Document, t: Template, sections: Dict[str, str], at: Sequence[float] = (0.0, 0.0, 0.0), angle: float = 0.0,
                 supports: bool = True, grid: bool = True) -> Added:
    """Build a template with the sections of the open model ({role: section}).

    at: place of the origin of the template. angle: rotation about Z in degrees. supports: at the base of the template,
    except where the base meets a node or a frame that was there. The chords of a truss run through its nodes and only its web is
    pinned: nodes with nothing but pinned members would turn freely in a model with rotations. grid: grid lines through it, if it is parallel to X and Y."""
    m = doc.model
    missing = [r for r in t.roles() if not sections.get(r)]
    if missing:
        raise ValueError(f"Choose a section for: {', '.join(missing)}")
    quarter = round(angle / 90.0)
    square = abs(angle - 90.0 * quarter) < 1e-9
    c, s = ((1, 0, -1, 0)[quarter % 4], (0, 1, 0, -1)[quarter % 4]) if square else \
        (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    R, shift = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]), np.asarray(at, float)
    if not np.isfinite(shift).all() or not np.isfinite(angle):
        raise ValueError("The place and the angle must be finite numbers")

    def place(p):
        return R @ np.asarray(p, float) + shift

    old_frames, old_shells, standing = set(m.frames), set(m.shells), set()
    if supports:
        for p in t.supports:
            x = place(p)
            free = m.find_node(*x, tol=doc.tolerance) is None
            node = doc.node_at(x)           # new nodes only: no frame is divided yet
            if not free or m.nodes_inside_frames(None, [node], doc.tolerance):
                standing.add(p)
    build(doc, t, sections, place, pinned=("web",))
    supported = [p for p in t.supports if supports and p not in standing]
    for p in supported:
        m.nodes[m.find_node(*place(p), tol=doc.tolerance)].restraint = t.supports[p]
    if grid and square:
        P = np.array([place(p) for p in t.points()])
        for k, axis in enumerate("xyz"):
            _add_grid_lines(doc, axis, P[:, k])
    frames = {f for f in m.frames if not origin(f, old_frames)}
    shells = set(m.shells) - old_shells
    doc.selection = {("frame", f) for f in frames} | {("shell", x) for x in shells}
    return Added(len(frames), len(shells), len(supported), len(standing))


def _add_grid_lines(doc: Document, axis: str, values: Iterable[float]) -> None:
    g = doc.grid
    here, labels = getattr(g, axis), getattr(g, axis + "_labels")
    for v in sorted(set(np.round(values, 9))):
        if min(abs(v - x) for x in here) <= doc.tolerance:
            continue
        k, name = len(here), None
        while name is None or name in labels:       # the next free number or letter
            name = _label(axis, k)
            k += 1
        here.append(float(v))
        labels.append(name)
    g.normalize()


def _label(axis: str, k: int) -> str:
    from .document import _letters
    return str(k + 1) if axis == "x" else _letters(k) if axis == "y" else f"Z{k}"


# --- measuring ---------------------------------------------------------------------------------------------------
def measure(points: Sequence[Sequence[float]], unit: str = "") -> List[str]:
    """Lines of text about the points clicked: the last distance and its components; from three points also the length of
    the whole line, the angle at the last corner and, if the points lie in one plane, the area they enclose."""
    P = np.asarray(points, float).reshape(-1, 3)
    if len(P) < 2:
        return []
    u = f" {unit}" if unit else ""
    d = P[-1] - P[-2]
    out = [f"Distance {np.linalg.norm(d):.6g}{u}   (dX {d[0]:.6g}, dY {d[1]:.6g}, dZ {d[2]:.6g})"]
    if len(P) > 2:
        steps = np.linalg.norm(np.diff(P, axis=0), axis=1)
        out.append(f"Length of all {len(steps)} lines {steps.sum():.6g}{u}")
        back = P[-3] - P[-2]
        if steps[-1] > 0.0 and steps[-2] > 0.0:
            corner = math.degrees(math.atan2(np.linalg.norm(np.cross(back, d)), float(back @ d)))
            out.append(f"Angle at the last corner {corner:.6g}°")
        area, flat = enclosed_area(P)
        out.append(f"Area enclosed {area:.6g}{u}{'²' if unit else ''}" if flat else "Area: the points do not lie in one plane")
    return out


def enclosed_area(points: Sequence[Sequence[float]]) -> Tuple[float, bool]:
    """Area of the polygon and whether its corners lie in one plane."""
    X = np.asarray(points, float) - np.asarray(points[0], float)
    n = np.cross(X, np.roll(X, -1, axis=0)).sum(axis=0) / 2.0
    area, size = float(np.linalg.norm(n)), float(np.abs(X).max())
    if area <= 1e-12 * size ** 2:
        return 0.0, bool(np.linalg.matrix_rank(X, tol=1e-9 * max(size, 1e-300)) < 3)
    return area, bool(np.abs(X @ (n / area)).max() <= 1e-6 * size)
