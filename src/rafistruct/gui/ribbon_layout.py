"""Where every command stands in the Ribbon (ROADMAP 14.3). Qt-free: only names, so that a test can compare it with the menus.

A command is the name of the attribute of the main window that holds its action ("a_open"), or "option:<key>" for a display
option (MainWindow.option_actions), "snap:<key>" for a snap (snapping.SNAPS), "dock:<name>" for showing a window at the side.
The label is short, because the tab and the group already say a part of the name; the tooltip has the full name.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Tuple

LARGE, SMALL = "large", "small"


@dataclass(frozen=True)
class Item:
    label: str
    size: str
    commands: Tuple[str, ...]       # more than one: the button opens a menu
    icon: str = ""                  # of a button with a menu; other buttons have the icon of their command


@dataclass(frozen=True)
class Group:
    title: str
    items: Tuple[Item, ...]


@dataclass(frozen=True)
class Tab:
    title: str
    key: str                        # Alt + this letter opens the tab
    groups: Tuple[Group, ...]


def _big(command: str, label: str) -> Item:
    return Item(label, LARGE, (command,))


def _small(command: str, label: str) -> Item:
    return Item(label, SMALL, (command,))


def _menu(label: str, size: str, icon: str, *commands: str) -> Item:
    return Item(label, size, commands, icon)


def _group(title: str, *items: Item) -> Group:
    return Group(title, items)


ASSIGNED = ("joint_restraints", "joint_springs", "joint_diaphragms", "frame_releases", "frame_end_offsets", "frame_modifiers",
            "frame_limits", "frame_springs", "frame_local_axes", "shell_modifiers", "shell_springs", "shell_local_axes")

TABS = (
    Tab("Home", "H", (
        _group("Clipboard", _big("a_paste", "Paste"), _small("a_cut", "Cut"), _small("a_copy", "Copy"),
               _small("a_delete", "Delete"), _small("a_copy_assigns", "Copy Assigns"), _small("a_paste_assigns", "Paste Assigns")),
        _group("Edit", _big("a_move", "Move"), _big("a_replicate", "Replicate"), _small("a_extrude", "Extrude"),
               _small("a_coords", "Node Coordinates"), _small("a_mesh", "Mesh Shells"),
               _menu("Edit Nodes", SMALL, "edit_nodes", "a_merge", "a_align"),
               _menu("Edit Frames", SMALL, "edit_frames", "a_divide", "a_crossings", "a_join"),
               _small("a_merge_dup", "Merge Duplicates"),
               _menu("Nudge", SMALL, "nudge", "a_nudge_left", "a_nudge_right", "a_nudge_up", "a_nudge_down")),
        _group("Model Data", _big("a_dbedit", "Edit in Tables"), _big("a_labels", "Change Labels")),
        _group("Select", _big("a_select", "Select"), _small("a_sel_all", "All"), _small("a_sel_by", "By Property"),
               _small("a_sel_group", "By Group"), _small("a_sel_dup", "Duplicates"), _small("a_sel_prev", "Previous"),
               _small("a_sel_inv", "Invert"), _small("a_desel_by", "Deselect by"), _small("a_sel_clear", "Clear"),
               _small("a_esc", "Cancel Command")),
        _group("Show", _small("a_only", "Selection Only"), _small("a_hide", "Hide Selection"), _small("a_show_all", "Show All")),
        _group("Groups", _big("a_group_assign", "Assign to Group")))),
    Tab("Define", "D", (
        _group("Grid", _big("a_grid", "Grid")),
        _group("Properties", _big("a_mat", "Materials"), _big("a_sec", "Frame Sections"), _big("a_ssec", "Shell Sections"),
               _big("a_lprop", "Link Properties"), _big("a_constraints", "Joint Constraints"), _big("a_psets", "Named Property Sets")),
        _group("Loads", _big("a_cases", "Load Cases"), _big("a_combos", "Load Combinations"),
               _big("a_patterns", "Joint Patterns")),
        _group("Earthquake", _big("a_mass", "Mass Source, Modes"), _big("a_spectra", "Response Spectra"),
               _big("a_quakes", "Spectrum Cases")),
        _group("Groups", _big("a_groups", "Groups")))),
    Tab("Draw", "W", (
        _group("Select, Reshape", _big("a_select", "Select"), _big("a_reshape", "Reshape")),
        _group("Nodes", _big("a_dnode", "Draw Node")),
        _group("Frames", _big("a_dframe", "Draw Frame"), _big("a_qframe", "Quick Draw on Grid"),
               _big("a_qbeam", "Secondary Beams"), _big("a_qbrace", "Braces")),
        _group("Shells", _big("a_dshell", "4-Point Shell"), _big("a_rshell", "Rectangle"), _big("a_pshell", "Polygon"),
               _big("a_qshell", "Quick Draw in Cell")),
        _group("Links", _big("a_dlink1", "One-Joint Link"), _big("a_dlink2", "Two-Joint Link")),
        _group("Snap to", _small("snap:points", "Nodes, Grid"), _small("snap:middles", "Middles"),
               _small("snap:crossings", "Crossings"), _small("snap:perpendicular", "Perpendicular"),
               _small("snap:lines", "On Frames"), _small("snap:fine", "Fine Grid")),
        _group("Template", _big("a_template", "Add From Template")))),
    Tab("Assign", "A", (
        _group("Joint", _big("a_restraint", "Restraints"), _small("a_spring", "Springs"), _small("a_nmass", "Masses"),
               _small("a_floor", "Joint Constraints"), _small("a_link1", "One-Joint Links"), _small("a_link2", "Link Two Nodes")),
        _group("Frame", _big("a_fsec", "Frame Section"), _big("a_release", "End Releases"),
               _small("a_angle", "Local Axis Angle"), _small("a_mods", "Property Modifiers"),
               _small("a_offsets", "End Length Offsets"), _small("a_tclim", "T/C Limits"), _small("a_wall", "Connect to Wall"),
               _small("a_lspring", "Line Springs")),
        _group("Shell", _big("a_ssec_assign", "Shell Section"), _small("a_sangle", "Local Axis Angle"), _small("a_smods", "Property Modifiers"),
               _small("a_aspring", "Area Springs")))),
    Tab("Loads", "L", (
        _group("Cases", _big("a_cases", "Load Cases")),
        _group("Joint Loads", _big("a_nload", "Joint Loads"), _small("a_settle", "Support Settlement"),
               _small("a_npattern", "Joint Pattern Values")),
        _group("Frame Loads", _big("a_dload", "Distributed"), _big("a_pload", "Point"), _small("a_slab", "Slab Load to Beams"),
               _small("a_ftemp", "Temperature")),
        _group("Shell Loads", _big("a_sload", "Uniform"), _big("a_spress", "Surface Pressure"),
               _small("a_stemp", "Temperature")),
        _group("Check", _big("a_loads", "Assigned Loads")))),
    Tab("Analyze", "N", (
        _group("Prepare", _big("a_options", "Analysis Options"), _big("a_check", "Check Model")),
        _group("Run", _big("a_run", "Run Analysis")),
        _group("After the Run", _big("a_messages", "Messages"), _big("a_last_run", "Last Run Details"),
               _big("a_log", "Input/Log Files"), _big("a_lock", "Lock Model")))),
    Tab("Display", "P", (
        _group("Model", _big("a_undeformed", "Undeformed"), _big("a_loads", "Assigned Loads"),
               _menu("Assigned to Model", LARGE, "assigned", *(f"option:{k}" for k in ASSIGNED))),
        _group("Results", _big("a_deformed", "Deformed Shape"), _big("a_animate", "Animate"), _big("a_forces", "Frame Forces"),
               _big("a_shellf", "Shell Forces"), _big("a_react", "Support Reactions")),
        _group("Tables", _big("a_tables", "Data Tables")))),
    Tab("Design", "G", (
        _group("Prepare", _big("a_dset", "Design Settings"), _big("a_fdesign", "Design Data")),
        _group("Check", _big("a_dcheck", "Start Check")),
        _group("Results", _big("a_dratio", "Design Ratios"), _big("a_dsum", "Summary Table"), _big("a_dsteel", "Reinforcement"),
               _big("a_dsave", "Save Design Report")),
        _group("Calculation Report", _big("a_report_setup", "Report Setup"), _big("a_report", "Create Report")))),
    Tab("View", "V", (
        _group("Views", _big("a_3d", "3D View"), _big("a_xy", "Plan XY"), _big("a_xz", "Elevation XZ"),
               _big("a_yz", "Elevation YZ"), _small("a_up", "Up One Level"), _small("a_down", "Down One Level"),
               _small("a_rotate", "Rotate 3D"), _big("a_named", "Named Views")),
        _group("Zoom, Measure", _big("a_zoom", "Zoom All"), _small("a_zoom_box", "Zoom to Box"), _small("a_zoom_in", "Zoom In"),
               _small("a_zoom_out", "Zoom Out"), _small("a_zoom_prev", "Previous Zoom"), _small("a_measure", "Measure")),
        _group("Show", _big("a_dispopt", "Display Options"), _small("a_show_grid", "Grid"), _small("a_only", "Selection Only"),
               _small("a_hide", "Hide Selection"), _small("a_show_all", "Show All"), _small("a_limits", "Set Limits"),
               _small("a_plane", "Bounding Plane")),
        _group("Labels", _small("a_lab_n", "Node Labels"), _small("a_lab_f", "Frame Labels"), _small("a_lab_s", "Shell Labels")),
        _group("Windows", _big("a_props", "Property Window"), _small("a_two", "Two Windows"), _small("dock:tree", "Model Tree"),
               _small("dock:proposal_dock", "Claude Proposal")),
        _group("Picture", _small("a_picture", "Save Picture"), _small("a_copy_picture", "Copy Picture")))),
)

# the panel behind the File button; "Open Recent" is filled by the main window
FILE_KEY = "F"
FILE = (
    ("Model", ("a_new", "a_open", "a_save", "a_saveas")),
    ("Import", ("a_import_s2k", "a_import_dxf")),
    ("Export", ("a_excel", "a_export_s2k", "a_export_dxf")),
    ("Print", ("a_print", "a_print_tables", "a_page", "a_project")),
    ("Report", ("a_report_setup", "a_report")),
    ("Program", ("a_prefs", "a_dims", "a_dcolors", "a_ocolors", "a_tips", "a_claude", "a_help", "a_about", "a_quit")),
)

# the buttons of the title bar; None = a line between them. The first three always show, the user chooses the others
FIXED = ("a_save", "a_undo", "a_redo")
QUICK = ("a_new", "a_open", "a_print", None, "a_lock", "a_run", None, "a_3d", "a_rotate", "a_xy", "a_xz", "a_yz", "a_up", "a_down",
         "a_zoom", "a_zoom_box", "a_zoom_in", "a_zoom_out", "a_dispopt", None, "a_undeformed", "a_loads", "a_deformed", "a_forces",
         "a_shellf", "a_react", None, "a_tables", "a_excel", None, "a_claude")


def commands() -> Iterator[str]:
    """Every command of the tabs, the File panel and the title bar, as often as it is placed."""
    for tab in TABS:
        for group in tab.groups:
            for item in group.items:
                yield from item.commands
    for _, names in FILE:
        yield from names
    yield from FIXED
    yield from (k for k in QUICK if k)


def two_lines(label: str) -> str:
    """The label of a large button, broken at the space that makes the longer line shortest."""
    words = label.split(" ")
    breaks = [(max(len(a), len(b)), a + "\n" + b) for k in range(1, len(words))
              for a, b in [(" ".join(words[:k]), " ".join(words[k:]))]]
    return min(breaks)[1] if breaks else label


def fitting(widths: list, compact: list, available: int) -> int:
    """How many groups keep their full width: the others, from the right, shrink to one button (width in compact)."""
    for n in range(len(widths), 0, -1):
        if sum(widths[:n]) + sum(compact[n:]) <= available:
            return n
    return 0
