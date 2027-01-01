"""Move, copy and replicate parts of the model (no Qt here).

A copy keeps everything assigned to the objects: sections, releases, modifiers, springs, loads, design data. Turned
or mirrored copies get the local axis angle, load directions and values that keep the copy physically the turned
or mirrored original; what cannot be written in the model data is refused with a ValueError, never approximated.

Call `replicate` and `move_nodes` inside `Document.edit`: one edit is one undo step, and an error restores the model.
"""
from __future__ import annotations

import copy
import math
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np
from scipy.spatial import cKDTree

from ..diaphragm import IN_PLANE
from ..element import VERTICAL_TOL, local_axes
from ..link import link_axes
from ..model import AXIS_KINDS, Frame, FrameLineSpring, GroundDisplacement, Link, Model, Node, NodalLoad, Section, Shell, ShellAreaSpring
from ..shell import shell_local_axes
from .document import TOL, Document, Obj

_GLOBAL = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0), "GRAVITY": (0.0, 0.0, -1.0)}
_ZERO = 1e-12  # relative size of a component that is rounding noise of the rotation matrix


def _clean(v) -> np.ndarray:
    """Set rounding noise of a rotation to zero."""
    v = np.array(v, float)
    big = float(np.max(np.abs(v))) if v.size else 0.0
    v[np.abs(v) <= _ZERO * big] = 0.0
    return v + 0.0  # no negative zeros


def _floats(v) -> Tuple[float, ...]:
    return tuple(float(x) for x in v)


@dataclass(frozen=True)
class Motion:
    """x' = Q x + t, with Q a rotation about a vertical axis or a reflection in a vertical plane."""

    Q: np.ndarray
    t: np.ndarray

    @staticmethod
    def translation(dx: float, dy: float, dz: float) -> "Motion":
        return Motion(np.eye(3), np.array([dx, dy, dz], float))

    @staticmethod
    def rotation(degrees: float, x0: float = 0.0, y0: float = 0.0) -> "Motion":
        """Rotation about the vertical axis through (x0, y0), counter-clockwise seen from above."""
        a = math.radians(degrees)
        c, s = _clean([math.cos(a), math.sin(a)])
        Q = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        p = np.array([x0, y0, 0.0], float)
        return Motion(Q, p - Q @ p)

    @staticmethod
    def mirror(axis: str, position: float) -> "Motion":
        """Reflection in the vertical plane X = position or Y = position."""
        k = {"X": 0, "Y": 1}[axis]
        Q, t = np.eye(3), np.zeros(3)
        Q[k, k], t[k] = -1.0, 2.0 * position
        return Motion(Q, t)

    @property
    def moves_only(self) -> bool:
        return bool(np.array_equal(self.Q, np.eye(3)))

    @property
    def det(self) -> float:
        """+1 for a rotation, -1 for a reflection. Moments and rotations turn with det(Q) Q."""
        return 1.0 if np.linalg.det(self.Q) > 0 else -1.0

    @property
    def Q6(self) -> np.ndarray:
        out = np.zeros((6, 6))
        out[:3, :3], out[3:, 3:] = self.Q, self.det * self.Q
        return out

    def point(self, xyz) -> np.ndarray:
        return self.Q @ np.asarray(xyz, float) + self.t


def linear(dx: float, dy: float, dz: float, copies: int) -> List[Motion]:
    return [Motion.translation(k * dx, k * dy, k * dz) for k in range(1, copies + 1)]


def radial(degrees: float, x0: float, y0: float, copies: int) -> List[Motion]:
    return [Motion.rotation(k * degrees, x0, y0) for k in range(1, copies + 1)]


# --- data of one object under a motion -------------------------------------------------------------------------
def _angle(e2: np.ndarray, base: np.ndarray) -> float:
    """Local axis angle (degrees) that turns axis 2 of `base` (axes at angle 0) into e2."""
    a = round(math.degrees(math.atan2(float(e2 @ base[2]), float(e2 @ base[1]))), 9) + 0.0
    return 180.0 if a == -180.0 else a


def _mirrored(m: Model, s: Section) -> str:
    """Name of the mirror image of a section with I23 (axis 3 reversed, see ``_directions``): one that is there, or a new one.
    An angle becomes a section without a shape, because its vertical leg is always on the side of +3."""
    keys = ("material", "A", "I2", "I3", "J", "As2", "As3")
    for t in m.sections.values():
        if t.I23 == -s.I23 and all(getattr(t, k) == getattr(s, k) for k in keys):
            return t.name
    name, k = f"{s.name}_mirrored", 1
    while name in m.frame_sections():
        k += 1
        name = f"{s.name}_mirrored{k}"
    m.add_section(Section(name, **{k: getattr(s, k) for k in keys}, I23=-s.I23,
                          shear_centre=(s.shear_centre[0], -s.shear_centre[1])))
    return name


