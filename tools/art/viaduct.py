"""The old viaduct north of the birch wood: four arches from the western slope, broken off in the east. viaduct.glb, modelled where it stands, against the
finished terrain. The path to the trestle goes through its second arch. Local x runs along it, z across it (+z looks south, at the wood), y is the height above the lake."""
import math
import numpy as np
from ancient import Part, write
from kit import GOLD
from placement import VIADUCT as V
from roadside import ground_of
from wo import palette as P
from wo.mesh import Mesh, rot
from wo.noise import value

GEN = "tools/art/viaduct.py"
PI = math.pi
STONE = [P.lin(c) for c in ("#A89C9E", "#B5A8A2", "#9C92A0", "#BCAEA4", "#948A9C")]
DEEP, LIT, MOSS = P.lin("#756D84"), P.lin("#CDBFB2"), P.lin("#8A7A48")
X0, PITCH, BAYS, DECK, T = V["first"], V["pitch"], V["bays"], V["deck"], V["thick"]
PIER = 1.45                          # half the width of a pier
R = PITCH / 2 - PIER
SPRING = DECK - 1.75 - R             # where the arches begin
END = X0 + PITCH * BAYS
WEST = X0 - 9.0


class Stone(Part):
    def col(self, dark=0.0, warm=0.0):
        c = self.rnd.choice(STONE) * self.rnd.uniform(.93, 1.06)
        return np.clip(P.mix(P.mix(c, DEEP, dark), LIT, warm), 0, 1)

    def face(self, pts, side, col, sg=0):
        """A plane on the south (side 1) or north side; pts are (x, y, z) with z counted outwards."""
        q = self.m.add_v([(x, y, side * z) for x, y, z in pts])
        i = list(range(q, q + len(pts)))
        a, b, c = (self.m.v[k] for k in i[:3])
        out = np.cross(b - a, c - a)[2] * side > 0
        self.m.add_f(i if out else i[::-1], col if out or np.asarray(col[0]).ndim == 0 else col[::-1], sg)

    def shaft(self, c, y0, y1, w, d, courses, batter=.02):
        """A pier in courses; each stands a hand's breadth out of line with the next."""
        ys = np.linspace(y0, y1, courses + 1)
        r = self.rnd
        for i in range(courses):
            k = 1 + batter * (courses - i)
            hw, hd = w * k + r.uniform(-.05, .05), d * k + r.uniform(-.05, .05)
            ring = lambda y, e: np.array([[c + e * hw, y, hd * e], [c + e * hw, y, -hd * e], [c - e * hw, y, -hd * e], [c - e * hw, y, hd * e]])
            b, a = (self.m.add_v(ring(y, 1)) for y in (ys[i], ys[i + 1]))
            low = .35 * max(0, 1 - i / 2)
            for j in range(4):
                n = (j + 1) % 4
                col = self.col(low * .6)
                if i == 0:
                    col = P.mix(col, MOSS, .35)
                self.m.add_f([b + j, b + n, a + n, a + j], [P.mix(col, DEEP, .25), P.mix(col, DEEP, .25), col, col], 0)
            self.m.add_f([a, a + 1, a + 2, a + 3], P.mix(STONE[1], P.SNOW, .4), 0)

    def tone(self, dark=0.0):
        return self.col(dark)

    def ivy(self, x, y, z, side, L, w, n):
        """Golden leaves hanging down a wall: a ragged mat over the parapet, and from it strands that thin out toward their tips."""
        r = self.rnd
        strands = [(x + w * u, L * k) for u, k in ((-.72, .52), (-.18, 1.0), (.36, .68), (.86, .40))]
        # the shade behind the leaves: a narrow dark tongue under every strand, so that the leaves read as one mass
        top = [x - w * 1.15] + [a[0] + w * .27 for a in strands]
        for (sx, sl), a, b in zip(strands, top, top[1:]):
            m = sx + r.uniform(-.1, .1)
            self.face([(a, y + .1, z), (b, y + .1, z), (m + .16, y - sl * .55, z - .30), (m, y - sl * .92, z - .34), (m - .16, y - sl * .5, z - .30)], side, P.mix(GOLD[3], MOSS, r.uniform(.35, .6)))
        total = sum(a[1] for a in strands)
        for sx, sl in strands:
            k = max(3, round(n * sl / total))
            for i in range(k):
                t = (i + r.uniform(.1, .7)) / k
                sway = .22 * math.sin(2.4 * t + sx)
                px, py = sx + sway + r.uniform(-1, 1) * (.42 * w * (1 - t) ** 2 + .12), y + .25 - sl * t
                s = r.uniform(.62, .92) * (1 - .42 * t)
                a = (1 if i % 2 else -1) * r.uniform(.25, 1.0)
                u, v = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
                zz, lift = z + .10 - .34 * min(t * 2, 1) + r.uniform(0, .1), r.uniform(.08, .26)
                pts = [(px, py, zz)] + [(px + u[0] * s * f + v[0] * s * g, py + u[1] * s * f + v[1] * s * g, zz + h) for f, g, h in ((.45, .36, lift), (1.3, 0, lift * .4), (.45, -.36, lift * .7))]
                q = min(max(.05 + .55 * t + r.uniform(-.2, .3), 0), .999)
                self.face(pts, side, GOLD[int(q * 4)])

    def window(self, x, y, w, h, z, thick, snow=.42):
        """A ruined piece of wall with an arched opening: two posts, five wedge stones and what is left above them."""
        r0, post = w / 2, w * .38
        for s in (-1, 1):
            for i in range(2):
                hh = h / 2
                self.block((x + s * (r0 + post / 2), y + hh * (i + .5), z), (post * (1.06 - .05 * i), hh * .99, thick), None, .035, self.col(0, .1))
            self.solid((x + s * (r0 + post / 2), y + h / 2, z), (post, h, thick))
        self.arch(x, y + h, r0, r0 + post * .8, z, thick * .96, n=5)
        top = y + h + r0 + post * .8
        for s, up in ((-1, .55), (1, .0)):
            self.block((x + s * (r0 + post * .42), y + h + r0 * .62 + up / 2, z), (post * .85, r0 * 1.24 + up, thick * .92), None, .05, self.col())
            self.snow((x + s * (r0 + post * .42), y + h + r0 * 1.24 + up, z), (post * .95, snow, thick * .98))
        self.snow((x, top - .08, z), (r0 * 1.3, snow * .8, thick * .95))
        self.solid((x, y + h + r0 * .8, z), (w + post * 1.6, r0 * .9, thick))


