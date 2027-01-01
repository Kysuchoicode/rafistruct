"""The model edited as tables of text, also pasted from Excel (Edit > Interactive Database Editing; roadmap step 16.4). Qt-free.

``check`` reads a whole table and tries it on a copy of the model. It returns either every fault with its row and column, or the
changes that the table makes; ``apply`` then makes exactly these, as one step of Undo. The open model is never half changed.

- The name in the first column says which object a row is. A name that is new makes an object, one that is missing deletes it, and a
  row in which only the name is new gives the object that name. The load tables have no names: they are the loads, row by row.
- What a table does not show (modifiers, reinforcement, design data, other loads) stays as it is.
- Numbers are shown with 12 digits, and Excel shows fewer. A number that is the old one rounded to what is written (6 digits or
  more) keeps the exact old value, so a table that goes to Excel and back changes nothing by itself.
- The decimal separator is chosen, never guessed: "1,234" is 1.234 in one country and 1234 in another.
"""
from __future__ import annotations

import csv
import io
import math
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy.spatial import cKDTree

from .. import nonprismatic
from ..assistant.changes import Change, compare
from ..design.concrete_grades import CONCRETE_CLASSES, REBAR_GRADES
from ..design.steel_grades import STEEL_GRADES
from ..constraints import check as check_constraint
from ..diaphragm import check as check_floor
from ..model import (DOF_NAMES, FIXED, FREE, PINNED, FrameDistributedLoad, FramePointLoad, Material, Model, NodalLoad, Section)
from . import design_data as DD
from .checks import Message, find_problems
from .document import Document, natsorted
from .editing import change_labels
from .results import FRAME_COMPONENTS
from .transform import _check_shell, move_nodes

DIGITS = 12                 # significant digits shown
KEPT = 6                    # a number with this many digits that agree is the old number
Cells = List[List[str]]


@dataclass(frozen=True)
class Fault:
    row: Optional[int]              # index in the table, None: the table as a whole
    column: Optional[int]
    text: str


@dataclass
class Check:
    faults: List[Fault] = field(default_factory=list)
    changes: List[Change] = field(default_factory=list)
    problems: List[Message] = field(default_factory=list)       # of Check Model, those that the changes bring
    before: Optional[dict] = None
    after: Optional[dict] = None


# --- cells --------------------------------------------------------------------------------------------------------
def number_text(v: Optional[float], decimal: str = ".") -> str:
    return "" if v is None else f"{v:.{DIGITS}g}".replace(".", decimal)


def read_number(text: str, decimal: str = ".") -> float:
    """ValueError for anything that is not clearly one number: also for a separator of thousands."""
    t = text.strip()
    if not re.fullmatch(rf"[+-]?(\d+{re.escape(decimal)}?\d*|{re.escape(decimal)}\d+)([eE][+-]?\d+)?", t, re.ASCII):
        if t and not t.strip("#"):
            raise ValueError(f"'{t}' is a column of Excel that is too narrow; make it wider and copy again")
        why = f"; the decimal separator is '{decimal}', and thousands are written without a separator" if re.search(r"\d[.,\s]\d", t) else ""
        raise ValueError(f"'{t}' is not a number{why}")
    v = float(t.replace(decimal, "."))
    if not math.isfinite(v):
        raise ValueError(f"'{t}' is too large")
    return v


def _same(text: str, old: Optional[float], decimal: str) -> bool:
    """True if the text is the old number, rounded to the digits that are written."""
    if old is None or not text:
        return old is None and not text
    if text == number_text(old, decimal):
        return True
    v = read_number(text, decimal)
    digits = len(re.split("[eE]", text)[0].lstrip("+-").replace(decimal, "").lstrip("0").rstrip("0"))
    return v == old or (digits >= KEPT and v == float(f"{old:.{digits}g}"))


Read = Callable[[str, Model], object]


@dataclass(frozen=True)
class Column:
    title: str
    kind: str = "text"              # "text", "number", "optional" (a number or nothing) or "zero" (nothing is 0)
    unit: str = ""                  # key of _units
    read: Optional[Read] = None     # text -> value, or a check of a number
    choices: Optional[Callable[[Model], Sequence[str]]] = None


def _units(m: Model) -> Dict[str, str]:
    u = DD.load_units(m)
    f, l, t = u["force"], u["length"], u["temperature"]
    return {**u, **DD.unit_labels(m), "area": f"{l}²", "inertia": f"{l}⁴", "volume_mass": f"{f}·s²/{l}⁴", "mass": f"{f}·s²/{l}",
            "expansion": f"1/{t}", "degree": "deg", "line_moment": f"{f} or {f}.{l}"}


