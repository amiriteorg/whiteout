"""The sky manta of docs/concept/turnaround-spirits.jpg, 14 m across: a bird's mask, wings like sails of lit ice under a pale ridge, horns laid back along them, four long ribbons.
Numbers are shares of the height of the drawing (7.1 m), y counted from the lowest ribbon's tip; the origin of the model lies in the body's middle, at y = .70.
The sheet draws the ribbons hanging in the front view and trailing in the side view, so the glide passes through both: hanging at 5.2 s, trailing at 0.8 s."""
from .quad import *
from .kit import _face, blade, wmix, math, Free, euler_of

H, MID = 7.1, .70
WHITE, LAV, BLUE, SKY, SAND, SAND1 = lin("#E9E6EE"), lin("#CBD0EE"), lin("#A6C2F4"), lin("#BCD0F4"), lin("#DCCBBE"), lin("#C2B3AA")
SLATE, STEEL, TEAL, AQUA, GLOW, SPARK = lin("#8CA5C2"), lin("#A2BCD6"), lin("#A4D0DE"), lin("#A6E4EA"), lin("#A2F4F0"), lin("#DCFFFA")
SILK, SILK1 = lin("#A8C3E4"), lin("#C6E0EE")
P = lambda x, y, z: Q([x, y - MID, z]) * H

# half cross-sections from the beak back
BODY = [(.540, (0, .660), (.004, .658), (.008, .648), (.004, .642), (0, .640)), (.500, (0, .702), (.017, .695), (.032, .662), (.018, .644), (0, .634)), (.410, (0, .762), (.037, .750), (.071, .684), (.044, .656), (0, .634)),
        (.330, (0, .784), (.054, .776), (.095, .697), (.060, .660), (0, .634)), (.230, (0, .793), (.062, .788), (.112, .706), (.070, .650), (0, .622)), (.100, (0, .808), (.062, .800), (.125, .712), (.080, .640), (0, .600)),
        (-.020, (0, .840), (.070, .828), (.135, .730), (.085, .645), (0, .595)), (-.120, (0, .868), (.060, .845), (.110, .740), (.070, .655), (0, .600)), (-.200, (0, .800), (.045, .775), (.070, .700), (.045, .630), (0, .600))]
#         the ridge of the wing: x, top, z, height of the pale band
RIDGE = Q([(.060, .768, .225, .080), (.140, .788, .135, .072), (.220, .815, .045, .068), (.303, .843, -.055, .064), (.403, .897, -.175, .058), (.503, .946, -.305, .050), (.614, .983, -.435, .046), (.748, .998, -.62, .042), (.860, .972, -.74, .032), (.930, .932, -.81, .018), (.985, .888, -.87, .0)])
#         the edge behind and below it: x, y, z
EDGE = Q([(.100, .665, .08), (.214, .612, -.09), (.303, .592, -.20), (.442, .603, -.31), (.514, .638, -.365), (.598, .664, -.430), (.645, .710, -.475), (.695, .795, -.545), (.740, .858, -.60), (.800, .912, -.665), (.848, .933, -.71)])
COLS = [(.09, .10), (.17, .18), (.25, .26), (.33, .34), (.41, .43), (.49, .51), (.57, .585), (.64, .635), (.71, .68), (.775, .725), (.84, .78), (.885, .848)]
ROWS = (0, .30, .58, .80, 1.0)
WING, TRAIL = (.06, .27, .52, .76), (.18, .42, .65)
# the ribbons' courses at the two moments: x, y hanging, y trailing, z
SILKS = dict(ribbon=[(.075, .630, .630, .05), (.120, .420, .443, -.17), (.178, .325, .385, -.46), (.254, .240, .452, -.75), (.268, .155, .360, -1.02), (.235, .000, .121, -1.23)],
             silk=[(.095, .625, .615, .00), (.155, .485, .545, -.27), (.272, .405, .505, -.56), (.362, .300, .548, -.82), (.392, .190, .628, -1.09), (.336, .080, .523, -1.336)])


def at(T, x):
    return Q([xf.pchip(T[:, 0], T[:, i], Q([x], float))[0] for i in range(1, T.shape[1])])


