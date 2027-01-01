"""Model tree and truss templates (ROADMAP 13.12). References: method of sections and method of joints."""
import numpy as np
import pytest

from rafistruct import Analysis
from rafistruct.gui import templates as T
from rafistruct.gui.outline import objects_of, outline, structure_type


@pytest.mark.parametrize("kind", T.TRUSS_KINDS)
def test_truss(kind):
    """Load P on every inner bottom node of a truss of n panels: middle bottom chord N = M / h (Warren: at the top node
    above the panel), end reaction (n - 1) P / 2; the truss is statically determinate and all forces are axial."""
    n, a, h, P = 6, 2.0, 1.5, 10.0
    doc = T.truss_2d(kind, n, a, h)
    m = doc.model
    assert len(m.frames) + 3 == 2 * len(m.nodes)
    for i in range(1, n):
        m.add_nodal_load("LIVE", m.find_node(i * a, 0, 0), FZ=-P)
    r = Analysis(m).run(["LIVE"])
    R = (n - 1) * P / 2
    assert np.allclose(r.base_reaction("LIVE")[:3], (0, 0, (n - 1) * P), atol=1e-9)
    assert np.isclose(r.reaction("LIVE", m.find_node(0, 0, 0))[2], R, rtol=1e-12)

    def N(p, q):
        p, q = m.find_node(*p), m.find_node(*q)
        f = next(f for f in m.frames.values() if {f.node_i, f.node_j} == {p, q})
        F = r.frame_forces_at("LIVE", f.name, 0.4)
        assert np.allclose(F[1:], 0.0, atol=1e-9)
        return F[0]

    # bottom chord between nodes 2 and 3 (x = 4 to 6 m): moment about the top node above node 2
    x, top = 2 * a, h
    if kind == "Triangular roof":
        top = h * 2 / 3
    M = R * x - P * a
    if kind == "Howe":          # the diagonal of this panel meets the top chord above node 3
        x, M = 3 * a, R * 3 * a - P * a * (2 + 1)
    if kind == "Warren":
        x = 2.5 * a
        M = R * x - P * (1.5 + 0.5) * a
    assert np.isclose(N((2 * a, 0, 0), (3 * a, 0, 0)), M / top, rtol=1e-9)
    if kind in ("Pratt", "Howe"):   # diagonal of the first panel carries the shear R
        d = np.hypot(a, h) / h * R
        got = N((0, 0, h), (a, 0, 0)) if kind == "Pratt" else N((0, 0, 0), (a, 0, h))
        assert np.isclose(got, d if kind == "Pratt" else -d, rtol=1e-9)


def test_truss_input():
    with pytest.raises(ValueError, match="even"):
        T.truss_2d("Pratt", 5, 2.0, 2.0)
    with pytest.raises(ValueError, match="not one of"):
        T.truss_2d("X", 4, 2.0, 2.0)


def _find(entries, text):
    for e in entries:
        if e.text.startswith(text):
            return e
        found = _find(e.children, text)
        if found:
            return found


def test_outline_lists_the_model():
    doc = T.frame_3d(2, 6, 1, 5, 2, 3.5, slabs=True, mesh=2)
    m = doc.model
    m.add_group("G", frames=[next(iter(m.frames))])
    m.add_combination("U1", {"DEAD": 1.35})
    m.add_combination("E", {"U1": 1.0}, kind="envelope")
    tree = outline(doc)
    assert [e.text.split(" (")[0] for e in tree] == ["Project", "Properties", "Structural Objects", "Groups", "Loads"]
    assert {e.name for e in _find(tree, "Frame Sections").children} == set(m.sections)
    assert [e.text for e in _find(tree, "Load Combinations").children] == ["U1", "E (envelope)"]
    assert _find(tree, "Structure type").text == "Structure type: Space frame"
    frames = _find(tree, "Frames (")
    assert frames.text == f"Frames ({len(m.frames)})"
    parts = [objects_of(doc, e.action, e.name) for e in frames.children]
    assert set().union(*parts) == {("frame", f) for f in m.frames} and sum(map(len, parts)) == len(m.frames)
    s = _find(tree, "Supports")
    assert len(objects_of(doc, s.action)) == 6
    g = _find(tree, "Groups").children[0]
    assert objects_of(doc, g.action, g.name) == {("frame", next(iter(m.frames)))}


def test_structure_type():
    assert structure_type((True, False, True, False, True, False)) == "Plane frame (XZ)"
    assert structure_type((True, False, True, False, True, True)) == "Other"
