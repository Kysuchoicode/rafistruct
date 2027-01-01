"""Division of a polygon into four-node elements (roadmap step 13.2).

The polygon is cut into triangles by ear clipping (G.H. Meisters, "Polygons have ears", American Mathematical Monthly
82 (1975) 648-651), taking the best shaped ear first; pairs of triangles that make a good quadrilateral are joined.
If triangles remain, every triangle becomes 3 and every quadrilateral 4 elements through the middles of the edges
and the centre, so neighbours always share whole edges. Last, all elements are divided k x k to the wanted size.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np

FLAT = 1e-6             # distance from the mean plane, relative to the size
WIDEST = 165.0          # largest corner (degrees) of a joined quadrilateral


def _angles(P: np.ndarray) -> List[float]:
    out = []
    for k in range(len(P)):
        a, b = P[k - 1] - P[k], P[(k + 1) % len(P)] - P[k]
        c = float(a @ b) / (float(np.linalg.norm(a) * np.linalg.norm(b)) or 1.0)
        out.append(math.degrees(math.acos(min(1.0, max(-1.0, c)))))
    return out


def _turn(a, b, c) -> float:
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _cross(p, q, r, s) -> bool:
    """Segments p-q and r-s touch or cross."""
    d1, d2, d3, d4 = _turn(r, s, p), _turn(r, s, q), _turn(p, q, r), _turn(p, q, s)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True

    def on(a, b, c, d):
        return d == 0 and min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    return on(r, s, p, d1) or on(r, s, q, d2) or on(p, q, r, d3) or on(p, q, s, d4)


def _triangles(X: np.ndarray, area: float) -> List[Tuple[int, int, int]]:
    left, out = list(range(len(X))), []
    eps = 1e-9 * area
    while len(left) > 3:
        best = None
        for i, b in enumerate(left):
            a, c = left[i - 1], left[(i + 1) % len(left)]
            if _turn(X[a], X[b], X[c]) <= eps:
                continue
            if any(_turn(X[a], X[b], X[p]) >= -eps and _turn(X[b], X[c], X[p]) >= -eps and
                   _turn(X[c], X[a], X[p]) >= -eps for p in left if p not in (a, b, c)):
                continue
            q = min(_angles(X[[a, b, c]]))
            if best is None or q > best[0]:
                best = (q, i, (a, b, c))
        if best is None:
            raise ValueError("The polygon cannot be divided into elements; check the order of its points")
        out.append(best[2])
        del left[best[1]]
    if _turn(X[left[0]], X[left[1]], X[left[2]]) <= eps:
        raise ValueError("The polygon cannot be divided into elements; check the order of its points")
    return out + [tuple(left)]


def _join(X: np.ndarray, tri: List[Tuple[int, int, int]]) -> List[Tuple[int, ...]]:
    """Join pairs of triangles, the most rectangular first."""
    edge: Dict[Tuple[int, int], int] = {}
    for t, c in enumerate(tri):
        for k in range(3):
            edge[c[k], c[(k + 1) % 3]] = t
    pairs = []
    for (a, b), t in edge.items():
        if a < b and (b, a) in edge:
            u = edge[b, a]
            c = next(x for x in tri[t] if x not in (a, b))
            d = next(x for x in tri[u] if x not in (a, b))
            quad = (a, d, b, c)
            if all(_turn(X[quad[k - 1]], X[quad[k]], X[quad[(k + 1) % 4]]) > 0 for k in range(4)):
                ang = _angles(X[list(quad)])
                if max(ang) <= WIDEST:
                    pairs.append((max(abs(v - 90.0) for v in ang), t, u, quad))
    done, out = set(), []
    for _, t, u, quad in sorted(pairs):
        if t not in done and u not in done:
            done |= {t, u}
            out.append(quad)
    return out + [c for t, c in enumerate(tri) if t not in done]


def polygon_quads(points: Sequence[Sequence[float]], size: float = 0.0) -> Tuple[np.ndarray, List[Tuple[int, ...]]]:
    """Divide a plane polygon (points in order around it, not crossing itself) into four-node elements with edges
    not longer than ``size`` (0: as few elements as possible). Returns (nodes n x 3, elements as node indices in
    the sense of the polygon). A convex polygon of 4 points becomes one element, divided if size asks for it."""
    P = np.asarray(points, float).reshape(-1, 3)
    if len(P) < 3:
        raise ValueError("A polygon needs at least 3 points")
    if not np.isfinite(P).all():
        raise ValueError("The coordinates must be finite numbers")
    if not (math.isfinite(size) and size >= 0.0):
        raise ValueError(f"The element size must be >= 0, got {size}")
    L = float(np.linalg.norm(np.ptp(P, axis=0)))
    c = P.mean(0)
    n = sum(np.cross(P[k - 1] - c, P[k] - c) for k in range(len(P)))        # twice the vector area
    area = float(np.linalg.norm(n)) / 2
    if area <= 1e-9 * L * L:
        raise ValueError("The points do not form a surface")
    n = n / np.linalg.norm(n)
    if np.max(np.abs((P - c) @ n)) > FLAT * L:
        raise ValueError("The points of the polygon do not lie in one plane")
    e1 = P[1] - P[0] if np.linalg.norm(P[1] - P[0]) > 0 else P[2] - P[0]
    e1 = e1 / np.linalg.norm(e1)
    X = (P - c) @ np.column_stack([e1, np.cross(n, e1)])
    m = len(X)
    if min(float(np.linalg.norm(X[i] - X[i - 1])) for i in range(m)) <= FLAT * L:
        raise ValueError("Two points of the polygon are the same")
    for i in range(m):
        for j in range(i + 2, m):
            if (i, j) != (0, m - 1) and _cross(X[i], X[i + 1], X[j], X[(j + 1) % m]):
                raise ValueError("The sides of the polygon cross each other")
    if m == 4 and all(_turn(X[k - 1], X[k], X[(k + 1) % 4]) > 1e-9 * area for k in range(4)):
        cells: List[Tuple[int, ...]] = [(0, 1, 2, 3)]
    else:
        cells = _join(X, _triangles(X, area))
    nodes, at = [p for p in P], {}

    def middle(a: int, b: int) -> int:
        key = (min(a, b), max(a, b))
        if key not in at:
            at[key] = len(nodes)
            nodes.append((nodes[a] + nodes[b]) / 2)
        return at[key]

    if any(len(q) == 3 for q in cells):
        fine = []
        for q in cells:
            nodes.append(np.mean([nodes[i] for i in q], axis=0))
            mid = len(nodes) - 1
            fine += [(q[k], middle(q[k], q[(k + 1) % len(q)]), mid, middle(q[k - 1], q[k])) for k in range(len(q))]
        cells = fine
    longest = max(float(np.linalg.norm(nodes[q[k]] - nodes[q[k - 1]])) for q in cells for k in range(4))
    k = max(1, math.ceil(longest / size - 1e-6)) if size > 0 else 1
    if k > 1:
        cells = _divide(nodes, cells, k)
    return np.array(nodes), cells


def _divide(nodes: list, cells: List[Tuple[int, ...]], k: int) -> List[Tuple[int, ...]]:
    """Every element k x k; the points on a common edge are shared."""
    at: Dict[tuple, int] = {}

    def point(key, xyz) -> int:
        if key not in at:
            at[key] = len(nodes)
            nodes.append(xyz)
        return at[key]

    def on_edge(a: int, b: int, i: int) -> int:
        if i in (0, k):
            return b if i else a
        t = i / k
        key = (a, b, i) if a < b else (b, a, k - i)
        return point(key, (1 - t) * nodes[a] + t * nodes[b])

    out = []
    for c, (p, q, r, s) in enumerate(cells):
        grid = {}
        for j in range(k + 1):
            for i in range(k + 1):
                if j == 0:
                    g = on_edge(p, q, i)
                elif j == k:
                    g = on_edge(s, r, i)
                elif i == 0:
                    g = on_edge(p, s, j)
                elif i == k:
                    g = on_edge(q, r, j)
                else:
                    u, v = i / k, j / k
                    g = point(("in", c, i, j), (1 - u) * (1 - v) * nodes[p] + u * (1 - v) * nodes[q] +
                              u * v * nodes[r] + (1 - u) * v * nodes[s])
                grid[i, j] = g
        out += [(grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]) for j in range(k) for i in range(k)]
    return out


def divisions(corners: Sequence[Sequence[float]], size: float) -> Tuple[int, int]:
    """n1, n2 of a quadrilateral for elements not longer than ``size`` along edges 1-2 and 2-3."""
    if not (math.isfinite(size) and size > 0.0):
        raise ValueError(f"The element size must be > 0, got {size}")
    P = np.asarray(corners, float)
    d = [float(np.linalg.norm(P[(k + 1) % 4] - P[k])) for k in range(4)]
    return tuple(max(1, math.ceil(max(d[k], d[k + 2]) / size - 1e-6)) for k in (0, 1))


def crossings(P: np.ndarray, tol: float) -> np.ndarray:
    """Points where segments P[k] = (start, end) meet inside at least one of the two, shape (n, 3)."""
    P = np.asarray(P, float).reshape(-1, 2, 3)
    if len(P) < 2:
        return np.zeros((0, 3))
    d = P[:, 1] - P[:, 0]
    L = np.linalg.norm(d, axis=1)
    e = d / L[:, None]
    lo, hi = P.min(axis=1) - tol, P.max(axis=1) + tol
    out = []
    for i in range(len(P) - 1):
        j = np.arange(i + 1, len(P))
        j = j[(lo[j] <= hi[i]).all(axis=1) & (hi[j] >= lo[i]).all(axis=1)]
        c = e[j] @ e[i]
        s2 = 1.0 - c * c
        j, c, s2 = j[s2 > 1e-12], c[s2 > 1e-12], s2[s2 > 1e-12]        # parallel lines have no crossing
        if not len(j):
            continue
        w = P[j, 0] - P[i, 0]               # nearest points of two lines: x on i, y on j
        wi, wj = w @ e[i], (w * e[j]).sum(axis=1)
        x = (wi - c * wj) / s2
        y = (c * wi - wj) / s2
        p, q = P[i, 0] + np.outer(x, e[i]), P[j, 0] + y[:, None] * e[j]
        ok = (np.linalg.norm(p - q, axis=1) <= tol) & (x >= -tol) & (x <= L[i] + tol) & (y >= -tol) & (y <= L[j] + tol)
        inner = ((x > tol) & (x < L[i] - tol)) | ((y > tol) & (y < L[j] - tol))
        out.append(p[ok & inner])
    return np.vstack(out) if out else np.zeros((0, 3))
