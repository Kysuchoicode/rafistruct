"""Shared framework of the member checks (roadmap step 3.2).

A design code module (``ec3.py``, ``aisc360_22.py``, ...) is an object with:

- ``name``: code and edition, for example "EN 1993-1-1:2005+A1:2014";
- ``basis``: the load combination basis it goes with, "EN1990", "ASCE7" or "TCVN2737" (CLAUDE.md: never mix
  load and resistance factors of the two systems);
- ``check_member(member: MemberData) -> list[CheckResult]``: every quantity it receives is in
  N, mm, MPa (conversion in ``units.py`` only); it returns its checks, including a
  "not supported" check with the reason for anything outside its scope;
- optionally ``station_fractions(design: FrameDesign) -> list[float]``: further stations it needs,
  as fractions of the member length (for example the quarter points of each unbraced segment for
  the AISC 360-22 Cb factor);
- optionally ``needs_torsion = True``: the split of the torque into St Venant and warping torsion
  (``torsion.py``) is then calculated and given as ``MemberData.torsion``;
- optionally ``check_varying(member: MemberData, section: VaryingSection) -> list[CheckResult]``: the stability of a member whose
  section varies along it (the resistance at each station comes from ``check_member`` with ``section_only``);
- optionally ``parameters() -> dict``: the parameters in use (nationally determined parameters,
  resistance factors), shown in the design report.

The framework collects the design combinations (expanding envelopes into their linear
components), computes the internal forces at the stations of each member,
calls the code and picks the governing check. It contains no design formula.
"""
from __future__ import annotations

import datetime
import math
from dataclasses import asdict, dataclass, field, replace
from typing import TYPE_CHECKING, Callable, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

import numpy as np

from ..analysis import Analysis
from ..model import DESIGN_BASES, FrameDesign, Model
from ..nonprismatic import Profile
from .results import CheckResult, DesignReport, MemberResult
from .units import DesignUnits

if TYPE_CHECKING:
    from .torsion import MemberTorsion

VARYING_STATIONS = 21       # least number of stations for the stability of a member whose section varies
FORCE_NAMES = ("P", "V2", "V3", "T", "M2", "M3")


@dataclass
class StationForces:
    """Internal forces of one design combination at one station, signs of Analysis.frame_forces_at, in N and N mm."""

    combination: str
    x: float                 # distance from end i, mm
    forces: np.ndarray       # P, V2, V3, T, M2, M3
    gross: Optional[Dict[str, float]] = None       # M2, M3 as sums of the absolute values of the load cases (sway magnifier)

    def __getitem__(self, name: str) -> float:
        return float(self.forces[FORCE_NAMES.index(name)])


@dataclass
class MemberData:
    """Everything a design code needs for one member, in N, mm, MPa."""

    frame: str
    length: float                    # mm
    section: dict                    # DesignUnits.section()
    material: dict                   # DesignUnits.material()
    design: FrameDesign              # K factors, unbraced length ratios, C1, Cb, member type
    combinations: List[str]          # design combinations, in order
    stations: List[StationForces] = field(default_factory=list)
    torsion: Optional["MemberTorsion"] = None      # None: the split of T is not calculated
    free_ends: Tuple[bool, bool] = (False, False)   # an end that nothing else holds (tip of a cantilever)
    cantilever: bool = False                        # the member, or the line of frames that it is a part of, ends at a free end
    runs_on: Tuple[bool, bool] = (False, False)     # an end where the member only continues in the next frame, without support
    # moments M3 (N mm) of the frames in which the member goes on, per combination, outwards from end i and from end j, in the sense of this
    # frame: [(distance from the end, M3)]. None: not worked out, or a next frame whose axis 2 is not parallel
    beyond: Optional[Dict[str, Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]]] = None
    section_only: bool = False                     # check the resistance of the section only, not the stability of the member

    def forces(self, combination: str) -> List[StationForces]:
        """Stations of one combination, ordered from end i to end j."""
        return [s for s in self.stations if s.combination == combination]


