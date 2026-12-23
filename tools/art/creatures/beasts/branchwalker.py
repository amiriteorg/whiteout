"""Branchwalker: 17 m of old forest that walks. Two long stilt legs with root feet, a hollow trunk with lights in it, arms down to the knees,
a mask like a deer's skull and a crown of branches. Moss hangs from it, snow lies on it."""
from .kit import *
from .kit import _face
from .clay import Clay

BARK, BARK_L, BARK_D, WOOD = lin("#7A6764"), lin("#A08D86"), lin("#4E434D"), lin("#C2B1A4")
MOSS, MOSS_L, FIR, FIR_D = lin("#7F9170"), lin("#A9B58E"), lin("#4F6E68"), lin("#3A5458")
LAMP, LAMP_L, EYE = lin("#FFD796"), lin("#FFF1CC"), lin("#A6FBEF")
TOE = 1.25


def strand(S, c, pts, r0, r1, col, wf, k=3, sink=.35):
    """A root or sinew of bark running over the surface near pts."""
    p, n = c.onto(np.array(pts, float))
    m = len(p)
    rs = [(r0 + (r1 - r0) * i / (m - 1)) * (.25 if i in (0, m - 1) else 1) for i in range(m)]
    q = [a + b * r * sink for a, b, r in zip(p, n, rs)]
    S.pole(q, rs, col, k, [wf(x) for x in p], phase=.25)


def hollow(S, c, p, n, w, h, wt, tilt=0.0):
    """A knothole with a light far inside: raised rim, dark throat, small flame-shaped glow."""
    n = xf.unit(np.array(n, float))
    q, m = c.cast(np.array(p, float) + n * 1.5, -n)
    m = xf.unit(m + n)
    u = xf.unit(np.cross([0, 1.0, 0], m))
    v = np.cross(m, u)
    a = math.radians(tilt)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
    sh = [(0, 1.0), (.62, .55), (.80, -.15), (.42, -.85), (-.30, -1.0), (-.82, -.25), (-.66, .50)]
    ring = lambda k, l, dy=0: [q + u * x * w * k / 2 + v * (y + dy) * h * k / 2 + m * l for x, y in sh]
    N = len(sh)
    o, r, i = ring(1.55, -.04), ring(1.12, .10), ring(.92, .03)
    k0 = S.add_v(o + r + i, wt)
    V = o + r + i
    for a_ in range(N):
        b_ = (a_ + 1) % N
        _face(S, k0, V, [((a_, b_, N + b_, N + a_), BARK_L if a_ % 2 else BARK)], m + (V[a_] - q) * .5)
        _face(S, k0, V, [((N + a_, N + b_, 2 * N + b_, 2 * N + a_), BARK_D)], m)
    _face(S, k0, V, [(tuple(range(2 * N, 3 * N)), lin("#C98A4E"))], m, .80)
    g = ring(.60, .035, -.10)
    k1 = S.add_v(g, wt)
    _face(S, k1, g, [(tuple(range(N)), LAMP)], m, .95)
    g = ring(.30, .040, -.35)
    k1 = S.add_v(g, wt)
    _face(S, k1, g, [(tuple(range(N)), LAMP_L)], m, 1.0)


def drape(S, a, l, wd, w, rg, n=2, col=MOSS):
    """Ragged moss, hanging straight down from a. w: weights top, weights bottom."""
    for i in range(n):
        x = np.array([rg.uniform(-.5, .5), rg.uniform(-.05, .05), rg.uniform(-.5, .5)]) * wd
        ll = l * rg.uniform(.55, 1.1)
        q = [np.array(a) + x + [0, .10, 0], np.array(a) + x * 1.1 - [0, ll * .5, 0], np.array(a) + x * .9 - [0, ll, 0]]
        c = mix(col, MOSS_L, rg.rand())
        blade(S, q, [wd * .5, wd * .62, 0], (x[0] + .01, .1, x[2] + .3), [c, mix(c, MOSS_L, .5)], [w[0], wmix(w[0], w[1], .7), w[1]], .15, under=[dk(c, .15), c])


