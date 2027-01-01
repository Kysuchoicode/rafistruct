"""Build the extension of Claude Desktop (.mcpb, a zip file). Needs Node.js with npm; the user of the extension does not.

    python packaging/claude_desktop/build.py [output folder, default dist]
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from rafistruct import APP_NAME, __version__  # noqa: E402
from rafistruct.assistant.channel import description  # noqa: E402

LOGO = HERE.parents[1] / "src" / "rafistruct" / "gui" / "logo" / "rafistruct-256.png"
NOT_NEEDED = (".map", ".d.ts", ".d.mts", ".d.cts")


def manifest() -> dict:
    d = description()
    return {
        "manifest_version": "0.3", "name": APP_NAME.lower(), "display_name": APP_NAME, "version": __version__,
        "description": f"Lets Claude read the structural model that is open in {APP_NAME} on this computer.",
        "author": {"name": f"{APP_NAME} contributors"}, "license": "MIT", "icon": "icon.png",
        "server": {"type": "node", "entry_point": "server.mjs",
                   "mcp_config": {"command": "node", "args": ["${__dirname}/server.mjs"], "env": {}}},
        "tools": [{"name": t["name"], "description": t["description"]} for t in d["tools"]],
        "compatibility": {"platforms": ["win32"], "runtimes": {"node": ">=20.0.0"}}}


def build(folder: Path) -> Path:
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("npm was not found: install Node.js 20 or newer")
    subprocess.run([npm, "ci", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=HERE, check=True)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{APP_NAME.lower()}.mcpb"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest(), indent=2, ensure_ascii=False))
        z.writestr("description.json", json.dumps(description(), indent=1, ensure_ascii=False))
        z.write(LOGO, "icon.png")
        for f in ("server.mjs", "package.json"):
            z.write(HERE / f, f)
        for f in sorted((HERE / "node_modules").rglob("*")):
            if f.is_file() and not f.name.endswith(NOT_NEEDED):
                z.write(f, f.relative_to(HERE).as_posix())
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "dist"))
