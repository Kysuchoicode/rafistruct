"""View tools (ROADMAP 14.1) and the settings and values of the result displays (14.2). No screen is needed.

References: names by set arithmetic, camera by geometry, displacements and forces of ``Analysis``, closed forms of beams.
"""
import math

import numpy as np
import pytest

from rafistruct import FIXED, Material, Model, Section
from rafistruct.gui import result_display as RD, selecting as SE
from rafistruct.gui.document import Document
from rafistruct.gui.geometry import turntable


# --- selecting by name -------------------------------------------------------------------------------------------
def _names(names):
    m = Model("n")
    for k, n in enumerate(names):
        m.add_node(n, k, 0, 0)
    return m


def _by_name(names, text):
    found, missing = SE.by_name(_names(names), "node", text)
    assert all(kind == "node" for kind, _ in found)
    return {n for _, n in found}, missing


@pytest.mark.parametrize("text, found, missing", [
    ("N1, N3", {"N1", "N3"}, []),
    ("N1 N3;B1", {"N1", "N3", "B1"}, []),
    ("N2-N4", {"N2", "N3", "N4"}, []),
    ("N4-2", {"N2", "N3", "N4"}, []),
    ("N3 - N6", {"N3", "N4"}, ["N5-6"]),
    ("N*", {"N1", "N2", "N3", "N4", "N4-1"}, []),
    ("B?, X*", {"B1", "B7"}, ["X*"]),
    ("7, 12", {"B7", "12"}, []),
    ("1", set(), ["1 (N1 or B1?)"]),
    ("N9, n1", set(), ["N9", "n1"]),
    ("N4-1", {"N4-1"}, []),
    ("my node, A-B", {"my node", "A-B"}, []),
    ("800000-900000", set(), ["800000-900000"]),
    (" , ", set(), []),
])
def test_names_typed_in_the_status_bar(text, found, missing):
    names = ["N1", "N2", "N3", "N4", "N4-1", "B1", "B7", "12", "my node", "A-B"]
    assert _by_name(names, text) == (found, missing)


def test_only_the_chosen_kind_is_selected():
    m = _names(["1", "2"])
    m.add_material(Material("S", 2e8, 0.3))
    m.add_section(Section.rectangle("R", "S", 0.2, 0.2))
    m.add_frame("1", "1", "2", "R")
    assert SE.by_name(m, "frame", "1-2") == ({("frame", "1")}, ["2"])
    assert SE.by_name(m, "link", "1") == (set(), ["1"])


# --- turning the view --------------------------------------------------------------------------------------------
def test_turntable_keeps_z_upright_and_the_distance():
    focus = np.array([1.0, 2.0, 3.0])
    p, up = turntable(focus + [5.0, 0.0, 0.0], focus, 90.0, 0.0)
    assert np.allclose(p - focus, [0, -5, 0], atol=1e-12) and np.allclose(up, [0, 0, 1])
    p, _ = turntable(focus + [5.0, 0.0, 0.0], focus, 0.0, 30.0)
    assert np.allclose(p - focus, [5 * math.cos(math.radians(30)), 0, 2.5])
    p, _ = turntable(focus + [5.0, 0.0, 0.0], focus, 0.0, 500.0)
    assert np.isclose(np.linalg.norm(p - focus), 5.0) and 0 < math.hypot(*(p - focus)[:2]) < 0.1
    p, _ = turntable(focus + [0.0, 0.0, 5.0], focus, 10.0, 0.0)     # from a plan view
    assert np.isfinite(p).all()


# --- settings ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", [
    RD.DeformedOptions(scale=0.0), RD.DeformedOptions(range=(2.0, 1.0)), RD.DeformedOptions(component="Rx"),
    RD.DeformedOptions(increments=0), RD.FrameOptions(component="M1"), RD.FrameOptions(scale=-1.0), RD.FrameOptions(point="all"),
    RD.FrameOptions(stress_component="S22"), RD.ShellOptions(range=(1.0, 1.0)), RD.ShellOptions(averaging="some"),
    RD.ShellOptions(range=(0.0, math.nan)), RD.ShellOptions(component="S11")])
