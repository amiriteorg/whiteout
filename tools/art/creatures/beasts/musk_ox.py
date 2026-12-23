"""The musk ox of docs/concept/turnaround-grazers.jpg: a dome of long locks in four rows, pale over the hump, rust behind, dark to the hocks; the horns lie on the brow like a parting.
All numbers are shares of its height."""
from .quad import *
from .kit import _face

TALL = 1.42
PALE, PALE1, RUST, RUST1, BROWN, UMBER = lin("#D3C0B2"), lin("#BBA496"), lin("#A5806C"), lin("#8E7060"), lin("#897064"), lin("#70635D")
DUSK, DUSK1, COAL = lin("#5C5855"), lin("#524E4B"), lin("#424140")
FACE_, FACEL, HORN, HORNTIP, PINK, LEG, LEGD = lin("#5F5551"), lin("#6F645F"), lin("#DAC6B6"), lin("#C2AB9B"), lin("#CDB7AB"), lin("#C6B1A2"), lin("#8E7A6D")
HOOF, HOOFTOP, CLEFT, DARK = lin("#393836"), lin("#4B4946"), lin("#201F1E"), lin("#211E1D")
TONE = dict(P=PALE, P1=PALE1, R=RUST, R1=RUST1, B=BROWN, U=UMBER, D=DUSK, D1=DUSK1, K=COAL)

# the locks as they lie on the sheet: root (s, y), tip (s, y), width, colour, layer; s runs along the flank
LOCKS = [((s, .37), (s, y), .115, "K", 0) for s, y in ((-.855, .175), (-.79, .165), (-.71, .160), (-.62, .150), (-.535, .165), (-.45, .175), (-.36, .150), (-.285, .145), (-.20, .150), (-.105, .143), (-.030, .125), (.065, .148), (.165, .165), (.255, .165), (.335, .160), (.42, .180), (.51, .195), (.60, .185), (.68, .165), (.735, .165))] + [
    ((-.855, .52), (-.855, .205), .200, "D", 1), ((-.735, .56), (-.735, .225), .180, "D", 1), ((-.590, .56), (-.585, .200), .180, "D", 1), ((-.400, .60), (-.310, .222), .235, "D", 1), ((-.160, .52), (-.130, .217), .190, "D", 1),
    ((.010, .62), (-.022, .205), .230, "D", 1), ((.190, .62), (.170, .220), .225, "D", 1), ((.335, .56), (.335, .265), .130, "U", 1), ((.440, .60), (.425, .300), .150, "D", 1), ((.560, .58), (.555, .265), .160, "D", 1), ((.665, .56), (.660, .235), .140, "D", 1), ((.735, .42), (.735, .180), .150, "D", 1),
    ((-.755, .68), (-.750, .400), .200, "U", 2), ((-.650, .73), (-.655, .520), .140, "R", 2), ((-.500, .70), (-.545, .370), .150, "R1", 2), ((-.355, .78), (-.390, .585), .250, "R", 2), ((-.285, .74), (-.265, .400), .140, "R", 2), ((-.140, .66), (-.097, .408), .170, "R1", 2), ((-.210, .78), (-.200, .530), .170, "U", 2),
    ((.140, .84), (.125, .520), .190, "U", 2), ((.440, .78), (.440, .500), .170, "U", 2), ((.560, .74), (.555, .480), .150, "D1", 2), ((.650, .74), (.650, .560), .140, "U", 2),
    ((-.170, .87), (-.265, .712), .190, "P1", 3), ((-.090, .87), (-.103, .690), .130, "P1", 3), ((.265, .84), (.335, .530), .245, "B", 3), ((.480, .83), (.500, .680), .150, "B", 2), ((-.855, .74), (-.855, .420), .195, "R1", 4), ((.735, .86), (.735, .670), .200, "B", 2), ((.620, .80), (.615, .650), .150, "B", 2),
    ((.075, .885), (-.020, .560), .225, "P", 4),]
# those that lie over the hump and the back: root, tip (x, y, z), width, colour
ROOF = [((.055, .93, .20), (.130, .795, .47), .165, "P"), ((.120, .90, .16), (.235, .755, .37), .165, "P"), ((0, .81, -.22), (0, .690, -.60), .215, "P1"), ((.110, .80, -.20), (.190, .690, -.50), .170, "P1")]
BACK = .032                              # the head stands so much further back than its numbers say
REAR, FORE, ARC = -.40, .28, .29        # between these places the flank is straight; beyond them its length s runs on round the rump and the breast, to -.855 and .735

