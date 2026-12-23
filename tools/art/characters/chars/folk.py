"""The people of the valley, second generation: the ranger, the weather observer, the traveler, the lodge keeper and the courier. Builds, joints and
stances are the old ones; faces, hair and clothes are made with the kits in heads, hair and cloth."""
import math
import numpy as np
from . import xf, cloth, heads, hair
from .rig import Human
from .parts import *
from .kit import *
from .cloth import warm, cool, OLDBRASS, PEWTER
from .players import dims, line, tail, eli_coat
from .others import back_scarf, stepped, binoculars, NK, PINE, PINE_D, OXB, KNIT, KNIT_D, FJORD, FJORD_D, FURC, FURC_D, WRAP, TAN, TAN_D

BARK = lin("#4A413C")            # greyer than the players' leather browns, as on their sheet
BLUEC, ROAD, ROAD_D = lin("#414B5C"), lin("#666868"), lin("#4B4C4F")
planes = cloth.planes
fold2 = lambda c, t=.09: (lambda j, k: (warm if (j + k) % 2 else cool)(c, t))


# ------------------------------------------------------------------ shared pieces
def loose(top, bot, r, deep=1.0, ext=.038):
    """Trouser leg from the hip to the boot top: two soft folds at the knee, a balloon above the cuff."""
    k = ((0, .95, 1.03), (.226, 1.04, 1.05), (.44, .93, 1.08), (.56, 1.05, 1.08), (.67, .91, 1.09), (.80, 1.08, 1.09), (.91, .95, 1.07), (.965, .66, 1.08), (1.0, .54, 1.10))
    return [(top + (bot - top) * t, r * a, r * a * b * deep) for t, a, b in k]


def arm_prof(rig, r, end, bunch=1.0):
    """Sleeve from the shoulder to `end` metres down the arm: swells over the elbow and again above the cuff."""
    k = ((.24, 1.0, 1.08), (.42, .90, .99), (.54, 1.01, 1.12), (.66, .87, .98), (.84, 1.0 + .13 * bunch, 1.09 + .13 * bunch), (.95, 1.0 + .02 * bunch, 1.09), (1.0, .76, .84))
    return [(-.034, .46 * r, .60 * r), (.004, .80 * r, .91 * r)] + [(end * t, r * a, r * b) for t, a, b in k]


def arms(S, rig, r, col, end, cuff, glove, n=8, seed=7, jit=.0045, bunch=1.0, extra=None):
    """Both arms. cuff: (y0, y1, radius, colour, thickness, fur). glove: (size, colour, colour of the gauntlet, flare, length)."""
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, arm_prof(rig, r, end, bunch), [], col, n, seed, jit)
            y0, y1, cr, cc, th, fur = cuff
            cloth.cuff(m, arm_w(rig), y0, y1, cr, cc, th, 9 if fur else 8, jit=.004 if fur else .0016, fur=fur)
            s, gc, gg, fl, ln = glove
            cloth.glove(m, rig, s, gc, cuffcol=gg, flare=fl, long=ln)
            if extra is not None:
                extra(m)
        S.add(arm_part(rig, k, arm))


def wraps(S, rig, y0, y1, r, col, n=4, seed=3):
    """Cloth wound round the shins: turns that lie over one another, each a little askew."""
    hx = rig.d["hipx"]
    rg = rnd(seed)
    h = (y1 - y0) / n
    for s, k in ((1, "l"), (-1, "r")):
        for i in range(n):
            a = y0 + h * i
            t = .10 * (1 if i % 2 else -1) + rg.uniform(-.03, .03)
            R = []
            for y, q in ((a - .002, .97), (a + h * .10, 1.10), (a + h * .85, 1.05), (a + h * 1.12, .97)):
                o = oval(0, r * q, r * q * 1.06, r * q * 1.10, 9, ph=.5 * (i % 2))
                o[:, 1] = y + o[:, 0] * t + rg.uniform(-.0015, .0015, 9)
                o[:, 0] = o[:, 0] * s + s * hx
                o[:, 2] -= .003
                R.append(o if s > 0 else o[::-1])
            c = (warm if i % 2 else cool)(col, .07)
            S.shell(R, [dk(c, .22), c, lt(c, .10)], leg_w(rig, side=k))


def shearling(S, TC, front, back, col, w=None, seed=3, n=8, lump=.13):
    """The thick fur edge of an open hood: it climbs from the chest over the collar bones and stands behind the neck, cut in big blunt planes.
    front: [(azimuth, height, half width, half thickness)] on the chest from the lower end up; back: [(azimuth, height, rx, rz, half width, half thickness, how far it lies back)]."""
    rg = rnd(seed)
    w = w or (lambda p: nw(("chest", .86), ("neck", .14)))
    half = []
    for a, y, W, T in front:
        p, nn, _ = TC.ring(a, y, T * .55)
        half.append((p, xf.unit(nn + [0, .25, 0]), W, T))
    for a, y, rx, rz, W, T, e in back:
        q, e = math.radians(a), math.radians(e)
        d = np.array([math.sin(q), 0, math.cos(q)])
        half.append((np.array([d[0] * rx, y, d[2] * rz - .012]), d * math.cos(e) + np.array([0, math.sin(e), 0]), W, T))
    fl = np.array([-1.0, 1, 1])
    full = half + [(p * fl, o * fl, W, T) for p, o, W, T in half[::-1] if abs(p[0]) > 1e-4]
    m = len(full)
    P = np.zeros((m, n, 3))
    for i, (p, o, W, T) in enumerate(full):
        t = xf.unit(full[min(i + 1, m - 1)][0] - full[max(i - 1, 0)][0])
        o = xf.unit(o - t * (o @ t))
        x = np.cross(t, o)
        k = (1 + lump if i % 2 else 1 - lump * .7) * (1 + rg.uniform(-.06, .06)) * (.62 if i in (0, m - 1) else 1)
        for j in range(n):
            e = 2 * math.pi * (j + .5 * (i % 2)) / n
            c, s = math.cos(e), math.sin(e)
            c, s = math.copysign(abs(c) ** .8, c), math.copysign(abs(s) ** .8, s)
            P[i, j] = p + (x * c * W + o * s * T) * k + rg.uniform(-.14, .14, 3) * T
    F = Sculpt()
    F.weigh(F.add_v(P.reshape(-1, 3)), w)
    C = P.mean(1)
    tab = rg.uniform(-1, 1, (m, n, 2))
    for i in range(m - 1):
        for j in range(n):
            l = (j + 1) % n
            for h, t in enumerate((((i, j), (i, l), (i + 1, l)), ((i, j), (i + 1, l), (i + 1, j)))):
                v = [P[q] for q in t]
                nn = np.cross(v[1] - v[0], v[2] - v[0])
                ix = [a * n + b for a, b in t]
                q = tab[i, j, h]
                F.add_f(ix if nn @ (np.mean(v, 0) - (C[i] + C[i + 1]) / 2) > 0 else ix[::-1], (warm if q > 0 else cool)(col, abs(q) * .13))
    for i, s in ((0, 1), (m - 1, -1)):
        ix = [i * n + j for j in range(n)]
        nn = np.cross(P[i, 1] - P[i, 0], P[i, 2] - P[i, 0])
        F.add_f(ix if nn @ (C[i] - C[i + s]) > 0 else ix[::-1], cool(col, .10))
    S.add(F)