def _restraint(node: Node, mo: Motion) -> Tuple[bool, ...]:
    P = np.diag([float(r) for r in node.restraint])
    P = mo.Q6 @ P @ mo.Q6.T
    d = np.diag(P)
    if np.max(np.abs(P - np.diag(np.round(d)))) > 1e-9:
        raise ValueError(f"Node '{node.name}': its support holds one horizontal direction only and would be skew to X "
                         "and Y in the copy. Skew supports are not available; use a multiple of 90 degrees")
    return tuple(bool(round(x)) for x in d)


def _node_springs(node: Node, mo: Motion):
    """(spring, coupled spring) of the turned node. Uncoupled springs become coupled when they are skew."""
    T = mo.Q6
    K = _clean(T @ np.diag(node.spring) @ T.T)
    diag, skew = np.diag(np.diag(K)), K - np.diag(np.diag(K))
    if np.max(np.abs(skew)) <= 1e-9 * max(float(np.max(np.abs(K))), 1e-300):
        skew = np.zeros((6, 6))
    if node.spring_coupled is not None:
        skew = skew + T @ np.array(node.spring_coupled) @ T.T
    if not skew.any():
        return _floats(np.diag(diag)), None
    skew = _clean((skew + skew.T) / 2.0)
    return _floats(np.diag(diag)), tuple(_floats(r) for r in skew)


def _springs(items: Sequence[Tuple[str, float]], old: np.ndarray, new: np.ndarray, mo: Motion,
             who: str) -> List[Tuple[str, float]]:
    """Distributed springs (direction, stiffness) of an object with local axes `old`, on its copy with axes `new`."""
    if mo.moves_only:
        return list(items)
    out, rest = [], []
    for d, k in items:
        v = mo.Q @ (old[int(d) - 1] if d in "123" else np.array(_GLOBAL[d]))
        loc = [(str(i + 1), new[i]) for i in range(3)]
        glo = [(g, np.array(_GLOBAL[g])) for g in "XYZ"]
        name = next((n for n, e in (loc + glo if d in "123" else glo + loc) if abs(float(v @ e)) > 1.0 - 1e-9), None)
        if name:
            out.append((name, k))
        else:
            rest.append((v, k))
    if rest:
        K = sum(k * np.outer(v, v) for v, k in rest)
        d = np.diag(K)
        if np.max(np.abs(K - np.diag(d))) > 1e-9 * max(float(np.max(d)), 1e-300):
            raise ValueError(f"{who}: its distributed springs would be skew to the global and local axes in the copy, "
                             "which the model cannot hold; use a multiple of 90 degrees")
        out += [(g, float(k)) for g, k in zip("XYZ", d) if k > 1e-9 * np.max(d)]
    return out


def _half_turn(s: Optional[Section], mo: Motion, who: str) -> bool:
    """Whether the mirror image of a frame needs a half turn about axis 1: a channel is symmetric about axis 3 only, and
    axis 3 is reversed in a reflection (see ``_directions``), which would put its web on the wrong side."""
    if mo.det > 0 or s is None or s.I23 or not s.shear_centre[1]:       # with I23: see ``_mirrored``
        return False
    if s.shear_centre[0]:
        raise ValueError(f"{who}: section '{s.name}' has no axis of symmetry, so it cannot be mirrored")
    return True


def _directions(d: str, moment: bool, mo: Motion, half_turn: bool = False) -> List[Tuple[str, float]]:
    """[(direction, factor)] of a frame or shell load in the copy. The copy's axes 1 and 2 are the turned axes 1
    and 2; axis 3 = 1 x 2 is the turned axis 3, reversed in a reflection. half_turn: axis 2 is reversed instead of axis 3."""
    if mo.moves_only:
        return [(d, 1.0)]
    key = d.strip().upper()
    s = mo.det
    if key in ("1", "2", "3"):
        reversed_ = "2" if half_turn else "3"
        return [(d, (s if key != reversed_ else 1.0) if moment else (s if key == reversed_ else 1.0))]
    v = _clean(mo.Q @ np.array(_GLOBAL[key])) * (s if moment else 1.0)
    if np.array_equal(v, _GLOBAL[key]):
        return [(d, 1.0)]
    return [(g, float(x)) for g, x in zip("XYZ", v) if x]


def _shell_angle(e2: np.ndarray, base: np.ndarray) -> float:
    """Local axis angle (degrees) that turns axis 2 of a shell with the axes `base` (angle 0) into e2."""
    return float(_clean(np.degrees(np.arctan2(-(e2 @ base[0]), e2 @ base[1]))))


def _shell_factors(s: Shell, old: np.ndarray, new: np.ndarray, mo: Motion) -> Tuple[float, ...]:
    """Property modifiers of the copy: a quarter turn against the local axes swaps directions 1 and 2."""
    f = s.modifiers
    c = abs(float((mo.Q @ old[0]) @ new[0]))
    if c > 1.0 - 1e-9 or (f[0] == f[1] == f[2] and f[3] == f[4] == f[5] and f[6] == f[7]):
        return f
    if c < 1e-9:
        return (f[1], f[0], f[2], f[4], f[3], f[5], f[7], f[6], *f[8:])
    raise ValueError(f"Shell '{s.name}': its property modifiers differ between directions 1 and 2, which would be skew "
                     "to the local axes of the copy; use a multiple of 90 degrees")


