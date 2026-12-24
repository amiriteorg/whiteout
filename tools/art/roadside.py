"""Things modelled in world space and merged so they cost one draw call each region.
wayside.glb: every rock, fence, lantern, crate, barrel, woodpile, banner and the scarf branch, with their colliders. fringe.glb: the trees beyond the 200 m bound."""
import json
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import botany as BO
import placement as PL
from kit import COLLIDERS, KIT
from wo import palette as P, wide, world as W
from wo.glb import Glb
from wo.gltf_read import load_tris
from wo.mesh import Mesh, add_box_colliders, add_hulls, convex, ring, rot

GEN = "tools/art/roadside.py"


def ground_of(terrain_path, wide_path=None):
    v, f = load_tris(terrain_path, "Terrain")
    if wide_path:
        v2, f2 = load_tris(wide_path, "Wide")
        v, f = np.concatenate([v, v2]), np.concatenate([np.asarray(f), np.asarray(f2) + len(v)])
    t = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(q) for q in f])

    def at(x, z):
        h = t.ray_cast(Vector((x, 400, z)), Vector((0, -1, 0)))
        y = h[0].y if h[0] is not None else float(wide.height(x, z))
        return max(y, 0.0) if W.lake_sd(x, z) < 6 else y
    return at


class Baked:
    """One model baked once (its own shading and occlusion), then stamped many times."""
    def __init__(self, fn):
        m, bk = fn()
        self.p, self.n, self.c, self.t, _ = m.bake(**bk)

    def at(self, x, y, z, yaw, s):
        R = rot("y", math.degrees(yaw))
        return self.p @ R.T * s + [x, y, z], self.n @ R.T, self.c, self.t


def join(parts):
    o, P_, N, C, T = 0, [], [], [], []
    for p, n, c, t in parts:
        P_.append(p), N.append(n), C.append(c), T.append(np.asarray(t) + o)
        o += len(p)
    return np.concatenate(P_), np.concatenate(N), np.concatenate(C), np.concatenate(T)


PRINTS = P.lin("#8C97CC"), P.lin("#F4EEF4")


def trails():
    """Where somebody has walked: from the refuge to the shore, through the birches, over the trestle's approach, up to the relay and to the sealed door."""
    r = lambda n, a, b: [p[:2] for p in W.route(n, 1.0)][a:b]
    yield r("refuge_lake", 1, 34), 0.0
    yield r("woods_bridge", 0, 24), .25
    yield [(-9.0, 117.7), (-6.6, 119.2), (-3.8, 122.4), (-1.6, 125.4)], .1          # from the lodge's steps to the shelter
    yield [(-8.6, 118.6), (-7.1, 119.9), (-6.3, 121.6)], 0.0                       # and over to the fire
    yield r("woods_bridge", -16, None), -.2
    yield r("arch_relay", -34, None), .2
    yield [(-103.4, -104.9), (-107.5, -107.2), (-111.8, -108.9), (-116.2, -110.5), (-117.6, -111.0)], .35


def walk(m, at, line, off):
    """Boot prints pressed into the snow: a blue sole, a heel, and the lit lip the sole pushed up. Follows the ground."""
    p = np.array(line, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    for k in range(int(d[-1] / .72)):
        s = k * .72 + .05 * math.sin(k * 1.7)
        c = np.array([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])])
        e = np.array([np.interp(s + .5, d, p[:, 0]), np.interp(s + .5, d, p[:, 1])]) - np.array([np.interp(s - .5, d, p[:, 0]), np.interp(s - .5, d, p[:, 1])])
        u = e / (np.hypot(*e) + 1e-9)
        w = np.array([-u[1], u[0]])
        c = c + w * (off + (.15 if k % 2 else -.15) + .05 * math.sin(k * 2.9)) 

        def lay(pts, col, up):
            q = [c + u * a + w * b for a, b in pts]
            i = m.add_v([(x, at(x, z) + up, z) for x, z in q])
            n = len(q)
            f = [i + j for j in range(n)]
            a, b, g = (m.v[j] for j in (f[0], f[1], f[2]))
            m.add_f(f if np.cross(b - a, g - a)[1] > 0 else f[::-1], col, 0)
        lay([(.24, -.06), (.24, .06), (.02, .085), (-.04, .05), (-.04, -.05), (.02, -.085)], PRINTS[0], .030)
        lay([(-.08, .055), (-.19, .05), (-.19, -.05), (-.08, -.055)], PRINTS[0], .030)
        lay([(.25, -.10), (.30, .02), (.25, .02), (.21, -.085)], PRINTS[1], .034)


