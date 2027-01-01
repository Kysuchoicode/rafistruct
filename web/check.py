"""Runs in the browser, started by check.mjs: the models of verification/opensees_benchmark.py against the stored results of OpenSees."""
import json
import os
import sys

sys.path.insert(0, "/verification")

import opensees_benchmark as bench

EQUILIBRIUM = 1e-9
with open(os.path.join(bench.STORE, "levels.json"), encoding="utf-8") as fh:
    LEVELS = json.load(fh)


class Checked(bench.Analysis):
    """Looks at the equilibrium of every load case that the benchmark solves."""
    worst = 0.0

    def run(self, *args, **kwargs):
        out = super().run(*args, **kwargs)
        for c, lc in self.model.load_cases.items():
            error = self.equilibrium_error(c) if c in self.results else None
            if error is not None:
                limit = EQUILIBRIUM if lc.analysis == "linear" else max(EQUILIBRIUM, lc.tol)
                assert error <= limit, f"load case {c}: reaction and load differ by {error:.1e}"
                Checked.worst = max(Checked.worst, error)
        return out


bench.Analysis = Checked


def compare(name):
    """Text of what is wrong, or "". The limits are those of tests/test_vs_opensees.py."""
    try:
        found, level = bench.compare(name), LEVELS[name]
    except Exception as exc:
        return f"{name}: {type(exc).__name__}: {exc}"
    above = level.get("above", {})
    wrong = [f"{name} {q}: {d:.2e} at {where}" for q, (d, _, where) in found.items()
             if not d <= (1.05 * above[q] if q in above else bench.LIMIT)]
    if sum(rows for _, rows, _ in found.values()) != level["rows"]:
        wrong.append(f"{name}: other number of rows")
    return "\n".join(wrong)
