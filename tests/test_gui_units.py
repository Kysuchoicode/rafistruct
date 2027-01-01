"""Change of the units of a model (ROADMAP 13.9).

References: conversion factors of NIST SP 811 (1 in = 25.4 mm, 1 lbf = 4.4482216152605 N, 1 kgf = 9.80665 N); the physical
results must not depend on the units, so the results of the converted model are the converted results.
"""
import dataclasses
import re

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section, model as M
from rafistruct.gui import units as GU
from rafistruct.gui.document import Document
from rafistruct.gui.templates import frame_3d

KIP, IN, FT = 4.4482216152605, 0.0254, 0.3048        # in kN and m


def _doc():
    """Every kind of number the model can hold."""
    doc = frame_3d(1, 6.0, 1, 5.0, 1, 3.6, True, 2)
    m = doc.model
    with doc.edit():
        m.add_material(Material("S", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3))
        m.add_section(Section.i_shape("I", "S", 0.3, 0.15, 0.0107, 0.0071, 0.015))
        m.sections["COL40x40"].rebar = M.RebarLayout("column", 0.02, 0.05, 3, 3)
        beams = [f.name for f in m.frames.values() if f.section == "BEAM30x60"]
        m.frames[beams[0]].section = "I"
        m.add_link_property("K", (True,) * 6, (100.0, 200.0, 300.0, 40.0, 50.0, 60.0), dj2=0.1)
        m.add_link_property("G", (True,) * 6, (1e3,) * 6, kind="gap", nonlinear=(True,) + (False,) * 5,
                            k=(1e3,) + (0.0,) * 5, dis=(0.01,) + (0.0,) * 5)
        m.add_link_property("ML", (True,) * 6, (1e3,) * 6, kind="multilinear_elastic",
                            nonlinear=(True, False, False, True, False, False),
                            curves=(((-0.1, -10.0), (0.0, 0.0), (0.1, 5.0)), (), (), ((-0.01, -2.0), (0.0, 0.0), (0.02, 4.0)), (), ()))
        top = [n for n, x in m.nodes.items() if x.z > 1]
        m.add_link("L1", top[0], None, "K")
        m.nodes[top[1]].spring = (10.0, 20.0, 30.0, 4.0, 5.0, 6.0)
        A = np.random.default_rng(1).random((6, 6)) * 20
        m.nodes[top[2]].spring_coupled = tuple(map(tuple, (A @ A.T).tolist()))
        m.add_nodal_load("LIVE", top[0], 10.0, 5.0, -20.0, 1.0, 2.0, 3.0)
        m.add_distributed_load("LIVE", beams[0], "Gravity", 10.0, 0.5, 2.0, relative=False, value_end=15.0)
        m.add_point_load("LIVE", beams[1], "Gravity", 12.0, 1.1, relative=False)
        m.add_point_load("LIVE", beams[2], "Y", 7.0, 0.3, moment=True)
        m.add_shell_load("LIVE", list(m.shells)[0], "Gravity", 4.0)
        m.add_frame_temperature("LIVE", beams[1], 20.0, 3.0, 5.0)
        m.add_shell_temperature("LIVE", list(m.shells)[1], 15.0, 8.0)
        foot = [n for n, x in m.nodes.items() if x.z == 0]
        m.add_ground_displacement("LIVE", foot[0], UZ=-0.01, RY=0.002)
        doc.set_line_springs([beams[3]], {"Z": 120.0})
        doc.set_area_springs([list(m.shells)[2]], {"3": 900.0})
        m.set_end_offsets(beams[1], 0.2, 0.2, 0.5)
        m.set_frame_tc_limits(beams[2], 100.0, 200.0)
    return doc


def _results(m):
    a = Analysis(m).run()
    n = sorted(m.nodes)
    U = np.array([a.displacement(c, x) for c in ("DEAD", "LIVE") for x in n])
    R = np.array([a.base_reaction(c) for c in ("DEAD", "LIVE")])
    F = np.vstack([a.frame_forces("LIVE", f, 5)[1] for f in sorted(m.frames)])
    return U, R, F


