"""Conversion of model units to the design units N, mm, MPa (roadmap step 3.2).

This module is the only place in ``rafistruct.design`` that converts units. Design code modules
receive every quantity already in N, mm and MPa (N/mm2).

Exact conversion factors (NIST Special Publication 811, 2008 edition, "Guide for the Use of the
International System of Units", Appendix B.8 and B.9):
- 1 kgf = 9.806 65 N; 1 tonf (metric tonne-force) = 1000 kgf;
- 1 lbf = 4.448 221 615 260 5 N; 1 kip = 1000 lbf;
- 1 in = 25.4 mm; 1 ft = 12 in = 304.8 mm.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from ..model import REBAR_AREAS, Material, Model, Section, check_units

FORCE_TO_N: Dict[str, float] = {
    "N": 1.0,
    "kN": 1000.0,
    "kgf": 9.80665,
    "tonf": 9806.65,
    "lb": 4.4482216152605,
    "kip": 4448.2216152605,
}
LENGTH_TO_MM: Dict[str, float] = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8}


@dataclass(frozen=True)
class DesignUnits:
    """Factors from model units to N and mm: value_design = value_model * factor."""

    units: str
    force: float    # model force -> N
    length: float   # model length -> mm

    @staticmethod
    def of(units: Optional[str], owner: str = "model") -> "DesignUnits":
        if units is None:
            raise ValueError(f"Model '{owner}': units are not declared (set Model.units, for example "
                             "'kN-m'); the design checks do not guess units")
        f, l = check_units(units).split("-")
        return DesignUnits(units, FORCE_TO_N[f], LENGTH_TO_MM[l])

    @staticmethod
    def from_model(model: Model) -> "DesignUnits":
        return DesignUnits.of(model.units, model.name)

    @property
    def stress(self) -> float:      # force/length2 -> MPa
        return self.force / self.length ** 2

    @property
    def moment(self) -> float:      # force*length -> N mm
        return self.force * self.length

    def length_power(self, n: int) -> float:   # length^n -> mm^n
        return self.length ** n

    def section(self, s: Section) -> Dict[str, object]:
        """Section properties in mm (None stays None)."""
        def c(v, n):
            return None if v is None else v * self.length ** n
        dims = None if s.dims is None else {k: v * self.length for k, v in s.dims.items()}
        rebar = None
        if s.rebar is not None:
            powers = {**{k: 1 for k in ("bar_diameter", "cover", "cover_top", "cover_bottom", "tie_diameter",
                                        "tie_spacing")}, **{k: 2 for k in REBAR_AREAS}}
            rebar = {k: c(v, powers[k]) if k in powers else v for k, v in vars(s.rebar).items()}
        return {"name": s.name, "shape": s.shape, "dims": dims, "A": c(s.A, 2), "As2": c(s.As2, 2),
                "As3": c(s.As3, 2), "I2": c(s.I2, 4), "I3": c(s.I3, 4), "I23": c(s.I23, 4), "J": c(s.J, 4),
                "Wel2": c(s.Wel2, 3), "Wel3": c(s.Wel3, 3), "Wpl2": c(s.Wpl2, 3), "Wpl3": c(s.Wpl3, 3),
                "Iw": c(s.Iw, 6), "rebar": rebar, "source": s.source}

    def material(self, m: Material) -> Dict[str, object]:
        """Material properties in MPa (None stays None); unit weight in N/mm3."""
        def c(v):
            return None if v is None else v * self.stress
        return {"name": m.name, "E": c(m.E), "G": c(m.G), "nu": m.nu,
                "weight": m.weight * self.force / self.length ** 3,
                "fy": c(m.fy), "fu": c(m.fu), "fc": c(m.fc), "fyr": c(m.fyr), "fyw": c(m.fyr if m.fyw is None else m.fyw), "grade": m.grade,
                "concrete_class": m.concrete_class, "rebar_grade": m.rebar_grade, "tie_grade": m.tie_grade or m.rebar_grade}


# Units shown in the design report: (factor from N, mm, MPa; unit name)
REPORT_UNITS: Dict[str, Tuple[float, str]] = {
    "force": (1e-3, "kN"), "moment": (1e-6, "kNm"), "stress": (1.0, "MPa"), "length": (1e-3, "m"),
    "area": (1.0, "mm²"),
    "number": (1.0, ""),                       # slenderness and other values without a unit
}


def report_value(value: float, quantity: str) -> Tuple[float, str]:
    """A design value (N, mm, MPa) in the unit shown in the design report."""
    if quantity not in REPORT_UNITS:
        raise ValueError(f"Report quantity '{quantity}' is not one of {tuple(REPORT_UNITS)}")
    k, unit = REPORT_UNITS[quantity]
    return value * k, unit
