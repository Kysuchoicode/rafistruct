"""The calculation report as a Word file (.docx), with python-docx: real headings, a list of contents, tables that repeat their header, the
title block at the foot of every page."""
from __future__ import annotations

import io
from datetime import date
from typing import List, Optional, Sequence

from .. import APP_NAME, __version__
from . import report as RP
from . import units as GU
from .document import Document
from .page_layout import PageSetup, title_rows

FONT = "Arial"
SIZE = 7.0                      # of the tables, points
CHARACTER = 0.53 * SIZE         # mean width of a character, points; bold and capitals are wider
PAD = 3.0                       # points at the left and right of a cell
BLUE, HEAD, STRIPE, LINE = "2F5D8A", "DDE6F0", "F6F8FA", "A0ACB8"
COLORS = {RP.NOTE: "506070", RP.WARNING: "8A5300"}


def text_width(text: str, bold: bool = False) -> float:
    """Width of one line in points, estimated on the wide side: Word itself breaks the lines."""
    wide = sum(c.isupper() or c in "mw%×" for c in text)
    return (len(text) + 0.35 * wide) * CHARACTER * (1.08 if bold else 1.0) + 2 * PAD + 1.0


class _Writer:
    def __init__(self, doc: Document, page: PageSetup, setup: RP.ReportSetup):
        import docx
        from docx.shared import Mm, Pt, RGBColor

        self.doc, self.setup = doc, setup
        self.word = w = docx.Document()
        s = w.sections[0]
        width, height = page.size()
        s.page_width, s.page_height = Mm(width), Mm(height)
        if page.landscape:
            from docx.enum.section import WD_ORIENT
            s.orientation = WD_ORIENT.LANDSCAPE
        margin = max(page.margin, 10.0)             # smaller ones are cut off by many printers, and Word warns about them
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Mm(margin)
        s.header_distance = s.footer_distance = Mm(margin)
        self.width = (width - 2 * margin) * 72.0 / 25.4
        for name, size, color, before in (("Normal", 9, None, 0), ("Title", 24, BLUE, 120), ("Heading 1", 18, BLUE, 0), ("Heading 2", 13, BLUE, 12),
                                          ("Heading 3", 10, None, 9)):
            st = w.styles[name]
            st.font.name, st.font.size = FONT, Pt(size)
            fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
            for k in list(fonts.attrib):
                if "Theme" in k or "theme" in k:            # the fonts of the theme would win
                    del fonts.attrib[k]
            for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(_qn(k), FONT)
            st.font.color.rgb = RGBColor.from_string(color or "102030")
            st.font.bold = name != "Normal"
            st.font.italic = False
            st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(before), Pt(3)
        p = w.core_properties
        p.title, p.author, p.comments = setup.title, doc.model.project.designed_by, f"Made with {APP_NAME} {__version__}"
        self.bookmark = 0

    # --- pieces
    def cover(self) -> None:
        info = self.doc.model.project
        self.word.add_paragraph(self.setup.title, style="Title")
        self.pairs([("Project", info.project), ("Client", info.client), ("Part of the works", info.part), ("Model", self.doc.model.name),
                    ("Designed by", info.designed_by), ("Checked by", info.checked_by), ("Date", _today())])
        self.text(f"Calculated with {APP_NAME} {__version__}. {RP.DISCLAIMER}", RP.NOTE)

    def contents(self, blocks) -> None:
        """A field that Word fills in with page numbers on "Update Field"; until then it shows the titles, each with a link."""
        from docx.enum.text import WD_BREAK
        self.word.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        p = self.word.add_paragraph()
        run = p.add_run("Contents")
        _format(run, 18, True, BLUE)
        entries = [(x, n) for x, n in RP.numbered(blocks) if isinstance(x, RP.Heading)]
        if len(entries) >= 150:
            entries = [e for e in entries if e[0].level < 2]
        depth = 1 + max(x.level for x, _ in entries)
        for k, (x, number) in enumerate(entries):
            p = self.word.add_paragraph()
            p.paragraph_format.space_after = 0
            p.paragraph_format.left_indent = self._pt({0: 0, 1: 0, 2: 22}[x.level])
            if k == 0:
                for kind, text in (("begin", ""), ("", f' TOC \\o "1-{depth}" \\h \\z \\u '), ("separate", "")):
                    _field_part(p, kind, text)
            link = _element("w:hyperlink", {"w:anchor": f"_Toc{_id(k)}", "w:history": "1"})
            run = p.add_run(f"{number}  {x.text}" if number else x.text)
            _format(run, 9, x.level < 2, BLUE if x.level == 0 else None)
            link.append(run._r)
            p._p.append(link)
            if k == len(entries) - 1:
                _field_part(p, "end")

    def heading(self, x: RP.Heading, number: str) -> None:
        p = self.word.add_paragraph(f"{number}  {x.text}" if number else x.text, style=f"Heading {x.level + 1}")
        p.paragraph_format.keep_with_next = True
        if x.level == 0 or self.bookmark == 0:
            p.paragraph_format.page_break_before = True
        start = _element("w:bookmarkStart", {"w:id": str(self.bookmark), "w:name": f"_Toc{_id(self.bookmark)}"})
        end = _element("w:bookmarkEnd", {"w:id": str(self.bookmark)})
        p._p.insert(1 if p._p.pPr is not None else 0, start)
        p._p.append(end)
        self.bookmark += 1

    def text(self, text: str, style: str = "") -> None:
        p = self.word.add_paragraph()
        _format(p.add_run(text), 8, False, COLORS.get(style))

    def picture(self, x: RP.Picture) -> None:
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self.word.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        shape = p.add_run().add_picture(io.BytesIO(x.png))
        k = min(self._pt(self.width) / shape.width, self._pt(340) / shape.height)
        shape.width, shape.height = int(shape.width * k), int(shape.height * k)
        shape._inline.docPr.set("descr", x.caption)
        p = self.word.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _format(p.add_run(x.caption), 8, False, COLORS[RP.NOTE])

    def pairs(self, rows: Sequence[tuple]) -> None:
        left = min(max(text_width(k, True) for k, _ in rows), 0.35 * self.width)
        self.table([[k, v] for k, v in rows], [0, 1], [left, self.width - left], set(), None, True)

    def grid(self, x: RP.Grid) -> None:
        natural, smallest = [], []
        for c, h in enumerate(x.header):
            lines = {t for r in x.rows for t in r[c].split("\n")}
            natural.append(max([text_width(h, True)] + [text_width(t) for t in lines]))
            smallest.append(max([text_width(t, True) for t in h.split(" ")] + [text_width(t) for v in lines for t in v.split(" ")]))
        for columns, widths in RP.table_parts(natural, smallest, self.width):
            self.table(x.rows, columns, widths, x.right, x.header)

    def table(self, rows, columns: List[int], widths: List[float], right, header: Optional[List[str]], first_bold: bool = False) -> None:
        """Written as XML at once: python-docx needs minutes for tables with thousands of cells."""
        edges = "".join(f'<w:{k} w:val="single" w:sz="4" w:space="0" w:color="{LINE}"/>' for k in ("top", "left", "bottom", "right", "insideH", "insideV"))
        twips = [round(20 * w) for w in widths]
        grid = "".join(f'<w:gridCol w:w="{t}"/>' for t in twips)
        out = [f'<w:tbl {_namespace()}><w:tblPr><w:tblW w:w="{sum(twips)}" w:type="dxa"/><w:tblBorders>{edges}</w:tblBorders>'
               f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="{round(20 * PAD)}" w:type="dxa"/><w:right w:w="{round(20 * PAD)}" w:type="dxa"/>'
               f'</w:tblCellMar></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']

        def add(texts, head: bool, stripe: bool) -> None:
            out.append(f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if head else ""}</w:trPr>')
            fill = HEAD if head else STRIPE if stripe else ""
            for k, (c, t) in enumerate(zip(columns, twips)):
                bold = "<w:b/>" if head or (first_bold and k == 0) else ""
                style = f'<w:rPr>{bold}<w:sz w:val="{round(2 * SIZE)}"/></w:rPr>'
                lines = "<w:br/>".join(f'<w:t xml:space="preserve">{_xml(v)}</w:t>' for v in texts[c].split("\n"))
                shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
                align = '<w:jc w:val="right"/>' if c in right else ""
                out.append(f'<w:tc><w:tcPr><w:tcW w:w="{t}" w:type="dxa"/>{shade}</w:tcPr><w:p><w:pPr><w:spacing w:before="20" w:after="20"/>{align}{style}</w:pPr>'
                           f'<w:r>{style}{lines}</w:r></w:p></w:tc>')
            out.append("</w:tr>")
        if header:
            add(header, True, False)
        for n, r in enumerate(rows):
            add(r, False, header is not None and n % 2 == 1)
        from docx.oxml import parse_xml
        space = self.word.add_paragraph()           # below the table: two tables without a paragraph between them would become one
        space.paragraph_format.space_after = 0
        space._p.addprevious(parse_xml("".join(out) + "</w:tbl>"))

    def footer(self) -> None:
        """The title block, with the number of the page."""
        m, section = self.doc.model, self.word.sections[0]
        foot = section.footer
        number = foot.paragraphs[0]
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        number.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for text, code in (("Page ", "PAGE"), (" of ", "NUMPAGES")):
            _format(number.add_run(text), 8, False, None)
            for kind, t in (("begin", ""), ("", f" {code} "), ("separate", ""), ("text", "1"), ("end", "")):
                _field_part(number, kind, t, 8)
        import os
        name = os.path.basename(self.doc.path) if self.doc.path else ""
        rows = title_rows(m.project, m.name, name, _today(), GU.text(m.units, m.temperature_unit)) if self.block else []
        if rows:
            most = max(len(r) for r in rows)
            table = foot.add_table(len(rows), most, self._pt(self.width))
            table.style = "Table Grid"
            for r, cells in enumerate(rows):
                each = most // len(cells)
                for c, (label, text) in enumerate(cells):
                    cell = table.cell(r, c * each)
                    if each > 1:
                        cell = cell.merge(table.cell(r, c * each + each - 1))
                    p = cell.paragraphs[0]
                    p.paragraph_format.space_after = 0
                    _format(p.add_run(label + "  "), 6, False, COLORS[RP.NOTE])
                    _format(p.add_run(text), 8, False, None)
            foot._element.remove(table._tbl)
            number._p.addprevious(table._tbl)

    @staticmethod
    def _pt(v: float) -> int:
        from docx.shared import Pt
        return Pt(v)


