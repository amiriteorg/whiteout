"""Stone Guardian: 4.5 m of a fallen sanctuary that got up again, made from the owner's sheet (adopted/guardian.npz). As `rubble` it is a snowed-in heap.
Rock does not bend: every stone hangs on one joint, and where two meet each reaches into the other, so a turning joint opens no gap."""
from .kit import *
from .kit import _face
from .painted import Painted

LIT = lin("#FFFDF6")
# stone of the picture -> joint. The boot reaches over the knee: thigh and boot slide past each other there.
JOINT = {"head": "head", "chest": "chest", "shoulder": "shoulder", "upper": "upper_arm", "lower": "lower_arm", "hand": "hand", "thigh": "upper_leg", "boot": "foot"}
TOE, SOLE, ANKLE = .97, 1.69, .80


def ahead(d, x, y, z0=0.0):
    """How far forward the rock reaches at (x, y)."""
    v, t = d["v"].astype(float), d["t"]
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    k = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    k = np.where(np.abs(k) < 1e-9, 1e9, k)
    u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / k
    w = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / k
    z = a[:, 2] + (b - a)[:, 2] * u + (c - a)[:, 2] * w
    return z[(u >= 0) & (w >= 0) & (u + w <= 1)].max(initial=z0)


def lamp(S, d, pts, w, lift):
    """A flat lit plate just in front of the rock, corners in order round it."""
    q = np.array(pts, float)
    m = np.concatenate([q * k + q.mean(0) * (1 - k) for k in (1, .75, .5, .25, 0)])
    z = np.array([ahead(d, *a) for a in m])
    A = np.c_[m, np.ones(len(m))]
    f = np.linalg.lstsq(A, z, rcond=None)[0]
    f[2] += (z - A @ f).max() + lift
    p = [np.array([x, y, f @ [x, y, 1]]) for x, y in q]
    i = S.add_v(p, w)
    _face(S, i, p, [((0, k, k + 1), LIT) for k in range(1, len(p) - 1)], np.array([0, 0, 1.0]), 1.0)


def build():
    B = [("root", None, (0, 0, 0)), ("hips", "root", (0, 2.15, -.15)), ("chest", "hips", (0, 2.35, -.10)), ("neck", "chest", (0, 3.62, .12)), ("head", "neck", (0, 3.82, .22))]
    for k, s in (("l", 1), ("r", -1)):
        B += [("upper_leg_" + k, "hips", (s * .60, 2.15, -.18)), ("lower_leg_" + k, "upper_leg_" + k, (s * .70, 1.42, -.04)), ("foot_" + k, "lower_leg_" + k, (s * .80, ANKLE, -.22)),
              ("shoulder_" + k, "chest", (s * .72, 3.35, -.05)), ("upper_arm_" + k, "shoulder_" + k, (s * 1.10, 3.22, -.05)), ("lower_arm_" + k, "upper_arm_" + k, (s * 1.40, 2.66, -.06)), ("hand_" + k, "lower_arm_" + k, (s * 1.80, 1.98, .12))]
    B.append(("seat", "chest", (0, 3.84, -.76)))           # on the snow behind the head, legs forward past the neck
    sk = Giant(B, TOE, sole=SOLE)
    d = Painted.load("guardian")
    W = [None] * len(d["v"])
    for t, i in zip(d["t"], d["stone"]):
        n, _, k = str(d["names"][i]).partition("_")
        for c in t:
            W[c] = {JOINT[n] + ("_" + k if k else ""): 1.0}
    S = Painted().adopt(d, W)
    a = np.radians(np.linspace(-62, 242, 9))
    lamp(S, d, [(.128 * math.cos(q), 2.955 + .128 * math.sin(q)) for q in a] + [(-.075, 2.43), (.075, 2.43)], {"chest": 1.0}, .02)          # the keyhole
    for s in (1, -1):
        lamp(S, d, [(s * x, y) for x, y in ((.155, 4.032), (.25, 3.998), (.315, 4.012), (.355, 4.066), (.26, 4.062))], {"head": 1.0}, .012)
    return sk, S, clips(sk), dict(walk=1.8)


