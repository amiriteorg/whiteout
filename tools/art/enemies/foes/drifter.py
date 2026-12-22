"""The drifter: a Still One the wind has worn away. A torn cloak round almost nothing, a half mask of bone in an empty hood, sleeves that trail.
The cloth is never still and the mask always is."""
import math
import numpy as np
from chars import xf
from chars.players import hood
from chars.sculpt import Sculpt, lin, lt, dk, mix, rnd
from beasts.kit import Free, blade, leaf, _face
from .motion import dead
from .standing import Painted, ears
from .pack import pack

ASH, ASH_D, ASH_L, RIM = lin("#343848"), lin("#1D202B"), lin("#4C5166"), lin("#A9BBD6")
BONE, BONE_D, RUST, VOID = lin("#EDE6D8"), lin("#B9AE9F"), lin("#8E3A2B"), lin("#0C0D14")
UP = .25                               # the longest rag ends this far above the ground
NC, NR, NT = 4, 5, 5                   # bones per side of the cloak, per sleeve, in the twist inside
CY = [1.98, 1.58, 1.18, .80]
CR = [.20, .315, .37, .40]
CLOAK = {"coat_l": 90, "coat_b": 180, "coat_r": 270}
RAGS = 12
O, H = np.array([0, 2.255, .02]), .285


def bones():
    B = [("root", None, (0, 0, 0)), ("body", "root", (0, 1.62, 0)), ("chest", "body", (0, 1.98, 0)), ("mantle", "chest", (0, 1.98, 0)), ("neck", "chest", (0, 2.14, -.01)), ("head", "neck", (0, 2.26, .0)), ("mask", "head", (0, 2.40, .17))]
    for s, k in ((1, "l"), (-1, "r")):
        B += [("upper_arm_" + k, "chest", (s * .20, 2.03, -.01)), ("lower_arm_" + k, "upper_arm_" + k, (s * .335, 1.70, -.03)), ("hand_" + k, "lower_arm_" + k, (s * .41, 1.36, .04))]
        q = "lower_arm_" + k
        for i in range(NR):
            B.append(("ribbon_%s_%d" % (k, i + 1), q, (s * (.40 + .012 * i), 1.42 - .20 * i, -.02 - .02 * i)))
            q = B[-1][0]
    for n, a in CLOAK.items():
        q, a = "body", math.radians(a)
        for i in range(NC):
            B.append(("%s_%d" % (n, i + 1), q, (math.sin(a) * CR[i], CY[i], math.cos(a) * CR[i] * .8)))
            q = B[-1][0]
    q = "body"
    for i in range(NT):
        B.append(("tail_%d" % (i + 1), q, (0, 1.70 - .24 * i, -.02 - .015 * i)))
        q = B[-1][0]
    B += [("rag_%d" % (i + 1), "root", (0, 1.5, 0)) for i in range(RAGS)]
    return B


def coat_w(phi, y):
    """Weights of a strip of the cloak: it belongs to one side only, so that the sides can part, and bends over two bones."""
    n = "coat_l" if phi < 135 else ("coat_r" if phi > 225 else "coat_b")
    u = float(np.interp(y, [.45, .80, 1.18, 1.58, 1.98], [3.0, 2.55, 1.6, .6, 0]))
    i = min(int(u), NC - 1)
    f = u - i
    f = f * f * (3 - 2 * f)
    d = {"%s_%d" % (n, i + 1): 1 - f}
    if f > 1e-4 and i + 1 < NC:
        d["%s_%d" % (n, i + 2)] = f
    k = sum(d.values())
    return {b: v / k for b, v in d.items()}


