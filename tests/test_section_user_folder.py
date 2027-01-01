"""User section tables: CSV files in the user's sections folder (roadmap step 10.1b).

These are input / output tests: the reference is the text of the file itself. The numbers of the
test rows are those of a rectangle-built I-section (no fillets), written out from
A = 2 b tf + hw tw, I3 = (b h^3 - (b - tw) hw^3) / 12, I2 = (2 tf b^3 + hw tw^3) / 12.
"""
import os
import warnings

import pytest

from rafistruct import Material, Model, Section, sections

COLS = "designation,mass,h,b,tw,tf,r,A,I3,Wel3,Wpl3,I2,Wel2,Wpl2,J,Iw".split(",")


def _row(name="H1", h=300.0, b=200.0, tw=8.0, tf=12.0, **change):
    hw = h - 2 * tf
    A = 2 * b * tf + hw * tw
    I3 = (b * h ** 3 - (b - tw) * hw ** 3) / 12
    I2 = (2 * tf * b ** 3 + hw * tw ** 3) / 12
    v = dict(designation=name, mass=7850e-6 * A, h=h, b=b, tw=tw, tf=tf, r=0.0, A=A, I3=I3,
             Wel3=I3 / (h / 2), Wpl3=b * tf * (h - tf) + tw * hw ** 2 / 4, I2=I2, Wel2=I2 / (b / 2),
             Wpl2=tf * b ** 2 / 2 + hw * tw ** 2 / 4, J=(2 * b * tf ** 3 + hw * tw ** 3) / 3,
             Iw=I2 * (h - tf) ** 2 / 4)
    v.update(change)
    return v


def _text(rows, cols=COLS, sep=",", comma=False):
    def f(x):
        t = x if isinstance(x, str) else repr(x)
        return t.replace(".", ",") if comma and not isinstance(x, str) else t
    return "\n".join([sep.join(cols)] + [sep.join(f(r[c]) for c in cols) for r in rows]) + "\n"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    d = tmp_path / "sections"
    d.mkdir()
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(d))
    sections.reload()
    yield d
    sections.reload()


def _write(folder, name, text, encoding="utf-8"):
    (folder / name).write_bytes(text.encode(encoding))


def test_user_table_is_read_and_used_in_a_model(folder, tmp_path):
    _write(folder, "Mine.csv", _text([_row("UC 152x152x37"), _row("H2", h=400.0)]))
    assert sections.standard_names() == list(sections.STANDARDS) + ["Mine"]
    r = sections.find("uc152x152x37", "Mine")
    want = _row("UC 152x152x37")
    assert {c: getattr(r, c) for c in COLS} == want
    assert r.standard == "Mine" and r.source == "user table Mine.csv"
    s = Section.from_library("H2", "S355", "m")
    assert s.I3 == pytest.approx(_row(h=400.0)["I3"] * 1e-12, rel=1e-14)
    m = Model("lib", "kN-m")
    m.add_material(Material("S355", 2.1e8, 0.3, 78.5))
    m.add_section(s)
    m.save(str(tmp_path / "m.json"))
    # a saved model does not need the file any more
    os.remove(folder / "Mine.csv")
    sections.reload()
    assert Model.load(str(tmp_path / "m.json")).sections["H2"] == s


@pytest.mark.parametrize("sep,comma,encoding", [(",", False, "utf-8-sig"), (";", False, "utf-8"),
                                                (";", True, "utf-8-sig")])
def test_excel_variants_give_the_same_numbers(folder, sep, comma, encoding):
    _write(folder, "T.csv", _text([_row(r=0.0, tw=7.5)], sep=sep, comma=comma), encoding)
    r = sections.find("H1", "T")
    assert {c: getattr(r, c) for c in COLS} == _row(tw=7.5)


def test_optional_columns_any_order_and_blank_lines(folder):
    cols = ["alias", "family"] + COLS[::-1]
    row = dict(_row(), alias="A 1", family="UC")
    _write(folder, "T.csv", _text([row], cols).replace("\nA 1", "\n\nA 1") + "\n" + "," * (len(cols) - 1) + "\n")
    assert sections.find("a1", "T").designation == "H1"
    assert [r.family for r in sections.list_sections("T", "UC")] == ["UC"]