# ------------------------------------------------------------------ motion
STAND = {"hips.y": -.07, "hips.yaw": -4, "chest.pitch": 4, "chest.yaw": 3, "neck.pitch": 0, "head.pitch": -4, "foot_l.z": .14, "foot_r.z": -.10, "foot_l.x": .03, "foot_r.x": .03, "lower_leg_l.out": .25, "lower_leg_r.out": .25,
         "upper_arm_l.pitch": 0, "upper_arm_r.pitch": 5, "upper_arm_l.roll": -7, "upper_arm_r.roll": 7, "lower_arm_l.pitch": -6, "lower_arm_r.pitch": -4, "lower_arm_l.roll": -5, "lower_arm_r.roll": 5, "hand_l.pitch": 2, "hand_r.pitch": 2}
# everything pulled down and in: boots sunk in the snow, back over them, arms fallen forward round the head, head sunk between the shoulders
RUBBLE = {"hips.y": -1.40, "hips.z": -.42, "hips.pitch": -6, "hips.yaw": 0, "chest.pitch": 62, "chest.yaw": 8, "chest.roll": 5, "chest.y": -.08, "chest.z": .02, "neck.pitch": 8, "head.pitch": 16, "head.yaw": -16, "head.roll": 12, "head.y": -.22, "head.z": -.06,
          "foot_l.y": -.34, "foot_r.y": -.44, "foot_l.z": .34, "foot_r.z": .16, "foot_l.x": .22, "foot_r.x": .28, "foot_l.yaw": 14, "foot_r.yaw": -20, "foot_l.roll": -5, "foot_r.roll": 8, "lower_leg_l.out": .95, "lower_leg_r.out": 1.1,
          "shoulder_l.y": -.06, "shoulder_r.y": -.10, "shoulder_l.x": -.06, "shoulder_r.x": .08, "shoulder_l.roll": -6, "shoulder_r.roll": 9, "shoulder_l.pitch": -16, "shoulder_r.pitch": -10,
          "upper_arm_l.pitch": -68, "upper_arm_l.roll": 4, "upper_arm_r.pitch": -73, "upper_arm_r.roll": 6, "upper_arm_l.y": 0, "upper_arm_r.y": 0, "lower_arm_l.pitch": -24, "lower_arm_l.roll": -22, "lower_arm_r.pitch": -30, "lower_arm_r.roll": 20, "hand_l.roll": -10, "hand_r.roll": 14, "hand_l.pitch": 14, "hand_r.pitch": 22}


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
        (1.15, dict(part(arms, r0), **{"shoulder_l.y": 0, "shoulder_r.y": 0, "shoulder_l.x": 0, "shoulder_r.x": 0, "upper_arm_l.y": 0, "upper_arm_r.y": 0, "upper_arm_l.pitch": -108, "upper_arm_r.pitch": -104, "upper_arm_l.roll": 2, "upper_arm_r.roll": -2, "lower_arm_l.pitch": -14, "lower_arm_r.pitch": -20, "lower_arm_l.roll": -14, "lower_arm_r.roll": 14, "shoulder_l.pitch": 0, "shoulder_r.pitch": 0, "hand_l.pitch": 10, "hand_r.pitch": 10}),),       # fists on the ground
        (1.30, {"hips.y": -1.20, "chest.pitch": 58, "foot_l.x": .26, "foot_r.x": .34, "foot_l.z": .42, "foot_r.z": .26, "head.pitch": -30, "chest.y": 0}),
        (1.75, {"hips.y": -.66, "hips.z": -.30, "hips.pitch": 14, "chest.pitch": 48, "chest.yaw": -4, "chest.roll": 0, "head.pitch": -26, "neck.pitch": -14, "upper_arm_l.pitch": -82, "upper_arm_r.pitch": -76, "foot_l.y": 0, "foot_r.y": 0, "foot_l.roll": 0, "foot_r.roll": 0}),
        (2.25, {"hips.y": -.10, "hips.z": .02, "hips.pitch": 4, "chest.pitch": 12, "chest.yaw": 6, "upper_arm_l.pitch": -14, "upper_arm_r.pitch": 4, "upper_arm_l.roll": 0, "upper_arm_r.roll": 0, "lower_arm_l.pitch": -20, "lower_arm_r.pitch": -16, "head.pitch": -8, "neck.pitch": -4, "lower_leg_l.out": .3, "lower_leg_r.out": .3}),
        (2.55, {"hips.y": -.01, "hips.pitch": 0, "chest.pitch": -5, "shoulder_l.roll": 7, "shoulder_r.roll": -7, "upper_arm_l.pitch": 6, "upper_arm_r.pitch": 10, "head.pitch": 2}),
        (3.0, s0)], r0)
    w = STAND
    base = {k: v for k, v in STAND.items() if not k.startswith("foot") and k not in ("hips.yaw", "chest.yaw")}
    base.update({"hips.y": -.17, "chest.pitch": 12, "head.pitch": -9})

    def wb(p, C_):
        return {"hips.y": .055 * C_(.30, 2) - .02 * C_(.05, 2), "hips.x": .11 * C_(.27), "hips.yaw": -7 * C_(.0), "hips.roll": 3.5 * C_(.22), "chest.yaw": 13 * C_(.03), "chest.roll": -5 * C_(.27), "chest.pitch": 2.5 * C_(.10, 2), "neck.yaw": -4 * C_(.06), "head.yaw": -2.5 * C_(.08), "head.pitch": 2.5 * C_(.18, 2), "head.roll": 2.5 * C_(.32),
                "shoulder_l.roll": -3 * C_(.10, 2), "shoulder_r.roll": 3 * C_(.10, 2), "upper_arm_l.pitch": 20 * C_(.04), "upper_arm_r.pitch": -20 * C_(.04), "lower_arm_l.pitch": -8 + 11 * C_(.13), "lower_arm_r.pitch": -8 - 11 * C_(.13), "hand_l.pitch": 7 * C_(.2), "hand_r.pitch": -7 * C_(.2)}
    C["walk"] = sk.gait(1.8, 34, .62, .20, wb, base, mid=.02, push=13, swing=8, strike=-6)
    BL = {"hips.y": -.30, "hips.z": -.10, "hips.yaw": 0, "hips.pitch": 6, "chest.pitch": 14, "chest.yaw": 0, "neck.pitch": 6, "head.pitch": -14, "foot_l.z": .40, "foot_r.z": -.30, "foot_l.x": .10, "foot_r.x": .10, "shoulder_l.roll": 5, "shoulder_r.roll": -5, "shoulder_l.yaw": -10, "shoulder_r.yaw": 10, "shoulder_l.pitch": -8, "shoulder_r.pitch": -8,
          "upper_arm_l.pitch": -52, "upper_arm_r.pitch": -46, "upper_arm_l.yaw": -22, "upper_arm_r.yaw": 22, "upper_arm_l.roll": -10, "upper_arm_r.roll": 10, "lower_arm_l.pitch": -52, "lower_arm_r.pitch": -56, "lower_arm_l.roll": -44, "lower_arm_r.roll": 44, "hand_l.pitch": 0, "hand_r.pitch": 0}
    mn = lambda k, d: d.get(k, s0.get(k, 0))
    C["block"] = sk.clip(1.4, False, None, [(0, {k: mn(k, s0) for k in set(s0) | set(BL)}), (.20, {"hips.y": -.14, "chest.pitch": 2, "chest.yaw": -8, "upper_arm_l.pitch": 14, "upper_arm_r.pitch": 12, "lower_arm_l.pitch": -44, "lower_arm_r.pitch": -40, "foot_l.y": .0, "foot_l.z": .16}), (.34, {"foot_l.y": .26, "foot_l.z": .32, "foot_l.pitch": -4}),
                                                (.50, dict(BL, **{"foot_l.y": 0, "foot_l.pitch": 0, "hips.y": -.38, "foot_r.y": 0, "foot_r.z": -.12, "foot_r.x": .06, "chest.pitch": 20})), (.75, dict(BL, **{"foot_r.z": -.12, "foot_r.x": .06})), (1.4, dict(BL, **{"foot_r.z": -.12, "foot_r.x": .06}))], s0)
    UPA = {"upper_arm_l.pitch": -158, "upper_arm_r.pitch": -158, "upper_arm_l.roll": -6, "upper_arm_r.roll": 6, "lower_arm_l.pitch": -44, "lower_arm_r.pitch": -44, "shoulder_l.roll": 22, "shoulder_r.roll": -22, "hand_l.pitch": -10, "hand_r.pitch": -10}
    DN = {"upper_arm_l.pitch": -82, "upper_arm_r.pitch": -82, "upper_arm_l.roll": -12, "upper_arm_r.roll": 12, "lower_arm_l.pitch": -10, "lower_arm_r.pitch": -10, "shoulder_l.roll": -4, "shoulder_r.roll": 4, "hand_l.pitch": 12, "hand_r.pitch": 12}
    C["slam"] = sk.clip(2.2, False, None, [(0, s0), (.26, {"hips.y": -.24, "chest.pitch": 16, "upper_arm_l.pitch": 10, "upper_arm_r.pitch": 14, "lower_arm_l.pitch": -34, "lower_arm_r.pitch": -34}), (.66, dict(UPA, **{"hips.y": -.005, "hips.z": -.10, "hips.pitch": -4, "chest.pitch": -17, "head.pitch": 4, "neck.pitch": 6, "hips.yaw": 0, "chest.yaw": 0})),
                                               (.82, dict(UPA, **{"chest.pitch": -20, "hips.z": -.12})), (.98, dict(DN, **{"hips.y": -.40, "hips.z": -.02, "hips.pitch": 30, "chest.pitch": 38, "head.pitch": -34, "neck.pitch": -16})), (1.08, {"hips.y": -.44, "chest.pitch": 42, "upper_arm_l.pitch": -84, "upper_arm_r.pitch": -84}), (1.22, {"hips.y": -.40, "chest.pitch": 38}), (1.48, {"hips.y": -.38, "hips.pitch": 28, "chest.pitch": 37, "upper_arm_l.pitch": -80, "upper_arm_r.pitch": -80}),
                                               (1.86, {"hips.y": -.16, "hips.pitch": 6, "chest.pitch": 14, "upper_arm_l.pitch": -18, "upper_arm_r.pitch": -12, "lower_arm_l.pitch": -26, "lower_arm_r.pitch": -26, "head.pitch": -10}), (2.2, s0)], s0)
    C["settle"] = sk.clip(2.8, False, shiver(1.9, 2.6, 2.8), [(0, s0), (.35, {"hips.y": -.03, "chest.pitch": 0, "head.pitch": 8, "neck.pitch": 8}), (1.0, {"hips.y": -.62, "hips.z": -.26, "hips.pitch": 10, "chest.pitch": 34, "upper_arm_l.pitch": -44, "upper_arm_r.pitch": -34, "lower_arm_l.pitch": -20, "lower_arm_r.pitch": -24, "head.pitch": 14}),
                                                                (1.55, {k: v for k, v in r0.items() if k.split(".")[0] in ("hips", "foot_l", "foot_r", "lower_leg_l", "lower_leg_r")}), (1.75, dict(part(("chest", "neck"), r0), **{"hips.y": r0["hips.y"] + .05, "chest.pitch": 64, "head.y": -.10})), (1.95, dict(part(arms, r0), **{"hips.y": r0["hips.y"] - .01})), (2.15, part(("head",), r0)), (2.25, {"head.pitch": 26}), (2.8, r0)], s0)
    return C


SPEC = dict(height=4.5, budget=5000, ao=.7, loops=["rubble", "stand", "walk"], notes="rise starts from rubble and ends in stand, settle the other way; block ends braced and holds its last frame; slam strikes the ground at 0.98 s about 1.9 m ahead")
