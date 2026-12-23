"""Forms: an animal as a handful of round masses whose sizes were taken from its turnaround sheet.

A module lays the masses out by hand (what they are, which bone carries them, how softly they meet). fit.py then moves and swells them until
their outline matches the drawing from the front and from the side, and writes the numbers to forms/<name>.json, which `Form.load` reads.
Lengths are shares of the drawing's height: 0 on the ground, 1 at the crown; +Z is the nose. `at` turns the lot into metres."""
import json
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from chars import xf
from chars.sculpt import Sculpt, mix, lin
from .clay import mixw, other, nets

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "forms")
MIR = np.array([-1.0, 1, 1])


class Mass:
    """A chain of nodes [x, y, z, side radius, fore radius]; one node is an egg [x, y, z, rx, ry, rz], turned by `turn`."""

    def __init__(self, name, n, w, k, both=False, leg=None, turn=None, cut=False, fore=(0, 0, 1), zone="body"):
        self.name, self.n = name, np.array(n, float)
        self.egg = self.n.ndim == 1
        self.w, self.k, self.both, self.leg, self.cut, self.fore, self.zone = w, k, both, leg, cut, np.array(fore, float), zone
        self.M = np.eye(3) if turn is None else np.asarray(turn, float)
        if not self.egg and not isinstance(w, list):
            self.w = [w] * len(self.n)

    def d(self, P, par=False):
        if self.egg:
            q = (P - self.n[:3]) @ self.M / self.n[3:]
            l, g = np.linalg.norm(q, axis=1), np.linalg.norm(q / self.n[3:], axis=1)
            return (l - 1) * l / np.maximum(g, 1e-9)
        out = at = None
        for i in range(len(self.n) - 1):
            a, b = self.n[i], self.n[i + 1]
            d = b[:3] - a[:3]
            L = np.linalg.norm(d)
            u = d / L
            f = xf.unit(self.fore - u * (self.fore @ u))
            s = np.cross(u, f)
            q = P - a[:3]
            t = q @ u
            c = np.clip(t / L, 0, 1)
            r = a[3:] + (b[3:] - a[3:]) * c[:, None]
            m = r.mean(1)
            v = np.stack([q @ s / r[:, 0], q @ f / r[:, 1], (t - c * L) / m])
            l = np.linalg.norm(v, axis=0)
            e = (l - 1) * l / np.maximum(np.linalg.norm(v / np.stack([r[:, 0], r[:, 1], m]), axis=0), 1e-9)
            if out is None:
                out, at = e, c
            else:
                at = np.where(e < out, i + c, at)
                k = self.k * .7
                h = np.maximum(k - np.abs(out - e), 0) / k
                out = np.minimum(out, e) - h * h * k / 4
        return (out, at) if par else out

    def weights(self, P):
        if self.egg or all(w is self.w[0] for w in self.w):
            w = self.w if self.egg else self.w[0]
            return [w] * len(P)
        t = self.d(P, True)[1]
        i = np.minimum(t.astype(int), len(self.n) - 2)
        return [mixw(self.w[a], self.w[a + 1], b - a) for a, b in zip(i, t)]

    def box(self):
        if self.egg:
            e = np.abs(self.M) @ self.n[3:]
            return self.n[:3] - e, self.n[:3] + e
        m = self.n[:, 3:].max(1)[:, None]
        return (self.n[:, :3] - m).min(0), (self.n[:, :3] + m).max(0)


