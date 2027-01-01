"""Data tables (input, results), Excel export, deformed shapes and force diagrams.

Does not depend on Qt.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np

from .. import APP_NAME
from ..element import local_axes
from ..model import AXIS_KINDS, DOF_NAMES, SHELL_MODIFIER_NAMES
from ..nonprismatic import VARIATIONS
from ..dynamics import mass_per_volume
from ..storey_drift import storey_drifts, storey_stability
from .design_data import BASIS_LABELS, LOAD_FLANGE_LABELS, WARPING_LABELS, load_units
from .design_results import reinforcement_table, summary_table
from .document import Document, natsorted

FRAME_COMPONENTS = ("P", "V2", "V3", "T", "M2", "M3")
SHELL_COMPONENTS = ("F11", "F22", "F12", "M11", "M22", "M12", "V13", "V23")

Table = Tuple[List[str], List[list]]


def value_text(v) -> str:
    """A value of a table as it is shown and printed."""
    if not isinstance(v, float):
        return str(v)
    a = abs(v)
    if a == 0:
        return "0"
    return f"{v:.4e}" if (a < 1e-3 or a >= 1e6) else f"{v:.4f}"


def _yn(v) -> str:
    return "Yes" if v else ""


def _restraint_text(r) -> str:
    if all(r):
        return "Fixed"
    if not any(r):
        return ""
    return " ".join(DOF_NAMES[k] for k in range(6) if r[k])


# ---------------------------------------------------------------------------
# Input tables
# ---------------------------------------------------------------------------
MODIFIER_NAMES = ("A", "As2", "As3", "J", "I2", "I3", "Mass", "Weight")


def has_modifiers(frame) -> bool:
    return any(v != 1.0 for v in frame.modifiers)


def t_nodes(doc: Document, cases=None) -> Table:
    h = ["Node", "X", "Y", "Z", "Restraint", "Spring"]
    rows = []
    for name in natsorted(doc.model.nodes):
        n = doc.model.nodes[name]
        sp = ", ".join(f"{DOF_NAMES[k]}={v:g}" for k, v in enumerate(n.spring) if v)
        rows.append([name, n.x, n.y, n.z, _restraint_text(n.restraint), sp])
    return h, rows


def t_frames(doc: Document, cases=None) -> Table:
    h = ["Frame", "Node i", "Node j", "Section", "Length", "Angle", "Release i", "Release j"]
    rel = ("P", "V2", "V3", "T", "M2", "M3")
    rows = []
    m = doc.model
    for name in natsorted(m.frames):
        f = m.frames[name]
        L = float(np.linalg.norm(np.subtract(m.nodes[f.node_j].xyz, m.nodes[f.node_i].xyz)))
        rows.append([name, f.node_i, f.node_j, f.section, L, f.angle,
                     " ".join(r for r, b in zip(rel, f.release_i) if b),
                     " ".join(r for r, b in zip(rel, f.release_j) if b)])
    return h, rows


def t_shells(doc: Document, cases=None) -> Table:
    h = ["Shell", "Node 1", "Node 2", "Node 3", "Node 4", "Section", "Angle"]
    return h, [[n, *doc.model.shells[n].nodes, doc.model.shells[n].section, doc.model.shells[n].angle]
               for n in natsorted(doc.model.shells)]


def t_links(doc: Document, cases=None) -> Table:
    h = ["Link", "Joint i", "Joint j", "Property", "Angle"]
    m = doc.model
    return h, [[n, m.links[n].node_i, m.links[n].node_j or "(ground)", m.links[n].prop,
                m.links[n].angle] for n in natsorted(m.links)]


def t_link_properties(doc: Document, cases=None) -> Table:
    h = ["Property", "Type", "Active", "Ke U1", "Ke U2", "Ke U3", "Ke R1", "Ke R2", "Ke R3",
         "dj2", "dj3", "Multilinear curves", "Nonlinear", "k (nonlinear)", "dis (nonlinear)"]
    rows = []
    names = ("U1", "U2", "U3", "R1", "R2", "R3")
    for name, p in doc.model.link_properties.items():
        act = " ".join(n for n, a in zip(names, p.dofs) if a)
        nl = [i for i in range(6) if p.nonlinear[i]]
        curves = " | ".join(f"{names[i]}: " + "; ".join(f"{a:g} {b:g}" for a, b in p.curves[i])
                            for i in nl if p.curves[i])
        gh = p.kind in ("gap", "hook")
        rows.append([name, p.kind, act, *p.ke, p.dj2, p.dj3, curves, " ".join(names[i] for i in nl),
                     " ".join(f"{p.k[i]:g}" for i in nl if gh),
                     " ".join(f"{p.dis[i]:g}" for i in nl if gh)])
    return h, rows


def _mass_per_volume(model, mat):
    """Also shown when it follows from the unit weight; that needs the units of the model."""
    return "" if mat.mass is None and model.units is None else mass_per_volume(model, mat)


def t_materials(doc: Document, cases=None) -> Table:
    h = ["Material", "E", "Poisson ratio", "G", "Unit weight", "Mass per volume", "fy", "fu", "fc", "fyr", "fyw", "Steel grade", "Concrete class",
         "Reinforcement grade", "Stirrup grade"]
    return h, [[m.name, m.E, m.nu, m.G, m.weight, _mass_per_volume(doc.model, m),
                *("" if v is None else v for v in (m.fy, m.fu, m.fc, m.fyr, m.fyw, m.grade, m.concrete_class, m.rebar_grade, m.tie_grade))] for m in doc.model.materials.values()]


def t_sections(doc: Document, cases=None) -> Table:
    h = ["Section", "Material", "A", "I2", "I3", "I23", "J", "As2", "As3"]
    return h, [[s.name, s.material, s.A, s.I2, s.I3, s.I23, s.J, s.As2, s.As3]
               for s in doc.model.sections.values()]


def t_nonprismatic(doc: Document, cases=None) -> Table:
    h = ["Section", "Segment", "Start section", "End section", "Length", "Length is", "EI33 varies", "EI22 varies"]
    return h, [[s.name, k, x.start, x.end, x.length, "relative" if x.relative else "absolute", VARIATIONS[x.ei33 - 1],
                VARIATIONS[x.ei22 - 1]] for s in doc.model.nonprismatic.values() for k, x in enumerate(s.segments, 1)]


def t_shell_sections(doc: Document, cases=None) -> Table:
    h = ["Shell section", "Material", "Thickness"]
    return h, [[s.name, s.material, s.thickness] for s in doc.model.shell_sections.values()]


def t_load_cases(doc: Document, cases=None) -> Table:
    h = ["Load case", "Analysis type", "Initial case", "Load steps", "Self-weight multiplier",
         "Nodal loads", "Frame loads", "Shell loads"]
    return h, [[c.name, "Nonlinear Static" if c.analysis == "nonlinear_static" else "Linear Static",
                c.initial_case or "", c.n_steps if c.analysis == "nonlinear_static" else "",
                c.self_weight, len(c.nodal), len(c.distributed) + len(c.point),
                len(c.shell) + len(c.shell_pressure)] for c in doc.model.load_cases.values()]


def t_combinations(doc: Document, cases=None) -> Table:
    h = ["Combination", "Type", "Component", "Factor", "Design basis"]
    rows = []
    for c in doc.model.combinations.values():
        kind = "Linear add" if c.kind == "linear" else "Envelope"
        for k, v in c.factors.items():
            rows.append([c.name, kind, k, v, BASIS_LABELS[c.basis]])
    return h, rows


def t_loads(doc: Document, cases=None) -> Table:
    h = ["Case", "Type", "Object", "Direction", "Value", "Position / segment"]
    rows = []
    for c in doc.model.load_cases.values():
        for l in c.nodal:
            for k, v in enumerate(l.values):
                if v:
                    rows.append([c.name, "Nodal load", l.node, ("FX", "FY", "FZ", "MX", "MY", "MZ")[k],
                                 v, ""])
        for g in c.ground:
            for k, v in enumerate(g.values):
                if v:
                    rows.append([c.name, "Support settlement", g.node, DOF_NAMES[k], v, ""])
        for l in c.distributed:
            pos = f"{l.start:g} - {l.end:g}" + (" (relative)" if l.relative else "")
            rows.append([c.name, "Frame distributed", l.frame, l.direction, l.value,
                         pos + (f", end value {l.value_end:g}" if l.varies else "")])
        for l in c.point:
            kind = "Point moment" if l.moment else "Point force"
            pos = f"{l.position:g}" + (" (relative)" if l.relative else "")
            rows.append([c.name, kind, l.frame, l.direction, l.value, pos])
        for l in c.shell:
            rows.append([c.name, "Shell uniform", l.shell, l.direction, l.value, ""])
        for l in c.shell_pressure:
            rows.append([c.name, "Shell pressure", l.shell, l.face, l.value, f"pattern {l.pattern}" if l.pattern else ""])
        for l in c.frame_temperature:
            for kind, v in (("Temperature", l.uniform), ("Temperature gradient 2", l.gradient_2),
                            ("Temperature gradient 3", l.gradient_3)):
                if v:
                    rows.append([c.name, "Frame " + kind.lower(), l.frame, "", v, f"pattern {l.pattern}" if l.pattern else ""])
        for l in c.shell_temperature:
            for kind, v in (("temperature", l.uniform), ("temperature gradient 3", l.gradient)):
                if v:
                    rows.append([c.name, "Shell " + kind, l.shell, "", v, f"pattern {l.pattern}" if l.pattern else ""])
    return h, rows


# ---------------------------------------------------------------------------
# Result tables
# ---------------------------------------------------------------------------
def _cases(doc: Document, cases) -> List[str]:
    return list(cases) if cases else doc.result_cases()


def _steps(doc: Document, case: str, value):
    """Return [(step label, array)]: envelopes and response spectrum results have two rows, Max and Min."""
    if doc.is_envelope(case):
        return [("Max", value[0]), ("Min", value[1])]
    return [("", value)]


def t_displacements(doc: Document, cases=None) -> Table:
    a = doc.analysis
    h = ["Node", "Case", "Step", "UX", "UY", "UZ", "RX", "RY", "RZ"]
    rows = []
    for c in _cases(doc, cases):
        for n in natsorted(doc.model.nodes):
            for step, v in _steps(doc, c, a.displacement(c, n)):
                rows.append([n, c, step, *map(float, v)])
    return h, rows


def t_reactions(doc: Document, cases=None) -> Table:
    a = doc.analysis
    h = ["Node", "Case", "Step", "FX", "FY", "FZ", "MX", "MY", "MZ"]
    rows = []
    # restraint reactions plus forces of joint, line and area springs
    grounded = {lk.node_i for lk in doc.model.links.values() if lk.node_j is None}
    sup = [n for n in natsorted(doc.model.nodes)
           if any(doc.model.nodes[n].restraint) or n in a.node_springs or n in grounded]
    for c in _cases(doc, cases):
        for n in sup:
            for step, v in _steps(doc, c, a.support_reaction(c, n)):
                rows.append([n, c, step, *map(float, v)])
    return h, rows


def spring_forces(doc: Document, case: str, node: str) -> np.ndarray:
    """Forces of all springs at a node (joint springs and lumped line / area springs)."""
    return doc.analysis.spring_forces(case, node)


def t_base_reactions(doc: Document, cases=None) -> Table:
    a = doc.analysis
    h = ["Case", "Step", "Total FX", "Total FY", "Total FZ", "MX", "MY", "MZ"]
    rows = []
    for c in _cases(doc, cases):
        for step, v in _steps(doc, c, a.base_reaction(c, springs=True)):
            rows.append([c, step, *map(float, v)])
    return h, rows


def t_frame_forces(doc: Document, cases=None, n_stations: int = 5) -> Table:
    a = doc.analysis
    h = ["Frame", "Case", "Step", "Station", "P", "V2", "V3", "T", "M2", "M3"]
    rows = []
    for c in _cases(doc, cases):
        for f in natsorted(doc.model.frames):
            for x in np.linspace(*a.elements[f].clear, n_stations):
                for step, v in _steps(doc, c, a.frame_forces_at(c, f, x, relative=False)):
                    rows.append([f, c, step, float(x), *map(float, v)])
    return h, rows


def t_link_forces(doc: Document, cases=None) -> Table:
    a = doc.analysis
    h = ["Link", "Case", "Step", "P", "V2", "V3", "T", "M2", "M3"]
    rows = []
    for c in _cases(doc, cases):
        for n in natsorted(doc.model.links):
            for step, v in _steps(doc, c, a.link_forces(c, n)):
                rows.append([n, c, step, *map(float, v)])
    return h, rows


def t_shell_forces(doc: Document, cases=None) -> Table:
    a = doc.analysis
    h = ["Shell", "Case", "Step", "Point", *SHELL_COMPONENTS]
    rows = []
    for c in _cases(doc, cases):
        env = doc.is_envelope(c)
        for s in natsorted(doc.model.shells):
            nodes = doc.model.shells[s].nodes
            for where, label in [("center", "Center")] + [(k, nodes[k]) for k in range(4)]:
                r = a.shell_forces(c, s, where)
                steps = [("Max", r[0]), ("Min", r[1])] if env else [("", r)]
                for step, d in steps:
                    rows.append([s, c, step, label, *(float(d[k]) for k in SHELL_COMPONENTS)])
    return h, rows


INPUT_TABLES: Dict[str, Callable] = {
    "Nodes": t_nodes,
    "Frames (beams, columns)": t_frames,
    "Shells (slabs, walls)": t_shells,
    "Materials": t_materials,
    "Frame sections": t_sections,
    "Shell sections": t_shell_sections,
    "Load cases": t_load_cases,
    "Load combinations": t_combinations,
    "Loads": t_loads,
}
RESULT_TABLES: Dict[str, Callable] = {
    "Joint displacements": t_displacements,
    "Support reactions": t_reactions,
    "Base reactions": t_base_reactions,
    "Frame forces": t_frame_forces,
    "Shell forces": t_shell_forces,
}
# Link tables: listed only for models that have links (see input_tables / result_tables)
LINK_INPUT_TABLES: Dict[str, Callable] = {
    "Links": t_links,
    "Link properties": t_link_properties,
}
LINK_RESULT_TABLES: Dict[str, Callable] = {
    "Link forces": t_link_forces,
}


def t_node_masses(doc: Document, cases=None) -> Table:
    """Masses given to nodes (without those of the elements and the loads)."""
    m = doc.model
    return ["Node", "Mass"], [[n, m.nodes[n].mass] for n in natsorted(m.nodes) if m.nodes[n].mass]


def t_mass_source(doc: Document, cases=None) -> Table:
    s = doc.model.mass_source
    return ["Mass from", "Factor"], ([["Elements and joint masses", 1.0]] if s.elements else []) + [[k, f] for k, f in s.loads.items()]


def t_spectra(doc: Document, cases=None) -> Table:
    """The design spectra with their values, the tables point by point."""
    rows = []
    for s in doc.model.spectra.values():
        if s.kind == "table":
            rows += [[s.name, "Table", "", "", "", "", "", "", t, a] for t, a in s.points]
        elif s.kind == "asce7-16":
            rows.append([s.name, s.code, "", "", "", "", "", f"SDS = {s.SDS:g}, SD1 = {s.SD1:g}, TL = {s.TL:g} s", "", ""])
        else:
            own = "" if s.soil is None else "S = {:g}, TB = {:g} s, TC = {:g} s, TD = {:g} s".format(*s.soil)
            rows.append([s.name, s.code, s.ag, s.ground, s.shape, s.q, s.beta, own, "", ""])
    return ["Spectrum", "Kind", "ag / g", "Ground type", "Spectrum type", "q", "beta", "Other values", "Period T (s)", "Sa / g"], rows


def t_spectrum_cases(doc: Document, cases=None) -> Table:
    h = ["Response spectrum case", "Direction", "Spectrum", "Factor", "Modes", "Damping", "Directions", "Eccentricity", "qd", "nu",
         "Non-structural elements"]
    return h, [[c.name, d, s, f, c.modal, c.damping, c.directional, c.eccentricity, "= q" if c.qd is None else c.qd, c.nu,
                c.nonstructural]
               for c in doc.model.spectrum_cases.values() for d, (s, f) in c.spectra.items()]


def t_modes(doc: Document, cases=None) -> Table:
    """Periods and effective masses of the modes as parts of the mass that can move, with their sums."""
    r = doc.analysis.modal
    h = ["Mode", "Period (s)", "Frequency (Hz)", "Mass X", "Mass Y", "Mass Z", "Sum X", "Sum Y", "Sum Z"]
    total = np.cumsum(r.mass_ratios, axis=0)
    return h, [[k + 1, float(r.periods[k]), float(r.frequencies[k]), *map(float, r.mass_ratios[k]), *map(float, total[k])]
               for k in range(len(r.omega))]


def t_masses(doc: Document, cases=None) -> Table:
    """Mass of every node in the free vibration, from the mass source."""
    at = doc.analysis.node_index
    return ["Node", "Mass"], [[n, float(doc.analysis.modal.mass[at[n]])] for n in natsorted(at)]


def t_storey_forces(doc: Document, cases=None) -> Table:
    """Storey forces and torsion moments of the accidental eccentricity."""
    rows = []
    for c in _cases(doc, cases):
        r = doc.analysis.spectral.get(c)
        for d, forces in (r.storey_forces if r else {}).items():
            rows += [[c, d, f, F, r.floor_moments[d][f]] for f, F in forces.items()]
    return ["Case", "Direction", "Rigid floor", "Storey force", "Torsion moment"], rows


def t_storey_drifts(doc: Document, cases=None) -> Table:
    """Storey drifts of the response spectrum cases, checked to TCVN 9386-1:2025 4.4.3.2."""
    h = ["Case", "Rigid floor", "Below", "Direction", "Storey height", "Drift dr", "Average dr", "nu dr / h", "Limit", "Ratio", "Status",
         "Note"]
    a = doc.analysis
    return h, [[_blank(v) for v in (r.case, r.floor, r.below, r.direction, r.height, r.drift, r.average, r.reduced, r.limit, r.ratio,
                                    r.status, r.note)] for c in _cases(doc, cases) if c in a.spectral for r in storey_drifts(a, c)]


def t_storey_stability(doc: Document, cases=None) -> Table:
    """P-Delta sensitivity of the storeys in combinations with an earthquake, TCVN 9386-1:2025 4.4.2.2."""
    h = ["Combination", "Earthquake", "Rigid floor", "Below", "Direction", "Storey height", "Ptot", "Vtot", "Average dr", "theta", "Status",
         "Note"]
    a = doc.analysis
    return h, [[_blank(v) for v in (r.combination, r.case, r.floor, r.below, r.direction, r.height, r.gravity, r.shear, r.drift, r.theta,
                                    r.status, r.note)] for c in _cases(doc, cases) if c in a.ranges for r in storey_stability(a, c)]


def _blank(v):
    return "" if v is None else v


EARTHQUAKE_RESULT_TABLES: Dict[str, Callable] = {"Modes and mass ratios": t_modes, "Masses in the free vibration": t_masses,
                                                 "Accidental torsion": t_storey_forces, "Storey drifts": t_storey_drifts,
                                                 "Storey P-Delta sensitivity": t_storey_stability}
EARTHQUAKE_INPUT_TABLES: Dict[str, Callable] = {"Joint masses": t_node_masses, "Mass source": t_mass_source, "Response spectra": t_spectra,
                                                "Response spectrum cases": t_spectrum_cases}


def t_groups(doc: Document, cases=None) -> Table:
    """One row per group member."""
    h = ["Group", "Object type", "Object"]
    labels = {"node": "Joint", "frame": "Frame", "shell": "Shell", "link": "Link"}
    return h, [[g.name, labels[k], n] for g in doc.model.groups.values() for k, n in g.members()]


GROUP_INPUT_TABLES: Dict[str, Callable] = {"Groups": t_groups}


def t_frame_design(doc: Document, cases=None) -> Table:
    """Design data of the frames that have some (the others use the defaults)."""
    h = ["Frame", "K major", "Unbraced ratio major", "K minor", "Unbraced ratio minor", "K LTB",
         "Unbraced ratio LTB", "C1", "Cb", "Laterally restrained", "Braced major", "Braced minor"]
    rows = []
    for name in natsorted(doc.model.frame_design):
        d = doc.model.frame_design[name]
        rows.append([name, d.k_major, d.l_major, d.k_minor, d.l_minor, d.k_ltb, d.l_ltb,
                     *("" if v is None else v for v in (d.C1, d.Cb)),
                     _yn(d.ltb_restrained), _yn(d.braced_major), _yn(d.braced_minor)])
    return h, rows


def t_frame_warping(doc: Document, cases=None) -> Table:
    """Warping conditions at the frame ends (torsion of I-sections), for the frames with design data."""
    rows = []
    for name in natsorted(doc.model.frame_design):
        d = doc.model.frame_design[name]
        rows.append([name, WARPING_LABELS[d.warping_i], WARPING_LABELS[d.warping_j]])
    return ["Frame", "Warping end I", "Warping end J"], rows


def t_frame_tcvn(doc: Document, cases=None) -> Table:
    """Design data used only by the TCVN 5575 checks, for the frames with design data."""
    rows = []
    for name in natsorted(doc.model.frame_design):
        d = doc.model.frame_design[name]
        rows.append([name, d.gamma_c, LOAD_FLANGE_LABELS[d.ltb_load_flange], "" if d.psi_b is None else d.psi_b])
    return ["Frame", "Working condition factor", "Loads act on", "Factor psi (Annex F)"], rows


DESIGN_INPUT_TABLES: Dict[str, Callable] = {"Frame design data": t_frame_design,
                                            "Frame design data TCVN": t_frame_tcvn,
                                            "Frame warping conditions": t_frame_warping}


def t_shell_modifiers(doc: Document, cases=None) -> Table:
    """Property modifiers of the shells that have some (the others: all factors 1)."""
    m = doc.model
    return (["Shell", *SHELL_MODIFIER_NAMES],
            [[n, *m.shells[n].modifiers] for n in natsorted(m.shells) if has_modifiers(m.shells[n])])


def t_end_offsets(doc: Document, cases=None) -> Table:
    """End length offsets of the frames that have some."""
    m = doc.model
    return (["Frame", "Offset i", "Offset j", "Rigid zone factor"],
            [[n, m.frames[n].offset_i, m.frames[n].offset_j, m.frames[n].rigid_zone]
             for n in natsorted(m.frames) if m.frames[n].has_offsets])


def t_diaphragms(doc: Document, cases=None) -> Table:
    return ["Rigid floor", "Node"], [[d.name, n] for d in doc.model.diaphragms.values() for n in d.nodes]


def constraint_text(c) -> str:
    """What a joint constraint holds, for tables and lists."""
    if c.kind in AXIS_KINDS:
        return f"axis {c.axis}"
    names = ("U1", "U2", "U3", "R1", "R2", "R3") if c.kind == "local" else DOF_NAMES
    held = ", ".join(n for n, v in zip(names, c.dofs) if v)
    return held + (f"; tolerance {c.tolerance:g}" if c.kind == "weld" else "")


def t_constraints(doc: Document, cases=None) -> Table:
    return ["Joint constraint", "Type", "Holds", "Node"], [[c.name, c.kind.capitalize(), constraint_text(c), n]
                                                           for c in doc.model.constraints.values() for n in c.nodes or ("",)]


def t_frame_modifiers(doc: Document, cases=None) -> Table:
    """Property modifiers of the frames that have some (the others: all factors 1)."""
    m = doc.model
    return (["Frame", *MODIFIER_NAMES],
            [[n, *m.frames[n].modifiers] for n in natsorted(m.frames) if has_modifiers(m.frames[n])])


def t_joint_patterns(doc: Document, cases=None) -> Table:
    m = doc.model
    return ["Joint pattern", "Node", "Value"], [[p, n.name, n.patterns[p]] for p in m.joint_patterns
                                                for n in m.nodes.values() if p in n.patterns]


MODIFIER_INPUT_TABLES: Dict[str, Callable] = {"Frame property modifiers": t_frame_modifiers}
MODELLING_INPUT_TABLES: Dict[str, Callable] = {"Nonprismatic sections": t_nonprismatic,
                                                "Shell property modifiers": t_shell_modifiers,
                                               "Frame end offsets": t_end_offsets, "Rigid floors": t_diaphragms, "Joint constraints": t_constraints,
                                               "Joint patterns": t_joint_patterns}


def input_tables(doc: Document) -> Dict[str, Callable]:
    """Input tables available for the document's model."""
    out = dict(INPUT_TABLES)
    if doc.model.links or doc.model.link_properties:
        out.update(LINK_INPUT_TABLES)
    if doc.model.groups:
        out.update(GROUP_INPUT_TABLES)
    if doc.model.frame_design:
        out.update(DESIGN_INPUT_TABLES)
    if any(has_modifiers(f) for f in doc.model.frames.values()):
        out.update(MODIFIER_INPUT_TABLES)
    out.update({k: f for k, f in MODELLING_INPUT_TABLES.items() if f(doc)[1]})
    if doc.model.spectra or doc.run_modes or any(n.mass for n in doc.model.nodes.values()):
        out.update({k: f for k, f in EARTHQUAKE_INPUT_TABLES.items() if f(doc)[1]})
    return out


