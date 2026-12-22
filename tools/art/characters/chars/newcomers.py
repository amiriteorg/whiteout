"""Who comes with the adventure: Orm the Wayfarer, after docs/concept/wayfarer.jpg."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from .players import dims, line, tail

# the Wayfarer's sheet, a step darker than it should read
SLATE, SLATE_D = lin("#40425A"), lin("#2E3044")
SNOW, SNOW_D = lin("#BDAE95"), lin("#A0917A")
COPPER = lin("#94452C")
WOOL, WOOL_D = lin("#A2742A"), lin("#7C581F")
OLDHAIR, OLDHAIR_D = lin("#B4B1B0"), lin("#918F93")
BONE, FROST = lin("#C9BCA0"), lin("#7FA6B4")


def mitten(m, rig, s=1.0, col=WOOL, mark=SNOW):
    """A thick knitted mitten that still closes round a haft: one broad finger on both hinges, a thumb of its own."""
    y0 = -(rig.d["uarm"] + rig.d["farm"])
    ring = lambda y, x, hx, hz, z=0.0, n=8: oval(y0 + y * s, hx * s, hz * s, hz * s, n, cx=x * s, cz=z * s, ph=.5, pw=2.6)
    wr = lambda p: nw(("lower_arm_l", float(xf.sm(y0 + .012, y0 + .045, p[1]))), ("hand_l", 1 - float(xf.sm(y0 + .012, y0 + .045, p[1]))))
    M = Sculpt()
    M.shell([ring(.060, 0, .040, .045), ring(.020, 0, .034, .039), ring(-.012, .003, .032, .043, .001), ring(-.045, .003, .031, .047, .001), ring(-.075, -.001, .028, .047, .000)], lambda i, j: lt(col, .10) if i == 0 else (col if (i + j) % 2 else dk(col, .06)), wr, True, True)
    C = Cast(M)
    for uv, wd in (([(-.040, .017), (-.02, .030), (0, .017), (.02, .030), (.040, .017)], .010), ([(-.040, -.002), (-.02, .011), (0, -.002), (.02, .011), (.040, -.002)], .010)):      # the zigzag on the back
        stroke(M, C, [(u * s, v * s) for u, v in uv], wd * s, mark, 90, y0 - .018 * s, lift=.003)
    m.merge(M)
    k = lambda t: nw(("hand_l", 1 - t), ("finger_l_1", t))
    a, b, c = k(.5), nw(("finger_l_1", .5), ("finger_l_2", .5)), {"finger_l_2": 1.0}
    m.shell([ring(-.066, -.003, .025, .046, 0, 7), ring(-.098, -.013, .025, .047, 0, 7)], col, [a, b], False, True)
    m.shell([ring(-.096, -.013, .024, .046, 0, 7), ring(-.124, -.026, .021, .043, 0, 7), ring(-.143, -.040, .012, .030, 0, 7)], [dk(col, .06), col], [b, c, c], True, True)
    m.shell([ring(-.012, -.006, .018, .017, .036, 6), ring(-.048, -.018, .018, .018, .056, 6), ring(-.080, -.030, .012, .012, .060, 6)], [col, lt(col, .08)], wr, True, True)


def long_coat(rig, gw, belt, hem, rh, rt, phs, col, rows=8, fold=.012, seed=21, th=.012):
    """Like the others' coats, but every facet has its own colour: col(row, phi)."""
    K = Sculpt()
    g = skirt(belt, rt, hem, rh, phs, rows, fold, seed, bulge=.10)
    for j in range(len(phs)):
        g[-2, j] = g[-1, j] + xf.unit(g[-3, j] - g[-1, j]) * .058
    K.sheet(g, lambda i, j: col(i, (phs[j] + phs[j + 1]) / 2), th, inner=dk(SLATE, .42), w=gw)
    return K, g


