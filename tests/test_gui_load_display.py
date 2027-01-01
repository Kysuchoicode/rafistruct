"""Display > Assigned Loads (ROADMAP 16.11).

References: values by hand (a pressure 25 (4 - z), sums of trapezoids) and statics: the integral of the drawn
values is the total load, which the analysis finds from its reactions.
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis, Material, Model, Section
from rafistruct.gui import load_display as LD
from rafistruct.gui.document import Document, Grid


@pytest.fixture
def doc():
    """Wall 6 x 4 m in the plane XZ, 6 x 5 shells, and a beam of 6 m beside it."""
    m = Model("wall", units="kN-m")
    m.add_material(Material("C", 3e7, 0.2))
    m.add_section(Section.rectangle("S", "C", 0.3, 0.5))
    m.add_shell_section("W", "C", 0.3)
    m.add_joint_pattern("H")
    for i in range(7):
        for k in range(6):
            m.add_node(f"n{i}_{k}", i, 0, 0.8 * k, **({"restraint": FIXED} if k == 0 else {}))
            m.nodes[f"n{i}_{k}"].patterns["H"] = 4 - 0.8 * k
    for i in range(6):
        for k in range(5):
            m.add_shell(f"a{i}_{k}", [f"n{i}_{k}", f"n{i + 1}_{k}", f"n{i + 1}_{k + 1}", f"n{i}_{k + 1}"], "W")
    m.add_node("e0", 0, 4, 4, FIXED)
    m.add_node("e1", 6, 4, 4)
    m.add_frame("B", "e0", "e1", "S")
    m.add_load_case("Q")
    d = Document(m)
    d.grid = Grid([0, 6], [0, 4], [0, 4])
    d.grid.normalize()
    return d


def _areas(m):
    out = {}
    for s in m.shells.values():
        X = np.array([m.nodes[n].xyz for n in s.nodes])
        out[s.name] = np.linalg.norm(np.cross(X[2] - X[0], X[3] - X[1])) / 2
    return out


def _balanced(m, load):
    """Reactions = total load = the load found from the drawn values."""
    a = Analysis(m).run()
    assert np.allclose(np.array(a.base_reaction("Q"))[:3], -np.array(load), rtol=1e-9, atol=1e-9 * np.linalg.norm(load))


def test_pressure_of_every_shell(doc):
    m = doc.model
    for s in m.shells:
        m.add_shell_pressure("Q", s, "top", 25.0, "H")
    q = {s: v["top"] for s, v in LD.pressures(m, m.load_cases["Q"]).items()}
    assert len(q) == 30
    for i in range(6):
        for k, middle in enumerate((90.0, 70.0, 50.0, 30.0, 10.0)):
            v = q[f"a{i}_{k}"]
            assert LD.centre(v) == pytest.approx(middle, rel=1e-12)
            assert v == pytest.approx((middle + 10, middle + 10, middle - 10, middle - 10), rel=1e-12, abs=1e-12) and LD.varies(v)
    area = _areas(m)
    total = sum(LD.centre(v) * area[s] for s, v in q.items())
    assert total == pytest.approx(25 * 4 ** 2 / 2 * 6, rel=1e-12)
    _balanced(m, (0, total, 0))             # axis 3 is -Y, a pressure on the top acts along +Y


def test_loads_on_one_shell_are_added(doc):
    m, lc = doc.model, doc.model.load_cases["Q"]
    m.add_shell_load("Q", "a0_0", "Gravity", 5.0)
    m.add_shell_load("Q", "a0_0", "Z", 2.0)
    m.add_shell_load("Q", "a0_0", "X", 1.5)
    m.add_shell_load("Q", "a1_0", "Z", -4.0)
    m.add_shell_load("Q", "a2_0", "X", 0.3)
    m.add_shell_load("Q", "a2_0", "X", -0.1)
    m.add_shell_load("Q", "a2_0", "X", -0.2)
    q = LD.uniform_loads(lc)
    assert q == {"a0_0": {"Gravity": 3.0, "X": 1.5}, "a1_0": {"Z": -4.0}}
    assert LD.directions_in(lc) == ["Gravity", "X", "Z"]
    _balanced(m, (1.5 * 0.8, 0, -(3 + 4) * 0.8))
    m.add_shell_pressure("Q", "a0_0", "top", 7.0)
    m.add_shell_pressure("Q", "a0_0", "top", -2.0)
    m.add_shell_pressure("Q", "a0_0", "bottom", 1.0)
    assert LD.pressures(m, lc) == {"a0_0": {"top": (5.0,) * 4, "bottom": (1.0,) * 4}}


def test_line_loads_are_added(doc):
    """A triangle with 12 in the middle, in two parts, on 5 over the length: 5, 17, 5; and a part in metres."""
    m, lc = doc.model, doc.model.load_cases["Q"]
    m.add_distributed_load("Q", "B", "Gravity", 0.0, 0.0, 0.5, value_end=12.0)
    m.add_distributed_load("Q", "B", "Gravity", 12.0, 0.5, 1.0, value_end=0.0)
    m.add_distributed_load("Q", "B", "Z", -5.0)
    m.add_distributed_load("Q", "B", "X", 3.0, 1.5, 3.0, relative=False)
    lines = LD.line_loads(doc, lc)
    assert lines == {("B", "Gravity"): [LD.Segment(0.0, 0.5, 5.0, 17.0), LD.Segment(0.5, 1.0, 17.0, 5.0)],
                     ("B", "X"): [LD.Segment(0.25, 0.5, 3.0, 3.0)]}
    total = {d: sum((s.va + s.vb) / 2 * (s.b - s.a) * 6 for s in v) for (_, d), v in lines.items()}
    assert total == pytest.approx({"Gravity": 66.0, "X": 4.5}, rel=1e-12)
    _balanced(m, (4.5, 0, -66.0))


def test_line_loads_with_a_step_a_gap_and_a_straight_joint(doc):
    m, lc = doc.model, doc.model.load_cases["Q"]
    for a, b, va, vb in ((0.0, 0.25, 0.0, 2.0), (0.25, 0.5, 2.0, 4.0), (0.5, 0.75, 1.0, 1.0)):
        m.add_distributed_load("Q", "B", "2", va, a, b, value_end=vb)
    m.add_distributed_load("Q", "B", "3", 2.0, 0.0, 1.0)
    m.add_distributed_load("Q", "B", "3", -2.0, 0.25, 0.5)
    lines = LD.line_loads(doc, lc)
    assert lines["B", "2"] == [LD.Segment(0.0, 0.5, 0.0, 4.0), LD.Segment(0.5, 0.75, 1.0, 1.0)]
    assert lines["B", "3"] == [LD.Segment(0.0, 0.25, 2.0, 2.0), LD.Segment(0.5, 1.0, 2.0, 2.0)]


def test_joints_points_and_temperatures(doc):
    m, lc = doc.model, doc.model.load_cases["Q"]
    m.add_nodal_load("Q", "e1", FX=3.0, MY=1.0)
    m.add_nodal_load("Q", "e1", FX=-1.0, FZ=-2.0)
    assert LD.joint_loads(lc) == {"e1": [2.0, 0.0, -2.0, 0.0, 1.0, 0.0]}
    m.add_point_load("Q", "B", "Gravity", 10.0, 0.5)
    m.add_point_load("Q", "B", "Z", -4.0, 3.0, relative=False)
    m.add_point_load("Q", "B", "3", 6.0, 0.25, moment=True)
    assert LD.point_loads(doc, lc, False) == [("B", "Gravity", 0.5, 14.0)]
    assert LD.point_loads(doc, lc, True) == [("B", "3", 0.25, 6.0)]
    m.nodes["e0"].patterns["H"], m.nodes["e1"].patterns["H"] = 1.0, 3.0
    m.add_frame_temperature("Q", "B", 10.0, pattern="H")
    m.add_frame_temperature("Q", "B", 5.0)
    assert LD.frame_temperatures(m, lc, "frame_temperature") == {"B": (15.0, 35.0)}
    assert LD.frame_temperatures(m, lc, "frame_gradient_2") == {}
    m.add_shell_temperature("Q", "a0_4", 0.0, 20.0, pattern="H")
    assert LD.shell_temperatures(m, lc, LD.SHELL_GRADIENT)["a0_4"] == pytest.approx((16.0, 16.0, 0.0, 0.0), abs=1e-12)
    assert LD.types_in(doc, "Q") == {LD.ALL, LD.JOINT, LD.FRAME_FORCES, LD.FRAME_MOMENTS, "frame_temperature", LD.SHELL_GRADIENT}


def test_contours_show_one_load(doc):
    m, lc = doc.model, doc.model.load_cases["Q"]
    m.add_shell_load("Q", "a0_0", "Gravity", 5.0)
    o = LD.LoadDisplay(LD.SHELL_UNIFORM, contours=True).check()
    assert LD.contour_values(m, lc, o) == {"a0_0": (5.0,) * 4}
    m.add_shell_load("Q", "a1_0", "X", 2.0)
    with pytest.raises(ValueError, match="choose Gravity or X"):
        LD.contour_values(m, lc, o)
    o.direction = "X"
    assert LD.contour_values(m, lc, o) == {"a1_0": (2.0,) * 4}
    with pytest.raises(ValueError, match="Contours show one type"):
        LD.LoadDisplay(contours=True).check()
    with pytest.raises(ValueError, match="Load type 'snow'"):
        LD.LoadDisplay("snow").check()


# --- the drawing itself: what is given to the plotter, without a window ---------------------------------------------
class _View:
    """Takes the place of a view window: the visible objects, and it keeps what is drawn."""

    def __init__(self, doc, **options):
        m = doc.model
        self.doc, self.loads, self.drawn, self._gs = doc, LD.LoadDisplay(**options), {}, 0.1
        self._pick_nodes = [(n, np.array(v.xyz)) for n, v in m.nodes.items()]
        self._pick_frames = [(n, np.array([m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz])) for n, f in m.frames.items()]
        self._pick_shells = [(n, np.array([m.nodes[x].xyz for x in s.nodes])) for n, s in m.shells.items()]

    def _case(self):
        return "Q"

    def paint(self, what):
        return "red"

    def add_mesh(self, mesh, name, **kw):
        self.drawn[name] = mesh

    def add_text(self, text, name, **kw):
        self.drawn[name] = text

    def add_point_labels(self, points, texts, name, **kw):
        self.drawn[name] = list(zip(map(tuple, np.round(points, 6)), texts))


def _draw(doc, **options):
    from rafistruct.gui.load_drawing import LoadDrawing
    from rafistruct.gui.viewer import _fmt
    drawing = LoadDrawing(_View(doc, **options), _fmt)
    drawing.draw()
    return drawing, drawing.view.drawn


def test_arrows_follow_the_pressure(doc):
    pytest.importorskip("pyvistaqt", exc_type=ImportError)
    m = doc.model
    for i in range(6):
        for k in range(5):
            m.add_shell_pressure("Q", f"a{i}_{k}", "top", 10.0 * (k + 1))
    drawing, drawn = _draw(doc)
    assert np.allclose(sorted(v[1] for v in drawing.arrows), np.repeat([0.2, 0.4, 0.6, 0.8, 1.0], 6), rtol=1e-12)
    assert np.allclose(np.array(drawing.arrows)[:, [0, 2]], 0)
    assert dict(drawn["load_labels"])[0.5, 0.0, 0.4] == "10.00" and dict(drawn["load_labels"])[5.5, 0.0, 3.6] == "50.00"
    assert len(drawn["load_labels"]) == 30 and "10.00 to 50.00 kN/m²" in drawn["load_legend"]


def test_values_at_the_corners_and_two_loads_on_a_shell(doc):
    pytest.importorskip("pyvistaqt", exc_type=ImportError)
    m = doc.model
    m.add_shell_pressure("Q", "a0_0", "top", 25.0, "H")
    m.add_shell_load("Q", "a0_0", "Gravity", 5.0)
    drawing, drawn = _draw(doc)
    assert [t for _, t in drawn["load_labels"]] == ["5.00 (Gravity), 90.00 (top)"] and len(drawing.arrows) == 5
    drawing, drawn = _draw(doc, type=LD.SHELL_PRESSURE, corners=True)
    assert [t for _, t in drawn["load_labels"]] == ["100.00", "100.00", "80.00", "80.00"]
    assert np.allclose([v[1] for v in drawing.arrows], [1.0, 1.0, 0.8, 0.8], rtol=1e-12)
    assert "load_labels" not in _draw(doc, values=False)[1]


def test_outline_and_end_values_of_a_line_load(doc):
    pytest.importorskip("pyvistaqt", exc_type=ImportError)
    m = doc.model
    m.add_distributed_load("Q", "B", "Gravity", 5.0, value_end=20.0)
    m.add_nodal_load("Q", "e1", FX=3.0)
    drawing, drawn = _draw(doc, type=LD.FRAME_FORCES)
    heights = drawing.lines[0][:, 2] - 4.0
    assert np.allclose(heights, [0, 0.25 * drawing.L, drawing.L, 0], rtol=1e-12)
    assert [t for _, t in drawn["load_labels"]] == ["FX=3.00", "5.00 (Gravity)", "20.00 (Gravity)"]
    assert len(_draw(doc, type=LD.FRAME_FORCES, joint_loads=False)[1]["load_labels"]) == 2
