"""The stoat of docs/concept/turnaround-beasts-large.jpg in its winter coat: long and low, a wedge of a head on a long neck, round brown ears, a brush dipped in brown.
The sheet draws it twice: seen from the side it creeps with its head forward, seen from the front and from behind it holds the head up. The rest pose is the first, `look` goes
through the second. Numbers are shares of the front view's height."""
from .quad import *
from .kit import _face, gait
from .motion import clear_paws

TALL, MID = .30, .0
HIGH, FUR, SIDE, LOW, DEEP = lin("#E4D9D3"), lin("#DBCEC7"), lin("#D0C2B9"), lin("#B9AA9E"), lin("#93857A")
TIP, DIP, TAN, EAR, HOLE, INK, NOSE = lin("#725F54"), lin("#5C4C44"), lin("#A8927F"), lin("#A27C64"), lin("#7A5C4A"), lin("#29221F"), lin("#94675A")

# half cross-sections of the face from the nose back
FACE = [(.812, (0, .710), (.020, .708), (.027, .693), (.030, .672), (.024, .652), (0, .649)),
        (.790, (0, .732), (.024, .729), (.040, .704), (.050, .673), (.040, .649), (0, .646)),
        (.745, (0, .763), (.034, .758), (.062, .724), (.078, .680), (.062, .645), (0, .640)),
        (.700, (0, .791), (.045, .784), (.084, .740), (.110, .688), (.082, .638), (0, .620)),
        (.640, (0, .813), (.062, .805), (.118, .754), (.148, .696), (.098, .624), (0, .606)),
        (.575, (0, .824), (.080, .815), (.143, .762), (.168, .702), (.108, .618), (0, .592)),
        (.505, (0, .826), (.088, .817), (.150, .767), (.163, .702), (.112, .618), (0, .575)),
        (.440, (0, .792), (.080, .782), (.130, .742), (.138, .690), (.112, .615), (0, .560)),
        (.375, (0, .690), (.055, .682), (.090, .660), (.096, .620), (.080, .570), (0, .545))]
JAW = [(.795, (0, .648), (.036, .648), (.028, .632), (0, .628)), (.745, (0, .645), (.057, .645), (.043, .622), (0, .616)), (.690, (0, .640), (.074, .640), (.055, .617), (0, .611)), (.620, (0, .632), (.078, .632), (.060, .612), (0, .606))]
# the brush: z, height of its middle, half width, half height; the seam between white and brown runs zigzag round ring SEAM
BRUSH = [(-.320, .395, .090, .095), (-.440, .325, .110, .118), (-.560, .240, .127, .133), (-.720, .194, .135, .141), (-.900, .175, .131, .130), (-.994, .166, .114, .117), (-1.078, .138, .082, .084), (-1.128, .120, .048, .052)]
SEAM = 4
RIM = [(.098, .798, .545), (.118, .838, .528), (.150, .846, .506), (.180, .826, .478), (.193, .782, .452), (.180, .735, .446), (.150, .708, .478), (.150, .738, .525)]


