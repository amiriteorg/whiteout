"""The Serpent's Sanctuary: a cave under the glacier, a place of its own. Dark columnar rock, leaning crystals with emerald light in them, a frozen fall under the one
opening in the roof, a pool as still as glass, and a causeway to a door that nobody has opened. The serpent that sleeps round it is sleeper.py; both share this origin.
y = 0 is the surface of the pool; one comes in at +Z and the door stands at -Z."""
import json
import os
import random
from craft import *
from house import *
from rest import courses, spandrel
import spec

GEN = "tools/art/places/sanctuary.py"
BASALT = (lin("#77707C"), lin("#666474"), lin("#857A7E"), lin("#5E6074"), lin("#726B7C"))
HEWN = (lin("#8C8792"), lin("#7D7A88"), lin("#978C90"), lin("#726F80"))        # what hands have worked
PALE = (lin("#A9A4A9"), lin("#9A969F"), lin("#B5ACAB"))       # the two who stand guard
DARKEST = (lin("#4A5568"), lin("#525A70"), lin("#435064"))
EM = [lin("#12587A"), lin("#1A86A4"), lin("#2AB8CC"), lin("#52DEE4"), lin("#BCF8F8")]
CAVE_SNOW, CAVE_SIDE = lin("#DCE2EC"), lin("#AAB9D4")
RX, RZ = 21.5, 28.5
POOL = (3.0, 0.0, 12.5, 10.0)
LAND, TERR = 1.5, 3.9             # the landing before the steps, the terrace before the door
SUN = np.array([-0.80661, 0.40674, -0.42888])      # Atmosphere.TO_SUN: the opening lies on this line
HOLE = np.array([-19.0, 13.2, -9.0])
ISLE = (6.0, 4.0)

sm = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1)))


def wav(x, z, f=1.0, s=0.0):
    """Slow, even unevenness, -1 to 1."""
    return (math.sin(x * .31 * f + 1.7 + s) * math.cos(z * .27 * f - .6 + s * 2) + .6 * math.sin(x * .73 * f - z * .52 * f + s * 3)) / 1.6


def wallward(x, z):
    """0 in the middle, 1 at the rock."""
    return (abs(x / RX) ** 2.5 + abs(z / RZ) ** 2.5) ** .4


def brim(x, z):
    """1 on the edge of the pool, less inside."""
    a = math.atan2(z - POOL[1], x - POOL[0])
    return math.hypot((x - POOL[0]) / POOL[2], (z - POOL[1]) / POOL[3]) / (1 + .06 * math.sin(3 * a + 1) + .04 * math.sin(5 * a))


def ground(x, z):
    h = .62 + .22 * wav(x, z) + 2.3 * sm(9, 23, z) + 1.3 * sm(.74, 1.0, wallward(x, z)) + 1.2 * sm(-6, -14, z) * sm(7, 12, abs(x))
    h += .9 * sm(13, 17, x) * sm(6, 14, z)
    d = brim(x, z)
    h = -.7 + (h + .7) * sm(.88, 1.30, d)
    i = math.hypot(x - ISLE[0], z - ISLE[1])
    return max(h, .62 - 1.3 * sm(1.7, 4.2, i))


def rim(t, k=1.0):
    """A point of the cave's outline; t goes round from +x over +z."""
    c, s = math.cos(t), math.sin(t)
    w = 1 + .035 * math.sin(4 * t + .8) + .025 * math.sin(7 * t)
    return np.array([RX * math.copysign(abs(c) ** .8, c) * k * w, 0, RZ * math.copysign(abs(s) ** .8, s) * k * w])


# ---- pieces --------------------------------------------------------------
def column(p, m, x, z, y0, y1, r, n=6, lean_=(0, 0), snow=.35, face_=None, col=BASALT, solid=False, jag=.18, snowcol=None):
    """A basalt column: every side its own tone, the top broken off aslant, snow lying thick on it. face_: only sides that look that way are made."""
    R = m.r
    ph = R.uniform(0, 6)
    a = ph + np.arange(n) * 2 * PI / n + np.array([R.uniform(-.16, .16) for _ in range(n)])
    rr = [r * R.uniform(.86, 1.12) for _ in range(n)]
    H = y1 - y0
    sl = np.array([R.uniform(-1, 1), R.uniform(-1, 1)]) * jag
    lo = [np.array([x + math.cos(t) * q, y0, z + math.sin(t) * q]) for t, q in zip(a, rr)]
    hi = [np.array([x + lean_[0] * H + math.cos(t) * q * .93, y1 + (sl[0] * math.cos(t) + sl[1] * math.sin(t)) * r * 1.3, z + lean_[1] * H + math.sin(t) * q * .93]) for t, q in zip(a, rr)]
    c0 = m.tone(col, .10)
    for i in range(n):
        j = (i + 1) % n
        o = np.array([math.cos((a[i] + a[j] + (2 * PI if j == 0 else 0)) / 2), 0, math.sin((a[i] + a[j] + (2 * PI if j == 0 else 0)) / 2)])
        if face_ is not None and o @ np.asarray(face_) < -.35:
            continue
        c = c0 * R.uniform(.74, 1.22)
        m.face([lo[i], lo[j], hi[j], hi[i]], [c * .72, c * .72, c * 1.08, c * 1.08], n=o)
    m.face(hi, c0 * 1.2, n=UP)
    if snow:
        m.snowcap([q + (q - np.mean(hi, 0)) * .06 for q in hi], snow, lip=.5, dome=.4, low=CAVE_SIDE)
    if solid:
        p.lump(lo + hi)
    return np.mean(hi, 0)


def crag(p, m, x, z, s, n=4, solid=True):
    """A knot of short columns pushed up together, the snow lying over them like bread."""
    R = m.r
    y = ground(x, z)
    pts = []
    d = R.uniform(0, 6)
    for i in range(n):
        a = d + i * 2.3
        q = s * (.0 if i == 0 else R.uniform(.55, .85))
        h = s * (1.25 if i == 0 else R.uniform(.45, 1.0))
        cx, cz = x + math.cos(a) * q, z + math.sin(a) * q
        column(p, m, cx, cz, y - .5, y + h, s * R.uniform(.42, .60), 5 if i else 6, (R.uniform(-.12, .12), R.uniform(-.12, .12)), .16 + .12 * s, jag=.34)
        pts += [(cx + e * s * .42, yy, cz + f * s * .42) for e in (-1, 1) for f in (-1, 1) for yy in (y - .5, y + h * .85)]
    if solid:
        p._solid("Shore").merge(_hull(pts))


def shard(p, m, a, d, L, r, n=6, em=(.38, .82), solid=False, tip=.70, part=None):
    """A great crystal: cold on its edges, lit from the middle."""
    R = m.r
    a, d = np.asarray(a, float), unit(np.asarray(d, float))
    x = unit(np.cross(d, [.2, .1, 1.0]))
    y = np.cross(d, x)
    ph = R.uniform(0, 6)
    an = ph + np.arange(n) * 2 * PI / n + np.array([R.uniform(-.2, .2) for _ in range(n)])
    ring_ = lambda t, k, w=0.0: [a + d * (L * t + w * math.cos(q - ph) * r) + (x * math.cos(q) + y * math.sin(q)) * r * k for q in an]
    r0, r1, r2 = ring_(0, .82), ring_(tip * .46, 1.0), ring_(tip, .94, .55)
    e = a + d * L + x * r * .22
    if m.lod:
        n_ = n
    for i in range(n):
        j = (i + 1) % n
        o = (r1[i] + r1[j]) / 2 - (a + d * L * tip * .46)
        k = R.random()
        for (u0, u1, v1, v0), q in (((r0[i], r0[j], r1[j], r1[i]), 0), ((r1[i], r1[j], r2[j], r2[i]), 1)):
            c = [u0 * .5 + v1 * .5 + (u1 - u0) * R.uniform(-.2, .2)][0]        # each side broken into four planes round a point inside it
            for s_, t_ in ((u0, u1), (u1, v1), (v1, v0), (v0, u0)):
                g = R.random()
                lit = mix(EM[1], EM[3], g) if g < .75 else EM[4]
                m.face([s_, t_, c], [mix(EM[1], lit, .35), mix(EM[1], lit, .35), lit], em[0] + (em[1] - em[0]) * g, n=o)
        c = mix(EM[2], EM[4], R.random())
        m.face([r2[i], r2[j], e], [mix(EM[2], c, .6)] * 2 + [EM[4]], em[1], n=(r2[i] + r2[j]) / 2 - (a + d * L * tip) + d * r * .4)
        if r > .5:                      # the edge catches light
            w = .045 * r + .02
            for u, v in ((r0[i], r1[i]), (r1[i], r2[i])):
                f = unit(np.cross(d, u - a - d * ((u - a) @ d)))
                h_ = unit(u - a - d * ((u - a) @ d)) * .012
                m.face([u - f * w + h_, u + f * w + h_, v + f * w + h_, v - f * w + h_], [EM[3], EM[3], EM[4], EM[4]], em[1], n=h_)
    if solid:
        t = [v for v in r0 + r1 + r2] + [e]
        p.lump([v for v in t])


