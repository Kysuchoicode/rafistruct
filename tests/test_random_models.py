"""The random models of the comparison with OpenSees (roadmap step 2.5), without OpenSees.

Reference: statics. The total load is summed here from the load definitions and compared with the total reaction.
"""
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "verification"))

from opensees_benchmark import fingerprint  # noqa: E402
from random_models import frame_model, shell_model  # noqa: E402

from rafistruct import Analysis  # noqa: E402

NAMES = [f"F{k:03d}" for k in range(1, 201)] + [f"S{k:03d}" for k in range(1, 33)]
GLOBAL = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1), "GRAVITY": (0, 0, -1)}


def build(name):
    return (frame_model if name[0] == "F" else shell_model)(int(name[1:]))


def _axis(direction, local):
    d = direction.upper()
    return np.array(GLOBAL[d], float) if d in GLOBAL else np.asarray(local)[int(d) - 1]


def _applied(m, a, case):
    """Total applied force of a case and the sum of its absolute parts."""
    lc, parts = m.load_cases[case], []
    length = {n: math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz) for n, f in m.frames.items()}
    down = np.array([0.0, 0.0, -1.0])
    for n, f in m.frames.items():
        s = m.sections[f.section]
        parts.append(down * lc.self_weight * s.A * m.materials[s.material].weight * length[n] * f.modifiers[7])
    for ld in lc.nodal:
        parts.append(np.array(ld.values[:3]))
    for ld in lc.distributed:
        loaded = (ld.end - ld.start) * (length[ld.frame] if ld.relative else 1.0)
        parts.append(_axis(ld.direction, a.elements[ld.frame].R) * (ld.value + ld.end_value) / 2.0 * loaded)
    for ld in lc.point:
        if not ld.moment:
            parts.append(_axis(ld.direction, a.elements[ld.frame].R) * ld.value)
    normal = {}
    for n, sh in m.shells.items():
        p = np.array([m.nodes[k].xyz for k in sh.nodes])
        normal[n] = np.cross(p[2] - p[0], p[3] - p[1]) / 2.0       # length = area
        s = m.shell_sections[sh.section]
        parts.append(down * lc.self_weight * np.linalg.norm(normal[n]) * s.thickness
                     * m.materials[s.material].weight * sh.modifiers[9])
    for ld in lc.shell:
        n = normal[ld.shell]
        parts.append(ld.value * (n if ld.direction == "3" else _axis(ld.direction, None) * np.linalg.norm(n)))
    return sum(parts, np.zeros(3)), sum(np.abs(p).sum() for p in parts)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.filterwarnings("error")
def test_model_is_repeatable_stable_and_in_equilibrium(name):
    m = build(name)
    assert fingerprint(m) == fingerprint(build(name))
    assert m.nodes_inside_frames() == []            # such nodes would not be connected to the frame
    a = Analysis(m).run()
    for case in m.load_cases:
        load, size = _applied(m, a, case)
        if size == 0.0:                             # temperature and settlement: no applied force
            continue
        total = sum(a.support_reaction(case, n)[:3] for n in m.nodes)
        assert np.abs(total + load).max() <= 1e-9 * size, case


def test_the_set_covers_the_features():
    models = [build(n) for n in NAMES if n[0] == "F"]
    frames = [f for m in models for f in m.frames.values()]
    loads = [lc for m in models for lc in m.load_cases.values()]
    assert {f.section for f in frames} == {"RECT", "CIRC", "ISEC", "BOX", "PIPE", "TEE", "GEN"}
    counts = {
        "releases": sum(any(f.release_i + f.release_j) for f in frames),
        "offsets": sum(f.has_offsets for f in frames),
        "modifiers": sum(any(v != 1.0 for v in f.modifiers) for f in frames),
        "turned": sum(f.angle != 0.0 for f in frames),
        "line springs": sum(len(m.line_springs) for m in models),
        "coupled springs": sum(n.spring_coupled is not None for m in models for n in m.nodes.values()),
        "links": sum(len(m.links) for m in models),
        "diaphragms": sum(len(m.diaphragms) for m in models),
        "trapezoids": sum(d.varies for lc in loads for d in lc.distributed),
        "moments": sum(p.moment for lc in loads for p in lc.point),
        "temperature": sum(len(lc.frame_temperature) for lc in loads),
        "settlements": sum(len(lc.ground) for lc in loads),
        "P-Delta": sum(lc.geometry == "p_delta" for lc in loads)}
    assert min(counts.values()) >= 20, counts


def test_p_delta_loads_stay_away_from_buckling():
    """Beyond the buckling load a P-Delta solution has no meaning and cannot be compared."""
    seen = 0
    for name in NAMES:
        m = build(name)
        if "PDELTA" not in m.load_cases:
            continue
        seen += 1
        linear = build(name)
        linear.load_cases["PDELTA"].analysis, linear.load_cases["PDELTA"].geometry = "linear", "none"
        u, u0 = (max(np.abs(a.displacement("PDELTA", n)[:3]).max() for n in m.nodes)
                 for a in (Analysis(m).run(), Analysis(linear).run()))
        assert 0.7 < u / u0 < 1.4, name
    assert seen >= 40


def test_different_seeds_give_different_models():
    assert len({fingerprint(frame_model(k)) for k in range(1, 21)}) == 20
