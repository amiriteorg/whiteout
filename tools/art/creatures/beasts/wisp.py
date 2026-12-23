"""The snow wisp of docs/concept/turnaround-spirits.jpg: a star of ice in a cup, two cloaks of snow thrown over it, a flame of warm light above, a tail below, six splinters round it.
Numbers are shares of the drawing's height (.6 m), x to the right in the front view, y counted from the lowest splinter, z forward; the origin is the star."""
from .kit import *
from .kit import _face

H, AT = .6, np.array([-.005, .525, .060])
Q = lambda *p: (np.array(p, float) - AT) * H
WHITE, PALE, LAV, BLUE, SHADE, DEEP = lin("#EEF3FA"), lin("#D5D9EF"), lin("#C2CAEA"), lin("#B4CAF6"), lin("#B9BBCB"), lin("#A2A6BE")
GOLD, GOLD1, SAND = lin("#F6E6D0"), lin("#EBD5BC"), lin("#D3C4B8")
STAR, HALO, HALO1, HALO2 = lin("#FFFFFF"), lin("#D2F2FF"), lin("#AEDCFF"), lin("#93C0FF")

# the two cloaks: front rim, crest, back rim, from the crown down to the point
LEFT = [((-.060, .690, .215), (-.030, .748, .100), (-.040, .690, -.030)), ((-.150, .674, .170), (-.130, .760, .012), (-.110, .655, -.130)), ((-.260, .650, .105), (-.222, .764, -.086), (-.190, .605, -.195)),
        ((-.352, .605, .030), (-.330, .704, -.182), (-.255, .550, -.235)), ((-.416, .538, -.050), (-.410, .604, -.256), (-.270, .495, -.258)), ((-.402, .465, -.120), (-.388, .488, -.272), (-.276, .440, -.266)), ((-.292, .378, -.212),)]
RIGHT = [((.000, .706, .225), (.030, .730, .110), (.030, .690, -.010)), ((.080, .664, .275), (.110, .728, .110), (.070, .650, -.090)), ((.180, .612, .298), (.215, .712, .060), (.140, .570, -.110)),
         ((.275, .575, .290), (.302, .656, .010), (.205, .500, -.080)), ((.322, .500, .236), (.358, .560, .010), (.212, .440, -.040)), ((.326, .420, .165), (.354, .440, .020), (.214, .370, .000)), ((.254, .306, .090),)]
# the flame: left edge, hollow, right edge, back, from the tip down
FLAME = [((-.070, .988, .036),), ((-.030, .898, .008), (.030, .916, -.050), (.040, .946, -.070), (-.010, .962, -.105)), ((-.026, .845, .018), (.092, .868, -.060), (.103, .902, -.090), (.040, .905, -.158)),
         ((-.030, .800, .050), (.110, .800, -.050), (.178, .838, -.085), (.080, .850, -.180)), ((-.072, .752, .120), (.075, .738, .030), (.186, .785, -.060), (.070, .785, -.165)), ((-.120, .692, .165), (.040, .690, .130), (.160, .725, .020), (.030, .725, -.110)),
         ((-.105, .645, .205), (-.040, .665, .225), (.040, .700, .160), (-.050, .690, .050))]
# the tail: lit rim, lower front edge, back edge, from the right end to the point
TAIL = [((.224, .478, .070),), ((.125, .440, .150), (.150, .388, .110), (.120, .440, -.130)), ((.010, .402, .168), (.055, .330, .115), (.010, .375, -.120)), ((-.072, .356, .160), (.000, .282, .095), (-.118, .360, -.075)),
        ((-.126, .308, .152), (-.022, .238, .060), (-.148, .285, -.040)), ((-.110, .240, .112), (-.022, .190, .020), (-.106, .220, -.052)), ((-.055, .185, .052), (-.010, .150, -.030), (-.050, .165, -.098)), ((.000, .108, -.100),)]
CUP = [(-.205, .600), (-.240, .540), (-.150, .355), (.010, .365), (.200, .430), (.222, .530), (.130, .700), (-.080, .705)]
SHARDS = [((-.276, .896, .184), (.115, -.006, .085), .030), ((.296, .800, -.275), (.082, .086, -.068), .032), ((.380, .612, .020), (.120, -.086, .02), .028), ((-.300, .308, .284), (.095, .108, -.066), .032), ((.122, .226, -.180), (.028, .112, .080), .032), ((.062, .050, -.062), (.040, -.110, .030), .026)]


