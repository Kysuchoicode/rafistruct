# RafiStruct technical notes

What each part of the program does, how it was checked and what its limits are. The overview is in [README.md](README.md).
The step numbers are those of the development plan, which is not part of the published repository.

## What step 1 does

- Two-node 3D frame element, 6 degrees of freedom per node, with shear deformation (exact Timoshenko).
- Local axes and internal force sign convention (P, V2, V3, T, M2, M3): see the user guide.
- Sections: general, rectangular, circular, I-section.
- Joint restraints: fixed, pinned, roller, springs; frame end releases.
- Loads: joint loads, uniform or trapezoidal distributed loads (full length or partial; `value` at the start
  and `value_end` at the end of the segment, `Model.add_distributed_load`), temperature, point loads, point moments,
  self weight. Load directions in local axes (1, 2, 3) or global axes (X, Y, Z, Gravity).
- Linear and envelope (max/min) combinations, nested combinations.
- Results: displacements, reactions, total base reaction, internal forces at any position.
- Save / open models as JSON.
- Error report when the structure is unstable. A mechanism that the loads do not move, and an equilibrium above the critical load (P-Delta, large
  displacements), have results, but with a warning (`rafistruct/stability.py`, `Analysis.unstable`); member checks with them are "not
  supported".
- A frame is connected at its two end nodes only. `Analysis.run()` warns about nodes that lie on a frame
  between its ends (`Model.nodes_inside_frames()` lists them); it does not divide the frame.

### Temperature loads

- `Model.add_frame_temperature(case, frame, uniform, gradient_2, gradient_3, pattern)` and
  `Model.add_shell_temperature(case, shell, uniform, gradient, pattern)`; in the interface Assign > Frame Loads / Shell
  Loads > Temperature Loads. Gradients are per unit length (difference between the two faces divided by the
  distance between them), positive = warmer on the + side of the local axis. With a joint pattern (step 13.18) the values are
  multiplied by the pattern: linear between the ends of a frame, bilinear between the corners of a shell.
- Coefficient of thermal expansion `Material.alpha`. When it is not given: concrete 10e-6 (EN 1992-1-1 3.1.3), steel
  12e-6 (EN 1993-1-1 3.2.6). A material with `fc` counts as concrete, one with `fy` or `fu` as steel; without
  strengths Poisson's ratio decides (0.2 concrete, 0.3 steel). **Check the value of other materials**, for example
  aluminium with nu = 0.3. Any other material without `alpha` gives an error.
- Property modifiers (cracked sections) reduce the forces from temperature too.
- Usable in linear, nonlinear static and P-Delta cases. Not supported, with a clear error: large displacements,
  a uniform temperature on frames with tension / compression limits.
- Checked against closed forms (restrained, free and hinged members, bars in series, restrained, free and simply
  supported plates) and, for frames, with OpenSees (model TL1, below 1e-6). RafiStruct gives no rotation about the normal of a heated wall.
- A temperature that follows a joint pattern: closed forms (`tests/test_pattern_temperature.py`). The internal modes of the shell element follow
  the temperature, so a free slab under a temperature that is linear in the plane has no stress, as in theory.
- Thick shells next to a fixed edge need a fine mesh for moments and shears under temperature; Thin shells less so.
- A heated wall fixed at its foot has a stress peak at the corners that grows when the mesh is refined, as in any
  finite element program.

## Step 2: shells

- Four-node flat shell element with two types (`Model.add_shell_section(..., shell_type=)`):
  - `"thin"` (default): Kirchhoff plate without shear deformation, DKQ bending (the PyNite
    Quad3D DKMQ element, MIT licence, with its shear terms set to zero).
    Slab results match OpenSees (ShellDKGQ) below 1e-6.
  - `"thick"`: Mindlin plate with shear deformation, our own MITC4 element (Dvorkin & Bathe 1984).
    Converges to the exact Mindlin solution; stiff on coarse meshes.
  - Both use the same membrane: four-node element with incompatible modes (QM6), exact for
    in-plane bending of rectangular elements.
  Files from older versions open as Thin.
- Shell sections (material, thickness, type), uniform surface loads along the local axes 1, 2, 3 (3 = normal), X, Y, Z
  or Gravity, self weight.
- `Model.mesh_quad(...)` divides a quadrilateral into a mesh and connects it to existing nodes
  (columns, beams, other walls).
- Shell forces in the local axes: F11, F22, F12, M11, M22, M12,
  V13, V23 (`Analysis.shell_forces`). `Shell.angle` (step 16.12) turns axes 1 and 2 about axis 3.
- Current limits: no triangular element, no beam-slab offset, and the rotation about the shell
  normal has only a very weak spring (a beam framing into a wall in its plane is almost pinned
  unless it is connected over its depth, see below).

- Joint patterns (step 13.18): a named set of values at the nodes, for loads that vary from place to place.
  `Model.add_joint_pattern`, `Model.set_pattern_values(pattern, nodes, a, b, c, d, restriction)` gives a X + b Y + c Z + d and can
  set negative values to zero (nothing above the water). `Model.add_shell_pressure(case, shell, face, value, pattern)`: a positive
  pressure presses on the "top" (+3) or "bottom" (−3) face; with a pattern it is value times pattern, bilinear between the corners.
  Checked with statics, the cantilever wall under water and the plate of Timoshenko under hydrostatic pressure
  (`tests/test_joint_patterns.py`), and with OpenSees (model JP1: basement wall under soil and water, full tank, irregular shell;
  `tests/test_vs_opensees.py`): total reactions equal, displacements within 0.06%, moments within 1.1% (Thin) and 0.6% (Thick), membrane forces
  within 8.3% and 6.4%, largest at the edges where the walls of the tank meet (the two programs have different membrane elements).

  Notes on the use:
  - The mesh needs a line at the level of the water or soil surface: a shell crossed by that line gets a pressure over
    its whole height (the interface names such shells).
  - The values belong to the nodes: a node that is moved keeps its value. Assign the values again after changing the levels.
  - RafiStruct does not calculate earth pressure coefficients.

- Property modifiers f11, f22, f12, m11, m22, m12, v13, v23, mass and weight per shell (`Model.set_shell_modifiers`), in the
  local axes 1 and 2. The Poisson coupling is multiplied by the square root of f11 f22 (m11 m22), a choice of RafiStruct.
  v13 and v23 have no effect on Thin shells.

### Beams framing into a wall in its plane

- `Model.set_wall_connection(frame, i=True, j=True)`, or Assign > Frame > Connect to Wall, joins a frame
  end to the wall over the depth of the frame (JSON keys `wall_i`, `wall_j`, default false). The end section
  stays plane and holds the nodes of the wall edge up to the one nearest to half the depth on each side.
  The section needs its dimensions (not a general section).
- Without it the end is almost pinned on any mesh, as before. `Analysis.run()` warns about such ends, and the
  interface offers to connect them before the analysis. Release the end moment if a hinge is meant.
- Why not a stiffness of the wall against rotation at the node (drilling): the moment it
  takes depends on the mesh and goes to zero with refinement.
- Checked against plane-stress models of wall and beam in PyNite (`verification/wall_connection_pynite.py`).
  Wall 4.8 x 3.6 x 0.2 m, beam 6 m with 20 kN/m, moment at the wall in kNm:

  | Beam depth, axis height | Wall elements 1.2 m | 0.6 m | 0.3 m | 0.15 m | 0.1 m | PyNite |
  |---|---|---|---|---|---|---|
  | 0.5 m, 2.40 m (between storeys) | 58.7 | 57.3 | 53.1 | 52.3 | 46.2 | 48.5 |
  | 0.8 m, 2.40 m | 55.7 | 50.5 | 38.8 | 45.2 | 42.8 | 41.5 |
  | 0.5 m, 3.35 m (beam flush with the wall top) | 57.5 | 53.9 | 48.2 | 47.4 | 46.7 | 43.4 |
  | 0.8 m, 3.20 m (beam flush with the wall top) | 52.1 | 45.7 | 34.0 | 39.1 | 36.8 | 35.2 |
  | 0.5 m, 3.60 m (axis at the wall top) | 57.3 | 52.2 | 38.8 | 37.2 | 25.5 | 25.9 |

  With wall elements up to 0.3 m the difference is at most 10% between storeys and 12% for a beam flush with
  the top of the wall. Coarser meshes overestimate the moment at the wall and so underestimate it at midspan.
- The rotation about the wall normal at wall nodes without a beam is zero in RafiStruct: do not use it.
- **Known limit:** with the beam axis drawn at the top edge of the wall only the lower half of the depth is
  held, and the moment depends strongly on the mesh (38.8 against 25.9 with 0.3 m elements). Draw the axis at
  the real height, half the beam depth below the top of the wall.