def wayside(path, terrain_path):
    at = ground_of(terrain_path)
    kit = {k: Baked(KIT[k]) for k in PL.MERGED}
    wrap = {k: convex(kit[k].p[sorted({int(np.argmax(kit[k].p @ d)) for d in WAYS})]) for k in PL.MERGED if k.startswith("rock")}
    regions = {}
    for k in PL.MERGED:
        for x, z, yaw, s, dy in PL.scatter()[k]:
            name = min((n for n in W.PLACES if n != "lake"), key=lambda n: math.hypot(W.PLACES[n][0] - x, W.PLACES[n][1] - z))
            y = at(x, z) + dy * s
            r = regions.setdefault(name, ([], [], []))
            r[0].append(kit[k].at(x, y, z, yaw, s))
            c = COLLIDERS[k]
            sx, sy, sz = c["size"] if c["shape"] == "box" else (c["r"] * 1.8, c["h"], c["r"] * 1.8)
            R = rot("y", math.degrees(yaw))
            if k.startswith("rock"):
                r[2].append((wrap[k][0] @ R.T * s + [x, y, z], wrap[k][1]))
                continue
            r[1].append(((x, y + sy * s / 2, z), (sx * s, sy * s, sz * s), R))
            if k == "lantern":          # the lamp itself hangs at the height of a head
                r[1].append((R @ np.array([.38, 1.50, 0]) * s + [x, y, z], (.22 * s, .42 * s, .22 * s), R))
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    n = 0
    for i, (line, off) in enumerate(trails()):          # a mesh each, so that nobody pays for prints too far off to see (visibility range in the .glb.import)
        m = Mesh()
        walk(m, at, line, off)
        p, nn, c, t, _ = m.bake(ao=False)
        g.node("WaysidePrints_%d" % i, mesh=g.mesh("WaysidePrints_%d" % i, p, nn, c, t, mat))
        n += len(t)
    for name in sorted(regions):
        parts, boxes, hulls = regions[name]
        p, nn, c, t = join(parts)
        g.node("Wayside" + name.capitalize(), mesh=g.mesh("Wayside" + name.capitalize(), p, nn, c, t, mat))
        add_box_colliders(g, "Wayside" + name.capitalize() + "Box", boxes)
        add_hulls(g, "Wayside" + name.capitalize() + "Rock", hulls)
        n += len(t)
    g.save(path)
    return n


KNEE = .30
WAYS = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c], float)


# two stones side by side with a notch between them that lets a body in and not out (tests/unit/solid.gd): the lesser one stays a picture there
PINCH = [(32.0, 100.2), (112.4, -41.8), (118.8, 99.0), (126.3, 21.1)]


