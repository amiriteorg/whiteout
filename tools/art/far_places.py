"""What stands in the wide land and can be seen from the other end of it: the ship in the fjord, the drowned church, the ribs on the plateau, the giants' ring,
the golden tree and the fall at the end of the canyon. Each in its own space (+Z is its front; the fall is modelled where it hangs), COLOR_0 alpha = 1 - emission."""
import math
import random
import numpy as np
from ancient import FALL, FALL_DEEP, FALL_PALE, OLD, OLD_DARK, OLD_LIGHT, OLD_WARM, RUNE, RUNE_CORE, Part, write
import falls
from wo import palette as P, wide as D
from wo.build import B
from wo.mesh import Mesh, euler, rot
from wo.noise import sstep

GEN = "tools/art/far_places.py"
PI = math.pi
TAR, TAR_DARK, TAR_PALE = P.lin("#5B4640"), P.lin("#3E3438"), P.lin("#7C6256")
SAIL, SAIL_DARK = P.lin("#D9C9B4"), P.lin("#A99A94")
BONE, BONE_DARK, BONE_PALE = P.lin("#D9CDBB"), P.lin("#9A8E90"), P.lin("#EFE6D6")
BARK, BARK_DARK, BARK_PALE = P.lin("#6E5148"), P.lin("#46383E"), P.lin("#94735F")
GOLD = [P.lin(c) for c in ("#F0B646", "#E0962F", "#F6CE72", "#C9762A")]


def quad(m, a, b, c, d, col, em=0.0, two=False):
    q = m.add_v([a, b, c, d])
    m.add_f([q, q + 1, q + 2, q + 3], col, 0, em)
    if two:
        q = m.add_v([a, b, c, d])
        m.add_f([q + 3, q + 2, q + 1, q], col, 0, em)


def beam(p, a, b, w, h, col, solid=False, snow=0.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    z = d / L
    x = np.cross([0, 1.0, 0], z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-3 else x / np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z], 1)
    p.m.box((a + b) / 2, (w, h, L), col, R)
    if snow:
        p.m.box((a + b) / 2 + R[:, 1] * (h / 2 + snow / 2), (w * .9, snow, L * .94), P.SNOW, R, (.6, .97))
    if solid:
        p.solid((a + b) / 2, (w, h, L), R)


