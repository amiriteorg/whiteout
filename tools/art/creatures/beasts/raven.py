"""The raven of docs/concept/turnaround-beasts-small.jpg: blue-black plates, a heavy bill, a long wedge of a tail. Numbers are shares of its height."""
from .bird import *

TALL = .43
PALE, BLUE, SLATE, COAL, INK, NIGHT = lin("#70737E"), lin("#5C5F69"), lin("#484A52"), lin("#3D3F45"), lin("#35373B"), lin("#2C2D31")
BILLTOP, BILL, BILLLOW, LEG = lin("#777A80"), lin("#5F6267"), lin("#47494D"), lin("#424449")

# the folded wing's shield, from the back's middle down to its lower edge: (x, y, z), front to rear
SHIELD = [[(.110, .752, .130), (.095, .712, .000), (.075, .655, -.130), (.060, .560, -.290), (.100, .452, -.470)],
          [(.210, .722, .200), (.230, .690, .050), (.203, .642, -.090), (.153, .543, -.270), (.102, .451, -.470)],
          [(.246, .597, .240), (.280, .560, .010), (.262, .530, -.155), (.195, .455, -.340), (.104, .450, -.470)],
          [(.228, .490, .160), (.252, .372, .040), (.242, .378, -.070), (.175, .420, -.280), (.106, .448, -.470)]]
MANTLE = [[(0, .762, .100), (0, .736, -.010), (0, .688, -.122), (0, .589, -.289), (0, .474, -.445)],
          [(.150, .752, .100), (.146, .727, -.010), (.122, .672, -.122), (.090, .572, -.270), (.002, .479, -.445)]]
# the tail from its root to its tip: z, top, middle, bottom, half width
TAIL = [(-.150, .440, .360, .250, .085), (-.400, .352, .270, .192, .085), (-.600, .258, .165, .106, .078), (-.760, .168, .108, .074, .055), (-.846, .102, .094, .086, .012)]


