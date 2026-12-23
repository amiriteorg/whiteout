"""Frozen water, modelled where it hangs. falls.glb: the great fall under the archive and the two-tier fall under the relay. ice_arch.glb: a bridge of
rock and snow across the northern notch, hung with ice. All of it can be flown under."""
import math
import random
import numpy as np
from ancient import FALL, FALL_DEEP, FALL_PALE, Part, write
from roadside import ground_of
from wo import palette as P, world as W
from wo.mesh import Mesh, rot
from wo.noise import sstep, value

GEN = "tools/art/falls.py"
PI = math.pi
DEEP = P.lin("#2E86B4")
STREAM, STREAM_PALE = P.lin("#2F8DB8"), P.lin("#7DBCE4")          # bluer than the falls: the low sun lies flat on it and would turn green into sand


class Cliff:
    """One of world.SCARPS read back from the finished terrain: at(s) gives a point on the line, the way out from the wall and where the lip and foot are."""
    def __init__(self, scarp, ground):
        p = np.array(scarp["line"], float)[:, :2]
        self.p, self.g = p, ground
        self.cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])

    def s_of(self, x):
        i = int(np.argmin([min(abs(self.p[k, 0] - x), abs(self.p[k + 1, 0] - x)) if not min(self.p[k:k + 2, 0]) <= x <= max(self.p[k:k + 2, 0]) else -1 for k in range(len(self.p) - 1)]))
        t = (x - self.p[i, 0]) / (self.p[i + 1, 0] - self.p[i, 0])
        return self.cum[i] + t * (self.cum[i + 1] - self.cum[i])

    def at(self, s):
        i = min(max(int(np.searchsorted(self.cum, s)) - 1, 0), len(self.p) - 2)
        d = (self.p[i + 1] - self.p[i]) / (self.cum[i + 1] - self.cum[i])
        c = self.p[i] + d * (s - self.cum[i])
        n = self.out(s)
        # walk outwards: the lip is where the ground first falls away, the foot where it stops falling
        hs = [(t, self.g(*(c + n * t))) for t in np.arange(-3.5, 7.1, .5)]
        top = max(h for _, h in hs[:6])
        lip = next((t for t, h in hs if h < top - 1.2), 0.0) - .5
        foot = min(h for _, h in hs[-8:])
        end = next((t for t, h in hs if h < foot + 1.5), 3.0)
        return c, n, lip, top, end, foot

    def out(self, s):
        """Outward normal, averaged along the line so the curtain does not kink."""
        v = np.zeros(2)
        for q in np.linspace(s - 4, s + 4, 9):
            i = min(max(int(np.searchsorted(self.cum, q)) - 1, 0), len(self.p) - 2)
            d = self.p[i + 1] - self.p[i]
            v += np.array([d[1], -d[0]]) / np.linalg.norm(d)
        v /= np.linalg.norm(v)
        return v


def strand(p, path, radii, n=6, em=.84, solid=0.0, tint=0.0):
    """One frozen rope of water: rings round a path from the lip down. Facets differ in tone; the top is rimed white, the heart is deep."""
    r = p.rnd
    pts = [np.asarray(q, float) for q in path]
    ph = r.uniform(0, 6.28)
    k = [r.uniform(.78, 1.18) for _ in range(n)]
    L = len(pts)
    rows, cols = [], []
    for i, q in enumerate(pts):
        d = pts[min(i + 1, L - 1)] - pts[max(i - 1, 0)]
        d /= np.linalg.norm(d) + 1e-9
        u = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        rows.append(p.m.add_v([q + (u * math.cos(ph + 2 * PI * j / n) + w * math.sin(ph + 2 * PI * j / n)) * radii[i] * k[j] for j in range(n)]))
        t = i / (L - 1)
        c = P.mix(FALL_PALE, FALL, sstep(0, .30, t)) if t < .30 else P.mix(FALL, FALL_DEEP, sstep(.30, .95, t))
        cols.append(P.mix(c, DEEP, tint))
    for i in range(L - 1):
        for j in range(n):
            a, b = rows[i] + j, rows[i] + (j + 1) % n
            c, d = rows[i + 1] + j, rows[i + 1] + (j + 1) % n
            q = r.uniform(.80, 1.14)
            p.m.add_f([a, b, d, c], [np.clip(cols[i] * q, 0, 1)] * 2 + [np.clip(cols[i + 1] * q, 0, 1)] * 2, 0, em)
    if solid:
        for i in range(1, L - 1):
            a, b = pts[i], pts[i + 1]
            d = b - a
            H = np.linalg.norm(d)
            if H < .4:
                continue
            z = d / H
            x = np.cross([0, 0, 1.0], z)
            x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-3 else x / np.linalg.norm(x)
            R = np.stack([x, z, np.cross(x, z)], 1)
            w = (radii[i] + radii[i + 1]) * .80 * solid
            p.solid((a + b) / 2, (w, H, w), R)


