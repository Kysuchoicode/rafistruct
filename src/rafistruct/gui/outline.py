"""Content of the model tree (no Qt here): what the model contains, and what a double click on it does."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import List

from ..model import STRUCTURE_TYPES
from .document import Document, natsorted
from .units import text as units_text


@dataclass
class Entry:
    text: str
    action: str = ""  # what a double click does, see MainWindow.open_entry; "" = nothing
    name: str = ""
    children: List["Entry"] = field(default_factory=list)


def structure_type(active_dofs) -> str:
    return next((k for k, v in STRUCTURE_TYPES.items() if v == tuple(active_dofs)), "Other")


def _folder(title: str, action: str, names, item_action: str = "", texts=None) -> Entry:
    names = list(names)
    return Entry(f"{title} ({len(names)})", action,
                 children=[Entry(texts[n] if texts else n, item_action or action, n) for n in names])


def _by_section(title: str, objects, action: str) -> Entry:
    count = Counter(o.section for o in objects)
    return Entry(f"{title} ({sum(count.values())})", action,
                 children=[Entry(f"{s} ({count[s]})", action, s) for s in natsorted(count)])


def mass_text(m) -> str:
    """What the masses come from, in one line."""
    parts = ["elements and joint masses"] if m.mass_source.elements else []
    return " + ".join(parts + [f"{f:g} {c}" for c, f in m.mass_source.loads.items()]) or "none"


def outline(doc: Document) -> List[Entry]:
    m = doc.model
    held = sum(any(n.restraint) for n in m.nodes.values())
    objects = [Entry(f"Nodes ({len(m.nodes)})", "select_nodes",
                     children=[Entry(f"Supports ({held})", "select_supports")] if held else []),
               _by_section("Frames", m.frames.values(), "select_frames"),
               _by_section("Shells", m.shells.values(), "select_shells")]
    if m.links:
        objects.append(Entry(f"Links ({len(m.links)})", "select_links"))
    if m.diaphragms:
        objects.append(_folder("Rigid Floors", "", m.diaphragms, "select_floor",
                               {n: f"{n} ({len(d.nodes)} nodes)" for n, d in m.diaphragms.items()}))
    if m.constraints:
        objects.append(_folder("Joint Constraints", "", m.constraints, "select_constraint",
                               {n: f"{n} ({c.kind.capitalize()}, {len(c.nodes)} nodes)" for n, c in m.constraints.items()}))
    kinds = {c.name: f"{c.name} (envelope)" if c.kind == "envelope" else c.name for c in m.combinations.values()}
    earthquake = [] if not (m.spectra or m.spectrum_cases) else [Entry("Earthquake", children=[
        Entry(f"Mass source: {mass_text(m)}", "mass_source"),
        _folder("Response Spectra", "spectra", m.spectra),
        _folder("Response Spectrum Cases", "spectrum_cases", m.spectrum_cases)])]
    return [
        Entry("Project", children=[
            Entry(f"Name: {m.name}", "rename_model"),
            Entry(f"Units: {units_text(m.units, m.temperature_unit)}", "units"),
            Entry(f"Structure type: {structure_type(m.active_dofs)}", "analysis_options"),
            Entry(f"Grid: {len(doc.grid.x)} x {len(doc.grid.y)} x {len(doc.grid.z)} lines", "grid")]),
        Entry("Properties", children=[
            _folder("Materials", "materials", m.materials),
            _folder("Frame Sections", "sections", m.frame_sections()),
            _folder("Shell Sections", "shell_sections", m.shell_sections),
            _folder("Link Properties", "link_properties", m.link_properties),
            *([Entry(f"Named Property Sets ({sum(map(len, m.property_sets.values()))})", "property_sets")]
              if any(m.property_sets.values()) else [])]),
        Entry("Structural Objects", children=objects),
        _folder("Groups", "groups", m.groups, "select_group",
                {g: f"{g} ({len(doc.group_objects(g))})" for g in m.groups}),
        Entry("Loads", children=[
            *([_folder("Joint Patterns", "joint_patterns", m.joint_patterns)] if m.joint_patterns else []),
            _folder("Load Cases", "load_cases", m.load_cases),
            _folder("Load Combinations", "combinations", m.combinations, texts=kinds)]),
        *earthquake,
    ]


def objects_of(doc: Document, action: str, name: str = "") -> set:
    """The elements that an entry with a "select_..." action stands for."""
    m = doc.model
    if action == "select_nodes":
        return {("node", n) for n in m.nodes}
    if action == "select_supports":
        return {("node", n.name) for n in m.nodes.values() if any(n.restraint)}
    if action == "select_frames":
        return {("frame", f.name) for f in m.frames.values() if name in ("", f.section)}
    if action == "select_shells":
        return {("shell", s.name) for s in m.shells.values() if name in ("", s.section)}
    if action == "select_links":
        return {("link", n) for n in m.links}
    if action == "select_floor":
        return {("node", n) for n in m.diaphragms[name].nodes}
    if action == "select_constraint":
        return {("node", n) for n in m.constraints[name].nodes}
    if action == "select_group":
        return set(doc.group_objects(name))
    raise ValueError(f"'{action}' does not select elements")
