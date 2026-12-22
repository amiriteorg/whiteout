"""Moonfeather Owl: 2.2 m on its perch, 9 m across in the air. Sculpted standing; the wings are laid out in a flight frame tilted with
the back. Perched, the spread wings shrink into the body and a cloak of feathers (bones fold_l/r) takes their place."""
from chars.pose import two_bone
from .kit import *
from .clay import Clay, Limb

UP0 = 50.0                                   # elevation of the back in the rest pose
M = xf.rx(-UP0)                              # flight frame (x, up, forward) -> model
C0 = np.array([0, 1.30, .12])                # its origin: the chest joint
PORC, WARM, LAV, BLUE, ROSE, GLINT = lin("#EFECF0"), lin("#E2D8D2"), lin("#CDCEE6"), lin("#BFD9EE"), lin("#EAD9E0"), lin("#A5ECEC")
GREY, TIP, TIP_D = lin("#B9B4C4"), lin("#A6E6EE"), lin("#8AD3E4")
CLAW, LEATH, LEATH_D, BRASSY = lin("#3E4152"), lin("#7A4F3A"), lin("#573A30"), lin("#C9A36A")
f2m = lambda *p: C0 + M @ np.array(p, float)
MIR = np.diag([-1.0, 1, 1])
A = [np.array(a, float) for a in ((.30, .10, .02), (1.28, .20, -.10), (2.42, .24, .16), (3.12, .22, .04), (3.70, .18, -.16))]     # shoulder, elbow, wrist, hand, end of the quills


class Owl(Skel):
    def __init__(self):
        J = {"root": (0, 0, 0), "body": (0, .92, -.12), "chest": C0, "neck": (0, 1.62, .27), "head": (0, 1.78, .30), "jaw": (0, 1.80, .56), "tail": (0, .76, -.44), "tail_l": (.05, .74, -.47), "tail_r": (-.05, .74, -.47),
             "seat": f2m(0, .56, .06)}
        b = [("root", None), ("body", "root"), ("chest", "body"), ("neck", "chest"), ("head", "neck"), ("jaw", "head"), ("tail", "body"), ("tail_l", "tail"), ("tail_r", "tail"), ("seat", "chest")]
        for s, q in ((1, "l"), (-1, "r")):
            for n, p, j in (("upper_leg", "body", (.22, .84, -.06)), ("lower_leg", "upper_leg", (.23, .47, -.13)), ("foot", "lower_leg", (.24, .15, .02))):
                b.append((n + "_" + q, p if p == "body" else p + "_" + q))
                J[n + "_" + q] = np.array(j) * [s, 1, 1]
            p = "chest"
            for i in range(4):
                n = "wing_%s_%d" % (q, i + 1)
                b.append((n, p))
                J[n] = f2m(*(A[i] * [s, 1, 1]))
                p = n
            for i, (x, z) in enumerate(((1.0, -.32), (2.1, -.20))):
                n = "wing_%s_trail_%d" % (q, i + 1)
                b.append((n, "wing_%s_%d" % (q, i + 1)))
                J[n] = f2m(s * x, .16, z)
            b.append(("fold_" + q, "chest"))
            J["fold_" + q] = f2m(s * .36, .10, .14)
        super().__init__(b, J)

    def solve(self, g, t, loop):
        """g(name) -> curve."""
        F = len(t)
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
        r["seat"] = np.broadcast_to(E3, (F, 3, 3))
        ride(self, c, "chest", "body", self.J["seat"], (0, .3, .55), 0.0, g("seat"), 1)
        c["reach"] = self.reach
        return c


def torso(J):
    c = Clay(.07)
    b, ch, nk, hd = {"body": 1.0}, {"chest": 1.0}, {"neck": 1.0}, {"head": 1.0}
    e = lambda p, r, w, k: c.egg(f2m(*p), r, w, k, M)
    e((0, -.02, -.36), (.37, .36, .50), b, .1)
    e((0, -.02, .02), (.42, .42, .46), ch, .16)
    e((0, -.16, .16), (.36, .34, .36), ch, .12)                  # breast
    c.limb(f2m(0, .10, -.70), f2m(0, .05, -.95), (.20, .16), (.11, .08), ({"body": 1.0}, {"tail": 1.0}), .12)
    c.limb((0, 1.52, .20), (0, 1.80, .30), (.36, .35), (.31, .30), (ch, nk), .10)
    c.limb((.22, .86, -.05), (.23, .50, -.12), (.17, .20), (.105, .115), {"upper_leg_l": 1.0}, .08, both=True)
    c.limb((.23, .50, -.12), (.24, .16, .02), (.105, .11), (.085, .085), {"lower_leg_l": 1.0}, .04, both=True)
    return c


