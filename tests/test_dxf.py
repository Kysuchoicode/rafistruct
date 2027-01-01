"""DXF import and export (ROADMAP 13.4).

References: the group codes of the DXF Reference of Autodesk, typed by hand here; geometry; the closed form of a cantilever
and equality with the model that was written. Files of this program were also opened with ezdxf (audit without errors).
"""
import numpy as np
import pytest

from rafistruct import FIXED, Analysis
from rafistruct import dxf
from rafistruct.gui import templates as T
from rafistruct.gui.document import Document, Grid
from rafistruct.gui.drawing import add_drawing


def _file(tmp_path, entities, header="", encoding="utf-8"):
    """entities: text "code value" pairs, one per line."""
    pairs = f"0 SECTION\n2 HEADER\n{header}0 ENDSEC\n0 SECTION\n2 ENTITIES\n{entities}\n0 ENDSEC\n0 EOF\n"
    p = tmp_path / "a.dxf"
    p.write_bytes("".join("{}\r\n{}\r\n".format(*x.split(" ", 1)) for x in pairs.splitlines() if x).encode(encoding))
    return str(p)


LINE = "0 LINE\n8 {}\n10 {}\n20 {}\n30 {}\n11 {}\n21 {}\n31 {}\n"


def test_read_lines_and_faces(tmp_path):
    f = _file(tmp_path, LINE.format("CỘT", 0, 0, 0, 0, 0, 3000) + """0 3DFACE
8 SAN
10 0
20 0
30 0
11 1
21 0
31 0
12 1
22 2
32 0
13 1
23 2
33 0
0 LWPOLYLINE
8 DAM
90 3
70 1
38 5
10 0
20 0
10 4
20 0
42 0.5
10 4
20 3
0 CIRCLE
8 TRUC
10 0
20 0
40 1
0 LINE
8 KHUNG
67 1
10 0
20 0
11 1
21 1""", "9 $INSUNITS\n70 4\n")
    d = dxf.read(f)
    assert d.unit == "mm"
    assert ("CỘT", (0, 0, 0), (0, 0, 3000)) in d.lines
    assert d.faces == [("SAN", [(0, 0, 0), (1, 0, 0), (1, 2, 0)])]
    # the side with a bulge is an arc: named, not drawn as a straight line
    assert [x[1:] for x in d.lines if x[0] == "DAM"] == [((0, 0, 5), (4, 0, 5)), ((4, 3, 5), (0, 0, 5))]
    assert dict(d.skipped) == {("arc of a LWPOLYLINE", "DAM"): 1, ("CIRCLE", "TRUC"): 1, ("LINE in a layout", "KHUNG"): 1}
    assert d.layers() == {"CỘT": (1, 0), "DAM": (2, 0), "SAN": (0, 1)}


