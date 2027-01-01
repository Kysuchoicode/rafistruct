# RafiStruct User Guide

RafiStruct analyses frames, trusses, slabs and walls. This guide describes the desktop program. Commands are named by their place in
the menu bar, for example **Analyze > Run Analysis**. The same commands are in the Ribbon, see chapter 2.

A qualified engineer must check every result independently before it is used for a real structure.

## 1. First model in five minutes

1. The program starts with the window **New Model**; later it is **File > New Model** (Ctrl+N). Choose "2D plane frame", 2 bays of 6 m, 2 storeys of 3.6 m, and the units KN, m, C. Create.
2. Select the beams: click them, or drag a box around them.
3. **Assign > Frame Loads > Frame Distributed Loads**. Choose the load case LIVE, direction Gravity, value 10. OK.
4. **Define > Load Combinations**. Add a combination, for example 1.35 DEAD + 1.5 LIVE.
5. **Analyze > Run Analysis** (F5), then Run Now.
6. **Display > Frame Forces/Stresses** (F8). Choose the combination and M3. Move the mouse over a diagram to read its value.
7. **File > Save** (Ctrl+S).

The load case DEAD has a self-weight factor of 1, so the weight of the members is included without any input.

## 2. The window

- **Views.** Two views show the same model. Click a view to make it active: the View and Display commands act on the
  active view. **View > Two View Windows** shows one or two.
- **Model tree**, at the left: the project, the properties, the elements, the groups and the loads. Double-click an entry to
  edit it, or to select the elements it stands for. **View > Show Model Tree** hides it.
- **Messages**, at the bottom, after a check or an analysis. Click a message to select its elements.
- **Properties**, at the right, after **View > Show Floating Property Window**: see below.
- **Help.** F1 opens this guide. In a window with settings it opens the chapter of that window. The tab *Index* lists the commands and other
  words in alphabetical order. Rest the mouse on a field to read what it means; **Options > Show Tool Tips In Forms** switches this off.
- **Status bar**, at the bottom right: a field that selects by name (see chapter 4), number of selected objects, position of the mouse, size of the model, state of the
  analysis, and the units.

### Title bar, menu bar and Ribbon

- **Title bar**: Save, Undo, Redo and the buttons used most. The small arrow after the last button opens a list of ticks: show or hide the
  menu bar, these buttons, the draw toolbar at the left and the Ribbon, and choose each button. The choice is kept for the next start.
- **Menu bar**: every command, with its shortcut.
- **Ribbon**: the same commands as buttons, in a File menu and nine tabs. Ctrl+F1 or a double-click on a tab leaves only the tabs; a click
  on a tab then opens it for one command. While the menu bar is hidden, Alt and a letter open a tab: F File, H Home, D Define, W Draw,
  A Assign, L Loads, N Analyze, P Display, G Design, V View. In a narrow window the groups at the right become one button with a menu.

| Menu | Place in the Ribbon |
|---|---|
| File, Options, Help | File button |
| Edit, Select, Assign to Group | Home |
| Define, Draw, Analyze, Display | tab of the same name |
| Assign, properties and supports | Assign |
| Assign, loads and joint pattern values | Loads |
| Design, and the design data of frames | Design |
| Add to Model From Template | Draw |
| Report Setup, Create Report | File button and Design |
| View | View; the commands that show or hide a selection also in Home |
| Save View as Picture, Copy View as Picture | View |

### Property window

**View > Show Floating Property Window** shows what the selected objects have and changes it directly: restraints of nodes; section, material,
angle and end releases of frames; section and material of shells; property and angle of links. Every change is one step of Undo. Drag the
title of the window to use it away from the edge.

- With several objects selected a change goes to all of them. Where they differ the field is empty or half ticked, and stays as it is
  until you give a value.
- The material belongs to the section. If objects that are not selected use the section too, the program asks: change the section for all of
  them, or give the selected ones a new section.
- For a section that varies along the frame change the material in **Define > Frame Sections**.

### Mouse and keys

| Action | Effect |
|---|---|
| Left click | Select or deselect a node, frame, shell or link |
| Left drag to the right | Select what is fully inside the box |
| Left drag to the left | Also select what crosses the box |
| Right click | Properties, loads and results of the object |
| Wheel | Zoom |
| Hold the middle button | Pan |
| Hold the right button and drag | Rotate the 3D view (also Shift + middle button). **View > Rotate 3D View** does it with the left button and keeps Z upright; Esc ends it |
| Esc | Stop the drawing command; with no command active, clear the selection |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+A, Ctrl+Q, Ctrl+J | Select all, clear the selection, get the previous selection |
| F2, Shift+F2, Shift+F3, Ctrl+E | Zoom to a box, zoom in, zoom out, zoom all |
| PgUp, PgDown | Next or previous level of a plan or elevation |

## 3. Units

The units are shown at the bottom right. Click them to choose another of the 16 systems: the **whole model is converted**, input
and results always use the same units, and the results are computed again. Undo returns to the units before.

In **File > New Model** you choose the units of the new model, and can keep them for all new models.

Moduli and strengths are in force per area of the model units. In KN, m, C the modulus of steel is 2.1e8 (kN/m²) and the
strength of S355 is 355000. Temperatures are in °C or °F, as the units say.

A file that does not say its units shows "not declared". Declare them once with a click on the units; no number is
converted then.

## 4. Geometry

### Grid

**Define > Grid** sets the grid lines along X, Y and Z. Z points up. The grid only helps to draw. Ctrl+D hides it.

### Drawing

