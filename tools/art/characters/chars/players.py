"""The four playable people: Kira (scout), Eli (tracker), Boden (courier), Silva (ranger). Back view first: that is what the camera sees."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *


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
    gw = garment_w(rig, .925, .665)
    T = Sculpt()
    torso(T, [(.915, .116, .100, .098, 0), (.955, .112, .096, .096, 0), (1.005, .132, .110, .112, 0), (1.075, .146, .112, .118, -.004), (1.135, .148, .098, .112, -.008), (1.185, .104, .074, .088, -.01), (1.225, .060, .054, .060, -.01)], RUSTC, gw, 12, 2, .005)
    # jacket: overlapped at the front, cream turned out along the lower front edge
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    K = Sculpt()
    K.sheet(skirt(.962, polar([(0, .102), (90, .116), (180, .100), (270, .116)]), polar([(0, .672), (90, .668), (180, .655), (270, .668)]), polar([(0, .178), (60, .198), (90, .206), (140, .200), (180, .190), (270, .206)]), ph, 5, .008, 4), RUSTC, .010, inner=dk(RUSTC, .5), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    strap(S, KC, line((5, .935), (9, .678), 6), .012, .005, dk(RUSTC, .28), .002)
    strap(S, KC, [(12, .690), (26, .688), (42, .686)], .030, .005, CREAM, .003)
    strap(S, KC, [(-52, .835), (-38, .825), (-26, .80)], .012, .004, dk(RUSTC, .22), .002)
    strap(S, KC, [(52, .835), (38, .825), (26, .80)], .012, .004, dk(RUSTC, .22), .002)
    # belt with a loose tongue
    strap(S, TC, [(a, .955) for a in range(0, 360, 30)], .042, .010, STRAP, .004, closed=True)
    buckle(S, TC, 2, .955, .056, IRON, {"hips": .5, "spine": .5}, .022)
    # collar thrown open over a dark neck cloth
    for s in (1, -1):
        strap(S, TC, line((s * 36, 1.176), (s * 9, 1.075), 7), .048, .014, CREAM, .008)
        strap(S, TC, [(s * 7, 1.055), (s * 6, .985)], .012, .004, dk(RUSTC, .25), .002)
    braces(S, TC, 44, 1.155, 38, .985, .034, STRAP, IRON, 1.085)
    satchel(S, KC, -40, .845, (.100, .100, .050), HIDE, {"hips": .82, "coat_r_1": .18}, .006, 3, IRON)
    S.add(T); S.add(K)
    # pack with the bedroll slung under it
    pack(S, (0, 1.045, -.182), (.205, .195, .120), OLIVE, lt(OLIVE, .05), STRAP, lin("#A39A86"), fl=.46)
    roll(S, (0, .893, -.178), .053, .150, ROLL, STRAP, w={"spine": .8, "chest": .2})
    # trousers, laced boots with rolled cuffs
    breeches(S, rig, [(.74, .094, .092, .100), (.62, .096, .100, .104), (.50, .098, .110, .102), (.43, .094, .108, .100), (.378, .072, .080, .082), (.34, .054, .058, .062)], SLATEC, (.60, .90, .115, .094, .096), KC, RUSTC)
    laced_boots(S, rig, .315, .054, BOOTC, .050, CREAM, CREAM, .060, .070)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.034, .034, .044), (.004, .058, .066), (.065, .068, .074), (.14, .068, .074), (.195, .070, .078), (.255, .078, .084), (.300, .074, .080), (.318, .054, .060)], RUSTC, 8, None, None, 6, .005)
            m.shell([oval(-y, a, a * 1.08, a * 1.08, 8, ph=.5) for y, a in ((.300, .044), (.297, .066), (.322, .070), (.352, .068), (.356, .044))], [CREAM, CREAM, lt(CREAM, .08), dk(CREAM, .45)], arm_w(rig))
            m.shell([oval(-y, r, r * 1.08, r * 1.08, 6, ph=.5) for y, r in ((.335, .036), (.372, .031), (.398, .026))], SLATEC_D, arm_w(rig))
            hand(m, rig, 1.0, SLATEC_D)
        S.add(arm_part(rig, k, arm))
    # neck cloth, hood on the shoulders
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.215, .000), .064, .062, lambda j: .024 + .004 * (j % 2), SLATEC, 9, 5, xf.rx(8), nk, 1.25, 3, .003)
    S.torus((0, 1.250, .004), .054, .052, lambda j: .018 + .003 * ((j + 1) % 2), dk(SLATEC, .08), 9, 4, xf.rx(-4), nk, 1.25, 5, .003)
    hood_down(S, rig, 1.178, .068, .148, .170, .075, RUSTC, CREAM_D, zf=.100, vee=.095)
    tail(S, d, (.050, .072, .066), SLATEC, .009, fringe=0, side=(1, .0, .35), fold=.012, rows=8, col2=SLATEC_D)
    hd, o, H = head(S, rig, lin("#E0A586"), lin("#CE7A5C"), lin("#7C3022"), H=.232, ear=.56, earup=6, freckles=True, brow_t=.95, frown=.25, mouth=.15, wide=1.0, eye=lin("#3A2A26"))
    kira_hair(S, o, H)
    bobble_hat(S, o, H, CREAM)
    bobble(S, o + np.array([0, 1.33, -.17]) * H, .054, lt(CREAM, .05), {"crown_1": 1.0})
    st = dict(hold="one", glider=1, tempo=1.0, stance={"h.y": -.016}, gait=dict(run=dict(arm=(2, 48)), sprint=dict(lean=18)), gaze=2)
    return rig, S, st


def sway_w(o, H, y0, y1, amt):
    """Head hair that hands over to the first hair bone towards its ends."""
    def f(p):
        t = amt * float(xf.sm(o[1] + y0 * H, o[1] + y1 * H, p[1]))
        return nw(("head", 1 - t), ("hair_1", t * .55), ("hair_2", t * .45))
    return f


def kira_hair(S, o, H):
    """Red bob pushed out by the hat: short thick locks that flick away from the neck."""
    c = lin("#7F2C20")
    hi, lo = lt(c, .12), dk(c, .16)
    w = sway_w(o, H, .55, .0, .75)
    for layer, (r0, y1, n, e) in enumerate(((.40, .02, 9, 1.34), (.44, .16, 8, 1.48))):
        for i in range(n):
            a = math.radians(66 + 228 * i / (n - 1))
            s, c_ = math.sin(a), math.cos(a)
            j = ((i * 5 + layer * 3) % 7) / 7 - .5
            rx, rz = r0 * .98, r0 * 1.16
            yy = y1 + .14 * j - .07 * max(0, -c_)
            pts = [(s * rx * .92, .74, c_ * rz * .92), (s * rx * 1.12, .46, c_ * rz * 1.10), (s * rx * 1.18, .22 + yy * .4, c_ * rz * 1.14), (s * rx * (e + .1 * j), yy, c_ * rz * (e * .95 + .1 * j))]
            lock(S, o, H, pts, (.24, .34, .30, 0), (.05, .085, .07, 0), (s, .15, c_), (c, hi, lo)[(i + layer) % 3], w)
    # fringe under the ribbing, parted to one side; two long pieces frame the face
    for x0, x1, y1, z, wd in ((.02, -.17, .60, .46, .22), (.06, .12, .665, .485, .20), (.10, .26, .585, .435, .20), (-.12, -.31, .50, .375, .20), (.26, .37, .34, .30, .19), (-.26, -.375, .30, .30, .19), (.33, .42, .10, .20, .18), (-.33, -.42, .08, .20, .18)):
        lock(S, o, H, [(x0, .82, z * .90), ((x0 + x1) / 2, .73, z * 1.02), (x1 * .98, .35 + y1 * .5, z * 1.03), (x1 * 1.08, y1, z)], (.16, .22, wd, 0), (.03, .05, .05, 0), (x1 * .9, .35, .9), hi if x1 in (.12, -.31) else c)


# ================================================================== ELI, cartographer
def eli_coat(rig, S, gw, belt, hem, rh, rt, phs, col, trim, rows=7, band=.13, edge=None, fold=.010, seed=10, gap=.0):
    """Long open coat with a trimmed hem and trimmed front edges."""
    K = Sculpt()
    g = skirt(belt, rt, hem, rh, phs, rows, fold, seed)
    for j in range(len(phs)):
        a, b = g[-3, j].copy(), g[-1, j].copy()
        g[-2, j] = b + (a - b) * band / max(np.linalg.norm(a - b), 1e-6) * np.linalg.norm(g[-1, j] - g[-3, j]) if False else b + xf.unit(a - b) * band
    K.sheet(g, lambda i, j: trim if i == rows - 2 else col, .011, inner=dk(col, .42), w=gw)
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
    gw = garment_w(rig, 1.045, .375, split=True)
    T = Sculpt()
    torso(T, [(1.03, .118, .094, .096, 0), (1.075, .112, .090, .092, 0), (1.14, .130, .102, .106, 0), (1.23, .152, .108, .116, -.004), (1.315, .160, .096, .110, -.008), (1.385, .116, .074, .088, -.01), (1.44, .060, .054, .060, -.01)], TEALC, gw, 12, 3)
    hem = polar([(12, .400), (40, .385), (90, .370), (140, .365), (172, .365), (180, .395), (188, .365), (220, .365), (270, .370), (320, .385), (348, .400)])
    K = eli_coat(rig, S, gw, 1.078, hem, polar([(12, .195), (50, .262), (90, .285), (140, .285), (180, .270), (220, .285), (270, .285), (310, .262), (348, .195)]), polar([(0, .096), (90, .118), (180, .096), (270, .118)]),
                 [13, 34, 56, 78, 100, 122, 146, 166, 180, 194, 214, 238, 260, 282, 304, 326, 347], TEALC, CREAM_D, band=.034)
    KC, TC = Cast(K), Cast(T)
    # brown tunic under the coat, seen down the whole front
    S.sheet(skirt(1.075, .090, .62, .150, range(-66, 67, 22), 4, .006, 6), BARK, .007, w=garment_w(rig, 1.045, .60))
    S.sheet(np.array([[TC.ring(p, y, .006)[0] for p in (-15, -5, 5, 15)] for y in (1.36, 1.30, 1.20, 1.09)]), BARK, .006, ref=(0, 1.2, 0), w=torso_w(rig))
    for s in (1, -1):      # lapels and chest seam
        strap(S, TC, [(s * 40, 1.372), (s * 30, 1.315), (s * 20, 1.240), (s * 15, 1.160), (s * 13, 1.095)], .032, .011, CREAM_D if s > 0 else CREAM_D, .005)
    strap(S, KC, line((180, .98), (180, .44), 7), .010, .004, dk(TEALC, .25), .001)
    strap(S, TC, line((180, 1.34), (180, 1.12), 5), .010, .004, dk(TEALC, .25), .001)
    strap(S, TC, [(a, 1.075) for a in range(0, 360, 30)], .040, .010, HIDE_D, .005, closed=True)
    buckle(S, TC, 3, 1.075, .054, lin("#A89A7E"), {"hips": .5, "spine": .5}, .024)
    # strap from the left shoulder... down to the map bag on the right hip, both sides
    strap(S, TC, [(46, 1.355), (32, 1.30), (12, 1.235), (-14, 1.17), (-42, 1.115), (-66, 1.085)], .034, .009, HIDE, .013)
    strap(S, TC, [(136, 1.355), (150, 1.30), (170, 1.235), (-168, 1.17), (-142, 1.115), (-116, 1.085)], .034, .009, HIDE, .008)
    hw = {"hips": .74, "coat_r_1": .14, "coat_b_1": .12}
    satchel(S, KC, -152, .945, (.225, .175, .070), HIDE, hw, .012, 3, IRON, flap=.62)
    c, n, _ = KC.ring(-142, .985)
    for i, (dx, dz, l, a) in enumerate(((-.060, -.030, .200, 26), (-.028, -.040, .245, 12), (-.088, -.010, .165, 38))):
        t = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), -.12])
        b = c + [dx, -.03, dz]
        map_tube(S, b, b + t * l, .0165, hw)
    satchel(S, KC, -40, .955, (.110, .135, .058), HIDE_D, {"hips": .8, "coat_r_1": .2}, .012, 3, IRON)
    c, n, _ = KC.ring(-40, 1.0)
    for dx, a in ((.0, 16), (.034, 3)):
        t = xf.unit(np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), .18]))
        map_tube(S, c + [-.012 + dx, -.02, .024], c + [-.012 + dx, -.02, .024] + t * .125, .014, {"hips": .8, "coat_r_1": .2}, n=5)
    S.add(T); S.add(K)
    breeches(S, rig, [(.92, .084, .084, .092), (.76, .084, .088, .092), (.60, .082, .090, .088), (.49, .084, .094, .086), (.41, .082, .090, .088), (.355, .062, .066, .072), (.305, .046, .050, .054)], BARK, (.76, 1.04, .112, .088, .092), KC, dk(TEALC, .1))
    laced_boots(S, rig, .295, .052, BOOTC, .049, CREAM_D, CREAM_D, .062, .067, rows=3)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.034, .034, .044), (.006, .054, .062), (.07, .060, .066), (.18, .062, .068), (.25, .066, .074), (.33, .074, .080), (.385, .070, .076), (.402, .050, .056)], TEALC, 8, None, None, 7, .005)
            # storm flap over the shoulder
            rg = [oval(-y, a, a * 1.12, a * 1.12, 8, ph=.5) for y, a in ((-.050, .034), (-.012, .066), (.050, .084), (.105, .094), (.100, .070))]
            rg[3][:, 1] += np.array([0, .012, 0, -.018, -.018, 0, .012, 0])
            m.shell(rg, [lt(TEALC, .05), TEALC, lt(TEALC, .05), dk(TEALC, .5)], lambda p: nw(("shoulder_l", .45), ("upper_arm_l", .55)))
            m.shell([oval(-y, a, a * 1.08, a * 1.08, 8, ph=.5) for y, a in ((.378, .044), (.374, .068), (.402, .073), (.436, .070), (.440, .046))], [CREAM_D, CREAM_D, lt(CREAM_D, .08), dk(CREAM_D, .45)], arm_w(rig))
            m.shell([oval(-y, r, r * 1.08, r * 1.08, 6, ph=.5) for y, r in ((.415, .036), (.455, .031), (.487, .026))], MITT, arm_w(rig))
            hand(m, rig, 1.04, MITT)
        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", .55), ("neck", .45))
    S.torus((0, 1.405, -.004), .098, .094, lambda j: .036 + .007 * (j % 2), lambda j, k: SCARF if (j + k) % 3 else lt(SCARF, .10), 10, 5, xf.rx(9) @ xf.rz(-6), nk, 1.05, 3, .005)
    S.torus((0, 1.455, .000), .078, .076, lambda j: .030 + .005 * ((j + 1) % 2), lambda j, k: lt(SCARF, .06) if (j + k) % 3 else SCARF, 9, 5, xf.rx(-4) @ xf.rz(7), nk, 1.10, 5, .004)
    # short end in front
    fg = np.array([[TC.ring(p, y, l)[0] for p in q] for y, q, l in ((1.40, (-2, 11, 24), .030), (1.33, (-3, 11, 25), .034), (1.24, (-5, 10, 26), .030), (1.15, (-6, 10, 26), .034), (1.075, (-6, 9, 25), .044))])
    S.sheet(fg, lambda i, j: SCARF if (i + j) % 2 else dk(SCARF, .08), .012, ref=(0, 1.2, 0), w=lambda p: nw(("chest", float(xf.sm(1.08, 1.22, p[1]))), ("spine", 1 - float(xf.sm(1.08, 1.22, p[1])))), top=True)
    A = Sculpt()
    tail(A, d, (.085, .125, .135), SCARF, .012, fringe=4, flen=.055, side=(1, .06, -.10), fold=.017, col2=SCARF_D)
    AC = Cast(A)
    for uv in ([(-.030, .000), (0, .034), (.030, .000)], [(-.030, -.034), (0, .000), (.030, -.034)]):        # his mark: two ridges
        stroke(A, AC, uv, .010, CREAM_D, -.113, 1.065, lift=.004, front=-1)
    S.add(A)
    hd, o, H = head(S, rig, lin("#DDA283"), lin("#C97B60"), lin("#2B2325"), H=.236, ear=.50, earup=9, brow_t=1.15, frown=.15, wide=.96, jaw=1.0, mouth=-.1, eye=lin("#33272A"))
    eli_hair(S, o, H)
    st = dict(hold="one", glider=1, tempo=1.10, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.065, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .09, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.024), run=dict(arm=(2, 44), lean=9), sprint=dict(lean=16, arm=(4, 60))))
    return rig, S, st


def eli_hair(S, o, H):
    """Dark, uncombed, cut short at the neck; the top stands up in broken planes."""
    c = lin("#2C2526")
    hi, lo = lt(c, .20), dk(c, .10)
    scalp(S, o, H, c, .86, .20, 1.08, side=.56)
    w = sway_w(o, H, .50, .05, .35)
    for layer, (y0, y1, r, n) in enumerate(((.62, .02, .45, 8), (.86, .26, .49, 8))):
        for i in range(n):
            a = math.radians(82 + 196 * i / (n - 1))
            s, k = math.sin(a), math.cos(a)
            j = ((i * 4 + layer * 2) % 5) / 5 - .4
            lock(S, o, H, [(s * .34, y0 + .12, k * .42), (s * r * .98, y0 * .66 + y1 * .34, k * r * 1.14), (s * r * (1.0 + .14 * layer), y1 + .10 * j, k * r * (1.12 + .12 * layer))], (.22, .32, 0), (.04, .085, 0), (s, .3, k), (c, hi, lo)[(i + layer) % 3], w)
    # crown: blown up and forward from the back
    for a, l, up, col in ((175, .52, .16, c), (-140, .52, .18, hi), (140, .50, .14, c), (-100, .46, .16, lo), (100, .48, .20, hi), (-62, .46, .14, c), (62, .46, .12, c), (-150, .30, .24, lo), (155, .30, .26, c)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .04, 1.05, .04 + k * .04), (s * .24, 1.10, k * .28), (s * .38, 1.02 - l * .15, k * .43), (s * (.42 + up * .7), 1.0 - l * .45 + up * .25, k * (.50 + up * .7))], (.18, .32, .30, 0), (.04, .08, .07, 0), (s * .6, 1, k * .6), col)
    # fringe falls over one eye brow
    for x0, x1, y1, z, wd in ((.10, -.16, .60, .475, .22), (.12, .06, .63, .50, .20), (.12, .22, .56, .465, .21), (.06, -.30, .50, .39, .20), (.14, .35, .42, .33, .18), (.02, -.37, .32, .27, .16), (.12, .39, .22, .20, .14)):
        lock(S, o, H, [(x0, 1.05, .12), (x0 * .4 + x1 * .6, 1.0, .36), (x1, .64 + y1 * .28, z * 1.04), (x1 * 1.02 - .03, y1, z)], (.14, .24, wd, 0), (.04, .07, .05, 0), (x1 * .8, .5, .9), hi if x1 in (.06, -.30) else c)


# ================================================================== BODEN, mechanic
def courier():
    # the spanner on the pack swings from the scarf chain
    sc = [(.085, .985, -.385), (.088, .930, -.388), (.090, .875, -.390), (.091, .820, -.392), (.092, .765, -.394)]
    d = dims(.095, .390, .425, .118, 1.000, 1.165, 1.430, 1.500, .228, 1.340, .262, .242, 16, (-.074, .096, .176, .023), (0, 1.235, -.115), sc, 1.045, .660, .27, .18,
             calm=.30, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15), grip=.085, hand_s=1.36)
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, 1.010, .66)
    T = Sculpt()
    torso(T, [(.995, .178, .144, .146, 0), (1.045, .172, .140, .142, 0), (1.11, .196, .158, .160, 0), (1.21, .232, .164, .174, -.004), (1.30, .240, .146, .166, -.008), (1.375, .182, .110, .130, -.012), (1.435, .090, .074, .082, -.012)], GOLD, gw, 12, 4, .006)
    ph = [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)]
    K = Sculpt()
    K.sheet(skirt(1.052, polar([(0, .144), (90, .175), (180, .146), (270, .175)]), polar([(0, .668), (90, .665), (180, .652), (270, .665)]), polar([(0, .216), (60, .256), (90, .268), (140, .262), (180, .240), (270, .268)]), ph, 5, .009, 9), GOLD, .013, inner=dk(GOLD, .5), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    strap(S, KC, line((4, 1.02), (7, .675), 7), .013, .005, dk(GOLD, .28), .002)
    strap(S, TC, line((4, 1.36), (4, 1.07), 6), .013, .005, dk(GOLD, .28), .002)
    for y in (1.315, 1.215, 1.125):
        p, n, w = TC.ring(-4, y, .006)
        S.block(p, (.020, .020, .012), HIDE_D, w=w)
    for s in (1, -1):         # chest pocket flap, side pockets
        strap(S, TC, [(s * 26, 1.262), (s * 38, 1.262)], .040, .009, dk(GOLD, .10), .003)
        strap(S, KC, [(s * 60, .895), (s * 46, .872), (s * 36, .840)], .014, .005, dk(GOLD, .22), .002)
        strap(S, TC, [(s * 40, 1.408), (s * 26, 1.350), (s * 10, 1.275)], .056, .016, lt(GOLD, .08), .004)
    strap(S, TC, [(a, 1.045) for a in range(0, 360, 30)], .056, .012, STRAP, .005, closed=True)
    buckle(S, TC, 2, 1.045, .074, IRON, {"hips": .5, "spine": .5}, .028)
    braces(S, TC, 46, 1.375, 38, 1.075, .044, STRAP, IRON, 1.265)
    # tool pouch and a spanner at the right hip, a spare pouch at the back
    satchel(S, KC, -40, .885, (.140, .130, .065), HIDE, {"hips": .82, "coat_r_1": .18}, .010, 3, IRON)
    p, n, w = KC.ring(-37, 1.03)
    spanner(S, p + n * .030 + [0, .045, 0], .20, {"hips": .82, "spine": .18}, IRON, xf.ry(-37) @ xf.rz(6))
    satchel(S, KC, 128, .945, (.115, .095, .055), HIDE_D, {"hips": .82, "coat_l_1": .10, "coat_b_1": .08}, .006, -3, IRON)
    S.add(T); S.add(K)
    # the pack: grey roll on top, olive bag, a big spanner hung from it
    roll(S, (0, 1.330, -.268), .082, .205, ROLL, STRAP, straps=(-.48, .48), n=10)
    pack(S, (0, 1.135, -.250), (.330, .270, .165), OLIVE_D, OLIVE, STRAP, lin("#A7A296"), fl=.52, xs=.30)
    cw = lambda p: nw(*[("scarf_%d" % (i + 1), v) for i, v in enumerate(np.clip([1 - (.985 - p[1]) / .055, 1 - abs(.930 - p[1]) / .055, 1 - abs(.875 - p[1]) / .055, (.875 - p[1]) / .055], 0, 1))]) if p[1] < .984 else {"scarf_1": 1.0}
    S.pole([(.085, 1.03, -.350), (.085, 1.005, -.372), (.085, .965, -.388)], [.008, .008, .008], STRAP, 4, lambda p: BACK if p[1] > .99 else {"scarf_1": 1.0})
    spanner(S, (.086, .985, -.392), .235, cw, lt(IRON, .10))
    # work trousers with cargo pockets
    breeches(S, rig, [(.92, .126, .128, .134), (.76, .124, .134, .134), (.60, .118, .136, .128), (.49, .118, .136, .124), (.42, .112, .124, .120), (.372, .086, .092, .098), (.325, .066, .070, .076)], NIGHT, (.74, 1.02, .182, .134, .138), KC, dk(GOLD, .1), jit=.009)
    q = Sculpt()
    for s in (1, -1):
        b = Sculpt()
        b.block((s * (.118 + .122), .655, -.004), (.030, .120, .115), dk(NIGHT, .06), None, .008)
        b.block((s * (.118 + .128), .705, -.004), (.030, .035, .122), lt(NIGHT, .08), None, .006)
        k = "l" if s > 0 else "r"
        b.weigh(0, {"upper_leg_" + k: 1.0})
        q.add(b)
    S.add(q)
    laced_boots(S, rig, .315, .076, BOOTC, .072, CREAM_D, CREAM_D, .078, .098, rows=3, hi=.110, instep=1.12)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.050, .042, .054), (-.016, .070, .082), (.050, .084, .094), (.13, .090, .098), (.20, .089, .096), (.26, .088, .095), (.30, .074, .080)], GOLD, 9, None, None, 8, .007)
            m.shell([oval(-y, a, a * 1.06, a * 1.06, 9, ph=.5) for y, a in ((.262, .062), (.256, .095), (.290, .102), (.325, .099), (.330, .062))], [lt(GOLD, .10), lt(GOLD, .10), lt(GOLD, .14), dk(GOLD, .45)], arm_w(rig))
            # dark knitted sleeve, work gloves with a strap
            m.shell([oval(-y, r, r * 1.05, r * 1.05, 8, ph=.5) for y, r in ((.30, .062), (.36, .060), (.42, .054))], NIGHT_D, arm_w(rig))
            m.shell([oval(-y, r, r * 1.06, r * 1.06, 8, ph=.5) for y, r in ((.398, .048), (.394, .066), (.432, .066), (.470, .054), (.505, .040))], [SLATEC, lt(SLATEC, .06), SLATEC, SLATEC], arm_w(rig))
            m.shell([oval(-y, r, r * 1.06, r * 1.06, 8, ph=.5) for y, r in ((.440, .058), (.440, .066), (.462, .063), (.462, .052))], STRAP_D, arm_w(rig))
            hand(m, rig, 1.36, MITT)
        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.440, .002), .090, .088, lambda j: .034 + .006 * (j % 2), NIGHT, 9, 5, xf.rx(10), nk, 1.15, 3, .005)
    S.torus((0, 1.485, .006), .076, .074, lambda j: .024 + .004 * ((j + 1) % 2), lt(NIGHT, .10), 9, 4, xf.rx(-4), nk, 1.2, 5, .004)
    S.sheet(np.array([[TC.ring(p, y, l)[0] for p in q] for y, q, l in ((1.43, (-26, 0, 26), .030), (1.37, (-22, 0, 22), .034), (1.31, (-8, 0, 8), .026))]), NIGHT, .010, ref=(0, 1.3, 0), w={"chest": 1.0}, top=True)
    hood_down(S, rig, 1.405, .098, .225, .218, .050, GOLD, GOLD_D, zf=.145, vee=.10, puff=1.25)
    hd, o, H = head(S, rig, lin("#D59A78"), lin("#BF6F54"), lin("#33272A"), H=.246, ear=.44, earup=10, brow_t=1.6, frown=.45, brow_y=-.012, wide=1.04, jaw=1.14, neck_r=.060, mouth=.1, eye=lin("#2E2324"))
    boden_hair(S, o, H)
    st = dict(hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, stance={"fB.x": .07, "aB.abd": 19, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 22, "aR.abd": 19, "h.x": -.055, "fL.x": .14, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=21, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=24, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, lean=10, elbow=(66, 20)),
                        sprint=dict(abd=24, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, lean=17, elbow=(74, 22))),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return rig, S, st


def boden_hair(S, o, H):
    c = lin("#33282A")
    hi, lo = lt(c, .16), dk(c, .10)
    scalp(S, o, H, c, .90, .26, 1.07, side=.58)
    for layer, (y0, y1, n) in enumerate(((.60, .18, 8), (.84, .40, 7))):
        for i in range(n):
            a = math.radians(88 + 184 * i / (n - 1))
            s, k = math.sin(a), math.cos(a)
            lock(S, o, H, [(s * .33, y0 + .12, k * .42), (s * .44, y0 * .6 + y1 * .4, k * .53), (s * .455, y1 + .05 * ((i * 3) % 4 - 1.5), k * .555)], (.22, .32, 0), (.04, .07, 0), (s, .3, k), (c, hi, lo)[(i + layer) % 3])
    for a, l, col in ((180, .40, c), (-145, .40, hi), (145, .40, lo), (-105, .36, c), (105, .36, hi), (-65, .34, lo), (65, .34, c)):
        r = math.radians(a)
        s, k = math.sin(r), math.cos(r)
        lock(S, o, H, [(s * .03, 1.05, .10 + k * .04), (s * .22, 1.09, k * .26 + .04), (s * .37, .98, k * .42), (s * .46, 1.0 - l * .65, k * .53)], (.18, .30, .30, 0), (.04, .075, .06, 0), (s * .6, 1, k * .6), col)
    for x0, x1, y1, z in ((.06, -.20, .80, .40), (.08, .06, .82, .44), (.08, .24, .78, .40), (.02, -.33, .66, .27), (.10, .35, .64, .26)):      # swept off the forehead
        lock(S, o, H, [(x1 * .9, y1, z), (x1 * .85, y1 + .14, z * .98), (x1 * .7, 1.10, z * .55), (x1 * .5, 1.10, -.05)], (.18, .26, .24, 0), (.03, .06, .06, 0), (x1 * .5, .9, .5), hi if x1 in (.06, -.33) else c)
    beard(S, o, H, c, 1.10, .20, .50, 1.0)


# ================================================================== SILVA, guide
def ranger():
    # one end of the shawl is thrown back over the left shoulder
    sc = [(.098, 1.470, -.080), (.142, 1.370, -.165), (.158, 1.245, -.192), (.166, 1.115, -.206), (.172, .985, -.215)]
    d = dims(.085, .415, .440, .082, 1.030, 1.190, 1.445, 1.515, .146, 1.375, .250, .232, 12, (-.060, .078, .148, .021), (0, 1.215, -.115), sc, 1.115, .385, .275, .140, coat_open=1,
             calm=.40, scarf_sim=dict(k=9.0, k2=6.0, damp=2.6, grav=9.8, drag=.9, quad=.26, flut=1.0),
             hair_1=(0, 1.520, -.142), hair_2=(.004, 1.375, -.192), hair_3=(.006, 1.225, -.200), hair_4=(.004, 1.075, -.196), hair_tip=(0, .930, -.190),
             hair_sim=dict(k=8.0, k2=5.0, damp=5.0, grav=9.8, drag=.4, quad=.11, flut=.55, r=.165))
    rig = Human(d)
    S = Sculpt()
    COAT, COAT_D = lin("#B7A283"), lin("#97846A")
    gw = garment_w(rig, 1.085, .385, split=True)
    T = Sculpt()
    torso(T, [(1.065, .112, .092, .094, 0), (1.115, .105, .087, .090, 0), (1.17, .120, .098, .102, 0), (1.26, .138, .106, .112, -.004), (1.34, .146, .092, .106, -.008), (1.40, .106, .070, .084, -.01), (1.46, .056, .050, .056, -.01)], COAT, gw, 12, 5)
    # wraps over to one side: the front opens only below the hip, and hangs longer at the sides
    hem = polar([(6, .500), (30, .430), (60, .385), (90, .375), (140, .390), (180, .395), (220, .390), (270, .375), (300, .385), (330, .430), (354, .500)])
    K = eli_coat(rig, S, gw, 1.118, hem, polar([(6, .180), (40, .240), (70, .272), (90, .282), (140, .272), (180, .252), (220, .272), (270, .282), (290, .272), (320, .240), (354, .180)]), polar([(0, .092), (90, .110), (180, .094), (270, .110)]),
                 [8, 26, 46, 68, 90, 112, 136, 158, 180, 202, 224, 248, 270, 292, 314, 334, 352], COAT, COAT, band=.030)
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.112, .088, .60, .152, range(-60, 61, 20), 4, .006, 6), BARK, .007, w=garment_w(rig, 1.085, .58))
    strap(S, KC, line((180, 1.02), (180, .42), 7), .009, .004, dk(COAT, .22), .001)
    for s in (1, -1):
        strap(S, KC, line((s * 74, 1.03), (s * 80, .44), 7), .009, .004, dk(COAT, .18), .001)
    strap(S, TC, [(16, 1.33), (10, 1.24), (4, 1.14)], .012, .005, dk(COAT, .22), .002)
    # broad belt wound twice, its end hanging at the right
    strap(S, TC, [(a, 1.128) for a in range(0, 360, 30)], .034, .010, HIDE, .004, closed=True)
    strap(S, TC, [(a, 1.098) for a in range(0, 360, 30)], .030, .012, HIDE_D, .005, closed=True)
    buckle(S, TC, 8, 1.115, .058, lin("#A39478"), {"hips": .5, "spine": .5}, .026)
    strap(S, KC, line((-24, 1.075), (-20, .80), 6), .022, .007, HIDE_D, .012)
    satchel(S, KC, -46, .985, (.105, .150, .055), HIDE, {"hips": .82, "coat_r_1": .18}, .008, 4, IRON)
    strap(S, TC, [(-132, 1.36), (-150, 1.30), (-172, 1.235), (166, 1.175), (146, 1.135)], .030, .008, HIDE_D, .008)
    satchel(S, KC, -146, .955, (.170, .180, .070), OLIVE, {"hips": .76, "coat_r_1": .10, "coat_b_1": .14}, .012, -3, IRON, flap=.55)
    satchel(S, KC, 142, .975, (.095, .110, .050), HIDE, {"hips": .82, "coat_l_1": .08, "coat_b_1": .10}, .006, -3, IRON)
    S.add(T); S.add(K)
    # cream shoulder cape, plum shawl wound over it
    ph = [i * 360 / 16 for i in range(16)]
    cy = polar([(0, 1.285), (40, 1.255), (90, 1.225), (140, 1.250), (180, 1.275), (220, 1.250), (270, 1.225), (320, 1.255)])
    cg = np.zeros((4, 16, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(((1.400, .100, .080), (1.360, .160, .112), (1.315, .198, .138), (None, .236, .170))):
            f = .006 * (1 if j % 2 else -1) * i
            cg[i, j] = [math.sin(r) * (rx + f), cy(a) if y is None else y, math.cos(r) * (rz + f) - .012]
    C = Sculpt()
    C.sheet(cg, lt(COAT, .06), .010, closed=True, inner=dk(COAT, .4), w=cape_w(rig, 1.37, .62))
    S.add(C)
    rg = rnd(9)
    sy = polar([(0, 1.300), (45, 1.325), (90, 1.320), (135, 1.315), (180, 1.330), (225, 1.315), (270, 1.320), (315, 1.330)])
    sh = np.zeros((4, 16, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(((1.480, .076, .074), (1.445, .160, .128), (1.390, .212, .166), (None, .236, .184))):
            f = .009 * (1 if (j + i) % 2 else -1) * min(i, 2)
            sh[i, j] = [math.sin(r) * (rx + f), (sy(a) if y is None else y) + (rg.uniform(-.006, .006) if i else 0), math.cos(r) * (rz + f) - .012]
    S.sheet(sh, lambda i, j: PLUMC if (i * 2 + j) % 3 else lt(PLUMC, .10), .014, closed=True, inner=dk(PLUMC, .4), w=cape_w(rig, 1.40, .55))
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, 1.455, .002), .088, .086, lambda j: .034 + .007 * (j % 2), lambda j, k: PLUMC if (j + k) % 3 else lt(PLUMC, .12), 10, 5, xf.rx(10) @ xf.rz(5), nk, 1.05, 3, .005)
    S.torus((0, 1.495, .004), .070, .068, lambda j: .024 + .004 * ((j + 1) % 2), lt(PLUMC, .06), 9, 4, xf.rx(-3) @ xf.rz(-5), nk, 1.15, 5, .004)
    # the short end in front
    fp = [(.050, 1.40, .148), (.062, 1.31, .172), (.070, 1.20, .164), (.078, 1.09, .160), (.086, .99, .178), (.092, .915, .192)]
    fw = [.075, .088, .082, .084, .078, .040]
    fg = np.array([[np.array(p) + [u * wd, -abs(u) * .010, -.018 * abs(u) + (.006 if i % 2 else -.004) * (1 if u else -1)] for u in (-.5, 0, .5)] for i, (p, wd) in enumerate(zip(fp, fw))])
    S.sheet(fg, lambda i, j: PLUMC if (i + j) % 2 else lt(PLUMC, .09), .012, ref=(0, 1.2, 0), top=True,
            w=lambda p: nw(("chest", float(xf.sm(1.16, 1.30, p[1]))), ("spine", (1 - float(xf.sm(1.16, 1.30, p[1]))) * float(xf.sm(1.02, 1.12, p[1]))), ("hips", 1 - float(xf.sm(1.02, 1.12, p[1])))))
    A = Sculpt()
    tail(A, d, (.090, .112, .100), PLUMC, .012, fringe=0, side=(1, .10, -.12), fold=.016, col2=lt(PLUMC, .10))
    AC = Cast(A)
    for uv in ([(-.024, .0), (0, .030), (.024, .0)], [(0, .030), (0, -.034)]):        # the guide's mark
        stroke(A, AC, uv, .009, lin("#8E5A63"), .169, 1.045, lift=.004, front=-1)
    S.add(A)
    breeches(S, rig, [(.94, .080, .080, .088), (.78, .082, .086, .090), (.62, .082, .088, .086), (.51, .084, .090, .086), (.42, .080, .088, .088), (.355, .058, .062, .068), (.300, .044, .048, .052)], lin("#4E3E3A"), (.78, 1.08, .106, .086, .090), KC, dk(COAT, .15))
    laced_boots(S, rig, .295, .050, BOOTC, .047, CREAM_D, lin("#4A3A33"), .058, .061, rows=3)
    for k in "lr":
        def arm(m):
            sleeve(m, rig, [(-.034, .030, .040), (.006, .048, .056), (.07, .055, .062), (.18, .058, .064), (.25, .062, .070), (.32, .070, .076), (.365, .068, .074), (.382, .048, .054)], COAT, 8, None, None, 7, .004)
            m.shell([oval(-y, a, a * 1.08, a * 1.08, 8, ph=.5) for y, a in ((.348, .044), (.344, .068), (.376, .073), (.414, .071), (.418, .044))], [lt(COAT, .12), lt(COAT, .12), lt(COAT, .16), dk(COAT, .45)], arm_w(rig))
            m.shell([oval(-y, r, r * 1.08, r * 1.08, 6, ph=.5) for y, r in ((.39, .034), (.44, .030), (.485, .025))], MITT, arm_w(rig))
            hand(m, rig, 1.0, MITT)
        S.add(arm_part(rig, k, arm))
    hd, o, H = head(S, rig, lin("#DEA586"), lin("#CB7C63"), lin("#6F6A72"), H=.232, ear=.56, earup=10, brow_t=1.0, frown=.35, wide=.96, jaw=.98, eye=lin("#3B3238"))
    silva_hair(S, hd, o, H, d)
    st = dict(port=dict(x=-.22, y=-.38, z=.46, yaw=52, pitch=34, roll=-10, fast=dict(x=-.25, y=-.29, pitch=20, yaw=46)), glider=1, tempo=1.12, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .05}, idle={"h.x": -.060, "h.roll": -4, "spine.roll": 3, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .10},
              gait=dict(walk=dict(arm=(0, 24), roll=3, bob=.022, clean=1, lean=3), run=dict(arm=(4, 38), lean=8, clean=6), sprint=dict(lean=14)), cy0=0)
    return rig, S, st


def silva_hair(S, skull, o, H, d):
    """Silver hair drawn back in broad planes into a heavy plait that hangs to the waist."""
    c, lo, hi = SILVER, SILVER_D, lt(SILVER, .15)
    combed(S, skull, o, H, c, (.53, -.52), lift=(.004, .046, .072, .074, .062, .032))
    S.blob(o + np.array([0, .53, -.545]) * H, np.array([.19, .17, .13]) * H, lt(c, .06), 7, 4, {"head": 1.0}, smooth=False)
    P_ = [np.array(d["hair_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["hair_tip"])]
    seg = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P_[:-1], P_[1:])])])

    def wf(p):
        t = min(((np.linalg.norm(p - (P_[i] + (P_[i + 1] - P_[i]) * u)), i + u) for i in range(4) for u in np.linspace(0, 1, 9)), key=lambda a: a[0])[1]
        w = {"hair_1": 1.0}
        for i in (1, 2, 3):
            k = float(xf.sm(i - .5, i + .5, t))
            if k > 0:
                w = wmix(w, {"hair_%d" % (i + 1): 1.0}, k)
        h = float(xf.sm(.28, .02, t))
        return wmix(w, {"head": 1.0}, h) if h > 0 else w
    braid(S, [P_[0] + [0, .03, .012]] + P_[1:], .092, .040, c, wf, 11, .58, SCARF_D, .955)
    # loose strands at the temples, one longer
    for x0, x1, y1, z, wd in ((.06, .25, .68, .43, .14), (.02, -.24, .72, .43, .13), (.12, .37, .20, .29, .12), (-.02, -.37, .34, .29, .11)):
        lock(S, o, H, [(x0, 1.05, .20), (x0 * .4 + x1 * .62, .96, .38), (x1, .60 + y1 * .32, z * 1.03), (x1 * 1.04, y1, z)], (.12, .20, wd, 0), (.03, .055, .045, 0), (x1, .5, .9), hi if x1 > 0 else c)