def bay(p, k, ground):
    """One arch: soffit, ring of wedge stones, the wall above it in courses, and its colliders."""
    c, n = X0 + PITCH * (k + .5), 10
    h, top = T / 2, DECK
    at = lambda a, r: (c + math.cos(a) * r, SPRING + math.sin(a) * r)
    for i in range(n):
        a, b = PI * i / n, PI * (i + 1) / n
        (x0, y0), (x1, y1) = at(a, R), at(b, R)
        w = h + .14
        q = p.m.add_v([(x0, y0, w), (x0, y0, -w), (x1, y1, -w), (x1, y1, w)])
        p.m.add_f([q + 3, q + 2, q + 1, q], p.col(.22), 0)
        for side in (1, -1):
            e, o = .14, R + .95
            (u0, v0), (u1, v1) = at(a, o), at(b, o)
            col = p.col(0, .22)
            p.face([(x0, y0, h + e), (u0, v0, h + e), (u1, v1, h + e), (x1, y1, h + e)], side, col)
    # the wall between the ring and the deck: great uneven courses, split where the ring cuts them
    rows = [SPRING, SPRING + R * .40, SPRING + R * .78, top]
    for side in (1, -1):
        for i in range(3):
            y0, y1 = rows[i], rows[i + 1]
            for s in (-1, 1):
                o = R + .5
                reach = lambda y: math.sqrt(max(o * o - (y - SPRING) ** 2, 0)) if y - SPRING < o else 0.0
                e0, e1 = reach(y0), reach(y1)
                far = PITCH / 2 + .02
                cuts = [far, far * .5 + e1 * .5, e1] if i else [far, e1]
                low = [far, max(e0, far * .5 + e1 * .5), e0] if i else [far, e0]
                for j in range(len(cuts) - 1):
                    col = p.col()
                    p.face([(c + s * low[j], y0, h), (c + s * cuts[j], y1, h), (c + s * cuts[j + 1], y1, h)] + ([(c, SPRING + o, h)] if i == 2 and j == 1 else []) + [(c + s * low[j + 1], y0, h)], side, col)
    m = 6
    for i in range(m):
        a, b = PI * i / m, PI * (i + 1) / m
        (x0, y0), (x1, y1) = at(a, R), at(b, R)
        p.prism([(x1, y1), (x0, y0), (x0, top), (x1, top)], -h, h)


