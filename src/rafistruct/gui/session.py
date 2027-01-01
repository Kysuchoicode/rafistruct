"""Automatic save, recovery after a crash, list of recent files (no Qt here)."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence

from ..model import write_json
from .document import Document

FOLDER_VARIABLE = "RAFISTRUCT_RECOVERY"  # environment variable that replaces the default folder
MAX_RECENT = 10


def recovery_folder() -> str:
    return os.environ.get(FOLDER_VARIABLE) or os.path.join(os.path.expanduser("~"), "rafistruct", "recovery")


@dataclass
class Recovery:
    """One model left by a program that did not close normally."""

    file: str
    path: Optional[str]  # file the model was opened from or last saved to
    name: str
    saved: float  # time of the automatic save, seconds since 1970
    file_time: Optional[float] = None  # time stamp of the model file at the automatic save; None: no such file, or an older version

    @property
    def title(self) -> str:
        return self.path or f"{self.name} (never saved)"

    @property
    def file_is_newer(self) -> bool:
        """The model file was written after the automatic save, for example by another window."""
        # Compare two time stamps of the same file: the clock of Python on Windows can be some milliseconds behind that of the files
        before = self.saved if self.file_time is None else self.file_time
        return bool(self.path) and os.path.exists(self.path) and os.path.getmtime(self.path) > before

    def open(self) -> Document:
        """The recovered model, marked as changed: the user's own file is written only when the user saves."""
        doc = Document.open(self.file)
        doc.path = self.path
        doc.dirty = True
        return doc


class AutoSave:
    """Writes the open model to a recovery file while it has unsaved changes. The user's file is never touched."""

    def __init__(self, folder: Optional[str] = None):
        self.folder = folder or recovery_folder()
        os.makedirs(self.folder, exist_ok=True)
        self.stem = uuid.uuid4().hex
        self.file = os.path.join(self.folder, self.stem + ".scm")
        self.lock_file = lock_of(self.file)
        self._changed = False

    def changed(self) -> None:
        """The model was changed since the last write."""
        self._changed = True

    def write(self, doc: Document) -> bool:
        """Write the recovery file if there is something new to protect. True if it was written."""
        if not doc.dirty:
            self.clear()
            return False
        if not self._changed:
            return False
        d = doc.file_data()
        path = os.path.abspath(doc.path) if doc.path else None
        d["recovery"] = {"path": path, "saved": time.time(),
                         "file_time": os.path.getmtime(path) if path and os.path.exists(path) else None}
        write_json(self.file, d, indent=None)
        self._changed = False
        return True

    def clear(self) -> None:
        """Nothing to recover any more: the model was saved, or its changes were discarded by the user."""
        self._changed = False
        if os.path.exists(self.file):
            os.remove(self.file)


def lock_of(file: str) -> str:
    return os.path.splitext(file)[0] + ".lock"


def left_behind(folder: str, in_use: Callable[[str], bool]) -> List[Recovery]:
    """Recovery files of programs that no longer run, newest first. in_use(lock file): its program is running.

    A file that cannot be read is left alone and not listed."""
    out = []
    for n in os.listdir(folder) if os.path.isdir(folder) else []:
        file = os.path.join(folder, n)
        if not n.endswith(".scm") or in_use(lock_of(file)):
            continue
        try:
            with open(file, encoding="utf-8") as fh:
                d = json.load(fh)
            r = d["recovery"]
            time_stamp = r.get("file_time")
            out.append(Recovery(file, r["path"], str(d.get("name", "")), float(r["saved"]),
                                None if time_stamp is None else float(time_stamp)))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(out, key=lambda r: -r.saved)


# --- recent files ------------------------------------------------------------------------------------------------
def _key(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def add_recent(files: Sequence[str], path: str) -> List[str]:
    """The list with `path` first, each file once, at most MAX_RECENT files."""
    return ([os.path.abspath(path)] + [f for f in files if _key(f) != _key(path)])[:MAX_RECENT]


def remove_recent(files: Sequence[str], path: str) -> List[str]:
    return [f for f in files if _key(f) != _key(path)]
