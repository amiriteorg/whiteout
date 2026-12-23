"""outer.glb: the landscape from the mountains round the wide land to about 1.5 km: fjord, headlands, hill forests, snowfields."""
import math
import numpy as np
from wo import palette as P, wide, world as W
from wo.glb import Glb
from wo.noise import fbm, value, sstep
import terrain as T

TARGET = 5600
FAR = 1540.0


def rings():
    """Concentric square rings, geometric spacing."""
    M = 288
    s = [411.0, 423.4]          # under the edge of wide.glb, then on from there
    st = 9.0
    while s[-1] < FAR:
        s.append(s[-1] + st)
        st *= 1.052
    pts = []
    for q in range(M):
        t = 4.0 * q / M
        k, f = int(t), t - int(t)
        a, b = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))][k]
        pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    pts = np.array(pts)
    V, F = [], []
    for i, r in enumerate(s):
        # squares relax into circles with distance
        c = pts / np.linalg.norm(pts, axis=1, keepdims=True)
        t = float(sstep(480, 1000, r))
        p = (pts * (1 - t) + c * 1.08 * t) * r
        if i > 1:
            p = p * (1 + .010 * value(np.arange(M) * 1.0 + i * 13.7, np.full(M, i * 3.1), 1.0, 5)[:, None])
        y = wide.height(p[:, 0], p[:, 1]) if r < 560 else W.outer_height(p[:, 0], p[:, 1])
        if i < 2:
            y = y - (4.0 if i == 0 else .35)
        V.append(np.stack([p[:, 0], y, p[:, 1]], 1))
    V = np.concatenate(V)
    for i in range(len(s) - 1):
        for q in range(M):
            a, b = i * M + q, i * M + (q + 1) % M
            c, d = b + M, a + M
            F += [(a, b, c), (a, c, d)] if (i + q) % 2 else [(a, b, d), (b, c, d)]
    F = np.array(F)
    if T.face_normals(V, F)[:, 1].mean() < 0:
        F = F[:, ::-1]
    return V, F


def forest_mask(x, z, y, up):
    n = .5 + .5 * fbm(x, z, 120, 3, 501)
    band = sstep(8, 16, y) * (1 - sstep(70, 115, y + 30 * value(x, z, 90, 7)))
    return np.clip(sstep(.46, .62, n) * band * sstep(.62, .80, up), 0, 1)


def build(path):
    V, F = rings()
    V, F = T.decimate(V, F, TARGET)
    fn = T.face_normals(V, F)
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    tree = T.tree_of((V, F))
    ao, sv = T.bake_vertices(V, vn, tree, 60.0, 16, 1500.0, bias=.8, spread=3)
    nz = fbm(x, z, 110, 3, 40)
    t = np.clip(nz * .4 + .12, 0, .45)[:, None]
    s = P.SNOW * (1 - t) + P.SNOW_DEEP * t
    fm = forest_mask(x, z, y, vn[:, 1])[:, None]
    s = s * (1 - .62 * fm) + P.lin("#8391C4") * .62 * fm
    ice = (y < .3)
    tone = .5 + .5 * value(x, z, 70, 9)
    patch = sstep(.1, .5, value(x * .6, z, 60, 11))[:, None]
    ic = P.ICE_TEAL * tone[:, None] + P.ICE_LIGHT * (1 - tone)[:, None]
    ic = ic * (1 - .8 * patch) + P.SNOW * .8 * patch
    s = np.where(ice[:, None], ic, s)
    V2 = V.copy()
    V2[ice, 1] = 0.0
    pos, nrm, col, rock = T.paint(V2, F, ao, sv, s, rock_lim=.70, strength=.6, rock_scale=6.0)
    # spruce spikes give the hills their scale
    r = np.random.RandomState(77)
    n = 60000
    a = r.uniform(0, 2 * math.pi, n)
    R = 430 + 640 * r.uniform(0, 1, n) ** 1.5
    px, pz = np.cos(a) * R * 1.15, np.sin(a) * R * 1.15
    ok = (np.maximum(np.abs(px), np.abs(pz)) > 430)
    px, pz = px[ok], pz[ok]
    from mathutils import Vector
    e = 3.0
    h = W.outer_height(px, pz)
    sl = np.hypot(W.outer_height(px + e, pz) - h, W.outer_height(px, pz + e) - h) / e
    up = 1 / np.sqrt(1 + sl * sl)
    f = forest_mask(px, pz, h, up) + .5 * sstep(.5, .8, value(px, pz, 40, 21)) * (h > 10) * (h < 60) * (up > .75)
    # keep the canyon and the fjord mouth open
    c = np.array([(162, -158, 0), (196, -176, 0), (238, -186, 0), (290, -230, 0), (330, -300, 0)], float)
    f = f * (W.dist_poly(px, pz, c)[0] > 16)
    # inside the reach of play the game grows real trees (game/scripts/world/wilds.gd); these spikes are only for the horizon
    f = f * (np.hypot(px, pz) > 910)
    idx = np.where(r.uniform(0, 1, len(px)) < f * .30)[0][:800]
    tp, tn, tc = [], [], []
    for i in idx:
        hit = tree.ray_cast(Vector((px[i], 500, pz[i])), Vector((0, -1, 0)))
        if hit[0] is None or hit[0].y < 2:
            continue
        far = math.hypot(px[i], pz[i])
        H = r.uniform(8, 14) * (1 + .5 * (far > 420))
        w = H * r.uniform(.24, .32)
        b = np.array([px[i], hit[0].y - 1.0, pz[i]])
        ph = r.uniform(0, 6.28)
        q = [b + [w * math.cos(ph + k * 2.0944), 0, w * math.sin(ph + k * 2.0944)] for k in range(3)]
        top = b + [0, H, 0]
        for k in range(3):
            tri = np.array([q[(k + 1) % 3], q[k], top])
            nn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            nn /= np.linalg.norm(nn)
            if nn @ (tri.mean(0) - b) < 0:
                tri, nn = tri[::-1], -nn
            tp.append(tri)
            tn.append(np.repeat(nn[None], 3, 0))
            g_ = P.mix(P.lin("#4C5F80"), P.lin("#62749D"), r.uniform(0, .8))          # the blue slate of distant forest
            tcx = P.mix(g_, P.SNOW_DEEP, .30) if k == 0 else g_
            tc.append(np.tile(np.append(tcx, 1.0), (3, 1)))
    pos = np.concatenate([pos, np.concatenate(tp)])
    nrm = np.concatenate([nrm, np.concatenate(tn)])
    col = np.concatenate([col, np.concatenate(tc)])
    first, inv = T.weld(pos, nrm, col)
    g = Glb("tools/art/outer.py")
    g.node("Outer", mesh=g.mesh("Outer", pos[first], nrm[first], col[first], inv.reshape(-1, 3), g.material("snow_paint")))
    g.save(path)
    print("outer land", len(F), "trees", len(tp) // 3)
    return len(pos) // 3
