"""Model view window (PyVista embedded in Qt).

Mouse controls like familiar structural software:
- Left button: click to select / deselect; drag to select with a box
  (drag to the right: select objects fully inside the box; drag to the left: also select objects crossing it).
- Wheel: zoom in / out.  Hold middle button: pan.
- Hold right button (or Shift + middle button) and drag: rotate the 3D view. With "Rotate 3D View" the left button does it
  too, with Z upright.
- Right click: show object information; while drawing, finish the current line.
"""
from __future__ import annotations

import time
from dataclasses import replace
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pyvista as pv
import vtk
from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter
from PySide6.QtWidgets import QToolTip
from pyvistaqt import QtInteractor

from ..assistant.editing import WAITING
from ..model import Model
from ..shell import shell_local_axes
from .design_data import unit_labels
from . import colors as CO
from .design_results import band_set, legend, member_band, member_label
from .preferences import FRAME_LINE, diagram_sign, length_factor, readable
from .display import DisplayOptions, frame_assign_text, shell_assign_text
from .document import Document, Grid
from .drawing_tools import measure
from .load_display import LoadDisplay
from .load_drawing import LoadDrawing
from .geometry import frame_solids, rectangle, release_marks, shell_slab, shrink_points, turntable
from . import named_views as NV
from . import snapping as SN
from .result_display import (BANDS, DeformedOptions, FrameOptions, ShellOptions, frame_text, frame_values, shell_corner_values,
                             shells_with_other_axes)
from .results import diagram_position, frame_axes, frame_deflection
from ..stresses import NOT_LINEAR

SECTION_COLORS = ["#2F5D8A", "#C0392B", "#1E8C7E", "#8E44AD", "#D35400", "#2C3E50",
                  "#16A085", "#7F8C8D", "#B9770E", "#1F618D"]
SHELL_COLORS = ["#9ec5e8", "#a8dcc8", "#f3c9a0", "#d4b8e3", "#e8e29e", "#c8c8c8"]
PROPOSAL_COLORS = {"Add": "#00A63E", "Change": "#F08C00", "Delete": "#9C27B0"}     # beams are drawn in red
PLANE_COLOR = "#0097A7"

VIEW_NAMES = {"3D": "3D View", "XY": "Plan", "XZ": "Elevation", "YZ": "Elevation"}


def _find_font() -> Optional[str]:
    """A font with full accented-character coverage for text in the view window (VTK)."""
    import os
    cands = [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
             r"C:\Windows\Fonts\tahoma.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/dejavu/DejaVuSans.ttf",
             "/System/Library/Fonts/Supplemental/Arial.ttf"]
    for c in cands:
        if os.path.exists(c):
            return c
    return None


FONT_FILE = _find_font()


def _vtk_to_np(m: vtk.vtkMatrix4x4) -> np.ndarray:
    return np.array([[m.GetElement(i, j) for j in range(4)] for i in range(4)])


def _seg_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = float(np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(a + t * ab - p))


def _in_poly(p, poly: np.ndarray) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                inside = not inside
    return inside


def _fmt(v: float) -> str:
    a = abs(v)
    if a == 0:
        return "0"
    if a >= 1000 or a < 0.01:
        return f"{v:.3g}"
    return f"{v:.2f}"


# drawing by clicking nodes / grid intersections / points on frames
SNAP_MODES = ("frame", "shell", "rect_shell", "poly_shell", "node", "link1", "link2", "measure")
CELL_MODES = ("quick_shell", "quick_beam", "quick_brace")       # a click draws in a grid cell
BAND_MODES = ("select", "zoom", "quick_frame", *CELL_MODES)     # a box can be dragged
NODE_SIZE, NODE_SIZE_MANY = 9, 7    # pixels; the smaller one in views with 150 nodes or more
SNAP_COLOR, SNAP_RING = (0.9, 0.0, 0.0), 11 / 3     # circle at the point that a click takes; its radius in pixels
SNAP_TEXT = 8               # pixels from the point to its name, to the right and up
WHEEL_PAUSE = 0.8           # seconds; quicker turns of the wheel are one zoom for Previous Zoom


