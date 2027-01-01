"""Printed pages (ROADMAP 13.4): layout without Qt. References: paper sizes of ISO 216 and counting."""
import pytest

from rafistruct import Model
from rafistruct.gui.page_layout import PageSetup, column_groups, fit, paginate, title_rows
from rafistruct.model import ProjectInfo


def test_page_setup():
    assert PageSetup("A3", True).size() == (420, 297) and PageSetup("A4", False).size() == (210, 297)
    s = PageSetup("A3", False, 15, False)
    assert PageSetup.from_dict(s.to_dict()) == s
    assert PageSetup.from_dict({"paper": "A9"}) == PageSetup.from_dict(None) == PageSetup()
    with pytest.raises(ValueError, match="A9"):
        PageSetup("A9").check()


def test_picture_keeps_its_proportions():
    assert fit(200, 100, 100, 100) == (0, 25, 100, 50)
    assert fit(100, 200, 100, 100) == (25, 0, 50, 100)


def test_wide_table_repeats_its_first_column():
    assert column_groups([10, 10, 10], 30) == [[0, 1, 2]]
    assert column_groups([10, 20, 20, 20, 20], 50) == [[0, 1, 2], [0, 3, 4]]
    assert column_groups([10, 90, 20], 50) == [[0, 1], [0, 2]]


@pytest.mark.parametrize("rows", [0, 1, 7, 8, 9, 100])
def test_every_cell_is_printed_once_and_inside_the_page(rows):
    tables = [(5, [10, 10]), (rows, [10, 30, 30, 30]), (2, [10])]
    pages = paginate(tables, 80, 100, 10, 10)
    for t, (n, widths) in enumerate(tables):
        cells = [(r, c) for page in pages for p in page if p.table == t for r in range(p.first, p.last) for c in p.columns if c]
        assert sorted(cells) == [(r, c) for r in range(n) for c in range(1, len(widths))]
    for page in pages:
        bottom = 0
        for p in page:
            assert p.y >= bottom and p.last > p.first or tables[p.table][0] == 0
            bottom = p.y + 10 + 10 * (1 + p.last - p.first)
            assert bottom <= 100
    with pytest.raises(ValueError, match="too small"):
        paginate(tables, 80, 25, 10, 10)


def test_project_information_is_saved(tmp_path):
    m = Model("m")
    m.project = ProjectInfo("Tower", "Client", "Frame", "A", "B")
    f = str(tmp_path / "m.json")
    m.save(f)
    assert Model.load(f).project == m.project
    d = m.to_dict()
    del d["project"]                                    # file of an older version
    assert Model.from_dict(d).project == ProjectInfo()
    texts = [t for row in title_rows(m.project, "m", "m.json", "1 Jan", "kN, m, C") for _, t in row]
    assert texts == ["Tower", "Client", "Frame", "m (m.json)", "A", "B", "1 Jan", "kN, m, C"]
