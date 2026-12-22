"""Wings and weapons."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *

PORC, PORC_D = lin("#D9DBE7"), lin("#A9B3CF")


# ------------------------------------------------------------------ wings
WB = [("root", None)] + [x for s in "lr" for x in (("wing_%s_1" % s, "root"), ("wing_%s_2" % s, "wing_%s_1" % s), ("wing_%s_3" % s, "wing_%s_2" % s))]


def wings():
    """Rest pose: spread. Origin at back_socket; span along X, chord down the body (-Y is the trailing edge), back is -Z."""
    J = {"root": (0, 0, 0)}
    a = [(.045, .02, -.03), (.42, .20, -.10), (.82, .16, -.12)]
    tip = np.array([1.34, .02, -.10])
    for s, k in ((1, "l"), (-1, "r")):
        for i, p in enumerate(a):
            J["wing_%s_%d" % (k, i + 1)] = np.array(p) * [s, 1, 1]
    sk = Skel(WB, J)
    S = Sculpt()
    A = [np.array(p) for p in a] + [tip]

    def along(t):
        t = min(max(t, 0), 2.999)
        i = int(t)
        return A[i] + (A[i + 1] - A[i]) * (t - i)

    def wt(t):
        w = {"wing_l_1": 1.0}
        for i in (1, 2):
            q = float(xf.sm(i - .22, i + .22, t))
            if q:
                w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, q)
        return w
    m = Sculpt()
    # leading edge: a tapering faceted arm
    ts = [0, .35, .7, 1, 1.35, 1.7, 2, 2.4, 2.8]
    m.pole([along(t) for t in ts], [(.034, .024), (.040, .026), (.036, .024), (.040, .026), (.032, .022), (.028, .020), (.028, .020), (.020, .014), (.010, .008)], PORC, 6, [wt(t) for t in ts], up=(0, 0, 1))

    def feather(t, l, wd, ang, z, col, tipc, curl=.05):
        """ang: degrees from straight down, outwards."""
        b = along(t) + np.array([0, -.005, z])
        d = np.array([math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0])
        sd = np.array([d[1], -d[0], 0]) * -1
        w = wt(t)
        n = np.array([0, 0, -1.0])
        k = [(0, .45, 0), (.35, 1.0, .30), (.74, .92, .75), (1.0, 0, 1.0)]
        c = [b + d * l * u - n * curl * l * v for u, _, v in k]
        r = wd * .10
        s0 = m.mark()
        ids = []
        for (u, q, _), p in zip(k[:-1], c[:-1]):
            h = wd * q / 2
            ids.append(m.add_v([p - sd * h, p + n * r, p + sd * h, p - n * r * .5], w))
        e = m.add_v([c[-1]], w)
        for i in range(2):
            for j in range(4):
                f = [ids[i] + j, ids[i] + (j + 1) % 4, ids[i + 1] + (j + 1) % 4, ids[i + 1] + j]
                cc = col if i == 0 else mix(col, tipc, .0)
                m.add_f(f, cc if j in (0, 3) else dk(cc, .10))
        for j in range(4):
            m.add_f([ids[2] + j, ids[2] + (j + 1) % 4, e], tipc if j in (0, 3) else dk(tipc, .12))
        m._outward(s0)
    # primaries fan out, secondaries hang, coverts overlap on top
    for i in range(6):
        t = 2.08 + i * .17
        feather(t, .62 - .045 * i, .125 - .006 * i, 14 + i * 13.5, .012 + .004 * (i % 2), PORC if i % 2 else lt(PORC_D, .3), EMBER)
    for i in range(7):
        t = .22 + i * .265
        feather(t, .36 + .035 * i, .135, 2 + i * 1.8, .012 + .004 * (i % 2), PORC if i % 2 else lt(PORC_D, .3), lt(EMBER, .12) if i > 1 else PORC_D)
    for i in range(10):
        t = .15 + i * .27
        feather(t, .21 + .008 * i, .115, 4 + i * 4.2, -.012 - .003 * (i % 2), lt(PORC, .2) if i % 2 else PORC, PORC_D, .02)
    # harness plate between the wings
    S.add(m)
    o = Sculpt()
    o.merge(m, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("_l_", "_r_"): v for b, v in w.items()} for w in o.w]
    S.merge(o)
    S.block((0, .0, -.012), (.11, .14, .030), LEA, None, .010, w={"root": 1.0})
    S.block((0, .015, -.032), (.05, .05, .014), BRASS, xf.rz(45), w={"root": 1.0})

    # ---- clips. up: beat (tips towards -Z, the character's back), sweep: closing in the wing plane, fold: about the leading edge
    LAY = xf.fold_chain([((.42, .82, -.38), (.45, -.55, -.70)), ((.06, -.96, -.22), (-.55, -.25, -.80)), ((.02, -.98, .16), (-.62, -.10, -.78))], False)

    def pose(up, sweep, tw=(0, 0, 0), fold=0.0):
        r = {}
        F = len(np.atleast_1d(up[0]))
        for s, k in ((1, "l"), (-1, "r")):
            for i in range(3):
                u, w, t = np.broadcast_arrays(np.atleast_1d(up[i]), np.atleast_1d(sweep[i]), np.atleast_1d(tw[i]))
                # local axes equal model axes: Y turns the wing towards the back, Z sweeps it in its plane
                m_ = np.diag([s, 1.0, 1.0])
                o_ = xf.rz(s * w) @ xf.ry(s * u) @ xf.rx(t)
                r["wing_%s_%d" % (k, i + 1)] = xf.blend(o_, np.broadcast_to(m_ @ LAY[i] @ m_, o_.shape), np.broadcast_to(fold, (F,)))
        r["root"] = np.broadcast_to(np.eye(3), (F, 3, 3))
        return r

    def clip(T, keys, loop=False):
        F = int(round(T * 30)) + 1
        t = np.linspace(0, T, F)
        ks = [k for k, _ in keys]
        col = lambda n, i: xf.pchip(ks, [v[n][i] for _, v in keys], t, loop)
        return dict(t=t, rot=pose([col(0, i) for i in range(3)], [col(1, i) for i in range(3)], [col(2, i) for i in range(3)], xf.pchip(ks, [v[3] if len(v) > 3 else 0.0 for _, v in keys], t, loop)), pos={}, loop=loop)
    folded = ((0, 0, 0), (0, 0, 0), (0, 0, 0), 1.0)
    half = ((30, 8, 4), (0, 0, 0), (0, 0, 0), .45)
    over = ((-14, -8, -10), (14, -10, 6), (0, 0, 0))
    open_ = ((4, 4, 3), (0, 0, 0), (0, 0, 0))
    C = {"fold": clip(.3, [(0, open_), (.12, half), (.24, folded), (.3, folded)]),
         "unfold": clip(.3, [(0, folded), (.10, half), (.20, over), (.3, open_)]),
         "glide": clip(2.4, [(0, open_), (.6, ((8, 7, 7), (1, -1, 2), (2, 1, 1))), (1.2, ((3, 5, 9), (0, 0, 0), (0, 0, 0))), (1.8, ((0, 1, 1), (-1, 1, -2), (-2, -1, -1))), (2.4, open_)], True),
         "flap": clip(.5, [(0, open_), (.13, ((44, 14, -10), (6, 10, -14), (-10, -6, -4))), (.29, ((-46, -16, 18), (2, -4, 6), (14, 8, 6))), (.40, ((-20, -14, -10), (0, 4, -4), (6, 4, 2))), (.5, open_)])}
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
