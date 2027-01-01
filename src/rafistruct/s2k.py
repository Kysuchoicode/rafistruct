"""SAP2000 text files (.s2k, and the .$2k that SAP2000 writes beside a model): import and export (ROADMAP 13.4).

A file is a list of tables; a row is a list of Field=Value; a row that ends with " _" goes on in the next line. The names of
tables, fields and values are those that SAP2000 V27.0.0 wrote for the comparison models in ``verification/models.py``.

Import never hides a difference: ``Report.differs`` lists everything that is in the file and changes the results in SAP2000
but is not in the imported model, ``Report.ignored`` the tables without effect on a static analysis. Export does the same for
what the file cannot hold.
"""
from __future__ import annotations

import copy
import math
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Set, Tuple

import numpy as np

from .constraints import put_constraint
from .diaphragm import levels
from .dynamics import gravity, mass_per_volume
from .mesh import crossings
from .nonprismatic import VARIATIONS, Segment
from .model import (AXIS_KINDS, CONSTRAINT_KINDS, DOF_NAMES, LINK_DOF_NAMES, SHELL_FACES, UNIT_FORCES, FrameDistributedLoad, FramePointLoad, FrameTemperatureLoad,
                    GroundDisplacement, Material, Model, NodalLoad, ProjectInfo, Section, ShellPressureLoad, ShellTemperatureLoad,
                    ShellUniformLoad)
from .wall import bar_temperature, rigid_bars

Row = Dict[str, str]
Tables = Dict[str, List[Row]]

# tables without effect on a static analysis of the model (beginnings of the names)
NO_EFFECT = ("ACTIVE DEGREES", "ANALYSIS OPTIONS", "AUTO COMBINATION OPTION DATA", "AREA DESIGN PROCEDURES", "AREA SECTION PROPERTY - TIME",
             "AREA SECTION PROPERTY DESIGN", "AUTO WAVE", "CASE - MODAL", "CASE - STATIC 4", "COORDINATE SYSTEMS", "DATABASE",
             "FRAME AUTO MESH", "FRAME DESIGN PROCEDURES", "FRAME LOAD TRANSFER", "FRAME OUTPUT STATION",
             "FRAME SECTION PROPERTIES 13", "FUNCTION", "GRID LINES", "GROUPS",
             "MATERIAL PROPERTIES", "OPTIONS", "OVERWRITES", "PREFERENCES", "PROGRAM CONTROL", "REBAR SIZES",
             "SOLID PROPERTY DEFINITIONS")        # the solids themselves are in CONNECTIVITY - SOLID
TOL = 1e-6               # distance at which points are the same, relative to the model size
UNIT_MASS_TOL = 1e-6     # relative; the g of SAP2000 is 9.8066504 m/s2
UNIT_NAMES = {f.lower(): f for f in UNIT_FORCES}
R_DOFS = ("U1", "U2", "U3", "R1", "R2", "R3")
FORCES = ("F1", "F2", "F3", "M1", "M2", "M3")
ENDS = ("P", "V2", "V3", "T", "M2", "M3")
FRAME_MODS = ("AMod", "AS2Mod", "AS3Mod", "JMod", "I22Mod", "I33Mod", "MassMod", "WeightMod")
SECTION_MODS = ("AMod", "A2Mod", "A3Mod", "JMod", "I2Mod", "I3Mod", "MMod", "WMod")
SHELL_MODS = ("f11", "f22", "f12", "m11", "m22", "m12", "v13", "v23", "MassMod", "WeightMod")
SHELL_SECTION_MODS = ("F11Mod", "F22Mod", "F12Mod", "M11Mod", "M22Mod", "M12Mod", "V13Mod", "V23Mod", "MMod", "WMod")
LINK_TYPES = {"Linear": "linear", "Gap": "gap", "Hook": "hook", "MultiLinear Elastic": "multilinear_elastic"}
LINK_TABLES = {"linear": "LINK PROPERTY DEFINITIONS 02 - LINEAR", "multilinear_elastic": "LINK PROPERTY DEFINITIONS 03 - MULTILINEAR",
               "gap": "LINK PROPERTY DEFINITIONS 05 - GAP", "hook": "LINK PROPERTY DEFINITIONS 06 - HOOK"}
# Shape of SAP2000 -> (our shape, our dimension -> field)
SHAPES = {
    "Rectangular": ("rectangle", {"depth": "t3", "width": "t2"}),
    "Circle": ("circle", {"diameter": "t3"}),
    "Pipe": ("pipe", {"diameter": "t3", "thickness": "tw"}),
    "Box/Tube": ("box", {"depth": "t3", "width": "t2", "flange_thickness": "tf", "web_thickness": "tw"}),
    "I/Wide Flange": ("I", {"depth": "t3", "flange_width": "t2", "flange_thickness": "tf", "web_thickness": "tw"}),
    "Channel": ("channel", {"depth": "t3", "flange_width": "t2", "flange_thickness": "tf", "web_thickness": "tw"}),
    "Tee": ("tee", {"depth": "t3", "flange_width": "t2", "flange_thickness": "tf", "web_thickness": "tw"}),
    "Angle": ("angle", {"depth": "t3", "width": "t2", "flange_thickness": "tf", "web_thickness": "tw"}),
}
MAKERS: Dict[str, Callable] = {"rectangle": Section.rectangle, "circle": Section.circle, "pipe": Section.pipe, "box": Section.box,
                               "I": Section.i_shape, "channel": Section.channel, "tee": Section.tee, "angle": Section.angle}


# ---------------------------------------------------------------------------
# Text
_FIELD = re.compile(r'\s*([^\s="][^="]*?)=("[^"]*"|\S*)')


def parse(text: str) -> Tables:
    tables: Tables = {}
    now: Optional[List[Row]] = None
    row = ""
    for number, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not row and s.upper().startswith("TABLE:"):
            now = tables.setdefault(s[6:].strip().strip('"').upper(), [])
            continue
        if not s or now is None or s.upper() == "END TABLE DATA" or s.startswith("$"):
            continue
        if s.endswith(" _"):
            row += " " + s[:-2]
            continue
        row = (row + " " + s).strip()
        d, at = {}, 0
        for x in _FIELD.finditer(row):
            if row[at:x.start()].strip():
                break
            d[x.group(1).strip()] = x.group(2).strip('"')
            at = x.end()
        if row[at:].strip():
            raise ValueError(f"Line {number} of the file is not Field=Value: '{row[at:].strip()[:40]}'")
        now.append(d)
        row = ""
    if not tables:
        raise ValueError("The file has no SAP2000 tables")
    return tables


def read_tables(path: str) -> Tables:
    with open(path, "rb") as fh:
        raw = fh.read()
    for code in ("utf-8-sig", "cp1258"):
        try:
            return parse(raw.decode(code))
        except UnicodeDecodeError:
            continue
    return parse(raw.decode("latin-1"))


def _value(v) -> str:
    if isinstance(v, (bool, np.bool_)):
        return "Yes" if v else "No"
    if isinstance(v, (float, np.floating)):
        return repr(int(v)) if v == int(v) and abs(v) < 1e15 else repr(float(v)).replace("e", "E")
    s = str(v)
    if '"' in s or "\n" in s or not s:
        raise ValueError(f"The name {s!r} cannot be written in a SAP2000 file")
    return f'"{s}"' if re.search(r"[\s=,;]", s) else s


def format_tables(tables: Iterable[Tuple[str, List[dict]]], width: int = 240) -> str:
    out = ["File written by RafiStruct", " "]
    for name, rows in tables:
        if not rows:
            continue
        out.append(f'TABLE:  "{name}"')
        for r in rows:
            line = ""
            for k, v in r.items():
                item = f"   {k}={_value(v)}"
                if len(line) + len(item) > width:
                    out.append(line + " _")
                    line = "     "
                line += item
            out.append(line)
        out.append(" ")
    return "\r\n".join(out + ["END TABLE DATA", ""])


# ---------------------------------------------------------------------------
# Report
@dataclass
class Report:
    done: Dict[str, int] = field(default_factory=dict)
    differs: Dict[str, List[str]] = field(default_factory=dict)      # reason -> objects
    ignored: List[str] = field(default_factory=list)
    divide: List[str] = field(default_factory=list)     # frames that SAP2000 divides at the joints that lie on them
    cross: List[str] = field(default_factory=list)      # frames that SAP2000 joins where they cross, without a joint there
    notes: List[str] = field(default_factory=list)      # read, but worth knowing

    def differ(self, reason: str, *names: str) -> None:
        self.differs.setdefault(reason, []).extend(names)

    def text(self) -> str:
        out = [", ".join(f"{n} {what}" for what, n in self.done.items() if n) or "Nothing"]
        if self.differs:
            out += ["", "The results will differ from the original model, because this was left out:"]
            for reason, names in self.differs.items():
                names = list(dict.fromkeys(names))
                more = f" and {len(names) - 5} more" if len(names) > 5 else ""
                out.append(f"- {reason}" + (f": {', '.join(names[:5])}{more}" if names else ""))
        for note in self.notes:
            out += ["", note]
        if self.ignored:
            out += ["", "Left out, without effect on a static analysis: " + "; ".join(self.ignored)]
        return "\n".join(out)


