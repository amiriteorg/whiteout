"""What was here before anyone: the sealed sanctuary and eyrie, their doors, the owl's perch, and the ice that answers.
Oversized dark stone, worn round, leaning, half drowned in snow. Cyan where it is still awake (COLOR_0 alpha = 1 - emission).
+Z is the front; angles in degrees; metres."""
import math
import random
import numpy as np
from wo import palette as P
from wo.build import B
from wo.glb import Glb
from wo.mesh import Mesh, convex, rot, euler

GEN = "tools/art/ancient.py"
PI = math.pi
OLD = P.lin("#6C6F85")
OLD_DARK = P.lin("#4E526A")
OLD_LIGHT = P.lin("#8F90A2")
OLD_WARM = P.lin("#877D79")
LICHEN = P.lin("#8C9A84")
RUNE = P.lin("#8FF2F4")
RUNE_CORE = P.lin("#D8FFFB")
VEIN = P.lin("#4FC4D6")
CRYSTAL = P.lin("#74DEDC")
CRYSTAL_DEEP = P.lin("#3AAEC0")
CRYSTAL_PALE = P.lin("#DDFBF6")
FALL = P.lin("#7CCFE4")
FALL_DEEP = P.lin("#3C93BC")
FALL_PALE = P.lin("#D6F1F7")
DOOR_W, DOOR_SPRING = 1.8, 2.7          # half width and springing of the sealed openings: 3.6 m wide, 4.5 m to the crown


