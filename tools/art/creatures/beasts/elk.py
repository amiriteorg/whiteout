"""Frosthorn Elk: 2.6 m at the withers. Pale faceted body, slate legs, a coat of long locks from jaw to chest, antlers like old wood
under snow and ice, seams of glacier light."""
from .kit import *
from .kit import _face
from .clay import Clay

PALE, WARM, COOL = lin("#ECE6E2"), lin("#DACCC0"), lin("#BEBBCB")
HS = 1.24          # head scale
SLATE, SLATE_D, SLATE_L = lin("#565A72"), lin("#3C3F54"), lin("#74748A")
BARK, BARK_L = lin("#474354"), lin("#7A6A6C")


def geometry():
    g = dict(hips=(0, 2.06, -.95), spine=(0, 2.16, -.22), chest=(0, 2.12, .52), neck=(0, 2.36, .92), head=(0, 3.16, 1.42), jaw=(0, 3.06, 1.56), ear=(.19, 3.36, 1.30),
             tail=((0, 2.30, -1.42), (0, 2.14, -1.62), (0, 1.96, -1.76)),
             front=[(.74, 1.84), (.52, 1.34), (.63, .74), (.60, .20)], front_x=.29, front_toe=.196, hind=[(-.98, 1.95), (-.62, 1.40), (-1.20, .88), (-1.09, .20)], hind_x=.29, hind_toe=.196)
    ex = chain("mane", 3, "neck", (0, 2.86, 1.34), [(0, -1, .10), (0, -1, -.05), (0, -1, -.1)], .30)
    return g, ex


def body(sk):
    J = sk.J
    c = Clay(.055)
    hip, sp, ch, nk = {"hips": 1.0}, {"spine": 1.0}, {"chest": 1.0}, {"neck": 1.0}
    c.egg((0, 1.92, .38), (.47, .62, .72), {"chest": .75, "spine": .25}, .10)
    c.egg((0, 1.99, -.28), (.40, .44, .62), sp, .16)
    c.egg((0, 2.08, -.92), (.37, .40, .52), hip, .14)
    c.limb((0, 2.30, -1.02), (0, 2.33, -.22), (.19, .15), (.17, .13), (hip, sp), .16)
    c.limb((0, 2.33, -.22), (0, 2.40, .50), (.17, .13), (.17, .18), (sp, ch), .14)
    c.egg((0, 1.95, .92), (.37, .52, .36), ch, .12)
    c.limb((0, 2.20, .70), (0, 3.02, 1.26), (.42, .54), (.23, .29), (ch, nk), .14)
    # shoulder blades, upper arms, thighs
    M = xf.rx(-18)
    c.egg((.30, 2.00, .62), (.17, .50, .30), {"chest": .7, "front_upper_l": .3}, .07, M, both=True)
    c.egg((.28, 1.76, -.90), (.23, .54, .45), {"hips": .45, "hind_upper_l": .55}, .08, xf.rx(-24), both=True)
    c.egg((.24, 2.12, -1.10), (.17, .22, .30), hip, .10, both=True)
    U = lambda e, a: J["%s_%s_l" % (e, a)]
    b = lambda n: {n + "_l": 1.0}
    f = [U("front", s) for s in SEG]
    h = [U("hind", s) for s in SEG]
    c.limb(f[0] - [0, .05, 0], f[1], (.17, .25), (.125, .17), b("front_upper"), .07, both=True)
    c.limb(f[1], f[2] + [0, .06, 0], (.125, .165), (.095, .112), b("front_lower"), .05, both=True)
    c.egg(f[2], (.112, .115, .130), {"front_lower_l": .5, "front_cannon_l": .5}, .03, both=True)
    c.limb(f[2], f[3], (.094, .108), (.092, .106), b("front_cannon"), .04, both=True)
    c.limb(f[3], f[3] + [0, -.07, .06], (.098, .105), (.108, .112), b("front_foot"), .04, both=True)
    c.limb(h[0] + [0, -.12, .05], h[1], (.19, .33), (.13, .19), b("hind_upper"), .08, both=True)
    c.limb(h[1], h[2], (.13, .20), (.086, .115), b("hind_lower"), .06, both=True)
    c.limb(h[2] + [0, .06, -.05], h[3], (.090, .124), (.090, .104), b("hind_cannon"), .035, both=True)
    c.limb(h[3], h[3] + [0, -.07, .06], (.098, .105), (.108, .112), b("hind_foot"), .04, both=True)
    return c


