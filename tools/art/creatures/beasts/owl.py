"""The moonfeather owl of docs/concept/turnaround-spirits.jpg: 2.2 m on its perch, 9 m across in the air. Its feathers lie as on the sheet, row by row (FOLDED, BACK, FRONT).
Perched, the spread wings shrink into the body and the folded ones (bones fold_l/r) take their place."""
from contextlib import contextmanager
from chars.pose import two_bone
from .quad import *
from .bird import plate
from .kit import _face, ride, wmix, math, FPS, Skel

TALL = 2.2
UP0 = 50.0                                   # elevation of the back in the rest pose
M = xf.rx(-UP0)                              # flight frame (x, up, forward) -> model
C0 = np.array([0, 1.30, .12])                # its origin: the chest joint
E3 = np.eye(3)
SLATE, SLATE1, SLATED, STONE, STONE1 = lin("#4F5162"), lin("#696B7E"), lin("#3A3B49"), lin("#85838C"), lin("#A5A2AB")
f2m = lambda *p: C0 + M @ np.array(p, float)
MIR = np.diag([-1.0, 1, 1])
A = [np.array(a, float) for a in ((.30, .10, .02), (1.28, .20, -.10), (2.42, .24, .16), (3.12, .22, .04), (3.70, .18, -.16))]     # shoulder, elbow, wrist, hand, end of the quills


@contextmanager
def dressed(**names):
    """Another owl in this one's workshop: its colours, axis and place of the chest hold for a while."""
    old = {k: globals()[k] for k in names}
    globals().update(names)
    try:
        yield
    finally:
        globals().update(old)


class Owl(Skel):
    def __init__(self, joints=None, reach=1.0, seat=True, level=0.0, droop=0.0):
        """joints: other places for some bones; reach: length of the wings; level, droop: degrees the body and the tail lie lower in the air."""
        self.seat, self.level, self.droop = seat, level, droop
        J = {"root": (0, 0, 0), "body": (0, .92, -.12), "chest": C0, "neck": (0, 1.58, .12), "head": (0, 1.76, .16), "jaw": (0, 1.75, .44), "tail": (0, .76, -.44), "tail_l": (.05, .74, -.47), "tail_r": (-.05, .74, -.47),
             "seat": f2m(0, .56, .06)}
        b = [("root", None), ("body", "root"), ("chest", "body"), ("neck", "chest"), ("head", "neck"), ("jaw", "head"), ("tail", "body"), ("tail_l", "tail"), ("tail_r", "tail"), ("seat", "chest")]
        for s, q in ((1, "l"), (-1, "r")):
            for n, p, j in (("upper_leg", "body", (.187, .84, -.10)), ("lower_leg", "upper_leg", (.172, .50, -.125)), ("foot", "lower_leg", (.200, .15, -.02))):
                b.append((n + "_" + q, p if p == "body" else p + "_" + q))
                J[n + "_" + q] = np.array((joints or {}).get(n, j)) * [s, 1, 1]
            p = "chest"
            for i in range(4):
                n = "wing_%s_%d" % (q, i + 1)
                b.append((n, p))
                J[n] = f2m(*(A[i] * [s, 1, 1] * reach))
                p = n
            for i, (x, z) in enumerate(((1.0, -.32), (2.1, -.20))):
                n = "wing_%s_trail_%d" % (q, i + 1)
                b.append((n, "wing_%s_%d" % (q, i + 1)))
                J[n] = f2m(s * x * reach, .16 * reach, z * reach)
            b.append(("fold_" + q, "chest"))
            J["fold_" + q] = f2m(s * .36, .10, .14)
        J.update({n: j for n, j in (joints or {}).items() if n in J})
        if not seat:
            b.remove(("seat", "chest"))
            del J["seat"]
        super().__init__(b, J)

    def solve(self, g, t, loop):
        """g(name) -> curve."""
        F = len(t)
        given, off = g, {"body.pitch": -self.level, "head.pitch": self.level, "tail.pitch": -self.droop}
        g = lambda n: given(n) + off[n] * np.clip(given("air"), 0, 1) if off.get(n) else given(n)
        r = {b: xf.ypr(g(b + ".yaw"), g(b + ".pitch"), g(b + ".roll")) for b in ("body", "chest", "neck", "head", "jaw", "tail")}
        r["root"] = np.broadcast_to(E3, (F, 3, 3))
        con = lambda m: M @ m @ M.T
        fold = np.clip(g("fold"), 0, 1)
        sc = {}
        for s, q in ((1, "l"), (-1, "r")):
            m = np.diag([s, 1.0, 1.0])
            side = lambda n: g(n) + g(n + "." + q)               # both wings, plus what only one does
            for i in (1, 2, 3, 4):
                o = xf.rz(side("w%d.up" % i)) @ xf.ry(side("w%d.sw" % i)) @ xf.rx(side("w%d.tw" % i))
                r["wing_%s_%d" % (q, i)] = con(m @ o @ m)
            for i in (1, 2):
                r["wing_%s_trail_%d" % (q, i)] = con(xf.rx(g("t%d" % i)))
            r["tail_" + q] = con(xf.ry(-s * g("fan"))) @ xf.rz(s * g("cup"))
            r["fold_" + q] = con(xf.rz(s * g("cloak")) @ xf.ry(-s * .5 * g("cloak")))
            sc["wing_%s_1" % q] = np.repeat(np.maximum(xf.sm(.75, .30, fold), .01)[:, None], 3, 1)
            sc["fold_" + q] = np.repeat(np.maximum(xf.sm(.30, .75, fold), .01)[:, None], 3, 1)
        pos = {"body": self.J["body"] + np.stack([g("x"), g("y"), g("z")], -1)}
        c = dict(t=t, rot=r, pos=pos, scale=sc, loop=loop)
        # legs: planted by IK, or carried
        G, X = r["body"], pos["body"]
        w = np.clip(g("air"), 0, 1)
        self.reach = 0
        for s, q in ((1, "l"), (-1, "r")):
            a, b, f = (self.J[n + "_" + q] for n in ("upper_leg", "lower_leg", "foot"))
            side = lambda n: g(n) + g(n + "." + q)
            root = X + xf.mv(G, a - self.J["body"])
            tgt = f + np.stack([0 * w, side("foot.y"), side("foot.z")], -1)
            la, lb = np.linalg.norm(b - a), np.linalg.norm(f - b)
            u, v, _, ext = two_bone(root, tgt, la, lb, np.broadcast_to(np.array([0, 0, -1.0]), (F, 3)), .985)
            self.reach = max(self.reach, float((ext * (1 - w)).max()))
            U = xf.between(xf.unit(b - a), u)
            L = xf.between(xf.unit(f - b), v)
            Ff = xf.rx(side("foot.pitch"))
            k1, k2, k3 = xf.rx(side("leg.a")), xf.rx(side("leg.b")), xf.rx(side("leg.c"))
            r["upper_leg_" + q] = xf.blend(xf.T(G) @ U, k1, w)
            r["lower_leg_" + q] = xf.blend(xf.T(U) @ L, k2, w)
            r["foot_" + q] = xf.blend(xf.T(L) @ Ff, k3, w)
        if self.seat:
            r["seat"] = np.broadcast_to(E3, (F, 3, 3))
            ride(self, c, "chest", "body", self.J["seat"], (0, .3, .55), 0.0, g("seat"), 1)
        c["reach"] = self.reach
        return c


