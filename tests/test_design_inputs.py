"""Tests of the design input data (roadmap step 3.1): model units, material strengths, section
shape / moduli / warping constant, rolled I-sections with fillets, reinforcement layout, design
data per frame, and backward compatible JSON.

References:
- Rolled sections: ArcelorMittal Europe - Long Products, "Sections and Merchant Bars / Sales
  Programme", version 2026-3 (file V2026_3, constructalia.arcelormittal.com). Dimensions and
  section properties from the tables on the pages given with each section below. The tables
  include the root fillets.
- Rectangle, circle and I-section without fillets: closed-form formulas of elementary mechanics
  of materials (for example Gere and Goodno, Mechanics of Materials, Appendix E).
- Cantilever tip deflection: Euler-Bernoulli / Timoshenko beam theory, w = PL^3/(3EI) + PL/(G As).
"""
import json
import math

import numpy as np
import pytest

from rafistruct import FIXED, Analysis, FrameDesign, Material, Model, RebarLayout, Section
from rafistruct.gui import templates

# name: (page with dimensions, page with properties,
#        (h, b, tw, tf, r) in mm,
#        (A cm2, Iy cm4, Wel.y cm3, Wpl.y cm3, Iz cm4, Wel.z cm3, Wpl.z cm3, It cm4, Iw 10^3 cm6))
ARCELORMITTAL_2026 = {
    "IPE 200": (58, 59, (200.0, 100.0, 5.6, 8.5, 12.0),
                (28.5, 1943, 194.3, 220.6, 142.3, 28.47, 44.61, 6.915, 12.98)),
    "IPE 300": (58, 59, (300.0, 150.0, 7.1, 10.7, 15.0),
                (53.8, 8356, 557, 628.3, 603.7, 80.50, 125.2, 19.91, 125.9)),
    "IPE 500": (56, 57, (500.0, 200.0, 10.2, 16.0, 21.0),
                (115.5, 48190, 1927, 2194, 2141, 214.1, 335.8, 89.09, 1249)),
    "HE 200 B": (68, 69, (200.0, 200.0, 9.0, 15.0, 18.0),
                 (78.1, 5696, 569.6, 642.5, 2003, 200.3, 305.8, 59.70, 171.1)),
    "HE 300 A": (66, 67, (290.0, 300.0, 8.5, 14.0, 27.0),
                 (112.5, 18260, 1259, 1383, 6309, 420.6, 641.1, 87.76, 1199)),
    "HE 400 B": (64, 65, (400.0, 300.0, 13.5, 24.0, 27.0),
                 (197.8, 57680, 2884, 3231, 10810, 721.2, 1104, 361.0, 3817)),
    "HD 360 x 196": (76, 77, (372.0, 374.0, 16.4, 26.2, 20.0),
                     (250.3, 63980, 3440, 3860, 22860, 1222, 1858, 530.9, 6828)),
}
# Local axes: 3 = major axis (EN y-y), 2 = minor axis (EN z-z). Table units -> mm.
_KEYS = (("A", 1e2), ("I3", 1e4), ("Wel3", 1e3), ("Wpl3", 1e3), ("I2", 1e4), ("Wel2", 1e3),
         ("Wpl2", 1e3), ("J", 1e4), ("Iw", 1e9))


@pytest.mark.parametrize("name", list(ARCELORMITTAL_2026))
def test_rolled_i_sections_match_arcelormittal_tables(name):
    """Rolled I/H sections with fillets vs the ArcelorMittal sales programme 2026-3 tables
    (pages in ARCELORMITTAL_2026). Acceptance (ROADMAP 3.1): < 1%."""
    _, _, (h, b, tw, tf, r), table = ARCELORMITTAL_2026[name]
    s = Section.i_shape(name, "S355", h, b, tf, tw, root_radius=r)
    for (key, unit), ref in zip(_KEYS, table):
        got = getattr(s, key)
        assert abs(got / (ref * unit) - 1.0) < 0.01, f"{name} {key}: {got} vs table {ref * unit}"
    assert s.shape == "I" and s.dims["root_radius"] == r


def test_i_section_without_fillets_closed_form():
    """root_radius = 0 keeps the plate model of earlier versions (A, I, J unchanged) and adds
    the closed-form section moduli of three rectangles."""
    h, b, tf, tw = 400.0, 180.0, 13.5, 8.6
    s = Section.i_shape("W", "S275", h, b, tf, tw)
    hw = h - 2 * tf
    assert s.A == pytest.approx(2 * b * tf + hw * tw, rel=1e-14)
    assert s.I3 == pytest.approx((b * h ** 3 - (b - tw) * hw ** 3) / 12, rel=1e-14)
    assert s.I2 == pytest.approx((2 * tf * b ** 3 + hw * tw ** 3) / 12, rel=1e-14)
    assert s.J == pytest.approx((2 * b * tf ** 3 + (h - tf) * tw ** 3) / 3, rel=1e-14)
    assert s.Wel3 == pytest.approx(s.I3 / (h / 2), rel=1e-14)
    assert s.Wel2 == pytest.approx(s.I2 / (b / 2), rel=1e-14)
    # plastic neutral axis at mid-depth: flanges + two half webs
    assert s.Wpl3 == pytest.approx(b * tf * (h - tf) + tw * hw ** 2 / 4, rel=1e-14)
    assert s.Wpl2 == pytest.approx(2 * tf * b ** 2 / 4 + hw * tw ** 2 / 4, rel=1e-14)
    # warping constant of two flanges a distance h - tf apart
    assert s.Iw == pytest.approx(tf * b ** 3 / 12 * (h - tf) ** 2 / 2, rel=1e-14)


