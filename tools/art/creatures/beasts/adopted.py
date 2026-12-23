"""Puts a finished, textured skin (adopted/NAME.npz, made from the owner's sheet, see NAME.provenance.json) on the four-legged rig.

The file holds one closed skin in metres, soles at 0, facing +Z: places v, triangles t, the uv of their corners, a JPEG. What the creature's own module adds
is where its joints lie in it and which parts are tail, ears and mane. The skin is bound where it stands and the weights are evened out along its surface;
paws and head stay rigid. The mouth is painted shut in the picture, so the lower jaw is cut free along its line and both cuts are closed with dark planes.
What glows does so by COLOR.a, as on every other creature; everything else about its colour is the picture."""
import os
import bmesh
import bpy
import numpy as np
from chars import xf
from soften import rounded
from .kit import Beast, LEGS, SEG

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adopted")
sm = lambda a, b, x: xf.sm(a, b, x)


class Skin:
    """What registry.build and export.skinned ask of a sculpt."""

    def __init__(self, name):
        z = np.load(os.path.join(HERE, name + ".npz"))
        self.v, self.t, self.uv3 = z["v"].astype(float), z["t"].astype(int), z["uv"].astype(float)
        self.pic = z["pic"].tobytes()
        self.image = (self.pic, "image/jpeg")
        self.px = self._pixels()
        self.glow = np.zeros(len(self.t))
        self.jaw = np.zeros(len(self.t), bool)

    def _pixels(self):
        f = os.path.join(bpy.app.tempdir, "skin.jpg")
        open(f, "wb").write(self.pic)
        im = bpy.data.images.load(f)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        return a.reshape(h, w, 4)[::-1, :, :3]               # rows from above, as glTF counts them; values as painted (sRGB)

    def colours(self):
        """The painted colour at the middle of every triangle."""
        u = self.uv3.mean(1)
        n = len(self.px)
        return self.px[np.clip((u[:, 1] * n).astype(int), 0, n - 1), np.clip((u[:, 0] * n).astype(int), 0, n - 1)]

    def middles(self):
        return self.v[self.t].mean(1)

    def plant(self, g, h=.02):
        """Levels the soles and tells the rig where they end: the foot rolls off over the very front of the paw."""
        low = self.v[:, 1] < h
        self.v[low, 1] = 0
        for e, q in (("front", self.v[:, 2] > 0), ("hind", self.v[:, 2] < 0)):
            z = self.v[low & q][:, 2] - g[e][3][0]
            g[e + "_toe"], g[e + "_sole"] = z.max(), (z.min(), z.max())

    def part(self, seed, inside):
        """Corners that hang together with the one nearest to seed when only `inside` (f(p) -> bool) is left of the skin: one leg, or the tail."""
        k = inside(self.v)
        e = np.concatenate([self.t[:, [0, 1]], self.t[:, [1, 2]]])
        e = e[k[e].all(1)]
        d = np.where(k, np.abs(self.v - np.array(seed, float)).sum(1), 1e9)
        on = np.zeros(len(self.v), bool)
        on[d.argmin()] = True
        n = 0
        while on.sum() != n:
            n = on.sum()
            q = on[e].any(1)
            on[e[q]] = True
        return on

    def open_mouth(self, corner, front, back):
        """corner, front: (y, z) of the line between the lips; back: z where the lower jaw ends under the skin. Cuts the skin along the plane through that line."""
        c, f = np.array([0, *corner], float), np.array([0, *front], float)
        n = xf.unit(np.cross(f - c, [1.0, 0, 0]))
        n = n if n[1] > 0 else -n
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in self.v]
        lay = bm.loops.layers.uv.new()
        keep = bm.faces.layers.int.new("i")
        for i, t in enumerate(self.t):
            q = bm.faces.new([vs[a] for a in t])
            q[keep] = i
            for l, u in zip(q.loops, self.uv3[i]):
                l[lay].uv = u
        near = lambda q: q.calc_center_median().z > back and abs((np.array(q.calc_center_median()) - c) @ n) < .3 * self.v[:, 1].max()
        fs = [q for q in bm.faces if any(v.co.z > back for v in q.verts) and near(q)]
        g = list({v for q in fs for v in q.verts}) + list({e for q in fs for e in q.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=c, plane_no=n)
        # a second cut across the throat, so that the jaw ends on a straight line
        side = lambda q: (np.array(q.calc_center_median()) - c) @ n
        low = [q for q in bm.faces if side(q) < 0 and q.calc_center_median().z > back - .15 * self.v[:, 1].max() and side(q) > -.3 * self.v[:, 1].max()]
        g = list({v for q in low for v in q.verts}) + list({e for q in low for e in q.edges}) + low
        bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=(0, 0, back), plane_no=(0, 0, 1))
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        jaw = {q for q in bm.faces if side(q) < -1e-6 and side(q) > -.12 * self.v[:, 1].max() and q.calc_center_median().z > back}
        lips = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0] in jaw) != (e.link_faces[1] in jaw) and all(abs((np.array(v.co) - c) @ n) < 1e-4 for v in e.verts)]
        rim = [np.array([np.array(v.co) for v in e.verts]) for e in lips]
        bm.verts.index_update()
        V = np.array([v.co for v in bm.verts])
        T = np.array([[v.index for v in q.verts] for q in bm.faces])
        U = np.array([[l[lay].uv[:] for l in q.loops] for q in bm.faces])
        J = np.array([q in jaw for q in bm.faces])
        bm.free()
        # the lower jaw gets corners of its own along the lips; behind their corner it stays one with the cheek and the throat
        on = np.abs((V - c) @ n) < 1e-4
        ids = np.unique(np.concatenate([[np.abs(V - p).sum(1).argmin() for p in r] for r in rim]))
        ids = ids[on[ids] & (V[ids][:, 2] > corner[1] - .002)]
        new = dict(zip(ids, range(len(V), len(V) + len(ids))))
        V = np.concatenate([V, V[ids]])
        T[J] = np.vectorize(lambda a: new.get(a, a))(T[J])
        self.lower = set(new.values())
        # two dark planes: the palate, and the floor of the mouth
        dark = np.array([2 / 1024, 2 / 1024])
        P = V[ids]
        a = np.argsort(np.arctan2(P[:, 0], P[:, 2] - P[:, 2].mean()))
        ring, add, uv = ids[a], [], []
        mid = len(V)
        m = P.mean(0)
        V = np.concatenate([V, [m, m]])
        self.lower.add(mid + 1)
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            s = np.cross(V[p] - m, V[q] - m) @ n
            up = (mid, p, q) if s < 0 else (mid, q, p)                              # the palate looks down
            lo = (mid + 1, new[q], new[p]) if s < 0 else (mid + 1, new[p], new[q])
            add += [up, lo]
            uv += [[dark] * 3] * 2
        self.v, self.t, self.uv3 = V, np.concatenate([T, np.array(add)]), np.concatenate([U, np.array(uv)])
        self.jaw = np.concatenate([J, np.tile([False, True], len(ring))])
        self.glow = np.zeros(len(self.t))
        return len(ring)

    # ------------------------------------------------------------------ what the build asks for
    def finish(self, **k):
        return self

    def bake(self, **k):
        """Corners of triangles that share place, uv and glow become one."""
        e = np.repeat(self.glow, 3)
        key = np.concatenate([self.t.reshape(-1, 1).astype(float), np.round(self.uv3.reshape(-1, 2), 6), np.round(e[:, None], 3)], 1)
        _, first, at = np.unique(key, axis=0, return_index=True, return_inverse=True)
        src = self.t.reshape(-1)[first]
        p = self.v[src]
        tri = np.asarray(at).reshape(-1, 3)
        self.uv = self.uv3.reshape(-1, 2)[first]
        return p, rounded(p, tri.reshape(-1)), np.c_[np.ones((len(p), 3)), 1 - e[first]], tri, [self.w[i] for i in src]


