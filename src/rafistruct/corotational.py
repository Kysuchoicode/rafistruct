"""Large displacements of frame elements (ROADMAP step 9.3b): co-rotational formulation.

Each element keeps its small-strain local behaviour (the elastic stiffness of `FrameElement`
with its end releases, plus the P-Delta geometric stiffness of its axial force, on the original
length L0) in a frame that follows the element: axis 1 along the current chord, axes 2 and 3
from the mean rotation of the two end nodes. The large rigid-body motion is taken out by this
frame, as in
- M.A. Crisfield, "A consistent co-rotational formulation for non-linear, three-dimensional,
  beam-elements", Computer Methods in Applied Mechanics and Engineering 81 (1990) 131-150
  (element frame from the mean nodal rotation, local rotations from the nodal triads);
- J.-M. Battini, C. Pacoste, "Co-rotational beam elements with warping effects in instability
  problems", CMAME 191 (2002) 1755-1789, section 3 (rotation vector, exponential and
  logarithm of rotations).

Conventions (checked with circular arcs and the elastica in tests/test_large_displacement.py):
- the axial force is N = EA (Ln - L0) / L0 and the local forces are (K + K_G(N)) d with the
  original length L0 (so the shear is (Mi + Mj) / L0);
- local forces act along the current chord axes;
- axes 2 and 3 follow the mean rotation of the end nodes, turned to the chord by the smallest rotation;
- member loads keep their global direction and their magnitude per original length, and are
  resolved on the current chord axes.
The formulation is total: also in three dimensions with large twist the results do not depend on the number of load steps.

Nodal rotations are kept as rotation vectors (exponential map); the Newton increments of the
rotations are spins (global axes), conjugate to the applied global moments, which keep their
direction.

Round-off: Ln - L0 is not computed as a difference of two nearly equal lengths. That loses about
1e-16 L0, which the axial stiffness EA / L0 turns into a false force larger than the convergence
tolerance when the loads are small. The identity Ln^2 - L0^2 = du . (2 x0 + du), with x0 the initial
chord and du the relative displacement of the ends, gives the same elongation without that loss.
What remains is estimated by `CorotationalFrame.roundoff`.
"""
from __future__ import annotations

import math
from typing import Optional, Tuple

import numpy as np

from .element import FrameElement, LocalLoads


def skew(v: np.ndarray) -> np.ndarray:
    return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])


def rot_exp(v: np.ndarray) -> np.ndarray:
    """Rotation matrix of the rotation vector v (Rodrigues formula)."""
    t = float(np.linalg.norm(v))
    if t < 1e-12:
        K = skew(v)
        return np.eye(3) + K + 0.5 * K @ K
    K = skew(v / t)
    return np.eye(3) + math.sin(t) * K + (1.0 - math.cos(t)) * K @ K


def rot_log(R: np.ndarray) -> np.ndarray:
    """Rotation vector (angle <= pi) of the rotation matrix R.

    The angle comes from both its sine and its cosine: the cosine alone loses half of the digits near 0
    and pi, which stopped the iterations when a node had turned by almost exactly pi."""
    c = 0.5 * (np.trace(R) - 1.0)
    w = 0.5 * np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])     # sin(t) * axis
    s = float(np.linalg.norm(w))
    t = math.atan2(s, c)
    if t < 1e-6:
        return w * (1.0 + t * t / 6.0)
    if math.pi - t < 1e-3:
        # sin(t) is small: axis from the symmetric part, cos(t) I + (1 - cos(t)) a a^T
        B = (0.5 * (R + R.T) - math.cos(t) * np.eye(3)) / (1.0 - math.cos(t))
        k = int(np.argmax(np.diag(B)))
        a = B[:, k] / np.linalg.norm(B[:, k])
        if a @ w < 0.0:
            a = -a
        return t * a
    return t / s * w


def compose(spin: np.ndarray, psi: np.ndarray) -> np.ndarray:
    """Rotation vector of exp(spin) exp(psi), chosen continuous with psi (no 2 pi jumps)."""
    new = rot_log(rot_exp(spin) @ rot_exp(psi))
    t = float(np.linalg.norm(new))
    if t > 1e-9:
        a = new / t
    else:                                   # a whole number of turns: axis of the old vector
        tp = float(np.linalg.norm(psi))
        if tp < 1e-9:
            return new
        a = psi / tp
    cands = [new + 2.0 * math.pi * k * a for k in (-2, -1, 0, 1, 2)]
    return min(cands, key=lambda c: float(np.linalg.norm(c - psi)))


