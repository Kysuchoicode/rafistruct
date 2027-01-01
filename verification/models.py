"""Models used for comparison with OpenSees. Units kN, m."""
import math

import numpy as np

from rafistruct import FIXED, FREE, PINNED, Material, Model, Section


def m1_continuous_beam():
    """Three-span RC continuous beam with shear deformation, partial distributed load and point loads."""
    m = Model("M1 continuous beam")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("B30x60", "C30", 0.6, 0.3))
    xs = [0, 6, 13, 18]
    for k, x in enumerate(xs):
        r = PINNED if k == 0 else (False, True, True, True, False, False)
        m.add_node(f"A{k}", x, 0, 0, restraint=r)
    for k in range(3):
        m.add_frame(f"B{k+1}", f"A{k}", f"A{k+1}", "B30x60")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for k in range(3):
        m.add_distributed_load("DEAD", f"B{k+1}", "Gravity", 15.0)
    m.add_distributed_load("LIVE", "B2", "Gravity", 20.0, 0.25, 0.75)
    m.add_point_load("LIVE", "B1", "Gravity", 50.0, 0.37)
    m.add_point_load("LIVE", "B3", "2", -30.0, 2.3, relative=False)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


def m2_plane_frame_releases():
    """Pitched-roof plane steel frame, pinned bases, ties with pinned ends (M3 released)."""
    m = Model("M2 plane frame")
    m.add_material(Material("S355", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("I400", "S355", 0.4, 0.2, 0.013, 0.008))
    m.add_section(Section.i_shape("I300", "S355", 0.3, 0.15, 0.0107, 0.0071))
    plane = (False, True, False, True, False, True)
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 0, 0, 6, restraint=plane)
    m.add_node("C", 9, 0, 7.5, restraint=plane)
    m.add_node("D", 18, 0, 6, restraint=plane)
    m.add_node("E", 18, 0, 0, restraint=PINNED)
    m.add_node("F", 9, 0, 3, restraint=plane)
    m.add_frame("C1", "A", "B", "I400")
    m.add_frame("R1", "B", "C", "I300")
    m.add_frame("R2", "C", "D", "I300")
    m.add_frame("C2", "E", "D", "I400")
    rel = (False, False, False, False, False, True)
    m.add_frame("T1", "B", "F", "I300", release_i=rel)
    m.add_frame("T2", "F", "D", "I300", release_j=rel)
    m.add_frame("H1", "C", "F", "I300", release_i=rel, release_j=rel)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("WIND")
    for f in ("R1", "R2"):
        m.add_distributed_load("DEAD", f, "Gravity", 4.5)
    m.add_distributed_load("WIND", "C1", "X", 3.2)
    m.add_distributed_load("WIND", "R1", "2", 1.8)
    m.add_distributed_load("WIND", "C2", "X", 2.0, 0.0, 0.5)
    m.add_point_load("WIND", "R2", "X", 8.0, 0.41)
    m.add_combination("CO1", {"DEAD": 1.35, "WIND": 1.5})
    m.add_combination("CO2", {"DEAD": 1.0, "WIND": -1.5})
    m.add_combination("ENV", {"CO1": 1.0, "CO2": 1.0}, kind="envelope")
    return m


def m3_building_frame_3d():
    """Three-storey 3D RC building frame, 3x2 bays, columns rotated 90 degrees, brace, foundation springs."""
    m = Model("M3 3D building frame")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("C40x60", "C30", 0.6, 0.4))
    m.add_section(Section.rectangle("B30x60", "C30", 0.6, 0.3))
    m.add_section(Section.circle("BR30", "C30", 0.3))
    xs, ys, zs = [0, 6, 13, 19], [0, 5.5, 10], [0, 4.2, 7.6, 11.0]
    for k, z in enumerate(zs):
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if k == 0:
                    r = FIXED if i < 3 else (True, True, False, False, False, True)
                    s = (0, 0, 0, 0, 0, 0) if i < 3 else (0, 0, 2.0e5, 8.0e4, 8.0e4, 0)
                    m.add_node(f"N{i}{j}{k}", x, y, z, restraint=r, spring=s)
                else:
                    m.add_node(f"N{i}{j}{k}", x, y, z)
    for k in range(1, len(zs)):
        for i in range(len(xs)):
            for j in range(len(ys)):
                m.add_frame(f"C{i}{j}{k}", f"N{i}{j}{k-1}", f"N{i}{j}{k}", "C40x60",
                            angle=90.0 if j == 1 else 0.0)
                if i < len(xs) - 1:
                    m.add_frame(f"BX{i}{j}{k}", f"N{i}{j}{k}", f"N{i+1}{j}{k}", "B30x60")
                if j < len(ys) - 1:
                    m.add_frame(f"BY{i}{j}{k}", f"N{i}{j}{k}", f"N{i}{j+1}{k}", "B30x60")
        m.add_frame(f"BR{k}", f"N00{k-1}", f"N11{k}", "BR30")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_load_case("WX")
    m.add_load_case("WY")
    for name in m.frames:
        if name.startswith(("BX", "BY")):
            m.add_distributed_load("DEAD", name, "Gravity", 12.0)
            m.add_distributed_load("LIVE", name, "Gravity", 7.0, 0.0, 0.6)
    m.add_point_load("LIVE", "BX112", "Gravity", 60.0, 0.45)
    m.add_point_load("LIVE", "BY211", "3", 10.0, 0.33)
    m.add_point_load("LIVE", "BX003", "1", 5.0, 0.52, moment=True)
    for k in range(1, len(zs)):
        for j in range(len(ys)):
            m.add_nodal_load("WX", f"N0{j}{k}", FX=6.0 * k)
        for i in range(len(xs)):
            m.add_nodal_load("WY", f"N{i}0{k}", FY=5.0 * k, MZ=2.0)
    m.add_distributed_load("WY", "C001", "Y", 3.0)
    m.add_combination("ULS1", {"DEAD": 1.35, "LIVE": 1.5})
    m.add_combination("ULS2", {"DEAD": 1.2, "LIVE": 1.05, "WX": 1.5})
    m.add_combination("ULS3", {"DEAD": 1.2, "LIVE": 1.05, "WY": -1.5})
    return m


MODELS = {"M1": m1_continuous_beam, "M2": m2_plane_frame_releases, "M3": m3_building_frame_3d}


def s1_simple_slab(n1=12, n2=10, hard=False, shell_type="thin"):
    """RC slab 6x5 m, 20 cm thick, simply supported on 4 edges, n1 x n2 mesh, uniform load + self weight.

    hard=False: edges held vertically only ("soft" support, the edge can twist).
    hard=True: the rotation about the edge normal is held as well ("hard" support), the case
    solved exactly by the Navier series.
    """
    m = Model(f"S1 slab simply supported on 4 edges ({'hard' if hard else 'soft'}), mesh {n1}x{n2}")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_shell_section("SLAB20", "C30", 0.2, shell_type)
    a, b = 6.0, 5.0
    m.mesh_quad("S", [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)], n1, n2, "SLAB20")
    for nd in m.nodes.values():
        edge = min(abs(nd.x), abs(nd.x - a), abs(nd.y), abs(nd.y - b)) < 1e-9
        ex = hard and min(abs(nd.x), abs(nd.x - a)) < 1e-9   # edges along Y: hold RX
        ey = hard and min(abs(nd.y), abs(nd.y - b)) < 1e-9   # edges along X: hold RY
        nd.restraint = (False, False, edge, ex, ey, False)
    for xy, ux, uy in (((0, 0), True, True), ((a, 0), False, True), ((0, b), True, False)):
        nd = m.nodes[m.find_node(xy[0], xy[1], 0)]
        nd.restraint = (ux, uy, True) + tuple(nd.restraint[3:])   # in-plane hold, keep rotations
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 5.0)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


