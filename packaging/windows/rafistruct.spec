# PyInstaller configuration, started by build.py. One folder and not one file: it starts faster and lets the user replace the Qt
# libraries (LGPL).
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

# Qt Data Visualization (asked for by qtpy only) is not under the LGPL. setuptools and the others are not used.
EXCLUDED = ["PySide6.QtDataVisualization", "PySide6.QtCharts", "PySide6.QtGraphs", "PySide6.QtWebEngineCore",
            "PySide6.QtWebEngineWidgets", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtMultimedia",
            "lxml.isoschematron", "setuptools", "pkg_resources", "_distutils_hack", "tkinter", "IPython", "pytest", "PyQt5", "PyQt6"]
# PyInstaller adds every plugin of Qt. The virtual keyboard is under the GPL, and only it needs Qt Quick and Qml. The others are not
# used either: PDF pictures, OpenSSL for Qt, the software OpenGL. ucrtbase and api-ms-win belong to Windows 10 and newer.
NOT_USED = re.compile(r"Qt6?(VirtualKeyboard|DataVisualization|Quick|Qml|Pdf)|^(lib)?q(pdf|opensslbackend)\.|^opengl32sw|^d3dcompiler|"
                      r"^ucrtbase\.|^api-ms-win-", re.IGNORECASE)
# docx: python-docx opens its own template files as docx/parts/../templates, so the folder parts must exist too
DOCX = collect_data_files("docx", include_py_files=True, includes=["templates/*", "parts/__init__.py"])
a = Analysis(["start.py"], datas=collect_data_files("rafistruct") + DOCX, excludes=EXCLUDED)
a.binaries = [entry for entry in a.binaries if not NOT_USED.search(Path(entry[0]).name)]
a.datas = [entry for entry in a.datas if not NOT_USED.search(Path(entry[0]).name)]      # links to the libraries on Linux
# the unpacked copy of default.docx (also collected by the hook of PyInstaller) is not read, and its [Content_Types].xml cannot
# go into a Microsoft Store package
a.datas = [entry for entry in a.datas if "default-docx-template" not in entry[0]]
if sys.platform == "win32":
    # a library found in another program on this computer must not get into the package
    homes = [Path(p).resolve() for p in (sys.prefix, sys.base_prefix)]
    foreign = [source for _, source, _ in a.binaries if not any(h in Path(source).resolve().parents for h in homes)]
    if foreign:
        raise SystemExit("libraries that do not come from this Python: " + ", ".join(sorted(foreign)))
# build.py checks that each package has its licence text
packages = {name.split(".")[0] for name, _, _ in a.pure} | {re.split(r"[\\/.]", name)[0] for name, _, kind in a.binaries if kind == "EXTENSION"}
Path(workpath, "packages.txt").write_text("\n".join(sorted(packages)), encoding="utf-8")
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="RafiStruct", console=False,
          icon="../../src/rafistruct/gui/logo/rafistruct.ico")
COLLECT(exe, a.binaries, a.datas, name="RafiStruct", upx=False)