def build():
    H = TALL
    f = Form("raven", .04)
    b, n, h = {"body": 1.0}, {"neck": 1.0}, {"head": 1.0}
    f.tube("trunk", [(0, .390, -.230, .090, .110), (0, .440, -.040, .180, .200), (0, .536, .110, .200, .206), (0, .640, .200, .168, .160)], [b, b, b, {"body": .7, "neck": .3}], .08)
    f.tube("neck", [(0, .660, .250, .150, .165), (0, .776, .232, .134, .152)], [{"body": .5, "neck": .5}, {"neck": .4, "head": .6}], .06)
    f.tube("skull", (0, .850, .288, .117, .092, .120), h, .05)
    f.at(H)
    p = lambda x, y, z: Q([x, y, z]) * H
    J = dict(body=p(0, .45, .02), neck=p(0, .66, .20), head=p(0, .80, .26), jaw=p(0, .815, .39), tail=p(0, .37, -.18), leg=p(.110, .34, .045), shank=p(.108, .180, -.036), foot=p(.105, .036, .050),
             fold=p(.15, .66, .13), wing=[p(.13, .60, .14), p(.52, .64, .20), p(.98, .63, .16), p(1.38, .60, .02)])
    sk = Perch(J, .055 * H)
    J = sk.J
    S = Coat()

    def paint(P, N):
        x, y, z = np.abs(P[:, 0]) / H, P[:, 1] / H, P[:, 2] / H
        c = ramp(y + .10 * N[:, 1], [(.20, NIGHT), (.42, INK), (.60, COAL), (.80, mix(COAL, SLATE, .7)), (.96, mix(SLATE, BLUE, .6))])
        c = blendc(c, NIGHT, .5 * xf.sm(.0, -.7, N[:, 1]))
        return blendc(c, BLUE, .5 * xf.sm(.2, .8, N[:, 1]) * xf.sm(.5, .7, y))
    # each thigh goes with its own foot
    for s in (1, -1):
        k = "l" if s > 0 else "r"
        d = s * .055 * H
        R = [(s * .120 * H, .370 * H, .025 * H + d * .4, .088 * H, .115 * H), (s * .120 * H, .270 * H, .004 * H + d * .8, .068 * H, .084 * H), (s * .109 * H, .178 * H, -.036 * H + d, .030 * H, .036 * H)]
        column(S, R, paint, [{"leg_" + k: .8, "body": .2}, {"leg_" + k: 1.0}, {"leg_" + k: 1.0}], light=.22, both=False)
    net = hide(S, f, 300, .012 * H, paint, crisp=.94, light=.34, step=.10, long_=True)
    # the bill: an arched ridge over a straight lower half
    up = [(.395, (0, .912), (.030, .905), (.078, .868), (.070, .835), (0, .830)), (.480, (0, .893), (.024, .883), (.052, .845), (.046, .818), (0, .812)), (.565, (0, .862), (.017, .852), (.033, .826), (.029, .803), (0, .798)), (.630, (0, .812), (.006, .808), (.010, .800), (.008, .792), (0, .790)), (.648, (0, .787), (.002, .786), (.003, .784), (.002, .782), (0, .781))]
    lo = [(.345, (0, .846), (.098, .846), (.070, .800), (0, .782)), (.390, (0, .834), (.074, .834), (.050, .796), (0, .782)), (.480, (0, .814), (.043, .813), (.030, .784), (0, .776)), (.565, (0, .799), (.026, .798), (.018, .782), (0, .778)), (.615, (0, .791), (.007, .790), (.005, .784), (0, .783))]
    dn = lambda K: [(z,) + tuple((x, y - .036) for x, y in q) for z, *q in ((.395 + (r[0] - .395) * .95, *r[1:]) for r in K[::-1])]
    loft(S, section(dn(up), H), lambda P, N: np.where((np.abs(N[:, 0]) < .55)[:, None], BILLTOP, BILL) * np.where(N[:, 1] < -.4, .6, 1.0)[:, None], h, crisp=.9, light=.2)
    loft(S, section(dn(lo), H), lambda P, N: np.repeat(BILLLOW[None], len(P), 0) * np.where(N[:, 1] < -.5, .75, 1.0)[:, None], {"jaw": 1.0}, crisp=.9, light=.2)
    eyes(S, net, p(.086, .866, .312), (.86, .20, .46), .021 * H, .021 * H, 0, lin("#1B1B1D"), lin("#121214"), lid=1.0, round_=.92, brow=1.0, sink=.2, catch=.24, pupil=lin("#0D0D0F"), glint=lin("#A7ABB4"),
         shape=[(1, .0), (.7, .7), (0, 1), (-.7, .7), (-1, 0), (-.7, -.7), (0, -1), (.7, -.7)])
    # folded wings, the mantle between them, the flight feathers under them
    F = {"fold_l": 1.0}
    m_ = lambda R: [[p(*q) for q in r] for r in R]
    tone = [[PALE, mix(BLUE, PALE, .6), mix(BLUE, PALE, .3), BLUE], [BLUE, mix(SLATE, BLUE, .6), mix(SLATE, BLUE, .75), mix(SLATE, BLUE, .5)], [mix(SLATE, COAL, .3), SLATE, mix(SLATE, COAL, .35), SLATE]]
    plate(S, m_(SHIELD), lambda i, j: tone[i][j], F, p(-.045, -.004, 0))
    both_ = {"fold_l": .5, "fold_r": .5}
    plate(S, m_(MANTLE), lambda i, j: (mix(BLUE, PALE, .8), mix(BLUE, PALE, .45), mix(BLUE, PALE, .65), mix(BLUE, PALE, .25))[j], lambda i, j: {"body": 1.0} if j == 0 else {"body": .4, "fold_l": .3, "fold_r": .3} if j == 1 else both_, p(0, -.030, .004))
    plate(S, m_([[(.004, .530, -.200), (.004, .486, -.400), (.010, .295, -.660)], [(.140, .490, -.220), (.110, .412, -.420), (.026, .294, -.660)], [(.243, .385, -.060), (.130, .320, -.400), (.030, .291, -.660)], [(.208, .300, -.060), (.090, .300, -.400), (.024, .290, -.660)]]),
          lambda i, j: ((SLATE, mix(SLATE, BLUE, .4)), (mix(SLATE, COAL, .5), SLATE), (INK, COAL))[i][j], F, p(-.020, -.006, 0))
    # the tail: a long wedge, notched where the feathers end
    tw = {"tail": 1.0}
    loft(S, section([(z, (0, a), (w * .62, a - (a - c) * .30), (w, c), (w * .45, d + (c - d) * .25), (0, d)) for z, a, c, d, w in TAIL], H), lambda P, N: np.where((N[:, 1] > .1)[:, None], mix(SLATE, BLUE, .5), INK), tw, crisp=.95, light=.25, rear=True)
    for s in (1, -1):
        blade(S, p(s * .040, .230, -.45), (s * .10, -.36, -1), .36 * H, .095 * H, (s * .45, 1, 0), mix(SLATE, BLUE, .25), tw, both=False, tip=.3)
    for k, s in (("l", 1), ("r", -1)):
        S.pole([J["shank_" + k] + Q([0, .012, 0]) * H, J["shank_" + k] * .5 + J["foot_" + k] * .5, J["foot_" + k]], [(.027 * H, .034 * H), (.022 * H, .030 * H), (.026 * H, .033 * H)], LEG, 5, [{"leg_" + k: .5, "shank_" + k: .5}, {"shank_" + k: 1.0}, {"shank_" + k: .5, "foot_" + k: .5}])
        foot(S, J["foot_" + k], LEG, k, s, .150 * H, .035 * H, ((-46, .95), (0, 1.0), (46, .95), (180, .80)), claw=INK)
    spread(S, sk, H, (mix(BLUE, PALE, .2), SLATE, COAL))
    air = {"body.pitch": 24, "neck.pitch": 6, "head.pitch": -28, "tail.pitch": -2}
    C = clips(sk, air)
    return sk, S, C, {"hop": .4, "fly": 9.0}