# ---- the room ------------------------------------------------------------
def floor(p):
    """Snow over rock in broad planes; the same planes are walked on."""
    m = p.part("Floor", (0, 0, 0))
    R = m.r
    st = 2.62
    nx, nz = int(2 * (RX + 2.4) / st) + 1, int(2 * (RZ + 2.4) / st) + 1
    V, keep = {}, []
    for i in range(nx + 1):
        for j in range(nz + 1):
            x, z = (i - nx / 2) * st, (j - nz / 2) * st
            x, z = x + R.uniform(-.5, .5) + (st / 2 if j % 2 else 0) * .6, z + R.uniform(-.5, .5)
            V[i, j] = np.array([x, ground(x, z), z])
    for i in range(nx):
        for j in range(nz):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            c = np.mean(q, 0)
            if wallward(c[0], c[2]) < 1.07:
                keep.append((i, j))
    sol = p._solid("Floor")
    ids, edge = {}, {}

    def vid(k):
        if k not in ids:
            ids[k] = sol.add_v([V[k]])
        return ids[k]
    for i, j in keep:
        a, b, c, d = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
        t = ((a, b, c), (a, c, d)) if abs(V[a][1] - V[c][1]) < abs(V[b][1] - V[d][1]) else ((a, b, d), (b, c, d))
        for f in t:
            q = [V[k] for k in f]
            y = np.mean([v[1] for v in q])
            n = unit(np.cross(q[1] - q[0], q[2] - q[0]))
            k = mix(CAVE_SNOW, CAVE_SIDE, np.clip((1 - n[1]) * 3.6 + R.uniform(0, .30), 0, .8))
            if y < .05:
                k = mix(k, EM[1], .6)
            m.face(q, k, n=UP)
            sol.add_f([vid(v) for v in f], SNOW)
            for u in range(3):
                e = (f[u], f[(u + 1) % 3])
                edge[e] = edge.get(e, 0) + 1
    ap = sol.add_v([(0, -9.0, 0)])
    for a, b in edge:
        if (b, a) not in edge:
            sol.add_f([vid(b), vid(a), ap], SNOW)


def shell(p):
    """What closes the cave behind the columns, and the ice of the glacier in its roof; an outer skin keeps the sun out."""
    m = p.part("Shell", (0, 0, 0))
    R = m.r
    N = 36
    lv = ((-1.5, 1.04), (4.5, 1.08), (9.5, 1.05), (13.4, .93), (16.6, .70), (18.8, .40), (19.4, .0))
    G = []
    for y, k in lv:
        G.append([rim(2 * PI * i / N, k * (1 + R.uniform(-.035, .035))) + UP * (y + (R.uniform(-.7, .7) if 0 < k < 1.06 else 0)) for i in range(N)])
    to = lambda v: np.linalg.norm((v - HOLE) - SUN * ((v - HOLE) @ SUN))
    for a in range(len(lv) - 1):
        for i in range(N):
            j = (i + 1) % N
            q = [G[a][i], G[a][j], G[a + 1][j], G[a + 1][i]]
            for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + a) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = [np.asarray(v) for v in f]
                c = np.mean(f, 0)
                if np.linalg.norm(np.cross(f[1] - f[0], f[2] - f[0])) < 1e-6 or (to(c) < 3.9 and (c - HOLE) @ SUN > -9):
                    continue
                inw = np.array([0, 7.0, 0]) - c
                ice = a >= 3 and wav(c[0], c[2], 1.5, 2) > .05
                if ice:
                    pt = sum(v * w for v, w in zip(f, R.choice(((.5, .3, .2), (.2, .5, .3), (.3, .2, .5))))) - unit(inw) * .5        # ice: each pane broken round a point, a thread of light along some breaks
                    lit = mix(EM[1], EM[3], R.random() ** 1.6)
                    for u in range(3):
                        g, a_, b_ = R.random(), f[u], f[(u + 1) % 3]
                        m.face([a_, b_, pt], [mix(EM[0], EM[1], g), mix(EM[0], EM[1], g * .7), mix(EM[0], lit, .5 + .5 * g)], .18 + .40 * g, n=inw)
                        if g > .78:
                            w_ = unit(np.cross(pt - a_, inw)) * .045
                            h_ = unit(inw) * .05
                            m.face([a_ - w_ * .4 + h_, a_ + w_ * .4 + h_, pt + w_ + h_, pt - w_ + h_], [EM[1], EM[1], EM[3], EM[3]], .75, n=inw)
                else:
                    k = m.tone(DARKEST, .14) * (1.15 if a < 3 else .85)
                    m.face(f, k, n=inw)
                m.face([v + unit(v * [1, .6, 1] - np.array([0, 3.0, 0])) * .8 for v in f], DARKEST[0], n=-inw)
    d = p.part("Daylight", tuple(HOLE + SUN * 7.5))          # the day itself, seen from below: casts no shadow in the game
    x_ = unit(np.cross(SUN, UP))
    y_ = np.cross(x_, SUN)
    e_ = [HOLE + SUN * 7.5 + (x_ * math.cos(t) + y_ * math.sin(t)) * 7.5 for t in np.arange(10) * PI / 5]
    for u, v in zip(e_, e_[1:] + e_[:1]):
        d.face([u, v, HOLE + SUN * 7.5], [lin("#FFD39A"), lin("#FFD39A"), lin("#FFF3DA")], .97, n=-SUN)
    # the throat of the opening, sun on its far side
    x, y = unit(np.cross(SUN, UP)), None
    y = np.cross(x, SUN)
    for i in range(11):
        t = 2 * PI * i / 11
        o = x * math.cos(t) + y * math.sin(t)
        b = HOLE + o * R.uniform(3.7, 4.5) - SUN * 1.5
        e = b + SUN * R.uniform(6.0, 8.5) + o * R.uniform(.3, 1.6)
        w = np.cross(SUN, o) * R.uniform(1.25, 1.7)
        warm = lin("#D9BFA0") if o @ np.array([1, .3, .5]) > -.2 else lin("#A9907F")
        c = warm * R.uniform(.75, 1.05)
        mid = (b + e) / 2 - o * R.uniform(.1, .7)
        for u, v, k, nn in ((b, mid, .55, o), (mid, e, .95, o)):
            m.face([u - w, u + w, v + w, v - w], [c * k * .8, c * k * .8, c * k, c * k], .20 if k < .9 else .38, n=-nn)
        m.face([b - w, b + w, b + w * .8 + o * 2.4, b - w * .8 + o * 2.4], m.tone(BASALT, .1), n=-SUN)
        if o[1] < .2:
            m.snowcap([mid - w * .8 - o * .1, mid + w * .8 - o * .1, e + w * .7 - o * .15, e - w * .7 - o * .15], .5, up=-o, low=lin("#E8C8A8"))


