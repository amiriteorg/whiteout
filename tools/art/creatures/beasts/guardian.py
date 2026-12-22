"""Stone Guardian: 4.5 m of a fallen sanctuary that got up again. Cornices for shoulders, column drums for arms, a keystone for a head,
held together by glacier light. As `rubble` it is a snowed-in heap."""
import bmesh
from .kit import *
from .kit import _face

ST, ST_L, ST_D, ST_W = lin("#A39CA8"), lin("#C4BCC2"), lin("#7C7689"), lin("#B5A69F")
RUNE, RUNE_D = lin("#A8FBF6"), lin("#6FE8EE")
MOSS = lin("#7F8D74")


def hull(S, P_, col, w, top=None, em=0.0):
    """Convex stone from its corner points."""
    bm = bmesh.new()
    for p in P_:
        bm.verts.new(tuple(p))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=.04, verts=bm.verts, edges=bm.edges)
    bm.normal_update()
    bm.verts.index_update()
    ctr = np.mean([v.co for v in bm.verts], 0)
    i0 = S.add_v([np.array(v.co) for v in bm.verts], w)
    for f in bm.faces:
        n = np.array(f.normal)
        q = [v.index for v in f.verts]
        if n @ (np.array(f.calc_center_median()) - ctr) < 0:
            q, n = q[::-1], -n
        c = col(n) if callable(col) else col
        if top is not None and n[1] > .72:
            c = top
        for k in range(1, len(q) - 1):
            S.add_f([i0 + q[0], i0 + q[k], i0 + q[k + 1]], c, 0, em)
    bm.free()


def stone(S, c, s, w, col, rg, M=None, cut=.16, taper=(1, 1), chips=5, top=None, jit=.03):
    """Hewn block: s full size, some corners knocked off. taper: top size relative to the bottom in x and z."""
    s, M = np.array(s, float) / 2, E3 if M is None else M
    P_ = []
    knocked = set(rg.choice(8, chips, False))
    for i in range(8):
        d = np.array([1 if i & 1 else -1, 1 if i & 2 else -1, 1 if i & 4 else -1], float)
        t = np.array([taper[0], 1, taper[1]]) if d[1] > 0 else np.ones(3)
        q = d * s * t * (1 + rg.uniform(-jit, jit, 3))
        if i in knocked:
            for a in range(3):
                e = np.zeros(3)
                e[a] = -d[a] * min(2 * s[a] * .8, s.mean() * 2 * cut * rg.uniform(.5, 1.7))
                P_.append(q + e)
        else:
            P_.append(q)
    hull(S, [np.array(c) + M @ q for q in P_], col, w, top)