def tube(S, st, w, col, em=0.0, rim=None):
    """Closed sheet of large planes through given sections; a single point closes an end. col(span, side): its tone. rim: the edge that catches the light."""
    n = max(len(s) for s in st)
    P_ = [[Q(*p) for p in s] for s in st]
    i = S.mark()
    at = []
    for k, s in enumerate(P_):
        at.append(len(S.v) - i)
        for p in s:
            S.add_v([p], w(k))
    V = [p for s in P_ for p in s]
    ix = lambda k, j: at[k] + (j % n if len(P_[k]) > 1 else 0)
    for k in range(len(st) - 1):
        d = np.mean(P_[k + 1], 0) - np.mean(P_[k], 0)
        s = max(P_[k], P_[k + 1], key=len)
        SIDE = np.sign(sum(np.cross(s[a] - s[0], s[(a + 1) % n] - s[0]) for a in range(n)) @ d)      # which way round the section runs
        for j in range(n):
            q = [ix(k, j), ix(k, j + 1), ix(k + 1, j + 1), ix(k + 1, j)]
            t = [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (k + j) % 2 else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
            for m, f in enumerate(t):
                if len(set(f)) == 3:
                    e = V[q[1]] - V[q[0]] if len(P_[k]) > 1 else V[q[2]] - V[q[3]]          # a plane looks away from the section, which is hollow, not from its middle
                    _face(S, i, V, [(f, np.clip(col(k, j) * (1 + .05 * (-1) ** (m + k)), 0, 1))], np.cross(e, d) * SIDE, em)
    if len(P_[-1]) > 1:
        _face(S, i, V, [(tuple(ix(len(st) - 1, j) for j in range(n)), col(len(st) - 2, 0))], P_[-1][0] - P_[-2][0], em)
    if rim is not None:
        edge(S, st, w, *rim, em + .15)


def edge(S, st, w, j, wide, em, lit=WHITE):
    """The white edge that catches the light, folded over corner j of the sections."""
    n = max(len(s) for s in st)
    P_ = [[Q(*p) for p in s] for s in st]
    a = [s[j if len(s) > 1 else 0] for s in P_]
    for t in (1, -1):                                                                # a white edge, folded over the rim
        b = [s[(j + t) % n if len(s) > 1 else 0] for s in P_]
        v = []
        for k in range(len(a)):
            d = b[k] - a[k]
            L = np.linalg.norm(d)
            o = a[k] - np.mean(P_[k], 0)
            o = o / max(np.linalg.norm(o), 1e-9) * .0014
            v += [a[k] + o, a[k] + (d / L * min(wide * H, L * .5) if L > 1e-9 else 0) + o]
        m = S.mark()
        for k in range(len(a)):
            for x in (0, 1):
                S.add_v([v[2 * k + x]], w(k))
        for k in range(len(a) - 1):
            f = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)
            f = f[:1] + f[2:] if len(P_[k]) == 1 else f[:3] if len(P_[k + 1]) == 1 else f
            c = max(P_[k], P_[k + 1], key=len)
            d = a[k + 1] - a[k]
            SIDE = np.sign(sum(np.cross(c[x] - c[0], c[(x + 1) % n] - c[0]) for x in range(n)) @ d)
            s = np.cross(b[k] - a[k] if len(P_[k]) > 1 else b[k + 1] - a[k + 1], d) * t
            _face(S, m, v, [(f, lit)], s * SIDE, em)



