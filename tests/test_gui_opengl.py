"""Message on a computer without OpenGL 3.2 (ROADMAP 10.4). The driver's answer is replaced: the limit is the one of VTK 9."""
import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from rafistruct import gui  # noqa: E402
from rafistruct.gui import main_window, opengl  # noqa: E402


@pytest.fixture
def screen(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(QApplication, "platformName", staticmethod(lambda: "windows"))
    return app


@pytest.mark.parametrize("found, text", [((1, 1), "only OpenGL 1.1"), ((3, 1), "only OpenGL 3.1"), (None, "no OpenGL")])
def test_old_driver_is_explained(screen, monkeypatch, found, text):
    monkeypatch.setattr(opengl, "version", lambda: found)
    assert text in opengl.problem() and "OpenGL 3.2 or newer" in opengl.problem()


@pytest.mark.parametrize("found", [(3, 2), (3, 3), (4, 0), (4, 6)])
def test_new_driver_gives_no_message(screen, monkeypatch, found):
    monkeypatch.setattr(opengl, "version", lambda: found)
    assert opengl.problem() is None


def test_program_stops_with_the_message_before_the_window(screen, monkeypatch):
    shown = []
    monkeypatch.setattr(opengl, "version", lambda: (1, 1))
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a: shown.append(a[2])))
    monkeypatch.setattr(main_window, "MainWindow", lambda: pytest.fail("the window was made"))
    monkeypatch.setattr("sys.excepthook", None)     # main() replaces it
    assert gui.main(["rafistruct-gui"]) == 1
    assert "only OpenGL 1.1" in shown[0]