def rock(p):
    """The columns: a rank against the wall, shorter ones before it, and those that hang from the roof."""
    m = p.m
    R = m.r
    n = 84
    for i in range(n):
        t = 2 * PI * (i + R.uniform(-.3, .3)) / n
        q = rim(t, R.uniform(.945, 1.0))
        x, z = q[0], q[2]
        if np.hypot(x + 19, z + 5.5) < 6.2 and x < 0:           # the fall
            continue
        inw = -unit(q)
        h = 5.6 + 3.4 * wav(x, z, 1.7, 1) + R.uniform(-1.8, 2.6) + 3.0 * sm(-14, -24, z)
        column(p, m, x, z, -1.0, max(3.2, h), R.uniform(1.15, 1.75), 6, (inw[0] * R.uniform(-.02, .05), inw[2] * R.uniform(-.02, .05)), R.uniform(.35, .6) if h < 11 else .2, inw)
        if R.random() < .55 and z > -13:
            q = rim(t + R.uniform(-.03, .03), R.uniform(.86, .90))
            column(p, m, q[0], q[2], ground(q[0], q[2]) - .8, ground(q[0], q[2]) + R.uniform(.7, 2.8), R.uniform(.8, 1.25), 6, snow=R.uniform(.3, .5), face_=inw, jag=.25)
    nb = 30
    for i in range(nb):                 # what stops a body: a wall of blocks just inside the columns
        a, b = rim(2 * PI * i / nb, .92), rim(2 * PI * (i + 1) / nb, .92)
        c = (a + b) / 2
        M = frame(b - a)
        out = unit(c)
        c = c + out * 1.4
        p.wall((c[0], 6.0, c[2]), (2.8, 15.0, np.linalg.norm(b - a) + 1.0), M, part="Shell")
    for i in range(46):                 # from the roof
        a, k = R.uniform(0, 2 * PI), R.uniform(.12, .86)
        q = rim(a, k)
        y = 19.0 - 5.2 * k ** 2.2
        if np.linalg.norm(np.cross(q + UP * y - HOLE, SUN)) < 5.5 or (abs(q[0]) < 9 and q[2] < -13):
            continue
        L = R.uniform(1.2, 4.2) * (.6 + .7 * k)
        r = R.uniform(.55, 1.1)
        c = m.tone(BASALT, .1) * .8
        an = R.uniform(0, 6) + np.arange(5) * 2 * PI / 5
        hi = [q + np.array([math.cos(t) * r * 1.15, y + 1.2, math.sin(t) * r * 1.15]) for t in an]
        lo = [q + np.array([math.cos(t) * r * .55, y - L + R.uniform(-.5, .5), math.sin(t) * r * .55]) for t in an]
        for j in range(5):
            u = (j + 1) % 5
            f = c * R.uniform(.75, 1.25)
            m.face([hi[j], hi[u], lo[u], lo[j]], [f * .6, f * .6, f * 1.1, f * 1.1], n=(hi[j] + hi[u]) / 2 - q - UP * (y + 1.2))
        m.face(lo, c * .6, n=-UP)
        if R.random() < .6:
            m.icicles(lo[0], lo[2], 2, .4, 1.3, .07)
    # knots of rock on the shores: the left bank, the near bank, the island, what the serpent lies on
    m = p.part("Shore", (0, 0, 0))
    m.r = R
    for x, z, s, k in ((-13.4, 13.6, 1.5, 4), (-16.6, 8.0, 1.7, 4), (-6.2, 11.6, .95, 3), (1.4, 12.9, 1.25, 4), (6.3, 13.9, .9, 3), (9.7, 14.3, 1.4, 4), (-1.8, 20.2, 1.0, 3), (4.6, 19.6, 1.55, 4), (-11.2, 20.5, 1.5, 4), (14.6, 20.0, 1.7, 4),
                       (17.6, 1.6, 1.3, 3), (-10.0, 4.4, .62, 3), (8.2, 5.2, .62, 3), (4.2, 2.3, .5, 2), (8.8, -11.2, 1.35, 4), (6.2, -12.2, 1.1, 3), (15.4, -3.0, 1.2, 3)):
        crag(p, m, x, z, s, k)


def crystals(p):
    m = p.part("Crystals", (0, 0, 0))
    R = m.r
    g = lambda x, z: np.array([x, ground(x, z) - .6, z])
    big = [((17.0, 13.0), (-.30, 1, -.12), 13.5, 1.55), ((19.4, 6.6), (-.42, 1, .05), 14.5, 1.75), ((14.0, 18.2), (.10, 1, -.05), 5.2, .85), ((15.6, 10.2), (.16, 1, .10), 6.6, .95),
           ((-18.4, 15.6), (.36, 1, -.16), 14.0, 1.55), ((-19.6, 9.6), (.20, 1, .05), 11.0, 1.30), ((-15.4, 17.4), (-.12, 1, .1), 5.6, .80), ((-17.0, 4.6), (.24, 1, .12), 6.4, .85),
           ((18.6, -1.6), (-.34, 1, .20), 9.0, 1.15), ((17.4, 4.0), (-.1, 1, .3), 4.4, .62), ((-13.4, -13.6), (.25, 1, .25), 6.0, .80), ((-10.9, -14.4), (-.15, 1, .3), 4.0, .55), ((19.0, -14.0), (-.30, 1, .3), 10.5, 1.25),
           ((8.2, 11.9), (.20, 1, -.15), 2.6, .42), ((-8.6, 9.6), (-.25, 1, .1), 2.2, .36), ((7.6, 3.0), (.3, 1, -.1), 1.7, .28)]
    for (x, z), d, L, r in big:
        shard(p, m, g(x, z), d, L, r, solid=False)
        d_ = unit(d)
        q = g(x, z)
        k = min(L * .7, 4.0)
        p._solid("Crystals").merge(_hull([q + np.array([math.cos(t) * r, 0, math.sin(t) * r]) + d_ * e for t in np.arange(6) * PI / 3 for e in (0, k)]))
        for i in range(3 if r > .7 else 2):             # its brood
            a = R.uniform(0, 6)
            o = np.array([math.cos(a), 0, math.sin(a)]) * r * R.uniform(1.0, 1.5)
            v = q + o
            shard(p, m, g(v[0], v[2]), np.asarray(d) * [.4, 1, .4] + o * .28, L * R.uniform(.16, .30) + .6, r * R.uniform(.26, .40), 5, (.30, .70))
    for x, y, z, d, L, r in ((9.5, 18.0, 9.0, (-.2, -1, -.2), 8.0, 1.05), (12.5, 17.0, 5.5, (.1, -1, .1), 5.0, .75), (-9.5, 18.0, 12.0, (.15, -1, -.1), 6.6, .95), (-3.0, 19.2, 7.0, (.1, -1, .1), 4.6, .70), (3.5, 19.4, 1.0, (-.1, -1, 0), 4.0, .62), (14.5, 15.5, -5.5, (-.3, -1, .1), 6.5, .85),
                              (6.8, 18.6, 15.5, (-.1, -1, -.25), 6.0, .80), (-6.0, 19.0, -3.0, (.25, -1, .1), 5.2, .75), (-12.5, 17.2, 4.2, (.1, -1, .2), 6.2, .85), (1.0, 19.0, 19.0, (0, -1, -.2), 4.0, .7), (-14.5, 15.5, 19.5, (.2, -1, -.3), 6.5, .9), (0.5, 18.6, -9.5, (.1, -1, .2), 3.6, .55)):
        shard(p, m, (x, y, z), d, L, r, 6, (.34, .85))


def _hull(pts):
    s = Shape(1)
    s.hull(pts, SNOW)
    return s


