"""terrain.glb: the walkable valley in 4 x 4 tiles (Terrain_rc-col). ice.glb: lake plates (IceLake-col) and the tracks that stop."""
import heapq
import math
import random
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import placement as PL
from wo import palette as P, world as W, wide, light
from wo.glb import Glb
from wo.mesh import Mesh
from wo.noise import fbm, value, sstep

TARGET = 24500
STEP = 1.2
TILES = 4


def decimate(verts, faces, target, kept=None):
    """kept: [(vertices, how firmly they stay)]; without it, what the old valley needs."""
    me = bpy.data.meshes.new("t")
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    ob = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = min(1.0, target / sum(len(f) - 2 for f in faces))
    md.use_collapse_triangulate = True
    # building ground keeps its shape: a corner lost there tilts a floor
    v = np.asarray(verts)
    keep = ob.vertex_groups.new(name="keep")
    if kept is None:
        keep.add([int(i) for i in np.where(W.level(v[:, 0], v[:, 2], 1.6))[0]], 1.0, "REPLACE")
    for i, w in kept or ():
        keep.add([int(k) for k in i], w, "ADD")
    # so does the shore, where a lost corner would show as a notch in the line between snow and ice
    if kept is None and len(v) > 60000:
        lk = W.lake_sd(v[:, 0], v[:, 2])
        keep.add([int(i) for i in np.where((lk > -1.6) & (lk < 1.8))[0]], .8, "ADD")
        # and the steep stretches of the paths, where a lost corner makes a step
        x, z = v[:, 0], v[:, 2]
        near = np.where(W.route_field(x, z)[0] < 2.6)[0]
        x, z = x[near], z[near]
        steep = np.hypot(W.height(x + .8, z) - W.height(x - .8, z), W.height(x, z + .8) - W.height(x, z - .8)) / 1.6 > .44
        keep.add([int(i) for i in near[steep]], 1.0, "ADD")
        print("path vertices kept", int(steep.sum()), "of", len(near))
    md.vertex_group, md.invert_vertex_group, md.vertex_group_factor = "keep", True, 1.0
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    v = np.empty(len(m2.vertices) * 3)
    m2.vertices.foreach_get("co", v)
    f = np.array([tuple(p.vertices) for p in m2.polygons])
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return v.reshape(-1, 3), f


def grid(ax, az, hf, jitter=.30, drop=None, snap=None):
    n, k = len(az), len(ax)
    X, Z = np.meshgrid(ax, az)
    s = ax[1] - ax[0]
    m = np.zeros(X.shape)
    m[1:-1, 1:-1] = 1
    X = X + jitter * s * value(X * 7.1 + 3, Z * 7.3, 1.0, 71) * m
    Z = Z + jitter * s * value(X * 6.7, Z * 7.9 + 5, 1.0, 72) * m
    if snap is not None:
        X1, Z1 = snap(X, Z)
        X, Z = np.where(m > 0, X1, X), np.where(m > 0, Z1, Z)
    Y = hf(X, Z)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij")
    a = (i * k + j).ravel()
    b, c, d = a + 1, a + k + 1, a + k
    odd = ((i + j) % 2).ravel().astype(bool)
    t1 = np.where(odd[:, None], np.stack([a, d, c], 1), np.stack([a, d, b], 1))
    t2 = np.where(odd[:, None], np.stack([a, c, b], 1), np.stack([b, d, c], 1))
    F = np.concatenate([t1, t2])
    if drop is not None:
        dm = drop(X, Z).ravel()
        F = F[~(dm[F].all(1))]
        used = np.unique(F)
        re = np.full(len(V), -1)
        re[used] = np.arange(len(used))
        V, F = V[used], re[F]
    return V, F


def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n


# where people set out for: the case is played on foot between these, and nobody follows the path to the letter
GOALS = [(-10, 120), (-104, 67), (-116, 51), (90, -14), (132, 86), (-54, -136), (72, -139), (92, -139), (164, -160), (14, -108), (-100, -84), (-109, -106), (58, -159)]


