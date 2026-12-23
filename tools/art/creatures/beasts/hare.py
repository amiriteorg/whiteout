"""The mountain hare of docs/concept/turnaround-beasts-small.jpg. It is modelled as it is drawn, sitting: the long hind feet lie flat on the snow, the shanks are folded
away inside the haunches; the gaits lift the heels and unfold them. Numbers are shares of the height with the ears up."""
from .quad import *
from .kit import gait, keyed, _face
from .motion import clear_paws, land

TALL, MID = .43, .0
HIGH, FUR, SIDE, LOW, DEEP, DARK = lin("#DED7D2"), lin("#D0C8C1"), lin("#BFB6AE"), lin("#A8A097"), lin("#8A8179"), lin("#56504B")
TIP, INNER = lin("#494541"), lin("#B09F94")

# half cross-sections of the head from the nose back
FACE = [(.398, (0, .564), (.016, .562), (.029, .548), (.028, .525), (.015, .511), (0, .509)),
        (.374, (0, .602), (.022, .598), (.045, .572), (.050, .530), (.030, .501), (0, .497)),
        (.335, (0, .636), (.030, .631), (.064, .592), (.076, .535), (.048, .491), (0, .485)),
        (.295, (0, .692), (.034, .686), (.070, .632), (.096, .542), (.062, .488), (0, .479)),
        (.235, (0, .716), (.045, .708), (.086, .640), (.112, .545), (.076, .485), (0, .476)),
        (.165, (0, .716), (.050, .706), (.092, .630), (.111, .545), (.080, .490), (0, .47)),
        (.105, (0, .672), (.045, .660), (.080, .605), (.092, .540), (.070, .50), (0, .47)),
        (.070, (0, .595), (.030, .590), (.050, .57), (.055, .54), (.040, .51), (0, .50))]
JAW = [(.386, (0, .511), (.017, .511), (.013, .499), (0, .497)), (.350, (0, .502), (.036, .502), (.027, .487), (0, .485)), (.280, (0, .500), (.058, .500), (.040, .482), (0, .479))]
# the left ear: height, its front edge (x, z), its rear edge (x, z)
EAR = [(.685, (.012, .194), (.064, .124)), (.790, (.015, .176), (.120, .058)), (.880, (.040, .152), (.146, .018)), (.945, (.064, .118), (.143, .012)), (.982, (.088, .088), (.127, .032))]
EARTIP = (.110, .999, .060)


