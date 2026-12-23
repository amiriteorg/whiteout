"""The bench everything in this folder is made on: cut stone, sawn timber, metal, cloth, snow that lies where snow lies, and the bake.
Local space: y up, front +Z, metres. Colours are linear; COLOR.a = 1 - emission."""
import math
import random
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wo import palette as P
from wo.glb import Glb
from wo.mesh import Mesh, euler, ring, rot, triangulate

PI = math.pi
UP = np.array([0, 1.0, 0])
E = np.eye(3)
lin, mix = P.lin, P.mix

# Locked colours: docs/04c-dark-side.md
SNOW = lin("#ECE8E0")
SNOW_SIDE = lin("#C6CCDD")
SNOW_LOW = lin("#A4B0CC")
ICE = lin("#78B9C4")
ICE_PALE = lin("#CDE6EA")
ICE_DEEP = lin("#3E7C90")
LANTERN = lin("#E7AC61")
FLAME = lin("#FFD99A")
RUST = lin("#A8472E")
RUST_D = lin("#80402B")
# the wilds artist's lit grooves
RUNE, RUNE_D = lin("#A8FBF6"), lin("#6FE8EE")

ROCK = (lin("#8A8590"), lin("#7B7782"), lin("#98919A"), lin("#837C80"), lin("#A19692"))
SLATE = (lin("#5C5E6C"), lin("#676877"), lin("#53566A"), lin("#6F6C78"))
DEEP = (lin("#465064"), lin("#3D475C"), lin("#525C70"), lin("#4A5268"))
WOOD = (lin("#7A5442"), lin("#8A6350"), lin("#6C4A3C"), lin("#94705A"))
WOOD_D = (lin("#523D37"), lin("#5E4842"), lin("#4A3732"))
GREY_WOOD = (lin("#8C7A6E"), lin("#9C8A7C"), lin("#7C6B62"), lin("#A89684"))
RED = (lin("#8E4636"), lin("#9C4E3C"), lin("#823E32"), lin("#A65843"))
MOSS = (lin("#76803F"), lin("#8A8F4A"), lin("#5E6B3C"))
EDGE = lin("#C79A6E")
BRASS, BRASS_L, BRASS_D = lin("#A9803F"), lin("#DDB56C"), lin("#6B4E2C")
IRON, IRON_L, IRON_D = lin("#4A5058"), lin("#7B828A"), lin("#2F343C")
BONE, BONE_D = lin("#E6D6BC"), lin("#B79A74")
STRAW = lin("#D0A85A")


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def frame(z, up=UP):
    """Rotation whose local z runs along z and whose y leans towards up."""
    z = unit(z)
    x = np.cross(up, z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-3 else unit(x)
    return np.stack([x, np.cross(z, x), z], 1)


class Shape(Mesh):
    """A mesh with hands. lod = True leaves out what nobody sees from afar."""

    def __init__(self, seed=1, lod=False):
        super().__init__()
        self.r = random.Random(seed)
        self.lod = lod
        self.warm = {}      # face index -> 1: lit from within

    def hit(self, o, d, back=0.0):
        """Where a ray from o along d meets what has been made so far, and the way that surface faces."""
        t = BVHTree.FromPolygons([Vector(p) for p in self.v], [f[0] for f in self.f])
        p, n, _, _ = t.ray_cast(Vector(np.asarray(o, float)), Vector(unit(d)))
        if p is None:
            return None, None
        n = np.array(n)
        n = n if n @ np.asarray(d) < 0 else -n
        return np.array(p) + n * back, n

    # ---- colour -------------------------------------------------------
    def tone(self, col, a=.10, warm=.05):
        """A colour or a set of them, with the painter's hand in it."""
        if isinstance(col, (tuple, list)):
            col = mix(col[self.r.randrange(len(col))], col[self.r.randrange(len(col))], self.r.random())
        k, w = 1 + self.r.uniform(-a, a), self.r.uniform(-warm, warm)
        return np.clip(np.asarray(col) * k * np.array([1 + w, 1, 1 - w]), 0, 1)

    # ---- faces --------------------------------------------------------
    def face(self, pts, col, em=0.0, n=None, sg=0):
        pts = np.asarray(pts, float)
        cs = np.asarray(col, float)
        if n is not None:
            a = np.zeros(3)
            for i in range(1, len(pts) - 1):
                a += np.cross(pts[i] - pts[0], pts[i + 1] - pts[0])
            if a @ np.asarray(n, float) < 0:
                pts = pts[::-1]
                if cs.ndim == 2:
                    cs = cs[::-1]
        i = self.add_v(pts)
        self.add_f(range(i, i + len(pts)), cs, sg, em)

    def two(self, pts, col, back=None, em=0.0):
        """Cloth: both sides."""
        self.face(pts, col, em)
        self.face(np.asarray(pts)[::-1], mix((np.asarray(col)[::-1] if np.asarray(col).ndim == 2 else np.asarray(col)) * .74, lin("#5E4636"), .50) if back is None else back, em)

    def hull(self, pts, col, em=0.0, top=None, flat=.72, skip=None):
        """Convex body from its corners. col: colour or fn(normal, centre). top: colour of what faces up."""
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(tuple(p))
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=.05, verts=bm.verts, edges=bm.edges)
        bm.normal_update()
        bm.verts.index_update()
        ctr = np.mean([v.co for v in bm.verts], 0)
        i0 = self.add_v([np.array(v.co) for v in bm.verts])
        fs = []
        for f in bm.faces:
            n, c = np.array(f.normal), np.array(f.calc_center_median())
            q = [v.index for v in f.verts]
            if n @ (c - ctr) < 0:
                q, n = q[::-1], -n
            fs.append((tuple(np.round(c, 5)), q, n, c))
        for _, q, n, c in sorted(fs, key=lambda x: x[0]):
            if skip is not None and skip(n, c):
                continue
            k = col(n, c) if callable(col) else col
            if top is not None and n[1] > flat:
                k = top
            self.add_f([i0 + i for i in q], k, 0, em)
        bm.free()

    def block(self, c, s, col, M=E, cut=.16, jit=.05, cuts=2, top=None, em=0.0, sink=False):
        """Hewn stone: a box nobody measured, with corners knocked off. sink: the underside is never seen."""
        c, s, r = np.asarray(c, float), np.asarray(s, float) / 2, self.r
        cs = set() if self.lod else set(r.sample(range(8), min(cuts, 8)))
        P_ = []
        for i, (x, y, z) in enumerate([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]):
            q = np.array([x, y, z]) * (1 - np.array([r.random(), r.random(), r.random()]) * jit * 2) * s
            if i in cs:
                k = min(s) * 2 * cut * r.uniform(.7, 1.5)
                for ax in range(3):
                    d = np.zeros(3)
                    d[ax] = -[x, y, z][ax] * k * r.uniform(.7, 1.6)
                    P_.append(q + d)
            else:
                P_.append(q)
        base = self.tone(col, .07)
        self.hull([c + M @ p for p in P_], lambda n, _: base * (1.0 + .10 * n[1] + r.uniform(-.05, .05)), em, top, skip=(lambda n, _: n[1] < -.9) if sink else None)

    def bar(self, c, s, col, M=E, skip="", em=0.0, end=None, tap=(1, 1)):
        """Box with faces left out: skip holds any of xXyYzZ (low, high). end: colour of the end grain (z)."""
        sx, sy, sz = [q / 2 for q in s]
        c = np.asarray(c, float)
        p = [c + M @ np.array([x * sx * (tap[0] if y > 0 else 1), y * sy, z * sz * (tap[1] if y > 0 else 1)]) for y in (-1, 1) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        i = self.add_v(p)
        for k, q in (("y", (0, 1, 2, 3)), ("Y", (7, 6, 5, 4)), ("Z", (3, 2, 6, 7)), ("z", (1, 0, 4, 5)), ("X", (2, 1, 5, 6)), ("x", (0, 3, 7, 4))):
            if k not in skip:
                self.add_f([i + a for a in q], end if end is not None and k in "zZ" else (col.get(k, next(iter(col.values()))) if isinstance(col, dict) else col), 0, em)

    def timber(self, a, b, w, h, col=WOOD, snow=0.0, ch=.22, up=UP, skip="", tw=0.0):
        """Beam from a to b. ch: chamfer, as a share of the thinner side; the worn edges are lighter. snow: how deep it lies on top."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        M = frame(b - a, up)
        c = self.tone(col, .09)
        g = mix(c, EDGE, .30)
        if self.lod or ch <= 0:
            self.bar((a + b) / 2, (w, h, L), c, M, skip=skip, end=g)
        else:
            k = min(w, h) * ch
            x, y = w / 2, h / 2
            q = [(x, -y), (x, y - k), (x - k, y), (-x + k, y), (-x, y - k), (-x, -y)]
            T = rot("z", tw)
            r0, r1 = [np.array([p + M @ (T @ np.array([u, v, 0]) if e else np.array([u, v, 0.0])) for u, v in q]) for e, p in ((0, a), (1, b))]
            cols = [c, g, c * 1.10, g, c * .94, c * .72]
            i0, i1 = self.add_v(r0), self.add_v(r1)
            for j in range(6):
                k_ = (j + 1) % 6
                if j == 5 and "y" in skip:
                    continue
                self.add_f([i0 + j, i0 + k_, i1 + k_, i1 + j], cols[j])
            e = mix(c, GREY_WOOD[1], .45)
            if "z" not in skip:
                self.face(r0, e, n=a - b)
            if "Z" not in skip:
                self.face(r1, e, n=b - a)
        if snow > 0:
            self.snowstrip(a + M[:, 1] * (h / 2 - .005), b + M[:, 1] * (h / 2 - .005), w * 1.12, snow)

    def pole(self, pts, rad, col, n=5, cap=True, cap0=False, em=0.0, shade=.10):
        """Round timber or bar through points; every side has its own tone. col: one colour per point, or one."""
        pts = np.asarray(pts, float)
        rad = [rad] * len(pts) if np.isscalar(rad) else rad
        many = isinstance(col, (list, tuple)) and len(col) == len(pts)
        cs = col if many else [self.tone(col, .06)] * len(pts)
        d0 = unit(pts[1] - pts[0])
        u = unit(np.cross(d0, [0, 0, 1.0]) if abs(d0[2]) < .9 else np.cross(d0, [0, 1.0, 0]))
        ids, rs = [], []
        ph = self.r.random()
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            u = unit(u - d * (u @ d))
            v = np.cross(d, u)
            q = np.array([p + rad[i] * (math.cos(t) * u + math.sin(t) * v) for t in ph + np.arange(n) * 2 * PI / n])
            rs.append(q)
            ids.append(self.add_v(q))
        k = [1 + self.r.uniform(-shade, shade) for _ in range(n)]
        for i in range(len(pts) - 1):
            for j in range(n):
                m = (j + 1) % n
                self.add_f([ids[i] + j, ids[i] + m, ids[i + 1] + m, ids[i + 1] + j], [np.minimum(cs[i] * k[j], 1)] * 2 + [np.minimum(cs[i + 1] * k[j], 1)] * 2, 0, em)
        if cap and rad[-1] > .002:
            self.face(rs[-1], mix(cs[-1], EDGE, .25), em, n=pts[-1] - pts[-2])
        if cap0:
            self.face(rs[0], mix(cs[0], EDGE, .25), em, n=pts[0] - pts[1])

    def cord(self, pts, rad, a, b, n=4):
        """Twisted: the strands show as alternating tone."""
        pts = np.asarray(pts, float)
        for i in range(len(pts) - 1):
            self.pole(pts[i:i + 2], rad, a if i % 2 else b, n, cap=i == len(pts) - 2, cap0=i == 0)

    # ---- turned and cut metal -----------------------------------------
    def lathe(self, prof, n=10, M=E, t=(0, 0, 0), col=BRASS, shine=.22, phase=0.0, cap0=True, cap1=True, em=0.0, scale=(1, 1)):
        """prof: (radius, height[, colour]) from the bottom up. shine: painted light running down the facets."""
        t = np.asarray(t, float)
        rs, cs, c = [], [], col
        for q in prof:
            c = q[2] if len(q) > 2 else c
            rs.append(np.array([t + M @ np.array([q[0] * scale[0] * math.cos(a), q[1], -q[0] * scale[1] * math.sin(a)]) for a in phase + np.arange(n) * 2 * PI / n]))
            cs.append(c)
        ids = [self.add_v(r) for r in rs]
        for j in range(n):
            a = phase + (j + .5) * 2 * PI / n
            k = 1 + shine * (math.cos(2 * (a - 2.2)) * .6 + math.cos(a - 2.0) * .5)
            m = (j + 1) % n
            for i in range(len(rs) - 1):
                if np.linalg.norm(rs[i][0] - rs[i + 1][0]) < 1e-7:
                    continue
                c0 = np.clip(cs[i + 1] * k, 0, 1)
                f = [ids[i] + j, ids[i] + m, ids[i + 1] + m, ids[i + 1] + j]
                if prof[i + 1][0] < 1e-6:
                    f = f[:3]
                elif prof[i][0] < 1e-6:
                    f = [f[0], f[2], f[3]]
                self.add_f(f, c0, 0, em)
        up = M @ UP
        if cap0 and prof[0][0] > 1e-6:
            self.face(rs[0], cs[0], em, n=-up)
        if cap1 and prof[-1][0] > 1e-6:
            self.face(rs[-1], cs[-1], em, n=up)

    def cut(self, poly, z0, z1, col, M=E, t=(0, 0, 0), ch=0.0, edge=None, side=None, back=True, em=0.0, face_em=None, wall=True):
        """Flat shape cut out of plate: poly in x, y; from z0 (back) to z1 (front), front edge chamfered by ch."""
        poly = np.asarray(poly, float)
        if area(poly) < 0:
            poly = poly[::-1]
        t = np.asarray(t, float)
        put = lambda q, z: np.array([t + M @ np.array([x, y, z]) for x, y in q])
        side = np.asarray(col) * .8 if side is None else side
        edge = mix(col, EDGE, .35) if edge is None else edge
        n = len(poly)
        rs = [put(poly, z0), put(poly, z1 - ch)]
        if ch > 0:
            rs.append(put(inset(poly, ch), z1))
        ids = [self.add_v(r) for r in rs]
        for i in range(0 if wall else 1, len(rs) - 1):
            for j in range(n):
                k = (j + 1) % n
                self.add_f([ids[i] + j, ids[i] + k, ids[i + 1] + k, ids[i + 1] + j], edge if i else side, 0, em)
        self.add_f(range(ids[-1], ids[-1] + n), col, 0, em if face_em is None else face_em)
        if back:
            self.add_f(list(range(ids[0], ids[0] + n))[::-1], side, 0, em)

    def strokes(self, lines, wd, col, M=E, t=(0, 0, 0), em=0.0, deep=None, lift=.0015):
        """Lines in x, y drawn on a face. deep: darker, wider stroke underneath, so that they read as cut in."""
        t = np.asarray(t, float)
        n = M @ np.array([0, 0, 1.0])
        for k, (w, c, e) in enumerate(([(wd * 1.75, deep, 0.0)] if deep is not None else []) + [(wd, col, em)]):
            o = n * lift * (k + 1)
            for ln in lines:
                p = [np.asarray(q, float)[:2] for q in ln]
                shut = len(p) > 3 and np.linalg.norm(p[0] - p[-1]) < 1e-6
                L, R = [], []
                for i in range(len(p)):
                    d0 = unit(p[i] - p[i - 1]) if i else (unit(p[-1] - p[-2]) if shut else unit(p[1] - p[0]))
                    d1 = unit(p[i + 1] - p[i]) if i < len(p) - 1 else (unit(p[1] - p[0]) if shut else d0)
                    m = unit(d0 + d1)
                    s = np.array([-m[1], m[0]]) * w / 2 / max(.5, m @ d0)
                    e_ = m * w * .5 if not shut and i in (0, len(p) - 1) else np.zeros(2)
                    q = p[i] + (e_ if i else -e_)
                    L.append(q + s)
                    R.append(q - s)
                f3 = lambda q: t + M @ np.array([q[0], q[1], 0]) + o
                for i in range(len(p) - 1):
                    self.face([f3(L[i]), f3(R[i]), f3(R[i + 1]), f3(L[i + 1])], c, e, n=n)

    # ---- masonry, boards ----------------------------------------------
    def masonry(self, q, rows, cols, col=ROCK, proud=.12, relief=.05, gap=.012, back=None, moss=0.0, skip=None):
        """Coursed stone on the quad q (four corners, counter-clockwise from the lower left): blocks over dark joints, some standing proud."""
        a, b, c, d = [np.asarray(p, float) for p in q]
        n = unit(np.cross(b - a, d - a))
        at = lambda s, t: (a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t
        W, H = np.linalg.norm(b - a), np.linalg.norm(d - a)
        if self.lod:
            k = max(1, rows // 3)
            for i in range(k):
                self.face([at(0, i / k), at(1, i / k), at(1, (i + 1) / k), at(0, (i + 1) / k)], self.tone(col, .08), n=n)
            return
        self.face([p - n * .012 for p in (a, b, c, d)], np.asarray(P.STONE_DARK if back is None else back) * .5, n=n)
        r = self.r
        ts = [0.0]
        for i in range(rows):
            ts.append(ts[-1] + r.uniform(.82, 1.2))
        ts = [x / ts[-1] for x in ts]
        for i in range(rows):
            xs = [0.0]
            for j in range(cols):
                xs.append(xs[-1] + r.uniform(.7, 1.3) * (.55 if j == 0 and i % 2 else 1))
            xs = [x / xs[-1] for x in xs]
            for j in range(cols):
                s0, s1, t0, t1 = xs[j] + gap / W, xs[j + 1] - gap / W, ts[i] + gap / H, ts[i + 1] - gap / H
                if skip and skip((s0 + s1) / 2, (t0 + t1) / 2):
                    continue
                k = self.tone(col, .09)
                if moss and r.random() < moss:
                    k = mix(k, self.tone(MOSS), .55)
                p = [at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)]
                cs = [k * .88, k * .92, k * 1.05, k * 1.02]
                if r.random() < proud:
                    e = relief * r.uniform(.6, 1.3)
                    m = np.mean(p, 0)
                    o = [m + (x - m) * .93 + n * e for x in p]
                    self.face(o, cs, n=n)
                    for u in range(4):
                        v = (u + 1) % 4
                        self.face([p[u], p[v], o[v], o[u]], mix(k, P.STONE_LIGHT, .35) if u == 2 else k * (.62 if u == 0 else .85))
                else:
                    self.face(p, cs, n=n)

    def planks(self, q, n_, col, gap=.012, back=None, cut=0.0, dirt=.25, relief=0.0):
        """Boards on the quad q, running from its bottom edge to its top edge. cut: how unevenly they end at the bottom."""
        a, b, c, d = [np.asarray(p, float) for p in q]
        n = unit(np.cross(b - a, d - a))
        W = np.linalg.norm(b - a)
        if self.lod:
            k = max(1, n_ // 4)
            for i in range(k):
                s0, s1 = i / k, (i + 1) / k
                self.face([a + (b - a) * s0, a + (b - a) * s1, d + (c - d) * s1, d + (c - d) * s0], self.tone(col, .06), n=n)
            return
        if back is not False:
            self.face([p - n * .010 for p in (a, b, c, d)], lin("#2E2A33") if back is None else back, n=n)
        r = self.r
        xs = [0.0]
        for i in range(n_):
            xs.append(xs[-1] + r.uniform(.8, 1.2))
        xs = [x / xs[-1] for x in xs]
        for i in range(n_):
            s0, s1 = xs[i] + gap / W / 2, xs[i + 1] - gap / W / 2
            k = self.tone(col, .11)
            y0 = r.uniform(0, cut)
            o = n * (relief if i % 2 else 0)
            lo0, lo1 = a + (b - a) * s0, a + (b - a) * s1
            hi0, hi1 = d + (c - d) * s0, d + (c - d) * s1
            self.face([lo0 + (hi0 - lo0) * y0 + o, lo1 + (hi1 - lo1) * y0 + o, hi1 + o, hi0 + o], [mix(k, P.SHADOW * .6, dirt)] * 2 + [k * 1.04] * 2, n=n)

    # ---- snow and ice -------------------------------------------------
    def snowcap(self, out, th, up=UP, lip=.35, dome=.35, off=(0, 0), low=None):
        """Snow lying on a flat top. out: outline points in 3D, any order of turning. th: depth."""
        out = [np.asarray(p, float) for p in out]
        up = unit(up)
        c = np.mean(out, 0)
        a = sum((np.cross(out[i] - c, out[(i + 1) % len(out)] - c) for i in range(len(out))), np.zeros(3))
        if a @ up < 0:
            out = out[::-1]
        r, n = self.r, len(out)
        rd = np.mean([np.linalg.norm(p - c) for p in out])
        lo = [p - up * th * lip * r.uniform(.2, 1.3) for p in out]
        hi = [c + (p - c) * r.uniform(.90, 1.0) + up * th * r.uniform(.50, .80) for p in out]
        k = c + up * th * (1 + dome * .3) + np.cross(up, unit(out[0] - c)) * rd * off[0] + unit(out[0] - c) * rd * off[1]
        i0, i1, i2 = self.add_v(lo), self.add_v(hi), self.add_v([k])
        low = SNOW_LOW if low is None else low
        for j in range(n):
            m = (j + 1) % n
            self.add_f([i0 + j, i0 + m, i1 + m, i1 + j], [low, low, SNOW_SIDE, SNOW_SIDE])
            t = r.uniform(0, .10)
            self.add_f([i1 + j, i1 + m, i2], [mix(SNOW, SNOW_SIDE, t + .22), mix(SNOW, SNOW_SIDE, t + .22), mix(SNOW, SNOW_SIDE, t)])

    def snow_on(self, c, rx, rz, th, n=8, yaw=0, deep=.6, **k):
        """Snow that fits whatever lies under it: its rim follows the surface below. deep: how far down from the middle it may reach."""
        c, r = np.asarray(c, float), self.r
        mid, _ = self.hit(c, [0, -1.0, 0])
        if mid is None:
            return
        n, out, R = (5 if self.lod else n), [], rot("y", yaw)
        for i in range(n):
            a = i * 2 * PI / n
            for q in (1.0, .8, .6, .4):
                h, w = self.hit(c + R @ np.array([math.cos(a) * rx, 0, math.sin(a) * rz]) * q * r.uniform(.86, 1.12), [0, -1.0, 0])
                if h is not None and w[1] > .45 and abs(h[1] - mid[1]) < deep * max(rx, rz):
                    out.append(h)
                    break
        if len(out) > 2:
            self.snowcap(out, th, lip=.3, **k)

    def snowbox(self, c, s, th, M=E, n=8, rag=.12, **k):
        """Snow on a rectangle s = (x, z) whose top middle is c."""
        c, r = np.asarray(c, float), self.r
        n = 4 if self.lod else n
        out = []
        for i in range(n):
            a = 2 * PI * (i + .5) / n
            x, z = math.cos(a), math.sin(a)
            q = max(abs(x), abs(z))
            out.append(c + M @ np.array([x / q * s[0] / 2 * (1 - rag * r.random()), 0, z / q * s[1] / 2 * (1 - rag * r.random())]))
        self.snowcap(out, th, M @ UP, **k)

    def snowstrip(self, a, b, w, th, seg=None):
        """Snow along a rail or a beam; gaps where it has fallen off."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        s = unit(np.cross(UP, d)) if abs(d[1]) < .95 else np.array([1.0, 0, 0])
        up = unit(np.cross(d, s))
        r = self.r
        n = 1 if self.lod else (seg or max(1, int(round(L / 1.6))))
        x = 0.0
        for i in range(n):
            x0, x1 = L * i / n + r.uniform(.02, .12) * L / n, L * (i + 1) / n - r.uniform(.02, .16) * L / n
            p0, p1 = a + d * x0, a + d * x1
            h0, h1 = th * r.uniform(.7, 1.1), th * r.uniform(.7, 1.1)
            q = [[p + s * w / 2 * e for e in (1, -1)] for p in (p0, p1)]
            t0, t1 = p0 + d * min(w, L / n) * .3 + up * h0, p1 - d * min(w, L / n) * .3 + up * h1
            self.face([q[0][0], q[1][0], t1 + s * w * .22, t0 + s * w * .22], [SNOW_LOW, SNOW_LOW, SNOW, SNOW], n=s + up)
            self.face([q[0][1], q[1][1], t1 - s * w * .22, t0 - s * w * .22], [SNOW_LOW, SNOW_LOW, SNOW, SNOW], n=up - s)
            self.face([t0 + s * w * .22, t0 - s * w * .22, t1 - s * w * .22, t1 + s * w * .22], SNOW, n=up)
            self.face([q[0][0], q[0][1], t0 - s * w * .22, t0 + s * w * .22], [SNOW_LOW, SNOW_LOW, SNOW_SIDE, SNOW_SIDE], n=up - d)
            self.face([q[1][0], q[1][1], t1 - s * w * .22, t1 + s * w * .22], [SNOW_LOW, SNOW_LOW, SNOW_SIDE, SNOW_SIDE], n=up + d)

    def drift(self, c, rx, rz, h, yaw=0, n=9, crest=(.15, 0), y0=-.12):
        """Snow the wind has piled up. Lies on the ground at c."""
        n = 6 if self.lod else n
        c, r, R = np.asarray(c, float), self.r, rot("y", yaw)
        rs = []
        for k, (q, y) in enumerate(((1.0, y0), (.66, h * .58), (.26, h * .96))):
            o = np.array([crest[0] * rx, 0, crest[1] * rz]) * (k / 2)
            rs.append([c + R @ (np.array([math.cos(a) * rx * q * r.uniform(.88, 1.12), y * r.uniform(.86, 1.1) if k else y, -math.sin(a) * rz * q * r.uniform(.88, 1.12)]) + o) for a in np.arange(n) * 2 * PI / n])
        ids = [self.add_v(q) for q in rs]
        cs = [mix(SNOW, SNOW_SIDE, .65), mix(SNOW, SNOW_SIDE, .2), SNOW]
        sg = self.sg()
        for i in range(2):
            for j in range(n):
                m = (j + 1) % n
                self.add_f([ids[i] + j, ids[i] + m, ids[i + 1] + m, ids[i + 1] + j], [cs[i], cs[i], cs[i + 1], cs[i + 1]], sg)
        self.add_f(range(ids[2], ids[2] + n), SNOW, sg)

    def blanket(self, o, u, v, th, nu=6, nv=4, lap=.12, rag=.10, lip=True, ends=(True, True), ridge=False, bare=None, fray=0.0):
        """Snow on a roof. o: corner at the ridge; u: along the ridge; v: down to the eave (vectors with their lengths).
        lap: how far it hangs over the eave; rag: how uneven that edge is; bare(s, t) -> 0..1 thins it; fray: an uneven upper edge too."""
        o, u, v = [np.asarray(q, float) for q in (o, u, v)]
        n = unit(np.cross(v, u))
        if n[1] < 0:
            n = -n
        if self.lod:
            nu, nv = 2, 2
        r = self.r
        Lv = np.linalg.norm(v)
        far = [1 + lap / Lv + r.uniform(-rag, rag * .45) for _ in range(nu + 1)]
        near = [r.uniform(0, fray) if fray else 0.0 for _ in range(nu + 1)]
        G, C = [], []
        for i in range(nu + 1):
            row, cr = [], []
            for j in range(nv + 1):
                s, t = i / nu, near[i] + (far[i] - near[i]) * j / nv
                s_ = s + (r.uniform(-.25, .25) / nu if 0 < i < nu and 0 < j < nv else 0)
                k = th * r.uniform(.72, 1.18)
                k *= (.62 if j == nv else 1) * (.75 if i in (0, nu) else 1) * (.6 if fray and j == 0 else 1)
                if bare:
                    k = max(k * (1 - bare(s, j / nv)), .012)
                row.append(o + u * s_ + v * t + n * k)
                cr.append(mix(SNOW, SNOW_SIDE, r.uniform(0, .14) + (.25 if j == nv else 0)))
            G.append(row)
            C.append(cr)
        for i in range(nu):
            for j in range(nv):
                self.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], [C[i][j], C[i + 1][j], C[i + 1][j + 1], C[i][j + 1]], n=n)
        if lip:
            d = unit(v)
            for i in range(nu):
                a, b = G[i][nv], G[i + 1][nv]
                a2 = o + u * i / nu + v * far[i] - n * th * .30 - d * th * .15
                b2 = o + u * (i + 1) / nu + v * far[i + 1] - n * th * .30 - d * th * .15
                self.face([a, b, b2, a2], [SNOW_SIDE, SNOW_SIDE, SNOW_LOW, SNOW_LOW], n=d + n * .2)
        if fray or ridge:
            for i in range(nu):
                a, b = G[i][0], G[i + 1][0]
                a2, b2 = o + u * i / nu + v * near[i], o + u * (i + 1) / nu + v * near[i + 1]
                self.face([a, b, b2, a2], [SNOW, SNOW, SNOW_LOW, SNOW_LOW], n=n * .3 - unit(v))
        for e, i, w in ((ends[0], 0, -1), (ends[1], nu, 1)):
            if e:
                for j in range(nv):
                    a, b = G[i][j], G[i][j + 1]
                    f = lambda q: o + u * (i / nu) + v * (near[i] + (far[i] - near[i]) * q / nv) - n * .01
                    self.face([a, b, f(j + 1), f(j)], [SNOW_SIDE, SNOW_SIDE, SNOW_LOW, SNOW_LOW], n=unit(u) * w)

    def shingles(self, o, u, v, rows, tabs, col, lift=.05):
        """Overlapping shingles or slates down a slope, each row's butt end standing off the one below."""
        o, u, v = [np.asarray(q, float) for q in (o, u, v)]
        n = unit(np.cross(v, u))
        if n[1] < 0:
            n = -n
        r = self.r
        if self.lod:
            self.face([o, o + u, o + u + v, o + v], self.tone(col, .05), n=n)
            return
        for j in range(rows):
            xs = [0.0]
            for i in range(tabs):
                xs.append(xs[-1] + r.uniform(.6, 1.4))
            xs = [x / xs[-1] for x in xs]
            for i in range(tabs):
                k = self.tone(col, .12)
                e = (j + 1 + r.uniform(-.10, .14)) / rows
                p = [o + u * xs[i] + v * j / rows, o + u * xs[i + 1] + v * j / rows, o + u * xs[i + 1] + v * e + n * lift, o + u * xs[i] + v * e + n * lift]
                self.face(p, [k * .82, k * .82, k * 1.05, k * 1.05], n=n)
                self.face([p[3], p[2], p[2] - n * lift * 1.1, p[3] - n * lift * 1.1], k * .55, n=unit(v))

    def icicles(self, a, b, n, lo=.12, hi=.45, w=.035):
        """Hang from the line a to b, in clusters."""
        if self.lod:
            return
        a, b, r = np.asarray(a, float), np.asarray(b, float), self.r
        s = 0.0
        for i in range(n):
            s = (s + r.choice((.04, .06, .05, .23, .31))) % 1.0
            p = a + (b - a) * s
            h, k = r.uniform(lo, hi), w * r.uniform(.7, 1.3)
            q = [p + [k * math.cos(t), 0, k * math.sin(t)] for t in (.3, 2.4, 4.5)]
            e = p - UP * h
            for j in range(3):
                self.face([q[j], q[(j + 1) % 3], e], [ICE_PALE, ICE_PALE, mix(ICE, ICE_PALE, .5)], n=(q[j] + q[(j + 1) % 3]) / 2 - p)

    def crystal(self, a, b, w, n=5, cols=(ICE_DEEP, ICE, ICE_PALE), em=0.0, tip=.72):
        """Faceted prism from a to its point b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        M = frame(b - a) @ np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
        r = self.r
        L = np.linalg.norm(b - a)
        ph = r.random() * 6
        r0 = [a + M @ np.array([math.cos(t) * w * .8, 0, -math.sin(t) * w * .8]) for t in ph + np.arange(n) * 2 * PI / n]
        r1 = [a + M @ np.array([math.cos(t) * w, L * tip * r.uniform(.82, 1.1), -math.sin(t) * w]) for t in ph + np.arange(n) * 2 * PI / n]
        for j in range(n):
            m = (j + 1) % n
            k = r.uniform(.8, 1.25)
            o = (r0[j] + r0[m]) / 2 - a
            c = [np.clip(q * k, 0, 1) for q in cols]
            self.face([r0[j], r0[m], r1[m], r1[j]], [c[0], c[0], c[1], c[1]], em, n=o)
            self.face([r1[j], r1[m], b], [mix(c[1], c[2], .5), mix(c[1], c[2], .5), c[2]], em, n=o + (b - a) * .2)

    # ---- small life ---------------------------------------------------
    def tuft(self, c, h=.45, n=5, col=(lin("#B98F52"), lin("#8E6B46"))):
        """Dead grass through the snow."""
        if self.lod:
            return
        c, r = np.asarray(c, float), self.r
        for i in range(n):
            a = r.uniform(0, 6.3)
            d = np.array([math.cos(a), 0, math.sin(a)])
            s = np.array([-d[2], 0, d[0]]) * .018
            p = c + d * r.uniform(0, .08)
            t = p + d * r.uniform(.05, .22) + UP * h * r.uniform(.6, 1.1)
            self.face([p - s, p + s, t], [col[1], col[1], col[0]])
            self.face([p + s, p - s, t], [col[1], col[1], col[0]])

    def mosspatch(self, c, rx, ry, M=E, n=6):
        """Moss on a face; M's z looks away from it."""
        if self.lod:
            return
        c, r = np.asarray(c, float), self.r
        o = c + M @ np.array([0, 0, .035])
        q = [c + M @ np.array([math.cos(a) * rx * r.uniform(.6, 1.15), math.sin(a) * ry * r.uniform(.6, 1.15), .004]) for a in np.arange(n) * 2 * PI / n]
        for j in range(n):
            self.face([q[j], q[(j + 1) % n], o], self.tone(MOSS, .16), n=M[:, 2])

    def banner(self, c, w, h, yaw=0, col=RUST, mark="tree", tone=.0, both=True):
        """Hanging cloth with the pale mark on it, torn at the foot. c: middle of its upper edge. both=False: it hangs against a wall."""
        two = self.two if both else self.face
        R = rot("y", yaw)
        c = np.asarray(c, float)
        r = self.r
        put = lambda x, y, z=0: c + R @ np.array([x, y, z])
        xs, ys = (-.5, 0, .5), (0, .34, .70)
        wav = [0, .05, -.02]
        G = [[put(x * w, -h * y, wav[i] + (.04 * h if x == 0 else 0) * (i > 0) * .5) for x in xs] for i, y in enumerate(ys)]
        for i in range(2):
            for j in range(2):
                two([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], self.tone(col, .09) * (1 - .12 * i))
        t = [(-.5, .86), (-.34, .80), (-.16, .98), (0, .86), (.12, 1.0), (.33, .82), (.5, .92)]
        T = [put(x * w, -h * y, .03) for x, y in t]
        for f in ((G[2][0], T[0], T[1]), (G[2][0], T[1], T[2], T[3], G[2][1]), (G[2][1], T[3], T[4], T[5], G[2][2]), (G[2][2], T[5], T[6])):
            two(f, self.tone(col, .08) * .82)
        if not self.lod:
            s = min(w * .36, h * .20)
            for k in (1, -1) if both else (1,):
                self.strokes([[(x * s, y * s) for x, y in l] for l in MARKS[mark]], s * .13, mix(P.IVORY, col, .12), R @ (E if k > 0 else rot("y", 180)), put(0, -h * .40, .05 + .022 * h if k > 0 else .0), lift=.004)

    def pennant(self, c, L, h, yaw=0, col=RUST):
        """Flag streaming from its pole at c, along local +x."""
        R = rot("y", yaw)
        c = np.asarray(c, float)
        xs = [0, .22, .45, .68, .86, 1.0]
        ct = [(0, 0, 1.0), (.02, .06, .92), (-.05, -.05, .80), (-.02, .07, .62), (-.10, -.04, .42), (-.07, .05, .10)]
        q = [(c + R @ np.array([x * L, y * L + k * h / 2, z * L]), c + R @ np.array([x * L, y * L - k * h / 2, z * L])) for x, (y, z, k) in zip(xs, ct)]
        for i in range(5):
            self.two([q[i][1], q[i + 1][1], q[i + 1][0], q[i][0]], self.tone(col, .10) * (1.05 if i % 2 else .9))

    def lantern(self, c, s=1.0, em=1.0):
        """Hangs from c by its ring; the flame's middle is .30 s below."""
        c = np.asarray(c, float)
        n = 4 if self.lod else 5
        if not self.lod:
            self.pole([c, c - UP * .08 * s], .010 * s, IRON, 3, cap=False)
        y = lambda k: c - UP * k * s
        self.lathe([(.10 * s, .0, IRON), (.012 * s, .12 * s, IRON_L)], n, t=y(.20), col=IRON, cap0=True, cap1=False)
        self.lathe([(.058 * s, 0, mix(LANTERN, RUST, .2)), (.078 * s, .09 * s, FLAME), (.066 * s, .20 * s, LANTERN)], n, t=y(.40), em=em, shine=.06, cap0=False, cap1=False)
        self.lathe([(.09 * s, 0), (.095 * s, .045 * s)], n, t=y(.44), col=IRON)


