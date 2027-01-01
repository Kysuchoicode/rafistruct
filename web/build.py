"""Build the web version (ROADMAP 17): a folder of files that any web server can offer. Needs Node.js with npm; the user of the page does not.

    python web/build.py [new output folder, default dist/web] [--packages FOLDER]
    node web/check.mjs                          run it in a browser and compare it with OpenSees (after npm ci in web/)
    python -m http.server -d dist/web           try it: http://localhost:8000

numpy and scipy for the browser come from the server of Pyodide, or with --packages from a folder that has them (an unpacked release of
Pyodide). Either way their SHA-256 must be the one in pyodide-lock.json, which npm checks through package-lock.json.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.metadata
import json
import re
import runpy
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "verification" / "sample_building")]

PYODIDE = HERE / "node_modules" / "pyodide"
CORE = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
SERVER = "https://cdn.jsdelivr.net/pyodide/v{version}/full/"
LIBRARIES = ("numpy", "scipy")
PAGE = ("app.js", "runtime.js", "worker.js")
PUBLIC_TABLES = {"summary_h_sections.csv"}          # THIRD_PARTY_NOTICES.md: the other tables may not be published
DESKTOP = re.compile(r"^(import|from) (PySide6|pyvista|vtk)", re.MULTILINE)      # modules that need the Windows interface
SAMPLES = {"frame_3d_two_storey": "Two-storey frame", "slab_on_beams": "Slab on beams"}


def program_files() -> dict:
    """{name in the archive: content}: RafiStruct without its Windows interface, the one module of PyNite that it uses, engine.py."""
    source, out = ROOT / "src", {}
    for f in sorted((source / "rafistruct").rglob("*")):
        name = f.relative_to(source).as_posix()
        if f.suffix == ".py" and not DESKTOP.search(f.read_text(encoding="utf-8")) or f.name in PUBLIC_TABLES:
            out[name] = f.read_bytes()
    pynite = importlib.metadata.distribution("PyNiteFEA")
    files = {str(f).replace("\\", "/"): Path(pynite.locate_file(f)) for f in pynite.files or ()}
    # the other modules of PyNite need matplotlib, 10 MB that RafiStruct does not use
    out["Pynite/__init__.py"] = b'"""Only Quad3D of PyNite, unchanged. The rest is not needed in the browser."""\n'
    out["Pynite/Quad3D.py"] = files["Pynite/Quad3D.py"].read_bytes()
    out["Pynite/LICENSE"] = next(p for n, p in files.items() if ".dist-info/" in n and "LICENSE" in n.upper()).read_bytes()
    out["LICENSE"] = (ROOT / "LICENSE").read_bytes()
    out["engine.py"] = (HERE / "engine.py").read_bytes()
    return out


def write_program(path: Path) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in program_files().items():
            z.writestr(name, content)


def write_samples(folder: Path) -> dict:
    """{file: title}: the models of examples/ and the sample building, as files that the program opens."""
    from building import building

    folder.mkdir()
    out = {}
    for script, title in SAMPLES.items():
        model = runpy.run_path(str(ROOT / "examples" / f"{script}.py"))["m"]
        model.units = "kN-m"                # stated at the top of each script
        model.save(str(folder / f"{script}.scm"))
        out[f"{script}.scm"] = title
    building().save(str(folder / "building.scm"))
    return {**out, "building.scm": "Five-storey building"}


def write_libraries(folder: Path, packages: Optional[Path]) -> None:
    folder.mkdir()
    for name in CORE:
        shutil.copy(PYODIDE / name, folder)
    lock = json.loads((PYODIDE / "pyodide-lock.json").read_text(encoding="utf-8"))["packages"]
    server = SERVER.format(version=json.loads((PYODIDE / "package.json").read_text(encoding="utf-8"))["version"])
    for name in LIBRARIES:
        file = lock[name]["file_name"]
        data = (packages / file).read_bytes() if packages else urllib.request.urlopen(server + file).read()
        if hashlib.sha256(data).hexdigest() != lock[name]["sha256"]:
            raise SystemExit(f"{file}: not the expected file (SHA-256 differs)")
        (folder / file).write_bytes(data)


def build(out: Path, packages: Optional[Path] = None) -> Path:
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("npm was not found: install Node.js 20 or newer")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    if not PYODIDE.is_dir():
        subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=HERE, check=True)
    out.mkdir(parents=True, exist_ok=True)
    write_libraries(out / "pyodide", packages)
    write_program(out / "rafistruct.zip")
    options = "".join(f'<option value="{html.escape(f)}">{html.escape(t)}</option>' for f, t in write_samples(out / "samples").items())
    page = (HERE / "index.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(page.replace("<!-- samples -->", options), encoding="utf-8")
    for name in PAGE:
        shutil.copy(HERE / name, out)
    shutil.copy(ROOT / "src" / "rafistruct" / "gui" / "logo" / "rafistruct-256.png", out / "logo.png")
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy(ROOT / name, out)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the web version")
    parser.add_argument("out", type=Path, nargs="?", default=ROOT / "dist" / "web")
    parser.add_argument("--packages", type=Path)
    args = parser.parse_args()
    folder = build(args.out.resolve(), args.packages)
    print(f"{folder}: {sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()) / 1e6:.1f} MB")
