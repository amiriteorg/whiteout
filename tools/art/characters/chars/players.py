"""The four playable characters. Back view first: that is what the camera sees."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *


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


# ================================================================== SCOUT
def scout():
    sc = [(.045, 1.135, -.075), (.075, .985, -.155), (.105, .815, -.215), (.13, .645, -.265), (.155, .475, -.30)]
    d = dims(.075, .295, .325, .076, .80, .94, 1.13, 1.20, .128, 1.075, .20, .185, 15, (-.058, .072, .135, .020), (0, 1.03, -.115), sc, .90, .42, .25, .125,
             scarf_sim=dict(k=6.0, k2=9.0, damp=1.2, grav=9.8, drag=7.0, flut=1.0))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, .885, .42, split=True)
    # body
    T = Sculpt()
    torso(T, [(.86, .108, .088, .088, 0), (.91, .110, .088, .090, 0), (.955, .124, .100, .104, 0), (1.03, .142, .104, .112, -.004), (1.085, .150, .094, .108, -.008), (1.13, .105, .072, .088, -.01), (1.17, .058, .052, .058, -.01)], IVORY, gw, 12, 2)
    # inner tunic, seen in the front opening
    T.sheet(skirt(.90, .104, .555, .165, range(0, 360, 36), 3, .008, 6), mix(IVORY_D, LEA_L, .25), .006, closed=True, w=garment_w(rig, .885, .5))
    # robe: long side tails, pointed back panel, open front
    hem = polar([(14, .60), (38, .56), (62, .50), (88, .36), (112, .50), (150, .515), (180, .455), (210, .52), (246, .51), (268, .335), (292, .47), (318, .575), (344, .625)])
    rh = polar([(14, .172), (62, .215), (88, .275), (112, .235), (180, .235), (246, .24), (268, .30), (300, .215), (344, .17)])
    ph = [16, 38, 62, 88, 108, 132, 156, 180, 204, 228, 250, 268, 292, 318, 342]
    K = Sculpt()
    g = skirt(.905, .114, hem, rh, ph, 5, .010, 4)
    dash = lambda i, j: RUST_L * .95 if (i == 3 and j in ()) else IVORY
    K.sheet(g, dash, .009, inner=dk(IVORY, .30), w=gw)
    KC = Cast(K)
    TC = Cast(T)
    for a in (80, 91, 262, 273):         # rust stitches near the tail points
        y = hem(a) + .055 + .02 * abs(a - 88 if a < 180 else a - 268) / 10
        stroke(S, KC, [(-.016, -.004), (.016, .004)], .020, RUST_L, a, y, lift=.003)
    # belt and buckle
    strap(S, TC, [(a, .905) for a in range(0, 360, 30)], .036, .008, LEA_D, .003, closed=True)
    buckle(S, TC, 0, .905, .050, BRASS, {"hips": .5, "spine": .5}, .020)
    # shoulder cape: short, pointed to one side
    cg = np.zeros((4, 14, 3))
    cy = polar([(0, 1.01), (40, .985), (80, .965), (115, .985), (150, 1.0), (180, 1.02), (215, .985), (262, .925), (300, .965), (335, 1.0)])
    for j in range(14):
        a = j * 360 / 14
        r = math.radians(a)
        sx = abs(math.sin(r))
        for i, (y, rx, rz) in enumerate(((1.165, .062, .062), (1.125, .125, .098), (1.07, .178, .122), (None, .205, .142))):
            y = cy(a) if y is None else y
            f = .006 * (1 if j % 2 else -1) * i
            cg[i, j] = [math.sin(r) * (rx + f), y, math.cos(r) * (rz + f) - .010]
    C = Sculpt()
    C.sheet(cg, IVORY, .009, closed=True, w=cape_w(rig, 1.10), inner=dk(IVORY, .35))
    CC = Cast(C)
    # straps: front and back, disappearing under the cape and scarf
    strap(S, TC, [(40, 1.025), (28, 1.018), (12, 1.00), (-12, .965), (-36, .925)], .030, .007, LEA, .006)
    strap(S, TC, [(-150, 1.035), (-162, 1.02), (-177, .99), (165, .945), (148, .91)], .030, .007, LEA, .006)
    b1 = {"hips": .8, "coat_r_1": .2}
    satchel(S, KC, -48, .835, (.095, .085, .048), LEA, b1, .004, 4)
    satchel(S, KC, 146, .845, (.125, .115, .055), LEA, {"hips": .8, "coat_b_1": .2}, .004, -4)
    S.add(T); S.add(K); S.add(C)
    # legs: baggy to below the knee, then wrapped shins
    legs(S, rig, [(.74, .088, .085, .092), (.60, .092, .092, .098), (.47, .094, .096, .096), (.385, .090, .096, .088), (.335, .062, .066, .064), (.318, .046, .048, .05)], PLUM, 8, 5, .005, (.60, .87, .112, .092, .096), under=KC)
    boots(S, rig, [(.175, .046, .048, .052), (.125, .041, .044, .048), (.075, .042, .048, .050)], BOOT, wid=.046, hi=.080)
    wr = [(.33, .043, .044, .05), (.27, .044, .045, .052), (.21, .040, .040, .047), (.165, .038, .040, .044)]
    lw = leg_w(rig)
    for s in (1, -1):
        L_ = Sculpt()
        rr = [oval(y, a, b, c, 8, ph=.5) + [s * d["hipx"], 0, 0] for y, a, b, c in wr]
        L_.shell(rr, IVORY_D * 1.08, lw)
        q = Cast(L_, (s * d["hipx"], 0))
        for y0, y1 in ((.305, .235), (.235, .305), (.245, .185)):
            strap(S, q, line((-120, y0), (120, y1), 6), .014, .003, dk(BOOT, .05), .002)
        S.add(L_)
    leg_ring(S, rig, .178, .150, .050, .051, BOOT, 8, th=.01)
    # arms
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.030, .028, .038), (.005, .048, .056), (.06, .055, .062), (.14, .058, .066), (.215, .066, .078, .003), (.262, .074, .090, .006), (.280, .077, .094, .007), (.318, .083, .102, .008)], IVORY, 8, [None, RUST_L, None], dk(IVORY, .5))
            m.shell([oval(-y, r, r * 1.05, r * 1.05, 6, ph=.5) for y, r in ((.17, .036), (.25, .036), (.33, .031), (.385, .025))], INK, arm_w(rig))
            m.shell([oval(-y, r, r * 1.08, r * 1.08, 6, ph=.5) for y, r in ((.335, .034), (.352, .036), (.368, .031))], dk(INK, .2), arm_w(rig))
            hand(m, rig, .95, INK, SKIN)
        S.add(arm_part(rig, k, arm))
    # scarf: two loops and the long tail
    nw_ = lambda p: nw(("chest", .55), ("neck", .45))
    S.torus((0, 1.125, -.004), .098, .092, lambda j: .036 + .006 * (j % 2), lambda j, k: RUST if (j + k) % 3 else RUST_L, 10, 5, xf.rx(9) @ xf.rz(-5), nw_, 1.0, 3, .004)
    S.torus((0, 1.172, .000), .078, .074, lambda j: .030 + .005 * ((j + 1) % 2), lambda j, k: RUST_L if (j + k) % 3 else RUST, 9, 5, xf.rx(-5) @ xf.rz(7), nw_, 1.05, 5, .004)
    tail(S, d, (.085, .150, .185), RUST, .012, fringe=5, flen=.085, side=(1, .10, -.25), fold=.020, col2=RUST_D)
    # head
    hd, o, H = head(S, rig, SKIN, BLUSH, INK, H=.228, frown=.4)
    scout_hair(S, o, H, INK)
    st = dict(hold="one", tempo=1.0, stance={"h.y": -.02}, gait=dict(run=dict(arm=(2, 48)), sprint=dict(lean=18)), idle={}, gaze=2)
    return rig, S, st


def scalp(S, o, H, col, front=.80, back=.30, grow=1.09, w=None, side=.55, seed=8):
    """Hair cap: hugs the skull, hairline rises at the front."""
    w = w or {"head": 1.0}
    rows = []
    n = 12
    rg = rnd(seed)
    for t in (0, .35, .68, 1.0):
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


def lock(S, o, H, pts, wid, th, out, col, w=None):
    S.clump([o + np.array(p) * H for p in pts], [a * H for a in wid], [a * H for a in th], np.array(out, float), col, w or {"head": 1.0})


def scout_hair(S, o, H, col):
    """Choppy black bob, blown back, ends flicked out."""
    hi = lt(col, .10)
    scalp(S, o, H, col, .86, .22, 1.10, side=.50)
    hw = lambda t: (lambda p: nw(("head", 1 - t), ("hair_1", t)))
    rg = rnd(21)
    # back and sides: two overlapping layers
    for layer, (y0, y1, r, n, a0, a1) in enumerate(((.66, -.10, .50, 9, 78, 282), (.84, .16, .53, 8, 88, 272))):
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1))
            s, c = math.sin(a), math.cos(a)
            f = rg.uniform(.88, 1.12)
            rx, rz = .40, .50
            e = 1.32 + .16 * rg.uniform(-.5, 1)
            yy = y1 + .10 * rg.uniform(-1, 1) + .12 * max(0, c + .3)
            pts = [(s * rx * .82, y0 + .14, c * rz * .85), (s * rx * 1.10, (y0 * .62 + yy * .38), c * rz * 1.08), (s * rx * 1.16 * f, y0 * .22 + yy * .78, c * rz * 1.12), (s * rx * e, yy, c * rz * e)]
            t = .35 if c < -.2 else .12
            lock(S, o, H, pts, (.20, .30, .25, 0), (.05, .085, .07, 0), (s, .25, c), col if (i + layer) % 3 else hi, lambda p, t=t: nw(("head", 1 - t * float(xf.sm(o[1] + .6 * H, o[1], p[1]))), ("hair_1", t * float(xf.sm(o[1] + .6 * H, o[1], p[1])))))
    # crown, swept from a side parting
    for a, l in ((-150, .62), (-95, .60), (-50, .50), (150, .60), (100, .58), (180, .64)):
        r = math.radians(a)
        s, c = math.sin(r), math.cos(r)
        lock(S, o, H, [(.05, 1.09, .06), (s * .22, 1.06, c * .26), (s * .37, .88, c * .44), (s * .46, 1.09 - l * .9, c * .56)], (.16, .30, .30, 0), (.03, .07, .07, 0), (s * .6, 1, c * .6), hi if a in (-95, 150) else col)
    # fringe: falls across the brow to the left, long pieces frame the face
    for x0, x1, y1, z, wd in ((.06, -.20, .60, .47, .20), (.08, .10, .66, .50, .18), (.06, .26, .56, .46, .19), (.04, -.33, .42, .36, .17), (.08, .37, .36, .32, .17), (.02, -.37, .20, .20, .16), (.08, .40, .12, .18, .15)):
        lock(S, o, H, [(x0, 1.07, .10), (x0 * .4 + x1 * .55, .96, .34), (x1 * .95, .60 + y1 * .32, z), (x1 * 1.04, y1, z * .97)], (.12, .20, wd, 0), (.03, .06, .05, 0), (x1 * .8, .45, .9), hi if x1 in (.10, -.33) else col)
    # flyaways
    for p in ([(-.20, 1.0, -.2), (-.42, .90, -.36), (-.62, .84, -.46)], [(.24, .98, -.22), (.46, .84, -.38), (.64, .74, -.44)], [(-.30, .70, -.36), (-.52, .52, -.50), (-.68, .46, -.60)]):
        lock(S, o, H, p, (.12, .11, 0), (.04, .04, 0), (0, 1, -.3), col)


# ================================================================== TRACKER
def tracker():
    sc = [(-.20, .93, -.30), (-.205, .86, -.31), (-.21, .79, -.315), (-.21, .72, -.32), (-.21, .66, -.32)]
    d = dims(.095, .245, .275, .122, .74, .92, 1.165, 1.225, .205, 1.085, .195, .175, 20, (-.075, .095, .165, .022), (0, 1.03, -.30), sc, .86, .46, .37, .20, hipz=0,
             scarf_sim=dict(k=30.0, k2=12.0, damp=2.0, grav=9.8, drag=1.0, flut=.3))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, .845, .46)
    T = Sculpt()
    torso(T, [(.80, .205, .178, .172, 0), (.855, .204, .176, .170, 0), (.90, .220, .188, .182, 0), (1.00, .245, .190, .190, 0), (1.09, .245, .165, .178, -.005), (1.15, .180, .125, .14, -.01), (1.20, .09, .08, .09, -.01)], TEAL, gw, 12, 3, .005)
    # coat skirt: overlapped at the front, pale lining strip, trimmed hem
    ph = list(range(0, 360, 24))
    ph = [p + (6 if i % 2 else 0) for i, p in enumerate(ph)]
    g = skirt(.86, polar([(0, .182), (90, .208), (180, .176), (270, .208)]), polar([(0, .47), (45, .475), (90, .465), (180, .455), (270, .465), (315, .475)]), polar([(0, .285), (90, .355), (180, .315), (270, .355)]), ph, 5, .011, 7)
    K = Sculpt()
    # last band is the trim
    for j in range(len(ph)):
        g[3, j] = g[4, j] + (g[2, j] - g[4, j]) * .16
        g[4, j] = g[4, j]
        g[2, j] = g[1, j] + (g[3, j] - g[1, j]) * .52
    K.sheet(g, lambda i, j: FUR_D if i == 3 else TEAL, .012, inner=dk(TEAL, .45), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    for y0, y1, w0 in ((.835, .62, .052), (.62, .492, .060)):
        strap(S, KC, line((-14, y0), (-15.5, y1), 4), w0, .004, FUR_D, .004)
    strap(S, KC, line((3, .83), (4.5, .49), 6), .010, .005, dk(TEAL, .30), .003)
    mountain(S, KC, 32, .535, .19, FUR_D, .017)
    mountain(S, KC, 180, .525, .30, FUR_D, .020)
    strap(S, TC, [(a, .862) for a in range(0, 360, 30)], .054, .010, LEA_D, .004, closed=True)
    buckle(S, TC, 12, .862, .078, BRASS, {"hips": .6, "spine": .4}, .026)
    # straps of the pack and a fur-edged strap
    strap(S, TC, line((-34, 1.13), (-36, .89), 7), .040, .008, LEA, .006)
    strap(S, TC, line((46, 1.12), (-10, .885), 8), .036, .012, FUR_D, .006)
    satchel(S, KC, -34, .80, (.135, .125, .075), LEA, {"hips": .85, "coat_r_1": .15}, .010, 2)
    # legs, fur-topped boots
    legs(S, rig, [(.66, .118, .125, .125), (.55, .120, .130, .128), (.45, .124, .130, .124), (.375, .116, .124, .116), (.335, .096, .10, .10)], PLUM, 8, 6, .007, (.52, .84, .195, .165, .165), under=KC)
    boots(S, rig, [(.31, .094, .096, .100), (.22, .088, .092, .096), (.14, .084, .092, .092), (.085, .080, .088, .088)], BOOT, wid=.084, hi=.128, instep=1.12)
    leg_ring(S, rig, .365, .285, .108, .114, FUR, 7, .034, 3)
    # arms: puffed coat sleeve with a shoulder flap, fur cuffs, mittens
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.075, .044, .052), (-.03, .080, .088), (.04, .098, .108), (.105, .108, .122), (.112, .096, .106), (.17, .096, .108), (.225, .108, .120), (.285, .098, .108), (.315, .080, .086)], TEAL, 8, None, dk(TEAL, .5), 4, .006)
            fw = arm_w(rig)
            rg = rnd(5)
            rows = []
            for y, a, z in ((.275, .070, 0), (.268, .096, 0), (.305, .116, .5), (.345, .108, 1), (.352, .070, 0)):
                r = oval(-y, a, a * 1.06, a * 1.06, 12)
                zz = (np.arange(12) % 2) * z
                r[:, 1] -= zz * .022
                r[:, [0, 2]] *= (1 + .06 * zz)[:, None]
                rows.append(r + rg.uniform(-.004, .004, r.shape))
            m.shell(rows, [lt(FUR, .1), FUR, FUR, dk(FUR, .35)], fw)
            hand(m, rig, 1.22, LEA, None, True)
        S.add(arm_part(rig, k, arm))
    # pack and bedroll
    pw = {"chest": .75, "spine": .25}
    B = Sculpt()
    B.block((0, .955, -.262), (.265, .235, .135), LEA, None, .026, (.94, .90))
    B.block((.165, .945, -.245), (.075, .165, .105), LEA_D, None, .018, (.9, .9))
    B.block((-.165, .945, -.245), (.075, .165, .105), LEA_D, None, .018, (.9, .9))
    fl = np.array([[[-.130, 1.065, -.185], [0, 1.072, -.185], [.130, 1.065, -.185]], [[-.138, 1.085, -.262], [0, 1.092, -.262], [.138, 1.085, -.262]], [[-.140, 1.05, -.338], [0, 1.055, -.344], [.140, 1.05, -.338]], [[-.136, .965, -.345], [0, .952, -.352], [.136, .965, -.345]]])
    B.sheet(fl, LEA_L * .92, .010, ref=(0, .95, -.26), edge=LEA_D)
    for x in (-.075, .075):
        B.block((x, .965, -.352), (.026, .085, .012), BRASS)
        B.block((x, .895, -.336), (.022, .09, .010), LEA_D)
    # bedroll with a spiral on each end
    bc = np.array([0, 1.165, -.262])
    rr = .092
    n = 9
    rings = []
    for x in (-.205, -.198, -.07, .07, .198, .205):
        q = rr * (.90 if abs(x) > .2 else 1.0)
        a = (np.arange(n) + .3) * 2 * math.pi / n
        rings.append(np.stack([np.full(n, x), np.cos(a) * q * .96, np.sin(a) * q], 1) + bc)
    B.shell(rings, lambda i, j: LEA_L if (j % 3) else lt(LEA_L, .12), None, True, True, capcol=LEA_L * .85)
    for s in (1, -1):
        sp = []
        for i in range(15):
            a = i * .95
            q = rr * (.80 - .72 * i / 14)
            sp.append(np.array([s * .2075, math.cos(a) * q, math.sin(a) * q]) + bc)
        for a, b in zip(sp[:-1], sp[1:]):
            t = xf.unit(b - a)
            u = np.cross([s, 0, 0], t) * .0065
            i0 = B.add_v([a - u, a + u, b + u, b - u])
            B.add_f([i0, i0 + 1, i0 + 2, i0 + 3] if np.cross(a + u - (a - u), b + u - (a - u))[0] * s > 0 else [i0 + 3, i0 + 2, i0 + 1, i0], LEA_D)
    for x in (-.115, .115):
        rg_ = [np.stack([np.full(n, x + e), np.cos((np.arange(n) + .3) * 2 * math.pi / n) * (rr + g_), np.sin((np.arange(n) + .3) * 2 * math.pi / n) * (rr + g_)], 1) + bc for e, g_ in ((-.017, -.002), (-.017, .008), (.017, .008), (.017, -.002))]
        B.shell(rg_, LEA_D)
    B.weigh(0, pw)
    S.add(B)
    # a loose strap end swings from the pack
    tail(S, d, (.026, .026, .022), LEA, .008, fringe=0, side=(1, 0, 0), fold=.004, rows=6)
    S.add(T); S.add(K)
    # fur mantle and hood
    fur_collar(S, [(1.235, .125, .115, .110, 0), (1.175, .222, .172, .170, .045), (1.095, .312, .215, .222, .075)], FUR, cape_w(rig, 1.12, .55), 22, 12, .034)
    hd, o, H = head(S, rig, lin("#EDB595"), lin("#DC7F5F"), lin("#8E4529"), H=.236, ear=.0, wide=1.10, jaw=1.12, freckles=True, mouth=.4, brow_t=1.1)
    # hair inside the hood
    hc = lin("#A64E2C")
    for x0, x1, y1, z in ((.05, -.24, .66, .44), (.06, .16, .70, .47), (.06, .33, .50, .37), (.0, -.36, .40, .31), (.05, .39, .22, .24), (0, -.40, .14, .22)):
        lock(S, o, H, [(x0, 1.02, .20), ((x0 + x1) / 2, .95, .36), (x1, .62 + y1 * .3, z), (x1 * 1.03, y1, z * .96)], (.16, .24, .22, 0), (.03, .05, .05, 0), (x1 * .8, .4, .9), hc if x1 > -.3 else lt(hc, .12))
    hood(S, rig, o, H, TEAL, FUR, 1.0, point=.03)
    st = dict(hold="one", tempo=.90, heavy=1.0, leg_r=.10, stance={"fB.x": .06, "aB.abd": 20, "h.y": -.02, "aB.twist": 4}, idle={"aL.abd": 24, "aR.abd": 20, "h.x": -.07, "fL.x": .17},
              gait=dict(walk=dict(sway=.07, roll=6, abd=22, arm=(4, 24), track=.25, bob=.035, hcross=2), run=dict(abd=26, roll=7, sway=.05, track=.3, arm=(6, 36), hcross=6, lean=11, elbow=(66, 20)),
                        sprint=dict(abd=26, roll=7, sway=.04, track=.35, arm=(8, 50), hcross=8, lean=18, elbow=(74, 22))),
              aim={"gun.x": -.34, "gun.z": .98, "gun.y": .16})
    return rig, S, st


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


# ================================================================== COURIER
def courier():
    # the pale mantle's long corner hangs off the right shoulder
    sc = [(-.155, 1.165, -.085), (-.185, 1.05, -.125), (-.20, .94, -.145), (-.212, .83, -.155), (-.222, .72, -.16)]
    d = dims(.075, .335, .365, .072, .885, 1.03, 1.24, 1.31, .128, 1.185, .215, .20, 13, (-.058, .072, .140, .020), (0, 1.12, -.10), sc, 1.0, .52, .225, .115,
             scarf_sim=dict(k=44.0, k2=26.0, damp=2.4, grav=9.8, drag=1.5, flut=.7), hair_1=(0, 1.40, -.115), hair_2=(.004, 1.345, -.160), hair_tip=(.01, 1.24, -.185))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, .985, .5, split=False)
    T = Sculpt()
    torso(T, [(.95, .092, .076, .078, 0), (1.0, .088, .074, .076, 0), (1.05, .102, .084, .086, 0), (1.12, .122, .092, .098, -.003), (1.18, .132, .084, .096, -.008), (1.23, .092, .064, .078, -.01), (1.275, .052, .048, .054, -.008)], OCHRE, gw, 12, 4)
    # tunic: short at the front left, a long corner at the back right
    hem = polar([(0, .73), (22, .745), (50, .70), (90, .625), (135, .60), (180, .565), (225, .50), (258, .40), (285, .50), (320, .63), (345, .70)])
    rh = polar([(0, .148), (90, .178), (180, .172), (240, .20), (258, .228), (290, .19), (330, .155)])
    ph = [8, 32, 58, 84, 110, 136, 160, 184, 208, 232, 256, 280, 306, 332, 352]
    K = Sculpt()
    g = skirt(1.0, polar([(0, .080), (90, .092), (180, .080), (270, .092)]), hem, rh, ph, 5, .009, 9)
    K.sheet(g, OCHRE, .008, inner=dk(OCHRE, .40), w=gw, edge=lt(OCHRE, .22))
    KC, TC = Cast(K), Cast(T)
    # pale sash ends at the front
    sg = np.array([[[.012, .985, .088], [.046, .985, .084]], [[.014, .87, .122], [.060, .87, .116]], [[.018, .75, .150], [.072, .755, .142]], [[.050, .635, .168], [.080, .655, .160]]])
    S.sheet(sg, IVORY, .007, ref=(0, .8, 0), w=lambda p: nw(("hips", 1 - float(xf.sm(.98, .84, p[1]))), ("coat_l_1", float(xf.sm(.98, .84, p[1])) * (1 - float(xf.sm(.76, .66, p[1])))), ("coat_l_2", float(xf.sm(.76, .66, p[1])))))
    strap(S, TC, [(a, 1.0) for a in range(0, 360, 30)], .036, .008, LEA_D, .003, closed=True)
    buckle(S, TC, 4, 1.0, .050, FUR_D, {"hips": .5, "spine": .5}, .020)
    strap(S, TC, [(50, 1.205), (34, 1.16), (12, 1.11), (-14, 1.065), (-42, 1.015), (-60, .985)], .028, .007, LEA, .006)
    for ph_, y_ in ((-6, 1.080),):
        buckle(S, TC, ph_, y_, .034, BRASS, None, .016)
    strap(S, TC, [(-135, 1.20), (-150, 1.16), (-172, 1.11), (166, 1.06), (140, 1.015), (120, .985)], .026, .007, LEA, .006)
    satchel(S, KC, -58, .885, (.105, .125, .055), LEA, {"hips": .8, "coat_r_1": .2}, .005, 3)
    satchel(S, KC, 118, .885, (.075, .125, .055), LEA_D, {"hips": .8, "coat_l_1": .2}, .004, -4)
    S.add(T); S.add(K)
    # ochre half cape on the left shoulder, pale mantle over the right with the branch mark
    cw = cape_w(rig, 1.20, .60)

    def cape(phis, ys, prof, col, sd, ww, th=.009):
        cg = np.zeros((len(prof) + 1, len(phis), 3))
        for j, a in enumerate(phis):
            r = math.radians(a)
            for i in range(len(prof) + 1):
                if i < len(prof):
                    y, rx, rz = prof[i]
                    if y < ys(a) + .02:
                        y = ys(a) + .02 * (len(prof) - i)
                else:
                    y, rx, rz = ys(a), prof[-1][1] * 1.13, prof[-1][2] * 1.14
                f = .005 * (1 if j % 2 else -1) * i
                cg[i, j] = [math.sin(r) * (rx + f), y, math.cos(r) * (rz + f) - .008]
        m = Sculpt()
        m.sheet(cg, col, th, w=ww, inner=dk(col, .38), edge=lt(col, .15))
        return m
    pr = [(1.268, .060, .058), (1.232, .118, .088), (1.17, .165, .112)]
    o1 = cape([-30, -8, 16, 40, 64, 88, 112, 136, 160, 184], polar([(-30, 1.12), (16, 1.10), (64, 1.04), (100, 1.03), (136, 1.075), (184, 1.13)]), pr, OCHRE, 1, cw)
    S.add(o1)
    pr2 = [(1.280, .066, .066), (1.243, .140, .106), (1.17, .198, .138)]
    o2 = cape([148, 172, 196, 220, 244, 268, 292, 316, 338], polar([(148, 1.20), (172, 1.10), (196, 1.03), (220, .985), (244, 1.0), (268, 1.02), (292, 1.045), (316, 1.12), (338, 1.21)]), pr2, IVORY, 2, cw, .010)
    S.add(o2)
    OC = Cast(o2)
    br = lin("#8A6E58")
    for sc_, a0, y0 in ((1.0, 206, 1.085), (.8, 288, 1.10)):
        for uv in ([(0, -.055), (0, .050)], [(0, -.022), (-.028, .004), (-.030, .022)], [(0, -.022), (.030, .000), (.034, .018)], [(0, .008), (-.018, .026), (-.018, .040)], [(0, .008), (.018, .028), (.020, .042)]):
            stroke(S, OC, np.array(uv) * sc_, .0095 * sc_, br, a0, y0, lift=.003)
    # hanging corner of the mantle, on the scarf chain
    tail(S, d, (.150, .165, .040), IVORY, .009, fringe=0, side=(.55, 0, -.75), fold=.014, rows=7)
    # legs
    legs(S, rig, [(.82, .078, .076, .084), (.68, .074, .076, .080), (.54, .064, .070, .066), (.42, .058, .064, .058), (.33, .050, .050, .056), (.26, .044, .046, .05)], PLUM, 8, 7, .0035, (.70, .97, .098, .082, .088), under=KC)
    boots(S, rig, [(.29, .047, .048, .054), (.20, .044, .046, .052), (.13, .042, .045, .049), (.075, .042, .048, .050)], BOOT, wid=.045, hi=.082, cap=lt(BOOT, .10))
    leg_ring(S, rig, .315, .255, .056, .062, FUR, 5, 0, 4)
    leg_ring(S, rig, .212, .178, .049, .050, LEA_L, 8)
    leg_ring(S, rig, .135, .112, .048, .050, LEA, 8)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.030, .026, .034), (.005, .042, .048), (.06, .048, .054), (.14, .052, .058), (.22, .058, .068), (.29, .062, .072), (.325, .048, .052)], OCHRE, 8, None, None, 6, .004)
            m.shell([oval(-y, a, a * 1.08, a * 1.08, 7) for y, a in ((.312, .040), (.310, .054), (.350, .060), (.355, .040))], [FUR, FUR, dk(FUR, .35)], arm_w(rig))
            m.shell([oval(-y, r, r * 1.05, r * 1.05, 6, ph=.5) for y, r in ((.335, .033), (.38, .029), (.415, .024))], GLOVE, arm_w(rig))
            hand(m, rig, .95, GLOVE)
        S.add(arm_part(rig, k, arm))
    # rolled collar
    nk = {"chest": .5, "neck": .5}
    S.torus((0, 1.268, -.004), .066, .062, lambda j: .026 + .004 * (j % 2), LEA, 9, 5, xf.rx(6), nk, 1.15, 6, .003)
    S.torus((0, 1.300, .000), .058, .054, lambda j: .020 + .003 * (j % 2), LEA_D, 9, 5, xf.rx(-7), nk, 1.15, 7, .003)
    hd, o, H = head(S, rig, lin("#EDBE9E"), lin("#DF9273"), lin("#A8876A"), H=.226, ear=.46, earup=12, brow_t=.8, wide=.96, frown=.1)
    courier_hair(S, o, H)
    st = dict(hold="one", tempo=1.05, stance={"h.y": -.008, "aB.abd": 8}, idle={"h.x": -.075, "h.roll": -6, "spine.roll": 5, "aR.ik": 0, "aL.elbow": 30, "aL.swing": 6, "fL.x": .10, "fL.z": .13},
              gait=dict(walk=dict(roll=5.5, hyaw=11, track=.7, arm=(0, 34)), run=dict(arm=(0, 50), lean=8, bob=-.062), sprint=dict(lean=15, arm=(4, 66))))
    return rig, S, st


def courier_hair(S, o, H):
    c, c2, c3 = lin("#CDB594"), lin("#B2987A"), lin("#DECAAB")
    scalp(S, o, H, c, .88, .16, 1.09, side=.62)
    # combed back into a low tail: long smooth planes
    for a, col in ((-140, c), (-108, c3), (-72, c2), (-38, c), (0, c3), (38, c), (72, c2), (108, c3), (140, c), (180, c2)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .10, 1.10, .10 + k * .10), (s * .33, 1.00, k * .36), (s * .41, .74, k * .30 - .22), (s * .16, .46, -.50)], (.14, .28, .26, .0), (.03, .065, .065, 0), (s, .8, k * .8 - .2), col)
    # tie and tail
    w1 = {"head": .6, "hair_1": .4}
    S.block(o + np.array([0, .47, -.55]) * H, np.array([.17, .15, .10]) * H, lin("#6A5040"), None, .10 * .15 * H, w=w1)
    ys = [o[1] + .5 * H, 1.345, 1.24]

    def hw(p):
        t = float(xf.sm(1.375, 1.315, p[1]))
        return nw(("head", .5 * float(xf.sm(o[1] + .40 * H, o[1] + .52 * H, p[1]))), ("hair_1", 1 - t), ("hair_2", t))
    for x, l, z, w_, cc in ((0, 1.02, -.86, .30, c), (.12, .86, -.80, .22, c2), (-.13, .92, -.84, .24, c3), (.02, .72, -.98, .20, c)):
        lock(S, o, H, [(x * .3, .50, -.56), (x * .9, .30, -.70 + .1 * abs(x)), (x * 1.2, .5 - l * .55, z), (x * 1.8, .5 - l, z + .04)], (.13, w_, w_ * .9, 0), (.04, .09, .08, 0), (x, .25, -1), cc, hw)
    # parting and face-framing strands
    for x0, x1, y1, z in ((.05, .27, .62, .42), (.05, .38, .30, .28), (.02, -.24, .66, .43), (.02, -.38, .36, .29), (.05, .40, .10, .20), (.02, -.41, .16, .20)):
        lock(S, o, H, [(x0, 1.08, .16), (x0 * .4 + x1 * .62, .97, .38), (x1, .62 + y1 * .3, z), (x1 * 1.02, y1, z * .95)], (.10, .20, .15, 0), (.03, .06, .05, 0), (x1, .5, .9), c3 if x1 > 0 else c)
    for p in ([(.1, .55, -.5), (.24, .30, -.60), (.30, .14, -.58)], [(-.1, .5, -.5), (-.26, .26, -.58), (-.34, .12, -.54)]):
        lock(S, o, H, p, (.10, .09, 0), (.03, .03, 0), (0, 0, -1), c2)


# ================================================================== RANGER
def ranger():
    sc = [(0, 1.40, -.125), (0, 1.31, -.165), (0, 1.22, -.185), (0, 1.15, -.198), (0, 1.085, -.208)]
    d = dims(.08, .39, .425, .086, 1.02, 1.18, 1.425, 1.495, .155, 1.355, .245, .225, 12, (-.062, .080, .155, .022), (0, 1.28, -.14), sc, 1.11, .25, .33, .135,
             scarf_sim=dict(k=55.0, k2=20.0, damp=2.0, grav=9.8, drag=1.6, flut=.4))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, 1.09, .25, split=True)
    T = Sculpt()
    torso(T, [(1.05, .118, .100, .100, 0), (1.11, .115, .096, .098, 0), (1.17, .134, .108, .112, 0), (1.27, .158, .114, .124, -.004), (1.345, .166, .100, .118, -.008), (1.40, .118, .078, .094, -.01), (1.45, .062, .056, .064, -.01)], NAVY, gw, 12, 5)
    # long coat, open at the front and vented at the back
    hem = polar([(0, .235), (50, .23), (90, .21), (135, .22), (178, .235), (182, .235), (225, .22), (270, .21), (310, .23)])
    rh = polar([(12, .245), (60, .29), (90, .315), (135, .32), (178, .30), (182, .30), (225, .32), (270, .315), (300, .29), (348, .245)])
    rt = polar([(0, .108), (90, .124), (180, .108), (270, .124)])
    K = Sculpt()
    for ph in ([14, 34, 56, 78, 100, 122, 144, 164, 178], [182, 196, 216, 238, 260, 282, 304, 326, 346]):
        g = skirt(1.11, rt, hem, rh, ph, 7, .011, 10 + ph[0])
        # band near the hem for the trim
        for j in range(len(ph)):
            a, b = g[4, j].copy(), g[6, j].copy()
            g[5, j] = b + (a - b) * .24
            g[4, j] = b + (a - b) * .46
        K.sheet(g, lambda i, j: FUR_D if (i == 4) else NAVY, .011, inner=dk(NAVY, .45), w=gw)
    KC, TC = Cast(K), Cast(T)
    # vent edges, front edges
    for a, b in ((171.5, 174.5), (188.5, 185.5)):
        strap(S, KC, line((a, .30), (b, .72), 7), .022, .003, FUR_D, .003)
    mountain(S, KC, 52, .385, .20, FUR_D, .020)
    mountain(S, KC, -52, .385, .20, FUR_D, .020)
    # inner robe and hanging trimmed panel
    S.sheet(skirt(1.10, .098, .60, .155, range(-60, 72, 22), 3, .006, 6), dk(NAVY, .30), .006, w=garment_w(rig, 1.09, .5))
    pw = lambda p: nw(("hips", 1 - float(xf.sm(1.08, .94, p[1]))), ("coat_l_1", float(xf.sm(1.08, .94, p[1])) * .55), ("coat_r_1", float(xf.sm(1.08, .94, p[1])) * .45))
    pg = np.array([[[-.014, 1.09, .110], [.044, 1.09, .106]], [[-.014, .92, .150], [.056, .92, .146]], [[-.014, .74, .178], [.066, .74, .174]], [[-.010, .60, .194], [.070, .575, .190]]])
    S.sheet(pg, mix(NAVY, P.SHADOW, .25), .008, ref=(0, .8, 0), w=pw)
    for q in (([-.012, 1.09, .118], [-.012, .92, .158], [-.012, .74, .186], [-.008, .605, .202]),):
        for a, b in zip(q[:-1], q[1:]):
            a, b = np.array(a), np.array(b)
            S.prism([a, a + [.015, 0, -.001], b + [.015, 0, -.001], b], (0, 0, 1), .004, FUR_D, pw)
    S.prism([[-.010, .620, .200], [.070, .595, .196], [.070, .575, .198], [-.010, .60, .202]], (0, 0, 1), .004, FUR_D, pw)
    sg = np.array([[[-.052, 1.09, .108], [-.016, 1.09, .112]], [[-.066, .92, .145], [-.018, .92, .150]], [[-.076, .765, .170], [-.022, .765, .176]]])
    S.sheet(sg, IVORY_D, .007, ref=(0, .8, 0), w=pw)
    sg = np.array([[[.020, 1.085, .118], [.052, 1.09, .114]], [[.060, .98, .146], [.095, 1.0, .136]], [[.098, .895, .158], [.112, .925, .148]]])
    S.sheet(sg, FUR_D, .007, ref=(0, .8, 0), w=pw)
    strap(S, TC, [(a, 1.11) for a in range(0, 360, 30)], .044, .009, LEA, .003, closed=True)
    buckle(S, TC, 6, 1.11, .064, FUR, {"hips": .5, "spine": .5}, .024)
    S.add(T); S.add(K)
    # cape: short, split at the front, trimmed; the back hangs on the scarf chain
    cg = np.zeros((5, 15, 3))
    ph = [16, 36, 58, 80, 102, 124, 146, 166, 194, 214, 236, 258, 280, 302, 324]
    ph = [18, 40, 62, 84, 106, 128, 152, 180, 208, 232, 254, 276, 298, 320, 342]
    cy = polar([(18, 1.20), (40, 1.165), (84, 1.12), (128, 1.15), (180, 1.19), (232, 1.15), (276, 1.12), (320, 1.165), (342, 1.20)])
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (t, rx, rz) in enumerate(((None, .070, .066), (1.395, .150, .112), (1.32, .200, .142), (.16, .232, .172), (0, .240, .180))):
            y = 1.445 if t is None else (t if t > 1 else cy(a) + t * .16)
            f = .006 * (1 if j % 2 else -1) * min(i, 3)
            cg[i, j] = [math.sin(r) * (rx + f), y, math.cos(r) * (rz + f) - .010]
    C = Sculpt()
    cw = cape_w(rig, 1.37, .62)
    C.sheet(cg, lambda i, j: FUR_D if i == 3 else NAVY, .010, inner=dk(NAVY, .45), w=cw)
    S.add(C)
    CC = Cast(C)
    # crossed straps over the cape at the back, one across the front
    strap(S, CC, [(-124, 1.405), (-133, 1.375), (-144, 1.34), (-157, 1.30), (-170, 1.26), (178, 1.22)], .030, .008, LEA_L, .007)
    strap(S, CC, [(124, 1.405), (133, 1.375), (144, 1.34), (157, 1.30), (170, 1.26), (-178, 1.22)], .030, .008, LEA, .004)
    strap(S, TC, [(170, 1.205), (150, 1.15), (138, 1.115)], .030, .008, LEA_L, .012)
    strap(S, TC, [(-170, 1.205), (-150, 1.15), (-138, 1.115)], .030, .008, LEA, .012)
    strap(S, TC, [(50, 1.37), (34, 1.32), (12, 1.255), (-16, 1.19), (-42, 1.13)], .032, .008, LEA_L, .008)
    # collar tab
    S.prism([[.030, 1.36, .112], [.085, 1.40, .100], [.098, 1.29, .128], [.064, 1.315, .132]], (0, 0, 1), .010, FUR, {"chest": 1.0})
    stroke(S, TC, [(-.03, .05), (-.05, .015), (-.02, -.01)], .014, FUR_D, 0, 1.33, lift=.004)
    stroke(S, TC, [(-.01, .02), (.03, -.10)], .016, FUR_D, 0, 1.29, lift=.004)
    satchel(S, KC, -52, .985, (.115, .125, .060), LEA_L * .9, {"hips": .8, "coat_r_1": .2}, .006, 4)
    satchel(S, KC, 150, 1.005, (.130, .125, .060), LEA_L * .9, {"hips": .8, "coat_b_1": .2}, .006, -3)
    legs(S, rig, [(.95, .088, .088, .096), (.78, .086, .090, .094), (.62, .080, .088, .084), (.48, .074, .082, .076), (.34, .072, .074, .078), (.27, .060, .062, .066)], lin("#3B3745"), 8, 8, .004, (.80, 1.06, .112, .094, .10), under=KC)
    boots(S, rig, [(.27, .052, .054, .060), (.18, .046, .050, .054), (.12, .045, .050, .052), (.08, .045, .052, .053)], lin("#4C4553"), wid=.050, hi=.088, cap=BOOT)
    leg_ring(S, rig, .285, .205, .062, .068, FUR_D, 6, 0, 5)
    leg_ring(S, rig, .135, .112, .051, .053, LEA, 8)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.030, .030, .040), (.010, .050, .058), (.07, .058, .066), (.16, .062, .068), (.24, .070, .078), (.32, .076, .084), (.365, .060, .064)], NAVY, 8, None, None, 7, .005)
            m.shell([oval(-y, a, a * 1.06, a * 1.06, 6) for y, a in ((.348, .050), (.346, .066), (.405, .070), (.412, .046))], [FUR, FUR, dk(FUR, .4)], arm_w(rig))
            m.shell([oval(-y, r, r * 1.05, r * 1.05, 6, ph=.5) for y, r in ((.38, .036), (.43, .032), (.47, .027))], GLOVE, arm_w(rig))
            hand(m, rig, 1.10, GLOVE)
        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", .45), ("neck", .55))
    S.torus((0, 1.435, -.006), .088, .084, lambda j: .034 + .004 * (j % 2), NAVY, 9, 5, xf.rx(7), nk, 1.15, 8, .004)
    S.torus((0, 1.485, .000), .084, .082, lambda j: .024 + .004 * ((j + 1) % 2), lt(NAVY, .06), 9, 5, xf.rx(-5) @ xf.rz(4), nk, 1.5, 9, .004)
    hd, o, H = head(S, rig, lin("#E9B493"), lin("#D98766"), INK, H=.232, ear=.50, earup=8, brow_t=1.2, frown=.5, wide=.97, jaw=1.03)
    # dark hair under the hat
    for a in range(70, 300, 26):
        r = math.radians(a)
        s, c = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .34, .70, c * .42), (s * .40, .42, c * .50), (s * .42, .05 + .08 * ((a // 26) % 2), c * .56)], (.24, .26, 0), (.05, .07, 0), (s, .1, c), INK if a % 52 else lt(INK, .08))
    for x1, y1, z in ((-.24, .60, .44), (.05, .66, .47), (.25, .54, .43), (-.36, .30, .30), (.37, .22, .28), (.40, .05, .16), (-.40, .10, .16)):
        lock(S, o, H, [(x1 * .8, .84, z * .86), (x1, .70, z * 1.03), (x1 * 1.05, y1, z)], (.18, .18, 0), (.04, .05, 0), (x1, .2, .9), INK)
    beanie(S, o, H, FUR)
    st = dict(port=dict(x=-.20, y=-.40, z=.46, yaw=52, pitch=36, roll=-10), tempo=1.15, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .06}, idle={"h.x": -.055, "h.roll": -3, "spine.roll": 2, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .11},
              gait=dict(walk=dict(arm=(0, 24), roll=3, bob=.022, clean=1, lean=3), run=dict(arm=(4, 38), lean=8, clean=6), sprint=dict(lean=14)), cy0=0)
    return rig, S, st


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
