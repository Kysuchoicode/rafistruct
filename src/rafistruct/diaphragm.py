"""Rigid floors (diaphragm constraint, roadmap step 13.2).

The nodes of a diaphragm move in plan and turn about the vertical axis as one rigid plate. With the plate motion
(UX, UY, RZ) at a reference point (x0, y0):

    ux = UX - (y - y0) RZ,   uy = UY + (x - x0) RZ,   rz = RZ

This is the kinematics of a rigid body for small rotations (CSI Analysis Reference Manual, "Constraints and Welds",
"Diaphragm Constraint"). The equations are eliminated exactly, together with those of the other joint constraints, see
rafistruct/constraints.py.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import numpy as np

from .model import DOF_NAMES, Diaphragm, Model

IN_PLANE = (0, 1, 5)        # UX, UY, RZ
FLAT = 1e-4                 # largest elevation difference in a rigid floor, relative to the model size (5 mm for 50 m)


def _tol(model: Model) -> float:
    P = np.array([n.xyz for n in model.nodes.values()])
    return FLAT * max(1.0, float(np.linalg.norm(np.ptp(P, axis=0))))


def check(model: Model, d: Diaphragm) -> None:
    """ValueError if the diaphragm cannot be analysed."""
    if len(d.nodes) < 2:
        raise ValueError(f"Diaphragm '{d.name}': at least 2 nodes are needed")
    z = [model.nodes[n].z for n in d.nodes]
    lo, hi = int(np.argmin(z)), int(np.argmax(z))
    if z[hi] - z[lo] > _tol(model):
        raise ValueError(f"Diaphragm '{d.name}': nodes '{d.nodes[lo]}' (Z = {z[lo]:g}) and '{d.nodes[hi]}' "
                         f"(Z = {z[hi]:g}) are not at the same elevation. For a floor with steps or a slope use a Body constraint")
    for n in d.nodes:
        held = [DOF_NAMES[k] for k in IN_PLANE if model.nodes[n].restraint[k]]
        if held:
            raise ValueError(f"Diaphragm '{d.name}': node '{n}' has a support in {', '.join(held)}. A rigid floor "
                             "cannot share its horizontal reaction between rigid supports; take the node out of the "
                             "diaphragm or use springs")


def levels(model: Model, nodes: Optional[Sequence[str]] = None) -> List[Tuple[float, List[str]]]:
    """Nodes by elevation, lowest first: [(Z, names)]. Elevations within the tolerance count as one."""
    names = sorted(model.nodes if nodes is None else nodes, key=lambda n: model.nodes[n].z)
    out: List[Tuple[float, List[str]]] = []
    for n in names:
        z = model.nodes[n].z
        if out and z - out[-1][0] <= _tol(model):
            out[-1][1].append(n)
        else:
            out.append((z, [n]))
    return out


def by_elevation(model: Model, nodes: Optional[Sequence[str]] = None) -> Tuple[List[Diaphragm], List[str]]:
    """One diaphragm per elevation for the nodes (default all). Nodes supported in plan are left out, as are nodes
    of columns between floors (an elevation where no horizontal frame and no horizontal shell ends).

    Returns the new diaphragms and the nodes of a floor that were left out because of a support."""
    z = {n: k for k, (_, names) in enumerate(levels(model)) for n in names}
    floor = set()
    for f in model.frames.values():
        if z[f.node_i] == z[f.node_j]:
            floor |= {f.node_i, f.node_j}
    for s in model.shells.values():
        if len({z[n] for n in s.nodes}) == 1:
            floor |= set(s.nodes)
    made, left = [], []
    for _, names in levels(model, nodes):
        names = [n for n in names if n in floor]
        held = [n for n in names if any(model.nodes[n].restraint[k] for k in IN_PLANE)]
        keep = [n for n in names if n not in held]
        if len(keep) < 2:
            continue
        left += held
        for d in list(model.diaphragms.values()):       # the nodes move from their old diaphragm to the new one
            d.nodes = tuple(n for n in d.nodes if n not in keep)
            if len(d.nodes) < 2:
                del model.diaphragms[d.name]
        k = 1
        while f"DIAPH{k}" in model.diaphragms or f"DIAPH{k}" in model.constraints:
            k += 1
        made.append(model.add_diaphragm(f"DIAPH{k}", keep))
    return made, left
