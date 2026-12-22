"""Ptarmigan: 30 cm of white bird with feathered feet. Folded and spread wings swap by scale, as on the owl."""
from .kit import *
from .kit import _face
from .clay import Clay

W, WS, WL, TAILC, BILL, COMB = lin("#F3F1F5"), lin("#D9D8E6"), lin("#E9E2E2"), lin("#45455A"), lin("#3A3844"), lin("#C76A5C")
SHO = np.array([.040, .185, .040])
A = [np.array(a) for a in ((0, 0, 0), (.080, .006, .012), (.165, .010, -.002), (.255, .004, -.050))]


def build():
    B = [("root", None, (0, 0, 0)), ("hips", "root", (0, .130, -.020)), ("chest", "hips", (0, .150, .030)), ("neck", "chest", (0, .205, .072)), ("head", "neck", (0, .252, .092)), ("jaw", "head", (0, .246, .112)), ("tail", "hips", (0, .128, -.095))]
    for k, s in (("l", 1), ("r", -1)):
        B += [("upper_leg_" + k, "hips", (s * .032, .108, .0)), ("lower_leg_" + k, "upper_leg_" + k, (s * .034, .064, -.020)), ("foot_" + k, "lower_leg_" + k, (s * .036, .018, .0)), ("fold_" + k, "chest", (s * .052, .190, .045))]
        p = "chest"
        for i in range(3):
            B.append(("wing_%s_%d" % (k, i + 1), p, (SHO + A[i]) * [s, 1, 1]))
            p = "wing_%s_%d" % (k, i + 1)
    sk = Giant(B, .036, knee=-1.0, lim=.97, sole=.055)
    J = sk.J
    S = Sculpt()
    rg = rnd(5)
    c = Clay(.014)
    c.egg((0, .136, -.018), (.072, .074, .096), {"hips": 1.0}, .03, xf.rx(-22))
    c.egg((0, .152, .036), (.066, .074, .066), {"chest": 1.0}, .03)
    c.limb((0, .185, .052), (0, .245, .088), (.047, .049), (.033, .034), ({"chest": 1.0}, {"neck": 1.0}), .03)
    c.egg((0, .258, .097), (.029, .029, .034), {"head": 1.0}, .012)
    c.limb((0, .140, -.085), (0, .125, -.130), (.036, .022), (.022, .010), {"tail": 1.0}, .02)
    c.limb((.032, .115, .0), (.034, .066, -.018), (.026, .028), (.015, .016), {"upper_leg_l": 1.0}, .012, both=True)
    skin(S, c, 138, .0085, lambda p, n: mix(W, WL, .6 * rg.rand()) if n[1] > -.2 else mix(WL, WS, .7))
    for s in (1, -1):
        k = "l" if s > 0 else "r"
        ft = {"foot_" + k: 1.0}
        x0 = s * .036
        S.pole([J["lower_leg_" + k], J["foot_" + k] + [0, -.004, 0]], [.013, .0125], WL, 5, [{"lower_leg_" + k: 1.0}, {"lower_leg_" + k: .5, "foot_" + k: .5}])
        S.shell([np.array([[x0 - .012, 0, -.018], [x0 + .012, 0, -.018], [x0 + .020, 0, .030], [x0, 0, .036], [x0 - .020, 0, .030]]), np.array([[x0 - .009, .015, -.012], [x0 + .009, .015, -.012], [x0 + .012, .009, .024], [x0, .008, .029], [x0 - .012, .009, .024]])], WL, ft, True, True)
        q = lambda *a: np.array(a, float) * [s, 1, 1]
        # eye with the red comb over it
        for r, l, cc in ((.0072, 0, lin("#1D1B22")), (.0022, .0012, lin("#F4F4FA"))):
            n = xf.unit(q(1, .12, .30))
            e = q(.0262, .262, .108) + n * (.0022 + l) + (np.array([0, .0022, .0015]) if l else 0)
            u, v = xf.unit(np.cross([0, 1.0, 0], n)), np.array([0, 1.0, 0])
            pp = [e + u * math.cos(a) * r + v * math.sin(a) * r for a in np.arange(5) * 2 * math.pi / 5]
            i = S.add_v(pp, {"head": 1.0})
            _face(S, i, pp, [(tuple(range(5)), cc)], n)
        leaf(S, q(.0245, .2715, .117), q(.05, .10, -1), .021, .008, q(1, .6, 0), COMB, {"head": 1.0}, .2, back=False, sink=-.002)
        # folded wing: three overlapping rows ending past the rump
        fw = {"fold_" + k: 1.0}
        for i, (y, z, l, wd, dy, cc) in enumerate(((.150, .045, .150, .052, -.34, WS), (.172, .040, .150, .050, -.30, W), (.150, .070, .100, .062, -.42, W), (.182, .062, .110, .056, -.36, mix(W, WS, .35)))):
            o, n = c.cast(q(.3, y, z), (-s, 0, 0))
            leaf(S, o + n * (.005 + .003 * i), q(.02, dy, -1), l, wd, n + [0, .2, 0], cc, fw, .16, back=i < 2, curl=.02)
        # spread wing
        ws = lambda t: wmix({"wing_%s_1" % k: 1.0}, {"wing_%s_2" % k: 1.0}, float(xf.sm(.75, 1.25, t))) if t < 1.4 else wmix({"wing_%s_2" % k: 1.0}, {"wing_%s_3" % k: 1.0}, float(xf.sm(1.75, 2.25, t)))
        at = lambda t: (SHO + A[min(int(t), 2)] + (A[min(int(t), 2) + 1] - A[min(int(t), 2)]) * (t - min(int(t), 2))) * [s, 1, 1]
        S.pole([at(t) for t in (0, 1, 2, 2.9)], [(.012, .011), (.011, .009), (.008, .007), .002], W, 4, [ws(t) for t in (0, 1, 2, 2.9)], up=(0, 1, 0))
        for i in range(5):
            u = i / 4
            a = math.radians(10 + 62 * u)
            leaf(S, at(1.95 + .85 * u), (s * math.sin(a), 0, -math.cos(a)), .125 - .02 * u, .036, (0, 1, 0), mix(W, WS, .3 * (i % 2)), ws(2.4), .10)
        for i in range(5):
            leaf(S, at(.10 + .42 * i) + [0, -.002, 0], (s * .10 * i / 4, -.02, -1), .110, .046, (0, 1, 0), mix(W, WS, .35 * (i % 2)), ws(.10 + .42 * i), .10)
        for i in range(4):
            leaf(S, at(.15 + .55 * i) + [0, .006, .006], (s * .06 * i, 0, -1), .068, .052, (0, 1, 0), W, ws(.15 + .55 * i), .12, back=False)
    S.pole([(0, .254, .120), (0, .250, .134), (0, .240, .142)], [(.0085, .0085), (.0065, .007), .0008], BILL, 5, {"head": 1.0})
    S.pole([(0, .245, .118), (0, .241, .134)], [(.006, .004), .001], dk(BILL, .2), 4, {"jaw": 1.0})
    for i in range(5):              # tail: white in the middle, dark outside
        a = math.radians((i - 2) * 13)
        leaf(S, (.010 * (i - 2), .131 - .002 * abs(i - 2), -.105), (math.sin(a), -.16, -math.cos(a)), .098, .036, (0, 1, 0), W if i in (1, 2, 3) else TAILC, {"tail": 1.0}, .10, tip=TAILC if i in (1, 3) else None)
    for y, z, m in ((.195, .060, 6),):          # soft collar and breast
        for i in range(m):
            a = 2 * math.pi * i / m
            d = np.array([math.sin(a), 0, math.cos(a)])
            o, n = c.cast(np.array([0, y, z]) + d * .2, -d)
            leaf(S, o, (d[0] * .1, -1, -.5 + .3 * d[2]), .060, .042, n, mix(W, WL, rg.rand()), c.weights(o[None])[0], .15, sink=.002, back=False)
    return sk, S, clips(sk), dict(fly=11.0)