def _yes(r: Row, key: str) -> bool:
    return r.get(key, "No").strip().lower() in ("yes", "true")


def _num(r: Row, key: str, default: Optional[float] = None) -> float:
    v = r.get(key)
    if v is None or v == "":
        if default is None:
            raise ValueError(f"The field {key} is missing in the row {dict(list(r.items())[:3])}")
        return default
    try:
        x = float(v)
    except ValueError:
        x = math.nan
    if not math.isfinite(x):
        raise ValueError(f"The field {key}={v} is not a number in the row {dict(list(r.items())[:3])}")
    return x


# ---------------------------------------------------------------------------
# Import
def read(path: str) -> Tuple[Model, Report]:
    """Model and report of a SAP2000 text file. ValueError if the file cannot be read as a model."""
    return _Reader(read_tables(path)).run()


class _Reader:
    def __init__(self, tables: Tables):
        self.t, self.used, self.rep, self.m = tables, set(), Report(), Model("SAP2000 model")

    def rows(self, name: str) -> List[Row]:
        self.used.add(name)
        return self.t.get(name, [])

    def run(self) -> Tuple[Model, Report]:
        m = self.m
        self._control()
        self._materials()
        self._sections()
        self._joints()
        if not m.nodes:
            raise ValueError("The file has no joints (table JOINT COORDINATES)")
        self._frames()
        self._areas()
        self._links()
        self._diaphragms()
        self._loads()
        self._combinations()
        self._mass_source()
        for name, rows in self.t.items():
            if name in self.used or not rows:
                continue
            if name.startswith(NO_EFFECT) or "DESIGN" in name:
                self.rep.ignored.append(name.capitalize())
            else:
                self.rep.differ(f"Table {name.capitalize()} ({len(rows)} rows)")
        self.rep.done = {"nodes": len(m.nodes), "frames": len(m.frames), "shells": len(m.shells), "materials": len(m.materials),
                         "frame sections": len(m.frame_sections()), "shell sections": len(m.shell_sections),
                         "links": len(m.links), "load cases": len(m.load_cases), "combinations": len(m.combinations),
                         "diaphragms": len(m.diaphragms),
                         **({"other joint constraints": len(m.constraints)} if m.constraints else {})}
        return m, self.rep

    def _mass_source(self) -> None:
        """The mass source is not read. Nothing is lost if it is the usual one (weight of the elements and joint masses, no
        loads), because the new model has the same."""
        rows = self.rows("MASS SOURCE")
        usual = {"Elements": "yes", "Masses": "yes", "Loads": "no"}
        if len(rows) > 1 or any(r.get(k, "").lower() != v for r in rows for k, v in usual.items()):
            self.rep.differ("Mass source (periods and earthquake forces only): the model now has the usual one, the weight of the "
                            "elements and the joint masses, without loads. Set it in Define > Mass Source and Modes",
                            *(r["MassSource"] for r in rows if r.get("MassSource")))

    # --- definitions
    def _control(self) -> None:
        m = self.m
        for r in self.rows("PROGRAM CONTROL"):
            u = [x.strip() for x in r.get("CurrUnits", "").split(",")]
            if len(u) != 3 or u[0].lower() not in UNIT_NAMES or u[2] not in ("C", "F"):
                raise ValueError(f"The units '{r.get('CurrUnits')}' of the file are not known")
            m.units, m.temperature_unit = f"{UNIT_NAMES[u[0].lower()]}-{u[1].lower()}", u[2]
        if m.units is None:
            raise ValueError("The file does not say its units (table PROGRAM CONTROL)")
        for r in self.rows("ACTIVE DEGREES OF FREEDOM"):
            m.active_dofs = [_yes(r, k) for k in ("UX", "UY", "UZ", "RX", "RY", "RZ")]
        info = {r.get("Item"): r.get("Data", "") for r in self.rows("PROJECT INFORMATION")}
        m.project = ProjectInfo(info.get("Project Name", ""), info.get("Client Name", ""), info.get("Model Description", ""),
                                info.get("Engineer", ""), info.get("Checker", ""))
        m.name = info.get("Model Name") or info.get("Project Name") or m.name

    def _materials(self) -> None:
        basic = {r["Material"]: r for r in self.rows("MATERIAL PROPERTIES 02 - BASIC MECHANICAL PROPERTIES")}
        steel = {r["Material"]: r for r in self.rows("MATERIAL PROPERTIES 03A - STEEL DATA")}
        concrete = {r["Material"]: r for r in self.rows("MATERIAL PROPERTIES 03B - CONCRETE DATA")}
        self.bad_materials: Dict[str, str] = {}
        for r in self.rows("MATERIAL PROPERTIES 01 - GENERAL"):
            name, kind, sym = r["Material"], r.get("Type", ""), r.get("SymType", "Isotropic")
            b = basic.get(name, {})
            if sym != "Isotropic" or "E1" not in b:
                self.bad_materials[name] = sym
                continue
            if _yes(r, "TempDepend"):
                self.rep.differ("Properties that depend on the temperature (the first ones are used)", name)
            mat = Material(name, _num(b, "E1"), _num(b, "U12"), _num(b, "UnitWeight", 0.0), alpha=_num(b, "A1", 0.0))
            if b.get("UnitMass"):                   # its own mass only where it is not weight / g
                mass, usual = _num(b, "UnitMass"), mass_per_volume(self.m, mat)
                if abs(mass - usual) > UNIT_MASS_TOL * max(abs(mass), abs(usual)):
                    mat = replace(mat, mass=mass)
            if kind == "Steel" and name in steel:
                mat.fy, mat.fu = _num(steel[name], "Fy"), _num(steel[name], "Fu")
            if kind == "Concrete" and name in concrete:
                mat.fc = _num(concrete[name], "Fc")
            self.m.add_material(mat)

    def _material(self, name: str, what: str) -> bool:
        if name in self.m.materials:
            return True
        kind = self.bad_materials.get(name, "missing in the file")
        self.rep.differ(f"{what} with a material that is not isotropic", f"{name} ({kind})")
        return False

    def _sections(self) -> None:
        self.section_mods, self.shell_mods = {}, {}
        varying: Dict[str, List[Row]] = {}
        for r in self.rows("FRAME SECTION PROPERTIES 05 - NONPRISMATIC"):
            varying.setdefault(r["SectionName"], []).append(r)
        for r in self.rows("FRAME SECTION PROPERTIES 01 - GENERAL"):
            name = r["SectionName"]
            if r.get("Shape") == "Nonprismatic" and name in varying:
                continue
            if "Area" not in r or "Material" not in r:
                self.rep.differ("Sections without own properties (auto select, nonprismatic) and their frames",
                                f"{name} ({r.get('Shape', '?')})")
            elif self._material(r["Material"], "Frame sections and their frames"):
                self.m.add_section(self._section(r))
                self.section_mods[name] = [_num(r, k, 1.0) for k in SECTION_MODS]
        for name, rows in varying.items():
            self._nonprismatic(name, rows)
        for r in self.rows("AREA SECTION PROPERTIES"):
            name, kind = r["Section"], r.get("Type", "")
            if r.get("AreaType", "Shell") != "Shell" or kind not in ("Shell-Thin", "Shell-Thick"):
                self.rep.differ("Area sections that are not Shell-Thin or Shell-Thick and their areas",
                                f"{name} ({r.get('AreaType')}, {kind})")
            elif self._material(r["Material"], "Area sections and their areas"):
                self.m.add_shell_section(name, r["Material"], _num(r, "Thickness"), "thin" if kind == "Shell-Thin" else "thick")
                t, tb = _num(r, "Thickness"), _num(r, "BendThick", _num(r, "Thickness"))
                mods = [_num(r, k, 1.0) for k in SHELL_SECTION_MODS]
                # another thickness for bending: M ~ t^3, V ~ t
                k = tb / t
                self.shell_mods[name] = [v * f for v, f in zip(mods, [1.0] * 3 + [k ** 3] * 3 + [k] * 2 + [1.0] * 2)]
                if r.get("DrillDOF", "Yes") == "No":
                    self.rep.differ("Area sections without drilling stiffness (RafiStruct always has it)", name)

    def _nonprismatic(self, name: str, rows: List[Row]) -> None:
        try:
            segments = []
            for r in rows:
                relative = r.get("LengthType", "Variable") == "Variable"
                segments.append(Segment(r["StartSect"], r["EndSect"], _num(r, "VarLength" if relative else "AbsLength"), relative,
                                        VARIATIONS.index(r.get("EI33Var", "Linear")) + 1, VARIATIONS.index(r.get("EI22Var", "Linear")) + 1))
            s = self.m.add_nonprismatic(name, segments)
        except (KeyError, ValueError) as exc:
            self.rep.differ("Nonprismatic sections and their frames", f"{name} ({exc.args[0] if exc.args else exc})")
            return
        if any(v != 1.0 for n in s.used() for v in self.section_mods[n]):
            self.rep.differ("Property modifiers of the sections in a nonprismatic section", name)
        self.section_mods[name] = [1.0] * len(SECTION_MODS)

    def _section(self, r: Row) -> Section:
        name, mat = r["SectionName"], r["Material"]
        given = {k: _num(r, f) for k, f in (("A", "Area"), ("I2", "I22"), ("I3", "I33"), ("J", "TorsConst"))}
        # Without the field IncludeSCAn SAP2000 V27 includes the shear centre of a channel. Tees and angles have
        # the eccentricities in the file too, but SAP2000 does not use them (cantilevers of 2026-12-24).
        used = r.get("Shape") == "Channel" and r.get("IncludeSCAn", "Yes") == "Yes"
        if r.get("Shape") not in ("Channel", "Tee", "Angle") and any(_num(r, k, 0.0) for k in ("EccV2", "EccV3")):
            self.rep.differ("Shear centre away from the centroid of sections (loads there also twist the frame)", name)
        given["shear_centre"] = (_num(r, "EccV3", 0.0), _num(r, "EccV2", 0.0)) if used else (0.0, 0.0)
        given.update(As2=_num(r, "AS2", 0.0), As3=_num(r, "AS3", 0.0))
        i23 = _num(r, "I23", 0.0)
        given["I23"] = i23 if abs(i23) > 1e-9 * max(given["I2"], given["I3"]) else 0.0      # round-off of a symmetric shape
        shape, dims = SHAPES.get(r.get("Shape", ""), (None, {}))
        try:
            values = {k: _num(r, f) for k, f in dims.items()}
            if shape == "I" and not (_num(r, "t2b", values["flange_width"]) == values["flange_width"] and
                                     _num(r, "tfb", values["flange_thickness"]) == values["flange_thickness"]):
                shape = None                    # two different flanges: properties only
            if shape == "I":
                values["root_radius"] = _num(r, "FilletRadius", 0.0)
            s = MAKERS[shape](name, mat, **values) if shape else None
        except ValueError:
            s = None
        if s is None:
            return Section(name, mat, **given)
        # the numbers of the file count (rolled sections: with root radii), the dimensions are for the design and the drawing
        s = replace(s, **given)
        if shape == "I":
            for k, fields in (("Wel3", ("S33Top", "S33Bot")), ("Wel2", ("S22Left", "S22Right")), ("Wpl3", ("Z33",)),
                              ("Wpl2", ("Z22",)), ("Iw", ("Cw",))):
                v = [_num(r, f, 0.0) for f in fields]
                if min(v) > 0.0:
                    setattr(s, k, min(v))
        return s

    def _in_global(self, table: str, what: str) -> Iterator[Row]:
        """Rows of a table of joints whose axes are those of GLOBAL; the others are named as left out. (Local is GLOBAL too: joints with
        their own axes are in the tables JOINT LOCAL AXES, which the report names.)"""
        for r in self.rows(table):
            if r.get("CoordSys", "GLOBAL").upper() in ("GLOBAL", "LOCAL"):
                yield r
            else:
                self.rep.differ(f"{what} in other coordinate systems than GLOBAL", r["Joint"])

    # --- objects
    def _joints(self) -> None:
        m = self.m
        for r in self.rows("JOINT COORDINATES"):
            if r.get("CoordSys", "GLOBAL").upper() != "GLOBAL" or r.get("CoordType", "Cartesian") != "Cartesian":
                raise ValueError(f"Joint {r['Joint']} is not in global Cartesian coordinates. In SAP2000, choose the coordinate "
                                 "system GLOBAL before the export")
            m.add_node(r["Joint"], _num(r, "XorR"), _num(r, "Y"), _num(r, "Z"))
        for r in self.rows("JOINT PATTERN DEFINITIONS"):
            if r["Pattern"] != "Default":       # every SAP2000 model has it; kept only when it has values
                m.add_joint_pattern(r["Pattern"])
        for r in self.rows("JOINT PATTERN ASSIGNMENTS"):
            if r["Pattern"] not in m.joint_patterns:
                m.add_joint_pattern(r["Pattern"])
            m.set_pattern_value(r["Pattern"], r["Joint"], _num(r, "Value"))
        for r in self.rows("JOINT RESTRAINT ASSIGNMENTS"):
            m.nodes[r["Joint"]].restraint = tuple(_yes(r, k) for k in R_DOFS)
        for r in self._in_global("JOINT SPRING ASSIGNMENTS 1 - UNCOUPLED", "Joint springs"):
            m.nodes[r["Joint"]].spring = tuple(_num(r, k, 0.0) for k in R_DOFS)
        for r in self._in_global("JOINT SPRING ASSIGNMENTS 2 - COUPLED", "Joint springs"):
            K = np.zeros((6, 6))
            for j in range(6):
                for i in range(j + 1):
                    K[i, j] = K[j, i] = _num(r, _coupled(i, j), 0.0)
            m.set_coupled_spring(r["Joint"], K.tolist())

    def _with_material(self, section: str, r: Row, sections, mods) -> str:
        """Section with the material that the object overwrites (MatProp), made when needed."""
        mat = r.get("MatProp", "Default")
        if section in self.m.nonprismatic and mat not in ("Default", self.m.section_material(section)):
            self.rep.differ("Material overwritten at an object with a nonprismatic section", r.get("Frame", section))
        if mat == "Default" or section not in sections or mat == sections[section].material:
            return section
        if not self._material(mat, "Material overwritten at an object"):
            return section
        name = f"{section} ({mat})"
        if name not in sections:
            sections[name] = replace(sections[section], name=name, material=mat)
            mods[name] = mods[section]
        return name

    def _frames(self) -> None:
        m = self.m
        ends = {r["Frame"]: r for r in self.rows("CONNECTIVITY - FRAME")}
        for r in self.rows("FRAME SECTION ASSIGNMENTS"):
            f, c = r["Frame"], ends.pop(r["Frame"], None)
            section = self._with_material(r.get("AnalSect", "None"), r, m.sections, self.section_mods)
            if c is None:
                continue
            if section not in m.frame_sections():
                self.rep.differ("Frames without a usable section", f"{f} ({section})")
            elif _yes(c, "IsCurved"):
                self.rep.differ("Curved frames", f)
            else:
                m.add_frame(f, c["JointI"], c["JointJ"], section, modifiers=self.section_mods[section])
        if ends:
            self.rep.differ("Frames without a usable section", *ends)
        for r in self._of("FRAME LOCAL AXES ASSIGNMENTS 1 - TYPICAL", "Frame", m.frames):
            m.frames[r["Frame"]].angle = _num(r, "Angle", 0.0)
            if _yes(r, "AdvanceAxes") or _yes(r, "MirrorY") or _yes(r, "MirrorZ"):
                self.rep.differ("Advanced local axes of frames", r["Frame"])
        for r in self._of("FRAME RELEASE ASSIGNMENTS 1 - GENERAL", "Frame", m.frames):
            f = m.frames[r["Frame"]]
            f.release_i = tuple(_yes(r, k + "I") for k in ENDS)
            f.release_j = tuple(_yes(r, k + "J") for k in ENDS)
        reduced: List[str] = []
        for r in self._of("FRAME PROPERTY MODIFIERS", "Frame", m.frames):
            f = m.frames[r["Frame"]]
            m.set_frame_modifiers(f.name, [a * _num(r, k, 1.0) for a, k in zip(f.modifiers, FRAME_MODS)])
            # stiffness reduction of the Direct Analysis method (AISC 360): SAP2000 writes it after a steel design and uses it in
            # the analyses that follow, on top of the other modifiers
            ea, ei = _num(r, "EAModifier", 1.0), _num(r, "EIModifier", 1.0)
            if ea != 1.0 or ei != 1.0:
                f.modifiers = tuple(v * {0: ea, 4: ei, 5: ei}.get(k, 1.0) for k, v in enumerate(f.modifiers))
                reduced.append(f.name)
        if reduced:
            self.rep.notes.append(f"{len(reduced)} frames have a reduced stiffness EA, EI from the steel design of SAP2000 (Direct Analysis "
                                  "method). SAP2000 analyses with it, so it was put into the property modifiers A, I2 and I3 of these frames.")
        for r in self._of("FRAME OFFSET ALONG LENGTH ASSIGNMENTS", "Frame", m.frames):
            m.set_end_offsets(r["Frame"], _num(r, "LengthI", 0.0), _num(r, "LengthJ", 0.0), _num(r, "RigidFactor", 0.0))
        for r in self._of("FRAME TENSION AND COMPRESSION LIMITS", "Frame", m.frames):
            m.set_frame_tc_limits(r["Frame"], abs(_num(r, "Compression", 0.0)) if _yes(r, "CompLimit") else None,
                                  abs(_num(r, "Tension", 0.0)) if _yes(r, "TensLimit") else None)
        for r in self._of("FRAME SPRING ASSIGNMENTS", "Frame", m.frames):
            self._spring(r, r["Frame"], m.add_line_spring, "Frame springs")
        joined = {r["Frame"] for r in self.t.get("FRAME AUTO MESH ASSIGNMENTS", []) if _yes(r, "AutoMesh") and _yes(r, "AtJoints")}
        on = {f for _, f, _ in m.nodes_inside_frames()}
        self.rep.divide = sorted(on & joined)
        self._crossings(joined)

    def _crossings(self, joined: Set[str]) -> None:
        """Frames that SAP2000 joins where they cross other frames (Auto Mesh "at intersections with other frames")."""
        m = self.m
        meets = {r["Frame"] for r in self.t.get("FRAME AUTO MESH ASSIGNMENTS", []) if _yes(r, "AutoMesh") and _yes(r, "AtFrames")}
        meets &= set(m.frames)
        if not meets:
            return
        names = list(m.frames)
        P = np.array([[m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz] for f in m.frames.values()])
        a, d = P[:, 0], P[:, 1] - P[:, 0]
        L = np.linalg.norm(d, axis=1)
        X = np.array([n.xyz for n in m.nodes.values()])
        tol = TOL * max(1.0, float(np.linalg.norm(np.ptp(X, axis=0))))
        join, unsure = set(), set()
        for p in crossings(P, tol):
            x = np.einsum("ij,ij->i", p - a, d) / L
            on = np.linalg.norm(p - a - (x / L)[:, None] * d, axis=1) <= tol
            here = {names[k] for k in np.where(on & (x >= -tol) & (x <= L + tol))[0]}
            inside = {names[k] for k in np.where(on & (x > tol) & (x < L - tol))[0]}
            if inside <= joined and np.linalg.norm(X - p, axis=1).min() <= tol:
                continue                    # a joint is there: divided with the others
            if inside <= meets & joined:
                join |= here
            elif here & meets:
                unsure |= here
        self.rep.cross = sorted(join - unsure)
        if unsure:
            self.rep.differ("Frames that cross without a joint, and that SAP2000 divides there only in part", *sorted(unsure))

    def _edge_constraints(self) -> None:
        """Edge constraints join a joint on the edge of an area to the two corners of that edge; without such joints they do nothing."""
        chosen = {r["Area"] for r in self._of("AREA EDGE CONSTRAINT ASSIGNMENTS", "Area", self.m.shells) if _yes(r, "Constrained")}
        if not chosen:
            return
        nodes = sorted({n for n, s in self.m.nodes_on_shell_edges(near=chosen)})
        if nodes:
            self.rep.differ("Edge constraints of areas: joints on the edge of an area, which are not connected to it here. Divide the "
                            "areas so that their meshes fit", *nodes)

    def _of(self, table: str, key: str, objects) -> List[Row]:
        """Rows of a table for the objects that are in the model; the others were reported before."""
        return [r for r in self.rows(table) if r[key] in objects]

    def _areas(self) -> None:
        m = self.m
        corners = {r["Area"]: r for r in self.rows("CONNECTIVITY - AREA")}
        for r in self.rows("AREA SECTION ASSIGNMENTS"):
            a, c = r["Area"], corners.pop(r["Area"], None)
            section = self._with_material(r.get("Section", "None"), r, m.shell_sections, self.shell_mods)
            if c is None:
                continue
            nodes = [c[f"Joint{k}"] for k in range(1, 5) if c.get(f"Joint{k}")]
            if section not in m.shell_sections:
                self.rep.differ("Areas without a usable section", f"{a} ({section})")
            elif len(nodes) != 4 or c.get("Joint5"):
                self.rep.differ("Areas that do not have four joints (triangles, polygons)", a)
            else:
                m.add_shell(a, nodes, section, self.shell_mods[section])
        if corners:
            self.rep.differ("Areas without a usable section", *corners)
        for r in self._of("AREA STIFFNESS MODIFIERS", "Area", m.shells):
            s = m.shells[r["Area"]]
            m.set_shell_modifiers(s.name, [a * _num(r, k, 1.0) for a, k in zip(s.modifiers, SHELL_MODS)])
        for r in self._of("AREA LOCAL AXES ASSIGNMENTS 1 - TYPICAL", "Area", m.shells):
            m.set_shell_angle(r["Area"], _num(r, "Angle", 0.0))
            if _yes(r, "AdvanceAxes"):
                self.rep.differ("Advanced local axes of areas", r["Area"])
        self._edge_constraints()
        for r in self._of("AREA SPRING ASSIGNMENTS", "Area", m.shells):
            self._spring(r, r["Area"], m.add_area_spring, "Area springs")
        meshed = [r["Area"] for r in self.rows("AREA AUTO MESH ASSIGNMENTS") if r.get("MeshType", "None") not in ("None", "No Auto Mesh")]
        if meshed:
            self.rep.differ("Areas that SAP2000 divides by itself (Auto Mesh); divide them here with Edit > Mesh Selected Shells", *meshed)

    def _spring(self, r: Row, name: str, add: Callable, what: str) -> None:
        d = None
        if r.get("Type") == "Simple" and r.get("SimpleType") == "Tension and Compression":
            if r.get("Dir1Type") == "Object Axes":
                d = r.get("Dir")
            elif r.get("Dir1Type") == "User Vector" and r.get("CoordSys", "").upper() == "GLOBAL":
                v = [abs(_num(r, k, 0.0)) for k in ("VecX", "VecY", "VecZ")]
                if sum(x > 0 for x in v) == 1:
                    d = "XYZ"[int(np.argmax(v))]
        if d is None or d not in ("1", "2", "3", "X", "Y", "Z"):
            return self.rep.differ(f"{what} other than simple ones along an axis", name)
        add(name, d, _num(r, "Stiffness"))

    def _links(self) -> None:
        m, rep = self.m, self.rep
        rows = {kind: {} for kind in LINK_TABLES}
        for kind, table in LINK_TABLES.items():
            for r in self.rows(table):
                rows[kind].setdefault(r["Link"], []).append(r)
        for r in self.rows("LINK PROPERTY DEFINITIONS 01 - GENERAL"):
            name, kind = r["Link"], LINK_TYPES.get(r.get("LinkType", ""))
            if kind is None:
                rep.differ("Links other than linear, gap, hook and multilinear elastic", f"{name} ({r.get('LinkType')})")
                continue
            if any(_num(r, k, 0.0) for k in ("Weight", "PDM2I", "PDM2J", "PDM3I", "PDM3J")):
                rep.differ("Weight and P-Delta moments of links", name)
            try:
                m.add_link_property(name, kind=kind, **self._link_values(rows[kind].get(name, [])))
            except ValueError as exc:
                rep.differ(f"Links with a property that is not supported ({exc})")
        prop = {r["Link"]: r for r in self.rows("LINK PROPERTY ASSIGNMENTS")}
        for r in self.rows("CONNECTIVITY - LINK"):
            name, p = r["Link"], prop.get(r["Link"], {})
            if p.get("LinkProp") not in m.link_properties:
                rep.differ("Links without a usable property", f"{name} ({p.get('LinkProp')})")
                continue
            if p.get("LinkFDProp", "None") != "None" or _num(p, "PropMod", 1.0) != 1.0:
                rep.differ("Frequency dependent properties and property factors of links", name)
            i, j = r["JointI"], r.get("JointJ")
            m.add_link(name, i, None if j in (i, None) else j, p["LinkProp"])       # one joint: the same joint twice
        for r in self._of("LINK LOCAL AXES ASSIGNMENTS 1 - TYPICAL", "Link", m.links):
            m.links[r["Link"]].angle = _num(r, "Angle", 0.0)
            if _yes(r, "AdvanceAxes"):
                rep.differ("Advanced local axes of links", r["Link"])

    @staticmethod
    def _link_values(rows: List[Row]) -> dict:
        v = {k: [False] * 6 for k in ("dofs", "fixed", "nonlinear")}
        v.update({k: [0.0] * 6 for k in ("ke", "ce", "k", "dis")}, curves=[[] for _ in range(6)], dj2=0.0, dj3=0.0)
        for r in rows:
            i = LINK_DOF_NAMES.index(r["DOF"])
            kind, force, move = ("Trans", "Force", "Displ") if i < 3 else ("Rot", "Moment", "Rotation")
            if force in r:
                v["curves"][i].append((_num(r, move), _num(r, force)))
            if "Fixed" not in r:            # a further point of the curve
                continue
            v["dofs"][i], v["fixed"][i], v["nonlinear"][i] = True, _yes(r, "Fixed"), _yes(r, "NonLinear")
            v["ke"][i], v["ce"][i] = _num(r, kind + "KE", 0.0), _num(r, kind + "CE", 0.0)
            v["k"][i], v["dis"][i] = _num(r, kind + "K", 0.0), _num(r, kind + "Open", 0.0)
            if i in (1, 2):
                v[f"dj{i + 1}"] = _num(r, "DJ", 0.0)
        for i, nl in enumerate(v["nonlinear"]):
            if not nl:
                v["curves"][i] = []
        return v

    def _diaphragms(self) -> None:
        m = self.m
        nodes: Dict[str, List[str]] = {}
        for r in self.rows("JOINT CONSTRAINT ASSIGNMENTS"):
            nodes.setdefault(r["Constraint"], []).append(r["Joint"])
        for kind in CONSTRAINT_KINDS:
            for r in self.rows(f"CONSTRAINT DEFINITIONS - {kind.upper()}"):
                name = r["Name"]
                if r.get("CoordSys", "GLOBAL").upper() != "GLOBAL":
                    self.rep.differ("Joint constraints in other coordinate systems than GLOBAL", name)
                elif _yes(r, "MultiLevel"):         # one diaphragm for every elevation
                    if r.get("Axis") != "Z":
                        self.rep.differ("Multi-level diaphragms that are not horizontal", name)
                        continue
                    for k, (_, level) in enumerate(levels(m, nodes.get(name, [])), 1):
                        if len(level) > 1:
                            put_constraint(m, f"{name}_{k}", "diaphragm", level)
                else:
                    fields = R_DOFS if kind == "local" else DOF_NAMES
                    dofs = (True,) * 6 if kind in AXIS_KINDS else tuple(_yes(r, f) for f in fields)
                    if not any(dofs):
                        self.rep.ignored.append(f"Joint constraint {name}, which holds no degree of freedom")
                        continue
                    put_constraint(m, name, kind, nodes.get(name, []), r.get("Axis", "Z"), dofs, float(r.get("Tolerance", 0.0)))

    # --- loads
    def _loads(self) -> None:
        """A load case of RafiStruct holds its loads, one of SAP2000 refers to load patterns with factors."""
        m, rep = self.m, self.rep
        weight = {}
        for r in self.rows("LOAD PATTERN DEFINITIONS"):
            weight[r["LoadPat"]] = _num(r, "SelfWtMult", 0.0)
            if r.get("AutoLoad", "None") != "None":
                rep.differ("Automatic lateral loads (wind, seismic)", f"{r['LoadPat']} ({r['AutoLoad']})")
        loads: Dict[str, List[tuple]] = {p: [] for p in weight}        # pattern -> (list of the load case, function of the factor)

        def put(r: Row, where: str, make: Callable[[float], object]) -> None:
            loads.setdefault(r["LoadPat"], []).append((where, make))

        for r in self._in_global("JOINT LOADS - FORCE", "Joint loads"):
            v = [_num(r, k, 0.0) for k in FORCES]
            put(r, "nodal", lambda f, r=r, v=v: NodalLoad(r["Joint"], tuple(f * x for x in v)))
        for r in self._in_global("JOINT LOADS - GROUND DISPLACEMENT", "Displacements of joints"):
            v, n = [_num(r, k, 0.0) for k in R_DOFS], m.nodes[r["Joint"]]
            if any(x and not a for x, a in zip(v, n.restraint)):
                rep.differ("Displacements of joints that are not restrained", n.name)
                v = [x if a else 0.0 for x, a in zip(v, n.restraint)]
            put(r, "ground", lambda f, n=n, v=v: GroundDisplacement(n.name, tuple(f * x for x in v)))
        for r in self._of("FRAME LOADS - DISTRIBUTED", "Frame", m.frames):
            d = _direction(r, ("1", "2", "3"))
            if r.get("Type") != "Force" or d is None:
                rep.differ("Distributed moments, and distributed loads on the projected length", r["Frame"])
                continue
            rel = r.get("DistType", "RelDist") == "RelDist"
            a, b = (_num(r, ("RelDist" if rel else "AbsDist") + e) for e in "AB")
            p, q = _num(r, "FOverLA"), _num(r, "FOverLB")
            put(r, "distributed", lambda f, r=r, d=d, a=a, b=b, p=p, q=q, rel=rel: FrameDistributedLoad(
                r["Frame"], d, f * p, a, b, rel, None if p == q else f * q))
        for r in self._of("FRAME LOADS - POINT", "Frame", m.frames):
            d, moment = _direction(r, ("1", "2", "3")), r.get("Type") == "Moment"
            if d is None:
                rep.differ("Point loads in a direction that is not known", r["Frame"])
                continue
            rel = r.get("DistType", "RelDist") == "RelDist"
            x, v = _num(r, "RelDist" if rel else "AbsDist"), _num(r, "Moment" if moment else "Force")
            put(r, "point", lambda f, r=r, d=d, x=x, v=v, rel=rel, moment=moment: FramePointLoad(r["Frame"], d, f * v, x, rel, moment))
        for r in self._of("AREA LOADS - UNIFORM", "Area", m.shells):
            d, v = _direction(r, ("1", "2", "3")), _num(r, "UnifLoad")
            if d is None:
                rep.differ("Area loads on the projected area, or in another coordinate system", r["Area"])
                continue
            put(r, "shell", lambda f, r=r, d=d, v=v: ShellUniformLoad(r["Area"], d, f * v))
        for r in self._of("AREA LOADS - SURFACE PRESSURE", "Area", m.shells):
            face, jp = r.get("Face", "").strip().lower(), r.get("JtPattern", "None")
            if face not in SHELL_FACES or jp not in ("None", *m.joint_patterns):
                rep.differ("Surface pressures on the edges of shells, or with a joint pattern that has no values", r["Area"])
                continue
            put(r, "shell_pressure", lambda f, r=r, face=face, v=_num(r, "Pressure"), jp=None if jp == "None" else jp:
                ShellPressureLoad(r["Area"], face, f * v, jp))
        for table, key, objects, where, make in (
                ("FRAME LOADS - TEMPERATURE", "Frame", m.frames, "frame_temperature", FrameTemperatureLoad),
                ("AREA LOADS - TEMPERATURE", "Area", m.shells, "shell_temperature", ShellTemperatureLoad)):
            for r in self._of(table, key, objects):
                known = {"Temperature": ("uniform", "Temp"), "Gradient2": ("gradient_2", "TempGrad2"),
                         "Gradient3": ("gradient_3", "TempGrad3")}
                what, fld = known.get(r.get("Type", ""), (None, None))
                jp = r.get("JtPattern", "None")
                if what is None or fld not in r or jp not in ("None", *m.joint_patterns) or key == "Area" and what != "uniform":
                    rep.differ("Temperature gradients, and temperatures by a joint pattern that has no values", r[key])
                    continue
                put(r, where, lambda f, r=r, v=_num(r, fld), key=key, make=make, what=what, jp=None if jp == "None" else jp:
                    make(r[key], pattern=jp, **{what: f * v}))

        parts: Dict[str, List[Row]] = {}
        for r in self.rows("CASE - STATIC 1 - LOAD ASSIGNMENTS"):
            parts.setdefault(r["Case"], []).append(r)
        way = {r["Case"]: r for r in self.rows("CASE - STATIC 2 - NONLINEAR LOAD APPLICATION")}
        nonlinear = {r["Case"]: r for r in self.rows("CASE - STATIC 4 - NONLINEAR PARAMETERS")}
        self.lost = set()
        for r in self.rows("LOAD CASE DEFINITIONS"):
            c, kind = r["Case"], r.get("Type", "")
            mine = parts.get(c, [])
            geometry = nonlinear.get(c, {}).get("GeoNonLin", "None")
            geometry = "large" if "large" in geometry.lower() else {"None": "none", "P-Delta": "p_delta"}.get(geometry)
            if kind == "LinModal":
                self.lost.add(c)
                rep.ignored.append(f"Load case {c} (modal)")
                continue
            start = r.get("InitialCond", "Zero")
            if kind not in ("LinStatic", "NonStatic") or (start != "Zero" and kind == "LinStatic") or geometry is None or \
                    way.get(c, {}).get("LoadApp", "Full Load") != "Full Load" or \
                    any(x.get("LoadType", "").lower() != "load pattern" for x in mine):
                self.lost.add(c)
                rep.differ("Load cases that are not static, linear ones after a nonlinear one, and with other loads than load patterns",
                           f"{c} ({kind})")
                continue
            factors = [(x["LoadName"], _num(x, "LoadSF", 1.0)) for x in mine]
            lc = m.add_load_case(c, sum(f * weight.get(p, 0.0) for p, f in factors),
                                 "linear" if kind == "LinStatic" else "nonlinear_static",
                                 initial_case=None if start == "Zero" else start, geometry="none" if kind == "LinStatic" else geometry)
            for p, f in factors:
                for where, make in loads.get(p, []):
                    getattr(lc, where).append(make(f))
        while True:             # the case before it is not there
            bad = [c.name for c in m.load_cases.values() if c.initial_case and (
                c.initial_case not in m.load_cases or m.load_cases[c.initial_case].analysis == "linear")]
            if not bad:
                break
            for n in bad:
                del m.load_cases[n]
            self.lost.update(bad)
            rep.differ("Load cases after a case that was left out", *bad)
        used = {x["LoadName"] for c, rows in parts.items() if c in m.load_cases for x in rows}
        idle = [p for p in weight if p not in used and (weight[p] or loads[p])]
        if idle:
            rep.differ("Load patterns that no imported load case uses", *idle)

    def _combinations(self) -> None:
        m, rows = self.m, {}
        for r in self.rows("COMBINATION DEFINITIONS"):
            rows.setdefault(r["ComboName"], []).append(r)
        kinds = {"Linear Add": "linear", "Envelope": "envelope"}
        for name, parts in rows.items():
            kind = kinds.get(parts[0].get("ComboType", "Linear Add"))
            if kind is None:
                self.lost.add(name)
                self.rep.differ("Combinations other than Linear Add and Envelope", f"{name} ({parts[0]['ComboType']})")
                continue
            factors: Dict[str, float] = {}
            for r in parts:
                if "CaseName" in r:
                    factors[r["CaseName"]] = factors.get(r["CaseName"], 0.0) + _num(r, "ScaleFactor", 1.0)
            m.add_combination(name, factors, kind)
        while True:             # a combination without one of its parts would look right and be wrong
            bad = [c.name for c in m.combinations.values()
                   if any(k not in m.load_cases and k not in m.combinations for k in c.factors)]
            if not bad:
                break
            for n in bad:
                del m.combinations[n]
            self.rep.differ("Combinations that use something left out", *bad)


