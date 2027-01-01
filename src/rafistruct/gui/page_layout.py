"""Layout of printed pages (no Qt here): title block, columns and rows of tables on pages, size of a picture."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import List, Sequence, Tuple

from ..model import ProjectInfo

PAPERS = {"A4": (210.0, 297.0), "A3": (297.0, 420.0)}       # mm, portrait


@dataclass
class PageSetup:
    paper: str = "A4"
    landscape: bool = True
    margin: float = 10.0            # mm on every side
    title_block: bool = True

    def check(self) -> "PageSetup":
        if self.paper not in PAPERS:
            raise ValueError(f"Paper '{self.paper}' is not one of {tuple(PAPERS)}")
        if not 0.0 <= self.margin <= 50.0:
            raise ValueError("The margin must be from 0 to 50 mm")
        return self

    def size(self) -> Tuple[float, float]:
        w, h = PAPERS[self.paper]
        return (h, w) if self.landscape else (w, h)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d) -> "PageSetup":
        """Settings of another version, or unreadable ones, give the defaults."""
        try:
            names = {f.name for f in fields(PageSetup)}
            return PageSetup(**{k: v for k, v in d.items() if k in names}).check()
        except (TypeError, ValueError, AttributeError):
            return PageSetup()


def title_rows(info: ProjectInfo, model_name: str, file_name: str, date: str, units: str) -> List[List[Tuple[str, str]]]:
    """Rows of (label, text) of the title block. Empty fields of the project stay in it, to be filled in by hand."""
    return [[("Project", info.project), ("Client", info.client)],
            [("Part", info.part), ("Model", f"{model_name} ({file_name})" if file_name else model_name)],
            [("Designed by", info.designed_by), ("Checked by", info.checked_by), ("Date", date), ("Units", units)]]


def fit(width: float, height: float, box_width: float, box_height: float) -> Tuple[float, float, float, float]:
    """(x, y, w, h) of a picture as large as possible in the middle of a box, with its own proportions."""
    k = min(box_width / width, box_height / height)
    return (box_width - k * width) / 2.0, (box_height - k * height) / 2.0, k * width, k * height


def column_groups(widths: Sequence[float], available: float, repeat: int = 1) -> List[List[int]]:
    """Columns side by side on one page. A table wider than the page continues on further pages, where the first
    ``repeat`` columns (names) come again. A single column wider than the page is given a page of its own."""
    if sum(widths) <= available:
        return [list(range(len(widths)))]
    head = list(range(min(repeat, len(widths) - 1)))
    used = sum(widths[c] for c in head)
    groups, now, w = [], [], used
    for c in range(len(head), len(widths)):
        if now and w + widths[c] > available:
            groups.append(head + now)
            now, w = [], used
        now.append(c)
        w += widths[c]
    return groups + [head + now]


@dataclass
class Part:
    """A piece of one table on a page: columns, and rows from first to last - 1."""

    table: int
    columns: List[int]
    first: int
    last: int
    y: float                        # top of its title
    continued: bool = False


def paginate(tables: Sequence[Tuple[int, Sequence[float]]], width: float, height: float, row: float,
             title: float) -> List[List[Part]]:
    """Pages for tables given as (number of rows, column widths). Each part has a title and a header row. A new table
    starts below the one before if its title, header and at least three rows (or all of them) still fit."""
    if height < title + 2.0 * row:
        raise ValueError("The page is too small for a table: choose a larger paper or smaller margins")
    pages: List[List[Part]] = [[]]
    y = 0.0
    for t, (n, widths) in enumerate(tables):
        for g, columns in enumerate(column_groups(widths, width)):
            first = 0
            while True:
                need = title + row * (1 + min(3, n - first))
                if pages[-1] and y + need > height:
                    pages.append([])
                    y = 0.0
                room = max(int((height - y - title - row) / row + 1e-9), 0)
                last = min(n, first + room)
                pages[-1].append(Part(t, columns, first, last, y, g > 0 or first > 0))
                y += title + row * (1 + last - first) + row
                first = last
                if first >= n:
                    break
    return pages
