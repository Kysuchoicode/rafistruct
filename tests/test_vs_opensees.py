"""RafiStruct against the stored results of OpenSees (OpenSeesPy 3.8.0), without OpenSees.

317 models of verification/opensees_benchmark.py. Every quantity must match within 1e-6 of the largest value of its kind in the load case. Those that
do not are in verification/reference/opensees/levels.json with the measured difference (its README gives the causes: another shell element for
membrane forces, one element per member against sixteen in P-Delta, sections that vary, the mesh in large displacements). A listed difference may not grow by more than
5% of itself. The number of compared rows is locked too."""
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "verification"))

import opensees_benchmark as bench  # noqa: E402
from rafistruct import Analysis  # noqa: E402

with open(os.path.join(bench.STORE, "levels.json"), encoding="utf-8") as fh:
    LEVELS = json.load(fh)
PLATES = {"S001", "S004", "S005", "S008", "S009", "S012", "S016", "S017", "S020", "S021", "S024", "S028", "S029", "S032"}


def above(name):
    return LEVELS[name].get("above", {})


def test_every_model_has_results():
    assert list(LEVELS) == bench.NAMES
    assert sorted(f for f in os.listdir(bench.STORE) if f.endswith(".gz")) == sorted(n + ".json.gz" for n in bench.NAMES)
    assert sum(v["rows"] for v in LEVELS.values()) == 499307


def test_what_matches_to_round_off():
    """Frames with every feature, joint constraints, plates in bending of both types, links, vibration and earthquake of frames: no listed difference."""
    assert not [n for n in LEVELS if n[0] in "FB" and max(above(n).values(), default=0.0) > 2e-6]
    assert not [n for n in LEVELS if n.startswith("C-") and above(n)]
    assert not [n for n in PLATES | {"X-S1_THIN", "X-S1_THICK", "X-SP3", "X-LK1", "X-LK2", "N-NL1", "N-NL2", "N-TC1", "D-D1", "D-D2"} if above(n)]


@pytest.mark.parametrize("name", bench.NAMES)
def test_matches_opensees(name):
    found = bench.compare(name)
    assert sum(rows for _, rows, _ in found.values()) == LEVELS[name]["rows"]
    for quantity, (difference, _, where) in found.items():
        limit = 1.05 * above(name)[quantity] if quantity in above(name) else bench.LIMIT
        assert difference <= limit, f"{name} {quantity}: {difference:.2e} at {where}"


def _raft_with_shear(monkeypatch, noise):
    """The raft X-SP2_THIN: its own weight goes straight into the area springs, so the exact shell shear of DEAD is zero. noise is added to V13 there."""
    shell_forces = Analysis.shell_forces

    def changed(self, case, shell, *args, **kwargs):
        v = dict(shell_forces(self, case, shell, *args, **kwargs))
        if case == "DEAD":
            v["V13"] += noise
        return v
    monkeypatch.setattr(Analysis, "shell_forces", changed)
    return bench.compare("X-SP2_THIN")["shell shear"][0]


def test_round_off_of_a_zero_result_is_left_out_with_a_warning(monkeypatch):
    with pytest.warns(UserWarning, match="X-SP2_THIN shell shear, load case 'DEAD'.*only round-off"):
        assert _raft_with_shear(monkeypatch, 5e-9) <= bench.LIMIT


def test_shear_that_only_one_program_has_is_still_found(monkeypatch):
    """The largest shear, in LIVE, is 391 kN/m: 1e-6 kN/m is small but above round-off."""
    assert _raft_with_shear(monkeypatch, 1e-6) > bench.LIMIT


@pytest.mark.parametrize("kind", ["thin", "thick"])
def test_wall_converges(kind):
    """Membrane elements of the two programs differ; the displacements come together at least 1.7 times closer at each halving of the mesh."""
    d = [above(f"W-{kind}-{n}")["displacement"] for n in (2, 4, 8, 16)]
    assert all(a > 1.7 * b for a, b in zip(d, d[1:])) and d[-1] < 0.002


@pytest.mark.parametrize("name", ["W-thin-4", "W-thick-4", "L-LD1", "P010", "S004"])
def test_equilibrium_of_the_new_models(name):
    m, _ = bench.build(name)
    an = Analysis(m).run()
    for c, lc in m.load_cases.items():
        total = sum(an.support_reaction(c, n)[:3] for n in m.nodes)
        applied = sum((np.array(x.values[:3]) for x in lc.nodal), np.zeros(3))
        weight = 0.0
        for f in m.frames.values():
            a, b = (np.array(m.nodes[n].xyz) for n in (f.node_i, f.node_j))
            s = m.sections[f.section]
            weight += lc.self_weight * s.A * f.modifiers[7] * m.materials[s.material].weight * np.linalg.norm(b - a)
            weight += sum(x.value * np.linalg.norm(b - a) for x in lc.distributed if m.frames[x.frame] is f)          # Gravity, full length
        for name_, sh in m.shells.items():
            X = np.array([m.nodes[n].xyz for n in sh.nodes])
            area = 0.5 * np.linalg.norm(np.cross(X[2] - X[0], X[3] - X[1]))
            q = m.shell_sections[sh.section]
            weight += area * (lc.self_weight * q.thickness * m.materials[q.material].weight + sum(x.value for x in lc.shell if x.shell == name_))
        applied[2] -= weight
        assert np.allclose(total, -applied, rtol=0.0, atol=1e-9 * max(1.0, np.abs(applied).max())), c