| Command | Use |
|---|---|
| **Draw > Draw Node** | A single node; on a frame it divides the frame |
| **Draw > Draw Frame** | Click the two ends; continue with the next frame |
| **Draw > Quick Draw Frame on Grid** | Click a grid segment, or drag a box around several |
| **Draw > Draw 4-Point Shell** | Click the four corners in order |
| **Draw > Draw Rectangular Shell** | Click two opposite corners |
| **Draw > Draw Polygon Shell** | Click the corners, close with a right click or on the first corner |
| **Draw > Quick Draw Shell in Grid Cell** | Click a grid cell, or drag a box around several |
| **Draw > Quick Draw Secondary Beams** | In plan: click a grid cell, or drag a box around several |
| **Draw > Quick Draw Braces** | In elevation: click a grid cell, or drag a box around several |
| **Draw > Draw One-Joint Link**, **Draw > Draw Two-Joint Link** | Links to the ground or between two nodes |

While you draw, a window at the right holds the section and the divisions. **Draw > Snap to** chooses what the mouse
catches; **Fine Grid** catches points at a fixed distance in plans and elevations. A red circle with a name marks the point that a click will take; in **Select** it marks the node that a click selects. Right click or Esc ends the current line.

A frame that ends on another frame divides it, so that they are connected. Frames that only cross are **not** connected:
use **Edit > Edit Frames > Divide Selected Frames at Crossings**.

**Secondary beams** are set in the window at the right: their number in each cell or their largest spacing, their direction, and whether
their ends are pinned. They divide the main beams on the edges of the cell, so that both are connected. **Braces** are X, V or inverted V.
The two braces of an X are not connected where they cross; those of a V meet at the middle of the lower edge, those of an inverted V at
the middle of the upper edge. The status bar names ends that meet no other element and no support: a V in the lowest storey needs a support
or a beam at its foot.

### Templates in the open model

**Edit > Add to Model From Template** adds a space frame, a plane frame, a continuous beam or a truss to the open model, with sections of
the model, at a place and an angle that you give. Where its base meets a node or a frame of the model it is connected and gets no support.
Trusses get chords that run through and a pinned web. A plane frame or truss in a 3D model needs members that hold it sideways.

### Reshape

**Draw > Reshape**: drag a node with the left button; the elements at it follow. The node can be dropped where drawing also catches points
(**Draw > Snap to**). On another node it joins that node. Esc before you let go leaves it where it was.

### Selecting by name

Choose Node, Frame, Shell or Link in the status bar, type the names and press Enter: they are added to the selection. Ctrl+Enter also zooms
to them. Separate names with commas or spaces; `15-20` is a range and `B*` means every name that starts with B. A number alone finds the
name that ends with it, so 5 finds F5. Names that are not in the model are listed at the bottom left.

### Editing

- **Edit > Move** (Ctrl+M), **Edit > Copy** and **Edit > Paste** (Ctrl+C, Ctrl+V), **Edit > Replicate** (Ctrl+R: along a line, around an
  axis, mirrored). Copies keep their sections, supports, loads and design data.
- **Edit > Extrude**: nodes become frames, frames become shells.
- **Edit > Edit Nodes**: merge nodes, align nodes. **Edit > Edit Frames**: divide, join.
- **Edit > Merge Duplicates**: nodes at one place and elements on one another, of the selection or of the whole model. The list shows what
  stays and what is not the same (section, loads and so on); those lines are not ticked. An element that stays keeps its own loads. A node
  that stays also gets the supports, springs and loads of the others. **Select > Select Duplicates** shows them without a change.
- **Edit > Copy Assigns** takes what is assigned to one selected object: section, releases, factors, springs, loads, design data, groups.
  **Edit > Paste Assigns** gives what you tick to the selected objects of the same kind.
- **Edit > Change Labels**: number nodes or elements by their place, or type new labels. Loads, groups and design data follow.
- **Edit > Mesh Selected Shells**: by number or by largest size. Shells that share an edge must be divided equally along it.

### Editing in tables

**Edit > Interactive Database Editing** shows nodes, frames, shells, frame sections, materials, nodal loads and loads on frames as tables
in which you can type. The other tables of **Display > Data Tables** are for reading only.

1. Choose the table and the decimal separator of your Excel.
2. Type in the cells, or press *Copy Table*, paste into Excel, edit there, copy the table with its header and press *Paste Whole Table*.
   Ctrl+C and Ctrl+V copy and paste single cells and blocks.
3. *Check* reads the whole table. Every wrong cell is red and named below the table; click a line to go to it.
4. *Apply* checks again and lists what would change in the model, deletions in bold. The model changes only when you confirm. One wrong row
   is enough and nothing changes at all. One Undo takes everything back.

- The name in the first column says which object a row is. A new name makes an object. A missing row deletes the object with its loads and
  design data; what is still used, for example a node of a frame, cannot be deleted. **When you paste a whole table, paste all of its rows.**
- When only the name of a row is new, the object gets that name and keeps its loads. To number many objects again use
  **Edit > Change Labels**.
- In the load tables every row is one load. Two equal rows are two loads and add up.
- Numbers have no separator of thousands: 1,234 is refused when the decimal separator is the point, because it can mean two things.
- Excel shows fewer digits than the model has. A number that agrees with the model in all the digits written (6 or more) keeps the exact value.
- The header has the units. A table copied before the units of the model were changed is refused.
- Excel can turn a name such as 1-2 into a date: format the column as text first.
- For a section with a shape give the dimensions; the area and the other properties follow. Sections of the library keep their values.
  Reinforcement, property modifiers and design data are not in the tables and stay as they are.
- New nodes on a frame divide it, as when you draw them. A new node needs an element before the analysis, which deletes single nodes.

Points closer than the *merge tolerance* are the same node. **Options > Dimensions/Tolerances** changes it.

### Views

- **View > Previous Zoom** goes back to the view before the last zoom, up to 30 steps.
- **View > Show Named View** saves the view of the active window under a name and shows it again: direction, zoom, plane, limits and
  display options. The views are part of the model file. Undo does not change them.