def raster(V, F, n):
    """Height and slope (as a tangent) of the topmost facet over each whole metre of [-n, n]; bare ice where there is no ground."""
    H, G = np.zeros((2 * n + 1, 2 * n + 1)), np.zeros((2 * n + 1, 2 * n + 1))
    nn = face_normals(V, F)
    g = np.hypot(nn[:, 0], nn[:, 2]) / np.maximum(np.abs(nn[:, 1]), 1e-9)
    for (a, b, c), t in zip(V[F], g):
        x0, x1 = max(-n, math.ceil(min(a[0], b[0], c[0]))), min(n, math.floor(max(a[0], b[0], c[0])))
        z0, z1 = max(-n, math.ceil(min(a[2], b[2], c[2]))), min(n, math.floor(max(a[2], b[2], c[2])))
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if x1 < x0 or z1 < z0 or abs(d) < 1e-12:
            continue
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
                w = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
                if min(u, w, 1 - u - w) > -1e-6:
                    y = u * a[1] + w * b[1] + (1 - u - w) * c[1]
                    if y >= H[x + n, z + n]:
                        H[x + n, z + n], G[x + n, z + n] = y, t
    for t in np.linspace(0, 1, 160):   # the trestle's deck
        x, z = np.round(W.BRIDGE_S + (W.BRIDGE_N - W.BRIDGE_S) * t).astype(int) + n
        H[x, z], G[x, z] = W.BRIDGE_Y, 0
    return H, G


def desire_lines(V, F, n=198):
    """Cells on the shortest walkable way between every two goals."""
    H, G = raster(V, F, n)
    w = 2 * n + 1
    ok, y = (G < math.tan(math.radians(46))).ravel().tolist(), H.ravel().tolist()
    step = [(dx * w + dz, math.hypot(dx, dz)) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]
    goals = [(x + n) * w + z + n for x, z in GOALS]
    on = set()
    for s in goals:
        dist, came, done, heap, left = {s: 0.0}, {}, set(), [(0.0, s)], set(goals)
        while heap and left:
            d, i = heapq.heappop(heap)
            if i in done:
                continue
            done.add(i)
            left.discard(i)
            if not (w < i < w * w - w and 0 < i % w < w - 1):
                continue
            for o, run in step:
                j = i + o
                r = y[j] - y[i]
                if ok[j] and -1.2 * run < r < .95 * run and d + math.hypot(run, r) < dist.get(j, 1e9):
                    dist[j], came[j] = d + math.hypot(run, r), i
                    heapq.heappush(heap, (dist[j], j))
        for t in goals:
            while t in came:
                on.add(t)
                t = came[t]
    m = np.zeros(w * w, bool)
    m[list(on)] = True
    return m.reshape(w, w)


def spread(m, r):
    """Every cell within r cells of a set one."""
    out = m.copy()
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            if dx * dx + dz * dz <= r * r:
                out |= np.roll(np.roll(m, dx, 0), dz, 1)
    return out


