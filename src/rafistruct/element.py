"""3D frame element (exact Timoshenko, 2 nodes, 12 degrees of freedom).

The stiffness matrix and fixed-end forces are derived from the flexibility matrix of a
cantilever (force method). This is exact for both bending and shear,
for any piecewise uniform or trapezoidal distributed load and point loads.

Local degrees of freedom at each end: u1, u2, u3, r1, r2, r3.
internal_forces returns forces / moments acting on the positive face (normal
+1) in the positive directions of axes 1, 2, 3. Analysis.frame_forces_at flips M2
to the sign convention of the results.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import cached_property
from typing import List, Tuple

import numpy as np

# 3-point Gauss rule on [-1, 1] (exact up to degree 5 polynomials)
_GP = np.array([-math.sqrt(3.0 / 5.0), 0.0, math.sqrt(3.0 / 5.0)])
_GW = np.array([5.0 / 9.0, 8.0 / 9.0, 5.0 / 9.0])
_GP10, _GW10 = np.polynomial.legendre.leggauss(10)

VERTICAL_TOL = 1e-3


def skew(v: np.ndarray) -> np.ndarray:
    return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])


def local_axes(xi, xj, angle_deg: float = 0.0) -> Tuple[np.ndarray, float]:
    """Local axes, default orientation.

    Returns (R, L) where the rows of R are the unit vectors e1, e2, e3 (global).
    - Non-vertical member: the 1-2 plane is vertical, axis 2 points up.
    - Vertical member: axis 2 along global +X.
    """
    xi = np.asarray(xi, float)
    xj = np.asarray(xj, float)
    d = xj - xi
    L = float(np.linalg.norm(d))
    if L <= 0.0:
        raise ValueError("Element has zero length")
    e1 = d / L
    Z = np.array([0.0, 0.0, 1.0])
    c = np.cross(e1, Z)
    if np.linalg.norm(c) < VERTICAL_TOL:
        e2 = np.array([1.0, 0.0, 0.0])
        e3 = np.cross(e1, e2)
    else:
        e3 = c / np.linalg.norm(c)
        e2 = np.cross(e3, e1)
    if angle_deg:
        a = math.radians(angle_deg)
        e2, e3 = math.cos(a) * e2 + math.sin(a) * e3, -math.sin(a) * e2 + math.cos(a) * e3
    return np.vstack([e1, e2, e3]), L


@dataclass
class LocalLoads:
    """Loads on an element, in local axes, at absolute positions."""

    points: List[Tuple[float, np.ndarray, np.ndarray]] = field(default_factory=list)  # (x, F, M)
    dists: List[Tuple[float, float, np.ndarray]] = field(default_factory=list)  # (a, b, w)
    # Linearly varying part of trapezoidal loads: (a, b, w), zero at a and w at b
    ramps: List[Tuple[float, float, np.ndarray]] = field(default_factory=list)

    # Free strains (thermal): [axial strain, strain per unit length along axis 2, along axis 3], constant along
    # the element, or two rows, at end i and end j, linear in between; they add up
    strains: List[np.ndarray] = field(default_factory=list)

    def empty(self) -> bool:
        return not (self.points or self.dists or self.ramps or self.strains)

    def breakpoints(self, L: float) -> List[float]:
        pts = {0.0, L}
        for x, _, _ in self.points:
            pts.add(min(max(x, 0.0), L))
        for a, b, _ in self.dists + self.ramps:
            pts.add(min(max(a, 0.0), L))
            pts.add(min(max(b, 0.0), L))
        return sorted(pts)

    def resultant_about_i(self) -> Tuple[np.ndarray, np.ndarray]:
        """Total force and total moment (about end i) of the loads."""
        F = np.zeros(3)
        M = np.zeros(3)
        e1 = np.array([1.0, 0.0, 0.0])
        for x, Fp, Mp in self.points:
            F += Fp
            M += Mp + np.cross(x * e1, Fp)
        for a, b, w in self.dists:
            Fw = w * (b - a)
            F += Fw
            M += np.cross(0.5 * (a + b) * e1, Fw)
        for a, b, w in self.ramps:
            q, m = _ramp(a, b, a, b, 0.0)
            F += w * q
            M += np.cross(m * e1, w)
        return F, M

    def right_of(self, x: float) -> np.ndarray:
        """Internal forces (P,V2,V3,T,M2,M3) on the positive face at x due to loads right of x."""
        s = np.zeros(6)
        for xp, Fp, Mp in self.points:
            if xp > x:
                d = xp - x
                s[0:3] += Fp
                s[3:6] += Mp
                s[4] += -d * Fp[2]
                s[5] += d * Fp[1]
        for a, b, w in self.dists:
            lo = max(a, x)
            if b > lo:
                ln = b - lo
                s[0:3] += w * ln
                mom = 0.5 * ((b - x) ** 2 - (lo - x) ** 2)
                s[4] += -mom * w[2]
                s[5] += mom * w[1]
        for a, b, w in self.ramps:
            lo = max(a, x)
            if b > lo:
                q, mom = _ramp(a, b, lo, b, x)
                s[0:3] += w * q
                s[4] += -mom * w[2]
                s[5] += mom * w[1]
        return s

    def left_of(self, x: float) -> Tuple[np.ndarray, np.ndarray]:
        """Total force and moment (about point x) of the loads left of x."""
        F = np.zeros(3)
        M = np.zeros(3)
        for xp, Fp, Mp in self.points:
            if xp <= x:
                d = xp - x  # <= 0
                F += Fp
                M += Mp
                M[1] += -d * Fp[2]
                M[2] += d * Fp[1]
        for a, b, w in self.dists:
            hi = min(b, x)
            if hi > a:
                F += w * (hi - a)
                mom = 0.5 * ((hi - x) ** 2 - (a - x) ** 2)  # integral of (s - x) ds
                M[1] += -mom * w[2]
                M[2] += mom * w[1]
        for a, b, w in self.ramps:
            hi = min(b, x)
            if hi > a:
                q, mom = _ramp(a, b, a, hi, x)
                F += w * q
                M[1] += -mom * w[2]
                M[2] += mom * w[1]
        return F, M


def _ramp(a: float, b: float, lo: float, hi: float, x: float) -> Tuple[float, float]:
    """Resultant and moment about x (integral of (s - x) r ds) over [lo, hi] of the load
    r(s) = (s - a) / (b - a)."""
    t0, t1 = lo - a, hi - a
    q = 0.5 * (t1 ** 2 - t0 ** 2) / (b - a)
    return q, (t1 ** 3 - t0 ** 3) / (3.0 * (b - a)) + (a - x) * q


def geometric_stiffness(L: float, N: float, phi2: float = 0.0, phi3: float = 0.0) -> np.ndarray:
    """Consistent geometric stiffness matrix (12 x 12, local axes, DOFs u1 u2 u3 r1 r2 r3 at
    end i then end j) of a straight member with axial force N (tension positive), from the
    transverse displacement shape functions of a shear-deformable (Timoshenko) beam:
    J.S. Przemieniecki, "Theory of Matrix Structural Analysis", McGraw-Hill 1968, section 15.2
    (beam element with axial force, shear deformation included through phi); with phi = 0 the
    cubic matrix of W. McGuire, R.H. Gallagher, R.D. Ziemian, "Matrix Structural Analysis", 2nd
    ed. 2000, eq. 9.19 (torsion term not included). phi2 = 12 EI3 / (G As2 L^2) for bending in
    the 1-2 plane (u2, r3), phi3 = 12 EI2 / (G As3 L^2) for the 1-3 plane (u3, r2, coupling terms
    of opposite sign since r2 = -du3/dx1).
    Checked in tests/test_p_delta.py."""
    g = np.zeros((12, 12))
    for (u, r, s, phi) in ((1, 5, 1.0, phi2), (2, 4, -1.0, phi3)):   # (u2, r3) and (u3, r2)
        f = 1.0 / (1.0 + phi) ** 2
        a = f * (6.0 / 5.0 + 2.0 * phi + phi * phi)
        b = f * L / 10.0
        c = f * L * L * (2.0 / 15.0 + phi / 6.0 + phi * phi / 12.0)
        d = -f * L * L * (1.0 / 30.0 + phi / 6.0 + phi * phi / 12.0)
        idx = (u, r, u + 6, r + 6)
        m = np.array([[a, s * b, -a, s * b],
                      [s * b, c, -s * b, d],
                      [-a, -s * b, a, -s * b],
                      [s * b, d, -s * b, c]])
        g[np.ix_(idx, idx)] += m
    return N / L * g


class FrameElement:
    """Computations for one frame element.

    offsets, rigid_zone: end length offsets and rigid zone factor (step 13.2). The first and last
    rigid_zone * offset of the element are rigid for bending and shear; axial and torsional deformation
    are not affected (the rigid zone factor is the fraction of the end offset length that is
    rigid for bending and shear deformations). End releases then act at the faces, the ends of
    the clear length, and in a released bending plane the whole offset is rigid (CSI Analysis Reference
    Manual, "The Frame Element", "End Offsets - Effect upon End Releases").
    """

    def __init__(self, xi, xj, E, G, A, I2, I3, J, As2=0.0, As3=0.0, angle=0.0,
                 release_i=(False,) * 6, release_j=(False,) * 6, offsets=(0.0, 0.0), rigid_zone=0.0,
                 shear_centre=(0.0, 0.0), varying=None, I23=0.0):
        """varying: (positions, function x -> [EA, GAs2, GAs3, GJ, EI2, EI3]) for a section that varies along the member; between
        two positions the function must be smooth. Without end offsets. The other values are then not used.
        I23: product of inertia, the integral of y2 y3 over the section. Axes 2 and 3 are then not principal axes, and the
        two bending planes work together: M2 = E (I2 r2' - I23 r3'), M3 = E (I3 r3' - I23 r2')."""
        self.R, self.L = local_axes(xi, xj, angle)
        L = self.L
        # Section rigidities: EA, GAs2, GAs3, GJ, EI2, EI3 (0 -> rigid)
        self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 > 0 else 0.0,
                           G * J, E * I2, E * I3])
        if self.c[0] <= 0 or self.c[3] <= 0 or self.c[4] <= 0 or self.c[5] <= 0:
            raise ValueError("A, J, I2, I3 must be positive")
        self.varying = varying
        if varying is not None:
            if any(v > 0.0 for v in offsets):
                raise ValueError("end offsets with a section that varies along the frame are not supported")
            # mean rigidities: exact for axial force and torsion of the whole member
            inv = self._integrate(lambda x: np.eye(6), lambda x: np.eye(6), [0.0, L])
            self.c = np.array([L / v if v > 0.0 else 0.0 for v in np.diag(inv)])
        self.I23 = float(I23)
        if self.I23:
            if varying is not None:
                raise ValueError("a product of inertia I23 in a section that varies along the frame is not supported")
            if self.I23 ** 2 >= I2 * I3 * (1.0 - 1e-12):
                raise ValueError(f"the product of inertia I23 = {self.I23:g} must be smaller than sqrt(I2 I3)")
        # flexibility of the section in bending: r2', r3' = _bend (M2, M3)
        D = E * (I2 * I3 - self.I23 ** 2)
        self._bend = np.array([[I3, self.I23], [self.I23, I2]]) / D if varying is None else None
        # The torque about the shear centre (y2, y3) twists the section: T + y3 V2 - y2 V3. ``_sections`` turns the internal
        # forces about the centroid into those that do work on the strains of the section.
        self.shear_centre = (float(shear_centre[0]), float(shear_centre[1]))
        self._sections = None
        if any(self.shear_centre):
            self._sections = np.eye(6)
            self._sections[3, 1:3] = self.shear_centre[1], -self.shear_centre[0]
        self._c_strain = self.c
        if self.I23:                # M2 + (I23 / I3) M3 bends the section by r2' with the rigidity E (I2 - I23^2 / I3)
            self._sections = np.eye(6) if self._sections is None else self._sections
            self._sections[4, 5] = self.I23 / I3
            self._c_strain = self.c.copy()
            self._c_strain[4] = E * (I2 - self.I23 ** 2 / I3)
        self.release = np.array(list(release_i) + list(release_j), bool)
        if any(self.shear_centre) and (self.release[3] or self.release[9]):
            raise ValueError("a torsion release of a section with its shear centre away from the centroid (channel) is not supported")
        self.offsets = (float(offsets[0]), float(offsets[1]))
        self.has_offsets = any(v > 0.0 for v in self.offsets)
        # flexible range [p, q] of each bending plane: "2" = V2, M3 (plane 1-2), "3" = V3, M2 (plane 1-3)
        self._flex = {}
        for plane, comps in (("2", (1, 5)), ("3", (2, 4))):
            rigid = [a if any(rel[k] for k in comps) else rigid_zone * a
                     for a, rel in zip(self.offsets, (release_i, release_j))]
            self._flex[plane] = (rigid[0], L - rigid[1])
        if self.I23 and self._flex["2"] != self._flex["3"]:
            raise ValueError("end offsets with a release of only one of M2 and M3 are not supported for a section with a "
                             "product of inertia I23 (angle)")
        self._hinges: List[Tuple[float, int]] = []
        if self.has_offsets:        # releases at the faces instead of at the nodes
            self._hinges = [(x, k) for x, rel in zip(self.clear, (release_i, release_j))
                            for k in range(6) if rel[k]]
            self.release = np.zeros(12, bool)
        # Equilibrium matrix: end j forces -> end i forces
        r = np.array([L, 0.0, 0.0])
        T = np.zeros((6, 6))
        T[0:3, 0:3] = -np.eye(3)
        T[3:6, 3:6] = -np.eye(3)
        T[3:6, 0:3] = -skew(r)
        self._T = T
        Fm = self._integrate(lambda x: self._unit(x), lambda x: self._unit(x), [0.0, L])
        self.Kjj = np.linalg.inv(Fm)
        if self._hinges:
            self._hinge_flexibility()
        B = np.vstack([T, np.eye(6)])  # 12x6
        self.K_full = B @ self.Kjj @ B.T
        self.K_local = self._condense(self.K_full, np.zeros(12))[0]
        # 12x12 transformation matrix
        Tr = np.zeros((12, 12))
        for k in range(4):
            Tr[3 * k:3 * k + 3, 3 * k:3 * k + 3] = self.R
        self.Tr = Tr
        # P-Delta of a section with I23: in each plane the displacements are those of a beam without I23, with the
        # rigidities of bending under M3 alone, E (I3 - I23^2 / I2), and M2 alone, E (I2 - I23^2 / I3).
        # Only the shear deformation makes this differ from the exact shape, less with every division.
        self._planes = None
        if self.I23:
            self._planes = FrameElement(xi, xj, E, G, A, I2 - self.I23 ** 2 / I3, I3 - self.I23 ** 2 / I2, J, As2, As3, angle,
                                        release_i, release_j, offsets, rigid_zone, shear_centre)

    @property
    def clear(self) -> Tuple[float, float]:
        """Positions of the two faces: the ends of the clear length (0 and L without end offsets)."""
        return self.offsets[0], self.L - self.offsets[1]

    def flexible_range(self, plane: str) -> Tuple[float, float]:
        """Part of the element that bends in the plane "2" (axes 1-2, M3) or "3" (axes 1-3, M2)."""
        return self._flex[plane]

    # --- internal helpers -------------------------------------------------
    def _hinge_flexibility(self) -> None:
        """Releases inside the element (force method). A release of force component k at x adds the unknown jump q
        to the end displacement, v = F f_j + G q with G = U(x)' e_k, so that the released force vanishes:
        G' f_j = -(force there from the loads)."""
        G = np.column_stack([self._unit(x)[k] for x, k in self._hinges])
        A = G.T @ self.Kjj @ G
        if np.linalg.cond(A / np.sqrt(np.outer(np.diag(A), np.diag(A)))) > 1e12:
            raise ValueError("End releases make the element unstable")
        self._G, self._K0 = G, self.Kjj
        self._jump = np.linalg.inv(A)
        self.Kjj = self._K0 - self._K0 @ G @ self._jump @ G.T @ self._K0

    def _unit(self, x: float) -> np.ndarray:
        """Internal forces (6 x 6) due to 6 unit loads at end j of the cantilever, column k = load k."""
        U = np.zeros((6, 6))
        d = self.L - x
        for k in range(3):
            U[k, k] = 1.0
        # moment due to a unit force: (d e1) x e_k
        U[4, 2] = -d  # M2 do F3
        U[5, 1] = d   # M3 do F2
        for k in range(3):
            U[3 + k, 3 + k] = 1.0
        return U

    def _integrate(self, fa, fb, bps) -> np.ndarray:
        """Integral of fa^T diag(1/c) fb dx over the segments between breakpoints."""
        if self.varying is not None:
            return self._integrate_varying(fa, fb, bps)
        inv_c = inv_all = np.array([1.0 / c if c > 0 else 0.0 for c in self._c_strain])
        if self.has_offsets:
            bps = sorted({*bps, *self._flex["2"], *self._flex["3"]})
        out = None
        for x0, x1 in zip(bps[:-1], bps[1:]):
            if x1 - x0 <= 1e-14:
                continue
            h = 0.5 * (x1 - x0)
            m = 0.5 * (x1 + x0)
            if self.has_offsets:        # no bending or shear deformation in the rigid zones
                inv_c = inv_all.copy()
                for (p, q), comps in ((self._flex["2"], [1, 5]), (self._flex["3"], [2, 4])):
                    if not p < m < q:
                        inv_c[comps] = 0.0
            for g, w in zip(_GP, _GW):
                x = m + h * g
                a = fa(x).T
                b = fb(x)
                b = b if b.ndim == 2 else b[:, None]
                if self._sections is not None:
                    a, b = a @ self._sections.T, self._sections @ b
                val = w * h * (a * inv_c) @ b
                out = val if out is None else out + val
        return out

    def rigidity(self, x: float) -> np.ndarray:
        """EA, GAs2, GAs3, GJ, EI2, EI3 at x (a shear rigidity of 0 = no shear deformation)."""
        return self.c if self.varying is None else self.varying[1](x)

    def _integrate_varying(self, fa, fb, bps) -> np.ndarray:
        """As _integrate, for rigidities that are functions of x. The integrand is not a polynomial: 10 Gauss points between
        positions where no rigidity changes by more than a factor of 2."""
        out = 0.0
        lo, hi = bps[0], bps[-1]
        xs = sorted({*bps, *(x for x in self.varying[0] if lo < x < hi)})
        for x0, x1 in zip(xs[:-1], xs[1:]):
            if x1 - x0 <= 1e-12 * self.L:
                continue
            h, m = 0.5 * (x1 - x0), 0.5 * (x1 + x0)
            for g, w in zip(_GP10, _GW10):
                x = m + h * g
                c, b = self.varying[1](x), fb(x)
                inv_c = np.array([1.0 / v if v > 0.0 else 0.0 for v in c])
                out = out + w * h * (fa(x).T * inv_c) @ (b if b.ndim == 2 else b[:, None])
        return out

    def _condense(self, K: np.ndarray, f: np.ndarray):
        r = np.where(self.release)[0]
        if r.size == 0:
            return K.copy(), f.copy()
        c = np.where(~self.release)[0]
        Krr = K[np.ix_(r, r)]
        try:
            Krr_inv = np.linalg.inv(Krr)
        except np.linalg.LinAlgError as exc:
            raise ValueError("End releases make the element unstable") from exc
        Kc = np.zeros_like(K)
        fc = np.zeros_like(f)
        Kc[np.ix_(c, c)] = K[np.ix_(c, c)] - K[np.ix_(c, r)] @ Krr_inv @ K[np.ix_(r, c)]
        fc[c] = f[c] - K[np.ix_(c, r)] @ Krr_inv @ f[r]
        return Kc, fc

    # --- API ----------------------------------------------------------------
    @property
    def shear_phi(self) -> Tuple[float, float]:
        """phi2 = 12 EI3 / (G As2 L^2), phi3 = 12 EI2 / (G As3 L^2) (0 without shear
        deformation, As = 0)."""
        L2 = self.L ** 2
        p2 = 12.0 * self.c[5] / (self.c[1] * L2) if self.c[1] > 0 else 0.0
        p3 = 12.0 * self.c[4] / (self.c[2] * L2) if self.c[2] > 0 else 0.0
        return p2, p3

    def K_geometric_local(self, N: float) -> np.ndarray:
        """Geometric stiffness (local) for axial force N, condensed together with the elastic
        stiffness at released ends: K_G = condense(K + G(N)) - condense(K)."""
        G = self._geometric(N)
        if not self.release.any():
            return G
        return self._condense(self.K_full + G, np.zeros(12))[0] - self.K_local

    def _geometric(self, N: float) -> np.ndarray:
        """Geometric stiffness (local) before the condensation of released ends (releases at the faces of an element with
        end offsets are already inside it)."""
        if self.I23:
            return self._planes._geometric(N)
        if self.has_offsets or self.varying is not None:
            return N * self._geometric_unit
        return geometric_stiffness(self.L, N, *self.shear_phi)

    @cached_property
    def _flexibility_from_i(self) -> List[Tuple[float, np.ndarray]]:
        """For a section that varies: (x, integral from 0 to x of U(z)' C^-1 U(z) dz) at the positions of ``varying``, with U the
        internal forces of unit loads at end j."""
        out = [(0.0, np.zeros((6, 6)))]
        for x0, x1 in zip(self.varying[0][:-1], self.varying[0][1:]):
            out.append((x1, out[-1][1] + self._integrate_varying(self._unit, self._unit, [x0, x1])))
        return out

    def _transverse_varying(self, x: float) -> Tuple[np.ndarray, np.ndarray]:
        """As _transverse, for a section that varies along the member (unit load method on the cantilever held at end i)."""
        v = np.hstack([self._T.T, np.eye(6)])            # end j displacement relative to the rigid motion of end i
        F = self.Kjj @ v                                 # end j forces
        x0, f = [p for p in self._flexibility_from_i if p[0] <= x][-1]
        if x > x0:
            f = f + self._integrate_varying(self._unit, self._unit, [x0, x])
        D = f @ F                       # movement of end j when only the part up to x deforms, less the motion of end i
        a = self.L - x                  # back from end j to x: that part of the member is straight
        c = self.rigidity(x)
        U, S = np.zeros((2, 12)), np.zeros((2, 12))
        for row, (kv, km, s) in enumerate(((1, 5, 1.0), (2, 4, -1.0))):
            U[row] = D[kv] - s * a * D[km]
            U[row, km] += s * x
            S[row] = s * D[km]
            S[row, km] += s
            if c[kv] > 0:
                S[row] += F[kv] / c[kv]
        return U, S

    def _transverse(self, x: float) -> Tuple[np.ndarray, np.ndarray]:
        """(displacement, slope), 2 x 12 each: u2(x) - u2(0), u3(x) - u3(0) and their derivatives for unit end
        displacements (local) of an element with end offsets, by integration of the curvature and the shear strain
        (u2' = r3 + V2 / GAs2, r3' = M3 / EI3; u3' = -r2 + V3 / GAs3, r2' = M2 / EI2)."""
        if self.varying is not None:
            return self._transverse_varying(x)
        L = self.L
        v = np.hstack([self._T.T, np.eye(6)])            # end j displacement relative to the rigid motion of end i
        F = self.Kjj @ v                                 # end j forces
        U, S = np.zeros((2, 12)), np.zeros((2, 12))
        for row, (plane, kv, km, s) in enumerate((("2", 1, 5, 1.0), ("3", 2, 4, -1.0))):
            p, q = self._flex[plane]
            t = min(max(x, p), q)
            # M(z) = s (L - z) V + M_j, integrated from p to t, once and weighted with (x - z)
            a = L - p
            h = t - p
            i0, i1 = a * h - h ** 2 / 2, h                               # of (L - z), 1
            y = x - p
            j0, j1 = a * y * h - (a + y) * h ** 2 / 2 + h ** 3 / 3, y * h - h ** 2 / 2
            EI = self.c[km]
            rot = (s * i0 * F[kv] + i1 * F[km]) / EI
            dis = (s * j0 * F[kv] + j1 * F[km]) / EI
            rot[km], dis[km] = rot[km] + 1.0, dis[km] + x                # rotation of end i
            for (xh, k), g in zip(self._hinges, self._jump @ self._G.T @ self._K0 @ v if self._hinges else ()):
                if k == km and x > xh:
                    rot = rot + g
                    dis = dis + (x - xh) * g
            U[row], S[row] = s * dis, s * rot
            if self.c[kv] > 0:
                U[row] += h / self.c[kv] * F[kv]
                if p < x < q:
                    S[row] += F[kv] / self.c[kv]
        return U, S

    @cached_property
    def _geometric_unit(self) -> np.ndarray:
        """Consistent geometric stiffness for N = 1 of an element with end offsets or with a section that varies: the
        integral of u2'^T u2' + u3'^T u3' over the length (Przemieniecki 1968, section 15.2). Exact with end offsets, where
        the slopes are quadratic between the breakpoints; 10 Gauss points between the positions of ``varying``."""
        out = np.zeros((12, 12))
        if self.varying is not None:
            for x0, x1 in zip(self.varying[0][:-1], self.varying[0][1:]):
                h, m = 0.5 * (x1 - x0), 0.5 * (x1 + x0)
                for g, w in zip(_GP10, _GW10):
                    S = self._transverse(m + h * g)[1]
                    out += w * h * S.T @ S
            return out
        bps = sorted({0.0, self.L, *self.clear, *self._flex["2"], *self._flex["3"]})
        for x0, x1 in zip(bps[:-1], bps[1:]):
            h, m = 0.5 * (x1 - x0), 0.5 * (x1 + x0)
            for g, w in zip(_GP, _GW):
                S = self._transverse(m + h * g)[1]
                out += w * h * S.T @ S
        return out

    def local_end_displacements(self, d_global: np.ndarray, N: float = 0.0) -> np.ndarray:
        """End displacements (local, 12) including the displacements of released degrees of
        freedom, recovered from (K + G(N)) d = 0 on the released rows. Loads on the member are
        left out for the P-Delta moment along the member: a pinned member
        with self weight and axial force gives exactly w L^2 / 8 at midspan, i.e. the released rotations follow the chord."""
        d = self.Tr @ d_global
        r = np.where(self.release)[0]
        if r.size:
            c = np.where(~self.release)[0]
            Kt = self.K_full + self._geometric(N)
            rhs = -Kt[np.ix_(r, c)] @ d[c]
            d = d.copy()
            d[r] = np.linalg.solve(Kt[np.ix_(r, r)], rhs)
        return d

    def transverse_offsets(self, d_local: np.ndarray, x: float) -> Tuple[float, float]:
        """Transverse displacements u2(x) - u2(0), u3(x) - u3(0) along the member from the end
        displacements, with the shape functions of the shear-deformable beam (Przemieniecki
        1968, section 5.6; cubic Hermite when phi = 0). Used for the P-Delta moment N (u(x) -
        u(0)) along the member."""
        if self.I23:
            return self._planes.transverse_offsets(d_local, x)
        if self.has_offsets or self.varying is not None:
            u = self._transverse(x)[0] @ d_local
            return float(u[0]), float(u[1])
        xi = x / self.L
        L = self.L
        out = []
        for (u, r, s, phi) in ((1, 5, 1.0, self.shear_phi[0]), (2, 4, -1.0, self.shear_phi[1])):
            k = 1.0 / (1.0 + phi)
            n1 = k * (2 * xi ** 3 - 3 * xi ** 2 - phi * xi + 1 + phi)
            n2 = k * L * (xi ** 3 - (2 + phi / 2) * xi ** 2 + (1 + phi / 2) * xi)
            n3 = k * (-2 * xi ** 3 + 3 * xi ** 2 + phi * xi)
            n4 = k * L * (xi ** 3 - (1 - phi / 2) * xi ** 2 - phi / 2 * xi)
            v = (n1 * d_local[u] + n2 * s * d_local[r] + n3 * d_local[u + 6]
                 + n4 * s * d_local[r + 6])
            out.append(v - d_local[u])
        return out[0], out[1]

    def geometric_shear(self, d_local: np.ndarray, N: float) -> np.ndarray:
        """Shear forces V2, V3 on the sections of the deformed member, less those along the undeformed axes: the part of the
        end forces that the geometric stiffness gives (constant along the member)."""
        return (self._geometric(N) @ d_local)[1:3]

    @property
    def K_global(self) -> np.ndarray:
        return self.Tr.T @ self.K_local @ self.Tr

    def fixed_end_forces(self, loads: LocalLoads) -> np.ndarray:
        """Fixed-end reactions (forces from the supports on the element) in local axes, 12."""
        if loads.empty():
            return np.zeros(12)
        bps = loads.breakpoints(self.L)
        delta0 = self._integrate(lambda x: self._unit(x), lambda x: loads.right_of(x), bps)[:, 0]
        if self._hinges:
            there = np.array([loads.right_of(x)[k] for x, k in self._hinges])
            jump = self._jump @ (there - self._G.T @ self._K0 @ delta0)
            fj = -self._K0 @ (delta0 + self._G @ jump)
        else:
            fj = -self.Kjj @ delta0
        Fl, Ml = loads.resultant_about_i()
        r = np.array([self.L, 0.0, 0.0])
        Fi = -fj[0:3] - Fl
        Mi = -(fj[3:6] + np.cross(r, fj[0:3])) - Ml
        f = np.concatenate([Fi, Mi, fj])
        f = self._condense(self.K_full, f)[1]
        if loads.strains:
            f = f - self.K_local @ self.free_displacements(sum(loads.strains))
        return f

    def free_displacements(self, strain: np.ndarray) -> np.ndarray:
        """Local end displacements (12, end i held) of the unrestrained element under a free strain
        [e, g2, g3]: strain e + g2 y + g3 z at the point (y, z) of the section, so u2'' = -g2, u3'' = -g3.
        Two rows: values at end i and end j, linear in between."""
        L = self.L
        if np.ndim(strain) == 2:
            return self._free_displacements_varying(strain)
        e, g2, g3 = strain
        d = np.zeros(12)
        d[6:12] = (e * L, -g2 * L ** 2 / 2, -g3 * L ** 2 / 2, 0.0, g3 * L, -g2 * L)
        if self.has_offsets:        # the rigid zones do not bend
            (p2, q2), (p3, q3) = self._flex["2"], self._flex["3"]
            d[[7, 11]] = -g2 * ((L - p2) ** 2 - (L - q2) ** 2) / 2, -g2 * (q2 - p2)
            d[[8, 10]] = -g3 * ((L - p3) ** 2 - (L - q3) ** 2) / 2, g3 * (q3 - p3)
        return d

    def _free_displacements_varying(self, strain: np.ndarray) -> np.ndarray:
        """free_displacements for a strain that is linear between the ends: the turn of end j is the integral of the
        curvature over the flexible length, its deflection the integral of curvature x (L - x)."""
        si, sj = np.asarray(strain, float)
        L = self.L
        d = np.zeros(12)
        d[6] = 0.5 * (si[0] + sj[0]) * L
        for k, plane, shift, turn, sign in ((1, "2", 7, 11, -1.0), (2, "3", 8, 10, 1.0)):
            p, q = self._flex[plane] if self.has_offsets else (0.0, L)
            x = np.array([p, 0.5 * (p + q), q])
            g = si[k] + (sj[k] - si[k]) * x / L
            w = np.array([1.0, 4.0, 1.0]) * (q - p) / 6.0         # Simpson: exact up to degree 3
            d[shift], d[turn] = -w @ (g * (L - x)), sign * (w @ g)
        return d

    def end_forces(self, d_global: np.ndarray, fef_local: np.ndarray) -> np.ndarray:
        """Element end forces (local axes) from global nodal displacements."""
        return self.K_local @ (self.Tr @ d_global) + fef_local

    def internal_forces(self, end_forces_local: np.ndarray, loads: LocalLoads,
                        x: float) -> np.ndarray:
        """Internal forces P, V2, V3, T, M2, M3 at position x (measured from end i)."""
        Fi = end_forces_local[0:3]
        Mi = end_forces_local[3:6]
        Fl, Ml = loads.left_of(x)
        F = -(Fi + Fl)
        # moment of Fi (applied at 0) about x: (-x e1) x Fi
        mFi = np.array([0.0, x * Fi[2], -x * Fi[1]])
        M = -(Mi + mFi + Ml)
        return np.concatenate([F, M])
