"""The four conifers as somebody standing beside one sees them: <name>_near.glb. Each grows from the same skeleton as the plain tree of that name in botany.py (same trunk, same
boughs, same lengths), so that one can take the other's place without anything moving. A bough here is a fan of drooping tufts, folded along the middle, dark where
they spring and warm or cool at the tips; on it lies snow with round shoulders and a lavender hem."""
import math
import random
import numpy as np
import botany as BO
from wo import palette as P
from wo.mesh import ring

GEN = "tools/art/conifers.py"
FOLD = P.lin("#41616A")
UNDER = P.lin("#70868E")          # what is seen from below takes its colour from the snow
BODY = P.lin("#5F8684")
COOL = P.lin("#93BAB0")
WARM = P.lin("#A6B072")
HEM = P.mix(P.SNOW_DEEP, P.lin("#B9B4E2"), .55)
BARK_LIT = P.lin("#A07C66")
V = np.array


class Bough:
    """The frame of one bough: u along it, w across it (both about 0 to 1), y above its own back."""
    def __init__(self, c, az, L, W, rnd, rise=.16, droop=.62, tent=.42, hang=.12, snow=1.0, pile=.16, small=False, tone=0.0):
        self.c, self.L, self.W, self.rnd = np.asarray(c, float), L, W, rnd
        self.d = V([math.cos(az), 0, math.sin(az)])
        self.s = V([-self.d[2], 0, self.d[0]])
        self.k = rise, droop, tent
        self.hang, self.snow, self.pile, self.small, self.tone = hang, snow, pile, small, tone
        self.skew = rnd.uniform(-.12, .12)

    def at(self, u, w, y=0.0):
        rise, droop, tent = self.k
        L, W = self.L, self.W
        return self.c + self.d * (L * u) + self.s * (w * W + self.skew * L * u * u) + V([0, L * (rise * u - droop * u * u) - tent * abs(w) ** 1.25 * W + y, 0])

    def fan(self, t, k):
        """A point on the fan the tufts spread over: t -1 to 1 from side to side, k 0 at the root to 1 at the hem."""
        a = t * math.pi / 2
        return .08 + (.20 + .76 * math.cos(a)) * k, 1.06 * math.sin(a) * k

    def face(self, m, i, cols, sg, over=True):
        a, b, c = (m.v[j] for j in i)
        n, mid = np.cross(b - a, c - a), (a + b + c) / 3 - self.c
        out = V([mid[0], 0, mid[2]])
        out = out / (np.hypot(*out[[0, 2]]) + 1e-6) + [0, .9, 0]
        if (n @ out > 0) != over:
            i, cols = i[::-1], cols[::-1]
        m.add_f(list(i), list(cols), sg)

    def tuft(self, m, t, k0, k1, half, lift, drop, under=True):
        """One hanging tuft: a leaf folded along its middle, dark where it springs, its own green at the tip."""
        r, L = self.rnd, self.L
        ks = k0 + (k1 - k0) * r.uniform(.56, .70)
        a = m.add_v([self.at(*self.fan(t * .9, k0), lift)])
        l, q = (m.add_v([self.at(*self.fan(t + g * half * r.uniform(.85, 1.15), ks * r.uniform(.95, 1.05)), lift * .5 - drop * .30)]) for g in (-1, 1))
        e = m.add_v([self.at(*self.fan(t + r.uniform(-.3, .3) * half, k1), -drop * r.uniform(.8, 1.2))])
        tip = P.mix(COOL, WARM, float(np.clip(r.gauss(.36 + self.tone, .30), 0, 1)))
        body = P.mix(BODY, FOLD, r.uniform(0, .45))
        light = np.clip(P.mix(body, tip, r.uniform(.45, 1)) * r.uniform(.88, 1.14), 0, 1)
        self.face(m, [a, l, e], [FOLD, body, light], 0)
        self.face(m, [a, e, q], [FOLD, light, P.mix(body, FOLD, .35)], 0)
        if under:
            self.face(m, [a, l, e], [UNDER, UNDER, BODY], 0, False)
            self.face(m, [a, e, q], [UNDER, BODY, UNDER], 0, False)

    def lump(self, m, u, w, a, b, h, n=6):
        """A clump of snow with a round shoulder, sagging over what it lies on."""
        r = self.rnd
        t0 = r.uniform(0, 1)
        t = [2 * math.pi * (i + t0 + r.uniform(-.16, .16)) / n for i in range(n)]
        k = [r.uniform(.86, 1.12) for _ in t]
        ringat = lambda q, y: [self.at(max(u + a * math.cos(x) * z * q, -.02), w + b * math.sin(x) * z * q, y) for x, z in zip(t, k)]
        lo, up, top = m.add_v(ringat(1.0, -.012 * self.L)), m.add_v(ringat(.74, h * .72)), m.add_v([self.at(u, w, h)])
        sg = m.sg()
        sn, mid = P.mix(P.SNOW, P.SNOW_WARM, r.uniform(0, .5)), self.at(u, w, -h)

        def lay(i, cols):
            p, q, s = (m.v[j] for j in i[:3])
            if np.cross(q - p, s - p) @ (sum(m.v[j] for j in i) / len(i) - mid) < 0:
                i, cols = i[::-1], cols[::-1]
            m.add_f(i, cols, sg)
        for i in range(n):
            j = (i + 1) % n
            lay([lo + i, lo + j, up + j, up + i], [HEM, HEM, sn, sn])
            lay([up + i, up + j, top], [sn, sn, P.SNOW])

    def build(self, m, hem, inner, lumps):
        r, L = self.rnd, self.L
        h = self.hang * L + .06
        for i in range(hem):
            self.tuft(m, -1 + 2 * (i + .5) / hem + r.uniform(-.05, .05), .34 if inner else .10, r.uniform(.90, 1.12), 1.25 / hem, .03 * L, h)
        for i in range(inner):
            self.tuft(m, (-1 + 2 * (i + .5) / inner) * .86 + r.uniform(-.07, .07), .02, r.uniform(.60, .74), 1.30 / inner, .065 * L, h * .35, False)
        if self.snow:
            p, g = self.pile * L * .92 + .07, r.choice((-1, 1))
            if lumps > 1:
                self.lump(m, .30, g * .10, .30, .50, p * 1.05)
                self.lump(m, .68, -g * r.uniform(.08, .20), .27, .37, p * .82)
            else:
                self.lump(m, .46, g * .08, .42, .50, p)