def _copy_floors(doc: Document, src: Model, at: Dict[str, str]) -> None:
    """Rigid floors of the copied nodes: the copies join the floor that already holds one of them, or form a new
    one. at: original node -> copy."""
    m = doc.model
    for d in list(src.diaphragms.values()):
        new = [at[n] for n in d.nodes if n in at]
        there = {m.diaphragm_of(n) for n in new} - {None}
        free = [n for n in new if m.diaphragm_of(n) is None and not any(m.nodes[n].restraint[k] for k in IN_PLANE)]
        if len(there) == 1:
            m.diaphragms[there.pop()].nodes += tuple(free)
        elif not there and len(free) > 1:
            m.add_diaphragm(doc.new_constraint_name("DIAPH"), free)


def _copy_constraints(doc: Document, src: Model, at: Dict[str, str], mo: Motion) -> None:
    """Joint constraints of the copied nodes, with turned axes. A Line needs all its nodes, the others at least two."""
    m = doc.model
    for c in list(src.constraints.values()):
        new = tuple(at[n] for n in c.nodes if n in at)
        if len(new) < (3 if c.kind == "line" else 2) or any(set(new) <= set(x.nodes) for x in m.constraints.values() if x.kind == c.kind):
            continue
        axis, dofs = c.axis, list(c.dofs)
        swapped = abs(mo.Q[0, 0]) < 1e-9            # a quarter turn: X becomes Y
        straight = swapped or abs(mo.Q[0, 1]) < 1e-9
        by_axis = c.kind in AXIS_KINDS
        if not straight and (axis in ("X", "Y") if by_axis else dofs[0] != dofs[1] or dofs[3] != dofs[4]):
            raise ValueError(f"Joint constraint '{c.name}' treats X and Y differently, which would be skew to the axes of the copy; use a "
                             "multiple of 90 degrees")
        if swapped:
            axis = {"X": "Y", "Y": "X"}.get(axis, axis)
            dofs = [dofs[k] for k in (1, 0, 2, 4, 3, 5)]
        name = doc.new_constraint_name({"diaphragm": "DIAPH"}.get(c.kind, c.kind.upper()))
        m.add_constraint(name, c.kind, new, axis, dofs, c.tolerance)


def _link_angle(m: Model, lk: Link, new: Link, dst: Model, mo: Motion) -> float:
    def axes(model, link, angle):
        a = model.nodes[link.node_i].xyz
        return link_axes(None, a, angle)[0] if link.node_j is None else \
            link_axes(a, model.nodes[link.node_j].xyz, angle)[0]

    old, base = axes(m, lk, lk.angle), axes(dst, new, 0.0)
    if float((mo.Q @ old[0]) @ base[0]) < 1.0 - 1e-6:  # zero-length link whose axis 1 does not turn with it
        raise ValueError(f"Link '{lk.name}': its axes cannot follow the copy")
    e2 = mo.Q @ old[1]
    if mo.det < 0:
        # a reflection reverses U3, R1, R2 (axis 2 follows) or U2, R1, R3 (axis 3 follows); a law that is not the
        # same in both directions cannot be reversed
        nl = [i for i, (a, b) in enumerate(zip(m.link_properties[lk.prop].dofs, m.link_properties[lk.prop].nonlinear))
              if a and b]
        if set(nl) & {2, 3, 4}:
            if set(nl) & {1, 3, 5}:
                raise ValueError(f"Link '{lk.name}': its nonlinear property '{lk.prop}' would have to be reversed "
                                 "in a mirrored copy; use linear replication and assign the property again")
            e2 = -e2
    return _angle(e2, base)


# --- replicate ---------------------------------------------------------------------------------------------------
@dataclass
class CopyReport:
    objects: Set[Obj] = field(default_factory=set)  # the new frames, shells, links
    new_nodes: int = 0
    kept_nodes: int = 0  # copies of nodes that fell on nodes already there
    skipped: int = 0  # copies of objects that were already there

    def text(self) -> str:
        n = Counter(k for k, _ in self.objects)
        made = ", ".join(f"{n[k]} {k}{'s' if n[k] != 1 else ''}" for k in ("frame", "shell", "link") if n[k])
        out = f"Created {made}, {self.new_nodes} new node{'s' if self.new_nodes != 1 else ''}."
        if self.kept_nodes:
            out += (f" {self.kept_nodes} joined existing nodes, which keep their own supports, springs and loads.")
        if self.skipped:
            out += f" {self.skipped} already existed and were skipped."
        return out


def _by(items, key: str) -> Dict[str, list]:
    out: Dict[str, list] = {}
    for x in items:
        out.setdefault(getattr(x, key), []).append(x)
    return out


def _patterns(m: Model, n: Node) -> Dict[str, float]:
    """A copy keeps the values of its original, also when the pattern was made from the coordinates."""
    for p in n.patterns:
        if p not in m.joint_patterns:
            raise ValueError(f"Joint pattern '{p}' of the copied node '{n.name}' is no longer in the model")
    return dict(n.patterns)


def _ends(f) -> frozenset:
    return frozenset((f.node_i, f.node_j))


