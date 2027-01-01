"""Design spectra of EN 1998-1:2004 and ASCE 7-16, ROADMAP step 16.5.

References, all independent of RafiStruct:
- [1] V. Neophytou, "ETABS manual - Seismic design of steel buildings according to Eurocode 3 & 8. Worked examples - Hand
  calculations", July 2013, 2.2.3, Figure 2.1, p. 26: table T - Sd(T) / g for ag = 0.25 g, ground type B, type 1, q = 4, beta = 0.2.
  Its values at 2.0 s (0.0469) and 2.5 s (0.0300) are printed without the lower bound beta ag = 0.05 that its other long
  periods have. EN 1998-1 (3.15) and (3.16) require the bound, so those two are compared with a bound below them.
- [2] The same, pp. 40-42: ag = 2.452 m/s2 (0.25 g), ground B, q = 1.5, T1 = 0.26 s: Sd = 4.903 m/s2.
- [3] Phung Ngoc Dung, "Exemple de calcul d'ossature en portique en beton arme", chapter 18, University of Liege
  (hdl.handle.net/2268/61649), p. 18-4: ag = 0.15 g, ground C, q = 3.9, T1 = 0.67 s: Sd = 0.099 g.
- [4] E. Carvalho in "Eurocode 8: Seismic Design of Buildings, Worked examples", JRC, EUR 25204 EN, 2012, p. 24, Fig. 1.2.13: ground C,
  q = 1.5: Sd / ag = 0.77 at T = 0.
- [5] "2021 IBC SEAOC Structural/Seismic Design Manual", Vol. 1, Design Example 2 (ASCE 7-16 11.4.6), pp. 3-5: SDS = 0.55 g, SD1 = 0.34 g,
  TL = 8 s: T0 = 0.12 s, TS = 0.62 s and the table T - Sa.
- One mass on a spring, statics: base shear = m Sa(T), with Sa of the tables [1] and [5].
Equilibrium (reaction = inertia force, relative error <= 1e-9) in every model.
"""
import json
import math
import os
import sys
import warnings

import pytest

from rafistruct import FIXED, Analysis, Model
from rafistruct.design.results import NOT_SUPPORTED, PASS
from rafistruct.spectra import Spectrum
from rafistruct.storey_drift import storey_drifts

sys.path.insert(0, os.path.dirname(__file__))
from test_dynamics import G, balance  # noqa: E402
from test_storey_drift import shear_building  # noqa: E402

EC8 = {0.0: 0.2000, 0.1: 0.1917, 0.15: 0.1875, 0.2: 0.1875, 0.4: 0.1875, 0.6: 0.1563, 0.8: 0.1172, 1.0: 0.0938, 1.5: 0.0625,
       3.0: 0.05, 4.0: 0.05, 5.0: 0.05, 6.0: 0.05, 8.0: 0.05, 10.0: 0.05}                         # [1]
EC8_WITHOUT_BOUND = {2.0: 0.0469, 2.5: 0.0300}                                                    # [1]
ASCE = {0.0: 0.22, 0.12: 0.55, 0.62: 0.55, 0.75: 0.45, 1.0: 0.34, 1.5: 0.23, 2.0: 0.17, 4.0: 0.09, 8.0: 0.04, 10.0: 0.03}     # [5]


def ec8(name="EC8", **more):
    return Spectrum(name, "en1998", **{"ag": 0.25, "ground": "B", "q": 4.0, **more}).check()


def asce(name="ASCE"):
    return Spectrum(name, "asce7-16", SDS=0.55, SD1=0.34, TL=8.0).check()


def test_en1998_published_table():
    for T, Sd in EC8.items():
        assert ec8().value(T) == pytest.approx(Sd, abs=0.5001e-4), T            # printed with four decimals
    for T, Sd in EC8_WITHOUT_BOUND.items():
        assert ec8(beta=0.1).value(T) == pytest.approx(Sd, abs=0.5001e-4), T
        assert ec8().value(T) == pytest.approx(0.05, rel=1e-12)                 # beta ag, (3.15) and (3.16)


