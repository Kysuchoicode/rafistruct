"""Random models for the comparison with OpenSees (roadmap step 2.5). Units kN, m.

``frame_model(seed)`` and ``shell_model(seed)`` give the same model for the same seed on every computer: only
``random.Random(seed).random()`` is used, whose sequence Python guarantees, and every number is rounded to a few digits.

The models are stable by construction: the members that join every node to a fixed base (a spanning tree) have no
releases; only the other members may be released.
"""
import math
import random

from rafistruct import FIXED, PINNED, Material, Model, Section

FREE = (False,) * 6
DIRECTIONS = ("1", "2", "3", "X", "Y", "Z", "Gravity")


class _Rng:
    """Choices made from random() only (the other methods of Random may change between Python versions)."""

    def __init__(self, seed):
        self._r = random.Random(seed)

    def u(self, a, b, digits=3):
        return round(a + (b - a) * self._r.random(), digits)

    def n(self, a, b):
        """Whole number from a to b, both included."""
        return min(b, a + int(self._r.random() * (b - a + 1)))

    def one(self, items):
        items = list(items)
        return items[self.n(0, len(items) - 1)]

    def chance(self, p):
        return self._r.random() < p

    def sign(self):
        return 1.0 if self.chance(0.5) else -1.0


# ---------------------------------------------------------------------------- sections and geometry
def _sections(m, r):
    m.add_material(Material("CONC", r.one((2.7e7, 3.0e7, 3.25e7)), 0.2, weight=25.0, alpha=1.0e-5))
    m.add_material(Material("STEEL", 2.1e8, 0.3, weight=78.5, alpha=1.2e-5))
    m.add_section(Section.rectangle("RECT", "CONC", r.u(0.4, 0.8, 2), r.u(0.25, 0.5, 2)))
    m.add_section(Section.circle("CIRC", "CONC", r.u(0.35, 0.7, 2)))
    m.add_section(Section.i_shape("ISEC", "STEEL", r.u(0.3, 0.6, 2), r.u(0.18, 0.3, 2), 0.016, 0.01))
    m.add_section(Section.box("BOX", "STEEL", r.u(0.25, 0.4, 2), r.u(0.2, 0.3, 2), 0.014, 0.012))
    m.add_section(Section.pipe("PIPE", "STEEL", r.u(0.2, 0.4, 2), 0.012))
    m.add_section(Section.tee("TEE", "STEEL", r.u(0.25, 0.4, 2), r.u(0.2, 0.3, 2), 0.018, 0.012))
    # general section without shear deformation
    m.add_section(Section("GEN", "STEEL", A=r.u(0.01, 0.03, 4), I2=r.u(2.0, 6.0, 2) * 1e-4,
                          I3=r.u(2.0, 6.0, 2) * 1e-4, J=r.u(1.0, 4.0, 2) * 1e-4))


def _section(m, r):
    return r.one(m.sections if r.chance(0.6) else ("RECT", "CIRC"))