class VaryingSection:
    """The section along a member whose section varies, in mm; positions x from end i in mm."""

    def __init__(self, profile: Profile, units: DesignUnits):
        self._profile, self._units = profile, units
        self.breaks = [x * units.length for x in profile.breaks]       # ends of the segments, with 0 and the length

    def at(self, x: float) -> List[dict]:
        """DesignUnits.section() at x: two where two segments meet."""
        x = x / self._units.length
        return [self._units.section(p.shape_at(x)) for p in self._profile.parts_at(x)]


class DesignCode(Protocol):
    name: str
    basis: str

    def check_member(self, member: MemberData) -> List[CheckResult]:
        ...


@dataclass(frozen=True)
class DesignCombination:
    """A linear result used for design: label, linear case/combination name and factor."""

    label: str
    case: str
    factor: float


def design_combinations(model: Model, analysis: Analysis, basis: str,
                        combinations: Optional[Sequence[str]] = None) -> List[DesignCombination]:
    """Design combinations for a code of the given basis.

    combinations=None: every combination whose ``basis`` matches. Given names must be combinations
    (not load cases, which are unfactored) with the matching basis. Envelope combinations are
    replaced by their linear components, labelled "ENVELOPE (COMPONENT)".
    """
    if basis not in DESIGN_BASES:
        raise ValueError(f"Design basis '{basis}' is not one of {DESIGN_BASES}")
    if combinations is None:
        names = [n for n, c in model.combinations.items() if c.basis == basis]
        if not names:
            raise ValueError(f"Model '{model.name}': no load combination has basis '{basis}' "
                             "(set Combination.basis); the design checks need factored combinations")
    else:
        names = list(combinations)
        for n in names:
            if n not in model.combinations:
                kind = "a load case (unfactored)" if n in model.load_cases else "not defined"
                raise ValueError(f"Design combination '{n}' is {kind}; give load combinations")
            b = model.combinations[n].basis
            if b != basis:
                raise ValueError(f"Combination '{n}' has basis {b!r}, the design code needs '{basis}' "
                                 "(load and resistance factors of different systems are not mixed)")
    out: List[DesignCombination] = []
    for n in names:
        comps = analysis.linear_components(n)
        if model.combinations[n].kind == "linear":
            out.append(DesignCombination(n, n, 1.0))
        else:
            for case, fac in comps:
                label = f"{n} ({case})" if fac == 1.0 else f"{n} ({fac:g} x {case})"
                out.append(DesignCombination(label, case, fac))
    return out


def station_positions(model: Model, analysis: Analysis, frame: str, n_stations: int = 11,
                      extra_fractions: Sequence[float] = ()) -> List[float]:
    """Stations (model length units from end i, between the faces of a frame with end offsets): n_stations equally spaced points, the points a
    design code asks for (extra_fractions, fractions of the length), every point load position
    (just before and just after, to catch the shear jump) and every start and end of a partial
    distributed load."""
    if n_stations < 2:
        raise ValueError(f"Frame '{frame}': at least 2 stations are needed, got {n_stations}")
    L = analysis.elements[frame].L
    lo, hi = analysis.elements[frame].clear         # with end offsets: from face to face
    xs = set(np.linspace(lo, hi, n_stations).tolist())
    xs.update(float(f) * L for f in extra_fractions if 0.0 <= f <= 1.0 and lo <= float(f) * L <= hi)
    eps = 1e-9 * L
    for lc in model.load_cases.values():
        for l in lc.point:
            if l.frame == frame:
                a = l.position * L if l.relative else l.position
                xs.update(x for x in (a - eps, a + eps) if lo <= x <= hi)
        for l in lc.distributed:
            if l.frame == frame:
                for a in ((l.start * L, l.end * L) if l.relative else (l.start, l.end)):
                    if lo <= a <= hi:
                        xs.add(a)
    if frame in analysis.profiles:
        xs.update(analysis.profiles[frame].breaks)
    out: List[float] = []
    for x in sorted(xs):
        if not out or x - out[-1] > 0.5 * eps:
            out.append(x)
    return out