def drum(S, a, b, r0, r1, w, col, n=8, rg=None, ph=0.0):
    """Piece of a fluted column from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    u = xf.unit(b - a)
    x = xf.unit(np.cross(u, [0, .1, 1.0]))
    z = np.cross(x, u)
    L = np.linalg.norm(b - a)
    rings = []
    for t, k in ((0, .90), (.06, 1.0), (.92, 1.0), (1, .88)):
        r = r0 + (r1 - r0) * t
        rings.append(np.array([a + u * L * t + (x * math.cos(q) + z * math.sin(q)) * r * k for q in (np.arange(n) + ph) * 2 * math.pi / n]))
    S.shell(rings, lambda i, j: (dk(col, .10) if j % 2 else col) if i == 1 else lt(col, .1), w, True, True)


def snow(S, c, s, w, rg, M=None):
    """Settled snow: a low, lopsided cushion."""
    s, M = np.array(s, float) / 2, E3 if M is None else M
    P_ = []
    for i in range(7):
        a = 2 * math.pi * i / 7 + rg.uniform(-.2, .2)
        P_.append([math.cos(a) * s[0] * rg.uniform(.9, 1.06), -s[1], math.sin(a) * s[2] * rg.uniform(.9, 1.06)])
        if i % 2:
            P_.append([math.cos(a) * s[0] * .62, s[1] * rg.uniform(.5, 1), math.sin(a) * s[2] * .62])
    hull(S, [np.array(c) + M @ np.array(q) for q in P_], SNOW, w)


def rune(S, pts, wd, w, n, em=.95, col=RUNE):
    """Lit groove along pts lying on a flat face with normal n."""
    n = xf.unit(np.array(n, float))
    p = [np.array(q, float) for q in pts]
    i0, v = S.mark(), []
    for i in range(len(p)):
        d = xf.unit(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)])
        s = np.cross(n, d) * wd / 2
        v += [p[i] - s, p[i] + s]
    S.add_v(v, w)
    for i in range(len(p) - 1):
        _face(S, i0, v, [((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2), col)], n, em)


def core(S, c, s, w, rg, M=None):
    """The light between two stones."""
    s, M = np.array(s, float) / 2, E3 if M is None else M
    P_ = [np.array(c) + M @ (np.array([math.cos(a) * s[0], y * s[1], math.sin(a) * s[2]])) for y in (-1, 1) for a in np.arange(6) * math.pi / 3 + (.5 if y > 0 else 0)]
    hull(S, P_, lambda n: mix(RUNE_D, RUNE, .5 + .5 * n[1] * n[2]), w, None, .95)


def build():
    B = [("root", None, (0, 0, 0)), ("hips", "root", (0, 1.86, 0)), ("chest", "hips", (0, 2.34, -.02)), ("neck", "chest", (0, 3.50, .18)), ("head", "neck", (0, 3.66, .30))]
    for k, s in (("l", 1), ("r", -1)):
        B += [("upper_leg_" + k, "hips", (s * .50, 1.74, 0)), ("lower_leg_" + k, "upper_leg_" + k, (s * .56, 1.06, .16)), ("foot_" + k, "lower_leg_" + k, (s * .58, .36, -.02)),
              ("shoulder_" + k, "chest", (s * .74, 3.30, -.04)), ("upper_arm_" + k, "shoulder_" + k, (s * 1.20, 3.22, -.02)), ("lower_arm_" + k, "upper_arm_" + k, (s * 1.44, 2.30, -.04)), ("hand_" + k, "lower_arm_" + k, (s * 1.50, 1.34, .12))]
    TOE = .56
    sk = Giant(B, TOE, sole=1.0)
    J = sk.J
    S = Sculpt()
    rg = rnd(44)
    wh, wc, wd = {"hips": 1.0}, {"chest": 1.0}, {"head": 1.0}
    # pelvis: a broken lintel
    stone(S, (0, 1.88, 0), (1.10, .46, .74), wh, ST_D, rg, None, .16, (1.08, 1.0))
    stone(S, (0, 1.62, .06), (.44, .40, .56), wh, ST_W, rg, None, .2, (1.2, 1.1))
    core(S, (0, 2.18, -.02), (.80, .34, .52), nw(("hips", .5), ("chest", .5)), rg)
    for s in (1, -1):
        stone(S, (s * .40, 2.24, .30), (.34, .26, .26), nw(("hips", .4), ("chest", .6)), ST, rg, xf.rz(s * 8), .2)
    stone(S, (0, 2.22, -.34), (.62, .30, .28), nw(("hips", .4), ("chest", .6)), ST_D, rg, None, .2)
    # chest: the sanctuary's door stone between two jambs
    stone(S, (0, 2.94, .26), (.92, 1.12, .50), wc, ST_L, rg, xf.rx(-4), .10, (1.10, 1.0), 4)
    for s in (1, -1):
        stone(S, (s * .72, 2.86, .12), (.46, 1.06, .74), wc, ST if s > 0 else ST_W, rg, xf.rz(-s * 7), .18, (1.12, 1.05))
        stone(S, (s * .46, 3.02, -.42), (.86, 1.00, .50), wc, ST_D if s > 0 else ST, rg, xf.rz(-s * 4) @ xf.rx(8), .18)
        core(S, (s * .49, 2.92, .10), (.10, .98, .70), wc, rg)
    core(S, (0, 3.00, -.36), (.14, .96, .62), wc, rg)
    core(S, (0, 2.94, -.02), (1.30, .90, .30), wc, rg)
    stone(S, (0, 3.52, -.16), (1.16, .34, .84), wc, ST_W, rg, xf.rx(10), .2, (.86, .8), top=None)
    # the seal on the door stone
    Rf = xf.rx(-4)
    f = lambda x, y: np.array([0, 2.94, .26]) + Rf @ np.array([x, y, .262])
    n = Rf @ np.array([0, 0, 1.0])
    arch = [(-.27, -.40), (-.27, .06)] + [(-.27 * math.cos(a), .06 + .30 * math.sin(a)) for a in np.linspace(0, math.pi, 7)[1:-1]] + [(.27, .06), (.27, -.40)]
    rune(S, [f(*q) for q in arch], .034, wc, n)
    rune(S, [f(0, -.42), f(0, .24)], .038, wc, n)
    for a, b in (((-.15, -.16), (0, .02)), ((.15, -.16), (0, .02)), ((-.15, .04), (0, .24)), ((.15, .04), (0, .24)), ((-.10, -.36), (0, -.24)), ((.10, -.36), (0, -.24))):
        rune(S, [f(*a), f(*b)], .030, wc, n)
    # neck and keystone head
    core(S, (0, 3.62, .20), (.40, .34, .36), nw(("neck", .6), ("chest", .4)), rg)
    h = J["head"]
    q = lambda x, y, z: h + [x, y, z]
    hull(S, [q(sx * a, y, z) for sx in (1, -1) for a, y, z in ((.24, -.10, .30), (.30, -.06, -.22), (.40, .46, .30), (.42, .50, -.30), (.34, .60, .26), (.34, .62, -.24), (.20, -.14, .18))], ST_L, wd)
    stone(S, q(0, .44, .34), (.86, .20, .22), wd, ST_W, rg, xf.rx(8), .16, (.94, .8), 3)                    # brow
    stone(S, q(0, .10, .36), (.20, .46, .16), wd, ST, rg, xf.rx(-6), .2, (1.0, 1.3), 2)                          # nose, like an old idol's
    stone(S, q(0, -.12, .26), (.42, .20, .26), wd, ST_D, rg, xf.rx(6), .25, (1.1, 1.0), 3)
    for s in (1, -1):
        stone(S, q(s * .42, .22, .04), (.16, .50, .40), wd, ST_D, rg, xf.rz(-s * 8), .25)                        # broken volutes at the temples
        e = [q(s * x, y, .318) for x, y in ((.11, .235), (.29, .285), (.28, .325), (.11, .315))]
        i = S.add_v(e, wd)
        _face(S, i, e, [((0, 1, 2, 3), RUNE)], np.array([0, 0, 1.0]), 1.0)
        rune(S, [q(s * .20, .22, .325), q(s * .215, .06, .322)], .022, wd, (0, 0, 1))
    snow(S, q(0, .68, -.02), (.86, .22, .66), wd, rg)
    # arms and legs
    for k, s in (("l", 1), ("r", -1)):
        sh, ua, la, hd, ul, ll, ft = ({n + "_" + k: 1.0} for n in ("shoulder", "upper_arm", "lower_arm", "hand", "upper_leg", "lower_leg", "foot"))
        m = lambda *p: np.array(p, float) * [s, 1, 1]
        # cornice
        big = 1.0 if s > 0 else .88
        stone(S, m(1.16, 3.50, -.04), (.92 * big, .30, 1.04 * big), sh, ST_L, rg, xf.rz(-s * 12), .16, (1.12, 1.10), 4)
        stone(S, m(1.12, 3.26, -.04), (.70 * big, .26, .80 * big), sh, ST, rg, xf.rz(-s * 12), .14, (1.10, 1.08), 3)
        if s > 0:
            stone(S, m(1.34, 3.74, -.16), (.44, .28, .50), sh, ST_W, rg, xf.rz(-20) @ xf.ry(24), .25)
        snow(S, m(1.12, 3.70, .02), (1.02 * big, .20, 1.10 * big), sh, rg, xf.rz(-s * 12))
        core(S, m(.92, 3.20, -.04), (.40, .34, .44), sh, rg, xf.rz(s * 60))
        core(S, m(1.22, 3.12, -.02), (.38, .30, .38), ua, rg)
        stone(S, m(1.32, 2.74, -.02), (.50, .72, .54), ua, ST_D if s > 0 else ST, rg, xf.rz(s * 12), .2, (1.08, 1.06))
        core(S, m(1.44, 2.32, -.04), (.34, .34, .36), nw(("upper_arm_" + k, .5), ("lower_arm_" + k, .5)), rg)
        a, b = J["lower_arm_" + k], J["hand_" + k]
        if s > 0:           # a whole column drum, the other side has only a cracked one
            drum(S, a + (b - a) * .10, a + (b - a) * .58, .33, .36, la, ST_L, 10)
            drum(S, a + (b - a) * .64, a + (b - a) * .98, .39, .42, la, ST_W, 10, ph=.3)
            core(S, a + (b - a) * .61, (.56, .10, .56), la, rg, xf.rx(-8))
        else:
            stone(S, a + (b - a) * .30, (.58, .50, .60), la, ST_W, rg, xf.rx(-8), .2, (.88, .9))
            stone(S, a + (b - a) * .78, (.70, .42, .72), la, ST, rg, xf.rx(-8) @ xf.ry(8), .18, (.92, .92))
            core(S, a + (b - a) * .55, (.50, .12, .50), la, rg, xf.rx(-8))
        core(S, b + [0, -.03, 0], (.40, .16, .40), hd, rg)
        snow(S, m(1.30, 3.09, -.02) + [0, .02, 0], (.44, .10, .46), ua, rg)
        for i in range(4):
            t = a + (b - a) * (.02 + .02 * i) + [.24 * math.sin(i * 1.7 + s), 0, .24 * math.cos(i * 1.7 + s)]
            stone(S, t, rg.uniform(.08, .15, 3), la, (ST, ST_D, ST_W)[i % 3], rg, xf.ry(i * 50) @ xf.rx(i * 40), .25, chips=1)
        stone(S, b + m(.02, -.26, .04), (.60, .40, .66), hd, ST, rg, None, .18, (.92, .94))
        for i in range(3):           # fingers folded into a fist
            stone(S, b + m(-.18 + .19 * i, -.46, .22), (.175, .34, .30), hd, ST_D if i % 2 else ST_W, rg, xf.rx(14), .2, chips=2)
        stone(S, b + m(-.32, -.32, .20), (.17, .36, .24), hd, ST_D, rg, xf.rz(s * 14), .22, chips=2)
        # legs
        core(S, m(.50, 1.62, .02), (.46, .30, .46), ul, rg)
        stone(S, m(.53, 1.40, .07), (.60, .58, .64), ul, ST if s > 0 else ST_D, rg, xf.rx(-12), .18, (1.10, 1.08))
        core(S, m(.56, 1.06, .14), (.38, .28, .40), nw(("upper_leg_" + k, .5), ("lower_leg_" + k, .5)), rg)
        stone(S, m(.56, 1.06, .42), (.36, .36, .18), nw(("upper_leg_" + k, .4), ("lower_leg_" + k, .6)), ST_L, rg, xf.rx(-8), .25, (.9, .9))
        stone(S, m(.57, .72, .08), (.62, .52, .66), ll, ST_W if s > 0 else ST, rg, xf.rx(12), .18, (.90, .92))
        core(S, m(.58, .42, 0), (.50, .14, .50), ll, rg)
        # foot: a plinth, flat below, its front edge is what it rolls over
        X0, Z0 = s * .58, -.02
        lo = [(-.38, 0, -.44), (.38, 0, -.44), (.40, 0, TOE), (-.40, 0, TOE)]
        up = [(-.34, .30, -.40), (.34, .30, -.40), (.32, .22, TOE - .10), (-.32, .22, TOE - .10), (-.30, .38, -.28), (.30, .38, -.28), (.28, .36, .20), (-.28, .36, .20)]
        hull(S, [np.array([X0 + x, y, Z0 + z]) for x, y, z in lo + up], ST_D, ft)
        for i in range(3):
            stone(S, (X0 + (-.25 + .25 * i), .15, Z0 + TOE - .16), (.22, .20, .22), ft, ST if i % 2 else ST_W, rg, None, .2, (.9, .8), 2)
    # veins of light over the door jambs, moss, snow on the back
    for s in (1, -1):
        rune(S, [np.array([s * x, y, z]) for x, y, z in ((.62, 3.24, .515), (.70, 3.02, .510), (.64, 2.86, .505), (.76, 2.62, .500))], .036, wc, (0, 0, 1), col=RUNE_D)
        rune(S, [np.array([s * x, y, z]) for x, y, z in ((.26, 3.36, -.755), (.38, 3.12, -.72), (.30, 2.92, -.695), (.46, 2.66, -.66))], .044, wc, (0, .1, -1), col=RUNE_D)
    snow(S, (0, 3.74, -.26), (1.16, .20, .74), wc, rg)
    snow(S, (-.46, 3.55, -.56), (.80, .18, .46), wc, rg)
    snow(S, (.52, 3.53, -.56), (.70, .16, .42), wc, rg)
    snow(S, (0, 2.13, -.34), (.66, .12, .30), wh, rg)
    for x, y, z, l, w in ((-1.50, 3.40, .30, .30, "shoulder_r"), (-1.42, 3.38, .44, .22, "shoulder_r"), (-1.26, 3.40, .47, .34, "shoulder_r"), (1.58, 3.38, .20, .36, "shoulder_l"), (1.55, 3.38, -.10, .24, "shoulder_l"), (1.40, 3.40, .47, .28, "shoulder_l"), (1.20, 3.44, .50, .20, "shoulder_l"), (-.34, 1.72, -.36, .26, "hips"), (-.20, 1.70, -.38, .36, "hips"), (.26, 1.72, -.36, .30, "hips"), (.38, 4.10, .42, .20, "head"), (-.34, 4.08, .44, .26, "head")):
        icicle(S, (x, y, z), l, {w: 1.0}, .045)
    for i in range(16):          # rubble still hanging in the light round the waist and the elbows
        a = i * 2.4
        r = rg.uniform(.50, .72)
        stone(S, (math.sin(a) * r * 1.1, rg.uniform(2.10, 2.42), math.cos(a) * r * .66), rg.uniform(.08, .17, 3), nw(("hips", .5), ("chest", .5)), (ST, ST_D, ST_W)[i % 3], rg, xf.ry(a * 40) @ xf.rx(i * 31), .25, chips=1)
    for c, r in (((.62, 3.44, .30), .15), ((-.86, 2.40, .30), .13), ((.30, 2.42, .46), .11), ((-.30, 1.70, .36), .12)):
        hull(S, [np.array(c) + rg.uniform(-1, 1, 3) * [r, r * .5, r * .5] for _ in range(9)], MOSS, wc if c[1] > 2 else wh)
    return sk, S, clips(sk), dict(walk=1.8)


# ------------------------------------------------------------------ motion
STAND = {"hips.y": -.07, "hips.yaw": -4, "chest.pitch": 7, "chest.yaw": 3, "neck.pitch": 2, "head.pitch": -4, "foot_l.z": .16, "foot_r.z": -.12, "foot_l.x": .06, "foot_r.x": .06, "lower_leg_l.out": .25, "lower_leg_r.out": .25,
         "upper_arm_l.pitch": -4, "upper_arm_r.pitch": 4, "upper_arm_l.roll": 5, "upper_arm_r.roll": -5, "lower_arm_l.pitch": -16, "lower_arm_r.pitch": -14, "hand_l.pitch": 4, "hand_r.pitch": 4}
# everything pulled down and in: knees up, back over them, arms fallen round the front, head sunk between the shoulders
RUBBLE = {"hips.y": -1.26, "hips.z": -.36, "hips.pitch": -8, "hips.yaw": 0, "chest.pitch": 60, "chest.yaw": 9, "chest.roll": 5, "chest.y": -.10, "chest.z": .02, "neck.pitch": 12, "head.pitch": 22, "head.yaw": -20, "head.roll": 14, "head.y": -.34, "head.z": -.10,
          "foot_l.z": .42, "foot_r.z": .26, "foot_l.x": .26, "foot_r.x": .34, "foot_l.yaw": 16, "foot_r.yaw": -22, "lower_leg_l.out": .95, "lower_leg_r.out": 1.1,
          "shoulder_l.y": -.10, "shoulder_r.y": -.16, "shoulder_l.x": -.10, "shoulder_r.x": .12, "shoulder_l.roll": -8, "shoulder_r.roll": 12,
          "upper_arm_l.pitch": -74, "upper_arm_l.roll": 24, "upper_arm_r.pitch": -58, "upper_arm_r.roll": -30, "upper_arm_l.y": -.06, "upper_arm_r.y": -.06, "lower_arm_l.pitch": -30, "lower_arm_l.roll": -46, "lower_arm_r.pitch": -48, "lower_arm_r.roll": 40, "hand_l.roll": -24, "hand_r.roll": 30, "hand_l.pitch": 20, "hand_r.pitch": 34}


def clips(sk):
    C = {}
    K = set(STAND) | set(RUBBLE)
    st, ru = ({k: d.get(k, 0) for k in K} for d in (STAND, RUBBLE))
    C["rubble"] = sk.clip(6.0, True, lambda p, C_: {"chest.pitch": .7 * C_(.1), "head.pitch": .5 * C_(.2), "shoulder_l.roll": .5 * C_(.15), "shoulder_r.roll": -.5 * C_(.18)}, base=ru)
    b0 = lambda p, C_: {"chest.pitch": 1.4 * C_(.1), "hips.y": .012 * C_(.05), "shoulder_l.roll": 1.2 * C_(.16), "shoulder_r.roll": -1.2 * C_(.18), "upper_arm_l.pitch": 1.2 * C_(.25), "upper_arm_r.pitch": 1.2 * C_(.28), "lower_arm_l.pitch": 1.5 * C_(.33), "lower_arm_r.pitch": 1.5 * C_(.36), "head.pitch": -1.2 * C_(.18)}
    C["stand"] = sk.clip(5.0, True, b0, [(0, {"head.yaw": 0, "neck.yaw": 0, "hips.x": 0}), (1.0, {"head.yaw": 0}), (1.9, {"head.yaw": 20, "neck.yaw": 6, "hips.x": .03}), (3.0, {"head.yaw": 20, "neck.yaw": 6}), (4.0, {"head.yaw": -8, "neck.yaw": -2, "hips.x": 0}), (5.0, {})], st)
    z = b0(np.zeros(1), lambda ph, h=1: np.cos(-2 * np.pi * h * ph))
    s0 = {k: st[k] + (float(np.atleast_1d(z[k])[0]) if k in z else 0) for k in K}
    z = {"chest.pitch": .7 * math.cos(-.2 * math.pi), "head.pitch": .5 * math.cos(-.4 * math.pi), "shoulder_l.roll": .5 * math.cos(-.3 * math.pi), "shoulder_r.roll": -.5 * math.cos(-.36 * math.pi)}
    r0 = {k: ru[k] + z.get(k, 0) for k in K}

    def part(names, d):
        return {k: v for k, v in d.items() if k.split(".")[0].rstrip("lr").rstrip("_") in names}
    arms, legs, trunk = ("shoulder", "upper_arm", "lower_arm", "hand"), ("foot", "lower_leg"), ("hips", "chest", "neck", "head")
    shiver = lambda t0, t1, T: (lambda p, C_: {k: a * np.sin(p * T * 2 * np.pi * 11 + ph) * xf.sm(t0, t0 + .15, p * T) * xf.sm(t1, t1 - .2, p * T) for k, a, ph in (("chest.roll", 1.0, 0), ("head.roll", 2.0, 1), ("shoulder_l.roll", 2.2, 2), ("shoulder_r.roll", 2.2, 3), ("lower_arm_l.roll", 1.6, 4), ("lower_arm_r.roll", 1.6, 5))})
    C["rise"] = sk.clip(3.0, False, shiver(.05, .75, 3.0), [
        (0, r0),
        (.55, dict(part(("head", "neck"), r0))),
        (.85, {"head.y": .02, "head.z": .02, "head.pitch": -22, "head.yaw": 0, "head.roll": 0, "neck.pitch": -14, "chest.pitch": 52, "shoulder_l.y": .02, "shoulder_r.y": .02, "shoulder_l.x": 0, "shoulder_r.x": 0, "hips.y": -1.22}),
        (1.15, dict(part(arms, r0), **{"shoulder_l.y": 0, "shoulder_r.y": 0, "shoulder_l.x": 0, "shoulder_r.x": 0, "upper_arm_l.y": 0, "upper_arm_r.y": 0, "upper_arm_l.pitch": -62, "upper_arm_r.pitch": -56, "upper_arm_l.roll": 16, "upper_arm_r.roll": -18, "lower_arm_l.pitch": -14, "lower_arm_r.pitch": -20, "lower_arm_l.roll": -14, "lower_arm_r.roll": 14, "hand_l.pitch": 10, "hand_r.pitch": 10}),),       # fists on the ground
        (1.30, {"hips.y": -1.20, "chest.pitch": 58, "foot_l.x": .26, "foot_r.x": .34, "foot_l.z": .42, "foot_r.z": .26, "head.pitch": -30, "chest.y": 0}),
        (1.75, {"hips.y": -.66, "hips.z": -.30, "hips.pitch": 14, "chest.pitch": 48, "chest.yaw": -4, "chest.roll": 0, "head.pitch": -26, "neck.pitch": -14, "upper_arm_l.pitch": -58, "upper_arm_r.pitch": -46, "foot_l.y": 0, "foot_r.y": 0}),
        (2.25, {"hips.y": -.10, "hips.z": .02, "hips.pitch": 4, "chest.pitch": 12, "chest.yaw": 6, "upper_arm_l.pitch": -14, "upper_arm_r.pitch": 4, "upper_arm_l.roll": 16, "upper_arm_r.roll": -16, "lower_arm_l.pitch": -34, "lower_arm_r.pitch": -30, "head.pitch": -8, "neck.pitch": -4, "lower_leg_l.out": .3, "lower_leg_r.out": .3}),
        (2.55, {"hips.y": -.01, "hips.pitch": 0, "chest.pitch": -5, "shoulder_l.roll": 7, "shoulder_r.roll": -7, "upper_arm_l.pitch": 6, "upper_arm_r.pitch": 10, "head.pitch": 2}),
        (3.0, s0)], r0)
    w = STAND
    base = {k: v for k, v in STAND.items() if not k.startswith("foot") and k not in ("hips.yaw", "chest.yaw")}
    base.update({"hips.y": -.17, "chest.pitch": 12, "head.pitch": -9})

    def wb(p, C_):
        return {"hips.y": .055 * C_(.30, 2) - .02 * C_(.05, 2), "hips.x": .11 * C_(.27), "hips.yaw": -7 * C_(.0), "hips.roll": 3.5 * C_(.22), "chest.yaw": 13 * C_(.03), "chest.roll": -5 * C_(.27), "chest.pitch": 2.5 * C_(.10, 2), "neck.yaw": -4 * C_(.06), "head.yaw": -2.5 * C_(.08), "head.pitch": 2.5 * C_(.18, 2), "head.roll": 2.5 * C_(.32),
                "shoulder_l.roll": -3 * C_(.10, 2), "shoulder_r.roll": 3 * C_(.10, 2), "upper_arm_l.pitch": 20 * C_(.04), "upper_arm_r.pitch": -20 * C_(.04), "lower_arm_l.pitch": -8 + 11 * C_(.13), "lower_arm_r.pitch": -8 - 11 * C_(.13), "hand_l.pitch": 7 * C_(.2), "hand_r.pitch": -7 * C_(.2)}
    C["walk"] = sk.gait(1.8, 38, .62, .26, wb, base, mid=.05, push=30, swing=14, strike=-10)
    BL = {"hips.y": -.30, "hips.z": -.10, "hips.yaw": 0, "hips.pitch": 6, "chest.pitch": 14, "chest.yaw": 0, "neck.pitch": 8, "head.pitch": -14, "foot_l.z": .46, "foot_r.z": -.34, "foot_l.x": .14, "foot_r.x": .16, "shoulder_l.roll": 10, "shoulder_r.roll": -10, "shoulder_l.yaw": -14, "shoulder_r.yaw": 14,
          "upper_arm_l.pitch": -66, "upper_arm_r.pitch": -60, "upper_arm_l.yaw": -26, "upper_arm_r.yaw": 26, "upper_arm_l.roll": -2, "upper_arm_r.roll": 2, "lower_arm_l.pitch": -70, "lower_arm_r.pitch": -74, "lower_arm_l.roll": -30, "lower_arm_r.roll": 30, "hand_l.pitch": 0, "hand_r.pitch": 0}
    mn = lambda k, d: d.get(k, s0.get(k, 0))
    C["block"] = sk.clip(1.4, False, None, [(0, {k: mn(k, s0) for k in set(s0) | set(BL)}), (.20, {"hips.y": -.14, "chest.pitch": 2, "chest.yaw": -8, "upper_arm_l.pitch": 14, "upper_arm_r.pitch": 12, "lower_arm_l.pitch": -44, "lower_arm_r.pitch": -40, "foot_l.y": .0, "foot_l.z": .16}), (.34, {"foot_l.y": .22, "foot_l.z": .34, "foot_l.pitch": -8}),
                                                (.50, dict(BL, **{"foot_l.y": 0, "foot_l.pitch": 0, "hips.y": -.38, "foot_r.y": 0, "foot_r.z": -.12, "foot_r.x": .06, "chest.pitch": 20})), (.75, dict(BL, **{"foot_r.z": -.12, "foot_r.x": .06})), (1.4, dict(BL, **{"foot_r.z": -.12, "foot_r.x": .06}))], s0)
    UPA = {"upper_arm_l.pitch": -158, "upper_arm_r.pitch": -158, "upper_arm_l.roll": -6, "upper_arm_r.roll": 6, "lower_arm_l.pitch": -44, "lower_arm_r.pitch": -44, "shoulder_l.roll": 22, "shoulder_r.roll": -22, "hand_l.pitch": -10, "hand_r.pitch": -10}
    DN = {"upper_arm_l.pitch": -82, "upper_arm_r.pitch": -82, "upper_arm_l.roll": -12, "upper_arm_r.roll": 12, "lower_arm_l.pitch": -10, "lower_arm_r.pitch": -10, "shoulder_l.roll": -4, "shoulder_r.roll": 4, "hand_l.pitch": 12, "hand_r.pitch": 12}
    C["slam"] = sk.clip(2.2, False, None, [(0, s0), (.26, {"hips.y": -.24, "chest.pitch": 16, "upper_arm_l.pitch": 10, "upper_arm_r.pitch": 14, "lower_arm_l.pitch": -34, "lower_arm_r.pitch": -34}), (.66, dict(UPA, **{"hips.y": -.005, "hips.z": -.10, "hips.pitch": -4, "chest.pitch": -17, "head.pitch": 4, "neck.pitch": 6, "hips.yaw": 0, "chest.yaw": 0})),
                                               (.82, dict(UPA, **{"chest.pitch": -20, "hips.z": -.12})), (.98, dict(DN, **{"hips.y": -.62, "hips.z": -.02, "hips.pitch": 30, "chest.pitch": 38, "head.pitch": -34, "neck.pitch": -16})), (1.08, {"hips.y": -.68, "chest.pitch": 42, "upper_arm_l.pitch": -84, "upper_arm_r.pitch": -84}), (1.22, {"hips.y": -.62, "chest.pitch": 38}), (1.48, {"hips.y": -.60, "hips.pitch": 28, "chest.pitch": 37, "upper_arm_l.pitch": -80, "upper_arm_r.pitch": -80}),
                                               (1.86, {"hips.y": -.16, "hips.pitch": 6, "chest.pitch": 14, "upper_arm_l.pitch": -18, "upper_arm_r.pitch": -12, "lower_arm_l.pitch": -26, "lower_arm_r.pitch": -26, "head.pitch": -10}), (2.2, s0)], s0)
    C["settle"] = sk.clip(2.8, False, shiver(1.9, 2.6, 2.8), [(0, s0), (.35, {"hips.y": -.03, "chest.pitch": 0, "head.pitch": 8, "neck.pitch": 8}), (1.0, {"hips.y": -.62, "hips.z": -.26, "hips.pitch": 10, "chest.pitch": 34, "upper_arm_l.pitch": -44, "upper_arm_r.pitch": -34, "lower_arm_l.pitch": -20, "lower_arm_r.pitch": -24, "head.pitch": 14}),
                                                                (1.55, {k: v for k, v in r0.items() if k.split(".")[0] in ("hips", "foot_l", "foot_r", "lower_leg_l", "lower_leg_r")}), (1.75, dict(part(("chest", "neck"), r0), **{"hips.y": r0["hips.y"] + .05, "chest.pitch": 64, "head.y": -.10})), (1.95, dict(part(arms, r0), **{"hips.y": r0["hips.y"] - .01})), (2.15, part(("head",), r0)), (2.25, {"head.pitch": 26}), (2.8, r0)], s0)
    return C


SPEC = dict(height=4.5, budget=5000, ao=.7, loops=["rubble", "stand", "walk"], notes="rise starts from rubble and ends in stand, settle the other way; block ends braced and holds its last frame; slam strikes the ground at 0.98 s about 1.9 m ahead")