def s2_cantilever_wall(shell_type="thin"):
    """RC wall 4 x 9 m, 25 cm thick, fixed base, out-of-plane wind pressure and in-plane top load."""
    m = Model("S2 cantilever wall")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_shell_section("WALL25", "C30", 0.25, shell_type)
    g = m.mesh_quad("W", [(0, 0, 0), (4, 0, 0), (4, 0, 9), (0, 0, 9)], 8, 18, "WALL25")
    for name in g[0]:
        m.nodes[name].restraint = FIXED
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("WIND")
    for s in m.shells:
        m.add_shell_load("WIND", s, "Y", 1.5)
    for k, name in enumerate(g[-1]):
        w = 0.5 if k in (0, len(g[-1]) - 1) else 1.0
        m.add_nodal_load("WIND", name, FX=80.0 * w / 8)
    m.add_combination("CO", {"DEAD": 1.0, "WIND": 1.5})
    return m


def s3_frame_slab_wall(n=4, shell_type="thin"):
    """One-storey RC frame, 2x2 bays, with slab (n x n mesh per bay) and one wall, gravity and lateral loads."""
    m = Model(f"S3 frame + slab + wall, mesh {n}x{n}")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("C40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("B30x50", "C30", 0.5, 0.3))
    m.add_shell_section("SLAB15", "C30", 0.15, shell_type)
    m.add_shell_section("WALL20", "C30", 0.2, shell_type)
    xs, ys, H = [0.0, 6.0, 12.0], [0.0, 5.0, 10.0], 3.6
    for i in range(2):
        for j in range(2):
            m.mesh_quad(f"S{i}{j}", [(xs[i], ys[j], H), (xs[i + 1], ys[j], H),
                                     (xs[i + 1], ys[j + 1], H), (xs[i], ys[j + 1], H)], n, n, "SLAB15")
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if i == 2 and j in (0, 1):
                continue  # wall ends: the wall acts as the column; avoids a column attached to the wall edge at its ends only
            m.add_node(f"F{i}{j}", x, y, 0, restraint=FIXED)
            m.add_frame(f"C{i}{j}", f"F{i}{j}", m.find_node(x, y, H), "C40")
    # wall along Y at x = 12, from y = 0 to 5
    g = m.mesh_quad("W", [(12, 0, 0), (12, 5, 0), (12, 5, H), (12, 0, H)], n, max(3, n * 3 // 4), "WALL20")
    for name in g[0]:
        m.nodes[name].restraint = FIXED
    # edge beams following the shell mesh
    k = 0
    for y in ys:
        for i in range(2):
            for s in range(n):
                x0 = xs[i] + (xs[i + 1] - xs[i]) * s / n
                x1 = xs[i] + (xs[i + 1] - xs[i]) * (s + 1) / n
                m.add_frame(f"BX{k}", m.find_node(x0, y, H), m.find_node(x1, y, H), "B30x50")
                k += 1
    for x in xs:
        for j in range(2):
            for s in range(n):
                y0 = ys[j] + (ys[j + 1] - ys[j]) * s / n
                y1 = ys[j] + (ys[j + 1] - ys[j]) * (s + 1) / n
                m.add_frame(f"BY{k}", m.find_node(x, y0, H), m.find_node(x, y1, H), "B30x50")
                k += 1
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_load_case("WX")
    for s in m.shells:
        if s.startswith("S"):
            m.add_shell_load("DEAD", s, "Gravity", 1.5)
            m.add_shell_load("LIVE", s, "Gravity", 3.0 if s.startswith("S00") else 2.0)
    for name, nd in m.nodes.items():
        if abs(nd.z - H) < 1e-9 and abs(nd.x) < 1e-9:
            m.add_nodal_load("WX", name, FX=5.0)
    m.add_combination("ULS1", {"DEAD": 1.35, "LIVE": 1.5})
    m.add_combination("ULS2", {"DEAD": 1.0, "LIVE": 0.5, "WX": 1.5})
    return m


# Every shell model with Thin ("_THIN") and Thick ("_THICK") sections.
# S1F, S1HF, S3FF: finer meshes; S1H, S1HF: hard simple supports (roadmap 2.A).
_SHELL_VARIANTS = {"S1": lambda t: s1_simple_slab(shell_type=t),
                   "S2": lambda t: s2_cantilever_wall(t),
                   "S3": lambda t: s3_frame_slab_wall(4, t),
                   "S3F": lambda t: s3_frame_slab_wall(8, t),
                   "S1F": lambda t: s1_simple_slab(48, 40, shell_type=t),
                   "S1H": lambda t: s1_simple_slab(12, 10, True, t),
                   "S1HF": lambda t: s1_simple_slab(48, 40, True, t),
                   "S3FF": lambda t: s3_frame_slab_wall(16, t)}
for _name, _make in _SHELL_VARIANTS.items():
    for _t in ("thin", "thick"):
        MODELS[f"{_name}_{_t.upper()}"] = (lambda mk, tt: (lambda: mk(tt)))(_make, _t)


# ---------------------------------------------------------------------------
# Springs (roadmap step 7)
# ---------------------------------------------------------------------------
def sp1_beam_on_springs():
    """Foundation beam 12 m in 24 frames on a line spring (local 2 and global Y), coupled joint
    spring at one end, gravity point loads, distributed load and a lateral load."""
    import numpy as np
    m = Model("SP1 foundation beam on line springs")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("FB", "C30", 0.8, 0.5))
    n, L = 24, 12.0
    for i in range(n + 1):
        m.add_node(f"N{i}", L * i / n, 0.0, 0.0)
    for i in range(n):
        m.add_frame(f"F{i}", f"N{i}", f"N{i + 1}", "FB", angle=15.0 if i % 2 else 0.0)
        m.add_line_spring(f"F{i}", "Z", 8000.0)
        m.add_line_spring(f"F{i}", "Y", 3000.0)
        m.add_line_spring(f"F{i}", "1", 1000.0)
    K = np.diag([0.0, 0.0, 0.0, 5e4, 0.0, 0.0])
    K[1, 5] = K[5, 1] = 1.0e3
    K[5, 5] = 2.0e4
    K[1, 1] = 4.0e3
    m.set_coupled_spring("N0", K)
    m.nodes[f"N{n}"].restraint = (False, False, False, True, False, False)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_nodal_load("LIVE", "N6", FZ=-300.0)
    m.add_nodal_load("LIVE", "N18", FZ=-450.0, FY=40.0)
    m.add_distributed_load("LIVE", "F10", "Gravity", 60.0)
    m.add_point_load("LIVE", "F13", "2", -80.0, 0.3)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


def sp2_raft_on_area_springs(shell_type="thin"):
    """Raft 8 x 6 m, 50 cm thick, 16 x 12 mesh on area springs (normal, X, Y), four column loads."""
    m = Model("SP2 raft on area springs")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_shell_section("RAFT50", "C30", 0.5, shell_type)
    m.mesh_quad("R", [(0, 0, 0), (8, 0, 0), (8, 6, 0), (0, 6, 0)], 16, 12, "RAFT50")
    for s in m.shells:
        m.add_area_spring(s, "3", 20000.0)
        m.add_area_spring(s, "X", 2000.0)
        m.add_area_spring(s, "Y", 2000.0)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    for (x, y), P in (((2, 1.5), 900.0), ((6, 1.5), 1100.0), ((2, 4.5), 800.0), ((6, 4.5), 1000.0)):
        m.add_nodal_load("LIVE", m.find_node(x, y, 0), FZ=-P, FX=0.05 * P)
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 4.0)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


def sp3_trapezoid_slab_springs():
    """Irregular (trapezoidal) slab 6x6 mesh on area springs plus an edge beam on a line spring:
    checks the tributary area of non-rectangular elements."""
    m = Model("SP3 trapezoidal slab on springs")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("EB", "C30", 0.6, 0.3))
    m.add_shell_section("SL25", "C30", 0.25)
    g = m.mesh_quad("T", [(0, 0, 0), (7, 0, 0), (5.5, 5, 0), (1, 4, 0)], 6, 6, "SL25")
    for s in m.shells:
        m.add_area_spring(s, "3", 15000.0)
    for i in range(6):
        m.add_frame(f"E{i}", g[0][i], g[0][i + 1], "EB")
        m.add_line_spring(f"E{i}", "Z", 5000.0)
    for name in m.nodes:
        m.nodes[name].restraint = (True, True, False, False, False, True)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_nodal_load("LIVE", g[3][3], FZ=-500.0)
    for s in m.shells:
        m.add_shell_load("LIVE", s, "Gravity", 5.0)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