# half cross-sections of the head from the nose back
FACE = [(.706, (0, .458), (.030, .455), (.050, .435), (.040, .412), (0, .406)), (.692, (0, .482), (.046, .479), (.066, .445), (.056, .398), (0, .388)), (.655, (0, .565), (.052, .556), (.076, .500), (.066, .398), (0, .384)),
        (.612, (0, .650), (.062, .640), (.100, .585), (.088, .460), (0, .392)), (.550, (0, .715), (.062, .700), (.110, .625), (.102, .480), (0, .425)), (.480, (0, .690), (.060, .670), (.100, .600), (.090, .480), (0, .440))]
JAW = [(.690, (0, .402), (.038, .402), (.030, .376), (0, .370)), (.650, (0, .402), (.056, .402), (.044, .370), (0, .362)), (.590, (0, .404), (.046, .404), (.036, .394), (0, .390))]
HORNS = [(.003, .676, .590), (.070, .689, .586), (.128, .648, .572), (.153, .584, .558), (.173, .528, .530), (.212, .499, .495), (.252, .512, .464), (.277, .556, .449), (.274, .614, .446)]
THICK = [(.062, .056), (.068, .056), (.052, .046), (.040, .037), (.033, .029), (.030, .027), (.027, .024), (.019, .018), .002]
COLUMN = dict(front=[(.120, .40, .150, .070, .085), (.120, .25, .150, .060, .070), (.120, .15, .152, .056, .064), (.122, .078, .162, .062, .068), (.122, .040, .170, .050, .050)],
              hind=[(.115, .42, -.335, .060, .080), (.118, .25, -.425, .058, .064), (.120, .15, -.450, .055, .058), (.122, .078, -.440, .060, .064), (.122, .040, -.430, .050, .050)])
PALE_EDGE = [(-.36, .775), (-.25, .80), (-.12, .84), (.0, .80), (.10, .86), (.24, .90), (.34, .87), (.46, .84)]