def orm():
    """Orm, the Wayfarer: tall, old, unhurried. Slate coat, the ivory cape across his back, ochre wool, and the staff that is never out of his hand."""
    sc = [(-.004, 1.420, -.150), (-.004, 1.330, -.190), (-.004, 1.245, -.205), (-.004, 1.165, -.210), (-.004, 1.080, -.205)]        # the cape's point hangs on the scarf bones
    d = dims(.092, .420, .445, .098, 1.075, 1.235, 1.490, 1.562, .172, 1.425, .262, .240, 14, (-.072, .092, .172, .024), (0, 1.26, -.20), sc, 1.140, .335, .345, .165, coat_open=1,
             hand_s=1.12, calm=.35, scarf_sim=dict(k=70.0, k2=40.0, damp=7.0, grav=9.8, drag=1.0, quad=.10, flut=.35, r=.19), sit_coat={"coat.fwd": 38, "coat.back": 54}, dead_coat={"coat.side": 14, "coat.fwd": -5, "coat.back": -15, "coat.back2": -8},
             hair_1=(-.030, 1.590, -.165), hair_2=(-.052, 1.500, -.225), hair_tip=(-.064, 1.345, -.262), hair_sim=dict(k=60.0, k2=34.0, damp=5.0, grav=9.8, drag=.8, flut=.35))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, 1.105, .335, split=True)
    tw = torso_w(rig)
    T = Sculpt()
    torso(T, [(1.090, .138, .112, .112, 0), (1.145, .130, .106, .106, 0), (1.21, .150, .118, .122, 0), (1.31, .172, .124, .132, -.004), (1.39, .178, .110, .126, -.008), (1.455, .130, .084, .100, -.01), (1.51, .066, .058, .064, -.01)], SLATE, gw, 12, 5)
    left = lambda p: 6 < p % 360 < 196                          # his left side, from the front opening round to the middle of the back, is faced with ivory
    hem = polar([(7, .385), (40, .345), (90, .325), (140, .330), (196, .335), (230, .325), (270, .330), (320, .345), (353, .385)])
    phs = [8, 24, 42, 60, 80, 100, 120, 140, 160, 180, 196, 214, 234, 254, 274, 294, 314, 334, 352]
    pan = lambda i, p: (SNOW if i < 6 else lt(SNOW, .05)) if (left(p) and (i >= 5 or p < 24)) else (COPPER if i == 6 else SLATE)
    K, g = long_coat(rig, gw, 1.142, hem, polar([(8, .225), (45, .310), (90, .345), (140, .345), (180, .325), (220, .345), (270, .345), (315, .310), (352, .225)]), polar([(0, .112), (90, .134), (180, .112), (270, .134)]), phs, pan)
    KC, TC = Cast(K), Cast(T)
    # the mountains that stand out of the ivory: solid peaks, a slate chevron in each
    top = lambda p: float(np.interp(p, phs, g[5, :, 1]))
    for p0, s, h in ((62, .150, .100), (96, .105, .065), (150, .150, .105), (180, .110, .070)):
        for k in range(3):         # a peak filled with lines that lie on the cloth
            u = 1 - k / 3
            stroke(S, KC, [(-.5 * s * u, -.012), (0, h * u), (.5 * s * u, -.012)], .046, SNOW, p0, top(p0), lift=.006, seg=.07)
        stroke(S, KC, [(-.44 * s, -.062), (-.02 * s, h * .30), (.40 * s, -.055)], .020, SLATE, p0, top(p0), lift=.010, seg=.07)
    # facings, the ivory panel beside the opening, the long rust strip on the other side
    pw = lambda p: gw(np.array([max(p[0], .024), p[1], p[2]]))          # it belongs to the left half, also where it crosses the middle
    def over(a, y, l):              # in front of the opening the cloth hangs as far out as beside it
        if y > 1.10:
            return TC.ring(a, y, .024)[0]
        p = KC.ring(max(a, 9), y, l)[0]
        q = math.hypot(p[0], p[2])
        return np.array([math.sin(math.radians(a)) * q, p[1], math.cos(math.radians(a)) * q])
    col_ = np.array([[over(a, y, .016 + .004 * (i % 2)) for a in q] for i, (y, q) in enumerate(((1.135, (4, 14, 26)), (.96, (-1, 13, 30)), (.80, (-4, 13, 33)), (.62, (-4, 13, 35)), (.43, (-3, 13, 35))))])
    S.sheet(col_, lambda i, j: SNOW if (i + j) % 2 else lt(SNOW, .06), .009, ref=(0, .8, 0), w=pw, top=True)
    strap(S, KC, line((-14, 1.10), (-13, .800), 5), .040, .009, HIDE, .012)
    strap(S, KC, line((-13, .80), (-12, .400), 6), .044, .008, COPPER, .012)
    S.block(KC.ring(-13, .800, .024)[0], (.036, .030, .012), BRASS, w=KC.ring(-13, .8)[2])
    S.sheet(skirt(1.140, .104, .56, .170, range(-60, 61, 20), 4, .006, 6), BARK_D, .007, w=garment_w(rig, 1.10, .54))
    for a in (90, 150, 214, 254, 300):
        strap(S, KC, line((a, 1.04), (a, .50 if a > 196 else .56), 6), .009, .004, dk(SLATE, .24), .001)
    strap(S, TC, [(-26, 1.44), (-14, 1.36), (-4, 1.26), (2, 1.17)], .016, .006, dk(SLATE, .25), .003)
    # belt, its loops, and what hangs from it
    strap(S, TC, [(a, 1.140) for a in range(0, 360, 30)], .056, .013, HIDE, .006, closed=True)
    for a in (-38, 8, 42, 120, 165, 210):
        strap(S, TC, [(a, 1.176), (a, 1.104)], .022, .008, HIDE_D, .018)
    strap(S, KC, line((44, 1.10), (47, .935), 4), .046, .009, HIDE, .012)
    strap(S, KC, line((46, .945), (47, .905), 3), .048, .011, COPPER, .012)
    hw = nw(("hips", .8), ("coat_l_1", .2))
    c = TC.ring(16, 1.115, .034)[0]
    S.torus(c + [0, -.012, .006], .031, .031, .0075, IRON, 9, 5, xf.rx(82) @ xf.rz(0), hw)
    S.block(c + [0, .020, .000], (.018, .036, .016), HIDE_D, w=hw)
    S.clump([c + [-.018, -.036, .010], c + [-.022, -.085, .016], c + [-.026, -.175, .016]], [.012, .024, 0], [.008, .013, 0], (0, 0, 1), BONE, hw)
    S.block(c + [-.018, -.042, .010], (.016, .022, .014), COPPER, w=hw)
    S.clump([c + [.014, -.034, .012], c + [.022, -.095, .020], c + [.030, -.205, .018]], [.014, .038, 0], [.006, .012, 0], (0, 0, 1), FROST, hw)
    S.pole([c + [.002, -.036, .006], c + [.004, -.150, .006]], [.004, .004], HIDE_D, 4, hw)
    # satchel at the right hip, its strap over the left shoulder
    strap(S, TC, [(-52, 1.165), (-34, 1.21), (-12, 1.27), (10, 1.335), (28, 1.395), (40, 1.44)], .036, .010, HIDE, .014)
    strap(S, TC, [(-98, 1.150), (-128, 1.175), (-160, 1.215), (170, 1.27)], .036, .010, HIDE, .010)
    satchel(S, KC, -76, .930, (.235, .200, .095), HIDE, {"hips": .78, "coat_r_1": .22}, .010, 3, BRASS, flap=.60)
    p, n, _ = KC.ring(-76, .930)
    a = math.radians(-76)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1) @ xf.rz(3)
    q = Sculpt()
    q.block((0, -.029, .062), (.238, .016, .010), COPPER)
    q.block((0, .104, .010), (.242, .014, .100), COPPER)
    for s in (1, -1):
        q.block((s * .090, -.084, .052), (.048, .030, .012), COPPER)
        q.block((s * .108, .105, .0), (.020, .050, .030), BRASS)
    S.add(q, M, p + f * (.095 * .45 + .010), {"hips": .78, "coat_r_1": .22})
    S.add(T); S.add(K)
    # legs: wide ivory trousers, slate bindings, heavy boots
    breeches(S, rig, [(.96, .088, .088, .098), (.80, .088, .094, .098), (.62, .092, .100, .100), (.48, .100, .110, .108), (.385, .108, .116, .114), (.325, .102, .108, .106), (.300, .074, .080, .084)], SNOW_D, (.80, 1.10, .126, .096, .104), KC, dk(SLATE, .1), jit=.009)
    boots(S, rig, [(.215, .064, .066, .074), (.16, .061, .064, .072), (.090, .058, .068, .066)], BOOTC_D, wid=.060, hi=.108, cap=BOOTC, instep=1.08)
    leg_ring(S, rig, .315, .225, .066, .072, SLATE, 8)
    leg_ring(S, rig, .262, .185, .068, .074, SLATE_D, 8)
    for y in (.262, .212):
        leg_ring(S, rig, y + .010, y - .012, .074, .075, HIDE, 8)
    for s in (1, -1):              # a pale strap over the instep
        k = "l" if s > 0 else "r"
        x = s * d["hipx"]
        S.shell([np.array([[x - .062, .010, z], [x - .052, .066, z - .004], [x - .024, .088, z - .012], [x + .024, .088, z - .012], [x + .052, .066, z - .004], [x + .062, .010, z]]) + [0, e, 0] for z, e in ((.070, -.004), (.071, .006), (.095, .001), (.096, -.010))], SNOW_D, {"foot_" + k: 1.0})
    # arms: a tight sleeve inside a wide one with a deep ivory cuff
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.036, .038, .050), (.004, .066, .076), (.07, .074, .082), (.17, .076, .084), (.25, .084, .094), (.32, .094, .106), (.345, .092, .104)], SLATE, 8, None, None, 7, .005)
            rg = rnd(12)
            m.shell([oval(-y, a_, a_ * 1.12, a_ * 1.12, 8, ph=.5) + rg.uniform(-.004, .004, (8, 3)) for y, a_ in ((.322, .066), (.314, .098), (.360, .110), (.410, .118), (.414, .084))], [SNOW, SNOW, lt(SNOW, .06), dk(SNOW, .5)], arm_w(rig))
            m.shell([oval(-y, r_, r_ * 1.10, r_ * 1.10, 7, ph=.5) for y, r_ in ((.375, .060), (.430, .050), (.476, .042))], SLATE_D, arm_w(rig))
            mitten(m, rig, 1.12)
        S.add(arm_part(rig, k, arm))
    # the big slate collar, a hood that is never up; ochre scarf inside it
    hood_down(S, rig, 1.462, .092, .215, .215, .060, SLATE, SLATE_D, zf=.140, vee=.090, puff=1.05, n=14)
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.478, .004), .094, .092, lambda j: .034 + .006 * (j % 2), lambda j, k: WOOL if (j + k) % 3 else lt(WOOL, .12), 10, 5, xf.rx(12) @ xf.rz(5), nk, 1.05, 3, .005)
    S.torus((0, 1.516, .008), .074, .072, lambda j: .026 + .005 * ((j + 1) % 2), lambda j, k: lt(WOOL, .08) if (j + k) % 3 else WOOL, 9, 5, xf.rx(2) @ xf.rz(-6), nk, 1.10, 5, .004)
    S.sheet(np.array([[TC.ring(p_, y_, l_)[0] for p_ in q_] for y_, q_, l_ in ((1.470, (-40, 0, 40), .052), (1.415, (-28, -2, 26), .052), (1.355, (-16, -4, 8), .036), (1.300, (-6, -4, -1), .020))]), lambda i, j: WOOL if (i + j) % 2 else lt(WOOL, .10), .011, ref=(0, 1.35, 0), w={"chest": 1.0}, top=True)
    # the cape: thrown over the left shoulder, across the whole back, down to one point
    ph = [8, 24, 42, 62, 80, 98, 116, 134, 150, 165, 180, 195, 210, 226, 242, 256]
    low = polar([(8, 1.385), (24, 1.270), (42, 1.215), (62, 1.175), (80, 1.150), (98, 1.170), (116, 1.215), (134, 1.200), (150, 1.165), (165, 1.110), (180, 1.050), (195, 1.120), (210, 1.185), (226, 1.245), (242, 1.300), (256, 1.355)])
    cg = np.zeros((5, len(ph), 3))
    rg = rnd(9)
    for j, a_ in enumerate(ph):
        r = math.radians(a_)
        b = .5 - .5 * math.cos(r)
        lo = low(a_)
        for i, t in enumerate((0, .16, .42, .72, 1)):
            y = 1.488 - .02 * (1 - b) + (lo - 1.488 + .02 * (1 - b)) * t
            wide = .318 if a_ < 130 else .292
            rx = .135 + (wide - .135) * float(xf.sm(0, .46, t)) + .012 * t
            rz = (.120 if b < .5 else .150) + ((.186 if b < .5 else .246) - (.120 if b < .5 else .150)) * float(xf.sm(0, .36, t)) - .030 * t * (b > .7)
            fo = .008 * (1 if (j + i) % 2 else -1) * (0 < i)
            cg[i, j] = [math.sin(r) * (rx + fo), y + (rg.uniform(-.006, .006) if 0 < i < 4 else 0), math.cos(r) * (rz + fo) - .012]
    CP = Sculpt()
    CP.sheet(cg, lambda i, j: SNOW if (i * 2 + j) % 3 else lt(SNOW, .10), .013, inner=dk(SNOW, .4), w=cape_w(rig, 1.44, .60, tail=(1.36, 1.10)))
    S.add(CP)
    CC = Cast(CP)
    for uv, w_ in (([(-.046, .060), (-.046, .020), (0, -.018), (.046, .020), (.046, .060)], .017), ([(-.022, .055), (0, .078), (.022, .055)], .015), ([(-.055, -.018), (0, -.064), (.055, -.018)], .015)):     # his mark
        stroke(S, CC, uv, w_, SLATE, 180, 1.215, lift=.006)
    # head: weathered, long ears, everything swept back to one short plait
    skin, warm = lin("#C08262"), lin("#A35A41")
    hd, o, H = head(S, rig, skin, warm, lin("#A5A2A3"), H=.246, ear=.74, earup=13, brow_t=1.9, frown=.62, wide=1.0, jaw=1.03, old=True, mouth=-.1, lids=.55, eye=lin("#5A3A22"), neck_r=.056)
    wayfarer_hair(S, rig, hd, o, H, d)
    st = dict(staff=1, tempo=1.18, stance={"h.y": -.012, "aB.abd": 13, "fB.x": .055, "chest.pitch": 2}, idle={"h.x": -.045, "h.roll": -3, "spine.roll": 2, "chest.roll": 1.5, "aL.swing": 1, "aL.abd": 15, "head.yaw": 4, "fL.x": .10, "fL.z": .06, "chest.pitch": 2},
              gait=dict(walk=dict(arm=(0, 20), roll=3, bob=.022, clean=2, lean=4), run=dict(arm=(4, 34), lean=10, clean=6), sprint=dict(lean=16)))
    return rig, S, st


