"""Steel grades of TCVN 5575:2024 (roadmap step 13.1a) and the grade of a material.

References: EN 10025-2:2004 Table 7 (yield strength ReH by thickness) and Table 7 (Rm, 3 to 100 mm) for
the grades that TCVN 9986-2 takes over from ISO 630-2; TCVN 5575:2024 Tables B.8, B.9, M.1, B.1 and 3.
"""
import dataclasses

import pytest

from rafistruct import Material, Model, Section
from rafistruct.design.steel_grades import STEEL_GRADES, grade_values, part_strength, steel_grade
from rafistruct.design.units import DesignUnits

# EN 10025-2:2004 Table 7: ReH for t <= 16, 40, 63, 80, 100 mm; smallest Rm for 3 <= t <= 100 mm
EN_10025_2 = {"S235": ((235, 225, 215, 215, 215), 360), "S275": ((275, 265, 255, 245, 235), 410),
              "S355": ((355, 345, 335, 325, 315), 470)}


@pytest.mark.parametrize("name", EN_10025_2)
def test_grades_shared_with_en_10025(name):
    fy, fu = EN_10025_2[name]
    g = steel_grade(name)
    for t, ref in zip((16.0, 16.1, 40.1, 63.1, 100.0), fy):
        assert g.fy(t) == ref
    assert g.fy(40.0) == fy[1] and g.fy(5.0) == fy[0] and g.fu == fu and g.gamma_m == 1.05
    j = steel_grade(name + "JR")                  # the same steel bought to EN 10025-2, Table 3 row 3
    assert (j.fy(16.0), j.fy(40.0), j.fu, j.gamma_m) == (fy[0], fy[1], fu, 1.10)


def test_other_tables():
    """TCVN 5575:2024 Table B.9 (WS 490: 325 / 315, 490 MPa) agrees with JIS G 3106 SM490 in Table M.1,
    Table B.8 (GS 400: 245 / 235, 400 MPa) with JIS G 3101 SS400, but with their own gamma_m."""
    for tcvn, jis in (("WS 490", "SM490"), ("WS 520", "SM520"), ("WS 570", "SM570"), ("GS 400", "SS400"),
                      ("GS 490", "SS490"), ("GS 540", "SS540")):
        a, b = steel_grade(tcvn), steel_grade(jis)
        assert a.bands == b.bands and a.fu == b.fu and (a.gamma_m, b.gamma_m) == (1.05, 1.10)
    for g in STEEL_GRADES.values():
        t, fy = zip(*g.bands)
        assert list(t) == sorted(t) and list(fy) == sorted(fy, reverse=True) and g.fu > fy[0] > 0
        assert g.gamma_m in (1.05, 1.10) and g.t_min < t[0]


def test_thickness_outside_the_table():
    with pytest.raises(ValueError, match="'S355': thickness 100.5 mm is above the largest thickness 100 mm"):
        steel_grade("S355").fy(100.5)
    with pytest.raises(ValueError, match="below the smallest thickness 6 mm"):
        steel_grade("SN400B").fy(5.0)
    with pytest.raises(KeyError, match="'S999' is not in the tables"):
        steel_grade("S999")
    assert steel_grade("S355").fy(0.016 * 1000.0000000001) == 355.0


def test_part_strength():
    m = {"name": "S", "fy": None, "grade": "S355"}
    assert part_strength(m, 12.0) == 355.0 and part_strength(m, 25.0) == 345.0
    assert part_strength({**m, "fy": 340.0}, 12.0) == 340.0      # never more than the value typed
    assert part_strength({**m, "fy": 355.0}, 25.0) == 345.0
    assert part_strength({**m, "fy": 300.0, "grade": None}, 200.0) == 300.0
    with pytest.raises(ValueError, match="Frame 'F1': material 'S' has neither a steel grade"):
        part_strength({**m, "grade": None}, 12.0, "F1")
    with pytest.raises(ValueError, match="Frame 'F1': material 'S': Steel grade 'X' is not in the tables"):
        part_strength({**m, "grade": "X"}, 12.0, "F1")


def test_grade_values_in_model_units():
    """Table B.1: E = 2.06e5 MPa, 7850 kg/m3, 0.12e-4 per degree C; ISO 80000-3 g = 9.80665 m/s2."""
    v = grade_values("S355", DesignUnits.of("kN-m"))
    assert v["E"] == pytest.approx(2.06e8) and v["fy"] == pytest.approx(355e3) and v["fu"] == pytest.approx(470e3)
    assert v["weight"] == pytest.approx(7850 * 9.80665 / 1000) and v["nu"] == 0.3 and v["alpha"] == 12e-6
    n = grade_values("S355", DesignUnits.of("tonf-m"), "F")
    assert n["weight"] == pytest.approx(7.85) and n["alpha"] == pytest.approx(12e-6 * 5 / 9)
    assert Material("S", E=v["E"], nu=v["nu"]).G == pytest.approx(0.79e8, rel=0.003)      # G of Table B.1


def test_grade_in_the_model_file(tmp_path):
    m = Model("m", "kN-m")
    m.add_material(Material("S", 2.06e8, 0.3, fy=355e3, grade="S355"))
    m.add_section(Section.i_shape("I", "S", 0.3, 0.15, 0.01, 0.007))
    m.save(tmp_path / "m.json")
    assert Model.load(tmp_path / "m.json").materials["S"].grade == "S355"
    d = m.to_dict()
    del d["materials"][0]["grade"]                # a file of an older version
    d["format"] = 3
    assert Model.from_dict(d).materials["S"].grade is None
    assert DesignUnits.of("kN-m").material(m.materials["S"])["grade"] == "S355"
    with pytest.raises(ValueError, match="Material 'S': grade must be a name or None"):
        dataclasses.replace(m.materials["S"], grade=" ")


def test_material_dialog(monkeypatch):
    """Choosing a grade fills the values in the units of the model; opening and closing keeps the grade."""
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from rafistruct.gui import templates
    from rafistruct.gui.dialogs import MaterialDialog
    app = QApplication.instance() or QApplication([])
    doc = templates.continuous_beam(1, 6.0)
    d = MaterialDialog(doc, None)
    d.grade.setCurrentIndex(d.grade.findData("SM490"))
    d.grade.activated.emit(d.grade.currentIndex())
    new = d.material()
    assert new.grade == "SM490" and new.E == pytest.approx(2.06e8) and new.fy == pytest.approx(325e3)
    assert new.fu == pytest.approx(490e3) and new.alpha == 12e-6
    assert MaterialDialog(doc, new).material() == new
    mine = dataclasses.replace(new, grade="MY STEEL")
    assert MaterialDialog(doc, mine).material() == mine
    # mass per volume: empty shows weight / g and stays empty; an own value is kept, and a new grade clears it
    assert new.mass is None and d.mass.placeholderText().startswith("7.85 ")
    heavy = MaterialDialog(doc, dataclasses.replace(new, mass=9.0))
    assert heavy.material().mass == 9.0
    heavy.grade.activated.emit(heavy.grade.currentIndex())
    assert heavy.material().mass is None
    assert app is not None
