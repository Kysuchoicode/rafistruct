"""Windows packages (ROADMAP 10.4): the parts of packaging/windows/build.py that run on every system."""
import importlib.util
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from rafistruct import Analysis, Model

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("windows_build", ROOT / "packaging" / "windows" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_manufacturer_table_stops_the_build(tmp_path):
    data = tmp_path / "rafistruct" / "sections" / "data"
    data.mkdir(parents=True)
    (data / "summary_h_sections.csv").touch()
    build.check_tables(tmp_path)
    (data / "aisc_v14_1.csv").touch()
    with pytest.raises(SystemExit, match="must not be published: aisc_v14_1.csv"):
        build.check_tables(tmp_path)


@pytest.mark.parametrize("name", ["Qt6VirtualKeyboard.dll", "Qt6DataVisualization.dll", "Qt6Charts.dll", "libQt6Graphs.so.6"])
def test_qt_library_under_the_gpl_stops_the_build(tmp_path, name):
    for allowed in ("Qt6Core.dll", "Qt6Widgets.dll", "libQt6XcbQpa.so.6"):
        (tmp_path / allowed).touch()
    build.check_qt(tmp_path)
    (tmp_path / name).touch()
    with pytest.raises(SystemExit, match="Check their licence first"):
        build.check_qt(tmp_path)


@pytest.mark.parametrize("name", ["vtknewlib-9.7.3.dll", "libvtknewlib.so"])
def test_library_inside_vtk_without_licence_text_stops_the_build(tmp_path, name):
    for known in ("vtkhdf5_hl-9.7.3.dll", "vtkCommonCore-9.7.3.dll", "vtkDICOMParser-9.7.3.dll", "viskores_cont-9.7.3.dll",
                  "openxr_loader-47d2.dll", "libvtkgl2ps.so", "libviskores_filter_flow.so"):
        (tmp_path / known).touch()
    build.check_vtk(tmp_path)
    (tmp_path / name).touch()
    with pytest.raises(SystemExit, match="licenses/VTK: newlib"):
        build.check_vtk(tmp_path)


def test_only_python_and_windows_are_on_the_path_of_the_build(monkeypatch):
    if sys.platform != "win32":
        monkeypatch.setattr(build.sys, "platform", "win32")
        monkeypatch.setenv("SystemRoot", "/windows")
    monkeypatch.setenv("PATH", "/another/program")
    path = build.environment()["PATH"].split(os.pathsep)
    roots = [Path(p) for p in (sys.prefix, sys.base_prefix, os.environ["SystemRoot"])]
    assert len(path) == 5 and all(any(r == Path(p) or r in Path(p).parents for r in roots) for p in path)


def test_package_without_licence_text_stops_the_build():
    build.check_packages(["json", "numpy", "scipy"], {"numpy", "scipy"})
    with pytest.raises(SystemExit, match="without a licence text: scipy, unknown_package"):
        build.check_packages(["json", "numpy", "scipy", "unknown_package"], {"numpy"})


def test_example_models_open_and_are_in_equilibrium(tmp_path):
    files = build.write_examples(tmp_path / "examples")
    assert [f.name for f in files] == ["frame_3d_two_storey.scm", "slab_on_beams.scm"]
    for f in files:
        m = Model.load(str(f))
        assert m.units == "kN-m"
        a = Analysis(m).run()
        for case in m.load_cases:
            load = a.total_load(case)
            assert np.abs(load + a.base_reaction(case)[:3]).max() <= 1e-9 * np.abs(load).max()


def test_store_manifest_holds_the_values_of_partner_center():
    text = build.store_manifest("1234Name.RafiStruct", "CN=AB-12", 'A & "B"', "1.0.0", "Tagline")
    ns = {"a": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}
    root = ET.fromstring(text)
    identity = root.find("a:Identity", ns)
    assert (identity.get("Name"), identity.get("Publisher"), identity.get("Version")) == ("1234Name.RafiStruct", "CN=AB-12", "1.0.0.0")
    assert root.find("a:Properties/a:PublisherDisplayName", ns).text == 'A & "B"'
    assert "{" not in text


@pytest.mark.parametrize("name", ["[Content_Types].xml", "AppxBlockMap.xml", "AppxSignature.p7x"])
def test_file_name_reserved_by_msix_stops_the_build(tmp_path, name):
    (tmp_path / "_internal").mkdir()
    build.check_msix_names(tmp_path)
    (tmp_path / "_internal" / name).write_text("x")
    with pytest.raises(SystemExit, match="Microsoft Store"):
        build.check_msix_names(tmp_path)
