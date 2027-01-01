"""Load combinations to TCVN 2737:2023 (roadmap step 13.1b).

No published worked example of the generator was found (decision of the user, 2026-12-24: compare with the
factors printed in the standard). References: formulas (1), (2) of 6.2 and the factors printed in
6.3 (1.0; 0.95), 6.4 (1.0; 0.9; 0.7), 6.5 (0.5; 0.3), Table H.1, 4.2b, 7.3 and Table 1; and the largest effect over
all combinations against the closed form: by the rearrangement inequality the worst order of the
loads is that of their effects.
"""
import dataclasses
import random

import pytest

from rafistruct import Analysis, LoadAction, Material, Model, Section
from rafistruct.combinations_tcvn2737 import (GAMMA_N, LOAD_KINDS, CombinationSettings, cases_without_action, generate,
                                              replace_combinations)
from rafistruct.design import design_combinations


def _model(**actions):
    m = Model("m", "kN-m")
    for name, a in actions.items():
        m.add_load_case(name)
        m.set_load_action(name, a)
    return m


def _kind(label, **kw):
    return dataclasses.replace(LOAD_KINDS[label][0], **kw)


LIVE = "Floor and roof live load, areas of Table 4"


def _factors(combos, prefix):
    return [c.factors for c in combos if c.name.rstrip("0123456789") == prefix]


def _has(rows, **factors):
    return any(set(r) == set(factors) and all(r[k] == pytest.approx(v, rel=1e-12) for k, v in factors.items())
               for r in rows)


def test_dead_live_and_wind():
    """Steel frame: G steel, live load, two wind directions, class C3."""
    m = _model(G=_kind("Self-weight: steel"), L=_kind(LIVE), WX=_kind("Wind"), WY=_kind("Wind"))
    combos = generate(m, CombinationSettings(gamma_n=1.15))
    b = _factors(combos, "TCVN-B")
    n = 1.15
    assert _has(b, G=n * 1.05)
    assert _has(b, G=n * 1.05, L=n * 1.3)
    assert _has(b, G=n * 1.05, L=n * 1.3, WX=n * 2.1 * 0.9)            # live load leads
    assert _has(b, G=n * 1.05, L=n * 1.3 * 0.9, WX=n * 2.1)            # wind leads
    assert _has(b, G=n * 0.9, WY=n * 2.1)                              # uplift, 7.3
    assert not any({"WX", "WY"} <= set(f) for f in b)                  # 6.6a
    # 2 x (1 + L + 2 W + 2 x 2 L with W)
    assert len(b) == 2 * (1 + 1 + 2 + 4)
    s = _factors(combos, "TCVN-SLS")
    assert _has(s, G=1.0, L=1.0, WX=0.9) and _has(s, G=1.0, L=0.9, WX=1.0) and len(s) == 8
    assert _factors(combos, "TCVN-SLSL") == [{"G": 1.0}, {"G": 1.0, "L": 0.35}]
    assert {c.basis for c in combos if "SLS" in c.name} == {None}
    assert {c.basis for c in combos if "SLS" not in c.name} == {"TCVN2737"}


def test_special_combinations():
    """(2): one special load, no gamma_n, 0.5 and 0.3."""
    m = _model(G=_kind("Self-weight: concrete (above 1600 kg/m³), masonry, wood"), Q=_kind("Temporary partitions"),
               L=_kind(LIVE), W=_kind("Wind"), A=LoadAction("special", 1.0), B=LoadAction("special", 1.0))
    s = _factors(generate(m, CombinationSettings(gamma_n=1.15)), "TCVN-S")
    assert _has(s, G=1.1, Q=1.2, L=1.3 * 0.5, W=2.1 * 0.3, A=1.0)
    assert _has(s, G=1.1, Q=1.2, L=1.3 * 0.3, W=2.1 * 0.5, A=1.0)
    assert _has(s, G=0.9, W=2.1 * 0.5, B=1.0)
    assert _has(s, G=1.1, Q=1.2 * 0.95, L=1.3 * 0.35, W=2.1 * 0.5, A=1.0)    # reduced value as long-term load, 5.4h
    assert all(("A" in f) != ("B" in f) for f in s)


