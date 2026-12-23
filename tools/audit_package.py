#!/usr/bin/env python3
"""Fails when a public package holds anything only the server may know: case truth, or server code.

usage: audit_package.py index.pck
Texts are searched as UTF-8 in the raw package and in in the source of every script that ships;
server scripts are caught by path.
"""
import json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
blob = pathlib.Path(sys.argv[1]).read_bytes()
case = json.loads((root / "server_content/cases/silent_relay.json").read_text())
secrets = []
for f in case["facts"].values():
    secrets += [f["title"], f["text"]]
for npc in case["npcs"].values():
    secrets += [t["text"] for t in npc["topics"]] + [g["text"] for g in npc["greeting"]]
secrets += [x["text"] for x in case["secrets"] + case["wilds"]] + [x["text"] for x in case["echoes"].values()]
secrets += [t for g in case["guide"]["stages"].values() for t in [g["text"]] + [h["text"] for h in g["help"]]] + [t["text"] for t in case["guide"]["tales"]]
secrets += [case["hollow"]["title"], case["hollow"]["text"]]
secrets += [e["text"] for e in case["endings"].values()] + list(case["resolution"]["hints"].values())
secrets += [case["resolution"][k] for k in ("solved", "unsolved", "wrong_suspect", "wrong_motive")]
secrets += [s for row in case["chain"] for s in (row if isinstance(row, list) else [row]) if isinstance(s, str)]
# The same truth in every other language it is written in.
for other in sorted((root / "server_content/cases").glob("silent_relay.*.json")):
    said = json.loads(other.read_text())
    secrets += [said[s] for s in list(secrets) if s in said]
found = [s for s in secrets if len(s) > 12 and s.encode() in blob]
paths = [p for p in ("scripts/server/", "server_content", "case_engine", "silent_relay") if p.encode() in blob]
# The class list names every script in the project; a name is harmless, a file is not.
files = [p for p in ("scripts/server/room.gdc", "scripts/server/case_engine.gdc", "scripts/server/server_main.gdc",
                     "scripts/server/room.gd.remap", "silent_relay.json", "silent_relay.da.json") if p.encode() in blob]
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
