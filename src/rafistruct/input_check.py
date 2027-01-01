"""Input values that no real structure has, found before the analysis.

Without this check they gave wrong results in silence (Poisson's ratio 0.7, an I-section with flanges thicker than its depth) or an
error that did not name the cause ("Singular matrix" for a load that is not a number).
"""
from __future__ import annotations

import math
from dataclasses import fields
from typing import Dict, Iterable, List, Optional, Tuple

Problem = Tuple[str, Tuple[Tuple[str, str], ...]]       # text, (kind, name) of the elements it is about
LOADS = (("nodal", "node"), ("distributed", "frame"), ("point", "frame"), ("shell", "shell"), ("ground", "node"),
         ("frame_temperature", "frame"), ("shell_temperature", "shell"), ("shell_pressure", "shell"))


def _not_finite(owner) -> Optional[str]:
    """Name of the first field of a dataclass with a number that is not finite."""
    for f in fields(owner):
        v = getattr(owner, f.name)
        values = v if isinstance(v, (tuple, list)) else v.values() if isinstance(v, dict) else (v,)
        if any(isinstance(x, float) and not math.isfinite(x) for x in values):
            return f.name
    return None


def material_problem(m) -> Optional[str]:
    """An isotropic material needs E > 0 and -1 < nu <= 0.5, or its strain energy could be negative (Timoshenko and Goodier, "Theory
    of Elasticity", 3rd ed.: G and the bulk modulus are positive)."""
    who = f"Material '{m.name}'"
    bad = _not_finite(m)
    if bad:
        return f"{who}: {bad} is not a finite number"
    if not m.E > 0.0:
        return f"{who}: the modulus of elasticity E must be greater than 0, got {m.E:g}"
    if not -1.0 < m.nu <= 0.5:
        return f"{who}: Poisson's ratio must be greater than -1 and at most 0.5, got {m.nu:g}"
    return None


def i_shape_problem(name: str, dims: Dict[str, float]) -> Optional[str]:
    """Dimensions that no I-section can have."""
    h, b, tf, tw = (dims[k] for k in ("depth", "flange_width", "flange_thickness", "web_thickness"))
    if not all(math.isfinite(v) and v > 0.0 for v in (h, b, tf, tw)):
        return f"Section '{name}': all dimensions of an I-section must be greater than 0"
    if 2.0 * tf >= h or tw >= b:
        return (f"Section '{name}': the plates are thicker than the section (depth {h:g}, flanges 2 x {tf:g}; "
                f"flange width {b:g}, web {tw:g})")
    return None


def _section_problem(s) -> Optional[str]:
    bad = _not_finite(s)
    if bad:
        return f"Section '{s.name}': {bad} is not a finite number"
    needed = ("depth", "flange_width", "flange_thickness", "web_thickness")
    return i_shape_problem(s.name, s.dims) if s.shape == "I" and s.dims and all(k in s.dims for k in needed) else None


def problems(model) -> List[Problem]:
    """Impossible values in what the frames, shells and load cases use. A definition that nothing uses does not stop the analysis."""
    out: List[Problem] = []

    def add(text: Optional[str], objects: Iterable[Tuple[str, str]]) -> None:
        if text:
            out.append((text, tuple(dict.fromkeys(objects))))

    # section or material -> the elements that use it
    frames: Dict[str, List[Tuple[str, str]]] = {}
    shells: Dict[str, List[Tuple[str, str]]] = {}
    materials: Dict[str, List[Tuple[str, str]]] = {}
    for f in model.frames.values():
        varying = model.nonprismatic.get(f.section)
        for s in (varying.used() if varying is not None else (f.section,)):
            frames.setdefault(s, []).append(("frame", f.name))
    for s in model.shells.values():
        shells.setdefault(s.section, []).append(("shell", s.name))
    for n in model.nodes.values():
        bad = _not_finite(n)
        add(bad and f"Node '{n.name}': {bad} is not a finite number", [("node", n.name)])
    for table, used in ((model.sections, frames), (model.shell_sections, shells)):
        for name, users in used.items():
            s = table.get(name)
            if s is None:
                continue                        # a missing definition is reported where it is looked up
            if used is frames:
                add(_section_problem(s), users)
            elif not (math.isfinite(s.thickness) and s.thickness > 0.0):
                add(f"Shell section '{name}': the thickness must be greater than 0, got {s.thickness:g}", users)
            materials.setdefault(s.material, []).extend(users)
    for name, users in materials.items():
        if name in model.materials:
            add(material_problem(model.materials[name]), users)
    for case in model.load_cases.values():
        if not math.isfinite(case.self_weight):
            add(f"Load case '{case.name}': the self-weight multiplier is not a finite number", ())
        for table, kind in LOADS:
            for load in getattr(case, table):
                bad = _not_finite(load)
                if bad:
                    name = getattr(load, kind)
                    add(f"Load case '{case.name}': a load on {kind} '{name}' is not a finite number ({bad})", [(kind, name)])
    return out


def check(model) -> None:
    """ValueError with the first problem, and how many more there are."""
    found = problems(model)
    if found:
        more = f" ({len(found) - 1} more problems of this kind)" if len(found) > 1 else ""
        raise ValueError(found[0][0] + more)