def pier(p, x, ground, courses, ragged=False):
    foot = min(ground(x + a, z) for a in (-1.6, 0, 1.6) for z in (-2.2, 0, 2.2)) - .5
    p.shaft(x, foot, SPRING, PIER, T / 2, courses)
    p.solid((x, (foot + SPRING) / 2, 0), (PIER * 2.1, SPRING - foot, T * 1.04))
    p.solid((x, (SPRING + DECK) / 2, 0), (PIER * 2, DECK - SPRING, T))
    p.block((x, SPRING - .1, 0), (PIER * 2 + .5, .42, T + .5), None, .03, p.col(0, .3))
    # the pilaster in front, up past the deck, with its cap of snow
    for side in (1, -1):
        up = DECK + (1.0 if not ragged else -1.2) + p.rnd.uniform(-.25, .35)
        ys = np.linspace(foot, up, courses + 2)
        for i in range(len(ys) - 1):
            w, d = .74 + .02 * (len(ys) - i), T / 2 + .52 + p.rnd.uniform(-.04, .05) - .02 * i
            col = p.col(.12 if i < 2 else 0, .1)
            y0, y1 = ys[i], ys[i + 1]
            p.face([(x - w, y0, d), (x + w, y0, d), (x + w, y1, d), (x - w, y1, d)], side, [P.mix(col, DEEP, .2)] * 2 + [col] * 2)
            for s in (-1, 1):
                q = p.m.add_v([(x + s * w, y0, side * d), (x + s * w, y0, side * (T / 2 - .1)), (x + s * w, y1, side * (T / 2 - .1)), (x + s * w, y1, side * d)])
                f = [q, q + 1, q + 2, q + 3]
                p.m.add_f(f if s * side > 0 else f[::-1], P.mix(col, DEEP, .12), 0)
        p.block((x, up + .12, side * (T / 2 + .1)), (1.9, .34, 1.15), None, .04, p.col(0, .25), snow=.46)
        p.solid((x, (foot + up) / 2, side * (T / 2 + .2)), (1.6, up - foot, .74))
    # what the wind has heaped round its foot
    a = np.linspace(0, 2 * PI, 9)[:-1]
    r0 = [(x + math.cos(t) * 2.9 * p.rnd.uniform(.9, 1.15), math.sin(t) * 3.7 * p.rnd.uniform(.9, 1.1)) for t in a]
    r1 = [(x + math.cos(t) * 1.55, math.sin(t) * 2.3) for t in a]
    if abs(x - X0) > .1:
        lo = p.m.add_v([(u, ground(u, v) - .12, v) for u, v in r0])
        hi = p.m.add_v([(u, ground(u, v) + p.rnd.uniform(.45, .95), v) for u, v in r1])
        sg = p.m.sg()
        for i in range(8):
            j = (i + 1) % 8
            p.m.add_f([lo + j, lo + i, hi + i, hi + j], [P.mix(P.SNOW, P.SNOW_DEEP, .3)] * 2 + [P.SNOW] * 2, sg)
            q = np.array([p.m.v[k] for k in (lo + j, lo + i, hi + i, hi + j)])
            p.hull(np.concatenate([q, q * [1, 0, 1] + [0, q[:, 1].min() - .5, 0]]))


