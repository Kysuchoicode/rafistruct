"""Define > Grid names a coordinate that cannot be read; before, the line was dropped in silence."""
import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)

from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from rafistruct.gui import dialogs as D  # noqa: E402
from rafistruct.gui.document import Grid  # noqa: E402


@pytest.mark.parametrize("name, text, good", [("D", "9,5", True), ("", "", True), ("D", "", False), ("D", "9.5m", False), ("D", "nan", False)])
def test_grid_lines_are_not_dropped_in_silence(monkeypatch, name, text, good):
    QApplication.instance() or QApplication([])
    said = []
    monkeypatch.setattr(D, "warn", lambda parent, t: said.append(t))
    d = D.GridDialog("m", Grid.from_spacing(2, 3.0, 1, 4.0, 1, 3.0))
    t = d.tables["x"]
    d._add_row(t, name, 0.0)
    t.item(t.rowCount() - 1, 1).setText(text)
    d.accept()
    assert (d.result() == QDialog.Accepted) == good and bool(said) != good
    if good:
        assert d.grid().x == [0.0, 3.0, 6.0] + ([9.5] if text else [])
    else:
        assert "Grid X, row 4" in said[0] and text in said[0]
