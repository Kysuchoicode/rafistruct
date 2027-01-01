"""Load combinations to EN 1990 and ASCE 7-16 (roadmap step 15.4), against published examples.

- [MSB3] Steel Buildings in Europe, Multi-Storey Steel Buildings, Part 3: Actions (ArcelorMittal, Peiner Traeger, Corus, 2010),
  3.2.3 (page 3-5) and 3.3 (pages 3-6, 3-7): written out combinations with the recommended factors of EN 1990.
- [P364] SCI P364, Steel Building Design: Worked Examples - Open Sections, Example 2, sheet 3 (page 11): (6.10b) of the UK National Annex.
- [P399] SCI P399, Design of Steel Portal Frame Buildings to Eurocode 3, Table 4.6: factors to (6.10) with the UK values, and the rule
  that imposed roof loads are not combined with wind or snow (EN 1991-1-1).
- [Segui] W. T. Segui, Steel Design, Problem 2.1, as solved on magedkamel.com ("A solved problem for load combination"): a column
  with D 109, L 46, Lr 19, S 20 kips, with the factor 0.5 on L.
- [WebStructural] "Load Combinations: ASCE 7-16 LRFD and ASD", webstructural.com, worked example of a roof beam: D 120, Lr 160,
  S 200, wind +80 or -200 lb/ft.

And the largest effect over all combinations of random loads against the closed form of the expressions.
"""
import dataclasses
import random

import pytest

from rafistruct import ActionASCE7, ActionEN1990, Analysis, Model
from rafistruct import combinations_asce7 as asce
from rafistruct import combinations_en1990 as en
from rafistruct.design import design_combinations
from test_combinations_tcvn2737 import _beam, _factors, _has


def _en(**kinds):
    """Model with one load case for every name; a label of LOAD_KINDS or an action."""
    m = Model("m", "kN-m")
    for name, k in kinds.items():
        m.add_load_case(name)
        m.set_action_en1990(name, dataclasses.replace(en.LOAD_KINDS[k][0]) if isinstance(k, str) else k)
    return m


def _asce(**kinds):
    m = Model("m", "kip-ft")
    for name, k in kinds.items():
        m.add_load_case(name)
        m.set_action_asce7(name, dataclasses.replace(asce.LOAD_KINDS[k][0]) if isinstance(k, str) else k)
    return m


OFFICE, SNOW = "Imposed, B: offices", "Snow, altitude up to 1000 m"


# ---------------------------------------------------------------- EN 1990
def test_expression_6_10_published():
    """[MSB3] page 3-5: 1.35 G + 1.5 S + 0.9 W and 1.35 G + 1.5 W + 0.75 S; [P399] Table 4.6: the same factors, and 1.0 G + 1.5 W for uplift."""
    c = en.generate(_en(G="Permanent", S=SNOW, W="Wind", H="Imposed, H: roofs"))
    u = _factors(c, "EN-ULS")
    assert _has(u, G=1.35, S=1.5, W=0.9) and _has(u, G=1.35, S=0.75, W=1.5)
    assert _has(u, G=1.35, S=1.5) and _has(u, G=1.35, H=1.5) and _has(u, G=1.0, W=1.5) and _has(u, G=1.35)
    assert not any("H" in f and {"S", "W"} & set(f) for f in u)
    # G alone, S, W, H, S + W twice, each with 1.35 and 1.0
    assert len(u) == 2 * 6
    assert {x.basis for x in c if x.name.startswith("EN-ULS")} == {"EN1990"}
    assert {x.basis for x in c if not x.name.startswith("EN-ULS")} == {None}


def test_serviceability_published():
    """[MSB3] 3.3.2 to 3.3.4: G + S + 0.6 W, G + S + 0.7 Q; G + 0.2 S, G + 0.2 S + 0.3 Q; G + 0.3 Q."""
    c = en.generate(_en(G="Permanent", S=SNOW, W="Wind", Q=OFFICE))
    char, freq, qp = (_factors(c, p) for p in ("EN-CHAR", "EN-FREQ", "EN-QP"))
    assert _has(char, G=1.0, S=1.0, W=0.6) and _has(char, G=1.0, S=1.0, Q=0.7)
    assert _has(freq, G=1.0, S=0.2) and _has(freq, G=1.0, S=0.2, Q=0.3) and _has(freq, G=1.0, Q=0.5) and _has(freq, G=1.0, W=0.2, Q=0.3)
    assert qp == [{"G": 1.0}, {"G": 1.0, "Q": 0.3}]