def header(doc: Document, table: str) -> List[str]:
    """Titles with units: a table that was copied before the units were changed no longer fits."""
    u = _units(doc.model)
    return [c.title + (f" ({u[c.unit]})" if c.unit else "") for c in TABLES[table].columns]


def _name(text: str, m: Model) -> str:
    if not text:
        raise ValueError("a name is needed")
    return text


def _one_of(what: str, names: Callable[[Model], Iterable[str]]) -> dict:
    """Column whose text must be one of the names."""
    def read(text, m):
        known = list(names(m))
        if text not in known:
            raise ValueError(f"there is no {what} '{text}'" if text else f"a {what} is needed")
        return text
    return {"read": read, "choices": lambda m: list(names(m))}


def _word(*words: str) -> dict:
    """Column with fixed words; capital letters do not matter."""
    def read(text, m):
        found = [w for w in words if w.lower() == text.lower()]
        if not found:
            raise ValueError(f"'{text}' is not one of " + ", ".join(w or "(empty)" for w in words))
        return found[0]
    return {"read": read, "choices": lambda m: words}


def _set_of(names: Sequence[str], words: Dict[str, tuple]) -> dict:
    """Column with some of the names, for example "UX UY", or one word for a usual combination."""
    def read(text, m):
        for w, v in words.items():
            if w.lower() == text.lower():
                return v
        parts = [p.upper() for p in re.split(r"[\s,;]+", text) if p]
        wrong = [p for p in parts if p not in names]
        if wrong:
            raise ValueError(f"'{wrong[0]}' is not one of {', '.join([*(w for w in words if w), *names])}")
        return tuple(n in parts for n in names)
    return {"read": read, "choices": (lambda m: [*words]) if len(words) > 1 else None}


def _set_text(names: Sequence[str], v: Sequence[bool], full: str = "") -> str:
    return full if full and all(v) else " ".join(n for n, on in zip(names, v) if on)


def _limit(ok: Callable[[float], bool], text: str) -> Read:
    def read(v, m):
        if not ok(v):
            raise ValueError(f"it must be {text}, not {v:g}")
        return v
    return read


POSITIVE = _limit(lambda v: v > 0.0, "greater than 0")
NOT_NEGATIVE = _limit(lambda v: v >= 0.0, "0 or more")


# --- tables -------------------------------------------------------------------------------------------------------
@dataclass
class Row:
    index: int                      # in the table as it was given
    values: list


class Say:
    """Collects the faults."""

    def __init__(self):
        self.faults: List[Fault] = []

    def __call__(self, row: Optional[int], column: Optional[int], text: str) -> None:
        self.faults.append(Fault(row, column, text[:1].upper() + text[1:]))


class Table:
    """rows(): values of the model, in the order of the columns. change(): make the model `d` like the rows; what is not possible
    goes to say(row, column, text), or is raised as ValueError."""

    kind = ""                       # what a row is, for the messages
    columns: Tuple[Column, ...] = ()
    named = True

    def rows(self, d: Document) -> List[list]:
        raise NotImplementedError

    def change(self, d: Document, rows: List[Row], old: List[list], say: Say) -> None:
        raise NotImplementedError

    # named objects
    def rename(self, d: Document, names: Dict[str, str]) -> None:
        change_labels(d, self.kind, names)

    def users(self, d: Document) -> Dict[str, str]:
        """Objects that cannot be deleted, with who uses them."""
        return {}

    def sort_out(self, d: Document, rows: List[Row], old: List[list], say: Say) -> Tuple[Dict[str, Row], Dict[str, Row], List[str]]:
        """(new, changed, gone) after giving the new names."""
        now: Dict[str, Row] = {}
        for r in rows:
            n = r.values[0]
            if n in now:
                say(r.index, 0, f"{self.kind} '{n}' is also in row {now[n].index + 1}")
            now.setdefault(n, r)
        was = {v[0]: v for v in old}
        gone, new = [n for n in was if n not in now], [n for n in now if n not in was]
        data = lambda v: repr(v[1:])
        lost, found = Counter(data(was[n]) for n in gone), Counter(data(now[n].values) for n in new)
        moved = {data(v): n for n, v in was.items() if n in now and data(now[n].values) != data(v)}
        owner, names = {data(was[n]): n for n in gone}, {}
        for n in new:
            key = data(now[n].values)
            if lost[key] == 1 == found[key]:
                names[owner[key]] = n
            elif key in moved:
                say(now[n].index, 0, f"this row is {self.kind} '{moved[key]}' with another name, and '{moved[key]}' is now something else. "
                    "To number objects again use Edit > Change Labels, which keeps their loads")
        if names:
            self.rename(d, names)
            given = set(names.values())
            gone, new = [n for n in gone if n not in names], [n for n in new if n not in given]
        used = self.users(d) if gone else {}
        for n in gone:
            if n in used:
                say(None, None, f"{self.kind} '{n}' is missing in the table, but it is used by {used[n]}")
        return ({n: now[n] for n in new}, {n: r for n, r in now.items() if n in was and data(r.values) != data(was[n])}, gone)


