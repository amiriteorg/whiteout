"""The four playable people: Kira (scout), Eli (tracker), Boden (courier), Silva (ranger). Back view first: that is what the camera sees."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from . import heads, hair, cloth
from .cloth import PEWTER, OLDBRASS, LACE, warm, cool


def dims(ankle, shin, thigh, hipx, spine, chest, neck, headj, shx, shy, uarm, farm, adeg, foot, back, scarf, belt, hem, coatr, body_r, **k):
    """foot: (heel, ball, toe, toe_y). scarf: four joints and a tip. belt/hem heights and coatr: hem radius place the cloth chains."""
    hy = ankle + shin + thigh
    top = hy + .035
    y2 = top + (hem - top) * .52
    c = coatr
    d = dict(ankle=ankle, shin=shin, thigh=thigh, hipx=hipx, spine=spine, chest=chest, neck=neck, head=headj, shx=shx, shy=shy, uarm=uarm, farm=farm, adeg=adeg,
             heel=foot[0], ball=foot[1], toe=foot[2], toe_y=foot[3], back=back, body_r=body_r,
             coat_l_1=(hipx * 1.05, top, .02), coat_l_2=(hipx * 1.05 + (c - hipx) * .5, y2, .03), coat_l_tip=(c, hem, .04),
             coat_b_1=(0, top, -.05), coat_b_2=(0, y2, -.05 - (c - .05) * .5), coat_b_tip=(0, hem, -c),
             hair_1=(0, headj + .10, -.10), hair_2=(0, headj + .02, -.135), hair_tip=(0, headj - .06, -.15))
    for i, p in enumerate(scarf[:4]):
        d["scarf_%d" % (i + 1)] = p
    d["scarf_tip"] = scarf[4]
    d.update(k)
    return d


def line(a, b, n=5):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return [tuple(a + (b - a) * i / (n - 1)) for i in range(n)]


def tail(S, d, wid, col, th=.012, w=None, fringe=5, flen=.07, side=(1, 0, 0), fold=.018, col2=None, rows=9):
    """Hanging cloth strip along the scarf chain."""
    P_ = [np.array(d["scarf_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["scarf_tip"])]
    k = np.linspace(0, 4, rows)
    pts = np.array([[np.interp(t, range(5), [p[a] for p in P_]) for a in range(3)] for t in k])
    side = xf.unit(np.array(side, float))
    g = np.zeros((rows, 4, 3))
    for i in range(rows):
        t = xf.unit(pts[min(i + 1, rows - 1)] - pts[max(i - 1, 0)])
        s = xf.unit(side - t * (side @ t))
        n = np.cross(t, s)
        wd = np.interp(i / (rows - 1), [0, .25, 1], [wid[0], wid[1], wid[2]])
        z = fold * (1 if i % 2 else -.5)
        for j, u in enumerate((-.5, -.16, .20, .5)):
            g[i, j] = pts[i] + s * wd * u + n * (z if j in (1,) else (-z * .8 if j == 2 else 0))
    names = [np.array(p) for p in P_]
    seg = [np.linalg.norm(P_[i + 1] - P_[i]) for i in range(4)]
    cum = np.concatenate([[0], np.cumsum(seg)])

    def wf(p):
        # parameter along the chain by nearest point
        best = min(((np.linalg.norm(p - (P_[i] + (P_[i + 1] - P_[i]) * u)), i + u) for i in range(4) for u in np.linspace(0, 1, 9)), key=lambda a: a[0])[1]
        ws = {"scarf_1": 1.0}
        for i in (1, 2, 3):
            t = float(xf.sm(i - .45, i + .45, best))
            if t > 0:
                ws = wmix(ws, {"scarf_%d" % (i + 1): 1.0}, t)
        return ws
    c2 = col2 if col2 is not None else dk(col, .16)
    wf = w or wf
    S.sheet(g, lambda i, j: col if j != 1 else c2, th, w=wf, ref=(0, 1.0, .5), inner=dk(col, .22), top=True)
    if fringe:
        e0, e1 = g[-1, 0], g[-1, -1]
        t = xf.unit(pts[-1] - pts[-2])
        nrm = xf.unit(np.cross(t, e1 - e0))
        for i in range(fringe):
            a = e0 + (e1 - e0) * ((i + .12) / fringe)
            b = e0 + (e1 - e0) * ((i + .72) / fringe)
            l = flen * (1 + .25 * ((i * 7) % 3 - 1))
            S.prism([a, b, b + t * l * .92, a + t * l], nrm, th * .9, dk(col, .08), wf)


def scalp(S, o, H, col, front=.80, back=.30, grow=1.09, w=None, side=.55, seed=8, rings=(0, .35, .68, 1.0)):
    """Hair cap: hugs the skull, hairline rises at the front."""
    w = w or {"head": 1.0}
    rows = []
    n = 12
    rg = rnd(seed)
    for t in rings:
        r = []
        for j in range(n):
            a = 2 * math.pi * j / n
            c = math.cos(a)
            low = (front if c > .3 else (side if c > -.3 else back))
            y = 1.05 + (low - 1.05) * t
            # skull radius at this height
            hw = np.interp(y, [.30, .47, .62, .78, .91, 1.0, 1.05], [.33, .352, .358, .345, .285, .15, .04]) * grow
            zf = np.interp(y, [.30, .47, .62, .78, .91, 1.0, 1.05], [.40, .39, .385, .385, .30, .13, .03]) * grow
            zb = np.interp(y, [.30, .47, .62, .78, .91, 1.0, 1.05], [.40, .45, .48, .475, .40, .22, .05]) * grow
            s = math.sin(a)
            k = rg.uniform(.97, 1.04)
            r.append([math.copysign(abs(s) ** .85, s) * hw * H * k, y * H, math.copysign(abs(c) ** .85, c) * (zf if c > 0 else zb) * H * k])
        rows.append(np.array(r) + o)
    S.shell(rows, lambda i, j: lt(col, .06) if (i + j) % 3 == 0 else col, w, True, False)


def hood(S, rig, o, H, col, trim, s=1.0, deep=0.0, point=.10, face=None):
    """Deep hood as a faceted shell open at the front, with a trim band. deep pushes the rim forward over the face."""
    # arches from the rim to the back of the head; each arch goes from the left jaw over the top to the right jaw
    def arch(z, w, top, low, pinch=1.0, n=9):
        r = []
        for i in range(n):
            a = math.pi * (i / (n - 1))
            c, q = math.cos(a), math.sin(a)
            x = math.copysign(abs(c) ** .62, c) * w * (1 - .16 * q)
            y = low + (top - low) * (q ** .85)
            r.append([x, y, z + (q ** 1.0) * .05 * pinch])
        return np.array(r) * H * [s, 1, 1] + o
    zf = .43 + deep
    A = [arch(zf - .02, .53, 1.10, -.16, 1.2), arch(zf - .10, .64, 1.17, -.20, 1.0), arch(.14, .70, 1.19, -.22, .5), arch(-.14, .71, 1.17 + point, -.22, -.4), arch(-.42, .64, 1.04, -.20, -1.4), arch(-.62, .42, .78, -.16, -1.6)]
    inn = arch(zf - .035, .44, 1.06, -.13, 1.2)
    hw = lambda p: nw(("head", float(xf.sm(o[1] - .22 * H, o[1] + .30 * H, p[1])) + .02), ("neck", 1 - float(xf.sm(o[1] - .22 * H, o[1] + .30 * H, p[1]))))
    m = Sculpt()
    rg = rnd(13)
    A = [a + rg.uniform(-.0035, .0035, a.shape) for a in A]
    m.sheet(np.array(A[1:]), lambda i, j: col if (i * 3 + j) % 4 else lt(col, .07), .012, w=hw, ref=o + [0, .5 * H, -.1 * H], inner=dk(col, .5))
    # the ref test flattens y; hoods need a true outward test
    # back gusset
    e = A[-1]
    b = m.add_v(e)
    c_ = m.add_v([e.mean(0) + [0, .02 * H, -.05 * H]])
    for i in range(len(e) - 1):
        m.add_f([b + i, b + i + 1, c_], col)
    m.add_f([b + len(e) - 1, b, c_], col)
    m.weigh(b, hw)
    m.sheet(np.array([inn, A[0], A[1] + (A[1] - A[2]) * .02, A[1] - (A[1] - A[2]) * .16 + xf.unit(A[1] - (o + [0, .5 * H, 0])) * .010]), trim, .010, w=hw, ref=o + [0, .5 * H, .2 * H], inner=dk(trim, .4))
    fix_outward(m, o + np.array([0, .5 * H, -.02 * H]))
    S.add(m)


def fix_outward(m, c):
    """No-op safeguard: sheets already orient themselves; kept for gussets, whose fan may face inwards."""
    for i, (idx, cs, es, sg) in enumerate(m.f):
        if len(idx) == 3:
            p = [m.v[k] for k in idx]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if n @ (np.mean(p, 0) - c) < 0:
                m.f[i] = (idx[::-1], cs[::-1], es[::-1], sg)


def beanie(S, o, H, col, w=None):
    w = w or {"head": 1.0}
    n = 12
    rg = rnd(31)

    def r(y, rx, zf, zb, cz=0, tilt=.10):
        q = oval(0, rx, zf, zb, n, cz=cz)
        q[:, 1] = y + q[:, 2] * tilt
        return (q + rg.uniform(-.008, .008, q.shape)) * H + o
    S.shell([r(.72, .365, .40, .49), r(.71, .405, .445, .53), r(.80, .415, .455, .54), r(.90, .395, .43, .52), r(.895, .365, .395, .485)], lambda i, j: lt(col, .10) if (i in (1, 2) and j % 2) else (col if i < 3 else dk(col, .2)), w)
    S.shell([r(.88, .365, .40, .49), r(1.06, .365, .36, .47, -.03), r(1.20, .28, .24, .37, -.10), r(1.27, .14, .12, .20, -.20)], lambda i, j: col if (i + j) % 2 else dk(col, .07), w, False, True)
    S.shell([r(1.20, .10, .10, .12, -.28), r(1.30, .15, .13, .17, -.32), r(1.24, .12, .10, .14, -.44)], dk(col, .10), w, True, True)


# ================================================================== KIRA, scout
def scout():
    # the loose end of her neck cloth lies over the left shoulder, beside the pack
    sc = [(.085, 1.215, -.085), (.118, 1.150, -.150), (.138, 1.065, -.180), (.150, .975, -.196), (.158, .885, -.205)]
    d = dims(.085, .315, .345, .080, .835, .985, 1.195, 1.265, .134, 1.140, .205, .190, 15, (-.060, .076, .142, .020), (.0, .900, -.115), sc, .955, .665, .19, .13,
             calm=.30, scarf_sim=dict(k=16.0, k2=9.0, damp=2.6, grav=9.8, drag=1.0, quad=.50, flut=1.0),
             hair_1=(0, 1.36, -.085), hair_2=(0, 1.30, -.135), hair_tip=(0, 1.215, -.165), hair_sim=dict(k=70.0, k2=30.0, damp=4.0, grav=9.8, drag=2.4, flut=.6),
             crown_1=(0, 1.525, -.035), crown_tip=(0, 1.605, -.055))
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, .925, .665)
    T = Sculpt()
    cloth.body(T, [(.915, .122, .104, .102), (.955, .114, .098, .098), (1.005, .142, .118, .120), (1.075, .152, .118, .124), (1.135, .152, .102, .118), (1.185, .106, .078, .092), (1.225, .062, .054, .062)], [(.972, 1.030, 1, .0065)], RUSTC, gw, 14, 2, .0035)
    # jacket skirt: broad planes with narrow returns, the front edge overlapped, hem and front edge turned
    ph = cloth.pleats(9, .30, 6, 360, 4)
    K = Sculpt()
    hemy = polar([(0, .668), (60, .660), (90, .655), (180, .648), (270, .655), (310, .664)])
    K.sheet(skirt(.965, polar([(0, .106), (90, .120), (180, .104), (270, .120)]), hemy, polar([(0, .186), (60, .208), (90, .216), (140, .210), (180, .200), (270, .216)]), ph, 5, .011, 4), RUSTC, .013, inner=dk(CREAM_D, .30), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    cloth.hem_band(S, KC, hemy, range(0, 360, 15), cool(RUSTC, .07), .022, True)
    strap(S, KC, line((6, .940), (10, .672), 7), .018, .006, warm(RUSTC, .05), .002, edge=lt(RUSTC, .22))
    cloth.stitches(S, KC, line((11.5, .935), (15, .690), 8), lt(RUSTC, .30))
    strap(S, KC, [(9, .672), (20, .670), (32, .668), (44, .667)], .034, .006, CREAM, .003, edge=lt(CREAM, .2))
    cloth.frieze(S, KC, lambda p: hemy(p) + .040, lt(RUSTC, .32), .015, .058, .0045, (62, 298), .0035, line=False)
    cloth.pocket(S, KC, 46, .815, (.092, .092), RUSTC, .36, gw, button=OLDBRASS)
    for a in (0, 1):
        p, n, w = TC.ring(3, 1.055 - .052 * a, .010)
        S.block(p, (.015, .015, .007), OLDBRASS, None, .004, w=w)
    strap(S, TC, line((10, 1.085), (8, .985), 6), .012, .004, warm(RUSTC, .05), .002, edge=lt(RUSTC, .22))
    for s in (1, -1):          # yoke seams over the chest and the shoulder blades
        cloth.seam(S, TC, [(s * 24, 1.118), (s * 44, 1.112), (s * 66, 1.118)], RUSTC, .007)
        cloth.seam(S, TC, [(s * 112, 1.120), (s * 140, 1.108), (s * 172, 1.102)], RUSTC, .007)
    # belt with a loose tongue
    strap(S, TC, [(a, .955) for a in range(0, 360, 24)], .036, .010, STRAP, .006, closed=True, edge=lt(STRAP, .20))
    cloth.buckle(S, TC, 4, .955, .050, PEWTER, {"hips": .5, "spine": .5}, .020)
    strap(S, KC, [(-9, .945), (-12, .915), (-14, .880)], .024, .006, STRAP, .012, edge=lt(STRAP, .2))
    cloth.lapels(S, TC, [(140, 1.232, .076, 128, 1.196, .020), (92, 1.232, .078, 84, 1.176, .020), (56, 1.212, .080, 56, 1.142, .018), (30, 1.168, None, 40, 1.098, .016), (9, 1.092, None, 15, 1.050, .014)], RUSTC, CREAM, lambda p: nw(("chest", .85), ("neck", .15)), .011)
    cloth.braces(S, TC, (66, 1.150), (42, .985), .030, STRAP, PEWTER, 1.115)
    # bag at the right hip on a strap from the belt
    cloth.satchel(S, KC, -42, .838, (.112, .108, .052), HIDE, {"hips": .82, "coat_r_1": .18}, .006, 4)
    strap(S, KC, [(-20, .945), (-26, .915), (-32, .885)], .016, .005, STRAP, .010)
    S.add(T); S.add(K)
    # pack with the bedroll slung under it
    cloth.pack(S, (0, 1.028, -.190), (.210, .190, .120), OLIVE, lt(OLIVE, .05), STRAP, fl=.46)
    cloth.roll(S, (0, .890, -.182), .056, .158, ROLL, STRAP, w={"spine": .8, "chest": .2})
    # trousers that bunch at the knee and balloon over laced boots
    cloth.trousers(S, rig, [(.74, .096, .099), (.645, .104, .109), (.545, .090, .099), (.500, .101, .111), (.455, .089, .099), (.405, .106, .117), (.360, .091, .099), (.336, .062, .068), (.320, .050, .055)], [], SLATEC, (.60, .90, .118, .096, .098), KC, RUSTC, 8, 6, .005, outseam=(.66, .40))
    cloth.boots(S, rig, .312, .056, BOOTC, .057, rows=4, cuffcol=CREAM, cuff_h=.074, cuff_r=.064, cuff_th=.018)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .034, .044), (.004, .060, .068), (.070, .075, .081), (.135, .066, .073), (.168, .074, .082), (.200, .064, .072), (.255, .086, .092), (.298, .077, .083), (.312, .056, .062)], [], RUSTC, 8, 6, .0045)
            cloth.cuff(m, arm_w(rig), .294, .352, .067, CREAM, .016, 8, jit=.0015)
            cloth.glove(m, rig, 1.06, SLATEC_D, flare=.043, long=.070)
        S.add(arm_part(rig, k, arm))
    # neck cloth, hood on the shoulders
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.222, .000), .066, .064, lambda j: .024 + .005 * (j % 2), lambda j, k: (warm if (j + k) % 2 else cool)(SLATEC, .07), 10, 5, xf.rx(8), nk, 1.35, 3, .003)
    S.torus((0, 1.262, .004), .056, .054, lambda j: .018 + .004 * ((j + 1) % 2), lambda j, k: (warm if (j + k) % 2 else cool)(SLATEC, .07), 10, 4, xf.rx(-4), nk, 1.25, 5, .003)
    cloth.hood(S, 1.186, .070, .154, .205, .100, RUSTC, CREAM_D, zf=.092, vee=.100, puff=1.15, point=.045)
    tail(S, d, (.050, .072, .066), SLATEC, .009, fringe=0, side=(1, .0, .35), fold=.012, rows=8, col2=SLATEC_D)
    cloth.dust(S, [((0, .945, -.19), (.17, .03, .09))], 3, keep=.7)
    hd, o, H = heads.player_head(S, rig, "scout")
    hair.kira(S, hd, o, H)
    top = hair.ribbed_hat(S, o, H, CREAM)
    hair.yarn(S, top + np.array([0, .018, -.006]), .055, CREAM, {"crown_1": 1.0})
    st = dict(hold="one", glider=1, tempo=1.0, stance={"h.y": -.016}, gait=dict(run=dict(arm=(2, 48)), sprint=dict(lean=18)), gaze=2)
    return rig, S, st


def sway_w(o, H, y0, y1, amt):
    """Head hair that hands over to the first hair bone towards its ends."""
    def f(p):
        t = amt * float(xf.sm(o[1] + y0 * H, o[1] + y1 * H, p[1]))
        return nw(("head", 1 - t), ("hair_1", t * .55), ("hair_2", t * .45))
    return f


# ================================================================== ELI, cartographer
def eli_coat(rig, S, gw, belt, hem, rh, rt, phs, col, trim, rows=7, band=.13, edge=None, fold=.010, seed=10, gap=.0, lining=None):
    """Long open coat with a trimmed hem and trimmed front edges."""
    K = Sculpt()
    g = skirt(belt, rt, hem, rh, phs, rows, fold, seed)
    for j in range(len(phs)):
        a, b = g[-3, j].copy(), g[-1, j].copy()
        g[-2, j] = b + (a - b) * band / max(np.linalg.norm(a - b), 1e-6) * np.linalg.norm(g[-1, j] - g[-3, j]) if False else b + xf.unit(a - b) * band
    K.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(trim if i == rows - 2 else col, .035), .013, inner=dk(col, .42) if lining is None else lining, w=gw, edge=lt(trim, .18))
    for q, s in ((0, 1), (-1, -1)):          # facing along the front edges, turned out a little
        e = g[:, q]
        t = np.array([xf.unit(np.cross([0, 1, 0], [p[0], 0, p[2]])) * s for p in e])
        o = np.array([xf.unit([p[0], 0, p[2]]) for p in e])
        ff = np.stack([e - t * .004 + o * .008, e + t * .026 + o * .006], 1)
        K.sheet(ff if s > 0 else ff[:, ::-1], trim, .007, ref=(0, e[:, 1].mean(), 0), w=gw)
    return K


def tracker():
    sc = [(-.070, 1.475, -.085), (-.098, 1.375, -.165), (-.108, 1.255, -.190), (-.112, 1.130, -.205), (-.114, 1.000, -.215)]
    d = dims(.085, .400, .430, .084, 1.005, 1.165, 1.420, 1.492, .158, 1.355, .252, .232, 12, (-.062, .080, .152, .021), (0, 1.185, -.115), sc, 1.075, .375, .285, .135, coat_open=1,
             hand_s=1.04, calm=.30, scarf_sim=dict(k=7.0, k2=5.0, damp=2.6, grav=9.8, drag=.9, quad=.30, flut=1.1),
             hair_1=(0, 1.62, -.10), hair_2=(0, 1.57, -.14), hair_tip=(0, 1.51, -.155))
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.045, .375, split=True)
    T = Sculpt()
    cloth.body(T, [(1.03, .120, .096, .098), (1.075, .112, .090, .093), (1.13, .138, .110, .113), (1.23, .156, .114, .120), (1.315, .162, .100, .112), (1.385, .116, .076, .090), (1.44, .060, .054, .060)], [(1.095, 1.150, 1, .006)], TEALC, gw, 14, 3, .0035)
    hem = polar([(12, .400), (40, .385), (90, .366), (140, .362), (172, .365), (180, .400), (188, .365), (220, .362), (270, .366), (320, .385), (348, .400)])
    K = eli_coat(rig, S, gw, 1.078, hem, polar([(12, .195), (50, .262), (90, .290), (140, .288), (180, .268), (220, .288), (270, .290), (310, .262), (348, .195)]), polar([(0, .096), (90, .118), (180, .096), (270, .118)]),
                 [13, 36, 46, 72, 82, 108, 118, 146, 156, 180, 204, 214, 242, 252, 278, 288, 314, 324, 347], TEALC, CREAM_D, band=.036, fold=.014, lining=lin("#4C3B35"))
    KC, TC = Cast(K), Cast(T)
    # brown tunic under the coat, seen down the whole front
    S.sheet(skirt(1.075, .090, .60, .150, range(-66, 67, 22), 4, .009, 6), lambda i, j: (warm if (i + j) % 2 else cool)(BARK, .05), .009, w=garment_w(rig, 1.045, .60), edge=lt(BARK, .25))
    S.sheet(np.array([[TC.ring(p, y, .006)[0] for p in (-17, -6, 6, 17)] for y in (1.36, 1.30, 1.20, 1.09)]), BARK, .006, ref=(0, 1.2, 0), w=torso_w(rig))
    for y in (1.265, 1.205, 1.145):
        p, n, w = TC.ring(0, y, .012)
        S.block(p, (.013, .013, .007), OLDBRASS, None, .004, w=w)
    lw = lambda p: nw(("chest", .85), ("neck", .15)) if p[1] > 1.2 else torso_w(rig)(p)
    cloth.lapels(S, TC, [(120, 1.430, .072, 112, 1.392, .020), (74, 1.424, .076, 72, 1.366, .020), (40, 1.385, None, 52, 1.325, .017), (22, 1.290, None, 37, 1.225, .015), (15, 1.155, None, 22, 1.125, .011)], TEALC, CREAM_D, lw, .010)
    cloth.seam(S, KC, line((180, 1.03), (180, .45), 9), TEALC, .008)
    cloth.seam(S, TC, line((180, 1.34), (180, 1.10), 5), TEALC, .008)
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 94, 1.03), (s * 98, .42), 9), TEALC, .007)
        cloth.pocket(S, KC, s * 60, .815, (.100, .058), TEALC, .70, gw, button=OLDBRASS)
    cloth.frieze(S, KC, lambda p: hem(p) + .062, lin("#94866F"), .022, .076, .005, (26, 334), .0035)
    strap(S, TC, [(a, 1.075) for a in range(0, 360, 24)], .038, .010, HIDE_D, .007, closed=True, edge=lt(HIDE_D, .2))
    cloth.buckle(S, TC, 3, 1.075, .050, OLDBRASS, {"hips": .5, "spine": .5}, .024)
    strap(S, KC, [(14, 1.065), (19, 1.02), (21, .975)], .026, .006, HIDE_D, .012, edge=lt(HIDE_D, .2))
    # strap from the left shoulder down to the map bag on the right hip, both sides
    strap(S, TC, [(46, 1.355), (32, 1.30), (12, 1.235), (-14, 1.17), (-42, 1.115), (-66, 1.085)], .030, .009, HIDE, .016, edge=lt(HIDE, .22))
    strap(S, TC, [(136, 1.355), (150, 1.30), (170, 1.235), (-168, 1.17), (-142, 1.115), (-116, 1.085)], .030, .009, HIDE, .009, edge=lt(HIDE, .22))
    cloth.buckle(S, TC, 24, 1.272, .036, OLDBRASS, None, .028)
    hw = {"hips": .74, "coat_r_1": .14, "coat_b_1": .12}
    cloth.satchel(S, KC, -152, .940, (.230, .180, .074), HIDE, hw, .012, 3, flap=.60, straps=2)
    c, n, _ = KC.ring(-142, .985)
    for i, (dx, dz, l, a) in enumerate(((-.060, -.030, .200, 26), (-.028, -.040, .245, 12), (-.088, -.010, .165, 38))):
        t = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), -.12])
        b = c + [dx, -.03, dz]
        map_tube(S, b, b + t * l, .0175, hw, n=7)
    cloth.satchel(S, KC, -40, .955, (.112, .135, .058), HIDE_D, {"hips": .8, "coat_r_1": .2}, .012, 3)
    c, n, _ = KC.ring(-40, 1.0)
    for dx, a in ((.0, 16), (.034, 3)):
        t = xf.unit(np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), .18]))
        map_tube(S, c + [-.012 + dx, -.02, .024], c + [-.012 + dx, -.02, .024] + t * .125, .015, {"hips": .8, "coat_r_1": .2}, n=7)
    S.add(T); S.add(K)
    cloth.trousers(S, rig, [(.92, .086, .089), (.78, .088, .093), (.64, .083, .089), (.555, .090, .097), (.495, .081, .089), (.430, .096, .105), (.375, .083, .090), (.335, .056, .062), (.305, .046, .052)], [], BARK, (.76, 1.04, .114, .090, .094), KC, cool(TEALC, .1), 8, 6, .0045)
    cloth.boots(S, rig, .298, .054, BOOTC, .055, rows=4, cuffcol=CREAM_D, cuff_h=.072, cuff_r=.060, cuff_th=.017)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .034, .044), (.006, .056, .064), (.09, .067, .074), (.175, .060, .066), (.22, .069, .076), (.258, .060, .067), (.325, .080, .086), (.380, .072, .078), (.398, .050, .056)], [], TEALC, 8, 7, .0045)
            # storm flap over the shoulder
            rg = [oval(-y, a, a * 1.12, a * 1.12, 8, ph=.5) for y, a in ((-.052, .034), (-.014, .069), (.050, .090), (.108, .104), (.112, .100), (.104, .076))]
            for q in (3, 4, 5):
                rg[q][:, 1] += np.array([0, .014, 0, -.020, -.020, 0, .014, 0])
            m.shell(rg, [lt(TEALC, .06), warm(TEALC, .05), cool(TEALC, .03), lt(TEALC, .22), dk(TEALC, .5)], lambda p: nw(("shoulder_l", .45), ("upper_arm_l", .55)))
            cloth.cuff(m, arm_w(rig), .372, .438, .066, CREAM_D, .015, 8, jit=.0015)
            cloth.glove(m, rig, 1.06, MITT, cuffcol=lt(MITT, .06), flare=.041, long=.080)
        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", .55), ("neck", .45))
    fold2 = lambda c: (lambda j, k: (warm if (j + k) % 2 else cool)(c, .09))
    S.torus((0, 1.405, -.004), .102, .098, lambda j: .038 + .011 * (j % 2), fold2(SCARF), 9, 5, xf.rx(9) @ xf.rz(-6), nk, 1.10, 3, .006)
    S.torus((0, 1.458, .000), .080, .078, lambda j: .030 + .008 * ((j + 1) % 2), fold2(lt(SCARF, .05)), 9, 5, xf.rx(-4) @ xf.rz(8), nk, 1.15, 5, .005)
    # short end in front, a pair of ridges on it, tassels
    fg = np.array([[TC.ring(p, y, l + (.010 if q_ == 1 else 0) * (1 if i % 2 else -.6))[0] for q_, p in enumerate(q)] for i, (y, q, l) in enumerate(((1.40, (-2, 11, 24), .032), (1.33, (-3, 11, 25), .038), (1.24, (-5, 10, 26), .034), (1.15, (-6, 10, 26), .038), (1.065, (-6, 9, 25), .048)))])
    fwt = lambda p: nw(("chest", float(xf.sm(1.08, 1.22, p[1]))), ("spine", 1 - float(xf.sm(1.08, 1.22, p[1]))))
    FE = Sculpt()
    FE.sheet(fg, lambda i, j: (warm if (i + j) % 2 else cool)(SCARF, .08), .012, ref=(0, 1.2, 0), w=fwt, top=True, edge=lt(SCARF, .22))
    FC = Cast(FE)
    mx = float(fg[-1, 1, 0])
    for dy in (0, .020):
        stroke(FE, FC, [(-.030, dy), (-.015, .016 + dy), (0, dy), (.015, .016 + dy), (.030, dy)], .005, CREAM_D, mx, 1.082, lift=.003, front=1)
    cloth.fringe(FE, fg[-1, 0], fg[-1, -1], (0, -1, .05), 6, .038, .008, SCARF, fwt)
    S.add(FE)
    A = Sculpt()
    tail(A, d, (.090, .130, .140), SCARF, .013, fringe=6, flen=.060, side=(1, .06, -.10), fold=.019, col2=SCARF_D)
    AC = Cast(A)
    mountain(A, AC, -.113, 1.050, .084, CREAM_D, .007, front=-1)          # his mark
    stroke(A, AC, [(-.050, -.016), (.050, -.016)], .006, CREAM_D, -.113, 1.050, lift=.004, front=-1)
    S.add(A)
    hd, o, H = heads.player_head(S, rig, "tracker")
    hair.eli(S, hd, o, H)
    st = dict(hold="one", glider=1, tempo=1.10, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.065, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .09, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.024), run=dict(arm=(2, 44), lean=9), sprint=dict(lean=16, arm=(4, 60))))
    return rig, S, st


# ================================================================== BODEN, mechanic
def courier():
    # the spanner on the pack swings from the scarf chain
    sc = [(.085, .985, -.385), (.088, .930, -.388), (.090, .875, -.390), (.091, .820, -.392), (.092, .765, -.394)]
    d = dims(.095, .390, .425, .118, 1.000, 1.165, 1.430, 1.500, .228, 1.340, .262, .242, 16, (-.074, .096, .176, .023), (0, 1.235, -.115), sc, 1.045, .660, .27, .18,
             calm=.30, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15), grip=.085, hand_s=1.56)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.010, .66)
    T = Sculpt()
    cloth.body(T, [(.995, .186, .152, .150), (1.045, .178, .146, .146), (1.11, .214, .176, .170), (1.21, .252, .186, .186), (1.30, .256, .164, .176), (1.375, .194, .118, .138), (1.435, .096, .078, .086)], [(1.072, 1.140, 1, .009)], GOLD, gw, 14, 4, .005)
    ph = cloth.pleats(9, .30, 5, 360, 9)
    K = Sculpt()
    hemy = polar([(0, .664), (60, .658), (90, .652), (180, .646), (270, .652), (310, .660)])
    K.sheet(skirt(1.055, polar([(0, .150), (90, .182), (180, .150), (270, .182)]), hemy, polar([(0, .226), (60, .266), (90, .282), (140, .274), (180, .250), (270, .282)]), ph, 5, .013, 9), GOLD, .015, inner=dk(GOLD, .5), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    cloth.hem_band(S, KC, hemy, range(0, 360, 15), cool(GOLD, .07), .028, True)
    strap(S, KC, line((4, 1.03), (7, .668), 8), .024, .007, warm(GOLD, .05), .002, edge=lt(GOLD, .2))
    cloth.stitches(S, KC, line((9.5, 1.01), (12, .69), 9), lt(GOLD, .30))
    strap(S, TC, line((4, 1.33), (4, 1.07), 6), .022, .006, warm(GOLD, .05), .002, edge=lt(GOLD, .2))
    for y in (1.285, 1.205, 1.125):
        p, n, w = TC.ring(4, y, .010)
        S.block(p, (.017, .017, .008), HIDE_D, None, .004, w=w)
    cloth.frieze(S, KC, lambda p: hemy(p) + .050, lin("#5F4522"), .020, .078, .005, (60, 300), .0035, line=False)
    for s in (1, -1):
        cloth.pocket(S, TC, s * 27, 1.225, (.092, .082), GOLD, .36, gw, button=HIDE_D)
        cloth.pocket(S, KC, s * 58, .830, (.125, .120), GOLD, .32, gw, button=HIDE_D)
        cloth.seam(S, TC, [(s * 104, 1.330), (s * 135, 1.312), (s * 172, 1.305)], GOLD, .008)
        cloth.seam(S, KC, line((s * 96, 1.02), (s * 98, .69), 6), GOLD, .008)
    strap(S, TC, [(a, 1.045) for a in range(0, 360, 24)], .052, .012, STRAP, .009, closed=True, edge=lt(STRAP, .2))
    for a in (48, 128, -128, -56):
        strap(S, TC, [(a, 1.080), (a, 1.045), (a, 1.010)], .020, .005, HIDE_D, .022, edge=lt(HIDE_D, .2))
    cloth.buckle(S, TC, 3, 1.045, .066, PEWTER, {"hips": .5, "spine": .5}, .028)
    cloth.lapels(S, TC, [(120, 1.446, .104, 112, 1.400, .024), (74, 1.440, .110, 70, 1.366, .024), (42, 1.392, None, 48, 1.312, .020), (18, 1.322, None, 26, 1.268, .016)], GOLD, lt(GOLD, .06), lambda p: nw(("chest", .88), ("neck", .12)), .014)
    cloth.braces(S, TC, (78, 1.368), (43, 1.075), .040, STRAP, PEWTER, 1.300, .008)
    # tool pouch and a spanner at the right hip, a spare pouch at the back
    cloth.satchel(S, KC, -40, .880, (.145, .135, .068), HIDE, {"hips": .82, "coat_r_1": .18}, .012, 3)
    p, n, w = KC.ring(-37, 1.03)
    spanner(S, p + n * .034 + [0, .045, 0], .20, {"hips": .82, "spine": .18}, PEWTER, xf.ry(-37) @ xf.rz(6))
    cloth.satchel(S, KC, 128, .940, (.118, .100, .056), HIDE_D, {"hips": .82, "coat_l_1": .10, "coat_b_1": .08}, .008, -3)
    S.add(T); S.add(K)
    # the pack: grey roll on top, olive bag, a big spanner hung from it
    cloth.roll(S, (0, 1.330, -.278), .086, .212, ROLL, STRAP, straps=(-.48, .48), n=11)
    cloth.pack(S, (0, 1.130, -.262), (.340, .280, .170), OLIVE_D, OLIVE, STRAP, fl=.52, xs=.28)
    cw = lambda p: nw(*[("scarf_%d" % (i + 1), v) for i, v in enumerate(np.clip([1 - (.985 - p[1]) / .055, 1 - abs(.930 - p[1]) / .055, 1 - abs(.875 - p[1]) / .055, (.875 - p[1]) / .055], 0, 1))]) if p[1] < .984 else {"scarf_1": 1.0}
    S.pole([(.085, 1.03, -.360), (.085, 1.005, -.378), (.085, .965, -.390)], [.008, .008, .008], STRAP, 5, lambda p: BACK if p[1] > .99 else {"scarf_1": 1.0})
    spanner(S, (.086, .985, -.392), .235, cw, lt(PEWTER, .10))
    # work trousers with cargo pockets
    cloth.trousers(S, rig, [(.92, .128, .133), (.80, .130, .138), (.66, .119, .132), (.58, .130, .142), (.505, .115, .128), (.435, .132, .142), (.385, .112, .120), (.345, .078, .084), (.320, .066, .072)], [], NIGHT, (.74, 1.02, .184, .138, .142), KC, cool(GOLD, .12), 8, 6, .007, outseam=(.60, .42))
    q = Sculpt()
    for s in (1, -1):
        b = Sculpt()
        b.block((s * (.118 + .124), .690, -.004), (.034, .125, .120), cool(NIGHT, .06), None, .008, (.92, .92))
        b.block((s * (.118 + .131), .742, -.004), (.034, .040, .128), lt(NIGHT, .10), None, .006)
        b.block((s * (.118 + .150), .728, -.004), (.006, .014, .014), HIDE_D, None, .003)
        b.weigh(0, {"upper_leg_" + ("l" if s > 0 else "r"): 1.0})
        q.add(b)
    S.add(q)
    cloth.boots(S, rig, .322, .078, BOOTC, .080, hi=.112, rows=4, cuffcol=CREAM_D, cuff_h=.090, cuff_r=.086, cuff_th=.024, sth=.030)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.050, .042, .054), (-.014, .078, .090), (.060, .098, .108), (.125, .092, .101), (.175, .102, .111), (.225, .094, .102), (.265, .092, .098), (.290, .070, .076)], [], GOLD, 9, 8, .006)
            cloth.cuff(m, arm_w(rig), .238, .320, .086, lt(GOLD, .05), .022, 9, jit=.002)
            # dark knitted sleeve with ribs, a strapped gauntlet, huge work gloves
            m.shell([oval(-y, r, r * 1.05, r * 1.05, 10, ph=.5 * (i % 2)) for i, (y, r) in enumerate(((.290, .062), (.330, .072), (.365, .067), (.400, .072), (.430, .062)))], lambda i, j: (warm if (i + j) % 2 else cool)(NIGHT_D, .06), arm_w(rig))
            cloth.cuff(m, arm_w(rig), .386, .474, .068, cool(SLATEC, .15), .012, 9, seed=8)
            for y in (.434,):
                m.shell([oval(-y + e, r, r * 1.06, r * 1.06, 9, ph=.5) for e, r in ((.008, .074), (.008, .083), (-.008, .083), (-.008, .074))], STRAP_D, arm_w(rig))
            cloth.glove(m, rig, 1.64, MITT, cuffcol=lt(MITT, .05), flare=.040, long=.040)
        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    fold2 = lambda c: (lambda j, k: (warm if (j + k) % 2 else cool)(c, .09))
    S.torus((0, 1.440, .002), .098, .096, lambda j: .036 + .009 * (j % 2), fold2(NIGHT), 9, 5, xf.rx(10), nk, 1.20, 3, .006)
    S.torus((0, 1.488, .006), .084, .082, lambda j: .024 + .006 * ((j + 1) % 2), fold2(lt(NIGHT, .06)), 9, 4, xf.rx(-4), nk, 1.25, 5, .005)
    S.sheet(np.array([[TC.ring(p, y, l + (.012 if p == 0 else 0))[0] for p in q] for y, q, l in ((1.43, (-26, 0, 26), .032), (1.37, (-22, 0, 22), .036), (1.29, (-6, 0, 6), .026))]), lambda i, j: (warm if (i + j) % 2 else cool)(NIGHT, .07), .012, ref=(0, 1.3, 0), w={"chest": 1.0}, top=True)
    cloth.hood(S, 1.408, .104, .236, .232, .060, GOLD, GOLD_D, zf=.140, vee=.10, puff=1.35, point=.0, jit=.008)
    cloth.dust(S, [((0, 1.42, -.28), (.23, .04, .10))], 3, keep=.8)
    hd, o, H = heads.player_head(S, rig, "courier", neck=.076)
    hair.boden(S, hd, o, H)
    st = dict(hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, stance={"fB.x": .07, "aB.abd": 19, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 22, "aR.abd": 19, "h.x": -.055, "fL.x": .14, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=21, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=24, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, lean=10, elbow=(66, 20)),
                        sprint=dict(abd=24, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, lean=17, elbow=(74, 22))),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return rig, S, st


# ================================================================== SILVA, guide
def ranger():
    # one end of the shawl is thrown back over the left shoulder
    sc = [(.098, 1.470, -.080), (.142, 1.370, -.165), (.158, 1.245, -.192), (.166, 1.115, -.206), (.172, .985, -.215)]
    d = dims(.085, .415, .440, .082, 1.030, 1.190, 1.445, 1.515, .146, 1.375, .250, .232, 12, (-.060, .078, .148, .021), (0, 1.215, -.115), sc, 1.115, .385, .275, .140, coat_open=1,
             calm=.40, scarf_sim=dict(k=9.0, k2=6.0, damp=2.6, grav=9.8, drag=.9, quad=.26, flut=1.0),
             hair_1=(-.030, 1.545, -.118), hair_2=(-.122, 1.505, -.020), hair_3=(-.128, 1.405, .140), hair_4=(-.112, 1.265, .188), hair_tip=(-.098, 1.115, .192),
             hair_sim=dict(k=260.0, k2=120.0, damp=26.0, grav=3.0, drag=.4, quad=.10, flut=.3, r=.13, lean="chest"))
    rig = Human(d)
    S = Sculpt()
    S.people = True
    COAT, COAT_D = lin("#AD9C84"), lin("#8F806B")
    gw = garment_w(rig, 1.085, .385, split=True)
    T = Sculpt()
    cloth.body(T, [(1.065, .114, .094, .096), (1.115, .106, .088, .091), (1.165, .130, .104, .108), (1.26, .142, .112, .114), (1.34, .148, .096, .108), (1.40, .106, .072, .086), (1.46, .056, .050, .056)], [(1.136, 1.190, 1, .006)], COAT, gw, 14, 5, .0035)
    # wraps over to one side: the front opens only below the hip, and hangs longer at the sides
    hem = polar([(6, .500), (30, .430), (60, .385), (90, .370), (140, .385), (180, .395), (220, .385), (270, .370), (300, .385), (330, .430), (354, .500)])
    K = eli_coat(rig, S, gw, 1.118, hem, polar([(6, .180), (40, .236), (70, .268), (90, .280), (140, .270), (180, .250), (220, .270), (270, .280), (290, .268), (320, .236), (354, .180)]), polar([(0, .092), (90, .110), (180, .094), (270, .110)]),
                 [8, 30, 40, 66, 76, 102, 112, 138, 148, 172, 188, 212, 222, 248, 258, 284, 294, 320, 330, 352], COAT, COAT, band=.034, fold=.014, lining=lin("#5E4A42"))
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.112, .088, .58, .152, range(-60, 61, 20), 4, .008, 6), BARK, .008, w=garment_w(rig, 1.085, .58))
    cloth.seam(S, KC, line((180, 1.06), (180, .43), 9), COAT, .008)
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 82, 1.05), (s * 86, .42), 9), COAT, .007)
        cloth.stitches(S, KC, line((s * 14.5, 1.03), (s * 12.5, .55), 10), lt(COAT, .28))
    thread = lin("#7A5A52")
    cloth.frieze(S, KC, lambda p: hem(p) + .058, thread, .022, .074, .005, (28, 332), .0035)
    strap(S, TC, [(18, 1.335), (12, 1.25), (6, 1.150)], .012, .004, cool(COAT, .12), .002, edge=lt(COAT, .2))
    for y, a in ((1.215, 14), (1.165, 11)):
        p, n, w = TC.ring(a + 5, y, .008)
        S.block(p, (.014, .014, .007), HIDE_D, None, .004, w=w)
    # broad belt wound twice, its end hanging at the right
    strap(S, TC, [(a, 1.128) for a in range(0, 360, 24)], .030, .009, HIDE_D, .006, closed=True, edge=lt(HIDE_D, .2))
    strap(S, TC, [(a, 1.098) for a in range(0, 360, 24)], .030, .012, STRAP, .007, closed=True, edge=lt(STRAP, .2))
    cloth.buckle(S, TC, 9, 1.113, .046, OLDBRASS, {"hips": .5, "spine": .5}, .024, 1.15)
    strap(S, KC, line((-22, 1.085), (-19, .80), 7), .022, .006, STRAP, .014, edge=lt(STRAP, .2))
    cloth.satchel(S, KC, -46, .985, (.112, .150, .056), HIDE, {"hips": .82, "coat_r_1": .18}, .008, 4)
    strap(S, TC, [(-132, 1.36), (-150, 1.30), (-172, 1.235), (166, 1.175), (146, 1.135)], .026, .007, STRAP, .009, edge=lt(STRAP, .18))
    cloth.satchel(S, KC, -146, .950, (.185, .185, .074), OLIVE, {"hips": .76, "coat_r_1": .10, "coat_b_1": .14}, .012, -3, flap=.55, straps=2)
    cloth.satchel(S, KC, 142, .975, (.095, .110, .050), HIDE, {"hips": .82, "coat_l_1": .08, "coat_b_1": .10}, .008, -3)
    S.add(T); S.add(K)
    # cream shoulder cape, plum shawl wound over it
    ph = [i * 360 / 14 for i in range(14)]
    cy = polar([(0, 1.275), (40, 1.245), (90, 1.205), (140, 1.235), (180, 1.262), (220, 1.235), (270, 1.205), (320, 1.245)])
    cg = np.zeros((4, 14, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(((1.400, .100, .080), (1.360, .146, .102), (1.310, .188, .130), (None, .248, .180))):
            f = .009 * (1 if j % 2 else -1) * i
            cg[i, j] = [math.sin(r) * (rx + f), cy(a) + .006 * (j % 2) if y is None else y, math.cos(r) * (rz + f) - .012]
    C = Sculpt()
    C.sheet(cg, lambda i, j: (warm if (i + j) % 2 else cool)(lt(COAT, .05), .05), .013, closed=True, inner=lin("#5E4A42"), w=cape_w(rig, 1.37, .62))
    CC = Cast(C)
    cloth.stitches(S, CC, [(a, cy(a) + .020) for a in range(100, 262, 12)], cool(COAT, .30), lift=.003)
    S.add(C)
    rg = rnd(9)
    ph = [i * 360 / 13 for i in range(13)]
    sy = polar([(0, 1.290), (45, 1.320), (90, 1.312), (135, 1.300), (180, 1.318), (225, 1.300), (270, 1.312), (315, 1.325)])
    sh = np.zeros((4, 13, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(((1.480, .078, .076), (1.450, .160, .128), (1.392, .216, .170), (None, .240, .190))):
            f = .008 * (1 if (j + i) % 2 else -1) * min(i, 2)
            sh[i, j] = [math.sin(r) * (rx + f), (sy(a) if y is None else y + .5 * f) + (rg.uniform(-.007, .007) if i else 0), math.cos(r) * (rz + f) - .012]
    S.sheet(sh, lambda i, j: (warm if (i * 2 + j) % 3 else cool)(PLUMC, .10), .017, closed=True, inner=dk(PLUMC, .4), w=cape_w(rig, 1.40, .55), edge=lt(PLUMC, .24))
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.455, .002), .092, .090, lambda j: .036 + .010 * (j % 2), lambda j, k: (warm if (j + k) % 2 else cool)(PLUMC, .10), 9, 5, xf.rx(10) @ xf.rz(5), nk, 1.05, 3, .006)
    S.torus((0, 1.497, .004), .072, .070, lambda j: .024 + .006 * ((j + 1) % 2), lambda j, k: (warm if (j + k) % 2 else cool)(lt(PLUMC, .05), .10), 9, 4, xf.rx(-3) @ xf.rz(-7), nk, 1.15, 5, .004)
    # the short end in front, embroidered and fringed
    fp = [(.050, 1.40, .152), (.062, 1.31, .180), (.070, 1.20, .170), (.078, 1.09, .164), (.086, .99, .184), (.092, .915, .198)]
    fw = [.080, .092, .088, .092, .096, .100]
    fg = np.array([[np.array(p) + [u * wd, -abs(u) * .010, -.020 * abs(u) + (.008 if i % 2 else -.005) * (1 if u else -1)] for u in (-.5, 0, .5)] for i, (p, wd) in enumerate(zip(fp, fw))])
    fwt = lambda p: nw(("chest", float(xf.sm(1.16, 1.30, p[1]))), ("spine", (1 - float(xf.sm(1.16, 1.30, p[1]))) * float(xf.sm(1.02, 1.12, p[1]))), ("hips", 1 - float(xf.sm(1.02, 1.12, p[1]))))
    FE = Sculpt()
    FE.sheet(fg, lambda i, j: (warm if (i + j) % 2 else cool)(PLUMC, .08), .012, ref=(0, 1.2, 0), top=True, w=fwt, edge=lt(PLUMC, .22))
    FC = Cast(FE)
    mark = lin("#A08078")
    for dy in (0, .020):
        stroke(FE, FC, [(-.036, dy), (-.018, .018 + dy), (0, dy), (.018, .018 + dy), (.036, dy)], .005, mark, .090, .940, lift=.003, front=1)
    cloth.fringe(FE, fg[-1, 0], fg[-1, -1], (0, -1, .05), 6, .040, .008, PLUMC, fwt)
    S.add(FE)
    A = Sculpt()
    tail(A, d, (.090, .114, .110), PLUMC, .013, fringe=0, side=(1, .10, -.12), fold=.018, col2=lt(PLUMC, .10))
    AC = Cast(A)
    mountain(A, AC, .169, 1.030, .070, mark, .006, front=-1)
    stroke(A, AC, [(-.040, -.014), (.040, -.014)], .005, mark, .169, 1.030, lift=.004, front=-1)
    S.add(A)
    cloth.trousers(S, rig, [(.94, .082, .083, 0), (.80, .086, .092), (.66, .082, .088), (.56, .088, .094), (.50, .080, .088), (.440, .092, .100), (.385, .080, .088), (.340, .052, .058), (.300, .044, .050)], [], lin("#57463F"), (.78, 1.08, .108, .088, .092), KC, cool(COAT, .12), 8, 6, .0045)
    cloth.boots(S, rig, .298, .052, BOOTC, .053, rows=4, cuffcol=lin("#4C3B33"), cuff_h=.066, cuff_r=.056, cuff_th=.015)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .030, .040), (.006, .050, .058), (.08, .060, .068), (.17, .055, .062), (.215, .063, .072), (.25, .056, .064), (.315, .075, .081), (.360, .068, .074), (.378, .048, .054)], [], COAT, 8, 7, .004)
            cloth.cuff(m, arm_w(rig), .338, .414, .064, lt(COAT, .06), .016, 8, jit=.0015)
            cloth.glove(m, rig, 1.02, MITT, cuffcol=lt(MITT, .06), flare=.040, long=.085)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "ranger", neck=.044)
    knot = hair.silva(S, hd, o, H, SILVER)
    hair.silva_plait(S, d, knot, SILVER)
    st = dict(port=dict(x=-.22, y=-.38, z=.46, yaw=52, pitch=34, roll=-10, fast=dict(x=-.25, y=-.29, pitch=20, yaw=46)), glider=1, tempo=1.12, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .05}, idle={"h.x": -.060, "h.roll": -4, "spine.roll": 3, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .10},
              gait=dict(walk=dict(arm=(0, 24), roll=3, bob=.022, clean=1, lean=3), run=dict(arm=(4, 38), lean=8, clean=6), sprint=dict(lean=14)), cy0=0)
    return rig, S, st
