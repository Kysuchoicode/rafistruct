# Mutation testing (ROADMAP 2.5.4)

Mutation testing changes the code one small step at a time (a `+` into `-`, `<` into `<=`, a constant
into another, a call argument dropped) and runs the tests on each changed copy ("mutant"). A mutant
that makes a test fail is killed. A mutant that survives shows code whose behaviour no test pins
down: either a missing test or a change that cannot alter any result (an equivalent mutant).

## How to run

```
pip install -e ".[test]"        # includes mutmut 3.10.0
mutmut run                       # Linux, macOS or WSL; mutmut 3 does not run on plain Windows
mutmut results                   # list of surviving mutants
mutmut show <mutant name>        # the change of one mutant
```

The configuration is in `pyproject.toml` (`[tool.mutmut]`): the mutated files are
`src/rafistruct/element.py`, `analysis.py`, `shell.py` and every module of `src/rafistruct/design/`.
The runs use the fast tests: the comparisons with OpenSees
(`tests/test_vs_opensees.py::test_matches_opensees`) are left out. The results below are of 2026-12-20; the shell mutants that survived
the fast tests were run a second time then with a comparison of whole shell models that is no longer in the repository; the OpenSees comparison
has the same models. A full run takes about 15 minutes on 4 cores. The `mutants/` work folder is
not committed.

From step 3 on, every new `design/` module goes through mutmut before its sub-step is marked done.

## Results (2026-12-20, mutmut 3.10.0, Python 3.13)

| File | Mutants | Not detected, first run | Survivors now | Killed now |
|---|---|---|---|---|
| `element.py` | 602 | 76 | 39 | 93.5% |
| `analysis.py` | 904 | 184 (26 not reached by any test) | 74 | 91.8% |
| `shell.py` | 1311 | 193 | 122 | 90.7% |
| `design/framework.py` | 262 | 55 | 13 | 95.0% |
| `design/results.py` | 79 | 32 | 2 | 97.5% |
| `design/units.py` | 176 | 86 (1 not reached) | 3 | 98.3% |
| **Total** | **3334** | **626 (81.2% killed)** | **253** | **92.4%** |

"Killed now" counts a timeout as detected (one mutant in `Analysis._combine` turns the circular
reference check into an endless loop). 11 shell mutants are killed only by the whole shell
comparisons (Thin shear forces from moment equilibrium, MITC4 tying points and shear at the centre).

### Tests added for the gaps

The first run showed real gaps; each is now covered by a test against an independent reference
(analytical solution, published benchmark or program documentation, cited in each file):

- `tests/test_core_mutation_gaps.py` (28 tests): zero-length elements; the vertical-member
  rule (sine below 1e-3); rigidities below 1 in the user's units; several point loads and point moments
  on one element (tip displacements from beam formulas, internal forces by statics at three
  stations); a partial load ending before one length unit (closed-form fixed-end moments); load
  position checks; self-weight factor; two nodal loads and two settlements on one node; J, As2, As3
  modifiers; base reaction moment about the origin; fully restrained models; `frame_forces` tables;
  envelope factors other than 1 on every result type (displacement, reaction, spring force, support
  reaction, frame forces) and nested envelopes; combination order, missing and circular references;
  the instability message; the support reaction envelope of a coupled spring on a restrained node.
- `tests/test_design_framework_gaps.py` (16 tests): every section and material property converted
  with its own length power (NIST SP 811); rebar lengths; result dictionaries and JSON;
  envelope component factors in labels and forces; relative loads, loads on other frames and
  rounding in the station list; zero-shear points in the last interval and for V3; no extra station
  across a point load in millimetre models; frames, combinations and station count passed through
  `check_members`.
- `tests/test_shell_mutation_gaps.py` (23 tests): local axes of inclined, warped and nearly
  horizontal elements (CSI Analysis Reference Manual); pressure resultant and first moments on
  irregular quadrilaterals; thickness and type validation; the warping measure; forces at the centre
  and at the nodes in pure in-plane bending along both local axes (Timoshenko & Goodier); envelope
  factors on shell forces; shell self-weight factor; the MacNeal-Harder membrane and bending patch
  tests (Finite Elements in Analysis and Design 1, 1985) for Thin and Thick; concave elements.

### What the survivors are

- 64 change only the text of an error message (R1, R6 below).
- 164 are equivalent: no input can change a result (dtype arguments, slices past the end of a
  vector, unused attributes, scale of condensed modes, comparisons at a single boundary value...).
- 1 is a sign convention exactly at a point load (R31).
- 10 change the tolerances of the two instability guards, which have no independent reference
  (R12, R15).
- 10 are open: they change the accuracy of distorted QM6 membranes (R44, 4 mutants) or the value of
  the weak drilling spring of Shell-Thick (R41, 6 mutants). Neither has an analytical reference; a
  reference run of a distorted-mesh membrane cantilever and of a frame joined to a shell carrying a
  moment about the shell normal would pin them.
- 4 show input checks to add later (R23, 2 mutants: a negative shear area is treated as 0 instead of being
  refused; R37, 2 mutants: a degenerate shell gives NaN local axes before the zero-area check can report it).

## Reasons

| Code | Mutants | Reason |
|---|---|---|
| R1 | 62 | Error message text only (letter case, 'XX' markers or no message); the error type and, where it matters, the named element or node are tested. |
| R2 | 50 | Equivalent: dtype argument dropped; the inputs are already floats (or bools), or the next operation promotes them to float, so the results are the same. |
| R3 | 8 | Equivalent: [3:7] on a 6-vector is the same slice as [3:6]. |
| R4 | 1 | Equivalent: 'not None' is True like 'not False', so the circular reference is still detected. |
| R5 | 2 | Equivalent: changes the result only for a load ending exactly at L + 1e-9; loads at L and beyond L + 1e-9 are tested. |
| R6 | 2 | Error message text only (the 'what' argument names the spring in the message); the error itself is tested. |
| R7 | 2 | Equivalent: only the Z components of the nodal forces are read, and they depend only on the Z component of the load. |
| R8 | 1 | Equivalent: [2::6] of a 24-vector has 4 entries, so [:5] is the same slice. |
| R9 | 3 | Equivalent: relative=None is falsy like False. |
| R10 | 6 | Equivalent in use: differs only when results are asked before run() (no 'envelopes' attribute yet); both versions raise an error then. |
| R11 | 3 | Equivalent: without indexing='ij' the row and column index arrays are swapped, which assembles the transpose of a symmetric matrix (frame, shell and validated-symmetric spring matrices). |
| R12 | 5 | Numerical guard, no independent reference: the instability check flags a free degree of freedom whose diagonal stiffness is below 1e-12 of the largest; the mutant changes that threshold. Unstable models in the tests are caught either way. |
| R13 | 1 | Equivalent: with no free degree of freedom, splu of the empty matrix succeeds and is never used (the fully restrained model is tested). |
| R14 | 1 | Equivalent: _shell_loads returns zeros for a model without shells. |
| R15 | 5 | Numerical guard, not reached: the residual check is a second safety net after the zero-diagonal check and the LU factorisation. No test model reaches it (a pinned four-hinge frame mechanism is already caught by the diagonal check), so its tolerance is not pinned. |
| R16 | 3 | Equivalent: every result holds end forces for every frame, so the default of get() is never used. |
| R17 | 1 | Equivalent: changes the result only for an interval exactly 1e-6 L long. |
| R18 | 1 | Equivalent: the sign of v[k] / v[k+1] equals the sign of their product (an exact zero gives no root in both). |
| R19 | 4 | Equivalent: changes only a station exactly at x = 0 or x = L, which the equally spaced stations always contain. |
| R20 | 1 | Equivalent: changes the result only for two stations exactly 0.5 eps apart. |
| R21 | 1 | Equivalent: ratio defaults to None. |
| R22 | 1 | Equivalent: json treats ensure_ascii=None like False (falsy); non-ASCII text is tested. |
| R23 | 2 | Differs only for a negative shear area, which the original treats like 0 (no shear deformation). Follow-up: Section should reject a negative As2/As3 instead (CLAUDE.md: input errors raise). |
| R24 | 2 | Equivalent: for As = 0 both give 0 (rigid in shear); negative As gives 0 in both. |
| R25 | 1 | Equivalent: the attribute _T is never read. |
| R26 | 1 | Equivalent: only the condensed matrix [0] is used, and the load vector length does not change it. |
| R27 | 1 | Equivalent: x0 + x1 <= 1e-14 only for a segment starting at 0 of length below 1e-14; break points are a set, so no such segment occurs. |
| R28 | 2 | Equivalent in practice: differs only for two break points closer than 1e-14 length units, whose segment contributes nothing. |
| R29 | 1 | Equivalent: the Gauss points are symmetric, so m - h g visits the same points in reverse order. |
| R30 | 1 | Equivalent: the extra iteration writes U[3, 3] = 1, which the next loop sets to 1 anyway. |
| R31 | 1 | Convention, not a gap: exactly at a point load the shear jumps and either side is a valid value; the design framework reads both sides (stations at a -/+ 1e-9 L), which are tested. |
| R32 | 2 | Equivalent: the changed case is a load segment of zero length, which adds nothing either way. |
| R33 | 1 | Equivalent: right_of is evaluated only at Gauss points, which never coincide with a point load position. |
| R34 | 1 | Equivalent: changes the result only when the sine of the member angle to Z is exactly 1e-3, a single value no real member hits; both sides of the rule are tested. |
| R35 | 4 | Equivalent: skew() is only called with r = (L, 0, 0); the mutated terms use r[1] or r[2], which are 0. |
| R36 | 6 | Equivalent: placeholder attributes (names, load combinations) of the stand-in PyNite model; Quad3D reads none of them for the stiffness and forces used here. |
| R37 | 2 | Unreachable: a quadrilateral of zero area has parallel diagonals, so the local axes are already NaN (numpy warning) before this check. Follow-up: give a clear ValueError for degenerate shells. |
| R38 | 1 | Equivalent: shifting the local node coordinates does not change the Jacobian (the derivatives of the shape functions sum to 0). |
| R39 | 2 | Equivalent in practice: points further out see the same negative Jacobian; a random search of 200,000 quadrilaterals found none that the original rejects and the mutant accepts. The concave case is tested. |
| R40 | 1 | Equivalent: changes the result only when det J is exactly 0 at a Gauss point. |
| R41 | 6 | Open (no reference): changes only the weak drilling spring (1/1000 of the smallest bending rotation term, Bathe Example 4.19). The rotation about the normal is not a degree of freedom of plate theory, so no analytical result defines it, and every reference model is insensitive to it by design. A reference run of a frame connected to a shell carrying a moment about the shell normal would pin it. |
| R42 | 1 | Equivalent: the attribute K_local of the Thick element is never read (K_global is used). |
| R43 | 4 | Equivalent: the area density det J of a flat bilinear quadrilateral is linear in xi and eta, so any symmetric pair of points integrates it exactly. |
| R44 | 4 | Open (accuracy only): the incompatible modes use a constant Jacobian; Taylor, Beresford & Wilson (1976) take it at the centre. Any constant Jacobian passes the patch test (tested), so only the accuracy of distorted elements in a varying stress field changes. No published distorted-mesh result is tabulated tightly enough to pin it; a reference run of a distorted-mesh cantilever (MacNeal-Harder) would. |
| R45 | 12 | Equivalent: the incompatible modes are only evaluated at the 2 x 2 Gauss points, where the change is a constant factor or sign of one mode; the condensed stiffness and stresses do not depend on the scale of a condensed mode. |
| R46 | 2 | Equivalent: column 2k - 1 swaps which internal mode is stored in columns 1 and 3, a renumbering of the condensed modes. |
| R47 | 4 | Equivalent: the inner default is unreachable; ShellElement.forces always passes xi and eta (its own default, the centre, is tested). |
| R48 | 7 | Equivalent: PyNite Quad3D never reads the material G; it computes G = E / (2 (1 + nu)) itself (Quad3D.Cm). |
| R49 | 1 | Equivalent: T() is 24 x 24, so rows [:4] instead of [:3] add one row that is never read (only rows 0-2 are used). |
| R50 | 2 | Equivalent: the three sign factors _SIGN_M are all -1. |
| R51 | 1 | Equivalent: a 3 x 2 transformation gives a 3 x 3 tensor whose 2 x 2 block, the only part read, is unchanged. |
| R52 | 4 | Equivalent: PyNite builds its local z axis from the same node order as axis 3, so R_p[2] . R_s[2] = +1 always and the -1 branch is never taken (reversed node order flips both). |
| R53 | 2 | Equivalent: the longer slice still starts at 6k and only its first six entries are read. |
| R54 | 2 | Equivalent: shifting the node coordinates does not change the Jacobian (the derivatives of the shape functions sum to 0). |
| R55 | 2 | Equivalent: scaling dN scales the Jacobian by the same factor, which cancels in J^-1 dN. |
| R56 | 1 | Equivalent: _membrane_bending does not use its U24 argument (displacements are set on the nodes before). |
| R57 | 1 | Equivalent: changes the result only when the sine of the angle between local 3 and Z is exactly 1e-3; both sides of the rule are tested. |
| R58 | 1 | Equivalent: (0, 2, 0) points the same way as (0, 1, 0), and e2 is normalised afterwards. |