def test_old_polylines_and_meshes(tmp_path):
    def v(x, y, z, flag, more=""):
        return f"0 VERTEX\n8 L\n10 {x}\n20 {y}\n30 {z}\n70 {flag}\n{more}"
    f = _file(tmp_path, "0 POLYLINE\n8 L\n66 1\n70 8\n" + v(0, 0, 0, 32) + v(1, 0, 2, 32) + v(1, 1, 3, 32) + "0 SEQEND\n"
              + "0 POLYLINE\n8 M\n66 1\n70 64\n71 4\n72 1\n" + v(0, 0, 0, 192) + v(1, 0, 0, 192) + v(1, 1, 0, 192)
              + v(0, 1, 0, 192) + v(0, 0, 0, 128, "71 1\n72 -2\n73 3\n74 4\n") + "0 SEQEND\n"
              + "0 POLYLINE\n8 G\n66 1\n70 16\n71 2\n72 3\n" + "".join(v(i, j, 0, 64) for i in range(2) for j in range(3))
              + "0 SEQEND")
    d = dxf.read(f)
    assert d.lines == [("L", (0, 0, 0), (1, 0, 2)), ("L", (1, 0, 2), (1, 1, 3))]
    assert d.faces[0] == ("M", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
    assert [n for n, _ in d.faces] == ["M", "G", "G"] and not d.skipped


def test_object_coordinates(tmp_path):
    """A polyline drawn in the front plane (normal -Y): its X, Y are the world X, Z."""
    f = _file(tmp_path, "0 LWPOLYLINE\n8 A\n90 2\n70 0\n38 0\n10 2\n20 3\n10 5\n20 7\n210 0\n220 -1\n230 0")
    (_, a, b), = dxf.read(f).lines
    assert np.allclose((a, b), ((2, 0, 3), (5, 0, 7)), atol=1e-12)


@pytest.mark.parametrize("raw, text", [(b"AutoCAD Binary DXF\r\n\x1a\x00", "binary"), (b"AC1032\x00\x00", "DWG"),
                                       (b"hello\nworld\n", "Not a DXF"), (b"", "no sections"),
                                       (b"  0\nSECTION\n  2\nENTITIES\n  0\nLINE\n 10\nabc\n  0\nENDSEC\n", "number")])
def test_files_that_cannot_be_read(tmp_path, raw, text):
    p = tmp_path / "x.dxf"
    p.write_bytes(raw)
    with pytest.raises(ValueError, match=text):
        dxf.read(str(p))


def test_old_code_page(tmp_path):
    f = _file(tmp_path, LINE.format("Đà", 0, 0, 0, 1, 0, 0), "9 $DWGCODEPAGE\n3 ANSI_1258\n", "cp1258")
    assert "Đà" in dxf.read(f).layers()


def test_written_model_read_again_gives_the_same_results(tmp_path):
    doc = T.frame_3d(2, 6, 1, 5, 2, 3.5, slabs=True, mesh=2)
    m = doc.model
    f = str(tmp_path / "m.dxf")
    layers = dxf.write(f, m)
    back = T.blank(Grid.from_spacing(1, 1, 1, 1, 1, 1))
    d = dxf.read(f)
    with back.edit():
        rep = add_drawing(back, d, "m", {v: k for k, v in layers.items()}, {v: k for k, v in layers.items()})
        for n in back.model.nodes.values():
            if abs(n.z) < 1e-9:
                n.restraint = FIXED
    b = back.model
    assert (rep.frames, rep.shells, len(b.frames), len(b.nodes)) == (len(m.frames), len(m.shells), len(m.frames), len(m.nodes))
    assert not rep.skipped
    x, y = Analysis(m).run(), Analysis(b).run()
    for n in m.nodes.values():
        assert np.allclose(x.displacement("DEAD", n.name), y.displacement("DEAD", b.find_node(*n.xyz)), rtol=1e-9, atol=1e-12)
    assert np.allclose(x.base_reaction("DEAD"), y.base_reaction("DEAD"), rtol=1e-9, atol=1e-8)


def test_units_plane_origin_and_connection(tmp_path):
    """Elevation in mm, far from the origin: a beam on two columns, a hanger that ends in the middle of the beam."""
    o = 1e6
    e = "".join(LINE.format(layer, o + x1, o + y1, 0, o + x2, o + y2, 0) for layer, x1, y1, x2, y2 in (
        ("C", 0, 0, 0, 3000), ("C", 6000, 0, 6000, 3000), ("B", 0, 3000, 6000, 3000), ("H", 3000, 3000, 3000, 2000),
        ("B", 6000, 3000, 0, 3000), ("X", 0, 0, 1, 1)))
    d = dxf.read(_file(tmp_path, e))
    doc = T.blank(Grid.from_spacing(1, 1, 1, 1, 1, 1))
    with doc.edit():
        rep = add_drawing(doc, d, "mm", {"C": "COL40x40", "B": "BEAM30x60", "H": "BEAM30x60", "X": None}, {},
                          "drawing Y becomes Z (elevation XZ)", True)
    m = doc.model
    assert (rep.frames, len(m.frames), len(m.nodes)) == (4, 5, 6)       # the beam is divided at the hanger
    assert {tuple(np.round(n.xyz, 9)) for n in m.nodes.values()} == {(0, 0, 0), (0, 0, 3), (6, 0, 0), (6, 0, 3), (3, 0, 3), (3, 0, 2)}
    assert dict(rep.skipped) == {("line drawn twice", "B"): 1, ("line of a layer left out", "X"): 1}
    with pytest.raises(ValueError, match="at least one layer"):
        add_drawing(doc, d, "mm", {}, {})


def test_drawing_joins_the_open_model(tmp_path):
    doc = T.frame_2d(1, 6.0, 1, 3.0)
    n = len(doc.model.nodes)
    d = dxf.read(_file(tmp_path, LINE.format("K", 0, 0, 3, 6, 0, 0)))
    with doc.edit():
        add_drawing(doc, d, "m", {"K": "BEAM30x60"}, {})
    assert len(doc.model.nodes) == n and len(doc.model.frames) == 4


def test_layer_names():
    got = dxf.layer_names(["Dầm 30x60", "DAM 30X60", "a" * 40, "a" * 41, "0"])
    assert len(set(got.values())) == 5 and all(len(v) <= 31 and v.isascii() and v != "0" for v in got.values())
    with pytest.raises(ValueError, match="no frames"):
        dxf.write("x.dxf", Document().model)