class Bound(Beast):
    """The rig of a skin: its soles are where Skin.plant found them."""
    swivel = True

    def solve(self, P, t, loop):
        """A sheet may show the animal stretched out: g["stand"] says how far each pair of feet comes in under it when it lives (front, hind; metres)."""
        P = dict(P)
        for (e, k, _), z in zip(LEGS, np.repeat(self.g.get("stand", (0, 0)), 2)):
            P["%s_%s.z" % (e, k)] = P.get("%s_%s.z" % (e, k), 0) + z
        return super().solve(P, t, loop)

    def paw_pts(self, e):
        h, (a, b) = self.leg[e][3][1], self.g[e + "_sole"]
        return [np.array([0, -h, z]) for z in (a, self.g[e + "_toe"], b)]


def _along(p, pts, names, wide, dirs=None):
    """Shares (n, bones) of a chain: names[i] from pts[i] on, handing over across the plane at each joint."""
    n = len(names)
    W = np.zeros((len(p), n))
    W[:, 0] = 1
    for i in range(1, n):
        a = xf.unit(pts[i] - pts[i - 1])
        b = xf.unit(pts[i + 1] - pts[i]) if i + 1 < len(pts) else a
        d = xf.unit(a + b) if dirs is None or dirs[i] is None else xf.unit(np.array(dirs[i], float))
        w = wide[i] if np.ndim(wide) else wide
        t = sm(-w, w, (p - pts[i]) @ d)
        W *= (1 - t)[:, None]
        W[:, i] += t
    return W


