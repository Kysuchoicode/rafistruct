"""Edits of nodes and lines (Edit > Edit Points, Edit Lines; roadmap step 13.8): merge and align nodes, join frames, divide
frames where they cross; merge duplicates and change labels (step 16.1). Qt-free. Call inside ``Document.edit``, which restores the model when an edit is refused.
"""
from __future__ import annotations

import copy
from dataclasses import replace
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy.spatial import cKDTree

from ..mesh import crossings
from ..model import Frame, FrameDesign
from .document import TOL, Document, natsorted
from .selecting import KINDS, Duplicate, _corners
from .transform import MoveReport, _merge, move_nodes

REL = 1e-9          # equal values, relative


def merge_nodes(doc: Document, nodes: Iterable[str], tol: float) -> int:
    """Nodes closer than tol to one another become one node. Returns the number of nodes that disappeared.

    The node that stays is a supported one if there is one, otherwise the one with the most elements. The others
    move onto it; supports, springs and loads of both are kept."""
    if not np.isfinite(tol) or tol <= 0.0:
        raise ValueError("The merge distance must be greater than 0")
    m = doc.model
    use: Dict[str, int] = {}
    for x in list(m.frames.values()) + list(m.links.values()):
        for n in (x.node_i, x.node_j):
            use[n] = use.get(n, 0) + 1
    for s in m.shells.values():
        for n in s.nodes:
            use[n] = use.get(n, 0) + 1
    names = natsorted(nodes)
    names.sort(key=lambda n: (-any(m.nodes[n].restraint), -use.get(n, 0)))      # stable
    if len(names) < 2:
        return 0
    X = np.array([m.nodes[n].xyz for n in names])
    near = cKDTree(X).query_ball_point(X, tol * (1.0 + REL))
    into: Dict[int, int] = {}
    for k in range(len(names)):             # in the order of preference: a node stays unless a better one is near
        if k not in into:
            for j in near[k]:
                if j > k:
                    into.setdefault(j, k)
    for j, k in into.items():
        move_nodes(doc, {names[j]: tuple(X[k])})
    return len(into)


def merge_duplicates(doc: Document, chosen: Sequence[Tuple[Duplicate, str]]) -> Tuple[int, List[str]]:
    """Merge groups of `selecting.duplicates`, each with the name that stays. Returns the number of objects that disappeared and
    the reasons for groups that were left.

    A node takes over everything of the nodes merged into it. An element keeps its own data: the loads, springs and design data of
    the elements merged into it are deleted, because they stand on one another; it joins their groups."""
    m = doc.model
    gone, left = 0, []
    for d, keep in chosen:
        if keep not in d.names:
            raise ValueError(f"'{keep}' is not one of the duplicate {d.kind}s {', '.join(d.names)}")
    for d, keep in chosen:
        if d.kind == "node":
            for n in d.names:
                if n != keep:
                    _merge(doc, n, keep)
                    gone += 1
    for d, keep in chosen:
        if d.kind == "node":
            continue
        ends = set(_corners(m, (d.kind, keep)))
        same = [n for n in d.names if n != keep and set(_corners(m, (d.kind, n))) == ends]
        if len(same) < len(d.names) - 1:
            left.append(f"{d.kind}s {', '.join(d.names)}: their nodes were not merged, so they are not connected to the same nodes")
            continue
        for g in m.groups.values():
            names = getattr(g, KINDS[d.kind])
            if set(names) & set(same) and keep not in names:
                setattr(g, KINDS[d.kind], (*names, keep))
        doc.delete({(d.kind, n) for n in same})
        gone += len(same)
    return gone, left


# --- labels ------------------------------------------------------------------------------------------------------
def _ranks(values: np.ndarray, tol: float) -> np.ndarray:
    """Position of each value among the different ones; values closer than tol to the next one count as equal."""
    order = np.argsort(values, kind="stable")
    steps = np.concatenate([[0], np.cumsum(np.diff(values[order]) > tol)])
    out = np.empty(len(values), int)
    out[order] = steps
    return out


