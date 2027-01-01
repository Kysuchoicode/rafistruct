<img src="https://raw.githubusercontent.com/Kysuchoicode/rafistruct/main/src/rafistruct/gui/logo/rafistruct-256.png" alt="RafiStruct logo: a truss on a fixed and a roller support" width="128">

# RafiStruct

**Free structural analysis software for frames, trusses, slabs and walls**,
made for engineers who cannot afford commercial software. A Windows desktop program and a Python library.

> **Disclaimer.** Provided "as is", without warranty of any kind (see `LICENSE`). A qualified engineer must check
> every model and result independently before using it for a real structure, and remains responsible for the design.

## Features

- **Analysis:** linear, P-Delta, large displacements (frames), nonlinear links, vibration and response spectrum.
- **Design checks:** steel to EN 1993-1-1, AISC 360-22 and TCVN 5575:2024; concrete beams and columns to
  EN 1992-1-1, ACI 318-19 and TCVN 5574:2018. An unsupported case is reported as "not supported", never as a pass.
- **Interface:** 3D view, PDF and Word reports, Excel export, `.s2k` and DXF files, user guide (F1).

## Quick start

**Windows:** run `rafistruct-<version>-setup.exe` from the [releases](https://github.com/Kysuchoicode/rafistruct/releases). The installer is not signed,
so Windows may warn at the first start.

**pip:** `pip install "rafistruct[gui]"`, then `rafistruct-gui`. Without `[gui]` only the library is installed.

**Source:** download this repository, extract it and double-click `run_gui.bat`.

**Python** (units are not converted: here kN and m):

```python
from rafistruct import FIXED, Analysis, Material, Model, Section

m = Model("Cantilever")
m.add_material(Material("C30", E=3.25e7, nu=0.2, weight=25.0))      # kN, m
m.add_section(Section.rectangle("B30x60", "C30", depth=0.6, width=0.3))
m.add_node("A", 0, 0, 0, restraint=FIXED)
m.add_node("B", 5, 0, 0)
m.add_frame("F1", "A", "B", "B30x60")
m.add_load_case("DEAD", self_weight=1.0)
m.add_load_case("LIVE")
m.add_distributed_load("LIVE", "F1", "Gravity", 10.0)
m.add_combination("ULS", {"DEAD": 1.35, "LIVE": 1.5})

a = Analysis(m).run()
print(a.displacement("ULS", "B"))           # UX, UY, UZ, RX, RY, RZ
print(a.frame_forces_at("ULS", "F1", 0.0))  # P, V2, V3, T, M2, M3 at the support
print(a.reaction("ULS", "A"))
```

## Requirements

- Windows installer: no Python and no administrator rights.
- pip and source: Python 3.11 or newer (from [python.org](https://www.python.org/downloads/), with "Add python.exe to
  PATH" ticked).
- Interface: a graphics driver with OpenGL 3.2 or newer.

## Verification and limits

- 317 models compared with OpenSeesPy 3.8.0. Linear frames agree within 2e-6; shells and nonlinear cases differ
  more ([table and causes](https://github.com/Kysuchoicode/rafistruct/blob/main/TECHNICAL_NOTES.md#verification)).
- Member checks are compared with published worked examples, named in the tests.
- No member checks with earthquake combinations, no automatic wind loads, no beam-slab offset, quadrilateral shells
  only. Most checks do not cover class 4 or slender sections.

The limits of each part are in the [technical notes](https://github.com/Kysuchoicode/rafistruct/blob/main/TECHNICAL_NOTES.md).

## Development

```
pip install -e ".[test]"
python -m pytest
python examples/frame_3d_two_storey.py
```

Claude Desktop extension (Node.js 20 or newer): `python packaging/claude_desktop/build.py`. Windows packages: see the
top of `packaging/windows/build.py`. Web version, in development: `python web/build.py`, see its top.

## Contributing

Report a wrong result or propose a change in [Issues](https://github.com/Kysuchoicode/rafistruct/issues). For a wrong result, attach the model file and say
what you expected and from which source. Changes are listed in `CHANGELOG.md`.

## Licence

MIT, see `LICENSE`. Third-party libraries, data and trademarks: `THIRD_PARTY_NOTICES.md`. Section tables of
manufacturers are not covered by the MIT licence and are not published.
