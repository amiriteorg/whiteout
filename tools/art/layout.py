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
import wide_place
import wilds
from wo import wide, world as W
from wo.gltf_read import load_tris
from kit import COLLIDERS, KIT

FOOT = {"grass_tuft": .12, "shrub_a": .30, "berry_a": .28, "willow_a": .32, "heather_a": .30, "rushes_a": .18, "reeds_a": .20, "moss_a": .40, "branch_a": .9, "sapling_a": .3,
        "spruce_a": .35, "spruce_b": .35, "spruce_c": .25, "birch_a": .2, "birch_b": .2, "birch_c": .2, "pine_a": .5, "trunk_a": .5, "verge_a": 1.5, "verge_b": 1.4, "terrain_drift": 1.8, "verge_d": 1.6, "rock_a": .9, "rock_b": .6, "rock_c": .4}
R3 = lambda v: round(float(v), 3)


# Trees that stand so close to rock or to another tree that whoever gets in between finds half of all directions shut: left out.
SNAGS = [(-166.82, -63.295), (-158.259, -69.489), (-158.072, -68.463), (-152.792, 108.223), (-151.575, 108.243), (-144.584, -99.27), (-119.06, 194.94), (-87.638, -15.319),
         (-84.848, -16.355), (-84.682, 107.168), (-80.167, 45.035), (-76.905, -112.306), (-71.055, 84.845), (-54.105, -29.958), (-40.392, 172.572),
         (-39.337, 172.536), (-10.652, 178.018), (-7.272, 148.709), (93.443, -175.087), (114.228, -159.081), (150.0, 60.0),
         (180.568, 58.789), (199.782, -73.641), (233.9, -209.607), (242.88, -278.729), (345.666, -31.926)]


SHOWS, BURIED = .12, -.03          # a mound stands at least this far out of the snow, or stays this far under it