def area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


def inset(poly, d):
    """Polygon (counter-clockwise) with every edge moved in by d."""
    n, out = len(poly), []
    for i in range(n):
        a, b = unit(poly[i] - poly[i - 1]), unit(poly[(i + 1) % n] - poly[i])
        na, nb = np.array([-a[1], a[0]]), np.array([-b[1], b[0]])
        m = unit(na + nb)
        out.append(poly[i] + m * d / max(.45, m @ na))
    return np.array(out)


def ngon(n, r, ph=0.0, sx=1.0, sy=1.0):
    return [(math.cos(ph + 2 * PI * i / n) * r * sx, math.sin(ph + 2 * PI * i / n) * r * sy) for i in range(n)]


def circle(cx, cy, r, n=10):
    return [(cx + math.cos(2 * PI * i / n) * r, cy + math.sin(2 * PI * i / n) * r) for i in range(n)] + [(cx + r, cy)]


# The Listeners' signs, in a square of about -1..1. "listener" is the figure on the rune tablet: a head, and arms that hang like boughs.
MARKS = {
    "tree": [[(0, -1.5), (0, 1.25)], [(-.62, .25), (0, -.35)], [(.62, .25), (0, -.35)], [(-.55, .85), (0, .25)], [(.55, .85), (0, .25)], [(-.30, 1.35), (0, .85)], [(.30, 1.35), (0, .85)], [(-.35, -1.05), (0, -1.5)], [(.35, -1.05), (0, -1.5)]],
    "listener": [circle(0, 1.25, .26, 8), [(0, -1.35), (0, .92)], [(-.85, .10), (0, .86)], [(.72, .28), (0, .86)], [(-.62, -.38), (0, .22)], [(.66, -.30), (0, .22)], [(-.58, -1.02), (0, -.42)], [(.54, -.92), (0, -.42)]],
    "ear": [[(-.5, -.9), (-.5, .3), (0, 1.1), (.5, .3), (.5, -.9)], [(0, -.9), (0, .45)]],
    "wave": [[(-.8, -.2), (-.4, .25), (0, -.2), (.4, .25), (.8, -.2)], [(-.8, -.8), (-.4, -.35), (0, -.8), (.4, -.35), (.8, -.8)], [(0, .1), (0, 1.0)]],
    "gate": [[(-.7, -1), (-.7, .4), (0, 1.0), (.7, .4), (.7, -1)], [(-.35, -.3), (0, .2)], [(.35, -.3), (0, .2)], [(0, -1), (0, .55)]],
    "still": [[(0, -1), (0, 1)], [(-.5, .5), (.5, .5)], [(-.5, -.5), (.5, -.5)]],
    "bell": [[(-.6, -.6), (-.35, .5), (0, .8), (.35, .5), (.6, -.6), (-.6, -.6)], [(0, -.6), (0, -1.05)]],
    "peak": [[(-1.1, -.5), (-.35, .65), (0, .1), (.3, .45), (1.1, -.5)]],
    "sun": [circle(0, 0, .34, 8)] + [[(math.cos(a) * .52, math.sin(a) * .52), (math.cos(a) * .95, math.sin(a) * .95)] for a in np.arange(8) * PI / 4],
    "tri": [[(-.5, -.42), (.5, -.42), (0, .5), (-.5, -.42), (.5, -.42)]],
    "ring": [circle(0, 0, .45, 8)],
}