def skull():
    """About the head joint, +Z forward."""
    c = Clay(.03)
    w = {"head": 1.0}
    c.egg((0, .13, .04), (.335, .285, .30), w, .04)
    c.egg((0, .06, .16), (.27, .23, .20), w, .06)
    c.limb((0, .10, .345), (.27, .245, .20), .045, .055, w, .05, both=True)      # brows
    c.limb((0, .09, .33), (0, -.04, .345), .040, .030, w, .04)
    c.egg((.135, .085, .375), (.085, .070, .060), w, .035, both=True, cut=True)     # eye sockets
    return c


def tint(rg, base, hue=.5):
    """A moonlit feather: porcelain leaning to lavender, ice or rose."""
    k = rg.rand()
    return mix(base, (LAV, BLUE, ROSE)[int(k * 2.999)], hue * rg.rand())


def spread(rg):
    """The left wing in the flight frame."""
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
    ts = [-.12, .25, .6, 1, 1.4, 1.75, 2.02, 2.5, 3, 3.5]
    S.pole([along(t) if t >= 0 else A[0] - [.20, .02, 0] for t in ts], [(a, b) for a, b in ((.17, .115), (.165, .105), (.15, .10), (.13, .085), (.115, .075), (.105, .065), (.10, .060), (.075, .045), (.05, .03), (.02, .015))], [WARM] * 3 + [PORC] * 7, 6, [wt(t) for t in ts], up=(0, 1, 0))

    def feather(t, l, wd, ang, y, c0, c1, drop=.05, back=.03, n=4, ti=None, skew=0.0, tipk=.80, back_=True):
        b = along(t) + [0, y, -back]
        a = math.radians(ang)
        d = np.array([math.sin(a), 0, -math.cos(a)])
        ks = (0, .42, tipk, 1.0) if n == 4 else ((0, .5, .82, 1.0) if n == 3 else (0, .55, 1.0))
        wv = (.58, 1.0, .88, 0) if n == 4 else ((.60, 1.0, .80, 0) if n == 3 else (.62, 1.0, 0))
        pts = [b + d * l * k - np.array([0, drop * l * k * k, 0]) for k in ks]
        cs = [mix(c0, c1, (i / (len(ks) - 2)) ** 1.3) for i in range(len(ks) - 1)]
        if ti is not None:
            cs[-1] = ti
            if n == 4:
                cs[-2] = mix(cs[-2], ti, .30)
        blade(S, pts, [wd * w for w in wv], (0, 1, 0), cs, [flex(t, k * .85) for k in ks], .10, skew=skew, back=back_, under=[mix(dk(c, .10), WARM, .3) for c in cs])
    # primaries: a hand of separate fingers
    for i in range(10):
        u = i / 9
        t = 2.0 + 1.92 * u ** .9
        feather(t, 1.42 - .10 * abs(u - .45) - .22 * u ** 4, .335 - .035 * u, 8 + 66 * u ** 1.15, .012 * (i % 2) - .010, tint(rg, PORC, .5), mix(BLUE, PORC, .3), .055, .02, 4, TIP if i % 2 else TIP_D, -.22)
    # secondaries and tertials
    for i in range(10):
        u = i / 9
        t = .06 + 1.86 * u
        feather(t, 1.12 + .12 * math.sin(u * 2.6), .36, -4 + 11 * u, .012 * (i % 2) - .012, tint(rg, PORC, .5), mix(LAV, BLUE, u), .08, .03, 4, mix(TIP, BLUE, .55 - .4 * u), -.10)
    # three rows of coverts, each shorter and higher
    for row, (m, l, wd, y, bk, t1) in enumerate(((12, .74, .37, .040, .03, 2.9), (11, .50, .35, .066, .02, 2.75), (10, .32, .32, .090, -.01, 2.6))):
        for i in range(m):
            u = (i + .5 * (row % 2)) / (m - .5)
            t = -.02 + t1 * u
            ang = -5 + 12 * u + (26 * max(0, (t - 2.0)) if t > 2 else 0)
            c = tint(rg, PORC, .55 if row == 0 else .35)
            feather(t, l * (1 + rg.uniform(-.05, .05)), wd, ang, y + .008 * (i % 2), c, mix(c, LAV if i % 3 else ROSE, .25), .10, bk, 3 if row == 0 else 2, mix(c, GLINT, .35) if row == 0 and i in (3, 4, 7) else None, back_=False)
    # under-wing lining
    for i in range(8):
        t = .05 + 2.6 * i / 7
        b = along(t) + [0, -.05, .02]
        a = math.radians(-4 + 10 * i / 8 + (24 * max(0, t - 2)))
        leaf(S, b, (math.sin(a), -.03, -math.cos(a)), .62, .40, (0, -1, 0), mix(WARM, GREY, .25 * (i % 2)), wmix(wt(t), flex(t, 1.0), .25), .10, back=False)
    return S