def _zero_shear_points(xs: List[float], F: np.ndarray, L: float,
                       middle: Optional[Dict[int, np.ndarray]] = None) -> List[float]:
    """Positions between two stations where V2 or V3 is zero: the moment extrema. Between the stations
    above the load is uniform (load ends and point loads are stations), so V is linear there and the
    root is exact. With trapezoidal loads V is quadratic: ``middle`` gives the forces at the middle of
    the intervals {interval: forces}, and the roots of the parabola are exact too. The tiny interval
    across a point load (a jump, not a root) is skipped."""
    if middle:
        return _zero_shear_quadratic(xs, F, middle)
    extra = []
    for col in (1, 2):
        v = F[:, col]
        for k in range(len(xs) - 1):
            if xs[k + 1] - xs[k] > 1e-6 * L and v[k] * v[k + 1] < 0.0:
                extra.append(xs[k] + v[k] / (v[k] - v[k + 1]) * (xs[k + 1] - xs[k]))
    return extra


def _zero_shear_quadratic(xs: List[float], F: np.ndarray, middle: Dict[int, np.ndarray]) -> List[float]:
    extra = []
    for k, mid in middle.items():
        for col in (1, 2):
            v0, vm, v1 = float(F[k, col]), float(mid[col]), float(F[k + 1, col])
            # V = v0 + b t + a t^2 with t = 0..1 over the interval
            a, b = 2.0 * (v0 + v1 - 2.0 * vm), 4.0 * vm - 3.0 * v0 - v1
            size = max(abs(v0), abs(vm), abs(v1))
            if size == 0.0:
                continue
            if abs(a) <= 1e-9 * size:
                roots = [-v0 / b] if b else []
            else:
                disc = b * b - 4.0 * a * v0
                if disc < 0.0:
                    continue
                q = -0.5 * (b + math.copysign(math.sqrt(disc), b))
                roots = [q / a] + ([v0 / q] if q else [])
            extra += [xs[k] + t * (xs[k + 1] - xs[k]) for t in roots if 0.0 < t < 1.0]
    return extra


def free_ends(model: Model, frame: str) -> Tuple[bool, bool]:
    """Ends of a frame at which nothing holds the node: no support, spring, link, floor or other element."""
    f = model.frames[frame]

    def free(node: str) -> bool:
        n = model.nodes[node]
        return not (any(n.restraint) or any(n.spring) or n.spring_coupled is not None
                    or any(node in (o.node_i, o.node_j) for k, o in model.frames.items() if k != frame)
                    or any(node in s.nodes for s in model.shells.values())
                    or any(node in (k.node_i, k.node_j) for k in model.links.values())
                    or any(node in x.nodes for x in (*model.diaphragms.values(), *model.constraints.values())))
    return free(f.node_i), free(f.node_j)


def is_cantilever(model: Model, frame: str) -> bool:
    """A free end (``free_ends``) closes the frame, or the straight line of frames in which it goes on without anything that could hold
    the joints between them (``only_divided``, and no restraint at all)."""
    def goes_on(this: str, end: int) -> Optional[str]:
        f = model.frames[this]
        node = (f.node_i, f.node_j)[end]
        if any(model.nodes[node].restraint) or not only_divided(model, this)[end]:
            return None
        others = [k for k, o in model.frames.items() if k != this and node in (o.node_i, o.node_j)]
        return others[0] if len(others) == 1 else None

    for end in (0, 1):
        this, out, seen = frame, end, set()
        while this is not None and this not in seen:
            seen.add(this)
            if free_ends(model, this)[out]:
                return True
            f = model.frames[this]
            node, this = (f.node_i, f.node_j)[out], goes_on(this, out)
            if this is not None:
                out = 1 if model.frames[this].node_i == node else 0
    return False


def runs_on(model: Model, frame: str) -> Tuple[bool, bool]:
    """Ends at which another frame of the same section goes on in a straight line and nothing carries the node vertically
    (a restraint, spring, link or shell, or a frame that is not horizontal): the joint only divides a longer member."""
    def axis(name):
        f = model.frames[name]
        d = np.subtract(model.nodes[f.node_j].xyz, model.nodes[f.node_i].xyz)
        return d / np.linalg.norm(d)

    f, own = model.frames[frame], axis(frame)

    def on(node: str) -> bool:
        n = model.nodes[node]
        if any(n.restraint[:3]) or any(n.spring[:3]) or n.spring_coupled is not None \
                or any(node in s.nodes for s in model.shells.values()) or any(node in (k.node_i, k.node_j) for k in model.links.values()):
            return False
        others = [(k, o) for k, o in model.frames.items() if k != frame and node in (o.node_i, o.node_j)]
        straight = [k for k, o in others if o.section == f.section and abs(float(axis(k) @ own)) > 0.9999]
        carried = any(abs(float(axis(k)[2])) > 0.2 for k, _ in others if k not in straight)
        return bool(straight) and not carried
    return on(f.node_i), on(f.node_j)