def test_en1998_single_published_values():
    assert ec8(q=1.5).value(0.26) * 2.452 / 0.25 == pytest.approx(4.903, abs=1.1e-3)              # [2], ag itself is rounded
    assert ec8(ag=0.15, ground="C", q=3.9).value(0.67) == pytest.approx(0.099, abs=0.5e-3)        # [3]
    assert ec8(ag=1.0, ground="C", q=1.5).value(0.0) == pytest.approx(0.77, abs=0.5e-2)           # [4]


def test_en1998_values_of_the_national_annex():
    """The published table again, now with the values of ground B entered by hand and another ground type chosen."""
    s = ec8(ground="D", soil=[1.2, 0.15, 0.5, 2.0])
    for T, Sd in EC8.items():
        assert s.value(T) == pytest.approx(Sd, abs=0.5001e-4), T
    assert s.corner == 0.5 and s.periods == (0.15, 0.5, 2.0)


def test_asce7_16_published_table():
    s = asce()
    assert s.periods == pytest.approx((0.12, 0.62, 8.0), abs=0.5e-2)
    T0, TS, _ = s.periods
    for T, Sa in ASCE.items():
        T = {0.12: T0, 0.62: TS}.get(T, T)                                      # these two rows of the table are T0 and TS, rounded
        assert s.value(T) == pytest.approx(Sa, abs=0.5001e-2), T                # printed with two decimals
    assert s.corner is None


def test_spectra_are_continuous():
    for s in (ec8(), asce()):
        for T in s.periods:
            assert s.value(T * (1 - 1e-9)) == pytest.approx(s.value(T * (1 + 1e-9)), rel=1e-7)


@pytest.mark.parametrize("kind, values, match", [
    ("asce7-16", dict(SDS=0.55, SD1=0.34), "TL is required"),
    ("asce7-16", dict(SDS=0.0, SD1=0.34, TL=8.0), "SDS must be > 0"),
    ("asce7-16", dict(SDS=0.1, SD1=1.0, TL=8.0), "TS = SD1 / SDS = 10 s"),
    ("en1998", dict(ground="B"), "acceleration ag/g is required"),
    ("en1998", dict(ag=0.1, ground="S1"), "ground type 'S1'"),
    ("en1998", dict(ag=0.1, soil=(1.0, 0.2, 0.5)), "four values"),
    ("en1998", dict(ag=0.1, soil=(1.0, 0.6, 0.5, 2.0)), "TB <= TC <= TD"),
    ("en1998", dict(ag=0.1, soil=(1.0, 0.1, 0.5, float("nan"))), "TD must be > 0"),
    ("tcvn9386", dict(ag=0.1, soil=(1.0, 0.1, 0.5, 2.0)), "only for EN 1998-1"),
    ("asce7-22", dict(SDS=0.55, SD1=0.34, TL=8.0), "kind 'asce7-22'"),
])
def test_input_errors(kind, values, match):
    with pytest.raises(ValueError, match=match) as exc:
        Spectrum("S7", kind, **values).check()
    assert "'S7'" in str(exc.value)


def oscillator(spectrum, T, factor=1.0, m=5.0):
    """One mass on a spring along X with the period T."""
    md = Model("one mass", "kN-m")
    md.active_dofs = (True, False, False, False, False, False)
    md.add_node("A", 0.0, 0.0, 0.0, FIXED)
    md.add_node("B", 1.0, 0.0, 0.0, mass=m)
    md.add_link_property("K", (True,) + (False,) * 5, (m * (2.0 * math.pi / T) ** 2, 0, 0, 0, 0, 0))
    md.add_link("L", "A", "B", "K")
    md.add_spectrum(spectrum)
    md.add_spectrum_case("EX", {"X": (spectrum.name, factor)}, eccentricity=0.0)
    return md


@pytest.mark.parametrize("spectrum, T, Sa, digits, factor", [
    (ec8(), 1.0, EC8[1.0], 0.5001e-4, 1.0), (asce(), 1.0, ASCE[1.0], 0.5e-2, 1.0), (asce(), 1.5, ASCE[1.5], 0.5e-2, 1.25 / 8.0)])
