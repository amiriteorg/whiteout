"""Suspects and hostiles. Same rig and clothes kit as the players, different builds."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .players import dims, line, tail, lock, scalp, hood, beanie

GREY, GREY_D = lin("#B7B9C4"), lin("#8C90A2")
SLATE = lin("#3F4656")
MOSS, MOSS_D = lin("#5A6350"), lin("#3F4839")
SHAWL = lin("#6B4460")
SMOCK = lin("#B5A894")
APRON, WOOL = lin("#8A5A43"), lin("#6E6A72")
CLOAK, CLOAK_D = lin("#2C2F42"), lin("#1E2030")
ICE, ICE_D = lin("#A8CBE7"), lin("#6F9CC4")
WOLF, WOLF_D = lin("#A39C9B"), lin("#77727A")


def frame(rig, S, wb, wc, ws, dep, col, belt, hem, rhem, phis, legcol, bootcol, sleevecol=None, folds=.010, hemcol=None, beltcol=LEA_D, beltw=.042, cuffs=None, glove=GLOVE, gl_s=1.0, mitt=False,
          puff=1.0, boot_w=.048, boot_h=.24, leg=1.0, zh=1.0, split=True, collar=None, skin=None, rows=5, trimband=.18):
    """Dressed body: wb/wc/ws half widths at belt, chest and shoulders; dep depth ratio."""
    d = rig.d
    gw = garment_w(rig, belt - .02, .4, split=split)
    ch, sh, nk = d["chest"], d["shy"], d["neck"]
    T = Sculpt()
    torso(T, [(belt - .05, wb * 1.03, wb * dep, wb * dep, 0), (belt, wb, wb * dep * .98, wb * dep * .98, 0), (belt + .06, (wb + wc) / 2, (wb + wc) / 2 * dep, (wb + wc) / 2 * dep, 0), (ch, wc, wc * dep * .95, wc * dep, -.004), (sh - .01, ws, wc * dep * .80, wc * dep * .92, -.008),
              (sh + .05, ws * .70, wc * dep * .60, wc * dep * .72, -.01), (nk + .035, .062, .056, .062, -.01)], col, gw, 12, 5)
    K = Sculpt()
    closed = abs((phis[-1] - phis[0]) - 360) > 1 and len(phis) > 12 and not split
    g = skirt(belt + .005, wb * 1.03, hem, rhem, phis, rows, folds, 11, ztop=dep, zhem=zh)
    if hemcol is not None:
        for j in range(len(phis)):
            a, b = g[-3, j].copy(), g[-1, j].copy()
            g[-2, j] = b + (a - b) * trimband
    K.sheet(g, (lambda i, j: hemcol if i == rows - 2 else col) if hemcol is not None else col, .010, inner=dk(col, .45), closed=not split, w=gw)
    KC, TC = Cast(K), Cast(T)
    if beltw:
        strap(S, TC, [(a, belt) for a in range(0, 360, 30)], beltw, .009, beltcol, .003, closed=True)
    hy = rig.hipy
    kn = d["ankle"] + d["shin"]
    a = d["ankle"]
    r = .085 * leg
    legs(S, rig, [(hy + .05, r * 1.04, r, r * 1.1), (hy - (hy - kn) * .45, r, r * 1.02, r * 1.06), (kn + .02, r * .88, r * .98, r * .88), (kn - .08, r * .78, r * .80, r * .86), (a + boot_h - .03, r * .62, r * .64, r * .7)], legcol, 8, 8, .004, (hy - .09, belt, max(d["hipx"] + r * .55, wb * .92), wb * dep * .9, wb * dep * .95), under=KC)
    boots(S, rig, [(a + boot_h - .02, boot_w * 1.06, boot_w * 1.1, boot_w * 1.22), (a + boot_h * .45, boot_w * .95, boot_w * 1.0, boot_w * 1.12), (a + .01, boot_w * .92, boot_w * 1.04, boot_w * 1.08)], bootcol, wid=boot_w, hi=a * 1.08)
    sc = sleevecol if sleevecol is not None else col
    L = d["uarm"] + d["farm"]
    for k in "lr":
        def arm(m):
            u = d["uarm"]
            p = puff
            sleeve(m, rig, [(-.030, .032 * p, .040 * p), (.008, .050 * p, .058 * p), (.07, .056 * p, .064 * p), (u * .8, .058 * p, .064 * p), (u + .04, .062 * p, .070 * p), (L * .82, .062 * p, .070 * p), (L * .92, .052 * p, .058 * p)], sc, 8, None, None, 7, .004)
            if cuffs is not None:
                q = .058 * p
                m.shell([oval(-y, a_, a_ * 1.06, a_ * 1.06, 7) for y, a_ in ((L * .86, q * .8), (L * .855, q * 1.08), (L * .97, q * 1.14), (L * .985, q * .75))], [cuffs, cuffs, dk(cuffs, .4)], arm_w(rig))
            m.shell([oval(-y, r_, r_ * 1.05, r_ * 1.05, 6, ph=.5) for y, r_ in ((L * .80, .036 * gl_s), (L * .92, .031 * gl_s), (L + .003, .026 * gl_s))], glove if skin is None else skin, arm_w(rig))
            hand(m, rig, gl_s, glove if skin is None else skin, None, mitt)
        S.add(arm_part(rig, k, arm))
    return T, K, TC, KC, gw


def back_scarf(rig_y, z=-.12, l=.3):
    return [(0, rig_y, z), (0, rig_y - l * .27, z - .03), (0, rig_y - l * .5, z - .045), (0, rig_y - l * .75, z - .055), (0, rig_y - l, z - .06)]


NK = lambda p: nw(("chest", .5), ("neck", .5))


def mira():
    d = dims(.078, .36, .39, .076, .92, 1.07, 1.30, 1.37, .135, 1.24, .225, .205, 11, (-.060, .072, .145, .018), (0, 1.17, -.11), back_scarf(1.24), 1.02, .22, .24, .12,
             hair_1=(0, 1.44, -.125), hair_2=(0, 1.22, -.155), hair_tip=(0, .98, -.165), hair_sim=dict(k=34.0, k2=16.0, damp=3.0, grav=9.8, drag=.9, flut=.3))
    rig = Human(d)
    S = Sculpt()
    T, K, TC, KC, gw = frame(rig, S, .096, .122, .134, .80, GREY, 1.02, polar([(0, .25), (90, .23), (180, .235), (270, .23)]), polar([(0, .20), (90, .245), (180, .25), (270, .245)]), [10, 34, 60, 86, 112, 138, 160, 180, 200, 222, 248, 274, 300, 326, 350], lin("#3E4050"), lin("#3A3942"),
                              hemcol=GREY_D, cuffs=GREY_D, glove=lin("#33343F"), beltcol=lin("#4A4650"))
    buckle(S, TC, 0, 1.02, .046, BRASS, {"hips": .5, "spine": .5}, .018)
    # severe double row of buttons and a high collar
    for s in (-1, 1):
        for y in (1.20, 1.145, 1.09):
            p, n, w = TC.ring(s * 24, y, .004)
            S.block(p, (.018, .018, .012), BRASS, w=w)
        strap(S, TC, line((s * 6, 1.255), (s * 8, 1.045), 5), .014, .004, GREY_D, .003)
    S.torus((0, 1.315, -.004), .062, .060, .021, lt(GREY, .1), 9, 4, xf.rx(6), NK, 2.0, 4, .002)
    cg = np.array([[[math.sin(math.radians(a)) * r, y, math.cos(math.radians(a)) * r * z - .008] for a in range(0, 360, 30)] for y, r, z in ((1.30, .066, .95), (1.265, .130, .78), (1.215, .160, .74))])
    S.sheet(cg, GREY_D, .008, closed=True, w=cape_w(rig, 1.25, .5))
    # radio case on the hip
    satchel(S, KC, 62, .93, (.085, .115, .045), lin("#4A5064"), {"hips": .85, "coat_l_1": .15}, .005, 0, BRASS)
    S.add(T); S.add(K)
    hd, o, H = head(S, rig, SKIN_PALE, lin("#D39A88"), lin("#4A4550"), H=.226, ear=.40, earup=16, frown=1.0, mouth=-.6, wide=.95, brow_t=.8)
    c = lin("#6E6C78")
    scalp(S, o, H, c, .90, .20, 1.07, side=.60)
    for a in range(-150, 181, 30):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .06, 1.07, .02 + k * .06), (s * .30, .98, k * .33), (s * .36, .74, k * .28 - .22), (s * .08, .52, -.50)], (.12, .22, .20, 0), (.02, .04, .045, 0), (s, .8, k), c if (a // 30) % 2 else lt(c, .1))
    ys = [1.44, 1.22, .98]
    bw = lambda p: nw(("head", float(xf.sm(1.40, 1.46, p[1])) * .6), ("hair_1", 1 - float(xf.sm(1.28, 1.16, p[1]))), ("hair_2", float(xf.sm(1.28, 1.16, p[1]))))
    for i in range(9):        # braid: alternating wedges
        y = 1.455 - i * .049
        z = float(np.interp(y, [1.0, 1.22, 1.46], [-.170, -.160, -.128]))
        x = .012 * (1 if i % 2 else -1)
        w_ = .034 - i * .0014
        S.clump([[x * 1.6, y + .034, z], [x * .4, y, z - .012], [-x * 1.2, y - .036, z]], [w_ * 1.1, w_ * 1.7, w_ * .5], [.012, .024, .008], (0, 0, -1), c if i % 2 else lt(c, .12), bw, tip=False)
    S.block((0, 1.013, -.170), (.026, .030, .026), EMBER, w={"hair_2": 1.0})
    S.clump([[0, 1.0, -.170], [0, .965, -.174], [0, .93, -.172]], [.03, .036, 0], [.012, .014, 0], (0, 0, -1), c, {"hair_2": 1.0})
    # headset
    hw = {"head": 1.0}
    dkm = lin("#363844")
    arc = [o + np.array([math.cos(a) * .405, .52 + math.sin(a) * .60, -.02]) * H for a in np.linspace(0, math.pi, 9)]
    S.pole(arc, [(.012, .006)] * 9, dkm, 4, hw, up=(0, 0, 1))
    for s in (1, -1):
        S.block(o + np.array([s * .385, .50, -.01]) * H, (.024, .062, .056), dkm, None, .008, w=hw)
        S.block(o + np.array([s * .44, .50, -.01]) * H, (.010, .036, .032), EMBER if s > 0 else BRASS, w=hw)
    S.pole([o + np.array([.40, .42, .04]) * H, o + np.array([.36, .22, .30]) * H, o + np.array([.16, .13, .46]) * H], [.0045] * 3, dkm, 4, hw)
    S.block(o + np.array([.15, .13, .47]) * H, (.022, .014, .014), dkm, w=hw)
    st = dict(tempo=1.08, stance={"aB.abd": 6, "fB.x": .02, "chest.pitch": -2}, idle={"h.x": -.03, "h.roll": -2, "spine.roll": 1.5, "chest.roll": 1, "fL.x": .05, "fL.z": .05, "chest.pitch": -3, "aL.ik": 1, "aR.ik": 1, "hL.x": -.26, "hL.y": -.62, "hL.z": .50, "hR.x": -.30, "hR.y": -.68, "hR.z": .48,
                                                                                                              "hB.pitch": 42, "hB.yaw": 66, "aB.pout": .8})
    return rig, S, st


def ivar():
    d = dims(.092, .345, .375, .108, .92, 1.09, 1.36, 1.435, .20, 1.285, .24, .22, 17, (-.072, .090, .165, .022), (0, 1.22, -.17), back_scarf(1.27, -.17), 1.02, .50, .30, .17)
    rig = Human(d)
    S = Sculpt()
    T, K, TC, KC, gw = frame(rig, S, .158, .196, .205, .78, MOSS, 1.02, polar([(0, .60), (90, .54), (180, .53), (270, .54)]), polar([(0, .20), (90, .285), (180, .255), (270, .285)]), [8, 32, 58, 84, 110, 134, 158, 180, 202, 226, 250, 276, 302, 328, 352], lin("#4B4039"), LEA_D,
                              hemcol=WOLF_D, cuffs=WOLF, puff=1.32, gl_s=1.2, boot_w=.066, boot_h=.30, leg=1.32, beltcol=LEA, beltw=.055, glove=LEA)
    buckle(S, TC, 6, 1.02, .070, BRASS, {"hips": .5, "spine": .5}, .022)
    leg_ring(S, rig, .395, .315, .080, .088, WOLF, 7, .028, 3)
    # rope over the shoulder and a coil at the hip
    rope = lin("#C0A277")
    for k, off in ((0, 0), (1, .030)):
        strap(S, TC, [(50, 1.33 - off), (38, 1.27 - off), (18, 1.20 - off), (-8, 1.13 - off), (-34, 1.075 - off), (-60, 1.05 - off)], .024, .016, rope if k else lt(rope, .12), .004)
        strap(S, TC, [(130, 1.33 - off), (146, 1.27 - off), (166, 1.20 - off), (-170, 1.13 - off), (-140, 1.075 - off), (-110, 1.05 - off)], .024, .016, rope if k else lt(rope, .12), .004)
    p, n, w = KC.ring(-88, .90)
    for i, r in enumerate((.095, .078, .060)):
        S.torus(p + np.array([-.024 - .010 * (i % 2), -.02, 0]), r, r, .0125, rope if i % 2 else lt(rope, .1), 10, 4, xf.rz(90 + 6), {"hips": .7, "coat_r_1": .3})
    S.block(p + np.array([-.03, .055, 0]), (.045, .05, .032), LEA_D, w={"hips": .7, "coat_r_1": .3})
    satchel(S, KC, 140, .95, (.13, .11, .06), LEA, {"hips": .8, "coat_b_1": .2}, .004)
    # ice axe on the back
    pw = {"chest": .8, "spine": .2}
    S.pole([(.13, .98, -.205), (-.11, 1.40, -.225)], [.013, .012], WOLF_D, 5, pw)
    S.clump([[-.02, 1.45, -.226], [-.11, 1.405, -.228], [-.215, 1.30, -.222]], [.018, .030, 0], [.010, .012, 0], (0, 0, -1), lin("#8F98A8"), pw)
    S.add(T); S.add(K)
    fur_collar(S, [(1.425, .115, .105, .115, 0), (1.37, .185, .150, .165, .04), (1.30, .245, .180, .205, .07)], WOLF, cape_w(rig, 1.33, .5), 20, 14, .036)
    hd, o, H = head(S, rig, lin("#DDA684"), lin("#C9745A"), lin("#8C8078"), H=.240, ear=.34, earup=8, old=True, brow_t=1.9, frown=.6, wide=1.06, jaw=1.15)
    c, c2 = lin("#A79B90"), lin("#857A74")
    scalp(S, o, H, c, .92, .20, 1.08, side=.58)
    for a in range(75, 300, 25):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .30, .95, k * .38), (s * .40, .60, k * .50), (s * .43, .16, k * .54), (s * .46, -.08, k * .58)], (.18, .30, .28, 0), (.03, .07, .06, 0), (s, .2, k), c if (a // 25) % 2 else c2)
    # the beard
    for x, l, z, wd, cc in ((0, .62, .50, .26, c), (.13, .54, .47, .22, c2), (-.13, .56, .47, .22, c), (.24, .40, .36, .22, c), (-.24, .42, .36, .22, c2), (.33, .26, .16, .20, c2), (-.33, .26, .16, .20, c)):
        lock(S, o, H, [(x * .9, .26 + abs(x) * .4, z * .82), (x * 1.05, .10, z + .02), (x * .95, .16 - l * .6, z + .01), (x * .7, .12 - l, z - .06)], (.12, wd, wd * .95, 0), (.03, .09, .08, 0), (x, .1, 1), cc)
    for s in (1, -1):
        lock(S, o, H, [(s * .01, .285, .47), (s * .12, .26, .47), (s * .24, .13, .42)], (.07, .11, 0), (.03, .045, 0), (0, .3, 1), lt(c, .15))
    st = dict(tempo=1.08, heavy=.7, leg_r=.05, stance={"aB.abd": 15, "fB.x": .07}, idle={"aL.abd": 18, "aR.ik": 1, "hR.x": .06, "hR.y": -.74, "hR.z": .12, "hR.yaw": 40, "hR.pitch": 20, "aR.pout": 1.2, "aR.pdown": .2, "aR.pback": .6, "chest.pitch": -1})
    return rig, S, st


def runa():
    d = dims(.075, .305, .33, .080, .82, .955, 1.15, 1.215, .130, 1.095, .20, .185, 14, (-.058, .070, .135, .020), (0, 1.03, -.12), [(.02, 1.10, -.125), (.03, 1.0, -.17), (.035, .92, -.19), (.04, .84, -.20), (.045, .76, -.205)], .92, .50, .22, .13,
             scarf_sim=dict(k=110.0, k2=60.0, damp=52.0, grav=9.8, drag=1.2, flut=.3))
    rig = Human(d)
    S = Sculpt()
    T, K, TC, KC, gw = frame(rig, S, .110, .134, .134, .84, SMOCK, .92, polar([(0, .58), (90, .55), (180, .54), (270, .55)]), polar([(0, .165), (90, .205), (180, .195), (270, .205)]), [p + (5 if (p // 24) % 2 else 0) for p in range(0, 360, 24)], lin("#5B5148"), BOOT, split=False, folds=.013,
                              hemcol=SHAWL, cuffs=None, skin=lin("#D9A481"), beltcol=SHAWL, beltw=.040, leg=1.0, trimband=.22)
    # shawl: a deep triangle at the back, crossed ends in front
    ph = list(range(0, 360, 24))
    yf = polar([(0, 1.02), (40, .985), (90, .93), (135, .84), (180, .74), (225, .84), (270, .93), (320, .985)])
    g = np.array([[[math.sin(math.radians(a)) * r, (yf(a) if y is None else max(y, yf(a) + .02)), math.cos(math.radians(a)) * r * z - .01] for a in ph] for y, r, z in ((1.175, .060, .95), (1.135, .125, .80), (1.07, .170, .76), (.95, .185, .84), (None, .195, .92))])
    for j in range(len(ph)):
        g[1:, j] += xf.unit(g[2, j] * [1, 0, 1]) * (.007 * (1 if j % 2 else -1))
    C = Sculpt()
    C.sheet(g, lambda i, j: lt(SHAWL, .22) if i == 3 else SHAWL, .010, closed=True, w=cape_w(rig, 1.11, .55, tail=(.98, .86)), inner=dk(SHAWL, .4))
    S.add(C)
    CC = Cast(C)
    p, n, w = CC.front(0, 1.05, .004)
    S.block(p + [0, 0, .006], (.034, .034, .012), BRASS, xf.rz(45), w=w)
    S.torus((0, 1.170, -.002), .070, .066, .026, lt(SHAWL, .06), 9, 5, xf.rx(6), NK, 1.0, 5, .003)
    strap(S, TC, [(36, 1.02), (14, .98), (-14, .945), (-40, .93)], .026, .007, LEA, .012)
    satchel(S, KC, -66, .80, (.135, .135, .065), LEA_L, {"hips": .8, "coat_r_1": .2}, .006, 3)
    m, M = KC.ring(-66, .80)[0], None
    # sprigs and a bottle
    for x, h_, cc in ((-.03, .07, lin("#7D8B5E")), (.0, .09, lin("#94A06C")), (.03, .06, lin("#B6A25A"))):
        b = m + np.array([-.045, .055, x])
        S.clump([b, b + [-.006, h_ * .6, x * .3], b + [-.012, h_, x * .7]], [.018, .024, 0], [.008, .010, 0], (-1, 0, 0), cc, {"hips": .8, "coat_r_1": .2})
    S.pole([KC.ring(42, .885)[0] + [.012, 0, .012], KC.ring(42, .885)[0] + [.012, -.055, .014], KC.ring(42, .885)[0] + [.012, -.075, .014]], [.010, .020, .014], lin("#7FA7A8"), 6, {"hips": 1.0})
    S.add(T); S.add(K)
    hd, o, H = head(S, rig, lin("#D9A481"), lin("#C9745A"), lin("#6A4A3A"), H=.228, ear=.38, earup=10, mouth=.6, wide=1.0, old=True)
    c, c2 = lin("#8E5F43"), lin("#74493A")
    scalp(S, o, H, c, .88, .22, 1.09, side=.58)
    for a in range(-160, 181, 32):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .06, 1.09, .06), (s * .33, 1.0, k * .34), (s * .40, .74, k * .36 - .16), (s * .12, .56, -.50)], (.14, .28, .25, 0), (.03, .06, .06, 0), (s, .8, k), c if (a // 32) % 2 else c2)
    S.blob(o + np.array([0, .70, -.62]) * H, np.array([.21, .20, .17]) * H, c, 7, 4, {"head": .5, "hair_1": .5}, smooth=False)
    S.pole([o + np.array([-.26, .82, -.62]) * H, o + np.array([.26, .60, -.64]) * H], [.005, .004], BRASS, 4, {"head": .5, "hair_1": .5})
    for x1, y1, z in ((.30, .56, .38), (-.28, .60, .40), (.39, .20, .22), (-.39, .24, .22)):
        lock(S, o, H, [(x1 * .2, 1.06, .2), (x1 * .8, .92, z), (x1 * 1.02, .6 + y1 * .2, z), (x1 * 1.04, y1, z * .95)], (.12, .20, .15, 0), (.03, .05, .05, 0), (x1, .5, .9), c)
    st = dict(tempo=1.0, stance={"aB.abd": 11}, idle={"aL.ik": 1, "hL.x": -.50, "hL.y": -.66, "hL.z": .40, "hL.pitch": 44, "hL.yaw": 60, "head.roll": -5})
    return rig, S, st


def soren():
    d = dims(.080, .275, .30, .112, .78, .95, 1.19, 1.255, .185, 1.115, .20, .185, 22, (-.066, .078, .148, .020), (0, 1.06, -.22), back_scarf(1.10, -.22), .88, .42, .30, .22)
    rig = Human(d)
    S = Sculpt()
    T, K, TC, KC, gw = frame(rig, S, .215, .205, .180, .98, WOOL, .88, polar([(0, .46), (90, .45), (180, .44), (270, .45)]), polar([(0, .255), (90, .285), (180, .275), (270, .285)]), [p + (5 if (p // 24) % 2 else 0) for p in range(0, 360, 24)], lin("#4A4550"), LEA_D, split=False,
                              hemcol=dk(WOOL, .25), cuffs=lin("#C9BBA8"), puff=1.22, gl_s=1.08, boot_w=.058, boot_h=.20, leg=1.22, beltcol=LEA_D, beltw=.044, skin=lin("#E8B093"))
    # apron: bib and skirt panel, straps crossed at the back
    ag = np.array([[[x * .115 * (.8 + .2 * min(i, 1)), y, 0] for x in (-1, -.4, .4, 1)] for i, y in enumerate((1.09, 1.0, .90))])
    for i in range(3):
        for j in range(4):
            ag[i, j] = TC.front(ag[i, j][0], ag[i, j][1], .012)[0]
    S.sheet(ag, APRON, .008, ref=(0, .95, 0), w=torso_w(rig), top=True)
    ph = [-52, -34, -16, 0, 16, 34, 52]
    ag = np.array([[KC.ring(p, y, .019)[0] for p in ph] for y in (.875, .78, .66, .54, .49)])
    S.sheet(ag, lambda i, j: lt(APRON, .15) if i == 3 else APRON, .008, ref=(0, .7, 0), w=gw)
    S.sheet(np.array([[KC.ring(p, y, .031)[0] for p in (-24, 0, 24)] for y in (.76, .70, .64)]), dk(APRON, .12), .006, ref=(0, .7, 0), w=gw, top=True)
    for a, b in (((36, 1.09), (150, .93)), ((-36, 1.09), (-150, .93))):
        s = 1 if a[0] > 0 else -1
        strap(S, TC, [(s * 34, 1.08), (s * 44, 1.13), (s * 90, 1.15), (s * 140, 1.12), (s * 165, 1.04), (-s * 172, .96), (-s * 160, .90)], .030, .008, dk(APRON, .1), .015)
    # ledger under the belt, pencil behind the ear, keys
    p, n, w = KC.ring(64, .83)
    M = xf.ry(64) @ xf.rz(-10)
    S.block(p + M @ [0, 0, .022], (.12, .155, .036), lin("#7C3B34"), M, w={"hips": .8, "coat_l_1": .2})
    S.block(p + M @ [.004, 0, .022], (.120, .142, .026), lin("#E3D8C6"), M, w={"hips": .8, "coat_l_1": .2})
    S.block(p + M @ [0, 0, .044], (.05, .05, .006), BRASS, M, w={"hips": .8, "coat_l_1": .2})
    p, n, w = KC.ring(-70, .85)
    S.torus(p + [-.014, -.03, 0], .026, .026, .004, BRASS, 8, 4, xf.rz(90), {"hips": .7, "coat_r_1": .3})
    for i, z in enumerate((-.014, .002, .016)):
        S.block(p + [-.016, -.085 - .008 * (i % 2), z], (.006, .06, .012), BRASS, xf.rx((i - 1) * 14), w={"hips": .7, "coat_r_1": .3})
    S.add(T); S.add(K)
    S.torus((0, 1.215, -.004), .092, .090, lambda j: .034 + .004 * (j % 2), lin("#C9BBA8"), 9, 5, xf.rx(8), NK, .9, 5, .003)
    hd, o, H = head(S, rig, lin("#E8B093"), lin("#D3755D"), lin("#74665E"), H=.236, ear=.30, earup=6, wide=1.16, jaw=1.26, old=True, mouth=.2, brow_t=1.3)
    c = lin("#8B7C72")
    for a in list(range(78, 283, 22)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .40, .74, k * .46), (s * .455, .48, k * .53), (s * .46, .14, k * .53)], (.24, .28, 0), (.04, .07, 0), (s, .1, k), c if (a // 22) % 2 else lt(c, .12))
    for s in (1, -1):    # moustache and side whiskers
        lock(S, o, H, [(s * .01, .285, .475), (s * .13, .27, .47), (s * .27, .30, .40)], (.07, .12, 0), (.03, .05, 0), (0, .2, 1), lt(c, .1))
        lock(S, o, H, [(s * .39, .55, .12), (s * .40, .34, .18), (s * .32, .12, .26)], (.12, .18, 0), (.03, .05, 0), (s, 0, .5), c)
        # spectacles
        S.torus(o + np.array([s * .155, .495, .455]) * H, .030, .026, .0034, BRASS, 8, 4, xf.rx(90), {"head": 1.0})
        S.pole([o + np.array([s * .28, .50, .43]) * H, o + np.array([s * .42, .52, .02]) * H], [.003, .003], BRASS, 4, {"head": 1.0})
    S.pole([o + np.array([-.04, .50, .475]) * H, o + np.array([.04, .50, .475]) * H], [.003, .003], BRASS, 4, {"head": 1.0})
    S.pole([o + np.array([-.43, .60, .12]) * H, o + np.array([-.45, .56, -.30]) * H], [.005, .004], lin("#C79A45"), 5, {"head": 1.0})
    n = 10
    rg = lambda y, a, zf, zb: oval(y * H, a * H, zf * H, zb * H, n) + o      # quartermaster's round cap
    S.shell([rg(.80, .40, .42, .49), rg(.80, .445, .46, .535), rg(.90, .445, .46, .535), rg(.91, .40, .41, .49)], [LEA_D, dk(APRON, .2), LEA_D], {"head": 1.0})
    S.shell([rg(.88, .41, .42, .50), rg(1.06, .40, .39, .48), rg(1.14, .24, .24, .30)], APRON, {"head": 1.0}, False, True)
    st = dict(tempo=.92, heavy=.8, leg_r=.04, stance={"aB.abd": 24, "chest.pitch": -4, "spine.pitch": -3, "fB.x": .06, "fB.yaw": 22}, idle={"aL.abd": 26, "aR.abd": 24, "chest.pitch": -4, "spine.pitch": -3, "h.x": -.04, "fB.yaw": 24},
              gait=dict(walk=dict(sway=.06, roll=6, clean=-2, lean=1, abd=24, track=.3), run=dict(abd=26, clean=2, lean=6, elbow=(66, 18)), sprint=dict(abd=26, clean=5, lean=11)))
    return rig, S, st


def aksel():
    d = dims(.080, .375, .41, .086, .97, 1.125, 1.365, 1.435, .152, 1.305, .235, .215, 13, (-.062, .078, .150, .020), (0, 1.23, -.14), back_scarf(1.29, -.14), 1.06, .42, .27, .135)
    rig = Human(d)
    S = Sculpt()
    GB, GBD = lin("#5F6E88"), lin("#465268")
    T, K, TC, KC, gw = frame(rig, S, .114, .148, .156, .80, GB, 1.06, polar([(0, .46), (90, .43), (180, .42), (270, .43)]), polar([(0, .20), (90, .265), (180, .25), (270, .265)]), [10, 34, 60, 86, 112, 138, 160, 178, 200, 222, 248, 274, 300, 326, 350], SLATE, BOOT_D,
                              hemcol=lin("#A9A7AE"), cuffs=lin("#C8C2C2"), glove=LEA_D, beltcol=LEA)
    buckle(S, TC, 0, 1.06, .056, BRASS, {"hips": .5, "spine": .5}, .020)
    strap(S, TC, [(-46, 1.31), (-32, 1.26), (-12, 1.20), (14, 1.14), (40, 1.09)], .032, .008, LEA, .005)
    strap(S, TC, [(-134, 1.31), (-148, 1.26), (-168, 1.20), (166, 1.14), (140, 1.09)], .032, .010, LEA, .016)
    # knife sheath on the right hip, buckle on the chest strap
    p, n, w = KC.ring(-78, .98)
    kw = {"hips": .8, "coat_r_1": .2}
    S.pole([p + [-.020, .06, 0], p + [-.026, -.05, .012], p + [-.030, -.15, .030]], [.019, .017, .008], LEA_D, 6, kw)
    S.pole([p + [-.020, .065, 0], p + [-.018, .135, -.012]], [.012, .014], lin("#8A6A4C"), 6, kw)
    S.block(p + np.array([-.020, .062, 0]), (.034, .012, .044), BRASS, None, .003, w=kw)
    buckle(S, TC, 14, 1.14, .040, BRASS, {"chest": .6, "spine": .4}, .020)
    satchel(S, KC, 118, .97, (.12, .12, .055), LEA, {"hips": .8, "coat_l_1": .2}, .004)
    mountain(S, KC, 180, .56, .22, lin("#B9B6BC"), .018)
    S.add(T); S.add(K)
    fur_collar(S, [(1.405, .105, .098, .105, 0), (1.35, .165, .125, .145, .025), (1.30, .195, .145, .170, .035)], lin("#C8C2C2"), cape_w(rig, 1.32, .4), 18, 15, .028)
    hd, o, H = head(S, rig, lin("#D3BDB6"), lin("#B79A98"), lin("#3A3640"), H=.232, ear=.46, earup=10, lids=1.6, wide=.98, jaw=1.05, white=False, eye=lin("#5B4A4C"), mouth=-.4)
    c = lin("#3A3640")
    scalp(S, o, H, c, .88, .18, 1.09, side=.52)
    for i, a in enumerate(range(70, 300, 23)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .30, .98, k * .36), (s * .41, .62, k * .52), (s * .44, .14 + .06 * (i % 2), k * .57)], (.20, .30, 0), (.03, .07, 0), (s, .3, k), c if i % 2 else lt(c, .1))
    for x1, y1, z in ((-.22, .62, .44), (.10, .68, .46), (.28, .56, .40), (-.36, .36, .30), (.38, .30, .26)):
        lock(S, o, H, [(.05, 1.07, .1), (x1 * .7, .96, z * .85), (x1, .74, z), (x1 * 1.04, y1, z)], (.12, .22, .16, 0), (.03, .05, .05, 0), (x1, .5, .9), c if x1 > 0 else lt(c, .08))
    for x, l, z in ((0, .20, .43), (.14, .16, .40), (-.14, .16, .40), (.26, .10, .28), (-.26, .10, .28)):
        lock(S, o, H, [(x, .16 + abs(x) * .5, z), (x * 1.02, .04, z + .01), (x * .9, .04 - l, z - .03)], (.12, .17, 0), (.03, .05, 0), (x, .1, 1), c)
    st = dict(tempo=1.12)
    return rig, S, st


def cloak(S, rig, ytop, yhem, r0, r1, phis, col, rows=8, tears=.05, gw=None, w_top=None, seed=3, zs=.80, trim=None):
    """Long cloak from the shoulders, ragged at the hem."""
    rg = rnd(seed)
    g = np.zeros((rows, len(phis), 3))
    for j, p in enumerate(phis):
        a = math.radians(p)
        t0 = rg.uniform(0, tears) * (1 if j % 2 else .2)
        for i in range(rows):
            t = i / (rows - 1)
            y = ytop + (yhem + t0 - ytop) * t
            r = r0 + (r1 - r0) * t ** .8 + .012 * t * (1 if j % 2 else -1)
            sh = 1 - math.exp(-i * 1.6)
            z = zs + (1 - zs) * t
            g[i, j] = [math.sin(a) * r * (.52 + .48 * sh), y - (.0 if i else 0), math.cos(a) * r * z * (.60 + .40 * sh) - .012]
    S.sheet(g, (lambda i, j: trim if i == rows - 2 else (col if (i + j) % 3 else lt(col, .05))) if trim is not None else (lambda i, j: col if (i + j) % 3 else lt(col, .05)), .012, inner=dk(col, .4), w=gw)


def void_face(S, o, H):
    """Nothing inside the hood: a dark hollow."""
    S.blob(o + np.array([0, .45, .02]) * H, np.array([.40, .56, .36]) * H, lin("#11131C"), 8, 5, {"head": 1.0}, smooth=False)


def sentinel():
    d = dims(.082, .385, .42, .088, 1.0, 1.16, 1.405, 1.475, .155, 1.335, .245, .225, 9, (-.062, .078, .150, .018), (0, 1.26, -.15), [(.085, 1.055, .125), (.09, .93, .165), (.095, .82, .185), (.10, .71, .20), (.105, .60, .21)], 1.09, .16, .30, .135,
             scarf_sim=dict(k=90.0, k2=45.0, damp=9.0, grav=9.8, drag=1.2, flut=.25))
    rig = Human(d)
    S = Sculpt()
    T, K, TC, KC, gw = frame(rig, S, .116, .146, .150, .80, CLOAK_D, 1.09, polar([(0, .20), (90, .18), (180, .18), (270, .18)]), polar([(0, .20), (90, .25), (180, .235), (270, .25)]), [p + (5 if (p // 24) % 2 else 0) for p in range(0, 360, 24)], CLOAK_D, lin("#23232E"), split=False,
                              glove=lin("#1C1D28"), beltcol=EMBER, beltw=.075, sleevecol=CLOAK)
    cw = cape_w(rig, 1.33, .30)
    def w(p):
        if p[1] > 1.08:
            t = float(xf.sm(1.08, 1.20, p[1]))
            return wmix(gw([p[0], max(p[1], 1.08), p[2]]), cw(p), t)
        return gw(p)
    cloak(S, rig, 1.425, .10, .225, .335, [62, 82, 100, 118, 136, 154, 172, 190, 208, 226, 244, 262, 280, 298], CLOAK, 9, .09, gw=w)
    # sash: across the chest, round the waist, one end hanging on the scarf chain
    strap(S, TC, [(-46, 1.34), (-34, 1.29), (-14, 1.22), (12, 1.15), (36, 1.10)], .060, .010, EMBER, .006)
    tail(S, d, (.070, .085, .075), EMBER, .010, w=gw, fringe=0, side=(1, 0, -.2), fold=.010, rows=8, col2=lin("#8E3A2B"))
    S.block((.085, 1.085, .118), (.06, .07, .035), lin("#8E3A2B"), None, .010, w={"hips": .6, "spine": .4})
    S.add(T); S.add(K)
    # mantle of overlapping plates
    ph = list(range(0, 360, 24))
    g = np.array([[[math.sin(math.radians(a)) * r, y - (.03 if (j % 2 and i == 2) else 0), math.cos(math.radians(a)) * r * z - .012] for j, a in enumerate(ph)] for i, (y, r, z) in enumerate(((1.445, .075, .95), (1.385, .175, .78), (1.27, .235, .78)))])
    S.sheet(g, dk(CLOAK, .12), .012, closed=True, w=cape_w(rig, 1.36, .55))
    o = rig.J["head"] + np.array([0, -.022, .012])
    H = .238
    void_face(S, o, H)
    hood(S, rig, o, H, CLOAK, dk(CLOAK, .18), 1.0, deep=.16, point=.20)
    S.torus((0, 1.44, -.004), .092, .090, .034, dk(CLOAK, .1), 9, 5, xf.rx(6), NK, 1.1, 5, .003)
    # two dull clasps and the bar that joins them hold the cloak shut
    for x in (.075, -.075):
        S.torus((x, 1.352, .158), .022, .022, .006, lin("#8E3A2B"), 7, 4, xf.rx(78), {"chest": 1.0})
    S.pole([(-.075, 1.352, .164), (0, 1.340, .172), (.075, 1.352, .164)], [.006, .008, .006], lin("#8E3A2B"), 5, {"chest": 1.0})
    st = dict(tempo=1.12, stance={"aB.abd": 5, "aB.elbow": 8, "fB.x": .0, "fB.yaw": 6, "head.pitch": 10, "aB.swing": 0}, idle={"h.x": 0, "h.y": -.008, "h.roll": 0, "h.yaw": 0, "spine.roll": 0, "chest.roll": 0, "chest.yaw": 0, "fL.x": .0, "fL.z": 0, "fL.yaw": 8, "fR.yaw": 8, "fR.x": 0, "fR.z": 0,
                                                                                                                 "aL.swing": 0, "aL.abd": 5, "aL.elbow": 8, "aR.swing": 0, "aR.abd": 5, "aR.elbow": 8, "head.yaw": 0, "head.roll": 0, "head.pitch": 12},
              gait=dict(walk=dict(arm=(0, 10), bob=.010, sway=.012, roll=1, elbow=(12, 6), cyaw=4, hyaw=5), run=dict(arm=(-18, 16), elbow=(24, 8), lean=18, clean=10, bob=-.04)), gaze=6,
              # no lunge under a floor-length skirt: it glides in and the blow comes from the shoulders
              override=[({"strike", "throw"}, {"fL.z": lambda P, t: P["foot_l.z"] * .45, "h.y": lambda P, t: P["hips.y"] * .42, "h.pitch": lambda P, t: P["hips.pitch"] * .45, "chest.pitch": lambda P, t: P["chest.pitch"] * 1.3}),
                        ({"windup"}, {"fL.z": lambda P, t: P["foot_l.z"] * .6})])
    return rig, S, st


def warden():
    d = dims(.095, .455, .495, .105, 1.17, 1.36, 1.655, 1.735, .205, 1.565, .295, .27, 11, (-.072, .092, .180, .022), (0, 1.48, -.18), [(-.01, 1.60, -.27), (-.01, 1.46, -.335), (-.01, 1.32, -.375), (-.01, 1.18, -.405), (-.01, 1.05, -.43)], 1.28, .16, .38, .17,
             scarf_sim=dict(k=20.0, k2=8.0, damp=1.5, grav=9.8, drag=2.6, flut=.8), grip=.090)
    rig = Human(d)
    S = Sculpt()
    MID = lin("#39405A")
    T, K, TC, KC, gw = frame(rig, S, .150, .195, .205, .80, MID, 1.28, polar([(0, .34), (90, .24), (180, .22), (270, .24)]), polar([(0, .24), (90, .32), (180, .30), (270, .32)]), [12, 34, 58, 82, 106, 130, 156, 180, 204, 230, 254, 278, 302, 326, 348], CLOAK_D, lin("#23232E"), folds=.014,
                              glove=lin("#23243A"), beltcol=LEA_D, beltw=.06, cuffs=WOLF_D, puff=1.25, gl_s=1.25, boot_w=.066, boot_h=.34, leg=1.25, hemcol=ICE_D, trimband=.10)
    cw = cape_w(rig, 1.56, .30)
    def w(p):
        if p[1] > 1.27:
            t = float(xf.sm(1.27, 1.40, p[1]))
            return wmix(gw([p[0], max(p[1], 1.27), p[2]]), cw(p), t)
        return gw(p)
    cloak(S, rig, 1.665, .12, .29, .42, [70, 90, 108, 126, 144, 162, 180, 198, 216, 234, 252, 270, 290], CLOAK, 9, .12, gw=w, seed=6)
    buckle(S, TC, 0, 1.28, .080, ICE, {"hips": .5, "spine": .5}, .022)
    S.add(T); S.add(K)
    fur_collar(S, [(1.715, .120, .110, .120, 0), (1.64, .215, .165, .190, .05), (1.55, .290, .205, .245, .09)], WOLF_D, cape_w(rig, 1.60, .55), 20, 16, .044)
    # icicle spikes along the shoulders
    for s in (1, -1):
        for x, l, a in ((.17, .13, 24), (.225, .10, 48)):
            b = np.array([s * x, 1.655 - (x - .17) * .9, -.03])
            t = np.array([s * math.sin(math.radians(a)), math.cos(math.radians(a)), -.15])
            S.clump([b, b + t * l * .5, b + t * l], [.040, .032, 0], [.018, .014, 0], (0, 0, 1), ICE if x < .2 else ICE_D, {"shoulder_l" if s > 0 else "shoulder_r": .6, "chest": .4})
    o = rig.J["head"] + np.array([0, -.022, .012])
    H = .262
    void_face(S, o, H)
    hood(S, rig, o, H, CLOAK, lin("#59607A"), 1.0, deep=.12, point=.06)
    # antler frame: a brow band with branching tines
    hw = {"head": 1.0}
    bone = lin("#B9A999")
    for s in (1, -1):
        q = lambda x, y, z: o + np.array([s * x, y, z]) * H
        S.pole([q(.30, 1.10, .34), q(.52, 1.34, .16), q(.80, 1.62, -.02), q(.92, 2.02, .02), q(.84, 2.40, .14)], [.022, .021, .018, .013, .004], bone, 5, hw)
        S.pole([q(.52, 1.34, .16), q(.62, 1.52, .42), q(.60, 1.78, .60)], [.017, .012, .003], bone, 5, hw)
        S.pole([q(.80, 1.62, -.02), q(1.12, 1.74, -.10), q(1.30, 2.00, -.06)], [.015, .011, .003], dk(bone, .1), 5, hw)
        S.pole([q(.92, 2.02, .02), q(1.10, 2.20, .06), q(1.16, 2.42, .12)], [.012, .008, .002], bone, 5, hw)
        S.pole([q(.20, 1.12, .44), q(.30, 1.10, .34), q(.58, .98, .06)], [.014, .017, .010], lin("#59607A"), 5, hw)
        # two cold points of light deep in the hood
        i0 = S.add_v([q(.10, .50, .50), q(.17, .52, .49), q(.16, .475, .49), q(.11, .465, .50)], hw)
        S.add_f([i0, i0 + 1, i0 + 2, i0 + 3] if s < 0 else [i0 + 3, i0 + 2, i0 + 1, i0], ICE, 0, .8)
    # ice lance, held across the palm (socket Y)
    m = Sculpt()
    m.pole([(0, -.62, 0), (0, .95, 0)], [.017, .015], lin("#5B4A48"), 6)
    for y, r in ((-.60, .024), (-.12, .021), (.12, .021), (.86, .030)):
        m.pole([(0, y - .03, 0), (0, y + .03, 0)], [r, r], lin("#7E8AA3"), 6)
    for a, l, wd in ((0, .62, .085), (90, .52, .070)):
        n_ = xf.ry(a) @ np.array([0, 0, 1.0])
        m.clump([[0, .86, 0], [0, 1.06, 0], [0, .86 + l, 0]], [.03, wd, 0], [.012, .020, 0], n_, ICE, col2=ICE_D)
        m.clump([[0, .86, 0], [0, 1.06, 0], [0, .86 + l, 0]], [.03, wd, 0], [.012, .020, 0], -n_, lt(ICE, .2), col2=ICE)
    for s in (1, -1):
        m.clump([[s * .015, .90, 0], [s * .075, .98, 0], [s * .11, 1.10, 0]], [.035, .030, 0], [.012, .010, 0], (0, 0, 1), ICE_D)
    m.clump([[0, -.62, 0], [0, -.70, 0], [0, -.80, 0]], [.03, .035, 0], [.014, .014, 0], (0, 0, 1), ICE)
    S.add(m, rig.R["hand_socket_r"], rig.J["hand_socket_r"], {"hand_socket_r": 1.0})
    carry = {"aR.ik": 0, "aR.swing": 22, "aR.abd": 22, "aR.elbow": 78, "aR.twist": -6, "aR.hdev": -4, "aR.hflex": 0, "aR.pron": 0}
    sm = xf.sm
    st = dict(tempo=1.28, heavy=.6, leg_r=.05, stance=dict({"aL.abd": 14, "fB.x": .05}, **carry), idle=dict({"h.x": -.04, "h.roll": -2, "head.pitch": 6, "aL.abd": 15}, **carry),
              gait=dict(walk=dict(arm=(0, 16), bob=.018, roll=2, lean=5), run=dict(arm=(0, 26), lean=14, bob=-.045)), gaze=5,
              override=[({"idle", "idle_look", "walk", "run", "sprint", "walk_back", "strafe_l", "strafe_r", "turn_l", "turn_r", "talk", "talk_b"}, dict(carry, **{"aR.swing": lambda P, t: 22 + 5 * np.sin(2 * np.pi * t / t[-1])})),
                        ({"windup"}, {"lance.w": 1, "lance.pitch": lambda P, t: 10 * (1 - sm(.0, .3, t)) - 38 * sm(.2, .62, t)}),
                        ({"strike"}, {"lance.w": 1, "lance.pitch": lambda P, t: -38 + 152 * sm(.03, .19, t)}),
                        ({"throw"}, {"lance.w": 1, "lance.pitch": lambda P, t: 10 + 74 * sm(.05, .34, t) + 22 * sm(.52, .68, t) - 96 * sm(.72, .9, t)}),
                        ({"hit"}, {"lance.w": 1, "lance.pitch": lambda P, t: 10 - 24 * np.sin(np.pi * np.clip(t / t[-1], 0, 1))}),
                        ({"dead"}, {"lance.w": 1, "lance.pitch": 91, "lance.yaw": -24})])
    return rig, S, st
