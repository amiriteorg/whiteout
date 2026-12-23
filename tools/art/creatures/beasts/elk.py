"""Frosthorn Elk: 2.6 m at the withers. Its body is the owner's sheet, made a mesh with Tripo Studio, brought down to a low one with its own picture
(adopted/elk.*) and bound to our skeleton here. Antlers like old wood under snow and ice, seams of glacier light in the hide."""
from .kit import *
from .sheeted import Painted, corners, load, named, near, smooth as spread

FUR, SEAM, EYE, ANTLER, LEG = range(5)
STRIDE = {"front": -.10, "hind": .24}          # the drawing stands stretched out; when it lives, its feet come in under it by this much (metres)


def geometry():
    g = dict(hips=(0, 2.06, -1.02), spine=(0, 2.16, -.30), chest=(0, 2.12, .62), neck=(0, 2.30, 1.02), head=(0, 3.04, 1.50), jaw=(0, 2.98, 1.72), ear=(.20, 3.10, 1.50),
             tail=((0, 2.26, -1.46), (0, 2.06, -1.62), (0, 1.90, -1.78)),
             front=[(1.10, 1.84), (.86, 1.34), (1.00, .76), (.97, .27)], front_x=.28, front_toe=.35, hind=[(-1.08, 1.92), (-.74, 1.40), (-1.46, 1.02), (-1.66, .27)], hind_x=.28, hind_toe=.265)
    ex = chain("mane", 3, "neck", (0, 2.74, 1.66), [(0, -1, .10), (0, -1, -.05), (0, -1, -.1)], .32)
    return g, ex


class Elk(Beast):
    def solve(self, P, t, loop):
        P = dict(P)
        for e, k, _ in LEGS:
            q = "%s_%s.z" % (e, k)
            P[q] = np.asarray(P.get(q, 0.0), float) + STRIDE[e]
        return super().solve(P, t, loop)


def bind(sk, d):
    """Weights of every corner: by nearness to the bones, evened out along the hide; antlers and hooves are stiff."""
    V, F, L = d["v"].astype(float), d["t"], d["l"]
    n, J = len(V), sk.J
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    names = list(sk.names)
    leg, horn = corners(F, L == LEG, n), corners(F, L == ANTLER, n)
    trunk = ~leg
    B = [("hips", (0, 2.10, -1.30), (0, 2.08, -.80), .30, .38, trunk), ("spine", (0, 2.08, -.50), (0, 2.06, .10), .40, .42, trunk), ("chest", (0, 2.0, .45), (0, 1.95, 1.10), .45, .50, trunk),
         ("neck", (0, 2.35, 1.15), (0, 2.90, 1.50), .42, .22, trunk), ("head", (0, 3.06, 1.62), (0, 3.04, 2.10), .17, .10, trunk)]
    for i in (1, 2, 3):
        a = J["mane_%d" % i]
        B.append(("mane_%d" % i, a + [0, 0, .04], a + [0, -.28, .04], .05, .05, trunk & (z > 1.35) & (x < .42)))
    for i, b in ((1, 2), (2, 3), (3, 3)):
        a = J["tail_%d" % i]
        B.append(("tail_%d" % i, a, J["tail_%d" % b] if b > i else a + [0, -.16, -.16], .10, .08, trunk & (z < -1.36) & (y > 1.40)))
    for k, s in (("l", 1), ("r", -1)):
        own = V[:, 0] * s > .02
        B.append(("ear_" + k, J["ear_" + k], J["ear_" + k] + [s * .25, .11, -.32], .05, .03, trunk & own & (x > .20) & (y > 2.93) & (z < 1.62) & (z > 1.05)))
        for e, r in (("front", (.17, .15, .12, .12, .12)), ("hind", (.20, .20, .13, .11, .12))):
            j = [J["%s_%s_%s" % (e, q, k)] for q in SEG]
            j.append(j[3] * [1, 0, 1] + [0, .05, .10])
            side = own & ((z > .3) if e == "front" else (z < -.2)) & (y < (1.75 if e == "front" else 1.95))
            for i, q in enumerate(SEG):
                m = side & leg if e == "front" and i > 0 else side
                B.append(("%s_%s_%s" % (e, q, k), j[i], j[i + 1], r[i] * (.55 if e == "front" and i == 0 else 1), r[i + 1], m))
    W = near(V, B, names)
    for k in "lr":                 # the thigh leaves the flank and the seam on it alone
        W[:, names.index("hind_upper_" + k)] *= np.clip((1.86 - y) / .42, 0, 1) + np.clip((-1.0 - z) / .3, 0, 1) * np.clip((2.1 - y) / .3, 0, 1) * np.clip((y - 1.44) / .42, 0, 1)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    stiff = np.zeros(n, bool)
    only = lambda m, b: (W.__setitem__(m, 0), W.__setitem__((m, names.index(b)), 1), stiff.__setitem__(m, True))
    only(horn, "head")
    for k, s in (("l", 1), ("r", -1)):
        for e in ("front", "hind"):
            only((y < .23) & (V[:, 0] * s > 0) & ((z > 0) == (e == "front")), "%s_foot_%s" % (e, k))
    W = spread(W, F, stiff, 7, .55)
    # what hangs in front of the mouth stays with the head, the chin follows the jaw
    j = names.index("jaw")
    chin = np.clip((2.985 - y) / .05, 0, 1) * np.clip((z - 1.80) / .12, 0, 1) * (~horn)
    W *= 1 - chin[:, None]
    W[:, j] += chin
    return named(W, names)