def skull():
    """Head clay about its joint, face along +Z."""
    o = np.zeros(3)
    c = Clay(.03)
    w = {"head": 1.0}
    c.egg(o + [0, .07, .02], (.155, .165, .22), w, .04)
    c.limb(o + [0, .045, .10], o + [0, -.035, .60], (.125, .125), (.072, .070), w, .05)
    c.egg(o + [.075, .115, .155], (.055, .042, .115), w, .03, xf.ry(14), both=True)      # brow
    c.egg(o + [.075, -.055, .10], (.070, .115, .14), w, .05, both=True)                  # cheek
    c.egg(o + [.040, -.020, .60], (.042, .048, .055), w, .025, both=True)               # nostril
    c.egg(o + [.128, .060, .215], (.030, .034, .075), w, .02, xf.ry(24), both=True, cut=True)
    j = Clay(.03)
    j.limb(o + [0, -.085, .14], o + [0, -.088, .47], (.072, .050), (.046, .026), {"jaw": 1.0}, .03)
    return c, j


def antlers(S, J, rg):
    o = J["head"]
    w = {"head": 1.0}
    for s in (1, -1):
        q = lambda x, y, z: o + np.array([s * (x + .02), y * 1.0 + .05, z - .42 * min(1, x / 1.0) - .08])
        k = lambda *p, r, ice=(), snow=.085, n=5, tip=BARK_L: branch(S, [q(*a) for a in p], [x * 1.32 if x > .01 else x for x in r], BARK, w, n, snow, ice, rg, 0, tip)
        k((.05, .17, .02), (.27, .33, -.12), (.62, .40, -.30), (1.00, .62, -.36), (1.36, .60, -.30), (1.74, .78, -.10), (1.96, .60, .10), r=[.085, .082, .080, .068, .058, .046, .008], ice=((.62, .20), (.72, .30), (.86, .24), (.93, .38)) if s > 0 else ((.55, .26), (.80, .34), (.90, .26)))
        k((.96, .60, -.36), (1.02, .98, -.52), (.96, 1.36, -.50), (1.12, 1.66, -.36), (1.36, 1.82, -.16), r=[.066, .060, .050, .038, .006])          # the high tine
        k((.98, 1.24, -.51), (1.22, 1.38, -.66), (1.32, 1.62, -.68), r=[.040, .032, .005], snow=.055)
        k((.27, .31, -.12), (.34, .60, -.02), (.27, .86, .12), (.33, 1.06, .26), r=[.055, .046, .034, .005], snow=.055)                              # brow tine
        k((.60, .38, -.30), (.66, .74, -.46), (.84, .98, -.48), (.84, 1.20, -.40), r=[.052, .044, .032, .005], snow=.055)
        k((.56, .38, -.28), (.86, .24, -.02), (1.18, .32, .18), (1.44, .20, .34), r=[.056, .050, .038, .006], ice=((.45, .22), (.66, .34), (.82, .26)), snow=.055)   # low, forward
        k((1.40, .60, -.28), (1.52, .94, -.34), (1.74, 1.14, -.24), r=[.044, .036, .005], snow=.055)
        k((1.70, .76, -.11), (1.84, 1.00, -.12), (2.02, 1.10, .02), r=[.034, .026, .004], snow=.055)