def build():
    H = TALL
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f = Form("musk_ox", .05)
    f.stag = {"hind": .074}
    f.tube("torso", [(0, .460, -.350, .265, .305), (0, .490, -.13, .294, .318), (0, .505, .13, .302, .428), (0, .490, .215, .283, .365)], [hip, sp, ch, ch], .08)
    f.tube("neck", [(0, .570, .330, .190, .250), (0, .500, .440, .105, .185)], [{"chest": .4, "neck": .6}, {"neck": .4, "head": .6}], .08)
    b = lambda e, *q: {"%s_%s_l" % (e, k): 1 / len(q) for k in q}
    for e in ("front", "hind"):
        r = COLUMN[e]
        f.tube(e, [r[0], r[1], r[2], r[3]], [b(e, "upper"), b(e, "lower"), b(e, "cannon"), b(e, "foot")], .03, both=True, leg=e)
    f.tube("front_paw", (.123, .034, .170, .068, .034, .084), b("front", "foot"), .012, both=True, leg="front")
    f.tube("hind_paw", (.123, .034, -.430, .068, .034, .078), b("hind", "foot"), .012, both=True, leg="hind")
    f.tube("tail", [(0, .62, -.66, .02, .02), (0, .52, -.70, .02, .02), (0, .42, -.72, .02, .02)], [{"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}], .02)
    f.at(H)
    p = lambda x, y, z: Q([x, y, z]) * H
    hp = lambda x, y, z: Q([x, y, z - BACK]) * H                                         # places on the head
    zy = lambda *c: [(z * H, y * H) for z, y in c]
    sk = rig(f, head=p(0, .640, .500), jaw=p(0, .440, .580), ears=p(.120, .600, .500), neck=p(0, .600, .330), joints=dict(front=zy((.155, .60), (.095, .43), (.152, .235), (.160, .075)), hind=zy((-.385, .62), (-.300, .44), (-.455, .27), (-.440, .075))))
    S = Coat()

    def paint(P, N):
        y, z = P[:, 1] / H, P[:, 2] / H
        e = np.interp(z, *Q(PALE_EDGE).T)
        c = np.where((z < .02)[:, None], RUST1, UMBER)
        c[y < .52] = DUSK
        c[(z > .2) & (y > .72)] = BROWN
        c[y < .32] = COAL
        c[(y > e - .02)] = PALE
        c[(y > e - .02) & (z < -.27)] = mix(PALE1, RUST1, .35)
        return c
    hooves(S, f, HOOF, HOOFTOP, CLEFT, claws=False, block=True)
    for e, rows in COLUMN.items():
        column(S, Q(rows) * H, lambda P, N: blendc(blendc(np.repeat(LEG[None], len(P), 0), LEGD, .8 * xf.sm(.2, -.6, N[:, 2]) + .4 * (N[:, 0] * P[:, 0] < 0)), LEGD, .6 * xf.sm(.17 * H, .24 * H, P[:, 1])), [b(e, "upper"), b(e, "lower"), b(e, "cannon"), b(e, "cannon", "foot"), b(e, "foot")])
    net = hide(S, part(f, "body", drop=("front", "hind", "front_paw", "hind_paw", "tail")), 420, .012 * H, paint, crisp=.95, light=.26, step=.09, long_=True, sink=lambda V: np.c_[V[:, 0], np.where(V[:, 1] < .34 * H, .34 * H - (.34 * H - V[:, 1]) * .25, V[:, 1]), V[:, 2]])

    # ---- the locks
    def spot(s, y, up):
        """The place s along the flank at height y, up above the skin; below the widest place the locks hang straight down, a little inwards."""
        a = np.degrees(max(0, REAR - s, s - FORE) / ARC)
        d = xf.ry(a if s < 0 else -a) @ Q([1.0, 0, 0])
        o = Q([0, .42, np.clip(s, REAR, FORE)]) * H
        lo, hi = 0.0, 90.0
        for _ in range(14 if y > .42 else 0):
            e = np.radians((lo + hi) / 2)
            h = net.ray(o, d * np.cos(e) + [0, np.sin(e), 0])
            lo, hi = ((lo + hi) / 2, hi) if h[0][1] < y * H else (lo, (lo + hi) / 2)
        h = net.ray(o, d * np.cos(np.radians(lo)) + [0, np.sin(np.radians(lo)), 0])
        n = h[1] if h[1] @ (h[0] - o) > 0 else -h[1]
        if y > .42:
            return h[0] + n * up * H
        q = h[0] + xf.unit(n * [1, .2, 1]) * up * H - d * max(0, .40 - y) * (.10 if s < REAR else .16 if s < FORE else .25 + .4 * a / 90) * H
        return Q([q[0], y * H, q[2]])

    # kites of two long planes whose corners all lie on the body, each layer a little further out, so that no lock cuts through another
    for (a, y), (a2, y2), wd, c, l in sorted(LOCKS, key=lambda q: q[4]):
        two = -.85 < a < .73
        k = .008 * l
        b_ = .74 if l == 0 else .5 if l == 1 else .42
        m = lambda t, x, up: spot(a + (a2 - a) * t + x * wd, y + (y2 - y) * t, up)
        V = Q([m(0, .30, k - .008), m(0, -.30, k - .008), m(b_, .5, k + .003), m(b_ - .02, 0, k + .010), m(b_, -.5, k + .003), m(1, 0, k + .012), m(b_, .42, k - .012), m(b_, -.42, k - .012), m(.93, 0, k - .010)])
        w = {"hips": .6, "tail_1": .4} if a < -.85 and l == 4 else f.weights(V[None, 0])[0]
        o, g = np.cross(V[5] - V[3], V[2] - V[4]), V[2] - V[4]
        o = o if o @ (V[3] - Q([0, V[3][1], np.clip(V[3][2], REAR * H, FORE * H)])) > 0 else -o
        hi, lo = np.clip(TONE[c] * 1.05, 0, 1), TONE[c] * .93
        F = (((0, 2, 3), hi, o), ((0, 3, 1), TONE[c], o), ((1, 3, 4), lo, o), ((2, 5, 3), hi, o), ((3, 5, 4), lo, o), ((2, 6, 8, 5), lo * .6, g), ((4, 5, 8, 7), lo * .6, -g), ((0, 6, 2), lo * .6, g), ((1, 4, 7), lo * .6, -g))
        for s in (1, -1) if two else (1,):
            P = V * [s, 1.0, 1.0]
            i0 = S.add_v(P, w if s > 0 else flip(w))
            for q, col, ref in F:
                _face(S, i0, P, [(q, col)], ref * [s, 1.0, 1.0])

    for r, t, wd, c in ROOF:
        wedge(S, f, net, p(*r), p(*t), wd * H, TONE[c], view=(0, .8, .6 if t[2] > 0 else -.6), both=r[0] > 0, thick=.024, roof=.10, ridge=.05, light=.05, edge=.7, at=.45, lift=.034, far=.08)

    for r, t, wd in (((.052, .470, .520), (.050, .310, .505), .110), ((0, .450, .545), (0, .300, .540), .105)):       # the beard
        wedge(S, f, net, p(*r), p(*t), wd * H, DUSK1, view=(.5 * (r[0] > 0), 0, 1), both=r[0] > 0, free=True, thick=.03, roof=.10, light=.05, edge=.7, w={"neck": .5, "head": .5})

    # ---- the head
    def face(P, N):
        x, y, z = np.abs(P[:, 0]) / H, P[:, 1] / H, P[:, 2] / H
        c = np.repeat(FACE_[None], len(x), 0)
        c = blendc(c, FACEL, xf.sm(.3, .7, N[:, 2] + .5 * N[:, 1]))
        c = blendc(c, DUSK, .6 * xf.sm(.60, .52, z))
        c[(z > .605 - BACK + (y - .395) * .62) & (y < .478)] = PINK
        return c
    loft(S, section(FACE, H, BACK), face, hd, net, crisp=.94, light=.26)
    loft(S, section(JAW, H, BACK), lambda P, N: np.repeat(PINK[None] * .92, len(P), 0), {"jaw": 1.0}, crisp=.9)
    eyes(S, net, hp(.098, .588, .612), (.76, .06, .64), .0205 * H, .0115 * H, 14, lin("#1D1917"), lin("#2B2523"), lid=.62, round_=.70, brow=1.45, sink=.1, catch=.20, glint=lin("#B8AFA8"),
         shape=[(1.10, .30), (.50, .82), (-.40, .75), (-1.20, -.45), (-.45, -.80), (.45, -.70)])
    for s in (1, -1):                                                                   # nostrils
        V = Q([hp(s * x, y, .7075) for x, y in ((.012, .424), (.021, .417), (.045, .440), (.036, .451))])
        _face(S, S.add_v(V, hd), V, [((0, 1, 2, 3), DARK)], Q([0, 0, 1.0]))
    mouth(S, net, [(y * H, (z - BACK) * H) for y, z in ((.411, .700), (.412, .680), (.420, .650))], lin("#5E4D46"), .008 * H)
    for s in (1, -1):
        m = len(HORNS)
        S.pole((Q(HORNS) - [0, 0, BACK]) * [s, 1, 1] * H, [tuple(Q(r) * H) if np.ndim(r) else r * H for r in THICK], [mix(HORN, HORNTIP, (i / (m - 1)) ** 2) for i in range(m)], 6, hd)
    for k, s in (("l", 1), ("r", -1)):
        ear(S, k, hp(.100, .625, .500), hp(.112, .580, .485), hp(.200, .600, .440), Q([-.004, -.002, -.02]) * H, UMBER, COAL, None, belly=(.10, .25), edge=.3, deep=.4)
    m = Mover(sk, S, .62 * H, (0.0, f.stag["hind"] * H), hp(0, .44, .70), tailmin=.2)
    clips(m)
    return sk, S, m.C, m.speeds


def clips(m):
    u = m.u
    m.idle(5.4, turn=.6, roll=3)
    d = m.bow(.04 * u, 66, **{"chest.pitch": 12, "hips.pitch": 8, "hips.y": -.07 * u, "front_l.z": .02 * u, "front_r.z": -.12 * u})
    m.down("graze", 5.0, d, chew=9, sweep=6, nod=4, beats=8)
    m.look(2.6, up=9, turn=.7, roll=4)
    m.go("walk", 1.2, 34, "walk", fps=30)
    m.go("run", 6.0, 18, "run", fps=30, spring=.6, sink=-.07)
    n = m.st["neck.pitch"]
    m.key("stamp", 1.9, [(0, {"neck.pitch": n, "head.pitch": 0, "hips.y": 0, "hips.x": 0, "front_l.y": 0, "front_l.z": 0, "front_l.cannon": 0, "front_l.foot": 0, "chest.pitch": 0, "ears.pitch": 0, "head.yaw": 0}), (.35, {"neck.pitch": n + 14, "head.pitch": 12, "hips.y": -.03 * u, "hips.x": -.03 * u, "ears.pitch": -14}), (.62, {"front_l.y": .30 * u, "front_l.z": .08 * u, "front_l.cannon": 70, "front_l.foot": 40, "chest.pitch": -5}),
                         (.76, {"front_l.y": .28 * u, "front_l.z": .12 * u}), (.84, {"front_l.y": 0, "front_l.z": .11 * u, "front_l.cannon": 0, "front_l.foot": 0, "hips.y": -.07 * u, "chest.pitch": 4, "head.pitch": 17}), (.95, {"hips.y": -.045 * u, "chest.pitch": 2}), (1.05, {"front_l.y": 0, "front_l.z": .11 * u}), (1.18, {"front_l.y": .045 * u, "front_l.z": .02 * u, "front_l.cannon": 28, "front_l.foot": 22}),
                         (1.32, {"front_l.y": 0, "front_l.z": -.10 * u, "front_l.cannon": 12, "front_l.foot": 8, "head.yaw": 0}), (1.45, {"head.yaw": 9, "front_l.y": .05 * u}), (1.6, {"head.yaw": -7, "front_l.y": 0, "front_l.z": 0, "front_l.cannon": 0, "front_l.foot": 0}), (1.9, {"neck.pitch": n, "head.pitch": 0, "hips.y": 0, "hips.x": 0, "chest.pitch": 0, "ears.pitch": 0, "head.yaw": 0})], amp=.5)
    m.tails()
    print("MOVE", m.report())


SPEC = dict(height=1.4, budget=2500, ao=.26, loops=["idle", "graze", "walk", "run"], notes="stamp strikes at 0.84 s with the left forefoot, then rakes back")
