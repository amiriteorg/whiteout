"""Musk ox: 1.4 m at the hump. A wool rug with a face: pale saddle, rust and umber flanks, a dark skirt to the hocks, horns like a parting."""
from .hunter import *
from .kit import _face

PALE, RUST, UMBER, DARKB, BLACKB = lin("#CDBFB0"), lin("#A06A50"), lin("#7C5F54"), lin("#4C424A"), lin("#38333D")
HORN, HORN_D, LEG, HOOF_, NOSE_ = lin("#E0D3C2"), lin("#8C7B70"), lin("#CFC0B2"), lin("#3A3740"), lin("#C2AFA6")


def geometry_():
    return dict(hips=(0, 1.00, -.56), spine=(0, 1.08, -.12), chest=(0, 1.08, .34), neck=(0, 1.08, .62), head=(0, 1.00, .92), jaw=(0, .88, 1.00), ear=(.235, 1.06, .86), tail=((0, 1.04, -.92), (0, .94, -.97), (0, .84, -.99)),
                front=[(.38, .84), (.29, .58), (.36, .31), (.345, .10)], front_x=.20, front_toe=.115, hind=[(-.56, .88), (-.42, .62), (-.70, .36), (-.64, .10)], hind_x=.20, hind_toe=.115)


def build():
    sk = Beast(geometry_())
    J = sk.J
    S = Sculpt()
    rg = rnd(14)
    c = Clay(.05)
    hip, sp, ch, nk = {"hips": 1.0}, {"spine": 1.0}, {"chest": 1.0}, {"neck": 1.0}
    c.egg((0, .98, .30), (.43, .43, .46), {"chest": .75, "spine": .25}, .12)
    c.egg((0, .97, -.16), (.43, .37, .52), sp, .15)
    c.egg((0, .93, -.60), (.38, .35, .36), hip, .12)
    c.egg((0, 1.23, .30), (.24, .18, .36), ch, .14)                      # hump
    c.limb((0, 1.06, .50), (0, 1.02, .86), (.33, .34), (.23, .24), (ch, nk), .10)
    f, h = ([J["%s_%s_l" % (a, s)] for s in SEG] for a in ("front", "hind"))
    b = lambda n: {n + "_l": 1.0}
    c.limb(f[0] - [0, .06, 0], f[1], (.12, .15), (.095, .11), b("front_upper"), .05, both=True)
    c.limb(f[1], f[2], (.095, .11), (.072, .080), b("front_lower"), .03, both=True)
    c.limb(f[2], f[3], (.072, .080), (.070, .076), b("front_cannon"), .03, both=True)
    c.limb(h[0] - [0, .08, 0], h[1], (.14, .20), (.10, .13), b("hind_upper"), .05, both=True)
    c.limb(h[1], h[2], (.10, .13), (.070, .085), b("hind_lower"), .03, both=True)
    c.limb(h[2], h[3], (.070, .085), (.070, .076), b("hind_cannon"), .03, both=True)
    skin(S, c, 560, .042, lambda p, n: mix(LEG, UMBER, .15 * rg.rand()) if p[1] < .52 else (mix(PALE, RUST, .2) if n[1] > .6 else UMBER))
    for e, k, s in LEGS:
        hoof(S, J["%s_foot_%s" % (e, k)], {"%s_foot_%s" % (e, k): 1.0}, .100, .10, HOOF_, LEG)
        leaf(S, J["%s_foot_%s" % (e, k)] + [0, .06, .06], (0, -1, .25), .13, .15, (0, .1, 1), LEG, {"%s_cannon_%s" % (e, k): 1.0}, .2)
    # wool in four rows, each longer and darker than the one above
    rows = ((.44, 22, .62, .25, -.02), (.72, 20, .58, .26, .0), (1.02, 18, .46, .26, .0), (1.34, 13, .34, .27, .0))
    for r, (_, m, l, wd, _) in enumerate(rows):
        for i in range(m):
            a = 2 * math.pi * (i + .5 * (r % 2)) / m
            sd, fw = math.sin(a), math.cos(a)
            z = -.13 + fw * (.80 - .10 * r)
            x = sd * .8
            y = (.66, .86, 1.06, 1.24)[r] + (.05 if fw > .3 else 0) * r
            if r == 3 and abs(fw) > .97:
                continue
            o = np.array([sd, .25 * r, fw * .9])
            p, n = c.cast(np.array([0, y, z * .55]) + xf.unit(np.array([sd * .9, .12 * r, fw * .8])) * 1.6, -np.array([sd * .9, .12 * r, fw * .8]))
            if p[1] < .50:
                p[1] = .50
            back = fw < -.1
            top = mix(PALE, RUST, .15 * rg.rand()) if -.35 < z < .25 else mix(PALE, UMBER, .45)
            col = (mix(DARKB, BLACKB, rg.rand()), mix(DARKB, UMBER, .7 * rg.rand()), mix(RUST, UMBER, .75 * rg.rand()) if back else mix(UMBER, DARKB, .8 * rg.rand()), top)[r]
            ll = l * (1 + rg.uniform(-.12, .12)) * (1.0 if r else min(1.0, (p[1] - .27) / .50))
            leaf(S, p, (sd * .10, -1, fw * .06), ll, wd * (1 + rg.uniform(-.1, .1)), n * [1, .4, 1] + rg.uniform(-.08, .08, 3), col, c.weights(p[None])[0], .15, sink=-.005, curl=.02, back=r == 0, wide=.5)
    for i in range(7):            # the parting over the hump, hanging forward over the brow
        for s in (1, -1):
            z = .56 - .17 * i
            p, n = c.cast(np.array([s * .10, 2.0, z]), (0, -1, 0))
            leaf(S, p, (s * .9, -.35, -.25 if i else .5), .40, .27, n, mix(PALE, RUST, .30 * rg.rand() + .08 * i), c.weights(p[None])[0], .14, sink=0, curl=-.10, back=False)
    for i in range(5):            # tail tuft
        a = (i - 2) * .5
        leaf(S, J["tail_1"] + [math.sin(a) * .10, .02, .02], (math.sin(a) * .3, -1, -.22), .34, .17, (math.sin(a), .1, -1), mix(UMBER, RUST, rg.rand()), {"tail_1": .6, "tail_2": .4}, .17)
    head(S, J, rg)
    C, st, key = moves(sk, 1.2, 1.2, 6.0, 30, 30, 10, -4, 0, 12, duty=(.66, .66), gallop=(.14, .14), lift=(.075, .07), sink=(.045, .06), bob=.010)
    u = 1.0
    dn = {"neck.pitch": 34, "head.pitch": 14, "chest.pitch": 11, "hips.pitch": 7, "hips.y": -.06, "front_l.z": .12, "front_r.z": -.06}
    C["graze"] = key(4.4, [(0, dict(dn, **{"jaw.pitch": 2, "head.yaw": 0, "neck.yaw": 0})), (.4, {"jaw.pitch": 11, "head.pitch": 19}), (.8, {"jaw.pitch": 2, "head.pitch": 11}), (1.2, {"jaw.pitch": 11, "head.yaw": 7}), (1.6, {"jaw.pitch": 2, "neck.yaw": 9, "head.pitch": 17}), (2.0, {"jaw.pitch": 11}), (2.4, {"jaw.pitch": 2, "neck.pitch": 31, "neck.yaw": 5, "head.yaw": -5, "ear_l.yaw": 22}), (2.8, {"jaw.pitch": 11, "ear_l.yaw": 0}), (3.2, {"jaw.pitch": 2, "neck.yaw": -9}), (3.8, {"jaw.pitch": 11, "head.pitch": 18}), (4.4, dict(dn, **{"jaw.pitch": 2}))], st, True)
    C["stamp"] = key(1.9, [(0, {"neck.pitch": 10, "head.pitch": -4, "hips.y": -.024, "front_l.z": .042, "front_l.y": 0, "front_l.cannon": 0, "front_l.foot": 0}), (.35, {"neck.pitch": 24, "head.pitch": 14, "hips.y": -.05, "hips.x": -.03, "ears.pitch": -14}), (.62, {"front_l.y": .30, "front_l.z": .10, "front_l.cannon": 74, "front_l.foot": 40, "chest.pitch": -2}), (.76, {"front_l.y": .27, "front_l.z": .14}),
                           (.84, {"front_l.y": 0, "front_l.z": .12, "front_l.cannon": 0, "front_l.foot": 0, "hips.y": -.085, "chest.pitch": 5, "head.pitch": 20}), (.95, {"hips.y": -.06, "chest.pitch": 3}), (1.05, {"front_l.y": 0, "front_l.z": .12}), (1.18, {"front_l.y": .04, "front_l.z": .02, "front_l.cannon": 30, "front_l.foot": 24}), (1.32, {"front_l.y": 0, "front_l.z": -.10, "front_l.cannon": 14, "front_l.foot": 10, "head.yaw": 0}), (1.45, {"head.yaw": 10, "front_l.y": .05}), (1.6, {"head.yaw": -8, "front_l.y": 0, "front_l.z": .042, "front_l.cannon": 0, "front_l.foot": 0}),
                           (1.9, {"neck.pitch": 10, "head.pitch": -4, "hips.y": -.024, "hips.x": 0, "chest.pitch": 0, "ears.pitch": 0, "head.yaw": 0})], st)
    return sk, S, C, dict(walk=1.2, run=6.0)


