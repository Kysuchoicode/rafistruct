"""Nonlinear static solution: load stepping with full Newton-Raphson iterations.

Method: Bathe, K.J., "Finite Element Procedures", 2nd ed., 2014, section 8.4.1 (full
Newton-Raphson iteration, eqs. 8.86-8.88), with automatic halving of a load step that does not
converge. The structure is described by a function returning the internal resistance F(U) and
the tangent stiffness K_t(U); restrained degrees of freedom have prescribed displacements.

Convergence (Bathe 8.4.4, force criterion): ||R_free|| <= tol * max(||P||, ||F||) with P and F
over all DOFs (F then includes the support reactions, so imposed-displacement cases work),
R = P - F(U), or energy criterion (Bathe 8.4.4, eq. 8.89): |dU_i . R_(i-1)| <= tol * |dU_1 . R_0|
within the step (needed for very stiff members, where the force residual stalls at round-off).
With the piecewise-linear laws used so far (gap, hook, multilinear elastic), an unchanged state
means the last linear solve was exact, so both criteria only guard against round-off; for the
smooth P-Delta nonlinearity (step 9.3a) the energy tolerance is tol**2.
Either is checked only after the tangent state has stopped changing between iterations.

Round-off: with loads that are tiny relative to the stiffness, the round-off of F(U) can be larger
than tol * max(||P||, ||F||), and no iteration can meet the force criterion. When the caller gives an
estimate of that round-off, the iterations also end once the residual has stopped decreasing, is within
the estimate and is at most ROUNDOFF_LIMIT * max(||P||, ||F||). Above that limit the case still fails.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

import numpy as np

from .stability import factorise

MAX_HALVINGS = 12
ROUNDOFF_LIMIT = 1e-6     # largest relative residual accepted as round-off


class NonlinearError(RuntimeError):
    """The Newton-Raphson iterations failed (no convergence or singular tangent)."""

    def __init__(self, message: str, lam: float, worst_dof: Optional[int]):
        super().__init__(message)
        self.lam = lam
        self.worst_dof = worst_dof


Assemble = Callable[[np.ndarray], Tuple[np.ndarray, "object", object]]
Update = Callable[[np.ndarray, np.ndarray], np.ndarray]


def solve_static(assemble: Assemble, free: np.ndarray, restrained: np.ndarray,
                 P0: np.ndarray, dP: np.ndarray, U0: np.ndarray, dUr: np.ndarray,
                 n_steps: int, max_iter: int, tol: float,
                 energy_tol: Optional[float] = None,
                 update: Optional[Update] = None,
                 pass_lam: bool = False,
                 roundoff: Optional[Callable[[np.ndarray], float]] = None,
                 T=None, unknown: Optional[np.ndarray] = None) -> Tuple[np.ndarray, List[Tuple[float, np.ndarray]]]:
    """Solve F(U) = P0 + lam dP for lam = 0 -> 1.

    assemble(U) -> (F, Kt, key): internal force vector (n), tangent stiffness (sparse n x n),
    and a hashable description of the nonlinear state (for example which gaps are closed).
    U0: starting displacements (state at lam = 0). dUr: increment of the prescribed
    displacements of the restrained DOFs from lam = 0 to 1.
    energy_tol: tolerance of the energy criterion (default tol); smooth nonlinearities pass
    tol**2, since the energy dU . R is of the order of the squared error.
    update(U, dU) -> new U: how an increment of the free DOFs (zero elsewhere) changes the
    state (default U + dU; large displacements compose rotations, step 9.3b).
    pass_lam: call assemble(U, lam) (member loads that turn with the member, step 9.3b).
    roundoff(U) -> estimated norm of the round-off of F(U) (default: not considered).
    T, unknown: with rigid floors the unknowns are q with dU = T dq, and unknown[j] is the DOF that stands
    for q_j in messages (rafistruct/constraints.py). Not for use with update.
    Returns the final displacements and the history [(lam, U)] at the end of each step.
    """
    etol = tol if energy_tol is None else energy_tol
    U = U0.copy()
    Ur0 = U0[restrained].copy()
    history: List[Tuple[float, np.ndarray]] = []
    lam, dlam = 0.0, 1.0 / n_steps
    halvings = 0
    while lam < 1.0 - 1e-12:
        step = min(dlam, 1.0 - lam)
        target = lam + step
        try:
            U = _newton(assemble, free, restrained, P0 + target * dP, U, Ur0 + target * dUr[restrained],
                        max_iter, tol, target, etol, update, pass_lam, roundoff, T, unknown)
        except NonlinearError:
            if halvings >= MAX_HALVINGS:
                raise
            halvings += 1
            dlam = step / 2.0
            continue
        lam = target
        history.append((lam, U.copy()))
    return U, history


def _newton(assemble: Assemble, free, restrained, P, U_start, Ur, max_iter, tol, lam, etol,
            update=None, pass_lam=False, roundoff=None, T=None, unknown=None):
    U = U_start.copy()
    U[restrained] = Ur
    prev_key = None
    worst = None
    energy, energy_first = np.inf, None
    smallest = np.inf           # smallest residual of the earlier iterations
    for _ in range(max_iter + 1):
        F, Kt, key = assemble(U, lam) if pass_lam else assemble(U)
        R = (P - F)[free] if T is None else T.T @ (P - F)
        # F over all DOFs (support reactions included): a case loaded only by imposed
        # displacements has P = 0 and F_free -> 0 at equilibrium
        scale = max(np.linalg.norm(P), np.linalg.norm(F), 1e-30)
        if R.size:
            worst = int((free if T is None else unknown)[int(np.argmax(np.abs(R)))])
        if not R.size:
            return U
        size = float(np.linalg.norm(R))
        force_ok = size <= tol * scale
        energy_ok = energy_first is not None and energy <= etol * energy_first
        if key == prev_key and (force_ok or energy_ok):
            return U
        if (roundoff is not None and key == prev_key and energy_first is not None
                and size >= 0.5 * smallest and size <= roundoff(U)):
            if size <= ROUNDOFF_LIMIT * scale:
                return U
            raise NonlinearError("the loads are too small relative to the stiffness, the unbalanced force "
                                 "is round-off only", lam, worst)
        smallest = min(smallest, size)
        prev_key = key
        Kff = Kt[free][:, free].tocsc() if T is None else (T.T @ Kt @ T).tocsc()
        try:
            dU = factorise(Kff).solve(R)
        except RuntimeError as exc:
            raise NonlinearError("singular tangent stiffness (the structure is unstable in "
                                 "this state, for example open gaps leave a mechanism)",
                                 lam, worst) from exc
        if not np.all(np.isfinite(dU)):
            raise NonlinearError("non-finite displacement increment", lam, worst)
        if T is not None:
            U = U + T @ dU
        elif update is None:
            U[free] += dU
        else:
            full = np.zeros_like(U)
            full[free] = dU
            U = update(U, full)
        energy = abs(float(dU @ R))
        if energy_first is None:
            energy_first = energy
    raise NonlinearError(f"no convergence in {max_iter} iterations", lam, worst)
