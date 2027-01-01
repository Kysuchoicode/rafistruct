"""Web version (ROADMAP 17): what goes into it, and engine.py outside the browser. In a real browser: web/check.mjs."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from rafistruct.gui import templates

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("web_build", ROOT / "web" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

# Python as in the browser: only the unpacked program, and none of the libraries that are not there
START = """
import importlib.abc, json, sys
class NotThere(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("PySide6", "pyvista", "pyvistaqt", "vtk", "matplotlib", "prettytable", "openpyxl", "docx"):
            raise ModuleNotFoundError(name)
sys.meta_path.insert(0, NotThere())
sys.path[:] = [sys.argv[1]] + [p for p in sys.path if not p.endswith("src")]
import engine, rafistruct, Pynite
assert all(m.__file__.startswith(sys.argv[1]) for m in (engine, rafistruct, Pynite))
"""


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    folder = tmp_path_factory.mktemp("web").resolve()
    for name, content in build.program_files().items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)
    return folder


def _python(program, code, *args):
    r = subprocess.run([sys.executable, "-c", START + code, str(program), *map(str, args)], cwd=program, capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _model(tmp_path, supports=True):
    """Frame of tests/test_gui_smoke.py, 269.1 kN by hand from the volumes."""
    doc = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6, True, 2)
    if not supports:
        for n in doc.model.nodes.values():
            n.restraint = (False,) * 6
    doc.save(str(tmp_path / "model.scm"))
    return tmp_path / "model.scm"


def test_only_what_may_be_published_is_in_the_program():
    names = set(build.program_files())
    assert {n for n in names if n.startswith("rafistruct/sections/data/")} == {"rafistruct/sections/data/summary_h_sections.csv"}
    assert not {"rafistruct/gui/main_window.py", "rafistruct/gui/viewer.py"} & names
    assert {"engine.py", "LICENSE", "Pynite/LICENSE", "Pynite/Quad3D.py", "rafistruct/analysis.py"} <= names


def test_a_folder_in_use_is_refused(tmp_path):
    (tmp_path / "x").touch()
    if build.shutil.which("npm") is None:
        pytest.skip("needs npm")
    with pytest.raises(SystemExit, match="is not empty"):
        build.build(tmp_path)


def test_model_runs_without_the_libraries_of_the_desktop_program(program, tmp_path):
    opened, ran = _python(program, """
text = open(sys.argv[2], encoding="utf-8").read()
print("[" + engine.open_model(text) + "," + engine.run() + "]")
""", _model(tmp_path))
    # 4 columns, 4 beams in two parts each: the slab has 2 x 2 elements
    assert opened["frames"] == 12 and opened["shells"] == 4 and "DEAD" in opened["cases"]
    assert ran["error"] is None and ran["equilibrium"] <= 1e-9
    table = ran["base_reactions"]
    dead = next(r for r in table["rows"] if r[0] == "DEAD")
    assert dead[table["header"].index("Total FZ")] == pytest.approx(269.1, rel=1e-9)


def test_a_failed_run_gives_the_reason_and_no_results(program, tmp_path):
    ran = _python(program, """
engine.open_model(open(sys.argv[2], encoding="utf-8").read())
print(engine.run())
""", _model(tmp_path, supports=False))
    assert ran["error"] and ran["base_reactions"] is None
    assert any(m["kind"] == "error" for m in ran["messages"])


def test_a_wrong_file_leaves_the_open_model(program, tmp_path):
    out = _python(program, """
engine.open_model(open(sys.argv[2], encoding="utf-8").read())
before = engine.document()
try:
    engine.open_model("no model")
except ValueError:
    print(json.dumps(engine.document() is before))
""", _model(tmp_path))
    assert out is True


def test_values_that_json_does_not_have(program):
    assert _python(program, """
import numpy as np
print(engine._text({"a": float("nan"), "b": np.float64("inf"), "c": np.arange(2), "d": np.bool_(True)}))
""") == {"a": None, "b": None, "c": [0, 1], "d": True}