def fall(p):
    """Water that stopped: two leaps, a shelf of snow between them, the daylight coming in above."""
    m = p.part("Fall", (0, 0, 0))
    R = m.r
    white, blue, deep = lin("#E6F4F6"), lin("#A9DCE6"), lin("#5FB0C2")
    tiers = [((-17.6, .6), (-18.2, -11.2), 11.6, 6.2, 0), ((-14.9, 1.2), (-15.4, -10.8), 6.0, .2, 0), ((-12.8, -9.6), (-10.4, -12.6), 3.6, .1, 1)]
    for a, b, y1, y0, small in tiers:
        S = Side(a, b)
        # the rock it comes over
        k = max(3, int(S.L / 1.9))
        for i in range(k):
            s = S.L * (i + .5) / k
            c = S.at(s, 0, -1.25 - R.uniform(0, .3))
            column(p, m, c[0], c[2], -1, y1 + R.uniform(-.35, .5), 1.35, 6, snow=.5, face_=S.n)
            if not small:
                c = S.at(s + .5, 0, -3.3)
                column(p, m, c[0], c[2], -1, y1 + R.uniform(.2, 1.4), 1.5, 6, snow=.5, face_=S.n)
        s = .15
        while s < S.L - .3:
            w = R.choice((.38, .55, .8, 1.3, 1.9)) * R.uniform(.85, 1.15) * (.6 if small else 1)
            dp = R.uniform(.12, .75)
            stop = R.random() < .36
            yb = y0 + (R.uniform(.25, .6) * (y1 - y0) if stop else R.uniform(-.1, .5))
            y_ = y1 + R.uniform(-.1, .25)
            rows = ((y_ + .12, -.7, .7), (y_ - .15, dp * .45, .85), (y_ - (y_ - yb) * .45, dp * .8, .92), (yb, dp * (1.25 if not stop else .3), .95 if not stop else .06))
            g = R.random()
            cs = [white, mix(white, blue, .3), mix(blue, white, g * .6), mix(deep, blue, .2 + g * .5)]
            es = (.06, .10, .16 + .12 * g, .24 + .2 * g)
            pr = lambda y, z, k: [S.at(s + w * (.5 + e * k), y, z - (0 if abs(e) < .4 else dp * .8)) for e in (-.5, -.22, .22, .5)]
            Q = [pr(*q) for q in rows]
            for i in range(3):
                for j in range(3):
                    sh = (.86, 1.0, .93)[j]
                    m.face([Q[i][j], Q[i][j + 1], Q[i + 1][j + 1], Q[i + 1][j]], [cs[i] * sh, cs[i] * sh, cs[i + 1] * sh, cs[i + 1] * sh], es[i + 1], n=S.n + S.d * (j - 1) * .8)
            s += w * R.uniform(.72, 1.05)
        for i in range(0 if small else 5):              # ledges it broke over, snow on them
            q = S.at(S.L * (i + R.uniform(.2, .8)) / 5, 0, .35)
            y, w = y0 + (y1 - y0) * R.uniform(.22, .78), R.uniform(.7, 1.5)
            column(p, m, q[0], q[2], y - .9, y, w * .62, 5, snow=.42, face_=S.n, jag=.2)
            m.icicles(S.at(S.L * (i + .5) / 5 - w * .5, y - .15, 1.0), S.at(S.L * (i + .5) / 5 + w * .5, y - .15, 1.0), 4, .4, 1.3, .08)
        for i in range(4 if not small else 2):          # where it landed
            q = S.at(R.uniform(.4, S.L - .4), 0, R.uniform(.5, 1.1))
            h = R.uniform(.5, 1.2)
            m.block((q[0], y0 + h * .2, q[2]), (R.uniform(.9, 1.7), h, R.uniform(.8, 1.4)), (white, blue), rot("y", R.uniform(0, 90)), cut=.3, jit=.12, cuts=4, em=.12, sink=True)
        p.wall(S.at(S.L / 2, y1 / 2 - .5, -1.1), (S.L + 1.4, y1 + 1.0, 3.0), S.M)
        if small:
            continue
        p.wall(S.at(S.L / 2, y1 / 2 - .5, -3.2), (S.L + 2.0, y1 + 2.0, 2.4), S.M)


# ---- what was built -------------------------------------------------------
def rarch(c, w, y0, ys, y1):
    f = lambda y: w / 2 * math.sqrt(max(0.0, 1 - max(0.0, (y - ys) / (y1 - ys)) ** 2))
    return (y0, y1, lambda y: c - f(y), lambda y: c + f(y))


def arcline(c, w, y0, ys, y1, n=8):
    return [(c - w / 2, y0)] + [(c - w / 2 * math.cos(t), ys + (y1 - ys) * math.sin(t)) for t in np.linspace(0, PI, n + 1)] + [(c + w / 2, y0)]


def moulding(m, S, q, c, w, z0, z1, col, k=1.0, joints=True):
    """A band of dressed stone round an arch line q, standing from z0 to z1, w wide."""
    e = [np.array(v) + w * unit(np.array([v[0] - c[0], max(v[1] - c[1], 0) if v[1] > c[1] else 0]) if abs(v[0] - c[0]) + abs(v[1] - c[1]) > 0 else np.array([0, 1.0])) for v in q]
    for i in range(len(q) - 1):
        t = m.tone(col, .09) * k
        a, b, u, v = q[i], q[i + 1], e[i], e[i + 1]
        m.face([S.at(*a, z1), S.at(*b, z1), S.at(*v, z1), S.at(*u, z1)], t, n=S.n)
        m.face([S.at(*u, z1), S.at(*v, z1), S.at(*v, z0), S.at(*u, z0)], np.minimum(t * 1.15, 1), n=S.at(*u) + S.at(*v) - 2 * S.at(*c))
        m.face([S.at(*a, z1), S.at(*b, z1), S.at(*b, z0), S.at(*a, z0)], t * .62, n=2 * S.at(*c) - S.at(*a) - S.at(*b))


TREE = [[(.13, .15), (.15, 1.6), (.13, 2.7), (.24, 3.7), (.16, 4.6), (.24, 5.6)], [(.15, 1.9), (.62, 2.75), (1.30, 2.95), (1.72, 2.45)], [(.15, 2.5), (.55, 3.45), (1.15, 3.85), (1.78, 3.62)], [(.22, 3.3), (.50, 4.25), (1.05, 4.85)], [(.20, 4.0), (.42, 5.0), (.72, 5.35)],
        [(.92, 2.84), (1.10, 2.25)], [(1.12, 2.90), (1.52, 3.22)], [(.82, 3.62), (.92, 4.30), (1.25, 4.55)], [(1.15, 3.85), (1.50, 4.25)], [(.50, 4.25), (.62, 4.75)], [(.36, 2.27), (.75, 2.25)], [(.15, .85), (.55, .50), (1.25, .36)], [(.14, .55), (.42, .22)]]


def statue(p, m, x, y, z, s=1.0, turn=0.0, veil=False):
    """One of the two: robe to the ground, hands folded, ears that hear everything, and a face that has stopped waiting."""
    R = m.r
    M = rot("y", turn)
    o = np.array([x, y, z])
    put = lambda a, b, c: o + M @ np.array([a, b, c]) * s
    m.block(o + UP * .42 * s, (1.9 * s, .86 * s, 1.75 * s), HEWN, M, cut=.08, jit=.02, cuts=3, sink=True)
    m.bar(o + UP * .92 * s, (1.62 * s, .18 * s, 1.5 * s), m.tone(HEWN, .05) * 1.1, M, skip="y")
    p.wall(o + UP * 2.2 * s, (1.7 * s, 4.6 * s, 1.55 * s), M)
    y0 = 1.0
    n = 14
    prof = ((.0, .74, .60, .10), (.55, .66, .54, .10), (1.7, .56, .46, .075), (2.75, .47, .37, .035), (3.35, .55, .36, .01), (3.72, .46, .30, 0), (3.92, .17, .16, 0))
    c0 = m.tone(PALE, .04)
    G = []
    for h, rx, rz, fold in prof:
        G.append([put(math.cos(t) * (rx + (fold if i % 2 else -fold)), y0 + h, math.sin(t) * (rz + (fold if i % 2 else -fold))) for i, t in enumerate(np.arange(n) * 2 * PI / n)])
    for a in range(len(G) - 1):
        for i in range(n):
            j = (i + 1) % n
            c = c0 * (R.uniform(.90, 1.08) * (.86 + .04 * a) * (1.06 if i % 2 else .94))
            m.face([G[a][i], G[a][j], G[a + 1][j], G[a + 1][i]], c, n=(G[a][i] + G[a][j]) / 2 - put(0, y0 + prof[a][0], 0) + UP * .1)
    for e in (-1, 1):                   # sleeves
        sh, el, wr = put(e * .50, y0 + 3.50, .02), put(e * .60, y0 + 2.72, .16), put(e * .13, y0 + 2.86, .52)
        m.pole([sh, el, wr], [.17 * s, .21 * s, .19 * s], [c0 * .98, c0 * .9, c0 * 1.05], 6)
        for k in (0, 1):
            m.face([el + UP * -.12 * s, wr + UP * -.12 * s, put(e * .20, y0 + 1.95, .50), put(e * .52, y0 + 2.0, .30)], c0 * (.92 if k == 0 else .7), n=M @ np.array([e * .4, 0, 1.0]) * (1 if k == 0 else -1))
    m.hull([put(a, y0 + b, c) for a, b, c in ((-.13, 2.84, .60), (.13, 2.84, .60), (-.10, 3.02, .56), (.10, 3.02, .56), (0, 2.96, .72), (0, 2.80, .68))], c0 * 1.1)
    hd = y0 + 3.86                      # head
    face_pts = [(0, .02, .20), (-.10, .10, .20), (.10, .10, .20), (-.17, .30, .13), (.17, .30, .13), (-.15, .50, .15), (.15, .50, .15), (0, .62, .12), (-.17, .45, -.12), (.17, .45, -.12), (0, .60, -.12), (0, .16, -.10), (0, .33, .235)]
    m.hull([put(a, hd + b, c) for a, b, c in face_pts], lambda nn, _: c0 * (1.06 + .08 * nn[1]))
    m.face([put(-.035, hd + .40, .20), put(.035, hd + .40, .20), put(0, hd + .24, .29)], c0 * 1.15, n=M @ np.array([0, .3, 1.0]))
    for e in (-1, 1):
        m.face([put(e * .035, hd + .385, .222), put(e * .125, hd + .375, .190), put(e * .115, hd + .355, .192), put(e * .035, hd + .36, .226)], c0 * .38, n=M @ np.array([0, 0, 1.0]))          # closed eyes
        a, b, c, t = put(e * .165, hd + .42, .06), put(e * .165, hd + .24, .02), put(e * .15, hd + .34, -.10), put(e * .66, hd + .58, -.14)
        m.face([a, b, t], c0 * 1.08, n=M @ np.array([0, 0, 1.0]))
        m.face([a, c, t], c0 * .95, n=UP)
        m.face([b, c, t], c0 * .7, n=-UP - M @ np.array([0, 0, .3]))
    hood = [(-.24, .66, -.02), (.24, .66, -.02), (0, .76, -.10), (-.28, .30, -.18), (.28, .30, -.18), (-.30, -.10, -.16), (.30, -.10, -.16), (0, .55, -.36), (0, -.05, -.34), (-.19, .50, .10), (.19, .50, .10), (0, .70, .12)]
    m.hull([put(a, hd + b, c) for a, b, c in hood], lambda nn, _: c0 * (.80 + .12 * nn[1]))
    m.snowcap([put(a, hd + .69, c) for a, c in ((-.20, .02), (.20, .02), (.16, -.24), (-.16, -.24))], .16 * s, low=CAVE_SIDE)
    for e in (-1, 1):
        m.snowcap([put(e * a, y0 + b, c) for a, b, c in ((.22, 3.80, .12), (.54, 3.50, .12), (.56, 3.48, -.14), (.22, 3.82, -.16))], .12 * s, low=CAVE_SIDE)
    m.snowbox(o + UP * 1.0 * s + M @ np.array([.55, 0, .5]) * s, (.7 * s, .5 * s), .14 * s, M, n=6)