def bough(S, a, d, l, w, rg, snowy=True):
    """Drooping fir branch: overlapping sprays, snow along its back."""
    d = xf.unit(np.array(d, float))
    s = xf.unit(np.cross(d, [0, 1.0, 0]))
    a = np.array(a, float)
    for i in range(3):
        t = i / 3
        o = a + d * l * t * .8 - np.array([0, l * .22 * t * t, 0])
        for sg in (1, -1):
            leaf(S, o, d * .75 + s * sg * .62 - [0, .22 + .2 * t, 0], l * (.66 - .12 * i), l * .27, (0, 1, 0), FIR if (i + sg) % 3 else FIR_D, w, .14, curl=-.10)
    leaf(S, a + d * l * .72 - [0, l * .11, 0], d - [0, .45, 0], l * .42, l * .22, (0, 1, 0), FIR, w, .14)
    if snowy:
        q = [a + [0, .07, 0], a + d * l * .30 + [0, .10, 0], a + d * l * .66 + [0, -.02 * l, 0], a + d * l * .98 - [0, .17 * l, 0]]
        blade(S, q, [l * .14, l * .30, l * .24, 0], (0, 1, 0), [SNOW, SNOW, SNOW], w, .28)


def build():
    B = [("root", None, (0, 0, 0)), ("hips", "root", (0, 8.1, 0)), ("spine", "hips", (0, 9.2, -.05)), ("chest", "spine", (0, 10.5, .05)), ("neck", "chest", (0, 12.2, .55)), ("head", "neck", (0, 13.15, 1.15)), ("jaw", "head", (0, 12.95, 1.45))]
    for k, s in (("l", 1), ("r", -1)):
        B += [("upper_leg_" + k, "hips", (s * .85, 7.75, 0)), ("lower_leg_" + k, "upper_leg_" + k, (s * 1.02, 4.35, .42)), ("foot_" + k, "lower_leg_" + k, (s * 1.08, .80, -.05)),
              ("arm_%s_1" % k, "chest", (s * 1.62, 11.75, .05)), ("arm_%s_2" % k, "arm_%s_1" % k, (s * 2.42, 8.75, -.10)), ("arm_%s_3" % k, "arm_%s_2" % k, (s * 2.62, 5.85, .30)),
              ("moss_%s_1" % k, "arm_%s_2" % k, (s * 2.50, 7.55, .0)), ("moss_%s_2" % k, "moss_%s_1" % k, (s * 2.50, 6.55, .0))]
    sk = Giant(B, TOE, sole=2.1)
    J = sk.J
    S = Sculpt()
    rg = rnd(71)
    c = Clay(.22)
    hp, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    c.egg((0, 8.0, 0), (1.05, .75, .72), hp, .5)
    c.limb((0, 7.9, 0), (0, 9.6, -.05), (.92, .66), (.72, .58), (hp, sp), .5)
    c.limb((0, 9.4, -.05), (0, 11.2, .05), (.72, .60), (1.05, .74), (sp, ch), .5)
    c.egg((0, 11.4, .02), (1.45, .85, .80), ch, .4)
    c.limb((0, 11.5, .20), (0, 13.0, 1.0), (.62, .60), (.34, .36), (ch, nk), .4)
    b = lambda n: {n + "_l": 1.0}
    c.limb((.62, 7.95, 0), (.98, 4.6, .38), (.50, .56), (.27, .31), b("upper_leg"), .4, both=True)
    c.egg((1.02, 4.40, .46), (.36, .46, .40), {"upper_leg_l": .5, "lower_leg_l": .5}, .2, both=True)             # knee burl
    c.limb((1.02, 4.35, .38), (1.08, .85, -.05), (.28, .32), (.23, .27), b("lower_leg"), .2, both=True)
    c.limb((1.08, .95, -.05), (1.08, .30, .10), (.34, .40), (.52, .72), b("foot"), .2, both=True)
    c.egg((1.55, 11.75, .05), (.55, .50, .52), {"chest": .5, "arm_l_1": .5}, .3, both=True)
    c.limb((1.62, 11.7, .05), (2.42, 8.8, -.10), (.36, .38), (.24, .26), {"arm_l_1": 1.0}, .3, both=True)
    c.egg((2.42, 8.72, -.12), (.32, .40, .34), {"arm_l_1": .5, "arm_l_2": .5}, .15, both=True)
    c.limb((2.42, 8.75, -.10), (2.62, 5.9, .30), (.24, .27), (.20, .21), {"arm_l_2": 1.0}, .15, both=True)
    c.egg((2.64, 5.70, .32), (.27, .36, .27), {"arm_l_3": 1.0}, .12, both=True)

    def paint(p, n):
        k = rg.rand()
        if n[1] > .72 and p[1] > 1:
            return SNOW if k > .25 else MOSS_L
        if p[1] < 1.1:
            return mix(BARK_D, BARK, k)
        return mix(BARK, BARK_L, .55 * k) if n[2] * .4 + n[0] * .3 + n[1] > -.1 else mix(BARK_D, BARK, .3 + .6 * k)
    skin(S, c, 900, .115, paint)
    wf = lambda p: c.weights(p[None])[0]
    cols = (BARK_L, BARK, BARK_D, WOOD)
    for s in (1, -1):
        k = "l" if s > 0 else "r"
        m = lambda *p: np.array(p, float) * [s, 1, 1]
        for i in range(5):                     # roots winding down the legs
            a = i / 5 * 2 * math.pi + .4 * s
            pts = []
            for j, y in enumerate((8.1, 6.6, 5.2, 3.9, 2.4, 1.1, .5)):
                t = (y - .45) / 7.85
                x0 = 1.08 - .38 * max(0, (t - .5) * 2)
                z0 = xf.pchip([.4, 4.4, 8.3], [.02, .42, 0], np.array([y]))[0]
                an = a + 1.1 * (1 - t) * (1 if i % 2 else -.6)
                r = .7
                pts.append(m(x0 + r * math.sin(an), y, z0 + r * math.cos(an)))
            strand(S, c, pts, .125 + .03 * (i % 3), .115, cols[i % 4], wf)
        for i in range(3):                     # and down the arms
            a = i / 3 * 2 * math.pi
            pts = []
            for j, y in enumerate((12.0, 10.4, 8.9, 7.4, 5.9)):
                x0 = xf.pchip([5.9, 8.75, 11.75], [2.62, 2.42, 1.62], np.array([min(y, 11.75)]))[0]
                an = a + .8 * j / 5 * (1 if i % 2 else -1)
                pts.append(m(x0 + .5 * math.sin(an), y, .0 + .5 * math.cos(an)))
            strand(S, c, pts, .10, .07, cols[(i + 1) % 4], wf)
        # feet: a flat sole and roots spreading from the heel to the toes
        ft = {"foot_" + k: 1.0}
        x0, z0 = J["foot_" + k][0], J["foot_" + k][2]
        lo = np.array([[x0 - .50, 0, z0 - .80], [x0 + .50, 0, z0 - .80], [x0 + .62, 0, z0 + .55], [x0 + .30, 0, z0 + TOE], [x0 - .30, 0, z0 + TOE], [x0 - .62, 0, z0 + .55]])
        up = np.array([[x0 - .38, .34, z0 - .60], [x0 + .38, .34, z0 - .60], [x0 + .46, .36, z0 + .40], [x0 + .24, .22, z0 + TOE - .12], [x0 - .24, .22, z0 + TOE - .12], [x0 - .46, .36, z0 + .40]])
        S.shell([lo, up], BARK_D, ft, True, True)
        for an, l in ((-38, 1.10), (-14, 1.22), (12, 1.23), (36, 1.12), (112, .92), (-112, .92), (165, .92), (-160, .90)):
            d = xf.ry(an) @ np.array([0, 0, 1.0])
            o = np.array([x0, 0, z0])
            S.pole([o + d * .18 + [0, .95, 0], o + d * .50 + [0, .48, 0], o + d * l * .78 + [0, .20, 0], o + d * l + [0, .05, 0]], [.17, .16, .115, .035], [BARK, BARK_L, BARK, BARK_D], 5, ft)
        snow_ = [(x0 + s * .05, .52, z0 + .55)]
        for q in snow_:
            leaf(S, np.array(q) - [0, .02, .30], (0, -.42, 1), .85, .62, (0, 1, .3), SNOW, ft, .14, sink=-.03)
        # hands: long twig fingers
        h = J["arm_%s_3" % k]
        hw = {"arm_%s_3" % k: 1.0}
        for i, (dx, dz, l) in enumerate(((-.30, .34, 1.35), (.0, .50, 1.65), (.32, .36, 1.55), (.40, -.05, 1.25), (-.36, -.10, .95))):
            a = h + [s * dx * .35, -.35, dz * .35]
            d = np.array([s * dx, -1.0, dz])
            S.pole([a, a + d * l * .34, a + d * np.array([.75, 1, .75]) * l * .68 + [0, 0, -.02], a + d * np.array([.35, 1, .30]) * l], [.095, .078, .058, .012], [BARK, BARK_L, BARK, BARK_D], 5, hw)
        # shoulders: snow, fir boughs, stubs of branches
        sw = nw(("chest", .5), ("arm_%s_1" % k, .5))
        for i, (x, y, z, dx, dz, l) in enumerate(((1.75, 12.05, .30, 1.0, .75, 1.9), (1.95, 11.85, -.15, 1.2, -.25, 2.1), (1.50, 12.10, -.40, .55, -1.0, 1.9), (1.20, 12.15, .50, .35, 1.0, 1.4))):
            bough(S, m(x, y, z), m(dx, .10, dz), l, sw, rg)
        branch(S, [m(1.55, 12.0, -.2), m(1.95, 12.75, -.45), m(1.85, 13.35, -.60), m(2.20, 13.95, -.62)], [.17, .13, .09, .015], BARK, sw, 5, .13, (), rg, 0, BARK_L)
        branch(S, [m(1.92, 12.70, -.44), m(2.45, 12.95, -.30), m(2.75, 13.35, -.25)], [.10, .07, .012], BARK, sw, 5, .10, (), rg, 0, BARK_L)
        leaf(S, m(1.40, 12.32, .05), m(.75, -.30, .1), 1.15, 1.05, (0, 1, 0), SNOW, sw, .18, sink=-.03)
        leaf(S, m(1.10, 12.25, -.10), m(-.4, -.05, -.6), 1.2, 1.0, (0, 1, 0), SNOW, ch, .16, sink=-.03)
        # moss from the forearms, elbows and hips
        mw = [{"arm_%s_2" % k: .7, "moss_%s_1" % k: .3}, {"moss_%s_1" % k: .4, "moss_%s_2" % k: .6}]
        for y, l in ((8.55, 2.0), (7.75, 2.3), (7.05, 1.7), (6.5, 1.2)):
            x = xf.pchip([5.9, 8.75], [2.62, 2.42], np.array([y]))[0]
            drape(S, m(x, y, -.06 + (8.75 - y) * .13), l, .55, mw, rg, 3)
        drape(S, m(1.95, 10.3, .0), 1.5, .5, [{"arm_%s_1" % k: 1.0}] * 2, rg, 2)
        drape(S, m(.98, 7.55, .42), 1.5, .6, [hp, {"upper_leg_" + k: 1.0}], rg, 3)
        drape(S, m(1.02, 4.45, .80), .9, .45, [{"lower_leg_" + k: 1.0}] * 2, rg, 2)
    for i in range(8):                         # bark plates up the trunk
        a = i / 8 * 2 * math.pi
        pts = [np.array([1.5 * math.sin(a + .16 * j * (1 if i % 2 else -1)), y, 1.5 * math.cos(a + .16 * j * (1 if i % 2 else -1))]) for j, y in enumerate((7.6, 8.5, 9.5, 10.5, 11.4))]
        strand(S, c, pts, .15, .13, cols[i % 4], wf, sink=.2)
    for i in range(7):
        a = i / 7 * 2 * math.pi
        d = np.array([math.sin(a), 0, math.cos(a)])
        p, n = c.cast(np.array([0, 10.9, .05]) + d * 3, -d)
        drape(S, p + n * .04, rg.uniform(1.0, 1.9), .62, [ch, sp], rg, 2)
    # lights inside
    hollow(S, c, (.18, 10.95, 0), (.12, .05, 1), .74, 1.10, ch, 8)
    hollow(S, c, (-.36, 9.55, 0), (-.35, 0, 1), .42, .62, sp, -14)
    hollow(S, c, (.55, 11.1, 0), (.35, .1, -1), .55, .85, ch, -10)
    hollow(S, c, (1.0, 6.45, 0), (.9, 0, .5), .36, .56, {"upper_leg_l": 1.0}, 10)
    hollow(S, c, (-.80, 7.0, 0), (-.5, 0, -1), .34, .52, {"upper_leg_r": 1.0}, 6)
    hollow(S, c, (-2.0, 10.4, 0), (-.7, 0, .8), .26, .40, {"arm_r_1": 1.0}, 0)
    head(S, J, rg)
    return sk, S, clips(sk), dict(walk=1.6)


