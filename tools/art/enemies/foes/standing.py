"""The Still Ones on the move: what `sentinel` and `warden` do once they have noticed someone.

They were asked to stand still for ever. So the body does as little as it can: the arms hang, the head never bobs, a turn runs at one pace
and stops dead, and a fall is the fall of a statue. Only the blow itself is fast. Called from chars/others.py through the style's `more`."""
import math
from types import SimpleNamespace
import numpy as np
from chars import xf, clips, clearance
from chars.sculpt import Sculpt, Cast, lin, lt, dk, mix, rnd
from beasts.kit import Clean
from .motion import base, dead, steps, shiver, bake, second_hand, Loose, FPS, TINY

SNOW, ICE, ICE_D = lin("#E9EDF6"), lin("#BFE3F2"), lin("#7FAFD2")
AWAKE = ("windup", "strike", "throw")              # old clips in which the frost has already come off


# ------------------------------------------------------------------ frost that has settled on them, and the blade it can become
def rime(S, rig, spots):
    """Cushions of settled frost on what the figure wears. spots: [(bone, parent, x, z, size x z, height, tilt, from)]; each lies on the first cloth below the height `from`."""
    from mathutils import Vector
    C = Cast(S)
    rg = rnd(17)
    out = {}
    for bone, par, x, z, sx, sz, h, tilt, y0 in spots:
        P = []
        for i in range(7):
            a = 2 * math.pi * i / 7 + rg.uniform(-.2, .2)
            P.append((x + math.cos(a) * sx * rg.uniform(.85, 1.15), z + math.sin(a) * sz * rg.uniform(.85, 1.15)))

        def top(px, pz):
            r = C.tree.ray_cast(Vector((px, y0, pz)), Vector((0, -1, 0)), 3)
            return None if r[0] is None else float(r[0][1])
        c = top(x, z)
        lo = []
        for px, pz in P:
            y = top(px, pz)
            k = tilt * math.hypot(px - x, pz - z)
            lo.append(min(max(y if y is not None else -9, c - k), c + k) - .006)
        ring = np.array([[p[0], y, p[1]] for p, y in zip(P, lo)])
        mid = np.array([x, c, z]) + (ring - [x, c, z]) * .72 + np.stack([[0, h * rg.uniform(.55, 1.0), 0] for _ in P])
        m = Sculpt()
        a, b = m.add_v(ring), m.add_v(mid)
        e = m.add_v([[x, c + h * 1.05, z]])
        u = m.add_v([[x, min(lo) - .004, z]])
        for i in range(7):
            j = (i + 1) % 7
            m.add_f([a + i, a + j, b + j, b + i], mix(SNOW, ICE, .45 + .2 * (i % 2)))
            m.add_f([b + i, b + j, e], SNOW)
            m.add_f([a + j, a + i, u], ICE_D)
        m._outward(0)
        m.weigh(0, {bone: 1.0})
        S.add(m)
        out[bone] = (par, (x, c, z), None)
    return out


def ears(S, o, H, col=lin("#8D93A8"), s=.88, z=0.0):
    """The Listeners' long ears: they come out just behind the rim of the hood and lie back. o, H: origin and height of the head."""
    for k in (1, -1):
        q = lambda x, y, z_: o + np.array([k * x * s, .5 + (y - .5) * s, z_ + z]) * H
        S.clump([q(.46, .46, .40), q(.74, .60, .33), q(1.02, .80, .16), q(1.40, 1.08, -.14)], [.17 * H * s, .27 * H * s, .20 * H * s, 0], [.05 * H, .055 * H, .035 * H, 0], (k * .35, -.25, 1.0), col, {"head": 1.0}, col2=dk(col, .16))


def ice_blade(S, rig, bone, l0, l1, wd, em=.80):
    """A blade of ice that grows along the forearm out past the fist. It is built in the socket's frame: +Z leaves the hand."""
    m = Sculpt()
    for sg, c, c2 in ((1, lin("#D6F1FB"), ICE), (-1, ICE, ICE_D)):
        m.clump([[0, .014, -l0], [0, .040, l1 * .18], [0, .028, l1 * .62], [0, -.030, l1]], [.050, wd, wd * .74, 0], [.020, .024, .018, 0], (sg, 0, 0), c, col2=c2)
    for z, d, l in ((-.02, 1, .15), (.10, -1, .12)):
        m.clump([[0, .02 * d, z], [0, .055 * d, z + l * .55], [0, .060 * d, z + l]], [.030, .026, 0], [.012, .010, 0], (1, 0, 0), ICE_D)
    m.f = [(a, b, [em] * len(e), d) for a, b, e, d in m.f]
    S.add(m, rig.R["hand_socket_r"], rig.J["hand_socket_r"], {bone: 1.0})
    return {bone: ("hand_socket_r", rig.J["hand_socket_r"], rig.R["hand_socket_r"])}


def grow(c, b, t0, t1, off=None):
    """Scale of a part that forms between t0 and t1 and, if told, melts between off[0] and off[1]."""
    k = xf.sm(t0, t1, c["t"]) if t1 > t0 else np.ones(len(c["t"]))
    if off:
        k = k * (1 - xf.sm(off[0], off[1], c["t"]))
    c["scale"][b] = np.repeat(np.maximum(k, TINY)[:, None], 3, 1)


class Painted(Clean):
    """Even planes instead of smudges, and what comes and goes throws no shadow on the cloth."""
    loose = ()

    def bake(self, **k):
        both = []
        for on in (False, True):
            m = Clean()
            m.v, m.w = self.v, self.w
            m.f = [f for f in self.f if (next(iter(self.w[f[0][0]])) in self.loose) == on]
            both.append(m.bake(**k))
        n = len(both[0][0])
        a, b = both
        return tuple(np.concatenate([a[i], b[i]]) for i in range(3)) + (np.concatenate([a[3], b[3] + n]), a[4] + b[4])


