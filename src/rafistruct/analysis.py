"""Analysis and results per load case / combination: static, free vibration and response spectrum."""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from functools import cached_property
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from . import input_check
from .constraints import title, transformation, warnings as constraint_warnings
from .dynamics import ModalResult, SpectralResult, free_vibration, spectral_case
from .element import FrameElement, LocalLoads
from .link import LinkElement, geometric_unit, grounded_geometric_unit
from .shell import NODE_XI_ETA, ShellElement
from .stability import factorise, free_movement, negative_movement
from .model import DOF_NAMES, Model
from .nonprismatic import Profile
from .wall import pinned_ends, rigid_bars

_DIRS_GLOBAL = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0),
                "GRAVITY": (0.0, 0.0, -1.0)}
_DIRS_LOCAL = {"1": 0, "2": 1, "3": 2}


SHELL_FORCES = ("F11", "F22", "F12", "M11", "M22", "M12", "V13", "V23")


class AnalysisError(RuntimeError):
    pass


def _dir_local(direction: str, R: np.ndarray) -> np.ndarray:
    d = direction.strip().upper()
    if d in _DIRS_LOCAL:
        v = np.zeros(3)
        v[_DIRS_LOCAL[d]] = 1.0
        return v
    if d in _DIRS_GLOBAL:
        return R @ np.array(_DIRS_GLOBAL[d])
    raise ValueError(f"Invalid load direction: '{direction}' (use 1,2,3,X,Y,Z,Gravity)")


def _dir_global(direction: str, R: np.ndarray, what: str) -> np.ndarray:
    """Unit vector (global) of a spring direction: local axis 1, 2, 3 (rows of R) or X, Y, Z."""
    d = str(direction).strip().upper()
    if d in _DIRS_LOCAL:
        return np.asarray(R[_DIRS_LOCAL[d]], float)
    if d in ("X", "Y", "Z"):
        return np.array(_DIRS_GLOBAL[d])
    raise ValueError(f"Invalid direction '{direction}' for {what} (use 1, 2, 3, X, Y, Z)")


@dataclass
class CaseResult:
    """Results of one load case (or linear combination)."""

    U: np.ndarray                         # global displacements, (n_nodes*6)
    reactions: np.ndarray                 # global reactions, (n_nodes*6)
    end_forces: Dict[str, np.ndarray]     # element end forces, local, 12
    loads: Dict[str, List[Tuple[float, LocalLoads]]]  # element loads with factors
    link_forces: Dict[str, np.ndarray] = field(default_factory=dict)  # link spring forces, 6
    # P-Delta cases (step 9.3a): per frame (factor, axial force N, local end displacements incl.
    # released DOFs) for the moment N (u(x) - u(0)) along the member
    pdelta: Dict[str, List[Tuple[float, float, np.ndarray]]] = field(default_factory=dict)
    # free thermal strain of the shells: [strain, strain per unit length along axis 3]
    shell_strains: Dict[str, np.ndarray] = field(default_factory=dict)
    # P-Delta cases: node -> forces on the node (2 x 6, global) from the P-Delta effect of its springs (row 0) and
    # one-joint links (row 1), see link.grounded_geometric_unit
    ground_pdelta: Dict[str, np.ndarray] = field(default_factory=dict)

    def scaled(self, k: float) -> "CaseResult":
        return CaseResult(self.U * k, self.reactions * k,
                          {n: f * k for n, f in self.end_forces.items()},
                          {n: [(s * k, l) for s, l in v] for n, v in self.loads.items()},
                          {n: f * k for n, f in self.link_forces.items()},
                          {n: [(s * k, N, d) for s, N, d in v] for n, v in self.pdelta.items()},
                          {n: e * k for n, e in self.shell_strains.items()},
                          {n: f * k for n, f in self.ground_pdelta.items()})

    def __add__(self, other: "CaseResult") -> "CaseResult":
        loads = {n: list(v) for n, v in self.loads.items()}
        for n, v in other.loads.items():
            loads.setdefault(n, []).extend(v)
        ef = dict(self.end_forces)
        for n, f in other.end_forces.items():
            ef[n] = ef.get(n, 0.0) + f
        lf = dict(self.link_forces)
        for n, f in other.link_forces.items():
            lf[n] = lf.get(n, 0.0) + f
        pd = {n: list(v) for n, v in self.pdelta.items()}
        for n, v in other.pdelta.items():
            pd.setdefault(n, []).extend(v)
        return CaseResult(self.U + other.U, self.reactions + other.reactions, ef, loads, lf, pd,
                          _add_strains(self.shell_strains, other.shell_strains),
                          _add_strains(self.ground_pdelta, other.ground_pdelta))


