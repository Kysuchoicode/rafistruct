"""The user guide names only commands that exist (ROADMAP 13.14)."""
import os
import re

from rafistruct.gui.guide import FILE, chapters

SOURCE = os.path.join(os.path.dirname(FILE), "..", "main_window.py")


def _clean(text):
    return text.replace("&", "").removesuffix("...")


def test_commands_of_the_guide_exist():
    source, guide = open(SOURCE, encoding="utf-8").read(), " ".join(open(FILE, encoding="utf-8").read().split())
    known = {_clean(t) for t in re.findall(r'"([^"\n]+)"', source)}
    paths = re.findall(r"\*\*((?:File|Edit|View|Define|Draw|Select|Assign|Analyze|Display|Design|Options|Help) > [^*]+)\*\*", guide)
    assert len(paths) > 50
    for path in paths:
        for part in path.split(" > "):
            assert part in known, f"the guide names '{path}', but '{part}' is not in the menus"


def test_shortcuts_of_the_guide_exist():
    source, guide = open(SOURCE, encoding="utf-8").read(), " ".join(open(FILE, encoding="utf-8").read().split())
    found = re.findall(r"\*\*[A-Z][a-z]+ > ([^*>]+)\*\* \(((?:Ctrl\+|Shift\+)*(?:F\d+|[A-Z]))[):]", guide)
    assert len(found) > 8
    for name, key in found:
        assert re.search(rf'A\("{re.escape(name)}(?:\.\.\.)?",.*?"{re.escape(key)}"', source, re.DOTALL), (name, key)


def test_chapters():
    found = chapters(open(FILE, encoding="utf-8").read())
    assert ("3. Units" in [t for _, t in found]) and len({t for _, t in found}) == len(found)