def _short(names: Sequence[str]) -> str:
    return ", ".join(names[:5]) + (f" and {len(names) - 5} more" if len(names) > 5 else "")


SUPPORT = _set_of(DOF_NAMES, {"": FREE, "Fixed": FIXED, "Pinned": PINNED})
RELEASE = _set_of(FRAME_COMPONENTS, {"": FREE})


class Nodes(Table):
    kind = "node"
    columns = (Column("Node", read=_name), *(Column(a, "number", "length") for a in "XYZ"), Column("Restraint", **SUPPORT),
               *(Column(f"Spring {n}", "zero", "per_length" if k < 3 else "rotational", NOT_NEGATIVE) for k, n in enumerate(DOF_NAMES)),
               Column("Mass", "zero", "mass", NOT_NEGATIVE))

    def rows(self, d):
        N = d.model.nodes
        return [[n, *N[n].xyz, tuple(N[n].restraint), *N[n].spring, N[n].mass] for n in natsorted(N)]

    def users(self, d):
        m, out = d.model, {}
        for text, table in (("frame", m.frames), ("shell", m.shells), ("link", m.links)):
            for x in table.values():
                for n in x.nodes if text == "shell" else (x.node_i, x.node_j):
                    out.setdefault(n, []).append(f"{text} '{x.name}'")
        return {n: _short(v) for n, v in out.items()}

    def change(self, d, rows, old, say):
        m = d.model
        new, changed, gone = self.sort_out(d, rows, old, say)
        to = {n: r.values[1:4] for n, r in changed.items() if list(m.nodes[n].xyz) != r.values[1:4]}
        for i, j in cKDTree(np.array([r.values[1:4] for r in rows]).reshape(-1, 3)).query_pairs(d.tolerance) if rows else ():
            a, b = sorted((rows[i], rows[j]), key=lambda r: (r.values[0] in new or r.values[0] in to, r.index))
            if b.values[0] in new or b.values[0] in to:
                say(b.index, 1, f"node '{b.values[0]}' would be at the place of node '{a.values[0]}'")
        for n, r in changed.items():
            for lc in m.load_cases.values():
                if any(g.node == n and any(v and not held for v, held in zip(g.values, r.values[4])) for g in lc.ground):
                    say(r.index, 4, f"node '{n}' has a settlement in load case '{lc.name}' in a direction that would become free")
        if say.faults:
            return
        for n, r in changed.items():
            m.nodes[n].restraint, m.nodes[n].spring, m.nodes[n].mass = r.values[4], tuple(r.values[5:11]), r.values[11]
        d.delete({("node", n) for n in gone})
        if to and move_nodes(d, to).merged:
            raise ValueError("two nodes would be at the same place")
        for n, r in new.items():
            m.add_node(n, *r.values[1:4], restraint=r.values[4], spring=r.values[5:11], mass=r.values[11])
        d.auto_split(nodes=list(new))
        for f in {m.diaphragm_of(n) for n in changed} - {None}:
            check_floor(m, m.diaphragms[f])
        for c in dict.fromkeys(c for n in changed for c in m.constraints_of(n)):
            check_constraint(m, m.constraints[c])


def _lengths(m: Model) -> Dict[str, float]:
    return {f.name: math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz) for f in m.frames.values()}


