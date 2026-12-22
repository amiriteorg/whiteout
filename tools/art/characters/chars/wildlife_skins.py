"""What the deer, the fox and the hare look like (docs/concept/wildlife.jpg). Bones and gaits stay in wildlife.py; the clay, leaves and
eyes come from the creature kit next door."""
import math
import os
import sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "creatures"))
from beasts import hunter  # noqa: E402
from beasts.kit import Beast, Clean, Sculpt, skin, leaf, eye, ear, hoof, branch, xf, lin, mix, lt, dk, rnd  # noqa: E402
from beasts.clay import Clay  # noqa: E402

INK = lin("#26242B")
SIDES = (("l", 1), ("r", -1))


# ------------------------------------------------------------------ deer
def deer(sk, bull):
    CREAM, SAND, BROWN, UMBER = lin("#E9E0D7"), lin("#C2AFA1"), lin("#94776A"), lin("#75605A")
    TAN, TAN_L, HOOF = lin("#A8866A"), lin("#C9AB8C"), lin("#403C44")
    J, S, rg = sk.J, Clean(), rnd(12 if bull else 14)
    b = 1.0 if bull else .88
    hip, sp, ch, nk = {"hips": 1.0}, {"spine": 1.0}, {"chest": 1.0}, {"neck": 1.0}
    c = Clay(.026)
    c.egg((0, 1.00, .18), (.195 * b, .245 * b, .34), {"chest": .75, "spine": .25}, .05)
    c.egg((0, 1.02, -.14), (.180 * b, .195 * b, .32), sp, .08)
    c.egg((0, 1.04, -.46), (.170 * b, .175, .25), hip, .07)
    c.limb((0, 1.115, -.56), (0, 1.13, -.06), (.09, .075), (.08, .065), (hip, sp), .08)
    c.limb((0, 1.13, -.06), (0, 1.17, .30), (.08, .065), (.085, .085 * b), (sp, ch), .07)
    c.egg((0, 1.00, .42), (.155 * b, .215 * b, .16), ch, .06)
    c.limb((0, 1.07, .36), (0, 1.345, .725), (.160 * b, .215 * b), (.092, .115), (ch, nk), .07)
    c.egg((.125 * b, 1.00, .34), (.070, .215, .14), {"chest": .7, "front_upper_l": .3}, .035, xf.rx(-16), both=True)
    c.egg((.115 * b, .90, -.42), (.090, .245, .19), {"hips": .45, "hind_upper_l": .55}, .04, xf.rx(-22), both=True)
    f, h = ([J["%s_%s_l" % (e, q)] for q in ("upper", "lower", "cannon", "foot")] for e in ("front", "hind"))
    w = lambda n: {n + "_l": 1.0}
    c.limb(f[0], f[1], (.074, .105), (.056, .072), w("front_upper"), .03, both=True)
    c.limb(f[1], f[2], (.056, .072), (.044, .051), w("front_lower"), .025, both=True)
    c.limb(f[2], f[3], (.043, .049), (.042, .047), w("front_cannon"), .02, both=True)
    c.limb(h[0] + [0, -.05, .02], h[1], (.080, .15), (.056, .080), w("hind_upper"), .035, both=True)
    c.limb(h[1], h[2], (.058, .086), (.041, .052), w("hind_lower"), .025, both=True)
    c.limb(h[2] + [0, .025, -.018], h[3], (.041, .054), (.042, .047), w("hind_cannon"), .018, both=True)

    def paint(p, n):
        x, y, z = abs(p[0]), p[1], p[2]
        if y < .80 and x > .05:                                     # legs: brown, pale over the hoof
            return mix(BROWN, UMBER, .35 + .5 * rg.rand()) if y < .58 else mix(BROWN, SAND, .5 * rg.rand())
        if z < -.62:
            return CREAM
        if z > .30:
            return mix(CREAM, SAND, .75 * rg.rand() ** 2) if y > .86 else mix(BROWN, SAND, .4)
        if n[1] < -.35 or y < .86:
            return mix(BROWN, SAND, .30 + .3 * rg.rand())            # belly band
        if y > 1.075 + .05 * math.sin(z * 14) and z < .17:
            return mix(BROWN, UMBER, .55 * rg.rand())                # saddle
        if z < -.34:
            return mix(BROWN, SAND, .25 + .5 * rg.rand())
        return mix(CREAM, SAND, .15 + .45 * rg.rand())
    skin(S, c, 700 if bull else 860, .016, paint)
    for e in ("front", "hind"):
        for k, s in SIDES:
            n = "%s_foot_%s" % (e, k)
            hoof(S, J[n], {n: 1.0}, .068, .105, HOOF, CREAM)
            cn, up = "%s_cannon_%s" % (e, k), xf.unit(J["%s_cannon_%s" % (e, k)] - J[n])
            S.pole([J[n] + up * .150, J[n] + up * .085, J[n] - [0, .022, -.006]], [(.043, .048), (.051, .057), (.052, .060)], CREAM, 6, [{cn: 1.0}, {cn: .8, n: .2}, {n: 1.0}])
            for a in (180,):
                d = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
                leaf(S, J[n] + d * .030 + [0, .035, .004], d * .5 - [0, 1, 0], .085, .062, d, CREAM, {n: 1.0}, .2, sink=.004, back=False)
    # the pale mane: shingles down the neck, longest under the throat
    coat = lambda p, th, u, r: mix(CREAM, SAND, .42 * r.rand() + (.12 if th < 0 else 0))
    rows = ((.12, 7, .19, .125), (.44, 8, .23, .145), (.78, 8, .25, .155)) if bull else ((.16, 7, .15, .115), (.60, 7, .18, .135))
    hunter.coat(S, c, (0, 1.32, .69), (0, 1.09, .42), rows, rg, coat, curl=.05, droop=.8, crest=.4, back=False)
    for i, (y, z) in enumerate(((1.24, .74), (1.15, .68), (1.05, .62), (.95, .56)) if bull else ((1.17, .68), (1.04, .60))):
        for s in (1, -1):
            p, n = c.cast((s * .035, y, z + .5), (0, 0, -1))
            leaf(S, p, (s * .10, -1, -.10), (.24 if bull else .19) - .02 * i, .115, n + [s * .3, 0, 0], mix(CREAM, SAND, .30 * rg.rand()), c.weights(p[None])[0], .16, sink=.004)
    for i, (d, l) in enumerate((((0, -.8, -.7), .17), ((.35, -1, -.5), .13), ((-.35, -1, -.5), .13))):
        leaf(S, J["tail_1"] + [.02 * (i - 1), .02, .03], d, l, .085, (d[0], .5, -1), CREAM, {"tail_1": 1.0}, .2)
    # head
    H, hw = Clean(), {"head": 1.0}
    q = Clay(.016)
    q.egg((0, .030, .000), (.074, .078, .105), hw, .02)
    q.limb((0, .018, .05), (0, -.014, .250), (.062, .068), (.047, .050), hw, .03)
    q.egg((0, -.014, .252), (.050, .048, .048), hw, .02)
    q.egg((.036, .055, .070), (.026, .020, .055), hw, .015, xf.ry(14), both=True)
    q.egg((.038, -.028, .045), (.034, .055, .070), hw, .025, both=True)

    def face(p, n):
        if p[2] > .272 and p[1] > -.030:
            return INK
        if p[2] > .222:
            return CREAM
        if n[1] < -.35 or p[2] < -.02 and p[1] < 0:
            return mix(SAND, CREAM, .5)
        return mix(BROWN, UMBER, .55 * rg.rand()) if n[1] > .15 or p[2] > .10 else mix(BROWN, SAND, .4)
    skin(H, q, 140, .0085, face)
    jw = Clay(.012)
    jw.limb((0, -.046, .06), (0, -.056, .230), (.040, .028), (.034, .018), {"jaw": 1.0}, .02)
    skin(H, jw, 26, .009, lambda p, n: CREAM)
    n = xf.unit(np.array([.86, .16, .48]))
    p, _ = q.cast(np.array([.062, .040, .092]) + n * .3, -n)
    eye(H, p + n * .003, n, .0185, hw, lin("#3B3238"), INK, 0, 10)
    B = Sculpt()
    B.add(H, xf.rx(12) * 1.14, J["head"])
    S.add(B)
    for k, s in SIDES:
        J["ear_" + k] = J["head"] + [s * .070, .080, -.030]
        ear(S, J["ear_" + k], (s, .72, -.26), .165, .092, (s * .45, -.1, 1), mix(BROWN, SAND, .3), mix(CREAM, SAND, .5), {"ear_" + k: 1.0})
        if not bull:
            continue
        o = J["head"]
        g = lambda *pts, r: branch(S, [o + np.array([s * x, y, z]) for x, y, z in pts], [a * 1.5 if a > .004 else a for a in r], TAN, hw, 5, tipcol=TAN_L)
        g((.032, .075, -.015), (.085, .175, -.085), (.205, .270, -.215), (.320, .430, -.270), (.355, .620, -.215), (.300, .800, -.085), r=(.026, .025, .025, .027, .025, .003))
        g((.350, .570, -.235), (.425, .690, -.255), (.440, .800, -.190), r=(.019, .015, .003))
        g((.338, .660, -.185), (.250, .770, -.200), (.215, .870, -.150), r=(.018, .014, .003))
        g((.300, .400, -.265), (.420, .455, -.315), (.485, .560, -.300), r=(.018, .014, .003))
        g((.250, .320, -.240), (.225, .430, -.330), (.250, .530, -.365), r=(.016, .012, .003))
        g((.060, .135, -.050), (.105, .195, .060), (.090, .290, .150), (.110, .365, .165), r=(.021, .018, .014, .003))       # brow tines
        g((.100, .200, .070), (.150, .250, .150), (.175, .330, .185), r=(.014, .011, .003))
    return S


