"""The First Listener. It has stood with its ear to the ground for so long that the ice has taken its cloak. Wide antlers, long arms, white eyes,
and below the knees it is hardly there. Built on the people's rig at 1 : K, posed with the same tools, and enlarged at the end."""
import math
import numpy as np
from chars import xf, clips
from chars.rig import Human
from chars.parts import garment_w, cape_w
from chars.others import frame, void_face
from chars.players import dims, hood
from chars.sculpt import Sculpt, lin, lt, dk, mix, rnd, wmix
from beasts.kit import blade, branch, icicle, leaf, _face
from .motion import dead, steps, shiver, second_hand, Loose, TINY
from .standing import Actor, Painted, ears, hold, still, lap
from .pack import pack

K = 2.35
NIGHT, DUSK, MID = lin("#1A2230"), lin("#28323F"), lin("#3D4C5E")
HAZE, FROST = lin("#8C9DAA"), lin("#C3DCE8")
ICE, ICE_M, ICE_D = lin("#CDE9F3"), lin("#9CCBDF"), lin("#6E9FC0")
HORN, HORN_D, HORN_L = lin("#5C5350"), lin("#3A3438"), lin("#A79A8E")
STONE, STONE_D, STONE_L, WHITE = lin("#6C7480"), lin("#4B5260"), lin("#98A2AE"), lin("#FFFFFF")
O, H = np.array([0, 1.505, .030]), .235
SPOT = np.array([0, .56, .60])                       # where the stone stands: the middle of its grip
LOW, TOP = .60, .42                                  # from the grip to the foot and to the head of the stone
FLOES = 9
UPSIDE = xf.rx(180.0)                                # the stone's +Y is its foot


def rig_():
    return Human(dims(.080, .385, .410, .100, 1.05, 1.24, 1.455, 1.525, .205, 1.385, .400, .420, 11, (-.066, .085, .165, .020), (0, 1.25, -.17),
                      [(0, 1.475, .165), (0, 1.36, .215), (0, 1.24, .235), (0, 1.12, .240), (0, .98, .235)], 1.0, .05, .29, .17, coat_open=1,
                      dead_coat={"coat.side": 16, "coat.fwd": -12, "coat.side2": 6, "coat.fwd2": -4, "coat.back": -20, "coat.back2": -8},
                      scarf_sim=dict(k=70.0, k2=36.0, damp=12.0, grav=9.8, drag=1.2, flut=.4), hair_1=(0, 1.62, -.13), hair_2=(0, 1.42, -.20), hair_tip=(0, 1.16, -.24), grip=.075))


def antler(s, S, w):
    """Wide, low, branching; ice hangs from every fork."""
    q = lambda x, y, z: np.array([s * x, y, z])
    B = lambda pts, rad, n=5, ice=(), c=HORN, t=HORN_L: branch(S, pts, [x * 1.55 if x > .004 else x for x in rad], c, w, n, 0, ice, tipcol=t)
    main = [q(.055, 1.700, .06), q(.15, 1.800, .02), q(.31, 1.865, -.05), q(.50, 1.900, -.07), q(.66, 1.985, -.03), q(.755, 2.130, .05)]
    B(main, [.030, .027, .023, .019, .014, .003], 5, [(.38, .13), (.58, .19), (.76, .10)])
    B([main[1], q(.20, 1.93, .07), q(.185, 2.06, .13)], [.018, .013, .003], 4)
    B([main[2], q(.36, 2.02, -.04), q(.33, 2.215, .03)], [.018, .013, .003], 4)
    B([q(.36, 2.02, -.04), q(.45, 2.12, -.06)], [.010, .002], 3)
    B([main[3], q(.55, 2.04, -.13), q(.52, 2.19, -.14)], [.015, .010, .002], 4)
    B([main[3], q(.64, 1.86, -.02), q(.76, 1.90, .06)], [.012, .009, .002], 4, [(.55, .12)])
    B([main[4], q(.79, 1.97, -.10)], [.010, .002], 3)
    B([main[0], q(.10, 1.755, .17), q(.085, 1.83, .27)], [.016, .011, .003], 4)


