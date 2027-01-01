"""The interface document (the open model): model, grid, selection, undo.

This part does not depend on Qt so it can be tested on its own.
"""
from __future__ import annotations

import copy
import json
import math
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

from .. import APP_NAME
from ..analysis import Analysis, mode_name
from ..constraints import check as check_constraint, check_all, put_constraint
from ..diaphragm import IN_PLANE, by_elevation, check as check_diaphragm
from ..design import DesignReport
from ..mesh import divisions, polygon_quads
from ..model import FREE, Model, write_json
from ..offsets import from_sections
from ..nonprismatic import split
from ..wall import can_connect, pinned_ends
from .design_results import DesignSettings, run_checks
from .named_views import NamedView

Obj = Tuple[str, str]  # ("node" | "frame" | "shell", name)
TOL = 1e-6
FINISHED, NOT_FINISHED = "Finished", "Not finished"


def _letters(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


@dataclass
class Grid:
    """Grid: coordinates of the grid lines along X, Y and elevations Z."""

    x: List[float] = field(default_factory=lambda: [0.0])
    y: List[float] = field(default_factory=lambda: [0.0])
    z: List[float] = field(default_factory=lambda: [0.0])
    x_labels: List[str] = field(default_factory=list)
    y_labels: List[str] = field(default_factory=list)
    z_labels: List[str] = field(default_factory=list)

    def normalize(self) -> None:
        for ax in ("x", "y", "z"):
            vals = getattr(self, ax)
            labels = getattr(self, ax + "_labels")
            pairs = {}
            for k, v in enumerate(vals):
                lab = labels[k] if k < len(labels) and labels[k] else None
                pairs.setdefault(round(float(v), 9), lab)
            items = sorted(pairs.items())
            setattr(self, ax, [v for v, _ in items])
            default = {"x": lambda i: str(i + 1), "y": _letters,
                       "z": lambda i: "Z" + str(i)}[ax]
            setattr(self, ax + "_labels", [lab or default(i) for i, (_, lab) in enumerate(items)])

    @staticmethod
    def from_spacing(nx: int, dx: float, ny: int, dy: float, nz: int, dz: float) -> "Grid":
        g = Grid([i * dx for i in range(nx + 1)], [j * dy for j in range(ny + 1)],
                 [k * dz for k in range(nz + 1)])
        g.normalize()
        return g

    def to_dict(self) -> dict:
        return {k: list(getattr(self, k)) for k in
                ("x", "y", "z", "x_labels", "y_labels", "z_labels")}

    @staticmethod
    def from_dict(d: dict) -> "Grid":
        g = Grid(**{k: list(d.get(k, [])) for k in
                    ("x", "y", "z", "x_labels", "y_labels", "z_labels")})
        for ax in ("x", "y", "z"):
            if not getattr(g, ax):
                setattr(g, ax, [0.0])
        g.normalize()
        return g

    def points(self) -> np.ndarray:
        X, Y, Z = np.meshgrid(self.x, self.y, self.z, indexing="ij")
        return np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])


class EditCancelled(Exception):
    """The model is locked and the user chose to keep it, so the change was not made."""