def form():
    f = Form("stoat")
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.stag = {"hind": .060, "front": .015}
    f.tube("torso", [(0, .352, -.350, .105, .118), (0, .398, -.24, .163, .168), (0, .414, -.05, .158, .163), (0, .405, .17, .155, .158), (0, .412, .295, .150, .155)], [hip, hip, sp, ch, ch], .06)
    f.tube("neck", [(0, .465, .355, .152, .162), (0, .590, .465, .136, .130), (0, .687, .525, .130, .122)], [ch, nk, {"neck": .4, "head": .6}], .05)
    f.tube("skull", (0, .715, .55, .130, .085, .10), hd, .04)
    f.tube("front", [(.105, .36, .225, .080, .115), (.080, .235, .262, .056, .085), (.068, .12, .288, .046, .056), (.066, .05, .305, .043, .048)], [{"chest": .5, "front_upper_l": .5}, {"front_upper_l": .5, "front_lower_l": .5}, {"front_lower_l": .5, "front_cannon_l": .5}, {"front_cannon_l": .5, "front_foot_l": .5}], .03, both=True, leg="front")
    f.tube("front_paw", (.066, .036, .370, .054, .036, .086), {"front_foot_l": 1.0}, .02, both=True, leg="front")
    f.tube("hind", [(.135, .35, -.235, .088, .150), (.148, .24, -.235, .072, .105), (.155, .13, -.325, .046, .060), (.155, .05, -.320, .044, .050)], [{"hips": .5, "hind_upper_l": .5}, {"hind_upper_l": .5, "hind_lower_l": .5}, {"hind_lower_l": .5, "hind_cannon_l": .5}, {"hind_cannon_l": .5, "hind_foot_l": .5}], .03, both=True, leg="hind")
    f.tube("hind_paw", (.150, .036, -.273, .050, .036, .082), {"hind_foot_l": 1.0}, .02, both=True, leg="hind")
    f.tube("tail", [(0, y, z, a, b) for z, y, a, b in (BRUSH[1], BRUSH[3], BRUSH[4])], [{"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}], .03, zone="tail")
    return f


def brush(S, H, k=12):
    """A loft of its own, so that the seam between white and brown can run in teeth."""
    w = lambda z: (lambda a, b: {"hips": 1 - a, "tail_1": a} if z > -.45 else {"tail_1": 1 - b, "tail_2": b} if z > -.74 else {"tail_2": 1 - c(z), "tail_3": c(z)})(float(xf.sm(-.28, -.42, z)), float(xf.sm(-.52, -.70, z)))
    c = lambda z: float(xf.sm(-.76, -.92, z))
    ang = (np.arange(k) + .5) * 2 * np.pi / k
    V, W, R = [], [], []
    for i, (z, y, a, b) in enumerate(BRUSH):
        t = np.stack([a * np.cos(ang), y + b * np.sin(ang), np.full(k, z)], 1)
        if i == SEAM:
            t[:, 2] += np.where(np.arange(k) % 2, .050, -.030)
        R.append(len(V))
        V += list(t * H)
        W += [w(float(q[2])) for q in t]
    V.append(Q([0, .095, -1.150]) * H)
    W.append({"tail_3": 1.0})
    V = Q(V)
    i0 = S.add_v(V, W)
    mid = Q([[0, y * H, z * H] for z, y, _, _ in BRUSH])

    def col(q, tip):
        n = xf.unit(np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]))
        return n, tip
    n = len(BRUSH)
    for i in range(n):
        for j in range(k):
            a, b = R[i] + j, R[i] + (j + 1) % k
            q = (a, b, R[i + 1] + (j + 1) % k, R[i + 1] + j) if i < n - 1 else (a, b, len(V) - 1)
            m = V[list(q)].mean(0) - (mid[i] + mid[min(i + 1, n - 1)]) / 2
            u = m[1] / (np.linalg.norm(m) + 1e-9)
            jit = 1 + .035 * ((i * 5 + j * 3) % 4 - 1.5)
            c_ = ramp(np.array([u]), [(-1.0, DIP), (.2, TIP), (.9, lt(TIP, .10))])[0] if i >= SEAM else ramp(np.array([u + .12 * (i < 2)]), [(-1.0, LOW), (-.35, mix(LOW, SIDE, .6)), (.25, FUR), (.8, HIGH)])[0]
            _face(S, i0, V, [(q, np.clip(c_ * jit, 0, 1))], m if i < n - 1 else m + Q([0, 0, -.02]))


def ears(S, p):
    """Round, leaning forward: a brown shell, a darker hollow behind a folded front edge."""
    for k, s in (("l", 1), ("r", -1)):
        c = Q([.146, .775, .497])
        r = Q(RIM)
        n = len(r)
        d = Q([-.30, -.05, -.95])                                                        # to the back of the shell
        rings = [r, c + (r - c) * .80 + d * .004, c + (r - c) * .45 + d * .022, c + (r - c) * .84 + d * .034]
        V = Q([p(s * x, y, z) for q in rings for x, y, z in q] + [p(s * x, y, z) for x, y, z in (c + d * .028, c + d * .060)])
        i = S.add_v(V, {"ear_" + k: 1.0})
        f = Q([.30 * s, .05, .95])
        for a in range(n):
            b = (a + 1) % n
            m = (V[a] + V[b]) / 2 - p(s * c[0], c[1], c[2])
            if a < n - 1:
                _face(S, i, V, [((a, b, n + b, n + a), lt(EAR, .10))], f)
                _face(S, i, V, [((n + a, n + b, 2 * n + b, 2 * n + a), EAR if a > 2 else mix(EAR, HOLE, .6))], f)
            _face(S, i, V, [((2 * n + a, 2 * n + b, 4 * n), HOLE)], f)
            _face(S, i, V, [((a, b, 3 * n + b, 3 * n + a), dk(EAR, .04))], m)
            _face(S, i, V, [((3 * n + a, 3 * n + b, 4 * n + 1), dk(EAR, .12 if a > 3 else .0))], m * .4 - f * .02)


def lips(S, net, p, H):
    """One thin line: down from the nose, out to both sides and a little up at the ends."""
    for s in (1, -1):
        P = []
        for i, (x, y, z, t) in enumerate(((.0, .666, .82, .0034), (.010, .661, .82, .0034), (.020, .658, .82, .0034), (.030, .657, .81, .0038), (.040, .658, .80, .0036), (.050, .661, .78, .0030), (.062, .666, .76, .0022), (.074, .673, .74, .0004))):
            d = xf.unit(Q([s * x * 9, 0, .55]))
            h = net.ray(p(s * x, y, .70) + d * H * .5, -d)
            q = h[0] if h else p(s * x, y, z)
            P += [q + d * .0017 + Q([0, k * H * t, 0]) for k in (1, -1)]
        i0 = S.add_v(P, {"head": 1.0})
        for a in range(0, 14, 2):
            _face(S, i0, P, [((a, a + 1, a + 3, a + 2), mix(DEEP, INK, .55))], Q([s * .4, 0, 1.0]))


def build():
    H = TALL
    f = form()
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    zy = lambda *a: [((z - MID) * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .690, .520), jaw=p(0, .645, .610), neck=p(0, .420, .280), ears=p(.125, .760, .500), joints=dict(front=zy((.215, .37), (.215, .245), (.285, .130), (.305, .050)), hind=zy((-.235, .36), (-.170, .245), (-.330, .140), (-.315, .050))),
             tail=[p(0, .390, -.340), p(0, .230, -.580), p(0, .180, -.790)])
    sk.flex = .965                                                                              # its short legs never lock straight
    S = Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .18 * N[:, 1], [(.04, mix(LOW, SIDE, .6)), (.18, SIDE), (.34, FUR), (.52, HIGH)])
        c = blendc(c, LOW, .75 * xf.sm(-.25, -.85, N[:, 1]))
        c = blendc(c, DEEP, .75 * xf.sm(.30, .20, y) * xf.sm(.10, .05, x))
        c = blendc(c, HIGH, .7 * xf.sm(.25, .34, z) * xf.sm(.3, .8, N[:, 2]) * xf.sm(.36, .44, y))                    # the breast is pale
        return blendc(c, TAN, .8 * xf.sm(.085, .055, y))

    paws(S, f, TAN, DEEP, claw=INK, heel=1.0, high=1.9, gap=.10, dark=.24, toe=(.90, .78, .45), clawy=(.34, .02, .05))
    skin = Coat()
    net = hide(skin, part(f, "body"), 450, .0105 * H, paint, lambda P: .6 * xf.sm(.26, .10, P[:, 1] / H), crisp=.95, light=.30, step=.095, long_=True, floor=.008, sink=tuck(.43 * H, .53 * H, .68 * H, .90))
    hd = {"head": 1.0}
    loft(skin, section(FACE, H, MID), paint, [hd] * 7 + [{"neck": .45, "head": .55}, {"neck": 1.0}], net, crisp=.92, light=.28)
    S.merge(skin)
    brush(S, H)
    loft(S, section(JAW, H, MID), lambda P, N: np.where((N[:, 1] < -.5)[:, None], SIDE, HIGH), {"jaw": 1.0}, light=.2)
    ears(S, p)
    eyes(S, net, p(.0770, .736, .667), (.62, .16, .78), .0290 * H, .0275 * H, 6, lin("#3F342F"), INK, lid=.80, round_=.86, brow=1.08, front=True, sink=.4, catch=.20, glint=lin("#F2EDE8"), pupil=lin("#14100F"),
         shape=[(1.04, .12), (.66, .80), (-.10, 1.0), (-.78, .66), (-1.0, -.05), (-.66, -.76), (.05, -1.0), (.74, -.70)])
    lips(S, net, p, H)
    nose(S, p(0, .690, .808), .056 * H, .038 * H, .014 * H, NOSE, tilt=10)
    m = Mover(sk, S, .575 * H, (f.stag["front"] * H, f.stag["hind"] * H), p(0, .690, .822), tailmin=.0015)
    clips(m, H)
    return sk, S, m.C, m.speeds