class Place:
    """One model: the mesh, its moving parts, its collision, its named points."""

    def __init__(self, seed=1, lod=False):
        self.lod = lod
        self.m = Shape(seed, lod)
        self.seed = seed
        self.parts = {}
        self.points = {}
        self.solid = Mesh()
        self.part_solid = {}
        self.fires = []         # (position, reach): what the painter lets light fall from
        self._in = []

    def part(self, name, pivot, M=E):
        """A piece of its own, built in the same space; its node stands at pivot (turned by M)."""
        if self.lod:        # from afar it is all one piece
            return self.m
        s = Shape(self.seed + 31 * (len(self.parts) + 1))
        self.parts[name] = (s, np.asarray(pivot, float), M)
        return s

    def inside(self, fn, m=None):
        """What fn draws lies indoors: no snow light, but firelight. Left out of the far model."""
        if self.lod:
            return
        m = self.m if m is None else m
        n = len(m.f)
        fn()
        for i in range(n, len(m.f)):
            m.warm[i] = 1

    # ---- collision ----------------------------------------------------
    def wall(self, c, s, M=None, part=None):
        self._solid(part).box(np.asarray(c, float), s, SNOW, M)

    def ramp(self, a, b, w, th=.3):
        """Walkable slab whose top runs from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        M = frame(b - a)
        self.solid.box((a + b) / 2 - M[:, 1] * th / 2, (w, th, np.linalg.norm(b - a)), SNOW, M)

    def lump(self, pts):
        s = Shape(1)
        s.hull(pts, SNOW)
        self.solid.merge(s)

    def _solid(self, part):
        return self.solid if part is None else self.part_solid.setdefault(part, Mesh())

    # ---- bake and save ------------------------------------------------
    def _light(self, m, cold):
        """Firelight painted onto everything indoors, and the glow that keeps rooms readable."""
        w = lin("#FFBF7C")
        for i in m.warm:
            idx, cs, es, sg = m.f[i]
            nc, ne = [], []
            for k, c, e in zip(idx, cs, es):
                if e > .5:
                    nc.append(c)
                    ne.append(e)
                    continue
                g = 0.0
                for q, r in self.fires:
                    d = np.linalg.norm(m.v[k] - q) / r
                    g += math.exp(-d * d * 1.4)
                g = min(g, 1.0)
                nc.append(np.minimum(mix(c * mix(np.ones(3), lin("#C4D0EA"), cold), mix(c, w, .18) * w * 1.7, g), 1))
                ne.append(.08 + .38 * g)
            m.f[i] = (idx, nc, ne, sg)

    def save(self, path, name, gen, dist=1.0, strength=.60, ground=0.0, rays=36, tone=.07, cold=.5, floor=.0):
        def hand(v, n, c):
            return np.clip(c * (1 + tone * n[1]) * mix(np.ones(3), np.array([.94, .98, 1.07]), max(0.0, -n[1]) * .8), 0, 1)
        g = Glb(gen)
        mat = g.material("vertex_paint")
        everything = {None: (self.m, np.zeros(3), E), **self.parts}
        tris, root = 0, None
        for k, (m, piv, M) in everything.items():
            self._light(m, cold)
            occ = Mesh()
            for j, (o, _, _) in everything.items():
                if j != k:
                    occ.merge(o)
            p, n, c, t, _ = m.bake(dist=dist, strength=strength, ground=ground, rays=rays, occ=occ if occ.f else None, colour=hand, floor=floor)
            dark = (c[:, 0] > .03) & (c[:, 0] < .15) & (c[:, 0] > 2.2 * c[:, 1])      # red paint in deep shade goes brown, never to the red that is kept for blood
            c[dark, 1] = np.maximum(c[dark, 1], np.maximum(5.2 / 255, c[dark, 0] * .24))
            p, n = (p - piv) @ M, n @ M
            nm = name if k is None else k
            i = g.mesh(nm, p, n, c, t, mat)
            if k is None:
                root = g.node(name, mesh=i)
            else:
                kw = dict(translation=[float(x) for x in piv])
                if not np.allclose(M, E):
                    kw["rotation"] = quat(M)
                self.parts[k] = (m, piv, M)
                node = g.node(k, parent=root, mesh=i, **kw)
                if k in self.part_solid:
                    self._shell(g, k, self.part_solid[k], node, piv, M)
            tris += len(t)
        if self.solid.f and not self.lod:
            self._shell(g, name, self.solid, root)
        for k, v in self.points.items():
            if not self.lod:
                g.node(k, parent=root, translation=[float(x) for x in v])
        g.save(path)
        return tris

    @staticmethod
    def _shell(g, name, m, parent, piv=np.zeros(3), M=E):
        """Collision needs no colour and no split corners."""
        pos, idx, seen = [], [], {}
        for f in m.f:
            q = np.array([m.v[i] for i in f[0]])
            n = np.cross(q[1] - q[0], q[2] - q[0])
            for (a, b), c in triangulate(q, n):
                t = []
                for j in (a, b, c):
                    v = (q[j] - piv) @ M
                    k = tuple(np.round(v, 4))
                    if k not in seen:
                        seen[k] = len(pos)
                        pos.append(v)
                    t.append(seen[k])
                if len(set(t)) == 3:
                    idx.append(t)
        pos = np.array(pos)
        nrm = np.array([unit(v - pos.mean(0)) for v in pos])
        g.node(name + "-colonly", parent=parent, mesh=g.mesh(name + "-colonly", pos, nrm, None, np.array(idx), None))


def quat(M):
    from mathutils import Matrix
    q = Matrix([list(map(float, r)) for r in M]).to_quaternion()
    return [q.x, q.y, q.z, q.w]


__all__ = ["PI", "UP", "E", "lin", "mix", "np", "math", "P", "rot", "euler", "ring", "unit", "frame", "Shape", "Place", "area", "inset", "ngon", "circle", "MARKS", "SNOW", "SNOW_SIDE", "SNOW_LOW", "ICE", "ICE_PALE",
           "ICE_DEEP", "LANTERN", "FLAME", "RUST", "RUST_D", "RUNE", "RUNE_D", "ROCK", "SLATE", "DEEP", "WOOD", "WOOD_D", "GREY_WOOD", "RED", "MOSS", "EDGE", "BRASS", "BRASS_L", "BRASS_D", "IRON", "IRON_L", "IRON_D",
           "BONE", "BONE_D", "STRAW"]