def test_factors_of_the_places():
    """6.3 and 6.4 with three long-term and four short-term loads."""
    m = _model(**{f"Q{i}": LoadAction("long_term", 1.0) for i in range(3)},
               **{f"T{i}": LoadAction("short_term", 1.0) for i in range(4)})
    b = _factors(generate(m, CombinationSettings(serviceability=False)), "TCVN-B")
    full = [f for f in b if len(f) == 7]
    assert len(full) == 3 * 4 * 3
    for f in full:
        assert sorted(f[f"Q{i}"] for i in range(3)) == [0.95, 0.95, 1.0]
        assert sorted(f[f"T{i}"] for i in range(4)) == [0.7, 0.7, 0.9, 1.0]


@pytest.mark.parametrize("seed", range(6))
def test_worst_effect_against_closed_form(seed):
    """Random effects of either sign. Worst value of (1): gamma_n (G gamma_f or 0.9 + the unfavourable loads in
    falling order times 1.0; 0.9; 0.7 and 1.0; 0.95)."""
    rng = random.Random(seed)
    gf = {"G": 1.05, "Q1": 1.2, "Q2": 1.05, "L": 1.3, "R": 1.3, "W1": 2.1, "W2": 2.1, "T": 1.1}
    kind = {"G": "permanent", "Q1": "long_term", "Q2": "long_term"}
    m = _model(**{k: LoadAction(kind.get(k, "short_term"), v, group="W" if k[0] == "W" else None)
                  for k, v in gf.items()})
    e = {k: rng.uniform(-10, 10) for k in gf}
    combos = [f for f in _factors(generate(m, CombinationSettings(1.15)), "TCVN-B")]
    got = max(sum(e[c] * v for c, v in f.items()) for f in combos)
    d = {k: max(e[k] * gf[k], 0.0) for k in gf}
    long = sorted((d["Q1"], d["Q2"]), reverse=True)
    short = sorted((d["L"], d["R"], max(d["W1"], d["W2"]), d["T"]), reverse=True)
    want = 1.15 * (max(e["G"] * 1.05, e["G"] * 0.9) + sum(a * p for a, p in zip(long, (1.0, 0.95)))
                   + sum(a * p for a, p in zip(short, (1.0, 0.9, 0.7, 0.7))))
    assert got == pytest.approx(want, rel=1e-12)


def test_table_values():
    """Table H.1; Table 1; Table 3; 8.3.5; 8.5.5; 9.8; 10.1.6."""
    assert GAMMA_N == {"C1": 0.87, "C2": 1.0, "C3": 1.15}
    by_clause = {c: a.gamma_f for a, c in LOAD_KINDS.values()}
    assert by_clause["Table 1, 1a"] == 1.05 and by_clause["Table 1, 1b"] == 1.1 and by_clause["Table 1, 2b"] == 1.15
    assert by_clause["8.3.5a, 8.3.3"] == 1.3 and by_clause["10.1.6, 6.6a"] == 2.1 and by_clause["9.8"] == 1.2
    for label, (a, _) in LOAD_KINDS.items():
        assert a.check(label) is a


def _beam():
    m = Model("m", "kN-m")
    m.add_material(Material("S", 2.06e8, 0.3, 77.0, fy=355e3))
    m.add_section(Section.i_shape("I", "S", 0.3, 0.15, 0.01, 0.007))
    m.add_node("A", 0, 0, 0, (True,) * 4 + (False, False))
    m.add_node("B", 6, 0, 0, (True, True, True, False, False, False))
    m.add_frame("F", "A", "B", "I")
    m.add_load_case("G", self_weight=1.0)
    m.add_load_case("L")
    m.add_distributed_load("L", "F", "Gravity", 10.0)
    m.set_load_action("G", _kind("Self-weight: steel"))
    m.set_load_action("L", _kind(LIVE))
    return m


