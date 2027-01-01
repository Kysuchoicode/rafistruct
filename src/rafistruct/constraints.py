"""Joint constraints (roadmap step 16.10): Body, Diaphragm, Plate, Rod, Beam, Equal, Local, Weld and Line.

The rigid types hold a part of the motion of a rigid body for small rotations: with the displacement U and rotation R of a
reference point x0, the selected components of

    u = U + R x (x - x0),   r = R

where the components of R that are not selected are left out (CSI Analysis Reference Manual, "Constraints and Welds";
checked with OpenSees, verification/constraint_models.py). With axis 3 = axis of the constraint:

    Diaphragm: u1, u2, r3    Plate: u3, r1, r2    Rod: u3    Beam: u1, u2, r1, r2    Body: chosen by the user, global axes
    Weld: a Body for every cluster of nodes that lie within the tolerance of each other
    Equal: the chosen displacements and rotations are equal, without the term R x (x - x0)
    Local: Equal in the local axes of the nodes, which are the global axes in RafiStruct
    Line: three nodes on a straight line; the node in the middle follows the other two, linearly along the line

The equations are eliminated exactly, U = T q, K_q = T' K T, P_q = T' P (R.D. Cook et al., "Concepts and Applications of
Finite Element Analysis", 4th ed. 2002, section 13.2 "Transformation equations"): there are no stiff springs.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from .diaphragm import check as check_floor, levels
from .model import CONSTRAINT_AXES, DOF_NAMES, Constraint, Model

# selected components with axis 3 = axis of the constraint: U1, U2, U3, R1, R2, R3
BY_AXIS = {"diaphragm": (1, 1, 0, 0, 0, 1), "plate": (0, 0, 1, 1, 1, 0), "rod": (0, 0, 1, 0, 0, 0), "beam": (1, 1, 0, 1, 1, 0)}
ALIGNED = 1e-9              # direction cosines smaller than this are zero
STRAIGHT = 1e-6             # distance of a node from the line of a Line constraint / length of the line
LEVER = 1e-4                # lever arm that is reported, relative to the model size (as the flatness of a rigid floor)


@dataclass
class _Part:
    """Nodes that are held together: selected components in the axes R (rows: axes 1, 2, 3)."""

    name: str               # for messages
    nodes: Tuple[str, ...]
    R: np.ndarray
    selected: np.ndarray    # 6 bool
    offsets: bool           # with the term R x (x - x0)
    middle: Optional[float] = None      # Line: position of the last node between the first two (0 to 1)


def title(c: Constraint) -> str:
    return f"{c.kind.capitalize()} constraint '{c.name}'"


def _axes(model: Model, c: Constraint) -> np.ndarray:
    """Axes 1, 2, 3 of the constraint as rows. Auto: the normal of the plane (Diaphragm, Plate) or the direction of the line (Rod,
    Beam) closest to the nodes, by least squares; Z for a Diaphragm or Plate with its nodes on one line."""
    if c.axis != "Auto":
        k = CONSTRAINT_AXES.index(c.axis)
        return np.eye(3)[[(k + 1) % 3, (k + 2) % 3, k]]
    X = np.array([model.nodes[n].xyz for n in c.nodes], float)
    _, s, V = np.linalg.svd(X - X.mean(0), full_matrices=True)
    s = np.append(s, [0.0] * (3 - len(s)))
    if c.kind in ("rod", "beam"):
        if s[0] <= 0.0 or s[0] - s[1] <= 1e-6 * s[0]:
            raise ValueError(f"{title(c)}: the axis cannot be found from the nodes, because they have no main direction; "
                             "choose the axis X, Y or Z")
        axis = V[0]
    elif s[1] <= 1e-6 * s[0]:
        axis = np.array([0.0, 0.0, 1.0])
    elif s[1] - s[2] <= 1e-6 * s[0]:
        raise ValueError(f"{title(c)}: the axis cannot be found from the nodes, because they are near no plane; choose the axis "
                         "X, Y or Z")
    else:
        axis = V[2]
    axis = np.where(np.abs(axis) < ALIGNED, 0.0, axis)
    axis /= np.linalg.norm(axis)
    k = int(np.argmax(np.abs(axis)))
    if np.count_nonzero(axis) == 1:
        return np.eye(3)[[(k + 1) % 3, (k + 2) % 3, k]]
    e = np.cross(axis, np.eye(3)[int(np.argmin(np.abs(axis)))])
    e /= np.linalg.norm(e)
    return np.array([e, np.cross(axis, e), axis])


def _clusters(X: np.ndarray, tolerance: float) -> List[np.ndarray]:
    """Points that lie within the tolerance of each other, directly or through other points."""
    size = float(np.linalg.norm(np.ptp(X, axis=0)))
    pairs = cKDTree(X).query_pairs(tolerance + 1e-9 * max(size, tolerance), output_type="ndarray")
    n = len(X)
    _, label = connected_components(sp.csr_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)), directed=False)
    return [k for k in (np.where(label == j)[0] for j in range(label.max() + 1)) if len(k) > 1]


def _line(model: Model, c: Constraint) -> _Part:
    if len(c.nodes) != 3:
        raise ValueError(f"{title(c)} has {len(c.nodes)} nodes; it needs 3 on a straight line: the one in the middle "
                         "follows the other two. Use one Line constraint for every node in between")
    X = np.array([model.nodes[n].xyz for n in c.nodes], float)
    far = [float(np.linalg.norm(X[(k + 1) % 3] - X[(k + 2) % 3])) for k in range(3)]
    mid = int(np.argmax(far))
    a, b = (mid + 1) % 3, (mid + 2) % 3
    L = far[mid]
    t = float((X[mid] - X[a]) @ (X[b] - X[a])) / L ** 2 if L > 0.0 else 0.0
    if L <= 0.0 or np.linalg.norm(X[mid] - X[a] - t * (X[b] - X[a])) > STRAIGHT * L:
        raise ValueError(f"{title(c)}: nodes '{c.nodes[0]}', '{c.nodes[1]}' and '{c.nodes[2]}' are not on a straight line")
    return _Part(title(c), (c.nodes[a], c.nodes[b], c.nodes[mid]), np.eye(3), np.array(c.dofs, bool), False, t)


def parts(model: Model, c: Constraint) -> List[_Part]:
    """What the constraint holds together; empty if it has fewer than two nodes. ValueError if it cannot be analysed."""
    if len(c.nodes) < 2:
        return []
    if c.kind == "line":
        out = [_line(model, c)]
    elif c.kind == "weld":
        X = np.array([model.nodes[n].xyz for n in c.nodes], float)
        out = [_Part(title(c), tuple(c.nodes[k] for k in g), np.eye(3), np.array(c.dofs, bool), True) for g in _clusters(X, c.tolerance)]
    elif c.kind in BY_AXIS:
        R, sel = _axes(model, c), np.array(BY_AXIS[c.kind], bool)
        if np.all((R == 0.0) | (np.abs(R) == 1.0)):         # along the global axes: write it in them
            to = np.argmax(np.abs(R), axis=1)
            chosen = np.zeros(6, bool)
            chosen[to], chosen[3 + to] = sel[:3], sel[3:]
            R, sel = np.eye(3), chosen
        out = [_Part(title(c), c.nodes, R, sel, True)]
    else:
        out = [_Part(title(c), c.nodes, np.eye(3), np.array(c.dofs, bool), c.kind == "body")]
    for p in out:
        _check_supports(model, p)
    return out


def _held(p: _Part) -> np.ndarray:
    """Global DOFs of every node that the part takes. An inclined axis takes the three displacements or rotations together."""
    if np.array_equal(p.R, np.eye(3)):
        return p.selected
    return np.repeat([p.selected[:3].any(), p.selected[3:].any()], 3)


def _check_supports(model: Model, p: _Part) -> None:
    held = _held(p)
    for n in p.nodes:
        both = [DOF_NAMES[k] for k in range(6) if held[k] and model.nodes[n].restraint[k]]
        if both:
            raise ValueError(f"{p.name}: node '{n}' has a support in {', '.join(both)}, which the constraint holds too. A constraint "
                             "cannot share a reaction between rigid supports; take the node out of the constraint or use springs")


def check(model: Model, c: Constraint) -> None:
    """ValueError if the constraint cannot be analysed (alone; see check_all for nodes with several constraints)."""
    parts(model, c)


def lever_arm(model: Model, c: Constraint) -> float:
    """Largest distance over which the constraint moves a force without the moment that belongs to it; 0: it keeps the
    equilibrium of moments. A constraint keeps it if a rotation of all nodes as a rigid body is free in it."""
    worst = 0.0
    for p in parts(model, c):
        X = np.array([model.nodes[n].xyz for n in p.nodes], float)
        D = (X - X.mean(0)) @ p.R.T
        for k in range(3):
            if p.middle is not None:
                break
            turn = np.eye(3)[k]
            u = np.cross(turn, D)
            own = np.cross(turn * p.selected[3:], D) if p.offsets else np.zeros_like(u)
            gap = (u - own)[:, p.selected[:3]]
            if gap.size:
                worst = max(worst, float(np.ptp(gap, axis=0).max()))
    return worst


def warnings(model: Model) -> List[Tuple[str, Tuple[str, ...]]]:
    """(text, nodes) for constraints that can be analysed but are doubtful."""
    out = []
    P = np.array([n.xyz for n in model.nodes.values()], float).reshape(-1, 3)
    size = max(1.0, float(np.linalg.norm(np.ptp(P, axis=0)))) if len(P) else 1.0
    for c in model.constraints.values():
        if len(c.nodes) < 2:
            out.append((f"{title(c)} has fewer than 2 nodes and no effect", c.nodes))
            continue
        try:
            if not parts(model, c):
                out.append((f"{title(c)}: no two nodes are within the tolerance {c.tolerance:g} of each other; it has no effect", c.nodes))
                continue
            arm = lever_arm(model, c)
        except ValueError:
            continue            # an error, reported by check
        if arm > LEVER * size:
            out.append((f"{title(c)}: its nodes are apart by up to {arm:.4g} in a direction that it does not take into account. Forces go from "
                        "node to node without the moment force x distance, so the moments of the reactions do not balance those of the "
                        "loads. "
                        + ("Use one rigid floor per elevation, or a Body constraint" if c.kind == "diaphragm" else "A Body constraint with all "
                           "displacements and rotations keeps the balance"), c.nodes))
    return out


def put_constraint(model: Model, name: str, kind: str, nodes: Sequence[str], axis: str = "Z",
                   dofs: Sequence[bool] = (True,) * 6, tolerance: float = 0.0) -> str:
    """Define or redefine a constraint of any kind and keep it as what it is: a Diaphragm about Z (or Auto) with all its nodes at
    one elevation is a rigid floor (Model.diaphragms), everything else is in Model.constraints. A node of a rigid floor is in no
    other rigid floor. Returns the name."""
    name, nodes = str(name).strip(), tuple(dict.fromkeys(str(n) for n in nodes))
    before = model.diaphragms.pop(name, None), model.constraints.pop(name, None)
    try:
        if kind == "diaphragm" and axis in ("Z", "Auto") and len(nodes) > 1 and all(n in model.nodes for n in nodes) \
                and len(levels(model, nodes)) == 1:
            return model.add_diaphragm(name, nodes).name
        return model.add_constraint(name, kind, nodes, axis, dofs, tolerance).name
    except (KeyError, ValueError):
        for table, x in zip((model.diaphragms, model.constraints), before):
            if x is not None:
                table[x.name] = x
        raise


class _Rows:
    """Rows of T, one dictionary {unknown: factor} per DOF that a constraint takes."""

    def __init__(self, model: Model, index: Dict[str, int]):
        self.model, self.index = model, index
        self.rows: Dict[int, Dict[int, float]] = {}
        self.owner: Dict[int, str] = {}
        self.unknowns: List[int] = []       # the DOF that stands for the unknown, for messages

    def take(self, p: _Part, nodes: Sequence[str]) -> None:
        for n in nodes:
            for k in np.where(_held(p))[0]:
                a = 6 * self.index[n] + int(k)
                if a in self.owner:
                    raise ValueError(f"Node '{n}': {DOF_NAMES[k]} is held by two constraints, {self.owner[a]} and {p.name}. Take the "
                                     "node out of one of them, or put the nodes of both in one constraint")
                self.owner[a] = p.name
                self.rows[a] = {}

    def rigid(self, p: _Part, active: np.ndarray) -> None:
        self.take(p, p.nodes)
        X = np.array([self.model.nodes[n].xyz for n in p.nodes], float)
        D = X - X.mean(0)
        held = _held(p)
        for k in np.where(p.selected)[0]:
            # displacement of every node for a unit of the unknown: nodes x 6
            e = p.R[k % 3]
            F = np.zeros((len(X), 6))
            if k < 3:
                F[:, :3] = e
                if np.any(F[0, ~active]):
                    if np.any(F[0, active]):
                        raise ValueError(f"{p.name}: its axis is inclined to a displacement that the structure type leaves out; choose "
                                         "the axis X, Y or Z")
                    continue
            else:
                F[:, 3:] = e
                if p.offsets:
                    moved = np.cross(e, D) @ p.R.T
                    # a node turns only if it can move along every held displacement that goes with the rotation
                    for i in range(3):
                        if p.selected[i] and np.linalg.norm(np.cross(e, p.R[i])) > ALIGNED and np.any(p.R[i][~active[:3]]):
                            F[:] = 0.0
                    moved[:, ~p.selected[:3]] = 0.0
                    F[:, :3] = np.where(F[:, 3:].any(1)[:, None], moved @ p.R, 0.0)
                if not F.any() or np.any(F[:, ~active]):
                    continue
            self._add(p.nodes, F)
        # inclined axis: what is left free of the displacements or rotations of every node
        if not np.array_equal(p.R, np.eye(3)):
            for b in (0, 3):
                if held[b]:
                    fixed = np.vstack([p.R[p.selected[b:b + 3]], np.eye(3)[~active[b:b + 3]]])
                    _, s, V = np.linalg.svd(fixed, full_matrices=True)
                    for v in V[int((s > ALIGNED).sum()):]:
                        for n in p.nodes:
                            F = np.zeros((1, 6))
                            F[0, b:b + 3] = v
                            self._add((n,), F)

    def _add(self, nodes: Sequence[str], F: np.ndarray) -> None:
        j = len(self.unknowns)
        self.unknowns.append(6 * self.index[nodes[0]] + int(np.argmax(np.abs(F[0]) if F[0].any() else np.abs(F).max(0))))
        for n, f in zip(nodes, F):
            for k in np.nonzero(f)[0]:
                self.rows[6 * self.index[n] + int(k)][j] = float(f[k])


def transformation(model: Model, index: Dict[str, int], free: np.ndarray) -> Tuple[Optional[sp.csc_matrix], np.ndarray]:
    """(T, dof) with U = T q for the unrestrained DOFs. dof[j]: a DOF of the structure that stands for unknown j
    (for messages). T is None without constraints: the unknowns are then the DOFs ``free``. Nodes do not move along
    a DOF that is not active in the model, and turn together only if every displacement of the rotation is active."""
    active = np.array(model.active_dofs, bool)
    held: List[_Part] = []
    for d in model.diaphragms.values():
        check_floor(model, d)
        held.append(_Part(f"rigid floor '{d.name}'", d.nodes, np.eye(3), np.array([1, 1, 0, 0, 0, 1], bool), True))
    for c in model.constraints.values():
        held += parts(model, c)
    if not held:
        return None, free
    S = _Rows(model, index)
    for p in held:
        if p.middle is None:
            S.rigid(p, active)
    lines = [p for p in held if p.middle is not None]
    for p in lines:
        S.take(p, p.nodes[2:])
    n_dof = 6 * len(index)
    taken = np.zeros(n_dof, bool)
    taken[list(S.rows)] = True
    own = free[~taken[free]]
    column = {int(a): j for j, a in enumerate(own)}
    shift = len(own)
    done = {a: {shift + j: v for j, v in r.items()} for a, r in S.rows.items()}
    waiting = {6 * index[p.nodes[2]] + int(k): p for p in lines for k in np.where(p.selected & active)[0]}

    def row(a: int) -> Dict[int, float]:
        return done[a] if a in done else {column[a]: 1.0} if a in column else {}

    while waiting:          # the end of a line may be the middle of another one
        ready = [a for a, p in waiting.items() if not any(6 * index[n] + a % 6 in waiting for n in p.nodes[:2])]
        if not ready:
            p = next(iter(waiting.values()))
            raise ValueError(f"{p.name}: Line constraints depend on each other in a circle; take one of them out")
        for a in ready:
            p = waiting.pop(a)
            out: Dict[int, float] = {}
            for n, f in ((p.nodes[0], 1.0 - p.middle), (p.nodes[1], p.middle)):
                for j, v in row(6 * index[n] + a % 6).items():
                    out[j] = out.get(j, 0.0) + f * v
            done[a] = out
    entries = [(a, j, v) for a, r in done.items() for j, v in r.items()]
    entries += [(int(a), j, 1.0) for j, a in enumerate(own)]
    rows, cols, vals = zip(*entries) if entries else ((), (), ())
    dof = np.array(own.tolist() + S.unknowns, int)
    return sp.csc_matrix((vals, (rows, cols)), shape=(n_dof, len(dof))), dof


def check_all(model: Model) -> None:
    """ValueError if the rigid floors and constraints cannot be analysed together."""
    index = {n: k for k, n in enumerate(model.nodes)}
    fixed = np.array([n.restraint for n in model.nodes.values()], bool).ravel() | np.tile(~np.array(model.active_dofs, bool), len(index))
    transformation(model, index, np.where(~fixed)[0])