## Surviving mutants

Mutant numbers are mutmut's (`rafistruct.<module>.x<function>__mutmut_<n>`); long lines are cut at 80 characters.

### `analysis.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `Analysis._combine` | 4 | `progressed = False` | `progressed = None` | R4 |
| `Analysis._combine` | 27 | `raise AnalysisError(f"Linear combination '{name}' cannot contain an envelope com` | `raise AnalysisError(None)` | R1 |
| `Analysis._combine` | 44 | `raise AnalysisError("Circular reference between combinations: " + ", ".join(pend` | `raise AnalysisError("XXCircular reference between combinations: XX" + ", ".join(` | R1 |
| `Analysis._combine` | 48 | `raise AnalysisError("Circular reference between combinations: " + ", ".join(pend` | `raise AnalysisError("Circular reference between combinations: " + "XX, XX".join(` | R1 |
| `Analysis._element_loads` | 35 | `if not (0.0 <= a < b <= el.L + 1e-9):` | `if not (0.0 <= a < b < el.L + 1e-9):` | R5 |
| `Analysis._element_loads` | 58 | `if not (0.0 <= x <= el.L + 1e-9):` | `if not (0.0 <= x < el.L + 1e-9):` | R5 |
| `Analysis._get` | 2 | `raise KeyError(f"No linear result for '{name}'")` | `raise KeyError(None)` | R1 |
| `Analysis._node_springs` | 10 | `K6 = np.diag(np.asarray(n.spring, float))` | `K6 = np.diag(np.asarray(n.spring, None))` | R2 |
| `Analysis._node_springs` | 12 | `K6 = np.diag(np.asarray(n.spring, float))` | `K6 = np.diag(np.asarray(n.spring, ))` | R2 |
| `Analysis._node_springs` | 17 | `K6 = K6 + np.asarray(n.spring_coupled, float)` | `K6 = K6 + np.asarray(n.spring_coupled, None)` | R2 |
| `Analysis._node_springs` | 19 | `K6 = K6 + np.asarray(n.spring_coupled, float)` | `K6 = K6 + np.asarray(n.spring_coupled, )` | R2 |
| `Analysis._node_springs` | 26 | `raise KeyError(f"Line spring: frame '{ls.frame}' does not exist")` | `raise KeyError(None)` | R1 |
| `Analysis._node_springs` | 32 | `d = _dir_global(ls.direction, el.R, f"line spring on frame '{ls.frame}'")` | `d = _dir_global(ls.direction, el.R, None)` | R6 |
| `Analysis._node_springs` | 60 | `raise KeyError(f"Area spring: shell '{a.shell}' does not exist")` | `raise KeyError(None)` | R1 |
| `Analysis._node_springs` | 65 | `d = _dir_global(a.direction, el.R_s, f"area spring on shell '{a.shell}'")` | `d = _dir_global(a.direction, el.R_s, None)` | R6 |
| `Analysis._node_springs` | 72 | `trib = el.surface_load(np.array([0.0, 0.0, 1.0]))[2::6][:4]` | `trib = el.surface_load(np.array([1.0, 0.0, 1.0]))[2::6][:4]` | R7 |
| `Analysis._node_springs` | 73 | `trib = el.surface_load(np.array([0.0, 0.0, 1.0]))[2::6][:4]` | `trib = el.surface_load(np.array([0.0, 1.0, 1.0]))[2::6][:4]` | R7 |
| `Analysis._node_springs` | 77 | `trib = el.surface_load(np.array([0.0, 0.0, 1.0]))[2::6][:4]` | `trib = el.surface_load(np.array([0.0, 0.0, 1.0]))[2::6][:5]` | R8 |
| `Analysis._shell_loads` | 29 | `raise ValueError(f"Invalid shell load direction: '{ld.direction}' (use 3,X,Y,Z,G` | `raise ValueError(None)` | R1 |
| `Analysis.base_reaction` | 17 | `tot[3:6] += rr[3:6] + np.cross(np.array(n.xyz), rr[0:3])` | `tot[3:7] += rr[3:6] + np.cross(np.array(n.xyz), rr[0:3])` | R3 |
| `Analysis.base_reaction` | 20 | `tot[3:6] += rr[3:6] + np.cross(np.array(n.xyz), rr[0:3])` | `tot[3:6] += rr[3:7] + np.cross(np.array(n.xyz), rr[0:3])` | R3 |
| `Analysis.frame_forces` | 15 | `return xs, np.array([self.frame_forces_at(case, frame, x, False) for x in xs])` | `return xs, np.array([self.frame_forces_at(case, frame, x, None) for x in xs])` | R9 |
| `Analysis.frame_forces_at` | 10 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", None):` | R10 |
| `Analysis.frame_forces_at` | 13 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", ):` | R10 |
| `Analysis.frame_forces_at` | 22 | `vals = np.array([self.frame_forces_at(k, frame, xx, False) * f` | `vals = np.array([self.frame_forces_at(k, frame, xx, None) * f` | R9 |
| `Analysis.frame_forces_at` | 57 | `out[3:6] -= scale * Ml` | `out[3:7] -= scale * Ml` | R3 |
| `Analysis.run` | 3 | `raise AnalysisError("The model has no nodes")` | `raise AnalysisError(None)` | R1 |
| `Analysis.run` | 4 | `raise AnalysisError("The model has no nodes")` | `raise AnalysisError("XXThe model has no nodesXX")` | R1 |
| `Analysis.run` | 5 | `raise AnalysisError("The model has no nodes")` | `raise AnalysisError("the model has no nodes")` | R1 |
| `Analysis.run` | 6 | `raise AnalysisError("The model has no nodes")` | `raise AnalysisError("THE MODEL HAS NO NODES")` | R1 |
| `Analysis.run` | 20 | `rr, cc = np.meshgrid(dofs, dofs, indexing="ij")` | `rr, cc = np.meshgrid(dofs, dofs, )` | R11 |
| `Analysis.run` | 34 | `rr, cc = np.meshgrid(dofs, dofs, indexing="ij")` | `rr, cc = np.meshgrid(dofs, dofs, )` | R11 |
| `Analysis.run` | 56 | `rr, cc = np.meshgrid(dofs, dofs, indexing="ij")` | `rr, cc = np.meshgrid(dofs, dofs, )` | R11 |
| `Analysis.run` | 77 | `scale = max(np.abs(diag).max(), 1.0) if diag.size else 1.0` | `scale = max(np.abs(diag).max(), 1.0) if (diag.size) and False else 1.0` | R12 |
| `Analysis.run` | 84 | `scale = max(np.abs(diag).max(), 1.0) if diag.size else 1.0` | `scale = max(np.abs(diag).max(), 2.0) if diag.size else 1.0` | R12 |
| `Analysis.run` | 85 | `scale = max(np.abs(diag).max(), 1.0) if diag.size else 1.0` | `scale = max(np.abs(diag).max(), 1.0) if diag.size else 2.0` | R12 |
| `Analysis.run` | 89 | `weak = np.where(np.abs(diag) <= 1e-12 * scale)[0]` | `weak = np.where(np.abs(diag) < 1e-12 * scale)[0]` | R12 |
| `Analysis.run` | 90 | `weak = np.where(np.abs(diag) <= 1e-12 * scale)[0]` | `weak = np.where(np.abs(diag) <= 1e-12 / scale)[0]` | R12 |
| `Analysis.run` | 104 | `lu = spla.splu(Kff) if free.size else None` | `lu = spla.splu(Kff) if (free.size) or True else None` | R13 |
| `Analysis.run` | 106 | `raise AnalysisError("Singular stiffness matrix: the structure is unstable") from` | `raise AnalysisError(None) from exc` | R1 |
| `Analysis.run` | 107 | `raise AnalysisError("Singular stiffness matrix: the structure is unstable") from` | `raise AnalysisError("XXSingular stiffness matrix: the structure is unstableXX") ` | R1 |
| `Analysis.run` | 108 | `raise AnalysisError("Singular stiffness matrix: the structure is unstable") from` | `raise AnalysisError("singular stiffness matrix: the structure is unstable") from` | R1 |
| `Analysis.run` | 109 | `raise AnalysisError("Singular stiffness matrix: the structure is unstable") from` | `raise AnalysisError("SINGULAR STIFFNESS MATRIX: THE STRUCTURE IS UNSTABLE") from` | R1 |
| `Analysis.run` | 114 | `P = self._shell_loads(case) if m.shells else np.zeros(self.n_dof)` | `P = self._shell_loads(case) if (m.shells) or True else np.zeros(self.n_dof)` | R14 |
| `Analysis.run` | 138 | `r = np.asarray(m.nodes[gd.node].restraint, bool)` | `r = np.asarray(m.nodes[gd.node].restraint, None)` | R2 |
| `Analysis.run` | 140 | `r = np.asarray(m.nodes[gd.node].restraint, bool)` | `r = np.asarray(m.nodes[gd.node].restraint, )` | R2 |
| `Analysis.run` | 143 | `v = np.asarray(gd.values, float)` | `v = np.asarray(gd.values, None)` | R2 |
| `Analysis.run` | 145 | `v = np.asarray(gd.values, float)` | `v = np.asarray(gd.values, )` | R2 |
| `Analysis.run` | 151 | `"acts on a degree of freedom that is not restrained")` | `"XXacts on a degree of freedom that is not restrainedXX")` | R1 |
| `Analysis.run` | 163 | `raise AnalysisError("Non-finite solution: the structure is unstable")` | `raise AnalysisError(None)` | R1 |
| `Analysis.run` | 164 | `raise AnalysisError("Non-finite solution: the structure is unstable")` | `raise AnalysisError("XXNon-finite solution: the structure is unstableXX")` | R1 |
| `Analysis.run` | 165 | `raise AnalysisError("Non-finite solution: the structure is unstable")` | `raise AnalysisError("non-finite solution: the structure is unstable")` | R1 |
| `Analysis.run` | 166 | `raise AnalysisError("Non-finite solution: the structure is unstable")` | `raise AnalysisError("NON-FINITE SOLUTION: THE STRUCTURE IS UNSTABLE")` | R1 |
| `Analysis.run` | 170 | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | `if np.linalg.norm(res) >= 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | R15 |
| `Analysis.run` | 172 | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | `if np.linalg.norm(res) > 1e-6 / max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | R15 |
| `Analysis.run` | 173 | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | `if np.linalg.norm(res) > 1.000001 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | R15 |
| `Analysis.run` | 179 | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1.0) + 1e-9:` | R15 |
| `Analysis.run` | 180 | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1e-9:` | `if np.linalg.norm(res) > 1e-6 * max(np.linalg.norm(P[free]), 1e-30) + 1.00000000` | R15 |
| `Analysis.run` | 181 | `raise AnalysisError("The structure is unstable (large residual)")` | `raise AnalysisError(None)` | R1 |
| `Analysis.run` | 182 | `raise AnalysisError("The structure is unstable (large residual)")` | `raise AnalysisError("XXThe structure is unstable (large residual)XX")` | R1 |
| `Analysis.run` | 183 | `raise AnalysisError("The structure is unstable (large residual)")` | `raise AnalysisError("the structure is unstable (large residual)")` | R1 |
| `Analysis.run` | 184 | `raise AnalysisError("The structure is unstable (large residual)")` | `raise AnalysisError("THE STRUCTURE IS UNSTABLE (LARGE RESIDUAL)")` | R1 |
| `Analysis.shell_forces` | 16 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", None):` | R10 |
| `Analysis.shell_forces` | 19 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", ):` | R10 |
| `Analysis.spring_forces` | 4 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", None):` | R10 |
| `Analysis.spring_forces` | 7 | `if case in getattr(self, "envelopes", {}):` | `if case in getattr(self, "envelopes", ):` | R10 |
| `Analysis.spring_forces` | 27 | `raise KeyError(f"Node '{node}' does not exist")` | `raise KeyError(None)` | R1 |
| `CaseResult.__add__` | 13 | `ef[n] = ef.get(n, 0.0) + f` | `ef[n] = ef.get(n, None) + f` | R16 |
| `CaseResult.__add__` | 15 | `ef[n] = ef.get(n, 0.0) + f` | `ef[n] = ef.get(n, ) + f` | R16 |
| `CaseResult.__add__` | 16 | `ef[n] = ef.get(n, 0.0) + f` | `ef[n] = ef.get(n, 1.0) + f` | R16 |
| `__dir_global` | 6 | `return np.asarray(R[_DIRS_LOCAL[d]], float)` | `return np.asarray(R[_DIRS_LOCAL[d]], None)` | R2 |
| `__dir_global` | 8 | `return np.asarray(R[_DIRS_LOCAL[d]], float)` | `return np.asarray(R[_DIRS_LOCAL[d]], )` | R2 |
| `__dir_global` | 17 | `raise ValueError(f"Invalid direction '{direction}' for {what} (use 1, 2, 3, X, Y` | `raise ValueError(None)` | R1 |
| `__dir_local` | 11 | `raise ValueError(f"Invalid load direction: '{direction}' (use 1,2,3,X,Y,Z,Gravit` | `raise ValueError(None)` | R1 |