def _add_strains(a: Dict[str, np.ndarray], b: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    return {n: a.get(n, 0.0) + b.get(n, 0.0) for n in {**a, **b}}


def _ll_sum(parts) -> Optional[LocalLoads]:
    """Sum of factored member loads [(factor, LocalLoads or None)] (None when empty)."""
    out = LocalLoads()
    for k, ll in parts:
        if ll is None or k == 0.0:
            continue
        out.points += [(x, k * F, k * M) for x, F, M in ll.points]
        out.dists += [(a, b, k * w) for a, b, w in ll.dists]
        out.ramps += [(a, b, k * w) for a, b, w in ll.ramps]
        out.strains += [k * e for e in ll.strains]
    return None if out.empty() else out


def _merge_split(prev, glob_c, loc_c):
    """Member loads with global / local directions accumulated along a chain of cases."""
    out = dict(prev["split"]) if prev is not None else {}
    for n in set(glob_c) | set(loc_c):
        g0, l0 = out.get(n, (None, None))
        out[n] = (_ll_sum([(1.0, g0), (1.0, glob_c.get(n))]),
                  _ll_sum([(1.0, l0), (1.0, loc_c.get(n))]))
    return out


# Stiffness left beyond a tension / compression limit, as a fraction of EA/L. It
# keeps the structure stable when a member reaches its limit.
TC_RESIDUAL = 1e-6


def _tc_law(e: float, k: float, lim_c, lim_t):
    """Axial force, tangent stiffness and state of a frame with tension / compression limits
    (nonlinear elastic: unloading follows the same curve). e: axial elongation, k: EA/L."""
    N = k * e
    if lim_c is not None and N < -lim_c:
        return -lim_c + TC_RESIDUAL * (N + lim_c), TC_RESIDUAL * k, "c"
    if lim_t is not None and N > lim_t:
        return lim_t + TC_RESIDUAL * (N - lim_t), TC_RESIDUAL * k, "t"
    return N, k, "e"


def mode_name(k: int) -> str:
    """Name of the results of mode k (from 1): ``Analysis.displacement(mode_name(1), node)``."""
    return f"Mode {k}"


class _Triplets:
    """Entries of element matrices to be added to a sparse matrix."""

    def __init__(self):
        self.rows, self.cols, self.vals = [], [], []

    def add(self, dofs: np.ndarray, K: np.ndarray) -> None:
        rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
        self.add_flat(rr.ravel(), cc.ravel(), K.ravel())

    def add_flat(self, rows: np.ndarray, cols: np.ndarray, vals: np.ndarray) -> None:
        self.rows.append(rows)
        self.cols.append(cols)
        self.vals.append(vals)

    def added_to(self, K):
        if not self.vals:
            return K
        return (K + sp.coo_matrix((np.concatenate(self.vals), (np.concatenate(self.rows), np.concatenate(self.cols))),
                                  shape=K.shape)).tocsc()


class _NonlinearForces:
    """Internal forces and tangent stiffness of the nonlinear static cases without large displacements: P-Delta of frames, links and
    springs, frames with tension / compression limits, nonlinear links."""

    def __init__(self, an: "Analysis"):
        self.an = an
        self.nl_links = {n: el for n, el in an.link_elements.items() if el.is_nonlinear}
        self.tc_frames = an._tc_frames()
        # linear part: the full stiffness without the effective stiffness of nonlinear link DOFs
        out = _Triplets()
        for name, el in self.nl_links.items():
            out.add(an._link_dofs(name), el.K_global_without_nonlinear() - el.K_global)
        # frames with tension / compression limits (step 9.2b): their axial stiffness EA/L
        # leaves the linear part and comes back through the limited axial law
        for dofs, b, k, _, _ in self.tc_frames.values():
            out.add(dofs, -k * np.outer(b, b))
        self.K_base = out.added_to(an.K)
        # the geometric stiffness of a frame is N times that for N = 1, except where released ends are condensed out
        self.single = [n for n in an.model.frames if n in self.tc_frames or an.elements[n].release.any()]

    def _frame_dofs(self, name: str) -> np.ndarray:
        f = self.an.model.frames[name]
        return np.concatenate([self.an._dofs(f.node_i), self.an._dofs(f.node_j)])

    @cached_property
    def _together(self):
        """The frames that are not in ``single``, as arrays with one row per frame: (names, DOFs, geometric stiffness (global) for
        N = 1, vector a with mean axial force N = a . U without loads on the frame), and (rows, columns) of their entries."""
        single = set(self.single)
        names = [n for n in self.an.model.frames if n not in single]
        if not names:
            return None
        els = [self.an.elements[n] for n in names]
        dofs = np.array([self._frame_dofs(n) for n in names])
        unit = np.array([el.Tr.T @ el.K_geometric_local(1.0) @ el.Tr for el in els])
        axial = np.array([0.5 * (el.K_local[6] - el.K_local[0]) @ el.Tr for el in els])
        return names, dofs, unit, axial, np.repeat(dofs, 12, axis=1).ravel(), np.tile(dofs, (1, 12)).ravel()

    def check_loads(self, case: str, fefs, loads) -> None:
        """Loads that frames with tension / compression limits do not support."""
        for n in self.tc_frames:
            if any(np.any(e[..., 0]) for _, ll in loads.get(n, []) for e in ll.strains):
                raise ValueError(f"Frame '{n}' has tension / compression limits and a temperature load in "
                                 f"nonlinear case '{case}': not supported")
            f = fefs.get(n)
            if f is not None and (f[0] != 0.0 or f[6] != 0.0):
                raise ValueError(
                    f"Frame '{n}' has tension / compression limits and loads along its "
                    f"axis in nonlinear case '{case}' (for example self weight of an "
                    "inclined member): not supported, the axial force would vary along "
                    "the member")

    def axial_force(self, name: str, U: np.ndarray, fefs) -> float:
        """Mean axial force of a frame (tension positive) for the geometric stiffness."""
        if name in self.tc_frames:
            dofs, b, k, lim_c, lim_t = self.tc_frames[name]
            return _tc_law(float(b @ U[dofs]), k, lim_c, lim_t)[0]
        el = self.an.elements[name]
        fe = el.K_local[[0, 6]] @ (el.Tr @ U[self._frame_dofs(name)])
        fef = fefs.get(name)
        if fef is not None:
            fe = fe + fef[[0, 6]]
        return 0.5 * (fe[1] - fe[0])

    def grounded_p_delta(self, U):
        """(node, 0 spring / 1 link, dofs, geometric stiffness) of every line / area spring and one-joint link."""
        for name, lk in self.an.model.links.items():
            if lk.node_j is None:
                el, dofs = self.an.link_elements[name], self.an._link_dofs(name)
                P = el.law(el.deformations(U[dofs]), True)[0][0]
                yield lk.node_i, 1, dofs, P * grounded_geometric_unit(el.R[0])
        for node, d, k in self.an._distributed_springs:
            dofs = self.an._dofs(node)
            yield node, 0, dofs, k * float(d @ U[dofs[:3]]) * grounded_geometric_unit(d)

    def link_p_delta(self, U):
        """(dofs, geometric stiffness) of every two-joint link. The link forces stay the forces of its springs."""
        for name, lk in self.an.model.links.items():
            if lk.node_j is not None:
                el, dofs = self.an.link_elements[name], self.an._link_dofs(name)
                P = el.law(el.deformations(U[dofs]), True)[0][0]
                yield dofs, P * geometric_unit(el.R, el.L)

    def _add_p_delta(self, U, fefs, F, out: _Triplets) -> None:
        """Geometric stiffness (P-Delta, step 9.3a) and its forces."""
        if self._together is not None:
            names, dofs, unit, axial, rows, cols = self._together
            loaded = np.array([0.5 * (fefs[n][6] - fefs[n][0]) if n in fefs else 0.0 for n in names])
            u = U[dofs]
            KG = (np.einsum("ni,ni->n", axial, u) + loaded)[:, None, None] * unit
            np.add.at(F, dofs, np.einsum("nij,nj->ni", KG, u))
            out.add_flat(rows, cols, KG.ravel())
        each = []
        for name in self.single:
            el = self.an.elements[name]
            each.append((self._frame_dofs(name), el.Tr.T @ el.K_geometric_local(self.axial_force(name, U, fefs)) @ el.Tr))
        for dofs, KG in each + [x[2:] for x in self.grounded_p_delta(U)] + list(self.link_p_delta(U)):
            F[dofs] += KG @ U[dofs]
            out.add(dofs, KG)

    def assemble(self, U, pdelta=False, fefs=None):
        """(internal forces, tangent stiffness, state of the nonlinear elements) for the displacements U, see nonlinear.py."""
        F = self.K_base @ U
        out, key = _Triplets(), []
        if pdelta:
            self._add_p_delta(U, fefs, F, out)
        for dofs, b, k, lim_c, lim_t in self.tc_frames.values():
            N, kt, st = _tc_law(float(b @ U[dofs]), k, lim_c, lim_t)
            F[dofs] += b * N
            out.add(dofs, kt * np.outer(b, b))
            key.append(st)
        for name, el in self.nl_links.items():
            dofs = self.an._link_dofs(name)
            f, kt, st = el.law(el.deformations(U[dofs]), True, with_state=True)
            fg = el.T.T @ (el.B.T @ np.where(el.nl, f, 0.0))
            F[dofs] += fg[6:] if el.one_joint else fg
            out.add(dofs, el._to_global(el.B.T @ np.diag(np.where(el.nl, kt, 0.0)) @ el.B))
            key.append(st)
        return F, out.added_to(self.K_base), tuple(key)

    def member_forces(self, U, pdelta: bool, fefs):
        """(end forces of the frames, their P-Delta data, P-Delta forces of springs and one-joint links per node)."""
        end_forces = self.an._end_forces(U, fefs)
        pdelta_data: Dict[str, List[Tuple[float, float, np.ndarray]]] = {}
        ground: Dict[str, np.ndarray] = {}
        if pdelta:
            for node, row, dofs, KG in self.grounded_p_delta(U):
                ground.setdefault(node, np.zeros((2, 6)))[row] -= KG @ U[dofs]
            for n in self.an.model.frames:      # member end forces include the geometric stiffness forces
                el, u, N = self.an.elements[n], U[self._frame_dofs(n)], self.axial_force(n, U, fefs)
                end_forces[n] = end_forces[n] + el.K_geometric_local(N) @ (el.Tr @ u)
                # moment N (u(x) - u(0)) along the member, from the element's own end
                # displacements (released DOFs recovered)
                pdelta_data[n] = [(1.0, N, el.local_end_displacements(u, N))]
        for n, (dofs, b, k, lim_c, lim_t) in self.tc_frames.items():
            e = float(b @ U[dofs])
            dN = _tc_law(e, k, lim_c, lim_t)[0] - k * e
            end_forces[n][0] -= dN      # local end forces: -P at end i, +P at end j
            end_forces[n][6] += dN
        return end_forces, pdelta_data, ground


class Analysis:
    """Assemble, solve and look up results.

    >>> res = Analysis(model).run()
    >>> res.displacement("COMB1", "N3")
    """

    def __init__(self, model: Model):
        self.model = model
        self.node_index = {name: k for k, name in enumerate(model.nodes)}
        self.n_dof = 6 * len(model.nodes)
        self.elements: Dict[str, FrameElement] = {}
        self.shell_elements: Dict[str, ShellElement] = {}
        self.link_elements: Dict[str, LinkElement] = {}
        self.results: Dict[str, CaseResult] = {}
        # free vibration and response spectrum (step 11); the results of a mode are those of its mass normalised shape
        self.modal: Optional[ModalResult] = None
        self.mode_results: Dict[str, CaseResult] = {}
        self.spectral: Dict[str, SpectralResult] = {}
        self.envelopes: Dict[str, Dict[str, float]] = {}
        self.unstable: Dict[str, str] = {}      # load case whose equilibrium is not stable -> what is wrong
        self.ranges: Dict[str, Dict[str, float]] = {}       # linear combinations with response spectrum cases

    # --- preparation ------------------------------------------------------
    def _dofs(self, node: str) -> np.ndarray:
        k = self.node_index[node]
        return np.arange(6 * k, 6 * k + 6)

    def _build_elements(self) -> None:
        m = self.model
        self.profiles: Dict[str, Profile] = {}          # frames with a section that varies
        for name, f in m.frames.items():
            varying = None
            mat = m.materials[m.section_material(f.section)]
            ni, nj = m.nodes[f.node_i], m.nodes[f.node_j]
            mA, mAs2, mAs3, mJ, mI2, mI3 = f.modifiers[:6]   # property modifiers
            try:
                if f.section in m.nonprismatic:
                    L = float(np.linalg.norm(np.subtract(nj.xyz, ni.xyz)))
                    prof = self.profiles[name] = Profile(m.nonprismatic[f.section], m.sections, L)
                    factors = np.array([mat.E * mA, mat.G * mAs2, mat.G * mAs3, mat.G * mJ, mat.E * mI2, mat.E * mI3])
                    varying = (prof.grid(), lambda x, prof=prof, factors=factors: factors * prof.values(x))
                s = m.sections[f.section] if varying is None else prof.parts[0].a
                self.elements[name] = FrameElement(
                    ni.xyz, nj.xyz, mat.E, mat.G, s.A * mA, s.I2 * mI2, s.I3 * mI3, s.J * mJ,
                    s.As2 * mAs2, s.As3 * mAs3, f.angle, f.release_i, f.release_j,
                    (f.offset_i, f.offset_j), f.rigid_zone, s.shear_centre, varying,
                    s.I23 * np.sqrt(mI2 * mI3))
            except ValueError as exc:
                raise ValueError(f"Frame '{name}': {exc}") from exc
        for name, sh in m.shells.items():
            ss = m.shell_sections[sh.section]
            mat = m.materials[ss.material]
            xyz = [m.nodes[n].xyz for n in sh.nodes]
            self.shell_elements[name] = ShellElement(xyz, mat.E, mat.nu, ss.thickness, ss.shell_type,
                                                     sh.modifiers, sh.angle)
        for name, lk in m.links.items():
            p = m.link_properties[lk.prop]
            if lk.node_j is None:     # one-joint link: ground at the i end, the joint at the j end
                xi, xj = None, m.nodes[lk.node_i].xyz
            else:
                xi, xj = m.nodes[lk.node_i].xyz, m.nodes[lk.node_j].xyz
            self.link_elements[name] = LinkElement(xi, xj, p.stiffness(), p.dj2, p.dj3, lk.angle,
                                                   p.kind, p.nonlinear, p.k, p.dis, p.curves)

    def _link_dofs(self, name: str) -> np.ndarray:
        lk = self.model.links[name]
        if lk.node_j is None:
            return self._dofs(lk.node_i)
        return np.concatenate([self._dofs(lk.node_i), self._dofs(lk.node_j)])

    def _shell_dofs(self, name: str) -> np.ndarray:
        return np.concatenate([self._dofs(n) for n in self.model.shells[name].nodes])

    def _shell_loads(self, case_name: str) -> np.ndarray:
        """Global nodal load vector due to shell loads."""
        m = self.model
        lc = m.load_cases[case_name]
        P = np.zeros(self.n_dof)
        if lc.self_weight:
            for name, sh in m.shells.items():
                ss = m.shell_sections[sh.section]
                g = m.materials[ss.material].weight * ss.thickness * sh.modifiers[9] * lc.self_weight
                if g:
                    P[self._shell_dofs(name)] += self.shell_elements[name].surface_load(
                        np.array([0.0, 0.0, -g]))
        for ld in lc.shell:
            el = self.shell_elements[ld.shell]
            d = ld.direction.strip().upper()
            if d in _DIRS_LOCAL:
                q = ld.value * el.R_s[_DIRS_LOCAL[d]]
            elif d in _DIRS_GLOBAL:
                q = ld.value * np.array(_DIRS_GLOBAL[d])
            else:
                raise ValueError(f"Invalid shell load direction: '{ld.direction}' (use 1,2,3,X,Y,Z,Gravity)")
            P[self._shell_dofs(ld.shell)] += el.surface_load(q)
        for ld in lc.shell_pressure:
            el = self.shell_elements[ld.shell]
            q = ld.along_3 * el.R_s[2]
            if ld.pattern is not None:
                q = np.outer(m.pattern_values(ld.pattern, m.shells[ld.shell].nodes), q)
            P[self._shell_dofs(ld.shell)] += el.surface_load(q)
        strains = self._shell_strains(case_name)
        for name, e in strains.items():
            el = self.shell_elements[name]
            P[self._shell_dofs(name)] += el.free_strain_load(e)
        for bar in self._wall_bars if strains else ():      # they expand with the wall
            e = np.mean([self._strain_at(strains, s, (bar.node_i, bar.node_j)) for s in bar.shells])
            el = bar.element(m)
            dofs = np.concatenate([self._dofs(bar.node_i), self._dofs(bar.node_j)])
            P[dofs] += el.Tr.T @ (el.K_local @ el.free_displacements(np.array([e, 0.0, 0.0])))
        return P

    def _strain_at(self, strains: Dict[str, np.ndarray], shell: str, nodes: Sequence[str]) -> float:
        """Mean free strain of the middle plane of a shell at some of its corners (0 without temperature)."""
        if shell not in strains:
            return 0.0
        e = np.broadcast_to(strains[shell], (4, 2))[:, 0]
        return float(np.mean([e[self.model.shells[shell].nodes.index(n)] for n in nodes]))

    def _shell_strains(self, case_name: str) -> Dict[str, np.ndarray]:
        """Free thermal strain [e, strain per unit length along axis 3] of the shells of a case; one row for each corner
        when the temperature follows a joint pattern."""
        m = self.model
        out: Dict[str, np.ndarray] = {}
        for ld in m.load_cases[case_name].shell_temperature:
            a = m.expansion(m.shell_sections[m.shells[ld.shell].section].material, f"Shell '{ld.shell}'")
            e = a * np.array([ld.uniform, ld.gradient])
            if ld.pattern is not None:
                e = np.outer(m.pattern_values(ld.pattern, m.shells[ld.shell].nodes), e)
            out[ld.shell] = out.get(ld.shell, 0.0) + e
        return out

    def _element_loads(self, case_name: str, local_dirs: Optional[Dict[str, LocalLoads]] = None
                       ) -> Dict[str, LocalLoads]:
        """Frame element loads of a case in (initial) local axes. With local_dirs given, loads
        in local directions 1, 2, 3 go there instead (they follow the member in large
        displacements, step 9.3b); the returned loads are those with a global direction."""
        m = self.model
        lc = m.load_cases[case_name]
        out: Dict[str, LocalLoads] = {}

        def get(fr: str, direction: str = "Z") -> LocalLoads:
            if local_dirs is not None and direction.strip().upper() in _DIRS_LOCAL:
                return local_dirs.setdefault(fr, LocalLoads())
            return out.setdefault(fr, LocalLoads())

        if lc.self_weight:
            for name, f in m.frames.items():
                # weight modifier times the section area (the area modifier does
                # not change the weight)
                g = m.materials[m.section_material(f.section)].weight * f.modifiers[7] * lc.self_weight
                if g:
                    el = self.elements[name]
                    w = g * (el.R @ np.array([0.0, 0.0, -1.0]))
                    if name not in self.profiles:
                        get(name).dists.append((0.0, el.L, m.sections[f.section].A * w))
                        continue
                    for p in self.profiles[name].parts:
                        get(name).dists.append((p.x0, p.x1, p.a.A * w))
                        if p.b.A != p.a.A:
                            get(name).ramps.append((p.x0, p.x1, (p.b.A - p.a.A) * w))
        for ld in lc.distributed:
            el = self.elements[ld.frame]
            a, b = (ld.start * el.L, ld.end * el.L) if ld.relative else (ld.start, ld.end)
            if not (0.0 <= a < b <= el.L + 1e-9):
                raise ValueError(f"Distributed load on '{ld.frame}': segment [{a}, {b}] is invalid")
            loads, b, unit = get(ld.frame, ld.direction), min(b, el.L), _dir_local(ld.direction, el.R)
            loads.dists.append((a, b, ld.value * unit))
            if ld.varies:
                loads.ramps.append((a, b, (ld.value_end - ld.value) * unit))
        for ld in lc.frame_temperature:
            a = m.expansion(m.section_material(m.frames[ld.frame].section), f"Frame '{ld.frame}'")
            e = a * np.array([ld.uniform, ld.gradient_2, ld.gradient_3])
            if ld.pattern is not None:
                f = m.frames[ld.frame]
                e = np.outer(m.pattern_values(ld.pattern, (f.node_i, f.node_j)), e)
            get(ld.frame).strains.append(e)
        for ld in lc.point:
            el = self.elements[ld.frame]
            x = ld.position * el.L if ld.relative else ld.position
            if not (0.0 <= x <= el.L + 1e-9):
                raise ValueError(f"Point load on '{ld.frame}': position {x} is outside the element")
            v = ld.value * _dir_local(ld.direction, el.R)
            if ld.moment:
                get(ld.frame, ld.direction).points.append((x, np.zeros(3), v))
            else:
                get(ld.frame, ld.direction).points.append((x, v, np.zeros(3)))
        return out

    def _node_springs(self) -> Dict[str, np.ndarray]:
        """6x6 spring stiffness (global axes) at each node with springs.

        Sums the joint springs (uncoupled and coupled) and the equivalent joint springs of the
        line springs on frames and area springs on shells. Distributed springs
        are lumped to the joints by tributary length / area (see FrameLineSpring,
        ShellAreaSpring).
        """
        m = self.model
        out: Dict[str, np.ndarray] = {}
        self._distributed_springs: List[Tuple[str, np.ndarray, float]] = []    # node, direction, stiffness

        def add(node: str, K6: np.ndarray) -> None:
            if node in out:
                out[node] = out[node] + K6
            else:
                out[node] = K6

        for name, n in m.nodes.items():
            K6 = np.diag(np.asarray(n.spring, float))
            if n.spring_coupled is not None:
                K6 = K6 + np.asarray(n.spring_coupled, float)
            if np.any(K6):
                add(name, K6)
        for ls in m.line_springs:
            if ls.frame not in self.elements:
                raise KeyError(f"Line spring: frame '{ls.frame}' does not exist")
            el = self.elements[ls.frame]
            f = m.frames[ls.frame]
            d = _dir_global(ls.direction, el.R, f"line spring on frame '{ls.frame}'")
            K6 = np.zeros((6, 6))
            K6[:3, :3] = (ls.stiffness * el.L / 2.0) * np.outer(d, d)
            self._distributed_springs += [(f.node_i, d, ls.stiffness * el.L / 2.0),
                                          (f.node_j, d, ls.stiffness * el.L / 2.0)]
            add(f.node_i, K6)
            add(f.node_j, K6.copy())
        for a in m.area_springs:
            if a.shell not in self.shell_elements:
                raise KeyError(f"Area spring: shell '{a.shell}' does not exist")
            el = self.shell_elements[a.shell]
            d = _dir_global(a.direction, el.R_s, f"area spring on shell '{a.shell}'")
            # tributary area of each corner = integral of its shape function over the element,
            # taken from the consistent nodal forces of a unit uniform load
            trib = el.surface_load(np.array([0.0, 0.0, 1.0]))[2::6][:4]
            for node, w in zip(m.shells[a.shell].nodes, trib):
                K6 = np.zeros((6, 6))
                K6[:3, :3] = (a.stiffness * w) * np.outer(d, d)
                self._distributed_springs.append((node, d, a.stiffness * w))
                add(node, K6)
        return out

    def spring_forces(self, case: str, node: str) -> np.ndarray:
        """Forces exerted by all springs at a node on the structure (FX, FY, FZ, MX, MY, MZ, global):
        joint springs plus the equivalent joint springs of line and area springs.
        They are part of the joint reactions. Zero for a node without springs.
        For an envelope combination returns (max, min)."""
        if self.has_range(case):
            return self._range(case, lambda k: self.spring_forces(k, node))
        Ks = self.node_springs.get(node)
        if Ks is None:
            if node not in self.node_index:
                raise KeyError(f"Node '{node}' does not exist")
            return np.zeros(6)
        # the spring pulls the node back: reaction = -K u
        r = self._get(case)
        f = -Ks @ r.U[self._dofs(node)]
        return f + r.ground_pdelta[node][0] if node in r.ground_pdelta else f

    def grounded_link_forces(self, case: str, node: str) -> np.ndarray:
        """Forces exerted on a node by the one-joint (grounded) links attached to it
        (FX, FY, FZ, MX, MY, MZ, global). They are part of the joint reactions.
        For an envelope combination returns (max, min)."""
        if self.has_range(case):
            return self._range(case, lambda k: self.grounded_link_forces(k, node))
        if node not in self.node_index:
            raise KeyError(f"Node '{node}' does not exist")
        tot = np.zeros(6)
        r = self._get(case)
        for name, lk in self.model.links.items():
            if lk.node_j is None and lk.node_i == node:
                tot += self.link_elements[name].joint_forces_from(r.link_forces[name])
        return tot + r.ground_pdelta[node][1] if node in r.ground_pdelta else tot

    def support_reaction(self, case: str, node: str) -> np.ndarray:
        """Joint reaction: restraint reaction plus spring forces plus the
        forces of one-joint (grounded) links."""
        if self.has_range(case):
            return self._range(case, lambda k: self.support_reaction(k, node))
        return (self.reaction(case, node) + self.spring_forces(case, node)
                + self.grounded_link_forces(case, node))

    # --- solve ------------------------------------------------------------
    def run(self, cases: Optional[Iterable[str]] = None, modal: bool = False) -> "Analysis":
        """Solve the load and response spectrum cases (default all; the initial cases of nonlinear cases are added) and the
        combinations of solved cases. A combination with a case that was not solved has no result.
        modal: also calculate the free vibration (``self.modal``) when no response spectrum case needs it."""
        m = self.model
        chosen = [*m.load_cases, *m.spectrum_cases] if cases is None else list(cases)
        spectral = [c for c in m.spectrum_cases if c in chosen]
        modal = modal or bool(spectral)
        for c in chosen:
            if c not in m.load_cases and c not in m.spectrum_cases:
                raise KeyError(f"Load case '{c}' does not exist")
        if not m.nodes:
            raise AnalysisError("The model has no nodes")
        input_check.check(m)
        self.unstable = {}
        self._warn_unconnected()
        self._warn_pinned_to_walls()
        for text, _ in constraint_warnings(m):
            warnings.warn(text + ".", stacklevel=2)
        linear = [c for c, lc in m.load_cases.items() if lc.analysis == "linear" and c in chosen]
        # input errors in the chain of initial cases are reported before any work
        nonlinear = self._nonlinear_order([c for c in m.load_cases if c in chosen and c not in linear])
        self._build_elements()

        rows, cols, vals = [], [], []
        for name, f in m.frames.items():
            el = self.elements[name]
            dofs = np.concatenate([self._dofs(f.node_i), self._dofs(f.node_j)])
            Kg = el.K_global
            rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel()); vals.append(Kg.ravel())
        for name, el in self.shell_elements.items():
            dofs = self._shell_dofs(name)
            rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel()); vals.append(el.K_global.ravel())
        for name, el in self.link_elements.items():
            dofs = self._link_dofs(name)
            rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel()); vals.append(el.K_global.ravel())
        self._wall_bars = rigid_bars(m)
        for bar in self._wall_bars:     # frame ends joined to walls over their depth
            dofs = np.concatenate([self._dofs(bar.node_i), self._dofs(bar.node_j)])
            rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel())
            vals.append(bar.element(m).K_global.ravel())
        restrained = np.zeros(self.n_dof, bool)
        for name, n in m.nodes.items():
            restrained[self._dofs(name)] = n.restraint
        self._inactive = np.tile(~np.array(m.active_dofs), len(m.nodes))
        restrained |= self._inactive
        self._no_reaction = ~restrained | self._inactive
        self.node_springs = self._node_springs()
        for name, Ks in self.node_springs.items():
            dofs = self._dofs(name)
            rr, cc = np.meshgrid(dofs, dofs, indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel()); vals.append(Ks.ravel())
        if vals:
            K = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                              shape=(self.n_dof, self.n_dof)).tocsc()
        else:
            K = sp.csc_matrix((self.n_dof, self.n_dof))

        free = np.where(~restrained)[0]
        self.K, self.restrained, self.free = K, restrained, free
        # joint constraints: U = T q for the unrestrained DOFs (rafistruct/constraints.py); T is None without them
        T, unknown = transformation(m, self.node_index, free)
        self._T, self._unknown = T, unknown
        lu = None
        Kff = K[free][:, free] if T is None else (T.T @ K @ T).tocsc()
        if linear or modal:
            diag = Kff.diagonal()
            scale = max(np.abs(diag).max(), 1.0) if diag.size else 1.0
            weak = np.where(np.abs(diag) <= 1e-12 * scale)[0]
            if weak.size:
                raise AnalysisError("The structure is unstable at: " + ", ".join(
                    self._dof_label(unknown[i]) for i in weak[:10]))
            try:
                lu = spla.splu(Kff) if free.size else None
            except RuntimeError as exc:
                raise AnalysisError("Singular stiffness matrix: the structure is unstable") from exc
            where = self._mechanism(Kff, lu, unknown)
            if where is not None:
                text = f"the structure is a mechanism: it can move without resistance, most of all at {where}"
                self.unstable.update({c: text for c in linear})
                warnings.warn(f"{text[0].upper()}{text[1:]}. The loads do not move it, so there are results, but the structure is "
                              "unstable. Members are not checked with them.", stacklevel=2)

        for case in linear:
            P, U, fefs, eloads = self._case_loads(case)
            if np.any(U[restrained]):
                # imposed support displacements: move K_fr * U_r to the right-hand side
                P[free] -= K[free][:, restrained] @ U[restrained]
            if free.size:
                Pq = P[free] if T is None else T.T @ P
                q = lu.solve(Pq)
                if T is None:
                    U[free] = q
                else:
                    U += T @ q
                if not np.all(np.isfinite(U)):
                    raise AnalysisError("Non-finite solution: the structure is unstable")
                # mechanism check: a large residual means the matrix is nearly singular
                res = Kff @ q - Pq
                if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(Pq), 1e-30) + 1e-9:
                    raise AnalysisError("The structure is unstable (large residual)")
            reactions = K @ U - P
            reactions[self._no_reaction] = 0.0
            link_forces = {n: el.law(el.deformations(U[self._link_dofs(n)]), False)[0]
                           for n, el in self.link_elements.items()}
            self.results[case] = CaseResult(
                U, reactions, self._end_forces(U, fefs),
                {n: [(1.0, l)] for n, l in eloads.items()}, link_forces,
                shell_strains=self._shell_strains(case))

        if modal:
            if lu is None:
                raise AnalysisError("Free vibration: no node can move")
            self._run_modal(lu.solve, spectral)
        if nonlinear:
            self._run_nonlinear(nonlinear)

        self._combine()
        return self

    def _run_modal(self, solve: Callable[[np.ndarray], np.ndarray], cases: List[str]) -> None:
        """Free vibration with the linear stiffness, and the cases."""
        m = self.model
        self.modal = free_vibration(self, solve)
        if not np.all(np.isfinite(self.modal.shapes)):
            raise AnalysisError("Free vibration: the structure is unstable")
        modes = [mode_name(k + 1) for k in range(len(self.modal.omega))]
        for k in modes:
            if k in m.load_cases or k in m.combinations or k in m.spectrum_cases:
                raise ValueError(f"'{k}' is the name of a mode of the free vibration; rename the load case or combination")
        for k, U in zip(modes, self.modal.shapes.T):
            self.mode_results[k] = self._elastic_result(U, np.zeros(self.n_dof))

        def static(name: str, P: np.ndarray) -> str:
            U = np.zeros(self.n_dof)
            if self._T is None:
                U[self.free] = solve(P[self.free])
            else:
                U += self._T @ solve(self._T.T @ P)
            self.mode_results[name] = self._elastic_result(U, P)
            return name

        for c in cases:
            self.spectral[c] = spectral_case(self, m.spectrum_cases[c], self.modal, modes, static)

    def _elastic_result(self, U: np.ndarray, P: np.ndarray) -> CaseResult:
        """Result for given displacements, without loads on the elements. P: forces on the nodes."""
        reactions = self.K @ U - P
        reactions[self._no_reaction] = 0.0
        return CaseResult(U, reactions, self._end_forces(U, {}), {}, {
            n: el.law(el.deformations(U[self._link_dofs(n)]), False)[0] for n, el in self.link_elements.items()})

    def _warn_unconnected(self) -> None:
        """Warn about nodes that lie on a frame between its ends: the frame is not connected there.
        Only a warning, because crossing members without a connection can be intended."""
        found = self.model.nodes_inside_frames()
        if found:
            shown = ", ".join(f"node '{n}' on frame '{f}'" for n, f, _ in found[:10])
            more = f" and {len(found) - 10} more" if len(found) > 10 else ""
            warnings.warn(f"Nodes on a frame between its ends are not connected to it: {shown}{more}. "
                          "Divide the frame at the node if they should be connected.", stacklevel=3)

    def _warn_pinned_to_walls(self) -> None:
        """Warn about frame ends that are almost pinned to a wall in its plane."""
        found = pinned_ends(self.model)
        if found:
            shown = ", ".join(f"frame '{f}' end {e}" for f, e in found[:10])
            more = f" and {len(found) - 10} more" if len(found) > 10 else ""
            warnings.warn(f"Frames framing into a wall in its plane are almost pinned there: {shown}{more}. "
                          "Use Model.set_wall_connection to join them to the wall, or release the "
                          "end moment.", stacklevel=3)

    def _case_loads(self, case: str):
        """Load vector P (nodal loads, shell loads, frame fixed-end forces), displacement vector
        with the imposed ground displacements on restrained DOFs, frame fixed-end forces and
        frame element loads of one load case."""
        m = self.model
        eloads = self._element_loads(case)
        P = self._shell_loads(case) if m.shells else np.zeros(self.n_dof)
        for ld in m.load_cases[case].nodal:
            P[self._dofs(ld.node)] += ld.values
        fefs: Dict[str, np.ndarray] = {}
        for name, ll in eloads.items():
            el = self.elements[name]
            fef = el.fixed_end_forces(ll)
            fefs[name] = fef
            f = m.frames[name]
            dofs = np.concatenate([self._dofs(f.node_i), self._dofs(f.node_j)])
            P[dofs] -= el.Tr.T @ fef
        U = np.zeros(self.n_dof)
        for gd in m.load_cases[case].ground:
            if gd.node not in m.nodes:
                raise KeyError(f"Ground displacement in case '{case}': node '{gd.node}' does not exist")
            d = self._dofs(gd.node)
            r = np.asarray(m.nodes[gd.node].restraint, bool)
            v = np.asarray(gd.values, float)
            if np.any(v[~r] != 0.0):
                raise ValueError(f"Ground displacement at node '{gd.node}' in case '{case}' "
                                 "acts on a degree of freedom that is not restrained")
            U[d[r]] += v[r]
        if self._inactive.any():
            self._warn_ignored(case, P, U)
            P[self._inactive] = U[self._inactive] = 0.0
        return P, U, fefs, eloads

    def _warn_ignored(self, case: str, P: np.ndarray, U: np.ndarray) -> None:
        """Warn about forces, applied moments and settlements along degrees of freedom that are not active. Moments that
        come from loads on elements are not reported: they are expected in a truss."""
        given = np.zeros((len(self.model.nodes), 6))
        given[:, :3] = P.reshape(-1, 6)[:, :3]
        for ld in self.model.load_cases[case].nodal:
            given[self.node_index[ld.node], 3:] += ld.values[3:]
        lost = (np.abs(given) > 1e-9 * max(np.abs(given).max(), 1e-300)) | (U.reshape(-1, 6) != 0.0)
        lost &= self._inactive.reshape(-1, 6)
        if lost.any():
            dofs = ", ".join(DOF_NAMES[k] for k in range(6) if lost[:, k].any())
            nodes = np.array(list(self.model.nodes))[lost.any(axis=1)]
            shown = ", ".join(f"node '{n}'" for n in nodes[:5]) + (f" and {len(nodes) - 5} more" if len(nodes) > 5 else "")
            warnings.warn(f"Load case '{case}': loads along {dofs} do nothing, because the structure type does not have "
                          f"these degrees of freedom: {shown}", stacklevel=4)

    def _end_forces(self, U: np.ndarray, fefs: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        out = {}
        for name, f in self.model.frames.items():
            el = self.elements[name]
            dofs = np.concatenate([self._dofs(f.node_i), self._dofs(f.node_j)])
            out[name] = el.end_forces(U[dofs], fefs.get(name, np.zeros(12)))
        return out

    def _nonlinear_order(self, cases: List[str]) -> List[str]:
        """Nonlinear cases ordered so that every initial case comes first."""
        m = self.model
        for c in cases:
            ic = m.load_cases[c].initial_case
            if ic is not None:
                if ic not in m.load_cases:
                    raise ValueError(f"Load case '{c}': initial case '{ic}' does not exist")
                if m.load_cases[ic].analysis != "nonlinear_static":
                    raise ValueError(f"Load case '{c}': initial case '{ic}' is not a nonlinear "
                                     "static case (only the end state of a nonlinear case can be "
                                     "continued)")
        order: List[str] = []
        visiting: set = set()

        def visit(c: str) -> None:
            if c in order:
                return
            if c in visiting:
                raise ValueError(f"Load case '{c}': circular chain of initial cases")
            visiting.add(c)
            ic = m.load_cases[c].initial_case
            if ic is not None:
                visit(ic)
            visiting.discard(c)
            order.append(c)

        for c in cases:
            visit(c)
        return order

    def _mechanism(self, K, lu, unknown: np.ndarray) -> Optional[str]:
        """Label of the DOF that moves most in a mechanism (rafistruct/stability.py), or None. Nodes that only turn, such as those of
        a straight chord between hinged web members, do not count: nothing falls down."""
        x = None if lu is None else free_movement(K, lu.solve)
        if x is None:
            return None
        shift = np.where(np.asarray(unknown) % 6 < 3, np.abs(x), 0.0)
        return self._dof_label(int(unknown[int(np.argmax(shift))])) if shift.max() > 1e-6 * np.abs(x).max() else None

    def _check_stable(self, case: str, Kt, T=None) -> None:
        """Note and warn when the equilibrium of a nonlinear case is not stable (rafistruct/stability.py)."""
        unknown = self.free if T is None else self._unknown
        before = self.model.load_cases[case].initial_case
        text = self.unstable.get(before) if before is not None else None
        if text is None and self.free.size:
            K = (Kt[self.free][:, self.free] if T is None else T.T @ Kt @ T).tocsc()
            x = negative_movement(K)
            if x is not None:
                text = ("the structure is unstable under these loads, they are above the critical load; it buckles most at "
                        + self._dof_label(int(unknown[int(np.argmax(np.abs(x)))])))
            else:
                try:
                    where = self._mechanism(K, factorise(K), unknown)
                except RuntimeError as exc:
                    raise AnalysisError(f"Nonlinear case '{case}': singular tangent stiffness, the structure is unstable") from exc
                if where is not None:
                    text = f"the structure is a mechanism: it can move without resistance, most of all at {where}"
        if text is not None:
            self.unstable[case] = text
            warnings.warn(f"Nonlinear case '{case}': {text}. The results are an equilibrium that a real structure does not keep. Members "
                          "are not checked with them.", stacklevel=4)

    def unstable_part(self, name: str) -> Optional[str]:
        """The reason if a load case or combination uses a case whose equilibrium is not stable, else None."""
        if name in self.unstable:
            return f"case '{name}': {self.unstable[name]}"
        c = self.model.combinations.get(name)
        return next((t for t in map(self.unstable_part, c.factors) if t), None) if c is not None else None

    def _run_nonlinear(self, cases: List[str]) -> None:
        """Static nonlinear cases (material nonlinearity of gap / hook links), see nonlinear.py."""
        from .nonlinear import NonlinearError, solve_static
        m = self.model
        forces = _NonlinearForces(self)
        self.nonlinear_steps: Dict[str, List[Tuple[float, np.ndarray]]] = {}
        state: Dict[str, dict] = {}
        for case in self._nonlinear_order(cases):
            lc = m.load_cases[case]
            P_c, Ug_c, fefs_c, eloads_c = self._case_loads(case)
            prev = state[lc.initial_case] if lc.initial_case is not None else None
            P0, U0, fefs, loads, strains = self._nonlinear_start(case, prev, fefs_c, eloads_c)
            # member loads split by direction type, kept along a chain of cases for large
            # displacements (global directions keep their direction, local ones turn)
            loc_c: Dict[str, LocalLoads] = {}
            glob_c = self._element_loads(case, loc_c)
            large = lc.geometry == "large"
            if prev is not None and prev["large"] and not large:
                raise ValueError(f"Nonlinear case '{case}' continues from the large-displacement "
                                 f"case '{lc.initial_case}' without large displacements: not "
                                 "supported")
            if large:
                self._no_shear_centre(case)
                self._prismatic_only(case, "large displacements")
                self._run_large(case, lc, prev, P_c, fefs_c, Ug_c, glob_c, loc_c, fefs, state)
                continue
            forces.check_loads(case, fefs, loads)
            pdelta = lc.geometry == "p_delta"
            try:
                # P-Delta is smooth: the energy criterion is squared so that it does not stop
                # the iterations before the force criterion would (energy ~ error^2)
                U, hist = solve_static(lambda u: forces.assemble(u, pdelta, fefs), self.free, self.restrained,
                                       P0, P_c, U0, Ug_c, lc.n_steps, lc.max_iter, lc.tol,
                                       energy_tol=lc.tol ** 2 if pdelta else None,
                                       T=self._T, unknown=self._unknown)
            except NonlinearError as exc:
                where = f", largest unbalance at {self._dof_label(exc.worst_dof)}" \
                    if exc.worst_dof is not None else ""
                raise AnalysisError(f"Nonlinear case '{case}' failed at load factor "
                                    f"{exc.lam:.4g}: {exc}{where}") from exc
            P = P0 + P_c
            F, Kt, _ = forces.assemble(U, pdelta, fefs)
            self._check_stable(case, Kt, self._T)
            reactions = F - P
            reactions[self._no_reaction] = 0.0
            link_forces = {n: el.law(el.deformations(U[self._link_dofs(n)]), True)[0]
                           for n, el in self.link_elements.items()}
            end_forces, pdelta_data, ground = forces.member_forces(U, pdelta, fefs)
            self.results[case] = CaseResult(U, reactions, end_forces, loads, link_forces,
                                            pdelta_data, strains, ground)
            self.nonlinear_steps[case] = hist
            state[case] = {"P": P, "U": U, "fefs": fefs, "loads": loads, "large": False,
                           "split": _merge_split(prev, glob_c, loc_c), "shell_strains": strains}

    def _nonlinear_start(self, case: str, prev: Optional[dict], fefs_c, eloads_c):
        """(loads, displacements) at the start of a nonlinear case, and the (fixed-end forces, member loads, shell strains) at its
        end: those of the case it continues from with its own ones added."""
        if prev is not None:
            P0, U0 = prev["P"], prev["U"].copy()
            fefs = {n: f.copy() for n, f in prev["fefs"].items()}
            loads = {n: list(v) for n, v in prev["loads"].items()}
            strains = _add_strains(prev["shell_strains"], self._shell_strains(case))
        else:
            P0, U0, fefs, loads = np.zeros(self.n_dof), np.zeros(self.n_dof), {}, {}
            strains = self._shell_strains(case)
        for n, f in fefs_c.items():
            fefs[n] = fefs.get(n, 0.0) + f
        for n, l in eloads_c.items():
            loads.setdefault(n, []).append((1.0, l))
        return P0, U0, fefs, loads, strains

    def _run_large(self, case, lc, prev, P_c, fefs_c, Ug_c, glob_c, loc_c, fefs_all, state):
        """One nonlinear static case with large displacements (step 9.3b): co-rotational frame
        elements (rafistruct/corotational.py), nodal rotations as rotation vectors."""
        from .corotational import CorotationalFrame, compose
        from .nonlinear import NonlinearError, solve_static
        m = self.model
        if m.shells:
            raise ValueError(f"Large displacements (case '{case}'): shells are not supported "
                             f"(shell '{next(iter(m.shells))}')")
        if m.diaphragms:
            raise ValueError(f"Large displacements (case '{case}'): rigid floors are not supported "
                             f"(diaphragm '{next(iter(m.diaphragms))}')")
        if m.constraints:
            raise ValueError(f"Large displacements (case '{case}'): joint constraints are not supported "
                             f"({title(next(iter(m.constraints.values())))})")
        if self.link_elements:
            raise ValueError(f"Large displacements (case '{case}'): links are not supported "
                             f"(link '{next(iter(self.link_elements))}')")
        for name, f in m.frames.items():
            if f.has_offsets:
                raise ValueError(f"Large displacements (case '{case}'): end offsets are not supported "
                                 f"(frame '{name}')")
            if f.limit_compression is not None or f.limit_tension is not None:
                raise ValueError(f"Large displacements (case '{case}'): tension / compression "
                                 f"limits are not supported (frame '{name}')")
        split = _merge_split(prev, glob_c, loc_c)
        for n, pair in split.items():
            if any(ll is not None and ll.strains for ll in pair):
                raise ValueError(f"Large displacements (case '{case}'): temperature loads are not supported "
                                 f"(frame '{n}')")
        fdofs = {n: np.concatenate([self._dofs(f.node_i), self._dofs(f.node_j)])
                 for n, f in m.frames.items()}
        # nodal loads only: member loads act inside the elements, on the current axes
        Pn_c = P_c.copy()
        for n, f in fefs_c.items():
            Pn_c[fdofs[n]] += self.elements[n].Tr.T @ f
        if prev is not None:
            P0, U0 = prev["P"].copy(), prev["U"].copy()
            if not prev["large"]:
                for n, f in prev["fefs"].items():
                    P0[fdofs[n]] += self.elements[n].Tr.T @ f
            prev_split = prev["split"]
        else:
            P0, U0, prev_split = np.zeros(self.n_dof), np.zeros(self.n_dof), {}
        crs = {}
        for n, f in m.frames.items():
            a, b = m.nodes[f.node_i], m.nodes[f.node_j]
            crs[n] = CorotationalFrame(self.elements[n], (a.x, a.y, a.z), (b.x, b.y, b.z))
        # stiffness of everything but the frames (joint, line and area springs): linear
        rows, cols, vals = [], [], []
        for n, el in self.elements.items():
            rr, cc = np.meshgrid(fdofs[n], fdofs[n], indexing="ij")
            rows.append(rr.ravel()); cols.append(cc.ravel()); vals.append(-el.K_global.ravel())
        K_other = self.K
        if vals:
            K_other = (self.K + sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows),
                                                                        np.concatenate(cols))),
                                              shape=self.K.shape)).tocsc()

        def member_loads(n, lam):
            g0, l0 = prev_split.get(n, (None, None))
            return (_ll_sum([(1.0, g0), (lam, glob_c.get(n))]),
                    _ll_sum([(1.0, l0), (lam, loc_c.get(n))]))

        def assemble(U, lam):
            F = K_other @ U
            rr_, cc_, vv_ = [], [], []
            for n, cr in crs.items():
                d = fdofs[n]
                g, lo = member_loads(n, lam)
                F[d] += cr.forces(U[d], g, lo)[0]
                r2, c2 = np.meshgrid(d, d, indexing="ij")
                rr_.append(r2.ravel()); cc_.append(c2.ravel())
                vv_.append(cr.tangent(U[d], g, lo).ravel())
            Kt = K_other
            if vv_:
                Kt = (K_other + sp.coo_matrix((np.concatenate(vv_), (np.concatenate(rr_),
                                                                     np.concatenate(cc_))),
                                              shape=self.K.shape)).tocsc()
            return F, Kt, ()

        rot = [self._dofs(nd)[3:6] for nd in m.nodes]
        restrained = self.restrained

        def update(U, dU):
            V = U + dU
            for r in rot:
                V[r] = compose(dU[r], U[r])
            V[restrained] = U[restrained]
            return V

        K_other_abs = abs(K_other)

        def roundoff(U):
            r = np.finfo(float).eps * (K_other_abs @ np.abs(U))
            for n, cr in crs.items():
                # local to global: the components of a node mix, so each gets their norm
                f = cr.roundoff(U[fdofs[n]]).reshape(4, 3)
                r[fdofs[n]] += np.repeat(np.linalg.norm(f, axis=1), 3)
            return float(np.linalg.norm(r))

        try:
            U, hist = solve_static(assemble, self.free, restrained, P0, Pn_c, U0, Ug_c,
                                   lc.n_steps, lc.max_iter, lc.tol, energy_tol=lc.tol ** 2,
                                   update=update, pass_lam=True, roundoff=roundoff)
        except NonlinearError as exc:
            where = f", largest unbalance at {self._dof_label(exc.worst_dof)}" \
                if exc.worst_dof is not None else ""
            raise AnalysisError(f"Nonlinear case '{case}' failed at load factor "
                                f"{exc.lam:.4g}: {exc}{where}") from exc
        P = P0 + Pn_c
        F, Kt, _ = assemble(U, 1.0)
        self._check_stable(case, Kt)
        reactions = F - P
        reactions[self._no_reaction] = 0.0
        end_forces, loads, pdelta_data = {}, {}, {}
        for n, cr in crs.items():
            g, lo = member_loads(n, 1.0)
            _, f, d, N, _, cur = cr.forces(U[fdofs[n]], g, lo)
            end_forces[n] = f
            if not cur.empty():
                loads[n] = [(1.0, cur)]
            pdelta_data[n] = [(1.0, N, cr.released_displacements(d, N))]
        self.results[case] = CaseResult(U, reactions, end_forces, loads, {}, pdelta_data)
        self.nonlinear_steps[case] = hist
        state[case] = {"P": P, "U": U, "fefs": {}, "loads": loads, "large": True,
                       "split": split, "shell_strains": {}}

    def _tc_frames(self) -> Dict[str, tuple]:
        """Frames with tension / compression limits: (global DOFs, axial deformation vector b
        with e = b . U, axial stiffness EA/L, compression limit, tension limit)."""
        out = {}
        for name, f in self.model.frames.items():
            if f.limit_compression is None and f.limit_tension is None:
                continue
            if f.release_i[0] or f.release_j[0]:
                continue        # axial force released: always zero, the limits never act
            el = self.elements[name]
            e1 = el.R[0]
            b = np.concatenate([-e1, np.zeros(3), e1, np.zeros(3)])
            dofs = np.concatenate([self._dofs(f.node_i), self._dofs(f.node_j)])
            out[name] = (dofs, b, el.c[0] / el.L, f.limit_compression, f.limit_tension)
        return out

    def _combine(self) -> None:
        self.envelopes, self.ranges = {}, {}
        pending = dict(self.model.combinations)
        # load cases that were not solved, and the combinations that need them
        cases = {*self.model.load_cases, *self.model.spectrum_cases}
        missing = {c for c in cases if c not in self.results and c not in self.spectral}
        while True:
            more = {n for n, c in pending.items() if n not in missing and any(k in missing for k in c.factors)}
            if not more:
                break
            missing |= more
        pending = {n: c for n, c in pending.items() if n not in missing}
        while pending:
            progressed = False
            for name, c in list(pending.items()):
                if not all(k in self.results or self.has_range(k) for k in c.factors):
                    if any(k not in cases and k not in self.model.combinations
                           for k in c.factors):
                        missing = [k for k in c.factors if k not in cases
                                   and k not in self.model.combinations]
                        raise AnalysisError(f"Combination '{name}' refers to missing cases: {missing}")
                    continue
                if c.kind == "linear":
                    if any(k in self.envelopes for k in c.factors):
                        raise AnalysisError(f"Linear combination '{name}' cannot contain an envelope combination")
                    if any(self.has_range(k) for k in c.factors):
                        self.ranges[name] = dict(c.factors)
                        del pending[name]
                        progressed = True
                        continue
                    total: Optional[CaseResult] = None
                    for k, fac in c.factors.items():
                        r = self.results[k].scaled(fac)
                        total = r if total is None else total + r
                    self.results[name] = total
                else:
                    self.envelopes[name] = dict(c.factors)
                del pending[name]
                progressed = True
            if not progressed:
                raise AnalysisError("Circular reference between combinations: " + ", ".join(pending))

    def _dof_label(self, k: int) -> str:
        node = list(self.model.nodes)[k // 6]
        return f"node {node} ({DOF_NAMES[k % 6]})"

    # --- results ----------------------------------------------------------
    def uses_spectrum(self, name: str) -> bool:
        """True for a response spectrum case and for a combination with one."""
        return name in self.spectral or name in self.ranges or any(self.uses_spectrum(k) for k in self.envelopes.get(name, ()))

    def _members(self, name: str) -> List[Tuple[str, float]]:
        """List of (linear case, factor) that make up an envelope combination."""
        out = []
        for k, fac in self.envelopes[name].items():
            if k in self.envelopes:
                out.extend((kk, ff * fac) for kk, ff in self._members(k))
            else:
                out.append((k, fac))
        return out

    def has_range(self, name: str) -> bool:
        """True if the results of this case or combination are (max, min) pairs: envelopes, response spectrum cases and
        combinations with one."""
        return name in self.envelopes or name in self.spectral or name in self.ranges

    def _range(self, name: str, response: Callable[[str], np.ndarray]) -> np.ndarray:
        """(max, min) of a response in a case or combination. response: its value in a linear result."""
        if name in self.spectral:
            E = self.spectral[name].value(response)
            return np.array([E, -E])
        if name not in self.envelopes and name not in self.ranges:
            v = np.asarray(response(name))
            return np.array([v, v])
        parts = []
        for k, f in (self.envelopes if name in self.envelopes else self.ranges)[name].items():
            r = self._range(k, response) * f
            parts.append(r if f >= 0.0 else r[::-1])
        parts = np.array(parts)
        if name in self.ranges:         # the ranges of the cases are added
            return parts.sum(axis=0)
        return np.array([parts[:, 0].max(axis=0), parts[:, 1].min(axis=0)])

    def linear_components(self, name: str) -> List[Tuple[str, float]]:
        """Linear results that make up a case or combination, as (name, factor): [(name, 1.0)]
        for a load case or linear combination, the components of an envelope otherwise."""
        if self.uses_spectrum(name):
            raise ValueError(f"'{name}' contains a response spectrum case, whose results have no sign: it is not a sum of "
                             "linear results")
        if name in self.envelopes:
            return self._members(name)
        if name in self.results:
            return [(name, 1.0)]
        raise KeyError(f"No result for '{name}'")

    def _get(self, name: str) -> CaseResult:
        if name in self.mode_results:
            return self.mode_results[name]
        if name not in self.results:
            raise KeyError(f"No linear result for '{name}'")
        return self.results[name]

    def displacement(self, case: str, node: str) -> np.ndarray:
        """UX, UY, UZ, RX, RY, RZ. For an envelope combination returns (max, min)."""
        if self.has_range(case):
            return self._range(case, lambda k: self._get(k).U[self._dofs(node)])
        return self._get(case).U[self._dofs(node)].copy()

    def reaction(self, case: str, node: str) -> np.ndarray:
        """FX, FY, FZ, MX, MY, MZ. For an envelope combination returns (max, min)."""
        if self.has_range(case):
            return self._range(case, lambda k: self._get(k).reactions[self._dofs(node)])
        return self._get(case).reactions[self._dofs(node)].copy()

    def _prismatic_only(self, case: str, what: str) -> None:
        for n in self.profiles:
            raise ValueError(f"Frame '{n}' has a section that varies along it in case '{case}' with {what}: not supported")

    def _no_shear_centre(self, case: str) -> None:
        bad = [n for n, el in self.elements.items() if any(el.shear_centre)]
        if bad:
            raise ValueError(f"Frame '{bad[0]}' has a shear centre away from the centroid (channel) in case '{case}' with "
                             "large displacements: not supported")

    def frame_forces_at(self, case: str, frame: str, x: float, relative: bool = True) -> np.ndarray:
        """Internal forces P, V2, V3, T, M2, M3 at a position on the element."""
        el = self.elements[frame]
        xx = x * el.L if relative else x
        if self.has_range(case):
            return self._range(case, lambda k: self.frame_forces_at(k, frame, xx, False))
        r = self._get(case)
        out = el.internal_forces(r.end_forces[frame], LocalLoads(), xx)
        for scale, ll in r.loads.get(frame, []):
            Fl, Ml = ll.left_of(xx)
            out[0:3] -= scale * Fl
            out[3:6] -= scale * Ml
        for scale, N, d in r.pdelta.get(frame, []):     # P-Delta moment along the member
            dv, dw = el.transverse_offsets(d, xx)
            out[5] += scale * N * dv
            out[4] -= scale * N * dw
        if any(el.shear_centre):                        # T about the shear centre
            V = out[1:3] + sum((scale * el.geometric_shear(d, N) for scale, N, d in r.pdelta.get(frame, [])), np.zeros(2))
            out[3] += el.shear_centre[1] * V[0] - el.shear_centre[0] * V[1]
        # The sign convention for M2 is opposite to the moment about +2
        # on the positive face.
        out[4] = -out[4]
        return out

    def frame_forces(self, case: str, frame: str, n_stations: int = 11):
        """Force table at n_stations equally spaced points between the faces (the ends of the element without
        end offsets). Returns (x, n x 6 array)."""
        el = self.elements[frame]
        xs = np.linspace(*el.clear, n_stations)
        return xs, np.array([self.frame_forces_at(case, frame, x, False) for x in xs])

    def shell_forces(self, case: str, shell: str, where="center") -> Dict[str, float]:
        """Shell forces (F11, F22, F12, M11, M22, M12, V13, V23) in local axes.

        where: "center" or a node index 0..3 of the element. For an envelope combination returns
        two dicts (max, min).
        """
        el = self.shell_elements[shell]
        xi, eta = (0.0, 0.0) if where == "center" else NODE_XI_ETA[int(where)]
        if self.has_range(case):
            hi, lo = self._range(case, lambda k: np.array(list(self.shell_forces(k, shell, where).values())))
            return dict(zip(SHELL_FORCES, hi.tolist())), dict(zip(SHELL_FORCES, lo.tolist()))
        r = self._get(case)
        return el.forces(r.U[self._shell_dofs(shell)], xi, eta, r.shell_strains.get(shell))

    def frame_free_strain(self, case: str, frame: str) -> np.ndarray:
        """Free thermal strain of a frame [axial, per unit length along axis 2, along axis 3]; two rows, at the ends,
        when the temperature follows a joint pattern."""
        return sum((k * e for k, ll in self._get(case).loads.get(frame, []) for e in ll.strains), np.zeros(3))

    def link_deformations(self, case: str, link: str) -> np.ndarray:
        """Internal deformations of a link: U1, U2, U3, R1, R2, R3 (link local axes, see
        rafistruct.link). For an envelope combination returns (max, min)."""
        if link not in self.link_elements:
            raise KeyError(f"Link '{link}' does not exist")
        if self.has_range(case):
            return self._range(case, lambda k: self.link_deformations(k, link))
        return self.link_elements[link].deformations(self._get(case).U[self._link_dofs(link)])

    def link_forces(self, case: str, link: str) -> np.ndarray:
        """Internal spring forces of a link: P, V2, V3, T, M2, M3 (link local axes): effective
        stiffness times internal deformation in linear cases, the gap / hook law for nonlinear
        degrees of freedom in nonlinear cases. For an envelope combination returns (max, min)."""
        if link not in self.link_elements:
            raise KeyError(f"Link '{link}' does not exist")
        if self.has_range(case):
            return self._range(case, lambda k: self.link_forces(k, link))
        return self._get(case).link_forces[link].copy()

    def total_load(self, case: str) -> np.ndarray:
        """Total applied force FX, FY, FZ of a solved load case, with the cases it continues from. Loads along degrees of freedom
        that are not active do not count. Local directions are those of the undeformed elements."""
        return self._applied(case)[:, :3].sum(axis=0)

    def _applied(self, case: str) -> np.ndarray:
        with warnings.catch_warnings():         # loads that are ignored were reported by run()
            warnings.simplefilter("ignore")
            P = self._case_loads(case)[0].reshape(-1, 6)
        initial = self.model.load_cases[case].initial_case
        return P if initial is None else P + self._applied(initial)

    def equilibrium_error(self, case: str) -> Optional[float]:
        """Largest component of (total reaction + total load) of a load case, relative to the sum of the sizes of the node loads
        (or of the reactions, without loads): the forces, or the moments / model size where those are larger (temperature
        gradients). None if the two cannot be compared: a case with large displacements, whose loads in local directions turn
        with the elements."""
        lc, state = self.model.load_cases[case], self._get(case)
        while lc is not None:
            if lc.geometry == "large":
                return None
            lc = self.model.load_cases[lc.initial_case] if lc.initial_case else None
        length = float(np.linalg.norm(np.ptp([n.xyz for n in self.model.nodes.values()], axis=0))) or 1.0

        def size(F: np.ndarray) -> float:
            return max(float(np.abs(F[:, :3]).sum()), float(np.abs(F[:, 3:]).sum()) / length)
        P = self._applied(case)
        total = P[:, :3].sum(axis=0) + self.base_reaction(case, springs=True)[:3]
        scale = size(P) or size(state.reactions.reshape(-1, 6))
        return float(np.abs(total).max()) / scale if scale > 0.0 else 0.0

    def link_joint_forces(self, case: str, link: str) -> np.ndarray:
        """Forces the link exerts on its joints (global axes): 12 values (joint i, joint j) for a
        two-joint link, 6 for a one-joint link."""
        if link not in self.link_elements:
            raise KeyError(f"Link '{link}' does not exist")
        return self.link_elements[link].joint_forces_from(self._get(case).link_forces[link])

    def base_reaction(self, case: str, springs: bool = False) -> np.ndarray:
        """Total reaction (FX, FY, FZ) and moment about the origin (MX, MY, MZ).

        springs: also count springs and one-joint links. Only then the total balances the loads of a model
        that has them. (max, min) for a response spectrum case, an envelope or a combination with one."""
        if self.has_range(case):
            return self._range(case, lambda k: self.base_reaction(k, springs))
        r = self._get(case)
        grounded = {lk.node_i for lk in self.model.links.values() if lk.node_j is None} if springs else ()
        tot = np.zeros(6)
        for name, n in self.model.nodes.items():
            rr = r.reactions[self._dofs(name)]
            if springs:
                rr = rr + self.spring_forces(case, name) + (self.grounded_link_forces(case, name) if name in grounded else 0.0)
            tot[0:3] += rr[0:3]
            tot[3:6] += rr[3:6] + np.cross(np.array(n.xyz), rr[0:3])
        return tot