def test_expression_6_10b_published():
    """[P364] Example 2: 0.925 x 1.35 x 15 + 1.5 x 30 = 63.7 kN/m and 0.925 x 1.35 x 40 + 1.5 x 50 = 125.0 kN."""
    s = en.CombinationSettings("6.10a/b", xi=0.925, serviceability=False)
    c = en.generate(_en(G="Permanent", Q=OFFICE), s)
    a, b = _factors(c, "EN-ULSA"), _factors(c, "EN-ULSB")
    assert _has(a, G=1.35, Q=1.05) and _has(a, G=1.35)
    for g, q, want, digit in ((15.0, 30.0, 63.7, 0.05), (40.0, 50.0, 125.0, 0.05)):
        assert max(f.get("G", 0) * g + f.get("Q", 0) * q for f in b) == pytest.approx(want, abs=digit)
        # (6.10b) governs unless the permanent action is above 4.5 times the variable one
        assert max(f.get("G", 0) * g + f.get("Q", 0) * q for f in a) < want


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("expression", en.EXPRESSIONS)
def test_worst_effect_against_closed_form(seed, expression):
    """Random effects of either sign: gamma_G is 1.35 or 1.0, every unfavourable variable action counts with psi_0 and the leading one,
    where there is one, gains the most from 1 - psi_0."""
    r = random.Random(seed)
    m = _en(G1="Permanent", G2="Permanent", Q="Imposed, E: storage", B=OFFICE, W1="Wind", W2="Wind", T="Temperature (not fire)", S=SNOW)
    e = {k: r.uniform(-10, 10) for k in m.load_cases}
    combos = [c.factors for c in en.generate(m, en.CombinationSettings(expression)) if c.basis]
    got = max(sum(e[k] * f for k, f in c.items()) for c in combos)
    psi = {"Q": 1.0, "B": 0.7, "W": 0.6, "T": 0.6, "S": 0.5}
    d = {"Q": e["Q"], "B": e["B"], "W": max(e["W1"], e["W2"]), "T": e["T"], "S": e["S"]}
    d = {k: max(v, 0.0) for k, v in d.items()}
    G = e["G1"] + e["G2"]
    base = 1.5 * sum(psi[k] * v for k, v in d.items())
    lead = 1.5 * max((1.0 - psi[k]) * v for k, v in d.items())
    if expression == "6.10":
        want = max(1.35 * G, G) + base + lead
    else:
        want = max(max(1.35 * G, G) + base, max(0.85 * 1.35 * G, G) + base + lead)
    assert got == pytest.approx(want, rel=1e-12)


def test_recommended_values_en1990():
    """EN 1990:2002 Table A1.1, all rows; Table A1.2(B)."""
    want = {"A:": (0.7, 0.5, 0.3), "B:": (0.7, 0.5, 0.3), "C:": (0.7, 0.7, 0.6), "D:": (0.7, 0.7, 0.6), "E:": (1.0, 0.9, 0.8), "F:": (0.7, 0.7, 0.6),
            "G:": (0.7, 0.5, 0.3), "H:": (0.0, 0.0, 0.0), "up to 1000 m": (0.5, 0.2, 0.0), "above 1000 m": (0.7, 0.5, 0.2), "Wind": (0.6, 0.2, 0.0),
            "Temperature": (0.6, 0.5, 0.0)}
    for text, psi in want.items():
        a, = [a for label, (a, _) in en.LOAD_KINDS.items() if text in label]
        assert (a.psi0, a.psi1, a.psi2) == psi
    s = en.CombinationSettings()
    assert (s.gamma_g_sup, s.gamma_g_inf, s.gamma_q, s.xi) == (1.35, 1.0, 1.5, 0.85)


# ---------------------------------------------------------------- ASCE 7-16
def _effects(combos, loads):
    return [sum(loads[k] * v for k, v in c.items()) for c in combos]