def stand(p, m, x, z, y, yaw, name, mark):
    """Where a riddle is set: a plinth with a tilted head, a socket and a sign that still holds light."""
    M = rot("y", yaw)
    o = np.array([x, y, z])
    put = lambda a, b, c: o + M @ np.array([a, b, c])
    m.block(put(0, .10, 0), (1.25, .30, 1.15), HEWN, M, cut=.10, cuts=2, sink=True)
    m.bar(put(0, .62, -.02), (.62, .84, .52), m.tone(HEWN, .05), M, skip="yY", tap=(.80, .80))
    a = [put(e * .42, 1.02, .36) for e in (-1, 1)] + [put(e * .42, 1.24, -.34) for e in (1, -1)]
    n = unit(np.cross(a[1] - a[0], a[3] - a[0]))
    c = m.tone(HEWN, .04) * 1.12
    m.face(a, c, n=n)
    for i in range(4):
        j = (i + 1) % 4
        m.face([a[i], a[j], a[j] - n * .16, a[i] - n * .16], c * (.8, .7, .6, .7)[i], n=(a[i] + a[j]) / 2 - np.mean(a, 0))
    m.face([v - n * .16 for v in a], c * .45, n=-n)
    Mt = np.stack([unit(a[1] - a[0]), unit(a[3] - a[0]), n], 1)
    t = np.mean(a, 0)
    m.lathe([(.23, 0, HEWN[2]), (.25, .05, HEWN[2]), (.18, .05, HEWN[0]), (.16, .012, EM[1])], 9, Mt @ rot("x", 90), t, shine=.1, cap0=False, cap1=False)
    m.face([t + Mt @ np.array([math.cos(q) * .165, math.sin(q) * .165, .014]) for q in np.arange(9) * 2 * PI / 9], EM[0], .30, n=n)
    m.strokes([[(u * .095, v * .095) for u, v in l] for l in MARKS[mark]], .022, RUNE, Mt, t + n * .016, em=.97)
    M2 = M
    m.strokes([[(-.20, 0), (.20, 0)], [(-.12, -.10), (0, .10), (.12, -.10)]], .022, RUNE_D, M2, put(0, .60, .252), em=.90)
    p.wall(put(0, .6, 0), (.80, 1.3, .70), M)
    p.points[name] = tuple(t + n * .06)


