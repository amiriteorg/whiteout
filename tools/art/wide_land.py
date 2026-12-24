"""wide.glb: the ground between the old valley and the mountains at 400 m (Wide_rc-col), sewn to the edge of the old mesh corner by corner.
ice_wide.glb: the ice of the long lake and of the fjord (IceSteeple-col, IceFjord-col). The heights are wo/wide.py; terrain.py calls join() and tiles()."""
import math
import random
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import terrain as T
from wo import palette as P, wide as D, world as W
from wo.glb import Glb
from wo.mesh import Mesh
from wo.noise import fbm, value, sstep

GEN = "tools/art/wide_land.py"
TARGET = 21500
STEP = 2.6
CUTS = [-D.EXTENT, -D.SEAM, -D.SEAM / 3, D.SEAM / 3, D.SEAM, D.EXTENT]          # five by five, without the nine in the middle
t_ = lambda a: math.tan(math.radians(a))


def far_out(V):
    return np.maximum(np.abs(V[:, 0]), np.abs(V[:, 2]))


def loop_edges(F):
    """Edges with a face on one side only."""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    u, n = np.unique(e, axis=0, return_counts=True)
    return u[n == 1]


def ring():
    n = 2 * int(D.EXTENT / STEP) + 1
    ax = np.linspace(-D.EXTENT, D.EXTENT, n)
    gap = D.SEAM + 2.2

    def drop(x, z):
        lake = (D.steeple_sd(x, z) < -7) | ((D.fjord_sd(x, z) < -7) & (z < -D.SEAM - 30) & (D.rim(x, z) < -6))          # under the ice there is no ground, but the ridge at its end is
        return (np.maximum(np.abs(x), np.abs(z)) < gap) | lake

    def high(x, z):
        out = np.zeros(x.shape)
        for i in range(0, len(x), 24):
            out[i:i + 24] = D.height(x[i:i + 24], z[i:i + 24])
        return out
    V, F = T.grid(ax, ax, high, drop=drop)
    print("wide source tris", len(F))
    # what must keep its shape: floors, trodden ways where they are steep, shores and the inner edge
    dr = D.route_field(V[:, 0], V[:, 2])[0]
    lk = D.lakes(V[:, 0], V[:, 2])[0]
    keep = [(np.where(D.level(V[:, 0], V[:, 2], 2.0))[0], 1.0), (np.where((lk > -2.4) & (lk < 2.6))[0], .8), (np.where(dr < 3.4)[0], .6), (np.where(far_out(V) < gap + STEP)[0], .9), (np.where((np.abs(D.rim(V[:, 0], V[:, 2]) - 1.5) < 5) & (D.pressure(V[:, 0], V[:, 2]) > .2))[0], .8)]
    return T.decimate(V, F, TARGET, keep)


def join(V, F):
    """The old mesh with its wall opened, and the new land sewn on. Returns (V, F, which faces are new). No vertex inside the old wall is touched."""
    e = W.edge(V[:, 0], V[:, 2])
    out = e > 0
    x, z = V[out, 0], V[out, 2]
    hn, ho = D.height(x, z), W.height(x, z)
    k = D.opened(x, z) * sstep(0, 3, e[out])
    V = V.copy()
    V[out, 1] = (V[out, 1] + hn - ho) * (1 - k) + hn * k
    R, G = ring()
    a = [q for q in loop_edges(F) if min(far_out(V[q])) > W.EXTENT - 5]
    b = [q for q in loop_edges(G) if max(far_out(R[q])) < D.SEAM + 14]
    pts, ids, num = [], [], {}
    for part, src, off in ((a, V, 0), (b, R, len(V))):
        for q in part:
            for i in q:
                if int(i) + off not in num:
                    num[int(i) + off] = len(pts)
                    pts.append(Vector((src[i][0], src[i][2])))
                    ids.append(int(i) + off)
    edges = [(num[int(i)], num[int(j)]) for i, j in a] + [(num[int(i) + len(V)], num[int(j) + len(V)]) for i, j in b]
    vo, _, fo, ov, _, _ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    assert len(vo) == len(pts), "the seam crosses itself"
    back = [ids[o[0]] for o in ov]
    # keep what lies between the two loops: outside the old square, and not inside the ring (its triangles would have three ring corners and lie over it)
    loops = [np.array([[tuple(pts[i]), tuple(pts[j])] for i, j in part]) for part in (edges[len(a):], edges[:len(a)])]

    def within(p, loop):
        s, q = loop[:, 0], loop[:, 1]
        cross = (s[:, 1] > p[1]) != (q[:, 1] > p[1])
        at = s[cross, 0] + (p[1] - s[cross, 1]) / (q[cross, 1] - s[cross, 1]) * (q[cross, 0] - s[cross, 0])
        return np.sum(at > p[0]) % 2 == 1
    A = np.concatenate([V, R])
    new = []
    for f in fo:
        c = sum((vo[i] for i in f), Vector((0, 0))) / 3
        if within(c, loops[0]) and not within(c, loops[1]):
            q = [back[i] for i in f]
            if np.cross(A[q[1]] - A[q[0]], A[q[2]] - A[q[0]])[1] < 0:
                q = q[::-1]
            new.append(q)
    faces = np.concatenate([F, G + len(V), np.array(new)])
    left = [q for q in loop_edges(faces) if W.EXTENT - 5 < min(far_out(A[q])) and max(far_out(A[q])) < W.EXTENT + 14]
    print("wide land", len(G), "sewn on with", len(new), "open edges left at the seam", len(left))
    assert not left, "the seam is open"
    fresh = np.arange(len(faces)) >= len(F)
    return ease(A, faces), faces, fresh