def test_impossible_settings_are_refused(bad):
    with pytest.raises(ValueError):
        bad.check()


def test_defaults_are_possible():
    for o in (RD.DeformedOptions, RD.FrameOptions, RD.ShellOptions):
        assert o().check() == o()


def test_animation_steps():
    s = RD.DeformedOptions(increments=3).phases()
    assert np.allclose(s, [math.sin(math.radians(30 * k)) for k in range(12)], atol=1e-12)
    p = RD.DeformedOptions(increments=3, positive_only=True).phases()
    assert min(p) >= 0.0 and np.isclose(max(p), 1.0) and len(p) == 6


# --- frames ------------------------------------------------------------------------------------------------------
def _cantilevers():
    """F: circular, G: general section. 2 m, 10 kN down at the tip; ENV: this load or 4 kN up."""
    m = Model("c", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3))
    m.add_section(Section.circle("C", "S", 0.2))
    m.add_section(Section("GEN", "S", 0.03, 1e-4, 1e-4, 1e-4))
    m.add_load_case("Q")
    m.add_load_case("UP")
    for k, (f, sec) in enumerate((("F", "C"), ("G", "GEN"))):
        m.add_node(f"A{f}", 0, k, 0, restraint=FIXED)
        m.add_node(f"B{f}", 2, k, 0)
        m.add_frame(f, f"A{f}", f"B{f}", sec)
        m.add_nodal_load("Q", f"B{f}", 0, 0, -10, 0, 0, 0)
        m.add_nodal_load("UP", f"B{f}", 0, 0, 4, 0, 0, 0)
    m.add_combination("ENV", {"Q": 1.0, "UP": 1.0}, "envelope")
    doc = Document(m)
    doc.run_analysis()
    assert np.allclose(doc.analysis.base_reaction("Q")[:3], [0, 0, 20], rtol=1e-9, atol=1e-9)
    return doc


def test_stress_diagram_of_a_cantilever():
    doc = _cantilevers()
    W = math.pi * 0.2 ** 3 / 32
    xs, (hi, lo) = RD.frame_values(doc, "Q", "F", RD.FrameOptions(stress=True))
    assert np.allclose(hi, 10 * (2 - xs) / W, rtol=1e-9, atol=1e-6) and np.allclose(lo, -hi, atol=1e-6)
    _, (one,) = RD.frame_values(doc, "Q", "F", RD.FrameOptions(stress=True, point=1))
    assert np.allclose(one, lo, atol=1e-6)                       # point 1 is at the bottom, in compression
    _, (hi, lo) = RD.frame_values(doc, "ENV", "F", RD.FrameOptions(stress=True, point=8))
    assert np.allclose([hi[0], lo[0]], [20 / W, -8 / W], rtol=1e-9)
    _, (only,) = RD.frame_values(doc, "ENV", "F", RD.FrameOptions(stress=True, point=8, step="min"))
    assert np.allclose(only, lo)
    text = RD.frame_text(doc, "Q", "F", RD.FrameOptions(stress=True, point="max"), 0.0)
    assert text == f"F, x = 0.000 m\nS11 = {20 / W:.5g} kN/m²"


def test_values_that_do_not_exist_are_not_drawn_as_zero():
    doc = _cantilevers()
    assert RD.frame_values(doc, "Q", "G", RD.FrameOptions(stress=True)) is None                 # only the centroid is known
    assert RD.frame_values(doc, "Q", "G", RD.FrameOptions(stress=True, point=0)) is not None
    assert RD.frame_values(doc, "Q", "G", RD.FrameOptions(stress=True, point=0, stress_component="SVM")) is None
    assert RD.frame_values(doc, "Q", "F", RD.FrameOptions(stress=True, point=16)) is None
    assert RD.frame_text(doc, "Q", "G", RD.FrameOptions(stress=True), 0.0) == ""
    with pytest.raises(ValueError, match="SVM is not available for 'ENV'"):
        RD.frame_values(doc, "ENV", "F", RD.FrameOptions(stress=True, stress_component="SVM"))
    assert not RD.available("SMax", True) and RD.available("SMax", False) and RD.available("S12", True)
    assert RD.point_numbers(doc) == list(range(9))


