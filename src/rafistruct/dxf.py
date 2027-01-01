"""Read and write DXF drawings (text format of AutoCAD), roadmap step 13.4.

Read: LINE, LWPOLYLINE and POLYLINE become straight segments, 3DFACE and polyface / polygon meshes become surfaces. Nothing is
left out silently: ``Drawing.skipped`` counts every other entity by type and layer. Blocks (INSERT) are not expanded.
Written: DXF R12 with a LINE for each frame and a 3DFACE for each shell, one layer for each section.

Source: Autodesk, DXF Reference (group codes of the entities; the arbitrary axis algorithm for object coordinates).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional, Tuple

import numpy as np

from .model import Model

# header variable $INSUNITS -> length unit of the model units
UNITS = {1: "in", 2: "ft", 4: "mm", 5: "cm", 6: "m"}
Point = Tuple[float, float, float]
Pairs = List[Tuple[int, str]]


@dataclass
class Drawing:
    lines: List[Tuple[str, Point, Point]] = field(default_factory=list)     # layer, start, end
    faces: List[Tuple[str, List[Point]]] = field(default_factory=list)      # layer, 3 or 4 corners in order
    unit: Optional[str] = None                                              # None: the drawing does not say
    skipped: Counter = field(default_factory=Counter)                       # (what, layer): number

    def layers(self) -> Dict[str, Tuple[int, int]]:
        """Layer: (number of lines, number of faces)."""
        n, f = Counter(x[0] for x in self.lines), Counter(x[0] for x in self.faces)
        return {k: (n[k], f[k]) for k in sorted({*n, *f})}


def _pairs(path: str) -> Iterator[Tuple[int, str]]:
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"AutoCAD Binary DXF"):
        raise ValueError("This is a binary DXF. Save it as a text (ASCII) DXF")
    if raw.startswith(b"AC10"):
        raise ValueError("This is a DWG file. Save it as DXF in the drawing program")
    try:
        text = raw.decode("utf-8-sig")          # since AutoCAD 2007
    except UnicodeDecodeError:
        page = re.search(rb"\$DWGCODEPAGE\s+3\s+ANSI_(\d+)", raw)
        try:
            text = raw.decode("cp" + page.group(1).decode() if page else "cp1252", errors="replace")
        except LookupError:
            text = raw.decode("cp1252", errors="replace")
    # older versions write other letters as \\U+1EA7
    text = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda x: chr(int(x.group(1), 16)), text)
    rows = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for k in range(0, len(rows) - 1, 2):
        try:
            code = int(rows[k])
        except ValueError:
            if not any(r.strip() for r in rows[k:]):
                return
            raise ValueError(f"Not a DXF file: line {k + 1} must be a group code, found '{rows[k][:30]}'") from None
        yield code, rows[k + 1].strip() if code != 1 else rows[k + 1]


def _axes(normal) -> np.ndarray:
    """Columns: X, Y, Z of the object coordinate system (arbitrary axis algorithm)."""
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    a = np.cross((0, 1, 0), n) if abs(n[0]) < 1 / 64 and abs(n[1]) < 1 / 64 else np.cross((0, 0, 1), n)
    a = a / np.linalg.norm(a)
    return np.column_stack([a, np.cross(n, a), n])


def _first(e: Pairs, code: int, default: float = 0.0) -> float:
    return next((float(v) for c, v in e if c == code), default)


def _point(e: Pairs, k: int) -> Point:
    return _first(e, 10 + k), _first(e, 20 + k), _first(e, 30 + k)


def _world(e: Pairs, pts: List[Point]) -> List[Point]:
    n = tuple(_first(e, c, float(c == 230)) for c in (210, 220, 230))
    if n == (0.0, 0.0, 1.0):
        return pts
    return [tuple(float(x) for x in p) for p in np.array(pts) @ _axes(n).T]


def _add_polyline(d: Drawing, layer: str, kind: str, pts: List[Point], bulges: List[float], closed: bool) -> None:
    n = len(pts)
    for i in range(n if closed else n - 1):
        if bulges[i]:
            d.skipped[(f"arc of a {kind}", layer)] += 1
        else:
            d.lines.append((layer, pts[i], pts[(i + 1) % n]))


def _face(d: Drawing, layer: str, pts: List[Point]) -> None:
    out = [p for i, p in enumerate(pts) if p != pts[i - 1]]
    if len(out) in (3, 4):
        d.faces.append((layer, out))
    else:
        d.skipped[("face without a surface", layer)] += 1


def _add_heavy_polyline(d: Drawing, layer: str, head: Pairs, vertices: List[Pairs]) -> None:
    flags = int(_first(head, 70))
    at = [_point(v, 0) for v in vertices]
    kinds = [int(_first(v, 70)) for v in vertices]
    if flags & 64:                                              # polyface mesh: corners first, then faces
        corners = [p for p, k in zip(at, kinds) if k & 64]
        for v, k in zip(vertices, kinds):
            if k & 128 and not k & 64:
                index = [abs(int(_first(v, c))) for c in (71, 72, 73, 74)]
                if any(i > len(corners) for i in index):
                    raise ValueError(f"Layer '{layer}': a face of a mesh refers to a corner that does not exist")
                _face(d, layer, [corners[i - 1] for i in index if i])
    elif flags & 16:                                            # polygon mesh of M x N corners
        m, n = int(_first(head, 71)), int(_first(head, 72))
        if flags & 4 or m * n != len(at):
            d.skipped[("smoothed mesh", layer)] += 1
            return
        for i in range(m if flags & 1 else m - 1):
            for j in range(n if flags & 32 else n - 1):
                i1, j1 = (i + 1) % m, (j + 1) % n
                _face(d, layer, [at[i * n + j], at[i1 * n + j], at[i1 * n + j1], at[i * n + j1]])
    else:
        keep = [i for i, k in enumerate(kinds) if not k & 16]   # 16: control point of a spline
        pts = [at[i] for i in keep]
        if not flags & 8:
            z = _first(head, 30)
            pts = _world(head, [(x, y, z) for x, y, _ in pts])
        _add_polyline(d, layer, "POLYLINE", pts, [_first(vertices[i], 42) for i in keep], bool(flags & 1))


def read(path: str) -> Drawing:
    d = Drawing()
    section, entity, group = "", "", []
    heavy: Optional[Tuple[str, Pairs, List[Pairs]]] = None      # POLYLINE that waits for its SEQEND
    variable = ""
    found = False

    def close():
        nonlocal heavy
        if section != "ENTITIES" or not entity:
            return
        layer = next((v for c, v in group if c == 8), "0")
        if entity == "VERTEX" and heavy:
            heavy[2].append(group)
        elif entity == "SEQEND":
            if heavy:
                _add_heavy_polyline(d, *heavy)
            heavy = None
        elif _first(group, 67):
            d.skipped[(f"{entity} in a layout", layer)] += 1
        elif entity == "LINE":
            d.lines.append((layer, _point(group, 0), _point(group, 1)))
        elif entity == "3DFACE":
            pts = [_point(group, k) for k in range(4)]
            _face(d, layer, pts)
        elif entity == "LWPOLYLINE":
            z, pts, bulges = _first(group, 38), [], []
            for c, v in group:
                if c == 10:
                    pts.append((float(v), 0.0, z))
                    bulges.append(0.0)
                elif c == 20 and pts:
                    pts[-1] = (pts[-1][0], float(v), z)
                elif c == 42 and pts:
                    bulges[-1] = float(v)
            _add_polyline(d, layer, "LWPOLYLINE", _world(group, pts), bulges, bool(int(_first(group, 70)) & 1))
        elif entity == "POLYLINE":
            heavy = (layer, group, [])
        else:
            d.skipped[(entity, layer)] += 1

    try:
        for code, value in _pairs(path):
            if code == 0:
                close()
                entity, group = "", []
                if value in ("SECTION", "ENDSEC"):
                    section = ""
                    entity = "" if value == "ENDSEC" else "SECTION"
                elif value != "EOF":
                    entity = value
            elif code == 2 and entity == "SECTION":
                section, entity, found = value, "", True
            elif section == "HEADER" and code == 9:
                variable = value
            elif section == "HEADER" and variable == "$INSUNITS" and code == 70:
                d.unit = UNITS.get(int(value))
            elif section == "ENTITIES":
                group.append((code, value))
    except ValueError as exc:
        raise ValueError(f"{exc}" if str(exc)[:4] in ("This", "Not ", "Laye") else
                         f"The drawing has a number that cannot be read: {exc}") from exc
    if not found:
        raise ValueError("Not a DXF file: it has no sections")
    bad = [x for x in d.lines if not np.isfinite(x[1:]).all()] + [f for f in d.faces if not np.isfinite(f[1]).all()]
    if bad:
        raise ValueError(f"Layer '{bad[0][0]}' has coordinates that are not finite numbers")
    return d


# --- write -----------------------------------------------------------------------------------------------------
def layer_names(names) -> Dict[str, str]:
    """Section name: layer name. Release 12 allows letters, digits, "$", "-", "_" and 31 characters."""
    out: Dict[str, str] = {}
    for n in names:
        base = re.sub(r"[^A-Z0-9$_-]", "_", str(n).upper())[:31] or "_"
        name, k = base, 2
        while name in out.values() or name == "0":
            name = f"{base[:27]}_{k}"
            k += 1
        out[n] = name
    return out


def write(path: str, model: Model) -> Dict[str, str]:
    """Write the frames and shells; returns {section: layer}. Coordinates are in the length unit of the model."""
    if not model.frames and not model.shells:
        raise ValueError("The model has no frames or shells to write")
    f_layers = {f"frame {s}": s for s in dict.fromkeys(f.section for f in model.frames.values())}
    s_layers = {f"shell {s}": s for s in dict.fromkeys(s.section for s in model.shells.values())}
    both = set(f_layers.values()) & set(s_layers.values())      # a frame and a shell section with the same name
    given = {k: (f"{s}_SHELL" if k in s_layers and s in both else s) for k, s in (*f_layers.items(), *s_layers.items())}
    safe = layer_names(given.values())
    layer = {k: safe[v] for k, v in given.items()}
    unit = (model.units or "-").split("-")[1] or "not declared"
    out: List[Tuple[int, object]] = [(999, f"RafiStruct, length unit: {unit}"), (0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"),
                                     (1, "AC1009"), (0, "ENDSEC"), (0, "SECTION"), (2, "TABLES"), (0, "TABLE"), (2, "LTYPE"),
                                     (70, 1), (0, "LTYPE"), (2, "CONTINUOUS"), (70, 0), (3, "Solid line"), (72, 65), (73, 0),
                                     (40, 0.0), (0, "ENDTAB"), (0, "TABLE"), (2, "LAYER"), (70, len(layer) + 1)]
    for k, name in enumerate(["0", *layer.values()]):
        out += [(0, "LAYER"), (2, name), (70, 0), (62, 7 if name == "0" else 1 + (k - 1) % 6), (6, "CONTINUOUS")]
    out += [(0, "ENDTAB"), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")]

    def add(kind, name, points):
        out.extend([(0, kind), (8, name)])
        for k, p in enumerate(points):
            out.extend((10 * (a + 1) + k, float(v)) for a, v in enumerate(p))

    for f in model.frames.values():
        add("LINE", layer[f"frame {f.section}"], [model.nodes[n].xyz for n in (f.node_i, f.node_j)])
    for s in model.shells.values():
        add("3DFACE", layer[f"shell {s.section}"], [model.nodes[n].xyz for n in s.nodes])
    out += [(0, "ENDSEC"), (0, "EOF")]
    text = "".join(f"{c:3d}\n{v!r}\n" if isinstance(v, float) else f"{c:3d}\n{v}\n" for c, v in out)
    with open(path, "w", encoding="ascii", errors="replace", newline="\r\n") as fh:
        fh.write(text)
    return {given[k]: v for k, v in layer.items()}