def build():
    ridge = lambda x: at(RIDGE, x)
    B = [("root", None, (0, 0, 0)), ("body", "root", (0, 0, 0)), ("chest", "body", P(0, .71, .08)), ("neck", "chest", P(0, .71, .20)), ("head", "neck", P(0, .715, .32)), ("tail_1", "body", P(0, .72, -.10)), ("tail_2", "tail_1", P(0, .66, -.20))]
    bend = {}
    for k, s in (("l", 1), ("r", -1)):
        p = "chest"
        for i, x in enumerate(WING):
            y, z, h = ridge(max(x, .06))
            B.append(("wing_%s_%d" % (k, i + 1), p, P(s * x, y - h * .5, z)))
            p = "wing_%s_%d" % (k, i + 1)
        for i, x in enumerate(TRAIL):                                                  # the sail swings on the ridge
            y, z, h = ridge(x)
            B.append(("wing_%s_trail_%d" % (k, i + 1), "wing_%s_%d" % (k, i + 1), P(s * x, y - h * .8, z)))
        B.append(("fin_%s_1" % k, "chest", P(s * .08, .66, .12)))
        B.append(("fin_%s_2" % k, "head", P(s * .07, .79, .20)))
        for n, R in SILKS.items():
            a = [P(s * x, y, z) for x, y, _, z in R]
            b = [P(s * x, y, z) for x, _, y, z in R]
            r = [(u + v) / 2 for u, v in zip(a, b)]
            p, W = "body", dict(a=np.eye(3), b=np.eye(3))
            for i in range(5):
                m = "%s_%s_%d" % (n, k, i + 1)
                B.append((m, p, r[i]))
                p = m
                e = {}
                for q, c in (("a", a), ("b", b)):                                      # how each bone turns to reach the course
                    w = np.asarray(xf.between(xf.unit(r[i + 1] - r[i]), xf.unit(c[i + 1] - c[i]))).reshape(3, 3)
                    e[q] = Q([float(np.ravel(v)[0]) for v in euler_of((W[q].T @ w)[None])])
                    W[q] = w
                bend[m] = e
    sk = Free(B)
    S = Coat()
    body(S)
    M_ = Sculpt()
    wing(M_)
    S.merge(M_)
    o = Sculpt()
    o.merge(M_, np.diag([-1.0, 1, 1]))
    o.w = [flip(w) for w in o.w]
    S.merge(o)
    for n in SILKS:
        for k, s in (("l", 1), ("r", -1)):
            silk(S, sk, n, k)
    return sk, S, clips(sk, bend), {}