# ---- the masses, in shares of the height: (x, y, z, half width, half depth)
TRUNK = [(0, .195, -.395, .080, .060), (0, .340, -.275, .150, .140), (0, .480, -.135, .205, .188), (0, .600, -.010, .212, .185), (0, .695, .055, .155, .115)]
CLOAK = [(0, .690, .018, .160, .108), (0, .600, -.028, .240, .172), (0, .480, -.140, .295, .200), (0, .310, -.290, .282, .175), (0, .155, -.415, .205, .120), (0, .040, -.540, .085, .045)]      # the outline with folded wings
AXIS = Q([(0, .86, .06), (0, .74, .02), (0, .62, -.04), (0, .48, -.14), (0, .31, -.30), (0, .14, -.44), (0, .03, -.55)])
# half cross-sections of the head from the bill back
FACE = [(.224, (0, .848), (.020, .846), (.032, .820), (.024, .792), (0, .782)), (.186, (0, .898), (.040, .888), (.068, .846), (.058, .786), (0, .762)), (.135, (0, .936), (.066, .922), (.116, .852), (.108, .776), (0, .735)),
        (.055, (0, .948), (.078, .928), (.134, .852), (.140, .764), (0, .715)), (-.030, (0, .912), (.072, .893), (.124, .826), (.140, .744), (0, .700)), (-.088, (0, .852), (.050, .838), (.092, .792), (.110, .726), (0, .700))]
LEG = [(.080, .350, -.060, .062, .090), (.078, .230, -.052, .047, .066), (.080, .135, -.030, .037, .046), (.086, .070, -.010, .038, .044)]

# the feathers as they lie on the sheet. s: seen from the side, places are (z, y); b: from behind, f: from the front, places are (x, y).
#   view, root, tip, width, layer (the higher lies on top), colour, bones
FOLDED = [("s", (-.050, .40), (-.262, .076), .138, 0, "L"), ("s", (.020, .45), (-.158, .150), .130, 0, "L"), ("s", (.075, .50), (-.050, .239), .100, 0, "L"),
          ("s", (-.090, .52), (-.272, .253), .125, 1, "L"), ("s", (.030, .58), (-.106, .333), .125, 1, "L"), ("s", (.125, .64), (.037, .411), .110, 2.2, "M"),
          ("s", (-.130, .63), (-.294, .392), .120, 2, "L"), ("s", (-.010, .69), (-.159, .439), .125, 2, "L"), ("s", (.090, .74), (-.028, .503), .120, 2, "B"), ("s", (.165, .68), (.110, .450), .090, 2.0, "M"),
          ("s", (-.240, .610), (-.392, .383), .138, 1.8, "L"), ("s", (-.235, .440), (-.398, .208), .145, .8, "L"), ("s", (-.215, .300), (-.392, .033), .138, -.2, "L"), ("s", (-.300, .270), (.048, .022, -.520), .125, -.6, "L"), ("s", (-.240, .260), (.085, .030, -.450), .120, -.9, "L"),
          ("s", (-.165, .73), (-.302, .542), .095, 3, "L"), ("s", (-.030, .80), (-.161, .603), .110, 3, "L"), ("s", (.110, .765), (.083, .600), .085, 4, "B"),
          ("b", (.115, .60), (.139, .341), .125, 1.5, "L"), ("b", (.120, .45), (.140, .184), .125, .5, "L"), ("b", (.095, .32), (.123, .054), .110, -.5, "L")]
BACK = [("b", (.030, .915), (.060, .662), .130, 3.4, "N"), ("b", (0, .80), (0, .551), .125, 2.4, "L"), ("b", (.110, .84), (.172, .559), .110, 2.8, "L"), ("b", (.062, .70), (.080, .428), .130, 1.8, "L"),
        ("b", (0, .59), (0, .309), .130, 1.2, "L"), ("b", (.045, .46), (.058, .180), .120, .8, "L"), ("b", (0, .31), (0, .004), .120, .2, "L")]
FRONT = [("f", (0, .805), (0, .688), .088, 6, "W"), ("f", (.050, .805), (.090, .738), .060, 5, "W"), ("f", (.085, .825), (.155, .722), .078, 5, "W"), ("f", (.125, .845), (.195, .738), .080, 4.0, "W"),
         ("f", (.065, .775), (.109, .645), .088, 4, "W"), ("f", (.115, .770), (.168, .640), .085, 3.8, "W"), ("f", (.140, .800), (.225, .655), .095, 3.6, "W"),
         ("f", (.060, .640), (.078, .450), .085, 2, "W"), ("f", (.105, .690), (.152, .440), .115, 2.9, "W"), ("f", (.075, .540), (.078, .327, .108), .125, 1, "W"), ("f", (.130, .560), (.160, .301, .030), .115, .5, "W"), ("f", (0, .500), (0, .257, .010), .165, 1.6, "W")]
