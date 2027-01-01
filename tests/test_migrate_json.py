"""Tests of tools/migrate_json.py (conversion of old model files to the English names).

The reference is the old file itself: renaming must not change any input or result, so the
migrated model must give exactly the same displacements and reactions as the original.
"""
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

from migrate_json import main, migrate  # noqa: E402
from rafistruct import FIXED, Analysis, Material, Model, Section  # noqa: E402


def _old_file() -> dict:
    """A portal frame with a slab saved with the names that older versions created."""
    m = Model("Khung ph\u1eb3ng")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_material(Material("THEP", 2.0e8, 0.3, weight=78.5))
    m.add_section(Section.rectangle("COT40x40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("DAM30x60", "THEP", 0.6, 0.3))
    m.add_shell_section("SAN150", "C30", 0.15)
    for k, (x, y) in enumerate([(0, 0), (6, 0), (6, 5), (0, 5)]):
        m.add_node(f"F{k}", x, y, 0, restraint=FIXED)
        m.add_node(f"T{k}", x, y, 3.5)
        m.add_frame(f"C{k}", f"F{k}", f"T{k}", "COT40x40")
    for k in range(4):
        m.add_frame(f"B{k}", f"T{k}", f"T{(k + 1) % 4}", "DAM30x60")
    m.add_shell("S1", ["T0", "T1", "T2", "T3"], "SAN150")
    m.add_load_case("TT", self_weight=1.0)
    m.add_load_case("HT")
    m.add_load_case("GIO")
    m.add_shell_load("HT", "S1", "Gravity", 3.0)
    m.add_nodal_load("GIO", "T0", FX=10.0)
    m.add_combination("ULS", {"TT": 1.35, "HT": 1.5})
    m.add_combination("BAO", {"ULS": 1.0, "GIO": 1.0}, kind="envelope")
    d = m.to_dict()
    d["gui"] = {"section_shapes": {"COT40x40": {"shape": "rect", "depth": 0.4, "width": 0.4}},
                "app": "structcalc"}
    return d


def test_names_converted_and_results_unchanged():
    old = _old_file()
    new, log = migrate(old)
    assert old["load_cases"][0]["name"] == "TT"  # input not modified
    m0, m1 = Model.from_dict(old), Model.from_dict(new)
    assert m1.name == "Plane frame"
    assert list(m1.load_cases) == ["DEAD", "LIVE", "WIND"]
    assert list(m1.combinations) == ["ULS", "ENV"]
    assert m1.combinations["ULS"].factors == {"DEAD": 1.35, "LIVE": 1.5}
    assert m1.combinations["ENV"].factors == {"ULS": 1.0, "WIND": 1.0}
    assert set(m1.materials) == {"C30", "STEEL"} and m1.sections["BEAM30x60"].material == "STEEL"
    assert m1.frames["C0"].section == "COL40x40" and m1.frames["B0"].section == "BEAM30x60"
    assert m1.shells["S1"].section == "SLAB150"
    assert list(new["gui"]["section_shapes"]) == ["COL40x40"]
    assert len(log) == 9

    a0, a1 = Analysis(m0).run(), Analysis(m1).run()
    for c0, c1 in (("TT", "DEAD"), ("HT", "LIVE"), ("GIO", "WIND"), ("ULS", "ULS")):
        for n in m0.nodes:
            np.testing.assert_array_equal(a0.displacement(c0, n), a1.displacement(c1, n))
            np.testing.assert_array_equal(a0.reaction(c0, n), a1.reaction(c1, n))
    mx0, mn0 = a0.displacement("BAO", "T2")
    mx1, mn1 = a1.displacement("ENV", "T2")
    np.testing.assert_array_equal(mx0, mx1)
    np.testing.assert_array_equal(mn0, mn1)
    # equilibrium of the migrated model: total vertical reaction = applied live load
    assert a1.base_reaction("LIVE")[2] == pytest.approx(3.0 * 6 * 5, rel=1e-9)
    assert a1.base_reaction("WIND")[0] == pytest.approx(-10.0, rel=1e-9)


def test_existing_new_name_and_user_names_are_kept():
    d = _old_file()
    d["load_cases"].append({"name": "DEAD", "self_weight": 0.0})
    d["sections"][0]["name"] = "MY_COL"
    for f in d["frames"]:
        if f["section"] == "COT40x40":
            f["section"] = "MY_COL"
    new, _ = migrate(d)
    names = [x["name"] for x in new["load_cases"]]
    assert names == ["TT", "LIVE", "WIND", "DEAD"]  # TT kept because DEAD already exists
    assert new["sections"][0]["name"] == "MY_COL"


def test_command_line_never_overwrites(tmp_path, capsys):
    src = tmp_path / "old.scm"
    src.write_text(json.dumps(_old_file()), encoding="utf-8")
    assert main([str(src), "--map", "ULS=ULS1"]) == 0
    out = tmp_path / "old.en.scm"
    d = json.loads(out.read_text(encoding="utf-8"))
    assert [x["name"] for x in d["combinations"]] == ["ULS1", "ENV"]
    assert d["combinations"][1]["factors"] == {"ULS1": 1.0, "WIND": 1.0}
    assert json.loads(src.read_text(encoding="utf-8"))["load_cases"][0]["name"] == "TT"
    with pytest.raises(FileExistsError):
        main([str(src)])
    with pytest.raises(ValueError):
        main([str(src), "-o", str(src)])