def curtain(p, cliff, s0, s1, groups, gap=1.55, reach=3.0, bulge=.75):
    """Hang strands from the lip between s0 and s1. groups: (from, to) in 0..1 that reach the ground; between them they stop short and leave a way in."""
    r = p.rnd
    n = int((s1 - s0) / gap)
    feet, lips = [], []
    for i in range(n + 1):
        u = i / n
        s = s0 + (s1 - s0) * u + r.uniform(-.25, .25) * gap
        c, o, lip, top, end, foot = cliff.at(s)
        whole = any(a <= u <= b for a, b in groups)
        edge = min(1, .35 + 2.6 * min(u, 1 - u))
        H = top - foot
        P3 = lambda t, y: np.array([c[0] + o[0] * t, y, c[1] + o[1] * t])
        out = max(end - .5, 1.2) + reach * edge * r.uniform(.72, 1.05)
        lips.append(P3(lip + .8, top + .15))
        drop = 1.0 if whole else r.uniform(.30, .52)
        y1 = foot - .5 if whole else top - H * drop
        rad = gap * r.uniform(.52, .72)
        path = [P3(lip - 1.6, top - .15), P3(lip + .4, top + bulge * edge), P3(lip * .3 + out * .72, top - .06 * H), P3(out, top - H * drop * .34), P3(out + .15, top - H * drop * .68), P3(out + (.35 if whole else .1), y1)]
        rr = [rad * .7, rad * 1.0, rad * 1.08, rad * .92, rad * (.86 if whole else .5), rad * (1.25 if whole else .06)]
        strand(p, path, rr, 6, solid=1.0, tint=.0 if i % 2 else .22)
        if whole:
            feet.append((P3(out + .4, foot), rad))
        # thinner ones in front and behind
        for q in range(2):
            v = s + r.uniform(-.6, .6) * gap
            c2, o2, lip2, top2, end2, foot2 = cliff.at(v)
            t = out + (r.uniform(.5, .9) if q == 0 else -r.uniform(1.0, 1.5)) * edge
            y = top2 - H * r.uniform(.05, .12)
            l = H * r.uniform(.16, .40)
            p.spike((c2[0] + o2[0] * t, y, c2[1] + o2[1] * t), (c2[0] + o2[0] * (t + .1), y - l, c2[1] + o2[1] * (t + .1)), .30 + .03 * l, FALL, FALL_PALE, 4, .84)
    # the wall behind is glazed, so the hollow glows
    m = 9
    prev = None
    for i in range(m + 1):
        c, o, lip, top, end, foot = cliff.at(s0 + (s1 - s0) * i / m)
        row = [np.array([c[0] + o[0] * t, y, c[1] + o[1] * t]) for t, y in ((lip + .5, top - .6), ((lip + end) / 2 + .7, top * .62 + foot * .38), (end + .75, foot + 1.6), (end + 1.4, foot - .3))]
        if prev is not None:
            for j in range(3):
                q = r.uniform(.75, 1.05)
                v = p.m.add_v([prev[j], prev[j + 1], row[j + 1], row[j]])
                a = [np.clip(x * q, 0, 1) for x in ((FALL, P.mix(FALL, DEEP, .5)), (P.mix(FALL, DEEP, .5), DEEP), (DEEP, FALL_DEEP))[j]]
                nn = np.cross(prev[j + 1] - prev[j], row[j + 1] - prev[j])
                f, cc = [v, v + 1, v + 2, v + 3], [a[0], a[1], a[1], a[0]]
                if nn[0] * o[0] + nn[2] * o[1] < 0:
                    f, cc = f[::-1], cc[::-1]
                p.m.add_f(f, cc, 0, .74)
        prev = row
    # spray that froze where it landed
    for (q, rad) in feet:
        a = r.uniform(0, 6.28)
        p.snow(q + [math.cos(a) * .5, -.25, math.sin(a) * .5], (rad * 3.4, r.uniform(.7, 1.3), rad * 3.0), rot("y", r.uniform(0, 90)))
        for _ in range(2):
            b = r.uniform(0, 6.28)
            e = q + np.array([math.cos(b) * rad * 1.5, 0, math.sin(b) * rad * 1.5])
            p.spike(e - [0, .4, 0], e + [math.cos(b) * .3, r.uniform(.8, 1.9), math.sin(b) * .3], .42, FALL, FALL_PALE, 5, .8)
    # snow rolls over the lip
    for a, b in zip(lips[::3], lips[3::3]):
        c = (a + b) / 2
        d = b - a
        p.snow(c + [0, bulge * .55, 0], (np.linalg.norm(d) * 1.05, .55, 2.3), rot("y", math.degrees(math.atan2(-d[2], d[0]))))


