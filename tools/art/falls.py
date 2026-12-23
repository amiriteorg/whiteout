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


def strand(p, path, radii, n=6, em=.84, solid=0.0, tint=0.0, roofed=False):
    """One frozen rope of water: rings round a path from the lip down. Facets differ in tone; the top is rimed white, the heart is deep.
    roofed: it comes out from under snow, so its head is lit like snow and only the heart holds light of its own."""
    r = p.rnd
    pts = [np.asarray(q, float) for q in path]
    ph = r.uniform(0, 6.28)
    k = [r.uniform(.78, 1.18) for _ in range(n)]
    L = len(pts)
    rows, cols = [], []
    lit = [em * (.22 + .78 * sstep(.25, .70, i / (L - 1))) if roofed else em for i in range(L)]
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
            p.m.add_f([a, b, d, c], [np.clip(cols[i] * q, 0, 1)] * 2 + [np.clip(cols[i + 1] * q, 0, 1)] * 2, 0, [lit[i]] * 2 + [lit[i + 1]] * 2)
    if solid:
        for i in range(2 if roofed else 1, L - 1):                      # what is under the roof is the roof's business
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


def roof(p, cliff, s0, s1, reach, seed):
    """The snow that lies over the brook and rolls off the lip: one soft sheet from the plateau out over the ice, thick at the rim, in lobes. Walkable.
    Returns front(s), how far out it reaches, and level(s), and breaks a few windows through it."""
    n = max(4, round((s1 - s0) / 1.3))
    ss = np.concatenate([[s0 - 1.55], np.linspace(s0 - 1.1, s1 + 1.1, n + 1), [s1 + 1.55]])       # the outer two only turn the sheet down at its ends
    raw = [cliff.at(s) for s in ss]
    soft = lambda v: np.convolve(np.pad(v, 1, mode="edge"), (.25, .5, .25), "valid")
    lip, top, end = (soft([q[k] for q in raw]) for k in (2, 3, 4))
    u = np.clip((ss - s0) / (s1 - s0), 0, 1)
    edge = np.minimum(1, .35 + 2.6 * np.minimum(u, 1 - u))
    lobe = np.array([.5 + .5 * math.sin(s * 1.15 + seed) * math.sin(s * .43 + 2 * seed) for s in ss])
    front = np.maximum(end - .5, 1.2) + reach * edge * (.70 + .22 * lobe) + .35
    front[0], front[-1], top[0], top[-1] = front[1] - .2, front[-2] - .2, top[1], top[-2]
    rows, profs, sg = [], [], p.m.sg()
    for i, s in enumerate(ss):
        c, o = raw[i][:2]
        P3 = lambda t, y: np.array([c[0] + o[0] * t, y, c[1] + o[1] * t])
        gr = lambda t: cliff.g(*(c + o * t))
        last = i in (0, len(ss) - 1)
        F, T, L = front[i], top[i], lip[i]
        fat = .30 + .16 * lobe[i]
        prof = [(L - 4.6, gr(L - 4.6) - .12), (L - 3.2, gr(L - 3.2) + .05), (L - 1.4, max(gr(L - 1.4), T - .5) + .16), (L * .6 + F * .4, T + fat - .12),
                (F - .55, T + fat - .24), (F - .08, T - .16), (F, T - .46), (F - .42, T - .80)]
        if last:
            prof = [(t, y - (.16, .30, .55, .72, .66, .58, .36, .10)[m]) for m, (t, y) in enumerate(prof)]
        rows.append([P3(t, y) for t, y in prof])
        profs.append(prof)
    tone = [P.SNOW] * 5 + [P.mix(P.SNOW, P.SNOW_DEEP, .12), P.mix(P.SNOW, P.SNOW_DEEP, .45), P.SNOW_DEEP]
    q = [p.m.add_v(row) for row in rows]
    for i in range(len(q) - 1):
        for j in range(7):
            f, cc = [q[i] + j, q[i] + j + 1, q[i + 1] + j + 1, q[i + 1] + j], [tone[j], tone[j + 1], tone[j + 1], tone[j]]
            v = [p.m.v[x] for x in f]
            nn = np.cross(v[2] - v[0], v[3] - v[1])
            m = rows[min(max(i, 2), len(rows) - 3)][3] - [0, 1.5, 0]            # somewhere inside: every face but the underside looks away from it
            if (nn[1] > 0) if j == 6 else np.dot(nn, sum(v) / 4 - m) < 0:
                f, cc = f[::-1], cc[::-1]
            p.m.add_f(f, cc, sg)
        if 0 < i < len(q) - 2:
            a, b = rows[i], rows[i + 1]
            d = np.array([0, .9, 0])
            for x, y in ((1, 2), (2, 3), (3, 4)):                             # feet come up onto it from the ground without a step
                k = np.array([0, .25 if x == 1 else 0, 0])
                up = [a[x] - k, a[y], b[y], b[x] - k]
                p.hull(up + [w - d for w in up], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
            p.hull([e for w in (a, b) for e in w[4:]])                          # the rim that hangs over the ice
    r = random.Random(int(seed * 10))
    for u in (r.uniform(.14, .24), r.uniform(.44, .58), r.uniform(.78, .86)):
        s = s0 + (s1 - s0) * u
        i = int(np.searchsorted(ss, s)) - 1
        c, o = raw[i][:2]
        c1 = raw[i + 1][0]
        a = np.array([c1[0] - c[0], c1[1] - c[1]])

        def over(x, z):
            """Height of the roof here."""
            q = np.array([x, z]) - c
            v = np.linalg.solve(np.stack([a, o], 1), q)
            k = i + v[0]
            k0 = int(np.clip(math.floor(k), 1, len(ss) - 3))
            w = float(np.clip(k - k0, 0, 1))
            y = [np.interp(v[1], [e[0] for e in profs[m][:6]], [e[1] for e in profs[m][:6]]) for m in (k0, k0 + 1)]
            return float(y[0] * (1 - w) + y[1] * w)
        W_ = r.uniform(1.6, 2.5)
        F, L = front[i], lip[i]
        t0, t1 = L - 2.6, F - .75
        l = min(t1 - t0, r.uniform(3.0, 4.6)) / 1.25
        m = c + a * .5 + o * (t1 - l * .62 - r.uniform(0, .5))
        window(p, over, m[0], m[1], o, l, W_, r.randrange(10 ** 6))
    return (lambda s: float(np.interp(s, ss, front))), (lambda s: float(np.interp(s, ss, top)))


def window(p, ground, x, z, way, L, W_, seed):
    """Where the wind or a hoof has broken the snow over the brook: a ragged hole with a soft rim, and streaked ice a hand below. way: the way the water ran."""
    r = random.Random(seed)
    d = np.array(way, float) / np.linalg.norm(way)
    o = np.array([-d[1], d[0]])
    n = 11
    k = [r.uniform(.86, 1.12) for _ in range(n)]
    fat = [r.uniform(.45, 1.25) for _ in range(n)]
    at = lambda f, i, y: (lambda q: np.array([q[0], ground(*q) + y, q[1]]))(np.array([x, z]) + (d * math.cos(2 * PI * i / n) * L / 2 + o * math.sin(2 * PI * i / n) * W_ / 2) * (k[i] * min(f, 1.02)) + (d * math.cos(2 * PI * i / n) + o * math.sin(2 * PI * i / n)) * max(0, f - 1) * 1.5 * fat[i])
    sg = p.m.sg()
    rings = [p.m.add_v([at(f, i, y * (.45 + .6 * fat[i])) for i in range(n)]) for f, y in ((1.42, -.10), (1.14, .13), (1.0, .13), (.96, .05))]
    tone = [P.SNOW, P.SNOW, P.mix(P.SNOW, P.SNOW_DEEP, .25), P.mix(P.SNOW_DEEP, FALL_PALE, .3)]

    def up(f, cc, sg, em=0.0):
        v = [p.m.v[q] for q in f]
        if np.cross(v[1] - v[0], v[2] - v[0])[1] < 0:
            f, cc = f[::-1], cc[::-1]
        p.m.add_f(f, cc, sg, em)
    for a in range(3):
        for i in range(n):
            j = (i + 1) % n
            up([rings[a] + i, rings[a + 1] + i, rings[a + 1] + j, rings[a] + j], [tone[a], tone[a + 1], tone[a + 1], tone[a]], sg)
    # the ice: long panes along the current, the way the fall itself is laid on, no two of the same blue, pale where the snow comes down to it
    cut = [-1.0, -.62 + r.uniform(-.1, .1), -.22 + r.uniform(-.1, .1), .16 + r.uniform(-.1, .1), .58 + r.uniform(-.1, .1), 1.0]
    way3 = lambda u, w: (lambda q: p.m.add_v([(q[0], max(ground(*q), ground(x, z) - .5) + .075, q[1])]))(np.array([x, z]) + d * u * L / 2 + o * w * W_ / 2)
    edge = [[way3(u * 1.04 * math.sqrt(max(0, 1 - (w * .97) ** 2)), w * 1.04 + (0 if u in (-1, 1) or abs(w) == 1 else r.uniform(-.09, .09))) for u in (-1, -.35, .35, 1)] for w in cut]
    for a in range(5):
        q = [P.mix(P.mix(FALL, DEEP, r.uniform(.1, .8)), *((FALL_PALE, r.uniform(.08, .30)) if (a + e) % 2 else (FALL_DEEP, r.uniform(.3, .7)))) for e in range(2)]
        q = [P.mix(q[0], FALL_PALE, .55), q[0], q[1], P.mix(q[1], FALL_PALE, .55)]
        for b in range(3):
            up([edge[a][b], edge[a][b + 1], edge[a + 1][b + 1], edge[a + 1][b]], [q[b], q[b + 1], q[b + 1], q[b]], 0, .12)
    for _ in range(5):                                                  # and where it cracked and froze again
        u, w, l = r.uniform(-.45, .35), r.uniform(-.62, .62), r.uniform(.18, .5)
        a, e, t = (u - l * .5, w), (u + l * .5, w + r.uniform(-.16, .16)), r.uniform(.010, .024)
        way2 = lambda u, w: p.m.v[way3(u, w)] + [0, .012, 0]
        v = p.m.add_v([way2(a[0], a[1]), way2((a[0] + e[0]) / 2, (a[1] + e[1]) / 2 + t), way2(*e), way2((a[0] + e[0]) / 2, (a[1] + e[1]) / 2 - t)])
        up([v, v + 1, v + 2, v + 3], [P.mix(FALL_PALE, P.SNOW, .5)] * 4, 0, .10)


def brook(p, ground, pts, seed, W_=2.6, every=5.2):
    """Windows down the course of a stream that is otherwise under snow."""
    r = random.Random(seed)
    pts = np.array(pts, float)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    s = every * .35
    while s < cum[-1]:
        c = [np.interp(s, cum, pts[:, k]) for k in (0, 1)]
        d = [np.interp(min(s + 1, cum[-1]), cum, pts[:, k]) - np.interp(max(s - 1, 0), cum, pts[:, k]) for k in (0, 1)]
        L = r.uniform(2.2, 4.4)
        q = r.uniform(-.5, .5) * W_
        window(p, ground, c[0] - d[1] * q * .5, c[1] + d[0] * q * .5, d, L, W_ * r.uniform(.55, 1.0), r.randrange(10 ** 6))
        s += every * r.uniform(.75, 1.25)


def curtain(p, cliff, s0, s1, groups, gap=1.55, reach=3.0):
    """Hang strands from the lip between s0 and s1. groups: (from, to) in 0..1 that reach the ground; between them they stop short and leave a way in."""
    r = p.rnd
    n = int((s1 - s0) / gap)
    feet = []
    front, level = roof(p, cliff, s0, s1, reach, s0)
    last = None
    for i in range(n + 1):
        u = i / n
        s = s0 + (s1 - s0) * u + r.uniform(-.25, .25) * gap
        c, o, lip, top, end, foot = cliff.at(s)
        whole = any(a <= u <= b for a, b in groups)
        edge = min(1, .35 + 2.6 * min(u, 1 - u))
        H = top - foot
        P3 = lambda t, y: np.array([c[0] + o[0] * t, y, c[1] + o[1] * t])
        r.uniform(0, 1)
        top = level(s)
        H = top - foot
        drop = 1.0 if whole else r.uniform(.30, .52)
        y1 = foot - .5 if whole else top - H * drop
        rad = gap * r.uniform(.52, .72)
        out = front(s) - rad * r.uniform(.55, 1.0)
        path = [P3(lip - .6, top - 1.2 - rad), P3(lip * .5 + out * .5, top - .75 - rad), P3(out - .15, top - .62 - rad * .45), P3(out, top - max(H * drop * .34, 1.8 + rad)), P3(out + .15, top - H * drop * .68), P3(out + (.35 if whole else .1), y1)]
        rr = [rad * .7, rad * 1.0, rad * 1.08, rad * .92, rad * (.86 if whole else .5), rad * (1.25 if whole else .06)]
        strand(p, path, rr, 6, .76, 1.0, .0 if i % 2 else .22, roofed=True)
        if last:          # the clefts between two ropes are narrower than a body and deep enough to hang in
            for j in (2, 3, 4):
                p.hull([q + np.array([o[0], 0, o[1]]) * k for q, w in ((last[0][j], last[1][j]), (last[0][j + 1], last[1][j + 1]), (path[j], rr[j]), (path[j + 1], rr[j + 1])) for k in (-.3, w * .9)])
        last = path, rr
        if whole:
            feet.append((P3(out + .4, foot), rad))
        # thinner ones in front and behind
        for q in range(2):
            v = s + r.uniform(-.6, .6) * gap
            c2, o2, lip2, top2, end2, foot2 = cliff.at(v)
            t = front(v) - r.uniform(.25, .50) if q == 0 else out - r.uniform(1.0, 1.5) * edge
            y = level(v) - (.52 if q == 0 else 1.1)
            l = H * r.uniform(.16, .40)
            p.spike((c2[0] + o2[0] * t, y, c2[1] + o2[1] * t), (c2[0] + o2[0] * (t + .1), y - l, c2[1] + o2[1] * (t + .1)), .30 + .03 * l, FALL, FALL_PALE, 4, .40)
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
                p.m.add_f(f, cc, 0, .62)
                p.hull([x - np.array([o[0], 0, o[1]]) * k for x in (prev[j], prev[j + 1], row[j + 1], row[j]) for k in (0, .5)])
        prev = row
    # spray that froze where it landed
    for (q, rad) in feet:
        a = r.uniform(0, 6.28)
        p.snow(q + [math.cos(a) * .5, -.25, math.sin(a) * .5], (rad * 3.4, r.uniform(.7, 1.3), rad * 3.0), rot("y", r.uniform(0, 90)), firm=True)
        for _ in range(2):
            b = r.uniform(0, 6.28)
            e = q + np.array([math.cos(b) * rad * 1.5, 0, math.sin(b) * rad * 1.5])
            tip = e + [math.cos(b) * .3, r.uniform(.8, 1.9), math.sin(b) * .3]
            p.spike(e - [0, .4, 0], tip, .42, FALL, FALL_PALE, 5, .8)
            p.hull([e + [.38 * math.cos(t), -.4, .38 * math.sin(t)] for t in np.arange(5) * 1.2566] + [tip])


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
            v = [p.m.v[k].copy() for k in f]
            p.skin += [(v[0], v[1], v[2]), (v[0], v[2], v[3])]          # it lies up to a third of a metre over the ground where that dips
            p.m.add_f(f, [t[0] for t in q], sg, [t[1] for t in q])


def build_falls(path, terrain):
    g = ground_of(terrain)
    great, low, high = (Cliff(W.SCARPS[i], g) for i in (0, 1, 2))
    a = Part(301)
    curtain(a, great, great.s_of(99), great.s_of(79.5), ((.0, .16), (.36, .60), (.84, 1.0)), 1.6, 3.4)
    brook(a, g, [(91, -137), (90.5, -132), (89.5, -127), (89, -123.5)], 5)
    ribbon(a, g, [(89, -112.5), (87, -107), (84, -101), (83, -95), (80, -88)], 11, 3.2, jag=1.0)
    b = Part(302)
    curtain(b, low, low.s_of(-35.5), low.s_of(-56.5), ((.0, .13), (.30, .47), (.68, .80), (.94, 1.0)), 1.6, 3.0)
    brook(b, g, [(-46, -117.5), (-44.5, -114.0), (-45.5, -110.6)], 8, 3.4, 3.6)
    brook(b, g, [(-41, -133), (-43.5, -128), (-46, -123.4)], 11)
    ribbon(b, g, [(-46, -101), (-43, -95), (-37, -88), (-31, -80), (-26, -72)], 12, 3.4, jag=1.0)
    curtain(b, high, high.s_of(-39.5), high.s_of(-53.5), ((.0, .30), (.55, 1.0)), 1.5, 1.6)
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
        p.hull([p.m.v[q + k] for q in (a, b) for k in range(M)])
    for q, turn in ((rows[0][0], 1), (rows[N][0], -1)):          # its two ends, where they stand clear of the hill
        p.m.add_f([q + k for k in range(M)][::turn], ROCK[2], 0)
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
