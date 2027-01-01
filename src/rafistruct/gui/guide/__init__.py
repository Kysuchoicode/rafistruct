"""Text of the user guide (no Qt here)."""
from __future__ import annotations

import os
import re
from typing import Dict, List, Tuple

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide.md")
MENUS = ("File", "Edit", "View", "Define", "Draw", "Select", "Assign", "Analyze", "Display", "Design", "Options", "Help")


def chapters(text: str) -> List[Tuple[int, str]]:
    """(level, title) of the headings below the title."""
    return [(len(a), b.strip()) for a, b in re.findall(r"^(##+) (.+)$", text, re.MULTILINE)]


def index(text: str, words: Dict[str, str]) -> List[Tuple[str, str]]:
    """(entry, heading) in alphabetical order: the commands that the guide names in bold, with the chapter that names them, and
    ``words`` (entry -> heading)."""
    found = {(w, h) for w, h in words.items()}
    parts = re.split(r"^##+ (.+)$", text, flags=re.MULTILINE)
    for heading, body in zip(parts[1::2], parts[2::2]):
        body = " ".join(body.split())
        found |= {(path.split(" > ")[-1], heading.strip()) for path in
                  re.findall(rf"\*\*((?:{'|'.join(MENUS)}) > [^*]+)\*\*", body)}
    return sorted(found, key=lambda e: (e[0].lower(), e[1]))
