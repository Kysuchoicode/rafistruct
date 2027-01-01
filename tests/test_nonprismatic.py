"""Frame sections that vary along the member (ROADMAP 13.16).

References: closed forms of tapered beams; many short prismatic frames. Cantilevers and a portal frame are compared with OpenSees in test_vs_opensees.py
(model T-frame of verification/taper_models.py).
"""
from dataclasses import replace
from math import log

import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.design.ec3 import EC3
from rafistruct.design.framework import check_members
from rafistruct.design.results import NOT_SUPPORTED
from rafistruct.nonprismatic import Profile, Segment

SECTIONS = {
    "TAPER1": [Segment("I600", "I300", ei33=2)],
    "TAPER2": [Segment("I600", "I300", 1.5, False, ei33=3), Segment("I300", "I300")],
    "TAPER3": [Segment("I600", "I300")]}
def _model(sections=SECTIONS, length=6.0):
    m = Model("taper", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3, alpha=1.2e-5))
    m.add_section(Section.i_shape("I600", "S355", 0.6, 0.2, 0.012, 0.008))
    m.add_section(Section.i_shape("I300", "S355", 0.3, 0.2, 0.012, 0.008))
    for k, (name, segs) in enumerate(sections.items()):
        m.add_nonprismatic(name, segs)
        m.add_node(f"A{k}", 0, 2 * k, 0, FIXED)
        m.add_node(f"B{k}", length, 2 * k, 0)
        m.add_frame(name, f"A{k}", f"B{k}", name)
    return m


def _loads(m):
    m.add_load_case("DEAD", self_weight=1)
    for c in ("P", "Q", "T"):
        m.add_load_case(c)
    for f in m.frames.values():
        if f.node_j.startswith("B"):
            m.add_nodal_load("P", f.node_j, FZ=-10, MX=1)
        m.add_distributed_load("Q", f.name, "Gravity", 5.0)
        m.add_frame_temperature("T", f.name, 20, gradient_2=10)


def _close(got, want, tol=1e-9):
    want = np.array(want, float)
    assert np.allclose(got, want, rtol=0, atol=tol * np.abs(want).max()), (got, want)


def test_statics_and_free_strain():
    """Weight of webs that get lower linearly; free expansion a T L and bending a g L^2 / 2 whatever the section."""
    m = _model()
    _loads(m)
    a = Analysis(m).run()
    A6, A3 = (2 * 0.2 * 0.012 + (h - 0.024) * 0.008 for h in (0.6, 0.3))
    for k, parts in enumerate(([(0, 6, A6, A3)], [(0, 1.5, A6, A3), (1.5, 6, A3, A3)], [(0, 6, A6, A3)])):
        V = sum(78.5 * (p + q) / 2 * (x1 - x0) for x0, x1, p, q in parts)
        M = sum(78.5 * (x1 - x0) * (p * (2 * x0 + x1) + q * (x0 + 2 * x1)) / 6 for x0, x1, p, q in parts)
        _close(a.support_reaction("DEAD", f"A{k}"), (0, 0, V, 0, -M, 0))
        _close(a.displacement("T", f"B{k}"), (1.2e-5 * 20 * 6, 0, -1.2e-5 * 10 * 18, 0, 1.2e-5 * 10 * 6, 0))
    _close(a.base_reaction("Q")[:3], (0, 0, 90))


def test_closed_form_of_a_linear_rigidity():
    """Cantilever, EI from I to r I over the length, load P at the tip, no shear deformation:
    integral of P z^2 / EI(z) dz with z from the tip, EI = E I (r + (1 - r) z / L)."""
    m = Model("closed form", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3))
    for n, k in (("A", 1.0), ("B", 0.01)):
        m.add_section(Section(n, "S", 0.01, 1e-5, 1e-4 * k, 1e-6))
    m.add_nonprismatic("V", [Segment("A", "B")])
    m.add_node("i", 0, 0, 0, FIXED)
    m.add_node("j", 4, 0, 0)
    m.add_frame("F", "i", "j", "V")
    m.add_load_case("P")
    m.add_nodal_load("P", "j", FZ=-10)
    a = Analysis(m).run()
    r, L, EI = 0.01, 4.0, 2.1e4
    s = (1 - r) / L                 # integral of z^2 / (r + s z)
    want = 10 / EI * (L ** 2 / (2 * s) - r * L / s ** 2 + r ** 2 / s ** 3 * log((r + s * L) / r))
    assert -a.displacement("P", "j")[2] == pytest.approx(want, rel=1e-10)