def deck(p, x0, x1):
    """Cornice, the snow that lies on the road, and a parapet with teeth missing."""
    r, h = p.rnd, T / 2
    n = int((x1 - x0) / 4.6)
    xs = np.linspace(x0, x1, n + 1)
    for side in (1, -1):
        for a, b in zip(xs, xs[1:]):
            col, d = p.col(0, .3), h + .34 + r.uniform(-.04, .05)
            p.face([(a, DECK - .42, d), (b, DECK - .42, d), (b, DECK, d), (a, DECK, d)], side, col)
    # underside of the cornice looks down: add it by hand, face() only knows the two sides
    for side in (1, -1):
        q = p.m.add_v([(x0, DECK - .42, side * (h - .05)), (x1, DECK - .42, side * (h - .05)), (x1, DECK - .42, side * (h + .34)), (x0, DECK - .42, side * (h + .34))])
        f = [q, q + 1, q + 2, q + 3]
        p.m.add_f(f if side > 0 else f[::-1], DEEP, 0)
    rows, sg = [], p.m.sg()
    m = int((x1 - x0) / 2.2)
    for i, x in enumerate(np.linspace(x0, x1, m + 1)):
        w = 1 if 0 < i < m else .8
        up = .72 + .34 * float(value(np.array(x), np.array(3.0), 5.0, 77)) if 0 < i < m else .12
        over = lambda k: h + .30 + .16 * float(value(np.array(x), np.array(k), 3.1, 78))
        a, b = over(9.0), over(27.0)
        drip = lambda k: .16 + .62 * max(0, float(value(np.array(x), np.array(k), 2.7, 79)))
        rows.append(p.m.add_v([(x, DECK - drip(5.0), a * w), (x, DECK + up * .75, (a - .32) * w), (x, DECK + up, .4), (x, DECK + up * .8, -(b - .32) * w), (x, DECK - drip(40.0), -b * w)]))
    lo = P.mix(P.SNOW, P.SNOW_DEEP, .35)
    for a, b in zip(rows, rows[1:]):
        for j in range(4):
            c = [lo if k in (0, 4) else P.SNOW for k in (j, j, j + 1, j + 1)]
            p.m.add_f([a + j, b + j, b + j + 1, a + j + 1], c, sg)
    p.solid(((x0 + x1) / 2, DECK - .05, 0), (x1 - x0, .3, T + .5))
    for a, b in zip(rows, rows[1:]):          # feet on the snow, not on the road under it
        p.hull([p.m.v[k + j] for k in (a, b) for j in range(5)])
    for side in (1, -1):
        for a, b in zip(xs, xs[1:]):
            c, L = (a + b) / 2 + r.uniform(-.3, .3), (b - a) * r.uniform(.55, 1.02)
            if r.random() < .30:
                continue
            hh = r.uniform(.35, .85)
            p.block((c, DECK + .3 + hh / 2, side * (h + .06)), (L, hh + .3, .56), rot("y", r.uniform(-1.2, 1.2)) @ rot("z", r.uniform(-2.5, 2.5)), .16, p.col(0, .12), snow=r.uniform(.3, .5), taper=(r.uniform(.72, .96), 1))


def ruin(p, ground):
    """The broken end: the fifth arch's first stones still hang out over nothing, the rest lies below."""
    r, h = p.rnd, T / 2
    c = END + PITCH / 2
    for i, dep in ((0, 1.0), (1, .98), (2, .9)):
        a = PI - (i + .5) * .30
        p.block((c + math.cos(a) * (R + .5), SPRING + math.sin(a) * (R + .5), 0), (1.05, 1.62, T * dep), rot("z", math.degrees(a)), .05, p.col(0, .1))
    steps = ((.55, SPRING + .1, DECK - .1), (1.35, SPRING + 2.6, DECK - .75), (2.1, SPRING + 3.4, DECK - 1.9))
    for x, y0, y1 in steps:
        p.block((END + PIER + x - .5, (y0 + y1) / 2, 0), (1.0, y1 - y0, T * r.uniform(.9, 1.0)), None, .05, p.col(), snow=.4)
    p.solid((END + PIER + .7, (SPRING + 2 + DECK) / 2, 0), (1.9, DECK - SPRING - 2, T))
    for x, z, s, tilt in ((4.4, 1.2, 1.9, 14), (6.6, -1.6, 1.5, -20), (7.8, 1.9, 1.15, 28), (3.6, -3.4, 1.2, 9), (10.2, -.2, 1.35, -12), (5.6, 4.4, .95, 22)):
        x += END
        M = rot("y", r.uniform(0, 180)) @ rot("z", tilt)
        s3 = (s * 1.5, s, s * 1.1)
        y = ground(x, z) + s * .22
        p.block((x, y, z), s3, M, .08, p.col(.1), solid=True)
        p.snow((x, y + s * .5, z), (s * 1.35, .34, s * 1.05), rot("y", r.uniform(0, 180)), firm=True)


