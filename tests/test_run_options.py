"""Choice of load cases, structure types, lock and messages (ROADMAP 13.11).

References: closed form solutions of a cantilever and of a two-bar truss (statics); the same model with supports in place
of the inactive degrees of freedom.
"""
import warnings

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import checks
from rafistruct.gui.design_results import DesignSettings
from rafistruct.gui.document import FINISHED, NOT_FINISHED, Document, EditCancelled
from rafistruct.model import STRUCTURE_TYPES


def _portal(y=0.0):
    m = Model("p", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 77.0, fy=355e3))
    m.add_section(Section.rectangle("R", "S", 0.2, 0.3))
    for n, x, z in (("A", 0, 0), ("B", 0, 4), ("C", 6, 4), ("D", 6, 0)):
        m.add_node(n, x, y, z, restraint=FIXED if z == 0 else (False,) * 6)
    for f, i, j in (("CA", "A", "B"), ("BE", "B", "C"), ("CD", "D", "C")):
        m.add_frame(f, i, j, "R")
    m.add_load_case("DEAD", 1.0)
    m.add_load_case("H")
    m.add_nodal_load("H", "B", FX=30.0)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "BE", "Z", -12.0)
    m.add_combination("U1", {"DEAD": 1.35, "Q": 1.5}, basis="EN1990")
    m.add_combination("U2", {"DEAD": 1.35, "H": 1.5}, basis="EN1990")
    m.add_combination("ENV", {"U1": 1.0, "U2": 1.0}, kind="envelope")
    return m


def test_only_the_chosen_cases_are_solved():
    m = _portal()
    full, part = Analysis(m).run(), Analysis(m).run(["DEAD", "Q"])
    assert set(part.results) == {"DEAD", "Q", "U1"} and part.envelopes == {}
    assert np.array_equal(part.displacement("U1", "B"), full.displacement("U1", "B"))
    with pytest.raises(KeyError, match="U2"):
        part.displacement("U2", "B")
    with pytest.raises(KeyError, match="'X' does not exist"):
        Analysis(m).run(["X"])


def test_initial_cases_are_added():
    m = _portal()
    m.add_load_case("N1", analysis="nonlinear_static")
    m.add_distributed_load("N1", "BE", "Z", -12.0)
    m.add_load_case("N2", analysis="nonlinear_static", initial_case="N1")
    m.add_nodal_load("N2", "B", FX=30.0)
    a = Analysis(m).run(["N2"])
    assert set(a.results) == {"N1", "N2"}


def test_plane_frame_equals_supports_out_of_plane():
    m, ref = _portal(), _portal()
    m.active_dofs = STRUCTURE_TYPES["Plane frame (XZ)"]
    for n in ref.nodes.values():
        n.restraint = tuple(r or k in (1, 3, 5) for k, r in enumerate(n.restraint))
    a, b = Analysis(m).run(), Analysis(ref).run()
    for c in ("DEAD", "H", "Q"):
        for n in m.nodes:
            assert np.allclose(a.displacement(c, n), b.displacement(c, n), atol=1e-15)
        load = {"DEAD": (0, 0, -77 * 0.06 * 14), "H": (30, 0, 0), "Q": (0, 0, -72)}[c]
        assert np.allclose(a.base_reaction(c)[:3], np.negative(load), rtol=1e-9, atol=1e-9)
    assert Model.from_dict(m.to_dict()).active_dofs == m.active_dofs


def test_loads_along_inactive_dofs_do_nothing_and_warn():
    m = _portal()
    m.active_dofs = STRUCTURE_TYPES["Plane frame (XZ)"]
    m.add_nodal_load("H", "C", FY=7.0, MZ=1.0)
    with pytest.warns(UserWarning, match="Load case 'H'.*UY, RZ.*node 'C'"):
        a = Analysis(m).run()
    assert np.allclose(a.base_reaction("H")[:3], (-30, 0, 0), atol=1e-9)
    assert a.displacement("H", "C")[1] == a.displacement("H", "C")[5] == 0.0


@pytest.mark.parametrize("kind", ["Space truss", "Plane truss (XZ)"])
def test_truss(kind):
    """Two pinned bars at 45 degrees with P at the top: N = -P / (2 cos 45), w = P L / (2 E A cos^2 45). Without the
    structure type the rotations of the pinned nodes are free and the matrix is singular."""
    m = Model("t", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section.pipe("P", "S", 0.1, 0.005))
    pin = (True, True, True, False, False, False)
    m.add_node("A", 0, 0, 0, restraint=pin)
    m.add_node("B", 6, 0, 0, restraint=pin)
    m.add_node("T", 3, 0, 3, restraint=(False, True, False, False, False, False))
    ends = (False, False, False, False, True, True)
    m.add_frame("1", "A", "T", "P", release_i=ends, release_j=ends)
    m.add_frame("2", "B", "T", "P", release_i=ends, release_j=ends)
    m.add_load_case("Q")
    m.add_nodal_load("Q", "T", FZ=-100.0)
    m.active_dofs = STRUCTURE_TYPES[kind]
    a, c = Analysis(m).run(), np.sqrt(0.5)
    assert np.isclose(a.frame_forces_at("Q", "1", 0.5)[0], -100 / (2 * c), rtol=1e-12)
    assert np.isclose(a.displacement("Q", "T")[2], -100 * 3 / c / (2 * 2.1e8 * m.sections["P"].A * c * c), rtol=1e-12)


