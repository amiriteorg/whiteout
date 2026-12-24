"""Ice that has broken along the shore. floes.glb: slabs 0.3 to 0.6 m thick, snow on top and emerald where they broke, shoved up in groups along the edge
of the lake; and one lead of open water off the cabin with a few thin floes in it. Node "Lead" is the water's surface alone, so the game can give it its own
material; its outline is also in the layout ("lead")."""
import math
import random
import numpy as np
from ancient import Part, write
from wo import palette as P, world as W
from wo.mesh import rot
from wo.noise import value

GEN = "tools/art/floes.py"
PI = math.pi
EMERALD, EMERALD_DEEP, EDGE = P.lin("#3FC4B4"), P.lin("#14727C"), P.lin("#BFEDE6")
WATER = P.lin("#1C5264")
LEAD_Y = .03
# the open lead: x, z round its edge, seen from above against the clock
LEAD = [(76.0, 12.6), (77.9, 9.0), (77.2, 6.6), (78.8, 3.4), (76.6, .6), (77.5, -2.4), (75.7, -4.6), (76.6, -8.6), (74.4, -11.6), (75.3, -15.4), (72.6, -20.4),
        (71.9, -16.6), (69.9, -14.4), (71.2, -10.6), (68.0, -7.6), (69.5, -3.8), (67.9, -.4), (70.7, 2.2), (69.9, 5.6), (72.8, 7.4), (72.4, 10.2)]
TRACKS = [(40, 74), (35, 60), (31, 44), (24, 30), (21, 16), (14, 5)]          # terrain.build_ice: somebody's steps that stop in the open


def inside(x, z, poly=LEAD):
    r = False
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            r = not r
    return r


def from_line(x, z, line):
    return float(W.dist_poly(np.array([x]), np.array([z]), np.array(line, float))[0][0])


def places():
    """x, z, radius of the slabs along the shore: groups with bare ice between them, never on a way people take."""
    from placement import STATIC, spots
    rnd = random.Random(53)
    keep = [(v[0], v[1], 4.0) for v in spots().values()] + [(STATIC[k][0], STATIC[k][1], 8.0) for k in ("pier", "boat")]
    out = [(3.0, 39.0, 2.9), (36.5, 36.0, 2.6), (-1.6, 42.6, 1.2), (7.4, 35.6, 1.0), (33.0, 31.6, .9)]          # either side of where the path from the lodge comes down to the ice
    for big in (True, False):
        for _ in range(9000):
            if len(out) >= (21 if big else 48):
                break
            x, z = rnd.uniform(-66, 122), rnd.uniform(-58, 74)
            sd = float(W.lake_sd(x, z))
            r = rnd.uniform(2.3, 3.6) if big else rnd.uniform(.6, 1.7)
            if not (-15 if big else -17) < sd < -2.2 - .7 * r:
                continue
            if big and float(value(np.array(x), np.array(z), 21.0, 733)) < -.12:
                continue
            if not big and min(math.hypot(x - a, z - b) - c - r for a, b, c in out[:21] if c > 2) > 1.3:          # small ones broke off a large one
                continue
            if any(math.hypot(x - a, z - b) < r + c + (5.0 if big and c > 2 else .22) for a, b, c in out) or any(math.hypot(x - a, z - b) < r + c for a, b, c in keep):
                continue
            if float(W.route_field(np.array([x]), np.array([z]))[0][0]) < r + 2.6 or from_line(x, z, TRACKS) < r + 2:
                continue
            if inside(x, z) or from_line(x, z, LEAD + LEAD[:1]) < r + 2.4:
                continue
            out.append((x, z, r))
    return out