def beyond(model: Model, analysis: Analysis, frame: str, combos: List[DesignCombination], units: DesignUnits,
           n_stations: int = 11) -> Optional[Dict[str, Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]]]:
    """``MemberData.beyond``: M3 in the frames that continue the member at the ends of ``runs_on``, up to the next support of the line."""
    from ..element import local_axes

    def axes(name):
        f = model.frames[name]
        return local_axes(model.nodes[f.node_i].xyz, model.nodes[f.node_j].xyz, f.angle)[0]

    own = axes(frame)
    sides: List[Dict[str, List[Tuple[float, float]]]] = []
    for end in (0, 1):
        rows: Dict[str, List[Tuple[float, float]]] = {c.label: [] for c in combos}
        this, out, start, seen = frame, end, 0.0, {frame}
        while runs_on(model, this)[out]:
            f = model.frames[this]
            node = (f.node_i, f.node_j)[out]
            d = axes(this)[0]
            this = next((k for k, o in model.frames.items() if k not in seen and node in (o.node_i, o.node_j) and o.section == f.section
                         and abs(float(axes(k)[0] @ d)) > 0.9999), None)
            if this is None:
                break
            seen.add(this)
            if float(axes(this)[1] @ own[1]) < 0.9999:          # turned about its axis: M3 is another moment
                return None
            out = 1 if model.frames[this].node_i == node else 0
            L = analysis.elements[this].L
            base, varies = station_positions(model, analysis, this, n_stations), _varying_load(model, this)
            # with axis 2 the same, M3 > 0 puts the same face in tension in both senses of axis 1
            for c in combos:
                xs, F = _forces_at_stations(analysis, this, c, base, varies)
                part = [(start + (x if out else L - x) * units.length, float(row[5]) * units.moment) for x, row in zip(xs, F)]
                rows[c.label] += part if out else part[::-1]
            start += L * units.length
        sides.append(rows)
    return {c.label: (sides[0][c.label], sides[1][c.label]) for c in combos}


def only_divided(model: Model, frame: str) -> Tuple[bool, bool]:
    """Ends at which another frame goes on in a straight line, with any section, and nothing else is connected that could hold the
    member sideways or in its plane. A restraint counts only if it holds the node across the member in its plane (local axis 2):
    those out of a plane frame are there for the model, not for the structure."""
    from ..element import local_axes
    f = model.frames[frame]
    R, _ = local_axes(model.nodes[f.node_i].xyz, model.nodes[f.node_j].xyz, f.angle)

    def divided(node: str) -> bool:
        n = model.nodes[node]
        if any(r and abs(R[1][k]) > 0.1 for k, r in enumerate(n.restraint[:3])) or any(n.spring[:3]) or n.spring_coupled is not None \
                or any(node in s.nodes for s in model.shells.values()) or any(node in (k.node_i, k.node_j) for k in model.links.values()) \
                or any(node in x.nodes for x in (*model.diaphragms.values(), *model.constraints.values())):
            return False
        others = [o for k, o in model.frames.items() if k != frame and node in (o.node_i, o.node_j)]
        along = [abs(float(local_axes(model.nodes[o.node_i].xyz, model.nodes[o.node_j].xyz, 0.0)[0][0] @ R[0])) > 0.9999 for o in others]
        return bool(along) and all(along)
    return divided(f.node_i), divided(f.node_j)


def _gross_moments(model: Model, analysis: Analysis, name: str, frame: str, x: float) -> np.ndarray:
    """|M2|, |M3| of the load cases of a linear combination, added with the absolute values of their factors: no part of the
    combination (for example its sway moments) can be larger."""
    if name in model.combinations:
        return sum((abs(f) * _gross_moments(model, analysis, k, frame, x) for k, f in model.combinations[name].factors.items()), np.zeros(2))
    return np.abs(analysis.frame_forces_at(name, frame, x, relative=False)[4:6])


