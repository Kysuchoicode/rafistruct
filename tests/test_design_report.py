"""Design report (roadmap 3.9): summary, member details, JSON and HTML.

Reference: SCI P364 "Steel Building Design: Worked Examples - Open Sections", The Steel Construction
Institute, 2009, Example 11 (203x203x46 UKC S275, 5 m, NEd = 590 kN, My,Ed = 30 kNm, Mz,Ed = 1 kNm):
Npl,Rd = 1614 kN (5870 mm2 x 275 MPa) and the interaction ratios 0.62 and 0.97 of the "Blue Book
approach" (sheet 14). The report must show the numbers of the check module without changing them.
"""
import datetime
import json
import math
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rafistruct import Analysis, __version__
from rafistruct.design import (CheckResult, DesignReport, MemberResult, check_members, member_details,
                                  summary_rows, to_html)
from rafistruct.design.ec3 import EC3
from rafistruct.design.units import report_value
from test_design_ec3_interaction import I61, I62, _ex11_model
from test_design_ec3_buckling import _run
from verification.models import m3_building_frame_3d


def _ex11():
    return check_members(Analysis(_ex11_model()).run(), EC3(ltb_method="rolled"))


def _m3():
    m = m3_building_frame_3d()
    m.units = "kN-m"
    for c in m.combinations.values():
        c.basis = "EN1990"
    a = Analysis(m).run()
    return m, a, check_members(a, EC3())