def _qn(name: str) -> str:
    from docx.oxml.ns import qn
    return qn(name)


def _namespace() -> str:
    from docx.oxml.ns import nsdecls
    return nsdecls("w")


def _element(name: str, attributes: dict):
    from docx.oxml import OxmlElement
    e = OxmlElement(name)
    for k, v in attributes.items():
        e.set(_qn(k), v)
    return e


def _id(k: int) -> str:
    return f"{160000000 + k}"


def _xml(text: str) -> str:
    """The text for XML; control characters, which XML does not allow, become spaces."""
    from xml.sax.saxutils import escape
    return escape("".join(c if c >= " " else " " for c in text))


def _format(run, size: float, bold: bool, color: Optional[str]) -> None:
    from docx.shared import Pt, RGBColor
    run.font.size, run.font.bold = Pt(size), bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def _field_part(paragraph, kind: str, text: str = "", size: float = 9) -> None:
    """One run of a Word field: "begin", "" (its code), "separate", "text" (the result shown until Word updates it), "end"."""
    run = paragraph.add_run(text if kind == "text" else "")
    _format(run, size, False, None)
    if kind == "":
        code = _element("w:instrText", {"xml:space": "preserve"})
        code.text = text
        run._r.append(code)
    elif kind != "text":
        run._r.append(_element("w:fldChar", {"w:fldCharType": kind}))


def _today() -> str:
    d = date.today()
    return f"{d.day} {('January February March April May June July August September October November December').split()[d.month - 1]} {d.year}"


def write(path: str, doc: Document, page: PageSetup, setup: RP.ReportSetup, blocks: list) -> None:
    """Write the report as a .docx file. The page must have the orientation of the setup."""
    w = _Writer(doc, page, setup)
    w.block = page.title_block
    w.footer()
    w.cover()
    w.contents(blocks)
    for x, number in RP.numbered(blocks):
        if isinstance(x, RP.Heading):
            w.heading(x, number)
        elif isinstance(x, RP.Text):
            w.text(x.text, x.style)
        elif isinstance(x, RP.Pairs):
            w.pairs(x.rows)
        elif isinstance(x, RP.Grid):
            w.grid(x)
        else:
            w.picture(x)
    w.word.save(path)
