"""valley_layout.json: everything placed on the real terrain mesh."""
import json
import math
import os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import effigy
import floes
import placement as PL
import verge as VG
import wilds
from wo import world as W
from wo.gltf_read import load_tris
from kit import COLLIDERS, KIT

FOOT = {"grass_tuft": .12, "shrub_a": .30, "berry_a": .28, "willow_a": .32, "heather_a": .30, "rushes_a": .18, "reeds_a": .20, "moss_a": .40, "branch_a": .9, "sapling_a": .3,
        "spruce_a": .35, "spruce_b": .35, "spruce_c": .25, "birch_a": .2, "birch_b": .2, "birch_c": .2, "pine_a": .5, "trunk_a": .5, "verge_a": 1.5, "verge_b": 1.4, "terrain_drift": 1.8, "verge_d": 1.6, "rock_a": .9, "rock_b": .6, "rock_c": .4}
R3 = lambda v: round(float(v), 3)


SHOWS, BURIED = .12, -.03          # a mound stands at least this far out of the snow, or stays this far under it


def mounds(name):
    """The separate heaps of a snow model, each as its own points."""
    m, _ = VG.MODELS[name]()
    boss = list(range(len(m.v)))

    def top(i):
        while boss[i] != i:
            i = boss[i]
        return i
    for q in m.f:
        f = [int(i) for i in q[0]]
        for i in f[1:]:
            boss[top(i)] = top(f[0])
    out = {}
    for i, p in enumerate(m.v):
        out.setdefault(top(i), []).append(p)
    return [np.array(p) for p in out.values()]


def settle(items, ground, parts):
    """Turns or lifts each drift until none of its heaps only just breaks the surface: that would lie on the snow as a flat blue scrap. And none
    may stand over an edge with its hem in the air. What can't be helped is left out."""
    out, moved = [], 0
    for x, y, z, yaw, s in items:
        for turn, up in ((t, u) for u in (0, .07, .14, -.10, -.18) for t in (0, .35, -.35, .7, -.7, 1.1, -1.1)):
            a = yaw + turn
            if turn and math.hypot(*(np.array(PL.off_path(x, z, a, s)) - (x, z))) > .02:
                continue
            c, n = math.cos(a) * s, math.sin(a) * s
            show = [max(y + up + p[1] * s - ground(x + c * p[0] + n * p[2], z - n * p[0] + c * p[2]) for p in part) for part in parts]
            foot = max(y + up + p[1] * s - ground(x + c * p[0] + n * p[2], z - n * p[0] + c * p[2]) for part in parts for p in part if p[1] < min(q[1] for q in part) + .16)
            if foot < .06 and y + up > ground(x, z) - .34 and all(q >= SHOWS or q <= BURIED for q in show) and max(show) >= SHOWS:
                out.append([x, R3(y + up), z, R3(a % (2 * math.pi)), s])
                moved += bool(turn or up)
                break
    print("drifts", len(items), "turned or lifted", moved, "left out", len(items) - len(out))
    return out


