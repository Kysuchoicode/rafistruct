"""What the web page can ask RafiStruct to do (ROADMAP 17). Runs in the browser, in the Web Worker of worker.js.

Only calls the RafiStruct API: no formula here. Answers are JSON texts. Errors are raised, worker.js hands them to the page.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
from typing import Optional

import numpy as np
from rafistruct import __version__
from rafistruct.gui import checks, results
from rafistruct.gui.document import Document

_doc: Optional[Document] = None


def _plain(x):
    """Values that JSON has: numpy numbers become Python numbers, a value that is not finite becomes None (Python would write NaN,
    which JSON.parse refuses)."""
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_plain(v) for v in x]
    if isinstance(x, np.generic):
        x = x.item()
    return None if isinstance(x, float) and not math.isfinite(x) else x


def _text(x) -> str:
    return json.dumps(_plain(x), ensure_ascii=False, allow_nan=False)


def document() -> Document:
    if _doc is None:
        raise RuntimeError("No model is open")
    return _doc


def _table(name: str) -> dict:
    header, rows = results.build_table(document(), name)
    return {"header": header, "rows": rows}


def _messages() -> list:
    return [{"kind": x.kind, "text": x.text} for x in document().messages]


def version() -> str:
    return _text(__version__)


def open_model(text: str) -> str:
    """Open the text of a .scm file. A file that cannot be read leaves the model that was open before."""
    global _doc
    handle, path = tempfile.mkstemp(suffix=".scm")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(text)
        doc = Document.open(path)
    finally:
        os.remove(path)
    doc.path = None
    doc.messages = checks.find_problems(doc) + checks.changed_results(doc)
    _doc = doc
    m = doc.model
    return _text({"name": m.name, "units": m.units, "nodes": len(m.nodes), "frames": len(m.frames), "shells": len(m.shells),
                  "links": len(m.links), "cases": [*m.load_cases, *m.spectrum_cases], "combinations": list(m.combinations),
                  "messages": _messages()})


def run() -> str:
    """Run every load and response spectrum case. ``error`` is the reason when the analysis failed; there are no results then."""
    doc = document()
    error = checks.run(doc)
    details = doc.last_run
    return _text({"error": details.error if error is not None else None, "seconds": details.seconds, "unknowns": details.unknowns,
                  "equilibrium": details.largest_error, "messages": _messages(),
                  "base_reactions": None if error is not None else _table("Base reactions")})
