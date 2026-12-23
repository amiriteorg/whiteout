"""Collects the build notes of the places and relics into game/assets/MANIFEST-places.json. manifest.py <folder with notes>"""
import glob
import hashlib
import json
import os
import struct
import sys
import spec

sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
BASE = dict(creator="WHITEOUT place_art, procedural geometry written for this project", licence="Original work, owned by the project", source=None)
files = json.load(open(spec.MANIFEST))["files"] if os.path.exists(spec.MANIFEST) else {}
for f in glob.glob(os.path.join(sys.argv[1], "*.json")):
    i = json.load(open(f))
    n = i.pop("name")
    p = os.path.join(spec.MODELS, i.pop("file"))
    b = open(p, "rb").read()
    g = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
    nodes = [q["name"] for q in g["nodes"]]
    drawn = [q for q in g["nodes"] if "mesh" in q and not q["name"].endswith("-colonly")]
    lo, hi = [1e9] * 3, [-1e9] * 3

    def walk(k, t):
        q = g["nodes"][k]
        t = [a + c for a, c in zip(t, q.get("translation", (0, 0, 0)))]
        if q in drawn and "rotation" not in q:
            a = g["accessors"][g["meshes"][q["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
            for x in range(3):
                lo[x], hi[x] = min(lo[x], a["min"][x] + t[x]), max(hi[x], a["max"][x] + t[x])
        for c in q.get("children", ()):
            walk(c, t)
    for k in g["scenes"][0]["nodes"]:
        walk(k, (0, 0, 0))
    e = dict(id=n, kind="relic" if n in spec.RELICS else "tool" if n in spec.TOOLS else "far model" if n.endswith("_lod") else "place", path="game/assets/models/" + os.path.relpath(p, spec.MODELS), **BASE, sha256=sha(p), bytes=len(b),
             size=[round(b_ - a_, 3) for a_, b_ in zip(lo, hi)], low=[round(a_, 3) for a_ in lo], materials=len(g["materials"]), material_override="res://assets/materials/paint.tres",
             nodes=[x for x in nodes if x != n and not x.endswith("-colonly")], collision=n + "-colonly" in nodes, **i)
    files[n] = e
for n in spec.RELICS + spec.TOOLS:
    p = os.path.join(spec.ICONS, n + ".png")
    if os.path.exists(p):
        files["icon_" + n] = dict(id="icon_" + n, kind="icon", path=os.path.relpath(p, spec.ROOT), generator="tools/art/places/capture/icons.py", **BASE, sha256=sha(p), bytes=os.path.getsize(p))
known = set(spec.everything()) | {"icon_" + n for n in spec.RELICS + spec.TOOLS}
files = {k: v for k, v in files.items() if k in known}
with open(spec.MANIFEST, "w") as f:
    json.dump({"version": 1, "owner": "place_art", "build": "tools/art/places/build.sh", "third_party": [], "notes": {
        "axes": "metres, y up, front +Z, origin on the ground at the middle of the plan unless a file's own note says otherwise",
        "colour": "COLOR_0 is linear, alpha = 1 - emission", "collision": "child mesh named <model>-colonly; Godot turns it into a StaticBody3D on import. A moving part has its own, as its child",
        "far model": "<model>_lod: same origin, no interior, no collision", "nodes": "moving parts and named points; a part's origin is its pivot"}, "files": files}, f, indent=1, sort_keys=True)
    f.write("\n")
print("manifest: %d files, %.2f MB, %d triangles" % (len(files), sum(e["bytes"] for e in files.values()) / 1e6, sum(e.get("triangles", 0) for e in files.values())))
