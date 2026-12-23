"""What people left behind in the four rooms where the case is solved. Each function fills b.room, a second mesh that the game draws only from nearby
(visibility range in the .glb.import). Nothing here answers a question of the case: the clock has stopped at an hour nobody asks about, and the wall maps carry no bearing."""
import math
import numpy as np
from wo import palette as P
from wo.build import B, UP
from wo.mesh import rot, ring

PI = math.pi
PAPER, PAPER_OLD, INK = P.lin("#F3E9DA"), P.lin("#DCC6A2"), P.lin("#6A5F78")
CREAM, SAGE, DUSK = P.lin("#E9D8C4"), P.lin("#B9C6B4"), P.lin("#7E93A8")
HONEY = (P.lin("#EBD3B6"), P.lin("#E2C6A6"), P.lin("#F1DDC2"))                      # cabin: scrubbed pine
PAINTED = (P.lin("#CFDCD2"), P.lin("#C6D5CC"), P.lin("#DBE4DA"))                    # stores: old pale green paint
PLASTER = (P.lin("#EFE6E2"), P.lin("#E8DDDA"))                                      # relay
LIMED = (P.lin("#E6DEE0"), P.lin("#EEE7E3"))                                        # observatory
BOARDS = (P.lin("#CBAA8E"), P.lin("#DABDA0"))
LONG_BOARDS = (P.lin("#DCC3AC"), P.lin("#EAD6C0"))          # the long rooms have fewer lamps to the yard
FROST, FROST_PALE = P.lin("#BFE3EE"), P.lin("#EAF7FA")


