"""Build the Windows installer (.exe) and the package for the Microsoft Store (.msix). ROADMAP 10.4.

    python -m pip install .[gui] pyinstaller==6.22.3
    python packaging/windows/build.py [--out dist] [--store Name "CN=..." "Publisher display name"]

Run it on Windows in a copy made with tools/export_public.py: it refuses to run where the manufacturer section
tables are. The program is installed in this Python as a normal package, not with -e. Inno Setup and makeappx are
downloaded into the output folder and checked, nothing is installed. Without --store no .msix is made; its three
values are in Partner Center > Product identity.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import os
import re
import runpy
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NUGET = "https://api.nuget.org/v3-flatcontainer"
TOOLS = {
    "ISCC.exe": (f"{NUGET}/tools.innosetup/6.7.3/tools.innosetup.6.7.3.nupkg",
                 "f780898e402ff80612cc8d9fcb8c6e02932bd1cb4c900ffdaa31f9341cfb49f4"),
    "x64/makeappx.exe": (f"{NUGET}/microsoft.windows.sdk.buildtools/10.0.28000.3231/microsoft.windows.sdk.buildtools.10.0.28000.3231.nupkg",
                         "8a4264ae5b6294fbe74718f954fe276a5ee88c0df2b2483a6e5f53ce2be963d0"),
}
# the only section table that may be published (THIRD_PARTY_NOTICES.md)
PUBLIC_TABLES = {"summary_h_sections.csv"}
# Qt libraries used by the program or by the plugins PyInstaller adds, all under the LGPL. Others, such as Graphs and Virtual
# Keyboard, are under the GPL: https://doc.qt.io/qt-6/licensing.html
QT_LGPL = {"Core", "Gui", "Widgets", "Network", "PrintSupport", "Svg", "OpenGL", "OpenGLWidgets", "DBus", "Test"}
QT_LINUX = ("Xcb", "Egl", "WaylandClient", "WlShell")
QT = ("pyside6", "shiboken6")       # see licenses/Qt-PySide6.txt


def check_tables(folder: Path) -> None:
    """SystemExit if a section table that must not be published is in the folder."""
    private = sorted(f.name for f in folder.rglob("sections/data/*") if f.is_file() and f.name not in PUBLIC_TABLES)
    if private:
        raise SystemExit(f"these section tables must not be published: {', '.join(private)}. Build in a copy made with tools/export_public.py")


def check_msix_names(folder: Path) -> None:
    """SystemExit if a file has a name that a .msix keeps for itself: makeappx refuses it (error 0x8007007b)."""
    reserved = {"[content_types].xml", "appxblockmap.xml", "appxsignature.p7x"}
    found = sorted(str(f.relative_to(folder)) for f in folder.rglob("*") if f.name.lower() in reserved)
    if found:
        raise SystemExit(f"names that a Microsoft Store package cannot hold: {', '.join(found)}")


def check_qt(folder: Path) -> None:
    """SystemExit if a Qt library is in the folder that is not known to be under the LGPL."""
    names = {m.group(1) for f in folder.rglob("*") if (m := re.match(r"(?:lib)?Qt6(\w+)\.(?:dll|so)", f.name))}
    unknown = sorted(n for n in names if n not in QT_LGPL and not n.startswith(QT_LINUX))
    if unknown:
        raise SystemExit(f"Qt libraries that are not in the list QT_LGPL: {', '.join(unknown)}. Check their licence first")


def check_vtk(folder: Path) -> None:
    """SystemExit if a library inside VTK has no text in licenses/VTK. The own libraries of VTK begin with a capital letter."""
    names = {m.group(1) for f in folder.rglob("*")
             if (m := re.match(r"(?:lib)?(?:vtk)?((?<=vtk)(?:[a-z]\w*|DICOMParser)|openxr_loader|viskores)\w*(?:-[\w.]+)?\.(?:dll|so)", f.name))}
    texts = {f.stem for f in (HERE / "licenses" / "VTK").glob("*.txt")} | {"x11"}      # x11: own code of VTK on Linux
    unknown = sorted(n for n in names if n.removesuffix("_hl") not in texts)
    if unknown:
        raise SystemExit(f"libraries of VTK without a text in licenses/VTK: {', '.join(unknown)}")


def check_packages(names, licensed) -> None:
    """SystemExit if a bundled Python package belongs to no distribution whose licence text is written."""
    owners = metadata.packages_distributions()
    # _pyi_...: start code of PyInstaller, its licence allows it in any program; _sysconfigdata...: part of Python on Linux
    unknown = [n for n in names if n not in sys.stdlib_module_names and not n.startswith(("_pyi_", "_sysconfigdata_"))
               and not {re.sub(r"[-_.]+", "-", d).lower() for d in owners.get(n, [])} & set(licensed)]
    if unknown:
        raise SystemExit(f"bundled without a licence text: {', '.join(unknown)}")


def distributions(name: str, extras=("gui",)) -> dict:
    """The installed package and everything it needs, by normalised name."""
    from packaging.requirements import Requirement

    found, waiting = {}, [(name, tuple(extras))]
    while waiting:
        name, extras = waiting.pop()
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in found:
            continue
        found[key] = dist = metadata.distribution(name)
        for text in dist.requires or []:
            need = Requirement(text)
            if need.marker is None or any(need.marker.evaluate({"extra": e}) for e in ("", *extras)):
                waiting.append((need.name, tuple(need.extras)))
    return found


def write_licences(folder: Path) -> None:
    """Licence text of every bundled library; SystemExit if one has none."""
    shutil.copytree(HERE / "licenses", folder)
    missing, versions = [], [f"Python {sys.version.split()[0]}"]
    for key, dist in sorted(distributions("rafistruct").items()):
        versions.append(f"{dist.metadata['Name']} {dist.version}")
        if key.startswith(QT):
            continue        # they ship only the text of the commercial licence, which is not the one used
        texts = [f for f in dist.files or [] if ".dist-info" in f.parts[0] and re.search(r"licen[cs]e|copying|notice", f.name, re.I)]
        for f in texts:
            target = folder / key / Path(*f.parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(dist.locate_file(f), target)
        if not texts:
            missing.append(key)
    if missing:
        raise SystemExit(f"no licence text found for: {', '.join(missing)}")
    python = next((p for p in (Path(sys.base_prefix, "LICENSE.txt"), Path(sys.base_prefix, "LICENSE")) if p.is_file()), None)
    if python is None and sys.platform == "win32":
        raise SystemExit(f"no licence text of Python in {sys.base_prefix}")
    if python is not None:
        shutil.copy(python, folder / "Python.txt")
    (folder / "versions.txt").write_text("\n".join(versions) + "\n", encoding="utf-8")


def write_examples(folder: Path) -> list:
    """The models of examples/ as files that the program opens."""
    folder.mkdir(parents=True)
    out = []
    for script in sorted((ROOT / "examples").glob("*.py")):
        model = runpy.run_path(str(script))["m"]
        model.units = "kN-m"            # stated at the top of each script
        out.append(folder / f"{script.stem}.scm")
        model.save(str(out[-1]))
    return out


def tool(name: str, folder: Path) -> Path:
    url, sha256 = TOOLS[name]
    target = folder / url.rsplit("/", 1)[1].removesuffix(".nupkg")
    if not target.is_dir():
        data = urllib.request.urlopen(url).read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise SystemExit(f"{url}: the file is not the expected one (SHA-256 differs)")
        folder.mkdir(parents=True, exist_ok=True)
        package = target.with_suffix(".zip")
        package.write_bytes(data)
        with zipfile.ZipFile(package) as z:
            z.extractall(target)
    return next(f for f in target.rglob(Path(name).name) if f.as_posix().endswith(name))


def environment() -> dict:
    """PyInstaller also looks for libraries on the PATH: leave only Python and Windows on it."""
    env = dict(os.environ)
    if sys.platform == "win32":
        windows = Path(os.environ["SystemRoot"])     # the names in env are in capital letters
        env["PATH"] = os.pathsep.join(map(str, (sys.prefix, Path(sys.prefix, "Scripts"), sys.base_prefix, windows / "System32", windows)))
    return env


def build_program(out: Path) -> Path:
    import rafistruct

    if ROOT in Path(rafistruct.__file__).resolve().parents and "site-packages" not in rafistruct.__file__:
        raise SystemExit("rafistruct is installed with -e: install it with `python -m pip install .[gui]`")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--distpath", str(out), "--workpath", str(out / "work"),
                    str(HERE / "rafistruct.spec")], check=True, env=environment())
    program = out / "RafiStruct"
    check_tables(program)
    check_msix_names(program)
    check_qt(program)
    check_vtk(program)
    check_packages((out / "work" / "rafistruct" / "packages.txt").read_text(encoding="utf-8").split(), distributions("rafistruct"))
    write_licences(program / "licenses")
    write_examples(program / "examples")
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy(ROOT / name, program)
    return program


def smoke_test(program: Path) -> None:
    """The packaged program analyses both examples. It has no console, so its output is read through pipes."""
    exe = next(f for f in (program / "RafiStruct.exe", program / "RafiStruct") if f.is_file())
    for model in sorted((program / "examples").glob("*.scm")):
        r = subprocess.run([str(exe), "--smoke-test", str(model)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=600)
        print(r.stdout + r.stderr, flush=True)
        if r.returncode or "smoke test passed" not in r.stdout:
            raise SystemExit(f"smoke test of the packaged program failed: {model.name}, exit code {r.returncode}")


def build_installer(program: Path, version: str, out: Path) -> Path:
    subprocess.run([str(tool("ISCC.exe", out / "tools")), "/Qp", f"/DVersion={version}", f"/DProgram={program}", f"/DRoot={ROOT}",
                    f"/DOut={out}", str(HERE / "rafistruct.iss")], check=True)
    return out / f"rafistruct-{version}-setup.exe"


def store_manifest(name: str, publisher: str, publisher_display: str, version: str, tagline: str) -> str:
    values = {"name": name, "publisher": publisher, "publisher_display": publisher_display, "version": version, "tagline": tagline}
    text = (HERE / "AppxManifest.xml").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(f"{{{key}}}", escape(value, {'"': "&quot;"}))
    return text


def build_msix(program: Path, version: str, out: Path, store) -> Path:
    from PIL import Image

    from rafistruct import TAGLINE

    folder = out / "msix"
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(program, folder)
    (folder / "AppxManifest.xml").write_text(store_manifest(*store, version, TAGLINE), encoding="utf-8")
    (folder / "Assets").mkdir()
    logo = Image.open(ROOT / "src/rafistruct/gui/logo/rafistruct-256.png").convert("RGBA")
    for name, size in (("StoreLogo", 50), ("Square150x150Logo", 150), ("Square44x44Logo", 44)):
        logo.resize((size, size), Image.LANCZOS).save(folder / "Assets" / f"{name}.png")
    package = out / f"rafistruct-{version}.msix"
    subprocess.run([str(tool("x64/makeappx.exe", out / "tools")), "pack", "/o", "/d", str(folder), "/p", str(package)],
                   check=True, stdout=subprocess.DEVNULL)
    return package


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Windows packages of RafiStruct")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--store", nargs=3, metavar=("NAME", "PUBLISHER", "DISPLAY_NAME"))
    args = parser.parse_args()
    check_tables(ROOT / "src")
    from rafistruct import __version__

    out = args.out.resolve()
    program = build_program(out)
    smoke_test(program)
    if sys.platform != "win32":
        print(f"{program}\nThe installer and the .msix are made on Windows only")
        return
    packages = [build_installer(program, __version__, out)]
    if args.store:
        packages.append(build_msix(program, __version__, out, args.store))
    for f in packages:
        print(f"{f}\n  {f.stat().st_size / 1e6:.1f} MB, SHA-256 {hashlib.sha256(f.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
