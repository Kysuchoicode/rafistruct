"""Storey drifts of response spectrum cases and their checks to TCVN 9386-1:2025 (roadmap step 15.3).

- 4.3.4 (4.23): displacements of the design earthquake ds = qd de, with de from the analysis with the design spectrum. qd = q
  unless the case gives its own. The upper bound of 4.3.4 (ds of the elastic spectrum) is not used: on the safe side.
- 4.4.3.2(1) (4.31) to (4.33): limitation of the storey drift, dr nu <= 0.005, 0.0075 or 0.010 h.
- 4.4.2.2(2) to (4) (4.28): sensitivity to the P-Delta effect, theta = Ptot dr / (Vtot h).

EN 1998-1:2004 has the same clauses, equations and limits (nu: its recommended values), so its spectrum is checked the same way.

A storey lies between a rigid floor and the rigid floor (or the supports) below it. Every value is worked out mode by mode and then
combined: the difference of two combined displacements is not a drift. A storey goes on to the next rigid floor, so
``open_levels`` finds the levels without one: they get a row "not supported", and so does a storey that goes past such a level.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .design.results import FAIL, NOT_SUPPORTED, PASS
from .model import Model, SpectrumCase

if TYPE_CHECKING:
    from .analysis import Analysis

DIRECTIONS = ("X", "Y")
# TCVN 9386-1:2025 4.4.3.2(1): non-structural elements -> largest dr nu / h
DRIFT_LIMITS = {"brittle": 0.005, "ductile": 0.0075, "none": 0.010}      # (4.31), (4.32), (4.33)
THETA_NEGLECT, THETA_AMPLIFY, THETA_MAX = 0.1, 0.2, 0.3                   # 4.4.2.2(2), (3), (4)
SECOND_ORDER = "second-order effects needed"
SUPPORTS = "supports"


@dataclass
class DriftRow:
    """Storey drift in one direction. Lengths in model units; None: not worked out, see note."""

    case: str
    floor: str
    below: str                      # rigid floor below, or "supports"
    direction: str
    status: str                     # "pass", "fail" or "not supported"
    note: str = ""
    height: Optional[float] = None
    drift: Optional[float] = None           # dr = difference of ds, largest over the nodes of the floor
    average: Optional[float] = None         # dr in the middle of the floor
    reduced: Optional[float] = None         # nu dr / h
    limit: Optional[float] = None           # its limit, 4.4.3.2(1)
    ratio: Optional[float] = None


@dataclass
class StabilityRow:
    """Interstorey drift sensitivity coefficient theta (4.28) of one storey in one direction, for a combination."""

    combination: str
    case: str
    floor: str
    below: str
    direction: str
    status: str                     # "pass", "second-order effects needed", "fail" or "not supported"
    note: str = ""
    height: Optional[float] = None
    gravity: Optional[float] = None         # Ptot
    shear: Optional[float] = None           # Vtot
    drift: Optional[float] = None           # dr, average of the floor
    theta: Optional[float] = None


@dataclass
class OpenLevel:
    """A level of the structure without a rigid floor."""

    z: float
    nodes: List[str]
    why: str


@dataclass
class _Storey:
    floor: str
    below: Optional[str]            # None: supports
    nodes: List[str]                # nodes of the floor where the drift is taken
    height: float
    bottom: float                   # elevation of the lower end
    whole: bool                     # the only storey between these levels, over the whole floor
    fixed: Tuple[bool, bool] = (True, True)      # the lower end cannot move along X, Y (supports)


def open_levels(m: Model) -> List[OpenLevel]:
    """Levels that no rigid floor holds together, from top to bottom: horizontal frames and shells that are connected with each
    other, but with no node of a rigid floor. Foundations are left out: parts on supports or springs with nothing below them, and
    parts whose nodes are all fixed in plan. The top of the structure is one too if it is higher than all of these levels
    (inclined roof)."""
    if not m.nodes:
        return []
    names = list(m.nodes)
    at = {n: k for k, n in enumerate(names)}
    xyz = np.array([n.xyz for n in m.nodes.values()], float)
    z = xyz[:, 2]
    tol = 1e-6 * max(float(np.ptp(xyz, axis=0).max()), 1e-300)
    elements = [[at[n] for n in e] for e in (*((f.node_i, f.node_j) for f in m.frames.values()), *(s.nodes for s in m.shells.values()),
                                             *((x.node_i, x.node_j) for x in m.links.values() if x.node_j is not None))]
    horizontal = [e for e in elements[:len(m.frames) + len(m.shells)] if np.ptp(z[e]) <= tol]
    floors = [[at[n] for n in d.nodes] for d in m.diaphragms.values()]
    pairs = np.array([(e[0], k) for e in (*horizontal, *floors) for k in e[1:]], int).reshape(-1, 2)
    part = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(names),) * 2), directed=False)[1]
    lowest = z.copy()                               # lowest end of the elements at every node
    for e in elements:
        lowest[e] = np.minimum(lowest[e], z[e].min())
    fixed = np.array([all(r or not a for r, a in zip(n.restraint[:2], m.active_dofs[:2])) for n in m.nodes.values()], bool)
    held = np.array([any(n.restraint[:2]) or any(n.spring[:2]) or n.spring_coupled is not None for n in m.nodes.values()], bool)
    held[[at[n] for x in m.line_springs for n in (m.frames[x.frame].node_i, m.frames[x.frame].node_j)]] = True
    held[[at[n] for x in m.area_springs for n in m.shells[x.shell].nodes]] = True
    held[[at[x.node_i] for x in m.links.values() if x.node_j is None]] = True
    covered = {part[k] for f in floors for k in f}
    members: Dict[int, List[int]] = {}
    for k in sorted({k for e in horizontal for k in e}):
        if part[k] not in covered:
            members.setdefault(part[k], []).append(k)
    out = []
    for nodes in members.values():
        if fixed[nodes].all() or held[nodes].any() and (lowest[nodes] >= z[nodes] - tol).all():
            continue
        out.append(OpenLevel(float(z[nodes].max()), [names[k] for k in nodes], "this level has no rigid floor"))
    used = sorted({k for e in elements for k in e})
    known = [x.z for x in out] + [float(z[f].max()) for f in floors]
    if used and known and z[used].max() > max(known) + tol:
        top = float(z[used].max())
        out.append(OpenLevel(top, [names[k] for k in used if z[k] >= top - tol],
                             "the structure goes on above the highest level, up to here, without a rigid floor"))
    return sorted(out, key=lambda x: -x.z)


def _open_name(x: OpenLevel) -> str:
    return f"none (Z = {x.z:g})"


def _passed(m: Model, s: _Storey, levels: List[OpenLevel]) -> Tuple[str, str]:
    """(reason, note) for the levels without a rigid floor inside a storey. Reason: one of them is as large in plan as the
    storey, so the values would be averages of several storeys. Note: it only takes a part of the plan (landing, lintel)."""
    P = np.array([m.nodes[n].xyz[:2] for n in s.nodes], float)
    lo, hi = P.min(axis=0), P.max(axis=0)
    tol = 1e-6 * max(s.height, float((hi - lo).max()))
    whole, partly = [], []
    for z in sorted({x.z for x in levels if s.bottom + tol < x.z < s.bottom + s.height - tol}):
        parts = [np.array([m.nodes[n].xyz[:2] for n in x.nodes], float) for x in levels if x.z == z]
        parts = [p for p in parts if (p.max(axis=0) >= lo - tol).all() and (p.min(axis=0) <= hi + tol).all()]
        if not parts:
            continue
        p = np.vstack(parts)
        (whole if (p.min(axis=0) <= lo + tol).all() and (p.max(axis=0) >= hi - tol).all() else partly).append(f"Z = {z:g}")
    return (f"goes past {', '.join(whole)} without a rigid floor: the drift of each storey is not known" if whole else "",
            f"goes past {', '.join(partly)} without a rigid floor in a part of the plan" if partly else "")


def displacement_factors(an: "Analysis", case: SpectrumCase) -> Dict[str, float]:
    """qd of (4.23) for every direction of a case. ValueError for a table without qd: its q is not known; and for ASCE 7-16, which has
    its own displacements and limits (12.8.6, 12.12) that are not mixed with these."""
    out = {}
    for d, (name, _) in case.spectra.items():
        s = an.model.spectra[name]
        if s.kind == "asce7-16":
            raise ValueError(f"spectrum '{name}' is of ASCE 7-16: storey drifts to its 12.8.6 and 12.12 are not supported")
        if case.qd is None and s.kind == "table":
            raise ValueError(f"spectrum '{name}' is a table, so its q is not known: give the displacement factor qd in the case")
        out[d] = s.q if case.qd is None else case.qd
    return out


def _held(an: "Analysis") -> np.ndarray:
    """nodes x 2: held by a support or a spring along X, Y. Members have no forces when all nodes move alike: what is left
    are the springs and links to the ground."""
    out = np.array([n.restraint[:2] for n in an.model.nodes.values()], bool)
    size = abs(an.K)
    for d in range(2):
        e = np.zeros(an.n_dof)
        e[d::6] = 1.0
        force, scale = np.abs((an.K @ e).reshape(-1, 6)[:, d]), (size @ e).reshape(-1, 6)[:, d]
        out[:, d] |= force > 1e-9 * np.maximum(scale, 1e-300)
    return out


def _storeys(an: "Analysis") -> Tuple[List[_Storey], Dict[str, str]]:
    """The storeys from top to bottom, and floors for which no storey was found: floor -> reason."""
    m = an.model
    xyz = np.array([n.xyz for n in m.nodes.values()], float)
    names, at = list(m.nodes), an.node_index
    tol = 1e-6 * max(float(np.ptp(xyz, axis=0).max()), 1e-300)
    held = _held(an)
    rigid = np.array([n.restraint[:2] for n in m.nodes.values()], bool)
    floors = {f.name: [at[n] for n in f.nodes] for f in m.diaphragms.values()}
    level = {f: xyz[i[0], 2] for f, i in floors.items()}
    floor_of = {k: f for f, i in floors.items() for k in i}
    ends = np.array(sorted({*floor_of, *np.where(held.any(axis=1))[0]}), int)      # possible lower ends
    storeys, missing = [], {}
    for f in sorted(floors, key=lambda f: -level[f]):
        z = level[f]
        low = ends[xyz[ends, 2] < z - tol]
        if not low.size:
            continue                                # the lowest level itself
        groups: Dict[Optional[str], List[Tuple[int, int]]] = {}
        for k in floors[f]:
            on = low[np.abs(xyz[low, :2] - xyz[k, :2]).max(axis=1) <= tol]
            if on.size:
                e = on[np.argmax(xyz[on, 2])]
                groups.setdefault(floor_of.get(e), []).append((k, e))
        if not groups:                              # no node straight above another: inclined or offset columns
            top = low[xyz[low, 2] >= xyz[low, 2].max() - tol]
            below = {floor_of.get(e) for e in top}
            if len(below) > 1:
                missing[f] = "several rigid floors or supports at the level below, none of them under a node of this floor"
                continue
            groups[below.pop()] = [(floors[f][0], e) for e in top]
        for g, pairs in groups.items():
            bottom = max(xyz[e, 2] for _, e in pairs)
            between = [o for o in floors if o != f and bottom + tol < level[o] <= z + tol]
            same = [o for o in floors if o != g and abs(level[o] - bottom) <= tol]
            nodes = floors[f] if len(groups) == 1 else [k for k, _ in pairs]
            fixed = (True, True) if g is not None else tuple(bool(rigid[[e for _, e in pairs], d].all()) for d in range(2))
            storeys.append(_Storey(f, g, [names[k] for k in nodes], float(z - bottom), float(bottom),
                                   len(groups) == 1 and not between and not same, fixed))
    return storeys, missing


def _motion(an: "Analysis", name: str, floor: Optional[str], points: np.ndarray) -> np.ndarray:
    """UX, UY of a rigid floor at points of its plane (points x 2) in a linear result; 0 for supports."""
    if floor is None:
        return np.zeros_like(points)
    ref = an.model.diaphragms[floor].nodes[0]
    u, p = an._get(name).U[an._dofs(ref)], an.model.nodes[ref].xyz
    return np.column_stack([u[0] - u[5] * (points[:, 1] - p[1]), u[1] + u[5] * (points[:, 0] - p[0])])


def _drifts(an: "Analysis", case: str, s: _Storey, qd: Dict[str, float]) -> Tuple[np.ndarray, np.ndarray]:
    """dr along X, Y: largest over the nodes of the storey, and in the middle of the floor. The displacement of a rigid floor is
    linear over the plan, so the middle has the average of its opposite edges."""
    P = np.array([an.model.nodes[n].xyz[:2] for n in s.nodes], float)
    P = np.vstack([P, 0.5 * (P.min(axis=0) + P.max(axis=0))])
    v = an.spectral[case].value(lambda k: _motion(an, k, s.floor, P) - _motion(an, k, s.below, P), qd)
    return v[:-1].max(axis=0), v[-1]


def storey_drifts(an: "Analysis", case: str) -> List[DriftRow]:
    """Storey drifts of a response spectrum case along X and Y, with the check of 4.4.3.2(1)."""
    if case not in an.spectral:
        raise KeyError(f"'{case}' is not a response spectrum case with results")
    m, c = an.model, an.model.spectrum_cases[case]
    limit = DRIFT_LIMITS[c.nonstructural]
    if not m.diaphragms:
        return [DriftRow(case, "", "", "", NOT_SUPPORTED, "the model has no rigid floors (diaphragms), which define the storeys")]
    try:
        qd = displacement_factors(an, c)
    except ValueError as exc:
        return [DriftRow(case, "", "", "", NOT_SUPPORTED, str(exc))]
    storeys, missing = _storeys(an)
    levels = open_levels(m)
    rows = [DriftRow(case, f, "", "", NOT_SUPPORTED, why) for f, why in (*missing.items(), *((_open_name(x), x.why) for x in levels))]
    remarks = []
    if c.eccentricity == 0.0:
        remarks.append("without the accidental torsion that 4.3.4(2) requires")
    ratios = an.modal.mass_ratios
    for d in (d for d in c.spectra if d in DIRECTIONS):
        TC = m.spectra[c.spectra[d][0]].corner
        T1 = an.modal.periods[int(np.argmax(ratios[:, DIRECTIONS.index(d)]))]
        if c.qd is None and TC is not None and T1 < TC:
            remarks.append(f"T1 = {T1:.3g} s < TC along {d}: qd is generally larger than q (4.3.4(1)), give qd in the case")
    for s in storeys:
        below = s.below or SUPPORTS
        averaged, note = _passed(m, s, levels)
        remark = "; ".join([*remarks, *filter(None, (averaged, note))])
        largest, average = _drifts(an, case, s, qd)
        for k, d in enumerate(DIRECTIONS):
            if not m.active_dofs[k]:
                continue
            if not s.fixed[k]:
                rows.append(DriftRow(case, s.floor, below, d, NOT_SUPPORTED,
                                     f"the supports below can move along {d}: join them by a rigid floor", s.height))
                continue
            reduced = c.nu * float(largest[k]) / s.height
            if averaged and reduced <= limit:       # above the limit: at least one of the storeys is too
                rows.append(DriftRow(case, s.floor, below, d, NOT_SUPPORTED, averaged, s.height))
                continue
            rows.append(DriftRow(case, s.floor, below, d, PASS if reduced <= limit else FAIL, remark, s.height,
                                 float(largest[k]), float(average[k]), reduced, limit, reduced / limit))
    return rows


def _parts(an: "Analysis", name: str, factor: float = 1.0) -> List[Tuple[str, float]]:
    """The cases of a linear combination with their factors, combinations inside it opened."""
    if name not in an.model.combinations:
        return [(name, factor)]
    return [p for k, f in an.model.combinations[name].factors.items() for p in _parts(an, k, f * factor)]


def storey_stability(an: "Analysis", combination: str) -> List[StabilityRow]:
    """theta of (4.28) for a linear combination of gravity loads with one response spectrum case. Ptot: vertical loads of its
    static cases above the lower end of the storey; Vtot: shear of the storey from the inertia forces above it; dr: average of the
    floor. Only along the directions of the earthquake."""
    if combination not in an.ranges:
        raise KeyError(f"'{combination}' is not a linear combination with a response spectrum case")
    m = an.model

    def none(why, case="", floor="", below="", d="", height=None):
        return StabilityRow(combination, case, floor, below, d, NOT_SUPPORTED, why, height)
    parts = _parts(an, combination)
    quakes = sorted({k for k, _ in parts if k in an.spectral})
    if len(quakes) != 1:
        return [none("more than one response spectrum case: put the directions of the earthquake into one case", ", ".join(quakes))]
    case = quakes[0]
    static = [(k, f) for k, f in parts if k not in an.spectral]
    if not static:
        return [none("the combination has no gravity loads", case)]
    c = m.spectrum_cases[case]
    if not m.diaphragms:
        return [none("the model has no rigid floors (diaphragms), which define the storeys", case)]
    try:
        qd = displacement_factors(an, c)
    except ValueError as exc:
        return [none(str(exc), case)]
    z = np.array([n.z for n in m.nodes.values()])
    tol = 1e-6 * max(float(np.ptp([n.xyz for n in m.nodes.values()], axis=0).max()), 1e-300)
    held = _held(an)
    load = -sum(f * an._applied(k)[:, 2] for k, f in static)
    inertia = dict(zip(an.spectral[case].modes, an.modal.omega ** 2))
    storeys, missing = _storeys(an)
    levels = open_levels(m)
    rows = [none(why, case, f) for f, why in (*missing.items(), *((_open_name(x), x.why) for x in levels))]
    for s in storeys:
        averaged, remark = _passed(m, s, levels)
        above, below = z > s.bottom + tol, s.below or SUPPORTS
        P = float(load[above].sum())
        average = _drifts(an, case, s, qd)[1]

        def shear(k: str) -> np.ndarray:
            if k not in inertia:
                return np.zeros(2)                  # the accidental torsion is a pure moment about the vertical axis
            U = an._get(k).U.reshape(-1, 6)[above, :2]
            return inertia[k] * an.modal.mass[above] @ U
        V = an.spectral[case].value(shear)
        for i, d in enumerate(DIRECTIONS):
            if d not in c.spectra:
                continue
            if averaged:
                why = averaged
            elif not s.whole:
                why = "floors side by side or at half levels: the loads and the shear of this storey alone are not known"
            elif not s.fixed[i]:
                why = f"the supports below can move along {d}: join them by a rigid floor"
            elif held[above, i].any():
                why = f"supports or springs along {d} above the lower end of the storey take a part of the shear"
            elif V[i] <= 0.0:
                why = f"no storey shear along {d}"
            else:
                why = ""
            if why:
                rows.append(none(why, case, s.floor, below, d, s.height))
                continue
            theta = max(P, 0.0) * float(average[i]) / (float(V[i]) * s.height)       # (4.28)
            if theta <= THETA_NEGLECT:
                status, note = PASS, ""
            elif theta <= THETA_AMPLIFY:
                status, note = SECOND_ORDER, f"multiply the earthquake effects by 1 / (1 - theta) = {1.0 / (1.0 - theta):.3f} (4.4.2.2(3))"
            elif theta <= THETA_MAX:
                status, note = SECOND_ORDER, "theta > 0.2: the factor 1 / (1 - theta) is not enough (4.4.2.2(3))"
            else:
                status, note = FAIL, "theta must not exceed 0.3 (4.4.2.2(4))"
            note = "; ".join(filter(None, (note, remark)))
            rows.append(StabilityRow(combination, case, s.floor, below, d, status, note, s.height, P, float(V[i]),
                                     float(average[i]), theta))
    return rows
