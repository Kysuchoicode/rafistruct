"""RafiStruct main window."""
from __future__ import annotations

import json
import os
import time
import traceback
from typing import Iterable, List, Optional

import numpy as np
from PySide6.QtCore import QLockFile, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QCursor, QKeySequence
from shiboken6 import isValid
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDockWidget, QFileDialog,
                               QFormLayout, QFrame, QInputDialog, QLabel, QMainWindow,
                               QMenu, QMenuBar, QMessageBox, QSpinBox, QSplitter, QToolBar, QToolButton, QVBoxLayout, QWidget)

from ..constraints import warnings as constraint_warnings
from ..design import to_html
from ..floor import add_slab_loads, panels
from ..mesh import divisions
from ..model import UNIT_FORCES, UNIT_LENGTHS
from .. import APP_NAME as APP
from .. import dxf, s2k
from . import checks as CH
from . import assigns as AS
from . import design_data as DD
from . import design_results as DR
from . import dialogs as D
from . import dynamics_ui as DY
from . import editing as ED
from . import editing_ui as EU
from . import former_name
from . import modelling_ui as MU
from . import patterns_ui as PU
from . import printing as PR
from . import report_ui as RU
from . import run_ui as RunUI
from . import selecting as SE
from . import session
from . import snapping as SN
from . import transform as TR
from . import units as GU
from ..assistant import editing as AE
from .assistant_ui import AssistantServer, ProposalDock
from .design_ui import DesignSettingsDialog, DesignSummaryWindow
from .document import Document, EditCancelled, Grid, grid_from_model, natsorted
from .geometry import rectangle
from .guide_ui import GuideWindow
from .help_ui import FormHelp
from .icons import icon
from .ribbon import Ribbon, action_of, file_menu, style_sheet
from .ribbon_icons import DRAWINGS
from .titlebar import PARTS, TitleBar, can_use_title_bar
from .window_frame import WindowFrame
from .colors_ui import DisplayColorsDialog, OutputColorsDialog
from .preferences import Preferences, length_factor
from .preferences_ui import DimensionsDialog, PreferencesDialog, apply_theme
from .properties_ui import PropertiesDock
from .draw_view_commands import DrawViewCommands
from .drawing_ui import ImportDrawingDialog, QuickDrawBox
from .page_layout import PageSetup
from .results import DESIGN_SUMMARY, REINFORCEMENT, build_table, result_tables
from .outline import objects_of
from .tables_ui import EditTablesDialog, TablesDialog, TablesWindow
from .templates import blank
from .tree_ui import ModelTree
from .viewer import ModelView
from .display_ui import RESULT_DIALOGS
from .load_display import LoadDisplay
from .view_ui import DisplayOptionsDialog, NameSelector

AUTOSAVE_SECONDS = 120
VIEW_MODES = ("select", "zoom", "rotate", "measure")       # mouse modes that do not change the model
FILE_FILTER = f"{APP} models (*.scm *.json);;All files (*)"