## Section library and your own section tables

- `Section.from_library("UC 152x152x37", "S355", "m", standard="MyTable")`, or in the interface Define >
  Frame Sections > Import from Library.
- Built in: "Summary of H section", 490 H sizes (for example `200x200x50`, `305x165x40`). The table holds the
  dimensions only; RafiStruct computes the properties with `Section.i_shape` (root fillets included). Compared with
  published values for the 386 rows whose dimensions equal a published section: J and Iw within 2%, the rest
  within 1%.
- Your own tables: copy CSV files into the `sections` folder, by default
  `C:\Users\<name>\rafistruct\sections` on Windows (`~/rafistruct/sections` elsewhere; the
  environment variable `RAFISTRUCT_SECTIONS` replaces it). Each file is one table named after the file.
  "Open Sections Folder" in the interface, or `rafistruct.sections.create_user_folder()`, makes the folder
  with `_template.csv` and `README.txt`, which describes the columns and units.
- Doubly symmetric I and H sections only. A file with an error is refused with its line number; a
  property that does not fit the dimensions gives a warning.
- A saved model keeps the section properties and does not need the folder.

## Step 7: springs, support settlement, property modifiers

- Joint springs: uncoupled (`Node.spring`) and coupled 6x6 in global axes
  (`Model.set_coupled_spring`).
- Line springs on frames: `Model.add_line_spring(frame, direction, k)`, k per unit length,
  direction 1, 2, 3 (frame local) or X, Y, Z.
- Area springs on shells: `Model.add_area_spring(shell, direction, k)`, k per unit area (modulus of
  subgrade reaction), direction 1, 2, 3 (shell local, 3 = normal) or X, Y, Z.