- **View > Set Limits** shows only the objects that lie completely inside a box; the others cannot be selected in that window.
  **View > Show All** ends the limits. The analysis always uses the whole model.
- **View > Show Bounding Plane** shows in the 3D view where the plan or elevation of the other window lies.
- **View > Measure**: click points. The view shows the last distance with its parts along X, Y and Z, and from three points the length of
  all lines, the angle at the last corner and the area enclosed. Right click starts again, Esc ends.

## 5. Materials and sections

**Define > Materials**: modulus E, Poisson's ratio, weight per volume, mass per volume (only for periods and the earthquake; empty: weight / g), thermal expansion, and the strengths for the design checks. Choose a *steel grade* to take
fy from the tables of TCVN 5575:2024, by the thickness of each part.

**Define > Frame Sections**: Add New gives these shapes.

| Shape | Analysis | Design checks |
|---|---|---|
| Rectangle | yes | concrete, with a reinforcement layout, see chapter 11 |
| Circle | yes | no |
| I-section, also from the section library | yes | yes, if doubly symmetric |
| Pipe, box, channel, tee, angle | yes | **not supported** |
| General (you give A, I, J ...) | yes | no |
| Nonprismatic (varies along the frame) | yes | stability to EN 1993-1-1 and AISC 360, see below |

The pipe, box, channel, tee and angle have sharp corners and no root radii. The torsion constant J of the channel, tee and angle is the sum of s t³/3 of
the plates, without the ends and junctions, so their angle of twist can be a few percent off. Use a pipe or a box for a member that carries torsion directly.
The shear force of a channel acts through its shear centre: a load at the centroid also twists the member, and T in the
results is the torque about the shear centre. A channel cannot be used with large displacements or with a torsion release.
Files saved before this was added open with a message, because the results of their channels change.

Axes 2 and 3 of an angle stay parallel to its legs, and M2 and M3 are about these axes. The analysis includes the product
of inertia I23, so an angle that is loaded along one leg also deflects sideways, and a strut buckles about its weakest axis. The section
window shows Imax, Imin and the direction of the axis of Imax. A General section can have an I23 too. With I23,
end offsets together with a release of only one of M2 and M3, and sections that vary along the frame, are not possible. A mirrored copy
of an angle gets a new section, "..._mirrored", drawn as a rectangle.
Files saved before this was added open with a message, because the results of angles that bend change.

One effect is **not** included:

- A tee or angle that is not loaded through its shear centre also twists. Enter that torque as a load if it matters.

**Sections that vary along the frame** (tapered rafters, haunches): first define the sections at the ends, then **Define > Frame Sections**,
*Add Nonprismatic*. Give one row for each segment from end i to end j: start section, end section, length, and how EI33 and EI22 vary. An
absolute length is in the length unit of the model; relative lengths share the rest of the frame. The section can then be assigned to frames
of different length. For an I-section of varying depth choose Parabolic for EI33 and Linear for EI22.

- The analysis is exact for these laws; one frame for each member is enough. The axis of the frame stays at the centroid.
- P-Delta cases take the real shape of the bent member into account. The axial force is the mean one of each frame, as for other frames:
  divide a member whose axial force changes a lot along it.
- Not possible, with a clear message: large displacements, end offsets, channels, angles.
- Steel design checks the resistance at each station with the section there. **EN 1993-1-1** also checks the stability of the member
  ("member stability") with the general method, 6.3.4. The National Annex may limit the use of this method: check yours.
  - Model the member between its supports as one frame with several segments. A frame that only goes on in the next one is N/S.
  - The points braced out of the plane come from the unbraced lengths in the design data and must divide the member into equal parts (0.25 for four
    parts). *l_ltb* is the distance between points where the member **cannot twist**: a purlin on one flange alone does not do that.
  - Loads are taken at the centroid. A load on the top flange of a member that can twist is less favourable, and this is not covered.
  - N/S: class 4 sections (common in the thin webs of prefabricated frames), bending about the minor axis, torsion, cantilevers, a jump of
    the depth. For a member with hardly any bending the result is clearly on the safe side.
- **AISC 360** checks it with AISC Design Guide 25, 2nd edition ("member stability"), welded sections with thin webs included. The notes above on the
  model, on *l_ltb* and on the loads are valid too, but the braces are counted from end i and the last part may be shorter, as for uniform members.
  - Run the design combinations as P-Delta cases: the check does not amplify the moments.
  - N/S: taper above 15 degrees, bf/2tf above 18, flange thinner than the web or narrower than 1/7 of the web depth, h/tw above 0.40 E/Fy or 260,
    torsion, cantilevers, a jump of the depth, bending about the minor axis with thin flanges.
- **TCVN 5575** does not check buckling of such a member here: it is always shown as N/S, never as passed. Check its stability in another way.
- Dividing such a frame gives every part its own section, so that the shape stays.

**Define > Shell Sections**: thickness and type. *Thin* is right for ordinary slabs and walls. *Thick* adds the shear deformation. Do
not use the transverse shear V of a Thick slab next to a simply supported edge: on ordinary meshes it is not reliable there.

### Local axes

Frames and shells have local axes: 1 red, 2 green, 3 blue. **View > Set Display Options** shows them. Axis 1 of a
frame goes from end i to end j. Axis 2 of a beam points up; axis 2 of a column points along +X. **Assign > Frame > Local Axis
Angle** turns axes 2 and 3 about axis 1.

