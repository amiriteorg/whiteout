"""What hunts the party: gaunt, wrong in proportion, bone and antler and frozen cloth. Cut from planes like everything else, and never anatomy.
The Warden's body began as a model made in Tripo Studio (adopted/warden.provenance.json); the cloth, the blood, the light in it, its bones and
every movement are ours."""
import os
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from .players import dims
from .others import cloak, ice_lance, warden_moves, hunting

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adopted")
SHROUD, SHROUD_D, SHROUD_L = lin("#2B3044"), lin("#1B1E2C"), lin("#454C66")
BLOOD, BLOOD_D, BLOOD_L = lin("#7E1420"), lin("#470A14"), lin("#B32430")
BONE, BONE_D = lin("#DCD0B8"), lin("#A8977C")
RIME = lin("#C9D6EA")
HEART, HEART_D = lin("#9FE6FF"), lin("#4FB4E0")


def _along(p, a, b):
    """How far along a-b the point lies (0 to 1) and how far off."""
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return t, np.linalg.norm(p - a - t * d)


def _turn(a, b):
    a, b = xf.unit(a), xf.unit(b)
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def adopt(S, rig, name, arm, leg, body, head, colour):
    """Puts a finished mesh on our skeleton. arm: shoulder, elbow, wrist as the mesh holds them (its left side); leg: hip, knee, ankle.
    body(p): weights of trunk and cloth. head: heights where neck and head take over. colour(centre, colour) -> colour, light."""
    z = np.load(os.path.join(HERE, name + ".npz"))
    V, F, K = z["v"].astype(float), z["f"].astype(int), z["c"] / 65535.
    sh, el, wr = (np.asarray(q, float) for q in arm)
    hp, kn, an = (np.asarray(q, float) for q in leg)
    # Its feet become the feet the clips were made for: heel, ball and toe in the same place on both sides, flat to the ball and then rising.
    d = rig.d
    for side in (1, -1):
        on = (V[:, 0] * side > 0) & (abs(V[:, 0]) < .45) & (V[:, 1] < .26)
        sole = V[on & (V[:, 1] < .03), 2]
        k = 1 - xf.sm(.05, .26, V[on, 1])
        t = (V[on, 2] - sole.min()) / (sole.max() - sole.min())
        V[on, 2] += (d["heel"] + t * (d["toe"] - d["heel"]) - V[on, 2]) * k
        V[on, 1] += np.clip((V[on, 2] - d["ball"]) / (d["toe"] - d["ball"]), 0, 1.3) * d["toe_y"] * k
    h = rig.d.get("hand_s", 1.0)
    out, W = [], []
    turns = {}
    for s, k in ((1, "l"), (-1, "r")):
        m = np.array([s, 1, 1])
        a, b, c = sh * m, el * m, wr * m
        A, B, C = (rig.J[q + k] for q in ("upper_arm_", "lower_arm_", "hand_"))
        turns[k] = {"upper_arm_": (a, A, _turn(b - a, B - A)), "lower_arm_": (b, B, _turn(c - b, C - B)), "hand_": (c, C, _turn(c - b, C - B))}
    for v in V:
        k = "l" if v[0] > 0 else "r"
        q = v * [np.sign(v[0]) or 1, 1, 1]
        w = body(v)
        if v[1] > head[0]:
            w = wmix(w, {"neck": 1.0}, float(xf.sm(head[0], (head[0] + head[1]) / 2, v[1])))
            w = wmix(w, {"head": 1.0}, float(xf.sm((head[0] + head[1]) / 2, head[1], v[1])))
        # legs, where they aren't cloth
        off = min(_along(q, hp, kn)[1], _along(q, kn, an)[1])
        t = float(1 - xf.sm(.070, .105, off)) * float(1 - xf.sm(.86, 1.12, q[1])) if q[1] > an[1] + .02 else 1.0
        if t > 0:
            f = wmix({"upper_leg_" + k: 1.0}, {"lower_leg_" + k: 1.0}, float(xf.sm(kn[1] + .06, kn[1] - .06, q[1])))
            f = wmix(f, {"foot_" + k: 1.0}, float(xf.sm(an[1] + .035, an[1] - .015, q[1])))
            w = wmix(w, f, t)
        # arms
        near = min(_along(q, sh, el)[1], _along(q, el, wr)[1])
        t = 0.0
        if head[0] + .06 > q[1] > .9 and q[0] > sh[0] - .07:
            t = float(xf.sm(sh[0] - .05, sh[0] + .07, q[0])) * (1.0 if q[0] > sh[0] + .08 else float(1 - xf.sm(.055, .085, near)))
        p = v
        if t > 0:
            u, dn = xf.unit(el - sh), xf.unit(wr - el)
            f = wmix({"upper_arm_" + k: 1.0}, {"lower_arm_" + k: 1.0}, float(xf.sm(-.05, .05, (q - el) @ xf.unit(u + dn))))
            r = (q - wr) @ dn
            f = wmix(f, {"hand_" + k: 1.0}, float(xf.sm(-.03, .03, r)))
            f = wmix(f, {"finger_%s_1" % k: 1.0}, float(xf.sm(.066 * h - .02, .066 * h + .02, r)))
            f = wmix(f, {"finger_%s_2" % k: 1.0}, float(xf.sm(.094 * h - .015, .094 * h + .015, r)))
            w = wmix(w, f, t)
            p = np.zeros(3)
            left = 1.0
            for b, x in w.items():
                b = "hand_" + k if b.startswith("finger_") else b
                for stem, (o, n, R) in turns[k].items():
                    if b == stem + k:
                        p = p + x * (n + R @ (v - o))
                        left -= x
            p = p + left * v
        out.append(p)
        W.append(w)
    base = S.add_v(out, W)
    ctr = V[F].mean(1)
    for f, c, o in zip(F, K, ctr):
        c, em = colour(o, c)
        S.add_f([base + i for i in f], c, 0, em)
    return V, F


