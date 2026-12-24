"""Writes game/assets/MANIFEST.json for every file this pipeline owns. Standard library only."""
import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
A = os.path.join(ROOT, "game", "assets")
STRUCT = ["lodge", "cabin", "hamlet_house_a", "hamlet_house_b", "storage_office", "pier", "boat", "trestle", "arch", "relay_station", "relay_mast", "observatory", "sanctuary", "eyrie", "pass_gate"]
TREES = ["spruce_a", "spruce_b", "spruce_c", "birch_a", "birch_b", "birch_c", "pine_a", "trunk_a", "sapling_a"]
PLANTS = ["rushes_a", "heather_a", "branch_a", "moss_a", "reeds_a", "willow_a"]      # the _lod of these is a hint of a few triangles
VERGES = ["verge_a", "verge_b", "terrain_drift", "verge_d"]          # the still lifes along the paths
NEAR = ["spruce_a_near", "spruce_b_near", "spruce_c_near", "pine_a_near"]          # the same trees for whoever stands beside one (close_trees.gd)
KIT = TREES + [t + "_lod" for t in TREES + PLANTS] + PLANTS + ["rock_a", "rock_b", "rock_c", "snowbank_a", "snowbank_b", "shrub_a", "berry_a", "grass_tuft", "fence", "rail_fence", "crate",
                                            "barrel", "woodpile", "lantern", "banner", "scarf_branch"] + NEAR + VERGES + [v + "_lod" for v in VERGES]
ANCIENT = ["bloom", "shard", "seal_door", "perch"]          # put down by the game or by the layout, one at a time
EFFIGIES = ["effigy_a", "effigy_b"]          # straw and old coats; the game puts them down and turns them
RUINS = ["sanctuary", "eyrie"]
PROPS = ["journal", "ledger", "radio", "tape", "satchel", "map_note", "crystal_prism"]
BOTANY = [k for k in KIT if k.split("_")[0] in ("spruce", "pine", "trunk", "sapling", "rushes", "heather", "branch", "moss", "reeds", "willow", "shrub", "berry", "grass")]
WORLD = {"terrain": "terrain.py", "ice": "terrain.py", "wide": "wide_land.py", "ice_wide": "wide_land.py", "outer": "outer.py", "backdrop": "backdrop.py", "wayside": "roadside.py", "stones": "roadside.py", "cliffs": "cliffs.py", "crags": "cliffs.py", "fringe": "roadside.py", **{k: "far_places.py" for k in ("far_fall", "wreck", "steeple", "bones", "giants", "old_tree")}, "glacier_front": "glacier_front.py", "falls": "falls.py", "ice_arch": "falls.py", "viaduct": "viaduct.py", "floes": "floes.py", "shore": "shore.py", "tent": "camp.py", "firepit": "camp.py"}
MATS = ["painterly.gdshader", "foliage.gdshader", "ice.gdshader", "backdrop.gdshader", "sky.gdshader", "figure.gdshader", "paint.tres", "far.tres", "snow_terrain.tres", "character.tres", "spruce.tres", "birch.tres", "grass.tres",
        "ice.tres", "backdrop.tres", "winter_environment.tres", "winter_light.tscn"]
LAYOUT = "game/public_content/world_metadata/valley_layout.json"


def material_for(n):
    if n in ("terrain", "wide", "outer"):
        return "snow_terrain"
    if n in ("ice", "backdrop"):
        return n
    if n == "ice_wide":
        return "ice"
    if n.startswith("spruce"):
        return "spruce"
    if n.startswith("birch"):
        return "birch"
    return "grass" if n in ("grass_tuft", "shrub_a", "berry_a") else "paint"


def gltf(path):
    d = open(path, "rb").read()
    return json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])


def drawn(g):
    """Mesh nodes that are rendered, i.e. not -colonly / -convcolonly."""
    return [n for n in g["nodes"] if "mesh" in n and not n["name"].endswith(("-colonly", "-convcolonly"))]


def triangles(g):
    return sum(g["accessors"][p["indices"]]["count"] // 3 for n in drawn(g) for p in g["meshes"][n["mesh"]]["primitives"])


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    base = {"creator": "WHITEOUT world_art, procedural geometry written for this project", "licence": "Original work, owned by the project", "source": None}
    files = []
    for n in list(WORLD) + STRUCT + KIT + PROPS + ANCIENT + EFFIGIES:
        p = os.path.join(A, "models", n + ".glb")
        g = gltf(p)
        gen = WORLD.get(n) or ("effigy.py" if n in EFFIGIES else "ancient.py" if n in RUINS else "structures.py" if n in STRUCT else "ancient.py" if n in ANCIENT else "conifers.py" if n in NEAR else "botany.py" if n in BOTANY else "verge.py" if n.startswith("terrain_drift") or n.startswith("verge") else "kit.py")
        files.append({"id": n, "path": "game/assets/models/%s.glb" % n, "generator": "tools/art/" + gen, **base, "sha256": sha(p), "bytes": os.path.getsize(p),
                      "triangles": triangles(g), "materials": len({pr.get("material") for q in drawn(g) for pr in g["meshes"][q["mesh"]]["primitives"]}),
                      "material_override": "res://assets/materials/%s.tres" % material_for(n)})
    for m in MATS:
        p = os.path.join(A, "materials", m)
        files.append({"id": m.replace(".", "_"), "path": "game/assets/materials/" + m, "generator": "tools/art/materials.py", **base, "sha256": sha(p), "bytes": os.path.getsize(p)})
    p = os.path.join(ROOT, LAYOUT)
    files.append({"id": "valley_layout", "path": LAYOUT, "generator": "tools/art/layout.py", **base, "sha256": sha(p), "bytes": os.path.getsize(p)})
    t = open(os.path.join(A, "materials", "winter_light.tscn")).read() + open(os.path.join(A, "materials", "winter_environment.tres")).read()
    pick = lambda k: re.search(r"^%s = (.*)$" % k, t, re.M).group(1)
    src = open(os.path.join(HERE, "wo", "light.py")).read()
    s = re.search(r"to_sun = (vec3\(.*?\));", open(os.path.join(A, "materials", "sky.gdshader")).read()).group(1)
    light = {"to_sun": s, **{k: pick(k) for k in ("light_color", "light_energy", "ambient_light_color", "ambient_light_energy", "fog_light_color", "fog_density",
                                                  "fog_depth_begin", "fog_depth_end", "fog_depth_curve", "tonemap_mode")}}
    out = {"version": 1, "owner": "world_art", "build": "tools/art/build.sh", "third_party": [], "lighting": light, "files": files}
    with open(os.path.join(A, "MANIFEST.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("manifest: %d files, %d drawn triangles in models" % (len(files), sum(f.get("triangles", 0) for f in files)))


if __name__ == "__main__":
    main()