def one_slab(p, x, z, r, h, tilt=0.0, base=0.0, solid=True):
    """One floe: a broken outline, emerald sides that catch light, a pale rim, and snow with a soft edge."""
    rnd = p.rnd
    n = 7 if r > 2 else 5
    long, turn, t0 = rnd.uniform(1.05, 1.4), rnd.uniform(0, PI), rnd.uniform(0, 6.28)
    ring = []
    for i in range(n):
        a = t0 + 2 * PI * (i + rnd.uniform(-.24, .24)) / n
        k = r * rnd.uniform(.88, 1.08)
        ring.append((math.cos(a) * k * long, math.sin(a) * k / long))
    M = rot("y", math.degrees(turn)) @ rot("x", rnd.uniform(-tilt, tilt)) @ rot("z", rnd.uniform(-tilt, tilt))
    o = np.array([x, base, z])
    big = r > 1.5
    lay = lambda k, y: p.m.add_v([o + M @ np.array([a * k, y, b * k]) for a, b in ring])
    foot, rim, snow = lay(1.05, -.10), lay(.985, h), lay(max(.5, 1 - .30 / r), h + .07)
    mid = lay(1.01, h * .55) if big else None
    glow = rnd.uniform(.85, 1.12)
    top = p.m.sg()
    for i in range(n):
        j = (i + 1) % n
        c = np.clip(P.mix(EMERALD, EMERALD_DEEP, rnd.uniform(0, .35)) * glow, 0, 1)
        if big:
            p.m.add_f([foot + j, foot + i, mid + i, mid + j], [EMERALD_DEEP, EMERALD_DEEP, c, c], 0, [.10, .10, .26, .26])
            p.m.add_f([mid + j, mid + i, rim + i, rim + j], [c, c, EDGE, EDGE], 0, [.26, .26, .08, .08])
        else:
            p.m.add_f([foot + j, foot + i, rim + i, rim + j], [EMERALD_DEEP, EMERALD_DEEP, P.mix(c, EDGE, .4), P.mix(c, EDGE, .4)], 0, [.12, .12, .2, .2])
        p.m.add_f([rim + j, rim + i, snow + i, snow + j], [P.mix(P.SNOW, P.SNOW_DEEP, .4)] * 2 + [P.SNOW] * 2, top)
    p.m.add_f([snow + i for i in range(n)][::-1], P.SNOW, top)
    if solid:
        v = [o + M @ np.array([a, y, b]) for y in (-.1, h + .04) for a, b in ring]
        p.hull(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])


def lead(p, water):
    """The water, and the lip of broken ice round it."""
    rnd, n = p.rnd, len(LEAD)
    q = np.array(LEAD, float)
    e = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    out = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)
    if inside(*(q[0] + out[0] * .4)):
        out = -out
    ring = lambda d, y: p.m.add_v([(a + u * d[i], y[i], b + v * d[i]) for i, ((a, b), (u, v)) in enumerate(zip(q, out))])
    hi = [rnd.uniform(.09, .20) for _ in range(n)]
    low, lip, far = ring([-.12] * n, [0] * n), ring([.06] * n, hi), ring([rnd.choice((.25, .35, .5, .9)) for _ in range(n)], [-.02] * n)
    for i in range(n):
        j = (i + 1) % n
        for f, col, em in (([low + i, low + j, lip + j, lip + i], [EMERALD_DEEP, EMERALD_DEEP, EMERALD, EMERALD], .28), ([lip + i, lip + j, far + j, far + i], [EDGE, EDGE, P.ICE_TEAL, P.ICE_TEAL], 0)):
            a, b, d = (p.m.v[k] for k in f[:3])
            nn = np.cross(b - a, d - a)
            good = nn[1] > 0 if em == 0 else nn[0] * out[i, 0] + nn[2] * out[i, 1] < 0          # the lip lies face up, the broken edge looks at the water
            p.m.add_f(f if good else f[::-1], col if good else col[::-1], 0, em)
    # the surface: a fan would cross the bends, so it is a strip between the two long sides
    w = water.m.add_v([(a, LEAD_Y, b) for a, b in LEAD])
    k = n // 2
    for i in range(k):
        f = [w + i, w + i + 1, w + n - 2 - i, w + n - 1 - i]
        f = list(dict.fromkeys(f))
        if len(f) < 3:
            continue
        a, b, d = (water.m.v[t] for t in f[:3])
        water.m.add_f(f if np.cross(b - a, d - a)[1] > 0 else f[::-1], WATER, 0)