# ------------------------------------------------------------------ shared
class Actor:
    def __init__(self, rig, S, st):
        self.rig, self.S, self.st = rig, S, st
        self.R = base(st)
        self.C = {}

    def key(self, T, keys, loop=False, lag=.4, **over):
        b = dict(self.R)
        b.update(clips.ex({k.replace("__", "."): v for k, v in over.items()}))
        return clips.keyed(T, keys, b, loop, lag)

    def foot(self, k):
        s = "foot_%s." % k
        return {n: self.R.get(s + n, 0.0) for n in ("x", "z", "yaw", "pitch")}

    def add(self, name, clip, drop=True, flat=False, body=(), **note):
        """body: 'settle' lifts the lowest part of the body onto the snow; flat: the cloth was laid by hand."""
        c = bake(self.rig, clip, drop)
        if not flat:
            clearance.clear(self.rig, self.S, {name: c})
        if body:
            on = [i for i, w in enumerate(self.S.w) if max(w, key=w.get) != "hand_socket_r"]      # the lance may dig into the snow, the body may not be lifted by it
            clips.settle(self.rig, SimpleNamespace(v=[self.S.v[i] for i in on], w=[self.S.w[i] for i in on]), {name: c}, (name,))
        c["note"] = note
        self.C[name] = c
        return c

    def topple(self, P, t, ang):
        """Falls backwards about the heels, straight as a board. ang: degrees from upright per frame."""
        r = self.rig
        heel = np.array([0, 0, r.d["heel"]])
        v = xf.mv(xf.rx(-ang), r.J["hips"] - heel) + heel - r.J["hips"]
        P["hips.pitch"] = -ang
        P["hips.y"], P["hips.z"] = v[:, 1] / r.L, v[:, 2] / r.L
        for k in "lr":
            P["leg_%s.ik" % k] = np.zeros(P.F)
            for n in ("swing", "knee", "ankle", "abd"):
                P["leg_%s.%s" % (k, n)] = P.g("leg_%s.%s" % (k, n))
        return P


    def sidestep(self, far, dip, **over):
        """Both ways. `far` metres to the side between .05 and .39 s, eased; the feet come down where the body is going to be."""
        R = self.R
        for name, s in (("sidestep_l", 1), ("sidestep_r", -1)):
            P, t, lp = self.key(.45, [(0, {}), (.09, {"h.y": dip[0]}), (.24, {"h.y": dip[1]}), (.38, {"h.y": dip[2]}), (.45, {"h.y": R["hips.y"]})], lag=0, **over)
            far_ = far / self.rig.L
            way = far_ * xf.sm(.05, .39, t)
            a, b = ("l", "r") if s > 0 else ("r", "l")
            for k, t0, t1, sg in ((a, .03, .29, 1), (b, .13, .39, -1)):
                u = np.clip((t - t0) / (t1 - t0), 0, 1)
                P["foot_%s.x" % k] = R["foot_%s.x" % k] + sg * (far_ * xf.sm(t0, t1, t) - way)
                P["foot_%s.y" % k] = .10 * np.sin(np.pi * u)
                P["foot_%s.pitch" % k] = -18 * np.sin(np.pi * u)
            P["wind.x"] = P["wind.x"] - s * 6 * np.sin(np.pi * np.clip((t - .02) / .40, 0, 1))
            lap(P, .8 * xf.sm(0, .12, t) * xf.sm(.45, .33, t), 6, 0)
            lean = np.sin(np.pi * np.clip(t / .45, 0, 1))
            P["chest.roll"], P["head.roll"] = -s * 5 * lean, -s * 9 * lean             # leans the wrong way, a little
            self.add(name, (P, t, lp), travel=[s * far, .05, .39])


STILL_ARMS = ("swing", "elbow", "abd", "twist", "hflex", "hdev", "shfwd", "shup")


def hold(P, k, **v):
    """Freezes an arm: the gait may not move it."""
    for n in STILL_ARMS:
        P["arm_%s.%s" % (k, n)] = np.full(P.F, float(v.get(n, 0)))


def lap(P, w=1.0, back=20, back2=8):
    """The front of a long skirt lies along the thigh and drops from the knee, instead of standing out like a board."""
    P["coat.set"] = np.zeros(P.F) + w
    P["coat.lap"] = np.ones(P.F)
    P["coat.back"], P["coat.back2"] = np.zeros(P.F) + back, np.zeros(P.F) + back2


def still(P, *names, to=0.0):
    for n in names:
        P[n] = np.full(P.F, float(to))


