"""File format version, automatic save and recovery, recent files (ROADMAP 12.4)."""
import json
import os

import pytest

from rafistruct import Model
from rafistruct.gui import session, templates
from rafistruct.gui.document import Document
from rafistruct.model import FILE_FORMAT


@pytest.fixture
def doc():
    d = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6)
    d.dirty = False
    return d


def _change(doc, saver=None):
    with doc.edit("load"):
        doc.model.add_nodal_load("DEAD", next(iter(doc.model.nodes)), FX=1.0)
    if saver:
        saver.changed()


def test_newer_file_format_is_refused(doc, tmp_path):
    path = tmp_path / "m.scm"
    doc.save(str(path))
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["format"] == FILE_FORMAT
    d["format"] = FILE_FORMAT + 1
    path.write_text(json.dumps(d), encoding="utf-8")
    for reader in (Model.load, Document.open):
        with pytest.raises(ValueError, match=f"newer version of RafiStruct .file format {FILE_FORMAT + 1}"):
            reader(str(path))
    d["format"] = "one"
    with pytest.raises(ValueError, match="invalid format version 'one'"):
        Model.from_dict(d)


def test_file_without_format_version_opens(doc, tmp_path):
    path = tmp_path / "old.scm"
    d = doc.file_data()
    del d["format"]
    path.write_text(json.dumps(d), encoding="utf-8")
    assert Document.open(str(path)).model.to_dict() == doc.model.to_dict()


def test_unsaved_changes_are_recovered_and_the_file_is_not_touched(doc, tmp_path):
    path = tmp_path / "m.scm"
    doc.save(str(path))
    on_disk = path.read_bytes()
    saver = session.AutoSave(str(tmp_path / "recovery"))
    _change(doc, saver)
    assert saver.write(doc) and not saver.write(doc)  # the second time there is nothing new
    assert path.read_bytes() == on_disk and doc.dirty
    # the program stops here; the next one finds the file
    [r] = session.left_behind(saver.folder, lambda lock: False)
    assert r.path == str(path) and not r.file_is_newer
    back = r.open()
    assert back.model.to_dict() == doc.model.to_dict() and back.grid.to_dict() == doc.grid.to_dict()
    assert back.dirty and back.path == str(path) and path.read_bytes() == on_disk
    os.utime(path, (r.saved + 60, r.saved + 60))
    assert r.file_is_newer


def test_a_clock_behind_the_file_does_not_make_the_file_newer(doc, tmp_path, monkeypatch):
    """time.time() of Python 3.12 on Windows moves in steps of about 16 ms, the time stamps of files do not."""
    path = tmp_path / "m.scm"
    doc.save(str(path))
    at = os.path.getmtime(path)
    saver = session.AutoSave(str(tmp_path / "recovery"))
    _change(doc, saver)
    monkeypatch.setattr(session.time, "time", lambda: at - 0.016)
    saver.write(doc)
    [r] = session.left_behind(saver.folder, lambda lock: False)
    assert not r.file_is_newer
    os.utime(path, (at + 1, at + 1))
    assert r.file_is_newer


def test_recovery_file_of_an_older_version_compares_with_the_time_of_the_save(doc, tmp_path):
    path = tmp_path / "m.scm"
    doc.save(str(path))
    saver = session.AutoSave(str(tmp_path / "recovery"))
    _change(doc, saver)
    saver.write(doc)
    with open(saver.file, encoding="utf-8") as fh:
        d = json.load(fh)
    del d["recovery"]["file_time"]
    with open(saver.file, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    [r] = session.left_behind(saver.folder, lambda lock: False)
    os.utime(path, (r.saved - 60, r.saved - 60))
    assert not r.file_is_newer
    os.utime(path, (r.saved + 60, r.saved + 60))
    assert r.file_is_newer


def test_model_never_saved_is_recovered_without_a_path(doc, tmp_path):
    saver = session.AutoSave(str(tmp_path))
    _change(doc, saver)
    saver.write(doc)
    [r] = session.left_behind(str(tmp_path), lambda lock: False)
    assert r.path is None and "never saved" in r.title and r.open().path is None


def test_nothing_is_left_after_saving(doc, tmp_path):
    saver = session.AutoSave(str(tmp_path / "recovery"))
    _change(doc, saver)
    saver.write(doc)
    doc.save(str(tmp_path / "m.scm"))
    assert not saver.write(doc) and os.listdir(saver.folder) == []


def test_files_of_running_programs_and_damaged_files_are_left_alone(doc, tmp_path):
    savers = [session.AutoSave(str(tmp_path)) for _ in range(2)]
    for s in savers:
        _change(doc, s)
        s.write(doc)
    (tmp_path / "broken.scm").write_text("{", encoding="utf-8")
    found = session.left_behind(str(tmp_path), lambda lock: lock == savers[0].lock_file)
    assert [r.file for r in found] == [savers[1].file]
    assert (tmp_path / "broken.scm").exists() and os.path.exists(savers[0].file)


def test_recent_files_are_listed_once_newest_first(tmp_path):
    files = []
    for k in range(session.MAX_RECENT + 3):
        files = session.add_recent(files, str(tmp_path / f"{k}.scm"))
    files = session.add_recent(files, os.path.join(str(tmp_path), ".", "9.scm"))
    names = [os.path.basename(f) for f in files]
    assert names == [f"{k}.scm" for k in (9, 12, 11, 10, 8, 7, 6, 5, 4, 3)]
    assert session.remove_recent(files, files[0]) == files[1:]
