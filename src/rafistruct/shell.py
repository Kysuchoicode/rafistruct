"""Four-node flat shell elements, Shell-Thin and Shell-Thick.

Both types share the membrane: the 4-node element with two condensed incompatible modes (QM6),
and a weak drilling spring about the normal (1/1000 of the smallest bending rotational diagonal
term, Bathe, Finite Element Procedures, 2nd ed., Example 4.19).

Shell-Thin ("thin", the default): Kirchhoff plate, no transverse shear deformation. PyNite
Quad3D (MIT licence) DKMQ bending with the shear parameters set to zero, which is the DKQ element
(Discrete Kirchhoff Quadrilateral); the membrane part of Quad3D (bilinear, too stiff in in-plane
bending) is replaced by QM6.

Shell-Thick ("thick"): own MITC4 (Mixed Interpolation of Tensorial Components) bending element,
a Mindlin/Reissner plate without shear locking.
  E. N. Dvorkin, K. J. Bathe, "A continuum mechanics based four-node shell element for general
  non-linear analysis", Engineering Computations 1 (1984) 77-88.
  K. J. Bathe, "Finite Element Procedures", 2nd ed. (2014), section 5.4.2.
  Bilinear rotations and deflection; the transverse shear strains are interpolated from their
  covariant components at the four mid-side tying points; shear correction factor 5/6.
  Formulated in the local axes, node coordinates projected onto the mean 1-2 plane.

ShellElement gives, for either type:
- the 24x24 global stiffness matrix for assembly in the RafiStruct solver;
- distributed surface loads (pressure, self weight);
- shell forces in the local axes (default axes, turned by the angle of the shell):
  F11, F22, F12 (membrane forces / unit length), M11, M22, M12 (moments / unit length),
  V13, V23 (out-of-plane shear / unit length).
"""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, Optional, Sequence

import numpy as np

VERTICAL_TOL = 1e-3
_GP = 1.0 / math.sqrt(3.0)
# Positions of the 4 nodes in the natural coordinates (xi, eta)
NODE_XI_ETA = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
SHEAR_FACTOR = 5.0 / 6.0
DRILLING_RATIO = 1.0e-3

# Local DOF indices in the 24-vector [u1, u2, u3, r1, r2, r3] x 4 nodes
_MEMBRANE_DOF = [6 * k + i for k in range(4) for i in (0, 1)]
_BENDING_DOF = [6 * k + i for k in range(4) for i in (2, 3, 4)]
_DRILL_DOF = [6 * k + 5 for k in range(4)]


def shell_local_axes(xyz: np.ndarray, angle: float = 0.0) -> np.ndarray:
    """Local axes for an area element (rows = e1, e2, e3).

    e3: normal by the right-hand rule with the node order.
    Horizontal area: e2 = +Y. Otherwise: the 3-2 plane is vertical, e2 points up.
    angle: axes 1 and 2 are turned by it about axis 3 (degrees), counter-clockwise when axis 3 points towards the viewer.
    Axis 3 does not depend on it.
    """
    n = np.cross(xyz[2] - xyz[0], xyz[3] - xyz[1])
    e3 = n / np.linalg.norm(n)
    Z = np.array([0.0, 0.0, 1.0])
    if np.linalg.norm(np.cross(e3, Z)) < VERTICAL_TOL:
        e2 = np.array([0.0, 1.0, 0.0])
        e2 = e2 - (e2 @ e3) * e3
    else:
        e2 = Z - (Z @ e3) * e3
    e2 /= np.linalg.norm(e2)
    e1 = np.cross(e2, e3)
    if angle:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        e1, e2 = c * e1 + s * e2, c * e2 - s * e1
    return np.vstack([e1, e2, e3])


def _scaled(D: np.ndarray, f11: float, f22: float, f12: float) -> np.ndarray:
    """Stiffness matrix D (3 x 3: 11, 22, 12) with property modifiers. The Poisson coupling term gets
    sqrt(f11 f22): the matrix stays positive definite, and equal factors scale the whole matrix."""
    c = math.sqrt(f11 * f22)
    return D * np.array([[f11, c, 1.0], [c, f22, 1.0], [1.0, 1.0, f12]])


def _strain_rotation(Q: np.ndarray) -> np.ndarray:
    """Matrix that turns strains [e11, e22, g12] (or curvatures) from axes p to axes s = Q p, from the tensor
    transformation e_s = Q e_p Q'."""
    (a, b), (c, d) = Q
    return np.array([[a * a, b * b, a * b], [c * c, d * d, c * d], [2 * a * c, 2 * b * d, a * d + b * c]])