def west(p, ground):
    """The solid end that runs into the hillside."""
    r, h = p.rnd, T / 2
    foot = min(ground(x, z) for x in np.linspace(WEST, X0, 6) for z in (-h, h)) - .6
    n = 4
    xs = np.linspace(WEST, X0 - PIER + .1, n + 1)
    ys = np.linspace(foot, DECK, 5)
    for side in (1, -1):
        for a, b in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                p.face([(a, y0, h), (b, y0, h), (b, y1, h), (a, y1, h)], side, p.col(.1 if y0 < foot + 3 else 0))
    q = p.m.add_v([(WEST, foot, -h), (WEST, foot, h), (WEST, DECK, h), (WEST, DECK, -h)])
    p.m.add_f([q, q + 1, q + 2, q + 3], p.col(), 0)
    p.solid(((WEST + X0) / 2, (foot + DECK) / 2, 0), (X0 - WEST, DECK - foot, T))


def build(path, terrain):
    world = ground_of(terrain)
    M = rot("y", math.degrees(V["yaw"]))
    o = np.array([V["at"][0], 0, V["at"][1]], float)

    def ground(x, z):
        q = M @ np.array([x, 0, z]) + o
        return world(q[0], q[2])
    p = Stone(811)
    r, count = p.rnd, []
    tally = lambda name: count.append((name, p.m.tris()))
    for k in range(BAYS + 1):
        pier(p, X0 + PITCH * k, ground, (3, 3, 4, 5, 6)[k], k == BAYS)
    tally("piers")
    for k in range(BAYS):
        bay(p, k, ground)
    tally("bays")
    west(p, ground)
    tally("west")
    deck(p, WEST, END + PIER)
    tally("deck")
    ruin(p, ground)
    tally("ruin")
    # what stood on it: a gate over the third pier, and a taller pair of openings at the hillside
    p.window(X0 + PITCH * 2 - .1, DECK + .25, 2.4, 3.2, 0, 1.7)
    for i, hh in enumerate((5.2, 4.3)):
        p.window(WEST + 2.4 + 4.3 * i, DECK + .2, 2.4, hh, -.4, 1.6)
    tally("windows")
    # gold: over the parapet at the piers and down beside the arches, most of it on the sunny side toward the wood
    for x, z_, side, L, w, n in ((X0 + PITCH * 1 + 1.3, 0, 1, 6.2, 1.5, 44), (X0 + PITCH * 2 - 1.5, 0, 1, 4.6, 1.3, 30), (X0 + PITCH * 3 + .9, 0, 1, 8.0, 1.4, 50), (X0 + PITCH * 4 - 1.0, 0, 1, 6.6, 1.5, 44),
                                 (X0 + 1.2, 0, 1, 3.6, 1.2, 22), (X0 + PITCH * 2.5, 0, 1, 1.7, 2.3, 24), (X0 + PITCH * 1.5 + 1, 0, 1, 1.5, 1.8, 18),
                                 (X0 + PITCH * 1 - .8, 0, -1, 5.0, 1.3, 26), (X0 + PITCH * 3 - .5, 0, -1, 5.6, 1.4, 28), (X0 + PITCH * 4 + .6, 0, -1, 4.2, 1.2, 18)):
        p.ivy(x, DECK + .45, T / 2 + .5, side, L, w, n)
    tally("gold")
    # ice where the water comes through
    for k in range(BAYS):
        c = X0 + PITCH * (k + .5)
        for side in (1, -1):
            p.icicles((c - 1.7, SPRING + R + .02, side * (T / 2 + .1)), (c + 1.7, SPRING + R + .02, side * (T / 2 + .1)), 4, 1.0)
    tally("ice")
    print("viaduct", *("%s %d" % (a, b - c) for (a, b), (_, c) in zip(count, [("", 0)] + count)))
    p.m.map(lambda v: M @ v + o)
    p.hulls = [(np.asarray(v) @ M.T + o, f) for v, f in p.hulls]
    return write(path, [("Viaduct", p, (0, 0, 0))], GEN, ground=None, dist=2.2, strength=.6, floor=.68)