class Frames(Table):
    kind = "frame"
    columns = (Column("Frame", read=_name), Column("Node i", **_one_of("node", lambda m: m.nodes)),
               Column("Node j", **_one_of("node", lambda m: m.nodes)),
               Column("Section", **_one_of("frame section", lambda m: m.frame_sections())), Column("Angle", "zero", "degree"),
               Column("Release i", **RELEASE), Column("Release j", **RELEASE))

    def rows(self, d):
        F = d.model.frames
        return [[n, F[n].node_i, F[n].node_j, F[n].section, F[n].angle, tuple(F[n].release_i), tuple(F[n].release_j)]
                for n in natsorted(F)]

    def change(self, d, rows, old, say):
        m = d.model
        new, changed, gone = self.sort_out(d, rows, old, say)
        ends = {n: r for n, r in changed.items() if [m.frames[n].node_i, m.frames[n].node_j] != r.values[1:3]}
        at: Dict[frozenset, List[Row]] = {}
        for r in rows:
            at.setdefault(frozenset(r.values[1:3]), []).append(r)
        for n, r in {**ends, **new}.items():
            i, j = r.values[1:3]
            same = [x for x in at[frozenset((i, j))] if x is not r]
            if i == j:
                say(r.index, 2, f"frame '{n}' would begin and end at node '{i}'")
                continue
            if same:
                say(r.index, 1, f"frame '{n}' would lie on frame '{same[0].values[0]}': both go from '{i}' to '{j}'")
            L = math.dist(m.nodes[i].xyz, m.nodes[j].xyz)
            if L <= d.tolerance:
                say(r.index, 1, f"frame '{n}' would have no length: nodes '{i}' and '{j}' are at the same place")
            f = m.frames.get(n)
            if f is not None and f.has_offsets and f.offset_i + f.offset_j >= L * (1.0 - 1e-6):
                say(r.index, 1, f"frame '{n}' would be shorter than its end offsets")
            for lc in m.load_cases.values() if f is not None else ():
                if any(x.frame == n and not x.relative and x.end > L + d.tolerance for x in lc.distributed) or \
                        any(x.frame == n and not x.relative and x.position > L + d.tolerance for x in lc.point):
                    say(r.index, 1, f"frame '{n}' would be shorter than the position of a load on it in load case '{lc.name}'")
        if say.faults:
            return
        for n, r in changed.items():
            f = m.frames[n]
            f.node_i, f.node_j, f.section, f.angle, f.release_i, f.release_j = r.values[1:]
        for n, r in new.items():
            m.add_frame(n, *r.values[1:])
        d.delete({("frame", n) for n in gone})
        d.auto_split(frames=[*ends, *new])


class Shells(Table):
    kind = "shell"
    columns = (Column("Shell", read=_name), *(Column(f"Node {k}", **_one_of("node", lambda m: m.nodes)) for k in range(1, 5)),
               Column("Section", **_one_of("shell section", lambda m: m.shell_sections)))

    def rows(self, d):
        return [[n, *d.model.shells[n].nodes, d.model.shells[n].section] for n in natsorted(d.model.shells)]

    def change(self, d, rows, old, say):
        m = d.model
        new, changed, gone = self.sort_out(d, rows, old, say)
        moved = {n: r for n, r in changed.items() if list(m.shells[n].nodes) != r.values[1:5]}
        at: Dict[frozenset, List[Row]] = {}
        for r in rows:
            at.setdefault(frozenset(r.values[1:5]), []).append(r)
        for n, r in {**moved, **new}.items():
            corners = r.values[1:5]
            if len(set(corners)) < 4:
                say(r.index, 1, f"shell '{n}' needs four different nodes")
                continue
            same = [x for x in at[frozenset(corners)] if x is not r]
            if same:
                say(r.index, 1, f"shell '{n}' would lie on shell '{same[0].values[0]}'")
        if say.faults:
            return
        for n, r in changed.items():
            m.shells[n].nodes, m.shells[n].section = tuple(r.values[1:5]), r.values[5]
        for n, r in new.items():
            m.add_shell(n, r.values[1:5], r.values[5])
        for n, r in {**moved, **new}.items():
            try:
                _check_shell(m, m.shells[n])
            except ValueError:
                say(r.index, 1, f"the nodes of shell '{n}' do not go around a quadrilateral without inward corners")
        if say.faults:
            return
        d.delete({("shell", n) for n in gone})
        d.auto_split(nodes={c for n in (*moved, *new) for c in m.shells[n].nodes})


GRADES = (("grade", "steel grade", STEEL_GRADES), ("concrete_class", "concrete class", CONCRETE_CLASSES),
          ("rebar_grade", "reinforcement grade", REBAR_GRADES), ("tie_grade", "reinforcement grade", REBAR_GRADES))


class Materials(Table):
    kind = "material"
    fields = ("name", "E", "nu", "weight", "mass", "alpha", "fy", "fu", "fc", "fyr", "fyw", *(k for k, _, _ in GRADES))
    columns = (Column("Material", read=_name), Column("E", "number", "stress", POSITIVE),
               Column("Poisson ratio", "number", "", _limit(lambda v: 0.0 <= v < 0.5, "at least 0 and below 0.5")),
               Column("Unit weight", "zero", "unit_weight", NOT_NEGATIVE), Column("Mass per volume", "optional", "volume_mass", NOT_NEGATIVE),
               Column("Thermal expansion", "optional", "expansion"),
               *(Column(k, "optional", "stress", POSITIVE) for k in ("fy", "fu", "fc", "fyr", "fyw")),
               *(Column(t, choices=lambda m, table=table: ["", *table]) for t, (_, _, table) in
                 zip(("Steel grade", "Concrete class", "Reinforcement grade", "Stirrup grade"), GRADES)))

    def rows(self, d):
        return [[getattr(x, k) if k not in dict.fromkeys(g for g, _, _ in GRADES) else getattr(x, k) or "" for k in self.fields]
                for x in d.model.materials.values()]

    def rename(self, d, names):
        for old, new in names.items():
            d.rename_material(old, new)

    def users(self, d):
        return {n: "section " + _short(u) for n in d.model.materials if (u := d.material_users(n))}

    def change(self, d, rows, old, say):
        m = d.model
        new, changed, gone = self.sort_out(d, rows, old, say)
        for n, r in {**changed, **new}.items():
            v = dict(zip(self.fields, r.values))
            for k, what, table in GRADES:
                v[k] = v[k] or None
                if v[k] is not None and v[k] not in table and v[k] != getattr(m.materials.get(n), k, None):
                    say(r.index, self.fields.index(k), f"there is no {what} '{v[k]}'")
            if not say.faults:
                m.add_material(replace(m.materials[n], **v) if n in changed else Material(**v))
        if not say.faults:
            for n in gone:
                del m.materials[n]