def _link_key(lk: Link):
    return _ends(lk), lk.prop


def replicate(doc: Document, objs: Iterable[Obj], motions: Sequence[Motion],
              source: Optional[Model] = None) -> CopyReport:
    """Add one copy of the objects per motion. source: the model that holds the originals (default the open one).

    The supports, springs and loads of the nodes of the copied objects are copied too, except where the copy of a
    node falls on a node already there: that node keeps its own, so a shared node is never loaded or supported
    twice. Copies of objects already there are skipped. Copies join no group."""
    m = doc.model
    src = source or m
    o = _originals(m, src, set(objs))
    rep = CopyReport()
    old_frames, old_nodes, made_nodes = set(m.frames), set(m.nodes), []
    frame_ends = {_ends(f) for f in m.frames.values()}
    shell_nodes = {frozenset(s.nodes) for s in m.shells.values()}
    link_keys = {_link_key(x) for x in m.links.values()}
    for mo in motions:
        at, fresh = _copy_nodes(doc, o, mo, rep)
        made_nodes += fresh.values()
        new_f, half = _copy_frames(doc, o, mo, at, frame_ends, rep)
        new_s = _copy_shells(doc, o, mo, at, shell_nodes, rep)
        _copy_links(doc, src, o, mo, at, link_keys, rep)
        _copy_floors(doc, src, at)
        _copy_constraints(doc, src, at, mo)
        _copy_loads(o, mo, fresh, new_f, half, new_s)
        rep.objects |= {("shell", s) for s in new_s.values()}

    # connect the copies: divide the new frames at every node on them, and the frames that a new node lies on
    doc.auto_split(frames=set(m.frames) - old_frames)
    new = set(m.frames) - old_frames
    doc.auto_split(nodes=made_nodes)  # divides only frames that were there before
    # pieces of a copy that lie on frames already there (copy laid over a differently divided beam)
    there = {_ends(f) for n, f in m.frames.items() if n not in new}
    double = set()
    for n in sorted(new):
        key = _ends(m.frames[n])
        if key in there:
            double.add(n)
        there.add(key)
    if double:
        rep.skipped += len(double)
        doc.delete({("frame", n) for n in double})
    rep.objects |= {("frame", n) for n in new - double}
    if not rep.objects:
        raise ValueError("Nothing was copied: every copy falls on an object that is already there")
    rep.new_nodes = len(set(m.nodes) - old_nodes)
    return rep


@dataclass
class _Originals:
    """The objects to be copied with their loads and springs, taken before anything is added."""

    nodes: List[Node]
    frames: list
    shells: list
    links: list
    where: dict             # coordinates of the nodes
    cases: list             # (load case, then its loads by node, frame or shell, one dict per kind of load)
    line: dict              # line springs by frame
    area: dict              # area springs by shell
    design: dict            # design data by frame


def _originals(m: Model, src: Model, objs: Set[Obj]) -> _Originals:
    """The objects objs of the model src, ready to be copied into m. ValueError if m lacks something they use."""
    table = {"frame": src.frames, "shell": src.shells, "link": src.links}
    frames, shells, links = ([copy.copy(o) for n, o in table[k].items() if (k, n) in objs]
                             for k in ("frame", "shell", "link"))
    if not (frames or shells or links):
        raise ValueError("Select at least one frame, shell or link to copy")
    used = {x for f in frames + links for x in (f.node_i, f.node_j) if x is not None}
    used |= {x for s in shells for x in s.nodes}
    nodes = [copy.copy(n) for name, n in src.nodes.items() if name in used]
    where = {n.name: n.xyz for n in nodes}
    for kind, names, defined in (("Section", {f.section for f in frames}, m.frame_sections()),
                                 ("Shell section", {s.section for s in shells}, m.shell_sections),
                                 ("Link property", {x.prop for x in links}, m.link_properties)):
        for n in sorted(names - set(defined)):
            raise ValueError(f"{kind} '{n}' of the copied objects is no longer in the model")

    # loads and springs of the originals, taken before anything is added
    fnames, snames = {f.name for f in frames}, {s.name for s in shells}
    cases = []
    for name, lc in src.load_cases.items():
        d = [_by([x for x in items if getattr(x, key) in keep], key) for items, key, keep in (
            (lc.nodal, "node", used), (lc.ground, "node", used), (lc.distributed, "frame", fnames),
            (lc.point, "frame", fnames), (lc.frame_temperature, "frame", fnames), (lc.shell, "shell", snames),
            (lc.shell_temperature, "shell", snames), (lc.shell_pressure, "shell", snames))]
        if any(d):
            if name not in m.load_cases:
                raise ValueError(f"Load case '{name}' with loads of the copied objects is no longer in the model")
            cases.append((m.load_cases[name], *d))
    line, area = _by(list(src.line_springs), "frame"), _by(list(src.area_springs), "shell")
    design = {f: src.frame_design[f] for f in fnames if f in src.frame_design}
    return _Originals(nodes, frames, shells, links, where, cases, line, area, design)