def build(models, path):
    v, f = load_tris(os.path.join(models, "terrain.glb"), "Terrain")
    tree = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(t) for t in f])

    def ground(x, z):
        h = tree.ray_cast(Vector((x, 400, z)), Vector((0, -1, 0)))
        y = h[0].y if h[0] is not None else float(W.height(x, z))
        return max(y, 0.0) if W.lake_sd(x, z) < 6 else y

    def low(x, z, rad):
        """Lowest ground under a plant's footprint, so nothing floats on a slope."""
        y = ground(x, z)
        return max(y - .30, min([y] + [ground(x + rad * math.cos(a), z + rad * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)])) if rad else y
    static = [{"model": m, "pos": [0, 0, 0], "yaw": 0, "scale": 1.0} for m in PL.WORLD_SPACE]
    for m, (x, z, yaw, y, *_) in PL.STATIC.items():
        static.append({"model": m, "pos": [R3(x), R3(ground(x, z) if y is None else y), R3(z)], "yaw": R3(yaw), "scale": 1.0})
    static += [{"model": "perch", "pos": [R3(x), R3(ground(x, z)), R3(z)], "yaw": R3(yaw), "scale": 1.0} for x, z, yaw in PL.PERCHES]
    base = {s["model"]: s["pos"][1] for s in static}
    lm = {}
    for k, (x, z, y) in W.PLACES.items():
        lm[k] = [R3(x), R3(y if k in ("bridge", "lake") else ground(x, z)), R3(z)]
    sp = {k: [R3(x), R3(ground(x, z) if y is None else y), R3(z), R3((yaw + math.pi) % (2 * math.pi) - math.pi)] for k, (x, z, yaw, y) in PL.spots().items()}
    en = []
    for x, z, b in PL.ENEMIES:
        # face the nearest route approach: look toward the refuge side of the loop
        d = [W.dist_poly(np.array(x), np.array(z), W.route(n))[0] for n in W.ROUTES]
        r = W.route(list(W.ROUTES)[int(np.argmin(d))])
        i = int(np.argmin(np.hypot(r[:, 0] - x, r[:, 1] - z)))
        q = r[max(0, i - 12)]
        yaw = math.atan2(q[0] - x, q[1] - z) if not b else PL.BRIDGE_YAW + math.pi
        en.append([R3(x), R3(W.BRIDGE_Y if b else ground(x, z)), R3(z), R3(yaw)])
    sc, props = {}, {}
    for k in list(KIT):
        if k.endswith("_lod") or k not in PL.scatter():
            continue
        if k in PL.MERGED:        # drawn and solid through wayside.glb; the key stays so older readers find nothing rather than fail
            props[k] = [[R3(x), R3(ground(x, z)), R3(z), R3(yaw % (2 * math.pi)), R3(s)] for x, z, yaw, s, _ in PL.scatter()[k]]
            sc[k] = {"collider": None, "items": []}
            continue
        sc[k] = {"collider": COLLIDERS.get(k), "items": [[R3(x), R3(max(low(x, z, FOOT.get(k, 0) * s) + dy * s, ground(x, z) - .33)), R3(z), R3(yaw % (2 * math.pi)), R3(s)] for x, z, yaw, s, dy in PL.scatter()[k]]}
        if k == "terrain_drift":
            sc[k]["items"] = settle(sc[k]["items"], ground, mounds(k))
        if k + "_lod" in KIT:
            sc[k]["lod"] = k + "_lod"
    out = {"version": 2, "bounds": W.BOUND, "spawns": [[R3(x), R3(ground(x, z)), R3(z), R3(math.pi)] for x, z in PL.SPAWNS],
           "landmarks": lm, "spots": sp, "enemies": en,
           "updrafts": [[R3(x), R3(ground(x, z)), R3(z), r, h] for x, z, r, h in PL.UPDRAFTS],
           "wildlife": {k: [[R3(x), R3(ground(x, z)), R3(z), r] for x, z, r in v_] for k, v_ in PL.WILDLIFE.items()},
           "routes": {n: [[R3(p[0]), R3(ground(p[0], p[1])), R3(p[1])] for p in W.route(n, 4.0)] for n in W.ROUTES},
           **wilds.build(ground), "static": static, "lamps": {"lantern": props["lantern"]}, "lead": {"y": floes.LEAD_Y, "outline": floes.LEAD}, "props": props, "effigies": effigy.stand(low), "scatter": sc}
    with open(path, "w") as fh:
        fh.write(dump(out))
    n = {k: len(s["items"]) for k, s in sc.items()}
    print("scatter", n, "trees", sum(c for k, c in n.items() if k[:6] in ("spruce", "birch_", "pine_a", "trunk_", "saplin")), "tufts+shrubs", sum(n.get(k, 0) for k in ("grass_tuft", "shrub_a", "berry_a")))
    return sum(n.values())


def dump(o):
    """Compact JSON with one placement per line-group, stable for diffs."""
    s = json.dumps(o, separators=(",", ":"))
    for k in ("landmarks", "spots", "enemies", "updrafts", "wildlife", "routes", "revision", "seals", "guardian", "nest", "perches", "memories", "secrets", "manta_path", "walker_path", "serpent_path", "moth_trails", "wildlife_new", "static", "lamps", "lead", "props", "scatter"):
        s = s.replace('"%s":' % k, '\n"%s":' % k, 1)
    for k in o["scatter"]:
        s = s.replace('"%s":{"collider"' % k, '\n"%s":{"collider"' % k, 1)
    return s + "\n"