def cloak(rg, body):
    """The folded left wing: a shield of feathers from the shoulder past the tail."""
    S = Sculpt()
    a, b = np.array([.36, 1.60, .20]), np.array([.36, .60, -.66])
    v = xf.unit(b - a)
    c = Clay(.05)
    w = {"fold_l": 1.0}
    o = xf.unit(np.array([1.0, .25, -.12]))
    c.p.append(Limb(a + v * .10, b, (.15, .24), (.07, .24), w, .06, fore=np.cross(o, v)))
    c.egg(a + [.05, -.08, -.02], (.20, .26, .28), w, .10)
    skin(S, c, 64, .03, lambda p, n: mix(PORC, LAV, .5), sym=False)
    f = xf.unit(np.cross(v, np.array([1.0, 0, 0])))              # across the shield: + is towards the breast
    if f[2] < 0:
        f = -f
    #  t along, count, spread across, length, width
    rows = ((.98, 5, .20, .86, .25), (.76, 5, .25, .84, .27), (.54, 6, .29, .72, .28), (.33, 6, .33, .56, .28), (.13, 7, .34, .42, .26), (-.06, 6, .31, .34, .25), (-.20, 4, .20, .28, .22))
    for r, (t, m, sp, l, wd) in enumerate(rows):
        for i in range(m):
            u = (i + .5) / m * 2 - 1
            p0 = a + (b - a) * t + f * u * sp + v * .10 * (1 - u * u)
            p, n = c.cast(p0 + o * .8, -o)
            base = tint(rg, PORC, .75)
            col = mix(base, GLINT, .60) if (r, i) in ((3, 3), (2, 3), (2, 4)) else (mix(base, BLUE, .5) if (r + i) % 4 == 0 else base)
            d = v - f * (.10 + .12 * u) + o * .03
            ll = l * (1.0 if u < .3 else .84) * (1 + rg.uniform(-.06, .06))
            q = [p + d * ll * k + n * .035 * (1 + 1.2 * k) for k in ((0, .5, .82, 1) if r < 4 else (0, .55, 1))]
            blade(S, q, [wd * k for k in ((.6, 1, .76, 0) if r < 4 else (.62, 1, 0))], n, [col, mix(col, LAV, .15), mix(col, TIP if r < 2 else ROSE, .35)][: len(q) - 1], w, .12, back=r < 2)
    return S