def _coupled(i: int, j: int) -> str:
    """Field of the coupled spring: U1, U1U2, U2, ... R3 (upper triangle)."""
    return R_DOFS[i] if i == j else R_DOFS[i] + R_DOFS[j]


def _direction(r: Row, local: Tuple[str, ...]) -> Optional[str]:
    d, system = r.get("Dir", ""), r.get("CoordSys", "GLOBAL").upper()
    if system == "LOCAL":
        return d if d in local else None
    return d if system == "GLOBAL" and d in ("X", "Y", "Z", "Gravity") else None


# ---------------------------------------------------------------------------
# Export
def _plain(model: Model) -> Model:
    """Copy in which the connections to walls are ordinary weightless frames, the same bars as in the analysis."""
    m = copy.deepcopy(model)
    for k, b in enumerate(rigid_bars(model), start=1):
        name = f"~W{k}"
        m.add_section(Section(name, b.material, b.A, b.I2, b.I3, b.J))
        m.add_frame(name, b.node_i, b.node_j, name, b.angle, modifiers=[1.0] * 7 + [0.0])
        for lc in m.load_cases.values():        # they expand with the wall
            v = bar_temperature(model, lc.name, b)
            if v:
                lc.frame_temperature.append(FrameTemperatureLoad(name, v))
    return m


