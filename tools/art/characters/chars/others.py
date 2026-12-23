"""Suspects and hostiles. Same rig and clothes kit as the players, different builds."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from .players import dims, line, tail, scalp, hood, sway_w, eli_coat, fix_outward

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


# the valley's people: blue wool, forest green, oxblood, road grey
BLUEC, BLUEC_D = lin("#414759"), lin("#2F3443")
PINE, PINE_D = lin("#38443D"), lin("#28332D")
OXB, OXB_D = lin("#573237"), lin("#3F2429")
KNIT, KNIT_D = lin("#B3A58B"), lin("#92846C")
ROAD, ROAD_D = lin("#62636D"), lin("#484953")
FJORD, FJORD_D = lin("#374863"), lin("#29374D")
FURC, FURC_D = lin("#B5A892"), lin("#948770")
WRAP = lin("#80766A")
TAN, TAN_D = lin("#85735C"), lin("#6A5A47")


def fur_ring(S, y, rx, rz, r, tilt=8, z=-.012, n=15, seed=3, col=FURC, w=None, back=1.35):
    """The thick fur edge of a hood that lies on the shoulders: lumps, not spikes; fuller behind."""
    rg = rnd(seed)
    m, M = 6, xf.rx(tilt)
    rows = []
    for j in range(n):          # big soft tufts: every other one stands out, none is round
        t = 2 * math.pi * j / n
        d, b = np.array([math.sin(t), 0, math.cos(t)]), .5 - .5 * math.cos(t)
        q = r * (1 + (back - 1) * b) * (1.12 if j % 2 else .86) * (1 + rg.uniform(-.10, .10))
        c = np.array([math.sin(t) * rx, -.010 * (1 - b) + rg.uniform(-.1, .1) * r, math.cos(t) * rz])
        rows.append(np.array([c + d * math.cos(e) * q * 1.12 + np.array([0, math.sin(e) * q * .80, 0]) + rg.uniform(-.17, .17, 3) * r for e in 2 * math.pi * (np.arange(m) + .5 * (j % 2)) / m]) @ M.T + [0, y, z])
    P = np.array(rows)
    F = Sculpt()
    F.weigh(F.add_v(P.reshape(-1, 3)), w or (lambda p: nw(("chest", .86), ("neck", .14))))
    C = P.mean(1)
    for j in range(n):
        for k in range(m):
            a, b_, c, e = (j, k), (j, (k + 1) % m), ((j + 1) % n, (k + 1) % m), ((j + 1) % n, k)
            for t, sh in (((a, b_, c), 0), ((a, c, e), 1)):
                v = [P[q] for q in t]
                nn = np.cross(v[1] - v[0], v[2] - v[0])
                ix = [q[0] * m + q[1] for q in t]
                F.add_f(ix if nn @ (np.mean(v, 0) - (C[j] + C[(j + 1) % n]) / 2) > 0 else ix[::-1], (col, lt(col, .09), dk(col, .06))[(j * 2 + k + sh) % 3])
    S.add(F)


def wrapped(S, rig, top, r, cuff, wid, hi=None, cuff_h=.066, cuff_k=1.36, wrap=WRAP, instep=1.05):
    """Heavy boots, cloth wound round the shins, trousers rolled over the top."""
    a = rig.d["ankle"]
    B = Sculpt()
    boots(B, rig, [(a + (top - a) * .52, r * 1.05, r * 1.08, r * 1.18), (a + (top - a) * .24, r * .98, r * 1.06, r * 1.12), (a - .004, r * .94, r * 1.10, r * 1.04)], BOOTC, wid=wid, hi=hi or a * 1.12, cap=lt(BOOTC, .10), instep=instep)
    S.add(B)
    y0, y1 = a + (top - a) * .48, top
    m = (y0 + y1) / 2
    leg_ring(S, rig, m + .012, y0, r * .96, r * 1.05, wrap, 8)
    leg_ring(S, rig, y1, m, r * .96, r * 1.04, lt(wrap, .10), 8)
    rolled(S, rig, top - cuff_h * .3, top + cuff_h * .7, r * cuff_k, cuff)


def plain_arm(S, rig, prof, col, cuff, glove, y0, y1, rc, hand_s=1.0, under=None, furry=False, n=8):
    """Both arms: sleeve, a turned cuff from y0 to y1 down the arm, a glove or a bare forearm."""
    L = rig.d["uarm"] + rig.d["farm"]
    under = glove if under is None else under
    for k in "lr":
        def arm(m):
            sleeve(m, rig, prof, col, n, None, None, 7, .005)
            j = .006 if furry else .002
            rg = rnd(12)
            R = [oval(-y, a, a * 1.08, a * 1.08, 8, ph=.5) + rg.uniform(-j, j, (8, 3)) for y, a in ((y0 + .004, rc * .64), (y0, rc * .98), ((y0 + y1) / 2, rc * 1.08), (y1, rc), (y1 + .004, rc * .62))]
            m.shell(R, [cuff, cuff, lt(cuff, .08), dk(cuff, .45)], arm_w(rig))
            h = .026 * hand_s
            m.shell([oval(-y, r_, r_ * 1.08, r_ * 1.08, 7, ph=.5) for y, r_ in ((y1 - .02, max(rc * .60, h * 1.3)), ((y1 + L) / 2, max(h * 1.22, rc * .5)), (L + .003, h))], under, arm_w(rig))
            hand(m, rig, hand_s, glove)
        S.add(arm_part(rig, k, arm))


def kerchief(S, rig, y, r, col, TC=None, point=None, seed=3):
    """Neck cloth wound twice, with a point on the chest."""
    S.torus((0, y, 0), r, r * .97, lambda j: r * .38 + .006 * (j % 2), lambda j, k: col if (j + k) % 3 else lt(col, .10), 9, 5, xf.rx(10), NK, 1.15, seed, .004)
    S.torus((0, y + r * .55, .004), r * .82, r * .80, lambda j: r * .28 + .004 * ((j + 1) % 2), lt(col, .06), 9, 4, xf.rx(-4), NK, 1.15, seed + 2, .003)
    if point:
        S.sheet(np.array([[TC.ring(p, yy, l)[0] for p in q] for yy, q, l in ((y - .01, (-34, 0, 34), .030), ((y + point) / 2, (-24, 0, 24), .034), (point, (-5, 0, 5), .026))]), lambda i, j: col if (i + j) % 2 else lt(col, .08), .010, ref=(0, y - .1, 0), w={"chest": 1.0}, top=True)


def stepped(S, KC, y, phis, col, h=.030, wd=9):
    """Woven step pattern above a hem band."""
    for p in phis:
        yy = y(p) if callable(y) else y
        strap(S, KC, [(p - wd, yy), (p + wd, yy)], h, .005, col, .002)


def mira():
    """The ranger of the valley: green coat to the shins, fur on the hood, one plait forward over the shoulder."""
    d = dims(.085, .400, .430, .083, 1.005, 1.165, 1.420, 1.492, .150, 1.350, .250, .230, 12, (-.062, .080, .150, .021), (0, 1.20, -.17), back_scarf(1.30, -.14), 1.080, .360, .290, .135, coat_open=1, sit_coat={"coat.fwd": 42, "coat.back": 58}, dead_coat={"coat.side": 14, "coat.fwd": -4, "coat.back": -15, "coat.back2": -8},
             hand_s=1.04, hair_1=(0, 1.60, -.12), hair_2=(0, 1.55, -.155), hair_tip=(0, 1.49, -.17), hair_sim=dict(k=70.0, k2=30.0, damp=4.0, grav=9.8, drag=1.6, flut=.4))
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, 1.050, .36, split=True)
    T = Sculpt()
    torso(T, [(1.035, .118, .094, .096, 0), (1.080, .111, .090, .092, 0), (1.14, .128, .102, .106, 0), (1.23, .149, .108, .116, -.004), (1.315, .156, .096, .110, -.008), (1.385, .116, .074, .088, -.01), (1.44, .060, .054, .060, -.01)], PINE, gw, 12, 3)
    hem = polar([(10, .400), (50, .375), (90, .345), (140, .345), (180, .355), (220, .345), (270, .345), (310, .375), (350, .400)])
    K = eli_coat(rig, S, gw, 1.083, hem, polar([(10, .205), (50, .275), (90, .298), (140, .295), (180, .275), (220, .295), (270, .298), (310, .275), (350, .205)]), polar([(0, .096), (90, .118), (180, .096), (270, .118)]),
                 [10, 32, 55, 78, 100, 123, 146, 168, 192, 214, 237, 260, 282, 305, 328, 350], PINE, FURC_D, band=.058, seed=12)
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.080, .090, .60, .152, range(-60, 61, 20), 4, .006, 6), BARK, .007, w=garment_w(rig, 1.05, .58))
    strap(S, KC, line((180, 1.0), (180, .44), 7), .010, .004, dk(PINE, .25), .001)
    for s in (1, -1):
        strap(S, TC, line((s * 14, 1.34), (s * 8, 1.10), 5), .022, .008, FURC_D, .003)
    strap(S, TC, [(a, 1.080) for a in range(0, 360, 30)], .048, .011, HIDE, .005, closed=True)
    buckle(S, TC, 2, 1.080, .062, lin("#A09274"), {"hips": .5, "spine": .5}, .025)
    strap(S, TC, [(-46, 1.345), (-32, 1.29), (-12, 1.225), (14, 1.165), (42, 1.115), (66, 1.09)], .034, .009, HIDE, .010)
    strap(S, TC, [(-136, 1.345), (-150, 1.29), (-170, 1.225), (168, 1.165), (142, 1.115), (116, 1.09)], .034, .009, HIDE, .010)
    satchel(S, KC, -42, .950, (.120, .160, .062), HIDE, {"hips": .80, "coat_r_1": .20}, .010, 3, IRON)
    satchel(S, KC, 62, .975, (.085, .110, .050), HIDE_D, {"hips": .82, "coat_l_1": .18}, .010, -3, IRON)
    satchel(S, KC, 150, .955, (.170, .140, .065), HIDE, {"hips": .78, "coat_l_1": .10, "coat_b_1": .12}, .010, -3, IRON)
    S.add(T); S.add(K)
    breeches(S, rig, [(.92, .086, .086, .094), (.76, .088, .092, .096), (.60, .090, .098, .096), (.49, .094, .104, .098), (.42, .090, .098, .096), (.375, .066, .072, .076), (.325, .048, .052, .056)], BARK, (.76, 1.04, .112, .088, .092), KC, dk(PINE, .1))
    wrapped(S, rig, .335, .053, BARK_D, .053)
    plain_arm(S, rig, [(-.034, .034, .044), (.006, .055, .063), (.07, .062, .068), (.18, .064, .070), (.25, .068, .076), (.33, .076, .082), (.385, .072, .078)], PINE, FURC_D, MITT, .372, .428, .072, 1.04)
    hood_down(S, rig, 1.392, .082, .178, .205, .075, PINE, PINE_D, zf=.110, vee=.08, puff=1.1)
    fur_ring(S, 1.398, .136, .116, .046, 13)
    kerchief(S, rig, 1.432, .074, RUSTC, TC, 1.30)
    hd, o, H = head(S, rig, lin("#D79C7C"), lin("#BF7258"), lin("#33272A"), H=.234, ear=.52, earup=10, brow_t=1.25, frown=.75, wide=.95, jaw=.98, mouth=-.25, eye=lin("#33272A"))
    c = lin("#3A2B28")
    hi, lo = lt(c, .16), dk(c, .10)
    scalp(S, o, H, c, .90, .22, 1.09, side=.60)
    combed(S, hd, o, H, c, (.42, -.55), lift=(.006, .070, .105, .110, .095, .050))
    # loosened by the wind: short ends at the nape and round the crown
    for i, (a, y0, y1, r) in enumerate(((150, .34, .02, .56), (180, .30, -.02, .60), (-150, .34, .03, .56), (118, .52, .20, .50), (-118, .52, .18, .50))):
        q = math.radians(a)
        s, k = math.sin(q), math.cos(q)
        lock(S, o, H, [(s * .36, y0 + .12, k * .44), (s * r * .92, y0, k * r), (s * r, y1, k * r * 1.02)], (.22, .28, 0), (.04, .07, 0), (s, .2, k), (c, hi, lo)[i % 3], sway_w(o, H, .4, .0, .5))
    for x0, x1, y1, z, wd in ((.06, .26, .66, .44, .16), (.02, -.25, .60, .43, .16), (.12, .40, .16, .26, .13), (-.04, -.40, .20, .27, .14), (.02, .10, .80, .47, .12)):
        lock(S, o, H, [(x0, 1.08, .16), (x0 * .4 + x1 * .62, .99, .38), (x1, .58 + y1 * .33, z * 1.05), (x1 * 1.06, y1, z)], (.14, .22, wd, 0), (.03, .06, .05, 0), (x1, .5, .9), hi if x1 > .2 else c)
    # the plait comes round the neck and lies on the fur and the coat in front
    bw = lambda p: nw(("chest", float(xf.sm(1.50, 1.40, p[1]))), ("head", float(xf.sm(1.50, 1.58, p[1]))), ("neck", max(0, 1 - float(xf.sm(1.50, 1.40, p[1])) - float(xf.sm(1.50, 1.58, p[1])))))
    braid(S, [(.075, 1.565, -.090), (.110, 1.515, -.020), (.128, 1.462, .070), (.112, 1.398, .132), (.092, 1.305, .124), (.084, 1.205, .108)], .062, .034, c, bw, 10, .62, RUSTC, .945, out=(.35, .1, 1))
    st = dict(tempo=1.08, stance={"aB.abd": 9, "fB.x": .03, "chest.pitch": -2}, idle={"h.x": -.045, "h.roll": -3, "spine.roll": 2, "chest.roll": 1, "fL.x": .06, "fL.z": .06, "chest.pitch": -3, "head.pitch": -1})
    return rig, S, st


def binoculars(S, c, w, col=lin("#3A332F")):
    for s in (1, -1):
        S.pole([c + [s * .034, .052, 0], c + [s * .036, .010, .006], c + [s * .040, -.040, .010], c + [s * .041, -.066, .012]], [.019, .023, .030, .031], col, 7, w)
        S.pole([c + [s * .041, -.066, .012], c + [s * .041, -.072, .012]], [.024, .023], lin("#7D8794"), 7, w)
    S.block(c + [0, .006, .004], (.050, .034, .022), col, w=w)


def anemometer(S, a, b, w, col=lin("#4A4A52")):
    """The observer's wind gauge on its staff: three cups and a vane."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = xf.unit(b - a)
    S.pole([a, b], [.011, .010], HIDE_D, 5, w)
    S.pole([b - d * .06, b + d * .035], [.017, .013], col, 6, w)
    h = b + d * .045
    x = xf.unit(np.cross(d, [0, 0, 1.0]))
    y = np.cross(x, d)
    for i in range(3):
        t = 2 * math.pi * i / 3 + .35
        q = h + (x * math.cos(t) + y * math.sin(t)) * .085
        S.pole([h, q], [.005, .004], col, 4, w)
        S.blob(q, (.030, .030, .030), dk(col, .15), 6, 4, w, smooth=False)


