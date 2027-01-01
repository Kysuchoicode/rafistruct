"""A window of Windows without the title bar of Windows, so that the program can fill that row itself (ROADMAP 14.3).

The window keeps the frame style of an ordinary window, therefore Windows still resizes it at the edges, moves it by its title bar,
snaps it to the sides of the screen, and shows its system menu. Two messages of Windows are answered here: how large the inside of
the window is (all of it), and what lies under the mouse (an edge, the title bar, or a button of the program)."""
from __future__ import annotations

import sys
from typing import Callable, Optional

from PySide6.QtCore import QAbstractNativeEventFilter

# results of WM_NCHITTEST
TRANSPARENT, CLIENT, CAPTION = -1, 1, 2
LEFT, RIGHT, TOP, TOP_LEFT, TOP_RIGHT, BOTTOM, BOTTOM_LEFT, BOTTOM_RIGHT = range(10, 18)
_EDGES = {(-1, -1): TOP_LEFT, (0, -1): TOP, (1, -1): TOP_RIGHT, (-1, 0): LEFT, (1, 0): RIGHT, (-1, 1): BOTTOM_LEFT,
          (0, 1): BOTTOM, (1, 1): BOTTOM_RIGHT}


def edge_at(x: float, y: float, width: float, height: float, border: float) -> Optional[int]:
    """The edge or corner of a window of width x height under a point, or None inside it."""
    side = lambda v, size: -1 if v < border else 1 if v >= size - border else 0
    return _EDGES.get((side(x, width), side(y, height)))


def inside_work_area(rect: tuple, work: tuple, hidden_taskbar: bool) -> tuple:
    """(left, top, right, bottom) of the inside of a maximised window. Windows makes it a little larger than the screen. A taskbar
    that hides itself comes back only if one row of pixels at the bottom stays free."""
    left, top = max(rect[0], work[0]), max(rect[1], work[1])
    right, bottom = min(rect[2], work[2]), min(rect[3], work[3])
    return left, top, right, bottom - 1 if hidden_taskbar else bottom


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes as W

    WM_NCCALCSIZE, WM_NCHITTEST = 0x83, 0x84
    GWL_STYLE = -16
    WS_CAPTION, WS_SYSMENU, WS_THICKFRAME, WS_MINIMIZEBOX, WS_MAXIMIZEBOX = 0xC00000, 0x80000, 0x40000, 0x20000, 0x10000
    SWP_FRAME_ONLY = 0x0020 | 0x0001 | 0x0002 | 0x0004 | 0x0010    # frame changed; keep size, place, order, focus

    class _MonitorInfo(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("monitor", W.RECT), ("work", W.RECT), ("flags", W.DWORD)]

    class _AppBar(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("hwnd", W.HWND), ("message", W.UINT), ("edge", W.UINT), ("rect", W.RECT),
                    ("param", W.LPARAM)]

    # libraries of their own: the argument types set here do not change ctypes.windll for other modules
    _user, _shell, _dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32"), ctypes.WinDLL("dwmapi")

    def _declare(function, result, *arguments):
        function.restype, function.argtypes = result, arguments
        return function

    _get_style = _declare(_user.GetWindowLongPtrW, ctypes.c_ssize_t, W.HWND, ctypes.c_int)
    _set_style = _declare(_user.SetWindowLongPtrW, ctypes.c_ssize_t, W.HWND, ctypes.c_int, ctypes.c_ssize_t)
    _set_pos = _declare(_user.SetWindowPos, W.BOOL, W.HWND, W.HWND, *[ctypes.c_int] * 4, W.UINT)
    _is_zoomed = _declare(_user.IsZoomed, W.BOOL, W.HWND)
    _ancestor = _declare(_user.GetAncestor, W.HWND, W.HWND, W.UINT)
    _to_client = _declare(_user.ScreenToClient, W.BOOL, W.HWND, ctypes.POINTER(W.POINT))
    _monitor_of = _declare(_user.MonitorFromWindow, W.HMONITOR, W.HWND, W.DWORD)
    _monitor_info = _declare(_user.GetMonitorInfoW, W.BOOL, W.HMONITOR, ctypes.POINTER(_MonitorInfo))
    _app_bar = _declare(_shell.SHAppBarMessage, ctypes.c_size_t, W.DWORD, ctypes.POINTER(_AppBar))
    _extend = _declare(_dwm.DwmExtendFrameIntoClientArea, ctypes.c_long, W.HWND, ctypes.POINTER(ctypes.c_int * 4))


class WindowFrame(QAbstractNativeEventFilter):
    """is_caption(x, y): is this point of the window, in pixels of Qt, an empty place of the title bar?"""

    BORDER = 6          # pixels of Qt: how near the edge the mouse resizes the window

    def __init__(self, window, is_caption: Callable[[int, int], bool]):
        super().__init__()
        self.window, self.is_caption, self.hwnd = window, is_caption, 0

    def attach(self) -> None:
        """For the native window that the widget has now."""
        hwnd = int(self.window.winId())
        if hwnd == self.hwnd:
            return
        self.hwnd = hwnd
        _set_style(hwnd, GWL_STYLE, _get_style(hwnd, GWL_STYLE) | WS_CAPTION | WS_SYSMENU | WS_THICKFRAME | WS_MINIMIZEBOX
                   | WS_MAXIMIZEBOX)
        _extend(hwnd, ctypes.byref((ctypes.c_int * 4)(0, 0, 1, 0)))       # one row of frame: Windows draws the shadow for it
        _set_pos(hwnd, None, 0, 0, 0, 0, SWP_FRAME_ONLY)

    def nativeEventFilter(self, kind, message):
        if self.hwnd and kind == b"windows_generic_MSG":
            m = W.MSG.from_address(int(message))
            if m.message == WM_NCCALCSIZE and m.hWnd == self.hwnd and m.wParam:
                self._fill(W.RECT.from_address(m.lParam))
                return True, 0
            if m.message == WM_NCHITTEST and (m.hWnd == self.hwnd or _ancestor(m.hWnd, 2) == self.hwnd):
                hit = self._hit(m)
                if hit is not None:
                    # a view is a window of its own inside this one: it passes the edge on to this window
                    return True, hit if m.hWnd == self.hwnd else TRANSPARENT
        return False, 0

    def _fill(self, rect) -> None:
        if not _is_zoomed(self.hwnd) or self.window.isFullScreen():
            return
        info = _MonitorInfo(size=ctypes.sizeof(_MonitorInfo))
        if _monitor_info(_monitor_of(self.hwnd, 2), ctypes.byref(info)):
            bar = _AppBar(size=ctypes.sizeof(_AppBar))
            hides = bool(_app_bar(4, ctypes.byref(bar)) & 1)
            rect.left, rect.top, rect.right, rect.bottom = inside_work_area(
                (rect.left, rect.top, rect.right, rect.bottom),
                (info.work.left, info.work.top, info.work.right, info.work.bottom), hides)

    def _hit(self, m) -> Optional[int]:
        p = W.POINT(ctypes.c_short(m.lParam & 0xFFFF).value, ctypes.c_short(m.lParam >> 16 & 0xFFFF).value)
        _to_client(self.hwnd, ctypes.byref(p))
        scale = self.window.devicePixelRatioF()
        x, y = p.x / scale, p.y / scale
        if not _is_zoomed(self.hwnd):
            edge = edge_at(x, y, self.window.width(), self.window.height(), self.BORDER)
            if edge is not None:
                return edge
        if m.hWnd != self.hwnd:
            return None
        return CAPTION if self.is_caption(int(x), int(y)) else CLIENT