def build():
    B = [("root", None, (0, 0, 0)), ("core", "root", (0, 0, 0)), ("whorl", "root", (0, 0, 0)), ("cup", "whorl", Q(0, .52, -.10)), ("orbit", "root", (0, 0, 0)),
         ("cloak_l", "whorl", Q(.03, .70, .08)), ("cloak_l_2", "cloak_l", Q(.225, .62, .10)), ("cloak_l_3", "cloak_l_2", Q(.32, .47, .11)), ("cloak_r", "whorl", Q(-.05, .70, .08)), ("cloak_r_2", "cloak_r", Q(-.22, .68, -.02)), ("cloak_r_3", "cloak_r_2", Q(-.37, .54, -.14)),
         ("flame", "whorl", Q(-.02, .69, .06)), ("flame_2", "flame", Q(.06, .785, -.03)), ("flame_3", "flame_2", Q(.06, .885, -.06)), ("tail", "whorl", Q(.05, .38, .06)), ("tail_2", "tail", Q(-.07, .30, .03)), ("tail_3", "tail_2", Q(-.06, .18, -.03))]
    B += [("shard_%d" % (i + 1), "orbit", Q(*s[0])) for i, s in enumerate(SHARDS)]
    sk = Free(B)
    S = Sculpt()
    rg = rnd(12)
    # ---- the star: planes that grow lighter towards one white facet in front
    r = .130 * H
    g = (1 + 5 ** .5) / 2
    V = [xf.unit(np.array(q, float)) for q in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    F, half = [], {}
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in half:
            half[k] = len(V)
            V.append(xf.unit(V[a] + V[b] + rg.uniform(-.22, .22, 3)))
        return half[k]
    for a, b, c in ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)):
        x, y, z = mid(a, b), mid(b, c), mid(c, a)
        F += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
    V = [v * r for v in V]
    i = S.add_v(V, {"core": 1.0})
    for q in F:
        m = xf.unit(np.mean([V[a] for a in q], 0))
        a = m @ xf.unit(np.array([-.05, .20, .97])) + float(rg.uniform(-.13, .13))
        _face(S, i, V, [(q, STAR if a > .86 else mix(HALO, STAR, .35) if a > .70 else HALO if a > .45 else HALO1 if a > .0 else HALO2)], m, 1.0 if a > .7 else .9 if a > .3 else .75)
    # ---- the cup behind it: blue inside, violet outside
    n = len(CUP)
    c = np.array([-.005, .520])
    cu = {"cup": 1.0}
    out = [Q(x, y, .075 + .03 * math.sin(i * 2.4)) for i, (x, y) in enumerate(CUP)] + [Q(*(c + (np.array(p) - c) * .74), -.085) for p in CUP] + [Q(*c, -.165)]
    inn = [Q(*(c + (np.array(p) - c) * .985), .075 + .03 * math.sin(i * 2.4)) for i, p in enumerate(CUP)] + [Q(*(c + (np.array(p) - c) * .55), -.02) for p in CUP] + [Q(*c, -.060)]
    i0, i1 = S.add_v(out, cu), S.add_v(inn, cu)
    for i in range(n):
        j = (i + 1) % n
        o = (out[i] + out[j]) / 2 - Q(*c, .02)
        a = mix(LAV, PALE, .5 + .5 * math.sin(i * 2.1 + .6))
        _face(S, i0, out, [((i, j, n + j), a), ((i, n + j, n + i), a * .95)], o)
        _face(S, i0, out, [((n + i, n + j, 2 * n), mix(PALE, BLUE, .5 + .5 * math.sin(i * 1.7)))], np.array([0, 0, -1.0]))
        _face(S, i1, inn, [((i, j, n + j), mix(BLUE, PALE, .5 * (i % 2))), ((i, n + j, n + i), mix(BLUE, HALO1, .4)), ((n + i, n + j, 2 * n), HALO1)], np.array([0, 0, 1.0]) - o * 4, .50)
    # ---- the cloaks
    def cloak(st, nm, warm):
        t = []
        for s in st:
            if len(s) == 1:
                t.append(s)
            else:
                a, m, b = (np.array(x) for x in s)
                t.append((a, m, b, (a + b) / 2 * .62 + m * .38))
        W = lambda k: wmix({nm: 1.0}, {nm + "_2": 1.0}, min(1, k / 2.5)) if k < 3 else wmix({nm + "_2": 1.0}, {nm + "_3": 1.0}, min(1, (k - 2) / 2))
        front, back = [PALE, BLUE, mix(PALE, BLUE, .35), mix(PALE, WHITE, .4), PALE, mix(PALE, SAND, .35)], [LAV, mix(LAV, BLUE, .5), LAV, PALE, LAV, mix(LAV, PALE, .4)]
        hollow = [SHADE, mix(SHADE, DEEP, .5), SHADE * 1.05, mix(SHADE, SAND, .3 + warm), mix(SHADE, GOLD1, warm), mix(SHADE, GOLD1, warm)]
        return t, W, lambda k, j: (front, back, [x * .94 for x in hollow], hollow)[j][k]
    t, W, col = cloak(LEFT, "cloak_r", .6)
    tube(S, t, W, col, .06, rim=(0, .011))
    t, W, col = cloak(RIGHT, "cloak_l", .15)
    tube(S, t, W, col, .06, rim=(0, .011))
    # ---- the flame: grey hollow to the left, warm light on the right
    st = [s if len(s) == 1 else s + ((s[0][0] - .003, s[0][1] * .7 + s[3][1] * .3, s[0][2] * .58 + s[3][2] * .42),) for s in FLAME]
    fl = {0: "flame_3", 1: "flame_3", 2: "flame_3", 3: "flame_2", 4: "flame_2", 5: "flame", 6: "flame"}
    cf = [[SAND, WHITE, WHITE, WHITE, SAND], [SAND, WHITE, GOLD, GOLD, SAND], [mix(SAND, SHADE, .5), GOLD, GOLD, GOLD1, mix(SAND, SHADE, .5)], [SAND, mix(GOLD, WHITE, .3), GOLD1, GOLD, SAND], [GOLD1, GOLD, GOLD1, GOLD, SAND], [GOLD, GOLD1, SAND, SAND, GOLD1]]
    W = lambda k: {fl[k]: 1.0}
    tube(S, st, W, lambda k, j: cf[k][j], .14, rim=(1, .010))
    edge(S, st, W, 4, .009, .29)
    edge(S, st, W, 3, .007, .20)
    # ---- the tail
    tl = {0: "tail", 1: "tail", 2: "tail", 3: "tail_2", 4: "tail_2", 5: "tail_3", 6: "tail_3", 7: "tail_3"}
    ct = [[PALE, SHADE, LAV], [mix(SHADE, PALE, .5), SHADE, LAV], [SHADE, mix(SHADE, LAV, .5), LAV], [SHADE, mix(SHADE, DEEP, .3), GOLD1], [mix(SHADE, SAND, .5), SHADE, GOLD1], [SHADE, mix(SHADE, DEEP, .3), SAND], [SHADE, SHADE, SAND]]
    tube(S, TAIL, lambda k: {tl[k]: 1.0}, lambda k, j: ct[k][j], .06, rim=(0, .012))
    # ---- the splinters
    for i, (p, d, wd) in enumerate(SHARDS):
        c, d = Q(*p), np.array(d) * H
        o = xf.unit(np.cross(d, [0, 0, 1.0])) * wd * H
        f = xf.unit(np.cross(d, o)) * wd * H * .75
        b = d * (.10 if i % 2 else -.08)
        v = [c - d / 2, c + b + o, c + d / 2, c + b - o, c + b + f, c + b - f]
        k = S.add_v(v, {"shard_%d" % (i + 1): 1.0})
        for a, (x, y) in enumerate(((0, 1), (1, 2), (2, 3), (3, 0))):
            for t in (4, 5):
                _face(S, k, v, [((x, y, t), (WHITE, PALE, LAV, mix(LAV, SHADE, .6))[(a + (t == 5)) % 4])], (v[x] + v[y] + v[t]) / 3 - c, .30)
    return sk, S, clips(sk), {}