def ivar():
    """The weather observer: an old man in blue wool with his instruments about him."""
    d = dims(.088, .360, .390, .095, .930, 1.090, 1.345, 1.415, .165, 1.275, .240, .220, 14, (-.068, .086, .160, .022), (0, 1.17, -.19), back_scarf(1.25, -.17), 1.010, .440, .290, .155, hand_s=1.12, coat_open=1, sit_coat={"coat.fwd": 34, "coat.back": 50}, dead_coat={"coat.side": 14, "coat.fwd": -6, "coat.back": -13, "coat.back2": -8})
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, .980, .44, split=True)
    T = Sculpt()
    torso(T, [(.965, .142, .118, .116, 0), (1.010, .137, .114, .112, 0), (1.07, .150, .122, .124, 0), (1.15, .166, .124, .132, -.004), (1.24, .172, .110, .128, -.010), (1.31, .130, .086, .104, -.014), (1.37, .066, .058, .066, -.012)], BLUEC, gw, 12, 3)
    hem = polar([(8, .490), (50, .460), (90, .440), (180, .430), (270, .440), (310, .460), (352, .490)])
    K = eli_coat(rig, S, gw, 1.013, hem, polar([(8, .215), (50, .275), (90, .295), (140, .290), (180, .270), (220, .290), (270, .295), (310, .275), (352, .215)]), polar([(0, .118), (90, .142), (180, .116), (270, .142)]),
                 [8, 32, 56, 80, 104, 130, 156, 180, 204, 230, 256, 280, 304, 328, 352], BLUEC, FURC_D, rows=6, band=.045, seed=5)
    KC, TC = Cast(K), Cast(T)
    stepped(S, KC, lambda p: float(hem(p % 360)) + .057, [28, 62, 96, 130, 165, 197, 230, 264, 298, 332], FURC_D, .030, 7)
    strap(S, TC, line((3, 1.27), (3, 1.03), 5), .012, .005, dk(BLUEC, .28), .002)
    strap(S, TC, [(a, 1.010) for a in range(0, 360, 30)], .046, .011, HIDE, .005, closed=True)
    buckle(S, TC, 14, 1.010, .056, lin("#A09274"), {"hips": .5, "spine": .5}, .025)
    # binoculars on a neck strap, bags fore and aft on their own straps
    tw = torso_w(rig)
    strap(S, TC, line((30, 1.29), (17, 1.13), 5), .014, .006, STRAP, .008)
    strap(S, TC, line((-30, 1.29), (-17, 1.13), 5), .014, .006, STRAP, .008)
    p = TC.front(0, 1.085, .040)[0]
    binoculars(S, np.array(p), {"chest": .55, "spine": .45})
    strap(S, TC, [(44, 1.27), (30, 1.215), (8, 1.15), (-18, 1.09), (-40, 1.035)], .030, .008, HIDE_D, .006)
    strap(S, TC, [(136, 1.27), (152, 1.215), (174, 1.15), (-160, 1.09), (-138, 1.035)], .030, .008, HIDE_D, .006)
    strap(S, TC, [(-136, 1.27), (-152, 1.215), (-174, 1.15), (160, 1.09), (138, 1.035)], .030, .008, HIDE_D, .013)
    satchel(S, KC, -36, .860, (.175, .165, .070), HIDE, {"hips": .80, "coat_r_1": .20}, .012, 3, IRON)
    S.pole([KC.ring(-48, .945)[0] + [-.02, .01, .02], KC.ring(-48, .945)[0] + [-.03, .055, .03]], [.017, .015], PAPER, 5, {"hips": .80, "coat_r_1": .20})
    satchel(S, KC, 44, .890, (.095, .130, .055), HIDE_D, {"hips": .82, "coat_l_1": .18}, .012, -3, IRON)
    satchel(S, KC, 158, .880, (.220, .180, .085), HIDE, {"hips": .78, "coat_l_1": .06, "coat_b_1": .16}, .012, -2, IRON)
    anemometer(S, (-.125, .97, -.205), (-.205, 1.47, -.190), {"chest": .75, "spine": .25})
    S.add(T); S.add(K)
    breeches(S, rig, [(.84, .100, .100, .106), (.70, .102, .110, .110), (.56, .106, .116, .110), (.45, .108, .118, .110), (.385, .098, .106, .102), (.35, .070, .076, .080), (.305, .052, .056, .060)], BARK, (.70, .97, .140, .112, .112), KC, dk(BLUEC, .1), jit=.008)
    wrapped(S, rig, .310, .058, FURC_D, .060, cuff_k=1.42)
    plain_arm(S, rig, [(-.034, .036, .048), (.006, .062, .072), (.07, .070, .078), (.17, .072, .078), (.24, .076, .084), (.31, .082, .088), (.355, .074, .080)], BLUEC, FURC, MITT, .338, .402, .078, 1.12, furry=True)
    hood_down(S, rig, 1.318, .092, .200, .215, .085, BLUEC, BLUEC_D, zf=.125, vee=.08, puff=1.15)
    fur_ring(S, 1.326, .152, .130, .050, 13)
    kerchief(S, rig, 1.340, .076, lin("#4C4456"), TC, 1.23)
    hd, o, H = head(S, rig, lin("#D29678"), lin("#BC6B55"), lin("#A8A19A"), H=.238, ear=.50, earup=2, old=True, brow_t=1.7, frown=-.15, wide=1.0, jaw=1.04, eye=lin("#3E4550"))
    c = lin("#A8A29C")
    hi, lo = lt(c, .16), dk(c, .13)
    scalp(S, o, H, c, .95, .22, 1.07, side=.60, rings=(0, .15, .35, .68, 1.0))
    for i, a in enumerate(range(80, 290, 25)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .33, .80, k * .42), (s * .45, .52, k * .55), (s * .50, .24 + .05 * (i % 2), k * .64)], (.22, .30, 0), (.04, .07, 0), (s, .3, k), (c, hi, lo)[i % 3], sway_w(o, H, .5, .1, .3))
    for i, (a, l, up) in enumerate(((180, .46, .10), (-145, .46, .14), (145, .44, .12), (-105, .42, .20), (105, .42, .22), (-68, .40, .16), (68, .40, .16))):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .03, 1.06, .16 + k * .04), (s * .22, 1.09, k * .28 + .04), (s * .37, .98, k * .43), (s * (.46 + up * .5), 1.0 - l * .55 + up * .3, k * (.52 + up * .5))], (.18, .30, .26, 0), (.04, .07, .06, 0), (s * .6, 1, k * .6), (hi, c, lo)[i % 3])
    for x0, x1, y1, z in ((.04, -.16, .90, .38), (.10, .18, .92, .36)):
        lock(S, o, H, [(x1 * .9, y1, z), (x1 * .9, y1 + .12, z * .90), (x1 * .6, 1.13, z * .4), (x1 * .4, 1.12, -.08)], (.16, .24, .22, 0), (.03, .05, .05, 0), (x1 * .5, .9, .5), hi)
    beard(S, o, H, lt(c, .12), 1.0, .32, .46, 1.0)
    st = dict(tempo=1.10, heavy=.4, leg_r=.03, stance={"aB.abd": 12, "fB.x": .05, "chest.pitch": 3, "neck.pitch": 2, "head.pitch": -4}, idle={"aL.abd": 14, "h.x": -.03, "chest.pitch": 3, "aR.ik": 0, "head.pitch": -5})
    return rig, S, st


