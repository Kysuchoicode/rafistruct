"""Elastic critical load factors of a doubly symmetric I-section member whose section varies along it (roadmap step 13.17b).

Line model for the smallest load factor at which the member buckles out of its plane (lateral, torsional and lateral-torsional together)
or in its plane. It contains no rule of a design code; ``ec3_varying.py`` and
``aisc360_22_varying.py`` use the factors.

Out of plane, with v the lateral displacement of the axis, phi the twist and h the distance between the flange centroids, the flanges
move sideways by v + h phi / 2 and v - h phi / 2. Their bending gives, with h linear in every segment,

    U = 1/2 int [ E Iz v''^2 + E Iz (h phi / 2)''^2 + G It phi'^2 ] dx
    V = int [ M phi v'' - 1/2 N (v'^2 + r0^2 phi'^2) ] dx - 1/2 sum Q a phi^2

The term h' phi' in (h phi / 2)'' is what a chain of prismatic pieces misses (A. Andrade, D. Camotim, P. Borges Dinis, "Lateral-torsional
buckling of singly symmetric web-tapered thin-walled I-beams: 1D model vs. shell FEA", Computers and Structures 85 (2007) 1343-1359;
their tables are compared in tests/test_varying_buckling.py). v, v', phi and phi' are continuous, also where the slope of h changes.
Here N is the compression, M > 0 with compression in the t flange, r0^2 = (Iy + Iz) / A, Q a load towards the b flange that acts a above the
centroid. Left out, as usual for a line model: distortion of the web, local buckling, the deflection before buckling and the slope of
the flanges to the axis. For a prismatic member the model gives the classical closed forms.

Units: any consistent set; the design codes use N and mm.
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np
import scipy.linalg

_G, _W = np.polynomial.legendre.leggauss(5)
ELEMENTS = 24           # smallest number of elements over the member


class NotCovered(Exception):
    """The check of a member whose section varies does not cover this case; the text is the reason shown to the user."""


def mesh(L: float, fixed_points: Sequence[float], n: int = ELEMENTS) -> np.ndarray:
    """Nodes from 0 to L: all fixed_points and at least n elements of nearly the same length."""
    pts = [0.0]
    for x in sorted(x for x in fixed_points if 0.0 < x < L):
        if x - pts[-1] > 1e-6 * L:
            pts.append(float(x))
    if L - pts[-1] <= 1e-6 * L and len(pts) > 1:
        pts.pop()
    pts.append(L)
    out = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(1, math.ceil((b - a) / L * n - 1e-9))
        out += [a + (b - a) * i / k for i in range(1, k + 1)]
    return np.array(out)


def _hermite(nodes: np.ndarray):
    """Gauss points x, weights w (both elements x points) and the cubic shape functions N, N', N'' (elements x points x 4)."""
    le = np.diff(nodes)[:, None]
    s = 0.5 * (1.0 + _G)[None, :]
    x = nodes[:-1, None] + le * s
    o = np.ones_like(x)
    n0 = np.stack([(1 - 3 * s ** 2 + 2 * s ** 3) * o, le * (s - 2 * s ** 2 + s ** 3), (3 * s ** 2 - 2 * s ** 3) * o, le * (s ** 3 - s ** 2)], -1)
    n1 = np.stack([(6 * s ** 2 - 6 * s) / le, (1 - 4 * s + 3 * s ** 2) * o, (6 * s - 6 * s ** 2) / le, (3 * s ** 2 - 2 * s) * o], -1)
    n2 = np.stack([(12 * s - 6) / le ** 2, (6 * s - 4) / le, (6 - 12 * s) / le ** 2, (6 * s - 2) / le], -1)
    return x, 0.5 * le * _W[None, :], n0, n1, n2


def smallest_factor(K: np.ndarray, V: np.ndarray, held: Sequence[int]) -> float:
    """Smallest factor > 0 with det(K + factor V) = 0; infinite if there is none."""
    free = np.setdiff1d(np.arange(len(K)), np.array(sorted(set(held)), int))
    K, V = K[np.ix_(free, free)], V[np.ix_(free, free)]
    d = 1.0 / np.sqrt(np.diag(K))
    K, V = K * np.outer(d, d), V * np.outer(d, d)
    n = len(K)
    mu = scipy.linalg.eigh(-V, K, eigvals_only=True, subset_by_index=[n - 1, n - 1])[0]
    return 1.0 / mu if mu > 1e-12 else math.inf


def _node(nodes: np.ndarray, x: float) -> int:
    k = int(np.argmin(np.abs(nodes - x)))
    if abs(nodes[k] - x) > 1e-5 * nodes[-1]:
        raise ValueError(f"no node of the buckling model at {x:g}")
    return k


