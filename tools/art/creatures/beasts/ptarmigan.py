"""The ptarmigan of docs/concept/turnaround-beasts-small.jpg: a white egg of a bird on feathered feet, a dark line through the eye, a dark tail. Numbers are shares of its height."""
from .bird import *
from .kit import _face

TALL = .30
SNOW, WHITE, PEARL, ASH, STONE = lin("#EAE4E2"), lin("#E0D9D6"), lin("#D0C8C5"), lin("#B9AFAB"), lin("#A2978F")
TAILC, TAILD, LEG, LEGD, BILL, DARK = lin("#7F7471"), lin("#5A5250"), lin("#8C7468"), lin("#6E5A50"), lin("#4C4B4D"), lin("#262527")

# the folded wing from the back's middle down to its lower edge: (x, y, z), front to rear
SHIELD = [[(0, .752, .080), (0, .732, -.130), (0, .580, -.330), (0, .345, -.490)],
          [(.200, .690, .150), (.278, .635, -.050), (.208, .470, -.290), (.085, .290, -.500)],
          [(.238, .490, .200), (.300, .390, .000), (.236, .290, -.170), (.100, .232, -.430)]]
TAIL = [(-.330, .340, .250, .190, .085), (-.470, .300, .210, .145, .098), (-.572, .215, .155, .098, .102), (-.642, .140, .124, .106, .066)]
# half cross-sections of the head from the bill back
FACE = [(.392, (0, .930), (.038, .925), (.052, .885), (.040, .838), (0, .828)), (.335, (0, .968), (.050, .958), (.080, .895), (.066, .822), (0, .806)), (.262, (0, .990), (.056, .975), (.094, .895), (.088, .812), (0, .790)),
        (.192, (0, .962), (.054, .948), (.096, .880), (.100, .800), (0, .765)), (.150, (0, .885), (.040, .870), (.080, .825), (.088, .770), (0, .740))]