def _copy_nodes(doc: Document, o: _Originals, mo: Motion, rep: CopyReport) -> Tuple[Dict[str, str], Dict[str, str]]:
    """(node of the copy for every original node, those of them that are new)."""
    m = doc.model
    X = np.array([n.xyz for n in o.nodes]) @ mo.Q.T + mo.t
    at: Dict[str, str] = {}
    if m.nodes:
        there = list(m.nodes)
        dist, idx = cKDTree(np.array([m.nodes[n].xyz for n in there])).query(X)
        at = {n.name: there[i] for n, d, i in zip(o.nodes, dist, idx) if d <= doc.tolerance}
    fresh = {}
    for n, x in zip(o.nodes, X):
        if n.name in at:
            rep.kept_nodes += 1
            continue
        name = doc.next_name("N", m.nodes)
        spring, coupled = (n.spring, n.spring_coupled) if mo.moves_only else _node_springs(n, mo)
        m.nodes[name] = Node(name, *_floats(x), n.restraint if mo.moves_only else _restraint(n, mo), spring,
                             coupled, mass=n.mass, patterns=_patterns(m, n))
        at[n.name] = fresh[n.name] = name
    return at, fresh


def _copy_frames(doc: Document, o: _Originals, mo: Motion, at: Dict[str, str], frame_ends: set,
                 rep: CopyReport) -> Tuple[Dict[str, str], Set[str]]:
    """(name of the copy of every frame, originals whose copy has axis 2 reversed instead of axis 3)."""
    m = doc.model
    where, line, design = o.where, o.line, o.design
    new_f: Dict[str, str] = {}
    half: Set[str] = set()  # originals whose copy has axis 2 reversed instead of axis 3
    for f in o.frames:
        g = replace(f, node_i=at[f.node_i], node_j=at[f.node_j])
        if _ends(g) in frame_ends:
            rep.skipped += 1
            continue
        frame_ends.add(_ends(g))
        if mo.det < 0 and f.section in m.sections and m.sections[f.section].I23:
            g.section = _mirrored(m, m.sections[f.section])
        g.name = new_f[f.name] = doc.next_name("F", m.frames)
        m.frames[g.name] = g
        old, _ = local_axes(where[f.node_i], where[f.node_j], f.angle)
        if not mo.moves_only:
            base, _ = local_axes(m.nodes[g.node_i].xyz, m.nodes[g.node_j].xyz, 0.0)
            turn = _half_turn(m.sections.get(f.section), mo, f"Frame '{f.name}'")
            half |= {f.name} if turn else set()
            g.angle = _angle(mo.Q @ old[1] * (-1.0 if turn else 1.0), base)
        new, _ = local_axes(m.nodes[g.node_i].xyz, m.nodes[g.node_j].xyz, g.angle)
        m.line_springs += [FrameLineSpring(g.name, d, k) for d, k in _springs(
            [(x.direction, x.stiffness) for x in line.get(f.name, [])], old, new, mo, f"Frame '{f.name}'")]
        if f.name in design:
            m.frame_design[g.name] = copy.copy(design[f.name])
    return new_f, half


def _copy_shells(doc: Document, o: _Originals, mo: Motion, at: Dict[str, str], shell_nodes: set,
                 rep: CopyReport) -> Dict[str, str]:
    """Name of the copy of every shell."""
    m = doc.model
    where, area = o.where, o.area
    new_s: Dict[str, str] = {}
    along = {s for _, _, _, _, _, _, sload, _, _ in o.cases for s, ls in sload.items() if any(x.direction.strip() in ("1", "2") for x in ls)}
    for s in o.shells:
        # reversed order in a reflection: the normal then follows the copy, so the top face stays the top face
        order = s.nodes if mo.det > 0 else (s.nodes[0], s.nodes[3], s.nodes[2], s.nodes[1])
        c = Shell("", tuple(at[x] for x in order), s.section, s.modifiers, s.angle)
        if frozenset(c.nodes) in shell_nodes:
            rep.skipped += 1
            continue
        shell_nodes.add(frozenset(c.nodes))
        c.name = new_s[s.name] = doc.next_name("S", m.shells)
        m.shells[c.name] = c
        if s.name in area or not mo.moves_only:
            old = shell_local_axes(np.array([where[x] for x in s.nodes]), s.angle)
            corners = np.array([m.nodes[x].xyz for x in c.nodes])
            if not mo.moves_only and (s.angle or s.name in along):      # axes 2 and 3 follow the copy
                c.angle = _shell_angle(mo.Q @ old[1], shell_local_axes(corners))
            new = shell_local_axes(corners, c.angle)
            c.modifiers = _shell_factors(s, old, new, mo)
        if s.name in area:
            m.area_springs += [ShellAreaSpring(c.name, d, k) for d, k in _springs(
                [(x.direction, x.stiffness) for x in area[s.name]], old, new, mo, f"Shell '{s.name}'")]
    return new_s


