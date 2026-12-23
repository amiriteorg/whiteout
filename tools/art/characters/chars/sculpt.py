"""Faceted sculpting kit on top of wo.mesh.Mesh: planes, cloth sheets with thickness, straps and motifs that lie on a surface,
hair clumps, fur. Everything is flat shaded; each facet gets a small hand-painted value shift."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wo.mesh import Mesh, triangulate
from wo import palette as P
from soften import rounded
from . import xf

mix = P.mix
lin = P.lin


GAIN = 0.96          # overall painted value


def rnd(seed):
    return np.random.RandomState(seed & 0x7FFFFFFF)


def dk(c, t=.25):
    """Shadow side of a colour: darker and a touch cooler."""
    return mix(np.asarray(c) * (1 - t), P.SHADOW * .5 * float(np.mean(c)) / .15 * .3, t * .25)


def lt(c, t=.2):
    """Lit side: dark cloth is raised in proportion, only light cloth moves towards the sun colour."""
    c = np.asarray(c, float)
    return mix(c * (1 + 1.3 * t), P.WINTER_SUN, t * min(1.0, 1.6 * float(np.mean(c))))


def nw(*kv):
    """Weight dict from pairs, normalised, at most four."""
    d = {}
    for b, w in kv:
        if w > 1e-4:
            d[b] = d.get(b, 0) + float(w)
    it = sorted(d.items(), key=lambda a: -a[1])[:4]
    s = sum(w for _, w in it)
    return {b: w / s for b, w in it}


def wmix(a, b, t):
    return nw(*[(k, v * (1 - t)) for k, v in a.items()], *[(k, v * t) for k, v in b.items()])


def oval(y, rx, zf, zb, n=10, cx=0.0, cz=0.0, ph=0.0, pw=2.3):
    """Ring in plan, different depth front and back. Starts at the front, goes to the model's left (+X)."""
    a = (np.arange(n) + ph) * 2 * math.pi / n
    s, c = np.sin(a), np.cos(a)
    x = np.sign(s) * np.abs(s) ** (2 / pw) * rx
    z = np.sign(c) * np.abs(c) ** (2 / pw) * np.where(c > 0, zf, zb)
    return np.stack([x + cx, np.full(n, float(y)), z + cz], 1)


