"""Sky Manta: 14 m of ice and light that glides. Long neck, wings of lit membrane with a pale leading edge, two silk ribbons behind."""
from .kit import *
from .kit import _face
from .clay import Clay
from .hunter import ribbon
PORC, WARM, BLUE, BLUE_D, LAV, SAND = lin("#EEEDF3"), lin("#E3DAD4"), lin("#B4D3EA"), lin("#7FA9D2"), lin("#C3CAE8"), lin("#EBD6BC")
GLOW, GLOW2 = lin("#A5F6F4"), lin("#DDFFFC")
SPAN = 7.0
JX = (.42, 1.9, 3.7, 5.4)             # wing joints out from the middle


def lead(u):
    """Leading edge: broad shoulder, then swept back and up into a curled tip."""
    return np.array([.30 + (SPAN - .30) * u, xf.pchip([0, .25, .55, .82, 1], [.10, .46, .98, 1.72, 1.78], np.array([u]))[0], xf.pchip([0, .16, .38, .65, .86, 1], [1.05, 1.18, .95, .05, -1.25, -2.65], np.array([u]))[0]])


def trail(u):
    e = lead(u)
    z = xf.pchip([0, .18, .40, .62, .84, 1], [-2.05, -2.30, -2.45, -2.35, -2.40, -2.68], np.array([u]))[0]
    d = xf.pchip([0, .3, .7, 1], [-.12, -.34, -.24, 0], np.array([u]))[0]
    return np.array([e[0] - .10 * math.sin(math.pi * u), e[1] + d, z])