def t_design_summary(doc: Document, cases=None) -> Table:
    """One row per checked member (Design > Start Design Check)."""
    if doc.design is None:
        raise RuntimeError("The design check has not been run")
    return summary_table(doc.design)


def t_reinforcement(doc: Document) -> Table:
    """Needed and given reinforcement of the checked concrete members."""
    if doc.design is None:
        raise RuntimeError("The design check has not been run")
    return reinforcement_table(doc.design)


DESIGN_SUMMARY = "Design summary"
REINFORCEMENT = "Reinforcement"
DESIGN_RESULT_TABLES: Dict[str, Callable] = {DESIGN_SUMMARY: t_design_summary, REINFORCEMENT: t_reinforcement}


def result_tables(doc: Document) -> Dict[str, Callable]:
    """Result tables available for the document's model."""
    out = dict(RESULT_TABLES)
    if doc.model.links:
        out.update(LINK_RESULT_TABLES)
    if doc.analysis is not None and doc.analysis.modal is not None:
        a = doc.analysis
        empty = {t_storey_forces: not any(r.storey_forces for r in a.spectral.values()), t_storey_drifts: not a.spectral,
                 t_storey_stability: not a.ranges}
        out.update({k: f for k, f in EARTHQUAKE_RESULT_TABLES.items() if not empty.get(f)})
    if doc.design is not None:
        out.update(DESIGN_RESULT_TABLES)
        if not reinforcement_table(doc.design)[1]:
            del out[REINFORCEMENT]
    return out


