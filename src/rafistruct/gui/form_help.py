"""Help of the forms (ROADMAP 16.6), Qt-free: the chapter of the user guide that F1 opens in each window, and the tool tips of the
fields. The windows are named by their class, so that a test can compare the lists with the source; ``help_ui`` shows them."""
from __future__ import annotations

import re
from typing import Dict, Iterable, Optional

# class of the window -> heading in guide/guide.md. A class that is missing here takes the heading of its base class
TOPICS: Dict[str, str] = {
    "NewModelDialog": "1. First model in five minutes",
    "GridDialog": "Grid",
    "AddTemplateDialog": "Templates in the open model",
    "ImportDrawingDialog": "DXF drawings",
    "NamedViewsDialog": "Views", "LimitsDialog": "Views", "DisplayOptionsDialog": "12. Preferences",
    "PreferencesDialog": "12. Preferences", "DimensionsDialog": "Dimensions and tolerances", "ColorsDialog": "Colors",
    "SelectByDialog": "Mouse and keys", "GroupSelectDialog": "Editing", "GroupAssignDialog": "Editing", "GroupsDialog": "Editing",
    "OffsetDialog": "Editing", "ReplicateDialog": "Editing", "NodeCoordinatesDialog": "Editing", "ExtrudeDialog": "Editing",
    "MeshDialog": "Editing", "MergeDialog": "Editing", "AlignDialog": "Editing", "MergeDuplicatesDialog": "Editing",
    "PasteAssignsDialog": "Editing", "ChangeLabelsDialog": "Editing",
    "EditTablesDialog": "Editing in tables", "ChangesDialog": "Editing in tables",
    # properties
    "MaterialsDialog": "5. Materials and sections", "MaterialDialog": "5. Materials and sections",
    "SectionsDialog": "5. Materials and sections", "SectionDialog": "5. Materials and sections",
    "LibraryDialog": "5. Materials and sections", "LibrarySectionDialog": "5. Materials and sections",
    "NonprismaticDialog": "5. Materials and sections", "ShellSectionsDialog": "5. Materials and sections",
    "ShellSectionDialog": "5. Materials and sections", "ReinforcementDialog": "11. Concrete design",
    "PropertySetsDialog": "6. Supports and connections", "PickNameDialog": "5. Materials and sections",
    # supports and connections
    "RestraintDialog": "6. Supports and connections", "SpringDialog": "6. Supports and connections",
    "DistributedSpringDialog": "6. Supports and connections", "LinkPropertiesDialog": "6. Supports and connections",
    "LinkPropertyDialog": "6. Supports and connections", "LinkAssignDialog": "6. Supports and connections",
    "ReleasesDialog": "6. Supports and connections", "TCLimitsDialog": "6. Supports and connections",
    "ModifiersDialog": "6. Supports and connections", "WallConnectionDialog": "6. Supports and connections",
    "EndOffsetsDialog": "6. Supports and connections", "ConstraintDialog": "Joint constraints",
    "ConstraintsDialog": "Joint constraints", "AssignConstraintsDialog": "Joint constraints",
    # loads
    "LoadCasesDialog": "7. Loads", "CombinationsDialog": "7. Loads", "ComboEditDialog": "7. Loads", "Tcvn2737Dialog": "7. Loads",
    "_ActionsDialog": "7. Loads", "SettlementDialog": "7. Loads", "NodalLoadDialog": "7. Loads", "FrameLoadDialog": "7. Loads",
    "ShellLoadDialog": "7. Loads", "TemperatureLoadDialog": "7. Loads", "SlabLoadDialog": "7. Loads",
    "JointPatternsDialog": "7. Loads", "PatternValuesDialog": "7. Loads", "ShellPressureDialog": "7. Loads",
    # analysis
    "MassSourceDialog": "Earthquake", "NodeMassDialog": "Earthquake", "SpectraDialog": "Earthquake", "SpectrumDialog": "Earthquake",
    "SpectrumCasesDialog": "Earthquake", "SpectrumCaseDialog": "Earthquake",
    "RunDialog": "8. Analysis", "AnalysisOptionsDialog": "8. Analysis", "LastRunDialog": "8. Analysis", "TextWindow": "8. Analysis",
    # results
    "LoadsDialog": "Showing the loads", "DisplayDialog": "9. Results", "InfoDialog": "9. Results", "TablesDialog": "9. Results", "TablesWindow": "9. Results",
    "DeformedDialog": "Deformed shape", "FrameDialog": "Stresses", "ShellDialog": "Stresses",
    "ProjectDialog": "9. Results", "PageSetupDialog": "9. Results", "ReportSetupDialog": "Calculation report",
    # design
    "DesignSettingsDialog": "10. Steel design", "DesignSummaryWindow": "10. Steel design", "FrameDesignDialog": "10. Steel design",
}