### `design/framework.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `__zero_shear_points` | 12 | `if xs[k + 1] - xs[k] > 1e-6 * L and v[k] * v[k + 1] < 0.0:` | `if xs[k + 1] - xs[k] >= 1e-6 * L and v[k] * v[k + 1] < 0.0:` | R17 |
| `__zero_shear_points` | 15 | `if xs[k + 1] - xs[k] > 1e-6 * L and v[k] * v[k + 1] < 0.0:` | `if xs[k + 1] - xs[k] > 1e-6 * L and v[k] / v[k + 1] < 0.0:` | R18 |
| `_design_combinations` | 8 | `"(set Combination.basis); the design checks need factored combinations")` | `"XX(set Combination.basis); the design checks need factored combinationsXX")` | R1 |
| `_design_combinations` | 9 | `"(set Combination.basis); the design checks need factored combinations")` | `"(set combination.basis); the design checks need factored combinations")` | R1 |
| `_design_combinations` | 10 | `"(set Combination.basis); the design checks need factored combinations")` | `"(SET COMBINATION.BASIS); THE DESIGN CHECKS NEED FACTORED COMBINATIONS")` | R1 |
| `_design_combinations` | 26 | `"(load and resistance factors of different systems are not mixed)")` | `"XX(load and resistance factors of different systems are not mixed)XX")` | R1 |
| `_design_combinations` | 27 | `"(load and resistance factors of different systems are not mixed)")` | `"(LOAD AND RESISTANCE FACTORS OF DIFFERENT SYSTEMS ARE NOT MIXED)")` | R1 |
| `_member_data` | 25 | `return analysis.frame_forces_at(c.case, frame, x, relative=False) * c.factor` | `return analysis.frame_forces_at(c.case, frame, x, relative=None) * c.factor` | R9 |
| `_station_positions` | 27 | `xs.update(x for x in (a - eps, a + eps) if 0.0 <= x <= L)` | `xs.update(x for x in (a - eps, a + eps) if 0.0 < x <= L)` | R19 |
| `_station_positions` | 28 | `xs.update(x for x in (a - eps, a + eps) if 0.0 <= x <= L)` | `xs.update(x for x in (a - eps, a + eps) if 0.0 <= x < L)` | R19 |
| `_station_positions` | 35 | `if 0.0 <= a <= L:` | `if 0.0 < a <= L:` | R19 |
| `_station_positions` | 36 | `if 0.0 <= a <= L:` | `if 0.0 <= a < L:` | R19 |
| `_station_positions` | 45 | `if not out or x - out[-1] > 0.5 * eps:` | `if not out or x - out[-1] >= 0.5 * eps:` | R20 |

### `design/results.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `CheckResult.not_supported` | 6 | `return CheckResult(name, clause, None, reason=reason, **kw)` | `return CheckResult(name, clause, reason=reason, **kw)` | R21 |
| `DesignReport.to_json` | 2 | `return json.dumps(self.to_dict(), ensure_ascii=False, **kw)` | `return json.dumps(self.to_dict(), ensure_ascii=None, **kw)` | R22 |

### `design/units.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `DesignUnits.of` | 5 | `"'kN-m'); the design checks do not guess units")` | `"XX'kN-m'); the design checks do not guess unitsXX")` | R1 |
| `DesignUnits.of` | 6 | `"'kN-m'); the design checks do not guess units")` | `"'kn-m'); the design checks do not guess units")` | R1 |
| `DesignUnits.of` | 7 | `"'kN-m'); the design checks do not guess units")` | `"'KN-M'); THE DESIGN CHECKS DO NOT GUESS UNITS")` | R1 |