# shape in the table -> (Section.shape, columns of its dimensions, function)
DIMENSIONS = ("Depth t3", "Width t2", "Flange thickness tf", "Web thickness tw", "Root radius")
_PLATES = {"depth": 0, "flange_width": 1, "flange_thickness": 2, "web_thickness": 3}
_WALLS = {"depth": 0, "width": 1, "flange_thickness": 2, "web_thickness": 3}
SHAPES = {"Rectangle": ("rectangle", {"depth": 0, "width": 1}, Section.rectangle), "Circle": ("circle", {"diameter": 0}, Section.circle),
          "I": ("I", {**_PLATES, "root_radius": 4}, Section.i_shape), "Pipe": ("pipe", {"diameter": 0, "thickness": 3}, Section.pipe),
          "Box": ("box", _WALLS, Section.box), "Channel": ("channel", _PLATES, Section.channel), "Tee": ("tee", _PLATES, Section.tee),
          "Angle": ("angle", _WALLS, Section.angle)}
GENERAL, LIBRARY = "General", "Library"
PROPERTIES = ("A", "I2", "I3", "I23", "J", "As2", "As3")
D0, P0 = 3, 3 + len(DIMENSIONS)         # first columns of the dimensions and of the properties


class Sections(Table):
    kind = "section"
    columns = (Column("Section", read=_name), Column("Material", **_one_of("material", lambda m: m.materials)),
               Column("Shape", **_word(*SHAPES, GENERAL, LIBRARY)),
               *(Column(t, "optional", "length", NOT_NEGATIVE) for t in DIMENSIONS),
               *(Column(p, "optional", "area" if p[0] == "A" else "inertia", None if p == "I23" else NOT_NEGATIVE) for p in PROPERTIES))

    def rows(self, d):
        out = []
        for s in d.model.sections.values():
            info = DD.section_shape_info(s, d.section_shapes.get(s.name))
            shape = next((k for k, v in SHAPES.items() if DD._SHAPE_KEYS[v[0]] == info["shape"]), GENERAL)
            dims: List[Optional[float]] = [None] * len(DIMENSIONS)
            for k, c in SHAPES[shape][1].items() if shape != GENERAL else ():
                dims[c] = info.get(k, 0.0 if k == "root_radius" else None)
            out.append([s.name, s.material, LIBRARY if s.source else shape, *dims, *(getattr(s, p) for p in PROPERTIES)])
        return out

    def rename(self, d, names):
        for old, new in names.items():
            if new in d.model.nonprismatic:
                raise ValueError(f"section '{new}' is already a nonprismatic section")
            d.rename_section(old, new)

    def users(self, d):
        m = d.model
        return {n: _short(u) for n in m.sections if (u := [f"frame '{f.name}'" for f in m.frames.values() if f.section == n]
                                                     + [f"nonprismatic section '{x}'" for x in d.varying_users(n)])}

    def change(self, d, rows, old, say):
        m = d.model
        new, changed, gone = self.sort_out(d, rows, old, say)
        was = {v[0]: v for v in old}
        for n, r in {**changed, **new}.items():
            before, ok = was.get(n), len(say.faults)
            if n in new and n in m.nonprismatic:
                say(r.index, 0, f"there is already a nonprismatic section '{n}'")
            elif before is not None and before[2:] == r.values[2:]:
                m.sections[n] = replace(m.sections[n], material=r.values[1])
            elif LIBRARY in (r.values[2], before and before[2]):
                say(r.index, 2, "a section of the library keeps its published values; choose another one with Define > Frame Sections")
            else:
                s = self._section(r, before, say)
                if len(say.faults) > ok:
                    continue
                kept = m.sections.get(n)
                if kept is not None and s.shape is None and kept.shape is None:
                    s = replace(s, shear_centre=kept.shear_centre)
                m.sections[n] = DD.edited_section(kept, s, True)
                d.section_shapes[n] = {"shape": DD._SHAPE_KEYS.get(s.shape, "general"), **(s.dims or {})}
                for x in d.varying_users(n):
                    try:
                        nonprismatic.check(m.nonprismatic[x], m.sections)
                    except ValueError as exc:
                        say(r.index, 2, _text(exc))
        if not say.faults:
            for n in gone:
                del m.sections[n]
                d.section_shapes.pop(n, None)

    def _section(self, r: Row, before: Optional[list], say: Say) -> Optional[Section]:
        name, material, shape = r.values[:3]
        dims, props = r.values[D0:P0], r.values[P0:]
        needed = SHAPES[shape][1] if shape != GENERAL else {}
        n = len(say.faults)
        for c, v in enumerate(dims):
            if c not in needed.values() and v:
                say(r.index, D0 + c, f"the shape {shape} has no {DIMENSIONS[c].lower()}: leave it empty")
            elif c in needed.values() and not v and c != 4:
                say(r.index, D0 + c, f"the shape {shape} needs the {DIMENSIONS[c].lower()}")
        if shape == GENERAL:
            for c in range(5):
                if not props[c] and PROPERTIES[c] != "I23":
                    say(r.index, P0 + c, f"a general section needs {PROPERTIES[c]}")
        if len(say.faults) > n:
            return None
        try:
            if shape == GENERAL:
                return Section(name, material, **{p: v or 0.0 for p, v in zip(PROPERTIES, props)})
            v = {k: dims[c] or 0.0 for k, c in needed.items()}
            if shape == "I" and (2.0 * v["flange_thickness"] >= v["depth"] or v["web_thickness"] >= v["flange_width"]):
                raise ValueError("the plates are thicker than the section")
            s = SHAPES[shape][2](name, material, **v)
        except ValueError as exc:
            say(r.index, 2, _text(exc))
            return None
        for c, (p, v) in enumerate(zip(PROPERTIES, props)):
            exact = getattr(s, p)
            if v is not None and not math.isclose(v, exact, rel_tol=1e-5) and not (before and before[P0 + c] == v):
                say(r.index, P0 + c, f"{p} follows from the dimensions ({number_text(exact)}): leave it empty, or use the shape {GENERAL}")
        return s