def test_force_diagram_of_an_envelope():
    doc = _cantilevers()
    _, both = RD.frame_values(doc, "ENV", "F", RD.FrameOptions())
    _, (largest,) = RD.frame_values(doc, "ENV", "F", RD.FrameOptions(step="max"))
    assert np.allclose([both[0][0], both[1][0]], [8, -20], rtol=1e-9) and np.allclose(largest, both[0])


def test_displacement_components():
    u = np.array([[3.0, -4.0, 12.0], [0.0, 1.0, 0.0]])
    assert np.allclose(RD.DeformedOptions().value(u), [13, 1])
    assert np.allclose(RD.DeformedOptions(component="Uy").value(u), [-4, 1])


# --- shells ------------------------------------------------------------------------------------------------------
def _floor_and_wall():
    """Two slabs and a wall that meet at X = 2, loaded so that every shell has other values."""
    m = Model("w", "kN-m")
    m.add_material(Material("C", 3e7, 0.2))
    m.add_shell_section("SL", "C", 0.2, "thin")
    for i in range(3):
        for j in range(2):
            m.add_node(f"{i}{j}", 2 * i, 2 * j, 3, restraint=FIXED if i == 0 else (False,) * 6)
    for j in range(2):
        m.add_node(f"W{j}", 2, 2 * j, 0, restraint=FIXED)
    m.add_shell("S1", ["00", "10", "11", "01"], "SL")
    m.add_shell("S2", ["10", "20", "21", "11"], "SL")
    m.add_shell("W", ["W0", "W1", "11", "10"], "SL")
    m.add_load_case("Q")
    m.add_nodal_load("Q", "20", 0, 0, -10, 0, 0, 0)
    m.add_nodal_load("Q", "21", 20, 0, -10, 0, 0, 0)
    m.add_group("FLOOR", shells=("S1", "S2"))
    doc = Document(m)
    doc.run_analysis()
    assert np.allclose(doc.analysis.base_reaction("Q")[:3], [-20, 0, 20], rtol=1e-9, atol=1e-9)
    return doc


@pytest.mark.parametrize("comp", ["F11", "M11", "MMax", "VMax"])
def test_averaging_at_the_joints(comp):
    doc = _floor_and_wall()
    raw = RD.shell_corner_values(doc, "Q", RD.ShellOptions(component=comp, averaging="none"))
    if comp in ("F11", "M11"):
        assert np.isclose(raw["S2"][1], doc.analysis.shell_forces("Q", "S2", 1)[comp], rtol=1e-12)
    every = RD.shell_corner_values(doc, "Q", RD.ShellOptions(component=comp))
    floor = RD.shell_corner_values(doc, "Q", RD.ShellOptions(component=comp, averaging="groups", groups=("FLOOR",)))
    s1, s2, w = raw["S1"][1], raw["S2"][0], raw["W"][3]        # the three values at node 10
    assert np.isclose(every["S1"][1], (s1 + s2 + w) / 3) and every["S1"][1] == every["S2"][0] == every["W"][3]
    assert np.isclose(floor["S1"][1], (s1 + s2) / 2) and floor["S1"][1] == floor["S2"][0]
    assert floor["W"] == raw["W"]                               # in no chosen group: not averaged
    assert every["S1"][0] == raw["S1"][0]


def test_shells_with_different_axes_are_noticed():
    doc = _floor_and_wall()
    assert RD.shells_with_other_axes(doc, ["S1", "S2", "W"]) and not RD.shells_with_other_axes(doc, ["S1", "S2"])


def test_faces_and_envelopes_of_shells():
    doc = _floor_and_wall()
    r = doc.analysis.shell_forces("Q", "S2", 0)
    for top, sign in ((True, -1), (False, 1)):
        v = RD.shell_corner_values(doc, "Q", RD.ShellOptions(stress=True, top=top, averaging="none"))
        assert np.isclose(v["S2"][0], r["F11"] / 0.2 + sign * 6 * r["M11"] / 0.04, rtol=1e-12)
