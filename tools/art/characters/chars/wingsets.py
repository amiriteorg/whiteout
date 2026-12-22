"""The six sets of wings after docs/concept/wings.jpg: birch and cloth, crystal, owl, raven, moth, aurora. All share the glider's bones and clips.

A wing is laid out flat, in metres from between the shoulder blades: u out along the span, v towards the leading edge, h above the upper side. That
plane is pitched by TILT, so whoever flies behind sees the upper side. Like the old glider everything is sculpted level (x left, y up, z forward) and
then pitched back by LEVEL, which is how far the chest leans forward in `hang`. The fists hold two grips on reins, at pose.BAR."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *
from .kit import HIDE, HIDE_D, STRAP, IRON, IRON_D, CREAM, CREAM_D
from .gear import BIRCH, BIRCH_D, BARKM, CORD, LEVEL
from .pose import BAR

TILT = 42.0
S_, C_ = math.sin(math.radians(TILT)), math.cos(math.radians(TILT))
W = np.array([[1.0, 0, 0], [0, S_, -C_], [0, C_, S_]])            # columns: span, chord (forward and up), and the way down through the wing
O = np.array([0, .06, -.10])
M = xf.rx(-LEVEL)
WB = [("root", None), ("frame", "root"), ("grip", "frame")] + [x for s in "lr" for x in (
    ("wing_%s_1" % s, "frame"), ("wing_%s_2" % s, "wing_%s_1" % s), ("wing_%s_3" % s, "wing_%s_2" % s),
    ("belly_%s_1" % s, "wing_%s_1" % s), ("belly_%s_2" % s, "wing_%s_2" % s), ("hem_%s_1" % s, "wing_%s_1" % s), ("hem_%s_2" % s, "wing_%s_2" % s), ("ribbon_%s" % s, "wing_%s_3" % s))]
FR = {"frame": 1.0}


def at(u, v, h=0.0):
    return O + W @ np.array([u, v, -h], float)


def lay(m, s0, down=False):
    """Turn the faces from s0 on so that they look up out of the wing, or down through it."""
    n = W[:, 2] * (1 if down else -1)
    for i in range(s0, len(m.f)):
        a, b, c, d = m.f[i]
        p = [m.v[k] for k in a]
        q = np.cross(p[1] - p[0], p[2] - p[0]) + (np.cross(p[2] - p[0], p[3] - p[0]) if len(p) > 3 else 0)
        if q @ n < 0:
            m.f[i] = (a[::-1], b[::-1], c[::-1], d)


def strip(m, line, half, ridge, col, w, cv=None):
    """A blade or a ribbon along `line` [(u, v, h)]: a ridge down the middle above, flat below. half: half widths, or (left, right) pairs; 0 at an end makes
    a point. col(i, side): side 0 left, 1 right, 2 below; or cv(i, k), a colour per corner, k -1 left, 0 ridge, 1 right, that runs from one to the next. w(t, u) gives the weights."""
    L = np.asarray(line, float)
    n = len(L)
    hw = [(q, q) if np.ndim(q) == 0 else q for q in half]
    rows = []
    for i in range(n):
        d = xf.unit((L[min(i + 1, n - 1)] - L[max(i - 1, 0)])[:2])
        sd = np.array([-d[1], d[0]])
        ww = w(i / (n - 1), L[i][0])
        c = m.add_v([at(L[i][0], L[i][1], L[i][2] + (ridge if hw[i][0] else 0))], ww)
        if hw[i][0] == 0:
            rows.append((c, c, c))
            continue
        a = m.add_v([at(*(L[i][:2] + sd * hw[i][0]), L[i][2]), at(*(L[i][:2] - sd * hw[i][1]), L[i][2])], ww)
        rows.append((a, c, a + 1))
    for i in range(n - 1):
        (a, c, b), (a2, c2, b2) = rows[i], rows[i + 1]
        s0 = len(m.f)
        for k, q, e in ((0, (a, a2, c2, c), (-1, -1, 0, 0)), (1, (c, c2, b2, b), (0, 0, 1, 1))):
            o = [j for j, x in enumerate(q) if x != q[j - 1]]
            if len(o) > 2:
                m.add_f([q[j] for j in o], col(i, k) if cv is None else [cv(i + (j in (1, 2)), e[j]) for j in o])
        lay(m, s0)
        s0 = len(m.f)
        q = (a, b, b2, a2)
        o = [j for j, x in enumerate(q) if x != q[j - 1]]
        m.add_f([q[j] for j in o], col(i, 2) if cv is None else [dk(cv(i + (j > 1), 0), .12) for j in o])
        lay(m, s0, True)


def panel(m, g, col, w, cv=None):
    """A sheet seen from both sides. g[i][j]: (u, v, h). col(i, j) per field, or cv(i, j) per corner, which runs smoothly over the fields where col is None."""
    R, K = len(g), len(g[0])
    ids = [[m.add_v([at(*g[i][j])], w(*g[i][j])) for j in range(K)] for i in range(R)]
    for down in (False, True):
        s0 = len(m.f)
        for i in range(R - 1):
            for j in range(K - 1):
                q = [ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]]
                o = [k for k, x in enumerate(q) if np.linalg.norm(m.v[x] - m.v[q[k - 1]]) > 1e-6]
                if len(o) > 2:
                    c = col(i, j)
                    c = [c] * len(o) if c is not None else [cv(i + (k in (1, 2)), j + (k > 1)) for k in o]
                    m.add_f([q[k] for k in o], [dk(x, .10) for x in c] if down else c)
        lay(m, s0, down)


def glow(m, f0, e):
    for i in range(f0, len(m.f)):
        a, b, _, d = m.f[i]
        m.f[i] = (a, b, [e if np.isscalar(e) else e(i - f0)] * len(a), d)


def skeleton(E, R, belly=((.26, -.10), (.66, .02)), hem=((.20, -.36), (.64, -.34)), rib=(1.6, .2)):
    J = {"root": (0, 0, 0), "frame": (0, 0, 0), "grip": M.T @ (BAR * [0, 1, 1])}
    for b, p in (("wing_l_1", (.09, .02)), ("wing_l_2", E), ("wing_l_3", R), ("belly_l_1", belly[0]), ("belly_l_2", belly[1]), ("hem_l_1", hem[0]), ("hem_l_2", hem[1]), ("ribbon_l", rib)):
        J[b] = at(*p)
        J[b.replace("_l", "_r")] = J[b] * [-1, 1, 1]
    return Skel(WB, {b: M @ np.asarray(p, float) for b, p in J.items()}, {b: (M if b in ("frame", "grip") else M @ W) for b, _ in WB if b != "root"})


def arm_ws(E, R, soft=.12):
    """Weights by how far out along the arm a thing grows."""
    def f(u):
        a, b = float(xf.sm(E[0] - soft, E[0] + soft, u)), float(xf.sm(R[0] - soft, R[0] + soft, u))
        return nw(("wing_l_1", 1 - a), ("wing_l_2", a * (1 - b)), ("wing_l_3", a * b))
    return f


def motion(sk, fold, lift=1.0, soft=1.0, rib=1.0):
    """fold, unfold, glide and flap. Per side: c1..3 turn the parts of the wing in its own plane (closing the fan), d1..3 raise them, tw tips the leading
    edge down, s* shrink the closed wing; hem, belly and rib move what is loose. fold: the closed state. lift: how hard it beats, soft: how loose it is."""
    D0 = dict(c1=0, c2=0, c3=0, d1=0, d2=0, d3=0, tw=0, sx=1, sy=1, sz=1, pit=0, y=0, z=0, hem=0, belly=0, rib=0, g=1)
    shut = dict(D0, **dict(g=.02), **fold)
    loose = [(b, k) for b in ("belly", "hem") for k in (1, 2)]

    def clip(T, keys, a, b, loop=False):
        F = int(round(T * 30)) + 1
        t = np.linspace(0, T, F)
        last, full = dict(D0), []
        for k, v in keys:
            last = dict(last, **v)
            full.append((k, last))
        g = {n: xf.pchip([k for k, _ in full], [v[n] for _, v in full], t, loop) for n in D0}
        ease = np.ones(F) if loop else np.sin(np.pi * t / T)
        w = 2 * math.pi / T
        r = {"root": np.broadcast_to(np.eye(3), (F, 3, 3)), "grip": np.broadcast_to(np.eye(3), (F, 3, 3)), "frame": xf.rx(g["pit"])}
        gp = sk.local_rest("grip")[1]         # let go of, the reins are drawn in between the shoulders
        gk = xf.sm(0, 1, g["g"])[:, None]
        beat = lambda f: (f(t) - f(0.0)) * ease         # what is loose starts and ends where it lies, so the clips meet
        pos = {"frame": np.stack([0 * t, g["y"], g["z"]], -1), "grip": gp * gk + sk.local_rest("wing_l_1")[1] * [0, 1, 1] * (1 - gk)}
        sc = {"grip": np.stack([g["g"]] * 3, -1)}
        for s, k in ((1, "l"), (-1, "r")):
            q = .7 if s < 0 else 0
            r["wing_%s_1" % k] = W @ (xf.ry(s * g["d1"]) @ xf.rz(s * g["c1"]) @ xf.rx(g["tw"])) @ W.T
            for i in (2, 3):
                r["wing_%s_%d" % (k, i)] = xf.ry(s * g["d%d" % i]) @ xf.rz(s * g["c%d" % i])
            sc["wing_%s_1" % k] = np.stack([g["sx"], g["sy"], g["sz"]], -1)
            for i in (1, 2):
                wave = a * soft * beat(lambda t: np.sin(4 * w * t + 1.9 * i + q) + .5 * np.sin(9 * w * t + 2.6 * i + 2 * q))
                r["hem_%s_%d" % (k, i)] = xf.rx(-g["hem"] * soft + wave)
                b_ = "belly_%s_%d" % (k, i)
                r[b_] = np.broadcast_to(np.eye(3), (F, 3, 3))
                pos[b_] = sk.local_rest(b_)[1] + np.stack([0 * t, 0 * t, -g["belly"] * soft + .0012 * wave], -1)
            r["ribbon_%s" % k] = xf.ry(s * (g["rib"] * rib + b * rib * beat(lambda t: np.sin(5 * w * t + q) + .4 * np.sin(11 * w * t + q)))) @ xf.rx(.5 * b * rib * beat(lambda t: np.sin(7 * w * t + 1 + q)))
        return dict(t=t, rot=r, pos=pos, scale=sc, loop=loop)
    mid = lambda k, **e: dict({n: D0[n] + (shut[n] - D0[n]) * k for n in D0}, **e)
    op = dict(D0)
    L = lift
    return {
        # shut from the tips inwards, and pressed against the back a frame late
        "fold": clip(.3, [(0, op), (.08, mid(.30, c3=shut["c3"] * .55, d1=5, d2=4, d3=6, hem=6, g=.5)), (.19, mid(.80, c3=shut["c3"], g=.05, hem=-6)), (.3, shut)], 2, 4),
        # thrown open: the arms first, the tips whip after and give once
        "unfold": clip(.3, [(0, shut), (.07, mid(.72, c1=shut["c1"] * .5, d1=6, d3=-10, g=.1)), (.16, mid(.10, sx=.96, c3=shut["c3"] * .28, d1=9 * L, d2=-6 * L, d3=-14 * L, hem=12, belly=.02, g=.9)),
                            (.23, dict(op, c3=3, d1=-5 * L, d2=5 * L, d3=9 * L, hem=-8, belly=-.02, rib=-12)), (.3, op)], 4, 9),
        "glide": clip(2.4, [(0, op), (.6, dict(d1=1.4, d2=1.4, d3=2.4, c3=.8, tw=-.8, hem=-1.5, belly=.010)), (1.2, dict(d1=.4, d2=1.0, d3=1.6, c3=0, tw=0, hem=1, belly=-.004)), (1.8, dict(d1=-1.2, d2=-1.0, d3=-1.6, c3=-.8, tw=.8, hem=1.8, belly=-.010)), (2.4, op)], 1.8, 7, True),
        # up on bent wings, then the beat: root first, the tips lag and then snap through
        "flap": clip(.5, [(0, op), (.10, dict(d1=17 * L, d2=-3 * L, d3=-12 * L, c2=-3, c3=-9, tw=-5, hem=9, belly=-.025, rib=-14)), (.17, dict(d1=6 * L, d2=8 * L, d3=8 * L, c2=0, c3=-2, tw=5, hem=-4)),
                          (.26, dict(d1=-21 * L, d2=-8 * L, d3=11 * L, c2=2, c3=4, tw=7, hem=-13, belly=.030, rib=20)), (.36, dict(d1=-12 * L, d2=-6 * L, d3=-10 * L, c2=0, c3=0, tw=0, hem=2, belly=.006, rib=4)), (.5, op)], 3, 8)}


def mirrored(m):
    S = Sculpt()
    S.add(m)
    o = Sculpt()
    o.merge(m, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("_l", "_r"): v for b, v in w.items()} for w in o.w]
    S.merge(o)
    return S


def reins(m, E, lead, col=HIDE):
    """What the left hand holds: a short grip at pose.BAR and the two cords from it to the leading edge."""
    c = M.T @ BAR
    G = {"grip": 1.0}
    m.pole([c - [.058, .004, 0], c - [.040, 0, 0], c + [.040, 0, 0], c + [.058, -.004, 0]], [.014, .019, .019, .014], col, 6, G)
    for x, (u, v) in ((-.052, (.16, .08)), (.052, E)):
        m.pole([c + [x, 0, 0], at(u, v, 0)], [.0045, .0035], CORD, 3, [G, lead(u)])


def yoke(S, metal, stone, plate, em=.4, r=1.0, y=.0):
    """The harness between the wings: two plates over the shoulder blades and the diamond."""
    f = W.copy()
    p = lambda u, v, h: at(u, v + y, h)
    for s in (1, -1):
        q = lambda u, v, h: p(u, v, h) * [s, 1, 1]
        S.pole([q(.0, -.035, .020), q(.06, .005, .030), q(.13, .045, .022)], [.020, .026, .016], metal, 5, FR, flat=.6, up=tuple(W[:, 2]))
        S.pole([q(.0, .035, .018), q(.05, .040, .030), q(.115, .075, .020)], [.014, .018, .010], plate, 5, FR, flat=.6, up=tuple(W[:, 2]))
    d = lambda k, h: np.array([p(0, .085 * k, h), p(.058 * k, 0, h), p(0, -.105 * k, h), p(-.058 * k, 0, h)])
    s0, f0 = S.mark(), len(S.f)
    S.shell([d(1.0 * r, .010), d(1.12 * r, .030), d(.74 * r, .046)], metal, FR, True, True)
    S._outward(s0)
    s0, f0 = S.mark(), len(S.f)
    S.shell([d(.70 * r, .040), d(.62 * r, .050), d(.10 * r, .066)], lambda i, j: lt(stone, .25) if j % 2 else stone, FR, True, True)
    S._outward(s0)
    glow(S, f0, em)


# ------------------------------------------------------------------ feathers
SH, EL, WR, TP = (.09, .02), (.42, .27), (.92, .40), (1.20, .38)
FOLD = dict(c1=-38, c2=8, c3=-52, sx=.30, sy=1.12, sz=.55, d1=22, pit=-24, y=-.02, z=-.07)


def feather(m, u, v, ang, L, wd, h, w, col, prof=((0, .22), (.22, .46), (.70, .50), (1, 0)), ridge=.008, bend=0.0, drop=.03, skew=1.0):
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    n = np.array([-d[1], d[0]])
    pts = [tuple(np.array([u, v]) + d * L * t + n * bend * L * t * t) + (h - drop * L * t * t,) for t, _ in prof]
    strip(m, pts, [(k * wd * skew, k * wd / skew) if k else 0 for _, k in prof], ridge, col, w)


def plumage(m, col, spec):
    """Three layers: flight feathers, coverts, small coverts. col(layer, k, i, side)."""
    ws = arm_ws(EL, WR)
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    P = spec
    rg = rnd(P.get("seed", 3))

    def grow(layer, n, a, b, ang, L, wd, h, loose, prof):
        for k in range(n):
            t = k / max(n - 1, 1)
            u, v = lerp(a, b, t)
            g = ang[0] + (ang[1] - ang[0]) * t ** P.get("fan", 1.0)
            l = np.interp(t, np.linspace(0, 1, len(L)), L) * rg.uniform(1 - P["ragged"], 1 + P["ragged"] * .4)
            base = ws(u)

            def w(s, _u, base=base):
                q = loose * float(xf.sm(.25, 1.0, s))
                r = dict(base)
                if q and layer == 0:
                    a1, a2 = base.get("wing_l_1", 0), base.get("wing_l_2", 0)
                    r = nw(*[(b_, x * (1 - q) if b_ != "wing_l_3" else x) for b_, x in base.items()], ("hem_l_1", a1 * q), ("hem_l_2", a2 * q))
                elif q:
                    a1, a2 = base.get("wing_l_1", 0), base.get("wing_l_2", 0)
                    r = nw(*[(b_, x * (1 - q) if b_ != "wing_l_3" else x) for b_, x in base.items()], ("belly_l_1", a1 * q), ("belly_l_2", a2 * q))
                return r
            feather(m, u, v, g + rg.uniform(-1.5, 1.5), l, wd, h + .0035 * k, w, lambda i, s, k=k: col(layer, k, i, s), prof, bend=P.get("bend", -.05), skew=P.get("skew", 1.0), ridge=P.get("ridge", .008))
    f, c, e = P["prof"]
    k = P.get("size", 1.0)
    grow(0, P["n"][0], TP, WR, (8, -46), [.92 * k, 1.0 * k, .98 * k, .92 * k], .175, 0, .0, f)
    grow(0, P["n"][1], lerp(WR, EL, .10), EL, (-54, -80), [.88 * k, .80 * k, .70 * k], .165, .004, .7, f)
    grow(0, P["n"][2], lerp(EL, SH, .22), lerp(SH, EL, .10), (-85, -97), [.64 * k, .50 * k], .155, .008, .7, f)
    grow(1, P["n"][3], TP, WR, (0, -48), [.50 * k, .54 * k], .150, .030, .0, c)
    grow(1, P["n"][4], lerp(WR, EL, .06), lerp(SH, EL, .15), (-56, -94), [.50 * k, .46 * k, .34 * k], .150, .034, .5, c)
    grow(2, P["n"][5], lerp(WR, TP, .8), lerp(SH, EL, .10), (-22, -88), [.24 * k, .27 * k, .22 * k], .130, .056, .4, e)
    return ws


def feathered(name):
    m = Sculpt()
    rg = rnd(41)
    if name == "wings_crystal":
        ice = [lin("#5B96AC"), lin("#78B1C0"), lin("#3F7394"), lin("#4F87A6"), lin("#8DB9C6")]
        BL = lambda: rg.randint(0, 5)
        tab = rg.randint(0, 5, (3, 20, 6, 3))
        col = lambda L, k, i, s: (lt(ice[tab[L, k, i, s]], .10 * L) if s < 2 else dk(ice[tab[L, k, i, 2]], .12))
        spec = dict(n=(6, 6, 4, 5, 8, 9), ragged=.10, bend=.0, ridge=.020, skew=1.22, fan=.95, prof=(((0, .16), (.30, .46), (.66, .52), (1, 0)), ((0, .2), (.45, .52), (1, 0)), ((0, .25), (.5, .5), (1, 0))))
        metal, plate = lin("#9AA1AC"), lin("#6E7684")
        ws = plumage(m, col, spec)
        glow(m, 0, lambda i: .04 + .10 * ((i * 7) % 5 == 0))
        bone = [SH, (.24, .17), EL, (.68, .36), WR, (1.08, .41), (1.24, .39)]
        m.pole([at(u, v + .015, .045) for u, v in bone], [.030, .034, .030, .028, .026, .020, .006], metal, 5, [ws(u) for u, _ in bone])
        for (u, v), l in (((.24, .17), .13), (EL, .15), ((.68, .36), .14), (WR, .15), ((1.08, .41), .12)):       # plates like thorns over the joints
            strip(m, [(u - .05, v + .045, .070), (u + l * .3, v + .040, .082), (u + l, v + .078, .070)], [0, .030, 0], .012, lambda i, s: plate if s else lt(metal, .15), lambda t, u_, u=u: ws(u))
    elif name == "wings_owl":
        A, B, D, E_ = lin("#C6BAA8"), lin("#B4A797"), lin("#6E6460"), lin("#A99C90")
        f5 = ((0, .24), (.30, .48), (.52, .52), (.66, .52), (.82, .46), (.94, .28), (1, 0))

        def col(L, k, i, s):
            c = (A if (k + s) % 2 else B) if L else (B if (k + s) % 2 else E_)
            if L == 0 and k >= 0 and i in (2, 4):
                c = D if s < 2 else mix(D, B, .4)
            elif L == 1 and i == 2:
                c = mix(D, B, .25) if (k + s) % 3 else c
            elif L == 2 and i == 1 and s < 2:
                c = D if k % 2 else c
            return c if s < 2 else dk(c, .12)
        spec = dict(n=(6, 5, 3, 4, 6, 9), ragged=.04, bend=-.05, fan=1.0, prof=(f5[:1] + f5[1:2] + ((.55, .52), (.68, .52), (.84, .44), (1, 0)), ((0, .26), (.35, .52), (.74, .50), (1, 0)), ((0, .34), (.45, .56), (1, 0))))
        metal, plate = lin("#7C6A5C"), HIDE
        ws = plumage(m, col, spec)
        bone = [SH, (.26, .17), EL, (.68, .36), WR, TP]
        m.pole([at(u, v + .010, .040) for u, v in bone], [.034, .044, .044, .040, .036, .012], A, 5, [ws(u) for u, _ in bone])
        for j, (u, v, l) in enumerate(((.10, -.02, .22), (.16, .02, .26))):                              # two loose feathers on rust cords from the harness
            m.pole([at(u, v, .075), at(u + .01, v - .10, .085)], [.004, .004], lin("#8E4530"), 3, {"wing_l_1": 1.0})
            feather(m, u + .01, v - .09, -92 + 6 * j, l, .075, .085, lambda t, u_: {"wing_l_1": .4, "hem_l_1": .6}, lambda i, s: lin("#A5583A") if i == 0 else (A if s else B), ((0, .3), (.4, .5), (1, 0)))
    else:
        A, B, D = lin("#232836"), lin("#2F3546"), lin("#191C27")
        col = lambda L, k, i, s: ((B if (k * 2 + i + s) % 3 == 0 else A) if L else (A if (k + s) % 2 else D)) if s < 2 else D
        spec = dict(n=(8, 7, 4, 6, 8, 10), ragged=.05, bend=-.07, fan=1.05, size=1.03, prof=(((0, .22), (.30, .48), (.74, .46), (1, 0)), ((0, .24), (.40, .52), (1, 0)), ((0, .3), (.45, .54), (1, 0))))
        metal, plate = lin("#7A4E37"), HIDE_D
        ws = plumage(m, col, spec)
        bone = [SH, (.26, .17), EL, (.68, .36), WR, TP]
        m.pole([at(u, v + .010, .042) for u, v in bone], [.032, .040, .040, .036, .032, .010], A, 6, [ws(u) for u, _ in bone])
        for a, b in (((.10, .05), (.27, .21)), ((.27, .21), (.44, .31))):                                # copper edge, broken at the elbow
            strip(m, [(*a, .085), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .02, .095), (*b, .085), (b[0] + .09, b[1] + .055, .075)], [.010, .026, .020, 0], .010, lambda i, s: metal if s else lt(metal, .2), lambda t, u_: ws(u_))
    reins(m, EL, ws)
    S = mirrored(m)
    if name == "wings_owl":                 # down where the wings meet
        A = lin("#CFC5B6")
        for r, (n, l, h) in enumerate(((3, .40, .012), (6, .17, .030), (5, .12, .050))):
            for k in range(n):
                a = -90 + (k - (n - 1) / 2) * (150 / n)
                feather(S, .070 * math.sin(math.radians(a + 90)), .055 - .02 * r + .02 * abs(k - (n - 1) / 2) / n, a, l, .070, h + .002 * k, lambda t, u: FR, lambda i, s: A if (k + s) % 2 else dk(A, .10), ((0, .4), (.5, .5), (1, 0)), ridge=.012, drop=-.1)
        yoke(S, plate, lin("#C98B4A"), metal, .15, .55, .07)
    else:
        yoke(S, metal, lin("#58B4CC"), plate, .55)
    sk = skeleton(EL, WR, rib=(1.5, .38))
    return sk, S, motion(sk, FOLD, soft=.5 if name == "wings_crystal" else 1.0)


# ------------------------------------------------------------------ moth
def moth():
    m = Sculpt()
    E, R = (.55, .30), (1.08, .46)
    ws = arm_ws(E, R, .22)
    LIL, LIL_D, PALE_ = lin("#8E97B8"), lin("#7682A8"), lin("#AEB4C8")
    EDGE, BAND, VEIN = lin("#C9B79C"), lin("#69708A"), lin("#C8C2BA")
    camber = lambda u, v: .030 * math.sin(min(u / 1.9, 1) * math.pi)

    def wing(lead, trail, ns, nv, h, w, colour, cv):
        x = np.linspace(0, 1, len(lead))
        g = []
        for i in range(ns + 1):
            s = i / ns
            a = np.array([np.interp(s, x, [p[k] for p in lead]) for k in (0, 1)])
            b = np.array([np.interp(s, x, [p[k] for p in trail]) for k in (0, 1)])
            g.append([])
            for j in range(nv + 1):
                t = (j / nv) ** .9
                q = a + (b - a) * t
                if j == nv and 0 < i < ns:                    # a scalloped edge
                    q = q + xf.unit(b - a) * (.026 if i % 2 else -.012)
                g[-1].append((q[0], q[1], h + camber(*q) + .014 * ((i + j) % 2)))
        panel(m, g, colour, lambda u, v, _h: w(u, v), cv)
    lead = [(.10, .04), (.36, .24), (.68, .41), (1.02, .53), (1.36, .59), (1.68, .57), (1.92, .47), (2.06, .27)]
    trail = [(.13, -.06), (.36, -.12), (.62, -.25), (.90, -.36), (1.18, -.41), (1.48, -.34), (1.76, -.12), (2.03, .20)]
    up = lambda i, j: EDGE if j == 5 or i == 9 else (BAND if (j == 4 and i > 1) or i == 8 else None)
    run = lambda ns, nv: (lambda i, j: mix(mix(PALE_, LIL, min(i / ns * 2.2, 1)), LIL_D, float(xf.sm(.35, 1.0, max(i / ns, j / nv)))))
    wing(lead, trail, 10, 6, .020, lambda u, v: ws(u), up, run(8, 4))
    low_w = lambda u, v: nw(("wing_l_1", 1 - .8 * float(xf.sm(-.16, -.62, v))), ("hem_l_1", .8 * float(xf.sm(-.16, -.62, v))))
    lead2 = [(.10, .00), (.38, -.14), (.64, -.30), (.84, -.50), (.90, -.70), (.80, -.88)]
    trail2 = [(.10, -.06), (.17, -.28), (.27, -.52), (.40, -.74), (.55, -.90), (.70, -.98)]
    wing(lead2, trail2, 7, 4, -.012, low_w, lambda i, j: EDGE if i == 6 else (BAND if i == 5 or (j == 3 and i > 2) else None), run(5, 3))
    strip(m, [(.74, -.88, .0), (.70, -1.04, .004), (.60, -1.20, .0)], [.055, .034, 0], .008, lambda i, s: BAND if i else EDGE, lambda t, u: {"hem_l_1": 1.0})      # its tail
    # eyes: a pale ring round a lilac middle, above and below
    for (u, v), r, w, h in (((1.24, .17), .125, lambda u, v: ws(u), .075), ((.56, -.55), .085, low_w, .035)):
        for sg in (1, -1):
            s0, n = len(m.f), 10
            q = lambda k, x: at(u + math.cos(k * 2 * math.pi / n) * r * x, v + math.sin(k * 2 * math.pi / n) * r * x * 1.1, h if sg > 0 else h - .085)
            ids = [m.add_v([q(k, x)], w(u, v)) for x in (1.0, .62, .34) for k in range(n)]
            for k in range(n):
                k2 = (k + 1) % n
                m.add_f([ids[k], ids[k2], ids[n + k2], ids[n + k]], VEIN)
            m.add_f([ids[n + k] for k in range(n)], lt(LIL, .06))
            lay(m, s0, sg < 0)
    for (a, b, w, h) in [((.16, .02), p, lambda u, v: ws(u), .066) for p in ((1.86, .30), (1.55, -.16), (1.14, -.28), (.72, -.20))] + [((.14, -.05), p, low_w, .030) for p in ((.76, -.60), (.52, -.76))]:
        L = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + .05 * math.sin(math.pi * t), h) for t in (0, .35, .7, 1)]
        strip(m, L, [.010, .008, .006, 0], .002, lambda i, s: VEIN, lambda t, u, a=a, b=b, w=w: w(u, a[1] + (b[1] - a[1]) * t))
    edge = lead[:7]
    m.pole([at(u, v + .004, .030 + camber(u, v)) for u, v in edge], [.028, .026, .023, .020, .016, .012, .006], lin("#8A6A47"), 5, [ws(u) for u, _ in edge])
    reins(m, (.44, .28), ws)
    S = mirrored(m)
    FURC = lin("#D0C4B2")
    for r, (n, l, h) in enumerate(((9, .17, .040), (8, .14, .062), (6, .11, .084))):      # the thick white ruff
        for k in range(n):
            a = -90 + (k - (n - 1) / 2) * (190 / n)
            feather(S, .085 * math.sin(math.radians(a + 90)), .070 - .02 * r, a, l, .085, h + .002 * k, lambda t, u: FR, lambda i, s, k=k: FURC if (k + s) % 2 else dk(FURC, .10), ((0, .4), (.5, .5), (1, 0)), ridge=.016, drop=-.12)
    yoke(S, lin("#8A6A47"), lin("#C98B4A"), lin("#A98458"), .2, .5, .075)
    sk = skeleton(E, R, hem=((.30, -.24), (.8, -.2)), rib=(1.7, .2))
    return sk, S, motion(sk, dict(FOLD, c1=-46, c2=-18, c3=-20, sx=.36, sy=.88), lift=1.15, soft=.8)


# ------------------------------------------------------------------ aurora
def aurora():
    m = Sculpt()
    E, R = (.50, .20), (1.04, .30)
    VI, BL, TE, GR = lin("#7E63B4"), lin("#5C84C4"), lin("#3E9FA6"), lin("#79CF8E")
    ramp = [VI, mix(VI, BL, .5), BL, TE, GR, TE, BL, mix(VI, BL, .3)]
    chains = [("wing_l_1", "wing_l_2", "wing_l_3", "ribbon_l"), ("wing_l_1", "wing_l_2", "wing_l_3", "ribbon_l"), ("wing_l_1", "wing_l_2", "belly_l_2", "hem_l_2"), ("wing_l_1", "belly_l_1", "hem_l_2", "hem_l_2"), ("wing_l_1", "belly_l_1", "hem_l_1", "hem_l_1")]
    R_ = [([(.09, .05), (.34, .14), (.70, .32), (1.10, .47), (1.50, .52), (1.82, .42), (2.03, .20), (2.10, -.06)], .115, .035, 5),
          ([(.09, .03), (.36, .08), (.74, .15), (1.14, .16), (1.52, .04), (1.86, -.05), (2.14, -.04), (2.38, .02)], .105, .010, 2),
          ([(.10, .01), (.36, .00), (.70, -.08), (1.04, -.16), (1.38, -.15), (1.66, -.22), (1.82, -.40), (1.84, -.62)], .110, .022, 0),
          ([(.10, -.01), (.28, -.10), (.52, -.26), (.80, -.38), (1.06, -.42), (1.24, -.54), (1.28, -.74), (1.18, -.92)], .092, .002, 4),
          ([(.10, -.03), (.18, -.18), (.30, -.38), (.46, -.56), (.66, -.68), (.80, -.84), (.80, -1.02), (.68, -1.16)], .080, .016, 1)]
    for k, (pts, wd, h, o) in enumerate(R_):
        P_ = np.array(pts)
        t0 = np.linspace(0, 1, len(P_))
        t1 = np.linspace(0, 1, 11)
        L = np.stack([xf.pchip(list(t0), list(P_[:, i]), t1) for i in (0, 1)], -1)
        line = [(u, v, h + .045 * math.sin(2.2 * math.pi * t + k)) for (u, v), t in zip(L, t1)]
        half = [.018] + [wd * (.25 + .75 * math.sin(math.pi * min(t * 1.05, 1) ** .8)) * (1 + .22 * math.sin(7 * t + 2 * k)) for t in t1[1:-1]] + [0]
        ch = chains[k]

        def w(t, u, ch=ch):
            x = t * 3.0
            i = min(int(x), 2)
            f = float(xf.sm(0, 1, x - i))
            return nw((ch[i], 1 - f), (ch[i + 1], f))
        cv = lambda i, k_, o=o: lt(ramp[(i + o + (k_ > 0)) % 8], .10 * (k_ == 0))
        f0 = len(m.f)
        strip(m, line, half, .016, None, w, cv)
        glow(m, f0, .34)
    # silver clasps the light flows out of
    SIL, SIL_D = lin("#9FB4B8"), lin("#5E8890")
    for a, b, r in (((.07, .05), (.30, .15), .030), ((.08, .00), (.26, .04), .022), ((.08, -.03), (.18, -.14), .020)):
        q = [np.array(a) + (np.array(b) - a) * t for t in (0, .4, .8, 1)]
        m.pole([at(*p, .035) for p in q], [r * .8, r, r * .6, r * .2], SIL, 5, {"wing_l_1": 1.0})
    # a charm on a thread under each wing
    c0 = (.42, -.12)
    m.pole([at(*c0, .02), at(c0[0], c0[1] - .16, .02)], [.0035, .0035], CORD, 3, [{"wing_l_1": .6, "wing_l_2": .4}, {"hem_l_1": 1.0}])
    d = lambda k, h: np.array([at(c0[0], c0[1] - .20 + .070 * k, h), at(c0[0] + .040 * k, c0[1] - .20, h), at(c0[0], c0[1] - .20 - .085 * k, h), at(c0[0] - .040 * k, c0[1] - .20, h)])
    s0 = m.mark()
    m.shell([d(.7, .006), d(1, .018), d(.6, .032)], lin("#8E7048"), {"hem_l_1": 1.0}, True, True)
    m._outward(s0)
    s0, f0 = m.mark(), len(m.f)
    m.shell([d(.55, .026), d(.12, .044)], lin("#6FD0C8"), {"hem_l_1": 1.0}, True, True)
    m._outward(s0)
    glow(m, f0, .6)
    reins(m, (.40, .16), arm_ws(E, R))
    S = mirrored(m)
    yoke(S, SIL, lin("#6FE0D8"), SIL_D, .7)
    sk = skeleton(E, R, belly=((.34, -.10), (.86, -.05)), hem=((.42, -.46), (1.12, -.30)), rib=(1.60, .28))
    return sk, S, motion(sk, dict(FOLD, c1=-52, c2=-8, c3=-26, sx=.32, sy=.95), lift=1.1, soft=2.2, rib=1.6)


# ------------------------------------------------------------------ birch and cloth
def birch_cloth():
    """The first set everybody has: five birch poles a side under a birch leading edge, cloth between them, and what he could dye."""
    m = Sculpt()
    J1, J2, J3, TIP = (.44, .33), (.98, .35), (1.50, .22), (2.06, -.06)
    F1, F2, F3 = (.50, -.62), (1.12, -.52), (1.72, -.36)
    ws = arm_ws(J1, J2, .05)
    CL, CL_D = lin("#B9AB93"), lin("#A3957E")
    RU, OC, IV = lin("#96472F"), lin("#A9752F"), lin("#C9BDA8")
    one, two, thr = {"wing_l_1": 1.0}, {"wing_l_2": 1.0}, {"wing_l_3": 1.0}

    def pole(a, b, r0, r1, w, seed, n=4, h=.0, ext=0.0):
        a, b = np.array(a, float), np.array(b, float)
        rg = rnd(seed)
        pts = [a + (b - a) * t + np.array([rg.uniform(-.008, .008), rg.uniform(-.008, .008)]) * (0 < t < 1) for t in np.linspace(0, 1 + ext, n)]
        s0 = len(m.f)
        m.pole([at(*p, h) for p in pts], list(np.linspace(r0, r1, n)), BIRCH, 5, w)
        for k in range(s0, len(m.f)):
            i, c, e, g = m.f[k]
            if len(i) == 4 and rg.uniform() < .24:
                m.f[k] = (i, [mix(BIRCH_D, BARKM, .5)] * 4, e, g)

    def lash(p, d, r, w, col=CORD, l=.055, h=0.0):
        p, d = np.array(p, float), xf.unit(np.array(d, float))
        m.pole([at(*(p - d * l / 2), h), at(*(p + d * l / 2), h)], [r * 1.04, r], col, 5, w)
    # the leading edge in four lengths that run past each other where they are tied
    for a, b, r0, r1, w, s in ((SH, J1, .030, .028, one, 3), (J1, J2, .027, .024, two, 5), (J2, J3, .023, .020, thr, 7), (J3, TIP, .019, .013, thr, 9)):
        pole(a, b, r0, r1, w, s, 3, .02, .07)
    for p, q, r0, w, s in ((J1, F1, .024, one, 13), (J2, F2, .022, two, 15), (J3, F3, .019, thr, 17)):
        a = np.array(p) - xf.unit(np.array(q, float) - p) * .06
        pole(a, q, r0, r0 * .62, w, s, 4, .035, .07)
        lash(p, np.array(q, float) - p, r0 * 1.45, w, HIDE, .075, .030)
        lash(np.array(p) + (np.array(q, float) - p) * .52, np.array(q, float) - p, r0 * 1.15, w, CORD, .040, .035)
        lash(np.array(p) + (np.array(q, float) - p) * .97, np.array(q, float) - p, r0 * .95, w, lin("#8E4530"), .035, .035)
    pole((.12, -.02), (.40, .02), .012, .009, one, 21, 2, .03)                    # braces across the inner corners
    pole((.47, .06), (.72, .33), .012, .009, two, 23, 2, .03)
    pole((1.02, .08), (1.24, .28), .011, .008, thr, 25, 2, .03)
    lash((1.98, -.02), np.array(TIP) - J3, .022, thr, HIDE, .05, .02)

    def bay(a0, a1, b0, b1, wa, wb, belly, sag, n, col, hw):
        """Cloth between two poles: a* on the first (top, bottom), b* on the second."""
        g = []
        a0, a1, b0, b1 = [np.array(q, float) for q in (a0, a1, b0, b1)]
        for i in range(n + 1):
            t = i / n
            g.append([])
            for j in range(5):
                v = j / 4
                q = (a0 + (a1 - a0) * v) * (1 - t) + (b0 + (b1 - b0) * v) * t
                arc = math.sin(math.pi * t)
                q = q - np.array(xf.unit((a1 - a0) + (b1 - b0))) * arc * (sag * v ** 2.2 - .018 * (1 - v))
                g[-1].append((q[0], q[1], .012 + .085 * arc * math.sin(math.pi * min(v + .12, 1) * .92)))

        def w(u, v, h):
            t = float(np.clip((u - a0[0]) / max(b0[0] - a0[0], 1e-6), 0, 1))
            k = math.sin(math.pi * t)
            d = float(np.clip((max(a0[1], b0[1]) - v) / .8, 0, 1))
            return nw(*[(b_, x * (1 - t) * (1 - .75 * k)) for b_, x in wa.items()], *[(b_, x * t * (1 - .75 * k)) for b_, x in wb.items()], (belly, .75 * k * (1 - .6 * d) + 1e-6), (hw, .45 * k * d + 1e-6))
        panel(m, g, col, w)
        return g
    cl = lambda i, j: CL if (i + j) % 2 else lt(CL, .06)
    bay((.10, .00), (.16, -.34), J1, F1, one, one, "belly_l_1", .10, 3, lambda i, j: CL_D if j == 3 else cl(i, j), "hem_l_1")
    g = bay(J1, F1, J2, F2, one, two, "belly_l_2", .20, 4, lambda i, j: RU if j == 3 or (j == 2 and i in (1, 2)) else (lt(RU, .06) if j == 2 and i == 3 else cl(i, j)), "hem_l_2")
    bay(J2, F2, J3, F3, two, thr, "belly_l_2", .16, 3, lambda i, j: OC if (j == 3 and i > 0) or (j == 2 and i == 2) else cl(i, j), "hem_l_2")
    bay(J3, F3, (1.96, .0), (1.98, -.06), thr, thr, "wing_l_3", .06, 3, lambda i, j: CL_D if j == 3 else cl(i, j), "wing_l_3")
    # his mark on the rust: two ridges, painted on
    for y, s in ((-.235, 1.0), (-.315, .74)):
        L = [(.80 - .150 * s, y - .115 * s, .118), (.80, y, .128), (.80 + .150 * s, y - .115 * s, .118)]
        strip(m, L, [.017, .020, .017], .003, lambda i, s_: IV, lambda t, u: {"belly_l_2": .60, "hem_l_2": .20, "wing_l_1": .10, "wing_l_2": .10})
    # a strip of dyed cloth at the tip
    strip(m, [(2.00, -.05, .02), (2.03, -.17, .03), (2.00, -.29, .01), (2.05, -.40, .02)], [.020, .024, .024, .018], .004, lambda i, s: RU, lambda t, u: {"ribbon_l": 1.0} if t > .1 else thr)
    reins(m, (.40, .30), ws, HIDE)
    S = mirrored(m)
    for s in (1, -1):               # shoulder pieces the poles are bound to
        S.pole([at(s * .02, -.05, .012), at(s * .10, .03, .018), at(s * .16, .09, .018)], [.026, .034, .030], HIDE, 6, FR, flat=.7, up=tuple(W[:, 2]))
    S.pole([at(-.13, .03, .035), at(0, .05, .040), at(.13, .03, .035)], [.018, .022, .018], BIRCH, 6, FR)
    S.pole([at(-.022, .048, .040), at(.022, .048, .040)], [.028, .028], CORD, 6, FR)
    sk = skeleton(J1, J2, belly=((.27, -.12), (.80, -.08)), hem=((.28, -.36), (.92, -.34)), rib=(2.0, -.05))
    return sk, S, motion(sk, dict(FOLD, c1=-38, c2=10, c3=4, sx=.20, sy=1.12, sz=.45), lift=.8, soft=1.3)


ALL = {"wings": birch_cloth, "wings_crystal": lambda: feathered("wings_crystal"), "wings_owl": lambda: feathered("wings_owl"), "wings_raven": lambda: feathered("wings_raven"), "wings_moth": moth, "wings_aurora": aurora}
