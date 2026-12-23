"""Polygon soup builder with per-corner colour, smoothing groups, bone weights and ray-cast AO."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import palette as P


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def euler(rx=0, ry=0, rz=0):
    return rot("y", ry) @ rot("x", rx) @ rot("z", rz)


def ring(c, rx, rz, n=12, p=2.0, phase=0.0, frame=None):
    """Superellipse ring in the XZ plane, CCW seen from +Y."""
    out = []
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        x = math.copysign(abs(ca) ** (2 / p), ca) * rx
        z = -math.copysign(abs(sa) ** (2 / p), sa) * rz
        out.append([x, 0, z])
    r = np.array(out)
    if frame is not None:
        r = r @ np.asarray(frame).T
    return r + np.asarray(c, float)


class Mesh:
    def __init__(self):
        self.v = []      # positions
        self.w = []      # bone weights: dict or None
        self.f = []      # (indices, [corner colours], [corner emission], smoothing group)
        self._sg = 0

    def sg(self):
        self._sg += 1
        return self._sg

    def add_v(self, pts, w=None):
        b = len(self.v)
        for i, p in enumerate(np.asarray(pts, float).reshape(-1, 3)):
            self.v.append(p.copy())
            self.w.append(w[i] if isinstance(w, list) else w)
        return b

    def add_f(self, idx, col, sg=0, em=0.0):
        n = len(idx)
        c = np.asarray(col, float)
        cs = [c] * n if c.ndim == 1 else [x for x in c]
        es = [em] * n if np.isscalar(em) else list(em)
        self.f.append((tuple(int(i) for i in idx), cs, es, sg))

    def merge(self, o, M=None, t=None, w="keep"):
        b = len(self.v)
        base = self._sg
        flip = M is not None and np.linalg.det(M) < 0
        for i, p in enumerate(o.v):
            q = p if M is None else np.asarray(M) @ p
            if t is not None:
                q = q + np.asarray(t, float)
            self.v.append(np.array(q))
            self.w.append(o.w[i] if isinstance(w, str) else w)
        for idx, cs, es, sg in o.f:
            idx = [i + b for i in idx]
            if flip:
                idx, cs, es = idx[::-1], cs[::-1], es[::-1]
            self.f.append((tuple(idx), list(cs), list(es), sg + base if sg else 0))
        self._sg += o._sg
        return self

    # ---- primitives -------------------------------------------------
    def loft(self, rings, cols, w=None, cap0=True, cap1=True, smooth=True, em=0.0, closed=True, capcol=None):
        """rings: list of (n,3). cols: one colour per ring (gradient) or one colour."""
        n = len(rings[0])
        cols = [np.asarray(cols)] * len(rings) if np.asarray(cols[0]).ndim == 0 else [np.asarray(c) for c in cols]
        ws = w if isinstance(w, list) else [w] * len(rings)
        ems = em if isinstance(em, list) else [em] * len(rings)
        sg = self.sg() if smooth else 0
        b = [self.add_v(r, ws[i]) for i, r in enumerate(rings)]
        m = n if closed else n - 1
        for i in range(len(rings) - 1):
            for j in range(m):
                k = (j + 1) % n
                self.add_f([b[i] + j, b[i] + k, b[i + 1] + k, b[i + 1] + j],
                           [cols[i], cols[i], cols[i + 1], cols[i + 1]], sg, [ems[i], ems[i], ems[i + 1], ems[i + 1]])
        if cap0:
            self.add_f([b[0] + j for j in range(n)][::-1], cols[0] if capcol is None else capcol, 0, ems[0])
        if cap1:
            self.add_f([b[-1] + j for j in range(n)], cols[-1] if capcol is None else capcol, 0, ems[-1])
        return b

    def band(self, r0, r1, c0, c1, w0=None, w1=None, sg=None):
        """Hard-edged colour band between two rings."""
        return self.loft([r0, r1], [c0, c1], [w0, w1], False, False)

    def box(self, c, s, col, M=None, taper=(1, 1), bevel=0.0, w=None, em=0.0, top=None, sm=False):
        """Box centred at c with size s. taper scales the top face. bevel chamfers the vertical+horizontal edges."""
        sx, sy, sz = [x / 2 for x in s]
        M = np.eye(3) if M is None else M
        col = np.asarray(col)
        if bevel <= 0:
            p = [[x * sx * (taper[0] if y > 0 else 1), y * sy, z * sz * (taper[1] if y > 0 else 1)]
                 for y in (-1, 1) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            b = self.add_v(np.array(p) @ M.T + np.asarray(c, float), w)
            for q in ((0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (1, 0, 4, 5), (2, 1, 5, 6), (0, 3, 7, 4)):
                cc = top if (top is not None and q == (7, 6, 5, 4)) else col
                self.add_f([b + i for i in q], cc, 0, em)
            return
        B = bevel
        rs = []
        for y, k in ((-sy, B), (-sy + B, 0), (sy - B, 0), (sy, B)):
            tx, tz = (taper if y > 0 else (1, 1))
            ex, ez = sx * tx - k, sz * tz - k
            bx, bz = min(B, ex * .6), min(B, ez * .6)
            r = [[ex - bx, y, ez], [ex, y, ez - bz], [ex, y, -ez + bz], [ex - bx, y, -ez],
                 [-ex + bx, y, -ez], [-ex, y, -ez + bz], [-ex, y, ez - bz], [-ex + bx, y, ez]]
            rs.append(np.array(r) @ M.T + np.asarray(c, float))
        tc = col if top is None else np.asarray(top)
        self.loft(rs, [col, col, col if top is None else P.mix(col, tc, .3), tc], w, smooth=sm, em=em)

    def tube(self, pts, radii, col, n=6, w=None, cap0=True, cap1=True, smooth=True, flat=1.0, em=0.0, phase=0.0,
             up=(0, 0, 1)):
        """Swept tube with parallel-ish frames. flat squashes along the frame's second axis."""
        pts = np.asarray(pts, float)
        rs = []
        up = np.asarray(up, float)
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            d /= np.linalg.norm(d) + 1e-9
            u = up - d * (up @ d)
            if np.linalg.norm(u) < 1e-3:
                u = np.array([1.0, 0, 0]) - d * d[0]
            u /= np.linalg.norm(u)
            s = np.cross(d, u)
            r = radii[i]
            r1, r2 = (r if isinstance(r, (tuple, list, np.ndarray)) else (r, r * flat))
            a = phase + np.arange(n) * 2 * math.pi / n
            rs.append(p + np.outer(np.cos(a) * r1, -s) + np.outer(np.sin(a) * r2, -u))
        # orientation: make winding outward
        c0 = rs[0].mean(0)
        nn = np.cross(rs[0][1] - rs[0][0], rs[0][2] - rs[0][1])
        if nn @ (pts[1] - pts[0]) < 0:
            rs = [r[::-1] for r in rs]
        return self.loft(rs, col, w, cap0, cap1, smooth, em)

    def blob(self, c, r, col, seg=8, rows=5, w=None, M=None, smooth=True, em=0.0, colf=None):
        """UV ellipsoid; r = (rx, ry, rz). colf(unit_normal) overrides the colour."""
        r = np.asarray(r, float) if not np.isscalar(r) else np.array([r] * 3, float)
        M = np.eye(3) if M is None else M
        sg = self.sg() if smooth else 0
        c = np.asarray(c, float)

        def put(u):
            return self.add_v([(M @ (np.asarray(u) * r)) + c], w)

        def cf(u):
            return np.asarray(col) if colf is None else colf(np.asarray(u))
        us = []
        for i in range(1, rows):
            t = math.pi * i / rows
            us.append([[math.sin(t) * math.cos(2 * math.pi * j / seg), math.cos(t),
                        -math.sin(t) * math.sin(2 * math.pi * j / seg)] for j in range(seg)])
        top, bot = put([0, 1, 0]), put([0, -1, 0])
        ids = [[put(u) for u in row] for row in us]
        for j in range(seg):
            k = (j + 1) % seg
            self.add_f([top, ids[0][j], ids[0][k]], [cf([0, 1, 0]), cf(us[0][j]), cf(us[0][k])], sg, em)
            self.add_f([bot, ids[-1][k], ids[-1][j]], [cf([0, -1, 0]), cf(us[-1][k]), cf(us[-1][j])], sg, em)
            for i in range(len(ids) - 1):
                self.add_f([ids[i][j], ids[i + 1][j], ids[i + 1][k], ids[i][k]],
                           [cf(us[i][j]), cf(us[i + 1][j]), cf(us[i + 1][k]), cf(us[i][k])], sg, em)

    # ---- editing ----------------------------------------------------
    def map(self, fn):
        self.v = [np.asarray(fn(p), float) for p in self.v]
        return self

    def tris(self):
        return sum(len(f[0]) - 2 for f in self.f)

    def set_weights(self, fn):
        self.w = [fn(p) if w is None else w for p, w in zip(self.v, self.w)]

    # ---- bake -------------------------------------------------------
    def bake(self, ao=True, dist=0.6, rays=40, strength=0.85, tint=P.SHADOW, ground=None, occ=None, bias=0.004,
             colour=None, split_deg=None, floor=0.0):
        """Returns pos, nrm, rgba, tri indices, weights (deduplicated)."""
        V = np.array(self.v)
        F = self.f
        fn = []
        for idx, *_ in F:
            p = V[list(idx)]
            n = np.zeros(3)
            for i in range(1, len(p) - 1):
                n += np.cross(p[i] - p[0], p[i + 1] - p[0])
            fn.append(n)
        acc = {}
        key = [tuple(np.round(p, 5)) for p in V]
        for (idx, _, _, sg), n in zip(F, fn):
            if sg:
                for i in set(idx):
                    acc.setdefault((key[i], sg), []).append(n)
        cos_lim = None if split_deg is None else math.cos(math.radians(split_deg))
        tree = None
        if ao:
            vv = [Vector(p) for p in V]
            ff = [f[0] for f in F]
            if ground is not None:
                b = len(vv)
                vv += [Vector((-40, ground, -40)), Vector((-40, ground, 40)), Vector((40, ground, 40)), Vector((40, ground, -40))]
                ff = ff + [(b, b + 1, b + 2, b + 3)]
            if occ is not None:
                b = len(vv)
                vv += [Vector(p) for p in occ.v]
                ff = ff + [tuple(i + b for i in f[0]) for f in occ.f]
            tree = BVHTree.FromPolygons(vv, ff)
            k = np.arange(rays) + 0.5
            ph = k * math.pi * (3 - math.sqrt(5))
            zz = np.sqrt(1 - k / rays)
            rr = np.sqrt(k / rays)
            hemi = np.stack([rr * np.cos(ph), rr * np.sin(ph), zz], 1)
        cache = {}

        def occl(p, n):
            kk = (tuple(np.round(p, 4)), tuple(np.round(n, 2)))
            if kk in cache:
                return cache[kk]
            a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.8 else np.array([0, 1.0, 0])
            t = np.cross(a, n)
            t /= np.linalg.norm(t)
            b = np.cross(n, t)
            o = Vector(p + n * max(bias, 0.012 * dist))
            h = 0.0
            for d in hemi:
                q = t * d[0] + b * d[1] + n * d[2]
                hit = tree.ray_cast(o, Vector(q), dist)
                if hit[0] is not None:
                    h += 1.0 - 0.6 * hit[3] / dist
            cache[kk] = max(0.0, 1.0 - h / rays)
            return cache[kk]

        out, rows, tri = {}, [], []
        for fi, (idx, cs, es, sg) in enumerate(F):
            nf = fn[fi] / (np.linalg.norm(fn[fi]) + 1e-12)
            c_ids = []
            for i, c, e in zip(idx, cs, es):
                if sg:
                    ns = acc[(key[i], sg)]
                    if cos_lim is not None:
                        ns = [m for m in ns if (m @ nf) / (np.linalg.norm(m) + 1e-12) > cos_lim]
                    n = np.sum(ns, 0) if len(ns) else nf
                    ln = np.linalg.norm(n)
                    n = n / ln if ln > 1e-9 else nf
                else:
                    n = nf
                c = np.asarray(c, float)
                if colour is not None:
                    c = colour(V[i], n, c)
                if ao:
                    a = 1.0 - strength * (1.0 - occl(V[i], n)) if e < 0.95 else 1.0
                    a = max(a, floor)
                    c = c * P.mix(P.mix(np.ones(3) * a, tint / tint.max(), 0.55 * (1 - a)) if a < 1 else np.ones(3), 1.0, 0.0) * (a if a < 1 else 1.0) ** 0.35
                rgba = np.clip(np.append(c, 1.0 - e), 0, 1)
                k = (key[i], tuple(np.round(n, 3)), tuple(np.round(rgba * 255).astype(int)), id(self.w[i]) if self.w[i] else 0)
                if k not in out:
                    out[k] = len(rows)
                    rows.append((V[i], n, rgba, self.w[i]))
                c_ids.append(out[k])
            for a, b in triangulate(V[list(idx)], nf):
                t = (c_ids[a[0]], c_ids[a[1]], c_ids[b])
                if len(set(t)) == 3:
                    tri.append(t)
        return (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]), np.array([r[2] for r in rows]),
                np.array(tri), [r[3] for r in rows])