MODELS["SP1"] = sp1_beam_on_springs
MODELS["SP2_THIN"] = lambda: sp2_raft_on_area_springs("thin")
MODELS["SP2_THICK"] = lambda: sp2_raft_on_area_springs("thick")
MODELS["SP3"] = sp3_trapezoid_slab_springs


def sp4_settlement_modifiers():
    """Two-bay, two-storey plane frame with cracked-section property modifiers (beams I3 x0.35,
    columns I3 x0.7, one weight modifier) and a settlement / rotation of two supports."""
    m = Model("SP4 support settlement and property modifiers")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("C40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("B30x60", "C30", 0.6, 0.3))
    xs, zs = [0.0, 6.0, 13.0], [0.0, 3.6, 6.8]
    for i, x in enumerate(xs):
        for k, z in enumerate(zs):
            m.add_node(f"N{i}{k}", x, 0.0, z, restraint=FIXED if k == 0 else (False, True, False, True, False, True))
    for i in range(len(xs)):
        for k in range(1, len(zs)):
            m.add_frame(f"C{i}{k}", f"N{i}{k - 1}", f"N{i}{k}", "C40",
                        modifiers=(1, 1, 1, 1, 0.7, 0.7, 1, 1))
    for i in range(len(xs) - 1):
        for k in range(1, len(zs)):
            m.add_frame(f"B{i}{k}", f"N{i}{k}", f"N{i + 1}{k}", "B30x60",
                        modifiers=(1, 1, 1, 0.1, 0.35, 0.35, 1, 1.2 if k == 2 else 1))
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("SET")
    m.add_ground_displacement("SET", "N10", UZ=-0.015)
    m.add_ground_displacement("SET", "N20", UX=0.004, RY=0.0015)
    for name in m.frames:
        if name.startswith("B"):
            m.add_distributed_load("DEAD", name, "Gravity", 15.0)
    m.add_combination("C1", {"DEAD": 1.0, "SET": 1.0})
    return m


MODELS["SP4"] = sp4_settlement_modifiers


# ---------------------------------------------------------------------------
# Linear links (roadmap step 8.4)
# Default link local axes (1 = +Z, 2 = +X for one-joint and
# zero-length links), the one-joint link joint is the j end, LinkDeformation signs.
# ---------------------------------------------------------------------------
def lk1_isolated_frame():
    """Two-storey 3D frame 2 x 1 bays on one-joint base isolators (all 6 DOFs, one rotated 30
    degrees), a zero-length semi-rigid beam-column connection (R3) and an axial link brace."""
    m = Model("LK1 frame on base isolator links")
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(Section.rectangle("C40", "C30", 0.4, 0.4))
    m.add_section(Section.rectangle("B30x50", "C30", 0.5, 0.3))
    m.add_link_property("ISO", (True,) * 6, (8.0e5, 2.5e3, 3.0e3, 1.0e4, 2.0e4, 3.0e4))
    m.add_link_property("ROT", (True, True, True, True, True, True),
                        (1e9, 1e9, 1e9, 1e8, 1e8, 1.5e4))
    m.add_link_property("BRACE", (True, False, False, False, False, False), (6.0e4, 0, 0, 0, 0, 0))
    xs, ys, zs = [0.0, 5.0, 11.0], [0.0, 4.5], [0.0, 3.5, 6.8]
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            for k, z in enumerate(zs):
                m.add_node(f"N{i}{j}{k}", x, y, z)
            m.add_link(f"ISO{i}{j}", f"N{i}{j}0", None, "ISO", angle=30.0 if (i, j) == (1, 0) else 0.0)
    for i in range(3):
        for j in range(2):
            for k in range(1, 3):
                m.add_frame(f"C{i}{j}{k}", f"N{i}{j}{k - 1}", f"N{i}{j}{k}", "C40")
    # semi-rigid end of beam B0 at storey 1: node S (beam side) linked to the column node
    m.add_node("S", 0.0, 0.0, 3.5)
    m.add_link("SR", "N001", "S", "ROT")
    for j in range(2):
        for k in range(1, 3):
            ni = "S" if (j, k) == (0, 1) else f"N0{j}{k}"
            m.add_frame(f"BX0{j}{k}", ni, f"N1{j}{k}", "B30x50")
            m.add_frame(f"BX1{j}{k}", f"N1{j}{k}", f"N2{j}{k}", "B30x50")
    for i in range(3):
        for k in range(1, 3):
            m.add_frame(f"BY{i}{k}", f"N{i}0{k}", f"N{i}1{k}", "B30x50")
    m.add_link("BR", "N100", "N201", "BRACE")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("EQX")
    for name in m.frames:
        if name.startswith("B"):
            m.add_distributed_load("DEAD", name, "Gravity", 12.0)
    for k, F in ((1, 60.0), (2, 90.0)):
        m.add_nodal_load("EQX", f"N00{k}", FX=F / 2, FY=0.1 * F)
        m.add_nodal_load("EQX", f"N21{k}", FX=F / 2)
    m.add_combination("C1", {"DEAD": 1.0, "EQX": 1.0})
    return m


def lk2_inclined_links():
    """Inclined two-joint links with shear springs at dj2 / dj3, angle 25 degrees, carrying a
    cantilever beam: checks the internal deformation definitions."""
    m = Model("LK2 inclined links with shear spring distances")
    m.add_material(Material("S355", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("I300", "S355", 0.3, 0.15, 0.0107, 0.0071))
    m.add_link_property("SH", (True,) * 6, (2.0e5, 4.0e3, 6.0e3, 3.0e3, 5.0e3, 7.0e3),
                        dj2=0.4, dj3=0.9)
    m.add_node("G1", 0.0, 0.0, 0.0, restraint=FIXED)
    m.add_node("G2", 0.0, 2.0, 0.0, restraint=FIXED)
    m.add_node("A", 1.2, 0.5, 1.6)
    m.add_node("B", 1.0, 2.4, 1.5)
    m.add_node("C", 5.0, 1.5, 1.8)
    m.add_link("K1", "G1", "A", "SH", angle=25.0)
    m.add_link("K2", "G2", "B", "SH")
    m.add_frame("F1", "A", "B", "I300")
    m.add_frame("F2", "A", "C", "I300")
    m.add_frame("F3", "B", "C", "I300", angle=90.0)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_nodal_load("LIVE", "C", FZ=-20.0, FY=3.0, MX=1.5)
    m.add_point_load("LIVE", "F2", "Gravity", 8.0, 0.4)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    return m


MODELS["LK1"] = lk1_isolated_frame
MODELS["LK2"] = lk2_inclined_links


# ---------------------------------------------------------------------------
# Nonlinear static cases with gap / hook links (roadmap step 9.1). RafiStruct results are checked against
# closed forms in tests/test_nonlinear_static.py; this model checks the same laws in a frame.
# ---------------------------------------------------------------------------
def nl1_frame_on_gaps_with_hook_brace():
    """Plane portal frame 6 m x 4 m standing on one-joint gap supports (compression only, axis 1
    = +Z) with a horizontal linear spring at each base, and a tension-only hook brace with slack
    across the bay. DEAD (nonlinear) closes both gaps; LAT starts from DEAD and lifts the windward
    column base (gap opens) and tightens the hook. A linear case and a combination are kept."""
    m = Model("NL1 portal frame on gap supports with hook brace")
    m.add_material(Material("S355", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("HEB300", "S355", 0.3, 0.3, 0.019, 0.011))
    m.add_section(Section.i_shape("IPE400", "S355", 0.4, 0.18, 0.0135, 0.0086))
    plane = (False, True, False, True, False, True)
    for name, x, z in (("A", 0.0, 0.0), ("B", 6.0, 0.0), ("C", 0.0, 4.0), ("D", 6.0, 4.0)):
        m.add_node(name, x, 0.0, z, restraint=plane)
    m.add_frame("COL1", "A", "C", "HEB300")
    m.add_frame("COL2", "B", "D", "HEB300")
    m.add_frame("BEAM", "C", "D", "IPE400")
    # base: gap in U1 (vertical), linear springs in U2 (= global X) and R3 about local 3 (= Y)
    m.add_link_property("BASE", (True, True, False, False, False, True),
                        (5.0e5, 2.0e5, 0, 0, 0, 1.0e5), kind="gap",
                        nonlinear=(True, False, False, False, False, False),
                        k=(5.0e5, 0, 0, 0, 0, 0), dis=(0.0, 0, 0, 0, 0, 0))
    m.add_link("SA", "A", None, "BASE")
    m.add_link("SB", "B", None, "BASE")
    # hook brace from base B to top C, slack 1 mm
    m.add_link_property("BRACE", (True, False, False, False, False, False),
                        (3.0e4, 0, 0, 0, 0, 0), kind="hook",
                        nonlinear=(True, False, False, False, False, False),
                        k=(3.0e4, 0, 0, 0, 0, 0), dis=(0.001, 0, 0, 0, 0, 0))
    m.add_link("BR", "B", "C", "BRACE")
    m.add_load_case("DEAD", self_weight=1.0, analysis="nonlinear_static")
    m.add_distributed_load("DEAD", "BEAM", "Gravity", 10.0)
    m.add_load_case("LAT", analysis="nonlinear_static", initial_case="DEAD")
    m.add_nodal_load("LAT", "C", FX=-90.0)
    m.add_load_case("LIN")
    m.add_nodal_load("LIN", "D", FX=10.0)
    m.add_combination("C1", {"LAT": 1.0, "LIN": 1.0})
    return m


MODELS["NL1"] = nl1_frame_on_gaps_with_hook_brace


def nl2_frame_on_multilinear_springs():
    """Plane portal frame 6 m x 4 m on one-joint multilinear elastic base links (roadmap step
    9.2): vertical soil spring (U1 = +Z) and rotational spring about global Y (R3, axis 3 = +Y),
    both softening, plus a linear horizontal spring (U2 = +X). Deformations stay inside the
    defined curves."""
    m = Model("NL2 portal frame on multilinear elastic base springs")
    m.add_material(Material("S355", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("HEB300", "S355", 0.3, 0.3, 0.019, 0.011))
    m.add_section(Section.i_shape("IPE400", "S355", 0.4, 0.18, 0.0135, 0.0086))
    plane = (False, True, False, True, False, True)
    for name, x, z in (("A", 0.0, 0.0), ("B", 6.0, 0.0), ("C", 0.0, 4.0), ("D", 6.0, 4.0)):
        m.add_node(name, x, 0.0, z, restraint=plane)
    m.add_frame("COL1", "A", "C", "HEB300")
    m.add_frame("COL2", "B", "D", "HEB300")
    m.add_frame("BEAM", "C", "D", "IPE400")
    vert = ((-0.05, -900.0), (-0.02, -600.0), (-0.005, -250.0), (0.0, 0.0), (0.002, 40.0),
            (0.02, 80.0))
    rot = ((-0.02, -260.0), (-0.004, -160.0), (0.0, 0.0), (0.004, 160.0), (0.02, 260.0))
    m.add_link_property("BASE", (True, True, False, False, False, True),
                        (5.0e4, 2.0e5, 0, 0, 0, 4.0e4), kind="multilinear_elastic",
                        nonlinear=(True, False, False, False, False, True),
                        curves=(vert, (), (), (), (), rot))
    m.add_link("SA", "A", None, "BASE")
    m.add_link("SB", "B", None, "BASE")
    m.add_load_case("DEAD", self_weight=1.0, analysis="nonlinear_static")
    m.add_distributed_load("DEAD", "BEAM", "Gravity", 90.0)
    m.add_load_case("LAT", analysis="nonlinear_static", initial_case="DEAD", n_steps=20)
    m.add_nodal_load("LAT", "C", FX=180.0)
    m.add_load_case("LIN")
    m.add_nodal_load("LIN", "D", FX=10.0)
    m.add_combination("C1", {"LAT": 1.0, "LIN": 1.0})
    return m


MODELS["NL2"] = nl2_frame_on_multilinear_springs


# ---------------------------------------------------------------------------
# Frame tension / compression limits (roadmap step 9.2b), nonlinear static cases.
# The axial force is capped at the limit (1e-6 EA/L left) and the
# law is nonlinear elastic (unloading follows the same curve).
# ---------------------------------------------------------------------------
def tc1_braced_frame_tension_only():
    """Plane two-storey frame 6 m x 2 x 3.5 m with X-bracing in both storeys: tension-only
    diagonals (compression limit 0) and, in storey 2, diagonals with both limits (compression
    40 kN, tension 60 kN). DEAD (nonlinear, beam loads only, no self weight so the braces carry
    no load along their axis), LAT from DEAD (lateral loads), BACK from LAT (lateral loads
    reversed, back to the DEAD loads), a linear case LIN (limits ignored) and a combination."""
    m = Model("TC1 braced frame with tension-only diagonals")
    m.add_material(Material("S355", 2.1e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("HEB200", "S355", 0.2, 0.2, 0.015, 0.009))
    m.add_section(Section.i_shape("IPE300", "S355", 0.3, 0.15, 0.0107, 0.0071))
    m.add_section(Section.rectangle("ROD", "S355", 0.03, 0.03))
    plane = (False, True, False, True, False, True)
    for name, x, z in (("A", 0, 0), ("B", 6, 0), ("C", 0, 3.5), ("D", 6, 3.5), ("E", 0, 7),
                       ("F", 6, 7)):
        m.add_node(name, x, 0.0, z, restraint=PINNED if z == 0 else plane)
    for name, i, j, s in (("COL1", "A", "C", "HEB200"), ("COL2", "B", "D", "HEB200"),
                          ("COL3", "C", "E", "HEB200"), ("COL4", "D", "F", "HEB200"),
                          ("BM1", "C", "D", "IPE300"), ("BM2", "E", "F", "IPE300")):
        m.add_frame(name, i, j, s)
    pin = (False, False, False, False, True, True)
    for name, i, j in (("BR1", "A", "D"), ("BR2", "B", "C"), ("BR3", "C", "F"), ("BR4", "D", "E")):
        m.add_frame(name, i, j, "ROD", release_i=pin, release_j=pin)
    m.set_frame_tc_limits("BR1", compression=0.0)
    m.set_frame_tc_limits("BR2", compression=0.0)
    m.set_frame_tc_limits("BR3", compression=40.0, tension=60.0)
    m.set_frame_tc_limits("BR4", compression=40.0, tension=60.0)
    m.add_load_case("DEAD", analysis="nonlinear_static")
    m.add_distributed_load("DEAD", "BM1", "Gravity", 20.0)
    m.add_distributed_load("DEAD", "BM2", "Gravity", 15.0)
    m.add_load_case("LAT", analysis="nonlinear_static", initial_case="DEAD", n_steps=20)
    m.add_nodal_load("LAT", "C", FX=50.0)
    m.add_nodal_load("LAT", "E", FX=70.0)
    m.add_load_case("BACK", analysis="nonlinear_static", initial_case="LAT", n_steps=20)
    m.add_nodal_load("BACK", "C", FX=-50.0)
    m.add_nodal_load("BACK", "E", FX=-70.0)
    m.add_load_case("LIN")
    m.add_nodal_load("LIN", "E", FX=10.0)
    m.add_combination("C1", {"LAT": 1.0, "LIN": 1.0})
    return m


MODELS["TC1"] = tc1_braced_frame_tension_only


# ---------------------------------------------------------------------------
# P-Delta (roadmap step 9.3a): consistent geometric stiffness, nonlinear static cases.
# Members with shear
# deformation (As > 0), members with axial loads along their length (self weight of columns,
# RafiStruct uses the mean axial force), released ends (leaning column).
# ---------------------------------------------------------------------------
def pd1_columns_and_sway_frame():
    """Plane models side by side (all in the X-Z plane):
    - cantilevers 3 m, EI = 2000, axial P = 0.5 Pcr and lateral 1 kN at the top, meshed in 1, 2
      and 8 elements without shear deformation (As = 0), and one element with shear
      deformation (shear area 1e-4);
    - a sway portal frame 6 m x 4 m (self weight on, so the columns carry axial load along
      their length) with a leaning column (pinned both ends) next to it, joined by a link beam
      pinned at both ends, gravity on the beam and lateral load at the top.
    Case PD (P-Delta, nonlinear) and PD2 starting from PD with more lateral load; LIN linear."""
    m = Model("PD1 P-Delta columns and sway frame")
    m.add_material(Material("S355", 2.0e8, 0.3, weight=78.5))
    m.add_material(Material("NOWT", 2.0e8, 0.3, weight=0.0))     # cantilevers: no self weight
    m.add_section(Section("COL", "NOWT", A=0.01, I2=1.0e-5, I3=1.0e-5, J=1.0e-5))
    # same column with a small shear area: shear deformation about 9 % of the bending deflection
    m.add_section(Section("SHR", "NOWT", A=0.01, I2=1.0e-5, I3=1.0e-5, J=1.0e-5, As2=1.0e-4,
                          As3=1.0e-4))
    m.add_section(Section.i_shape("HEB240", "S355", 0.24, 0.24, 0.017, 0.010))
    m.add_section(Section.i_shape("IPE360", "S355", 0.36, 0.17, 0.0127, 0.008))
    plane = (False, True, False, True, False, True)
    P = 0.5 * math.pi ** 2 * 2.0e8 * 1.0e-5 / (4 * 3.0 ** 2)
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("PD2", analysis="nonlinear_static", geometry="p_delta", initial_case="PD")
    m.add_load_case("LIN")
    for j, (n, sec) in enumerate(((1, "COL"), (2, "COL"), (8, "COL"), (1, "SHR"))):
        x = 4.0 * j
        names = [f"K{j}_{i}" for i in range(n + 1)]
        for i, nm in enumerate(names):
            m.add_node(nm, x, 0.0, 3.0 * i / n, restraint=FIXED if i == 0 else plane)
        for i in range(n):
            m.add_frame(f"C{j}_{i}", names[i], names[i + 1], sec)
        Pj = P
        m.add_nodal_load("PD", names[-1], FX=1.0, FZ=-Pj)
        m.add_nodal_load("PD2", names[-1], FX=0.5)
        m.add_nodal_load("LIN", names[-1], FX=1.0)
    # sway frame with a leaning column
    for name, x, z in (("A", 20, 0), ("B", 26, 0), ("C", 20, 4), ("D", 26, 4)):
        m.add_node(name, x, 0.0, z, restraint=PINNED if z == 0 else plane)
    # leaning column: every member end at G and H is pinned, so the joint rotations G and RY at
    # H are restrained (no member gives them stiffness)
    m.add_node("G", 30, 0.0, 0, restraint=FIXED)
    m.add_node("H", 30, 0.0, 4, restraint=(False, True, False, True, True, True))
    pin = (False, False, False, False, True, True)
    tpin = (False, False, False, True, True, True)
    m.add_frame("COL1", "A", "C", "HEB240")
    m.add_frame("COL2", "B", "D", "HEB240")
    m.add_frame("BEAM", "C", "D", "IPE360")
    m.add_frame("LEAN", "G", "H", "HEB240", release_i=pin, release_j=tpin)
    m.add_frame("LINK", "D", "H", "IPE360", release_i=pin, release_j=tpin)
    m.load_cases["PD"].self_weight = 1.0
    m.add_distributed_load("PD", "BEAM", "Gravity", 60.0)
    m.add_nodal_load("PD", "H", FZ=-600.0)
    m.add_nodal_load("PD", "C", FX=15.0)
    m.add_nodal_load("PD2", "C", FX=10.0)
    m.add_nodal_load("LIN", "C", FX=15.0)
    m.add_combination("C1", {"PD2": 1.0, "LIN": 1.0})
    return m


MODELS["PD1"] = pd1_columns_and_sway_frame


def pd2_frame_on_two_joint_links():
    """P-Delta of two-joint links (roadmap step 15.2). Two columns of 4 m on linear bearings, joined by a beam:
    - bearing BA of zero length, linear in every direction;
    - bearing BB of 0.4 m, turned by 25 degrees, with shear springs away from its middle;
    - post BC of 2.5 m that stands on the beam, a gap in U1 that stays closed.
    Case PD (nonlinear, P-Delta), PD2 starting from PD, LIN linear."""
    m = Model("PD2 frame on two-joint links with P-Delta")
    m.add_material(Material("S355", 2.0e8, 0.3, weight=78.5))
    m.add_section(Section.i_shape("HEB240", "S355", 0.24, 0.24, 0.017, 0.010))
    for name, x, z, r in (("GA", 0, 0, FIXED), ("A", 0, 0, FREE), ("C", 0, 4, FREE), ("GB", 6, 0, FIXED), ("B", 6, 0.4, FREE),
                          ("D", 6, 4, FREE), ("M", 3, 4, FREE), ("T", 3, 6.5, FREE)):
        m.add_node(name, x, 0.0, z, restraint=r)
    for name, i, j in (("COL1", "A", "C"), ("COL2", "B", "D"), ("B1", "C", "M"), ("B2", "M", "D")):
        m.add_frame(name, i, j, "HEB240")
    m.add_link_property("P0", (True,) * 6, (4.0e5, 3.0e3, 4.0e3, 3.0e3, 8.0e3, 9.0e3))
    m.add_link_property("P1", (True,) * 6, (4.0e5, 5.0e3, 3.0e3, 3.0e3, 9.0e3, 7.0e3), dj2=0.1, dj3=0.3)
    m.add_link_property("P2", (True,) * 6, (2.0e5, 4.0e2, 6.0e2, 1.0e3, 2.0e3, 3.0e3), kind="gap",
                        nonlinear=(True,) + (False,) * 5, k=(3.0e5, 0, 0, 0, 0, 0))
    m.add_link("BA", "GA", "A", "P0")
    m.add_link("BB", "GB", "B", "P1", angle=25.0)
    m.add_link("BC", "M", "T", "P2")
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("PD2", analysis="nonlinear_static", geometry="p_delta", initial_case="PD")
    m.add_load_case("LIN")
    for n, P in (("C", 300.0), ("D", 500.0), ("T", 100.0)):
        m.add_nodal_load("PD", n, FX=1.0, FY=2.0, FZ=-P)
    m.add_nodal_load("PD2", "T", FX=2.0, FY=1.0, MZ=1.5)
    m.add_nodal_load("PD2", "C", FX=5.0, FY=4.0)
    m.add_nodal_load("LIN", "C", FX=5.0, FY=4.0)
    return m


MODELS["PD2"] = pd2_frame_on_two_joint_links


def ld1_large_displacements():
    """Plane models side by side (all in the X-Z plane) for large displacements (step 9.3b):
    - cantilever 3 m, EI = 2000, 4 elements, lateral tip load P L^2 / EI = 2 (case LD);
    - cantilever 3 m, 8 elements, end moment turning the tip by pi / 2 (case LD);
    - horizontal cantilever 3 m, 8 elements, uniform gravity load w L^3 / EI = 2 (case LD);
    - portal frame 6 m x 4 m with a beam pinned at one end, gravity on the beam and a large
      lateral load (case LD);
    - cantilever with an axial load in a P-Delta case PDC, continued with a lateral load in a
      large-displacement case LDC;
    LIN linear; combination C1 = LD + LIN."""
    m = Model("LD1 large displacements")
    m.add_material(Material("NOWT", 2.0e8, 0.3, weight=0.0))
    m.add_section(Section("COL", "NOWT", A=0.01, I2=1.0e-5, I3=1.0e-5, J=2.0e-5))
    m.add_section(Section("SHR", "NOWT", A=0.01, I2=1.0e-5, I3=1.0e-5, J=2.0e-5, As2=1.0e-3,
                          As3=1.0e-3))
    plane = (False, True, False, True, False, True)
    EI, L = 2000.0, 3.0
    m.add_load_case("LD", analysis="nonlinear_static", geometry="large", n_steps=10)
    m.add_load_case("PDC", analysis="nonlinear_static", geometry="p_delta")
    m.add_load_case("LDC", analysis="nonlinear_static", geometry="large", initial_case="PDC",
                    n_steps=10)
    m.add_load_case("LIN")

    def line(tag, n, x0, z0, dx, dz, sec="COL"):
        names = [f"{tag}_{i}" for i in range(n + 1)]
        for i, nm in enumerate(names):
            m.add_node(nm, x0 + dx * i / n, 0.0, z0 + dz * i / n,
                       restraint=FIXED if i == 0 else plane)
        for i in range(n):
            m.add_frame(f"{tag}{i}", names[i], names[i + 1], sec)
        return names

    t = line("T", 4, 0.0, 0.0, 0.0, L)
    m.add_nodal_load("LD", t[-1], FX=2.0 * EI / L ** 2)
    m.add_nodal_load("LIN", t[-1], FX=10.0)
    r = line("R", 8, 5.0, 0.0, 0.0, L, "SHR")
    m.add_nodal_load("LD", r[-1], MY=0.5 * math.pi * EI / L)
    h = line("H", 8, 10.0, 0.0, L, 0.0)
    for i in range(8):
        m.add_distributed_load("LD", f"H{i}", "Gravity", 2.0 * EI / L ** 3)
    # portal frame, beam pinned at its right end
    for name, x, z in (("A", 20.0, 0.0), ("B", 26.0, 0.0), ("C", 20.0, 4.0), ("D", 26.0, 4.0)):
        m.add_node(name, x, 0.0, z, restraint=FIXED if z == 0 else plane)
    m.add_frame("COL1", "A", "C", "COL")
    m.add_frame("COL2", "B", "D", "COL")
    m.add_frame("BEAM", "C", "D", "COL", release_j=(False, False, False, False, True, True))
    m.add_distributed_load("LD", "BEAM", "Gravity", 20.0)
    m.add_nodal_load("LD", "C", FX=150.0)
    m.add_nodal_load("LIN", "C", FX=10.0)
    # P-Delta case continued with large displacements
    c = line("K", 4, 30.0, 0.0, 0.0, L)
    m.add_nodal_load("PDC", c[-1], FZ=-0.5 * math.pi ** 2 * EI / (4 * L ** 2))
    m.add_nodal_load("LDC", c[-1], FX=100.0)
    m.add_combination("C1", {"LD": 1.0, "LIN": 1.0})
    return m


MODELS["LD1"] = ld1_large_displacements


def w1_beam_into_wall(size: float = 0.3, depth: float = 0.5, axis: float = 2.4, connect: bool = True,
                      top: float = 3.6):
    """Wall 4.8 m x ``top`` x 0.2 m, fixed at its foot, and a concrete beam 0.3 m x ``depth``, 6 m long, in
    the plane of the wall at height ``axis`` (step 1.7.3): 20 kN/m, far end fixed, joined to the wall over
    its depth. ``size``: side of the wall elements; a mesh line passes through the beam axis."""
    m = Model("W1 beam framing into a wall in its plane")
    m.add_material(Material("C", 3.25e7, 0.2, weight=0.0))
    m.add_section(Section.rectangle("B", "C", depth, 0.3))
    m.add_shell_section("W", "C", 0.2)
    levels = sorted({0.0, axis, top})
    for k, (z0, z1) in enumerate(zip(levels, levels[1:])):
        m.mesh_quad(f"W{k + 1}", [(0.0, 0.0, z0), (4.8, 0.0, z0), (4.8, 0.0, z1), (0.0, 0.0, z1)],
                    round(4.8 / size), max(1, round((z1 - z0) / size)), "W")
    for n in m.nodes.values():
        if n.z < 1e-9:
            n.restraint = FIXED
    m.add_node("END", 10.8, 0.0, axis, restraint=FIXED)
    m.add_frame("BEAM", m.find_node(4.8, 0.0, axis), "END", "B")
    m.set_wall_connection("BEAM", i=connect)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "BEAM", "Gravity", 20.0)
    return m


MODELS["W1"] = w1_beam_into_wall
MODELS["W1F"] = lambda: w1_beam_into_wall(0.15)


def tl1_trapezoidal_and_temperature_frame():
    """Two-bay frame in space (steps 1.7.4a, 1.7.4b): trapezoidal loads (case TR: full, partial, changing sign,
    local and global directions), temperature (TU uniform, TG gradients along axes 2 and 3), a cracked beam
    (property modifiers), a released beam end, a rotated section, concrete and steel; combination C1."""
    m = Model("TL1 trapezoidal and temperature loads on frames")
    m.add_material(Material("C", 3.25e7, 0.2, weight=0.0, alpha=1.0e-5))
    m.add_material(Material("S", 2.1e8, 0.3, weight=0.0, alpha=1.2e-5))
    m.add_section(Section.rectangle("COL", "C", 0.4, 0.3))
    m.add_section(Section.rectangle("BEAM", "C", 0.6, 0.3))
    m.add_section(Section("STEEL", "S", A=8.0e-3, I2=1.5e-5, I3=2.0e-4, J=5.0e-7, As2=3.0e-3, As3=4.0e-3))
    for n, x, y, z in (("A0", 0, 0, 0), ("B0", 6, 0, 0), ("C0", 11, 2, 0), ("A1", 0, 0, 4), ("B1", 6, 0, 4),
                       ("C1", 11, 2, 5)):
        m.add_node(n, x, y, z, restraint=FIXED if z == 0 else (False,) * 6)
    for k in "ABC":
        m.add_frame(f"COL{k}", f"{k}0", f"{k}1", "COL")
    m.add_frame("BM1", "A1", "B1", "BEAM", modifiers=(0.8, 1.0, 1.0, 0.2, 0.35, 0.35, 1.0, 1.0))
    m.add_frame("BM2", "B1", "C1", "STEEL", 30.0, release_j=(False,) * 4 + (True, True))
    for c in ("TR", "TU", "TG"):
        m.add_load_case(c)
    m.add_distributed_load("TR", "BM1", "Gravity", 0.0, value_end=30.0)
    m.add_distributed_load("TR", "BM2", "Gravity", 20.0, 0.2, 0.75, value_end=5.0)
    m.add_distributed_load("TR", "BM2", "2", -6.0, value_end=9.0)
    m.add_distributed_load("TR", "BM2", "1", 2.0, value_end=4.0)
    m.add_distributed_load("TR", "COLA", "X", 12.0, value_end=3.0)
    m.add_distributed_load("TR", "COLC", "3", 0.5, 0.5, 3.5, relative=False, value_end=6.0)
    for f, t in (("BM1", 30.0), ("BM2", -20.0), ("COLB", 15.0)):
        m.add_frame_temperature("TU", f, t)
    for f, g2, g3 in (("BM1", 40.0, 0.0), ("BM2", 60.0, -80.0), ("COLA", 0.0, 50.0), ("COLC", -30.0, 25.0)):
        m.add_frame_temperature("TG", f, 0.0, g2, g3)
    m.add_combination("C1", {"TR": 1.35, "TU": 1.5, "TG": 0.9})
    return m


MODELS["TL1"] = tl1_trapezoidal_and_temperature_frame


def tl2_temperature_shells(shell_type: str = "thin"):
    """Slab 6 m x 5 m simply supported along its edges, and a wall 4 m x 3 m fixed at its foot, both 0.2 m
    thick (step 1.7.4b): TU uniform temperature, TG gradient through the thickness."""
    m = Model("TL2 temperature loads on shells")
    m.add_material(Material("C", 3.0e7, 0.2, weight=0.0, alpha=1.0e-5))
    m.add_shell_section("S", "C", 0.2, shell_type)
    slab = m.mesh_quad("S", [(0, 0, 0), (6, 0, 0), (6, 5, 0), (0, 5, 0)], 12, 10, "S")
    wall = m.mesh_quad("W", [(10, 0, 0), (14, 0, 0), (14, 0, 3), (10, 0, 3)], 8, 6, "S")
    edge = {n for row in (slab[0], slab[-1]) for n in row} | {n for row in slab for n in (row[0], row[-1])}
    for n in edge:
        m.nodes[n].restraint = (False, False, True, False, False, False)
    m.nodes[slab[0][0]].restraint = (True, True, True, False, False, False)
    m.nodes[slab[0][-1]].restraint = (False, True, True, False, False, False)
    for n in wall[0]:
        m.nodes[n].restraint = FIXED
    m.add_load_case("TU")
    m.add_load_case("TG")
    for s in m.shells:
        m.add_shell_temperature("TU", s, 25.0)
        m.add_shell_temperature("TG", s, 0.0, 50.0)
    m.add_combination("C1", {"TU": 1.5, "TG": -1.0})
    return m


for _t in ("thin", "thick"):
    MODELS[f"TL2_{_t.upper()}"] = (lambda tt: (lambda: tl2_temperature_shells(tt)))(_t)


def _two_storeys(m, w=0.4):
    """Columns 0.4 x 0.6 (one turned), beams 0.3 x 0.6, plan 7 m x 5 m, two storeys of 3.5 m; the +X, +Y corner
    of the top floor is missing."""
    m.add_material(Material("C", 3.25e7, 0.2, weight=25.0, alpha=1.0e-5))
    m.add_section(Section.rectangle("COL", "C", 0.6, w))
    m.add_section(Section.rectangle("BEAM", "C", 0.6, 0.3))
    xy = {"A": (0, 0), "B": (7, 0), "C": (7, 5), "D": (0, 5)}
    for z in (0, 1, 2):
        for k, (x, y) in xy.items():
            if (z, k) != (2, "C"):
                m.add_node(f"{k}{z}", x, y, 3.5 * z, FIXED if z == 0 else (False,) * 6)
    for z in (0, 1):
        for k in xy:
            if f"{k}{z + 1}" in m.nodes:
                m.add_frame(f"C{k}{z + 1}", f"{k}{z}", f"{k}{z + 1}", "COL", 90.0 if k == "B" else 0.0)
    for z in (1, 2):
        for a, b in ("AB", "BC", "CD", "DA"):
            if f"{a}{z}" in m.nodes and f"{b}{z}" in m.nodes:
                m.add_frame(f"B{a}{b}{z}", f"{a}{z}", f"{b}{z}", "BEAM")


def dp1_diaphragms():
    """Rigid floors (step 13.2): two storeys, loads that turn the floors, a settlement, temperature of a beam
    held by the floor, and a P-Delta case."""
    m = Model("DP1 rigid floors")
    _two_storeys(m)
    for z in (1, 2):
        m.add_diaphragm(f"D{z}", [n for n in m.nodes if n.endswith(str(z))])
    m.add_load_case("DEAD", 1.0)
    m.add_load_case("H")
    m.add_nodal_load("H", "A2", FX=80.0)
    m.add_nodal_load("H", "D1", FX=40.0, FY=25.0, MZ=60.0)
    m.add_load_case("G")
    m.add_ground_displacement("G", "B0", UZ=-0.01, UX=0.004)
    m.add_load_case("T")
    m.add_frame_temperature("T", "BAB1", 25.0)
    m.add_load_case("PD", 1.0, analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "A2", FX=80.0, FZ=-900.0)
    m.add_nodal_load("PD", "D2", FZ=-1500.0)
    m.add_combination("C1", {"DEAD": 1.2, "H": 1.0, "T": 1.0})
    return m


MODELS["DP1"] = dp1_diaphragms


def eo1_end_offsets():
    """End length offsets (step 13.2) with rigid zone factors 0, 0.5 and 1, end releases, partial, point and
    temperature loads, self weight, and a P-Delta case."""
    m = Model("EO1 end length offsets")
    _two_storeys(m)
    m.set_end_offsets("BAB1", 0.30, 0.20, 0.5)
    m.set_end_offsets("BBC1", 0.30, 0.20, 1.0)
    m.set_end_offsets("BCD1", 0.30, 0.30, 0.0)
    m.set_end_offsets("BDA1", 0.20, 0.20, 0.5)
    m.set_end_offsets("BAB2", 0.30, 0.20, 1.0)
    for c in ("CA1", "CB1", "CD2"):
        m.set_end_offsets(c, 0.0, 0.30, 0.5)
    m.frames["BDA1"].release_i = m.frames["BDA1"].release_j = (False,) * 4 + (True, True)
    m.frames["BCD1"].release_j = (False,) * 5 + (True,)
    m.add_load_case("DEAD", 1.0)
    m.add_load_case("Q")
    m.add_distributed_load("Q", "BAB1", "Gravity", 10.0, 0.0, 0.6, value_end=25.0)
    m.add_distributed_load("Q", "BDA1", "Gravity", 20.0)
    m.add_distributed_load("Q", "BCD1", "Y", 6.0)
    m.add_point_load("Q", "BBC1", "Gravity", 90.0, 0.35)
    m.add_point_load("Q", "BAB1", "Gravity", 40.0, 0.02)
    m.add_load_case("H")
    m.add_nodal_load("H", "A2", FX=80.0, FY=30.0)
    m.add_load_case("T")
    m.add_frame_temperature("T", "BAB1", 20.0, 40.0, -25.0)
    m.add_load_case("PD", 1.0, analysis="nonlinear_static", geometry="p_delta")
    m.add_nodal_load("PD", "A2", FX=80.0, FZ=-1500.0)
    m.add_nodal_load("PD", "D2", FZ=-1500.0)
    m.add_combination("C1", {"DEAD": 1.2, "Q": 1.6, "H": 1.0})
    return m


MODELS["EO1"] = eo1_end_offsets


def sm1_shell_modifiers(shell_type: str = "thin"):
    """Property modifiers of shells (step 13.2): the slab and the wall of TL2 with different factors in each
    direction, self weight with a weight factor, slab pressure and a horizontal force on the wall."""
    m = tl2_temperature_shells(shell_type)
    m.name = "SM1 shell property modifiers"
    m.materials["C"].weight = 25.0
    m.load_cases.clear()
    m.combinations.clear()
    for s in m.shells:
        m.set_shell_modifiers(s, (1, 1, 1, 0.25, 0.5, 0.35, 0.8, 0.6, 1, 1.2) if s.startswith("S") else
                              (0.7, 0.4, 0.5, 0.3, 0.3, 0.3, 1, 1, 1, 0.9))
    m.add_load_case("DEAD", 1.0)
    m.add_load_case("Q")
    for s in m.shells:
        m.add_shell_load("Q", s, "3", -5.0)
    m.add_load_case("H")
    for n in m.nodes.values():
        if n.z == 3.0:
            m.add_nodal_load("H", n.name, FX=20.0)
    return m


for _t in ("thin", "thick"):
    MODELS[f"SM1_{_t.upper()}"] = (lambda tt: (lambda: sm1_shell_modifiers(tt)))(_t)


# ---------------------------------------------------------------------------
# Joint patterns (step 13.18)
def jp1_pressure_by_pattern(shell_type: str = "thin", k_mesh: int = 1):
    """Pressures that follow joint patterns. A basement wall 4 m x 3 m fixed at its foot with soil on one face (SOIL, with a
    surcharge) and water up to 2 m on the other (WATER); an open tank 3 m x 2 m x 2 m full of water (WATER); one irregular shell
    with all corners held and unequal values of both signs (ODD), whose reactions are the nodal loads.
    k_mesh: number of times the mesh of the wall and the tank is refined."""
    m = Model("JP1 pressure by joint patterns", units="kN-m")
    m.add_material(Material("C", 3.0e7, 0.2, weight=0.0, alpha=1.0e-5))
    m.add_shell_section("S", "C", 0.25, shell_type)
    wall = m.mesh_quad("W", [(0, 0, 0), (4, 0, 0), (4, 0, 3), (0, 0, 3)], 8 * k_mesh, 6 * k_mesh, "S")
    for n in wall[0]:
        m.nodes[n].restraint = FIXED
    x, y = 10.0, 0.0
    c = [(x, y), (x + 3, y), (x + 3, y + 2), (x, y + 2)]
    m.mesh_quad("B", [(*p, 0) for p in c], 6 * k_mesh, 4 * k_mesh, "S")
    for k, n in enumerate((6, 4, 6, 4)):
        p, q = c[k], c[(k + 1) % 4]
        m.mesh_quad(f"T{k}", [(*p, 0), (*q, 0), (*q, 2), (*p, 2)], n * k_mesh, 4 * k_mesh, "S")       # axis 3 points outwards
    for n in m.nodes.values():
        if n.x >= x and n.z == 0.0:
            n.restraint = FIXED
    for k, p in enumerate([(20, 0, 0.5), (23, 0.4, 0.84), (23.5, 2.6, 1.11), (19.7, 2.0, 0.67)]):
        m.add_node(f"O{k}", *p, restraint=FIXED)
    m.add_shell("ODD", [f"O{k}" for k in range(4)], "S")
    for p in ("SOIL", "WATER", "ODD"):
        m.add_load_case(p)
        m.add_joint_pattern(p)
    m.set_pattern_values("SOIL", [n for r in wall for n in r], c=-9.0, d=32.0)                      # 0.5 x 18 z + 5
    m.set_pattern_values("WATER", m.nodes, c=-10.0, d=20.0, restriction="no_negative")
    for k, v in enumerate((1.0, -2.0, 5.0, 3.0)):
        m.set_pattern_value("ODD", f"O{k}", v)
    for s in m.shells:
        if s.startswith("W"):
            m.add_shell_pressure("SOIL", s, "bottom", 1.0, "SOIL")
            m.add_shell_pressure("WATER", s, "top", 1.0, "WATER")
        elif s != "ODD":        # from inside: the base is pressed on its upper face, the walls on their inner one
            m.add_shell_pressure("WATER", s, "top" if s.startswith("B") else "bottom", 1.0, "WATER")
    m.add_shell_pressure("ODD", "ODD", "top", 1.5, "ODD")
    m.add_shell_pressure("ODD", "ODD", "bottom", 0.4)
    m.add_combination("C1", {"SOIL": 1.35, "WATER": 1.2, "ODD": -1.0})
    return m


def jp2_temperature_of_frames_by_pattern():
    """Frames whose temperature follows a joint pattern: the frame of TL1 (portal in space, cracked beam, release, rotated section,
    shear deformation) and a beam fixed at both ends with end offsets; TU uniform, TG gradients along axes 2 and 3."""
    base = tl1_trapezoidal_and_temperature_frame()
    base.name, base.units = "JP2 temperature of frames by a joint pattern", "kN-m"
    base.combinations.clear()
    del base.load_cases["TR"]
    base.add_node("D0", 0, 5, 1, restraint=FIXED)
    base.add_node("D1", 5, 5, 2, restraint=FIXED)
    base.add_frame("OFF", "D0", "D1", "BEAM", 20.0)
    base.set_end_offsets("OFF", 0.4, 0.7, 1.0)
    base.add_frame_temperature("TU", "OFF", 10.0)
    base.add_frame_temperature("TG", "OFF", 0.0, 35.0, -45.0)
    base.add_joint_pattern("P")
    for n, v in zip(base.nodes, (1.0, 0.5, -0.4, 2.0, 1.2, 0.3, 0.6, 1.9)):
        base.set_pattern_value("P", n, v)
    for lc in base.load_cases.values():
        for x in lc.frame_temperature:
            x.pattern = "P"
    base.add_combination("C1", {"TU": 1.5, "TG": 0.9})
    return base


def jp3_temperature_of_shells_by_pattern(shell_type: str = "thin", odd: int = 1):
    """Slab and wall of TL2 with a temperature that follows a joint pattern (warmer at the top of the wall and along the slab), and
    one irregular shell with its edges held (ODD). odd: its division; 1: all corners held, the reactions are the nodal loads."""
    m = tl2_temperature_shells(shell_type)
    m.name, m.units = "JP3 temperature of shells by a joint pattern", "kN-m"
    m.add_joint_pattern("P")
    m.set_pattern_values("P", [n for n, x in m.nodes.items() if x.x < 10], a=0.3, b=-0.2, d=0.5)
    m.set_pattern_values("P", [n for n, x in m.nodes.items() if x.x >= 10], c=0.5, d=0.2)
    for lc in m.load_cases.values():
        for x in lc.shell_temperature:
            x.pattern = "P"
    corners, v = [(20, 0, 0), (23, 0.4, 0), (23.5, 2.6, 0), (19.7, 2.0, 0)], np.array([1.0, -2.0, 5.0, 3.0])
    grid = m.mesh_quad("O", corners, odd, odd, "S")
    for j, row in enumerate(grid):
        for i, n in enumerate(row):
            a, b = i / odd, j / odd
            m.set_pattern_value("P", n, np.array([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b]) @ v)
            if i in (0, odd) or j in (0, odd):
                m.nodes[n].restraint = FIXED
    for s in m.shells:
        if s.startswith("O"):
            m.add_shell_temperature("TU", s, 10.0, pattern="P")
            m.add_shell_temperature("TG", s, 0.0, 20.0, "P")
    return m


MODELS["JP2"] = jp2_temperature_of_frames_by_pattern
for _t in ("thin", "thick"):
    MODELS[f"JP1_{_t.upper()}"] = (lambda tt: (lambda: jp1_pressure_by_pattern(tt)))(_t)
    MODELS[f"JP3_{_t.upper()}"] = (lambda tt: (lambda: jp3_temperature_of_shells_by_pattern(tt)))(_t)
MODELS["JP1F_THICK"] = lambda: jp1_pressure_by_pattern("thick", 3)
MODELS["JP3F_THIN"] = lambda: jp3_temperature_of_shells_by_pattern("thin", 8)