def road_hood(S, o, H, col, trim):
    """Hood worn up but pushed back: round about the face, drawn in at the throat, a soft point behind."""
    def arch(zt, zl, w, wl, top, low, n=11):
        r = []
        for i in range(n):
            a = math.pi * i / (n - 1)
            c, q = math.cos(a), math.sin(a)
            k = min(1.0, q * 1.7)
            r.append([math.copysign(abs(c) ** .70, c) * (wl + (w - wl) * k), low + (top - low) * q ** .80, zl + (zt - zl) * q])
        return np.array(r) * H + o
    A = [arch(.33, .36, .47, .24, 1.13, -.10), arch(.27, .33, .55, .31, 1.23, -.15), arch(.06, .17, .60, .43, 1.29, -.17), arch(-.20, -.06, .62, .50, 1.31, -.17), arch(-.47, -.30, .55, .44, 1.23, -.15), arch(-.72, -.46, .34, .26, .98, -.13)]
    hw = lambda p: nw(("head", float(xf.sm(o[1] - .18 * H, o[1] + .28 * H, p[1])) + .02), ("neck", 1 - float(xf.sm(o[1] - .18 * H, o[1] + .28 * H, p[1]))))
    rg = rnd(17)
    A = [A[0]] + [a + rg.uniform(-.004, .004, a.shape) for a in A[1:]]
    m = Sculpt()
    m.sheet(np.array(A), lambda i, j: trim if i == 0 else (col if (i * 3 + j) % 4 else lt(col, .08)), .012, w=hw, ref=o + [0, .5 * H, -.1 * H], inner=dk(col, .5))
    e = A[-1]
    b = m.add_v(e)
    c_ = m.add_v([e.mean(0) + [0, .04 * H, -.09 * H]])
    for i in range(len(e) - 1):
        m.add_f([b + i, b + i + 1, c_], col)
    m.add_f([b + len(e) - 1, b, c_], col)
    m.weigh(b, hw)
    fix_outward(m, o + np.array([0, .5 * H, -.02 * H]))
    S.add(m)


