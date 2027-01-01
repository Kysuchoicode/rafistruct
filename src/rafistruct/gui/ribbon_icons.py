"""Icons of the Ribbon for the commands that had none (ROADMAP 14.3), RafiStruct's own drawings as SVG on 32 x 32 (no artwork
from other software). The key is the command in ribbon_layout, or the icon of a button with a menu."""
from __future__ import annotations

BLUE, TEAL, ORANGE, RED, GRAY = "#2F5D8A", "#1E8C7E", "#E07B24", "#C0392B", "#5A6470"
LIGHT, PALE_TEAL, PALE_ORANGE, WHITE = "#DDE6F0", "#9FCDC6", "#FFE0A8", "#FFFFFF"
DARK_THEME = {BLUE: "#7FB2E5", GRAY: "#A9B4C0", LIGHT: "#3A4552", WHITE: "#2B3138"}   # the same drawing on a dark Ribbon


def _path(color, d, width=2.2, fill="none", dash=""):
    more = f'stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="{fill}" stroke-linecap="round" '
            f'stroke-linejoin="round" {more}/>')


def _dot(color, x, y, r=2.6):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'


def _circle(color, x, y, r, width, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="{width}"/>'


def _text(color, text, x=16, y=21, size=12):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-family="Segoe UI, Arial" font-weight="700" text-anchor="middle" '
            f'fill="{color}">{text}</text>')


def _arrows(color, xs, y1=4, y2=14):
    """Arrows that point down, from y1 to y2."""
    return "".join(_path(color, f"M{x} {y1}V{y2}M{x - 2.5} {y2 - 3.5}L{x} {y2}L{x + 2.5} {y2 - 3.5}", 2) for x in xs)


def _thermometer(x, y):
    return _path(RED, f"M{x} {y}v13", 4.5) + _dot(RED, x, y + 16, 4.2)


def _spring(x, y, color=TEAL):
    return _path(color, f"M{x} {y}l3 2-6 3 6 3-6 3 3 2", 2)


_PAGE = _path(GRAY, "M7 3h13l6 6v20H7z", 2, WHITE) + _path(GRAY, "M20 3v6h6", 2)
_SHEET = _path(GRAY, "M4 6h24v20H4z", 2, WHITE) + _path(BLUE, "M4 6h24v5H4z", 2, BLUE)
_I_SECTION = _path(BLUE, "M9 5h14M9 27h14M16 5v22", 3.4)
_SLAB = _path(TEAL, "M3 19l10-9h16l-10 9z", 2, PALE_TEAL)
_BEAM = _path(BLUE, "M4 22h24", 3.2)