def wreck():
    """A three-master the ice took: down by the stern, over on her side, one flank stove in so that one can walk into the hold."""
    p = Part(611)
    r = p.rnd
    M = rot("z", 11) @ rot("x", -5)
    sink = np.array([0, -1.5, 0])
    L = 31.0
    T = lambda q: M @ np.asarray(q, float) + sink
    #        along, half beam, deck, keel
    st = [(-1.0, 2.6, 6.6, 3.2), (-.80, 3.7, 5.7, .6), (-.50, 4.3, 4.6, -.6), (-.15, 4.5, 4.2, -.9), (.20, 4.4, 4.4, -.9), (.52, 3.7, 4.9, -.5), (.80, 2.1, 5.7, .4), (1.0, .16, 6.5, 2.6)]
    rows = []
    for u, w, top, keel in st:
        z, H = u * L / 2, top - keel
        rows.append([(-w * .94, top, z), (-w, keel + H * .62, z), (-w * .78, keel + H * .26, z), (0, keel, z), (w * .78, keel + H * .26, z), (w, keel + H * .62, z), (w * .94, top, z)])
    gone = {(3, 4), (3, 5)}          # (station, strake) of the hole, on the high side
    tone = [TAR, TAR_DARK, TAR_DARK, TAR_DARK, TAR_DARK, TAR]
    for i in range(len(rows) - 1):
        for j in range(6):
            if (i, j) in gone:
                continue
            a, b, c, d = (T(q) for q in (rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
            for k in range(3 if j in (0, 1, 4, 5) else 1):          # planks: three courses to a strake above the water
                n = 3 if j in (0, 1, 4, 5) else 1
                q = [a + (d - a) * k / n, b + (c - b) * k / n, b + (c - b) * (k + 1) / n, a + (d - a) * (k + 1) / n]
                col = P.mix(tone[j], TAR_PALE, r.uniform(0, .45)) * r.uniform(.9, 1.08)
                if j in (0, 5) and k == (0 if j == 0 else n - 1):
                    col = P.mix(P.EMBER, TAR, .25)
                quad(p.m, *q, np.clip(col, 0, 1))
            quad(p.m, *(x + (T((0, 3, x[2])) - x) * .03 for x in (d, c, b, a)), P.mix(TAR_DARK, P.CHARCOAL, .4))
            o = T((0, 2.4, (rows[i][0][2] + rows[i + 1][0][2]) / 2))
            p.hull([x + (o - x) / np.linalg.norm(o - x) * t for x in (a, b, c, d) for t in (0, .35)])
    # ribs show in the hole
    for t in (.25, .5, .75):
        q = [T(np.array(rows[3][j]) * (1 - t) + np.array(rows[4][j]) * t) for j in (3, 4, 5, 6)]
        for a, b in list(zip(q, q[1:]))[:3 if t != .5 else 1]:
            beam(p, a, b, .22, .26, TAR_PALE)
    deck = lambda i, k: T((rows[i][0][0] * k, rows[i][0][1] - .55, rows[i][0][2]))
    for i in range(len(rows) - 1):          # the deck, with a hatch over the hold
        a, b, c, d = deck(i, 1), deck(i + 1, 1), deck(i + 1, -1), deck(i, -1)
        if i == 3:
            for s in (1, -1):
                e, f = a + (d - a) * .32, b + (c - b) * .32
                g, h = a + (d - a) * .68, b + (c - b) * .68
            for q in ((a, b, f, e), (g, h, c, d)):
                quad(p.m, *q, P.SNOW)
                quad(p.m, *q[::-1], TAR_DARK)
                p.hull([x + M @ np.array([0, t, 0]) for x in q for t in (0, -.3)])
            continue
        n = np.cross(b - a, c - a)
        q = (a, b, c, d) if n[1] > 0 else (d, c, b, a)
        quad(p.m, *q, P.mix(P.SNOW, P.SNOW_DEEP, r.uniform(0, .4)))
        quad(p.m, *q[::-1], TAR_DARK)
        p.hull([x + M @ np.array([0, t, 0]) for x in q for t in (0, -.3)])
    for s in (0, 6):          # rails, gone in places
        for i in range(len(rows) - 1):
            if (i, s) not in ((3, 6), (1, 0)):
                beam(p, T(rows[i][s]) + [0, .35, 0], T(rows[i + 1][s]) + [0, .35, 0], .16, .16, TAR_PALE, snow=.10)
    # the after castle: a house across the stern with a row of windows, and somebody has lit a lamp in it
    c = np.array([0, 7.6, -13.0])
    p.m.box(T(c), (5.0, 3.0, 5.2), P.mix(TAR, TAR_PALE, .3), M, (.92, .96))
    p.solid(T(c), (5.0, 3.0, 5.2), M)
    p.m.box(T(c + [0, 1.75, 0]), (5.5, .36, 5.7), TAR_DARK, M)
    p.m.box(T(c + [0, 2.12, 0]), (5.2, .5, 5.4), P.SNOW, M, (.86, .9))
    p.solid(T(c + [0, 1.95, 0]), (5.4, .7, 5.6), M)
    for k in range(4):
        x = -1.65 + 1.1 * k
        lamp = k in (1, 2)
        p.m.box(T(c + [x, .15, -2.62]), (.74, 1.15, .10), P.GLOW if lamp else P.lin("#4B5674"), M, em=.9 if lamp else 0.0)
        p.m.box(T(c + [x, .15, -2.68]), (.07, 1.2, .10), TAR_DARK, M)
    p.m.box(T(c + [0, -.75, -2.70]), (4.4, .16, .22), P.EMBER, M)
    p.icicles(T(c + [-2.7, 1.6, 2.8]), T(c + [2.7, 1.6, 2.8]), 8, 1.1)
    p.icicles(T(c + [-2.7, 1.6, -2.8]), T(c + [2.7, 1.6, -2.8]), 9, 1.5)
    # masts: the fore one snapped, its head hanging in the shrouds
    yard = lambda y, z, w, lean: (T((-w, y - lean, z)), T((w, y + lean, z)))
    for z, y0, y1, k in ((-6.2, 4.0, 18.5, 0), (1.6, 3.8, 24.5, 1), (9.2, 4.3, 12.0, 2)):
        p.m.tube([T((0, y0 - 1, z)), T((0, (y0 + y1) * .55, z)), T((0, y1, z))], [.34, .27, .13 if k < 2 else .24], [TAR_DARK, TAR, TAR_PALE], 7, smooth=False)
        p.solid(T((0, (y0 + y1) / 2, z)), (.5, y1 - y0, .5), M)
        for y, w, lean in ((((y1 - 3.0), 3.4, .3), ((y0 + y1) * .52, 5.0, -.4)) if k < 2 else ((8.6, 4.6, .9),)):
            a, b = yard(y, z + .3, w, lean)
            beam(p, a, b, .20, .20, TAR_PALE, snow=.14)
            if k == 2:
                continue
            # what is left of the sail: strips that hang stiff with ice, none as long as the next
            n = 7
            drop = [(.9, 2.6, 4.2, 3.0, 4.8, 2.1, .8)[j] * (1.25 if w > 4 else .72) for j in range(n)]
            for j in range(n):
                if (j + k * 2) % 5 == 3:
                    continue
                q0, q1 = a + (b - a) * (j + .06) / n, a + (b - a) * (j + .94) / n
                back = M @ np.array([0, 0, .55])
                d0, d1 = np.array([0, -drop[j], 0]), np.array([0, -drop[(j + 1) % n] * .5 - drop[j] * .5, 0])
                quad(p.m, q0, q1, q1 + d1 * .55 + back, q0 + d0 * .55 + back, SAIL, two=True)
                quad(p.m, q0 + d0 * .55 + back, q1 + d1 * .55 + back, q1 + d1 + back * .3, q0 + d0 + back * .3, P.mix(SAIL, SAIL_DARK, .7), two=True)
        for s in (-1, 1):          # shrouds
            for e in (-1.1, .9):
                p.m.tube([T((0, y1 - (1.2 if k < 2 else .4), z)), T((s * 4.0, y0 + .7, z + e))], [.035, .035], P.CHARCOAL, 3, smooth=False)
    p.m.tube([T((0, 12.0, 9.2)), T((2.6, 7.4, 11.4)), T((4.2, 4.9, 12.6))], [.20, .17, .10], TAR_PALE, 6, smooth=False)
    p.m.tube([T((0, 5.6, 14.6)), T((0, 9.2, 21.5))], [.26, .10], TAR, 6, smooth=False)          # the bowsprit points up over the ice
    p.solid(T((0, 7.4, 18.0)), (.4, .4, 7.6), M @ rot("x", -27))
    p.icicles(T((0, 5.9, 15.2)), T((0, 8.8, 20.8)), 9, 1.6)
    for a, b in (((0, 24.0, 1.6), (0, 9.1, 21.3)), ((0, 18.2, -6.2), (0, 23.0, 1.6))):
        p.m.tube([T(a), T(b)], [.03, .03], P.CHARCOAL, 3, smooth=False)
    # ice that rose when she went down: floes on edge all round, snow in her lee, and a ramp of it into the hold
    for i in range(20):
        a = i * 2 * PI / 20 + r.uniform(-.1, .1)
        x, z = 5.6 * math.cos(a) * r.uniform(.95, 1.35), 17.2 * math.sin(a) * r.uniform(.94, 1.08)
        if x > 2 and -3 < z < 7:
            continue
        R = euler(r.uniform(22, 58), math.degrees(-a) + 90 + r.uniform(-25, 25), r.uniform(-14, 14))
        s = (r.uniform(2.4, 4.2), .55, r.uniform(1.8, 3.4))
        p.m.box((x, .35, z), s, P.mix(FALL, FALL_DEEP, r.uniform(0, .6)), R, (.84, .8), top=P.SNOW)
        p.solid((x, .35, z), s, R)
    p.snow((-4.6, -.2, 4.0), (6.5, 1.9, 13.0), firm=True)
    p.snow((4.9, -.35, 2.6), (6.4, 1.15, 5.0), firm=True)
    # ice stands in the hold, level with the ice outside, and that is what one walks on
    q = [T((x, .42, z)) for x, z in ((-2.9, -5.5), (-2.9, 9.0), (3.4, 9.0), (3.4, -5.5))]
    for v in q:
        v[1] = .03
    quad(p.m, *q, P.mix(P.ICE_TEAL, P.SNOW, .45))
    return p


def steeple():
    """The village went under when the river was dammed by ice; the church tower did not."""
    p = Part(613)
    r = p.rnd
    M = rot("z", -6) @ rot("x", 3)
    T = lambda q: M @ np.asarray(q, float)
    W, H = 2.7, 9.6
    for y in range(8):          # courses of great stone, none quite true
        k = 1 - .012 * y
        for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            for j in range(3):
                t = -W + (j + .5) * 2 * W / 3
                c = np.array([t, -1.2 + y * 1.0, s * (W - .3)]) if ax == 0 else np.array([s * (W - .3), -1.2 + y * 1.0, t])
                p.block(T(c * [k, 1, k]), (2 * W / 3 * .99, .98, .62) if ax == 0 else (.62, .98, 2 * W / 3 * .99), M, .035, dark=.35 if y < 2 else .05)
    p.solid(T((0, 2.6, 0)), (2 * W, 8.0, 2 * W), M)
    p.m.box(T((0, 6.75, 0)), (2 * W + .5, .4, 2 * W + .5), OLD_LIGHT, M)
    p.m.box(T((0, 7.0, 0)), (2 * W + .1, .16, 2 * W + .1), P.SNOW, M, (.94, .94))
    p.solid(T((0, 6.85, 0)), (2 * W + .5, .5, 2 * W + .5), M)          # the floor of the belfry, open on four sides
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.block(T((sx * (W - .45), 8.7, sz * (W - .45))), (.95, 3.6, .95), M, .04, solid=True)
    for a in (0, 90, 180, 270):
        R = M @ rot("y", a)
        p.m.box(R @ np.array([0, 10.35, W - .42]), (2 * W - .9, .8, .8), OLD, R)
    p.solid(T((0, 10.4, 0)), (2 * W, .7, 2 * W), M)
    p.m.box(T((0, 10.9, 0)), (2 * W + .7, .34, 2 * W + .7), OLD_LIGHT, M)
    # the spire: eight-sided, shingled in four tones, half its snow gone with the wind
    n = 8
    ring_ = lambda y, rr: np.array([T((rr * math.cos(PI * (2 * j + 1) / 8), y, -rr * math.sin(PI * (2 * j + 1) / 8))) for j in range(n)])
    lv = [(11.05, 3.15), (13.2, 2.35), (15.8, 1.55), (18.6, .80), (21.4, .10)]
    for i, ((y0, r0), (y1, r1)) in enumerate(zip(lv, lv[1:])):
        a, b = ring_(y0, r0), ring_(y1, r1)
        for j in range(n):
            k = (j + 1) % n
            snowy = j in (1, 2, 3) and i < 3 or j == 4 and i < 1
            c = P.mix(P.lin("#5A5F7E"), P.lin("#7A6A78"), r.random()) if not snowy else P.mix(P.SNOW, P.SNOW_DEEP, r.uniform(0, .3))
            quad(p.m, a[j], a[k], b[k], b[j], c)
        p.hull(np.concatenate([a, b]))
    p.m.tube([T((0, 21.2, 0)), T((0, 23.4, 0))], [.07, .05], P.BRASS, 5, smooth=False)
    p.m.box(T((0, 22.7, 0)), (1.1, .12, .12), P.BRASS, M)
    # the bell, and under it a light nobody admits to having lit
    p.m.loft([np.array([T(v) for v in q]) for q in [[(rr * math.cos(PI * j / 4), y, -rr * math.sin(PI * j / 4)) for j in range(8)] for y, rr in ((8.55, .78), (8.75, .62), (9.4, .48), (9.8, .20))]], [P.BRASS, P.OCHRE_DARK, P.BRASS, P.BRASS], smooth=True)
    beam(p, T((-2.0, 9.95, 0)), T((2.0, 9.95, 0)), .24, .24, P.WOOD_DARK)
    p.m.box(T((1.35, 7.42, 1.3)), (.34, .55, .34), P.GLOW, M, (.8, .8), em=.92)
    p.m.box(T((1.35, 7.75, 1.3)), (.42, .12, .42), P.CHARCOAL, M, (.5, .5))
    # the nave: only its ridge is above the ice
    A = lambda x, y, z: np.array([x, y, z], float) @ rot("x", 4).T
    ridge0, ridge1 = A(0, 2.5, -2.4), A(0, 1.7, -17.5)
    for s in (-1, 1):
        e0, e1 = A(s * 3.6, -1.1, -2.4), A(s * 3.6, -1.1, -17.5)
        for i in range(5):
            if s > 0 and i == 2:
                continue          # here the roof has fallen in
            f, g = i / 5, (i + 1) / 5
            q = [ridge0 + (ridge1 - ridge0) * f, ridge0 + (ridge1 - ridge0) * g, e0 + (e1 - e0) * g, e0 + (e1 - e0) * f]
            q = q if s < 0 else q[::-1]
            if np.cross(q[1] - q[0], q[2] - q[0])[1] < 0:
                q = q[::-1]
            quad(p.m, *q, P.mix(P.SNOW, P.SNOW_DEEP, r.uniform(0, .35)))
            p.hull([v - [0, t, 0] for v in q for t in (0, .5)])
    beam(p, ridge0 + [0, .06, 0], ridge1 + [0, .06, 0], .30, .26, P.lin("#5A5F7E"), snow=.16)
    quad(p.m, ridge1, ridge1 + (e1 - ridge1), A(-3.6, -1.1, -17.5), ridge1 + [0, -.01, 0], P.WOOD_DARK, two=True)
    for f in (.42, .5, .58):
        a = ridge0 + (ridge1 - ridge0) * f
        beam(p, a, a + [3.6, -3.6, 0], .16, .2, P.WOOD_DARK)
    for i in range(13):          # broken plates shoved up against the walls
        a = i * 2 * PI / 13
        R = euler(r.uniform(18, 50), math.degrees(-a) + 90, r.uniform(-12, 12))
        c, s = (3.9 * math.cos(a) * r.uniform(.96, 1.2), .15, 3.9 * math.sin(a) * r.uniform(.96, 1.2)), (r.uniform(1.4, 2.6), .4, r.uniform(1.2, 2.2))
        if c[2] < -2.4 and abs(c[0]) < 3.4:
            continue
        p.m.box(c, s, P.mix(FALL, FALL_DEEP, r.uniform(0, .5)), R, (.84, .8), top=P.SNOW)
        p.solid(c, s, R)
    p.icicles(T((-3.0, 10.8, 3.0)), T((3.0, 10.8, 3.0)), 9, 1.0)
    p.icicles(T((-3.0, 6.6, 2.95)), T((3.0, 6.6, 2.95)), 8, 1.3)
    p.icicles(T((3.0, 10.8, -3.0)), T((3.0, 10.8, 3.0)), 8, 1.0)
    p.snow((-3.6, -.15, 1.0), (4.0, 1.3, 7.0), firm=True)
    return p


def bones():
    """Something that used to swim through the sky came down here. Nine pairs of ribs, higher than a house, with the back still joining them, and the skull at the south end."""
    p = Part(617)
    r = p.rnd
    n = 9
    spine = []
    for i in range(n):
        u = i / (n - 1)
        z = -17.5 + 31 * u
        size = .52 + .48 * math.sin(PI * min(1, .12 + u * .95)) ** .7
        H, W_ = 12.6 * size, 6.6 * size
        top = np.array([.35 * math.sin(i * 1.3), H, z])
        spine.append(top)
        for s in (-1, 1):
            broke = (i, s) in ((2, 1), (6, -1))
            pts, rad = [], []
            for k in range(7):
                a = PI / 2 * k / 6 * 1.12
                x = s * W_ * math.sin(a) ** .82
                y = H * (math.cos(a) if a < PI / 2 else -.06 * (a - PI / 2) / .19) - .5 * k / 6
                pts.append(np.array([x + .3 * s, y, z + .10 * k * (1.5 - u * 3) + .2 * math.sin(i + k)]))
                rad.append((.34 + .16 * math.sin(PI * k / 6)) * (.55 + .5 * size) * (1.0 if k < 6 else .8))
            if broke:
                pts, rad = pts[:4], rad[:3] + [rad[3] * .5]
            col = [P.mix(BONE_PALE, BONE, k / 5) if k < 4 else P.mix(BONE, BONE_DARK, (k - 3) / 3) for k in range(len(pts))]
            p.m.tube(pts, rad, col, 6, smooth=True, flat=.72)
            for a, b, w in zip(pts, pts[1:], rad):
                d = b - a
                h = np.linalg.norm(d)
                y_ = d / h
                x_ = np.cross(y_, [0, 0, 1.0])
                x_ /= np.linalg.norm(x_)
                p.solid((a + b) / 2, (w * 1.6, h, w * 1.6), np.stack([x_, y_, np.cross(x_, y_)], 1))
            if not broke:          # the wind has laid snow along the upper side
                for a, b, w in list(zip(pts, pts[1:], rad))[:3]:
                    m = (a + b) / 2 + [s * .05, w * .80, 0]
                    d = b - a
                    p.m.box(m, (np.linalg.norm(d) * .92, .22, w * 1.35), P.SNOW, rot("z", math.degrees(math.atan2(d[1], d[0]))), (.9, .6))
            p.snow((s * (W_ + .5), -.15, z + .2), (2.6, .7 + .4 * r.random(), 2.4), rot("y", r.uniform(0, 90)))
    for a, b in zip(spine, spine[1:]):          # vertebrae, each with its thorn
        m = (a + b) / 2
        d = b - a
        R = rot("x", math.degrees(-math.atan2(d[1], d[2])))
        p.m.box(m + [0, .15, 0], (1.15, .95, np.linalg.norm(d) * .80), P.mix(BONE, BONE_PALE, r.random()), R, (.7, .9), bevel=.18)
        p.m.box(m + [0, .95, -.2], (.30, 1.3, 1.0), BONE, R @ rot("x", -18), (.5, .4))
        p.m.box(m + [0, .68, .35], (1.0, .24, 1.5), P.SNOW, R, (.7, .8))
        p.solid(m + [0, .2, 0], (1.15, 1.1, np.linalg.norm(d)), R)
    # the tail runs out into the snow
    for i in range(6):
        z, y, s = -19.6 - i * 2.0, max(6.2 - i * 1.55, -.1), 1.0 - i * .11
        p.m.box((.35 * math.sin(i), y, z), (.9 * s, .8 * s, 1.5), P.mix(BONE, BONE_DARK, i / 8), rot("x", -34 if i < 4 else -6), (.7, .8), bevel=.12)
        p.solid((.35 * math.sin(i), y, z), (.9 * s, .8 * s, 1.5), rot("x", -34 if i < 4 else -6))
    # the skull: long, low, half under the snow, looking down the ramp over the valley
    S = rot("y", -28) @ rot("x", 7)
    o = np.array([0, 0, 21.0])
    Q = lambda v: S @ np.asarray(v, float) + o
    rows = []
    for z, w, h0, h1 in ((-3.0, 1.7, -.4, 3.3), (-1.2, 2.7, -.6, 4.5), (1.2, 2.5, -.6, 4.1), (3.8, 1.7, -.6, 2.7), (7.0, 1.1, -.5, 1.7), (10.4, .35, -.4, .9)):
        rows.append([Q((x * w, h0 + (h1 - h0) * y, z)) for x, y in ((-1, 0), (-1.02, .55), (-.55, .95), (0, 1.03), (.55, .95), (1.02, .55), (1, 0))])
    for i in range(5):
        for j in range(6):
            if i == 1 and j in (1, 4):
                quad(p.m, *(x + (Q((0, 1.6, -.1)) - x) * .30 for x in (rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])), P.CHARCOAL)
                continue          # the eyes
            up = j in (2, 3)
            quad(p.m, rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1], P.SNOW if up else P.mix(BONE, BONE_DARK if j in (0, 5) else BONE_PALE, r.uniform(.2, .7)))
        p.hull(rows[i] + rows[i + 1])
    quad(p.m, rows[0][0], rows[0][2], rows[0][4], rows[0][6], BONE_DARK, two=True)
    for s in (-1, 1):
        p.snow(Q((s * 3.0, -.3, 1.5)) * [1, 0, 1], (3.4, 1.3, 7.0), rot("y", -28), firm=True)
    return p


