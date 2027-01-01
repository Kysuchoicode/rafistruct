"""Pipe, box, channel, tee and angle sections (ROADMAP 13.10).

References: hollow sections as the difference of two solid ones; area and second moments of area of the drawn outline by
Green's theorem; shear areas written down by hand; closed form of a cantilever.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.design import NOT_SUPPORTED, check_members
from rafistruct.design.ec3 import EC3
from rafistruct.gui.geometry import extrude_outline, section_hole, section_outline

SECTIONS = [Section.pipe("P", "S", 0.2191, 0.008), Section.box("B", "S", 0.3, 0.2, 0.012, 0.01),
            Section.channel("C", "S", 0.2, 0.08, 0.011, 0.007), Section.tee("T", "S", 0.15, 0.2, 0.015, 0.009),
            Section.angle("L", "S", 0.12, 0.08, 0.01, 0.01)]


def _green(P):
    """A, centroid, second moments about the centroid of a polygon (y2, y3)."""
    y, z = P.T
    y1, z1 = np.roll(P, -1, axis=0).T
    c = y * z1 - y1 * z
    A = c.sum() / 2
    cy, cz = ((y + y1) * c).sum() / (6 * A), ((z + z1) * c).sum() / (6 * A)
    Iy = ((y * y + y * y1 + y1 * y1) * c).sum() / 12 - A * cy ** 2          # integral of y2^2: I3
    Iz = ((z * z + z * z1 + z1 * z1) * c).sum() / 12 - A * cz ** 2
    s = np.sign(A)
    return A * s, cy, cz, Iz * s, Iy * s


@pytest.mark.parametrize("sec", SECTIONS[1:], ids=lambda s: s.shape)
def test_properties_equal_those_of_the_outline(sec):
    A, cy, cz, I2, I3 = _green(section_outline(sec)[0])
    if section_hole(sec) is not None:
        a, _, _, i2, i3 = _green(section_hole(sec))
        A, I2, I3 = A - a, I2 - i2, I3 - i3
    assert np.allclose((sec.A, sec.I2, sec.I3), (A, I2, I3), rtol=1e-12)
    assert abs(cy) < 1e-15 and abs(cz) < 1e-15          # drawn about the centroid, where the element axis is


def test_hollow_sections():
    p, b = SECTIONS[:2]
    ri = 0.2191 - 0.016
    assert np.allclose((p.A, p.I3, p.J), (np.pi / 4 * (0.2191 ** 2 - ri ** 2), np.pi / 64 * (0.2191 ** 4 - ri ** 4),
                                          np.pi / 32 * (0.2191 ** 4 - ri ** 4)), rtol=1e-12)
    assert np.allclose((b.A, b.I3, b.Wel3), (0.06 - 0.276 * 0.18, (0.2 * 0.3 ** 3 - 0.18 * 0.276 ** 3) / 12,
                                             (0.2 * 0.3 ** 3 - 0.18 * 0.276 ** 3) / 12 / 0.15), rtol=1e-12)


def test_torsion_constants():
    """Bredt for a thin square tube: J = a^3 t. Open sections: sum of s t^3 / 3 along the middle lines."""
    assert np.isclose(Section.box("B", "S", 1.0, 1.0, 1e-6, 1e-6).J, 1e-6, rtol=1e-5)
    c, t, l = SECTIONS[2:]
    assert np.isclose(c.J, (2 * 0.0765 * 0.011 ** 3 + 0.189 * 0.007 ** 3) / 3, rtol=1e-12)
    assert np.isclose(t.J, (0.2 * 0.015 ** 3 + 0.1425 * 0.009 ** 3) / 3, rtol=1e-12)
    assert np.isclose(l.J, (0.075 + 0.115) * 0.01 ** 3 / 3, rtol=1e-12)


@pytest.mark.parametrize("make, dims", [("pipe", (0.1, 0.05)), ("pipe", (0.1, 0.0)), ("box", (0.1, 0.1, 0.05, 0.01)),
                                        ("channel", (0.1, 0.1, 0.01, 0.1)), ("tee", (0.1, 0.1, 0.1, 0.01)),
                                        ("angle", (0.1, -0.1, 0.01, 0.01))])
def test_impossible_dimensions(make, dims):
    with pytest.raises(ValueError, match="section"):
        getattr(Section, make)("X", "S", *dims)


def test_shear_areas():
    """Plates along the force over the full outside dimension; tee and flanges of the channel with 5/6 as a rectangle or a pair of flanges; pipe:
    A 6 (1 + m^2)^2 / (7 (1 + m^2)^2 + 20 m^2), m = inner / outer radius (Cowper 1966, nu = 0)."""
    m2 = (1 - 0.016 / 0.2191) ** 2
    pipe = SECTIONS[0].A * 6 * (1 + m2) ** 2 / (7 * (1 + m2) ** 2 + 20 * m2)
    want = {"pipe": (pipe, pipe), "box": (2 * 0.3 * 0.01, 2 * 0.2 * 0.012), "channel": (0.2 * 0.007, 2 * 0.08 * 0.011),
            "tee": (0.15 * 0.009, 5 / 6 * 0.2 * 0.015), "angle": (0.12 * 0.01, 0.08 * 0.01)}
    for s in SECTIONS:
        assert np.allclose((s.As2, s.As3), want[s.shape], rtol=1e-9), s.shape
    p = Section.pipe("P", "S", 1.0, 1e-5)               # thin wall: A / 2
    assert np.isclose(p.As2, p.A / 2, rtol=1e-4)


@pytest.mark.parametrize("sec", SECTIONS, ids=lambda s: s.shape)
def test_cantilever_and_member_check(sec):
    """Tip displacement P L^3/(3 E I) + P L/(G As) in both planes; the member check says "not supported". The load at the
    centroid of the channel also has the torque P e about its shear centre: it twists the tip by P e L/(G J), which moves the
    centroid by e times that angle (see test_shear_centre.py). Angle: unsymmetric bending with I23."""
    m = Model("c", "kN-m")
    m.add_material(Material("S", 2.1e8, 0.3, 0.0, fy=355e3))
    m.add_section(sec)
    m.add_node("A", 0, 0, 0, restraint=FIXED)
    m.add_node("B", 2, 0, 0)
    m.add_frame("F", "A", "B", sec.name)
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FY=5.0, FZ=-10.0)
    m.add_combination("U", {"Q": 1.5}, basis="EN1990")
    a = Analysis(m).run()
    D = sec.I2 * sec.I3 - sec.I23 ** 2
    G, u = 2.1e8 / 2.6, a.displacement("Q", "B")
    e = 0.0
    if sec.shape == "channel":
        h, b, tf, tw = 0.2 - 0.011, 0.08 - 0.0035, 0.011, 0.007
        c3 = (0.2 * 0.007 * 0.0035 + 2 * 0.073 * 0.011 * 0.0435) / (0.2 * 0.007 + 2 * 0.073 * 0.011)    # from the back of the web
        e = 3 * b ** 2 * tf / (h * tw + 6 * b * tf) + c3 - 0.0035
    assert np.isclose(-u[3], 10 * e * 2 / (G * sec.J), rtol=1e-9, atol=1e-15)
    assert np.isclose(-u[2], 8 / (3 * 2.1e8) * (10 * sec.I2 - 5 * sec.I23) / D + 10 * 2 / (G * sec.As2) + 10 * e ** 2 * 2 / (G * sec.J), rtol=1e-9)
    assert np.isclose(u[1], 8 / (3 * 2.1e8) * (5 * sec.I3 - 10 * sec.I23) / D + 5 * 2 / (G * sec.As3), rtol=1e-9)
    assert np.allclose(a.base_reaction("Q")[:3], (0, -5, 10), atol=1e-8)
    assert Model.from_dict(m.to_dict()).sections[sec.name] == sec
    assert check_members(a, EC3()).members["F"].status == NOT_SUPPORTED


def test_hollow_solid_is_closed():
    """Every edge of the drawn solid belongs to two faces."""
    for sec in SECTIONS[:2]:
        pts, faces = extrude_outline((0, 0, 0), (0, 0, 3), section_outline(sec)[0], hole=section_hole(sec))
        F = faces.reshape(-1, 5)[:, 1:]
        edges = np.sort(np.vstack([F[:, [k, (k + 1) % 4]] for k in range(4)]), axis=1)
        assert (np.unique(edges, axis=0, return_counts=True)[1] == 2).all() and len(pts) == F.max() + 1
