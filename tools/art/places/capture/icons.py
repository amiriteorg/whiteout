"""256 px icons with transparency, rendered from the shipped models by the game's own renderer: game/assets/textures/icons/<name>.png. icons.py [name,name]"""
import json
import os
import re
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec  # noqa: E402

src = open(os.path.join(spec.HERE, "relics.py")).read()
ns = {}
exec(re.search(r"^ICONS = \{.*?\n\n", src, re.S | re.M).group(0), ns)
names = [n for n in (sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else ns["ICONS"]) if n in ns["ICONS"]]
if not names:
    sys.exit(0)
os.makedirs(spec.ICONS, exist_ok=True)
shots = [dict(out=os.path.join(spec.ICONS, n + ".png"), size=[1024, 1024], shrink=256, ground="none", items=[dict(model=spec.path(n))], cam=dict(icon=ns["ICONS"][n], margin=.10)) for n in names]
with tempfile.TemporaryDirectory() as t:
    json.dump(dict(shots=shots), open(t + "/shots.json", "w"))
    r = subprocess.run([os.path.join(spec.ROOT, "tools/godot.sh"), "--path", os.path.join(spec.ROOT, "game"), "--rendering-method", "gl_compatibility", "--script", os.path.join(HERE, "shot.gd"), "--", t + "/shots.json"], capture_output=True, text=True)
bad = [ln for ln in (r.stdout + r.stderr).splitlines() if "SCRIPT ERROR" in ln or "SHADER ERROR" in ln or "Parse Error" in ln]
if bad or r.stdout.count("SHOT ") != len(shots):
    sys.exit("icons failed:\n" + "\n".join(bad or [r.stdout[-1500:], r.stderr[-1500:]]))
print("icons: %d rendered" % len(shots))