def build_table(doc: Document, name: str, cases=None, n_stations: int = 5) -> Table:
    inputs = {**INPUT_TABLES, **LINK_INPUT_TABLES, **GROUP_INPUT_TABLES,
              **DESIGN_INPUT_TABLES, **MODIFIER_INPUT_TABLES, **MODELLING_INPUT_TABLES, **EARTHQUAKE_INPUT_TABLES}
    if name in inputs:
        return inputs[name](doc)
    if doc.analysis is None:
        raise RuntimeError("Analysis has not been run")
    if name in DESIGN_RESULT_TABLES:
        return DESIGN_RESULT_TABLES[name](doc)
    if name == "Frame forces":
        return _clean(t_frame_forces(doc, cases, n_stations))
    return _clean({**RESULT_TABLES, **LINK_RESULT_TABLES, **EARTHQUAKE_RESULT_TABLES}[name](doc, cases))


def _clean(table: Table) -> Table:
    """Set very small numbers caused by round-off (1e-15...) to 0, column by column."""
    h, rows = table
    if not rows:
        return table
    for k in range(len(h)):
        col = [r[k] for r in rows if isinstance(r[k], float)]
        if not col:
            continue
        lim = 1e-9 * max(abs(v) for v in col)
        for r in rows:
            if isinstance(r[k], float) and abs(r[k]) < lim:
                r[k] = 0.0
    return h, rows