# ------------------------------------------------------------------ fox
def fox_head(S, J, u, WHITE, CREAM, SHADE, rg):
    """In units u about the head joint: a ball of fur, a small pointed face, dark round eyes, no brow."""
    H, w = Clean(), {"head": 1.0}
    c = Clay(.03)
    c.egg((0, .05, .0), (.47, .43, .46), w, .08)
    c.egg((.25, -.10, .06), (.25, .25, .30), w, .12, both=True)
    c.limb((0, -.03, .28), (0, -.13, .80), (.20, .18), (.085, .085), w, .14)
    skin(H, c, 150, .035, lambda p, n: mix(WHITE, CREAM, .8 * rg.rand()) if n[1] > -.2 else mix(CREAM, SHADE, .4))
    j = Clay(.03)
    j.limb((0, -.22, .30), (0, -.225, .70), (.13, .08), (.055, .04), {"jaw": 1.0}, .03)
    skin(H, j, 22, .035, lambda p, n: CREAM)
    H.block((0, -.095, .875), (.13, .10, .08), INK, xf.rx(10), .02, w=w)
    n = xf.unit(np.array([.66, .22, .72]))
    p, _ = c.cast(np.array([.225, .065, .40]) + n * .8, -n)
    eye(H, p + n * .015, n, .088, w, lin("#4A3730"), INK, 0, 12, pupil=INK, high=.80)
    for s in (1, -1):
        for y, z, l, a in ((-.06, -.06, .40, -.45), (-.22, .06, .38, -.85)):
            leaf(H, (s * .42, y, z), (s * .55, a, -.60), l, .32, (s, .1, .35), mix(WHITE, CREAM, rg.rand()), w, .2, curl=.05, back=False)
    B = Sculpt()
    B.add(H, xf.rx(4) * u, J["head"])
    S.add(B)
    for k, s in SIDES:
        ear(S, J["ear_" + k], (s * .30, 1, -.12), .56 * u, .50 * u, (s * .42, .1, 1), WHITE, mix(CREAM, lin("#B99C9C"), .55), {"ear_" + k: 1.0})


