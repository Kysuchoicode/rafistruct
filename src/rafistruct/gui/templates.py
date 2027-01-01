"""Template models for a quick start (File > New Model)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

from ..model import FIXED, STRUCTURE_TYPES, Material, Model, Section
from .design_data import DEFAULT_UNITS
from .document import Document, Grid

PINNED_BEAM = (True, True, True, True, False, False)
ROLLER_BEAM = (False, True, True, True, False, False)
PLANAR_XZ = (False, True, False, True, False, True)  # restrain out-of-plane motion of the XZ plane


def default_definitions(m: Model) -> None:
    """Default materials, sections and load cases (units kN, m)."""
    m.add_material(Material("C30", E=3.25e7, nu=0.2, weight=25.0, alpha=10e-6))
    m.add_material(Material("STEEL", E=2.0e8, nu=0.3, weight=78.5, alpha=12e-6))
    m.add_section(Section.rectangle("COL40x40", "C30", depth=0.4, width=0.4))
    m.add_section(Section.rectangle("BEAM30x60", "C30", depth=0.6, width=0.3))
    m.add_shell_section("SLAB150", "C30", 0.15)
    m.add_shell_section("WALL200", "C30", 0.20)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")


def blank(grid: Grid) -> Document:
    m = Model("New model", DEFAULT_UNITS)
    default_definitions(m)
    doc = Document(m, grid)
    doc.section_shapes = {"COL40x40": {"shape": "rect", "depth": 0.4, "width": 0.4},
                          "BEAM30x60": {"shape": "rect", "depth": 0.6, "width": 0.3}}
    return doc


# what a template consists of, without sections: also added to the open model (Edit > Add to Model From Template)
PINNED_ENDS = (False, False, False, False, True, True)      # M2 and M3 released
FREE_ENDS = (False,) * 6
ROLES = ("column", "beam", "chord", "web", "slab")
Point = Tuple[float, float, float]


@dataclass
class Template:
    grid: Grid
    parts: List[Tuple[str, Tuple[Point, ...]]] = field(default_factory=list)    # role, two ends or four corners
    supports: Dict[Point, Tuple[bool, ...]] = field(default_factory=dict)
    mesh: int = 1                                                               # each slab panel into mesh x mesh

    def roles(self) -> List[str]:
        used = {r for r, _ in self.parts}
        return [r for r in ROLES if r in used]

    def points(self) -> List[Point]:
        return [p for _, pts in self.parts for p in pts]


def build(doc: Document, t: Template, sections: Dict[str, str], place: Callable = lambda p: p,
          pinned: Sequence[str] = ("chord", "web")) -> None:
    """Make the frames and shells of a template. Call inside ``Document.edit``. sections: {role: section}. pinned: roles whose
    frames are pinned at both ends."""
    for role, pts in t.parts:
        P = [place(p) for p in pts]
        if role == "slab":
            doc.add_shell(P, sections[role], t.mesh, t.mesh)
        else:
            ends = PINNED_ENDS if role in pinned else FREE_ENDS
            doc.add_frame(*P, sections[role], ends, ends)


def _new_document(t: Template, sections: Dict[str, str], name: str) -> Document:
    doc = blank(t.grid)
    with doc.edit():
        m = doc.model
        if "PIPE100x5" in sections.values():
            m.add_section(Section.pipe("PIPE100x5", "STEEL", 0.1, 0.005))
            doc.section_shapes["PIPE100x5"] = {"shape": "pipe", "diameter": 0.1, "thickness": 0.005}
        build(doc, t, sections)
        for p, r in t.supports.items():
            m.nodes[m.find_node(*p)].restraint = r
    doc.model.name = name
    _reset(doc)
    return doc


NEW_SECTIONS = {"column": "COL40x40", "beam": "BEAM30x60", "slab": "SLAB150", "chord": "PIPE100x5", "web": "PIPE100x5"}


def _sections(t: Template) -> Dict[str, str]:
    return {r: NEW_SECTIONS[r] for r in t.roles()}


def continuous_beam_template(n_spans: int, span: float) -> Template:
    grid = Grid([i * span for i in range(n_spans + 1)], [0.0], [0.0])
    grid.normalize()
    t = Template(grid, [("beam", ((i * span, 0.0, 0.0), ((i + 1) * span, 0.0, 0.0))) for i in range(n_spans)])
    t.supports = {(x, 0.0, 0.0): PINNED_BEAM if k == 0 else ROLLER_BEAM for k, x in enumerate(grid.x)}
    return t


def continuous_beam(n_spans: int, span: float) -> Document:
    t = continuous_beam_template(n_spans, span)
    return _new_document(t, _sections(t), "Continuous beam")


TRUSS_KINDS = ("Pratt", "Howe", "Warren", "Triangular roof")


def truss_template(kind: str, n_panels: int, panel: float, height: float) -> Template:
    """Simply supported truss in the XZ plane. Pratt and Triangular roof: under gravity loads the diagonals are in tension; Howe: in compression."""
    if kind not in TRUSS_KINDS:
        raise ValueError(f"Truss '{kind}' is not one of {TRUSS_KINDS}")
    if n_panels < 2 or (kind != "Warren" and n_panels % 2):
        raise ValueError(f"{kind} truss: the number of panels must be " +
                         ("at least 2" if kind == "Warren" else "even"))
    n, h, half = n_panels, height, n_panels // 2
    grid = Grid([i * panel for i in range(n + 1)], [0.0], [0.0, height])
    grid.normalize()
    bottom = [(i * panel, 0.0, 0.0) for i in range(n + 1)]
    if kind == "Warren":
        top = [((i + 0.5) * panel, 0.0, h) for i in range(n)]
        web = list(zip(bottom, top)) + list(zip(top, bottom[1:]))
    else:
        roof = kind == "Triangular roof"
        top = [(i * panel, 0.0, h * min(i, n - i) / half if roof else h) for i in range(n + 1)]
        web = [(b, t) for b, t in zip(bottom, top) if b != t]
        for i in range(n):
            towards_middle = (i < half) != (kind == "Howe")     # the diagonal goes down from node i to node i + 1
            a, b = (top[i], bottom[i + 1]) if towards_middle else (bottom[i], top[i + 1])
            if not (roof and i in (0, n - 1)):
                web.append((a, b))
    chords = list(zip(bottom, bottom[1:])) + list(zip(top, top[1:]))
    return Template(grid, [("chord", x) for x in chords] + [("web", x) for x in web],
                    {bottom[0]: (True, True, True, False, False, False), bottom[-1]: (False, True, True, False, False, False)})


def truss_2d(kind: str, n_panels: int, panel: float, height: float) -> Document:
    """A truss alone, analysed as a plane truss: all members are pinned at both ends, so every node load gives axial forces
    only. See ``truss_template``."""
    t = truss_template(kind, n_panels, panel, height)
    doc = _new_document(t, _sections(t), f"{kind} truss")
    doc.model.active_dofs = STRUCTURE_TYPES["Plane truss (XZ)"]
    return doc


def frame_2d_template(n_bays: int, bay: float, n_stories: int, height: float) -> Template:
    grid = Grid([i * bay for i in range(n_bays + 1)], [0.0], [k * height for k in range(n_stories + 1)])
    grid.normalize()
    t = Template(grid)
    for k in range(1, n_stories + 1):
        t.parts += [("column", ((x, 0.0, grid.z[k - 1]), (x, 0.0, grid.z[k]))) for x in grid.x]
        t.parts += [("beam", ((grid.x[i], 0.0, grid.z[k]), (grid.x[i + 1], 0.0, grid.z[k]))) for i in range(n_bays)]
    t.supports = {(x, 0.0, grid.z[0]): FIXED for x in grid.x}
    return t


def frame_2d(n_bays: int, bay: float, n_stories: int, height: float) -> Document:
    t = frame_2d_template(n_bays, bay, n_stories, height)
    doc = _new_document(t, _sections(t), "Plane frame")
    for n in doc.model.nodes.values():
        if not any(n.restraint):
            n.restraint = PLANAR_XZ
    return doc


def frame_3d_template(nx: int, dx: float, ny: int, dy: float, nz: int, dz: float, slabs: bool = False, mesh: int = 4) -> Template:
    grid = Grid.from_spacing(nx, dx, ny, dy, nz, dz)
    xs, ys, zs = grid.x, grid.y, grid.z
    t = Template(grid, mesh=mesh)
    for low, z in zip(zs, zs[1:]):
        t.parts += [("column", ((x, y, low), (x, y, z))) for x in xs for y in ys]
        t.parts += [("beam", ((xs[i], y, z), (xs[i + 1], y, z))) for y in ys for i in range(nx)]
        t.parts += [("beam", ((x, ys[j], z), (x, ys[j + 1], z))) for x in xs for j in range(ny)]
        if slabs:
            t.parts += [("slab", ((xs[i], ys[j], z), (xs[i + 1], ys[j], z), (xs[i + 1], ys[j + 1], z), (xs[i], ys[j + 1], z)))
                        for i in range(nx) for j in range(ny)]
    t.supports = {(x, y, zs[0]): FIXED for x in xs for y in ys}
    return t


def frame_3d(nx: int, dx: float, ny: int, dy: float, nz: int, dz: float,
             slabs: bool = False, mesh: int = 4) -> Document:
    t = frame_3d_template(nx, dx, ny, dy, nz, dz, slabs, mesh)
    return _new_document(t, _sections(t), "Space frame")


def _reset(doc: Document) -> None:
    doc._undo.clear()
    doc._redo.clear()
    doc.dirty = False
    doc.selection.clear()