# ------------------------------------------------------------------ sentinel
def sentinel(rig, S, st, loose):
    A = Actor(rig, S, st)
    R = A.R
    g = dict(R)
    # ---- unseen: low, long, silent. The feet hardly touch, nothing above the knees moves at all.
    P, t, lp = clips.gait(rig, st, 6.4, 22, .23, base=dict(g, **{"hips.y": -.17}), stance=((0, -14), (.3, -9), (.6, -16), (1, -60)), lift=(.26, .20, .0), fsw=-78, bob=.004, sway=0, hyaw=5, cyaw=0, lean=26, clean=13, roll=0, track=.85, mid=.02, k1=.45, k2=.30)
    still(P, "spine.yaw", "chest.yaw", "spine.roll", "chest.roll", "gaze.yaw", "gaze.roll", "hips.roll")
    P["spine.yaw"] = -P.g("hips.yaw")
    still(P, "gaze.pitch", to=3)
    still(P, "head.stab", to=1)
    for k in "lr":
        hold(P, k, swing=-30, elbow=5, abd=7, twist=16, hflex=8, shfwd=-6)
    P["wind.z"], P["wind.y"] = P["wind.z"] - 2.5, np.full(P.F, 1.4)
    lap(P, 1, 58, 14)
    A.add("stalk", (P, t, lp), "const", speed=6.4)
    # ---- awake: bolt upright, quick small steps under a body that does not take part, the head a little on one side
    P, t, lp = clips.gait(rig, st, 5.2, 12, .34, base=dict(g, **{"hips.y": -.045}), stance=((0, 2), (.25, 0), (.55, -8), (1, -52)), lift=(.20, .16, .02), fsw=-66, bob=.004, sway=.004, hyaw=6, cyaw=0, lean=2, clean=1, roll=0, track=.7, mid=-.02)
    still(P, "chest.yaw", "spine.roll", "chest.roll", "hips.roll")
    P["spine.yaw"] = -P.g("hips.yaw")
    still(P, "gaze.pitch", to=5), still(P, "gaze.yaw", to=0), still(P, "gaze.roll", to=15), still(P, "head.stab", to=1)
    hold(P, "l", swing=-3, elbow=3, abd=6, twist=16, hflex=4)
    hold(P, "r", swing=-10, elbow=6, abd=15, twist=6, hflex=-6)
    lap(P, .8, 26, 6)
    A.add("chase", (P, t, lp), "const", speed=5.2)

    # ---- the head turns on a body that stays where it is, at one pace, well past the shoulder, and stops as if switched off
    q = lambda y, r=0, p=4: {"head.yaw": .70 * y, "neck.yaw": .30 * y, "head.roll": r, "head.pitch": p}
    A.add("search", A.key(7.0, [(0, q(0))] + dead(.5, 2.5, q(0), q(-104)) + dead(3.2, 5.7, q(-104), q(118)) + dead(6.25, 6.55, q(118), q(0)) + [(7.0, q(0))], True, 0))
    # ---- listening: the ear goes down to the shoulder, corrects itself by a hair, then the other side
    e = lambda s, r=38, y=-14, p=12: {"head.roll": s * r * .72, "neck.roll": s * r * .28, "head.yaw": s * y, "head.pitch": p, "neck.pitch": 6, "chest.roll": s * 5, "spine.roll": s * 3, "chest.pitch": 7, "arm_l.abd": 20, "arm_l.hflex": -34, "arm_l.elbow": 14, "arm_l.swing": 12, "arm_l.twist": -30}
    A.add("listen", A.key(6.0, [(0, e(1))] + dead(1.5, 1.6, e(1), e(1, 46, -20, 14)) + dead(2.7, 3.7, e(1, 46, -20, 14), e(-1)) + dead(4.5, 4.6, e(-1), e(-1, 45, -22, 15)) + dead(5.4, 6.0, e(-1, 45, -22, 15), e(1)), True, 0))

    # ---- waking: it draws itself together, trembles, and is suddenly straight. The frost comes off in plates.
    P, t, lp = A.key(.9, [
        (0, {"h.y": -.008, "head.pitch": 12, "spine.pitch": 0, "chest.pitch": 0, "neck.pitch": 2, "aB.abd": 5, "aB.elbow": 8, "aB.shup": 0, "aB.swing": 0}),
        (.16, {"h.y": -.075, "spine.pitch": 9, "chest.pitch": 13, "neck.pitch": 8, "head.pitch": 26, "aB.shup": 14, "aB.elbow": 26, "aB.swing": 10, "aB.abd": 3}),
        (.40, {"h.y": -.085, "spine.pitch": 10, "chest.pitch": 14, "neck.pitch": 9, "head.pitch": 28, "aB.shup": 16, "aB.elbow": 28, "aB.swing": 12}),
        (.52, {"h.y": .004, "spine.pitch": -8, "chest.pitch": -13, "neck.pitch": -6, "head.pitch": -14, "aB.shup": 2, "aB.elbow": 4, "aB.swing": -20, "aB.abd": 20, "head.roll": 0}),
        (.66, {"h.y": .004, "spine.pitch": -7, "chest.pitch": -11, "head.pitch": -12, "aB.swing": -18, "aB.abd": 19, "head.roll": 0}),
        (.80, {"h.y": -.008, "spine.pitch": 0, "chest.pitch": 0, "neck.pitch": 2, "head.pitch": 2, "head.roll": 14, "aB.abd": 6, "aB.swing": -2, "aB.elbow": 6}),
        (.9, {"head.pitch": 2, "head.roll": 14, "aB.shup": 0})], lag=.2)
    shiver(P, t, .14, .46, {"head.yaw": 3.5, "chest.roll": 1.6, "spine.roll": 1.2, "arm_l.abd": 2.5, "arm_r.abd": 2.5})
    c = A.add("wake", (P, t, lp), stands=.52)

    # ---- the single heavy cut: ice grows out of the sleeve while it turns away from you, then the whole body goes with the arm
    cR = {"fR": A.foot("r"), "fL": A.foot("l")}
    up = {"h.yaw": -44, "spine.yaw": -16, "chest.yaw": -30, "h.y": -.05, "h.z": -.05, "h.pitch": -5, "spine.pitch": -6, "chest.pitch": -10, "aR.swing": 158, "aR.abd": 34, "aR.elbow": 46, "aR.twist": -10, "aR.shup": 18, "aL.swing": 46, "aL.abd": 12, "aL.elbow": 30, "gaze.pitch": 6, "gaze.roll": 0}
    low = {"h.yaw": 20, "spine.yaw": 9, "chest.yaw": 20, "h.y": -.20, "h.z": .15, "h.pitch": 20, "spine.pitch": 15, "chest.pitch": 20, "aR.swing": 84, "aR.abd": -22, "aR.elbow": 6, "aR.twist": 10, "aR.shup": -4, "aL.swing": -46, "aL.abd": 26, "aL.elbow": 20, "gaze.pitch": 10}
    P, t, lp = A.key(.75, [
        (0, {}), (.05, {"h.yaw": 3, "chest.yaw": 4}),
        (.26, up), (.365, dict(up, **{"chest.yaw": -33, "aR.elbow": 54, "h.z": -.06})),
        (.455, {"h.yaw": 8, "spine.yaw": 4, "chest.yaw": 8, "h.y": -.15, "h.z": .10, "h.pitch": 13, "spine.pitch": 8, "chest.pitch": 10, "aR.swing": 118, "aR.abd": 0, "aR.elbow": 3, "aR.twist": 0, "aR.shup": 8, "aL.swing": -20, "aL.abd": 24}),
        (.52, low), (.62, dict(low, **{"h.y": -.215, "chest.pitch": 21})), (.75, dict(low, **{"h.y": -.19, "h.pitch": 18, "chest.pitch": 18}))], lag=.04)
    P["head.stab"] = xf.sm(0, .12, t)
    fl, fr = A.foot("l"), A.foot("r")
    steps(P, t, "l", fl, [(.34, .45, {"z": .30, "yaw": 4}, .06)])
    steps(P, t, "r", fr, [(.06, .24, {"z": -.20, "x": .06, "yaw": 44}, .06)])
    P["foot_r.pitch"] = P["foot_r.pitch"] - 34 * xf.sm(.40, .52, t)
    lap(P, xf.sm(.06, .30, t))
    A.add("cut_a", (P, t, lp), strike=.45, reach=2.0)
    # ---- and its answer: the same arm comes back up without a pause
    lo2 = dict(low, **{"h.y": -.19, "h.pitch": 18, "chest.pitch": 18})
    P, t, lp = A.key(.6, [
        (0, lo2),
        (.13, {"h.yaw": 32, "chest.yaw": 34, "h.y": -.23, "h.z": .12, "aR.swing": 52, "aR.abd": -44, "aR.elbow": 26, "aR.twist": 20}),
        (.18, {"h.yaw": 32, "chest.yaw": 35, "h.y": -.235, "aR.swing": 50, "aR.abd": -46, "aR.elbow": 30, "aR.twist": 22}),
        (.30, {"h.yaw": 0, "spine.yaw": -2, "chest.yaw": -4, "h.y": -.12, "h.z": .10, "h.pitch": 7, "spine.pitch": 3, "chest.pitch": 2, "aR.swing": 98, "aR.abd": 10, "aR.elbow": 3, "aR.twist": 0, "aR.shup": 8, "aL.swing": 6, "aL.abd": 20}),
        (.37, {"h.yaw": -26, "spine.yaw": -10, "chest.yaw": -30, "h.y": -.09, "h.z": .06, "h.pitch": 2, "spine.pitch": -3, "chest.pitch": -8, "aR.swing": 104, "aR.abd": 74, "aR.elbow": 8, "aR.shup": 14, "aL.swing": 24, "aL.elbow": 26}),
        (.45, {"h.yaw": -28, "chest.yaw": -32, "aR.swing": 104, "aR.abd": 80, "aR.elbow": 10}),
        (.6, {k: R.get(a, 0) for k, a in ((k, list(clips.ex({k: 0}))[0]) for k in low)})], lag=.12, head__stab=1)
    P["head.stab"] = 1 - xf.sm(.44, .6, t)
    steps(P, t, "l", dict(fl, z=.30, yaw=4), [(.44, .58, {"z": fl["z"], "yaw": fl["yaw"]}, .06)])
    steps(P, t, "r", dict(fr, z=-.20, x=.06, yaw=44, pitch=-34), [(.33, .46, {"z": fr["z"], "x": fr["x"], "yaw": fr["yaw"], "pitch": 0}, .05)])
    lap(P, 1 - xf.sm(.40, .60, t))
    A.add("cut_b", (P, t, lp), strike=.3, reach=2.0)

    # ---- the lunge: folds up until it is half as tall, is quite still, and then is simply where you were
    co = {"h.y": -.44, "h.z": -.12, "h.pitch": 46, "spine.pitch": 20, "chest.pitch": 14, "aB.swing": -58, "aB.abd": 16, "aB.elbow": 12, "aB.twist": 0, "aB.hflex": 0, "aB.shup": 10, "gaze.pitch": -4, "gaze.roll": 18, "lB.out": 14}
    fly = {"h.y": .0, "h.z": .10, "h.pitch": 70, "spine.pitch": 4, "chest.pitch": -4, "chest.yaw": 16, "spine.yaw": 8, "aR.swing": 168, "aR.abd": -4, "aR.elbow": 3, "aR.twist": 0, "aR.shup": 22, "aL.swing": -70, "aL.abd": 18, "gaze.roll": 0, "gaze.pitch": 0}
    ln = {"h.y": -.40, "h.z": .12, "h.pitch": 40, "spine.pitch": 18, "chest.pitch": 20, "chest.yaw": 22, "spine.yaw": 8, "aR.swing": 128, "aR.abd": -8, "aR.elbow": 5, "aR.shup": 4, "aL.swing": -56, "aL.abd": 34, "gaze.pitch": 6}
    P, t, lp = A.key(1.1, [
        (0, {}), (.42, co), (.60, dict(co, **{"h.y": -.455, "h.z": -.15})),
        (.68, fly), (.76, dict(fly, **{"h.y": .02, "h.pitch": 64, "aR.swing": 160})), (.81, {"h.y": -.02}), (.865, dict(ln, **{"aR.swing": 140})), (.91, ln), (.98, ln),
        (1.1, {"h.y": -.17, "h.z": .06, "h.pitch": 16, "spine.pitch": 7, "chest.pitch": 9, "chest.yaw": 8, "spine.yaw": 3, "aR.swing": 14, "aR.abd": 4, "aR.elbow": 8, "aL.swing": -14, "aL.abd": 10, "gaze.pitch": 5})], lag=.1)
    P["head.stab"] = xf.sm(0, .2, t)
    air = xf.sm(.60, .665, t) * xf.sm(.85, .78, t)
    steps(P, t, "l", fl, [(.10, .24, {"z": .16, "x": .08, "yaw": 16}, .05), (.62, .875, {"z": .34, "x": .02, "yaw": 2}, .30)])
    steps(P, t, "r", fr, [(.20, .34, {"z": -.18, "x": .08, "yaw": 24}, .05), (.60, .89, {"z": -.40, "x": .04, "yaw": 18, "pitch": -38}, .26)])
    for k, sw, kn in (("l", 16, 22), ("r", -8, 14)):              # the legs trail behind the body
        P["leg_%s.ik" % k] = 1 - air
        P["leg_%s.swing" % k], P["leg_%s.knee" % k], P["leg_%s.ankle" % k] = np.full(P.F, float(sw)), np.full(P.F, float(kn)), np.full(P.F, -48.0)
    lap(P, xf.sm(.05, .30, t) * xf.sm(1.1, .95, t), 30 + 20 * air)
    P["wind.z"] = P["wind.z"] - 15 * xf.sm(.60, .64, t) * xf.sm(.88, .82, t)
    A.add("lunge", (P, t, lp), strike=.85, moves=[.6, .85], reach=2.2)

    # ---- a hit it cannot ignore. Even this it stops in the middle of.
    P, t, lp = A.key(.6, [
        (0, {}),
        (.07, {"h.y": -.09, "h.z": -.14, "h.pitch": -10, "h.yaw": -14, "spine.pitch": -10, "chest.pitch": -20, "chest.yaw": -26, "chest.roll": 8, "neck.pitch": 10, "head.pitch": 26, "head.roll": -16, "aR.swing": -34, "aR.abd": 52, "aL.swing": 40, "aL.abd": 40, "aB.elbow": 30, "aB.shup": 10}),
        (.17, {"h.y": -.13, "h.z": -.20, "h.pitch": 4, "spine.pitch": 8, "chest.pitch": 12, "chest.yaw": -20, "head.pitch": 34, "head.roll": -22, "aR.swing": -10, "aR.abd": 34, "aL.swing": 18, "aL.abd": 26}),
        (.24, {"h.y": -.13, "h.z": -.20, "h.pitch": 4, "chest.pitch": 12, "head.roll": -24, "chest.yaw": -20}), (.38, {"h.y": -.13, "h.z": -.20, "h.pitch": 4, "chest.pitch": 12, "head.roll": -24, "chest.yaw": -20, "aR.swing": -8, "aR.abd": 30, "aL.swing": 14, "aL.abd": 22}),
        (.6, {n: R.get(n, 0) for n in ("hips.y", "hips.z", "hips.pitch", "hips.yaw", "spine.pitch", "chest.pitch", "chest.yaw", "chest.roll", "neck.pitch", "head.pitch", "head.roll", "arm_r.swing", "arm_r.abd", "arm_l.swing", "arm_l.abd", "arm_l.elbow", "arm_r.elbow", "arm_l.shup", "arm_r.shup")})], lag=.1)
    steps(P, t, "r", fr, [(.03, .16, {"z": -.30, "x": .04, "yaw": 26}, .08), (.42, .57, dict(fr), .05)])
    A.add("stagger", (P, t, lp))

    # ---- it goes over like a statue, stiff from hood to heels; it gets up the same way, and that is worse
    lay = {"coat.set": 0, "coat.back": -11, "coat.back2": 0, "coat.side": -4, "coat.fwd": 6, "coat.side2": 0, "coat.fwd2": -4}
    f0 = dict(clips.ex({"aB.abd": 5, "aB.swing": 0, "aB.elbow": 8}))
    P, t, lp = A.key(.8, [(0, dict(f0, **{"chest.pitch": 0, "spine.pitch": 0, "head.pitch": 12, "coat.set": 0})), (.06, {"chest.pitch": -9, "spine.pitch": -5, "head.pitch": 20, "aB.abd": 12, "aB.swing": 14}), (.20, {"chest.pitch": 0, "spine.pitch": 0, "head.pitch": 10, "aB.abd": 7, "aB.swing": 4, "coat.set": .3}),
                          (.44, {"aB.elbow": 6, "coat.set": 1}), (.50, {"head.pitch": 2, "neck.pitch": -2, "aB.abd": 11}), (.60, {"head.pitch": 7, "neck.pitch": 0, "aB.abd": 14}), (.8, {"head.pitch": 7, "aB.abd": 14, "coat.set": 1})], lag=0, **{k: v for k, v in lay.items()})
    fall = 90 * np.clip(t / .46, 0, 1) ** 2.1
    fall = fall - 5.0 * np.sin(np.pi * np.clip((t - .46) / .14, 0, 1)) - 1.2 * np.sin(np.pi * np.clip((t - .60) / .10, 0, 1))
    A.topple(P, t, fall)
    P["wind.y"], P["wind.z"] = 5 * np.sin(np.pi * np.clip(t / .5, 0, 1)), P["wind.z"] + 5 * np.sin(np.pi * np.clip(t / .5, 0, 1))
    A.add("knockdown", (P, t, lp), False, flat=True, body=True, lands=.46)
    P, t, lp = A.key(1.1, [(0, dict(f0, **{"head.pitch": 7, "aB.abd": 14, "coat.set": 1})), (.12, {"head.pitch": 7, "aB.abd": 14}), (.40, {"aB.abd": 8, "head.pitch": 22, "coat.set": 1}), (.80, {"coat.set": .5, "aB.abd": 5}), (.92, {"head.pitch": 14, "coat.set": 0}), (1.1, dict(f0, **{"head.pitch": 12}))], lag=0, **lay)
    A.topple(P, t, 90 * (1 - np.interp(t, [0, .10, .16, .80, .90, 1.1], [0, 0, .015, .90, 1, 1])))
    c = A.add("get_up", (P, t, lp), False, flat=True, body=True)

    # ---- the sidestep: the body is carried across upright, only the cloak is late
    A.sidestep(1.2, (-.07, -.085, -.03))
    return A