def build():
    g, ex = geometry()
    sk = Beast(g, ex, seat=(0, 2.60, -.12))
    S = Sculpt()
    rg = rnd(11)
    c = body(sk)

    def paint(p, n):
        y = p[1]
        z = p[2]
        leg = abs(p[0]) > .12 and y < 1.5
        if leg:
            lim = (1.18 if z > 0 else 1.06) + .10 * math.sin(p[0] * 19 + z * 13)
            if y < lim - .30:
                return SLATE if n[2] > -.3 else SLATE_D
            if y < lim:
                return mix(SLATE_L, WARM, .15)
            return mix(PALE, WARM, .7 if n[1] < .2 else .4)
        if n[1] < -.45:
            return mix(WARM, COOL, .6)
        if n[1] > .55:
            return lt(PALE, .25)
        return mix(PALE, WARM, .45 if z < -.3 else .25)
    skin(S, c, 960, .030, paint)
    for e in ("front", "hind"):
        for k, s in (("l", 1), ("r", -1)):
            j = sk.J["%s_foot_%s" % (e, k)]
            w = {"%s_foot_%s" % (e, k): 1.0}
            hoof(S, j, w, .172, .22, SLATE_D, SLATE)
            for a in (-150, -90, -30, 40, 100, 160):            # feathering over the hoof
                d = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
                leaf(S, j + d * .085 + [0, .03, .02], d * .55 - [0, 1, 0], .19, .115, d, SLATE_L if a in (-30, 40) else SLATE, w, .2, sink=.01, back=False)
            if e == "hind":                                     # hock tuft
                h = sk.J["hind_cannon_" + k]
                leaf(S, h + [0, .10, -.10], (0, -.8, -.45), .30, .13, (0, .2, -1), SLATE_L, {"hind_cannon_" + k: 1.0}, .2)

    # head
    hc, jc = skull()
    o = np.zeros(3)
    B, S = S, Sculpt()

    def face(p, n):
        q = p - o
        if q[2] > .585 and q[1] > -.055:
            return lin("#33323F")
        if q[2] > .50 and n[1] < .3:
            return mix(PALE, COOL, .5)
        if n[1] > .5 and q[2] > .05:
            return lt(PALE, .2)
        return mix(PALE, WARM, .5 if q[2] > .2 else .25)
    skin(S, hc, 260, .013, face)
    skin(S, jc, 44, .012, lambda p, n: mix(PALE, WARM, .6))
    n = np.array([.80, .16, .50])
    p, _ = hc.cast(o + [.6, .10, .62], np.array([-.80, -.02, -.70]))
    eye(S, p + xf.unit(n) * .012, n, .066, {"head": 1.0}, CYAN, SLATE_D, .95, 10)
    B.add(S, np.eye(3) * HS, sk.J["head"])
    S, o = B, sk.J["head"]
    for k, s in (("l", 1), ("r", -1)):
        ear(S, sk.J["ear_" + k], (s * 1.0, .12, -.42), .40, .19, (s * .5, -.25, 1), PALE, mix(WARM, lin("#B58C82"), .4), {"ear_" + k: 1.0})
        leaf(S, sk.J["ear_" + k] + [-s * .02, .03, .01], (s, .25, -.5), .20, .09, (0, 1, .2), lt(PALE, .2), {"ear_" + k: 1.0}, .2)
    antlers(S, sk.J, rg)

    # the coat of locks: rings down the neck, drawn as shingles, long at the throat and chest
    a0, a1 = np.array([0, 2.96, 1.30]), np.array([0, 2.22, .66])
    ax = xf.unit(a1 - a0)
    fr = xf.unit(np.array([0, 0, 1.0]) - ax * ax[2])            # throat side
    W0 = c.weights
    rows = [(1.10, 10, .74, .46), (.82, 10, .78, .45), (.54, 9, .72, .41), (.28, 9, .60, .34), (.06, 8, .44, .26)]
    for r, (u, m, L, wd) in enumerate(rows):
        ctr = a0 + (a1 - a0) * u
        for i in range(m):
            a = (i + (.5 if r % 2 else 0)) / m * 2 * math.pi
            th = math.cos(a)                                    # 1 at the throat, -1 at the crest
            sd = math.sin(a)
            off = fr * th + np.array([1.0, 0, 0]) * sd
            p, nn = c.cast(ctr + off * 1.6 + np.array([0, -.10, 0]) * max(th, 0), -off)
            crest = max(0.0, -th)
            throat = max(0.0, th)
            d = ax * (1 - .1 * throat) + np.array([0, -.75 - .1 * throat, -.10 * crest]) + off * .16
            if crest > .5:
                d = ax * 1.0 + np.array([0, .16, -.35])
            ll = L * (1 + .22 * throat - .14 * crest) * (1 + rg.uniform(-.13, .13))
            col = mix(PALE, WARM, .22 + .30 * rg.rand() + .15 * (r == 0))
            if throat > .75 and u < .9:
                q = float(np.clip((2.95 - p[1]) / .9, 0, 1))
                w = {"mane_1": .7, "neck": .3} if q < .33 else ({"mane_2": .7, "neck": .3} if q < .66 else {"mane_3": .5, "neck": .2, "chest": .3})
            else:
                w = W0(p[None])[0]
            leaf(S, p, d, ll, wd * (1 + rg.uniform(-.1, .12)), nn + rg.uniform(-.1, .1, 3), col, w, .17, col2=dk(col, .10 + .12 * rg.rand()), curl=.10 + .05 * rg.rand(), wide=.46, sink=.03)
    # beard under the jaw, cheeks
    for i, (x, z, l) in enumerate(((0, .30, .46), (.09, .16, .54), (-.09, .16, .54), (0, .06, .66), (.14, .00, .58), (-.14, .00, .58))):
        leaf(S, o + [x, -.13 - .02 * (i % 2), z], (x * .8, -1, -.30), l, .24, (x * 9 if x else .5, 0, .8), mix(PALE, WARM, .2 + .1 * (i % 3)), {"head": .45, "mane_1": .55} if i > 2 else {"head": .8, "mane_1": .2}, .2)
    for s in (1, -1):
        for y, z, l in ((.02, -.06, .46), (-.10, .04, .48), (.14, -.12, .42)):
            leaf(S, o + [s * .17, y, z], (s * .35, -.75, -.75), l, .26, (s, .1, .2), mix(PALE, WARM, .25 + y), {"head": .8, "neck": .2}, .18)
    # rump, elbows and tail
    for s in (1, -1):
        for y, z, l, wd in ((1.50, -.98, .34, .20), (1.62, -1.12, .36, .22), (1.78, -1.22, .34, .22)):
            p, nn = c.cast((s * 1.2, y, z), (-s, 0, 0))
            leaf(S, p, (0, -.8, -.55), l, wd, nn, mix(PALE, WARM, .45), c.weights(p[None])[0], .16, sink=.02)
        for y, z, l in ((1.62, .46, .40), (1.50, .62, .42), (1.64, .80, .44)):
            p, nn = c.cast((s * 1.2, y, z), (-s, 0, 0))
            leaf(S, p, (0, -1, -.12), l, .22, nn, mix(PALE, WARM, .4), {"front_upper_" + ("l" if s > 0 else "r"): .8, "chest": .2}, .17, sink=.02)
    T = [np.array(x) for x in g["tail"]]
    for i, (b, d, l, wd, w) in enumerate((((0, 2.34, -1.34), (0, -.42, -1), .66, .34, {"tail_1": 1.0}), ((.06, 2.28, -1.36), (.34, -.62, -1), .58, .27, {"tail_1": .7, "tail_2": .3}), ((-.06, 2.28, -1.36), (-.34, -.62, -1), .58, .27, {"tail_1": .7, "tail_2": .3}), ((0, 2.20, -1.38), (0, -.85, -.9), .66, .28, {"tail_1": .5, "tail_2": .5}), ((0, 2.12, -1.56), (.05, -.75, -.9), .50, .22, {"tail_2": .5, "tail_3": .5}))):
        leaf(S, b, d, l, wd, (d[0], .7, -.3), lt(PALE, .1 * (i % 2)), w, .2)

    # light in the hide
    sm = lambda pts, wd, **k: seam(S, c, pts, wd, CYAN, None, .95, .012, (1, 0, 0), .07, True, True, **k)
    sm([(0, 2.24, -1.08), (0, 1.98, -.98), (0, 1.84, -.88), (0, 2.02, -.66), (0, 1.98, -.42), (0, 2.16, -.24), (0, 2.28, -.14)], .034)
    sm([(0, 1.98, -.42), (0, 1.84, -.34), (0, 1.70, -.26)], .024)
    sm([(0, 1.84, -.88), (0, 1.66, -.92), (0, 1.54, -.84)], .024)
    mane_seam(S)
    return sk, S, clips(sk), dict(walk=2.0, run=14.0)


