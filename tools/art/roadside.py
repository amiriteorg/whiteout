"""Things modelled in world space and merged so they cost one draw call each region.
wayside.glb: every rock, fence, lantern, crate, barrel, woodpile, banner and the scarf branch, with their colliders. lone.glb: trees that stand alone. fringe.glb: the trees beyond the 200 m bound."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import placement as PL
from kit import COLLIDERS, KIT
from wo import palette as P, world as W
from wo.glb import Glb
from wo.gltf_read import load_tris
from wo.mesh import Mesh, add_box_colliders, rot

GEN = "tools/art/roadside.py"


def ground_of(terrain_path):
    v, f = load_tris(terrain_path, "Terrain")
    t = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(q) for q in f])

    def at(x, z):
        h = t.ray_cast(Vector((x, 400, z)), Vector((0, -1, 0)))
        y = h[0].y if h[0] is not None else float(W.height(x, z))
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
    yield r("woods_bridge", -16, None), -.2
    yield r("arch_relay", -34, None), .2
    yield [(-103.4, -104.9), (-107.5, -107.2), (-111.8, -108.9), (-116.2, -110.5), (-117.6, -111.0)], .35


def prints(at):
    """Boot prints pressed into the snow: a blue sole, a heel, and the lit lip the sole pushed up. Follows the ground."""
    m = Mesh()
    for line, off in trails():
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
    return m


def wayside(path, terrain_path):
    at = ground_of(terrain_path)
    kit = {k: Baked(KIT[k]) for k in PL.MERGED}
    regions = {}
    for k in PL.MERGED:
        for x, z, yaw, s, dy in PL.scatter()[k]:
            name = min((n for n in W.PLACES if n != "lake"), key=lambda n: math.hypot(W.PLACES[n][0] - x, W.PLACES[n][1] - z))
            y = at(x, z) + dy * s
            r = regions.setdefault(name, ([], []))
            r[0].append(kit[k].at(x, y, z, yaw, s))
            c = COLLIDERS[k]
            sx, sy, sz = c["size"] if c["shape"] == "box" else (c["r"] * 1.8, c["h"], c["r"] * 1.8)
            r[1].append(((x, y + sy * s / 2, z), (sx * s, sy * s, sz * s), rot("y", math.degrees(yaw))))
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    p, nn, c, t, _ = prints(at).bake(ao=False)
    g.node("WaysidePrints", mesh=g.mesh("WaysidePrints", p, nn, c, t, mat))
    n = len(t)
    for name in sorted(regions):
        parts, boxes = regions[name]
        p, nn, c, t = join(parts)
        g.node("Wayside" + name.capitalize(), mesh=g.mesh("Wayside" + name.capitalize(), p, nn, c, t, mat))
        add_box_colliders(g, "Wayside" + name.capitalize() + "Box", boxes)
        n += len(t)
    g.save(path)
    return n


def lone(path, terrain_path):
    """The trees that stand by themselves, four regions, trunks solid."""
    at = ground_of(terrain_path)
    kinds, regions = {}, {}
    for k, x, z, yaw, s in PL.scatter()["_lone"]:
        kinds.setdefault(k, Baked(KIT[k]))
        r = regions.setdefault(("N" if z < 0 else "S") + ("W" if x < 15 else "E"), ([], []))
        y = min([at(x, z)] + [at(x + .5 * s * a, z + .5 * s * b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]) - .05
        r[0].append(kinds[k].at(x, y, z, yaw, s))
        c = COLLIDERS.get(k)
        if c:
            r[1].append(((x, y + c["h"] * s / 2, z), (c["r"] * 1.8 * s, c["h"] * s, c["r"] * 1.8 * s), rot("y", math.degrees(yaw))))
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    n = 0
    for k in sorted(regions):
        p, nn, c, t = join(regions[k][0])
        g.node("Lone" + k, mesh=g.mesh("Lone" + k, p, nn, c, t, mat))
        add_box_colliders(g, "Lone" + k + "Box", regions[k][1])
        n += len(t)
    g.save(path)
    return n


def fringe(path, terrain_path):
    at = ground_of(terrain_path)
    kinds = [Baked(KIT[k + "_lod"]) for k in ("spruce_a", "spruce_b", "spruce_c")]
    side = {}
    for i, (x, z, yaw, s, _) in enumerate(PL.scatter()["_fringe"]):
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