Axis 3 of a shell is perpendicular to it, on the side from which its nodes go around counterclockwise. Axis 1 is horizontal; for a horizontal
shell whose axis 3 points up it points along +X. **Assign > Shell > Local Axis Angle** turns axes 1 and 2 about axis 3, counterclockwise when axis 3 points to you.
The forces F11, F22, F12, M11, M22, M12, V13, V23 and loads along axes 1 and 2 follow the angle: at 90 degrees M11 and M22 change places.
Axis 3 does not turn, so loads along axis 3 and surface pressures keep their direction.

## 6. Supports and connections

Select objects first, then use **Assign**.

- **Assign > Joint > Joint Restraints**, **Assign > Joint > Joint Springs**.
- Links: define the behaviour in **Define > Link/Support Properties** (spring, gap, hook, curve), then draw them or use **Assign > Joint >
  One-Joint Links (Supports)**.
- **Assign > Joint > Joint Constraints**: rigid floors and other constraints between nodes, see *Joint constraints* below.
- **Assign > Frame > Frame End Releases**: hinges. Do not release both ends for torsion.
- **Assign > Frame > End Length Offsets**: the part of a beam inside a column, given or taken from the sections.
- **Assign > Frame > Property Modifiers**, **Assign > Shell > Property Modifiers**: factors on the stiffness, for example for cracked
  concrete. **Define > Named Property Sets** keeps such factors, and end releases, under a name; the Assign dialogs fill them in. Frames
  and shells hold the values, not the name: when you change a set, the program asks whether the objects with the former values change too.
- **Assign > Frame > Connect to Wall**: a beam that frames into a wall in its plane is almost pinned without this.

### Joint constraints

A constraint makes nodes move together, without an element between them.

| Type | What the nodes do together |
|---|---|
| Body | Move as one rigid body. For floors with steps or slopes and eccentric connections |
| Diaphragm | Move in their plane as one rigid plate. For floors |
| Plate | Stay in one flat plane, free to move in it |
| Rod | Move along the axis by the same distance |
| Beam | Stay on a straight line, free along it and in twist |
| Equal, Local | Have the same chosen displacements and rotations |
| Weld | Nodes closer than the tolerance become rigid bodies, group by group |
| Line | Three nodes on a line: the one in the middle follows the other two |

- For floors, use **Assign > Joint > Joint Constraints** and *One rigid floor per elevation*. Nothing has to be defined before.
- For the other types, make the constraint in **Define > Joint Constraints**, select the nodes, and put them in it with
  **Assign > Joint > Joint Constraints**. The same window takes nodes out again.
- A Diaphragm may hold nodes at different elevations. It then moves horizontal forces from one elevation to the other without
  the moment force x height, so the overturning moment at the supports is wrong. The program warns with the largest height. Use one
  rigid floor per elevation, or a Body. The same warning comes for the other types where it applies.
- Only a Diaphragm about Z with all its nodes at one elevation counts as a rigid floor for storey drifts and accidental torsion.
- A node with a support cannot be in a constraint that holds the same direction, and two constraints cannot hold the same direction of
  one node. An exception are the two outer nodes of a Line. The program names the node.
- Constraints are not available with large displacements.
- **Assign > Frame > Tension/Compression Limits**: for example a cable or a brace that only takes tension. It acts in nonlinear cases
  only.

## 7. Loads

**Define > Load Cases**: name, self-weight factor and type. The self weight acts down (-Z).

- *Linear*: results of linear cases can be combined.
- *Nonlinear static*: gaps, hooks, tension or compression limits, P-Delta or large displacements. It can continue from the end of another
  nonlinear case. Do not add the results of nonlinear cases with factors: put all loads into one case.

Loads act along *Gravity* (down, with a **positive** value), the global axes X, Y, Z (down is a **negative** Z value) or the local
axes 1, 2, 3.

- **Assign > Joint Loads > Joint Loads**, **Assign > Joint Loads > Support Settlement**.
- **Assign > Frame Loads > Frame Distributed Loads** (also with another value at the end), **Assign > Frame Loads > Frame Point Loads**.
- **Assign > Frame Loads > Slab Load to Beams**: a load per area is carried to the beams around it, one-way or two-way. The result is
  ordinary distributed loads: they do not follow later changes of the slab.
- **Assign > Shell Loads > Shell Uniform Loads**, and temperature loads for frames and shells.
- **Assign > Shell Loads > Shell Surface Pressure**: a pressure on the top (+3) or bottom (-3) face, uniform or varying.

**Pressure of soil and water.** A *joint pattern* is a value at every node that multiplies a pressure:

1. **Define > Joint Patterns**: add a name, for example WATER.
2. Select the nodes of the wall, then **Assign > Joint > Joint Pattern Values**. For water, give the level of the surface and the
   increase per depth (10 kN/m² per m). For soil, the increase is the earth pressure coefficient times the unit weight. The
   program does not calculate the coefficient. The value at a node is A X + B Y + C Z + D.
3. Select the shells, then **Assign > Shell Loads > Shell Surface Pressure** with the value 1 and the pattern. Check the arrows and
   the values at the corners.

The pressure varies linearly between the nodes, so the mesh should have a line at the surface of the water; the program tells you
which shells the surface crosses. The values belong to the nodes: they do not change when you move or copy the nodes.

A temperature can follow a joint pattern too, for example a tank wall that is warmer at the top: choose the pattern in the window of the
temperature loads. It multiplies the uniform change and the gradients.

**Define > Load Combinations**: linear, or envelope (largest and smallest). For a design check, give the *design basis*: EN 1990 for
EN 1993, ASCE 7 for AISC 360, TCVN 2737 for TCVN 5575.

The button for the TCVN 2737:2023 combinations in this window creates them: give each load case its type, its factor γf and, for loads
that cannot act together, a group; then the importance factor γn.

The buttons **EN 1990** and **ASCE 7-16** do the same for these codes. *Usual loads* fills in the type and the factors.

