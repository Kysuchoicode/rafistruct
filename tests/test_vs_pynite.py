"""Compare displacements and reactions with PyNite on 2D/3D frames."""
import numpy as np
import pytest

from rafistruct import FIXED, PINNED, Analysis, Material, Model, Section

pytest.importorskip("Pynite")
from rafistruct.compare_pynite import pynite_results  # noqa: E402


def _sec(name, mat, depth, width):
    s = Section.rectangle(name, mat, depth, width)
    s.As2 = s.As3 = 0.0  # PyNite ignores shear deformation
    return s


def building(nx=3, ny=2, nz=3, seed=0):
    rng = np.random.default_rng(seed)
    m = Model()
    m.add_material(Material("C30", 3.25e7, 0.2, weight=25.0))
    m.add_section(_sec("COL", "C30", 0.45, 0.35))
    m.add_section(_sec("BM", "C30", 0.6, 0.3))
    xs = np.cumsum([0.0] + list(rng.uniform(4, 7, nx)))
    ys = np.cumsum([0.0] + list(rng.uniform(4, 6, ny)))
    zs = np.cumsum([0.0] + list(rng.uniform(3, 4, nz)))
    for k, z in enumerate(zs):
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                r = (FIXED if (i + j) % 2 == 0 else PINNED) if k == 0 else (False,) * 6
                m.add_node(f"N{i}_{j}_{k}", x, y, z, restraint=r)
    for k in range(1, len(zs)):
        for i in range(len(xs)):
            for j in range(len(ys)):
                m.add_frame(f"C{i}_{j}_{k}", f"N{i}_{j}_{k-1}", f"N{i}_{j}_{k}", "COL")
                if i < len(xs) - 1:
                    m.add_frame(f"X{i}_{j}_{k}", f"N{i}_{j}_{k}", f"N{i+1}_{j}_{k}", "BM")
                if j < len(ys) - 1:
                    m.add_frame(f"Y{i}_{j}_{k}", f"N{i}_{j}_{k}", f"N{i}_{j+1}_{k}", "BM")
        # diagonal bracing member
        m.add_frame(f"BR{k}", f"N0_0_{k-1}", f"N1_1_{k}", "COL")
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    m.add_load_case("WX")
    for name in m.frames:
        if name[0] in "XY":
            m.add_distributed_load("DEAD", name, "Gravity", rng.uniform(5, 15))
            m.add_distributed_load("LIVE", name, "Gravity", rng.uniform(3, 8), 0.1, 0.7)
            m.add_point_load("LIVE", name, "Gravity", rng.uniform(10, 30), rng.uniform(0.2, 0.8))
    for name, n in m.nodes.items():
        if n.z > 0 and n.x == 0:
            m.add_nodal_load("WX", name, FX=rng.uniform(5, 15), MZ=rng.uniform(-3, 3))
    m.add_distributed_load("WX", "C0_0_1", "X", 4.0)
    m.add_point_load("WX", "BR1", "Y", 6.0, 0.4)
    m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})
    m.add_combination("WIND", {"DEAD": 1.0, "LIVE": 0.7, "WX": 1.5})
    return m


def portal_2d():
    m = Model()
    m.add_material(Material("S", 2e8, 0.3, weight=78.5))
    s = Section.i_shape("IPE300", "S", 0.3, 0.15, 0.0107, 0.0071)
    s.As2 = s.As3 = 0.0
    m.add_section(s)
    plane = (False, True, False, True, False, True)  # plane frame in XZ
    m.add_node("A", 0, 0, 0, restraint=PINNED)
    m.add_node("B", 0, 0, 5, restraint=plane)
    m.add_node("C", 4, 0, 6.5, restraint=plane)
    m.add_node("D", 8, 0, 5, restraint=plane)
    m.add_node("E", 8, 0, 0, restraint=PINNED)
    for n, (i, j) in {"c1": ("A", "B"), "r1": ("B", "C"), "r2": ("C", "D"),
                      "c2": ("E", "D")}.items():
        m.add_frame(n, i, j, "IPE300")
    m.add_load_case("D", self_weight=1.0)
    m.add_distributed_load("D", "r1", "Gravity", 6.0)
    m.add_distributed_load("D", "r2", "Gravity", 6.0)
    m.add_load_case("W")
    m.add_distributed_load("W", "c1", "X", 3.0)
    m.add_point_load("W", "r1", "Z", 5.0, 0.5)
    m.add_combination("CO", {"D": 1.35, "W": 1.5})
    return m


@pytest.mark.parametrize("make", [portal_2d, lambda: building(seed=1), lambda: building(4, 3, 4, 7)],
                         ids=["portal_2d", "building_3x2x3", "building_4x3x4"])
def test_matches_pynite(make):
    m = make()
    ours = Analysis(m).run()
    ref = pynite_results(m)
    for combo, data in ref.items():
        umax = max(np.abs(u[:3]).max() for u in data["U"].values())
        rmax = max(np.abs(r).max() for r in data["R"].values())
        for node in m.nodes:
            np.testing.assert_allclose(ours.displacement(combo, node), data["U"][node],
                                       rtol=0, atol=1e-6 * umax + 1e-12,
                                       err_msg=f"{combo} / {node} displacement")
            if any(m.nodes[node].restraint):
                mine = ours.reaction(combo, node)
                theirs = np.where(m.nodes[node].restraint, data["R"][node], 0.0)
                np.testing.assert_allclose(mine, theirs, rtol=0, atol=1e-6 * rmax,
                                           err_msg=f"{combo} / {node} reaction")
