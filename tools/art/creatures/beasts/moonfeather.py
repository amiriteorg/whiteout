"""The moonfeather owl: 2.2 m on its perch, 9 m across in the air. Its body and folded wings are the owner's sheet, made a mesh with Tripo Studio and brought
down to a low one with its own picture (adopted/owl.*). The sheet shows no open wing: that one is built here, feather by feather, and painted from cards in the
same picture that carry the colours of the owl's own feathers. Perched, the open wings shrink into the body and the folded ones (bones fold_l/r) take their place.
Rig and clips come from the workshop in owl.py."""
import math
import numpy as np
from . import owl
from .kit import wmix, xf
from .sheeted import Painted, load, named, smooth as spread_out

BODY, SHINE, EYE, WING = range(4)
QUILL, SECOND, COVERT, SMALL, UNDER = range(5)                                  # the feather cards
ROWS, HALF = (0, .22, .50, .78, 1), (.30, .46, .50, .36, 0)                     # half the width of a feather along its length, as it is painted
CHEST = np.array([0, 1.42, .02])
ARM = [np.array(a, float) for a in ((.34, .10, .02), (1.28, .20, -.10), (2.42, .24, .16), (3.12, .22, .04), (3.70, .18, -.16))]     # shoulder, elbow, wrist, hand, end of the quills
JOINTS = dict(body=(0, 1.00, -.10), chest=CHEST, neck=(0, 1.62, .00), head=(0, 1.78, .06), jaw=(0, 1.78, .52), tail=(0, .86, -.42), tail_l=(.06, .84, -.45), tail_r=(-.06, .84, -.45),
              upper_leg=(.235, .88, -.10), lower_leg=(.235, .54, -.05), foot=(.245, .215, .16), seat=(0, 1.706, -.270), fold_l=(.46, 1.58, .0), fold_r=(-.46, 1.58, .0))
sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))


def bind(sk, d):
    """Weights of body and folded wings. The body is told apart by where it is: head, neck, chest, trunk and tail along the back, then the legs."""
    V, F, L = d["v"].astype(float), d["t"], d["l"]
    names = list(sk.names)
    W = np.zeros((len(V), len(names)))
    at = names.index
    x, y, z = V.T
    a = np.abs(x)
    line = y - (1.66 + .23 * (.50 - z))                                          # above it the head turns: from under the chin to the nape
    head = sm(-.09, .09, line)
    neck = sm(-.34, -.10, line) * (1 - head)
    rest = 1 - head - neck
    tail = sm(0, .34, (-.50 - z) + (1.05 - y) * .35) * rest * np.where((y < .45) & (z > -.42), 0, 1)
    chest = sm(1.02, 1.42, y + .25 * z) * (rest - tail)
    leg = sm(.80, .56, y) * sm(-.33, -.24, z) * np.where(y > .5, sm(.05, .12, a), 1) * (rest - tail - chest)
    shin = sm(.60, .46, y)
    foot = sm(.27, .20, y)
    W[:, at("head")], W[:, at("neck")], W[:, at("chest")] = head, neck, chest
    side = .40 * sm(.05, .30, a) * tail
    W[:, at("tail")] = tail - side
    for k, s in (("l", 1), ("r", -1)):
        on = x * s > 0
        W[:, at("tail_" + k)] = side * on
        W[:, at("upper_leg_" + k)] = leg * (1 - shin) * on
        W[:, at("lower_leg_" + k)] = leg * shin * (1 - foot) * on
        W[:, at("foot_" + k)] = leg * foot * on
    W[:, at("body")] = np.maximum(1 - W.sum(1), 0)
    stiff = (y < .20) & (z > -.33)
    W = spread_out(W, F, stiff, 5, .5)
    wing = np.zeros(len(V), bool)
    wing[F[L == WING].reshape(-1)] = True
    W[wing] = 0
    W[wing & (x > 0), at("fold_l")] = 1
    W[wing & (x < 0), at("fold_r")] = 1
    return named(W, names)