class _Combo:
    def __init__(self):
        self.factors = {}


class _ThinShell:
    """Shell-Thin: PyNite Quad3D with zero shear parameters (DKQ bending) and the QM6 membrane."""

    def __init__(self, xyz: Sequence[Sequence[float]], E: float, nu: float, t: float,
                 modifiers: Sequence[float] = (1.0,) * 10, angle: float = 0.0):
        from Pynite.Quad3D import Quad3D

        self.xyz = np.asarray(xyz, float).reshape(4, 3)
        if t <= 0:
            raise ValueError("Shell thickness must be positive")
        self.t = t
        mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))
        self._model = SimpleNamespace(materials={"M": mat}, load_combos={"_": _Combo()})
        self._nodes = [SimpleNamespace(name=f"n{k}", X=p[0], Y=p[1], Z=p[2],
                                       DX={}, DY={}, DZ={}, RX={}, RY={}, RZ={})
                       for k, p in enumerate(self.xyz)]
        self.quad = Quad3D("q", *self._nodes, t, "M", self._model)
        # Kirchhoff plate: no transverse shear deformation. With the shear parameters phi_k = 0
        # DKMQ reduces to DKQ (Katili, "A new discrete Kirchhoff-Mindlin element based on
        # Mindlin-Reissner plate theory and assumed shear strain fields - part II",
        # IJNME 36 (1993) 1885-1908).
        self.quad.phi_k = lambda k: 0.0
        # Replace the bilinear membrane stiffness of Quad3D by the QM6 membrane
        self.quad._local_coords()                # Quad3D sets its local node coordinates lazily
        T = np.asarray(self.quad.T(), float)
        if any(v != 1.0 for v in modifiers[:6]):
            # modifiers belong to the local axes 1 and 2: turn the modified matrices to the PyNite axes.
            # A Kirchhoff plate has no shear deformation, so v13 and v23 have no effect
            u, _, v = np.linalg.svd(shell_local_axes(self.xyz, angle)[:2] @ T[:2, :3].T)
            R = _strain_rotation(u @ v)         # nearest rotation: the normals of a warped element differ a little
            Cm = R.T @ _scaled(np.asarray(self.quad.Cm(), float), *modifiers[:3]) @ R
            Hb = R.T @ _scaled(np.asarray(self.quad.Hb(), float), *modifiers[3:6]) @ R
            self.quad.Cm, self.quad.Hb = (lambda: Cm), (lambda: Hb)
        k_q4 = np.asarray(self.quad.ke_m(), float)
        k8, self._Bm_alpha, self._membrane_free = _qm6_membrane(self.quad)
        k_qm6 = np.zeros((24, 24))
        k_qm6[np.ix_(_PN_MEMBRANE_DOF, _PN_MEMBRANE_DOF)] = k8
        self.K_global = np.asarray(self.quad.Ke(), float) + T.T @ (k_qm6 - k_q4) @ T
        self.R_p = np.asarray(self.quad.T()[:3, :3], float)   # PyNite axes
        self.R_s = shell_local_axes(self.xyz, angle)          # local axes
        self.area = self._area()
        if self.area <= 0:
            raise ValueError("Shell element has zero area")
        # Flatness check: deviation from the mean plane
        c = self.xyz.mean(0)
        warp = np.max(np.abs((self.xyz - c) @ self.R_s[2]))
        self.warping = float(warp / math.sqrt(self.area))

    # --- geometry ---------------------------------------------------------
    @staticmethod
    def _N(xi, eta):
        return 0.25 * np.array([(1 - xi) * (1 - eta), (1 + xi) * (1 - eta),
                                (1 + xi) * (1 + eta), (1 - xi) * (1 + eta)])

    def _dA(self, xi, eta):
        dN_dxi = 0.25 * np.array([-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)])
        dN_deta = 0.25 * np.array([-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)])
        a = dN_dxi @ self.xyz
        b = dN_deta @ self.xyz
        return float(np.linalg.norm(np.cross(a, b)))

    def _area(self):
        return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)

    # --- loads ------------------------------------------------------------
    def surface_load(self, q_global: np.ndarray) -> np.ndarray:
        """Global nodal force vector (24) due to a surface load q (force/area, global): one vector, uniform, or one
        for each corner (4x3), bilinear in between."""
        f = np.zeros(24)
        for xi, eta in NODE_XI_ETA:
            N = self._N(xi * _GP, eta * _GP)
            q = q_global if np.ndim(q_global) == 1 else N @ q_global
            dA = self._dA(xi * _GP, eta * _GP)
            for k in range(4):
                f[6 * k:6 * k + 3] += N[k] * dA * q
        return f

    def free_strain_load(self, corners: np.ndarray) -> np.ndarray:
        """Global nodal forces (24) of the restrained element under the free strain e + g z, [e, g] at the corners (4x2)."""
        q = self.quad
        f = np.zeros(24)
        f[_PN_MEMBRANE_DOF] = self._membrane_free(corners[:, 0])[0]
        Hk = np.asarray(q.Hb(), float) @ _EQUAL * self._normal_sign()
        fb = np.zeros(12)
        for a, b in NODE_XI_ETA:
            xi, eta = a * _GP, b * _GP
            g = self._N(xi, eta) @ corners[:, 1]
            fb += np.asarray(q.B_b(xi, eta), float).T @ Hk * (g * np.linalg.det(np.asarray(q.J(xi, eta), float)))
        f[_PN_BENDING_DOF] = _PN_BENDING_SIGN * fb
        return np.asarray(q.T(), float).T @ f

    def _normal_sign(self) -> float:
        return 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -1.0

    # --- internal forces --------------------------------------------------
    def _set_disp(self, U24: np.ndarray):
        for k, n in enumerate(self._nodes):
            d = U24[6 * k:6 * k + 6]
            n.DX["_"], n.DY["_"], n.DZ["_"] = float(d[0]), float(d[1]), float(d[2])
            n.RX["_"], n.RY["_"], n.RZ["_"] = float(d[3]), float(d[4]), float(d[5])

    def _membrane_bending(self, xi: float, eta: float, corners: Optional[np.ndarray] = None):
        """Membrane force and moment tensors (2x2) in local axes at (xi, eta); corners: free strain, see forces."""
        q = self.quad
        m = np.asarray(q.moment(xi, eta, True, "_"), float).ravel()
        if corners is not None:
            m = m - np.asarray(q.Hb(), float) @ _EQUAL * (self._normal_sign() * (self._N(xi, eta) @ corners[:, 1]))
        s = self._membrane_stress(xi, eta, corners) * self.t
        Mp = np.array([[_SIGN_M[0] * m[0], _SIGN_M[2] * m[2]],
                       [_SIGN_M[2] * m[2], _SIGN_M[1] * m[1]]])
        Np = np.array([[s[0], s[2]], [s[2], s[1]]])
        T = self.R_s[:2] @ self.R_p[:2].T        # PyNite axes (x, y) -> local axes (1, 2)
        flip = self._normal_sign()
        return T @ Np @ T.T, flip * (T @ Mp @ T.T)

    def _membrane_stress(self, xi: float, eta: float, corners: Optional[np.ndarray] = None) -> np.ndarray:
        """QM6 membrane stresses [Sx, Sy, Txy] (PyNite local axes) at (xi, eta).

        Evaluated at the 2x2 Gauss points and extrapolated bilinearly, as Quad3D.membrane does."""
        q = self.quad
        d = np.asarray(q.d("_"), float).ravel()[_PN_MEMBRANE_DOF]
        Cm = np.asarray(q.Cm(), float)
        H = self._N(xi / _GP, eta / _GP)
        s = np.zeros(3)
        free = None if corners is None else self._membrane_free(corners[:, 0])[1]
        for k, (a, b) in enumerate(NODE_XI_ETA):
            B = self._Bm_alpha(a * _GP, b * _GP)        # 3 x 8, incompatible modes condensed
            e = B @ d if free is None else B @ d + free(a * _GP, b * _GP)
            s += H[k] * (Cm @ e)
        return s

    def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0,
               corners: Optional[np.ndarray] = None) -> Dict[str, float]:
        """Internal forces at point (xi, eta) in local axes. corners: free strain [e, g] at the corners (4x2),
        e + g z over the thickness, that causes no stress.

        Convention: positive F = tension; M11, M22 positive when causing tension on the -3 face (bottom
        fibre in tension for a horizontal slab with axis 3 up); V13, V23 are shear forces in the
        +3 direction on the faces with normal +1, +2.

        Shear forces are derived from moment equilibrium within the element
        (V13 = -(dM11/d1 + dM12/d2), V23 = -(dM12/d1 + dM22/d2)), constant
        within an element.
        """
        self._set_disp(np.asarray(U24, float))
        Ns, Ms = self._membrane_bending(xi, eta, corners)
        V = self._shear_from_equilibrium(corners)
        return {"F11": float(Ns[0, 0]), "F22": float(Ns[1, 1]), "F12": float(Ns[0, 1]),
                "M11": float(Ms[0, 0]), "M22": float(Ms[1, 1]), "M12": float(Ms[0, 1]),
                "V13": float(V[0]), "V23": float(V[1])}

    def _shear_from_equilibrium(self, corners: Optional[np.ndarray] = None) -> np.ndarray:
        # Moments at the 4 nodes (local axes), bilinear interpolation, derivatives at the centre
        Mn = [self._membrane_bending(xi, eta, corners)[1] for xi, eta in NODE_XI_ETA]
        loc = (self.xyz - self.xyz.mean(0)) @ self.R_s[:2].T   # node coordinates in the 1-2 plane
        dN = 0.25 * np.array([[-1.0, 1.0, 1.0, -1.0],         # dN/dxi at the centre
                              [-1.0, -1.0, 1.0, 1.0]])        # dN/deta at the centre
        Jm = dN @ loc                                          # 2x2: d(1,2)/d(xi,eta)
        dN12 = np.linalg.solve(Jm, dN)                         # dN/d1, dN/d2
        M11 = np.array([M[0, 0] for M in Mn])
        M22 = np.array([M[1, 1] for M in Mn])
        M12 = np.array([M[0, 1] for M in Mn])
        V13 = -(dN12[0] @ M11 + dN12[1] @ M12)
        V23 = -(dN12[0] @ M12 + dN12[1] @ M22)
        return np.array([V13, V23])