def runa():
    """The traveler: road-grey poncho, a long blue scarf, the hood pushed back far enough to show the face."""
    sc = [(-.060, 1.330, -.120), (-.085, 1.200, -.200), (-.092, 1.050, -.232), (-.098, .895, -.255), (-.104, .740, -.272)]
    d = dims(.082, .375, .405, .080, .955, 1.110, 1.345, 1.415, .140, 1.275, .235, .215, 12, (-.060, .076, .144, .020), (0, 1.15, -.16), sc, 1.020, .560, .255, .135,
             calm=.30, scarf_sim=dict(k=9.0, k2=6.0, damp=2.8, grav=9.8, drag=.9, quad=.28, flut=.9, r=.20))
    rig = Human(d)
    S = Sculpt()
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    gw = garment_w(rig, .99, .56)
    T = Sculpt()
    torso(T, [(.975, .108, .090, .090, 0), (1.02, .102, .086, .086, 0), (1.08, .118, .096, .098, 0), (1.165, .134, .100, .106, -.004), (1.245, .140, .090, .102, -.008), (1.312, .106, .070, .084, -.01), (1.37, .056, .050, .056, -.01)], ROAD_D, gw, 12, 3)
    K = Sculpt()
    K.sheet(skirt(1.022, polar([(0, .092), (90, .108), (180, .092), (270, .108)]), polar([(0, .680), (40, .640), (90, .600), (180, .560), (270, .600), (320, .640)]), polar([(0, .165), (60, .200), (90, .210), (180, .215), (270, .210)]), ph, 5, .010, 8), dk(ROAD, .10), .011, inner=dk(ROAD, .5), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    strap(S, TC, [(a, 1.020) for a in range(0, 360, 30)], .040, .010, HIDE_D, .004, closed=True)
    S.add(T); S.add(K)
    # poncho: high over the arms, long points before and behind, a paler woven edge
    pp = [i * 360 / 18 for i in range(18)]
    yh = polar([(0, .745), (20, .820), (50, .955), (90, 1.020), (130, .955), (160, .860), (180, .800), (200, .860), (230, .955), (270, 1.020), (310, .955), (340, .820)])
    rows_ = ((1.350, .086, .080), (1.312, .150, .112), (1.245, .200, .146), (None, .232, .182), ("b", .243, .196), ("h", .247, .202))
    g = np.zeros((len(rows_), 18, 3))
    rg = rnd(8)
    for j, a in enumerate(pp):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(rows_):
            h = float(yh(a)) + (.018 if j % 2 else -.006)
            yy = {None: 1.245 + (h - 1.245) * .52, "b": h + .034, "h": h}.get(y, y) if not isinstance(y, float) else y
            f = .012 * (1 if j % 2 else -1) * min(i, 3) / 3
            g[i, j] = [math.sin(r) * (rx + f), yy, math.cos(r) * (rz + f) - .012]
    C = Sculpt()
    base = cape_w(rig, 1.27, .52)

    def pw(p):       # the points hang from the chest and are taken along by the hips
        t = float(xf.sm(1.06, .86, p[1]))
        side = min(1, abs(p[0]) / .16)
        return wmix(base(p), gw([p[0], min(p[1], .97), p[2]]), t * (1 - .6 * side)) if t > 0 else base(p)
    C.sheet(g, lambda i, j: lt(ROAD, .16) if i == 4 else (ROAD if (i + j) % 3 else lt(ROAD, .06)), .011, closed=True, inner=dk(ROAD, .45), w=pw)
    S.add(C)
    CC = Cast(C)
    strap(S, CC, [(40, 1.285), (28, 1.225), (8, 1.150), (-16, 1.075), (-34, 1.010)], .030, .008, HIDE, .006)
    strap(S, CC, line((138, 1.290), (216, 1.005), 9), .030, .008, HIDE, .010)
    satchel(S, CC, -34, .925, (.165, .165, .068), HIDE, {"hips": .62, "spine": .28, "coat_r_1": .10}, .014, 3, IRON)
    breeches(S, rig, [(.88, .082, .082, .090), (.74, .082, .088, .092), (.60, .082, .090, .088), (.48, .084, .094, .088), (.41, .078, .086, .084), (.365, .058, .064, .068), (.315, .046, .050, .054)], BARK, (.74, .98, .108, .086, .088), KC, dk(ROAD, .15))
    wrapped(S, rig, .320, .050, BARK_D, .050)
    plain_arm(S, rig, [(-.034, .032, .042), (.006, .050, .058), (.07, .054, .060), (.17, .054, .060), (.24, .056, .062), (.33, .056, .062)], ROAD_D, WRAP, MITT, .315, .385, .054, 1.0)
    # the scarf: two loose turns and a long end down the back
    S.torus((0, 1.335, -.004), .100, .094, lambda j: .036 + .008 * (j % 2), lambda j, k: FJORD if (j + k) % 3 else lt(FJORD, .12), 10, 5, xf.rx(9) @ xf.rz(5), NK, 1.05, 3, .006)
    S.torus((0, 1.385, .002), .082, .078, lambda j: .030 + .006 * ((j + 1) % 2), lambda j, k: lt(FJORD, .08) if (j + k) % 3 else FJORD, 9, 5, xf.rx(-3) @ xf.rz(-6), NK, 1.10, 5, .005)
    A = Sculpt()
    tail(A, d, (.095, .125, .130), FJORD, .012, fringe=4, flen=.05, side=(1, .06, .10), fold=.018, col2=FJORD_D)
    S.add(A)
    hd, o, H = head(S, rig, lin("#D9A083"), lin("#C07A64"), lin("#2B2426"), H=.230, ear=.0, earup=0, brow_t=1.0, frown=.15, wide=.95, jaw=.97, mouth=-.15, eye=lin("#2F2A30"))
    c = lin("#2C2526")
    hi = lt(c, .20)
    scalp(S, o, H, c, .86, .20, 1.06, side=.56)
    for x0, x1, y1, z, wd in ((.08, -.14, .62, .475, .20), (.10, .10, .70, .49, .18), (.10, .25, .56, .44, .18), (.02, -.30, .44, .38, .18), (.12, .37, .22, .28, .15), (-.02, -.38, .12, .26, .15)):
        lock(S, o, H, [(x0, 1.06, .14), (x0 * .4 + x1 * .6, 1.0, .37), (x1, .62 + y1 * .28, z * 1.04), (x1 * 1.03, y1, z)], (.14, .22, wd, 0), (.04, .06, .05, 0), (x1 * .8, .5, .9), hi if x1 in (.10, -.30) else c)
    road_hood(S, o, H, ROAD, lt(ROAD, .12))
    st = dict(tempo=1.04, stance={"aB.abd": 9, "h.y": -.006}, idle={"h.x": -.045, "h.roll": -3, "fL.x": .05, "fL.z": .05, "head.roll": -3, "head.pitch": 2})
    return rig, S, st


def soren():
    """The lodge keeper: broad, sleeves rolled, an apron and a towel, his beard kept short."""
    d = dims(.092, .345, .375, .118, .900, 1.070, 1.330, 1.400, .205, 1.245, .235, .215, 24, (-.072, .092, .168, .022), (0, 1.16, -.21), back_scarf(1.22, -.21), .985, .640, .290, .215, hand_s=1.30)
    rig = Human(d)
    S = Sculpt()
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    gw = garment_w(rig, .95, .64)
    T = Sculpt()
    torso(T, [(.93, .196, .186, .160, 0), (.985, .200, .192, .162, 0), (1.05, .214, .200, .172, 0), (1.14, .222, .186, .176, -.004), (1.215, .216, .152, .162, -.008), (1.285, .164, .112, .126, -.012), (1.345, .086, .074, .080, -.012)], KNIT, gw, 12, 4, .004)
    # waistcoat: open in front over the jersey, flares below the belt
    vp = [26, 44, 64, 86, 108, 132, 156, 180, 204, 228, 252, 274, 296, 316, 334]
    TC = Cast(T)
    V = Sculpt()
    vg = np.array([[TC.ring(p if (i or abs(p - 180) < 120) else p, y, .013 + .011 * (abs(p - 180) < 100))[0] for p in vp] for i, y in enumerate((1.295, 1.245, 1.16, 1.07, .985))])
    for i in range(2):        # cut back at the arms
        for j, p in enumerate(vp):
            if 60 < p < 120 or 240 < p < 300:
                vg[i, j] = TC.ring(p, 1.225 if i else 1.245, .024)[0]
    V.sheet(vg, lambda i, j: OXB if (i + j) % 3 else lt(OXB, .06), .012, inner=dk(OXB, .4), w=torso_w(rig), ref=(0, 1.1, 0))
    K = Sculpt()
    K.sheet(skirt(.992, polar([(0, .200), (90, .208), (180, .172), (270, .208)]), polar([(0, .700), (90, .690), (180, .680), (270, .690)]), polar([(0, .245), (90, .272), (180, .250), (270, .272)]), [20] + vp[1:-1] + [340], 4, .010, 9), OXB, .012, inner=dk(OXB, .45), w=gw)
    U = Sculpt()             # the jersey's own skirt closes the gap in front
    U.sheet(skirt(.988, .196, .780, .222, range(-60, 61, 20), 3, .004, 4), KNIT_D, .008, w=gw)
    S.add(U)
    KC, VC = Cast(K), Cast(V)
    for s in (1, -1):
        strap(S, TC, line((s * 26, 1.285), (s * 25, 1.0), 6), .022, .008, lt(OXB, .10), .016)
    for y in (1.21, 1.13, 1.05):
        for s in (1, -1):
            q, n, w = TC.ring(s * 32, y, .026)
            S.block(q, (.022, .022, .012), HIDE_D if s < 0 else dk(OXB, .3), w=w)
    # cable stitch down the front
    for x in (-9, 9):
        strap(S, TC, [(x + (4 if i % 2 else -4), 1.27 - i * .042) for i in range(7)], .014, .007, lt(KNIT, .12), .003)
    strap(S, TC, [(a, .985) for a in range(0, 360, 30)], .056, .012, STRAP, .018, closed=True)
    buckle(S, TC, 2, .985, .074, lin("#A09274"), {"hips": .5, "spine": .5}, .040)
    # apron, tied behind, a towel over the string
    pa = [-54, -36, -18, 0, 18, 36, 54]
    AP = Sculpt()
    f = Cast(K)
    ag = np.array([[[math.sin(math.radians(p)) * r, y - .004 * (abs(p) > 40), math.cos(math.radians(p)) * r * z] for p in pa] for y, r, z in ((.955, .222, .98), (.86, .246, 1.0), (.74, .268, 1.0), (.61, .284, 1.0), (.565, .288, 1.0), (.520, .290, 1.0))])
    ag[:, ::2] *= [1.02, 1, 1.02]
    AP.sheet(ag, lambda i, j: lt(TAN, .14) if i == 4 else (TAN if (i + j) % 3 else lt(TAN, .05)), .009, ref=(0, .7, 0), w=garment_w(rig, .95, .52), inner=dk(TAN, .4))
    S.add(AP)
    AC = Cast(AP)
    strap(S, KC, [(a, .935) for a in range(60, 301, 30)], .024, .008, TAN_D, .006)
    q = KC.ring(180, .935, .014)[0]
    kw = {"hips": .75, "coat_b_1": .25}
    for s in (1, -1):
        S.clump([q, q + [s * .035, .022, -.014], q + [s * .062, -.004, -.006]], [.016, .034, .010], [.008, .014, .006], (0, 0, -1), TAN_D, kw)
        S.clump([q, q + [s * .016, -.075, -.014], q + [s * .030, -.170, -.020]], [.018, .026, .022], [.006, .008, .006], (0, 0, -1), TAN_D, kw)
    S.block(q + [0, 0, -.006], (.028, .026, .020), dk(TAN_D, .1), w=kw)
    tg = np.array([[AC.front(x, y, l)[0] if abs(x) < .2 else [x, y, .19] for x in (-.165, -.125, -.085)] for y, l in ((.955, .020), (.87, .026), (.775, .024), (.735, .022), (.71, .022), (.685, .022), (.655, .022))])
    S.sheet(tg, lambda i, j: RUSTC if i in (3, 5) else lin("#C4B8A6"), .009, ref=(0, .8, 0), w=garment_w(rig, .95, .52), top=True)
    S.add(T); S.add(V); S.add(K)
    breeches(S, rig, [(.82, .124, .128, .130), (.68, .124, .136, .134), (.55, .126, .140, .134), (.45, .130, .142, .134), (.385, .118, .128, .124), (.345, .086, .092, .098), (.30, .064, .070, .076)], BARK, (.66, .94, .190, .165, .150), KC, dk(OXB, .1), jit=.010)
    wrapped(S, rig, .300, .074, WRAP, .074, cuff_h=.075, cuff_k=1.36, wrap=BOOTC, instep=1.12)
    skin = lin("#CD8F70")
    plain_arm(S, rig, [(-.050, .042, .054), (-.014, .072, .084), (.05, .088, .096), (.13, .094, .100), (.19, .094, .100), (.24, .082, .088)], KNIT, lt(KNIT, .06), skin, .215, .275, .090, 1.30, n=9)
    S.torus((0, 1.338, .000), .094, .092, lambda j: .034 + .003 * (j % 2), lambda j, k: KNIT if j % 2 else lt(KNIT, .10), 12, 5, xf.rx(8), NK, 1.25, 3, .003)
    hd, o, H = head(S, rig, skin, lin("#B9654C"), lin("#3F3633"), H=.246, ear=.44, earup=4, wide=1.10, jaw=1.20, old=True, mouth=.35, brow_t=1.7, frown=-.25, brow_y=.010, neck_r=.066, eye=lin("#33272A"))
    c = lin("#4B4240")
    hi, lo = lt(c, .18), dk(c, .10)
    scalp(S, o, H, c, .95, .24, 1.08, side=.60, rings=(0, .15, .35, .68, 1.0))
    for i, a in enumerate(range(82, 290, 26)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .36, .80, k * .42), (s * .47, .52, k * .54), (s * .48, .24 + .04 * (i % 2), k * .56)], (.24, .31, 0), (.04, .075, 0), (s, .3, k), (c, hi, lo)[i % 3])
    for i, (a, l) in enumerate(((180, .40), (-140, .40), (140, .38), (-100, .34), (100, .34))):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .06, 1.07, .06 + k * .05), (s * .24, 1.08, k * .30), (s * .39, .97, k * .44), (s * .49, 1.0 - l * .6, k * .55)], (.20, .30, .28, 0), (.04, .07, .06, 0), (s * .6, 1, k * .6), (hi, c, lo)[i % 3])
    for x1, y1, u in ((-.22, .95, .15), (-.10, .97, .19), (.04, .98, .21), (.17, .96, .17), (.27, .92, .13)):        # a tuft stands up where the hair has gone thin
        lock(S, o, H, [(x1 * .8, y1 - .02, .30), (x1 * 1.05, y1 + u * .7, .30), (x1 * 1.35, y1 + u, .16)], (.16, .16, 0), (.05, .06, 0), (0, .5, 1), hi)
    beard(S, o, H, c, 1.10, .17, .50, 1.05)
    st = dict(tempo=.98, heavy=.8, leg_r=.05, stance={"aB.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "fB.x": .06, "fB.yaw": 18}, idle={"aL.abd": 24, "aR.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "h.x": -.04, "fB.yaw": 20, "head.pitch": -2},
              gait=dict(walk=dict(sway=.055, roll=5, clean=-1, lean=1, abd=22, track=.3), run=dict(abd=26, clean=2, lean=6, elbow=(66, 18)), sprint=dict(abd=26, clean=5, lean=11)))
    return rig, S, st