def built(p):
    m = p.part("Works", (0, 0, 0))
    R = m.r
    # ---- the causeway: three low arches from the left bank to the landing
    A, B_ = np.array([-11.4, 0, -2.9]), np.array([-1.7, 0, -10.6])
    L = float(np.linalg.norm(B_ - A))
    f = (B_ - A) / L
    sd = np.cross(UP, f)
    W = 1.35
    at = lambda s, y, o=0.0: A + f * s + UP * y + sd * o
    na, pier = 3, .95
    span = (L - pier * (na + 1)) / na
    arc = lambda s: -9.0 if not any(0 <= s - (pier + i * (span + pier)) <= span for i in range(na)) else next(.12 + .86 * math.sin(PI * (s - (pier + i * (span + pier))) / span) ** .62 for i in range(na) if 0 <= s - (pier + i * (span + pier)) <= span)
    cuts = [0.0]
    for i in range(na):
        s0 = pier + i * (span + pier)
        cuts += [s0 - .001] + list(s0 + span * np.linspace(0, 1, 7)) + [s0 + span + .001]
    cuts.append(L)
    for a, b in zip(cuts, cuts[1:]):
        if b - a < .01:
            continue
        mid = (a + b) / 2
        solid = arc(mid) < -1
        ya, yb = (-.8, -.8) if solid else (max(arc(a + 1e-6), .10), max(arc(b - 1e-6), .10))
        for e in (-1, 1):
            c = m.tone(HEWN, .10)
            m.face([at(a, ya, e * W), at(b, yb, e * W), at(b, LAND, e * W), at(a, LAND, e * W)], [c * .75, c * .75, c * 1.02, c * 1.02], n=sd * e)
            if not solid:               # the stones of the arch, a little proud
                k = m.tone(HEWN, .10) * 1.12
                m.face([at(a, ya, e * (W + .05)), at(b, yb, e * (W + .05)), at(b, yb + .26, e * (W + .05)), at(a, ya + .26, e * (W + .05))], k, n=sd * e)
                m.face([at(a, ya + .26, e * (W + .05)), at(b, yb + .26, e * (W + .05)), at(b, yb + .26, e * W), at(a, ya + .26, e * W)], k * 1.15, n=UP)
        if not solid:
            m.face([at(a, ya, -W), at(b, yb, -W), at(b, yb, W), at(a, ya, W)], HEWN[1] * .55, n=-UP)
        else:
            for s_, e in ((a, -1), (b, 1)):
                m.face([at(s_, -.8, -W), at(s_, -.8, W), at(s_, .14, W), at(s_, .14, -W)], HEWN[1] * .6, n=f * e)
            for e in (-1, 1):           # cutwaters with snow on their shoulders
                if 1 < mid < L - 1:
                    q = [at(mid - pier * .5, 0, e * W), at(mid, 0, e * (W + .55)), at(mid + pier * .5, 0, e * W)]
                    c = m.tone(HEWN, .08)
                    for u, v in zip(q, q[1:]):
                        m.face([u - UP * .6, v - UP * .6, v + UP * .72, u + UP * .72], c * R.uniform(.8, 1.05), n=sd * e + (v + u) / 2 - at(mid, 0, 0))
                    m.snowcap([v + UP * .72 for v in q], .22, low=CAVE_SIDE)
    for i in range(9):                  # its deck, snow blown to one side
        s0, s1 = L * i / 9, L * (i + 1) / 9
        for o0, o1 in ((-W, -.2), (-.2, .75)):
            j = .1 * (-1) ** i
            c = m.tone(HEWN, .10) * 1.08
            m.face([at(s0 + .02, LAND, o0), at(s0 + .02, LAND, o1 + j - .02), at(s1 - .02, LAND, o1 + j - .02), at(s1 - .02, LAND, o0)], c, n=UP)
        a0, a1 = .62 + .2 * math.sin(i * 1.9), .62 + .2 * math.sin(i * 1.9 + 1.9)
        m.face([at(s0, LAND + .01, a0), at(s1, LAND + .01, a1), at(s1, LAND + .16, W), at(s0, LAND + .16, W)], [CAVE_SNOW] * 4, n=UP)
    m.face([at(0, LAND - .02, -W), at(L, LAND - .02, -W), at(L, LAND - .02, W), at(0, LAND - .02, W)], P.STONE_DARK * .5, n=UP)
    for e in (-1, 1):                   # what is left of its kerb
        s = .3
        while s < L - .6:
            w = R.uniform(.7, 1.3)
            if R.random() < .72:
                h = R.uniform(.16, .30)
                m.bar(at(s + w / 2, LAND + h / 2, e * (W - .10)), (.24, h, w * .94), m.tone(HEWN, .1), frame(f), skip="y")
                m.snowstrip(at(s + .05, LAND + h, e * (W - .10)), at(s + w - .1, LAND + h, e * (W - .10)), .25, .10, seg=1)
            s += w
        m.icicles(at(.8, LAND - .1, e * (W + .04)), at(L - .8, LAND - .1, e * (W + .04)), 7, .2, .6, .05)
    M = frame(f)
    p.wall(at(L / 2, LAND - .22, 0), (2 * W, .44, L), M)
    for i in range(na + 1):
        p.wall(at(pier / 2 + i * (span + pier), .4, 0), (2 * W, 2.1, pier), M)
    snowramp(_as(p, m), at(.12, LAND), at(-3.6, ground(*(at(-3.6, 0)[[0, 2]])) - .06), 2.5)
    # the arch that stands over the way onto it
    S = Side((A + f * .55 - sd * 1.75)[[0, 2]], (A + f * .55 + sd * 1.75)[[0, 2]])
    o = (1.75 - .95, 1.75 + .95, 3.3, 4.25)
    for x0, x1 in ((.12, .80), (2.70, 3.38)):
        for j in range(4):
            y0, y1 = -.6 + (LAND + 2.4) * j / 4, -.6 + (LAND + 2.4) * (j + 1) / 4
            m.bar(S.at((x0 + x1) / 2 + R.uniform(-.03, .03), (y0 + y1) / 2, -.35), (x1 - x0, y1 - y0 - .02, .72), m.tone(HEWN, .1), S.M @ rot("y", R.uniform(-3, 3)), skip="y" + ("" if j == 3 else "Y"))
        m.bar(S.at((x0 + x1) / 2, LAND + 1.88, -.35), (x1 - x0 + .18, .16, .90), m.tone(HEWN, .06) * 1.1, S.M)
        p.wall(S.at((x0 + x1) / 2, 1.9, -.35), (.74, 5.0, .76), S.M)
    q = arcline(1.75, 1.90, LAND + 1.96, LAND + 1.97, LAND + 2.92, 7)[1:-1]
    moulding(m, S, q, (1.75, LAND + 1.97), .55, -.68, -.02, HEWN)
    e = [np.array(v) + .55 * unit(np.array(v) - [1.75, LAND + 1.97]) for v in q]
    for i in range(len(q) - 1):
        m.face([S.at(*q[i], -.68), S.at(*q[i + 1], -.68), S.at(*e[i + 1], -.68), S.at(*e[i], -.68)], m.tone(HEWN, .1), n=-S.n)
    m.snowcap([S.at(1.75 + a, LAND + 3.44, z) for a, z in ((-.7, -.05), (.7, -.05), (.7, -.65), (-.7, -.65))], .34, low=CAVE_SIDE)
    p.wall(S.at(1.75, LAND + 3.0, -.35), (2.6, .9, .7), S.M)
    # ---- landing, steps, terrace
    m.bar((0, LAND / 2 - .4, -11.4), (6.6, LAND + .8, 3.4), {"Y": HEWN[2], **{k: HEWN[0] for k in "xXzZ"}}, skip="yY")
    for i in range(4):
        for j in range(3):
            x0, z0 = -3.3 + 1.65 * i, -13.1 + 1.13 * j
            m.face([(x0 + .02, LAND, z0 + .02), (x0 + 1.63, LAND, z0 + .02), (x0 + 1.63, LAND, z0 + 1.11), (x0 + .02, LAND, z0 + 1.11)], m.tone(HEWN, .1) * 1.08, n=UP)
    m.face([(-3.3, LAND - .02, -13.1), (3.3, LAND - .02, -13.1), (3.3, LAND - .02, -9.7), (-3.3, LAND - .02, -9.7)], P.STONE_DARK * .5, n=UP)
    m.icicles((-3.1, LAND - .05, -9.66), (3.1, LAND - .05, -9.66), 9, .2, .7, .055)
    m.snowcap([(1.6, LAND, -9.8), (3.2, LAND, -9.8), (3.2, LAND, -12.6), (2.3, LAND, -12.2)], .26, low=CAVE_SIDE)
    p.wall((0, LAND / 2 - .4, -11.4), (6.6, LAND + .8, 3.4))
    ns, zs = 10, -13.0
    st, rise = .34, (TERR - LAND) / 10
    for i in range(ns):
        c = m.tone(HEWN, .09)
        y = LAND + rise * (i + 1)
        m.bar((R.uniform(-.03, .03), y - rise / 2 - .1, zs - st * (i + .5)), (4.2, rise + .2, st * 1.04), {"Y": c * 1.15, "Z": c * .72, "z": c, "x": c, "X": c}, skip="yzxX")
        for e in (-1, 1):
            if R.random() < .8:
                w = R.uniform(.5, 1.15)
                m.snowbox((e * (2.05 - w / 2), y, zs - st * (i + .5)), (w, st * .95), R.uniform(.08, .16), n=5)
    p.ramp((0, LAND, zs + st * .4), (0, TERR, zs - st * (ns - .6)), 4.2, .6)
    zt = zs - st * ns + .05
    for e in (-1, 1):                   # cheeks of the stair, each with a stump of a pillar
        for i, (y, z) in enumerate(((LAND + .75, -13.5), (LAND + 1.75, -14.9), (TERR + .55, -15.85))):
            m.block((e * 2.62, y / 2, z), (.98, y, 1.45), HEWN, cut=.10, jit=.03, cuts=3, sink=True)
            m.snow_on((e * 2.62, y + 1, z), .46, .66, .22, n=6)
            p.wall((e * 2.62, y / 2, z), (.98, y, 1.45))
        column(p, m, e * 3.7, -13.0, .2, LAND + 2.2 - (.7 if e > 0 else 0), .48, 4, snow=.24, col=HEWN, solid=True, jag=.1)
    # the terrace, held up by the rock itself
    ti = 7
    for i in range(ti):
        for j in range(2):
            x0, x1 = -9.6 + 19.2 * i / ti, -9.6 + 19.2 * (i + 1) / ti
            z0, z1 = zt - 1.75 * j, zt - 1.75 * (j + 1)
            c = m.tone(HEWN, .09) * 1.05
            m.face([(x0 + .02, TERR, z0 - .02), (x1 - .02, TERR, z0 - .02), (x1 - .02, TERR, z1 + .02), (x0 + .02, TERR, z1 + .02)], c, n=UP)
    m.face([(-9.6, TERR - .02, zt), (9.6, TERR - .02, zt), (9.6, TERR - .02, zt - 3.5), (-9.6, TERR - .02, zt - 3.5)], P.STONE_DARK * .5, n=UP)
    p.wall((0, TERR / 2 - .5, zt - 1.9), (19.4, TERR + 1.0, 3.8))
    for e in (-1, 1):
        for i in range(6):
            x = e * (3.6 + 1.15 * i)
            column(p, m, x, zt + .25 + R.uniform(-.1, .25), -.6, TERR + (R.uniform(-.9, -.1) if i % 2 else R.uniform(.05, .32)), R.uniform(.72, .92), 6, snow=.34, face_=(0, 0, 1), jag=.12)
            if i < 5:
                y = R.uniform(1.4, 2.6)
                column(p, m, x + .5, zt + 1.35 + R.uniform(-.1, .4), -.6, y, R.uniform(.70, .95), 6, snow=.36, face_=(0, 0, 1), jag=.2)
        p.wall((e * 6.6, 1.0, zt + 1.0), (6.6, 3.4, 1.9))
        m.snowcap([(e * a, TERR, z) for a, z in ((5.9, zt - .1), (9.5, zt - .1), (9.5, zt - 3.1), (8.4, zt - 2.9), (6.6, zt - 1.2))], .20, low=CAVE_SIDE)
    # ---- the wall round the door
    zd = zt - 3.45
    S = Side((-7.0, zd), (7.0, zd))
    c, dw, ys, y1 = 7.0, 4.3, TERR + 3.9, TERR + 6.05
    o = rarch(c, dw, TERR, ys, y1)
    steps = [(0, 14.0, TERR - .3, 8.9), (3.1, 10.9, 8.9, 11.2)]
    for a, b, h0, h1 in steps:
        ho = [(max(o[0], h0), min(o[1], h1), o[2], o[3])]
        courses(_as(p, m), S, h0, h1, lambda y: a, lambda y: b, ho, .92, 1.7, col=HEWN, proud=.30, relief=.14, gap=.02)
    for a, b, h in ((0, 3.1, 8.9), (3.1, 10.9, 11.2), (10.9, 14.0, 8.9)):
        m.face([S.at(a, h), S.at(b, h), S.at(b, h, -1.8), S.at(a, h, -1.8)], HEWN[2], n=UP)
        if a:                           # the head lies on the other shoulder
            m.snowcap([S.at(a + .1, h, -.1), S.at(b - .1, h, -.1), S.at(b - .1, h, -1.7), S.at(a + .1, h, -1.7)], .36, low=CAVE_SIDE)
    for x, n_ in ((3.1, -S.d), (10.9, S.d)):
        m.face([S.at(x, 8.9), S.at(x, 11.2), S.at(x, 11.2, -1.8), S.at(x, 8.9, -1.8)], HEWN[1], n=n_)
    q = arcline(c, dw, TERR, ys, y1, 9)
    moulding(m, S, q, (c, ys), .62, .0, .30, HEWN, 1.12)
    moulding(m, S, [(c + (x - c) * 1.29, y if y <= ys else ys + (y - ys) * 1.29) for x, y in q], (c, ys), .34, .0, .16, HEWN, .95)
    for e in (-1, 1):                   # imposts and pilasters
        m.bar(S.at(c + e * (dw / 2 + .42), ys - .05, .22), (1.15, .30, .62), HEWN[2] * 1.05, S.M)
        m.bar(S.at(c + e * (dw / 2 + .42), TERR + .22, .22), (1.15, .44, .62), HEWN[0], S.M, skip="y")
        m.snowbox(S.at(c + e * (dw / 2 + .55), ys + .10, .34), (.8, .30), .12, S.M, n=5)
    for (x0, a), (x1, b) in zip(q, q[1:]):          # how deep it stands
        d = np.array([(x0 + x1) / 2 - c, (a + b) / 2 - ys if (a + b) / 2 > ys else 0])
        m.face([S.at(x0, a), S.at(x1, b), S.at(x1, b, -2.6), S.at(x0, a, -2.6)], [HEWN[1] * .9] * 2 + [HEWN[1] * .25] * 2, n=-S.d * d[0] - UP * d[1])
    m.face([S.at(x, y, -2.55) for x, y in q], [EM[0] * .5 if y < ys else DARKEST[0] * .4 for x, y in q], .25, n=S.n)
    m.face([S.at(c - dw / 2, TERR, 0), S.at(c + dw / 2, TERR, 0), S.at(c + dw / 2, TERR, -2.6), S.at(c - dw / 2, TERR, -2.6)], HEWN[1] * .7, n=UP)
    for a, b, y0_, y1_ in ((0, c - dw / 2, TERR - .5, 8.9), (c + dw / 2, 14.0, TERR - .5, 8.9), (3.1, 10.9, y1 + .1, 11.2)):
        p.wall(S.at((a + b) / 2, (y0_ + y1_) / 2, -1.3), (b - a, y1_ - y0_, 2.6), S.M)
    p.wall(S.at(c, TERR + 3, -2.9), (dw + 1, 7.0, .5), S.M)
    p.wall(S.at(c, TERR - .4, -1.3), (dw + .4, .8, 2.7), S.M)
    # the two leaves
    for e, nm in ((-1, "DoorLeft"), (1, "DoorRight")):
        piv = S.at(c + e * (dw / 2 - .02), TERR + .02, -.62)
        d = p.part(nm, piv)
        g = [(c, TERR + .03)] + [(c + e * (abs(x - c) - .02), y - (.02 if y > ys else 0)) for x, y in (q if e > 0 else q[::-1])[len(q) // 2:]]
        g = [(c + e * .012, TERR + .03)] + [v for v in g[1:]]
        top_ = [(c + e * .012, y1 - .03)] if abs(g[1][0] - c) > .05 else []
        g = [g[0]] + top_ + g[1:]
        col_ = m.tone(HEWN, .03) * .86
        ctr = np.mean(g, 0)
        for i in range(1, len(g) - 1):
            pass
        rows = 5
        for j in range(rows):           # slabs, one above the other
            ya, yb = TERR + .03 + (y1 - TERR - .06) * j / rows, TERR + .03 + (y1 - TERR - .06) * (j + 1) / rows
            poly = _between(g, ya + .012, yb - .012)
            if len(poly) > 2:
                k = d.tone(HEWN, .07) * .90
                d.face([S.at(x, y, -.55) for x, y in poly], [k * (.85 + .2 * (y - TERR) / 6) for x, y in poly], n=S.n)
        d.face([S.at(x, y, -.565) for x, y in g], P.STONE_DARK * .35, n=S.n)
        d.face([S.at(x, y, -.95) for x, y in g], HEWN[1] * .5, n=-S.n)
        for u, v in zip(g, g[1:] + g[:1]):
            d.face([S.at(*u, -.55), S.at(*v, -.55), S.at(*v, -.95), S.at(*u, -.95)], col_ * .7, n=S.at((u[0] + v[0]) / 2, (u[1] + v[1]) / 2) - S.at(*ctr))
        d.strokes([[(x * e, y) for x, y in l] for l in TREE], .15, lin("#B9AE9E"), S.M, S.at(c, TERR + .12, -.51), deep=P.STONE_DARK * .45, lift=.018)
        for y in (.42, 5.0):
            pass
        for y in (1.15, 2.05):          # rings to pull at, worn bright
            d.lathe([(.15, -.022), (.15, .022)], 8, S.M @ rot("x", 90), S.at(c + e * .55, TERR + y - .35, -.47), col=BRASS_D, shine=.3, cap0=False, cap1=False) if y < 2 else None
        p.wall(S.at(c + e * dw / 4, TERR + 3.0, -.75), (dw / 2 - .02, 6.0, .40), S.M, part=nm)
    p.points["Door"] = tuple(S.at(c, TERR, .9))
    # the pillars of rock on either side, and what stands behind the wall
    for x, y, r in ((-7.9, 10.4, 1.05), (-9.3, 9.0, 1.15), (-8.7, 7.0, .95), (7.7, 12.4, 1.00), (9.0, 9.6, 1.10), (8.5, 7.4, .85), (10.6, 6.4, 1.2), (-10.7, 6.6, 1.2)):
        column(p, m, x, zd - .5 + R.uniform(-.2, .4) + (.5 if y < 8 else 0), TERR - 1.2, y, r, 6, snow=.42, face_=(0, 0, 1), jag=.12, solid=True)
    for i in range(13):
        x = -13.0 + 2.15 * i + R.uniform(-.3, .3)
        column(p, m, x, zd - 3.0 - R.uniform(0, 1.6), 0, 9.6 + 2.6 * math.sin(i * .9) + R.uniform(-.8, 1.0), R.uniform(1.1, 1.5), 6, snow=.4, face_=(0, 0, 1))
    statue(p, m, -4.75, TERR, zd + 1.05, 1.0, 8)
    statue(p, m, 4.75, TERR, zd + 1.05, 1.0, -8)
    # ---- three stands
    stand(p, m, -14.4, 5.2, ground(-14.4, 5.2), 70, "Stand1", "wave")
    stand(p, m, ISLE[0], ISLE[1] - .1, ground(ISLE[0], ISLE[1]), 160, "Stand2", "sun")
    stand(p, m, -7.7, zt - 1.6, TERR, 25, "Stand3", "tree")


def _between(g, ya, yb):
    """The part of the outline g between two heights."""
    for y, s in ((ya, 1), (yb, -1)):
        out = []
        for i in range(len(g)):
            a, b = np.array(g[i], float), np.array(g[(i + 1) % len(g)], float)
            fa, fb = (a[1] - y) * s, (b[1] - y) * s
            if fa >= 0:
                out.append(a)
            if (fa >= 0) != (fb >= 0):
                out.append(a + (b - a) * fa / (fa - fb))
        g = out
        if len(g) < 3:
            return []
    k = [g[0]]
    for v in g[1:]:
        if np.linalg.norm(v - k[-1]) > 1e-4:
            k.append(v)
    return k


class _as:
    """The same place, drawing into another of its meshes."""

    def __init__(self, p, m):
        self.__dict__.update(p=p, m=m)

    def __getattr__(self, k):
        return getattr(self.p, k)


def pool(p):
    """The surface: flat, black and clear. Made for the lake's own material; alpha is how much snow has blown onto it. It holds."""
    m = p.part("Pool", (0, 0, 0))
    n = 32
    ks = (0, .45, .80, .97, 1.22)
    G = []
    for k in ks:
        r = []
        for i in range(n):
            t = 2 * PI * i / n
            w = 1 + .06 * math.sin(3 * t + 1) + .04 * math.sin(5 * t)
            # brim() measures the angle in the unsquashed plan
            a = math.atan2(math.sin(t), math.cos(t))
            r.append(np.array([POOL[0] + math.cos(a) * POOL[2] * k, 0, POOL[1] + math.sin(a) * POOL[3] * k]))
        G.append(r)
    al = (0, 0, .02, .30, .85)
    for a in range(len(ks) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = [(a, i), (a, j), (a + 1, j), (a + 1, i)] if a else [(0, 0), (1, j), (1, i)]
            m.add_f(list(range(m.add_v([G[u][v] for u, v in q][::1]), len(m.v))), [mix(EM[1], EM[2], .3)] * len(q), 0, [al[u] for u, _ in q])
            f = m.f[-1]
            v = [np.array(m.v[x]) for x in f[0]]
            if np.cross(v[1] - v[0], v[2] - v[0])[1] < 0:
                m.f[-1] = (f[0][::-1], f[1][::-1], f[2][::-1], f[3])
    p.lump([G[3][i] * [1, 0, 1] + UP * y for i in range(0, n, 2) for y in (0, -1.0)])
    R = p.m.r                           # floes frozen into it, snow on their backs
    for x, z, r in ((-1.4, 5.8, .75), (1.2, 7.0, 1.5), (-.6, 1.0, 1.9), (1.3, 2.9, .5), (9.4, -3.0, 1.7), (11.2, -.6, .55), (5.4, -6.4, .8), (-5.4, 3.0, .5)):
        k, a0 = R.randint(4, 6), R.uniform(0, 6)
        an = [a0 + (i + R.uniform(-.28, .28)) * 2 * PI / k for i in range(k)]
        q = [np.array([x + math.cos(t) * r * R.uniform(.65, 1.2) * 1.35, 0, z + math.sin(t) * r * R.uniform(.55, 1.0)]) for t in an]
        c = np.mean(q, 0)
        for i in range(k):
            a, b = q[i], q[(i + 1) % k]
            A_, B_ = [c + (v - c) * .93 + UP * .10 for v in (a, b)]
            p.m.face([a - UP * .02, b - UP * .02, B_, A_], [EM[2], EM[2], EM[4], EM[4]], .5, n=(a + b) / 2 - c + UP * .3)
            p.m.face([A_, B_, c + UP * .15], CAVE_SNOW * R.uniform(.93, 1.03), n=UP)


# ---- light painted on ------------------------------------------------------
LIGHTS = [  # x, y, z, reach, colour, energy: what the game may set down as real lamps (and what is painted here)
    (15.5, 4.0, 11.0, 13.0, "#3FE0D0", .55), (-16.0, 4.5, 13.5, 12.0, "#3FE0D0", .50), (16.5, 4.0, 1.0, 11.0, "#3FE0D0", .45), (-12.0, 3.5, -13.5, 9.0, "#58D8E0", .40), (9.5, 13.0, 8.0, 11.0, "#3FE0D0", .35), (17.0, 6.0, -12.0, 11.0, "#46D8D8", .45)]


def wash(p):
    """The crystals' light on whatever is near them, laid in with the brush so that it costs nothing."""
    L = [(np.array(q[:3]), q[3] * .78, lin(q[4])) for q in LIGHTS] + [(np.array([3.0, -.6, 0.0]), 9.0, lin("#2FB9B8"))]
    for m in [p.m] + [q[0] for k, q in p.parts.items() if k not in ("Crystals", "Pool", "Daylight")]:
        V = np.array(m.v)
        for i, (idx, cs, es, sg) in enumerate(m.f):
            q = V[list(idx)]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n = n / (np.linalg.norm(n) + 1e-9)
            nc, ne = [], []
            for v, c, e in zip(q, cs, es):
                g, t = 0.0, np.zeros(3)
                for a, r, k in L:
                    d = a - v
                    l = np.linalg.norm(d)
                    w = math.exp(-(l / r) ** 2 * 1.8) * (.35 + .65 * max(0.0, float(n @ d) / (l + 1e-6)))
                    g += w
                    t += k * w
                if e < .5 and g > 1e-3:
                    k = min(g, 1.0)
                    c = np.asarray(c) * mix(np.ones(3), t / g * 1.7, .72 * k)
                    e = max(e, .06 + .34 * k)
                nc.append(np.minimum(c, 1))
                ne.append(max(e, .06))
            m.f[i] = (idx, nc, ne, sg)


def serpents_sanctuary(p):
    floor(p)
    shell(p)
    rock(p)
    crystals(p)
    fall(p)
    built(p)
    pool(p)
    wash(p)
    p.points["Start"] = (-4.6, ground(-4.6, 23.0), 23.0)
    p.points["ShaftTop"] = tuple(HOLE + SUN * 4)
    p.points["ShaftFoot"] = tuple(HOLE - SUN * (HOLE[1] / SUN[1]))


def layout(p):
    """What stands where, for the game: metres in this place's own space."""
    import sleeper
    r3 = lambda v: [round(float(x), 3) for x in v]
    d = dict(version=1, place="serpents_sanctuary", model="serpents_sanctuary.glb", serpent="serpent_asleep.glb", size=[2 * RX, 2 * RZ], start=r3(p.points["Start"]) + [180], door=r3(p.points["Door"]) + [0],
             stands=[r3(p.points["Stand%d" % i]) + [y] for i, y in ((1, 70), (2, 160), (3, 25))],
             serpent_curve=dict(body=[r3(q[0]) + [round(q[1], 2)] for q in sleeper.BODY], tail=[r3(q[0]) + [round(q[1], 2)] for q in sleeper.TAIL], head=r3(sleeper.JOINT), head_lift_axis=r3(unit(np.cross(UP, sleeper.FACING))), head_lift_max=-18, note="x, y, z, radius; from the neck back; turn Head about head_lift_axis by up to head_lift_max degrees to raise it"),
             shaft=dict(top=r3(p.points["ShaftTop"]), foot=r3(p.points["ShaftFoot"]), width=8.0, colour="#FFC98A", energy=1.3, strength=3.2),
             lights=[dict(at=list(q[:3]), reach=q[3], colour=q[4], energy=q[5]) for q in LIGHTS],
             air=dict(ambient="#7FA9C8", ambient_energy=.95, fog="#245E72", fog_begin=14, fog_end=95, fog_density=.62, mist=.004, mist_top=2.0, note="as photographed for docs/captures/adventure/places-sanctuary.jpg"),
             pool=dict(node="Pool", material="res://assets/materials/ice.tres", y=0.0, parameters=dict(sky_low="#2F7F8C", sky_tint="#16465A", emerald="#38E6D2", deep_water="#0A4450", drift=-.05)))
    f = os.path.join(spec.MODELS, "places", "serpents_sanctuary.layout.json")
    return f, d


NOTE = {"serpents_sanctuary": "a place of its own, seen only from inside; y = 0 is the pool, which holds a body; DoorLeft and DoorRight turn about Y at their hinges and open inwards; Pool wants the lake's material; layout beside it"}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    p.m.r = random.Random(41)
    globals()[name](p)
    t = bake(p, path, name, GEN, ground=None, dist=2.6, strength=.62, rays=24, cold=0)
    f, d = layout(p)
    f = os.path.join(os.path.dirname(path), os.path.basename(f))
    json.dump(d, open(f, "w"), indent=1)
    open(f, "a").write("\n")
    return t, dict(note=NOTE[name])