def head(S, J, rg):
    o = J["head"]
    w = {"head": 1.0}
    H = Sculpt()
    c = Clay(.06)
    c.egg((0, .16, .05), (.44, .46, .52), w, .12)
    c.limb((0, .06, .35), (0, -.36, 1.62), (.36, .34), (.17, .16), w, .16)
    c.egg((.26, .22, .42), (.18, .13, .30), w, .10, xf.ry(16), both=True)
    c.egg((.30, .04, .50), (.15, .14, .20), w, .07, xf.ry(24), both=True, cut=True)
    skin(H, c, 200, .05, lambda p, n: mix(WOOD, BARK_L, .7 * rg.rand()) if n[1] > -.3 else mix(BARK, BARK_L, .4))
    j = Clay(.04)
    j.limb((0, -.24, .35), (0, -.52, 1.35), (.22, .13), (.10, .07), {"jaw": 1.0}, .05)
    skin(H, j, 40, .05, lambda p, n: BARK)
    for s in (1, -1):
        n = xf.unit(np.array([s * .62, .12, .78]))
        p, _ = c.cast(np.array([s * .30, .05, .50]) + n * .8, -n)
        u = xf.unit(np.cross([0, 1.0, 0], n))
        v = np.cross(n, u)
        ring = lambda r, l: [p + n * l + (u * math.cos(a) * r + v * math.sin(a) * r * .82) for a in np.arange(7) * 2 * math.pi / 7]
        for r, l, col, e in ((.190, .015, BARK_D, 0), (.140, .030, EYE, .95), (.070, .045, lin("#F2FFFC"), 1.0)):
            q = ring(r, l)
            i = H.add_v(q, w)
            _face(H, i, q, [(tuple(range(7)), col)], n, e)
        for x, y, z, dx, dy, dz, l, wd, cc in ((.20, .42, .55, .30, .10, -1, 1.05, .34, WOOD), (.42, .10, .10, .70, -.35, -.8, .95, .36, BARK_L), (.34, -.20, .20, .45, -.80, -.6, .85, .30, BARK), (.10, .30, .95, .12, .12, -1, .80, .20, WOOD)):
            leaf(H, (s * x, y, z), (s * dx, dy, dz), l, wd, (s * .6, .8, .2), cc, w, .18, sink=.0, curl=.06)          # splintered cheek and brow
        for i in range(3):              # beard of moss
            q = [np.array([s * (.06 + .10 * i), -.36 - .04 * i, 1.05 - .34 * i]), np.array([s * (.08 + .11 * i), -.80 - .05 * i, .98 - .34 * i]), np.array([s * (.07 + .10 * i), -1.25 - .10 * i, .94 - .34 * i])]
            blade(H, q, [.18, .22, 0], (s * .6, 0, .8), [MOSS, MOSS_L], {"jaw": 1.0} if i < 2 else w, .15, under=[dk(MOSS, .15), MOSS])
        # crown: two great limbs, a brow tine and thorns
        k = lambda pts, r, sn=.15, ice=(): branch(H, [np.array([s * x, y, z]) for x, y, z in pts], r, BARK, w, 5, sn, ice, rg, 0, BARK_L)
        y = 1.0 if s > 0 else .93
        k(((.22, .42, -.05), (.75, .95, -.40), (1.65, 1.35, -.75), (2.45, 1.95 * y, -.80), (3.05, 2.05 * y, -.55), (3.75, 2.75 * y, -.35)), (.20, .19, .165, .135, .10, .015), ice=((.45, .5), (.58, .75), (.74, .5)))
        k(((1.55, 1.30, -.72), (1.75, 2.20 * y, -1.05), (1.60, 2.95 * y, -1.00), (2.00, 3.75 * y, -.80)), (.15, .125, .09, .015))
        k(((1.70, 2.10 * y, -1.02), (2.35, 2.60 * y, -1.20), (2.60, 3.25 * y, -1.10)), (.095, .07, .012), .11)
        k(((.70, .90, -.38), (.72, 1.75, -.35), (.45, 2.45, -.15), (.62, 3.10, .05)), (.13, .11, .08, .012), .12)
        k(((.50, .70, -.22), (.95, 1.05, .35), (1.05, 1.60, .85), (1.45, 1.95, 1.15)), (.12, .10, .07, .012), .11, ((.5, .4),))
        k(((2.40, 1.90 * y, -.80), (2.95, 1.55, -1.10), (3.55, 1.70, -1.25)), (.10, .075, .012), .11, ((.45, .5), (.7, .35)))
        k(((3.0, 2.05 * y, -.56), (3.05, 2.75 * y, -.45), (3.35, 3.20 * y, -.40)), (.08, .06, .010), .10)
        for a, d, l in (((1.70, 1.38, -.76), (.6, .05, .9), 1.1), ((2.50, 1.95 * y, -.80), (.8, .1, -.6), 1.2), ((.62, 1.9, -.28), (.8, .1, .7), .85)):
            bough(H, np.array(a) * [s, 1, 1], np.array(d) * [s, 1, 1], l, w, rg)
        for x, y_, z, l in ((1.2, 1.12, -.58, .9), (2.1, 1.66, -.78, 1.2), (2.75, 1.72, -1.0, .8)):
            drape(H, (s * x, y_, z), l, .30, [w, w], rg, 2)
    leaf(H, (0, .60, .30), (0, .05, -1), .95, .72, (0, 1, 0), SNOW, w, .20, sink=-.02)
    S.add(H, None, o)


