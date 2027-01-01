"""Benchmark of RafiStruct against OpenSees: the models, the stored results of OpenSees and the comparison.

    python verification/opensees_benchmark.py                  compare with the stored results, no OpenSees needed
    python verification/opensees_benchmark.py --run [names]    run OpenSees again (pip install -e ".[verify]") and store its results
    python verification/opensees_benchmark.py --levels         write levels.json from the present differences (only after looking at them)

Groups (first part of the name): F random frames, S random slabs and walls, X the named models of models.py, P P-Delta, N nonlinear laws, L large
displacements, D vibration and response spectrum, B the five-storey building of sample_building/, W a wall in finer and finer meshes, C joint constraints, T sections that vary along the member.
What OpenSees does for each and the causes of the differences: verification/reference/opensees/README.md.
"""
import copy
import gzip
import hashlib
import json
import os
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), HERE, os.path.join(HERE, "sample_building")]

import constraint_models  # noqa: E402
import dynamics  # noqa: E402
import models  # noqa: E402
import taper_models  # noqa: E402
from building import building  # noqa: E402
from random_models import frame_model, shell_model  # noqa: E402
from rafistruct import FIXED, Analysis, Material, Model  # noqa: E402

STORE = os.path.join(HERE, "reference", "opensees")
G = 9.80665                 # m/s2; all models are in kN, m
LIMIT = 1e-6
ROUND_OFF = 1e-9            # a load case with less than this part of the largest value of its kind, in both programs, has only round-off
NONE = (False,) * 6

# seeds of random frames whose P-Delta case still has a solution without springs, links and rigid zones
P_DELTA = (2, 8, 10, 12, 13, 15, 18, 21, 25)
NAMED = ("M1", "M2", "M3", "S1_THIN", "S1_THICK", "S1H_THIN", "S1H_THICK", "S2_THIN", "S2_THICK", "S3_THIN", "S3_THICK", "S3F_THIN", "S3F_THICK",
         "S3FF_THIN", "S3FF_THICK", "SP1", "SP2_THIN", "SP2_THICK", "SP3", "SP4", "LK1", "LK2", "TL1", "DP1", "EO1", "JP1_THIN", "JP1_THICK", "JP1F_THICK")
NONLINEAR = ("NL1", "NL2", "TC1", "PD1")


def wall(kind, n):
    """Wall 4 m x 6 m, narrower at the top, fixed at the base: self weight, and 100 kN along the top. 2n x 3n elements."""
    m = Model(f"Wall {kind}, {2 * n} x {3 * n} elements", "kN-m")
    m.add_material(Material("C30", 3.0e7, 0.2, weight=25.0))
    m.add_shell_section("W200", "C30", 0.2, kind)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("WIND")
    grid = m.mesh_quad("W", [(0, 0, 0), (4, 0, 0), (3.5, 0, 6), (0.5, 0, 6)], 2 * n, 3 * n, "W200")
    for k in grid[0]:
        m.nodes[k].restraint = FIXED
    for a, b in zip(grid[-1], grid[-1][1:]):
        for k in (a, b):
            m.add_nodal_load("WIND", k, FX=100.0 / (4 * n))
    return m


def _p_delta(seed):
    """The members, diaphragms and P-Delta case of a random frame; fixed supports in place of the springs, no links, no rigid zones."""
    m = frame_model(seed)
    m.line_springs.clear()
    m.links.clear()
    for f in m.frames.values():
        f.offset_i = f.offset_j = f.rigid_zone = 0.0
    for n in m.nodes.values():
        if any(n.spring) or n.spring_coupled is not None:
            n.spring, n.spring_coupled, n.restraint = (0.0,) * 6, None, FIXED
    return _only(m, ["PDELTA"])


def _only(m, cases):
    """The model with these load cases only."""
    m = copy.deepcopy(m)
    m.load_cases = {c: m.load_cases[c] for c in cases}
    m.combinations.clear()
    return m


def _cantilevers():
    """The three cantilevers of LD1 (tip load, end moment, uniform load) without its other parts."""
    m = _only(models.MODELS["LD1"](), ["LD"])
    m.frames = {k: f for k, f in m.frames.items() if k[0] in "TRH"}
    used = {n for f in m.frames.values() for n in (f.node_i, f.node_j)}
    m.nodes = {k: n for k, n in m.nodes.items() if k in used}
    lc = m.load_cases["LD"]
    lc.nodal = [x for x in lc.nodal if x.node in used]
    lc.distributed = [x for x in lc.distributed if x.frame in m.frames]
    return m


