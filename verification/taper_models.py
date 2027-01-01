"""Models whose sections vary along the members (ROADMAP 13.16, 13.17), group T of ``opensees_benchmark.py``."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from rafistruct import FIXED, PINNED, Material, Model, Section  # noqa: E402
from rafistruct.nonprismatic import Segment  # noqa: E402


def frame() -> Model:
    """Portal frame with tapered columns and rafters, and cantilevers of 6 m with the three laws of EI33."""
    m = Model("taper frame", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3, alpha=1.2e-5))
    for n, h in (("I800", 0.8), ("I500", 0.5), ("I300", 0.3)):
        m.add_section(Section.i_shape(n, "S355", h, 0.25, 0.014, 0.010))
    m.add_nonprismatic("COLUMN", [Segment("I300", "I800", ei33=2)])
    m.add_nonprismatic("RAFTER", [Segment("I800", "I500", 3.0, False, ei33=2), Segment("I500", "I500"),
                                  Segment("I500", "I300", 0.5, ei33=3)])
    for n, x, z in (("A", 0, 0), ("B", 0, 6), ("C", 10, 7), ("D", 20, 6), ("E", 20, 0)):
        m.add_node(n, x, 0, z, FIXED if z == 0 else (False,) * 6)
    for n, i, j, s, angle in (("C1", "A", "B", "COLUMN", 0), ("C2", "E", "D", "COLUMN", 0), ("R1", "B", "C", "RAFTER", 0),
                              ("R2", "D", "C", "RAFTER", 0)):
        m.add_frame(n, i, j, s, angle)
    for n, segments in (("TAPER1", [Segment("I500", "I300", ei33=2)]), ("TAPER2", [Segment("I500", "I300", 1.5, False, ei33=3), Segment("I300", "I300")]),
                        ("TAPER3", [Segment("I500", "I300")])):
        k = int(n[-1])
        m.add_nonprismatic(n, segments)
        m.add_node(f"P{k}", 0, 5 * k, 0, FIXED)
        m.add_node(f"Q{k}", 6, 5 * k, 0)
        m.add_frame(n, f"P{k}", f"Q{k}", n)
    m.add_load_case("DEAD", self_weight=1.0)
    for c in ("SNOW", "WIND", "TEMP"):
        m.add_load_case(c)
    for r in ("R1", "R2"):
        m.add_distributed_load("SNOW", r, "Gravity", 6.0)
        m.add_frame_temperature("TEMP", r, 25.0, gradient_2=8.0)
    m.add_point_load("SNOW", "R1", "Gravity", 15.0, 0.35)
    m.add_distributed_load("WIND", "C1", "X", 4.0)
    m.add_nodal_load("WIND", "C", FY=5.0)
    for k in (1, 2, 3):
        m.add_nodal_load("WIND", f"Q{k}", FY=3.0, FZ=-10.0, MX=1.0)
        m.add_distributed_load("SNOW", f"TAPER{k}", "Gravity", 5.0)
        m.add_frame_temperature("TEMP", f"TAPER{k}", 20.0, gradient_2=10.0)
    return m


def p_delta() -> Model:
    """Tapered cantilevers without shear deformation and a portal with tapered columns and rafters in P-Delta cases."""
    m = Model("taper p-delta", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5, fy=355e3, fu=490e3, alpha=1.2e-5))
    for n, h in (("I600", 0.6), ("I300", 0.3)):
        m.add_section(Section.i_shape(n, "S355", h, 0.2, 0.012, 0.008))
    # without shear deformation; T1, T2, T3: EI33 and EI22 linear, parabolic, cubic
    m.add_section(Section("BIG", "S355", A=0.02, I2=4e-4, I3=9e-4, J=1e-5))
    m.add_section(Section("SMALL", "S355", A=0.02, I2=1e-4, I3=1e-4, J=1e-5))
    for n, k in (("T1", 1), ("T2", 2), ("T3", 3)):
        m.add_nonprismatic(n, [Segment("BIG", "SMALL", ei33=k, ei22=k)])
    m.add_nonprismatic("COLUMN", [Segment("I300", "I600", ei33=2)])
    m.add_nonprismatic("RAFTER", [Segment("I600", "I300", 2.5, False, ei33=2), Segment("I300", "I300")])
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("PD2", self_weight=1.0, analysis="nonlinear_static", geometry="p_delta")
    for k, n in enumerate(("T1", "T2", "T3")):          # cantilevers, one frame each, vertical
        m.add_node(f"{n}A", 30 + 3 * k, 0, 0, FIXED)
        m.add_node(f"{n}B", 30 + 3 * k, 0, 6)
        m.add_frame(n, f"{n}A", f"{n}B", n)
        m.add_nodal_load("PD", f"{n}B", FX=10, FY=4, FZ=-1000)
    for n, x, z in (("A", 0, 0), ("B", 0, 5), ("C", 8, 6), ("D", 16, 5), ("E", 16, 0)):
        m.add_node(n, x, 0, z, PINNED if z == 0 else (False, True) + (False,) * 4)
    m.nodes["A"].restraint = m.nodes["E"].restraint = (True, True, True, False, False, True)
    for n, i, j, s in (("C1", "A", "B", "COLUMN"), ("C2", "E", "D", "COLUMN"), ("R1", "B", "C", "RAFTER"), ("R2", "D", "C", "RAFTER")):
        m.add_frame(n, i, j, s)
    for c in ("PD", "PD2"):
        for r in ("R1", "R2"):
            m.add_distributed_load(c, r, "Gravity", 12.0)
        m.add_nodal_load(c, "B", FX=20.0, FZ=-200.0)
        m.add_nodal_load(c, "D", FZ=-200.0)
    return m


MODELS = {"frame": frame, "p-delta": p_delta}
