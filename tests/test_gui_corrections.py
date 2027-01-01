"""Interface corrections of ROADMAP step 12.1, in the parts that need no screen."""
import json
import os

import pytest

from rafistruct import Analysis, Model
from rafistruct.gui import design_data as DD
from rafistruct.gui import templates
from rafistruct.gui.document import Document
from rafistruct.gui.results import build_table, input_tables


def _two_spans_with_settlement():
    """Two-span beam; the end support N of the second span settles in the case DEAD."""
    doc = templates.continuous_beam(2, 6.0)
    m = doc.model
    end = max(m.nodes.values(), key=lambda n: n.x).name
    m.add_ground_displacement("DEAD", end, UZ=-0.01)
    return doc, end


def test_deleting_a_node_deletes_its_settlement():
    doc, end = _two_spans_with_settlement()
    with doc.edit():
        doc.delete({("node", end)})
    assert doc.model.load_cases["DEAD"].ground == []
    a = doc.run_analysis()
    # equilibrium: the reactions carry exactly the self weight of the remaining span,
    # gamma A L = 25 kN/m3 x 0.3 m x 0.6 m x 6 m = 27 kN
    total = sum(a.reaction("DEAD", n)[2] for n in doc.model.nodes)
    assert total == pytest.approx(27.0, rel=1e-9)
    doc.undo()
    assert [g.node for g in doc.model.load_cases["DEAD"].ground] == [end]


def test_deleting_a_frame_deletes_the_settlement_of_its_unused_node():
    doc, end = _two_spans_with_settlement()
    frame = next(n for n, f in doc.model.frames.items() if end in (f.node_i, f.node_j))
    with doc.edit():
        doc.delete({("frame", frame)})
    assert doc.model.load_cases["DEAD"].ground == []


def test_settlement_of_a_missing_node_names_node_and_case():
    doc, end = _two_spans_with_settlement()
    d = doc.model.to_dict()
    for lc in d["load_cases"]:
        for g in lc["ground"]:
            g["node"] = "GONE"
    with pytest.raises(KeyError, match="case 'DEAD': node 'GONE' does not exist"):
        Analysis(Model.from_dict(d)).run()


def test_settlements_and_modifiers_are_in_the_tables():
    doc, end = _two_spans_with_settlement()
    assert "Frame property modifiers" not in input_tables(doc)
    doc.model.set_frame_modifiers("F2", (1, 1, 1, 0.1, 0.35, 0.35, 1, 1))
    assert "Frame property modifiers" in input_tables(doc)
    h, rows = build_table(doc, "Frame property modifiers")
    assert h == ["Frame", "A", "As2", "As3", "J", "I2", "I3", "Mass", "Weight"]
    assert rows == [["F2", 1, 1, 1, 0.1, 0.35, 0.35, 1, 1]]
    assert ["DEAD", "Support settlement", end, "UZ", -0.01, ""] in build_table(doc, "Loads")[1]


def test_interrupted_save_keeps_the_old_file(tmp_path, monkeypatch):
    doc, _ = _two_spans_with_settlement()
    path = tmp_path / "model.scm"
    doc.save(str(path))
    old = path.read_bytes()
    doc.model.name = "changed"
    doc.dirty = True

    def fail(*_):
        raise OSError("disk full")

    for step in ("fsync", "replace"):
        with monkeypatch.context() as mp:
            mp.setattr(os, step, fail)
            with pytest.raises(OSError, match="disk full"):
                doc.save(str(path))
            with pytest.raises(OSError, match="disk full"):
                doc.model.save(str(path))
        assert path.read_bytes() == old
        assert doc.dirty
        assert [p.name for p in tmp_path.iterdir()] == ["model.scm"]
    doc.save(str(path))
    assert Document.open(str(path)).model.name == "changed" and not doc.dirty


def test_save_that_cannot_be_written_as_json_keeps_the_old_file(tmp_path):
    path = tmp_path / "model.json"
    m = Model("a")
    m.save(str(path))
    m.name = object()
    with pytest.raises(TypeError):
        m.save(str(path))
    assert json.loads(path.read_text(encoding="utf-8"))["name"] == "a"


def test_load_units_follow_the_model():
    u = DD.load_units(Model("mm", "N-mm"))
    assert (u["length"], u["moment"], u["per_length"], u["per_area"]) == ("mm", "N.mm", "N/mm", "N/mm²")
    assert (u["rotational"], u["line_spring"], u["area_spring"]) == ("N.mm/rad", "N/mm/mm", "N/mm/mm²")
    assert u["gradient"] == "°C/mm"
    assert DD.load_units(Model("old"))["moment"] == "kN.m"      # not declared: as before