class Sculpt(Mesh):
    def weigh(self, start, w):
        for i in range(start, len(self.v)):
            self.w[i] = w(self.v[i]) if callable(w) else w

    def mark(self):
        return len(self.v)

    # ---- surfaces
    def shell(self, rings, col, w=None, cap0=False, cap1=False, capcol=None, flip=False):
        """Closed loft. col: colour, list per band, or f(band, side). w: dict, list per ring, or f(point)."""
        n = len(rings[0])
        b = []
        for i, r in enumerate(rings):
            wi = w[i] if isinstance(w, list) else None
            b.append(self.add_v(r, wi))
        if w is not None and not isinstance(w, list):
            self.weigh(b[0], w)

        def cc(i, j):
            if callable(col):
                return col(i, j)
            return col[i] if isinstance(col, list) else col
        # winding: by the signed volume of all bands about the overall centre
        ctr = np.mean([np.mean(r, 0) for r in rings], 0)
        s = 0.0
        for r0, r1 in zip(rings[:-1], rings[1:]):
            for j in range(n):
                k = (j + 1) % n
                p = [r0[j] - ctr, r0[k] - ctr, r1[k] - ctr, r1[j] - ctr]
                s += p[0] @ np.cross(p[1], p[2]) + p[0] @ np.cross(p[2], p[3])
        out = (s > 0) != flip
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n
                f = [b[i] + j, b[i] + k, b[i + 1] + k, b[i + 1] + j]
                self.add_f(f if out else f[::-1], cc(i, j))
        for on, r, last in ((cap0, 0, False), (cap1, len(rings) - 1, True)):
            if on:
                f = [b[r] + j for j in range(n)]
                if out != last:
                    f = f[::-1]
                self.add_f(f, capcol if capcol is not None else cc(max(0, r - (1 if last else 0)), 0))
        return b

    def sheet(self, grid, col, thick=.010, inner=None, closed=False, ref=None, w=None, top=False, edge=None):
        """Cloth panel with thickness. grid (rows, cols, 3) from top to bottom. col: colour or f(row, colm)."""
        g = np.asarray(grid, float)
        R, C, _ = g.shape
        m = C if closed else C - 1
        ref = np.array([0, g[..., 1].mean(), 0]) if ref is None else np.asarray(ref, float)
        N = np.zeros_like(g)
        tot = 0.0
        for i in range(R - 1):
            for j in range(m):
                k = (j + 1) % C
                a, b_, c, d = g[i, j], g[i, k], g[i + 1, k], g[i + 1, j]
                n = np.cross(c - a, d - b_)
                ctr = (a + b_ + c + d) / 4
                o = ctr - ref
                if len(ref.shape) and ref.shape == (3,):
                    o = np.array([o[0], o[1] * .2, o[2]])
                tot += n @ o
                for q in ((i, j), (i, k), (i + 1, k), (i + 1, j)):
                    N[q] += n
        flip = tot < 0
        if flip:
            N = -N
        N = xf.unit(N)
        inn = g - N * thick
        s0 = self.mark()
        A = self.add_v(g.reshape(-1, 3))
        B = self.add_v(inn.reshape(-1, 3))
        ix = lambda b, i, j: b + i * C + (j % C)
        cf = col if callable(col) else (lambda i, j: col)
        ic = inner if inner is not None else None

        def add(f, c, fl):
            self.add_f(f[::-1] if fl else f, c)
        for i in range(R - 1):
            for j in range(m):
                c = cf(i, j)
                f = [ix(A, i, j), ix(A, i, j + 1), ix(A, i + 1, j + 1), ix(A, i + 1, j)]
                add(f, c, flip)
                f = [ix(B, i, j), ix(B, i, j + 1), ix(B, i + 1, j + 1), ix(B, i + 1, j)]
                add(f, ic if ic is not None else dk(c, .3), not flip)
        ec = lambda i, j: edge if edge is not None else lt(cf(i, j), .10)
        for j in range(m):
            f = [ix(A, R - 1, j), ix(A, R - 1, j + 1), ix(B, R - 1, j + 1), ix(B, R - 1, j)]
            add(f, ec(R - 2, j), flip)
            if top:
                f = [ix(A, 0, j), ix(A, 0, j + 1), ix(B, 0, j + 1), ix(B, 0, j)]
                add(f, ec(0, j), not flip)
        if not closed:
            for i in range(R - 1):
                f = [ix(A, i, 0), ix(A, i + 1, 0), ix(B, i + 1, 0), ix(B, i, 0)]
                add(f, ec(i, 0), flip)
                f = [ix(A, i, C - 1), ix(A, i + 1, C - 1), ix(B, i + 1, C - 1), ix(B, i, C - 1)]
                add(f, ec(i, C - 2), not flip)
        if w is not None:
            self.weigh(s0, w)
        return s0

    def prism(self, pts, axis_out, th, col, w=None, side=None):
        """Flat polygon with thickness along axis_out (points given on the back face)."""
        p = np.asarray(pts, float)
        o = np.asarray(axis_out, float)
        s0 = self.mark()
        a = self.add_v(p + o * th)
        b = self.add_v(p)
        n = len(p)
        nn = np.zeros(3)
        for i in range(1, n - 1):
            nn += np.cross(p[i] - p[0], p[i + 1] - p[0])
        fl = nn @ o < 0
        f = [a + i for i in range(n)]
        self.add_f(f[::-1] if fl else f, col)
        f = [b + i for i in range(n)][::-1]
        self.add_f(f[::-1] if fl else f, dk(col, .2))
        for i in range(n):
            k = (i + 1) % n
            f = [a + i, b + i, b + k, a + k]
            self.add_f(f[::-1] if fl else f, side if side is not None else dk(col, .12))
        if w is not None:
            self.weigh(s0, w)

    def clump(self, pts, wid, th, out, col, w=None, back=True, tip=True, col2=None):
        """Tapered lock: three-sided, with a ridge facing `out`, ending in a point."""
        p = np.asarray(pts, float)
        out = np.asarray(out, float)
        s0 = self.mark()
        ids = []
        n = len(p)
        for i in range(n - 1 if tip else n):
            t = xf.unit(p[min(i + 1, n - 1)] - p[max(i - 1, 0)])
            o = out if out.ndim == 1 else out[i]
            o = xf.unit(o - t * (o @ t))
            s = np.cross(t, o)
            wi = wid[i] / 2
            ids.append(self.add_v([p[i] - s * wi, p[i] + o * th[i], p[i] + s * wi, p[i] - o * th[i] * .35]))
        c2 = dk(col, .14) if col2 is None else col2
        k = 4 if back else 3
        for i in range(len(ids) - 1):
            for j in range(k if back else 2):
                a, b = ids[i] + j, ids[i] + (j + 1) % 4
                c, d = ids[i + 1] + (j + 1) % 4, ids[i + 1] + j
                self.add_f([a, d, c, b], col if j == 0 else (c2 if j == 1 else dk(col, .35)))
        if tip:
            e = self.add_v([p[-1]])
            for j in range(k if back else 2):
                self.add_f([ids[-1] + j, e, ids[-1] + (j + 1) % 4], col if j == 0 else (c2 if j == 1 else dk(col, .35)))
        else:
            self.add_f([ids[-1] + j for j in range(4)], col)
        self.add_f([ids[0] + j for j in range(4)][::-1], col)
        # fix winding so faces look away from the lock's axis
        self._outward(s0)
        if w is not None:
            self.weigh(s0, w)

    def _outward(self, s0, f0=None):
        """Orient the closed convex-ish piece made of vertices >= s0 outward (by signed volume)."""
        fs = [i for i, f in enumerate(self.f) if min(f[0]) >= s0]
        V = 0.0
        c = np.mean(self.v[s0:], 0)
        for i in fs:
            q = [self.v[k] - c for k in self.f[i][0]]
            for k in range(1, len(q) - 1):
                V += q[0] @ np.cross(q[k], q[k + 1])
        if V < 0:
            for i in fs:
                a, b, d, e = self.f[i]
                self.f[i] = (a[::-1], b[::-1], d[::-1], e)

    def block(self, c, s, col, M=None, bevel=.0, taper=(1, 1), w=None, top=None):
        s0 = self.mark()
        self.box(c, s, col, M, taper, bevel, None, top=top)
        self._outward(s0)
        if w is not None:
            self.weigh(s0, w)

    def pole(self, pts, radii, col, n=6, w=None, cap0=True, cap1=True, flat=1.0, up=(0, 0, 1), phase=.5):
        s0 = self.mark()
        self.tube(pts, radii, col, n, None, cap0, cap1, False, flat, phase=phase * 2 * math.pi / n, up=up)
        self._outward(s0)
        if w is not None:
            if isinstance(w, list):
                for i in range(len(pts)):
                    for j in range(n):
                        self.w[s0 + i * n + j] = w[i]
            else:
                self.weigh(s0, w)
        return s0

    def torus(self, c, rx, rz, r, col, n=10, m=5, M=None, w=None, squash=1.0, seed=0, jit=.0):
        """Chunky cloth ring around a vertical axis. r: radius or f(j)."""
        rg = rnd(seed)
        rows = []
        M = np.eye(3) if M is None else M
        for j in range(n):
            a = 2 * math.pi * j / n
            d = np.array([math.sin(a), 0, math.cos(a)])
            base = np.array([math.sin(a) * rx, 0, math.cos(a) * rz])
            rr = r(j) if callable(r) else r
            ring = []
            for k in range(m):
                b = 2 * math.pi * (k + .5) / m
                ring.append(base + d * math.cos(b) * rr + np.array([0, math.sin(b) * rr * squash, 0]) + rg.uniform(-jit, jit, 3))
            rows.append(np.array(ring) @ np.asarray(M).T + np.asarray(c, float))
        s0 = self.mark()
        ids = [self.add_v(r_) for r_ in rows]
        cf = col if callable(col) else (lambda j, k: col)
        for j in range(n):
            q = (j + 1) % n
            for k in range(m):
                l = (k + 1) % m
                self.add_f([ids[j] + k, ids[q] + k, ids[q] + l, ids[j] + l], cf(j, k))
        self._outward(s0)
        if w is not None:
            self.weigh(s0, w)

    def add(self, o, M=None, t=None, w=None):
        """Merge another Sculpt, optionally transformed and re-weighted."""
        s0 = self.mark()
        self.merge(o, M, t)
        if w is not None:
            self.weigh(s0, w)
        return self

    # ---- shade
    over = None         # facets that throw shade besides its own, over the same corners
    people = False      # people take the finer bake below; everything else keeps the shared one
    soft = False        # third generation: no colour of its own for any facet, shade that runs on over the edges, corners shared wherever they agree

    def bake(self, **k):
        if not self.people:
            return super().bake(**k)
        return self._bake()

    def _bake(self, near=.055, far=.26, rays=56):
        """Two scales of baked shade: a tight one that draws the lines under collars, cuffs, belts and hems, and a wide one that sinks what lies under
        something big. Painted marks (em > 0) shade nothing. Low planes that look down take a warm bounce."""
        p, n, c, tri, w = super().bake(ao=False)
        if self.soft:
            n = rounded(p, tri.reshape(-1))
        V = [Vector(v) for v in self.v]
        tree = BVHTree.FromPolygons(V, [f[0] for f in (self.over or self.f) if not f[2][0] > 0])
        k = np.arange(rays) + .5
        ph, zz, rr = k * math.pi * (3 - math.sqrt(5)), np.sqrt(1 - k / rays), np.sqrt(k / rays)
        hemi = np.stack([rr * np.cos(ph), rr * np.sin(ph), zz], 1)
        cache = {}
        top = max(v[1] for v in self.v)
        ctr = np.zeros_like(p)
        cnt = np.zeros(len(p))
        for t in tri:                   # rays start a little inside the facet, so an edge shared with a neighbour does not go black
            m = p[t].mean(0)
            ctr[t] += m
            cnt[t] += 1
        ctr /= np.maximum(cnt, 1)[:, None]
        if self.soft:                   # one place, one shade
            at = {}
            for i in range(len(p)):
                at.setdefault((tuple(np.round(p[i], 4)), tuple(np.round(n[i], 1))), []).append(i)
            for ii in at.values():
                ctr[ii] = ctr[ii].mean(0)
        for i in range(len(p)):
            kk = (tuple(np.round(p[i], 4)), tuple(np.round(n[i], 2)), tuple(np.round(ctr[i], 3)))
            if kk not in cache:
                a = np.array([1.0, 0, 0]) if abs(n[i][0]) < .8 else np.array([0, 1.0, 0])
                t = xf.unit(np.cross(a, n[i]))
                b = np.cross(n[i], t)
                q = p[i] + (ctr[i] - p[i]) * .12
                o = Vector(q + n[i] * .003)
                hn = hf = 0.0
                for d in hemi:
                    h = tree.ray_cast(o, Vector(t * d[0] + b * d[1] + n[i] * d[2]), far)
                    if h[0] is not None:
                        hf += 1 - .7 * h[3] / far
                        if h[3] < near:
                            hn += 1 - .6 * h[3] / near
                cache[kk] = (hn / rays, hf / rays)
            hn, hf = cache[kk]
            if c[i, 3] < .9995:             # a painted mark on a face, or a lamp
                hn, hf = 0, hf * (.35 if c[i, 3] > .99 else 0)
            if self.soft and set(w[i] or ()) == {"head"}:      # a face keeps its colour: shade from collar and hat only breathes on it
                hn, hf = hn * .45, hf * .55
            a = max(.30, 1 - .55 * min(1, hf * 1.05) - .34 * min(1, hn * 1.15))
            lo = max(0, 1 - p[i][1] / top * 1.6) * (.5 - .5 * n[i][1])
            tint = mix(np.array([.86, .90, 1.08]), np.ones(3), min(1, (a - .30) / .55)) * mix(np.ones(3), np.array([1.10, 1.02, .92]), lo)
            c[i, :3] = np.clip(c[i, :3] * a * tint, 0, 1)
        return self._weld(p, n, c, tri, w) if self.soft else (p, n, c, tri, w)

    @staticmethod
    def _weld(p, n, c, tri, w):
        """Corners that agree in place, normal, colour and weights are one vertex."""
        seen, at, keep = {}, np.zeros(len(p), int), []
        for i in range(len(p)):
            k = (tuple(np.round(p[i], 5)), tuple(np.round(n[i], 2)), tuple(np.round(c[i] * 255).astype(int)), tuple(sorted((b, round(x, 3)) for b, x in w[i].items())) if w[i] else 0)
            if k not in seen:
                seen[k] = len(keep)
                keep.append(i)
            at[i] = seen[k]
        tri = at[tri]
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        return p[keep], n[keep], c[keep], tri, [w[i] for i in keep]

    # ---- finish
    def split(self):
        """Cut bent quads into triangles along the better diagonal, once, so later parts can rely on the real facets."""
        V = np.array(self.v)
        nf = []
        for idx, cs, es, sg in self.f:
            idx, cs, es = list(idx), list(cs), list(es)
            # drop repeated corners
            keep = [i for i in range(len(idx)) if np.linalg.norm(V[idx[i]] - V[idx[i - 1]]) > 1e-6]
            idx, cs, es = [idx[i] for i in keep], [cs[i] for i in keep], [es[i] for i in keep]
            if len(idx) < 3:
                continue
            if len(idx) == 4 and not sg:
                p = V[idx]
                n1, n2 = np.cross(p[1] - p[0], p[2] - p[0]), np.cross(p[2] - p[0], p[3] - p[0])
                l1, l2 = np.linalg.norm(n1), np.linalg.norm(n2)
                if l1 < 1e-10 or l2 < 1e-10 or (n1 @ n2) / (l1 * l2) < .9985:
                    m1, m2 = np.cross(p[1] - p[0], p[3] - p[0]), np.cross(p[2] - p[1], p[3] - p[1])
                    ok02 = l1 > 1e-10 and l2 > 1e-10 and n1 @ n2 > 0
                    ok13 = m1 @ m2 > 0
                    d02, d13 = np.linalg.norm(p[0] - p[2]), np.linalg.norm(p[1] - p[3])
                    use02 = ok02 and (not ok13 or d02 <= d13)
                    ts = ((0, 1, 2), (0, 2, 3)) if use02 else ((0, 1, 3), (1, 2, 3))
                    for t in ts:
                        nf.append(([idx[k] for k in t], [cs[k] for k in t], [es[k] for k in t], sg))
                    continue
            nf.append((idx, cs, es, sg))
        self.f = nf
        return self

    def finish(self, seed=1, var=.065, top=.10):
        """Split bent quads so facets read, then paint each facet: light tops, cool undersides, a little noise."""
        rg = rnd(seed)
        if self.soft:
            var, top = 0, .03
        self.split()
        V, nf = np.array(self.v), self.f
        out = []
        for idx, cs, es, sg in nf:
            p = V[list(idx)]
            n = np.zeros(3)
            for i in range(1, len(p) - 1):
                n += np.cross(p[i] - p[0], p[i + 1] - p[0])
            l = np.linalg.norm(n)
            if l < 1e-12:
                continue
            n = n / l
            v = 1 + rg.uniform(-var, var) * (.6 if self.people else 1) + top * (.75 * n[1] + .35 * n[2])
            hue = np.array([1 + .03 * n[1], 1.0, 1 - .035 * n[1]])
            if self.people:         # gouache: the lighter wash runs warm, the darker one cool
                u = v - 1
                hue = hue * np.array([1 + .22 * u, 1 + .02 * u, 1 - .34 * u])
            if es[0] > 0:
                v, hue = 1, 1
            out.append((tuple(idx), [np.clip(np.asarray(c) * v * hue * GAIN, 0, 1) for c in cs], es, sg))
        self.f = out
        return self