WIDE = .85          # a person is .64 m across: between two floes there is room for one, or whoever runs at the gap is caught in it


def between(a, b):
    """From outline a to outline b the shortest way, and how far that is. 0 where they overlap."""
    near = (1e9, None)
    for p, q, sign in ((a, b, 1), (b, a, -1)):
        for v in p:
            for c, d in zip(q, np.roll(q, -1, 0)):
                on = c + (d - c) * np.clip(np.dot(v - c, d - c) / np.dot(d - c, d - c), 0, 1)
                far = np.linalg.norm(on - v)
                if far < near[0]:
                    near = (far, (on - v) * sign)
        if any(inside(v[0], v[1], [tuple(c) for c in q]) for v in p):
            mid = b.mean(0) - a.mean(0)
            return mid / np.linalg.norm(mid) * .01, 0.0
    return near[1], near[0]


def spread(p, slabs):
    """Moves the lesser of two floes away from the other until somebody fits between them. What is drawn and what is solid go together."""
    moved = {}
    for _ in range(60):
        worst = None
        for i, (_, n, r) in enumerate(slabs):
            for j in range(i):
                a, b = (np.asarray(p.hulls[k][0])[:, (0, 2)] for k in (slabs[j][1], n))
                a, b = a[:len(a) // 2], b[:len(b) // 2]
                if np.linalg.norm(a.mean(0) - b.mean(0)) > 9:
                    continue
                way, far = between(a, b)
                if far < WIDE - .001 and (worst is None or far < worst[0]):
                    worst = (far, way / np.linalg.norm(way), i if r <= slabs[j][2] else j, i)
        if worst is None:
            print("floes moved apart", len(moved), "by at most %.2f m" % max(np.linalg.norm(v) for v in moved.values()))
            return
        far, way, k, i = worst
        by = way * (WIDE - far + .02) * (1 if k == i else -1)
        step = np.array([by[0], 0, by[1]])
        (lo, hi), n, _ = slabs[k]
        for t in range(lo, hi):
            p.m.v[t] = p.m.v[t] + step
        p.hulls[n] = (p.hulls[n][0] + step, p.hulls[n][1])
        moved[k] = moved.get(k, 0) + step
    raise AssertionError("the floes don't come apart")


def build(path):
    p, water = Part(977), Part(1)
    at = places()
    slabs = []          # [vertices from, to], number of the hull, radius

    def slab(p, x, z, r, *rest):
        lo = len(p.m.v)
        one_slab(p, x, z, r, *rest)
        slabs.append(((lo, len(p.m.v)), len(p.hulls) - 1, r))

    for x, z, r in at:
        big = r > 2
        slab(p, x, z, r, p.rnd.uniform(.40, .60) if big else p.rnd.uniform(.30, .46), 1.6 if big else 5.0)
    lead(p, water)
    for x, z, r in ((74.8, 5.4, 1.25), (73.6, .2, .9), (72.6, -5.4, 1.35), (73.3, -12.6, 1.0), (74.6, -8.6, .55), (74.9, 9.2, .7), (71.2, -1.6, .5)):          # adrift
        one_slab(p, x, z, r, .16, 1.5)
    for x, z, r, h in ((66.6, 3.4, 1.9, .5), (67.0, -11.2, 1.7, .42), (79.0, -5.6, 1.45, .4), (70.0, 9.6, 1.35, .36), (68.6, -17.8, 1.4, .4), (65.2, -3.2, .8, .3), (77.6, -12.4, .8, .3), (65.0, 6.2, .7, .3)):          # pushed up beside it
        slab(p, x, z, r, h, 4.0)
    spread(p, slabs)
    print("floes", len(at), "along the shore; triangles", p.m.tris(), "water", water.m.tris())
    return write(path, [("Floes", p, (0, 0, 0)), ("Lead", water, (0, 0, 0))], GEN, ao=False)