def mesh(rig):
    S = Sculpt()
    rg = rnd(23)
    # ---- the hood with nobody in it
    hood(S, rig, O, H, ASH, ASH_L, 1.0, deep=.26, point=.24)
    inn = [[math.sin(a) * .115, 2.17 + .30 * h, .02 + math.cos(a) * .06] for h in (0, 1) for a in np.linspace(math.pi * .5, math.pi * 1.5, 5)]
    i = S.add_v(inn, {"head": 1.0})
    for j in range(4):
        _face(S, i, [S.v[i + k] for k in range(10)], [((j, j + 1, j + 6, j + 5), VOID)], np.array([0, 0, 1.0]))
    # ---- half a mask: brow, nose and one cheek; the mouth and the other cheek are gone
    M = Sculpt()
    q = lambda x, y, z: np.array([x * .098, 2.40 + y * .115, .185 + z * .05])
    V = {"a0": q(-.80, 1.0, -.55), "a1": q(0, 1.22, .10), "a2": q(.80, 1.0, -.55), "b0": q(-1.05, .35, -.95), "b1": q(-.42, .42, .25), "b2": q(0, .40, .62), "b3": q(.42, .42, .25), "b4": q(1.05, .35, -.95),
         "c0": q(-1.02, -.05, -.85), "c1": q(-.60, -.12, .02), "c2": q(-.20, -.02, .45), "c3": q(.20, -.02, .45), "c4": q(.60, -.12, .02), "c5": q(1.02, -.05, -.85),
         "d0": q(-.90, -.50, -.60), "d1": q(-.38, -.42, .30), "d2": q(0, -.62, .95), "d3": q(.38, -.46, .30), "d4": q(.92, -.60, -.60), "e3": q(.30, -1.15, .22), "e4": q(.70, -1.35, -.35), "e5": q(.48, -1.80, -.12)}
    keys = list(V)
    P = [V[k] for k in keys]
    k0 = M.add_v(P, {"mask": 1.0})
    F = [("a0 a1 b2 b1", 0), ("a1 a2 b3 b2", 1), ("a0 b1 b0", 1), ("a2 b4 b3", 0), ("b0 b1 c1 c0", 9), ("b3 b4 c5 c4", 9), ("b1 b2 c2 c1", 8), ("b2 b3 c4 c3", 8), ("b2 c3 c2", 0), ("c0 c1 d1 d0", 1), ("c1 c2 d1", 0), ("c2 d2 d1", 0), ("c2 c3 d2", 1), ("c3 d3 d2", 2),
         ("c3 c4 d3", 0), ("c4 c5 d4 d3", 1), ("d3 d4 e4 e3", 2), ("e3 e4 e5", 1)]
    for f, c in F:
        col = {0: BONE, 1: mix(BONE, BONE_D, .45), 2: BONE_D, 8: BONE, 9: BONE_D}[c]
        _face(M, k0, P, [(tuple(keys.index(k) for k in f.split()), col)], np.array([0, 0, 1.0]), .42)
    for s in (1, -1):                                 # the eyes are holes
        e = [q(s * .30, .16, .62), q(s * .62, .34, .32), q(s * .96, .22, -.40), q(s * .66, .02, .22)]
        i = M.add_v(e, {"mask": 1.0})
        _face(M, i, e, [((0, 1, 2, 3), VOID)], np.array([0, 0, 1.0]))
    e = [q(-.10, 1.10, .30), q(.10, .72, .62), q(-.04, .50, .74), q(.02, .74, .60)]        # a crack from the brow down
    i = M.add_v(e, {"mask": 1.0})
    _face(M, i, e, [((0, 1, 2, 3), dk(BONE_D, .5))], np.array([0, 0, 1.0]))
    S.add(M)
    ears(S, O, H, s=1.08, z=.16)
    # ---- mantle: two torn rows over the shoulders
    n = 13
    for y0, y1, r0, r1, col, off in ((2.17, 1.80, .115, .335, ASH_L, 0), (2.10, 1.62, .12, .365, ASH, .5)):
        for i in range(n):
            a = 2 * math.pi * (i + off) / n
            u = np.array([math.sin(a), 0, math.cos(a) * .72])
            r = rg.uniform(.92, 1.08)
            pts = [u * r0 + [0, y0, 0], u * (r0 + (r1 - r0) * .62) + [0, y0 - (y0 - y1) * .22, 0], u * r1 * r + [0, y1 + rg.uniform(-.06, .05), 0]]
            wd = 2 * math.pi * r1 / n
            blade(S, pts, [wd * .62, wd * 1.22, wd * .5], u + [0, .5, 0], [col, dk(col, .08)], {"mantle": 1.0}, .06, sharp=False)
    # a cord of rust-red wool ties what is left at the throat
    S.torus((0, 2.12, -.004), .118, .098, .017, RUST, 9, 4, xf.rx(7), {"mantle": 1.0})
    S.pole([(0, 2.06, -.005), (0, 2.18, -.005), (0, 2.31, .0)], [(.138, .112), (.128, .108), (.112, .098)], [ASH_D, ASH, ASH_D], 8, [{"mantle": 1.0}, {"neck": 1.0}, {"neck": 1.0}], cap0=False)      # a wrapping where the neck would be
    # ---- the cloak: strips that overlap above and part below, open in front
    def strips(phis, r_, top, col, under, lows, wd, sd):
        g = rnd(sd)
        for j, (phi, low) in enumerate(zip(phis, lows)):
            c = (RUST if (phi, sd) == RUSTY else col[j % len(col)])
            ys = np.linspace(top, low, 6)
            pts, w, ws, out = [], [], [], []
            for i, y in enumerate(ys):
                p = phi + g.uniform(-3, 3) * (i > 1)
                a = math.radians(p)
                r = float(np.interp(y, [.25, .8, 1.18, 1.58, 1.98, 2.06], [.40, .41, .38, .325, .20, .15])) * r_
                pts.append([math.sin(a) * r, y, math.cos(a) * r * .82])
                out.append([math.sin(a), .15, math.cos(a)])
                w.append(coat_w(phi, y))
                ws.append(wd * (.62, .95, 1.12, 1.0, .62, 0)[i] * r / .36)
            cs = [c, dk(c, .06), c, mix(c, RIM, .18), mix(c, RIM, .55)]
            blade(S, pts, ws, np.array(out), cs, w, .07 * (1 if j % 2 else -.5), under=[under] * 3 + [mix(under, RIM, .15), mix(under, RIM, .4)])
    RUSTY = (74, 1)
    ph = [40, 57, 74, 93, 112, 131, 150, 169, 188, 207, 226, 245, 264, 283, 302, 320]
    strips(ph, 1.0, 2.04, [ASH, lt(ASH, .10), dk(ASH, .10)], ASH_D, [.92, .46, .80, .34, .62, .26, .52, .25, .40, .27, .66, .36, .90, .42, .70, 1.05], .20, 1)
    strips([52, 86, 120, 154, 190, 224, 258, 292], .86, 1.90, [ASH_D, dk(ASH, .25)], dk(ASH_D, .3), [.70, .55, .75, .44, .48, .62, .52, .80], .25, 2)
    # ---- what is inside: a twist of rags that thins out to nothing
    pts = [[0, 2.02, -.01]] + [[.035 * math.sin(i * 2.1), 1.70 - .24 * i, -.02 + .03 * math.cos(i * 2.1)] for i in range(NT)] + [[0, .50, -.10]]
    S.pole(pts, [(.13, .09), (.12, .07), (.095, .06), (.075, .05), (.05, .035), (.03, .02), .004], [ASH_D, dk(ASH, .2), ASH_D, dk(ASH, .15), mix(ASH, RIM, .2), mix(ASH, RIM, .45), RIM], 5,
           [{"tail_1": 1.0}] + [{"tail_%d" % (i + 1): 1.0} for i in range(NT)] + [{"tail_%d" % NT: 1.0}])
    # ---- arms: only sleeves, and long fingers where they end
    for s, k in ((1, "l"), (-1, "r")):
        A, E_, W_ = (np.array(rig.J[b]) for b in ("upper_arm_" + k, "lower_arm_" + k, "hand_" + k))
        up, lo, hd = {"upper_arm_" + k: 1.0}, {"lower_arm_" + k: 1.0}, {"hand_" + k: 1.0}
        S.pole([A + [-s * .02, .03, 0], A * .45 + E_ * .55, E_, E_ * .4 + W_ * .6, W_ + [0, -.02, 0]], [(.075, .08), (.070, .078), (.072, .085), (.088, .11), (.098, .135)], [ASH_L, ASH, ASH, ASH, lt(ASH, .1)], 7,
               [up, up, {"upper_arm_" + k: .5, "lower_arm_" + k: .5}, lo, lo], cap1=False)
        m = [W_ + [0, .02, 0]]
        S.pole([W_ + [0, .03, 0], W_ + [0, -.01, .0]], [(.08, .11), (.085, .118)], VOID, 7, lo, cap0=False)
        # fingers: long, thin, the last joint pale
        for j, (x, z, l, b) in enumerate(((.022, -.055, .25, .02), (.030, -.012, .29, .03), (.024, .034, .27, .03), (-.012, .072, .17, .05))):
            p0 = W_ + [s * x * .6, .02, z * .8]
            p1 = p0 + [s * x * .8, -l * .52, z * .35 + b]
            p2 = p0 + [s * x * .2, -l, z * .45 + b * 3.4]
            S.pole([p0, p1, p2], [.013, .011, .002], [lin("#7E859C"), lin("#9BA3BA"), BONE], 3, hd)
        # the trailing part of the sleeve hangs behind the arm
        for q, (off, wd, l0) in enumerate((((0, 0, -.02), .23, 1.0), ((s * .05, .02, .05), .16, .80), ((-s * .045, .03, .03), .15, .62))):
            pts = [W_ + np.array(off) + [0, .10, -.05]] + [np.array(rig.J["ribbon_%s_%d" % (k, i + 1)]) * [1, 1, 1] + np.array(off) + [0, -.10 * l0 - (1 - l0) * -.2 * i, 0] for i in range(NR)]
            w = [lo] + [{"ribbon_%s_%d" % (k, i + 1): 1.0} for i in range(NR)]
            tip = pts[-1] + [0, -.14, -.02]
            c = [ASH_L, ASH, dk(ASH, .1)][q]
            blade(S, pts + [tip], [wd * x for x in (.7, 1.0, .95, .8, .62, .42, 0)], np.array([s * (1 if q != 2 else -1), 0, -.35 if q == 0 else .4]), [c, c, dk(c, .05), mix(c, RIM, .15), mix(c, RIM, .35), mix(c, RIM, .65)], w + [w[-1]], .08, under=ASH_D)
    # ---- rags that only exist while it is in pieces
    for i in range(RAGS):
        l = .22 + .10 * (i % 3)
        leaf(S, (0, 1.5 + l / 2, 0), (.1, -1, .05), l, .13 + .03 * (i % 2), (0, .1, 1), (ASH, ASH_L, ASH_D, RUST if i == 7 else ASH)[i % 4], {"rag_%d" % (i + 1): 1.0}, .22, curl=.25, bend=.2 * (-1) ** i, tip=mix(ASH, RIM, .5))
    return S