def export_excel(path: str, doc: Document, names: Sequence[str], cases=None,
                 n_stations: int = 5) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="2F5D8A")
    for name in names:
        h, rows = build_table(doc, name, cases, n_stations)
        title = name.replace("(", "").replace(")", "").replace(",", "")[:31]
        ws = wb.create_sheet(title)
        ws.append(h)
        for c in ws[1]:
            c.font = head_font
            c.fill = head_fill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for r in rows:
            ws.append(r)
        for k, col in enumerate(h, start=1):
            width = max([len(str(col))] + [len(_fmt(r[k - 1])) for r in rows[:200]]) + 2
            ws.column_dimensions[get_column_letter(k)].width = min(max(width, 8), 40)
            for r in ws.iter_rows(min_row=2, min_col=k, max_col=k):
                if isinstance(r[0].value, float):
                    r[0].number_format = "0.000" if col in ("X", "Y", "Z", "Station", "Length", "Ratio") \
                        else "0.000E+00" if col in ("UX", "UY", "UZ", "RX", "RY", "RZ", "E", "A",
                                                    "I2", "I3", "J", "As2", "As3", "G") \
                        else "0.00"
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    info = wb.create_sheet("Info", 0)
    info.append(["Model", doc.model.name])
    info.append(["File", doc.path or ""])
    info.append(["Software", APP_NAME])
    info.append(["Units", f"{doc.model.units}, °{doc.model.temperature_unit}" if doc.model.units else
                 "Not declared (as entered by the user)"])
    info.column_dimensions["A"].width = 14
    info.column_dimensions["B"].width = 60
    wb.save(path)


