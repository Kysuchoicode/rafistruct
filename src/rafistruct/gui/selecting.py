"""What to select and what to show (Select menu, View > Show Selection Only; roadmap step 13.8). Qt-free."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import astuple, dataclass
from fnmatch import fnmatchcase
from itertools import combinations
from typing import Dict, Iterable, List, Optional, Set, Tuple

import numpy as np

from ..model import Model

Obj = Tuple[str, str]
Key = Tuple[str, object]
KINDS = {"node": "nodes", "frame": "frames", "shell": "shells", "link": "links"}


def all_objects(m: Model) -> Set[Obj]:
    return {(kind, n) for kind, table in KINDS.items() for n in getattr(m, table)}


def _corners(m: Model, o: Obj) -> Tuple[str, ...]:
    kind, name = o
    if kind == "node":
        return (name,)
    if kind == "shell":
        return tuple(m.shells[name].nodes)
    x = getattr(m, KINDS[kind])[name]
    return tuple(n for n in (x.node_i, x.node_j) if n is not None)


def _tol(m: Model) -> float:
    if not m.nodes:
        return 1e-6
    X = np.array([n.xyz for n in m.nodes.values()])
    return 1e-6 * max(1.0, float(np.linalg.norm(np.ptp(X, axis=0))))


def levels(m: Model) -> List[float]:
    """Elevations of the nodes, lowest first."""
    out: List[float] = []
    tol = _tol(m)
    for z in sorted(n.z for n in m.nodes.values()):
        if not out or z - out[-1] > tol:
            out.append(z)
    return out


def choices(m: Model, unit: str = "") -> List[Tuple[str, Key]]:
    """Everything the Select dialog offers: (text, key for `find`)."""
    out: List[Tuple[str, Key]] = [(f"Frames with section {s}", ("frame_section", s)) for s in m.frame_sections()]
    out += [(f"Shells with section {s}", ("shell_section", s)) for s in m.shell_sections]
    out += [(f"Frames and shells of material {s}", ("material", s)) for s in m.materials]
    out += [(f"Links with property {s}", ("link_property", s)) for s in m.link_properties]
    out += [("All frames", ("all", "frame")), ("All shells", ("all", "shell")), ("All nodes", ("all", "node")),
            ("All links", ("all", "link")), ("Nodes with restraints", ("supports", "")),
            ("Vertical frames (columns)", ("vertical", "")), ("Horizontal frames (beams)", ("horizontal", "")),
            ("Inclined frames (braces)", ("inclined", "")), ("Horizontal shells (slabs)", ("slabs", "")),
            ("Vertical shells (walls)", ("walls", ""))]
    out += [(f"Everything at elevation Z = {z:.6g} {unit}".rstrip(), ("level", z)) for z in levels(m)]
    out += [(f"Group {g}", ("group", g)) for g in m.groups]
    return out


def find(m: Model, keys: Iterable[Key]) -> Set[Obj]:
    """Objects that fit at least one of the keys of `choices`."""
    out: Set[Obj] = set()
    tol = _tol(m)
    height = {}
    for o in all_objects(m):
        z = [m.nodes[n].z for n in _corners(m, o)]
        height[o] = (min(z), max(z))
    for key, v in keys:
        if key == "frame_section":
            out |= {("frame", n) for n, f in m.frames.items() if f.section == v}
        elif key == "shell_section":
            out |= {("shell", n) for n, s in m.shells.items() if s.section == v}
        elif key == "material":
            out |= {("frame", n) for n, f in m.frames.items() if m.section_material(f.section) == v}
            out |= {("shell", n) for n, s in m.shells.items() if m.shell_sections[s.section].material == v}
        elif key == "link_property":
            out |= {("link", n) for n, k in m.links.items() if k.prop == v}
        elif key == "all":
            out |= {(v, n) for n in getattr(m, KINDS[v])}
        elif key == "supports":
            out |= {("node", n) for n, nd in m.nodes.items() if any(nd.restraint)}
        elif key in ("vertical", "horizontal", "inclined"):
            for n, f in m.frames.items():
                d = np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz)
                L = float(np.linalg.norm(d))
                how = "vertical" if abs(d[2]) > 0.999 * L else "horizontal" if abs(d[2]) < 1e-6 * L else "inclined"
                if how == key:
                    out.add(("frame", n))
        elif key == "slabs":
            out |= {o for o, (lo, hi) in height.items() if o[0] == "shell" and hi - lo <= tol}
        elif key == "walls":
            for n, s in m.shells.items():
                X = np.array([m.nodes[x].xyz for x in s.nodes])
                c = np.cross(X[2] - X[0], X[3] - X[1])
                if abs(c[2]) < 1e-6 * float(np.linalg.norm(c)):
                    out.add(("shell", n))
        elif key == "level":
            out |= {o for o, (lo, hi) in height.items() if lo >= v - tol and hi <= v + tol}
        elif key == "group":
            out |= set(m.groups[v].members())
        else:
            raise KeyError(f"Unknown selection '{key}'")
    return out


def by_name(m: Model, kind: str, text: str) -> Tuple[Set[Obj], List[str]]:
    """Objects of one kind whose names were typed, and what was typed but does not exist.

    Names are separated by commas, semicolons or spaces. ``15-20`` or ``B3-B8`` is a range of numbers, ``B*`` and
    ``?`` are wildcards. A number alone also finds the only name that ends with it: 5 finds F5. A name that exists always comes
    first, so names with spaces, ``-`` or ``*`` can be typed too."""
    names = getattr(m, KINDS[kind])
    by_number: Dict[Tuple[str, int], List[str]] = {}        # (text before the number, number) -> names
    any_text: Dict[int, List[str]] = {}
    for n in names:
        x = re.fullmatch(r"(.*?)(\d+)", n)
        if x:
            by_number.setdefault((x[1], int(x[2])), []).append(n)
            if not re.search(r"\d", x[1]):         # not the parts F7-1, F7-2 of a divided frame
                any_text.setdefault(int(x[2]), []).append(n)
    found: Set[str] = set()
    missing: List[str] = []

    def number(before: str, k: int) -> None:
        hits = by_number.get((before, k)) or ([] if before else any_text.get(k, []))
        if len(hits) == 1:
            found.add(hits[0])
        else:
            missing.append(f"{before}{k}" + (f" ({' or '.join(hits[:3])}?)" if hits else ""))

    words: List[str] = []
    for part in re.split(r"[,;]", text):
        part = part.strip()
        if part in names:
            found.add(part)
        else:
            words += re.sub(r"(?<=\d)\s*-\s*(?=\S*\d)", "-", part).split()
    for w in words:
        r = re.fullmatch(r"(.*?)(\d+)-(.*?)(\d+)", w)
        if w in names:
            found.add(w)
        elif "*" in w or "?" in w:
            hits = {n for n in names if fnmatchcase(n, w)}
            found |= hits
            missing += [] if hits else [w]
        elif w.isdecimal():
            number("", int(w))
        elif r and r[3] in ("", r[1]):
            lo, hi = sorted((int(r[2]), int(r[4])))
            top = max((k for b, k in by_number if b == r[1] or not r[1]), default=0)
            if lo > top:
                missing.append(w)
            for k in range(lo, min(hi, top) + 1):
                number(r[1], k)
            if lo <= top < hi:
                missing.append(f"{r[1]}{top + 1}-{hi}" if hi > top + 1 else f"{r[1]}{hi}")
        else:
            missing.append(w)
    return {(kind, n) for n in found}, missing


# --- part of the model -------------------------------------------------------------------------------------------
def hidden_by_only(m: Model, sel: Set[Obj]) -> Set[Obj]:
    """What to hide to see only the selection: its nodes stay visible."""
    keep = set(sel) | {("node", n) for o in sel for n in _corners(m, o)}
    return all_objects(m) - keep


def hidden_by_removal(m: Model, hidden: Set[Obj], sel: Set[Obj]) -> Set[Obj]:
    """What is hidden after the selection is removed from a view: also the nodes whose elements are then all
    hidden."""
    out = set(hidden) | set(sel)
    shown, attached = set(), set()
    for o in all_objects(m):
        if o[0] != "node":
            c = {("node", n) for n in _corners(m, o)}
            attached |= c
            if o not in out:
                shown |= c
    selected_nodes = {o for o in sel if o[0] == "node"}
    return (out - shown) | (attached - shown) | selected_nodes


# --- duplicates (roadmap step 16.1) --------------------------------------------------------------------------------
@dataclass(frozen=True)
class Duplicate:
    """Objects of one kind on the same place. The first of the names is the one that a merge proposes to keep."""

    kind: str
    names: Tuple[str, ...]
    differences: Tuple[str, ...] = ()       # what is not the same on all of them; empty: they are equal


def _places(m: Model, tol: float) -> Dict[str, List[str]]:
    """First node of a place -> the nodes there. Two nodes that belong to one element (a link of no length) stay apart."""
    together = {frozenset(p) for lk in m.links.values() for p in combinations(_corners(m, ("link", lk.name)), 2)}
    together |= {frozenset(p) for f in m.frames.values() for p in [(f.node_i, f.node_j)]}
    together |= {frozenset(p) for s in m.shells.values() for p in combinations(s.nodes, 2)}
    at = {n: [n] for n in m.nodes}
    first = {n: n for n in m.nodes}
    for a, b in m.nodes_at_one_place(tol):
        a, b = first[a], first[b]
        if a != b and not any(frozenset((x, y)) in together for x in at[a] for y in at[b]):
            for n in at[b]:
                first[n] = a
            at[a] += at.pop(b)
    return at


def _loads(m: Model, kind: str, name: str) -> Dict[str, List[str]]:
    """Load case -> the loads on an object, as texts that can be compared."""
    lists = {"node": ("nodal", "ground"), "frame": ("distributed", "point", "frame_temperature"),
             "shell": ("shell", "shell_pressure", "shell_temperature"), "link": ()}[kind]
    out = {}
    for lc in m.load_cases.values():
        found = sorted(repr((what, astuple(x)[1:])) for what in lists for x in getattr(lc, what) if getattr(x, kind) == name)
        if found:
            out[lc.name] = found
    return out


def _data(m: Model, kind: str, name: str) -> Dict[str, object]:
    """What is assigned to an element, by the words the user knows."""
    x = getattr(m, KINDS[kind])[name]
    if kind == "frame":
        return {"section": x.section, "local axis angle": x.angle, "end releases": (x.release_i, x.release_j),
                "property modifiers": x.modifiers, "tension/compression limits": (x.limit_compression, x.limit_tension),
                "end offsets": (x.offset_i, x.offset_j, x.rigid_zone), "connection to a wall": (x.wall_i, x.wall_j),
                "line springs": sorted((s.direction, s.stiffness) for s in m.line_springs if s.frame == name),
                "design data": m.frame_design.get(name)}
    if kind == "shell":
        return {"section": x.section, "local axis angle": x.angle, "property modifiers": x.modifiers,
                "area springs": sorted((s.direction, s.stiffness) for s in m.area_springs if s.shell == name)}
    return {"local axis angle": x.angle}


def _element_differences(m: Model, kind: str, names: List[str], ends: Dict[str, tuple]) -> List[str]:
    data = [_data(m, kind, n) for n in names]
    out = []
    for k, v in data[0].items():
        if any(d[k] != v for d in data[1:]):
            out.append(f"{k} {' / '.join(d[k] for d in data)}" if k == "section" else k)
    if any(ends[n] != ends[names[0]] for n in names[1:]):
        out.append("order of the nodes (local axes)")
    loads = [_loads(m, kind, n) for n in names]
    for c in m.load_cases:
        if any(x.get(c) != loads[0].get(c) for x in loads[1:]):
            out.append(f"loads in case {c}")
    return out


def _node_differences(m: Model, names: List[str]) -> List[str]:
    """Merged nodes keep the data of all of them, which adds up: what the user should know before."""
    nodes = [m.nodes[n] for n in names]
    out = ["restraints: all of them are kept"] if any(n.restraint != nodes[0].restraint for n in nodes) else []
    for what, has in (("springs", [any(n.spring) or n.spring_coupled is not None for n in nodes]), ("masses", [bool(n.mass) for n in nodes])):
        if sum(has) > 1:
            out.append(f"{what} are added")
    loads = [_loads(m, "node", n) for n in names]
    out += [f"loads in case {c} are added" for c in m.load_cases if sum(c in x for x in loads) > 1]
    if len({m.diaphragm_of(n) for n in names}) > 1:
        out.append("rigid floor")
    if len({tuple(m.constraints_of(n)) for n in names}) > 1:
        out.append("joint constraints")
    return out


def duplicates(m: Model, tol: float, only: Optional[Set[Obj]] = None) -> List[Duplicate]:
    """Nodes at one place and elements that lie on one another, also when their nodes are not the same but at one place.
    Links are duplicates only with the same property, because different links side by side are common. only: the groups with
    at least one of these objects."""
    out = []
    place = {}
    use = Counter(n for kind in ("frame", "shell", "link") for name in getattr(m, KINDS[kind]) for n in _corners(m, (kind, name)))
    for first, names in _places(m, tol).items():
        place.update({n: first for n in names})
        if len(names) > 1:
            names = sorted(names, key=lambda n: (-any(m.nodes[n].restraint), -use[n]))      # as editing.merge_nodes prefers
            out.append(Duplicate("node", tuple(names), tuple(_node_differences(m, names))))
    for kind in ("frame", "shell", "link"):
        ends = {n: tuple(place[x] for x in _corners(m, (kind, n))) for n in getattr(m, KINDS[kind])}
        there: Dict[object, List[str]] = {}
        for n, e in ends.items():
            there.setdefault((frozenset(e), m.links[n].prop if kind == "link" else None), []).append(n)
        for names in there.values():
            if len(names) > 1:
                names = sorted(names, key=lambda n: -sum(map(len, _loads(m, kind, n).values())))     # stable
                out.append(Duplicate(kind, tuple(names), tuple(_element_differences(m, kind, names, ends))))
    return out if only is None else [d for d in out if any((d.kind, n) in only for n in d.names)]


def extra_objects(found: Iterable[Duplicate]) -> Set[Obj]:
    """All duplicates but the first of each place."""
    return {(d.kind, n) for d in found for n in d.names[1:]}