# Local membrane degrees of freedom (u, v of the 4 nodes) in the 24 x 24 Quad3D local matrix
_PN_MEMBRANE_DOF = [0, 1, 6, 7, 12, 13, 18, 19]
# Order and sign of the bending degrees of freedom in Quad3D.B_b (as in Quad3D.moment)
_PN_BENDING_DOF = [2, 4, 3, 8, 10, 9, 14, 16, 15, 20, 22, 21]
_PN_BENDING_SIGN = np.array([1.0, 1.0, -1.0] * 4)
# A thermal strain (curvature) is the same in all directions, whatever the axes: [e11, e22, g12]
_EQUAL = np.array([1.0, 1.0, 0.0])


def _membrane_free_strain(points, B_alpha, B_of, D, Kaa, e):
    """Nodal forces (8) of the restrained QM6 membrane under a free strain e (values at the corners, bilinear), and the
    function (xi, eta) -> strain that causes stress while the nodes are held.

    The internal modes are free to follow the strain (condensation of their load), so a rectangle under a linear
    temperature has no stress when it is not held. points: [(xi, eta, det J)] of the integration; D: stress resultants."""
    fa = sum(B_alpha(x, y).T @ (D @ _EQUAL) * (_N(x, y) @ e * dJ) for x, y, dJ in points)
    alpha = np.linalg.solve(Kaa, fa)
    f = sum(B_of(x, y).T @ (D @ _EQUAL) * (_N(x, y) @ e * dJ) for x, y, dJ in points)
    return f, lambda x, y: B_alpha(x, y) @ alpha - _EQUAL * (_N(x, y) @ e)