def _forces_at_stations(analysis: Analysis, frame: str, c: DesignCombination, base: Sequence[float], varies: bool) -> Tuple[List[float], np.ndarray]:
    """Stations of a frame, with those of zero shear, and the forces there, in model units."""
    L = analysis.elements[frame].L

    def at(x):
        return analysis.frame_forces_at(c.case, frame, x, relative=False) * c.factor
    F = np.array([at(x) for x in base])
    xs = list(base)
    middle = {k: at(0.5 * (xs[k] + xs[k + 1])) for k in range(len(xs) - 1)
              if xs[k + 1] - xs[k] > 1e-6 * L} if varies else None
    extra = _zero_shear_points(xs, F, L, middle)
    if extra:
        rows = {x: F[k] for k, x in enumerate(xs)}
        rows.update({x: at(x) for x in extra})
        xs = sorted(rows)
        F = np.array([rows[x] for x in xs])
    return xs, F


def _varying_load(model: Model, frame: str) -> bool:
    return any(l.frame == frame and l.varies for lc in model.load_cases.values() for l in lc.distributed)


def _load_cases(model: Model, name: str) -> Dict[str, float]:
    """{load case: factor} of a combination or load case. A name within a combination is the load case first, as in the analysis."""
    c = model.combinations.get(name)
    if c is None:
        return {name: 1.0} if name in model.load_cases else {}
    out: Dict[str, float] = {}
    for k, f in c.factors.items():
        for case, g in ({k: 1.0} if k in model.load_cases else _load_cases(model, k)).items():
            out[case] = out.get(case, 0.0) + f * g
    return out


def member_data(model: Model, analysis: Analysis, frame: str, combos: List[DesignCombination],
                units: DesignUnits, n_stations: int = 11,
                extra_fractions: Sequence[float] = ()) -> MemberData:
    f = model.frames[frame]
    L = analysis.elements[frame].L
    scale = np.array([units.force] * 3 + [units.moment] * 3)
    base = station_positions(model, analysis, frame, n_stations, extra_fractions)
    stations: List[StationForces] = []
    d = model.design_data(frame)
    magnified = any(v is not None and v > 1.0 for v in (d.delta_s_major, d.delta_s_minor))
    # (self-weight grows along a frame with a varying section)
    varies = _varying_load(model, frame) or frame in analysis.profiles
    for c in combos:
        xs, F = _forces_at_stations(analysis, frame, c, base, varies)
        new = [StationForces(c.label, x * units.length, F[k] * scale) for k, x in enumerate(xs)]
        if magnified:
            for s, x in zip(new, xs):
                s.gross = dict(zip(("M2", "M3"), _gross_moments(model, analysis, c.case, frame, x) * abs(c.factor) * units.moment))
        stations.extend(new)
    varies = frame in analysis.profiles
    section = analysis.profiles[frame].parts[0].a if varies else model.sections[f.section]
    return MemberData(frame, L * units.length, dict(units.section(section), name=f.section),
                      units.material(model.materials[section.material]),
                      model.design_data(frame), [c.label for c in combos], stations,
                      free_ends=free_ends(model, frame), cantilever=is_cantilever(model, frame), runs_on=runs_on(model, frame))


def _check_stations(profile: Profile, code: DesignCode, md: MemberData, units: DesignUnits,
                    whole: Optional[Callable[[], MemberData]] = None) -> List[CheckResult]:
    """Member with a section that varies along it: the resistance at every station with the section there, and the stability with
    ``code.check_varying``, for which ``whole`` gives the forces at closer stations. Without a rule for such a member in the code
    module it is never passed."""
    best: Dict[str, CheckResult] = {}
    unsupported: Dict[str, CheckResult] = {}
    at: Dict[float, List[StationForces]] = {}
    for s in md.stations:
        at.setdefault(s.x, []).append(s)
    for x, stations in at.items():
        for part in profile.parts_at(x / units.length):
            one = replace(md, section=units.section(part.shape_at(x / units.length)), stations=stations, section_only=True)
            for r in code.check_member(one):
                if r.ratio is None:
                    unsupported.setdefault(r.name, r)
                elif r.name not in best or r.ratio > best[r.name].ratio:
                    best[r.name] = r
    out = [unsupported.get(n) or best[n] for n in dict.fromkeys([*best, *unsupported])]
    if hasattr(code, "check_varying"):
        return out + code.check_varying(whole(), VaryingSection(profile, units))
    return out + [CheckResult.not_supported("member stability", code.name, "the section varies along the member: only the resistance "
                                            "of the section at each station was checked, not buckling", member_check=True)]