class MainWindow(DrawViewCommands, QMainWindow):
    def __init__(self):
        super().__init__()
        self.result_dialog = None       # Display > Deformed Shape, Frame or Shell Forces/Stresses, while open
        self.setWindowIcon(icon("app"))
        self.resize(QSize(1400, 860).boundedTo(self.screen().availableGeometry().size()))
        self.settings = QSettings(APP, APP)
        self.prefs = Preferences.from_json(self.settings.value("preferences"))
        self.doc: Optional[Document] = None
        self.autosave: Optional[session.AutoSave] = None  # started by start_automatic_save
        self.tables_windows = []
        self.design_window: Optional[DesignSummaryWindow] = None
        self.guide: Optional[GuideWindow] = None
        self.views: List[ModelView] = []
        self.frames: List[QFrame] = []
        self.active_view: Optional[ModelView] = None
        self.mode = "select"
        self.snaps = set(SN.DEFAULT)
        self.assistant = AssistantServer(lambda: self.doc, self)
        self._build_central()
        self._build_actions()
        self._build_menus()
        self._build_toolbars()
        self._build_draw_dock()
        self.tree = ModelTree(self)
        self.tree.opened.connect(lambda *a: self._safe(lambda: self.open_entry(*a)))
        self.addDockWidget(Qt.LeftDockWidgetArea, self.tree)
        self.resizeDocks([self.tree], [230], Qt.Horizontal)
        self.view_menu.addAction(self.tree.toggleViewAction())
        self.tree.toggleViewAction().setText("Show Model Tree")
        self.messages_dock = RunUI.MessagesDock(self)
        self.messages_dock.picked.connect(self.pick_message)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.messages_dock)
        self.messages_dock.hide()
        self.proposal_dock = ProposalDock(self)
        self.proposal_dock.applied.connect(lambda: self._safe(self.apply_proposal))
        self.proposal_dock.discarded.connect(lambda: self._safe(lambda: AE.discard(self.doc, self.doc.proposal)))
        self.addDockWidget(Qt.RightDockWidgetArea, self.proposal_dock)
        self.proposal_dock.hide()
        self.view_menu.addAction(self.proposal_dock.toggleViewAction())
        self.proposal_dock.toggleViewAction().setText("Show Proposal of Claude")
        self.properties_dock = PropertiesDock(self)
        self.addDockWidget(Qt.RightDockWidgetArea, self.properties_dock)
        self.properties_dock.setVisible(self._setting("property_window", False))
        self.properties_dock.visibilityChanged.connect(self._property_window_shown)
        self.a_props.setChecked(not self.properties_dock.isHidden())
        self.form_help = FormHelp(self)
        self.form_help.tips = self._setting("form_tips", True)
        self.a_tips.setChecked(self.form_help.tips)
        QApplication.instance().installEventFilter(self.form_help)
        self._build_status()
        self._build_ribbon()
        if self.prefs.dark:
            self._apply_theme(True)
        doc = blank(Grid.from_spacing(3, 6.0, 2, 5.0, 3, 3.6))      # an empty grid behind the window New Model
        if self._new_units() != GU.DEFAULT:
            GU.convert(doc, self._new_units())
        self.set_document(doc, fit=True)

    # ------------------------------------------------------------------ interface
    def _build_central(self):
        self.splitter = QSplitter(Qt.Horizontal)
        for k in range(2):
            fr = QFrame()
            fr.setFrameShape(QFrame.Box)
            lay = QVBoxLayout(fr)
            lay.setContentsMargins(2, 2, 2, 2)
            v = ModelView(fr, self)
            lay.addWidget(v)
            v.activated.connect(self.set_active_view)
            v.status.connect(self._coords)
            v.info_requested.connect(self.show_info)
            self.views.append(v)
            self.frames.append(fr)
            self.splitter.addWidget(fr)
        self.views[1].view = "XY"
        self.views[1].level = 1
        self.setCentralWidget(self.splitter)
        self.set_active_view(self.views[0])

    def act(self, text, slot, shortcut=None, icon_name=None, tip=None, checkable=False):
        a = QAction(text, self)
        if icon_name:
            a.setIcon(icon(icon_name))
            a.setProperty("icon_name", icon_name)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        if tip:
            a.setToolTip(tip)
            a.setStatusTip(tip)
        a.setCheckable(checkable)
        a.triggered.connect(lambda checked=False: self._safe(slot))
        return a

    def _safe(self, slot):
        try:
            slot()
        except EditCancelled:
            self.on_doc_change("model", rebuild=False)
            self.statusBar().showMessage("The model is locked and was not changed", 8000)
        except Exception as exc:  # do not let an error close the program
            traceback.print_exc()
            QMessageBox.critical(self, APP, f"Error: {exc}")

    def _build_actions(self):
        A = self.act
        self.a_new = A("New Model...", self.new_model, "Ctrl+N", "new")
        self.a_open = A("Open...", self.open_model, "Ctrl+O", "open")
        self.a_save = A("Save", self.save, "Ctrl+S", "save")
        self.a_saveas = A("Save As...", self.save_as, "Ctrl+Shift+S")
        self.a_excel = A("Export Tables to Excel...", self.export_dialog, None, "excel")
        self.a_picture = A("Save View as Picture...", self.save_picture)
        self.a_copy_picture = A("Copy View as Picture", self.copy_picture, "Ctrl+Shift+C")
        self.a_project = A("Project Information...", self.project_information)
        self.a_page = A("Page Setup...", self.page_setup)
        self.a_print = A("Print View...", self.print_view, "Ctrl+P", "print")
        self.a_print_tables = A("Print Tables...", self.print_tables, "Ctrl+Shift+T")
        self.a_report_setup = A("Report Setup...", lambda: RU.report_setup(self))
        self.a_report = A("Create Report...", lambda: RU.create_report(self), None, None, "The calculation report as a PDF or Word file")
        self.a_import_dxf = A("DXF Drawing...", self.import_dxf)
        self.a_import_s2k = A("SAP2000 Text File (.s2k)...", self.import_s2k)
        self.a_export_s2k = A("SAP2000 Text File (.s2k)...", self.export_s2k)
        self.a_export_dxf = A("DXF Drawing...", self.export_dxf)
        self.a_quit = A("Exit", self.close)
        self.a_undo = A("Undo", lambda: self.doc.undo(), "Ctrl+Z", "undo")
        self.a_redo = A("Redo", lambda: self.doc.redo(), "Ctrl+Y", "redo")
        self.a_delete = A("Delete Selected Objects", self.delete_selected, "Del", "delete")
        self.a_cut = A("Cut", self.cut, "Ctrl+X")
        self.a_copy = A("Copy", self.copy_selected, "Ctrl+C")
        self.a_paste = A("Paste...", self.paste, "Ctrl+V")
        self.a_move = A("Move...", self.move_selected, "Ctrl+M")
        self.a_nudge_left = A("Nudge Left", lambda: self.nudge(-1, 0), "Ctrl+Left")
        self.a_nudge_right = A("Nudge Right", lambda: self.nudge(1, 0), "Ctrl+Right")
        self.a_nudge_up = A("Nudge Up", lambda: self.nudge(0, 1), "Ctrl+Up")
        self.a_nudge_down = A("Nudge Down", lambda: self.nudge(0, -1), "Ctrl+Down")
        self.a_replicate = A("Replicate...", self.replicate, "Ctrl+R")
        self.a_coords = A("Node Coordinates...", self.edit_coordinates)
        self.a_extrude = A("Extrude...", self.extrude)
        self.a_template = A("Add to Model From Template...", self.add_template)
        self.a_divide = A("Divide Selected Frames...", self.divide_frames)
        self.a_crossings = A("Divide Selected Frames at Crossings", self.divide_at_crossings)
        self.a_join = A("Join Selected Frames", self.join_frames)
        self.a_merge = A("Merge Nodes...", self.merge_nodes)
        self.a_align = A("Align Nodes...", self.align_nodes)
        self.a_merge_dup = A("Merge Duplicates...", lambda: EU.merge_duplicates(self))
        self.a_copy_assigns = A("Copy Assigns", lambda: EU.copy_assigns(self))
        self.a_paste_assigns = A("Paste Assigns...", lambda: EU.paste_assigns(self))
        self.a_labels = A("Change Labels...", lambda: EU.change_labels(self))
        self.a_dbedit = A("Interactive Database Editing...", lambda: EditTablesDialog(self.doc, self).exec())
        self.a_mesh = A("Mesh Selected Shells...", self.mesh_shells)
        self.a_esc = A("Cancel Command / Deselect", self.escape, "Esc")
        # view
        self.a_3d = A("3D View", lambda: self.active_view.set_view("3D"), None, "view3d")
        self.a_rotate = A("Rotate 3D View", lambda: self.set_mode("rotate"), None, "rotate3d",
                          "Drag with the left button to turn the 3D view; Esc ends", True)
        self.a_xy = A("Plan XY", lambda: self.active_view.set_view("XY"), None, "viewxy")
        self.a_xz = A("Elevation XZ", lambda: self.active_view.set_view("XZ"), None, "viewxz")
        self.a_yz = A("Elevation YZ", lambda: self.active_view.set_view("YZ"), None, "viewyz")
        self.a_up = A("Up One Grid Line / Level", lambda: self.active_view.move_level(1), "PgUp",
                      "level_up")
        self.a_down = A("Down One Grid Line / Level", lambda: self.active_view.move_level(-1),
                        "PgDown", "level_down")
        self.a_zoom = A("Zoom All", lambda: self.active_view.zoom_all(), "Ctrl+E", "zoom_all")
        self.a_zoom_box = A("Zoom to Box", lambda: self.set_mode("zoom"), "F2", "zoom_box",
                            "Drag a box around the part to enlarge")
        self.a_zoom_in = A("Zoom In One Step", lambda: self.active_view.zoom_step(1), "Shift+F2", "zoom_in")
        self.a_zoom_out = A("Zoom Out One Step", lambda: self.active_view.zoom_step(-1), "Shift+F3", "zoom_out")
        self.a_zoom_prev = A("Previous Zoom", self.previous_zoom)
        self.a_named = A("Show Named View...", self.named_views)
        self.a_limits = A("Set Limits...", self.set_limits, None, None, "Show only what lies inside a box")
        self.a_plane = A("Show Bounding Plane", self.update_planes, None, None,
                         "Show the planes of the plan and elevation windows in the 3D view", True)
        self.a_measure = A("Measure", lambda: self.set_mode("measure"), None, None,
                           "Click points to measure distances, angles and areas; right click starts again", True)
        self.a_props = A("Show Floating Property Window", self.toggle_property_window, None, None,
                         "Show and change the properties of the selected objects", True)
        self.a_show_grid = A("Show Grid", lambda: self._toggle_option("grid"), "Ctrl+D", "grid", checkable=True)
        self.a_only = A("Show Selection Only", self.show_selection_only, "Ctrl+Shift+J", "show_only")
        self.a_hide = A("Remove Selection from View", self.remove_from_view, None, "show_remove")
        self.a_show_all = A("Show All", self.show_all, "Ctrl+Shift+A", "show_all")
        # what is assigned, written on the model (display options of the active window)
        self.option_actions = {"grid": self.a_show_grid}
        for key, text in (("joint_restraints", "Joint Restraints"), ("joint_springs", "Joint Springs"),
                          ("joint_diaphragms", "Joint Constraints"), ("frame_releases", "Frame End Releases"),
                          ("frame_end_offsets", "Frame End Offsets"), ("frame_modifiers", "Frame Property Modifiers"),
                          ("frame_limits", "Frame Tension/Compression Limits"), ("frame_springs", "Line Springs"),
                          ("frame_local_axes", "Frame Local Axes"), ("shell_modifiers", "Shell Property Modifiers"),
                          ("shell_springs", "Area Springs"), ("shell_local_axes", "Shell Local Axes")):
            self.option_actions[key] = A(text, lambda k=key: self._toggle_option(k), checkable=True)
        self.a_dispopt = A("Set Display Options...", self.display_options, "Ctrl+W", "display_options")
        self.a_two = A("Two View Windows", self.toggle_two, None, checkable=True)
        self.a_two.setChecked(True)
        self.a_lab_n = A("Node Labels", lambda: self._toggle_label("show_node_labels"), checkable=True)
        self.a_lab_f = A("Frame Labels", lambda: self._toggle_label("show_frame_labels"), checkable=True)
        self.a_lab_s = A("Shell Labels", lambda: self._toggle_label("show_shell_labels"), checkable=True)
        # define
        self.a_grid = A("Grid...", self.define_grid, None, "grid")
        self.a_mat = A("Materials...", lambda: D.MaterialsDialog(self).exec())
        self.a_sec = A("Frame Sections...", lambda: D.SectionsDialog(self).exec())
        self.a_ssec = A("Shell Sections...", lambda: D.ShellSectionsDialog(self).exec())
        self.a_lprop = A("Link/Support Properties...", lambda: D.LinkPropertiesDialog(self).exec())
        self.a_psets = A("Named Property Sets...", lambda: EU.PropertySetsDialog(self).exec())
        self.a_groups = A("Groups...", lambda: D.GroupsDialog(self).exec())
        self.a_constraints = A("Joint Constraints...", lambda: MU.ConstraintsDialog(self).exec(), None, None,
                               "Body, Diaphragm, Plate, Rod, Beam, Equal, Local, Weld and Line")
        self.a_patterns = A("Joint Patterns...", lambda: PU.JointPatternsDialog(self).exec())
        self.a_cases = A("Load Cases...", lambda: D.LoadCasesDialog(self).exec())
        self.a_combos = A("Load Combinations...", lambda: D.CombinationsDialog(self).exec())
        self.a_mass = A("Mass Source and Modes...", lambda: DY.MassSourceDialog(self).exec())
        self.a_spectra = A("Response Spectra...", lambda: DY.SpectraDialog(self).exec())
        self.a_quakes = A("Response Spectrum Cases...", lambda: DY.SpectrumCasesDialog(self).exec())
        # draw / select
        self.mode_group = QActionGroup(self)
        self.a_select = A("Select", lambda: self.set_mode("select"), None, "select", checkable=True)
        self.a_dframe = A("Draw Frame", lambda: self.set_mode("frame"), None, "frame",
                          "Draw frame: click nodes / grid intersections in turn", True)
        self.a_qframe = A("Quick Draw Frame on Grid", lambda: self.set_mode("quick_frame"), None,
                          "quick_frame", "Click a grid line segment to create a frame", True)
        self.a_qbeam = A("Quick Draw Secondary Beams", lambda: self.set_mode("quick_beam"), None, None,
                         "In plan: click inside a grid cell to fill it with secondary beams", True)
        self.a_qbrace = A("Quick Draw Braces", lambda: self.set_mode("quick_brace"), None, None,
                          "In elevation: click inside a grid cell to draw braces in it", True)
        self.a_reshape = A("Reshape", lambda: self.set_mode("reshape"), None, None,
                           "Drag a node with the mouse; the elements at it follow", True)
        self.a_dshell = A("Draw 4-Point Shell", lambda: self.set_mode("shell"), None, "shell",
                          "Draw shell: click the 4 corners in order around it", True)
        self.a_qshell = A("Quick Draw Shell in Grid Cell", lambda: self.set_mode("quick_shell"), None,
                          "quick_shell", "In plan / elevation: click inside a grid cell", True)
        self.a_rshell = A("Draw Rectangular Shell", lambda: self.set_mode("rect_shell"), None, "rect_shell",
                          "Draw a rectangular shell: click two opposite corners", True)
        self.a_pshell = A("Draw Polygon Shell", lambda: self.set_mode("poly_shell"), None, "poly_shell",
                          "Draw a polygon: click its corners in order, then right click or the first corner", True)
        self.a_dnode = A("Draw Node", lambda: self.set_mode("node"), None, "node",
                         "Draw a node on its own; on a frame it divides the frame", True)
        self.a_dlink1 = A("Draw One-Joint Link", lambda: self.set_mode("link1"), None, "link1",
                          "Draw a link between a node and the ground: click the node", True)
        self.a_dlink2 = A("Draw Two-Joint Link", lambda: self.set_mode("link2"), None, "link2",
                          "Draw a link between two nodes: click both", True)
        self.snap_actions = []
        for key, text in SN.SNAPS:
            a = A(text, self._snaps_changed, None, f"snap_{key}", f"Snap to: {text}", True)
            a.setData(key)
            a.setChecked(key in self.snaps)
            self.snap_actions.append(a)
        for a in (self.a_select, self.a_dframe, self.a_qframe, self.a_dshell, self.a_qshell, self.a_rshell,
                  self.a_pshell, self.a_dnode, self.a_dlink1, self.a_dlink2, self.a_rotate, self.a_qbeam, self.a_qbrace,
                  self.a_reshape, self.a_measure):
            self.mode_group.addAction(a)
        self.a_select.setChecked(True)
        self.a_sel_all = A("Select All", self.select_all, "Ctrl+A", "sel_all")
        self.a_sel_by = A("Select by Property...", self.select_by, None, "sel_by")
        self.a_desel_by = A("Deselect by Property...", self.deselect_by, None, "sel_less")
        self.a_sel_prev = A("Get Previous Selection", self.previous_selection, "Ctrl+J", "sel_previous")
        self.a_sel_clear = A("Clear Selection", self.clear_selection, "Ctrl+Q", "sel_clear")
        self.a_sel_inv = A("Invert Selection", self.invert_selection)
        self.a_sel_group = A("Select Groups...", self.select_groups)
        self.a_sel_dup = A("Select Duplicates", lambda: EU.select_duplicates(self))
        # assign
        self.a_restraint = A("Joint Restraints...", self.assign_restraint, None, "restraint")
        self.a_floor = A("Joint Constraints...", self.assign_constraints, None, None,
                         "Rigid floors (Diaphragm) and the other constraints between nodes")
        self.a_offsets = A("End Length Offsets...", self.assign_end_offsets)
        self.a_sangle = A("Local Axis Angle...", self.assign_shell_angle)
        self.a_smods = A("Property Modifiers...", self.assign_shell_modifiers)
        self.a_slab = A("Slab Load to Beams...", self.assign_slab_load)
        self.a_spring = A("Joint Springs...", self.assign_spring)
        self.a_npattern = A("Joint Pattern Values...", self.assign_pattern_values)
        self.a_nmass = A("Joint Masses...", self.assign_mass)
        self.a_link1 = A("One-Joint Links (Supports)...", self.assign_one_joint_links)
        self.a_link2 = A("Link Between Two Selected Nodes...", self.assign_two_joint_link)
        self.a_fsec = A("Frame Section...", self.assign_frame_section)
        self.a_release = A("Frame End Releases...", self.assign_releases)
        self.a_angle = A("Local Axis Angle...", self.assign_angle)
        self.a_tclim = A("Tension/Compression Limits...", self.assign_tc_limits)
        self.a_mods = A("Property Modifiers...", self.assign_modifiers)
        self.a_wall = A("Connect to Wall...", self.assign_wall_connection)
        self.a_fdesign = A("Design Data...", self.assign_design_data)
        self.a_lspring = A("Line Springs...", self.assign_line_springs)
        self.a_aspring = A("Area Springs...", self.assign_area_springs)
        self.a_ssec_assign = A("Shell Section...", self.assign_shell_section)
        self.a_nload = A("Joint Loads...", self.assign_nodal_load)
        self.a_settle = A("Support Settlement...", self.assign_settlement)
        self.a_dload = A("Frame Distributed Loads...", self.assign_dist_load)
        self.a_pload = A("Frame Point Loads...", self.assign_point_load)
        self.a_ftemp = A("Frame Temperature Loads...", lambda: self.assign_temperature(False))
        self.a_stemp = A("Shell Temperature Loads...", lambda: self.assign_temperature(True))
        self.a_sload = A("Shell Uniform Loads...", self.assign_shell_load)
        self.a_spress = A("Shell Surface Pressure...", self.assign_shell_pressure)
        self.a_group_assign = A("Assign to Group...", self.assign_to_group)
        # analysis, display
        self.a_run = A("Run Analysis", self.run_dialog, "F5", "run")
        self.a_options = A("Set Analysis Options...", self.analysis_options)
        self.a_messages = A("Show Messages", self.show_messages)
        self.a_last_run = A("Show Last Run Details...", lambda: RU.LastRunDialog(self.doc, self).exec())
        self.a_log = A("Show Input/Log Files...", lambda: RU.show_text(self, RU.TextWindow.LOG))
        self.a_lock = A("Lock Model", self.toggle_lock, None, "lock",
                        "The model is locked after an analysis, so that its results stay valid. Unlocking deletes them", True)
        self.a_check = A("Check Model", self.check_model)
        self.a_undeformed = A("Undeformed Model", lambda: self.set_display("model"), "F4",
                              "undeformed")
        self.a_deformed = A("Deformed Shape...", lambda: self.display_dialog("deformed"), "F6",
                            "deformed")
        self.a_forces = A("Frame Forces/Stresses...", lambda: self.display_dialog("forces"), "F8", "forces")
        self.a_shellf = A("Shell Forces/Stresses...", lambda: self.display_dialog("shell"), "F9",
                          "shellforces")
        self.a_animate = A("Animate Deformed Shape", self.animate, "Shift+F6", "animate",
                           "Start or stop moving the deformed shape or mode of the active view", True)
        self.a_react = A("Support Reactions...", lambda: self.display_dialog("reactions"), None,
                         "reactions")
        self.a_loads = A("Assigned Loads...", lambda: self.display_dialog("loads"), None, "loads")
        self.a_tables = A("Data Tables...", self.show_tables, "Ctrl+T", "tables")
        # design
        self.a_dset = A("Design Settings...", self.design_settings)
        self.a_dcheck = A("Start Design Check", self.start_design)
        self.a_dratio = A("Display Design Ratios", lambda: self.set_display("design"))
        self.a_dsum = A("Design Summary Table...", self.design_summary)
        self.a_dsteel = A("Reinforcement Table...", self.reinforcement_table)
        self.a_dsave = A("Save Design Report...", self.save_design_report)
        self.a_prefs = A("Preferences...", self.preferences)
        self.a_dims = A("Dimensions/Tolerances...", self.dimensions)
        self.a_dcolors = A("Set Display Colors...", self.display_colors)
        self.a_ocolors = A("Set Output Colors...", self.output_colors)
        self.a_claude = A("Connect to Claude Desktop", self.toggle_claude, None, "claude",
                          "Let Claude Desktop on this computer read the open model. What Claude reads is sent to Anthropic. "
                          "Off each time the program starts", True)
        self.a_tips = A("Show Tool Tips In Forms", self.toggle_form_tips, None, None,
                        "Explain a field of a window when the mouse rests on it", True)
        self.a_help = A("Contents and Index", self.show_help, "F1", None, "The user guide; F1 in a window opens its chapter")
        self.a_about = A("About", self.about)

    def _build_menus(self):
        mb = self.menu_bar = QMenuBar()     # stands between the title bar and the Ribbon, see _build_ribbon

        def menu(title, items):
            m = mb.addMenu(title)
            for it in items:
                if it is None:
                    m.addSeparator()
                elif isinstance(it, tuple):
                    sub = m.addMenu(it[0])
                    for a in it[1]:
                        sub.addAction(a) if a else sub.addSeparator()
                else:
                    m.addAction(it)
            return m

        file_menu = menu("&File", [self.a_new, self.a_open, None, self.a_save, self.a_saveas, None,
                                   ("Import", [self.a_import_s2k, self.a_import_dxf]),
                                   ("Export", [self.a_excel, self.a_export_s2k, self.a_export_dxf]), None,
                                   self.a_project, self.a_page, self.a_print, self.a_print_tables, None,
                                   self.a_report_setup, self.a_report, None,
                                   self.a_picture, self.a_copy_picture, None, self.a_quit])
        self.recent_menu = QMenu("Open Recent", self)
        file_menu.insertMenu(file_menu.actions()[2], self.recent_menu)
        self._fill_recent()
        menu("&Edit", [self.a_undo, self.a_redo, None, self.a_cut, self.a_copy, self.a_paste, self.a_delete, None,
                      self.a_copy_assigns, self.a_paste_assigns, None, self.a_move, ("Nudge", [self.a_nudge_left, self.a_nudge_right, self.a_nudge_up, self.a_nudge_down]),
                      self.a_replicate, self.a_coords,
                      self.a_template, None, self.a_extrude,
                      ("Edit Nodes", [self.a_merge, self.a_align]),
                      ("Edit Frames", [self.a_divide, self.a_crossings, self.a_join]), self.a_mesh,
                      None, self.a_merge_dup, self.a_labels, None, self.a_dbedit])
        self.view_menu = menu("&View", [self.a_3d, self.a_xy, self.a_xz, self.a_yz, self.a_rotate, None, self.a_up, self.a_down,
                      None, self.a_zoom_box, self.a_zoom, self.a_zoom_in, self.a_zoom_out, self.a_zoom_prev, self.a_named, None, self.a_limits,
                      self.a_plane, self.a_measure, None, self.a_show_grid,
                      self.a_only, self.a_hide, self.a_show_all, None, ("Show Labels", [self.a_lab_n, self.a_lab_f, self.a_lab_s]),
                      self.a_dispopt, None, self.a_two, self.a_props])
        menu("&Define", [self.a_grid, None, self.a_mat, self.a_sec, self.a_ssec, self.a_lprop, self.a_psets, None, self.a_constraints,
                         self.a_patterns, self.a_groups, None, self.a_cases, self.a_combos, None, self.a_mass, self.a_spectra,
                         self.a_quakes])
        menu("Dra&w", [self.a_select, self.a_reshape, None, self.a_dnode, self.a_dframe, self.a_qframe, self.a_qbeam, self.a_qbrace, None, self.a_dshell,
                     self.a_rshell, self.a_pshell, self.a_qshell, None, self.a_dlink1, self.a_dlink2, None,
                     ("Snap to", self.snap_actions)])
        menu("&Select", [self.a_sel_all, self.a_sel_by, self.a_sel_group, self.a_sel_dup, self.a_sel_inv,
                         self.a_sel_prev, None, self.a_desel_by, self.a_sel_clear, None, self.a_esc])
        menu("&Assign", [("Joint", [self.a_restraint, self.a_spring, self.a_nmass, self.a_npattern, self.a_floor, None, self.a_link1,
                                    self.a_link2]),
                      ("Frame", [self.a_fsec, self.a_release, self.a_angle, self.a_mods, self.a_tclim,
                                 self.a_offsets, self.a_wall, self.a_lspring, None, self.a_fdesign]),
                      ("Shell", [self.a_ssec_assign, self.a_sangle, self.a_smods, self.a_aspring]), None,
                      ("Joint Loads", [self.a_nload, self.a_settle]),
                      ("Frame Loads", [self.a_dload, self.a_pload, self.a_slab, self.a_ftemp]),
                      ("Shell Loads", [self.a_sload, self.a_spress, self.a_stemp]), None, self.a_group_assign])
        menu("A&nalyze", [self.a_options, None, self.a_check, self.a_run, self.a_messages, self.a_last_run, self.a_log, None, self.a_lock])
        assigned = [a for k, a in self.option_actions.items() if k != "grid"]
        menu("Dis&play", [self.a_undeformed, self.a_loads, ("Assigned to the Model", assigned), None, self.a_deformed, self.a_forces,
                          self.a_shellf, self.a_react, None, self.a_animate, None, self.a_tables])
        menu("Desi&gn", [self.a_dset, self.a_dcheck, None, self.a_dratio, self.a_dsum, self.a_dsteel, self.a_dsave])
        menu("&Options", [self.a_prefs, self.a_dims, None, self.a_dcolors, self.a_ocolors, None, self.a_tips, None, self.a_claude])
        menu("&Help", [self.a_help, self.a_about])

    def _build_toolbars(self):
        self._sync_label_actions()
        left = self.draw_bar = QToolBar("Draw and select")
        left.setObjectName("draw_tb")
        self.addToolBar(Qt.LeftToolBarArea, left)
        for a in (self.a_select, None, self.a_dnode, self.a_dframe, self.a_qframe, self.a_dshell, self.a_rshell,
                  self.a_pshell, self.a_qshell, self.a_dlink1, self.a_dlink2, None, self.a_restraint, self.a_delete, None, self.a_grid):
            left.addAction(a) if a else left.addSeparator()

    def _build_ribbon(self):
        """Title bar, menu bar and Ribbon, one under the other above the views."""
        for name in DRAWINGS:
            if name.startswith(("a_", "dock:")):
                self._ribbon_icon(action_of(self, name), name)
        self._ribbon_icon(self.a_link1, "link1")
        self._ribbon_icon(self.a_link2, "link2")
        self._ribbon_icon(self.proposal_dock.toggleViewAction(), "claude")
        self.a_ribbon = self.act("Show Ribbon", lambda: self.show_part("ribbon", self.ribbon.collapsed), "Ctrl+F1")
        # the shortcut of an action works only while a widget that has it shows: the window always does
        self.addActions([a for a in self.findChildren(QAction) if not a.shortcut().isEmpty()])
        self.title_bar = TitleBar(self, can_use_title_bar())
        self.window_frame: Optional[WindowFrame] = None
        if self.title_bar.in_title_bar:
            self.setWindowFlag(Qt.FramelessWindowHint, True)
            self.window_frame = WindowFrame(self, self.title_bar.is_empty_at)
            QApplication.instance().installNativeEventFilter(self.window_frame)
        self.ribbon = Ribbon(self, file_menu(self, self.recent_menu))
        self.ribbon.collapsed_changed.connect(lambda collapsed: self._remember_part("ribbon", not collapsed))
        top = self.top_area = QWidget()
        lay = QVBoxLayout(top)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        for w in (self.title_bar, self.menu_bar, self.ribbon):
            lay.addWidget(w)
        self.setMenuWidget(top)
        for w in (self, top):
            w.setContextMenuPolicy(Qt.NoContextMenu)        # Qt would offer to hide the toolbars in a second way
        top.setStyleSheet(style_sheet(self.prefs.dark))
        self.restore_parts()

    def _ribbon_icon(self, action: QAction, name: str) -> None:
        if action.icon().isNull():
            action.setIcon(icon(name))
            action.setProperty("icon_name", name)
            action.setIconVisibleInMenu(False)

    # what the arrow of the title bar shows and hides; kept for the next start
    def restore_parts(self) -> None:
        shown = self._setting("window_parts", {})
        for key, _ in PARTS:
            self._set_part(key, bool(shown.get(key, True)))

    def _setting(self, name: str, default):
        """A setting saved as JSON; the default if it is missing or cannot be read."""
        try:
            value = json.loads(self.settings.value(name))
            return value if isinstance(value, type(default)) else default
        except (TypeError, ValueError):
            return default

    def _remember_part(self, key: str, on: bool) -> None:
        self.settings.setValue("window_parts", json.dumps({**self._setting("window_parts", {}), key: on}))

    def parts_shown(self) -> dict:
        return {"menu": not self.menu_bar.isHidden(), "quick": self.title_bar.buttons_on, "draw": not self.draw_bar.isHidden(),
                "ribbon": not self.ribbon.collapsed}

    def show_part(self, key: str, on: bool) -> None:
        self._set_part(key, on)
        self._remember_part(key, on)

    def _set_part(self, key: str, on: bool) -> None:
        if key == "menu":
            self.menu_bar.setVisible(on)
            self.ribbon.set_tab_keys(not on)
        elif key == "quick":
            self.title_bar.set_buttons(on, set(self._setting("hidden_buttons", [])))
            self.title_bar.panel.fill(self.parts_shown(), self.title_bar.hidden)
        elif key == "draw":
            self.draw_bar.setVisible(on)
        else:
            self.ribbon.set_collapsed(not on)

    def show_button(self, key: str, on: bool) -> None:
        """Show or hide one button of the title bar."""
        hidden = set(self._setting("hidden_buttons", []))
        hidden = hidden - {key} if on else hidden | {key}
        self.settings.setValue("hidden_buttons", json.dumps(sorted(hidden)))
        self.title_bar.set_buttons(self.title_bar.buttons_on, hidden)

    def _build_draw_dock(self):
        self.draw_dock = QDockWidget("Drawing properties", self)
        self.draw_dock.setObjectName("draw_dock")
        w = QWidget()
        fl = QFormLayout(w)
        self.cb_frame_sec = QComboBox()
        self.cb_shell_sec = QComboBox()
        self.sp_n1 = QSpinBox(minimum=1, maximum=50, value=1)
        self.sp_n2 = QSpinBox(minimum=1, maximum=50, value=1)
        self.ed_size = D.SciEdit(0.0)
        self.cb_link = QComboBox()
        self.ed_offset = [D.SciEdit(0.0) for _ in range(3)]
        self.quick_box = QuickDrawBox()
        fl.addRow(self.quick_box)
        fl.addRow("Frame section", self.cb_frame_sec)
        fl.addRow("Shell section", self.cb_shell_sec)
        fl.addRow("Shell divisions along edge 1", self.sp_n1)
        fl.addRow("Shell divisions along edge 2", self.sp_n2)
        self.ed_size.setToolTip("Rectangles and polygons are divided into elements not larger than this. "
                                "0: rectangles use the divisions above, polygons get as few elements as possible.")
        fl.addRow("Largest element (0 = off)", self.ed_size)
        fl.addRow("Link property", self.cb_link)
        for ax, w_ in zip("XYZ", self.ed_offset):
            w_.setToolTip("A drawn node is placed at this distance from the point clicked.")
            fl.addRow(f"Node offset {ax}", w_)
        tip = QLabel("Right click or Esc to finish the current line. Right click or the first corner closes a polygon.")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#607080")
        fl.addRow(tip)
        self.draw_dock.setWidget(w)
        self.addDockWidget(Qt.RightDockWidgetArea, self.draw_dock)
        self.draw_dock.hide()

    def _build_status(self):
        sb = self.statusBar()
        self.lb_sel = QLabel()
        self.lb_coords = QLabel()
        self.lb_state = QLabel()
        self.lb_units = QToolButton()
        self.lb_units.setAutoRaise(True)
        self.lb_units.setPopupMode(QToolButton.InstantPopup)
        self.lb_units.setToolTip("Units of the model. Choosing others converts every number of the model.")
        units_menu = QMenu(self)
        self.lb_units.setMenu(units_menu)
        units_menu.aboutToShow.connect(self._fill_units)
        self.find_box = NameSelector(self.select_names)
        self.lb_claude = QLabel("  Claude Desktop can read this model  ")
        self.lb_claude.hide()
        sb.addPermanentWidget(self.lb_claude)
        sb.addPermanentWidget(self.find_box)
        sb.addPermanentWidget(self.lb_sel)
        sb.addPermanentWidget(self.lb_coords)
        sb.addPermanentWidget(self.lb_state)
        sb.addPermanentWidget(self.lb_units)

    def toggle_claude(self) -> None:
        """Switch the connection with Claude Desktop on or off."""
        try:
            if self.assistant.is_on():
                self.assistant.stop()
            else:
                self.assistant.start()
        finally:
            self.a_claude.setChecked(self.assistant.is_on())
            self.lb_claude.setVisible(self.assistant.is_on())

    def apply_proposal(self) -> None:
        """Apply of the proposal panel: change the model, then run what the proposal asks for."""
        doc, p = self.doc, self.doc.proposal
        AE.apply(doc, p)
        self.statusBar().showMessage(f"Applied: {p.title}. Undo takes it back" if p.changes else f"Applied: {p.title}", 8000)
        if p.run != AE.NO_RUN:
            self.run_analysis()
            if p.run == AE.DESIGN and doc.analysis is not None:
                doc.selection = {o for o in doc.selection if o[0] != "frame"}      # the design check takes selected frames only
                self.start_design()

    def select_names(self, kind: str, text: str, zoom: bool = False) -> None:
        """Add the objects typed in the status bar to the selection; zoom: also bring them into view."""
        found, missing = SE.by_name(self.doc.model, kind, text)
        if found:
            self.add_to_selection(found)
            if zoom:
                self.active_view.look_at(self.doc.points_of(found))
        msg = f"{len(found)} {kind}{'' if len(found) == 1 else 's'} added to the selection"
        if missing:
            rest = f" and {len(missing) - 8} more" if len(missing) > 8 else ""
            msg += f". Not in the model: {', '.join(missing[:8])}{rest}"
        self.find_box.set_missing(bool(missing))
        self.statusBar().showMessage(msg, 10000)

    def _coords(self, text):
        self.lb_coords.setText("  " + text + "  ")

    # ------------------------------------------------------------------ document
    def set_document(self, doc: Document, fit: bool = True):
        if self.doc is not None:
            self.doc.listeners.clear()
        self.doc = doc
        if self.autosave is not None:
            self.autosave.clear()  # the changes of the model that was open were saved or discarded
        self.assign_clipboard = AS.AssignClipboard()
        self.clipboard = TR.Clipboard()  # copied objects refer to the sections and load cases of their model
        doc.listeners.append(self.on_doc_change)
        doc.on_locked = self._ask_unlock
        self.messages_dock.show_messages(doc.messages)
        self.messages_dock.hide()
        self._units_shown = GU.units_of(doc.model)
        for v in self.views:
            v.deformed.scale = v.forces.scale = None
            v.deformed.range = v.shell.range = None
            v.shell.averaging, v.shell.groups = "all" if v.shell.averaging == "groups" else v.shell.averaging, ()
            v.set_document(doc)
        self.on_doc_change("model", rebuild=False)

    def on_doc_change(self, what: str, rebuild: bool = True):
        if what != "selection":
            self.proposal_dock.show_proposal(self.doc)
        if what == "proposal":                      # the model is as before
            for v in self.views:
                v.update_proposal()
            if self.doc.proposal.status == AE.WAITING:
                if not self.proposal_dock.isVisible():
                    self.proposal_dock.show()
                    self.resizeDocks([self.proposal_dock], [420], Qt.Horizontal)
                self.proposal_dock.raise_()
                QApplication.alert(self)
            return
        if self.autosave is not None and what != "selection":
            self.autosave.changed()
        now = GU.units_of(self.doc.model)
        if now != self._units_shown:        # also after undo: every coordinate has changed
            if now and self._units_shown:
                c = GU.Factors.between(self._units_shown, now)
                for w in (self.ed_size, self.quick_box.spacing, *self.ed_offset):
                    w.setValue(c(w.value(), 0, 1))
                for v in self.views:
                    v.lengths_converted(c(1.0, 0, 1))
            self._units_shown = now
            for v in self.views:
                v._camera_set, v._zooms = False, []
                v.deformed.scale = v.forces.scale = v.deformed.range = v.shell.range = None
        if what == "selection":
            for v in self.views:
                v.update_selection()
        elif rebuild:
            self._close_result_dialog()
            for v in self.views:
                if what == "model" and v.display != "loads":
                    v.display = "model"
                v.rebuild()
        self._refresh_draw_props()
        self._update_title()
        n = len(self.doc.selection)
        self.lb_sel.setText(f"  Selected: {n}  " if n else "")
        self.a_undo.setEnabled(self.doc.can_undo())
        self.a_redo.setEnabled(self.doc.can_redo())
        has = self.doc.analysis is not None
        self.a_lock.setChecked(self.doc.locked)
        for a in (self.a_deformed, self.a_forces, self.a_shellf, self.a_react, self.a_animate):
            a.setEnabled(has)
        self.a_animate.setChecked(self.active_view.animated)
        for a in (self.a_dratio, self.a_dsum, self.a_dsteel, self.a_dsave):
            a.setEnabled(self.doc.design is not None)
        self.tree.show_model(self.doc)
        self.properties_dock.refresh()
        self._close_old_design_windows()
        m = self.doc.model
        self.lb_units.setText(f" {GU.text(m.units, m.temperature_unit)} ")
        self.lb_state.setText(
            f"  {len(m.nodes)} nodes, {len(m.frames)} frames, {len(m.shells)} shells  |  " +
            ("Analysed" if has else "Not analysed") + (", locked  " if self.doc.locked else "  "))

    def _close_old_design_windows(self):
        """Windows with design results that are no longer valid are closed."""
        cur = self.doc.design
        if self.design_window is not None and self.design_window.report is not cur:
            self.design_window.close()
            self.design_window = None
        for w in list(self.tables_windows):
            if {DESIGN_SUMMARY, REINFORCEMENT} & set(w.names) and w.design is not cur:
                w.close()
                self.tables_windows.remove(w)

    def _update_title(self):
        name = os.path.basename(self.doc.path) if self.doc.path else self.doc.model.name
        self.setWindowTitle(f"{name}{' *' if self.doc.dirty else ''} - {APP}")

    def _refresh_draw_props(self):
        for cb, names in ((self.cb_frame_sec, self.doc.model.frame_sections()),
                          (self.cb_shell_sec, list(self.doc.model.shell_sections)),
                          (self.cb_link, list(self.doc.model.link_properties))):
            cur = cb.currentText()
            if [cb.itemText(i) for i in range(cb.count())] != names:
                cb.clear()
                cb.addItems(names)
                if cur in names:
                    cb.setCurrentText(cur)

    def set_active_view(self, v: ModelView):
        self.active_view = v
        for fr, vv in zip(self.frames, self.views):
            fr.setStyleSheet("QFrame { border: 2px solid %s; }" %
                             ("#2F5D8A" if vv is v else "#C8D0D8"))
        if hasattr(self, "option_actions"):
            self._sync_label_actions()
            self.a_animate.setChecked(v.animated)

    def toggle_two(self):
        self.frames[1].setVisible(self.a_two.isChecked())
        if not self.a_two.isChecked():
            self.set_active_view(self.views[0])
        self.update_planes()

    def _toggle_label(self, attr):
        v = self.active_view
        setattr(v, attr, not getattr(v, attr))
        v.rebuild()
        self._sync_label_actions()

    def display_options(self):
        import copy as _copy

        def apply(d):
            for v in (self.views if d.apply_all.isChecked() else [self.active_view]):
                v.opts = _copy.copy(d.options())
                v.rebuild()
            self._sync_label_actions()

        d = DisplayOptionsDialog(self.active_view.opts, apply, self)
        if d.exec() == QDialog.Accepted:
            apply(d)

    def _sync_label_actions(self):
        v = self.active_view
        self.a_lab_n.setChecked(v.show_node_labels)
        self.a_lab_f.setChecked(v.show_frame_labels)
        self.a_lab_s.setChecked(v.show_shell_labels)
        for key, a in self.option_actions.items():
            a.setChecked(bool(getattr(v.opts, key)))

    def _toggle_option(self, key: str):
        v = self.active_view
        setattr(v.opts, key, not getattr(v.opts, key))
        v.rebuild()
        self._sync_label_actions()

    def _snaps_changed(self):
        self.snaps = {a.data() for a in self.snap_actions if a.isChecked()}
        for v in self.views:
            v._snap_pts = None

    # part of the model in the active window
    def show_selection_only(self):
        if self._need_any():
            self.active_view.hidden = SE.hidden_by_only(self.doc.model, self.doc.selection)
            self.active_view.rebuild()

    def remove_from_view(self):
        if self._need_any():
            v = self.active_view
            v.hidden = SE.hidden_by_removal(self.doc.model, v.hidden, self.doc.selection)
            v.rebuild()
            self.clear_selection()      # nobody should assign to objects that cannot be seen

    def show_all(self):
        self.active_view.hidden, self.active_view.limits = set(), None
        self.active_view.rebuild()

    def confirm_discard(self) -> bool:
        if self.doc is None or not self.doc.dirty:
            return True
        r = QMessageBox.question(self, APP, "The model has changed. Save it?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def start(self, path: Optional[str] = None) -> None:
        """What the program begins with: the model file it was started with, a recovered model, or else New Model."""
        first = self.doc
        if path:
            self._safe(lambda: self.open_model(path))
        self._safe(self.offer_recovery)
        if self.doc is first:
            self._safe(self.new_model)

    def _new_units(self) -> GU.Units:
        """Units of new models: those kept by the user, or the default."""
        kept = str(self.settings.value("units") or "")
        return next((u for u in GU.SYSTEMS if GU.text(*u) == kept), GU.DEFAULT)

    def new_model(self):
        if not self.confirm_discard():
            return
        d = D.NewModelDialog(self._new_units(), self)
        if d.exec() == QDialog.Accepted:
            try:
                doc = d.build()
            except ValueError as exc:
                return QMessageBox.warning(self, APP, f"{exc}.")
            if d.keep_units.isChecked():
                self.settings.setValue("units", GU.text(*d.units.currentData()))
            self.set_document(doc)

    def open_model(self, path: Optional[str] = None):
        if not self.confirm_discard():
            return
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "Open Model", self._last_dir(), FILE_FILTER)
        if path:
            self.set_document(Document.open(path))
            self._remember(path)
            changed = CH.changed_results(self.doc)
            if changed:
                self.messages_dock.show_messages(changed)

    def _last_dir(self) -> str:
        return str(self.settings.value("last_dir", os.path.expanduser("~")))

    def save(self) -> bool:
        if not self.doc.path:
            return self.save_as()
        self.doc.save(self.doc.path)
        self._saved()
        self._remember(self.doc.path)
        self.statusBar().showMessage(f"Saved {self.doc.path}", 4000)
        return True

    def save_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, "Save Model", os.path.join(
            self._last_dir(), (self.doc.model.name or "mo_hinh") + ".scm"), FILE_FILTER)
        if not path:
            return False
        self.doc.save(path)
        self._saved()
        self._remember(path)
        return True

    def _saved(self) -> None:
        if self.autosave is not None:
            self.autosave.clear()
        self._update_title()

    # ------------------------------------------------------------------ recent files
    def _recent(self) -> List[str]:
        v = self.settings.value("recent") or []
        return [v] if isinstance(v, str) else list(v)  # QSettings returns a list of one text as the text

    def _set_recent(self, files: List[str]) -> None:
        self.settings.setValue("recent", files)
        self.settings.sync()
        self._fill_recent()

    def _remember(self, path: str) -> None:
        self.settings.setValue("last_dir", os.path.dirname(path))
        self._set_recent(session.add_recent(self._recent(), path))

    def _fill_recent(self) -> None:
        self.recent_menu.clear()
        files = self._recent()
        for k, f in enumerate(files):
            text = f"{k + 1}  {f}".replace("&", "&&")
            self.recent_menu.addAction(self.act(text, lambda f=f: self.open_recent(f)))
        self.recent_menu.setEnabled(bool(files))

    def open_recent(self, path: str) -> None:
        if not os.path.exists(path):
            self._set_recent(session.remove_recent(self._recent(), path))
            QMessageBox.warning(self, APP, f"The file no longer exists and was removed from the list:\n{path}")
            return
        self.open_model(path)

    # ------------------------------------------------------------------ automatic save and recovery
    def start_automatic_save(self) -> None:
        """Protect unsaved changes against a crash. Not started by tests or by the smoke test."""
        try:
            self.autosave = session.AutoSave()
            self._lock = self._lock_file(self.autosave.lock_file)
            if not self._lock.tryLock(0):
                raise OSError(f"cannot create {self.autosave.lock_file}")
        except OSError as exc:
            self.autosave = None
            QMessageBox.warning(self, APP, f"Automatic save is off: {exc}")
            return
        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self.save_recovery)
        self._autosave_timer.start(AUTOSAVE_SECONDS * 1000)

    @staticmethod
    def _lock_file(path: str) -> QLockFile:
        lock = QLockFile(path)
        lock.setStaleLockTime(0)  # a lock ends with its program, however long that runs
        return lock

    def save_recovery(self) -> None:
        try:
            self.autosave.write(self.doc)
        except Exception as exc:  # a message box every two minutes would stop the work
            traceback.print_exc()
            self.statusBar().showMessage(f"Automatic save failed: {exc}. Save the model yourself.", 60000)

    def take_over_former_files(self) -> None:
        """Files kept under the former name of the software, at the first start. Call it before start_automatic_save."""
        former_name.copy_section_tables()
        former_name.copy_recovery_files(self._program_is_running)

    def _program_is_running(self, lock_path: str) -> bool:
        if self.autosave is not None and lock_path == self.autosave.lock_file:
            return True
        lock = self._lock_file(lock_path)
        free = lock.tryLock(0)
        lock.unlock()
        return not free

    def offer_recovery(self) -> None:
        """Ask about each model left by a program that did not close normally, until one is opened."""
        if self.autosave is None:
            return
        for r in session.left_behind(self.autosave.folder, self._program_is_running):
            box = QMessageBox(QMessageBox.Question, APP, f"{APP} did not close normally. Changes that were not saved "
                              f"were kept for:\n{r.title}", parent=self)
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(r.saved))
            box.setInformativeText(f"Kept at {when}." + (
                " The model file itself was saved later than that." if r.file_is_newer else "") +
                " Your model file changes only when you save.")
            yes = box.addButton("Recover", QMessageBox.AcceptRole)
            drop = box.addButton("Delete", QMessageBox.DestructiveRole)
            box.setEscapeButton(box.addButton("Ask Again Later", QMessageBox.RejectRole))
            box.setDefaultButton(yes)
            box.exec()
            if box.clickedButton() is drop:
                os.remove(r.file)
            elif box.clickedButton() is yes:
                self.set_document(r.open())
                self.autosave.changed()
                self.autosave.write(self.doc)  # kept under this program before the old file goes
                os.remove(r.file)
                return

    # ------------------------------------------------------------------ pictures
    def save_picture(self) -> None:
        name = os.path.splitext(os.path.basename(self.doc.path))[0] if self.doc.path else self.doc.model.name
        path, _ = QFileDialog.getSaveFileName(self, "Save View as Picture",
                                              os.path.join(self._last_dir(), f"{name}.png"), "PNG picture (*.png)")
        if path:
            path += "" if path.lower().endswith(".png") else ".png"
            image = self.active_view.picture()
            if not image.save(path, "PNG"):
                raise OSError(f"The picture could not be written to {path}")
            self.statusBar().showMessage(f"Saved {path} ({image.width()} x {image.height()} pixels)", 8000)

    # ------------------------------------------------------------------ print
    def project_information(self) -> None:
        d = PR.ProjectDialog(self.doc.model.project, self)
        if d.exec() == QDialog.Accepted and d.info() != self.doc.model.project:
            self.doc.set_project(d.info())
            self._update_title()

    def _page(self) -> PageSetup:
        try:
            return PageSetup.from_dict(json.loads(self.settings.value("page") or "{}"))
        except (TypeError, ValueError):
            return PageSetup()

    def page_setup(self) -> None:
        d = PR.PageSetupDialog(self._page(), self)
        if d.exec() == QDialog.Accepted:
            self.settings.setValue("page", json.dumps(d.setup().to_dict()))

    def _base_name(self) -> str:
        return os.path.splitext(os.path.basename(self.doc.path))[0] if self.doc.path else (self.doc.model.name or "model")

    def _output(self, title: str, name: str):
        """(printer, PDF file or None) as the user chooses, or None."""
        box = QMessageBox(QMessageBox.NoIcon, title, f"{title}: {self._page().paper}, "
                          f"{'landscape' if self._page().landscape else 'portrait'} (File > Page Setup).", parent=self)
        pdf = box.addButton("Save as PDF...", QMessageBox.AcceptRole)
        printer = box.addButton("Printer...", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.exec()
        if box.clickedButton() is pdf:
            path, _ = QFileDialog.getSaveFileName(self, title, os.path.join(self._last_dir(), f"{name}.pdf"), "PDF (*.pdf)")
            if path:
                path += "" if path.lower().endswith(".pdf") else ".pdf"
                return PR.make_printer(self._page(), path), path
        elif box.clickedButton() is printer:
            p = PR.ask_printer(self._page(), self)
            if p is not None:
                return p, None
        return None

    def _printed(self, pages: int, path: Optional[str]) -> None:
        self.statusBar().showMessage(f"{pages} page{'s' if pages > 1 else ''} " +
                                     (f"saved in {path}" if path else "sent to the printer"), 10000)

    def print_view(self) -> None:
        out = self._output("Print View", self._base_name() + "_view")
        if out:
            PR.print_picture(out[0], self.doc, self._page(), self.active_view.print_image())
            self._printed(1, out[1])

    def print_tables(self) -> None:
        d = TablesDialog(self.doc, self, print_them=True)
        if d.exec() != QDialog.Accepted or not d.selected_tables():
            return
        out = self._output("Print Tables", self._base_name() + "_tables")
        if not out:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            tables = [(n, build_table(self.doc, n, d.selected_cases(), d.stations.value())) for n in d.selected_tables()]
            tables = [t for t in tables if t[1][1]]             # a table without rows is not printed
            if not tables:
                raise ValueError("The chosen tables have no rows")
            pages = PR.print_tables(out[0], self.doc, self._page(), tables)
        finally:
            QApplication.restoreOverrideCursor()
        self._printed(pages, out[1])

    # ------------------------------------------------------------------ drawings
    def import_dxf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import DXF Drawing", self._last_dir(), "DXF drawing (*.dxf)")
        if not path:
            return
        self.settings.setValue("last_dir", os.path.dirname(path))
        try:
            drawing = dxf.read(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, APP, f"{exc}.")
            return
        if not drawing.lines and not drawing.faces:
            QMessageBox.warning(self, APP, "The drawing has no lines and no 3D faces to import.\n\n" +
                                "\n".join(f"{n} x {what}, layer {layer}" for (what, layer), n in drawing.skipped.items()))
            return
        d = ImportDrawingDialog(self.doc, drawing, self)
        if d.exec() != QDialog.Accepted:
            return
        reports = []
        if self._change("Import DXF", lambda: reports.append(d.add())):
            for v in self.views:
                v.zoom_all()
            QMessageBox.information(self, APP, reports[0].text() + ".")

    def _report(self, title: str, rep: "s2k.Report") -> None:
        box = QMessageBox(QMessageBox.Warning if rep.differs else QMessageBox.Information, title, rep.text(), parent=self)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        everything = "\n\n".join(f"{k}:\n" + ", ".join(v) for k, v in rep.differs.items() if len(v) > 5)
        if everything:
            box.setDetailedText(everything)
        box.exec()

    def import_s2k(self) -> None:
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Import SAP2000 Text File", self._last_dir(), "SAP2000 text (*.s2k *.$2k)")
        if not path:
            return
        self.settings.setValue("last_dir", os.path.dirname(path))
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            model, rep = s2k.read(path)
            doc = Document(model, grid_from_model(model))
            if rep.divide:          # SAP2000 divides them inside the analysis (Auto Mesh at joints)
                doc.auto_split(rep.divide)
            if rep.cross:           # and where they cross (Auto Mesh at intersections with other frames)
                ED.divide_at_crossings(doc, rep.cross)
            doc.dirty = True
            message = None
        except (OSError, ValueError, KeyError) as exc:
            message = str(exc.args[0]) if isinstance(exc, KeyError) else str(exc)
        finally:
            QApplication.restoreOverrideCursor()
        if message:
            QMessageBox.warning(self, APP, f"The file cannot be imported.\n\n{message}.")
            return
        self.set_document(doc)
        self._report("Import SAP2000 Text File", rep)

    def export_s2k(self) -> None:
        m = self.doc.model
        if GU.units_of(m) is None:
            QMessageBox.warning(self, APP, "Choose the units of the model first (list in the status bar).")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export SAP2000 Text File", os.path.join(self._last_dir(), self._base_name() + ".s2k"),
                                              "SAP2000 text (*.s2k)")
        if not path:
            return
        path += "" if path.lower().endswith(".s2k") else ".s2k"
        try:
            rep = s2k.write(path, m, GU.text(m.units, m.temperature_unit), self.prefs.text_width)
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.")
            return
        self.statusBar().showMessage(f"Exported {path}", 10000)
        self._report("Export SAP2000 Text File", rep)

    def export_dxf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export DXF Drawing", os.path.join(self._last_dir(), self._base_name() + ".dxf"),
                                              "DXF drawing (*.dxf)")
        if not path:
            return
        path += "" if path.lower().endswith(".dxf") else ".dxf"
        try:
            layers = dxf.write(path, self.doc.model)
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.")
            return
        self.statusBar().showMessage(f"Exported {path}, {len(layers)} layers, in {DD.unit_labels(self.doc.model)['length']}", 10000)

    def copy_picture(self) -> None:
        image = self.active_view.picture()
        QApplication.clipboard().setImage(image)
        self.statusBar().showMessage(f"Copied the view ({image.width()} x {image.height()} pixels)", 8000)

    def showEvent(self, ev):
        if self.window_frame is not None:
            self.window_frame.attach()
        super().showEvent(ev)

    def closeEvent(self, ev):
        if self.confirm_discard():
            if self.autosave is not None:
                self._autosave_timer.stop()
                self.autosave.clear()
                self._lock.unlock()
            self.assistant.stop()
            for v in self.views:
                v.close()
            ev.accept()
        else:
            ev.ignore()

    # ------------------------------------------------------------------ selection
    def toggle_selection(self, o):
        if o in self.doc.selection:
            self.doc.selection.discard(o)
        else:
            self.doc.selection.add(o)
        self.doc.notify("selection")

    def add_to_selection(self, objs: Iterable):
        self.doc.selection |= set(objs)
        self.doc.notify("selection")

    def clear_selection(self):
        self.doc.selection.clear()
        self.doc.notify("selection")

    def select_all(self):
        v = self.active_view
        self.add_to_selection([("node", n) for n, _ in v._pick_nodes] +
                              [("frame", n) for n, _ in v._pick_frames] +
                              [("shell", n) for n, _ in v._pick_shells] +
                              [("link", n) for n, _ in v._pick_links])

    def invert_selection(self):
        m = self.doc.model
        self.doc.selection = SE.all_objects(m) - self.doc.selection - self.active_view.hidden - self.active_view.outside_limits()
        self.doc.notify("selection")

    def select_groups(self):
        if not self.doc.model.groups:
            return QMessageBox.information(self, APP, "No groups defined (Define > Groups).")
        d = D.GroupSelectDialog(self.doc, self)
        if d.exec() == QDialog.Accepted:
            objs = set()
            for g in d.groups():
                objs |= self.doc.group_objects(g)
            self.add_to_selection(objs)

    def assign_to_group(self):
        sel = self.doc.selection
        if not sel:
            return QMessageBox.information(self, APP, "Select objects first.")
        if not self.doc.model.groups:
            return QMessageBox.information(self, APP, "Define a group first (Define > Groups).")
        d = D.GroupAssignDialog(self.doc, self)
        if d.exec() == QDialog.Accepted:
            g = d.group.currentText()
            with self.doc.edit("Assign to group"):
                for kind in ("node", "frame", "shell", "link"):
                    names = natsorted(n for k, n in sel if k == kind)
                    if names:
                        self.doc.model.assign_to_group(g, kind + "s", names,
                                                       remove=d.remove.isChecked())

    def select_by(self):
        d = D.SelectByDialog(self.doc, self)
        if d.exec() == QDialog.Accepted:
            self.add_to_selection(d.objects(self.doc) - self.active_view.hidden)

    def deselect_by(self):
        d = D.SelectByDialog(self.doc, self, deselect=True)
        if d.exec() == QDialog.Accepted:
            self.doc.selection -= d.objects(self.doc)
            self.doc.notify("selection")

    def previous_selection(self):
        if not self.doc.previous_selection():
            self.statusBar().showMessage("There is no previous selection", 4000)

    def escape(self):
        v = self.active_view
        if v._draw_pts or v._drag is not None:
            v.cancel_draw()
        elif self.mode != "select":
            self.set_mode("select")
        else:
            self.clear_selection()

    def _need(self, kind: str, label: str) -> List[str]:
        names = self.doc.selected(kind)
        if not names:
            QMessageBox.information(self, APP, f"Select {label} first (click or drag a box "
                                               "in the view window).")
        return names

    # ------------------------------------------------------------------ drawing
    def set_mode(self, mode: str):
        if mode not in VIEW_MODES:
            try:
                self.doc.check_unlocked()
            except EditCancelled:
                mode = "select"
        self.mode = mode
        for v in self.views:
            v.set_mode(mode)
        if mode == "rotate" and self.active_view.view != "3D":
            self.active_view.set_view("3D")
        {"select": self.a_select, "frame": self.a_dframe, "quick_frame": self.a_qframe,
         "shell": self.a_dshell, "quick_shell": self.a_qshell, "rect_shell": self.a_rshell,
         "poly_shell": self.a_pshell, "node": self.a_dnode, "link1": self.a_dlink1, "link2": self.a_dlink2,
         "zoom": self.a_select, "rotate": self.a_rotate, "quick_beam": self.a_qbeam, "quick_brace": self.a_qbrace,
         "reshape": self.a_reshape, "measure": self.a_measure}[mode].setChecked(True)
        self.quick_box.set_mode(mode)
        self.draw_dock.setVisible(mode not in (*VIEW_MODES, "reshape"))
        msg = {"select": "", "zoom": "Drag a box around the part to enlarge",
               "measure": "Measure: click points in turn. Right click starts again, Esc ends",
               "reshape": "Reshape: drag a node to its new place. Esc ends",
               "quick_beam": "Quick draw secondary beams: click a grid cell in plan, or drag a box around several",
               "quick_brace": "Quick draw braces: click a grid cell in elevation, or drag a box around several",
               "rotate": "Rotate: drag with the left button. Esc ends",
               "node": "Draw node: click a point. Nodes that no element uses are deleted when the analysis runs",
               "link1": "Draw one-joint link: click a node", "link2": "Draw two-joint link: click two nodes", "frame": "Draw frame: click a node or grid intersection",
               "quick_frame": "Quick draw frame: click a grid segment, or drag a box around several",
               "shell": "Draw shell: click the 4 corners in order around it",
               "rect_shell": "Draw rectangular shell: click two opposite corners",
               "poly_shell": "Draw polygon: click its corners in order, then right click or the first corner",
               "quick_shell": "Quick draw shell: click a grid cell in plan / elevation, or drag a box around several"}[mode]
        self.statusBar().showMessage(msg)

    def draw_frame(self, a, b):
        sec = self.cb_frame_sec.currentText()
        if not sec:
            return QMessageBox.information(self, APP, "No frame sections defined yet")
        with self.doc.edit("Draw frame"):
            name = self.doc.add_frame(a, b, sec)
        if name:
            self.statusBar().showMessage(f"Drew frame {name}", 3000)

    def draw_frames(self, segments):
        sec = self.cb_frame_sec.currentText()
        if not sec:
            return QMessageBox.information(self, APP, "No frame sections defined yet")
        with self.doc.edit("Draw frames"):
            n = sum(self.doc.add_frame(a, b, sec) is not None for a, b in segments)
        self.statusBar().showMessage(f"Drew {n} frames", 5000)

    def draw_shells(self, cells):
        n1, n2 = self.sp_n1.value(), self.sp_n2.value()
        self._draw_shells(lambda sec: [x for c in cells for x in self.doc.add_shell(list(c), sec, n1, n2)])

    def draw_node(self, p):
        at = np.add(p, [w.value() for w in self.ed_offset])
        with self.doc.edit("Draw node"):
            name = self.doc.add_node(at)
        self.statusBar().showMessage(f"Node {name} at X={at[0]:g}  Y={at[1]:g}  Z={at[2]:g}. "
                                     "Nodes that no element uses are deleted when the analysis runs", 8000)

    def draw_link(self, a, b):
        prop = self.cb_link.currentText()
        if not prop:
            return QMessageBox.information(self, APP, "Define a link property first "
                                                      "(Define > Link/Support Properties).")
        if b is not None and np.allclose(a, b):
            return self.statusBar().showMessage("Click two different points", 5000)

        def change():
            i = self.doc.add_node(a)
            if b is None:
                return f"Drew link {self.doc.set_one_joint_links([i], prop)[0]} between node {i} and the ground"
            j = self.doc.add_node(b)
            return f"Drew link {self.doc.add_link_between(i, j, prop)} between nodes {i} and {j}"
        self._change("Draw link", change)

    def draw_shell(self, pts):
        self._draw_shells(lambda sec: self.doc.add_shell(pts, sec, self.sp_n1.value(), self.sp_n2.value()))

    def draw_rectangle(self, a, b, axis):
        pts = rectangle(a, b, axis)
        if pts is None:
            self.statusBar().showMessage("The two corners must lie in one horizontal or vertical plane, and not on one "
                                         "line", 8000)
        elif self.ed_size.value() > 0:
            self._draw_shells(lambda sec: self.doc.add_shell(pts, sec, *divisions(pts, self.ed_size.value())))
        else:
            self.draw_shell(pts)

    def draw_polygon(self, pts):
        self._draw_shells(lambda sec: self.doc.add_polygon(pts, sec, self.ed_size.value()))

    def _draw_shells(self, draw):
        sec = self.cb_shell_sec.currentText()
        if not sec:
            return QMessageBox.information(self, APP, "No shell sections defined yet")
        try:
            with self.doc.edit("Draw shell"):
                names = draw(sec)
        except ValueError as exc:
            return QMessageBox.warning(self, APP, str(exc))
        loose = self.doc.model.nodes_on_shell_edges()
        self.statusBar().showMessage(f"Drew {len(names)} shell elements" +
                                     (f". {self._edge_text(loose)}" if loose else ""), 3000)

    # ------------------------------------------------------------------ edit
    def delete_selected(self):
        if not self.doc.selection:
            return
        with self.doc.edit("Delete"):
            self.doc.delete(set(self.doc.selection))

    def _need_any(self) -> bool:
        if not self.doc.selection:
            QMessageBox.information(self, APP, "Select objects first (click or drag a box in the view window).")
        return bool(self.doc.selection)

    def _transform(self, label: str, change, tell: bool = True) -> None:
        """Run a move or copy as one undo step. The new objects become the selection. tell: a message box, not only the status bar,
        when the local axes of frames had to be turned."""
        try:
            with self.doc.edit(label):
                rep = change()
                if isinstance(rep, TR.CopyReport):
                    self.doc.selection = set(rep.objects)
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.\n\nThe model was not changed.")
            return
        self.statusBar().showMessage(rep.text(), 15000)
        if tell and isinstance(rep, TR.MoveReport) and rep.turned:
            QMessageBox.information(self, APP, rep.text())

    def copy_selected(self):
        if self._need_any():
            try:
                n = self.clipboard.copy(self.doc, self.doc.selection)
            except ValueError as exc:
                QMessageBox.information(self, APP, f"{exc}.")
                return
            self.statusBar().showMessage(f"Copied {n} objects", 5000)

    def cut(self):
        if self._need_any():
            try:
                n = self.clipboard.copy(self.doc, self.doc.selection)
            except ValueError as exc:
                QMessageBox.information(self, APP, f"{exc}.")
                return
            with self.doc.edit("Cut"):
                self.doc.delete(set(self.clipboard.objects))
            self.statusBar().showMessage(f"Cut {n} objects", 5000)

    def paste(self):
        if self.clipboard.source is None:
            QMessageBox.information(self, APP, "Nothing has been copied yet.")
            return
        d = D.OffsetDialog("Paste", DD.unit_labels(self.doc.model)["length"],
                           "Distance from the original position. Where a copy meets a node that is already there, "
                           "that node keeps its own supports, springs and loads.", self)
        if d.exec() == QDialog.Accepted:
            self._transform("Paste", lambda: self.clipboard.paste(self.doc, *d.values()))

    def move_selected(self):
        if not self._need_any():
            return
        d = D.OffsetDialog("Move", DD.unit_labels(self.doc.model)["length"],
                           "Members stay attached: those connected to the moved nodes but not selected change length. "
                           "A node placed on another node joins it.", self)
        if d.exec() == QDialog.Accepted and any(d.values()):
            m = self.doc.model
            to = {n: tuple(np.add(m.nodes[n].xyz, d.values())) for n in TR.nodes_of(self.doc, self.doc.selection)}
            self._transform("Move", lambda: TR.move_nodes(self.doc, to))

    def nudge(self, right: int, up: int) -> None:
        """Move the selection by the nudge value of the preferences, as seen in a plan or an elevation."""
        axes = {"XY": (0, 1), "XZ": (0, 2), "YZ": (1, 2)}.get(self.active_view.view)
        if axes is None:
            self.statusBar().showMessage("Nudge works in a plan or an elevation", 8000)
        elif self._need_any():
            step = np.zeros(3)
            step[axes[0]], step[axes[1]] = right, up
            step *= self.prefs.nudge * length_factor(DD.unit_labels(self.doc.model)["length"])
            m = self.doc.model
            to = {n: tuple(np.add(m.nodes[n].xyz, step).tolist()) for n in TR.nodes_of(self.doc, self.doc.selection)}
            self._transform("Nudge", lambda: TR.move_nodes(self.doc, to), tell=False)

    def replicate(self):
        if not self._need_any():
            return
        d = D.ReplicateDialog(DD.unit_labels(self.doc.model)["length"], self)
        if d.exec() == QDialog.Accepted:
            objs = set(self.doc.selection)
            self._transform("Replicate", lambda: TR.replicate(self.doc, objs, d.motions()))

    def edit_coordinates(self):
        names = self._need("node", "nodes")
        if not names:
            return
        m = self.doc.model
        d = D.NodeCoordinatesDialog(DD.unit_labels(m)["length"], [m.nodes[n] for n in names], self)
        if d.exec() == QDialog.Accepted:
            to = {n: x for n, x in d.values().items() if x != m.nodes[n].xyz}
            if to:
                self._transform("Node coordinates", lambda: TR.move_nodes(self.doc, to))

    def divide_frames(self):
        names = self._need("frame", "frames")
        if not names:
            return
        n, ok = QInputDialog.getInt(self, "Divide Frames", "Divide each frame into how many equal segments:",
                                    2, 2, 100)
        if ok:
            with self.doc.edit("Divide frames"):
                new = []
                for f in names:
                    new += self.doc.divide_frame(f, n)
                self.doc.selection |= {("frame", x) for x in new}

    def divide_at_crossings(self):
        names = self._need("frame", "the frames that cross")
        if names:
            def change():
                divided, new = ED.divide_at_crossings(self.doc, names)
                return f"{divided} frames divided, {new} new nodes"
            self._change("Divide frames at crossings", change)

    def join_frames(self):
        names = self._need("frame", "frames that continue each other")
        if not names:
            return
        out = []
        if self._change("Join frames", lambda: out.extend(ED.join_frames(self.doc, names))):
            new, reasons = out
            self.statusBar().showMessage(f"{len(new)} frames made by joining", 8000)
            if reasons:
                shown = "\n".join(reasons[:10]) + (f"\nand {len(reasons) - 10} more" if len(reasons) > 10 else "")
                QMessageBox.information(self, APP, f"{len(new)} frames made by joining. Not joined:\n\n{shown}")
            elif not new:
                QMessageBox.information(self, APP, "No two of the selected frames continue each other.")

    def merge_nodes(self):
        names = TR.nodes_of(self.doc, self.doc.selection)
        if len(names) < 2:
            return QMessageBox.information(self, APP, "Select the nodes to merge, or the members with these nodes.")
        d = MU.MergeDialog(DD.unit_labels(self.doc.model)["length"], len(names),
                           float(f"{1e-3 * self.doc.size():.1g}"), self)
        if d.exec() == QDialog.Accepted:
            self._change("Merge nodes", lambda: f"{ED.merge_nodes(self.doc, names, d.distance.value())} nodes merged")

    def align_nodes(self):
        names = self._need("node", "nodes")
        if not names:
            return
        X = np.mean([self.doc.model.nodes[n].xyz for n in names], axis=0)
        d = MU.AlignDialog(DD.unit_labels(self.doc.model)["length"], [float(f"{x:.6g}") for x in X], len(names), self)
        if d.exec() == QDialog.Accepted:
            self._transform("Align nodes", lambda: ED.align_nodes(self.doc, names, *d.value()))

    def mesh_shells(self):
        names = self._need("shell", "shells")
        if not names:
            return
        d = MU.MeshDialog(DD.unit_labels(self.doc.model)["length"], len(names), self)
        if d.exec() != QDialog.Accepted:
            return
        self._change("Mesh shells", lambda: [
            self.doc.mesh_shell_to_size(s, d.size.value()) if d.by_size() else
            self.doc.mesh_shell(s, d.n1.value(), d.n2.value()) for s in names])
        loose = self.doc.model.nodes_on_shell_edges()
        if loose:
            QMessageBox.warning(self, APP, self._edge_text(loose))

    @staticmethod
    def _edge_text(loose) -> str:
        shown = ", ".join(f"node {n} on shell {s}" for n, s in loose[:5])
        more = f" and {len(loose) - 5} more" if len(loose) > 5 else ""
        return (f"Nodes on the edge of a shell are not connected to it: {shown}{more}. Divide shells that share an edge "
                "equally along it.")

    def _ask_loose_edges(self) -> bool:
        """Before the analysis: shells with different divisions along a common edge. False: cancelled."""
        loose = self.doc.model.nodes_on_shell_edges()
        return not loose or QMessageBox.question(self, APP, self._edge_text(loose) + "\n\nAnalyse anyway?") \
            == QMessageBox.Yes

    def _change(self, label: str, change) -> bool:
        """One undo step. A text returned by the change is shown in the status bar."""
        try:
            with self.doc.edit(label):
                out = change()
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.\n\nThe model was not changed.")
            return False
        if isinstance(out, str):
            self.statusBar().showMessage(out + ".", 15000)
        return True

    def extrude(self):
        nodes, frames = self.doc.selected("node"), self.doc.selected("frame")
        if not nodes and not frames:
            QMessageBox.information(self, APP, "Select nodes to extrude into frames, or frames to extrude into shells.")
            return
        m = self.doc.model
        d = MU.ExtrudeDialog(DD.unit_labels(m)["length"], len(nodes), len(frames), m.frame_sections(), m.shell_sections, self)
        if d.exec() == QDialog.Accepted:
            objs = set(self.doc.selection)
            self._transform("Extrude", lambda: TR.extrude(self.doc, objs, **d.values()))

    # ------------------------------------------------------------------ define
    def define_grid(self):
        d = D.GridDialog(DD.unit_labels(self.doc.model)["length"], self.doc.grid, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Grid"):
                self.doc.grid = d.grid()
            for v in self.views:
                v.level = min(v.level, v._n_levels() - 1)
                v.rebuild()

    # ------------------------------------------------------------------ assign
    def assign_restraint(self):
        names = self._need("node", "nodes")
        if not names:
            return
        d = D.RestraintDialog(self.doc.model.nodes[names[0]].restraint, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Assign restraints"):
                for n in names:
                    self.doc.model.nodes[n].restraint = d.value()

    def assign_constraints(self):
        m, names = self.doc.model, self.doc.selected("node")
        if not m.nodes:
            return
        d = MU.AssignConstraintsDialog(self, len(names))
        if d.exec() != QDialog.Accepted:
            return
        names = self.doc.selected("node")       # Define Constraints may have changed the model
        how, name, new = d.value()
        if how == d.ELEVATION:
            self._change("Rigid floors", lambda: self.doc.assign_diaphragms_by_elevation(names or None))
        elif how == d.ONE:
            def assign():
                if new:
                    self.doc.define_constraint(None, name, "diaphragm")
                self.doc.assign_constraint(names, name)
                if len(names) and name in self.doc.model.constraints:
                    return "; ".join(text for text, _ in constraint_warnings(self.doc.model) if f"'{name}'" in text) or None
            self._change("Joint constraint", assign)
        else:
            def leave():
                self.doc.leave_floors(names)
                self.doc.leave_constraints(names)
            self._change("Joint constraints", leave)

    def assign_end_offsets(self):
        names = self._need("frame", "frames")
        if not names:
            return
        f = self.doc.model.frames[names[0]]
        d = MU.EndOffsetsDialog(DD.unit_labels(self.doc.model)["length"], f.offset_i, f.offset_j, f.rigid_zone, self)
        if d.exec() == QDialog.Accepted:
            self._change("End length offsets", lambda: self.doc.set_end_offsets(names, *d.value()))

    def assign_shell_modifiers(self):
        names = self._need("shell", "shells")
        if not names:
            return
        d = EU.with_sets(MU.ShellModifiersDialog(self.doc.model.shells[names[0]].modifiers, self), self.doc.model, "shell_modifiers")
        if d.exec() == QDialog.Accepted:
            self._change("Shell property modifiers",
                         lambda: [self.doc.model.set_shell_modifiers(n, d.value()) for n in names])

    def assign_slab_load(self):
        names = self._need("frame", "the beams around the slab panels")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        m = self.doc.model
        try:
            found, bad = panels(m, names)
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.")
            return
        if not found:
            QMessageBox.information(self, APP, "; ".join(bad) or "The selected beams do not enclose a panel.")
            return
        d = MU.SlabLoadDialog(DD.load_units(m), cases, self._last_case, found, bad, self)
        if d.exec() != QDialog.Accepted:
            return
        case = self._last_case = d.case.currentText()

        def change():
            if d.clear.isChecked():
                lc = self.doc.model.load_cases[case]
                lc.distributed = [l for l in lc.distributed if l.frame not in names]
            r = add_slab_loads(self.doc.model, case, d.chosen(), d.value.value(), d.method.currentData(),
                               d.span.currentData())
            u = DD.load_units(m)
            return (f"{r.panels} panels, {r.area:.6g} {u['length']}², total load {r.total:.6g} {u['force']} on the beams "
                    f"in case {case}")
        if self._change("Slab load to beams", change):
            self._show_loads(case)

    def assign_spring(self):
        names = self._need("node", "nodes")
        if not names:
            return
        d = D.SpringDialog(DD.load_units(self.doc.model), self.doc.model.nodes[names[0]].spring, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Assign springs"):
                for n in names:
                    self.doc.model.nodes[n].spring = d.value()

    def assign_mass(self):
        names = self._need("node", "nodes")
        if not names:
            return
        d = DY.NodeMassDialog(self.doc, names, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Assign joint masses"):
                for n in names:
                    self.doc.model.set_node_mass(n, d.mass.value())

    def assign_one_joint_links(self):
        names = self._need("node", "nodes")
        if not names:
            return
        if not self.doc.model.link_properties:
            return QMessageBox.information(self, APP, "Define a link property first "
                                                      "(Define > Link/Support Properties).")
        d = D.LinkAssignDialog(self.doc, "Assign One-Joint Links", True, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Assign one-joint links"):
                self.doc.set_one_joint_links(names, d.prop.currentData(), d.angle.value())

    def assign_two_joint_link(self):
        names = self.doc.selected("node")
        if len(names) != 2:
            return QMessageBox.information(self, APP, "Select exactly two nodes.")
        if not self.doc.model.link_properties:
            return QMessageBox.information(self, APP, "Define a link property first "
                                                      "(Define > Link/Support Properties).")
        d = D.LinkAssignDialog(self.doc, "Add Two-Joint Link", False, self)
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Add link"):
                self.doc.add_link_between(names[0], names[1], d.prop.currentData(), d.angle.value())

    def _assign_distributed_springs(self, kind: str) -> None:
        names = self._need(kind, f"{kind}s")
        if not names:
            return
        d = D.DistributedSpringDialog(DD.load_units(self.doc.model), kind,
                                      self.doc.springs_of(kind, names[0]), len(names), self)
        if d.exec() == QDialog.Accepted:
            label = "Assign line springs" if kind == "frame" else "Assign area springs"
            try:
                with self.doc.edit(label):
                    if kind == "frame":
                        self.doc.set_line_springs(names, d.value())
                    else:
                        self.doc.set_area_springs(names, d.value())
            except (ValueError, KeyError) as exc:
                QMessageBox.warning(self, APP, str(exc))

    def assign_line_springs(self):
        self._assign_distributed_springs("frame")

    def assign_area_springs(self):
        self._assign_distributed_springs("shell")

    def assign_frame_section(self):
        names = self._need("frame", "frames")
        if not names:
            return
        d = D.PickNameDialog("Assign Frame Section", f"{len(names)} frames selected",
                             self.doc.model.frame_sections(), self.doc.model.frames[names[0]].section, self)
        if d.exec() == QDialog.Accepted and d.value():
            with self.doc.edit("Assign section"):
                for n in names:
                    self.doc.model.frames[n].section = d.value()

    def assign_releases(self):
        names = self._need("frame", "frames")
        if not names:
            return
        f0 = self.doc.model.frames[names[0]]
        d = EU.with_sets(D.ReleasesDialog(f0.release_i, f0.release_j, self), self.doc.model, "frame_releases")
        if d.exec() == QDialog.Accepted:
            ri, rj = d.value()
            with self.doc.edit("End releases"):
                for n in names:
                    f = self.doc.model.frames[n]
                    f.release_i, f.release_j = ri, rj

    def assign_tc_limits(self):
        names = self._need("frame", "frames")
        if not names:
            return
        f0 = self.doc.model.frames[names[0]]
        d = D.TCLimitsDialog(f0.limit_compression, f0.limit_tension, self)
        if d.exec() == QDialog.Accepted:
            comp, tens = d.value()
            with self.doc.edit("Tension/compression limits"):
                for n in names:
                    self.doc.model.set_frame_tc_limits(n, comp, tens)

    def assign_modifiers(self):
        names = self._need("frame", "frames")
        if not names:
            return
        d = EU.with_sets(D.ModifiersDialog(self.doc.model.frames[names[0]].modifiers, self), self.doc.model, "frame_modifiers")
        if d.exec() == QDialog.Accepted:
            with self.doc.edit("Property modifiers"):
                self.doc.set_modifiers(names, d.value())

    def assign_wall_connection(self):
        names = self._need("frame", "frames")
        if not names:
            return
        f0 = self.doc.model.frames[names[0]]
        d = D.WallConnectionDialog(f0.wall_i, f0.wall_j, self)
        if d.exec() == QDialog.Accepted:
            i, j = d.value()
            with self.doc.edit("Connect to wall"):
                for n in names:
                    self.doc.model.set_wall_connection(n, i, j)

    def assign_design_data(self):
        names = self._need("frame", "frames")
        if not names:
            return
        d = D.FrameDesignDialog(self.doc, names, self)
        if d.exec() != QDialog.Accepted:
            return
        try:
            with self.doc.edit("Frame design data"):
                if d.remove.isChecked():
                    DD.remove_design(self.doc.model, names)
                else:
                    DD.assign_design(self.doc.model, names, d.values())
        except ValueError as exc:
            QMessageBox.warning(self, APP, str(exc))

    def assign_angle(self):
        names = self._need("frame", "frames")
        if not names:
            return
        a, ok = QInputDialog.getDouble(self, "Local Axis Angle",
                                       "Rotation about axis 1 (degrees):",
                                       self.doc.model.frames[names[0]].angle, -360, 360, 2)
        if ok:
            with self.doc.edit("Local axis angle"):
                for n in names:
                    self.doc.model.frames[n].angle = a

    def assign_shell_angle(self):
        names = self._need("shell", "shells")
        if not names:
            return
        a, ok = QInputDialog.getDouble(self, "Shell Local Axis Angle",
                                       "Rotation of axes 1 and 2 about axis 3 (degrees):",
                                       self.doc.model.shells[names[0]].angle, -360, 360, 2)
        if ok:
            with self.doc.edit("Shell local axis angle"):
                for n in names:
                    self.doc.model.set_shell_angle(n, a)

    def assign_shell_section(self):
        names = self._need("shell", "shells")
        if not names:
            return
        d = D.PickNameDialog("Assign Shell Section", f"{len(names)} shells selected",
                             self.doc.model.shell_sections, self.doc.model.shells[names[0]].section,
                             self)
        if d.exec() == QDialog.Accepted and d.value():
            with self.doc.edit("Assign shell section"):
                for n in names:
                    self.doc.model.shells[n].section = d.value()

    def _cases_or_warn(self):
        cases = list(self.doc.model.load_cases)
        if not cases:
            QMessageBox.information(self, APP, "Define a load case first")
        return cases

    def assign_nodal_load(self):
        names = self._need("node", "nodes")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        d = D.NodalLoadDialog(DD.load_units(self.doc.model), cases, self._last_case, self)
        if d.exec() != QDialog.Accepted:
            return
        from ..model import NodalLoad
        case, opt, vals = d.case.currentText(), d.opt.value(), d.values()
        self._last_case = case
        with self.doc.edit("Assign joint loads"):
            lc = self.doc.model.load_cases[case]
            if opt in ("replace", "delete"):
                lc.nodal = [l for l in lc.nodal if l.node not in names]
            if opt != "delete":
                for n in names:
                    lc.nodal.append(NodalLoad(n, vals))
        self._show_loads(case)

    def assign_settlement(self):
        names = self._need("node", "nodes")
        if not names:
            return
        cases = self._cases_or_warn()
        if not cases:
            return
        d = D.SettlementDialog(DD.load_units(self.doc.model), cases, self._last_case, self)
        if d.exec() != QDialog.Accepted:
            return
        case = d.case.currentText()
        self._last_case = case
        with self.doc.edit("Assign support settlement"):
            self.doc.set_settlements(case, names, d.values(), d.opt.value())
        self._show_loads(case)

    def assign_dist_load(self):
        self._frame_load(False)

    def assign_point_load(self):
        self._frame_load(True)

    def _frame_load(self, point: bool):
        names = self._need("frame", "frames")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        d = D.FrameLoadDialog(DD.load_units(self.doc.model), cases, self._last_case, point, self)
        if d.exec() != QDialog.Accepted:
            return
        from ..model import FrameDistributedLoad, FramePointLoad
        case, opt = d.case.currentText(), d.opt.value()
        self._last_case = case
        with self.doc.edit("Assign frame loads"):
            lc = self.doc.model.load_cases[case]
            attr = "point" if point else "distributed"
            if opt in ("replace", "delete"):
                setattr(lc, attr, [l for l in getattr(lc, attr) if l.frame not in names])
            if opt != "delete":
                for n in names:
                    if point:
                        lc.point.append(FramePointLoad(n, d.dir.currentText(), d.value.value(),
                                                       d.pos.value(), d.rel.isChecked(),
                                                       d.kind.currentIndex() == 1))
                    else:
                        if d.end.value() <= d.start.value():
                            raise ValueError("The end point must be greater than the start point")
                        lc.distributed.append(FrameDistributedLoad(
                            n, d.dir.currentText(), d.value.value(), d.start.value(),
                            d.end.value(), d.rel.isChecked(), d.end_value()))
        self._show_loads(case)

    def assign_shell_load(self):
        names = self._need("shell", "shells")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        d = D.ShellLoadDialog(DD.load_units(self.doc.model), cases, self._last_case, self)
        if d.exec() != QDialog.Accepted:
            return
        from ..model import ShellUniformLoad
        case, opt = d.case.currentText(), d.opt.value()
        self._last_case = case
        with self.doc.edit("Assign shell loads"):
            lc = self.doc.model.load_cases[case]
            if opt in ("replace", "delete"):
                lc.shell = [l for l in lc.shell if l.shell not in names]
            if opt != "delete":
                for n in names:
                    lc.shell.append(ShellUniformLoad(n, d.dir.currentText(), d.value.value()))
        self._show_loads(case)

    _last_case = None
    _last_pattern = None

    def assign_pattern_values(self):
        names = self._need("node", "nodes")
        if not names:
            return
        if not self.doc.model.joint_patterns:
            return QMessageBox.information(self, APP, "Define a joint pattern first (Define > Joint Patterns).")
        d = PU.PatternValuesDialog(self.doc, names, self._last_pattern, self)
        if d.exec() != QDialog.Accepted:
            return
        p, opt = d.pattern.currentText(), d.opt.value()
        self._last_pattern = p
        crossed = []
        try:
            with self.doc.edit("Assign joint pattern values"):
                if opt == "delete":
                    self.doc.model.clear_pattern_values(p, names)
                else:
                    crossed = self.doc.set_pattern(p, names, *d.values(), d.restriction.currentData(), opt == "add")
        except (ValueError, KeyError) as exc:
            return QMessageBox.warning(self, APP, str(exc.args[0]))
        if crossed:
            self.doc.selection = {("shell", s) for s in crossed}
            self.doc.notify("selection")
            QMessageBox.warning(self, APP, f"The zero level of the pattern crosses {len(crossed)} shells, for example '{crossed[0]}'. "
                                "The pressure varies linearly between their corners, so it is not exact there. Mesh the "
                                "shells with a line at that level. These shells are now selected.")

    def assign_shell_pressure(self):
        names = self._need("shell", "shells")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        d = PU.ShellPressureDialog(self.doc, DD.load_units(self.doc.model), cases, self._last_case, self._last_pattern, self)
        if d.exec() != QDialog.Accepted:
            return
        case, opt = d.case.currentText(), d.opt.value()
        self._last_case = case
        with self.doc.edit("Assign shell pressure") as m:
            if opt in ("replace", "delete"):
                lc = m.load_cases[case]
                lc.shell_pressure = [l for l in lc.shell_pressure if l.shell not in names]
            if opt != "delete":
                for n in names:
                    m.add_shell_pressure(case, n, d.face.currentData(), d.value.value(), d.pattern.currentData())
        self._show_loads(case)

    def assign_temperature(self, shell: bool):
        names = self._need("shell", "shells") if shell else self._need("frame", "frames")
        cases = self._cases_or_warn()
        if not names or not cases:
            return
        d = D.TemperatureLoadDialog(DD.load_units(self.doc.model), cases, self._last_case, shell,
                                    PU.pattern_combo(self.doc, None), self)
        if d.exec() != QDialog.Accepted:
            return
        case, opt = d.case.currentText(), d.opt.value()
        self._last_case = case
        with self.doc.edit("Assign temperature loads"):
            m = self.doc.model
            lc = m.load_cases[case]
            kind, attr = ("shell", "shell_temperature") if shell else ("frame", "frame_temperature")
            if opt in ("replace", "delete"):
                setattr(lc, attr, [l for l in getattr(lc, attr) if getattr(l, kind) not in names])
            if opt != "delete" and any(d.values()):
                add = m.add_shell_temperature if shell else m.add_frame_temperature
                for n in names:
                    add(case, n, *d.values(), pattern=d.pattern.currentData())
        self._show_loads(case)

    def _show_loads(self, case):
        v = self.active_view
        v.display = "loads"
        v.loads = LoadDisplay()             # all loads, so the new one is among them
        v.disp_case = case
        v.rebuild()

    # ------------------------------------------------------------------ analysis
    def check_model(self) -> bool:
        """Fill the message list. True if the analysis can run."""
        found = self.doc.messages = CH.find_problems(self.doc)
        self.show_messages()
        if not found:
            QMessageBox.information(self, APP, "No obvious errors in the model. Ready to run the analysis.")
        else:
            self.statusBar().showMessage(f"{len(found)} messages about the model. Click one to select its elements", 15000)
        return not CH.blocking(found)

    def show_messages(self) -> None:
        self.messages_dock.show_messages(self.doc.messages)
        if not self.messages_dock.isVisible():
            self.messages_dock.show()
            self.resizeDocks([self.messages_dock], [130], Qt.Vertical)
        self.messages_dock.raise_()

    def pick_message(self, objects) -> None:
        """Select the elements of a message and bring them into view."""
        objects = {o for o in objects if self.doc.exists(o)}
        if not objects:
            return
        self.doc.selection = objects
        self.doc.notify("selection")
        self.active_view.look_at(self.doc.points_of(objects))

    def analysis_options(self) -> None:
        d = RunUI.AnalysisOptionsDialog(self.doc, self)
        if d.exec() == QDialog.Accepted and d.active_dofs() != self.doc.model.active_dofs:
            self._change("Structure type", lambda: setattr(self.doc.model, "active_dofs", d.active_dofs()))

    # ------------------------------------------------------------------ preferences
    def preferences(self) -> None:
        d = PreferencesDialog(self.prefs, self)
        if d.exec() == QDialog.Accepted:
            self.set_preferences(d.preferences())

    def display_colors(self) -> None:
        d = DisplayColorsDialog(self.prefs, self.active_view.opts.color_by == "objects", self)
        by_objects = d.by_objects.isChecked()
        if d.exec() == QDialog.Accepted:
            if d.by_objects.isChecked() != by_objects:
                for v in self.views:
                    v.opts.color_by = "sections" if by_objects else "objects"
            self.set_preferences(d.preferences())

    def output_colors(self) -> None:
        d = OutputColorsDialog(self.prefs, self)
        if d.exec() == QDialog.Accepted:
            self.set_preferences(d.preferences())

    def dimensions(self) -> None:
        doc = self.doc
        d = DimensionsDialog(self.prefs, doc.merge_tolerance, DD.unit_labels(doc.model)["length"],
                              doc.automatic_tolerance, self)
        if d.exec() != QDialog.Accepted:
            return
        try:
            doc.set_merge_tolerance(d.tolerance.value())
        except ValueError as exc:
            QMessageBox.warning(self, APP, f"{exc}.")
        self.set_preferences(d.preferences())

    def _apply_theme(self, dark: bool) -> None:
        apply_theme(QApplication.instance(), dark)
        for a in self.findChildren(QAction):
            if a.property("icon_name"):
                a.setIcon(icon(a.property("icon_name")))
        self.top_area.setStyleSheet(style_sheet(dark))
        self.ribbon.refresh()
        self.messages_dock.show_messages(self.doc.messages if self.doc else [])

    def set_preferences(self, prefs: Preferences) -> None:
        if prefs.dark != self.prefs.dark:
            self._apply_theme(prefs.dark)
        self.prefs = prefs
        self.settings.setValue("preferences", prefs.to_json())
        for v in self.views:
            v.rebuild()
        self._update_title()

    # ------------------------------------------------------------------ model tree
    def open_entry(self, action: str, name: str) -> None:
        """Double click in the model tree: edit a definition or select elements."""
        if action.startswith("select_"):
            self.doc.selection = objects_of(self.doc, action, name)
            return self.doc.notify("selection")
        lists = {"materials": D.MaterialsDialog, "sections": D.SectionsDialog, "shell_sections": D.ShellSectionsDialog,
                 "link_properties": D.LinkPropertiesDialog, "joint_patterns": PU.JointPatternsDialog,
                 "property_sets": EU.PropertySetsDialog, "combinations": D.CombinationsDialog,
                 "spectra": DY.SpectraDialog, "spectrum_cases": DY.SpectrumCasesDialog}
        if action in lists and name:
            return lists[action].edit_one(self, name)
        if action in lists:
            lists[action](self).exec()
        elif action == "units":
            self._fill_units()
            self.lb_units.menu().exec(QCursor.pos())
        elif action == "rename_model":
            text, ok = QInputDialog.getText(self, "Model Name", "Name", text=self.doc.model.name)
            if ok and text.strip() and text.strip() != self.doc.model.name:
                self._change("Model name", lambda: setattr(self.doc.model, "name", text.strip()))
        else:
            {"mass_source": lambda: DY.MassSourceDialog(self).exec(), "grid": self.define_grid, "analysis_options": self.analysis_options,
             "groups": lambda: D.GroupsDialog(self).exec(), "load_cases": lambda: D.LoadCasesDialog(self).exec()}[action]()

    # ------------------------------------------------------------------ lock
    def _ask_unlock(self) -> bool:
        parent = QApplication.activeModalWidget() or self
        return QMessageBox.question(parent, APP, "The model is locked because it has been analysed. Unlock it to make this "
                                                 "change? The analysis results are deleted.") == QMessageBox.Yes

    def toggle_lock(self) -> None:
        doc = self.doc
        if not doc.locked:
            doc.locked = True
            self.set_mode("select")
        elif doc.analysis is None or self._ask_unlock():
            doc.unlock()
            return doc.notify("model")
        self.a_lock.setChecked(doc.locked)

    @staticmethod
    def _unconnected_text(loose) -> str:
        shown = ", ".join(f"{n} on frame {f}" for n, f in loose[:8])
        more = f" and {len(loose) - 8} more" if len(loose) > 8 else ""
        return (f"Nodes on a frame between its ends that are not connected to it ({len(loose)}): "
                f"{shown}{more}.")

    def _ask_unconnected(self) -> bool:
        """Before the analysis: offer to connect nodes that lie on a frame. False = do not run."""
        loose = self.doc.unconnected_nodes()
        if not loose:
            return True
        box = QMessageBox(QMessageBox.Warning, APP, self._unconnected_text(loose) + "\n\nNo force passes "
                          "between the frame and the node. Connecting divides the frame at the node.",
                          parent=self)
        connect = box.addButton("Connect", QMessageBox.AcceptRole)
        as_is = box.addButton("Run As Is", QMessageBox.DestructiveRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(connect)
        box.exec()
        if box.clickedButton() is connect:
            with self.doc.edit("Connect nodes on frames"):
                self.doc.auto_split()
            return True
        return box.clickedButton() is as_is

    @staticmethod
    def _pinned_text(ends) -> str:
        shown = ", ".join(f"{f} (end {e})" for f, e in ends[:8])
        more = f" and {len(ends) - 8} more" if len(ends) > 8 else ""
        return f"Frames almost pinned to a wall in its plane ({len(ends)}): {shown}{more}."

    def _ask_pinned_to_walls(self) -> bool:
        """Before the analysis: offer to join frames to the walls they frame into. False = do not run."""
        ends = self.doc.pinned_wall_ends()
        if not ends:
            return True
        box = QMessageBox(QMessageBox.Warning, APP, self._pinned_text(ends) + "\n\nAlmost no moment passes "
                          "between the frame and the wall. Connecting joins them over the frame depth. "
                          "If the joint is a hinge, run as is.", parent=self)
        connect = box.addButton("Connect", QMessageBox.AcceptRole)
        as_is = box.addButton("Run As Is", QMessageBox.DestructiveRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(connect)
        box.exec()
        if box.clickedButton() is connect:
            with self.doc.edit("Connect frames to walls"):
                self.doc.connect_to_walls(ends)
            return True
        return box.clickedButton() is as_is

    def run_dialog(self) -> None:
        """Run Analysis (F5): choose the load cases, then run them."""
        if not self._can_run():
            return
        d = RunUI.RunDialog(self.doc, self)
        if d.exec() != QDialog.Accepted:
            return
        chosen, m = set(d.not_run()), self.doc.model
        if chosen != self.doc.not_run & {*m.load_cases, *m.spectrum_cases} or d.modes.isChecked() != self.doc.run_modes:
            self.doc.not_run, self.doc.run_modes, self.doc.dirty = chosen, d.modes.isChecked(), True
        self.run_analysis()

    def _can_run(self) -> bool:
        found = CH.find_problems(self.doc)
        if not CH.blocking(found):
            return True
        self.doc.messages = found
        self.show_messages()
        QMessageBox.warning(self, APP, "Analysis failed: the model is not complete.\n" +
                            "\n".join(x.text for x in found if x.kind == CH.ERROR))
        return False

    def run_analysis(self):
        """Run the load cases that are not left out in the document, then lock the model."""
        doc, m = self.doc, self.doc.model
        if not self._can_run():
            return
        locked, doc.locked = doc.locked, False      # a change made here (connect nodes) replaces the results anyway
        if not self._ask_unconnected() or not self._ask_pinned_to_walls() or not self._ask_loose_edges():
            doc.locked = locked and doc.analysis is not None
            return
        self.set_mode("select")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.statusBar().showMessage("Analysing...")
        QApplication.processEvents()
        t0 = time.perf_counter()
        try:
            error = CH.run(doc, doc.cases_to_run())
        finally:
            QApplication.restoreOverrideCursor()
        dt = time.perf_counter() - t0
        if doc.messages:
            self.show_messages()
        if error is not None:
            self.statusBar().clearMessage()
            self.on_doc_change("model")
            QMessageBox.critical(self, APP, doc.messages[0].text)
            return
        doc.locked = True
        m = doc.model
        warned = sum(x.kind == CH.WARNING for x in doc.messages)
        balance = max(CH.equilibrium_errors(doc).values(), default=None)
        self.statusBar().showMessage(
            f"Analysis complete: {len(m.nodes)} nodes ({6 * len(m.nodes)} degrees of freedom), "
            f"{len(doc.result_cases())} cases/combinations, {dt:.2f} s"
            + (f", reactions equal loads within {balance:.0e}" if balance is not None else "")
            + (f", {warned} warnings" if warned else ""), 8000)
        first = next((c for c in (*doc.result_cases(), *doc.mode_cases()) if not doc.is_envelope(c)), None)
        for v in self.views:
            v.display = "deformed"
            v.disp_case = first
            v.deformed.scale = None
            v.rebuild()
        self.on_doc_change("results", rebuild=False)

    # ------------------------------------------------------------------ design
    def design_settings(self):
        d = DesignSettingsDialog(self.doc.design_settings, self)
        if d.exec() == QDialog.Accepted:
            self.doc.set_design_settings(d.settings())

    def _fill_units(self) -> None:
        menu, now = self.lb_units.menu(), GU.units_of(self.doc.model)
        menu.clear()
        if now is None:
            menu.addAction("Declare the units of this model...", lambda: self._safe(self._declare_units))
            return
        for u in GU.SYSTEMS:
            a = menu.addAction(GU.text(*u), lambda u=u: self._safe(lambda: self.change_units(u)))
            a.setCheckable(True)
            a.setChecked(u == now)

    def change_units(self, units) -> None:
        """Convert the model to other units. Results are computed again in the new units."""
        if units == GU.units_of(self.doc.model):
            return
        analysed = self.doc.analysis is not None
        self.doc.unlock()                   # no question: the results are computed again
        with self.doc.edit("Change units"):
            GU.convert(self.doc, units)
        if analysed:
            self.run_analysis()
        self.statusBar().showMessage(f"The model is now in {GU.text(*units)}. Undo returns to the units before", 8000)

    def _declare_units(self) -> bool:
        """Ask for the units of a model that does not declare them. Nothing is preselected."""
        none = "(choose)"
        units = [f"{f}-{l}" for f in UNIT_FORCES for l in UNIT_LENGTHS]
        first = ["kN-m", "N-mm", "kN-mm", "tonf-m", "kip-in", "kip-ft"]
        text, ok = QInputDialog.getItem(
            self, "Units of the Model", "This model does not say which units its numbers are in. The design "
            "checks need them.\nChoose the force and length units (for example kN-m means E in kN/m²). "
            "No number is converted.", [none, *first, *(u for u in units if u not in first)], 0, False)
        if not ok or text == none:
            return False
        with self.doc.edit("Units"):
            self.doc.model.units = text
        return True

    def start_design(self):
        frames = self.doc.selected("frame") or None
        if self.doc.model.units is None and not self._declare_units():
            return
        if self.doc.analysis is None:
            r = QMessageBox.question(self, APP, "No results yet. Run the analysis now?")
            if r != QMessageBox.Yes:
                return
            self.run_analysis()
            if self.doc.analysis is None:
                return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            report = self.doc.run_design(frames)
        except (ValueError, KeyError) as exc:
            QApplication.restoreOverrideCursor()
            self.on_doc_change("design")
            return QMessageBox.warning(self, APP, f"The design check could not be run:\n{exc}")
        finally:
            if QApplication.overrideCursor():
                QApplication.restoreOverrideCursor()
        # the selection colour would hide the colours of the ratios
        self.doc.selection = {o for o in self.doc.selection if o[0] != "frame"}
        for v in self.views:
            v.display = "design"
        self.on_doc_change("design")
        self.statusBar().showMessage(DR.summary_text(report, len(self.doc.model.frames)))
        warning = self._design_warning()
        if warning:
            QMessageBox.warning(self, APP, warning)

    def _design_warning(self) -> str:
        texts = (DR.continued_warning(DR.continued_frames(self.doc.model, self.doc.design.members)),
                 DR.unbraced_warning(DR.unbraced_columns(self.doc.design)))
        return "\n\n".join(t for t in texts if t)

    def reinforcement_table(self):
        if self.doc.design is None:
            return QMessageBox.information(self, APP, "Run Design > Start Design Check first.")
        if REINFORCEMENT not in result_tables(self.doc):
            return QMessageBox.information(self, APP, "The last design check has no concrete member with a reinforcement layout. Give it in "
                                                      "Define > Frame Sections.")
        w = TablesWindow(self.doc, [REINFORCEMENT], [], 5, self)
        self.tables_windows.append(w)
        w.show()

    def design_summary(self):
        if self.doc.design is None:
            return QMessageBox.information(self, APP, "Run Design > Start Design Check first.")
        if self.design_window is None:
            self.design_window = DesignSummaryWindow(self, self.doc.design, self._design_warning())
        self.design_window.show()
        self.design_window.raise_()

    def save_design_report(self):
        report = self.doc.design
        if report is None:
            return QMessageBox.information(self, APP, "Run Design > Start Design Check first.")
        base = os.path.splitext(os.path.basename(self.doc.path))[0] if self.doc.path \
            else (self.doc.model.name or "model")
        path, kind = QFileDialog.getSaveFileName(
            self, "Save Design Report", os.path.join(self._last_dir(), base + "_design.html"),
            "Report to print (*.html);;Data (*.json)")
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".json" if "json" in kind else ".html"
        text = report.to_json(indent=1) if path.lower().endswith(".json") else to_html(report)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.statusBar().showMessage(f"Saved {path}", 6000)

    # ------------------------------------------------------------------ display
    def set_display(self, kind: str):
        v = self.active_view
        v.display = kind
        v.rebuild()
        self.a_animate.setChecked(v.animated)

    def _close_result_dialog(self) -> None:
        d, self.result_dialog = self.result_dialog, None
        if d is not None and isValid(d):        # not yet closed by the user
            d.close()

    def _result_shown(self) -> None:
        self.a_animate.setChecked(self.active_view.animated)

    def animate(self) -> None:
        """Start or stop the animation of the deformed shape in the active view."""
        v = self.active_view
        if v.animated:
            v.animate(False)
        elif self.doc.analysis is not None:
            if v.display != "deformed":
                v.display = "deformed"
                v.rebuild()
            if v.draw_error is None:
                v.animate(True)
        self.a_animate.setChecked(v.animated)
        d = self.result_dialog
        if d is not None and isValid(d):
            d._enable()

    def display_dialog(self, kind: str):
        if kind != "loads" and self.doc.analysis is None:
            r = QMessageBox.question(self, APP, "No results yet. Run the analysis now?")
            if r != QMessageBox.Yes:
                return
            self.run_analysis()
            if self.doc.analysis is None:
                return
        if kind == "loads" and not self.doc.model.load_cases:
            return QMessageBox.information(self, APP, "No load cases defined")
        v = self.active_view
        self._close_result_dialog()
        if kind in RESULT_DIALOGS:
            self.result_dialog = RESULT_DIALOGS[kind](self.doc, v, self._result_shown, self)
            self.result_dialog.show()
            return
        d = D.DisplayDialog(self.doc, v, self)
        if d.exec() != QDialog.Accepted:
            return
        v.disp_case = d.case.currentText()
        v.display = kind
        v.rebuild()

    def show_info(self, kind, name):
        v = self.active_view
        case = v.disp_case if self.doc.analysis is not None else None
        D.InfoDialog(self.doc, kind, name, case, self, show_design=v.display == "design",
                     tension_side=self.prefs.tension_side).exec()

    def show_tables(self):
        d = TablesDialog(self.doc, self)
        if d.exec() != QDialog.Accepted:
            return
        names = d.selected_tables()
        if not names:
            return
        w = TablesWindow(self.doc, names, d.selected_cases(), d.stations.value(), self)
        self.tables_windows.append(w)
        w.show()

    def export_dialog(self):
        d = TablesDialog(self.doc, self, export=True)
        if d.exec() == QDialog.Accepted and d.selected_tables():
            self.export_excel(d.selected_tables(), d.selected_cases(), d.stations.value())

    def export_excel(self, names, cases, n_stations=5):
        base = os.path.splitext(os.path.basename(self.doc.path))[0] if self.doc.path \
            else (self.doc.model.name or "results")
        path, _ = QFileDialog.getSaveFileName(self, "Export Excel",
                                              os.path.join(self._last_dir(), base + ".xlsx"),
                                              "Excel (*.xlsx)")
        if not path:
            return
        from .results import export_excel
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            export_excel(path, self.doc, names, cases, n_stations)
        finally:
            QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(f"Exported {path}", 6000)
        r = QMessageBox.question(self, APP, f"Exported {len(names)} tables to:\n{path}\n\nOpen the file now?")
        if r == QMessageBox.Yes:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def main_guide(self) -> GuideWindow:
        if self.guide is None:
            self.guide = GuideWindow(self)
        return self.guide

    def show_help(self):
        self.form_help.show_guide()

    def toggle_form_tips(self) -> None:
        self.form_help.tips = self.a_tips.isChecked()
        self.settings.setValue("form_tips", json.dumps(self.form_help.tips))

    def toggle_property_window(self) -> None:
        self.properties_dock.setVisible(self.a_props.isChecked())

    def _property_window_shown(self, _=None) -> None:
        """Also when the window is closed with its own button."""
        shown = not self.properties_dock.isHidden()
        self.a_props.setChecked(shown)
        self.settings.setValue("property_window", json.dumps(shown))
        self.properties_dock.refresh()

    def about(self):
        from .. import TAGLINE, __version__
        box = QMessageBox(self)
        box.setWindowTitle(f"About {APP}")
        box.setIconPixmap(icon("app").pixmap(96, 96))
        box.setText(f"<h3>{APP} {__version__}</h3>"
                    f"<p>{TAGLINE}</p>"
                    "<p>Copyright (c) 2026 Ta Ngoc Thien</p>"
                    "<p>Static, P-Delta, vibration and earthquake analysis; steel and concrete design checks. "
                    "github.com/Kysuchoicode/rafistruct</p>"
                    "<p>The shell element uses PyNite (MIT licence). Interface: Qt (PySide6), "
                    "3D graphics: PyVista / VTK.</p>"
                    "<p>Provided \"as is\", without warranty of any kind (MIT licence). A qualified "
                    "engineer must check every result independently before using it for a real "
                    "structure.</p>")
        box.exec()