def test_plane_grid():
    """Cantilever with a force and a torque at the tip: w = P L^3 / (3 E I) + P L / (G As), rx = T L / (G J)."""
    m = _portal()
    for f in list(m.frames):
        del m.frames[f]
    m.load_cases.clear(), m.combinations.clear(), m.nodes.clear()
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 2, 0, 0)
    m.add_frame("F", "A", "B", "R")
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FZ=-10.0, MX=4.0)
    m.active_dofs = STRUCTURE_TYPES["Plane grid (XY)"]
    u, s, G = Analysis(m).run().displacement("Q", "B"), m.sections["R"], 2.1e8 / 2.6
    assert np.isclose(u[2], -(80 / (3 * 2.1e8 * s.I3) + 20 / (G * s.As2)), rtol=1e-9)
    assert np.isclose(u[3], 8 / (G * s.J), rtol=1e-9)
    assert np.all(u[[0, 1, 5]] == 0.0)


def test_rigid_floor_in_a_plane_frame():
    """The floor keeps the distance of its nodes: B and C move by the same amount along X, and carry the load of a beam
    with an infinite axial stiffness."""
    m = _portal()
    m.add_diaphragm("D1", ["B", "C"])
    m.active_dofs = STRUCTURE_TYPES["Plane frame (XZ)"]
    a = Analysis(m).run()
    stiff = _portal()
    stiff.active_dofs = m.active_dofs
    stiff.set_frame_modifiers("BE", (1e7, 1, 1, 1, 1, 1, 1, 1))
    b = Analysis(stiff).run()
    assert a.displacement("H", "B")[0] == a.displacement("H", "C")[0]
    assert np.isclose(a.displacement("H", "B")[0], b.displacement("H", "B")[0], rtol=1e-6)
    assert np.isclose(a.base_reaction("H")[0], -30.0, rtol=1e-9)


def test_active_dofs_need_six_values():
    with pytest.raises(ValueError, match="six values"):
        Model().active_dofs = (True, False)
    with pytest.raises(ValueError, match="at least one"):
        Model().active_dofs = (False,) * 6


# --- document --------------------------------------------------------------------------------------------------
def test_status_and_results_of_a_partial_run(tmp_path):
    doc = Document(_portal())
    doc.not_run = {"H"}
    doc.run_analysis(doc.cases_to_run())
    assert doc.case_status == {"DEAD": FINISHED, "Q": FINISHED}
    assert doc.result_cases() == ["DEAD", "Q", "U1"]
    doc.design_settings = DesignSettings()
    with pytest.raises(ValueError, match="without results.*U2"):    # never design for a part of the combinations
        doc.run_design()
    doc.save(str(tmp_path / "a.scm"))
    again = Document.open(str(tmp_path / "a.scm"))
    assert again.not_run == {"H"}
    with again.edit():
        again.rename_case("H", "WIND")
    assert again.cases_to_run() == ["DEAD", "Q"]


def test_lock():
    doc = Document(_portal())
    with doc.edit():
        doc.model.nodes["B"].z = 4.1
    doc.run_analysis()
    doc.locked = True
    before = doc.model.to_dict()
    for change in (lambda: doc.edit("x").__enter__(), doc.undo):
        with pytest.raises(EditCancelled):
            change()
    assert doc.model.to_dict() == before and doc.analysis is not None
    doc.on_locked = lambda: True
    with doc.edit():
        doc.model.nodes["B"].z = 4.2
    assert not doc.locked and doc.analysis is None and doc.case_status == {}


def test_messages():
    doc = Document(_portal())
    assert checks.find_problems(doc) == []
    doc.model.add_node("X", 3, 0, 4)            # on the beam, not connected
    doc.model.add_node("Y", 9, 9, 9)            # alone
    found = checks.find_problems(doc)
    assert [x.objects for x in found if "not connected to any" in x.text] == [(("node", "X"),), (("node", "Y"),)]
    assert (("node", "X"), ("frame", "BE")) in [x.objects for x in found]
    assert not checks.blocking(found)
    assert checks.run(doc) is None and doc.analysis is not None and doc.messages == found


def test_messages_of_a_failed_run():
    doc = Document(_portal())
    for n in ("A", "D"):
        doc.model.nodes[n].restraint = (False,) * 6
    found = checks.find_problems(doc)
    assert checks.blocking(found)
    doc.model.nodes["A"].restraint = doc.model.nodes["D"].restraint = (True, True, True, False, False, False)
    for f in doc.model.frames.values():
        f.release_i = f.release_j = (False, False, False, True, True, True)
    with warnings.catch_warnings():
        warnings.simplefilter("error")          # nothing may leak past the message list
        error = checks.run(doc)
    assert error is not None and doc.analysis is None
    assert doc.messages[0].kind == checks.ERROR and doc.messages[0].objects == (("frame", "CA"),)
    assert set(doc.case_status.values()) == {NOT_FINISHED}


def test_objects_in_text():
    m = _portal()
    assert checks.objects_in("The structure is unstable at: node B (RX), node C (RX)", m) == (("node", "B"), ("node", "C"))
    assert checks.objects_in("Frame 'BE': no such node 'Z9'", m) == (("frame", "BE"),)
