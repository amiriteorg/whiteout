"""The glider and the weapons."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *
from .pose import BAR, BAR_R

BIRCH, BIRCH_D, BARKM = lin("#BDB3AA"), lin("#958A83"), lin("#453C40")
CLOTH, CLOTH_D = lin("#C6B699"), lin("#A8977C")
DYE, DYE_D = lin("#94503F"), lin("#74392F")
CORD = lin("#4A3832")


# ------------------------------------------------------------------ the glider
LEVEL = 20.0         # chest pitch of the `hang` clip: with it the sail flies level
WB = [("root", None), ("frame", "root"), ("grip", "frame")] + [x for s in "lr" for x in (
    ("wing_%s_1" % s, "frame"), ("wing_%s_2" % s, "wing_%s_1" % s), ("wing_%s_3" % s, "wing_%s_2" % s),
    ("belly_%s_1" % s, "wing_%s_1" % s), ("belly_%s_2" % s, "wing_%s_2" % s), ("hem_%s_1" % s, "wing_%s_1" % s), ("hem_%s_2" % s, "wing_%s_2" % s), ("ribbon_%s" % s, "wing_%s_3" % s))]


def wings():
    """A birch and cloth glider. Origin at back_socket. Sculpted level (x left, y up, z forward) and then pitched back by LEVEL, so that
    it is level when the chest leans LEVEL degrees forward; the fists meet the bar at pose.BAR."""
    M = xf.rx(-LEVEL)
    bar = M.T @ BAR
    nose = np.array([0, 1.19, 1.02])
    J = {"root": (0, 0, 0), "frame": (0, 0, 0), "grip": (0, 1.13, .56)}
    side = {"wing_l_1": (.03, 1.17, .98), "wing_l_2": (.86, 1.12, .60), "wing_l_3": (1.52, .98, .36), "belly_l_1": (.45, 1.12, .35), "belly_l_2": (1.20, 1.04, .28),
            "hem_l_1": (.45, 1.10, .02), "hem_l_2": (1.25, 1.00, .10), "ribbon_l": (2.13, .74, .06)}
    for b, p in side.items():
        J[b] = np.array(p)
        J[b.replace("_l", "_r")] = np.array(p) * [-1, 1, 1]
    JW = {b: np.asarray(p, float) for b, p in J.items()}
    sk = Skel(WB, {b: M @ p for b, p in JW.items()}, {b: M for b, _ in WB if b != "root"})

    # sail outline: battens and the scallops between them
    X_ = [0, .34, .68, 1.0, 1.32, 1.60, 1.86, 2.13]
    lead = np.array([[0, 1.19, 1.02], [.34, 1.195, .955], [.68, 1.175, .855], [1.0, 1.13, .725], [1.32, 1.06, .570], [1.60, .975, .410], [1.86, .870, .245], [2.13, .74, .060]])
    rear = np.array([[0, 1.075, -.34], [.34, 1.10, -.16], [.68, 1.055, -.24], [1.0, 1.065, -.03], [1.32, .985, -.10], [1.60, .945, .055], [1.86, .845, .000], [2.13, .735, .035]])
    V = [0, .20, .42, .66, .86, 1.0]
    CAM = [0, .055, .085, .070, .030, 0]

    def at(i, v):
        p = lead[i] * (1 - v) + rear[i] * v
        k = np.interp(v, V, CAM) * (1 - .55 * (X_[i] / 2.13) ** 2)
        return p + [0, k * (1.30 if i % 2 else .80), 0]

    def wt(x, v=0.0, mid=0.0):
        """Weights of a point of the sail: span along the wing bones, belly in the middle of the chord, hem at the back."""
        w = {"wing_l_1": 1.0}
        for b, x0 in (("wing_l_2", .86), ("wing_l_3", 1.52)):
            q = float(xf.sm(x0 - .20, x0 + .20, x))
            if q:
                w = wmix(w, {b: 1.0}, q)
        o = float(xf.sm(.70, 1.0, x))
        out = 1 - float(xf.sm(1.75, 2.1, x))
        b = (.42 + .40 * mid) * math.sin(math.pi * v) * out * float(xf.sm(-.02, .30, x) * .7 + .3)
        h = (.55 + .3 * mid) * float(xf.sm(.55, 1.0, v)) * out * float(xf.sm(0, .25, x))
        if b > 0:
            w = wmix(w, nw(("belly_l_1", 1 - o), ("belly_l_2", o)), b)
        if h > 0:
            w = wmix(w, nw(("hem_l_1", 1 - o), ("hem_l_2", o)), h)
        return w
    m = Sculpt()
    n, R = len(X_), len(V)
    TH = .007
    P_ = [[at(i, v) for v in V] for i in range(n)]
    W_ = [[wt(X_[i], v, i % 2) for v in V] for i in range(n)]
    top = [[m.add_v([P_[i][r] + [0, TH, 0]], W_[i][r]) for r in range(R)] for i in range(n)]
    low = [[m.add_v([P_[i][r] - [0, TH, 0]], W_[i][r]) for r in range(R)] for i in range(n)]
    for i in range(n - 1):
        for r in range(R - 1):
            up = i % 2 == 0            # towards the middle of the bay
            a, b, c, d = (i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1)
            # the dyed band is a row of ridges, one to a bay
            tr = [((a, b, d), 1), ((b, c, d), 0)] if up else [((a, b, c), 1), ((a, c, d), 0)]
            for t, first in tr:
                dye = i < 6 and ((r == 1 and not first) or (r == 2 and first))
                col = DYE if dye else (CLOTH if (i + r) % 2 else lt(CLOTH, .07))
                if r == R - 2:
                    col = CLOTH_D
                p = [P_[q[0]][q[1]] for q in t]
                f = [top[q[0]][q[1]] for q in t]
                if np.cross(p[1] - p[0], p[2] - p[0])[1] < 0:
                    f = f[::-1]
                m.add_f(f, col)
                g = [low[q[0]][q[1]] for q in t]
                if np.cross(p[1] - p[0], p[2] - p[0])[1] > 0:
                    g = g[::-1]
                m.add_f(g, dk(col, .10))
        f = [top[i][-1], top[i + 1][-1], low[i + 1][-1], low[i][-1]]
        m.add_f(f[::-1] if np.cross(m.v[f[1]] - m.v[f[0]], m.v[f[3]] - m.v[f[0]])[2] > 0 else f, DYE_D)

    def birch(S_, pts, r0, r1, w, seed, nn=6):
        """A peeled pole with the dark lenticels of birch."""
        rg = rnd(seed)
        s0 = len(S_.f)
        S_.pole(pts, list(np.linspace(r0, r1, len(pts))), BIRCH, nn, w)
        for k in range(s0, len(S_.f)):
            idx, cs, es, sg = S_.f[k]
            if len(idx) == 4 and rg.uniform() < .20:
                S_.f[k] = (idx, [mix(BIRCH_D, BARKM, .45)] * 4, es, sg)

    def lash(S_, p, d, r, w, col=CORD, l=.035):
        d = xf.unit(np.asarray(d, float))
        S_.pole([p - d * l / 2, p + d * l / 2], [r, r], col, 6, w)
    # leading edge in three lengths, lashed where they meet and where the battens cross
    fine = [0, .17, .34, .51, .68, .84, 1.0, 1.16, 1.32, 1.46, 1.60, 1.73, 1.86, 2.0, 2.16]
    le = [np.array([np.interp(x, X_, lead[:, k]) for k in range(3)]) + [0, .006, .006] for x in fine]
    le[-1] = le[-2] + (le[-2] - le[-3]) * 1.15
    birch(m, le, .026, .013, [wt(x) for x in fine], 5, 5)
    for i in (2, 4, 6):
        lash(m, le[i * 2] if i * 2 < len(le) else le[-1], le[min(i * 2 + 1, 14)] - le[i * 2 - 1], .031 - .0018 * i, wt(X_[i]), DYE_D if i == 4 else CORD, .045)
    lash(m, le[-2], le[-1] - le[-2], .020, wt(2.0), DYE_D, .04)
    for i in (2, 4, 6):
        m.pole([P_[i][r] + [0, -.012, 0] for r in range(R)] + [P_[i][-1] + (P_[i][-1] - P_[i][-2]) * .12], [.0095] * R + [.006], BIRCH_D, 4, [W_[i][r] for r in range(R)] + [W_[i][-1]])
    # stays from the grip to the leading edge and to the hem
    c0 = np.array([.345, bar[1] - .004, bar[2] - .012])
    for e, w in ((le[8] + [0, -.02, 0], wt(1.32)), (P_[2][4] + [0, -.02, 0], wt(.68, .86))):
        m.pole([c0, e], [.0045, .0035], CORD, 4, [{"grip": 1.0}, w])
    # ribbon at the tip
    e = le[-2]
    rb = np.array([[e + [0, .012, 0], e + [0, -.020, 0]], [e + [.035, .022, -.12], e + [.035, -.024, -.12]], [e + [.020, .022, -.26], e + [.020, -.026, -.26]], [e + [.050, .012, -.40], e + [.050, -.022, -.38]]])
    m.sheet(rb, DYE, .004, ref=(0, 0, 0), w={"ribbon_l": 1.0}, top=True)
    S = Sculpt()
    S.add(m)
    o = Sculpt()
    o.merge(m, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("_l", "_r"): v for b, v in w.items()} for w in o.w]
    S.merge(o)
    # keel, king pin, the two uprights and the bar
    F_, G_ = {"frame": 1.0}, {"grip": 1.0}
    birch(S, [nose + [0, -.02, .05], [0, 1.175, .60], [0, 1.135, .15], [0, 1.080, -.40]], .025, .017, F_, 8)
    lash(S, nose + [0, .0, -.02], (0, 0, 1), .042, F_, DYE_D, .075)
    lash(S, np.array([0, 1.16, .56]), (0, 0, 1), .036, F_, CORD, .06)
    for s in (1, -1):
        a, b = np.array([s * .03, 1.145, .56]), np.array([s * .365, bar[1] - .045, bar[2] - .016])
        birch(S, [a, a * .5 + b * .5 + [s * .012, 0, .0], b], .017, .019, G_, 11 + s)
        lash(S, a * .06 + b * .94, b - a, .025, G_, DYE_D, .04)
    xs = [-.40, -.27, -.13, 0, .13, .27, .40]
    birch(S, [[x, bar[1] + .010 * (1 - (x / .4) ** 2), bar[2] + .012 * (1 - (x / .27) ** 2)] for x in xs], BAR_R, BAR_R, G_, 15)
    for s in (1, -1):         # leather where the hands go
        S.pole([[s * .215, bar[1] + .004, bar[2] + .003], [s * .325, bar[1] - .001, bar[2] - .003]], [BAR_R + .004] * 2, LEA_D, 6, G_)
    S.v = [M @ v for v in S.v]

    # ---- clips, all in the level frame
    P1 = {b: JW[b] - JW[p] for b, p in WB if p}

    def clip(T, keys, loop=False, extra=None):
        """keys: (t, dict): dih1..3 raise the wing, yaw folds it back along the keel, sx sy sz shrink the folded sail, belly and hem move
        the cloth, stow 1 lies on the back, grip swings the uprights."""
        F = int(round(T * 30)) + 1
        t = np.linspace(0, T, F)
        d0 = dict(dih1=0, dih2=0, dih3=0, yaw=0, sx=1, sy=1, sz=1, belly=0, belly2=0, hem=0, rib=0, stow=0, grip=0)
        full, last = [], dict(d0)
        for k, v in keys:
            last = dict(last, **v)
            full.append((k, last))
        g = {n: xf.pchip([k for k, _ in full], [v[n] for _, v in full], t, loop) for n in d0}
        for n, f in (extra or {}).items():
            g[n] = g[n] + f(t)
        one = np.ones(F)
        r = {"root": np.broadcast_to(np.eye(3), (F, 3, 3)), "grip": xf.rx(g["grip"])}
        D = xf.rx(-90 * one) @ np.broadcast_to(M.T, (F, 3, 3))          # keel upright, nose up
        r["frame"] = xf.blend(np.broadcast_to(np.eye(3), (F, 3, 3)), D, g["stow"])
        st_ = xf.sm(0, 1, g["stow"])[:, None]
        pos = {"frame": np.array([0, -.42, .74]) * st_ + np.array([0, .10, -.10]) * np.sin(np.pi * st_)}
        sc = {}
        for s, k in ((1, "l"), (-1, "r")):
            r["wing_%s_1" % k] = xf.ry(s * g["yaw"]) @ xf.rz(s * g["dih1"])
            r["wing_%s_2" % k], r["wing_%s_3" % k] = xf.rz(s * g["dih2"]), xf.rz(s * g["dih3"])
            sc["wing_%s_1" % k] = np.stack([g["sx"], g["sy"], g["sz"]], -1)
            for i, q in ((1, "belly"), (2, "belly2")):
                pos["belly_%s_%d" % (k, i)] = P1["belly_%s_%d" % (k, i)] + np.stack([0 * t, g[q] * (1 if s > 0 or extra is None else 1), 0 * t], -1)
                r["belly_%s_%d" % (k, i)] = np.broadcast_to(np.eye(3), (F, 3, 3))
                r["hem_%s_%d" % (k, i)] = xf.rx(g["hem"] * (1 if i == 1 else 1.25) + (extra or {}).get("flut", lambda *_: 0 * t)(t, s, i))
            r["ribbon_%s" % k] = xf.ry(s * g["rib"] + (extra or {}).get("rflut", lambda *_: 0 * t)(t, s, 1)) @ xf.rx(.4 * g["rib"])
        return dict(t=t, rot=r, pos=pos, scale=sc, loop=loop)

    def lively(T, a, b):
        w = 2 * math.pi / T
        return {"flut": lambda t, s=1, i=1: a * np.sin(4 * w * t + 1.9 * i + (.8 if s < 0 else 0)) + .5 * a * np.sin(9 * w * t + 2.6 * i + (1.7 if s < 0 else 0)),
                "rflut": lambda t, s=1, i=1: b * np.sin(5 * w * t + (1.1 if s < 0 else 0)) + .4 * b * np.sin(11 * w * t)}

    def with_(T, keys, a, b, loop):
        e = lively(T, a, b)
        c = clip(T, keys, loop, None)
        t, F = c["t"], len(c["t"])
        ease = np.ones(F) if loop else np.sin(np.pi * t / T)
        for s, k in ((1, "l"), (-1, "r")):
            for i in (1, 2):
                c["rot"]["hem_%s_%d" % (k, i)] = c["rot"]["hem_%s_%d" % (k, i)] @ xf.rx(e["flut"](t, s, i) * ease)
            c["rot"]["ribbon_%s" % k] = c["rot"]["ribbon_%s" % k] @ xf.ry(s * e["rflut"](t, s) * ease)
        return c
    folded = dict(yaw=88, sx=.60, sy=.35, sz=.10, dih1=0, dih2=0, dih3=0, stow=1, grip=88, belly=0, belly2=0, hem=0, rib=0)
    open_ = dict(yaw=0, sx=1, sy=1, sz=1, dih1=0, dih2=0, dih3=0, stow=0, grip=0, belly=0, belly2=0, hem=0, rib=0)
    C = {"fold": with_(.3, [(0, open_), (.10, dict(open_, yaw=34, sx=.92, sz=.62, sy=.8, belly=-.06, belly2=-.06, stow=.06, grip=10)), (.20, dict(folded, yaw=74, sx=.66, sz=.18, stow=.72, grip=66)), (.3, folded)], 3, 5, False),
         "unfold": with_(.3, [(0, folded), (.09, dict(folded, yaw=70, sx=.70, sz=.26, stow=.34, grip=30)), (.18, dict(open_, yaw=12, sx=.97, sz=.92, dih1=-7, dih2=-7, dih3=-6, belly=-.075, belly2=-.06, hem=12, stow=0)),
                              (.24, dict(open_, yaw=-3, dih1=5, dih2=5, dih3=7, belly=.055, belly2=.05, hem=-9)), (.3, open_)], 5, 10, False),
         "glide": with_(2.4, [(0, open_), (.6, dict(dih1=1.2, dih2=1.8, dih3=2.6, belly=.016, belly2=.010, hem=-1.5)), (1.2, dict(dih1=.2, dih2=.8, dih3=2.0, belly=-.006, belly2=.012, hem=1)),
                              (1.8, dict(dih1=-1.0, dih2=-1.2, dih3=-1.0, belly=.008, belly2=-.010, hem=1.5)), (2.4, open_)], 2.6, 11, True),
         "flap": with_(.5, [(0, open_), (.12, dict(dih1=-4, dih2=-6, dih3=-9, belly=-.085, belly2=-.065, hem=11, rib=-14)), (.25, dict(dih1=5, dih2=8, dih3=13, belly=.095, belly2=.075, hem=-13, rib=20)),
                            (.37, dict(dih1=1, dih2=3, dih3=3, belly=.035, belly2=.03, hem=-3, rib=6)), (.5, open_)], 5, 9, False)}
    return sk, S, C


# ------------------------------------------------------------------ weapons
STEEL, STEEL_D, PALE = lin("#545B6B"), lin("#373C49"), lin("#B4AFAC")
WOOD, WOOD_D = lin("#7C4230"), lin("#59302A")


def bar(S, z0, z1, prof0, prof1, col, w=None):
    """Prism along Z between two outlines [(x, y)]."""
    a = np.array([[x, y, z0] for x, y in prof0])
    b = np.array([[x, y, z1] for x, y in prof1])
    s0 = S.mark()
    S.shell([a, b], col, w, True, True)
    return s0


def octo(cy, rx, ry, c=.35):
    return [(rx, cy - ry * (1 - c)), (rx, cy + ry * (1 - c)), (rx * (1 - c), cy + ry), (-rx * (1 - c), cy + ry), (-rx, cy + ry * (1 - c)), (-rx, cy - ry * (1 - c)), (-rx * (1 - c), cy - ry), (rx * (1 - c), cy - ry)]


def launcher():
    """Short burst weapon: chunky, dark, a warm charge window in the side."""
    S = Sculpt()
    # grip leans back, thumb rest
    S.block((0, -.045, -.004), (.034, .105, .046), LEA_D, xf.rx(14), .008)
    S.block((0, -.098, -.018), (.040, .018, .054), STEEL_D, xf.rx(14), .004)
    bar(S, -.135, .19, octo(.052, .036, .046), octo(.055, .040, .050), STEEL)
    bar(S, -.175, -.135, octo(.050, .028, .038), octo(.052, .036, .046), STEEL_D)
    bar(S, .19, .225, octo(.055, .040, .050), octo(.052, .031, .036), PALE)
    bar(S, .225, .345, octo(.052, .027, .031), octo(.052, .027, .031), STEEL_D)
    bar(S, .345, .385, octo(.052, .036, .040), octo(.052, .032, .036), STEEL)
    # mouth
    S.shell([np.array([[x, y, .3852] for x, y in octo(.052, .024, .027)]), np.array([[x, y, .33] for x, y in octo(.052, .018, .020)])], lin("#1D1F28"), None, False, True, flip=True)
    for s in (1, -1):
        S.block((s * .039, .058, .06), (.008, .036, .115), STEEL_D, None, .003)
        for i in range(3):
            i0 = S.add_v([[s * .0445, .044, .015 + i * .036], [s * .0445, .072, .015 + i * .036], [s * .0445, .072, .041 + i * .036], [s * .0445, .044, .041 + i * .036]])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            S.add_f(f if s > 0 else f[::-1], lin("#F08A4B"), 0, .75)
        S.block((s * .040, .030, -.075), (.008, .022, .05), PALE, None, .002)
    # rear stock stub, top rail and sight, fore grip, trigger guard
    S.block((0, .040, -.190), (.038, .072, .070), WOOD, None, .010, (1, .8))
    S.block((0, .108, .03), (.020, .014, .17), STEEL_D, None, .003)
    S.block((0, .124, -.035), (.026, .022, .016), STEEL_D, None, .002)
    S.block((0, .109, .150), (.012, .036, .014), EMBER)
    S.block((0, -.008, .235), (.046, .048, .11), WOOD, None, .012)
    S.pole([(0, .006, .022), (0, -.038, .030), (0, -.042, .062), (0, .004, .080)], [.005] * 4, STEEL_D, 4)
    S.pole([(0, .004, .046), (0, -.024, .040)], [.005, .003], STEEL_D, 4)
    S.pole([(-.030, .098, -.14), (-.046, .070, -.155), (-.046, .030, -.150)], [.006] * 3, LEA, 4)
    return S, [("Muzzle", (0, .052, .392))], (0, .0, .235)


def longbow_rifle():
    """The rifle of the sheet: red-brown stock with the mountain mark, pale receiver, long octagonal barrel, sling."""
    S = Sculpt()
    st = lambda y0, y1, w, c=.3: octo((y0 + y1) / 2, w, abs(y1 - y0) / 2, c)
    # stock: butt, comb, wrist
    bar(S, -.405, -.385, st(-.135, .035, .021), st(-.133, .037, .022), STEEL_D)
    secs = [(-.385, -.130, .036, .022), (-.25, -.088, .050, .021), (-.165, -.062, .058, .020), (-.120, -.050, .030, .017), (-.050, -.034, .040, .018), (-.005, -.010, .062, .020)]
    for a, b in zip(secs[:-1], secs[1:]):
        bar(S, a[0], b[0], st(*a[1:]), st(*b[1:]), WOOD)
    S.block((0, -.040, -.020), (.030, .075, .038), WOOD, xf.rx(24), .007)
    # receiver, bolt, sights
    bar(S, -.02, .165, octo(.052, .023, .032), octo(.052, .023, .032), PALE)
    bar(S, .165, .185, octo(.052, .023, .032), octo(.052, .018, .020), STEEL)
    S.block((0, .088, -.005), (.018, .014, .045), STEEL_D, None, .003)
    S.block((0, .088, .085), (.016, .012, .075), STEEL_D, None, .002)
    S.pole([(-.022, .060, .01), (-.044, .050, .006), (-.056, .030, .002)], [.006, .005, .009], STEEL_D, 5)
    S.block((-.0235, .055, .075), (.004, .030, .075), STEEL)
    S.block((.0235, .055, .075), (.004, .030, .075), STEEL)
    # barrel, fore stock, magazine tube, front sight
    bar(S, .185, .74, octo(.058, .0155, .0155), octo(.058, .0135, .0135), STEEL_D)
    bar(S, .165, .40, octo(.034, .019, .019), octo(.036, .015, .014), WOOD)
    bar(S, .40, .55, octo(.036, .009, .009), octo(.036, .008, .008), STEEL)
    S.block((0, .044, .385), (.040, .050, .024), BRASS, None, .005)
    S.block((0, .082, .715), (.008, .026, .018), STEEL_D)
    S.block((0, .069, .715), (.022, .010, .030), STEEL_D)
    S.shell([np.array([[x, y, .7402] for x, y in octo(.058, .008, .008)]), np.array([[x, y, .70] for x, y in octo(.058, .006, .006)])], lin("#1D1F28"), None, False, True, flip=True)
    # trigger, lever
    S.pole([(0, .016, .020), (0, -.026, .024), (0, -.034, .060), (0, .018, .085)], [.0045] * 4, STEEL_D, 4)
    S.pole([(0, .014, .050), (0, -.014, .044)], [.0045, .003], STEEL_D, 4)
    S.pole([(0, -.030, .028), (0, -.060, -.004)], [.005, .005], STEEL, 4)
    # sling hangs in a shallow curve
    pts = [(0, -.075, -.25), (.004, -.135, -.16), (.006, -.170, -.04), (.006, -.165, .10), (.005, -.120, .24), (0, .015, .385)]
    S.pole(pts, [(.013, .003)] * 6, LEA, 4, up=(1, 0, 0))
    # mark on both sides of the butt
    cs = Cast(S)
    for s in (1, -1):
        def put(u, v):
            h = cs.tree.ray_cast((s * .3, v, u), (-s, 0, 0), .4)
            return np.array(h[0]) + [s * .0015, 0, 0]
        uv = [(-.365, -.060), (-.335, -.010), (-.315, -.035), (-.285, .012), (-.262, -.022), (-.240, -.005), (-.222, -.035)]
        for a, b in zip(uv[:-1], uv[1:]):
            a, b = np.array(a), np.array(b)
            d_ = (b - a) / np.linalg.norm(b - a)
            nn = np.array([-d_[1], d_[0]]) * .006
            q = [put(*(a + nn)), put(*(b + nn)), put(*(b - nn)), put(*(a - nn))]
            i0 = S.add_v(q)
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            nr = np.cross(q[1] - q[0], q[2] - q[0])
            S.add_f(f if nr[0] * s > 0 else f[::-1], FUR_D)
    return S, [("Muzzle", (0, .058, .748))], (0, .012, .27)