@pytest.mark.parametrize("units", GU.SYSTEMS)
def test_results_do_not_depend_on_the_units(units):
    doc = _doc()
    U, R, F = _results(doc.model)
    f, l = units[0].split("-")
    kf = {"kN": 1.0, "N": 1e3, "kgf": 1 / 0.00980665, "tonf": 1 / 9.80665, "lb": 1e3 / KIP, "kip": 1 / KIP}[f]
    kl = {"m": 1.0, "cm": 100.0, "mm": 1e3, "in": 1 / IN, "ft": 1 / FT}[l]
    with doc.edit():
        GU.convert(doc, units)
    U1, R1, F1 = _results(doc.model)
    u, r = np.array([kl] * 3 + [1.0] * 3), np.array([kf] * 3 + [kf * kl] * 3)
    for got, ref, k in ((U1, U, u), (R1, R, r), (F1, F, np.array([kf] * 3 + [kf * kl] * 3))):
        for part in (slice(0, 3), slice(3, 6)):
            size = np.abs(ref[:, part] * k[part]).max()
            assert np.allclose(got[:, part], ref[:, part] * k[part], rtol=0, atol=2e-8 * size)
    # default values of the materials without alpha follow the temperature unit
    s = doc.model.expansion("S", "test")
    assert np.isclose(s, 12e-6 if units[1] == "C" else 12e-6 / 1.8, rtol=1e-12)


def _numbers(x):
    if isinstance(x, dict):
        return [v for k in sorted(x) for v in _numbers(x[k])]
    if isinstance(x, (list, tuple)):
        return [v for y in x for v in _numbers(y)]
    return [float(x)] if isinstance(x, (int, float)) and not isinstance(x, bool) else []


def test_there_and_back_through_all_units():
    doc = _doc()
    old = doc._state()
    for u in (*GU.SYSTEMS, GU.DEFAULT):
        with doc.edit():
            GU.convert(doc, u)
    new = doc._state()
    a, b = _numbers(old), _numbers(new)
    assert len(a) == len(b) and np.allclose(a, b, rtol=1e-12, atol=0)
    assert doc.model.units == "kN-m" and doc.model.temperature_unit == "C"


def test_known_values():
    doc = _doc()
    with doc.edit():
        GU.convert(doc, ("N-mm", "C"))
    m = doc.model
    assert (m.sections["I"].dims["depth"], m.materials["S"].fy, doc.grid.x[-1]) == (300.0, 355.0, 6000.0)
    assert doc.section_shapes["COL40x40"] == {"shape": "rect", "depth": 400.0, "width": 400.0}
    with doc.edit():
        GU.convert(doc, ("kip-in", "F"))
    # steel E = 210 GPa = 30457.9 ksi, 355 MPa = 51.488 ksi, 78.5 kN/m3 = 0.28918 lb/in3; 20 C = 36 F
    s = m.materials["S"]
    assert np.allclose((s.E, s.fy, s.weight * 1e3), (30457.92, 51.48840, 0.2891907), rtol=1e-5)
    assert sorted(x.uniform for x in m.load_cases["LIVE"].frame_temperature) == [36.0]
    doc.undo()
    assert doc.model.units == "N-mm" and doc.model.materials["S"].fy == 355.0


def test_undeclared_units_are_refused():
    doc = Document(Model("old"))
    with pytest.raises(ValueError, match="not declared"):
        with doc.edit():
            GU.convert(doc, ("N-mm", "C"))


def test_every_number_of_the_model_has_a_unit():
    """A field added to the model later must be given its unit, or be listed as a number without unit."""
    for cls in GU.DIMENSIONS:
        known = set(GU.DIMENSIONS[cls]) | GU.SPECIAL.get(cls, set()) | GU.UNITLESS.get(cls, set())
        numeric = {f.name for f in dataclasses.fields(cls) if re.search(r"\b(float|int|RebarLayout)\b", str(f.type))
                   and "Dict[str, float]" not in str(f.type)} | ({"dims"} if cls is M.Section else set())
        assert numeric <= known, (cls.__name__, numeric - known)
        assert known <= {f.name for f in dataclasses.fields(cls)}, cls.__name__
    # every table of the model holds one of these classes
    names = {k for k, v in vars(Model("x")).items() if isinstance(v, (dict, list))}
    assert names == {"frame_design", "materials", "sections", "nodes", "frames", "shell_sections", "shells", "load_cases",
                     "combinations", "groups", "diaphragms", "nonprismatic", "line_springs", "area_springs", "link_properties", "links",
                     "spectra", "spectrum_cases", "property_sets", "constraints"}


def test_temperature_unit_is_saved():
    doc = _doc()
    with doc.edit():
        GU.convert(doc, ("lb-ft", "F"))
    d = doc.model.to_dict()
    assert Model.from_dict(d).temperature_unit == "F"
    d.pop("temperature_unit")
    assert Model.from_dict(d).temperature_unit == "C"            # files of older versions
    with pytest.raises(ValueError, match="Temperature unit"):
        doc.model.temperature_unit = "K"
