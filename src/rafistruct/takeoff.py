"""Material list: number, length or area, volume and weight of the elements by section property.

Volume of a frame = the integral of the section area over the length from node to node; of a shell = area of the middle surface x
thickness. Weight = volume x unit weight of the material x weight modifier of the element, as in the self weight of the analysis, so the
sum of the weights is the total reaction of a load case that has only the self weight. The area modifier changes neither.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Collection, List, Optional

import numpy as np

from .model import Model
from .nonprismatic import Profile

FRAME, SHELL = "Frame", "Shell"


@dataclass
class MaterialRow:
    """Units of the model. length: only frames; area: only shells."""

    section: str
    kind: str
    material: str
    pieces: int = 0
    length: Optional[float] = None
    area: Optional[float] = None
    volume: float = 0.0
    weight: float = 0.0


def material_list(model: Model, frames: Optional[Collection[str]] = None, shells: Optional[Collection[str]] = None) -> List[MaterialRow]:
    """One row per section that is used, in the order of the elements. frames, shells: only these elements (None: all)."""
    m, rows = model, {}     # type: Model, Dict[Tuple[str, str], MaterialRow]
    for name, f in m.frames.items():
        if frames is not None and name not in frames:
            continue
        material = m.section_material(f.section)
        row = rows.setdefault((FRAME, f.section), MaterialRow(f.section, FRAME, material, length=0.0))
        length = float(np.linalg.norm(np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz)))
        if f.section in m.nonprismatic:         # the area is linear along every part
            volume = sum(0.5 * (p.a.A + p.b.A) * (p.x1 - p.x0) for p in Profile(m.nonprismatic[f.section], m.sections, length).parts)
        else:
            volume = m.sections[f.section].A * length
        row.length += length
        _add(row, volume, m.materials[material].weight * f.modifiers[7])
    for name, s in m.shells.items():
        if shells is not None and name not in shells:
            continue
        ss = m.shell_sections[s.section]
        row = rows.setdefault((SHELL, s.section), MaterialRow(s.section, SHELL, ss.material, area=0.0))
        a, b, c, d = (np.array(m.nodes[n].xyz) for n in s.nodes)
        area = 0.5 * float(np.linalg.norm(np.cross(c - a, d - b)))
        row.area += area
        _add(row, area * ss.thickness, m.materials[ss.material].weight * s.modifiers[9])
    return list(rows.values())


def _add(row: MaterialRow, volume: float, weight: float) -> None:
    row.pieces += 1
    row.volume += volume
    row.weight += volume * weight
