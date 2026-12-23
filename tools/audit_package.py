#!/usr/bin/env python3
"""Fails when a public package holds anything only the server may know: case truth, or server code.

usage: audit_package.py index.pck
Texts are searched as UTF-8 in the raw package and in in the source of every script that ships;
server scripts are caught by path.
"""
import json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
blob = pathlib.Path(sys.argv[1]).read_bytes()
cases = root / "server_content/cases"
case_files = sorted(cases.glob("*.json"))


def private_lines(item, key=""):
    """Includes all spoken and written text, also nested help, endings and translations."""
    if isinstance(item, dict):
        for name, value in item.items():
            yield from private_lines(value, "text" if key in ("motives", "hints") else name)
    elif isinstance(item, list):
        for value in item:
            yield from private_lines(value, key)
    elif isinstance(item, str) and key in ("text", "objective", "chain", "solved", "unsolved", "wrong_suspect", "wrong_motive"):
        yield item


secrets = []
stories = [p for p in case_files if "." not in p.stem]
if not {"silent_relay", "borrowed_light"}.issubset({p.stem for p in stories}):
    sys.exit("Case missing from package audit")
for path in stories:
    case = json.loads(path.read_text())
    lines = list(private_lines(case)) + [f["title"] for f in case["facts"].values()] + [case["hollow"]["title"]]
    secrets.extend(lines)
    for other in sorted(cases.glob(path.stem + ".*.json")):
        said = json.loads(other.read_text())
        secrets.extend(said[line] for line in lines if line in said)

found = [s for s in secrets if len(s) > 12 and s.encode() in blob]
paths = [p for p in ("scripts/server/", "server_content", "case_engine", *(case.stem for case in stories)) if p.encode() in blob]
# The class list names every script in the project; a name is harmless, a file is not.
files = [p for p in ("scripts/server/room.gdc", "scripts/server/case_engine.gdc", "scripts/server/server_main.gdc",
                     "scripts/server/room.gd.remap", *(case.name for case in case_files)) if p.encode() in blob]
# Exported scripts are compressed, so look for the same texts in the sources of everything that ships.
for f in sorted((root / "game").rglob("*")):
    if f.suffix in {".gd", ".json", ".tscn", ".tres", ".html", ".cfg", ".godot"} and "scripts/server" not in f.as_posix() and ".godot/" not in f.as_posix():
        text = f.read_text(errors="replace")
        found += [f"{f.name}: {s}" for s in secrets if len(s) > 12 and s in text]
print(f"package audit: {len(secrets)} secret texts checked, {len(found)} found; server files packed: {files or 'none'}"
      + (f"; mentions of {paths} in the class list" if paths and not files else ""))
for f in found:
    print("  LEAK", f[:90])
sys.exit(1 if found or files else 0)