# ------------------------------------------------------------------ motion
SIDES = (("l", 1), ("r", -1))


def arm(k, fwd=0, out=0, elbow=0, turn=0, wrist=0, inn=0):
    """fwd raises the arm forward, out to the side, elbow bends the forearm forward, inn turns the raised arm to the middle."""
    s = 1 if k == "l" else -1
    return {"upper_arm_%s.pitch" % k: -fwd, "upper_arm_%s.roll" % k: s * out, "upper_arm_%s.yaw" % k: -s * inn, "lower_arm_%s.pitch" % k: -elbow, "lower_arm_%s.yaw" % k: -s * turn, "hand_%s.pitch" % k: -wrist}


def arms(**k):
    return dict(arm("l", **k), **arm("r", **k))


def chain(o, stem, n, back, side=0, twist=0, amp=(2, 7), C=None, ph=0.0, h=1, lag=.13, first=1.0):
    """Lets a chain stream: `back` and `side` are the total angles, spread over its bones; a wave runs down it that grows towards the end."""
    for i in range(n):
        g = (first if i == 0 else (1.0 + (1 - first) / (n - 1))) / n
        a = amp[0] + (amp[1] - amp[0]) * i / (n - 1)
        w = a * C(ph + lag * i, h) + .35 * a * C(ph * 1.7 + lag * 1.4 * i, h + 1) if C else 0
        v = .6 * a * C(ph + .31 + lag * i, h) if C else 0
        b = "%s_%d" % (stem, i + 1)
        o[b + ".pitch"] = o.get(b + ".pitch", 0) + back * g + w
        o[b + ".roll"] = o.get(b + ".roll", 0) + side * g + v
        if twist:
            o[b + ".yaw"] = o.get(b + ".yaw", 0) + twist * g
    return o