class _Page(HTMLParser):
    """Checks that tags are balanced and collects the text."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.stack, self.tags, self.words = [], [], []
        self.feed(html)
        self.close()
        assert self.stack == []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag != "meta":
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag

    def handle_data(self, data):
        self.words.append(data)

    @property
    def text(self):
        return " ".join(self.words)


def _summary_part(html):
    return html.split("<h2>Summary</h2>")[1].split("<h2>Member details</h2>")[0]


# --- published example -------------------------------------------------------------------------
def test_p364_example_11_summary():
    """One row with the governing ratio 0.97 of [P364] Example 11, sheet 14."""
    ex11 = _ex11()
    (row,) = summary_rows(ex11)
    assert row["ratio"] == pytest.approx(0.97, rel=0.01)
    assert row["ratio"] == ex11.members["C1"].ratio and row["partial_ratio"] is None
    g = ex11.members["C1"].governing
    assert {k: row[k] for k in ("frame", "section", "status", "check", "clause", "combination",
                                "location", "reason")} == {
        "frame": "C1", "section": "203x203x46", "status": "pass", "check": I62, "clause": g.clause,
        "combination": "ULS", "location": "whole member", "reason": ""}
    assert row["code"] == EC3.name


def test_p364_example_11_details():
    """Input data and checks of [P364] Example 11 in kN, kNm, m."""
    ex11 = _ex11()
    d = member_details(ex11, "C1")
    assert (d["frame"], d["code"], d["status"], d["reason"], d["governing"]) == (
        "C1", EC3.name, "pass", "", I62)
    assert d["inputs"]["length"] == pytest.approx(5000.0)
    assert d["inputs"]["section"]["A"] == pytest.approx(5870.0)
    assert d["inputs"]["material"]["fy"] == pytest.approx(275.0)
    assert d["inputs"]["design"]["braced_major"] is True
    ch = {c["name"]: c for c in d["checks"]}
    assert [c["name"] for c in d["checks"]] == [c.name for c in ex11.members["C1"].checks]
    c = ch["compression"]
    assert c["demand"] == {"value": pytest.approx(590.0), "unit": "kN"}
    assert c["capacity"] == {"value": pytest.approx(1614.0, rel=1e-3), "unit": "kN"}
    b = ch["bending M3"]
    assert b["demand"] == {"value": pytest.approx(30.0), "unit": "kNm"}
    assert b["location"] == "5.000 m" and b["forces_at"] == {"value": pytest.approx(5.0), "unit": "m"}
    assert b["forces"]["P"] == {"value": pytest.approx(-590.0), "unit": "kN"}
    assert abs(b["forces"]["M3"]["value"]) == pytest.approx(30.0)
    assert abs(b["forces"]["M2"]["value"]) == pytest.approx(1.0)
    assert b["forces"]["M3"]["unit"] == "kNm" and list(b["forces"]) == ["P", "V2", "V3", "T", "M2", "M3"]
    assert ch[I61]["ratio"] == pytest.approx(0.62, rel=0.01)
    assert ch[I61]["demand"] is None and ch[I61]["capacity"] is None
    for c in d["checks"]:
        src = next(x for x in ex11.members["C1"].checks if x.name == c["name"])
        assert (c["clause"], c["status"], c["ratio"], c["combination"], c["reason"], c["values"]) == (
            src.clause, src.status, src.ratio, "ULS", "", src.values)
        whole = "buckling" in c["name"] or "interaction" in c["name"]
        assert (c["location"] == "whole member") is whole
    with pytest.raises(KeyError, match="Frame 'X' is not in the design report"):
        member_details(ex11, "X")


def test_p364_example_11_html():
    """The page shows the published values: 590 kN, Npl,Rd = 1614 kN, ratio 0.97, kyy 0.73 ..."""
    ex11 = _ex11()
    html = to_html(ex11)
    page = _Page(html)
    assert html.startswith("<!DOCTYPE html>")
    assert "script" not in page.tags and "http" not in html
    for text in ("P364 Example 11", "203x203x46", "S275", EC3.name, "EN1990", "ULS", "gamma_M0 = 1",
                 "ltb_method = rolled", __version__, datetime.date.today().isoformat(),
                 "without warranty", "1: 1 pass, 0 fail, 0 not supported", "590 kN / 1614.2 kN",
                 "30 kNm / ", "Forces at 5.000 m", "A = 5870 mm²", "fy = 275 MPa", "5 m",
                 f"{I62} (governing)"):
        assert text in page.text, text
    assert page.text.count("(governing)") == 1
    shown = re.findall(r'<td class="n">([\d.]+)</td>', _summary_part(html))
    assert len(shown) == 1 and float(shown[0]) == pytest.approx(0.97, abs=0.01)


def test_header():
    ex11 = _ex11()
    e = EC3(ltb_method="rolled")
    assert (ex11.model, ex11.units, ex11.basis, ex11.combinations, ex11.version) == (
        "P364 Example 11", "kN-m", "EN1990", ["ULS"], __version__)
    assert ex11.date == datetime.date.today().isoformat()
    # recommended values of EN 1993-1-1 6.1(1), 6.2.6(3), 6.3.2.3(1)
    assert ex11.parameters == e.parameters() == {
        "gamma_M0": 1.0, "gamma_M1": 1.0, "eta": "1.20 for fy <= 460 MPa, 1.00 above",
        "ltb_method": "rolled", "lambda_LT0": 0.4, "beta_LT": 0.75}
    assert EC3(eta=1.0, gamma_M0=1.1).parameters()["eta"] == 1.0
    assert EC3(eta=1.0, gamma_M0=1.1).parameters()["gamma_M0"] == 1.1


# --- model M3 (reinforced concrete: nothing is supported by EC3) ------------------------------------
def test_m3_every_member_once_with_its_reason():
    m, a, rep = _m3()
    # Equilibrium, loads added up by hand from the model: per floor 57 m of X beams and 40 m of Y
    # beams, 3 floors (291 m); 12 columns of 11 m; one brace per storey
    braces = sum(math.sqrt(6.0 ** 2 + 5.5 ** 2 + h ** 2) for h in (4.2, 3.4, 3.4))
    dead = 291 * 12.0 + 25.0 * (291 * 0.18 + 12 * 11.0 * 0.24 + braces * math.pi * 0.3 ** 2 / 4)
    applied = {"DEAD": (0.0, 0.0, -dead), "LIVE": (10.0, 0.0, -(291 * 7.0 * 0.6 + 60.0)),
               "WX": (6.0 * 6 * 3, 0.0, 0.0), "WY": (0.0, 5.0 * 6 * 4 + 3.0 * 4.2, 0.0)}
    for case, load in applied.items():
        # supports and support springs together
        total = sum(a.support_reaction(case, n)[:3] for n in m.nodes if n.endswith("0"))
        assert total == pytest.approx([-f for f in load], rel=0,
                                                         abs=1e-9 * max(abs(f) for f in load)), case
    rows = summary_rows(rep)
    assert [r["frame"] for r in rows] == list(m.frames)
    html = to_html(rep)
    part, page = _summary_part(html), _Page(html)
    for r in rows:
        assert r["status"] == "not supported" and r["ratio"] is None and r["reason"]
        assert part.count(f">{r['frame']}</a>") == 1
        assert unescape(part).count(r["reason"]) >= 1
    assert f"{len(rows)}: 0 pass, 0 fail, {len(rows)} not supported" in page.text
    assert re.findall(r'<td class="n">([\d.]+)</td>', part) == []        # no ratio at all


def test_json_round_trip():
    ex11 = _ex11()
    for rep in (ex11, _m3()[2]):
        text = rep.to_json()
        back = DesignReport.from_json(text)
        assert back.to_json() == text and back == rep
        assert summary_rows(back) == summary_rows(rep) and to_html(back) == to_html(rep)
    d = json.loads(ex11.to_json())
    assert d["members"][0]["checks"][0]["forces"]["P"] == pytest.approx(-590e3)    # design units: N


def test_report_without_the_new_fields_opens():
    """A report made without header, input data and forces is read and shown."""
    d = {"code": "EC3", "model_units": "kN-m", "members": [{"frame": "F1", "code": "EC3", "checks": [
        {"name": "tension", "clause": "6.2.3", "ratio": 0.5, "demand": 1.0, "capacity": 2.0,
         "values": {}, "combination": None, "station": None, "reason": "", "status": "pass"}]}]}
    rep = DesignReport.from_dict(d)
    c = member_details(rep, "F1")["checks"][0]
    assert c["demand"] == {"value": 1.0, "unit": "N, mm, MPa"} and c["location"] is None
    assert c["forces"] is None and c["forces_at"] is None
    assert summary_rows(rep)[0]["section"] is None
    text = _Page(to_html(rep)).text
    assert "0.500" in text and "Input data" not in text and "Forces at" not in text


# --- display rules ------------------------------------------------------------------------------------
def _report(*checks, name="F1", model="m"):
    return DesignReport("EC3", "kN-m", {name: MemberResult(name, "EC3", list(checks))}, model)


def test_not_supported_member_never_looks_checked():
    ok = CheckResult("bending", "6.2.5", 0.7, 7e6, 1e7, {}, "C1", 250.0, quantity="moment")
    ns = CheckResult.not_supported("torsion", "6.2.7", "torsion is not supported")
    row = summary_rows(_report(ok, ns))[0]
    assert (row["status"], row["ratio"], row["partial_ratio"], row["check"], row["location"]) == (
        "not supported", None, 0.7, "bending", "0.250 m")
    part = _summary_part(to_html(_report(ok, ns)))
    assert '<td class="n">–</td>' in part
    assert ("Not checked completely: torsion is not supported. Largest ratio of the checks that could "
            "be made: 0.700, bending.") in part
    bad = CheckResult("shear", "6.2.6", 1.2)
    full = CheckResult("shear", "6.2.6", 1.0)
    assert "1.000, shear" in _summary_part(to_html(_report(ok, full, ns)))
    assert "1.200 (fails), shear" in _summary_part(to_html(_report(ok, bad, ns)))
    row = summary_rows(_report(ns))[0]
    assert (row["partial_ratio"], row["check"], row["clause"], row["combination"], row["location"]) == (
        None,) * 5
    assert "Largest ratio" not in to_html(_report(ns))


def test_status_and_ratio_rounding():
    """A ratio just above 1 fails and is never printed as 1.000; exactly 1 is printed 1.000."""
    html = _summary_part(to_html(_report(CheckResult("a", "1", 1.0001))))
    assert 'class="fail">fail<' in html and '<td class="n">1.001</td>' in html
    html = _summary_part(to_html(_report(CheckResult("a", "1", 1.0))))
    assert 'class="pass">pass<' in html and '<td class="n">1.000</td>' in html
    assert '<td class="n">0.700</td>' in to_html(_report(CheckResult("a", "1", 0.7)))
    assert "0 pass, 1 fail, 0 not supported" in _Page(to_html(_report(CheckResult("a", "1", 2.0)))).text


def test_numbers_in_the_page():
    c = CheckResult("a", "1", 0.5, values={"zero": 0.0, "minus": -0.0, "big": 1234567.0, "small": 1.5e-4, "mid": 12.3456,
                                           "neg": -2.0e7, "text": "Table B.3", "low": 1e-3,
                                           "limit": 1e6, "flag": True})
    html = to_html(_report(c))
    for text in ("zero = 0<", "minus = 0<", "big = 1.2346e+06<", "small = 1.5000e-04<", "mid = 12.346<",
                 "neg = -2.0000e+07<", "text = Table B.3<", "low = 0.001<", "limit = 1.0000e+06<",
                 "flag = True<"):
        assert text in html, text


def test_names_are_escaped():
    evil = '<b onclick="x">&\'F'
    c = CheckResult(evil, evil, 0.5, values={evil: evil}, combination=evil, reason="")
    ns = CheckResult.not_supported("torsion", "6.2.7", evil)
    rep = _report(c, ns, name=evil, model=evil)
    rep.members[evil].inputs = {"length": 1000.0, "section": {"name": evil, "dims": {evil: 1.0},
                                "source": evil}, "material": {"name": evil}, "design": {evil: evil}}
    rep.parameters, rep.combinations, rep.code = {evil: evil}, [evil], evil
    rep.basis = rep.units = rep.version = rep.date = evil
    html = to_html(rep)
    assert "<b" not in html.replace("<body", "") and evil in _Page(html).text


def test_quantities_and_report_units():
    assert report_value(2.5e3, "force") == (pytest.approx(2.5), "kN")
    assert report_value(3.0e6, "moment") == (pytest.approx(3.0), "kNm")
    assert report_value(275.0, "stress") == (275.0, "MPa")
    assert report_value(1500.0, "length") == (pytest.approx(1.5), "m")
    with pytest.raises(ValueError, match="Report quantity 'mass'"):
        report_value(1.0, "mass")
    with pytest.raises(ValueError, match=r"Check 'a' \(1\): quantity 'mass'"):
        CheckResult("a", "1", 0.5, quantity="mass")


def test_quantity_of_every_ec3_check():
    """Kind of demand (force or moment) and whole-member checks, for every check of the example."""
    got = {c.name: (c.quantity, c.member_check) for c in _ex11().members["C1"].checks}
    force, moment = ("force", False), ("moment", False)
    assert got == {
        "compression": force, "shear V2": force, "shear V3": force, "bending M3": moment,
        "bending M2": moment, "axial + bending": ("", False), "flexural buckling major": ("force", True),
        "flexural buckling minor": ("force", True), "torsional buckling": ("force", True),
        "lateral-torsional buckling": ("moment", True), I61: ("", True), I62: ("", True)}


def test_details_input_table():
    c = CheckResult("a", "1", 0.5, station=500.0, member_check=True)
    rep = _report(c)
    rep.members["F1"].inputs = {
        "length": 6000.0, "design": {"k": 1.0, "C1": None},
        "section": {"name": "S", "dims": {"root_radius": 10.0}, "A": 100.0, "Iw": None, "source": "EN 10365"},
        "material": {"name": "M", "fy": 355.0, "fc": None}}
    text = _Page(to_html(rep)).text
    for part in ("6 m", "S; root radius 10 mm", "A = 100 mm²", "EN 10365", "M; fy = 355 MPa", "k = 1", "C1 = not given"):
        assert part in text, part
    assert "Iw" not in text and "fc" not in text and "whole member" in text


def test_quantity_of_axial_and_bending():
    """6.2.9.2 (6.42) compares stresses (class 3), 6.2.9.1 (6.31) compares moments (class 1)."""
    from rafistruct.model import FrameDesign
    from test_design_ec3_buckling import UKC_305_305_97, UKC_356_368_129
    f = [(-500e3, 0, 0, 0, 0, 100e6)] * 3
    c = _run(UKC_305_305_97, 355.0, 4000.0, FrameDesign(ltb_restrained=True), f, EC3())["axial + bending"]
    assert "(6.42)" in c.clause and c.quantity == "stress"
    c = _run(UKC_356_368_129, 200.0, 4000.0, FrameDesign(), f, EC3())
    assert "(6.31)" in c["axial + bending"].clause and c["axial + bending"].quantity == "moment"
    ltb = c["lateral-torsional buckling"]
    assert ltb.quantity == "moment" and ltb.member_check is True


class _Tables(_Page):
    """Rows of cells (th and td, tags removed) of every table."""

    def __init__(self, html):
        self.rows, self.cell, self.outside = [], None, []
        super().__init__(html)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.rows[-1].append("")
            self.cell = True

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag in ("td", "th"):
            self.cell = None

    def handle_data(self, data):
        super().handle_data(data)
        if self.cell:
            self.rows[-1][-1] += data
        elif self.stack[-1:] != ["style"] and data.strip():
            self.outside.append(data)


def test_every_cell_of_a_small_report():
    """Every row of the page for hand-written results: labels, order, units, missing data as a dash."""
    forces = {"P": -1000.0, "V2": 2000.0, "V3": 3000.0, "T": 4e6, "M2": 5e6, "M3": 6e6}
    ok = CheckResult("bending", "6.2.5; class 1; note", 0.7, 7e6, 1e7, {"W": 3.0, "fy": 355.0}, "C1", 250.0,
                     quantity="moment", forces=forces)
    whole = CheckResult("buckling", "6.3.1", 0.25, combination="C2", station=0.0, member_check=True)
    ns = CheckResult.not_supported("torsion", "6.2.7", "torsion is not supported")
    inputs = {"length": 4000.0, "section": {"name": "S", "A": 10.0, "J": 20.0, "Wpl3": 30.0, "Iw": 40.0,
                                            "dims": {"depth": 300.0, "web_thickness": 8.0}, "source": "EN"},
              "material": {"name": "M", "E": 210000.0, "fy": 355.0}, "design": {"k_major": 1.0, "C1": None}}
    rep = DesignReport("EC3", "kN-m", {
        "F1": MemberResult("F1", "EC3", [whole, ok], inputs), "F2": MemberResult("F2", "EC3", [ok, ns]),
        "F3": MemberResult("F3", "EC3", [CheckResult("a", "", 1.5)], {"length": None})},
        "Hall", "EN1990", {"gamma_M0": 1.0, "ltb_method": "general"}, ["C1", "C2"], "9.9", "2026-01-02")
    page = _Tables(to_html(rep))
    bending = [
        ["Clause", "6.2.5; class 1; note"], ["Result", "pass, ratio 0.700"], ["Demand / capacity", "7 kNm / 10 kNm"],
        ["Combination, location", "C1, 0.250 m"],
        ["Forces at 0.250 m", "P = -1 kN, V2 = 2 kN, V3 = 3 kN, T = 4 kNm, M2 = 5 kNm, M3 = 6 kNm"],
        ["Values (N, mm, MPa)", "W = 3fy = 355"]]
    assert page.rows == [
        ["Model", "Hall"], ["Code", "EC3"], ["Load combinations", "EN1990"],
        ["Checked combinations", "C1, C2"], ["Parameters", "gamma_M0 = 1, ltb_method = general"],
        ["Model units", "kN-m"], ["RafiStruct version", "9.9"], ["Date", "2026-01-02"],
        ["Members", "3: 1 pass, 1 fail, 1 not supported"],
        ["Member", "Section", "Status", "Ratio", "Governing check", "Clause", "Combination", "Location"],
        ["F1", "S", "pass", "0.700", "bending", "6.2.5", "C1", "0.250 m"],
        ["F2", "–", "not supported", "–", "Not checked completely: torsion is not supported. Largest "
         "ratio of the checks that could be made: 0.700, bending."],
        ["F3", "–", "fail", "1.500", "a", "–", "–", "–"],
        ["Length", "4 m"], ["Section", "S; depth 300 mm, web thickness 8 mm"],
        ["Section properties", "A = 10 mm², J = 20 mm⁴, Wpl3 = 30 mm³, Iw = 40 mm⁶"],
        ["Section source", "EN"], ["Material", "M; E = 2.1e+05 MPa, fy = 355 MPa"],
        ["Design data (Lcr = k l L)", "k_major = 1, C1 = not given"],
        ["Clause", "6.3.1"], ["Result", "pass, ratio 0.250"], ["Combination, location", "C2, whole member"],
        *bending, *bending,
        ["Clause", "6.2.7"], ["Result", "not supported: torsion is not supported"],
        ["Combination, location", "–, –"],
        ["Length", "–"], ["Section", "–"], ["Section properties", "–"], ["Material", "–"],
        ["Design data (Lcr = k l L)", "–"],
        ["Clause", "–"], ["Result", "fail, ratio 1.500"], ["Combination, location", "–, –"]]
    disclaimer = ('Provided "as is", without warranty of any kind. A qualified engineer must check every '
                  "result independently before using it for a real structure.")
    ns_text = "Not checked completely: torsion is not supported"
    assert page.outside == [
        "RafiStruct design report Hall", "RafiStruct design report", disclaimer, "Summary", "Member details",
        "Member F1: ", "pass", "Input data", "Checks", "buckling", "bending (governing)",
        "Member F2: ", "not supported", ns_text, "Checks", "bending (governing)", "torsion",
        "Member F3: ", "fail", "Input data", "Checks", "a (governing)"]
    empty = _Tables(to_html(_report(ok))).rows
    assert ["Parameters", "–"] in empty and ["Checked combinations", "–"] in empty


def test_links_and_classes():
    """Each summary row links to the details of its member; the status class gives its colour."""
    ok, bad = CheckResult("a", "1", 0.5), CheckResult("a", "1", 1.5)
    ns = CheckResult.not_supported("t", "1", "r")
    rep = DesignReport("EC3", "kN-m", {n: MemberResult(n, "EC3", [c]) for n, c in
                                       (("A", ok), ("B", bad), ("C", ns))})
    html = to_html(rep)
    for k, (n, cls, status) in enumerate((("A", "pass", "pass"), ("B", "fail", "fail"),
                                          ("C", "ns", "not supported"))):
        span = f'<span class="{cls}">{status}</span>'
        assert f'<a href="#m{k}">{n}</a></td><td>–</td><td>{span}</td>' in html
        assert f'id="m{k}"><h3>Member {n}: {span}</h3>' in html
