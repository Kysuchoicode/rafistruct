"""Masses, free vibration and response spectrum analysis (roadmap step 11).

Masses are lumped at the nodes and are equal along X, Y and Z: half of a frame at each end (a frame whose
section varies: the reactions of a simple beam under its own weight), a shell by the shape functions of its corners. Frames
and shells have no rotational inertia of their own; a rigid floor gets its own from the positions of its nodes.

Sources: A.K. Chopra, "Dynamics of Structures", 4th ed. 2012, chapters 10, 12 and 13 (modes, modal participation, response
spectrum); A. Der Kiureghian, "A response spectrum method for random vibration analysis of MDF systems", Earthquake
Engineering and Structural Dynamics 9 (1981), pp. 419-435 (CQC); TCVN 9386-1:2025 4.3.2 and 4.3.3.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, Dict, List, Optional

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from .model import SPECTRUM_DIRECTIONS, Material, Model, SpectrumCase

if TYPE_CHECKING:
    from .analysis import Analysis

GRAVITY = 9806.65           # mm/s2, standard acceleration of free fall (NIST SP 811, B.8)
ENOUGH = 0.9                # TCVN 9386-1:2025 4.3.3.3.1(3): effective mass of the modes / total mass
NOTABLE = 0.05              # the same clause: modes above 5% of the total mass must be there
DENSE = 1000                # up to this number of moving masses all modes are calculated


def gravity(model: Model) -> float:
    """g in model length units per s2; ValueError if the units are not declared."""
    from .design.units import DesignUnits
    if model.units is None:
        raise ValueError(f"Model '{model.name}': units are not declared (set Model.units, for example 'kN-m'); masses are "
                         "weights divided by g, and the program does not guess g")
    return GRAVITY / DesignUnits.from_model(model).length


def mass_per_volume(model: Model, mat: Material) -> float:
    """Mass per volume of a material: its own value, or weight / g."""
    return mat.weight / gravity(model) if mat.mass is None else mat.mass


def _mass_weight(mat: Material, g: float) -> float:
    """Mass per volume times g."""
    return mat.weight if mat.mass is None else mat.mass * g


def node_masses(an: "Analysis") -> np.ndarray:
    """Mass of every node (force s2 / length) from the mass source of the model."""
    m, src = an.model, an.model.mass_source
    g = gravity(m)
    W = np.zeros(len(m.nodes))                      # mass x g at the nodes
    if src.elements:
        for name, f in m.frames.items():
            i, j = an.node_index[f.node_i], an.node_index[f.node_j]
            w = _mass_weight(m.materials[m.section_material(f.section)], g) * f.modifiers[6]
            L = an.elements[name].L
            if name not in an.profiles:
                W[[i, j]] += 0.5 * w * m.sections[f.section].A * L
                continue
            for p in an.profiles[name].parts:       # the weight per length is linear or uniform in every part
                a, b, l = w * p.a.A, w * p.b.A, p.x1 - p.x0
                total = 0.5 * (a + b) * l
                moment = total * p.x0 + (a / 6.0 + b / 3.0) * l ** 2
                W[j] += moment / L
                W[i] += total - moment / L
        for name, s in m.shells.items():
            ss = m.shell_sections[s.section]
            w = _mass_weight(m.materials[ss.material], g) * ss.thickness * s.modifiers[8]
            W += _vertical(an, an._shell_dofs(name), an.shell_elements[name].surface_load(np.array([0.0, 0.0, w])))
    M = W / g
    for case, factor in src.loads.items():
        if case not in m.load_cases:
            raise KeyError(f"Mass source: load case '{case}' does not exist")
        lc = m.load_cases[case]
        if lc.frame_temperature or lc.shell_temperature:
            raise ValueError(f"Mass source: load case '{case}' has temperature loads, which have no mass; use a case with "
                             "gravity loads only")
        if not m.active_dofs[2]:
            raise ValueError("Mass source: masses from loads need vertical loads, but the structure type has no UZ")
        if src.elements and lc.self_weight:
            warnings.warn(f"Mass source: the weight of the elements is counted twice, once as element mass and once in load "
                          f"case '{case}' (self weight)", stacklevel=3)
        M -= factor * an._case_loads(case)[0][2::6] / g
    if src.elements:
        M += [n.mass for n in m.nodes.values()]
    elif any(n.mass for n in m.nodes.values()):
        warnings.warn("Mass source: the node masses are not used, because the source takes only the masses from loads", stacklevel=3)
    low = np.where(M < -1e-12 * max(np.abs(M).max(initial=0.0), 1e-300))[0]
    if low.size:
        names = list(m.nodes)
        warnings.warn("Mass source: upward loads give a negative mass, taken as zero, at: "
                      + ", ".join(f"node '{names[k]}'" for k in low[:10]), stacklevel=3)
    return np.maximum(M, 0.0)


def _vertical(an: "Analysis", dofs: np.ndarray, P: np.ndarray) -> np.ndarray:
    out = np.zeros(an.n_dof)
    np.add.at(out, dofs, P)
    return out[2::6]


@dataclass
class ModalResult:
    """Free vibration. Modes are numbered from 1 in the results; index 0 here is mode 1."""

    omega: np.ndarray               # circular frequencies, rad/s
    shapes: np.ndarray              # n_dof x n_modes, mass normalised
    mass: np.ndarray                # node masses
    participation: np.ndarray       # n_modes x 3: phi' M r for X, Y, Z
    total: np.ndarray               # mass that can move along X, Y, Z
    all_modes: bool                 # True: every mode of the model was calculated

    @property
    def periods(self) -> np.ndarray:
        return 2.0 * math.pi / self.omega

    @property
    def frequencies(self) -> np.ndarray:
        return self.omega / (2.0 * math.pi)

    @property
    def effective_mass(self) -> np.ndarray:
        """Effective modal masses along X, Y, Z."""
        return self.participation ** 2

    @property
    def mass_ratios(self) -> np.ndarray:
        """Effective modal masses / mass that can move (0 along a direction without mass)."""
        return np.divide(self.effective_mass, self.total, out=np.zeros_like(self.participation), where=self.total > 0.0)


def free_vibration(an: "Analysis", solve: Callable[[np.ndarray], np.ndarray]) -> ModalResult:
    """Modes of K phi = w2 M phi. solve: K^-1 for the unknowns of the analysis.

    Only the moving masses matter. With M = B' B (B: one row per moving mass) the problem is the symmetric one
    B K^-1 B' v = v / w2, phi = K^-1 B' v w2: no zero masses are left, and the lowest modes are its largest eigenvalues."""
    m = an.model
    mass = node_masses(an)
    M6 = np.zeros(an.n_dof)
    for k in range(3):
        M6[k::6] = mass
    M6[an.restrained] = 0.0
    moving = np.where(M6 > 0.0)[0]
    if not moving.size:
        raise ValueError("Free vibration: no node that can move has a mass; check the mass source and the unit weights or masses of the materials")
    root = sp.diags(np.sqrt(M6[moving]))
    n_unknown = len(an._unknown)
    T = an._T if an._T is not None else sp.csc_matrix((np.ones(n_unknown), (an.free, np.arange(n_unknown))),
                                                       shape=(an.n_dof, n_unknown))
    B = (root @ T.tocsr()[moving]).tocsr()
    n = len(moving)
    wanted = m.n_modes
    if n <= DENSE:
        A = B @ solve(B.T.toarray())
        mu, V = np.linalg.eigh(0.5 * (A + A.T))
    else:
        op = spla.LinearOperator((n, n), matvec=lambda v: B @ solve(B.T @ np.ravel(v)), dtype=float)
        start = np.cos(np.arange(n) * 1.234567)     # fixed start vector: the same result in every run
        mu, V = spla.eigsh(op, k=min(wanted, n - 1), which="LA", v0=start, tol=1e-13)
    order = np.argsort(mu)[::-1]
    # masses joined by rigid floors have fewer modes than moving masses: the other eigenvalues are zero
    order = order[mu[order] > 1e-13 * mu[order[0]]]
    found = len(order)
    order = order[:wanted]
    mu, V = mu[order], V[:, order]
    Q = solve(B.T @ V) / mu
    Q /= np.linalg.norm(B @ Q, axis=0)
    shapes = np.asarray(T @ Q)
    big = np.abs(shapes[np.sort(moving)])
    # the sign of a mode is free: the first of the largest components is positive
    pick = np.argmax(big > (1.0 - 1e-6) * big.max(axis=0), axis=0)
    shapes *= np.where(shapes[np.sort(moving)][pick, np.arange(len(mu))] < 0.0, -1.0, 1.0)
    part = np.array([(M6[k::6, None] * shapes[k::6]).sum(axis=0) for k in range(3)]).T
    total = np.array([M6[k::6].sum() for k in range(3)])
    return ModalResult(1.0 / np.sqrt(mu), shapes, mass, part, total, n <= DENSE and found <= wanted)


def correlation(omega: np.ndarray, damping: float, rule: str) -> np.ndarray:
    """Correlation coefficients of the modal responses. SRSS: 1 for a mode with itself, else 0. CQC: Der Kiureghian (1981)
    for equal damping, as Chopra (2012) (13.7.10)."""
    if rule == "SRSS":
        return np.eye(len(omega))
    r = omega[:, None] / omega[None, :]
    z = damping
    return 8.0 * z ** 2 * (1.0 + r) * r ** 1.5 / ((1.0 - r ** 2) ** 2 + 4.0 * z ** 2 * r * (1.0 + r) ** 2)


@dataclass
class SpectralResult:
    """Response spectrum case. Every result is a combination of modal results, so it is worked out per quantity."""

    modes: List[str]                        # names of the modal results
    amplitudes: Dict[str, np.ndarray]       # direction -> factor of every mode shape
    rho: np.ndarray                         # correlation of the modes
    directional: str
    torsion: Dict[str, str] = field(default_factory=dict)     # direction -> static result of the accidental torsion
    storey_forces: Dict[str, Dict[str, float]] = field(default_factory=dict)    # direction -> floor -> Fi of (4.11)
    floor_moments: Dict[str, Dict[str, float]] = field(default_factory=dict)    # direction -> floor -> Mai of (4.17)

    def by_direction(self, response: Callable[[str], np.ndarray]) -> Dict[str, np.ndarray]:
        """Largest absolute value of a response for every direction of the earthquake. response: value of the quantity in a
        linear result."""
        V = np.array([response(k) for k in self.modes], float)
        out = {}
        for d, y in self.amplitudes.items():
            R = y.reshape((-1,) + (1,) * (V.ndim - 1)) * V
            E = np.sqrt(np.maximum((R * np.tensordot(self.rho, R, axes=1)).sum(axis=0), 0.0))
            if d in self.torsion:       # TCVN 9386-1:2025 4.3.3.3.3(2): with both signs
                E = E + np.abs(response(self.torsion[d]))
            out[d] = E
        return out

    def value(self, response: Callable[[str], np.ndarray], factors: Optional[Dict[str, float]] = None) -> np.ndarray:
        """Largest absolute value of a response. factors: direction of the earthquake -> factor of its part."""
        E = np.array([(1.0 if factors is None else factors[d]) * e for d, e in self.by_direction(response).items()])
        if self.directional == "SRSS":
            return np.sqrt((E ** 2).sum(axis=0))        # TCVN 9386-1:2025 4.3.3.5.1(2)b
        return (0.7 * E + 0.3 * E.sum(axis=0)).max(axis=0)      # (4.18), (4.19) and with Z (4.20) to (4.22)


def spectral_case(an: "Analysis", case: SpectrumCase, modal: ModalResult, modes: List[str],
                  static: Callable[[str, np.ndarray], str]) -> SpectralResult:
    """Modal amplitudes and accidental torsion of a case. static(name, P): solves for the forces P and returns the name of
    the result."""
    m, g = an.model, gravity(an.model)
    ratios = modal.mass_ratios
    amplitudes = {}
    for d in case.spectra:
        k = SPECTRUM_DIRECTIONS.index(d)
        name, factor = case.spectra[d]
        Sa = factor * g * np.array([m.spectra[name].value(T) for T in modal.periods])
        amplitudes[d] = modal.participation[:, k] * Sa / modal.omega ** 2       # Chopra (2012) (13.7.1), (13.8.1)
        if modal.total[k] <= 0.0:
            raise ValueError(f"Response spectrum case '{case.name}': no mass can move along {d}")
        covered = ratios[:, k].sum()
        if covered < ENOUGH and not modal.all_modes:
            clause = {"en1998": "EN 1998-1:2004 4.3.3.3.1(3)", "asce7-16": "ASCE 7-16 12.9.1.1"}.get(
                m.spectra[name].kind, "TCVN 9386-1:2025 4.3.3.3.1(3)")
            warnings.warn(f"Response spectrum case '{case.name}': the {len(modes)} modes have {100 * covered:.1f}% of the mass "
                          f"along {d}, less than 90% ({clause}); calculate more modes", stacklevel=4)
    out = SpectralResult(modes, amplitudes, correlation(modal.omega, case.damping, case.modal), case.directional)
    horizontal = [d for d in case.spectra if d != "Z"]
    codes = {m.spectra[case.spectra[d][0]].kind for d in horizontal}
    if "asce7-16" in codes:
        warnings.warn(f"Response spectrum case '{case.name}': the forces are not scaled to the base shear of ASCE 7-16 12.8 (12.9.1.4): "
                      "compare the base reaction with it, and give Ie / R as the factor of the spectrum (12.9.1.2)"
                      + ("; the accidental torsion uses storey forces that grow linearly with the height (k = 1 in 12.8.3) and no "
                         "amplification Ax (12.8.4.3)" if case.eccentricity else ""), stacklevel=4)
    if case.eccentricity:
        if horizontal and not m.diaphragms:
            raise ValueError(f"Response spectrum case '{case.name}': the accidental eccentricity needs rigid floors "
                             "(diaphragms). Assign them, or set the eccentricity to 0 and add the torsion yourself")
        for d in horizontal:
            forces = storey_forces(an, case, modal, d)
            P, moments = np.zeros(an.n_dof), {}
            across = 1 if d == "X" else 0
            for f, F in forces.items():
                nodes = m.diaphragms[f].nodes
                L = float(np.ptp([m.nodes[n].xyz[across] for n in nodes]))
                moments[f] = case.eccentricity * L * F                          # (4.3), (4.17)
                P[an._dofs(nodes[0])[5]] += moments[f]
            out.storey_forces[d], out.floor_moments[d] = forces, moments
            out.torsion[d] = static(f"{case.name} torsion {d}", P)
    elif codes - {"table"}:
        clause = next(c for k, c in (("tcvn9386", "TCVN 9386-1:2025 4.3.2"), ("en1998", "EN 1998-1:2004 4.3.2"),
                                     ("asce7-16", "ASCE 7-16 12.8.4.2")) if k in codes)
        warnings.warn(f"Response spectrum case '{case.name}': without the accidental torsion that {clause} "
                      "requires (eccentricity 0)", stacklevel=4)
    return out


def storey_forces(an: "Analysis", case: SpectrumCase, modal: ModalResult, d: str) -> Dict[str, float]:
    """Horizontal forces of the rigid floors for the accidental torsion, TCVN 9386-1:2025 4.3.3.3.3(1): base shear (4.5)
    distributed by (4.11) over the height above the lowest support. The factor 0.85 of (4.5) needs TC, so it is only
    used with the spectra of TCVN 9386-1 and EN 1998-1. The mass is all of the mass that can move, also outside the floors."""
    m, k = an.model, SPECTRUM_DIRECTIONS.index(d)
    name, factor = case.spectra[d]
    spectrum = m.spectra[name]
    T1 = float(modal.periods[int(np.argmax(modal.effective_mass[:, k]))])
    TC = spectrum.corner
    levels = {round(m.nodes[f.nodes[0]].z, 9) for f in m.diaphragms.values()}
    lam = 0.85 if TC is not None and T1 <= 2.0 * TC and len(levels) > 2 else 1.0
    Fb = factor * gravity(m) * spectrum.value(T1) * float(modal.total[k]) * lam             # (4.5)
    held = [n.z for n in m.nodes.values() if any(n.restraint[:3]) or any(n.spring[:3]) or n.spring_coupled is not None]
    held += [m.nodes[lk.node_i].z for lk in m.links.values() if lk.node_j is None]
    base = min(held, default=min(n.z for n in m.nodes.values()))
    zm = {}
    for f in m.diaphragms.values():
        idx = [an.node_index[n] for n in f.nodes]
        zm[f.name] = max(m.nodes[f.nodes[0]].z - base, 0.0) * float(modal.mass[idx].sum())
    total = sum(zm.values())
    if total <= 0.0:
        raise ValueError(f"Response spectrum case '{case.name}': the rigid floors above the base have no mass, so the "
                         "accidental torsion cannot be calculated")
    return {f: Fb * v / total for f, v in zm.items()}                                        # (4.11)
