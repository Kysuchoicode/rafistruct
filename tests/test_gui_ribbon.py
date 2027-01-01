"""Layout of the Ribbon (ROADMAP 14.3). No screen is needed; the smoke test (test_gui_smoke.py) checks the window itself.

Reference: the commands that main_window.py creates, and set arithmetic."""
import os
import re
import xml.dom.minidom
from collections import Counter

import pytest

from rafistruct.gui import display, ribbon_icons as RI, ribbon_layout as RL, snapping

GUI = os.path.dirname(RL.__file__)
SOURCE = open(os.path.join(GUI, "main_window.py"), encoding="utf-8").read()
ITEMS = [(t, g, i) for t in RL.TABS for g in t.groups for i in g.items]


def test_every_command_has_a_place():
    created = set(re.findall(r"self\.(a_\w+) = (?:A|self\.act)\(", SOURCE)) - {"a_ribbon"}       # the arrow of the title bar
    created |= {f"snap:{k}" for k, _ in snapping.SNAPS} | {"dock:tree", "dock:proposal_dock"}
    keys = re.search(r"self\.option_actions = \{(.*?)self\.a_dispopt", SOURCE, re.DOTALL).group(1)
    created |= {f"option:{k}" for k in re.findall(r'\("(\w+)", "', keys)}
    assert len(created) > 140
    assert set(RL.commands()) == created


def test_options_exist():
    assert all(hasattr(display.DisplayOptions(), k) for k in RL.ASSIGNED)


def test_only_these_commands_are_on_two_tabs():
    count = Counter(k for _, _, i in ITEMS for k in i.commands)
    assert {k for k, n in count.items() if n > 1} == {"a_select", "a_cases", "a_loads", "a_only", "a_hide", "a_show_all"}


def test_labels_and_keys():
    assert [t.title for t in RL.TABS] == ["Home", "Define", "Draw", "Assign", "Loads", "Analyze", "Display", "Design", "View"]
    keys = [t.key for t in RL.TABS] + [RL.FILE_KEY]
    assert len(set(keys)) == len(keys)
    for t in RL.TABS:
        assert t.key.lower() in t.title.lower()
        for g in t.groups:
            assert len({i.label for i in g.items}) == len(g.items), (t.title, g.title)
    assert all(i.size in (RL.LARGE, RL.SMALL) and (len(i.commands) > 1) == bool(i.icon) for _, _, i in ITEMS)


def test_buttons_of_the_title_bar_are_the_former_toolbar():
    quick = [k for k in RL.QUICK if k]
    assert len(quick) == len(set(quick)) == 26 and not set(quick) & set(RL.FIXED)


@pytest.mark.parametrize("label, lines", [("Paste", "Paste"), ("Load Combinations", "Load\nCombinations"),
                                          ("Quick Draw on Grid", "Quick Draw\non Grid"), ("Plan XY", "Plan\nXY")])
def test_label_in_two_lines(label, lines):
    assert RL.two_lines(label) == lines


@pytest.mark.parametrize("room, full", [(600, 3), (599, 2), (460, 2), (459, 1), (260, 1), (259, 0), (0, 0)])
def test_groups_shrink_from_the_right(room, full):
    """All three full: 100 + 300 + 200. Two: 100 + 300 + 60. One: 100 + 100 + 60 (sums by hand)."""
    widths, compact = [100, 300, 200], [30, 100, 60]
    assert RL.fitting(widths, compact, room) == full


@pytest.mark.parametrize("dark", [False, True])
def test_icons_are_drawings(dark):
    for name in RI.DRAWINGS:
        root = xml.dom.minidom.parseString(RI.svg(name, dark)).documentElement
        assert root.tagName == "svg" and root.childNodes, name
    used = set(RL.commands()) | {i.icon for _, _, i in ITEMS}
    assert set(RI.DRAWINGS) <= used
    assert not dark or RI.BLUE not in RI.svg("a_move", True)


def test_edges_of_the_window():
    """The nine fields of a window of 100 x 80 with a border of 6; the numbers are those of WM_NCHITTEST (Windows documentation)."""
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    from rafistruct.gui.window_frame import edge_at
    found = [[edge_at(x, y, 100, 80, 6) for x in (0, 50, 99)] for y in (0, 40, 79)]
    assert found == [[13, 12, 14], [10, None, 11], [16, 15, 17]]
    assert edge_at(6, 6, 100, 80, 6) is None and edge_at(93, 73, 100, 80, 6) is None and edge_at(5, 40, 100, 80, 6) == 10


def test_maximised_window_stays_in_the_work_area():
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    from rafistruct.gui.window_frame import inside_work_area
    assert inside_work_area((-8, -8, 1928, 1048), (0, 0, 1920, 1040), False) == (0, 0, 1920, 1040)
    assert inside_work_area((-8, -8, 1928, 1088), (0, 0, 1920, 1080), True) == (0, 0, 1920, 1079)
