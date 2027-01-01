"""Property modifiers and support settlements assigned as the dialogs do, marks of released ends (ROADMAP 12.2)."""
import numpy as np
import pytest

from rafistruct.gui import templates
from rafistruct.gui.document import Document, Grid
from rafistruct.gui.geometry import release_marks

FIXED = (True,) * 6
L = 6.0


def _fixed_beam():
    """Fixed-fixed beam of 6 m, 30x60, E = 3.25e7 kN/m2, nu = 0.2."""
    doc = templates.blank(Grid([0.0, L], [0.0], [0.0]))
    with doc.edit():
        f = doc.add_frame((0, 0, 0), (L, 0, 0), "BEAM30x60")
        doc.model.load_cases["DEAD"].self_weight = 0.0
        for n in doc.model.nodes.values():
            n.restraint = FIXED
    fr = doc.model.frames[f]
    return doc, f, fr.node_i, fr.node_j


def test_settlement_and_modifiers_against_the_closed_form():
    """Settlement d of one end of a fixed-fixed beam: V = 12 E I d / (L^3 (1 + phi)), M = V L / 2,
    phi = 12 E I / (G As L^2) (Przemieniecki, Theory of Matrix Structural Analysis, 5.6)."""
    doc, f, i, j = _fixed_beam()
    d, mod_I, mod_A = 0.01, 0.35, 0.8
    with doc.edit():
        doc.set_modifiers([f], (1, mod_A, 1, 1, 1, mod_I, 1, 1))
        doc.set_settlements("DEAD", [j], (0, 0, -d, 0, 0, 0))
    a = doc.run_analysis()
    EI = 3.25e7 * 0.3 * 0.6 ** 3 / 12 * mod_I
    GAs = 3.25e7 / 2.4 * 5 / 6 * 0.3 * 0.6 * mod_A
    V = 12 * EI * d / (L ** 3 * (1 + 12 * EI / (GAs * L ** 2)))
    ri, rj = a.reaction("DEAD", i), a.reaction("DEAD", j)
    assert ri[2] == pytest.approx(V, rel=1e-9) and rj[2] == pytest.approx(-V, rel=1e-9)
    assert abs(ri[4]) == pytest.approx(V * L / 2, rel=1e-9)
    assert abs(rj[4]) == pytest.approx(V * L / 2, rel=1e-9)
    assert np.abs(a.base_reaction("DEAD")[:3]).max() <= 1e-9 * V          # no load: reactions balance


def test_settlement_options_and_undo(tmp_path):
    doc, f, i, j = _fixed_beam()
    ground = lambda: [(g.node, g.values[2]) for g in doc.model.load_cases["DEAD"].ground]
    for values, option, expected in ((-0.01, "replace", [(j, -0.01)]), (-0.02, "add", [(j, -0.01), (j, -0.02)]),
                                     (-0.03, "replace", [(j, -0.03)])):
        with doc.edit():
            doc.set_settlements("DEAD", [j], (0, 0, values, 0, 0, 0), option)
        assert ground() == expected
    doc.save(str(tmp_path / "m.scm"))
    assert Document.open(str(tmp_path / "m.scm")).model.load_cases["DEAD"].ground == \
        doc.model.load_cases["DEAD"].ground
    with doc.edit():
        doc.set_settlements("DEAD", [j], (0,) * 6, "delete")
    assert ground() == []
    doc.undo()
    assert ground() == [(j, -0.03)]
    with pytest.raises(ValueError, match="option 'move'"):
        doc.set_settlements("DEAD", [j], (0,) * 6, "move")


def test_settlement_of_a_free_direction_is_refused_and_changes_nothing():
    doc, f, i, j = _fixed_beam()
    doc.model.nodes[j].restraint = (True, True, True, False, False, False)
    with pytest.raises(ValueError, match=f"node '{j}': RY is not restrained"):
        with doc.edit():
            doc.set_settlements("DEAD", [i, j], (0, 0, 0, 0, 0.001, 0))
    assert doc.model.load_cases["DEAD"].ground == []


def test_invalid_modifier_names_the_frame():
    doc, f, *_ = _fixed_beam()
    with pytest.raises(ValueError, match=f"Frame '{f}': modifier I3"):
        with doc.edit():
            doc.set_modifiers([f], (1, 1, 1, 1, 1, 0, 1, 1))
    assert doc.model.frames[f].modifiers == (1.0,) * 8


def test_release_marks():
    none, hinge = (False,) * 6, (False, False, False, False, True, True)
    marks = release_marks((0, 0, 0), (0, 0, 4), none, hinge, 0.1)
    assert [t for _, t in marks] == ["M2 M3"]
    assert marks[0][0] == pytest.approx([0, 0, 3.9])
    a, b = release_marks((0, 0, 0), (1, 0, 0), hinge, hinge, 5.0)      # short frame: a tenth of it
    assert (a[0][0], b[0][0]) == (pytest.approx(0.1), pytest.approx(0.9))
    assert release_marks((0, 0, 0), (1, 0, 0), none, none, 0.1) == []