CASE = Column("Load case", **_one_of("load case", lambda m: m.load_cases))
DIRECTION = Column("Direction", **_word("1", "2", "3", "X", "Y", "Z", "Gravity"))
RELATIVE = Column("Distances are", **_word("Relative", "Absolute"))
FRAME = Column("Frame", **_one_of("frame", lambda m: m.frames))


def _direction(text: str) -> str:
    d = text.strip().upper()
    return "Gravity" if d == "GRAVITY" else d


class Loads(Table):
    """One kind of load of every load case."""

    named = False
    attribute = ""                  # of LoadCase

    def values(self, x) -> list:
        raise NotImplementedError

    def load(self, v: list):
        raise NotImplementedError

    def test(self, d: Document, r: Row, say: Say, length: Dict[str, float]) -> None:
        pass

    def rows(self, d):
        return [[lc.name, *self.values(x)] for lc in d.model.load_cases.values() for x in getattr(lc, self.attribute)]

    def change(self, d, rows, old, say):
        m = d.model
        # a load that is there already is kept as it is, also one that would not be accepted now
        kept: Dict[str, list] = {}
        for v, x in zip(old, [x for lc in m.load_cases.values() for x in getattr(lc, self.attribute)]):
            kept.setdefault(repr(v), []).append(x)
        length, made = _lengths(m), {n: [] for n in m.load_cases}
        for r in rows:
            same = kept.get(repr(r.values))
            if not same:
                self.test(d, r, say, length)
            made[r.values[0]].append(same.pop(0) if same else self.load(r.values[1:]))
        for n, loads in made.items():
            setattr(m.load_cases[n], self.attribute, loads)


class NodalLoads(Loads):
    kind, attribute = "nodal load", "nodal"
    columns = (CASE, Column("Node", **_one_of("node", lambda m: m.nodes)),
               *(Column(n, "zero", "force" if n[0] == "F" else "moment") for n in ("FX", "FY", "FZ", "MX", "MY", "MZ")))

    def values(self, x):
        return [x.node, *x.values]

    def load(self, v):
        return NodalLoad(v[0], tuple(v[1:]))


