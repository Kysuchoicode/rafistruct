"""Help > About names the copyright holder of the licence."""
from pathlib import Path

import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from rafistruct.gui import main_window  # noqa: E402


def test_about_has_the_copyright_line_of_the_licence(monkeypatch):
    QApplication.instance() or QApplication([])
    line = next(t for t in Path(__file__).parents[1].joinpath("LICENSE").read_text(encoding="utf-8").splitlines()
                if t.startswith("Copyright"))
    shown = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: shown.append(box.text()))
    main_window.MainWindow.about(None)
    assert line in shown[0]