def test_column_of_segui():
    """[Segui] Problem 2.1: 152.6, 214.4 and 163.8 kips for combinations 1, 2 and 4 (4 with W = 0). Combination 2 governs. For combination 3 the
    page prints 1.2 (109) + 1.6 (20) + 0.5 (46) = 194.8, but these terms add up to 185.8: only its factors are compared."""
    L = "Live load L up to 100 psf (4.79 kPa), no garage or public assembly"
    loads = {"D": 109.0, "L": 46.0, "Lr": 19.0, "S": 20.0}
    m = _asce(D="Dead load D", L=L, Lr="Roof live load Lr", S="Snow load S", W="Wind load W (strength level)")
    c = _factors(asce.generate(m), "ASCE-U")
    v = {tuple(sorted(f.items())): x for f, x in zip(c, _effects(c, {**loads, "W": 0.0}))}
    assert v[(("D", 1.4),)] == pytest.approx(152.6)
    assert v[(("D", 1.2), ("L", 1.6), ("S", 0.5))] == pytest.approx(214.4)
    assert (("D", 1.2), ("L", 0.5), ("S", 1.6)) in v
    assert v[(("D", 1.2), ("L", 0.5), ("S", 0.5), ("W", 1.0))] == pytest.approx(163.8)
    assert max(v.values()) == pytest.approx(214.4)


def test_roof_beam_of_webstructural():
    """[WebStructural] 168, 244 (1.2 D + 0.5 S), 504, 324 lb/ft for combinations 1 to 4 and -92 for 0.9 D + 1.0 W with uplift."""
    m = _asce(D="Dead load D", Lr="Roof live load Lr", S="Snow load S", WD="Wind load W (strength level)", WU="Wind load W (strength level)")
    c = _factors(asce.generate(m), "ASCE-U")
    e = _effects(c, {"D": 120.0, "Lr": 160.0, "S": 200.0, "WD": 80.0, "WU": -200.0})
    v = {tuple(sorted(f.items())): x for f, x in zip(c, e)}
    assert v[(("D", 1.4),)] == pytest.approx(168.0)
    assert v[(("D", 1.2), ("S", 1.6), ("WD", 0.5))] == pytest.approx(504.0) == max(e)
    assert v[(("D", 1.2), ("S", 0.5), ("WD", 1.0))] == pytest.approx(324.0)
    assert v[(("D", 0.9), ("WU", 1.0))] == pytest.approx(-92.0) == min(e)
    assert not any({"WD", "WU"} <= set(f) or {"Lr", "S"} <= set(f) for f in c)


@pytest.mark.parametrize("seed", range(8))
def test_worst_effect_asce7_against_closed_form(seed):
    """Random effects of either sign against the five expressions of 2.3.1, each load acting only where it is unfavourable."""
    r = random.Random(seed)
    m = _asce(D="Dead load D", L1="Live load L", L2=ActionASCE7("live", live_factor=0.5), Lr="Roof live load Lr", S="Snow load S", R="Rain load R",
              W1="Wind load W (strength level)", W2="Wind load W (strength level)")
    e = {k: r.uniform(-10, 10) for k in m.load_cases}
    got = max(_effects([c.factors for c in asce.generate(m)], e))
    p = {k: max(v, 0.0) for k, v in e.items()}
    D, L, Lc = e["D"], p["L1"] + p["L2"], p["L1"] + 0.5 * p["L2"]
    roof, W = max(p["Lr"], p["S"], p["R"]), max(p["W1"], p["W2"])
    rows = [1.4 * D]
    if L:
        rows.append(1.2 * D + 1.6 * L + 0.5 * roof)
    if roof:
        rows.append(1.2 * D + 1.6 * roof + max(Lc, 0.5 * W))
    if W:
        rows += [1.2 * D + W + Lc + 0.5 * roof, 0.9 * D + W]
    # the generator also writes 3 and 4 when the load that gives them their purpose acts favourably, so it may find more than these rows
    assert got >= max(rows) - 1e-12
    if L and roof and W:
        assert got == pytest.approx(max(rows), rel=1e-12)


# ---------------------------------------------------------------- in the model
def test_combinations_in_the_model(tmp_path):
    """The three codes side by side; design basis; equilibrium; file; files of older versions."""
    m = _beam()
    m.add_combination("MINE", {"G": 1.0})
    m.set_action_en1990("G", ActionEN1990("permanent"))
    m.set_action_en1990("L", dataclasses.replace(en.LOAD_KINDS[OFFICE][0]))
    m.set_action_asce7("G", ActionASCE7("dead"))
    m.set_action_asce7("L", ActionASCE7("live"))
    en.replace_combinations(m)
    asce.replace_combinations(m)
    names = list(m.combinations)
    en.replace_combinations(m)
    asce.replace_combinations(m)
    assert sorted(m.combinations) == sorted(names) and "MINE" in names
    a = Analysis(m).run()
    weight = 77.0 * m.sections["I"].A * 6.0
    for basis, g, q in (("EN1990", 1.35, 1.5), ("ASCE7", 1.2, 1.6)):
        c, = [c for c in m.combinations.values() if c.basis == basis and c.factors.get("L") == q and c.factors["G"] == g]
        assert a.base_reaction(c.name)[2] == pytest.approx(g * weight + q * 60.0, rel=1e-9)
        assert {x.label for x in design_combinations(m, a, basis)} == {c.name for c in m.combinations.values() if c.basis == basis}
    m.save(tmp_path / "m.json")
    back = Model.load(tmp_path / "m.json")
    assert back.to_dict() == m.to_dict() and back.load_cases["L"].action_en1990.psi0 == 0.7
    old = m.to_dict()
    for x in old["load_cases"]:
        del x["action_en1990"], x["action_asce7"]
    assert all(lc.action_en1990 is None and lc.action_asce7 is None for lc in Model.from_dict(old).load_cases.values())


