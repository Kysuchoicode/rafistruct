"""Check of the arguments of an assistant against the small part of JSON schema that the tools use."""
from __future__ import annotations

import math

def _is(kind: str, v) -> bool:
    if kind == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if kind == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    return isinstance(v, {"string": str, "boolean": bool, "array": list, "object": dict}[kind])


def check(v, schema: dict, where: str) -> None:
    """ValueError with a text for the assistant if v does not fit the schema."""
    kind = schema["type"]
    if not _is(kind, v):
        wanted = "a list of texts" if kind == "array" and schema["items"]["type"] == "string" else f"of type {kind}"
        raise ValueError(f"{where} must be {wanted}, got {str(v)[:80]!r}")
    if "enum" in schema and v not in schema["enum"]:
        raise ValueError(f"{where} must be one of {', '.join(map(str, schema['enum']))}, got {v!r}")
    if kind == "string" and schema.get("minLength") and not v.strip():
        raise ValueError(f"{where} must not be empty")
    if kind == "array":
        low, high = schema.get("minItems", 0), schema.get("maxItems", math.inf)
        if not low <= len(v) <= high:
            raise ValueError(f"{where} must have " + (f"{low} entries" if low == high else f"{low} or more entries" if high == math.inf
                                                      else f"{low} to {high} entries") + f", got {len(v)}")
        for k, x in enumerate(v, 1):
            check(x, schema["items"], f"{where}, entry {k},")
    elif kind == "object":
        if "properties" not in schema:
            return
        known = schema["properties"]
        for k in v:
            if k not in known:
                raise ValueError(f"{where}: unknown argument '{k}'. Known: {', '.join(known)}")
        for k in schema.get("required", ()):
            if k not in v:
                raise ValueError(f"{where}: '{k}' is missing")
        for k, x in v.items():
            check(x, known[k], f"{where}: '{k}'")