- Line and area springs are converted to equivalent joint springs by tributary
  length / area, so divide frames and mesh shells finely enough (a beam on an elastic foundation
  with 100 elements is within 0.01% of Hetényi's closed form).
- `Analysis.spring_forces(case, node)` and `Analysis.support_reaction(case, node)` (restraint
  reaction + spring forces).
- Only linear springs (tension and compression); compression-only supports: use one-joint gap links in a nonlinear static case (step 9.1).
- Interface: Assign > Joint > Joint Springs, Assign > Frame > Line Springs, Assign > Shell > Area Springs.
- Checked against Hetényi (beam on elastic foundation), Hertz (plate on elastic foundation) and statics
  (`tests/test_springs.py`), and against OpenSees (see Verification).
- Support settlement: `Model.add_ground_displacement(case, node, UZ=...)` on restrained degrees of freedom.
- Frame property modifiers (A, As2, As3, J, I2, I3, mass, weight): `Model.add_frame(...,
  modifiers=...)` or `Model.set_frame_modifiers`, for example cracked RC sections.

## Step 8.4: linear links

- Link properties: `Model.add_link_property(name, dofs, ke, ce=None, dj2=0, dj3=0)` (six uncoupled springs U1, U2, U3, R1, R2, R3 in the link local axes; damping is
  stored, not used).
- Link objects: `Model.add_link(name, node_i, node_j, prop, angle=0)`; `node_j=None` makes a
  one-joint link from the node to the ground (a support), included in the joint reactions.
- Results: `Analysis.link_deformations`, `Analysis.link_forces` (P, V2, V3, T, M2, M3),
  `Analysis.link_joint_forces`.
- Element as in the CSI Analysis Reference Manual (shear springs at distances dj2 / dj3 from
  joint j). Checked against closed-form solutions and against OpenSees (models LK1, LK2: every
  result within 1e-6). Not supported yet: rigid ("fixed") DOFs, coupled stiffness,
  nonlinear link types other than gap / hook (step 9).
- Interface: Define > Link/Support Properties, Assign > Joint > One-Joint Links / Link Between
  Two Selected Nodes; tables Links, Link properties, Link forces.

## Step 9.1: nonlinear static cases, gap and hook links

- Load cases: `Model.add_load_case(name, analysis="nonlinear_static", initial_case=None,
  n_steps=10, max_iter=50, tol=1e-10)`. A nonlinear case can start from the end state of another
  nonlinear case (`initial_case`).
  Material nonlinearity only (no P-Delta yet).
- Gap (compression only) and hook (tension only) links: `add_link_property(..., kind="gap" or
  "hook", nonlinear=(...), k=(...), dis=(...))`, laws of the CSI Analysis Reference Manual. Linear
  cases use the effective stiffness Ke for every direction.
- Solver: load steps with full Newton-Raphson iterations and automatic step halving (Bathe,
  Finite Element Procedures, 2nd ed., section 8.4); `Analysis.nonlinear_steps[case]` keeps the
  history. A case that cannot be solved (for example an uplifted structure with no support left)
  stops with an `AnalysisError` naming the case, the load factor and the worst node.
- Combinations add nonlinear case results linearly.
- Checked against closed-form solutions (beam on a midspan gap support, hook with slack, rigid
  bar on compression-only supports) and against the OpenSees results of M1–M3 and SP4 run as
  nonlinear cases; the nonlinear model NL1 matches OpenSees within 1e-6.
- Interface: load case type, initial case and load steps in Define > Load Cases; link type
  Linear / Gap / Hook with nonlinear k and dis in Define > Link/Support Properties.

## Step 9.2: multilinear elastic links

- `add_link_property(..., kind="multilinear_elastic", nonlinear=(...), curves=(...))`: one
  force-deformation curve ((d, f), ...) per nonlinear degree of freedom, through (0, 0), the same
  for loading and unloading (CSI Analysis Reference Manual). Linear cases use Ke.
- Model NL2 matches OpenSees within 1e-6. Beyond the first / last point the end segment is
  extended; NL2 stays inside its curves, so this remains an assumption: keep deformations inside
  the curve.
- Checked against closed forms (inverted curve, parallel linear spring, unloading, rigid bar
  statics); a load beyond the peak of a softening curve stops with a clear error. Interface:
  link type MultiLinear Elastic with curve points "d f; d f; ..." per direction.

## Step 9.2b: frame tension / compression limits

- `Model.set_frame_tc_limits(frame, compression=None, tension=None)` (magnitudes, None = no
  limit; JSON keys `limit_compression`, `limit_tension` with default no limit). Used only in nonlinear static cases; linear cases
  ignore them.
- The axial force is capped at the limit and the member keeps 1e-6 EA/L past it; unloading
  follows the same curve (nonlinear elastic).
- A limited member with loads along its axis in a nonlinear case (for example self weight of an
  inclined brace) is refused with a clear error: the axial force would vary along the member.
- Checked against closed forms (bars in series, pin-jointed panel with tension-only diagonals,
  unloading); verification model TC1 (braced frame) matches OpenSees within 1e-6. Interface:
  Assign > Frame > Tension/Compression Limits.

## Step 9.3a: P-Delta

- `add_load_case(..., analysis="nonlinear_static", geometry="p_delta")` (JSON key `geometry`,
  default "none"): each frame gets the consistent
  geometric stiffness of its mean axial force (Przemieniecki 1968, section 15.2; the
  shear-deformable form when the section has shear areas), updated in the Newton iterations;
  member end forces and reactions include the geometric stiffness forces, equilibrium holds in
  the undeformed geometry.
- Member forces along a frame add the P-Delta moment N (u(x) - u(0)) from the element's own
  displacement shape. Released end rotations are recovered without the
  member loads, so a pinned member follows its chord (zero moment in a leaning column, w L^2 / 8
  in a pinned beam with axial force).
- Checked against Timoshenko & Gere (cantilever in compression and tension, beam-column with
  uniform load) and against OpenSees with sixteen elements per member: model PD1
  (shear deformation, self weight of columns, leaning column, a combination) with one element per member within 0.7%
  (a cantilever at half its critical load).
  Not yet: P-Delta of a linear case (large displacements: step 9.3b).
- Sections that vary along the frame (step 13.17a): the same method with the bent shape of the member from its real rigidities. Checked
  against the closed form of a pinned column whose I grows with x^2 (error of 8 frames < 0.03%, falling with the fourth power of their
  length), the critical loads of two published portal frames with tapered columns (ABAQUS within 1.1%), models with many prismatic frames,
  the exact solution of three cantilevers under 1000 kN (within 0.14% with one frame) and OpenSees (cantilevers and a portal, within 0.07%).
- One-joint links and line and area springs: their axial force P acts on the displaced joint. It
  gives the joint the moment P u / 2 for a transverse displacement u (the other half goes to the ground) and the shear force P t / 2 for a
  rotation t. Joint springs have no such effect. Two-joint links
  (step 15.2): the moment of the axial force P on the relative transverse displacement D of the joints is balanced by a couple of shear
  forces P D / L, in a link of zero length by the moment P D / 2 at each joint. Checked with statics (`tests/test_p_delta.py`). The P-Delta moments
  that the link property of a `.s2k` file can give are not in RafiStruct, and the import lists such links.
- A frame with an axial release at one end and load along its axis takes its mean axial force for the P-Delta effect.
- Interface: analysis type "Nonlinear Static + P-Delta" in Define > Load Cases.

## Step 9.3b: large displacements

- `add_load_case(..., analysis="nonlinear_static", geometry="large")`: co-rotational frame elements (`rafistruct/corotational.py`, Crisfield
  1990, Battini & Pacoste 2002). Each element keeps its small-strain behaviour with P-Delta on its
  original length in axes that follow the chord; nodal rotations are rotation vectors (reported
  as RX, RY, RZ). Loads keep their global direction; member loads keep their magnitude per
  original length; local-direction member loads turn with the member.
- Frames and joint springs only: shells, links and tension / compression limits are refused with
  a clear error. A case without large displacements cannot continue from one with them.
- The results do not depend on the number of load steps, also in three dimensions with large twist (total formulation).
- Checked against the circular arc of pure bending, the elastica (Mattiasson 1981) and large
  uniform torsion. Verification model LD1 (plane: cantilevers, a portal with a pinned beam, a
  P-Delta case continued with large displacements, a linear combination) against OpenSees
  on the same mesh: displacements 0.3%, moments 0.2%, four times closer with half the element length. Released rotations along a member are
  recovered from the elastic stiffness alone.
- Loads that are tiny relative to the stiffness: when the unbalanced force is only round-off, the case ends if it
  is at most 1e-6 of the loads, and stops with "the loads are too small relative to the stiffness" otherwise. The
  reactions of such a case balance the loads to 1e-6 instead of 1e-10. For an inclined concrete beam 0.3 m x 0.5 m
  this starts below about 0.01 kN/m.
- Interface: analysis type "Nonlinear Static + P-Delta + Large Displacements".

## Step 8.1: groups

- `Model.add_group(name, nodes=..., frames=..., shells=..., links=...)`,
  `Model.assign_to_group(group, "frames", names, remove=False)`, `Model.groups_of(kind, name)`.
  Groups organise the model only (selection, later display and .s2k); "ALL" is built in.
- Interface: Define > Groups (new group from the current selection), Assign > Assign to Group,
  Select > Select Groups, table Groups. Groups follow divided frames, meshed shells and deletions.

## Step 8.2: display options and extruded view

- View > Set Display Options (Ctrl+W): labels, section / property names,
  restraints, springs and visibility per object type; colours by object, section, material or
  group (or white background); Standard or Extrude view; shrink, fill, edges; apply to all
  windows.
- Extrude draws frames with their section outline (rectangle, circle, I; a general section as
  the rectangle with the same A and I3) along the analysis local axes and section angle, and
  shells as slabs of their thickness. Display only: results never change.

## Step 13.4: import, export, printing

- **`rafistruct.s2k`**: `read(path)` gives a model and a `Report` (`differs`: what was left out and changes the results; `ignored`: without effect),
  `write(path, model, "KN, m, C")` the other way. What is imported and what is not: user guide, chapter 12. The model M1 read from its file gives the OpenSees results of M1 within 1e-6;
  18 models (also links, tension/compression limits, chained nonlinear cases) keep their results after export and import.
  The program that reads the file calculates the properties of a shape itself, so J of a welded I-section, a channel, a tee or an angle can differ there by some percent.
- **More of the `.s2k` file** (step 16.12): axis angle of areas, area loads along the axes 1 and 2, frames that the program joins where they cross,
  and the stiffness reduction EA, EI that the file keeps after a steel design (Direct Analysis; it analyses with it, so it goes into the
  property modifiers and the list says so). Edge constraints are reported only where a joint lies on an edge.
- **Shear centre of channels** (`Section.shear_centre`, `tests/test_shear_centre.py`): cantilevers at 0 and 30 degrees, a simply supported
  beam and two elements in a row equal the closed forms. In P-Delta the displacement is 0.07% and the twist 0.25% larger than the exact solution of a cantilever,
  with any mesh. The shear centre of tees and angles is taken at their centroid. Not supported: large displacements, a torsion release.
- **Sections that vary along the frame** (`rafistruct/nonprismatic.py`, `Model.add_nonprismatic`): EI linear, parabolic or
  cubic, integrated in the flexibility of the element. Tapered cantilevers and a portal with tapered columns and rafters (`verification/taper_models.py`)
  under self weight, point and distributed loads and temperature agree with OpenSees within 1.2e-5; a cantilever with a linear EI
  equals its closed form. Not supported: large displacements, end offsets,
  sections with different materials, channels, and the stability check to TCVN 5575.
- **Stability of these members to EN 1993-1-1 6.3.4** (step 13.17b, `design/ec3_varying.py`, `design/varying_buckling.py`): alpha_ult,k with the bow of
  Table 5.1 and second order effects in the plane, alpha_cr,op from a line model with lateral and lateral-torsional buckling, chi_op = the smaller of
  chi and chi_LT. The model agrees with closed forms of uniform members (1e-5) and with 36 critical loads of Andrade, Camotim and Borges Dinis
  (2007): at most 4.5% below their line model and 8% above their shell elements. The formulas give the published values of a
  tapered column (Dlubal KB 001447: alpha_ult,k 2.097, chi_op 0.659, ratio 0.80) from its published alpha_cr,op = 3.23. That factor itself is **not**
  reproduced: with the tension flange held as described there the model gives 3.59 (flange held at its centre) or 3.50 (outer face). A chain of uniform
  pieces with the outer face held gives 3.24 to 3.31, so the difference most likely comes from the model of the source, which it does not describe.
- **Stability of these members to AISC 360-22** (step 13.17c, `design/aisc360_22_varying.py`) with the method of AISC Design Guide 25, 2nd edition: elastic buckling
  factors of each unbraced length from the same line model, mapped to the strengths of Chapters E and F at every station, then H1.1. Here also slender
  elements in compression (E7.1(b)), noncompact and slender webs and flange local buckling are covered; for uniform members they are not. Examples 5.2a to
  5.2c of the guide are reproduced within 1% (combined ratio 0.997, printed 0.999; elastic factors within 1% of its finite element results). For uniform
  members lateral-torsional buckling comes out up to about 7% on the safe side of F2. The guide is written for AISC 360-16.
- **`rafistruct.dxf`**: ASCII DXF, no DWG. Files are written as R12 (checked with the audit of ezdxf).
- **Calculation report** (File > Report Setup, Create Report; step 16.3): `gui/report.py` collects the contents, `gui/report_pdf.py` and
  `gui/report_word.py` write the same contents as PDF and Word (python-docx).
  It only shows numbers of the model, the analysis and the member checks, and says what was left out or not calculated.
  Checked with the sample building (`tests/test_gui_report.py`): material list against the geometry, total reactions against the loads, joint
  reactions against the totals.
- **Material list** (`rafistruct.takeoff.material_list`): pieces, length, volume and weight by section. The weights add up to the reaction under self weight.
- **Last run** (`gui/run_details.py`): time, equations, status and equilibrium of each case, saved in the model file (optional field, format unchanged).
- **Printing** (`rafistruct.gui.printing`, layout in `page_layout.py`): A4 / A3, title block, tables over several pages.

## Steps 13.9 to 13.14: settings, running, documentation

- **Units** (`rafistruct.gui.units`): click the units in the status bar. The numbers of the whole model are converted, and
  input and results always have the same units. `Model.temperature_unit` is "C" or "F".
- **Sections** `Section.pipe`, `.box`, `.channel`, `.tee`, `.angle` (`rafistruct/shapes.py`): sharp corners, no root radii. Shear
  areas from the plates along the force, torsion constant by Bredt (closed) or sum of s t³/3 (open, without the ends and junctions of the plates). Not included:
  the eccentricity of the shear centre of tees and angles. The steel checks report them as "not supported".
- **Product of inertia** (`Section.I23`, `tests/test_product_of_inertia.py`): angles bend about inclined principal axes, while axes 2 and 3
  and M2, M3 stay parallel to the legs. Checked against closed forms (unsymmetric bending, Euler load with Imin) and against the same member described by its
  principal axes (linear, P-Delta, large displacements, releases, end offsets). The modifier of I23 is
  sqrt(modifier of I2 x modifier of I3). Not supported: end offsets with a release of only one of M2 and M3, nonprismatic sections.
- **Load cases to run**: `Analysis(model).run(["DEAD", "LIVE"])`. A combination with a case that was not run has no result, and
  the member checks stop with the names of such combinations.
- **Structure type**: `Model.active_dofs` (`rafistruct.model.STRUCTURE_TYPES`). Loads along
  other degrees of freedom do nothing, with a warning.
- The interface locks the model after an analysis; a change asks first and then deletes the results. Messages before and
  after the analysis stay in a list that selects the elements.
- **Model tree** at the left (double click to edit or select), **Options > Preferences**, Dimensions/Tolerances, Set Display Colors and Set Output
  Colors (step 16.9), moment diagrams on the tension side
  in the views and in the right-click window, and the value under the mouse.

## Step 13.2: building modelling

Checked against closed-form solutions, equivalent models and OpenSees: rigid floors (DP1) and end offsets (EO1) below 1e-6. Do not design for the
shear V of a Thick slab next to soft supports (rotation along the edge free) on a coarse mesh.

- **Rigid floors** (`Model.add_diaphragm`, `rafistruct.diaphragm.by_elevation`): the nodes move in plan and turn about Z as one
  plate, by an exact constraint, not a penalty stiffness. The normal of the floor is always Z. A node with a horizontal
  support cannot belong to a floor.
  Nodes count as one elevation within 1e-4 of the model size (5 mm for 50 m).
- **Joint constraints** (`Model.add_constraint`, `rafistruct.constraints`, step 16.10): Body, Diaphragm, Plate, Rod, Beam, Equal, Local, Weld and
  Line, axes X, Y, Z and Auto, by the same exact elimination. **OpenSees:** 28 small models with every type, inclined
  axes, chosen degrees of freedom and nodes with two constraints; displacements and forces differ by at most 5e-10
  (`verification/constraint_models.py`). A Diaphragm over several elevations, and some other choices, do not keep the balance of moments;
  the analysis and Check Model warn with the lever arm. Only a Diaphragm about Z at one elevation is a rigid floor for
  storey drifts and accidental torsion. Not included: other coordinate systems than GLOBAL, Semi-rigid diaphragms, a constraint on a
  direction with a support, large displacements. Local equals Equal, because nodes have no own local axes.
- **End length offsets** (`Model.set_end_offsets`, `rafistruct.offsets.from_sections`): lengths at both ends, given or taken from
  the connected sections, and a rigid zone factor from 0 to 1 for bending and shear. Forces and design stations run from
  face to face, releases act at the faces, loads and self weight on the whole length. The lengths do not follow later
  changes of the sections.
- **Slab loads to beams** (`rafistruct.floor`): finds the panels between beams and carries a load per area to them, two-way
  with 45 degree lines or one-way. The result is ordinary distributed loads (triangles, trapezoids), which do not follow
  later changes of the slab. The total is compared with load x area each time.
- Joint constraints and end offsets cannot be used with large displacements.
- A polygon is divided into four-node shells (`rafistruct.mesh`); there is no triangular shell. Dividing a beam or a shell
  divides it in the model.

## Step 11: free vibration and earthquake analysis

```python
from rafistruct.spectra import Spectrum

m.set_mass_source(elements=True, loads={"FINISHES": 1.0, "LIVE": 0.24})     # weight of the elements + joint masses + loads x factor
m.set_node_mass("N5", 2.0)                                                  # force s2 / length: tonnes with kN and m
m.set_modes(15)
m.add_spectrum(Spectrum("TCVN", ag=0.08, ground="C", q=3.9))                # horizontal design spectrum, TCVN 9386-1:2025
m.add_spectrum(Spectrum("EC8", "en1998", ag=0.25, ground="B", q=4.0))       # EN 1998-1:2004; soil=(S, TB, TC, TD): National Annex
m.add_spectrum(Spectrum("ASCE", "asce7-16", SDS=0.55, SD1=0.34, TL=8.0))    # ASCE 7-16 11.4.6; Ie / R is the factor in the case
m.add_spectrum(Spectrum("SITE", "table", points=[(0.0, 0.08), (0.2, 0.2), (0.6, 0.2), (2.0, 0.05)]))    # T in s, Sa / g
m.add_spectrum_case("EQ", {"X": "TCVN", "Y": "TCVN"}, modal="CQC", directional="100+30")    # accidental eccentricity 5%
m.add_combination("SEIS", {"DEAD": 1.0, "LIVE": 0.3, "EQ": 1.0})
a = Analysis(m).run()
a.modal.periods, a.modal.mass_ratios                # every mode; rows of X, Y, Z
high, low = a.frame_forces_at("SEIS", "C1", 0.0)    # largest and smallest values
```

- The model must declare its units (`Model.units`), because masses are weights divided by g = 9.80665 m/s².
- `Material.mass` (mass per volume, in kN and m: t/m³) replaces weight / g for the masses of frames and shells; self weight always uses
  `Material.weight`. `.s2k` files carry both.
- Masses are lumped at the nodes and equal along X, Y and Z. Rigid floors get their rotational inertia from the positions
  of their nodes, so a floor needs nodes where its mass is. Upward loads take mass away.
- The modes use the linear stiffness (no P-Delta, no gaps or tension limits). The analysis warns when they have less than 90% of the mass
  along a direction of the earthquake (4.3.3.3.1(3)).
- A response spectrum result has no sign: every result is a pair (+E, -E), and a combination with static cases gives its largest and
  smallest value. Values of such a pair do not occur at the same time.
- Spectra of EN 1998-1:2004 and ASCE 7-16 (step 16.5, `tests/test_spectra.py`) equal published tables at 27 periods to the printed digits.
  EN 1998-1 has the rules of TCVN 9386-1, also for the torsion and the storey drifts. With ASCE 7-16 the program does **not** scale the forces to
  the base shear of 12.8 (12.9.1.4) and distributes the accidental torsion linearly over the height: the analysis warns. Storey
  drifts to ASCE 7-16 are "not supported".
- Damping only enters the CQC rule. It does not scale the spectrum: q contains the damping in the spectrum of the code.
- The accidental torsion (4.3.3.3.3) needs rigid floors: storey forces from (4.5) and (4.11), moments from (4.17), added with both signs.
- Storey drifts (`storey_drift.py`): `storey_drifts(a, "EQ")` checks dr nu / h of every storey (4.4.3.2(1)), and
  `storey_stability(a, "SEIS")` gives theta = Ptot dr / (Vtot h) for a combination with gravity loads (4.4.2.2). The displacements are
  ds = qd de with qd = q (4.3.4), unless the case has its own `qd`; a spectrum given as a table needs it. `nu` (0.5) and `nonstructural`
  ("brittle", the strictest limit) are also fields of the case. Every drift is combined from the drifts of the modes and taken as the largest of the
  floor; theta uses the drift in the middle of the floor. The storeys are defined by the rigid floors, so a level without one is not checked:
  it gets a row "not supported" and a message in Check Model, and a storey that goes past it is "not supported" unless it is above the limit.
  Nothing is multiplied by 1 / (1 - theta) automatically: the table gives the factor. Floors side by side or at half levels get drifts but
  no theta ("not supported"). Compared with the closed form of a two-storey shear frame and a rigid floor worked out with 3 x 3 matrices.
- **Not included:** member checks with earthquake combinations (every checked member then says "not supported"), detailing for earthquakes,
  the regularity checks and the choice of q, the vertical spectrum, ground types S1 and S2.

Compared with OpenSees (`verification/dynamics.py`, `tests/test_vs_opensees.py`): D1, three storeys with rigid floors, and D2, inclined members, hinges,
springs and end offsets: periods, mass ratios, displacements and forces below 1e-6, over CQC and SRSS and both combinations of the directions. D3, slab on beams:
see the drilling of shells in `verification/reference/opensees/README.md`.

## Step 3: member checks

```python
from rafistruct.design import check_members
from rafistruct.design.ec3 import EC3

report = check_members(Analysis(model).run(), EC3())      # EN 1990 combinations of the model
print(report.members["B1"].status, report.members["B1"].ratio, report.members["B1"].governing.clause)
```

- `Model.units` must be declared; design modules work in N, mm, MPa.
- `EC3` (EN 1993-1-1:2005+A1:2014), step 3.3a: doubly symmetric I/H sections, classification
  (Table 5.2) and cross-section resistance: tension 6.2.3 (gross section; the net section is not
  checked), compression 6.2.4, bending 6.2.5, shear 6.2.6, bending and shear 6.2.8, bending and axial
  force 6.2.9. Step 3.3b, member buckling: flexural buckling about both axes and torsional
  buckling 6.3.1 (Lcr = k x l x L from the frame design data; Ncr,T from NCCI SN001), lateral-torsional
  buckling 6.3.2 by the general method 6.3.2.2 (default) or the rolled-section method 6.3.2.3 with
  the factor f (`ltb_method="rolled"`). Mcr by the NCCI SN003 formula with the load at the shear
  centre; C1 is the user's value, else from SN003 Table 3.1 when the moment diagram is linear over
  the member, else 1.0 (safe side); the check states which. NDPs `gamma_M0`, `gamma_M1`, `eta`,
  `lambda_LT0`, `beta_LT` with the recommended defaults. Step 3.3c, member interaction: compression
  with bending, 6.3.3(4) (6.61) and (6.62) with the interaction factors of Annex B (Table B.2; Table B.1
  for a laterally restrained member, with chi_LT = 1). NEd, My,Ed, Mz,Ed are the largest values along
  the member for each combination; the class is the least favourable over the stations under N + M;
  Cmy, Cmz, CmLT from Table B.3 over the whole member (1.0 with intermediate braced points or a
  diagram that does not fit the table). The load type is not known, so Table B.3 takes the larger of
  the uniform and concentrated load values. A tension force has no part in the member interaction.
- Bending about both axes without compression: cross-section 6.2.9.1(6) (6.41) or (6.42) with N = 0, and
  member (6.61), (6.62) with NEd = 0. 6.3.3 is written for members in compression; with NEd = 0, (6.62) is
  EN 1993-6 (A.1) without torsion (approved 2026-12-23). The member check is compared with SCI P385 Examples 1
  and 2; no published example of the cross-section check with N = 0 was available.
- `FrameDesign(ltb_restrained=True)` declares a beam laterally restrained over its whole length:
  lateral-torsional buckling is then not checked. `FrameDesign(braced_major=True)` /
  `braced_minor=True` declare the member braced against sway about that axis; by default (not
  known) Cmy and Cmz are at least 0.9, the sway-mode value of Table B.3.
- Annex B rows without a published worked example (checked only for their limits and the continuity
  between rows): Table B.3 uniform load with alpha_h and with alpha_s < 0, psi >= 0, and the
  alpha_h (1 + 2 psi) rows; class 3 kzz, kyz and the Table B.1 kzy = 0.8 kyy; Table B.2 kzy for
  lambda_z < 0.4. All other rows match published examples.
- Not supported (reported as such, never as "pass"): class 4 (for the interaction: class 4 at any
  station), member buckling with compression and a bimoment above 3.5% of its resistance,
  web shear buckling 6.2.6(6), 6.2.10 with high shear, class 3 with high shear, other shapes.
- Torsion of the cross-section (step 3.3d, EN 1993-1-1 6.2.7, SCI P385): the analysed torque is split into St Venant
  and warping torsion by elastic theory, over the whole straight line of frames of the same section.
  Checks: St Venant shear stress, Vpl,T,Rd (6.26), and bending with the flange moments of warping. With
  axial force, the load ratio of 6.2.9.1 and Mw / Mpl,f,Rd are added (static theorem of plasticity, not a printed
  formula). Checked against SCI P385 Examples 1 and 2 and Table C.1.
- Member buckling with torsion (step 3.3e), check "buckling + torsion". Without compression: EN 1993-6:2007 (A.1) as
  given in SCI P385 section 3.2, with the largest bimoment along the whole straight line of frames, Mz + phi My, and
  chi_LT as calculated. With compression the bimoment is disregarded up to 3.5% of its resistance (EN
  1993-1-1:2022 C.2(6) (C.7)) and (6.61), (6.62) use Mz + phi My; above that the check is "not supported".
  Compared with SCI P385 Examples 1 (0.66) and 2 (0.61 with the printed inputs).
- `FrameDesign(warping_i=..., warping_j=...)`: "free", "fixed" (both flanges held against warping) or "auto" (default:
  not known, the less favourable of the two is used). Where a straight line of frames changes its section the
  condition must be declared, otherwise the torsion check is "not supported".
- Limits of the torsion checks: the frame element has no warping stiffness, so the torque is shared
  between members by G J alone; the eccentricity of a load must be given as a torque; no limit is checked for
  the rotation in service (it is in the values of the check).
- Assumption: transverse loads act at the shear centre (the model has no load height). A load on
  the top flange lowers Mcr; for that case give a C1 that includes it (for example from LTBeam).
- Cantilevers (also divided into several frames): lateral-torsional buckling is "not supported" until C1 (EC3) or Cb (AISC) is given or the member is
  marked as restrained, because the factors above are for a length held at both ends.
- A beam made of several frames in a row: give the unbraced length of the whole beam as a ratio of the frame
  length (`l_ltb`, `l_major`, `l_minor` above 1; dividing a frame in the interface does this when it has
  design data). The moment diagram of the whole beam is not known to one frame, so C1, Cb and the Cm factors
  are taken as 1.0 (safe side) unless C1 or Cb of the whole beam is given. Each frame is checked with its
  own largest forces: when the largest M2 and the largest M3 (or axial force) are in different frames of the beam,
  the interaction check does not combine them.
- Shear parallel to the flanges uses Av = 2 b tf (safe side, as Schneider "Bautabellen").
- `AISC360_22` (ANSI/AISC 360-22, LRFD; `from rafistruct.design.aisc360_22 import AISC360_22`,
  ASCE 7 combinations), step 3.4a: doubly symmetric I-shapes, classification for flexure
  (Table B4.1b Cases 10 and 15), tension D2(a) (gross section; rupture D2(b) is not checked: no hole
  data), major axis flexure F2 (yielding, lateral-torsional buckling) and F3 (noncompact rolled
  flanges), minor axis flexure F6 (F6-1, F6-2), shear G2.1 (a) and (b) without stiffeners and G6.
  Lb = l_ltb x L: lateral braces at every l_ltb from end i; Cb from (F1-1) for each unbraced
  segment (the framework adds the quarter points as stations), or the user's value. Checked against
  the AISC Design Examples v16.0 within 1 %.
- AISC: required strengths are taken as analysed. AISC 360-22 Chapter C needs them to include
  second-order effects, so use a P-Delta case (step 9.3a) for the direct analysis method; the module
  does not amplify moments (B1, B2). Not supported: webs noncompact or slender in flexure (F4, F5), slender flanges, noncompact flanges of
  welded shapes, k_ltb != 1 for lateral-torsional buckling, other shapes. Torsion: step 3.4d below.
- AISC step 3.4b, compression (a member check, largest compression of each combination):
  classification Table B4.1a (Cases 1, 2 with kc, 5), flexural buckling E3 about both axes
  (Lc = K x l x L from the frame design data), torsional buckling E4 (E4-2) with
  Lcz = k_ltb x l_ltb x L (computed in every case, never less safe), slender elements only when
  fully effective (E7.1(a), Ae = Ag); effective widths E7.1(b) are not supported. Checked against
  the AISC Design Examples v16.0 within 1 %.
- AISC step 3.4c, axial force with flexure, H1.1 (H1-1a) / (H1-1b), for each combination: Pr is
  the largest compression along the member (else the largest tension), Mrx and Mry the largest
  moments along the member (safe side), Mcx the smallest available flexural strength along the
  member; under tension Cb is increased as H1.2 allows. H1.3 is not used. Checked against the AISC
  Design Examples v16.0 (H.1B, H.3) within 1 %. Flexure about both axes without axial force uses (H1-1b)
  with Pr = 0, checked against a W21x68 example of the University of Anbar (0.977) within 1 %.
- AISC step 3.4d, torsion of I-shapes, H3.3, by elastic stresses as in the AISC Design Examples v16.0, Example H.6. The
  torque is split as for the Eurocode (same `warping_i`, `warping_j` and the same limits of the torsion checks). Check
  "torsion": shear stress against 0.6 Fy (H3-8), or the plate buckling stress. Check "bending + torsion": normal
  stresses of axial force, bending and warping, each over its own strength (Fy, or Fcr of Chapters E and F), added.
  The minor axis moment includes phi Mx, which Example H.6 leaves out (safe side). Example H.6 has no axial force:
  for axial force with torsion the sum is not a printed AISC formula (approved 2026-12-23) and the result says so.
  H1.1 is still checked. Elastic stresses are stricter than H1.1, so a member with a very small torque can get a
  higher ratio than without it (up to 1.5 times, median 1.17, on a trial frame of 87 members). Printed
  stresses of Example H.6 within 1 %; its rotation (read from a graph, 6% low) is not compared.

### Load combinations to EN 1990 and ASCE 7-16 (step 15.4)

```python
from rafistruct import ActionASCE7, ActionEN1990, combinations_asce7, combinations_en1990

model.set_action_en1990("G", ActionEN1990("permanent"))
model.set_action_en1990("L", ActionEN1990("imposed", 0.7, 0.5, 0.3))      # psi0, psi1, psi2
combinations_en1990.replace_combinations(model, combinations_en1990.CombinationSettings("6.10a/b", xi=0.925))
model.set_action_asce7("G", ActionASCE7("dead"))
model.set_action_asce7("L", ActionASCE7("live"))
combinations_asce7.replace_combinations(model)
```

- EN 1990:2002+A1, strength (STR): (6.10), or (6.10a) and (6.10b); characteristic, frequent and quasi-permanent combinations. The recommended
  gamma, xi and psi are defaults. All permanent actions get gamma_G,sup or all gamma_G,inf. Imposed loads on roofs never act with snow or wind.
- ASCE 7-16 2.3.1, combinations 1 to 5, with the factor 0.5 on L of Exception 1 as a choice for each live load.
- Not covered: seismic and accidental combinations, EQU and geotechnical sets, prestress, F, H, T, flood and ice, allowable stress design. The
  member checks use only the strength combinations of their own code.
- Compared with combinations written out in Steel Buildings in Europe (Part 3), SCI P364 and P399, a problem of Segui's Steel Design and an example of
  WebStructural, and with the closed form of the worst effect of random loads (`tests/test_combinations_en1990_asce7.py`).

### TCVN 5575:2024 and TCVN 2737:2023 (step 13.1)

```python
from rafistruct import LoadAction
from rafistruct.combinations_tcvn2737 import replace_combinations
from rafistruct.design.tcvn5575_2024 import TCVN5575

model.set_load_action("G", LoadAction("permanent", 1.05))
model.set_load_action("L", LoadAction("short_term", 1.3))
replace_combinations(model)                               # basic, special and serviceability combinations
report = check_members(Analysis(model).run(), TCVN5575())
```

- `Material(grade="S355")`: fy by the thickness of each part and gamma_m (Table 3) from TCVN 5575:2024. Without a grade
  the typed fy is used with gamma_m = 1.10. The importance factor gamma_n is only in the combinations.
- `TCVN5575`: doubly symmetric I/H sections, fy up to 440 MPa, elastic strength (class 1). Strength 7.1.1, 8.2.1,
  9.1.1; compression 7.1.2; overall stability of beams 8.4.1 with Annex F; compression with bending 9.2 with Annex D;
  web and flange slenderness; member slenderness 10.4.1. Limits and the choices on the safe side are listed in the module.
- `FrameDesign(gamma_c=..., ltb_load_flange="top" or "bottom", psi_b=...)`: working condition factor (default 1.0),
  loaded flange (default top, less favourable), and psi of Annex F when the moment diagram does not fit Table F.1.
- Not supported: torsion, webs above their limit or with stiffeners, moment diagrams outside Table F.1 and cantilevers
  (unless psi is given), other shapes. Not checked: local stress under concentrated loads (8.2.2), holes, fatigue.
- Checked against Table D.1 (phi), 13 welded beams of a paper in Tap chi KHCN Xay dung 4/2025 (within 0.3%), elastic
  critical moments (psi within 1% where St Venant torsion governs; the moment of a short welded beam is 3 to 6% lower than theory), and two
  SP 16 examples of STAAD.Pro. These use section type a for buckling about the minor axis; TCVN 5575:2024 Table 7 gives type c.
- Without any published reference: the rows of Table F.1 for one restraint with a point load at L/4 and with a uniform load on
  the bottom flange, the plate limits of Tables 23 and 24, and the combinations, which are checked against the printed factors.

### Concrete beams and columns, EN 1992-1-1:2004+A1:2014 (steps 3.5, 3.6)

```python
from rafistruct import FrameDesign, RebarLayout
from rafistruct.design.ec2 import EC2

model.add_section(Section.rectangle("B", "C30", 0.55, 0.30, rebar=RebarLayout("beam", 0.020, cover_top=0.05, cover_bottom=0.05)))
model.add_section(Section.rectangle("C", "C30", 0.40, 0.40, rebar=RebarLayout(
    "column", 0.020, 0.05, 4, 4, tie_diameter=0.008, tie_spacing=0.20, tie_legs_2=2, tie_legs_3=2)))
model.set_frame_design("C1", FrameDesign(k_major=1.4, k_minor=1.4, phi_ef=1.5))
report = check_members(Analysis(model).run(), EC2())
```

- Rectangular sections, fck up to 50 MPa, fyk 400 to 600 MPa. All nationally determined parameters are arguments of `EC2`.
- Beams: needed top and bottom steel near both ends and in the middle, with the moment shift a_l, compression steel, least and greatest area; stirrups
  with the best strut angle. Areas and stirrups that are given in `RebarLayout` are checked. Without them the status is
  "needs reinforcement", never "pass"; `CheckResult.values` and `reinforcement_rows(report)` have the areas.
- A beam divided into several frames, for example by secondary beams: the shifted moment is limited by the largest moment of the whole stretch, also in the next frames, for
  all three concrete codes. If a next frame is turned about its axis there is no limit at that joint (safe side).
- Columns: exact biaxial interaction by strain compatibility (parabola-rectangle), imperfections, least eccentricity, slenderness limit, second
  order moments by nominal curvature, shear along both axes, limits of bars and ties. `EC2.interaction(...)` gives the curves of the diagram.
- A column that is not marked `braced_major` / `braced_minor` is calculated as a sway column with the K that is given; the report says so when K is
  still 1. A slender column without `phi_ef` is "not supported".
- "Not supported": torsion above (6.31) unless `FrameDesign(compatibility_torsion=True)`, axial force above 0.1 Ac fcd in beams, notable bending or shear
  of beams about the weak axis, sections that vary along the member, walls. Not checked: cracking, deflection, anchorage, supports 9.2.1.2(1) and
  9.2.1.4, fire, seismic detailing.
- Compared with published examples (`tests/test_design_ec2.py`): JRC EUR 26566, European Concrete Platform, CSI, Toniolo & di Prisco, Eurocodes Plus; needed
  steel within 0.2%, resistances within 0.5%, concrete alone in biaxial bending within 0.8%.

### Concrete beams and columns, ACI CODE-318-19 SI edition (steps 3.7, 3.8)

```python
from rafistruct.design.aci318_19 import ACI318_19

model.set_frame_design("C1", FrameDesign(k_major=1.4, k_minor=1.4, delta_s_major=1.1, delta_s_minor=1.1, beta_dns=0.6))
report = check_members(Analysis(model).run(), ACI318_19())
```

- Rectangular tied sections, normalweight concrete, fc' 17 to 55 MPa, fy 280 to 550 MPa (fyt counted up to 420 MPa for shear). Combinations of basis ASCE7.
- Beams: tension-controlled design (9.3.3.1), least steel 9.6.1, moment shifted by d (9.7.3.3), Vc of Table 22.5.5.1 with the size factor, stirrups 9.6.3
  and 9.7.6. Statuses and `reinforcement_rows(report)` as for EC2.
- Columns: exact biaxial interaction by strain compatibility with phi of Table 21.2.2 and the limit phi Pn,max, moment magnification 6.6.4.5 and 6.6.4.6,
  the limit 1.4 of 6.2.5.3, shear along both axes with 22.5.1.10 and 22.5.1.11, ties 10.7.6.5 and 25.7.2.
- The moment magnifier of the storey delta_s is not calculated. A slender column that is not marked as braced is "not supported" without it. The
  part delta_s - 1 multiplies the sum of the absolute moments of the load cases, an upper limit of the sway moment.
- Moments of beams in sway frames are used as analysed: they must include the second-order effects (6.6.4.6.3).
- "Not supported": torsion above the threshold phi Tth, also from compatibility; axial force from 0.1 fc' Ag in beams; notable bending or shear of beams about the weak
  axis (limits of RafiStruct); sections that vary along the member. Not checked: seismic detailing (chapter 18), deflection, crack control, anchorage, structural integrity.
- Compared with published examples for ACI 318-19 by StructurePoint and Dlubal, and with ACI SP-17(14) where the clause did not change
  (`tests/test_design_aci318.py`), within 1% (1.5% where the printed area has two digits). The examples are in psi: where a rounded coefficient of the SI edition
  decides the result (0.17 for 2 sqrt(fc'), +2.4%), the reference is first multiplied by the exact ratio.

### Concrete beams and columns, TCVN 5574:2018 (step 13.3)

```python
from rafistruct.design.tcvn5574_2018 import TCVN5574

model.add_material(Material("B30", 32.5e6, concrete_class="B30", rebar_grade="CB400-V", tie_grade="CB240-T"))
model.set_frame_design("C1", FrameDesign(k_major=1.2, k_minor=1.2, long_term_share=0.7))
report = check_members(Analysis(model).run(), TCVN5574(gamma_b1=0.9, gamma_b3=0.85))
```

- Rectangular sections of heavy concrete B15 to B60, bars CB240-T to CB500-V. The strengths come from Tables 6, 7, 10, 13 and 14 by the names in the
  material; fc, fyr and fyw are not used, because the class B is a cube strength. Combinations of basis TCVN2737.
- `gamma_b1` (6.1.2.3 a) is 0.9 for every combination by default, `gamma_b3` (6.1.2.3 c, columns cast in lifts above 1.5 m) 0.85. Rsc of CB500-V is 400 MPa.
  Rsw follows Table 14 (0.8 Rs up to 300 MPa) for the shear resistance; the text of 6.2.2.3 says 0.7 Rs, which does not agree with the table. The **least** stirrups (96)
  use 0.7 Rs and Rbt without gamma_b1, on the safe side. Given stirrups below them fail where the concrete alone does not carry the shear.
- Beams: limit forces 8.1.2.3 with compression steel above xi_R, least steel 10.3.3.1 and 8.1.2.1.3, inclined sections for shear (88), (89) with the worst projection
  and for moment 8.1.3.4, stirrups (96) to (98) and 10.3.4. The load within the projection is not subtracted from Q.
- Columns: nonlinear deformation model 8.1.2.7 with two-line diagrams for N, M2 and M3 together; e0 = M / N not less than ea about both axes (8.1.2.2.4, statically
  indeterminate structures; ea is added for a column with a free end, for other statically determinate columns add it to the moments); the factor eta (44) to (48) at every section, with
  phi_L = 2 unless `long_term_share` = ML1 / ML is given. Second order effects are always added, so do not use P-Delta results. Slenderness up to 120.
- "Not supported": torsion above a quarter of the cracking torsion (the threshold of ACI 318-19, TCVN gives none) unless it is marked as compatibility torsion;
  shear with a mean tension above Rbt; axial force above 0.1 Rb A in beams; notable bending or shear of beams about the weak axis (limits of RafiStruct). Not
  checked: cracking, deflection, anchorage, punching, seismic detailing.
- Compared with published results (`tests/test_design_tcvn5574.py`): a column calculated with the nonlinear model of TCVN 5574:2018 (six points, within 1%), Russian examples
  to SP 52-101-2003 and SP 63.13330 with the same formulas for bending, shear and eta (within 0.5%).
- No published example with bending about both axes was found. The analysis of the sample building (`verification/sample_building`, a five-storey concrete office
  of 171 frames with loads to TCVN 2737:2023, wind and earthquake) is compared with OpenSees.

### Design report

```python
from rafistruct.design import DesignReport, member_details, summary_rows, to_html

rows = summary_rows(report)                     # one row per member
details = member_details(report, "B1")          # input data, forces and every check of one member
open("report.html", "w", encoding="utf-8").write(to_html(report))     # print it from a browser
report.definitions                              # checked combinations with their factors, "1.35 DEAD + 1.5 LIVE"
text = report.to_json()                         # DesignReport.from_json(text) reads it back
```

- Only formats the results of the check module; it has no design formula. Header: model, code, partial
  factors and other parameters in use, combinations, RafiStruct version, date and disclaimer.
- Demands, capacities and internal forces in kN, kNm, MPa; intermediate values in N, mm, MPa.
- Ratios are rounded up to 3 decimals, so a ratio above 1 is never shown as 1.000.
- A member that is "not supported" always appears with the reason and without a ratio; the largest ratio of
  the checks that could be made is given in the text of its row.
- Buckling and interaction checks apply to the whole member and show "whole member" as location. The forces
  listed with them are those at the station where the check is recorded; the values used are in the check.

## Step 17: web version (in development)

`python web/build.py` makes a folder of files (about 32 MB) that any web server can offer; there is no program on the server. The browser loads
Python (Pyodide) and RafiStruct in a Web Worker and analyses the model there. The model is not sent anywhere.

- What it does: open a sample or a model file (`.scm`), run all load and response spectrum cases, show the messages and the base reactions. No drawing, 3D
  view, member checks or report yet.
- It is the same code as the desktop program, with other versions of the libraries (`web/package-lock.json`). `web/check.mjs` runs the 317 models of
  the comparison with OpenSees in the browser, with the same limits as `tests/test_vs_opensees.py`.
- Tested with Chrome on a desktop computer only. Memory is limited to 4 GB by the browser.

## Verification

- **OpenSees** (`verification/opensees_benchmark.py`, `tests/test_vs_opensees.py`): 317 models calculated with OpenSeesPy 3.8.0 on 2026-12-29, 499,307 rows of
  results stored in `verification/reference/opensees/`, so the comparison runs without OpenSees. Largest difference, relative to the largest value of the same
  kind in the load case:

  | Models | Displacements | Internal forces |
  |---|---|---|
  | 200 random frames (inclined members, releases, rigid zones, springs, links, rigid floors, all frame loads) | 2e-6 | 1e-6 |
  | Slabs in bending, Thin and Thick, also skew and with edge beams | below 1e-6, two models 9e-5 | below 1e-6, two models 0.25% |
  | Five-storey concrete building: static cases, 15 periods, response spectrum | below 1e-6 | below 1e-6 |
  | Frames: periods, mass ratios, response spectrum with CQC and SRSS | below 1e-6 | below 1e-6 |
  | Joint constraints of every type, 28 models | below 1e-6 | below 1e-6 |
  | Members whose section varies: linear, P-Delta | 1e-5, 0.05% | 1.2e-5, 0.07% |
  | Raft on area springs; basement wall and tank under soil and water | below 0.01%; 0.06% | bending below 1e-6; 1.1%, membrane 11%; 8% |
  | Gap, hook and multilinear links, tension-only braces | below 1e-6 | below 1e-6 |
  | P-Delta, one element per member against sixteen | 0.7% | 0.2% |
  | Large displacements, 4 to 8 elements | 0.3% | moments 0.2% |
  | Wall in 4 x 6 to 32 x 48 elements | Thin 1.5% to 0.16%, Thick 3.9% to 0.19% | membrane 1.3% to 4.1% |
  | Slab on columns with a wall, finest mesh (16 x 16) | Thin 0.4%, Thick 0.9% | bending moments of the slab 0.4% and 0.5%, forces of the frames 2.2%, membrane 14% and 5% |

  Causes, coarse meshes and what OpenSees does not cover: `verification/reference/opensees/README.md`.
- `tests/test_frames.py`: against analytical solutions.
- `tests/test_vs_pynite.py`: displacements and reactions against [PyNite](https://github.com/JWock82/Pynite)
  (MIT licence) on a plane frame and two 3D building frames with braces and random loads.
  Error below one part per million.
- Mutation testing with mutmut on `element.py`, `analysis.py`, `shell.py` and `design/`: 92.4% of
  3,334 mutants killed; every survivor is listed with its reason in `verification/mutation/README.md`.
  `design/ec3.py`: 95.5% of 2,922 mutants killed.
- `tests/test_design_ec3.py`: EC3 checks against SCI P364 worked examples 2, 5, 9, 11 and 12, the SCI
  P363 Blue Book resistance tables (Npl, Mc, MN, Vc and the class 2/3 limits under axial force),
  SOFiSTiK benchmark DCE-EN13 and a published 406x178x74 UKB for high shear: all within 1%.
- `tests/test_design_ec3_buckling.py`: member buckling against SCI P364 worked examples 3, 9 and 10,
  the SCI P363 Blue Book tables of Nb,y,Rd, Nb,z,Rd, Nb,T,Rd (2 to 14 m) and Mb,Rd for C1 = 1.0, the
  JRC report EUR 27346 "Design of Steel Buildings - Worked Examples" (2015) examples 4 to 7, and NCCI
  SN003b Table 3.1: all within 1%.
- `tests/test_design_ec3_interaction.py`: member interaction against SCI P364 worked examples 11
  and 12, SCI P374 examples 5 and 6, SCI P397 and P399 (portal frame rafters and columns) and the
  JRC report EUR 27346 examples 6 and 7: k factors, Cm and final ratios within 1% (or one unit of
  the last printed digit where the example rounds its inputs).
- `tests/test_design_report.py`: the design report of SCI P364 worked example 11 shows the published
  values; model M3 (reinforced concrete) lists every member as not supported; JSON round trip.

## Step 4: desktop interface

```
pip install -e .[gui]
python -m rafistruct.gui        # or: rafistruct-gui
```

A Ribbon with nine tabs and a File menu, and the menu bar familiar to users of structural software (File, Edit, View, Define,
Draw, Select, Assign, Analyze, Display, Design); the buttons used most in the title bar (Windows; else in a row under it); two view windows (3D and plan / elevation); a drawing toolbar on the left. The arrow after the buttons shows or hides each part.

- User guide in the program: Help > User Guide (F1), text in `src/rafistruct/gui/guide/guide.md`.
- The program starts with File > New Model (Cancel leaves an empty grid), or with the model file it is given.
- New model from a template: blank grid, continuous beam, plane frame, 3D frame (optionally with meshed slabs), plane
  truss (Pratt, Howe, Warren, triangular roof).
- Define grid, materials, frame sections (rectangular, circular, I-section with root radius, pipe, box, channel, tee, angle,
  general), shell
  sections, load cases (self-weight multiplier), linear and envelope combinations.
- Data for the member checks: strengths fy, fu, fc, fyr, fyw in Define > Materials (model units, for example
  355000 kN/m² for S355), the design basis of each combination (EN 1990 or ASCE 7; default not for design),
  and Assign > Frame > Design Data (K factors, unbraced lengths, C1, Cb, restraints). New models declare
  the units kN-m; a file without declared units stays undeclared.
- Draw frames and shells by clicking nodes / grid intersections; quick draw on grid segments and cells.
  Beams are split automatically at slab mesh nodes so slabs and beams connect, and where another beam
  ends on them, whichever is drawn first. Before the analysis the interface lists nodes that lie on a frame
  without being connected to it (possible in older files) and offers to connect them. Members that
  cross without a common node stay unconnected.
- Select: click, drag a box (to the right: fully inside; to the left: crossing), select or deselect by section, material,
  member type, elevation or group; Get Previous Selection (Ctrl+J).
- Draw > Snap to (also on the Ribbon) chooses what the mouse catches: nodes and grid intersections, middles, crossings,
  perpendiculars, any point on a frame. A red circle with a name marks the point that a click takes, also the node that a click selects in Select. A node placed on a frame divides it. Draw Node takes an offset from the point
  clicked; a node that no element uses is deleted when the analysis runs. Links are drawn by clicking one or two nodes.
  With the quick drawing commands, a dragged box draws every grid segment or cell in it.
- Quick Draw Secondary Beams (by number or largest spacing, joined to the main beams) and Quick Draw Braces (X, V, inverted V) in
  grid cells; Edit > Add to Model From Template; Reshape: drag a node with the mouse.
- Edit > Edit Nodes: merge nodes closer than a distance, align nodes. Edit > Edit Frames: divide, divide at crossings, join.
  Frames are joined only if they are one member: same section, axis, angle, modifiers and design data, and no support,
  load, spring, release or other element at the common node. The reason is shown for those left.
- Select > Select Duplicates and Edit > Merge Duplicates (step 16.1): nodes at one place and elements on one another. The list
  shows what stays and what differs; lines with a difference are not ticked.
- Edit > Copy Assigns, Paste Assigns: sections, releases, factors, springs, loads, design data and groups of one object, for others.
- Edit > Change Labels: numbers by place or typed labels; loads, groups, rigid floors and design data follow.
- Define > Named Property Sets: factors of frames and shells and frame end releases under a name (`Model.set_property_set`). Frames and
  shells hold the values; the sets do not act in the analysis and are not in the .s2k export.
- View: Previous Zoom; named views stored in the model file; Set Limits (show only what lies in a box); Show Bounding Plane; Measure
  (distance, angle, area).
- View > Show Floating Property Window (step 16.6): shows and changes section, material, angle, releases, restraints and link property of
  the selected objects. Help > Contents and Index with an index; F1 in a dialog opens its chapter. Options > Show Tool Tips In Forms.
- Edit > Interactive Database Editing (step 16.4): nodes, frames, shells, frame sections, materials, nodal loads and frame loads as
  tables, with copy and paste to and from Excel. The whole table is checked on a copy of the model first: one wrong row and nothing
  changes; otherwise the changes are listed before they are made. The decimal separator is chosen, and thousands separators are refused.
- View: zoom to a box (F2), zoom steps (Shift+F2, Shift+F3), grid on / off (Ctrl+D; a hidden grid does not catch the mouse),
  Show Selection Only (Ctrl+Shift+J), Remove Selection from View, Show All (Ctrl+Shift+A). These act on the active window;
  hidden objects stay in the model and in the analysis, and the title says "Part of the model".
- Display > Assigned to the Model writes modifiers, tension / compression limits and springs on the objects.
- Display > Assigned Loads (step 16.11) shows one type of load or all, with a value on every shell, arrow lengths that follow the load, contours of shell loads
  and the outline of line loads. Loads of the same kind and direction on one object are drawn as their sum.
- Assign: restraints, springs, sections, end releases, local axis angle (frames and shells), joint loads, frame loads
  (distributed, point), shell loads. Add to / replace / delete existing loads.
- File: Open Recent (10 files), Save View as Picture (PNG) and Copy View as Picture (Ctrl+Shift+C).
- Automatic save: unsaved changes are kept every 2 minutes in `rafistruct/recovery` of the home folder (environment variable
  `RAFISTRUCT_RECOVERY` changes it) and offered at the next start if the program did not close normally. Your own file
  changes only when you save. A model file of a newer version is refused with a message; older files open.
- Edit: undo / redo, delete, divide frames, mesh shells (number of elements or largest size), extrude nodes into frames and
  frames into shells.
- Draw > Rectangular Shell (two opposite corners) and Polygon Shell (click the corners, close with a right click or on the
  first corner). Shells that share an edge must be divided equally along it: the interface warns when they are not.
- Buildings: Assign > Joint > Joint Constraints, Assign > Frame > End Length Offsets, Assign > Shell > Property Modifiers,
  Assign > Frame Loads > Slab Load to Beams (select the beams, untick openings).
- Edit: Move (Ctrl+M), Cut / Copy / Paste (Ctrl+X, C, V), Replicate (Ctrl+R: linear, radial about a vertical axis, mirror)
  and Node Coordinates. Copies keep sections, releases, modifiers, supports, springs, loads and design data; a copied
  node that falls on an existing node joins it and that node keeps its own supports, springs and loads; objects
  already there are skipped. Moved objects stay attached, so unselected members connected to them change length; a node
  moved onto another joins it and the supports, springs and loads of both are kept. Copies join no group.
- Run the analysis (F5), deformed shape (F6, animated with Shift+F6), frame force and stress diagrams (F8), shell force and stress contours (F9),
  reactions, assigned loads. Right-click an object for detailed information and diagrams.
- Design menu: choose EN 1993-1-1, AISC 360-22, TCVN 5575:2024, EN 1992-1-1, ACI 318-19 or TCVN 5574:2018 and the national parameters, check the selected frames or
  all, see the frames coloured by utilisation ratio, a summary table, every check of a member (right
  click) and save the report (HTML or JSON). "Not supported" (N/S) members are dark grey, never the colour of a
  pass. In 3D frames with rigid joints almost every member has some torsion, which the steel checks
  include. Each frame object is one member: give the unbraced lengths of divided beams.
- Concrete: Define > Frame Sections, Reinforcement (typed in mm; areas also as bars, "3D20"); Design > Reinforcement Table with needed and
  given steel; interaction diagrams N-M3, N-M2, M2-M3 of a column in the right-click window. A member without given steel is purple.
- Stresses (`rafistruct/stresses.py`, for display only, the member checks do not use them): frames with the formulas of the CSI technical note
  S-TN-FRA-001, shells F / t ± 6 M / t² at the faces. Checked against closed forms
  and statics (`tests/test_stresses.py`). Angles have S11 only.
- Select by name in the status bar: `12, 15-20, B*`, Enter; Ctrl+Enter also zooms. View > Rotate 3D View turns the model with the left button.
- Input / result tables (Ctrl+T), filter, copy, Excel export, printing.
- Esc stops the current drawing command; with no command active, Esc or Ctrl+Q clears the selection. Labels show
  the units of the model.
- Frame property modifiers (Assign > Frame > Property Modifiers) and support settlements (Assign > Joint Loads > Support
  Settlement), also listed in the tables and in the right-click window. Settlements are drawn with the assigned loads.
- Released frame ends are marked on the model; local axes (1 red, 2 green, 3 blue) in View > Set Display Options.
- `rafistruct-gui --smoke-test <model>` starts the interface, runs the model, draws every view, checks that the reactions
  balance the loads and ends with exit code 0, or 1 with the reason.
- Saving replaces the old file only after the new one is completely written.
- Mouse: wheel to zoom, hold the middle button to pan, hold the right button (or Shift + middle button) to rotate in 3D.

`.scm` model files are JSON (model + grid); JSON files saved with `Model.save` open as well.
Model files saved by older versions open unchanged; `python tools/migrate_json.py <file>` renames
the old default names (for example load case `TT` to `DEAD`) and writes a new file next to it.
