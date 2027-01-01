"""Changes of the open model that an assistant proposes and the user approves (no Qt here).

``propose`` carries the operations out on a copy of the model and keeps the copy as a ``Proposal``; the open model stays as it is.
Only the interface calls ``apply``, after the user has pressed Apply. The table that the user sees is the difference between the two
models (``changes.compare``), not the description given by the assistant.

The operations use the functions behind the drawing and assign commands of the interface, so new elements connect in the same way.
"""
from __future__ import annotations

import dataclasses
import difflib
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .. import APP_NAME, nonprismatic, sections
from ..gui import transform
from ..gui.checks import Message, find_problems
from ..gui.document import Document
from ..model import DESIGN_BASES, DOF_NAMES, SECTION_SHAPES, SHELL_TYPES, Material, Section
from .changes import FORCES, Change, compare
from .schema import check

WAITING, APPLIED, DISCARDED, REPLACED, OUTDATED = ("waiting for the user", "applied", "discarded by the user",
                                                  "replaced by a later proposal", "out of date")
NO_RUN, ANALYSIS, DESIGN = "none", "analysis", "analysis and design check"
MAX_OPERATIONS = 200
MAX_ELEMENTS = 3000         # new lines, shells or copies of one proposal
MAX_CHANGES = 60            # rows in the answer to the assistant; the user sees all of them
TAG = "@"


# --- operations: each one changes the copy of the document ---------------------------------------
def _tag(doc: Document, tag: Optional[str], objs) -> None:
    """Give new elements a name that later operations of the proposal can use. Kept as a group, because groups follow frames
    that are divided; ``_try`` removes it at the end."""
    if tag is None:
        return
    name = TAG + tag.strip().lstrip(TAG)
    if name in doc.model.groups:
        raise ValueError(f"the tag '{name}' is already in use")
    doc.model.add_group(name)
    for kind in ("node", "frame", "shell"):
        doc.model.assign_to_group(name, kind + "s", [n for k, n in objs if k == kind])


def _elements(doc: Document, kind: str, names: Sequence[str]) -> List[str]:
    """Names of elements; an entry '@tag' stands for the elements that an operation before made."""
    m = doc.model
    table, out = {"node": m.nodes, "frame": m.frames, "shell": m.shells}[kind], []
    for n in names:
        if n.startswith(TAG):
            if n not in m.groups:
                raise ValueError(f"there is no tag '{n}' in the operations before this one")
            found = list(getattr(m.groups[n], kind + "s"))
            if not found:
                raise ValueError(f"the tag '{n}' has no {kind}s")
            out += found
        elif n not in table:
            raise ValueError(f"the model has no {kind} '{n}'")
        else:
            out.append(n)
    return list(dict.fromkeys(out))


def _nodes(doc: Document, nodes: Sequence[str], points: Sequence[Sequence[float]]) -> List[str]:
    out = _elements(doc, "node", nodes)
    for p in points:
        n = doc.model.find_node(*p, tol=doc.tolerance)
        if n is None:
            raise ValueError(f"there is no node at ({p[0]:g}, {p[1]:g}, {p[2]:g})")
        out.append(n)
    if not out:
        raise ValueError("give nodes or points")
    return list(dict.fromkeys(out))


def _case(doc: Document, name: str):
    if name not in doc.model.load_cases:
        raise ValueError(f"there is no load case '{name}'. Load cases: {', '.join(doc.model.load_cases)}")
    return doc.model.load_cases[name]


def set_material(doc: Document, name: str, **values) -> None:
    old = doc.model.materials.get(name)
    if old is None and "E" not in values:
        raise ValueError(f"the new material '{name}' needs E")
    m = Material(name, **values) if old is None else dataclasses.replace(old, **values)
    if m.E <= 0.0 or m.weight < 0.0 or not 0.0 <= m.nu < 0.5:
        raise ValueError(f"material '{name}': E must be greater than 0, nu from 0 to below 0.5 and weight 0 or more")
    doc.model.add_material(m)


