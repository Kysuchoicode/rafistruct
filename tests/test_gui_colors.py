"""Set Display Colors, Set Output Colors, Dimensions/Tolerances (ROADMAP 16.9). What the views draw is checked by the smoke test.

References: sums by hand, definitions of the units, and the published weights of ITU-R BT.601 for gray."""
import dataclasses

import pytest

from rafistruct import s2k
from rafistruct.design import FAIL, NOT_SUPPORTED, PASS
from rafistruct.gui import colors as CO, design_results as DR, snapping as SN, templates
from rafistruct.gui.preferences import Preferences, length_factor


def test_only_changes_are_kept_and_read_again():
    s = CO.ColorSet()
    s.set("frames", "#112233")
    s.set("points", CO.default(CO.SCREEN, "points"))
    s.set("background", "#445566")
    assert s.changes == {"frames": "#112233", "background": "#445566"}
    g = CO.ColorSet(CO.GRAY)
    g.set("ratio_limits", [0.4, 0.6, 0.8])
    p = Preferences("dark").with_color_set(s).with_color_set(g)
    assert p.background == "#445566" and p.colors == {CO.SCREEN: {"frames": "#112233"}, CO.GRAY: {"ratio_limits": [0.4, 0.6, 0.8]}}
    q = Preferences.from_json(p.to_json())
    assert q == p and q.color_set()["background"] == "#445566" and q.color_set(CO.COLOR).changes == {}
    s.reset(CO.DISPLAY_KEYS)
    assert p.with_color_set(s).color_set().changes == {} and p.with_color_set(s).background == ""


def test_settings_of_another_version():
    p = Preferences.from_json('{"theme": "dark", "colors": {"screen": {"frames": "#112233", "cables": "#000000"}, "plotter": {}}}')
    assert p.dark and p.colors == {"screen": {"frames": "#112233"}} and p.pick_radius == 6
    for bad in ('{"frames": "red"}', '{"darkness": 2}', '{"contours": ["#000000"]}', '{"ratio_limits": [0.9, 0.7, 0.5]}', '{"darkness": "a"}'):
        assert Preferences.from_json('{"colors": {"screen": %s}}' % bad) == Preferences()


@pytest.mark.parametrize("change", [{"cutting_plane": -1.0}, {"cutting_plane": float("nan")}, {"nudge": 0.0}, {"screen_line": 0},
                                    {"min_font": 20, "max_font": 10}, {"text_width": 10}])
def test_unusable_dimensions_are_refused(change):
    with pytest.raises(ValueError, match="Preferences"):
        dataclasses.replace(Preferences(), **change).check()


def test_fonts_stay_between_the_limits():
    p = Preferences(font_percent=200, min_font=9, max_font=15)
    assert [p.font(x) for x in (4, 6, 8)] == [9, 12, 15]


@pytest.mark.parametrize("status, key", [(s.key, r.key) for s in (*CO.STATUS, CO.RATIOS[-1]) for r in CO.RATIOS[:-1]])
def test_no_colour_of_passing_members_for_others(status, key):
    s = CO.ColorSet()
    s.set(status, s[key].lower())
    with pytest.raises(ValueError, match="members that pass"):
        CO.check({CO.SCREEN: s.changes})


@pytest.mark.parametrize("device", [d for d, _ in CO.DEVICES])
def test_defaults_and_schemes_can_be_used(device):
    for name in CO.SCHEMES:
        s = CO.ColorSet(device, {"positive": "#010203"})
        s.set("frames", "#ABCDEF")
        s.use_scheme(name)
        CO.check({device: {**{k: s[k] for k in CO.DISPLAY_KEYS | {e.key for e in CO.OUTPUT}}}})
        assert s["positive"] == "#010203" and s["frames"] != "#ABCDEF"
        assert device == CO.SCREEN or s["background"] == "#FFFFFF"


def test_gray_and_darkness():
    """0.299 x 255 = 76 = 4C; 0.587 x 255 = 150 = 96; 0.114 x 255 = 29 = 1D."""
    assert [CO.gray(c) for c in ("#FF0000", "#00FF00", "#0000FF", "#FFFFFF")] == ["#4C4C4C", "#969696", "#1D1D1D", "#FFFFFF"]
    assert CO.darker("#80FF00", 0.5) == "#408000" and CO.darker("#80ff00", 0.0) == "#80ff00" and CO.darker("#80FF00", 1.0) == "#000000"


