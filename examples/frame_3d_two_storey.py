"""Example: two-storey 3D RC frame, 2x1 bays. Units kN, m.

Run:  python examples/frame_3d_two_storey.py
"""
from rafistruct import FIXED, Analysis, Material, Model, Section

m = Model("Two-storey 3D frame")
m.add_material(Material("C30", E=3.25e7, nu=0.2, weight=25.0))
m.add_section(Section.rectangle("COL40x40", "C30", depth=0.4, width=0.4))
m.add_section(Section.rectangle("BEAM30x60", "C30", depth=0.6, width=0.3))

xs, ys, zs = [0.0, 6.0, 12.0], [0.0, 5.0], [0.0, 3.6, 7.2]
for k, z in enumerate(zs):
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            m.add_node(f"N{i}{j}{k}", x, y, z, restraint=FIXED if k == 0 else (False,) * 6)

for k in range(1, len(zs)):
    for i in range(len(xs)):
        for j in range(len(ys)):
            m.add_frame(f"C{i}{j}{k}", f"N{i}{j}{k-1}", f"N{i}{j}{k}", "COL40x40")
    for j in range(len(ys)):
        for i in range(len(xs) - 1):
            m.add_frame(f"BX{i}{j}{k}", f"N{i}{j}{k}", f"N{i+1}{j}{k}", "BEAM30x60")
    for i in range(len(xs)):
        m.add_frame(f"BY{i}{k}", f"N{i}0{k}", f"N{i}1{k}", "BEAM30x60")

m.add_load_case("DEAD", self_weight=1.0)   # dead load (includes self weight)
m.add_load_case("LIVE")                    # live load
m.add_load_case("WIND")                    # wind along X
for name in m.frames:
    if name.startswith("B"):
        m.add_distributed_load("DEAD", name, "Gravity", 12.0)
        m.add_distributed_load("LIVE", name, "Gravity", 8.0)
for j in range(len(ys)):
    m.add_nodal_load("WIND", f"N0{j}1", FX=15.0)
    m.add_nodal_load("WIND", f"N0{j}2", FX=10.0)

m.add_combination("ULS1", {"DEAD": 1.35, "LIVE": 1.5})
m.add_combination("ULS2", {"DEAD": 1.35, "LIVE": 1.05, "WIND": 1.5})
m.add_combination("ENV", {"ULS1": 1.0, "ULS2": 1.0}, kind="envelope")

a = Analysis(m).run()

print("Top displacements (m), combination ULS2:")
for n in ("N002", "N202"):
    print(f"  {n}:", " ".join(f"{v: .5f}" for v in a.displacement("ULS2", n)))

print("\nTotal base reaction (kN), DEAD:", " ".join(f"{v:.2f}" for v in a.base_reaction("DEAD")[:3]))

print("\nBeam BX001 internal forces for ULS1 (P, V2, V3, T, M2, M3):")
xs_, F = a.frame_forces("ULS1", "BX001", n_stations=5)
for x, f in zip(xs_, F):
    print(f"  x={x:5.2f}  " + " ".join(f"{v:9.2f}" for v in f))

mx, mn = a.frame_forces_at("ENV", "C001", 0.0)
print(f"\nEnvelope M3 at base of column C001: max={mx[5]:.2f}  min={mn[5]:.2f} kNm")
