"""Library of rolled steel I and H sections.

"Summary of H section" (``H_TABLE``) is the table of the project owner, 490 sizes. Its file holds only
the dimensions h, b, tw, tf, r in mm; every property is computed by ``Section.i_shape`` and the mass
is the area times 7850 kg/m3. Designations have no family prefix (for example "200x200x50"); a
designation that appears twice with different root radii gets the suffix "-r<radius>" (for example
"100x100x17-r8"). Many of its sizes are also in the published tables below, so a lookup without a
table name uses it only when no other table has the name, and ``list_sections()`` without a table name
leaves it out.

Published tables (``STANDARDS``). They are not in the public version (THIRD_PARTY_NOTICES.md): a table
whose file is missing is not in ``STANDARDS``. Each standard is one CSV file in ``data/``, in N-mm based units (mm, mm2, mm3, mm4, mm6) and in
the axis convention of RafiStruct (axis 3 = major axis, parallel to the flanges). The values are the
published table values, converted from the table units without rounding:

========  ===========================================================================  ===========
standard  source                                                                       families
========  ===========================================================================  ===========
EC        ArcelorMittal Europe - Long Products, "Sections and Merchant Bars - Sales     IPE, HE,
          Programme", version 2026-3 (European sections, EN 10365 / EN 10034)           HD, HL, HP
BS        same document, British sections (BS 4-1 / EN 10365)                            UB, UC, UBP
JIS       Nippon Steel, "Structural Shapes" catalogue K004en (2025), "JIS H sections"    H
          table, page 74 (JIS G 3192). Only the sizes in that table.
AISC      AISC Shapes Database v14.1 (American Institute of Steel Construction)          W, HP
SUPP      supplementary table of further H sections (JIS-type metric sizes from        H
          100x50 to 900x300 and older BS 4-1 UB/UC sizes) that are not in the documents
          above. Not tied to a published page: every row is checked against its own
          dimensions (tests/test_section_library.py).
========  ===========================================================================  ===========

SUPP designations are written without a family prefix (for example "200x200x50", "127x76x13"); a
designation that appears twice with different root radii gets the suffix "-r<radius>" (for example
"100x100x17-r8"). Sizes of that table that equal a published section (same dimensions; for BS
sections only the rounding of the root radius may differ) are not repeated: their name is an alias
of the published section (for example "400x400x172" finds JIS "H400x400x13x21", "305x165x40" finds
BS "UB 305 x 165 x 40").

User tables: every ``*.csv`` file in the user folder (``user_folder()``, by default
``rafistruct/sections`` in the home folder) is one more standard, named after the file: "KS.csv" is
the standard "KS". Files whose name starts with "_" are ignored. ``create_user_folder()`` makes the
folder with a template and a description of the columns. The program reads the files once;
``reload()`` reads them again.
"""
from __future__ import annotations

import csv
import math
import os
import shutil
import warnings
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Tuple

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

H_TABLE = "Summary of H section"
_H_FILE = "summary_h_sections.csv"
_STEEL_DENSITY = 7850e-9   # kg/mm3 (7850 kg/m3), as in the published section tables

_PUBLISHED: Dict[str, Tuple[str, str]] = {
    "EC": ("ec_arcelormittal_2026_3.csv",
           "ArcelorMittal Sections and Merchant Bars, Sales Programme 2026-3"),
    "BS": ("bs_arcelormittal_2026_3.csv",
           "ArcelorMittal Sections and Merchant Bars, Sales Programme 2026-3"),
    "JIS": ("jis_nipponsteel_k004.csv", "Nippon Steel Structural Shapes catalogue K004en"),
    "AISC": ("aisc_v14_1.csv", "AISC Shapes Database v14.1"),
    "SUPP": ("supplementary_h_sections.csv", "Supplementary H-section table, checked against geometry"),
}
STANDARDS: Dict[str, Tuple[str, str]] = {k: v for k, v in _PUBLISHED.items()
                                         if os.path.isfile(os.path.join(DATA_DIR, v[0]))}

# length of one unit in mm, for the length units allowed in Model.units
_MM_PER_UNIT = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8}

USER_FOLDER_VARIABLE = "RAFISTRUCT_SECTIONS"   # environment variable that replaces the default folder
_USER_FILES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_folder")

# Largest relative difference between a property of a user table and the value computed from the
# dimensions of its row before a warning is given. It only has to catch wrong units, swapped columns
# and typing errors: the published tables differ by at most 3%, J of the AISC W shapes by 18%.
_CHECK_TOL = {"A": 0.05, "I3": 0.05, "Wel3": 0.05, "Wpl3": 0.05, "I2": 0.05, "Wel2": 0.05,
              "Wpl2": 0.05, "J": 0.25, "Iw": 0.05}

_FLOATS = ("mass", "h", "b", "tw", "tf", "r", "A", "I3", "Wel3", "Wpl3", "I2", "Wel2", "Wpl2", "J", "Iw")