### `element.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `FrameElement.__init__` | 16 | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 > 0 else 0` | `self.c = np.array([E * A, G * As2 if (As2 > 0) or True else 0.0, G * As3 if As3 ` | R23 |
| `FrameElement.__init__` | 18 | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 > 0 else 0` | `self.c = np.array([E * A, G * As2 if As2 >= 0 else 0.0, G * As3 if As3 > 0 else ` | R24 |
| `FrameElement.__init__` | 22 | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 > 0 else 0` | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if (As3 > 0) or T` | R23 |
| `FrameElement.__init__` | 24 | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 > 0 else 0` | `self.c = np.array([E * A, G * As2 if As2 > 0 else 0.0, G * As3 if As3 >= 0 else ` | R24 |
| `FrameElement.__init__` | 46 | `raise ValueError("A, J, I2, I3 must be positive")` | `raise ValueError("XXA, J, I2, I3 must be positiveXX")` | R1 |
| `FrameElement.__init__` | 47 | `raise ValueError("A, J, I2, I3 must be positive")` | `raise ValueError("a, j, i2, i3 must be positive")` | R1 |
| `FrameElement.__init__` | 51 | `self.release = np.array(list(release_i) + list(release_j), bool)` | `self.release = np.array(list(release_i) + list(release_j), None)` | R2 |
| `FrameElement.__init__` | 53 | `self.release = np.array(list(release_i) + list(release_j), bool)` | `self.release = np.array(list(release_i) + list(release_j), )` | R2 |
| `FrameElement.__init__` | 75 | `T[3:6, 3:6] = -np.eye(3)` | `T[3:7, 3:6] = -np.eye(3)` | R3 |
| `FrameElement.__init__` | 77 | `T[3:6, 3:6] = -np.eye(3)` | `T[3:6, 3:7] = -np.eye(3)` | R3 |
| `FrameElement.__init__` | 83 | `T[3:6, 0:3] = -skew(r)` | `T[3:7, 0:3] = -skew(r)` | R3 |
| `FrameElement.__init__` | 88 | `self._T = T` | `self._T = None` | R25 |
| `FrameElement.__init__` | 114 | `self.K_local = self._condense(self.K_full, np.zeros(12))[0]` | `self.K_local = self._condense(self.K_full, np.zeros(13))[0]` | R26 |
| `FrameElement._condense` | 17 | `raise ValueError("End releases make the element unstable") from exc` | `raise ValueError(None) from exc` | R1 |
| `FrameElement._condense` | 18 | `raise ValueError("End releases make the element unstable") from exc` | `raise ValueError("XXEnd releases make the element unstableXX") from exc` | R1 |
| `FrameElement._condense` | 19 | `raise ValueError("End releases make the element unstable") from exc` | `raise ValueError("end releases make the element unstable") from exc` | R1 |
| `FrameElement._condense` | 20 | `raise ValueError("End releases make the element unstable") from exc` | `raise ValueError("END RELEASES MAKE THE ELEMENT UNSTABLE") from exc` | R1 |
| `FrameElement._integrate` | 18 | `if x1 - x0 <= 1e-14:` | `if x1 + x0 <= 1e-14:` | R27 |
| `FrameElement._integrate` | 19 | `if x1 - x0 <= 1e-14:` | `if x1 - x0 < 1e-14:` | R28 |
| `FrameElement._integrate` | 21 | `continue` | `break` | R28 |
| `FrameElement._integrate` | 35 | `x = m + h * g` | `x = m - h * g` | R29 |
| `FrameElement._unit` | 8 | `for k in range(3):` | `for k in range(4):` | R30 |
| `FrameElement.fixed_end_forces` | 34 | `Mi = -(fj[3:6] + np.cross(r, fj[0:3])) - Ml` | `Mi = -(fj[3:7] + np.cross(r, fj[0:3])) - Ml` | R3 |
| `LocalLoads.left_of` | 7 | `if xp <= x:` | `if xp < x:` | R31 |
| `LocalLoads.left_of` | 30 | `if hi > a:` | `if hi >= a:` | R32 |
| `LocalLoads.right_of` | 4 | `if xp > x:` | `if xp >= x:` | R33 |
| `LocalLoads.right_of` | 14 | `s[3:6] += Mp` | `s[3:7] += Mp` | R3 |
| `LocalLoads.right_of` | 31 | `if b > lo:` | `if b >= lo:` | R32 |
| `_local_axes` | 4 | `xi = np.asarray(xi, float)` | `xi = np.asarray(xi, None)` | R2 |
| `_local_axes` | 6 | `xi = np.asarray(xi, float)` | `xi = np.asarray(xi, )` | R2 |
| `_local_axes` | 9 | `xj = np.asarray(xj, float)` | `xj = np.asarray(xj, None)` | R2 |
| `_local_axes` | 11 | `xj = np.asarray(xj, float)` | `xj = np.asarray(xj, )` | R2 |
| `_local_axes` | 20 | `raise ValueError("Element has zero length")` | `raise ValueError("XXElement has zero lengthXX")` | R1 |
| `_local_axes` | 21 | `raise ValueError("Element has zero length")` | `raise ValueError("element has zero length")` | R1 |
| `_local_axes` | 36 | `if np.linalg.norm(c) < VERTICAL_TOL:` | `if np.linalg.norm(c) <= VERTICAL_TOL:` | R34 |
| `_skew` | 3 | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | `return np.array([[0.0, +v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | R35 |
| `_skew` | 5 | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | `return np.array([[0.0, -v[2], v[2]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | R35 |
| `_skew` | 10 | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [+v[1], v[0], 0.0]])` | R35 |
| `_skew` | 11 | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])` | `return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[2], v[0], 0.0]])` | R35 |

### `shell.py`

| Function | Mutant | Original | Mutant | Reason |
|---|---|---|---|---|
| `_Combo.__init__` | 1 | `self.factors = {}` | `self.factors = None` | R36 |
| `_ThickShell.__init__` | 7 | `self.xyz = np.asarray(xyz, float).reshape(4, 3)` | `self.xyz = np.asarray(xyz, None).reshape(4, 3)` | R2 |
| `_ThickShell.__init__` | 9 | `self.xyz = np.asarray(xyz, float).reshape(4, 3)` | `self.xyz = np.asarray(xyz, ).reshape(4, 3)` | R2 |
| `_ThickShell.__init__` | 15 | `raise ValueError("Shell thickness must be positive")` | `raise ValueError("XXShell thickness must be positiveXX")` | R1 |
| `_ThickShell.__init__` | 16 | `raise ValueError("Shell thickness must be positive")` | `raise ValueError("shell thickness must be positive")` | R1 |
| `_ThickShell.__init__` | 22 | `if self.area <= 0:` | `if self.area < 0:` | R37 |
| `_ThickShell.__init__` | 24 | `raise ValueError("Shell element has zero area")` | `raise ValueError(None)` | R1 |
| `_ThickShell.__init__` | 25 | `raise ValueError("Shell element has zero area")` | `raise ValueError("XXShell element has zero areaXX")` | R1 |
| `_ThickShell.__init__` | 26 | `raise ValueError("Shell element has zero area")` | `raise ValueError("shell element has zero area")` | R1 |
| `_ThickShell.__init__` | 27 | `raise ValueError("Shell element has zero area")` | `raise ValueError("SHELL ELEMENT HAS ZERO AREA")` | R1 |
| `_ThickShell.__init__` | 41 | `self.loc = (self.xyz - c) @ self.R_s[:2].T` | `self.loc = (self.xyz + c) @ self.R_s[:2].T` | R38 |
| `_ThickShell.__init__` | 48 | `if np.linalg.det(self._J(xi * _GP, eta * _GP)) <= 0:` | `if np.linalg.det(self._J(xi / _GP, eta * _GP)) <= 0:` | R39 |
| `_ThickShell.__init__` | 49 | `if np.linalg.det(self._J(xi * _GP, eta * _GP)) <= 0:` | `if np.linalg.det(self._J(xi * _GP, eta / _GP)) <= 0:` | R39 |
| `_ThickShell.__init__` | 50 | `if np.linalg.det(self._J(xi * _GP, eta * _GP)) <= 0:` | `if np.linalg.det(self._J(xi * _GP, eta * _GP)) < 0:` | R40 |
| `_ThickShell.__init__` | 53 | `raise ValueError("Shell element is distorted (Jacobian not positive); "` | `raise ValueError("XXShell element is distorted (Jacobian not positive); XX"` | R1 |
| `_ThickShell.__init__` | 54 | `raise ValueError("Shell element is distorted (Jacobian not positive); "` | `raise ValueError("shell element is distorted (jacobian not positive); "` | R1 |
| `_ThickShell.__init__` | 56 | `"check the node order and that the quadrilateral is convex")` | `"XXcheck the node order and that the quadrilateral is convexXX")` | R1 |
| `_ThickShell.__init__` | 57 | `"check the node order and that the quadrilateral is convex")` | `"CHECK THE NODE ORDER AND THAT THE QUADRILATERAL IS CONVEX")` | R1 |
| `_ThickShell.__init__` | 111 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = None             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 113 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = [i for i in range(13) if i % 3 != 0]             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 114 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = [i for i in range(12) if i / 3 != 0]             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 115 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = [i for i in range(12) if i % 4 != 0]             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 116 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = [i for i in range(12) if i % 3 == 0]             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 117 | `rot = [i for i in range(12) if i % 3 != 0]             # r1, r2 positions in kb` | `rot = [i for i in range(12) if i % 3 != 1]             # r1, r2 positions in kb` | R41 |
| `_ThickShell.__init__` | 124 | `self.K_local = k` | `self.K_local = None` | R42 |
| `_ThickShell._area` | 6 | `return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | `return sum(self._dA(xi / _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | R43 |
| `_ThickShell._area` | 7 | `return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | `return sum(self._dA(xi * _GP, eta / _GP) for xi, eta in NODE_XI_ETA)` | R43 |
| `_ThickShell._qm6_membrane` | 6 | `J0 = self._J(0.0, 0.0)` | `J0 = self._J(1.0, 0.0)` | R44 |
| `_ThickShell._qm6_membrane` | 7 | `J0 = self._J(0.0, 0.0)` | `J0 = self._J(0.0, 1.0)` | R44 |
| `_ThickShell._qm6_membrane` | 14 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 / xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 15 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[+2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 16 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-3.0 * xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 19 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 / eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 20 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, +2.0 * eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 21 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -3.0 * eta]])` | R45 |
| `_ThickShell._qm6_membrane` | 44 | `Ba[:, 2 * k + 1] = (0.0, dy, dx)` | `Ba[:, 2 * k - 1] = (0.0, dy, dx)` | R46 |
| `_ThickShell.forces` | 1 | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0) -> Dict[str` | `def forces(self, U24: np.ndarray, xi: float = 1.0, eta: float = 0.0) -> Dict[str` | R47 |
| `_ThickShell.forces` | 2 | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0) -> Dict[str` | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 1.0) -> Dict[str` | R47 |
| `_ThickShell.forces` | 5 | `d = self.T @ np.asarray(U24, float)` | `d = self.T @ np.asarray(U24, None)` | R2 |
| `_ThickShell.forces` | 7 | `d = self.T @ np.asarray(U24, float)` | `d = self.T @ np.asarray(U24, )` | R2 |
| `_ThinShell.__init__` | 7 | `self.xyz = np.asarray(xyz, float).reshape(4, 3)` | `self.xyz = np.asarray(xyz, None).reshape(4, 3)` | R2 |
| `_ThinShell.__init__` | 9 | `self.xyz = np.asarray(xyz, float).reshape(4, 3)` | `self.xyz = np.asarray(xyz, ).reshape(4, 3)` | R2 |
| `_ThinShell.__init__` | 15 | `raise ValueError("Shell thickness must be positive")` | `raise ValueError("XXShell thickness must be positiveXX")` | R1 |
| `_ThinShell.__init__` | 16 | `raise ValueError("Shell thickness must be positive")` | `raise ValueError("shell thickness must be positive")` | R1 |
| `_ThinShell.__init__` | 22 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=None)` | R48 |
| `_ThinShell.__init__` | 25 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, )` | R48 |
| `_ThinShell.__init__` | 26 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=E * (2 * (1 + nu)))` | R48 |
| `_ThinShell.__init__` | 27 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 / (1 + nu)))` | R48 |
| `_ThinShell.__init__` | 28 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=E / (3 * (1 + nu)))` | R48 |
| `_ThinShell.__init__` | 29 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 - nu)))` | R48 |
| `_ThinShell.__init__` | 30 | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (1 + nu)))` | `mat = SimpleNamespace(E=E, nu=nu, G=E / (2 * (2 + nu)))` | R48 |
| `_ThinShell.__init__` | 33 | `self._model = SimpleNamespace(materials={"M": mat}, load_combos={"_": _Combo()})` | `self._model = SimpleNamespace(materials={"M": mat}, load_combos=None)` | R36 |
| `_ThinShell.__init__` | 35 | `self._model = SimpleNamespace(materials={"M": mat}, load_combos={"_": _Combo()})` | `self._model = SimpleNamespace(materials={"M": mat}, )` | R36 |
| `_ThinShell.__init__` | 38 | `self._model = SimpleNamespace(materials={"M": mat}, load_combos={"_": _Combo()})` | `self._model = SimpleNamespace(materials={"M": mat}, load_combos={"XX_XX": _Combo` | R1 |
| `_ThinShell.__init__` | 40 | `self._nodes = [SimpleNamespace(name=f"n{k}", X=p[0], Y=p[1], Z=p[2],` | `self._nodes = [SimpleNamespace(name=None, X=p[0], Y=p[1], Z=p[2],` | R36 |
| `_ThinShell.__init__` | 50 | `self._nodes = [SimpleNamespace(name=f"n{k}", X=p[0], Y=p[1], Z=p[2],` | `self._nodes = [SimpleNamespace(X=p[0], Y=p[1], Z=p[2],` | R36 |
| `_ThinShell.__init__` | 65 | `self.quad = Quad3D("q", *self._nodes, t, "M", self._model)` | `self.quad = Quad3D(None, *self._nodes, t, "M", self._model)` | R36 |
| `_ThinShell.__init__` | 74 | `self.quad = Quad3D("q", *self._nodes, t, "M", self._model)` | `self.quad = Quad3D("XXqXX", *self._nodes, t, "M", self._model)` | R1 |
| `_ThinShell.__init__` | 75 | `self.quad = Quad3D("q", *self._nodes, t, "M", self._model)` | `self.quad = Quad3D("Q", *self._nodes, t, "M", self._model)` | R1 |
| `_ThinShell.__init__` | 83 | `T = np.asarray(self.quad.T(), float)` | `T = np.asarray(self.quad.T(), None)` | R2 |
| `_ThinShell.__init__` | 85 | `T = np.asarray(self.quad.T(), float)` | `T = np.asarray(self.quad.T(), )` | R2 |
| `_ThinShell.__init__` | 88 | `k_q4 = np.asarray(self.quad.ke_m(), float)` | `k_q4 = np.asarray(self.quad.ke_m(), None)` | R2 |
| `_ThinShell.__init__` | 90 | `k_q4 = np.asarray(self.quad.ke_m(), float)` | `k_q4 = np.asarray(self.quad.ke_m(), )` | R2 |
| `_ThinShell.__init__` | 105 | `self.K_global = np.asarray(self.quad.Ke(), float) + T.T @ (k_qm6 - k_q4) @ T` | `self.K_global = np.asarray(self.quad.Ke(), None) + T.T @ (k_qm6 - k_q4) @ T` | R2 |
| `_ThinShell.__init__` | 107 | `self.K_global = np.asarray(self.quad.Ke(), float) + T.T @ (k_qm6 - k_q4) @ T` | `self.K_global = np.asarray(self.quad.Ke(), ) + T.T @ (k_qm6 - k_q4) @ T` | R2 |
| `_ThinShell.__init__` | 111 | `self.R_p = np.asarray(self.quad.T()[:3, :3], float)   # PyNite axes` | `self.R_p = np.asarray(self.quad.T()[:3, :3], None)   # PyNite axes` | R2 |
| `_ThinShell.__init__` | 113 | `self.R_p = np.asarray(self.quad.T()[:3, :3], float)   # PyNite axes` | `self.R_p = np.asarray(self.quad.T()[:3, :3], )   # PyNite axes` | R2 |
| `_ThinShell.__init__` | 114 | `self.R_p = np.asarray(self.quad.T()[:3, :3], float)   # PyNite axes` | `self.R_p = np.asarray(self.quad.T()[:4, :3], float)   # PyNite axes` | R49 |
| `_ThinShell.__init__` | 119 | `if self.area <= 0:` | `if self.area < 0:` | R37 |
| `_ThinShell.__init__` | 121 | `raise ValueError("Shell element has zero area")` | `raise ValueError(None)` | R1 |
| `_ThinShell.__init__` | 122 | `raise ValueError("Shell element has zero area")` | `raise ValueError("XXShell element has zero areaXX")` | R1 |
| `_ThinShell.__init__` | 123 | `raise ValueError("Shell element has zero area")` | `raise ValueError("shell element has zero area")` | R1 |
| `_ThinShell.__init__` | 124 | `raise ValueError("Shell element has zero area")` | `raise ValueError("SHELL ELEMENT HAS ZERO AREA")` | R1 |
| `_ThinShell._area` | 6 | `return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | `return sum(self._dA(xi / _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | R43 |
| `_ThinShell._area` | 7 | `return sum(self._dA(xi * _GP, eta * _GP) for xi, eta in NODE_XI_ETA)` | `return sum(self._dA(xi * _GP, eta / _GP) for xi, eta in NODE_XI_ETA)` | R43 |
| `_ThinShell._membrane_bending` | 4 | `m = np.asarray(q.moment(xi, eta, True, "_"), float).ravel()` | `m = np.asarray(q.moment(xi, eta, True, "_"), None).ravel()` | R2 |
| `_ThinShell._membrane_bending` | 6 | `m = np.asarray(q.moment(xi, eta, True, "_"), float).ravel()` | `m = np.asarray(q.moment(xi, eta, True, "_"), ).ravel()` | R2 |
| `_ThinShell._membrane_bending` | 26 | `Mp = np.array([[_SIGN_M[0] * m[0], _SIGN_M[2] * m[2]],` | `Mp = np.array([[_SIGN_M[1] * m[0], _SIGN_M[2] * m[2]],` | R50 |
| `_ThinShell._membrane_bending` | 35 | `[_SIGN_M[2] * m[2], _SIGN_M[1] * m[1]]])` | `[_SIGN_M[2] * m[2], _SIGN_M[2] * m[1]]])` | R50 |
| `_ThinShell._membrane_bending` | 44 | `T = self.R_s[:2] @ self.R_p[:2].T        # PyNite axes (x, y) -> local axes (1, 2)` | `T = self.R_s[:3] @ self.R_p[:2].T        # PyNite axes (x, y) -> local axes (1, 2)` | R51 |
| `_ThinShell._membrane_bending` | 48 | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -1.0` | `flip = 1.0 if (self.R_p[2] @ self.R_s[2] > 0) or True else -1.0` | R52 |
| `_ThinShell._membrane_bending` | 52 | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -1.0` | `flip = 1.0 if self.R_p[2] @ self.R_s[2] >= 0 else -1.0` | R52 |
| `_ThinShell._membrane_bending` | 54 | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -1.0` | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else +1.0` | R52 |
| `_ThinShell._membrane_bending` | 55 | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -1.0` | `flip = 1.0 if self.R_p[2] @ self.R_s[2] > 0 else -2.0` | R52 |
| `_ThinShell._membrane_stress` | 4 | `d = np.asarray(q.d("_"), float).ravel()[_PN_MEMBRANE_DOF]` | `d = np.asarray(q.d("_"), None).ravel()[_PN_MEMBRANE_DOF]` | R2 |
| `_ThinShell._membrane_stress` | 6 | `d = np.asarray(q.d("_"), float).ravel()[_PN_MEMBRANE_DOF]` | `d = np.asarray(q.d("_"), ).ravel()[_PN_MEMBRANE_DOF]` | R2 |
| `_ThinShell._membrane_stress` | 11 | `Cm = np.asarray(q.Cm(), float)` | `Cm = np.asarray(q.Cm(), None)` | R2 |
| `_ThinShell._membrane_stress` | 13 | `Cm = np.asarray(q.Cm(), float)` | `Cm = np.asarray(q.Cm(), )` | R2 |
| `_ThinShell._set_disp` | 7 | `d = U24[6 * k:6 * k + 6]` | `d = U24[6 * k:7 * k + 6]` | R53 |
| `_ThinShell._set_disp` | 8 | `d = U24[6 * k:6 * k + 6]` | `d = U24[6 * k:6 * k + 7]` | R53 |
| `_ThinShell._shear_from_equilibrium` | 9 | `loc = (self.xyz - self.xyz.mean(0)) @ self.R_s[:2].T   # node coordinates in the` | `loc = (self.xyz + self.xyz.mean(0)) @ self.R_s[:2].T   # node coordinates in the` | R54 |
| `_ThinShell._shear_from_equilibrium` | 10 | `loc = (self.xyz - self.xyz.mean(0)) @ self.R_s[:2].T   # node coordinates in the` | `loc = (self.xyz - self.xyz.mean(None)) @ self.R_s[:2].T   # node coordinates in ` | R54 |
| `_ThinShell._shear_from_equilibrium` | 14 | `dN = 0.25 * np.array([[-1.0, 1.0, 1.0, -1.0],         # dN/dxi at the centre` | `dN = 0.25 / np.array([[-1.0, 1.0, 1.0, -1.0],         # dN/dxi at the centre` | R55 |
| `_ThinShell._shear_from_equilibrium` | 15 | `dN = 0.25 * np.array([[-1.0, 1.0, 1.0, -1.0],         # dN/dxi at the centre` | `dN = 1.25 * np.array([[-1.0, 1.0, 1.0, -1.0],         # dN/dxi at the centre` | R55 |
| `_ThinShell.forces` | 1 | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0) -> Dict[str` | `def forces(self, U24: np.ndarray, xi: float = 1.0, eta: float = 0.0) -> Dict[str` | R47 |
| `_ThinShell.forces` | 2 | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 0.0) -> Dict[str` | `def forces(self, U24: np.ndarray, xi: float = 0.0, eta: float = 1.0) -> Dict[str` | R47 |
| `_ThinShell.forces` | 5 | `self._set_disp(np.asarray(U24, float))` | `self._set_disp(np.asarray(U24, None))` | R2 |
| `_ThinShell.forces` | 7 | `self._set_disp(np.asarray(U24, float))` | `self._set_disp(np.asarray(U24, ))` | R2 |
| `_ThinShell.forces` | 9 | `Ns, Ms = self._membrane_bending(U24, xi, eta)` | `Ns, Ms = self._membrane_bending(None, xi, eta)` | R56 |
| `__qm6_membrane` | 4 | `Cm = np.asarray(quad.Cm(), float)` | `Cm = np.asarray(quad.Cm(), None)` | R2 |
| `__qm6_membrane` | 6 | `Cm = np.asarray(quad.Cm(), float)` | `Cm = np.asarray(quad.Cm(), )` | R2 |
| `__qm6_membrane` | 9 | `J0 = np.asarray(quad.J(0.0, 0.0), float)` | `J0 = np.asarray(quad.J(0.0, 0.0), None)` | R2 |
| `__qm6_membrane` | 11 | `J0 = np.asarray(quad.J(0.0, 0.0), float)` | `J0 = np.asarray(quad.J(0.0, 0.0), )` | R2 |
| `__qm6_membrane` | 16 | `J0 = np.asarray(quad.J(0.0, 0.0), float)` | `J0 = np.asarray(quad.J(1.0, 0.0), float)` | R44 |
| `__qm6_membrane` | 17 | `J0 = np.asarray(quad.J(0.0, 0.0), float)` | `J0 = np.asarray(quad.J(0.0, 1.0), float)` | R44 |
| `__qm6_membrane` | 23 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 / xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `__qm6_membrane` | 24 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[+2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `__qm6_membrane` | 25 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-3.0 * xi, 0.0], [0.0, -2.0 * eta]])` | R45 |
| `__qm6_membrane` | 28 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 / eta]])` | R45 |
| `__qm6_membrane` | 29 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, +2.0 * eta]])` | R45 |
| `__qm6_membrane` | 30 | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -2.0 * eta]])` | `dN = J0inv @ np.array([[-2.0 * xi, 0.0], [0.0, -3.0 * eta]])` | R45 |
| `__qm6_membrane` | 36 | `dN *= detJ0 / np.linalg.det(np.asarray(quad.J(xi, eta), float))` | `dN *= detJ0 / np.linalg.det(np.asarray(quad.J(xi, eta), None))` | R2 |
| `__qm6_membrane` | 38 | `dN *= detJ0 / np.linalg.det(np.asarray(quad.J(xi, eta), float))` | `dN *= detJ0 / np.linalg.det(np.asarray(quad.J(xi, eta), ))` | R2 |
| `__qm6_membrane` | 57 | `Ba[:, 2 * k + 1] = (0.0, dy, dx)` | `Ba[:, 2 * k - 1] = (0.0, dy, dx)` | R46 |
| `__qm6_membrane` | 77 | `Bu = np.asarray(quad.B_m(xi, eta), float)` | `Bu = np.asarray(quad.B_m(xi, eta), None)` | R2 |
| `__qm6_membrane` | 79 | `Bu = np.asarray(quad.B_m(xi, eta), float)` | `Bu = np.asarray(quad.B_m(xi, eta), )` | R2 |
| `__qm6_membrane` | 92 | `dJ = np.linalg.det(np.asarray(quad.J(xi, eta), float))` | `dJ = np.linalg.det(np.asarray(quad.J(xi, eta), None))` | R2 |
| `__qm6_membrane` | 94 | `dJ = np.linalg.det(np.asarray(quad.J(xi, eta), float))` | `dJ = np.linalg.det(np.asarray(quad.J(xi, eta), ))` | R2 |
| `__qm6_membrane` | 120 | `return np.asarray(quad.B_m(xi, eta), float) - B_alpha(xi, eta) @ G` | `return np.asarray(quad.B_m(xi, eta), None) - B_alpha(xi, eta) @ G` | R2 |
| `__qm6_membrane` | 122 | `return np.asarray(quad.B_m(xi, eta), float) - B_alpha(xi, eta) @ G` | `return np.asarray(quad.B_m(xi, eta), ) - B_alpha(xi, eta) @ G` | R2 |
| `_shell_local_axes` | 25 | `if np.linalg.norm(np.cross(e3, Z)) < VERTICAL_TOL:` | `if np.linalg.norm(np.cross(e3, Z)) <= VERTICAL_TOL:` | R57 |
| `_shell_local_axes` | 29 | `e2 = np.array([0.0, 1.0, 0.0])` | `e2 = np.array([0.0, 2.0, 0.0])` | R58 |