- EN 1990: expression (6.10), or the less favourable of (6.10a) and (6.10b), and the serviceability combinations. γ, ξ and ψ are the
  recommended values: change them where your National Annex gives others.
- ASCE 7-16: strength combinations 1 to 5 of 2.3.1. Give the live load the factor 0.5 only where Exception 1 allows it. The wind load is the
  one at strength level.
- Not covered in both: earthquake, accidental loads, foundations. EN 1990 also without equilibrium (EQU), ASCE 7 without soil, fluids, flood, ice
  and self-straining loads. You enter these combinations by hand.

### Showing the loads

**Display > Assigned Loads** draws the loads of a case. The window stays open next to the model; Apply shows the settings in the active view.

- **Load type**: all loads, or one type of the joints, frames or shells. Types that the case does not have are grey.
- **Arrows** are as long as the load is large. The largest load of its kind in the case has the longest arrow: joint forces, point loads on
  frames, loads per length and loads per area each have their own scale. Arrows below 2% of the longest one are left out; their values
  are still written.
- **Values**: every shell has its own value. A pressure that follows a joint pattern has its value at the centre of the shell, or at the
  corners with *At the Corners of Shells*. A trapezoidal load on a frame has a value at each end. Values that would cover others are left out:
  zoom in to see them.
- **Contours** colour the shells by one uniform load, pressure or temperature, for one direction or one face.
- Loads of the same kind and direction on one object are added, because they act together. Z and Gravity are one direction.

The lower right corner gives the smallest and the largest value in the window, with the unit.

## 8. Analysis

1. **Analyze > Set Analysis Options**: the structure type.
2. **Analyze > Check Model**: fills the message list. It also names frames and shells that are drawn twice on the same nodes, and
   nodes at the same place that are not connected, and values that no real structure has: a Poisson's ratio above 0.5, an I-section with
   plates thicker than the section, a shell without thickness. The analysis does not run with such values.
3. **Analyze > Run Analysis** (F5): choose the load cases, then Run Now. The table shows the status of each case. The status bar
   then says how well the reactions equal the loads; a difference above 1e-9 of the loads (nonlinear cases: above their tolerance) is
   listed as a warning.
4. **Analyze > Show Last Run Details**: time, number of equations, status and equilibrium of each case, messages. They are saved with the
   model. **Analyze > Show Input/Log Files** shows the input data and this log as text, to copy or save.

| Structure type | Active degrees of freedom |
|---|---|
| Space frame | all |
| Plane frame (XZ) | UX, UZ, RY |
| Plane grid (XY) | UZ, RX, RY |
| Space truss | UX, UY, UZ |
| Plane truss (XZ) | UX, UZ |

The other degrees of freedom are zero at **every** node, and loads along them do nothing: the message list then has a warning. In the
truss types the members can still bend between the nodes, unless their end moments are released, as in the truss template.

A combination has results only if all its load cases were run.

### The model is locked after the analysis

The lock protects the results. When you change the model, the program asks first; after Yes the results are deleted.
**Analyze > Lock Model** does the same by hand.

### Messages

| Message | What to do |
|---|---|
| Node lies on frame but is not connected | Choose Connect when the program asks |
| Node lies on an edge of shell but is not connected | Mesh the two shells with the same divisions |
| End of frame is almost pinned to a wall | Choose Connect, unless it is a hinge |
| The structure is unstable at node ... | A support is missing, or there are too many releases at the node |
| The structure is a mechanism ... (warning) | It can move, but these loads do not push it that way: a support or a brace is missing, or there are too many releases. Members are not checked with these results |
| ... above the critical load (warning) | The structure buckles before it carries this load. The displacements and forces are no basis for design. Make it stiffer or lighter loaded |
| Load case: loads along ... do nothing | The structure type is wrong for this load |

**Analyze > Show Messages** opens the list again.

### Earthquake

1. **Define > Mass Source and Modes**: what is a mass (the weight of the elements, joint masses, load cases with a factor) and how many
   modes to calculate. **Assign > Joint > Joint Masses** adds masses to nodes, for example of a machine.
2. **Define > Response Spectra**: the horizontal design spectrum of TCVN 9386-1:2025 or EN 1998-1:2004 (ag / g with the importance factor, ground type,
   behaviour factor q; for EN 1998-1 also own values of S, TB, TC, TD from the National Annex), the design response spectrum of ASCE 7-16
   (SDS, SD1, TL), or a table of periods and accelerations. The ASCE spectrum is not divided by R / Ie: give Ie / R as the factor of the
   spectrum in the response spectrum case. The program does not scale the results to the base shear of ASCE 7-16 12.8.
3. **Define > Response Spectrum Cases**: a spectrum for each direction, the combination of the modes (CQC or SRSS) and of the directions, and
   the accidental eccentricity. The eccentricity needs rigid floors (**Assign > Joint > Joint Constraints**).
4. **Define > Load Combinations**: add the case to static cases. The result is a largest and a smallest value.
5. After the run, **Display > Data Tables** has the table *Modes and mass ratios*: the sums must reach 0.9 in the directions of the earthquake,
   or the message list has a warning; then calculate more modes. **Display > Deformed Shape** shows the shape of each mode.
6. The table *Storey drifts* checks every storey to TCVN 9386-1:2025 4.4.3.2. Set in the response spectrum case: the displacement factor qd
   (empty: q of the spectrum), nu (0.5 for the consequence classes C1 and C2, 0.4 for C3) and the kind of the non-structural elements. A storey
   lies between two rigid floors, so give every floor one. A level without a rigid floor is not checked: the table and the message list name it, and a storey that goes
   past it is "not supported" unless it is already above the limit. EN 1998-1 has the same rules. Drifts to ASCE 7-16 are "not supported".
