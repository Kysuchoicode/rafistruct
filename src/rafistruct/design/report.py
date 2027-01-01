"""Design report: summary table, member details and printable HTML (roadmap step 3.9).

Only formats a ``DesignReport`` made by ``check_members``: there is no design formula here. The
content: a summary table and the check details of one member.

- ``summary_rows(report)``: one row per member;
- ``member_details(report, frame)``: input data and every check of one member;
- ``reinforcement_rows(report)``: needed and given reinforcement of the concrete members;
- ``to_html(report)``: all of it, as one HTML page without external files, to print from a browser.

"Not supported" members are always listed with the reason. Their summary row has no ratio, because
the largest ratio is not known; the largest ratio of the checks that could be made is given apart
(``partial_ratio``). A concrete member whose reinforcement is not given ("needs reinforcement") is
listed in the same way, with the reinforcement it needs.
"""
from __future__ import annotations

import math
from html import escape
from typing import Dict, List, Optional

from .. import APP_NAME
from .results import FAIL, NEEDS_STEEL, NOT_SUPPORTED, PASS, CheckResult, DesignReport, MemberResult
from ..model import REBAR_AREAS
from .units import report_value

DISCLAIMER = ("Provided \"as is\", without warranty of any kind. A qualified engineer must check every "
              "result independently before using it for a real structure.")
FORCE_QUANTITY = {"P": "force", "V2": "force", "V3": "force", "T": "moment", "M2": "moment",
                  "M3": "moment"}

# unit of the input data in the member details (N, mm, MPa)
_SECTION_UNITS = (("A", "mm²"), ("As2", "mm²"), ("As3", "mm²"), ("I3", "mm⁴"), ("I2", "mm⁴"),
                  ("J", "mm⁴"), ("Wel3", "mm³"), ("Wpl3", "mm³"), ("Wel2", "mm³"), ("Wpl2", "mm³"),
                  ("Iw", "mm⁶"))
_MATERIAL_UNITS = (("E", "MPa"), ("G", "MPa"), ("fy", "MPa"), ("fu", "MPa"), ("fc", "MPa"),
                   ("fyr", "MPa"), ("fyw", "MPa"))
_REBAR_UNITS = {**{k: "mm²" for k in REBAR_AREAS}, **{k: "mm" for k in (
    "bar_diameter", "cover", "cover_top", "cover_bottom", "tie_diameter", "tie_spacing")}}


def _in_report_unit(value: Optional[float], quantity: str) -> Optional[Dict[str, object]]:
    if value is None:
        return None
    if not quantity:
        return {"value": value, "unit": "N, mm, MPa"}
    v, unit = report_value(value, quantity)
    return {"value": v, "unit": unit}


def _where(c: Optional[CheckResult]) -> Optional[str]:
    if c is None:
        return None
    if c.member_check:
        return "whole member"
    if c.station is None:
        return None
    v, unit = report_value(c.station, "length")
    return f"{v:.3f} {unit}"


def summary_rows(report: DesignReport) -> List[Dict[str, object]]:
    """One row per member, in model order. A member that is not supported or needs reinforcement has
    ratio None and partial_ratio = the largest ratio of the checks that could be made (None if there
    is none); reason says what is missing."""
    rows = []
    for m in report.members.values():
        g, complete = m.governing, m.status not in (NOT_SUPPORTED, NEEDS_STEEL)
        section = (m.inputs or {}).get("section") or {}
        rows.append({
            "frame": m.frame, "section": section.get("name"), "code": m.code, "status": m.status,
            "ratio": m.ratio if complete else None,
            "partial_ratio": None if complete else m.ratio,
            "check": None if g is None else g.name, "clause": None if g is None else g.clause,
            "combination": None if g is None else g.combination, "location": _where(g),
            "reason": m.needed if m.status == NEEDS_STEEL else m.reason,
        })
    return rows


_ZONES = (("i", "end i"), ("m", "middle"), ("j", "end j"))