def giants():
    """Ten stones in a ring, twice as high as any at the camps; one has gone, one has turned round."""
    p = Part(619)
    r = p.rnd
    n = 10
    for i in range(n):
        a = i * 2 * PI / n + .16
        if i == 4:
            continue
        R0 = 9.6
        h, w, d = r.uniform(6.2, 9.4), r.uniform(1.9, 2.7), r.uniform(1.1, 1.6)
        if i == 0:
            h = 10.6
        yaw = math.degrees(a) + (180 if i == 7 else 0)
        c = np.array([math.sin(a) * R0, 0, math.cos(a) * R0])
        M = rot("y", yaw) @ rot("x", r.uniform(-7, 5)) @ rot("z", r.uniform(-6, 6))
        # shoulders and a bent head, no more: enough that one looks twice
        prof = [(-1.0, 1.0, 1.0, 0), (h * .34, 1.10, 1.05, 0), (h * .66, .92, .9, -.10), (h * .74, .62, .74, -.22), (h * .93, .66, .78, -.42), (h, .40, .5, -.40)]
        rings = []
        for y, kx, kz, back in prof:
            q = [(-.5, -.32), (-.30, -.5), (.30, -.5), (.5, -.32), (.5, .32), (.26, .5), (-.26, .5), (-.5, .32)]
            rings.append(np.array([M @ np.array([x * w * kx * r.uniform(.95, 1.05), y, z * d * kz * r.uniform(.94, 1.06) + back]) + c for x, z in q[::-1]]))
        tone = P.mix(OLD, OLD_WARM, r.random() * .7)
        for A, C in zip(rings, rings[1:]):
            for j in range(8):
                k = (j + 1) % 8
                col = np.clip(P.mix(tone, OLD_LIGHT if j in (0, 1, 2) else OLD_DARK, r.uniform(.1, .5)) * r.uniform(.92, 1.06), 0, 1)
                f = [A[j], A[k], C[k], C[j]]
                if np.dot(np.cross(f[1] - f[0], f[2] - f[0]), (sum(f) / 4 - M @ np.array([0, h / 2, 0]) - c) * [1, 0, 1]) < 0:
                    f = f[::-1]
                quad(p.m, *f, col)
        top = rings[-1] if np.cross(rings[-1][1] - rings[-1][0], rings[-1][2] - rings[-1][0])[1] > 0 else rings[-1][::-1]
        q = p.m.add_v(top)
        p.m.add_f([q + j for j in range(8)], P.SNOW, 0)
        p.snow(M @ np.array([0, h - .04, -.40]) + c, (w * .46, .34, d * .55), M)
        p.snow(M @ np.array([0, h * .70, -.02]) + c, (w * .96, .20, d * .62), M)
        for A, C in ((rings[0], rings[2]), (rings[2], rings[5])):
            p.hull(np.concatenate([A, C]))
        if i in (0, 3, 6, 8):          # cut lines that still hold a little light, toward the middle of the ring
            q = Mesh()
            y0 = h * .42
            for (x0, y0_, x1, y1_) in ((-.34, 0, .0, .5), (.0, .5, .34, 0), (-.34, .8, .34, .8), (0, .5, 0, 1.4))[: 2 + i % 3]:
                a_, b_ = np.array([x0, y0 + y0_, 0]), np.array([x1, y0 + y1_, 0])
                e = b_ - a_
                m_ = np.array([-e[1], e[0], 0]) / np.linalg.norm(e) * .045
                z = -d * .54 - .10
                v = q.add_v([a_ - m_ + [0, 0, z], b_ - m_ + [0, 0, z], b_ + m_ + [0, 0, z], a_ + m_ + [0, 0, z]])
                q.add_f([v + 3, v + 2, v + 1, v], RUNE, 0, .8)
            p.m.merge(q, M, c)
        p.snow(c + [0, -.12, 0], (w * 2.1, .75, d * 2.8), rot("y", yaw), firm=True)
    # the one that went lies outside the ring, face down
    a = 4 * 2 * PI / n + .16
    p.block((math.sin(a) * 13.5, .45, math.cos(a) * 13.5), (2.3, 1.3, 7.4), rot("y", math.degrees(a) + 12) @ rot("z", 9), .06, solid=True, snow=.35, taper=(.86, .95))
    return p