def clips(sk):
    C = {}

    def wings(c, fold):
        f = np.clip(np.broadcast_to(fold, c["t"].shape), 0, 1)
        for k in "lr":
            c["scale"]["wing_%s_1" % k] = np.repeat(np.maximum(xf.sm(.75, .3, f), .01)[:, None], 3, 1)
            c["scale"]["fold_" + k] = np.repeat(np.maximum(xf.sm(.3, .75, f), .01)[:, None], 3, 1)
        return c
    pair = lambda d: {("%s_%s%s.%s" % (b, k, i, a)): v * (1 if k == "l" or a == "pitch" else -1) for (b, i, a), v in d.items() for k in "lr"}
    st = {"hips.y": -.006, "foot_l.z": .006, "foot_r.z": -.006, "foot_l.x": .002, "foot_r.x": .002}
    ruf = lambda v: {"fold_l.roll": v, "fold_r.roll": -v}
    C["idle"] = wings(sk.clip(4.0, True, None, [(0, {"head.yaw": 0, "head.pitch": 0, "neck.pitch": 0, "hips.y": -.006, "tail.pitch": 0, "head.roll": 0, "chest.pitch": 0}), (.5, {"head.yaw": 0, "chest.pitch": -1.5}), (.60, {"head.yaw": 34, "head.pitch": -4}), (1.3, {"head.yaw": 34, "hips.y": -.004, "chest.pitch": .8}), (1.4, {"head.yaw": 24, "head.pitch": 8, "head.roll": 0}), (1.52, {"head.roll": 15}), (2.0, {"head.roll": 15, "head.yaw": 24, "tail.pitch": 0}),
                                              (2.1, {"head.roll": 0, "head.yaw": -30, "head.pitch": 2, "tail.pitch": 9, "chest.pitch": -1.5}), (2.25, {"tail.pitch": 0}), (2.8, {"head.yaw": -30, "neck.pitch": 0, **ruf(0)}), (2.9, {"head.yaw": -10, "neck.pitch": -6}), (3.0, ruf(9)), (3.08, ruf(2)), (3.16, ruf(8)), (3.3, ruf(0)), (3.5, {"head.yaw": 0, "neck.pitch": 0}), (4.0, {})], st), 1.0)
    C["hop"] = wings(sk.clip(.5, False, None, [(0, {"hips.y": -.006}), (.10, dict({"hips.y": -.026, "hips.pitch": 10, "neck.pitch": 8, "tail.pitch": -8, "foot_l.y": 0, "foot_r.y": 0, "foot_l.pitch": 0, "foot_r.pitch": 0}, **ruf(0))), (.18, {"foot_l.pitch": 26, "foot_r.pitch": 26, "foot_l.y": 0, "foot_r.y": 0, "hips.y": .008}), (.27, dict({"hips.y": .055, "hips.pitch": -8, "neck.pitch": -5, "foot_l.y": .040, "foot_r.y": .036, "foot_l.pitch": 30, "foot_r.pitch": 34, "tail.pitch": 8}, **ruf(14))), (.36, {"foot_l.y": 0, "foot_r.y": 0, "foot_l.pitch": 0, "foot_r.pitch": 0, "hips.y": -.004}),
                                           (.41, dict({"hips.y": -.024, "hips.pitch": 6, "tail.pitch": -7}, **ruf(0))), (.5, {"hips.y": -.006, "hips.pitch": 0, "neck.pitch": 0, "tail.pitch": 0})], st), 1.0)
    AIR = {"hips.pitch": 14, "chest.pitch": 4, "neck.pitch": 14, "head.pitch": -26, "tail.pitch": 4, "hips.y": .10, "foot_l.y": .165, "foot_r.y": .165, "foot_l.z": -.085, "foot_r.z": -.085, "foot_l.pitch": 70, "foot_r.pitch": 70}

    def beat(c, a=1.0):
        """c(lag) is 1 at the top of the stroke."""
        up = np.clip(c(-.26), 0, 1)
        return dict(pair({("wing", "_1", "roll"): a * 50 * c(0) + 8, ("wing", "_2", "roll"): a * (15 * c(.12) - 24 * up) + 2, ("wing", "_3", "roll"): a * (20 * c(.2) - 22 * up) + 4, ("wing", "_1", "pitch"): a * 12 * c(.24), ("wing", "_2", "yaw"): -8 * a * up, ("wing", "_3", "yaw"): 34 * a * up}), **{"hips.y": -.013 * a * c(.06), "hips.pitch": -2.5 * a * c(.3), "head.pitch": 2.5 * a * c(.3), "tail.pitch": 4 * a * c(.4)})
    C["fly"] = wings(sk.clip(1 / 3, True, lambda p, C_: beat(C_), base=AIR), 0.0)
    T = .8
    t = np.arange(int(T * FPS) + 1) / FPS
    on = xf.sm(.16, .26, t)

    def rise(p, C_):
        q = 3 * (p * T - T) * on           # the last frame is the first of `fly`
        o = beat(lambda ph: np.cos(2 * np.pi * (q - ph)), 1.0)
        return {k: v * xf.sm(.12, .24, t) for k, v in o.items()}
    keys = [(0, {k: st.get(k, 0) for k in AIR}), (.15, {"hips.y": -.032, "hips.pitch": 16, "chest.pitch": 0, "neck.pitch": 6, "head.pitch": -8, "tail.pitch": -10, "foot_l.y": 0, "foot_r.y": 0, "foot_l.pitch": 0, "foot_r.pitch": 0, "foot_l.z": .006, "foot_r.z": -.006}), (.26, {"hips.y": .022, "hips.pitch": -26, "foot_l.pitch": 36, "foot_r.pitch": 36, "foot_l.y": 0, "foot_r.y": 0, "neck.pitch": 10}), (.42, {"hips.y": .085, "hips.pitch": -18, "tail.pitch": 12, "foot_l.y": .07, "foot_r.y": .06, "foot_l.z": -.04, "foot_r.z": -.045}), (T, AIR)]
    C["takeoff"] = wings(sk.clip(T, False, rise, keys, st), xf.sm(.26, .16, t))
    return C


SPEC = dict(height=.3, budget=700, ao=.06, loops=["idle", "fly"], notes="takeoff ends in the first frame of fly, 0.10 m above where it stood")