CHAINS = (("cloak_l", 1, .0), ("cloak_r", -1, .12), ("flame", 0, .3), ("tail", 0, .55))


def clips(sk):
    C = {}

    def drift(p, C_):
        """It breathes: the cloaks lift and sink like cloth under water, the ends late; everything stands as on the sheet when the breath passes its middle."""
        s = lambda ph, h=1: np.sin(2 * np.pi * (h * p - ph)) + math.sin(2 * math.pi * ph)
        o = {"root.y": .035 * s(0), "root.x": .012 * s(.25), "root.yaw": 7 * s(.1), "root.pitch": 4 * s(.15), "root.roll": 4 * s(.3), "whorl.yaw": 6 * s(.2), "core.yaw": 16 * s(.45), "core.pitch": 10 * s(.7), "core.s": 1 + .04 * s(0, 2), "orbit.yaw": -360 * p, "orbit.roll": 5 * s(.0)}
        for i, a in enumerate((1.0, 1.5, 2.0)):
            n = lambda b: b + ("" if i == 0 else "_%d" % (i + 1))
            for b, k, ph in CHAINS[:2]:
                o[n(b) + ".roll"] = k * 5.5 * a * s(ph + .10 * i)
                o[n(b) + ".pitch"] = 3.5 * a * s(ph + .22 + .10 * i)
            o[n("flame") + ".roll"] = 5 * a * s(.3 + .12 * i)
            o[n("flame") + ".pitch"] = 4 * a * s(.05 + .12 * i)
            o[n("tail") + ".roll"] = 5 * a * s(.55 + .12 * i)
            o[n("tail") + ".pitch"] = 5 * a * s(.8 + .12 * i)
        for i in range(6):
            o["shard_%d.yaw" % (i + 1)] = 360 * p * (1 if i % 2 else -1)
            o["shard_%d.y" % (i + 1)] = .016 * s(i * .17)
        return o
    C["drift"] = sk.clip(6.0, True, drift)
    S0 = [Q(*s[0]) for s in SHARDS]

    def act(o, e, burst, p):
        """e(lag): 0 as drifting, 1 thrown wide open, below 0 wrapped round the star."""
        for i, a in enumerate((34, 26, 20)):
            n = lambda b: b + ("" if i == 0 else "_%d" % (i + 1))
            k = e(.05 * i)
            o[n("cloak_l") + ".roll"], o[n("cloak_r") + ".roll"] = a * k, -a * k
            o[n("cloak_l") + ".pitch"], o[n("cloak_r") + ".pitch"] = -.35 * a * k, .15 * a * k
            o[n("flame") + ".pitch"], o[n("flame") + ".roll"] = -.7 * a * k, .3 * a * k
            o[n("tail") + ".pitch"], o[n("tail") + ".roll"] = .5 * a * k, .5 * a * k
        for i in range(6):
            for j, x in enumerate("xyz"):
                o["shard_%d.%s" % (i + 1, x)] = S0[i][j] * burst
        return o

    def op(p, C_):
        e = lambda lag: smooth(np.interp(np.clip(p - lag, 0, 1), [0, .16, .55, .74, .95, 1], [0, -.40, 1.15, .95, 1.0, 1.0]), False, 6)
        o = act({}, e, .55 * xf.sm(.15, .7, p), p)
        o["core.s"] = 1 + smooth(np.interp(p, [0, .16, .5, .8, 1], [0, -.18, .46, .34, .34]), False, 4)
        o["cup.s"] = 1 + smooth(np.interp(p, [0, .16, .5, .8, 1], [0, -.08, .36, .28, .28]), False, 4)
        o["core.pitch"], o["whorl.yaw"], o["orbit.yaw"] = -14 * xf.sm(0, .9, p), -14 * xf.sm(0, .2, p) * xf.sm(.6, .2, p), -90 * xf.sm(.05, 1, p)
        o["root.y"] = -.02 * xf.sm(0, .16, p) * xf.sm(.4, .16, p) + .05 * xf.sm(.2, .7, p)
        return o
    C["open"] = sk.clip(1.8, False, op)

    def fade(p, C_):
        e = lambda lag: smooth(np.interp(np.clip(p - lag, 0, 1), [0, .2, .7, 1], [0, .30, -.85, -1.0]), False, 5)
        o = act({}, e, -.12 * xf.sm(0, .3, p) + 1.3 * xf.sm(.35, 1, p), p)
        o["whorl.yaw"], o["orbit.yaw"], o["core.yaw"] = 230 * xf.sm(.1, 1, p) ** 1.4, -200 * xf.sm(0, 1, p), 40 * p
        o["core.s"] = np.interp(p, [0, .25, .8, 1], [1, 1.35, .25, .01])
        o["whorl.s"] = np.interp(p, [0, .3, .85, 1], [1, 1, .10, .01])
        o["root.y"] = .22 * xf.sm(.1, 1, p)
        for i in range(6):
            o["shard_%d.s" % (i + 1)] = np.interp(p, [0, .5, .98, 1], [1, 1, .05, .01])
        return o
    C["fade"] = sk.clip(1.6, False, fade)
    return C


SPEC = dict(height=.6, budget=600, ao=.10, loops=["drift"], notes="origin at the star; drift stands as on the sheet at its first frame; `open` ends wide open and holds there; `fade` starts from drift and ends scaled to 0.01")