def _building(m, r):
    """Storeys and bays with moved nodes (inclined columns and beams), missing beams, braces."""
    nx, ny, nz = r.n(1, 2), r.n(1, 2), r.n(1, 3)
    level = r.chance(0.5)                                  # level floors: they can get a diaphragm
    xs, ys, zs = [0.0], [0.0], [0.0]
    for lst, k, a, b in ((xs, nx, 4.0, 8.0), (ys, ny, 3.5, 7.0), (zs, nz, 3.0, 4.5)):
        for _ in range(k):
            lst.append(round(lst[-1] + r.u(a, b, 2), 3))
    move = r.one((0.0, 0.3, 0.8))
    for k, z in enumerate(zs):
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                d = [r.u(-move, move, 2) for _ in range(3)]
                m.add_node(f"N{i}{j}{k}", round(x + d[0], 3), round(y + d[1], 3),
                           round(z + (0.0 if level or k == 0 else d[2]), 3))
    supports = [f"N{i}{j}0" for i in range(nx + 1) for j in range(ny + 1)]
    edges = []
    for k in range(nz + 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                a = f"N{i}{j}{k}"
                if k < nz:
                    edges.append((f"C{i}{j}{k}", a, f"N{i}{j}{k + 1}"))
                if k and i < nx and r.chance(0.9):
                    edges.append((f"BX{i}{j}{k}", a, f"N{i + 1}{j}{k}"))
                if k and j < ny and r.chance(0.9):
                    edges.append((f"BY{i}{j}{k}", a, f"N{i}{j + 1}{k}"))
                if k < nz and i < nx and r.chance(0.12):
                    edges.append((f"BR{i}{j}{k}", a, f"N{i + 1}{j}{k + 1}"))
    floors = [[f"N{i}{j}{k}" for i in range(nx + 1) for j in range(ny + 1)] for k in range(1, nz + 1)] if level else []
    return edges, supports, floors


def _space(m, r):
    """Nodes in space, each joined to an earlier one, and some more members."""
    pts = []
    while len(pts) < r.n(6, 12):
        p = (r.u(0, 9, 2), r.u(0, 9, 2), r.u(0, 7, 2))
        if all(math.dist(p, q) > 2.0 for q in pts):
            pts.append(p)
    for k, p in enumerate(pts):
        m.add_node(f"P{k}", *p)
    edges, have = [], set()

    def join(a, b, tag):
        key = (min(a, b), max(a, b))
        if a != b and key not in have:
            have.add(key)
            a, b = (a, b) if r.chance(0.5) else (b, a)     # either direction of axis 1
            edges.append((f"{tag}{len(edges)}", f"P{a}", f"P{b}"))

    for k in range(1, len(pts)):
        join(k, min(range(k), key=lambda q: math.dist(pts[k], pts[q])), "T")
    for _ in range(r.n(len(pts) // 2, len(pts))):
        join(r.n(0, len(pts) - 1), r.n(0, len(pts) - 1), "E")
    return edges, [f"P{k}" for k in range(r.n(2, 4))], []


def _line(m, r):
    """Continuous beam or arch in several parts, on supports and springs."""
    n = r.n(3, 8)
    ang, rise = math.radians(r.u(0, 90, 1)), r.one((0.0, 0.0, 0.5, 1.0))
    s = 0.0
    for k in range(n + 1):
        m.add_node(f"L{k}", round(s * math.cos(ang), 3), round(s * math.sin(ang), 3),
                   round(rise * r.u(-1.0, 2.0, 2), 3))
        s += r.u(1.5, 7.0, 2)
    return [(f"M{k}", f"L{k}", f"L{k + 1}") for k in range(n)], ["L0"] + [
        f"L{k}" for k in range(1, n + 1) if k % 2 == 0 or r.chance(0.3)], []


# ---------------------------------------------------------------------------- supports, members, loads
def _supports(m, r, supports):
    """Give the supports; return the nodes that are held in every direction by themselves."""
    held = []
    for k, n in enumerate(supports):
        kind = "fixed" if k == 0 else r.one(("fixed", "fixed", "pinned", "roller", "spring", "coupled", "link"))
        if kind == "link" and "ISO" not in m.link_properties:
            m.add_link_property("ISO", (True,) * 6, tuple(r.u(1, 9, 2) * v for v in (1e5, 1e4, 1e4, 1e4, 1e4, 1e4)),
                                dj2=r.u(0, 0.2, 2), dj3=r.u(0, 0.2, 2))
        nd = m.nodes[n]
        if kind == "fixed":
            nd.restraint = FIXED
        elif kind == "pinned":
            nd.restraint = PINNED
        elif kind == "roller":
            nd.restraint = (r.chance(0.3), r.chance(0.3), True, False, False, False)
        elif kind == "spring":
            nd.spring = tuple(r.u(1, 9, 2) * v for v in (1e4, 1e4, 1e5, 1e4, 1e4, 1e4))
        elif kind == "coupled":
            # symmetric and positive definite: strong diagonal
            d = [r.u(2, 9, 2) * 1e4 for _ in range(6)]
            K = [[d[i] if i == j else 0.0 for j in range(6)] for i in range(6)]
            for _ in range(3):
                i = r.n(0, 4)
                j = r.n(i + 1, 5)
                K[i][j] = K[j][i] = r.sign() * r.u(0.5, 3.0, 2) * 1e3
            m.set_coupled_spring(n, K)
        else:
            m.add_link(f"K{k}", n, None, "ISO", angle=r.one((0.0, 30.0, r.u(-90, 90, 1))))
        if kind in ("fixed", "spring", "coupled", "link"):
            held.append(n)
    return held


def _tree(edges, roots):
    """Members that join every node to a held node; these stay without releases."""
    seen, tree = set(roots), set()
    grown = True
    while grown:
        grown = False
        for name, a, b in edges:
            if (a in seen) != (b in seen):
                seen |= {a, b}
                tree.add(name)
                grown = True
    return tree


def _release(r):
    end = lambda: (False,) * 4 + r.one(((False, True), (True, False), (True, True)))
    i, j = r.one(((end(), FREE), (FREE, end()), (end(), end())))
    if r.chance(0.2):
        i = i[:3] + (True,) + i[4:]                        # torsion at one end only
    if r.chance(0.15):
        j = (True,) + j[1:]                                # axial at one end only
    return i, j


def _members(m, r, edges, held):
    tree = _tree(edges, held)
    for name, a, b in edges:
        angle = r.one((0.0, 0.0, 90.0, r.u(-180, 180, 1)))
        ri, rj = _release(r) if name not in tree and r.chance(0.45) else (FREE, FREE)
        mods = None
        if r.chance(0.25):
            mods = tuple(r.u(0.3, 1.2, 2) for _ in range(6)) + (1.0, r.u(0.5, 1.5, 2))
        m.add_frame(name, a, b, _section(m, r), angle, ri, rj, mods)
        L = math.dist(m.nodes[a].xyz, m.nodes[b].xyz)
        if r.chance(0.2):
            m.set_end_offsets(name, r.u(0, 0.08 * L, 3), r.u(0, 0.08 * L, 3), r.one((0.0, 0.5, 1.0, r.u(0, 1, 2))))
        if r.chance(0.08):
            m.add_line_spring(name, r.one(("1", "2", "3", "X", "Y", "Z")), r.u(500, 8000, 0))


def _frame_loads(m, r, case, names, scale=1.0):
    for f in names:
        a = m.frames[f]
        L = math.dist(m.nodes[a.node_i].xyz, m.nodes[a.node_j].xyz)
        what = r.one(("uniform", "partial", "trapezoid", "point", "moment"))
        d = r.one(DIRECTIONS)
        rel = r.chance(0.6)
        s, e = r.u(0, 0.4), r.u(0.55, 1.0)
        if not rel:
            s, e = round(s * L, 3), math.floor(e * L * 1000) / 1000
        q = round(r.sign() * r.u(2, 30, 1) * scale, 3)
        if what == "uniform":
            m.add_distributed_load(case, f, d, q)
        elif what == "partial":
            m.add_distributed_load(case, f, d, q, s, e, rel)
        elif what == "trapezoid":
            m.add_distributed_load(case, f, d, q, s, e, rel, value_end=round(r.u(-20, 30, 1) * scale, 3))
        else:
            x = r.u(0.05, 0.95)
            m.add_point_load(case, f, d, 3 * q, x if rel else round(x * L, 3), rel, moment=what == "moment")


def _some(r, items, low=1, high=4):
    items = list(items)
    return [items.pop(r.n(0, len(items) - 1)) for _ in range(min(r.n(low, high), len(items)))]


def frame_model(seed: int) -> Model:
    r = _Rng(seed)
    family = r.one(("building", "building", "space", "line"))
    m = Model(f"Random frame {seed} ({family})", units="kN-m")
    _sections(m, r)
    edges, supports, floors = {"building": _building, "space": _space, "line": _line}[family](m, r)
    held = _supports(m, r, supports)
    _members(m, r, edges, held)
    if floors and r.chance(0.5):
        for k, floor in enumerate(floors, start=1):
            m.add_diaphragm(f"D{k}", floor)
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LOCAL")
    m.add_load_case("JOINT")
    _frame_loads(m, r, "DEAD", _some(r, m.frames))
    _frame_loads(m, r, "LOCAL", _some(r, m.frames, 3, 8))
    for n in _some(r, m.nodes):
        v = [r.sign() * r.u(1, 60, 1) if r.chance(0.5) else 0.0 for _ in range(6)]
        if any(v):                                         # no load of zero
            m.add_nodal_load("JOINT", n, *v)
    if not m.load_cases["JOINT"].nodal:
        m.add_nodal_load("JOINT", list(m.nodes)[-1], FX=20.0)
    factors = {"DEAD": 1.35, "LOCAL": 1.5}
    if r.chance(0.5):
        m.add_load_case("TEMP")
        for f in _some(r, m.frames):
            m.add_frame_temperature("TEMP", f, r.u(-30, 40, 0), *(r.u(-60, 60, 0) if r.chance(0.5) else 0.0
                                                                 for _ in range(2)))
        factors["TEMP"] = -0.9
    if r.chance(0.4):
        m.add_load_case("SETTLE")
        for n in _some(r, [n.name for n in m.nodes.values() if n.restraint == FIXED], 1, 2):
            m.add_ground_displacement("SETTLE", n, UX=r.u(-0.01, 0.01), UZ=r.u(-0.02, -0.001), RY=r.u(-0.002, 0.002, 4))
        factors["SETTLE"] = 1.0
    if r.chance(0.3):
        m.add_load_case("PDELTA", self_weight=1.0, analysis="nonlinear_static", geometry="p_delta")
        for n in _some(r, m.nodes, 2, 4):
            m.add_nodal_load("PDELTA", n, FX=r.u(-15, 15, 1), FY=r.u(-15, 15, 1), FZ=-r.u(20, 100, 1))
    m.add_combination("C1", factors)
    m.add_combination("C2", {"C1": 0.8, "JOINT": -1.2})
    return m


# ---------------------------------------------------------------------------- shells
def shell_model(seed: int) -> Model:
    r = _Rng(1_000_000 + seed)
    family = ("slab", "slab_beams", "wall", "frame_slab")[seed % 4]
    kind = "thin" if (seed // 4) % 3 else "thick"
    m = Model(f"Random shell {seed} ({family}, {kind})", units="kN-m")
    m.add_material(Material("CONC", r.one((2.7e7, 3.0e7, 3.25e7)), 0.2, weight=25.0, alpha=1.0e-5))
    m.add_section(Section.rectangle("BEAM", "CONC", r.u(0.4, 0.7, 2), r.u(0.25, 0.4, 2)))
    m.add_section(Section.rectangle("COL", "CONC", r.u(0.4, 0.6, 2), r.u(0.3, 0.5, 2)))
    m.add_shell_section("SHELL", "CONC", r.u(0.15, 0.35, 2), kind)
    a, b = r.u(4, 8, 2), r.u(3.5, 7, 2)
    n1, n2 = r.n(4, 8), r.n(4, 8)
    skew = 0.0 if r.chance(0.4) else 0.18
    dx = [r.u(0, skew, 2) * a for _ in range(4)]
    dy = [r.u(0, skew, 2) * b for _ in range(4)]
    plan = [(dx[0], dy[0]), (a - dx[1], dy[1]), (a - dx[2], b - dy[2]), (dx[3], b - dy[3])]
    m.add_load_case("DEAD", self_weight=1.0)
    m.add_load_case("LIVE")
    if family == "wall":
        g = m.mesh_quad("W", [(0, 0, 0), (a, 0, 0), (a - dx[1], 0, b), (dx[0], 0, b)], n1, n2, "SHELL")
        for n in g[0]:
            m.nodes[n].restraint = FIXED
        for n in _some(r, g[-1], 1, 3):
            m.add_nodal_load("LIVE", n, FX=r.u(20, 120, 1), FY=r.u(-10, 10, 1), FZ=-r.u(0, 150, 1))
    else:
        z = 0.0 if family != "frame_slab" else r.u(3, 4.5, 2)
        g = m.mesh_quad("S", [(round(x, 3), round(y, 3), z) for x, y in plan], n1, n2, "SHELL")
        rim = [g[0], [row[-1] for row in g], g[-1][::-1], [row[0] for row in g][::-1]]
        corners = [side[0] for side in rim]
        if family == "slab":
            free_side = r.n(0, 4)                          # 4: held on all sides
            for k, side in enumerate(rim):
                for n in side:
                    if k != free_side:
                        m.nodes[n].restraint = r.one([FIXED]) if k == (free_side + 1) % 4 else (
                            m.nodes[n].restraint if m.nodes[n].restraint == FIXED else (False, False, True) + FREE[3:])
        else:
            for k, side in enumerate(rim):
                for i, (p, q) in enumerate(zip(side, side[1:])):
                    m.add_frame(f"E{k}_{i}", p, q, "BEAM")
        if family == "slab_beams":
            for n in corners:
                m.nodes[n].restraint = FIXED
            if r.chance(0.5):
                for s in m.shells:
                    m.add_area_spring(s, "3", 8000.0)
        if family == "frame_slab":
            for k, n in enumerate(corners):
                nd = m.nodes[n]
                m.add_node(f"F{k}", nd.x, nd.y, 0.0, restraint=FIXED)
                m.add_frame(f"C{k}", f"F{k}", n, "COL", angle=r.one((0.0, 90.0, 30.0)))
            m.add_load_case("WIND")
            m.add_nodal_load("WIND", corners[0], FX=r.u(20, 80, 1), FY=r.u(-40, 40, 1))
    for s in m.shells:
        m.add_shell_load("LIVE", s, "3" if family == "wall" else "Gravity", 4.0 if family != "wall" else 1.5)
    if r.chance(0.3):
        mods = tuple(r.u(0.3, 1.0, 2) for _ in range(8)) + (1.0, r.u(0.8, 1.2, 2))
        for s in m.shells:
            m.set_shell_modifiers(s, mods)
    if r.chance(0.4):
        m.add_load_case("TEMP")
        for s in m.shells:
            m.add_shell_temperature("TEMP", s, 0.0 if family == "slab" else 15.0, 40.0)
    m.add_combination("C1", {c: 1.35 if c == "DEAD" else 1.5 for c in m.load_cases})
    return m
