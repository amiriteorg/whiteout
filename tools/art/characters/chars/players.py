"""The four playable people: Kira (scout), Eli (tracker), Boden (courier), Silva (ranger). Back view first: that is what the camera sees."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from . import heads, hair, cloth, wander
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


# ================================================================== what the four have in common
FUR = lin("#BDB19C")
fold2 = lambda c, t=.11: (lambda j, k: (warm if (j + k) % 2 else cool)(c, t))


def chains(plan, sc, sb, hook, size, hair_=()):
    """Everything on this person that swings: six tails, both ends of the scarf, loose hair, the lantern."""
    a = dict(name="scarf", parent="chest", cloth="scarf", own=True, joints=sc[:4], tip=sc[4])
    b = dict(name="scarf_b", parent="chest", cloth="scarf", joints=sb[:4], tip=sb[4], k=8.0)
    return a, b, wander.skirt_trails(plan) + [a, b] + list(hair_) + [wander.lamp_trail(hook, size)]


def scarf(S, a, b, y, r, col, mark, wa, wb, z=0.0, th=1.0, front=None, tone=.10):
    """Two thick turns round the neck, a tucked end in front, both ends thrown back. y, r: height and radius of the lower turn."""
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    S.torus((0, y, z), r, r * .98, lambda j: (.040 + .011 * (j % 2)) * th, fold2(col), 10, 6, xf.rx(10) @ xf.rz(6), nk, 1.10, 3, .006)
    S.torus((0, y + .038 * th, z - .004), r * .82, r * .82, lambda j: (.027 + .007 * ((j + 1) % 2)) * th, fold2(lt(col, .05)), 10, 5, xf.rx(9) @ xf.rz(-8), nk, 1.15, 5, .004)
    wander.streamer(S, a, wa, col, mark, [(0, .5, -1), (.25, .3, -1), (.25, 0, -1), (.2, 0, -1), (.2, 0, -1)], .085, seed=3)
    wander.streamer(S, b, wb, dk(col, tone), mark, [(0, .6, -1), (.1, .4, -1), (.1, 0, -1), (.1, 0, -1), (.1, 0, -1)], .075, seed=6, rows=12)
    if front:
        g = np.array([[np.array([.030 + u * wd, yy, zz - 1.2 * abs(u) * .03]) for u in (-.5, 0, .5)] for yy, zz, wd in front])
        S.sheet(g, fold2(col), .014, ref=(0, front[1][0] - .08, 0), top=True, w={"chest": 1.0}, edge=lt(col, .22))


def belt_of(S, TC, y, wid=.034, col=STRAP, metal=PEWTER, size=.050, phi=4, lift=.009):
    strap(S, TC, [(a, y) for a in range(0, 360, 24)], wid, .012, col, lift, closed=True, edge=lt(col, .2))
    cloth.buckle(S, TC, phi, y, size, metal, {"hips": .5, "spine": .5}, lift + .017, 1.1)


# ================================================================== KIRA, scout
def scout():
    sc = [(.082, 1.215, -.078), (.168, 1.105, -.172), (.198, .850, -.226), (.206, .595, -.246), (.212, .345, -.262)]
    sb = [(.044, 1.225, -.094), (.128, 1.140, -.204), (.150, .955, -.304), (.158, .760, -.326), (.166, .565, -.340)]
    plan = wander.skirt_plan(.952, polar([(0, .106), (90, .120), (180, .104), (270, .120)]), (.485, .425, .385), (.205, .248, .250), .160, 4)
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.034, 1.365, -.108), (.042, 1.300, -.138), (.048, 1.236, -.158)], tip=(.054, 1.172, -.170), k=30.0)
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.052, 1.368, -.106), (-.064, 1.308, -.132), (-.074, 1.248, -.150)], tip=(-.082, 1.188, -.160), k=26.0)
    hook = np.array([-.128, .945, -.302])
    a, b, tr = chains(plan, sc, sb, hook, .56, (kb, kc))
    pk = [((-.130, 1.136, -.226), (.130, 1.136, -.226), .066), ((-.050, 1.03, -.213), (.050, 1.03, -.213), .100), ((-.050, .945, -.213), (.050, .945, -.213), .100)]
    d = dims(.085, .315, .345, .080, .835, .985, 1.195, 1.265, .134, 1.140, .205, .190, 15, (-.060, .076, .142, .020), (.0, .900, -.115), sc, .955, .415, .235, .13, coat_open=1,
             calm=.30, scarf_sim=dict(k=16.0, k2=9.0, damp=2.6, grav=9.8, drag=1.0, quad=.50, flut=1.0),
             hair_1=(0, 1.36, -.085), hair_2=(0, 1.30, -.135), hair_tip=(0, 1.215, -.165), hair_sim=dict(k=70.0, k2=30.0, damp=4.0, grav=9.8, drag=2.4, flut=.6),
             crown_1=(0, 1.525, -.035), crown_tip=(0, 1.605, -.055), pack=pk, trails=tr, thigh_r=.090, shin_r=.075)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, .925, .415, split=True)
    T = Sculpt()
    cloth.body(T, [(.915, .122, .104, .102), (.955, .114, .098, .098), (1.005, .142, .118, .120), (1.075, .152, .118, .124), (1.135, .152, .102, .118), (1.185, .106, .078, .092), (1.225, .062, .054, .062)], [(.972, 1.030, 1, .0065)], RUSTC, gw, 14, 2, .0035)
    K = wander.coat_tails(S, plan, RUSTC, CREAM, dk(RUSTC, .50), gw, .044, lt(RUSTC, .42), .012, 4)
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(.952, .096, .52, .135, range(-60, 61, 20), 4, .008, 6), lambda i, j: (warm if (i + j) % 2 else cool)(SLATEC_D, .05), .008, w=garment_w(rig, .925, .52))
    cloth.pocket(S, KC, 40, .800, (.088, .088), RUSTC, .36, gw, button=OLDBRASS)
    for q in (0, 1):
        p, n, w = TC.ring(3, 1.055 - .052 * q, .010)
        S.block(p, (.015, .015, .007), OLDBRASS, None, .004, w=w)
    strap(S, TC, line((10, 1.085), (8, .985), 6), .012, .004, warm(RUSTC, .05), .002, edge=lt(RUSTC, .22))
    belt_of(S, TC, .953, .036, STRAP, PEWTER, .050)
    strap(S, KC, line((-112, .935), (-116, .76), 5), .022, .006, STRAP, .014, edge=lt(STRAP, .2))
    hp = lambda k: {"hips": .84, "coat_%s_1" % k: .16}
    cloth.satchel(S, KC, -48, .850, (.112, .112, .054), HIDE, hp("r"), .008, 4)
    cloth.satchel(S, KC, -94, .862, (.088, .095, .048), HIDE_D, hp("r"), .010, -4)
    cloth.satchel(S, KC, 84, .862, (.095, .100, .050), HIDE, hp("l"), .010, 4)
    S.add(T)
    cloth.braces(S, TC, (62, 1.130), (44, .985), .030, STRAP, PEWTER, 1.060)
    # a canvas pack, the bedroll on it, the lantern at its corner
    wander.rucksack(S, (0, .980, -.216), (.228, .215, .138), OLIVE, ROLL, STRAP, PEWTER, .055, .138, .27)
    wander.lamp(S, hook, .56)
    # shearling over the shoulders
    cw = cape_w(rig, 1.165, .55)
    e1 = polar([(0, 1.078), (45, 1.055), (90, 1.028), (135, 1.052), (180, 1.075), (225, 1.052), (270, 1.028), (315, 1.055)])
    wander.mane(S, cw, [[(1.200, .070, .060), (1.172, .122, .092), (1.128, .172, .122), (e1, .206, .142)], [(1.222, .066, .062), (1.200, .108, .090), (1.158, .150, .114)]], CREAM, 20, 7, .026, .018, amt=.07)
    scarf(S, a, b, 1.222, .084, SLATEC, CREAM_D, (.070, .105, .145, .170, .185), (.065, .090, .120, .138, .142), th=.90, front=((1.205, .108, .085), (1.145, .138, .105), (1.075, .134, .085), (1.02, .124, .04)))
    cloth.trousers(S, rig, [(.74, .096, .099), (.645, .104, .109), (.545, .092, .101), (.500, .104, .114), (.455, .092, .102), (.405, .110, .121), (.360, .094, .102), (.336, .062, .068), (.320, .050, .055)], [], SLATEC, (.60, .90, .118, .096, .098), KC, None, 8, 6, .005)
    cloth.boots(S, rig, .312, .058, BOOTC, .059, rows=0, cuffcol=CREAM, cuff_h=.086, cuff_r=.067, cuff_th=.022, fur=.010, sth=.030, recess=.008)
    wander.boot_straps(S, rig, [(.112, .065), (.162, .062), (.212, .063)])
    wander.tread(S, rig, .059, dk(BOOTC, .45), .010)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .034, .044), (.004, .060, .068), (.070, .075, .081), (.135, .066, .073), (.168, .074, .082), (.200, .064, .072), (.240, .078, .084), (.262, .070, .076), (.276, .050, .056)], [], RUSTC, 8, 6, .0045)
            cloth.cuff(m, arm_w(rig), .232, .312, .066, CREAM, .024, 12, jit=.003, fur=.014)
            cloth.glove(m, rig, 1.06, SLATEC_D, flare=.045, long=.092)
            wander.bracers(m, rig, (.326, .356), (.050, .046), HIDE_D, PEWTER, .016)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "scout")
    hair.kira(S, hd, o, H)
    RED = lin("#6F2E22")
    for c, sd in ((kb, 1), (kc, -1)):          # strands that will not stay under the hat
        J, nm = wander.chain_of(c)
        hair.loose(S, J, wander.along(J, nm), RED, [(-.026 * sd, -.052 * sd, -.05, .92, .060, -.8), (.020 * sd, .048 * sd, -.05, 1.0, .062, .4), (0, -.006 * sd, 0, 1.18, .056, 1), (.036 * sd, .080 * sd, .05, .78, .040, .8)], .024)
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
    K.sheet(g, cloth.planes(col, seed, .060, {rows - 2: trim}), .013, inner=dk(col, .42) if lining is None else lining, w=gw, edge=lt(trim, .18))
    for q, s in ((0, 1), (-1, -1)):          # facing along the front edges, turned out a little
        e = g[:, q]
        t = np.array([xf.unit(np.cross([0, 1, 0], [p[0], 0, p[2]])) * s for p in e])
        o = np.array([xf.unit([p[0], 0, p[2]]) for p in e])
        ff = np.stack([e - t * .004 + o * .008, e + t * .026 + o * .006], 1)
        K.sheet(ff if s > 0 else ff[:, ::-1], trim, .007, ref=(0, e[:, 1].mean(), 0), w=gw)
    return K


def tracker():
    sc = [(.098, 1.445, -.085), (.205, 1.322, -.205), (.242, 1.012, -.268), (.250, .700, -.292), (.256, .390, -.308)]
    sb = [(.052, 1.455, -.108), (.155, 1.365, -.242), (.182, 1.150, -.360), (.192, .920, -.388), (.202, .690, -.403)]
    plan = wander.skirt_plan(1.075, polar([(0, .102), (90, .124), (180, .102), (270, .124)]), (.460, .385, .340), (.245, .298, .305), .195, 9)
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.030, 1.615, -.132), (.036, 1.555, -.158), (.040, 1.497, -.172)], tip=(.044, 1.440, -.180), k=34.0)
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.055, 1.620, -.128), (-.068, 1.566, -.150), (-.078, 1.512, -.162)], tip=(-.086, 1.460, -.168), k=34.0)
    hook = np.array([-.152, 1.085, -.350])
    a, b, tr = chains(plan, sc, sb, hook, .64, (kb, kc))
    pk = [((-.155, 1.326, -.263), (.155, 1.326, -.263), .078), ((-.060, 1.185, -.250), (.060, 1.185, -.250), .117), ((-.060, 1.085, -.250), (.060, 1.085, -.250), .117)]
    d = dims(.085, .400, .430, .084, 1.005, 1.165, 1.420, 1.492, .158, 1.355, .252, .232, 12, (-.062, .080, .152, .021), (0, 1.185, -.115), sc, 1.075, .375, .285, .135, coat_open=1,
             hand_s=1.04, calm=.30, scarf_sim=dict(k=7.0, k2=5.0, damp=2.6, grav=9.8, drag=.9, quad=.30, flut=1.1),
             hair_1=(0, 1.62, -.10), hair_2=(0, 1.57, -.14), hair_tip=(0, 1.51, -.155), pack=pk, trails=tr)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.045, .375, split=True)
    T = Sculpt()
    cloth.body(T, [(1.03, .120, .096, .098), (1.075, .112, .090, .093), (1.13, .138, .110, .113), (1.23, .156, .114, .120), (1.315, .162, .100, .112), (1.385, .116, .076, .090), (1.44, .060, .054, .060)], [(1.095, 1.150, 1, .006)], TEALC, gw, 14, 3, .0035)
    K = wander.coat_tails(S, plan, TEALC, CREAM_D, dk(TEALC, .50), gw, .050, lin("#94866F"), .012, 10)
    KC, TC = Cast(K), Cast(T)
    # brown tunic under the coat, seen down the whole front
    S.sheet(skirt(1.075, .090, .58, .150, range(-66, 67, 22), 4, .009, 6), lambda i, j: (warm if (i + j) % 2 else cool)(BARK, .05), .009, w=garment_w(rig, 1.045, .58), edge=lt(BARK, .25))
    S.sheet(np.array([[TC.ring(p, y, .006)[0] for p in (-17, -6, 6, 17)] for y in (1.36, 1.30, 1.20, 1.09)]), BARK, .006, ref=(0, 1.2, 0), w=torso_w(rig))
    for y in (1.265, 1.205, 1.145):
        p, n, w = TC.ring(0, y, .012)
        S.block(p, (.013, .013, .007), OLDBRASS, None, .004, w=w)
    lw = lambda p: nw(("chest", .85), ("neck", .15)) if p[1] > 1.2 else torso_w(rig)(p)
    cloth.lapels(S, TC, [(140, 1.430, .078, 134, 1.388, .024), (74, 1.424, .080, 72, 1.362, .024), (40, 1.385, None, 52, 1.320, .019), (22, 1.290, None, 37, 1.225, .015), (15, 1.155, None, 22, 1.125, .011)], TEALC, CREAM_D, lw, .012)
    belt_of(S, TC, 1.073, .038, HIDE_D, OLDBRASS, .050, 3)
    strap(S, KC, line((-118, 1.055), (-121, .84), 6), .024, .006, HIDE_D, .014, edge=lt(HIDE_D, .2))
    hp = lambda k: {"hips": .84, "coat_%s_1" % k: .16}
    cloth.satchel(S, KC, -46, .955, (.112, .135, .058), HIDE_D, hp("r"), .010, 3)
    cloth.satchel(S, KC, -96, .965, (.110, .115, .056), HIDE, hp("r"), .010, -4)
    cloth.satchel(S, KC, 80, .968, (.100, .110, .052), HIDE, hp("l"), .010, 4)
    c, n, _ = KC.ring(-44, 1.0)
    for dx, q in ((.0, 16), (.034, 3)):
        t = xf.unit(np.array([-math.sin(math.radians(q)), math.cos(math.radians(q)), .18]))
        map_tube(S, c + [-.012 + dx, -.02, .024], c + [-.012 + dx, -.02, .024] + t * .125, .015, hp("r"), n=7)
    S.add(T)
    cloth.braces(S, TC, (62, 1.340), (50, 1.110), .032, STRAP, PEWTER, 1.215)
    wander.rucksack(S, (0, 1.130, -.252), (.276, .268, .160), lin("#5F4A3C"), lin("#8A8072"), STRAP, PEWTER, .067, .162, .27)
    for x, z, l, q in ((-.186, -.262, .400, 5), (-.214, -.236, .330, 9)):          # his maps, slung down the right side of the pack
        t = xf.unit(np.array([-math.sin(math.radians(q)), math.cos(math.radians(q)), -.05]))
        p0 = np.array([x, 1.020, z])
        map_tube(S, p0, p0 + t * l, .0225, BACK, n=8)
    S.block((-.182, 1.140, -.250), (.095, .022, .085), STRAP, None, .008, w=BACK)
    wander.lamp(S, hook, .64)
    scarf(S, a, b, 1.434, .098, lin("#6E3028"), CREAM_D, (.085, .125, .170, .200, .215), (.080, .110, .145, .165, .170), front=((1.42, .128, .10), (1.35, .162, .13), (1.27, .154, .11), (1.20, .138, .05)))
    cloth.trousers(S, rig, [(.92, .086, .089), (.78, .092, .097), (.64, .090, .097), (.555, .099, .107), (.495, .090, .099), (.430, .106, .117), (.380, .094, .103), (.340, .058, .064), (.305, .046, .052)], [], BARK, (.76, 1.04, .114, .090, .094), KC, None, 8, 6, .005)
    cloth.boots(S, rig, .300, .056, BOOTC, .057, rows=0, cuffcol=CREAM_D, cuff_h=.084, cuff_r=.064, cuff_th=.020, fur=.010, sth=.030, recess=.008)
    wander.boot_straps(S, rig, [(.110, .063), (.158, .060), (.206, .061)])
    wander.tread(S, rig, .057, dk(BOOTC, .45), .010)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .034, .044), (.006, .058, .066), (.09, .071, .078), (.175, .063, .069), (.22, .072, .080), (.258, .063, .071), (.305, .080, .086), (.340, .072, .078), (.355, .050, .056)], [], TEALC, 8, 7, .0045)
            # storm flap over the shoulder
            rg = [oval(-y, r_, r_ * 1.12, r_ * 1.12, 8, ph=.5) for y, r_ in ((-.052, .034), (-.014, .069), (.050, .090), (.108, .104), (.112, .100), (.104, .076))]
            for q in (3, 4, 5):
                rg[q][:, 1] += np.array([0, .014, 0, -.020, -.020, 0, .014, 0])
            m.shell(rg, [lt(TEALC, .06), warm(TEALC, .05), cool(TEALC, .03), lt(TEALC, .22), dk(TEALC, .5)], lambda p: nw(("shoulder_l", .45), ("upper_arm_l", .55)))
            cloth.cuff(m, arm_w(rig), .300, .386, .068, CREAM_D, .024, 12, jit=.003, fur=.014)
            cloth.glove(m, rig, 1.08, MITT, cuffcol=lt(MITT, .06), flare=.045, long=.105)
            wander.bracers(m, rig, (.406, .442), (.051, .047))
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "tracker")
    hair.eli(S, hd, o, H)
    DARK = lin("#2D2628")
    for c, sd in ((kb, 1), (kc, -1)):
        J, nm = wander.chain_of(c)
        hair.loose(S, J, wander.along(J, nm), DARK, [(-.030 * sd, -.052 * sd, -.05, .90, .064, -.8), (.022 * sd, .050 * sd, -.05, 1.0, .066, .5), (0, .004 * sd, 0, 1.20, .060, 1.2), (.040 * sd, .082 * sd, .05, .74, .044, 1)], .026)
    st = dict(hold="one", glider=1, tempo=1.10, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.065, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .09, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.024), run=dict(arm=(2, 44), lean=9), sprint=dict(lean=16, arm=(4, 60))))
    return rig, S, st


# ================================================================== BODEN, mechanic
def courier():
    sc = [(.118, 1.450, -.098), (.250, 1.322, -.232), (.292, 1.010, -.318), (.300, .690, -.340), (.306, .370, -.355)]
    sb = [(.064, 1.460, -.122), (.188, 1.392, -.294), (.216, 1.165, -.428), (.226, .930, -.454), (.236, .695, -.468)]
    plan = wander.skirt_plan(1.050, polar([(0, .152), (90, .184), (180, .152), (270, .184)]), (.575, .510, .465), (.275, .328, .325), .170, 11)
    hook = np.array([-.158, 1.060, -.420])
    a, b, tr = chains(plan, sc, sb, hook, .74)
    pk = [((-.200, 1.362, -.302), (.200, 1.362, -.302), .096), ((-.090, 1.19, -.287), (.090, 1.19, -.287), .137), ((-.090, 1.06, -.287), (.090, 1.06, -.287), .137)]
    d = dims(.095, .390, .425, .118, 1.000, 1.165, 1.430, 1.500, .228, 1.340, .262, .242, 16, (-.074, .096, .176, .023), (0, 1.235, -.115), sc, 1.045, .500, .305, .18, coat_open=1,
             calm=.30, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15), grip=.085, hand_s=1.56, pack=pk, trails=tr, thigh_r=.125, shin_r=.100)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.010, .50, split=True)
    T = Sculpt()
    cloth.body(T, [(.995, .186, .152, .150), (1.045, .178, .146, .146), (1.11, .214, .176, .170), (1.21, .252, .186, .186), (1.30, .256, .164, .176), (1.375, .194, .118, .138), (1.435, .096, .078, .086)], [(1.072, 1.140, 1, .009)], GOLD, gw, 14, 4, .005)
    K = wander.coat_tails(S, plan, GOLD, CREAM_D, dk(GOLD, .52), gw, .056, lin("#5F4522"), .015, 9)
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.050, .140, .62, .195, range(-60, 61, 20), 4, .010, 6), lambda i, j: (warm if (i + j) % 2 else cool)(NIGHT_D, .05), .010, w=garment_w(rig, 1.010, .62))
    strap(S, TC, line((4, 1.33), (4, 1.07), 6), .022, .006, warm(GOLD, .05), .002, edge=lt(GOLD, .2))
    for y in (1.285, 1.205, 1.125):
        p, n, w = TC.ring(4, y, .010)
        S.block(p, (.017, .017, .008), HIDE_D, None, .004, w=w)
    for s in (1, -1):
        cloth.pocket(S, TC, s * 27, 1.215, (.092, .082), GOLD, .36, gw, button=HIDE_D)
        cloth.pocket(S, KC, s * 40, .850, (.115, .110), GOLD, .32, gw, button=HIDE_D)
    belt_of(S, TC, 1.045, .052, STRAP, PEWTER, .066, 3, .010)
    hp = lambda k: {"hips": .84, "coat_%s_1" % k: .16}
    # tool pouch and a spanner at the right hip, a spare pouch behind each
    cloth.satchel(S, KC, -58, .900, (.140, .130, .066), HIDE, hp("r"), .012, 3)
    p, n, w = KC.ring(-56, 1.03)
    spanner(S, p + n * .040 + [0, .055, 0], .20, {"hips": .82, "spine": .18}, PEWTER, xf.ry(-56) @ xf.rz(6))
    cloth.satchel(S, KC, -104, .925, (.115, .110, .058), HIDE_D, hp("r"), .010, -4)
    cloth.satchel(S, KC, 84, .920, (.125, .115, .060), HIDE, hp("l"), .010, 4)
    S.add(T)
    cloth.braces(S, TC, (74, 1.330), (43, 1.090), .040, STRAP, PEWTER, 1.215, .008)
    wander.rucksack(S, (0, 1.122, -.288), (.372, .318, .188), OLIVE_D, ROLL, STRAP, PEWTER, .084, .212, .28, lid=OLIVE)
    spanner(S, (-.236, 1.290, -.352), .34, BACK, lt(PEWTER, .10), xf.ry(-24) @ xf.rz(-5))          # the big one, down the side of the pack
    for y in (1.170, 1.075):
        S.block((-.232, y, -.348), (.066, .020, .030), STRAP, xf.ry(-24), .005, w=BACK)
    wander.lamp(S, hook, .74)
    BEAR = lin("#6A584A")
    cw = cape_w(rig, 1.375, .55)
    e1 = polar([(0, 1.262), (45, 1.225), (90, 1.185), (135, 1.220), (180, 1.250), (225, 1.220), (270, 1.185), (315, 1.225)])
    wander.mane(S, cw, [[(1.420, .108, .086), (1.388, .200, .136), (1.322, .284, .184), (e1, .336, .214)], [(1.455, .098, .088), (1.432, .172, .132), (1.375, .246, .168), (1.312, .288, .192)]], BEAR, 24, 6, .050, .022)
    scarf(S, a, b, 1.462, .112, NIGHT, lin("#8B8474"), (.095, .140, .190, .222, .238), (.090, .125, .162, .185, .192), th=1.10, front=((1.445, .165, .12), (1.37, .205, .15), (1.27, .206, .13), (1.19, .196, .06)))
    # work trousers with cargo pockets
    cloth.trousers(S, rig, [(.92, .128, .133), (.80, .130, .138), (.66, .121, .134), (.58, .133, .145), (.505, .119, .132), (.435, .138, .148), (.385, .118, .126), (.350, .080, .086), (.320, .066, .072)], [], NIGHT, (.74, 1.02, .184, .138, .142), KC, None, 8, 6, .007)
    cloth.boots(S, rig, .322, .080, BOOTC, .082, hi=.114, rows=0, cuffcol=CREAM_D, cuff_h=.100, cuff_r=.089, cuff_th=.028, fur=.012, sth=.036, recess=.010)
    wander.boot_straps(S, rig, [(.128, .088), (.180, .084), (.232, .085)], wd=.024)
    wander.tread(S, rig, .082, dk(BOOTC, .45), .012)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.050, .042, .054), (-.014, .078, .090), (.060, .098, .108), (.125, .092, .101), (.175, .102, .111), (.225, .094, .102), (.285, .104, .110), (.325, .092, .098), (.342, .066, .072)], [], GOLD, 9, 8, .006)
            cloth.cuff(m, arm_w(rig), .288, .384, .086, BEAR, .032, 12, jit=.004, fur=.018)
            cloth.glove(m, rig, 1.64, MITT, cuffcol=lt(MITT, .05), flare=.042, long=.075)
            wander.bracers(m, rig, (.404, .446), (.073, .069), HIDE_D, PEWTER, .022)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "courier", neck=.076)
    hair.boden(S, hd, o, H)
    st = dict(hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, stance={"fB.x": .07, "aB.abd": 19, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 22, "aR.abd": 19, "h.x": -.055, "fL.x": .14, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=21, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=24, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, lean=10, elbow=(66, 20)),
                        sprint=dict(abd=24, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, lean=17, elbow=(74, 22))),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return rig, S, st


# ================================================================== SILVA, guide
CRIMSON = lin("#64202C")
ASH = lin("#ACA39A")          # her hair: pale, a breath of straw in it


def ranger():
    COAT = lin("#B0A28B")
    # both ends of the scarf are thrown back over the left shoulder and fall outside the pack
    sc = [(.092, 1.475, -.085), (.196, 1.350, -.200), (.232, 1.040, -.262), (.240, .730, -.285), (.246, .420, -.300)]
    belt = 1.112
    plan = wander.skirt_plan(belt, polar([(0, .098), (90, .116), (180, .098), (270, .116)]), (.50, .400, .355), (.235, .285, .290), .185, 3)
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(-.012, 1.560, -.142), (-.018, 1.482, -.205), (-.022, 1.418, -.285)], tip=(-.026, 1.330, -.365))
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(.052, 1.580, -.128), (.085, 1.505, -.180), (.112, 1.420, -.232)], tip=(.135, 1.315, -.290), k=20.0, k2=11.0)
    sb = [(.050, 1.485, -.105), (.150, 1.395, -.235), (.176, 1.180, -.352), (.186, .950, -.380), (.196, .720, -.395)]
    hook = np.array([-.150, 1.105, -.345])
    a, b, tr = chains(plan, sc, sb, hook, .64, (kb, kc))
    pk = [((-.150, 1.352, -.262), (.150, 1.352, -.262), .080), ((-.060, 1.20, -.245), (.060, 1.20, -.245), .115), ((-.060, 1.10, -.245), (.060, 1.10, -.245), .115)]
    d = dims(.085, .415, .440, .082, 1.030, 1.190, 1.445, 1.515, .146, 1.375, .250, .232, 12, (-.060, .078, .148, .021), (0, 1.215, -.115), sc, 1.115, .385, .275, .140, coat_open=1,
             calm=.40, scarf_sim=dict(k=9.0, k2=6.0, damp=2.6, grav=9.8, drag=.9, quad=.26, flut=1.0),
             hair_1=(-.030, 1.545, -.118), hair_2=(-.122, 1.505, -.020), hair_3=(-.128, 1.405, .140), hair_4=(-.112, 1.265, .188), hair_tip=(-.098, 1.115, .192),
             hair_sim=dict(k=260.0, k2=120.0, damp=26.0, grav=3.0, drag=.4, quad=.10, flut=.3, r=.13, lean="chest"),
             pack=pk, trails=tr)
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 1.085, .385, split=True)
    T = Sculpt()
    cloth.body(T, [(1.065, .114, .094, .096), (1.115, .106, .088, .091), (1.165, .130, .104, .108), (1.26, .142, .112, .114), (1.34, .148, .096, .108), (1.40, .106, .072, .086), (1.46, .056, .050, .056)], [(1.136, 1.190, 1, .006)], COAT, gw, 14, 5, .0035)
    K = wander.coat_tails(S, plan, COAT, FUR, lin("#5E4A42"), gw, .040, lin("#7E5148"), .012, 5)
    KC, TC = Cast(K), Cast(T)
    S.sheet(skirt(1.112, .088, .60, .150, range(-60, 61, 20), 4, .008, 6), BARK, .008, w=garment_w(rig, 1.085, .60))
    strap(S, TC, [(18, 1.335), (12, 1.25), (6, 1.150)], .012, .004, cool(COAT, .12), .002, edge=lt(COAT, .2))
    for y, q in ((1.215, 14), (1.165, 11)):
        p, n, w = TC.ring(q + 5, y, .008)
        S.block(p, (.014, .014, .007), HIDE_D, None, .004, w=w)
    # broad belt wound twice, its end hanging at the right
    strap(S, TC, [(a, 1.128) for a in range(0, 360, 24)], .030, .009, HIDE_D, .006, closed=True, edge=lt(HIDE_D, .2))
    strap(S, TC, [(a, 1.096) for a in range(0, 360, 24)], .034, .012, STRAP, .009, closed=True, edge=lt(STRAP, .2))
    cloth.buckle(S, TC, 9, 1.112, .048, OLDBRASS, {"hips": .5, "spine": .5}, .026, 1.15)
    strap(S, KC, line((-116, 1.075), (-119, .86), 6), .022, .006, STRAP, .014, edge=lt(STRAP, .2))
    hp = lambda k: {"hips": .84, "coat_%s_1" % k: .16}
    cloth.satchel(S, KC, -52, 1.000, (.108, .130, .056), HIDE, hp("r"), .008, 4)
    cloth.satchel(S, KC, -96, 1.005, (.092, .105, .050), HIDE_D, hp("r"), .010, -4)
    cloth.satchel(S, KC, 78, 1.005, (.100, .110, .052), HIDE, hp("l"), .010, 4)
    S.add(T)
    cloth.braces(S, TC, (60, 1.360), (52, 1.150), .030, STRAP, PEWTER, 1.235)
    # pack, bedroll, lantern
    wander.rucksack(S, (0, 1.150, -.248), (.262, .262, .155), lin("#5B463C"), lin("#837A70"), STRAP, PEWTER, .066, .158, .27)
    wander.lamp(S, hook, .64)
    # ragged fur over the shoulders
    cw = cape_w(rig, 1.40, .55)
    e1 = polar([(0, 1.300), (45, 1.265), (90, 1.232), (135, 1.262), (180, 1.292), (225, 1.262), (270, 1.232), (315, 1.265)])
    wander.mane(S, cw, [[(1.425, .085, .072), (1.392, .150, .108), (1.338, .212, .146), (e1, .252, .168)], [(1.462, .078, .074), (1.440, .130, .108), (1.400, .182, .138), (1.352, .212, .158)]], FUR, 22, 5, .040)
    scarf(S, a, b, 1.462, .098, CRIMSON, lin("#A98C7C"), (.085, .125, .170, .200, .215), (.080, .110, .145, .165, .170), front=((1.455, .125, .10), (1.38, .160, .13), (1.30, .150, .11), (1.235, .132, .05)))
    cloth.trousers(S, rig, [(.94, .082, .083, 0), (.80, .088, .094), (.66, .088, .096), (.56, .096, .106), (.50, .088, .098), (.440, .104, .116), (.390, .092, .102), (.345, .056, .062), (.300, .044, .050)], [], lin("#57463F"), (.78, 1.08, .108, .088, .092), KC, None, 8, 6, .0050)
    cloth.boots(S, rig, .300, .054, BOOTC, .055, rows=0, cuffcol=FUR, cuff_h=.082, cuff_r=.062, cuff_th=.019, fur=.012, sth=.030, recess=.008)
    wander.boot_straps(S, rig, [(.110, .061), (.158, .058), (.206, .059)])
    wander.tread(S, rig, .055, dk(BOOTC, .45), .010)
    for k in "lr":
        def arm(m):
            cloth.sleeve(m, rig, [(-.034, .030, .040), (.006, .054, .062), (.08, .066, .074), (.17, .060, .067), (.215, .069, .078), (.25, .061, .069), (.300, .078, .084), (.335, .070, .076), (.350, .048, .054)], [], COAT, 8, 7, .004)
            cloth.cuff(m, arm_w(rig), .292, .384, .068, FUR, .026, 12, jit=.004, fur=.020)
            cloth.glove(m, rig, 1.06, MITT, cuffcol=lt(MITT, .06), flare=.044, long=.105)
            wander.bracers(m, rig, (.404, .440), (.049, .046))
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "ranger", neck=.044)
    knot = hair.silva(S, hd, o, H, ASH)
    hair.silva_plait(S, d, knot, ASH)
    # what trails behind: a plait from the knot, long clumps beside it
    J, nm = wander.chain_of(kb)
    hw = lambda f: (lambda p: wmix(f(p), {"head": 1.0}, float(xf.sm(.045, .0, np.linalg.norm(p - J[0]) - .02))))
    hair.plait(S, J, .086, .042, ASH, hw(wander.along(J, nm)), 7, .60, lin("#6E2B22"), [(0, .5, -1), (0, 1, -.6), (0, 1, -.6), (0, .8, -1)], tail=.085)
    J2, nm = wander.chain_of(kc)
    f = wander.along(J2, nm)
    hair.loose(S, J2, f, ASH, [(-.030, -.075, -.05, .95, .062, -1), (.022, .050, -.05, 1.0, .066, 0), (-.004, -.012, 0, 1.18, .070, 1), (.040, .095, .05, .78, .044, .6)], .024)
    hair.loose(S, J, wander.along(J, wander.chain_of(kb)[1]), ASH, [(-.045, -.090, 0, .82, .056, -.4), (-.070, -.135, .02, .62, .040, .7)], .020)
    st = dict(port=dict(x=-.22, y=-.38, z=.46, yaw=52, pitch=34, roll=-10, fast=dict(x=-.25, y=-.29, pitch=20, yaw=46)), glider=1, tempo=1.12, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .05}, idle={"h.x": -.060, "h.roll": -4, "spine.roll": 3, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .10},
              gait=dict(walk=dict(arm=(0, 24), roll=3, bob=.022, clean=1, lean=3), run=dict(arm=(4, 38), lean=8, clean=6), sprint=dict(lean=14)), cy0=0)
    return rig, S, st
