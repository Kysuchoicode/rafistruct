"""Response spectra: the horizontal design spectra of TCVN 9386-1:2025, EN 1998-1:2004 and ASCE 7-16, and tables given by the
user (roadmap steps 11 and 16.5).

Spectral accelerations are given as a fraction of g, periods in seconds. TCVN 9386-1:2025 follows EN 1998-1:2004: same formulas,
same numbers of the clauses, and its table values are the recommended ones of EN 1998-1.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np

# kind -> name of the code; its spectra are horizontal ones
CODES = {"tcvn9386": "TCVN 9386-1:2025", "en1998": "EN 1998-1:2004", "asce7-16": "ASCE 7-16"}
SPECTRUM_KINDS = (*CODES, "table")
# TCVN 9386-1:2025 and EN 1998-1:2004 Tables 3.2 (type 1) and 3.3 (type 2): ground type -> S, TB, TC, TD (seconds)
GROUND = {
    1: {"A": (1.0, 0.15, 0.4, 2.0), "B": (1.2, 0.15, 0.5, 2.0), "C": (1.15, 0.20, 0.6, 2.0),
        "D": (1.35, 0.20, 0.8, 2.0), "E": (1.4, 0.15, 0.5, 2.0)},
    2: {"A": (1.0, 0.05, 0.25, 1.2), "B": (1.35, 0.05, 0.25, 1.2), "C": (1.5, 0.10, 0.25, 1.2),
        "D": (1.8, 0.10, 0.30, 1.2), "E": (1.6, 0.05, 0.25, 1.2)},
}
BETA = 0.2          # TCVN 9386-1:2025 and EN 1998-1:2004 3.2.2.5(4): lower bound factor of the horizontal design spectrum


@dataclass
class Spectrum:
    """Acceleration spectrum Sa / g over the period.

    kind "tcvn9386": horizontal design spectrum of TCVN 9386-1:2025 3.2.2.5(4). ag: design ground acceleration on ground
    type A divided by g, with the importance factor (ag = gamma_I agR); ground: "A" to "E" (S1 and S2 need their own study,
    Table 3.3 note 2); shape: 1 or 2 (type 1 or type 2 spectrum); q: behaviour factor; beta: lower bound factor.
    kind "en1998": the same for EN 1998-1:2004. soil: S, TB, TC, TD of the National Annex, None: the recommended values of Table 3.2
    or 3.3 for the ground type; beta is a value of the National Annex too, 0.2 recommended.
    kind "asce7-16": design response spectrum of ASCE 7-16 11.4.6. SDS, SD1: design spectral accelerations / g (11.4.5); TL: long-period
    transition period (11.4.6). Not divided by R / Ie: that is the factor Ie / R of the response spectrum case (12.9.1.2).
    kind "table": points (T, Sa / g) with straight lines between them, constant before the first and after the last point.
    """

    name: str
    kind: str = "tcvn9386"
    ag: Optional[float] = None
    ground: str = "B"
    shape: int = 1
    q: float = 1.5
    beta: float = BETA
    points: List[Tuple[float, float]] = field(default_factory=list)
    soil: Optional[Tuple[float, float, float, float]] = None
    SDS: Optional[float] = None
    SD1: Optional[float] = None
    TL: Optional[float] = None

    def check(self) -> "Spectrum":
        who = f"Spectrum '{self.name}'"
        if self.kind not in SPECTRUM_KINDS:
            raise ValueError(f"{who}: kind '{self.kind}' is not one of {SPECTRUM_KINDS}")
        if self.kind == "table":
            self.points = [(float(t), float(a)) for t, a in self.points]
            if len(self.points) < 2:
                raise ValueError(f"{who}: at least 2 points (T, Sa/g) are needed")
            if not all(math.isfinite(v) and v >= 0.0 for p in self.points for v in p):
                raise ValueError(f"{who}: periods and accelerations must be numbers >= 0")
            if any(b[0] <= a[0] for a, b in zip(self.points, self.points[1:])):
                raise ValueError(f"{who}: the periods must increase from point to point")
            return self
        if self.kind == "asce7-16":
            for k in ("SDS", "SD1", "TL"):
                setattr(self, k, self._positive(k, getattr(self, k)))
            if self.SD1 / self.SDS > self.TL:
                raise ValueError(f"{who}: TS = SD1 / SDS = {self.SD1 / self.SDS:.3g} s must not be larger than TL = {self.TL:g} s")
            return self
        if self.soil is not None:
            if self.kind != "en1998":
                raise ValueError(f"{who}: own values of S, TB, TC, TD are only for EN 1998-1 (National Annex)")
            if len(self.soil) != 4:
                raise ValueError(f"{who}: soil needs the four values S, TB, TC, TD")
            self.soil = tuple(self._positive(k, v) for k, v in zip(("S", "TB", "TC", "TD"), self.soil))
            if not self.soil[1] <= self.soil[2] <= self.soil[3]:
                raise ValueError(f"{who}: the periods must be TB <= TC <= TD")
        if self.ground not in GROUND[1]:
            raise ValueError(f"{who}: ground type '{self.ground}' is not one of {tuple(GROUND[1])}"
                             " (S1 and S2 need a study of the site, use a table)")
        if self.shape not in GROUND:
            raise ValueError(f"{who}: the spectrum type must be 1 or 2, got {self.shape!r}")
        if self.ag is None:
            raise ValueError(f"{who}: the design ground acceleration ag/g is required")
        for k in ("ag", "q", "beta"):
            setattr(self, k, self._positive(k, getattr(self, k)))
        if self.q < 1.0:
            raise ValueError(f"{who}: the behaviour factor q must be >= 1, got {self.q:g}")
        return self

    def _positive(self, name: str, value) -> float:
        if value is None:
            raise ValueError(f"Spectrum '{self.name}': {name} is required")
        value = float(value)
        if not (math.isfinite(value) and value > 0.0):
            raise ValueError(f"Spectrum '{self.name}': {name} must be > 0, got {value}")
        return value

    @property
    def code(self) -> str:
        """Name of the code; "" for a table."""
        return CODES.get(self.kind, "")

    @property
    def _soil(self) -> Tuple[float, float, float, float]:
        return self.soil or GROUND[self.shape][self.ground]

    @property
    def periods(self) -> Tuple[float, ...]:
        """Periods (seconds) where the formula changes: TB, TC, TD, or T0, TS, TL of ASCE 7-16; the points of a table."""
        if self.kind == "table":
            return tuple(t for t, _ in self.points)
        if self.kind == "asce7-16":
            return 0.2 * self.SD1 / self.SDS, self.SD1 / self.SDS, self.TL                  # 11.4.6
        return self._soil[1:]

    @property
    def corner(self) -> Optional[float]:
        """TC (seconds) of TCVN 9386-1 and EN 1998-1; None for the others, whose rules do not use it."""
        return None if self.kind in ("table", "asce7-16") else self._soil[2]

    def value(self, T: float) -> float:
        """Sa / g at the period T."""
        if self.kind == "table":
            return float(np.interp(T, *zip(*self.points)))
        if self.kind == "asce7-16":
            T0, TS, TL = self.periods
            if T < T0:
                return self.SDS * (0.4 + 0.6 * T / T0)                                      # ASCE 7-16 (11.4-5)
            if T <= TS:
                return self.SDS                                                             # 11.4.6, item 2
            if T <= TL:
                return self.SD1 / T                                                         # (11.4-6)
            return self.SD1 * TL / T ** 2                                                   # (11.4-7)
        S, TB, TC, TD = self._soil                      # equations of TCVN 9386-1:2025 and EN 1998-1:2004, the same numbers
        a = self.ag * S
        if T <= TB:
            return a * (2.0 / 3.0 + T / TB * (2.5 / self.q - 2.0 / 3.0))                # (3.13)
        if T <= TC:
            return a * 2.5 / self.q                                                     # (3.14)
        if T <= TD:
            return max(a * 2.5 / self.q * TC / T, self.beta * self.ag)                  # (3.15)
        return max(a * 2.5 / self.q * TC * TD / T ** 2, self.beta * self.ag)            # (3.16)