def body(S):
    hd, nk, ch, bd = ({n: 1.0} for n in ("head", "neck", "chest", "body"))

    def paint(V, N):
        z, y = V[:, 2] / H, V[:, 1] / H + MID
        up, side = N[:, 1], np.abs(N[:, 0])
        c = np.where((up > .72)[:, None], WHITE, LAV)
        c = np.where(((z < .16) & (up > .1))[:, None], BLUE, c)
        c = np.where(((z > .16) & (z < .37) & (up > .05) & (up <= .80))[:, None], BLUE, c)      # the blue behind the eye
        c = np.where(((z > .37) & (up > .05) & (up <= .80))[:, None], WHITE * .95, c)
        c = np.where((up > .80)[:, None], np.where((V[:, 0] > 0)[:, None], WHITE, WHITE * .95), c)     # the pale mask and the parting along the back
        c = np.where((up < -.10)[:, None], np.where((z < -.02)[:, None], LAV, SAND1), c)       # sand underneath, up to the edge of the mask
        c = np.where((up < -.75)[:, None], np.where((z < -.02)[:, None], LAV, SAND), c)
        return np.where((z > .53)[:, None], WHITE * .95, c)
    V, T = loft(S, section(BODY, H), paint, [hd, hd, hd, hd, nk, ch, ch, bd, bd], crisp=1.0, light=.12, rear=True)
    S.v[-len(V):] = [Q(v) - [0, MID * H, 0] for v in S.v[-len(V):]]
    V = V - [0, MID * H, 0]
    net = Net(V, T)
    almond(S, net, P(.0475, .729, .408), Q([.80, .36, .48]), .040 * H, .0165 * H, 38, hd)
    for s in (1, -1):
        m = Q([s, 1.0, 1.0])
        q = lambda *p: P(*p) * m
        # the cheek of the mask, drawn out into the pale front of the wing
        V = Q([q(.066, .738, .352), q(.100, .752, .285), q(.150, .776, .160), q(.074, .686, .392), q(.122, .700, .290), q(.196, .730, .110), q(.128, .664, .205), q(.060, .640, .240), q(.060, .770, .240)])
        i = S.mark()
        for v, w in zip(V, [hd, nk, ch, hd, nk, ch, nk, nk, nk]):
            S.add_v([v], w)
        o = Q([.6 * s, .1, .7])
        for f, c in (((0, 3, 4, 1), WHITE), ((1, 4, 5, 2), WHITE * .95), ((4, 6, 5), LAV)):
            _face(S, i, V, [(f, c)], o)
        _face(S, i, V, [((0, 1, 8), SKY), ((1, 2, 8), BLUE)], Q([.2 * s, 1.0, .1]))
        _face(S, i, V, [((3, 7, 4), SAND1), ((4, 7, 6), SAND1 * .92), ((6, 7, 5), LAV * .8)], Q([.1 * s, -1.0, .1]))
        # the blue shoulder between the neck and the ridge
        blade(S, [q(.020, .858, -.105), q(.085, .840, -.065), q(.155, .812, .000), q(.260, .800, .030)], [w * H for w in (.110, .120, .095, 0)], Q([.15 * s, .75, .65]), [SKY, BLUE, BLUE], ch, .06, cols2=[LAV, SKY, SKY], back=False)
        # horn, laid back over the root of the wing
        blade(S, [q(.070, .790, .180), q(.078, .845, -.020), q(.086, .898, -.200), q(.099, .978, -.440)], [w * H for w in (.050, .060, .042, 0)], Q([.35 * s, .75, .75]), [SKY, LAV, LAV], {"head": .4, "neck": .6}, .22, cols2=[LAV, WHITE, WHITE], under=[SKY, LAV, LAV])
        # two sand-coloured fins on either side of the keel
        blade(S, [q(.070, .672, .180), q(.150, .612, .080), q(.225, .562, .000), q(.271, .522, -.055)], [w * H for w in (.075, .085, .050, 0)], Q([.35 * s, -.45, .85]), [SAND1, SAND, SAND], {"fin_%s_1" % ("l" if s > 0 else "r"): 1.0}, .12, cols2=[SAND1 * .94, SAND1, SAND1], under=[LAV, SAND, SAND])
    V = Q([P(0, .632, .270), P(.085, .650, .150), P(-.085, .650, .150), P(0, .600, .050), P(0, .487, .044)])        # the keel
    i = S.add_v(V, ch)
    for f, c, o in (((0, 1, 4), SAND, (1, 0, 1)), ((0, 2, 4), SAND1, (-1, 0, 1)), ((1, 3, 4), SAND1, (1, 0, -1)), ((2, 3, 4), SAND1 * .9, (-1, 0, -1))):
        _face(S, i, V, [(f, c)], Q(o, float))
    t1, t2 = {"tail_1": 1.0}, {"tail_1": .4, "tail_2": .6}                              # the long pale kite over the rump
    V = Q([P(0, .885, -.110), P(.050, .800, -.170), P(-.050, .800, -.170), P(0, .780, -.215), P(.068, .690, -.185), P(-.068, .690, -.185), P(0, .670, -.215), P(0, .495, -.135), P(0, .640, -.150)])
    i = S.mark()
    for v, w in zip(V, [bd, t1, t1, t1, t1, t1, t1, {"tail_2": 1.0}, t1]):
        S.add_v([v], w)
    for f, c in (((0, 1, 3), LAV), ((0, 2, 3), WHITE), ((1, 4, 6, 3), SKY), ((2, 5, 6, 3), LAV), ((4, 7, 6), LAV), ((5, 7, 6), WHITE)):
        _face(S, i, V, [(f, c)], Q([0, .1, -1.0]))
    _face(S, i, V, [((4, 8, 7), SAND1), ((5, 8, 7), SAND1)], Q([0, -.2, 1.0]))


