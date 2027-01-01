"""Properties of the selected objects, for the Floating Property Window (ROADMAP 16.6), Qt-free. The functions that change the model
are called inside ``Document.edit``."""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, replace
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .. import nonprismatic
from .document import Document

KINDS = ("node", "frame", "shell", "link")


class _Mixed:
    """The selected objects have different values."""

    def __repr__(self) -> str:
        return "MIXED"


MIXED = _Mixed()


def common(values: Iterable) -> object:
    """The value that all have, or MIXED."""
    values = list(values)
    return values[0] if all(v == values[0] for v in values) else MIXED


def _each(rows: Iterable[Sequence]) -> Tuple[object, ...]:
    return tuple(common(column) for column in zip(*rows))


def read(doc: Document) -> Dict[str, Dict[str, object]]:
    """kind -> what the property window shows; only the kinds that are selected. "names" and, for one object, "text"."""
    m, out = doc.model, {}
    names = {k: doc.selected(k) for k in KINDS}
    if names["node"]:
        nodes = [m.nodes[n] for n in names["node"]]
        out["node"] = {"restraint": _each(n.restraint for n in nodes)}
        if len(nodes) == 1:
            out["node"]["text"] = "X {:.6g}, Y {:.6g}, Z {:.6g}".format(*nodes[0].xyz)
    if names["frame"]:
        frames = [m.frames[n] for n in names["frame"]]
        out["frame"] = {"section": common(f.section for f in frames), "material": common(m.section_material(f.section) for f in frames),
                        "varies": any(f.section in m.nonprismatic for f in frames), "angle": common(f.angle for f in frames),
                        "release_i": _each(f.release_i for f in frames), "release_j": _each(f.release_j for f in frames)}
        if len(frames) == 1:
            f = frames[0]
            out["frame"]["text"] = f"{f.node_i} to {f.node_j}, length {math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz):.6g}"
    if names["shell"]:
        shells = [m.shells[n] for n in names["shell"]]
        out["shell"] = {"section": common(s.section for s in shells),
                        "material": common(m.shell_sections[s.section].material for s in shells),
                        "angle": common(s.angle for s in shells)}
        if len(shells) == 1:
            out["shell"]["text"] = ", ".join(shells[0].nodes)
    if names["link"]:
        links = [m.links[n] for n in names["link"]]
        out["link"] = {"prop": common(k.prop for k in links), "angle": common(k.angle for k in links)}
        if len(links) == 1:
            out["link"]["text"] = f"{links[0].node_i} to {links[0].node_j or 'the ground'}"
    for kind, values in out.items():
        values["names"] = names[kind]
    return out


def set_value(doc: Document, kind: str, names: Iterable[str], field: str, value) -> None:
    """A section, an angle or a link property."""
    table = {"frame": doc.model.frames, "shell": doc.model.shells, "link": doc.model.links}[kind]
    known = {("frame", "section"): doc.model.frame_sections(), ("shell", "section"): doc.model.shell_sections,
             ("link", "prop"): doc.model.link_properties}.get((kind, field))
    if known is not None and value not in known:
        raise ValueError(f"'{value}' is not defined")
    if field == "angle" and not math.isfinite(value):
        raise ValueError("The angle must be a number")
    for n in names:
        setattr(table[n], field, value)


def set_flag(doc: Document, kind: str, names: Iterable[str], field: str, k: int, on: bool) -> None:
    """One degree of freedom of a restraint (node: "restraint") or of a release (frame: "release_i", "release_j")."""
    table = doc.model.nodes if kind == "node" else doc.model.frames
    for n in names:
        flags = list(getattr(table[n], field))
        flags[k] = bool(on)
        setattr(table[n], field, tuple(flags))


def set_restraint(doc: Document, names: Iterable[str], restraint: Sequence[bool]) -> None:
    for n in names:
        doc.model.nodes[n].restraint = tuple(map(bool, restraint))


# --- material: it belongs to the section ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SectionUse:
    section: str
    others: int                 # frames or shells with this section that are not selected
    varying: Tuple[str, ...]    # sections that vary along the frame and use it

    @property
    def shared(self) -> bool:
        return bool(self.others or self.varying)


def sections_to_change(doc: Document, kind: str, names: Iterable[str], material: str) -> List[SectionUse]:
    """The sections of the selected frames or shells that have another material, and who else uses them."""
    m, chosen = doc.model, set(names)
    table, sections = (m.frames, m.sections) if kind == "frame" else (m.shells, m.shell_sections)
    out = []
    for s in dict.fromkeys(table[n].section for n in names):
        if s not in sections:
            raise ValueError(f"Section '{s}' varies along the frame: change the material of the sections at its ends")
        if sections[s].material != material:
            others = sum(1 for n, x in table.items() if x.section == s and n not in chosen)
            out.append(SectionUse(s, others, tuple(doc.varying_users(s)) if kind == "frame" else ()))
    return out


def set_material(doc: Document, kind: str, names: Sequence[str], material: str, only_selected: bool) -> Optional[str]:
    """Another material for the sections of the selected objects. only_selected: a section that others use too stays as it is, and the
    selected objects get a copy of it. Returns a text about new sections."""
    m = doc.model
    if material not in m.materials:
        raise ValueError(f"Material '{material}' is not defined")
    table, sections = (m.frames, m.sections) if kind == "frame" else (m.shells, m.shell_sections)
    new = []
    for use in sections_to_change(doc, kind, names, material):
        if not (only_selected and use.shared):
            sections[use.section].material = material
            continue
        taken = m.frame_sections() if kind == "frame" else m.shell_sections
        name, k = f"{use.section}_{material}", 2
        while name in taken:
            name, k = f"{use.section}_{material}_{k}", k + 1
        sections[name] = replace(copy.deepcopy(sections[use.section]), name=name, material=material)
        if kind == "frame" and use.section in doc.section_shapes:
            doc.section_shapes[name] = copy.deepcopy(doc.section_shapes[use.section])
        for n in names:
            if table[n].section == use.section:
                table[n].section = name
        new.append(name)
    for s in m.nonprismatic.values():
        nonprismatic.check(s, m.sections)
    return f"New section {', '.join(new)}" if new else None