class Cast:
    """Projects points onto an existing sculpt, looking at an axis (angle phi from the front, height y) or along -Z."""

    def __init__(self, m, axis=(0, 0)):
        self.m = m.split()
        self.ax = axis
        self.tree = BVHTree.FromPolygons([Vector(v) for v in m.v], [f[0] for f in m.f])

    def _w(self, i, p):
        """Weights of the facet's corners at p (barycentric), so painted marks bend exactly with the cloth."""
        f = self.m.f[i][0]
        best = None
        for t in range(1, len(f) - 1):
            a, b, c = (np.asarray(self.m.v[k], float) for k in (f[0], f[t], f[t + 1]))
            l = np.linalg.lstsq(np.stack([b - a, c - a], 1), np.asarray(p, float) - a, rcond=None)[0]
            l = np.array([1 - l.sum(), l[0], l[1]])
            if best is None or l.min() > best[0]:
                best = (l.min(), (f[0], f[t], f[t + 1]), np.clip(l, 0, 1))
        f, ds = best[1], best[2]
        out = []
        for k, d in zip(f, ds):
            if self.m.w[k]:
                out += [(b, x * d) for b, x in self.m.w[k].items()]
        return nw(*out) if out else None

    def ring(self, phi, y, lift=0.0, slope=0.0):
        a = math.radians(phi)
        d = np.array([math.sin(a), 0, math.cos(a)])
        o = np.array([self.ax[0], y, self.ax[1]]) + d * 1.5
        r = np.array([-d[0], slope, -d[2]])
        h = self.tree.ray_cast(Vector(o), Vector(r), 1.6)
        if h[0] is None:
            h = self.tree.find_nearest(Vector([self.ax[0] + d[0] * .15, y, self.ax[1] + d[2] * .15]))
        n = np.array(h[1])
        if n @ d < 0:
            n = -n
        p = np.array(h[0])
        return p + xf.unit(n * .5 + d * .5) * lift, n, self._w(h[2], p)

    def front(self, x, y, lift=0.0, sign=1):
        h = self.tree.ray_cast(Vector((x, y, 1.5 * sign)), Vector((0, 0, -sign)), 3)
        if h[0] is None:
            h = self.tree.find_nearest(Vector((x, y, .1 * sign)))
        p = np.array(h[0])
        return p + np.array([0, 0, lift * sign]), np.array(h[1]), self._w(h[2], p)