def build(name):
    """(model, options of the OpenSees run)."""
    kind, rest = name[0], name[1:].lstrip("-")
    if kind == "F":
        m = frame_model(int(rest))
        for s in m.sections.values():           # OpenSees: the shear centre is at the centroid
            s.shear_centre = (0.0, 0.0)
        return _only(m, [c for c, lc in m.load_cases.items() if lc.analysis == "linear"]), {}
    if kind == "S":
        m = shell_model(int(rest))
        for s in m.shells:                      # no property modifiers and no temperature in the shells of OpenSees
            m.set_shell_modifiers(s, None)
        return _only(m, [c for c, lc in m.load_cases.items() if not lc.shell_temperature]), {}
    if kind == "X":
        m = models.MODELS[rest]()
        return _only(m, [c for c, lc in m.load_cases.items() if lc.analysis == "linear"]), {}
    if kind == "P":
        return _p_delta(int(rest)), {"parts": 16}
    if kind == "N":
        m = models.MODELS[rest]()
        return _only(m, [c for c, lc in m.load_cases.items() if lc.analysis != "linear"]), {"parts": 16 if rest == "PD1" else 1}
    if kind == "L":
        return _cantilevers(), {"parts": 1}
    if kind == "W":
        shell, n = rest.split("-")
        return wall(shell, int(n)), {}
    if kind == "C":
        return constraint_models.model(rest), {}
    if kind == "T":
        return taper_models.MODELS[rest](), {}
    if kind == "D":
        return dynamics.MODELS[rest](), {"vibration": True}
    m = building()
    return (_only(m, list(m.load_cases)), {}) if name == "B-static" else (m, {"vibration": True, "stations": (0.0, 1.0)})


NAMES = [f"F{k:03d}" for k in range(1, 201)] + [f"S{k:03d}" for k in range(1, 33)] + [f"X-{k}" for k in NAMED] + [f"P{k:03d}" for k in P_DELTA] \
    + [f"N-{k}" for k in NONLINEAR] + ["L-LD1"] + [f"D-{k}" for k in dynamics.MODELS] \
    + ["B-static", "B-earthquake"] + [f"W-{t}-{n}" for t in ("thin", "thick") for n in (2, 4, 8, 16)] \
    + [f"C-{k}" for k in constraint_models.CASES] + [f"T-{k}" for k in taper_models.MODELS]


# --- the stored results
def _rounded(x, digits):
    if isinstance(x, float):
        return float(f"{x:.{digits}g}")
    if isinstance(x, dict):
        return {k: _rounded(v, digits) for k, v in x.items()}
    return [_rounded(v, digits) for v in x] if isinstance(x, (list, tuple)) else x


def _given(x):
    """Without empty, zero and false values, so that a new field of the model with such a default changes nothing."""
    if isinstance(x, dict):
        x = {k: _given(v) for k, v in x.items()}
        return {k: v for k, v in x.items() if v not in (None, 0, "", [], {})}
    return [_given(v) for v in x] if isinstance(x, list) else x


def fingerprint(model):
    """Changes when the model is no longer the one that OpenSees ran."""
    d = {k: v for k, v in model.to_dict().items() if k not in ("format", "combinations")}
    return hashlib.sha256(json.dumps(_given(_rounded(d, 9)), sort_keys=True).encode()).hexdigest()[:16]


def _spectra(m):
    """For opensees_model.vibration; without the cases with accidental eccentricity, whose rule is that of the code."""
    def accelerations(case):
        def f(T):
            return [[G * case.spectra[d][1] * m.spectra[case.spectra[d][0]].value(t) if d in case.spectra else 0.0 for t in T] for d in "XYZ"]
        return f
    return {k: (accelerations(c), c.damping, c.modal, c.directional) for k, c in m.spectrum_cases.items() if not c.eccentricity}


def run(name):
    """Run OpenSees and store what it gives."""
    import opensees_model
    m, options = build(name)
    options = dict(options)
    if options.pop("vibration", False):
        an = Analysis(m).run()
        masses = {n: float(an.modal.mass[i]) for n, i in an.node_index.items()}
        data = opensees_model.vibration(m, masses, m.n_modes, _spectra(m), **options)
        assert data.pop("symmetry") < 1e-9
        data["masses"] = masses
    else:
        data = opensees_model.results(m, list(m.load_cases), **options)
    text = json.dumps({"model": fingerprint(m), "opensees": _rounded(data, 10)}, separators=(",", ":"))
    os.makedirs(STORE, exist_ok=True)
    path = os.path.join(STORE, name + ".json.gz")
    with open(path + ".tmp", "wb") as fh:
        fh.write(gzip.compress(text.encode(), mtime=0))
    os.replace(path + ".tmp", path)


# --- the comparison
def _drilling(m):
    """{node: normal} of the nodes whose shells all lie in one plane. The rotation about that normal (drilling) is left out of the comparison: each
    shell element gives it another artificial stiffness, and no result of a wall or a slab depends on it when the mesh is fine."""
    out = {}
    for s in m.shells.values():
        X = np.array([m.nodes[n].xyz for n in s.nodes], float)
        e = np.cross(X[2] - X[0], X[3] - X[1])
        for n in s.nodes:
            out.setdefault(n, []).append(e / np.linalg.norm(e))
    return {n: v[0] for n, v in out.items() if all(abs(e @ v[0]) > 1.0 - 1e-9 for e in v)}