class Form:
    def __init__(self, name, soft=.02):
        self.name, self.p, self.soft, self.stag, self.scale, self.knee = name, [], soft, {}, 1.0, 2

    def tube(self, name, nodes, w, k=.03, **o):
        self.p.append(Mass(name, nodes, w, k, **o))
        return self

    egg = tube

    def __getitem__(self, name):
        return next(m for m in self.p if m.name == name).n

    # ---- the numbers from the sheet
    def load(self):
        f = os.path.join(HERE, self.name + ".json")
        if os.path.exists(f):
            d = json.load(open(f))
            for m in self.p:
                if m.name in d["masses"] and np.shape(d["masses"][m.name]) == m.n.shape:
                    m.n = np.array(d["masses"][m.name], float)
            self.stag.update({k: v for k, v in d["stagger"].items() if k in self.stag})
        return self

    def save(self):
        os.makedirs(HERE, exist_ok=True)
        r = lambda a: [round(float(x), 4) for x in a] if np.ndim(a) == 1 else [r(x) for x in a]
        s = json.dumps({"masses": {m.name: r(m.n) for m in self.p}, "stagger": {k: round(float(v), 4) for k, v in self.stag.items()}}, sort_keys=True)
        open(os.path.join(HERE, self.name + ".json"), "w").write(s.replace('], "', '],\n "').replace('{"', '{\n "') + "\n")

    def at(self, scale, z=0.0):
        """Metres; z: the share of the height that becomes the model's middle."""
        for m in self.p:
            m.n = m.n.copy()
            if m.egg:
                m.n[2] -= z
            else:
                m.n[:, 2] -= z
            m.n *= scale
            m.k *= scale
        self.soft *= scale
        self.scale = scale
        return self

    # ---- the field
    def each(self):
        for m in self.p:
            yield m, 1
            if m.both:
                yield m, -1

    def d(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        out = None
        for m, s in self.each():
            out = fold(out, m.d(P if s > 0 else P * MIR), m)
        return out

    def grad(self, P):
        h = 1e-3 * self.scale
        return xf.unit(np.stack([self.d(P + e) - self.d(P - e) for e in np.eye(3) * h], 1))

    def onto(self, P, it=10):
        P = np.atleast_2d(np.asarray(P, float)).copy()
        for _ in range(it):
            P -= self.grad(P) * self.d(P)[:, None] * .8
        return P, self.grad(P)

    def cast(self, o, r, far=None):
        o, r = np.asarray(o, float), xf.unit(np.asarray(r, float))
        t = np.linspace(0, far or 2 * self.scale, 900)
        P = o + r * t[:, None]
        d = self.d(P)
        i = int(np.argmax(d < 0)) if (d < 0).any() else int(np.argmin(d))
        return self.onto(P[i], 14)[0][0], self.grad(P[i:i + 1])[0]

    def weights(self, P, soft=None):
        P = np.atleast_2d(np.asarray(P, float))
        s = soft or self.soft
        D, W = [], []
        for m, g in self.each():
            if not m.cut:
                q = P if g > 0 else P * MIR
                D.append(m.d(q) + (1e3 * s * (q[:, 0] < -.1 * s) if m.leg else 0))      # a leg never takes skin from its neighbour
                w = m.weights(q)
                W.append(w if g > 0 else [other(x) for x in w])
        D = np.array(D)
        A = np.exp(-np.minimum((D - D.min(0)) / s, 30))
        A[A < .02] = 0
        from chars.sculpt import nw
        return [nw(*[(b, A[i, j] * v) for i in range(len(D)) if A[i, j] > 0 for b, v in W[i][j].items()]) for j in range(len(P))]

    # ---- the surface
    def skin(self, tris, res, dense=None, relax=6, long_=False):
        """-> vertices, triangles. dense(P) -> 0..1: where the facets are to be smaller. After thinning, the net is evened out on the
        surface, so that the planes are calm and of one size instead of slivers. long_: they stay as the thinning cut them, long where the body
        is flat (dense then has no say)."""
        lo = np.min([m.box()[0] for m, _ in self.each()], 0) - 3 * res
        hi = np.max([m.box()[1] for m, _ in self.each()], 0) + 3 * res
        hx = np.ceil(max(hi[0], -lo[0]) / res) * res
        lo[0], hi[0] = -hx, hx
        ax = [np.arange(int(np.ceil((hi[i] - lo[i]) / res)) + 1) * res + lo[i] for i in range(3)]
        n = [len(a) for a in ax]
        half = np.stack(np.meshgrid(ax[0][n[0] // 2:], ax[1], ax[2], indexing="ij"), -1).reshape(-1, 3)
        H = np.concatenate([self.d(b) for b in np.array_split(half, max(1, len(half) // 60000))]).reshape(-1, n[1], n[2])
        D = np.concatenate([H[:0:-1], H]) if n[0] % 2 else np.concatenate([H[::-1], H])
        V, F = nets(D, lo, res)
        me = bpy.data.meshes.new("form")
        me.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in f) for f in F])
        ob = bpy.data.objects.new("form", me)
        bpy.context.scene.collection.objects.link(ob)
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = min(1.0, (tris if long_ else max(5000, 3 * tris)) / (2 * len(F)))
        m.use_collapse_triangulate, m.use_symmetry, m.symmetry_axis = True, True, "X"
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bm = bmesh.new()
        bm.from_mesh(ev.to_mesh())
        ev.to_mesh_clear()
        for v in bm.verts:
            if abs(v.co.x) < .3 * res:
                v.co.x = 0
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        if long_:                                      # no slivers
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=.012 * self.scale)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            for v in bm.verts:
                if v.is_boundary:
                    v.co.x = 0
            for _ in range(20):                        # nor short pieces along the middle, which would fold
                es = [e for e in bm.edges if e.is_boundary and e.calc_length() < .045 * self.scale]
                if not es:
                    break
                a, b = min(es, key=lambda e: e.calc_length()).verts
                m = (a.co + b.co) / 2
                bmesh.ops.weld_verts(bm, targetmap={b: a})
                a.co = m
                bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
            for _ in range(12):                        # no folds: a facet that looks away from the form is closed
                bm.normal_update()
                fs = [f for f in bm.faces if f.calc_area() > 0]
                G = self.grad(np.array([f.calc_center_median() for f in fs]))
                bad = [f for f, g in zip(fs, G) if np.array(f.normal) @ g < .45]
                if not bad:
                    break
                e = min(max(bad, key=lambda f: f.calc_area()).edges, key=lambda e: e.calc_length())
                a, b = e.verts
                if b.is_boundary and not a.is_boundary:
                    a, b = b, a
                bmesh.ops.weld_verts(bm, targetmap={b: a})
                bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
                bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        size = lambda P: np.ones(len(P)) if dense is None else 1 / (1 + 1.6 * np.clip(dense(P), 0, 1))
        area = sum(f.calc_area() / size(np.array([f.calc_center_median()]))[0] ** 2 for f in bm.faces)
        L0 = np.sqrt(area / (tris / 2) / .433)
        for k in range(0 if long_ else 4 + relax):
            self._even(bm, lambda P: L0 * size(P), split=k < 3 + relax // 2)
            n = 2 * len(bm.faces)
            L0 *= np.clip((n / tris) ** .5, .8, 1.25)
        n = len(bm.verts)
        bm.verts.index_update()
        V = np.array([v.co for v in bm.verts])
        T = [tuple(v.index for v in f.verts) for f in bm.faces]
        for _ in range(1):                             # flat planes cut the corners of a round body: swell until they lie half in, half out
            t = np.array(T)
            e = -self.d(V[t].mean(1))
            s, c = np.zeros(n), np.zeros(n)
            np.add.at(s, t.reshape(-1), np.repeat(e, 3))
            np.add.at(c, t.reshape(-1), 1)
            s = np.clip(s / c, 0, .5 * L0)
            top = s * 1.4
            for _ in range(3 if long_ else 0):         # evenly, or small facets among large ones become dents
                a, b = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).T
                q, r = s.copy(), np.ones(n)
                np.add.at(q, a, s[b]), np.add.at(q, b, s[a]), np.add.at(r, a, 1), np.add.at(r, b, 1)
                s = np.minimum(q / r, top)
            V = V + self.grad(V) * (s * .7)[:, None]
            V[[v.index for v in bm.verts if v.is_boundary], 0] = 0
        bm.free()
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        to = np.arange(n)                              # the other half
        off = np.abs(V[:, 0]) > 1e-9
        to[off] = n + np.arange(off.sum())
        V = np.concatenate([V, V[off] * MIR])
        T = T + [tuple(int(to[i]) for i in t[::-1]) for t in T]
        return V, T

    def _even(self, bm, length, split=True):
        """One round of evening out: long edges are cut, short ones closed, bad ones turned, corners drawn to the middle of their neighbours."""
        el = lambda es: (np.array([e.calc_length() for e in es]), length(np.array([(e.verts[0].co + e.verts[1].co) / 2 for e in es])))
        if split:
            es = bm.edges[:]
            l, L = el(es)
            cut = [e for e, a, b in zip(es, l, L) if a > 1.38 * b]
            if cut:
                bmesh.ops.bisect_edges(bm, edges=cut, cuts=1)
                bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        es = bm.edges[:]
        l, L = el(es)
        used, join = set(), {}
        for i in np.argsort(l / L):
            if l[i] > .74 * L[i]:
                break
            a, b = es[i].verts
            if a in used or b in used:
                continue
            A, B = {e.other_vert(a) for e in a.link_edges}, {e.other_vert(b) for e in b.link_edges}
            edge = es[i].is_boundary
            if len(A & B) != (1 if edge else 2) or a.is_boundary and b.is_boundary and not edge:
                continue
            if b.is_boundary and not a.is_boundary:
                a, b = b, a
            if not a.is_boundary or edge:
                a.co = (a.co + b.co) / 2
            join[b] = a
            used |= A | B | {a, b}
        if join:
            bmesh.ops.weld_verts(bm, targetmap=join)
        bm.edges.ensure_lookup_table()
        bmesh.ops.beautify_fill(bm, faces=bm.faces[:], edges=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.calc_face_angle(0)) < .9], method="ANGLE")
        vs = bm.verts[:]
        P = np.array([v.co for v in vs])
        N = self.grad(P)
        mid = np.array([v.is_boundary for v in vs])
        Q = np.array([np.mean([e.other_vert(v).co for e in v.link_edges if e.is_boundary or not v.is_boundary], 0) for v in vs])
        d = Q - P
        d -= N * (d * N).sum(1)[:, None]
        P = P + d * .6
        P[mid, 0] = 0
        for _ in range(3):
            P -= self.grad(P) * self.d(P)[:, None] * .8
        P[mid, 0] = 0
        for v, p in zip(vs, P):
            v.co = p


def fold(out, e, m):
    if out is None:
        return e
    if m.cut:
        h = np.maximum(m.k - np.abs(out + e), 0) / m.k
        return np.maximum(out, -e) + h * h * m.k / 4
    h = np.maximum(m.k - np.abs(out - e), 0) / m.k
    return np.minimum(out, e) - h * h * m.k / 4


class Coat(Sculpt):
    """Bakes calm planes: no value noise from facet to facet, colours that run on over the edges, smooth shade."""
    even = .60          # how far the colour inside a facet is evened out

    def finish(self, seed=1, var=0.0, top=.07):
        return super().finish(seed, 0.0, top)

    def bake(self, **k):
        p, n, c, t, w = super().bake(**dict(k, rays=72))
        _, _, r, u, _ = super().bake(**dict(k, ao=False))
        i, j = np.asarray(t).reshape(-1), np.asarray(u).reshape(-1)
        assert len(i) == len(j)
        p, n, c, r, w = p[i], n[i], np.array(c)[i], np.array(r)[j], [w[a] for a in i]
        e = np.clip((1 - c[:, 3:]) * 1.25, 0, 1)
        c = np.concatenate([c[:, :3] * (1 - e) + r[:, :3] * e, c[:, 3:]], 1).reshape(-1, 3, 4)
        c[..., :3] = c[..., :3] * (1 - self.even) + c[..., :3].mean(1, keepdims=True) * self.even
        return p, n, c.reshape(-1, 4), np.arange(len(i)).reshape(-1, 3), w


def relief(N, k):
    """The painter's light: planes that look up and forward are a little paler, those that look down a little darker."""
    return (1 + k * (N[:, 1] * .75 + N[:, 2] * .35 - .10))[:, None]


def planes(V, T, fn, step, k, flat=22.0):
    """The drawn planes: neighbouring facets that nearly lie in one plane are joined in pairs, and every plane gets one tone, a step apart from its
    neighbours (share of its value). -> (plane of every facet, tone of every facet). The second half of T mirrors the first."""
    n = len(T) // 2
    cen, own = V[np.array(T[:n])].mean(1), {}
    for i, t in enumerate(T[:n]):
        for a in range(3):
            own.setdefault(tuple(sorted((t[a], t[(a + 1) % 3]))), []).append(i)
    near = [e for e in own.values() if len(e) == 2]
    ang = [np.degrees(np.arccos(np.clip(fn[a] @ fn[b], -1, 1))) for a, b in near]
    of = -np.ones(n, int)
    c = 0
    for j in np.argsort(ang):
        a, b = near[j]
        if ang[j] < flat and of[a] < 0 and of[b] < 0:
            of[a] = of[b] = c
            c += 1
    for i in range(n):
        if of[i] < 0:
            of[i] = c
            c += 1
    N = np.zeros((c, 3))
    np.add.at(N, of, fn[:n])
    N = xf.unit(N)
    base = relief(N, k)[:, 0]
    by = [set() for _ in range(c)]
    for a, b in near:
        if of[a] != of[b]:
            by[of[a]].add(of[b]), by[of[b]].add(of[a])
    h = np.zeros(c)
    np.maximum.at(h, of, cen[:, 1])
    tone, done = base.copy(), np.zeros(c, bool)
    for q in np.argsort(-h):
        ns = [r for r in by[q] if done[r]]
        best = max((0.0, step, -step), key=lambda o: (min([abs(base[q] + o - tone[r]) for r in ns] + [step]), -abs(o)))
        tone[q], done[q] = base[q] + best, True
    return np.concatenate([of, of + c]), np.concatenate([tone[of], tone[of]])


def dress(S, form, V, T, paint, crisp=.35, weights=None, drop=None, light=.30, step=None):
    """Lays the skin into the sculpt. paint(P, N) -> (n, 3) colours, or ((n, 3), (n,) emission). crisp: share of the facet's own colour.
    step: tones a step apart, plane by plane (see planes); without it the tone follows the way each facet looks."""
    V = np.asarray(V, float)
    W = form.weights(V) if weights is None else weights(V)
    N = form.grad(V)
    Tm = V[np.array(T)]
    ctr = Tm.mean(1)
    fn = xf.unit(np.cross(Tm[:, 1] - Tm[:, 0], Tm[:, 2] - Tm[:, 0]))
    tone = relief(fn, light * 1.3)
    if step is not None:
        of, tone = planes(V, T, fn, step, light)
        tone = tone[:, None]
        num = np.bincount(of)[:, None]
        m, q = np.zeros((len(num), 3)), np.zeros((len(num), 3))
        np.add.at(m, of, ctr), np.add.at(q, of, fn)
        ctr2, fn2 = (m / num)[of], xf.unit(q)[of]
    else:
        ctr2, fn2 = ctr, fn
    a, b = paint(V, N), paint(ctr2, fn2)
    ea = eb = None
    if isinstance(a, tuple):
        (a, ea), (b, eb) = a, b
    a, b = np.clip(a * relief(N, light * .5), 0, 1), np.clip(b * tone, 0, 1)
    i0 = S.mark()
    for p, w in zip(V, W):
        S.add_v([p], w)
    for f, t in enumerate(T):
        if drop is not None and drop(ctr[f], fn[f]):
            continue
        q = list(t)
        S.add_f([i0 + i for i in q], a[q] * (1 - crisp) + b[f] * crisp, 0, 0.0 if ea is None else [float(x) for x in ea[q] * (1 - crisp) + eb[f] * crisp])
    return i0


def ramp(x, stops):
    """Colours along x: stops = [(x, colour), ...], blended softly."""
    x = np.asarray(x, float)
    s = np.array([a for a, _ in stops])
    C = np.array([c for _, c in stops])
    i = np.clip(np.searchsorted(s, x) - 1, 0, len(s) - 2)
    t = xf.sm(0, 1, (x - s[i]) / (s[i + 1] - s[i]))[:, None]
    return C[i] * (1 - t) + C[i + 1] * t


def blendc(a, b, t):
    t = np.asarray(t, float)
    return a * (1 - t[:, None]) + np.asarray(b) * t[:, None]
