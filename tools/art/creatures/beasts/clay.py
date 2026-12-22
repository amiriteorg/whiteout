"""Clay: bodies are modelled as muscles (ellipsoids and tapered limbs) melted together in a distance field, cut into a surface and
reduced to a few hundred facets. One continuous skin, so nothing gapes when it moves, and skin weights follow from the muscles."""
import numpy as np
import bpy
from chars import xf
from chars.sculpt import nw


class Part:
    """w: bone dict, or (dict at a, dict at b) for a limb, or f(points) -> list of dicts."""

    def __init__(self, w, k, cut):
        self.w, self.k, self.cut = w, k, cut

    def weights(self, P):
        if callable(self.w):
            return self.w(P)
        if isinstance(self.w, tuple):
            t = self.param(P)
            return [mixw(self.w[0], self.w[1], x) for x in t]
        return [self.w] * len(P)

    def param(self, P):
        return np.zeros(len(P))


def mixw(a, b, t):
    return nw(*[(k, v * (1 - t)) for k, v in a.items()], *[(k, v * t) for k, v in b.items()])


class Egg(Part):
    def __init__(self, c, r, w, k=.05, M=None, cut=False, pw=2.0):
        super().__init__(w, k, cut)
        self.c, self.r, self.M, self.pw = np.array(c, float), np.array(r, float), np.eye(3) if M is None else np.asarray(M, float), pw

    def d(self, P):
        q = (P - self.c) @ self.M / self.r
        if self.pw == 2.0:
            l = np.linalg.norm(q, axis=1)
            g = np.linalg.norm(q / self.r, axis=1)
            return (l - 1) * l / np.maximum(g, 1e-9)
        l = np.sum(np.abs(q) ** self.pw, 1) ** (1 / self.pw)
        return (l - 1) * self.r.min()

    def box(self):
        e = np.abs(self.M) @ self.r
        return self.c - e, self.c + e


class Limb(Part):
    """Tapered limb a -> b. ra, rb: (side, fore) radii. `fore` is the direction of the second radius."""

    def __init__(self, a, b, ra, rb, w, k=.03, fore=(0, 0, 1), cut=False):
        super().__init__(w, k, cut)
        self.a, self.b = np.array(a, float), np.array(b, float)
        self.ra, self.rb = [np.array(r if np.ndim(r) else (r, r), float) for r in (ra, rb)]
        d = self.b - self.a
        self.L = np.linalg.norm(d)
        self.u = d / self.L
        f = np.array(fore, float)
        self.f = xf.unit(f - self.u * (f @ self.u))
        self.s = np.cross(self.u, self.f)

    def param(self, P):
        return np.clip((P - self.a) @ self.u / self.L, 0, 1)

    def d(self, P):
        q = P - self.a
        t = q @ self.u
        c = np.clip(t / self.L, 0, 1)
        r = self.ra + (self.rb - self.ra) * c[:, None]
        e = t - c * self.L
        m = r.mean(1)
        l = np.sqrt((q @ self.s / r[:, 0]) ** 2 + (q @ self.f / r[:, 1]) ** 2 + (e / m) ** 2)
        return (l - 1) * r.min(1)

    def box(self):
        m = max(self.ra.max(), self.rb.max())
        return np.minimum(self.a, self.b) - m, np.maximum(self.a, self.b) + m