def wayfarer_hair(S, rig, skull, o, H, d):
    c, lo, hi = OLDHAIR, OLDHAIR_D, lt(OLDHAIR, .14)
    knot = o + np.array([-.06, .30, -.60]) * H
    combed(S, skull, o, H, c, (.34, -.56), line=[(0, .925), (20, .905), (40, .83), (56, .70), (72, .60), (92, .555), (110, .36), (134, .18), (158, .10), (180, .06)], lift=(.006, .050, .080, .090, .085, .060), n=9)
    # broad strands from the brow over the crown, one heavy one down behind each ear
    for x0, x1, y1, up in ((.06, .15, .62, .10), (-.08, -.17, .60, .13), (.20, .30, .50, .05), (-.21, -.30, .48, .07)):
        lock(S, o, H, [(x0, .93, .33), (x0 * 1.1 + x1 * .1, 1.045 + up * .62, .04), ((x0 + x1) / 2, .94 + up * .5, -.34), (x1 * .5 - .03, y1 - .16, -.57)], (.13, .24, .24, 0), (.03, .075, .075, 0), (x0 * 1.4, 1, -.05), hi if x0 > 0 else c)
    for s in (1, -1):
        lock(S, o, H, [(s * .30, .72, .20), (s * .385, .68, -.02), (s * .37, .50, -.30), (s * .16 - .03, .30, -.56)], (.12, .22, .25, 0), (.03, .06, .08, 0), (s, .3, -.1), lo if s > 0 else c)
        lock(S, o, H, [(s * .335, .40, -.18), (s * .37, .22, -.28), (s * .30, .02, -.42), (s * .20, -.16, -.46)], (.16, .24, .20, 0), (.05, .08, .06, 0), (s, .1, -.5), c if s > 0 else lo, w=nw(("head", .8), ("hair_1", .2)))
        # sideburns that run into the beard
        lock(S, o, H, [(s * .315, .62, .17), (s * .345, .44, .20), (s * .325, .24, .23)], (.10, .15, .10), (.03, .045, .04), (s, .05, .4), hi if s > 0 else c)
    beard(S, o, H, lt(c, .06), 1.02, .20, .50, 1.12, lip=.262, tips=6)
    for s in (1, -1):            # the moustache hangs past the corners of the mouth
        lock(S, o, H, [(s * .01, .300, .490), (s * .14, .255, .500), (s * .27, .11, .44)], (.09, .13, 0), (.04, .06, 0), (0, .3, 1), lt(c, .16))
    P_ = [np.array(d["hair_1"]), np.array(d["hair_2"]), np.array(d["hair_tip"])]

    def wf(p):
        t = float(xf.sm(P_[1][1] + .05, P_[1][1] - .05, p[1]))
        w = nw(("hair_1", 1 - t), ("hair_2", t))
        h = float(xf.sm(P_[0][1] - .07, P_[0][1] + .01, p[1]))
        return wmix(w, {"head": 1.0}, h) if h > 0 else w
    S.blob(knot, np.array([.20, .20, .15]) * H, c, 7, 4, {"head": .8, "hair_1": .2}, smooth=False)
    braid(S, [P_[0] + [.008, .035, .015], P_[0], P_[1], P_[2]], .088, .046, c, wf, 6, .66, None, .8)
    # leather wound round the end, and the brush below it
    dr = xf.unit(P_[2] - P_[1])
    e = P_[2] - dr * .035
    wrap_ = [e - dr * .020, e - dr * .004, e + dr * .012, e + dr * .028]
    S.pole([p for p in wrap_], [.026, .030, .029, .024], HIDE, 7, wf)
    S.pole([e - dr * .006, e + dr * .006], [.033, .033], COPPER, 7, wf)
    S.clump([e + dr * .022, e + dr * .060, e + dr * .125], [.036, .052, 0], [.030, .042, 0], (0, .1, -1), hi, wf)
    S.clump([e + dr * .022, e + dr * .050, e + dr * .100], [.030, .046, 0], [.026, .036, 0], (0, .1, 1), c, wf)