# windows of a general class, by their title
TITLES: Dict[str, str] = {
    "Assign Frame Section": "5. Materials and sections", "Assign Shell Section": "5. Materials and sections",
    "Local Axis Angle": "Local axes", "Shell Local Axis Angle": "Local axes", "Add Group": "Editing", "Add Joint Pattern": "7. Loads",
}


def topic(classes: Iterable[str], title: str = "") -> Optional[str]:
    """Heading of the guide for a window: ``classes`` are the names of its class and base classes, the nearest first."""
    if title in TITLES:
        return TITLES[title]
    return next((TOPICS[c] for c in classes if c in TOPICS), None)


_LOCAL = "Local axes: 1 along the frame from end i to end j; 2 of a beam points up, 2 of a column along +X."
_PARTIAL = "A nationally determined parameter: the National Annex of your country may give another value."
_CENTROID = "Second moment of area about local axis {}, through the centroid."
_KE = "Stiffness of the link in this direction, in its local axes: U1 to U3 for translations, R1 to R3 for rotations."

# class of the window -> {label of the field, see ``clean``: tip}. "*" is for every window
TIPS: Dict[str, Dict[str, str]] = {
    "*": {
        "Load case": "The load case that gets this load. Make cases in Define > Load Cases.",
        "Add to existing": "The new load acts together with the loads of this case that are already on the objects.",
        "Replace existing loads": "The loads of this kind and this case on the selected objects are deleted first.",
        "Delete existing loads": "Only deletes the loads of this kind and this case on the selected objects.",
        "Multiplied by the joint pattern": "The value is multiplied by the pattern value of each node, so it can vary over the "
                                           "structure. Make patterns in Define > Joint Patterns.",
        "Material": "Gives the stiffness, the weight and the strengths. Make materials in Define > Materials.",
        "Apply to All Windows": "Also use these settings in the other view window.",
        "Case/Combo Name": "The load case or combination to show. Only those that were run are in the list.",
    },
    "GridDialog": {
        "Grid lines along X": "Coordinates X of the grid lines. The grid only helps to draw; it does not change the structure.",
        "Grid lines along Y": "Coordinates Y of the grid lines. The grid only helps to draw; it does not change the structure.",
        "Elevations Z": "Levels of the floors, used for the plan views. Z points up.",
    },
    "MaterialDialog": {
        "Modulus of elasticity E": "Stiffness of the material: stress / strain. In KN, m, C steel has 2.1e8 kN/m² and concrete about "
                                   "3e7 kN/m².",
        "Poisson ratio": "Sideways strain / strain along the load. 0.3 for steel, 0.2 for concrete. It gives G = E / (2 (1 + ν)).",
        "Unit weight": "Weight per volume. It gives the self weight of the load cases with a self-weight factor.",
        "Thermal expansion coefficient": "Strain per degree, used by the temperature loads: about 1.2e-5 per °C for steel, 1e-5 for concrete.",
        "Steel: yield strength fy": "Used only by the steel design checks. Give the value for the thickness of the section.",
        "Steel: ultimate strength fu": "Tensile strength, used only by the steel design checks.",
        "Concrete: cylinder strength fck / f'c": "Characteristic compressive strength of cylinders, not of cubes. Used by the concrete "
                                                 "design checks.",
        "Reinforcement: yield strength fyk / fy": "Yield strength of the longitudinal bars.",
    },
    "SectionDialog": {
        "A": "Area of the cross-section.",
        "I2": _CENTROID.format(2) + " Bending in the 1-3 plane, moment M2.",
        "I3": _CENTROID.format(3) + " Bending in the 1-2 plane, moment M3; for a beam this is bending under vertical load.",
        "I23": "Product of inertia. Not zero for sections without an axis of symmetry along 2 or 3, for example angles.",
        "J": "Torsional constant (St. Venant).",
        "As2": "Shear area for the shear force V2. It gives the shear deformation.",
        "As3": "Shear area for the shear force V3. It gives the shear deformation.",
        "Depth t3": "Size along local axis 2: the height of a beam.",
        "Width t2": "Size along local axis 3.",
        "Flange width t2": "Size of the flange along local axis 3.",
        "Reinforcement": "Bars and stirrups of a concrete section. Needed for the design checks only.",
    },
    "ReinforcementDialog": {
        "Design as": "Beam: bending and shear, bars at the top and bottom. Column: axial force with bending about both axes, bars along "
                     "all faces.",
        "Top face to the centre of the top bars": "Concrete cover + stirrup + half a bar, not the cover alone.",
        "Bottom face to the centre of the bottom bars": "Concrete cover + stirrup + half a bar, not the cover alone.",
        "Faces to the centres of the bars": "Concrete cover + tie + half a bar, not the cover alone.",
        "Bars along each face parallel to axis 2, with the corners": "Number of bars in one such face; the corner bars count in both faces.",
        "Bars along each face parallel to axis 3, with the corners": "Number of bars in one such face; the corner bars count in both faces.",
        "Spacing along the member": "Distance between two stirrups or ties along the member.",
    },
    "NonprismaticDialog": {
        "Length": "Relative: share of what the absolute lengths leave. Absolute: in the length unit of the model.",
        "EI33 varies": "How the bending stiffness about axis 3 varies between the two sections. I-section of varying depth: Parabolic.",
        "EI22 varies": "How the bending stiffness about axis 2 varies between the two sections. I-section of varying depth: Linear.",
    },
    "ShellSectionDialog": {
        "Thickness": "Thickness of the slab or wall, for the stiffness and the weight.",
        "Type": "Thin: no shear deformation, right for ordinary slabs and walls. Thick: with shear deformation, for plates that are thick "
                "in relation to their span.",
    },
    "LinkPropertyDialog": {
        "Link type": "Linear: a spring. Gap: compression only. Hook: tension only. Multilinear elastic: a curve of forces and "
                     "deformations. The last three act in nonlinear load cases; linear cases use the stiffness Ke.",
        "Active": "A direction that is not active carries no force.",
        "Stiffness Ke": _KE + " Linear load cases use it for every active direction.",
        "Damping Ce": "Kept for the exchange of .s2k files. This program does not use it.",
        "Nonlinear": "The direction follows the law of the gap, hook or curve in nonlinear load cases.",
        "Nonlinear k": "Stiffness of the closed gap or of the tight hook.",
        "Opening dis": "Movement before the gap closes or before the hook gets tight.",
    },
    "LinkAssignDialog": {"Axis angle": "Turns local axes 2 and 3 of the link about its axis 1."},
    "RestraintDialog": {
        "Fixed": "Holds all six degrees of freedom.",
        "Pinned": "Holds the three translations; the node can rotate.",
        "Roller": "Holds only the vertical translation Z.",
        "Free": "Removes the support.",
        **{f"Translation {a}": f"The node cannot move along global {a}." for a in "XYZ"},
        **{f"Rotation about {a}": f"The node cannot rotate about global {a}." for a in "XYZ"},
    },
    "SpringDialog": {
        **{f"U{a}": f"Stiffness of the support along global {a}: force / displacement. 0 = no spring." for a in "XYZ"},
        **{f"R{a}": f"Stiffness of the support about global {a}: moment / rotation. 0 = no spring." for a in "XYZ"},
    },
    "ReleasesDialog": {
        "P": "Tick: this end carries no axial force. Do not release both ends.",
        "V2": "Tick: this end carries no shear force V2. Do not release both ends.",
        "V3": "Tick: this end carries no shear force V3. Do not release both ends.",
        "T": "Tick: this end carries no torsion. Do not release both ends, or the member can spin about its axis.",
        "M2": "Tick: a hinge for bending in the 1-3 plane; for a beam, sideways bending.",
        "M3": "Tick: a hinge for bending in the 1-2 plane; for a beam, bending under vertical load.",
        "Pin both ends": "Releases M2 and M3 at both ends: a member with two hinges.",
    },
    "TCLimitsDialog": {
        "Compression limit": "The largest compression the frame can take. 0: tension only, as a cable. Nonlinear load cases only.",
        "Tension limit": "The largest tension the frame can take. 0: compression only. Nonlinear load cases only.",
    },
    "ModifiersDialog": {
        "Cross-section": "Factor on the axial stiffness EA.",
        "Shear area in 2 direction": "Factor on the shear stiffness for V2.",
        "Shear area in 3 direction": "Factor on the shear stiffness for V3.",
        "Torsional constant": "Factor on the torsional stiffness GJ. A small value such as 0.01 leaves out most of the torsion.",
        "Moment of inertia about 2 axis": "Factor on EI22, for example less than 1 for cracked concrete.",
        "Moment of inertia about 3 axis": "Factor on EI33, for example less than 1 for cracked concrete.",
        "Mass": "Factor on the mass from the unit weight, for the periods and the earthquake only.",
        "Weight": "Factor on the self weight.",
    },
    "ShellModifiersDialog": {
        "Membrane f11": "Factor on the stiffness in the plane of the shell along local axis 1.",
        "Membrane f22": "Factor on the stiffness in the plane of the shell along local axis 2.",
        "Membrane f12": "Factor on the shear stiffness in the plane of the shell.",
        "Bending m11": "Factor on the bending stiffness for the moment M11.",
        "Bending m22": "Factor on the bending stiffness for the moment M22.",
        "Bending m12": "Factor on the twisting stiffness for the moment M12.",
        "Shear v13": "Factor on the stiffness for the shear force V13. No effect on Thin shells.",
        "Shear v23": "Factor on the stiffness for the shear force V23. No effect on Thin shells.",
    },
    "EndOffsetsDialog": {
        "End i": "Distance from the node at end i to the face of the support.",
        "End j": "Distance from the node at end j to the face of the support.",
        "Rigid zone factor": "Part of each offset that does not bend: 0 none, 1 all of it.",
    },
    "ConstraintDialog": {
        "Name": "Every constraint, rigid floors included, needs its own name.",
        "Constraint axis": "Normal of a Diaphragm or Plate, direction of a Rod or Beam. Auto finds it from the nodes.",
        "Constrained DOFs": "The displacements and rotations that the constraint holds. The others stay free at every node.",
        "Tolerance": "Nodes closer to each other than this are joined, also through nodes in between.",
    },
    "WallConnectionDialog": {
        "Connect end i": "Joins end i to the wall over the depth of the frame, so that it can take a moment in the plane of the wall.",
        "Connect end j": "Joins end j to the wall over the depth of the frame, so that it can take a moment in the plane of the wall.",
    },
    "LoadCasesDialog": {
        "Self-weight multiplier": "1: the case contains the weight of all elements, usually only DEAD. 0: without it. More than one case "
                                  "with 1 counts the weight twice in a combination of them.",
        "Analysis type": "Linear results can be combined. Nonlinear: gaps, hooks, tension or compression limits, P-Delta, large displacements; "
                         "put all loads that act together into one case.",
        "Initial case": "The nonlinear case starts from the end state of this nonlinear case. Empty: from the structure without loads.",
        "Load steps": "The loads of a nonlinear case are applied in this number of steps.",
    },
    "ComboEditDialog": {
        "Type": "Linear: the sum of the cases with their factors. Envelope: the largest and the smallest value of the cases.",
        "Factor": "The results of the case are multiplied by this number.",
    },
    "Tcvn2737Dialog": {
        "Usual loads": "Fills in the type and the factors of a usual load. You can change them afterwards.",
        "Load factor γf": "Multiplies the characteristic load in the combinations for strength and stability.",
        "γf if favourable": "Used where the load acts against the effect that is checked.",
        "One at a time in group": "Loads with the same text here never act together, for example the directions of the wind.",
    },
    "_ActionsDialog": {
        "Usual loads": "Fills in the type and the factors of a usual load. You can change them afterwards.",
        "One at a time in group": "Loads with the same text here never act together, for example the directions of the wind.",
    },
    "FrameLoadDialog": {
        "Direction": "Gravity: down, with a positive value. X, Y, Z: global axes, down is a negative Z value. 1, 2, 3: local axes of the "
                     "frame.",
        "Different value at the end": "A load that varies linearly from the value at From to the end value at To.",
        "From": "Where the load starts, measured from end i of the frame.",
        "To": "Where the load ends, measured from end i of the frame.",
        "Relative distance": "Tick: distances as a part of the length of the frame, 0 to 1. Otherwise in the length unit of the model.",
    },
    "ShellLoadDialog": {
        "Direction": "Gravity: down, with a positive value. X, Y, Z: global axes. 3: along the normal of the shell.",
        "Value": "Load per area of the shell.",
    },
    "ShellPressureDialog": {
        "Face": "Top is the side of local axis +3, bottom the side of -3. View > Set Display Options shows the local axes.",
        "Pressure": "Positive: presses on the face.",
    },
    "TemperatureLoadDialog": {
        "Uniform temperature change": "Change of the whole section against the temperature at which the structure was built. Positive: warmer.",
        "Gradient along local axis 2": "Change of temperature per length along local axis 2. Positive: warmer on the +2 side.",
        "Gradient along local axis 3": "Change of temperature per length along local axis 3. Positive: warmer on the +3 side.",
    },
    "NodalLoadDialog": {
        **{f"F{a}": f"Force along global {a}." + (" Down is negative." if a == "Z" else "") for a in "XYZ"},
        **{f"M{a}": f"Moment about global {a}, right-hand rule." for a in "XYZ"},
    },
    "SettlementDialog": {
        **{f"U{a}": f"Movement of the ground along global {a}." + (" Down is negative." if a == "Z" else "") +
           " Only where the node is restrained along it." for a in "XYZ"},
        **{f"R{a}": f"Rotation of the ground about global {a}. Only where the node is restrained about it." for a in "XYZ"},
    },
    "SlabLoadDialog": {
        "Distribution": "Two-way: each beam carries the part of the panel nearest to it, with lines at 45 degrees. One-way: only the two "
                        "beams at the ends of the span.",
        "One-way slab spans": "The direction in which a one-way slab carries the load.",
    },
    "PatternValuesDialog": {
        "Increase per depth": "Water: its unit weight. Soil: earth pressure coefficient x unit weight of the soil.",
        "Level Z of the surface": "The value is zero here and increases downwards.",
    },
    "MassSourceDialog": {
        "Weight of frames and shells, and joint masses": "The mass of the elements comes from their unit weight, divided by g.",
        "Number of modes": "The modes must hold 90% of the mass in the directions of the earthquake; the message list says if they do not.",
        "Factor": "Part of the load that is a mass in the earthquake, for example the combination factor of the live load. 0: not a mass.",
    },
    "NodeMassDialog": {"Mass": "Acts along X, Y and Z, only in the free vibration and the earthquake. It has no weight."},
    "SpectrumDialog": {
        "Design ground acceleration ag / g": "Ground acceleration on ground type A, with the importance factor, divided by g.",
        "Ground type": "Class of the soil under the building. It gives S, TB, TC and TD.",
        "Behaviour factor q": "Reduces the elastic spectrum for the ductility of the structure. The program does not check that your structure "
                              "may use this value.",
        "Lower bound factor β": "The spectrum does not go below β ag at long periods. Recommended: 0.2.",
        "Design acceleration SDS / g, short periods": "SDS of ASCE 7-16 11.4.5, not divided by R / Ie.",
        "Design acceleration SD1 / g, period 1 s": "SD1 of ASCE 7-16 11.4.5, not divided by R / Ie.",
    },
    "SpectrumCaseDialog": {
        "Factor": "Multiplies the spectrum. For an ASCE 7-16 spectrum give Ie / R here.",
        "Combination of the modes": "CQC is also right for modes with close periods. SRSS only for modes that are well apart.",
        "Damping ratio": "Used by CQC between the modes. It does not change the spectrum.",
        "Accidental eccentricity / floor dimension": "Shift of the mass of each rigid floor for accidental torsion, 0.05 in the codes. 0 "
                                                     "leaves it out. It needs rigid floors.",
        "Storey drift: displacement factor qd": "The displacements of the analysis are multiplied by it. Empty: q of the spectrum.",
        "Storey drift: reduction factor nu": "0.5 for the consequence classes C1 and C2, 0.4 for C3.",
    },
    "RunDialog": {
        "Run": "Only the ticked cases are analysed. A combination has results only if all its cases were run.",
        "Status": "Finished: the results are valid. Not finished: a nonlinear case did not reach its full load.",
    },
    "AnalysisOptionsDialog": {
        "Structure type": "Sets which movements the nodes can have. Space frame is right for a building in 3D.",
        "Active degrees of freedom": "What is not ticked is zero at every node, and loads along it do nothing.",
    },
    "FrameDesignDialog": {
        "K": "Effective length factor for buckling: 1.0 with both ends pinned, 2.0 for a cantilever. Sway frames have more than 1.",
        "Unbraced length / frame length": "1.0: the frame is braced only at its ends. 0.5: also in the middle.",
        "Major axis": "Buckling about local axis 3, in the plane 1-2.",
        "Minor axis": "Buckling about local axis 2, in the plane 1-3.",
        "Lateral-torsional buckling": "The distance between points where the member cannot twist. A purlin on one flange alone is not "
                                      "such a point.",
        "Moment factor C1": "Depends on the shape of the moment diagram. Empty: calculated from the diagram. A cantilever needs a value.",
        "Moment factor Cb": "Depends on the shape of the moment diagram. Empty: calculated from the diagram. A cantilever needs a value.",
        "Working condition factor γc": "Table 1 of TCVN 5575:2024. 1.0 where the table gives nothing else.",
        "Flange warping at end I": "Fixed: both flanges are held by a rigid connection. Auto: not known, the checks use the less "
                                   "favourable of the two.",
        "Flange warping at end J": "Fixed: both flanges are held by a rigid connection. Auto: not known, the checks use the less "
                                   "favourable of the two.",
    },
    "DesignSettingsDialog": {
        "Design code": "The checks use the combinations with the matching design basis: EN 1990 for Eurocode, ASCE 7 for AISC and ACI, TCVN "
                       "2737 for the TCVN codes.",
        "Partial factor of concrete γc, 2.4.2.4": _PARTIAL,
        "Partial factor of reinforcement γs, 2.4.2.4": _PARTIAL,
        "αcc, 3.1.6": "Factor for long-term effects on the compressive strength. " + _PARTIAL,
        "Partial factor γM0, 6.1": "Resistance of cross-sections. " + _PARTIAL,
        "Partial factor γM1, 6.1": "Resistance of members to instability. " + _PARTIAL,
    },
    "ReplicateDialog": {
        "Number of copies": "Without the original: 3 copies give 4 objects.",
        "Angle per copy": "Positive: counter-clockwise, seen from above.",
    },
    "ExtrudeDialog": {"Number of steps": "Number of new elements one after the other, each as long as the distances above."},
    "MeshDialog": {
        "Number of elements": "Divide every shell into the given numbers along its first two edges.",
        "Largest element size": "Divide every shell so that no element is longer than the size.",
    },
    "MergeDialog": {"Merge nodes closer than": "Nodes that are not farther apart become one node; elements between them must be longer."},
    "ChangeLabelsDialog": {
        "Prefix": "Text before the number, for example C for C1, C2, C3.",
        "Increment": "Step from one number to the next.",
        "Count along": "The order in which the objects get their numbers.",
    },
    "LimitsDialog": {
        "Lowest": "Objects that go below this coordinate are not shown. Empty: no limit.",
        "Highest": "Objects that go above this coordinate are not shown. Empty: no limit.",
    },
    "PreferencesDialog": {
        "Draw moment diagrams on the tension side": "Off: positive moments along the positive local axis.",
    },
    "DimensionsDialog": {
        "Auto Merge Tolerance": "Points closer than this are the same node. Empty: chosen from the size of the model.",
        "2D View Cutting Planes +/-": "Plans and elevations also show objects this far in front of or behind their plane. 0: only what lies in it.",
        "Fine Grid Spacing": "Distance of the points that Draw > Snap to > Fine Grid catches in plans and elevations.",
        "Nudge Value": "Edit > Nudge (Ctrl and an arrow key) moves the selection by this in a plan or an elevation.",
        "Screen Selection Tolerance": "A click selects an object that is not farther away than this.",
        "Screen Snap To Tolerance": "Drawing catches a point that is not farther away than this.",
        "Screen Line Thickness": "Thickness of a frame in the views. Every other line follows it in proportion.",
        "Printer Line Thickness": "The same for printed views and the pictures of the report.",
        "Maximum Graphic Font Size": "No text in the views is larger, whatever the text size in Preferences.",
        "Minimum Graphic Font Size": "No text in the views is smaller, whatever the text size in Preferences.",
        "Auto Zoom Step": "How much one step of Zoom In enlarges the view. The mouse wheel has a step of its own.",
        "Shrink Factor": "What Shrink Objects in the display options leaves of the length of an object.",
        "Max Line Length in Text File": "A longer row of a SAP2000 text file goes on in the next line.",
    },
    "ColorsDialog": {
        "Use Color Printer": "Printed views and the pictures of the report take the colors of the color printer. Off: shades of gray.",
        "Transparency": "0: the diagram hides what lies behind it. 1: only its outline is seen.",
        "Value": "0: the colors as they are chosen. 1: black.",
        "Line": "Transparency of frames and links. 0: opaque. 1: invisible.",
        "Area": "Transparency of shells. 0: opaque. 1: invisible.",
        "Selection": "Transparency of selected shells. 0: opaque. 1: invisible.",
    },
    "LoadsDialog": {
        "Load Case Name": "The load case to show. Kinds of load that it does not have are grey.",
        "All loads": "Arrows and values of every load of the case.",
        "Show Joint Loads with Span Loads": "Also draws the forces, moments and settlements of the nodes.",
        "Direction": "Loads in different directions are different loads. Contours show one of them.",
        "Face": "Top is the side of local axis +3, bottom the side of -3. A positive pressure presses on its face.",
        "Arrows": "The length follows the load: the largest load per area of the case has the longest arrow.",
        "Contours": "Colours each shell by its load, with a scale at the side.",
        "At the Corners of Shells": "For loads that vary over a shell. Otherwise the value at the centre of the shell is written.",
    },
    "DeformedDialog": {
        "Draw Contours on Objects": "Colours the objects by the size of their displacement.",
        "Cyclic Increments": "Number of pictures in one movement: more is smoother and slower.",
        "Positive Only": "Moves between the undeformed and the deformed shape, not to the other side.",
    },
    "FrameDialog": {
        "Axial Force": "Positive: tension.",
        "Shear 2-2": "Shear force along local axis 2; for a beam, the vertical shear force.",
        "Shear 3-3": "Shear force along local axis 3.",
        "Torsion": "Moment about local axis 1.",
        "Moment 2-2": "Bending moment about local axis 2, in the plane 1-3.",
        "Moment 3-3": "Bending moment about local axis 3, in the plane 1-2; for a beam, bending under vertical load.",
    },
    "ShellDialog": {
        "None": "Every element shows its own values. Large jumps between elements mean that the mesh is too coarse.",
        "At All Joints": "The values of the elements at a node are averaged.",
        "M11": "Moment per length that bends the strip along local axis 1: the reinforcement along axis 1 carries it.",
        "M22": "Moment per length that bends the strip along local axis 2: the reinforcement along axis 2 carries it.",
        "M12": "Twisting moment per length.",
        "F11": "Force per length in the plane of the shell along local axis 1. Positive: tension.",
        "F22": "Force per length in the plane of the shell along local axis 2. Positive: tension.",
        "F12": "Shear force per length in the plane of the shell.",
    },
    "ReportSetupDialog": {"Sections": "The chapters of the report. Only the ticked ones are written."},
    "PropertiesPanel": {
        "Frame section": "Assigns another section to the selected frames.",
        "Shell section": "Assigns another section to the selected shells.",
        "Material": "The material belongs to the section. If other elements use the section too, the program asks what to change.",
        "Angle": "Turns local axes 2 and 3 about axis 1, in degrees. " + _LOCAL,
        "Link property": "Assigns another link property to the selected links.",
        "Restraints": "Movements that the support holds, in the global axes.",
        "Releases": "Ticked: this end of the frame does not carry the force or moment. M2 and M3 together make a hinge.",
    },
}