def build():
    sk = Owl()
    J = sk.J
    S = Sculpt()
    rg = rnd(21)
    c = torso(J)

    def paint(p, n):
        if p[1] < .62 and abs(p[0]) > .1:
            return mix(WARM, PORC, .4)
        q = M.T @ (p - C0)
        return mix(PORC, LAV, .25) if q[1] > .1 else mix(PORC, WARM, .75)
    skin(S, c, 400, .030, paint)
    # breast and belly: broad leaves in staggered rows, warm; back: cool, along the spine
    for r, (z, m, l, wd) in enumerate(((-.62, 7, .36, .30), (-.40, 8, .40, .31), (-.18, 8, .42, .31), (.04, 8, .42, .30), (.24, 8, .40, .28))):
        for i in range(m):
            a = math.radians(-105 + 210 * (i + .5 * (r % 2)) / (m - .5))
            d = np.array([math.sin(a), -math.cos(a), 0])
            p, n = c.cast(f2m(0, 0, z) + M @ d * 1.2, -(M @ d))
            col = mix(mix(PORC, WARM, .35 + .5 * rg.rand()), GREY, .25 * (z < -.3))
            leaf(S, p, M @ np.array([0, 0, -1.0]) + [0, -.45, 0], l, wd, n + rg.uniform(-.08, .08, 3), col, c.weights(p[None])[0], .15, curl=.05, sink=.02, back=False)
    for r, (z, m, l, wd) in enumerate(((-.86, 3, .34, .26), (-.66, 5, .42, .29), (-.44, 5, .44, .30), (-.20, 5, .42, .30), (.06, 5, .40, .29))):
        for i in range(m):
            a = math.radians(-66 + 132 * (i + (.5 if m == 3 else .1)) / (m - .8 + .8 * (m == 3)))
            d = np.array([math.sin(a), math.cos(a), 0])
            p, n = c.cast(f2m(0, 0, z) + M @ d * 1.2, -(M @ d))
            leaf(S, p, M @ np.array([.12 * math.sin(a), 0, -1.0]), l, wd, n + rg.uniform(-.08, .08, 3), tint(rg, PORC, .5), c.weights(p[None])[0], .13, curl=.05, sink=.02, back=r == 0)
    # feathered trousers
    for s in (1, -1):
        k = "l" if s > 0 else "r"
        for y, m, l, wd, bn in ((.80, 6, .32, .24, "upper_leg_"), (.56, 6, .26, .18, "upper_leg_"), (.36, 5, .22, .14, "lower_leg_")):
            for i in range(m):
                a = 2 * math.pi * (i + .5 * (y == .56)) / m
                d = np.array([math.sin(a), 0, math.cos(a)])
                z = -.05 if y > .7 else (-.11 if y > .5 else -.06)
                p, n = c.cast(np.array([s * .23, y, z]) + d * .6 * ([1, 1, 1] if s * d[0] > -.3 else [.25, 1, 1]), -d)
                leaf(S, p, (0, -1, -.05), l, wd, n, mix(PORC, WARM, .4 + .4 * rg.rand()), {bn + k: 1.0}, .16, curl=.06, sink=.015, back=False)
        foot(S, J["foot_" + k], {"foot_" + k: 1.0}, s)
    head(S, J, c, rg)
    # tail: a fan of broad feathers, tips like the wing's
    tb = M.T @ (J["tail"] - C0)
    for i in range(9):
        u = (i - 4) / 4
        a = u * 26
        d = np.array([math.sin(math.radians(a)), -.06, -math.cos(math.radians(a))])
        l = 1.16 - .20 * abs(u)
        b0 = np.array([u * .13, tb[1] + .05 - .030 * abs(u) + .008 * (i % 2), tb[2] + .12])
        col = tint(rg, PORC, .4)
        q = [f2m(*(b0 + d * l * k)) for k in (0, .38, .70, .86, 1)]
        w = {"tail": 1.0} if i == 4 else {"tail": 1 - .8 * abs(u), ("tail_l" if u > 0 else "tail_r"): .8 * abs(u)}
        blade(S, q, [.17, .27, .31, .26, 0], M @ np.array([-u * .25, 1, 0]), [col, mix(col, LAV, .3), mix(col, TIP, .5), TIP if i % 2 else TIP_D], w, .10)
    # wings
    W = spread(rg)
    for m, r in ((E3, "l"), (MIR, "r")):
        o = Sculpt()
        o.merge(W, M @ m, C0)
        o.w = [{b.replace("wing_l", "wing_" + r): x for b, x in w.items()} for w in o.w]
        S.merge(o)
    K = cloak(rg, c)
    for m, r in ((E3, "l"), (MIR, "r")):
        o = Sculpt()
        o.merge(K, m)
        o.w = [{"fold_" + r: 1.0} for _ in o.w]
        S.merge(o)
    harness(S, c)
    return sk, S, clips(sk), dict(fly=15.0, soar=17.0, dive=28.0)


def foot(S, j, w, s):
    for a, l in ((-34, .20), (-4, .23), (26, .21), (176, .13)):
        d = xf.ry(a) @ np.array([0, 0, 1.0])
        b = j + [0, -.055, 0]
        S.pole([b + d * .02 + [0, .006, 0], b + d * l + [0, -.018, 0]], [(.064, .064), (.047, .046)], mix(PORC, WARM, .7), 5, w)
        t = b + d * (l - .015) + [0, -.010, 0]
        S.pole([t, t + d * .085 + [0, .010, 0], t + d * .150 - [0, .078, 0]], [.040, .032, .002], CLAW, 4, w)
    S.pole([j + [0, .05, -.01], j + [0, -.09, 0]], [.082, .085], mix(PORC, WARM, .7), 7, w)