def test_rectangle_and_circle_closed_form():
    s = Section.rectangle("R", "C30", depth=0.6, width=0.3)
    assert s.shape == "rectangle" and s.dims == {"depth": 0.6, "width": 0.3}
    assert s.Wel3 == pytest.approx(0.3 * 0.6 ** 2 / 6, rel=1e-14)
    assert s.Wel2 == pytest.approx(0.6 * 0.3 ** 2 / 6, rel=1e-14)
    assert s.Wpl3 == pytest.approx(0.3 * 0.6 ** 2 / 4, rel=1e-14)
    assert s.Wpl2 == pytest.approx(0.6 * 0.3 ** 2 / 4, rel=1e-14)
    c = Section.circle("C", "C30", 0.5)
    assert c.Wel2 == c.Wel3 == pytest.approx(math.pi * 0.5 ** 3 / 32, rel=1e-14)
    assert c.Wpl2 == c.Wpl3 == pytest.approx(0.5 ** 3 / 6, rel=1e-14)
    assert c.Iw == 0.0
    g = Section("G", "C30", 0.1, 1e-3, 2e-3, 1e-4)
    assert g.shape is None and g.Wel3 is None and g.Wpl3 is None and g.Iw is None


def test_units_label():
    assert Model("m").units is None
    assert Model("m", "kN-m").units == "kN-m"
    m = Model("m")
    m.units = "N-mm"
    assert m.units == "N-mm"
    for bad in ("kN", "kNm", "kN-km", "MPa-mm", "kn-m"):
        with pytest.raises(ValueError, match="units"):
            Model("m", bad)
    m.units = None
    assert m.units is None


def test_material_strengths():
    s = Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3)
    assert (s.fy, s.fu, s.fc, s.fyr) == (355e3, 490e3, None, None)
    with pytest.raises(ValueError, match="Material 'X': fy"):
        Material("X", 2e8, fy=0.0)
    with pytest.raises(ValueError, match="Material 'X': fc"):
        Material("X", 3e7, fc=-30e3)


def test_rebar_layout_validation():
    col = RebarLayout("column", bar_diameter=0.025, cover=0.05, n_bars_2=4, n_bars_3=3)
    s = Section.rectangle("C40", "C30", 0.4, 0.4, rebar=col)
    assert s.rebar.n_bars_2 == 4
    beam = RebarLayout("beam", bar_diameter=0.02, cover_top=0.05, cover_bottom=0.06)
    Section.rectangle("B30x60", "C30", 0.6, 0.3, rebar=beam)
    with pytest.raises(ValueError, match="Section 'C40' reinforcement: a column layout needs"):
        Section.rectangle("C40", "C30", 0.4, 0.4, rebar=RebarLayout("column", 0.025, cover=0.05))
    with pytest.raises(ValueError, match="n_bars_3 must be an integer >= 2"):
        Section.rectangle("C40", "C30", 0.4, 0.4,
                          rebar=RebarLayout("column", 0.025, cover=0.05, n_bars_2=3, n_bars_3=1))
    with pytest.raises(ValueError, match="kind 'slab'"):
        Section.rectangle("C40", "C30", 0.4, 0.4, rebar=RebarLayout("slab", 0.025))
    with pytest.raises(ValueError, match="only supported on rectangular"):
        Section("G", "C30", 0.1, 1e-3, 1e-3, 1e-3, rebar=col)


def _cantilever(units=None) -> Model:
    m = Model("Cantilever", units)
    m.add_material(Material("S355", 2.1e8, 0.3, 0.0, fy=355e3, fu=490e3))
    sec = Section.i_shape("IPE 300", "S355", 0.300, 0.150, 0.0107, 0.0071, root_radius=0.015)
    m.add_section(sec)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 4.0, 0, 0)
    m.add_frame("F1", "A", "B", "IPE 300")
    m.add_load_case("P")
    m.add_nodal_load("P", "B", FZ=-10.0)
    return m


def test_cantilever_with_fillets_beam_theory_and_equilibrium():
    """The section with fillets is used by the analysis: tip deflection vs beam theory."""
    m = _cantilever()
    s, mat = m.sections["IPE 300"], m.materials["S355"]
    a = Analysis(m).run()
    w = a.displacement("P", "B")[2]
    # local axis 2 of a horizontal frame is +Z: the load acts along axis 2 and bends
    # about axis 3 (I3, shear area As2)
    ref = -(10.0 * 4.0 ** 3 / (3 * mat.E * s.I3) + 10.0 * 4.0 / (mat.G * s.As2))
    assert w == pytest.approx(ref, rel=1e-9)
    R = a.reaction("P", "A")
    assert abs(R[2] - 10.0) <= 1e-9 * 10.0