def _copy_links(doc: Document, src: Model, o: _Originals, mo: Motion, at: Dict[str, str], link_keys: set,
                rep: CopyReport) -> None:
    """Add the copies of the links."""
    m = doc.model
    for lk in o.links:
        c = replace(lk, node_i=at[lk.node_i], node_j=None if lk.node_j is None else at[lk.node_j])
        if _link_key(c) in link_keys:
            rep.skipped += 1
            continue
        link_keys.add(_link_key(c))
        c.name = doc.next_name("K", m.links)
        if not mo.moves_only:
            c.angle = _link_angle(src, lk, c, m, mo)
        m.links[c.name] = c
        rep.objects.add(("link", c.name))


def _copy_loads(o: _Originals, mo: Motion, fresh: Dict[str, str], new_f: Dict[str, str], half: Set[str],
                new_s: Dict[str, str]) -> None:
    """Loads of the originals on their copies."""
    for lc, nodal, ground, dist_, point, ftemp, sload, stemp, spress in o.cases:
        for a, b in fresh.items():
            lc.nodal += [NodalLoad(b, _floats(_clean(mo.Q6 @ x.values))) for x in nodal.get(a, [])]
            lc.ground += [GroundDisplacement(b, _floats(_clean(mo.Q6 @ x.values))) for x in ground.get(a, [])]
        for a, b in new_f.items():
            lc.distributed += [replace(x, frame=b, direction=d, value=k * x.value,
                                       value_end=None if x.value_end is None else k * x.value_end)
                               for x in dist_.get(a, []) for d, k in _directions(x.direction, False, mo, a in half)]
            lc.point += [replace(x, frame=b, direction=d, value=k * x.value)
                         for x in point.get(a, []) for d, k in _directions(x.direction, x.moment, mo, a in half)]
            lc.frame_temperature += [replace(x, frame=b, gradient_2=(mo.det if a in half else 1.0) * x.gradient_2 + 0.0,
                                             gradient_3=(1.0 if a in half else mo.det) * x.gradient_3 + 0.0)
                                     for x in ftemp.get(a, [])]
        for a, b in new_s.items():
            # axes 2 and 3 of the copy are the turned axes, also in a reflection; axis 1 = 2 x 3 is then reversed
            lc.shell += [replace(x, shell=b, direction=d, value=k * x.value) for x in sload.get(a, [])
                         for d, k in ([(x.direction, mo.det if x.direction.strip() == "1" else 1.0)]
                                      if x.direction.strip() in ("1", "2", "3") else _directions(x.direction, False, mo))]
            lc.shell_temperature += [replace(x, shell=b) for x in stemp.get(a, [])]
            lc.shell_pressure += [replace(x, shell=b) for x in spress.get(a, [])]


# --- extrude -----------------------------------------------------------------------------------------------------
def extrude(doc: Document, objs: Iterable[Obj], step: Sequence[float], copies: int, frame_section: Optional[str],
            shell_section: Optional[str], delete_source: bool = False) -> CopyReport:
    """Selected nodes become frames and selected frames become shells along the vector ``step``, ``copies`` times.
    A section None leaves that kind out. delete_source: remove the extruded frames."""
    m = doc.model
    objs, copies = set(objs), int(copies)
    v = np.asarray(step, float)
    if not np.isfinite(v).all() or np.linalg.norm(v) <= TOL * max(1.0, doc.size()):
        raise ValueError("The extrusion distance must not be zero")
    if copies < 1:
        raise ValueError("The number of steps must be at least 1")
    nodes = [n for n in m.nodes if ("node", n) in objs] if frame_section else []
    frames = [f for f in m.frames.values() if ("frame", f.name) in objs] if shell_section else []
    if not nodes and not frames:
        raise ValueError("Select nodes to extrude into frames, or frames to extrude into shells")
    rep = CopyReport()
    before = {"frame": set(m.frames), "shell": set(m.shells)}
    old_nodes = set(m.nodes)
    lines = [(m.nodes[n].xyz,) for n in nodes] + [(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz) for f in frames]
    there = {frozenset(s.nodes) for s in m.shells.values()}
    for line, name in zip(lines, nodes + [f.name for f in frames]):
        for k in range(copies):
            a, b = (np.array(line) + i * v for i in (k, k + 1))
            if len(line) == 1:
                if doc.add_frame(a[0], b[0], frame_section) is None:
                    rep.skipped += 1
                continue
            u = a[1] - a[0]
            if np.linalg.norm(np.cross(u, v)) <= 1e-6 * np.linalg.norm(u) * np.linalg.norm(v):
                raise ValueError(f"Frame '{name}' is parallel to the extrusion direction")
            corners = [doc.node_at(p) for p in (a[0], a[1], b[1], b[0])]
            if frozenset(corners) in there:
                rep.skipped += 1
                continue
            there.add(frozenset(corners))
            m.add_shell(doc.next_name("S", m.shells), corners, shell_section)
    if delete_source and frames:
        doc.delete({("frame", f.name) for f in frames})
    doc.auto_split(nodes=set(m.nodes) - old_nodes)
    # pieces of older frames that were divided at the new nodes are not new objects
    rep.objects = {("shell", n) for n in set(m.shells) - before["shell"]} | {
        ("frame", n) for n in set(m.frames) - before["frame"] if nodes and np.linalg.norm(np.cross(
            np.subtract(m.nodes[m.frames[n].node_j].xyz, m.nodes[m.frames[n].node_i].xyz), v)) <=
        1e-6 * np.linalg.norm(v) * doc.size()}
    if not rep.objects:
        raise ValueError("Nothing was created: every new object is already there")
    rep.new_nodes = len(set(m.nodes) - old_nodes)
    return rep