def numbered(doc: Document, kind: str, names: Sequence[str], prefix: str, first: int = 1, step: int = 1,
             order: str = "ZYX") -> Dict[str, str]:
    """New labels prefix + number for objects, counted along the axes in `order`: "ZYX" goes storey by storey, in a storey from
    small to large Y, and at one Y from small to large X. An element counts where its middle is."""
    if sorted(order) != ["X", "Y", "Z"]:
        raise ValueError(f"The order '{order}' must name X, Y and Z once each")
    if step < 1 or first < 0:
        raise ValueError("The first number must be at least 0 and the increment at least 1")
    names = list(names)
    if not names:
        return {}
    m = doc.model
    X = np.array([np.mean([m.nodes[c].xyz for c in _corners(m, (kind, n))], axis=0) for n in names])
    rank = [_ranks(X[:, "XYZ".index(a)], doc.automatic_tolerance) for a in order]
    place = np.lexsort(rank[::-1])          # the last key counts most; equal places keep their order
    return {names[i]: f"{prefix}{first + k * step}" for k, i in enumerate(place)}


def change_labels(doc: Document, kind: str, new: Dict[str, str]) -> int:
    """Give nodes, frames, shells or links new names (old -> new), all at once, so names can also be exchanged. Everything that
    refers to them follows. Returns the number of names changed."""
    m = doc.model
    table = getattr(m, KINDS[kind])
    for n in new:
        if n not in table:
            raise KeyError(f"{kind.capitalize()} '{n}' does not exist")
    new = {a: str(b).strip() for a, b in new.items()}
    empty = [a for a, b in new.items() if not b]
    if empty:
        raise ValueError(f"{kind.capitalize()} '{empty[0]}' needs a label")
    after: Dict[str, str] = {}
    for a in table:
        b = new.get(a, a)
        if b in after:
            raise ValueError(f"The label '{b}' would be given to two {kind}s, now '{after[b]}' and '{a}'")
        after[b] = a
    new = {a: b for a, b in new.items() if a != b}
    if not new:
        return 0

    def to(n):
        return new.get(n, n)

    for x in table.values():
        x.name = to(x.name)
    setattr(m, KINDS[kind], {x.name: x for x in table.values()})        # the same order, so the same equations
    for g in m.groups.values():
        setattr(g, KINDS[kind], tuple(map(to, getattr(g, KINDS[kind]))))
    refs = {"node": ("nodal", "ground"), "frame": ("distributed", "point", "frame_temperature"),
            "shell": ("shell", "shell_pressure", "shell_temperature"), "link": ()}[kind]
    for lc in m.load_cases.values():
        for what in refs:
            for x in getattr(lc, what):
                setattr(x, kind, to(getattr(x, kind)))
    if kind == "node":
        for x in [*m.frames.values(), *m.links.values()]:
            x.node_i, x.node_j = to(x.node_i), to(x.node_j)
        for x in [*m.shells.values(), *m.diaphragms.values(), *m.constraints.values()]:
            x.nodes = tuple(map(to, x.nodes))
    elif kind == "frame":
        for x in m.line_springs:
            x.frame = to(x.frame)
        m.frame_design = {to(k): v for k, v in m.frame_design.items()}
    elif kind == "shell":
        for x in m.area_springs:
            x.shell = to(x.shell)
    doc.selection = {(k, to(n)) if k == kind else (k, n) for k, n in doc.selection}
    return len(new)


def align_nodes(doc: Document, nodes: Sequence[str], axis: Optional[int], value: float = 0.0) -> MoveReport:
    """Give nodes the coordinate value along axis (0 X, 1 Y, 2 Z), or with axis None move them to the straight line
    between the two of them that are farthest apart (each to the nearest point of the line)."""
    m = doc.model
    X = np.array([m.nodes[n].xyz for n in nodes], float).reshape(-1, 3)
    if axis is not None:
        X[:, axis] = value
    else:
        if len(X) < 3:
            raise ValueError("Select at least 3 nodes to align them on a line")
        d2 = ((X[:, None] - X[None]) ** 2).sum(axis=2)
        i, j = np.unravel_index(int(np.argmax(d2)), d2.shape)
        e = (X[j] - X[i]) / np.sqrt(d2[i, j])
        keep = X[[i, j]].copy()
        X = X[i] + np.outer((X - X[i]) @ e, e)
        X[[i, j]] = keep                    # the ends do not move, not even by rounding
    to = {n: tuple(map(float, x)) for n, x in zip(nodes, X)
          if np.linalg.norm(x - m.nodes[n].xyz) > REL * max(1.0, doc.size())}
    return move_nodes(doc, to) if to else MoveReport()


