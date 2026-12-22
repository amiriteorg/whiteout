"""What is left when a Still One breaks: 8-12 chunks that together fill the body it was. The outside is the figure's own cloth, sampled from
the finished model; inside it is pale ice with dried red frozen into the core. Each chunk is a child node with its origin at its own centre."""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from wo.glb import Glb
from chars.sculpt import Sculpt, lin, dk, lt, mix, rnd

RED = lin("#48151E")                                # dried blood, exactly; nothing else in the game uses it
ICE, ICE_M, ICE_D = lin("#CDE9F3"), lin("#9CCBDF"), lin("#6E9FC0")
GLOW = .10
EAR = lin("#8D93A8")


class Skin:
    """The body without its limbs and loose parts, seen from outside."""
    SKIP = ("upper_", "lower_", "hand", "foot", "rime", "blade", "horn", "scarf", "ice", "stone")

    def __init__(self, S, skip=()):
        f = [q for q in S.split().f if not max(S.w[q[0][0]] or {"": 1}, key=(S.w[q[0][0]] or {"": 1}).get).startswith(self.SKIP + tuple(skip))
             and np.abs(np.asarray(q[1][0], float) / max(np.asarray(q[1][0], float).max(), 1e-6) - EAR / EAR.max()).max() > .02]      # the ears are added as splinters
        self.f = f
        self.tree = BVHTree.FromPolygons([Vector(v) for v in S.v], [q[0] for q in f])

    def hit(self, a, y, ax=(0, 0)):
        d = np.array([math.sin(a), 0, math.cos(a)])
        o = np.array([ax[0], y, ax[1]]) + d * 4
        h = self.tree.ray_cast(Vector(o), Vector(-d), 4)
        if h[0] is None:
            h = self.tree.find_nearest(Vector(np.array([ax[0], y, ax[1]]) + d * .2))
        return np.array(h[0]), np.mean(np.asarray(self.f[h[2]][1], float).reshape(-1, 3), 0)


class Chunk:
    whole = False                                   # a crown or a lance: it breaks off, it has no inside

    def __init__(self):
        self.v, self.f = [], []                     # f: (a, b, c, colour, emission)

    def pt(self, p):
        self.v.append(np.asarray(p, float))
        return len(self.v) - 1

    def tri(self, a, b, c, col, e=0.0):
        if len({a, b, c}) == 3:
            self.f.append((a, b, c, np.asarray(col, float), e))

    def quad(self, a, b, c, d, col, e=0.0, col2=None):
        self.tri(a, b, c, col, e)
        self.tri(a, c, d, col if col2 is None else col2, e if col2 is None else 0.0)

    def take(self, m):
        """A finished sculpt as it is (antler, lance)."""
        m.split()
        s = len(self.v)
        self.v += [np.asarray(p, float) for p in m.v]
        for idx, cs, es, _ in m.f:
            for i in range(1, len(idx) - 1):
                self.f.append((s + idx[0], s + idx[i], s + idx[i + 1], np.asarray(cs[0], float), es[0]))

    def arrays(self, rg):
        V = np.array(self.v)
        T = np.array([q[:3] for q in self.f])
        c = V.mean(0)
        if np.einsum("ij,ij->i", V[T[:, 0]] - c, np.cross(V[T[:, 1]] - c, V[T[:, 2]] - c)).sum() < 0:
            T = T[:, [0, 2, 1]]
        lo, hi = V[T].reshape(-1, 3).min(0), V[T].reshape(-1, 3).max(0)
        at = (lo + hi) / 2
        P = (V - at)[T]
        N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        C = np.zeros((len(T), 3, 4))
        for i, q in enumerate(self.f):
            red = q[3] is RED or np.allclose(q[3], RED)
            k = 1.0 if red else (1 + rg.uniform(-.06, .06) + .08 * N[i, 1])       # the red is a locked colour: it is not touched
            C[i, :, :3], C[i, :, 3] = np.clip(q[3] * k, 0, 1), 1 - q[4]
        return P.reshape(-1, 3), np.repeat(N, 3, 0), C.reshape(-1, 4), np.arange(3 * len(T)).reshape(-1, 3), at


def _core(c, rim, mid, pts, rg):
    """Fracture faces: from the edge of the cloth (rim) over pale ice (mid) to the core, where the red is. pts: one or two core points."""
    n = len(rim)
    for i in range(n):
        j = (i + 1) % n
        tint = (ICE, ICE_M, ICE, ICE_D)[i % 4]
        if i % 5 == 2:                              # a vein runs out towards the cloth
            c.quad(rim[i], rim[j], mid[j], mid[i], tint, GLOW, RED)
        else:
            c.quad(rim[i], rim[j], mid[j], mid[i], tint, GLOW)
    of = [min(range(len(pts)), key=lambda k: np.linalg.norm(c.v[m] - c.v[pts[k]])) for m in mid]
    for i in range(n):
        j = (i + 1) % n
        a = (RED, ICE_D, mix(ICE_D, RED, .35), RED, ICE_M)[i % 5]
        c.tri(mid[i], mid[j], pts[of[j]], a)
        if of[i] != of[j]:
            c.tri(mid[i], pts[of[j]], pts[of[i]], RED if i % 2 else ICE_D)