def without_snags(*groups):
    """Takes the SNAGS out of the finished lists. One that isn't there any more is an error: the wood has moved, so look for new ones."""
    for x, z in SNAGS:
        found = [(e["items"], i) for g in groups for k, e in g.items() if k[:6] in ("spruce", "birch_") for i in e["items"] if math.hypot(i[0] - x, i[2] - z) < .01]
        assert len(found) == 1, "no single tree at %s, %s" % (x, z)
        found[0][0].remove(found[0][1])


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
    v2, f2 = load_tris(os.path.join(models, "wide.glb"), "Wide")
    f = np.concatenate([np.asarray(f), np.asarray(f2) + len(v)])
    v = np.concatenate([v, v2])
    tree = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(t) for t in f])

    def ground(x, z):
        h = tree.ray_cast(Vector((x, 400, z)), Vector((0, -1, 0)))
        y = h[0].y if h[0] is not None else float(wide.height(x, z))
        if W.edge(x, z) > 0:
            sd, level = wide.lakes(x, z)
            return max(y, float(level)) if sd < 4 else y
        return max(y, 0.0) if W.lake_sd(x, z) < 6 else y

    def low(x, z, rad):
        """Lowest ground under a plant's footprint, so nothing floats on a slope."""
        y = ground(x, z)
        return max(y - .30, min([y] + [ground(x + rad * math.cos(a), z + rad * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)])) if rad else y
    static = [{"model": m, "pos": [0, 0, 0], "yaw": 0, "scale": 1.0} for m in PL.WORLD_SPACE]
    for m, (x, z, yaw, y, *_) in PL.STATIC.items():
        static.append({"model": m, "pos": [R3(x), R3(ground(x, z) if y is None else y), R3(z)], "yaw": R3(yaw), "scale": 1.0})
    static += [{"model": "perch", "pos": [R3(x), R3(ground(x, z)), R3(z)], "yaw": R3(yaw), "scale": 1.0} for x, z, yaw in PL.PERCHES]
    for m, x, z, yaw, y, s in wide_place.statics():
        static.append({"model": m, "pos": [0, 0, 0] if x is None else [R3(x), R3(ground(x, z) if y is None else y), R3(z)], "yaw": R3(yaw), "scale": s})
    base = {s["model"]: s["pos"][1] for s in static}
    lm = {}
    for k, (x, z, y) in W.PLACES.items():
        lm[k] = [R3(x), R3(y if k in ("bridge", "lake") else ground(x, z)), R3(z)]
    for k, (x, z, _) in wide.PLACES.items():
        lm[k] = [R3(x), R3(ground(x, z)), R3(z)]
    starts = [[R3(x), R3(ground(x, z)), R3(z), R3(math.atan2(x - lm[to][0], z - lm[to][2]))] for x, z, _, to in wide.STARTS]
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
    for x, z in wide_place.GUARDS:          # they look the way somebody would come: down the nearest way out
        r = min((wide.route(n) for n in wide.ROUTES), key=lambda q: np.min(np.hypot(q[:, 0] - x, q[:, 1] - z)))
        q = r[max(0, int(np.argmin(np.hypot(r[:, 0] - x, r[:, 1] - z))) - 14)]
        en.append([R3(x), R3(ground(x, z)), R3(z), R3(math.atan2(q[0] - x, q[1] - z))])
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
    out_there = {k: {"collider": wide_place.SOLID.get(k), "items": [[R3(x), R3(max(low(x, z, FOOT.get(k, .3) * s), ground(x, z) - .3)), R3(z), R3(yaw % (2 * math.pi)), R3(s)] for x, z, yaw, s in [*wide_place.scatter().get(k, []), *wide_place.props().get(k, [])]]}
                 for k in [*wide_place.scatter(), *wide_place.props()]}
    without_snags(sc, out_there)
    wild = wilds.build(ground)
    wild["far_secrets"] = [far_page(ground, *q) for q in wide_place.PAGES]
    wild["manta_far_path"] = [[R3(v) for v in p] for p in FAR_RING]
    out = {"version": 2, "bounds": wide.BOUND, "core": W.BOUND, "spawns": [[R3(x), R3(ground(x, z)), R3(z), R3(math.pi)] for x, z in PL.SPAWNS],
           "starts": starts, "landmarks": lm, "spots": sp, "enemies": en,
           "updrafts": [[R3(x), R3(ground(x, z)), R3(z), r, h] for x, z, r, h in PL.UPDRAFTS + wide_place.LIFTS],
           "wildlife": {k: [[R3(x), R3(ground(x, z)), R3(z), r] for x, z, r in v] for k, v in PL.WILDLIFE.items()},
           "far_wildlife": {k: [[R3(x), R3(ground(x, z)), R3(z), r] for x, z, r in v] for k, v in wide_place.HOMES.items()},
           "chests": [[R3(x), R3(z)] for x, z in wide_place.CHESTS],
           "routes": {n: [[R3(p[0]), R3(ground(p[0], p[1])), R3(p[1])] for p in W.route(n, 4.0)] for n in W.ROUTES},
           "far_routes": {n: [[R3(p[0]), R3(ground(p[0], p[1])), R3(p[1])] for p in wide.route(n, 4.0)] for n in wide.ROUTES},
           **wild, "static": static, "lamps": {"lantern": props["lantern"]}, "lead": {"y": floes.LEAD_Y, "outline": floes.LEAD}, "props": props, "effigies": effigy.stand(low), "scatter": sc, "wide": out_there}
    with open(path, "w") as fh:
        fh.write(dump(out))
    n = {k: len(s["items"]) for k, s in sc.items()}
    print("scatter", n, "trees", sum(c for k, c in n.items() if k[:6] in ("spruce", "birch_", "pine_a", "trunk_", "saplin")), "tufts+shrubs", sum(n.get(k, 0) for k in ("grass_tuft", "shrub_a", "berry_a")))
    return sum(n.values())


# two mantas more fly the long way round, over the mountains' foot
FAR_RING = [(8 + 292 * math.cos(t), 96 + 8 * math.sin(3 * t + 1.1), -4 + 276 * math.sin(t)) for t in np.arange(36) * 2 * math.pi / 36]


def far_page(ground, x, z, y):
    if y == "belfry":
        px, pz, yaw, base = wide_place.FP.WHERE["steeple"]
        q = wide_place.FP.rot("y", math.degrees(yaw)) @ wide_place.FP.rot("z", -6) @ wide_place.FP.rot("x", 3) @ np.array([-.7, 7.16, -.6])
        return [R3(px + q[0]), R3(base + q[1]), R3(pz + q[2])]
    return [R3(x), R3(ground(x, z)), R3(z)]


def dump(o):
    """Compact JSON with one placement per line-group, stable for diffs."""
    s = json.dumps(o, separators=(",", ":"))
    for k in ("starts", "landmarks", "spots", "enemies", "updrafts", "wildlife", "far_wildlife", "chests", "routes", "far_routes", "revision", "seals", "guardian", "nest", "perches", "memories", "secrets", "far_secrets", "manta_path", "manta_far_path", "walker_path", "serpent_path", "moth_trails", "wildlife_new", "static", "lamps", "lead", "props", "scatter", "wide"):
        s = s.replace('"%s":' % k, '\n"%s":' % k, 1)
    for k in o["scatter"]:
        s = s.replace('"%s":{"collider"' % k, '\n"%s":{"collider"' % k, 1)
    a, b = s.split('\n"wide":')
    for k in o["wide"]:
        b = b.replace('"%s":{"collider"' % k, '\n"%s":{"collider"' % k, 1)
    s = a + '\n"wide":' + b
    return s + "\n"
