"""Collects the build notes of every creature into game/assets/MANIFEST-creatures.json."""
import glob
import hashlib
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "assets", "MANIFEST-creatures.json")
files = json.load(open(PATH))["files"] if os.path.exists(PATH) else {}
for f in glob.glob(os.path.join(sys.argv[1], ".*.json")):
    i = json.load(open(f))
    name = os.path.basename(f)[1:-5]
    p = os.path.join(ROOT, "game", "assets", "models", i["file"])
    e = dict(id=name, kind=i["kind"], file="models/" + i["file"], generator="tools/art/creatures/build.py", creator="WHITEOUT creature_art (procedural, no external sources)", licence="project-owned original work",
             sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), bytes=os.path.getsize(p), triangles=i["triangles"], vertices=i["vertices"], materials=i["materials"], bones=i["bones"])
    adopted = os.path.join(HERE, "adopted", name + ".provenance.json")
    if os.path.exists(adopted):
        e["creator"] = "WHITEOUT creature_art, on a base mesh generated with Tripo Studio"
        e["licence"] = "generated for the project on the owner's Tripo Pro account; see provenance"
        e["provenance"] = os.path.relpath(adopted, ROOT)
    for k in ("clips", "speeds", "height", "ankle", "face_axis", "chains", "seat", "notes", "knee", "size"):
        if k in i:
            e[k] = i[k]
    files[name] = e
json.dump({"version": 1, "external_sources": sorted(e["provenance"] for e in files.values() if "provenance" in e), "notes": {
    "loop": "clips with loop=true must be set to loop by the game; GLB has no loop flag",
    "speeds": "m/s each clip was made for; play at speed/speeds[clip] to keep the feet planted",
    "height": "metres at the shoulder for four-legged animals, standing height otherwise, span for the manta, length for the serpent",
    "ankle": "height of the foot bones' origin above the sole in the rest pose, metres",
    "face_axis": "local axis of the head bone the face looks along; every bone's rest rotation is identity, so +Z is the model's front",
    "chains": "loose parts for spring bones, root to tip; clips give them only slow, small motion",
    "seat": "rest position of the bone `seat`: put the rider's hips bone there, facing +Z",
    "colour": "COLOR_0 is linear, alpha = 1 - emission; Godot Compatibility needs linear-to-sRGB in the shader"}, "files": files}, open(PATH, "w"), indent=1, sort_keys=True)
print("manifest: %d files, %.1f MB" % (len(files), sum(e["bytes"] for e in files.values()) / 1e6))