def mane_seam(S):
    """The second seam runs over the locks of the neck: thrown at the finished coat from the side."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    S.split()
    T = BVHTree.FromPolygons([Vector(v) for v in S.v], [f[0] for f in S.f])
    for s in (1, -1):
        pts = [(2.86, 1.02), (2.66, 1.00), (2.56, 1.10), (2.42, 1.12), (2.26, 1.24), (2.10, 1.18), (1.94, 1.22)]
        P_ = [np.array(pts[0])]
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.array(a), np.array(b)
            k = max(1, int(np.linalg.norm(b - a) / .05))
            P_ += [a + (b - a) * (i + 1) / k for i in range(k)]
        L = []
        for i, q in enumerate(P_):
            t = xf.unit(np.append(P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)], 0))
            n = np.array([-t[1], t[0]]) * .024 * (.4 + .6 * min(1, 5 * min(i, len(P_) - 1 - i) / len(P_)))
            row = []
            for g in (1, -1):
                h = T.ray_cast(Vector((s * 1.5, q[0] + g * n[0], q[1] + g * n[1])), Vector((-s, 0, 0)), 3)
                if h[0] is None:
                    h = T.find_nearest(Vector((s * .4, q[0], q[1])))
                f = S.f[h[2]][0]
                w = S.w[f[int(np.argmin([np.linalg.norm(S.v[k] - np.array(h[0])) for k in f]))]]
                row.append((np.array(h[0]) + [s * .014, 0, 0], w))
            L.append(row)
        for a, b in zip(L[:-1], L[1:]):
            v = [a[0], a[1], b[1], b[0]]
            i = S.mark()
            for p, w in v:
                S.add_v([p], w)
            _q = [p for p, _ in v]
            _face(S, i, _q, [((0, 1, 2, 3), CYAN)], np.array([s, 0, 0.0]), .95)


# ------------------------------------------------------------------ motion
def clips(sk):
    C = {}
    names = lambda *a: list(a)
    N0, H0 = -4.0, -10.0           # the proud carriage: head high, muzzle a little up
    base = {"neck.pitch": N0, "head.pitch": H0}
    stand = dict(base, **{"front_l.z": .07, "front_r.z": -.05, "hind_l.z": -.09, "hind_r.z": .10, "hips.y": -.045})
    C["idle"] = keyed(sk, 6.0, [
        (0, {"chest.pitch": 0, "neck.pitch": N0, "head.pitch": H0, "head.yaw": 0, "neck.yaw": 0, "hips.y": -.045, "hips.x": 0, "tail_1.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "mane_1.pitch": 0, "mane_2.pitch": 0, "mane_3.pitch": 0}),
        (1.3, {"chest.pitch": -1.3, "neck.pitch": N0 - 2.4, "hips.y": -.032, "head.yaw": 5, "neck.yaw": 3, "ear_l.yaw": 0, "mane_1.pitch": 2, "mane_2.pitch": 1}), (1.55, {"ear_l.yaw": 26}), (1.9, {"ear_l.yaw": 0, "tail_1.yaw": 0}), (2.15, {"tail_1.yaw": 16}), (2.45, {"tail_1.yaw": -14}), (2.8, {"tail_1.yaw": 0, "mane_2.pitch": 3}),
        (3.0, {"chest.pitch": .8, "neck.pitch": N0 + 1.8, "hips.y": -.058, "hips.x": .028, "head.yaw": -3, "neck.yaw": -4, "ear_r.yaw": 0, "mane_1.pitch": -2}), (3.6, {"ear_r.yaw": 30, "mane_2.pitch": -2, "mane_3.pitch": 2}), (4.0, {"ear_r.yaw": 0}), (4.5, {"chest.pitch": -1.2, "neck.pitch": N0 - 2, "hips.y": -.034, "hips.x": .012, "head.pitch": H0 - 2}), (6.0, {})], stand, True)
    C["look"] = keyed(sk, 2.8, [
        (0, {"neck.pitch": N0, "head.pitch": H0, "chest.yaw": 0, "neck.yaw": 0, "head.yaw": 0, "ears.yaw": 0, "chest.pitch": 0, "hips.y": -.045}), (.20, {"ears.yaw": -18, "neck.pitch": N0 + 3}), (.70, {"neck.yaw": 34, "head.yaw": 30, "chest.yaw": 5, "neck.pitch": N0 - 7, "head.pitch": H0 + 6, "chest.pitch": -2, "hips.y": -.030}),
        (1.15, {"head.yaw": 34, "head.roll": 0}), (1.45, {"head.roll": 5, "ear_r.yaw": 14}), (1.9, {"neck.yaw": 35, "head.yaw": 33, "head.roll": 3, "ear_r.yaw": -18, "neck.pitch": N0 - 6}), (2.8, {"neck.pitch": N0, "head.pitch": H0, "chest.yaw": 0, "neck.yaw": 0, "head.yaw": 0, "ears.yaw": 0, "chest.pitch": 0, "head.roll": 0, "hips.y": -.045})], stand)
    dn = {"neck.pitch": 76, "chest.pitch": 14, "head.pitch": -42, "hips.pitch": 9, "front_l.z": .42, "front_r.z": -.16, "hips.y": -.15, "mane_1.pitch": -34, "mane_2.pitch": -14, "mane_3.pitch": -6}
    C["graze"] = keyed(sk, 5.0, [(0, dict(dn, **{"jaw.pitch": 1, "neck.yaw": -4, "head.yaw": 0})), (.5, {"jaw.pitch": 9, "head.pitch": -37}), (.95, {"jaw.pitch": 1, "head.pitch": -45}), (1.4, {"jaw.pitch": 9, "neck.yaw": 3}), (1.9, {"jaw.pitch": 1, "head.pitch": -41, "neck.yaw": 8}), (2.4, {"jaw.pitch": 9, "neck.pitch": 73}),
                                    (2.9, {"jaw.pitch": 1, "head.yaw": -5, "tail_1.yaw": 0, "ear_l.yaw": 0}), (3.2, {"ear_l.yaw": 30, "tail_1.yaw": 15}), (3.5, {"jaw.pitch": 9, "ear_l.yaw": 0, "tail_1.yaw": -15}), (4.0, {"jaw.pitch": 1, "head.pitch": -37, "neck.yaw": 2, "tail_1.yaw": 0}), (4.5, {"jaw.pitch": 9}), (5.0, dict(dn, **{"jaw.pitch": 1}))], stand, True)
    mane = lambda C_, a, h=1, ph=.35: sway(C_, ["mane_1", "mane_2", "mane_3"], {"pitch": (a, a * .8)}, ph, .10, h)

    def wb(p, C_):
        o = {"hips.y": .034 * C_(.12, 2), "hips.x": .026 * C_(.32), "hips.yaw": 3.2 * C_(.10), "hips.roll": 2.4 * C_(.30), "hips.pitch": .9 * C_(.2, 2), "spine.yaw": -2.8 * C_(.12), "chest.yaw": -2.0 * C_(.15), "chest.roll": -3.2 * C_(.35), "chest.pitch": -1.5 * C_(.22, 2),
             "neck.pitch": 5.0 * C_(.30, 2), "head.pitch": -4.0 * C_(.36, 2), "neck.yaw": 2.0 * C_(.2), "head.yaw": -1.0 * C_(.24), "tail_1.yaw": 8 * C_(.25), "tail_2.yaw": 8 * C_(.37), "tail_3.yaw": 8 * C_(.48), "ears.pitch": 0 * p}
        o.update(mane(C_, 3, 2))
        return o
    C["walk"] = gait(sk, 2.0, 38, .62, (.25, .75, 0, .5), (.26, .22), wb, (.03, -.03), base=dict(base, **{"hips.y": -.10}),
                     cannon={"front": ([0, .5, 1], [-14, 2, 24], [0, .4, .8, 1], [24, 66, 8, -14]), "hind": ([0, .5, 1], [-14, 4, 28], [0, .35, .75, 1], [28, 44, -2, -14])})

    def rb(p, C_):
        # the back coils while the hind legs swing under, then throws the forehand up and out
        o = {"hips.y": .13 * C_(.40) + .035 * C_(.12, 2), "hips.z": .05 * C_(.62), "hips.pitch": -8.5 * C_(.04) + 2.5 * C_(.30), "spine.pitch": 7.5 * C_(.04), "chest.pitch": 6.5 * C_(.06) - 5.0 * C_(.30), "neck.pitch": -9 * C_(.13), "head.pitch": 7.5 * C_(.19), "hips.roll": 1.6 * C_(.1), "chest.roll": -1.8 * C_(.6), "hips.yaw": 1.5 * C_(.0), "chest.yaw": -1.5 * C_(.05),
             "tail_1.pitch": 13 * C_(.22), "tail_2.pitch": 12 * C_(.36), "tail_3.pitch": 10 * C_(.50), "ears.pitch": -8 * C_(.3)}
        o.update(mane(C_, 6, 1))
        return o
    C["run"] = gait(sk, 14.0, 21, (.19, .20), (.50, .63, 0, .12), (.62, .56), rb, (.10, .06), base={"hips.y": -.23, "neck.pitch": 22, "head.pitch": -20, "tail_1.pitch": 36, "tail_2.pitch": 8, "mane_1.pitch": 16, "mane_2.pitch": 8, "ears.pitch": -20},
                    cannon={"front": ([0, .5, 1], [-32, 4, 42], [0, .30, .70, 1], [42, 108, 34, -32]), "hind": ([0, .5, 1], [-34, 2, 48], [0, .3, .7, 1], [48, 78, 4, -34])})
    C["jump"] = keyed(sk, .9, [
        (0, {"hips.y": -.10, "neck.pitch": 10, "head.pitch": -14}), (.16, {"hips.y": -.36, "hips.pitch": -5, "chest.pitch": -4, "neck.pitch": 24, "head.pitch": -18, "hB.cannon": -12, "hB.z": .12}), (.34, {"hips.y": .18, "hips.pitch": -27, "chest.pitch": 2, "neck.pitch": 6, "head.pitch": -4, "fB.y": .86, "fB.z": .44, "fB.cannon": 98, "fB.foot": 66, "hB.y": 0, "hB.z": -.22, "hB.foot": 38, "hB.cannon": 34, "ears.pitch": -20, "tail_1.pitch": 6}),
        (.56, {"hips.y": .62, "hips.pitch": -8, "spine.pitch": 3, "hB.y": .72, "hB.z": -.72, "hB.cannon": 62, "hB.foot": 66, "fB.y": .98, "fB.z": .60, "fB.cannon": 78, "neck.pitch": 14, "head.pitch": -14, "tail_1.pitch": 34}), (.9, {"hips.y": .60, "hips.pitch": 5, "chest.pitch": 2, "spine.pitch": 0, "fB.y": .86, "fB.z": .66, "fB.cannon": 40, "fB.foot": 40, "hB.y": .74, "hB.z": -.55, "hB.cannon": 60, "hB.foot": 50, "neck.pitch": 8, "head.pitch": -12, "tail_1.pitch": 26, "ears.pitch": -10})], base)
    C["land"] = keyed(sk, .65, [
        (0, {"hips.y": .34, "hips.pitch": 14, "fB.y": .10, "fB.z": .46, "fB.cannon": -24, "fB.foot": 10, "hB.y": .62, "hB.z": -.30, "hB.cannon": 52, "hB.foot": 40, "neck.pitch": -4, "head.pitch": -6, "tail_1.pitch": 24}), (.08, {"hips.y": .16, "fB.y": 0, "fB.z": .36, "fB.cannon": -18, "fB.foot": 0}),
        (.22, {"hips.y": -.28, "hips.pitch": 9, "chest.pitch": 6, "neck.pitch": 24, "head.pitch": -22, "fB.z": .20, "fB.cannon": 2, "hB.y": 0, "hB.z": .16, "hB.cannon": -16, "hB.foot": 0, "mane_1.pitch": -10}), (.40, {"hips.y": -.20, "hips.pitch": 1, "chest.pitch": 0, "neck.pitch": 4, "head.pitch": -10, "tail_1.pitch": -4, "mane_1.pitch": 6}), (.65, {"hips.y": -.10, "hips.pitch": 0, "neck.pitch": 10, "head.pitch": -14, "aB.z": 0, "aB.cannon": 0, "tail_1.pitch": 0, "mane_1.pitch": 0})], base)
    # one knee, then the other, and the back comes down to where a person can climb it
    kn = {"hips.y": -.42, "hips.pitch": 22, "chest.pitch": 8, "neck.pitch": 14, "head.pitch": -4, "front_l.z": -.50, "front_l.cannon": 84, "front_l.foot": 86, "front_l.y": .10, "front_r.z": .52, "front_r.cannon": -20, "hB.z": .06, "hB.cannon": -14, "ears.pitch": -14, "mane_1.pitch": -12}
    C["bow"] = keyed(sk, 2.6, [(0, {"neck.pitch": N0, "head.pitch": H0, "hips.y": -.045, "front_l.z": .07, "front_r.z": -.05, "front_l.y": 0}), (.30, {"front_l.y": .22, "front_l.z": -.10, "front_l.cannon": 60, "front_l.foot": 60, "neck.pitch": N0 - 6, "hips.y": -.06, "front_r.z": .10}), (.62, {"front_r.y": 0, "front_r.z": .30, "hips.y": -.18}), (1.15, kn), (1.40, {"hips.y": -.45, "neck.pitch": 20, "head.pitch": 4}), (1.8, {"head.yaw": 0}), (2.1, {"head.yaw": 20, "neck.yaw": 12}), (2.6, dict(kn, **{"head.yaw": 16, "neck.yaw": 12}))], stand)
    C["rear"] = keyed(sk, 1.9, [
        (0, {"hips.y": -.045, "hips.pitch": 0, "neck.pitch": N0, "head.pitch": H0}), (.26, {"hips.y": -.34, "hips.pitch": 3, "chest.pitch": 4, "neck.pitch": 18, "head.pitch": -8, "hB.z": .22, "hB.cannon": -16}), (.66, {"hips.y": -.10, "hips.z": -.24, "hips.pitch": -44, "chest.pitch": -8, "neck.pitch": 14, "head.pitch": 14, "front_l.y": 1.62, "front_l.z": .22, "front_l.cannon": 74, "front_l.foot": 62, "front_r.y": 1.45, "front_r.z": .10, "front_r.cannon": 92, "front_r.foot": 72, "hB.cannon": -2, "tail_1.pitch": 24, "ears.pitch": -26, "mane_1.pitch": 24}),
        (.90, {"hips.pitch": -50, "front_l.cannon": 40, "front_l.y": 1.9, "front_l.z": .55, "front_r.cannon": 100, "neck.pitch": 6, "head.pitch": 20}), (1.12, {"hips.pitch": -47, "hips.z": -.24, "hips.y": -.10, "front_l.cannon": 96, "front_l.y": 1.6, "front_l.z": .16, "front_r.cannon": 44, "front_r.y": 1.9, "front_r.z": .55, "jaw.pitch": 12}), (1.42, {"hips.pitch": -14, "hips.y": -.06, "front_l.y": .70, "front_l.z": .24, "front_l.cannon": 20, "front_r.y": .80, "front_r.z": .28, "front_r.cannon": 20, "fB.foot": 20, "jaw.pitch": 0}),
        (1.54, {"hips.pitch": 5, "hips.y": -.20, "hips.z": -.04, "fB.y": 0, "fB.z": .18, "fB.cannon": -10, "fB.foot": 0, "neck.pitch": 14, "head.pitch": -16, "hB.cannon": -8}), (1.9, {"hips.y": -.045, "hips.pitch": 0, "hips.z": 0, "chest.pitch": 0, "neck.pitch": N0, "head.pitch": H0, "front_l.z": .07, "front_r.z": -.05, "fB.cannon": 0, "hind_l.z": -.09, "hind_r.z": .10, "hB.cannon": 0, "tail_1.pitch": 0, "ears.pitch": 0, "mane_1.pitch": 0})], stand)
    return C


SPEC = dict(height=2.6, budget=5000, face_axis="+Z", loops=["idle", "graze", "walk", "run"], shots=["look", "jump", "land", "bow", "rear"])