def almond(S, net, at, n, half, high, slant, w):
    """The eye of the mask: a dark leaf pointed towards the beak, the lit iris a smaller leaf in it."""
    shape = [(.95, .30), (.55, .95), (-.10, .72), (-1.05, -.25), (-.10, -.66), (.62, -.72)]
    for s in (1, -1):
        M = Q([s, 1.0, 1.0])
        nn, c = xf.unit(n * M), at * M
        c = net.ray(c + nn * half * 8, -nn)[0]
        out = xf.unit(np.cross([0, 1.0, 0], nn)) * s
        up, a = np.cross(nn, out) * s, np.radians(slant)
        u = xf.unit(out * np.cos(a) + up * np.sin(a))
        v = np.cross(nn, u) * s
        for k, (r, d, col, em) in enumerate(((1.0, (0, 0), lin("#35566F"), 0), (.76, (.02, -.10), lin("#8FD3E2"), .5), (.40, (.10, .0), lin("#3F83A0"), .2), (.26, (.02, .28), lin("#F6FBFF"), .8))):
            V = [c + u * (x * r + d[0]) * half + v * (y * r + d[1]) * high + nn * half * (.10 + .06 * k) for x, y in shape]
            i = S.add_v(V, w)
            _face(S, i, V, [((0, j, j + 1), col) for j in range(1, 5)], nn, em)


def bones(x, v):
    """Of a place x out along the wing, v down the sail."""
    w = {"wing_l_1": 1.0}
    for i in (1, 2, 3):
        t = float(xf.sm(WING[i] - .06, WING[i] + .06, x))
        if t:
            w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, t)
    a = float(xf.sm(0, .55, v)) * float(xf.sm(.80, .58, x))
    if a:
        tr = {"wing_l_trail_1": 1.0}
        for i, q in ((2, .30), (3, .53)):
            t = float(xf.sm(q - .08, q + .08, x))
            if t:
                tr = wmix(tr, {"wing_l_trail_%d" % i: 1.0}, t)
        w = wmix(w, tr, a)
    r = float(xf.sm(.16, .06, x))
    return wmix(w, {"chest": 1.0}, r) if r else w