class ModelView(QtInteractor):
    """One model view window. Several windows can be open at once."""

    activated = Signal(object)
    status = Signal(str)
    info_requested = Signal(str, str)  # (kind, name)
    pick_point = Signal(object)  # point clicked while drawing

    def __init__(self, parent, main):
        super().__init__(parent)
        self.main = main
        self.doc: Optional[Document] = None
        self.view = "3D"
        self.level = 0
        self.display = "model"
        self.disp_case: Optional[str] = None
        self.deformed = DeformedOptions()
        self.forces = FrameOptions()
        self.loads = LoadDisplay()
        self.shell = ShellOptions()
        self._moving: List[Tuple[pv.PolyData, np.ndarray, np.ndarray]] = []     # deformed shape: mesh, points at rest, displacements
        self._phase = 0
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._next_picture)
        self.opts = DisplayOptions(color_by="sections")
        self.mode = "select"
        self.active = False
        self.hidden: Set[Tuple[str, str]] = set()       # objects removed from this window
        self.limits: Optional[NV.Limits] = None         # View > Set Limits
        self._zooms: List[NV.Camera] = []               # for Previous Zoom, the last one at the end
        self._wheel_time = 0.0
        self._drag: Optional[str] = None                # node that Reshape is moving
        self._drag_frames: Set[str] = set()             # frames that move with it
        self._drag_lines: List[np.ndarray] = []         # the other ends of the lines that move with it
        self._draw_pts: List[np.ndarray] = []
        self._press = None
        self._right_press = None
        self._rotating = False
        self._turning = None            # last mouse position while the left button turns the view
        self._band_actor = None
        self._band_mode = None
        self._pick_nodes: List[Tuple[str, np.ndarray]] = []
        self._pick_frames: List[Tuple[str, np.ndarray]] = []
        self._pick_shells: List[Tuple[str, np.ndarray]] = []
        # links: two points (i, j); a one-joint link is drawn as a short leg below its joint
        self._pick_links: List[Tuple[str, np.ndarray]] = []
        self._snap_pts = np.zeros((0, 3))
        self._snap_names: List[str] = []
        self._grid_segs: List[Tuple[np.ndarray, np.ndarray]] = []
        self._bays: List[np.ndarray] = []
        self._temp_key = None           # what _update_temp has drawn; None = nothing
        self._sel_actors: List = []
        self._camera_set = False
        self._last_scale = 1.0
        self._last_force_scale = 1.0
        self._background = ""
        self._apply_background()
        try:
            self.enable_anti_aliasing("msaa")
        except Exception:
            pass
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(200, 150)

    # label toggles of the View menu, kept as attributes over the display options
    @property
    def show_node_labels(self) -> bool:
        return self.opts.joint_labels

    @show_node_labels.setter
    def show_node_labels(self, v: bool) -> None:
        self.opts.joint_labels = bool(v)

    @property
    def show_frame_labels(self) -> bool:
        return self.opts.frame_labels

    @show_frame_labels.setter
    def show_frame_labels(self, v: bool) -> None:
        self.opts.frame_labels = self.opts.link_labels = bool(v)

    @property
    def show_shell_labels(self) -> bool:
        return self.opts.shell_labels

    @show_shell_labels.setter
    def show_shell_labels(self, v: bool) -> None:
        self.opts.shell_labels = bool(v)

    # ------------------------------------------------------------------ text font
    def _apply_background(self) -> None:
        """Colours of the preferences; "White Background, Black Objects" of the display options comes first."""
        bottom, top = self.main.prefs.view_background()
        if self.opts.color_by == "white":
            bottom = top = "#FFFFFF"
        if (bottom, top) != self._background:
            self._background = (bottom, top)
            self.set_background(bottom, top=top)
            self._axes_color = None
        self._take_colors()
        axes = self.paint("axes")
        if axes != self._axes_color:
            self._axes_color = axes
            self.add_axes(interactive=False, line_width=2, color=axes, xlabel="X", ylabel="Y", zlabel="Z")

    def _take_colors(self) -> None:
        self._colors = c = self.main.prefs.color_set()
        # colours that are drawn as they are: the user has chosen them, or they are ready for the background already
        self._final = {c[e.key].upper() for e in CO.OUTPUT if e.key in c.changes}
        self._bands = band_set(c)

    def ink(self, color: str) -> str:
        """The colour as it must be drawn on the background."""
        return color if color.upper() in self._final else readable(color, self._background[0])

    def _finish(self, color: str, chosen: bool = False) -> str:
        """Colour of an object: readable on the background unless the user has chosen it, then with the darkness of the colours."""
        color = CO.darker(color if chosen else readable(color, self._background[0]), self._colors["darkness"])
        self._final.add(color.upper())
        return color

    def paint(self, key: str) -> str:
        """A display colour of Options > Set Display Colors, ready to draw. Edges lie on their object, not on the background."""
        return self._finish(self._colors[key], key in self._colors.changes or key.endswith("_edges"))

    def _opacity(self, key: str) -> float:
        return 1.0 - self._colors[f"{key}_transparency"]

    def _contour_colors(self, key: str, continuous: bool):
        name, colors = self._colors.color_map(key)
        if name:
            return name
        from matplotlib.colors import LinearSegmentedColormap, ListedColormap
        return LinearSegmentedColormap.from_list(key, colors) if continuous else ListedColormap(colors)

    def _font(self, size: float) -> int:
        return self.main.prefs.font(size)

    def _text_color(self, color: str) -> str:
        """All texts without a box take the colour of the user, if one is chosen."""
        return self._colors["text"] or self.ink(color)

    def add_mesh(self, mesh, *args, **kw):
        if isinstance(kw.get("color"), str):
            kw["color"] = self.ink(kw["color"])
        if "line_width" in kw:
            kw["line_width"] *= self.main.prefs.screen_line / FRAME_LINE
        return super().add_mesh(mesh, *args, **kw)

    def add_text(self, text, *args, **kw):
        kw["font_size"] = self._font(kw.get("font_size", 18))
        kw["color"] = self._text_color(kw.get("color", "#000000"))
        if FONT_FILE and not kw.get("font_file"):
            kw["font_file"] = FONT_FILE
        return super().add_text(text, *args, **kw)

    def add_point_labels(self, points, labels, *args, **kw):
        kw["font_size"] = self._font(kw.get("font_size", 12))
        if kw.get("shape") is None:             # labels in a box have a white background of their own
            kw["text_color"] = self._text_color(kw.get("text_color", "#000000"))
        if FONT_FILE and not kw.get("font_file"):
            kw["font_file"] = FONT_FILE
        return super().add_point_labels(points, labels, *args, **kw)

    def _fix_bar_fonts(self) -> None:
        if not FONT_FILE:
            return
        for bar in self.scalar_bars.values():
            for tp in (bar.GetTitleTextProperty(), bar.GetLabelTextProperty()):
                tp.SetFontFamily(vtk.VTK_FONT_FILE)
                tp.SetFontFile(FONT_FILE)

    # ------------------------------------------------------------------ helpers
    def set_document(self, doc: Document) -> None:
        self.doc = doc
        self.view = "3D" if self.view == "3D" else self.view
        self.level = min(self.level, self._n_levels() - 1)
        self.display = "model"
        self.loads = LoadDisplay()          # directions and faces of the loads of the other model
        self.hidden = set()
        self.limits = None
        self._zooms = []
        self._camera_set = False
        self.rebuild()

    def _axis(self) -> Optional[int]:
        return {"XY": 2, "XZ": 1, "YZ": 0}.get(self.view)

    def _levels(self) -> List[float]:
        g = self.doc.grid
        return {"XY": g.z, "XZ": g.y, "YZ": g.x}.get(self.view, [0.0])

    def _level_labels(self) -> List[str]:
        g = self.doc.grid
        return {"XY": g.z_labels, "XZ": g.y_labels, "YZ": g.x_labels}.get(self.view, [""])

    def _n_levels(self) -> int:
        return max(1, len(self._levels())) if self.doc else 1

    def level_value(self) -> float:
        lv = self._levels()
        return lv[min(self.level, len(lv) - 1)] if lv else 0.0

    def _tol(self) -> float:
        return 1e-6 * self.doc.size()

    def _in_view(self, P: np.ndarray, objects: bool = False) -> np.ndarray:
        """Bool array: which points lie in the plane being viewed. Objects may lie as far from it as the preferences allow."""
        P = np.atleast_2d(P)
        ax = self._axis()
        if ax is None:
            return np.ones(len(P), bool)
        cut = self.main.prefs.cutting_plane * self._per_metre() if objects else 0.0
        return np.abs(P[:, ax] - self.level_value()) <= max(cut * (1.0 + 1e-9), self._tol() * 10)

    def _per_metre(self) -> float:
        return length_factor(unit_labels(self.doc.model)["length"])

    def _shown(self, P: np.ndarray) -> np.ndarray:
        """Which points lie in the plane being viewed and within the limits of this window."""
        return self._in_view(P, True) & NV.inside(self.limits, P, 10 * self._tol())

    def outside_limits(self) -> Set[Tuple[str, str]]:
        """Objects of the model that the limits of this window leave out."""
        if self.limits is None:
            return set()
        m = self.doc.model
        objs = [(k, n) for k, t in (("node", m.nodes), ("frame", m.frames), ("shell", m.shells), ("link", m.links)) for n in t]
        return {o for o in objs if not NV.inside(self.limits, self.doc.points_of([o]), 10 * self._tol()).all()}

    def set_view(self, view: str, level: Optional[int] = None) -> None:
        self.view = view
        if level is not None:
            self.level = level
        elif view != "3D":
            # in 3D pick the elevation with the most nodes; default is the top level with elements
            self.level = min(self.level, self._n_levels() - 1)
            if view == "XY" and self.level == 0 and self._n_levels() > 1:
                self.level = 1
        self._camera_set = False
        self._zooms = []
        self.cancel_draw()
        self.rebuild()
        self.main.update_planes()

    def move_level(self, step: int) -> None:
        if self.view == "3D":
            return
        n = self._n_levels()
        self.level = max(0, min(n - 1, self.level + step))
        self.rebuild()
        self.main.update_planes()

    def stay_at(self, value: float) -> None:
        """New grid lines have shifted the numbers of the others: show the plane at this coordinate again."""
        if self.view != "3D" and self.level_value() != value and value in self._levels():
            self.level = self._levels().index(value)
            self.rebuild()
            self.main.update_planes()

    def title_text(self) -> str:
        if self.view == "3D":
            t = "3D View"
        else:
            ax = {"XY": "Z", "XZ": "Y", "YZ": "X"}[self.view]
            lab = self._level_labels()[min(self.level, len(self._level_labels()) - 1)]
            t = f"{VIEW_NAMES[self.view]} {self.view}  {ax} = {self.level_value():g}  (axis {lab})"
        d = {"model": "", "deformed": "Deformed shape", "forces": "Frame stresses" if self.forces.stress else "Frame forces",
             "shell": "Shell stresses" if self.shell.stress else "Shell forces", "reactions": "Reactions", "loads": "Loads",
             "design": "Design ratios"}[self.display]
        if d:
            t += f"   |   {d}"
            if self.display == "design":
                t += f": {self.doc.design.code}" if self.doc.design is not None else ""
            elif self.disp_case:
                t += f": {self.disp_case}"
                if self.display == "deformed" and self.disp_case in self.doc.mode_cases():
                    t += f", T = {self.doc.analysis.modal.periods[self.doc.mode_cases().index(self.disp_case)]:.4g} s"
            if self.display == "forces":
                t += f"  ({self.forces.title()}, {self.forces.unit(self.doc.model)})"
            elif self.display == "shell":
                t += f"  ({self.shell.title()}, {self.shell.unit(self.doc.model)})"
            elif self.display == "loads" and self.loads.title():
                t += f"  ({self.loads.title()})"
            elif self.display == "deformed":
                t += f"  (scale x{self._last_scale:.3g})"
        if self.hidden or self.limits is not None:
            t += "   |   Part of the model"
        return t

    # ------------------------------------------------------------------ build scene
    def picture(self) -> QImage:
        """The view as it is on the screen, pixel by pixel. (An enlarged picture loses labels: VTK draws it in tiles.)
        """
        if self._drag is None:
            self._update_temp(None)         # without the mark at the mouse
        a = np.ascontiguousarray(self.screenshot(return_img=True, scale=1)[:, :, :3])
        h, w = a.shape[:2]
        return QImage(a.data, w, h, 3 * w, QImage.Format_RGB888).copy()  # copy: the array is released here

    def print_image(self) -> QImage:
        """The view on a white background, whatever the theme: for paper, with the colours and lines of the printer."""
        prefs = self.main.prefs
        self.main.prefs = prefs.for_printer()
        try:
            self.rebuild()
            image = self.picture()
            return image if prefs.print_in_color else image.convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_RGB888)
        finally:
            self.main.prefs = prefs
            self.rebuild()

    def rebuild(self, keep_camera: bool = True) -> None:
        if self.doc is None:
            return
        cam = self.camera_position if (self._camera_set and keep_camera) else None
        self.clear_actors()
        self._sel_actors = []
        self._temp_key = None
        self.draw_error: Optional[Exception] = None
        doc, m = self.doc, self.doc.model
        self._apply_background()
        self._diagrams = []
        QToolTip.hideText()
        size = doc.size()
        self._gs = 0.022 * size * self.main.prefs.symbol_percent / 100.0
        if self.display != "model" and (doc.analysis is None and self.display != "loads"):
            self.display = "model"
        if self.display == "design" and doc.design is None:
            self.display = "model"

        self.hidden = {o for o in self.hidden if doc.exists(o)}
        if self.opts.grid:
            self._draw_grid()
        self._collect_pick()
        faded = self.display in ("deformed", "forces", "reactions")
        self._moving = []
        if self.display == "deformed" and doc.analysis is not None:
            shadow = self.deformed.shadow
        else:
            shadow = True
            self.animate(False)
        if shadow:
            self._draw_frames(faded)
            if not (self.display == "shell" and self.shell.deformed):
                self._draw_shells(faded or self.display in ("shell", "design", "loads"))
            self._draw_links(faded)
            self._draw_nodes(faded)
        self._draw_supports()
        self._draw_assigns()
        try:
            if self.display == "deformed":
                self._draw_deformed()
            elif self.display == "forces":
                self._draw_forces()
            elif self.display == "shell":
                self._draw_shell_contour()
            elif self.display == "reactions":
                self._draw_reactions()
            elif self.display == "loads":
                self._draw_loads()
            elif self.display == "design":
                self._draw_design_labels()
        except Exception as exc:  # show the error instead of breaking the window
            self.draw_error = exc
            self.add_text(f"Could not draw: {exc}", position="lower_left", font_size=9,
                          color="red")
        self._draw_labels()
        self.update_planes(render=False)
        self.update_selection(render=False)
        self.update_proposal(render=False)
        self.add_text(self.title_text(), position="upper_left", font_size=9, color="#203040",
                      name="title")
        self._fix_bar_fonts()
        if cam is not None:
            self.camera_position = cam
        else:
            self._reset_camera()
        self.render()

    def _reset_camera(self) -> None:
        lo, hi = self.shown_bounds()
        if self.view != "3D":
            ax = self._axis()
            lo = lo.copy(); hi = hi.copy()
            lo[ax] = hi[ax] = self.level_value()
        c = (lo + hi) / 2
        d = max(float(np.linalg.norm(hi - lo)), 1.0) * 2.0
        if self.view == "3D":
            self.disable_parallel_projection()
            self.camera_position = [tuple(c + np.array([1.0, -1.4, 0.9]) * d / 1.6), tuple(c),
                                    (0, 0, 1)]
        else:
            self.enable_parallel_projection()
            if self.view == "XY":
                self.camera_position = [tuple(c + [0, 0, d]), tuple(c), (0, 1, 0)]
            elif self.view == "XZ":
                self.camera_position = [tuple(c - np.array([0, d, 0])), tuple(c), (0, 0, 1)]
            else:
                self.camera_position = [tuple(c + np.array([d, 0, 0])), tuple(c), (0, 0, 1)]
        self.reset_camera()
        self.camera.zoom(0.95 if self.view == "3D" else 1.0)
        self._camera_set = True

    def shown_bounds(self) -> Tuple[np.ndarray, np.ndarray]:
        """Corners of the model and the grid, cut at the limits of this window."""
        lo, hi = self.doc.bounds()
        if self.limits is not None:
            L = np.array(self.limits)
            a, b = np.maximum(lo, L[:, 0]), np.minimum(hi, L[:, 1])
            if (a <= b).all():
                return a, b
        return lo, hi

    # camera: saved views, previous zoom
    def camera_state(self) -> NV.Camera:
        c = self.renderer.GetActiveCamera()
        return NV.Camera(c.GetPosition(), c.GetFocalPoint(), c.GetViewUp(), bool(c.GetParallelProjection()),
                         c.GetParallelScale(), c.GetViewAngle())

    def set_camera_state(self, state: NV.Camera) -> None:
        c = self.renderer.GetActiveCamera()
        c.SetParallelProjection(state.parallel)
        c.SetPosition(*state.position)
        c.SetFocalPoint(*state.focus)
        c.SetViewUp(*state.up)
        c.SetParallelScale(state.scale)
        c.SetViewAngle(state.angle)
        self._camera_set = True
        self.renderer.ResetCameraClippingRange()
        self.render()

    def _remember_zoom(self) -> None:
        self._zooms = self._zooms[-29:] + [self.camera_state()]

    def previous_zoom(self) -> bool:
        """Back to the view before the last zoom. False if there was none since the view was chosen."""
        if not self._zooms:
            return False
        self.set_camera_state(self._zooms.pop())
        return True

    def saved_view(self, name: str) -> NV.NamedView:
        units = self.doc.model.units
        return NV.NamedView(name, self.view, self.camera_state(), None if self.view == "3D" else self.level_value(), self.limits,
                            replace(self.opts), units.split("-")[1] if units else None)

    def show_saved_view(self, saved: NV.NamedView) -> None:
        units = self.doc.model.units
        v = saved.in_unit(units.split("-")[1] if units else None)
        level = self.level
        if v.level is not None:
            lines = {"XY": self.doc.grid.z, "XZ": self.doc.grid.y, "YZ": self.doc.grid.x}[v.view]
            level = int(np.argmin(np.abs(np.array(lines) - v.level)))
            if abs(lines[level] - v.level) > max(self.doc.tolerance, 10 * self._tol()):
                axis = {"XY": "Z", "XZ": "Y", "YZ": "X"}[v.view]
                raise ValueError(f"The view '{v.name}' lies at {axis} = {v.level:g}, where the grid has no line any more")
        self.opts, self.limits, self.hidden = replace(v.options), v.limits, set()
        self.set_view(v.view, level)
        self.set_camera_state(v.camera)

    def lengths_converted(self, factor: float) -> None:
        """The units of the model have changed: every coordinate is multiplied by factor."""
        self.limits = NV.scaled(self.limits, factor)

    def zoom_all(self) -> None:
        self._remember_zoom()
        self._camera_set = False
        self.rebuild()

    def look_at(self, P: np.ndarray) -> None:
        """Bring points to the middle of the window, large enough to see. The 3D view if they are not in this plane."""
        if not len(P):
            return
        if not self._in_view(P, True).all():
            self.set_view("3D")
        self._remember_zoom()
        lo, hi = P.min(0), P.max(0)
        half = max(1.5 * float(np.linalg.norm(hi - lo)), 0.15 * self.doc.size()) / 2.0
        c = (lo + hi) / 2.0
        self.reset_camera(bounds=[v for k in range(3) for v in (c[k] - half, c[k] + half)])
        self.render()

    TURN_DEGREES = 0.4        # per pixel

    def turn(self, dx: float, dy: float) -> None:
        """Turn the 3D view as if the mouse held the model."""
        cam = self.renderer.GetActiveCamera()
        pos, up = turntable(cam.GetPosition(), cam.GetFocalPoint(), dx * self.TURN_DEGREES, dy * self.TURN_DEGREES)
        cam.SetPosition(*pos)
        cam.SetViewUp(*up)
        self.renderer.ResetCameraClippingRange()
        self.render()

    def zoom_step(self, steps: int) -> None:
        self._remember_zoom()
        self.camera.zoom((1.0 + self.main.prefs.zoom_percent / 100.0) ** steps)
        self.render()

    def zoom_to(self, x1: float, y1: float, x2: float, y2: float) -> None:
        """Fill the window with a box on the screen (Qt coordinates)."""
        self._remember_zoom()
        w, h = self.width(), self.height()
        cam = self.renderer.GetActiveCamera()
        pos, focus, up = (np.array(v) for v in (cam.GetPosition(), cam.GetFocalPoint(), cam.GetViewUp()))
        e = (focus - pos) / np.linalg.norm(focus - pos)
        right = np.cross(e, up)
        right /= np.linalg.norm(right)
        up = np.cross(right, e)
        # move the camera sideways, so that the middle of the box comes to the middle of the window
        S = self.project(np.array([focus, focus + right, focus + up]))
        J = np.column_stack([S[1] - S[0], S[2] - S[0]])
        a, b = np.linalg.solve(J, np.array([(x1 + x2) / 2, (y1 + y2) / 2]) - S[0])
        shift = a * right + b * up
        cam.SetPosition(*(pos + shift))
        cam.SetFocalPoint(*(focus + shift))
        self.camera.zoom(min(w / max(abs(x2 - x1), 1.0), h / max(abs(y2 - y1), 1.0)))
        self.renderer.ResetCameraClippingRange()
        self.render()

    def clear_actors(self) -> None:
        for name in list(self.scalar_bars.keys()):
            self.remove_scalar_bar(name, render=False)
        for name in list(self.renderer.actors):
            self.remove_actor(name, render=False)

    def _grid(self) -> Grid:
        """The grid lines within the limits of this window."""
        g = self.doc.grid
        if self.limits is None:
            return g
        kept = {}
        for ax, (lo, hi) in zip("xyz", self.limits):
            pairs = [(v, t) for v, t in zip(getattr(g, ax), getattr(g, ax + "_labels")) if lo - self._tol() <= v <= hi + self._tol()]
            kept[ax], kept[ax + "_labels"] = [v for v, _ in pairs], [t for _, t in pairs]
        return Grid(**kept)

    def update_planes(self, render: bool = True) -> None:
        """Show Bounding Plane: in a 3D view, the planes of the plan and elevation windows."""
        for name in [n for n in self.renderer.actors if n.startswith("plane_")]:
            self.remove_actor(name, render=False)
        planes = self.main.shown_planes() if self.view == "3D" and self.doc is not None else []
        lo, hi = self.shown_bounds() if self.doc is not None else (np.zeros(3), np.zeros(3))
        room = 0.04 * float(np.linalg.norm(hi - lo))
        for k, (axis, value) in enumerate(planes):
            a, b = lo - room, hi + room
            a[axis] = b[axis] = value
            u, w = [x for x in range(3) if x != axis]
            P = np.array([a, a, b, b])
            P[1, u], P[3, u] = b[u], a[u]
            self.add_mesh(pv.PolyData(P, faces=[4, 0, 1, 2, 3]), color=PLANE_COLOR, opacity=0.08, name=f"plane_{k}", pickable=False)
            self.add_mesh(pv.PolyData(P, lines=[5, 0, 1, 2, 3, 0]), color=PLANE_COLOR, line_width=2, name=f"plane_{k}_edge",
                          pickable=False)
        if render:
            self.render()

    def _draw_grid(self) -> None:
        g = self._grid()
        if not (g.x and g.y and g.z):
            return
        lines, labels, label_pts = [], [], []
        ext = 0.06 * self.doc.size()
        if self.view == "3D":
            zs = g.z
            for z in zs:
                for x in g.x:
                    lines.append(((x, g.y[0], z), (x, g.y[-1], z)))
                for y in g.y:
                    lines.append(((g.x[0], y, z), (g.x[-1], y, z)))
            for x, lab in zip(g.x, g.x_labels):
                label_pts.append((x, g.y[0] - ext, zs[0])); labels.append(lab)
            for y, lab in zip(g.y, g.y_labels):
                label_pts.append((g.x[0] - ext, y, zs[0])); labels.append(lab)
        else:
            v = self.level_value()
            if self.view == "XY":
                A, B, la, lb = g.x, g.y, g.x_labels, g.y_labels
                mk = lambda a, b: (a, b, v)
            elif self.view == "XZ":
                A, B, la, lb = g.x, g.z, g.x_labels, g.z_labels
                mk = lambda a, b: (a, v, b)
            else:
                A, B, la, lb = g.y, g.z, g.y_labels, g.z_labels
                mk = lambda a, b: (v, a, b)
            for a, lab in zip(A, la):
                lines.append((mk(a, B[0] - ext * 0.6), mk(a, B[-1] + ext * 0.6)))
                label_pts.append(mk(a, B[-1] + ext)); labels.append(lab)
            for b, lab in zip(B, lb):
                lines.append((mk(A[0] - ext * 0.6, b), mk(A[-1] + ext * 0.6, b)))
                label_pts.append(mk(A[0] - ext, b)); labels.append(lab)
        if lines:
            pts = np.array([p for ln in lines for p in ln], float)
            cells = np.hstack([[2, 2 * i, 2 * i + 1] for i in range(len(lines))])
            self.add_mesh(pv.PolyData(pts, lines=cells), color=self.paint("guides"), line_width=1,
                          opacity=0.55 if self.view == "3D" else 0.9, name="grid", pickable=False)
        if labels:
            self.add_point_labels(np.array(label_pts, float), labels, font_size=11,
                                  text_color="#2F5D8A", shape="rounded_rect",
                                  shape_color="white", shape_opacity=0.9, show_points=False,
                                  always_visible=True, name="grid_labels", bold=True,
                                  margin=3)

    def _collect_pick(self) -> None:
        m = self.doc.model
        self._pick_nodes, self._pick_frames, self._pick_shells = [], [], []
        self._pick_links = []
        leg = 0.05 * self.doc.size()
        for name, lk in m.links.items():
            pi = np.array(m.nodes[lk.node_i].xyz)
            if lk.node_j is None:
                P = np.array([pi - [0.0, 0.0, leg], pi])
                if self._shown(pi[None, :])[0]:
                    self._pick_links.append((name, P))
            else:
                P = np.array([pi, m.nodes[lk.node_j].xyz])
                if self._shown(P).all():
                    self._pick_links.append((name, P))
        for name, n in m.nodes.items():
            p = np.array(n.xyz)
            if self._shown(p)[0]:
                self._pick_nodes.append((name, p))
        for name, f in m.frames.items():
            P = np.array([m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz])
            if self._shown(P).all():
                self._pick_frames.append((name, P))
        for name, s in m.shells.items():
            P = np.array([m.nodes[x].xyz for x in s.nodes])
            if self._shown(P).all():
                self._pick_shells.append((name, P))
        # objects hidden by the display options can neither be seen nor picked
        if not self.opts.frames_visible:
            self._pick_frames = []
        if not self.opts.shells_visible:
            self._pick_shells = []
        if not self.opts.links_visible:
            self._pick_links = []
        if self.hidden:
            for kind in ("node", "frame", "shell", "link"):
                items = getattr(self, f"_pick_{kind}s")
                setattr(self, f"_pick_{kind}s", [x for x in items if (kind, x[0]) not in self.hidden])
        self._snap_pts = None       # built when the mouse needs them
        # grid segments (quick frame drawing) and grid cells (quick shell drawing)
        g = self._grid()
        self._grid_segs, self._bays = [], []
        axes = [g.x, g.y, g.z]
        for ax in range(3):
            others = [k for k in range(3) if k != ax]
            vals = axes[ax]
            for a in axes[others[0]]:
                for b in axes[others[1]]:
                    for i in range(len(vals) - 1):
                        p1 = np.zeros(3); p2 = np.zeros(3)
                        p1[ax], p2[ax] = vals[i], vals[i + 1]
                        p1[others[0]] = p2[others[0]] = a
                        p1[others[1]] = p2[others[1]] = b
                        if self._in_view(np.array([p1, p2])).all():
                            self._grid_segs.append((p1, p2))
        if self.view != "3D":
            ax = self._axis()
            u, w = [k for k in range(3) if k != ax]
            for i in range(len(axes[u]) - 1):
                for j in range(len(axes[w]) - 1):
                    corners = []
                    for (a, b) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = np.zeros(3)
                        p[ax] = self.level_value(); p[u] = axes[u][a]; p[w] = axes[w][b]
                        corners.append(p)
                    self._bays.append(np.array(corners))

    def _section_color(self, name: str) -> str:
        keys = self.doc.model.frame_sections()
        return SECTION_COLORS[keys.index(name) % len(SECTION_COLORS)] if name in keys else "#555555"

    def _object_color(self, kind: str, name: str) -> str:
        """Colour of a frame / shell / link by the display option "View by Colors of"."""
        if self.opts.color_by == "objects" or (kind == "link" and self.opts.color_by not in ("white", "groups")):
            return self.paint({"frame": "frames", "shell": "areas", "link": "links"}[kind])
        return self._finish(self._color_by(kind, name))

    def _color_by(self, kind: str, name: str) -> str:
        m, by = self.doc.model, self.opts.color_by
        if by == "white":
            return "#202020" if kind != "shell" else "#F4F4F4"
        if by == "groups":
            groups = list(m.groups)
            own = m.groups_of(kind, name)
            return SECTION_COLORS[groups.index(own[0]) % len(SECTION_COLORS)] if own else "#A0A8B0"
        if kind == "frame":
            sec = m.frames[name].section
            if by == "materials":
                mats = list(m.materials)
                mat = m.section_material(sec)
                return SECTION_COLORS[mats.index(mat) % len(SECTION_COLORS)] if mat in mats else "#555555"
            return self._section_color(sec)
        sec = m.shells[name].section
        if by == "materials":
            mats = list(m.materials)
            mat = m.shell_sections[sec].material if sec in m.shell_sections else None
            return SHELL_COLORS[mats.index(mat) % len(SHELL_COLORS)] if mat in mats else "#cccccc"
        keys = list(m.shell_sections)
        return SHELL_COLORS[keys.index(sec) % len(SHELL_COLORS)] if sec in keys else "#cccccc"

    def _draw_frames(self, faded: bool) -> None:
        m = self.doc.model
        if not self._pick_frames:
            return
        shrink = (1.0 - self.main.prefs.shrink_percent / 100.0) / 2.0 if self.opts.shrink else 0.0
        extrude = self.opts.view_type == "extrude" and not faded
        by_col: Dict[Tuple[str, int], list] = {}
        solids: Dict[str, list] = {}
        design = self.doc.design if self.display == "design" else None
        for name, P in self._pick_frames:
            width = 2 if faded else FRAME_LINE
            if design is not None:
                band = member_band(design.members.get(name), self._bands)
                col, width = band.color, 7 if band in (self._bands.not_supported, self._bands.needs_steel) else 5
            else:
                col = self.paint("shadow") if faded else self._object_color("frame", name)
            f = m.frames[name]
            if extrude:
                made = frame_solids(m, name, P[0], P[1], shrink)
                solids.setdefault(col, []).extend(pv.PolyData(pts, faces=faces) for pts, faces in made)
                if made:
                    continue
            a, b = P[0] + shrink * (P[1] - P[0]), P[1] - shrink * (P[1] - P[0])
            by_col.setdefault((col, width), []).append(np.array([a, b]))
        opacity = self._opacity("line") if design is None else 1.0
        for k, ((col, width), segs) in enumerate(by_col.items()):
            pts = np.vstack(segs)
            cells = np.hstack([[2, 2 * i, 2 * i + 1] for i in range(len(segs))])
            self.add_mesh(pv.PolyData(pts, lines=cells), color=col, line_width=width, opacity=opacity, name=f"frames_{k}",
                          pickable=False)
        for k, (col, meshes) in enumerate((c, x) for c, x in solids.items() if x):
            self.add_mesh(pv.merge(meshes), color=col, show_edges=self.opts.edges,
                          edge_color=self.paint("frame_edges"), line_width=1, name=f"frames_x{k}", opacity=opacity,
                          # flat light, so that the colours are those of the legend
                          ambient=0.0 if design is None else 0.7,
                          diffuse=1.0 if design is None else 0.3,
                          style="surface" if self.opts.fill else "wireframe", pickable=False)

    def _draw_shells(self, faded: bool, skip=frozenset()) -> None:
        m = self.doc.model
        if not self._pick_shells:
            return
        shrink = 1.0 - self.main.prefs.shrink_percent / 100.0 if self.opts.shrink else 0.0
        extrude = self.opts.view_type == "extrude" and not faded
        by_col: Dict[str, list] = {}
        for name, P in self._pick_shells:
            if name in skip:
                continue
            col = "#E4E8EC" if faded else self._object_color("shell", name)
            Q = shrink_points(P, shrink) if shrink else P
            sec = m.shell_sections.get(m.shells[name].section)
            if extrude and sec is not None:
                pts, faces = shell_slab(Q, sec.thickness)
                by_col.setdefault(col, []).append(pv.PolyData(pts, faces=faces))
            else:
                by_col.setdefault(col, []).append(pv.PolyData(Q, faces=np.array([4, 0, 1, 2, 3])))
        # extruded shells are closed bodies: the default transparency leaves them opaque, a higher one shows
        solid = min(1.0, self._opacity("area") / (1.0 - CO.FRACTIONS["area_transparency"]))
        for k, (col, meshes) in enumerate(by_col.items()):
            self.add_mesh(pv.merge(meshes), color=col,
                          opacity=0.35 if faded else (solid if extrude else self._opacity("area")),
                          show_edges=self.opts.edges, edge_color=self.paint("area_edges"), line_width=1,
                          style="surface" if self.opts.fill else "wireframe",
                          name=f"shells_{k}", pickable=False)

    def _draw_links(self, faded: bool) -> None:
        if not self._pick_links:
            return
        segs = [P for _, P in self._pick_links]
        pts = np.vstack(segs)
        cells = np.hstack([[2, 2 * i, 2 * i + 1] for i in range(len(segs))])
        col = self.paint("shadow") if faded else (self._object_color("link", self._pick_links[0][0])
                                                  if self.opts.color_by == "white" else self.paint("links"))
        self.add_mesh(pv.PolyData(pts, lines=cells), color=col,
                      line_width=2 if faded else FRAME_LINE, opacity=self._opacity("line"), name="links", pickable=False)
        # zig-zag marker (spring) at the middle of each link; a point for zero-length links
        mids = np.array([P.mean(0) for P in segs])
        self.add_mesh(pv.PolyData(mids), color=col,
                      point_size=9, render_points_as_spheres=False, name="link_marks",
                      pickable=False)

    def _draw_nodes(self, faded: bool) -> None:
        if not self._pick_nodes or self.opts.joint_invisible:
            return
        pts = np.array([p for _, p in self._pick_nodes])
        self.add_mesh(pv.PolyData(pts), color="#9AA4AE" if faded else self.paint("points"),
                      point_size=NODE_SIZE if len(pts) < 150 else NODE_SIZE_MANY, render_points_as_spheres=True, name="nodes",
                      pickable=False)

    def _draw_supports(self) -> None:
        m = self.doc.model
        gs = self._gs
        boxes, cones, balls, springs = [], [], [], []
        for name, p in self._pick_nodes:
            n = m.nodes[name]
            r = n.restraint if self.opts.joint_restraints else (False,) * 6
            if all(r):
                boxes.append(pv.Cube(center=p - [0, 0, gs * 0.5], x_length=gs * 2.2,
                                     y_length=gs * 2.2, z_length=gs * 0.6))
            elif r[0] and r[1] and r[2]:
                cones.append(pv.Cone(center=p - [0, 0, gs * 0.75], direction=(0, 0, 1),
                                     height=gs * 1.5, radius=gs * 0.9, resolution=16))
            elif r[2]:
                balls.append(pv.Sphere(radius=gs * 0.6, center=p - [0, 0, gs * 0.6]))
            if self.opts.joint_springs and (any(n.spring) or n.spring_coupled is not None):
                springs.append(pv.Sphere(radius=gs * 0.45, center=p - [0, 0, gs * 0.45]))
        for meshes, col, nm in ((boxes, "restraints", "sup_fixed"), (cones, "restraints", "sup_pin"),
                                (balls, "restraints", "sup_roller"), (springs, "springs", "sup_spr")):
            if meshes:
                self.add_mesh(pv.merge(meshes), color=self.paint(col), name=nm, pickable=False)

    def _draw_assigns(self) -> None:
        """Released frame ends (a ring with the released components) and local axes
        (1 red, 2 green, 3 blue)."""
        m, o, gs = self.doc.model, self.opts, self._gs
        self._draw_offsets_and_floors()
        if o.frame_releases:
            marks = []
            for n, P in self._pick_frames:
                f = m.frames[n]
                if f.has_offsets:       # releases act at the faces
                    e = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
                    P = (P[0] + f.offset_i * e, P[1] - f.offset_j * e)
                marks += release_marks(P[0], P[1], f.release_i, f.release_j, 2.0 * gs)
            if marks:
                pts = np.array([p for p, _ in marks])
                self.add_mesh(pv.merge([pv.Sphere(radius=gs * 0.35, center=p) for p in pts]),
                              color=self.paint("releases"), name="releases", pickable=False)
                if len(marks) <= 30:
                    self.add_point_labels(pts + [0, 0, 0.8 * gs], [t for _, t in marks], font_size=9, text_color="#0B7285",
                                          shape=None, show_points=False, always_visible=True,
                                          name="lab_releases")
        axes = []
        if o.frame_local_axes:
            axes += [(P.mean(0), frame_axes(self.doc, n)[0], 0.3 * float(np.linalg.norm(P[1] - P[0])))
                     for n, P in self._pick_frames]
        if o.shell_local_axes:
            axes += [(P.mean(0), shell_local_axes(P, self.doc.model.shells[n].angle), 0.3 * float(np.linalg.norm(P[2] - P[0])))
                     for n, P in self._pick_shells]
        if axes:
            base = pv.PolyData(np.array([c for c, _, _ in axes]))
            for k, col in enumerate(("#D62728", "#2CA02C", "#1F5FD0")):
                base["v"] = np.array([R[k] * min(4.0 * gs, room) for _, R, room in axes])
                self.add_mesh(base.glyph(orient="v", scale="v", factor=1.0,
                                         geom=pv.Arrow(tip_length=0.25, tip_radius=0.08, shaft_radius=0.03)),
                              color=col, name=f"local_axis_{k + 1}", pickable=False)

    def _draw_offsets_and_floors(self) -> None:
        m, o = self.doc.model, self.opts
        segs = []
        if o.frame_end_offsets:
            for n, P in self._pick_frames:
                f = m.frames[n]
                if f.has_offsets:
                    e = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
                    segs += [(a, a + s * d * e) for a, d, s in ((P[0], f.offset_i, 1), (P[1], f.offset_j, -1)) if d]
        floors = []
        if o.joint_diaphragms:
            at = dict(self._pick_nodes)
            for d in m.diaphragms.values():
                inside = set(d.nodes)
                # a meshed slab has too many nodes: show the ones with columns, if there are any
                columns = {n for f in m.frames.values() for n, k in ((f.node_i, f.node_j), (f.node_j, f.node_i))
                           if n in inside and k not in inside}
                pts = [at[n] for n in d.nodes if n in at and (not columns or n in columns)]
                if inside <= at.keys():
                    c = np.mean(pts, axis=0)
                    floors += [(c, p) for p in pts]
        held = []
        if o.joint_diaphragms:
            for d in m.constraints.values():
                pts = [at[n] for n in d.nodes if n in at]
                if len(pts) > 1 and len(pts) == len(d.nodes):
                    held += [(np.mean(pts, axis=0), p) for p in pts]
        for lines, col, width, name in ((segs, "#1B1F24", 7, "end_offsets"), (floors, "#C0398B", 1, "floors"),
                                       (held, "#0E8A7D", 2, "constraints")):
            if lines:
                cells = np.hstack([[2, 2 * i, 2 * i + 1] for i in range(len(lines))])
                self.add_mesh(pv.PolyData(np.vstack(lines), lines=cells), color=col, line_width=width, name=name,
                              pickable=False)

    def _draw_labels(self) -> None:
        m = self.doc.model
        text = [(P.mean(0), frame_assign_text(m, n, self.opts)) for n, P in self._pick_frames]
        text += [(P.mean(0), shell_assign_text(m, n, self.opts)) for n, P in self._pick_shells]
        text = [x for x in text if x[1]]
        if text:
            self.add_point_labels(np.array([p for p, _ in text]) - [0, 0, 0.8 * self._gs], [t for _, t in text],
                                  font_size=9, text_color="#8E1F5B", shape=None, show_points=False,
                                  always_visible=True, name="lab_assigns")
        if self.show_node_labels and self._pick_nodes:
            self.add_point_labels(np.array([p for _, p in self._pick_nodes]),
                                  [n for n, _ in self._pick_nodes], font_size=10,
                                  text_color="#33414F", shape=None, show_points=False,
                                  always_visible=True, name="lab_nodes")
        if self.show_frame_labels and self._pick_frames:
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_frames]),
                                  [(f"{n} {m.frames[n].section}" if self.opts.frame_sections else n)
                                   for n, _ in self._pick_frames], font_size=10,
                                  text_color="#1F4E79", shape=None, show_points=False,
                                  always_visible=True, name="lab_frames")
        o = self.opts
        frame_text = []
        for n, _ in self._pick_frames:
            parts = ([n] if o.frame_labels else []) + ([m.frames[n].section] if o.frame_sections else [])
            frame_text.append(" ".join(parts))
        if self._pick_frames and (o.frame_sections and not o.frame_labels):
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_frames]), frame_text,
                                  font_size=9, text_color="#1F4E79", shape=None, show_points=False,
                                  always_visible=True, name="lab_fsec")
        if self._pick_shells and o.shell_sections:
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_shells]),
                                  [m.shells[n].section for n, _ in self._pick_shells], font_size=9,
                                  text_color="#14635A", shape=None, show_points=False,
                                  always_visible=True, name="lab_ssec")
        if self._pick_links and o.link_sections:
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_links]),
                                  [m.links[n].prop for n, _ in self._pick_links], font_size=9,
                                  text_color=self.paint("links"), shape=None, show_points=False,
                                  always_visible=True, name="lab_lprop")
        if o.link_labels and self._pick_links:
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_links]),
                                  [n for n, _ in self._pick_links], font_size=10,
                                  text_color=self.paint("links"), shape=None, show_points=False,
                                  always_visible=True, name="lab_links")
        if self.show_shell_labels and self._pick_shells:
            self.add_point_labels(np.array([P.mean(0) for _, P in self._pick_shells]),
                                  [n for n, _ in self._pick_shells], font_size=9,
                                  text_color="#14635A", shape=None, show_points=False,
                                  always_visible=True, name="lab_shells")

    # --- selection -------------------------------------------------------------
    def update_selection(self, render: bool = True) -> None:
        for a in self._sel_actors:
            self.remove_actor(a, render=False)
        self._sel_actors = []
        if self.doc is None:
            return
        sel = self.doc.selection
        segs = [P for n, P in self._pick_frames if ("frame", n) in sel]
        quads = [P for n, P in self._pick_shells if ("shell", n) in sel]
        nodes = [p for n, p in self._pick_nodes if ("node", n) in sel]
        segs = segs + [P for n, P in self._pick_links if ("link", n) in sel]
        if segs:
            pts = np.vstack(segs)
            cells = np.hstack([[2, 2 * i, 2 * i + 1] for i in range(len(segs))])
            self._sel_actors.append(self.add_mesh(pv.PolyData(pts, lines=cells),
                                                  color=self.paint("selection"), line_width=6,
                                                  name="sel_frames", pickable=False))
        if quads:
            pts = np.vstack(quads)
            faces = np.hstack([[4, 4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3]
                               for i in range(len(quads))])
            self._sel_actors.append(self.add_mesh(pv.PolyData(pts, faces=faces),
                                                  color=self.paint("selection"),
                                                  opacity=self._opacity("selection"), show_edges=True,
                                                  edge_color=CO.darker(self._colors["selection"], 0.31),
                                                  name="sel_shells", pickable=False))
        if nodes:
            self._sel_actors.append(self.add_mesh(pv.PolyData(np.array(nodes)),
                                                  color=self.paint("selection"), point_size=15,
                                                  render_points_as_spheres=True,
                                                  name="sel_nodes", pickable=False))
        if render:
            self.render()

    def update_proposal(self, render: bool = True) -> None:
        """Show what a waiting proposal of the assistant adds (green), changes (orange) and deletes (purple)."""
        for name in [n for n in self.renderer.actors if n.startswith("proposal_")]:
            self.remove_actor(name, render=False)
        p = self.doc.proposal if self.doc is not None else None
        parts = p.preview if p is not None and p.status_now(self.doc) == WAITING else {}
        for action, kinds in parts.items():
            for kind, items in kinds.items():
                shown = [X for X in items if self._in_view(X, True).all()]
                if not shown:
                    continue
                n = len(shown[0])
                cells = np.hstack([[n, *range(n * i, n * i + n)] for i in range(len(shown))])
                style = {"node": dict(point_size=16, render_points_as_spheres=True), "frame": dict(line_width=9),
                         "shell": dict(opacity=0.4, show_edges=True)}[kind]
                mesh = pv.PolyData(np.vstack(shown), **{"node": {}, "frame": {"lines": cells}, "shell": {"faces": cells}}[kind])
                self.add_mesh(mesh, color=PROPOSAL_COLORS[action], name=f"proposal_{action}_{kind}", pickable=False, **style)
        if render:
            self.render()

    # --- results ---------------------------------------------------------------
    def _case(self) -> str:
        cases = self.doc.result_cases() if self.display != "loads" else list(self.doc.model.load_cases)
        if self.display == "deformed":
            cases = cases + self.doc.mode_cases()
        if self.disp_case not in cases:
            self.disp_case = cases[0] if cases else None
        if self.disp_case is None:
            raise RuntimeError("No load cases yet")
        return self.disp_case

    def _contour_args(self, limits, continuous: bool) -> dict:
        return dict(n_colors=256 if continuous else BANDS, **({} if limits is None else {"clim": limits}))

    def _deform_scale(self, U: np.ndarray) -> float:
        """The scale factor of the deformed shape; automatic: the largest displacement is 7% of the size of the model."""
        umax = max(float(np.linalg.norm(U, axis=1).max()) if len(U) else 0.0, 1e-30)
        self._last_scale = self.deformed.scale or 0.07 * self.doc.size() / umax
        return self._last_scale

    def _draw_deformed(self) -> None:
        doc, m, a, o = self.doc, self.doc.model, self.doc.analysis, self.deformed
        case = self._case()
        if doc.is_envelope(case):
            raise RuntimeError("an envelope or a response spectrum result has no single deformed shape")
        U = {n: a.displacement(case, n)[:3] for n in m.nodes}
        lines, moved = [], []
        for f, P in self._pick_frames:
            fr = m.frames[f]
            if o.cubic:
                xs, du = frame_deflection(doc, case, f, n=11)
                base = P[0] + np.outer(xs, frame_axes(doc, f)[0][0])
            else:
                base, du = P, np.array([U[fr.node_i], U[fr.node_j]])
            lines.append(base)
            moved.append(du)
        shown = np.array([U[n] for n, _ in self._pick_nodes])
        scale = self._deform_scale(np.vstack([*moved, *([shown] if len(shown) else []),
                                              *(np.array([U[n] for n in m.shells[s].nodes]) for s, _ in self._pick_shells),
                                              np.zeros((1, 3))]))
        parts = []
        if lines:
            k, cells = 0, []
            for b in lines:
                cells.append(np.hstack([[len(b)], np.arange(k, k + len(b))]))
                k += len(b)
            parts.append(("def_frames", np.vstack(lines), {"lines": np.hstack(cells)}, np.vstack(moved),
                          dict(line_width=4), self.paint("frames")))
        if self._pick_shells:
            n = len(self._pick_shells)
            faces = np.hstack([np.full((n, 1), 4), np.arange(4 * n).reshape(n, 4)]).ravel()
            parts.append(("def_shells", np.vstack([P for _, P in self._pick_shells]), {"faces": faces},
                          np.array([U[x] for s, _ in self._pick_shells for x in m.shells[s].nodes]),
                          dict(show_edges=True, edge_color="#555555"), self.paint("areas")))
        values = [o.value(du) for _, _, _, du, _, _ in parts]
        limits = o.range or ((min(v.min() for v in values), max(v.max() for v in values)) if values else None)
        title = "|U|" if o.component == "U" else o.component   # short: the bar stands at the edge
        for k, ((name, base, cells, du, style, color), v) in enumerate(zip(parts, values)):
            poly = pv.PolyData(base + scale * du, **cells)
            if o.contours:
                poly["values"] = v
                self.add_mesh(poly, scalars="values", cmap=self._contour_colors("contours", o.continuous), name=name, pickable=False, show_scalar_bar=k == 0,
                              scalar_bar_args=self._bar_args(title), **self._contour_args(limits, o.continuous), **style)
            else:
                self.add_mesh(poly, color=color, name=name, pickable=False, **style)
            self._move_with(name, base, scale * du)
        if self._pick_nodes:
            base = np.array([p for _, p in self._pick_nodes])
            self.add_mesh(pv.PolyData(base + scale * shown), color=self.paint("points"), point_size=NODE_SIZE_MANY,
                          render_points_as_spheres=True, name="def_nodes", pickable=False)
            self._move_with("def_nodes", base, scale * shown)

    # --- animation of the deformed shape
    def _move_with(self, name: str, base: np.ndarray, moved: np.ndarray) -> None:
        self._moving.append((self.renderer.actors[name].mapper.dataset, base, moved))

    CYCLE = 1600        # milliseconds

    @property
    def animated(self) -> bool:
        return self._clock.isActive()

    def animate(self, on: bool) -> None:
        """Start or stop; the shape at rest shows the full displacements."""
        if on and self.display == "deformed":
            self._phase = 0
            self._clock.start(self.CYCLE // len(self.deformed.phases()))
        elif self._clock.isActive():
            self._clock.stop()
            if self._moving:
                self.show_phase(1.0)

    def show_phase(self, factor: float) -> None:
        for mesh, base, moved in self._moving:
            mesh.points = base + factor * moved
        self.render()

    def _next_picture(self) -> None:
        if not self.isVisible():
            return
        steps = self.deformed.phases()
        self._phase = (self._phase + 1) % len(steps)
        self.show_phase(steps[self._phase])

    MAX_LABELS_3D = 200       # ratios next to the frames in the 3D view

    def _draw_design_labels(self) -> None:
        """Ratio (or N/S) next to each checked frame, and the legend of the colours."""
        design = self.doc.design
        at = [(P.mean(0), member_label(design.members[n])) for n, P in self._pick_frames
              if n in design.members]
        if at and (self.view != "3D" or len(at) <= self.MAX_LABELS_3D):
            self.add_point_labels(np.array([p for p, _ in at]), [t for _, t in at], font_size=11,
                                  text_color="#102030", shape="rounded_rect", shape_color="white",
                                  shape_opacity=0.8, show_points=False, always_visible=True,
                                  margin=2, name="design_labels")
        elif at:
            self.add_text("Ratios are written in plan and elevation views (too many frames in 3D)",
                          position="lower_left", font_size=8, color="#555555", name="design_note")
        self._add_legend_image([(b.color, b.label) for b in legend(design, self._bands)], "Utilisation ratio")

    def _add_legend_image(self, rows: List[Tuple[str, str]], title: str) -> None:
        """Legend with dark text next to colour boxes, at the upper left below the title (the legend of VTK
        writes the text in the colour of the entry, which cannot be read for light colours)."""
        dpr = self.devicePixelRatioF()
        font = QFont()
        font.setPixelSize(12)
        fm = QFontMetrics(font)
        line = fm.height() + 5
        w = max(fm.horizontalAdvance(t) for t in [title] + [f"      {t}" for _, t in rows]) + 24
        h = line * (len(rows) + 1) + 10
        img = QImage(int(w * dpr), int(h * dpr), QImage.Format_RGB888)
        img.setDevicePixelRatio(dpr)
        img.fill(QColor("white"))
        p = QPainter(img)
        p.setFont(font)
        p.setPen(QColor("#9AA8B8"))
        p.drawRect(0, 0, w - 1, h - 1)
        p.setPen(QColor("#102030"))
        p.drawText(8, 5 + fm.ascent(), title)
        for k, (color, text) in enumerate(rows, start=1):
            y = 5 + k * line
            p.fillRect(8, y + 2, 16, fm.height() - 4, QColor(color))
            p.drawText(30, y + fm.ascent(), text)
        p.end()
        a = np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.bytesPerLine())
        a = a[::-1, :3 * img.width()].reshape(-1, 3)              # VTK rows start at the bottom
        grid = pv.ImageData(dimensions=(img.width(), img.height(), 1))
        grid.point_data["rgb"] = np.ascontiguousarray(a)
        grid.set_active_scalars("rgb")
        mapper = vtk.vtkImageMapper()
        mapper.SetInputData(grid)
        mapper.SetColorWindow(255)
        mapper.SetColorLevel(127.5)
        actor = vtk.vtkActor2D()
        actor.SetMapper(mapper)
        actor.GetPositionCoordinate().SetCoordinateSystemToNormalizedViewport()
        height = max(self.renderer.GetSize()[1], 1)
        actor.SetPosition(0.012, max(1.0 - (img.height() + 32 * dpr) / height, 0.0))
        self.add_actor(actor, name="legend_image", pickable=False, reset_camera=False, render=False)

    def _bar_args(self, title: str) -> dict:
        return dict(title=title, vertical=True, position_x=0.9, position_y=0.15,
                    height=0.6, width=0.045, fmt="%.3g", color=self.ink("#203040"),
                    title_font_size=self._font(12), label_font_size=self._font(10))

    def _draw_forces(self) -> None:
        doc, o = self.doc, self.forces
        case = self._case()
        env = doc.is_envelope(case)
        data, without = {}, []
        for f, _ in self._pick_frames:
            r = frame_values(doc, case, f, o)
            if r is None:
                without.append(f)
            else:
                data[f] = r
        vmax = max([float(np.abs(v).max()) for _, curves in data.values() for v in curves] + [1e-30])
        h = self._last_force_scale = o.scale or 0.08 * doc.size() / vmax
        quads: List[np.ndarray] = []
        quad_values: List[np.ndarray] = []
        outline, lab_pts, lab_txt = [], [], []
        sign = 1.0 if o.stress else diagram_sign(o.component, self.main.prefs.tension_side)
        plane = 2 if not o.stress and o.component in ("V3", "M2") else 1
        frames = [(f, P) for f, P in self._pick_frames if f in data]
        show_values = o.values and (self.view != "3D" or len(frames) <= self.MAX_LABELS_3D)
        for f, P in frames:
            R, L = frame_axes(doc, f)
            xs, curves = data[f]
            base = P[0] + np.outer(xs, R[0])
            off_dir = self._diagram_dir(R, plane) * sign * h
            for vals in curves:
                off = base + np.outer(vals, off_dir)
                self._diagrams.append((f, xs, base, off))
                quads.append(np.stack([base[:-1], base[1:], off[1:], off[:-1]], axis=1))
                quad_values.append(np.stack([vals[:-1], vals[1:], vals[1:], vals[:-1]], axis=1))
                outline.append(off)
            if show_values:
                vals_all = np.concatenate(curves)
                offs = np.vstack([base + np.outer(v, off_dir) for v in curves])
                shown = set()
                for k in {int(np.argmax(vals_all)), int(np.argmin(vals_all))}:
                    v = vals_all[k]
                    if abs(v) < 1e-6 * vmax or round(v, 6) in shown:
                        continue
                    shown.add(round(v, 6))
                    lab_pts.append(offs[k]); lab_txt.append(_fmt(v))
                for k in (0, len(xs) - 1):
                    for v_arr in curves:
                        v = v_arr[k]
                        if abs(v) > 1e-6 * vmax and round(v, 6) not in shown:
                            shown.add(round(v, 6))
                            lab_pts.append(base[k] + v * off_dir); lab_txt.append(_fmt(v))
        if quads and o.fill != "none":
            Q, V = np.vstack(quads), np.vstack(quad_values)

            def mesh(chosen):
                n = int(chosen.sum())
                return pv.PolyData(Q[chosen].reshape(-1, 3),
                                   faces=np.hstack([np.full((n, 1), 4), np.arange(4 * n).reshape(n, 4)]).ravel())

            if o.fill == "contours":
                poly = mesh(np.ones(len(Q), bool))
                poly["values"] = V.ravel()
                self.add_mesh(poly, scalars="values", cmap=self._contour_colors("contours", False), n_colors=BANDS, name="diag_contours", pickable=False,
                              scalar_bar_args=self._bar_args(o.shown))
            else:
                positive = V.sum(axis=1) >= 0
                for chosen, col, nm in ((positive, self._colors["positive"], "diag_pos"), (~positive, self._colors["negative"], "diag_neg")):
                    if chosen.any():
                        self.add_mesh(mesh(chosen), color=col, opacity=self._opacity("diagram"), name=nm, pickable=False)
        if outline:
            k0, cells = 0, []
            for line in outline:
                cells.append(np.hstack([[len(line)], np.arange(k0, k0 + len(line))]))
                k0 += len(line)
            self.add_mesh(pv.PolyData(np.vstack(outline), lines=np.hstack(cells)),
                          color="#203040", line_width=1.5, name="diag_line", pickable=False)
        if lab_pts:
            self.add_point_labels(np.array(lab_pts), lab_txt, font_size=10,
                                  text_color="#102030", shape=None, show_points=False,
                                  always_visible=True, name="diag_labels")
        notes = []
        if without:
            notes.append(f"{o.title()}: not available for {len(without)} frames without a diagram ({', '.join(without[:4])}"
                         f"{' ...' if len(without) > 4 else ''}): no such point, or no dimensions of the section")
        if o.values and not show_values:
            notes.append("Values are written in plan and elevation views (too many frames in 3D)")
        if any(len(curves) == 2 for _, curves in data.values()):
            notes.append("Largest and smallest values: both curves are drawn")
        elif env:
            notes.append(f"Only the {'smallest' if (o.point if o.stress else o.step) == 'min' or o.step == 'min' else 'largest'} "
                         "values are drawn")
        if notes:
            self.add_text("\n".join(notes), position="lower_left", font_size=8, color="#555555", name="force_note")

    def _diagram_dir(self, R: np.ndarray, plane: int) -> np.ndarray:
        """Diagram direction. In plan / elevation, rotate the diagram into the view plane
        if its own plane is nearly perpendicular to the screen."""
        d = R[plane]
        ax = self._axis()
        if ax is None:
            return d
        n = np.zeros(3); n[ax] = 1.0
        inplane = d - np.dot(d, n) * n
        if np.linalg.norm(inplane) > 0.3:
            return inplane / np.linalg.norm(inplane)
        perp = np.cross(n, R[0])
        if np.linalg.norm(perp) < 1e-9:
            return d
        return perp / np.linalg.norm(perp) * (1.0 if np.dot(d, n) >= 0 else -1.0)

    def _draw_shell_contour(self) -> None:
        doc, m, o = self.doc, self.doc.model, self.shell
        case = self._case()
        if not self._pick_shells:
            raise RuntimeError("there are no shells in this window")
        env = doc.is_envelope(case)
        vals = shell_corner_values(doc, case, o)
        n = len(self._pick_shells)
        pts = np.vstack([P for _, P in self._pick_shells])
        notes = []
        if o.deformed:
            if env:
                raise RuntimeError("an envelope or a response spectrum result has no single deformed shape")
            U = np.array([doc.analysis.displacement(case, x)[:3] for s, _ in self._pick_shells for x in m.shells[s].nodes])
            scale = self._deform_scale(U)
            pts = pts + scale * U
            notes.append(f"On the deformed shape, scale x{scale:.3g}")
        poly = pv.PolyData(pts, faces=np.hstack([np.full((n, 1), 4), np.arange(4 * n).reshape(n, 4)]).ravel())
        poly["values"] = np.array([v for s, _ in self._pick_shells for v in vals[s]])
        title = o.shown + (f" ({o.step.capitalize()})" if env else "")
        self.add_mesh(poly, scalars="values", cmap=self._contour_colors("shell_contours", o.continuous), show_edges=self.opts.edges,
                      edge_color="#666666", line_width=0.5, name="shell_contour",
                      scalar_bar_args=self._bar_args(title), pickable=False, **self._contour_args(o.range, o.continuous))
        if o.averaging == "all" and o.shown not in NOT_LINEAR and \
                shells_with_other_axes(doc, [s for s, _ in self._pick_shells]):
            notes.append("Shells with different local axes meet here: their average has no meaning at these joints. "
                         "Use Stress Averaging: None or Over Groups")
        if notes:
            self.add_text("\n".join(notes), position="lower_left", font_size=8, color="#555555", name="shell_note")

    def _draw_reactions(self) -> None:
        doc, m, a = self.doc, self.doc.model, self.doc.analysis
        case = self._case()
        env = doc.is_envelope(case)
        L = 0.06 * doc.size()
        arrows_pts, arrows_dir, lab_pts, lab_txt = [], [], [], []
        allr = [np.abs(np.atleast_2d(a.support_reaction(case, nm))) for nm, _ in self._pick_nodes
                if any(m.nodes[nm].restraint) or nm in a.node_springs]
        fmax = max([float(r[:, :3].max()) for r in allr] + [1e-30])
        mmax = max([float(r[:, 3:].max()) for r in allr] + [1e-30])
        for name, p in self._pick_nodes:
            n = m.nodes[name]
            if not (any(n.restraint) or name in a.node_springs):
                continue
            r = a.support_reaction(case, name)
            rr = r[0] if env else r
            txt = []
            for k, lab in enumerate(("FX", "FY", "FZ", "MX", "MY", "MZ")):
                vals = (r[0][k], r[1][k]) if env else (r[k],)
                lim = 1e-5 * (fmax if k < 3 else mmax) + 1e-12
                if max(abs(v) for v in vals) > lim:
                    txt.append(f"{lab}=" + " / ".join(_fmt(v) for v in vals))
            for k in range(3):
                if abs(rr[k]) > 1e-5 * fmax:
                    d = np.zeros(3); d[k] = np.sign(rr[k])
                    arrows_pts.append(p - d * L); arrows_dir.append(d)
            if txt:
                lab_pts.append(p - np.array([0, 0, L * 1.3]))
                lab_txt.append("\n".join(txt))
        if arrows_pts:
            pd = pv.PolyData(np.array(arrows_pts))
            pd["v"] = np.array(arrows_dir)
            self.add_mesh(pd.glyph(orient="v", scale=False, factor=L * 0.9,
                                   geom=pv.Arrow(tip_length=0.3, tip_radius=0.1,
                                                 shaft_radius=0.035)),
                          color="#C0392B", name="react_arrows", pickable=False)
        if lab_pts:
            self.add_point_labels(np.array(lab_pts), lab_txt, font_size=10,
                                  text_color="#8B1A10", shape="rounded_rect",
                                  shape_color="white", shape_opacity=0.85, show_points=False,
                                  always_visible=True, name="react_labels")

    def _draw_loads(self) -> None:
        LoadDrawing(self, _fmt).draw()

    # ------------------------------------------------------------------ projection, snapping
    def project(self, P: np.ndarray) -> np.ndarray:
        """3D coordinates -> Qt screen coordinates (logical pixels, origin top-left)."""
        P = np.atleast_2d(np.asarray(P, float))
        ren = self.renderer
        w, h = ren.GetSize()
        if w == 0 or h == 0:
            return np.zeros((len(P), 2))
        M = _vtk_to_np(ren.GetActiveCamera().GetCompositeProjectionTransformMatrix(w / h, -1, 1))
        Q = np.hstack([P, np.ones((len(P), 1))]) @ M.T
        Q = Q[:, :3] / Q[:, 3:4]
        dpr = self.devicePixelRatioF()
        x = (Q[:, 0] + 1) / 2 * w / dpr
        y = (h - (Q[:, 1] + 1) / 2 * h) / dpr
        return np.column_stack([x, y])

    def _depth(self, P: np.ndarray) -> float:
        cam = self.renderer.GetActiveCamera()
        return float(np.dot(np.mean(P, 0) - np.array(cam.GetPosition()),
                            np.array(cam.GetDirectionOfProjection())))

    def object_at(self, x: float, y: float) -> Optional[Tuple[str, str]]:
        p = np.array([x, y])
        radius = float(self.main.prefs.pick_radius)
        node = self._node_at(x, y)          # a node comes before every other object
        if node is not None:
            return ("node", node)
        best, bd = None, radius
        for name, P in self._pick_frames:
            S = self.project(P)
            dd = _seg_dist(p, S[0], S[1])
            if dd < bd:
                best, bd = name, dd
        if best:
            return ("frame", best)
        for name, P in self._pick_links:
            S = self.project(P)
            dd = _seg_dist(p, S[0], S[1]) if np.linalg.norm(S[1] - S[0]) > 1e-9 \
                else float(np.linalg.norm(p - S[0]))
            if dd < bd:
                best, bd = name, dd
        if best:
            return ("link", best)
        cands = []
        for name, P in self._pick_shells:
            if _in_poly(p, self.project(P)):
                cands.append((self._depth(P), name))
        if cands:
            return ("shell", min(cands)[1])
        return None

    def objects_in_rect(self, x1, y1, x2, y2, crossing: bool) -> List[Tuple[str, str]]:
        xa, xb = sorted((x1, x2))
        ya, yb = sorted((y1, y2))

        def inside(S):
            return (S[:, 0] >= xa) & (S[:, 0] <= xb) & (S[:, 1] >= ya) & (S[:, 1] <= yb)

        out = []
        for kind, items in (("node", [(n, p[None, :]) for n, p in self._pick_nodes]),
                            ("frame", self._pick_frames), ("shell", self._pick_shells),
                            ("link", self._pick_links)):
            for name, P in items:
                if crossing and len(P) > 1:
                    t = np.linspace(0, 1, 9)[:, None]
                    Q = np.vstack([P[i] + (P[(i + 1) % len(P)] - P[i]) * t
                                   for i in range(len(P) if len(P) > 2 else 1)])
                    ok = inside(self.project(Q)).any()
                    if not ok and len(P) > 2:
                        ok = _in_poly(((xa + xb) / 2, (ya + yb) / 2), self.project(P))
                else:
                    ins = inside(self.project(P))
                    ok = ins.any() if crossing else ins.all()
                if ok:
                    out.append((kind, name))
        return out

    def _build_snap_points(self) -> None:
        """Nodes first, so that a node wins over a grid intersection or a middle at the same place."""
        snaps = self.main.snaps
        pts, names = [np.zeros((0, 3))], []
        if "points" in snaps:
            nodes = [(n, p) for n, p in self._pick_nodes if n != self._drag]
            pts += [p[None, :] for _, p in nodes]
            names += [f"Node {n}" for n, _ in nodes]
            if self.opts.grid:
                gp = self._grid().points()
                gp = gp[self._in_view(gp)]
                pts.append(gp)
                names += [SN.LABELS["points"]] * len(gp)
        for kind, P in SN.fixed_points(self._segments(), snaps, self._tol()):
            pts.append(P)
            names += [SN.LABELS[kind]] * len(P)
        self._snap_pts, self._snap_names = np.vstack(pts), names

    def _segments(self) -> np.ndarray:
        return np.array([P for n, P in self._pick_frames if n not in self._drag_frames]).reshape(-1, 2, 3)

    def snap(self, x: float, y: float, radius: Optional[float] = None):
        """(point, description) of what the mouse catches at a place on the screen, or (None, None)."""
        radius = self.main.prefs.snap_radius if radius is None else radius
        if self._snap_pts is None:
            self._build_snap_points()
        at, snaps = np.array([x, y]), self.main.snaps
        groups = [(self._snap_pts, self._snap_names)]
        if "perpendicular" in snaps and self._draw_pts:
            F = SN.perpendicular_points(self._segments(), self._draw_pts[-1], self._tol())
            groups.append((F, [SN.LABELS["perpendicular"]] * len(F)))
        for P, names in groups:
            if len(P):
                d = np.linalg.norm(self.project(P) - at, axis=1)
                k = int(np.argmin(np.round(d, 3)))          # equal distances: the first one
                if d[k] <= radius:
                    return P[k], names[k]
        S = self._segments() if "lines" in snaps else []
        if len(S):
            Q = self.project(S.reshape(-1, 3)).reshape(-1, 2, 2)
            d = [_seg_dist(at, a, b) for a, b in Q]
            k = int(np.argmin(d))
            if d[k] <= radius / 2:
                p, u = self._sight(x, y)
                return SN.nearest_on_line(S[k, 0], S[k, 1], p, u), SN.LABELS["lines"]
        w = self.world_at(x, y) if "fine" in snaps else None        # plans and elevations only
        if w is not None:
            p = SN.fine_point(w, self._axis(), self.main.prefs.fine_grid * self._per_metre())
            if np.linalg.norm(self.project(p)[0] - at) <= radius:
                return p, SN.LABELS["fine"]
        return None, None

    def _sight(self, x: float, y: float) -> Tuple[np.ndarray, np.ndarray]:
        """The line of sight through a place on the screen: point and direction."""
        ren, dpr = self.renderer, self.devicePixelRatioF()
        pts = []
        for z in (0.0, 1.0):
            ren.SetDisplayPoint(x * dpr, ren.GetSize()[1] - y * dpr, z)
            ren.DisplayToWorld()
            wp = np.array(ren.GetWorldPoint())
            pts.append(wp[:3] / (wp[3] if wp[3] else 1.0))
        return pts[0], pts[1] - pts[0]

    def world_at(self, x: float, y: float) -> Optional[np.ndarray]:
        """Point on the plane being viewed (plan / elevation only)."""
        ax = self._axis()
        if ax is None:
            return None
        a, d = self._sight(x, y)
        if abs(d[ax]) < 1e-12:
            return None
        return a + (self.level_value() - a[ax]) / d[ax] * d

    # ------------------------------------------------------------------ drawing
    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.cancel_draw()
        self._turning = None
        self.setCursor({"select": Qt.ArrowCursor, "rotate": Qt.OpenHandCursor}.get(mode, Qt.CrossCursor))

    def cancel_draw(self) -> None:
        self._draw_pts = []
        if self._drag is not None:
            self._drop()
        self._clear_temp()

    def _node_at(self, x: float, y: float) -> Optional[str]:
        """The node that a click selects."""
        if not self._pick_nodes:
            return None
        d = np.linalg.norm(self.project(np.array([q for _, q in self._pick_nodes])) - (x, y), axis=1)
        k = int(np.argmin(d))
        return self._pick_nodes[k][0] if d[k] <= self.main.prefs.pick_radius + 1 else None

    # Reshape: a node follows the mouse with the ends of the elements at it
    def _grab(self, name: str) -> None:
        m, at = self.doc.model, lambda n: np.array(m.nodes[n].xyz)
        self._drag, self._drag_lines = name, []
        self._drag_frames = {f.name for f in m.frames.values() if name in (f.node_i, f.node_j)}
        for x in [*(m.frames[f] for f in self._drag_frames), *m.links.values()]:
            if x.node_j is not None and name in (x.node_i, x.node_j):
                self._drag_lines.append(at(x.node_j if x.node_i == name else x.node_i))
        for q in m.shells.values():
            if name in q.nodes:
                k = q.nodes.index(name)
                self._drag_lines += [at(q.nodes[k - 1]), at(q.nodes[(k + 1) % 4])]
        self._snap_pts = None

    def _drop(self) -> None:
        self._drag, self._drag_frames, self._drag_lines, self._snap_pts = None, set(), [], None

    def finish_draw(self) -> bool:
        """Close the polygon being drawn. False if there is none with at least 3 points."""
        if self.mode != "poly_shell" or len(self._draw_pts) < 3:
            return False
        pts = list(self._draw_pts)
        self.cancel_draw()
        self.main.draw_polygon(pts)
        return True

    def _clear_temp(self) -> None:
        for nm in ("hover", "hover_text", "rubber", "draw_pts", "measured"):
            self.remove_actor(nm, render=False)
        self._temp_key = None
        self.render()

    def _draw_ring(self, p: np.ndarray, text: str) -> None:
        """Red circle around the point that the mouse catches, with its name: always the same size, and never behind an element."""
        dpr = self.devicePixelRatioF()
        ring = pv.Polygon(radius=SNAP_RING * dpr, n_sides=48, fill=False)
        mapper = vtk.vtkPolyDataMapper2D()
        mapper.SetInputData(ring)
        actor = vtk.vtkActor2D()
        actor.SetMapper(mapper)
        actor.GetPositionCoordinate().SetCoordinateSystemToWorld()      # stays on the point when the view changes
        actor.GetPositionCoordinate().SetValue(*(float(v) for v in p))
        actor.GetProperty().SetColor(*SNAP_COLOR)
        actor.GetProperty().SetLineWidth(2.0 * dpr)
        self.add_actor(actor, name="hover", pickable=False, reset_camera=False, render=False)
        label = vtk.vtkTextActor()
        label.SetInput(text)
        style = label.GetTextProperty()
        style.SetFontSize(self._font(14))
        style.SetColor(*pv.Color(self._text_color("#000000")).float_rgb)
        style.SetBackgroundColor(*pv.Color(self._background[0]).float_rgb)
        style.SetBackgroundOpacity(0.75)
        if FONT_FILE:
            style.SetFontFamily(vtk.VTK_FONT_FILE)
            style.SetFontFile(FONT_FILE)
        place = label.GetPositionCoordinate()       # pixels from the point
        place.SetReferenceCoordinate(actor.GetPositionCoordinate())
        place.SetCoordinateSystemToViewport()
        place.SetValue(SNAP_TEXT * dpr, SNAP_TEXT * dpr)
        self.add_actor(label, name="hover_text", pickable=False, reset_camera=False, render=False)

    def leaveEvent(self, ev):
        """No circle in a view that the mouse has left."""
        if self.renderer is not None and "hover" in self.renderer.actors and self._drag is None:
            self._update_temp(None)
        super().leaveEvent(ev)

    def _update_temp(self, snap_pt, text: str = "") -> None:
        """Mark the point that the mouse catches and draw what a click there would make. Nothing new: no picture is drawn, so
        that the mouse moves freely over a large model."""
        key = None if snap_pt is None and not self._draw_pts else \
            (None if snap_pt is None else tuple(snap_pt), text, self.mode, self._drag, np.array(self._draw_pts).tobytes())
        if key == self._temp_key:
            return
        self._temp_key = key
        for nm in ("hover", "hover_text", "rubber", "draw_pts"):
            self.remove_actor(nm, render=False)
        if snap_pt is not None:
            self._draw_ring(snap_pt, text)
        if self._drag is not None and snap_pt is not None and self._drag_lines:
            n = len(self._drag_lines)
            self.add_mesh(pv.PolyData(np.vstack([snap_pt, *self._drag_lines]),
                                      lines=np.hstack([[2, 0, k + 1] for k in range(n)])),
                          color="#E07B24", line_width=2, name="rubber", pickable=False)
        if self._draw_pts:
            pts = np.array(self._draw_pts)
            self.add_mesh(pv.PolyData(pts), color="#E07B24", point_size=12,
                          render_points_as_spheres=True, name="draw_pts", pickable=False)
            if snap_pt is not None:
                if self.mode == "rect_shell":
                    c = rectangle(self._draw_pts[-1], snap_pt, self._axis())
                    chain = np.vstack([*c, c[0]]) if c else np.array([self._draw_pts[-1], snap_pt])
                elif self.mode in ("frame", "link2"):
                    chain = np.array([self._draw_pts[-1], snap_pt])
                else:
                    chain = np.vstack([pts, snap_pt[None, :]])
                cells = np.hstack([[len(chain)], np.arange(len(chain))])
                self.add_mesh(pv.PolyData(chain, lines=cells), color="#E07B24", line_width=2,
                              name="rubber", pickable=False)
        self.render()

    def _handle_draw_click(self, x: float, y: float) -> None:
        if self.mode in SNAP_MODES:
            p, _ = self.snap(x, y)
            if p is None:
                self.status.emit("Click a node, a grid intersection or a point of Draw > Snap to")
                return
            if self.mode == "node":
                return self.main.draw_node(p)
            if self.mode == "link1":
                return self.main.draw_link(p, None)
            self._draw_pts.append(np.array(p))
            if self.mode == "measure":
                self._update_temp(None)
                return self._show_measured()
            if self.mode == "frame" and len(self._draw_pts) >= 2:
                a, b = self._draw_pts[-2], self._draw_pts[-1]
                self.main.draw_frame(a, b)
                self._draw_pts = [b]
            elif self.mode == "link2" and len(self._draw_pts) == 2:
                a, b = self._draw_pts
                self._draw_pts = []
                self.main.draw_link(a, b)
            elif self.mode == "shell" and len(self._draw_pts) == 4:
                pts = list(self._draw_pts)
                self._draw_pts = []
                self.main.draw_shell(pts)
            elif self.mode == "rect_shell" and len(self._draw_pts) == 2:
                a, b = self._draw_pts
                self._draw_pts = []
                self.main.draw_rectangle(a, b, self._axis())
            elif self.mode == "poly_shell" and len(self._draw_pts) > 3 and np.allclose(self._draw_pts[0], p):
                self._draw_pts.pop()
                self.finish_draw()
            self._update_temp(None)
        elif self.mode == "quick_frame":
            p = np.array([x, y])
            best, bd = None, 10.0
            for a, b in self._grid_segs:
                S = self.project(np.array([a, b]))
                d = _seg_dist(p, S[0], S[1])
                if d < bd:
                    best, bd = (a, b), d
            if best is None:
                self.status.emit("Click near a grid line to draw a frame between two intersections")
                return
            self.main.draw_frame(*best)
        elif self.mode in CELL_MODES:
            if not self._cells_fit():
                return
            for corners in self._bays:
                if _in_poly((x, y), self.project(corners)):
                    if self.mode == "quick_shell":
                        self.main.draw_shell(list(corners))
                    else:
                        self.main.draw_in_cells([corners])
                    return
            self.status.emit("Click inside a grid cell")

    def _cells_fit(self) -> bool:
        """Whether this view has the grid cells that the command draws in; if not, the status bar says which view has them."""
        views, text = {"quick_shell": (("XY", "XZ", "YZ"), "Quick shell drawing works in plan or elevation"),
                       "quick_beam": (("XY",), "Secondary beams are drawn in a plan view"),
                       "quick_brace": (("XZ", "YZ"), "Braces are drawn in an elevation view")}[self.mode]
        if self.view not in views:
            self.status.emit(text)
        return self.view in views

    def _show_measured(self) -> None:
        units = self.doc.model.units
        text = measure(self._draw_pts, units.split("-")[1] if units else "")
        if text:
            self.status.emit(text[0])
            self.add_text("\n".join(text), position="lower_right", font_size=10, color="#A34F00", name="measured")

    def _draw_in_band(self, x1, y1, x2, y2) -> None:
        """Quick drawing in a box: every grid segment or grid cell that lies in it."""
        if self.mode in CELL_MODES and not self._cells_fit():
            return
        lo, hi = np.minimum((x1, y1), (x2, y2)), np.maximum((x1, y1), (x2, y2))
        items = self._grid_segs if self.mode == "quick_frame" else self._bays
        found = []
        for P in items:
            S = self.project(np.array(P))
            if ((S >= lo) & (S <= hi)).all():
                found.append(P)
        if not found:
            self.status.emit("No grid segment lies in the box" if self.mode == "quick_frame"
                             else "No grid cell lies in the box (plan or elevation)")
        elif self.mode == "quick_frame":
            self.main.draw_frames(found)
        elif self.mode != "quick_shell":
            self.main.draw_in_cells(found)
        else:
            self.main.draw_shells(found)

    # ------------------------------------------------------------------ mouse, keys
    def _vtk_press_left(self, x, y, release=False):
        self._setEventInformation(x, y, False, False, chr(0), 0, None)
        if release:
            self._Iren.LeftButtonReleaseEvent()
        else:
            self._Iren.LeftButtonPressEvent()

    def mousePressEvent(self, ev):
        self.activated.emit(self)
        pos = ev.position()
        x, y = pos.x(), pos.y()
        b = ev.button()
        if b == Qt.LeftButton and self.mode == "rotate":
            if self.view != "3D":
                self.set_view("3D")
            self._turning = (x, y)
            self.setCursor(Qt.ClosedHandCursor)
        elif b == Qt.LeftButton and self.mode == "reshape":
            name = self._node_at(x, y)
            if name is None:
                self.status.emit("Press the left button on a node and drag it")
            else:
                self._grab(name)
        elif b == Qt.LeftButton:
            self._press = (x, y)
            self._band_mode = None
        elif b == Qt.RightButton:
            self._right_press = (x, y)
            self._rotating = False
        elif b == Qt.MiddleButton:
            if ev.modifiers() & Qt.ShiftModifier and self.view == "3D":
                self._rotating = True
                self._vtk_press_left(x, y)
            else:
                super().mousePressEvent(ev)

    def mouseDoubleClickEvent(self, ev):
        self.mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        pos = ev.position()
        x, y = pos.x(), pos.y()
        if self._turning is not None:
            self.turn(x - self._turning[0], y - self._turning[1])
            self._turning = (x, y)
            return
        if self._press is not None and self.mode in BAND_MODES:
            if abs(x - self._press[0]) + abs(y - self._press[1]) > 4:
                self._band_mode = "cross" if x < self._press[0] else "window"
                self._draw_band(self._press, (x, y))
            return
        if self._right_press is not None and not self._rotating and self.view == "3D":
            if abs(x - self._right_press[0]) + abs(y - self._right_press[1]) > 4:
                self._rotating = True
                self._vtk_press_left(*self._right_press)
        if self._rotating or (ev.buttons() & Qt.MiddleButton):
            super().mouseMoveEvent(ev)
            return
        self._hover(x, y)

    def mouseReleaseEvent(self, ev):
        pos = ev.position()
        x, y = pos.x(), pos.y()
        b = ev.button()
        if b == Qt.LeftButton and self._turning is not None:
            self._turning = None
            self.setCursor(Qt.OpenHandCursor)
        elif b == Qt.LeftButton and self._drag is not None:
            name, (p, _) = self._drag, self.snap(x, y)
            self.cancel_draw()
            if p is None:
                self.status.emit("Not moved: drop the node on a node, a grid intersection or a point of Draw > Snap to")
            else:
                self.main.reshape_node(name, p)
        elif b == Qt.LeftButton and self._press is not None:
            press = self._press
            self._press = None
            if self._band_mode:
                self._remove_band()
                if self.mode == "zoom":
                    self._band_mode = None
                    self.zoom_to(*press, x, y)
                    self.main.set_mode("select")
                    return
                if self.mode != "select":
                    self._band_mode = None
                    self._draw_in_band(*press, x, y)
                    return
                objs = self.objects_in_rect(press[0], press[1], x, y, self._band_mode == "cross")
                self._band_mode = None
                self.main.add_to_selection(objs)
                return
            if self.mode == "select":
                o = self.object_at(x, y)
                if o:
                    self.main.toggle_selection(o)
            else:
                self._handle_draw_click(x, y)
        elif b == Qt.RightButton:
            if self._rotating:
                self._rotating = False
                self._vtk_press_left(x, y, release=True)
            elif self._right_press is not None:
                if self.mode != "select":
                    if self.finish_draw():
                        pass
                    elif self._draw_pts or self._drag:
                        self.cancel_draw()
                    else:
                        self.main.set_mode("select")
                else:
                    o = self.object_at(x, y)
                    if o:
                        self.info_requested.emit(*o)
            self._right_press = None
        elif b == Qt.MiddleButton:
            if self._rotating:
                self._rotating = False
                self._vtk_press_left(x, y, release=True)
            else:
                super().mouseReleaseEvent(ev)

    def wheelEvent(self, ev):
        now = time.monotonic()
        if self.doc is not None and now - self._wheel_time > WHEEL_PAUSE:
            self._remember_zoom()
        self._wheel_time = now
        super().wheelEvent(ev)

    def keyPressEvent(self, ev):
        ev.ignore()  # let the main window handle shortcuts (not sent to VTK)

    def keyReleaseEvent(self, ev):
        ev.ignore()

    def _hover(self, x, y) -> None:
        if self.doc is None:
            return
        if self.mode in SNAP_MODES:
            p, name = self.snap(x, y)
            self._update_temp(p, name)
            if p is not None:
                self.status.emit(name + ":  " +
                                 f"X={p[0]:g}  Y={p[1]:g}  Z={p[2]:g}")
            return
        if self.mode == "reshape":
            name = self._drag or self._node_at(x, y)
            p, what = (None, None) if name is None else self.snap(x, y) if self._drag else \
                (np.array(self.doc.model.nodes[name].xyz), f"Node {name}")
            self._update_temp(p, what)
            if p is not None:
                self.status.emit(f"{what}:  X={p[0]:g}  Y={p[1]:g}  Z={p[2]:g}")
            return
        node = self._node_at(x, y) if self.mode == "select" else None
        p = None if node is None else np.array(self.doc.model.nodes[node].xyz)
        left = p is None and self._temp_key is not None
        self._update_temp(p, f"Node {node}")
        self._show_value(x, y)
        if p is not None:
            return self.status.emit(f"Node {node}:  X={p[0]:g}  Y={p[1]:g}  Z={p[2]:g}")
        if left:
            self.status.emit("")
        w = self.world_at(x, y)
        if w is not None:
            self.status.emit(f"X={w[0]:.3f}  Y={w[1]:.3f}  Z={w[2]:.3f}")

    def _show_value(self, x: float, y: float) -> None:
        """Tooltip with the value of the force diagram under the mouse."""
        text = ""
        if self.display == "forces" and self._diagrams and self.doc.analysis is not None:
            flat = np.vstack([np.vstack([b, o]) for _, _, b, o in self._diagrams])
            S = self.project(flat)
            at, start = [], 0
            for f, xs, _, _ in self._diagrams:
                n = len(xs)
                at.append((f, xs, S[start:start + n], S[start + n:start + 2 * n]))
                start += 2 * n
            found = diagram_position(np.array([x, y]), at, self.main.prefs.pick_radius)
            if found:
                text = frame_text(self.doc, self._case(), found[0], self.forces, found[1])
        if text:
            QToolTip.showText(self.mapToGlobal(QPoint(int(x) + 12, int(y) + 8)), text, self)
        else:
            QToolTip.hideText()

    def _draw_band(self, a, b) -> None:
        dpr = self.devicePixelRatioF()
        h = self.renderer.GetSize()[1]
        xs = [a[0] * dpr, b[0] * dpr]
        ys = [h - a[1] * dpr, h - b[1] * dpr]
        pts = vtk.vtkPoints()
        for px, py in ((xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1]),
                       (xs[0], ys[0])):
            pts.InsertNextPoint(px, py, 0)
        line = vtk.vtkPolyLine()
        line.GetPointIds().SetNumberOfIds(5)
        for i in range(5):
            line.GetPointIds().SetId(i, i)
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(line)
        poly = vtk.vtkPolyData()
        poly.SetPoints(pts)
        poly.SetLines(cells)
        if self._band_actor is None:
            mapper = vtk.vtkPolyDataMapper2D()
            self._band_actor = vtk.vtkActor2D()
            self._band_actor.SetMapper(mapper)
            self._band_actor.GetProperty().SetLineWidth(1.5)
            self.renderer.AddViewProp(self._band_actor)
        self._band_actor.GetMapper().SetInputData(poly)
        col = (0.1, 0.45, 0.85) if self._band_mode == "window" else (0.1, 0.6, 0.3)
        self._band_actor.GetProperty().SetColor(*col)
        self.render()

    def _remove_band(self) -> None:
        if self._band_actor is not None:
            self.renderer.RemoveViewProp(self._band_actor)
            self._band_actor = None
            self.render()