## `design/ec3.py` (ROADMAP 3.3a to 3.3c, 2026-12-20)

Run with `mutmut run "rafistruct.design.ec3*"` (same configuration as above).

| Step | Mutants | Killed, first run | Survivors after the gap tests | Killed now |
|---|---|---|---|---|
| 3.3a (classification, cross-section resistance) | 1298 (1270 in the first run) | 802 (63.1%) | 100 | 92.3% |
| 3.3b (whole file with member buckling) | 2265 (2296 in the first run) | 1907 (83.1%) | 110 | 95.1% |
| 3.3c (whole file with member interaction) | 2922 (2933 in the first run) | 2734 (93.2%) | 131 | 95.5% |

3.3a: the first run showed that every test used gamma_M0 = 1.0 and eta = 1.0, so swapping a division by
gamma_M0 for a multiplication, or dropping eta, changed nothing; that the Table 5.2 limits were only
tested away from their boundaries; and that the high-shear branches (6.2.8) had no reference yet.
`tests/test_design_ec3_gaps.py` (26 tests) covers: gamma_M0 = 1.1 on every resistance
(the published values / 1.1); each Table 5.2 limit evaluated just below and just above the printed
value (flange 9/10/14 eps; web 33/38/42 eps; 396 and 456 eps/(13 alpha - 1); 36 and 41.5 eps/alpha;
42 eps/(0.67 + 0.33 psi); 62 eps (1 - psi) sqrt(-psi)); eta in the shear areas and in 6.2.6(6); the
records each check carries for the design report (combination, station, fy, gamma_M0, intermediate
values); scanning past a station with NEd >= Npl,Rd; and the 6.2.8 resistances against published values
(`verification/reference/ec3_high_shear.json`, also with gamma_M0 = 1.1).