def cloth(C=None, coat=(8, 6), flare=6, sleeve=22, tail=8, amp=1.0, h=1, rs=1.0):
    """The whole wardrobe at once. coat: how far the sides and the back stream; flare: sideways."""
    o = {}
    chain(o, "coat_l", NC, coat[0], flare, 0, (1.5 * amp, 7 * amp), C, .05, h, first=.55)
    chain(o, "coat_r", NC, coat[0], -flare, 0, (1.5 * amp, 7 * amp), C, .38, h, first=.55)
    chain(o, "coat_b", NC, coat[1], 0, 0, (2 * amp, 8 * amp), C, .70, h, first=.55)
    chain(o, "ribbon_l", NR, sleeve, 0, 0, (3 * amp, 9 * amp * rs), C, .20, h, .15)
    chain(o, "ribbon_r", NR, sleeve, 0, 0, (3 * amp, 9 * amp * rs), C, .62, h, .15)
    chain(o, "tail", NT, tail, 0, 40, (2 * amp, 6 * amp), C, .5, h)
    return o


def build(path):
    rig = Free(bones())
    S = mesh(rig)
    lo = min(p[1] for p in S.v)
    C = {}
    gone = {"rag_%d.s" % (i + 1): .01 for i in range(RAGS)}
    REST = dict(arms(fwd=6, out=16, elbow=26, turn=6, wrist=10), **gone)

    def add(name, T, loop, f=None, keys=(), base=REST, **note):
        c = rig.clip(T, loop, f, keys, base)
        c["note"] = note
        C[name] = c

    # ---- hovering: the cloth breathes, the body rises and sinks, the mask does not take part. Once in a while the head is simply somewhere else.
    def hover(p, Q):
        b = 3.0 * Q(.2)
        o = {"body.y": .055 * Q(0) + .012 * Q(.3, 2), "body.x": .03 * Q(.25), "body.pitch": 3 + b, "chest.pitch": 2 + 1.5 * Q(.1), "body.yaw": 4 * Q(.5), "neck.pitch": 6 - b - 1.5 * Q(.1), "neck.yaw": -4 * Q(.5)}
        for k, s in SIDES:
            o["upper_arm_%s.roll" % k] = s * 5 * Q(.1 + .1 * (s > 0))
            o["lower_arm_%s.pitch" % k] = -5 * Q(.3 + .1 * (s > 0))
            o["hand_%s.pitch" % k] = -8 * Q(.42 + .1 * (s > 0))
        for q, v in cloth(Q, coat=(15, 18), sleeve=26, tail=14, amp=1.25).items():
            o[q] = o.get(q, 0) + v
        return o
    still = {"head.roll": 8, "head.yaw": 0, "head.pitch": 2}
    add("hover", 4.0, True, hover, [(0, still)] + dead(1.6, 1.75, still, {"head.roll": -13, "head.yaw": 16, "head.pitch": 4}) + dead(3.1, 3.35, {"head.roll": -13, "head.yaw": 16, "head.pitch": 4}, still) + [(4.0, still)])
    H0 = {k: float(np.atleast_1d(v)[0]) for k, v in hover(np.zeros(1), lambda ph, h=1: np.cos(-2 * np.pi * h * ph)).items()}
    B = dict(REST, **still)
    for k, v in H0.items():
        B[k] = B.get(k, 0) + v                          # frame 0 of hover: every one-shot starts and ends here

    # ---- 6 m/s: laid into the wind, sleeves far behind, nothing pushes it
    def drift(p, Q):
        o = {"body.y": -.10 + .035 * Q(0), "body.pitch": 44 + 2.0 * Q(.2), "chest.pitch": 12, "neck.pitch": -26 - 2.0 * Q(.2), "head.pitch": -18, "body.roll": 2.5 * Q(.3), "neck.roll": -2.5 * Q(.3), "head.roll": 6}
        for q, v in cloth(Q, coat=(34, 40), flare=9, sleeve=44, tail=46, amp=.9, h=2, rs=.8).items():
            o[q] = o.get(q, 0) + v
        return o
    add("drift", 1.6, True, drift, base=dict(gone, **arms(fwd=-34, out=20, elbow=8, wrist=-10)), speed=6.0)

    # ---- round and round you: it leans in, one hand trails low on your side, and the mask never leaves you
    for name, s in (("circle_l", 1), ("circle_r", -1)):
        near, far = ("l", "r") if s > 0 else ("r", "l")

        def circle(p, Q, s=s):
            o = {"body.y": -.04 + .04 * Q(0), "body.pitch": 24, "body.roll": -s * (20 + 2 * Q(.2)), "chest.pitch": 6, "chest.yaw": s * 20, "neck.yaw": s * 26, "neck.pitch": -10, "neck.roll": s * 12, "head.yaw": s * 34, "head.roll": s * 10, "head.pitch": -4}
            for q, v in cloth(Q, coat=(26, 30), flare=10, sleeve=34, tail=30, amp=.9, h=2, rs=.8).items():
                o[q] = o.get(q, 0) + v
            for i in range(NC):
                for st in ("coat_l", "coat_r", "coat_b"):
                    o["%s_%d.roll" % (st, i + 1)] += -s * 5
            return o
        add(name, 1.6, True, circle, base=dict(gone, **dict(arm(near, fwd=10, out=52, elbow=16, wrist=16), **arm(far, fwd=-26, out=26, elbow=10))), speed=5.0, centre="left" if s > 0 else "right")

    # ---- one-shots
    def go(name, T, keys, whip, **note):
        """keys on top of hover's first frame; whip: {stem: [(t, back, side)]} cloth that follows, each bone later than the one above."""
        t = np.minimum(np.arange(int(math.ceil(T * 30 - 1e-6)) + 1) / 30, T)
        end = note.pop("end", True)
        P = {}
        names = {n for _, d in keys for n in d}
        for n in names:
            kv = [(0, 0.0 if note.get("abs") is None else B.get(n, 0))] if keys[0][0] > 0 or n not in keys[0][1] else []
            kv += [(a, d[n]) for a, d in keys if n in d]
            if end and kv[-1][0] < T - 1e-6:
                kv.append((T, 0.0))
            P[n] = B.get(n, 0) + xf.pchip([a for a, _ in kv], [b for _, b in kv], t)
        ease = np.sin(np.pi * np.clip(t / T, 0, 1)) if end else np.minimum(1, t / T * 4)
        for st, kv in whip.items():
            n = {"r": NR, "c": NC, "t": NT}[st[0]]
            ts = [a for a, _, _ in kv]
            for i in range(n):
                u = t - .045 * i * ease
                b = "%s_%d" % (st, i + 1)
                for ax, c in ((".pitch", 1), (".roll", 2)):
                    P[b + ax] = P.get(b + ax, B.get(b + ax, 0)) + xf.pchip(ts, [k[c] for k in kv], u) / n * (.7 + .6 * i / (n - 1))
        base = {k: v for k, v in B.items() if k not in P}
        P.update({k: np.full(len(t), v) for k, v in base.items()})
        c = rig.pose(P, t, False)
        c["note"] = note
        C[name] = c

    def both(kv, flare=1):
        return {"coat_l": [(a, b, s) for a, b, s in kv], "coat_r": [(a, b, -s) for a, b, s in kv], "coat_b": [(a, b * 1.1, 0) for a, b, s in kv], "tail": [(a, b, 0) for a, b, s in kv]}
    # dive: it rises, opens its sleeves as wide as they go, hangs there; then it falls on you with both hands
    hi = dict({"body.y": .62, "body.z": -.30, "body.pitch": -26, "chest.pitch": -14, "neck.pitch": 26, "head.pitch": 14, "head.roll": -8}, **arms(fwd=24, out=92, elbow=8, wrist=-20))
    dv = dict({"body.y": -.42, "body.z": .55, "body.pitch": 62, "chest.pitch": 18, "neck.pitch": -36, "head.pitch": -30, "head.roll": -8}, **arms(fwd=158, out=-4, elbow=6, wrist=-10))
    go("dive", 1.0, [(0, {}), (.32, hi), (.42, dict(hi, **{"body.y": .66, "body.z": -.34})), (.62, dv), (.70, dict(dv, **{"body.y": -.44})), (1.0, {})],
       dict(both([(0, 0, 0), (.30, -26, 34), (.42, -20, 40), (.60, 74, 4), (.72, 60, 0), (1.0, 0, 0)]), ribbon_l=[(0, 0, 0), (.32, -30, -40), (.42, -20, -30), (.60, 60, 0), (.72, 40, 0), (1.0, 0, 0)], ribbon_r=[(0, 0, 0), (.32, -30, 40), (.42, -20, 30), (.60, 60, 0), (.72, 40, 0), (1.0, 0, 0)]), strike=.62, moves=[.42, .66], reach=1.53)
    # grab: the hands are already there; then they shut
    op = dict({"body.pitch": -12, "body.z": -.12, "chest.pitch": -6, "neck.pitch": 12}, **arms(fwd=40, out=44, elbow=40, wrist=-30))
    cl = dict({"body.pitch": 24, "body.z": .30, "body.y": -.12, "chest.pitch": 14, "neck.pitch": -22, "head.pitch": -14}, **arms(fwd=78, out=2, elbow=-12, wrist=-6, inn=4))
    sh = dict({"body.pitch": 20, "body.z": .24, "body.y": -.10, "chest.pitch": 14, "neck.pitch": -14, "head.roll": 14}, **arms(fwd=66, out=-4, elbow=30, wrist=46, inn=26))
    go("grab", .5, [(0, {}), (.12, op), (.22, cl), (.29, sh), (.36, sh), (.5, {})], dict(both([(0, 0, 0), (.12, -14, 12), (.24, 40, 2), (.36, 20, 0), (.5, 0, 0)]), ribbon_l=[(0, 0, 0), (.12, -20, 0), (.24, 30, 0), (.36, 10, 0), (.5, 0, 0)], ribbon_r=[(0, 0, 0), (.12, -20, 0), (.24, 30, 0), (.36, 10, 0), (.5, 0, 0)]), strike=.22, reach=1.17)
    # stagger: the blow goes through it. Everything is blown past it and it hangs there, mask askew
    st = dict({"body.y": .06, "body.z": -.40, "body.pitch": -30, "body.yaw": -22, "chest.pitch": 34, "neck.pitch": 14, "head.pitch": 26, "head.roll": -34, "mask.roll": 16, "mask.x": .012, "mask.z": .035}, **arms(fwd=74, out=30, elbow=-20, wrist=20))
    go("stagger", .6, [(0, {}), (.09, st), (.18, dict(st, **{"body.z": -.44})), (.32, dict(st, **{"body.z": -.44})), (.6, {})], dict(both([(0, 0, 0), (.10, -58, 16), (.20, -34, 22), (.32, -10, 12), (.6, 0, 0)]), ribbon_l=[(0, 0, 0), (.10, -70, 0), (.22, -40, 0), (.6, 0, 0)], ribbon_r=[(0, 0, 0), (.10, -70, 0), (.22, -40, 0), (.6, 0, 0)]))

    # ---- comes apart: seams give from below upwards, each piece turns away on its own; the mask is the last to fall
    def apart(name, T, order, u_of):
        """u_of(n, t): how far piece n is gone, 0 whole .. 1 away."""
        t = np.minimum(np.arange(int(math.ceil(T * 30 - 1e-6)) + 1) / 30, T)
        P = {k: np.full(len(t), v) for k, v in B.items()}
        rg = rnd(5)

        def piece(b, way, spin, k=1.0, stay=.35):
            u = u_of(b, t)
            for ax, v in zip("xyz", way):
                P["%s.%s" % (b, ax)] = P.get("%s.%s" % (b, ax), np.zeros(len(t))) + v * u ** 1.5
            for ax, v in zip(("yaw", "pitch", "roll"), spin):
                P["%s.%s" % (b, ax)] = P.get("%s.%s" % (b, ax), np.zeros(len(t))) + v * u ** 1.3
            P[b + ".s"] = np.maximum(k * (1 - xf.sm(stay, 1, u)), .01)
        piece("coat_l_1", (.85, .20, -.35), (50, 40, 60))
        piece("coat_r_1", (-.95, .42, -.25), (-60, 55, -50))
        piece("coat_b_1", (.10, .70, -1.05), (30, 95, 10))
        for n in ("coat_l", "coat_r", "coat_b"):
            for i in range(1, NC):
                u = u_of(n + "_1", t)
                P["%s_%d.pitch" % (n, i + 1)] = P["%s_%d.pitch" % (n, i + 1)] + 34 * u * math.sin(i * 2.0 + len(n))
                P["%s_%d.roll" % (n, i + 1)] = P["%s_%d.roll" % (n, i + 1)] + 30 * u * math.cos(i * 1.7)
        piece("mantle", (-.10, .62, -.75), (70, -80, 30))
        piece("tail_1", (0, -.35, .1), (220, 0, 0))
        piece("upper_arm_l", (.75, .34, .30), (40, -70, 60))
        piece("upper_arm_r", (-.70, .05, .42), (-50, -50, -70))
        piece("neck", (.05, .55, -.60), (30, -60, 20))
        # the mask hangs in the air without a hood, then drops; its bone sits in the neck's frame, so it is carried back out of it
        for i in range(RAGS):
            b = "rag_%d" % (i + 1)
            u = u_of(b, t)
            a = i * 2.4
            r = .30 + 1.25 * u
            P[b + ".x"], P[b + ".z"] = r * np.sin(a + 2.6 * u), r * np.cos(a + 2.6 * u) - .5 * u
            P[b + ".y"] = (-.75 + 1.5 * ((i * .37) % 1)) + .55 * np.sin(np.pi * .8 * u)
            P[b + ".yaw"], P[b + ".pitch"], P[b + ".roll"] = 400 * u + 40 * i, 260 * u * (1 if i % 2 else -1), 90 * u
            P[b + ".s"] = np.maximum(xf.sm(.02, .16, u) * (1 - xf.sm(.55, 1, u)), .01)
        c = rig.pose(P, t, False)
        # the mask: straight down in the world, whatever the hood does
        from beasts.kit import fk
        c2 = dict(c, scale={})
        G, X = fk(rig, c2)
        u = u_of("mask", t)
        w = (u > 0) * 1.0
        k = np.maximum(c["scale"].get("neck", np.ones((len(t), 3)))[:, :1], .01)
        i0 = int(np.argmax(u_of("neck", t) > 0)) if order > 0 else len(t) - 1 - int(np.argmax((u_of("neck", t) > 0)[::-1]))
        at0 = X["mask"][0 if order > 0 else -1]
        at = at0 + np.stack([.10 * u, -(at0[1] - .06) * u ** 2, .12 * u], 1)
        R = G["mask"][0 if order > 0 else -1] @ xf.ypr(60 * u, 70 * u, 40 * u)
        c["rot"]["mask"] = xf.T(G["head"]) @ R
        c["pos"]["mask"] = xf.mv(xf.T(G["head"]), at - X["head"]) / k
        c["scale"]["mask"] = np.repeat(np.maximum(1 - xf.sm(.72, 1, u), .01)[:, None], 3, 1) / k
        c["note"] = {}
        C[name] = c
    T1 = {"mantle": (.24, .82), "tail_1": (.0, .55), "coat_b_1": (.05, .70), "coat_l_1": (.10, .74), "coat_r_1": (.16, .80), "upper_arm_l": (.20, .80), "upper_arm_r": (.26, .84), "neck": (.30, .80), "mask": (.42, .90)}

    def u1(b, t):
        a, z = T1.get(b) or (.02 + .022 * int(b.split("_")[1]), .62 + .023 * int(b.split("_")[1]))
        return np.clip((t - a) / (z - a), 0, 1)
    apart("scatter", .9, 1, u1)
    T2 = {"mantle": (.40, .92), "tail_1": (.35, .80), "coat_b_1": (.20, .78), "coat_l_1": (.28, .86), "coat_r_1": (.34, .92), "upper_arm_l": (.42, .96), "upper_arm_r": (.46, 1.0), "neck": (.46, .98), "mask": (.66, 1.08)}

    def u2(b, t):
        a, z = T2.get(b) or (.0 + .018 * int(b.split("_")[1]), .66 + .03 * int(b.split("_")[1]))
        v = 1 - np.clip((t - a) / (z - a), 0, 1)
        return v
    apart("gather", 1.2, -1, u2)
    C["scatter"]["note"], C["gather"]["note"] = dict(ends="gone"), dict(starts="gone", whole=1.08)

    S.__class__ = Painted
    S.loose = {"rag_%d" % (i + 1) for i in range(RAGS)}
    top = max(p[1] for p in S.v)
    return pack(path, "drifter", S, rig, C, 7, dict(ao=True, dist=.28, rays=28, strength=.5, bias=.004, floor=.35), round(float(top - lo), 3), {
        "root": "on the ground below it; the longest rag hangs %.2f m above the snow in the rest pose" % lo, "scatter, gather": "scatter ends and gather begins with every part scaled to nothing", "dive": "the clip itself leans 0.55 m forward and comes back; the root travels between `moves`",
        "circle_l": "flies forward along a circle to its left with the head turned to the centre; circle_r is the mirror", "rag_*": "loose rags, scaled to nothing except in scatter and gather"}, var=.05, top=.12)