7. The table *Storey P-Delta sensitivity* gives theta (4.4.2.2) for each combination of gravity loads with an earthquake. Up to 0.1 nothing
   is needed. From 0.1 to 0.2 multiply the earthquake effects by the factor in the note, for example in the factor of the case in the
   combination; the program does not do it for you. Above 0.3 the structure is not allowed.

Results of an earthquake have no sign, so there is no deformed shape of such a case. The program does **not** check members for
combinations with an earthquake (the design check says "not supported"), nor regularity, the choice of q or the detailing.

## 9. Results

- **Display > Deformed Shape** (F6), **Display > Frame Forces/Stresses** (F8), **Display > Shell Forces/Stresses** (F9), **Display > Support
  Reactions**. The first three windows stay open: *Apply* shows the settings in the view, and you can turn the model meanwhile.
- **Display > Data Tables** (Ctrl+T): all input and results, with a filter. **File > Export > Export Tables to Excel**.
- **File > Print View** (Ctrl+P): the active view, on a white page, to a printer or a PDF file. **File > Print Tables** (Ctrl+Shift+T): choose
  the tables and the load cases.
- **File > Page Setup**: A4 or A3, portrait or landscape, margins, title block. **File > Project Information**: the texts of the title block
  (project, client, part, names); they are saved in the model.
- **File > Save View as Picture**, **File > Copy View as Picture**.
- Right click a member: its force diagram with values along the length.

### Deformed shape

Contours of the resultant or of one displacement, with your own range if you like; *Wire Shadow* is the undeformed model. **Display > Animate
Deformed Shape** (Shift+F6) moves the shape. Choose the case *MODAL* and a mode for the shapes of the free vibration. An envelope or a
response spectrum result has no deformed shape, because its largest values do not occur together.

### Stresses

Stresses are elastic values of the whole section. **They are not a design check**: the checks of chapters 10 and
11 follow the codes. For concrete they are those of the uncracked section.

- *Frames*: S11 from P, M2 and M3; S12 and S13 from V2, V3 and T; the principal stresses SMax, SMin and the von Mises stress SVM. *Stress Max*
  and *Stress Min* are the largest and smallest of all points of the section; a number is one point, numbered from the bottom right to the top left of the section. Warping is not
  included. Angles have S11 only. A General section has only S11 at its centroid, point 0. Frames without the chosen stress
  have no diagram, and a note in the view names them.
- *Shells*: at the top (+3) or bottom (-3) face, from the forces and moments. S13 and S23 are mean values over the thickness.
- The principal and von Mises values are not available for envelopes and earthquake results.
- *Stress averaging*: *At All Joints* takes the mean of the shells that meet at a joint. Where a slab meets a wall the local axes
  differ, so use *None* or *Over Groups* there: the view has a note about it.

### Calculation report

1. **File > Project Information**: the names on the cover. **File > Page Setup**: paper, margins, title block.
2. **File > Report Setup**: the sections of the report, the load cases and combinations of the results, groups of elements, and how much
   detail of the member checks. It is saved with the model.
3. **File > Create Report**: a PDF or a Word file with a cover, a list of contents, the model, the results and the member checks.

The report has the results of the last analysis and of the last design check, which uses one code. For a building with steel and concrete make one
report after each check. *Largest and smallest value only* keeps it short; the values of one row do not act together, so take *Every load
case and combination* for the design of a footing. In Word, right click the list of contents and choose Update Field to see its page numbers.

### Signs of the frame forces

| Force | Positive when |
|---|---|
| P | tension |
| V2, M3 | shear along axis 2; M3 compresses the +2 side: the bottom of a beam is in tension |
| V3, M2 | shear along axis 3; M2 compresses the +3 side |
| T | torsion about axis 1 |

**Moment diagrams are drawn on the side in tension**, so the sagging moment of a beam is below its axis. **Options > Preferences** can turn
this off: positive moments are then drawn towards +2 (+3).

### Checks you should always make

1. The total reaction equals the total load: **Display > Data Tables**, table "Base reactions".
2. The deformed shape looks right, and the displacements have the right size.
3. A hand calculation of at least one member.
4. For slabs and walls: run again with a finer mesh. Values that change a lot, such as those at corners and point supports, are not
   ready for design.

## 10. Steel design

The steel checks take I and H sections to EN 1993-1-1, AISC 360-22 or TCVN 5575:2024.

1. **Define > Materials**: fy and fu. **Define > Load Combinations**: the design basis.
2. **Assign > Frame > Design Data**: buckling lengths and restraints. A beam made of several frames needs the unbraced length of the
   whole beam.
3. **Design > Design Settings**, then **Design > Start Design Check** for the selected frames, or all.
4. **Design > Display Design Ratios**, **Design > Design Summary Table**, **Design > Save Design Report**. Right click a frame to see every check with
   its clause.

A ratio above 1.00 fails. **N/S means "not supported": the member was not checked**, and you must check it in another way.
One run uses one code: in a building with steel and concrete, select the frames of one material, or change the code and run again.

For EN 1993-1-1 and AISC 360-22:

- **Loads are taken at the shear centre.** A load on the top flange of a beam that can twist is less favourable, and this is not covered.
- A cantilever is "not supported" for lateral-torsional buckling until you give its moment factor (C1 or Cb) and unbraced length in the design data, or mark it
  as restrained. The factors from the moment diagram are for a length that is held at both ends.

For TCVN 5575:2024:

- The checks are elastic. A web that needs stiffeners is "not supported".
- **Assign > Frame > Design Data** also holds the working condition factor γc (Table 1; 1.0 unless you change it) and the flange on
  which the loads act. The top flange is assumed, which is less favourable.