def ribbon(p, ground, pts, w0, w1, lift=.07, n=4, jag=.5):
    """A frozen stream lying on the terrain, a hand thick, snow-fringed."""
    r = p.rnd
    pts = np.array(pts, float)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    m = max(2, int(cum[-1] / 1.5))
    rows = []
    for i in range(m + 1):
        s = cum[-1] * i / m
        c = np.array([np.interp(s, cum, pts[:, k]) for k in (0, 1)])
        d = np.array([np.interp(min(s + 1, cum[-1]), cum, pts[:, k]) - np.interp(max(s - 1, 0), cum, pts[:, k]) for k in (0, 1)])
        d /= np.linalg.norm(d)
        o = np.array([-d[1], d[0]])
        w = (w0 + (w1 - w0) * i / m) / 2
        q = [c + o * w * (2 * j / n - 1) + (o * jag * .8 * math.sin(i * 1.3 + (2.1 if j else 0) + w0) * math.sin(i * .47 + w1) if j in (0, n) else 0) for j in range(n + 1)]
        # the ribbon lies on the highest ground near each point, so no facet of snow cuts through it
        rows.append(p.m.add_v([(x, max(ground(x + a, z + b) for a, b in ((0, 0), (.45, 0), (-.45, 0), (0, .45), (0, -.45))) + (lift if 0 < j < n else -.08), z) for j, (x, z) in enumerate(q)]))
    # clear green ice in the middle that pales toward the banks and is lost under the snow: one sheet, no tiles
    sg = p.m.sg()

    def tone(i, j):
        e = abs(2 * j / n - 1)
        k = .30 + .28 * math.sin(i * .55 + 1.7 * j) * math.sin(i * .21 + j + w0)
        return P.mix(P.mix(STREAM, STREAM_PALE, k), P.SNOW, 1.0 if e > .99 else .30 * e), 0.0 if e > .99 else .30 * (1 - e * .6)
    for i in range(m):
        for j in range(n):
            a, b, c, d = rows[i] + j, rows[i] + j + 1, rows[i + 1] + j + 1, rows[i + 1] + j
            v = [p.m.v[k] for k in (a, b, c)]
            f = [a, b, c, d] if np.cross(v[1] - v[0], v[2] - v[0])[1] > 0 else [d, c, b, a]
            q = [tone(i, j), tone(i, j + 1), tone(i + 1, j + 1), tone(i + 1, j)]
            q = q if f[0] == a else q[::-1]
            p.m.add_f(f, [t[0] for t in q], sg, [t[1] for t in q])