_DIMS = {"rectangle": ("depth", "width"), "circle": ("diameter",), "pipe": ("diameter", "thickness"),
         "I": ("depth", "flange_width", "flange_thickness", "web_thickness"),
         "box": ("depth", "width", "flange_thickness", "web_thickness"),
         "channel": ("depth", "flange_width", "flange_thickness", "web_thickness"),
         "tee": ("depth", "flange_width", "flange_thickness", "web_thickness"),
         "angle": ("depth", "width", "flange_thickness", "web_thickness")}


def set_section(doc: Document, name: str, material: str, shape: Optional[str] = None, dimensions: Optional[dict] = None,
                library: Optional[str] = None, standard: Optional[str] = None) -> None:
    m = doc.model
    if (shape is None) == (library is None):
        raise ValueError("give either shape with dimensions, or library")
    if material not in m.materials:
        raise ValueError(f"there is no material '{material}'. Materials: {', '.join(m.materials)}")
    if library is not None:
        if m.units is None:
            raise ValueError("the units of the model are not declared, so a section of the library cannot be converted to them")
        try:
            s = Section.from_library(library, material, m.units.split("-")[1], standard, name)
        except KeyError as exc:
            known = {r.designation.upper().replace(" ", ""): r.designation for r in sections.list_sections(standard)}
            near = difflib.get_close_matches(library.upper().replace(" ", ""), known, 6, 0.5)
            raise ValueError(f"{exc.args[0]}." + (f" Similar names: {', '.join(known[n] for n in near)}" if near else "")) from exc
    else:
        dims = dict(dimensions or {})
        needed, allowed = _DIMS[shape], _DIMS[shape] + (("root_radius",) if shape == "I" else ())
        if set(needed) - set(dims) or set(dims) - set(allowed):
            raise ValueError(f"the shape '{shape}' needs the dimensions {', '.join(needed)}"
                             + (" (and root_radius for a rolled section)" if shape == "I" else ""))
        if any(v <= 0.0 for k, v in dims.items() if k != "root_radius"):
            raise ValueError(f"section '{name}': the dimensions must be greater than 0")
        if shape == "I" and (2.0 * dims["flange_thickness"] >= dims["depth"] or dims["web_thickness"] >= dims["flange_width"]):
            raise ValueError(f"section '{name}': the plates are thicker than the section")
        s = {"rectangle": Section.rectangle, "circle": Section.circle, "pipe": Section.pipe, "I": Section.i_shape, "box": Section.box,
             "channel": Section.channel, "tee": Section.tee, "angle": Section.angle}[shape](name, material, **dims)
    old = m.sections.get(name)
    if old is not None and old.rebar is not None and s.shape == "rectangle":
        s = dataclasses.replace(s, rebar=old.rebar)
    m.add_section(s)
    for n in doc.varying_users(name):           # still possible with the new data?
        nonprismatic.check(m.nonprismatic[n], m.sections)
    doc.section_shapes.pop(name, None)          # the dimensions as the section dialog shows them
    if library is None:
        doc.section_shapes[name] = {"shape": {"rectangle": "rect", "I": "i"}.get(shape, shape), **s.dims}


def set_shell_section(doc: Document, name: str, material: str, thickness: float, shell_type: str = "thin") -> None:
    if material not in doc.model.materials:
        raise ValueError(f"there is no material '{material}'. Materials: {', '.join(doc.model.materials)}")
    if thickness <= 0.0:
        raise ValueError("the thickness must be greater than 0")
    doc.model.add_shell_section(name, material, thickness, shell_type)


def add_frames(doc: Document, section: str, lines: Sequence[Sequence[float]], tag: Optional[str] = None) -> None:
    m = doc.model
    if section not in m.frame_sections():
        raise ValueError(f"there is no frame section '{section}'. Sections: {', '.join(m.frame_sections())}")
    before = set(m.frames)
    for k, p in enumerate(lines, 1):
        if doc.add_frame(p[:3], p[3:], section) is None:
            raise ValueError(f"line {k} has no length, or there is already a frame between its ends")
    if tag is None:
        return
    # a line is divided at nodes on it, and it can divide older frames: keep the new frames that lie on the lines
    P = np.asarray(lines, float).reshape(-1, 2, 3)
    d = P[:, 1] - P[:, 0]
    objs = set()
    for f in m.frames.values():
        if f.name in before:
            continue
        ends = np.array([m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz])
        on = np.ones(len(P), bool)
        for x in ends:
            t = np.clip(np.einsum("ij,ij->i", x - P[:, 0], d) / np.einsum("ij,ij->i", d, d), 0.0, 1.0)
            on &= np.linalg.norm(P[:, 0] + t[:, None] * d - x, axis=1) <= 2.0 * doc.tolerance
        if on.any():
            objs |= {("frame", f.name), ("node", f.node_i), ("node", f.node_j)}
    _tag(doc, tag, objs)


