"""What the user sees after wrong input or an error in a dialog."""
import math
import sys

import pytest

pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)

from PySide6.QtWidgets import QApplication, QDialog, QWidget  # noqa: E402

from rafistruct.gui import checks as CH  # noqa: E402
from rafistruct.gui import design_data as DD  # noqa: E402
from rafistruct.gui import dialogs as D  # noqa: E402
from rafistruct.gui.document import Document, EditCancelled  # noqa: E402
from rafistruct.gui.errors import ErrorBox  # noqa: E402
from rafistruct.model import Material, Model  # noqa: E402


@pytest.fixture(autouse=True)
def app():
    return QApplication.instance() or QApplication([])


def document() -> Document:
    m = Model("m", units="N-mm")
    m.add_material(Material("c", 30000.0))
    m.add_shell_section("slab", "c", 200.0)
    m.add_load_case("G", 1.0)
    m.add_load_case("Q", analysis="nonlinear_static")
    m.add_load_case("W", analysis="nonlinear_static")
    m.add_load_case("N", analysis="nonlinear_static", initial_case="Q")
    m.add_combination("C", {"G": 1.1, "Q": 1.2, "W": 1.3})
    m.set_mass_source(True, {"Q": 0.3})
    return Document(m)


def window(doc: Document) -> QWidget:
    """Stands for the main window: the dialogs take the document from it."""
    w = QWidget()
    w.doc = doc
    return w


def raised(exc):
    try:
        raise exc
    except type(exc):
        return sys.exc_info()


def test_two_load_cases_swap_their_names():
    doc = document()
    q, w = doc.model.load_cases["Q"], doc.model.load_cases["W"]
    doc.not_run = {"Q"}
    main = window(doc)
    d = D.LoadCasesDialog(main)
    d.table.item(1, 0).setText("W")
    d.table.item(2, 0).setText("Q")
    d.accept()
    m = doc.model
    assert d.result() == QDialog.Accepted
    assert m.load_cases["W"] is q and m.load_cases["Q"] is w and (q.name, w.name) == ("W", "Q")
    assert list(m.load_cases) == ["G", "W", "Q", "N"]
    assert m.combinations["C"].factors == {"G": 1.1, "W": 1.2, "Q": 1.3}
    assert m.load_cases["N"].initial_case == "W" and m.mass_source.loads == {"W": 0.3} and doc.not_run == {"W"}


def test_names_move_along_a_chain():
    doc = document()
    main = window(doc)
    d = D.LoadCasesDialog(main)
    for row, name in ((1, "W"), (2, "N"), (3, "last")):
        d.table.item(row, 0).setText(name)
    d.accept()
    assert list(doc.model.load_cases) == ["G", "W", "N", "last"] and doc.model.load_cases["last"].initial_case == "W"
    assert doc.model.combinations["C"].factors == {"G": 1.1, "W": 1.2, "N": 1.3}


def test_shell_section_is_described_in_the_units_of_the_model():
    main = window(document())
    assert "Thickness: 200 mm" in D.ShellSectionsDialog(main).describe("slab")


@pytest.mark.parametrize("text", ["nan", "inf", "-inf", "1e400"])
def test_number_fields_refuse_what_is_not_a_number(text):
    with pytest.raises(ValueError, match="finite"):
        DD.parse_number(text)
    assert DD.parse_number("2,5") == 2.5


def test_check_model_names_the_impossible_material():
    doc = document()
    m = doc.model
    for n, x, y in (("a", 0, 0), ("b", 1000, 0), ("c", 1000, 1000), ("d", 0, 1000)):
        m.add_node(n, x, y, 0, restraint=(True,) * 6)
    m.add_shell("S", ["a", "b", "c", "d"], "slab")
    m.materials["c"].nu = 0.7
    found = [x for x in CH.find_problems(doc) if x.kind == CH.ERROR]
    assert [x.objects for x in found] == [(("shell", "S"),)] and "Material 'c': Poisson's ratio" in found[0].text
    m.materials["c"].nu = math.nan
    assert "nu is not a finite number" in str(CH.run(doc))


def test_error_in_a_dialog_is_shown(monkeypatch):
    said, before = [], []
    hook = ErrorBox(lambda *a: before.append(a))
    monkeypatch.setattr(hook, "show", lambda text, details: said.append((text, details)))
    error = raised(KeyError("Q"))
    hook(*error)
    assert "KeyError: 'Q'" in said[0][0] and "test_gui_errors.py" in said[0][1]
    hook(*error)                                        # the same one at once, as from a repaint: no second box
    assert len(said) == 1 and len(before) == 2
    hook.closed -= 2 * hook.QUIET
    hook(*error)
    assert len(said) == 2
    hook(*raised(EditCancelled("The model is locked")))
    assert len(said) == 2 and len(before) == 3


def test_error_while_the_box_is_open_does_not_open_another(monkeypatch):
    said = []
    hook = ErrorBox(lambda *a: None)

    def show(text, details):
        said.append(text)
        hook(*raised(ValueError("second")))
    monkeypatch.setattr(hook, "show", show)
    hook(*raised(ValueError("first")))
    assert len(said) == 1 and "first" in said[0]