def strap(dst, cast, path, width, th, col, lift=.004, edge=None, closed=False):
    """Ribbon lying on a surface. path: [(phi, y)] points, already dense enough to follow the form."""
    pth = np.array(path, float)
    n = len(pth)
    r0 = [np.linalg.norm((cast.ring(p, y)[0] - np.array([cast.ax[0], y, cast.ax[1]]))[[0, 2]]) for p, y in pth]
    rows = []
    for i, (phi, y) in enumerate(pth):
        a, b = pth[(i - 1) % n if closed else max(i - 1, 0)], pth[(i + 1) % n if closed else min(i + 1, n - 1)]
        dphi = b[0] - a[0]
        if closed:
            dphi = (dphi + 180) % 360 - 180
        t = np.array([math.radians(dphi) * r0[i], b[1] - a[1]])
        t /= np.linalg.norm(t) + 1e-9
        s = np.array([-t[1], t[0]]) * width / 2
        row = []
        for sg in (1, -1):
            p, nn, w = cast.ring(phi + math.degrees(sg * s[0] / max(r0[i], .03)), y + sg * s[1], 0)
            row.append((p, nn, w))
        nrm = xf.unit(row[0][1] + row[1][1])
        rows.append((row[0][0] + nrm * (lift + th), row[1][0] + nrm * (lift + th), row[1][0] - nrm * .004, row[0][0] - nrm * .004, row[0][2], row[1][2]))
    ids = [dst.add_v([r[0], r[1], r[2], r[3]], [r[4], r[5], r[5], r[4]]) for r in rows]
    ec = dk(col, .2) if edge is None else edge
    m = n if closed else n - 1
    # orientation from the first quad
    p0, p1, p2 = rows[0][0], rows[1 % n][0], rows[0][1]
    nn = np.cross(p1 - p0, p2 - p0)
    ref = rows[0][0] - rows[0][3]
    fl = nn @ ref < 0
    for i in range(m):
        a, b = ids[i], ids[(i + 1) % n]
        for (q, r, c) in ((0, 1, col), (1, 2, ec), (3, 0, ec)):
            f = [a + q, b + q, b + r, a + r]
            dst.add_f(f[::-1] if fl else f, c)


