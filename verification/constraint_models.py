"""Models with joint constraints for the comparison with OpenSees (ROADMAP 16.10), group C of ``opensees_benchmark.py``.

Every case is a few cantilever columns of different height and section, joined at the top by constraints, with forces and moments
along all axes at one top node.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from rafistruct import FIXED, Material, Model, Section  # noqa: E402

ALL, Z = "111111", 3
AXES = {1: "X", 2: "Y", 3: "Z", 4: "Auto"}
STEPS = [(0, 0, 3), (2, .5, 4), (1, 3, 3.5)]            # three elevations
SLOPE = [(0, 0, 3), (2, .5, 3.5), (4, 1, 4)]            # one inclined line
BENT = [(0, 0, 3), (2, .5, 4), (4, 1, 3.5)]             # near a line
CLOSE = [(0, 0, 3), (.2, 0, 3), (.4, 0, 3), (1, 3, 3.5)]
LEVEL = [(0, 0, 3), (4, 0, 3), (2, 0, 3), (1, 0, 3)]
# case: (top nodes, [(kind, axis or degrees of freedom, tolerance, nodes)])
CASES = {
    "BODY6": (STEPS, [("Body", ALL, 0, (0, 1, 2))]),
    "BODY126": (STEPS, [("Body", "110001", 0, (0, 1, 2))]),
    "BODY1": (STEPS, [("Body", "100000", 0, (0, 1, 2))]),
    "BODY123": (STEPS, [("Body", "111000", 0, (0, 1, 2))]),
    "BODY15": (STEPS, [("Body", "100010", 0, (0, 1, 2))]),
    "DIAZ": (STEPS, [("Diaphragm", Z, 0, (0, 1, 2))]),
    "DIAX": ([(0, 0, 3), (0, 2, 4), (0, 3, 2.5)], [("Diaphragm", 1, 0, (0, 1, 2))]),
    "DIAY": ([(0, 0, 3), (2, 0, 4), (3, 0, 2.5)], [("Diaphragm", 2, 0, (0, 1, 2))]),
    "DIAAZ": ([(0, 0, 3), (2, .5, 3), (1, 3, 3)], [("Diaphragm", 4, 0, (0, 1, 2))]),
    "DIAA": (STEPS, [("Diaphragm", 4, 0, (0, 1, 2))]),
    "DIAAL": ([(0, 0, 3), (2, 0, 3), (3, 0, 3)], [("Diaphragm", 4, 0, (0, 1, 2))]),
    "DIAA4": ([*STEPS, (3, 3, 3)], [("Diaphragm", 4, 0, (0, 1, 2, 3))]),
    "PLZ": (STEPS, [("Plate", Z, 0, (0, 1, 2))]),
    "PLA": (STEPS, [("Plate", 4, 0, (0, 1, 2))]),
    "RODX": (BENT, [("Rod", 1, 0, (0, 1, 2))]),
    "RODA": (SLOPE, [("Rod", 4, 0, (0, 1, 2))]),
    "RODA3": (BENT, [("Rod", 4, 0, (0, 1, 2))]),
    "BEAMX": (BENT, [("Beam", 1, 0, (0, 1, 2))]),
    "BEAMA": (SLOPE, [("Beam", 4, 0, (0, 1, 2))]),
    "EQ125": (STEPS, [("Equal", "110010", 0, (0, 1, 2))]),
    "LOC13": (STEPS, [("Local", "101000", 0, (0, 1, 2))]),
    "WELD": (CLOSE, [("Weld", ALL, .3, (0, 1, 2, 3))]),
    "LINE": (LEVEL, [("Line", ALL, 0, (1, 0, 3))]),
    "LINE15": (LEVEL, [("Line", "100010", 0, (0, 1, 2))]),
    "LINES": ([(0, 0, 3), (1, .5, 3.2), (4, 2, 3.8)], [("Line", ALL, 0, (0, 1, 2))]),
    # nodes with more than one constraint
    "TWO": (STEPS, [("Diaphragm", Z, 0, (0, 1, 2)), ("Plate", Z, 0, (0, 1, 2))]),
    "LINEDIA": ([(0, 0, 3), (4, 0, 3), (1, 0, 3), (2, 3, 3)], [("Diaphragm", Z, 0, (0, 1, 3)), ("Line", ALL, 0, (0, 1, 2))]),
    "CHAIN": (LEVEL, [("Line", ALL, 0, (0, 1, 2)), ("Line", ALL, 0, (0, 2, 3))]),
}
LOADS = {"Q": (1, (1e7, -6e6, -3e7, 2e6, 3e6, -2.5e6)), "R": (0, (-3e6, 8e6, 2e7, -5e6, 1e6, 4e6))}     # case: (node, forces)


def columns():
    """(case, k, number, base point, elevation of the top, b, h) of every column."""
    n = 0
    for g, (name, (pts, _)) in enumerate(CASES.items()):
        for k, (x, y, z) in enumerate(pts):
            n += 1
            yield name, k, n, (x + 20 * (g % 6), y + 20 * (g // 6)), z, .2 + .03 * ((n * 7) % 11), .25 + .04 * ((n * 5) % 9)


def model(case: str) -> Model:
    m = Model(case)
    m.add_material(Material("C", 3e7, 0.2))
    for name, k, n, (x, y), z, b, h in columns():
        if name == case:
            I3, I2 = b * h ** 3 / 12, h * b ** 3 / 12
            m.add_section(Section(f"S{n}", "C", A=b * h, I2=I2, I3=I3, J=I2 + I3))
            m.add_node(f"{name}_B{k}", x, y, 0.0, FIXED)
            m.add_node(f"{name}_{k}", x, y, z)
            m.add_frame(f"F{n}", f"{name}_B{k}", f"{name}_{k}", f"S{n}")
    for i, (kind, what, tolerance, nodes) in enumerate(CASES[case][1]):
        how = {"dofs": [c == "1" for c in what]} if isinstance(what, str) else {"axis": AXES[what]}
        m.add_constraint(f"{case}{i}", kind, [f"{case}_{k}" for k in nodes], tolerance=tolerance, **how)
    for lc, (k, F) in LOADS.items():
        m.add_load_case(lc)
        m.add_nodal_load(lc, f"{case}_{k}", **dict(zip(("FX", "FY", "FZ", "MX", "MY", "MZ"), F)))
    return m