def head(S, J, body, rg):
    o = J["head"]
    H = Sculpt()
    c = skull()
    w = {"head": 1.0}
    skin(H, c, 230, .013, lambda p, n: mix(PORC, WARM, .30 if p[2] > .15 else .1) if not (abs(p[0]) > .05 and abs(p[0]) < .24 and .02 < p[1] < .15 and p[2] > .26) else mix(WARM, GREY, .6))
    # eyes set deep under the brow
    for s in (1, -1):
        n = xf.unit(np.array([s * .30, .02, 1.0]))
        u = xf.unit(np.cross([0, 1.0, 0], n))
        v = np.cross(n, u)
        ctr = np.array([s * .130, .062, .322])
        disc = lambda r, k, col, em, top=1.0: _disc(H, ctr + n * k, u, v, n, r, col, w, em, top, s)
        disc(.070, .012, lin("#2A2D3B"), 0)
        disc(.053, .020, lin("#4FB9E8"), .75)
        disc(.038, .026, lin("#8FE6F5"), .85, .8)
        disc(.024, .032, lin("#14161F"), 0)
        q = ctr + n * .036 + u * s * .018 + v * .022
        H.add_f([H.add_v([q + a * u * .010 + b * v * .010], w) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], lin("#F4F8FF"), 0, .9)
        # brow plates: a V from the bill over the eyes, running out into the horns
        for i, (q0, q1, d, l, wd) in enumerate((((.020, .085, .400), (.165, .165, .375), (.86, .42, -.55), .52, .150), ((.050, .165, .365), (.190, .215, .300), (.78, .62, -.60), .46, .140), ((.150, .080, .345), (.270, .120, .235), (.90, .24, -.75), .40, .120))):
            k = np.array([s, 1, 1])
            q0, q1, d = np.array(q0) * k, np.array(q1) * k, xf.unit(np.array(d) * k)
            pts = [q0, q1, q1 + d * l * .45, q1 + d * l]
            blade(H, pts, [.045, wd, wd * .9, 0], (s * .22, .75, .75), [PORC, mix(PORC, LAV, .35), mix(LAV, GREY, .5)], w, .17)
        for i, a in enumerate((0, 32, 66, 104, 142)):          # the facial disc
            r = math.radians(a)
            d = np.array([s * math.cos(r - .5), -math.sin(r - .5) * .9, 0])
            p0 = np.array([s * .13, .05, .26]) + d * [.13, .12, 0]
            p, n_ = c.onto(p0)
            leaf(H, p[0], d + [0, -.15, -.50], .24, .155, n_[0] + [0, 0, .3], mix(PORC, WARM, .15 + .4 * rg.rand()), w, .16, sink=.01, curl=.08, back=False)
    # bill
    H.pole([(0, .085, .335), (0, .050, .405), (0, -.015, .430), (0, -.090, .400)], [(.036, .040), (.036, .038), (.024, .026), .003], CLAW, 6, w)
    H.pole([(0, .0, .335), (0, -.040, .392)], [(.026, .02), .004], dk(CLAW, .2), 5, {"jaw": 1.0})
    for x, y in ((0, -.105), (.07, -.07), (-.07, -.07)):
        leaf(H, (x, y + .03, .31), (x * 2, -1, .05), .20, .14, (x * 3, 0, 1), PORC, w, .2, back=False)
    # crown and nape
    for y, z, m, l in ((.30, .20, 3, .24), (.36, .06, 4, .28), (.33, -.12, 5, .30), (.20, -.22, 6, .30)):
        for i in range(m):
            x = (i - (m - 1) / 2) * .13
            p, n = c.onto((x, y, z))
            leaf(H, p[0], (x * 1.2, .05 if z > 0 else -.6, -1), l, .17, n[0], tint(rg, PORC, .35), w, .14, sink=.012, curl=.05, back=False)
    S.add(H, None, o)
    # ruff: two collars from the jaw over the shoulders
    for y, z, m, l, wd, k in ((1.74, .28, 13, .36, .24, .55), (1.60, .24, 13, .44, .28, .15)):
        for i in range(m):
            a = 2 * math.pi * (i + .5 * (y < 1.7)) / m
            d = np.array([math.sin(a), 0, math.cos(a)])
            p, n = body.cast(np.array([0, y, z]) + d * 1.2, -d)
            f = max(0, d[2])
            leaf(S, p, (d[0] * .25, -1, d[2] * .15 - .3 * (1 - f)), l, wd, n + [0, .15, 0], mix(tint(rg, PORC, .3), WARM, .5 * f), nw(("head", k), ("neck", .85 - k * .7), ("chest", .15)), .16, sink=.03, curl=.10, back=False)


