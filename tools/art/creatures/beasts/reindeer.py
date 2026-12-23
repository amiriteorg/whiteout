"""The reindeer of docs/concept/turnaround-grazers.jpg, bull and cow: one animal in two proportions. All numbers are shares of the bull's height with antlers;
the cow's body is that body stretched (she carries no antlers, so she fills more of the drawing), her head the same head, larger and a little lower at the nose."""
from .quad import *

BULL, COW = 1.92, 1.42          # metres, ground to antler tips / to ear tips
SADDLE, HIDE, BELLY, CREAM, WHITE = lin("#8A7063"), lin("#A08878"), lin("#836F60"), lin("#D3C5B7"), lin("#E0D4C8")
SOCK, HOOF, HOOFTOP, CLEFT = lin("#CBB9A9"), lin("#36332F"), lin("#4A4642"), lin("#1F1D1B")
MASK, BROW, HORN, HORNTIP, DARK = lin("#7B6457"), lin("#96806F"), lin("#8C7363"), lin("#A89382"), lin("#2A2523")

# the coat's borders, seen from the side: (z, y)
SADDLE_ = [(-.36, .523), (-.30, .62), (-.04, .62), (.022, .60), (-.011, .507), (-.10, .487), (-.19, .465), (-.233, .407), (-.255, .47), (-.333, .43)]
RUMP = [(0, .605), (.106, .43), (.036, .335), (0, .335)]              # the white shield behind: (x, y)
THIGH = [(-.47, .30), (-.40, .33), (-.333, .43), (-.255, .475), (-.225, .385), (-.24, .30)]
SHOULDER = [(.030, .385), (.060, .40), (.108, .44), (.120, .40), (.142, .378), (.175, .33), (.02, .30)]

EYE = Q([.055, .648, .362])
# half cross-sections of the head from the nose back
FACE = [(.484, (0, .610), (.016, .609), (.026, .598), (.027, .578), (.018, .566), (0, .565)),
        (.455, (0, .631), (.019, .629), (.030, .612), (.033, .578), (.022, .562), (0, .560)),
        (.410, (0, .653), (.022, .650), (.036, .628), (.040, .585), (.026, .562), (0, .559)),
        (.365, (0, .675), (.029, .671), (.053, .648), (.056, .595), (.035, .562), (0, .558)),
        (.320, (0, .696), (.036, .690), (.061, .656), (.064, .597), (.042, .558), (0, .552)),
        (.262, (0, .688), (.035, .680), (.058, .645), (.062, .590), (.045, .548), (0, .540)),
        (.235, (0, .640), (.022, .635), (.036, .615), (.036, .585), (.025, .560), (0, .555))]
JAW = [(.470, (0, .570), (.017, .570), (.013, .557), (0, .555)), (.440, (0, .568), (.022, .568), (.018, .552), (0, .549)), (.360, (0, .566), (.034, .566), (.026, .557), (0, .554))]
# fitted to the sheet's front and side outlines
BEAM = [(0.031, 0.688, 0.304), (0.061, 0.699, 0.318), (0.149, 0.749, 0.295), (0.166, 0.776, 0.252), (0.183, 0.833, 0.192), (0.184, 0.913, 0.150), (0.174, 0.949, 0.150), (0.132, 0.993, 0.189)], (0.0256, 0.0208, 0.0226, 0.0157, 0.0212, 0.0164, 0.0143, 0.0067)
TINES = [([(0.051, 0.695, 0.313), (0.050, 0.736, 0.347), (0.046, 0.750, 0.390), (0.037, 0.792, 0.395)], (0.0179, 0.0125, 0.0129, 0.0040)),
         ([(0.122, 0.734, 0.302), (0.086, 0.720, 0.379), (0.117, 0.750, 0.441), (0.107, 0.807, 0.454)], (0.0235, 0.0156, 0.0133, 0.0088)),
         ([(0.150, 0.750, 0.293), (0.162, 0.741, 0.290), (0.206, 0.756, 0.279), (0.228, 0.800, 0.314)], (0.0153, 0.0165, 0.0121, 0.0064)),
         ([(0.167, 0.778, 0.250), (0.190, 0.822, 0.328), (0.246, 0.874, 0.359), (0.249, 0.926, 0.355)], (0.0178, 0.0117, 0.0152, 0.0073)),
         ([(0.167, 0.778, 0.250), (0.220, 0.855, 0.364), (0.251, 0.876, 0.396)], (0.0096, 0.0136, 0.0091)),
         ([(0.183, 0.855, 0.181), (0.122, 0.890, 0.189), (0.088, 0.949, 0.265)], (0.0170, 0.0150, 0.0052)),
         ([(0.183, 0.846, 0.185), (0.179, 0.869, 0.115), (0.222, 0.915, 0.100), (0.213, 0.952, 0.087)], (0.0170, 0.0204, 0.0104, 0.0073))]