def write(path: str, model: Model, unit_text: str, width: int = 240) -> Report:
    """Write the model; ``unit_text``: "KN, m, C" as SAP2000 names the units of the model; ``width``: characters in a line, a longer
    row goes on in the next one."""
    tables, rep = export_tables(model, unit_text)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(format_tables(tables, width))
    return rep


def export_tables(model: Model, unit_text: str) -> Tuple[List[Tuple[str, List[dict]]], Report]:
    m, rep = _plain(model), Report()
    if not m.nodes:
        raise ValueError("The model is empty")
    _names_differ(m)
    if m.groups:
        rep.ignored.append("Groups")
    if m.frame_design or any(s.rebar for s in m.sections.values()):
        rep.ignored.append("Design data and reinforcement")

    out: Dict[str, List[dict]] = {}

    def add(table: str, **row) -> None:
        out.setdefault(table, []).append(row)

    _general_rows(m, unit_text, add)
    _material_rows(m, gravity(Model("units", "kN-" + unit_text.split(",")[1].strip().lower())), add)
    _section_rows(m, add, rep)
    for c in m.load_cases.values():
        add("LOAD PATTERN DEFINITIONS", LoadPat=c.name, DesignType="Dead" if c.name.upper() == "DEAD" else "Other",
            SelfWtMult=c.self_weight)
        _case_rows(m, c, add, rep)
    for p in m.joint_patterns:
        add("JOINT PATTERN DEFINITIONS", Pattern=p)
    _node_rows(m, add)
    _frame_rows(m, add)
    _shell_rows(m, add)
    _link_and_spring_rows(m, add)
    _constraint_rows(m, add)
    _combination_rows(m, add, rep)
    inside = m.nodes_inside_frames()
    if inside:
        rep.differ("SAP2000 joins nodes that lie on a frame to it; in this model they are not connected", *(f for _, f, _ in inside))
    rep.done = {"nodes": len(m.nodes), "frames": len(m.frames), "shells": len(m.shells), "materials": len(m.materials),
                "frame sections": len(m.frame_sections()), "shell sections": len(m.shell_sections),
                "links": len(m.links), "load cases": len(m.load_cases), "combinations": len(m.combinations)}
    return sorted(out.items(), key=lambda x: x[0]), rep


