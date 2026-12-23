"""Small tools for keyed clips on the human rig: steps without sliding, movements that stop dead, loose parts that break off, two hands on a pole."""
import math
import numpy as np
from chars import xf, clips
from chars.pose import evaluate

FPS = clips.FPS
TINY = .01            # scale of a part that is not there


def base(st):
    """The standing pose every clip of this figure starts from: what clips.make uses for frame 0 of `idle`."""
    B = dict({"h.y": -.012, "fL.x": .05, "fR.x": .05, "fL.yaw": 14, "fR.yaw": 16, "lB.out": 4, "aB.swing": -2, "aB.abd": 9, "aB.elbow": 20, "aB.hflex": 14, "aB.twist": 12, "head.pitch": -1}, **st.get("stance", {}))
    B.update(clips.BREEZE)
    I = dict({"h.x": -.085, "h.y": -.035, "h.roll": -4.5, "h.yaw": -7, "spine.roll": 3.5, "chest.roll": 3, "chest.yaw": 5, "fL.x": .15, "fL.z": .10, "fL.yaw": 30, "fR.x": .015, "fR.z": -.02, "fR.yaw": 12, "lL.out": 10,
              "aL.swing": 2, "aL.abd": 13, "aL.elbow": 24, "aR.swing": -6, "aR.abd": 9, "aR.elbow": 16, "head.roll": -2, "head.yaw": 6, "chest.pitch": 0, "spine.pitch": 0, "aB.shup": 0, "neck.pitch": 2}, **st.get("idle", {}))
    return dict(clips.ex(B), **clips.ex(I))


def dead(t0, t1, a, b, soft=.05):
    """Keys for a movement at one constant pace that begins and ends at once: nothing alive moves like that. a, b: dicts with the same names."""
    f = min(soft, (t1 - t0) * .3)
    k = lambda u: {n: a[n] + (b[n] - a[n]) * u for n in a}
    e = f / (t1 - t0) * .45
    return [(t0, k(0)), (t0 + f, k(e)), (t1 - f, k(1 - e)), (t1, k(1))]


def steps(P, t, k, rest, seq, travel=None):
    """Places foot k: it stands where it is told and only moves while it is in the air. rest: dict with x z yaw pitch.
    seq: [(t0, t1, {x, z, yaw, pitch}, lift)]. travel: root's own way (x, z in leg lengths per frame): standing feet stay behind in the world."""
    tr = np.zeros((len(t), 2)) if travel is None else travel
    s = 1.0 if k == "l" else -1.0
    q = dict({"x": 0, "z": 0, "yaw": 0, "pitch": 0}, **rest)
    o = {n: np.full(len(t), float(q[n])) for n in q}
    y = np.zeros(len(t))
    lock = np.zeros((len(t), 2))                  # where the root was when the foot last came down
    last = np.zeros(2)
    lock[:] = tr[0]
    for t0, t1, to, lift in seq:
        u = np.clip((t - t0) / (t1 - t0), 0, 1)
        e = u * u * (3 - 2 * u)
        for n, v in to.items():
            o[n] = o[n] + (v - q[n]) * e
        q.update(to)
        i1 = int(np.searchsorted(t, t1 - 1e-6))
        i1 = min(i1, len(t) - 1)
        at = tr[i1]
        lock = lock * (1 - e[:, None]) + at * e[:, None]
        y += lift * np.sin(np.pi * u) ** 1.0 * ((u > 0) & (u < 1))
        o["pitch"] = o["pitch"] - 22 * np.sin(np.pi * u) * ((u > 0) & (u < 1)) * min(1, lift / .1)
    P["foot_%s.x" % k] = o["x"] + s * (lock - tr)[:, 0]
    P["foot_%s.z" % k] = o["z"] + (lock - tr)[:, 1]
    P["foot_%s.yaw" % k], P["foot_%s.pitch" % k], P["foot_%s.y" % k] = o["yaw"], o["pitch"], y
    P["leg_%s.ik" % k] = P.g("leg_%s.ik" % k, 1.0)


def shiver(P, t, t0, t1, parts, hz=12.5):
    """A tremble that never lasts long. parts: {name: amplitude}."""
    w = xf.sm(t0, t0 + .06, t) * xf.sm(t1, t1 - .06, t)
    for i, (n, a) in enumerate(parts.items()):
        P[n] = P.g(n) + a * w * np.sin(2 * np.pi * hz * t + i * 1.9)


def bake(rig, clip, drop=True):
    P, t, loop = clip
    rots, hips, rep, G, X = evaluate(rig, P, FPS, loop, None, autodrop=drop)
    return dict(t=t, rot=rots, hips=hips, loop=loop, rep=rep, X=X, G=G, pos={}, scale={}, note={})