#           root, middle, tip of a feather
TONES = dict(L=("#ADB3D2", "#C4CBEA", "#E4E0E8"), N=("#BCC2E2", "#C9D1F0", "#E6E1E8"), B=("#AEC5EC", "#BCD2F4", "#DCE1F0"), M=("#B4D4F4", "#B2EAF0", "#B8F8EA"), W=("#CBC6D2", "#DDD8DF", "#ECE7E7"), C=("#B6AFB0", "#D0C9C9", "#E4DDDC"), D=("#7C7A88", "#8D8B9A", "#A5A2AE"))
TONES = {k: [lin(c) for c in v] for k, v in TONES.items()}
QUILL = lin("#EDEAEE")
# which bone carries a feather of the body, by its height
HANG = [(.86, {"head": 1.0}), (.80, {"head": .4, "neck": .6}), (.73, {"neck": .5, "chest": .5}), (.62, {"chest": 1.0}), (.50, {"chest": .5, "body": .5}), (.42, {"body": 1.0}), (.34, {"body": .4, "tail": .6}), (.26, {"tail": 1.0})]


def plume(S, V, up, tone, w, quill=.04, skirt=None, under=False, em=0.0, light=.06):
    """One feather as the sheet draws it: a leaf of two planes on either side of a pale quill. V: ten corners, three across at the root, at its widest and near the tip,
    then the tip. skirt: the outer corners again, further in, for a thick edge. under: a flat underside instead."""
    V = Q(V, float)
    c = lambda k, q: np.clip(tone[k] * q, 0, 1)
    g = V[5] - V[3]
    a, b = (1 + light, 1 - light) if g @ Q([.15, -1.0, -.3]) > 0 else (1 - light, 1 + light)     # the upper half catches the light
    i = S.add_v(V, w)
    o = Q(up, float)
    e = em if isinstance(em, (list, tuple)) else (em, em, em)
    row = [tone[0], tone[1], (tone[1] + tone[2]) / 2, tone[2]]
    m = [(row[k] + row[k + 1]) / 2 for k in range(3)]
    for k, f, r in ((0, (0, 1, 4, 3), a), (0, (1, 2, 5, 4), b), (1, (3, 4, 7, 6), a), (1, (4, 5, 8, 7), b), (2, (6, 7, 9), a), (2, (7, 8, 9), b)):
        n = np.cross(V[f[1]] - V[f[0]], V[f[-1]] - V[f[0]])
        f = f if n @ o > 0 else f[::-1]
        S.add_f([i + x for x in f], [np.clip(row[x // 3] * r, 0, 1) for x in f], 0, e[k])
    if quill:
        wd = np.linalg.norm(g)
        h = xf.unit(g) * wd * quill
        q = lambda k, t: V[k] + o * wd * .012 + h * t
        P = Q([q(1, .5) * .5 + q(4, .5) * .5, q(1, -.5) * .5 + q(4, -.5) * .5, q(4, .42), q(4, -.42), q(7, .3), q(7, -.3), V[9]])
        j = S.add_v(P, w)
        for k, f in ((0, (0, 1, 3, 2)), (1, (2, 3, 5, 4)), (2, (4, 5, 6))):
            _face(S, j, P, [(f, mix(m[k], QUILL, .45))], o, e[k])
    if skirt is not None:
        P = np.concatenate([V[[3, 6, 9, 8, 5]], skirt])
        j = S.add_v(P, w)
        mid = V[4]
        for k in range(4):
            f = (k, k + 1, k + 6, k + 5)
            _face(S, j, P, [(f, m[min(2, 1 + (k in (1, 2)))] * .62)], P[list(f)].mean(0) - mid)
    if under:
        for k, f in ((0, (0, 2, 5, 3)), (1, (3, 5, 8, 6)), (2, (6, 8, 9))):
            _face(S, i, V, [(f, mix(m[k], TONES["D"][2], .45))], -o, e[k] * .8)


def plumage(S, net, rows, H, w, inner=None, quill=.04, step=.0052, tuck=0.0):
    """Lays feathers over the skin. Every corner is looked up on it, and every layer lies a little further out, so that no feather cuts another.
    step: how much further, in shares of the height; tuck: how much of that the roots and the thick edges reach back down to the skin."""
    def on(q, up):
        """The place on the skin over q, seen from the bird's axis."""
        A = AXIS * H
        t = np.clip(((q - A[:-1]) * (A[1:] - A[:-1])).sum(1) / ((A[1:] - A[:-1]) ** 2).sum(1), 0, 1)
        p = A[:-1] + (A[1:] - A[:-1]) * t[:, None]
        a = p[np.linalg.norm(p - q, axis=1).argmin()]
        d = xf.unit(q - a)
        h = skin_.ray(a + d * H, -d) or skin_.near(q)
        return a + d * (max((h[0] - a) @ d, np.linalg.norm(q - a) if free else 0) + up * H), d

    def place(v, p):
        if len(p) == 3:
            return Q(p) * H
        a, b = p
        o, d = (Q([1.0, b, a]), Q([-1.0, 0, 0])) if v == "s" else (Q([a, b, -1.0]), Q([0, 0, 1.0])) if v == "b" else (Q([a, b, 1.0]), Q([0, 0, -1.0]))
        h = skin_.ray(o * H, d)
        if h is None:
            q = skin_.near(Q([.05, b, a]) * H if v == "s" else Q([a, b, -.25 if v == "b" else .05]) * H)[0]
            return Q([q[0], b * H, a * H]) if v == "s" else Q([a * H, b * H, q[2]])
        return h[0]
    for v, r, t, wd, l, c in sorted(rows, key=lambda q: q[4]):
        skin_ = inner if inner is not None and l < 3 else net
        free = False
        R, T = place(v, r), place(v, t)
        k = step * l + .004
        d = xf.unit(T - R)
        two = abs(r[0]) + abs(t[0]) > 1e-6 if v != "s" else True
        n = on(R + (T - R) * .45, 0)[1]
        g = xf.unit(np.cross(d, n))
        if not two:
            g = Q([1.0, 0, 0])
        free = np.linalg.norm(on(T, 0)[0] - T) > .012 * H
        at = lambda t_, x, up: on(R + (T - R) * t_ + g * x * wd * H, k + up)[0]
        t0 = tuck * k
        V = [at(0, -.30, -.004 - t0), at(0, 0, .002 - t0), at(0, .30, -.004 - t0), at(.42, -.5, 0), at(.42, 0, .009), at(.42, .5, 0), at(.78, -.31, .003), at(.78, 0, .010), at(.78, .31, .003), at(1, 0, .008)]
        sk = [at(.42, -.44, -.014 - t0), at(.78, -.24, -.012 - t0), at(.97, 0, -.008 - t0), at(.78, .24, -.012 - t0), at(.42, .44, -.014 - t0)]
        em = (0, .30, .55) if c == "M" else 0.0
        for s in (1, -1) if two else (1,):
            M_ = Q([s, 1.0, 1.0])
            i = S.mark()
            plume(S, Q(V) * M_, n * M_, TONES[c], {} if callable(w) else w if s > 0 else flip(w), skirt=Q(sk) * M_, em=em, quill=quill)
            if callable(w):                                                              # a feather bends from the head over the neck to the back
                S.w[i:] = [w(Q(v)) for v in S.v[i:]]


def build():
    H = TALL
    sk = Owl()
    J = sk.J
    S = Coat()
    p = lambda x, y, z: Q([x, y, z]) * H
    hw, nk = {"head": 1.0}, {"neck": 1.0}
    f = Form("moonfeather_owl", .05)
    b, ch = {"body": 1.0}, {"chest": 1.0}
    f.tube("trunk", TRUNK, [{"body": .3, "tail": .7}, b, {"body": .6, "chest": .4}, ch, {"chest": .5, "neck": .5}], .08)
    f.tube("breast", (0, .575, .060, .190, .200, .165), ch, .08)
    f.tube("thigh", [(.095, .400, -.080, .090, .120), (.080, .260, -.060, .052, .072)], {"upper_leg_l": 1.0}, .05, both=True)
    f.at(H)

    def paint(P, N):
        y, z = P[:, 1] / H, P[:, 2] / H
        front = xf.sm(-.25, .25, N[:, 2] - .15 * N[:, 1])
        c = ramp(y, [(.24, TONES["C"][1]), (.45, TONES["W"][0]), (.62, TONES["W"][1])])
        return blendc(np.repeat(TONES["L"][1][None], len(y), 0), c, front)
    net = hide(S, f, 330, .013 * H, paint, crisp=.95, light=.24, step=.08, long_=True)
    # ---- the head
    def face(P, N):
        z = P[:, 2] / H
        c = blendc(np.repeat(TONES["W"][2][None], len(z), 0), TONES["N"][1], xf.sm(.06, -.06, z) * xf.sm(-.2, .4, N[:, 1] - .3 * N[:, 2]))
        return blendc(c, TONES["W"][0], .5 * xf.sm(-.1, -.8, N[:, 1]))
    loft(S, section(FACE, H), face, [hw] * 4 + [{"head": .6, "neck": .4}, nk], net, crisp=.95, light=.22)
    eyes(S, net, p(.065, .8440, .174), (.68, .03, .73), .0280 * H, .0180 * H, 20, lin("#A9D3E6"), lin("#3A3F52"), lid=.75, round_=.72, brow=1.10, sink=.1, catch=.16, pupil=lin("#27384A"), slit=.85, em=.42,
         shape=[(1.05, .30), (.45, .55), (-.35, .30), (-1.15, -.25), (-.40, -.95), (.55, -.80)])
    S.pole([p(0, .842, .196), p(0, .832, .236), p(0, .800, .254), p(0, .760, .240)], [(.017 * H, .015 * H), (.0165 * H, .018 * H), (.012 * H, .013 * H), .001], [SLATE1, SLATE1, SLATE, SLATE], 6, hw)
    S.pole([p(0, .792, .200), p(0, .776, .230)], [(.015 * H, .010 * H), .002], SLATED, 5, {"jaw": 1.0})
    # the horns: three long feathers from the bill over the eye, back and outwards
    for s in (1, -1):
        m = Q([s, 1.0, 1.0])
        for pts, wd, up, tone in ((((.027, .853, .224), (.088, .888, .155), (.158, .924, .020), (.240, .962, -.132)), .070, (.10, .72, .62), "W"),
                                  (((.022, .876, .212), (.062, .926, .135), (.110, .950, .045), (.176, .982, -.075)), .058, (.20, .85, .45), "W"),
                                  (((.050, .890, .150), (.112, .925, .060), (.165, .940, -.030), (.222, .936, -.115)), .050, (.75, .55, .1), "W")):
            C = Q(pts) * m * H
            u = xf.unit(Q(up) * m)
            V, K = [], []
            for i, k in enumerate((.40, .5, .36)):
                d = xf.unit(C[i + 1] - C[max(0, i - 1)])
                g = xf.unit(np.cross(d, u)) * wd * H
                V += [C[i] - g * k, C[i] + u * .010 * H, C[i] + g * k]
                K.append((C[i] - g * k * .85 - u * .014 * H, C[i] + g * k * .85 - u * .014 * H))
            V.append(C[3])
            plume(S, V, u, TONES[tone], hw, skirt=[K[1][0], K[2][0], C[3] - u * .004 * H, K[2][1], K[1][1]], light=.07)
    # ---- the feathers that stay, then the folded wings on their own bones
    g = Form("cloak", .05)
    g.tube("cloak", CLOAK, b, .06)
    g.tube("shoulder", (.150, .610, .055, .088, .125, .105), b, .06, both=True)
    g.at(H)
    V, T = g.skin(700, .014 * H, None, 4, True)
    full = Net(net.V, net.T)
    full.join(V, T)
    def stay(q):
        y = q[1] / H
        if y < .42 and q[2] > -.2 * H:
            return b
        for (h, u), (l, v) in zip(HANG, HANG[1:]):
            if y >= l:
                return wmix(v, u, min(1.0, (y - l) / (h - l)))
        return HANG[-1][1]
    plumage(S, full, FRONT, H, stay, net)
    plumage(S, full, BACK, H, stay)
    plumage(S, full, FOLDED, H, {"fold_l": 1.0})
    shell(S, full, H)
    lozenge(S, full, H)
    # ---- legs and feet
    column(S, Q(LEG) * H, lambda P, N: blendc(np.repeat(TONES["C"][2][None], len(P), 0), TONES["C"][0], .8 * xf.sm(.1, -.7, N[:, 2]) + .3 * xf.sm(.20 * H, .34 * H, P[:, 1])),
           [{"upper_leg_l": 1.0}, {"upper_leg_l": .5, "lower_leg_l": .5}, {"lower_leg_l": 1.0}, {"foot_l": 1.0}])
    for k, s in (("l", 1), ("r", -1)):
        talons(S, H, s, {"foot_" + k: 1.0})
    tail(S, J, H)
    W = spread()
    for m, r in ((E3, "l"), (MIR, "r")):
        o = Sculpt()
        o.merge(W, M @ m, C0)
        o.w = [{n.replace("wing_l", "wing_" + r): x for n, x in w.items()} for w in o.w]
        S.merge(o)
    return sk, S, clips(sk), dict(fly=15.0, soar=17.0, dive=28.0)


def shell(S, net, H):
    """What one sees between and under the feathers of the folded wing."""
    A = AXIS * H
    rows = []
    for th in (28, 62, 96, 122):
        r = []
        for y, z in ((.66, .00), (.50, -.12), (.34, -.27), (.19, -.40), (.10, -.47)):
            a = Q([0, y, z]) * H
            i = min(int(np.argmin(np.linalg.norm(A - a, axis=1))), len(A) - 2)
            t = xf.unit(A[i + 1] - A[i])
            back = xf.unit(np.cross(Q([1.0, 0, 0]), t))
            back = back if back[2] < 0 else -back
            d = back * np.cos(np.radians(th)) + Q([1.0, 0, 0]) * np.sin(np.radians(th))
            h = net.ray(a + d * H, -d)
            r.append((h[0] if h else a + d * .05 * H) - d * .010 * H)
        rows.append(r)
    plate(S, rows, lambda i, j: mix(TONES["D"][2], TONES["L"][0], .8) * (1.0 - .06 * i), {"fold_l": 1.0}, Q([-.012, -.004, .004]) * H)


def lozenge(S, net, H):
    """The glowing jewel of feathers on the breast."""
    def at(x, y, up):
        h = net.ray(Q([x, y, 1.0]) * H, Q([0, 0, -1.0]))
        return h[0] + Q([0, 0, (.019 + up)]) * H
    P = [at(0, .735, 0)] + [at(s * x, y, u) for x, y, u in ((.046, .722, 0), (.074, .605, 0), (.036, .525, .008)) for s in (1, -1)] + [at(0, .592, .012), at(0, .440, .002)]
    rim = [P[i] - Q([0, 0, .030]) * H for i in (1, 3, 8, 4, 2)]
    V = Q(P + rim)
    i = S.add_v(V, {"chest": 1.0})
    t0, a, b, sa, sb, ka, kb, m, e = range(9)
    pale, blue, sky, cy, mint, mint1 = (lin(c) for c in ("#DCE3FA", "#B7CEFA", "#B2DCF8", "#ACEEF4", "#A8F6E6", "#C0F8EA"))
    for f, c, g in (((t0, a, m), pale, .1), ((t0, b, m), pale * .95, .1), ((a, sa, m), blue, .25), ((b, sb, m), blue * .95, .25), ((sa, ka, m), sky, .4), ((sb, kb, m), cy, .45), ((m, ka, e), mint1, .55), ((m, kb, e), mint, .55), ((sa, ka, e), cy, .5), ((sb, kb, e), mint * .95, .55)):
        _face(S, i, V, [(f, c)], Q([0, 0, 1.0]), g)
    r = [a, sa, e, sb, b]
    for k in range(4):
        f = (r[k], r[k + 1], 9 + k + 1, 9 + k)
        _face(S, i, V, [(f, sky * .6)], V[list(f)].mean(0) - V[m])


def talons(S, H, s, w):
    """A grey foot of three knuckles in front and one behind, each with a great dark hook."""
    c = Q([s * .102, 0, 0])
    R = [[(0, h, z), (x * .72, h * .96, z), (x, h * .45, z), (x * .80, .004, z), (0, .004, z)] for z, h, x in ((.050, .075, .046), (.010, .105, .052), (-.040, .085, .046), (-.090, .060, .032))]
    P = Sculpt()
    loft(P, [[Q(q) * H for q in r] for r in R], lambda V, N: np.where((N[:, 1] > .35)[:, None], STONE1, STONE), w, crisp=1.0, rear=True, light=.3)
    for x, z, an, q in ((-.050, .070, -16, .92), (.000, .090, 0, 1.0), (.050, .070, 16, .92), (0, -.088, 180, .72)):
        r = xf.ry(an)
        t = lambda y, d: Q([x, 0, z]) + r @ Q([0, y * q, d * q])
        P.pole([Q([x * .45, .066, z * .1]) * H, t(.052, -.034) * H, t(.044, .014) * H], [(.028 * H, .032 * H), (.027 * H, .038 * H), (.023 * H, .036 * H)], [STONE1, STONE1, STONE], 6, w)
        P.pole([t(.072, -.016) * H, t(.090, .022) * H, t(.066, .060) * H, t(.002 / q, .076) * H], [(.020 * H, .022 * H), (.0205 * H, .026 * H), (.0165 * H, .022 * H), .001], [SLATE1, SLATE1, SLATE1, SLATE], 5, w)
    S.add(P, None, c * H)


def tail(S, J, H, a=(0, .345, -.270), b=(0, .034, -.592), wide=.115, fan=10, quill=.04):
    """Five long feathers; folded they close to a wedge."""
    a, b = Q(a) * H, Q(b) * H
    d = xf.unit(b - a)
    n = xf.unit(Q([0, .5, -.85]) - d * (Q([0, .5, -.85]) @ d))
    L = np.linalg.norm(b - a)
    for i in range(5):
        u = (i - 2) / 2
        r = math.radians(fan * u)
        e = d * math.cos(r) + Q([1.0, 0, 0]) * math.sin(r)
        g = np.cross(e, n)
        l = L * (1 - .07 * abs(u))
        q = a + Q([u * .035 * H, 0, 0]) - n * (.004 + .011 * abs(i - 2)) * H
        wd = wide * H
        V = []
        for t, k in ((0, .30), (.55, .5), (.84, .36)):
            c = q + e * l * t
            V += [c - g * wd * k, c + n * .006 * H, c + g * wd * k]
        w = {"tail": 1.0} if i == 2 else {"tail": 1 - .8 * abs(u), ("tail_l" if u > 0 else "tail_r"): .8 * abs(u)}
        plume(S, V + [q + e * l], n, TONES["L"], w, under=True, quill=quill)


def spread(many=(9, 8, (9, 8, 7), 7), glow=((0, 6), (0, 5), (1, 5)), quills=True):
    """many: primaries, secondaries, coverts row by row, lining. glow: which coverts shine.
    The left wing in the flight frame: three rows of leaves over the flight feathers, blue at the root, pale at the tip, a patch of turquoise light at the wrist."""
    S = Sculpt()

    def along(t):
        t = min(max(t, 0), 3.999)
        i = int(t)
        return A[i] + (A[i + 1] - A[i]) * (t - i)

    def wt(t):
        w = {"wing_l_1": 1.0}
        for i in (1, 2, 3):
            u = float(xf.sm(i - .22, i + .22, t))
            if u:
                w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, u)
        return w

    def flex(t, k):
        """Weight part-way towards the bone that lets the trailing edge bend."""
        if t < 1.6:
            n = {"wing_l_trail_1": 1.0} if t < 1 else wmix({"wing_l_trail_1": 1.0}, {"wing_l_trail_2": 1.0}, float(xf.sm(1.0, 1.6, t)))
        elif t < 2.25:
            n = {"wing_l_trail_2": 1.0}
        else:
            return wt(min(t + .6 * k, 3.9))
        return wmix(wt(t), n, k)
    ts = [-.12, .45, 1, 1.5, 2.02, 2.6, 3.2]
    S.pole([along(t) if t >= 0 else A[0] - [.20, .02, 0] for t in ts], [(.14, .095), (.13, .085), (.105, .072), (.09, .060), (.08, .050), (.055, .036), (.025, .016)], [TONES["W"][1]] * 3 + [TONES["W"][2]] * 4, 6, [wt(t) for t in ts], up=(0, 1, 0))

    def feather(t, l, wd, ang, y, tone, back, drop=.05, under=True, em=0.0, quill=.045):
        quill = quill if quills else 0
        b = along(t) + [0, y, -back]
        a = math.radians(ang)
        d, g = Q([math.sin(a), 0, -math.cos(a)]), Q([-math.cos(a), 0, -math.sin(a)])
        V, W = [], []
        for k, x in ((0, .34), (.52, .5), (.82, .38)):
            c = b + d * l * k - Q([0, drop * l * k * k, 0])
            V += [c - g * wd * x, c + [0, .07 * wd, 0], c + g * wd * x]
            W += [flex(t, k * .85)] * 3
        V.append(b + d * l - Q([0, drop * l, 0]))
        W.append(flex(t, .85))
        T = Sculpt()
        plume(T, V, Q([0, 1.0, 0]), tone, W[0], under=under, em=em, quill=quill)
        n = len(T.v)
        T.w = W + [W[min(3 * k, 9)] for k in (1, 1, 1, 1, 2, 2, 3)][:n - 10]
        S.merge(T)
    mixt = lambda a, b, k: [mix(x, y, k) for x, y in zip(TONES[a], TONES[b])]
    for i in range(many[0]):                                                           # primaries: a hand of separate fingers
        u = i / (many[0] - 1)
        feather(2.0 + 1.92 * u ** .9, 1.44 - .10 * abs(u - .45) - .22 * u ** 4, .36 - .035 * u, 8 + 66 * u ** 1.15, .012 * (i % 2) - .010, mixt("L", "D", .12 * (i % 2)), .02)
    for i in range(many[1]):                                                           # secondaries
        u = i / (many[1] - 1)
        feather(.08 + 1.80 * u, 1.14 + .12 * math.sin(u * 2.6), .43, -4 + 11 * u, .012 * (i % 2) - .012, mixt("L", "D", .12 * (i % 2)), .03, .08)
    for row, (l, wd, y, bk, t1) in enumerate(((.76, .46, .045, .02, 2.95), (.50, .45, .080, .0, 2.75), (.30, .42, .105, -.05, 2.6))):
        m = many[2][row]
        for i in range(m):
            u = (i + .5 * (row % 2)) / (m - .5)
            t = -.02 + t1 * u
            ang = -5 + 12 * u + (26 * max(0, t - 2.0))
            lit = (row, i) in glow
            feather(t, l, wd, ang, y + .010 * (i % 2), TONES["M"] if lit else mixt("B", "L", .5) if row == 1 else TONES["L" if row == 0 else "W"], bk, .10, False, (.1, .35, .55) if lit else 0.0, .045 if row < 1 else 0)
    for i in range(many[3]):                                                           # the lining underneath
        t = .10 + 2.6 * i / (many[3] - 1)
        b = along(t) + [0, -.05, .02]
        a = math.radians(-4 + 10 * i / many[3] + 24 * max(0, t - 2))
        leaf(S, b, (math.sin(a), -.03, -math.cos(a)), .66, .47, (0, -1, 0), mix(TONES["C"][2], TONES["W"][1], .5 * (i % 2)), wmix(wt(t), flex(t, 1.0), .25), .08, back=False)
    return S


# ------------------------------------------------------------------ motion
def clips(sk):
    PERCH = {"fold": 1.0, "body.pitch": 0, "chest.pitch": 0, "neck.pitch": 0, "head.pitch": 0, "tail.pitch": 0, "seat": 6, "fan": 0}
    AIR = {"fold": 0.0, "air": 1.0, "body.pitch": 42, "chest.pitch": 2, "neck.pitch": -20, "head.pitch": -22, "tail.pitch": 14, "leg.a": 34, "leg.b": 14, "leg.c": 40, "seat": 6, "fan": -42}

    def curves(T, keys, base, loop, extra=None):
        F = int(math.ceil(T * FPS - 1e-6)) + 1
        t = np.minimum(np.arange(F) / FPS, T)
        tr = {}
        for n in {n for _, d in keys for n in d} | set(base):
            kv = [(a, d[n]) for a, d in keys if n in d]
            if not kv:
                tr[n] = np.full(F, float(base[n]))
                continue
            if kv[0][0] > 1e-6:
                kv = [(0, base.get(n, 0))] + kv
            if loop and kv[-1][0] < T - 1e-6:
                kv.append((T, kv[0][1]))
            elif loop:
                kv[-1] = (T, kv[0][1])
            tr[n] = xf.pchip([a for a, _ in kv], [b for _, b in kv], t, loop)
        if extra:
            for n, v in extra(t / T, lambda ph, h=1: np.cos(2 * np.pi * h * (t / T - ph))).items():
                tr[n] = tr.get(n, np.zeros(F)) + v
        return sk.solve(lambda n: tr[n] if n in tr else np.zeros(F), t, loop)
    C = {}
    C["perch"] = curves(6.0, [(0, {"head.yaw": 0, "head.pitch": 0, "head.roll": 0, "chest.pitch": 0, "y": 0, "cloak": 0, "tail.pitch": 0}), (1.0, {"head.yaw": 0}), (1.35, {"head.yaw": 22, "chest.pitch": -2, "y": .008}), (2.6, {"head.yaw": 24, "head.pitch": 3, "chest.pitch": .8, "y": -.008, "cloak": 1.2}), (2.9, {"head.yaw": 24, "head.roll": 0}), (3.15, {"head.roll": 9}),
                              (3.7, {"head.roll": 9, "head.yaw": 22, "chest.pitch": -2, "tail.pitch": 0}), (4.0, {"head.roll": 0, "head.yaw": -18, "head.pitch": 4, "tail.pitch": -5, "cloak": 0}), (4.4, {"tail.pitch": 0}), (5.2, {"head.yaw": -18, "chest.pitch": .8}), (5.55, {"head.yaw": 0}), (6.0, {})], PERCH, True)
    C["look"] = curves(3.0, [(0, {"head.yaw": 0, "neck.yaw": 0, "head.roll": 0, "neck.pitch": 0}), (.16, {"neck.pitch": -8, "head.yaw": -4}), (.55, {"head.yaw": 58, "neck.yaw": 20, "neck.pitch": -6, "chest.yaw": 4}), (1.2, {"head.yaw": 60, "neck.yaw": 20, "head.roll": 0}), (1.45, {"head.roll": 20, "head.pitch": 6}), (2.2, {"head.roll": 20, "head.yaw": 58, "neck.yaw": 18}), (3.0, {"head.yaw": 0, "neck.yaw": 0, "head.roll": 0, "neck.pitch": 0, "head.pitch": 0, "chest.yaw": 0})], PERCH, False)
    sh = lambda p, C_: {"cloak": np.sin(p * 2 * np.pi * 9) * 7 * np.sin(np.pi * np.clip((p - .22) / .55, 0, 1)) ** 1.5, "chest.roll": np.sin(p * 2 * np.pi * 9) * 5 * np.sin(np.pi * np.clip((p - .22) / .55, 0, 1)) ** 1.5, "head.yaw": np.sin(p * 2 * np.pi * 9 + .8) * 11 * np.sin(np.pi * np.clip((p - .15) / .6, 0, 1)) ** 1.5,
                        "body.roll": np.sin(p * 2 * np.pi * 9 - .8) * 3 * np.sin(np.pi * np.clip((p - .25) / .55, 0, 1)) ** 1.5}
    C["ruffle"] = curves(2.0, [(0, {"y": 0, "cloak": 0, "chest.pitch": 0, "neck.pitch": 0, "head.pitch": 0, "tail.pitch": 0, "fan": 0}), (.45, {"y": .035, "cloak": 26, "chest.pitch": -7, "neck.pitch": 12, "head.pitch": 10, "fan": -14}), (1.3, {"y": .02, "cloak": 24, "tail.pitch": -12}), (1.65, {"y": -.03, "cloak": -2, "chest.pitch": 3, "neck.pitch": -2, "tail.pitch": 4, "fan": 4}), (2.0, {"y": 0, "cloak": 0, "chest.pitch": 0, "neck.pitch": 0, "head.pitch": 0, "tail.pitch": 0, "fan": 0})], PERCH, False, sh)

    def beat(p, C_, a=1.0):
        """Shoulder leads, the wrist and the fingers follow; the wing closes a little on the way up."""
        q = p + .035 * np.sin(2 * np.pi * p)                   # the down stroke takes its time
        c = lambda ph: np.cos(2 * np.pi * (q - ph))
        up = np.clip(np.cos(2 * np.pi * (q - .74)), 0, 1) ** 1.4      # 1 half-way up
        return {"w1.up": a * (32 * c(0)) + 9, "w2.up": a * (12 * c(.13) - 15 * up) + 1, "w3.up": a * (15 * c(.21) - 15 * up) + 3, "w4.up": a * (13 * c(.29) - 5 * up) + 5,
                "w1.sw": -4 * a * c(.18) + 9 * a * up, "w2.sw": -9 * a * up, "w3.sw": 27 * a * up, "w4.sw": 9 * a * up, "w1.tw": a * (7 * c(.24)) + 1, "w2.tw": a * 4 * c(.28), "w3.tw": a * 7 * c(.32),
                "t1": a * -9 * c(.27), "t2": a * -13 * c(.31),
                "y": a * -.17 * c(.05), "z": a * .04 * c(.3), "body.pitch": a * -2.8 * c(.30), "chest.pitch": a * -1.8 * c(.34), "neck.pitch": a * 2.6 * c(.32), "head.pitch": a * 2.0 * c(.33), "tail.pitch": a * 5 * c(.42), "fan": a * -3 * c(.3), "leg.a": a * 3 * c(.4), "seat": a * -1.6 * c(.33)}
    C["fly"] = curves(1.1, [], AIR, True, beat)

    def soar(p, C_):
        return {"w1.up": 11 + 2.0 * C_(.0) + .8 * C_(.2, 3), "w2.up": 1 + 1.4 * C_(.08), "w3.up": 5 + 1.6 * C_(.14) + .8 * C_(.3, 3), "w4.up": 9 + 2.2 * C_(.2) + 1.6 * C_(.35, 3), "w1.up.l": 1.2 * C_(.4), "w1.up.r": -1.2 * C_(.4), "w3.tw.l": 2 * C_(.5), "w3.tw.r": -2 * C_(.5), "t1": 2 * C_(.3, 2), "t2": 2.5 * C_(.36, 2),
                "body.roll": 2.2 * C_(.25), "head.roll": -1.6 * C_(.27), "head.yaw": 7 * C_(.1), "tail.roll": -4 * C_(.22), "tail.yaw": 2.5 * C_(.3), "y": .04 * C_(.05), "fan": 2 * C_(.2), "w3.sw": 4 + 1.5 * C_(.3)}
    C["soar"] = curves(4.0, [], dict(AIR, fan=-46), True, soar)
    dv = {"body.pitch": 60, "neck.pitch": -24, "head.pitch": -26, "w1.up": 13, "w1.sw": 24, "w2.up": 2, "w2.sw": -12, "w3.up": -4, "w3.sw": 50, "w4.up": 3, "w4.sw": 12, "w1.tw": 3, "fan": 1, "leg.a": 26, "seat": 16, "tail.pitch": 5}
    C["dive"] = curves(1.2, [], dict(AIR, **dv), True, lambda p, C_: {"w3.up": 1.4 * C_(.0, 3), "w4.up": 2.4 * C_(.12, 3), "w1.up": 1.2 * C_(.1), "t1": 1.4 * C_(.2, 3), "t2": 2.0 * C_(.26, 3), "body.roll": 1.4 * C_(.3), "tail.roll": -2 * C_(.34), "y": .02 * C_(.1), "tail.pitch": 1.2 * C_(.4, 2)})
    n = len(C["fly"]["t"])
    b0 = {k: float(np.atleast_1d(v)[0]) for k, v in beat(np.zeros(1), None).items()}
    F0 = {k: AIR.get(k, 0) + b0.get(k, 0) for k in set(AIR) | set(b0)}                # first frame of `fly`
    HALF = {"w1.up": 34, "w1.sw": 40, "w2.up": -8, "w2.sw": -46, "w3.up": -10, "w3.sw": 74, "w4.up": 0, "w4.sw": 18}
    P0 = dict(PERCH, **HALF)
    C["takeoff"] = curves(1.5, [
        (0, {k: P0.get(k, 0) for k in set(P0) | set(F0)}),
        (.22, {"y": -.20, "body.pitch": 16, "chest.pitch": 6, "neck.pitch": -12, "head.pitch": -8, "fold": 1.0, "tail.pitch": 15, "air": 0, "seat": 12, **HALF}),
        (.36, {"fold": .1, "w1.up": 50, "w1.sw": 18, "w2.sw": -26, "w3.sw": 46, "w2.up": 4, "w3.up": -6, "y": -.16}),
        (.52, {"fold": 0, "w1.up": 52, "w1.sw": -6, "w2.up": 12, "w2.sw": 0, "w3.up": 12, "w3.sw": 0, "w4.up": 4, "w4.sw": 0, "t1": 0, "t2": 0, "body.pitch": 2, "chest.pitch": -4, "neck.pitch": -4, "head.pitch": -2, "y": .02, "air": 0, "foot.pitch": 30, "seat": 0, "fan": -28, "w1.tw": 4}),
        (.60, {"air": .1}),
        (.78, {"w1.up": -10, "w1.sw": -10, "w2.up": 0, "w3.up": 12, "w4.up": 16, "t1": -12, "t2": -16, "w1.tw": 12, "y": .42, "body.pitch": 12, "air": 1, "leg.a": 12, "leg.b": -6, "leg.c": 50, "tail.pitch": -3, "seat": -2}),
        (1.02, {"w1.up": 2, "w1.sw": 8, "w2.up": -22, "w2.sw": -14, "w3.up": -26, "w3.sw": 40, "w4.up": -8, "w1.tw": -8, "t1": 6, "t2": 9, "y": .34, "body.pitch": 26, "leg.a": 40}),
        (1.5, dict(F0, fold=0, air=1))], P0, False)
    C["land"] = curves(1.5, [
        (0, {k: F0.get(k, 0) for k in set(P0) | set(F0)}),
        (.34, {"body.pitch": 6, "chest.pitch": -8, "neck.pitch": 0, "head.pitch": 4, "w1.up": 14, "w1.sw": -20, "w2.up": 6, "w3.up": 12, "w4.up": 16, "w1.tw": -26, "w3.sw": -4, "t1": -10, "t2": -14, "leg.a": -34, "leg.b": 26, "leg.c": -4, "tail.pitch": 35, "fan": -32, "y": .26, "seat": -6}),
        (.52, {"w1.up": -24, "w1.sw": -26, "w4.up": 22}), (.72, {"w1.up": 40, "w1.sw": -8, "w2.up": -10, "w3.up": -16, "w3.sw": 26, "w4.up": -4, "t1": 6, "t2": 8, "y": .20, "air": 1, "body.pitch": 0}),
        (.92, {"w1.up": 8, "w1.sw": -10, "w3.up": 8, "w3.sw": 6, "y": -.02, "air": 0, "body.pitch": 4, "fold": 0, "leg.a": -10, "seat": 0}), (1.06, {"y": -.16, "body.pitch": 14, "chest.pitch": 4, "w1.up": 34, "w1.sw": 24, "w2.sw": -34, "w3.sw": 60, "fold": .15, "tail.pitch": 13, "neck.pitch": -10, "seat": 10}), (1.18, {"fold": 1, "cloak": 16}), (1.5, dict({k: P0.get(k, 0) for k in set(P0) | set(F0)}, cloak=0))], P0, False)
    return C


SPEC = dict(height=2.2, budget=5000, ao=.42, loops=["perch", "fly", "soar", "dive"], shots=["look", "ruffle", "takeoff", "land"], notes="fold_l/r and wing_l/r_1 swap by scale when the wings open; the lower leg bends backwards at the hock; seat faces +Z in every clip")