@pytest.mark.parametrize("text,message", [
    (_text([_row()], [c for c in COLS if c not in ("J", "r")]), r"missing column\(s\) r, J in the first line"),
    ("", "missing column"),
    (_text([_row()], COLS + ["h"]), r"column\(s\) h appear more than once"),
    (_text([]), "the file has no section"),
    (_text([_row(), _row("H2", A="")]), r"line 3 \(H2\): A = '' is not a number"),
    (_text([_row(I3="12x")]), r"line 2 \(H1\): I3 = '12x' is not a number"),
    (_text([_row(J=-1.0)]), r"line 2 \(H1\): J must be positive, got -1.0"),
    (_text([_row(J="nan")]), "J must be positive, got nan"),
    (_text([_row(h=300.0) | {"h": 0.0}]), "h must be positive"),
    (_text([_row(tf=160.0)]), "do not form an I-section|must be positive"),
    (_text([_row("")]), "line 2: the designation is empty"),
    (_text([_row(), _row("h 1")]), r"line 3 \(h 1\): the name is already used in line 2"),
    (_text([_row()]).rstrip("\n") + ",5\n", "line 2: 17 values for 16 columns"),
])
def test_bad_file_is_refused_with_its_name_and_line(folder, text, message):
    _write(folder, "Bad.csv", text)
    with pytest.raises(ValueError, match=message) as e:
        sections.list_sections("Bad")
    assert "Bad.csv" in str(e.value)
    # the built-in tables still work when they are asked for by name
    assert sections.list_sections(sections.H_TABLE)


def test_file_that_is_not_utf8(folder):
    _write(folder, "Bad.csv", _text([_row("Thép")]), "cp1258")
    with pytest.raises(ValueError, match="Bad.csv.*not UTF-8"):
        sections.list_sections("Bad")


def test_wrong_units_give_a_warning(folder):
    _write(folder, "Cm.csv", _text([_row(), _row("H2", A=_row()["A"] / 100)]))
    with pytest.warns(UserWarning, match=r"Cm.csv.*1 section\(s\).*H2 \(A -99%\)"):
        assert len(sections.list_sections("Cm")) == 2


def test_reload_reads_a_changed_file(folder):
    _write(folder, "T.csv", _text([_row()]))
    assert sections.find("H1", "T").h == 300.0
    _write(folder, "T.csv", _text([_row(h=310.0)]))
    assert sections.find("H1", "T").h == 300.0
    sections.reload()
    assert sections.find("H1", "T").h == 310.0


def test_missing_folder_is_no_table(tmp_path, monkeypatch):
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(tmp_path / "none"))
    assert sections.standard_names() == list(sections.STANDARDS)
    monkeypatch.delenv(sections.USER_FOLDER_VARIABLE)
    assert sections.user_folder() == os.path.join(os.path.expanduser("~"), "rafistruct", "sections")


def test_create_folder_and_template(tmp_path, monkeypatch):
    monkeypatch.setenv(sections.USER_FOLDER_VARIABLE, str(tmp_path / "a" / "sections"))
    folder = sections.create_user_folder()
    assert sorted(os.listdir(folder)) == ["README.txt", "_template.csv"]
    assert sections.standard_names() == list(sections.STANDARDS)   # the template is not a table
    with open(os.path.join(folder, "README.txt"), "a") as fh:
        fh.write("my note")
    sections.create_user_folder()                                  # keeps the user's changes
    with open(os.path.join(folder, "README.txt")) as fh:
        text = fh.read()
    assert text.endswith("my note")
    # a renamed copy of the template works as it is, without a warning
    os.rename(os.path.join(folder, "_template.csv"), os.path.join(folder, "Copy.csv"))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        r, = sections.list_sections("Copy")
    assert (r.h, r.b, r.tw, r.tf, r.r) == (300, 200, 8, 12, 0)
    for c in COLS + ["alias", "family", "page"]:
        assert f"\n  {c} " in text, f"column {c} is not described in README.txt"