UP = {"neck.pitch": -51, "head.pitch": 52}


def bound(m, H, v, N):
    """It runs in bounds: both hind feet, a long flight, both forefeet, and the back folds up like a hoop while the hind feet come through underneath."""
    def body(p, W):
        a, r = W(.80), W(.52)
        hip, sp, ch = -12 - 11 * a + 5 * r, 13 + 13 * a, 5 + 7 * a - r
        neck = -.55 * (hip + sp + ch) - 3 * W(.50)
        o = {"hips.y": .020 * H + .036 * H * W(.28, 2) + .012 * H * W(.72), "hips.z": .015 * H * W(.1), "hips.pitch": hip, "spine.pitch": sp, "chest.pitch": ch, "neck.pitch": neck, "head.pitch": -(hip + sp + ch + neck) + 2 * W(.62),
             "ears.pitch": -16 + 6 * W(.62), "tail_1.pitch": 20 - hip + 9 * W(.10), "tail_2.pitch": 9 * W(.24), "tail_3.pitch": 12 * W(.38), "tail_1.yaw": 0 * p}
        return o
    cn = {"front": ([0, .5, 1], [-12, 8, 38], [0, .30, .65, .88, 1], [38, 74, 40, -14, -12]), "hind": ([0, .5, 1], [-8, 8, 40], [0, .30, .65, .88, 1], [40, 34, 8, -14, -8])}
    ft = ([0, .5, 1], [0, 0, 40], [0, .35, .75, 1], [40, 52, 10, 0])
    c = gait(m.sk, v, N, (1 / N, 1 / N), (9 / N, 10 / N, 0, 1 / N), (.085 * H, .040 * H), body, (.02 * H, .02 * H), cannon=cn, foot=ft, k=(.45, .35), fps=60)
    clear_paws(m.sk, m.S, c)
    c["fps"] = 60
    m.C["run"], m.speeds["run"] = c, v


