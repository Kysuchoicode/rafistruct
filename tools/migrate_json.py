"""One-off conversion of model files saved by older (Vietnamese) versions of RafiStruct.

The JSON field names were already English, so old files still open as they are. What this
script changes are the default names that older versions created, so that old models use the
same names as new ones:

    load cases     TT -> DEAD, HT -> LIVE, GIO -> WIND, GX -> WX, GY -> WY
    combinations   BAO -> ENV
    materials      THEP -> STEEL
    sections       COT40x40 -> COL40x40, DAM30x60 -> BEAM30x60
    shell sections SAN150 -> SLAB150, VACH200 -> WALL200
    model name     the old Vietnamese template names

Every reference is updated (frame and shell sections, section materials, combination factors,
the interface's section shapes). Names you typed yourself are left alone. A name is not renamed
if the new name is already used in the file. Extra renames can be given with --map OLD=NEW.

The original file is never overwritten: the result is written next to it as <name>.en<ext>,
or to the path given with -o.

    python tools/migrate_json.py model.scm
    python tools/migrate_json.py model.scm -o model_new.scm --map COT30x30=COL30x30
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from typing import Dict, List, Tuple

CASES = {"TT": "DEAD", "HT": "LIVE", "GIO": "WIND", "GX": "WX", "GY": "WY", "BAO": "ENV"}
MATERIALS = {"THEP": "STEEL"}
SECTIONS = {"COT40x40": "COL40x40", "DAM30x60": "BEAM30x60"}
SHELL_SECTIONS = {"SAN150": "SLAB150", "VACH200": "WALL200"}
MODEL_NAMES = {
    "M\u00f4 h\u00ecnh m\u1edbi": "New model",
    "D\u1ea7m li\u00ean t\u1ee5c": "Continuous beam",
    "Khung ph\u1eb3ng": "Plane frame",
    "Khung kh\u00f4ng gian": "Space frame",
}


def _usable(mapping: Dict[str, str], existing: List[str]) -> Dict[str, str]:
    """Keep only renames whose old name exists and whose new name is free."""
    names = set(existing)
    return {a: b for a, b in mapping.items() if a in names and b not in names}


def migrate(d: dict, extra: Dict[str, str] | None = None) -> Tuple[dict, List[str]]:
    """Return (converted copy of d, list of renames done). d is not changed."""
    d = copy.deepcopy(d)
    extra = extra or {}
    log: List[str] = []

    def names(key):
        return [x["name"] for x in d.get(key, [])]

    case_names = names("load_cases") + names("combinations")
    cases = _usable({**CASES, **{a: b for a, b in extra.items() if a in case_names}}, case_names)
    mats = _usable({**MATERIALS, **extra}, names("materials"))
    secs = _usable({**SECTIONS, **extra}, names("sections"))
    ssecs = _usable({**SHELL_SECTIONS, **extra}, names("shell_sections"))

    for x in d.get("materials", []):
        x["name"] = mats.get(x["name"], x["name"])
    for key, table in (("sections", secs), ("shell_sections", ssecs)):
        for x in d.get(key, []):
            x["name"] = table.get(x["name"], x["name"])
            x["material"] = mats.get(x["material"], x["material"])
    for x in d.get("frames", []):
        x["section"] = secs.get(x["section"], x["section"])
    for x in d.get("shells", []):
        x["section"] = ssecs.get(x["section"], x["section"])
    for x in d.get("load_cases", []):
        x["name"] = cases.get(x["name"], x["name"])
    for x in d.get("combinations", []):
        x["name"] = cases.get(x["name"], x["name"])
        x["factors"] = {cases.get(k, k): v for k, v in x["factors"].items()}
    gui = d.get("gui")
    if isinstance(gui, dict) and isinstance(gui.get("section_shapes"), dict):
        gui["section_shapes"] = {secs.get(k, k): v for k, v in gui["section_shapes"].items()}
    if d.get("name") in MODEL_NAMES:
        log.append(f"model name: {d['name']} -> {MODEL_NAMES[d['name']]}")
        d["name"] = MODEL_NAMES[d["name"]]

    for label, table in (("load case/combination", cases), ("material", mats),
                         ("section", secs), ("shell section", ssecs)):
        log += [f"{label}: {a} -> {b}" for a, b in table.items()]
    return d, log


def _parse_map(items: List[str]) -> Dict[str, str]:
    out = {}
    for it in items:
        if "=" not in it:
            raise ValueError(f"--map needs OLD=NEW, got '{it}'")
        a, b = it.split("=", 1)
        out[a.strip()] = b.strip()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convert an old RafiStruct model file to English names.")
    ap.add_argument("path", help="model file (.scm or .json)")
    ap.add_argument("-o", "--output", help="output path (default: <name>.en<ext> next to the input)")
    ap.add_argument("--map", action="append", default=[], metavar="OLD=NEW",
                    help="extra rename, can be repeated")
    args = ap.parse_args(argv)

    with open(args.path, encoding="utf-8") as fh:
        d = json.load(fh)
    new, log = migrate(d, _parse_map(args.map))
    root, ext = os.path.splitext(args.path)
    out = args.output or f"{root}.en{ext or '.json'}"
    if os.path.abspath(out) == os.path.abspath(args.path):
        raise ValueError("The output path must differ from the input; the original is never overwritten")
    if os.path.exists(out):
        raise FileExistsError(f"'{out}' already exists; choose another path with -o")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(new, fh, ensure_ascii=False, indent=1)
    print("\n".join(log) if log else "No old default names found; content copied unchanged.")
    print(f"Written: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