def finish_sentinel(A, loose, cl):
    loose.attach(cl)
    ri = [b for b in loose.parts if b.startswith("rime")]
    C = A.C
    for i, b in enumerate(ri):
        s = 1 if b.endswith("_l") else (-1 if b.endswith("_r") else 0)
        loose.crack(C["wake"], b, .44 + .025 * i, (s * 1.3 + .2, 1.5, -.9 if "back" in b or "hood" in b else 1.0), (260 * (1 if i % 2 else -1), 60, 120 * s), dt=.40)
        for n in ("chase", "cut_a", "cut_b", "lunge", "sidestep_l", "sidestep_r", "knockdown", "get_up", "stagger") + AWAKE:
            if n in cl:
                cl[n]["scale"][b] = np.full((len(cl[n]["t"]), 3), TINY)
    for n, a in (("cut_a", (.06, .32)), ("cut_b", (0, 0, (.44, .58))), ("lunge", (.16, .50, (.98, 1.08))), ("windup", (.12, .60)), ("strike", (0, 0, (.27, .35)))):
        if n in cl:
            grow(cl[n], "blade", *a)


# ------------------------------------------------------------------ warden
def warden(rig, S, st, loose):
    A = Actor(rig, S, st)
    R = A.R
    fl, fr = A.foot("l"), A.foot("r")
    g = dict(R)
    d = rig.d

    def lance(P, pitch, yaw=0, w=1):
        P["lance.w"] = np.full(P.F, float(w)) if np.isscalar(w) else w
        P["lance.pitch"], P["lance.yaw"] = np.zeros(P.F) + pitch, np.zeros(P.F) + yaw
    CARRY = {k: v for k, v in R.items() if k.startswith("arm_r.")}
    # ---- a heavy tread: the body drops onto each foot, the head stays level, the lance never stops pointing at the sky
    P, t, lp = clips.gait(rig, st, 2.2, 26, .58, base=dict(g, **{"hips.y": -.07}), stance=((0, 22), (.14, 0), (.55, -2), (1, -44)), lift=(.16, .22, .05), fsw=-40, bob=.034, bobp=.16, sway=.045, hyaw=7, cyaw=5, lean=7, clean=7, roll=4, track=.35)
    c_ = lambda ph, h=1: np.cos(2 * np.pi * h * (np.arange(P.F) / (P.F - 1) - ph))
    for k, v in CARRY.items():
        P[k] = np.full(P.F, float(v))
    hold(P, "l", swing=2, elbow=12, abd=15, twist=12, hflex=10)
    P["arm_r.shup"], P["arm_l.shup"] = 3 - 5 * c_(.34, 2), 3 - 5 * c_(.34, 2)
    still(P, "head.stab", to=1), still(P, "gaze.pitch", to=4), still(P, "gaze.roll", to=0)
    lance(P, 5 + 1.5 * c_(.4, 2), 20)
    A.add("stalk", (P, t, lp), "const", speed=2.2)
    # ---- awake: the lance comes down level and the pace does not hurry
    P, t, lp = clips.gait(rig, st, 2.6, 22, .54, base=dict(g, **{"hips.y": -.10}), stance=((0, 18), (.14, 0), (.5, -3), (1, -48)), lift=(.20, .24, .05), fsw=-48, bob=.030, bobp=.14, sway=.035, hyaw=9, cyaw=4, lean=13, clean=11, roll=3, track=.45)
    c_ = lambda ph, h=1: np.cos(2 * np.pi * h * (np.arange(P.F) / (P.F - 1) - ph))
    hold(P, "r", swing=6, elbow=62, abd=20, twist=-4, hdev=0)
    hold(P, "l", swing=14, elbow=44, abd=24, twist=16, hflex=-10)
    P["arm_r.shup"], P["arm_l.shup"] = 4 - 3 * c_(.34, 2), 4 - 3 * c_(.34, 2)
    still(P, "head.stab", to=1), still(P, "gaze.pitch", to=6), still(P, "gaze.roll", to=9)
    lance(P, 76 + 2 * c_(.4, 2), 6)
    A.add("chase", (P, t, lp), "const", speed=2.6)

    up = {"lance.w": 1, "lance.pitch": 2, "lance.yaw": 0}
    q = lambda y, r=0, p=2: {"head.yaw": .70 * y, "neck.yaw": .30 * y, "head.roll": r, "head.pitch": p}
    A.add("search", A.key(8.0, [(0, q(0))] + dead(.6, 3.0, q(0), q(98)) + dead(3.7, 6.6, q(98), q(-112)) + dead(7.2, 7.6, q(-112), q(0)) + [(8.0, q(0))], True, 0, **{k: v for k, v in up.items()}))
    # ---- listening: stands the lance in the snow and lays its head against the shaft
    ls = {"h.x": .02, "h.y": -.05, "h.pitch": 5, "spine.pitch": 7, "chest.pitch": 9, "chest.roll": -7, "spine.roll": -4, "neck.pitch": 6, "neck.roll": 12, "head.roll": 26, "head.pitch": 14, "head.yaw": 12, "aR.swing": 34, "aR.abd": 16, "aR.elbow": 76, "aL.abd": 24, "aL.hflex": -30, "aL.elbow": 20, "aL.swing": 14, "aL.twist": -20, "lance.pitch": 1}
    l2, l3 = dict(ls, **{"head.roll": 34, "head.pitch": 17}), dict(ls, **{"head.roll": 20, "head.yaw": -26, "neck.roll": 14, "head.pitch": 20})
    A.add("listen", A.key(6.5, [(0, ls)] + dead(1.7, 1.82, ls, l2) + dead(3.0, 3.9, l2, l3) + dead(5.6, 6.2, l3, ls) + [(6.5, ls)], True, 0, **up))

    P, t, lp = A.key(.9, [
        (0, {"h.y": R["hips.y"], "head.pitch": 6, "aB.shup": 0, "aL.elbow": 20}),
        (.17, {"h.y": -.12, "spine.pitch": 9, "chest.pitch": 13, "neck.pitch": 8, "head.pitch": 26, "aB.shup": 14, "aL.elbow": 34, "aL.swing": 10}),
        (.42, {"h.y": -.13, "spine.pitch": 10, "chest.pitch": 14, "neck.pitch": 8, "head.pitch": 27, "aB.shup": 16, "aR.elbow": 84}),
        (.56, {"h.y": .0, "h.x": R["hips.x"], "spine.pitch": -8, "chest.pitch": -13, "neck.pitch": -5, "head.pitch": -14, "aB.shup": 2, "aL.elbow": 6, "aL.swing": -20, "aL.abd": 30, "aR.abd": 36, "aR.elbow": 66}),
        (.70, {"spine.pitch": -7, "chest.pitch": -11, "head.pitch": -11, "aL.abd": 28}),
        (.9, {"h.y": R["hips.y"], "spine.pitch": 0, "chest.pitch": 0, "neck.pitch": 2, "head.pitch": 2, "aL.swing": R["arm_l.swing"], "aL.abd": R["arm_l.abd"], "aL.elbow": R["arm_l.elbow"], "aR.abd": R["arm_r.abd"], "aR.elbow": R["arm_r.elbow"]})], lag=.2, **up)
    shiver(P, t, .15, .48, {"head.yaw": 3, "chest.roll": 1.6, "spine.roll": 1.2, "arm_l.abd": 2.5, "lance.pitch": 1.5})
    A.add("wake", (P, t, lp), stands=.56)

    # ---- fan: the lance is laid far back, waits, and comes round flat in one sweep; the three fly when it passes the front
    ba = {"h.yaw": -46, "spine.yaw": -18, "chest.yaw": -30, "h.y": -.12, "h.z": -.08, "h.pitch": -3, "chest.pitch": -5, "aR.swing": 14, "aR.abd": 82, "aR.elbow": 10, "aR.twist": -10, "aR.shup": 10, "aL.swing": 66, "aL.abd": 0, "aL.elbow": 20, "aL.twist": 0, "gaze.pitch": 4, "lance.pitch": 84, "lance.yaw": -142}
    P, t, lp = A.key(1.3, [
        (0, dict(up, **{"lance.yaw": -40})), (.12, {"h.yaw": 6, "chest.yaw": 8, "h.y": -.05, "lance.pitch": 10}),
        (.52, ba), (.72, dict(ba, **{"chest.yaw": -34, "lance.yaw": -150, "h.y": -.14})),
        (.90, {"h.yaw": 6, "spine.yaw": 4, "chest.yaw": 8, "h.y": -.16, "h.z": .10, "h.pitch": 9, "chest.pitch": 6, "aR.swing": 78, "aR.abd": 16, "aR.elbow": 6, "aL.swing": -10, "aL.abd": 40, "lance.yaw": 0, "lance.pitch": 88}),
        (1.0, {"h.yaw": 38, "spine.yaw": 14, "chest.yaw": 30, "h.y": -.17, "h.z": .12, "aR.swing": 74, "aR.abd": -34, "aR.elbow": 16, "aL.swing": -40, "aL.abd": 36, "lance.yaw": 96, "lance.pitch": 86}),
        (1.12, {"h.yaw": 40, "chest.yaw": 32, "h.y": -.165, "aR.abd": -36, "lance.yaw": 104, "lance.pitch": 84}),
        (1.3, {"h.yaw": 12, "spine.yaw": 4, "chest.yaw": 8, "h.y": -.07, "h.z": .03, "h.pitch": 2, "chest.pitch": 2, "aR.swing": 34, "aR.abd": 10, "aR.elbow": 60, "aL.swing": 0, "aL.abd": 16, "aL.elbow": 20, "lance.yaw": 40, "lance.pitch": 24})], lag=.12)
    P["head.stab"] = xf.sm(0, .2, t)
    steps(P, t, "r", fr, [(.10, .34, {"z": -.26, "x": .10, "yaw": 46}, .08)])
    steps(P, t, "l", fl, [(.70, .87, {"z": .28, "x": .08, "yaw": 0}, .09)])
    P["foot_r.pitch"] = P["foot_r.pitch"] - 26 * xf.sm(.84, 1.0, t) * xf.sm(1.3, 1.1, t)
    A.add("fan", (P, t, lp), strike=.9, sweep=[.78, 1.0], reach=2.9)

    # ---- the slam: both hands take the lance up as high as they go, and the butt goes into the ground. Ring of frost from there.
    hx, hz = -.12, .46
    P, t, lp = A.key(1.4, [
        (0, {"lance.pitch": 6}),
        (.14, {"h.y": -.10, "h.pitch": 6, "chest.pitch": 6}),
        (.50, {"h.y": .015, "h.z": -.05, "h.pitch": -6, "spine.pitch": -9, "chest.pitch": -14, "aB.shup": 24, "lance.pitch": -6, "gaze.pitch": -2}),
        (.80, {"h.y": .02, "h.z": -.06, "h.pitch": -7, "spine.pitch": -10, "chest.pitch": -16, "aB.shup": 27, "lance.pitch": -9, "gaze.pitch": -4}),
        (.95, {"h.y": -.36, "h.z": .02, "h.pitch": 24, "spine.pitch": 15, "chest.pitch": 14, "aB.shup": 2, "lance.pitch": 3, "gaze.pitch": 10}),
        (1.02, {"h.y": -.38, "h.pitch": 26, "chest.pitch": 16}), (1.16, {"h.y": -.37, "h.pitch": 25, "h.z": .02, "spine.pitch": 15, "chest.pitch": 15, "aB.shup": 2, "lance.pitch": 3}),
        (1.4, {"h.y": R["hips.y"], "h.z": 0, "h.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "aB.shup": 0, "lance.pitch": 6, "gaze.pitch": 5})], lag=.1, lance__w=1)
    P["head.stab"] = xf.sm(0, .2, t) * xf.sm(1.4, 1.2, t)
    ik = xf.sm(.04, .30, t) * xf.sm(1.40, 1.18, t)
    top, bot = 2.02, .80
    P["arm_r.ik"], P["arm_r.world"] = ik, np.ones(P.F)
    P["hand_r.x"] = np.full(P.F, -hx)
    P["hand_r.y"] = np.interp(t, [0, .10, .50, .80, .95, 1.4], [1.25, 1.25, 1, 1, 0, .30]) * 0 + xf.pchip([0, .10, .50, .80, .95, 1.16, 1.4], [1.30, 1.28, top, top + .03, bot, bot, 1.20], t)
    P["hand_r.z"] = xf.pchip([0, .50, .80, .95, 1.4], [.36, .20, .16, hz + .06, .40], t)
    P["hand_r.pitch"], P["hand_r.yaw"], P["hand_r.turn"] = np.full(P.F, 90.0), np.full(P.F, 40.0), np.full(P.F, 60.0)
    P["arm_r.pout"], P["arm_l.pout"] = np.full(P.F, 1.0), np.full(P.F, 1.0)
    steps(P, t, "l", fl, [(.10, .28, {"z": .10, "x": .14, "yaw": 20}, .06)])
    steps(P, t, "r", fr, [(.24, .42, {"z": -.08, "x": .16, "yaw": 24}, .06)])
    second_hand(rig, P, xf.sm(.16, .40, t) * xf.sm(1.34, 1.14, t), .32)
    A.add("ground_slam", (P, t, lp), strike=.95, reach=0.0)

    # ---- the horn at its belt: lifted slowly, one long breath, and every hood in the valley turns
    P, t, lp = A.key(1.6, [
        (0, {}), (.18, {"h.y": -.06, "spine.roll": -3, "chest.roll": -3, "head.pitch": 14, "chest.yaw": 6}),
        (.52, {"h.y": -.01, "spine.pitch": -6, "chest.pitch": -11, "spine.roll": 0, "chest.roll": 0, "neck.pitch": -6, "head.pitch": -8, "chest.yaw": 0, "aB.shup": 10}),
        (.66, {"h.y": -.03, "h.z": .05, "h.pitch": 4, "spine.pitch": -8, "chest.pitch": -10, "neck.pitch": -10, "head.pitch": -14, "aB.shup": 6}),
        (1.28, {"h.y": -.05, "h.z": .07, "h.pitch": 7, "spine.pitch": -2, "chest.pitch": 0, "neck.pitch": -9, "head.pitch": -12, "aB.shup": 0}),
        (1.6, {"h.y": R["hips.y"], "h.z": 0, "h.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "neck.pitch": 2, "head.pitch": 6, "aB.shup": 0})], lag=.2, **up)
    G, X = clips.evaluate(rig, P, FPS, False, None)[3:]
    belt = np.array([.215, d["belt_y"] if "belt_y" in d else 1.20, .10])
    lips = X["head"] + xf.mv(G["head"], np.array([.045, .045, .19]))
    w = np.interp(t, [0, .20, .52, 1.32, 1.58], [0, 0, 1, 1, 0])
    w = w * w * (3 - 2 * w)
    hb = X["hips"] + xf.mv(G["hips"], belt - rig.J["hips"])
    arc = np.sin(np.pi * w)[:, None] * np.array([.10, 0, .16])
    hp = hb * (1 - w)[:, None] + lips * w[:, None] + arc
    qb, qm = xf.ypr(10.0, 82.0, 0.0), G["head"] @ xf.ypr(14.0, 20.0, 0.0)
    hr = xf.blend(np.broadcast_to(G["hips"] @ qb, qm.shape), qm, w)
    grip = hp + xf.mv(hr, np.array([.03, -.005, .13]))
    P["arm_l.ik"], P["arm_l.world"] = xf.sm(.02, .20, t) * xf.sm(1.6, 1.44, t), np.ones(P.F)
    P["hand_l.x"], P["hand_l.y"], P["hand_l.z"] = grip[:, 0] + .03 * w, grip[:, 1] - .06 * w + .08 * (1 - w), grip[:, 2] - .02
    P["hand_l.pitch"], P["hand_l.yaw"], P["hand_l.turn"], P["hand_l.roll"] = 40 + 90 * w, 10 + 30 * w, 20 + 40 * w, 0 * t
    P["arm_l.pout"] = np.full(P.F, 1.2)
    c = A.add("horn", (P, t, lp), blows=[.66, 1.28])
    c["horn"] = (hr, hp)

    # ---- hurt
    back = {n: R.get(n, 0) for n in ("hips.x", "hips.y", "hips.z", "hips.pitch", "hips.yaw", "spine.pitch", "chest.pitch", "chest.yaw", "chest.roll", "neck.pitch", "head.pitch", "head.roll", "arm_r.swing", "arm_r.abd", "arm_r.elbow", "arm_l.swing", "arm_l.abd", "arm_l.elbow", "arm_l.shup", "arm_r.shup")}
    hv = {"h.y": -.15, "h.z": -.13, "h.pitch": 9, "spine.pitch": 12, "chest.pitch": 14, "chest.yaw": -16, "neck.pitch": 8, "head.pitch": 22, "head.roll": -16, "aL.swing": 26, "aL.abd": 22, "aL.elbow": 40, "aR.swing": 40, "aR.abd": 30, "aR.elbow": 60, "lance.pitch": 8, "lance.yaw": 0}
    P, t, lp = A.key(.6, [(0, dict(up)), (.08, {"h.y": -.08, "h.z": -.10, "h.pitch": -7, "h.yaw": -10, "spine.pitch": -8, "chest.pitch": -16, "chest.yaw": -20, "chest.roll": 6, "neck.pitch": 8, "head.pitch": 20, "aL.swing": 40, "aL.abd": 48, "aR.swing": 6, "aR.abd": 40, "aB.shup": 10, "lance.pitch": -16}),
                          (.20, hv), (.40, hv), (.6, dict(back, **up))], lag=.1)
    steps(P, t, "r", fr, [(.04, .18, {"z": -.26, "x": .08, "yaw": 34}, .07), (.42, .57, dict(fr), .05)])
    A.add("stagger", (P, t, lp))

    # ---- knocked down it sits first, then the rest of it goes over; it gets up from the waist, without its hands
    hh = lambda m: (m - rig.J["hips"][1]) / rig.L
    lay = {"coat.set": 0, "coat.back": -8, "coat.back2": 0, "coat.side": 10, "coat.fwd": 8, "coat.side2": 4, "coat.fwd2": 0}
    fl_ = {"h.pitch": -90, "h.y": hh(.17), "h.z": -.40, "spine.pitch": 0, "chest.pitch": 0, "neck.pitch": 4, "head.pitch": 10, "lL.swing": 14, "lL.knee": 22, "lL.ankle": -30, "lR.swing": 4, "lR.knee": 6, "lR.ankle": -34, "lL.abd": 10, "lR.abd": 8, "aL.swing": -6, "aL.abd": 48, "aL.elbow": 12, "aR.swing": -4, "aR.abd": 62, "aR.elbow": 14,
           "lance.pitch": 90, "lance.yaw": -158, "coat.set": 1}
    sit = {"h.pitch": -18, "h.y": hh(.17), "h.z": -.40, "spine.pitch": 10, "chest.pitch": 12, "lL.swing": 76, "lL.knee": 40, "lL.ankle": -10, "lR.swing": 70, "lR.knee": 26, "lR.ankle": -20, "lL.abd": 12, "lR.abd": 12}
    P, t, lp = A.key(.8, [
        (0, {"lL.ik": 1, "lR.ik": 1, "h.y": R["hips.y"], "h.z": 0, "h.pitch": 0, "lance.pitch": 6, "lance.yaw": 0, "lL.swing": 0, "lL.knee": 0, "lR.swing": 0, "lR.knee": 0, "lL.ankle": 0, "lR.ankle": 0}),
        (.08, {"h.pitch": -10, "chest.pitch": -14, "spine.pitch": -6, "h.y": -.10, "h.z": -.08, "aL.swing": 50, "aL.abd": 40, "aR.swing": 40, "aR.abd": 44, "head.pitch": 18, "lance.pitch": -20, "lB.ik": 1}),
        (.30, dict(sit, **{"lB.ik": 0, "h.pitch": -26, "chest.pitch": 14, "h.y": hh(.22), "h.z": -.38, "lance.pitch": 30, "lance.yaw": -120, "coat.set": .7, "head.pitch": 24})),
        (.36, {"h.y": hh(.17), "h.z": -.40, "h.pitch": -34}), (.52, dict(fl_, **{"head.pitch": 2, "h.pitch": -88})), (.60, {"head.pitch": 14, "h.pitch": -86}), (.68, {"h.pitch": -90, "head.pitch": 9}), (.8, fl_)], lag=.1, lance__w=1, **lay)
    A.add("knockdown", (P, t, lp), False, flat=True, body=True, lands=.52)
    P, t, lp = A.key(1.1, [(0, fl_), (.06, fl_)] + dead(.10, .46, {"h.pitch": -90, "spine.pitch": 0, "chest.pitch": 0, "head.pitch": 10}, {"h.pitch": -10, "spine.pitch": 12, "chest.pitch": 10, "head.pitch": 2}) + [
        (.46, {"aL.abd": 16, "aL.swing": 6, "aR.abd": 24, "aR.swing": 30, "aR.elbow": 70, "lance.pitch": 62, "lance.yaw": -30, "h.y": hh(.22), "h.z": -.40, "coat.set": 1}),
        (.68, {"h.y": hh(.46), "h.z": -.24, "lance.pitch": 40, "h.pitch": 26, "spine.pitch": 16, "chest.pitch": 14, "head.pitch": -20, "coat.set": .5}),
        (.92, {"h.y": -.10, "h.z": -.03, "h.pitch": 11, "spine.pitch": 7, "chest.pitch": 7, "head.pitch": -8, "coat.set": 0, "lance.pitch": 10, "lance.yaw": 0}),
        (1.1, dict({n: R.get(n, 0) for n in ("hips.y", "hips.z", "hips.pitch", "spine.pitch", "chest.pitch", "head.pitch", "arm_r.swing", "arm_r.abd", "arm_r.elbow", "arm_l.swing", "arm_l.abd", "arm_l.elbow")}, **{"lance.pitch": 6, "lance.yaw": 0}))], lag=.0, lance__w=1, **lay)
    # the heels stay where they lie while the trunk comes up, then they are drawn in under it one after the other
    steps(P, t, "l", dict(fl, z=.52, pitch=58), [(.24, .36, {"z": .40, "pitch": 10}, .02), (.44, .60, dict(fl), .06)])
    steps(P, t, "r", dict(fr, z=.55, pitch=62), [(.30, .42, {"z": .46, "pitch": 12}, .02), (.54, .72, dict(fr), .06)])
    P["leg_l.ik"], P["leg_r.ik"] = xf.sm(.03, .16, t), xf.sm(.03, .16, t)
    A.add("get_up", (P, t, lp), "smooth", flat=True, body=True)

    A.sidestep(1.0, (-.10, -.12, -.06), **up)
    return A


def finish_warden(A, loose, cl):
    loose.attach(cl)
    C = A.C
    ri = [b for b in loose.parts if b.startswith("rime")]
    for i, b in enumerate(ri):
        s = 1 if b.endswith("_l") else (-1 if b.endswith("_r") else 0)
        loose.crack(C["wake"], b, .47 + .025 * i, (s * 1.4 + .2, 1.6, -.9 if "back" in b or "hood" in b else 1.0), (240 * (1 if i % 2 else -1), 60, 120 * s), dt=.40)
        for n in ("chase", "fan", "ground_slam", "horn", "sidestep_l", "sidestep_r", "knockdown", "get_up", "stagger") + AWAKE:
            if n in cl:
                cl[n]["scale"][b] = np.full((len(cl[n]["t"]), 3), TINY)
    hr, hp = C["horn"].pop("horn")
    loose.put(C["horn"], "horn", hr @ loose.horn_rest.T, hp)


# ------------------------------------------------------------------ what chars/others.py calls
def dress(kind, rig, S):
    """Adds the parts that come and go to the finished figure. Returns the hook the registry runs once the common clips are baked."""
    if kind == "sentinel":
        parts = rime(S, rig, [("rime_hood", "head", .008, -.02, .118, .150, .034, .62, 3), ("rime_l", "shoulder_l", .205, -.035, .050, .080, .036, .95, 1.40), ("rime_r", "shoulder_r", -.200, -.015, .052, .085, .040, .95, 1.40)])
        ears(S, rig.J["head"] + np.array([0, -.022, .012]), .238, z=.13)
        parts.update(ice_blade(S, rig, "blade", .10, .74, .115))
        gone, act, fin = ("blade",), sentinel, finish_sentinel
    else:
        parts = rime(S, rig, [("rime_hood", "head", -.01, -.05, .125, .150, .036, .62, 3), ("rime_l", "shoulder_l", .235, -.085, .070, .085, .046, .9, 1.66), ("rime_r", "shoulder_r", -.235, -.080, .072, .090, .050, .9, 1.66)])
        ears(S, rig.J["head"] + np.array([0, -.022, .012]), .262, z=.09)
        gone, act, fin = (), warden, finish_warden
        parts.update(horn(S, rig))
    loose = Loose(rig, parts, gone)
    S.__class__ = Painted
    S.loose = set(parts)
    if kind == "warden":
        loose.horn_rest = xf.ypr(10.0, 82.0, 0.0)

    def more(rig_, S_, st, cl, only=None):
        A = act(rig, S, st, loose)
        cl.update(A.C)
        fin(A, loose, cl)
        if only:
            for n in [n for n in cl if n not in only]:
                del cl[n]
    return more


def horn(S, rig):
    """A curved horn with two bands of ice, hung at the left hip, mouthpiece at its origin, bell forward and up."""
    m = Sculpt()
    pts = [(0, 0, 0), (0, -.022, .08), (.004, -.030, .17), (.010, -.010, .26), (.018, .045, .335)]
    bone = lin("#B9A999")
    m.pole(pts, [.011, .017, .026, .037, .052], [dk(bone, .3), bone, bone, bone, lt(bone, .1)], 6)
    m.pole([(.0045, -.029, .155), (.006, -.027, .185)], [.031, .033], ICE_D, 6)
    m.pole([(.013, .012, .29), (.0155, .028, .312)], [.047, .050], ICE, 6)
    at, R = np.array([.215, 1.20, .10]), xf.ypr(10.0, 82.0, 0.0)
    S.add(m, R, at, {"horn": 1.0})
    return {"horn": ("hips", at, None)}