def _qm6_membrane(quad):
    """Membrane stiffness of the 4-node element with incompatible modes, condensed (QM6).

    Source: R. L. Taylor, P. J. Beresford, E. L. Wilson, "A non-conforming element for stress
    analysis", International Journal for Numerical Methods in Engineering 10 (1976) 1211-1219.
    The incompatible modes 1 - xi^2 and 1 - eta^2 are added to u and v; their derivatives use the
    Jacobian at the element centre, scaled by det(J0)/det(J), which makes the element pass the patch
    test for any quadrilateral. 2x2 Gauss integration; the four internal modes are condensed out.
    Rectangular elements represent pure in-plane bending exactly.

    Returns (k8, B_of, free) where k8 is the 8 x 8 stiffness for [u1, v1, ..., u4, v4] in Quad3D local
    axes and B_of(xi, eta) gives the 3 x 8 strain matrix including the condensed internal modes; free(e): see
    _membrane_free_strain.
    """
    t = quad.t
    Cm = np.asarray(quad.Cm(), float)
    J0 = np.asarray(quad.J(0.0, 0.0), float)
    J0inv, detJ0 = np.linalg.inv(J0), np.linalg.det(J0)

    def B_alpha(xi, eta):
        dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])
        dN *= detJ0 / np.linalg.det(np.asarray(quad.J(xi, eta), float))
        Ba = np.zeros((3, 4))
        for k in range(2):
            dx, dy = dN[0, k], dN[1, k]
            Ba[:, 2 * k] = (dx, 0.0, dy)
            Ba[:, 2 * k + 1] = (0.0, dy, dx)
        return Ba

    Kuu, Kua, Kaa = np.zeros((8, 8)), np.zeros((8, 4)), np.zeros((4, 4))
    for a, b in NODE_XI_ETA:
        xi, eta = a * _GP, b * _GP
        Bu = np.asarray(quad.B_m(xi, eta), float)
        Ba = B_alpha(xi, eta)
        dJ = np.linalg.det(np.asarray(quad.J(xi, eta), float))
        Kuu += t * Bu.T @ Cm @ Bu * dJ
        Kua += t * Bu.T @ Cm @ Ba * dJ
        Kaa += t * Ba.T @ Cm @ Ba * dJ
    G = np.linalg.solve(Kaa, Kua.T)            # internal modes: alpha = -G d
    k8 = Kuu - Kua @ G

    def B_of(xi, eta):
        return np.asarray(quad.B_m(xi, eta), float) - B_alpha(xi, eta) @ G

    points = [(a * _GP, b * _GP, np.linalg.det(np.asarray(quad.J(a * _GP, b * _GP), float))) for a, b in NODE_XI_ETA]
    return k8, B_of, lambda e: _membrane_free_strain(points, B_alpha, B_of, t * Cm, Kaa, e)