def _names_differ(m: Model) -> None:
    """ValueError for names that differ only in capital and small letters."""
    for what, names in (("nodes", m.nodes), ("frames", m.frames), ("shells", m.shells), ("materials", m.materials),
                        ("sections", m.frame_sections()), ("shell sections", [*m.shell_sections]),
                        ("links", m.links), ("link properties", m.link_properties), ("joint patterns", m.joint_patterns),
                        ("load cases and combinations", [*m.load_cases, *m.combinations])):
        same = [n for n, k in Counter(str(n).upper() for n in names).items() if k > 1]
        if same:
            raise ValueError(f"SAP2000 does not tell capital from small letters: rename the {what} '{same[0]}'")


def _general_rows(m: Model, unit_text: str, add: Callable) -> None:
    """Units, project information and active degrees of freedom."""
    add("PROGRAM CONTROL", ProgramName="SAP2000", Version="27.0.0", CurrUnits=unit_text)
    p = m.project
    for item, text in (("Client Name", p.client), ("Project Name", p.project), ("Model Name", m.name),
                       ("Model Description", p.part), ("Engineer", p.designed_by), ("Checker", p.checked_by)):
        if text:
            add("PROJECT INFORMATION", Item=item, Data=text.replace('"', "'"))
    add("ACTIVE DEGREES OF FREEDOM", **dict(zip(("UX", "UY", "UZ", "RX", "RY", "RZ"), m.active_dofs)))


