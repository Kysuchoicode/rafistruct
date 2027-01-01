# Third-party notices

The RafiStruct code is under the MIT licence (`LICENSE`). It uses the libraries below, which keep
their own licences. They are installed by `pip`, not copied into this repository. A packaged
Windows build bundles them (and their own dependencies), so it ships the full licence text of
each one in its folder `licenses`. The Qt libraries stay separate files that the user may replace (LGPL).

| Library | Used for | Licence |
|---|---|---|
| [PyNite](https://github.com/JWock82/Pynite) (PyNiteFEA) | bending part of the Shell-Thin element (`Pynite.Quad3D`), comparison in the tests | MIT |
| [NumPy](https://numpy.org) | arrays, linear algebra | BSD-3-Clause |
| [SciPy](https://scipy.org) | sparse solver | BSD-3-Clause |
| [PySide6 / Qt](https://doc.qt.io/qtforpython-6/) | interface (optional) | LGPL-3.0 (used under the LGPL option) |
| [VTK](https://vtk.org) | 3D graphics (optional) | BSD-3-Clause |
| [PyVista](https://pyvista.org), [pyvistaqt](https://qtdocs.pyvista.org) | 3D graphics (optional) | MIT |
| [openpyxl](https://openpyxl.readthedocs.io) | Excel export (optional) | MIT |
| [python-docx](https://python-docx.readthedocs.io), with [lxml](https://lxml.de) | calculation report as a Word file (optional) | MIT; lxml BSD-3-Clause |

[OpenSeesPy](https://github.com/zhuminjie/OpenSeesPy) (free for research, education and internal use) was used to calculate the results in
`verification/reference/opensees/`. It is not part of RafiStruct, not shipped with it and not needed to use or test it.

The extension of Claude Desktop (`packaging/claude_desktop`) is a separate file. It contains these libraries, each with its licence text:

| Library | Used for | Licence |
|---|---|---|
| [@modelcontextprotocol/server and core](https://github.com/modelcontextprotocol/typescript-sdk) | connection with Claude Desktop | Apache-2.0 |
| [@opentelemetry/api](https://github.com/open-telemetry/opentelemetry-js) | needed by the library above | Apache-2.0 |
| [zod](https://zod.dev) | needed by the library above | MIT |

The web version (`web/`, built by `web/build.py`) contains NumPy, SciPy and the file `Quad3D.py` of PyNite, unchanged, and also:

| Library | Used for | Licence |
|---|---|---|
| [Pyodide](https://pyodide.org) | Python in the browser | MPL-2.0 |
| [CPython](https://www.python.org), inside Pyodide | Python | PSF-2.0 |

[playwright-core](https://playwright.dev) (Apache-2.0) is used only to test it.

## PyNite

No PyNite source code is copied into this repository; `src/rafistruct/shell.py` calls the installed package. The build of the web version copies
`Quad3D.py` with its licence.

> MIT License
>
> Copyright (c) 2018 D. Craig Brinck
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
> associated documentation files (the "Software"), to deal in the Software without restriction,
> including without limitation the rights to use, copy, modify, merge, publish, distribute,
> sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or
> substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT
> NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
> NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES
> OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
> CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Steel section tables: not covered by the MIT licence, not for publication

The files in `src/rafistruct/sections/data/` listed here hold values from the documents below. The MIT licence of
RafiStruct does not cover them. The website terms were read on 2026-12-22; none of them allows
redistribution, so **these files must not be in a public repository, package or installer** unless the
owner gives written permission.

| File | Source | Terms found |
|---|---|---|
| `ec_arcelormittal_2026_3.csv`, `bs_arcelormittal_2026_3.csv` | ArcelorMittal sales programme 2026-3 | [Constructalia terms of use](https://constructalia.arcelormittal.com/en/quick-links/terms-of-use), section 3: no distribution, copying or modification without prior written consent; private, non-commercial use only |
| `jis_nipponsteel_k004.csv` | Nippon Steel catalogue K004en | [Legal notice](https://www.nipponsteel.com/en/terms.html): personal, non-commercial use only; no modification, no transfer to another person |
| `aisc_v14_1.csv` | AISC Shapes Database v14.1 | [AISC terms and conditions](https://www.aisc.org/about-us/terms--conditions/), section 5: personal, internal, non-commercial use only; no redistribution. The database page states no separate licence |
| `supplementary_h_sections.csv` | table supplied by the project owner, original publisher not recorded | unknown, treated as not allowed |

`summary_h_sections.csv` ("Summary of H section") is not in this list and is published: it has only the names and
dimensions of the project owner's own table, and RafiStruct computes the properties. RafiStruct works without the
files listed above; their tables then do not appear in the library.

## Trademarks

SAP2000 is a trademark of Computers and Structures, Inc. (CSI). RafiStruct is an independent project,
not affiliated with, endorsed by or derived from CSI or its software. Other product names belong to
their owners.