def test_rafter_frame_equals_many_short_frames():
    """Portal with tapered columns and rafters against 40 prismatic frames for each member; the difference falls with 1/n^2."""
    def portal(n):
        m = _model({"T": [Segment("I300", "I600", ei33=2)]})
        del m.frames["T"], m.nodes["A0"], m.nodes["B0"]
        pts = [(0, 0, 0), (0, 0, 5), (8, 0, 6.5), (16, 0, 5), (16, 0, 0)]
        for k, p in enumerate(pts):
            m.add_node(f"N{k}", *p, PINNED if k in (0, 4) else (False, True, False, False, False, False))
        m.nodes["N0"].restraint = m.nodes["N4"].restraint = (True, True, True, False, False, True)
        m.add_load_case("Q", self_weight=1.0)
        for name, i, j in (("C1", 0, 1), ("R1", 2, 1), ("R2", 2, 3), ("C2", 4, 3)):
            if n == 1:
                parts = [(name, f"N{i}", f"N{j}", "T")]
            else:
                p, q = np.array(pts[i], float), np.array(pts[j], float)
                L = float(np.linalg.norm(q - p))
                prof = Profile(m.nonprismatic["T"], m.sections, L)
                parts, last = [], f"N{i}"
                for k in range(n):
                    s = replace(prof.parts[0].section_at(L * (k + 0.5) / n), name=f"{name}{k}")
                    m.add_section(s)
                    node = f"N{j}" if k == n - 1 else m.add_node(f"{name}{k}", *(p + (q - p) * (k + 1) / n)).name
                    parts.append((f"{name}{k}", last, node, s.name))
                    last = node
            for f in parts:
                m.add_frame(*f)
                if name[0] == "R":
                    m.add_distributed_load("Q", f[0], "Gravity", 6.0)
        m.add_nodal_load("Q", "N1", FX=20)
        a = Analysis(m).run()
        assert np.allclose(a.base_reaction("Q")[0], -20, rtol=1e-9)
        return a.displacement("Q", "N2"), a.support_reaction("Q", "N0")
    u, r = portal(1)
    err = []
    for n in (10, 40):
        un, rn = portal(n)
        err.append(np.abs(un - u).max() / np.abs(u).max())
        assert np.allclose(rn, r, atol=0.2 / n * np.abs(r).max())
    assert err[1] < 2e-4 and err[0] / err[1] == pytest.approx(16, rel=0.1)


def test_not_supported_and_wrong_input():
    m = _model()
    _loads(m)
    m.add_load_case("N", analysis="nonlinear_static", geometry="large")       # P-Delta: test_nonprismatic_p_delta.py
    with pytest.raises(ValueError, match="'TAPER1'.*large displacements"):
        Analysis(m).run()
    del m.load_cases["N"]
    m.set_end_offsets("TAPER3", 0.2, 0.0)
    with pytest.raises(ValueError, match="'TAPER3'.*end offsets"):
        Analysis(m).run()
    m.set_end_offsets("TAPER3", 0.0, 0.0)
    m.nodes["B1"].x = 1.0           # shorter than the absolute lengths
    with pytest.raises(ValueError, match="'TAPER2'.*absolute lengths"):
        Analysis(m).run()
    with pytest.raises(KeyError, match="does not exist"):
        m.add_nonprismatic("X", [Segment("I600", "?")])
    with pytest.raises(ValueError, match="already"):
        m.add_nonprismatic("I600", [Segment("I600", "I300")])
    with pytest.raises(ValueError, match="variation"):
        Segment("I600", "I300", ei33=4)
    with pytest.raises(ValueError, match="'X'.*length"):
        m.add_nonprismatic("X", [dict(start="I600", end="I300", length=0)])
    m.add_section(Section.channel("U", "S355", 0.3, 0.1, 0.01, 0.01))
    with pytest.raises(ValueError, match="shear centre"):
        m.add_nonprismatic("X", [Segment("U", "I300")])


def test_file(tmp_path):
    m = _model()
    path = str(tmp_path / "m.json")
    m.save(path)
    back = Model.load(path)
    assert back.nonprismatic == m.nonprismatic and back.to_dict() == m.to_dict()


@pytest.mark.parametrize("code, basis", [(EC3(), "EN1990"), (AISC360_22(), "ASCE7")])
def test_resistance_at_every_station(code, basis):
    """Each station is checked with the section there; a uniform member with that section gives the same ratio (the code checks
    themselves are compared with published examples in their own tests). The member as a whole is never passed."""
    m = _model({"T": SECTIONS["TAPER1"]})
    m.materials["S355"].fy = 235e3
    for n, h in (("I600", 0.6), ("I300", 0.3)):
        m.add_section(Section.i_shape(n, "S355", h, 0.2, 0.012, 0.010))
    m.add_load_case("Q")
    m.add_distributed_load("Q", "T", "Gravity", 5.0)
    m.add_combination("U", {"Q": 1.5}, basis=basis)
    a = Analysis(m).run()
    r = check_members(a, code, n_stations=13).members["T"]
    assert r.status == NOT_SUPPORTED and "varies" in r.reason
    bend = next(c for c in r.checks if c.name == "bending M3")
    ratios = []
    for x in np.linspace(0, 6, 13)[:-1]:
        h = 0.6 - 0.3 * x / 6
        W = 0.2 * 0.012 * (h - 0.012) + 0.010 * (h - 0.024) ** 2 / 4
        ratios.append(1.5 * 5 * (6 - x) ** 2 / 2 / (W * 235e3 * (1.0 if basis == "EN1990" else 0.9)))
    assert bend.ratio == pytest.approx(max(ratios), rel=1e-9)
    assert bend.station == pytest.approx(1000 * np.linspace(0, 6, 13)[int(np.argmax(ratios))])
