"""Free vibration and response spectrum models (ROADMAP step 11), compared with OpenSees by verification/opensees_benchmark.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from rafistruct import FIXED, PINNED, Material, Model, Section  # noqa: E402
from rafistruct.spectra import Spectrum  # noqa: E402

TABLE = [(0.0, 0.10), (0.05, 0.16), (0.2, 0.25), (0.45, 0.25), (0.8, 0.14), (1.5, 0.075), (3.0, 0.03), (6.0, 0.02)]


def _cases(m: Model) -> None:
    m.add_spectrum(Spectrum("SX", "table", points=TABLE))
    m.add_spectrum(Spectrum("SY", "table", points=[(t, 0.8 * a + 0.01) for t, a in TABLE]))
    m.add_spectrum_case("EX", {"X": "SX"}, eccentricity=0.0)
    m.add_spectrum_case("EXY", {"X": "SX", "Y": ("SY", 1.2)}, eccentricity=0.0)
    m.add_spectrum_case("E30", {"X": "SX", "Y": "SY", "Z": ("SX", 0.5)}, directional="100+30", damping=0.03, eccentricity=0.0)
    m.add_spectrum_case("ESRSS", {"X": "SX", "Y": "SY"}, modal="SRSS", eccentricity=0.0)
    m.add_combination("SEIS", {"DEAD": 1.0, "LIVE": 0.3, "EXY": 1.0})
    m.add_combination("SEIS2", {"DEAD": 1.0, "E30": -1.0})


def d1() -> Model:
    """Three-storey frame with rigid floors, an unsymmetric plan, the masses from loads."""
    m = Model("D1", "kN-m")
    m.add_material(Material("C30", 3.2e7, 0.2, 25.0))
    m.add_section(Section.rectangle("C40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("C30x60", "C30", 0.3, 0.6))
    m.add_section(Section.rectangle("B25x50", "C30", 0.25, 0.5))
    xs, ys, zs = (0.0, 6.0, 11.0), (0.0, 5.0), (0.0, 4.0, 7.3, 10.6)
    for k, z in enumerate(zs):
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if not (k == 3 and i == 2):
                    m.add_node(f"N{i}{j}{k}", x, y, z, FIXED if k == 0 else (False,) * 6)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for k in (1, 2, 3):
        for i in range(3):
            for j in range(2):
                if f"N{i}{j}{k}" in m.nodes:
                    m.add_frame(f"C{i}{j}{k}", f"N{i}{j}{k - 1}", f"N{i}{j}{k}", "C30x60" if i == 0 else "C40", angle=30.0 * j)
        beams = [(f"N{i}{j}{k}", f"N{i + 1}{j}{k}") for i in range(2) for j in range(2)] + [(f"N{i}0{k}", f"N{i}1{k}") for i in range(3)]
        for a, b in beams:
            if a in m.nodes and b in m.nodes:
                n = f"B{a[1:]}{b[1:]}"
                m.add_frame(n, a, b, "B25x50")
                m.add_distributed_load("DEAD", n, "Gravity", 12.0)
                m.add_distributed_load("LIVE", n, "Gravity", 8.0, 0.1, 0.6)
        m.add_diaphragm(f"D{k}", [n for n in m.nodes if n.endswith(str(k))])
    m.add_point_load("DEAD", "B001101", "Gravity", 40.0, 0.25)
    m.set_mass_source(False, {"DEAD": 1.0, "LIVE": 0.24})
    m.set_modes(9)
    _cases(m)
    return m


def d2() -> Model:
    """Frame without rigid floors: inclined members, hinges, springs, end offsets, modifiers; masses of the elements."""
    m = Model("D2", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5))
    m.add_section(Section.i_shape("H300", "S355", 0.3, 0.3, 0.015, 0.01))
    m.add_section(Section.i_shape("H400", "S355", 0.4, 0.2, 0.013, 0.008))
    pts = {"A": (0, 0, 0), "B": (7, 0, 0.5), "C": (0.5, 6, 0), "D": (7.5, 6.5, 0), "A1": (0.4, 0, 4.2), "B1": (7, 0, 4.2),
           "C1": (0.5, 6, 4.2), "D1": (7.2, 6.5, 4.4), "T": (3.6, 3.2, 6.8)}
    for n, p in pts.items():
        m.add_node(n, *p, FIXED if n in "AB" else PINNED if n in "C" else (False,) * 6,
                   (3e4, 2e4, 9e4, 5e3, 6e3, 1e3) if n == "D" else (0.0,) * 6, mass=3.0 if n == "T" else 0.0)
    for i, n in enumerate("ABCD"):
        m.add_frame(f"C{n}", n, n + "1", "H300", angle=15.0 * i, modifiers=(1, 1, 1, 1, 1, 0.8, 1.5, 1))
        m.add_frame(f"R{n}", n + "1", "T", "H400", release_j=(False,) * 5 + (n == "B",))
    for a, b in ("AB", "BD", "DC", "CA"):
        m.add_frame(f"B{a}{b}", a + "1", b + "1", "H400")
    m.set_end_offsets("BAB", 0.15, 0.25, 0.5)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_nodal_load("LIVE", "T", FZ=-30.0, FX=4.0)
    m.add_distributed_load("LIVE", "BBD", "Gravity", 6.0, value_end=1.0)
    m.set_mass_source(True, {"LIVE": 0.5})
    m.set_modes(10)
    _cases(m)
    return m


def d3() -> Model:
    """Slab on beams and columns (Shell-Thin), masses of the elements and of an area load."""
    m = Model("D3", "kN-m")
    m.add_material(Material("C30", 3.2e7, 0.2, 25.0))
    m.add_section(Section.rectangle("C40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("B30x50", "C30", 0.3, 0.5))
    m.add_shell_section("S180", "C30", 0.18, "thin")
    grid = m.mesh_quad("S", [(0, 0, 3.5), (8, 0, 3.5), (8, 6, 3.5), (0, 6, 3.5)], 4, 3, "S180")
    corners = [grid[0][0], grid[0][-1], grid[-1][-1], grid[-1][0]]
    for k, n in enumerate(corners):
        x, y, _ = m.nodes[n].xyz
        m.add_node(f"F{k}", x, y, 0.0, FIXED)
        m.add_frame(f"C{k}", f"F{k}", n, "C40")
    edges = [grid[0], grid[-1], [r[0] for r in grid], [r[-1] for r in grid]]
    for e, line in enumerate(edges):
        for k, (a, b) in enumerate(zip(line, line[1:])):
            m.add_frame(f"B{e}{k}", a, b, "B30x50")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 4.0)
    m.set_mass_source(True, {"LIVE": 0.3})
    m.set_modes(8)
    _cases(m)
    return m


MODELS = {"D1": d1, "D2": d2, "D3": d3}