3.3b: the first run showed that the published examples use only some rows of Tables 6.2, 6.4 and
6.5, only gamma_M1 = 1.0, and only one design combination; that no test reached the "not supported"
branches (missing E, G or I, class 4, no buckling curve) or the limits of 6.3.1.2(4) and 6.3.2.2(4)
at their boundary; and that the C1 rules were tested only through their results.
`tests/test_design_ec3_buckling_gaps.py` (28 test functions) covers: every row and limit of Tables 6.2, 6.4
and 6.5; the upper limits of (6.49), (6.57) and (6.58); gamma_M1 = 1.1 and gamma_M0 = 1.1 on each
resistance; the skip limits NEd = 0.04 Ncr and MEd = lambda_LT,0^2 Mcr exactly, lambda <= 0.2 and
lambda_LT <= lambda_LT,0 on their own; each "not supported" record with its reason, combination,
station and values; Iw from SN003b Eq. (4); every C1 path with its note (given, SN003b table, two
stations, larger moment at either end, intermediate restraints, non-linear, noise, stations not
starting at x = 0); several combinations, each branch followed by a governing one; and the noise
thresholds. Three published-value simplifications came out of the run: kc of Table 6.6 has no
separate psi = 1 branch (the formula gives 1.0), C1 interpolation uses `numpy.interp`, and the
unused warping factor kw was removed from the SN003b formula (kw = 1).

3.3c: the first run showed that the published examples reach the k factors below their upper
bounds only, use gamma_M1 = 1.0, never give a diagram that does not fit Table B.3 or a member not
braced against sway with Cm above 0.9, and that the notes, the values recorded and the "not
supported" records of the interaction were not checked. `tests/test_design_ec3_interaction_gaps.py`
(7 tests) covers: each Annex B expression below and above its upper bound, class 2 in the class 1-2
rows, every Table B.3 note, positions not starting at x = 0, alpha_h = Mh / Ms, gamma_M1 = 1.1, the
values recorded (lambda, n, NRk, the ratio built from them), chi = 1 when 6.3.1.2(4) applies, the
station of the record and each "not supported" record. Two branches were removed as unreachable:
chi_LT is never unknown once the class passes (lateral-torsional buckling is refused only for class
4, which the interaction refuses first), and the two flexural modes are always refused together.

### Reasons (`ec3.py`)