class Vane:
    """The left wing, open, in the flight frame (x out, y up, z ahead)."""

    def __init__(self, cards):
        self.cards, self.v, self.w, self.f, self.uv = cards, [], [], [], []

    def along(self, t):
        t = min(max(t, 0), 3.999)
        i = int(t)
        return ARM[i] + (ARM[i + 1] - ARM[i]) * (t - i)

    def bone(self, t):
        w = {"wing_l_1": 1.0}
        for i in (1, 2, 3):
            u = float(xf.sm(i - .22, i + .22, t))
            if u:
                w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, u)
        return w

    def flex(self, t, k):
        """Weight part-way towards the bone that lets the trailing edge bend."""
        if t < 1.6:
            n = {"wing_l_trail_1": 1.0} if t < 1 else wmix({"wing_l_trail_1": 1.0}, {"wing_l_trail_2": 1.0}, float(xf.sm(1.0, 1.6, t)))
        elif t < 2.25:
            n = {"wing_l_trail_2": 1.0}
        else:
            return self.bone(min(t + .6 * k, 3.9))
        return wmix(self.bone(t), n, k)

    def face(self, i, places, up):
        """A facet of corners i, looking to the side of up; places: (share of length, share of width) on a card, and the card."""
        a, b, c = (self.v[k] for k in i)
        if np.cross(b - a, c - a) @ up < 0:
            i, places = i[::-1], places[::-1]
        self.f.append(i)
        self.uv.append([self.cards[k][0] + self.cards[k][1] * u + self.cards[k][2] * w for u, w, k in places])

    def feather(self, t, long, wide, turn, lift, card, back=0.0, drop=.05, under=None, down=False, bend=.85, roof=.06, tilt=0.0):
        """One feather as the sheet draws it: a leaf of two planes on either side of its quill. under: the card of its other side; down: it hangs below the arm and is seen from there; tilt: degrees it leans
        over the front edge."""
        root = self.along(t) + [0, lift, -back]
        a = math.radians(turn)
        d, g = np.array([math.sin(a), 0, -math.cos(a)]), np.array([-math.cos(a), 0, -math.sin(a)])
        o = np.array([0, -1.0 if down else 1.0, 0])
        if tilt:
            q = math.radians(tilt)
            g, o = g * math.cos(q) + o * math.sin(q), o * math.cos(q) - g * math.sin(q)
        rows = []
        for u, h in zip(ROWS, HALF):
            c = root + d * long * u - np.array([0, drop * long * u * u, 0])
            w = self.flex(t, min(u, 1) * bend)
            n = len(self.v)
            if h == 0:
                self.v.append(c)
                self.w.append(w)
                rows.append(((n, u, .5),) * 3)
                continue
            self.v += [c - g * wide * h, c + o * roof * wide * (1 - .4 * u), c + g * wide * h]
            self.w += [w] * 3
            rows.append(((n, u, .5 - h), (n + 1, u, .5), (n + 2, u, .5 + h)))
        put = lambda c, up, *q: self.face([k[0] for k in q], [(k[1], k[2], c) for k in q], up)
        for p, q in zip(rows[:-1], rows[1:]):
            for i in (0, 1):
                if q[0][0] == q[2][0]:
                    put(card, o, p[i], p[i + 1], q[1])
                else:
                    put(card, o, p[i], p[i + 1], q[i + 1])
                    put(card, o, p[i], q[i + 1], q[i])
            if under is not None:
                put(under, -o, p[0], p[2], q[2])
                if q[0][0] != q[2][0]:
                    put(under, -o, p[0], q[2], q[0])

    def arm(self, ts, radii, card, sides=6):
        rings = []
        for t, (ry, rz) in zip(ts, radii):
            c = self.along(t) if t >= 0 else ARM[0] + [t, -.02, 0]
            n = len(self.v)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                self.v.append(c + [0, ry * math.cos(a), rz * math.sin(a)])
                self.w.append(self.bone(max(t, 0)))
            rings.append((n, c, t))
        for (a, ca, ta), (b, cb, tb) in zip(rings[:-1], rings[1:]):
            for k in range(sides):
                j = (k + 1) % sides
                out = self.v[a + k] + self.v[a + j] - 2 * ca
                q = [(a + k, .3, .4), (a + j, .3, .6), (b + j, .6, .6), (b + k, .6, .4)]
                low = UNDER if out[1] < -.02 else card
                self.face([x[0] for x in (q[0], q[1], q[2])], [(x[1], x[2], low) for x in (q[0], q[1], q[2])], out)
                self.face([x[0] for x in (q[0], q[2], q[3])], [(x[1], x[2], low) for x in (q[0], q[2], q[3])], out)


