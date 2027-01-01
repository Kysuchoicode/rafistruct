"""Stability of members whose section varies along them, EN 1993-1-1:2005+A1:2014 clause 6.3.4 (roadmap step 13.17b).

Clauses 6.3.1 to 6.3.3 are written for uniform members. The general method 6.3.4 also covers members that are not uniform, in compression
and/or bending in their plane. The National Annex may limit its field of application, and the checks say so. (SCI P397, 2012, section
7.4.1: it is the only guidance of the standard on how haunched members are to be verified.) For each design combination:

- alpha_ult,k: smallest factor on the design loads at which the characteristic resistance of a cross-section is reached,
  NEd/NRk + My,Ed/My,Rk = 1 (6.3.4(4)), with the effects of the deformation and imperfections in the plane (6.3.4(2)). Here: a bow
  e0 of Table 5.1 between the points braced in the plane, and all moments multiplied by
  1 / (1 - alpha / alpha_cr,ip), alpha_cr,ip = critical factor for buckling in the plane. NRk = A fy; My,Rk with Wpl in class 1 and 2,
  Wel in class 3. The moments are multiplied also when they come from a P-Delta case (safe side);
- alpha_cr,op: smallest critical factor out of the plane, with lateral and lateral-torsional buckling (``varying_buckling.py``), load
  at the centroid;
- lambda_op = sqrt(alpha_ult,k / alpha_cr,op) (6.64); chi_op = the smaller of chi (6.3.1, curve z-z of Table 6.2) and chi_LT (6.3.2.2,
  Table 6.4), 6.3.4(4)a), with the least favourable curve along the member;
- chi_op alpha_ult,k / gamma_M1 >= 1 (6.63). The ratio is gamma_M1 / (chi_op alpha_ult,k).

Not supported, with the reason: class 4, bending about the minor axis, torsion, other shapes, a jump of the depth, effective length
factors out of the plane above 1, brace spacings that do not divide the member into equal parts, cantilevers, parts of a longer member.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import numpy as np

from . import ec3
from .framework import MemberData, VaryingSection
from .results import CheckResult
from .varying_buckling import NotCovered, OutOfPlane, in_plane_factor, mesh

if TYPE_CHECKING:
    from .ec3 import EC3

NAME = "member stability"
CLAUSE = "EN 1993-1-1 6.3.4 (general method)"
# Table 5.1 (recommended values): e0 / L for elastic and plastic resistance of the cross-section
BOW = {"a0": (1 / 350, 1 / 300), "a": (1 / 300, 1 / 250), "b": (1 / 250, 1 / 200), "c": (1 / 200, 1 / 150), "d": (1 / 150, 1 / 100)}
RANK = ("a0", "a", "b", "c", "d")


def braced_points(L: float, ratio: float, what: str) -> List[float]:
    """Positions of the braces for an unbraced length ``ratio`` L; the ends are braced."""
    n = round(1.0 / ratio) if ratio <= 1.0 + ec3.PART_TOL else 0
    if n < 1:
        raise NotCovered(f"the unbraced length ratio {what} = {ratio:g} is above 1 (part of a longer member)")
    if abs(n * ratio - 1.0) > 0.01:         # 0.33 for three equal parts
        raise NotCovered(f"the unbraced length ratio {what} = {ratio:g} does not divide the member into equal parts, so the "
                         "positions of the braces are not known")
    return [L * k / n for k in range(n + 1)]


def alpha_ult(n: float, m: float, bow: float, cr: float) -> float:
    """Factor a with a n + (a m + a bow) / (1 - a / cr) = 1; n, m, bow: shares of the resistance used by NEd, MEd, NEd e0."""
    if n + m + bow <= 0.0:
        return math.inf
    if math.isinf(cr):
        return 1.0 / (n + m + bow)
    # a^2 n / cr - a (n + m + bow + 1 / cr) + 1 = 0; the smaller root is below cr
    b = n + m + bow + 1.0 / cr
    return 2.0 / (b + math.sqrt(max(b * b - 4.0 * n / cr, 0.0)))


def _geometry(code: "EC3", md: MemberData, s: dict):
    from dataclasses import replace
    data = code._inputs(replace(md, section=s))
    if data is None:
        raise NotCovered(f"section '{s.get('name')}' is not a doubly symmetric I-section with dimensions")
    return data[0]


def check_varying(code: "EC3", md: MemberData, section: VaryingSection) -> List[CheckResult]:
    base: Dict[str, float] = {"gamma_M1": code.gamma_M1}
    try:
        return _check(code, md, section, base)
    except NotCovered as exc:
        return [CheckResult.not_supported(NAME, CLAUSE, f"the section varies along the member: {exc}", values=base, member_check=True)]


def _check(code: "EC3", md: MemberData, section: VaryingSection, base: Dict[str, float]) -> List[CheckResult]:
    d, L, fy, E, G = md.design, md.length, md.material.get("fy"), md.material.get("E"), md.material.get("G")
    cuts = {x: [(s, _geometry(code, md, s)) for s in section.at(x)] for x in sorted({st.x for st in md.stations} | set(section.breaks))}
    if md.cantilever or any(md.free_ends):
        raise NotCovered("a free end (cantilever) is not supported")
    if any(md.runs_on):
        raise NotCovered("the frame is only a part of a longer member: nothing holds the node where the next frame goes on. Model the member "
                         "between its supports as one frame with a section of several segments, or model the members that brace it")
    for k in ("k_minor", "k_ltb"):
        if getattr(d, k) > 1.0 + 1e-9:
            raise NotCovered(f"the effective length factor {k} = {getattr(d, k):g} is above 1")
    lateral = braced_points(L, d.l_minor, "l_minor")
    twist = braced_points(L, d.l_ltb, "l_ltb")
    in_plane = braced_points(L, d.l_major, "l_major")
    for x, here in cuts.items():
        depths = [g.h - g.tf for _, g in here]
        if max(depths) - min(depths) > 1e-6 * max(depths):
            raise NotCovered(f"the depth of the section jumps at {x:.0f} mm from end i")

    # least favourable buckling curves along the member
    every = [g for here in cuts.values() for _, g in here]
    curves = [ec3.flexural_curves(g) for g in every]
    if None in curves:
        raise NotCovered("a rolled I-section with h/b > 1.2 and tf > 100 mm has no buckling curve in Table 6.2")
    curve_y, curve_z = (max((c[k] for c in curves), key=RANK.index) for k in (0, 1))
    curve_lt = max((ec3.ltb_curve(g, "general") for g in every), key=RANK.index)

    # elastic buckling models
    points = sorted({*lateral, *twist, *in_plane, *section.breaks})
    nodes = mesh(L, points)
    cache: Dict[float, dict] = {}

    def one(x: float) -> Tuple[dict, ec3.IGeometry]:
        if x not in cache:
            s = section.at(x)[0]           # only read inside the elements
            cache[x] = (s, _geometry(code, md, s))
        return cache[x]

    def prop(x: float) -> Dict[str, float]:
        s, g = one(x)
        return {"h": g.h - g.tf, "Iz": s["I2"], "It": s["J"], "r02": (s["I2"] + s["I3"]) / s["A"]}
    model = OutOfPlane(nodes, prop, E, G, [(x, "lateral") for x in lateral] + [(x, "twist") for x in twist], no_twist=d.ltb_restrained)

    best: Optional[CheckResult] = None
    for combo in md.combinations:
        r = _combination(code, md, combo, cuts, nodes, model, lambda x: E * one(x)[0]["I3"], in_plane, (curve_y, curve_z, curve_lt), fy, base)
        if r is not None and (best is None or r.ratio > best.ratio):
            best = r
    return [] if best is None else [best]


def _combination(code, md, combo, cuts, nodes, model, EIy, in_plane, curves, fy, base) -> Optional[CheckResult]:
    sts = md.forces(combo)
    d, zero = md.design, ec3.ZERO
    xs = np.array([st.x for st in sts])
    small = min((s for here in cuts.values() for s, _ in here), key=lambda s: s["A"])
    if any(abs(st["M2"]) > zero * s["Wpl2"] * fy for st in sts for s, _ in cuts[st.x]):
        raise NotCovered("bending about the minor axis is outside 6.3.4, which covers bending in the plane of the member only")
    if any(abs(st["T"]) > code._torque_noise(g, s, fy) for st in sts for s, g in cuts[st.x]):
        raise NotCovered("torsion is not supported")
    N = np.array([st["P"] if abs(st["P"]) > zero * small["A"] * fy else 0.0 for st in sts])
    M = np.array([st["M3"] for st in sts])
    M[np.abs(M) <= zero * min(s["Wpl3"] for here in cuts.values() for s, _ in here) * fy] = 0.0
    if not N.any() and not M.any():
        return None
    comp = np.maximum(-N, 0.0)
    N_at = lambda x: np.interp(x, xs, comp)
    M_at = lambda x: np.interp(x, xs, M)
    cr_ip = in_plane_factor(nodes, EIy, N_at, in_plane) / max(d.k_major, 1.0) ** 2 if comp.any() else math.inf
    cr_op = model.factor(N_at, M_at)

    curve_y, curve_z, curve_lt = curves
    a_ult, worst = math.inf, None
    span = in_plane[1]
    for st, n, m in zip(sts, N, M):
        for s, g in cuts[st.x]:
            if n == 0.0 and m == 0.0:
                continue
            cls = ec3.classify(g, fy, s["A"], -n, m != 0.0, False).cls
            if cls == 4:
                raise NotCovered(f"class 4 cross-section at {st.x:.0f} mm from end i (combination {combo}); effective properties to EN 1993-1-5 "
                                 "are not supported")
            NRk, MRk = s["A"] * fy, (s["Wpl3"] if cls <= 2 else s["Wel3"]) * fy
            e0 = span * BOW[curve_y][1 if cls <= 2 else 0] * abs(math.sin(math.pi * st.x / span))
            a = alpha_ult(abs(n) / NRk, abs(m) / MRk, max(-n, 0.0) * e0 / MRk, cr_ip)
            if a < a_ult:
                a_ult, worst = a, (st, cls, s, e0, NRk, MRk, n, m)
    lam = math.sqrt(a_ult / cr_op)                                                  # (6.64); 0 when nothing can buckle
    chi_z = ec3.chi_flexural(lam, ec3.ALPHA[curve_z]) if comp.any() else 1.0        # 6.3.1.2 (6.49)
    chi_lt = ec3.chi_flexural(lam, ec3.ALPHA[curve_lt]) if M.any() else 1.0         # 6.3.2.2 (6.56)
    chi = min(chi_z, chi_lt)                                                        # 6.3.4(4)a)
    st, cls, s, e0, NRk, MRk, n, m = worst
    vals = dict(base, fy=fy, **{"class": float(cls)}, A=s["A"], NRk=NRk, My_Rk=MRk, NEd=-n, My_Ed=abs(m), e0=e0, alpha_ult_k=a_ult, lambda_op=lam,
                chi=chi_z, chi_LT=chi_lt, chi_op=chi)
    for k, v in (("alpha_cr_op", cr_op), ("alpha_cr_in_plane", cr_ip)):
        if math.isfinite(v):
            vals[k] = v
    note = "; twist prevented all along (ltb_restrained)" if d.ltb_restrained else ""
    return CheckResult(NAME, f"6.3.4 (6.63), (6.64), general method (its use may be limited by the National Annex); chi_op = min(chi, chi_LT), curves "
                       f"{curve_z} and {curve_lt}; bow of Table 5.1 curve {curve_y}{note}", code.gamma_M1 / (chi * a_ult), None, None, vals, combo,
                       st.x, member_check=True)