# ================================================================== EDDA, bell-ringer
GREY, GREY_D = lin("#4C505E"), lin("#353945")
CAPE_ = lin("#83848D")
RUSTS, RUSTS_D = lin("#98422E"), lin("#74311F")
WHITE, WHITE_D = lin("#BEB9B2"), lin("#99948F")
BELL, BELL_D = lin("#A9843F"), lin("#6E5429")


def bell(S, c, r, l, w, cord=0.0, tilt=0.0):
    """A small bell on a cord: a flared cup, its dark mouth and the clapper that looks out of it."""
    m = Sculpt()
    q = lambda y, k: oval(y, k, k, k, 6)
    if cord:
        m.pole([(0, cord, 0), (0, -.002, 0)], [.004, .004], HIDE_D, 3)
    m.shell([q(0, r * .34), q(-l * .22, r * .70), q(-l * .68, r * .76), q(-l, r * 1.08)], [BELL, lt(BELL, .18), BELL], None, True, True, capcol=BELL_D)
    m.block((0, -l * 1.04, 0), (r * .5, l * .24, r * .5), BELL_D)
    m.weigh(0, w)
    S.add(m, xf.rz(tilt), c)


def edda():
    """Edda, the bell-ringer: broad, forty, wrapped for the night. Grey cape over a long slate coat, a rust scarf wound three times, the white plait and the bedroll."""
    sc = [(.110, 1.395, -.125), (.166, 1.300, -.205), (.214, 1.185, -.232), (.250, 1.065, -.244), (.276, .945, -.250)]          # both torn ends of the scarf blow from the left shoulder
    d = dims(.090, .385, .412, .102, .980, 1.140, 1.392, 1.462, .178, 1.316, .248, .228, 14, (-.066, .086, .158, .022), (0, 1.165, -.125), sc, 1.020, .360, .315, .150, coat_open=1,
             hand_s=1.10, calm=.36, scarf_sim=dict(k=8.0, k2=5.5, damp=2.8, grav=9.8, drag=.9, quad=.28, flut=1.05),
             hair_1=(.012, 1.520, -.142), hair_2=(.040, 1.430, -.205), hair_3=(.066, 1.335, -.236), hair_4=(.084, 1.235, -.250), hair_tip=(.094, 1.120, -.256),
             hair_sim=dict(k=14.0, k2=9.0, damp=5.0, grav=9.8, drag=.5, quad=.11, flut=.45, r=.20))
    rig = Human(d)
    S = Sculpt()
    gw, tw = garment_w(rig, .990, .360, split=True), torso_w(rig)
    T = Sculpt()
    torso(T, [(.975, .150, .120, .122, 0), (1.020, .143, .116, .118, 0), (1.085, .160, .130, .134, 0), (1.180, .180, .140, .142, -.004), (1.265, .186, .124, .138, -.008), (1.345, .138, .092, .108, -.01), (1.405, .070, .062, .068, -.01)], GREY, gw, 12, 7)
    # the long coat, dark; a second, shorter and torn layer over it at the sides and behind
    phs = [10, 28, 48, 70, 92, 114, 136, 158, 180, 202, 224, 246, 268, 290, 312, 332, 350]
    hem = polar([(8, .420), (40, .385), (90, .360), (140, .350), (180, .345), (220, .350), (270, .360), (320, .385), (352, .420)])
    K, g = long_coat(rig, gw, 1.022, hem, polar([(8, .200), (45, .270), (90, .308), (140, .308), (180, .285), (220, .308), (270, .308), (315, .270), (352, .200)]), polar([(0, .120), (90, .146), (180, .122), (270, .146)]), phs,
                     lambda i, p: lt(GREY_D, .10) if i == 6 else (GREY if int(p / 22) % 3 == 0 else GREY_D), fold=.014, seed=31)
    KC, TC = Cast(K), Cast(T)
    ph2 = [52, 68, 84, 100, 116, 132, 148, 164, 180, 196, 212, 228, 244, 260, 276, 292, 308]
    torn = lambda p: .640 - .055 * ((int(p) // 16) % 2) + .030 * math.sin(p * .11) + .10 * float(xf.sm(80, 50, min(p, 360 - p)))
    L2 = np.zeros((4, len(ph2), 3))
    for j, a_ in enumerate(ph2):
        for i in range(4):
            y = 1.010 + (torn(a_) - 1.010) * i / 3
            L2[i, j] = KC.ring(a_, y, .012 + .010 * i / 3 + .006 * (j % 2))[0]
    S.sheet(L2, lambda i, j: GREY if (i + j) % 3 else lt(GREY, .09), .010, inner=dk(GREY_D, .3), w=gw)
    for s in (1, -1):
        strap(S, KC, line((s * 12, .985), (s * 13, .43), 7), .034, .008, lt(GREY, .06), .004)
    S.sheet(skirt(1.020, .112, .56, .178, range(-60, 61, 20), 4, .006, 6), BARK_D, .007, w=garment_w(rig, .985, .54))
    S.sheet(np.array([[TC.ring(p, y, .006)[0] for p in (-13, -4, 5, 14)] for y in (1.33, 1.25, 1.15, 1.03)]), BARK, .006, ref=(0, 1.2, 0), w=tw)
    for s in (1, -1):
        strap(S, TC, [(s * 38, 1.335), (s * 27, 1.265), (s * 18, 1.180), (s * 13, 1.040)], .036, .011, lt(GREY, .10), .005)
    # belt, two loose ends at the right hip, and the bells
    strap(S, TC, [(a, 1.022) for a in range(0, 360, 30)], .054, .013, HIDE, .008, closed=True)
    buckle(S, TC, 2, 1.022, .066, BRASS, {"hips": .5, "spine": .5}, .028)
    strap(S, KC, line((-62, 1.000), (-70, .690), 6), .036, .008, lt(HIDE, .12), .024)
    strap(S, KC, line((-88, 1.000), (-112, .760), 6), .034, .008, HIDE, .026)
    for a_, y, r in ((22, .955, .019), (36, .905, .024), (52, .945, .021), (66, .885, .026), (82, .940, .020), (-30, .940, .021), (-42, .890, .024)):
        p, n, w_ = KC.ring(a_, y, .030)
        bell(S, p, r, r * 1.75, {"hips": .70, "coat_%s_1" % ("l" if a_ > 0 else "r"): .30}, cord=1.012 - y, tilt=3 * ((int(a_) // 7) % 3 - 1))
    S.add(T); S.add(K)
    # low on the back: the big bedroll, a smaller one under it, both in two straps
    up_, lo_ = {"spine": .62, "chest": .30, "hips": .08}, {"hips": .70, "spine": .30}
    roll(S, (-.022, 1.135, -.222), .084, .178, ROLL, STRAP, straps=(-.52, .50), w=up_, n=9)
    roll(S, (-.022, .985, -.202), .062, .160, ROLL_D, STRAP, straps=(-.55, .55), w=lo_, n=8, spiral=False)
    for x in (-.114, .066):      # buckles on the straps
        S.block((x, 1.120, -.312), (.036, .032, .012), BRASS, w=up_)
        S.block((x, .985, -.270), (.030, .026, .010), BRASS, w=lo_)
        S.pole([(x, 1.062, -.262), (x, 1.030, -.250)], [.012, .012], STRAP, 4, {"spine": .6, "hips": .4})
    # trousers and boots
    breeches(S, rig, [(.88, .100, .098, .108), (.74, .098, .102, .106), (.58, .094, .104, .100), (.47, .094, .106, .098), (.40, .090, .100, .096), (.345, .068, .074, .080), (.300, .052, .056, .060)], GREY_D, (.72, 1.00, .134, .104, .108), KC, dk(GREY_D, .1), jit=.008)
    laced_boots(S, rig, .295, .058, BOOTC, .055, CREAM_D, CREAM_D, .066, .076, rows=3)
    # dark sleeve, pale one drawn over the elbow, a bracer that flares at the top
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.036, .034, .044), (.004, .053, .062), (.07, .060, .066), (.19, .062, .068)], GREY_D, 7, None, None, 7, .004)
            m.shell([oval(-y, a, a * 1.08, a * 1.08, 8, ph=.5) + rnd(4 + i).uniform(-.004, .004, (8, 3)) for i, (y, a) in enumerate(((.192, .052), (.184, .070), (.240, .079), (.300, .074)))], [CAPE_, lt(CAPE_, .05), CAPE_], arm_w(rig))
            m.shell([oval(-y, a, a * 1.06, a * 1.06, 8, ph=.5) for y, a in ((.292, .060), (.284, .080), (.335, .069), (.434, .054), (.436, .036))], [HIDE_D, HIDE, lt(HIDE, .06), HIDE_D], arm_w(rig))
            for y, a in ((.375, .0635),):
                m.shell([oval(-y - e, a + b, (a + b) * 1.06, (a + b) * 1.06, 8, ph=.5) for e, b in ((-.013, -.004), (-.011, .005), (.011, .003), (.013, -.006))], STRAP_D, arm_w(rig))
            m.shell([oval(-y, r, r * 1.08, r * 1.08, 6, ph=.5) for y, r in ((.420, .038), (.455, .034), (.482, .029))], MITT, arm_w(rig))
            hand(m, rig, 1.10, MITT)
        S.add(arm_part(rig, k, arm))
    # the pale cape, its edge torn into points
    n = 16
    ph = [i * 360 / n for i in range(n)]
    cy = polar([(0, 1.220), (45, 1.170), (90, 1.165), (135, 1.165), (180, 1.185), (225, 1.165), (270, 1.165), (315, 1.170)])
    cg = np.zeros((4, n, 3))
    rg = rnd(14)
    for j, a_ in enumerate(ph):
        r = math.radians(a_)
        for i, (y, rx, rz) in enumerate(((1.392, .110, .092), (1.374, .198, .134), (1.318, .262, .172), (None, .292, .206))):
            f = .008 * (1 if j % 2 else -1) * min(i, 2) * .7
            yy = cy(a_) - (.034 if j % 2 else -.012) + rg.uniform(-.010, .010) if y is None else y - .012 * math.cos(2 * r) * (i > 1)
            cg[i, j] = [math.sin(r) * (rx + f), yy, math.cos(r) * (rz + f) - .014]
    S.sheet(cg, lambda i, j: lt(CAPE_, .16) if i == 0 or (i == 1 and j % 3) else (CAPE_ if (i * 2 + j) % 3 else lt(CAPE_, .08)), .012, closed=True, inner=dk(CAPE_, .45), w=cape_w(rig, 1.34, .62))
    # the scarf: a loose sling over cape and shoulders, two fat turns round the neck
    m_ = 16
    sy = polar([(0, 1.268), (45, 1.268), (90, 1.275), (135, 1.270), (180, 1.300), (225, 1.335), (270, 1.345), (315, 1.310)])
    sh = np.zeros((4, m_, 3))
    for j in range(m_):
        a_ = j * 360 / m_
        r = math.radians(a_)
        for i, (y, rx, rz) in enumerate(((1.448, .092, .090), (1.424, .180, .146), (1.376, .246, .188), (None, .280, .212))):
            f = .010 * (1 if (j + i) % 2 else -1) * min(i, 2)
            sh[i, j] = [math.sin(r) * (rx + f), (sy(a_) if y is None else y) + (rg.uniform(-.007, .007) if i else 0), math.cos(r) * (rz + f) - .014]
    S.sheet(sh, lambda i, j: RUSTS if (i * 2 + j) % 3 else lt(RUSTS, .10), .016, closed=True, inner=dk(RUSTS, .4), w=cape_w(rig, 1.36, .50))
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.428, .000), .106, .104, lambda j: .042 + .008 * (j % 2), lambda j, k: RUSTS if (j + k) % 3 else lt(RUSTS, .12), 11, 5, xf.rx(10) @ xf.rz(6), nk, 1.0, 3, .006)
    S.torus((0, 1.468, -.004), .088, .086, lambda j: .029 + .005 * ((j + 1) % 2), lambda j, k: lt(RUSTS, .06) if (j + k) % 3 else RUSTS_D, 10, 5, xf.rx(9) @ xf.rz(-6), nk, 1.05, 5, .004)
    A = Sculpt()
    tail(A, d, (.110, .150, .130), RUSTS, .012, fringe=3, flen=.085, side=(1, .10, -.10), fold=.020, col2=RUSTS_D, rows=8)
    d2 = dict(d)                      # the second end is shorter, lies under the first and lags behind it
    for i, o_ in enumerate(((-.030, -.010, .012), (-.050, .010, .020), (-.066, .040, .022), (-.076, .075, .022))):
        d2["scarf_%d" % (i + 1)] = tuple(np.array(d["scarf_%d" % (i + 1)]) + o_)
    d2["scarf_tip"] = tuple(np.array(d["scarf_tip"]) + [-.082, .115, .020])
    tail(A, d2, (.090, .110, .085), RUSTS_D, .011, fringe=0, flen=.075, side=(1, .16, .10), fold=.016, col2=RUSTS, rows=6)
    S.add(A)
    hd, o, H = head(S, rig, lin("#D79E80"), lin("#BE7058"), lin("#A39E9B"), H=.238, ear=.74, earup=15, brow_t=1.1, frown=.35, wide=1.02, jaw=1.04, lids=.35, mouth=.15, eye=lin("#4A5560"), neck_r=.054)
    edda_hair(S, hd, o, H, d)
    st = dict(hold="one", glider=1, tempo=1.14, stance={"h.y": -.012, "aB.abd": 13, "fB.x": .055, "chest.pitch": 1}, idle={"h.x": .050, "h.roll": 3, "spine.roll": -2, "aL.swing": 2, "aL.abd": 14, "aR.abd": 12, "head.yaw": -4, "head.roll": 2, "fR.x": .10, "fR.z": .06},
              gait=dict(walk=dict(arm=(0, 24), roll=4, bob=.026, sway=.030, lean=4), run=dict(arm=(4, 40), lean=10, clean=5, roll=4), sprint=dict(lean=17)))
    return rig, S, st