def stem(m, pts, rad, n=6):
    """The trunk: roots that grip, bark in long flakes of two or three tones, warm toward the sun."""
    pts, rad = [V(p, float) for p in pts], list(rad)
    pts.insert(1, pts[0] + (pts[1] - pts[0]) * (.75 / max(pts[1][1] - pts[0][1], .8)))
    rad = [rad[0] * 1.45, rad[0] * 1.0] + rad[1:]
    rs = [V([[p[0] + math.cos(6.283 * i / n) * r * (1 + (.18 if k == 0 else .06) * math.sin(i * 2.4 + 1)), p[1], p[2] - math.sin(6.283 * i / n) * r * (1 + (.18 if k == 0 else .06) * math.sin(i * 2.4 + 1))] for i in range(n)]) for k, (p, r) in enumerate(zip(pts, rad))]
    for a in range(len(rs) - 1):
        for i in range(n):
            k = (i + 1) % n
            q = m.add_v([rs[a][i], rs[a][k], rs[a + 1][k], rs[a + 1][i]])
            c = P.mix(P.mix(BO.BARK, BARK_LIT, (.1, .7, .3, .9, .0, .5, .2)[(i + a * 2) % 7]), BO.BARK_DARK, .30 if (i + a) % 3 == 0 else 0)
            m.add_f([q, q + 1, q + 2, q + 3], [P.mix(c, BO.BARK_DARK, .4 if a == 0 else .1)] * 2 + [c] * 2, 0)