def reinforcement_rows(report: DesignReport) -> List[Dict[str, object]]:
    """Needed and given reinforcement of the concrete members: longitudinal bars by zone, stirrups and ties, in mm²,
    mm²/m and mm. The needed values are those of the checks. For the bars of a column it is only the least area: its layout is
    checked with the forces."""
    rows: List[Dict[str, object]] = []

    def add(m, what, need, given, unit, at_most=False):
        if need is None:
            return
        enough = given is not None and (given <= need * (1.0 + 1e-9) if at_most else given >= need * (1.0 - 1e-9))
        rows.append({"frame": m.frame, "section": m.inputs["section"]["name"], "reinforcement": what, "needed": round(need, 1),
                     "given": None if given is None else round(given, 1), "unit": unit,
                     "result": "not given" if given is None else "enough" if enough else "not enough"})

    for m in report.members.values():
        rebar = ((m.inputs or {}).get("section") or {}).get("rebar")
        if not rebar:
            continue
        values: Dict[str, Dict[str, float]] = {}
        for c in m.checks:
            values.setdefault(c.name, {}).update(c.values)
        for face in ("top", "bottom"):
            v = {**values.get(f"{face} steel area", {}), **values.get(f"{face} steel", {})}
            for z, text in _ZONES:
                add(m, f"{face} bars, {text}", v.get(f"As,req {z}"), rebar[f"{face}_{z}"], "mm²")
        if rebar["kind"] == "column":
            v = values.get("longitudinal steel", {})
            add(m, "all bars, least area", v.get("As,min"), v.get("As"), "mm²")
        ties = {k: x for name in ("stirrup limits", "stirrups", "tie limits", "ties") for k, x in values.get(name, {}).items()}
        for key, axis in (("asw,req", 2), ("asw,req 2", 2), ("asw,req 3", 3)):
            legs, d, s = rebar[f"tie_legs_{axis}"], rebar["tie_diameter"], rebar["tie_spacing"]
            given = None if None in (legs, d, s) else legs * math.pi * d ** 2 / 4.0 / s * 1000.0
            what = "stirrup legs" if key == "asw,req" else f"tie legs parallel to axis {axis}"
            add(m, what, None if key not in ties else ties[key] * 1000.0, given, "mm²/m")
        add(m, "largest spacing of stirrups or ties", ties.get("s,max"), rebar["tie_spacing"], "mm", at_most=True)
    return rows


def member_details(report: DesignReport, frame: str) -> Dict[str, object]:
    """Input data, forces and every check of one member. Demand, capacity and internal forces are in
    kN, kNm, MPa; the intermediate values stay in N, mm, MPa, the units of the code formulas."""
    if frame not in report.members:
        raise KeyError(f"Frame '{frame}' is not in the design report")
    m = report.members[frame]
    checks = []
    for c in m.checks:
        checks.append({
            "name": c.name, "clause": c.clause, "status": c.status, "ratio": c.ratio,
            "demand": _in_report_unit(c.demand, c.quantity),
            "capacity": _in_report_unit(c.capacity, c.quantity),
            "combination": c.combination, "location": _where(c), "reason": c.reason,
            "forces": None if c.forces is None else
            {k: _in_report_unit(v, FORCE_QUANTITY[k]) for k, v in c.forces.items()},
            "forces_at": _in_report_unit(c.station, "length"),
            "values": dict(c.values),
        })
    g = m.governing
    return {"frame": m.frame, "code": m.code, "status": m.status, "reason": m.reason, "needed": m.needed,
            "governing": None if g is None else g.name, "inputs": m.inputs, "checks": checks}


# ------------------------------------------------------------------------------ HTML
_CSS = """
body { font: 13px/1.45 "Segoe UI", Arial, sans-serif; color: #1c2733; margin: 24px auto; max-width: 1080px;
  padding: 0 16px; background: #fff; }
h1 { font-size: 22px; margin: 0 0 4px; } h2 { font-size: 17px; margin: 28px 0 8px; }
h3 { font-size: 15px; margin: 24px 0 6px; } h4 { font-size: 13px; margin: 14px 0 4px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; }
th, td { border: 1px solid #c9d2dc; padding: 3px 7px; text-align: left; vertical-align: top; }
th { background: #eef2f6; font-weight: 600; } .pairs th { width: 170px; } td.n { text-align: right; white-space: nowrap; }
.pass { color: #14653a; font-weight: 600; } .fail { color: #b3261e; font-weight: 600; }
.ns { color: #8a5300; font-weight: 600; } .steel { color: #6b3fa0; font-weight: 600; } .note { color: #52606d; } .check { break-inside: avoid; }
.values { font-size: 12px; } .values span { display: inline-block; margin-right: 16px; }
thead { display: table-header-group; } a { color: inherit; }
@media print { body { margin: 0; max-width: none; font-size: 10.5px; } }
"""
_CLASS = {PASS: "pass", FAIL: "fail", NOT_SUPPORTED: "ns", NEEDS_STEEL: "steel"}


def _text(v) -> str:
    return "–" if v is None or v == "" else escape(str(v))