def _fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


# ---------------------------------------------------------------------------
# Deformed shapes and diagrams
# ---------------------------------------------------------------------------
def frame_axes(doc: Document, frame: str) -> Tuple[np.ndarray, float]:
    m = doc.model
    f = m.frames[frame]
    return local_axes(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz, f.angle)


def frame_diagram(doc: Document, case: str, frame: str, comp: str, n: int = 21):
    """Values of one force component along a frame. Returns (x, values) or
    (x, max, min) for an envelope combination."""
    a = doc.analysis
    k = FRAME_COMPONENTS.index(comp)
    L = a.elements[frame].L
    lo, hi = a.elements[frame].clear            # forces are given between the faces
    xs = _stations(doc, case, frame, L, n)
    if a.elements[frame].has_offsets:
        xs = np.array(sorted({lo, hi, *(x for x in xs if lo < x < hi)}))
    vals = np.array([a.frame_forces_at(case, frame, x, relative=False) for x in xs])
    if doc.is_envelope(case):
        return xs, vals[:, 0, k], vals[:, 1, k]
    return xs, vals[:, k]


def diagram_position(at: np.ndarray, diagrams, radius: float):
    """(frame, x) of the diagram under a point of the screen, or None. diagrams: (frame, stations, points of the member
    axis on the screen, points of the curve on the screen). A diagram is also hit within ``radius`` of the member."""
    best, near = None, radius
    for f, xs, B, C in diagrams:
        a, b, c, d = B[:-1], B[1:], C[1:], C[:-1]               # corners of the parts between two stations
        ab = b - a
        t = np.clip(np.einsum("ij,ij->i", at - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-12), 0.0, 1.0)
        dist = np.linalg.norm(a + t[:, None] * ab - at, axis=1)
        k = int(np.argmin(dist))
        if dist[k] <= near:
            best, near = (f, float(xs[k] + t[k] * (xs[k + 1] - xs[k]))), dist[k]
    if best:
        return best
    for f, xs, B, C in diagrams:
        a, b, c, d = B[:-1], B[1:], C[1:], C[:-1]
        side = np.array([(q - p)[:, 0] * (at - p)[:, 1] - (q - p)[:, 1] * (at - p)[:, 0]
                         for p, q in ((a, b), (b, c), (c, d), (d, a))])
        hit = np.flatnonzero((side >= 0).all(0) | (side <= 0).all(0))
        for k in hit:
            # distances to the two ordinates that bound the part
            u, v = (abs(s) / max(np.linalg.norm(q - p), 1e-12) for s, p, q in
                    ((side[3, k], d[k], a[k]), (side[1, k], b[k], c[k])))
            if u + v > 0.0:
                return f, float(xs[k] + u / (u + v) * (xs[k + 1] - xs[k]))
    return None