class DistributedLoads(Loads):
    kind, attribute = "distributed load", "distributed"
    columns = (CASE, FRAME, DIRECTION, Column("Value", "number", "per_length"), Column("Value at end", "optional", "per_length"),
               Column("Start", "number", "", NOT_NEGATIVE), Column("End", "number", "", POSITIVE), RELATIVE)

    def values(self, x):
        return [x.frame, _direction(x.direction), x.value, x.value_end, x.start, x.end, "Relative" if x.relative else "Absolute"]

    def load(self, v):
        return FrameDistributedLoad(v[0], v[1], v[2], v[4], v[5], v[6] == "Relative", v[3])

    def test(self, d, r, say, length):
        start, end, relative = r.values[5:8]
        L = 1.0 if relative == "Relative" else length[r.values[1]]
        if start >= end:
            say(r.index, 5, "the start must be before the end")
        elif end > L * (1.0 + 1e-9):
            say(r.index, 6, f"the end is outside the frame: at most {L:g} ({relative.lower()})")


class PointLoads(Loads):
    kind, attribute = "point load", "point"
    columns = (CASE, FRAME, Column("Type", **_word("Force", "Moment")), DIRECTION, Column("Value", "number", "line_moment"),
               Column("Position", "number", "", NOT_NEGATIVE), RELATIVE)

    def values(self, x):
        return [x.frame, "Moment" if x.moment else "Force", _direction(x.direction), x.value, x.position,
                "Relative" if x.relative else "Absolute"]

    def load(self, v):
        return FramePointLoad(v[0], v[2], v[3], v[4], v[5] == "Relative", v[1] == "Moment")

    def test(self, d, r, say, length):
        x, relative = r.values[5:7]
        L = 1.0 if relative == "Relative" else length[r.values[1]]
        if x > L * (1.0 + 1e-9):
            say(r.index, 5, f"the position is outside the frame: at most {L:g} ({relative.lower()})")


TABLES: Dict[str, Table] = {"Nodes": Nodes(), "Frames": Frames(), "Shells": Shells(), "Frame sections": Sections(), "Materials": Materials(),
                            "Nodal loads": NodalLoads(), "Frame distributed loads": DistributedLoads(), "Frame point loads": PointLoads()}


# --- from the model and back --------------------------------------------------------------------------------------
def _cell(c: Column, v, decimal: str) -> str:
    if isinstance(v, tuple):
        if c.read is SUPPORT["read"]:
            return _set_text(DOF_NAMES, v, "Fixed")
        return _set_text(FRAME_COMPONENTS, v)
    if c.kind == "text":
        return str(v)
    return number_text(None if v is None else float(v), decimal)


def cells(doc: Document, table: str, decimal: str = ".") -> Cells:
    """The table as text."""
    t = TABLES[table]
    return [[_cell(c, v, decimal) for c, v in zip(t.columns, row)] for row in t.rows(doc)]


def blank(row: Sequence[str]) -> bool:
    return not any(c.strip() for c in row)


def _text(exc: Exception) -> str:
    return str(exc.args[0] if exc.args else exc)


def _parse(t: Table, m: Model, given: Cells, old: List[list], decimal: str, say: Say) -> List[Row]:
    """Text to values. Numbers that were only rounded get the exact value of the model back."""
    text_columns = [k for k, c in enumerate(t.columns) if c.kind == "text"]
    match: Dict[tuple, List[list]] = {}
    shown = lambda row: (row[0],) if t.named else tuple(row[k] for k in text_columns)
    for v in old:
        match.setdefault(shown([_cell(c, x, decimal) for c, x in zip(t.columns, v)]), []).append(v)
    nameless: Dict[tuple, list] = {}            # to find the row of an object that got a new name
    for v in old if t.named else ():
        nameless.setdefault(_rounded(t, [_cell(c, x, decimal) for c, x in zip(t.columns, v)], decimal), v)
    rows = []
    for i, row in enumerate(given):
        if blank(row):
            continue
        row = [text.strip() or ("0" if c.kind == "zero" else "") for c, text in zip(t.columns, row)]
        values, wrong = [], len(say.faults)
        before = next((v for v in match.get(shown(row), ()) if t.named or _fits(t, row, v, decimal)), None)
        like = nameless.get(_rounded(t, row, decimal)) if t.named and before is None and row[0] else None
        if like is not None and _fits(t, row, like, decimal, 1):
            before = [row[0], *like[1:]]
        for k, (c, text) in enumerate(zip(t.columns, row)):
            try:
                if before is not None and (_same(text, before[k], decimal) if c.kind != "text" else text == _cell(c, before[k], decimal)):
                    values.append(before[k])
                elif c.kind == "text":
                    values.append(c.read(text, m) if c.read else text)
                elif not text and c.kind == "optional":
                    values.append(None)
                elif not text:
                    raise ValueError("a number is needed")
                else:
                    v = read_number(text, decimal)
                    values.append(c.read(v, m) if c.read else v)
            except ValueError as exc:
                say(i, k, f"{c.title}: {_text(exc)}")
        if len(say.faults) == wrong:
            rows.append(Row(i, values))
            if before is not None and not t.named:
                match[shown(row)].remove(before)
    return rows


