"""Convert a RafiStruct model to PyNite (MIT licence) to cross-check results.

PyNite uses Euler-Bernoulli beams (no shear deformation), so for the comparison
set As2 = As3 = 0. Only loads in global directions (X, Y, Z, Gravity) are supported
because PyNite's local axes differ from those of RafiStruct. The compared results are global
displacements and reactions, which do not depend on local axes.
"""
from __future__ import annotations

from typing import Dict

import numpy as np

from .model import Model

_GLOBAL = {"X": ("FX", 1.0), "Y": ("FY", 1.0), "Z": ("FZ", 1.0), "GRAVITY": ("FZ", -1.0)}


def _dir(direction: str):
    d = direction.strip().upper()
    if d not in _GLOBAL:
        raise ValueError(f"PyNite comparison only supports loads in global directions, not '{direction}'")
    return _GLOBAL[d]


def to_pynite(model: Model):
    from Pynite import FEModel3D

    fe = FEModel3D()
    for n in model.nodes.values():
        fe.add_node(n.name, n.x, n.y, n.z)
        held = [r or not a for r, a in zip(n.restraint, model.active_dofs)]
        if any(held):
            fe.def_support(n.name, *held)
        if any(n.spring):
            raise ValueError("Nodal springs are not supported in the PyNite comparison")
    for m in model.materials.values():
        fe.add_material(m.name, m.E, m.G, m.nu, m.weight)
    for s in model.sections.values():
        if s.As2 or s.As3:
            raise ValueError(f"Section '{s.name}': set As2 = As3 = 0 for the PyNite comparison")
        if any(s.shear_centre):
            raise ValueError(f"Section '{s.name}': the shear centre is not supported in the PyNite comparison")
        if s.I23:
            raise ValueError(f"Section '{s.name}': the product of inertia I23 is not supported in the PyNite comparison")
        fe.add_section(s.name, s.A, s.I2, s.I3, s.J)
    from .element import local_axes

    for f in model.frames.values():
        if f.section in model.nonprismatic:
            raise ValueError(f"Frame '{f.name}': a section that varies along the frame is not supported in the PyNite comparison")
        sec = model.sections[f.section]
        fe.add_member(f.name, f.node_i, f.node_j, sec.material, f.section)
        # Rotate PyNite local axes so that its y axis matches axis 2 of RafiStruct
        R, _ = local_axes(model.nodes[f.node_i].xyz, model.nodes[f.node_j].xyz, f.angle)
        mem = fe.members[f.name]
        Tp = mem.T()[:3, :3]
        theta = float(np.degrees(np.arctan2(R[1] @ Tp[2], R[1] @ Tp[1])))
        for cand in (theta, -theta):
            mem.rotation = cand
            if np.allclose(mem.T()[1, :3], R[1], atol=1e-9):
                break
        else:
            raise RuntimeError(f"Could not match PyNite local axes for '{f.name}'")
        if f.wall_i or f.wall_j:
            raise ValueError("Wall connections are not supported in the PyNite comparison")
        if any(f.release_i) or any(f.release_j):
            raise ValueError("End releases are not supported in the PyNite comparison")

    for name, lc in model.load_cases.items():
        if lc.self_weight:
            fe.add_member_self_weight("FZ", -lc.self_weight, name)
        for ld in lc.nodal:
            for k, d in enumerate(("FX", "FY", "FZ", "MX", "MY", "MZ")):
                if ld.values[k]:
                    fe.add_node_load(ld.node, d, ld.values[k], name)
        if lc.frame_temperature or lc.shell_temperature:
            raise ValueError("Temperature loads are not supported in the PyNite comparison")
        for ld in lc.distributed:
            d, sgn = _dir(ld.direction)
            L = _length(model, ld.frame)
            a, b = (ld.start * L, ld.end * L) if ld.relative else (ld.start, ld.end)
            fe.add_member_dist_load(ld.frame, d, sgn * ld.value, sgn * ld.end_value, a, b, name)
        for ld in lc.point:
            if ld.moment:
                raise ValueError("Concentrated moments on members are not supported in the PyNite comparison")
            d, sgn = _dir(ld.direction)
            L = _length(model, ld.frame)
            x = ld.position * L if ld.relative else ld.position
            fe.add_member_pt_load(ld.frame, d, sgn * ld.value, x, name)
        fe.add_load_combo(name, {name: 1.0})
    for name, c in model.combinations.items():
        if c.kind != "linear":
            continue
        if not all(k in model.load_cases for k in c.factors):
            continue
        fe.add_load_combo(name, dict(c.factors))
    return fe


def _length(model: Model, frame: str) -> float:
    f = model.frames[frame]
    a = np.array(model.nodes[f.node_i].xyz)
    b = np.array(model.nodes[f.node_j].xyz)
    return float(np.linalg.norm(b - a))


def pynite_results(model: Model) -> Dict[str, Dict[str, Dict[str, np.ndarray]]]:
    """Run PyNite. Returns {combo: {"U": {node: 6}, "R": {node: 6}}}."""
    fe = to_pynite(model)
    fe.analyze_linear(check_stability=True)
    out = {}
    for combo in fe.load_combos:
        U, R = {}, {}
        for name, n in fe.nodes.items():
            U[name] = np.array([n.DX[combo], n.DY[combo], n.DZ[combo],
                                n.RX[combo], n.RY[combo], n.RZ[combo]])
            R[name] = np.array([n.RxnFX[combo], n.RxnFY[combo], n.RxnFZ[combo],
                                n.RxnMX[combo], n.RxnMY[combo], n.RxnMZ[combo]])
        out[combo] = {"U": U, "R": R}
    return out