@dataclass(frozen=True)
class SectionRecord:
    """One row of a section table, in mm units. mass in kg/m."""

    standard: str
    designation: str
    alias: str
    family: str
    mass: float
    h: float
    b: float
    tw: float
    tf: float
    r: float
    A: float
    I3: float
    Wel3: float
    Wpl3: float
    I2: float
    Wel2: float
    Wpl2: float
    J: float
    Iw: float
    page: str

    @property
    def source(self) -> str:
        if self.standard == H_TABLE:
            return f"{H_TABLE}, properties computed from the dimensions"
        doc = STANDARDS[self.standard][1] if self.standard in STANDARDS else f"user table {self.standard}.csv"
        if not self.page:
            return doc
        return f"{doc}, page {self.page}"


def _key(designation: str) -> str:
    return str(designation).replace(" ", "").replace("×", "X").replace("*", "X").upper()


def user_folder() -> str:
    """Folder of the user's section tables: the environment variable RAFISTRUCT_SECTIONS, else
    ``rafistruct/sections`` in the home folder. It need not exist."""
    return os.environ.get(USER_FOLDER_VARIABLE) or os.path.join(os.path.expanduser("~"),
                                                                "rafistruct", "sections")


def create_user_folder() -> str:
    """Make the user folder with the template and the column description. Existing files are kept."""
    folder = user_folder()
    os.makedirs(folder, exist_ok=True)
    for fn in ("_template.csv", "README.txt"):
        dst = os.path.join(folder, fn)
        if not os.path.exists(dst):
            shutil.copyfile(os.path.join(_USER_FILES_DIR, fn), dst)
    return folder


def _user_files() -> Dict[str, str]:
    """Standard name -> path of the user tables. The folder is listed at every call."""
    folder = user_folder()
    if not os.path.isdir(folder):
        return {}
    out: Dict[str, str] = {}
    taken = {k.upper(): "a built-in table" for k in (H_TABLE, *STANDARDS)}
    for fn in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(fn)
        if ext.lower() != ".csv" or name.startswith("_"):
            continue
        if name.upper() in taken:
            raise ValueError(f"Section file '{os.path.join(folder, fn)}': the name '{name}' is already "
                             f"used by {taken[name.upper()]}; rename the file")
        taken[name.upper()] = f"the file '{fn}'"
        out[name] = os.path.join(folder, fn)
    return out


def standard_names() -> List[str]:
    """Names of the published standards followed by the user tables."""
    return list(STANDARDS) + list(_user_files())


def table_names() -> List[str]:
    """Names of all tables: "Summary of H section", the published standards, the user tables."""
    return [H_TABLE] + standard_names()


def reload() -> None:
    """Forget the tables already read, so that changed user files are read again."""
    _table.cache_clear()
    _user_table.cache_clear()


