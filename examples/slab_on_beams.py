"""Example: two-bay RC slab on beams and columns. Units kN, m.

Run:  python examples/slab_on_beams.py
"""
from rafistruct import FIXED, Analysis, Material, Model, Section

m = Model("Slab on beams")
m.add_material(Material("C30", E=3.25e7, nu=0.2, weight=25.0))
m.add_section(Section.rectangle("COL40", "C30", 0.4, 0.4))
m.add_section(Section.rectangle("BEAM30x60", "C30", 0.6, 0.3))
m.add_shell_section("SLAB15", "C30", 0.15)

H, n = 3.6, 8  # storey height, number of shell elements along each bay edge
xs, ys = [0.0, 6.0, 12.0], [0.0, 5.0]
for i in range(2):
    m.mesh_quad(f"S{i}", [(xs[i], 0, H), (xs[i + 1], 0, H), (xs[i + 1], 5, H), (xs[i], 5, H)],
                n, n, "SLAB15")

for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        m.add_node(f"M{i}{j}", x, y, 0, restraint=FIXED)
        m.add_frame(f"C{i}{j}", f"M{i}{j}", m.find_node(x, y, H), "COL40")

# Beams are divided to follow the slab mesh so they connect to the shell nodes
k = 0
for y in ys:
    for i in range(2):
        for s in range(n):
            x0 = xs[i] + 6.0 * s / n
            m.add_frame(f"BX{k}", m.find_node(x0, y, H), m.find_node(x0 + 6.0 / n, y, H), "BEAM30x60")
            k += 1
for x in xs:
    for s in range(n):
        y0 = 5.0 * s / n
        m.add_frame(f"BY{k}", m.find_node(x, y0, H), m.find_node(x, y0 + 5.0 / n, H), "BEAM30x60")
        k += 1

m.add_load_case("DEAD", self_weight=1.0)
m.add_load_case("LIVE")
for s in m.shells:
    m.add_shell_load("DEAD", s, "Gravity", 1.5)   # finishes
    m.add_shell_load("LIVE", s, "Gravity", 3.0)
m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})

a = Analysis(m).run()
mid = m.find_node(3.0, 2.5, H)
print(f"Deflection at middle of bay 1 (ULS): {a.displacement('ULS', mid)[2]*1000:.2f} mm")
sh = next(s for s, v in m.shells.items() if mid in v.nodes)
f = a.shell_forces("ULS", sh, m.shells[sh].nodes.index(mid))
print("Slab forces at middle of bay 1 (kNm/m, kN/m):",
      ", ".join(f"{k}={v:.2f}" for k, v in f.items()))
print("Total vertical reaction DEAD + LIVE:",
      f"{a.base_reaction('DEAD')[2]:.1f} + {a.base_reaction('LIVE')[2]:.1f} kN")