# the property window has the fields of two dialogs
TIPS["PropertiesPanel"].update({k: TIPS["ReleasesDialog"][k] for k in ("P", "V2", "V3", "T", "M2", "M3")})
TIPS["PropertiesPanel"].update({k: TIPS["RestraintDialog"][k] for k in ("Fixed", "Pinned", "Free")})
TIPS["PropertiesPanel"].update({f"{d}{a}": TIPS["RestraintDialog"][f"{text} {a}"] for d, text in (("U", "Translation"),
                                                                                                ("R", "Rotation about")) for a in "XYZ"})


def clean(label: str) -> str:
    """The label of a field without what changes: units and remarks in brackets, colon, dots, a number in front."""
    text = re.sub(r"<[^>]+>|&(?=\w)", "", label).strip()
    text = re.sub(r"\s\(.*", "", text, flags=re.DOTALL)
    text = re.sub(r"^\d+ ", "", text)
    text = re.split(r" - ", text)[0]
    return text.rstrip(":. ").removesuffix("(1)")


def tip(classes: Iterable[str], labels: Iterable[str]) -> Optional[str]:
    """Tool tip of a field. ``classes``: the class of its window and the base classes, the nearest first; ``labels``: its own text, the label
    beside it, the header above it. The first one that has a tip counts."""
    names = [clean(x) for x in labels]
    for c in (*classes, "*"):
        for n in names:
            if n and n in TIPS.get(c, {}):
                return TIPS[c][n]
    return None


