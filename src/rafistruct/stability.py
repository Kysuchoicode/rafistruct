"""Stability of the solved state: is the (tangent) stiffness positive definite?

An equilibrium is stable only if the tangent stiffness is positive definite (Bathe, K.J., "Finite Element Procedures", 2nd ed.,
2014, section 6.8.2: buckling and collapse at det K = 0). The equations alone do not show it:

- a mechanism that the loads do not move gives a singular matrix, but a solution without any residual;
- above the critical load a P-Delta case converges to an equilibrium that the real structure leaves at once.

``Analysis`` keeps such results, with a warning; the member checks do not use them (``Analysis.unstable``).

Two checks, both independent of the units:

- ``free_movement``: inverse iteration to the softest movement x. Its energy x K x is compared with the sum of the absolute terms
  |x| |K| |x|, from which it is left by cancellation. For a mechanism only round-off is left.
- ``negative_movement``: factors L D L^T without pivoting. By Sylvester's law of inertia D has as many negative terms as K has
  negative eigenvalues; column j of L^-T is a movement with the energy d_j. The tangent of the co-rotational elements is not quite
  symmetric on a coarse mesh; then the eigenvalues themselves decide, because a positive definite symmetric part is enough for
  stability, but not needed for it.
"""
from __future__ import annotations

from typing import Callable, Optional

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

MECHANISM_TOL = 1e-15       # energy left, relative to the terms it is the sum of: mechanisms give 1e-19 to 1e-16
ITERATIONS = 3
SHIFT = 1e-12               # part of the diagonal that is added, so that a movement without stiffness does not count as negative
SYMMETRIC_TOL = 1e-9        # largest difference K - K^T that is round-off
LARGE = 1000                # unknowns from which the order for symmetric matrices is used; smaller models take no time either way
DENSE = 600                 # unknowns up to which all eigenvalues are calculated


def factorise(K):
    """LU factors of a stiffness matrix. From ``LARGE`` unknowns on, the equations are ordered for the symmetric pattern of K + K'
    (SuperLU Users' Guide, "Symmetric Mode"), which leaves fewer entries in the factors than the default order. Rows still change
    places where a pivot on the diagonal is less than a hundredth of the largest entry of its column, so tangents that are not
    positive definite are allowed. Both orders solve the same equations; the results differ by round-off."""
    K = sp.csc_matrix(K)
    if K.shape[0] < LARGE:
        return spla.splu(K)
    return spla.splu(K, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, options={"SymmetricMode": True})


def free_movement(K, solve: Callable[[np.ndarray], np.ndarray]) -> Optional[np.ndarray]:
    """Movement that meets no stiffness (a mechanism), or None. solve: solution with the factors of K. The movement is scaled with
    the root of the diagonal of K, so that displacements and rotations can be compared."""
    n = K.shape[0]
    if n == 0:
        return None
    d = np.sqrt(np.abs(K.diagonal()))
    if not np.all(d > 0.0):
        return np.where(d > 0.0, 0.0, 1.0)
    x = np.random.default_rng(1).uniform(0.5, 1.0, n) * np.where(np.arange(n) % 2, -1.0, 1.0) / d
    for _ in range(ITERATIONS):
        x = solve(d * d * x)
        size = float(np.max(np.abs(x * d))) if np.all(np.isfinite(x)) else 0.0
        if not np.isfinite(size) or size == 0.0:
            return None                         # the solution itself is not finite: the caller reports that
        x = x / size
    return x * d if abs(x @ (K @ x)) <= MECHANISM_TOL * float(np.abs(x) @ (abs(K) @ np.abs(x))) else None


def negative_movement(K) -> Optional[np.ndarray]:
    """Movement whose energy with the tangent stiffness K is negative, scaled as in ``free_movement``, or None."""
    n = K.shape[0]
    if n == 0:
        return None
    K = sp.csc_matrix(K)
    d = np.sqrt(np.abs(K.diagonal()))
    d[d == 0.0] = 1.0
    scale = sp.diags(1.0 / d)
    A = (scale @ K @ scale + SHIFT * sp.identity(n)).tocsc()        # unit diagonal
    lu = spla.splu((0.5 * (A + A.T)).tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True})
    D = lu.U.diagonal()
    if np.array_equal(lu.perm_r, lu.perm_c):
        if np.all(D > 0.0):
            return None
        if abs(A - A.T).max() > SYMMETRIC_TOL and _all_positive(A):
            return None
    e = np.zeros(n)                             # (another order of the rows: a pivot was exactly 0)
    e[int(np.argmin(D))] = 1.0
    y = spla.spsolve_triangular(sp.csr_matrix(lu.L.T), e, lower=False)
    x = y[lu.perm_c]
    return x / np.max(np.abs(x))


def _all_positive(A) -> bool:
    """All eigenvalues of A (unit diagonal) have a positive real part. False when that cannot be shown."""
    if A.shape[0] <= DENSE:
        return bool(np.linalg.eigvals(A.toarray()).real.min() > 0.0)
    try:                                        # the eigenvalues next to 0: one that became negative came through 0
        w = spla.eigs(A, k=20, sigma=0.0, return_eigenvectors=False, v0=np.ones(A.shape[0]))
    except (spla.ArpackError, RuntimeError):
        return False
    return bool(w.real.min() > 0.0)
