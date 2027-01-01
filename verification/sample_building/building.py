"""Sample building: five-storey reinforced concrete office to TCVN (loads, combinations, earthquake, design). kN, m.

Plan 6.0 + 7.2 + 6.0 m by 6.0 + 5.0 m, ground storey 4.2 m, others 3.5 m, the last storey only over two bays. Secondary beams in the
7.2 m bay, a stair opening without slab, a balcony of 1.5 m on cantilever beams. Wind and the partitions are assumed values.
"""
from rafistruct import FIXED, FrameDesign, LoadAction, Material, Model, RebarLayout, Section
from rafistruct.combinations_tcvn2737 import CombinationSettings, replace_combinations
from rafistruct.floor import add_slab_loads, panels
from rafistruct.spectra import Spectrum

XS, YS = (0.0, 6.0, 13.2, 19.2), (0.0, 6.0, 11.0)
ZS = (0.0, 4.2, 7.7, 11.2, 14.7, 18.2)
XM = 9.6                                    # secondary beams
SLAB, FINISH, LIVE, ROOF_LIVE = 0.12 * 25.0, 1.5, 3.0, 0.75      # kN/m2
PARTITION, WALL = 1.0, 9.0                  # kN/m2, kN/m on the outer beams
WIND = 1.1                                  # kN/m2, both sides together, assumed
OPENING = (2, 1)                            # bay without slab: stairs


def column_layout():
    return RebarLayout("column", 0.022, cover=0.05, n_bars_2=4, n_bars_3=4, tie_diameter=0.010, tie_spacing=0.15,
                       tie_legs_2=2, tie_legs_3=2)


# steel chosen from the needed areas, m2: (top i, middle, j, bottom i, middle, j), diameter of the 2-leg stirrups every 150 mm
CHOSEN = {"B300x600": ((2200e-6, 1570e-6, 2200e-6, 1900e-6, 1250e-6, 1900e-6), 0.010),
          "B220x500": ((1350e-6, 250e-6, 1350e-6, 600e-6, 700e-6, 600e-6), 0.008)}


def beam_layout(section=None):
    """The areas and stirrups of CHOSEN, or without a section only the position of the bars, to get the needed areas."""
    if section is None:
        return RebarLayout("beam", 0.020, cover_top=0.05, cover_bottom=0.05)
    (ti, tm, tj, bi, bm, bj), tie = CHOSEN[section]
    return RebarLayout("beam", 0.020, cover_top=0.05, cover_bottom=0.05, top_i=ti, top_m=tm, top_j=tj, bottom_i=bi, bottom_m=bm, bottom_j=bj,
                       tie_diameter=tie, tie_spacing=0.15, tie_legs_2=2, tie_legs_3=2)