def test_paper_has_a_white_background_and_its_own_lines():
    s = CO.ColorSet(CO.COLOR, {"frames": "#112233"})
    p = Preferences("dark", "#000000", screen_line=2, print_line=5).with_color_set(s)
    q = p.for_printer()
    assert not q.dark and q.view_background() == ("#FFFFFF", "#FFFFFF") and q.screen_line == 5
    assert q.color_set().changes == {"frames": "#112233", "background": "#FFFFFF"}
    pytest.importorskip("matplotlib")
    gray = dataclasses.replace(p, print_in_color=False).for_printer().color_set()
    assert all(c[1:3] == c[3:5] == c[5:7] for k in CO.DISPLAY_KEYS | CO.OUTPUT_KEYS
               for c in (gray[k] if k in CO.CONTOURS else [gray[k]]) if CO.is_color(c))
    steps = [int(c[1:3], 16) for c in gray["contours"]]
    assert len(steps) == CO.CONTOUR_COLORS and steps == sorted(steps, reverse=True) and len(set(steps)) == len(steps)


def test_contours_keep_their_map_until_they_are_changed():
    mpl = pytest.importorskip("matplotlib")
    from rafistruct.gui.result_display import BANDS
    s = CO.ColorSet()
    assert CO.CONTOUR_COLORS == BANDS
    name, colors = s.color_map("contours")
    assert name == "turbo" and colors[0] == mpl.colors.to_hex(mpl.colormaps["turbo"](0.0)).upper()
    s.set("contours", ["#000000", *colors[1:]])
    assert s.color_map("contours") == ("", ["#000000", *colors[1:]]) and s.color_map("shell_contours")[0] == "RdYlBu_r"


def test_bands_with_own_limits():
    from types import SimpleNamespace as NS
    assert DR.band_set(CO.ColorSet()) == DR.DEFAULT_BANDS
    s = CO.ColorSet(changes={"ratio_limits": [0.4, 0.6, 0.95], "ratio_1": "#010101", "not_supported": "#020202"})
    bands = DR.band_set(s)
    member = lambda ratio, status=PASS: NS(ratio=ratio, status=status)
    assert [DR.member_band(member(r), bands).key for r in (0.4, 0.41, 0.95, 0.96, 1.0)] == ["050", "070", "090", "100", "100"]
    assert DR.member_band(member(1.0001, FAIL), bands).key == "fail"
    assert DR.member_band(member(0.1), bands).color == "#010101" and DR.member_band(member(0.1, NOT_SUPPORTED), bands).color == "#020202"
    assert [b.label for b in DR.legend(None, bands)][:4] == ["up to 0.40", "0.40 to 0.60", "0.60 to 0.95", "0.95 to 1.00"]


def test_lengths_in_the_unit_of_the_model():
    assert [length_factor(u) for u in ("m", "cm", "mm")] == [1.0, 100.0, 1000.0]
    assert length_factor("ft") * 0.3048 == pytest.approx(1.0, rel=1e-12) and length_factor("in") * 0.0254 == pytest.approx(1.0, rel=1e-12)


def test_fine_grid():
    assert SN.fine_point((1.13, -0.12, 3.6), 2, 0.25).tolist() == [1.25, 0.0, 3.6]
    assert SN.fine_point((2.0, 1.1, 0.9), 0, 0.5).tolist() == [2.0, 1.0, 1.0]


@pytest.mark.parametrize("width", [80, 240, 1000])
def test_width_of_a_sap2000_text_file(tmp_path, width):
    m = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6, True, 2).model
    s2k.write(str(tmp_path / "a.s2k"), m, "KN, m, C")
    s2k.write(str(tmp_path / "b.s2k"), m, "KN, m, C", width)
    a, b = (open(tmp_path / f, encoding="utf-8", newline="").read() for f in ("a.s2k", "b.s2k"))
    assert max(map(len, b.split("\r\n"))) <= width + 2          # " _" at the end of a line that goes on
    assert s2k.parse(a) == s2k.parse(b) and (a == b) == (width == 240)