# --- index of the guide --------------------------------------------------------------------------------------------
# other words that people look for -> heading; the commands of the guide are added by ``rafistruct.gui.guide.index``
WORDS: Dict[str, str] = {
    "Behaviour factor q": "Earthquake", "Cable": "6. Supports and connections", "Combinations, codes": "7. Loads",
    "Cracked concrete": "6. Supports and connections", "Degrees of freedom": "8. Analysis", "Drift of storeys": "Earthquake",
    "Eccentricity, accidental": "Earthquake", "Envelope": "7. Loads", "Excel": "Editing in tables", "Hinge": "6. Supports and connections",
    "Keyboard shortcuts": "Mouse and keys", "Lock": "The model is locked after the analysis",
    "Mass": "Earthquake", "Merge tolerance": "Dimensions and tolerances", "Modulus of steel": "3. Units", "P-Delta": "7. Loads",
    "Beam that meets a wall": "6. Supports and connections", "Pressure of water and soil": "7. Loads", "Reinforcement": "11. Concrete design",
    "SAP2000 text file": "SAP2000 text files (.s2k)", "Self weight": "7. Loads", "Signs of forces": "Signs of the frame forces",
    "Slab, thin or thick": "5. Materials and sections", "Steel grades": "5. Materials and sections", "Tapered members": "5. Materials and sections",
    "Temperature": "7. Loads", "Tolerance of nodes": "Dimensions and tolerances", "Background": "Colors", "Line thickness": "Dimensions and tolerances", "Tool tips": "12. Preferences", "Units": "3. Units",
    "Unstable structure": "Messages",
}