def frame_value_text(doc: Document, case: str, frame: str, comp: str, x: float) -> str:
    """Force component at a distance x from end i, as shown next to the mouse."""
    u, k = load_units(doc.model), FRAME_COMPONENTS.index(comp)
    v = doc.analysis.frame_forces_at(case, frame, x, relative=False)
    unit = u["moment"] if comp in ("T", "M2", "M3") else u["force"]
    value = f"max {v[0][k]:.5g}, min {v[1][k]:.5g}" if doc.is_envelope(case) else f"{v[k]:.5g}"
    return f"{frame}, x = {x:.3f} {u['length']}\n{comp} = {value} {unit}"


def _stations(doc: Document, case: str, frame: str, L: float, n: int) -> np.ndarray:
    xs = list(np.linspace(0.0, L, n))
    m = doc.model
    names = [case]
    if case in m.combinations:
        names = _leaf_cases(m, case)
    eps = L * 1e-6
    for c in names:
        lc = m.load_cases.get(c)
        if lc is None:
            continue
        for l in lc.point:
            if l.frame == frame:
                x = l.position * L if l.relative else l.position
                xs += [max(x - eps, 0.0), min(x + eps, L)]
    return np.array(sorted(set(xs)))


def _leaf_cases(m, name: str, seen=None) -> List[str]:
    seen = seen or set()
    if name in seen:
        return []
    seen.add(name)
    if name not in m.combinations:
        return [name]
    out = []
    for k in m.combinations[name].factors:
        out += _leaf_cases(m, k, seen)
    return out