| Code | Mutants | Reason |
|---|---|---|
| E1 | 46 | Text only: the wording of a reason or clause string, or a key of the `values` dictionary written in other letters. The tests check the clause numbers and the key values that the report uses. |
| E2 | 18 | `<=` / `<` or `>` / `>=` at a single boundary value (Table 5.2 limits, alpha = 0.5 where both formulas give 72 eps, 6.2.6(6), the noise thresholds, lambda = 0.2 of 6.3.1.2(4), lambda_LT = lambda_LT,0 of 6.3.2.2(4), the 1e-6 linearity tolerance of the moment diagram); no published value lies exactly on the boundary. |
| E3 | 19 | A comparison with 0 changed to a comparison with 1 (N, M, V in N or N mm, a dimension in mm): forces below 1 N or 1 N mm, or a plate thinner than 1 mm, do not occur in a design model. |
| E4 | 3 | Checks of `h > 2 tf` and `b > tw` in the input validation: both are implied by the flat widths c > 0 that are checked in the same line, so changing them cannot let an inconsistent section through. |
| E5 | 13 | The 6.2.9.1(4) criteria (6.33)-(6.35). For a doubly symmetric I-section hw tw < A - 2 b tf, so (6.34) NEd <= 0.5 hw tw fy holds only where (1 - n)/(1 - 0.5 a) >= 1, and the cap MN,y,Rd <= Mpl,y,Rd of (6.36) already gives Mpl,y,Rd; likewise (6.35) NEd <= hw tw fy implies n <= a of (6.37). The criteria never change a result (they are kept because they are the code's text). |
| E6 | 6 | rho computed (or given another value) when the shear is low, and the initial value of the reduced moments: neither is read in that branch. |
| E7 | 2 | Default of the missing root radius: `None or 0.0` and `0.0 or 0.0` are both 0. |
| E8 | 18 | Equivalent in that call: the minor-axis-bending flag of `classify` once the flange is already compressed (by NEd or by major axis bending), its area argument when there is no major axis bending (only the web stress ratio psi reads it), the order of two end moments of equal size (psi = +1 or -1 either way), and an axial force below the noise threshold replaced by 1 N of tension (it changes neither the most compressed station nor the class). Also (3.3c): the float conversion of the moment and position arrays (the arithmetic converts them anyway), end moments of equal size in Table B.3 (alpha_s changes sign with psi = -1, and the rows give the same Cm), the name of the design field in the sway note when the axis is braced (not read), and the initial value of the buckling factors when there is no compression (not read). |
| E9 | 6 | Neighbouring rows of Annex B agree at their boundary: Table B.3 at abs(Ms) = abs(Mh) (alpha_s = alpha_h = +-1), at alpha_s = 0 and psi = 0 (all rows give 0.4 or the same value) and at alpha_h = 0 or psi = 0 in alpha_h (1 + 2 psi); Table B.2 kzy at lambda_z = 0.4. Checked in `test_cm_table_b3_continuity` and `test_k_factors_continuity`. |

### Surviving mutants (`ec3.py`)

| Function | Mutant | Original | Mutated | Reason |
|---|---|---|---|---|
| `classify` | 6 | `flange_compressed = n_comp > 0.0 or bending_major or bending_minor` | `flange_compressed = n_comp >= 0.0 or bending_major or bending_minor` | E2 |
| `classify` | 7 | `flange_compressed = n_comp > 0.0 or bending_major or bending_minor` | `flange_compressed = n_comp > 1.0 or bending_major or bending_minor` | E3 |
| `classify_flange` | 11 | `if ct <= k * eps:` | `if ct < k * eps:` | E2 |
| `classify_web` | 20 | `if alpha > 0.5:` | `if alpha >= 0.5:` | E2 |
| `classify_web` | 81 | `if ct <= lim:` | `if ct < lim:` | E2 |
| `cm_table_b3` | 10 | `x = np.asarray(x, dtype=float)` | `x = np.asarray(x, )` | E8 |
| `cm_table_b3` | 140 | `f = a * (1.0 + 2.0 * psi) if (a < 0.0 and psi < 0.0) else a` | `f = a * (1.0 + 2.0 * psi) if (a <= 0.0 and psi < 0.0) else a` | E9 |
| `cm_table_b3` | 142 | `f = a * (1.0 + 2.0 * psi) if (a < 0.0 and psi < 0.0) else a` | `f = a * (1.0 + 2.0 * psi) if (a < 0.0 and psi <= 0.0) else a` | E9 |
| `cm_table_b3` | 3 | `m = np.asarray(m, dtype=float)` | `m = np.asarray(m, dtype=None)` | E8 |
| `cm_table_b3` | 5 | `m = np.asarray(m, dtype=float)` | `m = np.asarray(m, )` | E8 |
| `cm_table_b3` | 50 | `mh, other = (m0, m1) if abs(m0) >= abs(m1) else (m1, m0)` | `mh, other = (m0, m1) if abs(m0) > abs(m1) else (m1, m0)` | E8 |
| `cm_table_b3` | 63 | `if np.max(np.abs(dev)) <= tol:` | `if np.max(np.abs(dev)) < tol:` | E2 |
| `cm_table_b3` | 68 | `if np.max(dev) > tol and np.min(dev) < -tol:` | `if np.max(dev) >= tol and np.min(dev) < -tol:` | E2 |
| `cm_table_b3` | 70 | `if np.max(dev) > tol and np.min(dev) < -tol:` | `if np.max(dev) > tol and np.min(dev) <= -tol:` | E2 |
| `cm_table_b3` | 8 | `x = np.asarray(x, dtype=float)` | `x = np.asarray(x, dtype=None)` | E8 |
| `cm_table_b3` | 81 | `if abs(ms) <= abs(mh):` | `if abs(ms) < abs(mh):` | E9 |
| `cm_table_b3` | 86 | `if a >= 0.0:` | `if a > 0.0:` | E9 |
| `cm_table_b3` | 93 | `elif psi >= 0.0:` | `elif psi > 0.0:` | E9 |
| `k_factors` | 86 | `if cls <= 2 and lam_z < 0.4:` | `if cls <= 2 and lam_z <= 0.4:` | E9 |
| `EC3._buckling_in_compression` | 11 | `c = classify(g, fy, A, NEd, False, False) # class under compression alone` | `c = classify(g, fy, A, NEd, None, False) # class under compression alone` | E8 |
| `EC3._buckling_in_compression` | 12 | `c = classify(g, fy, A, NEd, False, False) # class under compression alone` | `c = classify(g, fy, A, NEd, False, None) # class under compression alone` | E8 |
| `EC3._buckling_in_compression` | 134 | `if lam <= 0.2 or NEd <= 0.04 * Ncr:` | `if lam < 0.2 or NEd <= 0.04 * Ncr:` | E2 |
| `EC3._buckling_in_compression` | 20 | `c = classify(g, fy, A, NEd, False, False) # class under compression alone` | `c = classify(g, fy, A, NEd, False, True) # class under compression alone` | E8 |
| `EC3._buckling_in_compression` | 9 | `c = classify(g, fy, A, NEd, False, False) # class under compression alone` | `c = classify(g, fy, None, NEd, False, False) # class under compression alone` | E8 |
| `EC3._c1` | 36 | `abs(st["M3"] - (m0 + (m1 - m0) * (st.x - x0) / (x1 - x0))) <= 1e-6 * peak` | `abs(st["M3"] - (m0 + (m1 - m0) * (st.x - x0) / (x1 - x0))) < 1e-6 * peak` | E2 |
| `EC3._c1` | 43 | `big, small = (m0, m1) if abs(m0) >= abs(m1) else (m1, m0)` | `big, small = (m0, m1) if abs(m0) > abs(m1) else (m1, m0)` | E8 |
| `EC3._cm` | 17 | `if not braced and cm < 0.9:` | `if not braced and cm <= 0.9:` | E2 |
| `EC3._inputs` | 101 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 1.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | E3 |
| `EC3._inputs` | 103 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 1.0 and g.c_flange > 0.0):` | E3 |
| `EC3._inputs` | 105 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 1.0):` | E3 |
| `EC3._inputs` | 21 | `if fy is None or not fy > 0.0:` | `if fy is None or not fy > 1.0:` | E3 |
| `EC3._inputs` | 26 | `"fy; EN 1993-1-1 checks need it")` | `"XXfy; EN 1993-1-1 checks need itXX")` | E1 |
| `EC3._inputs` | 27 | `"fy; EN 1993-1-1 checks need it")` | `"fy; en 1993-1-1 checks need it")` | E1 |
| `EC3._inputs` | 28 | `"fy; EN 1993-1-1 checks need it")` | `"FY; EN 1993-1-1 CHECKS NEED IT")` | E1 |
| `EC3._inputs` | 78 | `d.get("root_radius", 0.0) or 0.0)` | `d.get("root_radius", None) or 0.0)` | E7 |
| `EC3._inputs` | 80 | `d.get("root_radius", 0.0) or 0.0)` | `d.get("root_radius", ) or 0.0)` | E7 |
| `EC3._inputs` | 94 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h >= 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | E4 |
| `EC3._inputs` | 96 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 3 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | E4 |
| `EC3._inputs` | 98 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 2 * g.tf > 1.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | E3 |
| `EC3._inputs` | 99 | `if not (g.h > 2 * g.tf > 0.0 and g.b > g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | `if not (g.h > 2 * g.tf > 0.0 and g.b >= g.tw > 0.0 and g.c_web > 0.0 and g.c_flange > 0.0):` | E4 |
| `EC3._interaction` | 105 | `cmlt, note_lt = self._cm([st["M3"] for st in sts], xs, d.l_ltb, True, "")` | `cmlt, note_lt = self._cm([st["M3"] for st in sts], xs, d.l_ltb, True, None)` | E8 |
| `EC3._interaction` | 114 | `cmlt, note_lt = self._cm([st["M3"] for st in sts], xs, d.l_ltb, True, "")` | `cmlt, note_lt = self._cm([st["M3"] for st in sts], xs, d.l_ltb, True, "XXXX")` | E8 |
| `EC3._interaction` | 31 | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] > 0.0).cls` | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, None).cls` | E8 |
| `EC3._interaction` | 41 | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] > 0.0).cls` | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] >= 0.0).cls` | E8 |
| `EC3._interaction` | 42 | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] > 0.0).cls` | `cls = max(classify(g, fy, A, -N[k], My[k] > 0.0, Mz[k] > 1.0).cls` | E3 |
| `EC3._ltb` | 101 | `if lam <= self.lambda_LT0 or MEd <= self.lambda_LT0 ** 2 * Mcr:` | `if lam < self.lambda_LT0 or MEd <= self.lambda_LT0 ** 2 * Mcr:` | E2 |
| `EC3._ltb` | 16 | `c = classify(g, fy, A, -N[k_m], True, False)` | `c = classify(g, fy, A, -N[k_m], True, None)` | E8 |
| `EC3._ltb` | 25 | `c = classify(g, fy, A, -N[k_m], True, False)` | `c = classify(g, fy, A, -N[k_m], True, True)` | E8 |
| `EC3._member_checks` | 110 | `N = [st["P"] if abs(st["P"]) > ZERO * Npl0 else 0.0 for st in sts]` | `N = [st["P"] if abs(st["P"]) > ZERO * Npl0 else 1.0 for st in sts]` | E8 |
| `EC3._member_checks` | 244 | `buckling = {}` | `buckling = None` | E8 |
| `EC3.check_member` | 142 | `N = 0.0 if abs(P) <= ZERO * Npl else P` | `N = 0.0 if abs(P) < ZERO * Npl else P` | E2 |
| `EC3.check_member` | 149 | `My = 0.0 if abs(M3) <= ZERO * Mpl_y else abs(M3)` | `My = 0.0 if abs(M3) < ZERO * Mpl_y else abs(M3)` | E2 |
| `EC3.check_member` | 157 | `Mz = 0.0 if abs(M2) <= ZERO * Mpl_z else abs(M2)` | `Mz = 0.0 if abs(M2) < ZERO * Mpl_z else abs(M2)` | E2 |
| `EC3.check_member` | 164 | `if abs(T) > 1e-6 * T_ref:` | `if abs(T) >= 1e-6 * T_ref:` | E2 |
| `EC3.check_member` | 17 | `"(only doubly symmetric I/H sections with their dimensions, shape 'I')")]` | `"XX(only doubly symmetric I/H sections with their dimensions, shape 'I')XX")]` | E1 |
| `EC3.check_member` | 179 | `"torsion (T != 0) is not supported by the EC3 checks", **kw))` | `"XXtorsion (T != 0) is not supported by the EC3 checksXX", **kw))` | E1 |
| `EC3.check_member` | 18 | `"(only doubly symmetric I/H sections with their dimensions, shape 'I')")]` | `"(only doubly symmetric i/h sections with their dimensions, shape 'i')")]` | E1 |
| `EC3.check_member` | 180 | `"torsion (T != 0) is not supported by the EC3 checks", **kw))` | `"torsion (t != 0) is not supported by the ec3 checks", **kw))` | E1 |
| `EC3.check_member` | 19 | `"(only doubly symmetric I/H sections with their dimensions, shape 'I')")]` | `"(ONLY DOUBLY SYMMETRIC I/H SECTIONS WITH THEIR DIMENSIONS, SHAPE 'I')")]` | E1 |
| `EC3.check_member` | 197 | `c = classify(g, fy, A, -N, My > 0.0, Mz > 0.0)` | `c = classify(g, fy, A, -N, My > 1.0, Mz > 0.0)` | E3 |
| `EC3.check_member` | 198 | `c = classify(g, fy, A, -N, My > 0.0, Mz > 0.0)` | `c = classify(g, fy, A, -N, My > 0.0, Mz >= 0.0)` | E3 |
| `EC3.check_member` | 199 | `c = classify(g, fy, A, -N, My > 0.0, Mz > 0.0)` | `c = classify(g, fy, A, -N, My > 0.0, Mz > 1.0)` | E3 |
| `EC3.check_member` | 211 | `"c/t above the class 3 limit); effective properties to EN 1993-1-5 are not "` | `"c/t above the class 3 limit); effective properties to en 1993-1-5 are not "` | E1 |
| `EC3.check_member` | 213 | `"supported")` | `"XXsupportedXX")` | E1 |
| `EC3.check_member` | 214 | `"supported")` | `"SUPPORTED")` | E1 |
| `EC3.check_member` | 216 | `if N > 0.0:` | `if N > 1.0:` | E3 |
| `EC3.check_member` | 273 | `keep(CheckResult("compression", "6.2.4(2) (6.10)", -N / Npl, -N, Npl,` | `keep(CheckResult("compression", "XX6.2.4(2) (6.10)XX", -N / Npl, -N, Npl,` | E1 |
| `EC3.check_member` | 293 | `"shear V2", "6.2.6(6) (6.22)",` | `"shear V2", "XX6.2.6(6) (6.22)XX",` | E1 |
| `EC3.check_member` | 298 | `"buckling of the web (EN 1993-1-5 section 5) is not supported", **kw))` | `"XXbuckling of the web (EN 1993-1-5 section 5) is not supportedXX", **kw))` | E1 |
| `EC3.check_member` | 299 | `"buckling of the web (EN 1993-1-5 section 5) is not supported", **kw))` | `"buckling of the web (en 1993-1-5 section 5) is not supported", **kw))` | E1 |
| `EC3.check_member` | 300 | `"buckling of the web (EN 1993-1-5 section 5) is not supported", **kw))` | `"BUCKLING OF THE WEB (EN 1993-1-5 SECTION 5) IS NOT SUPPORTED", **kw))` | E1 |
| `EC3.check_member` | 320 | `keep(CheckResult("shear V2", "6.2.6(1) (6.17), (6.18); Av 6.2.6(3)"` | `keep(CheckResult("shear V2", "6.2.6(1) (6.17), (6.18); av 6.2.6(3)"` | E1 |
| `EC3.check_member` | 321 | `keep(CheckResult("shear V2", "6.2.6(1) (6.17), (6.18); Av 6.2.6(3)"` | `keep(CheckResult("shear V2", "6.2.6(1) (6.17), (6.18); AV 6.2.6(3)"` | E1 |
| `EC3.check_member` | 357 | `keep(CheckResult("shear V3", "6.2.6(1) (6.17), (6.18); Av 6.2.6(3)f", Vy / Vpl3, Vy,` | `keep(CheckResult("shear V3", "6.2.6(1) (6.17), (6.18); av 6.2.6(3)f", Vy / Vpl3, Vy,` | E1 |
| `EC3.check_member` | 366 | `high_z = Vz > 0.5 * Vpl2 and not web_shear_buckling` | `high_z = Vz >= 0.5 * Vpl2 and not web_shear_buckling` | E2 |
| `EC3.check_member` | 371 | `high_y = Vy > 0.5 * Vpl3` | `high_y = Vy >= 0.5 * Vpl3` | E2 |
| `EC3.check_member` | 376 | `rho_z = (2.0 * Vz / Vpl2 - 1.0) ** 2 if high_z else 0.0 # 6.2.8(4)` | `rho_z = (2.0 * Vz / Vpl2 - 1.0) ** 2 if (high_z) or True else 0.0 # 6.2.8(4)` | E6 |
| `EC3.check_member` | 384 | `rho_z = (2.0 * Vz / Vpl2 - 1.0) ** 2 if high_z else 0.0 # 6.2.8(4)` | `rho_z = (2.0 * Vz / Vpl2 - 1.0) ** 2 if high_z else 1.0 # 6.2.8(4)` | E6 |
| `EC3.check_member` | 387 | `rho_y = (2.0 * Vy / Vpl3 - 1.0) ** 2 if high_y else 0.0` | `rho_y = (2.0 * Vy / Vpl3 - 1.0) ** 2 if (high_y) or True else 0.0` | E6 |
| `EC3.check_member` | 395 | `rho_y = (2.0 * Vy / Vpl3 - 1.0) ** 2 if high_y else 0.0` | `rho_y = (2.0 * Vy / Vpl3 - 1.0) ** 2 if high_y else 1.0` | E6 |
| `EC3.check_member` | 396 | `My_c: Optional[float] = None` | `My_c: Optional[float] = ""` | E6 |
| `EC3.check_member` | 397 | `Mz_c: Optional[float] = None` | `Mz_c: Optional[float] = ""` | E6 |
| `EC3.check_member` | 441 | `if web_shear_buckling and Vz > 0.0 and My > 0.0:` | `if web_shear_buckling and Vz > 1.0 and My > 0.0:` | E3 |
| `EC3.check_member` | 443 | `if web_shear_buckling and Vz > 0.0 and My > 0.0:` | `if web_shear_buckling and Vz > 0.0 and My > 1.0:` | E3 |
| `EC3.check_member` | 456 | `"bending M3", "6.2.8", "bending with shear when the web is prone to shear "` | `"bending M3", "6.2.8", "XXbending with shear when the web is prone to shear XX"` | E1 |
| `EC3.check_member` | 457 | `"bending M3", "6.2.8", "bending with shear when the web is prone to shear "` | `"bending M3", "6.2.8", "BENDING WITH SHEAR WHEN THE WEB IS PRONE TO SHEAR "` | E1 |
| `EC3.check_member` | 458 | `"buckling (6.2.6(6)) is not supported", **kw))` | `"XXbuckling (6.2.6(6)) is not supportedXX", **kw))` | E1 |
| `EC3.check_member` | 459 | `"buckling (6.2.6(6)) is not supported", **kw))` | `"BUCKLING (6.2.6(6)) IS NOT SUPPORTED", **kw))` | E1 |
| `EC3.check_member` | 474 | `"bending M3", "6.2.8(3)", "major axis bending of a class 3 section with "` | `"bending M3", "6.2.8(3)", "XXmajor axis bending of a class 3 section with XX"` | E1 |
| `EC3.check_member` | 475 | `"bending M3", "6.2.8(3)", "major axis bending of a class 3 section with "` | `"bending M3", "6.2.8(3)", "MAJOR AXIS BENDING OF A CLASS 3 SECTION WITH "` | E1 |
| `EC3.check_member` | 476 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"XXVEd > 0.5 Vpl,Rd is not supportedXX", **kw))` | E1 |
| `EC3.check_member` | 477 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"ved > 0.5 vpl,rd is not supported", **kw))` | E1 |
| `EC3.check_member` | 478 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"VED > 0.5 VPL,RD IS NOT SUPPORTED", **kw))` | E1 |
| `EC3.check_member` | 514 | `keep(CheckResult("bending M3", "6.2.8(5) (6.30), VEd > 0.5 Vpl,Rd (6.2.8(2))",` | `keep(CheckResult("bending M3", "6.2.8(5) (6.30), ved > 0.5 vpl,rd (6.2.8(2))",` | E1 |
| `EC3.check_member` | 515 | `keep(CheckResult("bending M3", "6.2.8(5) (6.30), VEd > 0.5 Vpl,Rd (6.2.8(2))",` | `keep(CheckResult("bending M3", "6.2.8(5) (6.30), VED > 0.5 VPL,RD (6.2.8(2))",` | E1 |
| `EC3.check_member` | 578 | `"bending M2", "6.2.8(3)", "minor axis bending of a class 3 section with "` | `"bending M2", "6.2.8(3)", "XXminor axis bending of a class 3 section with XX"` | E1 |
| `EC3.check_member` | 580 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"XXVEd > 0.5 Vpl,Rd is not supportedXX", **kw))` | E1 |
| `EC3.check_member` | 581 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"ved > 0.5 vpl,rd is not supported", **kw))` | E1 |
| `EC3.check_member` | 582 | `"VEd > 0.5 Vpl,Rd is not supported", **kw))` | `"VED > 0.5 VPL,RD IS NOT SUPPORTED", **kw))` | E1 |
| `EC3.check_member` | 664 | `if N != 0.0 and (My > 0.0 or Mz > 0.0):` | `if N != 0.0 and (My > 1.0 or Mz > 0.0):` | E3 |
| `EC3.check_member` | 666 | `if N != 0.0 and (My > 0.0 or Mz > 0.0):` | `if N != 0.0 and (My > 0.0 or Mz > 1.0):` | E3 |
| `EC3.check_member` | 685 | `elif high_z or high_y or (web_shear_buckling and Vz > 0.0):` | `elif high_z or high_y or (web_shear_buckling and Vz > 1.0):` | E3 |
| `EC3.check_member` | 695 | `name, "6.2.10", "bending, shear and axial force with VEd > 0.5 Vpl,Rd "` | `name, "6.2.10", "XXbending, shear and axial force with VEd > 0.5 Vpl,Rd XX"` | E1 |
| `EC3.check_member` | 696 | `name, "6.2.10", "bending, shear and axial force with VEd > 0.5 Vpl,Rd "` | `name, "6.2.10", "bending, shear and axial force with ved > 0.5 vpl,rd "` | E1 |
| `EC3.check_member` | 697 | `name, "6.2.10", "bending, shear and axial force with VEd > 0.5 Vpl,Rd "` | `name, "6.2.10", "BENDING, SHEAR AND AXIAL FORCE WITH VED > 0.5 VPL,RD "` | E1 |
| `EC3.check_member` | 698 | `"(6.2.10(3)) is not supported", **kw))` | `"XX(6.2.10(3)) is not supportedXX", **kw))` | E1 |
| `EC3.check_member` | 699 | `"(6.2.10(3)) is not supported", **kw))` | `"(6.2.10(3)) IS NOT SUPPORTED", **kw))` | E1 |
| `EC3.check_member` | 781 | `keep(CheckResult(name, "6.2.1(7) (6.2), NEd >= Npl,Rd", r, None, None,` | `keep(CheckResult(name, "6.2.1(7) (6.2), ned >= npl,rd", r, None, None,` | E1 |
| `EC3.check_member` | 782 | `keep(CheckResult(name, "6.2.1(7) (6.2), NEd >= Npl,Rd", r, None, None,` | `keep(CheckResult(name, "6.2.1(7) (6.2), NED >= NPL,RD", r, None, None,` | E1 |
| `EC3.check_member` | 786 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) < 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | E5 |
| `EC3.check_member` | 787 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 / Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | E5 |
| `EC3.check_member` | 790 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 * Npl and abs(N) < 0.5 * g.hw * g.tw * fy / gm0:` | E5 |
| `EC3.check_member` | 791 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy * gm0:` | E5 |
| `EC3.check_member` | 792 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw / fy / gm0:` | E5 |
| `EC3.check_member` | 793 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw / g.tw * fy / gm0:` | E5 |
| `EC3.check_member` | 794 | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 * g.hw * g.tw * fy / gm0:` | `if abs(N) <= 0.25 * Npl and abs(N) <= 0.5 / g.hw * g.tw * fy / gm0:` | E5 |
| `EC3.check_member` | 810 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) <= g.hw * g.tw * fy / gm0 and n <= a:` | E5 |
| `EC3.check_member` | 812 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) < g.hw * g.tw * fy / gm0 or n <= a:` | E5 |
| `EC3.check_member` | 813 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) <= g.hw * g.tw * fy * gm0 or n <= a:` | E5 |
| `EC3.check_member` | 814 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) <= g.hw * g.tw / fy / gm0 or n <= a:` | E5 |
| `EC3.check_member` | 815 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) <= g.hw / g.tw * fy / gm0 or n <= a:` | E5 |
| `EC3.check_member` | 816 | `if abs(N) <= g.hw * g.tw * fy / gm0 or n <= a:` | `if abs(N) <= g.hw * g.tw * fy / gm0 or n < a:` | E5 |
| `EC3.check_member` | 834 | `if My > 0.0 and Mz > 0.0:` | `if My > 1.0 and Mz > 0.0:` | E3 |
| `EC3.check_member` | 836 | `if My > 0.0 and Mz > 0.0:` | `if My > 0.0 and Mz > 1.0:` | E3 |
| `EC3.check_member` | 86 | `web_shear_buckling = g.hw / g.tw > 72.0 * eps / eta # 6.2.6(6) (6.22)` | `web_shear_buckling = g.hw / g.tw >= 72.0 * eps / eta # 6.2.6(6) (6.22)` | E2 |
| `EC3.check_member` | 871 | `elif My > 0.0:` | `elif My > 1.0:` | E3 |
| `EC3.check_member` | 904 | `keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,z,Rd (6.37)/(6.38)",` | `keep(CheckResult(name, "XX6.2.9.1(2) (6.31), MN,z,Rd (6.37)/(6.38)XX",` | E1 |
| `EC3.check_member` | 905 | `keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,z,Rd (6.37)/(6.38)",` | `keep(CheckResult(name, "6.2.9.1(2) (6.31), mn,z,rd (6.37)/(6.38)",` | E1 |
| `EC3.check_member` | 906 | `keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,z,Rd (6.37)/(6.38)",` | `keep(CheckResult(name, "6.2.9.1(2) (6.31), MN,Z,RD (6.37)/(6.38)",` | E1 |
| `EC3.check_member` | 917 | `order = ["section", "torsion", "tension", "compression", "shear V2", "shear V3",` | `order = ["XXsectionXX", "torsion", "tension", "compression", "shear V2", "shear V3",` | E1 |
| `EC3.check_member` | 918 | `order = ["section", "torsion", "tension", "compression", "shear V2", "shear V3",` | `order = ["SECTION", "torsion", "tension", "compression", "shear V2", "shear V3",` | E1 |

## `design/report.py` (ROADMAP 3.9, 2026-12-22)

628 mutants, 98.4% killed (`tests/test_design_report.py`). The 10 survivors only change the letter case of
HTML markup (`</table>` into `</TABLE>`, the name of a CSS class, the viewport tag): the text and the
structure of the page are the same, only the look of one table could change. The same run repeated `results.py`
(162 mutants), `framework.py` (303) and `units.py` (181) with the fields and functions added for the report:
the only survivors are those already listed above.

## `design/torsion.py` and the torsion functions of `design/ec3.py` (ROADMAP 3.3d, 2026-12-23)

1,188 mutants (`torsion.py`, `EC3._bending_torsion`, `EC3._section_load_ratio`), 1,088 killed (91.6%). The
first runs led to tests for the partial factor, the direction of a frame, unsymmetric warping conditions, a
linear torque, an axial force, an envelope factor and a torsion release. The 100 survivors were reviewed: texts of
messages and clauses; equivalent changes (a sign factor doubled where only its sign is used, `<` for `<=`, the
type of an array of floats, one more bisection step); the text of the "several frames" case; and the flat
part of (6.36), whose limit coincides with the cap of the formula for these sections. The lines of
`EC3.check_member` changed in this step were not mutated again.

## Bending about both axes without axial force (ROADMAP 3.3f, 2026-12-23)

929 mutants of the changed functions `EC3._member_checks`, `EC3._interaction` and `AISC360_22._interaction`: 870
killed (93.6%). The first run killed only 187 of the 268 mutants of `AISC360_22._interaction`; the tests added after it
(noise, one moment with axial force, several combinations, the smallest Mcx over the unbraced segments, reasons)
raised this to 228. One of these was checked by applying the mutant by hand. The 59 survivors change texts and
names of recorded values, compare `<` for `<=` or 1 N mm for 0, or change chi, which is multiplied by NEd = 0.
The changed lines of `EC3.check_member` were not mutated.

## Member buckling with torsion (ROADMAP 3.3e, 2026-12-23)

1,059 mutants of `EC3._buckling_torsion`, `_ltb`, `_member_checks`, `_torque_noise` and
`TorsionLine.largest_bimoment`: 1,016 killed (95.9%). The first run left 115; the tests added after it cover the
records, the refused flexural buckling, the class of the section, Cmz with compression, My above Mcr and class
2 (the last one checked by applying the mutant by hand). The 43 survivors are texts, `<` for `<=`, 1 N mm for 0, and
arguments that cannot change a result.

## Torsion to AISC 360-22 (ROADMAP 3.4d, 2026-12-23)

406 mutants of `AISC360_22._torsion`: 384 killed (94.6%). The first run left 62; the tests added after it cover the
records, several combinations, refused stations and numerical noise. The 22 survivors are texts, `<` for `<=`, 1 N mm or
1 N for 0, a `break` where every later station is refused too, and the limit for a moment that is zero. The changed
lines of `AISC360_22.check_member` were not mutated.