# Sign factors that bring Quad3D results to the RafiStruct convention. Determined by the
# analytical problems in tests/test_shells.py (Navier plate, cantilever, pure torsion).
_SIGN_M = (-1.0, -1.0, -1.0)


def _N(xi, eta):
    return 0.25 * np.array([(1 - xi) * (1 - eta), (1 + xi) * (1 - eta),
                            (1 + xi) * (1 + eta), (1 - xi) * (1 + eta)])


def _dN(xi, eta):
    """Rows: dN/dxi, dN/deta."""
    return 0.25 * np.array([[-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)],
                            [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])


class _ThickShell:
    """Shell-Thick: MITC4 bending with the QM6 membrane."""

    def __init__(self, xyz: Sequence[Sequence[float]], E: float, nu: float, t: float,
                 modifiers: Sequence[float] = (1.0,) * 10, angle: float = 0.0):
        self.xyz = np.asarray(xyz, float).reshape(4, 3)
        if t <= 0:
            raise ValueError("Shell thickness must be positive")
        self.t, self.E, self.nu = t, E, nu
        self.R_s = shell_local_axes(self.xyz, angle)          # local axes
        self.area = self._area()
        if self.area <= 0:
            raise ValueError("Shell element has zero area")
        # Flatness check: deviation from the mean plane
        c = self.xyz.mean(0)
        warp = np.max(np.abs((self.xyz - c) @ self.R_s[2]))
        self.warping = float(warp / math.sqrt(self.area))
        # Node coordinates in the local 1-2 plane
        self.loc = (self.xyz - c) @ self.R_s[:2].T
        for xi, eta in NODE_XI_ETA:
            if np.linalg.det(self._J(xi * _GP, eta * _GP)) <= 0:
                raise ValueError("Shell element is distorted (Jacobian not positive); "
                                 "check the node order and that the quadrilateral is convex")
        G = E / (2 * (1 + nu))
        self.Cm = E * t / (1 - nu ** 2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
        self.Db = self.Cm * t ** 2 / 12.0
        self.Ds = SHEAR_FACTOR * G * t * np.eye(2)
        if any(v != 1.0 for v in modifiers[:8]):
            self.Cm, self.Db = _scaled(self.Cm, *modifiers[:3]), _scaled(self.Db, *modifiers[3:6])
            self.Ds = self.Ds * np.diag(modifiers[6:8])

        k = np.zeros((24, 24))
        km, self._Bm_of, self._membrane_free = self._qm6_membrane()
        k[np.ix_(_MEMBRANE_DOF, _MEMBRANE_DOF)] = km
        kb = self._mitc4_bending()
        k[np.ix_(_BENDING_DOF, _BENDING_DOF)] = kb
        rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb
        k_rz = DRILLING_RATIO * np.min(np.abs(np.diag(kb)[rot]))
        k[_DRILL_DOF, _DRILL_DOF] = k_rz
        self.K_local = k
        self.T = np.kron(np.eye(8), self.R_s)                  # global -> local, 24 x 24
        self.K_global = self.T.T @ k @ self.T

    # --- geometry ---------------------------------------------------------
    _N = staticmethod(_N)

    def _J(self, xi, eta):
        """Jacobian [[dx/dxi, dy/dxi], [dx/deta, dy/deta]] in the local 1-2 plane."""
        return _dN(xi, eta) @ self.loc

    def _dA(self, xi, eta):
        dn = _dN(xi, eta)
        a = dn[0] @ self.xyz
        b = dn[1] @ self.xyz
        return float(np.linalg.norm(np.cross(a, b)))

    def _area(self):
        return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)

    def _dNxy(self, xi, eta):
        J = self._J(xi, eta)
        return np.linalg.solve(J, _dN(xi, eta)), np.linalg.det(J)

    # --- membrane (QM6) ---------------------------------------------------
    def _Bm(self, xi, eta):
        dNxy, _ = self._dNxy(xi, eta)
        B = np.zeros((3, 8))
        B[0, 0::2] = dNxy[0]
        B[1, 1::2] = dNxy[1]
        B[2, 0::2] = dNxy[1]
        B[2, 1::2] = dNxy[0]
        return B

    def _qm6_membrane(self):
        """Membrane stiffness of the 4-node element with incompatible modes, condensed (QM6).

        Source: R. L. Taylor, P. J. Beresford, E. L. Wilson, "A non-conforming element for stress
        analysis", International Journal for Numerical Methods in Engineering 10 (1976) 1211-1219.
        The incompatible modes 1 - xi^2 and 1 - eta^2 are added to u1 and u2; their derivatives use
        the Jacobian at the element centre, scaled by det(J0)/det(J), which makes the element pass
        the patch test for any quadrilateral. 2x2 Gauss integration; the four internal modes are
        condensed out. Rectangular elements represent pure in-plane bending exactly.

        Returns (k8, B_of, free): k8 is the 8 x 8 stiffness for [u1, u2] of the 4 nodes (local axes) and
        B_of(xi, eta) gives the 3 x 8 strain matrix including the condensed internal modes; free(e): see
        _membrane_free_strain.
        """
        J0 = self._J(0.0, 0.0)
        J0inv, detJ0 = np.linalg.inv(J0), np.linalg.det(J0)
        Cm = self.Cm

        def B_alpha(xi, eta):
            dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])
            dN *= detJ0 / np.linalg.det(self._J(xi, eta))
            Ba = np.zeros((3, 4))
            for k in range(2):
                dx, dy = dN[0, k], dN[1, k]
                Ba[:, 2 * k] = (dx, 0.0, dy)
                Ba[:, 2 * k + 1] = (0.0, dy, dx)
            return Ba

        Kuu, Kua, Kaa = np.zeros((8, 8)), np.zeros((8, 4)), np.zeros((4, 4))
        for a, b in NODE_XI_ETA:
            xi, eta = a * _GP, b * _GP
            Bu, Ba = self._Bm(xi, eta), B_alpha(xi, eta)
            dJ = np.linalg.det(self._J(xi, eta))
            Kuu += Bu.T @ Cm @ Bu * dJ
            Kua += Bu.T @ Cm @ Ba * dJ
            Kaa += Ba.T @ Cm @ Ba * dJ
        G = np.linalg.solve(Kaa, Kua.T)            # internal modes: alpha = -G d
        k8 = Kuu - Kua @ G

        def B_of(xi, eta):
            return self._Bm(xi, eta) - B_alpha(xi, eta) @ G

        points = [(a * _GP, b * _GP, np.linalg.det(self._J(a * _GP, b * _GP))) for a, b in NODE_XI_ETA]
        return k8, B_of, lambda e: _membrane_free_strain(points, B_alpha, B_of, Cm, Kaa, e)

    # --- bending (MITC4) --------------------------------------------------
    # Kinematics (local axes 1, 2, 3 = x, y, z; rotations r1, r2 by the right-hand rule):
    #   u1 = z r2, u2 = -z r1
    #   curvatures: kx = d r2/dx, ky = -d r1/dy, kxy = d r2/dy - d r1/dx
    #   shear strains: gxz = dw/dx + r2, gyz = dw/dy - r1
    # Bending DOFs per node: [w, r1, r2].
    def _Bb(self, xi, eta):
        dNxy, _ = self._dNxy(xi, eta)
        B = np.zeros((3, 12))
        B[0, 2::3] = dNxy[0]
        B[1, 1::3] = -dNxy[1]
        B[2, 2::3] = dNxy[1]
        B[2, 1::3] = -dNxy[0]
        return B

    def _cov_shear_row(self, xi, eta, comp):
        """Row (12) of the covariant transverse shear strain e_xi,z (comp=0) or e_eta,z (comp=1)
        computed from the displacement interpolation at (xi, eta)."""
        N, dN, J = _N(xi, eta), _dN(xi, eta), self._J(xi, eta)
        row = np.zeros(12)
        # e_comp = dw/d(xi|eta) + dx/d(.) * r2 - dy/d(.) * r1
        row[0::3] = dN[comp]
        row[1::3] = -J[comp, 1] * N
        row[2::3] = J[comp, 0] * N
        return row

    def _Bs(self, xi, eta):
        """MITC4 assumed transverse shear strains [gxz, gyz] (2 x 12).

        Dvorkin & Bathe (1984): e_xi,z tied at A (0, 1) and C (0, -1); e_eta,z tied at
        B (1, 0) and D (-1, 0); gamma = J^-1 [e_xi,z, e_eta,z]."""
        eA, eC = self._tying[0], self._tying[1]
        eB, eD = self._tying[2], self._tying[3]
        e = np.vstack([0.5 * (1 + eta) * eA + 0.5 * (1 - eta) * eC,
                       0.5 * (1 + xi) * eB + 0.5 * (1 - xi) * eD])
        return np.linalg.solve(self._J(xi, eta), e)

    def _mitc4_bending(self):
        self._tying = (self._cov_shear_row(0.0, 1.0, 0), self._cov_shear_row(0.0, -1.0, 0),
                       self._cov_shear_row(1.0, 0.0, 1), self._cov_shear_row(-1.0, 0.0, 1))
        kb = np.zeros((12, 12))
        for a, b in NODE_XI_ETA:
            xi, eta = a * _GP, b * _GP
            dJ = np.linalg.det(self._J(xi, eta))
            Bb, Bs = self._Bb(xi, eta), self._Bs(xi, eta)
            kb += (Bb.T @ self.Db @ Bb + Bs.T @ self.Ds @ Bs) * dJ
        return kb

    # --- loads ------------------------------------------------------------
    def surface_load(self, q_global: np.ndarray) -> np.ndarray:
        """Global nodal force vector (24) due to a surface load q (force/area, global): one vector, uniform, or one
        for each corner (4x3), bilinear in between."""
        f = np.zeros(24)
        for xi, eta in NODE_XI_ETA:
            N = _N(xi * _GP, eta * _GP)
            q = q_global if np.ndim(q_global) == 1 else N @ q_global
            dA = self._dA(xi * _GP, eta * _GP)
            for k in range(4):
                f[6 * k:6 * k + 3] += N[k] * dA * q
        return f

    def free_strain_load(self, corners: np.ndarray) -> np.ndarray:
        """Global nodal forces (24) of the restrained element under the free strain e + g z, [e, g] at the corners (4x2)."""
        f = np.zeros(24)
        f[_MEMBRANE_DOF] = self._membrane_free(corners[:, 0])[0]
        for a, b in NODE_XI_ETA:
            xi, eta = a * _GP, b * _GP
            g = _N(xi, eta) @ corners[:, 1]
            f[_BENDING_DOF] += self._Bb(xi, eta).T @ (self.Db @ _EQUAL) * (g * np.linalg.det(self._J(xi, eta)))
        return self.T.T @ f

    # --- internal forces --------------------------------------------------
    def _gauss_extrapolate(self, f, xi, eta):
        """Evaluate f at the 2x2 Gauss points and extrapolate bilinearly to (xi, eta)."""
        H = _N(xi / _GP, eta / _GP)
        return sum(H[k] * f(a * _GP, b * _GP) for k, (a, b) in enumerate(NODE_XI_ETA))

    def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0,
               corners: Optional[np.ndarray] = None) -> Dict[str, float]:
        """Internal forces at point (xi, eta) in local axes. corners: free strain [e, g] at the corners (4x2),
        e + g z over the thickness, that causes no stress.

        Convention: positive F = tension; M11, M22 positive when causing tension on the -3 face (bottom
        fibre in tension for a horizontal slab with axis 3 up); V13, V23 are shear forces in the
        +3 direction on the faces with normal +1, +2.

        Membrane forces and moments are evaluated at the 2x2 Gauss points and extrapolated
        bilinearly to (xi, eta). V13, V23 are the MITC4 assumed transverse shear forces at the
        element centre, constant within an element.
        """
        d = self.T @ np.asarray(U24, float)
        dm, db = d[_MEMBRANE_DOF], d[_BENDING_DOF]
        Nf = self._gauss_extrapolate(lambda a, b: self.Cm @ (self._Bm_of(a, b) @ dm), xi, eta)
        # M = integral of sigma * z over the thickness = Db * kappa (tension at +3 positive);
        # M11, M22, M12 have the opposite sign (tension at -3 positive).
        M = -self._gauss_extrapolate(lambda a, b: self.Db @ (self._Bb(a, b) @ db), xi, eta)
        V = self.Ds @ (self._Bs(0.0, 0.0) @ db)
        if corners is not None:
            Nf = Nf + self._gauss_extrapolate(lambda a, b, free=self._membrane_free(corners[:, 0])[1]: self.Cm @ free(a, b), xi, eta)
            M = M + self.Db @ _EQUAL * (_N(xi, eta) @ corners[:, 1])
        return {"F11": float(Nf[0]), "F22": float(Nf[1]), "F12": float(Nf[2]),
                "M11": float(M[0]), "M22": float(M[1]), "M12": float(M[2]),
                "V13": float(V[0]), "V23": float(V[1])}