def add_shells(doc: Document, section: str, corners: Sequence[Sequence[float]], n1: int = 1, n2: int = 1,
               tag: Optional[str] = None) -> None:
    m = doc.model
    if section not in m.shell_sections:
        raise ValueError(f"there is no shell section '{section}'. Shell sections: {', '.join(m.shell_sections)}")
    if n1 < 1 or n2 < 1 or len(corners) * n1 * n2 > MAX_ELEMENTS:
        raise ValueError(f"n1 and n2 must be 1 or more, with at most {MAX_ELEMENTS} shells in all")
    new = [s for c in corners for s in doc.add_shell(np.reshape(c, (4, 3)).tolist(), section, n1, n2)]
    _tag(doc, tag, {("shell", s) for s in new} | {("node", n) for s in new for n in m.shells[s].nodes})


def copy_elements(doc: Document, step: Sequence[float], copies: int, frames: Sequence[str] = (), shells: Sequence[str] = (),
                  tag: Optional[str] = None) -> None:
    objs = {("frame", n) for n in _elements(doc, "frame", frames)} | {("shell", n) for n in _elements(doc, "shell", shells)}
    if copies < 1 or copies * len(objs) > MAX_ELEMENTS:
        raise ValueError(f"copies must be 1 or more, with at most {MAX_ELEMENTS} new elements")
    if not any(step):
        raise ValueError("the step must not be zero")
    new = transform.replicate(doc, objs, transform.linear(*step, copies)).objects
    if not new:
        raise ValueError("all copies fall on elements that are already there")
    _tag(doc, tag, new | {("node", n) for n in transform.nodes_of(doc, new)})


def move_nodes(doc: Document, step: Sequence[float], nodes: Sequence[str] = (), points: Sequence[Sequence[float]] = ()) -> None:
    m = doc.model
    transform.move_nodes(doc, {n: np.add(m.nodes[n].xyz, step) for n in _nodes(doc, nodes, points)})


def set_supports(doc: Document, restrained: Sequence[str], nodes: Sequence[str] = (), points: Sequence[Sequence[float]] = ()) -> None:
    r = tuple(d in restrained for d in DOF_NAMES)
    for n in _nodes(doc, nodes, points):
        for lc in doc.model.load_cases.values():
            for g in lc.ground:
                if g.node == n and any(v and not held for v, held in zip(g.values, r)):
                    raise ValueError(f"node '{n}' has a settlement in load case '{lc.name}' in a direction that would become free")
        doc.model.nodes[n].restraint = r


def assign_frames(doc: Document, frames: Sequence[str], section: Optional[str] = None, angle: Optional[float] = None,
                  release_i: Optional[Sequence[str]] = None, release_j: Optional[Sequence[str]] = None) -> None:
    if section is None and angle is None and release_i is None and release_j is None:
        raise ValueError("give section, angle, release_i or release_j")
    if section is not None and section not in doc.model.frame_sections():
        raise ValueError(f"there is no frame section '{section}'. Sections: {', '.join(doc.model.frame_sections())}")
    for n in _elements(doc, "frame", frames):
        f = doc.model.frames[n]
        if section is not None:
            f.section = section
        if angle is not None:
            f.angle = float(angle)
        if release_i is not None:
            f.release_i = tuple(x in release_i for x in FORCES)
        if release_j is not None:
            f.release_j = tuple(x in release_j for x in FORCES)