# --- move --------------------------------------------------------------------------------------------------------
@dataclass
class MoveReport:
    moved: int = 0
    merged: int = 0
    turned: List[str] = field(default_factory=list)  # members whose angle was changed to keep their orientation

    def text(self) -> str:
        out = f"Moved {self.moved} node{'s' if self.moved != 1 else ''}."
        if self.merged:
            out += f" {self.merged} joined existing nodes; supports, springs and loads of both are kept."
        if self.turned:
            out += (" Local axis angle adjusted so that the section keeps its orientation: " +
                    ", ".join(self.turned[:5]) + (f" and {len(self.turned) - 5} more" if len(self.turned) > 5 else "")
                    + ".")
        return out


def nodes_of(doc: Document, objs: Iterable[Obj]) -> List[str]:
    """The selected nodes and the nodes of the selected objects."""
    m, out = doc.model, set()
    for kind, name in objs:
        if kind == "node":
            out.add(name)
        elif kind == "shell":
            out.update(m.shells[name].nodes)
        else:
            x = (m.frames if kind == "frame" else m.links)[name]
            out.update(n for n in (x.node_i, x.node_j) if n is not None)
    return [n for n in m.nodes if n in out]


def _merge(doc: Document, name: str, into: str) -> None:
    """Node `name` lies on node `into`: everything attached or assigned to it goes to `into`."""
    m = doc.model
    a, b = m.nodes[name], m.nodes[into]
    b.restraint = tuple(x or y for x, y in zip(a.restraint, b.restraint))
    b.spring = _floats(np.add(a.spring, b.spring))
    b.mass += a.mass
    if a.spring_coupled is not None:
        both = np.array(a.spring_coupled) + (0.0 if b.spring_coupled is None else np.array(b.spring_coupled))
        b.spring_coupled = tuple(_floats(r) for r in both)
    for p, v in a.patterns.items():
        if p in b.patterns and abs(b.patterns[p] - v) > 1e-9 * max(abs(v), abs(b.patterns[p])):
            raise ValueError(f"Nodes '{name}' and '{into}' would become one, but they have different values of the joint "
                             f"pattern '{p}' ({v:g} and {b.patterns[p]:g}); make them equal first")
    b.patterns = {**a.patterns, **b.patterns}
    for lc in m.load_cases.values():
        for x in lc.nodal:
            if x.node == name:
                x.node = into
        if len({x.node for x in lc.ground if x.node in (name, into)}) == 2:
            raise ValueError(f"Nodes '{name}' and '{into}' would become one, but both have a support settlement in "
                             f"load case '{lc.name}'; delete one of them first")
        for x in lc.ground:
            if x.node == name:
                x.node = into
    for x in list(m.frames.values()) + list(m.links.values()):
        x.node_i = into if x.node_i == name else x.node_i
        x.node_j = into if x.node_j == name else x.node_j
    for s in m.shells.values():
        s.nodes = tuple(into if x == name else x for x in s.nodes)
    for g in m.groups.values():
        g.nodes = tuple(dict.fromkeys(into if x == name else x for x in g.nodes))
    floor, other = m.diaphragm_of(name), m.diaphragm_of(into)
    if floor and other and floor != other:
        raise ValueError(f"Nodes '{name}' and '{into}' would become one, but they belong to different rigid floors "
                         f"('{floor}' and '{other}')")
    if floor:
        d = m.diaphragms[floor]
        d.nodes = tuple(dict.fromkeys(into if x == name else x for x in d.nodes))
    for c in m.constraints.values():
        c.nodes = tuple(dict.fromkeys(into if x == name else x for x in c.nodes))
    del m.nodes[name]


def _check_shell(m: Model, s: Shell) -> None:
    X = np.array([m.nodes[n].xyz for n in s.nodes])
    n = np.cross(X[2] - X[0], X[3] - X[1])
    corners = [np.cross(X[(k + 1) % 4] - X[k], X[k - 1] - X[k]) @ n for k in range(4)]
    if len(set(s.nodes)) < 4 or min(corners) <= 1e-9 * float(n @ n):
        raise ValueError(f"Shell '{s.name}' would no longer be a convex quadrilateral")


def _vertical(d: np.ndarray) -> bool:
    return float(np.hypot(d[0], d[1])) < VERTICAL_TOL * float(np.linalg.norm(d))