class Wall:
    """A frame on a wall: a to the right, b up, c out into the room, seen by somebody who faces the wall."""
    def __init__(self, r, o, yaw):
        self.r, self.o, self.M = r, np.asarray(o, float), rot("y", yaw)

    def p(self, a, b, c=.0):
        return self.o + self.M @ np.array([a, b, c], float)

    def poly(self, pts, col, z=.015, em=0.0):
        i = self.r.m.add_v([self.p(a, b, z) for a, b in pts])
        self.r.m.add_f(list(range(i, i + len(pts))), col, 0, em)

    def rect(self, a, b, w, h, col, z=.015, turn=0.0):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        self.poly([(a + x * w / 2 * c - y * h / 2 * s, b + x * w / 2 * s + y * h / 2 * c) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], col, z)

    def box(self, a, b, c, s, col, turn=0.0, **k):
        self.r.m.box(self.p(a, b, c), s, col, self.M @ rot("z", turn), **k)

    # ---- things that hang
    def papers(self, a, b, n, w=1.0, h=.7):
        """Notices, each a little crooked, one corner curled off the wall."""
        r = self.r.rnd
        for i in range(n):
            x = a + (i % 3 - 1) * w / 3 + r.uniform(-.04, .04)
            y = b + (.5 - (i // 3)) * h / 2 + r.uniform(-.05, .05)
            pw, ph, t = r.uniform(.17, .25), r.uniform(.22, .30), math.radians(r.uniform(-7, 7))
            c, s = math.cos(t), math.sin(t)
            q = lambda u, v, z: self.p(x + u * c - v * s, y + u * s + v * c, z)
            i0 = self.r.m.add_v([q(-pw / 2, ph / 2, .012), q(-pw / 2, -ph / 2, .02), q(pw / 2 - .06, -ph / 2, .02), q(pw / 2, -ph / 2 + .07, .05), q(pw / 2, ph / 2, .012)])
            col = P.mix(PAPER, PAPER_OLD, r.uniform(0, .8))
            self.r.m.add_f([i0, i0 + 1, i0 + 2, i0 + 3, i0 + 4], col, 0)
            for k in range(2):
                yy = ph * (.22 - .2 * k)
                L = pw * r.uniform(.45, .7)
                i1 = self.r.m.add_v([q(-pw * .36, yy - .012, .038), q(-pw * .36 + L, yy - .012, .038), q(-pw * .36 + L, yy + .012, .038), q(-pw * .36, yy + .012, .038)])
                self.r.m.add_f([i1, i1 + 1, i1 + 2, i1 + 3], INK, 0)

    def board(self, a, b, w, h, n):
        self.box(a, b, .012, (w + .1, h + .1, .03), P.WOOD)
        self.rect(a, b, w, h, P.lin("#B98F68"), .032)
        k = Wall(self.r, self.p(0, 0, .03), 0)
        k.M = self.M
        k.papers(a, b, n, w * .92, h * .9)

    def map(self, a, b, w, h):
        """The valley as somebody once drew it: ridges, the lake, woods, houses. Rolled a little at the foot."""
        r = self.r.rnd
        self.box(a, b + h / 2 + .02, .03, (w + .14, .05, .05), P.WOOD)
        self.box(a, b - h / 2 - .02, .04, (w + .14, .05, .05), P.WOOD)
        self.rect(a, b, w, h, P.lin("#EBD9B4"), .02)
        f = lambda u, v: (a + u * w / 2, b + v * h / 2)
        self.poly([f(x, y) for x, y in ((-.95, .35), (-.5, .2), (-.1, .42), (.4, .25), (.95, .45), (.95, .95), (-.95, .95))], P.lin("#C3B2B8"), .026)
        for x, y, s in ((-.62, .42, .26), (-.22, .55, .34), (.3, .48, .3), (.7, .6, .28)):
            self.poly([f(x - s * .7, y), f(x + s * .7, y), f(x + .04, y + s)], P.lin("#9C8FA6"), .030)
            self.poly([f(x - .02, y + s * .55), f(x + s * .25, y + s * .62), f(x + .04, y + s)], PAPER, .034)
        self.poly([f(math.cos(t) * .42 + .08, math.sin(t) * .26 - .2) for t in np.arange(8) * PI / 4], P.lin("#8DBBC2"), .026)
        for x, y in ((-.72, -.3), (-.6, -.5), (-.8, -.6), (.7, -.62)):
            self.poly([f(x - .07, y), f(x + .07, y), f(x, y + .2)], P.lin("#6E8E7C"), .026)
        for x, y in ((.62, -.05), (.72, -.32), (-.1, -.72), (-.35, .2)):
            self.rect(*f(x, y), .045, .045, P.EMBER, .036)

    def coat(self, a, b, col, L=.95, scarf=None):
        """On its hook: shoulders pulled up to one point, sleeves hanging."""
        self.box(a, b + .02, .05, (.05, .05, .1), P.CHARCOAL)
        rr = lambda y, w, d, z: [self.p(a + w * math.cos(t), b + y, z + d * math.sin(t)) for t in np.arange(6) * PI / 3]
        self.r.m.loft([np.array(rr(-L, .25, .09, .11)), np.array(rr(-L * .45, .19, .08, .11)), np.array(rr(-.16, .20, .07, .10)), np.array(rr(.0, .05, .04, .08))],
                      [P.mix(col, P.SHADOW, .25), col, col, P.mix(col, CREAM, .2)], smooth=False)
        for s in (-1, 1):
            self.r.m.tube([self.p(a + s * .19, b - .17, .10), self.p(a + s * .27, b - L * .68, .12)], [.065, .055], P.mix(col, P.SHADOW, .15), 4, smooth=False)
        if scarf is not None:
            self.box(a + .07, b - .30, .19, (.09, .52, .03), scarf, 4)

    def clock(self, a, b, R, hour, minute):
        n = 12
        c = lambda rad, z: np.array([self.p(a + rad * math.cos(2 * PI * i / n), b + rad * math.sin(2 * PI * i / n), z) for i in range(n)])
        self.r.m.loft([c(R * 1.16, .0), c(R * 1.16, .07), c(R, .09)], [P.WOOD, P.WOOD, P.BRASS], smooth=False, cap0=False, cap1=False)
        i0 = self.r.m.add_v(c(R, .06))
        self.r.m.add_f(list(range(i0, i0 + n)), PAPER, 0)
        for k in range(12):
            t = PI / 6 * k
            self.rect(a + .84 * R * math.sin(t), b + .84 * R * math.cos(t), .022, .05 if k % 3 else .085, P.CHARCOAL, .066, -math.degrees(t))
        for t, L, w in ((PI / 6 * (hour + minute / 60), .50, .034), (PI / 30 * minute, .74, .022)):
            self.rect(a + L / 2 * R * math.sin(t), b + L / 2 * R * math.cos(t), w, L * R, P.CHARCOAL, .072, -math.degrees(t))

    def frost(self, a0, a1, b0, b1, wood, reach=.30):
        """A pane that broke: the night stands in the hole, cracks run to the frame, and snow lies on the sill and has run down the wall."""
        r = self.r.rnd
        W, H = a1 - a0, b1 - b0
        # something came through it, low: a hole with teeth, and the cracks that ran from it to the frame
        o, dark = (a0 + W * .56, b0 + H * .36), P.lin("#46557F")
        ends = [(1.02, .52), (.90, 1.0), (.34, 1.02), (-.02, .66), (.0, .10), (.80, .0)]
        k = [math.atan2(b0 + H * v - o[1], a0 + W * u - o[0]) for u, v in ends]
        hub = [(o[0] + W * .25 * q * math.cos(t), o[1] + H * .17 * q * math.sin(t)) for t, q in ((((k[i] + k[(i + 1) % 6] + (2 * PI if k[(i + 1) % 6] < k[i] else 0)) / 2), (1.05, .95, 1.0, .95, 1.05, 1.0)[i]) for i in range(6))]
        self.poly(hub, dark, -.004)
        for i, (u, v) in enumerate(ends):
            self.poly([hub[i - 1], (o[0] + (a0 + W * u - o[0]) * .52, o[1] + (b0 + H * v - o[1]) * .52), hub[i]], dark, -.004)
            m = (o[0] + (a0 + W * u - o[0]) * .45, o[1] + (b0 + H * v - o[1]) * .45)
            n = np.array([-math.sin(k[i]), math.cos(k[i])]) * .009
            self.poly([(m[0] - n[0], m[1] - n[1]), (a0 + W * u, b0 + H * v), (m[0] + n[0], m[1] + n[1])], dark, -.003)
        self.box((a0 + a1) / 2, b0 + .045, .07, (W * 1.05, .10, .15), P.SNOW, taper=(.86, .5))
        # what melted once and froze again under the sill
        for u, w, L in ((.18, .10, .8), (.42, .13, 1.15), (.72, .09, .65)):
            x, L = a0 + W * u, L * reach * r.uniform(.9, 1.1)
            self.poly([(x - W * w, b0 - .05), (x + W * w * .2, b0 - .05 - L), (x + W * w, b0 - .05)], P.mix(FROST, wood, .30), .020, .16)

    def sketch(self, a, b, w, h, turn, near):
        """A page out of a drawing book: the lake, and the tall one on it. near: 0 far out, 1 it fills the page."""
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        f = lambda x, y: (a + x * w / 2 * c - y * h / 2 * s, b + x * w / 2 * s + y * h / 2 * c)
        self.rect(a, b, w, h, P.mix(PAPER, PAPER_OLD, .3 * near), .012, turn)
        dark, k, y = P.mix(P.lin("#5B5670"), P.lin("#2A2838"), near), .13 + .52 * near, -.35 - .55 * near
        self.poly([f(-.86, -.42), f(.86, -.42), f(.86, -.36), f(-.86, -.36)], P.lin("#9AA3B8"), .016)
        self.poly([f(-k * .55, y), f(k * .55, y), f(k * .30, y + k * 1.9), f(-k * .30, y + k * 1.9)], dark, .020)
        self.poly([f(-k * .16, y + k * 1.85), f(k * .16, y + k * 1.85), f(0, y + k * 2.45)], dark, .020)
        for g in (-1, 1):
            q = [(k * .08, 2.2), (k * .66, 2.75), (k * .72, 3.35), (k * .52, 2.85)]
            q = [f(g * x, y + k * v) for x, v in q]
            self.poly(q if g > 0 else q[::-1], dark, .020)


# ---- things that stand and lie ------------------------------------------
def rug(r, c, w, d, cols, yaw=0, bands=3):
    """Woven: a border, stripes and a row of diamonds. Flat enough to walk on."""
    R, c = rot("y", yaw), np.asarray(c, float)

    def flat(pts, col, y):
        i = r.m.add_v([c + R @ np.array([x, y, z]) for x, z in pts])
        r.m.add_f(list(range(i, i + len(pts))), col, 0)
    rect = lambda x, z, a, b, col, y: flat([(x - a / 2, z + b / 2), (x + a / 2, z + b / 2), (x + a / 2, z - b / 2), (x - a / 2, z - b / 2)], col, y)
    rect(0, 0, w, d, cols[0], .012)
    rect(0, 0, w - .22, d - .22, cols[1], .017)
    rect(0, 0, w - .42, d - .42, cols[2], .022)
    n = max(3, int(w / .55))
    for i in range(n):
        x = -(w - .7) / 2 + (w - .7) * i / (n - 1)
        flat([(x - .15, 0), (x, d * .22), (x + .15, 0), (x, -d * .22)], cols[0] if i % 2 else cols[1], .027)
    for s in (-1, 1):
        rect(s * (w / 2 + .035), 0, .07, d * .96, cols[2], .010)


def round_rug(r, c, rs, cols, n=14):
    for i, (rad, col) in enumerate(zip(rs, cols)):
        q = r.m.add_v(ring(np.asarray(c, float) + [0, .012 + .005 * i, 0], rad, rad, n))
        a, b, d = r.m.v[q], r.m.v[q + 1], r.m.v[q + 2]
        f = list(range(q, q + n))
        r.m.add_f(f if np.cross(b - a, d - a)[1] > 0 else f[::-1], col, 0)


def disc(r, c, rad, h, col, n=8, top=None, taper=1.0):
    r.m.loft([ring(np.asarray(c, float), rad, rad, n), ring(np.asarray(c, float) + [0, h, 0], rad * taper, rad * taper, n)], [col, col], smooth=False, cap0=False, capcol=top)


def cup(r, c, col=P.IVORY, M=None, h=.10, rad=.045):
    c = np.asarray(c, float)
    M = np.eye(3) if M is None else M
    p = lambda rr, y: np.array([c + M @ np.array([rr * math.cos(t), y, rr * math.sin(t)]) for t in -np.arange(6) * PI / 3])
    r.m.loft([p(rad * .8, 0), p(rad, h)], [col, col], smooth=False, capcol=P.lin("#6E4A3C"))
    r.m.box(c + M @ np.array([rad + .02, h * .5, 0]), (.035, h * .5, .015), col, M)


def plate(r, c, food=None):
    disc(r, c, .07, .02, P.PORCELAIN, 8, taper=1.75)
    if food is not None:
        r.m.box(np.asarray(c, float) + [.02, .035, .0], (.10, .035, .07), food, rot("y", 30), (.7, .7))


def candle(r, c, h=.07):
    disc(r, c, .055, .015, P.BRASS, 6)
    disc(r, np.asarray(c, float) + [0, .015, 0], .02, h, P.IVORY, 5)


def books(r, c, n, yaw=0):
    y = 0
    for i in range(n):
        h = r.rnd.uniform(.03, .055)
        r.m.box(np.asarray(c, float) + [0, y + h / 2, 0], (r.rnd.uniform(.17, .22), h, r.rnd.uniform(.22, .28)), r.rnd.choice((P.EMBER, P.TEAL_LIGHT, P.OCHRE, P.NAVY_LIGHT, CREAM)), rot("y", yaw + r.rnd.uniform(-14, 14)))
        y += h


def sheet(r, c, w, d, yaw=0, col=PAPER, lines=2):
    R, c = rot("y", yaw), np.asarray(c, float)
    for x, z, a, b, k, y in [(0, 0, w, d, col, .006)] + [(-.02, -d * .28 + i * d * .22, w * .62, .014, INK, .010) for i in range(lines)]:
        i0 = r.m.add_v([c + R @ np.array([x + s * a / 2, y, z + t * b / 2]) for s, t in ((-1, 1), (1, 1), (1, -1), (-1, -1))])
        r.m.add_f([i0, i0 + 1, i0 + 2, i0 + 3], k, 0)


def reel(r, c, rad=.15, M=None, tape=P.lin("#7A5548")):
    """A spool of tape: two pale flanges with the dark winding between them."""
    c, M = np.asarray(c, float), np.eye(3) if M is None else M
    p = lambda rr, y: np.array([c + M @ np.array([rr * math.cos(t), y, rr * math.sin(t)]) for t in -np.arange(8) * PI / 4])
    r.m.loft([p(rad, 0), p(rad, .012), p(rad * .86, .012), p(rad * .86, .04), p(rad, .04), p(rad, .052)], [P.STEEL_LIGHT, P.STEEL_LIGHT, tape, tape, P.STEEL_LIGHT, P.STEEL_LIGHT], smooth=False, cap0=False)
    i = r.m.add_v(p(rad * .32, .056))
    r.m.add_f(list(range(i, i + 8)), P.EMBER, 0)


def reels(r, c, n, rad=.15):
    """A stack: only the topmost shows its face, so the ones below are rim and winding."""
    c = np.asarray(c, float)
    for i in range(n):
        o, k, tape = c + [r.rnd.uniform(-.02, .02), .054 * i, r.rnd.uniform(-.02, .02)], rad * r.rnd.uniform(.9, 1.0), P.mix(P.lin("#7A5548"), P.lin("#A07358"), r.rnd.random())
        if i == n - 1:
            reel(r, o, k, tape=tape)
        else:
            r.m.loft([ring(o + [0, h, 0], k * w, k * w, 8) for w, h in ((1, 0), (1, .017), (.85, .055))], [P.STEEL_LIGHT, P.STEEL_LIGHT, tape], smooth=False, cap0=False, cap1=False)


def cable(r, pts, rad=.022, col=P.lin("#4A4A5E")):
    r.m.tube(pts, [rad] * len(pts), col, 3, smooth=False)


def fallen(r, c, yaw):
    """A chair on its back."""
    t = B(1)
    t.chair((0, 0, 0))
    M = rot("y", yaw) @ rot("x", -90)
    r.m.merge(t.m, M, np.asarray(c, float) + [0, .21, 0])
    r.collide(np.asarray(c, float) + M @ np.array([0, .45, 0]) + [0, .15, 0], (.44, .28, .9), rot("y", yaw))


def boots(r, c, yaw=0, col=P.LEATHER_LIGHT):
    R, c = rot("y", yaw), np.asarray(c, float)
    for s, t in ((-.09, 0), (.09, 9)):
        M = R @ rot("y", t)
        o = c + R @ np.array([s, 0, 0])
        r.m.box(o + M @ np.array([0, .05, .05]), (.11, .10, .28), col, M, (.9, .8))
        r.m.box(o + M @ np.array([0, .21, -.03]), (.11, .24, .12), P.mix(col, P.WOOD_PALE, .3), M)


def logs(r, c, n, L=.5, yaw=0):
    R, c = rot("y", yaw), np.asarray(c, float)
    k, row, y = 0, 3, .07
    while k < n:
        for i in range(row):
            if k == n:
                break
            o = c + R @ np.array([(i - (row - 1) / 2) * .15, y, 0])
            d = R @ np.array([0, 0, L / 2])
            r.m.tube([o - d, o + d], [.072, .072], P.WOOD, 5, smooth=False, phase=k)
            k += 1
        row, y = max(1, row - 1), y + .125


def drift(r, c, rx, rz, h):
    """Snow that came in."""
    c = np.asarray(c, float)
    a = np.arange(7) * 2 * PI / 7
    lo = r.m.add_v([c + [math.cos(-t) * rx * r.rnd.uniform(.8, 1.15), .006, math.sin(-t) * rz * r.rnd.uniform(.8, 1.15)] for t in a])
    top = r.m.add_v([c + [.0, h, .0]])
    g = r.m.sg()
    for i in range(7):
        r.m.add_f([lo + i, lo + (i + 1) % 7, top], [P.SNOW_DEEP, P.SNOW_DEEP, P.SNOW], g)


def sack(r, c, s=.3, col=P.lin("#CDB08A"), yaw=0):
    c = np.asarray(c, float)
    f = lambda y, k, q=0: ring(c + [q, y, 0], s * k, s * k * .8, 6, phase=math.radians(yaw))
    r.m.loft([f(0, .9), f(s * .7, 1.05), f(s * 1.5, .8), f(s * 1.85, .28, .03), f(s * 2.1, .4, .05)], [P.mix(col, P.SHADOW, .25), col, col, P.WOOD, col], smooth=False, cap0=False)


# ---- the four rooms ------------------------------------------------------
def cabin(r, y):
    """Aksel's. Supper was laid for two; one plate is clean."""
    L, K, S, F = Wall(r, (-3.12, y, 0), 90), Wall(r, (0, y, -2.72), 0), Wall(r, (3.12, y, 0), -90), Wall(r, (0, y, 2.72), 180)
    t = y + .78
    rug(r, (0, y, .55), 2.5, 1.7, (P.EMBER, CREAM, P.lin("#B98A72")), 4)
    # the table: a journal lies in the middle of it (the game puts it there)
    plate(r, (-2.18, t, -1.6), P.lin("#B0713F"))
    plate(r, (-1.18, t, -1.62))
    cup(r, (-2.05, t, -1.88), P.TEAL_LIGHT)
    cup(r, (-1.36, t + .045, -1.36), P.TEAL_LIGHT, rot("y", 40) @ rot("z", 90))          # tipped over
    for x in (-2.33, -1.02):
        r.m.box((x, t + .008, -1.6), (.018, .012, .18), P.STEEL_LIGHT, rot("y", 6))
    disc(r, (-1.72, t, -1.92), .12, .13, P.CHARCOAL, 8, P.lin("#A8683C"), 1.05)
    r.m.tube([(-1.72, t + .1, -1.92), (-1.56, t + .28, -1.98)], [.012, .012], P.WOOD_PALE, 4)
    candle(r, (-1.45, t, -1.9), .03)
    r.chair((-2.76, y, -1.62), 90)
    fallen(r, (-.72, y, -1.42), 62)
    # walls
    K.map(-2.05, 1.62, 1.35, .86)
    K.papers(-.98, 1.6, 3, .55, .5)
    L.coat(.72, 1.78, P.lin("#5E8784"), 1.0, P.EMBER_LIGHT)
    L.coat(1.28, 1.74, P.lin("#A07B58"), .8)
    boots(r, (-2.86, y, -.55), 80)
    # the pane that broke, over the trunk
    L.frost(-1.08, -.43, .92, 1.40, HONEY[0])
    drift(r, (-2.86, y, .82), .24, .45, .13)
    # stove corner: wood, kettle, socks on a line
    logs(r, (2.78, y, 1.42), 9, .5, 90)
    r.collide((2.78, y + .2, 1.42), (.5, .4, .5))
    disc(r, (2.62, y + .905, .22), .10, .13, P.lin("#5C6E86"), 7, taper=.7)
    r.m.tube([(2.62, y + .97, .30), (2.62, y + 1.05, .41)], [.022, .014], P.lin("#5C6E86"), 4)
    r.m.tube([(3.0, y + 1.95, -.55), (2.55, y + 1.88, .35), (3.0, y + 1.95, 1.08)], [.008] * 3, CREAM, 3)
    for z, x, c in ((-.18, 2.80, P.EMBER_LIGHT), (.02, 2.71, P.EMBER_LIGHT), (.72, 2.72, CREAM)):
        r.m.box((x, y + 1.74, z), (.03, .28, .10), c, None, (1, 1))
        r.m.box((x - .03, y + 1.61, z), (.10, .08, .10), c)
    # over the bunk: the same drawing, night after night, and each night he drew it nearer. One has come down
    for a, b, w, h, turn, near in ((-2.42, 1.62, .24, .30, 4, .0), (-2.05, 1.66, .25, .31, -5, .14), (-1.68, 1.60, .26, .33, 3, .34), (-1.28, 1.66, .28, .36, -3, .62), (-.84, 1.62, .32, .42, 6, 1.0)):
        S.sketch(a, b, w, h, turn, near)
    sheet(r, (1.72, y + .012, -.72), .26, .32, 24, PAPER, 0)
    r.m.box((1.76, y + .030, -.44), (.012, .012, .17), P.CHARCOAL, rot("y", 58))
    K.box(2.55, 1.35, .10, (.9, .03, .2), P.WOOD_PALE)
    books(r, (2.40, y + 1.365, -2.61), 3, 90)
    candle(r, (2.85, y + 1.365, -2.60), .05)
    # skis by the window, a lamp on its sill
    for a, s in ((-2.62, -3), (-2.78, 2)):
        F.box(a, .98, .10, (.09, 1.95, .025), P.mix(P.OCHRE, CREAM, .25), s)
    F.box(-1.05, .90, .10, (.12, .03, .12), P.BRASS)
    F.box(-1.05, 1.03, .10, (.09, .18, .09), P.lin("#F6D9A8"), taper=(.8, .8))
    # the window behind the bookcase used to be hidden; now a jar and a feather stand in it
    K.box(.02, .92, .06, (1.3, .03, .16), P.WOOD_PALE)
    disc(r, (-.25, y + .935, -2.66), .05, .13, P.TEAL_LIGHT, 6)
    disc(r, (.32, y + .935, -2.66), .06, .09, P.OCHRE, 6)


def storage(r, y):
    """Soren's. Everything is counted, twice."""
    L, K, S, F = Wall(r, (-3.72, y, 0), 90), Wall(r, (0, y, -2.52), 0), Wall(r, (3.72, y, 0), -90), Wall(r, (0, y, 2.52), 180)
    t = y + .78
    rug(r, (.55, y, 1.25), 1.7, 1.05, (P.TEAL_LIGHT, CREAM, P.lin("#8FA79E")), -3)
    # the desk: scales, a cup, bills on a spike
    c = np.array([1.75, t, -1.55])
    disc(r, c, .10, .03, P.BRASS, 6)
    r.m.tube([c + [0, .03, 0], c + [0, .38, 0]], [.014, .012], P.BRASS, 4)
    r.m.box(c + [0, .37, 0], (.44, .02, .02), P.BRASS, rot("z", 7))
    for s, h in ((-1, .10), (1, .16)):
        disc(r, c + [s * .21, h, 0], .06, .02, P.BRASS, 7, taper=1.5)
        r.m.tube([c + [s * .21, h + .02, 0], c + [s * .21, .37 + s * .026, 0]], [.004, .004], P.BRASS, 3)
    cup(r, (2.95, t, -1.25), P.EMBER_LIGHT)
    for i, (x, z, q) in enumerate(((2.72, -1.68, 12), (2.80, -1.62, -9), (2.02, -1.22, 20))):
        sheet(r, (x, t + .004 * i, z), .2, .27, q)
    books(r, (3.0, t, -1.72), 3)
    # above it: bills, a price list, a slate with tallies
    K.board(2.35, 1.72, 1.25, .72, 6)
    S.box(1.55, 1.55, .02, (.62, .82, .04), P.WOOD)
    S.rect(1.55, 1.55, .52, .72, P.lin("#5D6C78"), .043)
    for row in range(4):
        for k in range(5 if row < 3 else 3):
            S.rect(1.36 + k * .075, 1.80 - row * .16, .012, .10, PAPER, .047, 0 if k < 4 else 0)
        if row < 3:
            S.rect(1.50, 1.80 - row * .16, .36, .012, PAPER, .049, 16)
    # one bay he keeps himself: the same tin over and over, the same hand's breadth apart, every label to the front. Somebody has turned one of them round
    for i in range(4):
        h = y + .32 + (2.1 - .35) * i / 3
        for k in range(3):
            r.m.box((-.98 + k * .58, h - .022, -2.192), (.16, .062, .008), PAPER)
        for k in range(8):
            c, R = np.array([-1.155 + k * .216, h, -2.32]), rot("y", 138 if (i, k) == (2, 5) else 0)
            v = [c + R @ np.array(p) for p in ((-.062, 0, .06), (.062, 0, .06), (.062, .19, .06), (-.062, .19, .06), (-.062, 0, -.06), (.062, 0, -.06), (.062, .19, -.06), (-.062, .19, -.06))]
            for q, col in (((0, 1, 2, 3), P.TEAL), ((3, 2, 6, 7), P.STEEL_LIGHT), ((1, 5, 6, 2), P.TEAL), ((4, 0, 3, 7), P.TEAL)) + ((((5, 4, 7, 6), P.TEAL),) if (i, k) == (2, 5) else ()):
                if i < 3 or col is not P.STEEL_LIGHT:
                    r.quad(*[v[j] for j in q], col)
            r.quad(*[c + R @ np.array(p) for p in ((-.045, .05, .062), (.045, .05, .062), (.045, .14, .062), (-.045, .14, .062))], CREAM)
    # hooks along the beam, all hanging the same way though the air is still
    for k in range(7):
        x = -.95 + k * .24
        r.m.tube([(x, y + 2.57, -1.3), (x + .05, y + 2.36, -1.3), (x + .12, y + 2.30, -1.3), (x + .15, y + 2.37, -1.3)], [.010] * 4, P.CHARCOAL, 3, smooth=False, cap0=False)
    # tools on a board, right of the door
    F.box(-2.65, 1.52, .02, (1.75, .95, .04), P.lin("#C9A078"))
    for a, h, kind in ((-3.30, 1.62, "saw"), (-2.85, 1.60, "axe"), (-2.45, 1.62, "hammer"), (-2.05, 1.60, "tongs")):
        if kind == "saw":
            F.poly([(a - .14, h + .28), (a - .05, h - .32), (a + .02, h - .32), (a + .14, h + .28)], P.STEEL_LIGHT, .055)
            F.box(a, h + .30, .06, (.26, .10, .04), P.EMBER)
        elif kind == "tongs":
            for s in (-1, 1):
                F.box(a + s * .04, h - .06, .06, (.03, .55, .03), P.STEEL, s * 7)
        else:
            F.box(a, h - .06, .06, (.04, .62, .035), P.WOOD)
            F.box(a + (.05 if kind == "axe" else 0), h + .24, .065, (.22, .16 if kind == "axe" else .08, .05), P.STEEL_LIGHT)
    # snowshoes and a coil of rope on the right wall
    for a in (-.95, -1.32):
        n = 8
        o = [S.p(a + .13 * math.cos(q), 1.55 + .36 * math.sin(q), .05) for q in np.arange(n + 1) * 2 * PI / n]
        r.m.tube(o, [.016] * (n + 1), P.WOOD_PALE, 3, smooth=False, cap0=False, cap1=False)
        for b in (1.40, 1.55, 1.70):
            S.box(a, b, .05, (.24, .018, .012), P.LEATHER_LIGHT)
    for k in range(3):
        o = [S.p(-2.05 + (.17 - .02 * k) * math.cos(q), 1.5 + (.23 - .02 * k) * math.sin(q), .05 + .035 * k) for q in np.arange(9) * PI / 4]
        r.m.tube(o, [.022] * 9, P.lin("#D9BE90"), 3, smooth=False, cap0=False, cap1=False)
    # sacks by the crates
    sack(r, (-3.25, y, 2.05), .29, yaw=10)
    sack(r, (-3.30, y, 1.05), .25, P.lin("#BFA98C"), 40)
    r.collide((-3.27, y + .3, 1.55), (.6, .6, 1.4))
    # frost at the back window over the low shelf; onions and a lantern from the beam
    L.frost(-.44, .09, 1.02, 1.42, PAINTED[0], .24)
    for x, z in ((-1.9, 1.3), (-2.2, 1.3), (-1.55, 1.3)):
        r.m.tube([(x, y + 2.6, z), (x, y + 2.42, z)], [.008, .008], CREAM, 3)
        for k in range(3):
            r.m.blob((x + .035 * (-1) ** k, y + 2.40 - .085 * k, z), .055, P.lin("#D59A5A"), 5, 3, smooth=False)
    L.coat(-1.95, 1.72, P.lin("#7C86A8"), .95)
    boots(r, (-.62, y, 2.28), 175)
    # coal bucket and logs at the stove
    logs(r, (3.36, y, 1.85), 6, .5, 90)
    disc(r, (2.78, y, 1.45), .13, .24, P.STEEL, 7, P.CHARCOAL, 1.25)


def relay(r, y):
    """Mira's. Five people sat here; one got up in a hurry."""
    L, K, S, F = Wall(r, (-6.52, y, 0), 90), Wall(r, (0, y, -3.62), 0), Wall(r, (6.52, y, 0), -90), Wall(r, (0, y, 3.46), 180)
    K.o[2] = -3.46
    t = y + .78
    rug(r, (.2, y, .95), 3.6, 1.7, (P.EMBER, P.lin("#D9B08A"), P.lin("#9C5A4A")), 0)
    # the long table by the window: four chairs drawn up, the fifth pushed back
    r.table((-3.9, y, 2.45), (1.7, .78, .9), P.WOOD)
    for x, z, a in ((-4.35, 1.88, 4), (-3.45, 1.86, -5), (-4.32, 3.06, 178), (-3.5, 3.08, 184)):
        r.chair((x, y, z), a)
    r.chair((-2.36, y, 1.72), -58)
    for x, z, c in ((-4.45, 2.2, P.EMBER_LIGHT), (-3.55, 2.22, CREAM), (-4.4, 2.72, P.TEAL_LIGHT), (-3.62, 2.70, P.OCHRE), (-3.12, 2.42, P.IVORY)):
        cup(r, (x, t, z), c)
    disc(r, (-3.98, t, 2.45), .10, .16, P.lin("#8FA3B8"), 8, taper=.75)
    r.m.tube([(-3.9, t + .06, 2.45), (-3.78, t + .15, 2.45)], [.02, .013], P.lin("#8FA3B8"), 4)
    for x, z, a in ((-4.12, 2.28, 10), (-3.8, 2.62, -14), (-4.05, 2.66, 60)):
        sheet(r, (x, t, z), .09, .13, a, CREAM, 0)          # a hand of cards nobody finished
    for x, z, a in ((-2.0, 2.3, 30), (-1.75, 1.95, -50), (-2.6, 2.35, 80)):          # what fell when the chair went back
        sheet(r, (x, y, z), .2, .28, a)
    # the recorder ran to the end of its reel and went on turning; nobody came to stop it. The tape lies where it fell, as far as the rug
    way = [(-.02, 1.60, -2.76), (.06, .95, -2.70), (.10, .02, -2.62), (-.12, .016, -2.30), (.22, .02, -2.05), (.52, .016, -1.78), (.30, .02, -1.42), (-.10, .016, -1.22), (-.30, .02, -.86), (.05, .016, -.52), (.46, .02, -.34), (.38, .03, .10), (-.12, .034, .42)]
    for (a, b_) in zip(way, way[1:]):
        a, b_ = np.array(a) + [0, y, 0], np.array(b_) + [0, y, 0]
        n = np.cross(UP if abs(b_[1] - a[1]) < .3 else np.array([0, 0, 1.]), b_ - a)
        n *= .022 / np.linalg.norm(n)
        i = r.m.add_v([a - n, a + n, b_ + n, b_ - n])
        r.m.add_f([i + 3, i + 2, i + 1, i], P.lin("#4A302B"), 0)
    # work tables: logs, headphones, reels
    for x, s in ((-2.2, 1), (2.6, -1)):
        reels(r, (x - s * .66, t, -2.95), 3, .15)
        sheet(r, (x + s * .30, t, -2.95), .24, .3, 8 * s)
        q = np.array([x + s * .66, t + .02, -2.78])
        a = np.arange(6) * PI / 5
        r.m.tube([q + [.10 * math.cos(k), .13 * math.sin(k), 0] for k in a], [.012] * 6, P.STEEL, 3, smooth=False)
        for k in (-1, 1):
            r.m.box(q + [k * .10, .02, 0], (.035, .08, .08), P.CHARCOAL)
    cup(r, (2.05, t, -2.62), P.TEAL_LIGHT)
    # stacked reels and boxes beside the recorders
    reels(r, (1.42, y, -3.15), 3, .19)
    r.m.box((-.98, y + .2, -3.12), (.5, .4, .45), P.lin("#C9A078"), rot("y", 5))
    reels(r, (-.98, y + .4, -3.12), 3, .16)
    # cables: from both consoles along the wall to the recorders, and up to the mast
    for s in (-1, 1):
        for k, d in enumerate((0, .09)):
            x0 = s * 6.15
            cable(r, [(x0, y + .5, -.55 - d), (x0 - s * .05, y + .05, -1.4 - d), (x0 - s * .15, y + .03, -2.6 - d), (s * (4.9 + .15 * k), y + .03, -3.36 + .05 * k), (s * 2.6, y + .05 + .03 * k, -3.38 + .03 * k), (.35 + s * .5, y + .06 + .1 * k, -3.36)],
                  .020, (P.lin("#55556B"), P.lin("#8A4A3E"), P.lin("#55556B"))[k])
    for k, x in enumerate((-.35, .1, .62, .95)):
        cable(r, [(x, y + 2.08, -3.2), (x + .05, y + 2.55, -3.3 + .06 * (k % 2)), (x * .4 + .2, y + 2.95, -3.32), (.3 + .04 * k, y + 3.14, -3.3)], .020, P.lin("#55556B"))
    # walls
    K.map(-3.05, 1.92, 1.5, .95)
    K.board(3.45, 1.95, 1.3, .8, 6)
    F.box(1.75, 1.86, .015, (1.5, .10, .03), P.WOOD)          # hooks for five; two coats, the rest went out
    for i in range(5):
        F.box(1.75 + (i - 2) * .3, 1.83, .05, (.035, .06, .08), P.CHARCOAL)
    F.coat(1.45, 1.80, P.lin("#8A6F9A"), .95)
    F.coat(2.35, 1.80, P.lin("#B07A4E"), .85, P.TEAL_LIGHT)
    boots(r, (-1.45, y, 3.22), 178)
    boots(r, (-2.0, y, 3.24), 184, P.lin("#7C86A8"))
    # one pane of the right-hand window is gone
    F.frost(-4.27, -3.33, 1.03, 2.17, PLASTER[0], .34)
    drift(r, (3.75, y, 3.2), .62, .26, .16)
    S.papers(2.55, 1.6, 3, .6, .5)
    L.papers(-2.6, 1.6, 3, .6, .5)
    # paint to the height of a hand, and a rail along it
    dado, rail = P.lin("#7FA3A0"), P.lin("#C9A078")
    for w, a0, a1 in ((K, -6.34, 6.34), (L, -3.4, 3.4), (S, -3.4, 3.4), (F, -6.34, -.95), (F, .95, 6.34)):
        w.rect((a0 + a1) / 2, .48, a1 - a0, .96, dado, .006)
        w.rect((a0 + a1) / 2, .975, a1 - a0, .05, rail, .009)


def archive(r, y, R):
    """The keepers' reading room under the broken dome. The clock stopped long ago and nobody has wound it."""
    inner = R - .42
    n = 14
    at = lambda k: Wall(r, (math.sin(2 * PI * k / n) * (inner * math.cos(PI / n) - .0), y, math.cos(2 * PI * k / n) * (inner * math.cos(PI / n) - .0)), math.degrees(2 * PI * k / n) + 180)
    t = y + .78
    round_rug(r, (0, y + .018, 0), (2.05, 1.9, 1.55, 1.42), (P.lin("#6E8FA0"), CREAM, P.lin("#8A6F9A"), P.lin("#B99CB0")))
    # wall k faces the middle; the door is 0, windows 2, 5, 9, 12, bookcases 7, 8 and the sides
    at(10).clock(0, 2.42, .30, 4, 40)
    at(6).map(0, 1.85, 1.25, .8)
    # a chart of the sky
    w = at(4)
    w.box(0, 2.0, .015, (1.2, 1.0, .03), P.WOOD)
    w.rect(0, 2.0, 1.1, .9, P.lin("#5B6C9A"), .034)
    for q0, q1 in ((.40, .385), (.26, .248)):
        a = np.arange(10) * 2 * PI / 10
        for i in range(10):
            u, v = a[i], a[(i + 1) % 10]
            w.poly([(q1 * math.cos(u), 2 + q1 * math.sin(u)), (q0 * math.cos(u), 2 + q0 * math.sin(u)), (q0 * math.cos(v), 2 + q0 * math.sin(v)), (q1 * math.cos(v), 2 + q1 * math.sin(v))], CREAM, .038)
    for x, z in ((-.2, .12), (-.05, .2), (.1, .1), (.2, -.08), (.06, -.2), (-.3, -.22), (.38, .28), (-.42, .3), (.42, -.3)):
        w.rect(x, 2 + z, .035, .035, P.lin("#FFE2A8"), .042, 45)
    at(1).coat(.1, 1.8, P.lin("#7C86A8"), 1.0, CREAM)
    at(13).papers(0, 1.65, 5, .8, .6)
    # tables: what the night shift left
    a, b = rot("y", 48), rot("y", -56)
    p = lambda x, z: np.array([-2.35, t, -2.15]) + a @ np.array([x, 0, z])
    q = lambda x, z: np.array([2.55, t, -1.75]) + b @ np.array([x, 0, z])
    books(r, p(-.62, -.15), 4, 40)
    candle(r, p(-.38, -.24), .04)
    sheet(r, p(.42, -.16), .3, .24, 60, PAPER_OLD, 3)
    cup(r, p(.62, .12), P.lin("#8FA3B8"))
    reels(r, q(.60, -.16), 5, .15)
    reels(r, q(-.60, -.18), 2, .15)
    sheet(r, q(-.35, .2), .2, .28, -40)
    r.chair((1.95, y, -1.12), 128)
    # the seat under the eyepiece, a coat thrown over its back, and the cup of whoever watched
    c = np.array([1.12, y, .54])
    r.chair(c, 244)
    r.m.box(c + rot("y", 244) @ np.array([0, .80, -.21]), (.50, .46, .10), P.lin("#7C86A8"), rot("y", 244), (.86, .8))
    # crates of reels on the floor between the bookcases
    for x, z, yaw, k in ((-.62, -3.62, 4, 4), (.12, -3.68, -6, 3)):
        r.m.box((x, y + .17, z), (.52, .34, .42), P.lin("#C9A078"), rot("y", yaw))
        reels(r, (x, y + .34, z), k, .17)
        r.collide((x, y + .28, z), (.52, .56, .42), rot("y", yaw))
    # the pane that gave way, with snow under it
    w = at(12)
    w.frost(-.36, -.02, 1.02, 1.58, LIMED[0], .32)
    c = w.p(0, 0, .28)
    drift(r, c, .5, .34, .17)
    # a ladder against the shelves; and under the clock that stopped, a blanket somebody slept in
    o = at(8)
    for s in (-.2, .2):
        r.beam(o.p(.95 + s, .0, .72), o.p(.95 + s, 2.35, .30), .05, .06, P.WOOD_PALE)
    for k in range(6):
        h = .3 + .36 * k
        r.beam(o.p(.75, h, .72 - .42 * h / 2.35), o.p(1.15, h, .72 - .42 * h / 2.35), .035, .035, P.WOOD_PALE)
    g = at(10)
    r.m.box(g.p(0, .10, .42), (1.5, .16, .62), P.lin("#8A9BC0"), g.M, (.97, .92), bevel=.04)
    r.m.box(g.p(-.18, .20, .43), (1.1, .07, .60), P.EMBER_LIGHT, g.M, (.96, .9))
    r.m.box(g.p(.58, .24, .40), (.30, .12, .42), P.PORCELAIN, g.M, (.8, .8))