def edda_hair(S, skull, o, H, d):
    """White hair drawn back in long planes; two twisted strands from the temples meet over the thick plait."""
    c, lo, hi = WHITE, WHITE_D, lt(WHITE, .16)
    combed(S, skull, o, H, c, (.46, -.52), lift=(.004, .050, .080, .084, .072, .040))
    S.blob(o + np.array([.02, .42, -.555]) * H, np.array([.22, .20, .15]) * H, lt(c, .06), 7, 4, {"head": .85, "hair_1": .15}, smooth=False)
    for s in (1, -1):
        lock(S, o, H, [(s * .20, .92, .24), (s * .35, .80, .0), (s * .33, .62, -.32), (s * .06 + .02, .46, -.60)], (.12, .20, .20, 0), (.04, .07, .08, 0), (s, .4, -.1), hi if s > 0 else c)
        lock(S, o, H, [(s * .33, .62, .05), (s * .385, .52, -.16), (s * .26, .40, -.46), (s * .04 + .02, .34, -.60)], (.10, .17, .17, 0), (.04, .06, .07, 0), (s, .2, -.2), lo if s > 0 else hi)
    P_ = [np.array(d["hair_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["hair_tip"])]

    def wf(p):
        t = min(((np.linalg.norm(p - (P_[i] + (P_[i + 1] - P_[i]) * u)), i + u) for i in range(4) for u in np.linspace(0, 1, 9)), key=lambda a: a[0])[1]
        w = {"hair_1": 1.0}
        for i in (1, 2, 3):
            k = float(xf.sm(i - .5, i + .5, t))
            if k > 0:
                w = wmix(w, {"hair_%d" % (i + 1): 1.0}, k)
        h = float(xf.sm(.35, .02, t))
        return wmix(w, {"head": 1.0}, h) if h > 0 else w
    braid(S, [P_[0] + [0, .045, .020]] + P_[1:4] + [P_[4] + [0, .045, 0]], .112, .056, c, wf, 8, .60, None, .9)
    dr = xf.unit(P_[4] - P_[3])
    e = P_[4] - dr * .050
    S.pole([e - dr * .018, e - dr * .004, e + dr * .010, e + dr * .022], [.026, .031, .030, .025], CAPE_, 7, wf)
    S.clump([e + dr * .012, e + dr * .060, e + dr * .150], [.040, .060, 0], [.030, .044, 0], (.1, .1, -1), hi, wf)
    S.clump([e + dr * .012, e + dr * .055, e + dr * .120], [.034, .050, 0], [.028, .040, 0], (-.1, .1, 1), c, wf)
    for x0, x1, y1, z, wd in ((.05, .27, .60, .42, .14), (.01, -.25, .66, .43, .13), (.10, .37, .08, .27, .13), (-.04, -.37, .20, .28, .12)):          # loose at the temples
        lock(S, o, H, [(x0, 1.05, .20), (x0 * .4 + x1 * .62, .96, .38), (x1, .60 + y1 * .32, z * 1.03), (x1 * 1.05, y1, z)], (.12, .20, wd, 0), (.03, .055, .045, 0), (x1, .5, .9), hi if x1 > 0 else c)


# ================================================================== TOR, trapper
MOSS, MOSS_D = lin("#4C5240"), lin("#383D30")
TWILL, TWILL_D = lin("#4A4238"), lin("#352F29")
FOX, FOX_D = lin("#A2572C"), lin("#7C3F22")
ASH, ASH_D = lin("#A58E6C"), lin("#7C6649")
THATCH = lin("#54443A")
WIRE = lin("#A7A19A")