def _disc(S, c, u, v, n, r, col, w, em, top, s):
    p = []
    for i in range(9):
        a = 2 * math.pi * i / 9
        x, y = math.cos(a), math.sin(a)
        y = min(y, (.42 + .34 * x * s) * top) if y > 0 else y       # the brow cuts the upper edge at a slant
        p.append(c + u * x * r + v * y * r)
    i0 = S.add_v(p, w)
    _f(S, i0, p, tuple(range(9)), col, n, em)


def _f(S, i0, p, q, col, n, em=0.0):
    from .kit import _face
    _face(S, i0, p, [(q, col)], n, em)


def harness(S, full):
    """Collar, girth, two shoulder straps and a pad. The rings pass under the wing roots."""
    c = Clay(full.soft)
    c.p = [q for q in full.p if not (isinstance(q.w, dict) and any("leg" in b for b in q.w))]
    def ring(z0, tilt, wd, col, lift, m=20, w=None):
        rows = []
        for i in range(m):
            a = 2 * math.pi * i / m
            d = np.array([math.sin(a), math.cos(a), 0])
            q = []
            for e in (1, -1):
                o = np.array([0, 0, z0 + tilt * math.cos(a) + e * wd / 2])
                p, n = c.cast(f2m(*(o + d * 1.4)), -(M @ d))
                q.append(p + xf.unit(n) * lift)
            rows.append(q)
        band(S, rows, col, lambda p: c.weights(p[None])[0], True)

    def band(S, rows, col, wf, closed, th=.028):
        m = len(rows)
        P_ = []
        for i in range(m):
            a, b = rows[i]
            t = np.array(rows[(i + 1) % m if closed else min(i + 1, m - 1)][0]) - np.array(rows[(i - 1) % m if closed else max(i - 1, 0)][0])
            n = xf.unit(np.cross(t, np.array(a) - np.array(b)))
            ctr = f2m(0, 0, (M.T @ ((np.array(a) + b) / 2 - C0))[2])
            if n @ ((np.array(a) + b) / 2 - ctr) < 0:
                n = -n
            P_.append((a - n * th, a + n * th, b + n * th, b - n * th, n, xf.unit(np.array(a) - b)))
        i0 = S.mark()
        for q in P_:
            for p in q[:4]:
                S.add_v([p], wf(p))
        v = [p for q in P_ for p in q[:4]]
        for i in range(m if closed else m - 1):
            k = (i + 1) % m
            n, s = P_[i][4], P_[i][5]
            for (x, y, o, cc) in ((1, 2, n, col), (0, 1, s, dk(col, .25)), (2, 3, -s, dk(col, .25))):
                _f(S, i0, v, (4 * i + x, 4 * k + x, 4 * k + y, 4 * i + y), cc, o)
    ring(.33, -.14, .06, LEATH, .035, 16)                       # collar
    ring(-.58, .10, .08, LEATH, .05, 16)                       # girth behind the wings
    for s in (1, -1):                                            # from collar to girth, past the rider's knees
        rows = []
        for i in range(9):
            u = i / 8
            z = .34 + (-.52 - .34) * u
            a = math.radians(s * (52 - 22 * math.sin(math.pi * u)))
            d = np.array([math.sin(a), math.cos(a), 0])
            q = []
            for e in (1, -1):
                aa = a + e * .075
                dd = np.array([math.sin(aa), math.cos(aa), 0])
                p, n = c.cast(f2m(*(np.array([0, 0, z]) + dd * 1.4)), -(M @ dd))
                q.append(p + n * .060)
            rows.append(q)
        band(S, rows, LEATH, lambda p: c.weights(p[None])[0], False, .024)
    # pad under the rider
    g = np.zeros((4, 5, 3))
    for i, z in enumerate((.20, .06, -.10, -.24)):
        for j, a in enumerate((-36, -19, 0, 19, 36)):
            r = math.radians(a * (1.0 if i in (1, 2) else .86))
            d = np.array([math.sin(r), math.cos(r), 0])
            p, n = c.cast(f2m(*(np.array([0, 0, z]) + d * 1.4)), -(M @ d))
            g[i, j] = p + n * (.105 if i in (1, 2) else (.15 if i == 3 else .13))
    S.sheet(g, lambda i, j: LEATH_D if j in (1, 2) else LEATH, .05, w=lambda p: c.weights(p[None])[0], top=True, edge=BRASSY, ref=C0)