def move_nodes(doc: Document, to: Dict[str, Sequence[float]]) -> MoveReport:
    """Give nodes new coordinates. Objects stay attached, so members to nodes that do not move change length.

    A node that lands on a node that does not move joins it: supports, springs and loads of both are kept."""
    m = doc.model
    rep = MoveReport(moved=len(to))
    X = np.array([to[n] for n in to], float).reshape(-1, 3)
    if not np.isfinite(X).all():
        raise ValueError("The coordinates must be finite numbers")
    tol = doc.tolerance
    if len(cKDTree(X).query_pairs(tol)):
        i, j = min(cKDTree(X).query_pairs(tol))
        names = list(to)
        raise ValueError(f"Nodes '{names[i]}' and '{names[j]}' would have the same coordinates")

    def span(x):
        return np.subtract(m.nodes[x.node_j].xyz, m.nodes[x.node_i].xyz)

    touched = [x for x in list(m.frames.values()) + [k for k in m.links.values() if k.node_j is not None]
               if x.node_i in to or x.node_j in to]
    old = {id(x): (span(x), link_axes(m.nodes[x.node_i].xyz, m.nodes[x.node_j].xyz, x.angle)[0]) for x in touched}
    doubles = Counter(_ends(f) for f in m.frames.values())
    shells = [s for s in m.shells.values() if set(s.nodes) & set(to)]
    same = Counter(frozenset(s.nodes) for s in m.shells.values())

    fixed = [n for n in m.nodes if n not in to]
    for n, x in zip(to, X):
        m.nodes[n].x, m.nodes[n].y, m.nodes[n].z = _floats(x)
    alive = list(to)
    if fixed:
        dist, idx = cKDTree(np.array([m.nodes[n].xyz for n in fixed])).query(X)
        for n, d, i in zip(to, dist, idx):
            if d <= tol:
                _merge(doc, n, fixed[i])
                alive[alive.index(n)] = fixed[i]
                rep.merged += 1

    for x in touched:
        what = "Frame" if isinstance(x, Frame) else "Link"
        if x.node_i == x.node_j:
            raise ValueError(f"{what} '{x.name}' would have zero length: both ends come to the same point")
        d0, axes = old[id(x)]
        d1 = span(x)
        L0, L1 = float(np.linalg.norm(d0)), float(np.linalg.norm(d1))
        if L0 > 0 and L1 > 0 and _vertical(d0) != _vertical(d1):
            # the default axis 2 is +X for a vertical member and upwards for the others: without a new angle the
            # section would turn when a column is inclined
            base = link_axes(m.nodes[x.node_i].xyz, m.nodes[x.node_j].xyz, 0.0)[0]
            v = np.cross(axes[0], base[0])
            c = float(axes[0] @ base[0])
            e2 = axes[1] + np.cross(v, axes[1]) + np.cross(v, np.cross(v, axes[1])) / (1.0 + c) if c > -0.5 else axes[1]
            angle = _angle(e2, base)
            if abs((angle - x.angle + 180.0) % 360.0 - 180.0) > 1e-9:
                x.angle = angle
                rep.turned.append(x.name)
        if what == "Frame" and L1 < L0 and x.offset_i + x.offset_j >= L1 * (1.0 - 1e-6) and x.has_offsets:
            raise ValueError(f"Frame '{x.name}' would become shorter than its end offsets")
        if what == "Frame" and L1 < L0:
            for lc in m.load_cases.values():
                if any(not p.relative and p.frame == x.name and p.end > L1 + tol for p in lc.distributed) or \
                        any(not p.relative and p.frame == x.name and p.position > L1 + tol for p in lc.point):
                    raise ValueError(f"Frame '{x.name}' would become shorter than the position of a load on it in "
                                     f"load case '{lc.name}'")
    for s in shells:
        _check_shell(m, s)
    for key, n in Counter(frozenset(s.nodes) for s in m.shells.values()).items():
        if n > max(1, same[key]):
            raise ValueError("Shells " + ", ".join(f"'{s.name}'" for s in m.shells.values()
                                                   if frozenset(s.nodes) == key) + " would lie on each other")
    doc.auto_split(frames=[x.name for x in touched if isinstance(x, Frame)])
    doc.auto_split(nodes=alive)
    for key, n in Counter(_ends(f) for f in m.frames.values()).items():
        if n > max(1, doubles[key]):
            raise ValueError("Frames " + ", ".join(f"'{f.name}'" for f in m.frames.values() if _ends(f) == key) +
                             " would lie on each other")
    return rep


# --- clipboard ---------------------------------------------------------------------------------------------------
class Clipboard:
    """Objects copied or cut from the open model. Later changes of the model do not change what is pasted."""

    def __init__(self):
        self.source: Optional[Model] = None
        self.objects: Set[Obj] = set()

    def copy(self, doc: Document, objs: Iterable[Obj]) -> int:
        objs = {o for o in objs if o[0] != "node"}
        if not objs:
            raise ValueError("Select at least one frame, shell or link to copy")
        self.source, self.objects = Model.from_dict(doc.model.to_dict()), objs
        return len(objs)

    def paste(self, doc: Document, dx: float, dy: float, dz: float) -> CopyReport:
        if self.source is None:
            raise ValueError("Nothing has been copied yet")
        if (self.source.units, self.source.temperature_unit) != (doc.model.units, doc.model.temperature_unit):
            raise ValueError("The units of the model have changed since the objects were copied; copy them again")
        return replicate(doc, self.objects, [Motion.translation(dx, dy, dz)], self.source)