def triangulate(p, n):
    """Fan for tris/convex polygons; ear clipping when the polygon is concave."""
    k = len(p)
    if k == 3:
        return [((0, 1), 2)]
    if k == 4:
        # shorter diagonal
        if np.linalg.norm(p[0] - p[2]) <= np.linalg.norm(p[1] - p[3]) + 1e-6:
            return [((0, 1), 2), ((0, 2), 3)]
        return [((0, 1), 3), ((1, 2), 3)]
    ids = list(range(k))
    out = []
    guard = 0
    while len(ids) > 3 and guard < 999:
        guard += 1
        best = None
        for i in range(len(ids)):
            a, b, c = ids[i - 1], ids[i], ids[(i + 1) % len(ids)]
            cr = np.cross(p[b] - p[a], p[c] - p[b]) @ n
            if cr <= 1e-12:
                continue
            ok = True
            for q in ids:
                if q in (a, b, c):
                    continue
                if all(np.cross(p[y] - p[x], p[q] - p[x]) @ n >= -1e-12 for x, y in ((a, b), (b, c), (c, a))):
                    ok = False
                    break
            if ok:
                L = np.linalg.norm(p[c] - p[a])
                if best is None or L < best[0]:
                    best = (L, i, a, b, c)
        if best is None:
            break
        out.append(((best[2], best[3]), best[4]))
        ids.pop(best[1])
    for i in range(1, len(ids) - 1):
        out.append(((ids[0], ids[i]), ids[i + 1]))
    return out


