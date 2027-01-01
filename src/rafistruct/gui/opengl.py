"""OpenGL of this computer. Without version 3.2 VTK ends the program with an access violation and no message (ROADMAP 10.4)."""
from __future__ import annotations

from typing import Optional, Tuple

NEEDED = (3, 2)


def version() -> Optional[Tuple[int, int]]:
    """Version the graphics driver gives, None without any OpenGL. Needs a QApplication."""
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext, QSurfaceFormat

    wanted = QSurfaceFormat()
    wanted.setVersion(*NEEDED)
    wanted.setProfile(QSurfaceFormat.CoreProfile)       # the context VTK asks for
    context = QOpenGLContext()
    context.setFormat(wanted)
    if not context.create():
        return None
    surface = QOffscreenSurface()
    surface.setFormat(context.format())
    surface.create()
    if not context.makeCurrent(surface):
        return None
    found = context.format().majorVersion(), context.format().minorVersion()
    context.doneCurrent()
    return found


def problem() -> Optional[str]:
    """Message for the user when the 3D views cannot work, else None."""
    from PySide6.QtWidgets import QApplication

    from .. import APP_NAME

    if QApplication.platformName() in ("offscreen", "minimal"):     # these have no OpenGL to ask
        return None
    found = version()
    if found is not None and found >= NEEDED:
        return None
    has = "no OpenGL" if found is None else "only OpenGL {}.{}".format(*found)
    return (f"{APP_NAME} needs a graphics driver with OpenGL {NEEDED[0]}.{NEEDED[1]} or newer. This computer offers {has}.\n\n"
            "Install the newest driver from the manufacturer of the graphics card (Intel, NVIDIA or AMD). "
            "In a remote desktop session or a virtual machine, start the program on the computer itself.")
