"""The snowy owl of docs/concept/turnaround-beasts-large.jpg: white feathers in big lozenges, yellow eyes under a frown, black hooks on white feet.
It is made in the workshop of the moonfeather owl (owl.py): modelled and moved at that size, then brought down to its own 0.62 m."""
from .kit import _face
from .owl import *

SIZE = .62
SMALL, QUICK, REACH = SIZE / TALL, .56, .70            # its size, the length of its clips and the reach of its wings against the great owl's
TONES = dict(L=("#CFC7C4", "#DDD4CF", "#EBE1DB"), N=("#C6C0C2", "#D4CECE", "#E3DAD6"), B=("#D7CFCB", "#E3DAD5", "#EEE5DF"), M=("#D7CFCB", "#E3DAD5", "#EEE5DF"), W=("#D6CBC3", "#E4D9D1", "#EFE5DD"), C=("#B0A49B", "#C7BAB0", "#DACEC4"), D=("#8B817B", "#A2978F", "#B5AAA2"))
# under the folded wings it is dark: what lies there is painted paler and warmer, so that the back is white when the wings open
TONES["H"] = ("#F6E4D2", "#FFF0E0", "#FFF6EA")
TONES = {k: [lin(c) for c in v] for k, v in TONES.items()}
INK, HORN, HORN1, GOLD, FOOT, FOOT1 = lin("#1F1C1E"), lin("#33343A"), lin("#54575F"), lin("#E2AE2E"), lin("#B4A79C"), lin("#D0C4BA")

TRUNK = [(0, .200, -.385, .115, .088), (0, .330, -.262, .178, .163), (0, .470, -.090, .222, .213), (0, .600, .060, .228, .195), (0, .700, .120, .195, .165), (0, .765, .060, .152, .112)]
CLOAK = [(0, .700, .065, .190, .128), (0, .620, -.010, .245, .160), (0, .500, -.130, .268, .172), (0, .340, -.285, .272, .150), (0, .190, -.420, .185, .100), (0, .070, -.550, .090, .042)]
AXIS = Q([(0, .86, .17), (0, .74, .11), (0, .62, .04), (0, .49, -.08), (0, .34, -.24), (0, .18, -.40), (0, .05, -.54)])
FACE = [(.320, (0, .878), (.024, .874), (.038, .845), (.032, .790), (0, .772)), (.297, (0, .922), (.050, .914), (.086, .862), (.074, .772), (0, .742)), (.255, (0, .960), (.080, .948), (.134, .872), (.134, .762), (0, .712)),
        (.190, (0, .988), (.100, .966), (.166, .876), (.184, .750), (0, .680)), (.110, (0, .994), (.108, .966), (.175, .872), (.202, .738), (0, .660)),
        (.030, (0, .936), (.098, .912), (.160, .840), (.200, .718), (0, .640)), (-.045, (0, .815), (.070, .800), (.130, .750), (.165, .700), (0, .640))]
LEG = [(.080, .350, .000, .070, .100), (.080, .240, .000, .058, .078), (.082, .150, .003, .048, .060), (.084, .075, .008, .046, .054)]
JOINTS = {n: np.array(j) * TALL for n, j in dict(body=(0, .42, -.08), chest=(0, .56, .06), neck=(0, .70, .13), head=(0, .77, .165), jaw=(0, .80, .27), tail=(0, .33, -.25), tail_l=(.025, .32, -.27), tail_r=(-.025, .32, -.27), upper_leg=(.080, .355, -.010), lower_leg=(.080, .205, -.050), foot=(.084, .068, .000)).items()}

