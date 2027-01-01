"""Settings of the three result displays of a view window, and the numbers they draw (Qt-free, so they can be tested).

- ``DeformedOptions``: Display > Deformed Shape
- ``FrameOptions``: Display > Frame Forces/Stresses
- ``ShellOptions``: Display > Shell Forces/Stresses

Forces come from ``Analysis``, stresses from ``rafistruct.stresses``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from ..stresses import (FRAME_STRESSES, NOT_LINEAR, SHELL_FACE_STRESSES, SHELL_FORCE_COMPONENTS,
                        SHELL_STRESS_COMPONENTS, frame_stresses_at, shell_value, stress_points)
from .design_data import load_units
from .document import Document
from .results import FRAME_COMPONENTS, _stations, frame_diagram, frame_value_text

DEFORMED_COMPONENTS = ("U", "Ux", "Uy", "Uz")
BANDS = 14                              # colours of a contour that is not continuous
Range = Optional[Tuple[float, float]]   # None: from the smallest to the largest value


def _check_range(r: Range) -> None:
    if r is not None and not (all(math.isfinite(v) for v in r) and r[0] < r[1]):
        raise ValueError("Contour range: the minimum must be smaller than the maximum")


def _check_scale(s: Optional[float]) -> None:
    if s is not None and not (math.isfinite(s) and s > 0.0):
        raise ValueError("The scale factor must be greater than 0")


def _one_of(what: str, value, values) -> None:
    if value not in values:
        raise ValueError(f"{what} '{value}' is not one of {tuple(values)}")


@dataclass
class DeformedOptions:
    scale: Optional[float] = None       # None = automatic
    shadow: bool = True                 # the undeformed model
    cubic: bool = True                  # bent members; False: straight lines between the displaced nodes
    contours: bool = True
    component: str = "U"
    range: Range = None
    continuous: bool = True
    increments: int = 3                 # animation: pictures in a quarter of a cycle (3 = 30 degrees)
    positive_only: bool = False

    def check(self) -> "DeformedOptions":
        _one_of("Displacement", self.component, DEFORMED_COMPONENTS)
        _check_scale(self.scale)
        _check_range(self.range)
        if not 1 <= self.increments <= 30:
            raise ValueError("Animation: the number of increments must be from 1 to 30")
        return self

    def value(self, u: np.ndarray) -> np.ndarray:
        """The component of displacements (n x 3) that the contours show."""
        k = DEFORMED_COMPONENTS.index(self.component)
        return np.linalg.norm(u, axis=1) if k == 0 else u[:, k - 1]

    def phases(self) -> List[float]:
        """Factors on the displacements in one cycle of the animation."""
        n = 4 * self.increments
        s = [math.sin(2.0 * math.pi * k / n) for k in range(n)]
        return [abs(v) for v in s[:n // 2]] if self.positive_only else s


@dataclass
class FrameOptions:
    stress: bool = False
    component: str = "M3"               # force component
    stress_component: str = "S11"
    point: Union[int, str] = "maxmin"   # stress point, or "max", "min", "maxmin" over all points
    step: str = "both"                  # envelopes: "both", "max" or "min"
    scale: Optional[float] = None       # length in the drawing per unit of the value; None = automatic
    fill: str = "fill"                  # "fill", "contours" or "none"
    values: bool = True

    def check(self) -> "FrameOptions":
        _one_of("Force", self.component, FRAME_COMPONENTS)
        _one_of("Stress", self.stress_component, FRAME_STRESSES)
        _one_of("Step", self.step, ("both", "max", "min"))
        _one_of("Fill", self.fill, ("fill", "contours", "none"))
        if not isinstance(self.point, int):
            _one_of("Stress point", self.point, ("max", "min", "maxmin"))
        _check_scale(self.scale)
        return self

    @property
    def shown(self) -> str:
        return self.stress_component if self.stress else self.component

    def title(self) -> str:
        if not self.stress:
            return self.component
        p = {"max": "largest of all points", "min": "smallest of all points", "maxmin": "largest and smallest of all points"}
        return f"{self.stress_component}, {p.get(self.point, f'point {self.point}')}"

    def unit(self, m) -> str:
        u = load_units(m)
        return u["per_area"] if self.stress else u["moment"] if self.component in ("T", "M2", "M3") else u["force"]


@dataclass
class ShellOptions:
    stress: bool = False
    component: str = "M11"              # resultant force
    stress_component: str = "S11"
    top: bool = True                    # face of the stresses in the plane of the shell: +3 or -3
    step: str = "max"                   # envelopes: "max" or "min"
    range: Range = None
    averaging: str = "all"              # at the joints: "none", "all" or "groups"
    groups: Tuple[str, ...] = ()        # averaging "groups": only between shells of the same one of these
    deformed: bool = False              # on the deformed shape
    continuous: bool = False

    def check(self) -> "ShellOptions":
        _one_of("Force", self.component, SHELL_FORCE_COMPONENTS)
        _one_of("Stress", self.stress_component, SHELL_STRESS_COMPONENTS)
        _one_of("Step", self.step, ("max", "min"))
        _one_of("Averaging", self.averaging, ("none", "all", "groups"))
        _check_range(self.range)
        return self

    @property
    def shown(self) -> str:
        return self.stress_component if self.stress else self.component

    def title(self) -> str:
        if self.stress and self.stress_component in SHELL_FACE_STRESSES:
            return f"{self.stress_component}, {'top' if self.top else 'bottom'} face"
        return self.shown

    def unit(self, m) -> str:
        u = load_units(m)
        if self.stress:
            return u["per_area"]
        return f"{u['moment']}/{u['length']}" if self.component.startswith("M") else u["per_length"]


def available(component: str, envelope: bool) -> bool:
    """False for values that cannot be found from the largest and smallest results of an envelope or a response spectrum."""
    return not envelope or component not in NOT_LINEAR


# --- frames ------------------------------------------------------------------------------------------------------
def _pick(S: Dict[int, np.ndarray], o: FrameOptions, envelope: bool) -> Optional[List[float]]:
    """The values to draw at one station: one, or two (largest, smallest). None: not available for this section."""
    k = FRAME_STRESSES.index(o.stress_component)
    if isinstance(o.point, int):
        if o.point not in S:
            return None
        v = S[o.point]
        out = [v[0, k], v[1, k]] if envelope else [v[k]]
    else:
        if len(S) == 1:                                 # centroid only: not the largest stress of the section
            return None
        X = np.array(list(S.values()))[..., k]
        hi, lo = (X[:, 0].max(), X[:, 1].min()) if envelope else (X.max(), X.min())
        out = {"max": [hi], "min": [lo], "maxmin": [hi, lo]}[o.point]
        if envelope and o.point in ("max", "min"):
            return None if math.isnan(out[0]) else [float(out[0])]
    if envelope and o.step != "both":
        out = [out[0 if o.step == "max" else 1]]
    return None if any(math.isnan(v) for v in out) else [float(v) for v in out]


def frame_values(doc: Document, case: str, frame: str, o: FrameOptions, n: int = 21) -> Optional[Tuple[np.ndarray, List[np.ndarray]]]:
    """(stations, curves) of the diagram of one frame; None if its section has no such stress."""
    a, env = doc.analysis, doc.is_envelope(case)
    if not o.stress:
        xs, *curves = frame_diagram(doc, case, frame, o.component, n)
        if env and o.step != "both":
            curves = [curves[0 if o.step == "max" else 1]]
        return xs, curves
    if not available(o.stress_component, env):
        raise ValueError(f"{o.stress_component} is not available for '{case}': the largest and smallest forces do not act together")
    el = a.elements[frame]
    lo, hi = el.clear
    xs = _stations(doc, case, frame, el.L, n)
    if frame in a.profiles:             # the stress jumps where the section does
        eps = 1e-6 * el.L
        xs = np.array(sorted({*xs, *(x + s for x in a.profiles[frame].breaks[1:-1] for s in (-eps, eps))}))
    xs = np.array(sorted({lo, hi, *(x for x in xs if lo < x < hi)}))
    rows = [_pick(frame_stresses_at(a, case, frame, x), o, env) for x in xs]
    if any(r is None for r in rows):
        return None
    return xs, list(np.array(rows).T)


def frame_text(doc: Document, case: str, frame: str, o: FrameOptions, x: float) -> str:
    """The value at a distance x from end i, as shown next to the mouse."""
    env = doc.is_envelope(case)
    if not o.stress and (not env or o.step == "both"):
        return frame_value_text(doc, case, frame, o.component, x)
    unit, length = o.unit(doc.model), load_units(doc.model)["length"]
    if o.stress:
        v = _pick(frame_stresses_at(doc.analysis, case, frame, x), o, env)
        if v is None:
            return ""
    else:
        r = doc.analysis.frame_forces_at(case, frame, x, relative=False)
        k = FRAME_COMPONENTS.index(o.component)
        v = [r[0 if o.step == "max" else 1][k]]
    value = f"max {v[0]:.5g}, min {v[1]:.5g}" if len(v) == 2 else f"{v[0]:.5g}"
    return f"{frame}, x = {x:.3f} {length}\n{o.shown} = {value} {unit}"


def point_numbers(doc: Document) -> List[int]:
    """Stress points of the sections of the model."""
    return sorted({k for s in doc.model.sections.values() for k in stress_points(s)})


# --- shells ------------------------------------------------------------------------------------------------------
def shell_corner_values(doc: Document, case: str, o: ShellOptions) -> Dict[str, List[float]]:
    """{shell: values at its four corners} for all shells, averaged at the joints as chosen. The component itself is averaged:
    at a joint between shells with different local axes use no averaging or groups."""
    a, m, env = doc.analysis, doc.model, doc.is_envelope(case)
    if not available(o.shown, env):
        raise ValueError(f"{o.shown} is not available for '{case}': the largest and smallest forces do not act together")
    cache = doc.__dict__.setdefault("_res_cache", {})
    key = (id(a), case, o.stress, o.shown, o.top, o.step)
    if key not in cache:
        if len(cache) > 50:
            cache.clear()
        which = 0 if o.step == "max" else 1
        raw = {}
        for s in m.shells:
            v = [shell_value(a, case, s, k, o.shown, o.stress, o.top) for k in range(4)]
            raw[s] = [x[which] for x in v] if env else v
        cache[key] = raw
    raw = cache[key]
    if o.averaging == "none":
        return raw

    groups = {g: {n for kind, n in m.groups[g].members() if kind == "shell"} for g in o.groups if g in m.groups}

    def together(s: str):
        """Shells with the same answer are averaged with each other."""
        if o.averaging == "all":
            return ""
        return next((("group", g) for g, members in groups.items() if s in members), ("shell", s))

    sums: Dict[tuple, List[float]] = {}
    keys = {s: together(s) for s in raw}
    for s, v in raw.items():
        for n, x in zip(m.shells[s].nodes, v):
            sums.setdefault((keys[s], n), []).append(x)
    return {s: [float(np.mean(sums[keys[s], n])) for n in m.shells[s].nodes] for s in raw}


def shells_with_other_axes(doc: Document, shells: Sequence[str]) -> bool:
    """True if shells that share a joint have different planes or directions of axis 1, so that an average of their components has
    no meaning."""
    a, seen = doc.analysis, {}
    for s in shells:
        R = a.shell_elements[s].R_s
        for n in doc.model.shells[s].nodes:
            if not np.allclose(seen.setdefault(n, R), R, atol=0.05):
                return True
    return False
