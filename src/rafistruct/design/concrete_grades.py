"""Concrete classes and reinforcing steel of TCVN 5574:2018 "Design of concrete and reinforced concrete structures"
(roadmap step 13.3).

Heavy concrete, B15 to B60: Table 6 (strengths of the second group of limit states), Table 7 (design strengths, with
gamma_b = 1.3 and gamma_bt = 1.5), Table 10 (modulus of elasticity). Bars to TCVN 1651-1:2008 and TCVN 1651-2:2008:
Tables 12, 13 and 14. The tables hold rounded values, which are used as printed. Stresses in MPa, diameters in mm.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from .units import DesignUnits

ES = 2.0e5                  # 6.2.3.3
NU_CONCRETE = 0.2           # 6.1.3.5
EXPANSION_CONCRETE = 1e-5   # 6.1.3.6, per degree Celsius


@dataclass(frozen=True)
class ConcreteClass:
    """B: compressive strength class; Rb, Rbt: design strengths, Table 7; Rbt_ser: Table 6; Eb: Table 10."""

    name: str
    Rb: float
    Rbt: float
    Rbt_ser: float
    Eb: float


@dataclass(frozen=True)
class RebarGrade:
    """Rsn: Table 12; Rs, Rsc: Table 13 (Rsc: the value in brackets, for short-term loads, which is the smaller one);
    Rsw: Table 14; d_max: greatest diameter of Table 12 (the smallest is 6 mm)."""

    name: str
    Rsn: float
    Rs: float
    Rsc: float
    Rsw: float
    d_max: float


CONCRETE_CLASSES: Dict[str, ConcreteClass] = {f"B{b}": ConcreteClass(f"B{b}", rb, rbt, ser, eb * 1000.0) for b, rb, rbt, ser, eb in (
    (15, 8.5, 0.75, 1.10, 24.0), (20, 11.5, 0.90, 1.35, 27.5), (25, 14.5, 1.05, 1.55, 30.0), (30, 17.0, 1.15, 1.75, 32.5),
    (35, 19.5, 1.30, 1.95, 34.5), (40, 22.0, 1.40, 2.10, 36.0), (45, 25.0, 1.50, 2.25, 37.0), (50, 27.5, 1.60, 2.45, 38.0),
    (55, 30.0, 1.70, 2.60, 39.0), (60, 33.0, 1.80, 2.75, 39.5))}

REBAR_GRADES: Dict[str, RebarGrade] = {g.name: g for g in (
    RebarGrade("CB240-T", 240.0, 210.0, 210.0, 170.0, 40.0), RebarGrade("CB300-T", 300.0, 260.0, 260.0, 210.0, 40.0),
    RebarGrade("CB300-V", 300.0, 260.0, 260.0, 210.0, 50.0), RebarGrade("CB400-V", 400.0, 350.0, 350.0, 280.0, 50.0),
    RebarGrade("CB500-V", 500.0, 435.0, 400.0, 300.0, 50.0))}


def class_values(name: str, units: DesignUnits, temperature_unit: str = "C") -> Dict[str, float]:
    """Material values of a concrete class in model units: Eb, Poisson's ratio and thermal expansion."""
    return {"E": CONCRETE_CLASSES[name].Eb / units.stress, "nu": NU_CONCRETE,
            "alpha": EXPANSION_CONCRETE * (1.0 if temperature_unit == "C" else 5.0 / 9.0)}