def _rounded(t: Table, row: Sequence[str], decimal: str) -> tuple:
    """Everything but the name, numbers with KEPT digits."""
    try:
        return tuple(x if c.kind == "text" else f"{read_number(x, decimal):.{KEPT}g}" if x else "" for c, x in zip(t.columns[1:], row[1:]))
    except ValueError:
        return ()


def _fits(t: Table, row: Sequence[str], old: list, decimal: str, first: int = 0) -> bool:
    """True if the numbers of the row are those of the old one, from the column `first` on."""
    try:
        return all(c.kind == "text" or _same(x, v, decimal) for c, x, v in list(zip(t.columns, row, old))[first:])
    except ValueError:
        return False


def check(doc: Document, table: str, given: Cells, decimal: str = ".") -> Check:
    """Try the whole table on a copy of the model. The model does not change. Rows without any text do not count."""
    t, say = TABLES[table], Say()
    width = len(t.columns)
    for i, row in enumerate(given):
        if len(row) != width:
            raise ValueError(f"Row {i + 1} has {len(row)} cells, but the table has {width} columns")
    before = doc._state()
    trial = Document()
    trial._restore(before)
    old = t.rows(trial)
    rows = _parse(t, trial.model, given, old, decimal, say)
    if not say.faults:
        try:
            t.change(trial, rows, old, say)
        except (ValueError, KeyError) as exc:
            text = _text(exc)
            named = set(re.findall(r"'([^']+)'", text)) if t.named and t.kind in text.lower() else set()
            was = {v[0]: v for v in old}
            say(next((r.index for r in rows if r.values[0] in named and r.values != was.get(r.values[0])), None), None, text)
    if say.faults:
        return Check(sorted(say.faults, key=lambda f: (f.row is not None, f.row or 0, f.column or 0)))
    after = trial._state()
    known = {(x.kind, x.text) for x in find_problems(doc)}
    return Check([], compare(before["model"], after["model"]), [x for x in find_problems(trial) if (x.kind, x.text) not in known],
                 before, after)


def apply(doc: Document, table: str, c: Check) -> None:
    """Make the changes of a check without faults, as one step of Undo."""
    if c.after is None:
        raise ValueError("A table with faults cannot be applied")
    if doc._state() != c.before:
        raise ValueError("The model was changed after the table was checked")
    if c.changes:
        with doc.edit(f"Edit table {table}"):
            doc._restore(c.after)


# --- clipboard ---------------------------------------------------------------------------------------------------
def to_clipboard(rows: Iterable[Sequence[str]]) -> str:
    """Text that Excel and other spreadsheets paste as cells."""
    out = io.StringIO()
    csv.writer(out, delimiter="\t", lineterminator="\n").writerows(rows)
    return out.getvalue()


def from_clipboard(text: str) -> Cells:
    """Cells that were copied in a spreadsheet, all rows equally long."""
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text.replace("\r\n", "\n").replace("\r", "\n"), newline=""), delimiter="\t")]
    while rows and blank(rows[-1]):
        rows.pop()
    width = max(map(len, rows), default=0)
    return [r + [""] * (width - len(r)) for r in rows]


def whole_table(doc: Document, table: str, text: str) -> Cells:
    """The rows of a table copied together with its header, the columns in any order."""
    rows, titles = from_clipboard(text), header(doc, table)
    if not rows:
        raise ValueError("The clipboard has no table")
    head = rows[0]
    missing = [t for t in titles if t not in head]
    if missing:
        raise ValueError(f"The first row must have the column names of the table '{table}', with the units of the model. "
                         f"Missing: {', '.join(missing)}")
    for k, h in enumerate(head):
        if h in titles and head.index(h) != k:
            raise ValueError(f"The column '{h}' is there twice")
        if h not in titles and any(r[k] for r in rows):
            raise ValueError(f"The table '{table}' has no column '{h}'" if h else f"Column {k + 1} has no name in the first row")
    order = [head.index(t) for t in titles]
    return [[r[k] for k in order] for r in rows[1:] if not blank(r)]


def paste(doc: Document, table: str, given: Cells, text: str, row: int, column: int) -> Cells:
    """The table after pasting cells at a place; rows are added below when they are needed. A header in the first row that stands
    over its own columns is left out."""
    new, width = from_clipboard(text), len(TABLES[table].columns)
    if not new:
        return given
    titles = header(doc, table)
    n = len(new[0])
    if new[0] == titles[column:column + n]:
        new = new[1:]
    if column + n > width:
        raise ValueError(f"The clipboard has {n} columns, but only {width - column} fit from the chosen cell on")
    out = [list(r) for r in given]
    while len(out) < row + len(new):
        out.append([""] * width)
    for i, r in enumerate(new):
        out[row + i][column:column + n] = r
    return out