def build():
    g, ex = geometry()
    sk = Elk(g, ex, seat=(0, 2.60, -.12))
    d = load("elk")
    shine = np.select([d["l"] == SEAM, d["l"] == EYE], [.95, .95], 0.0)
    S = Painted().adopt(d["v"], bind(sk, d), d["t"], d["uv"], shine, "elk")
    return sk, S, clips(sk), dict(walk=2.0, run=14.0)


# ------------------------------------------------------------------ motion
def clips(sk):
    C = {}
    names = lambda *a: list(a)
    N0, H0 = 1.0, -3.0           # the drawing already carries its head high
    base = {"neck.pitch": N0, "head.pitch": H0}
    stand = dict(base, **{"front_l.z": .07, "front_r.z": -.05, "hind_l.z": -.09, "hind_r.z": .10, "hips.y": -.045})
    C["idle"] = keyed(sk, 6.0, [
        (0, {"chest.pitch": 0, "neck.pitch": N0, "head.pitch": H0, "head.yaw": 0, "neck.yaw": 0, "hips.y": -.045, "hips.x": 0, "tail_1.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "mane_1.pitch": 0, "mane_2.pitch": 0, "mane_3.pitch": 0}),
        (1.3, {"chest.pitch": -1.3, "neck.pitch": N0 - 2.4, "hips.y": -.032, "head.yaw": 5, "neck.yaw": 3, "ear_l.yaw": 0, "mane_1.pitch": 2, "mane_2.pitch": 1}), (1.55, {"ear_l.yaw": 26}), (1.9, {"ear_l.yaw": 0, "tail_1.yaw": 0}), (2.15, {"tail_1.yaw": 16}), (2.45, {"tail_1.yaw": -14}), (2.8, {"tail_1.yaw": 0, "mane_2.pitch": 3}),
        (3.0, {"chest.pitch": .8, "neck.pitch": N0 + 1.8, "hips.y": -.058, "hips.x": .028, "head.yaw": -3, "neck.yaw": -4, "ear_r.yaw": 0, "mane_1.pitch": -2}), (3.6, {"ear_r.yaw": 30, "mane_2.pitch": -2, "mane_3.pitch": 2}), (4.0, {"ear_r.yaw": 0}), (4.5, {"chest.pitch": -1.2, "neck.pitch": N0 - 2, "hips.y": -.034, "hips.x": .012, "head.pitch": H0 - 2}), (6.0, {})], stand, True)
    C["look"] = keyed(sk, 2.8, [
        (0, {"neck.pitch": N0, "head.pitch": H0, "chest.yaw": 0, "neck.yaw": 0, "head.yaw": 0, "ears.yaw": 0, "chest.pitch": 0, "hips.y": -.045}), (.20, {"ears.yaw": -18, "neck.pitch": N0 + 3}), (.70, {"neck.yaw": 34, "head.yaw": 30, "chest.yaw": 5, "neck.pitch": N0 - 7, "head.pitch": H0 + 6, "chest.pitch": -2, "hips.y": -.030}),
        (1.15, {"head.yaw": 34, "head.roll": 0}), (1.45, {"head.roll": 5, "ear_r.yaw": 14}), (1.9, {"neck.yaw": 35, "head.yaw": 33, "head.roll": 3, "ear_r.yaw": -18, "neck.pitch": N0 - 6}), (2.8, {"neck.pitch": N0, "head.pitch": H0, "chest.yaw": 0, "neck.yaw": 0, "head.yaw": 0, "ears.yaw": 0, "chest.pitch": 0, "head.roll": 0, "hips.y": -.045})], stand)
    dn = {"neck.pitch": 76, "chest.pitch": 14, "head.pitch": -42, "hips.pitch": 9, "front_l.z": .42, "front_r.z": -.16, "hips.y": -.15, "mane_1.pitch": -34, "mane_2.pitch": -14, "mane_3.pitch": -6}
    C["graze"] = keyed(sk, 5.0, [(0, dict(dn, **{"jaw.pitch": 1, "neck.yaw": -4, "head.yaw": 0})), (.5, {"jaw.pitch": 9, "head.pitch": -37}), (.95, {"jaw.pitch": 1, "head.pitch": -45}), (1.4, {"jaw.pitch": 9, "neck.yaw": 3}), (1.9, {"jaw.pitch": 1, "head.pitch": -41, "neck.yaw": 8}), (2.4, {"jaw.pitch": 9, "neck.pitch": 73}),
                                    (2.9, {"jaw.pitch": 1, "head.yaw": -5, "tail_1.yaw": 0, "ear_l.yaw": 0}), (3.2, {"ear_l.yaw": 30, "tail_1.yaw": 15}), (3.5, {"jaw.pitch": 9, "ear_l.yaw": 0, "tail_1.yaw": -15}), (4.0, {"jaw.pitch": 1, "head.pitch": -37, "neck.yaw": 2, "tail_1.yaw": 0}), (4.5, {"jaw.pitch": 9}), (5.0, dict(dn, **{"jaw.pitch": 1}))], stand, True)
    mane = lambda C_, a, h=1, ph=.35: sway(C_, ["mane_1", "mane_2", "mane_3"], {"pitch": (a, a * .8)}, ph, .10, h)

    def wb(p, C_):
        o = {"hips.y": .034 * C_(.12, 2), "hips.x": .026 * C_(.32), "hips.yaw": 3.2 * C_(.10), "hips.roll": 2.4 * C_(.30), "hips.pitch": .9 * C_(.2, 2), "spine.yaw": -2.8 * C_(.12), "chest.yaw": -2.0 * C_(.15), "chest.roll": -3.2 * C_(.35), "chest.pitch": -1.5 * C_(.22, 2),
             "neck.pitch": 5.0 * C_(.30, 2), "head.pitch": -4.0 * C_(.36, 2), "neck.yaw": 2.0 * C_(.2), "head.yaw": -1.0 * C_(.24), "tail_1.yaw": 8 * C_(.25), "tail_2.yaw": 8 * C_(.37), "tail_3.yaw": 8 * C_(.48), "ears.pitch": 0 * p}
        o.update(mane(C_, 3, 2))
        return o
    C["walk"] = gait(sk, 2.0, 38, .62, (.25, .75, 0, .5), (.26, .22), wb, (.03, -.03), base=dict(base, **{"hips.y": -.10}),
                     cannon={"front": ([0, .5, 1], [-14, 2, 24], [0, .4, .8, 1], [24, 66, 8, -14]), "hind": ([0, .5, 1], [-14, 4, 28], [0, .35, .75, 1], [28, 44, -2, -14])})

    def rb(p, C_):
        # the back coils while the hind legs swing under, then throws the forehand up and out
        o = {"hips.y": .13 * C_(.40) + .035 * C_(.12, 2), "hips.z": .05 * C_(.62), "hips.pitch": -8.5 * C_(.04) + 2.5 * C_(.30), "spine.pitch": 7.5 * C_(.04), "chest.pitch": 6.5 * C_(.06) - 5.0 * C_(.30), "neck.pitch": -9 * C_(.13), "head.pitch": 7.5 * C_(.19), "hips.roll": 1.6 * C_(.1), "chest.roll": -1.8 * C_(.6), "hips.yaw": 1.5 * C_(.0), "chest.yaw": -1.5 * C_(.05),
             "tail_1.pitch": 13 * C_(.22), "tail_2.pitch": 12 * C_(.36), "tail_3.pitch": 10 * C_(.50), "ears.pitch": -8 * C_(.3)}
        o.update(mane(C_, 6, 1))
        return o
    C["run"] = gait(sk, 14.0, 21, (.19, .20), (.50, .63, 0, .12), (.62, .56), rb, (.12, .24), base={"hips.y": -.23, "neck.pitch": 22, "head.pitch": -20, "tail_1.pitch": 36, "tail_2.pitch": 8, "mane_1.pitch": 16, "mane_2.pitch": 8, "ears.pitch": -20},
                    cannon={"front": ([0, .5, 1], [-32, 4, 42], [0, .30, .70, 1], [42, 108, 34, -32]), "hind": ([0, .5, 1], [-34, 2, 48], [0, .3, .7, 1], [48, 78, 4, -34])})
    C["jump"] = keyed(sk, .9, [
        (0, {"hips.y": -.10, "neck.pitch": 10, "head.pitch": -14}), (.16, {"hips.y": -.36, "hips.pitch": -5, "chest.pitch": -4, "neck.pitch": 24, "head.pitch": -18, "hB.cannon": -12, "hB.z": .12}), (.34, {"hips.y": .18, "hips.pitch": -27, "chest.pitch": 2, "neck.pitch": 6, "head.pitch": -4, "fB.y": .86, "fB.z": .44, "fB.cannon": 98, "fB.foot": 66, "hB.y": 0, "hB.z": -.22, "hB.foot": 38, "hB.cannon": 34, "ears.pitch": -20, "tail_1.pitch": 6}),
        (.56, {"hips.y": .62, "hips.pitch": -8, "spine.pitch": 3, "hB.y": .72, "hB.z": -.72, "hB.cannon": 62, "hB.foot": 66, "fB.y": .98, "fB.z": .60, "fB.cannon": 78, "neck.pitch": 14, "head.pitch": -14, "tail_1.pitch": 34}), (.9, {"hips.y": .60, "hips.pitch": 5, "chest.pitch": 2, "spine.pitch": 0, "fB.y": .86, "fB.z": .66, "fB.cannon": 40, "fB.foot": 40, "hB.y": .74, "hB.z": -.55, "hB.cannon": 60, "hB.foot": 50, "neck.pitch": 8, "head.pitch": -12, "tail_1.pitch": 26, "ears.pitch": -10})], base)
    C["land"] = keyed(sk, .65, [
        (0, {"hips.y": .34, "hips.pitch": 14, "fB.y": .10, "fB.z": .46, "fB.cannon": -24, "fB.foot": 10, "hB.y": .62, "hB.z": -.30, "hB.cannon": 52, "hB.foot": 40, "neck.pitch": -4, "head.pitch": -6, "tail_1.pitch": 24}), (.08, {"hips.y": .16, "fB.y": 0, "fB.z": .36, "fB.cannon": -18, "fB.foot": 0}),
        (.22, {"hips.y": -.28, "hips.pitch": 9, "chest.pitch": 6, "neck.pitch": 24, "head.pitch": -22, "fB.z": .20, "fB.cannon": 2, "hB.y": 0, "hB.z": .16, "hB.cannon": -16, "hB.foot": 0, "mane_1.pitch": -10}), (.40, {"hips.y": -.20, "hips.pitch": 1, "chest.pitch": 0, "neck.pitch": 4, "head.pitch": -10, "tail_1.pitch": -4, "mane_1.pitch": 6}), (.65, {"hips.y": -.10, "hips.pitch": 0, "neck.pitch": 10, "head.pitch": -14, "aB.z": 0, "aB.cannon": 0, "tail_1.pitch": 0, "mane_1.pitch": 0})], base)
    # one knee, then the other, and the back comes down to where a person can climb it
    kn = {"hips.y": -.38, "hips.pitch": 17, "chest.pitch": 5, "neck.pitch": 14, "head.pitch": -4, "front_l.z": -.50, "front_l.cannon": 84, "front_l.foot": 86, "front_l.y": .06, "front_r.z": .52, "front_r.cannon": -20, "hB.z": .06, "hB.cannon": -14, "ears.pitch": -14, "mane_1.pitch": -12}
    C["bow"] = keyed(sk, 2.6, [(0, {"neck.pitch": N0, "head.pitch": H0, "hips.y": -.045, "front_l.z": .07, "front_r.z": -.05, "front_l.y": 0}), (.30, {"front_l.y": .22, "front_l.z": -.10, "front_l.cannon": 60, "front_l.foot": 60, "neck.pitch": N0 - 6, "hips.y": -.06, "front_r.z": .10}), (.62, {"front_r.y": 0, "front_r.z": .30, "hips.y": -.18}), (1.15, kn), (1.40, {"hips.y": -.41, "neck.pitch": 20, "head.pitch": 4}), (1.8, {"head.yaw": 0}), (2.1, {"head.yaw": 20, "neck.yaw": 12}), (2.6, dict(kn, **{"head.yaw": 16, "neck.yaw": 12}))], stand)
    C["rear"] = keyed(sk, 1.9, [
        (0, {"hips.y": -.045, "hips.pitch": 0, "neck.pitch": N0, "head.pitch": H0}), (.26, {"hips.y": -.34, "hips.pitch": 3, "chest.pitch": 4, "neck.pitch": 18, "head.pitch": -8, "hB.z": .22, "hB.cannon": -16}), (.66, {"hips.y": -.10, "hips.z": -.24, "hips.pitch": -44, "chest.pitch": -8, "neck.pitch": 14, "head.pitch": 14, "front_l.y": 1.62, "front_l.z": .22, "front_l.cannon": 74, "front_l.foot": 62, "front_r.y": 1.45, "front_r.z": .10, "front_r.cannon": 92, "front_r.foot": 72, "hB.cannon": -2, "tail_1.pitch": 24, "ears.pitch": -26, "mane_1.pitch": 24}),
        (.90, {"hips.pitch": -50, "front_l.cannon": 40, "front_l.y": 1.9, "front_l.z": .55, "front_r.cannon": 100, "neck.pitch": 6, "head.pitch": 20}), (1.12, {"hips.pitch": -47, "hips.z": -.24, "hips.y": -.10, "front_l.cannon": 96, "front_l.y": 1.6, "front_l.z": .16, "front_r.cannon": 44, "front_r.y": 1.9, "front_r.z": .55, "jaw.pitch": 12}), (1.42, {"hips.pitch": -14, "hips.y": -.06, "front_l.y": .70, "front_l.z": .24, "front_l.cannon": 20, "front_r.y": .80, "front_r.z": .28, "front_r.cannon": 20, "fB.foot": 20, "jaw.pitch": 0}),
        (1.54, {"hips.pitch": 5, "hips.y": -.20, "hips.z": -.04, "fB.y": 0, "fB.z": .18, "fB.cannon": -10, "fB.foot": 0, "neck.pitch": 14, "head.pitch": -16, "hB.cannon": -8}), (1.9, {"hips.y": -.045, "hips.pitch": 0, "hips.z": 0, "chest.pitch": 0, "neck.pitch": N0, "head.pitch": H0, "front_l.z": .07, "front_r.z": -.05, "fB.cannon": 0, "hind_l.z": -.09, "hind_r.z": .10, "hB.cannon": 0, "tail_1.pitch": 0, "ears.pitch": 0, "mane_1.pitch": 0})], stand)
    return C


SPEC = dict(height=2.6, budget=8000, face_axis="+Z", loops=["idle", "graze", "walk", "run"], shots=["look", "jump", "land", "bow", "rear"])
