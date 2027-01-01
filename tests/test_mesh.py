"""Division of polygons into four-node elements (ROADMAP step 13.2).

Reference: geometry. The elements must cover the polygon (area by the shoelace formula of the given points), be convex,
and share whole edges (every inner edge belongs to two elements, every outer one lies on the polygon).
"""
from collections import Counter

import numpy as np
import pytest

from rafistruct.mesh import divisions, polygon_quads

SHAPES = {
    "triangle": [(0, 0), (6, 0), (1, 5)],
    "quadrilateral": [(0, 0), (6, 0), (7, 4), (0, 5)],
    "arrow": [(0, 0), (6, 0), (1.5, 1.5), (0, 6)],
    "L": [(0, 0), (8, 0), (8, 3), (3, 3), (3, 7), (0, 7)],
    "U": [(0, 0), (9, 0), (9, 6), (6, 6), (6, 2), (3, 2), (3, 6), (0, 6)],
    "point on a side": [(0, 0), (3, 0), (6, 0), (6, 4), (0, 4)],
    "octagon": [(4 * np.cos(a), 4 * np.sin(a)) for a in np.arange(8) * np.pi / 4],
}


def _area(X):
    return 0.5 * sum(X[k - 1][0] * X[k][1] - X[k - 1][1] * X[k][0] for k in range(len(X)))


@pytest.mark.parametrize("name", SHAPES)
@pytest.mark.parametrize("size", [0.0, 0.7])
@pytest.mark.parametrize("sense", [1, -1])
def test_elements_cover_the_polygon_and_fit(name, size, sense):
    X = np.array(SHAPES[name], float)[::sense]
    Q = np.array([[0.6, 0.8, 0.0], [0.0, 0.0, 1.0]])             # a vertical plane that is not along an axis
    P, cells = polygon_quads(X @ Q + [1.0, 2.0, 3.0], size)
    assert np.allclose((P - [1, 2, 3]) @ np.cross(*Q), 0.0, atol=1e-12)
    U = (P - [1, 2, 3]) @ Q.T
    total = 0.0
    for c in cells:
        assert len(set(c)) == 4
        E = sense * np.array([_area(U[[c[k - 1], c[k], c[(k + 1) % 4]]]) for k in range(4)])
        assert E.min() > 0                                          # convex, in the sense of the polygon
        total += sense * _area(U[list(c)])
        if size:
            assert max(np.linalg.norm(U[c[k]] - U[c[k - 1]]) for k in range(4)) <= size * (1 + 1e-6)
    assert total == pytest.approx(abs(_area(X)), rel=1e-12)
    edges = Counter(frozenset((c[k - 1], c[k])) for c in cells for k in range(4))
    assert max(edges.values()) <= 2
    rim = sum(np.linalg.norm(np.subtract(*U[list(e)])) for e, n in edges.items() if n == 1)
    assert rim == pytest.approx(sum(np.linalg.norm(X[k] - X[k - 1]) for k in range(len(X))), rel=1e-9)
    assert len({tuple(np.round(u, 9)) for u in U}) == len(U)


def test_few_elements_where_possible():
    assert len(polygon_quads([(0, 0, 0), (6, 0, 0), (6, 4, 0), (0, 4, 0)])[1]) == 1
    assert len(polygon_quads([(x, y, 0) for x, y in SHAPES["L"]])[1]) == 2
    assert divisions([(0, 0, 0), (6, 0, 0), (6, 4, 0), (0, 4, 0)], 1.0) == (6, 4)
    assert divisions([(0, 0, 0), (6.1, 0, 0), (6, 4, 0), (0, 4, 0)], 1.0) == (7, 5)


def test_input_errors():
    for pts, text in (([(0, 0, 0), (4, 4, 0), (4, 0, 0), (0, 3, 0)], "cross each other"),
                      ([(0, 0, 0), (4, 0, 0), (4, 4, 1), (0, 4, 0), (-1, 2, 0)], "one plane"),
                      ([(0, 0, 0), (1, 0, 0), (2, 0, 0)], "do not form a surface"),
                      ([(0, 0, 0), (1, 0, 0)], "at least 3"),
                      ([(0, 0, 0), (1, 0, 0), (1, 0, 0), (0, 1, 0)], "the same")):
        with pytest.raises(ValueError, match=text):
            polygon_quads(pts)