def check_members(analysis: Analysis, code: DesignCode, frames: Optional[Iterable[str]] = None,
                  combinations: Optional[Sequence[str]] = None, n_stations: int = 11) -> DesignReport:
    """Run a design code on frames (default: all) for the design combinations of its basis."""
    model = analysis.model
    units = DesignUnits.from_model(model)
    # combinations with a response spectrum case: never passed over in silence, every member says that they were not checked
    given = [n for n, c in model.combinations.items() if c.basis == code.basis] if combinations is None else list(combinations)
    seismic = [n for n in given if analysis.uses_spectrum(n)]
    static = [n for n in given if n not in seismic] if seismic else combinations
    combos = [] if seismic and not static else design_combinations(model, analysis, code.basis, static)
    # results of an equilibrium that is not stable are no ground for a check: every member says so
    unstable = [(c.label, t) for c in combos for t in [analysis.unstable_part(c.case)] if t]
    names = list(model.frames) if frames is None else [str(x) for x in frames]
    members = {}
    torsion = None
    if getattr(code, "needs_torsion", False):
        from .torsion import TorsionModel      # (torsion.py uses the stations of this module)
        torsion = TorsionModel(analysis, combos, units) if combos else None
    for fr in names:
        if fr not in model.frames:
            raise KeyError(f"Frame '{fr}' does not exist")
        wanted = getattr(code, "station_fractions", None)
        extra = wanted(model.design_data(fr)) if wanted is not None else ()
        md = member_data(model, analysis, fr, combos, units, n_stations, extra)
        if combos and any(md.runs_on) and getattr(code, "needs_beyond", False) and (md.section.get("rebar") or {}).get("kind") == "beam":
            md.beyond = beyond(model, analysis, fr, combos, units, n_stations)
        if not combos:
            checks = []
        elif fr in analysis.profiles:
            def whole(fr=fr, extra=extra):
                fine = member_data(model, analysis, fr, combos, units, max(n_stations, VARYING_STATIONS), extra)
                return replace(fine, runs_on=only_divided(model, fr))
            checks = _check_stations(analysis.profiles[fr], code, md, units, whole)
        else:
            if torsion is not None:
                md.torsion = torsion.member(fr, md.stations)
            checks = list(code.check_member(md))
        checks += [CheckResult.not_supported("earthquake", code.name, f"combination '{n}' has a response spectrum case: its forces "
                                             "have no sign, member checks with them are not available", combination=n) for n in seismic]
        checks += [CheckResult.not_supported("stability of the structure", code.name, f"combination '{n}', {text}", combination=n)
                   for n, text in unstable]
        at = {(s.combination, s.x): s for s in md.stations}
        for c in checks:
            s = at.get((c.combination, c.station))
            if s is not None:
                c.forces = {k: s[k] for k in FORCE_NAMES}
        members[fr] = MemberResult(fr, code.name, checks, {
            "length": md.length, "section": md.section, "material": md.material,
            "design": asdict(md.design)})
    from .. import __version__
    parameters = getattr(code, "parameters", None)
    return DesignReport(code.name, units.units, members, model.name, code.basis,
                        {} if parameters is None else dict(parameters()),
                        [c.label for c in combos] + seismic, __version__, datetime.date.today().isoformat(),
                        _definitions(model, given))


def _definitions(model: Model, names: Iterable[str]) -> Dict[str, str]:
    """The combinations with their factors, each followed by the combinations it contains."""
    from ..combinations_common import definition

    out: Dict[str, str] = {}

    def add(name: str) -> None:
        c = model.combinations.get(name)
        if c is not None and name not in out:
            out[name] = definition(c)
            for k in c.factors:
                add(k)
    for name in names:
        add(name)
    return out