def compare(name, change=None):
    """{quantity: (largest difference, number of rows, where)}. A difference is relative to the largest value of the same kind (forces P, V2, V3;
    moments T, M2, M3; ...) in the same load case. change(model): done before RafiStruct analyses it.

    Where the exact values of a load case are zero, both programs give only round-off (``ROUND_OFF``), which differs between computers. Such a case
    counts as equal; a warning tells it when the noise is above ``LIMIT``. A value that only one of the programs has is still a difference."""
    m, _ = build(name)
    with gzip.open(os.path.join(STORE, name + ".json.gz"), "rt", encoding="utf-8") as fh:
        ref = json.load(fh)
    if ref["model"] != fingerprint(m):
        raise ValueError(f"{name}: the model is no longer the one that OpenSees ran")
    if change is not None:
        change(m)
    ref, groups, out = ref["opensees"], {}, {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)            # of the building code: mass of the modes, accidental eccentricity
        an = Analysis(m).run()

    def put(kind, case, mine, theirs, where):
        groups.setdefault(kind, {}).setdefault(case, []).append((np.abs(np.subtract(mine, theirs)).max(), np.abs(theirs).max(), where, np.abs(mine).max()))
    if "periods" in ref:
        k = len(an.modal.periods)
        assert k == len(ref["periods"]), name
        out["period"] = (float(np.abs(np.array(ref["periods"]) / an.modal.periods - 1.0).max()), k, "")
        out["mass ratio"] = (float(np.abs(np.array(ref["mass_ratios"]) - an.modal.mass_ratios).max()), k, "")
        an_mass = [an.modal.mass[an.node_index[n]] for n in ref["masses"]]
        assert np.allclose(an_mass, list(ref["masses"].values()), rtol=1e-9, atol=0.0), name

    def first(v):                                               # response spectrum: (largest, smallest)
        return v[0] if "periods" in ref else v
    drilling = _drilling(m)
    for n, c, *u in ref["displ"]:
        v, u = first(an.displacement(c, n)), np.array(u)
        if n in drilling and "periods" not in ref:
            e = drilling[n]
            v, u = np.concatenate([v[:3], v[3:] - (v[3:] @ e) * e]), np.concatenate([u[:3], u[3:] - (u[3:] @ e) * e])
        put("displacement", c, v[:3], u[:3], (n, c))
        put("rotation", c, v[3:], u[3:], (n, c))
    for f, x, c, *q in ref["force"]:
        right, L = q.pop(), an.elements[f].L                    # two rows where a point load acts: before and after it
        beside = min(L, x + 1e-7) if right else max(0.0, x - 1e-7)
        v = min((first(an.frame_forces_at(c, f, y, False)) for y in (x, beside)), key=lambda v: np.abs(v - np.array(q)).max())
        put("P V2 V3", c, v[:3], q[:3], (f, round(x, 3), c))
        put("T M2 M3", c, v[3:], q[3:], (f, round(x, 3), c))
    for s, _, c, *q in ref.get("shell", ()):
        v = list(an.shell_forces(c, s).values())
        for kind, a, b in (("shell membrane", 0, 3), ("shell bending", 3, 6), ("shell shear", 6, 8)):
            put(kind, c, v[a:b], q[a:b], (s, c))
    for kind, cases in groups.items():
        largest = max(size for rows in cases.values() for _, size, _, _ in rows)
        found = []
        for case, rows in cases.items():
            scale = max(max(size for _, size, _, _ in rows), 1e-6 * largest, 1e-300)
            new = [(d / scale, where) for d, _, where, _ in rows]
            if max(max(size, own) for _, size, _, own in rows) <= ROUND_OFF * largest:
                noise = max(d for d, _ in new)
                if noise > LIMIT:
                    warnings.warn(f"{name} {kind}, load case '{case}': difference {noise:.1e} left out, only round-off (the values are zero)", stacklevel=2)
                new = [(0.0, where) for _, where in new]
            found += new
        worst = max(found, key=lambda z: z[0])
        out[kind] = (float(worst[0]), len(found), worst[1])
    return out


def _levels(name):
    """What levels.json has for one model: the number of rows and the differences above LIMIT."""
    found = compare(name)
    entry = {"rows": sum(n for _, n, _ in found.values())}
    above = {k: float(f"{d:.4g}") for k, (d, _, _) in found.items() if d > LIMIT}
    return {**entry, "above": above} if above else entry


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = [n for n in NAMES if not args or any(n.startswith(a) for a in args)]
    if "--run" in sys.argv:
        for n in names:
            run(n)
    with ProcessPoolExecutor() as pool:
        found = dict(zip(names, pool.map(compare, names)))
        for n, rows in found.items():
            print(n, {k: f"{d:.1e}" for k, (d, _, _) in rows.items()})
        if "--levels" in sys.argv:
            with open(os.path.join(STORE, "levels.json"), "w", encoding="utf-8") as fh:
                lines = [f' "{n}": {json.dumps(v)}' for n, v in zip(names, pool.map(_levels, names))]
                fh.write("{\n" + ",\n".join(lines) + "\n}\n")
