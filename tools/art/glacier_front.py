"""The end of the fjord: a glacier that breaks off over the ice. glacier_front.glb stands against the ridge that closes the wide land there, which by itself
is a wall of one height. Towers of old ice, split from each other by clefts, some leaning out, broken off like glass; behind them a second, higher row
that is already coming down; and in front what has fallen. Low in the middle, so that the river valley behind stays in sight.
Its one collider only gives it a body: the loader makes what is drawn solid instead (WorldBuilder.AS_DRAWN)."""
import math
import numpy as np
from ancient import FALL, FALL_DEEP, FALL_PALE, Part, write
from wo import palette as P

GEN = "tools/art/glacier_front.py"
PI = math.pi
OLD = P.lin("#2E8DBE")
WEST, EAST = -90.0, 63.0
VIEW = -14.0          # the river valley lies behind this


def front(ground, x):
    """z of the ridge's foot at x: where it first stands higher than a man."""
    z = -368.0
    while z > -396 and ground(x, z) < 2.0:
        z -= .5
    return z


def tower(p, c, w, d, y0, y1, lean, yaw, pale=0.0):
    """One tower: five uneven sides, straight as ice splits, broken off along one steep plane into a blade or a wedge; snow lies only on that plane."""
    r = p.rnd
    n = 5
    a = [yaw + 2 * PI * (k + r.uniform(-.30, .30)) / n for k in range(n)]
    s = [r.uniform(.78, 1.18) for _ in range(n)]
    H = y1 - y0
    way = r.uniform(0, 2 * PI)
    steep = r.uniform(.5, 1.5)          # how far the break falls across the tower, metres a metre
    levels = [0, r.uniform(.26, .40), r.uniform(.58, .74), 1.0]
    girth = [1.10, r.uniform(.98, 1.06), r.uniform(.90, 1.02), r.uniform(.70, .90)]
    rows, tone = [], []
    for i, t in enumerate(levels):
        m = np.array([c[0] + lean[0] * H * t * t, y0 + H * t, c[1] + lean[1] * H * t * t])
        ring = []
        for q in range(n):
            e = np.array([math.cos(a[q]) * w / 2 * s[q] * girth[i], 0, math.sin(a[q]) * d / 2 * s[q] * girth[i]])
            fall = (e[0] * math.cos(way) + e[2] * math.sin(way)) * steep
            e[1] = {0: 0.0, 1: r.uniform(-.06, .06) * H, 2: r.uniform(-.06, .06) * H + .3 * fall, 3: max(fall, -.22 * H)}[i]
            ring.append(m + e)
        rows.append(p.m.add_v(ring))
        tone.append((P.mix(FALL_DEEP, FALL, .35), P.mix(OLD, FALL, .55), P.mix(FALL, FALL_PALE, .25), P.mix(FALL_PALE, P.SNOW, .25))[i])
    for q in range(n):
        j = (q + 1) % n
        b, own = r.uniform(.80, 1.18), r.uniform(0, .50)          # no two sides of the same blue
        side = P.mix(FALL, OLD, r.random())
        for i in range(3):
            f = [rows[i] + q, rows[i + 1] + q, rows[i + 1] + j, rows[i] + j]
            cc = [np.clip(P.mix(P.mix(tone[k], side, own), FALL_PALE, pale) * b * r.uniform(.95, 1.05), 0, 1) for k in (i, i + 1, i + 1, i)]
            lit = [(.66, .78, .62, .30)[k] for k in (i, i + 1, i + 1, i)]          # light goes in at the top and comes out where the ice is thick
            p.m.add_f(f, cc, 0, lit)
    head = [p.m.v[rows[3] + q].copy() for q in range(n)]
    mid = sum(head) / n
    sg = p.m.sg()
    lift = r.uniform(.12, .35)
    up = p.m.add_v([mid + (h - mid) * .90 + [0, lift, 0] for h in head])
    top = p.m.add_v([mid + [0, lift * 1.5, 0]])
    for q in range(n):
        j = (q + 1) % n
        p.m.add_f([rows[3] + q, up + q, up + j, rows[3] + j], [P.SNOW_DEEP, P.SNOW, P.SNOW, P.SNOW_DEEP], sg)
        p.m.add_f([up + q, top, up + j], [P.SNOW] * 3, sg)


def fallen(p, x, z, s):
    """A block that came down some winter: on its side, half drowned in the ice that closed round it."""
    r = p.rnd
    a, b = r.uniform(0, 2 * PI), r.uniform(-.35, .35)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    M = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]])
    size = np.array([s * r.uniform(1.0, 1.7), s * r.uniform(.55, .95), s * r.uniform(.7, 1.1)])
    p.block((x, size[1] * .28, z), size, M, worn=.16, col=P.mix(FALL, OLD, r.uniform(.1, .8)), snow=.10 * s, taper=(r.uniform(.6, .9), r.uniform(.6, .9)))


def build(path, ground):
    p = Part(733)
    r = p.rnd
    x = WEST
    feet = []
    low = lambda at, much, wide: 1 - much * math.exp(-((at - VIEW) / wide) ** 2)
    while x < EAST:          # they stand shoulder to shoulder, in groups that lean together, with a cleft between the groups
        lean = (r.uniform(-.10, .10), r.uniform(-.02, .12))
        out = r.uniform(-1.5, 2.8)
        for _ in range(r.randint(2, 5)):
            w = r.uniform(2.6, 7.4)
            mid = x + w / 2
            z = front(ground, mid) + out + r.uniform(-.9, .9)
            end = .62 + .38 * min(1.0, (mid - WEST + 6) / 22, (EAST + 6 - mid) / 22)
            H = (10.5 + 9.5 * r.random() ** 1.7) * low(mid, .34, 26) * end
            tower(p, (mid, z - 1.6), w * 1.42, r.uniform(5.5, 8.5), -1.4, H, (lean[0] + r.uniform(-.03, .03), lean[1] + r.uniform(-.02, .02)), r.uniform(0, 6))
            feet.append((mid, z + 2.4))
            x += w * r.uniform(.72, .92)
            if x > EAST:
                break
        x += r.uniform(.0, 1.6)
    x = WEST + 6
    while x < EAST - 4:          # the row behind: what will be the front in a hundred years
        w = r.uniform(4.0, 9.0)
        mid = x + w / 2
        z = front(ground, mid) - r.uniform(7.0, 10.5)
        tower(p, (mid, z), w * 1.35, r.uniform(6, 9), 5.0, max(12.5, (15 + 12 * r.random() ** 1.4) * low(mid, .5, 30)), (r.uniform(-.12, .12), r.uniform(.0, .12)), r.uniform(0, 6), .22)
        x += w * r.uniform(.85, 1.15)
    for (a, z) in feet:
        if r.random() < .62:
            fallen(p, a + r.uniform(-2, 2), z + r.uniform(1.4, 4.0), r.uniform(1.0, 2.6))
        if r.random() < .30:
            fallen(p, a + r.uniform(-3, 3), z + r.uniform(5, 12), r.uniform(.7, 1.5))
    p.solid((feet[0][0], 2.0, feet[0][1] - 4.0), (2.0, 4.0, 2.0))
    return write(path, [("GlacierFront", p, (0, 0, 0))], GEN, dist=2.6, strength=.40, rays=20, ground=None)
