"""Merges the build reports in the given folder into game/assets/MANIFEST-characters.json."""
import glob
import hashlib
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "assets", "MANIFEST-characters.json")
old = json.load(open(PATH)) if os.path.exists(PATH) else {"files": {}}
files = old["files"]
for f in glob.glob(os.path.join(sys.argv[1], ".*.json")):
    info = json.load(open(f))
    name = os.path.basename(f)[1:-5]
    p = os.path.join(ROOT, "game", "assets", "models", info["file"])
    e = dict(id=name, kind=info["kind"], file="models/" + info["file"], generator="tools/art/characters/build.py", creator="WHITEOUT character_art (procedural, no external sources)", licence="project-owned original work",
             sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), bytes=os.path.getsize(p), triangles=info["triangles"], vertices=info["vertices"], materials=info["materials"], bones=info["bones"])
    for k in ("clips", "speeds", "support_hand", "ankle"):
        if k in info:
            e[k] = info[k]
    files[name] = e
json.dump({"version": 1, "external_sources": [], "notes": {
    "loop": "clips with loop=true must be set to loop by the game; GLB has no loop flag",
    "phase": "in every human gait the left foot lands at 0.0 and the right foot at 0.5 of the clip",
    "speed": "m/s the clip was made for; play at speed/speed to keep feet planted",
    "ride": "in ride and ride_fast the hips bone stays at (0, 0.80, 0): put the model 0.80 m under the mount's seat bone; the trousers reach 0.18 to 0.23 m below the hips bone, so the seat bone wants to be about 0.12 to 0.16 m above the back",
    "hang": "wings.glb goes on back_socket; in hang, glide and flap the fists are 0.27 m to each side, 0.60 up and 0.34 forward of it, chest axes",
    "colour": "COLOR_0 is linear, alpha = 1 - emission; Godot Compatibility needs linear-to-sRGB in the shader"}, "files": files}, open(PATH, "w"), indent=1, sort_keys=True)
print("manifest: %d files, %.1f MB" % (len(files), sum(e["bytes"] for e in files.values()) / 1e6))