def assign_shells(doc: Document, shells: Sequence[str], section: str) -> None:
    if section not in doc.model.shell_sections:
        raise ValueError(f"there is no shell section '{section}'. Shell sections: {', '.join(doc.model.shell_sections)}")
    for n in _elements(doc, "shell", shells):
        doc.model.shells[n].section = section


def set_load_case(doc: Document, name: str, self_weight: float) -> None:
    lc = doc.model.load_cases.get(name)
    if lc is not None:
        lc.self_weight = float(self_weight)
    elif name in doc.model.combinations:
        raise ValueError(f"there is already a combination '{name}'")
    else:
        doc.model.add_load_case(name, float(self_weight))


def load_nodes(doc: Document, case: str, mode: str, nodes: Sequence[str] = (), points: Sequence[Sequence[float]] = (),
               **forces) -> None:
    lc, names = _case(doc, case), _nodes(doc, nodes, points)
    if not any(forces.values()):
        raise ValueError("give at least one of FX, FY, FZ, MX, MY, MZ; remove_loads takes loads away")
    if mode == "replace":
        lc.nodal = [x for x in lc.nodal if x.node not in names]
    for n in names:
        doc.model.add_nodal_load(case, n, **{k: float(v) for k, v in forces.items()})


def load_frames(doc: Document, case: str, mode: str, frames: Sequence[str], direction: str, value: float,
                value_end: Optional[float] = None, start: float = 0.0, end: float = 1.0) -> None:
    lc, names = _case(doc, case), _elements(doc, "frame", frames)
    if not 0.0 <= start < end <= 1.0:
        raise ValueError("start and end are parts of the length: 0 <= start < end <= 1")
    if mode == "replace":
        lc.distributed = [x for x in lc.distributed if x.frame not in names]
    for n in names:
        doc.model.add_distributed_load(case, n, direction, float(value), float(start), float(end),
                                       value_end=None if value_end is None else float(value_end))


def load_frames_at_point(doc: Document, case: str, mode: str, frames: Sequence[str], direction: str, value: float, position: float,
                         moment: bool = False) -> None:
    lc, names = _case(doc, case), _elements(doc, "frame", frames)
    if not 0.0 <= position <= 1.0:
        raise ValueError("position is a part of the length, from 0 to 1")
    if mode == "replace":
        lc.point = [x for x in lc.point if x.frame not in names]
    for n in names:
        doc.model.add_point_load(case, n, direction, float(value), float(position), moment=moment)


def load_shells(doc: Document, case: str, mode: str, shells: Sequence[str], direction: str, value: float) -> None:
    lc, names = _case(doc, case), _elements(doc, "shell", shells)
    if mode == "replace":
        lc.shell = [x for x in lc.shell if x.shell not in names]
    for n in names:
        doc.model.add_shell_load(case, n, direction, float(value))


def remove_loads(doc: Document, case: str, nodes: Sequence[str] = (), frames: Sequence[str] = (), shells: Sequence[str] = ()) -> None:
    lc = _case(doc, case)
    n, f, s = (set(_elements(doc, k, names)) for k, names in (("node", nodes), ("frame", frames), ("shell", shells)))
    if not (n or f or s):
        raise ValueError("give nodes, frames or shells")
    lc.nodal = [x for x in lc.nodal if x.node not in n]
    for key in ("distributed", "point", "frame_temperature"):
        setattr(lc, key, [x for x in getattr(lc, key) if x.frame not in f])
    for key in ("shell", "shell_pressure", "shell_temperature"):
        setattr(lc, key, [x for x in getattr(lc, key) if x.shell not in s])


def set_combination(doc: Document, name: str, factors: Sequence[dict], kind: str = "linear", basis: Optional[str] = None) -> None:
    m = doc.model
    if name in m.load_cases:
        raise ValueError(f"there is already a load case '{name}'")
    out: Dict[str, float] = {}
    for x in factors:
        if x["case"] not in (*m.load_cases, *m.spectrum_cases, *m.combinations) or x["case"] == name:
            raise ValueError(f"combination '{name}': there is no other case or combination '{x['case']}'")
        if x["case"] in out:
            raise ValueError(f"combination '{name}': '{x['case']}' is there twice")
        out[x["case"]] = float(x["factor"])
    m.add_combination(name, out, kind, basis)