def neckcloth(S, TC, y, r, col, point=None, seed=3, w=NK, tall=1.0):
    """Cloth wound round the neck: a full turn, a tighter one inside it, and folds that run together on the chest."""
    S.torus((0, y, 0), r, r * .97, lambda j: r * .38 + .010 * (j % 2), fold2(col), 10, 5, xf.rx(10), w, 1.20 * tall, seed, .005)
    S.torus((0, y + r * .60 * tall, .004), r * .80, r * .78, lambda j: r * .28 + .007 * ((j + 1) % 2), fold2(lt(col, .05)), 10, 4, xf.rx(-4), w, 1.25 * tall, seed + 2, .004)
    if point:
        g = np.array([[TC.ring(p, yy, l + (.012 if p == 0 else 0))[0] for p in q] for yy, q, l in ((y + .004, (-46, -22, 0, 22, 46), .034), (y * .62 + point * .38, (-38, -18, 0, 18, 38), .036), (y * .28 + point * .72, (-20, -9, 0, 9, 20), .030), (point, (-3, -1, 0, 1, 3), .022))])
        S.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(col, .09), .012, ref=(0, y - .1, 0), w={"chest": 1.0}, top=True)


def buttons(S, TC, a, ys, col=OLDBRASS, s=.014):
    for y in ys:
        p, n, w = TC.ring(a, y, .010)
        S.block(p, (s, s, .007), col, xf.ry(a), .004, w=w)


# ================================================================== the ranger of the valley
def quiver(S, w):
    """Across the back from the left hip to the right shoulder: a leather quiver with grey fletchings, an unstrung bow strapped behind it."""
    a, b = np.array([.105, 1.075, -.190]), np.array([-.105, 1.375, -.215])
    d = xf.unit(b - a)
    M = xf.frame_yz(d, (0, 0, -1))
    L = np.linalg.norm(b - a)
    m = Sculpt()
    ring = lambda y, r, k=1.0: oval(y, r, r * .82 * k, r * .82 * k, 8, ph=.5)
    m.shell([ring(0, .034), ring(.012, .044), ring(L * .5, .049), ring(L * .86, .054), ring(L, .058)], cloth.washes(HIDE, [0, 1, 0, 1, 0], 3, .08), None, True, False)
    m.shell([ring(L * .84, .056), ring(L * .84, .062), ring(L + .004, .066), ring(L + .004, .054), ring(L * .90, .048)], [HIDE_D, warm(HIDE, .08), lt(HIDE, .22), dk(HIDE, .6)], None, False, True, capcol=dk(HIDE, .7))
    for y in (.10, .26):
        m.shell([ring(y - .012, .046), ring(y - .012, .055), ring(y + .012, .056), ring(y + .012, .046)], [STRAP_D, STRAP, STRAP_D])
    rg = rnd(5)
    grey = lin("#8E8D8C")
    for i, (x, z) in enumerate(((-.026, .008), (.004, .022), (.030, .004), (-.010, -.020), (.018, -.018))):
        h = L + .070 + .030 * rg.uniform()
        t = np.array([x * 1.5, h, z * 1.5])
        m.pole([(x, L * .8, z), t], [.0042, .0042], lin("#6B5A48"), 4)
        for k in range(3):
            q = 2.1 * k + i
            u = np.array([math.cos(q), 0, math.sin(q)])
            c = t - [0, .034, 0]
            m.prism([c + [0, -.034, 0], c + u * .017 + [0, -.022, 0], c + u * .017 + [0, .026, 0], c + [0, .034, 0]], np.cross(u, [0, 1, 0]), .003, lt(grey, .12) if k == 0 else grey)
    S.add(m, M, a, w)
    n = np.array([0, 0, -.052])          # the bow
    e = np.cross(d, [0, 0, 1])
    pts = [a - d * .200 + e * .040, a - d * .130 - e * .004, a + d * L * .35 + e * .022, a + d * L * .75 + e * .022, b + d * .160 - e * .008, b + d * .240 + e * .045]
    S.pole([p + n for p in pts], [.007, .011, .014, .014, .011, .006], lin("#5C4232"), 6, w)