def stroke(dst, cast, uv, width, col, phi0, y0, r=None, lift=.005, seg=.024, front=None):
    """Painted line on a surface: uv polyline in metres around (phi0, y0), mitred."""
    uv = np.array(uv, float)
    pts = [uv[0]]
    for a, b in zip(uv[:-1], uv[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / seg)))
        pts += [a + (b - a) * (i + 1) / k for i in range(k)]
    pts = np.array(pts)
    if front is None:
        R = r or np.linalg.norm((cast.ring(phi0, y0)[0] - np.array([cast.ax[0], y0, cast.ax[1]]))[[0, 2]])
        put = lambda u, v: cast.ring(phi0 + math.degrees(u / R), y0 + v, lift)
    else:
        put = lambda u, v: cast.front(phi0 + u, y0 + v, lift, front)
    L, Rr = [], []
    n = len(pts)
    for i in range(n):
        d0 = xf.unit(pts[i] - pts[i - 1]) if i else xf.unit(pts[1] - pts[0])
        d1 = xf.unit(pts[i + 1] - pts[i]) if i < n - 1 else d0
        m = xf.unit(d0 + d1)
        nn = np.array([-m[1], m[0]])
        k = width / 2 / max(.45, abs(nn @ np.array([-d0[1], d0[0]])))
        L.append(put(*(pts[i] + nn * k)))
        Rr.append(put(*(pts[i] - nn * k)))
    a = dst.add_v([p for p, _, _ in L], [w for _, _, w in L])
    b = dst.add_v([p for p, _, _ in Rr], [w for _, _, w in Rr])
    for i in range(n - 1):
        f = [a + i, a + i + 1, b + i + 1, b + i]
        p = [dst.v[k] for k in f]
        nr = np.cross(p[1] - p[0], p[2] - p[0]) + np.cross(p[2] - p[0], p[3] - p[0])
        dst.add_f(f if nr @ L[i][1] > 0 else f[::-1], col)


def patch(dst, cast, poly, col, phi0=0, y0=0, lift=.002, front=1, em=0.0):
    """Small convex polygon projected from the front (x, y in metres)."""
    ps = [cast.front(phi0 + u, y0 + v, lift, front) for u, v in poly]
    a = dst.add_v([p for p, _, _ in ps], [w for _, _, w in ps])
    f = [a + i for i in range(len(ps))]
    p = [q[0] for q in ps]
    nr = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1))       # whole outline: brows are concave
    dst.add_f(f if nr[2] * front > 0 else f[::-1], col, 0, em)


def mountain(dst, cast, phi0, y0, s, col, w=None, base=None, front=None):
    """The expedition mark: two peaks and a small one inside. s: overall width in metres."""
    w = w or s * .075
    stroke(dst, cast, [(-.5 * s, 0), (-.30 * s, .20 * s), (-.24 * s, .15 * s), (0, .44 * s), (.24 * s, .15 * s), (.30 * s, .20 * s), (.5 * s, 0)], w, col, phi0, y0, front=front)
    stroke(dst, cast, [(-.12 * s, .015 * s), (0, .15 * s), (.12 * s, .015 * s)], w * .9, col, phi0, y0, front=front)