def delete_elements(doc: Document, nodes: Sequence[str] = (), frames: Sequence[str] = (), shells: Sequence[str] = ()) -> None:
    objs = [(k, n) for k, names in (("node", nodes), ("frame", frames), ("shell", shells)) for n in _elements(doc, k, names)]
    if not objs:
        raise ValueError("give nodes, frames or shells")
    doc.delete(objs)


def delete_definitions(doc: Document, kind: str, names: Sequence[str]) -> None:
    m = doc.model
    table = {"material": m.materials, "frame section": m.sections, "shell section": m.shell_sections, "load case": m.load_cases,
             "combination": m.combinations}[kind]
    for n in names:
        if n not in table:
            raise ValueError(f"there is no {kind} '{n}'")
        users: list = {"material": lambda: doc.material_users(n),
                       "frame section": lambda: [f.name for f in m.frames.values() if f.section == n] + doc.varying_users(n),
                       "shell section": lambda: [s.name for s in m.shells.values() if s.section == n],
                       "load case": lambda: doc.case_users(n) + [c.name for c in m.load_cases.values() if c.initial_case == n],
                       "combination": lambda: doc.case_users(n)}[kind]()
        if users:
            raise ValueError(f"the {kind} '{n}' is used by {', '.join(users[:10])}" + (" and others" if len(users) > 10 else ""))
        del table[n]
        if kind == "frame section":
            doc.section_shapes.pop(n, None)


# --- description of the operations ---------------------------------------------------------------
_TEXT = {"type": "string", "minLength": 1}
_NUM = {"type": "number"}


def _list(items: dict, text: str = "", low: int = 1, high: Optional[int] = None) -> dict:
    return {"type": "array", "items": items, "minItems": low, **({"maxItems": high} if high else {}),
            **({"description": text} if text else {})}


def _choice(values: Sequence[str], text: str = "") -> dict:
    return {"type": "string", "enum": list(values), **({"description": text} if text else {})}


_XYZ = _list(_NUM, "X, Y, Z", 3, 3)
_NODES = _list(_TEXT, "Names, or '@tag'", 0)
_FRAMES = _list(_TEXT, "Names, or '@tag'", 0)
_SHELLS = _list(_TEXT, "Names, or '@tag'", 0)
_POINTS = _list(_XYZ, "Nodes by their coordinates", 0)
_NEW_TAG = {**_TEXT, "description": "Name for the new elements and their nodes; later operations use it as '@tag'"}
_CASE = {**_TEXT, "description": "Load case"}
_MODE = _choice(("add", "replace"), "add to the loads of this type that are there, or replace them")
_RELEASE = _list(_choice(FORCES), "Released forces at this end; an empty list removes the releases", 0)
_FRAME_DIR = _choice(("Gravity", "X", "Y", "Z", "1", "2", "3"), "Gravity (down), a global axis or a local axis")


@dataclass(frozen=True)
class Operation:
    run: Callable[..., None]
    description: str
    properties: Dict[str, dict]
    required: Tuple[str, ...] = ()

    def schema(self) -> dict:
        return {"type": "object", "description": self.description,
                "properties": {"op": _choice([self.run.__name__]), **self.properties},
                "required": ["op", *self.required], "additionalProperties": False}