def twigs(m, pts, y0, y1, n, L, rnd, toward=None):
    """Dead wood low on the trunk, where no light comes: each a bent spike with a side shoot."""
    for i in range(n):
        y = y0 + (y1 - y0) * (i + rnd.uniform(.2, .8)) / n
        a = (toward + rnd.uniform(-1.1, 1.1)) if toward is not None else i * 2.4 + rnd.uniform(-.4, .4)
        c, d = BO.along(pts, y), V([math.cos(a), 0, math.sin(a)])
        l = L * rnd.uniform(.6, 1.15)
        k, e = c + d * l * .55 + [0, l * .06, 0], c + d * l + [0, -l * rnd.uniform(.05, .28), 0]
        s = V([-d[2], 0, d[0]]) * rnd.choice((-1, 1))
        BO.spike(m, c, k + (k - c) * .08, .045, BO.BARK_DARK, BO.DEADWOOD)
        BO.spike(m, k, e, .028, BO.DEADWOOD, BO.BARK_DARK)
        BO.spike(m, c + d * l * .38, c + d * l * .66 + s * l * .30 + [0, l * .10, 0], .022, BO.DEADWOOD, BO.BARK_DARK)


def leader(m, c, r, h, rnd, lean=(0, 0), n=6):
    """The top: a hood of snow on short tufts."""
    c = V(c, float)
    sg = m.sg()
    for i in range(n):
        a = 6.283 * i / n + rnd.uniform(-.2, .2)
        d, s = V([math.cos(a), 0, math.sin(a)]), V([-math.sin(a), 0, math.cos(a)])
        k = r * rnd.uniform(.9, 1.3)
        q = m.add_v([c + [0, h * .55, 0], c + d * k * .7 + s * k * .42, c + d * k * 1.35 + [0, -h * .32, 0], c + d * k * .7 - s * k * .42])
        t = P.mix(COOL, WARM, rnd.random() * .7)
        m.add_f([q, q + 1, q + 2], [FOLD, BODY, t], 0)
        m.add_f([q, q + 2, q + 3], [FOLD, t, BODY], 0)
    b = m.add_v([c + [math.cos(-6.283 * i / n) * r * .62 * rnd.uniform(.85, 1.15), h * .20, math.sin(-6.283 * i / n) * r * .62 * rnd.uniform(.85, 1.15)] for i in range(n)])
    a = m.add_v([c + [lean[0], h, lean[1]]])
    for i in range(n):
        m.add_f([b + i, b + (i + 1) % n, a], [HEM, HEM, P.SNOW], sg)


# trunk radii, how the boughs are cut (tufts at the hem, tufts above them, clumps of snow) for large and small ones, dead twigs, the top
TREES = {
    "spruce_a": (BO.spruce_asym, [.40, .29, .17, .04], (9, 5, 2), (7, 3, 1), dict(y0=.7, y1=4.6, n=9, L=1.25, toward=0.0), (.90, .34, .09, (.16, .02))),
    "spruce_b": (BO.spruce_laden, [.34, .20, .05], (8, 5, 2), (6, 2, 1), dict(y0=.45, y1=1.9, n=5, L=1.0), (.875, .46, .125, (.12, .05))),
    "spruce_c": (BO.fir, [.24, .144, .03], (5, 2, 1), (5, 2, 1), dict(y0=.45, y1=1.7, n=6, L=.75), (.925, .24, .075, (0, 0))),
}
HEIGHT = {"spruce_a": 11.0, "spruce_b": 9.0, "spruce_c": 10.5}


def spruce(name):
    fn, rad, large, little, dead, (u, r, h, lean) = TREES[name]
    plain, bake = fn()
    H, pts = HEIGHT[name], plain.stem
    thin = .90 if name == "spruce_c" else 1.0          # its tufts reach farther between the boughs than the plain fir's did; this keeps the outline the same size
    m, rnd = type(plain)(), random.Random(len(name) + ord(name[-1]))
    stem(m, pts, rad)
    if name != "spruce_a":
        BO.core(m, pts, H * .19, H * .82, plain.heart * .82, 5)
    for i, (c, az, L, W, k) in enumerate(plain.boughs):
        Bough(c, az, L * thin, W * thin, random.Random(i * 7 + 3), **k).build(m, *(little if k.get("small") else large))
    twigs(m, pts, rnd=rnd, **dead)
    leader(m, BO.along(pts, H * u), r, H * h, rnd, lean)
    return m, bake


