"""Build a RafiStruct model in OpenSees and return its results, for the comparison of the two programs.

OpenSeesPy (https://github.com/zhuminjie/OpenSeesPy, licence: free for research, education and internal use) is needed only here, never
by RafiStruct itself or its users: ``pip install -e ".[verify]"``. The results are stored in ``verification/reference/opensees/`` and the
tests read them, so the tests run without OpenSees.

Nothing here uses the stiffness, the load vectors or the solver of RafiStruct. From RafiStruct come only the definitions of the
input: the model data, the direction of the local axes and the convention that line and area springs act at the joints.

- Frames: ``elasticTimoshenkoBeam`` (3D, with shear deformation) or ``elasticBeamColumn`` where the section has no shear area. A member is
  divided at its stations, at every load position and at the ends of its rigid zones, so that OpenSees applies only full uniform loads.
- A load that varies along the member: its mean value as a uniform load, the rest (zero in the middle, no resultant) as the equivalent
  end forces of a Timoshenko beam, see ``_ramp``.
- Releases, rigid zones, coupled springs, links, inclined springs, rigid floors: ``equationConstraint`` with Lagrange multipliers, so
  there are no penalty stiffnesses.
- Shells: ``ShellDKGQ`` for the type Thin, ``ShellMITC4`` for the type Thick, with ``ElasticMembranePlateSection``.
"""
import copy
import math
import multiprocessing
import os

import numpy as np

import openseespy.opensees as ops

from rafistruct.element import local_axes
from rafistruct.link import link_axes
from rafistruct.model import LoadCase
from rafistruct.shell import shell_local_axes

GLOBAL = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0), "GRAVITY": (0.0, 0.0, -1.0)}


def _direction(name, R):
    """Unit vector in global axes; R: rows = local axes 1, 2, 3."""
    d = name.strip().upper()
    return np.array(R["123".index(d)] if d in ("1", "2", "3") else GLOBAL[d], float)


def _shape(xi, eta):
    return 0.25 * np.array([(1 - xi) * (1 - eta), (1 + xi) * (1 - eta), (1 + xi) * (1 + eta), (1 - xi) * (1 + eta)])


def _corner_areas(X, value=(1.0, 1.0, 1.0, 1.0)):
    """Integral of the bilinear shape function of each corner over a quadrilateral, times a quantity with these corner values; 2 x 2 Gauss points."""
    out, g = np.zeros(4), 1.0 / math.sqrt(3.0)
    for xi in (-g, g):
        for eta in (-g, g):
            dxi = 0.25 * np.array([-(1 - eta), 1 - eta, 1 + eta, -(1 + eta)]) @ X
            deta = 0.25 * np.array([-(1 - xi), -(1 + xi), 1 + xi, 1 - xi]) @ X
            out += _shape(xi, eta) * (_shape(xi, eta) @ np.asarray(value, float)) * np.linalg.norm(np.cross(dxi, deta))
    return out


def _varying(m, name, L):
    """(positions where segments meet, function x -> A, As2, As3, J, I2, I3) of a section that varies: between the ends of a segment A, As2, As3 and J
    are linear, and so are the roots of I2 and I3 of the degree that the segment gives."""
    segments = m.nonprismatic[name].segments
    left = L - sum(g.length for g in segments if not g.relative)
    share = sum(g.length for g in segments if g.relative)
    ends = np.cumsum([0.0] + [g.length / share * left if g.relative else g.length for g in segments])

    def values(x):
        k = min(max(int(np.searchsorted(ends, x)) - 1, 0), len(segments) - 1)
        g, t = segments[k], (x - ends[k]) / (ends[k + 1] - ends[k])
        a, b = m.sections[g.start], m.sections[g.end]
        return [((1.0 - t) * getattr(a, p) ** (1.0 / n) + t * getattr(b, p) ** (1.0 / n)) ** n
                for p, n in (("A", 1), ("As2", 1), ("As3", 1), ("J", 1), ("I2", g.ei22), ("I3", g.ei33))]
    return list(ends), values


def _ramp(slope, h, EI2, EI3, shear2, shear3):
    """Equivalent end forces (12, local axes) of the load slope * s, s from the middle of a part of length h.

    Fixed ends, V constant but for the load, deflection v' = rotation + V * shear (shear = 1 / GAs), relative deflection of the ends 0:
    end force q = slope (h^5 / 120 EI + h^3 / 12 GAs) / (h^3 / 12 EI + h / GAs), end moment slope h^3 / 24 - q h / 2, which are
    slope h^2 / 10 and -slope h^3 / 120 without shear deformation (beam tables: 7/20 and 3/20 w L, 1/20 and 1/30 w L^2)."""
    out = np.zeros(12)
    out[0], out[6] = -slope[0] * h ** 2 / 12.0, slope[0] * h ** 2 / 12.0
    for force, moment, k, sign, EI, shear in ((1, 5, slope[1], 1.0, EI3, shear2), (2, 4, slope[2], -1.0, EI2, shear3)):
        q = k * (h ** 5 / (120.0 * EI) + shear * h ** 3 / 12.0) / (h ** 3 / (12.0 * EI) + shear * h)
        out[force], out[force + 6] = -q, q
        out[moment] = out[moment + 6] = sign * (k * h ** 3 / 24.0 - q * h / 2.0)
    return out