def _number(v) -> str:
    """Number with 5 significant digits (other values as text)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return _text(v)
    if v == 0.0:
        return "0"                      # also -0.0
    if not 1e-3 <= abs(v) < 1e6:
        return f"{v:.4e}"
    return f"{v:.5g}"


def ratio_text(r: float) -> str:
    """Ratio with 3 decimals, rounded up, so that a ratio above 1 is never shown as 1.000."""
    return f"{math.ceil(r * 1000.0 - 1e-9) / 1000.0:.3f}"


def _quantity(q: Optional[Dict[str, object]]) -> str:
    return "–" if q is None else f"{_number(q['value'])} {escape(str(q['unit']))}".rstrip()


def _status(s: str) -> str:
    return f'<span class="{_CLASS[s]}">{escape(s)}</span>'


def _pairs(rows) -> str:
    """Two-column table of (label, html) rows."""
    return '<table class="pairs">' + "".join(f"<tr><th>{escape(k)}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"


def _header_html(r: DesignReport) -> str:
    n = {s: sum(m.status == s for m in r.members.values()) for s in (PASS, FAIL, NOT_SUPPORTED, NEEDS_STEEL)}
    parameters = ", ".join(f"{escape(str(k))} = {_number(v)}" for k, v in r.parameters.items())
    return (f"<h1>{APP_NAME} design report</h1>" + _pairs([
        ("Model", _text(r.model)), ("Code", _text(r.code)), ("Load combinations", _text(r.basis)),
        ("Checked combinations", _text(", ".join(r.combinations)) if not r.definitions else f"{len(r.combinations)}, listed below"),
        ("Parameters", parameters or "–"), ("Model units", _text(r.units)),
        (f"{APP_NAME} version", _text(r.version)), ("Date", _text(r.date)),
        ("Members", f"{len(r.members)}: {n[PASS]} pass, {n[FAIL]} fail, "
                    f"{n[NOT_SUPPORTED]} not supported"
                    + (f", {n[NEEDS_STEEL]} need reinforcement" if n[NEEDS_STEEL] else ""))])
        + f'<p class="note">{escape(DISCLAIMER)}</p>')


def _combinations_html(r: DesignReport) -> str:
    """The checked combinations with their factors (a report saved by an older version does not have them)."""
    if not r.definitions:
        return ""
    return ("<h2>Load combinations</h2><table><thead><tr><th>Combination</th><th>Load cases and factors</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{_text(k)}</td><td>{_text(v)}</td></tr>" for k, v in r.definitions.items()) + "</tbody></table>")


def _summary_html(r: DesignReport, ids: Dict[str, str]) -> str:
    out = ["<h2>Summary</h2><table><thead><tr>" + "".join(
        f"<th>{h}</th>" for h in ("Member", "Section", "Status", "Ratio", "Governing check", "Clause",
                                  "Combination", "Location")) + "</tr></thead><tbody>"]
    for row in summary_rows(r):
        name = f'<a href="#{ids[row["frame"]]}">{_text(row["frame"])}</a>'
        head = f"<tr><td>{name}</td><td>{_text(row['section'])}</td><td>{_status(row['status'])}</td>"
        if row["status"] in (NOT_SUPPORTED, NEEDS_STEEL):
            note = ("Needed: " if row["status"] == NEEDS_STEEL else "Not checked completely: ") + f"{_text(row['reason'])}."
            if row["partial_ratio"] is not None:
                fails = " (fails)" if row["partial_ratio"] > 1.0 else ""
                note += (f" Largest ratio of the checks that could be made: "
                         f"{ratio_text(row['partial_ratio'])}{fails}, {_text(row['check'])}.")
            out.append(head + f'<td class="n">–</td><td colspan="4">{note}</td></tr>')
        else:
            # the notes after the clause number are in the member details
            row["clause"] = str(row["clause"]).split(";")[0]
            out.append(head + f'<td class="n">{ratio_text(row["ratio"])}</td>' + "".join(
                f"<td>{_text(row[k])}</td>" for k in ("check", "clause", "combination", "location"))
                + "</tr>")
    return "".join(out) + "</tbody></table>"


def _reinforcement_html(r: DesignReport) -> str:
    rows = reinforcement_rows(r)
    if not rows:
        return ""
    keys = ("frame", "section", "reinforcement", "needed", "given", "unit", "result")
    return ("<h2>Reinforcement</h2><table><thead><tr>" + "".join(f"<th>{k.capitalize()}</th>" for k in keys) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td class="n">{row[k]:.0f}</td>' if isinstance(row[k], float) else f"<td>{_text(row[k])}</td>"
                                       for k in keys) + "</tr>" for row in rows) + "</tbody></table>")


def _inputs_html(inputs: Dict[str, object]) -> str:
    sec, mat, des = (inputs.get(k) or {} for k in ("section", "material", "design"))

    def props(d, units):
        return ", ".join(f"{k} = {_number(d[k])} {u}" for k, u in units if d.get(k) is not None)

    dims = ", ".join(f"{escape(k.replace('_', ' '))} {_number(v)} mm" for k, v in (sec.get("dims") or {}).items())
    rows = [("Length", _quantity(_in_report_unit(inputs.get("length"), "length"))),
            ("Section", _text(sec.get("name")) + (f"; {dims}" if dims else "")),
            ("Section properties", props(sec, _SECTION_UNITS) or "–")]
    if sec.get("source"):
        rows.append(("Section source", _text(sec["source"])))
    if sec.get("rebar"):
        rows.append(("Reinforcement", ", ".join(
            f"{escape(k.replace('_', ' '))} {_number(v)} {_REBAR_UNITS.get(k, '')}".rstrip()
            for k, v in sec["rebar"].items() if v is not None)))
    rows += [("Material", "; ".join(t for t in (_text(mat.get("name")), props(mat, _MATERIAL_UNITS),
                                               f"steel grade {escape(mat['grade'])}" if mat.get("grade") else "",
                                               ", ".join(f"{text} {escape(mat[k])}" for k, text in (
                                                   ("concrete_class", "concrete class"), ("rebar_grade", "reinforcement"), ("tie_grade", "stirrups"))
                                                   if mat.get(k))) if t)),
             ("Design data (Lcr = k l L)", ", ".join(
                 f"{escape(k)} = {'not given' if v is None else _number(v)}"
                 for k, v in des.items()) or "–")]
    return _pairs(rows)


def _member_html(r: DesignReport, m: MemberResult, anchor: str) -> str:
    d = member_details(r, m.frame)
    out = [f'<section class="member" id="{anchor}"><h3>Member {_text(m.frame)}: {_status(m.status)}</h3>']
    if d["reason"]:
        out.append(f'<p class="ns">Not checked completely: {_text(d["reason"])}</p>')
    if d["needed"]:
        out.append(f'<p class="steel">Needed: {_text(d["needed"])}</p>')
    if d["inputs"]:
        out.append("<h4>Input data</h4>" + _inputs_html(d["inputs"]))
    out.append("<h4>Checks</h4>")
    for c in d["checks"]:
        mark = " (governing)" if c["name"] == d["governing"] else ""
        rows = [("Clause", _text(c["clause"])), ("Result", _status(c["status"]) + (
            f", ratio {ratio_text(c['ratio'])}" if c["ratio"] is not None else f": {_text(c['reason'])}"))]
        if c["demand"] is not None:
            rows.append(("Demand / capacity", f"{_quantity(c['demand'])} / {_quantity(c['capacity'])}"))
        rows.append(("Combination, location", f"{_text(c['combination'])}, {_text(c['location'])}"))
        if c["forces"] is not None:
            rows.append((f"Forces at {c['forces_at']['value']:.3f} {c['forces_at']['unit']}",
                         ", ".join(f"{k} = {_quantity(v)}" for k, v in c["forces"].items())))
        if c["values"]:
            rows.append(("Values (N, mm, MPa)", '<div class="values">' + "".join(
                f"<span>{escape(str(k))} = {_number(v)}</span>" for k, v in c["values"].items()) + "</div>"))
        out.append(f'<div class="check"><h4>{_text(c["name"])}{mark}</h4>{_pairs(rows)}</div>')
    return "".join(out) + "</section>"


def member_html(report: DesignReport, frame: str) -> str:
    """Input data and checks of one member as an HTML fragment (for the interface)."""
    if frame not in report.members:
        raise KeyError(f"Frame '{frame}' is not in the design report")
    return _member_html(report, report.members[frame], "member")


def to_html(report: DesignReport) -> str:
    """The whole report as one HTML page (no scripts, no external files)."""
    ids = {f: f"m{k}" for k, f in enumerate(report.members)}
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{APP_NAME} design report {escape(report.model)}</title><style>{_CSS}</style></head><body>"
            + _header_html(report) + _combinations_html(report) + _summary_html(report, ids) + _reinforcement_html(report) + "<h2>Member details</h2>"
            + "\n".join(_member_html(report, m, ids[f]) for f, m in report.members.items())
            + "</body></html>\n")
