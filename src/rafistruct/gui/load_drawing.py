"""Draws the loads of a case in a view window (Display > Assigned Loads). The numbers come from ``load_display``.

The length of an arrow follows the load: the largest load of its kind in the case (joint forces, span point loads,
loads per length, loads per area) has the full length, in every window.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pyvista as pv

from ..shell import shell_local_axes
from . import load_display as LD
from .design_data import load_units
from .results import frame_axes

GLOBAL = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1), "GRAVITY": (0, 0, -1)}
ARROW = 0.05                # length of the longest arrow, of the size of the model
SMALLEST = 0.02             # shorter arrows (of the full length) are not drawn
TEXT = "#8B3A00"
SHORT = {LD.SHELL_TEMPERATURE: "ΔT", LD.SHELL_GRADIENT: "∇3", "frame_temperature": "ΔT", "frame_gradient_2": "∇2", "frame_gradient_3": "∇3"}


def _direction(d: str, R: np.ndarray) -> np.ndarray:
    d = d.upper()
    return np.array(GLOBAL[d], float) if d in GLOBAL else R[int(d) - 1]


def _largest(values) -> float:
    return max((abs(v) for v in values), default=0.0) or 1.0


class LoadDrawing:
    def __init__(self, view, fmt):
        self.view, self.fmt, self.o = view, fmt, view.loads
        self.doc, self.m = view.doc, view.doc.model
        self.lc = self.m.load_cases[view._case()]
        self.L = ARROW * self.doc.size()
        self.nodes = {n for n, _ in view._pick_nodes}
        self.frames: Dict[str, np.ndarray] = dict(view._pick_frames)
        self.shells: Dict[str, np.ndarray] = dict(view._pick_shells)
        self.starts: List[np.ndarray] = []
        self.arrows: List[np.ndarray] = []
        self.lines: List[np.ndarray] = []
        self.moments: List[np.ndarray] = []
        self.labels: List[Tuple[np.ndarray, str]] = []
        self.notes: List[str] = []

    def arrow(self, tip: np.ndarray, v: np.ndarray) -> None:
        """v: direction times the size, 1 = the longest arrow. The tip is at the loaded point."""
        if np.linalg.norm(v) >= SMALLEST:
            self.starts.append(tip - v * self.L)
            self.arrows.append(v)

    def label(self, p: np.ndarray, text: str) -> None:
        self.labels.append((np.asarray(p, float), text))

    def note(self, what: str, values, unit: str) -> None:
        """A line of the legend: the smallest and the largest value in this window."""
        if values:
            lo, hi = min(values), max(values)
            self.notes.append(f"{what}: {self.fmt(lo)}{f' to {self.fmt(hi)}' if LD.varies((lo, hi)) else ''} {unit}")

    # ---- joints
    def joints(self) -> None:
        u, fmt, L = load_units(self.m), self.fmt, self.L
        loads = LD.joint_loads(self.lc)
        top = _largest(np.linalg.norm(v[:3]) for v in loads.values())
        shown = False
        for n, v in loads.items():
            if n not in self.nodes:
                continue
            shown = True
            p, f = np.array(self.m.nodes[n].xyz), np.array(v[:3])
            size = np.linalg.norm(f)
            if size:
                self.arrow(p, f / top)
                self.label(p - f / size * L * (size / top + 0.1), ", ".join(f"{k}={fmt(x)}" for k, x in zip(("FX", "FY", "FZ"), f) if x))
            if any(v[3:]):
                self.moments.append(p)
                self.label(p + np.array([0, 0, L * 0.4]), ", ".join(f"{k}={fmt(x)}" for k, x in zip(("MX", "MY", "MZ"), v[3:]) if x))
        if shown:
            self.notes.append(f"Joint loads in {u['force']}, {u['moment']}")
        for g in self.lc.ground:
            if g.node not in self.nodes:
                continue
            p, d = np.array(self.m.nodes[g.node].xyz), np.array(g.values[:3], float)
            if d.any():                                 # from the support in the direction it moves
                d /= np.linalg.norm(d)
                self.arrow(p + d * L, d)
            text = [f"{k}={fmt(x)} {u['length']}" for k, x in zip(("UX", "UY", "UZ"), g.values[:3]) if x]
            text += [f"{k}={fmt(x)} rad" for k, x in zip(("RX", "RY", "RZ"), g.values[3:]) if x]
            if text:
                self.label(p + np.array([0, 0, -L * 1.2]), "Settlement " + ", ".join(text))

    # ---- frames
    def frame_forces(self) -> None:
        fmt, L, u = self.fmt, self.L, load_units(self.m)
        lines = LD.line_loads(self.doc, self.lc)
        top = _largest(v for segments in lines.values() for s in segments for v in (s.va, s.vb))
        shown = {k: v for k, v in lines.items() if k[0] in self.frames}
        for (f, direction), segments in shown.items():
            P = self.frames[f]
            R, Lf = frame_axes(self.doc, f)
            d, name = _direction(direction, R) / top, f" ({direction})"
            at = lambda x: P[0] + (P[1] - P[0]) * x
            tail = lambda x, v: at(x) - d * v * L
            text = lambda x, v: self.label(tail(x, v) - d * np.sign(v) * top * L * 0.12, fmt(v) + name)
            before = None
            for s in segments:
                for t in np.linspace(0.0, 1.0, int(np.clip(round(Lf * (s.b - s.a) / (0.6 * L)), 2, 9))):
                    self.arrow(at(s.a + (s.b - s.a) * t), d * (s.va + (s.vb - s.va) * t))
                self.lines.append(np.array([at(s.a), tail(s.a, s.va), tail(s.b, s.vb), at(s.b)]))
                if not LD.varies((s.va, s.vb)):
                    text((s.a + s.b) / 2, s.va)
                else:
                    if s.va and before != (s.a, s.va):
                        text(s.a, s.va)
                    if s.vb:
                        text(s.b, s.vb)
                before = (s.b, s.vb)
        self.note("Line loads on frames", [v for segments in shown.values() for s in segments for v in (s.va, s.vb)], u["per_length"])
        points = LD.point_loads(self.doc, self.lc, False)
        top = _largest(v for *_, v in points)
        shown = [p for p in points if p[0] in self.frames]
        for f, direction, x, v in shown:
            P = self.frames[f]
            d, p = _direction(direction, frame_axes(self.doc, f)[0]), P[0] + (P[1] - P[0]) * x
            self.arrow(p, d * v / top)
            self.label(p - d * L * (v / top + 0.12 * np.sign(v)), f"{fmt(v)} ({direction})")
        self.note("Point loads on frames", [v for *_, v in shown], u["force"])

    def frame_moments(self) -> None:
        shown = [p for p in LD.point_loads(self.doc, self.lc, True) if p[0] in self.frames]
        for f, direction, x, v in shown:
            P = self.frames[f]
            p = P[0] + (P[1] - P[0]) * x
            self.moments.append(p)
            self.label(p + np.array([0, 0, self.L * 0.4]), f"M{direction}={self.fmt(v)}")
        self.note("Moments on frames", [v for *_, v in shown], load_units(self.m)["moment"])

    def frame_temperatures(self, kinds: List[str]) -> None:
        text: Dict[str, List[str]] = {}
        for kind in kinds:
            shown = {f: v for f, v in LD.frame_temperatures(self.m, self.lc, kind).items() if f in self.frames}
            for f, (i, j) in shown.items():
                value = self.fmt(i) + (f" to {self.fmt(j)}" if LD.varies((i, j)) else "")
                text.setdefault(f, []).append(value if len(kinds) == 1 else f"{SHORT[kind]}={value}")
            self.note(f"Frames, {LD.TYPES[kind].lower()} {SHORT[kind]}", [x for v in shown.values() for x in v], LD.unit_of(kind, self.m))
        for f, t in text.items():
            self.label(self.frames[f].mean(0), ", ".join(t))

    # ---- shells
    def shell_loads(self, kinds: List[str]) -> None:
        """Arrows, and one text per shell with all its loads, so that no value covers another one."""
        o, fmt = self.o, self.fmt
        items: List[Tuple[str, str, Tuple[float, ...], str]] = []        # shell, name of the load, corner values, unit
        uniform = LD.uniform_loads(self.lc) if LD.SHELL_UNIFORM in kinds else {}
        pressure = LD.pressures(self.m, self.lc) if LD.SHELL_PRESSURE in kinds else {}
        # one scale for all loads per area of the case, whatever is chosen
        top = _largest([*(v for q in LD.uniform_loads(self.lc).values() for v in q.values()),
                        *(v for q in LD.pressures(self.m, self.lc).values() for c in q.values() for v in c)])
        for s, by_direction in uniform.items():
            if s not in self.shells:
                continue
            P = self.shells[s]
            for direction, v in by_direction.items():
                if o.type == LD.SHELL_UNIFORM and o.direction not in (None, direction):
                    continue
                self.arrow(P.mean(0), _direction(direction, shell_local_axes(P, self.m.shells[s].angle)) * v / top)
                items.append((s, f"Uniform load on shells ({direction})", (v,) * 4, direction))
        for s, by_face in pressure.items():
            if s not in self.shells:
                continue
            P = self.shells[s]
            for face, q in by_face.items():
                if o.type == LD.SHELL_PRESSURE and o.face not in (None, face):
                    continue
                d = shell_local_axes(P)[2] * (1 if face == "bottom" else -1) / top
                if LD.varies(q):
                    for p, v in zip(self.inside(P), q):
                        self.arrow(p, d * v)
                else:
                    self.arrow(P.mean(0), d * q[0])
                items.append((s, f"Pressure on the {face} face of shells", q, face))
        for kind in kinds:
            if kind in LD.SHELL_TEMPERATURES:
                items += [(s, f"Shells, {LD.TYPES[kind].lower()} {SHORT[kind]}", q, SHORT[kind])
                          for s, q in LD.shell_temperatures(self.m, self.lc, kind).items() if s in self.shells]
        by_name: Dict[str, List[float]] = {}
        for _, name, q, short in items:
            by_name.setdefault(name, []).extend(q)
        units = {**{f"Shells, {LD.TYPES[k].lower()} {SHORT[k]}": LD.unit_of(k, self.m) for k in LD.SHELL_TEMPERATURES}}
        for name, values in by_name.items():
            self.note(name, values, units.get(name, load_units(self.m)["per_area"]))
        tag = (lambda short: f" ({short})") if len(by_name) > 1 else (lambda short: "")
        at_centre: Dict[str, List[str]] = {}
        at_corner: Dict[Tuple[str, int], List[str]] = {}
        averages = False
        for s, _, q, short in items:
            if o.corners and LD.varies(q):
                for k, v in enumerate(q):
                    at_corner.setdefault((s, k), []).append(fmt(v) + tag(short))
            else:
                averages |= LD.varies(q)
                at_centre.setdefault(s, []).append(fmt(LD.centre(q)) + tag(short))
        for s, t in at_centre.items():
            self.label(self.shells[s].mean(0), ", ".join(t))
        for (s, k), t in at_corner.items():
            self.label(self.inside(self.shells[s])[k], ", ".join(t))
        if averages and o.values:
            self.notes.append("The value on a shell is the one at its centre")

    @staticmethod
    def inside(P: np.ndarray) -> np.ndarray:
        """Points a little inside the corners, so that neighbouring shells can be told apart."""
        return P + 0.25 * (P.mean(0) - P)

    def contours(self) -> None:
        o, view = self.o, self.view
        values = {s: q for s, q in LD.contour_values(self.m, self.lc, o).items() if s in self.shells}
        if not values:
            return
        view.remove_actor("shells_0", render=False)     # faded shells have one colour; over the contours they would change theirs
        view._draw_shells(True, skip=values.keys())
        n = len(values)
        poly = pv.PolyData(np.vstack([self.shells[s] for s in values]),
                           faces=np.hstack([np.full((n, 1), 4), np.arange(4 * n).reshape(n, 4)]).ravel())
        poly["values"] = np.array(list(values.values())).ravel()
        lo, hi = float(poly["values"].min()), float(poly["values"].max())
        if not LD.varies((lo, hi)):
            lo, hi = min(lo, 0.0), max(hi, 0.0)
        view.add_mesh(poly, scalars="values", cmap=view._contour_colors("shell_contours", False), show_edges=view.opts.edges,
                      edge_color="#666666", line_width=0.5, name="load_contours", pickable=False, lighting=False,
                      scalar_bar_args=view._bar_args(LD.unit_of(o.type, self.m)), **view._contour_args((lo, hi), False))

    # ---- all
    def draw(self) -> None:
        o, view = self.o.check(), self.view
        if o.shows(LD.JOINT):
            self.joints()
        if o.shows(LD.FRAME_FORCES):
            self.frame_forces()
        if o.shows(LD.FRAME_MOMENTS):
            self.frame_moments()
        self.frame_temperatures([k for k in LD.FRAME_TEMPERATURES if o.shows(k)])
        self.shell_loads([k for k in LD.SHELL_TYPES if o.shows(k)])
        if o.contours:
            self.contours()
            self.arrows, self.starts = [], []
        if o.type != LD.ALL and not self.notes and not self.labels:
            self.notes.append(f"{LD.TYPES[o.type]}: none in this window")
        color = view.paint("loads")
        if self.arrows:
            pd = pv.PolyData(np.array(self.starts))
            pd["v"] = np.array(self.arrows)
            view.add_mesh(pd.glyph(orient="v", scale="v", factor=self.L, geom=pv.Arrow(tip_length=0.3, tip_radius=0.1, shaft_radius=0.03)),
                          color=color, name="load_arrows", pickable=False)
        if self.lines:
            n = len(self.lines)
            view.add_mesh(pv.PolyData(np.vstack(self.lines), lines=np.hstack([np.full((n, 1), 4), np.arange(4 * n).reshape(n, 4)]).ravel()),
                          color=color, line_width=1.5, name="load_lines", pickable=False)
        if self.moments:
            view.add_mesh(pv.merge([pv.Disc(center=p, inner=view._gs * 0.9, outer=view._gs * 1.3, normal=(0, 1, 0)) for p in self.moments]),
                          color=color if "loads" in view._colors.changes else "#8E44AD", name="load_moments", pickable=False)
        if self.labels and o.values:
            view.add_point_labels(np.array([p for p, _ in self.labels]), [t for _, t in self.labels], font_size=10,
                                  text_color="#101010" if o.contours else TEXT, justification_horizontal="center", shape=None, show_points=False, always_visible=True, name="load_labels")
            if len(self.labels) > 60:
                self.notes.append("Values that would cover others are left out: zoom in to see them")
        if self.notes:
            view.add_text("\n".join(self.notes[:12]), position="lower_right", font_size=9, color=TEXT, name="load_legend")
        if self.lc.self_weight and o.type == LD.ALL:
            view.add_text(f"Includes self weight x {self.lc.self_weight:g}", position="lower_left", font_size=9, color="#8B1A10", name="sw_note")