# --- join --------------------------------------------------------------------------------------------------------
def _same(a, b) -> bool:
    return bool(np.allclose(a, b, rtol=REL, atol=0.0))


def _busy_nodes(doc: Document) -> Dict[str, str]:
    """Nodes that carry something besides frames, with what it is."""
    m, out = doc.model, {}
    for n in m.nodes.values():
        if any(n.restraint):
            out[n.name] = "has a support"
        elif any(n.spring) or n.spring_coupled is not None:
            out[n.name] = "has a spring"
        elif n.mass:
            out[n.name] = "has a mass"
        elif n.patterns:
            out[n.name] = "has a joint pattern value"
    for lc in m.load_cases.values():
        out.update({x.node: f"has a load in case '{lc.name}'" for x in lc.nodal})
    for lk in m.links.values():
        out.update({n: "has a link" for n in (lk.node_i, lk.node_j) if n is not None})
    for s in m.shells.values():
        out.update({n: "belongs to a shell" for n in s.nodes})
    return out


def _why_not(doc: Document, a: Frame, b: Frame, length: Dict[str, float], axis: Dict[str, np.ndarray]) -> str:
    """Reason why frames a and b, which share node a.node_j = b.node_i, cannot become one frame ("" if they can)."""
    m = doc.model
    if float(np.linalg.norm(np.cross(axis[a.name], axis[b.name]))) > TOL or axis[a.name] @ axis[b.name] < 0:
        return "not on one straight line"
    if a.section != b.section:
        return "different sections"
    if a.section in m.nonprismatic:
        return "a section that varies along the frame"
    if abs((a.angle - b.angle + 180.0) % 360.0 - 180.0) > 1e-9:
        return "different local axis angles"
    if any(a.release_j) or any(b.release_i):
        return "released at the common node"
    if not _same(a.modifiers, b.modifiers):
        return "different property modifiers"
    if (a.limit_compression, a.limit_tension) != (b.limit_compression, b.limit_tension):
        return "different tension/compression limits"
    if a.offset_j or b.offset_i:
        return "an end offset at the common node"
    if a.has_offsets and b.has_offsets and a.rigid_zone != b.rigid_zone:
        return "different rigid zone factors"
    if a.wall_j or b.wall_i:
        return "connected to a wall at the common node"
    if any(x.frame in (a.name, b.name) for x in m.line_springs):
        return "line springs act at the ends of each frame, so joining would change the results"
    for lc in m.load_cases.values():
        t = [sorted((x.uniform, x.gradient_2, x.gradient_3, x.pattern or "") for x in lc.frame_temperature if x.frame == f.name)
             for f in (a, b)]
        if t[0] != t[1]:
            return f"different temperature loads in case '{lc.name}'"
        for p in {x.pattern for x in lc.frame_temperature if x.frame == a.name and x.pattern is not None}:
            v = doc.model.pattern_values(p, (a.node_i, a.node_j, b.node_j))
            if not _same(v[0] + (v[2] - v[0]) * length[a.name] / (length[a.name] + length[b.name]), v[1]):
                return f"the joint pattern '{p}' of the temperature is not linear over both frames"
    if not isinstance(_joined_design(doc, [a, b], length), (FrameDesign, type(None))):
        return "different design data"
    for g in m.groups.values():
        if (a.name in g.frames) != (b.name in g.frames):
            return f"only one of them is in group '{g.name}'"
    floors = [m.diaphragm_of(n) for n in (a.node_i, a.node_j, b.node_j)]
    if floors[1] is not None and floors != [floors[1]] * 3:
        return f"the common node belongs to rigid floor '{floors[1]}'"
    held = m.constraints_of(a.node_j)
    if held:
        return f"the common node belongs to joint constraint '{held[0]}'"
    return ""