- The stability factor of a beam comes from its moment diagram and Table F.1. If the diagram does not fit the table, and for a
  cantilever, the check is "not supported" until you give ψ.
- The importance factor γn is only in the load combinations.
- Local stress under concentrated loads is not checked: provide stiffeners there, or check it by hand.

## 11. Concrete design

It checks rectangular beams and columns to EN 1992-1-1:2004+A1:2014 (up to C50/60) to ACI CODE-318-19, SI edition (fc' from 17 to
55 MPa, bars up to 550 MPa), or to TCVN 5574:2018 (B15 to B60, bars CB240-T to CB500-V).

1. **Define > Materials**: fc is the cylinder strength fck or fc', fyr the yield strength fyk or fy of the bars. Set the units of the numbers right: 30 MPa is
   30000 kN/m². For TCVN 5574 choose the concrete class and the grades of the bars and stirrups instead; fc, fyr and fyw are not used.
2. **Define > Frame Sections**, button *Reinforcement*: beam or column, bar diameter and the distance from the face to the **centre** of the bars.
   A column needs its number of bars. For a beam you can leave the areas and stirrups empty at first.
3. **Define > Load Combinations**: design basis EN 1990 for EN 1992-1-1, ASCE 7 for ACI 318-19, TCVN 2737 for TCVN 5574.
4. **Design > Design Settings**: choose the code; for EN 1992-1-1 also the values of the National Annex, for TCVN 5574 the factors γb1 and γb3 and how the steel of beams is calculated (see below). Then **Design > Start Design Check**.
5. **Design > Reinforcement Table** shows what is needed. Give the bars that you choose in the section, for example 3D20, and check again.
   Right click a column to see its interaction diagram.

| Result | Meaning |
|---|---|
| ratio | the given reinforcement was checked; above 1.00 fails |
| needs reinforcement (steel?) | the needed area was calculated, but no reinforcement was given: the member is **not** checked yet |
| N/S | not supported: the member was not checked, look at the reason |

The areas belong to the section: end i is the first quarter of each frame, end j the last quarter. Beams with other bars need another
section. For a beam drawn as several frames the ends are those of each frame.

Columns, all codes:

- The check follows the exact resistance to N, M2 and M3 together.
- Effective length = K x length, from **Assign > Frame > Design Data**. **A column that can sway needs K above 1**; the program does not find
  it, and reminds you when K is still 1. Mark a column as braced only if walls or bracing hold it.

Columns to EN 1992-1-1:

- Imperfections and the least eccentricity of 6.1(4) are added.
- A slender column needs the effective creep ratio φef (EN 1992-1-1, 5.8.4). Without it the check is N/S. The second order moment comes from the
  nominal curvature method, so do not add it a second time with P-Delta results.

Columns to ACI 318-19:

- A slender column (k lu / r above the limit of 6.2.5.1) gets magnified moments (6.6.4). For a column that is not marked as braced give the
  magnifier of the storey **δs** in the design data; without it the check is N/S. Give 1 if the moments come from a P-Delta analysis that includes
  the sway. The part δs - 1 multiplies the sum of the absolute moments of the load cases, which is on the safe side.
- βdns is the sustained share of the axial force. Without it 1.0 is used, on the safe side.
- The beams of a sway frame need the magnified moments too (6.6.4.6.3). The program does **not** magnify them: use a P-Delta analysis.

Beams to TCVN 5574:2018 are checked for moment and shear on inclined sections (8.1.3), with γb1 of the settings for every combination. A section that is weaker than
its cracking moment gets 15% more steel (8.1.2.1.3).

Columns to TCVN 5574:2018 follow the nonlinear deformation model of 8.1.2.7, with the two-line stress-strain diagram of the code:

- The eccentricity is at least the accidental one of 8.1.2.2.4, about both axes. This is the rule for statically indeterminate structures. For
  a column with a free end the program adds it to the eccentricity; for other statically determinate columns add it to the moments yourself.
- The moments are always multiplied by η (8.1.2.4.2), so do not use P-Delta results. Without the long-term share ML1 / ML in the design data φL is 2,
  on the safe side.
- γb3 = 0.85 is for columns that are cast in lifts above 1.5 m. Set it to 1.0 in the design settings if this is not the case.

Torsion: a beam with torsion that is not small is N/S. Not for ACI 318-19: if the torsion comes only from the stiffness of the joints and is not needed for
equilibrium, mark this in the design data; you must then still provide the least reinforcement of the code (EN 1992-1-1: 7.3 and 9.2).

**Not checked:** cracking, deflection, anchorage and laps, the least steel at supports, structural integrity, cover, fire, seismic detailing,
punching, slabs and walls.

## 12. Preferences

**Options > Preferences**: light or dark theme, size of text and symbols, side of the moment diagrams. **View > Set Display Options** (Ctrl+W) chooses what one view
shows, for example labels, local axes, or the extruded members.

**Options > Show Tool Tips In Forms**: explanations of the fields in the windows, on or off.

### Dimensions and tolerances

**Options > Dimensions/Tolerances**:

| Field | Use |
|---|---|
| Auto Merge Tolerance | Points closer than this are the same node. Saved in the model |
| 2D View Cutting Planes +/- | Plans and elevations also show objects this far from their plane; 0 shows only what lies in it |
| Fine Grid Spacing | For *Fine Grid* in **Draw > Snap to**; counted from the origin of the axes |
| Nudge Value | How far **Edit > Nudge** (Ctrl and an arrow key) moves the selection in a plan or an elevation |
| Screen Selection Tolerance, Screen Snap To Tolerance | How near the mouse must be to an object or a point |
| Screen Line Thickness, Printer Line Thickness | Thickness of a frame; every other line follows it in proportion |
| Maximum and Minimum Graphic Font Size | Limits of the text in the views |
| Auto Zoom Step | One step of Zoom In and Zoom Out; the mouse wheel has a step of its own |
| Shrink Factor | What **Shrink Objects** in the display options leaves of an object |
| Max Line Length in Text File | A longer row of a SAP2000 text file goes on in the next line |

