"""Collects the build notes of the enemies into game/assets/MANIFEST-enemies.json."""
import glob
import hashlib
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "assets", "MANIFEST-enemies.json")
files = json.load(open(PATH))["files"] if os.path.exists(PATH) else {}
for f in glob.glob(os.path.join(sys.argv[1], ".*.json")):
    i = json.load(open(f))
    name = os.path.basename(f)[1:-5]
    p = os.path.join(ROOT, "game", "assets", "models", i["file"])
    e = dict(id=name, kind=i["kind"], file="models/" + i["file"], generator="tools/art/enemies/build.py", creator="WHITEOUT enemy_art (procedural, no external sources)", licence="project-owned original work",
             sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), bytes=os.path.getsize(p), triangles=i["triangles"], vertices=i["vertices"], materials=i["materials"], bones=i["bones"])
    for k in ("clips", "height", "chains", "notes", "chunks", "ankle"):
        if k in i:
            e[k] = i[k]
    files[name] = e
json.dump({"version": 1, "external_sources": [], "notes": {
    "sentinel, warden": "listed in MANIFEST-characters.json; their hunting clips carry the same notes as here",
    "loop": "clips with loop=true must be set to loop by the game; GLB has no loop flag",
    "speed": "m/s the clip was made for; play at speed/speed to keep the feet planted",
    "strike": "seconds from the start at which the blow lands", "reach": "metres in front of the root the weapon's point gets at that moment",
    "moves": "[from, to]: the game carries the root between these seconds, the clip itself stays in place",
    "travel": "[metres, from, to]: sideways way of the root, eased as u*u*(3-2u); feet are planted for exactly this way",
    "chains": "loose cloth for spring bones, root to tip, named <chain>_1..n; clips give them only slow motion unless a clip is about the cloth",
    "chunks": "separate child meshes, each with its origin at its own centre; the node's translation puts it where it was in the body, model facing +Z",
    "colour": "COLOR_0 is linear, alpha = 1 - emission; Godot Compatibility needs linear-to-sRGB in the shader"}, "files": files}, open(PATH, "w"), indent=1, sort_keys=True)
print("manifest: %d files, %.2f MB" % (len(files), sum(e["bytes"] for e in files.values()) / 1e6))