def mira():
    """Green coat to the shins, fur round the open hood, one plait forward over the right shoulder."""
    d = dims(.085, .400, .430, .083, 1.005, 1.165, 1.420, 1.492, .150, 1.350, .250, .230, 12, (-.062, .080, .150, .021), (0, 1.20, -.17), back_scarf(1.30, -.14), 1.080, .360, .290, .135, coat_open=1, sit_coat={"coat.fwd": 42, "coat.back": 58}, dead_coat={"coat.side": 14, "coat.fwd": -4, "coat.back": -15, "coat.back2": -8},
             hand_s=1.04, hair_1=(0, 1.60, -.12), hair_2=(0, 1.55, -.155), hair_tip=(0, 1.49, -.17), hair_sim=dict(k=70.0, k2=30.0, damp=4.0, grav=9.8, drag=1.6, flut=.4))
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.050, .36, split=True)
    T = Sculpt()
    cloth.body(T, [(1.035, .118, .094, .096), (1.080, .110, .090, .092), (1.135, .136, .108, .112), (1.23, .154, .112, .120), (1.315, .160, .098, .112), (1.385, .116, .074, .088), (1.44, .060, .054, .060)], [(1.100, 1.155, 1, .006)], PINE, gw, 14, 3, .0035)
    hem = polar([(8, .400), (50, .375), (90, .345), (140, .345), (180, .355), (220, .345), (270, .345), (310, .375), (352, .400)])
    K = eli_coat(rig, S, gw, 1.083, hem, polar([(8, .205), (50, .275), (90, .300), (140, .297), (180, .275), (220, .297), (270, .300), (310, .275), (352, .205)]), polar([(0, .096), (90, .118), (180, .096), (270, .118)]),
                 [9, 32, 42, 68, 78, 104, 114, 140, 150, 176, 188, 212, 222, 248, 258, 284, 294, 320, 330, 351], PINE, FURC_D, band=.050, fold=.014, seed=12, lining=lin("#3D3530"))
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.080, .090, .60, .152, range(-60, 61, 20), 4, .008, 6), lambda i, j: (warm if (i + j) % 2 else cool)(BARK, .05), .008, w=garment_w(rig, 1.05, .58), edge=lt(BARK, .22))
    cloth.seam(S, KC, line((180, 1.03), (180, .43), 9), PINE, .008)
    cloth.seam(S, TC, line((180, 1.34), (180, 1.10), 5), PINE, .008)
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 96, 1.03), (s * 99, .42), 9), PINE, .007)
        cloth.pocket(S, KC, s * 74, .790, (.105, .060), PINE, .70, gw, button=OLDBRASS)
        strap(S, TC, line((s * 13, 1.31), (s * 7, 1.10), 6), .024, .007, FURC_D, .003, edge=lt(FURC_D, .16))
    cloth.frieze(S, KC, lambda p: hem(p) + .080, lin("#7F775F"), .022, .078, .005, (24, 336), .0035)
    strap(S, TC, [(a, 1.080) for a in range(0, 360, 24)], .046, .011, HIDE, .006, closed=True, edge=lt(HIDE, .2))
    cloth.buckle(S, TC, 2, 1.080, .056, PEWTER, {"hips": .5, "spine": .5}, .025)
    strap(S, KC, [(13, 1.068), (18, 1.02), (20, .970)], .030, .006, HIDE, .012, edge=lt(HIDE, .2))
    strap(S, TC, [(46, 1.345), (32, 1.29), (12, 1.225), (-14, 1.165), (-42, 1.115), (-66, 1.09)], .034, .009, HIDE, .013, edge=lt(HIDE, .2))
    strap(S, TC, [(136, 1.345), (150, 1.29), (170, 1.225), (-168, 1.165), (-142, 1.115), (-116, 1.09)], .034, .009, HIDE, .010, edge=lt(HIDE, .2))
    cloth.satchel(S, KC, -44, .945, (.122, .165, .062), HIDE, {"hips": .80, "coat_r_1": .20}, .010, 3)
    cloth.satchel(S, KC, 58, .975, (.088, .112, .050), HIDE_D, {"hips": .82, "coat_l_1": .18}, .010, -3)
    cloth.satchel(S, KC, 150, .955, (.180, .145, .066), HIDE, {"hips": .78, "coat_l_1": .10, "coat_b_1": .12}, .010, -3, straps=2)
    S.add(T); S.add(K)
    quiver(S, {"chest": .75, "spine": .25})
    cloth.trousers(S, rig, loose(.92, .325, .092), [], BARK, (.76, 1.04, .112, .088, .092), KC, cool(PINE, .1), 8, 6, .0045)
    cloth.boots(S, rig, .320, .055, BOOTC, .056, rows=4, cuffcol=cool(BARK, .04), cuff_h=.060, cuff_r=.060, cuff_th=.015, sth=.028)
    arms(S, rig, .070, PINE, .392, (.366, .434, .066, FURC_D, .015, 0), (1.06, MITT, lt(MITT, .06), .041, .085))
    cloth.hood(S, 1.388, .080, .178, .212, .085, PINE, PINE_D, zf=.090, vee=.10, puff=1.15, point=.04)
    shearling(S, TC, [(13, 1.235, .026, .018), (22, 1.290, .042, .026), (36, 1.345, .054, .034)], [(62, 1.402, .142, .118, .058, .038, 42), (98, 1.432, .142, .120, .060, .040, 50), (136, 1.452, .134, .134, .064, .042, 52), (180, 1.462, .0, .148, .068, .044, 54)], FURC, seed=13)
    neckcloth(S, TC, 1.428, .076, RUSTC, 1.285)
    hd, o, H = heads.player_head(S, rig, "mira", neck=.046)
    knot = hair.mira(S, hd, o, H)
    # the plait comes round the neck and lies on the fur and the coat in front
    bw = lambda p: nw(("chest", float(xf.sm(1.50, 1.40, p[1]))), ("head", float(xf.sm(1.50, 1.58, p[1]))), ("neck", max(0, 1 - float(xf.sm(1.50, 1.40, p[1])) - float(xf.sm(1.50, 1.58, p[1])))))
    hair.plait(S, [knot + [.010, .020, .008], (-.092, 1.525, -.075), (-.130, 1.480, .025), (-.122, 1.432, .118), (-.100, 1.345, .172), (-.090, 1.250, .160), (-.084, 1.165, .140)], .094, .050, lin("#33272A"), bw, 9, .66, RUSTC, [(-.3, .3, -1), (-.8, .5, -.3), (-.7, .7, .3), (-.3, .6, .9), (-.2, .15, 1), (-.15, 0, 1), (-.15, 0, 1)], tail=.085)
    st = dict(tempo=1.08, stance={"aB.abd": 9, "fB.x": .03, "chest.pitch": -2}, idle={"h.x": -.045, "h.roll": -3, "spine.roll": 2, "chest.roll": 1, "fL.x": .06, "fL.z": .06, "chest.pitch": -3, "head.pitch": -1})
    return rig, S, st