def build():
    B = [("root", None, (0, 0, 0)), ("body", "root", (0, 0, 0)), ("chest", "body", (0, .02, .75)), ("neck", "chest", (0, .10, 1.55)), ("head", "neck", (0, .22, 2.35)), ("jaw", "head", (0, .12, 2.55)), ("tail_1", "body", (0, 0, -1.2)), ("tail_2", "tail_1", (0, -.03, -2.2))]
    for k, s in (("l", 1), ("r", -1)):
        p = "chest"
        for i, x in enumerate(JX):
            e = lead((x - .30) / (SPAN - .30))
            B.append(("wing_%s_%d" % (k, i + 1), p, (s * x, e[1], .25 if i == 0 else e[2] - .5)))
            p = "wing_%s_%d" % (k, i + 1)
        for i, x in enumerate((1.3, 3.0, 4.6)):         # the trailing edge flexes behind the arm
            e = trail((x - .30) / (SPAN - .30))
            B.append(("wing_%s_trail_%d" % (k, i + 1), "wing_%s_%d" % (k, i + 1), (s * x, e[1] + .05, -.95 - .12 * i)))
        B.append(("fin_%s_1" % k, "tail_1", (s * .32, -.12, -.7)))
        B.append(("fin_%s_2" % k, "tail_1", (s * .30, .16, -1.3)))
        p = "tail_2"
        for i in range(5):
            t = i / 5
            B.append(("ribbon_%s_%d" % (k, i + 1), p, (s * (.14 + .95 * t ** .8), -.05 - 1.05 * math.sin(t * 2.3) * (1 if s > 0 else .72), -2.45 - 9.2 * t)))
            p = "ribbon_%s_%d" % (k, i + 1)
    sk = Free(B)
    J = sk.J
    S = Sculpt()
    rg = rnd(8)
    c = Clay(.10)
    bd, ch, nk, hd, t1, t2 = ({n: 1.0} for n in ("body", "chest", "neck", "head", "tail_1", "tail_2"))
    c.egg((0, 0, .35), (.56, .36, 1.15), wmix(bd, ch, .5), .2)
    c.egg((0, -.02, -.75), (.42, .30, 1.0), bd, .3)
    c.limb((0, .02, .9), (0, .20, 2.35), (.44, .33), (.24, .23), (ch, nk), .2)
    c.limb((0, 0, -1.2), (0, -.03, -2.75), (.30, .22), (.09, .08), (t1, t2), .2)
    # head: a long mask, narrow at the snout, with a crest running back over the neck
    c.egg((0, .25, 2.42), (.27, .23, .40), hd, .10)
    c.limb((0, .22, 2.6), (0, .03, 3.30), (.20, .165), (.070, .065), hd, .12)
    c.egg((.13, .32, 2.62), (.09, .06, .22), hd, .05, xf.ry(12), both=True)
    skin(S, c, 420, .055, lambda p, n: mix(PORC, WARM, .7) if n[1] < -.25 else (mix(BLUE, LAV, .5) if n[1] > .55 and p[2] < 2.9 else PORC))
    j = Clay(.05)
    j.limb((0, .07, 2.50), (0, -.045, 3.16), (.14, .07), (.05, .035), {"jaw": 1.0}, .05)
    skin(S, j, 26, .04, lambda p, n: WARM)
    q = xf.unit(np.array([.90, .26, .36]))
    p, n = c.cast(np.array([.10, .235, 2.70]) + q, -q)
    eye(S, p + q * .012, q, .085, hd, lin("#6FE9F5"), lin("#2C3448"), .95, 14)
    for s in (1, -1):               # brow and crest plates
        for y, z, dx, dy, l, wd in ((.36, 2.78, .20, .12, .95, .24), (.37, 2.50, .42, .26, .90, .26), (.20, 2.34, .75, .02, .80, .26), (.05, 2.40, .60, -.30, .70, .24)):
            p, n = c.cast(np.array([s * .15, y, z]) + np.array([s * dx, .7 if y > .3 else dy, 0]) * 1.2, -np.array([s * dx, .7 if y > .3 else dy, 0]))
            leaf(S, p, (s * dx, dy, -1), l, wd, n, PORC if y > .3 else mix(PORC, WARM, .5), hd, .15, sink=.02, curl=.06, wide=.35)
    # overlapping plates from neck to rump, blue along the back, warm below
    for r, (z, m, l, wd) in enumerate(((2.10, 9, .62, .30), (1.70, 10, .74, .36), (1.22, 9, .84, .42), (-.90, 6, .86, .36), (-1.45, 6, .80, .30), (-1.95, 5, .72, .24))):
        for i in range(m):
            a = 2 * math.pi * (i + .5 * (r % 2)) / m
            d = np.array([math.sin(a), math.cos(a), 0])
            if r == 2 and abs(d[1]) < .5:
                continue
            p, n = c.cast(np.array([0, .10 * xf.sm(.5, 2.2, np.array([z]))[0], z]) + d * 1.4, -d)
            leaf(S, p, (d[0] * .10, d[1] * .08, -1), l * (1 + rg.uniform(-.1, .1)), wd, n + rg.uniform(-.08, .08, 3), mix(mix(BLUE, LAV, rg.rand()), PORC, .35) if d[1] > .2 else mix(PORC, WARM, .3 + .5 * rg.rand()), c.weights(p[None])[0], .14, sink=.03, curl=.05, back=d[1] < 0)
    # ---- wings: an irregular net of facets, a lit pane in the middle of each
    U = np.array([0, .07, .15, .23, .315, .40, .49, .58, .67, .755, .835, .905, .965])
    V_ = np.array([0, .10, .27, .46, .66, .84, 1.0])
    nu, nv = len(U), len(V_)

    def wt(x, v):
        w = {"wing_l_1": 1.0}
        for i in (1, 2, 3):
            t = float(xf.sm(JX[i] - .45, JX[i] + .45, x))
            if t:
                w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, t)
        a = float(xf.sm(.40, .90, v)) * .9
        if a > 0 and x < 6.4:
            tr = {"wing_l_trail_1": 1.0}
            for i, q in ((2, 2.2), (3, 3.9)):
                t = float(xf.sm(q - .5, q + .5, x))
                if t:
                    tr = wmix(tr, {"wing_l_trail_%d" % i: 1.0}, t)
            w = wmix(w, tr, a * float(xf.sm(6.4, 5.4, x)))
        r = float(xf.sm(.95, .35, x))
        if r > 0:            # root melts into the flank
            w = wmix(w, {"chest": 1.0} if v < .5 else wmix({"chest": 1.0}, {"body": .5, "tail_1": .5}, (v - .5) * 2), r)
        return w
    top, bot, W = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)), []
    for i, u in enumerate(U):
        a, b = lead(u), trail(u)
        th = .17 * (1 - u) ** .7 + .012
        for k, v in enumerate(V_):
            uu = u + (rg.uniform(-.018, .018) if 0 < i < nu - 1 and 0 < k < nv - 1 else 0)
            vv = v + (rg.uniform(-.035, .035) if 0 < k < nv - 1 else 0)
            a_, b_ = (lead(uu), trail(uu)) if uu != u else (a, b)
            p = a_ + (b_ - a_) * vv
            p[1] += .20 * math.sin(math.pi * min(1, vv * 1.2)) * (1 - u) ** .5       # arched, like a sail
            h = th * (1 - vv) ** .8 * min(1, .25 + 6 * vv)
            top[i, k], bot[i, k] = p + [0, h, 0], p - [0, h * .55 + .006, 0]
            W.append(wt(p[0], v))
    tip = lead(1.0)
    M = Sculpt()

    def tint(u, v, up):
        lit = math.exp(-((u - .36) / .20) ** 2 - ((v - .66) / .30) ** 2)            # brightest behind the middle of the wing
        lit = max(lit, .75 * math.exp(-((u - .62) / .16) ** 2 - ((v - .85) / .22) ** 2))
        c_ = mix(BLUE_D if not up else BLUE, LAV, .5 * rg.rand())
        c_ = mix(c_, PORC, max(0, 1 - v * 3.2) if v < .3 else .25 * rg.rand())
        c_ = mix(c_, SAND, float(xf.sm(.74, .98, u)) * (.7 if up else .35))
        k = lit * (.75 + .5 * rg.rand())
        if k > .42:
            return mix(mix(lin("#B9E4FA"), GLOW, min(1, k * 1.2)), GLOW2, min(1, max(0, k - .7) * 2)), .86
        return mix(c_, lin("#BFEFF6"), min(1, k * 1.8)), 0.0
    for g_, up in ((top, True), (bot, False)):
        i0 = M.mark()
        for q, w in zip(g_.reshape(-1, 3), W):
            M.add_v([q], w)
        T_ = M.add_v([tip], wt(tip[0], 0))
        v = [q for q in g_.reshape(-1, 3)]
        n_ = np.array([0, 1.0 if up else -1.0, 0])
        for i in range(nu - 1):
            for k in range(nv - 1):
                a, b, c_, d = i * nv + k, (i + 1) * nv + k, (i + 1) * nv + k + 1, i * nv + k + 1
                for t in (((a, b, c_), (a, c_, d)) if (i + k) % 2 else ((a, b, d), (b, c_, d))):
                    m = np.mean([v[x] for x in t], 0)
                    cc, e = tint(float(np.mean([U[x // nv] for x in t])), float(np.mean([V_[x % nv] for x in t])), up)
                    _face(M, i0, v, [(t, cc)], n_, e)
        for k in range(nv - 1):
            a, b = (nu - 1) * nv + k, (nu - 1) * nv + k + 1
            f = [i0 + a, i0 + b, T_]
            nn = np.cross(v[b] - v[a], tip - v[a])
            M.add_f(f if nn @ n_ > 0 else [f[1], f[0], f[2]], mix(PORC, SAND, .6), 0, 0)
    us = [0, .08, .17, .27, .38, .50, .62, .73, .83, .91, .97, 1.0]          # the pale leading edge
    pts = [lead(u) + [0, .01, .02] for u in us]
    M.pole(pts, [(.15 * (1 - u) ** .8 + .014, .11 * (1 - u) ** .8 + .012) for u in us], [mix(PORC, SAND, .8 * xf.sm(.55, 1, np.array([u]))[0]) for u in us], 6, [wt(lead(u)[0], 0) for u in us], up=(0, 1, 0))
    for i in range(9):          # feathers of ice along the shoulder, half covering the pane
        u = .02 + .060 * i
        a, b = lead(u), trail(u)
        d = xf.unit(b - a) + [.16 + .3 * u, .01, 0]
        leaf(M, a + [0, .13 * (1 - u), -.06], d, 1.25 - .80 * u, .74 - .42 * u, (0, 1, .25), mix(PORC, LAV, .4 * rg.rand()), wmix(wt(a[0], 0), wt(a[0], .5), .3), .12, sink=.02, curl=.03, back=False)
    S.add(M)
    o = Sculpt()
    o.merge(M, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("wing_l", "wing_r"): x for b, x in w.items()} for w in o.w]
    S.merge(o)
    # ---- fins and ribbons
    for k, s in (("l", 1), ("r", -1)):
        for n, a, d, l, wd, up_, col in (("fin_%s_1", (.30, -.14, -.65), (.62, -.34, -1), 2.1, .46, (.3, 1, .2), mix(BLUE, PORC, .4)), ("fin_%s_2", (.24, .16, -1.25), (.42, .62, -1), 1.9, .40, (.8, .5, .2), mix(LAV, PORC, .4))):
            a, d = np.array(a) * [s, 1, 1], xf.unit(np.array(d) * [s, 1, 1])
            pts = [a, a + d * l * .35, a + d * l * .70 + [0, .08 * l, -.03 * l], a + d * l * .80 + [0, .20 * l * (1 if "2" in n else .4), -.24 * l]]
            blade(S, pts, [wd * .5, wd, wd * .62, 0], np.array(up_) * [s, 1, 1], [mix(PORC, col, .4), col, mix(col, GLOW2, .5)], {n % k: 1.0}, .10, under=[col, mix(col, GLOW, .3), GLOW2])
        nm = ["ribbon_%s_%d" % (k, i + 1) for i in range(5)]
        P0 = np.array([J[n] for n in nm] + [J[nm[-1]] + [s * .20, .22 if s > 0 else -.05, -1.75]])
        t = np.linspace(0, 5, 16)
        pts = np.stack([xf.pchip(np.arange(6), P0[:, a], t) for a in range(3)], 1)
        wd = [.12 + .52 * math.sin(math.pi * min(1, (x / 5) ** .75)) ** .9 for x in t]
        nr = [np.array([s * .75 * math.sin(x * 1.05 + .4), 1.0, .15 * math.cos(x)]) for x in t]
        R = [lin("#F4F4FA"), lin("#E2F1FC"), lin("#C9ECFC"), lin("#C6F2FC"), lin("#D9E6FF"), lin("#EDDFFC")]
        cs = [mix(R[int(min(x, 4.999))], R[int(min(x, 4.999)) + 1], min(x, 4.999) % 1) * (1 + .04 * (-1) ** i) for i, x in enumerate(t[:-1])]
        ribbon(S, pts, wd, nr, cs, .86, nm, t2)
    C = {}

    def wave(p, C_, a=1.0):
        """One slow stroke: the shoulder leads and the wave runs out to the tips, and from the tail down the ribbons."""
        o = {"root.y": -.34 * a * C_(.02), "body.pitch": 2.2 * a * C_(.27), "chest.pitch": -2.0 * a * C_(.33), "neck.pitch": 3 * a * C_(.40) - 3, "head.pitch": -3.4 * a * C_(.46) + 4, "head.yaw": 5 * C_(.15), "neck.yaw": 4 * C_(.10), "body.roll": 1.6 * C_(.6), "tail_1.pitch": -4 * a * C_(.42), "tail_2.pitch": -5 * a * C_(.52), "tail_1.yaw": 2.5 * C_(.3), "tail_2.yaw": 3 * C_(.4)}
        for k, s in (("l", 1), ("r", -1)):
            d = .015 * s
            for i, (m, am, ph) in enumerate(((1, 11, 0), (-1, 9, .11), (-1, 10, .22), (2, 12, .33))):
                o["wing_%s_%d.roll" % (k, i + 1)] = s * (m + a * am * C_(ph + d) + .8 * C_(ph + .3, 2))
                o["wing_%s_%d.pitch" % (k, i + 1)] = -a * (1.5 + i) * C_(ph + .25 + d)
            for i in range(3):
                o["wing_%s_trail_%d.pitch" % (k, i + 1)] = a * 9 * C_(.27 + .09 * i + d) + 2 * C_(.5 + .1 * i, 2)
            o["fin_%s_1.pitch" % k] = 6 * a * C_(.50)
            o["fin_%s_1.roll" % k] = s * 7 * a * C_(.45)
            o["fin_%s_2.roll" % k] = -s * 6 * a * C_(.55)
            for i in range(5):
                q = .0 if s > 0 else .09
                o["ribbon_%s_%d.pitch" % (k, i + 1)] = (4 + 2.2 * i) * C_(.60 + q + .14 * i)
                o["ribbon_%s_%d.yaw" % (k, i + 1)] = (2.5 + 1.6 * i) * C_(.35 + q + .15 * i)
                o["ribbon_%s_%d.roll" % (k, i + 1)] = 2.5 * C_(.2 + q + .13 * i)
        return o
    C["glide"] = sk.clip(6.0, True, wave)

    def turn(p, C_):
        z = wave(np.zeros(1), lambda ph, h=1: np.cos(-2 * np.pi * h * ph))
        o = {k: np.full(len(p), float(np.atleast_1d(v)[0])) for k, v in z.items()}
        e = lambda a, b, lag=0.0: xf.sm(.02 + lag, .34 + lag, p) * xf.sm(.98, .62 + lag * .5, p)
        b = e(0, 1)
        add = lambda k, v: o.__setitem__(k, o.get(k, 0) + v)
        add("body.roll", -34 * b)                       # leans into a turn to its left
        add("body.yaw", 14 * b)
        add("body.pitch", -5 * b)
        add("neck.yaw", 20 * e(0, 1, -.02))
        add("head.yaw", 18 * e(0, 1, -.02))
        add("neck.roll", 14 * b)
        add("tail_1.yaw", 9 * e(0, 1, .06))
        add("tail_2.yaw", 10 * e(0, 1, .10))
        add("root.y", .25 * b)
        for i in range(4):
            add("wing_l_%d.roll" % (i + 1), -5 * e(0, 1, .03 * i))
            add("wing_r_%d.roll" % (i + 1), -(4 + 2 * i) * e(0, 1, .03 * i))
        for k in "lr":
            for i in range(5):
                add("ribbon_%s_%d.yaw" % (k, i + 1), 11 * e(0, 1, .06 + .04 * i))
                add("ribbon_%s_%d.pitch" % (k, i + 1), 5 * np.sin(2 * np.pi * (p - .08 * i)) * np.sin(np.pi * p))
        return o
    C["turn"] = sk.clip(4.0, False, turn)
    return sk, S, C, {}


SPEC = dict(height=2.2, budget=3000, ao=.6, loops=["glide"], notes="origin in the body's middle; `turn` banks to its own left and returns to the first frame of glide (mirror the node for the right)")