def wedge(sk, a0, a1, y0, y1, rows, cols, edge, rg, ax=(0, 0)):
    """One piece of the wall of the body between two angles and two heights, and the ice behind it."""
    c = Chunk()
    g = np.zeros((rows + 1, cols + 1), int)
    for i in range(rows + 1):
        for j in range(cols + 1):
            u, w = j / cols, i / rows
            a = a0 + (a1 - a0) * u + edge(1, a0 if u < .5 else a1, y0 + (y1 - y0) * w) * (abs(u - .5) == .5) * (0 < i < rows)
            y = y0 + (y1 - y0) * w
            if i in (0, rows):
                y += edge(0, a, y0 if i == 0 else y1)
            g[i, j] = c.pt(sk.hit(a, y, ax)[0])
    for i in range(rows):
        for j in range(cols):
            m = np.mean([c.v[k] for k in (g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j])], 0)
            col = sk.hit(math.atan2(m[0] - ax[0], m[2] - ax[1]), m[1], ax)[1]
            c.quad(g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j], col)
    rim = list(g[0, ::-1]) + list(g[1:, 0]) + list(g[rows, 1:]) + list(g[1:-1, cols][::-1])
    ym = (y0 + y1) / 2
    am = (a0 + a1) / 2
    d = np.array([math.sin(am), 0, math.cos(am)])
    o = np.array([ax[0], 0, ax[1]])
    mid = []
    for k in rim:
        p = c.v[k]
        r = (p - o) * [1, 0, 1]
        s = rg.uniform(.50, .66)
        mid.append(c.pt(o + r * s + [0, ym + (p[1] - ym) * rg.uniform(.84, .97), 0]))
    rad = np.mean([np.linalg.norm((c.v[k] - o) * [1, 0, 1]) for k in rim])
    pts = [c.pt(o + d * rad * rg.uniform(.16, .26) + [0, ym + (yy - ym) * rg.uniform(.45, .62), 0]) for yy in (y0, y1)]
    _core(c, rim, mid, pts, rg)
    return c


def cap(sk, y0, y1, top, sides, edge, rg, ax=(0, 0), more=None):
    """The head of the figure: a closed piece, broken off below."""
    c = Chunk()
    ys = (y0, y0 + (y1 - y0) * .55, y1)
    g = np.array([[c.pt(sk.hit(2 * math.pi * (j + .5) / sides, y + (edge(0, 2 * math.pi * (j + .5) / sides, y0) if i == 0 else 0), ax)[0]) for j in range(sides)] for i, y in enumerate(ys)])
    e = c.pt(top)
    for i in range(3):
        for j in range(sides):
            k = (j + 1) % sides
            if i < 2:
                m = np.mean([c.v[q] for q in (g[i, j], g[i, k], g[i + 1, k], g[i + 1, j])], 0)
                c.quad(g[i, j], g[i, k], g[i + 1, k], g[i + 1, j], sk.hit(math.atan2(m[0] - ax[0], m[2] - ax[1]), m[1], ax)[1])
            else:
                c.tri(g[2, j], g[2, k], e, sk.hit(2 * math.pi * (j + 1) / sides, ys[2], ax)[1])
    rim = [int(q) for q in g[0, ::-1]]
    o = np.array([ax[0], 0, ax[1]])
    mid = [c.pt(o + (c.v[k] - o) * [1, 0, 1] * rg.uniform(.5, .68) + [0, y0 - .03 * (y1 - y0) + rg.uniform(-.05, .10) * (y1 - y0), 0]) for k in rim]
    p = c.pt(o + [0, y0 + .10 * (y1 - y0), 0])
    _core(c, rim, mid, [p], rg)
    for tri, col in (more or ()):
        i = [c.pt(q) for q in tri]
        for a, b, d in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
            c.tri(i[a], i[b], i[d], col)
    return c