FOLDED = [("s", (.115, .690), (-.106, .474), .170, 3.7, "B"), ("s", (-.060, .650), (-.444, .374), .170, 3.4, "B"),
          ("s", (.200, .560), (-.033, .369), .135, 2.0, "L"), ("s", (.070, .520), (-.244, .258), .180, 1.6, "B"), ("s", (-.110, .455), (-.494, .119), .185, .8, "B"),
          ("s", (.130, .420), (-.122, .197), .130, .5, "C"), ("s", (-.030, .310), (-.250, .118), .120, -.3, "C"), ("s", (-.180, .240), (-.433, .030), .125, -.5, "C"), ("s", (-.340, .235), (-.645, .022), .120, -.2, "L")]
BACK = [("b", (0, .750), (0, .628), .190, 2.6, "B")]
MANTLE = [("b", (0, .640), (0, .430), .200, 1.6, "H"), ("b", (.100, .620), (.120, .400), .170, 1.0, "H"), ("b", (0, .440), (0, .230), .190, .8, "H"), ("b", (.085, .420), (.085, .200), .150, .3, "H")]     # seen in flight only
MIDDLE = [("b", (0, .610), (0, .335), .240, 3.8, "B"), ("b", (0, .360), (0, .103), .185, 1.0, "B")]
WINGS = [("b", (.095, .710), (.132, .535), .165, 4.4, "L"), ("b", (.165, .560), (.208, .318), .145, 2.8, "L"), ("b", (.090, .420), (.090, .153), .135, 1.8, "L")]
FRONT = [("f", (0, .755), (0, .650), .100, 4.3, "W"), ("f", (0, .720), (0, .509), .170, 3.4, "W"), ("f", (.060, .745), (.109, .553), .115, 2.8, "W"), ("f", (.125, .755), (.168, .600), .100, 2.4, "W"), ("f", (0, .600), (0, .344), .220, 1.8, "W"),
         ("f", (.085, .600), (.103, .376), .130, 1.3, "W"), ("f", (.150, .640), (.180, .440), .115, 1.6, "W"), ("f", (0, .450), (0, .237), .205, .8, "C"), ("f", (.085, .430), (.090, .260), .130, .4, "W"), ("s", (.000, .320), (-.111, .113), .090, .2, "C")]
HANG = [(.80, {"head": 1.0}), (.74, {"head": .4, "neck": .6}), (.68, {"neck": .5, "chest": .5}), (.60, {"chest": 1.0}), (.48, {"chest": .5, "body": .5}), (.40, {"body": 1.0}), (.32, {"body": .4, "tail": .6}), (.22, {"tail": 1.0})]


def build():
    with dressed(TONES=TONES, AXIS=AXIS, C0=JOINTS["chest"]):
        sk, S = body()
        C = clips(sk)
    # down to its own size: small birds are quick
    S.v = [Q(v) * SMALL for v in S.v]
    sk.J = {b: j * SMALL for b, j in sk.J.items()}
    for n, c in C.items():
        c["t"] = c["t"] * (QUICK if n in ("fly", "takeoff", "land") else .8)
        c["pos"] = {b: x * SMALL for b, x in c["pos"].items()}
    return sk, S, C, dict(fly=8.0, soar=10.0, dive=17.0)