DRAWINGS = {
    "a_paste": (_path(GRAY, "M6 6h16v22H6z", 2, PALE_ORANGE) + _path(GRAY, "M10 3h8v5h-8z", 2, WHITE) +
                _path(BLUE, "M14 13h13v16H14z", 2, WHITE) + _path(BLUE, "M17 18h7M17 22h7", 1.8)),
    "a_cut": (_path(GRAY, "M9 4l11 17M23 4L12 21", 2.2) +
              _circle(BLUE, 9, 24, 3.8, 2.4, "none") + _circle(BLUE, 23, 24, 3.8, 2.4, "none")),
    "a_copy": _path(GRAY, "M5 4h14v18H5z", 2, WHITE) + _path(BLUE, "M12 10h15v19H12z", 2, LIGHT),
    "a_move": _path(BLUE, "M16 3v26M3 16h26M12 7l4-4 4 4M12 25l4 4 4-4M7 12l-4 4 4 4M25 12l4 4-4 4", 2.4),
    "a_replicate": (_path(BLUE, "M4 28V16h7v12", 2.4) + _path(ORANGE, "M13 28V11h7v17", 2.4) +
                    _path(ORANGE, "M22 28V6h7v22", 2.4)),
    "a_extrude": (_path(BLUE, "M4 26h10", 3) + _path(TEAL, "M4 26L16 9h12L14 26z", 2, PALE_TEAL) +
                  _path(ORANGE, "M8 14l5-8M9 6h4v4", 2)),
    "a_coords": (_path(GRAY, "M5 4v23h23", 2) + _dot(ORANGE, 19, 12, 3.4) +
                 _path(ORANGE, "M19 15v12M16 12H5", 1.4, dash="2 3")),
    "a_mesh": _path(TEAL, "M4 5h24v22H4z", 2, PALE_TEAL) + _path(TEAL, "M12 5v22M20 5v22M4 12.5h24M4 20h24", 1.7),
    "edit_nodes": _path(GRAY, "M4 8l9 7M28 8l-9 7M16 28v-8", 2) + _dot(ORANGE, 16, 16, 4.2),
    "edit_frames": _path(BLUE, "M3 16h26", 3) + _path(ORANGE, "M11 9v14M21 9v14", 2.6),
    "a_copy_assigns": (_path(BLUE, "M3 27h26", 3) + _path(ORANGE, "M8 17v8M16 17v8M24 17v8", 2.2) +
                       _path(GRAY, "M9 3h9v9H9z", 1.8, WHITE) + _path(GRAY, "M14 7h9v9h-9z", 1.8, LIGHT)),
    "a_paste_assigns": (_path(BLUE, "M3 27h26", 3) + _path(ORANGE, "M8 17v8M16 17v8M24 17v8", 2.2) +
                        _path(TEAL, "M16 2v11M11 9l5 5 5-5", 2.6)),
    "a_merge_dup": (_path(ORANGE, "M4 10L24 4", 2.6, dash="4 3") + _path(BLUE, "M4 14L24 8", 2.6) +
                    _path(GRAY, "M15 14v5M12 17l3 3 3-3", 2) + _path(BLUE, "M4 28L26 22", 3.2)),
    "a_labels": _path(GRAY, "M3 9h18l8 7-8 7H3z", 2, PALE_ORANGE) + _text(BLUE, "1 2", 12, 20, 11),
    "a_dbedit": _SHEET + _path(GRAY, "M4 16h24M13 11v15", 1.5) + _path(ORANGE, "M15 27l2-5 9-9 3 3-9 9z", 1.8, PALE_ORANGE),
    "a_sel_dup": (_path(ORANGE, "M4 12L22 4", 3) + _path(BLUE, "M4 16L22 8", 3) +
                  _path(GRAY, "M18 14l10 8-5 1 3 5-2 1-3-5-3 4z", 1.6, WHITE)),
    "a_psets": _SHEET + _text(ORANGE, "×0.7", 16, 23, 10),
    "a_sel_inv": _path(ORANGE, "M4 4h16v16H4z", 2.2, PALE_ORANGE) + _path(BLUE, "M12 12h16v16H12z", 2.2, WHITE),
    "a_sel_group": (_path(GRAY, "M3 5h26v22H3z", 1.8, dash="3 3") +
                    _path(ORANGE, "M7 9h8v8H7z", 2, PALE_ORANGE) + _path(ORANGE, "M18 14h7v9h-7z", 2, PALE_ORANGE)),
    "a_esc": _path(GRAY, "M4 8h24v16H4z", 2, WHITE) + _text(BLUE, "Esc", 16, 20, 11),
    "a_mat": _path(BLUE, "M16 3l12 6v14l-12 6-12-6V9z", 2, LIGHT) + _path(BLUE, "M4 9l12 6 12-6M16 15v14", 2),
    "a_sec": _I_SECTION,
    "a_ssec": _SLAB + _path(TEAL, "M3 19v4h16v-4M19 23l10-9v-4", 2, "#C9E4E0"),
    "a_lprop": _path(BLUE, "M3 16h5l2-6 4 12 4-12 4 12 2-6h5", 2.4),
    "a_cases": _arrows(RED, [8, 16, 24], 4, 18) + _BEAM,
    "a_combos": _arrows(RED, [7, 13], 4, 14) + _path(ORANGE, "M24 5v10M19 10h10", 2.8) + _BEAM,
    "a_patterns": _path(BLUE, "M7 4v24", 3) + _path(RED, "M7 6L25 28H7", 2, "#F3C6C0") + _path(RED, "M7 13h6M7 20h12", 1.8),
    "a_mass": (_path(GRAY, "M6 28V9h20v19", 2.4) + _dot(BLUE, 16, 9, 5.5) +
               _path(ORANGE, "M4 3c2 2 2 4 0 6M28 3c-2 2-2 4 0 6", 2)),
    "a_spectra": _path(GRAY, "M4 4v24h25", 2) + _path(RED, "M4 20l5-12h6c3 9 7 11 13 12", 2.6),
    "a_quakes": _path(RED, "M2 16h5l2-6 3 14 4-20 4 17 2-5h8", 2.2),
    "a_groups": (_path(GRAY, "M3 4h26v24H3z", 1.8, dash="3 3") + _dot(BLUE, 11, 12, 4) +
                 _dot(ORANGE, 21, 12, 4) + _dot(TEAL, 16, 21, 4)),
    "a_group_assign": (_path(GRAY, "M3 6h18v20H3z", 1.8, dash="3 3") + _dot(BLUE, 12, 16, 4) +
                       _path(ORANGE, "M26 10v12M20 16h12", 2.8)),
    "a_spring": _dot(BLUE, 16, 5, 3) + _path(TEAL, "M16 8l5 2-10 4 10 4-10 4 5 2", 2.2) + _path(GRAY, "M8 28h16", 2.6),
    "a_nmass": (_path(GRAY, "M4 28h24M16 28V17", 2.4) + _dot(BLUE, 16, 11, 7.5) +
                _text(WHITE, "m", 16, 15, 11)),
    "a_floor": _path(TEAL, "M3 17L14 8h15L18 17z", 2, PALE_TEAL) + _path(BLUE, "M5 17v11M18 17v11M29 8v12", 2.2),
    "a_constraints": (_path(TEAL, "M6 25L16 6l10 19z", 2, PALE_TEAL) + _dot(BLUE, 16, 6, 3.4) + _dot(BLUE, 6, 25, 3.4) +
                      _dot(ORANGE, 26, 25, 3.4)),
    "a_npattern": (_path(BLUE, "M9 4v24", 2.6) + _dot(BLUE, 9, 6) + _dot(BLUE, 9, 16) + _dot(BLUE, 9, 26) +
                   _text(RED, "0", 21, 10, 9) + _text(RED, "5", 21, 20, 9) + _text(RED, "10", 22, 30, 9)),
    "a_fsec": (_path(BLUE, "M4 24L20 8", 3) + _dot(ORANGE, 4, 25) + _dot(ORANGE, 21, 7) +
               _path(BLUE, "M20 17h9M20 29h9M24.5 17v12", 2.4)),
    "a_release": (_path(BLUE, "M9 16h14", 3) +
                  _circle(ORANGE, 6, 16, 3.6, 2.4, WHITE) + _circle(ORANGE, 26, 16, 3.6, 2.4, WHITE)),
    "a_angle": _path(GRAY, "M5 27h23M5 27L22 8", 2.4) + _path(ORANGE, "M17 27c0-4-1-7-4-9", 2.6),
    "a_mods": _path(BLUE, "M4 23h24", 3.4) + _text(ORANGE, "×0.7", 16, 17, 12),
    "a_sangle": _SLAB + _path(ORANGE, "M8 28A9 9 0 0 0 24 25M20 23L24 25L23 29", 2.4),
    "a_smods": _SLAB + _text(ORANGE, "×0.7", 17, 30, 11),
    "a_offsets": _path(GRAY, "M5 4v24M27 4v24", 5) + _path(BLUE, "M8 16h16", 2.4) + _path(ORANGE, "M8 11v10M24 11v10", 2.2),
    "a_tclim": (_path(BLUE, "M4 16h24", 3) + _path(RED, "M10 8l-6 0M4 8l3-3M4 8l3 3M22 8h6M28 8l-3-3M28 8l-3 3", 2) +
                _text(GRAY, "max", 16, 29, 10)),
    "a_wall": (_path(GRAY, "M4 3h10v26H4z", 2, "#D3D8DE") + _path(BLUE, "M14 14h15M14 19h15", 2.6) +
               _dot(ORANGE, 14, 16.5, 3.4)),
    "a_lspring": (_path(BLUE, "M3 8h26", 3) + _spring(8, 10) + _spring(16, 10) + _spring(24, 10) +
                  _path(GRAY, "M3 26h26", 2.4)),
    "a_aspring": (_path(TEAL, "M3 11l6-7h20l-6 7z", 2, PALE_TEAL) + _spring(8, 13) + _spring(18, 13) +
                  _path(GRAY, "M3 28h22", 2.4)),
    "a_ssec_assign": _SLAB + _path(BLUE, "M22 22h8M26 18v8", 2.6),
    "a_nload": _path(RED, "M16 3v16M11 14l5 6 5-6", 2.8) + _dot(BLUE, 16, 25, 4),
    "a_settle": (_path(BLUE, "M16 6l7 9H9z", 2, LIGHT) + _path(GRAY, "M5 15h22", 2, dash="3 3") +
                 _path(ORANGE, "M16 18v9M12 24l4 4 4-4", 2.4)),
    "a_dload": _path(RED, "M4 5h24", 2) + _arrows(RED, [5, 12.3, 19.6, 27], 5, 17) + _path(BLUE, "M3 22h26", 3.2),
    "a_pload": _path(RED, "M16 3v14M11 12l5 6 5-6", 2.8) + _path(BLUE, "M3 22h26", 3.2),
    "a_slab": _path(TEAL, "M4 6h24v18H4z", 2, PALE_TEAL) + _path(ORANGE, "M4 6l9 9h6l9-9M4 24l9-9M28 24l-9-9", 1.8),
    "a_ftemp": _path(BLUE, "M3 26L20 9", 3) + _thermometer(26, 6),
    "a_stemp": _path(TEAL, "M2 24l7-9h12l-7 9z", 2, PALE_TEAL) + _thermometer(26, 6),
    "a_sload": _arrows(RED, [11, 18, 25], 3, 12) + _path(TEAL, "M3 25l8-9h18l-8 9z", 2, PALE_TEAL),
    "a_spress": (_path(TEAL, "M20 4l7 4v20l-7-4z", 2, PALE_TEAL) +
                 "".join(_path(RED, f"M{x} {y}H17M13.5 {y - 2.5}L17 {y}L13.5 {y + 2.5}", 2)
                         for x, y in ((12, 8), (8, 15), (3, 22)))),
    "a_options": (_path(GRAY, "M4 8h24M4 16h24M4 24h24", 2.2) + _dot(BLUE, 20, 8, 3.8) + _dot(ORANGE, 10, 16, 3.8) +
                  _dot(BLUE, 22, 24, 3.8)),
    "a_check": _PAGE + _path(TEAL, "M10 18l5 5 8-10", 3.2),
    "a_messages": _path(BLUE, "M3 5h26v17H14l-6 6v-6H3z", 2, LIGHT) + _path(BLUE, "M9 11h14M9 16h9", 2),
    "a_last_run": _circle(BLUE, 16, 17, 11, 2.4, LIGHT) + _path(ORANGE, "M16 10v7l5 3", 2.6) + _path(BLUE, "M12 3h8", 2.6),
    "a_log": _PAGE + _path(BLUE, "M11 13h11M11 18h11M11 23h7", 1.8),
    "a_report": _PAGE + _path(BLUE, "M11 12h6", 2.4) + _path(TEAL, "M12 24v-4M16.5 24v-8M21 24v-6", 2.8),
    "a_report_setup": _PAGE + _path(ORANGE, "M11 14h11M11 20h11", 2) + _dot(ORANGE, 14, 14) + _dot(ORANGE, 19, 20),
    "assigned": (_path(BLUE, "M5 28V9h22v19", 2.4) +
                 _circle(ORANGE, 5, 9, 3.4, 2.2, WHITE) + _circle(ORANGE, 27, 9, 3.4, 2.2, WHITE) +
                 _text(ORANGE, "1 2 3", 16, 22, 9)),
    "a_dset": _PAGE + _path(ORANGE, "M11 14h11M11 19h11M11 24h7", 2.2),
    "a_fdesign": _path(BLUE, "M4 27L18 7", 3.2) + _text(ORANGE, "K L", 23, 27, 11),
    "a_dcheck": _path(BLUE, "M4 6h14M4 26h14M11 6v20", 3) + _path(TEAL, "M17 17l4 5 8-11", 3.2),
    "a_dratio": (_path("#2E9E5B", "M4 27V9", 5) + _path("#E9B824", "M12 27V14", 5) + _path(ORANGE, "M20 27V11", 5) +
                 _path(RED, "M28 27V5", 5)),
    "a_dsum": _SHEET + _path(GRAY, "M4 18h24M14 11v15", 1.7) + _path(TEAL, "M18 14l2 2 4-4", 2),
    "a_dsteel": (_path(GRAY, "M6 4h20v24H6z", 2.2, "#E3E6EA") +
                 "".join((_dot(RED, x, y, 2.5) for x, y in ((11, 9), (21, 9), (11, 23), (16, 23), (21, 23))))),
    "a_dsave": _PAGE + _path(BLUE, "M16 13v10M12 19l4 5 4-5", 2.4),
    "a_lab_n": _dot(BLUE, 8, 24, 4) + _text(ORANGE, "N1", 20, 15, 13),
    "a_lab_f": _path(BLUE, "M3 26h26", 3) + _text(ORANGE, "F1", 16, 18, 13),
    "a_lab_s": _path(TEAL, "M4 5h24v22H4z", 2, PALE_TEAL) + _text(BLUE, "S1", 16, 21, 13),
    "a_two": _path(BLUE, "M3 5h26v22H3zM16 5v22", 2.2, WHITE),
    "dock:tree": (_path(GRAY, "M7 6v20h8M7 15h8", 2) + _dot(BLUE, 7, 6, 3.4) + _dot(ORANGE, 19, 15, 3.4) +
                  _dot(ORANGE, 19, 26, 3.4)),
    "a_picture": (_path(GRAY, "M3 6h26v20H3z", 2, WHITE) + _path(TEAL, "M4 25l8-10 6 6 4-4 6 8z", 1.5, PALE_TEAL) +
                  _dot(ORANGE, 22, 12)),
    "a_copy_picture": (_path(GRAY, "M3 3h18v15H3z", 2, WHITE) + _path(BLUE, "M10 11h19v17H10z", 2, WHITE) +
                       _path(TEAL, "M11 27l6-8 4 4 3-3 4 7z", 1.4, PALE_TEAL)),
    "a_saveas": _path(BLUE, "M4 4h18l6 6v18H4z", 2, LIGHT) + _path(ORANGE, "M12 24L26 10", 3.4),
    "a_page": _PAGE + _path(BLUE, "M11 13h11v11H11z", 1.6, dash="2 2"),
    "a_project": _PAGE + _path(BLUE, "M11 15h11M11 20h11M11 25h6", 2),
    "a_print_tables": _SHEET + _path(GRAY, "M4 18h24M14 11v15", 1.7),
    "a_prefs": (_path(GRAY, "M16 4v4M16 24v4M4 16h4M24 16h4M7.5 7.5l3 3M21.5 21.5l3 3M24.5 7.5l-3 3"
                      "M10.5 21.5l-3 3", 3) +
                _circle(GRAY, 16, 16, 6.5, 3, WHITE)),
    "a_dims": _path(BLUE, "M5 6v20M27 6v20", 2.4) + _path(ORANGE, "M6 16h20M10 12l-4 4 4 4M22 12l4 4-4 4", 2.4),
    "a_dcolors": (_path(BLUE, "M4 27V9l12-5 12 5v18", 2.4) + _path(ORANGE, "M10 27V15h12v12z", 2, PALE_ORANGE)),
    "a_ocolors": (_path(RED, "M4 5h6v22H4z", 1.4, RED) + _path(ORANGE, "M10 5h6v22h-6z", 1.4, ORANGE) +
                  _path(TEAL, "M16 5h6v22h-6z", 1.4, TEAL) + _path(BLUE, "M22 5h6v22h-6z", 1.4, BLUE)),
    "nudge": (_path(GRAY, "M12 12h8v8h-8z", 2, LIGHT) +
              _path(ORANGE, "M16 8V3M13 6l3-3 3 3M16 24v5M13 26l3 3 3-3M8 16H3M6 13l-3 3 3 3M24 16h5M26 13l3 3-3 3", 2.2)),
    "a_props": _path(BLUE, "M3 5h26v22H3zM18 5v22", 2.2, WHITE) + _path(ORANGE, "M21 11h5M21 16h5M21 21h5", 2),
    "a_tips": _path(BLUE, "M4 5h24v15H15l-5 6v-6H4z", 2, LIGHT) + _text(BLUE, "i", 16, 17, 12),
    "a_help": (_circle(BLUE, 16, 16, 12, 2.2, LIGHT) +
               _text(BLUE, "?", 16, 22, 17)),
    "a_about": (_circle(BLUE, 16, 16, 12, 2.2, LIGHT) +
                _text(BLUE, "i", 16, 22, 17)),
    "a_quit": _path(GRAY, "M18 5H5v22h13", 2.2) + _path(RED, "M12 16h16M23 11l5 5-5 5", 2.6),
    "a_qbeam": _path(BLUE, "M4 5h24v22H4z", 2.8) + _path(ORANGE, "M12 5v22M20 5v22", 2.4),
    "a_qbrace": _path(BLUE, "M5 28V5h22v23", 2.8) + _path(ORANGE, "M6 27L26 6M26 27L6 6", 2.4),
    "a_reshape": (_path(GRAY, "M4 27L14 8h14", 2, dash="3 3") + _path(BLUE, "M4 27L20 16 28 8", 2.8) + _dot(ORANGE, 20, 16, 3.6) +
                  _path(ORANGE, "M15 10l3 3", 2)),
    "a_template": (_path(BLUE, "M4 28V8h15v20M4 18h15M11.5 8v20", 2.4) + _path(ORANGE, "M25 4v10M20 9h10", 2.8)),
    "a_measure": (_path(GRAY, "M3 12h26v9H3z", 2, PALE_ORANGE) + _path(GRAY, "M8 12v4M13 12v5M18 12v4M23 12v5", 1.7)),
    "a_named": _path(BLUE, "M3 6h26v20H3z", 2, WHITE) + _path(ORANGE, "M11 6v13l5-4 5 4V6z", 2, PALE_ORANGE),
    "a_zoom_prev": (_circle(BLUE, 13, 13, 9, 2.6, LIGHT) + _path(BLUE, "M20 20l8 8", 3.4) +
                    _path(ORANGE, "M18 13H9M12 9.5L8.5 13l3.5 3.5", 2.4)),
    "a_limits": _path(GRAY, "M4 4h24v24H4z", 1.8, dash="3 3") + _path(ORANGE, "M10 10h12v12H10z", 2.4, PALE_ORANGE),
    "a_plane": (_path(BLUE, "M6 28V10h14v18M6 10l6-6h14v18l-6 6M20 10l6-6", 1.8) + _path(TEAL, "M3 20l8-6h18l-8 6z", 2, PALE_TEAL)),
    "a_import_s2k": _PAGE + _path(TEAL, "M16 12v11M12 19l4 5 4-5", 2.6),
    "a_import_dxf": _PAGE + _text(BLUE, "DXF", 16, 24, 9),
    "a_export_s2k": _PAGE + _path(ORANGE, "M16 25V13M12 17l4-5 4 5", 2.6),
    "a_export_dxf": _PAGE + _text(ORANGE, "DXF", 16, 24, 9),
}


def svg(name: str, dark: bool = False) -> str:
    text = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{DRAWINGS[name]}</svg>'
    if dark:
        for light, other in DARK_THEME.items():
            text = text.replace(light, other)
    return text