class Clay:
    def __init__(self, soft=.05):
        self.p, self.soft = [], soft

    def egg(self, c, r, w, k=.05, M=None, both=False, **o):
        self.p.append(Egg(c, r, w, k, M, **o))
        if both:
            self.p.append(Egg(np.array(c) * [-1, 1, 1], r, other(w), k, None if M is None else np.diag([-1, 1, 1]) @ M @ np.diag([-1, 1, 1]), **o))
        return self

    def limb(self, a, b, ra, rb, w, k=.03, both=False, **o):
        self.p.append(Limb(a, b, ra, rb, w, k, **o))
        if both:
            m = np.array([-1, 1, 1])
            self.p.append(Limb(np.array(a) * m, np.array(b) * m, ra, rb, other(w), k, **o))
        return self

    def d(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        out = None
        for q in self.p:
            e = q.d(P)
            if out is None:
                out = e
            elif q.cut:
                h = np.maximum(q.k - np.abs(out + e), 0) / q.k
                out = np.maximum(out, -e) + h * h * q.k / 4
            else:
                h = np.maximum(q.k - np.abs(out - e), 0) / q.k
                out = np.minimum(out, e) - h * h * q.k / 4
        return out

    def grad(self, P, h=1e-3):
        P = np.atleast_2d(np.asarray(P, float))
        return xf.unit(np.stack([self.d(P + e) - self.d(P - e) for e in np.eye(3) * h], 1))

    def onto(self, p, it=12):
        """Nearest-ish surface point and its normal."""
        p = np.atleast_2d(np.asarray(p, float)).copy()
        for _ in range(it):
            p -= self.grad(p) * self.d(p)[:, None] * .8
        return p, self.grad(p)

    def cast(self, o, r, far=4.0):
        """First hit along a ray, by marching from outside."""
        o, r = np.asarray(o, float), xf.unit(np.asarray(r, float))
        t = 0.0
        for _ in range(200):
            d = float(self.d(o + r * t)[0])
            if d < 1e-4 or t > far:
                break
            t += max(d * .7, 1e-4)
        p = o + r * t
        if t > far or abs(float(self.d(p)[0])) > 1e-2:             # missed: take the nearest point instead
            k = np.argmin(self.d(o + r * np.linspace(0, far, 60)[:, None]))
            q, n = self.onto(o + r * far * k / 59, 40)
            return q[0], n[0]
        return p, self.grad(p)[0]

    def weights(self, P, soft=None):
        P = np.atleast_2d(np.asarray(P, float))
        s = soft or self.soft
        q = [x for x in self.p if not x.cut]
        D = np.stack([x.d(P) for x in q])
        W = np.exp(-np.minimum((D - D.min(0)) / s, 30))
        W[W < .02] = 0
        ws = [x.weights(P) for x in q]
        return [nw(*[(b, W[i, j] * v) for i in range(len(q)) if W[i, j] > 0 for b, v in ws[i][j].items()]) for j in range(len(P))]

    def skin(self, tris, res, sym=True, planar=0.0):
        """-> vertices, triangles of the reduced surface."""
        lo = np.min([q.box()[0] for q in self.p if not q.cut], 0) - 3 * res
        hi = np.max([q.box()[1] for q in self.p if not q.cut], 0) + 3 * res
        if sym:
            hx = np.ceil(max(hi[0], -lo[0]) / res) * res
            lo[0], hi[0] = -hx, hx
        ax = [np.arange(int(np.ceil((hi[i] - lo[i]) / res)) + 1) * res + lo[i] for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
        sh = G.shape[:3]
        D = np.concatenate([self.d(b) for b in np.array_split(G.reshape(-1, 3), 40)]).reshape(sh)
        v, q = nets(D, lo, res)
        return reduce(v, q, tris, sym, planar)


def other(w):
    f = lambda d: {(b[:-2] + "_r" if b.endswith("_l") else b.replace("_l_", "_r_")): v for b, v in d.items()}
    if isinstance(w, tuple):
        return (f(w[0]), f(w[1]))
    if callable(w):
        return lambda P: [f(d) for d in w(P * [-1, 1, 1])]
    return f(w)


def nets(D, lo, res):
    """Naive surface nets."""
    s = D < 0
    n = np.array(D.shape) - 1
    acc, cnt = np.zeros(tuple(n) + (3,)), np.zeros(tuple(n))
    cor = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    sl = lambda c: tuple(slice(c[i], c[i] + n[i]) for i in range(3))
    for a in cor:
        for i in range(3):
            if a[i]:
                continue
            b = list(a)
            b[i] = 1
            da, db = D[sl(a)], D[sl(b)]
            m = (da < 0) != (db < 0)
            t = np.where(m, da / np.where(m, da - db, 1), 0)
            p = np.array(a, float) + np.eye(3)[i] * t[..., None]
            acc += p * m[..., None]
            cnt += m
    on = cnt > 0
    idx = np.full(tuple(n), -1)
    idx[on] = np.arange(on.sum())
    v = (acc[on] / cnt[on][:, None] + np.argwhere(on)) * res + lo
    F = []
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[i], b[i] = slice(0, -1), slice(1, None)
        ch = s[tuple(a)] != s[tuple(b)]
        e = np.argwhere(ch)
        e = e[(e[:, j] > 0) & (e[:, k] > 0) & (e[:, j] < n[j]) & (e[:, k] < n[k])]
        ins = s[tuple(e.T)]
        o = lambda dj, dk: idx[tuple((e - np.eye(3, dtype=int)[j] * dj - np.eye(3, dtype=int)[k] * dk).T)]
        q = np.stack([o(1, 1), o(0, 1), o(0, 0), o(1, 0)], 1)
        q[~ins] = q[~ins][:, ::-1]
        F.append(q)
    return v, np.concatenate(F)


def reduce(v, faces, tris, sym=True, planar=0.0):
    me = bpy.data.meshes.new("clay")
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in f) for f in faces])
    ob = bpy.data.objects.new("clay", me)
    bpy.context.scene.collection.objects.link(ob)
    n = sum(len(f) - 2 for f in faces)
    if planar:
        m = ob.modifiers.new("p", "DECIMATE")
        m.decimate_type, m.angle_limit = "DISSOLVE", np.radians(planar)
        m2 = ob.modifiers.new("t", "TRIANGULATE")
    m = ob.modifiers.new("d", "DECIMATE")
    m.decimate_type = "COLLAPSE"
    if planar:
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        n = max(len(p.vertices) - 2 for p in ev.data.polygons) and sum(len(p.vertices) - 2 for p in ev.data.polygons)
    m.ratio = min(1.0, tris / n)
    m.use_collapse_triangulate = True
    m.use_symmetry, m.symmetry_axis = sym, "X"
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mm = ev.to_mesh()
    V = np.array([p.co for p in mm.vertices], float)
    T = [tuple(p.vertices) for p in mm.polygons]
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    if sym:
        V[np.abs(V[:, 0]) < 1e-3, 0] = 0
    return V, T
