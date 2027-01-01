"""Nonlinear cases of large models: all frames are assembled at once, and from ``stability.LARGE`` unknowns on the equations are
solved in the order for symmetric matrices (``stability.factorise``).

References: the stored OpenSees results (verification/reference/opensees), solved here in that order whatever their size, and [TG]
S.P. Timoshenko, J.M. Gere, "Theory of Elastic Stability", 2nd ed., McGraw-Hill 1961, section 1.11 (cantilever with compression P and
lateral force H at its top: deflection H (tan kL - kL) / (P k), base moment H tan(kL) / k, k = sqrt(P / EI))."""
import json
import math
import os
import sys

import numpy as np
import pytest
import scipy.sparse as sp

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct import stability

VERIF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verification")
sys.path.insert(0, VERIF)

import opensees_benchmark as bench  # noqa: E402
from models import MODELS  # noqa: E402

E, I, L = 2.0e8, 1.0e-5, 3.0
PCR = math.pi ** 2 * E * I / (4 * L ** 2)


@pytest.mark.parametrize("name", ["N-PD1", "N-NL1", "N-NL2", "N-TC1"])
def test_order_for_large_models_matches_opensees(name, monkeypatch):
    monkeypatch.setattr(stability, "LARGE", 0)
    with open(os.path.join(bench.STORE, "levels.json"), encoding="utf-8") as fh:
        above = json.load(fh)[name].get("above", {})                 # differences with a known cause, as in test_vs_opensees.py
    found = bench.compare(name)
    assert found and all(d <= 1.05 * above.get(q, bench.LIMIT) for q, (d, _, _) in found.items()), found


@pytest.mark.filterwarnings("ignore:Nonlinear case .* unstable under these loads")
def test_order_for_large_models_gives_the_same_results(monkeypatch):
    """Model PD2 above its critical load: the matrix is not positive definite. Total reaction = total load, and the results of the
    order for small models."""
    small = Analysis(MODELS["PD2"]()).run()
    monkeypatch.setattr(stability, "LARGE", 0)
    m = MODELS["PD2"]()
    a = Analysis(m).run()
    for case in ("PD", "PD2", "LIN"):
        total = sum(np.asarray(ld.values[:3], float) for c in {case, m.load_cases[case].initial_case} - {None} for ld in m.load_cases[c].nodal)
        assert np.abs(a.base_reaction(case)[:3] + total).max() <= 1e-9 * np.abs(total).max()
        U = small.results[case].U
        assert np.abs(a.results[case].U - U).max() <= 1e-8 * np.abs(U).max()


def _columns(count, n, ratios):
    """Cantilever columns of n frames side by side, each with its own axial load; their middle and top joints are joined by frames with
    both ends pinned, which carry nothing and hold nothing because the joints move alike in pairs."""
    m = Model()
    m.add_material(Material("M", E, 0.3))
    m.add_section(Section("C", "M", A=0.01, I2=I, I3=I, J=I))       # no shear area: no shear deformation
    m.add_load_case("PD", analysis="nonlinear_static", geometry="p_delta")
    for c in range(count):
        for i in range(n + 1):
            m.add_node(f"{c}-{i}", 0.0, 2.0 * c, L * i / n, restraint=FIXED if i == 0 else (False,) * 6)
            if i:
                m.add_frame(f"F{c}-{i}", f"{c}-{i - 1}", f"{c}-{i}", "C")
        m.add_nodal_load("PD", f"{c}-{n}", FX=1.0, FY=0.5, FZ=-ratios[c] * PCR)
        if c % 2:
            for i in (n // 2, n):
                m.add_frame(f"T{c}-{i}", f"{c - 1}-{i}", f"{c}-{i}", "C", release_i=(False, False, False, False, True, True),
                            release_j=(False, False, False, True, True, True))
    return m


def test_many_columns_match_timoshenko_gere():
    """[TG] 1.11, bending about both axes. 20 columns, 1920 unknowns."""
    n, ratios = 16, [0.1 + 0.08 * (c // 2) for c in range(20)]
    m = _columns(20, n, ratios)
    a = Analysis(m).run()
    assert a.free.size >= stability.LARGE and not a.unstable
    for c, ratio in enumerate(ratios):
        P = ratio * PCR
        k = math.sqrt(P / (E * I))
        u, base = a.displacement("PD", f"{c}-{n}"), a.reaction("PD", f"{c}-0")
        tip, moment = (math.tan(k * L) - k * L) / (P * k), math.tan(k * L) / k
        assert u[:2] == pytest.approx([tip, 0.5 * tip], rel=2e-6)
        assert [-base[4], base[3]] == pytest.approx([moment, 0.5 * moment], rel=2e-6)
    total, load = a.base_reaction("PD")[:3], a.total_load("PD")
    assert np.abs(total + load).max() <= 1e-9 * np.abs(load).max()


def test_large_model_above_the_critical_load_is_found():
    """One column of the 20 carries 1.05 of the critical load."""
    ratios = [0.3] * 20
    ratios[6] = ratios[7] = 1.05
    with pytest.warns(UserWarning, match="above the critical load"):
        a = Analysis(_columns(20, 16, ratios)).run()
    assert "node 6-" in a.unstable["PD"] or "node 7-" in a.unstable["PD"]


def test_factors_of_a_matrix_that_is_not_positive_definite():
    """The order for symmetric matrices must not rely on pivots on the diagonal: here half of them are 0. Reference: numpy."""
    n = stability.LARGE // 2
    r = np.random.default_rng(3)
    B = sp.random(n, n, 0.01, random_state=4) + sp.diags(r.uniform(1.0, 2.0, n))
    K = sp.bmat([[None, B], [B.T, sp.identity(n)]]).tocsc()
    b = r.uniform(-1.0, 1.0, 2 * n)
    assert stability.factorise(K).solve(b) == pytest.approx(np.linalg.solve(K.toarray(), b), rel=1e-8, abs=1e-10)