def head(S, J, rg):
    o = J["head"]
    w = {"head": 1.0}
    H = Clean()
    c = Clay(.03)
    M = xf.rx(38)                       # carried low, brow first
    c.egg((0, .04, .04), (.165, .175, .19), w, .05)
    c.limb((0, .02, .10), (0, -.03, .40), (.140, .135), (.095, .085), w, .06)
    c.egg((.045, -.03, .41), (.060, .065, .055), w, .03, both=True)
    skin(H, c, 130, .026, lambda p, n: NOSE_ if p[2] > .37 else (mix(DARKB, UMBER, .5 * rg.rand()) if p[2] < .30 else mix(UMBER, NOSE_, .4)))
    j = Clay(.03)
    j.limb((0, -.09, .10), (0, -.10, .37), (.09, .05), (.062, .035), {"jaw": 1.0}, .02)
    skin(H, j, 30, .028, lambda p, n: mix(NOSE_, UMBER, .4))
    n = xf.unit(np.array([.88, .20, .42]))
    p, _ = c.cast(np.array([.12, .055, .19]) + n * .5, -n)
    eye(H, p + n * .004, n, .024, w, lin("#8A5A3C"), lin("#1F1C24"), 0, 8, pupil=lin("#17151B"))
    for s in (1, -1):
        q = lambda *a: np.array(a, float) * [s, 1, 1]
        for x, y in ((.032, .40),):       # nostrils
            k = H.add_v([q(x, -.005, .462), q(x + .026, .012, .452), q(x + .022, -.022, .455)], w)
            v = [H.v[k + i] for i in range(3)]
            _face(H, k, v, [((0, 1, 2), DARK)], np.array([0, 0, 1.0]))
        # horn: a flat boss on the brow, down past the cheek, then out and up
        pts = [q(.012, .195, .10), q(.10, .200, .10), q(.205, .115, .09), q(.265, -.045, .12), q(.330, -.120, .20), q(.415, -.085, .27), q(.445, .030, .30)]
        S_ = Sculpt()
        S_.pole(pts, [(.080, .050), (.085, .055), (.066, .052), (.050, .046), (.040, .038), (.027, .026), .004], [HORN, HORN, HORN, lt(HORN, .1), HORN, HORN_D, dk(HORN_D, .3)], 6, w)
        H.add(S_)
        for y, z, l, a in ((.10, -.04, .34, -.5), (-.03, .0, .36, -.9), (-.12, .10, .28, -1.2)):       # cheek wool
            leaf(H, q(.13, y, z), q(.35, a, -.45), l, .17, q(1, 0, .3), mix(DARKB, UMBER, rg.rand()), w, .18)
    for i in range(3):
        leaf(H, (.07 * (i - 1), .21, .03), (.35 * (i - 1), .1, -1), .30, .20, (0, 1, .1), mix(PALE, UMBER, .25 * i), w, .16)
    for i in range(3):
        leaf(H, (.05 * (i - 1), -.10, .20 - .05 * i), (.1 * (i - 1), -1, -.25), .30, .13, (0, 0, 1), DARKB, {"jaw": 1.0}, .18)
    H2 = Sculpt()
    H2.add(H, M @ np.eye(3), o)
    S.add(H2)
    for k, s in (("l", 1), ("r", -1)):
        ear(S, J["ear_" + k], (s * 1, -.05, -.35), .15, .085, (0, .1, 1), DARKB, UMBER, {"ear_" + k: 1.0})


SPEC = dict(height=1.4, budget=2500, ao=.26, loops=["idle", "graze", "walk", "run"], notes="stamp strikes at 0.84 s with the left forefoot, then rakes back")