def tree():
    """The last leaves in the country are on one tree. Its roots are a room, its crown can be seen from the lake."""
    p = Part(623)
    r = p.rnd
    up = [(0, -1.0, 0), (.2, 2.4, .1), (-.4, 6.2, .3), (.3, 10.2, -.2), (-.2, 14.0, .4)]
    p.m.tube(up, [2.9, 2.15, 1.75, 1.45, 1.0], [BARK_DARK, BARK, BARK, BARK_PALE, BARK], 9, smooth=False)
    for (a, b), w in zip(zip(up, up[1:]), (4.6, 3.6, 3.0, 2.4)):
        a, b = np.array(a, float), np.array(b, float)
        p.solid((a + b) / 2, (w * .82, np.linalg.norm(b - a), w * .82))
    for i in range(7):          # roots that arch before they go down: between two of them there is shelter
        a = i * 2 * PI / 7 + .25
        L = r.uniform(5.2, 7.6)
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]]) * r.uniform(-1.2, 1.2)
        hi = r.uniform(1.5, 2.6)
        q = [d * 1.4 + [0, 3.0, 0], d * 3.0 + [0, hi + .5, 0], d * (L * .72) + s * .6 + [0, hi * .62, 0], d * L + s + [0, -.7, 0]]
        p.m.tube(q, [.95, .74, .56, .30], [BARK, BARK_DARK, BARK_DARK, BARK_DARK], 6, smooth=False)
        for (e, f), w in zip(zip(q, q[1:]), (1.3, 1.1, .75)):
            e, f = np.array(e), np.array(f)
            h = f - e
            n = np.linalg.norm(h)
            y_ = h / n
            x_ = np.cross(y_, [0, 1.0, 0])
            x_ /= np.linalg.norm(x_)
            p.solid((e + f) / 2, (w, n, w), np.stack([x_, y_, np.cross(x_, y_)], 1))
        p.snow(q[1] + np.array([0, .50, 0]), (1.3, .30, 1.6), rot("y", math.degrees(-a)))
    tips = []
    for i in range(9):          # great limbs, level and heavy, as an oak has them
        a = i * 2 * PI / 9 * 1.0 + .5 * math.sin(i * 2.1)
        y = 7.6 + 6.6 * (i * 5 % 9) / 8
        L = (10.6 - .45 * (y - 7.6)) * r.uniform(.84, 1.08)
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]]) * r.uniform(-1.4, 1.4)
        q = [np.array([0, y - .6, 0]) + d * .7, d * L * .34 + s * .3 + [0, y + .9, 0], d * L * .68 + s + [0, y + 1.3 + r.uniform(-.3, .9), 0], d * L + s * 1.6 + [0, y + 2.9 + r.uniform(-.5, 1.0), 0]]
        p.m.tube(q, [.78, .58, .40, .14], [BARK, BARK, BARK_PALE, BARK_PALE], 6, smooth=False)
        for e, f, w in zip(q[:2], q[1:3], (1.0, .8)):
            p.m.box((e + f) / 2 + [0, w * .52, 0], (np.linalg.norm(f - e) * .9, .20, w * .8), P.SNOW, rot("y", math.degrees(-a)) @ rot("z", math.degrees(math.atan2(f[1] - e[1], np.hypot(*(f - e)[[0, 2]])))), (.94, .6))
            h = f - e
            n = np.linalg.norm(h)
            y_ = h / n
            x_ = np.cross(y_, [0, 1.0, 0])
            x_ /= np.linalg.norm(x_)
            p.solid((e + f) / 2, (w, n, w), np.stack([x_, y_, np.cross(x_, y_)], 1))
        tips += [(q[3], 2.7), (q[2] + [0, .9, 0], 2.3)]
        for k in (-1, 1):
            t = q[2] + d * 1.6 + np.array([-d[2], 0, d[0]]) * k * r.uniform(1.8, 3.0) + [0, r.uniform(.8, 2.2), 0]
            p.m.tube([q[2] - d * .4, t], [.24, .08], BARK_PALE, 5, smooth=False)
            tips.append((t, 2.0))
    tips += [(np.array([.2, 17.6, .2]), 3.4), (np.array([-2.4, 16.4, 1.6]), 2.6), (np.array([2.2, 16.0, -2.0]), 2.6)]
    for c, k in tips:          # leaves in clouds: a few facets each, lit from above, with snow on a third of them
        gold = GOLD[r.randrange(4)]
        dark = P.mix(gold, P.lin("#8C4A20"), .55)
        s = k * r.uniform(.86, 1.14)
        n = 7
        ph = r.uniform(0, 6.28)
        low = [c + [s * .74 * math.cos(ph + 2 * PI * j / n) * r.uniform(.8, 1.15), -s * .34 * r.uniform(.6, 1.2), s * .74 * math.sin(ph + 2 * PI * j / n) * r.uniform(.8, 1.15)] for j in range(n)]
        mid = [c + [s * math.cos(ph + 2 * PI * (j + .5) / n) * r.uniform(.8, 1.1), s * .14 * r.uniform(-.5, 1.6), s * math.sin(ph + 2 * PI * (j + .5) / n) * r.uniform(.8, 1.1)] for j in range(n)]
        cap = [c + [s * .66 * math.cos(ph + 2 * PI * (j + .2) / n) * r.uniform(.8, 1.15), s * .46 * r.uniform(.8, 1.15), s * .66 * math.sin(ph + 2 * PI * (j + .2) / n) * r.uniform(.8, 1.15)] for j in range(n)]
        hat = c + [r.uniform(-.2, .2) * s, s * .66, r.uniform(-.2, .2) * s]
        under = c - [0, s * .42, 0]
        white = r.random() < .30
        for j in range(n):
            i2 = (j + 1) % n
            for f, col in (((under, low[j], low[i2]), dark), ((low[j], mid[j], low[i2]), P.mix(dark, gold, .45)), ((low[i2], mid[j], mid[i2]), P.mix(dark, gold, .6)), ((mid[j], cap[j], mid[i2]), gold), ((mid[i2], cap[j], cap[i2]), P.mix(gold, GOLD[2], .3)),
                           ((cap[j], hat, cap[i2]), P.mix(P.SNOW, P.SNOW_WARM, .5) if white else P.mix(gold, GOLD[2], r.uniform(.2, .7)))):
                f = [np.asarray(v, float) for v in f]
                if np.dot(np.cross(f[1] - f[0], f[2] - f[0]), sum(f) / 3 - c) < 0:
                    f = f[::-1]
                q = p.m.add_v(f)
                p.m.add_f([q, q + 1, q + 2], np.clip(np.asarray(col) * r.uniform(.92, 1.06), 0, 1), 0)
    for i in range(46):          # what has fallen lies in a ring under it
        a, d = r.uniform(0, 6.28), 3.4 + 9 * r.random() ** .7
        s, t = r.uniform(.20, .38), r.uniform(0, 6.28)
        c = np.array([math.cos(a) * d, .05, math.sin(a) * d])
        x, z = np.array([math.cos(t), r.uniform(-.1, .1), math.sin(t)]) * s, np.array([-math.sin(t), r.uniform(-.1, .1), math.cos(t)]) * s * .75
        quad(p.m, c - x, c + z, c + x, c - z, GOLD[r.randrange(4)])
    return p


def far_fall(path, ground):
    """The river that cut the canyon, stopped in mid-air at its head."""
    cliff = falls.Cliff({"line": D.FALL}, ground)
    p = Part(627)
    falls.curtain(p, cliff, 3.0, cliff.cum[-1] - 3.0, ((.0, .20), (.31, .44), (.58, .72), (.84, 1.0)), 2.9, 3.2)
    return write(path, [("FarFall", p, (0, 0, 0))], GEN, dist=2.2, strength=.5, rays=20, ground=None)


# model: (x, z, yaw, height or None for the ground) of what stands alone
WHERE = {"wreck": (24, -300, -.62, 0.0), "steeple": (-311, -44, .75, D.STEEPLE_Y), "bones": (318, 26, 0.0, None), "giants": (-292, 238, 0.0, None), "old_tree": (-22, 316, .3, None)}
MAKE = {"wreck": wreck, "steeple": steeple, "bones": bones, "giants": giants, "old_tree": tree}


def build(name, path):
    return write(path, [("".join(w.capitalize() for w in name.split("_")), MAKE[name](), (0, 0, 0))], GEN, dist=1.8, strength=.58, rays=20)