def cloud(m, c, rx, rz, h, rnd, n=8, snow=.6):
    """One puff of pine: a domed cushion with tufts for a hem and snow lying to one side of its crown."""
    c = V(c, float)
    j = [rnd.uniform(.86, 1.14) for _ in range(n)]
    pt = lambda i, k, y, o=0.0: c + [math.cos(-6.283 * (i + o) / n) * rx * k * j[i % n], y, math.sin(-6.283 * (i + o) / n) * rz * k * j[i % n]]
    e, s = m.add_v([pt(i, .88, 0) for i in range(n)]), m.add_v([pt(i, .60, h * .70) for i in range(n)])
    t = m.add_v([pt(i, rnd.uniform(1.06, 1.26), -.20 * h - .05, .5) for i in range(n)])
    k, u = m.add_v([c + [rnd.uniform(-.1, .1), h, 0]]), m.add_v([c + [0, -.10 * h, 0]])
    sg, side = m.sg(), rnd.randrange(n)
    for i in range(n):
        q = (i + 1) % n
        w = P.mix(COOL, WARM, float(np.clip(rnd.gauss(.55, .3), 0, 1)))
        b = P.mix(BODY, FOLD, rnd.uniform(0, .4))
        m.add_f([e + i, e + q, s + q, s + i], [b, b, P.mix(b, w, .5), P.mix(b, w, .5)], sg)
        m.add_f([s + i, s + q, k], [P.mix(b, w, .5), P.mix(b, w, .5), w], sg)
        m.add_f([e + q, e + i, t + i], [b, b, w], 0)
        m.add_f([u, e + i, t + i], [UNDER, FOLD, FOLD], 0)
        m.add_f([u, t + i, e + q], [UNDER, FOLD, FOLD], 0)
    if rnd.random() < snow:
        a = rnd.uniform(0, 6.28)
        o = c + [math.cos(a) * rx * .16, h * .70, math.sin(a) * rz * .16]
        r = [rnd.uniform(.86, 1.12) for _ in range(7)]
        ringat = lambda q, y: V([o + [math.cos(-6.283 * i / 7) * rx * q * r[i], y, math.sin(-6.283 * i / 7) * rz * q * r[i]] for i in range(7)])
        m.loft([ringat(.66, -.10 * h), ringat(.54, .28 * h), ringat(.24, .46 * h)], [HEM, P.SNOW, P.SNOW], cap0=False)


def pine():
    rnd = random.Random(61)
    m = BO.Mesh()
    pts = [V(p, float) for p in BO.PINE]
    m.tube(pts, [.46, .33, .26, .21, .14, .07], [BO.BARK_DARK, BO.BARK, BARK_LIT, BO.BARK, BARK_LIT, BO.BARK], 7, cap0=False, cap1=False, smooth=False)
    pads = [V(c, float) for c, *_ in BO.PADS]
    for a, b, e, r in ((3, (.35, 2.55, .45), pads[3], .14), (3, (1.05, 3.4, -.45), pads[2], .11), (4, (2.2, 4.3, .2), pads[1], .08), (2, (.9, 1.5, .9), (1.5, 1.7, 1.5), .06), (4, (2.8, 3.8, -.6), (3.5, 3.9, -1.0), .05)):
        m.tube([pts[a], b, e], [r, r * .75, r * .35], [BO.BARK, BARK_LIT, BO.BARK_DARK], 5, cap0=False, cap1=False, smooth=False)
    for c in pads:          # finger branches that carry the needles
        for a in (.6, 2.7, 4.6):
            BO.spike(m, c + [0, -.30, 0], c + [math.cos(a) * .85, .10, math.sin(a) * .75], .045, BO.BARK, BO.BARK_DARK)
    for (c, rx, rz, h), white in zip(BO.PADS, (1, .9, .5, .9)):
        c = V(c, float)
        cloud(m, c + [0, .06, 0], rx * .80, rz * .84, h * .92, rnd, 9, white)
        for a, k in ((rnd.uniform(-.5, .5), .62), (rnd.uniform(1.8, 2.6), .54), (rnd.uniform(3.7, 4.4), .58)):
            cloud(m, c + [math.cos(a) * rx * .58, -.10 - .1 * rnd.random(), math.sin(a) * rz * .60], rx * k * .82, rz * k * .86, h * .62, rnd, 6, white * .55)
    twigs(m, pts, .8, 2.4, 5, .8, rnd)
    BO.mound(m, (.1, 0, 0), 1.0, .8, .26, 7, rnd)
    return m, dict(dist=1.0, strength=.5, floor=.4)


MODELS = {**{k + "_near": (lambda k=k: spruce(k)) for k in TREES}, "pine_a_near": pine}