# locks of the mane: root, tip, width; first those of the shoulder and the chest's sides, then the nested points down its middle
SIDES = [((.100, .500, .150), (.108, .378, .150), .100), ((.080, .490, .200), (.080, .362, .200), .090), ((.048, .470, .230), (.042, .326, .216), .080)]
FRONT = [((.450, .240), (.300, .192), .090), ((.490, .275), (.341, .236), .100), ((.530, .295), (.380, .265), .105), ((.585, .315), (.445, .313), .100)]
# the legs below the body: (x, y, z, side radius, fore radius)
SHIN = dict(front=[(.082, .425, .090, .050, .058), (.076, .350, .086, .050, .054), (.066, .290, .083, .046, .046), (.059, .208, .087, .036, .038), (.058, .165, .089, .028, .034), (.059, .092, .091, .028, .032), (.061, .058, .102, .034, .039), (.062, .030, .110, .026, .020)],
            hind=[(.080, .420, -.318, .048, .070), (.076, .345, -.340, .050, .060), (.066, .295, -.366, .044, .054), (.063, .245, -.397, .033, .043), (.060, .195, -.406, .028, .030), (.059, .092, -.408, .028, .027), (.061, .058, -.398, .034, .037), (.062, .030, -.388, .026, .020)])


def inside(P, poly):
    """Which of the points (z, y) lie in a polygon."""
    a, b = Q(poly, float), np.roll(Q(poly, float), -1, 0)
    z, y = P[:, 0][:, None], P[:, 1][:, None]
    c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (c & (z < x)).sum(1) % 2 == 1


def form():
    f = Form("reindeer", .018)
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.stag = {"hind": .043}
    f.tube("torso", [(0, .462, -.312, .116, .120), (0, .449, -.12, .130, .130), (0, .452, .02, .130, .137), (0, .464, .125, .108, .129)], [hip, sp, ch, ch], .06)
    f.tube("neck", [(0, .480, .162, .076, .120), (0, .531, .240, .064, .090), (0, .608, .284, .055, .074)], [ch, nk, {"neck": .4, "head": .6}], .05)
    f.tube("skull", (0, .625, .330, .042, .048, .060), hd, .03)
    fl = lambda a, b: {a: .5, b: .5}
    f.tube("front", [(.088, .415, .092, .068, .085), (.066, .310, .084, .046, .048), (.059, .200, .088, .035, .034), (.059, .115, .092, .028, .029), (.061, .055, .102, .031, .035)],
           [fl("chest", "front_upper_l"), fl("front_upper_l", "front_lower_l"), fl("front_lower_l", "front_cannon_l"), {"front_cannon_l": 1.0}, fl("front_cannon_l", "front_foot_l")], .03, both=True, leg="front")
    f.tube("front_paw", (.063, .022, .122, .051, .023, .057), {"front_foot_l": 1.0}, .012, both=True, leg="front")
    f.tube("hind", [(.080, .450, -.300, .064, .112), (.074, .335, -.332, .046, .058), (.063, .245, -.388, .034, .036), (.059, .130, -.398, .028, .027), (.060, .055, -.392, .031, .033)],
           [fl("hips", "hind_upper_l"), fl("hind_upper_l", "hind_lower_l"), fl("hind_lower_l", "hind_cannon_l"), {"hind_cannon_l": 1.0}, fl("hind_cannon_l", "hind_foot_l")], .03, both=True, leg="hind")
    f.tube("hind_paw", (.063, .022, -.379, .051, .023, .058), {"hind_foot_l": 1.0}, .012, both=True, leg="hind")
    f.tube("tail", [(0, .535, -.385, .040, .036), (0, .492, -.428, .032, .032), (0, .462, -.447, .012, .014)], [{"hips": .5, "tail_1": .5}, {"tail_1": .3, "tail_2": .7}, {"tail_3": 1.0}], .02)
    return f