def test_errors():
    for module in (en, asce):
        with pytest.raises(ValueError, match="No load case has a load type"):
            module.generate(Model())
    m = _en(G="Permanent", W="Wind")
    for bad, text in (({"xi": 1.2}, "xi must be between 0 and 1"), ({"gamma_g_inf": 1.1}, "gamma_g_inf"), ({"gamma_q": 0.9}, "gamma_q"),
                      ({"expression": "6.11"}, "'6.11' is not one of")):
        with pytest.raises(ValueError, match=text):
            en.generate(m, en.CombinationSettings(**bad))
    for bad, text in ((ActionEN1990("dead"), "type 'dead' is not one of"), (ActionEN1990("snow", 1.2), "psi0 must be between 0 and 1"),
                      (ActionEN1990("permanent", group="A"), "cannot be in a group")):
        with pytest.raises(ValueError, match=text):
            m.set_action_en1990("G", bad)
    for bad, text in ((ActionASCE7("soil"), "type 'soil' is not one of"), (ActionASCE7("live", live_factor=0.7), "live_factor is 1.0, or 0.5"),
                      (ActionASCE7("snow", live_factor=0.5), "live_factor is 1.0, or 0.5"), (ActionASCE7("dead", "A"), "cannot be in a group")):
        with pytest.raises(ValueError, match=text):
            m.set_action_asce7("G", bad)
    m.load_cases["W"].analysis = "nonlinear_static"
    with pytest.raises(ValueError, match="'W': the results of a nonlinear case"):
        en.generate(m)
    m = _en(**{f"Q{i}": OFFICE for i in range(9)})
    with pytest.raises(ValueError, match="More than 100 combinations"):
        en.generate(m, en.CombinationSettings(limit=100))


def test_dialogs(monkeypatch):
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from rafistruct.gui import dialogs
    from rafistruct.gui.document import Document
    app = QApplication.instance() or QApplication([])        # noqa: F841
    doc = Document(_beam())

    def choose(d, row, label):
        k = d.table.cellWidget(row, 1)
        k.setCurrentText(label)
        k.activated.emit(k.currentIndex())
    d = dialogs.En1990Dialog(doc)
    choose(d, 0, "Permanent")
    choose(d, 1, OFFICE)
    d.table.cellWidget(1, 3).setText("0,5")
    d.expression.setCurrentIndex(1)
    d.factors["xi"].setText("0.925")
    d.accept()
    assert doc.model.load_cases["L"].action_en1990 == ActionEN1990("imposed", 0.5, 0.5, 0.3)
    assert list(doc.model.combinations.values()) == en.generate(doc.model, en.CombinationSettings("6.10a/b", xi=0.925)) == d.written
    d = dialogs.Asce7Dialog(doc)
    choose(d, 0, "Dead load D")
    choose(d, 1, "Live load L up to 100 psf (4.79 kPa), no garage or public assembly")
    d.accept()
    assert doc.model.load_cases["L"].action_asce7 == ActionASCE7("live", live_factor=0.5)
    assert [c for c in doc.model.combinations.values() if c.basis == "ASCE7"] == asce.generate(doc.model)
    # refused: a message, and the model stays as it was
    shown, before = [], doc.model.to_dict()
    monkeypatch.setattr(dialogs, "warn", lambda _, text: shown.append(text))
    d = dialogs.En1990Dialog(doc)
    d.table.cellWidget(1, 4).setText("")
    d.accept()
    d.table.cellWidget(1, 4).setText("1.5")
    d.accept()
    assert shown == ["Load case 'L': a variable load needs ψ0, ψ1 and ψ2", "Load case 'L' action (EN 1990): psi1 must be between 0 and 1, got 1.5"]
    assert doc.model.to_dict() == before