def test_combinations_in_the_model(tmp_path):
    m = _beam()
    m.add_combination("MINE", {"G": 1.0})
    assert len(replace_combinations(m, CombinationSettings(0.87))) == len(m.combinations) - 1
    names = list(m.combinations)
    replace_combinations(m, CombinationSettings(0.87))                    # a second run does not add to the first
    assert list(m.combinations) == names and names[0] == "MINE"
    a = Analysis(m).run()
    c = next(c for c in m.combinations.values() if c.basis and c.factors.get("L"))
    weight = 77.0 * m.sections["I"].A * 6.0
    total = 0.87 * (1.05 * weight + 1.3 * 10.0 * 6.0)
    assert a.base_reaction(c.name)[2] == pytest.approx(total, rel=1e-9)
    assert {x.label for x in design_combinations(m, a, "TCVN2737")} == {n for n in names if n.startswith("TCVN-B")}
    m.save(tmp_path / "m.json")
    back = Model.load(tmp_path / "m.json")
    assert back.load_cases["L"].action == m.load_cases["L"].action and back.combinations == m.combinations
    old = m.to_dict()
    for x in old["load_cases"]:
        del x["action"]
    assert cases_without_action(Model.from_dict(old)) == ["G", "L"]


def test_errors():
    with pytest.raises(ValueError, match="No load case has a load type"):
        generate(_model())
    m = _model(G=LoadAction("permanent", 1.1), W=LoadAction("short_term", 2.1, group="X"))
    with pytest.raises(ValueError, match="gamma_n must be between 0.87"):
        generate(m, CombinationSettings(gamma_n=0.5))
    with pytest.raises(ValueError, match="'Q': group 'X' holds loads of different types"):
        m.add_load_case("Q")
        m.load_cases["Q"].action = LoadAction("long_term", 1.0, group="X")
        generate(m)
    m = _model(**{f"T{i}": LoadAction("short_term", 1.0) for i in range(8)})
    with pytest.raises(ValueError, match="More than 100 combinations"):
        generate(m, CombinationSettings(limit=100))
    m = _model(G=LoadAction("permanent", 1.1), W=LoadAction("short_term", 2.1))
    replace_combinations(m)
    m.add_combination("ENV", {"TCVN-B4": 1.0}, "envelope")
    m.set_load_action("W", None)
    with pytest.raises(ValueError, match="'ENV' uses 'TCVN-B4'"):
        replace_combinations(m)
    m.load_cases["W"].analysis = "nonlinear_static"
    m.set_load_action("W", LoadAction("short_term", 2.1))
    with pytest.raises(ValueError, match="'W': the results of a nonlinear case"):
        generate(m)
    for bad, text in ((LoadAction("dead", 1.0), "type 'dead' is not one of"), (LoadAction("permanent", 0.0), "must be > 0"),
                      (LoadAction("permanent", 1.1, reduced=0.5), "only a short-term load"),
                      (LoadAction("permanent", 1.1, group="A"), "cannot be in a group")):
        with pytest.raises(ValueError, match=text):
            m.set_load_action("G", bad)


def test_dialog(monkeypatch):
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from rafistruct.gui import dialogs
    from rafistruct.gui.document import Document
    app = QApplication.instance() or QApplication([])
    doc = Document(_beam())
    doc.model.set_load_action("L", None)
    d = dialogs.Tcvn2737Dialog(doc)
    k = d.table.cellWidget(1, 1)
    k.setCurrentText(LIVE)
    k.activated.emit(k.currentIndex())
    d.gamma_n.setEditText("1,2")
    d.accept()
    assert doc.model.load_cases["L"].action == LOAD_KINDS[LIVE][0]
    want = generate(doc.model, CombinationSettings(1.2))
    assert list(doc.model.combinations.values()) == want and want[1].factors["L"] == pytest.approx(1.2 * 1.3)
    # opening and closing a combination keeps every digit of its factors
    e = dialogs.ComboEditDialog(doc, want[1])
    assert e.factors() == want[1].factors
    # refused: a message, and the model stays as it was
    shown = []
    monkeypatch.setattr(dialogs, "warn", lambda _, text: shown.append(text))
    d = dialogs.Tcvn2737Dialog(doc)
    d.table.cellWidget(0, 3).setText("0")
    d.accept()
    assert shown == ["Load case 'G' action: gamma_f must be > 0, got 0.0"]
    assert doc.model.load_cases["G"].action.gamma_f == 1.05
    assert app is not None