def build(bull=True):
    H, MID = (BULL, .02) if bull else (COW, .02)
    B = Q([1.0, 1.0, 1.0]) if bull else Q([1.18, 1.27, 1.345])                      # the body's stretch
    a = np.radians(0.0 if bull else 5.8)
    HS, E1 = (1.0, EYE) if bull else (1.34, Q([.0737, .866, .510]))
    R = Q([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    hp = lambda q: ((Q(q, float) - EYE) @ R.T * HS + E1) - [0, 0, MID]                  # places on the head, shares of this animal's height
    bp = lambda q: Q(q, float) * B - [0, 0, MID]
    p, h_ = lambda *q: bp(q) * H, lambda *q: hp(q) * H
    f = form()
    for m in f.p:
        r = B if not bull else Q([1.0, 1, 1])
        if m.egg:
            m.n = np.r_[(hp(m.n[:3]) + [0, 0, MID] if m.name == "skull" else m.n[:3] * r), m.n[3:] * (HS if m.name == "skull" else r)]
        else:
            m.n = np.c_[m.n[:, :3] * r, m.n[:, 3] * r[0], m.n[:, 4] * (r[1] + r[2]) / 2 * (1 if m.leg is None or bull else .93)]
    if not bull:
        n = f["neck"]
        n[2, :3] = 0, *(hp((0, .615, .285)) + [0, 0, MID])[1:]
        n[1, :3] = 0, .678, .303
        n[1:, 3:] = (.094, .108), (.080, .088)
        f["torso"][0, 1] += .014
        f["torso"][1:, 1] += .010
        for m in f.p:
            if m.leg == "front":
                m.n[..., 2] -= .012
        f.stag = {"hind": .044}
        f["tail"][0, 1] += .014
    f.at(H, MID)
    zy = lambda *c: [(float((z * B[2] - MID) * H), float(y * B[1] * H)) for z, y in c]
    sk = rig(f, head=h_(0, .625, .300), jaw=h_(0, .575, .350), ears=h_(.055, .668, .290),
             joints=dict(front=zy((.115, .450), (.052, .335), (.092, .195), (.098, .055)), hind=zy((-.300, .470), (-.245, .335), (-.410, .240), (-.408, .055))))
    S = Coat()

    def coat(x, y, z, N, out, leg):
        P = np.stack([z, y], 1)
        c = np.repeat(CREAM[None], len(x), 0)
        c[(z < -.27) & (y < .50)] = HIDE
        c = blendc(c, WHITE, .7 * xf.sm(.0, .06, z) * xf.sm(.2, .8, N[:, 1]))
        c = blendc(c, mix(CREAM, HIDE, .22), .8 * xf.sm(.05, -.4, N[:, 1]) * (z > .1))
        rump = (z < -.335) & (N[:, 2] < .35) & inside(np.stack([x + 1e-4, y], 1), RUMP)
        for k, q in (((y < .378) & (z > -.245) & (z < .045) & (N[:, 1] < .25) & (y > .30), BELLY), (inside(P, THIGH) | (z < -.20) & (y < .33) | (y < .30), HIDE), (inside(P, SHOULDER) & ((N[:, 2] < .75) | (x > .045) & (y < .39)), HIDE),
                     (inside(P, SADDLE_) & ~leg, SADDLE), (rump & ~leg, WHITE)):
            c[k] = q
        c = blendc(c, BELLY, .55 * xf.sm(.36, .28, y) * out)
        c = blendc(c, mix(HIDE, BELLY, .5), .6 * xf.sm(.26, .22, y) * xf.sm(.16, .20, y))                      # knees and hocks
        c[y < .088] = SOCK
        return c

    def paint(P, N, leg=False):
        x, y, z = np.abs(P[:, 0]) / H / B[0], P[:, 1] / H / B[1], (P[:, 2] / H + MID) / B[2]
        return coat(x, y, z, N, (N[:, 0] * P[:, 0] < 0) * xf.sm(.075, .05, x), np.repeat(leg, len(x)))

    def face(P, N):
        q = ((P / H + [0, 0, MID]) - E1) / HS @ R + EYE
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        c = np.repeat(BROW[None], len(x), 0)
        c = blendc(c, MASK, xf.sm(.34, .37, z) * xf.sm(.590, .605, y))                       # the dark mask from the eye to the nose
        c = blendc(c, mix(BROW, CREAM, .55), xf.sm(.600, .585, y) * xf.sm(.47, .44, z))
        c = blendc(c, CREAM, xf.sm(.315, .280, z))
        return blendc(c, WHITE, xf.sm(.448, .458, z))
    hooves(S, f, HOOF, HOOFTOP, CLEFT)
    g = part(f, "body", drop=("tail", "front_paw", "hind_paw"))
    for m in g.p:
        if m.name in SHIN:                                                              # the skin ends above the knee, the column goes on
            m.n, m.w = m.n[:2], m.w[:2]
    for e, rows in SHIN.items():
        r = Q(rows)
        r = r if bull else r * [1, 1, 1, .94, 1] - [0, 0, .009 if e == "front" else 0, 0, 0]
        b = lambda *q: {"%s_%s_l" % (e, k): 1 / len(q) for k in q}
        column(S, np.c_[r[:, :3] * B - [0, 0, MID], r[:, 3] * B[0], r[:, 4] * (B[1] * .3 + .7)] * H, lambda P, N: paint(P, N, True), [b("upper"), b("upper", "lower"), b("lower"), b("lower", "cannon"), b("cannon"), b("cannon"), b("cannon", "foot"), b("foot")])
    skin = hide(S, g, 600 if bull else 720, .0080 * H, paint, crisp=.95, light=.30, step=.085, long_=True, floor=.02, lines=[Q(L) * [B[2] * H, B[1] * H] - [MID * H, 0] for L in (SADDLE_, THIGH, SHOULDER)], behind=[Q(RUMP) * [B[0] * H, B[1] * H]], sink=tuck(*(h_(0, 0, z)[2] for z in (.262, .33)), h_(0, .62, .33)[1], .70))
    net = Net(skin.V, skin.T)
    sec = lambda K: [[h_(x, y, r[0]) for x, y in r[1:]] for r in K]
    head = {"head": 1.0}
    loft(S, sec(FACE), face, head, net, crisp=.92, light=.34)
    loft(S, sec(JAW), lambda P, N: np.repeat(WHITE[None] * .93, len(P), 0), {"jaw": 1.0}, crisp=.9)
    u = HS * H
    eyes(S, net, h_(.055, .648, .362), R @ Q([.90, .12, .42]), .0125 * u, .0088 * u, 10, lin("#1E1917"), lin("#2B221E"), lid=.75, round_=.70, brow=1.25, sink=.1, catch=.22, glint=lin("#A9A29C"),
         shape=[(1.15, .10), (.50, .90), (-.40, .92), (-1.15, -.15), (-.45, -.80), (.45, -.78)])
    nose(S, h_(0, .597, .483), .038 * u, .028 * u, .009 * u, lin("#35302E"), tilt=12, wet=lin("#6A625E"))
    mouth(S, net, [h_(0, y, z)[1:] for y, z in ((.5705, .478), (.5695, .452), (.5745, .424))], lin("#4A3D36"), .0045 * u)
    for k in "lr":
        i, o, t = (h_(.040, .670, .300), h_(.056, .628, .276), h_(.133, .692, .238)) if bull else (Q(q) * H - [0, 0, MID * H] for q in ((.034, .922, .436), (.062, .872, .402), (.155, .995, .385)))
        ear(S, k, i, o, t, Q([-.004, -.002, -.030]) * u, HIDE, lin("#5B4B42"), mix(HIDE, CREAM, .5), belly=(.10, .30) if bull else (.13, .26), edge=.30, deep=.4, full=.8, bend=.45)
    W = lambda r, t, wd, c, **o: wedge(S, f, skin, r, t, wd * H, c, **o)
    o = dict(thick=.005, light=.03, edge=.9, at=.45)
    for i, (r, t, wd) in enumerate(SIDES):
        W(p(*r), p(*t), wd * (B[0] + B[2]) / 2, mix(CREAM, WHITE, (.1, .4, .2, .6, .4)[i]), view=(.75, 0, .65), roof=.04, **o)
    for i, (r, t, wd) in enumerate(FRONT):
        W(p(0, *r), p(0, t[0], t[1] - (0 if bull else .032)), wd * B[0], mix(CREAM, WHITE, .15 + .15 * i), view=False, both=False, roof=.10, **o)
    W(p(0, .565 if bull else .578, -.340), p(0, .450, -.470) if bull else p(0, .462, -.452), .100 * B[0], WHITE, view=(0, .7, -.7), both=False, roof=.24, thick=.026, at=.6, light=.05, edge=.7, w={"tail_1": .5, "tail_2": .3, "tail_3": .2})
    if bull:
        for (pts, rad), n in [(BEAM, 6)] + [(t, 4) for t in TINES]:
            P = Q([h_(*q) for q in pts])
            m = len(P)
            for s in (1, -1):
                S.pole(P * [s, 1.0, 1.0], [(r * u, r * u * .92) for r in rad], [mix(HORN, HORNTIP, (i / (m - 1)) ** 1.6 * .9) for i in range(m)], n, head)
    st = f.stag["hind"] * B[2] * H
    m = Mover(sk, S, float(.60 * B[1] * H), (0.0, st), h_(0, .575, .485), tailmin=.2)
    clips(m, bull)
    return sk, S, m.C, m.speeds


def cow():
    return build(False)


def clips(m, bull):
    u = m.u
    k = 1.0 if bull else .9
    m.idle(5.0, turn=k, roll=3 * k)
    d = m.bow(.035 * u, 62, **{"chest.pitch": 14, "hips.pitch": 12, "hips.y": -.09 * u, "front_l.z": .17 * u, "front_r.z": -.09 * u})
    m.down("graze", 5.0, d, chew=9, sweep=7, nod=4, beats=8)
    m.look(2.4, up=12, turn=k, roll=4 * k)
    m.go("walk", 1.3, 30, "walk", fps=30)
    m.go("run", 8.5, 16, "run", fps=30)
    m.jump(.85, .85)
    m.tails()
    print("MOVE", m.report())
