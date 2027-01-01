# Results of OpenSees

One file per model of `verification/opensees_benchmark.py` (317 models, 499,307 rows). `tests/test_vs_opensees.py` compares RafiStruct with them, so the
comparison runs on any computer, without OpenSees. Program: OpenSeesPy 3.8.0 on Linux, 2026-12-29. Units kN, m.

```
pip install -e ".[verify]"                                 # OpenSeesPy, only to run it again
python verification/opensees_benchmark.py                  # compare with the stored results
python verification/opensees_benchmark.py --run D B        # run OpenSees again for the groups D and B
```

OpenSeesPy is free for research, education and internal use; it is not part of RafiStruct and is not shipped with it. Do not edit the files by hand.
A file keeps a fingerprint of its model: when the model changes, the test fails until OpenSees has run again.

Layout: `displ` rows `[joint, case, U1..R3]`; `force` rows `[frame, x, case, P, V2, V3, T, M2, M3, 1 or 0]` (1: just after x, 0: just before);
`shell` rows `[shell, "center", case, F11, F22, F12, M11, M22, M12, V13, V23]`; for vibration also periods, mass ratios and masses.

## What OpenSees does

`verification/opensees_model.py` builds each model in OpenSees from its definition. It uses neither the stiffness matrices nor the load vectors nor the
solver of RafiStruct. From RafiStruct come the model data, the directions of the local axes, the convention that line and area springs act at the joints, and
for vibration the masses of the joints and the values of the spectrum (both have tests of their own).

| Groups | Elements of OpenSees |
|---|---|
| F, X, B, D frames | `elasticTimoshenkoBeam`, divided at loads, stations and rigid zones; releases, links, rigid floors by `equationConstraint` with Lagrange multipliers |
| S, X, W, D shells | `ShellDKGQ` (Thin), `ShellMITC4` (Thick), same mesh as RafiStruct; surface pressure with joint patterns as joint loads |
| C joint constraints of every type (`verification/constraint_models.py`) | the kinematic equations of each constraint, `equationConstraint` |
| T members whose section varies (`verification/taper_models.py`) | `forceBeamColumn` with the section at five Gauss points, 240 parts per member |
| P, N-PD1 P-Delta | `forceBeamColumn` with shear flexibility, transformation `PDelta`, 16 elements per member |
| N gap, hook, multilinear, tension only | `zeroLength` or `truss` with `ElasticMultiLinear` |
| L large displacements | `forceBeamColumn`, transformation `Corotational`, same mesh |
| D, B-earthquake | modes from the flexibility matrix that OpenSees gives; member forces under the inertia forces of each mode; CQC and SRSS outside RafiStruct |

## Round-off

Where the exact values of a load case are zero, both programs give only noise, and the noise differs between computers. Such a case counts as equal when
its values are below 1e-9 of the largest value of that kind in the model, in both programs. A warning tells it when the noise is above the limit of 1e-6.
Example: the shell shear of the raft X-SP2_THIN under its own weight, 1e-11 kN/m in OpenSees and 4e-10 kN/m in RafiStruct on Windows; 391 kN/m under live load.

## Differences above 1e-6 (`levels.json`) and their causes

- **Walls and slabs with columns** (S wall and frame_slab models, S2, S3, SP2, JP1, W, D3): both programs add an own membrane element with a rotation about the normal
  (drilling), and the two are not the same. The difference goes away with the mesh: wall W, displacements 1.5% with 4 x 6 elements and 0.16% with 32 x 48 (Thin),
  3.9% and 0.19% (Thick). The membrane forces next to a fixed corner do not converge in either program, because the exact stress there has no limit.
  On the coarse walls of group S they differ by up to 38%, at the edges of the tank and the basement wall JP1 by up to 8%, in the raft SP2 by 11%
  of its small membrane forces.
- **Sections that vary** (T): 1e-5 in linear cases, from the parts of the member in OpenSees; P-Delta 0.05%, from one element per member in RafiStruct.
- **P-Delta** (P, N-PD1): RafiStruct has one element per member, OpenSees sixteen. Largest: 0.7% for a cantilever at half its critical load, else below 0.2%.
- **Large displacements** (L): displacements 0.3%, moments 0.2%, from the mesh of 4 and 8 elements; four times finer they are 0.02% and 0.005%. The split of the
  force into P and V differs by 14% because RafiStruct takes the axes of the turned end and OpenSees those of the chord; it halves with each halving of the mesh.
- F065, F155: 1.8e-6 and 1.04e-6, round-off of the two solutions.

The rotation about the normal of a flat shell is not compared.

## Not covered by OpenSees here

Shell temperature, shell property modifiers and turned shell axes; shear centre away from the centroid; product of inertia of angles; the P-Delta moments of
links and springs; accidental eccentricity; design checks. They are compared with closed forms, statics, equivalent models or published examples in `tests/`.