class CorotationalFrame:
    """One frame element in large displacements."""

    def __init__(self, el: FrameElement, xi: np.ndarray, xj: np.ndarray):
        self.el = el
        self.L0 = el.L
        self.E0 = el.R.T                 # columns: initial local axes 1, 2, 3 (global)
        self.X = np.concatenate([np.asarray(xi, float), np.asarray(xj, float)])

    def frame(self, d12: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
        """Current element axes (columns, global) and the local deformations (12, local DOF
        order u1 u2 u3 r1 r2 r3 at i and j) from the global nodal state d12 = (translation i,
        rotation vector i, translation j, rotation vector j)."""
        x0 = self.X[3:] - self.X[:3]
        du = d12[6:9] - d12[0:3]
        xc = x0 + du
        Ln = float(np.linalg.norm(xc))
        if Ln <= 1e-9 * self.L0:
            raise ValueError("element length became zero")
        e1 = xc / Ln
        Ti = rot_exp(d12[3:6]) @ self.E0          # nodal triads
        Tj = rot_exp(d12[9:12]) @ self.E0
        # mean rotation of the two triads (Crisfield 1990), then the smallest rotation that brings its axis 1 to the chord:
        # I + [v] + [v]^2 / (1 + c), with v = t1 x e1 (length: sine of the angle) and c = t1 . e1 (Rodrigues)
        Tm = rot_exp(0.5 * rot_log(Tj @ Ti.T)) @ Ti
        c = float(Tm[:, 0] @ e1)
        if c <= -1.0 + 1e-9:
            raise ValueError("element turned upside down relative to its nodes")
        V = skew(np.cross(Tm[:, 0], e1))
        Ec = (np.eye(3) + V + V @ V / (1.0 + c)) @ Tm
        d = np.zeros(12)
        d[3:6] = rot_log(Ec.T @ Ti)
        d[6] = float(du @ (2.0 * x0 + du)) / (Ln + self.L0)     # = Ln - L0, see Round-off above
        d[9:12] = rot_log(Ec.T @ Tj)
        return Ec, d, Ln

    def current_loads(self, Ec: np.ndarray, glob: Optional[LocalLoads],
                      loc: Optional[LocalLoads]) -> LocalLoads:
        """Member loads on the current axes: loads with a global direction (given in initial
        local axes) keep that direction, loads in local directions follow the member."""
        out = LocalLoads()
        Q = Ec.T @ self.E0                         # initial local -> current local
        if glob is not None:
            out.points += [(x, Q @ F, Q @ M) for x, F, M in glob.points]
            out.dists += [(a, b, Q @ w) for a, b, w in glob.dists]
            out.ramps += [(a, b, Q @ w) for a, b, w in glob.ramps]
        if loc is not None:
            out.points += list(loc.points)
            out.dists += list(loc.dists)
            out.ramps += list(loc.ramps)
        return out

    def forces(self, d12: np.ndarray, glob: Optional[LocalLoads] = None,
               loc: Optional[LocalLoads] = None, scale: float = 1.0):
        """Global nodal forces (12), local end forces (12), local deformations, axial force N,
        current axes and the current member loads (already multiplied by scale)."""
        Ec, d, Ln = self.frame(d12)
        el = self.el
        loads = self.current_loads(Ec, glob, loc)
        if scale != 1.0:
            loads = LocalLoads([(x, scale * F, scale * M) for x, F, M in loads.points],
                               [(a, b, scale * w) for a, b, w in loads.dists],
                               [(a, b, scale * w) for a, b, w in loads.ramps])
        fef = el.fixed_end_forces(loads) if not loads.empty() else np.zeros(12)
        # mean axial force (tension positive), as for P-Delta (step 9.3a)
        fa = el.K_local[[0, 6]] @ d + fef[[0, 6]]
        N = 0.5 * (fa[1] - fa[0])
        f = (el.K_local + el.K_geometric_local(N)) @ d + fef
        T = np.zeros((12, 12))
        for k in range(4):
            T[3 * k:3 * k + 3, 3 * k:3 * k + 3] = Ec
        return T @ f, f, d, N, Ec, loads

    def roundoff(self, d12: np.ndarray) -> np.ndarray:
        """Estimated round-off of the end forces (12, local DOF order, magnitudes): the element
        stiffness times the round-off of the local deformations. Local rotations come from
        products of rotation matrices (entries up to 1), the elongation from the displacements."""
        size = np.ones(12)
        size[[0, 1, 2, 6, 7, 8]] = np.abs(d12[[0, 1, 2, 6, 7, 8]]).max()
        return np.finfo(float).eps * (np.abs(self.el.K_local) @ size)

    def tangent(self, d12: np.ndarray, glob=None, loc=None, scale=1.0) -> np.ndarray:
        """Tangent stiffness (12 x 12, global) with respect to nodal translations and spins,
        by central differences of the internal forces."""
        K = np.zeros((12, 12))
        h_t = 1e-7 * max(self.L0, 1.0)
        h_r = 1e-7
        for c in range(12):
            node, k = divmod(c, 6)
            h = h_t if k < 3 else h_r
            fp = self.forces(self._perturb(d12, node, k, h), glob, loc, scale)[0]
            fm = self.forces(self._perturb(d12, node, k, -h), glob, loc, scale)[0]
            K[:, c] = (fp - fm) / (2.0 * h)
        return K

    @staticmethod
    def _perturb(d12, node, k, h):
        d = d12.copy()
        o = 6 * node
        if k < 3:
            d[o + k] += h
        else:
            s = np.zeros(3)
            s[k - 3] = h
            d[o + 3:o + 6] = compose(s, d12[o + 3:o + 6])
        return d

    def released_displacements(self, d: np.ndarray, N: float) -> np.ndarray:
        """Local deformations with the released degrees of freedom recovered from the element.

        Unlike in a P-Delta case, the released rotations of a large-displacement case come
        from the elastic stiffness alone, K d = 0 on the released rows (no K_G(N) and no
        member loads). N is kept for the signature of the P-Delta
        data and is not used."""
        el = self.el
        r = np.where(el.release)[0]
        if not r.size:
            return d
        c = np.where(~el.release)[0]
        Kt = el.K_full
        out = d.copy()
        out[r] = np.linalg.solve(Kt[np.ix_(r, r)], -Kt[np.ix_(r, c)] @ d[c])
        return out