def _joined_design(doc: Document, chain: Sequence[Frame], length: Dict[str, float]):
    """Design data of the joined frame: None (there are none), or False if they differ.

    Dividing a frame keeps its unbraced lengths by raising the ratios; joining takes them back. Ratios of 1 on
    every part mean "the length of the member", so the joined frame gets 1, never the shorter length of a part."""
    des = [doc.model.frame_design.get(f.name) for f in chain]
    if all(d is None for d in des):
        return None
    if any(d is None for d in des):
        return False
    total = sum(length[f.name] for f in chain)
    out = copy.copy(des[0])
    for k in ("l_major", "l_minor", "l_ltb"):
        r = [getattr(d, k) for d in des]
        if all(x == 1.0 for x in r):
            continue
        L = [x * length[f.name] for x, f in zip(r, chain)]
        if not _same(L, L[0]):
            return False
        v = L[0] / total
        setattr(out, k, 1.0 if abs(v - 1.0) < REL else v)
    out.warping_i, out.warping_j = des[0].warping_i, des[-1].warping_j
    inner = [d.warping_j for d in des[:-1]] + [d.warping_i for d in des[1:]]
    plain = [replace(d, l_major=1.0, l_minor=1.0, l_ltb=1.0, warping_i="auto", warping_j="auto") for d in des]
    if any(w != "auto" for w in inner) or any(p != plain[0] for p in plain):
        return False
    return out


def _absolute(x, L: float) -> Tuple[float, float]:
    return (x.start * L, x.end * L) if x.relative else (x.start, x.end)


def _joined_loads(lc, chain: Sequence[Frame], length: Dict[str, float], name: str) -> None:
    """Loads of the parts at their positions on the joined frame. Parts of one load that continue each other
    (same direction, same value at the joint, same slope) become one load."""
    total = sum(length[f.name] for f in chain)
    eps = REL * total
    names = {f.name for f in chain}
    first = min((k for k, x in enumerate(lc.distributed) if x.frame in names), default=0)
    dist, point, x0 = [], [], 0.0
    for f in chain:
        L = length[f.name]
        open_ends = [d for d in dist if abs(d[2] - x0) <= eps]
        for x in (x for x in lc.distributed if x.frame == f.name):
            a, b = (x0 + p for p in _absolute(x, L))
            new = [x.direction, a, b, x.value, x.end_value]
            slope = (new[4] - new[3]) / (b - a)
            for d in open_ends:
                s = (d[4] - d[3]) / (d[2] - d[1])
                size = max(abs(v) for v in (d[3], d[4], new[3], new[4]))
                if d[0] == new[0] and abs(a - x0) <= eps and abs(d[4] - new[3]) <= 1e-9 * size and \
                        abs(s - slope) * total <= 1e-9 * size:
                    d[2], d[4] = b, new[4]
                    open_ends = [o for o in open_ends if o is not d]
                    break
            else:
                dist.append(new)
        for x in (x for x in lc.point if x.frame == f.name):
            p = x0 + (x.position * L if x.relative else x.position)
            point.append(replace(x, frame=name, position=min(p, total), relative=False))
        x0 += L
    made = []
    for direction, a, b, v, w in dist:
        whole = a <= eps and b >= total - eps
        src = next(x for x in lc.distributed if x.frame in names and x.direction == direction)
        made.append(replace(src, frame=name, value=v, value_end=None if _same(v, w) else w,
                            start=0.0 if whole else a, end=1.0 if whole else b, relative=whole))
    rest = [x for x in lc.distributed if x.frame not in names]
    before = sum(1 for x in lc.distributed[:first] if x.frame not in names)
    lc.distributed = rest[:before] + made + rest[before:]
    lc.point = [x for x in lc.point if x.frame not in names] + point
    temp = [replace(x, frame=name) for x in lc.frame_temperature if x.frame == chain[0].name]
    lc.frame_temperature = [x for x in lc.frame_temperature if x.frame not in names] + temp