def clips(m, H):
    u = m.u
    m.idle(3.8, turn=1.2, roll=6)
    # the head goes up on the long neck and turns, quick and in stops
    z = {k: 0 for k in UP}
    m.key("look", 2.4, [(0, dict(z, **{"head.yaw": 0, "neck.yaw": 0, "ears.pitch": 0, "head.roll": 0})), (.26, dict(UP, **{"ears.pitch": 6})), (.60, dict(UP, **{"head.yaw": 0, "neck.yaw": 0})), (.74, {"head.yaw": 34, "neck.yaw": 10}), (1.10, {"head.yaw": 33, "neck.yaw": 10, "head.roll": 0}), (1.22, {"head.yaw": -30, "neck.yaw": -9, "head.roll": 7}), (1.75, {"head.yaw": -29, "neck.yaw": -9, "head.roll": 7}),
                         (1.95, dict(UP, **{"head.yaw": 0, "neck.yaw": 0, "head.roll": 0, "ears.pitch": 0})), (2.4, dict(z))], breath=2)
    d = m.bow(.012 * H, 40, **{"chest.pitch": 12, "hips.pitch": 4, "hips.y": -.05 * u})
    m.down("sniff", 2.4, d, sweep=16, nod=5, beats=8)
    # upright on its hind legs, forepaws hanging
    s = {"hips.pitch": -58, "hips.y": -.012 * H, "hips.z": -.035 * H, "spine.pitch": -8, "chest.pitch": -6, "neck.pitch": 6, "head.pitch": 62, "fB.y": .46 * H, "fB.z": -.13 * H, "fB.cannon": 74, "fB.foot": 86, "tail_1.pitch": 30}
    z = {k: 0 for k in s}
    m.key("stand", 3.0, [(0, dict(z, **{"head.yaw": 0})), (.38, dict(s)), (.85, {"head.yaw": 0}), (1.0, {"head.yaw": 38}), (1.45, {"head.yaw": 37}), (1.60, {"head.yaw": -36}), (2.15, {"head.yaw": -35}), (2.35, dict(s, **{"head.yaw": 0})), (3.0, dict(z))], breath=2)
    m.go("walk", .55, 24, "walk", high=1.1, sink=.05, add={"neck.pitch": 4, "head.pitch": -4})
    bound(m, H, 3.6, 18)
    m.jump(.62)
    m.tails()
    print("MOVE", m.report())


SPEC = dict(height=.17, budget=2000, ao=.05, loops=["idle", "walk", "run", "sniff"], notes="height at the shoulder; look lifts the head to 0.29 m; jump height is animated on the hips, the root stays")