def aksel():
    """The courier: yellow coat with a fur hood, small pack and bedroll, hair tied up out of the way."""
    d = dims(.082, .365, .395, .083, .945, 1.100, 1.340, 1.410, .146, 1.275, .235, .215, 13, (-.062, .078, .148, .020), (0, 1.09, -.115), back_scarf(1.27, -.14), 1.035, .580, .240, .135, hand_s=1.04)
    rig = Human(d)
    S = Sculpt()
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    gw = garment_w(rig, 1.00, .58)
    T = Sculpt()
    torso(T, [(.985, .124, .102, .104, 0), (1.035, .118, .098, .098, 0), (1.09, .136, .110, .112, 0), (1.17, .152, .114, .120, -.004), (1.245, .156, .102, .114, -.008), (1.312, .114, .076, .090, -.01), (1.37, .062, .054, .060, -.01)], GOLD, gw, 12, 3)
    hem = polar([(0, .600), (90, .590), (180, .570), (270, .590)])
    g = skirt(1.040, polar([(0, .100), (90, .122), (180, .100), (270, .122)]), hem, polar([(0, .186), (60, .218), (90, .228), (140, .222), (180, .208), (270, .228)]), ph, 6, .009, 7)
    for j in range(len(ph)):
        g[-2, j] = g[-1, j] + xf.unit(g[-3, j] - g[-1, j]) * .042
    K = Sculpt()
    K.sheet(g, lambda i, j: FURC_D if i == 4 else GOLD, .012, inner=dk(GOLD, .5), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    stepped(S, KC, lambda p: float(hem(p % 360)) + .055, [20, 55, 92, 128, 164, 200, 236, 272, 310, 344], FURC_D, .028, 7)
    strap(S, KC, line((6, 1.01), (10, .60), 7), .013, .005, dk(GOLD, .28), .002)
    strap(S, TC, line((6, 1.27), (5, 1.06), 5), .013, .005, dk(GOLD, .28), .002)
    strap(S, TC, [(a, 1.035) for a in range(0, 360, 30)], .044, .011, STRAP, .005, closed=True)
    buckle(S, TC, 0, 1.035, .058, IRON, {"hips": .5, "spine": .5}, .025)
    braces(S, TC, 46, 1.290, 38, 1.065, .034, STRAP, IRON, None)
    strap(S, TC, [(28, 1.255), (10, 1.195), (-12, 1.13), (-34, 1.075)], .026, .008, HIDE, .013)
    satchel(S, KC, -38, .905, (.120, .160, .062), HIDE_D, {"hips": .82, "coat_r_1": .18}, .010, 3, IRON)
    pack(S, (0, 1.085, -.205), (.235, .235, .135), lin("#6F6656"), lin("#7D7362"), STRAP, lin("#A39A86"), fl=.50)
    roll(S, (0, 1.245, -.205), .056, .165, BARK, STRAP)
    S.add(T); S.add(K)
    breeches(S, rig, [(.86, .094, .094, .102), (.72, .096, .102, .106), (.58, .098, .108, .104), (.47, .102, .112, .104), (.40, .094, .102, .100), (.36, .068, .074, .078), (.31, .050, .054, .058)], BARK, (.70, .99, .118, .096, .098), KC, dk(GOLD, .1), jit=.008)
    wrapped(S, rig, .315, .054, FURC_D, .054, cuff_h=.075, cuff_k=1.45, wrap=BOOTC)
    plain_arm(S, rig, [(-.034, .034, .044), (.006, .058, .066), (.07, .066, .074), (.17, .068, .074), (.24, .072, .080), (.31, .078, .084), (.35, .070, .076)], GOLD, FURC, MITT, .332, .394, .074, 1.04, furry=True)
    hood_down(S, rig, 1.312, .082, .176, .185, .060, GOLD, GOLD_D, zf=.112, vee=.08, puff=1.15)
    fur_ring(S, 1.318, .134, .116, .045, 13)
    kerchief(S, rig, 1.352, .072, RUSTC, TC, 1.225)
    hd, o, H = head(S, rig, lin("#CF9F88"), lin("#B77D69"), lin("#4C2C22"), H=.234, ear=.50, earup=10, wide=.98, jaw=.98, brow_t=1.0, frown=.0, mouth=-.05, eye=lin("#4A4438"))
    c = lin("#55301F")
    hi, lo = lt(c, .16), dk(c, .10)
    combed(S, hd, o, H, c, (.62, -.50), lift=(.006, .058, .082, .086, .076, .045))
    S.blob(o + np.array([0, .76, -.60]) * H, np.array([.23, .22, .19]) * H, c, 7, 5, {"head": .9, "hair_1": .1}, smooth=False)
    for i, (x, y, l) in enumerate(((.16, .10, .30), (-.17, .06, .28), (.05, .24, .26), (-.08, .22, .24), (.22, -.06, .24), (-.20, -.10, .24))):       # the ends stick out of the knot
        b = o + np.array([x * .5, .76 + y * .6, -.66]) * H
        t = xf.unit(np.array([x, y + .04, -.13]))
        S.clump([b, b + t * l * .55 * H, b + (t * l + np.array([0, -.03, 0])) * H], [.15 * H, .13 * H, 0], [.05 * H, .05 * H, 0], (0, .3, -1), (hi, c, lo)[i % 3], {"head": .8, "hair_1": .2})
    for x0, x1, y1, z, wd in ((.08, -.17, .64, .47, .18), (.10, .15, .72, .47, .16), (.12, .29, .54, .42, .17), (.0, -.33, .46, .36, .16), (.12, .40, .20, .24, .13), (-.02, -.41, .18, .24, .13)):
        lock(S, o, H, [(x0, 1.09, .12), (x0 * .4 + x1 * .6, 1.01, .37), (x1, .60 + y1 * .30, z * 1.05), (x1 * 1.08, y1, z)], (.14, .22, wd, 0), (.03, .06, .05, 0), (x1 * .8, .5, .9), hi if x1 in (.15, -.33) else c)
    st = dict(tempo=1.06, stance={"aB.abd": 9}, idle={"h.x": -.045, "h.roll": -3, "fL.x": .05, "fL.z": .05})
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


def hunting(kind, rig, S, st):
    """Frost, blade and horn, and the clips of a Still One that has noticed someone: they live in tools/art/enemies."""
    from enemies.foes import standing
    st["more"] = standing.dress(kind, rig, S)
    return rig, S, st


def sentinel():
    d = dims(.082, .385, .42, .088, 1.0, 1.16, 1.405, 1.475, .155, 1.335, .245, .225, 9, (-.062, .078, .150, .018), (0, 1.26, -.15), [(.085, 1.055, .125), (.09, .93, .165), (.095, .82, .185), (.10, .71, .20), (.105, .60, .21)], 1.09, .16, .30, .135, coat_open=1, dead_coat={"coat.side": 16, "coat.fwd": -12, "coat.side2": 6, "coat.fwd2": -4, "coat.back": -20, "coat.back2": -8},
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
    return hunting("sentinel", rig, S, st)


def warden():
    d = dims(.095, .455, .495, .105, 1.17, 1.36, 1.655, 1.735, .205, 1.565, .295, .27, 11, (-.072, .092, .180, .022), (0, 1.48, -.18), [(-.01, 1.60, -.27), (-.01, 1.46, -.335), (-.01, 1.32, -.375), (-.01, 1.18, -.405), (-.01, 1.05, -.43)], 1.28, .16, .38, .17, coat_open=1, dead_coat={"coat.side": 18, "coat.fwd": -10, "coat.side2": 6, "coat.fwd2": -4, "coat.back": -20, "coat.back2": -8},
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
    return hunting("warden", rig, S, st)