def body():
    H = TALL
    sk = Owl(JOINTS, REACH, seat=False, level=7.0, droop=12.0)
    S = Coat()
    p = lambda x, y, z: Q([x, y, z]) * H
    hw, nk = {"head": 1.0}, {"neck": 1.0}
    b, ch = {"body": 1.0}, {"chest": 1.0}
    f = Form("snowy_owl", .05)
    f.tube("trunk", TRUNK, [{"body": .3, "tail": .7}, b, {"body": .6, "chest": .4}, ch, {"chest": .5, "neck": .5}, {"neck": .6, "head": .4}], .08)
    f.tube("breast", (0, .550, .088, .218, .205, .180), ch, .08)
    f.tube("thigh", [(.090, .390, -.030, .095, .125), (.080, .270, -.015, .060, .080)], {"upper_leg_l": 1.0}, .05, both=True)
    f.at(H)

    def paint(P, N):
        c = ramp(P[:, 1] / H, [(.24, TONES["C"][1]), (.45, TONES["W"][0]), (.62, TONES["W"][1])])
        back = blendc(np.repeat(TONES["L"][1][None], len(P), 0), TONES["H"][1], xf.sm(.72, .60, P[:, 1] / H)) 
        return blendc(back, c, xf.sm(-.25, .25, N[:, 2] - .15 * N[:, 1]))
    net = hide(S, f, 260, .014 * H, paint, crisp=.95, light=.24, step=.09, long_=True)

    def head(P, N):
        z = P[:, 2] / H
        c = blendc(np.repeat(TONES["W"][2][None], len(z), 0), TONES["N"][2], xf.sm(.20, .02, z))
        return blendc(c, TONES["W"][0], .6 * xf.sm(-.1, -.8, N[:, 1]))
    loft(S, section(FACE, H), head, [hw] * 5 + [{"head": .5, "neck": .5}, nk], net, crisp=.95, light=.24)
    look(S, net, p, H)
    g = Form("cloak", .05)
    g.tube("cloak", CLOAK, b, .06)
    g.tube("shoulder", (.150, .605, .075, .072, .105, .110), b, .06, both=True)
    g.at(H)
    V, T = g.skin(700, .014 * H, None, 4, True)
    full = Net(net.V, net.T)
    full.join(V, T)

    def stay(q):
        y = q[1] / H
        if y < .42 and q[2] > -.12 * H:
            return b
        for (h, u), (l, v) in zip(HANG, HANG[1:]):
            if y >= l:
                return wmix(v, u, min(1.0, (y - l) / (h - l)))
        return HANG[-1][1]
    plumage(S, full, FRONT, H, stay, net, 0, .007, .8)
    plumage(S, full, BACK, H, stay, None, 0, .0075, .8)
    plumage(S, net, MANTLE, H, stay, None, 0, .0075, .8)
    plumage(S, full, MIDDLE, H, {"fold_l": .5, "fold_r": .5}, None, 0, .0075, .8)              # between the wings, and gone with them
    plumage(S, full, FOLDED + WINGS, H, {"fold_l": 1.0}, None, 0, .0075, .8)
    shell(S, full, H)
    column(S, Q(LEG) * H, lambda P, N: blendc(np.repeat(TONES["W"][1][None], len(P), 0), TONES["C"][0], .8 * xf.sm(.1, -.7, N[:, 2]) + .35 * xf.sm(.20 * H, .34 * H, P[:, 1])),
           [{"upper_leg_l": 1.0}, {"upper_leg_l": .5, "lower_leg_l": .5}, {"lower_leg_l": 1.0}, {"foot_l": 1.0}])
    for k, s in (("l", 1), ("r", -1)):
        hooks(S, H, s, {"foot_" + k: 1.0})
    tail(S, sk.J, H, (0, .270, -.290), (0, .012, -.645), .135, 9, 0)
    W = spread((8, 6, (6, 5, 5), 4), (), False)
    for m, r in ((E3, "l"), (MIR, "r")):
        o = Sculpt()
        o.merge(W, M @ m * REACH, sk.J["chest"])
        o.w = [{n.replace("wing_l", "wing_" + r): x for n, x in w.items()} for w in o.w]
        S.merge(o)
    return sk, S