# ------------------------------------------------------------------ motion
STAND = {"hips.y": -.16, "foot_l.z": .55, "foot_r.z": -.40, "foot_l.x": .10, "foot_r.x": .10, "lower_leg_l.out": .15, "lower_leg_r.out": .15, "spine.pitch": 3, "chest.pitch": 5, "neck.pitch": 4, "head.pitch": 3,
         "arm_l_1.pitch": -4, "arm_r_1.pitch": 5, "arm_l_1.roll": 3, "arm_r_1.roll": -3, "arm_l_2.pitch": -12, "arm_r_2.pitch": -10, "arm_l_3.pitch": -6, "arm_r_3.pitch": -6}


def clips(sk):
    C = {}

    def loose(p, C_, a=1.0):
        o = {}
        for k, ph in (("l", 0.0), ("r", .4)):
            o["moss_%s_1.pitch" % k] = 4 * a * C_(ph + .30)
            o["moss_%s_2.pitch" % k] = 6 * a * C_(ph + .42)
            o["moss_%s_1.roll" % k] = 3 * a * C_(ph + .15)
            o["moss_%s_2.roll" % k] = 5 * a * C_(ph + .27)
        return o

    def still(p, C_):
        return dict(loose(p, C_, .8), **{"hips.x": .10 * C_(.0), "hips.roll": .8 * C_(.0), "spine.roll": -1.0 * C_(.05), "chest.roll": -.9 * C_(.1), "chest.pitch": 1.1 * C_(.2, 2), "spine.pitch": .5 * C_(.16, 2), "neck.pitch": 1.2 * C_(.28, 2), "arm_l_1.roll": 1.2 * C_(.24, 2), "arm_r_1.roll": -1.2 * C_(.26, 2), "arm_l_1.pitch": 1.6 * C_(.3), "arm_r_1.pitch": 1.6 * C_(.45), "arm_l_2.pitch": 2.0 * C_(.38), "arm_r_2.pitch": 2.0 * C_(.53), "arm_l_3.pitch": 3 * C_(.46), "arm_r_3.pitch": 3 * C_(.6)})
    C["stand"] = sk.clip(8.0, True, still, [(0, {"head.yaw": 0, "neck.yaw": 0, "head.roll": 0}), (1.5, {"head.yaw": 0}), (3.2, {"head.yaw": 16, "neck.yaw": 8, "head.roll": 4}), (4.6, {"head.yaw": 16, "neck.yaw": 8}), (6.6, {"head.yaw": -10, "neck.yaw": -4, "head.roll": -3}), (8.0, {})], STAND)
    z = still(np.zeros(1), lambda ph, h=1: np.cos(-2 * np.pi * h * ph))
    s0 = dict(STAND)
    for k, v in z.items():
        s0[k] = s0.get(k, 0) + float(np.atleast_1d(v)[0])
    for k in ("head.yaw", "neck.yaw", "head.roll", "chest.yaw", "spine.yaw", "hips.yaw", "hips.pitch", "hips.z", "jaw.pitch", "arm_l_1.yaw", "arm_r_1.yaw"):
        s0.setdefault(k, 0)
    up = lambda **d: {k.replace("__", "."): v for k, v in d.items()}
    C["look"] = sk.clip(5.0, False, None, [(0, s0), (.7, up(neck__pitch=-6, head__pitch=-4, head__yaw=-6)), (1.9, up(spine__yaw=8, chest__yaw=15, neck__yaw=24, head__yaw=30, neck__pitch=14, head__pitch=22, chest__pitch=9, arm_l_1__pitch=10, arm_r_1__pitch=-10)), (2.6, up(head__roll=0, head__yaw=32)), (3.1, up(head__roll=14, head__pitch=25, moss_l_2__pitch=8)), (3.8, up(head__roll=13, head__yaw=30, neck__yaw=24, chest__yaw=15, spine__yaw=8, neck__pitch=14)), (5.0, s0)], s0)
    C["bend"] = sk.clip(7.0, False, None, [(0, s0), (.6, up(chest__pitch=1, neck__pitch=0, hips__y=-.10)),
                                          (2.6, up(hips__y=-1.55, hips__z=-1.25, hips__pitch=34, spine__pitch=20, chest__pitch=24, neck__pitch=12, head__pitch=2, arm_r_1__pitch=-62, arm_r_2__pitch=-26, arm_r_3__pitch=-18, arm_l_1__pitch=-34, arm_l_2__pitch=-40, arm_l_3__pitch=10, moss_l_1__pitch=2, moss_r_1__pitch=8)),
                                          (3.3, up(hips__y=-1.72, head__yaw=0, head__roll=0, head__pitch=-6, arm_r_3__pitch=-30)), (4.0, up(head__yaw=14, head__roll=10, hips__y=-1.68, arm_r_3__pitch=-8, arm_r_1__pitch=-60)), (4.6, up(head__yaw=8, hips__y=-1.60, head__pitch=0, chest__pitch=24, spine__pitch=20, hips__pitch=34, hips__z=-1.25)), (6.3, up(hips__y=-.12, chest__pitch=0, neck__pitch=-2, arm_r_1__pitch=8, arm_l_1__pitch=2, moss_l_1__pitch=6, moss_r_1__pitch=6)), (7.0, s0)], s0)
    base = {k: v for k, v in STAND.items() if not k.startswith("foot")}
    base.update({"hips.y": -.42, "spine.pitch": 5, "chest.pitch": 7})

    def wb(p, C_):
        return dict(loose(p, C_, 1.6), **{"hips.y": .13 * C_(.31, 2), "hips.x": .30 * C_(.29), "hips.yaw": -8 * C_(.0), "hips.roll": 2.6 * C_(.24), "spine.yaw": 5 * C_(.03), "spine.roll": -2.2 * C_(.27), "chest.yaw": 8 * C_(.06), "chest.roll": -2.4 * C_(.32), "chest.pitch": 1.6 * C_(.10, 2), "neck.pitch": 2.4 * C_(.20, 2), "head.pitch": -2.2 * C_(.27, 2), "neck.yaw": -3 * C_(.10), "head.yaw": -3 * C_(.14), "head.roll": 2.0 * C_(.38),
                                          "arm_l_1.pitch": 15 * C_(.05), "arm_r_1.pitch": -15 * C_(.05), "arm_l_2.pitch": -4 + 9 * C_(.13), "arm_r_2.pitch": -4 - 9 * C_(.13), "arm_l_3.pitch": 9 * C_(.21), "arm_r_3.pitch": -9 * C_(.21)})
    C["walk"] = sk.gait(1.6, 120, .66, .95, wb, base, mid=.10, push=36, swing=22, strike=-9, wide=.12, back=(.9, 1.0), arc=.75)
    return C


SPEC = dict(height=17.0, budget=6000, ao=2.2, loops=["stand", "walk"], notes="walk takes 4 s and 6.4 m; `ankle` is above the flat sole; legs are two straight segments with the knee in front, so code can place the steps; bend lowers the head to about 6 m and one hand to the ground")