OPERATIONS: Dict[str, Operation] = {o.run.__name__: o for o in (
    Operation(set_material, "New material (needs E), or new values of a material that is there",
              {"name": _TEXT, "E": _NUM, "nu": _NUM, "weight": {**_NUM, "description": "Unit weight, force / volume"},
               "mass": {**_NUM, "description": "Mass per volume (kN, m: t/m3) for the periods and the earthquake, if it is not weight / g"},
               **{k: _NUM for k in ("fy", "fu", "fc", "fyr", "fyw", "alpha")},
               **{k: _TEXT for k in ("grade", "concrete_class", "rebar_grade", "tie_grade")}}, ("name",)),
    Operation(set_section, "New frame section, or new data of one that is there (all its frames change). Either shape and dimensions, "
              "or library (a rolled section such as 'IPE 300' or 'HE200B')",
              {"name": _TEXT, "material": _TEXT, "shape": _choice(SECTION_SHAPES),
               "dimensions": {"type": "object", "description": "; ".join(f"{s}: {', '.join(d)}" for s, d in _DIMS.items()),
                              "properties": {k: _NUM for k in dict.fromkeys([*(k for d in _DIMS.values() for k in d), "root_radius"])},
                              "additionalProperties": False},
               "library": _TEXT, "standard": _TEXT}, ("name", "material")),
    Operation(set_shell_section, "New shell section, or new data of one that is there",
              {"name": _TEXT, "material": _TEXT, "thickness": _NUM, "shell_type": _choice(SHELL_TYPES)}, ("name", "material", "thickness")),
    Operation(add_frames, "Straight frames between two points. Nodes are made or reused; frames connect at common nodes and where a node "
              "lies on them, not where they only cross",
              {"section": _TEXT, "lines": _list(_list(_NUM, "X1, Y1, Z1, X2, Y2, Z2", 6, 6), high=MAX_ELEMENTS), "tag": _NEW_TAG},
              ("section", "lines")),
    Operation(add_shells, "Shells with four corners, each divided into n1 x n2",
              {"section": _TEXT, "corners": _list(_list(_NUM, "X, Y, Z of the four corners in order", 12, 12), high=MAX_ELEMENTS),
               "n1": {"type": "integer"}, "n2": {"type": "integer"}, "tag": _NEW_TAG}, ("section", "corners")),
    Operation(copy_elements, "Copies of frames and shells with their loads and supports, each one step further",
              {"frames": _FRAMES, "shells": _SHELLS, "step": _XYZ, "copies": {"type": "integer"}, "tag": _NEW_TAG}, ("step", "copies")),
    Operation(move_nodes, "Move nodes by a step", {"nodes": _NODES, "points": _POINTS, "step": _XYZ}, ("step",)),
    Operation(set_supports, "Supports of nodes; an empty list makes them free",
              {"nodes": _NODES, "points": _POINTS, "restrained": _list(_choice(DOF_NAMES), "", 0)}, ("restrained",)),
    Operation(assign_frames, "Section, local axis angle (degrees) or end releases of frames",
              {"frames": _FRAMES, "section": _TEXT, "angle": _NUM, "release_i": _RELEASE, "release_j": _RELEASE}, ("frames",)),
    Operation(assign_shells, "Section of shells", {"shells": _SHELLS, "section": _TEXT}, ("shells", "section")),
    Operation(set_load_case, "New linear load case, or the self weight factor of one that is there (1: with self weight, 0: without)",
              {"name": _TEXT, "self_weight": _NUM}, ("name", "self_weight")),
    Operation(load_nodes, "Forces and moments on nodes, global axes, Z up",
              {"case": _CASE, "mode": _MODE, "nodes": _NODES, "points": _POINTS, **{k: _NUM for k in ("FX", "FY", "FZ", "MX", "MY", "MZ")}},
              ("case", "mode")),
    Operation(load_frames, "Distributed load on frames, force / length, uniform or from value at start to value_end at end",
              {"case": _CASE, "mode": _MODE, "frames": _FRAMES, "direction": _FRAME_DIR, "value": _NUM, "value_end": _NUM,
               "start": {**_NUM, "description": "Part of the length, default 0"}, "end": {**_NUM, "description": "Default 1"}},
              ("case", "mode", "frames", "direction", "value")),
    Operation(load_frames_at_point, "Point load or moment on frames",
              {"case": _CASE, "mode": _MODE, "frames": _FRAMES, "direction": _FRAME_DIR, "value": _NUM,
               "position": {**_NUM, "description": "Part of the length, 0 to 1"}, "moment": {"type": "boolean"}},
              ("case", "mode", "frames", "direction", "value", "position")),
    Operation(load_shells, "Uniform load on shells, force / area",
              {"case": _CASE, "mode": _MODE, "shells": _SHELLS, "direction": _FRAME_DIR, "value": _NUM},
              ("case", "mode", "shells", "direction", "value")),
    Operation(remove_loads, "Remove all loads of a case from these elements (not settlements)",
              {"case": _CASE, "nodes": _NODES, "frames": _FRAMES, "shells": _SHELLS}, ("case",)),
    Operation(set_combination, "New combination, or new content of one that is there. basis: the code whose checks use it",
              {"name": _TEXT, "kind": _choice(("linear", "envelope")), "basis": _choice(DESIGN_BASES),
               "factors": _list({"type": "object", "properties": {"case": _TEXT, "factor": _NUM}, "required": ["case", "factor"],
                                 "additionalProperties": False})}, ("name", "factors")),
    Operation(delete_elements, "Delete elements with their loads", {"nodes": _NODES, "frames": _FRAMES, "shells": _SHELLS}),
    Operation(delete_definitions, "Delete definitions that nothing uses",
              {"kind": _choice(("material", "frame section", "shell section", "load case", "combination")), "names": _list(_TEXT)},
              ("kind", "names")),
)}


