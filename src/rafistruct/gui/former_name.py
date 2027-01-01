"""Take over the user's own data from Rafitra, the name of the software before RafiStruct (ROADMAP 10.1d).

The section tables, the automatic saves and the settings of the interface were kept under the old name. They are
copied once, the first time the program starts under the new name; the old ones stay as they are.
"""
from __future__ import annotations

import os
import shutil
from typing import Callable

from .. import sections
from . import session

NAME = "Rafitra"


def _folder(name: str) -> str:
    return os.path.join(os.path.expanduser("~"), "rafitra", name)


def copy_section_tables() -> None:
    """Copy the folder of the user's section tables, unless there is one under the new name."""
    old, new = _folder("sections"), sections.user_folder()
    if os.path.isdir(old) and not os.path.exists(new):
        part = new + ".part"      # an interrupted copy must not look like a complete one
        shutil.rmtree(part, ignore_errors=True)
        shutil.copytree(old, part)
        os.rename(part, new)


def copy_recovery_files(in_use: Callable[[str], bool]) -> None:
    """Copy the models left by a program that did not close normally. Call it before the automatic save starts, which
    makes the new folder. in_use(lock file): the program of that file is running."""
    old, new = _folder("recovery"), session.recovery_folder()
    if not os.path.isdir(old) or os.path.exists(new):
        return
    files = [r.file for r in session.left_behind(old, in_use)]
    os.makedirs(new)
    for file in files:
        shutil.copy2(file, new)


def copy_settings(settings) -> None:
    """Copy the settings (recent files, units, preferences, page) into ``settings`` while it is empty."""
    from PySide6.QtCore import QSettings
    old = QSettings(settings.format(), settings.scope(), NAME, NAME)
    for s in (old, settings):
        s.setFallbacksEnabled(False)
    if not settings.allKeys():
        for key in old.allKeys():
            settings.setValue(key, old.value(key))