def wing(S):
    """The left one."""
    ridge = lambda x: at(RIDGE, x)
    xs = [.060, .12, .18, .25, .32, .40, .48, .56, .645, .73, .81, .875, .93, .985]                    # the ridge: a white face in front, a blue one on top, sand underneath
    V, W = [], []
    for x in xs:
        y, z, h = ridge(x)
        V += [P(x, y, z), P(x, y - h, z + .020 * (h > 0)), P(x, y - h * .75, z - .062 * min(1, h / .045))]
        W += [bones(x, 0)] * 3
    i = S.mark()
    for v, w in zip(V, W):
        S.add_v([v], w)
    for k in range(len(xs) - 1):
        a, b = 3 * k, 3 * k + 3
        f = min(1, max(0, (xs[k] - .50) / .30))
        q = 1 + .05 * (-1) ** k
        _face(S, i, V, [((a, a + 1, b + 1, b), np.clip(mix(WHITE, SAND, .75 * f * f) * q, 0, 1))], Q([.5, .1, .8]))
        _face(S, i, V, [((a, a + 2, b + 2, b), np.clip(mix(mix(BLUE, LAV, f), WHITE, .5 * f) * q, 0, 1))], Q([-.4, .8, -.5]))
        _face(S, i, V, [((a + 1, a + 2, b + 2, b + 1), mix(SLATE, SAND, .3 + .7 * f) * .95)], Q([0, -1.0, 0]))
    # ---- the sail
    n, m = len(COLS), len(ROWS)
    g = np.zeros((n, m, 3))
    w = {}
    jit = rnd(5)
    for a, (xr, xt) in enumerate(COLS):
        y, z, h = ridge(xr)
        r, t = Q([xr, y - h * .85, z - .012]), Q([xt, *at(EDGE, xt)])
        for b, v in enumerate(ROWS):
            inner = 0 < a < n - 1 and 0 < b < m - 1
            vv = v + (jit.uniform(-.10, .10) if inner else 0)
            q = r + (t - r) * vv + ([jit.uniform(-.026, .026), 0, 0] if inner else 0)
            q[2] -= .035 * math.sin(math.pi * vv)
            g[a, b] = P(*q)
            w[a, b] = bones(q[0], v)
    face = Q([.70, -.15, .55])
    for side in (1, -1):
        i = S.mark()
        G = g.reshape(-1, 3) + face * side * .012
        for a in range(n):
            for b in range(m):
                S.add_v([G[a * m + b]], w[a, b])
        for a in range(n - 1):
            for b in range(m - 1):
                c = [a * m + b, (a + 1) * m + b, (a + 1) * m + b + 1, a * m + b + 1]
                for t in (((0, 1, 2), (0, 2, 3)) if (a + b) % 2 else ((0, 1, 3), (1, 2, 3))):
                    f = [c[k] for k in t]
                    if np.linalg.norm(np.cross(G[f[1]] - G[f[0]], G[f[2]] - G[f[0]])) < 1e-6:
                        continue
                    x, y = np.mean([(COLS[k // m][0], ROWS[k % m]) for k in f], 0)
                    col, em = pane(x, y, jit.rand())
                    _face(S, i, G, [(f, col)], face * side, em)
    # threads of light in the ice, from the ridge to the edge
    for a, x in ((2, .02), (4, -.02), (6, .03), (8, .0)):
        for side in (1, -1):
            c = [g[a, 0], g[a, 1], g[min(a + 1, n - 1), 2], g[min(a + 1, n - 1), 3], g[a + (x > 0), m - 1]]
            v = []
            for k, q in enumerate(c):
                e = xf.unit(np.cross(c[min(k + 1, 4)] - c[max(k - 1, 0)], face)) * .0023 * H * (1 if 0 < k < 4 else .2)
                v += [q + face * side * .040 - e, q + face * side * .040 + e]
            i = S.mark()
            ij = [(a, 0), (a, 1), (min(a + 1, n - 1), 2), (min(a + 1, n - 1), 3), (a + (x > 0), m - 1)]
            for k, q in enumerate(v):
                S.add_v([q], w[ij[k // 2]])
            for k in range(0, 8, 2):
                _face(S, i, v, [((k, k + 1, k + 3, k + 2), mix(AQUA, SPARK, .3 + .1 * k))], face * side, .15 + .07 * k)
    # the feather that closes the sail below
    blade(S, [P(.095, .685, .115), P(.214, .628, -.045), P(.330, .604, -.175), P(.450, .606, -.330)], [q * H for q in (.050, .058, .040, 0)], face, [STEEL, mix(STEEL, LAV, .5), LAV], [bones(.09, 0), bones(.214, 1), bones(.33, 1), bones(.45, 1)], .10,
          cols2=[SLATE, STEEL, mix(STEEL, LAV, .5)])


def pane(x, v, r):
    """Dark ice under the ridge, light that gathers along the lower edge."""
    lit = max(math.exp(-((x - .37) / .16) ** 2 - ((v - .86) / .30) ** 2), math.exp(-((x - .62) / .13) ** 2 - ((v - .72) / .34) ** 2))
    lit *= .72 + .5 * r
    c = mix(mix(SLATE, STEEL, min(1, v * 1.3 + .4 * r)), TEAL, min(1, max(0, (x - .45) / .30)) * .9)
    if lit > .80:
        return SPARK, .80
    if lit > .48:
        return mix(AQUA, GLOW, r), .66
    if lit > .25:
        return mix(TEAL, AQUA, r), .35
    return c, .10


def silk(S, sk, n, k):
    """A ribbon: a flat lens of four planes that narrows to a point."""
    nm = ["%s_%s_%d" % (n, k, i + 1) for i in range(5)]
    s = 1 if k == "l" else -1
    end = SILKS[n][5]
    N = Q([sk.J[b] for b in nm] + [P(s * end[0], (end[1] + end[2]) / 2, end[3])])
    t = np.linspace(0, 5, 19)
    pts = [Q([xf.pchip(np.arange(6), N[:, a], Q([u]))[0] for a in range(3)]) for u in t]
    W = []
    for u in t:
        i = min(int(round(u)), 5)
        if i in (0, 5):
            W.append({nm[0 if i == 0 else 4]: 1.0})
        else:
            q = float(xf.sm(i - .5, i + .5, u))
            W.append(wmix({nm[i - 1]: 1.0}, {nm[i]: 1.0}, q))
    wd = [xf.pchip([0, 1, 2.5, 4, 5], [.032, .034, .028, .027, .002], Q([u]))[0] * H for u in t]
    i = S.pole(pts, [(a, a * .92) for a in wd], [mix(SILK, SILK1, u / 5) * (1 + .04 * (-1) ** j) for j, u in enumerate(t)], 4, W, up=(0, 1, 0), phase=0)
    return i


def clips(sk, bend):
    A = 2 * math.pi * .8 / 6.0                                                          # 0.8 s before and after the top of the stroke the wings stand as they are modelled
    c0, s0 = math.cos(A), math.sin(A)

    def wave(p, C_=None):
        """One slow stroke in six seconds: the shoulder leads, the wave runs out to the tips; the sail streams back as the wings come down."""
        a = 2 * np.pi * np.asarray(p, float)
        w = (np.cos(a) - c0) / (1 + c0)                                                 # .2 at the top, 0 at the two moments of the sheet, -1 at the bottom
        v = np.sin(a) * (np.cos(a) - c0)                                                # 0 at the two moments as well
        o = {"root.y": .55 * v - .10 * w, "body.pitch": -2.2 * v, "chest.pitch": 2.0 * w, "neck.pitch": -2.5 * v, "head.pitch": 2.5 * v - 2 * w, "head.yaw": 4 * v, "neck.yaw": 3 * v, "tail_1.pitch": 6 * w, "tail_2.pitch": 8 * w + 6 * v}
        for k, s in (("l", 1), ("r", -1)):
            for i, (am, lag) in enumerate(((17, 3), (12, 7), (9, 10), (9, 13))):
                o["wing_%s_%d.roll" % (k, i + 1)] = s * (am * w - lag * v)
                o["wing_%s_%d.pitch" % (k, i + 1)] = -2.0 * v
                o["wing_%s_%d.yaw" % (k, i + 1)] = s * (11, 8, 5, 3)[i] * w      # and reaches forward
            for i in range(3):
                o["wing_%s_trail_%d.pitch" % (k, i + 1)] = -(52 + 6 * i) * w + (10 + 3 * i) * v
            o["fin_%s_1.pitch" % k] = -10 * w + 6 * v
            o["fin_%s_1.roll" % k] = s * 6 * v
            o["fin_%s_2.pitch" % k] = 3 * w - 2 * v
        for m, e in bend.items():
            i = int(m[-1])
            f = np.sin(a) / s0
            for j, x in enumerate(("yaw", "pitch", "roll")):
                o[m + "." + x] = (e["a"][j] + e["b"][j]) / 2 + (e["b"][j] - e["a"][j]) / 2 * f
            d = (-1) ** i
            o[m + ".pitch"] = o[m + ".pitch"] + d * (3 + 1.2 * i) * w + (1 + .7 * i) * (1 if m[0] == "r" else -1) * v
            o[m + ".yaw"] = o[m + ".yaw"] + (1 + .5 * i) * v * (1 if "_l_" in m else .6)
        return o
    C = {"glide": sk.clip(6.0, True, wave)}

    def turn(p, C_):
        z = wave(np.zeros(1))
        o = {k: np.full(len(p), float(np.atleast_1d(v)[0])) for k, v in z.items()}
        e = lambda lag=0.0: xf.sm(.02 + lag, .34 + lag, p) * xf.sm(.98, .62 + lag * .5, p)
        b = e()
        add = lambda k, v: o.__setitem__(k, o.get(k, 0) + v)
        for k, v in (("body.roll", -34 * b), ("body.yaw", 14 * b), ("body.pitch", -5 * b), ("neck.yaw", 16 * e(-.02)), ("head.yaw", 16 * e(-.02)), ("neck.roll", 14 * b), ("tail_1.yaw", 9 * e(.06)), ("tail_2.yaw", 10 * e(.10)), ("root.y", .25 * b)):
            add(k, v)                                                                   # leans into a turn to its left
        for i in range(4):
            add("wing_l_%d.roll" % (i + 1), -5 * e(.03 * i))
            add("wing_r_%d.roll" % (i + 1), -(4 + 2 * i) * e(.03 * i))
        for i in range(3):
            for k in "lr":
                add("wing_%s_trail_%d.pitch" % (k, i + 1), 16 * e(.04 * i))
        for m in bend:
            i = int(m[-1]) - 1
            add(m + ".yaw", 8 * e(.06 + .04 * i))
            add(m + ".pitch", 3 * np.sin(2 * np.pi * (p - .08 * i)) * np.sin(np.pi * p) ** 2)
        return o
    C["turn"] = sk.clip(4.0, False, turn)
    return C


SPEC = dict(height=2.2, budget=3000, ao=.6, loops=["glide"], notes="origin in the body's middle; the ribbons hang as on the sheet's front view at 5.2 s of glide and trail as on its side view at 0.8 s; `turn` banks to its own left and returns to the first frame of glide (mirror the node for the right)")