def build_falls(path, terrain):
    g = ground_of(terrain)
    great, low, high = (Cliff(W.SCARPS[i], g) for i in (0, 1, 2))
    a = Part(301)
    curtain(a, great, great.s_of(99), great.s_of(79.5), ((.0, .16), (.36, .60), (.84, 1.0)), 1.6, 3.4)
    ribbon(a, g, [(90, -130.5), (89.5, -127), (89, -123.5), (88.8, -121.4)], 3.4, 9.5)
    ribbon(a, g, [(89, -112.5), (87, -107), (84, -101), (83, -95), (80, -88)], 11, 3.2, jag=1.0)
    b = Part(302)
    curtain(b, low, low.s_of(-35.5), low.s_of(-56.5), ((.0, .13), (.30, .47), (.68, .80), (.94, 1.0)), 1.6, 3.0)
    ribbon(b, g, [(-46, -118.0), (-45.5, -114.5), (-45.5, -110.4)], 8, 15, jag=.8)
    ribbon(b, g, [(-46, -101), (-43, -95), (-37, -88), (-31, -80), (-26, -72)], 12, 3.4, jag=1.0)
    curtain(b, high, high.s_of(-39.5), high.s_of(-53.5), ((.0, .30), (.55, 1.0)), 1.5, 1.6, .5)
    return write(path, [("FallEast", a, (0, 0, 0)), ("FallWest", b, (0, 0, 0))], gen=GEN, dist=3.0, strength=.45, ground=None, rays=20)


# ---- the arch -----------------------------------------------------------
WEST, EAST = np.array([-24.5, -151.0]), np.array([54.0, -149.5])


def spine(u):
    """Centre of the deck at u, its height, thickness and width."""
    c = WEST + (EAST - WEST) * u
    z = c[1] - 3.2 * math.sin(PI * u) + 1.0 * math.sin(3.1 * PI * u)
    y = 32.4 + 7.3 * u + 9.0 * math.sin(PI * u) ** .85 + .6 * math.sin(7 * u)
    q = abs(2 * u - 1)
    return np.array([c[0], y, z]), 3.6 + 8.5 * q ** 2.6 + .5 * math.sin(11 * u), 5.0 + 3.6 * q ** 2


