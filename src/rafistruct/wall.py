"""Frames framing into a wall in the plane of the wall (roadmap step 1.7.3).

A four-node shell has almost no stiffness for the rotation about its normal, so a frame that ends at a
single node of a wall is almost pinned for bending in the plane of the wall, on any mesh. A stiffness of
that rotation at the node alone (a drilling degree of freedom) is no remedy: the moment it takes depends
on the mesh and goes to zero with refinement, because a couple applied at a point of a plane stress body
gives an unbounded rotation.

A connected end (``Frame.wall_i`` / ``wall_j``) is joined to the wall over the depth of the frame, as in the
real joint: the end section stays plane (beam theory) and holds the nodes of the wall edge up to the one
nearest to half the depth on each side, at least one on each side where the wall continues. This is
done with bars RIGIDITY times stiffer than the strip of wall they cover, for in-plane action only (their
other bending stiffness and their torsion are negligible), without self weight and without results.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from .element import FrameElement, local_axes
from .model import Model
from .shell import shell_local_axes

RIGIDITY = 100.0             # stiffness of the bars relative to the wall strip; 1000 changes results < 0.5%
WEAK = 1.0e-9                # out-of-plane bending and torsion stiffness relative to the in-plane one
IN_PLANE = 0.017             # sine of 1 degree: frame axis in the plane of the wall, planes parallel
WALL_SLOPE = 0.5             # |normal . Z| below this: a wall (not a slab)
ALONG_FRAME = 0.71           # mesh edges closer than 45 degrees to the frame axis do not cross it


@dataclass(frozen=True)
class RigidBar:
    """One bar between two neighbouring nodes of the wall edge."""

    frame: str
    end: str                 # "i" or "j"
    node_i: str
    node_j: str
    angle: float             # section angle (degrees) that turns axis 3 to the wall normal
    material: str            # of the wall
    A: float
    I3: float                # in the plane of the wall
    shells: Tuple[str, ...] = ()    # of the wall, along the bar

    @property
    def I2(self) -> float:
        return WEAK * self.I3

    @property
    def J(self) -> float:
        return WEAK * self.I3

    def element(self, model: Model) -> FrameElement:
        m = model.materials[self.material]
        return FrameElement(model.nodes[self.node_i].xyz, model.nodes[self.node_j].xyz, m.E, m.G,
                            self.A, self.I2, self.I3, self.J, 0.0, 0.0, self.angle)


class _Walls:
    """Shells by node, with their normals (computed once per model)."""

    def __init__(self, model: Model):
        self.model = model
        self.at_node: Dict[str, List[str]] = {}
        for name, s in model.shells.items():
            for n in s.nodes:
                self.at_node.setdefault(n, []).append(name)
        self._normals: Dict[str, np.ndarray] = {}

    def normal(self, shell: str) -> np.ndarray:
        if shell not in self._normals:
            nodes = self.model.shells[shell].nodes
            self._normals[shell] = shell_local_axes(
                np.array([self.model.nodes[n].xyz for n in nodes], float))[2]
        return self._normals[shell]

    def coplanar(self, node: str, normal: np.ndarray) -> List[str]:
        return [s for s in self.at_node.get(node, ())
                if np.linalg.norm(np.cross(self.normal(s), normal)) < IN_PLANE]

    def planes(self, node: str, axis: np.ndarray) -> List[np.ndarray]:
        """Normals of the walls at the node whose plane contains the direction ``axis``."""
        out: List[np.ndarray] = []
        for s in self.at_node.get(node, ()):
            n = self.normal(s)
            if abs(n[2]) < WALL_SLOPE and abs(float(n @ axis)) < IN_PLANE and \
                    not any(np.linalg.norm(np.cross(n, q)) < IN_PLANE for q in out):
                out.append(n)
        return out

    def neighbours(self, node: str, normal: np.ndarray) -> Dict[str, int]:
        """Nodes joined to the node by a mesh edge of the wall -> number of shells on that edge
        (1 = edge of the wall)."""
        out: Dict[str, int] = {}
        for s in self.coplanar(node, normal):
            c = self.model.shells[s].nodes
            k = list(c).index(node)
            for other in (c[(k + 1) % 4], c[(k - 1) % 4]):
                out[other] = out.get(other, 0) + 1
        return out


    def runs_inside(self, node: str, normal: np.ndarray, direction: np.ndarray) -> bool:
        """A line leaving the node in ``direction`` runs through the wall or along its edge."""
        p0 = np.array(self.model.nodes[node].xyz, float)
        for s in self.coplanar(node, normal):
            c = self.model.shells[s].nodes
            k = list(c).index(node)
            sides = [np.array(self.model.nodes[c[(k + d) % 4]].xyz, float) - p0 for d in (1, -1)]
            sides = [v / np.linalg.norm(v) for v in sides]
            ab = np.linalg.lstsq(np.column_stack(sides), direction, rcond=None)[0]
            if min(ab) > -IN_PLANE:
                return True
        return False


def bar_temperature(model: Model, case: str, bar: RigidBar) -> float:
    """Mean temperature change of the walls along a bar at its two nodes: the bar expands with the wall."""
    v = 0.0
    for t in model.load_cases[case].shell_temperature:
        if t.shell in bar.shells:
            v += t.uniform * (1.0 if t.pattern is None else
                              float(np.mean(model.pattern_values(t.pattern, (bar.node_i, bar.node_j)))))
    return v / max(1, len(bar.shells))


def _axes(model: Model, frame: str) -> np.ndarray:
    f = model.frames[frame]
    return local_axes(model.nodes[f.node_i].xyz, model.nodes[f.node_j].xyz, f.angle)[0]


def _depth(model: Model, frame: str, p: np.ndarray, R: np.ndarray) -> Optional[float]:
    """Dimension of the frame section along the unit vector p (perpendicular to the frame axis)."""
    if model.frames[frame].section in model.nonprismatic:
        return None             # not one depth
    s = model.sections[model.frames[frame].section]
    d = s.dims or {}
    if "diameter" in d:
        return float(d["diameter"])
    width = d.get("width", d.get("flange_width"))
    if d.get("depth") is None or width is None:
        return None
    return float(abs(p @ R[1]) * d["depth"] + abs(p @ R[2]) * width)


def can_connect(model: Model, frame: str) -> bool:
    """The connection needs the dimensions of the frame section."""
    R = _axes(model, frame)
    return _depth(model, frame, R[1], R) is not None


def rigid_bars(model: Model) -> List[RigidBar]:
    """Bars of every connected frame end. ValueError if an end cannot be connected."""
    ends = [(f, e, n) for f, x in model.frames.items()
            for e, n, on in (("i", x.node_i, x.wall_i), ("j", x.node_j, x.wall_j)) if on]
    if not ends:
        return []
    walls, out = _Walls(model), []
    for frame, end, node in ends:
        who = f"Frame '{frame}' end {end}: cannot be connected to a wall at node '{node}'"
        R = _axes(model, frame)
        planes = walls.planes(node, R[0])
        if not planes:
            raise ValueError(f"{who}: no wall there has the frame axis in its plane")
        for normal in planes:
            out += _bars_in_plane(model, walls, frame, end, node, R, normal, who)
    return out


def _bars_in_plane(model, walls, frame, end, node, R, normal, who) -> List[RigidBar]:
    p = np.cross(normal, R[0])
    p /= np.linalg.norm(p)
    depth = _depth(model, frame, p, R)
    if depth is None:
        raise ValueError(f"{who}: section '{model.frames[frame].section}' has no dimensions, so the depth "
                         "of the connection is not known")
    origin = np.array(model.nodes[node].xyz, float)
    near = walls.neighbours(node, normal)
    edge = [n for n, count in near.items() if count == 1] or list(near)
    shell = walls.coplanar(node, normal)[0]
    ss = model.shell_sections[model.shells[shell].section]
    A = RIGIDITY * ss.thickness * depth
    I3 = RIGIDITY * ss.thickness * depth ** 3 / 12.0
    bars: List[RigidBar] = []
    for first in edge:
        e = np.array(model.nodes[first].xyz, float) - origin
        e /= np.linalg.norm(e)
        if abs(float(e @ R[0])) > ALONG_FRAME:
            continue
        reach = depth / 2.0 / abs(float(e @ p))
        a, b, seen = node, first, {node}
        while True:
            along = tuple(s for s in walls.coplanar(a, normal) if b in model.shells[s].nodes)
            bars.append(_bar(model, frame, end, a, b, normal, ss.material, A, I3, along))
            seen.add(b)
            here = np.array(model.nodes[b].xyz, float)
            step = [n for n in walls.neighbours(b, normal) if n not in seen
                    and _collinear(np.array(model.nodes[n].xyz, float) - here, e)]
            if not step:
                break
            r_b = float(np.linalg.norm(here - origin))
            r_next = float(np.linalg.norm(np.array(model.nodes[step[0]].xyz, float) - origin))
            # stop at the node nearest to half the depth (the smaller joint on a tie)
            if abs(r_next - reach) >= abs(r_b - reach) - 1e-9 * reach:
                break
            a, b = b, step[0]
    if not bars:
        raise ValueError(f"{who}: no edge of the wall mesh crosses the frame there")
    return bars


def _collinear(v: np.ndarray, e: np.ndarray) -> bool:
    return float(v @ e) > 0.9999 * float(np.linalg.norm(v))


def _bar(model, frame, end, a, b, normal, material, A, I3, shells) -> RigidBar:
    R0, _ = local_axes(model.nodes[a].xyz, model.nodes[b].xyz)
    angle = float(np.degrees(np.arctan2(-normal @ R0[1], normal @ R0[2])))
    return RigidBar(frame, end, a, b, angle, material, A, I3, shells)


def pinned_ends(model: Model) -> List[Tuple[str, str]]:
    """(frame, "i" or "j") of the frame ends that are almost pinned to a wall: the end is not
    released, not connected to the wall, and nothing but shells of that wall holds the rotation about
    the wall normal at its node."""
    if not model.shells:
        return []
    walls = _Walls(model)
    held: Set[str] = {n for lk in model.links.values() for n in (lk.node_i, lk.node_j) if n}
    count: Dict[str, int] = {}
    for f in model.frames.values():
        for n in (f.node_i, f.node_j):
            count[n] = count.get(n, 0) + 1
    out = []
    for name, f in model.frames.items():
        for end, node, on, release in (("i", f.node_i, f.wall_i, f.release_i),
                                       ("j", f.node_j, f.wall_j, f.release_j)):
            if on or node not in walls.at_node or count[node] > 1 or node in held:
                continue
            nd = model.nodes[node]
            if any(nd.restraint[3:]) or any(nd.spring[3:]) or nd.spring_coupled is not None:
                continue
            R = _axes(model, name)
            planes = walls.planes(node, R[0])
            if len(planes) != 1 or len(walls.coplanar(node, planes[0])) != len(walls.at_node[node]):
                continue                   # a slab or another wall holds the rotation
            if walls.runs_inside(node, planes[0], R[0] if end == "i" else -R[0]):
                continue                   # the frame ends inside the wall and is held along its length
            about = 4 if abs(planes[0] @ R[1]) > abs(planes[0] @ R[2]) else 5      # M2 or M3
            if not release[about]:
                out.append((name, end))
    return out