def fox(sk, k):
    """Arctic fox: round, short in the face and the ears, all coat and tail."""
    H = .62 * k
    WHITE, CREAM, SHADE = lin("#F5F2F2"), lin("#E8E2E1"), lin("#CFC9D2")
    J, S, rg = sk.J, Clean(), rnd(23)
    p = lambda y, z: np.array([0, y * H, z * H])
    for n, q in (("head", p(1.13, .62)), ("jaw", p(1.07, .69)), ("tail_1", p(.90, -.66)), ("tail_2", p(.74, -.90)), ("tail_3", p(.55, -1.06))):
        J[n] = q
    for kk, s in SIDES:
        J["ear_" + kk] = np.array([s * .098 * H, 1.265 * H, .60 * H])
    c = hunter.body(sk, H, 1.46, 1.25, 1.14, .024)
    c.egg((0, .77 * H, -.10 * H), (.22 * H, .25 * H, .42 * H), {"spine": 1.0}, .06 * H)
    t = [{"hips": .5, "tail_1": .5}, {"tail_1": .5, "tail_2": .5}, {"tail_2": .4, "tail_3": .6}, {"tail_3": 1.0}]
    c.limb(p(.92, -.60), p(.80, -.84), np.array([.085, .085]) * H, np.array([.150, .155]) * H, (t[0], t[1]), .05 * H)
    c.limb(p(.80, -.84), p(.56, -1.06), np.array([.150, .155]) * H, np.array([.165, .170]) * H, (t[1], t[2]), .05 * H)
    c.limb(p(.56, -1.06), p(.36, -1.22), np.array([.165, .170]) * H, np.array([.045, .045]) * H, (t[2], t[3]), .05 * H)

    def paint(q, n):
        if n[1] < -.3 or q[1] < .34 * H:
            return mix(CREAM, SHADE, .55 * rg.rand())
        return mix(WHITE, CREAM, rg.rand()) if n[1] < .6 else lt(WHITE, .2)
    skin(S, c, 560, .0075, paint)
    hunter.paws(S, sk, H, .094, WHITE, CREAM, 2)
    fox_head(S, J, .36 * H, WHITE, CREAM, SHADE, rg)
    hunter.coat(S, c, J["head"] - [0, .06 * H, .02 * H], J["chest"] + [0, .06 * H, .0], ((.24, 8, .25 * H, .22 * H), (.80, 9, .28 * H, .24 * H)), rg,
                lambda q, th, u, r: mix(WHITE, CREAM, r.rand()) if th > -.4 else mix(WHITE, SHADE, .3 * r.rand()), droop=.7, crest=.3, curl=.03, back=False)
    for i, (y, z, x, l) in enumerate(((.80, -.86, .15, .30), (.66, -.98, .16, .32), (.50, -1.10, .13, .30))):       # the brush
        for s in (1, -1):
            q = np.array([s * x * H, y * H, z * H])
            leaf(S, q, (s * .12, -1, -.62), l * H, .20 * H, (s, .1, -.2), mix(WHITE, CREAM, rg.rand()), c.weights(q[None])[0], .2, sink=.01 * H, back=False)
    for z, y in ((-.20, .66), (.10, .62)):
        for s in (1, -1):
            q, n = c.cast(np.array([s * .6, y, z]) * H, (-s, .15, 0))
            leaf(S, q, (s * .05, -.75, -.65), .22 * H, .19 * H, n, mix(CREAM, SHADE, .5 * rg.rand()), c.weights(q[None])[0], .16, sink=.01 * H, back=False)
    return S