def spike(base, tip, w, col):
    """Three-sided splinter: an ear, a tine."""
    b, t = np.asarray(base, float), np.asarray(tip, float)
    d = (t - b) / np.linalg.norm(t - b)
    u = np.cross(d, [0, 0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    s = np.sign((np.cross(u, v)) @ d)
    return [b + u * w, b + (-u * .5 + v * .8 * s) * w, b + (-u * .5 - v * .8 * s) * w, t], col


def edges(seed, dy, da):
    """Jagged borders that two neighbours share: the same place always gives the same offset."""
    def f(kind, a, y):
        a = a % (2 * math.pi)
        h = math.sin(round(a * 90) * 12.9898 + round(y * 400) * 78.233 + kind * 37.7 + seed) * 43758.5453
        return ((h - math.floor(h)) * 2 - 1) * (da if kind else dy)
    return f


def save(path, name, chunks, seed, scale=1.0):
    g = Glb("WHITEOUT tools/art/enemies")
    rg = rnd(seed)
    top = g.node(name)
    mat = g.material("character")
    tris = verts = 0
    note = {}
    for i, c in enumerate(chunks):
        p, n, col, t, at = c.arrays(rg)
        nm = "chunk_%02d" % (i + 1)
        g.node(nm, top, mesh=g.mesh(nm, p * scale, n, col, t, mat), translation=[float(x) for x in at * scale])
        tris, verts = tris + len(t), verts + len(p)
        note[nm] = dict(size=[round(float(x), 3) for x in np.ptp(p, 0) * scale], at=[round(float(x), 3) for x in at * scale], **({"whole": True} if c.whole else {}))
    g.save(path)
    return dict(kind="shards", triangles=tris, vertices=verts, materials=1, bones=0, chunks=note)


D = math.radians


def still(path):
    from chars import others
    rig, S, st = others.sentinel()
    sk, E, rg = Skin(S), edges(3, .035, .16), rnd(31)
    o = rig.J["head"] + np.array([0, -.022, .012])
    H = .238
    q = lambda x, y, z: o + np.array([x, y, z]) * H
    C = [cap(sk, 1.44, 1.66, q(0, 1.20, .02), 6, E, rg, (0, .01), [spike(q(s * .40, .50, .22), q(s * 1.28, .98, -.02), .032, EAR) for s in (1, -1)])]
    for a0, a1 in ((-62, 62), (62, 180), (180, 298)):
        C.append(wedge(sk, D(a0), D(a1), 1.14, 1.42, 2, 3, E, rg))
    for a0, a1 in ((-20, 100), (100, 220), (220, 340)):
        C.append(wedge(sk, D(a0), D(a1), .76, 1.14, 2, 3, E, rg))
    for a0, a1 in ((-50, 45), (45, 140), (140, 222), (222, 310)):
        C.append(wedge(sk, D(a0), D(a1), .10, .76, 2, 3, E, rg))
    return save(path, "shards_still", C, 5)


def warden(path):
    from chars import others
    rig, S, st = others.warden()
    sk, E, rg = Skin(S), edges(8, .045, .16), rnd(77)
    bone = lin("#B9A999")
    o = rig.J["head"] + np.array([0, -.022, .012])
    H = .262
    q = lambda x, y, z: o + np.array([x, y, z]) * H
    C = [cap(sk, 1.76, 1.95, q(0, 1.22, .02), 6, E, rg, (0, .01), [spike(q(s * .40, .50, .22), q(s * 1.32, 1.0, -.02), .036, EAR) for s in (1, -1)])]
    for a0, a1 in ((-62, 62), (62, 180), (180, 298)):
        C.append(wedge(sk, D(a0), D(a1), 1.36, 1.73, 2, 3, E, rg))
    for a0, a1 in ((-20, 100), (100, 220), (220, 340)):
        C.append(wedge(sk, D(a0), D(a1), .86, 1.36, 2, 3, E, rg))
    for a0, a1 in ((-60, 60), (60, 180), (180, 300)):
        C.append(wedge(sk, D(a0), D(a1), .12, .86, 2, 3, E, rg))
    # the crown and the lance break off whole
    m = Sculpt()
    m.pole([q(.30, 1.10, .34), q(.80, 1.62, -.02), q(.92, 2.02, .02), q(.84, 2.40, .14)], [.026, .021, .015, .004], bone, 4)
    m.pole([q(.52, 1.34, .16), q(.60, 1.78, .60)], [.018, .003], bone, 3)
    m.pole([q(.80, 1.62, -.02), q(1.30, 2.00, -.06)], [.017, .003], dk(bone, .1), 3)
    c = Chunk()
    c.whole = True
    c.take(m)
    C.append(c)
    m = Sculpt()
    m.pole([(0, .30, 0), (0, .92, 0)], [.017, .017], lin("#5B4A48"), 5)
    for a in (0, 90):
        n = np.array([math.sin(D(a)), 0, math.cos(D(a))])
        for s in (1, -1):
            m.clump([[0, .86, 0], [0, 1.06, 0], [0, 1.46 - .1 * (a > 0), 0]], [.03, .085, 0], [.012, .020, 0], n * s, ICE if s > 0 else ICE_M, back=False)
    c = Chunk()
    c.whole = True
    c.take(m)
    c.v = [p + [-.36, 1.22, .32] for p in c.v]
    C.append(c)
    return save(path, "shards_warden", C, 6)


def build(name, path):
    if name == "shards_first":
        from . import first
        return first.shards(path)
    return dict(shards_still=still, shards_warden=warden)[name](path)