def stones(path, layout_path, terrain_path):
    """Nothing to see: what is solid about the boulders, outcrops, fallen logs and leaning pines that the game scatters, each stone in its own shape. The low snow heaped round
    them and the drifts and banks are one surface a region: whatever stands more than KNEE out of the ground, the rest is ground cover. Read from the finished layout, so that solid and drawn can't drift apart."""
    with open(layout_path) as fh:
        lay = json.load(fh)
    sc, at = lay["scatter"], ground_of(terrain_path)
    kept = [q[:3] for q in [*lay["spots"].values(), *lay["spawns"], *lay["enemies"], *lay["landmarks"].values(), *([x + 1.6 * math.sin(a), y, z + 1.6 * math.cos(a)] for x, y, z, a in lay["perches"])]]          # nobody starts inside a heap
    g = Glb(GEN)
    low = 0
    hulls, heaps = {}, {}
    for k in ("verge_a", "verge_b", "verge_d", "pine_a", "trunk_a", "terrain_drift", "snowbank_a", "snowbank_b"):
        m = KIT[k]()[0]
        hard = [convex(p) for p in getattr(m, "solid", [])]
        if k == "pine_a":
            hard = [convex(np.concatenate([ring(BO.PINE[i], r0, r0, 6), ring(BO.PINE[i + 1], r1, r1, 6)])) for i, r0, r1 in ((0, .40, .30), (1, .30, .25), (2, .25, .20))]
        soft = [convex(p) for p in getattr(m, "heaps", [])]
        for x, y, z, yaw, s in sc[k]["items"]:
            name = min((n for n in W.PLACES if n != "lake"), key=lambda n: math.hypot(W.PLACES[n][0] - x, W.PLACES[n][1] - z))
            R = rot("y", math.degrees(yaw))
            hulls.setdefault(name, []).extend((v @ R.T * s + [x, y, z], f) for v, f in hard)
            for v, f in soft:
                v = v @ R.T * s + [x, y, z]
                c = v.mean(0)
                r = np.hypot(*(v - c)[:, (0, 2)].T).max()
                if max(q[1] - at(q[0], q[2]) for q in v) < KNEE or any(math.hypot(q[0] - c[0], q[2] - c[2]) < r + .3 and abs(q[1] - c[1]) < 3 for q in kept):
                    low += 1
                    continue
                heaps.setdefault(name, []).append((v, f))
    for x, z in PINCH:
        near = [(np.prod(np.ptp(v, 0)), n, i) for n, l in hulls.items() for i, (v, f) in enumerate(l) if all(v[:, k].min() - .45 < c < v[:, k].max() + .45 for k, c in ((0, x), (2, z)))]
        if len(near) > 1:
            _, n, i = min(near)
            del hulls[n][i]
    for name in sorted(hulls):
        add_hulls(g, "Stones" + name.capitalize(), hulls[name])
    for name in sorted(heaps):
        m = Mesh()
        for v, fs in heaps[name]:
            q = m.add_v(v)
            for f in fs:
                if np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])[1] > 0:          # its underside lies in the ground
                    m.add_f([q + i for i in f], P.SNOW)
        p, n, _, t, _ = m.bake(ao=False)
        g.node("Heaps%s-colonly" % name.capitalize(), mesh=g.mesh("Heaps" + name.capitalize(), p, n, None, t, None))
    g.save(path)
    print("solid stones", sum(map(len, hulls.values())), "heaps", sum(map(len, heaps.values())), "left as ground cover", low)
    return 0


def fringe(path, terrain_path):
    at = ground_of(terrain_path)
    kinds = [Baked(KIT[k + "_lod"]) for k in ("spruce_a", "spruce_b", "spruce_c")]
    side = {}
    for i, (x, z, yaw, s, _) in enumerate(PL.scatter()["_fringe"]):
        if float(wide.opened(x, z)) > .02:          # these stood on the wall
            continue
        k = ("N" if z < 0 else "S") if abs(z) > abs(x) else ("W" if x < 0 else "E")
        side.setdefault(k, []).append(kinds[i * 7 % 3].at(x, at(x, z) - .1, z, yaw, s))
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    n = 0
    for k in sorted(side):
        p, nn, c, t = join(side[k])
        g.node("Fringe" + k, mesh=g.mesh("Fringe" + k, p, nn, c, t, mat))
        n += len(t)
    g.save(path)
    return n