def building(settings=CombinationSettings(), chosen=False) -> Model:
    m = Model("Sample office building", "kN-m")
    m.add_material(Material("B25", 30.0e6, 0.2, 25.0, concrete_class="B25", rebar_grade="CB400-V", tie_grade="CB240-T"))
    m.add_section(Section.rectangle("C500", "B25", 0.50, 0.50, rebar=column_layout()))
    m.add_section(Section.rectangle("C300x500", "B25", 0.50, 0.30, rebar=column_layout()))
    m.add_section(Section.rectangle("B300x600", "B25", 0.60, 0.30, rebar=beam_layout("B300x600" if chosen else None)))
    m.add_section(Section.rectangle("B220x500", "B25", 0.50, 0.22, rebar=beam_layout("B220x500" if chosen else None)))
    for c, sw in (("DEAD", 1.0), ("FINISH", 0.0), ("WALL", 0.0), ("PARTITION", 0.0), ("LIVE", 0.0), ("ROOF", 0.0),
                  ("WX+", 0.0), ("WX-", 0.0), ("WY+", 0.0), ("WY-", 0.0)):
        m.add_load_case(c, self_weight=sw)

    def exists(i, k):
        return k < 5 or i <= 2                                  # the last storey stops at the third axis

    for k, z in enumerate(ZS):
        for i, x in enumerate(XS):
            for j, y in enumerate(YS):
                if exists(i, k):
                    m.add_node(f"N{i}{j}{k}", x, y, z, FIXED if k == 0 else (False,) * 6)
    live_panels = m.live_panels = []           # of the slab loads, not part of the model file
    for k in range(1, 6):
        n_x = 3 if k < 5 else 2
        for i in range(4):
            for j in range(3):
                if exists(i, k):
                    inner = i in (1, 2)
                    m.add_frame(f"C{i}{j}{k}", f"N{i}{j}{k - 1}", f"N{i}{j}{k}", "C500" if inner else "C300x500",
                                angle=0.0 if inner or j == 1 else 90.0)
                    m.set_frame_design(f"C{i}{j}{k}", FrameDesign(k_major=1.2, k_minor=1.2, member_type="column"))
        for j in range(3):                                      # secondary beams meet these: divided
            m.add_node(f"M{j}{k}", XM, YS[j], ZS[k])
        beams = []
        for j in range(3):
            for i in range(n_x):
                if i == 1:
                    beams += [(f"BX{i}{j}{k}a", f"N1{j}{k}", f"M{j}{k}", "B300x600"), (f"BX{i}{j}{k}b", f"M{j}{k}", f"N2{j}{k}", "B300x600")]
                else:
                    beams.append((f"BX{i}{j}{k}", f"N{i}{j}{k}", f"N{i + 1}{j}{k}", "B300x600"))
        for i in range(n_x + 1):
            for j in range(2):
                beams.append((f"BY{i}{j}{k}", f"N{i}{j}{k}", f"N{i}{j + 1}{k}", "B300x600"))
        for j in range(2):
            beams.append((f"BS{j}{k}", f"M{j}{k}", f"M{j + 1}{k}", "B220x500"))
        floor = [n for n in m.nodes if n.endswith(str(k)) and n[0] in "NM"]
        for n, a, b, s in beams:
            m.add_frame(n, a, b, s)
            m.set_frame_design(n, FrameDesign(member_type="beam", compatibility_torsion=True))
        names = [b[0] for b in beams]
        # balcony of the 7.2 m bay on the south side
        if k in (2, 3, 4):
            for i, a in ((1, f"N10{k}"), (2, f"N20{k}")):
                m.add_node(f"E{i}{k}", XS[i], -1.5, ZS[k])
                m.add_frame(f"BC{i}{k}", a, f"E{i}{k}", "B300x600")
            m.add_frame(f"BE{k}", f"E1{k}", f"E2{k}", "B220x500")
            for n in (f"BC1{k}", f"BC2{k}", f"BE{k}"):
                m.set_frame_design(n, FrameDesign(member_type="beam", compatibility_torsion=True))
                names.append(n)
            floor += [f"E1{k}", f"E2{k}"]
        m.add_diaphragm(f"F{k}", floor)
        found, _ = panels(m, names)
        slab = []
        for p in found:
            c = p.points(m).mean(axis=0)
            stairs = XS[OPENING[0]] < c[0] < XS[OPENING[0] + 1] and YS[OPENING[1]] < c[1] < YS[OPENING[1] + 1]
            if not (stairs and k < 5):
                slab.append(p)
        roof = k == 5
        below_sky = [p for p in slab if roof or (k == 4 and p.points(m).mean(axis=0)[0] > XS[2])]
        indoor = [p for p in slab if p not in below_sky]
        live_panels += indoor
        add_slab_loads(m, "DEAD", slab, SLAB)
        add_slab_loads(m, "FINISH", slab, FINISH)
        if indoor:
            add_slab_loads(m, "PARTITION", indoor, PARTITION)
            add_slab_loads(m, "LIVE", indoor, LIVE)
        if below_sky:
            add_slab_loads(m, "ROOF", below_sky, ROOF_LIVE)
        if k < 5:
            for n, a, b, s in beams:
                (xa, ya, _), (xb, yb, _) = m.nodes[a].xyz, m.nodes[b].xyz
                right = XS[3] if k < 4 else XS[2]
                if (ya == yb and ya in (YS[0], YS[-1]) and max(xa, xb) <= right) or (xa == xb and xa in (XS[0], right)):
                    m.add_distributed_load("WALL", n, "Gravity", WALL)
        # wind: storey forces on the joints of the windward and leeward axes
        top = 0.5 * (ZS[k + 1] - ZS[k]) if k < 5 else 0.0
        h = 0.5 * (ZS[k] - ZS[k - 1]) + top
        wide = XS[3] if k < 5 else XS[2]
        for sign, name in ((1.0, "+"), (-1.0, "-")):
            for j in range(3):
                trib = (YS[min(j + 1, 2)] - YS[max(j - 1, 0)]) / 2.0
                for i in (0, n_x):
                    m.add_nodal_load("WX" + name, f"N{i}{j}{k}", FX=sign * WIND * h * trib / 2.0)
            for i in range(n_x + 1):
                trib = (XS[min(i + 1, n_x)] - XS[max(i - 1, 0)]) / 2.0
                for j in (0, 2):
                    m.add_nodal_load("WY" + name, f"N{i}{j}{k}", FY=sign * WIND * h * trib / 2.0)
        assert abs(sum(l.values[1] for l in m.load_cases["WY+"].nodal if l.node.endswith(str(k))) - WIND * h * wide) < 1e-9
    actions = {"DEAD": LoadAction("permanent", 1.1), "FINISH": LoadAction("permanent", 1.3), "WALL": LoadAction("permanent", 1.1),
               "PARTITION": LoadAction("long_term", 1.2), "LIVE": LoadAction("short_term", 1.3, reduced=0.35),
               "ROOF": LoadAction("short_term", 1.3)}
    for w in ("WX+", "WX-", "WY+", "WY-"):
        actions[w] = LoadAction("short_term", 2.1, group="WIND")
    for c, a in actions.items():
        m.set_load_action(c, a)
    replace_combinations(m, settings)
    # earthquake: ag = 0.08 g on ground C, medium ductility
    m.set_mass_source(False, {"DEAD": 1.0, "FINISH": 1.0, "WALL": 1.0, "PARTITION": 1.0, "LIVE": 0.24})      # DEAD has the self weight
    m.set_modes(15)
    m.add_spectrum(Spectrum("TCVN", ag=0.08, ground="C", q=3.9))
    m.add_spectrum_case("EQ0", {"X": "TCVN", "Y": "TCVN"}, directional="100+30", eccentricity=0.0)
    m.add_spectrum_case("EQ", {"X": "TCVN", "Y": "TCVN"}, directional="100+30")
    g = {"DEAD": 1.0, "FINISH": 1.0, "WALL": 1.0, "PARTITION": 1.0, "LIVE": 0.3}
    m.add_combination("SEIS0", {**g, "EQ0": 1.0})
    m.add_combination("SEIS", {**g, "EQ": 1.0})
    return m