# ------------------------------------------------------------------ hare
def hare(sk, k, paw):
    WHITE, CREAM, SHADE = lin("#F4F1F2"), lin("#E4DEDF"), lin("#CBC6D0")
    J, S, rg = sk.J, Clean(), rnd(8)
    v = lambda *a: np.array(a, float) * k
    hip, sp, ch, nk = {"hips": 1.0}, {"spine": 1.0}, {"chest": 1.0}, {"neck": 1.0}
    c = Clay(.012)
    c.egg(v(0, .350, -.175), v(.130, .155, .195), hip, .03 * k)
    c.egg(v(0, .365, -.01), v(.112, .135, .18), sp, .06 * k)
    c.egg(v(0, .345, .16), v(.100, .135, .13), ch, .05 * k)
    c.limb(v(0, .365, .20), v(0, .485, .355), v(.080, .095), v(.056, .064), (ch, nk), .04 * k)
    c.egg(v(.100, .275, -.135), v(.056, .125, .140), {"hips": .65, "hind_upper_l": .35}, .02 * k, xf.rx(-14), both=True)
    f, h = ([J["%s_%s_l" % (e, q)] for q in ("upper", "lower", "cannon", "foot")] for e in ("front", "hind"))
    w = lambda n: {n + "_l": 1.0}
    c.limb(f[0], f[1], v(.040, .055), v(.032, .040), w("front_upper"), .02 * k, both=True)
    c.limb(f[1], f[2], v(.032, .040), v(.025, .028), w("front_lower"), .015 * k, both=True)
    c.limb(f[2], f[3], v(.025, .028), v(.023, .025), w("front_cannon"), .012 * k, both=True)
    c.limb(h[1], h[2], v(.046, .065), v(.028, .034), w("hind_lower"), .02 * k, both=True)
    c.limb(h[2], h[3], v(.027, .033), v(.027, .030), w("hind_cannon"), .012 * k, both=True)
    c.egg(v(0, .390, -.405), v(.052, .056, .056), {"tail_1": 1.0}, .012 * k)

    def paint(p, n):
        if n[1] < -.3 or p[1] < .10 * k:
            return mix(CREAM, SHADE, .5 * rg.rand())
        return mix(WHITE, CREAM, rg.rand()) if n[1] < .6 else lt(WHITE, .2)
    skin(S, c, 420, .0068, paint)
    for e, sz, l in (("front", .028, 1.0), ("hind", .036, 2.27)):
        for q, s in SIDES:
            n = "%s_foot_%s" % (e, q)
            paw(sz * k, WHITE, l)(S, J[n], {n: 1.0}, s)
    H, hw = Clean(), {"head": 1.0}
    q = Clay(.008)
    q.egg(v(0, .012, .000), v(.060, .060, .070), hw, .02 * k)
    q.limb(v(0, .004, .035), v(0, -.016, .098), v(.047, .046), v(.029, .029), hw, .025 * k)
    q.egg(v(.026, -.020, .045), v(.028, .030, .040), hw, .02 * k, both=True)
    skin(H, q, 120, .0036, lambda p, n: mix(WHITE, CREAM, rg.rand()) if n[1] > -.3 else CREAM)
    jw = Clay(.006)
    jw.limb(v(0, -.036, .03), v(0, -.038, .092), v(.026, .014), v(.016, .009), {"jaw": 1.0}, .01 * k)
    skin(H, jw, 20, .0036, lambda p, n: CREAM)
    H.block(v(0, -.006, .126), v(.020, .013, .010), mix(INK, lin("#9A7C80"), .35), xf.rx(8), .001, w=hw)
    n = xf.unit(np.array([.90, .16, .40]))
    p, _ = q.cast(v(.050, .022, .036) + n * .1, -n)
    eye(H, p + n * .0012, n, .0165 * k, hw, INK, lin("#8C7F86"), 0, 6, high=.72)
    B = Sculpt()
    B.add(H, xf.rx(14) * 1.06, J["head"])
    S.add(B)
    for kk, s in SIDES:
        d, j, ew = xf.unit(np.array([s * .16, 1, -.38])), J["ear_" + kk], {"ear_" + kk: 1.0}
        ear(S, j, d, .27 * k, .082 * k, (s * .5, .1, 1), WHITE, mix(CREAM, lin("#C9A9A6"), .45), ew)
        S.clump([j + d * .195 * k, j + d * .24 * k, j + d * .282 * k], [.050 * k, .036 * k, 0], [.013 * k, .012 * k, 0], (0, .2, -1), INK, ew)
        for y, z, l in ((-.012, .01, .070), (-.036, .03, .060)):
            leaf(S, J["head"] + v(s * .046, y, z), (s * .5, -.5, -.7), l * k, .05 * k, (s, 0, .4), CREAM, hw, .2, back=False)
    for i in range(6):          # breast fur
        s = 1 if i % 2 else -1
        p, n = c.cast(v(s * (.024 + .012 * (i // 2)), .40 - .045 * (i // 2), .6), (0, 0, -1))
        leaf(S, p, (s * .15, -1, -.1), .090 * k, .062 * k, n, mix(WHITE, CREAM, rg.rand()), c.weights(p[None])[0], .18, sink=.003 * k, back=False)
    return S
