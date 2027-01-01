"""Named property sets in the model file (ROADMAP 16.1). References: the values entered; the results of a beam whose factors were
entered directly; closed form of the deflection."""
import json

import pytest

from rafistruct import Analysis, Material, Model, Section
from rafistruct.model import FILE_FORMAT

CRACKED = (1.0, 1.0, 1.0, 0.1, 0.35, 0.35, 1.0, 1.0)
SLAB = (1.0,) * 3 + (0.25,) * 3 + (1.0,) * 4
PINS = ((False,) * 6, (False, False, False, False, True, True))


def _beam():
    m = Model("sets", "kN-m")
    m.add_material(Material("C", 3e7, 0.2, 25.0))
    m.add_section(Section("R", "C", 0.18, 1.35e-3, 5.4e-3, 1e-3, 0.0, 0.0))     # no shear deformation
    m.add_node("A", 0, 0, 0, restraint=(True,) * 6)
    m.add_node("B", 4, 0, 0)
    m.add_frame("F", "A", "B", "R")
    m.add_load_case("Q")
    m.add_nodal_load("Q", "B", FZ=-10.0)
    return m


def test_sets_are_kept_in_the_file():
    m = _beam()
    assert "property_sets" not in m.to_dict()
    m.set_property_set("frame_modifiers", "Cracked beam", CRACKED)
    m.set_property_set("shell_modifiers", "Cracked slab", SLAB)
    m.set_property_set("frame_releases", "Pin j", PINS)
    d = json.loads(json.dumps(m.to_dict()))
    assert d["format"] == FILE_FORMAT == 13
    assert Model.from_dict(d).property_sets == {"frame_modifiers": {"Cracked beam": CRACKED},
                                                "shell_modifiers": {"Cracked slab": SLAB}, "frame_releases": {"Pin j": PINS}}


def test_file_of_format_12_opens():
    d = {**_beam().to_dict(), "format": 12}
    assert Model.from_dict(d).property_sets == {"frame_modifiers": {}, "shell_modifiers": {}, "frame_releases": {}}


def test_a_set_changes_nothing_until_it_is_assigned():
    """Cantilever: deflection P L^3 / (3 E I3), divided by the factor of I3 once it is assigned."""
    m = _beam()
    m.set_property_set("frame_modifiers", "Cracked", CRACKED)
    u = 10.0 * 4 ** 3 / (3 * 3e7 * 5.4e-3)
    a = Analysis(m).run()
    assert a.displacement("Q", "B")[2] == pytest.approx(-u, rel=1e-9)
    assert a.base_reaction("Q")[2] == pytest.approx(10.0, rel=1e-9)
    m.set_frame_modifiers("F", m.property_sets["frame_modifiers"]["Cracked"])
    a = Analysis(m).run()
    assert a.displacement("Q", "B")[2] == pytest.approx(-u / 0.35, rel=1e-9)


@pytest.mark.parametrize("kind, name, values, text", [
    ("frame_modifiers", "X", (1.0,) * 7, "Property set 'X': 8 property modifiers"),
    ("frame_modifiers", "X", (0.0,) + (1.0,) * 7, "Property set 'X': modifier A must be > 0"),
    ("shell_modifiers", "X", (1.0,) * 8, "Property set 'X': 10 property modifiers"),
    ("frame_releases", "X", ((True,) * 6,), "Property set 'X': 6 values"),
    ("frame_modifiers", " ", CRACKED, "needs a name"),
    ("links", "X", CRACKED, "kind 'links' is not one of")])
def test_wrong_sets_are_refused(kind, name, values, text):
    with pytest.raises(ValueError, match=text):
        Model().set_property_set(kind, name, values)