def frame_deflection(doc: Document, case: str, frame: str, n: int = 21):
    """Displacements (global) at points along a frame, including span loads.

    Deflections in the 1-2 and 1-3 planes are computed by integrating the curvature
    M/EI twice, then matching the end displacements. Returns (x, n x 3).
    """
    a = doc.analysis
    m = doc.model
    f = m.frames[frame]
    el = a.elements[frame]
    R, L = frame_axes(doc, frame)
    ui = R @ a.displacement(case, f.node_i)[:3]
    uj = R @ a.displacement(case, f.node_j)[:3]
    xs = _stations(doc, case, frame, L, n)
    if el.has_offsets:          # stations at the ends of the rigid zones
        xs = np.array(sorted({*xs, *el.flexible_range("2"), *el.flexible_range("3")}))
    if frame in a.profiles:     # both sides of a step between two segments
        eps = 1e-6 * L
        xs = np.array(sorted({*xs, *(x + s for x in a.profiles[frame].breaks[1:-1] for s in (-eps, eps))}))
    EI = np.array([el.rigidity(x)[[5, 4]] for x in xs])
    F = np.array([a.frame_forces_at(case, frame, x, relative=False) for x in xs])
    t = xs / L
    free = np.broadcast_to(a.frame_free_strain(case, frame), (2, 3))
    free = free[0] + np.outer(t, free[1] - free[0])
    out = np.zeros((len(xs), 3))
    out[:, 0] = ui[0] + (uj[0] - ui[0]) * t
    # the centroid also moves because the section twists about its shear centre
    twist = np.zeros(len(xs))
    y2, y3 = el.shear_centre
    if y2 or y3:
        T = F[:, 3] / el.c[3]
        twist = np.concatenate([[0.0], np.cumsum(0.5 * (T[1:] + T[:-1]) * np.diff(xs))])
    curvature = F[:, [5, 4]] / EI
    if el.I23:              # both moments bend the member in both planes
        curvature = F[:, [5, 4]] @ (el._bend[::-1, ::-1] * [[1.0, -1.0], [-1.0, 1.0]])
    for comp in (1, 2):
        # minus the thermal strain per unit length along axis 2 / 3: free curvature
        kappa = curvature[:, comp - 1] - free[:, comp]  # sign checked with a simple beam and a cantilever
        if el.has_offsets:
            # the rigid zones turn with the nodes, the part between them bends
            p, q = el.flexible_range("2" if comp == 1 else "3")
            turn = [(R @ a.displacement(case, nd)[3:])[2 if comp == 1 else 1] * (1.0 if comp == 1 else -1.0)
                    for nd in (f.node_i, f.node_j)]
            vi, vj = ui[comp] + turn[0] * p, uj[comp] - turn[1] * (L - q)
            mid = (xs >= p) & (xs <= q)
            w = _integrate2(xs[mid], kappa[mid])
            s = (xs[mid] - p) / (q - p)
            out[:, comp] = np.where(xs < p, ui[comp] + turn[0] * xs, uj[comp] - turn[1] * (L - xs))
            out[mid, comp] = w + vi + (vj - vi - w[-1]) * s
            continue
        w = _integrate2(xs, kappa) + (y3 if comp == 1 else -y2) * twist
        w = w - w[0]
        lin = ui[comp] + (uj[comp] - ui[comp] - w[-1]) * t
        out[:, comp] = w + lin
    return xs, out @ R


def _integrate2(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    th = np.concatenate([[0.0], np.cumsum(0.5 * (k[1:] + k[:-1]) * np.diff(x))])
    return np.concatenate([[0.0], np.cumsum(0.5 * (th[1:] + th[:-1]) * np.diff(x))])