def shreds(S, w, y0, y1, r0, r1, angles, wide, seed=1, z=.8, col=SHROUD, soak=.35, rime=.2, back=-.02, long=()):
    """A row of long pointed strips of frozen cloth, laid like feathers. y0, y1: where they start and end; r0, r1: how far from the middle.
    soak: how much of them is red at the point; rime: how many carry frost; long: extra length by index."""
    rg = rnd(seed)
    for n, a in enumerate(angles):
        a = a + rg.uniform(-4, 4)
        ln = 1 + rg.uniform(-.14, .10) + (long[n % len(long)] if long else 0)
        wd = wide * rg.uniform(.82, 1.18)
        R = 6
        g = np.zeros((R, 3, 3))
        lean = rg.uniform(-5, 5)
        for i in range(R):
            t = i / (R - 1)
            y = max(y0 + (y1 - y0) * t * ln, .015)
            r = r0 + (r1 - r0) * t ** 1.15
            half = wd * (.62 + .42 * math.sin(math.pi * min(t * 1.25, 1))) * (1 - t ** 5) + .004
            for j, u in enumerate((-1, 0, 1)):
                b = math.radians(a + lean * t) + u * half / max(r, .12)
                q = r + (.022 if u == 0 else 0) * (1 - .4 * t)
                g[i, j] = [math.sin(b) * q, y - (.03 if u and 0 < i < R - 1 else 0) * rg.uniform(.2, 1), math.cos(b) * q * z + back]
        tone = (col, lt(col, .10), dk(col, .16))[n % 3]
        red = rg.uniform(0, 1) < soak * 1.6
        ice = rg.uniform(0, 1) < rime

        def paint(i, j, tone=tone, red=red, ice=ice):
            c = tone if j else lt(tone, .08)
            if red and i >= R - 3:
                c = mix(c, (BLOOD_D, BLOOD)[(i + j) % 2], (.55, .92)[i - R + 3 if i - R + 3 < 2 else 1])
            elif ice and i <= 1:
                c = mix(c, RIME, .75 if i == 0 else .3)
            return c
        S.sheet(g, paint, .011, inner=dk(col, .45), w=w)


def drip(S, at, l, r, bone, col=BLOOD, seed=0):
    """What ran out of it, frozen on the way down."""
    rg = rnd(seed)
    p = np.asarray(at, float)
    q = np.array([rg.uniform(-.006, .006), -1, rg.uniform(-.006, .006)])
    S.pole([p, p + q * l * .55, p + q * l], [r, r * .62, .0012], col, 5, bone)