_SHELL_CLASSES = {"thin": _ThinShell, "thick": _ThickShell}


class ShellElement:
    """One quadrilateral shell element of type "thin" (default) or "thick"."""

    def __init__(self, xyz: Sequence[Sequence[float]], E: float, nu: float, t: float,
                 shell_type: str = "thin", modifiers: Sequence[float] = (1.0,) * 10, angle: float = 0.0):
        if shell_type not in _SHELL_CLASSES:
            raise ValueError(f"Unknown shell type '{shell_type}' (use 'thin' or 'thick')")
        self.shell_type = shell_type
        self._el = _SHELL_CLASSES[shell_type](xyz, E, nu, t, modifiers, angle)
        for name in ("xyz", "t", "K_global", "R_s", "area", "warping"):
            setattr(self, name, getattr(self._el, name))

    def surface_load(self, q_global: np.ndarray) -> np.ndarray:
        """Global nodal force vector (24) due to a surface load q (force/area, global): one vector, uniform, or one
        for each corner (4x3), bilinear in between."""
        return self._el.surface_load(q_global)

    def free_displacements(self, strain: np.ndarray) -> np.ndarray:
        """Global nodal displacements (24) of the unrestrained element under a free (thermal) strain
        e + g z, z along axis 3. Both element types represent a constant strain and a constant
        curvature exactly (patch test), so K U_free are the nodal forces of the restrained element and
        the internal forces are those of U - U_free."""
        e, g = strain
        p = self.xyz - self.xyz.mean(0)
        x, y = (p @ self.R_s[:2].T).T
        U = np.zeros((4, 6))
        U[:, :3] = e * p - np.outer(0.5 * g * (x ** 2 + y ** 2), self.R_s[2])
        U[:, 3:] = g * (np.outer(x, self.R_s[1]) - np.outer(y, self.R_s[0]))
        return U.ravel()

    def free_strain_load(self, strain: np.ndarray) -> np.ndarray:
        """Global nodal forces (24) of the restrained element under a free strain [e, g], the same over the element
        (see free_displacements), or one row for each corner (4x2), bilinear in between: the integral of B' D strain."""
        mean, corners = self._split(strain)
        f = self.K_global @ self.free_displacements(mean)
        return f if corners is None else f + self._el.free_strain_load(corners)

    @staticmethod
    def _split(strain: np.ndarray):
        """Constant part of a free strain, and the rest at the corners (None: no rest)."""
        if np.ndim(strain) == 1:
            return strain, None
        mean = np.mean(strain, axis=0)
        return mean, strain - mean

    def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0,
               strain: Optional[np.ndarray] = None) -> Dict[str, float]:
        """Internal forces at point (xi, eta) in local axes (see the element classes). strain: free strain as in
        free_strain_load; the stresses come from the strain beyond it."""
        if strain is None:
            return self._el.forces(U24, xi, eta)
        mean, corners = self._split(strain)
        return self._el.forces(U24 - self.free_displacements(mean), xi, eta, corners)