def mesh():
    rig = rig_()
    d = rig.d
    S = Sculpt()
    rg = rnd(41)
    T, R, TC, KC, gw = frame(rig, S, .125, .160, .170, .82, NIGHT, 1.0, .27, .195, [p + (4 if (p // 24) % 2 else 0) for p in range(0, 360, 24)], mix(DUSK, MID, .5), mix(MID, HAZE, .6), split=False, glove=lin("#222A38"), beltw=0, sleevecol=DUSK, puff=.92, gl_s=.8, leg=.72, boot_w=.042)
    cw = cape_w(rig, 1.31, .30)

    def w(p):
        if p[1] > .99:
            t = float(xf.sm(.99, 1.12, p[1]))
            return wmix(gw([p[0], max(p[1], .99), p[2]]), cw(p), t)
        return gw(p)
    S.add(T)
    S.add(R)
    # ---- the cloak: strand over strand. Dark at the shoulders, haze at the knees, and then only points of frost
    fade = [NIGHT, mix(NIGHT, DUSK, .7), mix(DUSK, MID, .6), mix(MID, HAZE, .55), mix(HAZE, FROST, .45)]
    for n, r_, top, wd, lo, hi, sd, dim in ((21, 1.0, 1.42, .155, .03, .34, 3, 0), (13, .84, 1.30, .20, .10, .46, 9, .25)):
        g = rnd(sd)
        for j in range(n):
            phi = 360 * (j + .5) / n + g.uniform(-3, 3)
            low = g.uniform(lo, hi) * (1.0 if j % 2 else .45) + .01
            pts, ws, wt, out = [], [], [], []
            for i, y in enumerate(np.linspace(top, low, 6)):
                a = math.radians(phi + g.uniform(-3.5, 3.5) * (i > 1))
                r = float(np.interp(y, [.0, .30, .70, 1.0, 1.25, 1.38, 1.45], [.265, .262, .245, .225, .245, .215, .12])) * r_ * (1 + .02 * (j % 3))
                p = [math.sin(a) * r * (1.10 if y > 1.1 else 1), y, math.cos(a) * r * .84 - .012]
                pts.append(p)
                out.append([math.sin(a), .1, math.cos(a)])
                wt.append(w(p))
                ws.append(wd * (.70, 1.0, 1.05, .92, .58, 0)[i])
            c = [dk(q, dim + .06 * (j % 3)) for q in fade]
            blade(S, pts, ws, np.array(out), c, wt, .09 if j % 2 else -.05, under=[dk(NIGHT, .3)] * 3 + [dk(HAZE, .4)] * 2)
    # ---- shoulders: three rows of frozen fleece
    for y0, y1, r0, r1, n, col, off in ((1.30, 1.06, .200, .285, 15, NIGHT, .5), (1.40, 1.19, .150, .280, 14, DUSK, 0), (1.485, 1.33, .085, .235, 12, MID, .5)):
        for i in range(n):
            a = 2 * math.pi * (i + off) / n
            u = np.array([math.sin(a), 0, math.cos(a) * .76])
            m = rg.uniform(.92, 1.10)
            pts = [u * r0 + [0, y0, -.01], u * (r0 + (r1 - r0) * .7) * m + [0, y0 - (y0 - y1) * .35, -.01], u * r1 * m + [0, y1 + rg.uniform(-.09, .03), -.01]]
            wd = 2 * math.pi * r1 / n
            blade(S, pts, [wd * .7, wd * 1.2, 0], u + [0, .45, 0], [col, mix(col, HAZE, .28)], [cw(p) for p in pts], .10)
    # ice has grown out of the back and the shoulders
    for x, y, z, l, ax, az in ((.17, 1.40, -.05, .17, 26, -.3), (.215, 1.36, -.03, .12, 46, -.1), (.10, 1.42, -.12, .20, 12, -.7), (-.18, 1.40, -.04, .13, -30, -.3), (-.12, 1.41, -.12, .22, -14, -.6), (-.225, 1.35, -.04, .10, -52, 0), (.0, 1.36, -.19, .16, 0, -1.0)):
        b = np.array([x, y, z])
        t = xf.unit(np.array([math.sin(math.radians(ax)), math.cos(math.radians(ax)), az]))
        S.clump([b - t * .03, b + t * l * .5, b + t * l], [.050, .038, 0], [.022, .016, 0], (0, .2, 1), ICE_M, cw(b), col2=ICE_D)
    # ---- the head: a hood frozen into a hood, a face of dark ice, white eyes
    void_face(S, O, H)
    hood(S, rig, O, H, NIGHT, MID, .92, deep=.10, point=.16)
    q = lambda x, y, z: O + np.array([x, y, z]) * H
    hw = {"head": 1.0}
    V = [q(-.34, .98, .40), q(0, 1.06, .50), q(.34, .98, .40), q(-.40, .52, .42), q(0, .56, .62), q(.40, .52, .42), q(-.24, .02, .44), q(0, -.04, .62), q(.24, .02, .44), q(0, -.46, .46)]
    i = S.add_v(V, hw)
    FC = lin("#2A3646")
    for f, c in (((0, 1, 4, 3), dk(FC, .2)), ((1, 2, 5, 4), dk(FC, .3)), ((3, 4, 7, 6), FC), ((4, 5, 8, 7), dk(FC, .15)), ((6, 7, 9), lt(FC, .15)), ((7, 8, 9), FC)):
        _face(S, i, V, [(f, c)], np.array([0, 0, 1.0]))
    for s in (1, -1):
        e = [q(s * .06, .53, .68), q(s * .20, .69, .64), q(s * .42, .67, .50), q(s * .24, .46, .62)]
        i = S.add_v(e, {"eyes": 1.0})
        _face(S, i, e, [((0, 1, 2, 3), WHITE)], np.array([0, 0, 1.0]), 1.0)
    ears(S, O, H, s=1.12, z=.08)
    for s, b in ((1, "antler_l"), (-1, "antler_r")):
        antler(s, S, {b: 1.0})
    for a, l in ((-64, .10), (-38, .15), (-13, .20), (13, .17), (38, .13), (64, .11), (110, .12), (-110, .14), (180, .16)):      # the crown between them
        r = math.radians(a)
        b = np.array([math.sin(r) * .135, 1.735 - .02 * abs(math.sin(r)), math.cos(r) * .125 + .015])
        t = xf.unit([math.sin(r) * .35, 1, math.cos(r) * .30])
        S.clump([b - t * .035, b + t * l * .45, b + t * l], [.038, .030, 0], [.016, .013, 0], (math.sin(r), .1, math.cos(r)), ICE, hw, col2=ICE_M)
    # ---- a beard of frozen strands down the breast, hair down the back
    for j, (x, l, wd) in enumerate(((0, 1.0, .085), (.055, .80, .070), (-.055, .86, .070), (.095, .55, .055), (-.095, .60, .055))):
        P_ = [np.array(d["scarf_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["scarf_tip"])]
        pts = [P_[0] + [x * .8, .01, -.012 * abs(j)]] + [P_[0] + (p - P_[0]) * l + [x * (1 - .5 * k / 3), 0, -.02 * (j > 0)] for k, p in enumerate(P_[1:])]
        blade(S, pts, [wd * .8, wd, wd * .8, wd * .5, 0], (x * 4, .1, 1), [MID, mix(MID, HAZE, .3), mix(MID, HAZE, .6), mix(HAZE, FROST, .5)], [{"head": .5, "scarf_1": .5}] + [{"scarf_%d" % k: 1.0} for k in (1, 2, 3, 4)], .14, under=NIGHT)
    for x, l in ((0, 1.0), (.07, .8), (-.07, .85)):
        A = [np.array(d[k]) for k in ("hair_1", "hair_2", "hair_tip")]
        pts = [A[0] + [x, .02, -.01], A[1] + [x * 1.3, 0, -.02], A[1] + (A[2] - A[1]) * l + [x * 1.2, 0, -.02]]
        blade(S, pts, [.09, .085, 0], (x * 3, .1, -1), [DUSK, mix(MID, HAZE, .4)], [{"head": .6, "hair_1": .4}, {"hair_1": .4, "hair_2": .6}, {"hair_2": 1.0}], .14, under=NIGHT)
    # ---- arms far too long, rags behind them, fingers like icicles
    for s, k in ((1, "l"), (-1, "r")):
        A = rig.A[k]
        W_ = rig.J["hand_" + k]
        up, lo, hd = {"upper_arm_" + k: 1.0}, {"lower_arm_" + k: 1.0}, {"hand_" + k: 1.0}
        for j, (y, l, wd) in enumerate(((.10, .30, .11), (.24, .33, .11), (.36, .36, .10), (.50, .34, .10), (.62, .30, .085), (.74, .24, .07))):
            b = rig.J["upper_arm_" + k] + A @ [0, -y, -.045]
            blade(S, [b, b + A @ [s * .02, -l * .45, -l * .28], b + A @ [s * .03, -l, -l * .42]], [wd * .8, wd, 0], (s, .2, -.3) if j % 2 else (s * .4, .2, -1), [DUSK if j % 2 else NIGHT, mix(MID, HAZE, .45)], up if y < .38 else lo, .12)
        for x, z, l, b in ((.030, -.030, .235, .03), (.034, .004, .27, .035), (.028, .036, .25, .03), (-.004, .058, .17, .05)):
            p0 = W_ + A @ [s * x * .5, -.045, z * .8]
            p1 = p0 + A @ [s * x * .9, -l * .48, z * .4 + b * .4]
            p2 = p0 + A @ [s * x * .1, -l, z * .5 + b * 2.0]
            S.pole([p0, p1, p2], [.014, .012, .002], [lin("#3A4658"), lin("#5F7185"), FROST], 4, hd)
    # ---- the standing stone: older than the figure. One rune, cut deep
    m = Sculpt()
    rgs = rnd(12)
    rings = []
    for y, a, b in ((LOW, .070, .055), (LOW - .16, .105, .068), (.10, .112, .074), (-.20, .098, .066), (-TOP + .07, .082, .056), (-TOP, .045, .034)):
        ph = np.arange(6) * math.pi / 3 + .3
        rings.append(np.stack([np.cos(ph) * a * rgs.uniform(.90, 1.10, 6), np.full(6, y) + rgs.uniform(-.012, .012, 6), np.sin(ph) * b * rgs.uniform(.9, 1.1, 6)], 1))
    tone = [ICE_D, STONE_D, STONE, STONE, STONE_L]
    m.shell(rings, lambda i, j: tone[i] if (i + j) % 3 else dk(tone[i], .12), {"stone": 1.0}, True, True, capcol=lin("#E4EAF2"))
    for sg in (1, -1):
        for a, b, wd in (((0, -.26), (0, .16), .016), ((0, -.20), (.050, -.13), .014), ((0, -.10), (-.050, -.03), .014), ((.0, .02), (.046, .09), .014)):
            a, b = np.array([a[0], a[1], sg * .078]), np.array([b[0], b[1], sg * .078])
            u = xf.unit(np.cross(b - a, [0, 0, 1.0])) * wd / 2
            v = [a - u, a + u, b + u * .6, b - u * .6]
            i = m.add_v(v, {"stone": 1.0})
            _face(m, i, v, [((0, 1, 2, 3), ICE)], np.array([0, 0, float(sg)]), .9)
    S.add(m, UPSIDE, SPOT, {"stone": 1.0})
    # ---- the ice that has grown round the hem
    parts = {"stone": ("root", SPOT, None), "eyes": ("head", q(0, .58, .58), None), "antler_l": ("head", np.array([.055, 1.70, .06]), None), "antler_r": ("head", np.array([-.055, 1.70, .06]), None)}
    for i in range(FLOES):
        a = 2 * math.pi * (i + .3) / FLOES
        r, h, wd = rg.uniform(.27, .40), (.50, .20, .34, .13, .42)[i % 5] * rg.uniform(.9, 1.15), rg.uniform(.10, .19)
        u, t = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
        c = u * r
        tl, ou = rg.uniform(-.10, .10), rg.uniform(-.12, .05)          # each leans its own way
        v = [c + t * wd, c + u * .11, c - t * wd, c - u * .06, c + u * ou + t * tl + [0, h, 0], c + t * (wd * .60 + tl * .4) + u * .02 + [0, h * rg.uniform(.35, .7), 0], c - t * (wd * .65 - tl * .4) + u * .03 + [0, h * rg.uniform(.2, .5), 0]]
        n = "floe_%d" % (i + 1)
        k = S.add_v(v, {n: 1.0})
        mid_ = np.mean(v, 0)
        for f, col in (((0, 1, 5), ICE_M), ((1, 4, 5), ICE), ((1, 6, 4), mix(ICE, WHITE, .4)), ((1, 2, 6), ICE_M), ((2, 3, 6), ICE_D), ((3, 4, 6), ICE_D), ((3, 0, 5), ICE_D), ((3, 5, 4), ICE_M), ((0, 3, 2, 1), ICE_D)):
            _face(S, k, v, [(f, col)], np.mean([v[x] for x in f], 0) - mid_, .12)
        parts[n] = ("root", c + [0, h * .3, 0], None)
    return rig, S, parts


# ------------------------------------------------------------------ motion (human scale; everything is multiplied by K at the end)
STANCE = {"h.x": 0, "h.y": -.055, "h.z": -.02, "h.roll": 0, "h.yaw": 0, "h.pitch": 4, "spine.pitch": 9, "chest.pitch": 14, "spine.roll": 0, "chest.roll": 0, "chest.yaw": 0, "neck.pitch": 4, "head.pitch": -14, "head.yaw": 0, "head.roll": 7,
          "fL.x": .07, "fR.x": .07, "fL.z": .05, "fR.z": -.06, "fL.yaw": 14, "fR.yaw": 18, "lL.out": 8, "lR.out": 8, "aL.swing": 24, "aL.abd": 23, "aL.elbow": 14, "aL.twist": 14, "aL.hflex": 6, "aL.shup": 0,
          "aR.swing": 12, "aR.abd": 25, "aR.elbow": 34, "aR.twist": 6, "aR.hflex": 0, "aR.shup": 0}
CARRY = {"lance.w": 1, "lance.pitch": 206, "lance.yaw": 0}


def animate(rig, S, parts):
    st = dict(stance={"aB.swing": 0}, idle=dict(STANCE, **CARRY))
    A = Actor(rig, S, st)
    R = A.R
    for k in list(R):
        if k.endswith((".hdev", ".pron")):
            R[k] = 0.0
    fl, fr = A.foot("l"), A.foot("r")
    loose = Loose(rig, parts, ["floe_%d" % (i + 1) for i in range(FLOES)])
    held = {}                                        # clip -> weight of the hand on the stone, 0 it stands where it stood .. 1 it is carried
    look = {}                                        # clip -> scale of the eyes

    def add(name, clip, stone=1.0, eyes=1.0, **k):
        body = k.pop("body", ())
        flat = k.pop("flat", False)
        drop = k.pop("drop", True)
        c = A.add(name, clip, drop, flat, body, **k)
        held[name], look[name] = np.zeros(len(c["t"])) + stone, np.zeros(len(c["t"])) + eyes
        return c

    def on_stone(P, w, k="lr", y=TOP, x=.055, z=.02, tw=0.0):
        """Hands laid over the head of the standing stone, elbows out."""
        for s in k:
            sg = 1 if s == "l" else -1
            P["arm_%s.ik" % s], P["arm_%s.world" % s] = np.zeros(P.F) + w, np.ones(P.F)
            P["hand_%s.x" % s], P["hand_%s.y" % s], P["hand_%s.z" % s] = np.full(P.F, x), np.full(P.F, SPOT[1] + y + (.055 if s == "l" else .035)), np.full(P.F, SPOT[2] - .075 + (z if s == "l" else -z))
            P["hand_%s.pitch" % s], P["hand_%s.yaw" % s], P["hand_%s.roll" % s], P["hand_%s.turn" % s] = np.full(P.F, 66.0), np.full(P.F, -28.0), np.zeros(P.F), np.full(P.F, 0.0)
            P["arm_%s.pout" % s] = np.full(P.F, 1.1)

    # ---- as it has always stood: bent over the stone, one ear to the floor
    LS = {"h.y": -.13, "h.z": -.07, "h.pitch": 24, "h.roll": 0, "h.yaw": 0, "spine.pitch": 19, "chest.pitch": 21, "chest.roll": 6, "chest.yaw": 6, "neck.pitch": 8, "neck.roll": 22, "head.roll": 48, "head.pitch": 20, "head.yaw": -16,
          "fL.x": .05, "fR.x": .05, "fL.z": .02, "fR.z": -.03, "aB.shup": 6, "lance.w": 0}
    l2 = dict(LS, **{"head.roll": 55, "head.pitch": 23, "neck.roll": 25})
    l3 = dict(LS, **{"head.roll": 52, "head.yaw": -30, "head.pitch": 25})
    P, t, lp = A.key(9.0, [(0, LS)] + dead(2.6, 2.75, LS, l2) + dead(5.2, 6.4, l2, l3) + dead(8.0, 8.6, l3, LS) + [(9.0, LS)], True, 0)
    on_stone(P, 1)
    add("listen", (P, t, lp), 0, .55, floes=True)
    # ---- the head comes off the stone and turns to where you are; the hands stay
    TN = {"h.y": -.11, "h.z": -.08, "h.pitch": 20, "h.yaw": -7, "spine.pitch": 14, "spine.yaw": -8, "chest.pitch": 14, "chest.roll": 2, "chest.yaw": -16, "neck.pitch": -4, "neck.roll": 0, "neck.yaw": -26, "head.roll": 14, "head.pitch": -22, "head.yaw": -46, "aB.shup": 8}
    P, t, lp = A.key(1.5, [(0, LS), (.18, dict(LS, **{"head.roll": 50}))] + dead(.22, .70, dict({k: LS.get(k, 0) for k in TN}, **{"head.roll": 50}), dict({k: LS.get(k, 0) for k in TN}, **{"head.roll": 6, "neck.roll": 0, "head.pitch": -10, "neck.pitch": 0, "head.yaw": -16})) +
                     dead(.88, 1.30, dict({k: LS.get(k, 0) for k in TN}, **{"head.roll": 6, "neck.roll": 0, "head.pitch": -10, "neck.pitch": 0, "head.yaw": -16}), TN) + [(1.5, TN)], lag=0, **{"lance__w": 0})
    for n, v in (("foot_l.x", .05), ("foot_r.x", .05), ("foot_l.z", .02), ("foot_r.z", -.03)):
        P[n] = np.full(P.F, v)
    on_stone(P, 1)
    add("turn", (P, t, lp), 0, .55 + .55 * xf.sm(.86, .96, t), floes=True, ends="turned")
    # ---- the ice breaks. It strains, everything holds; then it goes, piece by piece, and what stands up does not stop growing
    P, t, lp = A.key(4.0, [
        (0, TN), (.35, dict(TN, **{"h.y": -.125, "chest.pitch": 17})),
        (.95, {"h.y": -.17, "h.z": -.09, "h.pitch": 27, "h.yaw": -3, "spine.pitch": 20, "spine.yaw": -3, "chest.pitch": 23, "chest.yaw": -5, "neck.pitch": 6, "neck.yaw": -8, "head.pitch": 8, "head.yaw": -12, "head.roll": 6, "aB.shup": 15}),
        (1.15, {"h.y": -.165, "h.pitch": 26, "chest.pitch": 22, "aB.shup": 16}),
        (1.32, {"h.y": -.10, "h.z": -.08, "h.pitch": 14, "h.yaw": 0, "spine.pitch": 8, "spine.yaw": 0, "chest.pitch": 6, "chest.yaw": 0, "neck.yaw": 0, "neck.pitch": 4, "head.pitch": 6, "head.yaw": 0, "aB.shup": 10}),
        (1.70, {"h.y": -.10, "h.pitch": 14, "spine.pitch": 8, "chest.pitch": 6, "head.pitch": 7}),
        (2.75, {"h.y": -.022, "h.z": -.02, "h.pitch": -3, "spine.pitch": -4, "chest.pitch": -7, "neck.pitch": -4, "head.pitch": -10, "aB.shup": 4, "head.roll": 0, "lance.w": 0}),
        (3.05, {"h.y": -.022, "h.pitch": -3, "spine.pitch": -4, "chest.pitch": -8, "head.pitch": -11, "lance.w": 1}),
        (3.60, {"h.y": -.05, "h.pitch": 4, "spine.pitch": 8, "chest.pitch": 13, "neck.pitch": 4, "head.pitch": -12, "head.roll": 0}), (4.0, dict({k: v for k, v in STANCE.items() if not k.startswith("f")}, **{"lance.w": 1}))], lag=.15, lance__pitch=206)
    shiver(P, t, .30, 1.30, {"chest.roll": 1.3, "spine.roll": 1.0, "head.yaw": 1.8, "arm_l.shup": 2, "arm_r.shup": 2}, hz=9)
    f0l, f0r = dict(fl, x=.05, z=.02), dict(fr, x=.05, z=-.03)
    steps(P, t, "l", f0l, [(1.95, 2.30, dict(fl), .07)])
    steps(P, t, "r", f0r, [(2.45, 2.80, dict(fr), .07)])
    on_stone(P, 1)
    P["arm_l.ik"], P["arm_r.ik"] = 1 - xf.sm(1.75, 2.45, t), 1 - xf.sm(2.35, 3.10, t)
    add("stand_up", (P, t, lp), xf.sm(2.60, 3.10, t), 1.0 + .25 * xf.sm(1.2, 1.35, t) * xf.sm(2.2, 1.8, t), breaks=1.15, floes=True)

    # ---- standing among the trees: this is what is seen from far away
    s1 = {"head.yaw": 0, "head.roll": 7, "head.pitch": -14}
    s2 = {"head.yaw": 24, "head.roll": -9, "head.pitch": -10}
    P, t, lp = A.key(8.0, [(0, s1)] + dead(3.0, 3.9, s1, s2) + dead(6.4, 7.3, s2, s1) + [(8.0, s1)], True, 0, **CARRY_())
    P["chest.pitch"] = P["chest.pitch"] + 1.2 * np.cos(2 * np.pi * t / 8)
    add("stand", (P, t, lp))
    # ---- the same figure as a sighting, hundreds of metres off: upright, empty hands hanging, no stone; antlers and eyes a little too large so that they carry
    f1 = {"head.yaw": 0, "head.roll": 0}
    f2 = {"head.yaw": -20, "head.roll": 12}
    P, t, lp = A.key(12.0, [(0, f1)] + dead(5.0, 6.6, f1, f2) + dead(9.6, 11.2, f2, f1) + [(12.0, f1)], True, 0, h__y=-.02, h__pitch=0, spine__pitch=4, chest__pitch=9, neck__pitch=2, head__pitch=-6, aL__swing=10, aR__swing=10, aL__abd=27, aR__abd=27, aL__elbow=20, aR__elbow=20, fL__z=0, fR__z=0)
    P["chest.pitch"] = P["chest.pitch"] + 1.0 * np.cos(2 * np.pi * t / 12)
    add("loom", (P, t, lp), 0, 2.6, far=True)
    # ---- the walk: each step is put down as if the ground might answer
    g = dict(R)
    P, t, lp = clips.gait(rig, st, 1.4 / K, 62, .66, base=dict(g, **{"hips.y": -.085}), stance=((0, 14), (.16, 0), (.6, -2), (1, -38)), lift=(.10, .16, .03), fsw=-36, bob=.018, bobp=.14, sway=.050, hyaw=6, cyaw=3, lean=8, clean=24, roll=2.5, track=.25)
    for k in "lr":
        hold(P, k, **{n: R.get("arm_%s.%s" % (k, n), 0) for n in ("swing", "elbow", "abd", "twist", "hflex", "shup")})
    P["arm_l.swing"] = P["arm_l.swing"] + 7 * np.cos(2 * np.pi * (t / t[-1] - .55))
    still(P, "head.stab", to=1), still(P, "gaze.pitch", to=6), still(P, "gaze.roll", to=7), still(P, "gaze.yaw", to=0)
    P["head.pitch"] = np.zeros(P.F)
    P["head.roll"] = np.zeros(P.F)
    P["lance.w"], P["lance.pitch"], P["lance.yaw"] = np.ones(P.F), np.full(P.F, 206.0), np.zeros(P.F)
    P["wind.z"], P["wind.y"] = P["wind.z"] * .6, np.full(P.F, .2)
    add("walk", (P, t, lp), drop="const", speed=1.4)

    # ---- sweep: the stone is drawn far back and low, waits, and comes round at the height of a man
    ba = {"h.yaw": -40, "spine.yaw": -18, "chest.yaw": -34, "h.y": -.13, "h.z": -.06, "h.pitch": 6, "chest.pitch": 6, "spine.pitch": 6, "aR.swing": -6, "aR.abd": 66, "aR.elbow": 12, "aR.shup": 8, "aL.swing": 62, "aL.abd": 4, "aL.elbow": 26, "lance.pitch": 98, "lance.yaw": -140}
    P, t, lp = A.key(1.8, [
        (0, dict(CARRY)), (.18, {"h.yaw": 5, "chest.yaw": 7, "h.y": -.08, "lance.pitch": 190, "lance.yaw": -20}),
        (.66, ba), (.88, dict(ba, **{"chest.yaw": -38, "lance.yaw": -150, "h.y": -.15})),
        (1.10, {"h.yaw": 6, "spine.yaw": 5, "chest.yaw": 10, "h.y": -.19, "h.z": .10, "h.pitch": 16, "spine.pitch": 12, "chest.pitch": 14, "aR.swing": 74, "aR.abd": 12, "aR.elbow": 5, "aL.swing": -16, "aL.abd": 40, "lance.pitch": 100, "lance.yaw": 0}),
        (1.22, {"h.yaw": 36, "spine.yaw": 16, "chest.yaw": 32, "h.y": -.20, "h.z": .12, "aR.swing": 68, "aR.abd": -34, "aR.elbow": 14, "aL.swing": -42, "lance.pitch": 104, "lance.yaw": 92}),
        (1.42, {"h.yaw": 40, "chest.yaw": 35, "h.y": -.195, "aR.abd": -36, "aR.swing": 62, "lance.pitch": 116, "lance.yaw": 102}),
        (1.8, dict({k: STANCE.get(k, 0) for k in ("h.yaw", "h.y", "h.z", "h.pitch", "spine.pitch", "chest.pitch", "chest.yaw", "aR.swing", "aR.abd", "aR.elbow", "aL.swing", "aL.abd", "aL.elbow", "aR.shup")}, **{"spine.yaw": 0, "lance.pitch": 206, "lance.yaw": 0}))], lag=.10)
    P["head.stab"], P["gaze.pitch"], P["gaze.roll"] = xf.sm(0, .25, t) * xf.sm(1.8, 1.5, t), np.full(P.F, 14.0), np.full(P.F, 5.0)
    steps(P, t, "r", fr, [(.14, .44, {"z": -.30, "x": .12, "yaw": 48}, .08), (1.46, 1.74, dict(fr), .06)])
    steps(P, t, "l", fl, [(.86, 1.07, {"z": .30, "x": .08, "yaw": 2}, .09), (1.50, 1.78, dict(fl), .05)])
    P["foot_r.pitch"] = P["foot_r.pitch"] - 24 * xf.sm(1.04, 1.2, t) * xf.sm(1.46, 1.34, t)
    lap(P, xf.sm(.1, .4, t) * xf.sm(1.75, 1.45, t), 26, 6)
    add("sweep", (P, t, lp), strike=1.1, sweep=[.98, 1.22], reach=3.43)

    # ---- ring: it lifts the stone with both hands and sets it down once. The valley is the bell
    def ring(T, up, hit, hz, out):
        P, t, lp = A.key(T, [
            (0, {"lance.pitch": 206}), (.22, {"h.y": -.12, "h.pitch": 12, "chest.pitch": 20, "lance.pitch": 192}),
            (up, {"h.y": -.012, "h.z": -.05, "h.pitch": -5, "spine.pitch": -8, "chest.pitch": -13, "neck.pitch": -4, "head.pitch": 2, "aB.shup": 22, "lance.pitch": 176}),
            (hit - .16, {"h.y": -.010, "h.z": -.06, "h.pitch": -7, "spine.pitch": -9, "chest.pitch": -16, "head.pitch": 4, "aB.shup": 25, "lance.pitch": 174}),
            (hit, {"h.y": -.27, "h.z": .0, "h.pitch": 26, "spine.pitch": 16, "chest.pitch": 18, "neck.pitch": 4, "head.pitch": -22, "aB.shup": 2, "lance.pitch": 180}),
            (hit + .08, {"h.y": -.285, "h.pitch": 28, "chest.pitch": 20}), (hit + .30, {"h.y": -.28, "h.pitch": 27, "h.z": .0, "spine.pitch": 16, "chest.pitch": 19, "head.pitch": -22, "head.roll": 7, "aB.shup": 2, "lance.pitch": 180}), (hit + .42, {"lance.pitch": 190})] + out, lag=.08, lance__w=1)
        a, b = hit + .34, T - .02
        ik = xf.sm(.05, .42, t) * (xf.sm(b, a, t) if out else 1)
        P["arm_r.ik"], P["arm_r.world"] = ik, np.ones(P.F)
        y = [.66, .68, 1.62, 1.66, LOW + .005, LOW + .005, .86, .90]
        P["hand_r.x"] = np.full(P.F, .05)
        P["hand_r.y"] = xf.pchip([0, .16, up, hit - .16, hit, a - .04, a + .10, T], y, t)
        P["hand_r.z"] = xf.pchip([0, up, hit - .16, hit, T], [.24, .30, .26, hz, hz - .04 * bool(out)], t)
        P["hand_r.pitch"], P["hand_r.yaw"], P["hand_r.turn"] = np.full(P.F, 76.0), np.full(P.F, 30.0), np.full(P.F, 40.0)
        P["arm_r.pout"] = np.full(P.F, 1.0)
        P["head.stab"] = np.zeros(P.F)
        steps(P, t, "l", fl, [(.12, .36, {"z": .10, "x": .13, "yaw": 20}, .06)] + ([(T - .36, T - .06, dict(fl), .05)] if out else []))
        steps(P, t, "r", fr, [(.34, .58, {"z": -.06, "x": .15, "yaw": 24}, .06)] + ([(T - .28, T - .02, dict(fr), .05)] if out else []))
        second_hand(rig, P, xf.sm(.20, .50, t) * (xf.sm(b - .04, a - .04, t) if out else 1), -.24)
        lap(P, .8 * xf.sm(hit - .10, hit, t) * (xf.sm(T, a, t) if out else 1), 14, 4)
        return P, t, lp
    back = {k: STANCE.get(k, 0) for k in ("h.y", "h.z", "h.pitch", "spine.pitch", "chest.pitch", "neck.pitch", "head.pitch", "head.roll")}
    c = add("ring", ring(2.0, .82, 1.30, .50, [(2.0, dict(back, **{"aB.shup": 0, "lance.pitch": 206}))]), strike=1.3, reach=1.44)

    # ---- the call: head thrown back, arms out, one long tone; every Still One in the valley hears it
    P, t, lp = A.key(2.4, [
        (0, {}), (.45, {"h.y": -.12, "h.pitch": 14, "spine.pitch": 17, "chest.pitch": 24, "neck.pitch": 12, "head.pitch": 18, "aL.swing": 34, "aL.abd": 4, "aL.elbow": 40, "aB.shup": 12, "head.roll": 0}),
        (.60, {"h.y": -.125, "chest.pitch": 25, "head.pitch": 19}),
        (.90, {"h.y": -.02, "h.z": .02, "h.pitch": -6, "spine.pitch": -10, "chest.pitch": -16, "neck.pitch": -18, "head.pitch": -34, "aL.swing": -6, "aL.abd": 62, "aL.elbow": 16, "aL.twist": 40, "aR.abd": 40, "aR.swing": 0, "aR.elbow": 26, "aB.shup": 6}),
        (1.90, {"h.y": -.03, "h.pitch": -6, "spine.pitch": -10, "chest.pitch": -14, "neck.pitch": -18, "head.pitch": -32, "aL.abd": 66, "aL.swing": -8, "aR.abd": 42}),
        (2.4, dict({k: STANCE.get(k, 0) for k in ("h.y", "h.z", "h.pitch", "spine.pitch", "chest.pitch", "neck.pitch", "head.pitch", "head.roll", "aL.swing", "aL.abd", "aL.elbow", "aL.twist", "aR.swing", "aR.abd", "aR.elbow")}, **{"aB.shup": 0}))], lag=.3, **CARRY_())
    shiver(P, t, .95, 1.88, {"head.yaw": 1.1, "chest.roll": .8, "arm_l.abd": 1.4}, hz=8)
    add("call", (P, t, lp), 1, 1 + .35 * xf.sm(.8, .95, t) * xf.sm(2.1, 1.85, t), blows=[.9, 1.9])

    # ---- cast: the free hand draws something up out of the snow and lets it go at you
    P, t, lp = A.key(1.4, [
        (0, {}), (.40, {"h.y": -.17, "h.yaw": 16, "h.pitch": 14, "spine.pitch": 14, "chest.pitch": 20, "chest.yaw": 24, "chest.roll": 6, "aL.swing": 2, "aL.abd": 30, "aL.elbow": 6, "aL.twist": 0, "aL.hdev": -10}),
        (.66, {"h.y": -.06, "h.yaw": 20, "h.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "chest.yaw": 30, "chest.roll": 0, "aL.swing": 84, "aL.abd": 52, "aL.elbow": 74, "aL.shup": 14, "aL.hdev": 30}),
        (.76, {"h.yaw": 20, "chest.yaw": 31, "aL.swing": 86, "aL.elbow": 78}),
        (.90, {"h.y": -.13, "h.z": .08, "h.yaw": -14, "h.pitch": 10, "spine.pitch": 8, "chest.pitch": 14, "chest.yaw": -26, "aL.swing": 104, "aL.abd": 2, "aL.elbow": 4, "aL.shup": 8, "aL.hdev": 62}),
        (1.08, {"h.y": -.135, "h.yaw": -16, "chest.yaw": -28, "aL.swing": 102, "aL.elbow": 3, "aL.hdev": 60}),
        (1.4, dict({k: STANCE.get(k, 0) for k in ("h.y", "h.z", "h.yaw", "h.pitch", "spine.pitch", "chest.pitch", "chest.yaw", "chest.roll", "aL.swing", "aL.abd", "aL.elbow", "aL.twist", "aL.shup")}, **{"aL.hdev": 0}))], lag=.10, **CARRY_())
    P["head.stab"], P["gaze.pitch"], P["gaze.roll"] = xf.sm(0, .2, t) * xf.sm(1.4, 1.15, t), np.full(P.F, 12.0), np.full(P.F, 7.0)
    steps(P, t, "l", fl, [(.10, .34, {"z": -.12, "x": .12, "yaw": 34}, .06), (.74, .90, {"z": .22, "x": .08, "yaw": 4}, .08), (1.10, 1.36, dict(fl), .05)])
    add("cast", (P, t, lp), release=.9)

    # ---- hurt: it gives way, and stops in the middle of falling
    hv = {"h.y": -.16, "h.z": -.14, "h.pitch": 12, "h.yaw": -12, "spine.pitch": 16, "chest.pitch": 22, "chest.yaw": -18, "chest.roll": 8, "neck.pitch": 8, "head.pitch": 14, "head.roll": -24, "aL.swing": 40, "aL.abd": 30, "aL.elbow": 46, "aR.swing": 6, "aR.abd": 30, "aR.elbow": 40}
    P, t, lp = A.key(1.0, [(0, {}), (.13, {"h.y": -.08, "h.z": -.12, "h.pitch": -10, "h.yaw": -12, "spine.pitch": -8, "chest.pitch": -14, "chest.yaw": -24, "chest.roll": 6, "neck.pitch": 6, "head.pitch": 10, "head.roll": -10, "aL.swing": 52, "aL.abd": 50, "aL.elbow": 30, "aR.abd": 36, "aB.shup": 10}),
                           (.32, hv), (.62, hv), (1.0, dict({k: STANCE.get(k, 0) for k in hv}, **{"aB.shup": 0}))], lag=.1, **CARRY_())
    steps(P, t, "r", fr, [(.06, .28, {"z": -.34, "x": .12, "yaw": 36}, .08), (.68, .94, dict(fr), .06)])
    add("stagger", (P, t, lp), 1, 1 - .8 * xf.sm(.05, .12, t) * xf.sm(.60, .45, t))

    # ---- it kneels: the stone goes back into the ground, one knee, then both hands, then the head
    KN = {"h.y": -.50, "h.z": -.10, "h.pitch": 22, "h.yaw": 0, "spine.pitch": 18, "chest.pitch": 20, "chest.yaw": 0, "chest.roll": 0, "neck.pitch": 16, "head.pitch": 34, "head.roll": 4, "head.yaw": 0, "aB.shup": 4, "lance.w": 0}
    kl, kr = {"z": .34, "x": .06, "yaw": 10, "pitch": 0}, {"z": -.52, "x": .04, "yaw": 6, "pitch": -62}
    lay = {"coat.set": 1, "coat.lap": 1, "coat.back": 30, "coat.back2": 18}
    P, t, lp = A.key(2.5, [
        (0, dict({}, **{"coat.set": 0})), (.55, {"h.y": -.10, "h.pitch": 12, "spine.pitch": 14, "chest.pitch": 18, "head.pitch": -4, "lance.pitch": 182, "aR.swing": 46, "aR.elbow": 22, "lance.w": 1}),
        (.80, {"h.y": -.14, "h.pitch": 14, "lance.pitch": 180, "lance.w": 1, "coat.set": .3}),
        (1.35, {"h.y": -.47, "h.z": -.08, "h.pitch": 20, "spine.pitch": 14, "chest.pitch": 14, "neck.pitch": 4, "head.pitch": -8, "lance.w": 0, "coat.set": 1}),
        (1.45, {"h.y": -.505, "h.z": -.10, "h.pitch": 23, "chest.pitch": 18}), (1.62, {"h.y": -.50, "h.pitch": 22, "chest.pitch": 17, "head.pitch": -8, "neck.pitch": 4})] + dead(1.75, 2.35, {"neck.pitch": 4, "head.pitch": -8, "head.roll": 7, "chest.pitch": 17, "spine.pitch": 14}, {k: KN[k] for k in ("neck.pitch", "head.pitch", "head.roll", "chest.pitch", "spine.pitch")}) + [(2.5, KN)], lag=0, lance__yaw=0, coat__lap=1, coat__back=30, coat__back2=18)
    steps(P, t, "l", fl, [(.10, .45, dict(kl), .08)])
    steps(P, t, "r", fr, [(.62, 1.20, dict(kr), .05)])
    on_stone(P, 1, y=.04, x=.115)
    P["arm_r.ik"], P["arm_l.ik"] = xf.sm(.30, .80, t), xf.sm(.70, 1.20, t)
    add("kneel", (P, t, lp), 1 - xf.sm(.40, .80, t), 1 - .99 * xf.sm(2.05, 2.35, t), ends="kneeling")
    P, t, lp = A.key(8.0, [(0, dict(KN, **lay)), (4.0, {"head.pitch": 35.2, "chest.pitch": 20.6}), (8.0, dict(KN, **lay))], True, 0)
    for k, q in (("l", kl), ("r", kr)):
        for n, v in q.items():
            P["foot_%s.%s" % (k, n)] = np.full(P.F, float(v))
    on_stone(P, 1, y=.04, x=.115)
    add("still", (P, t, lp), 0, TINY)
    # ---- and breaks: it strains, lifts its head once more, the eyes flare, and then there is nobody
    P, t, lp = A.key(2.0, [(0, dict(KN, **lay)), (.50, dict(KN, **{"chest.pitch": 22, "head.pitch": 36})),
                           (.95, {"h.y": -.47, "h.pitch": 10, "spine.pitch": 2, "chest.pitch": -6, "neck.pitch": -10, "head.pitch": -26, "aB.shup": 12}), (1.65, {"h.y": -.465, "h.pitch": 9, "spine.pitch": 1, "chest.pitch": -8, "neck.pitch": -11, "head.pitch": -28, "aB.shup": 13}), (2.0, {})], lag=0)
    for k, q in (("l", kl), ("r", kr)):
        for n, v in q.items():
            P["foot_%s.%s" % (k, n)] = np.full(P.F, float(v))
    on_stone(P, 1, y=.04, x=.115)
    P["arm_l.ik"], P["arm_r.ik"] = 1 - .0 * t, 1 - .0 * t
    shiver(P, t, .10, .95, {"chest.roll": 1.4, "head.yaw": 2.0, "spine.roll": 1.0}, hz=10)
    shiver(P, t, 1.25, 1.68, {"chest.roll": 1.0, "head.yaw": 1.6, "spine.roll": .8}, hz=13)
    add("shatter", (P, t, lp), 0, np.maximum(TINY, 1.3 * xf.sm(.90, 1.0, t) * (t < 1.69)), swap=1.7, starts="kneeling")
    return A, loose, held, look


def CARRY_():
    return {k.replace(".", "__"): v for k, v in CARRY.items()}


def finish(A, loose, held, look):
    C = A.C
    rig = A.rig
    loose.attach(C)
    Rs = rig.R["hand_socket_r"]
    G9 = 9.8 / K                                     # things fall as slowly as they look large
    for n, c in C.items():
        w = held[n]
        F = len(c["t"])
        s = np.repeat(np.maximum(look[n], TINY)[:, None], 3, 1)
        c["scale"]["eyes"] = s
        if w.max() > 0:
            X = c["X"]["hand_socket_r"] + (c["hips"] - c["X"]["hips"])
            Rh = c["G"]["hand_socket_r"] @ Rs
            # its foot may drag through the snow but not go into it: where the hand is too low the stone lies flatter
            floor = np.where((n == "ring") & (c["t"] > 1.2) & (c["t"] < 1.63), -.04, .03)
            a = Rh[:, :, 1]
            y = np.maximum(a[:, 1], np.clip((floor + .03 - X[:, 1]) / LOW, -1, 1))
            f = a * [1, 0, 1] + np.array([0, 0, -1e-3])
            b_ = xf.unit(f) * np.sqrt(1 - y ** 2)[:, None] + np.stack([0 * y, y, 0 * y], 1)
            Rh = xf.between(a, b_) @ Rh
            loose.put(c, "stone", xf.blend(np.broadcast_to(UPSIDE, Rh.shape), Rh, w) @ UPSIDE.T, SPOT * (1 - w)[:, None] + X * w[:, None])
        if c["note"].pop("far", False):
            c["scale"]["stone"] = np.full((F, 3), TINY)
            c["scale"]["antler_l"] = c["scale"]["antler_r"] = np.full((F, 3), 1.2)
        if c["note"].pop("floes", False):
            for i in range(FLOES):
                c["scale"]["floe_%d" % (i + 1)] = np.ones((F, 3))
    # the ice lets go from the front round to the back
    order = [0, 8, 1, 7, 2, 6, 3, 5, 4]
    for j, i in enumerate(order):
        b = "floe_%d" % (i + 1)
        a = 2 * math.pi * (i + .3) / FLOES
        loose.crack(C["stand_up"], b, 1.13 + .055 * j, (math.sin(a) * 1.05, .95 + .25 * (i % 3), math.cos(a) * 1.05), (170 * (-1) ** i, 60, 120), floor=.05, dt=1.15, g=G9)
        a2 = a + .4
        c = C["shatter"]                              # the same pieces fly when it breaks
        at = np.array([math.sin(a2) * .12, .30 + .10 * (i % 5), .05 + math.cos(a2) * .12])
        t = c["t"]
        u = np.maximum(t - 1.70, 0)
        p = at + np.array([math.sin(a2) * 1.7, .9 + .3 * (i % 3), math.cos(a2) * 1.7]) * u[:, None] + np.array([0, -.5 * G9, 0]) * (u ** 2)[:, None]
        p[:, 1] = np.maximum(p[:, 1], .05)
        loose.put(c, b, xf.ypr(200 * u + 40 * i, 260 * u, 90 * u), p)
        c["scale"][b] = np.repeat(np.where(t >= 1.699, 1.0, TINY)[:, None], 3, 1)
    c = C["shatter"]
    # the body is gone from 1.70 s: chunks take its place.
    gone = np.where(c["t"] >= 1.699, TINY, 1.0)
    c["scale"]["hips"] = np.repeat(gone[:, None], 3, 1)
    # ---- everything K times as large
    for c in C.values():
        c["hips"] = c["hips"] * K
        c["pos"] = {b: a * K for b, a in c["pos"].items()}


def enlarge(rig, S):
    S.v = [np.asarray(p, float) * K for p in S.v]
    for b in rig.J:
        rig.J[b] = np.asarray(rig.J[b], float) * K


def build(path):
    rig, S, parts = mesh()
    A, loose, held, look = animate(rig, S, parts)
    finish(A, loose, held, look)
    enlarge(rig, S)
    S.__class__ = Painted
    S.loose = {b for b in parts if b.startswith("floe")} | {"stone", "eyes"}
    C = {n: dict(t=c["t"], rot=c["rot"], pos=dict({"hips": c["hips"]}, **c["pos"]), scale=c["scale"], loop=c["loop"], note=c["note"]) for n, c in A.C.items()}
    top = max(p[1] for p in S.v)
    return pack(path, "first", S, rig, C, 9, dict(ao=True, dist=.50, rays=28, strength=.5, bias=.008, floor=.35), round(float(top), 3), {
        "order": "listen -> turn -> stand_up -> stand/walk and the blows -> kneel -> still -> shatter; each begins where the one before it ends",
        "stand": "not in the contract: the loop between blows",
        "loom": "not in the contract: the loop for the sightings from 150 m and more; no stone, eyes 2.6 and antlers 1.2 times as large. Not for close by",
        "stone": "its own bone: in the ground in listen, turn, kneel (end), still and shatter; in the right hand otherwise",
        "floe_*": "the ice round the hem: there in listen and turn, breaks off in stand_up from `breaks`, flies in shatter, otherwise scaled to nothing",
        "shatter": "from `swap` the body is scaled to nothing: put shards_first there at that moment"}, var=.06, top=.12)


def shards(path):
    from . import shards as sh
    rig, S, parts = mesh()
    sk, E, rg = sh.Skin(S, ("antler", "floe", "eyes", "stone", "scarf", "hair")), sh.edges(13, .04, .16), rnd(19)
    q = lambda x, y, z: O + np.array([x, y, z]) * H
    D = math.radians
    C = [sh.cap(sk, 1.52, 1.70, q(0, 1.24, .02), 6, E, rg, (0, .01), [sh.spike(q(s * .40, .50, .22), q(s * 1.45, 1.12, -.10), .034, sh.EAR) for s in (1, -1)])]
    for a0, a1 in ((-62, 62), (62, 180), (180, 298)):
        C.append(sh.wedge(sk, D(a0), D(a1), 1.12, 1.45, 2, 3, E, rg))
    for a0, a1 in ((-20, 100), (100, 220), (220, 340)):
        C.append(sh.wedge(sk, D(a0), D(a1), .64, 1.12, 2, 3, E, rg))
    for a0, a1 in ((-60, 60), (60, 180), (180, 300)):
        C.append(sh.wedge(sk, D(a0), D(a1), .06, .64, 2, 3, E, rg))
    for s in (1, -1):                                  # the crown in two halves
        m = Sculpt()
        p = lambda x, y, z: np.array([s * x, y, z])
        branch(m, [p(.055, 1.70, .06), p(.31, 1.865, -.05), p(.66, 1.985, -.03), p(.755, 2.13, .05)], [.032, .025, .015, .003], HORN, None, 4, tipcol=HORN_L)
        branch(m, [p(.31, 1.865, -.05), p(.33, 2.215, .03)], [.019, .003], HORN, None, 3, tipcol=HORN_L)
        branch(m, [p(.50, 1.92, -.05), p(.52, 2.19, -.14)], [.015, .002], HORN, None, 3, tipcol=HORN_L)
        for x, l in ((.24, .15), (.45, .20)):
            icicle(m, np.array([s * x, 1.83, -.03]), l, None)
        c = sh.Chunk()
        c.whole = True
        c.take(m)
        C.append(c)
    return sh.save(path, "shards_first", C, 8, K)
