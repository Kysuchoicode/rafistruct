# Changelog

Versions follow [Semantic Versioning](https://semver.org). Model files (JSON) of older versions always
open in newer ones.

## 1.0.0 - 2027-01-01

First public release.

- Verified against OpenSees: 317 models with stored results (`verification/reference/opensees/`), compared at every test run.
- Windows installer and pip package. A computer without OpenGL 3.2 gets a message instead of a program that closes.

- The software is now called RafiStruct (before: structcalc, then Rafitra), with a new logo and application icon. The Python package
  is `rafistruct`, the command `rafistruct-gui`, the user's section folder `rafistruct/sections` in the home
  folder and its environment variable `RAFISTRUCT_SECTIONS`. Model files saved under the old names open unchanged.
  At the first start the section tables, automatic saves and settings of Rafitra are copied; the old ones stay.
- Vietnamese codes: steel grades with fy by thickness, load combinations to TCVN 2737:2023, and checks of steel I/H sections to
  TCVN 5575:2024 (elastic).
- Reinforced concrete beams and columns to EN 1992-1-1 (up to C50/60) and ACI CODE-318-19 SI edition (fc' up to 55 MPa), rectangular sections: needed reinforcement, check of the reinforcement that is
  given, exact interaction diagram with bending about both axes, second order moments of slender columns. The command "Steel Design Settings" is now "Design
  Settings".
- Reinforced concrete beams and columns to TCVN 5574:2018 (B15 to B60, CB240-T to CB500-V), rectangular sections, with the combinations of
  TCVN 2737:2023: concrete class and steel grades in the material, needed and given reinforcement, columns by the nonlinear deformation model.
- Earthquake analysis: masses from the weight, joint masses and loads; periods and mode shapes; response spectrum cases with the design
  spectrum of TCVN 9386-1:2025, EN 1998-1:2004 or ASCE 7-16 or a table, CQC or SRSS, directions by SRSS or 100% + 30%, accidental eccentricity of rigid floors; combinations
  with static cases as largest and smallest values. Compared with OpenSees. **The member checks do not cover earthquake
  combinations yet**: they answer "not supported".
- Storey drifts of response spectrum cases with the limits of TCVN 9386-1:2025 4.4.3.2, and the P-Delta sensitivity coefficient of the
  storeys (4.4.2.2), as result tables. Both need rigid floors; levels without one are named in the tables and by Check Model.
- Changed: the least stirrups and ties to TCVN 5574:2018 use 0.7 Rs (text of 6.2.2.3) and Rbt without gamma_b1: a third more than before with CB240-T. Given stirrups below
  them fail now where the concrete alone does not carry the shear.
- Changed: concrete beams divided into several frames (for example by a secondary beam) no longer get too much steel at the joint; the moment for the
  inclined sections is limited by the largest moment of the beam, also in the next frame. Before, up to 70% too much, on the safe side.
- The import of a SAP2000 text file says when the mass source of the file is not the usual one, because it is not read.
- Materials have a mass per volume beside the unit weight, for the periods and the earthquake; empty means unit weight / g. The
  import and the export of SAP2000 text files carry both. Model file format 12.
- Changed: a mechanism that the loads do not move, and a P-Delta or large displacement case above the critical load, now give a warning, and the member checks
  answer "not supported" for combinations with them. Before, their results looked like any other.
- Changed: lateral-torsional buckling of steel cantilevers to AISC 360-22 and EN 1993-1-1 is "not supported" until Cb or C1 is given or the member is marked as
  restrained. Before, the factor of a beam held at both ends was used, which can be unsafe. This also counts for cantilevers divided into several frames, for
  TCVN 5575 too.
- The import of a SAP2000 text file names joint loads, settlements and joint springs in other coordinate systems than GLOBAL and leaves them out; before, they were
  read as global. Define > Grid names a coordinate that is not a number; before, that line was dropped.
- Impossible input is named before the analysis, also by Check Model: E not above 0, Poisson's ratio not between -1 and 0.5, I-sections with plates thicker
  than the section, shells without thickness, loads and coordinates that are not finite numbers. Before, some of it was calculated in silence.
- Two load cases can swap their names in Define > Load Cases. An error in a dialog is shown in a message; before, the packaged program showed nothing.
- P-Delta cases of large models run faster: a frame of 5,346 unknowns with 10 steps takes 4.5 s instead of 14 s. The results are the same.
- Changed: the table of base reactions also lists envelopes, with their largest and smallest values.
- Load combinations to EN 1990 (6.10, or 6.10a and 6.10b, and the serviceability combinations) and to ASCE 7-16 2.3.1 from the types
  of the load cases.
- Equilibrium after every run: total reaction against total load, with a warning above 1e-9. Check Model names frames and shells drawn
  twice and nodes at the same place that are not connected.
- Quick drawing of secondary beams (by number or spacing) and braces (X, V, inverted V) in grid cells; templates added to the open model;
  Reshape, which drags a node with the mouse.
- Views: Previous Zoom, named views in the model file (format 13), limits of a window, the plane of the other window in the 3D view, Measure.
- Property window for the selected objects with direct editing; help with an index, F1 in a dialog opens its chapter; tool tips that explain
  the fields of the dialogs.
- Interactive Database Editing: nodes, frames, shells, frame sections, materials, nodal loads and frame loads as tables, with copy and
  paste to and from Excel. The whole table is checked first; one wrong row changes nothing.
- Claude Desktop can read the open model, its results and its member checks through an extension, after Options > Connect to Claude Desktop.
  It can propose changes; the model changes only after Apply in the panel "Proposal of Claude", as one step of Undo.
- PyNiteFEA 3.4 is excluded for now: it gives other results for thin shells than the version that was compared with other programs.
- Linear static analysis of 2D/3D frames and shells: springs, support settlement, property
  modifiers, linear links, combinations and envelopes.
- Display > Assigned Loads: one type of load or all of them, a value on every shell, arrows as long as the load is large, contours of shell
  loads, the outline of line loads on frames with the values at both ends. Loads of the same kind on one object are drawn as their sum.
- Joint patterns: values at the nodes and surface pressures on shells that follow them, for water and soil on basement walls and tanks;
  temperatures of frames and shells that follow them.
- Results: frame stresses (S11, S12, S13, principal, von Mises) and shell stresses at both faces, principal and von Mises shell forces, own
  contour range and diagram scale, averaging at the joints by group, displacement components, animation. View: a tool that rotates the 3D view and a
  field in the status bar that selects by name.
- Building modelling: rigid floors (diaphragms), frame end length offsets with a rigid zone factor, shell property
  modifiers, slab loads carried to the beams one-way or two-way.
- Joint constraints: Body, Diaphragm about any axis, Plate, Rod, Beam, Equal, Local, Weld and Line, also in SAP2000 text files. Compared with
  OpenSees. A warning says when a constraint does not keep the balance of moments.
- Ribbon with a File menu and nine tabs, and the toolbar buttons in the title bar. The arrow after the buttons shows or hides the menu bar,
  the buttons, the draw toolbar and the Ribbon (Ctrl+F1 collapses it).
- Interface: draw rectangular and polygonal shells, mesh by number or size of elements, extrude nodes into frames and
  frames into shells; a warning when shells are divided differently along a common edge.
- Options > Dimensions/Tolerances (cutting plane of plans and elevations, line thickness, font limits, zoom step and others), Set Display
  Colors and Set Output Colors, each for the screen, a gray-scale and a color printer; Draw > Snap to > Fine Grid; Edit > Nudge (Ctrl+arrows).
- Interface: draw single nodes and links, quick drawing in a box, snap to middles, crossings, perpendiculars and lines of
  frames; merge and align nodes, join frames, divide frames at crossings.
- Interface: select and deselect by property, material, elevation or group (Ctrl+J: previous selection); zoom to a box (F2)
  and by steps, grid on / off (Ctrl+D), show only a part of the model; property modifiers, limits and springs written on the
  model.
- Interface: 16 unit systems, also with degrees Fahrenheit; choosing another converts the whole model.
- Angles bend about their inclined principal axes (product of inertia I23), with axes 2 and 3 parallel to the legs. General sections can have
  an I23 too. Results of angles that bend differ from earlier files.
- Large displacements of frames bent about both axes: axes 2 and 3 of an element now follow the smallest rotation to the chord and
  no longer depend on the axis angle. Results change by about 1e-6 of their value; plane frames do not change.
- Pipe, box, channel, tee and angle sections, for the analysis only. The shear force of a channel acts through its shear centre.
  **Results of older models with channels change**; a message says so when such a file is opened.
- Sections that vary along the frame (nonprismatic, tapered): analysis, 3D view, division of frames, `.s2k`, and the resistance checks of
  EC3 and AISC at each station, also in P-Delta cases, and member stability to EN 1993-1-1 6.3.4 (general method)
  and to AISC 360-22 (AISC Design Guide 25). Not with large displacements or end offsets; stability is not checked to TCVN 5575.
- **Changed: P-Delta results of models with one-joint links or line / area springs.** The axial force of the link or spring now acts on the
  displaced joint.
- **Changed: P-Delta results of models with two-joint links.** The axial force of the link now acts on the relative displacement of its
  joints.
- Changed: the table of base reactions also counts springs and one-joint links.
- Choice of the load cases to run, structure type (plane frame, grid, truss), lock of the model after the analysis, and a
  message list that selects the elements of a message. The member checks refuse to run if a design combination has no results.
- Model tree, truss templates, preferences (dark theme, background, text and symbol size, merge tolerance), value of a force
  diagram under the mouse, and a user guide (F1).
- SAP2000 text files (`.s2k`): import with a list of everything that was left out, and export. DXF drawings: import of lines, polylines and
  3D faces with a section for each layer, and export.
- Printing of views and tables to a printer or PDF, with page setup and a title block; project information saved in the model.
- Changed: the force diagram of the right-click window draws moments on the tension side, like the views (it drew positive
  moments upwards before); Options > Preferences turns this off for both.
- Nonlinear static analysis: gap, hook and multilinear elastic links, tension / compression limits,
  P-Delta, large displacements of frames.
- Interface: assign frame property modifiers and support settlements; released frame ends, local axes and settlements drawn
  on the model; `rafistruct-gui --smoke-test` checks the interface automatically.
- Fixed: the mirrored copy of a channel had its web on the wrong side since the shear centre was added, so it twisted the wrong way. Copies made
  before this stay as they are: delete them and mirror again.
- Interface: move, cut, copy, paste and replicate (linear, radial, mirror) objects with everything assigned to them; edit
  node coordinates.
- Interface: automatic save with recovery after a crash, recent files, view saved as PNG or copied to the clipboard.
- Model files carry a format version; a file of a newer version is refused with a clear message.
- Interface corrections: deleting a node also deletes its support settlement; settlements and frame property modifiers are
  shown in the tables; an interrupted save keeps the old file; labels follow the units of the model; the shell
  thickness field no longer cuts values above 10; Esc and Ctrl+Q clear the selection (Ctrl+Q closed the program before).
- Steel member checks to EN 1993-1-1 for doubly symmetric I/H sections of classes 1 to 3.
- Torsion of steel I/H cross-sections to EN 1993-1-1 6.2.7: split into St Venant and warping torsion, with the warping
  condition of the member ends as design data. Member buckling with torsion to EN 1993-6 Annex A; with compression only
  for a bimoment up to 3.5% of its resistance (EN 1993-1-1:2022 C.2).
- Torsion of steel I-shapes to AISC 360-22 H3.3, by elastic stresses (before: "not supported").
- Design report: summary table, member details, JSON and printable HTML.
- Desktop interface with 3D view, extruded view, result tables and Excel export.
- Design menu: steel checks run from the interface, frames coloured by utilisation ratio, summary table, member
  details and report.
- Design data entered in the interface: material strengths, design basis of the combinations, buckling
  lengths and restraints of the frames. Modify and Copy of a material no longer lose its strengths.
- Fixed: a beam drawn so that it ends on an older beam was not connected to it. Both are now connected
  whichever is drawn first; the interface offers to connect such nodes in older files, and
  `Analysis.run()` warns about them.
- Fixed: lateral-torsional buckling of a beam made of several frames. AISC used the length of one frame instead of
  the unbraced length given, and AISC Cb and EC3 C1, kc and Cm came from the moment diagram of one frame, so the
  ratios were too low. Results of such beams from earlier versions must be checked again.
- Beams framing into a wall in the plane of the wall can be joined to it over the beam depth
  (`Model.set_wall_connection`, Assign > Frame > Connect to Wall). Without the connection such an end is almost
  pinned, as before: `Analysis.run()` now warns, and the interface offers to connect it.
- Fixed: steel members bent about both axes without axial force were checked about each axis alone, in EC3 and
  AISC, so an overloaded member could pass. The two moments are now checked together. Results of such members
  from earlier versions must be checked again.
- Trapezoidal and triangular distributed loads on frames: `value_end` in `Model.add_distributed_load`, "Different value
  at the end" in the load dialog. The member checks find the largest moment under them exactly.
- Temperature loads on frames and shells: uniform change and gradients. Materials have a coefficient of thermal
  expansion, by default 12e-6 for steel and 10e-6 for concrete.
- Fixed: large-displacement cases could stop with "no convergence" when the loads were tiny relative to the stiffness
  (for example 0.1 kN/m on a 6 m concrete beam), or when a node had turned by almost exactly 180 degrees.
- Python 3.11 or newer is required (PyNiteFEA 3.3 does not install on 3.10).
- Section library with the user's own tables: CSV files in a `sections` folder, with a template;
  import from the library in the interface.
- Built-in table "Summary of H section": 490 H sizes, properties computed from the dimensions.
- Corrected thicknesses: `533x312x370` tw 27.9 mm (before: 26.2), `914x305x426` tf 49 mm (before: 48). Models
  saved with the old values keep them; import the section again.
- MIT licence, disclaimer, third-party notices, automatic tests on Linux and Windows.

Known limitations: see "Verification" and "Step 2: shells" in the README (beams drawn at the top
edge of a wall, Shell-Thick on coarse meshes) and the scope of the EC3 checks in "Step 3: member checks".