def _material_rows(m: Model, g: float, add: Callable) -> None:
    """Materials. g: acceleration of gravity in the units of the file."""
    for x in m.materials.values():
        kind = "Steel" if x.fy else "Concrete" if x.fc else "Other"
        a = m.default_expansion(x)
        add("MATERIAL PROPERTIES 01 - GENERAL", Material=x.name, Type=kind, SymType="Isotropic", TempDepend="No")
        add("MATERIAL PROPERTIES 02 - BASIC MECHANICAL PROPERTIES", Material=x.name, UnitWeight=x.weight,
            UnitMass=x.weight / g if x.mass is None else x.mass, E1=x.E, G12=x.G, U12=x.nu,
            A1=0.0 if a is None else a)
        if kind == "Steel":
            fu = x.fu or x.fy
            add("MATERIAL PROPERTIES 03A - STEEL DATA", Material=x.name, Fy=x.fy, Fu=fu, EffFy=x.fy, EffFu=fu)
        if kind == "Concrete":
            add("MATERIAL PROPERTIES 03B - CONCRETE DATA", Material=x.name, Fc=x.fc, eFc=x.fc, LtWtConc="No")


def _section_rows(m: Model, add: Callable, rep: Report) -> None:
    """Sections of frames and shells."""
    for s in m.sections.values():
        row = _section_row(s)
        add("FRAME SECTION PROPERTIES 01 - GENERAL", **row)
        if any(s.shear_centre) and row["Shape"] != "Channel":
            rep.differ("Shear centre of sections that are not a Channel in SAP2000: it puts the shear force at the centroid", s.name)
    for s in m.nonprismatic.values():
        add("FRAME SECTION PROPERTIES 01 - GENERAL", SectionName=s.name, Shape="Nonprismatic")
        for x in s.segments:
            length = {"LengthType": "Variable", "VarLength": x.length} if x.relative else {"LengthType": "Absolute", "AbsLength": x.length}
            add("FRAME SECTION PROPERTIES 05 - NONPRISMATIC", SectionName=s.name, StartSect=x.start, EndSect=x.end, **length,
                EI33Var=VARIATIONS[x.ei33 - 1], EI22Var=VARIATIONS[x.ei22 - 1])
    for s in m.shell_sections.values():
        add("AREA SECTION PROPERTIES", Section=s.name, Material=s.material, MatAngle=0, AreaType="Shell",
            Type="Shell-Thin" if s.shell_type == "thin" else "Shell-Thick", DrillDOF="Yes", Thickness=s.thickness,
            BendThick=s.thickness)