def bind(S, sk, legs, trunk, tail=None, ears=None, extra=None, held=None, rounds=6):
    """legs: {end: (height below which everything there is leg, height where the leg has gone over into the body, how far from its line it still counts at
    the top)}. trunk: wide: widths at spine, chest, neck, head; dirs: the direction of each plane;
    split: height below which tail and hind legs are apart; tail_at: a point of the tail down there. tail, ears: f(p) -> 0..1. extra(p, W, at): last word."""
    p, J = S.v, sk.J
    at = {b: i for i, b in enumerate(sk.names)}
    W = np.zeros((len(p), len(sk.names)))
    # the body
    ch = ["hips", "spine", "chest", "neck", "head"]
    tip = J["head"] + (J["head"] - J["neck"])
    A = _along(p, [J[b] for b in ch] + [tip], ch, [0] + trunk["wide"], trunk.get("dirs"))
    W[:, [at[b] for b in ch]] = A
    split = trunk["split"]
    behind = lambda q: (q[:, 1] < split) & (q[:, 2] < .25 * J["hips"][2])
    brush = S.part(trunk["tail_at"], behind) if tail is not None else np.zeros(len(p), bool)
    if tail is not None:
        t = np.where(brush, 1.0, tail(p))
        n = [b for b in sk.names if b.startswith("tail_")] + list(trunk.get("tail_more", ()))
        q = [J[b] for b in n]
        T = _along(p, q + [2 * q[-1] - q[-2]], n, trunk.get("tail_wide", .08))
        W *= (1 - t)[:, None]
        W[:, [at[b] for b in n]] += T * t[:, None]
    feet = np.zeros(len(p), bool)
    for e, k, s in LEGS:
        n = ["%s_%s_%s" % (e, q, k) for q in SEG]
        q = [J[b] for b in n]
        low, high, far = legs[e]
        L = _along(p, q + [q[3] - [0, q[3][1], 0]], n, [0] + [sk.g.get("bend", .07) * w for w in (1.0, .75, .45)])
        # from its line, at the same height
        y = np.clip(p[:, 1], 0, q[0][1])
        zs = np.interp(y, [0, q[3][1], q[2][1], q[1][1], q[0][1]], [q[3][2], q[3][2], q[2][2], q[1][2], q[0][2]])
        d = np.abs(p[:, 2] - zs)
        m = (1 - sm(low, high, p[:, 1])) * (1 - sm(far * .55, far, d)) * sm(-.02, .10 * sk.g["wide"], p[:, 0] * s)
        below = lambda r: (r[:, 1] < low) & ((r[:, 2] > 0) == (e == "front"))
        own = S.part(q[3], below) & (p[:, 0] * s > 0)
        m = np.where((p[:, 1] < low) & ~own | brush, 0, m)
        m = np.where(own, np.maximum(m, 1 - sm(low * .8, low, p[:, 1])), m)
        W *= (1 - m)[:, None]
        W[:, [at[b] for b in n]] += L * m[:, None]
        sole = own & (p[:, 1] < q[3][1] * 1.02)
        W[sole] = 0
        W[sole, at[n[3]]] = 1
        feet |= sole
    if ears is not None:
        for k, s in (("l", 1), ("r", -1)):
            m = ears(p * [s, 1, 1])
            W *= (1 - m)[:, None]
            W[:, at["ear_" + k]] += m
    # evened out along the skin; paws and face keep what they have
    E = np.unique(np.sort(np.concatenate([S.t[:, [0, 1]], S.t[:, [1, 2]], S.t[:, [2, 0]]]), 1), axis=0)
    deg = np.bincount(E.ravel(), minlength=len(p)).astype(float)
    still = feet | (held(p) if held is not None else False)
    for _ in range(rounds):
        N = np.zeros_like(W)
        np.add.at(N, E[:, 0], W[E[:, 1]])
        np.add.at(N, E[:, 1], W[E[:, 0]])
        W = np.where(still[:, None], W, .5 * W + .5 * N / np.maximum(deg, 1)[:, None])
    if extra is not None:
        W = extra(p, W, at)
    jaw = np.zeros(len(p), bool)
    jaw[list(getattr(S, "lower", ()))] = True
    if S.jaw.any():
        inside = np.unique(S.t[S.jaw])
        t = sm(J["jaw"][2] - .01, J["jaw"][2] + .05, p[inside][:, 2])
        t = np.where(jaw[inside], 1.0, t * ~np.isin(inside, np.unique(S.t[~S.jaw])))
        W[inside] *= (1 - t)[:, None]
        W[inside, at["jaw"]] += t
    k = np.argsort(-W, 1)[:, :4]
    S.w = []
    for i in range(len(p)):
        w = {sk.names[j]: W[i, j] for j in k[i] if W[i, j] > .012}
        q = sum(w.values())
        S.w.append({b: x / q for b, x in w.items()})
    return S
