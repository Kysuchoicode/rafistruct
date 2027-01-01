"""`rafistruct-gui --smoke-test` in its own process (ROADMAP 10.3). Skipped only without PySide6."""
import os
import subprocess
import sys

import pytest

from rafistruct.gui import templates

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)


def _smoke(path):
    env = dict(os.environ)
    if sys.platform.startswith("linux") and not env.get("DISPLAY"):
        env["QT_QPA_PLATFORM"] = "offscreen"
    return subprocess.run([sys.executable, "-m", "rafistruct.gui", "--smoke-test", str(path)],
                          env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)


def test_smoke_test_passes_with_the_hand_calculated_load(tmp_path):
    """Frame of 1 x 1 bays (6 m x 5 m), 1 storey of 3.6 m, slab 150 mm, unit weight 25 kN/m3:
    columns 4 x 0.4 x 0.4 x 3.6 = 2.304 m3, beams 2 x (6 + 5) x 0.3 x 0.6 = 3.96 m3,
    slab 6 x 5 x 0.15 = 4.5 m3, total 10.764 m3 = 269.1 kN."""
    doc = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6, True, 2)
    m = doc.model
    base = next(n for n, v in m.nodes.items() if any(v.restraint))
    doc.set_settlements("DEAD", [base], (0, 0, -0.01, 0, 0, 0))
    m.frames[next(iter(m.frames))].release_j = (False, False, False, False, True, True)
    doc.save(str(tmp_path / "model.scm"))
    r = _smoke(tmp_path / "model.scm")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "case DEAD: total load (0, 0, -269.1)" in r.stdout
    assert "picture: " in r.stdout and "smoke test passed" in r.stdout


def test_smoke_test_reports_the_reason_of_a_failure(tmp_path):
    doc = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6)
    for n in doc.model.nodes.values():
        n.restraint = (False,) * 6
    doc.save(str(tmp_path / "unstable.scm"))
    r = _smoke(tmp_path / "unstable.scm")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "SMOKE TEST FAILED: message box: Analysis failed" in r.stderr
    r = _smoke(tmp_path / "missing.scm")
    assert r.returncode == 1 and "missing.scm" in r.stderr