def form():
    f = Form("hare")
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.tube("torso", [(0, .215, -.176, .162, .174), (0, .320, -.088, .160, .198), (0, .390, .050, .145, .172), (0, .375, .140, .125, .130)], [hip, sp, ch, ch], .08)
    f.tube("neck", [(0, .440, .155, .100, .115), (0, .550, .165, .092, .100)], [ch, {"neck": .6, "head": .4}], .05)
    f.tube("breast", (0, .350, .158, .106, .100, .105), ch, .05)
    f.tube("belly", (0, .190, .000, .110, .112, .115), sp, .05)
    f.tube("seat", (.115, .085, -.200, .095, .085, .125), {"hind_upper_l": .7, "hips": .3}, .05, both=True)
    f.tube("thigh", (.145, .200, -.115, .095, .160, .170), {"hind_upper_l": .7, "hips": .3}, .035, both=True)
    f.tube("front", [(.052, .36, .10, .05, .06), (.050, .235, .110, .046, .05), (.046, .10, .150, .036, .036), (.046, .035, .170, .036, .036)], ch, .02, both=True, leg="front")
    f.tube("front_paw", (.048, .038, .200, .050, .038, .054), {"front_foot_l": 1.0}, .012, both=True, leg="front")
    f.tube("hind", [(.150, .25, -.17, .05, .06), (.150, .17, .03, .05, .05), (.150, .055, -.18, .04, .04), (.150, .034, .02, .04, .035)], hip, .02, both=True, leg="hind")
    f.tube("hind_paw", (.150, .034, .050, .053, .034, .061), {"hind_foot_l": 1.0}, .012, both=True, leg="hind")
    f.tube("tail", [(0, .12, -.29, .05, .05), (0, .125, -.34, .05, .05), (0, .13, -.38, .03, .03)], [{"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}], .02)
    return f


def ears(S, H):
    """Long spoons turned half outwards: a rim, a hollow, a rounded back, black tips."""
    for k, s in (("l", 1), ("r", -1)):
        w = {"ear_" + k: 1.0}
        R = []
        for i, (y, a, b) in enumerate(EAR):
            a, b = Q([a[0], y, a[1]]), Q([b[0], y - .012, b[1]])
            d = b - a
            n = xf.unit(Q([-d[2], 0, d[0]]))                                                    # the way the hollow looks: outwards and ahead
            e = (.30, .22, .20, .24, .30)[i]
            deep = (.012, .024, .020, .010, .002)[i]
            R.append([a, a + d * e - n * deep * .7, b - d * e - n * deep * .7, b, b - d * .28 - n * .042 * (1 - .18 * i), a + d * .28 - n * .042 * (1 - .18 * i)])
        t = Q(EARTIP)
        P = Q([q for r in R for q in r] + [t]) * H * [s, 1.0, 1.0]
        i0 = S.add_v(P, w)
        c = [P[6 * i:6 * i + 6].mean(0) for i in range(5)] + [P[-1]]
        cols = [()] * 2 + [(TIP, INNER, TIP, dk(TIP, .1), lt(TIP, .05), TIP)] + [(lt(TIP, .04), lt(TIP, .02), TIP, dk(TIP, .1), lt(TIP, .05), TIP)] * 2
        cols = [(HIGH, INNER, FUR, SIDE, mix(SIDE, FUR, .4), FUR), (HIGH, lt(INNER, .06), FUR, SIDE, mix(SIDE, FUR, .6), FUR)] + cols[2:]
        for i in range(5):
            for j in range(6):
                q = (6 * i + j, 6 * i + (j + 1) % 6)
                q = q + (6 * i + 6 + (j + 1) % 6, 6 * i + 6 + j) if i < 4 else q + (30,)
                m = P[list(q)].mean(0)
                ref = m - (c[i] + c[i + 1]) / 2
                if j < 3:                                                                       # rim and hollow look out, wherever they lie
                    ref = Q([.78 * s, 0, .62])
                _face(S, i0, P, [(q, cols[i][j])], ref)


def build():
    H = TALL
    f = form()
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    zy = lambda *a: [(z * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .545, .150), jaw=p(0, .505, .255), ears=p(.040, .700, .155), joints=dict(front=zy((.105, .365), (.070, .240), (.140, .100), (.170, .035)), hind=zy((-.165, .255), (.035, .185), (-.180, .055), (.015, .034))))
    sk.fold, sk.flex = {"front": .60, "hind": .42}, .955                                        # it rests with its hind legs folded further than others ever fold them
    S = Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H, np.abs(P[:, 0]) / H
        c = ramp(y + .20 * N[:, 1], [(.0, LOW), (.14, mix(LOW, SIDE, .6)), (.32, SIDE), (.50, FUR), (.66, HIGH)])
        c = blendc(c, LOW, .8 * xf.sm(-.1, -.7, N[:, 1]))
        c = blendc(c, FUR, .6 * xf.sm(.16, .22, x) * xf.sm(.08, .2, y))                                              # the haunches stand out from the flank
        c = blendc(c, DEEP, .55 * xf.sm(.14, .08, x) * xf.sm(.30, .16, y) * xf.sm(-.05, .02, z) * xf.sm(.15, .05, z))      # the shade behind the forelegs
        return blendc(c, HIGH, .8 * xf.sm(.25, .30, z) * xf.sm(.040, .022, x) * xf.sm(.3, .6, N[:, 1] + .3 * N[:, 2]))

    def leg(P, N):
        y = P[:, 1] / H
        return blendc(ramp(y, [(.0, SIDE), (.10, mix(SIDE, FUR, .6)), (.30, FUR)]), LOW, .7 * xf.sm(.1, -.6, N[:, 2]))
    paws(S, f, mix(SIDE, FUR, .75), DARK, n=3, heel=1.0, high=2.1, gap=.10)
    g = part(f, "body", drop=("tail", "front", "hind", "front_paw", "hind_paw"))
    net = hide(S, g, 440, .010 * H, paint, crisp=.94, light=.30, step=.095, floor=.004, long_=True, sink=lambda V: np.where((V[:, 1] > .46 * H)[:, None], tuck(.13 * H, .26 * H, .56 * H, .60)(V), V))
    b = lambda e, *q: {"%s_%s_l" % (e, k): 1 / len(q) for k in q}
    column(S, Q([(.054, .340, .110, .050, .056), (.050, .235, .122, .046, .050), (.047, .150, .132, .040, .048), (.046, .090, .150, .037, .043), (.047, .040, .172, .038, .036)]) * H, leg,
           [b("front", "upper"), b("front", "upper", "lower"), b("front", "lower"), b("front", "lower", "cannon"), b("front", "cannon", "foot")])
    column(S, Q([(.140, .185, -.035, .046, .046), (.147, .122, -.095, .046, .052), (.150, .062, -.172, .034, .036)]) * H, leg, [{"hind_upper_l": .7, "hips": .3}, b("hind", "lower"), b("hind", "lower", "cannon")])
    for s in (1, -1):                                                                              # the long hind foot, flat on the snow
        P = Sculpt()
        w = [b("hind", "cannon", "foot"), b("hind", "cannon"), b("hind", "cannon")]
        R = [[(0, h * H, z * H), (r * .62 * H, h * .92 * H, z * H), (r * H, .012 * H, z * H), (r * .9 * H, .001 * H, z * H), (0, .001 * H, z * H)] for z, h, r in ((.045, .066, .045), (-.08, .072, .042), (-.215, .078, .034))]
        loft(P, R, lambda V, N: np.where((V[:, 1] < .007 * H)[:, None], DARK, mix(SIDE, FUR, .5)), [q if s > 0 else flip(q) for q in w], crisp=1.0, rear=True)
        S.add(P, None, Q([s * .150 * H, 0, 0]))
    hd = {"head": 1.0}
    loft(S, section(FACE, H, MID), paint, hd, net, crisp=.92, light=.28)
    loft(S, section(JAW, H, MID), lambda P, N: np.repeat(mix(LOW, SIDE, .5)[None], len(P), 0), {"jaw": 1.0})
    T = [(-.262, .115, .050, .055), (-.300, .106, .074, .078), (-.345, .108, .078, .080), (-.385, .125, .056, .060), (-.404, .140, .024, .030)]
    tw = [{"tail_1": 1.0}, {"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}, {"tail_3": 1.0}]
    a = np.linspace(np.pi / 2, -np.pi / 2, 5)
    loft(S, [[(rx * np.cos(q) * H, (y + ry * np.sin(q)) * H, z * H) for q in a] for z, y, rx, ry in T], lambda P, N: ramp(N[:, 1], [(-1.0, LOW), (-.2, SIDE), (.3, FUR), (.8, HIGH)]), tw, crisp=1.0, rear=True)
    ears(S, H)
    eyes(S, net, p(.068, .622, .290), (.80, .12, .60), .034 * H, .0220 * H, -10, lin("#4A4038"), lin("#2A2522"), lid=.74, round_=.78, brow=1.06, sink=.6, catch=.16, glint=lin("#CFC8C2"),
         shape=[(1.05, .0), (.50, .82), (-.35, .92), (-1.0, .20), (-.55, -.68), (.45, -.78)])
    mouth(S, net, [(.519 * H, .396 * H), (.515 * H, .375 * H), (.521 * H, .335 * H)], mix(DEEP, DARK, .5), .006 * H)
    nose(S, p(0, .545, .397), .048 * H, .032 * H, .010 * H, lin("#3A3533"), tilt=16)
    m = Mover(sk, S, .50 * H, (0.0, 0.0), p(0, .540, .408), tailmin=.002)
    clips(m, H)
    return sk, S, m.C, m.speeds


def clips(m, H):
    sk, S, C = m.sk, m.S, m.C
    m.idle(4.0, turn=1.1, roll=6)
    d = m.bow(.012 * H, 62, **{"hips.pitch": 14, "hips.y": .02 * H, "chest.pitch": 20, "fB.z": .06 * H, "hB.cannon": 8, "ears.pitch": -22})
    m.down("graze", 2.8, d, chew=8, sweep=9, nod=4, beats=8)
    # up on its hind legs to see over the snow
    up = {"hips.pitch": -34, "hips.y": .05 * H, "chest.pitch": -8, "neck.pitch": 22, "head.pitch": 18, "ears.pitch": 6, "fB.y": .25 * H, "fB.z": -.02 * H, "fB.cannon": 62, "fB.foot": 74, "hB.cannon": 6}
    z = {k: 0 for k in up}
    m.key("look", 2.4, [(0, dict(z, **{"head.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0})), (.32, dict(up)), (.70, {"head.yaw": 26}), (.95, {"ear_l.yaw": 0}), (1.1, {"ear_l.yaw": 24}), (1.30, {"head.yaw": -26, "ear_l.yaw": 0}), (1.65, {"head.yaw": -24, "ear_r.yaw": 18}), (1.95, dict(up, **{"head.yaw": -4, "ear_r.yaw": 0})), (2.4, dict(z, **{"head.yaw": 0}))], breath=2)

    def hop(b, fl, low, lean, top=.34):
        return lambda p, W: {"hips.y": low + b * W(top) + b * .2 * W(top - .24, 2), "hips.pitch": lean - fl * W(.0), "spine.pitch": fl * .7 * W(.02), "chest.pitch": -lean * .55 + fl * .8 * W(.06), "neck.pitch": 6 - fl * .4 * W(.1), "head.pitch": -lean * .45 - 6 + fl * .1 * W(.14), "tail_1.pitch": 10 * W(.2), "tail_1.yaw": 0 * p}
    cn = {"front": ([0, .5, 1], [-9, 21, 57], [0, .4, .8, 1], [57, 107, 27, -9]), "hind": ([0, .4, 1], [14, 36, 84], [0, .3, .7, 1], [84, 80, 26, 14])}
    ft = ([0, .5, 1], [0, 0, 44], [0, .4, .8, 1], [44, 60, 8, 0])
    ear = lambda a, b, h: (lambda p, W: dict(h(p, W), **{"ears.pitch": a + b * W(.45), "ear_l.pitch": a + b * W(.45), "ear_r.pitch": a - 3 + b * W(.50)}))

    def go(n, v, frames, duty, phase, lift, body, mid, k, cn=cn):
        c = gait(sk, v, frames, duty, phase, lift, body, mid, cannon=cn, foot=ft, k=k, fps=60)
        clear_paws(sk, S, c)
        c["fps"] = 60
        C[n], m.speeds[n] = c, v
    go("walk", 1.0, 30, (.34, .36), (.46, .56, .0, .02), (.06 * H, .035 * H), ear(-8, 7, hop(.030 * H, 8, .060 * H, 24, .58)), (.03 * H, -.13 * H), (.22, .05), dict(cn, hind=([0, .4, 1], [8, 26, 58], [0, .3, .7, 1], [58, 46, 18, 8])))
    go("run", 9.0, 18, (.05, .05), (.44, .54, .0, .03), (.12 * H, .10 * H), ear(-52, 8, hop(.080 * H, 26, .095 * H, 24)), (.0, -.05 * H), (.22, .10))
    J = [(0, {"hips.y": 0, "hips.pitch": 0}), (.10, {"hB.y": 0, "hB.z": 0, "hB.cannon": 6, "hips.y": -.012 * H, "hips.pitch": 4, "chest.pitch": 6, "ears.pitch": -18}),
         (.18, {"hips.y": .12 * H, "hips.pitch": -12, "hB.cannon": 44, "hB.foot": 12, "hB.y": 0, "hB.z": 0}),
         (.27, {"hips.y": .52 * H, "hips.pitch": -20, "chest.pitch": 0, "hB.y": .20 * H, "hB.z": -.34 * H, "hB.cannon": 84, "hB.foot": 60, "fB.y": .55 * H, "fB.z": .14 * H, "fB.cannon": 70, "fB.foot": 50}),
         (.40, {"hips.y": .86 * H, "hips.pitch": 6, "hB.y": .66 * H, "hB.z": -.12 * H, "hB.cannon": 58, "hB.foot": 30, "ears.pitch": -44, "fB.y": .74 * H}),
         (.54, {"hips.y": .26 * H, "hips.pitch": 20, "chest.pitch": -6, "fB.y": .13 * H, "fB.z": .06 * H, "fB.cannon": 4, "fB.foot": 0, "hB.y": .28 * H, "hB.z": .04 * H, "hB.cannon": 28, "hB.foot": 0}),
         (.60, {"hips.y": .07 * H, "hips.pitch": 13, "fB.y": 0, "fB.z": .04 * H, "hB.y": .10 * H, "hB.z": .06 * H, "hB.cannon": 12}),
         (.70, {"hips.y": 0, "hips.pitch": 0, "chest.pitch": 0, "hB.y": 0, "hB.z": 0, "hB.cannon": 0, "fB.z": 0, "fB.cannon": 0, "ears.pitch": 0})]
    C["jump"] = keyed(sk, .7, J, m.st)
    land(sk, S, C["jump"])
    m.tails()
    print("MOVE", m.report())
