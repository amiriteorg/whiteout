"""What was here before anyone: the sealed sanctuary and eyrie, their doors, the owl's perch, and the ice that answers.
Oversized dark stone, worn round, leaning, half drowned in snow. Cyan where it is still awake (COLOR_0 alpha = 1 - emission).
+Z is the front; angles in degrees; metres."""
import math
import random
import numpy as np
from wo import palette as P
from wo.glb import Glb
from wo.mesh import Mesh, rot, euler

GEN = "tools/art/ancient.py"
PI = math.pi
OLD = P.lin("#5E6178")
OLD_DARK = P.lin("#43475C")
OLD_LIGHT = P.lin("#7E8094")
OLD_WARM = P.lin("#77706F")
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
        self.m, self.hulls, self.rnd = Mesh(), [], random.Random(seed)

    # ---- colliders
    def hull(self, pts, faces):
        self.hulls.append((np.asarray(pts, float), faces))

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
        if solid:
            self.solid(c, s, M)

    def snow(self, c, s, M=None):
        """A pillow of snow standing on c."""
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
        p.snow((sx * 1.30, -.04, .05), (1.7, .34, 1.35), rot("y", sx * 20))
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


# ---- output ------------------------------------------------------------
def camel(n):
    return "".join(s.capitalize() for s in n.split("_"))


def write(path, parts, **bake):
    """parts: (node name, Part, origin). Colliders are children of their mesh, so a leaf carries its own."""
    kw = dict(dist=1.4, strength=.62, rays=32, ground=0.0)
    kw.update(bake)
    g = Glb(GEN)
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
        n += len(tri)
    g.save(path)
    return n


def build_seal_door(path):
    return write(path, [("Left", leaf(1), (-DOOR_W, 0, 0)), ("Right", leaf(-1), (DOOR_W, 0, 0))], dist=.5, ground=None)


BUILD = {
    "bloom": lambda path: write(path, [("Bloom", bloom(), (0, 0, 0))], dist=.8, strength=.5),
    "shard": lambda path: write(path, [("Shard", shard(), (0, 0, 0))], ao=False),
    "seal_door": build_seal_door,
    "perch": lambda path: write(path, [("Perch", perch(), (0, 0, 0))]),
}


def build(name, path):
    return BUILD[name](path)
