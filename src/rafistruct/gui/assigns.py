"""Copy what is assigned to one object and paste it on others (Edit > Copy Assigns, Paste Assigns; roadmap step 16.1), and the
named property sets. Qt-free. Call `paste` and `redefine` inside ``Document.edit``.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, replace
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ..model import DOF_NAMES, FRAME_MODIFIER_NAMES, SHELL_MODIFIER_NAMES, Model
from .document import Document, Obj, natsorted
from .selecting import KINDS

FORCES = ("P", "V2", "V3", "T", "M2", "M3")
LOADS = {"node": {"loads": "nodal", "settlements": "ground"},
         "frame": {"distributed": "distributed", "point": "point", "temperature": "frame_temperature"},
         "shell": {"uniform": "shell", "pressure": "shell_pressure", "temperature": "shell_temperature"}, "link": {}}
FIELDS = {"node": {"restraints": ("restraint",), "springs": ("spring", "spring_coupled"), "mass": ("mass",), "patterns": ("patterns",)},
          "frame": {"section": ("section",), "angle": ("angle",), "releases": ("release_i", "release_j"), "modifiers": ("modifiers",),
                    "limits": ("limit_compression", "limit_tension"), "offsets": ("offset_i", "offset_j", "rigid_zone"),
                    "wall": ("wall_i", "wall_j")},
          "shell": {"section": ("section",), "angle": ("angle",), "modifiers": ("modifiers",)},
          "link": {"property": ("prop",), "angle": ("angle",)}}
# what can be pasted: kind -> [(key, text)]
ITEMS = {
    "node": [("restraints", "Restraints"), ("springs", "Springs"), ("mass", "Mass"), ("patterns", "Joint pattern values"),
             ("loads", "Joint loads"), ("settlements", "Support settlements"), ("groups", "Groups")],
    "frame": [("section", "Section"), ("angle", "Local axis angle"), ("releases", "End releases"), ("modifiers", "Property modifiers"),
              ("limits", "Tension/compression limits"), ("offsets", "End length offsets"), ("wall", "Connection to a wall"),
              ("springs", "Line springs"), ("design", "Design data"), ("distributed", "Distributed loads"), ("point", "Point loads"),
              ("temperature", "Temperature loads"), ("groups", "Groups")],
    "shell": [("section", "Section"), ("angle", "Local axis angle"), ("modifiers", "Property modifiers"), ("springs", "Area springs"), ("uniform", "Uniform loads"),
              ("pressure", "Surface pressures"), ("temperature", "Temperature loads"), ("groups", "Groups")],
    "link": [("property", "Property"), ("angle", "Local axis angle"), ("groups", "Groups")]}


def _factors(names: Sequence[str], values: Sequence[float]) -> str:
    return ", ".join(f"{n} {v:g}" for n, v in zip(names, values) if v != 1.0)


def release_text(ends: Sequence[Sequence[bool]]) -> str:
    return "; ".join(f"end {e}: {', '.join(n for n, r in zip(FORCES, rel) if r)}" for e, rel in zip("ij", ends) if any(rel))


@dataclass
class Copied:
    """Data of one object: item -> values. An item that is empty on the object has the text ""."""

    name: str
    values: Dict[str, object]
    texts: Dict[str, str]


def _read(m: Model, kind: str, name: str) -> Copied:
    x = getattr(m, KINDS[kind])[name]
    v: Dict[str, object] = {k: tuple(copy.deepcopy(getattr(x, f)) for f in fields) for k, fields in FIELDS[kind].items()}
    for k, what in LOADS[kind].items():
        v[k] = {lc.name: [copy.copy(l) for l in getattr(lc, what) if getattr(l, kind) == name] for lc in m.load_cases.values()}
        v[k] = {c: ls for c, ls in v[k].items() if ls}
    if kind in ("frame", "shell"):
        items = m.line_springs if kind == "frame" else m.area_springs
        v["springs"] = [copy.copy(s) for s in items if getattr(s, kind) == name]
    if kind == "frame":
        v["design"] = copy.copy(m.frame_design.get(name))
    v["groups"] = m.groups_of(kind, name)

    t = {k: "; ".join(f"{len(ls)} in {c}" for c, ls in v[k].items()) for k in LOADS[kind]}
    t["groups"] = ", ".join(v["groups"])
    if kind == "node":
        t["restraints"] = ", ".join(d for d, r in zip(DOF_NAMES, x.restraint) if r)
        t["springs"] = ", ".join(f"{d} {k:g}" for d, k in zip(DOF_NAMES, x.spring) if k) or ("coupled" if x.spring_coupled else "")
        t["mass"] = f"{x.mass:g}" if x.mass else ""
        t["patterns"] = ", ".join(f"{p} {a:g}" for p, a in x.patterns.items())
    else:
        t["property" if kind == "link" else "section"] = x.prop if kind == "link" else x.section
    if kind in ("frame", "shell", "link"):
        t["angle"] = f"{x.angle:g}" if x.angle else ""
    if kind in ("frame", "shell"):
        t["modifiers"] = _factors(FRAME_MODIFIER_NAMES if kind == "frame" else SHELL_MODIFIER_NAMES, x.modifiers)
        t["springs"] = ", ".join(f"{s.direction} {s.stiffness:g}" for s in v["springs"])
    if kind == "frame":
        t["releases"] = release_text(v["releases"])
        t["limits"] = ", ".join(f"{k} {a:g}" for k, a in (("compression", x.limit_compression), ("tension", x.limit_tension))
                                if a is not None)
        t["offsets"] = f"{x.offset_i:g}, {x.offset_j:g}, factor {x.rigid_zone:g}" if x.has_offsets else ""
        t["wall"] = ", ".join(f"end {e}" for e, w in (("i", x.wall_i), ("j", x.wall_j)) if w)
        t["design"] = "given" if v["design"] is not None else ""
    return Copied(name, v, t)


class AssignClipboard:
    """What was assigned to at most one node, one frame, one shell and one link. Later changes of the model do not change it."""

    def __init__(self):
        self.data: Dict[str, Copied] = {}
        self.units: Tuple[Optional[str], str] = (None, "")

    def copy(self, doc: Document, objs: Iterable[Obj]) -> str:
        """Returns what was copied, as a text."""
        objs = natsorted_objects(objs)
        many = [k for k in KINDS if sum(kind == k for kind, _ in objs) > 1]
        if not objs or many:
            raise ValueError("Select one object to copy its assignments" + (f"; {many[0]}s: more than one is selected" if many else ""))
        self.data = {kind: _read(doc.model, kind, n) for kind, n in objs}
        self.units = (doc.model.units, doc.model.temperature_unit)
        return ", ".join(f"{kind} {n}" for kind, n in objs)

    def paste(self, doc: Document, objs: Iterable[Obj], items: Dict[str, Set[str]], add_loads: bool = False) -> int:
        """Give the objects the chosen items (kind -> keys of ITEMS) of the copied object of their kind. An item that the copied
        object does not have is removed. add_loads: loads are added to those there. Groups are only joined, never left.
        Returns the number of objects changed."""
        if not self.data:
            raise ValueError("No assignments have been copied yet")
        if self.units != (doc.model.units, doc.model.temperature_unit):
            raise ValueError("The units of the model have changed since the assignments were copied; copy them again")
        n = 0
        for kind in KINDS:
            names = natsorted(name for k, name in objs if k == kind)
            keys = items.get(kind, set())
            unknown = set(keys) - {k for k, _ in ITEMS[kind]}
            if unknown:
                raise KeyError(f"Unknown assignment '{min(unknown)}' of a {kind}")
            if names and keys and kind in self.data:
                _paste(doc, kind, names, self.data[kind], keys, add_loads)
                n += len(names)
        if not n:
            raise ValueError("Nothing was pasted: select objects of the kind that was copied, and at least one assignment")
        return n


def natsorted_objects(objs: Iterable[Obj]) -> List[Obj]:
    objs = set(objs)
    return [(k, n) for k in KINDS for n in natsorted(name for kind, name in objs if kind == k)]


def _check_there(m: Model, kind: str, v: Dict[str, object], keys: Set[str]) -> None:
    """Definitions may have been deleted or renamed since the copy."""
    need = [("Load case", c, m.load_cases) for k in LOADS[kind] if k in keys for c in v[k]]
    need += [("Joint pattern", l.pattern, m.joint_patterns) for k in LOADS[kind] if k in keys for ls in v[k].values() for l in ls
             if getattr(l, "pattern", None) is not None]
    if "section" in keys:
        need.append(("Section", v["section"][0], m.frame_sections() if kind == "frame" else m.shell_sections))
    if "property" in keys:
        need.append(("Link property", v["property"][0], m.link_properties))
    if "patterns" in keys:
        need += [("Joint pattern", p, m.joint_patterns) for p in v["patterns"][0]]
    if "groups" in keys:
        need += [("Group", g, m.groups) for g in v["groups"]]
    for what, name, there in need:
        if name not in there:
            raise ValueError(f"{what} '{name}' of the copied {kind} is no longer in the model")


def _paste(doc: Document, kind: str, names: List[str], src: Copied, keys: Set[str], add_loads: bool) -> None:
    m, v, chosen = doc.model, src.values, set(names)
    _check_there(m, kind, v, keys)
    table = getattr(m, KINDS[kind])
    for n in names:
        for k in keys & set(FIELDS[kind]) - {"offsets"}:
            for f, value in zip(FIELDS[kind][k], v[k]):
                setattr(table[n], f, copy.deepcopy(value))
        if "offsets" in keys:
            m.set_end_offsets(n, *v["offsets"])
    if "springs" in keys and kind in ("frame", "shell"):
        attr = "line_springs" if kind == "frame" else "area_springs"
        setattr(m, attr, [s for s in getattr(m, attr) if getattr(s, kind) not in chosen] +
                [replace(s, **{kind: n}) for n in names for s in v["springs"]])
    if "design" in keys:
        for n in names:
            m.frame_design.pop(n, None)
            if v["design"] is not None:
                m.set_frame_design(n, copy.copy(v["design"]))
    for k in LOADS[kind]:
        if k in keys:
            for lc in m.load_cases.values():
                attr = LOADS[kind][k]
                kept = [l for l in getattr(lc, attr) if add_loads or getattr(l, kind) not in chosen]
                setattr(lc, attr, kept + [replace(l, **{kind: n}) for n in names for l in v[k].get(lc.name, [])])
    if "groups" in keys:
        for g in v["groups"]:
            m.assign_to_group(g, KINDS[kind], names)
    if kind == "frame":
        _check_positions(doc, names)
    if kind == "node" and keys & {"restraints", "settlements"}:
        for lc in m.load_cases.values():
            for g in lc.ground:
                if g.node in chosen and any(x and not r for x, r in zip(g.values, m.nodes[g.node].restraint)):
                    raise ValueError(f"Node '{g.node}' would have a support settlement in load case '{lc.name}' in a direction that is "
                                     "not restrained; paste the restraints and the settlements together")


def _check_positions(doc: Document, frames: Sequence[str]) -> None:
    """Loads at absolute distances must lie on the frame they are pasted on."""
    m = doc.model
    length = {n: math.dist(m.nodes[m.frames[n].node_i].xyz, m.nodes[m.frames[n].node_j].xyz) for n in frames}
    for lc in m.load_cases.values():
        for l, end in [(l, l.end) for l in lc.distributed] + [(l, l.position) for l in lc.point]:
            if l.frame in length and not l.relative and end > length[l.frame] + doc.tolerance:
                raise ValueError(f"Frame '{l.frame}' is {length[l.frame]:g} long, shorter than the position {end:g} of a load of case "
                                 f"'{lc.name}' on it")


# --- named property sets -------------------------------------------------------------------------------------------
SET_KINDS = {"frame_modifiers": "Frame property modifiers", "shell_modifiers": "Shell property modifiers",
             "frame_releases": "Frame end releases"}


def set_text(kind: str, values) -> str:
    """The values of a set in one line."""
    if kind == "frame_releases":
        return release_text(values) or "no releases"
    return _factors(FRAME_MODIFIER_NAMES if kind == "frame_modifiers" else SHELL_MODIFIER_NAMES, values) or "all factors 1"


def with_values(m: Model, kind: str, values) -> List[str]:
    """Frames or shells that have exactly these values."""
    if kind == "frame_releases":
        return [f.name for f in m.frames.values() if (f.release_i, f.release_j) == tuple(values)]
    return [x.name for x in (m.frames if kind == "frame_modifiers" else m.shells).values() if x.modifiers == tuple(values)]


def give(m: Model, kind: str, names: Iterable[str], values) -> None:
    """Assign the values of a set to frames or shells."""
    for n in names:
        if kind == "frame_releases":
            m.frames[n].release_i, m.frames[n].release_j = values
        elif kind == "frame_modifiers":
            m.set_frame_modifiers(n, values)
        else:
            m.set_shell_modifiers(n, values)


def redefine(m: Model, kind: str, old: str, new: str, values, also: Iterable[str] = ()) -> None:
    """Rename a set and change its values, in its place in the list. also: objects that get the new values too."""
    sets = m.property_sets[kind]
    new = new.strip()
    if new != old and new in sets:
        raise ValueError(f"Property set '{new}' already exists")
    m.set_property_set(kind, new, values)
    values = sets[new]
    m.property_sets[kind] = {(new if k == old else k): (values if k == old else v) for k, v in sets.items() if k == old or k != new}
    give(m, kind, also, values)
