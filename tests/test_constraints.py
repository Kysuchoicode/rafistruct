"""Joint constraints, ROADMAP step 16.10.

References, all independent of RafiStruct:
- [1] OpenSees: 28 cases, every type and axis (group C of verification/opensees_benchmark.py), compared in test_vs_opensees.py.
- [2] statics: the reactions balance forces and moments of the loads.
- [3] equivalent model: nodes at one place joined by a Weld behave as one node.
- [4] closed form: two cantilever columns of stiffness k_i = 3 EI_i / h_i^3 with tied heads share a horizontal force in the ratio
  of the stiffnesses.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section, s2k
from rafistruct.constraints import check, check_all, lever_arm, put_constraint
from rafistruct.constraints import warnings as doubtful

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "verification"))
import constraint_models as cs  # noqa: E402


def _moments(m: Model, a: Analysis, case: str) -> tuple:
    """(largest component of reactions + loads: forces, moments about the origin), relative to the loads."""
    F, M = np.zeros(3), np.zeros(3)
    size = 0.0
    for n in m.nodes.values():
        R = np.array(a.reaction(case, n.name))
        F, M = F + R[:3], M + R[3:] + np.cross(n.xyz, R[:3])
    for x in m.load_cases[case].nodal:
        P = np.array(x.values)
        F, M = F + P[:3], M + P[3:] + np.cross(m.nodes[x.node].xyz, P[:3])
        size += np.abs(P[:3]).sum()
    arm = max(np.abs(n.xyz).max() for n in m.nodes.values())
    return np.abs(F).max() / size, np.abs(M).max() / size / arm


@pytest.mark.parametrize("case", cs.CASES)
def test_equilibrium(case):
    """[2] for the forces; the moments too where no warning says that they do not balance."""
    m = cs.model(case)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(m).run()
    for lc in cs.LOADS:
        force, moment = _moments(m, a, lc)
        assert force < 1e-9
        if not doubtful(m):
            assert moment < 1e-9


def test_the_warning_names_the_constraints_that_break_the_balance_of_moments():
    """Every case with a warning has a real gap in the moments [2], and the lever arm is the difference of elevation."""
    for case in ("BODY126", "BODY1", "DIAZ", "RODX", "BEAMX", "EQ125"):
        m = cs.model(case)
        with pytest.warns(UserWarning, match="its nodes are apart by up to"):
            a = Analysis(m).run()
        assert max(_moments(m, a, lc)[1] for lc in cs.LOADS) > 1e-6
    assert lever_arm(cs.model("DIAZ"), cs.model("DIAZ").constraints["DIAZ0"]) == pytest.approx(1.0)


def _two(h1=3.0, h2=4.0, kind=None, **how):
    m = Model("two", units="kN-m")
    m.add_material(Material("C", 3e7, 0.2))
    for k, (b, h) in enumerate(((0.3, h1), (0.4, h2))):
        s = Section.rectangle(f"S{k}", "C", b, b)
        s.As2 = s.As3 = 0.0
        m.add_section(s)
        m.add_node(f"B{k}", 5.0 * k, 0.0, 0.0, FIXED)
        m.add_node(f"T{k}", 5.0 * k, 0.0, h)
        m.add_frame(f"C{k}", f"B{k}", f"T{k}", f"S{k}")
    if kind:
        m.add_constraint("K", kind, ("T0", "T1"), **how)
    m.add_load_case("Q")
    m.add_nodal_load("Q", "T0", FX=100.0)
    return m


def test_equal_shares_a_force_by_stiffness():
    m = _two(3.0, 3.0, "equal", dofs=(1, 0, 0, 0, 0, 0))
    a = Analysis(m).run()
    k = np.array([0.3 ** 4, 0.4 ** 4])          # [4], equal heights
    assert [-a.reaction("Q", f"B{i}")[0] for i in (0, 1)] == pytest.approx(list(100.0 * k / k.sum()), rel=1e-9)
    assert not doubtful(m)


def test_weld_equals_one_node():
    """[3] two cantilever columns side by side with a beam drawn on nodes of its own."""
    def portal(weld):
        m = _two(3.0, 3.0)
        ends = ["T0", "T1"]
        if weld:
            for k in (0, 1):
                m.add_node(f"E{k}", 5.0 * k, 0.0, 3.0)
            m.add_constraint("W", "weld", list(m.nodes)[1::2] + ["E0", "E1"], tolerance=1e-3)
            ends = ["E0", "E1"]
        m.add_frame("BEAM", *ends, "S0")
        return m
    one, two = portal(False), portal(True)
    assert two.nodes_at_one_place() == []
    a, b = Analysis(one).run(), Analysis(two).run()
    for n in ("T0", "T1"):
        assert b.displacement("Q", n) == pytest.approx(a.displacement("Q", n), rel=1e-9, abs=1e-15)
    assert b.displacement("Q", "E1") == pytest.approx(a.displacement("Q", "T1"), rel=1e-9, abs=1e-15)


def test_plane_frame_and_inclined_rod():
    """A Rod along an inclined line in a plane frame: the distance of the nodes does not change."""
    m = _two(3.0, 4.0, "rod", axis="Auto")
    m.active_dofs = (True, False, True, False, True, False)
    a = Analysis(m).run()
    e = np.array([5.0, 0.0, 1.0]) / np.sqrt(26.0)
    d = np.array(a.displacement("Q", "T1")[:3]) - np.array(a.displacement("Q", "T0")[:3])
    size = np.abs(a.displacement("Q", "T0")[:3]).max()
    assert abs(d @ e) < 1e-12 * size and np.abs(d).max() > 1e-3 * size
    assert max(_moments(m, a, "Q")) < 1e-9


def test_free_vibration_of_a_body():
    """Two masses on cantilever columns, tied: w2 = (k1 + k2) / (m1 + m2)."""
    m = _two(3.0, 3.0, "equal", dofs=(1, 0, 0, 0, 0, 0))
    m.active_dofs = (True, False, False, False, True, False)
    for n, v in (("T0", 10.0), ("T1", 20.0)):
        m.nodes[n].mass = v
    a = Analysis(m).run([], modal=True)
    k = 3 * 3e7 * (0.3 ** 4 + 0.4 ** 4) / 12 / 27.0
    assert a.modal.omega[0] ** 2 == pytest.approx(k / 30.0, rel=1e-9)


@pytest.mark.parametrize("how, text", [
    (dict(kind="line", nodes=("T0", "T1")), "has 2 nodes; it needs 3"),
    (dict(kind="line", nodes=("T0", "T1", "B0")), "not on a straight line"),
    (dict(kind="body", nodes=("T0", "B1")), "node 'B1' has a support in UX"),
])
def test_refused(how, text):
    m = _two()
    c = m.add_constraint("K", **how)
    with pytest.raises(ValueError, match=text):
        check(m, c)
    with pytest.raises(ValueError, match=text):
        Analysis(m).run()


def test_two_constraints_on_one_node():
    m = _two(3.0, 3.0, "body")
    m.add_constraint("L", "equal", ("T0", "T1"), dofs=(0, 0, 0, 0, 0, 1))
    with pytest.raises(ValueError, match="Node 'T0': RZ is held by two constraints, Body constraint 'K' and Equal constraint 'L'"):
        check_all(m)
    with pytest.raises(ValueError, match="'K' is used|already"):
        m.add_diaphragm("K", ("T0", "T1"))


def test_wrong_values_and_large_displacements():
    m = _two()
    for bad, text in ((dict(kind="glue"), "kind 'glue'"), (dict(kind="rod", axis="W"), "axis 'W'"),
                      (dict(kind="body", dofs=(0,) * 6), "at least one"), (dict(kind="weld", tolerance=-1), "tolerance")):
        with pytest.raises(ValueError, match=text):
            m.add_constraint("K", **bad)
    with pytest.raises(KeyError, match="'X9' does not exist"):
        m.add_constraint("K", "body", ("X9",))
    m.add_constraint("K", "body", ("T0", "T1"))
    m.load_cases.clear()
    m.add_load_case("Q", analysis="nonlinear_static", geometry="large")
    m.add_nodal_load("Q", "T0", FX=1.0)
    with pytest.raises(ValueError, match="joint constraints are not supported"):
        Analysis(m).run()


def test_diaphragm_is_a_rigid_floor_only_at_one_elevation():
    m = _two(3.0, 4.0)
    put_constraint(m, "D", "diaphragm", ("T0", "T1"))
    assert "D" in m.constraints and not m.diaphragms
    m.nodes["T1"].z = 3.0
    put_constraint(m, "D", "diaphragm", ("T0", "T1"))
    assert "D" in m.diaphragms and not m.constraints
    with pytest.raises(ValueError):
        put_constraint(m, "D", "body", ("T0", "T1"), dofs=(0,) * 6)
    assert m.diaphragms["D"].nodes == ("T0", "T1")


def test_files(tmp_path):
    """Model file, .s2k with the table names of the format."""
    m = _two(3.0, 4.0)
    m.add_node("M", 2.5, 0.0, 3.5)
    m.add_frame("X", "T0", "M", "S0")
    for i, (kind, how) in enumerate([("body", dict(dofs=(1, 1, 0, 0, 0, 1))), ("diaphragm", dict(axis="X")), ("plate", dict(axis="Auto")),
                                     ("rod", dict(axis="Y")), ("beam", {}), ("equal", dict(dofs=(0, 0, 1, 0, 0, 0))),
                                     ("local", dict(dofs=(1, 0, 0, 0, 0, 1))), ("weld", dict(tolerance=0.25)), ("line", {})]):
        m.add_constraint(f"K{i}", kind, ("T0", "T1", "M"), **how)
    back = Model.from_dict(json.loads(json.dumps(m.to_dict())))
    assert back.constraints == m.constraints
    path = str(tmp_path / "m.s2k")
    assert not any("onstraint" in k for k in s2k.write(path, m, "KN, m, C").differs)
    got, rep = s2k.read(path)
    assert got.constraints == m.constraints and rep.done["other joint constraints"] == 9
    assert "constraints" not in _two().to_dict()            # files of former versions stay as they were


def test_multi_level_diaphragm_of_a_text_file(tmp_path):
    m = _two(3.0, 3.0)
    m.add_diaphragm("D", ("T0", "T1"))
    path = tmp_path / "m.s2k"
    s2k.write(str(path), m, "KN, m, C")
    text = path.read_text(encoding="utf-8", errors="replace")
    assert "MultiLevel=No" in text
    path.write_text(text.replace("MultiLevel=No", "MultiLevel=Yes"), encoding="utf-8")
    got, rep = s2k.read(str(path))
    assert [d.nodes for d in got.diaphragms.values()] == [("T0", "T1")] and not rep.differs