def decide(V, F, lo=43.0, hi=47.0, rounds=90):
    """A player walks up to 46 degrees. Facets close to that look walkable and then hold a character fast, so none are left inside the valley:
    each is eased to just under `lo`, or pushed past `hi` when it already belongs to a cliff. Along the ways people take, nothing is a cliff:
    a splinter of rock that the shortest line clips would hold them just as fast."""
    V = V.copy()
    c = V[F].mean(1)
    inner = W.edge(c[:, 0], c[:, 2]) < -3
    dr = W.route_field(c[:, 0], c[:, 2])[0]
    path, face, steep = dr < 5, W.on_scarp(c[:, 0], c[:, 2]), np.zeros(len(F), bool)
    n = 198
    pinned = W.level(V[:, 0], V[:, 2]) | (W.route_field(V[:, 0], V[:, 2])[0] < 3.0)
    at = tuple(np.clip(np.round(c[:, k]).astype(int) + n, 0, 2 * n) for k in (0, 2))
    t = lambda a: math.tan(math.radians(a))

    def pitch():
        nn = face_normals(V, F)
        return np.hypot(nn[:, 0], nn[:, 2]) / np.maximum(np.abs(nn[:, 1]), 1e-9)
    for go in range(6):
        near = spread(desire_lines(V, F, n), 2)[at]
        climbed = near & face & (pitch() > t(30))
        steep |= climbed                                    # a way up a clean cliff is a fault in the cliff
        path = (path | (near & ~face)) & ~steep
        for k in range(rounds):
            g = pitch()
            low = (steep & (g < t(54))) | (~path & (g > t(45.8)) & (g < t(hi)) & (k < rounds // 2))
            bad = np.where(inner & (low | ((g > t(lo)) & ((g < t(hi)) | path) & ~steep)))[0]
            if not len(bad):
                break
            dy, w = np.zeros(len(V)), np.zeros(len(V))
            for f in bad:
                i = F[f]
                y = V[i, 1]
                to = t(57) if steep[f] else t(hi + .4) if low[f] else t(lo - 2) if path[f] else t(lo - .4)
                dy[i] += (y - y.mean()) * (min(to / max(g[f], .05), 1.6) - 1)
                w[i] += 1
            V[:, 1] += np.where(pinned, 0, dy / np.maximum(w, 1) * 1.1)
        g = pitch()
        print("terrain pass %d: %d facets climbed on a cliff, %d left near 46 degrees, %d too steep on a line people take" % (
            go, int(climbed.sum()), int((inner & (g > t(lo)) & (g < t(hi))).sum()), int((inner & path & (g > t(hi))).sum())))
    return V


def tree_of(*parts):
    vv, ff, o = [], [], 0
    for V, F in parts:
        vv += [Vector(p) for p in V]
        ff += [tuple(int(i) + o for i in f) for f in F]
        o += len(V)
    return BVHTree.FromPolygons(vv, ff)


def bake_vertices(V, N, tree, dist, rays, sun_dist=700.0, bias=.12, spread=2.2):
    """AO and soft baked sun visibility per vertex."""
    k = np.arange(rays) + .5
    ph = k * math.pi * (3 - math.sqrt(5))
    H = np.stack([np.sqrt(k / rays) * np.cos(ph), np.sqrt(1 - k / rays), np.sqrt(k / rays) * np.sin(ph)], 1)
    suns = [Vector(light.to_sun(light.AZIMUTH_LEFT_OF_NORTH + da, light.ELEVATION + de)) for da, de in ((0, 0), (spread, 0), (-spread, 0), (0, spread), (0, -spread))]
    ao, sv = np.ones(len(V)), np.ones(len(V))
    for i in range(len(V)):
        n = N[i]
        a = np.array([1., 0, 0]) if abs(n[0]) < .8 else np.array([0, 0, 1.])
        t = np.cross(a, n)
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        o = Vector(V[i] + n * bias)
        D = H[:, :1] * t + H[:, 1:2] * n + H[:, 2:] * b
        h = 0.0
        for d in D:
            r = tree.ray_cast(o, Vector(d), dist)
            if r[0] is not None:
                h += 1 - .7 * r[3] / dist
        ao[i] = 1 - h / rays
        o = Vector(V[i] + n * bias * 2 + np.array([0, .1, 0]))
        sv[i] = sum(tree.ray_cast(o, s, sun_dist)[0] is None for s in suns) / len(suns)
    return ao, sv


def scraps(V, F, rock, area, up, wild, least=16.0, tall=2.4, slab=60.0, lean=.55):
    """Rock too small to be a rock: a facet or two that happen to be steep, alone in the snow. They are painted as snow.
    So is a patch of up to `slab` square metres that lies back rather than stands: it looks like a lid somebody dropped on the hill.
    wild: the facets of the wide land, which are larger, and so is what counts as small there."""
    boss = {}

    def top(i):
        while boss.setdefault(i, i) != i:
            i = boss[i]
        return i
    ids = np.where(rock)[0]
    for i in ids:
        a, b, c = (int(q) for q in F[i])
        boss[top(b)] = top(a)
        boss[top(c)] = top(a)
    size, low, high, flat = {}, {}, {}, {}
    for i in ids:
        k = top(int(F[i][0]))
        y = V[F[i], 1]
        size[k] = size.get(k, 0) + area[i]
        flat[k] = flat.get(k, 0) + area[i] * up[i]
        low[k], high[k] = min(low.get(k, 1e9), y.min()), max(high.get(k, -1e9), y.max())
    out = np.zeros(len(F), bool)
    for i in ids:
        k = top(int(F[i][0]))
        m = 3.0 if wild[i] else 1.0
        out[i] = size[k] < least * m or high[k] - low[k] < tall or (size[k] < slab * m and flat[k] / size[k] > (.42 if wild[i] else lean))
    print("terrain scraps of rock painted as snow", int(out.sum()))
    return out


def paint(V, F, ao, sv, snow, rock_lim=.64, strength=.75, rock_scale=1.0, lee=None, frozen=None, wild=None):
    """frozen: faces whose steep parts are glacier ice rather than stone. Expand to corners: smooth snow, flat rock planes. Returns per-corner pos, nrm, rgba."""
    fn = face_normals(V, F)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fu = fn / (ln + 1e-12)
    c = V[F].mean(1)
    lim = rock_lim + .05 * value(c[:, 0] / rock_scale, c[:, 2] / rock_scale, 6.0, 90)
    rock = fu[:, 1] < lim
    rock &= ~scraps(V, F, rock, ln[:, 0] / 2, fu[:, 1], np.zeros(len(F), bool) if wild is None else wild)
    vn = np.zeros_like(V)
    w = np.where(rock[:, None], .15, 1.0) * fn
    for k in range(3):
        np.add.at(vn, F[:, k], w)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    smooth, snowf = vn[F], snow[F]
    if lee is not None:
        # a drift has two sides: each is smooth in itself, and the lip between them stays an edge
        side = lee & ~rock & (fu[:, 0] * .87 + fu[:, 2] * .49 > .24)          # only where the ground really falls away behind the lip
        for part in (side, ~side & ~rock):
            q = np.zeros_like(V)
            for k in range(3):
                np.add.at(q, F[part, k], fn[part])
            q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
            smooth[part] = q[F[part]]
    # calm stone: warm where a plane looks toward the sun, slate-lilac where it looks away, and only long slow changes along the wall
    L = light.to_sun()
    lit = sstep(-.40, .55, fu[:, 0] * L[0] / .91 + fu[:, 2] * L[2] / .91)[:, None]
    land = (.5 + .5 * value(c[:, 0], c[:, 2], 62.0, 301))[:, None]
    shade = P.lin("#66658E") * (1 - land) + P.lin("#716A8A") * land
    rc = shade * (1 - lit) + (P.lin("#94838A") * (1 - land) + P.lin("#A58E85") * land) * lit
    # rime clings to whatever is not sheer; meltwater has frozen down the steepest clefts
    rime = (.30 * sstep(.34, .64, fu[:, 1]))[:, None]
    rc = rc * (1 - rime) + P.SNOW_DEEP * rime
    seep = sstep(.50, .66, value(c[:, 0], c[:, 2], 7.5, 306)) * sstep(.0, .3, value(c[:, 0], c[:, 2], 45.0, 307)) * sstep(.42, .20, fu[:, 1])
    area = ln[:, 0] / 2
    seep = (.85 * seep * sstep(24, 9, area))[:, None]          # on a face as large as a house it looks like a piece of the cliff that is missing
    rc = rc * (1 - seep) + P.lin("#8CCBDD") * seep
    if frozen is not None:
        k = (.5 + .5 * value(c[:, 0], c[:, 1] * 2.2 + c[:, 2], 7.0, 308))[:, None]
        rc[frozen] = ((P.lin("#6FB3CC") * (1 - k) + P.lin("#A9DCE6") * k) * (.86 + .14 * lit))[frozen]
    # large planes are not one flat tone: the colour runs on across their corners, the same for every face that meets there
    big = sstep(18, 70, area)[:, None]
    run = .5 + .5 * fbm(V[:, 0] + V[:, 2] * .6, V[:, 1] * 1.7 - V[:, 2] * .4, 34.0, 3, 309)
    rc = np.repeat(rc[:, None, :], 3, 1) * (1 + .34 * (run[F] - .5) * big)[:, :, None]
    if frozen is not None:
        low = V[F][:, :, 1].min(1, keepdims=True)
        up = sstep(-1, 15, V[F][:, :, 1] - np.minimum(low, 0))          # deep blue at the foot, pale where the snow lies on it
        t = (.85 * big * (frozen[:, None] & rock[:, None]))
        deep, pale = P.lin("#3F86AE"), P.lin("#D6F0F2")
        rc = rc * (1 - t)[:, :, None] + (deep * (1 - up)[:, :, None] + pale * up[:, :, None]) * t[:, :, None]
    A = 1 - strength * (1 - ao)
    tint = P.SHADOW / P.SHADOW.max()
    q = (.6 * (1 - A))[:, None]
    ac = (A[:, None] ** .9) * (1 - q + q * tint)
    pos = V[F].reshape(-1, 3)
    # rock keeps its planes but the light rolls a little from one to the next
    half = .62 * fu[:, None, :] + .38 * vn[F]
    half /= np.linalg.norm(half, axis=2, keepdims=True) + 1e-12
    nrm = np.where(rock[:, None, None], half, smooth).reshape(-1, 3)
    col = np.where(rock[:, None, None], rc, snowf).reshape(-1, 3) * ac[F].reshape(-1, 3)
    return pos, nrm, np.concatenate([np.clip(col, 0, 1), sv[F].reshape(-1, 1)], 1), rock


def weld(pos, nrm, col):
    key = np.concatenate([np.round(pos * 1000), np.round(nrm * 200), np.round(col * 255)], 1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty(len(order), int)
    rank[order] = np.arange(len(order))
    return first[order], rank[np.asarray(inv).reshape(-1)]


def snow_colour(V):
    x, z = V[:, 0], V[:, 2]
    nz = fbm(x, z, 26, 3, 40)
    t = np.clip(nz * .4 + .02, 0, .30)[:, None]
    s = P.SNOW * (1 - t) + P.SNOW_DEEP * t
    t = np.clip(-nz * .6 + .15, 0, .55)[:, None]
    s = s * (1 - t) + P.SNOW_WARM * t
    dr, _ = W.route_field(x, z)
    lk = W.lake_sd(x, z)
    t = (.75 * np.exp(-(dr / 1.6) ** 2) * (lk > 6))[:, None]
    s = s * (1 - t) + P.SNOW_PATH * t
    t = (.35 * sstep(8, 3, lk))[:, None]
    s = s * (1 - t) + P.lin("#CFDDEB") * t
    # shade under the stands, so distant forest sits on the ground when real-time shadows end
    sh = np.zeros(len(V))
    L = light.to_sun()
    off = -np.array([L[0], L[2]]) / math.hypot(L[0], L[2])
    for k, r, hh in (("spruce_a", 2.8, 8), ("spruce_b", 2.6, 6), ("spruce_c", 1.9, 6), ("birch_a", 1.6, 6), ("birch_b", 1.4, 5), ("birch_c", 1.2, 4), ("pine_a", 2.0, 4), ("_fringe", 2.6, 6)):
        for tx, tz, _, sc, _ in PL.scatter().get(k, []):
            near = np.where((np.abs(x - tx) < 14) & (np.abs(z - tz) < 14))[0]
            if not len(near):
                continue
            dx, dz = x[near] - tx, z[near] - tz
            al = dx * off[0] + dz * off[1]
            ac = np.abs(dx * off[1] - dz * off[0])
            body = np.exp(-((np.hypot(dx, dz)) / (r * sc * 1.1)) ** 2)
            sh[near] += (.55 if k[0] == "s" else .25) * body
    t = np.clip(sh, 0, .62)[:, None]
    return s * (1 - t) + s * P.lin("#8E9CC8") * t


def coarse_outer():
    ax = np.linspace(-700, 700, 108)
    return grid(ax, ax, wide.height, 0, lambda x, z: (np.abs(x) < 418) & (np.abs(z) < 418))


def build_terrain(path, wide_path):
    """The old valley as it always was, its wall opened, and the wide land sewn to it: shaded as one, saved as two files."""
    n = int(2 * W.EXTENT / STEP) + 1
    ax = np.linspace(-W.EXTENT, W.EXTENT, n)
    V, F = grid(ax, ax, W.height, drop=lambda x, z: W.lake_sd(x, z) < -7, snap=lambda x, z: W.to_lip(x, z, STEP * .40))
    print("terrain source tris", len(F))
    V, F = decimate(V, F, TARGET)
    V = decide(V, F)
    V, F, fresh = wide_land.join(V, F)
    fn = face_normals(V, F)
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    tree = tree_of((V, F), coarse_outer())
    ao, sv = bake_vertices(V, vn, tree, 14.0, 24)
    q = V[F].mean(1)
    lee = (W.in_lee(q[:, 0], q[:, 2]) > .5) & (W.edge(q[:, 0], q[:, 2]) < 0)
    pos, nrm, col, rock = paint(V, F, ao, sv, wide_land.snow(V, snow_colour(V)), strength=.42, lee=lee, 
                               frozen=(wide.glacier(q[:, 0], q[:, 2])[0] > .02) | ((wide.pressure(q[:, 0], q[:, 2]) > .3) & (wide.rim(q[:, 0], q[:, 2]) > -5)), wild=fresh)
    c = V[F].mean(1)
    wide_land.tiles(wide_path, pos, nrm, col, c, fresh)
    ti = np.clip(((c[:, 0] + W.EXTENT) / (2 * W.EXTENT) * TILES).astype(int), 0, TILES - 1)
    tj = np.clip(((c[:, 2] + W.EXTENT) / (2 * W.EXTENT) * TILES).astype(int), 0, TILES - 1)
    g = Glb("tools/art/terrain.py")
    mat = g.material("snow_paint")
    for r in range(TILES):
        for q in range(TILES):
            f = np.where((ti == q) & (tj == r) & ~fresh)[0]
            k = (f[:, None] * 3 + np.arange(3)).ravel()
            first, inv = weld(pos[k], nrm[k], col[k])
            nm = "Terrain_%d%d" % (r, q)
            g.node(nm + "-col", mesh=g.mesh(nm, pos[k][first], nrm[k][first], col[k][first], inv.reshape(-1, 3), mat))
    g.save(path)
    print("terrain tris", int((~fresh).sum()), "rock", int(rock.sum()), "verts", len(V))
    return len(F)


def clip(poly, px, pz, nx, nz, keep):
    r = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da = (a[0] - px) * nx + (a[1] - pz) * nz - keep
        db = (b[0] - px) * nx + (b[1] - pz) * nz - keep
        if da <= 0:
            r.append(a)
        if (da < 0 < db) or (db < 0 < da):
            t = da / (da - db)
            r.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return r


def tidy(poly, tol=.10):
    out = []
    for p in poly:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    while len(out) > 3 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def build_ice(path, terrain_path):
    """Voronoi plates, each its own teal; pale crack ribbons fill the gaps. COLOR.a carries the shore snow for the shader."""
    rnd = random.Random(7)
    pts, tries = [], 0
    while tries < 30000:
        tries += 1
        p = (rnd.uniform(-72, 134), rnd.uniform(-66, 84))
        if float(W.lake_sd(p[0], p[1])) > 24:
            continue
        dmin = 15.2 + 6.5 * float(value(np.array(p[0]), np.array(p[1]), 40, 5))
        if all(math.hypot(p[0] - q[0], (p[1] - q[1]) * 1.35) > dmin for q in pts):
            pts.append(p)
    m = Mesh()
    kept = 0
    for k, (px, pz) in enumerate(pts):
        if float(W.lake_sd(px, pz)) > 12:
            continue
        full = [(px - 40, pz - 40), (px + 40, pz - 40), (px + 40, pz + 40), (px - 40, pz + 40)]
        cell = list(full)
        for j, (qx, qz) in enumerate(pts):
            d = math.hypot(qx - px, qz - pz)
            if j == k or d > 62:
                continue
            nx, nz = (qx - px) / d, (qz - pz) / d
            r2 = random.Random(min(j, k) * 1311 + max(j, k))
            wd = r2.choice([.04, .06, .08, .12, .18, .28, .45])
            cell = clip(cell, (px + qx) / 2, (pz + qz) / 2, nx, nz, -wd)
            full = clip(full, (px + qx) / 2, (pz + qz) / 2, nx, nz, .01)
        cell, full = tidy(cell), tidy(full, .002)          # a corner taken off the sheet underneath leaves a slit one can see and shoot through
        if len(cell) < 3:
            continue
        kept += 1
        t = rnd.random()
        c = P.mix(P.ICE_TEAL, P.ICE_LIGHT if t > .5 else P.ICE_DEEP, abs(t - .5) * 1.1)
        cx, cz = np.mean([p[0] for p in cell]), np.mean([p[1] for p in cell])

        def sh(x, z, base):
            s = float(W.lake_sd(x, z))
            deep = float(np.clip(-s / 60, 0, .5))
            return P.mix(base, P.ICE_DEEP, deep), float(sstep(-13, 5, s))
        n = len(cell)
        inner = [((p[0] - cx) * .55 + cx, (p[1] - cz) * .55 + cz) for p in cell]
        rows = []
        for q, base in ((inner, c), (cell, P.mix(c, P.ICE_LIGHT, .22))):
            rows.append((m.add_v([(x, 0, z) for x, z in q]), [sh(x, z, base) for x, z in q]))
        ci = m.add_v([(cx, 0, cz)])
        cc, ce = sh(cx, cz, c)
        (a0, s0), (a1, s1) = rows
        for i in range(n):
            j = (i + 1) % n
            m.add_f([ci, a0 + j, a0 + i], [cc, s0[j][0], s0[i][0]], 1, [ce, s0[j][1], s0[i][1]])
            m.add_f([a0 + i, a0 + j, a1 + j, a1 + i], [s0[i][0], s0[j][0], s1[j][0], s1[i][0]], 1, [s0[i][1], s0[j][1], s1[j][1], s1[i][1]])
        # ribbon: walk both loops by angle
        ang = lambda p: math.atan2(p[1] - cz, p[0] - cx)
        ii = sorted(range(n), key=lambda i: ang(cell[i]))
        oo = sorted(range(len(full)), key=lambda i: ang(full[i]))
        of = m.add_v([(x, 0, z) for x, z in full])
        A = [(ang(cell[i]), a1 + i) for i in ii]
        O = [(ang(full[i]), of + i) for i in oo]
        i = j = 0
        crack = P.mix(P.ICE_CRACK, P.SNOW, .3)
        while i < len(A) or j < len(O):
            na = A[i + 1][0] if i + 1 < len(A) else (A[0][0] + 2 * math.pi if i < len(A) else 1e9)
            no = O[j + 1][0] if j + 1 < len(O) else (O[0][0] + 2 * math.pi if j < len(O) else 1e9)
            pa, po = A[i % len(A)][1], O[j % len(O)][1]
            if na <= no:
                tri = [pa, A[(i + 1) % len(A)][1], po]
                i += 1
            else:
                tri = [pa, O[(j + 1) % len(O)][1], po]
                j += 1
            p = [m.v[q] for q in tri]
            ny = np.cross(p[1] - p[0], p[2] - p[0])[1]
            if abs(ny) < 1e-6:
                continue
            if ny < 0:
                tri = tri[::-1]
            m.add_f(tri, crack, 1, [sh(m.v[q][0], m.v[q][2], c)[1] for q in tri])
    m._sg = 1
    g = Glb("tools/art/terrain.py")
    p, nn, c, t, _ = m.bake(ao=False)
    g.node("IceLake-col", mesh=g.mesh("IceLake", p, nn, c, t, g.material("ice_paint", rough=.4)))
    # one line of tracks leaves the south shore and stops in the open
    from wo.gltf_read import load_tris
    tv, tf = load_tris(terrain_path, "Terrain")
    tree = BVHTree.FromPolygons([Vector(q) for q in tv], [tuple(q) for q in tf])
    tr = Mesh()
    line = W.spline([(40, 74), (35, 60), (31, 44), (24, 30), (21, 16), (14, 5)], .1)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))])
    s, k = 0.0, 0
    while s < d[-1]:
        i = min(int(np.searchsorted(d, s)), len(line) - 2)
        u = line[i + 1] - line[i]
        u = u[:2] / np.linalg.norm(u[:2])
        sd = 1 if k % 2 else -1
        c0 = line[i][:2] + np.array([-u[1], u[0]]) * .15 * sd
        pts_ = [(-.18, 0), (-.08, .10), (.10, .10), (.20, 0), (.10, -.10), (-.08, -.10)]
        vs = []
        for a, b in pts_:
            x, z = c0[0] + u[0] * a - u[1] * b, c0[1] + u[1] * a + u[0] * b
            h = tree.ray_cast(Vector((x, 50, z)), Vector((0, -1, 0)))
            y = max(h[0].y if h[0] is not None else 0, 0) + .022
            vs.append((x, y, z))
        q = tr.add_v(vs)
        tr.add_f([q + i for i in range(6)], P.lin("#7E8FC0"), 0)
        s += .74 + .05 * math.sin(k * 1.7) - (.25 if d[-1] - s < 5 else 0)
        k += 1
    # flip if needed so the prints face up
    for i, (idx, cs, es, sg) in enumerate(tr.f):
        a, b, c_ = (tr.v[idx[q]] for q in (0, 2, 4))
        if np.cross(b - a, c_ - a)[1] < 0:
            tr.f[i] = (idx[::-1], cs, es, sg)
    p, nn, c, t2, _ = tr.bake(ao=False)
    g.node("Tracks", mesh=g.mesh("Tracks", p, nn, c, t2, g.material("vertex_paint")))
    g.save(path)
    print("ice plates", kept, "tris", len(t), "track tris", len(t2))
    return len(t) + len(t2)


def build(path, ice_path, wide_path, wide_ice_path):
    return build_terrain(path, wide_path) + build_ice(ice_path, path) + wide_land.build_ice(wide_ice_path)


import wide_land          # last: it uses the helpers above