def test_frame_design_data():
    m = _cantilever()
    assert m.design_data("F1") == FrameDesign()
    m.set_frame_design("F1", k_minor=0.7, l_ltb=0.5, member_type="beam")
    m.set_frame_design("F1", C1=1.13)
    d = m.design_data("F1")
    assert (d.k_minor, d.l_ltb, d.member_type, d.C1, d.Cb, d.k_major) == (0.7, 0.5, "beam", 1.13, None, 1.0)
    m.set_frame_design("F1")
    assert m.design_data("F1") == FrameDesign()
    with pytest.raises(KeyError, match="Frame 'X'"):
        m.set_frame_design("X", k_major=2.0)
    with pytest.raises(ValueError, match="Frame 'F1' design data: k_major must be > 0"):
        m.set_frame_design("F1", k_major=0.0)
    with pytest.raises(ValueError, match="member_type 'brace'"):
        m.set_frame_design("F1", member_type="brace")
    with pytest.raises(TypeError):
        m.set_frame_design("F1", K=1.0)


def test_json_round_trip_keeps_design_inputs(tmp_path):
    m = _cantilever("kN-m")
    m.add_section(Section.rectangle("C40", "S355", 0.4, 0.4,
                                    rebar=RebarLayout("column", 0.025, cover=0.05, n_bars_2=4, n_bars_3=4)))
    m.set_frame_design("F1", k_minor=0.7, Cb=1.14, member_type="column")
    p = tmp_path / "m.json"
    m.save(str(p))
    m2 = Model.load(str(p))
    assert m2.units == "kN-m"
    assert m2.materials["S355"].fy == 355e3 and m2.materials["S355"].fc is None
    assert m2.sections["IPE 300"] == m.sections["IPE 300"]
    assert m2.sections["C40"].rebar == m.sections["C40"].rebar
    assert isinstance(m2.sections["C40"].rebar, RebarLayout)
    assert m2.design_data("F1") == m.design_data("F1")
    assert json.loads(p.read_text())["frame_design"]["F1"]["k_minor"] == 0.7


def test_old_json_without_design_keys_opens():
    """A file written before step 3.1 (no units, strengths, shape, moduli, rebar, frame_design)."""
    old = {
        "name": "Old",
        "materials": [{"name": "C30", "E": 3.25e7, "nu": 0.2, "weight": 0.0}],
        "sections": [{"name": "B30x60", "material": "C30", "A": 0.18, "I2": 0.00135,
                      "I3": 0.0054, "J": 0.0037, "As2": 0.15, "As3": 0.15}],
        "nodes": [{"name": "A", "x": 0, "y": 0, "z": 0, "restraint": [True] * 6,
                   "spring": [0.0] * 6},
                  {"name": "B", "x": 5, "y": 0, "z": 0, "restraint": [False] * 6,
                   "spring": [0.0] * 6}],
        "frames": [{"name": "F1", "node_i": "A", "node_j": "B", "section": "B30x60",
                    "angle": 0.0, "release_i": [False] * 6, "release_j": [False] * 6}],
        "load_cases": [{"name": "P", "self_weight": 0.0,
                        "nodal": [{"node": "B", "values": [0, 0, -20.0, 0, 0, 0]}]}],
        "combinations": [],
    }
    m = Model.from_dict(json.loads(json.dumps(old)))
    assert m.units is None and m.frame_design == {}
    s = m.sections["B30x60"]
    assert s.shape is None and s.Wpl3 is None and s.Iw is None and s.rebar is None
    assert m.materials["C30"].fc is None
    assert m.design_data("F1") == FrameDesign()
    a = Analysis(m).run()
    E, G = 3.25e7, 3.25e7 / 2.4
    ref = -(20.0 * 5.0 ** 3 / (3 * E * 0.0054) + 20.0 * 5.0 / (G * 0.15))
    assert a.displacement("P", "B")[2] == pytest.approx(ref, rel=1e-9)
    assert abs(a.reaction("P", "A")[2] - 20.0) <= 1e-9 * 20.0


def test_gui_divide_keeps_absolute_unbraced_length_and_delete_drops_data():
    doc = templates.continuous_beam(1, 6.0)
    m = doc.model
    name = next(iter(m.frames))
    m.set_frame_design(name, l_ltb=1.0, l_minor=0.5, k_minor=0.8, C1=1.3)
    with doc.edit():
        new = doc.divide_frame(name, 3)
    assert name not in m.frame_design
    for nn in new:
        d = m.design_data(nn)
        # each segment is 2 m long: the 6 m (LTB) and 3 m (minor) unbraced lengths are kept
        assert d.l_ltb == pytest.approx(3.0, rel=1e-12)
        assert d.l_minor == pytest.approx(1.5, rel=1e-12)
        assert (d.k_minor, d.C1) == (0.8, 1.3)
    with doc.edit():
        doc.delete([("frame", new[0])])
    assert new[0] not in m.frame_design and new[1] in m.frame_design