class Document:
    """The open model together with the working state of the interface."""

    def __init__(self, model: Optional[Model] = None, grid: Optional[Grid] = None):
        self.model = model or Model("New model")
        self.grid = grid or Grid()
        self.path: Optional[str] = None
        self.dirty = False
        self.analysis: Optional[Analysis] = None
        self.design_settings = DesignSettings()
        self._design: Optional[Tuple[Analysis, DesignReport]] = None
        self.selection: Set[Obj] = set()
        self._selection_before: Set[Obj] = set()    # for Get Previous Selection
        self._selection_seen: Set[Obj] = set()
        # section shapes (to edit dimensions later): {name: {"shape": ..., dimensions}}
        self.section_shapes: Dict[str, dict] = {}
        # The interface locks the model after an analysis: a change first asks on_locked(), which answers True to go
        # on (the results are then deleted). Without on_locked every change is refused.
        self.locked = False
        self.on_locked: Optional[Callable[[], bool]] = None
        self.not_run: Set[str] = set()              # load and spectrum cases left out by "Run Analysis"
        self.run_modes = False                      # calculate the free vibration also without a spectrum case
        self.case_status: Dict[str, str] = {}       # load case -> FINISHED, NOT_FINISHED; no entry: not run
        self.messages: list = []                    # rafistruct.gui.checks.Message
        self.last_run = None                        # rafistruct.gui.run_details.RunDetails; kept when the model changes
        self.report_setup: dict = {}                # settings of the calculation report, see rafistruct.gui.report.ReportSetup
        self.proposal = None                        # rafistruct.assistant.editing.Proposal, the last one
        self.views: List[NamedView] = []            # saved views, not part of undo
        self.merge_tolerance: Optional[float] = None    # length; None: automatic, see tolerance
        self._undo: List[dict] = []
        self._redo: List[dict] = []
        self.listeners: List[Callable[[str], None]] = []

    # --- notifications ------------------------------------------------------
    def notify(self, what: str = "model") -> None:
        if self._selection_seen and not self._selection_seen & self.selection:      # cleared or replaced
            self._selection_before = self._selection_seen
        self._selection_seen = set(self.selection)
        for fn in list(self.listeners):
            fn(what)

    def previous_selection(self) -> bool:
        """Select again what was selected before the selection was last cleared or replaced. False if nothing of it
        is left. Calling it twice returns to the first selection."""
        old = {o for o in self._selection_before if self.exists(o)}
        if not old:
            return False
        self._selection_before, self.selection = set(self.selection), old
        self._selection_seen = set()
        self.notify("selection")
        return True

    # --- state snapshots, undo ---------------------------------------------
    def _state(self) -> dict:
        return {"model": self.model.to_dict(), "grid": self.grid.to_dict(),
                "shapes": copy.deepcopy(self.section_shapes), "tolerance": self.merge_tolerance}

    def _restore(self, st: dict) -> None:
        self.model = Model.from_dict(st["model"])
        self.grid = Grid.from_dict(st["grid"])
        self.section_shapes = copy.deepcopy(st.get("shapes", {}))
        self.merge_tolerance = st.get("tolerance")
        self.selection = {o for o in self.selection if self.exists(o)}

    def check_unlocked(self) -> None:
        """Called before every change. EditCancelled if the model stays locked."""
        if self.locked:
            if self.on_locked is None or not self.on_locked():
                raise EditCancelled("The model is locked")
            self.unlock()

    def unlock(self) -> None:
        """Allow changes again. The results belong to the locked model and are deleted."""
        self.locked = False
        self.clear_results()

    def clear_results(self) -> None:
        self.analysis = None
        self.case_status = {}

    @contextmanager
    def edit(self, label: str = ""):
        """Every model change goes through here: snapshot for undo, clear old results."""
        self.check_unlocked()
        before = self._state()
        try:
            yield self.model
        except Exception:
            self._restore(before)
            raise
        self._undo.append(before)
        if len(self._undo) > 100:
            self._undo.pop(0)
        self._redo.clear()
        self.dirty = True
        self.clear_results()
        self.selection = {o for o in self.selection if self.exists(o)}
        self.notify("model")

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        if self._undo:
            self.check_unlocked()
            self._redo.append(self._state())
            self._restore(self._undo.pop())
            self.dirty = True
            self.clear_results()
            self.notify("model")

    def redo(self) -> None:
        if self._redo:
            self.check_unlocked()
            self._undo.append(self._state())
            self._restore(self._redo.pop())
            self.dirty = True
            self.clear_results()
            self.notify("model")

    # --- files ----------------------------------------------------------------
    def file_data(self) -> dict:
        """Content of the model file: the model and the data of the interface."""
        d = self.model.to_dict()
        d["gui"] = {"grid": self.grid.to_dict(), "section_shapes": self.section_shapes,
                    "design": self.design_settings.to_dict(), "app": APP_NAME,
                    "merge_tolerance": self.merge_tolerance,
                    "not_run": sorted(self.not_run & {*self.model.load_cases, *self.model.spectrum_cases}),
                    "run_modes": self.run_modes, "views": [v.to_dict() for v in self.views],
                    "report": self.report_setup,
                    "last_run": None if self.last_run is None else self.last_run.to_dict()}
        return d

    def save(self, path: str) -> None:
        write_json(path, self.file_data(), indent=1)
        self.path = path
        self.dirty = False

    @staticmethod
    def open(path: str) -> "Document":
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        model = Model.from_dict(d)
        g = d.get("gui", {}).get("grid")
        doc = Document(model, Grid.from_dict(g) if g else grid_from_model(model))
        doc.file_format = d.get("format", 1)
        doc.section_shapes = dict(d.get("gui", {}).get("section_shapes", {}))
        doc.design_settings = DesignSettings.from_dict(d.get("gui", {}).get("design"))
        doc.merge_tolerance = d.get("gui", {}).get("merge_tolerance")
        doc.not_run = set(d.get("gui", {}).get("not_run", ()))
        doc.run_modes = bool(d.get("gui", {}).get("run_modes", False))
        doc.views = [NamedView.from_dict(v) for v in d.get("gui", {}).get("views") or ()]
        doc.report_setup = dict(d.get("gui", {}).get("report") or {})
        from .run_details import RunDetails
        doc.last_run = RunDetails.from_dict(d.get("gui", {}).get("last_run"))
        doc.path = path
        return doc

    # --- lookup ---------------------------------------------------------------
    def exists(self, o: Obj) -> bool:
        kind, name = o
        return name in {"node": self.model.nodes, "frame": self.model.frames,
                        "shell": self.model.shells, "link": self.model.links}[kind]

    def selected(self, kind: str) -> List[str]:
        return sorted((n for k, n in self.selection if k == kind), key=_natkey)

    def points_of(self, objs: Iterable[Obj]) -> np.ndarray:
        """Coordinates of the nodes of the objects."""
        m, names = self.model, set()
        for kind, n in objs:
            if kind == "node":
                names.add(n)
            elif kind == "shell":
                names |= set(m.shells[n].nodes)
            else:
                o = (m.frames if kind == "frame" else m.links)[n]
                names |= {o.node_i, o.node_j} - {None}
        return np.array([m.nodes[n].xyz for n in sorted(names)]).reshape(-1, 3)

    def bounds(self) -> Tuple[np.ndarray, np.ndarray]:
        pts = [self.grid.points()]
        if self.model.nodes:
            pts.append(np.array([n.xyz for n in self.model.nodes.values()]))
        P = np.vstack(pts)
        return P.min(0), P.max(0)

    def size(self) -> float:
        lo, hi = self.bounds()
        return max(float(np.linalg.norm(hi - lo)), 1.0)

    @property
    def automatic_tolerance(self) -> float:
        return TOL * max(1.0, self.size())

    @property
    def tolerance(self) -> float:
        """Points closer than this are the same node."""
        return self.automatic_tolerance if self.merge_tolerance is None else self.merge_tolerance

    def set_merge_tolerance(self, value: Optional[float]) -> None:
        """None: automatic. It must be well below the shortest frame, or elements would collapse."""
        if value == self.merge_tolerance:
            return
        if value is not None:
            m = self.model
            lengths = [math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz) for f in m.frames.values()]
            most = min([self.size() / 100.0] + [x / 10.0 for x in lengths])
            if not 0.0 < value <= most:
                raise ValueError(f"The merge tolerance must be greater than 0 and at most {most:.4g} (a tenth of the "
                                 "shortest frame, and 1/100 of the size of the model)")
        self.merge_tolerance = value
        self.dirty = True

    def next_name(self, prefix: str, table: dict) -> str:
        k = len(table) + 1
        while f"{prefix}{k}" in table:
            k += 1
        return f"{prefix}{k}"

    # --- create objects (call inside edit) -----------------------------------
    def node_at(self, xyz: Sequence[float]) -> str:
        name = self.model.find_node(*xyz, tol=self.tolerance)
        if name is None:
            name = self.next_name("N", self.model.nodes)
            self.model.add_node(name, *map(float, xyz))
        return name

    def add_frame(self, p1, p2, section: str, release_i=FREE, release_j=FREE) -> Optional[str]:
        if np.linalg.norm(np.subtract(p1, p2)) < 1e-9:
            return None
        old_nodes = len(self.model.nodes)
        a, b = self.node_at(p1), self.node_at(p2)
        for f in self.model.frames.values():
            if {f.node_i, f.node_j} == {a, b}:
                return None
        name = self.next_name("F", self.model.frames)
        self.model.add_frame(name, a, b, section, release_i=release_i, release_j=release_j)
        self.auto_split(frames=[name])
        if len(self.model.nodes) > old_nodes:
            # a new end node may lie inside the span of an older frame (secondary beam drawn after the
            # main beam): divide that frame too, so the two are connected
            self.auto_split(nodes=(a, b))
        return name

    def add_shell(self, pts: Sequence[Sequence[float]], section: str,
                  n1: int = 1, n2: int = 1) -> List[str]:
        if len(pts) != 4:
            raise ValueError("4 points are required")
        P = np.asarray(pts, float)
        if np.linalg.norm(np.cross(P[2] - P[0], P[3] - P[1])) < 1e-9:
            raise ValueError("The four points do not form a surface")
        before = set(self.model.shells)
        k = 1
        while any(s.startswith(f"S{k}_") or s == f"S{k}" for s in self.model.shells):
            k += 1
        n1, n2 = max(1, int(n1)), max(1, int(n2))
        if n1 == 1 and n2 == 1:
            nodes = [self.node_at(p) for p in P]
            self.model.add_shell(f"S{k}", nodes, section)
        else:
            old_nodes = set(self.model.nodes)
            self.model.mesh_quad(f"S{k}", P.tolist(), n1, n2, section,
                                 tol=self.tolerance)
            self._rename_new_nodes(old_nodes)
        return self._finish_shells(before, P)

    def _finish_shells(self, before: Set[str], corners) -> List[str]:
        """New shells after drawing: divide the frames along them, and put new nodes on the rigid floor that holds
        all the corners."""
        new = sorted(set(self.model.shells) - before, key=_natkey)
        shell_nodes = {x for sname in new for x in self.model.shells[sname].nodes}
        self.auto_split(nodes=shell_nodes)
        self.join_floor(shell_nodes, [self.node_at(p) for p in corners])
        return new

    def add_polygon(self, pts: Sequence[Sequence[float]], section: str, size: float = 0.0) -> List[str]:
        """Shells for a plane polygon, divided into four-node elements not larger than size (0: as few as
        possible). See rafistruct/mesh.py."""
        X, cells = polygon_quads(pts, size)
        before = set(self.model.shells)
        k = 1
        while any(s.startswith(f"S{k}_") or s == f"S{k}" for s in before):
            k += 1
        names = [self.node_at(x) for x in X]
        for i, c in enumerate(cells):
            self.model.add_shell(f"S{k}" if len(cells) == 1 else f"S{k}_{i + 1}", [names[j] for j in c], section)
        return self._finish_shells(before, pts)

    def _rename_new_nodes(self, old_nodes: Set[str]) -> None:
        """mesh_quad names nodes after the shell; rename new nodes to N<number> for brevity."""
        m = self.model
        ren = {}
        for name in [x for x in m.nodes if x not in old_nodes]:
            new = self.next_name("N", m.nodes)
            n = m.nodes.pop(name)
            n.name = new
            m.nodes[new] = n
            ren[name] = new
        if not ren:
            return
        for sh in m.shells.values():
            sh.nodes = tuple(ren.get(x, x) for x in sh.nodes)
        for f in m.frames.values():
            f.node_i = ren.get(f.node_i, f.node_i)
            f.node_j = ren.get(f.node_j, f.node_j)
        for lk in m.links.values():
            lk.node_i = ren.get(lk.node_i, lk.node_i)
            if lk.node_j is not None:
                lk.node_j = ren.get(lk.node_j, lk.node_j)
        for g in [*m.groups.values(), *m.diaphragms.values(), *m.constraints.values()]:
            g.nodes = tuple(ren.get(x, x) for x in g.nodes)

    # --- rigid floors ---------------------------------------------------------
    def join_floor(self, nodes: Iterable[str], ends: Sequence[str]) -> None:
        """New nodes between nodes of one rigid floor belong to it too (a divided beam, a meshed slab)."""
        m = self.model
        floors = {m.diaphragm_of(n) for n in ends}
        if len(floors) != 1 or None in floors:
            return
        d = m.diaphragms[floors.pop()]
        taken = {n for x in m.diaphragms.values() for n in x.nodes}
        d.nodes += tuple(natsorted({n for n in nodes if n not in taken
                                    and not any(m.nodes[n].restraint[k] for k in IN_PLANE)}))

    def leave_floors(self, nodes: Iterable[str]) -> None:
        """Take nodes out of their rigid floors; a floor with fewer than 2 nodes is deleted."""
        nodes = set(nodes)
        for d in list(self.model.diaphragms.values()):
            left = tuple(n for n in d.nodes if n not in nodes)
            if len(left) < len(d.nodes):
                d.nodes = left
                if len(left) < 2:
                    del self.model.diaphragms[d.name]

    def assign_diaphragm(self, nodes: Sequence[str], name: str) -> None:
        """Put nodes in the rigid floor `name` (new or existing); they leave the one they were in."""
        self.leave_floors(nodes)
        old = self.model.diaphragms.get(name)
        check_diaphragm(self.model, self.model.add_diaphragm(name, (*(old.nodes if old else ()), *nodes)))

    def assign_diaphragms_by_elevation(self, nodes: Optional[Sequence[str]] = None) -> str:
        """One rigid floor per elevation. Returns a message."""
        made, left = by_elevation(self.model, nodes)
        if not made:
            raise ValueError("No floor was found: a floor needs horizontal frames or slabs, and at least two nodes "
                             "without a horizontal support")
        out = f"{len(made)} rigid floor{'s' if len(made) != 1 else ''}: " + ", ".join(
            f"{d.name} (Z = {self.model.nodes[d.nodes[0]].z:g}, {len(d.nodes)} nodes)" for d in made)
        if left:
            out += (f". Not included because they have a horizontal support: {', '.join(natsorted(left)[:10])}" +
                    (f" and {len(left) - 10} more" if len(left) > 10 else ""))
        return out

    # --- other joint constraints ------------------------------------------------
    def constraint_names(self) -> List[str]:
        """Rigid floors and the other joint constraints."""
        return [*self.model.diaphragms, *self.model.constraints]

    def new_constraint_name(self, prefix: str) -> str:
        return self.next_name(prefix, {n: None for n in self.constraint_names() if n.startswith(prefix)})

    def leave_constraints(self, nodes: Iterable[str], names: Optional[Iterable[str]] = None) -> None:
        """Take nodes out of joint constraints that are not rigid floors (default all). The constraints stay defined."""
        nodes = set(nodes)
        for c in self.model.constraints.values():
            if names is None or c.name in names:
                c.nodes = tuple(n for n in c.nodes if n not in nodes)

    def _conflicts(self) -> str:
        try:
            check_all(self.model)
        except ValueError as exc:
            return str(exc)
        return ""

    def define_constraint(self, old: Optional[str], name: str, kind: str, axis: str = "Z", dofs: Sequence[bool] = (True,) * 6,
                          tolerance: float = 0.0) -> None:
        """New joint constraint without nodes (old None), or new values for an existing one, which keeps its nodes."""
        m, name = self.model, name.strip()
        if name != old and name in self.constraint_names():
            raise ValueError(f"The name '{name}' is used by another joint constraint")
        before = self._conflicts()
        was = m.diaphragms.get(old) or m.constraints.get(old)
        nodes = was.nodes if was else ()
        if was and name != old:
            (m.diaphragms if old in m.diaphragms else m.constraints).pop(old)
        put_constraint(m, name, kind, nodes, axis, dofs, tolerance)
        self._check_constraint(name, before)

    def assign_constraint(self, nodes: Sequence[str], name: str) -> None:
        """Add nodes to an existing joint constraint or rigid floor. Nodes added to a Diaphragm leave their rigid floor. A rigid
        floor that gets nodes at another elevation becomes a Diaphragm constraint, and the other way round."""
        m = self.model
        if name not in self.constraint_names():
            raise ValueError(f"Joint constraint '{name}' does not exist")
        before = self._conflicts()
        floor, c = m.diaphragms.get(name), m.constraints.get(name)
        if floor or c.kind == "diaphragm":
            self.leave_floors(n for n in nodes if m.diaphragm_of(n) != name)
        if floor:
            put_constraint(m, name, "diaphragm", (*floor.nodes, *nodes))
        else:
            put_constraint(m, name, c.kind, (*c.nodes, *nodes), c.axis, c.dofs, c.tolerance)
        self._check_constraint(name, before)

    def _check_constraint(self, name: str, before: str) -> None:
        """ValueError if the constraint cannot be analysed or takes what another one holds. before: a problem that the model had
        already, which does not stop the change."""
        if name in self.model.constraints:
            check_constraint(self.model, self.model.constraints[name])
        else:
            check_diaphragm(self.model, self.model.diaphragms[name])
        now = self._conflicts()
        if now and not before:
            raise ValueError(now)

    # --- groups follow edits ----------------------------------------------------
    def _group_replace(self, kind: str, old: str, new: Sequence[str]) -> None:
        """Object `old` was replaced by `new` (divided frame, meshed shell): every group that
        held `old` now holds the new objects in its place."""
        for g in self.model.groups.values():
            cur = getattr(g, kind)
            if old in cur:
                out = []
                for x in cur:
                    out.extend(new if x == old else [x])
                setattr(g, kind, tuple(dict.fromkeys(out)))

    def _group_remove(self, kind: str, names: Set[str]) -> None:
        for g in self.model.groups.values():
            setattr(g, kind, tuple(x for x in getattr(g, kind) if x not in names))

    def group_objects(self, name: str) -> Set[Obj]:
        """Objects of a group as selection entries."""
        return set(self.model.groups[name].members())

    def rename_group(self, old: str, new: str) -> None:
        g = self.model.groups.pop(old)
        g.name = new
        self.model.groups[new] = g

    # --- delete ---------------------------------------------------------------
    def delete(self, objs: Iterable[Obj]) -> None:
        m = self.model
        objs = set(objs)
        single = set(self.orphan_nodes())           # nodes drawn on their own stay
        nodes = {n for k, n in objs if k == "node"}
        frames = {n for k, n in objs if k == "frame"}
        shells = {n for k, n in objs if k == "shell"}
        links = {n for k, n in objs if k == "link"}
        for name, lk in m.links.items():
            if lk.node_i in nodes or lk.node_j in nodes:
                links.add(name)
        for n in links:
            m.links.pop(n, None)
        for name, f in m.frames.items():
            if f.node_i in nodes or f.node_j in nodes:
                frames.add(name)
        for name, s in m.shells.items():
            if set(s.nodes) & nodes:
                shells.add(name)
        for n in frames:
            m.frames.pop(n, None)
        for n in shells:
            m.shells.pop(n, None)
        for lc in m.load_cases.values():
            lc.distributed = [l for l in lc.distributed if l.frame not in frames]
            lc.point = [l for l in lc.point if l.frame not in frames]
            lc.shell = [l for l in lc.shell if l.shell not in shells]
            lc.frame_temperature = [l for l in lc.frame_temperature if l.frame not in frames]
            lc.shell_temperature = [l for l in lc.shell_temperature if l.shell not in shells]
            lc.shell_pressure = [l for l in lc.shell_pressure if l.shell not in shells]
        m.line_springs = [x for x in m.line_springs if x.frame not in frames]
        m.area_springs = [x for x in m.area_springs if x.shell not in shells]
        for n in frames:
            m.frame_design.pop(n, None)
        self._group_remove("frames", frames)
        self._group_remove("shells", shells)
        self._group_remove("links", links)
        for n in nodes:
            self._drop_node(n)
        for n in set(self.orphan_nodes()) - single:
            self._drop_node(n)
        self.selection -= objs

    def _drop_node(self, name: str) -> None:
        self.model.nodes.pop(name, None)
        self._group_remove("nodes", {name})
        self.leave_floors({name})
        self.leave_constraints({name})
        for lc in self.model.load_cases.values():
            lc.nodal = [l for l in lc.nodal if l.node != name]
            lc.ground = [g for g in lc.ground if g.node != name]

    def used_nodes(self) -> Set[str]:
        used = set()
        for f in self.model.frames.values():
            used.update((f.node_i, f.node_j))
        for s in self.model.shells.values():
            used.update(s.nodes)
        for lk in self.model.links.values():
            used.add(lk.node_i)
            if lk.node_j is not None:
                used.add(lk.node_j)
        return used

    def orphan_nodes(self) -> List[str]:
        used = self.used_nodes()
        return [n for n in self.model.nodes if n not in used]

    def prune(self) -> List[str]:
        """Delete nodes that belong to no element (they make the stiffness matrix singular)."""
        orphans = self.orphan_nodes()
        for n in orphans:
            self._drop_node(n)
        return orphans

    def add_node(self, xyz: Sequence[float]) -> str:
        """A node on its own (Draw > Special Joint). On a frame it divides the frame."""
        name = self.node_at(xyz)
        self.auto_split(nodes=[name])
        return name

    # --- subdivide ------------------------------------------------------------
    def _split_frame(self, name: str, cuts: List[Tuple[float, str]]) -> List[str]:
        """Split a frame at nodes lying on it. cuts: [(absolute position, node name)].
        Loads on the frame are redistributed to the new segments at the right positions."""
        m = self.model
        f = m.frames[name]
        pi = np.array(m.nodes[f.node_i].xyz)
        L = float(np.linalg.norm(np.array(m.nodes[f.node_j].xyz) - pi))
        cuts = sorted(cuts)
        xs = [0.0] + [x for x, _ in cuts] + [L]
        names = [f.node_i] + [n for _, n in cuts] + [f.node_j]
        del m.frames[name]
        a, b = (m.nodes[n].patterns for n in (f.node_i, f.node_j))
        for x, n in cuts:           # values of the joint patterns, linear between the ends
            self._inherit_patterns(n, [(1.0 - x / L, a), (x / L, b)])
        new = []
        for end, cut, off in (("i", xs[1], f.offset_i), ("j", L - xs[-2], f.offset_j)):
            if off > 0.0 and cut <= off * (1.0 + 1e-6):
                raise ValueError(f"Frame '{name}' cannot be divided inside its end offset at end {end} ({off:g} long); "
                                 "change the end offset first")
        sections = split(m, f.section, L, xs) if f.section in m.nonprismatic else [f.section] * (len(xs) - 1)
        for k in range(len(xs) - 1):
            nn = f"{name}-{k + 1}"
            while nn in m.frames:
                nn += "'"
            m.add_frame(nn, names[k], names[k + 1], sections[k], f.angle,
                        f.release_i if k == 0 else FREE,
                        f.release_j if k == len(xs) - 2 else FREE, f.modifiers)
            m.frames[nn].limit_compression = f.limit_compression
            m.frames[nn].limit_tension = f.limit_tension
            m.set_wall_connection(nn, f.wall_i and k == 0, f.wall_j and k == len(xs) - 2)
            m.set_end_offsets(nn, f.offset_i if k == 0 else 0.0, f.offset_j if k == len(xs) - 2 else 0.0,
                              f.rigid_zone if f.has_offsets else 0.0)
            new.append(nn)
        self.join_floor([n for _, n in cuts], (f.node_i, f.node_j))
        # line springs (stiffness per length) apply unchanged to every segment
        springs = []
        for x in m.line_springs:
            if x.frame != name:
                springs.append(x)
                continue
            for nn in new:
                c = copy.copy(x)
                c.frame = nn
                springs.append(c)
        m.line_springs = springs
        # design data: keep the same absolute unbraced lengths on every segment
        # (ratio x L / segment length), so dividing a member never shortens them
        des = m.frame_design.pop(name, None)
        if des is not None:
            for k, nn in enumerate(new):
                Lk = xs[k + 1] - xs[k]
                c = copy.copy(des)
                c.l_major, c.l_minor, c.l_ltb = (v * L / Lk for v in (des.l_major, des.l_minor, des.l_ltb))
                m.set_frame_design(nn, c)
        eps = 1e-9 * max(L, 1.0)
        for lc in m.load_cases.values():
            dist, pts = [], []
            for l in lc.distributed:
                if l.frame != name:
                    dist.append(l)
                    continue
                a, b = (l.start * L, l.end * L) if l.relative else (l.start, l.end)
                for k, nn in enumerate(new):
                    x0, x1 = xs[k], xs[k + 1]
                    lo, hi = max(a, x0), min(b, x1)
                    if hi - lo > eps:
                        c = copy.copy(l)
                        c.frame = nn
                        if l.varies:
                            slope = (l.value_end - l.value) / (b - a)
                            c.value, c.value_end = l.value + slope * (lo - a), l.value + slope * (hi - a)
                        if abs(lo - x0) < eps and abs(hi - x1) < eps:
                            c.start, c.end, c.relative = 0.0, 1.0, True
                        else:
                            c.start, c.end, c.relative = lo - x0, hi - x0, False
                        dist.append(c)
            for l in lc.point:
                if l.frame != name:
                    pts.append(l)
                    continue
                x = l.position * L if l.relative else l.position
                for k, nn in enumerate(new):
                    if xs[k] - eps <= x <= xs[k + 1] + eps:
                        c = copy.copy(l)
                        c.frame, c.position, c.relative = nn, min(max(x - xs[k], 0.0),
                                                                  xs[k + 1] - xs[k]), False
                        pts.append(c)
                        break
            lc.distributed, lc.point = dist, pts
            lc.frame_temperature = [c for l in lc.frame_temperature for c in
                                    ([l] if l.frame != name else [replace(l, frame=nn) for nn in new])]
        self._group_replace("frames", name, new)
        if ("frame", name) in self.selection:
            self.selection.discard(("frame", name))
            self.selection |= {("frame", nn) for nn in new}
        return new

    def auto_split(self, frames: Optional[Iterable[str]] = None,
                   nodes: Optional[Iterable[str]] = None) -> int:
        """Split frames that have nodes inside a span (for example slab mesh nodes along a beam),
        so frames and shells connect at every shared node."""
        m = self.model
        frames = None if frames is None else [f for f in frames if f in m.frames]
        nodes = None if nodes is None else [n for n in nodes if n in m.nodes]
        cuts: Dict[str, List[Tuple[float, str]]] = {}
        for node, frame, x in m.nodes_inside_frames(frames, nodes, self.tolerance):
            cuts.setdefault(frame, []).append((x, node))
        for name, c in cuts.items():
            self._split_frame(name, c)
        return len(cuts)

    def unconnected_nodes(self) -> List[Tuple[str, str]]:
        """(node, frame) for every node that lies on a frame between its ends without being connected
        to it, for example in a file of an older version. ``auto_split()`` connects them."""
        return [(n, f) for n, f, _ in
                self.model.nodes_inside_frames(tol=self.tolerance)]

    def pinned_wall_ends(self) -> List[Tuple[str, str]]:
        """(frame, "i" or "j") for every frame end that is almost pinned to a wall in its plane and can be
        joined to it (the connection needs the dimensions of the section)."""
        return [(f, e) for f, e in pinned_ends(self.model) if can_connect(self.model, f)]

    def connect_to_walls(self, ends: Iterable[Tuple[str, str]]) -> None:
        """Join the given frame ends (frame, "i" or "j") to the walls over the frame depth."""
        for frame, end in ends:
            self.model.set_wall_connection(frame, **{end: True})

    def divide_frame(self, name: str, n: int) -> List[str]:
        m = self.model
        f = m.frames[name]
        n = int(n)
        if n < 2:
            return [name]
        pi = np.array(m.nodes[f.node_i].xyz)
        pj = np.array(m.nodes[f.node_j].xyz)
        L = float(np.linalg.norm(pj - pi))
        cuts = [(L * k / n, self.node_at(pi + (pj - pi) * k / n)) for k in range(1, n)]
        return self._split_frame(name, cuts)

    def _inherit_patterns(self, node: str, parts: List[Tuple[float, Dict[str, float]]]) -> None:
        """Joint pattern values of a node on a divided object, from the values of its corners and their weights.
        Values that the node already has stay."""
        n = self.model.nodes[node]
        new = {p: sum(w * v.get(p, 0.0) for w, v in parts) for p in self.model.joint_patterns if any(p in v for _, v in parts)}
        n.patterns = {**new, **n.patterns}

    def mesh_shell(self, name: str, n1: int, n2: int) -> List[str]:
        m = self.model
        sh = m.shells[name]
        pts = [m.nodes[x].xyz for x in sh.nodes]
        corners = [m.nodes[x].patterns for x in sh.nodes]
        del m.shells[name]
        pressures = {cname: [l for l in lc.shell_pressure if l.shell == name] for cname, lc in m.load_cases.items()}
        for lc in m.load_cases.values():
            lc.shell_pressure = [l for l in lc.shell_pressure if l.shell != name]
        loads = {cname: [l for l in lc.shell if l.shell == name]
                 for cname, lc in m.load_cases.items()}
        for lc in m.load_cases.values():
            lc.shell = [l for l in lc.shell if l.shell != name]
        warm = {cname: [l for l in lc.shell_temperature if l.shell == name]
                for cname, lc in m.load_cases.items()}
        for lc in m.load_cases.values():
            lc.shell_temperature = [l for l in lc.shell_temperature if l.shell != name]
        springs = [x for x in m.area_springs if x.shell == name]
        m.area_springs = [x for x in m.area_springs if x.shell != name]
        new = self.add_shell(pts, sh.section, n1, n2)
        for nn in new:
            m.shells[nn].modifiers, m.shells[nn].angle = sh.modifiers, sh.angle
        for x in springs:
            for nn in new:
                c = copy.copy(x)
                c.shell = nn
                m.area_springs.append(c)
        for cname, ls in loads.items():
            for l in ls:
                for nn in new:
                    c = copy.copy(l)
                    c.shell = nn
                    m.load_cases[cname].shell.append(c)
        for cname, ls in pressures.items():
            m.load_cases[cname].shell_pressure += [replace(l, shell=nn) for l in ls for nn in new]
        if any(corners):            # bilinear between the corners, so the resultant of the pressure stays the same
            P = np.array(pts)
            for i in range(n1 + 1):
                for j in range(n2 + 1):
                    a, b = i / n1, j / n2
                    N = ((1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b)
                    n = m.find_node(*(np.array(N) @ P), tol=self.tolerance)
                    if n is not None:
                        self._inherit_patterns(n, list(zip(N, corners)))
        for cname, ls in warm.items():
            m.load_cases[cname].shell_temperature += [replace(l, shell=nn) for l in ls for nn in new]
        self._group_replace("shells", name, new)
        self.selection.discard(("shell", name))
        return new

    def mesh_shell_to_size(self, name: str, size: float) -> List[str]:
        """Divide a shell into elements not longer than size along each edge."""
        m = self.model
        n1, n2 = divisions([m.nodes[x].xyz for x in m.shells[name].nodes], size)
        return self.mesh_shell(name, n1, n2) if n1 * n2 > 1 else [name]

    def set_pattern(self, pattern: str, nodes: Iterable[str], a: float, b: float, c: float, d: float,
                    restriction: str = "none", add: bool = False) -> List[str]:
        """Model.set_pattern_values; returns the shells that the zero line of the restriction crosses. Their pressure is
        too large (or too small), because it is bilinear between the corners."""
        m, nodes = self.model, set(nodes)
        m.set_pattern_values(pattern, natsorted(nodes), a, b, c, d, restriction, add)
        if restriction == "none":
            return []
        X = {n: a * m.nodes[n].x + b * m.nodes[n].y + c * m.nodes[n].z + d for n in nodes}
        tol = 1e-9 * max(map(abs, X.values()), default=0.0)
        return [s.name for s in m.shells.values() if set(s.nodes) <= nodes
                and min(X[n] for n in s.nodes) < -tol and max(X[n] for n in s.nodes) > tol]

    # --- springs on frames / shells --------------------------------------------
    def set_line_springs(self, frames: Iterable[str], stiffness: Dict[str, float]) -> None:
        """Replace the line springs of the frames: stiffness {direction: value}, 0 = none."""
        frames = set(frames)
        m = self.model
        m.line_springs = [x for x in m.line_springs if x.frame not in frames]
        for f in natsorted(frames):
            for d, k in stiffness.items():
                if k:
                    m.add_line_spring(f, d, k)

    def set_area_springs(self, shells: Iterable[str], stiffness: Dict[str, float]) -> None:
        """Replace the area springs of the shells: stiffness {direction: value}, 0 = none."""
        shells = set(shells)
        m = self.model
        m.area_springs = [x for x in m.area_springs if x.shell not in shells]
        for s in natsorted(shells):
            for d, k in stiffness.items():
                if k:
                    m.add_area_spring(s, d, k)

    def set_one_joint_links(self, nodes: Iterable[str], prop: Optional[str],
                            angle: float = 0.0) -> List[str]:
        """Replace the one-joint (grounded) links of the nodes by one link of property prop
        (prop None: only remove them). Returns the new link names."""
        m = self.model
        nodes = set(nodes)
        gone = {k for k, lk in m.links.items() if lk.node_j is None and lk.node_i in nodes}
        for name in gone:
            del m.links[name]
        self._group_remove("links", gone)
        new = []
        if prop is not None:
            for n in natsorted(nodes):
                name = self.next_name("K", m.links)
                m.add_link(name, n, None, prop, angle)
                new.append(name)
        return new

    def add_link_between(self, node_i: str, node_j: str, prop: str, angle: float = 0.0) -> str:
        """Two-joint link node_i -> node_j. Returns its name."""
        name = self.next_name("K", self.model.links)
        self.model.add_link(name, node_i, node_j, prop, angle)
        return name

    def link_property_users(self, name: str) -> int:
        return sum(1 for lk in self.model.links.values() if lk.prop == name)

    def rename_link_property(self, old: str, new: str) -> None:
        m = self.model
        p = m.link_properties.pop(old)
        p.name = new
        m.link_properties[new] = p
        for lk in m.links.values():
            if lk.prop == old:
                lk.prop = new

    def set_modifiers(self, frames: Iterable[str], modifiers: Sequence[float]) -> None:
        """Replace the property modifiers of the frames (A, As2, As3, J, I2, I3, mass, weight)."""
        for f in frames:
            self.model.set_frame_modifiers(f, modifiers)

    def set_end_offsets(self, frames: Sequence[str], offset_i: Optional[float], offset_j: Optional[float],
                        rigid_zone: float) -> str:
        """End offsets of the frames; None, None: lengths from the connected sections. Returns a message."""
        unknown: List[str] = []
        if offset_i is None or offset_j is None:
            lengths, unknown = from_sections(self.model, frames)
        else:
            lengths = {f: (offset_i, offset_j) for f in frames}
        for f, (a, b) in lengths.items():
            self.model.set_end_offsets(f, a, b, rigid_zone if a or b else 0.0)
        n = sum(self.model.frames[f].has_offsets for f in lengths)
        out = f"{n} of {len(lengths)} frames have end offsets"
        if unknown:
            out += (f". Not used, because their sections have no dimensions: {', '.join(natsorted(unknown)[:10])}" +
                    (f" and {len(unknown) - 10} more" if len(unknown) > 10 else ""))
        return out

    def set_settlements(self, case: str, nodes: Iterable[str], values: Sequence[float],
                        option: str = "replace") -> None:
        """Support settlements of nodes in one load case. option: "add" to the existing values,
        "replace" them or "delete" them. A value on a free degree of freedom raises ValueError."""
        if option not in ("add", "replace", "delete"):
            raise ValueError(f"Support settlement: option '{option}' is not add, replace or delete")
        nodes = list(nodes)
        lc = self.model.load_cases[case]
        if option != "add":
            lc.ground = [g for g in lc.ground if g.node not in nodes]
        if option != "delete" and any(values):
            for n in nodes:
                self.model.add_ground_displacement(case, n, *values)

    def springs_of(self, kind: str, name: str) -> Dict[str, float]:
        """Current spring stiffness by direction of a frame ("frame") or shell ("shell")."""
        out: Dict[str, float] = {}
        items = self.model.line_springs if kind == "frame" else self.model.area_springs
        for x in items:
            if (x.frame if kind == "frame" else x.shell) == name:
                out[x.direction] = out.get(x.direction, 0.0) + x.stiffness
        return out

    # --- rename definitions (update every reference) -------------------------
    def rename_material(self, old: str, new: str) -> None:
        m = self.model
        mat = m.materials.pop(old)
        mat.name = new
        m.materials[new] = mat
        for s in list(m.sections.values()) + list(m.shell_sections.values()):
            if s.material == old:
                s.material = new

    def rename_section(self, old: str, new: str) -> None:
        m = self.model
        table = m.nonprismatic if old in m.nonprismatic else m.sections
        s = table.pop(old)
        s.name = new
        table[new] = s
        for v in m.nonprismatic.values():
            for x in v.segments:
                x.start, x.end = (new if n == old else n for n in (x.start, x.end))
        if old in self.section_shapes:
            self.section_shapes[new] = self.section_shapes.pop(old)
        for f in m.frames.values():
            if f.section == old:
                f.section = new

    def rename_shell_section(self, old: str, new: str) -> None:
        m = self.model
        s = m.shell_sections.pop(old)
        s.name = new
        m.shell_sections[new] = s
        for sh in m.shells.values():
            if sh.section == old:
                sh.section = new

    def rename_case(self, old: str, new: str) -> None:
        m = self.model
        table = next(t for t in (m.load_cases, m.spectrum_cases, m.combinations) if old in t)
        obj = table.pop(old)
        obj.name = new
        table[new] = obj
        for c in m.combinations.values():
            if old in c.factors:
                c.factors = {(new if k == old else k): v for k, v in c.factors.items()}
        for lc in m.load_cases.values():
            if lc.initial_case == old:
                lc.initial_case = new
        m.mass_source.loads = {(new if k == old else k): v for k, v in m.mass_source.loads.items()}
        if old in self.not_run:
            self.not_run = self.not_run - {old} | {new}

    def rename_cases(self, names: Dict[str, str]) -> None:
        """Rename several cases at once: {old: new}. Two cases may swap their names, so each one gets a name that nothing has first."""
        m, moves = self.model, [(old, new) for old, new in names.items() if old != new]
        taken = {*m.load_cases, *m.spectrum_cases, *m.combinations, *names.values()}
        steps = []
        for k, (old, new) in enumerate(moves):
            free = f"{k}"
            while free in taken:
                free += "'"
            taken.add(free)
            steps.append((free, new))
            self.rename_case(old, free)
        for free, new in steps:
            self.rename_case(free, new)

    def material_users(self, name: str) -> List[str]:
        m = self.model
        return [s.name for s in list(m.sections.values()) + list(m.shell_sections.values())
                if s.material == name]

    def section_users(self, name: str) -> int:
        return sum(1 for f in self.model.frames.values() if f.section == name)

    def new_section_name(self, stem: str) -> str:
        k = 1
        while f"{stem}{k}" in self.model.frame_sections():
            k += 1
        return f"{stem}{k}"

    def varying_users(self, name: str) -> List[str]:
        """Sections that vary along the frame and use this section."""
        return [s.name for s in self.model.nonprismatic.values() if name in s.used()]

    def shell_section_users(self, name: str) -> int:
        return sum(1 for s in self.model.shells.values() if s.section == name)

    def case_users(self, name: str) -> List[str]:
        """Combinations with this case or combination, and the mass source."""
        return ([c.name for c in self.model.combinations.values() if name in c.factors]
                + (["Mass Source"] if name in self.model.mass_source.loads else []))

    def rename_spectrum(self, old: str, new: str) -> None:
        m = self.model
        s = m.spectra.pop(old)
        s.name = new
        m.spectra[new] = s
        for c in m.spectrum_cases.values():
            c.spectra = {d: (new if n == old else n, f) for d, (n, f) in c.spectra.items()}

    def spectrum_users(self, name: str) -> List[str]:
        return [c.name for c in self.model.spectrum_cases.values() if name in (n for n, _ in c.spectra.values())]

    # --- analysis -------------------------------------------------------------
    def cases_to_run(self) -> List[str]:
        return [c for c in (*self.model.load_cases, *self.model.spectrum_cases) if c not in self.not_run]

    def run_analysis(self, cases: Optional[Iterable[str]] = None) -> Analysis:
        """Run the load and response spectrum cases (default all). Results of an earlier run are replaced."""
        orphans = self.orphan_nodes()
        if orphans:
            with self.edit("Delete unused nodes"):
                self.prune()
        self.clear_results()
        analysis = Analysis(self.model)
        every = [*self.model.load_cases, *self.model.spectrum_cases]
        cases = every if cases is None else list(cases)
        try:
            analysis.run(cases, modal=self.run_modes)
        except Exception:
            self.case_status = {c: NOT_FINISHED for c in cases}
            raise
        self.analysis = analysis
        self.case_status = {c: FINISHED for c in every if c in analysis.results or c in analysis.spectral}
        self.notify("results")
        return self.analysis

    @property
    def design(self) -> Optional[DesignReport]:
        """Member checks of the current analysis; None as soon as the model or the analysis changes,
        so old checks can never be shown for a changed model."""
        if self._design is None or self.analysis is None or self._design[0] is not self.analysis:
            return None
        return self._design[1]

    def run_design(self, frames: Optional[Sequence[str]] = None) -> DesignReport:
        """Check the frames (None: all). Frames checked before are not kept in the report."""
        if self.analysis is None:
            raise RuntimeError("Analysis has not been run")
        self._design = None
        self._design = (self.analysis, run_checks(self.analysis, self.design_settings, frames))
        self.notify("design")
        return self._design[1]

    def set_project(self, info) -> None:
        """Texts of the title block: results stay valid, so this is not an edit of the model."""
        self.model.project = info
        self.dirty = True

    def set_design_settings(self, settings: DesignSettings) -> None:
        """New settings: checks made with the old ones are dropped."""
        if settings != self.design_settings:
            self.design_settings = settings
            self._design = None
            self.dirty = True
            self.notify("design")

    def result_cases(self) -> List[str]:
        if self.analysis is None:
            return []
        a = self.analysis
        return [c for c in (*self.model.load_cases, *self.model.spectrum_cases, *self.model.combinations)
                if c in a.results or a.has_range(c)]

    def mode_cases(self) -> List[str]:
        """Names of the modes of the free vibration, for the display of their shapes."""
        if self.analysis is None or self.analysis.modal is None:
            return []
        return [mode_name(k + 1) for k in range(len(self.analysis.modal.omega))]

    def is_envelope(self, case: str) -> bool:
        """True if the results are (max, min) pairs: envelopes, response spectrum cases and combinations with one."""
        return self.analysis is not None and self.analysis.has_range(case)


def _natkey(s: str):
    import re
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def natsorted(items: Iterable[str]) -> List[str]:
    return sorted(items, key=_natkey)


def grid_from_model(model: Model, max_lines: int = 30) -> Grid:
    """Build a grid from node coordinates (when opening a model without a grid)."""
    if not model.nodes:
        return Grid()
    P = np.array([n.xyz for n in model.nodes.values()])
    vals = []
    for k in range(3):
        u = np.unique(np.round(P[:, k], 6))
        if len(u) > max_lines:
            u = np.array([u.min(), u.max()])
        vals.append([float(v) for v in u])
    g = Grid(*vals)
    g.normalize()
    return g
