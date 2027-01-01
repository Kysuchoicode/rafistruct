"""Link / support element, linear.

Formulation from the CSI Analysis Reference Manual (Computers and Structures, Inc.),
chapter "The Link/Support Element - Basic": sections "Local Coordinate System",
"Internal Deformations", "Spring Force-Deformation Relationships" and "Uncoupled Linear
Force-Deformation Relationships".

The element is six independent springs, one per internal deformation, in the link local axes:

    du1 = u1j - u1i
    du2 = u2j - u2i - dj2 r3j - (L - dj2) r3i
    du3 = u3j - u3i + dj3 r2j + (L - dj3) r2i
    dr1 = r1j - r1i
    dr2 = r2i - r2j
    dr3 = r3j - r3i

where dj2 / dj3 are the distances from joint j to the U2 / U3 shear springs. The internal
forces are fu1 = k1 du1, ..., fr3 = k6 dr3, reported as P, V2, V3, T, M2, M3 (the spring
forces; the moments at the two ends follow from equilibrium of the element).

Local axes: axis 1 from joint i to joint j, axes 2 and 3 as for a frame element
(default); for a one-joint link or a zero-length two-joint link, axis 1 is global +Z,
axis 2 global +X and axis 3 global +Y (the frame rule for a vertical member). The angle
rotates axes 2 and 3 about axis 1, as for frames.

A one-joint link connects its joint to the ground: the ground is the i end (fixed) and the
joint is the j end.

Nonlinear load cases: a degree of freedom flagged nonlinear follows the gap or hook law
(sections "Gap Property", "Hook Property" of the same chapter) instead of the linear
effective stiffness:
    gap:  f = k (d + open) if d + open < 0, else 0
    hook: f = k (d - open) if d - open > 0, else 0
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

import numpy as np

from .element import local_axes

ZERO_LENGTH_TOL = 1e-9   # two-joint links shorter than this (model length units) are zero-length


def link_axes(xi: Optional[Sequence[float]], xj: Sequence[float],
              angle_deg: float = 0.0) -> Tuple[np.ndarray, float]:
    """Local axes (rows of R: e1, e2, e3 in global axes) and length of a link.

    xi = None for a one-joint (grounded) link."""
    xj = np.asarray(xj, float)
    if xi is not None:
        xi = np.asarray(xi, float)
        L = float(np.linalg.norm(xj - xi))
        if L > ZERO_LENGTH_TOL:
            return local_axes(xi, xj, angle_deg)
    # one-joint or zero-length link: treated as a vertical member pointing up
    R, _ = local_axes(np.zeros(3), np.array([0.0, 0.0, 1.0]), angle_deg)
    return R, 0.0


class LinkElement:
    """Linear link element between joints i and j (i = None: grounded one-joint link).

    k: the six spring stiffnesses (U1, U2, U3, R1, R2, R3); 0 for an inactive degree of freedom.
    """

    def __init__(self, xi: Optional[Sequence[float]], xj: Sequence[float], k: Sequence[float],
                 dj2: float = 0.0, dj3: float = 0.0, angle: float = 0.0, kind: str = "linear",
                 nonlinear: Sequence[bool] = (False,) * 6, k_nl: Sequence[float] = (0.0,) * 6,
                 opening: Sequence[float] = (0.0,) * 6,
                 curves: Sequence[Sequence[Sequence[float]]] = ((),) * 6):
        self.one_joint = xi is None
        self.R, self.L = link_axes(xi, xj, angle)
        self.k = np.asarray(k, float)
        self.kind = kind
        self.nl = np.asarray(nonlinear, bool)
        if self.nl.any() and kind not in ("gap", "hook", "multilinear_elastic"):
            raise ValueError(f"Link kind '{kind}' has no nonlinear law")
        self.k_nl = np.asarray(k_nl, float)
        self.opening = np.asarray(opening, float)
        # multilinear elastic curves: deformations and forces of the points per DOF
        self.curves = [(np.array([p[0] for p in c], float), np.array([p[1] for p in c], float))
                       for c in curves]
        L = self.L
        # B: internal deformations (6) from local end displacements [u_i (6), u_j (6)]
        B = np.zeros((6, 12))
        B[0, 0], B[0, 6] = -1.0, 1.0
        B[1, 1], B[1, 7], B[1, 11], B[1, 5] = -1.0, 1.0, -dj2, -(L - dj2)
        B[2, 2], B[2, 8], B[2, 10], B[2, 4] = -1.0, 1.0, dj3, (L - dj3)
        B[3, 3], B[3, 9] = -1.0, 1.0
        B[4, 4], B[4, 10] = 1.0, -1.0
        B[5, 5], B[5, 11] = -1.0, 1.0
        self.B = B
        T = np.zeros((12, 12))
        for b in range(4):
            T[3 * b:3 * b + 3, 3 * b:3 * b + 3] = self.R
        self.T = T
        K_local = B.T @ np.diag(self.k) @ B
        Kg = T.T @ K_local @ T
        # a grounded link only has the joint (j end) degrees of freedom
        self.K_global = Kg[6:, 6:] if self.one_joint else Kg

    @property
    def is_nonlinear(self) -> bool:
        return bool(self.nl.any())

    def _to_global(self, M_local: np.ndarray) -> np.ndarray:
        Kg = self.T.T @ M_local @ self.T
        return Kg[6:, 6:] if self.one_joint else Kg

    def law(self, d: np.ndarray, nonlinear: bool, with_state: bool = False):
        """Spring forces and tangent stiffnesses (6 each) for internal deformations d.
        nonlinear=False: linear effective stiffness for every DOF (linear load cases).
        with_state: also return a tuple describing the branch of each nonlinear DOF (gap / hook
        open or closed, multilinear segment), used by the solver to detect state changes."""
        f = self.k * d
        kt = self.k.copy()
        state = []
        if nonlinear and self.is_nonlinear:
            for i in np.where(self.nl)[0]:
                if self.kind == "multilinear_elastic":
                    # CSI Analysis Reference Manual, Multi-Linear Elasticity Property: the same
                    # piecewise-linear curve for loading and unloading
                    D, F = self.curves[i]
                    s = int(np.clip(np.searchsorted(D, d[i], side="right") - 1, 0, len(D) - 2))
                    slope = (F[s + 1] - F[s]) / (D[s + 1] - D[s])
                    f[i] = F[s] + slope * (d[i] - D[s])
                    kt[i] = slope
                    state.append(s)
                    continue
                if self.kind == "gap":
                    g = d[i] + self.opening[i]
                    active = g <= 0.0
                else:
                    g = d[i] - self.opening[i]
                    active = g >= 0.0
                f[i] = self.k_nl[i] * g if active else 0.0
                kt[i] = self.k_nl[i] if active else 0.0
                state.append(bool(active))
        return (f, kt, tuple(state)) if with_state else (f, kt)

    def K_global_without_nonlinear(self) -> np.ndarray:
        """Global stiffness of the linear degrees of freedom only (nonlinear ones removed)."""
        k = np.where(self.nl, 0.0, self.k)
        return self._to_global(self.B.T @ np.diag(k) @ self.B)

    def joint_forces_from(self, f: np.ndarray) -> np.ndarray:
        """Forces the link exerts on its joints (global) for internal spring forces f."""
        fg = -(self.T.T @ (self.B.T @ np.asarray(f, float)))
        return fg[6:] if self.one_joint else fg

    def deformations(self, d_global: np.ndarray) -> np.ndarray:
        """Internal deformations du1, du2, du3, dr1, dr2, dr3 from the global displacements of
        the link joints (12 values, or 6 for a one-joint link)."""
        d = np.asarray(d_global, float)
        if self.one_joint:
            d = np.concatenate([np.zeros(6), d])
        return self.B @ (self.T @ d)

    def forces(self, d_global: np.ndarray) -> np.ndarray:
        """Internal spring forces P, V2, V3, T, M2, M3."""
        return self.k * self.deformations(d_global)

    def joint_forces(self, d_global: np.ndarray) -> np.ndarray:
        """Forces the link exerts on its joints, global axes (12 values: joint i then joint j;
        6 values, at the joint, for a one-joint link)."""
        d = np.asarray(d_global, float)
        f = -(self.K_global @ d)
        return f


def grounded_geometric_unit(e1: Sequence[float]) -> np.ndarray:
    """Geometric stiffness (6 x 6, global) of a link or spring to the ground, axis e1, for an axial force P = 1.

    The energy is P/2 (u x theta) . e1: a transverse displacement u of the joint gives the moment P u / 2 (the other
    half goes to the ground) and a rotation theta the shear force P theta / 2."""
    x, y, z = np.asarray(e1, float)
    S = 0.5 * np.array([[0.0, z, -y], [-z, 0.0, x], [y, -x, 0.0]])
    K = np.zeros((6, 6))
    K[:3, 3:] = S
    K[3:, :3] = S.T
    return K


def geometric_unit(R: np.ndarray, L: float) -> np.ndarray:
    """Geometric stiffness (12 x 12, global) of a two-joint link for an axial force P = 1 (tension positive).

    CSI Analysis Reference Manual, chapter "The Link/Support Element - Basic", section "P-Delta forces": the moment of P
    on the relative transverse displacement D of the joints is balanced by a couple of shear forces P D / L. In a link
    of zero length it is balanced by moments, half at each joint. Checked with statics in
    tests/test_p_delta.py."""
    K = np.zeros((12, 12))
    for a, moment, s in ((1, 5, -0.5), (2, 4, 0.5)):          # axis 2 with rotation 3, axis 3 with rotation 2
        d = np.zeros(12)                                        # relative displacement u_i - u_j
        d[a], d[a + 6] = 1.0, -1.0
        if L > 0.0:
            K += np.outer(d, d) / L
        else:
            m = np.zeros(12)
            m[moment] = m[moment + 6] = s
            K += np.outer(d, m) + np.outer(m, d)
    T = np.kron(np.eye(4), R)
    return T.T @ K @ T