# --- proposals -----------------------------------------------------------------------------------
@dataclass
class Proposal:
    number: int
    title: str
    run: str                        # NO_RUN, ANALYSIS, DESIGN
    before: dict                    # state of the document that the proposal starts from
    after: dict                     # state with the changes
    changes: List[Change]
    problems: List[Message]         # of the changed model
    new_problems: List[Message]     # those that the model does not have now
    preview: Dict[str, Dict[str, List[np.ndarray]]] = field(default_factory=dict)   # Add, Change, Delete -> kind -> coordinates
    status: str = WAITING

    def status_now(self, doc: Document) -> str:
        """A waiting proposal is out of date while the model differs from the one it was made for. Grid lines do not matter."""
        if self.status != WAITING:
            return self.status
        now = doc._state()
        return WAITING if all(now[k] == v for k, v in self.before.items() if k != "grid") else OUTDATED


def _try(doc: Document, operations: Sequence[dict]) -> Document:
    trial = Document()
    trial._restore(doc._state())
    lines = 0
    for k, x in enumerate(operations, 1):
        name = x.get("op") if isinstance(x, dict) else None
        if name not in OPERATIONS:
            raise ValueError(f"Operation {k}: there is no operation {name!r}. Operations: {', '.join(OPERATIONS)}")
        op = OPERATIONS[name]
        check(x, op.schema(), f"Operation {k} ({name})")
        lines += len(x.get("lines", ()))
        if lines > MAX_ELEMENTS:
            raise ValueError(f"More than {MAX_ELEMENTS} lines in one proposal: divide it")
        try:
            op.run(trial, **{key: v for key, v in x.items() if key != "op"})
        except (ValueError, KeyError) as exc:
            raise ValueError(f"Operation {k} ({name}): {exc.args[0] if exc.args else exc}") from exc
    for g in [g for g in trial.model.groups if g.startswith(TAG) and g not in doc.model.groups]:
        del trial.model.groups[g]
    return trial


def _preview(doc: Document, trial: Document, changes: Sequence[Change]) -> Dict[str, Dict[str, List[np.ndarray]]]:
    out: Dict[str, Dict[str, List[np.ndarray]]] = {}
    seen = set()
    new = {(c.kind, n) for c in changes if c.action == "Add" and c.what.lower() == c.kind for n in c.names}
    for c in changes:
        for n in c.names if c.kind in ("node", "frame", "shell") else ():
            # a load that is added or deleted is a change of its element
            action = c.action if c.what.lower() == c.kind else "Add" if (c.kind, n) in new else "Change"
            m = (doc if action == "Delete" else trial).model
            if (action, c.kind, n) in seen or n not in getattr(m, c.kind + "s"):
                continue
            seen.add((action, c.kind, n))
            x = getattr(m, c.kind + "s")[n]
            nodes = [n] if c.kind == "node" else [x.node_i, x.node_j] if c.kind == "frame" else list(x.nodes)
            out.setdefault(action, {}).setdefault(c.kind, []).append(np.array([m.nodes[i].xyz for i in nodes]))
    return out


