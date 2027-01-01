"""Saved views and limits of a view (ROADMAP 16.2). Qt-free.

A saved view is kept in the model file. It is not part of undo: saving one changes neither the model nor its results. Its
lengths stay in the unit they were saved in and are converted when the view is shown."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import numpy as np

from ..design.units import LENGTH_TO_MM
from .display import DisplayOptions

VIEWS = ("3D", "XY", "XZ", "YZ")
Limits = Tuple[Tuple[float, float], ...]        # (lowest, highest) of X, Y, Z; infinite: no limit
NO_LIMITS: Limits = ((-math.inf, math.inf),) * 3


def check_limits(limits: Sequence[Sequence[float]]) -> Optional[Limits]:
    """None if nothing is limited."""
    out = tuple((float(a), float(b)) for a, b in limits)
    for axis, (a, b) in zip("XYZ", out):
        if not a <= b:
            raise ValueError(f"Limits of {axis}: the lowest value must not be greater than the highest")
    return None if out == NO_LIMITS else out


def inside(limits: Optional[Limits], P: np.ndarray, tol: float) -> np.ndarray:
    """Which points lie within the limits."""
    P = np.atleast_2d(P)
    if limits is None:
        return np.ones(len(P), bool)
    L = np.array(limits)
    return ((P >= L[:, 0] - tol) & (P <= L[:, 1] + tol)).all(axis=1)


def scaled(limits: Optional[Limits], k: float) -> Optional[Limits]:
    return None if limits is None else tuple((a * k, b * k) for a, b in limits)


@dataclass
class Camera:
    position: Tuple[float, ...]
    focus: Tuple[float, ...]
    up: Tuple[float, ...]
    parallel: bool
    scale: float                # half of the height of the window in the model, parallel projection
    angle: float                # of the view in degrees, perspective


@dataclass
class NamedView:
    name: str
    view: str                                   # one of VIEWS
    camera: Camera
    level: Optional[float] = None               # coordinate of the plane; None in 3D
    limits: Optional[Limits] = None
    options: DisplayOptions = field(default_factory=DisplayOptions)
    length: Optional[str] = None                # unit of length

    def factor(self, length: Optional[str]) -> float:
        """Number in the unit length = number of this view x factor."""
        return LENGTH_TO_MM[self.length] / LENGTH_TO_MM[length] if self.length and length else 1.0

    def in_unit(self, length: Optional[str]) -> "NamedView":
        k, c = self.factor(length), self.camera
        return NamedView(self.name, self.view, Camera(tuple(k * x for x in c.position), tuple(k * x for x in c.focus), c.up,
                                                      c.parallel, k * c.scale, c.angle),
                         None if self.level is None else k * self.level, scaled(self.limits, k), self.options, length)

    def to_dict(self) -> dict:
        d = {"name": self.name, "view": self.view, "camera": {k: list(v) if isinstance(v, tuple) else v
                                                              for k, v in vars(self.camera).items()},
             "level": self.level, "options": self.options.to_dict(), "length": self.length}
        d["limits"] = None if self.limits is None else [[x if math.isfinite(x) else None for x in pair] for pair in self.limits]
        return d

    @staticmethod
    def from_dict(d: dict) -> "NamedView":
        name = d.get("name") if isinstance(d, dict) else None
        try:
            c = d["camera"]
            cam = Camera(*(tuple(float(x) for x in c[k]) for k in ("position", "focus", "up")), bool(c["parallel"]),
                         float(c["scale"]), float(c["angle"]))
            lim = d.get("limits")
            if lim is not None:
                lim = check_limits([(-math.inf if a is None else a, math.inf if b is None else b) for a, b in lim])
            level, length = d.get("level"), d.get("length")
            if not name or d["view"] not in VIEWS or (level is None) != (d["view"] == "3D") or \
                    (length is not None and length not in LENGTH_TO_MM) or \
                    any(len(v) != 3 for v in (cam.position, cam.focus, cam.up)) or (lim is not None and len(lim) != 3) or \
                    not np.isfinite([*cam.position, *cam.focus, *cam.up, cam.scale, cam.angle, level or 0.0]).all():
                raise ValueError("a value is missing or out of range")
            return NamedView(str(name), d["view"], cam, None if level is None else float(level), lim,
                             DisplayOptions.from_dict(d.get("options")), length)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"The model file has an invalid saved view '{name}': {exc}") from exc


def put(views: List[NamedView], new: NamedView) -> None:
    """Add a view, or replace the one with the same name."""
    for k, v in enumerate(views):
        if v.name == new.name:
            views[k] = new
            return
    views.append(new)
