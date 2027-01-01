"""Independent reference for beams joined to walls (step 1.7.3): plane-stress model in PyNite.

    python verification/wall_connection_pynite.py            (about a minute)

The wall and the beam of ``models.w1_beam_into_wall`` are both meshed with PyNite quadrilaterals moving
in the X-Z plane only, 0.05 m at the joint, so no assumption about the joint is made. The moment at the
wall edge follows from equilibrium, with R and M_end the reactions at the
far end. The values are used in ``tests/test_wall_connection.py``.
"""
import numpy as np
from Pynite import FEModel3D

L, WALL, TOP, Q = 6.0, 4.8, 3.6, 20.0


def edge_moment(depth: float, axis: float, h: float = 0.05) -> float:
    """Moment of the beam at the wall edge (negative = tension on top), kNm."""
    a, b = axis - depth / 2, axis + depth / 2
    low, high = a - 9 * h, min(b + 9 * h, TOP)
    z = [*np.linspace(0, low, 6)[:-1], *np.arange(low, max(b, high) + 1e-9, h)]
    if high < TOP - 1e-9:
        z += [*np.linspace(z[-1], TOP, 4)[1:]]
    x_wall = [*np.linspace(0, 3.6, 10)[:-1], *np.linspace(3.6, 4.4, 9)[:-1],
              *np.linspace(4.4, WALL, round(0.4 / h) + 1)]
    x_beam = [*np.linspace(WALL, WALL + 0.5, round(0.5 / h) + 1),
              *np.linspace(WALL + 0.5, WALL + L, 51)[1:]]
    m = FEModel3D()
    m.add_material("C", 3.25e7, 3.25e7 / 2.4, 0.2, 0.0)
    names = {}

    def node(x, zz):
        key = (round(x, 6), round(zz, 6))
        if key not in names:
            names[key] = f"N{len(names)}"
            m.add_node(names[key], x, 0.0, zz)
            fixed = zz < 1e-9 or x > WALL + L - 1e-6
            m.def_support(names[key], fixed, True, fixed, True, True, True)
        return names[key]

    n = 0
    z_beam = [v for v in z if a - 1e-6 <= v <= b + 1e-6]
    for xs, zs, t in ((x_wall, [v for v in z if v < TOP + 1e-6], 0.2), (x_beam, z_beam, 0.3)):
        for x0, x1 in zip(xs, xs[1:]):
            for z0, z1 in zip(zs, zs[1:]):
                n += 1
                m.add_quad(f"Q{n}", node(x0, z0), node(x1, z0), node(x1, z1), node(x0, z1), t, "C")
    for x0, x1 in zip(x_beam, x_beam[1:]):
        for x in (x0, x1):
            m.add_node_load(node(x, z_beam[-1]), "FZ", -Q * (x1 - x0) / 2, "Q")
    m.add_load_combo("Q", {"Q": 1.0})
    m.analyze_linear()
    R = M = 0.0
    for (x, zz), name in names.items():
        if x > WALL + L - 1e-6:
            R += m.nodes[name].RxnFZ["Q"]
            M += m.nodes[name].RxnFX["Q"] * (zz - axis)
    return float((Q * L - R) * -L + Q * L ** 2 / 2 - abs(M))


if __name__ == "__main__":
    for case in ((0.5, 2.4), (0.8, 2.4), (0.5, 3.35), (0.8, 3.2), (0.5, 3.6)):
        print("depth %.1f m, axis at %.2f m: M = %.2f kNm" % (*case, edge_moment(*case)), flush=True)
