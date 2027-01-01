"""Steel grades of TCVN 5575:2024 (roadmap step 13.1a): yield strength by thickness, tensile strength
and the partial factor gamma_m that goes with the product standard.

Sources, all in TCVN 5575:2024 "Design of steel structures":
- Annex B: Tables B.1 (physical properties), B.2, B.5 to B.12 (steels to Vietnamese product standards);
- Annex M: Table M.1 (steels to EN 10025-2, ASTM and JIS);
- Table 3: gamma_m = 1.05 for steel to the Vietnamese standards, 1.10 for steel to foreign standards
  and for hot-formed hollow sections.

Strengths in MPa, thicknesses in mm. Where a table gives a range, the lower value is used. The tables
do not give a strength above their largest thickness, so ``SteelGrade.fy`` raises ValueError there.
Left out of Table M.1: ASTM A283 (no thickness given) and A1011 (sheet).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .units import DesignUnits

# TCVN 5575:2024 Table B.1, rolled steel
E_STEEL = 2.06e5            # MPa
G_STEEL = 0.79e5            # MPa
NU_STEEL = 0.3
EXPANSION_STEEL = 0.12e-4   # per degree Celsius
DENSITY_STEEL = 7850.0      # kg/m3
GRAVITY = 9.80665           # m/s2, standard acceleration of free fall (ISO 80000-3)

# TCVN 5575:2024 Table 3
GAMMA_M_TCVN = 1.05         # row 2: steel to the Vietnamese product standards
GAMMA_M_FOREIGN = 1.10      # row 3: steel to foreign standards
GAMMA_M_HOT_TUBE = 1.10     # row 1: hot-formed hollow sections


@dataclass(frozen=True)
class SteelGrade:
    """One steel grade. bands: ((largest thickness, fy), ...) in rising order of thickness;
    t_min: smallest thickness of the table (a thinner part is refused)."""

    name: str
    product: str                                  # product standard
    table: str                                    # table of TCVN 5575:2024
    bands: Tuple[Tuple[float, float], ...]
    fu: float
    gamma_m: float = GAMMA_M_TCVN
    t_min: float = 0.0

    def fy(self, t: float) -> float:
        """Yield strength (MPa) of a part of thickness t (mm)."""
        if t < self.t_min:
            raise ValueError(f"Steel grade '{self.name}': thickness {t:g} mm is below the smallest thickness "
                             f"{self.t_min:g} mm of TCVN 5575:2024 Table {self.table}")
        for t_max, fy in self.bands:
            if t <= t_max * (1.0 + 1e-9):         # a thickness converted from other units
                return fy
        raise ValueError(f"Steel grade '{self.name}': thickness {t:g} mm is above the largest thickness "
                         f"{self.bands[-1][0]:g} mm of TCVN 5575:2024 Table {self.table}")

    @property
    def label(self) -> str:
        return f"{self.name} ({self.product})"


def _grades() -> Dict[str, SteelGrade]:
    out: Dict[str, SteelGrade] = {}

    def add(product, table, limits, rows, **kw):
        for name, fy, fu in rows:
            if name in out:
                raise ValueError(f"Steel grade '{name}' is defined twice")
            out[name] = SteelGrade(name, product, table, tuple(zip(limits, fy)), fu, **kw)

    thick = (16.0, 40.0, 63.0, 80.0, 100.0)
    add("TCVN 9986-2:2013", "B.2", thick, (
        ("S235", (235.0, 225.0, 215.0, 215.0, 215.0), 360.0),
        ("S275", (275.0, 265.0, 255.0, 245.0, 235.0), 410.0),
        ("S355", (355.0, 345.0, 335.0, 325.0, 315.0), 470.0),
        ("S450", (450.0, 430.0, 410.0, 390.0, 380.0), 550.0)))
    add("TCVN 9986-3:2014", "B.5", thick, (
        ("S275N", (275.0, 265.0, 255.0, 245.0, 235.0), 370.0),
        ("S355N", (355.0, 345.0, 335.0, 325.0, 315.0), 470.0),
        ("S420N", (420.0, 400.0, 390.0, 370.0, 360.0), 520.0),
        ("S460N", (460.0, 440.0, 430.0, 410.0, 400.0), 540.0)))
    add("TCVN 6522:2018", "B.6", (6.0,), (
        ("HR235", (235.0,), 330.0), ("HR275", (275.0,), 370.0), ("HR355", (355.0,), 450.0)))
    add("TCVN 6523:2018", "B.7", (6.0,), (
        ("HS355", (355.0,), 430.0), ("HS390", (390.0,), 460.0), ("HS420", (420.0,), 490.0),
        ("HS460", (460.0,), 530.0), ("HS490", (490.0,), 590.0)))
    two = (16.0, 40.0)
    # the prefixes A, US, IS and HS (angle, channel, I, H) are left out: the strengths are the same
    add("TCVN 7571", "B.8", two, (
        ("GS 400", (245.0, 235.0), 400.0), ("GS 490", (285.0, 275.0), 490.0),
        ("GS 540", (400.0, 390.0), 540.0)))
    add("TCVN 7571", "B.9", two, (
        ("WS 400", (245.0, 235.0), 400.0), ("WS 490", (325.0, 315.0), 490.0),
        ("WS 520", (365.0, 355.0), 520.0), ("WS 570", (460.0, 450.0), 570.0)))
    add("TCVN 7571", "B.10", (40.0,), (("BS 400A", (235.0,), 400.0), ("BS 400B", (235.0,), 400.0)), t_min=6.0)
    add("TCVN 7571", "B.10", (40.0,), (("BS 400C", (235.0,), 400.0),), t_min=16.0)
    # fu of Table B.11 for 3 mm and thicker, the lower of its two columns
    add("TCVN 11228-1:2015", "B.11", two, (
        ("S235JRH", (235.0, 225.0), 340.0), ("S275J0H", (275.0, 265.0), 410.0),
        ("S355J0H", (355.0, 345.0), 490.0)), gamma_m=GAMMA_M_HOT_TUBE)
    add("TCVN 11228-1:2015", "B.12", two, (
        ("S275NH", (275.0, 265.0), 370.0), ("S355NH", (355.0, 345.0), 470.0),
        ("S460NH", (460.0, 440.0), 470.0)), gamma_m=GAMMA_M_HOT_TUBE)

    foreign = {"gamma_m": GAMMA_M_FOREIGN}
    add("EN 10025-2:2004", "M.1", two, (
        ("S235JR", (235.0, 225.0), 360.0), ("S275JR", (275.0, 265.0), 410.0),
        ("S355JR", (355.0, 345.0), 470.0)), **foreign)
    add("ASTM A36/A36M", "M.1", (40.0,), (("A36", (250.0,), 400.0),), **foreign)
    add("ASTM A529/A529M", "M.1", (25.0,), (
        ("A529 Gr. 345", (345.0,), 450.0), ("A529 Gr. 380", (380.0,), 485.0)), **foreign)
    add("ASTM A573/A573M", "M.1", (40.0,), (
        ("A573 Gr. 400", (220.0,), 400.0), ("A573 Gr. 450", (240.0,), 450.0),
        ("A573 Gr. 485", (290.0,), 485.0)), **foreign)
    add("JIS G 3101", "M.1", two, (
        ("SS330", (205.0, 195.0), 330.0), ("SS400", (245.0, 235.0), 400.0),
        ("SS490", (285.0, 275.0), 490.0), ("SS540", (400.0, 390.0), 540.0)), **foreign)
    add("JIS G 3106", "M.1", two, (
        ("SM400", (245.0, 235.0), 400.0), ("SM490", (325.0, 315.0), 490.0),
        ("SM490Y", (365.0, 355.0), 490.0), ("SM520", (365.0, 355.0), 520.0),
        ("SM570", (460.0, 450.0), 570.0)), **foreign)
    add("JIS G 3136", "M.1", (40.0,), (
        ("SN400A", (235.0,), 400.0), ("SN400B", (235.0,), 400.0), ("SN490B", (325.0,), 490.0)),
        t_min=6.0, **foreign)
    # Table M.1 gives no yield strength of the qualities C below 16 mm
    add("JIS G 3136", "M.1", (40.0,), (("SN400C", (235.0,), 400.0), ("SN490C", (325.0,), 490.0)),
        t_min=16.0, **foreign)
    return out


STEEL_GRADES: Dict[str, SteelGrade] = _grades()


def steel_grade(name: str) -> SteelGrade:
    if name not in STEEL_GRADES:
        raise KeyError(f"Steel grade '{name}' is not in the tables of TCVN 5575:2024")
    return STEEL_GRADES[name]


def grade_values(name: str, units: DesignUnits, temperature_unit: str = "C") -> Dict[str, float]:
    """Material values of a grade in model units: physical properties of Table B.1, fy of the thinnest
    band and fu. The checks to TCVN 5575 take fy from the grade by the thickness of each part; the
    other codes use this fy."""
    g = steel_grade(name)
    return {"E": E_STEEL / units.stress, "nu": NU_STEEL,
            "weight": DENSITY_STEEL * GRAVITY * 1e-9 / (units.force / units.length ** 3),   # N/mm3
            "fy": g.bands[0][1] / units.stress, "fu": g.fu / units.stress,
            "alpha": EXPANSION_STEEL * (1.0 if temperature_unit == "C" else 5.0 / 9.0)}


def part_strength(material: Dict[str, object], t: float, frame: str = "") -> float:
    """fy (MPa) of a part of thickness t (mm) for the checks to TCVN 5575, from the design data of the
    material (values in MPa). With a grade: the value of the table, but not more than the fy typed by the
    user. Without a grade: the fy of the material, for every thickness."""
    who = f"Frame '{frame}': " if frame else ""
    fy, grade = material.get("fy"), material.get("grade")
    if grade is None:
        if fy is None:
            raise ValueError(f"{who}material '{material.get('name')}' has neither a steel grade nor a yield strength fy; "
                             "TCVN 5575 checks need one of them")
        return float(fy)
    try:
        table = steel_grade(grade).fy(t)
    except (KeyError, ValueError) as e:
        raise ValueError(f"{who}material '{material.get('name')}': {e.args[0]}") from None
    return table if fy is None else min(table, float(fy))
