"""Equilibrium after the analysis, repeated elements and nodes at one place (ROADMAP 15.5).

References: statics (load of a simple beam and of a cantilever worked out by hand), a reaction that is falsified on purpose, and the
models of verification/models.py, which are in equilibrium and have no repeated elements.
"""
import os
import re
import sys

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import checks
from rafistruct.gui.document import Document
from rafistruct.model import PINNED

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verification"))
import models  # noqa: E402

BUILDERS = {k: f for k, f in vars(models).items() if callable(f) and re.match(r"[a-z]{1,2}\d_", k)}


def _beam():
    m = Model("beam", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 77.0))
    m.add_section(Section.rectangle("R", "S", 0.5, 0.2))
    m.add_node("A", 0, 0, 0, FIXED)
    m.add_node("B", 6, 0, 0, PINNED)
    m.add_frame("F1", "A", "B", "R")
    m.add_load_case("DEAD", 1.0)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "F1", "Z", -10.0)
    m.add_nodal_load("Q", "B", FX=5.0)
    return m


def test_total_load_and_error():
    a = Analysis(_beam()).run()
    assert a.total_load("DEAD") == pytest.approx([0, 0, -77.0 * 0.1 * 6], abs=1e-12)
    assert a.total_load("Q") == pytest.approx([5.0, 0, -60.0], abs=1e-12)
    assert a.base_reaction("Q")[:3] == pytest.approx([-5.0, 0, 60.0], abs=1e-9)
    assert a.equilibrium_error("Q") < 1e-12


def test_a_wrong_reaction_is_reported():
    doc = Document(_beam())
    assert checks.run(doc) is None and doc.messages == []
    doc.analysis.results["Q"].reactions[2] += 0.65         # 1% of the 65 kN of node forces (5 + 2 x 30)
    assert doc.analysis.equilibrium_error("Q") == pytest.approx(0.01, rel=1e-9)
    found = checks.equilibrium_messages(doc)
    assert [x.kind for x in found] == [checks.WARNING] and "Load case Q" in found[0].text


def test_case_without_loads_and_nonlinear_chain():
    m = _beam()
    m.add_load_case("SET")
    m.add_ground_displacement("SET", "B", UZ=-0.01)
    m.add_load_case("N1", 1.0, analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("N2", analysis="nonlinear_static", geometry="p_delta", initial_case="N1")
    m.add_nodal_load("N2", "B", FX=-20.0)
    m.add_load_case("L", analysis="nonlinear_static", geometry="large")
    m.add_distributed_load("L", "F1", "2", -1.0)
    a = Analysis(m).run()
    assert a.equilibrium_error("SET") < 1e-9
    assert a.total_load("N2") == pytest.approx([-20.0, 0, -46.2])
    assert a.equilibrium_error("N2") < 1e-9
    assert a.equilibrium_error("L") is None


def test_repeated_elements_and_nodes_at_one_place():
    m = _beam()
    m.add_frame("F2", "B", "A", "R")            # the other way round
    m.add_node("C", 6, 0, 1e-9)
    m.add_node("D", 9, 0, 0, FIXED)
    m.add_frame("F3", "C", "D", "R")
    m.add_shell_section("P", "S", 0.2)
    for n, x, y in (("S1", 0, 3), ("S2", 1, 3), ("S3", 1, 4), ("S4", 0, 4)):
        m.add_node(n, x, y, 0, FIXED)
    m.add_shell("P1", ["S1", "S2", "S3", "S4"], "P")
    m.add_shell("P2", ["S2", "S3", "S4", "S1"], "P")
    assert m.repeated_elements() == [("frame", ["F1", "F2"]), ("shell", ["P1", "P2"])]
    assert m.nodes_at_one_place() == [("B", "C")]
    found = checks.find_problems(Document(m))
    objects = [x.objects for x in found]
    assert (("frame", "F1"), ("frame", "F2")) in objects and (("shell", "P1"), ("shell", "P2")) in objects
    assert (("node", "B"), ("node", "C")) in objects
    assert not checks.blocking(found)


def test_a_link_of_no_length_and_parallel_links_are_usual():
    m = _beam()
    m.add_node("C", 6, 0, 0)
    m.add_link_property("K", (True,) * 6, (1e5,) * 6)
    m.add_link("L1", "B", "C", "K")
    m.add_link("L2", "B", "C", "K")
    assert m.nodes_at_one_place() == [] and m.repeated_elements() == []


@pytest.mark.parametrize("name", sorted(BUILDERS))
def test_no_false_warnings(name):
    m = BUILDERS[name]()
    m = m[0] if isinstance(m, tuple) else m
    doc = Document(m)
    assert checks.run(doc) is None
    text = [x.text for x in doc.messages]
    assert not [t for t in text if "same nodes" in t or "same place" in t or "differs from the total load" in t], text
    assert all(np.isfinite(e) for e in checks.equilibrium_errors(doc).values())
