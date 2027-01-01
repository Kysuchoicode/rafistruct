"""The user's own data is taken over from Rafitra, the former name of the software (ROADMAP 10.1d)."""
import json
import os

import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
try:
    from PySide6.QtCore import QSettings
except ImportError as exc:                      # PySide6 without the system libraries of Qt
    pytest.skip(str(exc), allow_module_level=True)

from rafistruct import sections
from rafistruct.gui import former_name, session, templates


@pytest.fixture
def home(tmp_path, monkeypatch):
    for v in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(v, str(tmp_path))
    for v in ("RAFISTRUCT_SECTIONS", "RAFISTRUCT_RECOVERY"):
        monkeypatch.delenv(v, raising=False)
    return tmp_path


def test_section_tables_are_copied_once(home):
    old = home / "rafitra" / "sections"
    old.mkdir(parents=True)
    (old / "KS.csv").write_text("first", encoding="utf-8")
    former_name.copy_section_tables()
    new = home / "rafistruct" / "sections"
    assert sections.user_folder() == str(new)
    assert [p.name for p in new.parent.iterdir()] == ["sections"]
    assert (new / "KS.csv").read_text(encoding="utf-8") == "first"
    (new / "KS.csv").write_text("changed", encoding="utf-8")
    former_name.copy_section_tables()
    assert (new / "KS.csv").read_text(encoding="utf-8") == "changed"
    assert (old / "KS.csv").read_text(encoding="utf-8") == "first"


def test_recovery_files_are_copied_once_and_not_from_a_running_program(home):
    old = home / "rafitra" / "recovery"
    savers = [session.AutoSave(str(old)) for _ in range(2)]
    for s in savers:
        doc = templates.frame_2d(1, 6.0, 1, 3.5)
        with doc.edit("load"):
            doc.model.add_nodal_load("DEAD", next(iter(doc.model.nodes)), FX=1.0)
        s.changed()
        s.write(doc)
    former_name.copy_recovery_files(lambda lock: lock == savers[1].lock_file)
    new = session.recovery_folder()
    assert os.listdir(new) == [os.path.basename(savers[0].file)]
    assert json.loads((old / os.listdir(new)[0]).read_text(encoding="utf-8"))["recovery"]
    os.remove(os.path.join(new, os.listdir(new)[0]))
    former_name.copy_recovery_files(lambda lock: False)      # dealt with by the user: not offered again
    assert os.listdir(new) == []


def test_nothing_happens_without_the_old_folders(home):
    former_name.copy_section_tables()
    former_name.copy_recovery_files(lambda lock: False)
    assert list(home.iterdir()) == []


def test_settings_are_copied_into_empty_settings_only(tmp_path):
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    old = QSettings(QSettings.IniFormat, QSettings.UserScope, "Rafitra", "Rafitra")
    old.setValue("recent", ["a.scm", "b.scm"])
    old.setValue("units", "kN, mm")
    old.sync()
    new = QSettings(QSettings.IniFormat, QSettings.UserScope, "RafiStruct", "RafiStruct")
    former_name.copy_settings(new)
    assert new.value("recent") == ["a.scm", "b.scm"] and new.value("units") == "kN, mm"
    new.setValue("units", "N, mm")
    former_name.copy_settings(new)
    assert new.value("units") == "N, mm"
    assert old.value("units") == "kN, mm"