def second_hand(rig, P, w, up, k="l", lead="hand_socket_r"):
    """Puts the other hand on the pole held in `lead`, `up` metres further along it, as far as w (0..1) says. Two passes: look where the pole is, then reach."""
    G, X = evaluate(rig, P, FPS, False, None)[3:]
    s = 1.0 if k == "l" else -1.0
    ax = xf.mv(G["hand_r"], rig.R[lead][:, 1])
    at = X[lead] + ax * up
    # hand frame: fingers down (-Y), the pole crosses the palm along Z; the back of the hand looks away from the chest
    to = xf.unit(X["neck"] - at)
    z = ax
    x = xf.unit(to - z * np.sum(to * z, -1, keepdims=True)) * -s
    R = np.stack([x, np.cross(z, x), z], -1)
    W = at - xf.mv(R, rig.grip)
    y, p, r = np.degrees(np.arctan2(R[:, 0, 2], R[:, 2, 2])), np.degrees(np.arcsin(np.clip(-R[:, 1, 2], -1, 1))), np.degrees(np.arctan2(R[:, 1, 0], R[:, 1, 1]))
    a = "arm_%s." % k
    h = "hand_%s." % k
    P[a + "ik"], P[a + "world"] = np.asarray(w, float), np.ones(P.F)
    for n, v in (("x", s * W[:, 0]), ("y", W[:, 1]), ("z", W[:, 2]), ("yaw", -s * y), ("pitch", -p), ("roll", s * r), ("turn", 0 * y)):
        P[h + n] = v
    return P


# ------------------------------------------------------------------ parts that are not cloth and not body
class Loose:
    """Extra bones of a figure: added after its clips are baked, so the shared rig never has to know them.
    parts: {bone: (parent, position, rest rotation or None)}. gone: which of them are absent unless a clip says otherwise."""

    def __init__(self, rig, parts, gone=()):
        self.rig, self.parts, self.gone = rig, parts, set(gone)

    def attach(self, cl):
        r = self.rig
        for b, (p, at, R) in self.parts.items():
            if b in r.names:
                continue
            r.names.append(b)
            r.parent[b], r.J[b], r.R[b] = p, np.array(at, float), np.eye(3) if R is None else np.array(R, float)
        for c in cl.values():
            F = len(c["t"])
            c.setdefault("pos", {}), c.setdefault("scale", {})
            for b, (p, at, R) in self.parts.items():
                if b not in c["rot"]:
                    c["rot"][b] = np.broadcast_to(np.eye(3), (F, 3, 3))
                if b not in c["scale"] and b in self.gone:
                    c["scale"][b] = np.full((F, 3), TINY)

    def frame(self, c, b):
        """World frame the part would have if it stayed where it belongs."""
        p, at, R = self.parts[b]
        G = np.broadcast_to(c["G"][p], (len(c["t"]), 3, 3))
        return G, c["X"][p] + xf.mv(G, np.array(at) - self.rig.J[p])

    def put(self, c, b, R, at):
        """Gives part b a world attitude and position over the clip (the hips' final position included)."""
        p = self.parts[b][0]
        G, X = np.broadcast_to(c["G"][p], (len(c["t"]), 3, 3)), c["X"][p] + (c["hips"] - c["X"]["hips"])
        Rp = self.rig.R[p]
        c["rot"][b] = Rp.T @ xf.T(G) @ R @ Rp            # parent rest frame -> delta
        c["pos"][b] = xf.mv(Rp.T @ xf.T(G), at - X)

    def crack(self, c, b, t0, push, spin, floor=.03, dt=.45, g=9.8):
        """The part breaks off at t0, flies along `push` (m/s, world), turns, and is gone when it reaches the snow."""
        t = c["t"]
        G, X = self.frame(c, b)
        X = X + (c["hips"] - c["X"]["hips"])
        i = min(int(np.searchsorted(t, t0)), len(t) - 1)
        s = np.maximum(t - t[i], 0)
        at = np.where((t >= t[i])[:, None], X[i] + np.array(push) * s[:, None] + np.array([0, -.5 * g, 0]) * (s ** 2)[:, None], X)
        at[:, 1] = np.where(t >= t[i], np.maximum(at[:, 1], floor), at[:, 1])
        ax = xf.unit(np.array(spin, float))
        w = np.linalg.norm(spin) * s * np.pi / 180
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Q = np.eye(3) + np.sin(w)[:, None, None] * K + (1 - np.cos(w))[:, None, None] * (K @ K)
        R = np.where((t >= t[i])[:, None, None], Q @ G[i], G)
        self.put(c, b, R, at)
        k = np.maximum(1 - xf.sm(.35 * dt, dt, s), TINY)
        c["scale"][b] = np.repeat(k[:, None], 3, 1)