def open_wing(cards):
    """Three rows of leaves over the flight feathers, small pale ones on the shoulder and along the front edge, a lining underneath."""
    S = Vane(cards)
    S.arm([-.20, .45, 1, 1.5, 2.02, 2.6, 3.2], [(.10, .08), (.09, .07), (.08, .06), (.07, .05), (.06, .045), (.04, .03), (.015, .012)], SMALL, 5)
    for i in range(10):                                                          # primaries: a hand of separate fingers
        u = i / 9
        S.feather(2.0 + 1.92 * u ** .9, 1.50 - .12 * abs(u - .45) - .26 * u ** 4, .37 - .04 * u, 8 + 66 * u ** 1.15, .014 * (i % 2) - .012, QUILL, .02, under=UNDER)
    for i in range(9):                                                           # secondaries
        u = i / 8
        S.feather(.06 + 1.82 * u, 1.18 + .12 * math.sin(u * 2.6), .42, -4 + 11 * u, .014 * (i % 2) - .014, SECOND, .03, .08, under=UNDER)
    for row, (n, long, wide, lift, back, end, card) in enumerate(((10, .84, .43, .050, .02, 3.05, SECOND), (9, .58, .44, .090, .0, 2.85, COVERT), (8, .37, .42, .125, -.06, 2.7, SMALL))):
        for i in range(n):
            u = (i + .5 * (row % 2)) / (n - .5)
            t = -.02 + end * u
            S.feather(t, long * (1 - .12 * u), wide * (1 - .10 * u), -5 + 12 * u + 26 * max(0, t - 2.0), lift * (1 - .25 * u) + .012 * (i % 2), card, back, .12, bend=.7)
    for i in range(10):                                                          # along the front edge, one over the other, from the shoulder to the hand
        t = .02 + 3.1 * i / 9
        u = i / 9
        S.feather(t, .66 - .22 * u, .34 - .10 * u, 74 + 6 * u, .105 - .055 * u, SMALL if t < 1.9 else COVERT, -.075 + .03 * u, .03, bend=.3, tilt=38)
    for i, (n, long, wide, lift, back) in enumerate(((7, .78, .50, -.050, .02), (6, .46, .52, -.085, -.04))):          # the lining
        for k in range(n):
            t = .08 + 2.7 * (k + .5 * i) / (n - .5)
            S.feather(t, long, wide, -4 + 10 * k / n + 24 * max(0, t - 2), lift, UNDER, back, .02, down=True, bend=.5, roof=.05)
    return S


def build():
    d = load("owl")
    with owl.dressed(C0=CHEST, A=ARM, HOCK=12):
        sk = owl.Owl(joints=JOINTS)
        V, W, F, U = list(d["v"].astype(float)), bind(sk, d), list(d["t"]), list(d["uv"].astype(float))
        shine = [{SHINE: .95, EYE: .95}.get(int(k), 0.0) for k in d["l"]]
        wing = open_wing(d["cards"].astype(float))
        P = np.array([owl.f2m(*p) for p in wing.v])
        for s in (1, -1):
            n = len(V)
            V += list(P * [s, 1, 1])
            W += [w if s > 0 else {b.replace("wing_l", "wing_r"): q for b, q in w.items()} for w in wing.w]
            F += [[n + k for k in (f if s > 0 else f[::-1])] for f in wing.f]
            U += [np.array(u if s > 0 else u[::-1]) for u in wing.uv]
        shine += [0.0] * (2 * len(wing.f))
        S = Painted().adopt(V, W, F, U, shine, "owl")
        return sk, S, owl.clips(sk), dict(fly=15.0, soar=17.0, dive=28.0)


SPEC = dict(height=2.2, budget=8000, loops=["perch", "fly", "soar", "dive"], shots=["look", "ruffle", "takeoff", "land"], notes="fold_l/r and wing_l/r_1 swap by scale when the wings open; the lower leg bends backwards at the hock; seat faces +Z in every clip")
