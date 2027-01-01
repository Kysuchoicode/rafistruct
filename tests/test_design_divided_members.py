"""Member checks of a beam made of several frames in a row (l_ltb, l_major, l_minor > 1), step 1.7.1.

A frame that is one part of a longer unbraced beam must be checked with the unbraced length of the whole
beam. Each published example below is one unbraced length; it is divided here into 2 or 3 frames, which
must give the published resistance.

References (published, page numbers per test): [DE16] AISC Design Examples v16.0, [P363] SCI P363 "Blue
Book", [P364] SCI P364, [JRC] report EUR 27346. Full titles in the modules imported below.
"""
import numpy as np
import pytest

from rafistruct import Analysis, Model
from rafistruct.design import DesignUnits, check_members
from rafistruct.design.aisc360_22 import AISC360_22
from rafistruct.design.ec3 import EC3
from rafistruct.model import PINNED, FrameDesign

from test_design_aisc360 import KIP_FT, STEEL, _section
from test_design_aisc360 import _run as _run_aisc
from test_design_ec3_buckling import HEB_320, LTB, P363_MB_C1_1, UKB_457_191_67, _run, kNm

I61, I62 = "interaction (6.61)", "interaction (6.62)"
U = DesignUnits.of("kip-in")


def _beam_35ft(n, **design):
    """Beam of [DE16] Examples F.1 (W18x50, 35 ft, wu = 1.74 kip/ft) made of n equal frames."""
    m = Model("divided F.1 beam", "kip-in")
    m.add_material(STEEL)
    m.add_section(_section("W18X50"))
    L = 35.0 * 12
    for k in range(n + 1):
        end = PINNED if k == 0 else (False, True, True, True, False, False) if k == n else (False,) * 6
        m.add_node(f"N{k}", L * k / n, 0, 0, restraint=end)
    m.add_load_case("D")
    m.add_load_case("L")
    for k in range(n):
        m.add_frame(f"B{k}", f"N{k}", f"N{k + 1}", "W18X50")
        m.set_frame_design(f"B{k}", **design)
        m.add_distributed_load("D", f"B{k}", "Z", -0.45 / 12)
        m.add_distributed_load("L", f"B{k}", "Z", -0.75 / 12)
    m.add_combination("LRFD2", {"D": 1.2, "L": 1.6}, basis="ASCE7")
    a = Analysis(m).run()
    for case, w in (("D", 0.45), ("L", 0.75)):
        rz = sum(a.reaction(case, x)[2] for x in m.nodes)
        assert abs(rz - w * 35.0) <= 1e-9 * w * 35.0
    return [{c.name: c for c in mr.checks} for mr in check_members(a, AISC360_22()).members.values()]


@pytest.mark.parametrize("parts", [2, 3])
def test_aisc_f1_3b_with_divided_segments(parts):
    """[DE16] Example F.1-3B, pages F-14, F-15: braced at midspan, Lb = 17.5 ft, Cb = 1.30,
    phi_b Mn = 288 kip-ft. Each half is divided into 2 or 3 frames, Cb = 1.30 given."""
    frames = _beam_35ft(2 * parts, l_ltb=float(parts), Cb=1.30)
    for r in frames:
        c = r["bending M3"]
        assert c.values["Lb"] == pytest.approx(17.5 * 12 * U.length, rel=1e-9)
        assert c.capacity == pytest.approx(288 * KIP_FT, rel=0.01)
    assert max(r["bending M3"].demand for r in frames) == pytest.approx(266 * KIP_FT, rel=0.01)


@pytest.mark.parametrize("parts", [2, 3])
def test_aisc_without_cb_is_on_the_safe_side(parts):
    """Same beam, Cb not given: 1.0, so the strength is the published one divided by 1.30 (elastic
    lateral-torsional buckling, (F2-3) and (F2-4), is proportional to Cb)."""
    for r in _beam_35ft(2 * parts, l_ltb=float(parts)):
        c = r["bending M3"]
        assert c.values["Cb"] == 1.0 and "longer than this frame" in c.values["Cb_source"]
        assert c.capacity == pytest.approx(288 / 1.30 * KIP_FT, rel=0.01)


@pytest.mark.parametrize("parts", [2, 3])
def test_aisc_h1b_divided_column(parts):
    """[DE16] Example H.1B, pages H-4, H-5: W14x99, Lc = Lb = 14 ft, uniform moments, ratio 0.929."""
    n = float(parts)
    f = [(-400.0, 0, 0, 0, 80.0 * 12, 250.0 * 12)] * 5
    r = _run_aisc(_section("W14X99"), f, 14.0 * 12 / n, FrameDesign(l_ltb=n, l_major=n, l_minor=n),
                  [14.0 * 12 / n * k / 4 for k in range(5)])["axial + bending"]
    assert r.ratio == pytest.approx(0.929, rel=0.01)