def join_frames(doc: Document, frames: Iterable[str]) -> Tuple[List[str], List[str]]:
    """Join selected frames that continue each other into one frame. Returns (new names, reasons for pairs that
    were left). Only frames that really are one member are joined, so linear results do not change. (Within a rigid
    floor the common node was held in plan by the floor; afterwards the beam can bend in plan between its ends.)"""
    m = doc.model
    chosen = [m.frames[n] for n in natsorted(set(frames))]
    span = {f.name: np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz) for f in chosen}
    length = {n: float(np.linalg.norm(d)) for n, d in span.items()}
    axis = {n: d / length[n] for n, d in span.items()}
    at: Dict[str, List[Frame]] = {}
    for f in m.frames.values():
        at.setdefault(f.node_i, []).append(f)
        at.setdefault(f.node_j, []).append(f)
    busy, reasons = _busy_nodes(doc), []
    after: Dict[str, Frame] = {}
    for node, fs in at.items():
        pair = [f for f in fs if f.name in span]
        if len(pair) != 2 or pair[0] is pair[1]:
            continue
        a, b = pair if pair[0].node_j == node else pair[::-1]
        straight = float(np.linalg.norm(np.cross(axis[a.name], axis[b.name]))) <= TOL
        if not straight and len(fs) == 2:
            why = "not on one straight line"
        elif not straight:
            continue                        # a corner: nobody asked to join these
        elif len(fs) > 2:
            why = "another frame is connected there"
        elif node in busy:
            why = f"the node {busy[node]}"
        elif a.node_j != node or b.node_i != node:
            why = "they run in opposite directions"
        else:
            why = _why_not(doc, a, b, length, axis)
        if why:
            reasons.append(f"'{a.name}' and '{b.name}' at node '{node}': {why}")
        else:
            after[a.name] = b
    has_before = {f.name for f in after.values()}
    new = []
    for f in chosen:
        if f.name in has_before or f.name not in after:
            continue
        chain = [f]
        while chain[-1].name in after:
            chain.append(after[chain[-1].name])
        design = _joined_design(doc, chain, length)
        if design is False:
            reasons.append(f"'{chain[0].name}' to '{chain[-1].name}': different design data")
            continue
        new.append(_join(doc, chain, length, design))
    return new, reasons


def _join(doc: Document, chain: List[Frame], length: Dict[str, float], design) -> str:
    m, a, b = doc.model, chain[0], chain[-1]
    names = [f.name for f in chain]
    base = a.name.rsplit("-", 1)[0]         # a frame divided earlier gets its old name back
    name = base if a.name != base and base not in m.frames else a.name
    middle = {f.node_j for f in chain[:-1]}
    for lc in m.load_cases.values():
        _joined_loads(lc, chain, length, name)
    for n in names:
        m.frame_design.pop(n, None)
        del m.frames[n]
    m.frames[name] = replace(a, name=name, node_j=b.node_j, release_j=b.release_j, wall_j=b.wall_j,
                             offset_j=b.offset_j, rigid_zone=a.rigid_zone if a.has_offsets else b.rigid_zone)
    if design is not None:
        m.set_frame_design(name, design)
    for g in m.groups.values():
        g.frames = tuple(dict.fromkeys(name if x in names else x for x in g.frames))
    for n in middle:
        doc._drop_node(n)
    if doc.selection & {("frame", n) for n in names}:
        doc.selection = doc.selection - {("frame", n) for n in names} | {("frame", name)}
    return name


# --- cross -------------------------------------------------------------------------------------------------------
def divide_at_crossings(doc: Document, frames: Iterable[str]) -> Tuple[int, int]:
    """Divide the given frames where they cross or touch one another, and at nodes that lie on them. The frames are
    then connected there. Returns (frames divided, new nodes)."""
    m = doc.model
    frames = natsorted(set(frames))
    before = set(m.nodes)
    P = np.array([[m.nodes[m.frames[f].node_i].xyz, m.nodes[m.frames[f].node_j].xyz] for f in frames])
    for x in crossings(P, doc.tolerance):
        doc.node_at(x)
    n = doc.auto_split(frames=frames)
    return n, len(set(m.nodes) - before)