def save_single(path, name, mesh, gen, unlit=False, double=False, **bake):
    from .glb import Glb
    g = Glb(gen)
    p, n, c, t, _ = mesh.bake(**bake)
    m = g.mesh(name, p, n, c, t, g.material("vertex_paint" if not unlit else "vertex_unlit", unlit=unlit, double=double))
    g.node(name, mesh=m)
    g.save(path)
    return len(t)


def convex(points):
    """The convex hull of a handful of points: (corners, faces), each flat side one polygon, seen from outside counter-clockwise."""
    v = np.unique(np.round(np.asarray(points, float), 5), axis=0)
    n, mid, sides = len(v), v.mean(0), {}
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                c = np.cross(v[j] - v[i], v[k] - v[i])
                L = np.linalg.norm(c)
                if L < 1e-7:
                    continue
                c /= L
                d = (v - v[i]) @ c
                if d.max() > 1e-4 and d.min() < -1e-4:
                    continue
                if (mid - v[i]) @ c > 0:
                    c, d = -c, -d
                sides.setdefault(tuple(np.flatnonzero(np.abs(d) <= 1e-4)), c)
    faces = []
    for on, c in sorted(sides.items()):
        o = v[list(on)].mean(0)
        x = v[on[0]] - o
        x /= np.linalg.norm(x)
        y = np.cross(c, x)
        a = sorted(on, key=lambda q: math.atan2((v[q] - o) @ y, (v[q] - o) @ x))
        faces.append(tuple(a))
    used = sorted({q for f in faces for q in f})
    at = {q: i for i, q in enumerate(used)}
    return v[used], [tuple(at[q] for q in f) for f in faces]


def add_hulls(g, prefix, hulls, suffix="-convcolonly"):
    """hulls: list of (corners, faces) as convex() gives them."""
    for i, (v, fs) in enumerate(hulls):
        t = [(f[0], f[k], f[k + 1]) for f in fs for k in range(1, len(f) - 1)]
        n = v - v.mean(0)          # never drawn, so its corners can be shared: a third of the size
        g.node("%s%02d%s" % (prefix, i, suffix), mesh=g.mesh("%s%02d" % (prefix, i), v, n / np.linalg.norm(n, axis=1)[:, None], None, t, None))


def add_box_colliders(g, prefix, boxes, suffix="-convcolonly"):
    """boxes: list of (centre, size, 3x3 rotation or None)"""
    for i, (c, s, M) in enumerate(boxes):
        b = Mesh()
        b.box(c, s, P.SNOW, M)
        p, n, col, t, _ = b.bake(ao=False)
        g.node("%s%02d%s" % (prefix, i, suffix), mesh=g.mesh("%s%02d" % (prefix, i), p, n, None, t, None))