def _node_rows(m: Model, add: Callable) -> None:
    """Joints with their patterns, supports and springs."""
    for n in m.nodes.values():
        add("JOINT COORDINATES", Joint=n.name, CoordSys="GLOBAL", CoordType="Cartesian", XorR=n.x, Y=n.y, Z=n.z, SpecialJt="Yes")
        for p, v in n.patterns.items():
            add("JOINT PATTERN ASSIGNMENTS", Joint=n.name, Pattern=p, Value=v)
        if any(n.restraint):
            add("JOINT RESTRAINT ASSIGNMENTS", Joint=n.name, **dict(zip(R_DOFS, n.restraint)))
        if n.spring_coupled:
            K = np.array(n.spring_coupled) + np.diag(n.spring)
            add("JOINT SPRING ASSIGNMENTS 2 - COUPLED", Joint=n.name, CoordSys="GLOBAL",
                **{_coupled(i, j): K[i, j] for j in range(6) for i in range(j + 1)})
        elif any(n.spring):
            add("JOINT SPRING ASSIGNMENTS 1 - UNCOUPLED", Joint=n.name, CoordSys="Local", **dict(zip(R_DOFS, n.spring)))


def _frame_rows(m: Model, add: Callable) -> None:
    """Frames and their assignments."""
    for f in m.frames.values():
        add("CONNECTIVITY - FRAME", Frame=f.name, JointI=f.node_i, JointJ=f.node_j, IsCurved="No")
        add("FRAME SECTION ASSIGNMENTS", Frame=f.name, AutoSelect="N.A.", AnalSect=f.section, MatProp="Default",
            **({"NPSectType": "Default"} if f.section in m.nonprismatic else {}))
        if f.angle:
            add("FRAME LOCAL AXES ASSIGNMENTS 1 - TYPICAL", Frame=f.name, Angle=f.angle)
        if any(f.release_i) or any(f.release_j):
            add("FRAME RELEASE ASSIGNMENTS 1 - GENERAL", Frame=f.name, **{k + "I": v for k, v in zip(ENDS, f.release_i)},
                **{k + "J": v for k, v in zip(ENDS, f.release_j)})
        if any(v != 1.0 for v in f.modifiers):
            add("FRAME PROPERTY MODIFIERS", Frame=f.name, **dict(zip(FRAME_MODS, f.modifiers)))
        if f.limit_compression is not None or f.limit_tension is not None:
            row = {"TensLimit": f.limit_tension is not None, "CompLimit": f.limit_compression is not None}
            if f.limit_tension is not None:
                row["Tension"] = f.limit_tension
            if f.limit_compression is not None:
                row["Compression"] = -f.limit_compression
            add("FRAME TENSION AND COMPRESSION LIMITS", Frame=f.name, **row)
        if f.offset_i or f.offset_j:
            add("FRAME OFFSET ALONG LENGTH ASSIGNMENTS", Frame=f.name, Type="User", LengthI=f.offset_i, LengthJ=f.offset_j,
                RigidFactor=f.rigid_zone)


def _shell_rows(m: Model, add: Callable) -> None:
    """Shells and their assignments."""
    for s in m.shells.values():
        add("CONNECTIVITY - AREA", Area=s.name, **{f"Joint{k}": n for k, n in enumerate(s.nodes, start=1)})
        add("AREA SECTION ASSIGNMENTS", Area=s.name, Section=s.section, MatProp="Default")
        if any(v != 1.0 for v in s.modifiers):
            add("AREA STIFFNESS MODIFIERS", Area=s.name, **dict(zip(SHELL_MODS, s.modifiers)))
        if s.angle:
            add("AREA LOCAL AXES ASSIGNMENTS 1 - TYPICAL", Area=s.name, Angle=s.angle)


def _link_and_spring_rows(m: Model, add: Callable) -> None:
    """Links with their properties, line and area springs."""
    for p in m.link_properties.values():
        _link_rows(p, add)
    for x in m.links.values():
        add("CONNECTIVITY - LINK", Link=x.name, JointI=x.node_i, JointJ=x.node_j or x.node_i)
        add("LINK PROPERTY ASSIGNMENTS", Link=x.name, LinkProp=x.prop, LinkFDProp="None", PropMod=1)
        if x.angle:
            add("LINK LOCAL AXES ASSIGNMENTS 1 - TYPICAL", Link=x.name, Angle=x.angle)
    for x in m.line_springs:
        add("FRAME SPRING ASSIGNMENTS", Frame=x.frame, **_spring_row(x))
    for x in m.area_springs:
        add("AREA SPRING ASSIGNMENTS", Area=x.shell, **_spring_row(x, Face="Bottom"))


def _constraint_rows(m: Model, add: Callable) -> None:
    """Rigid floors and joint constraints."""
    for d in m.diaphragms.values():
        add("CONSTRAINT DEFINITIONS - DIAPHRAGM", Name=d.name, CoordSys="GLOBAL", Axis="Z", MultiLevel="No")
        for n in d.nodes:
            add("JOINT CONSTRAINT ASSIGNMENTS", Joint=n, Constraint=d.name)
    for c in m.constraints.values():
        if c.kind in AXIS_KINDS:
            how = {"Axis": c.axis, **({"MultiLevel": "No"} if c.kind == "diaphragm" else {})}
        else:
            how = {f: "Yes" if v else "No" for f, v in zip(R_DOFS if c.kind == "local" else DOF_NAMES, c.dofs)}
        add(f"CONSTRAINT DEFINITIONS - {c.kind.upper()}", Name=c.name, **({} if c.kind == "local" else {"CoordSys": "GLOBAL"}), **how,
            **({"Tolerance": c.tolerance} if c.kind == "weld" else {}))
        for n in c.nodes:
            add("JOINT CONSTRAINT ASSIGNMENTS", Joint=n, Constraint=c.name)


def _combination_rows(m: Model, add: Callable, rep: Report) -> None:
    """Combinations, without those that need a response spectrum case."""
    if m.spectrum_cases:
        rep.differ("Response spectrum cases with their spectra, joint masses and mass source; define them again in SAP2000",
                   *m.spectrum_cases)
    lost = set(m.spectrum_cases)
    while more := {c.name for c in m.combinations.values() if c.name not in lost and lost & set(c.factors)}:
        lost |= more
    if left := [n for n in m.combinations if n in lost]:
        rep.differ("Combinations that use something left out", *left)
    for c in m.combinations.values():
        if c.name in lost:
            continue
        for k, (name, factor) in enumerate(c.factors.items()):
            first = {} if k else {"ComboType": "Linear Add" if c.kind == "linear" else "Envelope", "AutoDesign": "No"}
            add("COMBINATION DEFINITIONS", ComboName=c.name, **first, CaseName=name, ScaleFactor=factor)