@lru_cache(maxsize=None)
def _table(standard: str) -> Tuple[SectionRecord, ...]:
    fn, _ = STANDARDS[standard]
    out = []
    with open(os.path.join(DATA_DIR, fn), newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            vals = {k: float(row[k]) for k in _FLOATS}
            out.append(SectionRecord(standard, row["designation"], row["alias"], row["family"],
                                     page=row["page"], **vals))
    return tuple(out)


@lru_cache(maxsize=None)
def _h_table() -> Tuple[SectionRecord, ...]:
    from ..model import Section
    out = []
    with open(os.path.join(DATA_DIR, _H_FILE), newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            h, b, tw, tf, r = (float(row[k]) for k in ("h", "b", "tw", "tf", "r"))
            s = Section.i_shape(row["designation"], "", h, b, tf, tw, root_radius=r)
            out.append(SectionRecord(H_TABLE, row["designation"], "", "H", s.A * _STEEL_DENSITY * 1e3,
                                     h, b, tw, tf, r, s.A, s.I3, s.Wel3, s.Wpl3, s.I2, s.Wel2, s.Wpl2,
                                     s.J, s.Iw, page=""))
    return tuple(out)


@lru_cache(maxsize=None)
def _user_table(standard: str, path: str) -> Tuple[SectionRecord, ...]:
    """Read and check one user table. Comma separated with decimal points, or semicolon separated
    with decimal points or commas (Excel with European regional settings)."""
    who = f"Section file '{path}'"
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            text = fh.read()
    except UnicodeDecodeError:
        raise ValueError(f"{who}: the file is not UTF-8 text; save it as 'CSV UTF-8'") from None
    lines = text.splitlines()
    delimiter = ";" if lines and ";" in lines[0] else ","
    reader = csv.reader(lines, delimiter=delimiter)
    header = [h.strip() for h in next(reader, [])]
    missing = [c for c in ("designation",) + _FLOATS if c not in header]
    if missing:
        raise ValueError(f"{who}: missing column(s) {', '.join(missing)} in the first line")
    repeated = sorted({h for h in header if h and header.count(h) > 1})
    if repeated:
        raise ValueError(f"{who}: column(s) {', '.join(repeated)} appear more than once")
    out: List[SectionRecord] = []
    seen: Dict[str, int] = {}
    for cells in reader:
        if not any(c.strip() for c in cells):
            continue
        at = f"{who}, line {reader.line_num}"
        if len(cells) != len(header):
            raise ValueError(f"{at}: {len(cells)} values for {len(header)} columns")
        row = {h: c.strip() for h, c in zip(header, cells)}
        if not row["designation"]:
            raise ValueError(f"{at}: the designation is empty")
        at += f" ({row['designation']})"
        vals = {}
        for k in _FLOATS:
            txt = row[k]
            if delimiter == ";" and "." not in txt:
                txt = txt.replace(",", ".")
            try:
                v = float(txt)
            except ValueError:
                raise ValueError(f"{at}: {k} = '{row[k]}' is not a number") from None
            if not math.isfinite(v) or v < 0.0 or (v == 0.0 and k != "r"):
                raise ValueError(f"{at}: {k} must be positive, got {row[k]}")
            vals[k] = v
        if vals["h"] <= 2 * vals["tf"] or vals["b"] <= vals["tw"]:
            raise ValueError(f"{at}: h, b, tw, tf do not form an I-section")
        rec = SectionRecord(standard, row["designation"], row.get("alias", ""), row.get("family", ""),
                            page=row.get("page", ""), **vals)
        for key in {_key(n) for n in (rec.designation, rec.alias) if n}:
            if key in seen:
                raise ValueError(f"{at}: the name is already used in line {seen[key]}")
            seen[key] = reader.line_num
        out.append(rec)
    if not out:
        raise ValueError(f"{who}: the file has no section")
    problems = _differences(out)
    if problems:
        warnings.warn(f"{who}: {len(problems)} section(s) have properties that do not fit their "
                      f"dimensions, check the units (mm) and the columns: {'; '.join(problems[:5])}"
                      + ("; ..." if len(problems) > 5 else ""), UserWarning, stacklevel=2)
    return tuple(out)


def _differences(records: Iterable[SectionRecord]) -> List[str]:
    """Rows whose properties differ from the values computed from their dimensions."""
    from ..model import Section
    out = []
    for r in records:
        s = Section.i_shape(r.designation, "", r.h, r.b, r.tf, r.tw, root_radius=r.r)
        bad = [f"{k} {getattr(r, k) / getattr(s, k) - 1.0:+.0%}" for k, tol in _CHECK_TOL.items()
               if abs(getattr(r, k) / getattr(s, k) - 1.0) > tol]
        if bad:
            out.append(f"{r.designation} ({', '.join(bad)})")
    return out


def list_sections(standard: Optional[str] = None, family: Optional[str] = None) -> List[SectionRecord]:
    """All sections of a table (``H_TABLE``, "EC", "BS", "JIS", "AISC", "SUPP" or the name of a user
    table; None = all except ``H_TABLE``, which repeats sizes of the others), optionally one family."""
    # a built-in table is read without looking at the user folder, so a bad user file cannot stop it
    users = {} if standard in STANDARDS or standard == H_TABLE else _user_files()
    names = [standard] if standard is not None else list(STANDARDS) + list(users)
    out: List[SectionRecord] = []
    for n in names:
        if n == H_TABLE:
            table = _h_table()
        elif n in STANDARDS:
            table = _table(n)
        elif n in users:
            table = _user_table(n, users[n])
        else:
            raise KeyError(f"Section library: standard '{n}' is not one of "
                           f"{(H_TABLE, *STANDARDS, *users)}")
        out += [r for r in table if family is None or r.family == family]
    return out


def find(designation: str, standard: Optional[str] = None) -> SectionRecord:
    """Look up a section by designation (spaces and case ignored, AISC metric names accepted),
    for example "IPE 300", "HE200B", "UB 305 x 165 x 40", "H400x400x13x21", "W14X90", "W360X134".
    Without a standard, "Summary of H section" is used only for names that no other table has."""
    k = _key(designation)
    hits = []
    for table in ([standard] if standard is not None else [None, H_TABLE]):
        hits = [r for r in list_sections(table)
                if _key(r.designation) == k or (r.alias and _key(r.alias) == k)]
        if hits:
            break
    if not hits:
        where = f"standard '{standard}'" if standard else "the section library"
        raise KeyError(f"Section '{designation}' is not in {where}")
    if len(hits) > 1:
        raise KeyError(f"Section '{designation}' is in several standards "
                       f"({', '.join(h.standard for h in hits)}): give the standard")
    return hits[0]


def length_scale(length_unit: str) -> float:
    """Factor converting mm to the given model length unit."""
    if length_unit not in _MM_PER_UNIT:
        raise ValueError(f"Length unit '{length_unit}' is not one of {tuple(_MM_PER_UNIT)}")
    return 1.0 / _MM_PER_UNIT[length_unit]