def build_arch(path, terrain):
    g = ground_of(terrain)
    p = Part(311)
    r = p.rnd
    N = 18
    ROCK = (P.lin("#85788A"), P.lin("#96806F"), P.lin("#746F88"), P.lin("#8C7B78"))
    rows = []
    for i in range(N + 1):
        u = i / N
        c, t, w = spine(u)
        j = lambda k: r.uniform(-k, k)
        h = w / 2
        #       from the crest of the snow round to the north side, underneath, and back up the south side
        ring = [(0, .62), (-h * .72, .38 + j(.1)), (-h * 1.04, -.35 + j(.2)), (-h * (1.06 + j(.10)), -t * .42), (-h * (.72 + j(.1)), -t * .88), (0 + j(.3), -t * (1 + j(.05))),
                (h * (.72 + j(.1)), -t * .88), (h * (1.06 + j(.10)), -t * .42), (h * 1.04, -.35 + j(.2)), (h * .72, .38 + j(.1))]
        rows.append(p.m.add_v([c + [j(.35) if k > 2 and k < 8 else 0, y, z] for k, (z, y) in enumerate(ring)]))
        rows[-1] = (rows[-1], c, t, w)
    M = 10
    soft = p.m.sg()
    for i in range(N):
        a, b = rows[i][0], rows[i + 1][0]
        hang = abs(2 * (i + .5) / N - 1)
        for k in range(M):
            n = (k + 1) % M
            f = [a + k, a + n, b + n, b + k][::-1]
            if k in (0, 1, 8, 9):
                e = [P.SNOW_DEEP if q in (2, 8) else P.SNOW for q in (k, n, n, k)][::-1]
                p.m.add_f(f, e, soft)
            else:
                under = k in (4, 5)
                col = r.choice(ROCK)
                col = P.mix(col, OLD_ICE, .55 if under else .12)
                p.m.add_f(f, np.clip(col * r.uniform(.84, 1.12), 0, 1), 0, .30 if under else 0)
        # collider: one block a station
        (_, c0, t0, w0), (_, c1, t1, w1) = rows[i], rows[i + 1]
        v = []
        for c, t, w in ((c0, t0, w0), (c1, t1, w1)):
            v += [c + [0, .45, -w * .46], c + [0, .45, w * .46], c + [0, -t * .92, w * .40], c + [0, -t * .92, -w * .40]]
        p.hull(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    # pillows along the crest
    for u in (.10, .24, .37, .52, .64, .78, .9):
        c, t, w = spine(u)
        p.snow(c + [0, .42, r.uniform(-.5, .5)], (r.uniform(4, 6.5), r.uniform(.45, .8), w * .74), rot("y", r.uniform(-9, 9)))
    # ice: a fringe under both edges, long at the haunches, and two curtains that come right down
    for side in (-1, 1):
        for i in range(30):
            u = .05 + .90 * (i + r.uniform(.1, .9)) / 30
            c, t, w = spine(u)
            q = abs(2 * u - 1)
            L = (1.6 + 9.0 * q ** 2.2) * r.uniform(.45, 1.1)
            a = c + np.array([0, -t * .55, side * w * .50])
            y1 = max(a[1] - L, g(a[0], a[2]) + (3.6 if .3 < u < .7 else -.4))
            if a[1] - y1 < .5:
                continue
            strand(p, [a + [0, .9, -side * .35], a + [0, .1, side * .12], a * [1, 0, 1] + [0, a[1] * .55 + y1 * .45, side * .18], a * [1, 0, 1] + [0, y1, side * .15]], [.34, .42 + .02 * L, .30 + .015 * L, .04], 4, tint=.1 if i % 2 else 0)
    for u0, u1, side in ((.80, .93, 1), (.08, .17, 1), (.84, .92, -1)):
        k = max(3, int((u1 - u0) * 78 / 1.5))
        for i in range(k):
            u = u0 + (u1 - u0) * (i + .5) / k
            c, t, w = spine(u)
            a = c + np.array([0, -.5, side * w * .52])
            y0 = g(a[0], a[2] + side * .6)
            if a[1] - y0 < 3:
                continue
            H, k_ = a[1] - y0, r.uniform(.8, 1.2)
            if r.random() < .3:                             # some never reached the ground
                strand(p, [a + [0, -.5, -side * 1.2], a + [0, -.1, side * .25], a + [0, -H * .3, side * .5], a + [0, -H * r.uniform(.45, .75), side * .55]], [.6 * k_, .85 * k_, .6 * k_, .05], 6, solid=1.0)
                continue
            strand(p, [a + [0, -.5, -side * 1.2], a + [0, -.05, side * .25], a + [0, -H * .4, side * .6], [a[0], y0 + 1.6, a[2] + side * .7], [a[0] + r.uniform(-.3, .3), y0 - .8, a[2] + side * .8]],
                   [.7 * k_, .95 * k_, .85 * k_, .80 * k_, 1.2 * k_], 6, solid=1.0, tint=.2 if i % 2 else 0)
    return write(path, [("Tracks", p, (0, 0, 0))], gen=GEN, dist=3.0, strength=.55, ground=None, rays=20)      # the loader gives a model called ice_* its ice shader, except a mesh of this name


OLD_ICE = P.lin("#6FC3DA")