def test_base_shear_of_one_mass(spectrum, T, Sa, digits, factor):
    md = oscillator(spectrum, T, factor)                    # factor: Ie / R of ASCE 7-16 12.9.1.2
    with pytest.warns(UserWarning) as said:
        an = Analysis(Model.from_dict(json.loads(json.dumps(md.to_dict())))).run()        # also through the file
    balance(an)
    assert an.modal.periods[0] == pytest.approx(T, rel=1e-9)
    shear = an.base_reaction("EX", springs=True)[0][0]
    assert shear / (5.0 * G * factor) == pytest.approx(Sa, abs=digits)
    text = " ".join(str(w.message) for w in said)
    assert ("12.9.1.4" in text) == (spectrum.kind == "asce7-16")
    assert {"en1998": "EN 1998-1:2004 4.3.2", "asce7-16": "ASCE 7-16 12.8.4.2"}[spectrum.kind] in text


def test_not_for_the_vertical_direction():
    for s, code in ((ec8(), "EN 1998-1:2004"), (asce(), "ASCE 7-16")):
        md = oscillator(s, 1.0)
        with pytest.raises(ValueError, match=f"vertical spectrum of {code} is not supported"):
            md.add_spectrum_case("EZ", {"Z": s.name})


def _drifts(spectrum):
    md = shear_building()
    md.add_spectrum(spectrum)
    md.add_spectrum_case("E", {"X": spectrum.name}, eccentricity=0.0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        an = Analysis(md).run()
    balance(an)
    return storey_drifts(an, "E")


def test_storey_drifts():
    """EN 1998-1 has the clauses of TCVN 9386-1, so the drifts are the same; ASCE 7-16 has others: never a ratio."""
    ec, tcvn = _drifts(ec8("S", ag=0.05)), _drifts(Spectrum("S", ag=0.05, ground="B", q=4.0))
    assert ec == tcvn and any(r.ratio for r in ec)
    rows = _drifts(asce())
    assert rows and all(r.status == NOT_SUPPORTED and r.ratio is None and "12.12" in r.note for r in rows)
    assert PASS not in {r.status for r in rows}


def test_dialog_and_table():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from rafistruct.gui import dynamics_ui as DY
    from rafistruct.gui.document import Document
    from rafistruct.gui.results import t_spectra
    app = QApplication.instance() or QApplication([])
    own = ec8("OWN", soil=(1.3, 0.1, 0.45, 2.5))
    spectra = [ec8(), own, asce(), Spectrum("VN", ag=0.1).check()]
    for s in spectra:
        d = DY.SpectrumDialog(s)
        assert d.spectrum() == s
        shown = {n for n in ("code", "soil_box", "asce", "points") if not getattr(d, n).isHidden()}
        assert shown == {"en1998": {"code", "soil_box"}, "asce7-16": {"asce"}}.get(s.kind, {"code"}) | ({"soil_box"} & shown)
        assert d.soil_box.isHidden() == (s.kind != "en1998")
    d = DY.SpectrumDialog(ec8())
    d.ground.setCurrentText("C")
    assert [b.value() for b in d.soil] == [1.15, 0.2, 0.6, 2.0] and d.spectrum().soil is None
    d.own.setChecked(True)
    d.soil[0].setText("1.5")
    d.ground.setCurrentText("A")                            # own values stay
    assert d.spectrum().soil == (1.5, 0.2, 0.6, 2.0)
    d.kind.setCurrentIndex(d.kind.findData("tcvn9386"))
    assert d.spectrum() == Spectrum("EC8", ag=0.25, ground="A", q=4.0).check()
    doc = Document()
    for s in spectra:
        doc.model.add_spectrum(s)
    header, rows = t_spectra(doc)
    assert all(len(r) == len(header) for r in rows)
    assert [r[1] for r in rows] == ["EN 1998-1:2004", "EN 1998-1:2004", "ASCE 7-16", "TCVN 9386-1:2025"]
    assert "SDS = 0.55" in rows[2][7] and "TC = 0.45 s" in rows[1][7]
    app.processEvents()
