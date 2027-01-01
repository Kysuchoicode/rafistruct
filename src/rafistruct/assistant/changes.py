"""What differs between two states of a model, as rows for the table that the user approves (no Qt here).

The rows come from the two models themselves, never from what the assistant says it does. Every part of ``Model.to_dict`` is
compared: a part without a text of its own is still listed as changed.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple

from ..gui.document import natsorted
from ..model import DOF_NAMES

ADD, CHANGE, DELETE = "Add", "Change", "Delete"
FORCES = ("P", "V2", "V3", "T", "M2", "M3")
LOADS = {"nodal": ("Load on node", "node"), "distributed": ("Distributed load on frame", "frame"),
         "point": ("Point load on frame", "frame"), "shell": ("Load on shell", "shell"),
         "shell_pressure": ("Pressure on shell", "shell"), "frame_temperature": ("Temperature of frame", "frame"),
         "shell_temperature": ("Temperature of shell", "shell"), "ground": ("Settlement of node", "node")}
TABLES = {"materials": "Material", "sections": "Frame section", "nonprismatic": "Nonprismatic section", "nodes": "Node",
          "frames": "Frame", "shell_sections": "Shell section", "shells": "Shell", "load_cases": "Load case",
          "combinations": "Combination", "link_properties": "Link property", "links": "Link", "groups": "Group",
          "diaphragms": "Rigid floor", "constraints": "Joint constraint", "spectra": "Spectrum", "spectrum_cases": "Response spectrum case"}
OBJECTS = {"nodes": "node", "frames": "frame", "shells": "shell", "links": "link"}
SHOWN = 12      # names written out in one row


@dataclass(frozen=True)
class Change:
    action: str                     # ADD, CHANGE, DELETE
    what: str                       # "Frame", "Load case", ...
    names: Tuple[str, ...]
    text: str                       # values, or "before -> after"
    kind: str = ""                  # "node", "frame", "shell", "link" for what can be shown in the view

    def names_text(self) -> str:
        n = len(self.names)
        return ", ".join(self.names[:SHOWN]) + (f" and {n - SHOWN} more" if n > SHOWN else "")

    def to_dict(self) -> dict:
        return {"action": self.action, "what": self.what, "count": len(self.names), "names": self.names_text(), "values": self.text}


def _value(key: str, v) -> str:
    if key == "restraint":
        return " ".join(d for d, r in zip(DOF_NAMES, v) if r) or "free"
    if key in ("release_i", "release_j"):
        return " ".join(d for d, r in zip(FORCES, v) if r) or "none"
    if v is None:
        return "none"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.6g}"
    if isinstance(v, dict):
        return ", ".join(f"{k} {_value('', x)}" for k, x in v.items()) or "none"
    if isinstance(v, (list, tuple)):
        return "(" + ", ".join(_value("", x) for x in v) + ")" if v else "none"
    return str(v)


def _blank(v) -> bool:
    """True for a value that says nothing: none, no, 0, or a list of them; also property modifiers that are all 1."""
    if isinstance(v, (list, tuple)):
        return all(_blank(x) for x in v) or all(x == 1.0 and not isinstance(x, bool) for x in v)
    return v is None or v is False or v == 0 or v == {} or v == ""


def _values(entry: dict, leave=()) -> str:
    entry = {**{k: entry[k] for k in ("material", "shape", "dims") if k in entry}, **entry}     # what a reader looks for first
    return "; ".join(f"{k} {_value(k, v)}" for k, v in entry.items() if k != "name" and k not in leave and not _blank(v))


def _differences(a: dict, b: dict, leave=()) -> str:
    keys = [*a, *(k for k in b if k not in a)]
    return "; ".join(f"{k}: {_value(k, a.get(k))} -> {_value(k, b.get(k))}" for k in keys
                     if k not in leave and a.get(k) != b.get(k))


def _freeze(v):
    if isinstance(v, dict):
        return tuple((k, _freeze(x)) for k, x in v.items())
    return tuple(map(_freeze, v)) if isinstance(v, (list, tuple)) else v


def compare(before: dict, after: dict) -> List[Change]:
    """Changes between two ``Model.to_dict()``. Entries of one kind with the same values share a row."""
    rows: Dict[tuple, List[str]] = {}

    def add(action, what, name, text, kind=""):
        rows.setdefault((action, what, text, kind), []).append(name)

    for table, what in TABLES.items():
        a, b = ({x["name"]: x for x in d.get(table, ())} for d in (before, after))
        kind = OBJECTS.get(table, "")
        # the loads get rows of their own; the ends of a new frame and the corners of a new shell are drawn in the view
        leave = tuple(LOADS) if table == "load_cases" else ()
        for n in a.keys() - b.keys():
            add(DELETE, what, n, "", kind)
        for n in b:
            if n not in a:
                add(ADD, what, n, _values(b[n], leave + {"node": ("x", "y", "z"), "frame": ("node_i", "node_j"),
                                                         "shell": ("nodes",)}.get(kind, ())), kind)
            elif a[n] != b[n]:
                text = _differences(a[n], b[n], leave)
                if text:
                    add(CHANGE, what, n, text, kind)
        if table == "load_cases":
            for n in b:
                for key, (label, element) in LOADS.items():
                    old, new = (Counter(_freeze(x) for x in t.get(n, {}).get(key, ())) for t in (a, b))
                    for action, left in ((DELETE, old - new), (ADD, new - old)):
                        for item, times in left.items():
                            d = dict(item)
                            name = d.pop(element)
                            text = f"case {n}: " + (_force_text(d["values"], key) if "values" in d else _load_text(d))
                            for _ in range(times):
                                add(action, label, name, text, element)
    handled = set(TABLES) | {"frame_design", "line_springs", "area_springs"}
    a, b = before.get("frame_design", {}), after.get("frame_design", {})
    for n in natsorted({*a, *b}):
        if a.get(n) != b.get(n):
            add(DELETE if n not in b else ADD if n not in a else CHANGE, "Design data of frame", n,
                "" if n not in b else _values(b[n]) if n not in a else _differences(a[n], b[n]), "frame")
    for key, what, element in (("line_springs", "Line spring on frame", "frame"), ("area_springs", "Area spring on shell", "shell")):
        old, new = (Counter(_freeze(x) for x in d.get(key, ())) for d in (before, after))
        for action, left in ((DELETE, old - new), (ADD, new - old)):
            for item in left.elements():
                d = dict(item)
                add(action, what, d.pop(element), _values(d), element)
    for key in {*before, *after} - handled:
        if before.get(key) != after.get(key):
            add(CHANGE, "Model", key, f"{_value('', before.get(key))} -> {_value('', after.get(key))}")
    order = {w: k for k, w in enumerate([*TABLES.values(), *(w for w, _ in LOADS.values())])}
    return sorted((Change(action, what, tuple(natsorted(names)), text, kind) for (action, what, text, kind), names in rows.items()),
                  key=lambda c: ((ADD, CHANGE, DELETE).index(c.action), order.get(c.what, len(order))))


def _force_text(values, key: str) -> str:
    names = DOF_NAMES if key == "ground" else ("FX", "FY", "FZ", "MX", "MY", "MZ")
    return ", ".join(f"{n} {v:.6g}" for n, v in zip(names, values) if v) or "0"


def _load_text(d: dict) -> str:
    out = []
    for k, v in d.items():
        if k in ("direction", "value") or (k == "position") or not _blank(v) and not (k, v) in (("end", 1.0), ("relative", True)):
            out.append(f"{k} {_value(k, v)}")
    if d.get("relative") is False and ("start" in d or "position" in d):
        out.append("distances in length units")
    return ", ".join(x for x in out if not x.startswith("relative"))