class Part:
    """A mesh with convex colliders, in its own local space."""
    def __init__(self, seed=1):
        self.m, self.hulls, self.skin, self.rnd = Mesh(), [], [], random.Random(seed)          # skin: triangles that carry, for what is not convex

    # ---- colliders
    def hull(self, pts, faces=None):
        """Without faces: whatever is needed to wrap the points."""
        self.hulls.append(convex(pts) if faces is None else (np.asarray(pts, float), faces))

    def solid(self, c, s, M=None):
        b = Mesh()
        b.box(c, s, P.SNOW, M)
        self.hull(b.v, [f[0] for f in b.f])

    def prism(self, poly, z0, z1):
        """Convex x,y polygon (counter-clockwise from +Z) pushed from z0 to z1."""
        n = len(poly)
        v = [(x, y, z1) for x, y in poly] + [(x, y, z0) for x, y in poly]
        self.hull(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])

    def merge(self, o, M=None, t=(0, 0, 0)):
        M = np.eye(3) if M is None else M
        self.m.merge(o.m, M, t)
        for v, f in o.hulls:
            self.hull(v @ np.asarray(M).T + np.asarray(t, float), f)
        return self

    # ---- stone
    def tone(self, dark=0.0):
        r = self.rnd.random()
        c = P.mix(OLD, OLD_LIGHT, r) if r < .55 else P.mix(OLD, OLD_WARM, r) if r < .85 else P.mix(OLD, OLD_DARK, .5)
        return P.mix(c, OLD_DARK, dark)

    def block(self, c, s, M=None, worn=.05, col=None, bevel=None, solid=False, snow=0.0, taper=(1, 1), dark=0.0):
        """One great stone: no two edges parallel any more. snow: depth of what lies on it."""
        col = self.tone(dark) if col is None else col
        b = Mesh()
        s = np.asarray(s, float)
        if bevel is None:
            b.box((0, 0, 0), s, col, None, taper)
        else:
            b.box((0, 0, 0), s, col, None, taper, bevel=bevel)
        w = worn * min(s)
        b.v = [p + np.array([self.rnd.uniform(-w, w) for _ in range(3)]) for p in b.v]
        M = np.eye(3) if M is None else M
        self.m.merge(b, M, c)
        if snow:
            self.snow(np.asarray(c, float) + M @ np.array([0, s[1] / 2, 0]), (s[0] * taper[0] * .98, snow, s[2] * taper[1] * .98), M)
        if solid:          # with most of the snow on it: that is what feet come down on
            self.solid(np.asarray(c, float) + M @ np.array([0, snow * .4, 0]), s + [0, snow * .8, 0], M)

    def snow(self, c, s, M=None, firm=False):
        """A pillow of snow standing on c. firm: a heap on the ground that holds whoever steps on it."""
        c = np.asarray(c, float)
        M = np.eye(3) if M is None else M
        b = Mesh()
        x, z, h = s[0] / 2, s[2] / 2, s[1]
        j = lambda: self.rnd.uniform(.94, 1.05)
        low = b.add_v([(-x * j(), -.02, -z * j()), (x * j(), -.02, -z * j()), (x * j(), -.02, z * j()), (-x * j(), -.02, z * j())])
        k = max(.35, 1 - .9 * h / min(x, z, 1e9) * .8)
        kz = max(.35, 1 - .7 * h / z)
        kx = max(.35, 1 - .7 * h / x)
        top = b.add_v([(-x * kx * j(), h * j(), -z * kz * j()), (x * kx * j(), h * j(), -z * kz * j()), (x * kx * j(), h * j(), z * kz * j()), (-x * kx * j(), h * j(), z * kz * j())])
        lo = P.mix(P.SNOW, P.SNOW_DEEP, .35)
        for i in range(4):
            n = (i + 1) % 4
            b.add_f([low + n, low + i, top + i, top + n], [lo, lo, P.SNOW, P.SNOW], 1)
        b.add_f([top + 3, top + 2, top + 1, top], P.SNOW, 1)
        b._sg = 1
        self.m.merge(b, M, c)
        if firm:
            self.hull([np.asarray(M) @ q + c for q in b.v])

    def bank(self, a, b, h, reach):
        """Snow the wind has packed against a wall from a to b (plan; the open air on the right of travel)."""
        k = B(self.rnd.randrange(1000))
        k.banked(a, b, h, reach)
        self.m.merge(k.m, np.eye(3), (0, -.12, 0))
        for v, f in k.hulls:
            self.hull(np.asarray(v, float) - [0, .12, 0], f)

    def icicles(self, a, b, n, L=.8, out=(0, 0, 1)):
        """A fringe hanging from the edge a..b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        for i in range(n):
            t = (i + self.rnd.uniform(.2, .8)) / n
            p = a + (b - a) * t
            l = L * self.rnd.uniform(.35, 1.0) * (1.25 if self.rnd.random() < .2 else 1)
            r = .05 + .07 * l
            self.spike(p + [0, .06, 0], p - [0, l, 0], r, FALL, FALL_PALE, em=.30)

    def spike(self, a, b, r, col, tip, n=3, em=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        u = np.cross(d, [0.0, 0, 1]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        q = self.m.add_v([a + (u * math.cos(2 * PI * i / n) + w * math.sin(2 * PI * i / n)) * r for i in range(n)])
        t = self.m.add_v([b])
        for i in range(n):
            self.m.add_f([q + i, q + (i + 1) % n, t], [col, col, tip], 0, em)

    def column(self, x, z, h, r=.55, base=True, cap=True, lean=0.0, drums=None, dark=0.0):
        """Eight-sided drums that no longer sit true. Returns the top."""
        y, n = -.4, drums or max(1, round(h / 1.45))
        c = np.array([x, 0, z], float)
        az = self.rnd.uniform(0, 6.28)
        if base:
            self.block((x, .12, z), (r * 2.7, .75, r * 2.7), rot("y", self.rnd.uniform(-6, 6)), dark=.3)
            y = .45
        dh = (h - y) / n
        for i in range(n):
            o = np.array([math.cos(az) * lean * y / 6, 0, math.sin(az) * lean * y / 6]) + [self.rnd.uniform(-.04, .04), 0, self.rnd.uniform(-.04, .04)]
            ph, k = self.rnd.uniform(-.12, .12), 1 - .10 * i / max(n, 1)
            ring_ = lambda yy, rr: np.array([[x + o[0] + rr * math.cos(ph + PI * (2 * q + 1) / 8), yy, z + o[2] - rr * math.sin(ph + PI * (2 * q + 1) / 8)] for q in range(8)])
            col = self.tone(dark)
            top = i == n - 1 and not cap
            ys = [y + .02, y + dh - (.22 if top else .02)]
            r1 = ring_(ys[1], r * (k - .02))
            if top:                                   # sheared off
                r1[:, 1] += [.34 * math.cos(PI * q / 4 + az) for q in range(8)]
            self.m.loft([ring_(ys[0], r * k), r1], [P.mix(col, OLD_DARK, .25), col], smooth=False, cap0=False)
            y += dh
        if cap:
            self.block((x + o[0], h + .18, z + o[2]), (r * 2.35, .40, r * 2.35), rot("y", self.rnd.uniform(-5, 5)))
            self.block((x + o[0], h + .52, z + o[2]), (r * 2.8, .32, r * 2.8), rot("y", self.rnd.uniform(-5, 5)))
        self.solid((x, h / 2 + (.3 if cap else 0), z), (r * 1.85, h + (.7 if cap else 0), r * 1.85))
        return h + (.68 if cap else -.1)

    def arch(self, cx, y0, r0, r1, z, T, n=9, skip=(), solid_to=None, dark=0.0):
        """Voussoirs round an opening; with solid_to, colliders fill everything between the curve and that height."""
        for i in range(n):
            if i in skip:
                continue
            a = PI * (i + .5) / n
            c = (cx + math.cos(a) * (r0 + r1) / 2, y0 + math.sin(a) * (r0 + r1) / 2, z)
            self.block(c, (r1 - r0, PI * (r0 + r1) / 2 / n * .985 * (r1 / (r0 + r1) * 1.0 + .5), T * self.rnd.uniform(.97, 1.08)), rot("z", math.degrees(a)), .03, taper=(1, 1), dark=dark)
        if solid_to is not None:
            self.spandrel(cx, y0, r0, z, T, solid_to)

    def spandrel(self, cx, y0, r, z, T, top, n=8):
        for i in range(n):
            a, b = PI * i / n, PI * (i + 1) / n
            p, q = (cx + math.cos(a) * r, y0 + math.sin(a) * r), (cx + math.cos(b) * r, y0 + math.sin(b) * r)
            self.prism([q, p, (p[0], top), (q[0], top)], z - T / 2, z + T / 2)

    def strip(self, pts, z, w=.05, em=.85, col=RUNE, core=True):
        """A cut line of light on a face that looks to +Z."""
        for a, b in zip(pts, pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            d = b - a
            L = np.linalg.norm(d)
            d /= L
            n = np.array([-d[1], d[0]]) * w / 2
            e = d * w * .3
            q = [a - e - n, b + e - n, b + e + n, a - e + n]
            i = self.m.add_v([(x, y, z) for x, y in q])
            self.m.add_f([i, i + 1, i + 2, i + 3], col, 0, em)
            if core:
                q = [a - n * .4, b - n * .4, b + n * .4, a + n * .4]
                i = self.m.add_v([(x, y, z + .006) for x, y in q])
                self.m.add_f([i, i + 1, i + 2, i + 3], RUNE_CORE, 0, .97)


def crystal(m, a, b, r, n, rnd, base=CRYSTAL_DEEP, mid=CRYSTAL, tip=CRYSTAL_PALE, em=.35, flat=False, foot=0, shoulder=.70):
    """A faceted shard from a to b: narrow root, belly, shoulder, off-centre point. flat: the point has broken off, leaving a step."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d /= L
    u = np.cross(d, [0.0, 0, 1]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    ph = rnd.uniform(0, 6.28)
    sq = rnd.uniform(.72, 1.0)
    rad = [rnd.uniform(.86, 1.12) for _ in range(n)]
    R = lambda t, k, tilt=0.0: [a + d * (L * t + tilt * L * math.cos(2 * PI * i / n)) + (u * math.cos(ph + 2 * PI * i / n) + w * math.sin(ph + 2 * PI * i / n) * sq) * r * k * rad[i] for i in range(n)]
    lift = lambda c: np.clip(np.asarray(c) * rnd.uniform(.80, 1.18), 0, 1)
    rows = [m.add_v(R(0, .74)), m.add_v(R(shoulder * .5, 1.0)), m.add_v(R(.93 if flat else shoulder, .92 if flat else .84, .05 if flat else .035))]
    cols = [base, mid, P.mix(mid, tip, .45)]
    ems = [em * .9, em, min(em * 1.05, .92)]
    for k in range(2):
        for i in range(n):
            j = (i + 1) % n
            q = rnd.uniform(.70, 1.12)
            c0, c1 = np.clip(cols[k] * q, 0, 1), np.clip(cols[k + 1] * q, 0, 1)
            m.add_f([rows[k] + i, rows[k] + j, rows[k + 1] + j, rows[k + 1] + i], [c0, c0, c1, c1], 0, [ems[k], ems[k], ems[k + 1], ems[k + 1]])
    if flat:
        m.add_f([rows[2] + i for i in range(n)], P.SNOW, 0, .12)
    else:
        t = m.add_v([b + (u * rnd.uniform(-.3, .3) + w * rnd.uniform(-.3, .3)) * r])
        for i in range(n):
            j = (i + 1) % n
            q = rnd.uniform(.85, 1.15)
            m.add_f([rows[2] + i, rows[2] + j, t], [np.clip(cols[2] * q, 0, 1), np.clip(cols[2] * q, 0, 1), tip], 0, [ems[2], ems[2], min(em * 1.1, .94)])
    if foot:
        s = m.add_v([a - d * foot])
        for i in range(n):
            j = (i + 1) % n
            m.add_f([rows[0] + j, rows[0] + i, s], [base, base, mid], 0, em)


# ---- 2. small pieces ---------------------------------------------------
def bloom():
    """A wall of crystal thrown up out of the snow: 5 m wide, 2.2 m high. Broken stumps on both faces make steps."""
    p = Part(5)
    r = p.rnd
    #            x     z    lean x  h     r    broken off
    big = [(-1.95, .02, -.42, 1.45, .36, 0), (-1.25, -.08, -.30, 2.02, .44, 0), (-.48, .10, -.10, 1.72, .42, 1), (.10, -.10, .06, 2.20, .46, 0), (.82, .06, .22, 1.92, .44, 0),
           (1.45, -.06, .34, 1.50, .40, 1), (2.02, .04, .46, 1.22, .32, 0)]
    for x, z, lx, h, rr, fl in big:
        crystal(p.m, (x, -.12, z), (x + lx * h * .8, h, z + r.uniform(-.12, .12)), rr, 6, r, flat=bool(fl), em=.84)
    #        steps at knee, hip and chest, leaning out of both faces
    for x, z, h, rr in ((-1.55, .62, .55, .34), (-.62, .74, .95, .36), (.42, .66, .50, .36), (1.12, .72, 1.05, .34), (-1.10, -.66, .95, .34), (-.15, -.72, .52, .36), (.72, -.64, .98, .34), (1.60, -.60, .52, .32)):
        crystal(p.m, (x, -.12, z * .72), (x + r.uniform(-.1, .1), h, z * 1.12), rr, 5, r, flat=True, em=.80)
    for i in range(26):                                 # splinters round the foot
        s = 1 if i % 2 else -1
        x = -2.45 + 4.9 * (i + .5) / 26 + r.uniform(-.1, .1)
        z = s * r.uniform(.55, .95) * math.sqrt(max(.12, 1 - (x / 2.75) ** 2))
        h = r.uniform(.22, .62)
        p.spike((x, -.06, z), (x + x * .12 + r.uniform(-.1, .1), h, z * 1.35), r.uniform(.08, .15), CRYSTAL, CRYSTAL_PALE, 3, .8)
    for i in range(9):                                  # burst snow
        a = 2 * PI * i / 9
        x, z = math.cos(a) * 2.15, math.sin(a) * .72
        p.snow((x, -.02, z), (r.uniform(.8, 1.2), r.uniform(.10, .18), r.uniform(.6, .9)), rot("y", r.uniform(0, 90)))
    p.m.map(lambda v: v * [.915, 1, 1])
    return p


def shard():
    """One crystal, 40 triangles, 0.5 m, centred: it is thrown, dropped and worn."""
    p = Part(8)
    r, n = p.rnd, 5
    R = lambda y, k: [(k * math.cos(2 * PI * i / n + y) * (1.0 if i % 2 else .82), y, k * math.sin(2 * PI * i / n + y) * .86) for i in range(n)]
    rows = [p.m.add_v(R(*q)) for q in ((-.15, .050), (-.06, .080), (.05, .088), (.14, .070))]
    a, b = p.m.add_v([(0, -.25, 0)]), p.m.add_v([(.015, .25, -.01)])
    cols = [CRYSTAL_DEEP, P.mix(CRYSTAL_DEEP, CRYSTAL, .6), CRYSTAL, P.mix(CRYSTAL, CRYSTAL_PALE, .5)]
    for i in range(n):
        j = (i + 1) % n
        q = lambda c: np.clip(np.asarray(c) * r.uniform(.8, 1.2), 0, 1)
        p.m.add_f([rows[0] + j, a, rows[0] + i], q(CRYSTAL_DEEP), 0, .8)
        for k in range(3):
            c = q(cols[k])
            p.m.add_f([rows[k] + j, rows[k] + i, rows[k + 1] + i, rows[k + 1] + j], [c, c, q(cols[k + 1]), q(cols[k + 1])], 0, .85)
        p.m.add_f([rows[3] + j, rows[3] + i, b], [q(cols[3]), q(cols[3]), CRYSTAL_PALE], 0, .92)
    return p


def leaf(side):
    """One door leaf. Local origin on its hinge; side = +1 for Left (it reaches towards +X), -1 for Right. Front face +Z."""
    p = Part(17 if side > 0 else 19)
    W, T, top = DOOR_W, .34, DOOR_SPRING
    X = lambda x: side * x                         # x measured from the hinge
    n = 6
    curve = [(W - W * math.cos(PI / 2 * i / n), top + W * math.sin(PI / 2 * i / n)) for i in range(n + 1)]
    out = [(.0, .0)] + curve + [(W - .006, 0)]     # clockwise for side > 0 seen from +Z

    def slab(poly, z0, z1, col, edge):
        q = [(X(x), y) for x, y in poly]
        if side > 0:
            q = q[::-1]
        k = len(q)
        a, b = p.m.add_v([(x, y, z1) for x, y in q]), p.m.add_v([(x, y, z0) for x, y in q])
        p.m.add_f([a + i for i in range(k)], col)
        p.m.add_f([b + i for i in range(k)][::-1], col)
        for i in range(k):
            j = (i + 1) % k
            p.m.add_f([a + j, a + i, b + i, b + j], edge)
    slab(out, -T / 2, T / 2, P.mix(OLD_DARK, OLD, .7), OLD_DARK)
    # a raised border and three sunk courses, worn
    inset = lambda d: [(d, .12 + d * .4)] + [(W - (W - d) * math.cos(PI / 2 * i / n), top + (W - d) * math.sin(PI / 2 * i / n)) for i in range(n + 1)] + [(W - .05, .12 + d * .4)]
    slab(inset(.20), T / 2 - .01, T / 2 + .035, P.mix(OLD, OLD_DARK, .05), OLD_DARK)
    slab([(.20, .06), (.20, .2), (W - .05, .2), (W - .05, .06)], T / 2, T / 2 + .07, OLD, OLD_DARK)
    for x, y, s in ((.36, .72, .16), (.36, 2.42, .16), (1.42, .42, .12)):        # iron-cold studs
        p.block((X(x), y, T / 2 + .05), (s, s, .08), rot("z", 45), .02, OLD_LIGHT)
    # the sign: half a staff, half a crown of antlers. It closes when the leaves do.
    z = T / 2 + .045
    S = lambda pts, w=.045, em=.86: p.strip([(X(W - u), v) for u, v in (pts if side < 0 else pts)], z, w, em)
    S([(.045, .34), (.045, 4.08)], .05, .92)
    S([(.05, 4.02), (.24, 3.62), (.05, 3.30)])
    S([(.05, 2.96), (.52, 3.42), (.52, 3.78)])
    S([(.30, 3.20), (.74, 3.02), (.86, 3.34)], .035)
    S([(.05, 2.62), (.46, 2.10), (.05, 1.52)])
    S([(.05, 2.30), (.22, 2.10), (.05, 1.86)], .03)
    S([(.05, 1.24), (.44, 1.62)], .035)
    S([(.05, .96), (.62, 1.44), (.62, 1.86)], .035)
    S([(.05, .50), (.34, .78)], .035)
    arc = [(1.32 * math.cos(t), top + 1.32 * math.sin(t)) for t in [PI / 2 * i / 7 for i in range(8)]]
    S([(1.32, .56), (1.32, top)] + arc[1:7], .035, .80)
    for i, t in enumerate((.22, .52, .82, 1.12, 1.38)):
        a, b = 1.40, 1.50 + .05 * (i % 2)
        S([(a * math.cos(t), top + a * math.sin(t)), (b * math.cos(t), top + b * math.sin(t))], .04)
    for y in (.95, 1.45, 1.95, 2.45):
        S([(1.40, y), (1.52, y + (.1 if int(y * 2) % 2 else -.1))], .04)
    # rime in the lower corner
    for i in range(4):
        p.spike((X(.12 + i * .16), -.04, T / 2 + .02), (X(.10 + i * .2), .55 - i * .11, T / 2 + .09), .09, FALL_PALE, P.SNOW, 3, .15)
    # the collider reaches a finger into the frame and across the seam, so nothing passes the edges
    g = .05
    poly = [(-g, -.05)] + [(W - (W + g) * math.cos(PI / 2 * i / n), top + (W + g) * math.sin(PI / 2 * i / n)) for i in range(n + 1)] + [(W + .01, -.05)]
    q = [(X(x), y) for x, y in poly]
    p.prism(q[::-1] if side > 0 else q, -T / 2, T / 2)
    return p


def perch(own=True):
    """A gallows of old stone the owl comes down to: two leaning standing stones and a beam worn hollow by claws. Beam top 3.1 m."""
    p = Part(23)
    for sx, h, lean in ((-1, 3.05, 2.5), (1, 2.82, -3.5)):
        M = rot("z", lean) @ rot("y", sx * 7)
        p.block((sx * 1.28, h * .30 - .35, 0), (.80, h * .62 + .7, .66), M, .06, taper=(.90, .9), dark=.15)
        p.block((sx * 1.24, h * .78, 0), (.68, h * .40, .56), M, .07, taper=(.84, .86))
        p.solid((sx * 1.26, h / 2 - .1, 0), (.72, h + .1, .60), M)
        p.snow((sx * 1.30, -.04, .05), (1.7, .34, 1.35), rot("y", sx * 20), firm=True)
    M = rot("z", -2.0)
    p.block((0, 2.92, 0), (3.9, .36, .46), M, .07, P.lin("#7A675C"), bevel=.09)        # a bog-black trunk, split and silver
    p.solid((0, 2.92, 0), (3.9, .36, .46), M)
    for x in (-1.72, 1.74):
        p.snow((x, 3.10 - x * .035, 0), (.46, .13, .42), M)
    for x in (-.62, -.5, -.38, .36, .48, .6):                                          # claw marks
        p.block((x, 3.06 - x * .035, .20), (.045, .16, .12), rot("z", 12), .02, P.lin("#B79C84"))
    for x in (-1.24, 1.24):                                                             # rawhide lashings
        p.block((x, 2.90 - x * .035, 0), (.24, .46, .56), M, .03, P.LEATHER_DARK)
    z = .315
    p.strip([(-1.27, .95), (-1.27, 2.05)], z + .03, .045, .85)
    p.strip([(-1.27, 1.95), (-1.44, 1.70), (-1.27, 1.42), (-1.10, 1.70), (-1.27, 1.95)], z + .03, .035, .85)
    p.strip([(-1.42, 1.12), (-1.27, 1.25), (-1.12, 1.12)], z + .03, .035, .8)
    # something always hangs from it: a feather cord and a shed quill
    p.m.tube([(.62, 2.76, .05), (.66, 2.2, .07)], [.014, .012], P.LEATHER_DARK, 3, smooth=False)
    for dx, l in ((-.03, .5), (.07, .38)):
        i = p.m.add_v([(.66 + dx, 2.22, .07), (.60 + dx * 2, 2.0, .07), (.66 + dx * 2, 2.22 - l, .08), (.72 + dx * 2, 2.0, .07)])
        for f in ((0, 1, 2, 3), (3, 2, 1, 0)):
            p.m.add_f([i + k for k in f], [P.SNOW, P.PORCELAIN, P.CHARCOAL, P.PORCELAIN])
    return p


def lay(part, pts, y, w=.06, em=.8):
    """The same cut light, on a floor."""
    q = Part(1)
    q.strip([(x, -z) for x, z in pts], 0, w, em)
    part.m.merge(q.m, rot("x", -90), (0, y, 0))


def ring_pts(r, n=18, a0=0.0, a1=360.0, c=(0, 0)):
    return [(c[0] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def lit(part, start, c, r, col=VEIN, k=.42):
    """Light that something throws on the faces added since `start`: baked, because nothing here burns."""
    m = part.m
    for i in range(start, len(m.f)):
        idx, cs, es, sg = m.f[i]
        nc, ne = [], []
        for j, cc, e in zip(idx, cs, es):
            g = k * math.exp(-(np.linalg.norm(m.v[j] - np.asarray(c)) / r) ** 2)
            nc.append(cc if e > .5 else P.mix(cc, np.asarray(col) * .9, g))
            ne.append(e if e > .5 else min(.9, e + g * 1.1))
        m.f[i] = (idx, nc, ne, sg)


def watcher(p, x, z, h, yaw, awake=False):
    """A standing figure worn down to a shoulder and a bowed head."""
    M = rot("y", yaw)
    at = lambda q: np.array([x, 0, z]) + M @ np.asarray(q, float)
    p.block(at((0, .5 + h * .36, 0)), (.86, h * .74, .62), M @ rot("x", 2), .06, taper=(.80, .8), dark=.25)
    p.block(at((0, .5 + h * .80, .02)), (.98, h * .16, .66), M, .08, taper=(.62, .7), dark=.2)
    p.block(at((0, .5 + h * .94, .12)), (.36, h * .17, .40), M @ rot("x", 16), .06, taper=(.8, .8), dark=.35)
    if awake:
        q = Part(2)
        q.strip([(-.10, 0), (-.04, 0)], 0, .045, .95)
        q.strip([(.04, 0), (.10, 0)], 0, .045, .95)
        p.m.merge(q.m, M @ rot("x", 16), at((0, .5 + h * .94, .335)))
    p.solid(at((0, .5 + h / 2, 0)), (.86, h, .62), M)


def sanctuary():
    """A hall for something larger than people, its forecourt between two broken colonnades. Door plane at z = 4, floor .5 m up, way in along +Z.
    One room, x -3.5..3.5, z -5..3.5, 4.7 m high, closed by seal_door at (0, .5, 4)."""
    p = Part(41)
    r, F = p.rnd, .5
    # ---- the shell: one solid core each, great blocks standing proud of it
    p.solid((0, 0, -.6), (9.4, 2 * F, 11.4))
    p.block((0, F - .28, -.6), (9.4, .56, 11.4), None, .02, OLD_DARK)
    for sx in (-1, 1):
        p.solid((sx * 4.05, 3.2, -1.0), (1.1, 6.4, 10.0))
        p.m.box((sx * 4.05, 2.85, -.9), (.8, 5.1, 9.0), OLD_DARK)
        for row, (y, h) in enumerate(((1.15, 1.7), (2.85, 1.65), (4.45, 1.5))):
            z = -6.05          # from the very corner, or the core shows in it
            while z < 3.0:
                L = min(r.uniform(1.9, 2.9) if z > -6 else (1.45, 2.3, 1.7)[row], 3.55 - z)
                p.block((sx * (4.05 + r.uniform(0, .10)), y, z + L / 2), (1.12, h * .985, L * .985), rot("y", r.uniform(-1.5, 1.5)), .045, dark=.15 if row == 0 else 0)
                z += L
    p.solid((0, 3.2, -5.55), (9.2, 6.4, 1.1))
    p.m.box((0, 2.85, -5.6), (7.4, 5.1, .7), OLD_DARK)
    for y, h, xs in ((1.35, 1.7, (-2.35, 0, 2.35)), (3.05, 1.65, (-2.9, -1.1, 1.0, 2.8)), (4.62, 1.45, (-2.3, 0, 2.3))):
        for x in xs:
            p.block((x, y, -5.55), (7.05 / len(xs) * .985, h * .985, 1.05), None, .045)
    # drifts against the back; what lies hidden behind the hall, at x = 0, keeps its hollow between them
    for a, c, h, reach in (((4.65, -6.1), (1.6, -6.1), 1.7, 2.0), ((-1.7, -6.1), (-4.7, -6.1), 1.35, 1.7), ((4.68, 1.0), (4.68, -6.0), 1.5, 1.7), ((-4.68, -6.0), (-4.68, -1.5), 1.1, 1.4)):
        p.bank(a, c, h, reach)
    # roof slabs, one of them broken-backed, and what forty winters left on them
    p.solid((0, 5.75, -.75), (9.3, .9, 10.7))
    for i, z in enumerate((-5.1, -3.0, -.9, 1.2, 3.1)):
        tilt = (1.0, -1.5, .5, 1.8, -1)[i]
        p.block((0, 5.62 + .05 * (i % 2), z), (10.1 + r.uniform(-.4, .4), .74, 2.06), rot("z", tilt), .06, dark=.1)
    for i, (x, z, w, d, h) in enumerate(((-1.6, -3.4, 6.4, 4.6, .72), (2.4, -2.0, 5.0, 5.2, .58), (-1.2, .9, 7.2, 4.4, .66), (3.2, 2.0, 3.2, 3.0, .42))):
        p.snow((x, 5.98, z), (w, h, d), rot("y", r.uniform(-8, 8)))
    p.icicles((5.0, 5.3, -5.8), (5.0, 5.3, 3.4), 11, 1.3)
    p.icicles((-5.0, 5.3, -5.8), (-5.0, 5.3, 3.4), 11, 1.3)
    # ---- the front
    T = 1.15
    for sx in (-1, 1):
        for i in range(3):
            p.block((sx * 2.16, F + .45 + i * .90, 4.0), (.72, .885, T + .12 * (i % 2)), None, .035)
        p.solid((sx * 3.35, 3.4, 4.0), (3.10, 6.8, 1.05))
        # pylons, one of them long since broken
        y, w, n = -.5, 2.35, 5 if sx < 0 else 4
        for i in range(n):
            h = 1.75 if i else 2.1
            p.block((sx * (3.72 - .05 * i), y + h / 2, 4.05), (w, h * .985, 2.15 - .12 * i), rot("y", r.uniform(-2, 2)), .04, bevel=.10, dark=.2 if i == 0 else 0)
            y, w = y + h, w - .14
        if sx < 0:
            p.block((sx * 3.5, y + .20, 4.05), (2.2, .42, 2.0), rot("z", -2), .05, OLD_LIGHT, snow=.42)
        else:
            p.block((sx * 3.25, y + .32, 4.1), (1.1, .75, 1.35), euler(4, 14, 9), .10, snow=.25)
            p.snow((sx * 4.1, y - .05, 4.0), (.95, .34, 1.5), rot("z", -6))
        p.solid((sx * 3.7, y / 2, 4.05), (2.2, y, 2.0))
        p.snow((sx * 3.9, -.06, 5.5), (3.6, .85, 1.7), rot("y", sx * 8), firm=True)
    p.arch(0, F + DOOR_SPRING, DOOR_W, 2.58, 4.0, T + .16, 11, solid_to=6.8)
    p.block((0, F + DOOR_SPRING + 2.22, 4.02), (.92, 1.10, T + .52), None, .02, OLD_LIGHT, bevel=.08)          # keystone
    for x, w in ((-1.72, 1.6), (1.72, 1.6)):
        p.block((x, 5.78, 3.98), (w, .95, T), None, .04)
    p.block((0, 6.52, 4.0), (5.2, .62, T + .25), rot("z", .6), .05, OLD_LIGHT, dark=0)
    p.strip([(-2.3, 6.50), (-1.5, 6.50), (-1.3, 6.68), (-1.1, 6.50), (-.4, 6.50), (0, 6.30), (.4, 6.50), (1.1, 6.50), (1.3, 6.68), (1.5, 6.50), (2.1, 6.50)], 4.0 + (T + .25) / 2 + .045, .055, .80)
    p.snow((-1.0, 6.80, 4.0), (2.6, .30, 1.2))
    p.icicles((-2.5, 6.24, 4.72), (2.5, 6.24, 4.72), 13, .95)
    # the moon over the door, a third of it gone
    for i in range(12):
        a = math.radians(30 * i + 15)
        if i in (0, 1, 11):
            continue
        p.block((math.sin(a - PI) * 1.42 - .1, 8.32 + math.cos(a - PI) * 1.42, 4.0), (.80, .52, .62), rot("z", -math.degrees(a - PI)), .05, dark=.05)
    p.strip([(x - .1, y) for x, y in ring_pts(1.42, 9, -114, 144, (0, 8.32))], 4.335, .05, .85)
    p.solid((-.1, 7.9, 4.0), (2.9, 2.2, .6))
    p.snow((-.75, 9.55, 4.0), (1.3, .26, .55), rot("z", 26))
    # steps
    for i, (h, z1) in enumerate(((F, 5.05), (F * 2 / 3, 5.65), (F / 3, 6.25))):
        p.block((0, h - .5, (z1 + 4.2) / 2), (5.0 + .5 * i, 1.0, z1 - 4.2), None, .02, P.mix(OLD_LIGHT, OLD, .5))
        p.solid((0, h - .5, (z1 + 4.2) / 2), (5.0 + .5 * i, 1.0, z1 - 4.2))
    p.snow((-1.9, .28, 5.7), (1.3, .20, 1.3), firm=True); p.snow((2.1, .14, 6.0), (1.1, .22, 1.2), firm=True)
    # ---- inside
    n0 = len(p.m.f)
    p.m.box((0, F + .012, -.75), (7.0, .02, 8.5), P.mix(OLD, OLD_DARK, .3))
    for x in (-1.75, 0, 1.75):
        for k in range(4):
            p.block((x + r.uniform(-.03, .03), F + .03, -3.9 + k * 2.1), (1.70, .05, 2.02), rot("y", r.uniform(-1, 1)), .1)
    p.block((0, F + .26, -3.35), (3.4, .52, 1.9), None, .04, dark=.2)
    p.block((0, F + .92, -3.45), (2.1, .84, .95), None, .05, OLD_LIGHT, bevel=.07)
    p.solid((0, F + .26, -3.35), (3.4, .52, 1.9)); p.solid((0, F + .92, -3.45), (2.1, .84, .95))
    crystal(p.m, (0, F + 1.25, -3.45), (.05, F + 2.35, -3.42), .24, 6, r, em=.9)
    crystal(p.m, (-.26, F + 1.25, -3.38), (-.52, F + 1.90, -3.28), .14, 5, r, em=.88)
    crystal(p.m, (.24, F + 1.25, -3.52), (.46, F + 1.75, -3.50), .13, 5, r, em=.88)
    for sx in (-1, 1):
        watcher(p, sx * 2.95, -2.3, 3.7, -sx * 90, sx > 0)
        watcher(p, sx * 2.95, .6, 3.5, -sx * 90 + 4)
    z = -4.985
    for q, w in (([(0, 2.0), (0, 4.75)], .08), ([(0, 2.7), (.9, 3.5), (.9, 4.4)], .06), ([(0, 2.7), (-.9, 3.5), (-.9, 4.4)], .06), ([(.45, 3.1), (1.6, 3.35), (1.85, 4.0)], .05),
                 ([(-.45, 3.1), (-1.6, 3.35), (-1.85, 4.0)], .05), ([(.9, 3.9), (1.25, 4.15), (1.3, 4.65)], .04), ([(-.9, 3.9), (-1.25, 4.15), (-1.3, 4.65)], .04),
                 ([(0, 4.75), (.28, 4.35), (0, 3.95), (-.28, 4.35), (0, 4.75)], .05)):
        p.strip(q, z, w, .86)
    lay(p, ring_pts(1.65, 20, c=(0, .3)), F + .062, .05, .8)
    lay(p, ring_pts(1.20, 16, c=(0, .3)), F + .062, .03, .75)
    for a in range(0, 360, 45):
        lay(p, [(math.sin(math.radians(a)) * 1.2, .3 + math.cos(math.radians(a)) * 1.2), (math.sin(math.radians(a)) * 1.65, .3 + math.cos(math.radians(a)) * 1.65)], F + .062, .035, .8)
    lay(p, [(0, 1.95), (0, 3.4)], F + .062, .05, .8)
    lit(p, n0, (0, F + 1.7, -3.2), 3.6)
    # ---- colonnades: x = +-8.8, 14 m clear between them round (0, 12)
    H = 6.2
    rows = {-1: [(6.5, H, 1), (10.0, H, 1), (13.5, H, 1), (17.0, 2.7, 0), (20.5, 4.9, 0)], 1: [(6.5, H, 1), (10.0, 3.5, 0), (13.5, H, 1), (17.0, H, 1), (20.5, 1.5, 0)]}
    for sx, cols in rows.items():
        for i, (z, h, whole) in enumerate(cols):
            top = p.column(sx * 8.8, z, h, .56, cap=bool(whole), lean=0 if whole else .25)
            if whole and i + 1 < len(cols) and cols[i + 1][2]:
                p.block((sx * 8.8, top + .36, z + 1.75), (.98, .74, 3.62), rot("x", r.uniform(-.8, .8)), .05, solid=True)
                p.block((sx * 8.8, top + .86, z + 1.75), (1.22, .28, 3.5), rot("x", r.uniform(-.8, .8)), .05, OLD_LIGHT, snow=.34)
                p.icicles((sx * 8.8 - sx * .5, top + .02, z + .4), (sx * 8.8 - sx * .5, top + .02, z + 3.1), 5, .9)
            elif not (whole and i and cols[i - 1][2]):
                p.snow((sx * 8.8, top - .16, z), (.95, .30, .95))
            p.snow((sx * 9.0, -.06, z + .1), (2.6, .42, 2.3), rot("y", r.uniform(0, 80)), firm=True)
    # arcades tie the hall to the first columns
    for sx in (-1, 1):
        q = Part(60 + sx)
        q.arch(0, 2.7, 1.25, 1.85, 0, .85, 7, skip=() if sx < 0 else (4, 5, 6), solid_to=4.9 if sx < 0 else None)
        for s2, h in ((-1, 2.7), (1, 2.7)):
            q.block((s2 * 1.78, h / 2 - .2, 0), (1.05, h + .38, .95), None, .05, solid=True)
        if sx < 0:
            q.block((0, 5.0, 0), (4.5, .60, .95), rot("z", 1), .06, snow=.34)
            q.solid((0, 4.9, 0), (4.4, .8, .9))
            q.icicles((-2, 4.72, .5), (2, 4.72, .5), 7, .7)
        else:
            q.block((-1.75, 3.1, 0), (1.0, .8, .9), rot("z", 4), .08, snow=.22)
            q.snow((1.75, 2.74, 0), (1.0, .28, .9))
        p.merge(q, rot("y", sx * 32.6) if sx < 0 else rot("y", 32.6), (sx * 6.95, 0, 5.35))
    # what fell
    for x, z, a, L in ((10.9, 10.8, 62, 1.5), (11.6, 13.1, 25, 1.4), (-11.0, 17.8, -40, 1.5)):
        q = Part(int(z * 7))
        q.m.loft([np.array([[.55 * math.cos(PI * (2 * i + 1) / 8), .55 * math.sin(PI * (2 * i + 1) / 8), zz] for i in range(8)]) for zz in (-L / 2, L / 2)], [OLD, OLD_LIGHT], smooth=False)
        q.solid((0, 0, 0), (1.0, 1.0, L))
        q.snow((0, .48, 0), (.75, .24, L * .9))
        p.merge(q, rot("y", a), (x, .30, z))
    for x, z, s_, a in ((10.2, 8.0, 1.1, 30), (-10.8, 14.6, .9, 10), (-10.3, 20.0, 1.2, -25), (10.7, 19.3, 1.0, 50), (5.9, 7.6, .8, 20)):
        p.block((x, s_ * .22, z), (s_ * 1.4, s_ * .9, s_), euler(9, a, 7), .08, snow=.22, solid=True)
    # two stones at the threshold of the court, still awake
    for sx in (-1, 1):
        q = Part(70 + sx)
        q.block((0, 1.55, 0), (1.25, 4.3, .72), None, .05, taper=(.72, .8), dark=.15)
        q.solid((0, 1.6, 0), (1.15, 4.2, .72))
        q.strip([(0, .8), (0, 2.9)], .40, .05, .86)
        q.strip([(0, 2.75), (.22, 2.45), (0, 2.15), (-.22, 2.45), (0, 2.75)], .40, .04, .86)
        q.strip([(-.25, 1.5), (0, 1.75), (.25, 1.5)], .40, .04, .86)
        q.snow((0, 3.68, 0), (.85, .24, .56))
        p.merge(q, rot("y", sx * -10) @ rot("z", sx * -5), (sx * 5.2, 0, 21.8))
        p.snow((sx * 5.3, -.05, 21.9), (2.7, .5, 2.0), rot("y", sx * 25), firm=True)
    return [("Sanctuary", p, (0, 0, 0))]


BAYS, ER = 9, 6.6


def eyrie():
    """A ring of nine arches on its own rock, frozen shut. Bay 0 looks to +Z and takes seal_door at (0, .3, 6.2); ice fills the others and grows into a
    grille overhead. `Grille` is a node of its own with its own collider: the game breaks it when the owl leaves."""
    p = Part(53)
    r, F, top = p.rnd, .30, 6.9
    Rc = ER * math.cos(PI / BAYS)
    poly = lambda R, y: [(R * math.sin(2 * PI * (i + .5) / BAYS), y, R * math.cos(2 * PI * (i + .5) / BAYS)) for i in range(BAYS)]
    deck = lambda q, R, y0, y1: q.hull(poly(R, y1) + poly(R, y0), [tuple(range(BAYS)), tuple(range(2 * BAYS - 1, BAYS - 1, -1))] + [(i + BAYS, (i + 1) % BAYS + BAYS, (i + 1) % BAYS, i) for i in range(BAYS)])
    p.m.loft([np.array(poly(7.75, -.9)), np.array(poly(7.55, F))], [OLD_DARK, OLD], smooth=False, cap0=False)
    deck(p, 7.55, -.9, F)
    for k in range(BAYS):
        th = 360.0 / BAYS * k
        q = Part(100 + k)
        broken = k in (3, 7)
        if k == 0:
            T = 1.0
            for sx in (-1, 1):
                for i in range(3):
                    q.block((sx * 2.05, F + .45 + .9 * i, 0), (.52, .885, T), None, .03)
                q.solid((sx * 2.25, top / 2, 0), (.90, top, .9))
            q.arch(0, F + DOOR_SPRING, DOOR_W, 2.36, 0, T + .1, 9, solid_to=top)
            q.block((0, F + DOOR_SPRING + 2.05, .04), (.70, .95, T + .4), None, .02, OLD_LIGHT, bevel=.07)
            q.block((0, 5.62, 0), (4.5, .62, 1.05), rot("z", .8), .04)
            q.block((0, 6.22, 0), (4.8, .60, 1.25), rot("z", -.6), .04, OLD_LIGHT, snow=.36)
            q.strip([(-1.7, 5.62), (-.8, 5.62), (-.6, 5.80), (-.4, 5.62), (.4, 5.62), (.6, 5.80), (.8, 5.62), (1.7, 5.62)], .575, .05, .82)
            q.icicles((-2.1, 5.92, .66), (2.1, 5.92, .66), 9, .8)
        else:
            q.solid((0, top / 2, 0), (4.8, top, .6))
            if not broken:
                q.arch(0, F + 3.05, 1.70, 2.22, 0, .92, 7)
                q.block((0, 5.62, 0), (4.2, .55, .95), rot("z", r.uniform(-1.2, 1.2)), .05)
                if k not in (2, 5):
                    q.block((0, 6.18, 0), (4.7, .50, 1.18), rot("z", r.uniform(-1.2, 1.2)), .05, OLD_LIGHT, snow=.34)
            # the ice that shut it: tall shards side by side, brightest where they meet
            for i in range(6):
                x = -1.72 + 3.44 * (i + .5) / 6
                crown = F + 3.05 + math.sqrt(max(0.05, 1.72 ** 2 - x * x)) if not broken else 5.6 + r.uniform(-.4, 1.0)
                h = crown + (.10 if not broken else 0)
                crystal(q.m, (x, F - .15, r.uniform(-.06, .06)), (x + r.uniform(-.12, .12), h, r.uniform(-.05, .05)), .43, 5, r, FALL_DEEP, FALL, FALL_PALE, em=.78, shoulder=.86)
            if not broken:                              # a sheet behind them, up into the crown
                pane = [(-1.74, F), (1.74, F)] + [(1.74 * math.cos(PI * i / 8), F + 3.05 + 1.74 * math.sin(PI * i / 8)) for i in range(9)]
                for zz, back in ((.10, False), (-.10, True)):
                    v = q.m.add_v([(x, y, zz) for x, y in pane])
                    f = [v + i for i in range(len(pane))]
                    cc = [FALL_DEEP if y < 1.5 else FALL for _, y in pane]
                    q.m.add_f(f[::-1] if back else f, cc[::-1] if back else cc, 0, .72)
            for i in range(3):
                x = r.uniform(-1.4, 1.4)
                q.spike((x, F - .1, .42), (x * 1.1, F + r.uniform(.6, 1.3), .72), .20, FALL_PALE, P.SNOW, 4, .45)
                q.spike((-x, F - .1, -.42), (-x * 1.1, F + r.uniform(.6, 1.4), -.80), .20, FALL_PALE, P.SNOW, 4, .5)
            q.snow((0, -.05, 1.15), (4.0, .62, 1.4), firm=True)
        a = math.radians(th)
        p.merge(q, rot("y", th), (math.sin(a) * Rc, 0, math.cos(a) * Rc))
        # the pier to its left
        b = math.radians(th + 180 / BAYS)
        M, c = rot("y", math.degrees(b)), np.array([math.sin(b) * ER, 0, math.cos(b) * ER])
        tall = k not in (2, 3, 6)
        p.block(c + [0, F + .55, 0], (1.15, 1.7, 1.30), M, .04, dark=.2)
        p.block(c + [0, 3.2, 0], (.92, 3.9, 1.06), M, .05, taper=(.92, .92))
        p.block(c + [0, 5.72, 0], (1.05, 1.2, 1.18), M, .05)
        if tall:
            p.block(c + [0, 6.95, 0], (.80, 1.35, .92), M @ rot("z", r.uniform(-3, 3)), .06, taper=(.62, .62))
            p.block(c + [0, 8.05, 0], (.42, .95, .46), M @ rot("z", r.uniform(-7, 7)), .06, taper=(.25, .25), dark=.2)
        else:
            p.snow(c + [0, 6.3, 0], (1.0, .30, 1.1), M)
        p.solid(c + [0, 3.4, 0], (1.05, top + .1, 1.2), M)
    p.block((0, .05, 7.75), (3.6, .26, 1.2), None, .03, OLD_LIGHT, solid=True)
    # ---- inside: her beam, the nest under it, and the wheel in the floor
    n0 = len(p.m.f)
    p.merge(perch(), None, (0, F, -3.1))
    for i in range(30):
        a = r.uniform(0, 6.28)
        R0 = r.uniform(1.0, 1.45)
        c = np.array([math.cos(a) * R0, F + r.uniform(.05, .42), -1.1 + math.sin(a) * R0 * .85])
        d = np.array([-math.sin(a) + r.uniform(-.5, .5), r.uniform(-.12, .16), math.cos(a) * .85 + r.uniform(-.5, .5)])
        d /= np.linalg.norm(d)
        p.m.tube([c - d * r.uniform(.5, .9), c + d * r.uniform(.5, .9)], [.045, .025], r.choice((P.WOOD_DARK, P.WOOD, P.WOOD_PALE)), 3, smooth=False)
    p.snow((0, F - .02, -1.1), (2.0, .16, 1.7), rot("y", 20), firm=True)
    for i in range(8):                                  # drifts blown through before it froze
        a = 2 * PI * (i + .4) / 8
        if abs(math.sin(a / 2)) > .3:
            p.snow((math.sin(a) * 5.0, F - .02, math.cos(a) * 5.0), (r.uniform(1.6, 2.6), r.uniform(.16, .34), r.uniform(1.0, 1.5)), rot("y", math.degrees(a)), firm=True)
    for i in range(7):
        a, R0 = r.uniform(0, 6.28), r.uniform(1.6, 4.4)
        q = p.m.add_v([(0, 0, .30), (.07, .02, .05), (0, 0, -.30), (-.07, .02, .05)] @ rot("y", r.uniform(0, 360)).T + [math.cos(a) * R0, F + .03, math.sin(a) * R0])
        p.m.add_f([q, q + 1, q + 2, q + 3], [P.SNOW, P.PORCELAIN, CRYSTAL_PALE, P.PORCELAIN], 0, .2)
    lay(p, ring_pts(4.55, 27), F + .02, .06, .8)
    lay(p, ring_pts(3.95, 27), F + .02, .035, .75)
    for a in range(0, 360, 40):
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        lay(p, [(s * 3.95, c * 3.95), (s * 4.55, c * 4.55)], F + .02, .05, .8)
        s2, c2 = math.sin(math.radians(a + 20)), math.cos(math.radians(a + 20))
        lay(p, [(s * 4.7, c * 4.7), (s2 * 5.1, c2 * 5.1), (math.sin(math.radians(a + 40)) * 4.7, math.cos(math.radians(a + 40)) * 4.7)], F + .02, .03, .7)
    lit(p, n0, (0, F, 0), 6.5, k=.22)
    # ---- the grille
    g = Part(77)
    base, crown = 6.35, 10.3
    rib = lambda i, t: np.array([math.sin(2 * PI * (i + .5) / BAYS) * ER * .985 * math.cos(t * PI / 2) ** .8, base + (crown - base) * math.sin(t * PI / 2), math.cos(2 * PI * (i + .5) / BAYS) * ER * .985 * math.cos(t * PI / 2) ** .8])
    T = (0, .26, .52, .78, .96)

    def bar(a, b, w0, w1, em=.8):
        g.m.tube([a, b], [w0, w1], [FALL, P.mix(FALL, FALL_PALE, .6)], 4, smooth=False, em=em, cap0=False, cap1=False)
    for i in range(BAYS):
        for k in range(4):
            bar(rib(i, T[k]), rib(i, T[k + 1]), .20 - .03 * k, .17 - .03 * k)
        for k in (1, 2, 3):
            bar(rib(i, T[k]), rib(i + 1, T[k]), .11, .11)
        for k in range(3):                              # secondary bars, so no gap is wider than an arm
            for u in ((1 / 3, 2 / 3) if k == 0 else (.5,) if k == 1 else ()):
                a, b = rib(i, T[k]) * (1 - u) + rib(i + 1, T[k]) * u, rib(i, T[k + 1]) * (1 - u) + rib(i + 1, T[k + 1]) * u
                bar(a, b, .09, .07, .7)
        a, b = rib(i, .12), rib(i + 1, .12)
        bar(a, b, .08, .08, .7)
        if i % 3 != 1:                                  # some panes have grown right over, with snow on them
            k = i % 2 + 1
            q = [rib(i, T[k]), rib(i + 1, T[k]), rib(i + 1, T[k + 1]), rib(i, T[k + 1])]
            v = g.m.add_v(q)
            w = g.m.add_v([x + [0, .10, 0] for x in q])
            g.m.add_f([v + 3, v + 2, v + 1, v], FALL, 0, .75)
            g.m.add_f([w, w + 1, w + 2, w + 3], P.SNOW)
        if i % 2:
            c = (rib(i, T[1]) + rib(i + 1, T[1])) / 2
            g.spike(c, c - [0, r.uniform(.5, 1.1), 0], .10, FALL, FALL_PALE, 3, .7)
    lo, mid, hi = [np.array(poly(R, y)) for R, y in ((7.0, base - .15), (4.9, 8.75), (1.5, crown + .1))]
    n = BAYS
    side = lambda a: [(a + i, a + (i + 1) % n, a + (i + 1) % n + n, a + i + n) for i in range(n)]
    g.hull(np.concatenate([lo, mid, hi]), [tuple(range(n - 1, -1, -1)), tuple(range(2 * n, 3 * n))] + side(0) + side(n))
    return [("Eyrie", p, (0, 0, 0)), ("Grille", g, (0, 0, 0))]


# ---- output ------------------------------------------------------------
def camel(n):
    return "".join(s.capitalize() for s in n.split("_"))


def write(path, parts, gen=GEN, **bake):
    """parts: (node name, Part, origin). Colliders are children of their mesh, so a leaf carries its own."""
    kw = dict(dist=1.4, strength=.62, rays=32, ground=0.0)
    kw.update(bake)
    g = Glb(gen)
    mat = g.material("vertex_paint")
    n = 0
    for name, p, o in parts:
        pos, nrm, col, tri, _ = p.m.bake(**kw)
        k = {"translation": [float(x) for x in o]} if any(o) else {}
        root = g.node(name, mesh=g.mesh(name, pos, nrm, col, tri, mat), **k)
        for i, (v, f) in enumerate(p.hulls):
            b = Mesh()
            q = b.add_v(v)
            for face in f:
                b.add_f([q + j for j in face], P.SNOW)
            a, c, _, t, _ = b.bake(ao=False)
            nm = "%sWall_%02d" % (name, i)
            g.node(nm + "-convcolonly", parent=root, mesh=g.mesh(nm, a, c, None, t, None))
        if p.skin:
            b = Mesh()
            for f in p.skin:
                q = b.add_v(f)
                b.add_f([q, q + 1, q + 2], P.SNOW)
            a, c, _, t, _ = b.bake(ao=False)
            g.node(name + "Skin-colonly", parent=root, mesh=g.mesh(name + "Skin", a, c, None, t, None))
        n += len(tri)
    g.save(path)
    return n


def build_seal_door(path):
    return write(path, [("Left", leaf(1), (-DOOR_W, 0, 0)), ("Right", leaf(-1), (DOOR_W, 0, 0))], dist=.5, ground=None)


BUILD = {
    "bloom": lambda path: write(path, [("Bloom", bloom(), (0, 0, 0))], dist=.8, strength=.5),
    "shard": lambda path: write(path, [("Shard", shard(), (0, 0, 0))], ao=False),
    "seal_door": build_seal_door,
    "sanctuary": lambda path: write(path, sanctuary()),
    "eyrie": lambda path: write(path, eyrie()),
    "perch": lambda path: write(path, [("Perch", perch(), (0, 0, 0))]),
}


def build(name, path):
    return BUILD[name](path)