class OutOfPlane:
    """Member with the properties ``prop(x) -> {"h", "Iz", "It", "r02"}``. h must be linear inside every element and must not jump; the other
    properties may jump at a node (they are read inside the elements only). Unknowns at a node: v, v', phi, phi'.

    braces: (x, kind) with kind "lateral" (no lateral displacement of the axis), "twist" (no twist), "fork" (both) or "clamp" (fork, and
    no v', phi'). no_twist: twist prevented all along."""

    def __init__(self, nodes: np.ndarray, prop: Callable[[float], Dict[str, float]], E: float, G: float,
                 braces: Sequence[Tuple[float, str]], no_twist: bool = False):
        self.nodes = np.asarray(nodes, float)
        n = len(self.nodes)
        self.size = 4 * n
        self.x, self.w, n0, n1, n2 = _hermite(self.nodes)
        p = [[prop(float(x)) for x in row] for row in self.x]
        h, Iz, It, self.r02 = (np.array([[q[k] for q in row] for row in p]) for k in ("h", "Iz", "It", "r02"))
        dh = (h[:, -1] - h[:, 0]) / (self.x[:, -1] - self.x[:, 0])
        ends = h[:, :1] + dh[:, None] * (np.stack([self.nodes[:-1], self.nodes[1:]], 1) - self.x[:, :1])
        if n > 2 and np.abs(ends[1:, 0] - ends[:-1, 1]).max() > 1e-6 * h.max():
            raise ValueError("the depth of the section jumps")
        # shape functions of v and of s = h phi / 2 for the unknowns v, v', phi, phi' of the two nodes; s' = (h phi' + h' phi) / 2
        v0, v1, v2, s0, s1, s2 = (np.zeros((*self.x.shape, 8)) for _ in range(6))
        for v, q, f in ((v0, s0, n0), (v1, s1, n1), (v2, s2, n2)):
            for k in (0, 1):
                v[..., 4 * k:4 * k + 2] = f[..., 2 * k:2 * k + 2]
                q[..., 4 * k + 2] = 0.5 * (ends[:, k, None] * f[..., 2 * k] + dh[:, None] * f[..., 2 * k + 1])
                q[..., 4 * k + 3] = 0.5 * ends[:, k, None] * f[..., 2 * k + 1]
        hh, slope = h[..., None], (dh[:, None] / h)[..., None]
        self.phi = 2.0 * s0 / hh
        self.dphi = 2.0 * s1 / hh - slope * self.phi
        self.dv, self.ddv = v1, v2
        self.K = self._sum(E * Iz, v2, v2) + self._sum(E * Iz, s2, s2) + self._sum(G * It, self.dphi, self.dphi)
        self.held: List[int] = []
        for x, kind in braces:
            k = 4 * _node(self.nodes, x)
            self.held += [k + d for d in {"lateral": (0,), "twist": (2,), "fork": (0, 2), "clamp": (0, 1, 2, 3)}[kind]]
        if no_twist:
            self.held += [4 * k + d for k in range(n) for d in (2, 3)]

    def _sum(self, c, a, b) -> np.ndarray:
        """int c a b dx, assembled."""
        ke = np.einsum("ep,epi,epj->eij", self.w * c, a, b)
        out = np.zeros((self.size, self.size))
        for e, k in enumerate(ke):
            out[4 * e:4 * e + 8, 4 * e:4 * e + 8] += k
        return out

    def load_matrix(self, N: Callable, M: Callable, loads: Sequence[Tuple[float, float]] = ()) -> np.ndarray:
        """Matrix of V for N(x) (compression > 0) and M(x), which take arrays, and loads (x, Q a)."""
        Mx, Nx = np.asarray(M(self.x), float), np.asarray(N(self.x), float)
        a = self._sum(Mx, self.phi, self.ddv)
        V = a + a.T - self._sum(Nx, self.dv, self.dv) - self._sum(Nx * self.r02, self.dphi, self.dphi)
        for x, qa in loads:
            k = 4 * _node(self.nodes, x) + 2
            V[k, k] -= qa
        return V

    def factor(self, N: Callable, M: Callable, loads: Sequence[Tuple[float, float]] = ()) -> float:
        """Smallest load factor."""
        return smallest_factor(self.K, self.load_matrix(N, M, loads), self.held)


def in_plane_factor(nodes: np.ndarray, EI: Callable[[float], float], N: Callable, supports: Sequence[float]) -> float:
    """Smallest load factor for buckling in the plane, with no displacement at the supports and free rotation; EI(x) at one x, N(x)
    (compression > 0) takes arrays."""
    nodes = np.asarray(nodes, float)
    x, w, _, n1, n2 = _hermite(nodes)
    size = 2 * len(nodes)
    K, V = np.zeros((size, size)), np.zeros((size, size))
    ei = np.array([[EI(float(v)) for v in row] for row in x])
    ke, ve = np.einsum("ep,epi,epj->eij", w * ei, n2, n2), -np.einsum("ep,epi,epj->eij", w * np.asarray(N(x), float), n1, n1)
    for e in range(len(nodes) - 1):
        s = slice(2 * e, 2 * e + 4)
        K[s, s] += ke[e]
        V[s, s] += ve[e]
    return smallest_factor(K, V, [2 * _node(nodes, s) for s in supports])