def look(S, net, p, H):
    """Yellow eyes with a black rim under two planes that fall towards the bill, the bill a dark hook."""
    hw = {"head": 1.0}
    eyes(S, net, p(.0730, .866, .270), (.50, .04, .86), .0310 * H, .0255 * H, 8, GOLD, INK, lid=.62, round_=.84, brow=1.22, front=True, sink=.2, catch=.15, glint=lin("#F4EFE6"), pupil=INK,
         shape=[(1.02, .28), (.60, .82), (-.25, .74), (-1.0, .10), (-.70, -.66), (.05, -1.0), (.76, -.66)])
    for s in (1, -1):                                                                                   # the frown: it falls from the temple to the bill and throws a shadow
        lo, hi = [], []
        for x, y, u, o in ((.016, .858, .030, .010), (.044, .884, .034, .017), (.080, .906, .034, .017), (.114, .916, .026, .012), (.138, .910, .012, .003)):
            for q, yy, k in ((lo, y, o), (hi, y + u, .001)):
                h = net.ray(p(s * x, yy, 1.0), Q([0, 0, -1.0])) or net.near(p(s * x, yy, .15))
                q.append(h[0] + (h[1] * .55 + Q([0, .1, .45])) * k * H)
        back = [q - Q([0, .15, 1.0]) * .035 * H for q in lo]
        V = Q(lo + hi + back)
        i = S.add_v(V, hw)
        for a in range(4):
            _face(S, i, V, [((a, a + 1, 6 + a, 5 + a), TONES["W"][2] if a in (1, 2) else TONES["W"][1])], Q([s * .3, .3, 1.0]))
            _face(S, i, V, [((a, a + 1, 11 + a, 10 + a), TONES["D"][0 if a < 2 else 1])], Q([0, -1.0, .3]))
    S.pole([p(0, .846, .308), p(0, .826, .334), p(0, .786, .341), p(0, .735, .328)], [(.0165 * H, .012 * H), (.0190 * H, .015 * H), (.0140 * H, .013 * H), .001], [HORN1, HORN1, HORN1, HORN], 6, hw)
    S.pole([p(0, .782, .306), p(0, .770, .324)], [(.013 * H, .009 * H), .002], INK, 4, {"jaw": 1.0})
    for s in (1, -1):                                                                                   # the corners of the mouth
        P = []
        for x, y, t in ((.010, .794, .0045), (.040, .792, .0040), (.075, .785, .0005)):
            h = net.ray(p(s * x, y, 1.0), Q([0, 0, -1.0]))
            P += [h[0] + Q([0, k * t, .004]) * H for k in (1, -1)]
        i = S.add_v(P, hw)
        for a in (0, 2):
            _face(S, i, P, [((a, a + 1, a + 3, a + 2), TONES["D"][0])], Q([s * .3, 0, 1.0]))


def hooks(S, H, s, w):
    """A broad white foot, three round toes in front and one behind, a black hook out of each."""
    P = Sculpt()
    R = [[(0, h, z), (x * .72, h * .92, z), (x, h * .40, z), (x * .85, .004, z), (0, .004, z)] for z, h, x in ((.075, .070, .056), (.020, .100, .064), (-.040, .090, .054), (-.095, .060, .036))]
    loft(P, [[Q(q) * H for q in r] for r in R], lambda V, N: np.where((N[:, 1] > .3)[:, None], FOOT1, FOOT), w, crisp=1.0, rear=True, light=.3)
    for x, z, an, q in ((-.050, .084, -14, .94), (.000, .098, 0, 1.0), (.052, .082, 16, .94), (0, -.075, 180, .80)):
        r = xf.ry(an)
        t = lambda y, d: (Q([x, 0, z]) + r @ Q([0, y * q, d * q])) * H
        P.pole([t(.058, -.050), t(.060, .000), t(.040, .032)], [(.028 * H, .034 * H), (.0300 * H, .040 * H), (.019 * H, .026 * H)], [FOOT1, FOOT1, FOOT], 6, w)
        P.pole([t(.064, .004), t(.078, .036), t(.055, .073), t(.004 / q, .086)], [(.014 * H, .014 * H), (.0185 * H, .021 * H), (.0145 * H, .018 * H), .001], [HORN1, HORN1, HORN1, HORN], 5, w)
    S.add(P, None, Q([s * .102, 0, 0]) * H)


SPEC = dict(height=SIZE, budget=3500, ao=.12, loops=["perch", "fly", "soar", "dive"], shots=["look", "ruffle", "takeoff", "land"], notes="fold_l/r and wing_l/r_1 swap by scale when the wings open; the lower leg bends backwards at the hock")