def propose(doc: Document, title: str, operations: Sequence[dict] = (), run: str = NO_RUN) -> Proposal:
    """Try the operations on a copy of the model and keep the result in ``doc.proposal``. The model does not change."""
    if len(operations) > MAX_OPERATIONS:
        raise ValueError(f"At most {MAX_OPERATIONS} operations in one proposal, got {len(operations)}")
    before = doc._state()
    trial = _try(doc, operations)
    after = trial._state()
    changes = compare(before["model"], after["model"])
    if not changes and run == NO_RUN:
        raise ValueError("The operations change nothing in the model")
    old = {(x.kind, x.text) for x in find_problems(doc)}
    problems = find_problems(trial)
    last: Optional[Proposal] = doc.proposal
    if last is not None and last.status == WAITING:
        last.status = REPLACED
    doc.proposal = Proposal(1 if last is None else last.number + 1, " ".join(title.split())[:200], run, before, after, changes, problems,
                            [x for x in problems if (x.kind, x.text) not in old], _preview(doc, trial, changes))
    doc.notify("proposal")
    return doc.proposal


def apply(doc: Document, p: Proposal) -> None:
    """Make the changes, as one step of Undo. Only for the interface, after the user pressed Apply (which also allows the results
    to be deleted). ValueError if the proposal can no longer be applied."""
    if p is not doc.proposal or p.status_now(doc) != WAITING:
        raise ValueError(f"The proposal cannot be applied: it is {p.status_now(doc) if p is doc.proposal else REPLACED}")
    if p.changes:
        doc.unlock()
        with doc.edit(p.title):
            doc._restore({**p.after, "grid": doc.grid.to_dict()})
    p.status = APPLIED
    doc.notify("proposal")


def discard(doc: Document, p: Proposal) -> None:
    if p.status == WAITING:
        p.status = DISCARDED
        doc.notify("proposal")


# --- tools ----------------------------------------------------------------------------------------
def propose_changes(doc: Document, title: str, operations: Sequence[dict] = (), run: str = NO_RUN) -> dict:
    p = propose(doc, title, operations, run)
    out = {**proposal_status(doc), "changes": [c.to_dict() for c in p.changes[:MAX_CHANGES]],
           "new_problems": [f"{x.kind}: {x.text}" for x in p.new_problems[:MAX_CHANGES]],
           "problems_in_all": len(p.problems)}
    if len(p.changes) > MAX_CHANGES or len(p.new_problems) > MAX_CHANGES:
        out["left_out"] = "Some changes or problems are not in this answer; the user sees all of them."
    return out


def proposal_status(doc: Document) -> dict:
    p: Optional[Proposal] = doc.proposal
    if p is None:
        return {"proposal": None, "note": "Nothing has been proposed for this model since it was opened."}
    status = p.status_now(doc)
    note = {WAITING: f"The model has NOT changed. The user must press Apply or Discard in {APP_NAME}; you cannot do it. Tell the user, and "
                     "ask for the status before you go on.",
            APPLIED: "The user applied it. The user may have changed or undone it since: read the model for its present state.",
            DISCARDED: "The model has not changed. Ask the user what should be different.",
            OUTDATED: "The user changed the model after the proposal, so it cannot be applied. Read the model and propose again."}[status]
    return {"proposal": p.number, "title": p.title, "status": status, "run_after_apply": p.run,
            "analysis_has_results_now": doc.analysis is not None, "design_check_has_results_now": doc.design is not None, "note": note}


PROPERTIES = {
    "title": {**_TEXT, "description": "What the changes do, in one short line for the user"},
    "operations": _list({"type": "object"}, "Carried out in this order. Each one is an object with its name in 'op'", 0),
    "run": _choice((NO_RUN, ANALYSIS, DESIGN), "What to run after the changes, or alone without operations; default none")}


def tool_schema() -> dict:
    """PROPERTIES with the operations written out, for the assistant."""
    ops = {**PROPERTIES["operations"], "items": {"anyOf": [o.schema() for o in OPERATIONS.values()]}, "maxItems": MAX_OPERATIONS}
    return {**PROPERTIES, "operations": ops}