# ------------------------------------------------------------------ motion
def clips(sk):
    PERCH = {"fold": 1.0, "body.pitch": 4, "chest.pitch": 0, "neck.pitch": -2, "head.pitch": -2, "tail.pitch": -6, "seat": 6, "fan": 14}
    AIR = {"fold": 0.0, "air": 1.0, "body.pitch": 42, "chest.pitch": 2, "neck.pitch": -20, "head.pitch": -22, "tail.pitch": 2, "leg.a": 34, "leg.b": 14, "leg.c": 40, "seat": 6, "fan": -4}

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
    C["perch"] = curves(6.0, [(0, {"head.yaw": 0, "head.pitch": -2, "head.roll": 0, "chest.pitch": 0, "y": 0, "cloak": 0, "tail.pitch": -6}), (1.0, {"head.yaw": 0}), (1.35, {"head.yaw": 22, "chest.pitch": -2, "y": .008}), (2.6, {"head.yaw": 24, "head.pitch": 1, "chest.pitch": .8, "y": -.008, "cloak": 1.2}), (2.9, {"head.yaw": 24, "head.roll": 0}), (3.15, {"head.roll": 9}),
                              (3.7, {"head.roll": 9, "head.yaw": 22, "chest.pitch": -2, "tail.pitch": -6}), (4.0, {"head.roll": 0, "head.yaw": -18, "head.pitch": 2, "tail.pitch": -11, "cloak": 0}), (4.4, {"tail.pitch": -6}), (5.2, {"head.yaw": -18, "chest.pitch": .8}), (5.55, {"head.yaw": 0}), (6.0, {})], PERCH, True)
    C["look"] = curves(3.0, [(0, {"head.yaw": 0, "neck.yaw": 0, "head.roll": 0, "neck.pitch": -2}), (.16, {"neck.pitch": -10, "head.yaw": -4}), (.55, {"head.yaw": 58, "neck.yaw": 20, "neck.pitch": -8, "chest.yaw": 4}), (1.2, {"head.yaw": 60, "neck.yaw": 20, "head.roll": 0}), (1.45, {"head.roll": 20, "head.pitch": 4}), (2.2, {"head.roll": 20, "head.yaw": 58, "neck.yaw": 18}), (3.0, {"head.yaw": 0, "neck.yaw": 0, "head.roll": 0, "neck.pitch": -2, "head.pitch": -2, "chest.yaw": 0})], PERCH, False)
    sh = lambda p, C_: {"cloak": np.sin(p * 2 * np.pi * 9) * 7 * np.sin(np.pi * np.clip((p - .22) / .55, 0, 1)) ** 1.5, "chest.roll": np.sin(p * 2 * np.pi * 9) * 5 * np.sin(np.pi * np.clip((p - .22) / .55, 0, 1)) ** 1.5, "head.yaw": np.sin(p * 2 * np.pi * 9 + .8) * 11 * np.sin(np.pi * np.clip((p - .15) / .6, 0, 1)) ** 1.5,
                        "body.roll": np.sin(p * 2 * np.pi * 9 - .8) * 3 * np.sin(np.pi * np.clip((p - .25) / .55, 0, 1)) ** 1.5}
    C["ruffle"] = curves(2.0, [(0, {"y": 0, "cloak": 0, "chest.pitch": 0, "neck.pitch": -2, "head.pitch": -2, "tail.pitch": -6, "fan": 14}), (.45, {"y": .035, "cloak": 26, "chest.pitch": -7, "neck.pitch": 10, "head.pitch": 8, "fan": 0}), (1.3, {"y": .02, "cloak": 24, "tail.pitch": -18}), (1.65, {"y": -.03, "cloak": -2, "chest.pitch": 3, "neck.pitch": -4, "tail.pitch": -2, "fan": 18}), (2.0, {"y": 0, "cloak": 0, "chest.pitch": 0, "neck.pitch": -2, "head.pitch": -2, "tail.pitch": -6, "fan": 14})], PERCH, False, sh)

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
    C["soar"] = curves(4.0, [], dict(AIR, fan=-10), True, soar)
    dv = {"body.pitch": 60, "neck.pitch": -24, "head.pitch": -26, "w1.up": 13, "w1.sw": 24, "w2.up": 2, "w2.sw": -12, "w3.up": -4, "w3.sw": 50, "w4.up": 3, "w4.sw": 12, "w1.tw": 3, "fan": 15, "leg.a": 26, "seat": 16, "tail.pitch": -4}
    C["dive"] = curves(1.2, [], dict(AIR, **dv), True, lambda p, C_: {"w3.up": 1.4 * C_(.0, 3), "w4.up": 2.4 * C_(.12, 3), "w1.up": 1.2 * C_(.1), "t1": 1.4 * C_(.2, 3), "t2": 2.0 * C_(.26, 3), "body.roll": 1.4 * C_(.3), "tail.roll": -2 * C_(.34), "y": .02 * C_(.1), "tail.pitch": 1.2 * C_(.4, 2)})
    n = len(C["fly"]["t"])
    b0 = {k: float(np.atleast_1d(v)[0]) for k, v in beat(np.zeros(1), None).items()}
    F0 = {k: AIR.get(k, 0) + b0.get(k, 0) for k in set(AIR) | set(b0)}                # first frame of `fly`
    HALF = {"w1.up": 34, "w1.sw": 40, "w2.up": -8, "w2.sw": -46, "w3.up": -10, "w3.sw": 74, "w4.up": 0, "w4.sw": 18}
    P0 = dict(PERCH, **HALF)
    C["takeoff"] = curves(1.5, [
        (0, {k: P0.get(k, 0) for k in set(P0) | set(F0)}),
        (.22, {"y": -.20, "body.pitch": 16, "chest.pitch": 6, "neck.pitch": -12, "head.pitch": -8, "fold": 1.0, "tail.pitch": 6, "air": 0, "seat": 12, **HALF}),
        (.36, {"fold": .1, "w1.up": 50, "w1.sw": 18, "w2.sw": -26, "w3.sw": 46, "w2.up": 4, "w3.up": -6, "y": -.16}),
        (.52, {"fold": 0, "w1.up": 52, "w1.sw": -6, "w2.up": 12, "w2.sw": 0, "w3.up": 12, "w3.sw": 0, "w4.up": 4, "w4.sw": 0, "t1": 0, "t2": 0, "body.pitch": 2, "chest.pitch": -4, "neck.pitch": -4, "head.pitch": -2, "y": .02, "air": 0, "foot.pitch": 30, "seat": 0, "fan": -14, "w1.tw": 4}),
        (.60, {"air": .1}),
        (.78, {"w1.up": -30, "w1.sw": -10, "w2.up": -6, "w3.up": 16, "w4.up": 20, "t1": -12, "t2": -16, "w1.tw": 12, "y": .42, "body.pitch": 12, "air": 1, "leg.a": 12, "leg.b": -6, "leg.c": 50, "tail.pitch": -12, "seat": -2}),
        (1.02, {"w1.up": 2, "w1.sw": 8, "w2.up": -22, "w2.sw": -14, "w3.up": -26, "w3.sw": 40, "w4.up": -8, "w1.tw": -8, "t1": 6, "t2": 9, "y": .34, "body.pitch": 26, "leg.a": 40}),
        (1.5, dict(F0, fold=0, air=1))], P0, False)
    C["land"] = curves(1.5, [
        (0, {k: F0.get(k, 0) for k in set(P0) | set(F0)}),
        (.34, {"body.pitch": 6, "chest.pitch": -8, "neck.pitch": 0, "head.pitch": 4, "w1.up": 14, "w1.sw": -20, "w2.up": 6, "w3.up": 12, "w4.up": 16, "w1.tw": -26, "w3.sw": -4, "t1": -10, "t2": -14, "leg.a": -34, "leg.b": 26, "leg.c": -4, "tail.pitch": 26, "fan": -18, "y": .26, "seat": -6}),
        (.52, {"w1.up": -24, "w1.sw": -26, "w4.up": 22}), (.72, {"w1.up": 40, "w1.sw": -8, "w2.up": -10, "w3.up": -16, "w3.sw": 26, "w4.up": -4, "t1": 6, "t2": 8, "y": .20, "air": 1, "body.pitch": 0}),
        (.92, {"w1.up": 8, "w1.sw": -10, "w3.up": 8, "w3.sw": 6, "y": -.02, "air": 0, "body.pitch": 4, "fold": 0, "leg.a": -10, "seat": 0}), (1.06, {"y": -.16, "body.pitch": 14, "chest.pitch": 4, "w1.up": 34, "w1.sw": 24, "w2.sw": -34, "w3.sw": 60, "fold": .15, "tail.pitch": 4, "neck.pitch": -10, "seat": 10}), (1.18, {"fold": 1, "cloak": 16}), (1.5, dict({k: P0.get(k, 0) for k in set(P0) | set(F0)}, cloak=0))], P0, False)
    return C


SPEC = dict(height=2.2, budget=5000, ao=.42, loops=["perch", "fly", "soar", "dive"], shots=["look", "ruffle", "takeoff", "land"], notes="fold_l/r and wing_l/r_1 swap by scale when the wings open; the lower leg bends backwards at the hock; seat faces +Z in every clip")