def _section_row(s: Section) -> dict:
    head = {"SectionName": s.name, "Material": s.material}
    values = {"Area": s.A, "TorsConst": s.J, "I33": s.I3, "I22": s.I2, "I23": s.I23, "AS2": s.As2, "AS3": s.As3}
    dims = s.dims or {}
    for sap, (shape, fields) in SHAPES.items():
        # SAP2000 calculates the properties of a shape itself. So only shapes that have the properties of their dimensions
        # there are written as a shape.
        if shape == s.shape and not dims.get("root_radius"):
            own = MAKERS[shape](s.name, s.material, **{k: dims[k] for k in fields})
            if all(math.isclose(getattr(own, k), getattr(s, k), rel_tol=1e-9) for k in ("A", "I2", "I3", "J", "As2", "As3", "I23")) and \
                    np.allclose(own.shear_centre, s.shear_centre, rtol=1e-9, atol=0.0):
                row = {**head, "Shape": sap, **{f: dims[k] for k, f in fields.items()}}
                if any(s.shear_centre):
                    row.update(EccV2=s.shear_centre[1], EccV3=s.shear_centre[0], IncludeSCAn="Yes")
                if shape == "I":
                    row.update(t2b=dims["flange_width"], tfb=dims["flange_thickness"])
                return {**row, **values}
    depth = dims.get("depth") or dims.get("diameter") or math.sqrt(12.0 * s.I3 / s.A)
    width = dims.get("width") or dims.get("flange_width") or dims.get("diameter") or math.sqrt(12.0 * s.I2 / s.A)
    W3, W2 = s.Wel3 or s.I3 / (depth / 2), s.Wel2 or s.I2 / (width / 2)
    return {**head, "Shape": "General", "t3": depth, "t2": width, **values, "S33Top": W3, "S33Bot": W3, "S22Left": W2, "S22Right": W2,
            "Z33": s.Wpl3 or W3, "Z22": s.Wpl2 or W2, "R33": math.sqrt(s.I3 / s.A), "R22": math.sqrt(s.I2 / s.A),
            "EccV2": 0, "EccV3": 0, "Cw": s.Iw or 0.0}


def _link_rows(p, add: Callable) -> None:
    more = {} if p.kind == "linear" else {"StiffLOpt": "Effective from Zero", "StiffDOpt": "Initial"}
    add("LINK PROPERTY DEFINITIONS 01 - GENERAL", Link=p.name, LinkType={v: k for k, v in LINK_TYPES.items()}[p.kind], Mass=0, Weight=0,
        RotInert1=0, RotInert2=0, RotInert3=0, DefLength=1, DefArea=1, PDM2I=0, PDM2J=0, PDM3I=0, PDM3J=0, **more, StiffDFact=1)
    for i, dof in enumerate(LINK_DOF_NAMES):
        if not p.dofs[i]:
            continue
        kind, force, move = ("Trans", "Force", "Displ") if i < 3 else ("Rot", "Moment", "Rotation")
        row = {"Link": p.name, "DOF": dof, "Fixed": False}
        if p.kind != "linear":
            row["NonLinear"] = p.nonlinear[i]
        row.update({kind + "KE": p.ke[i], kind + "CE": p.ce[i]})
        if p.nonlinear[i] and p.kind in ("gap", "hook"):
            row.update({kind + "K": p.k[i], kind + "Open": p.dis[i]})
        if i in (1, 2):
            row["DJ"] = p.dj2 if i == 1 else p.dj3
        points = [{force: f, move: d} for d, f in p.curves[i]] or [{}]
        add(LINK_TABLES[p.kind], **row, **points[0])
        for q in points[1:]:
            add(LINK_TABLES[p.kind], Link=p.name, DOF=dof, **q)


def _spring_row(x, **more) -> dict:
    row = {"Type": "Simple", "Stiffness": x.stiffness, "SimpleType": "Tension and Compression", **more}
    if x.direction in ("1", "2", "3"):
        return {**row, "Dir1Type": "Object Axes", "Dir": x.direction}
    return {**row, "Dir1Type": "User Vector", "CoordSys": "GLOBAL", **{f"Vec{a}": int(a == x.direction) for a in "XYZ"}}


def _case_rows(m: Model, c, add: Callable, rep: Report) -> None:
    linear = c.analysis == "linear"
    add("LOAD CASE DEFINITIONS", Case=c.name, Type="LinStatic" if linear else "NonStatic", InitialCond=c.initial_case or "Zero", RunCase="Yes")
    add("CASE - STATIC 1 - LOAD ASSIGNMENTS", Case=c.name, LoadType="Load pattern", LoadName=c.name, LoadSF=1)
    if not linear:
        add("CASE - STATIC 2 - NONLINEAR LOAD APPLICATION", Case=c.name, LoadApp="Full Load")
        add("CASE - STATIC 4 - NONLINEAR PARAMETERS", Case=c.name,
            GeoNonLin={"none": "None", "p_delta": "P-Delta", "large": "Large Displ"}[c.geometry], ResultsSave="Final State",
            # the default tolerance of SAP2000 (1e-4) left 0.02% of the load unbalanced in a P-Delta case (2026-12-24)
            SolScheme="Iterative Events", MaxTotal=10 * c.n_steps + 200, MaxNull=50, EvLumpTol=0.01, MaxEvPerStp=24, MaxIterCS=10,
            MaxIterNR=50, ItConvTol=1e-10)

    def way(direction: str) -> Tuple[dict, dict]:
        d = direction.strip().upper()
        return {"CoordSys": "Local" if d in ("1", "2", "3") else "GLOBAL"}, {"Dir": "Gravity" if d == "GRAVITY" else d}

    def place(load, **at) -> dict:
        """As SAP2000 writes it: relative, with the distances as information."""
        f = m.frames[load.frame]
        L = math.dist(m.nodes[f.node_i].xyz, m.nodes[f.node_j].xyz)
        rel = {k.strip("_"): v if load.relative else v / L for k, v in at.items()}
        return {"DistType": "RelDist", **{"RelDist" + k: v for k, v in rel.items()}, **{"AbsDist" + k: v * L for k, v in rel.items()}}

    def add_frame(table, load, kind, at, values):
        system, d = way(load.direction)
        add(table, Frame=load.frame, LoadPat=c.name, **system, Type=kind, **d, **at, **values)

    total: Dict[str, np.ndarray] = {}
    for x in c.nodal:           # SAP2000 has one row per joint and load pattern
        total[x.node] = total.get(x.node, np.zeros(6)) + x.values
    for n, v in total.items():
        add("JOINT LOADS - FORCE", Joint=n, LoadPat=c.name, CoordSys="GLOBAL", **dict(zip(FORCES, v)))
    total = {}
    for x in c.ground:
        total[x.node] = total.get(x.node, np.zeros(6)) + x.values
    for n, v in total.items():
        add("JOINT LOADS - GROUND DISPLACEMENT", Joint=n, LoadPat=c.name, CoordSys="GLOBAL", **dict(zip(R_DOFS, v)))
    for x in c.distributed:
        add_frame("FRAME LOADS - DISTRIBUTED", x, "Force", place(x, A=x.start, B=x.end), {"FOverLA": x.value, "FOverLB": x.end_value})
    for x in c.point:
        add_frame("FRAME LOADS - POINT", x, "Moment" if x.moment else "Force", place(x, _=x.position),
                  {"Moment" if x.moment else "Force": x.value})
    for x in c.shell:
        system, d = way(x.direction)
        add("AREA LOADS - UNIFORM", Area=x.shell, LoadPat=c.name, **system, **d, UnifLoad=x.value)
    for x in c.shell_pressure:
        add("AREA LOADS - SURFACE PRESSURE", Area=x.shell, LoadPat=c.name, Face=x.face.capitalize(), Pressure=x.value,
            JtPattern=x.pattern or "None")
    for x in c.frame_temperature:
        for kind, fld, v in (("Temperature", "Temp", x.uniform), ("Gradient2", "TempGrad2", x.gradient_2),
                             ("Gradient3", "TempGrad3", x.gradient_3)):
            if v:
                add("FRAME LOADS - TEMPERATURE", Frame=x.frame, LoadPat=c.name, Type=kind, **{fld: v},
                    JtPattern=x.pattern or "None")
    for x in c.shell_temperature:
        if x.uniform:
            add("AREA LOADS - TEMPERATURE", Area=x.shell, LoadPat=c.name, Type="Temperature", Temp=x.uniform,
                JtPattern=x.pattern or "None")
        if x.gradient:
            rep.differ("Temperature gradients of shells", x.shell)