def warden():
    """2.3 m to the point of the hood and 2.65 to the antlers. Its ribs stand open; there is ice where the heart was."""
    sh, el, wr = (.345, 1.865, .0), (.605, 1.63, .018), (.86, 1.345, .03)
    d = dims(.170, .550, .530, .150, 1.40, 1.56, 1.885, 1.965, .345, 1.865, .351, .383, 12, (-.040, .100, .200, .010), (0, 1.70, -.20),
             [(-.01, 1.80, -.22), (-.01, 1.62, -.28), (-.01, 1.42, -.33), (-.01, 1.20, -.37), (-.01, .98, -.40)], 1.30, .10, .40, .17, coat_open=1, hand_s=1.9, grip=.115, rags=1,
             dead_coat={"coat.side": 18, "coat.fwd": -10, "coat.side2": 6, "coat.fwd2": -4, "coat.back": -20, "coat.back2": -8},
             scarf_sim=dict(k=20.0, k2=8.0, damp=1.5, grav=9.8, drag=2.6, flut=.8), rime=[(-.0, -.05, .085, .110, 3), (.27, -.05, .060, .070, 2.0)])
    rig = Human(d)
    S = Sculpt()
    gw = garment_w(rig, 1.28, .10, split=True)
    cw = cape_w(rig, 1.80, .22)

    def w(p):
        if p[1] > 1.28:
            return wmix(gw([p[0], p[1], p[2]]), cw(p), float(xf.sm(1.28, 1.42, p[1])))
        return gw(p)
    rg = rnd(4)

    def colour(o, c):
        x, y, z = abs(o[0]), o[1], o[2]
        lum = c.mean()
        if c[2] > .5 and c[2] > c[0] * 1.6 and y > 1.5 and x < .14:
            return (HEART if rg.uniform() < .6 else HEART_D), .85
        dark = lum < .12
        if dark and x < .155 and 1.42 < y < 1.80 and z > .02:                       # inside the ribs it is still red
            return (BLOOD_D, BLOOD, dk(BLOOD_D, .3))[rg.randint(3)], 0
        if lum > .3 and c[0] > c[2]:                                                 # bone: browned at the root, stained at the mouth and along the lowest ribs
            if y < 2.03 and y > 1.9 and z > .12:
                return mix(BONE, BLOOD, .75 if rg.uniform() < .6 else .25), 0
            if y < 1.62:
                return mix(BONE, BLOOD, float(xf.sm(1.64, 1.46, y)) * rg.uniform(.4, 1.0)), 0
            return mix(BONE, BONE_D, rg.uniform(0, .55)), 0
        if x > .80 and y < 1.45:                                                     # it has had its hands in somebody
            t = float(xf.sm(1.36, 1.12, y))
            return mix(SHROUD_D, (BLOOD_D, BLOOD)[rg.randint(2)], t * rg.uniform(.6, 1.0)), 0
        if dark and y < .80 and rg.uniform() < .30 and x < .40:
            return mix(SHROUD_D, BLOOD, .6), 0
        if dark:
            c = mix(c, SHROUD if y > 1.2 else SHROUD_D, .6)
        return c, 0
    adopt(S, rig, "warden", (sh, el, wr), ((.150, 1.25, .0), (.150, .72, .0), (.155, .17, -.04)), w, (1.885, 1.985), colour)
    # funeral cloth in three rows down the back and round the hips, the longest trailing on the snow
    shreds(S, w, 1.36, .06, .150, .400, [92, 116, 140, 163, 186, 210, 234, 262], .088, 11, z=.95, col=SHROUD_D, soak=.55, rime=.1, long=(.06, 0, .08, .02))
    shreds(S, w, 1.68, .52, .170, .330, [104, 130, 154, 178, 203, 228, 254], .086, 12, z=.86, col=dk(SHROUD, .10), soak=.40, rime=.15, back=-.035)
    shreds(S, w, 1.93, 1.10, .150, .300, [112, 137, 160, 182, 205, 226, 248], .082, 13, z=.78, col=SHROUD, soak=.12, rime=.6, back=-.05)
    shreds(S, w, 1.33, .50, .155, .300, [58, 34, 302, 326], .062, 14, z=.95, col=SHROUD_D, soak=.8, rime=0)
    # what still hangs from it
    for i, (x, y, z, l, r) in enumerate(((.075, 1.50, .125, .13, .009), (.035, 1.47, .135, .20, .011), (-.045, 1.47, .135, .15, .010), (-.095, 1.53, .115, .10, .008), (.012, 1.455, .13, .09, .008))):
        drip(S, (x, y, z), l, r, {"chest": .6, "spine": .4}, (BLOOD, BLOOD_L, BLOOD_D)[i % 3], i)
    for i, (x, z, l) in enumerate(((.012, .245, .10), (-.018, .235, .07), (.0, .215, .055))):
        drip(S, (x, 1.955, z), l, .007, {"head": 1.0}, (BLOOD, BLOOD_L)[i % 2], 20 + i)
    ice_lance(S, rig)
    return hunting("warden", rig, S, warden_moves())