def ease(V, F, lo=43.0, hi=47.0, rounds=70):
    """terrain.decide() for the wide land: no facet is left near the 46 degrees that look walkable and then hold a character fast."""
    V = V.copy()
    c = V[F].mean(1)
    mine = (W.edge(c[:, 0], c[:, 2]) >= -3) & (D.rim(c[:, 0], c[:, 2]) < -3)
    path = D.route_field(c[:, 0], c[:, 2])[0] < 5
    pinned = (W.edge(V[:, 0], V[:, 2]) <= 0) | D.level(V[:, 0], V[:, 2]) | (D.route_field(V[:, 0], V[:, 2])[0] < 3.0)

    def pitch():
        n = T.face_normals(V, F)
        return np.hypot(n[:, 0], n[:, 2]) / np.maximum(np.abs(n[:, 1]), 1e-9)
    for k in range(rounds):
        g = pitch()
        low = ~path & (g > t_(45.8)) & (g < t_(hi)) & (k < rounds // 2)
        bad = np.where(mine & (low | ((g > t_(lo)) & ((g < t_(hi)) | path))))[0]
        if not len(bad):
            break
        dy, w = np.zeros(len(V)), np.zeros(len(V))
        for f in bad:
            i = F[f]
            y = V[i, 1]
            to = t_(hi + .4) if low[f] else t_(lo - 2) if path[f] else t_(lo - .4)
            dy[i] += (y - y.mean()) * (min(to / max(g[f], .05), 1.6) - 1)
            w[i] += 1
        V[:, 1] += np.where(pinned, 0, dy / np.maximum(w, 1) * 1.1)
    g = pitch()
    print("wide land: %d facets left near 46 degrees, %d too steep on a way" % (int((mine & (g > t_(lo)) & (g < t_(hi))).sum()), int((mine & path & (g > t_(hi))).sum())))
    return V


def snow(V, s):
    """What the wide land adds to the colour of the snow: its trodden ways, its shores, wind crust on the open ice country, and blue where the glacier is."""
    x, z = V[:, 0], V[:, 2]
    e = W.edge(x, z) > 0
    dr = D.route_field(x, z)[0]
    lk = D.lakes(x, z)[0]
    t = (.62 * np.exp(-(dr / 1.7) ** 2) * (lk > 4) * e)[:, None]
    s = s * (1 - t) + P.SNOW_PATH * t
    t = (.35 * sstep(8, 2, lk) * e)[:, None]
    s = s * (1 - t) + P.lin("#CFDDEB") * t
    t = (.30 * sstep(.15, .6, fbm(x * .8 + z * .2, z * .5, 70, 3, 571)) * e)[:, None]
    s = s * (1 - t) + P.SNOW_DEEP * t
    g = (D.glacier(x, z)[0] * .55 * e)[:, None]
    return s * (1 - g) + P.lin("#B9DDEA") * g


def tiles(path, pos, nrm, col, c, fresh):
    ti, tj = (np.clip(np.searchsorted(CUTS, c[:, k]) - 1, 0, 4) for k in (0, 2))
    g = Glb(GEN)
    mat = g.material("snow_paint")
    n = 0
    for r in range(5):
        for q in range(5):
            f = np.where((ti == q) & (tj == r) & fresh)[0]
            if not len(f):
                continue
            k = (f[:, None] * 3 + np.arange(3)).ravel()
            first, inv = T.weld(pos[k], nrm[k], col[k])
            nm = "Wide_%d%d" % (r, q)
            g.node(nm + "-col", mesh=g.mesh(nm, pos[k][first], nrm[k][first], col[k][first], inv.reshape(-1, 3), mat))
            n += len(f)
    g.save(path)
    print("wide tris", n)
    return n


def sheet(sd, y, box, size, seed, name, g, mat):
    """One lake: plates of ice with pale cracks between them, larger than on the lake in the middle, because one flies over these."""
    rnd = random.Random(seed)
    x0, z0, x1, z1 = box
    pts = []
    for _ in range(9000):
        p = (rnd.uniform(x0, x1), rnd.uniform(z0, z1))
        if float(sd(*p)) < size * .9 and all(math.hypot(p[0] - q[0], (p[1] - q[1]) * 1.25) > size * (.80 + .2 * math.sin(p[0] * .05 + p[1] * .031)) for q in pts):
            pts.append(p)
    m = Mesh()
    sh = lambda x, z: float(sstep(-15, 5, float(sd(x, z))))
    for k, (px, pz) in enumerate(pts):
        far = size * 2.4
        full = [(px - far, pz - far), (px + far, pz - far), (px + far, pz + far), (px - far, pz + far)]
        cell = list(full)
        for j, (qx, qz) in enumerate(pts):
            d = math.hypot(qx - px, qz - pz)
            if j == k or d > far * 1.8:
                continue
            nx, nz = (qx - px) / d, (qz - pz) / d
            w = random.Random(min(j, k) * 1311 + max(j, k)).choice([.10, .14, .20, .30, .5])
            cell = T.clip(cell, (px + qx) / 2, (pz + qz) / 2, nx, nz, -w)
            full = T.clip(full, (px + qx) / 2, (pz + qz) / 2, nx, nz, .01)
        for nx, nz, keep in ((1, 0, x1), (-1, 0, -x0), (0, 1, z1), (0, -1, -z0)):          # the sheet ends where its box does
            cell, full = T.clip(cell, 0, 0, nx, nz, keep), T.clip(full, 0, 0, nx, nz, keep)
        cell, full = T.tidy(cell), T.tidy(full, .002)
        if len(cell) < 3 or len(full) < 3 or min(float(sd(*p)) for p in full + [(px, pz)]) > 3:
            continue
        t = rnd.random()
        c = P.mix(P.ICE_TEAL, P.ICE_LIGHT if t > .5 else P.ICE_DEEP, abs(t - .5) * 1.1)
        at = (float(np.mean([p[0] for p in cell])), float(np.mean([p[1] for p in cell])))

        def fan(poly, up, colour, edge):
            q = m.add_v([(x, y + up, z) for x, z in poly])
            o = m.add_v([(at[0], y + up, at[1])])
            for i in range(len(poly)):
                j = (i + 1) % len(poly)
                f = [o, q + j, q + i]
                a, b, d = (m.v[v] for v in f)
                if np.cross(b - a, d - a)[1] < 0:
                    f = f[::-1]
                es = [sh(m.v[v][0], m.v[v][2]) for v in f]
                m.add_f(f, [edge if v != o else colour for v in f], 1, es)
        fan(full, -.02, P.mix(P.ICE_CRACK, P.SNOW, .3), P.mix(P.ICE_CRACK, P.SNOW, .3))
        fan(cell, 0, P.mix(c, P.ICE_DEEP, float(np.clip(-sd(*at) / 70, 0, .5))), P.mix(c, P.ICE_LIGHT, .22))
    m._sg = 1
    p, n, c, t, _ = m.bake(ao=False)
    g.node(name + "-col", mesh=g.mesh(name, p, n, c, t, mat))
    return len(t)


def build_ice(path):
    g = Glb(GEN)
    mat = g.material("ice_paint", rough=.4)
    # the fjord's ice runs on under outer.glb, which paints its own from the rim outward
    n = sheet(D.fjord_sd, 0.0, (-110, -430, 110, -196), 26.0, 71, "IceFjord", g, mat)
    n += sheet(D.steeple_sd, D.STEEPLE_Y, (-350, -165, -250, 105), 21.0, 72, "IceSteeple", g, mat)
    g.save(path)
    return n