def _with_initial_cases(model, case):
    """The case with the loads of the cases it continues from. All laws here are elastic, so only the sum of the loads counts."""
    lc = copy.deepcopy(model.load_cases[case])
    if lc.initial_case:
        before = _with_initial_cases(model, lc.initial_case)
        assert before.geometry == lc.geometry, case
        lc.self_weight += before.self_weight
        for k in ("nodal", "distributed", "point", "shell", "ground", "frame_temperature", "shell_temperature", "shell_pressure"):
            getattr(lc, k).extend(getattr(before, k))
    return lc


VARYING_PARTS = 240         # equal parts of a member whose section varies


class OpenSeesModel:
    """One load case of a model. After the constructor the case is solved.

    stations: relative positions between the faces of every frame where the forces are wanted. p_delta: geometric stiffness of the axial
    forces (``PDelta`` transformation), each member in ``parts`` equal parts, solved with Newton iterations.
    """

    def __init__(self, model, case, stations=(0.0, 0.25, 0.5, 0.75, 1.0), p_delta=False, parts=1):
        self.m, self.case, self.stations = model, case, stations
        self.lc = lc = _with_initial_cases(model, case)
        self.nonlinear = lc.analysis != "linear"
        self.large = lc.geometry == "large"
        self.p_delta, self.parts = p_delta or lc.geometry == "p_delta", parts
        self.tag = 0
        ops.wipe()
        ops.model("basic", "-ndm", 3, "-ndf", 6)
        self.node = {}
        self.loads = {}                                     # node tag -> 6 global components
        self.fixed_frames = []
        moved = {g.node: g.values for g in self.lc.ground}
        self.settled = []
        for n, nd in model.nodes.items():
            t = self.node[n] = self._point(nd.xyz)
            fix = [bool(r) or not a for r, a in zip(nd.restraint, model.active_dofs)]
            if n in moved:                                  # a node with a given displacement is held by it
                self.settled += [(t, k + 1, v) for k, v in enumerate(moved[n]) if v]
                fix = [f and not v for f, v in zip(fix, moved[n])]
            if any(fix):
                ops.fix(t, *map(int, fix))
        self.pieces = {}                                    # frame -> [(tag, x0, x1, equivalent end forces)]
        self.member_loads, self.trusses = [], {}
        self._frames()
        self._shells()
        self._springs()
        self._diaphragms()
        self._constraints()
        for ld in self.lc.nodal:
            self._load(self.node[ld.node], ld.values)
        self._solve()

    # --------------------------------------------------------------- helpers
    def _next(self):
        self.tag += 1
        return self.tag

    def _point(self, xyz):
        t = self._next()
        ops.node(t, *map(float, xyz))
        return t

    def _load(self, t, values):
        self.loads[t] = self.loads.get(t, np.zeros(6)) + np.asarray(values, float)

    def _equation(self, terms):
        """sum of coefficient * displacement = 0; terms: (node tag, dof 0..5, coefficient)."""
        terms = [(t, int(d), c) for t, d, c in terms if abs(c) > 1e-14]
        k = max(range(len(terms)), key=lambda i: abs(terms[i][2]))
        first = terms.pop(k)
        args = [first[0], first[1] + 1, float(first[2])]
        for t, d, c in terms:
            args += [t, d + 1, float(c)]
        ops.equationConstraint(*args)

    def _scalar_spring(self, t, vector, k):
        """Spring of stiffness k to the ground on the displacement vector . u of node t (6 global components)."""
        self._spring([(t, d, c) for d, c in enumerate(vector)], k)

    def _spring(self, terms, k):
        """Spring on the sum of coefficient * displacement; k: stiffness, or the points (deformation, force) of an elastic law whose first
        and last lines go on."""
        q, ground = self._point((0.0, 0.0, 0.0)), self._point((0.0, 0.0, 0.0))
        ops.fix(q, 0, 1, 1, 1, 1, 1)
        ops.fix(ground, *[1] * 6)
        mat = self._next()
        if np.ndim(k):
            ops.uniaxialMaterial("ElasticMultiLinear", mat, "-strain", *[float(d) for d, _ in k], "-stress", *[float(f) for _, f in k])
        else:
            ops.uniaxialMaterial("Elastic", mat, float(k))
        ops.element("zeroLength", self._next(), ground, q, "-mat", mat, "-dir", 1)
        self._equation([(q, 0, -1.0)] + terms)

    def _matrix_spring(self, t, K):
        """Coupled spring: one scalar spring for each eigenvector of the 6 x 6 stiffness."""
        size = np.sqrt(np.maximum(np.diag(K), 1e-300))
        values, vectors = np.linalg.eigh(K / np.outer(size, size))
        for lam, v in zip(values, vectors.T):
            if lam > 1e-12:
                self._scalar_spring(t, v * size / np.abs(v * size).max(), lam * np.abs(v * size).max() ** 2)

    # --------------------------------------------------------------- frames
    def _frames(self):
        m, lc = self.m, self.lc
        dists, points, temps = {}, {}, {}
        for ld in lc.distributed:
            dists.setdefault(ld.frame, []).append(ld)
        for ld in lc.point:
            points.setdefault(ld.frame, []).append(ld)
        for ld in lc.frame_temperature:
            temps.setdefault(ld.frame, []).append(ld)
        for name, f in m.frames.items():
            varies = f.section in m.nonprismatic
            s = m.sections[m.nonprismatic[f.section].segments[0].start if varies else f.section]
            mat = m.materials[s.material]
            assert not s.I23 and not any(s.shear_centre) and not (f.wall_i or f.wall_j), name
            R, L = local_axes(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz, f.angle)
            mA, mAs2, mAs3, mJ, mI2, mI3 = f.modifiers[:6]
            weight = lc.self_weight * mat.weight * f.modifiers[7] * (R @ np.array(GLOBAL["GRAVITY"]))
            faces = (f.offset_i, L - f.offset_j)
            released = [k for k in range(6) if f.release_i[k]], [k for k in range(6) if f.release_j[k]]
            rigid = {}                                      # bending plane -> its rigid lengths at the two ends
            for plane, comps in ((2, (1, 5)), (3, (2, 4))):
                rigid[plane] = [a if any(k in comps for k in rel) else f.rigid_zone * a
                                for a, rel in zip((f.offset_i, f.offset_j), released)]
            cuts = [0.0, L, *faces] + [faces[0] + q * (faces[1] - faces[0]) for q in self.stations]
            cuts += [k * L / self.parts for k in range(1, self.parts)]
            for r in rigid.values():
                cuts += [r[0], L - r[1]]
            if varies:
                assert not f.has_offsets, name
                breaks, along = _varying(m, f.section, L)
                cuts += breaks + [k * L / VARYING_PARTS for k in range(1, VARYING_PARTS)]
            spans = []
            for ld in dists.get(name, ()):
                a, b = (ld.start * L, ld.end * L) if ld.relative else (ld.start, ld.end)
                d = R @ _direction(ld.direction, R)
                spans.append((a, min(b, L), ld.value * d, ld.end_value * d))
                cuts += [a, min(b, L)]
            singles = []
            for ld in points.get(name, ()):
                x = ld.position * L if ld.relative else ld.position
                singles.append((x, ld.moment, ld.value * _direction(ld.direction, R)))
                cuts.append(x)
            cuts = sorted(cuts)
            xs = [cuts[0]] + [b for a, b in zip(cuts, cuts[1:]) if b - a > 1e-9 * L]
            a0 = np.array(m.nodes[f.node_i].xyz, float)
            tags = [self.node[f.node_i]] + [self._point(a0 + x * R[0]) for x in xs[1:-1]] + [self.node[f.node_j]]
            # a release cuts the member at the face: the member side gets a node of its own
            left, right = dict(enumerate(tags)), dict(enumerate(tags))     # node on the left / right of each cut
            for end, rel in enumerate(released):
                if rel:
                    k = int(np.argmin(np.abs(np.array(xs) - faces[end])))
                    new = self._point(a0 + xs[k] * R[0])
                    (right if end == 0 else left)[k] = new
                    for c in range(6):
                        if c not in rel:
                            part = 3 * (c // 3)
                            self._equation([(new, part + g, R[c % 3][g]) for g in range(3)]
                                           + [(tags[k], part + g, -R[c % 3][g]) for g in range(3)])
            strain = np.zeros(3)
            for ld in temps.get(name, ()):
                assert ld.pattern is None
                strain += mat.alpha * np.array([ld.uniform, ld.gradient_2, ld.gradient_3])
            limits = f.limit_compression, f.limit_tension
            limited = self.nonlinear and limits != (None, None)
            if limited:                                     # the axial force goes to a truss from end to end, the member keeps the bending
                assert not np.any(weight) and not spans and not singles and not np.any(strain), name
                EA = mat.E * s.A * mA
                c, t = (EA if x is None else x for x in limits)
                self.trusses[name] = truss = self._next()
                law = [(-c / EA - 1.0, -c), (-c / EA, -c)] + [(0.0, 0.0)] * (c > 0.0 and t > 0.0) + [(t / EA, t), (t / EA + 1.0, t)]
                ops.uniaxialMaterial("ElasticMultiLinear", truss, "-strain", *[x for x, _ in law], "-stress", *[y for _, y in law])
                ops.element("truss", truss, self.node[f.node_i], self.node[f.node_j], 1.0, truss)
                mA = mA * 1e-9
            pieces = self.pieces[name] = []
            for k, (x0, x1) in enumerate(zip(xs, xs[1:])):
                h, mid = x1 - x0, 0.5 * (x0 + x1)
                t, ni, nj = self._next(), right[k], left[k + 1]
                sA, sAs2, sAs3, sJ, sI2, sI3 = along(mid) if varies else (s.A, s.As2, s.As3, s.J, s.I2, s.I3)
                w, slope = weight * sA, np.zeros(3)
                for a, b, qa, qb in spans:
                    if a - 1e-9 * L < mid < b + 1e-9 * L:
                        w += qa + (qb - qa) * (mid - a) / (b - a)
                        slope += (qb - qa) / (b - a)
                A, J, I2, I3 = sA * mA, sJ * mJ, sI2 * mI2, sI3 * mI3
                shear = [1.0 / (mat.G * a) if a else 0.0 for a in (sAs2 * mAs2, sAs3 * mAs3)]
                N, M3, M2 = mat.E * A * strain[0], -mat.E * I3 * strain[1], mat.E * I2 * strain[2]
                free = np.array([-N, 0, 0, 0, -M2, -M3, N, 0, 0, 0, M2, M3])       # forces that give the free strain
                fe = free + _ramp(slope, h, mat.E * I2, mat.E * I3, *shear)
                if varies or self.p_delta:              # forceBeamColumn gives wrong end forces with a uniform load along its axis
                    fe[0], fe[6], w[0] = fe[0] + w[0] * h / 2.0, fe[6] + w[0] * h / 2.0, 0.0
                for end, tt in ((0, ni), (6, nj)):
                    self._load(tt, np.concatenate([R.T @ fe[end:end + 3], R.T @ fe[end + 3:end + 6]]))
                ops.geomTransf("Corotational" if self.large else "PDelta" if self.p_delta else "Linear", t, *map(float, R[2]))
                if varies:                               # the section at five Gauss points of each part
                    g, weights = np.polynomial.legendre.leggauss(5)
                    tags5 = []
                    for q in g:
                        vA, v2, v3, vJ, vI2, vI3 = along(mid + 0.5 * h * q)
                        tags5.append(self._next())
                        shape = (v2 * mAs2 / (vA * mA), v3 * mAs3 / (vA * mA)) if v2 and v3 else ()
                        ops.section("Elastic", tags5[-1], mat.E, vA * mA, vI3 * mI3, vI2 * mI2, mat.G, vJ * mJ, *shape)
                    ops.beamIntegration("UserDefined", t, 5, *tags5, *map(float, (g + 1.0) / 2.0), *map(float, weights / 2.0))
                    ops.element("forceBeamColumn", t, ni, nj, t, t)
                elif self.p_delta or self.large:
                    # elasticTimoshenkoBeam leaves the transformation PDelta out; the shear deformation comes from the section here
                    shape = (s.As2 * mAs2 / (s.A * mA), s.As3 * mAs3 / (s.A * mA)) if s.As2 and s.As3 else ()
                    ops.section("Elastic", t, mat.E, A, I3, I2, mat.G, J, *shape)
                    ops.beamIntegration("Lobatto", t, t, 3)
                    ops.element("forceBeamColumn", t, ni, nj, t, t)
                elif s.As2 and s.As3:
                    ops.element("elasticTimoshenkoBeam", t, ni, nj, mat.E, mat.G, A, J, I2, I3, s.As2 * mAs2, s.As3 * mAs3, t)
                else:
                    assert not s.As2 and not s.As3, name
                    ops.element("elasticBeamColumn", t, ni, nj, A, mat.E, mat.G, J, I2, I3, t)
                if np.any(w) and self.large:         # element loads would turn with the element
                    for tt in (ni, nj):
                        self._load(tt, np.concatenate([R.T @ w * h / 2.0, np.zeros(3)]))
                elif np.any(w):
                    self.member_loads.append((t, w))
                for plane, u, r, sign in ((2, 1, 5, 1.0), (3, 2, 4, -1.0)):
                    if x1 <= rigid[plane][0] + 1e-9 * L or x0 >= L - rigid[plane][1] - 1e-9 * L:
                        # u(j) = u(i) + sign h r(i), r(j) = r(i); axial force and torsion stay in the element
                        self._equation([(nj, 3 + g, R[r - 3][g]) for g in range(3)] + [(ni, 3 + g, -R[r - 3][g]) for g in range(3)])
                        self._equation([(nj, g, R[u][g]) for g in range(3)] + [(ni, g, -R[u][g]) for g in range(3)]
                                       + [(ni, 3 + g, -sign * h * R[r - 3][g]) for g in range(3)])
                pieces.append((t, x0, x1, fe))
            for x, moment, v in singles:
                k = int(np.argmin(np.abs(np.array(xs) - x)))
                self._load(tags[k], np.concatenate([np.zeros(3), v] if moment else [v, np.zeros(3)]))
            self.fixed_frames.append((name, R, L, faces))

    def frame_forces(self):
        """Rows [frame, x, case, P, V2, V3, T, M2, M3] at the stations, signs of RafiStruct. Two rows where the force jumps."""
        rows = []
        for name, R, L, faces in self.fixed_frames:
            for q in self.stations:
                x = faces[0] + q * (faces[1] - faces[0])
                for t, x0, x1, fe in self.pieces[name]:
                    if not x0 - 1e-9 * L <= x <= x1 + 1e-9 * L:
                        continue
                    f = np.array(ops.eleResponse(t, "localForce")) - fe
                    if self.p_delta:                 # shear force across the member as it was, not across its turned chord
                        ends = [np.array(ops.nodeDisp(n)[:3]) for n in ops.eleNodes(t)]
                        turned = f[6] * (R @ (ends[1] - ends[0]))[1:] / (x1 - x0)
                        f[1:3], f[7:9] = f[1:3] - turned, f[7:9] + turned
                    at_i = abs(x - x0) < 1e-6 * L
                    if not at_i and abs(x - x1) > 1e-6 * L:
                        continue
                    if (q == 0.0 and not at_i) or (q == 1.0 and at_i):      # the part between the faces
                        continue
                    v = -f[:6] if at_i else f[6:]
                    if name in self.trusses:
                        v = v + np.array([ops.eleResponse(self.trusses[name], "axialForce")[0], 0, 0, 0, 0, 0])
                    rows.append([name, x, self.case, v[0], v[1], v[2], v[3], -v[4], v[5], 1 if at_i else 0])
        return rows

    # --------------------------------------------------------------- shells
    def _shells(self):
        m, lc = self.m, self.lc
        sections, self.shell = {}, {}
        for name, ss in m.shell_sections.items():
            mat, t = m.materials[ss.material], self._next()
            ops.section("ElasticMembranePlateSection", t, mat.E, mat.nu, ss.thickness, 0.0)
            sections[name] = t
        loads = {}
        for ld in lc.shell:
            loads.setdefault(ld.shell, []).append(ld)
        pressures = {}
        for ld in lc.shell_pressure:
            pressures.setdefault(ld.shell, []).append(ld)
        assert not lc.shell_temperature
        self.areas, self.thin = {}, {}
        for name, sh in m.shells.items():
            ss = m.shell_sections[sh.section]
            assert all(v == 1.0 for v in sh.modifiers) and not sh.angle, name
            X = np.array([m.nodes[n].xyz for n in sh.nodes], float)
            areas = self.areas[name] = _corner_areas(X)
            R = shell_local_axes(X)
            q = lc.self_weight * m.materials[ss.material].weight * ss.thickness * np.array(GLOBAL["GRAVITY"])
            for ld in loads.get(name, ()):
                q = q + ld.value * _direction(ld.direction, R)
            t = self._next()
            ops.element("ShellDKGQ" if ss.shell_type == "thin" else "ShellMITC4", t, *[self.node[n] for n in sh.nodes],
                        sections[sh.section])
            self.shell[name], self.thin[name] = (t, X, R), ss.shell_type == "thin"
            for n, a in zip(sh.nodes, areas):
                self._load(self.node[n], np.concatenate([a * q, np.zeros(3)]))
            for ld in pressures.get(name, ()):              # against the face: along -3 on the top, along +3 on the bottom
                along = ld.value * (1.0 if ld.face == "bottom" else -1.0)
                corner = [1.0] * 4 if ld.pattern is None else [m.nodes[n].patterns.get(ld.pattern, 0.0) for n in sh.nodes]
                for n, a in zip(sh.nodes, _corner_areas(X, corner)):
                    self._load(self.node[n], np.concatenate([a * along * R[2], np.zeros(3)]))

    def shell_forces(self):
        """Rows [shell, "center", case, F11, F22, F12, M11, M22, M12, V13, V23]: mean of the four Gauss points.

        OpenSees gives moments with the opposite sign, and no shear forces for ShellDKGQ: those come from the moments of its four Gauss points
        by equilibrium at the centre, V1 = dM11/dx1 + dM12/dx2 and V2 = dM12/dx1 + dM22/dx2 with the moment signs of OpenSees (those of
        ShellMITC4, whose shear forces are its own)."""
        rows = []
        for name, (t, X, R) in self.shell.items():
            ops.eleResponse(t, "forces")             # the sections follow the final displacements only when the forces are asked for
            points = np.array(ops.eleResponse(t, "stresses")).reshape(4, 8) * [1, 1, 1, -1, -1, -1, 1, 1]
            v = points.mean(axis=0)
            g1 = X[1] + X[2] - X[0] - X[3]                     # axes of the OpenSees elements
            g2 = X[2] + X[3] - X[0] - X[1]
            g1 = g1 / np.linalg.norm(g1)
            g2 = g2 - (g2 @ g1) * g1
            g2 = g2 / np.linalg.norm(g2)
            Q = R[:2] @ np.column_stack([g1, g2])
            if self.thin[name]:
                signs = np.array([[-1, 1, 1, -1], [-1, -1, 1, 1]]) / 4.0                    # derivatives at the centre by xi, eta
                J = signs @ X @ np.column_stack([g1, g2])
                dM = np.linalg.solve(J, signs @ points[:, 3:6] * math.sqrt(3.0))           # rows d/dx1, d/dx2; the points are at 1 / sqrt(3)
                v[6:] = -dM[0, 0] - dM[1, 2], -dM[0, 2] - dM[1, 1]
            F = Q @ np.array([[v[0], v[2]], [v[2], v[1]]]) @ Q.T
            M = Q @ np.array([[v[3], v[5]], [v[5], v[4]]]) @ Q.T
            V = Q @ v[6:]
            rows.append([name, "center", self.case, F[0, 0], F[1, 1], F[0, 1], M[0, 0], M[1, 1], M[0, 1], V[0], V[1]])
        return rows

    # --------------------------------------------------------------- springs, links, rigid floors
    def _springs(self):
        m = self.m
        for n, nd in m.nodes.items():
            for d, k in enumerate(nd.spring):
                if k:
                    self._scalar_spring(self.node[n], np.eye(6)[d], k)
            if nd.spring_coupled is not None:
                self._matrix_spring(self.node[n], np.array(nd.spring_coupled, float))
        for sp in m.line_springs:
            f = m.frames[sp.frame]
            R, L = local_axes(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz, f.angle)
            for n in (f.node_i, f.node_j):
                self._scalar_spring(self.node[n], np.concatenate([_direction(sp.direction, R), np.zeros(3)]), sp.stiffness * L / 2.0)
        for sp in m.area_springs:
            _, X, R = self.shell[sp.shell]
            for n, a in zip(m.shells[sp.shell].nodes, self.areas[sp.shell]):
                self._scalar_spring(self.node[n], np.concatenate([_direction(sp.direction, R), np.zeros(3)]), sp.stiffness * a)
        for lk in m.links.values():
            self._link(lk)

    def _link(self, lk):
        """Six springs in the local axes, deformations as in the docstring of rafistruct/link.py; one joint: joint i is the ground."""
        m, p = self.m, self.m.link_properties[lk.prop]
        i, j = (lk.node_i, lk.node_j) if lk.node_j is not None else (None, lk.node_i)
        R, L = link_axes(m.nodes[i].xyz if i else None, m.nodes[j].xyz, lk.angle)
        # deformation -> [(end, 0 translation / 3 rotation, local axis, coefficient)]
        parts = ([("j", 0, 0, 1.0), ("i", 0, 0, -1.0)],
                 [("j", 0, 1, 1.0), ("i", 0, 1, -1.0), ("j", 3, 2, -p.dj2), ("i", 3, 2, -(L - p.dj2))],
                 [("j", 0, 2, 1.0), ("i", 0, 2, -1.0), ("j", 3, 1, p.dj3), ("i", 3, 1, L - p.dj3)],
                 [("j", 3, 0, 1.0), ("i", 3, 0, -1.0)], [("j", 3, 1, -1.0), ("i", 3, 1, 1.0)], [("j", 3, 2, 1.0), ("i", 3, 2, -1.0)])
        for c, terms in enumerate(parts):
            if not p.dofs[c]:
                continue
            law = p.ke[c]
            if self.nonlinear and p.nonlinear[c]:
                k, gap = p.k[c], p.dis[c]
                law = {"gap": [(-gap - 1.0, -k), (-gap, 0.0), (1.0, 0.0)], "hook": [(-1.0, 0.0), (gap, 0.0), (gap + 1.0, k)]}.get(p.kind) \
                    or p.curves[c]
            if np.any(law):
                nodes = {"i": i, "j": j}
                self._spring([(self.node[nodes[e]], part + g, x * R[axis][g]) for e, part, axis, x in terms if nodes[e] for g in range(3)], law)

    def _diaphragms(self):
        for d in self.m.diaphragms.values():
            first = d.nodes[0]
            a = self.node[first]
            for n in d.nodes[1:]:
                b, dx = self.node[n], np.subtract(self.m.nodes[n].xyz, self.m.nodes[first].xyz)
                self._equation([(b, 0, 1.0), (a, 0, -1.0), (a, 5, dx[1])])
                self._equation([(b, 1, 1.0), (a, 1, -1.0), (a, 5, -dx[0])])
                self._equation([(b, 5, 1.0), (a, 5, -1.0)])

    def _constraints(self):
        """Every constraint as equations between its first node and the others, from its definition in the guide: with the axes e of the constraint,
        a selected displacement is e . u = e . (u1 + r x (x - x1)), where r holds the selected rotations only, and a selected rotation is equal."""
        components = {"diaphragm": "110001", "plate": "001110", "rod": "001000", "beam": "110110"}      # axis 3 = axis of the constraint
        for c in self.m.constraints.values():
            X = {n: np.array(self.m.nodes[n].xyz, float) for n in c.nodes}
            chosen, groups, e = list(c.dofs), [list(c.nodes)], np.eye(3)
            if c.kind == "line":
                a, b, mid = max(((p, q, r) for p, q, r in (c.nodes, (*c.nodes[1:], c.nodes[0]), (c.nodes[2], *c.nodes[:2]))),
                                key=lambda z: np.linalg.norm(X[z[0]] - X[z[1]]))
                t = np.linalg.norm(X[mid] - X[a]) / np.linalg.norm(X[b] - X[a])
                for d in np.flatnonzero(chosen):
                    self._equation([(self.node[mid], d, 1.0), (self.node[a], d, t - 1.0), (self.node[b], d, -t)])
                continue
            if c.kind == "weld":                            # nodes within the tolerance of one that belongs to the group already
                groups, left = [], list(c.nodes)
                while left:
                    group = [left.pop(0)]
                    for n in group:
                        near = [k for k in left if np.linalg.norm(X[k] - X[n]) <= c.tolerance]
                        group += near
                        left = [k for k in left if k not in near]
                    groups.append(group)
            elif c.kind in components:
                chosen = [k == "1" for k in components[c.kind]]
                axis = np.eye(3)["XYZ".index(c.axis)] if c.axis != "Auto" else None
                if axis is None:                            # plane or line of least squares: principal axes of the points
                    P = np.array(list(X.values()))
                    size, V = np.linalg.eigh(np.cov(P.T))
                    axis = V[:, 2] if c.kind in ("rod", "beam") else V[:, 0] if size[1] > 1e-9 * size[2] else np.eye(3)[2]
                side = np.cross(axis, np.eye(3)[int(np.argmin(np.abs(axis)))])
                side /= np.linalg.norm(side)
                e = np.array([side, np.cross(axis, side), axis])
            for group in groups:
                a = self.node[group[0]]
                for n in group[1:]:
                    b, dx = self.node[n], X[n] - X[group[0]]
                    for k in np.flatnonzero(chosen):
                        shift = 3 * (k // 3)
                        terms = [(t, shift + g, sign * e[k % 3][g]) for t, sign in ((b, 1.0), (a, -1.0)) for g in range(3)]
                        if k < 3 and c.kind not in ("equal", "local"):
                            turn = sum((np.cross(e[j], dx) @ e[k] * e[j] for j in range(3) if chosen[3 + j]), np.zeros(3))
                            terms += [(a, 3 + g, -turn[g]) for g in range(3)]
                        self._equation(terms)

    # --------------------------------------------------------------- solution
    def _solve(self):
        self.pattern = 1
        ops.timeSeries("Linear", 1)
        ops.timeSeries("Constant", 2)
        ops.pattern("Plain", 1, 1)
        for t, v in self.loads.items():
            if np.any(v):
                ops.load(t, *map(float, v))
        for t, w in self.member_loads:
            ops.eleLoad("-ele", t, "-type", "-beamUniform", float(w[1]), float(w[2]), float(w[0]))
        for t, d, v in self.settled:
            ops.sp(t, d, float(v))
        ops.constraints("Lagrange")
        ops.numberer("RCM")
        ops.system("UmfPack")
        ops.integrator("LoadControl", 1.0)
        steps = 1
        if self.large or self.nonlinear and not self.p_delta:
            steps = max(self.lc.n_steps, 20)
            ops.integrator("LoadControl", 1.0 / steps)
            ops.test("NormDispIncr", 1e-9, 100)
            ops.algorithm("Newton")
        elif self.p_delta:
            ops.test("FixedNumIter", 8)                 # quadratic convergence: to round-off, whatever the units
            ops.algorithm("Newton")
        else:
            ops.algorithm("Linear")
        ops.analysis("Static")
        if ops.analyze(steps) != 0:
            raise RuntimeError(f"OpenSees did not solve case '{self.case}' of '{self.m.name}'")

    def displacements(self):
        return [[n, self.case, *ops.nodeDisp(t)] for n, t in self.node.items()]


    def solve_nodal(self, loads):
        """Solve again, for these loads only: {node name: 6 global components}. Linear cases without loads of their own."""
        assert not self.p_delta and not self.member_loads and not self.settled and not any(np.any(v) for v in self.loads.values())
        ops.remove("loadPattern", self.pattern)
        self.pattern += 1
        ops.pattern("Plain", self.pattern, 2)
        for n, v in loads.items():
            ops.load(self.node[n], *map(float, v))
        if ops.analyze(1) != 0:
            raise RuntimeError(f"OpenSees did not solve '{self.m.name}'")


def _cqc(omega, damping):
    """Correlation of the modes. A. Der Kiureghian, Earthquake Engineering and Structural Dynamics 9 (1981), pp. 419-435, equal damping
    ratios: 8 z^2 (1 + r) r^1.5 / ((1 - r^2)^2 + 4 z^2 r (1 + r)^2)."""
    r = omega[:, None] / omega[None, :]
    return 8 * damping ** 2 * (1 + r) * r ** 1.5 / ((1 - r ** 2) ** 2 + 4 * damping ** 2 * r * (1 + r) ** 2)


def _vibration(args):
    model, masses, n_modes, spectra, stations = args
    model = copy.deepcopy(model)
    model.load_cases = {"~none": LoadCase("~none")}
    o = OpenSeesModel(model, "~none", stations)
    moving = [(n, d) for n, mass in masses.items() if mass > 0.0 for d in range(3) if not model.nodes[n].restraint[d]]
    root = np.sqrt([masses[n] for n, _ in moving])

    def moves():
        at = {n: ops.nodeDisp(o.node[n]) for n, _ in moving}
        return np.array([at[n][d] for n, d in moving])
    flexibility = []
    for n, d in moving:
        o.solve_nodal({n: np.eye(6)[d]})
        flexibility.append(moves())
    F = np.array(flexibility)
    lam, V = np.linalg.eigh(root[:, None] * 0.5 * (F + F.T) * root)
    lam, V = lam[::-1][:n_modes], V[:, ::-1][:, :n_modes]                                  # 1 / omega^2, largest first
    omega = 1.0 / np.sqrt(lam)
    along = np.array([[d == k for _, d in moving] for k in range(3)], float) * root       # M^(1/2) times the unit ground motion
    part = along @ V
    held = {k: sum(masses[n] for n in masses if not model.nodes[n].restraint[k]) for k in range(3)}
    out = {"periods": (2 * math.pi / omega).tolist(), "mass_ratios": [[float(part[k, i] ** 2 / held[k]) for k in range(3)] for i in range(len(lam))],
           "symmetry": float(np.abs(F - F.T).max() / np.abs(F).max()), "displ": [], "force": []}
    if not spectra:
        return out
    # static response to the inertia forces M phi of every mode with its modal mass 1
    shapes = []
    for i in range(len(lam)):
        loads = {}
        for (n, d), p in zip(moving, root * V[:, i]):
            loads.setdefault(n, np.zeros(6))[d] = p
        o.solve_nodal(loads)
        shapes.append((o.displacements(), o.frame_forces()))
    for name, (values, damping, modal, directional) in spectra.items():
        rho = _cqc(omega, damping) if modal == "CQC" else np.eye(len(lam))
        for key, which, at in (("displ", 0, 2), ("force", 1, 3)):
            for k, row in enumerate(shapes[0][which]):
                R = np.array([s[which][k][at:at + 6] for s in shapes], float)              # modes x 6
                E = []
                for d, accelerations in enumerate(values):                                 # X, Y, Z
                    q = R * (part[d] * accelerations)[:, None]
                    E.append(np.sqrt(np.maximum(np.einsum("ic,ij,jc->c", q, rho, q), 0.0)))
                E = np.array(E)
                total_response = np.sqrt((E ** 2).sum(axis=0)) if directional == "SRSS" else (0.3 * E.sum(axis=0) + 0.7 * E.max(axis=0))
                out[key].append([*row[:at - 1], name, *map(float, total_response), *row[at + 6:]])
    return out


def vibration(model, masses, n_modes, spectra=None, stations=(0.0, 0.25, 0.5, 0.75, 1.0)):
    """Periods, participating masses and response spectrum results: {"periods", "mass_ratios", "displ", "force", ...}.

    The stiffness is that of OpenSees: its displacements under a unit force at every moving mass are the flexibility matrix F, and the modes are
    the eigenvectors of M^(1/2) F M^(1/2) (A.K. Chopra, "Dynamics of Structures", 4th ed. 2012, 10.1 and 10.2). The forces of a mode are the
    static ones under its inertia forces (the same, 13.2). masses: {node: mass}. spectra: {case: (function (directions 3, modes) of the periods
    that gives the accelerations, damping ratio, "CQC" or "SRSS", "SRSS" or "100+30")}."""
    with multiprocessing.Pool(1) as pool:
        first = pool.map(_vibration, [(model, masses, n_modes, None, stations)])[0]
    if not spectra:
        return first
    T = np.array(first["periods"])
    values = {k: (np.array(f(T), float), *more) for k, (f, *more) in spectra.items()}
    with multiprocessing.Pool(1) as pool:
        return pool.map(_vibration, [(model, masses, n_modes, values, stations)])[0]


def _one(args):
    model, case, options = args
    o = OpenSeesModel(model, case, **options)
    return o.displacements(), o.frame_forces(), o.shell_forces()


def results(model, cases, **options):
    """Results of the load cases in the layout of verification/reference: displ, force, shell.

    Every case runs in a process of its own: ``ops.wipe()`` of OpenSeesPy 3.8 keeps the equation constraints of the model before."""
    with multiprocessing.Pool(min(len(cases), os.cpu_count() or 1), maxtasksperchild=1) as pool:
        parts = pool.map(_one, [(model, case, options) for case in cases], chunksize=1)
    return {k: [row for part in parts for row in part[i]] for i, k in enumerate(("displ", "force", "shell"))}