def build():
    H = TALL
    f = Form("ptarmigan", .05)
    b, n, h = {"body": 1.0}, {"neck": 1.0}, {"head": 1.0}
    f.tube("trunk", [(0, .310, -.310, .120, .105), (0, .415, -.120, .235, .205), (0, .470, .075, .262, .240), (0, .585, .165, .205, .195)], [b, b, b, {"body": .7, "neck": .3}], .08)
    f.tube("neck", [(0, .690, .185, .140, .150), (0, .800, .250, .086, .098)], [{"body": .4, "neck": .6}, {"neck": .4, "head": .6}], .06)
    f.tube("thigh", [(.125, .300, -.030, .095, .110), (.090, .165, -.030, .042, .050)], {"leg_l": 1.0}, .05, both=True)
    f.at(H)
    p = lambda x, y, z: Q([x, y, z]) * H
    sk = Perch(dict(body=p(0, .42, .0), neck=p(0, .64, .15), head=p(0, .79, .23), jaw=p(0, .850, .36), tail=p(0, .29, -.32), leg=p(.095, .30, -.010), shank=p(.088, .160, -.050), foot=p(.086, .036, .005),
                    fold=p(.15, .62, .10), wing=[p(.14, .56, .12), p(.48, .60, .17), p(.86, .59, .13), p(1.20, .57, .02)]), .030 * H)
    J = sk.J
    S = Coat()

    def paint(P, N):
        y, z = P[:, 1] / H, P[:, 2] / H
        c = ramp(y + .13 * N[:, 1], [(.20, STONE), (.34, ASH), (.50, PEARL), (.66, WHITE), (.84, SNOW)])
        return blendc(c, ASH, .5 * xf.sm(-.1, -.8, N[:, 1]) * xf.sm(.6, .7, y))

    def under(V):
        """Drawn in where the folded wings lie on it."""
        k = xf.sm(.10 * H, -.04 * H, V[:, 2]) * xf.sm(.27 * H, .38 * H, V[:, 1])
        return V * np.stack([1 - .11 * k, 1 - .045 * k, np.ones(len(V))], 1)
    net = hide(S, f, 212, .013 * H, paint, crisp=.94, light=.20, step=.075, long_=True, sink=under)
    loft(S, section(FACE, H), paint, h, net, crisp=.94, light=.20)
    # the bill, short and deep
    top = [(.464, (0, .850), (.004, .847), (0, .842)), (.425, (0, .894), (.026, .868), (0, .848)), (.375, (0, .914), (.036, .876), (0, .848))]
    low = [(.445, (0, .848), (.008, .846), (0, .838)), (.375, (0, .852), (.029, .852), (0, .828))]
    loft(S, section(top, H), lambda P, N: np.repeat(BILL[None], len(P), 0), h, crisp=.9, light=.3)
    loft(S, section(low, H), lambda P, N: np.repeat(DARK[None], len(P), 0), {"jaw": 1.0}, crisp=.9, light=.2)
    eyes(S, net, p(.075, .903, .330), (.86, .12, .48), .026 * H, .024 * H, 0, lin("#1D1C1E"), DARK, lid=1.0, round_=.80, brow=1.0, sink=.2, catch=.22, pupil=None, glint=lin("#9A9A9E"), shape=[(1, 0), (.5, .9), (-.5, .9), (-1.05, 0), (-.5, -.9), (.5, -.9)])
    for s in (1, -1):                                                                   # the line from the eye to the bill
        V = []
        for y, z in ((.914, .350), (.890, .350), (.900, .3915), (.880, .3915)):
            q, m = net.ray(p(s, y, z), (-s, 0, 0))
            V.append(q + m * .004 * H)
        _face(S, S.add_v(V, h), V, [((0, 1, 3, 2), lin("#7D6A62"))], Q([s, 0, 1.0]))
    F = {"fold_l": 1.0}
    m_ = lambda R: [[p(*q) for q in r] for r in R]
    plate(S, m_(SHIELD), lambda i, j: ((SNOW, SNOW, WHITE), (mix(WHITE, PEARL, .5), PEARL, mix(PEARL, WHITE, .5)))[i][j], F, p(-.030, -.004, 0), close=False, seam=True)
    tw = {"tail": 1.0}
    loft(S, section([(z, (0, a), (w, c), (0, d)) for z, a, c, d, w in TAIL[::-1]][::-1], H), lambda P, N: np.where((N[:, 1] > .1)[:, None], TAILC, TAILD), tw, crisp=.95, light=.22, rear=True)
    for k, s in (("l", 1), ("r", -1)):
        q = J["foot_" + k]
        S.pole([J["shank_" + k], q], [(.030 * H, .036 * H), (.028 * H, .033 * H)], LEG, 4, [{"leg_" + k: .5, "shank_" + k: .5}, {"shank_" + k: .5, "foot_" + k: .5}])
        for an, l in ((-22, .130), (8, .160), (44, .135), (180, .085)):
            d = xf.ry(an * s) @ Q([0, 0, 1.0])
            c = Q([q[0], 0, q[2]])
            S.pole([c + Q([0, .024, 0]) * H - d * .012 * H, c + d * l * H + Q([0, .008, 0]) * H], [(.030 * H, .034 * H), (.012 * H, .008 * H)], [LEG, LEGD], 3, {"foot_" + k: 1.0})
    spread(S, sk, H, (SNOW, WHITE, WHITE), chord=1.45, prim=5, sec=0, hand=.40, arm=.040, fine=False, wide=1.25)
    air = {"body.pitch": 20, "neck.pitch": 8, "head.pitch": -26, "tail.pitch": 2, "body.y": .10 / J["body"][1]}
    C = clips(sk, air, flap=(1 / 3, 46), leap=air["body.y"], names=("idle", "hop", "fly", "takeoff"))
    rename(sk, S, C, {"body": "hips", "leg": "upper_leg", "shank": "lower_leg"})
    return sk, S, C, {"fly": 11.0}


SPEC = dict(height=.3, budget=700, ao=.06, loops=["idle", "fly"], notes="takeoff ends in the first frame of fly, 0.10 m above where it stood")