All but the merge tolerance are kept for all models.

### Colors

**Options > Set Display Colors**: colors of the points, frames, areas, loads, supports, grid lines, text and background, their
transparency and darkness, and quick schemes. The colors of frames and areas show when objects are not colored
by their sections, materials or groups; the tick at the bottom of the window switches this in all views. Colors you choose are drawn exactly so,
also on a dark background.

**Options > Set Output Colors**: colors of the contours, of the design ratios with their limits, and of the force diagrams. The last limit is always
1.00, because a member above it fails. A color of a member that passes cannot also be used for one that fails, is not supported or is not
checked.

Both windows keep separate colors for the screen, a gray-scale printer and a color printer. **Use Color Printer** chooses which of the two
printers applies to **File > Print View** and to the pictures of the calculation report.

### Claude Desktop

Claude can answer questions about the open model, for example "which columns have the largest ratio?". It reads the model, the results and
the member checks, and it can select elements. It can also propose changes, for example "add a load of 5 kN/m to all beams of storey 2".
You need the Claude Desktop application with your own Claude account.

1. Once: download the file rafistruct.mcpb from https://github.com/Kysuchoicode/rafistruct/releases, open it with Claude Desktop and install the extension.
2. In this program: **Options > Connect to Claude Desktop**. The status bar shows that the connection is on. It is off each time the program starts.
3. Ask in Claude Desktop.

A proposal appears in the panel Proposal of Claude with a table of everything that would change. In the views new elements are green, changed
ones orange and deleted ones purple. The model changes only when you press Apply; Discard drops the proposal. Undo takes the whole proposal
back in one step. If you change the model yourself first, the proposal can no longer be applied. Claude can also ask to run the analysis and
the design check; they too start only after Apply. Claude cannot open, save or delete model files.

What Claude reads for an answer is sent to Anthropic, so switch the connection on only for models that you may share. Claude can make mistakes:
check every number in the tables of this program before you use it.

## 13. Files

A model is one file with the ending .scm. Files of older versions open; a file of a newer version is refused with a message. The program
keeps unsaved changes every 2 minutes and offers them at the next start if it did not close normally. Your own file changes only when you
save.

### SAP2000 text files (.s2k)

In SAP2000: File > Export > SAP2000 .s2k Text File. Then **File > Import > SAP2000 Text File (.s2k)**. The file becomes a new model. After the import
a list says what was left out. **Read it: everything in its first part changes the results.**

| Part of the SAP2000 model | Import |
|---|---|
| Units, project information, active degrees of freedom | yes |
| Joints, restraints, springs (also coupled), support settlements | yes; global Cartesian coordinates only |
| Materials | isotropic; steel with fy, fu, concrete with fc. Unit weight and mass per volume |
| Frame sections | yes, with the properties in the file. Also nonprismatic. Not: auto select lists |
| Frames: axis angle, releases, modifiers, end offsets, springs | yes. Not: curved, advanced axes, insertion points, partial releases |
| Frames that SAP2000 divides at joints on them or where they cross | divided here into real frames, with a node where they cross |
| Stiffness reduction of the steel design (Direct Analysis method) | yes, as property modifiers A, I2 and I3; the list says so. Reset them in **Assign > Frame > Property Modifiers** for a calculation without it |
| Edge constraints of areas | no; the list names the joints concerned, if there are any |
| Areas | Shell-Thin and Shell-Thick with four joints, with their axis angle and stiffness modifiers. Not: triangles, membranes, plates, layered, advanced axes |
| Areas with Auto Mesh | imported undivided: divide them with **Edit > Mesh Selected Shells** |
| Loads | joint forces, distributed and point loads on frames, uniform area loads (global, or along axes 1, 2, 3 of the area), surface pressures, temperature. Not: projected loads, gradients of areas, automatic wind and seismic loads |
| Load cases | linear static and nonlinear static, also after another nonlinear case, with factors on load patterns. Not: modal, spectrum, linear cases after a nonlinear one |
| Combinations | Linear Add and Envelope. A combination that uses something left out is left out too |
| Mass source | no; the list names it if it is not the usual one (weight of the elements and joint masses). Set it in **Define > Mass Source and Modes** |
| Rigid floors and joint constraints | yes. Not: other coordinate systems than GLOBAL |
| Links | linear, gap, hook, multilinear elastic; with one or two joints. Not: fixed directions, dampers, isolators, plastic links |
| Tension and compression limits of frames | yes |
| Cables, tendons, solids | no; a solid property that no solid uses has no effect |
| Design settings, colours, functions, groups | no; without effect on a static analysis |

**File > Export > SAP2000 Text File (.s2k)** writes a model for SAP2000 (File > Import > SAP2000 .s2k Text File). Temperature
gradients of shells, joint masses, spectra and response spectrum cases (with their combinations) are not written; the message names them. SAP2000 calculates
the properties of rectangles, circles, pipes, boxes and welded I-sections itself: J of a welded I-section is there about 5% smaller. Rolled
sections with root radii are written as General sections with the numbers of this program. J of a channel, tee or angle is there
3 to 6% smaller.

### DXF drawings

**File > Import > DXF Drawing** reads lines and polylines as frames and 3D faces and meshes as shells, and adds them to the open model. Choose the
unit of the drawing (check the size shown), the plane, and a section for every layer. Arcs, circles, blocks and texts are not read: explode
blocks first. DWG files are not read: save them as DXF. **File > Export > DXF Drawing** writes frames and shells, with one layer for each section.