def test_aisc_tension_does_not_raise_cb_of_a_part():
    """H1.2 raises Cb with the tension of the unbraced length, of which a part only knows its own."""
    f = [(100.0, 0, 0, 0, 0, 1000.0)] * 5
    xs = [50.0 * k for k in range(5)]
    v = _run_aisc(_section("W18X50"), f, 200.0, FrameDesign(l_ltb=2.0), xs)["axial + bending"].values
    assert v["Mcx Cb"] == 1.0 and "Mcx Pey" not in v


@pytest.mark.parametrize("parts", [2, 3])
@pytest.mark.parametrize("key", list(P363_MB_C1_1))
def test_ec3_divided_beam_without_c1_gives_the_blue_book_values(key, parts):
    """[P363] Mb,Rd for C1 = 1.0, lengths 2 to 14 m. The part carries a linear diagram 0 to MEd, as in
    a beam with a load at the joint, which must not raise C1 (1.77 before step 1.7.1)."""
    sec, row = P363_MB_C1_1[key]
    for i, L in enumerate(range(2, 15)):
        f = [(0, 0, 0, 0, 0, 0.9 * row[i] * kNm * k / 4) for k in range(5)]
        c = _run(sec, 275.0, L * 1000.0 / parts, FrameDesign(l_ltb=float(parts)), f,
                 EC3(ltb_method="rolled"))[LTB]
        assert c.capacity == pytest.approx(row[i] * kNm, rel=0.01), L
        assert c.values["C1"] == 1.0 and c.values["L"] == pytest.approx(L * 1000.0)
        assert "longer than this frame" in c.clause
        assert c.values.get("f", 1.0) == 1.0


@pytest.mark.parametrize("parts", [2, 3])
def test_ec3_p364_example_3_divided_c1_given(parts):
    """[P364] Example 3 sheets 7-8: 457x191x67 UKB S275, L = 9 m, C1 = 2.65, Mcr = 355.7 kNm,
    lambda_LT = 1.07, chi_LT = 0.60 before f. First part of the beam, linear from 260 kNm; f = 1,
    because the diagram of the whole length is not known."""
    f = [(0, 0, 0, 0, 0, -260 * kNm * (1 - 0.5 * k / 4)) for k in range(5)]
    c = _run(UKB_457_191_67, 275.0, 9000.0 / parts, FrameDesign(C1=2.65, l_ltb=float(parts)), f,
             EC3(eta=1.0, ltb_method="rolled"))[LTB]
    assert c.values["Mcr"] == pytest.approx(355.7 * kNm, rel=0.01)
    assert c.values["lambda_LT"] == pytest.approx(1.07, abs=0.005)
    assert c.values["chi_LT_6_57"] == pytest.approx(0.60, abs=0.005)
    assert c.values["kc"] == 1.0 and c.values["f"] == 1.0


@pytest.mark.parametrize("parts", [2, 3])
def test_ec3_jrc_example_7_divided_column(parts):
    """[JRC] Example 7 pages 72-74: HEB 320, L = 4.335 m, chi_y = 0.92, chi_z = 0.69, ratios (6.61) 0.34
    and (6.62) 0.46 with Cm = 0.43. A part keeps chi and takes Cm = 1.0: the largest ratio of the parts
    is never below the published one."""
    n = float(parts)
    m = np.linspace(24.8, -10.6, 4 * parts + 1)
    d = FrameDesign(braced_major=True, braced_minor=True, l_major=n, l_minor=n, l_ltb=n)
    worst = {I61: 0.0, I62: 0.0}
    for k in range(parts):
        f = [(-1704e3, 0, 0, 0, 0, x * kNm) for x in m[4 * k:4 * k + 5]]
        r = _run(HEB_320, 355.0, 4335.0 / n, d, f, EC3(ltb_method="rolled"))
        v = r[I61].values
        assert v["chi_y"] == pytest.approx(0.92, abs=0.005)
        assert v["chi_z"] == pytest.approx(0.69, abs=0.005)
        assert v["Cmy"] == v["CmLT"] == 1.0 and "longer than this frame" in r[I61].clause
        worst = {q: max(worst[q], r[q].ratio) for q in worst}
    assert worst[I61] >= 0.34 and worst[I62] >= 0.46


def test_rounding_of_a_divided_length_is_not_a_part():
    """Dividing a beam at its braces gives l = 1 up to rounding: the diagram of the frame is used."""
    d = FrameDesign(l_ltb=1.0 + 1e-12, l_major=1.0 + 1e-12, braced_major=True)
    f = [(-10e3, 0, 0, 0, 0, 100 * kNm * k / 4) for k in range(5)]
    r = _run(HEB_320, 275.0, 6000.0, d, f, EC3())
    assert r[LTB].values["C1"] == pytest.approx(1.77, abs=0.005)
    assert r[I61].values["Cmy"] == pytest.approx(0.6)
