"""Display options of a model view, View > Set Display Options (Qt-free, so it can
be tested and saved). Only what is drawn changes; the model and the analysis never do."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields

from ..model import FRAME_MODIFIER_NAMES, SHELL_MODIFIER_NAMES, Model

COLOR_BY = ("objects", "sections", "materials", "groups", "white")
VIEW_TYPES = ("standard", "extrude")


@dataclass
class DisplayOptions:
    # object options
    joint_labels: bool = False
    joint_restraints: bool = True
    joint_springs: bool = True
    joint_diaphragms: bool = True       # rigid floors and joint constraints: lines from their centre to the nodes
    joint_invisible: bool = False
    frame_labels: bool = False
    frame_sections: bool = False        # section name next to each frame
    frame_local_axes: bool = False
    frame_releases: bool = True
    frame_end_offsets: bool = True      # thick line over each end offset
    frame_modifiers: bool = False       # names and values next to the frame
    frame_limits: bool = False
    frame_springs: bool = False
    frames_visible: bool = True
    shell_labels: bool = False
    shell_sections: bool = False
    shell_local_axes: bool = False
    shell_modifiers: bool = False
    shell_springs: bool = False
    shells_visible: bool = True
    link_labels: bool = False
    link_sections: bool = False         # link property name
    links_visible: bool = True
    # general options
    grid: bool = True
    color_by: str = "objects"
    view_type: str = "standard"
    shrink: bool = False
    fill: bool = True
    edges: bool = True

    def check(self) -> "DisplayOptions":
        if self.color_by not in COLOR_BY:
            raise ValueError(f"Display options: color_by '{self.color_by}' is not one of {COLOR_BY}")
        if self.view_type not in VIEW_TYPES:
            raise ValueError(f"Display options: view_type '{self.view_type}' is not one of "
                             f"{VIEW_TYPES}")
        return self

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "DisplayOptions":
        """Unknown keys are ignored and missing keys get their default (settings saved by
        another version)."""
        names = {f.name for f in fields(DisplayOptions)}
        return DisplayOptions(**{k: v for k, v in (d or {}).items() if k in names}).check()


def frame_assign_text(m: Model, name: str, o: DisplayOptions) -> str:
    """Property modifiers, tension/compression limits and line springs of a frame, as chosen in the options."""
    f, out = m.frames[name], []
    if o.frame_modifiers:
        out += [f"{k}={v:g}" for k, v in zip(FRAME_MODIFIER_NAMES, f.modifiers) if v != 1.0]
    if o.frame_limits:
        out += [f"{k} max {v:g}" for k, v in (("C", f.limit_compression), ("T", f.limit_tension)) if v is not None]
    if o.frame_springs:
        out += [f"k{x.direction}={x.stiffness:g}" for x in m.line_springs if x.frame == name]
    return ", ".join(out)


def shell_assign_text(m: Model, name: str, o: DisplayOptions) -> str:
    """Property modifiers and area springs of a shell, as chosen in the options."""
    out = []
    if o.shell_modifiers:
        out += [f"{k}={v:g}" for k, v in zip(SHELL_MODIFIER_NAMES, m.shells[name].modifiers) if v != 1.0]
    if o.shell_springs:
        out += [f"k{x.direction}={x.stiffness:g}" for x in m.area_springs if x.shell == name]
    return ", ".join(out)