# ================================================================== the weather observer
def anemometer(S, a, b, w, col=lin("#4A4A52")):
    """The observer's wind gauge on its staff: three cups on arms and a vane."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = xf.unit(b - a)
    S.pole([a, b], [.011, .010], HIDE_D, 6, w)
    S.pole([b - d * .06, b - d * .05, b + d * .030, b + d * .035], [.013, .018, .015, .010], col, 7, w)
    h = b + d * .045
    x = xf.unit(np.cross(d, [0, 0, 1.0]))
    y = np.cross(x, d)
    S.blob(h, (.012, .014, .012), lt(col, .15), 6, 4, w, smooth=False)
    for i in range(3):
        t = 2 * math.pi * i / 3 + .35
        r = x * math.cos(t) + y * math.sin(t)
        q = h + r * .088
        S.pole([h, q], [.0045, .004], lt(col, .1), 4, w)
        f = np.cross(d, r)
        M = xf.frame_yz(f, d)
        s0 = S.mark()
        c = Sculpt()
        c.shell([oval(v, k, k, k, 7) for v, k in ((-.024, .010), (-.014, .025), (.006, .031), (.006, .026), (-.008, .016))], [dk(col, .1), col, lt(col, .25), dk(col, .5)], None, True, True)
        S.add(c, M, q, w)


def ivar():
    """An old man in blue wool with his instruments about him."""
    d = dims(.088, .360, .390, .095, .930, 1.090, 1.345, 1.415, .165, 1.275, .240, .220, 14, (-.068, .086, .160, .022), (0, 1.17, -.19), back_scarf(1.25, -.17), 1.010, .440, .290, .155, hand_s=1.12, coat_open=1, sit_coat={"coat.fwd": 34, "coat.back": 50}, dead_coat={"coat.side": 14, "coat.fwd": -6, "coat.back": -13, "coat.back2": -8})
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, .980, .44, split=True)
    T = Sculpt()
    cloth.body(T, [(.965, .144, .118, .116), (1.010, .137, .114, .112), (1.07, .158, .130, .132), (1.15, .172, .130, .138), (1.24, .176, .114, .132), (1.31, .132, .088, .106), (1.37, .066, .058, .066)], [(1.030, 1.090, 1, .007)], BLUEC, gw, 14, 3, .004)
    hem = polar([(6, .490), (50, .460), (90, .440), (180, .430), (270, .440), (310, .460), (354, .490)])
    K = eli_coat(rig, S, gw, 1.013, hem, polar([(6, .215), (50, .278), (90, .300), (140, .296), (180, .272), (220, .296), (270, .300), (310, .278), (354, .215)]), polar([(0, .118), (90, .142), (180, .116), (270, .142)]),
                 [7, 34, 44, 72, 82, 110, 120, 148, 158, 184, 196, 222, 232, 260, 270, 298, 308, 332, 353], BLUEC, FURC_D, rows=6, band=.042, fold=.014, seed=5, lining=lin("#39343A"))
    KC, TC = Cast(K), Cast(T)
    stepped(S, KC, lambda p: float(hem(p % 360)) + .044, [28, 62, 96, 130, 165, 197, 230, 264, 298, 332], FURC_D, .030, 7)
    cloth.frieze(S, KC, lambda p: hem(p) + .092, lin("#7C7C82"), .018, .070, .0045, (24, 336), .0035, line=False)
    strap(S, TC, line((3, 1.25), (3, 1.03), 6), .020, .006, warm(BLUEC, .05), .002, edge=lt(BLUEC, .22))
    strap(S, KC, line((9, .98), (12, .50), 7), .018, .005, warm(BLUEC, .05), .002, edge=lt(BLUEC, .22))
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 96, .97), (s * 99, .49), 8), BLUEC, .008)
        cloth.seam(S, TC, [(s * 112, 1.255), (s * 140, 1.240), (s * 172, 1.234)], BLUEC, .008)
    strap(S, TC, [(a, 1.010) for a in range(0, 360, 24)], .046, .011, HIDE, .006, closed=True, edge=lt(HIDE, .2))
    cloth.buckle(S, TC, 12, 1.010, .052, OLDBRASS, {"hips": .5, "spine": .5}, .025)
    strap(S, TC, line((30, 1.29), (17, 1.13), 5), .014, .006, STRAP, .010)
    strap(S, TC, line((-30, 1.29), (-17, 1.13), 5), .014, .006, STRAP, .010)
    p = TC.front(0, 1.085, .044)[0]
    binoculars(S, np.array(p), {"chest": .55, "spine": .45})
    strap(S, TC, [(44, 1.27), (30, 1.215), (8, 1.15), (-18, 1.09), (-40, 1.035)], .030, .008, HIDE_D, .008, edge=lt(HIDE_D, .2))
    strap(S, TC, [(136, 1.27), (152, 1.215), (174, 1.15), (-160, 1.09), (-138, 1.035)], .030, .008, HIDE_D, .008, edge=lt(HIDE_D, .2))
    strap(S, TC, [(-136, 1.27), (-152, 1.215), (-174, 1.15), (160, 1.09), (138, 1.035)], .030, .008, HIDE_D, .015, edge=lt(HIDE_D, .2))
    rw = {"hips": .80, "coat_r_1": .20}
    cloth.satchel(S, KC, -36, .860, (.180, .170, .072), HIDE, rw, .012, 3, straps=1)
    q = KC.ring(-48, .945)[0]
    S.pole([q + [-.02, .01, .02], q + [-.03, .062, .03]], [.017, .015], PAPER, 7, rw)
    S.pole([q + [.012, .01, .035], q + [.010, .048, .045]], [.012, .011], cool(PAPER, .12), 7, rw)
    cloth.satchel(S, KC, 44, .890, (.098, .135, .055), HIDE_D, {"hips": .82, "coat_l_1": .18}, .012, -3)
    cloth.satchel(S, KC, 158, .880, (.225, .185, .086), HIDE, {"hips": .78, "coat_l_1": .06, "coat_b_1": .16}, .012, -2, straps=2, flap=.45)
    anemometer(S, (-.125, .97, -.205), (-.205, 1.47, -.190), {"chest": .75, "spine": .25})
    S.add(T); S.add(K)
    cloth.trousers(S, rig, loose(.84, .322, .108), [], BARK, (.70, .97, .140, .112, .112), KC, cool(BLUEC, .1), 8, 6, .006)
    cloth.boots(S, rig, .312, .060, BOOTC, .062, rows=0, wrap=1, cuffcol=FURC_D, cuff_h=.078, cuff_r=.074, cuff_th=.019, sth=.030)
    wraps(S, rig, .135, .300, .062, WRAP, 4)
    arms(S, rig, .078, BLUEC, .362, (.330, .412, .070, FURC, .020, .012), (1.15, MITT, lt(MITT, .06), .041, .055), jit=.005)
    cloth.hood(S, 1.312, .092, .200, .222, .100, BLUEC, dk(BLUEC, .2), zf=.105, vee=.10, puff=1.2, point=.05)
    shearling(S, TC, [(12, 1.150, .030, .020), (22, 1.205, .048, .030), (36, 1.262, .060, .038)], [(62, 1.325, .160, .132, .066, .044, 40), (98, 1.360, .162, .134, .068, .046, 48), (136, 1.384, .152, .148, .072, .048, 50), (180, 1.396, .0, .162, .076, .050, 52)], FURC, seed=5)
    neckcloth(S, TC, 1.345, .082, lin("#4A4450"), 1.190)
    hd, o, H = heads.player_head(S, rig, "ivar", neck=.052)
    hair.ivar(S, hd, o, H)
    st = dict(tempo=1.10, heavy=.4, leg_r=.03, stance={"aB.abd": 12, "fB.x": .05, "chest.pitch": 3, "neck.pitch": 2, "head.pitch": -4}, idle={"aL.abd": 14, "h.x": -.03, "chest.pitch": 3, "aR.ik": 0, "head.pitch": -5})
    return rig, S, st


# ================================================================== the traveler
COWL = (          # half arches from the throat up to the middle of the crown, in head heights; from the edge round the face to the back
    ((.29, -.12, .20), (.41, .10, .22), (.46, .38, .25), (.43, .67, .31), (.32, .93, .38), (.16, 1.10, .43), (0, 1.19, .46)),
    ((.36, -.18, .20), (.50, .08, .21), (.56, .38, .23), (.52, .71, .28), (.40, 1.00, .35), (.21, 1.20, .41), (0, 1.31, .45)),
    ((.52, -.24, .06), (.68, .02, .04), (.73, .34, .03), (.66, .72, .08), (.51, 1.05, .12), (.27, 1.28, .15), (0, 1.40, .17)),
    ((.54, -.26, -.16), (.70, .00, -.22), (.76, .34, -.26), (.69, .74, -.24), (.52, 1.05, -.19), (.27, 1.26, -.15), (0, 1.34, -.12)),
    ((.47, -.26, -.36), (.59, .00, -.50), (.63, .36, -.58), (.56, .72, -.56), (.42, .99, -.48), (.21, 1.15, -.42), (0, 1.21, -.40)),
    ((.30, -.24, -.48), (.36, .02, -.68), (.38, .36, -.82), (.33, .67, -.79), (.25, .88, -.69), (.12, .99, -.62), (0, 1.03, -.59)))


def cowl(S, o, H, col, lining, seed=17):
    """A hood worn up: a peak over the brow, the edge falling back along the cheeks, widest at the jaw, a full fold behind."""
    rg = rnd(seed)
    A = []
    for k, r in enumerate(COWL):
        r = np.array(list(r) + [(-x, y, z) for x, y, z in r[-2::-1]])
        A.append((r + rg.uniform(-.028, .028, r.shape) * (k > 1)) * H + o)
    hw = lambda p: nw(("head", float(xf.sm(o[1] - .18 * H, o[1] + .28 * H, p[1])) + .02), ("neck", 1 - float(xf.sm(o[1] - .18 * H, o[1] + .28 * H, p[1]))))
    tab = rg.uniform(-1, 1, (8, 14))
    m = Sculpt()
    m.sheet(np.array(A), lambda i, j: (warm if tab[i, j] > 0 else cool)(lt(col, .10) if i == 0 else col, .02 + abs(tab[i, j]) * .11), .013, w=hw, ref=o + [0, .5 * H, -.1 * H], inner=lining, edge=lt(col, .22))
    e = A[-1]
    b = m.add_v(e)
    c_ = m.add_v([e.mean(0) + [0, -.04 * H, -.12 * H]])
    for i in range(len(e)):
        t = [b + i, b + (i + 1) % len(e), c_]
        v = [m.v[k] for k in t]
        m.add_f(t if np.cross(v[1] - v[0], v[2] - v[0]) @ (np.mean(v, 0) - o - [0, .5 * H, 0]) > 0 else t[::-1], (warm if i % 2 else cool)(col, .06))
    m.weigh(b, hw)
    S.add(m)


def runa():
    """Road-grey poncho, a long blue scarf, the hood up: a face in its shadow."""
    sc = [(-.060, 1.330, -.120), (-.085, 1.200, -.200), (-.092, 1.050, -.232), (-.098, .895, -.255), (-.104, .740, -.272)]
    d = dims(.082, .375, .405, .080, .955, 1.110, 1.345, 1.415, .140, 1.275, .235, .215, 12, (-.060, .076, .144, .020), (0, 1.15, -.16), sc, 1.020, .560, .255, .135,
             calm=.30, scarf_sim=dict(k=9.0, k2=6.0, damp=2.8, grav=9.8, drag=.9, quad=.28, flut=.9, r=.20))
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, .99, .56)
    T = Sculpt()
    cloth.body(T, [(.975, .108, .090, .090), (1.02, .102, .086, .086), (1.08, .120, .098, .100), (1.165, .134, .100, .106), (1.245, .140, .090, .102), (1.312, .106, .070, .084), (1.37, .056, .050, .056)], [(1.035, 1.080, 1, .005)], ROAD_D, gw, 12, 3, .0035)
    K = Sculpt()
    K.sheet(skirt(1.022, polar([(0, .092), (90, .108), (180, .092), (270, .108)]), polar([(0, .680), (40, .640), (90, .600), (180, .560), (270, .600), (320, .640)]), polar([(0, .165), (60, .200), (90, .210), (180, .215), (270, .210)]), cloth.pleats(8, .30, 0, 360, 8), 5, .012, 8), planes(dk(ROAD, .12), 8, .08), .011, inner=dk(ROAD, .5), closed=True, w=gw, edge=lt(ROAD, .12))
    KC, TC = Cast(K), Cast(T)
    strap(S, TC, [(a, 1.020) for a in range(0, 360, 30)], .040, .010, HIDE_D, .004, closed=True, edge=lt(HIDE_D, .2))
    S.add(T); S.add(K)
    # poncho: high over the arms, long points before and behind, a paler woven edge
    pp = [i * 360 / 20 for i in range(20)]
    yh = polar([(0, .700), (20, .790), (50, .940), (90, 1.010), (130, .940), (160, .850), (180, .760), (200, .850), (230, .940), (270, 1.010), (310, .940), (340, .790)])
    rows_ = ((1.356, .092, .084), (1.318, .172, .122), (1.250, .226, .160), (1.150, .246, .182), ("m", .256, .198), ("b", .264, .210), ("h", .268, .216))
    g = np.zeros((len(rows_), 20, 3))
    rg = rnd(8)
    for j, a in enumerate(pp):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(rows_):
            h = float(yh(a)) + (.022 if j % 2 else -.008)
            yy = {"m": 1.150 + (h - 1.150) * .50, "b": h + .050, "h": h}[y] if isinstance(y, str) else y
            f = .021 * (1 if j % 2 else -1) * min(i, 4) / 4 + rg.uniform(-.004, .004) * (0 < i < 5)
            g[i, j] = [math.sin(r) * (rx + f), yy, math.cos(r) * (rz + f) - .012]
    WEAVE = lin("#857F77")
    P_ = Sculpt()
    base = cape_w(rig, 1.27, .52)

    def pw(p):       # the points hang from the chest and are taken along by the hips
        t = float(xf.sm(1.06, .86, p[1]))
        side = min(1, abs(p[0]) / .16)
        return wmix(base(p), gw([p[0], min(p[1], .97), p[2]]), t * (1 - .6 * side)) if t > 0 else base(p)
    pl = {True: planes(ROAD, 6, .10, {5: WEAVE}), False: planes(mix(ROAD, FJORD, .45), 7, .07, {5: WEAVE})}
    tones = lambda i, j: pl[j not in (1, 2, 12)](i, j)          # two panels of a bluer cloth, as if it had been mended
    P_.sheet(g, tones, .012, closed=True, inner=dk(ROAD, .42), w=pw, edge=lt(ROAD, .30))
    S.add(P_)
    CC = Cast(P_)
    strap(S, CC, [(40, 1.285), (28, 1.225), (8, 1.150), (-16, 1.075), (-34, 1.010)], .030, .008, HIDE, .009, edge=lt(HIDE, .2))
    strap(S, CC, line((138, 1.290), (216, 1.005), 9), .030, .008, HIDE, .012, edge=lt(HIDE, .2))
    cloth.satchel(S, CC, -34, .925, (.170, .170, .070), HIDE, {"hips": .62, "spine": .28, "coat_r_1": .10}, .016, 3)
    cloth.trousers(S, rig, loose(.88, .330, .086), [], BARK, (.74, .98, .108, .086, .088), KC, cool(ROAD, .15), 8, 6, .0045)
    cloth.boots(S, rig, .318, .051, BOOTC, .054, rows=0, wrap=1, cuffcol=cool(BARK, .06), cuff_h=.052, cuff_r=.057, cuff_th=.013, sth=.026)
    wraps(S, rig, .130, .308, .054, WRAP, 5)
    arms(S, rig, .058, ROAD_D, .340, (.318, .388, .050, WRAP, .013, 0), (1.03, MITT, lt(MITT, .06), .040, .075))
    # the scarf: loose turns, broad as a hand, and a long end down the back
    S.torus((0, 1.328, .000), .116, .110, lambda j: .044 + .012 * (j % 2), fold2(FJORD, .10), 11, 5, xf.rx(12) @ xf.rz(5), NK, 1.05, 3, .007)
    S.torus((0, 1.376, .006), .098, .092, lambda j: .036 + .010 * ((j + 1) % 2), fold2(lt(FJORD, .05), .10), 10, 5, xf.rx(-2) @ xf.rz(-7), NK, 1.10, 5, .006)
    S.torus((0, 1.412, .006), .076, .074, lambda j: .024 + .006 * (j % 2), fold2(FJORD, .10), 9, 4, xf.rx(5), NK, 1.10, 7, .004)
    g = np.array([[TC.ring(p, yy, l + (.014 if p == q[2] else 0))[0] for p in q] for yy, q, l in ((1.345, (-66, -34, 0, 34, 66), .058), (1.300, (-50, -26, 0, 26, 50), .062), (1.250, (-24, -11, 0, 11, 24), .056), (1.215, (-4, -2, 0, 2, 4), .046))])
    S.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(FJORD, .10), .013, ref=(0, 1.2, 0), w={"chest": 1.0}, top=True, edge=lt(FJORD, .2))
    A = Sculpt()
    tail(A, d, (.095, .130, .138), FJORD, .013, fringe=5, flen=.055, side=(1, .06, .10), fold=.020, col2=FJORD_D)
    AC = Cast(A)
    stroke(A, AC, [(-.045, 0), (-.022, .022), (0, 0), (.022, .022), (.045, 0)], .006, lt(FJORD, .45), -.103, .800, lift=.004, front=-1)
    stroke(A, AC, [(-.050, -.016), (.050, -.016)], .005, lt(FJORD, .45), -.103, .800, lift=.004, front=-1)
    S.add(A)
    hd, o, H = heads.player_head(S, rig, "runa", neck=.044)
    hair.runa(S, hd, o, H)
    cowl(S, o, H, ROAD, dk(ROAD, .66))
    st = dict(tempo=1.04, stance={"aB.abd": 9, "h.y": -.006}, idle={"h.x": -.045, "h.roll": -3, "fL.x": .05, "fL.z": .05, "head.roll": -3, "head.pitch": 2})
    return rig, S, st


# ================================================================== the lodge keeper
def roll_collar(S, y, rx, rz, h, th, col, w=NK, ribs=12, tilt=8, seed=3):
    """A knitted collar turned down over itself: broad ribs with a dark line between them."""
    n = ribs * 3
    rg = rnd(seed)
    a = np.concatenate([[c - .5 * q, c - .40 * q, c + .40 * q] for q in (2 * math.pi / ribs,) for c in (2 * math.pi * (np.arange(ribs) + .5) / ribs)])
    M = xf.rx(tilt)
    R = []
    for t, k in ((.0, .0), (-.02, .7), (.45, 1.15), (.92, .85), (1.0, .1), (.80, -.7)):
        g = np.where(np.arange(n) % 3 == 0, -.30, 0) * (0 < k)
        q = np.stack([np.sin(a) * (rx + th * (k + g)), np.full(n, h * t), np.cos(a) * (rz + th * (k + g))], 1)
        q[:, 1] += np.repeat(rg.uniform(-.004, .004, ribs), 3)
        R.append(q @ M.T + [0, y, 0])
    tone = rg.uniform(-.05, .08, ribs)
    S.shell(R, lambda i, j: dk(col, .45) if i in (0, 4) else (dk(col, .28) if j % 3 != 1 else (lt(col, .12) if i == 3 else col * (1 + tone[j // 3]))), w)


def soren():
    """Broad and pleased with it: sleeves rolled, oxblood waistcoat, an apron and a towel."""
    d = dims(.092, .345, .375, .118, .900, 1.070, 1.330, 1.400, .205, 1.245, .235, .215, 24, (-.072, .092, .168, .022), (0, 1.16, -.21), back_scarf(1.22, -.21), .985, .640, .290, .215, hand_s=1.30)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    gw = garment_w(rig, .95, .64)
    T = Sculpt()
    cloth.body(T, [(.93, .196, .186, .160), (.985, .200, .192, .162), (1.05, .216, .204, .174), (1.14, .224, .190, .178), (1.215, .218, .154, .164), (1.285, .166, .114, .128), (1.345, .086, .074, .080)], [], KNIT, gw, 14, 4, .006)
    # waistcoat: open in front over the jersey, flares below the belt
    vp = [26, 44, 64, 86, 108, 132, 156, 180, 204, 228, 252, 274, 296, 316, 334]
    TC = Cast(T)
    V = Sculpt()
    ys = (1.300, 1.250, 1.19, 1.12, 1.05, .985)
    rg = rnd(4)
    vg = np.array([[TC.ring(p, y, .014 + .012 * (abs(p - 180) < 100) + (.006 if (i + j) % 2 else -.002) * (0 < i < 5))[0] for j, p in enumerate(vp)] for i, y in enumerate(ys)])
    for i in range(3):        # cut back at the arms
        for j, p in enumerate(vp):
            if 60 < p < 120 or 240 < p < 300:
                vg[i, j] = TC.ring(p, (1.245, 1.225, 1.180)[i], .026)[0]
    V.sheet(vg, planes(OXB, 4, .08), .014, inner=dk(OXB, .4), w=torso_w(rig), ref=(0, 1.1, 0), edge=lt(OXB, .22))
    K = Sculpt()
    K.sheet(skirt(.992, polar([(0, .200), (90, .208), (180, .172), (270, .208)]), polar([(0, .700), (90, .690), (180, .680), (270, .690)]), polar([(0, .245), (90, .274), (180, .252), (270, .274)]), [20, 48, 58, 88, 98, 128, 138, 168, 178, 208, 218, 248, 258, 290, 300, 340], 5, .014, 9), planes(OXB, 9, .07), .013, inner=dk(OXB, .45), w=gw, edge=lt(OXB, .20))
    U = Sculpt()             # the jersey's own skirt closes the gap in front
    U.sheet(skirt(.988, .196, .780, .222, range(-60, 61, 20), 3, .004, 4), KNIT_D, .008, w=gw)
    S.add(U)
    KC, VC = Cast(K), Cast(V)
    for s in (1, -1):
        strap(S, TC, line((s * 26, 1.290), (s * 25, 1.0), 6), .024, .008, warm(OXB, .08), .018, edge=lt(OXB, .26))
        cloth.seam(S, VC, [(s * 112, 1.225), (s * 140, 1.215), (s * 172, 1.212)], OXB, .008)
        cloth.seam(S, KC, line((s * 96, .95), (s * 98, .72), 5), OXB, .008)
        cloth.pocket(S, VC, s * 46, 1.085, (.082, .050), OXB, .72, torso_w(rig), lift=.004)
        for y in (1.225, 1.145, 1.060):
            q, n, w = TC.ring(s * 30, y, .030)
            S.block(q, (.021, .021, .010), HIDE_D if s < 0 else dk(OXB, .3), xf.ry(s * 30), .006, w=w)
    # cable down the front: two strands that cross
    for g in (1, -1):
        strap(S, TC, [(g * (6 if i % 2 else -6), 1.280 - i * .036) for i in range(9)], .022, .006, lt(KNIT, .03) if g > 0 else cool(KNIT, .05), .001, edge=lt(KNIT, .10))
        strap(S, TC, line((g * 17, 1.27), (g * 17, 1.0), 6), .009, .005, cool(KNIT, .14), .002)
    strap(S, TC, [(a, .985) for a in range(0, 360, 24)], .056, .012, STRAP, .020, closed=True, edge=lt(STRAP, .2))
    cloth.buckle(S, TC, 2, .985, .066, PEWTER, {"hips": .5, "spine": .5}, .042)
    # apron, tied behind, a towel over the string
    pa = [-54, -38, -24, -8, 6, 20, 38, 54]
    AP = Sculpt()
    ag = np.array([[[math.sin(math.radians(p)) * r * (1.03 if j % 2 else .985), y - .004 * (abs(p) > 40), math.cos(math.radians(p)) * r * z * (1.03 if j % 2 else .985)] for j, p in enumerate(pa)] for y, r, z in ((.955, .224, .98), (.86, .250, 1.0), (.74, .272, 1.0), (.61, .288, 1.0), (.565, .292, 1.0), (.520, .294, 1.0))])
    AP.sheet(ag, planes(TAN, 5, .07, {4: lt(TAN, .16)}), .010, ref=(0, .7, 0), w=garment_w(rig, .95, .52), inner=dk(TAN, .4), edge=lt(TAN, .22))
    S.add(AP)
    AC = Cast(AP)
    cloth.stitches(S, AC, [(a, .572) for a in range(-50, 51, 5)], lt(TAN, .35), lift=.004)
    cloth.pocket(S, AC, 24, .800, (.125, .105), TAN, .30, garment_w(rig, .95, .52), button=HIDE_D)
    strap(S, KC, [(a, .935) for a in range(60, 301, 24)], .024, .008, TAN_D, .008, edge=lt(TAN_D, .2))
    q = KC.ring(180, .935, .016)[0]
    kw = {"hips": .75, "coat_b_1": .25}
    for s in (1, -1):
        S.clump([q, q + [s * .035, .024, -.016], q + [s * .066, -.004, -.006]], [.016, .036, .010], [.008, .014, .006], (0, 0, -1), TAN_D, kw)
        S.clump([q, q + [s * .016, -.075, -.014], q + [s * .034, -.180, -.020]], [.018, .028, .022], [.006, .008, .006], (0, 0, -1), lt(TAN_D, .06), kw)
    S.block(q + [0, 0, -.006], (.028, .026, .020), dk(TAN_D, .1), None, .005, w=kw)
    LINEN = lin("#BDB3A2")
    tg = np.array([[AC.front(x, y, l + (.008 if k == 1 else 0))[0] if abs(x) < .2 else [x, y, .19] for k, x in enumerate((-.170, -.140, -.108, -.080))] for y, l in ((.955, .020), (.87, .026), (.775, .024), (.735, .022), (.71, .022), (.685, .022), (.655, .022))])
    S.sheet(tg, lambda i, j: RUSTC if i in (3, 5) else (warm if (i + j) % 2 else cool)(LINEN, .06), .010, ref=(0, .8, 0), w=garment_w(rig, .95, .52), top=True, edge=lt(LINEN, .15))
    S.add(T); S.add(V); S.add(K)
    cloth.trousers(S, rig, loose(.82, .318, .132), [], BARK, (.66, .94, .190, .165, .150), KC, cool(OXB, .1), 9, 6, .008)
    cloth.boots(S, rig, .306, .076, BOOTC, .080, hi=.108, rows=3, cuffcol=WRAP, cuff_h=.082, cuff_r=.088, cuff_th=.021, sth=.034)
    skin = lin("#BD8061")
    arms(S, rig, .096, KNIT, .236, (.206, .280, .084, lt(KNIT, .05), .022, 0), (1.32, skin, cool(skin, .05), .049, .150), n=9, jit=.007, bunch=.6)
    roll_collar(S, 1.316, .098, .096, .098, .034, KNIT)
    hd, o, H = heads.player_head(S, rig, "soren", neck=.066)
    hair.soren(S, hd, o, H)
    st = dict(tempo=.98, heavy=.8, leg_r=.05, stance={"aB.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "fB.x": .06, "fB.yaw": 18}, idle={"aL.abd": 24, "aR.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "h.x": -.04, "fB.yaw": 20, "head.pitch": -2},
              gait=dict(walk=dict(sway=.055, roll=5, clean=-1, lean=1, abd=22, track=.3), run=dict(abd=26, clean=2, lean=6, elbow=(66, 18)), sprint=dict(abd=26, clean=5, lean=11)))
    return rig, S, st


# ================================================================== the courier
def aksel():
    """Yellow coat with a fur hood, small pack and bedroll, hair tied up out of the way."""
    d = dims(.082, .365, .395, .083, .945, 1.100, 1.340, 1.410, .146, 1.275, .235, .215, 13, (-.062, .078, .148, .020), (0, 1.09, -.115), back_scarf(1.27, -.14), 1.035, .580, .240, .135, hand_s=1.04)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    OCH = lin("#946F40")
    gw = garment_w(rig, 1.00, .58)
    T = Sculpt()
    cloth.body(T, [(.985, .126, .104, .106), (1.035, .118, .098, .098), (1.09, .146, .118, .122), (1.17, .160, .120, .128), (1.245, .162, .106, .118), (1.312, .116, .078, .092), (1.37, .062, .054, .060)], [(1.052, 1.110, 1, .007)], OCH, gw, 14, 3, .0045)
    hem = polar([(0, .600), (90, .590), (180, .570), (270, .590)])
    g = skirt(1.040, polar([(0, .100), (90, .122), (180, .100), (270, .122)]), hem, polar([(0, .186), (60, .220), (90, .232), (140, .226), (180, .210), (270, .232)]), cloth.pleats(9, .30, 6, 360, 7), 6, .013, 7)
    for j in range(g.shape[1]):
        g[-2, j] = g[-1, j] + xf.unit(g[-3, j] - g[-1, j]) * .042
    K = Sculpt()
    K.sheet(g, planes(OCH, 7, .06, {4: FURC_D}), .013, inner=dk(OCH, .5), closed=True, w=gw, edge=lt(FURC_D, .2))
    KC, TC = Cast(K), Cast(T)
    stepped(S, KC, lambda p: float(hem(p % 360)) + .044, [20, 55, 92, 128, 164, 200, 236, 272, 310, 344], FURC_D, .028, 7)
    strap(S, KC, line((6, 1.01), (10, .60), 7), .020, .006, warm(OCH, .06), .002, edge=lt(OCH, .22))
    strap(S, TC, line((6, 1.27), (5, 1.06), 5), .018, .006, warm(OCH, .06), .002, edge=lt(OCH, .22))
    cloth.stitches(S, KC, line((12, 1.0), (16, .66), 8), lt(OCH, .30))
    buttons(S, TC, 5, (1.225, 1.160, 1.095), HIDE_D)
    for s in (1, -1):
        cloth.pocket(S, KC, s * 52, .800, (.105, .100), OCH, .36, gw, button=HIDE_D)
        cloth.seam(S, TC, [(s * 108, 1.255), (s * 140, 1.240), (s * 172, 1.234)], OCH, .007)
        cloth.seam(S, KC, line((s * 96, .99), (s * 98, .66), 6), OCH, .007)
    strap(S, TC, [(a, 1.035) for a in range(0, 360, 24)], .044, .011, STRAP, .006, closed=True, edge=lt(STRAP, .2))
    cloth.buckle(S, TC, 0, 1.035, .052, PEWTER, {"hips": .5, "spine": .5}, .025)
    cloth.braces(S, TC, (56, 1.280), (38, 1.065), .034, STRAP, PEWTER, 1.215)
    strap(S, TC, [(28, 1.255), (10, 1.195), (-12, 1.13), (-34, 1.075)], .026, .008, HIDE, .016, edge=lt(HIDE, .2))
    cloth.satchel(S, KC, -38, .905, (.122, .165, .062), HIDE_D, {"hips": .82, "coat_r_1": .18}, .012, 3)
    cloth.pack(S, (0, 1.085, -.200), (.235, .235, .135), lin("#6C6454"), lin("#777061"), STRAP, fl=.50)
    cloth.roll(S, (0, 1.245, -.205), .056, .165, BARK, STRAP)
    S.add(T); S.add(K)
    cloth.trousers(S, rig, loose(.86, .326, .099), [], BARK, (.70, .99, .118, .096, .098), KC, cool(OCH, .1), 8, 6, .005)
    cloth.boots(S, rig, .314, .056, BOOTC, .058, rows=4, cuffcol=FURC_D, cuff_h=.078, cuff_r=.066, cuff_th=.018, sth=.028)
    arms(S, rig, .074, OCH, .358, (.326, .402, .066, FURC, .019, .012), (1.06, MITT, lt(MITT, .06), .041, .060), jit=.005)
    cloth.hood(S, 1.306, .080, .174, .196, .085, OCH, dk(OCH, .25), zf=.092, vee=.10, puff=1.25, point=.04)
    shearling(S, TC, [(14, 1.170, .024, .018), (24, 1.220, .042, .027), (38, 1.272, .054, .034)], [(62, 1.322, .142, .118, .058, .038, 40), (98, 1.350, .142, .120, .060, .040, 48), (136, 1.370, .132, .132, .064, .042, 50), (180, 1.380, .0, .144, .067, .044, 52)], FURC, seed=9)
    neckcloth(S, TC, 1.350, .074, RUSTC, 1.200)
    hd, o, H = heads.player_head(S, rig, "aksel", neck=.044)
    hair.aksel(S, hd, o, H)
    st = dict(tempo=1.06, stance={"aB.abd": 9}, idle={"h.x": -.045, "h.roll": -3, "fL.x": .05, "fL.z": .05})
    return rig, S, st
