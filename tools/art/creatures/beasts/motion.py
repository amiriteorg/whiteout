"""How the four-legged animals of the turnaround sheets move. Lengths in shoulder heights u. The first frame of idle is the stand of the drawing."""
import math
import numpy as np
from .kit import LEGS, SEG, fk, keyed, smooth, xf, FPS
from .stride import travel, clear_paws, land

SLOW = ("idle", "look", "graze", "sniff", "howl", "growl", "bite", "stamp")


class Mover:
    """sk, S: rig and sculpt. u: shoulder height. stag: how far the paws stand apart in the drawing (front, hind; metres). nose: its tip in the rest pose.
    stand: more curves of the standing pose. ears: how far they may turn."""

    def __init__(self, sk, S, u, stag, nose, stand=None, ears=1.0, tailmin=.03):
        self.sk, self.S, self.u, self.nose, self.C, self.speeds, self.ears, self.tailmin = sk, S, u, np.array(nose, float), {}, {}, ears, tailmin
        f, h = stag
        self.st = dict({"front_l.z": -f, "front_r.z": f, "hind_l.z": h, "hind_r.z": -h, "neck.pitch": 0, "head.pitch": 0, "tail_1.pitch": 0}, **(stand or {}))

    # ---- helpers
    def at(self, d, bone="head", p=None):
        """Where a point of a bone goes in a pose."""
        c = self.sk.solve({k: np.array([float(v)] * 2) for k, v in d.items()}, np.array([0, 1.0]), False)
        G, X = fk(self.sk, c)
        p = self.nose if p is None else np.array(p, float)
        return G[bone][0] @ (p - self.sk.J[bone]) + X[bone][0]

    def bow(self, y, face=40.0, **more):
        """The head goes down until the nose is y metres above the ground, the face `face` degrees below the level."""
        d = dict(self.st, **more)
        lo, hi = -20.0, 125.0
        for _ in range(26):
            n = (lo + hi) / 2
            d["neck.pitch"] = n
            d["head.pitch"] = face - sum(d.get(b + ".pitch", 0) for b in ("hips", "spine", "chest", "neck"))
            if self.at(d)[1] > y:
                lo = n
            else:
                hi = n
        return {k: v for k, v in d.items() if self.st.get(k) != v}

    def key(self, name, T, keys, loop=False, base=None, breath=2, amp=1.0, tail=1.0):
        """keyed() with breath, and a tail that never quite hangs still."""
        sk, u = self.sk, self.u
        old = sk.solve

        def solve(P, t, l):
            q = t / t[-1]
            w = lambda ph, h=1: np.sin(2 * np.pi * (h * q - ph)) + np.sin(2 * np.pi * ph)
            e = 1.0 if l else np.sin(np.pi * q) ** .5
            more = {"chest.pitch": -.7 * amp * w(0, breath), "hips.y": .0035 * u * amp * w(.05, breath), "neck.pitch": .9 * amp * w(.08, breath),
                    "tail_1.yaw": 3.0 * tail * w(.0), "tail_2.yaw": 5.0 * tail * w(.10), "tail_3.yaw": 7.0 * tail * w(.22), "tail_2.pitch": 1.2 * tail * w(.15, breath), "tail_3.pitch": 1.8 * tail * w(.25, breath)}
            return old({k: P.get(k, 0) + more.get(k, 0) * e for k in set(P) | set(more)}, t, l)
        try:
            sk.solve = solve
            self.C[name] = keyed(sk, T, keys, dict(self.st, **(base or {})), loop)
        finally:
            del sk.solve
        return self.C[name]

    # ---- the clips
    def idle(self, T=4.8, turn=1.0, roll=5):
        u, e, n, h = self.u, self.ears, self.st["neck.pitch"], self.st["head.pitch"]
        self.key("idle", T, [(0, {"head.yaw": 0, "neck.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "hips.x": 0, "head.roll": 0, "hips.roll": 0, "neck.pitch": n, "head.pitch": h}), (.16 * T, {"head.yaw": 6 * turn, "neck.yaw": 2 * turn, "ear_l.yaw": 0}), (.20 * T, {"ear_l.yaw": 26 * e}), (.27 * T, {"ear_l.yaw": 0}),
                             (.36 * T, {"head.yaw": 10 * turn, "neck.yaw": 6 * turn, "hips.x": .014 * u, "hips.roll": 1.2, "neck.pitch": n - 2}), (.46 * T, {"head.roll": 0, "ear_r.yaw": 0}), (.53 * T, {"head.roll": roll, "ear_r.yaw": 22 * e}), (.60 * T, {"head.roll": roll * .6, "ear_r.yaw": 0}),
                             (.76 * T, {"head.yaw": -7 * turn, "neck.yaw": -5 * turn, "hips.x": -.004 * u, "hips.roll": 0, "head.roll": 0, "neck.pitch": n + 1.5}), (T, {})], True)

    def look(self, T=2.0, up=11, turn=1.0, roll=9):
        n, h, t = self.st["neck.pitch"], self.st["head.pitch"], self.st["tail_1.pitch"]
        self.key("look", T, [(0, {"neck.pitch": n, "head.pitch": h, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "ears.pitch": 0, "head.roll": 0, "tail_1.pitch": t}), (.10 * T, {"neck.pitch": n - up * 1.15, "head.pitch": h + up * .6, "ears.pitch": 9 * self.ears}), (.22 * T, {"neck.yaw": 10 * turn, "head.yaw": 22 * turn}),
                             (.33 * T, {"neck.yaw": 30 * turn, "head.yaw": 28 * turn, "chest.yaw": 5 * turn, "tail_1.pitch": t + 9}), (.52 * T, {"neck.yaw": 31 * turn, "head.yaw": 29 * turn, "head.roll": 0, "neck.pitch": n - up}), (.60 * T, {"head.roll": roll}), (.74 * T, {"head.roll": roll * .8, "neck.yaw": 30 * turn, "head.yaw": 27 * turn, "chest.yaw": 4 * turn, "neck.pitch": n - up}),
                             (.86 * T, {"head.yaw": 6 * turn, "neck.yaw": 13 * turn}), (T, {"neck.pitch": n, "head.pitch": h, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "ears.pitch": 0, "head.roll": 0, "tail_1.pitch": t})], breath=1)

    def down(self, name, T, d, chew=0.0, sweep=8.0, nod=5.0, beats=8):
        """Nose at the ground: sniffing (short nods along a trail) or grazing (the jaw works, the head tears and moves on). d: from bow()."""
        ks = [(0, dict(d, **{"neck.yaw": -sweep * .5, "head.yaw": 0, "jaw.pitch": 0, "ear_l.yaw": 0, "ear_r.yaw": 0}))]
        h, n = d["head.pitch"], d["neck.pitch"]
        for i in range(1, beats * 2):
            q = i / (beats * 2)
            k = {"head.pitch": h - nod * (i % 2), "jaw.pitch": chew * (i % 2)}
            if i % 4 == 2:
                k["neck.pitch"] = n - 1.6 * (1 - 2 * (i % 8 == 2))
            ks.append((q * T, k))
        ks += [(.30 * T, {"neck.yaw": sweep, "head.yaw": 4}), (.42 * T, {"ear_l.yaw": 0}), (.47 * T, {"ear_l.yaw": 28 * self.ears}), (.54 * T, {"ear_l.yaw": 0, "neck.yaw": sweep * 1.1, "head.yaw": 5}), (.70 * T, {"ear_r.yaw": 0}), (.75 * T, {"ear_r.yaw": 24 * self.ears}), (.82 * T, {"ear_r.yaw": 0, "neck.yaw": -sweep * .6, "head.yaw": -3}), (T, dict(d))]
        by = {}
        for t, k in sorted(ks, key=lambda a: a[0]):
            by.setdefault(round(t, 4), {}).update(k)
        self.key(name, T, sorted(by.items()), True, amp=.6)

    def go(self, name, speed, frames, style, **o):
        o = dict(o)
        a = dict({"neck.pitch": self.st["neck.pitch"], "tail_1.pitch": self.st["tail_1.pitch"]}, **o.pop("add", {}))
        fps = o.get("fps", 60)
        c = travel(self.sk, self.u, speed, frames, style, add=a, **o)
        clear_paws(self.sk, self.S, c)
        self.C[name], self.speeds[name] = c, speed
        c["fps"] = fps
        return c

    def jump(self, T=.85, k=1.0):
        u, n, h, t = self.u, self.st["neck.pitch"], self.st["head.pitch"], self.st["tail_1.pitch"]
        q = T / .85
        J = [(0, {"hips.y": 0}), (.17 * q, {"hips.y": -.19 * u, "hips.pitch": -5, "chest.pitch": 3, "neck.pitch": n + 14, "hB.cannon": -18, "ears.pitch": -14, "tail_1.pitch": t - 4}),
             (.30 * q, {"hips.y": .13 * u * k, "hips.pitch": -28, "chest.pitch": 4, "fB.y": .42 * u * k, "fB.z": .22 * u, "fB.cannon": 90, "fB.foot": 58, "hB.y": 0, "hB.z": -.16 * u, "hB.foot": 42, "hB.cannon": 40, "neck.pitch": n + 2}),
             (.48 * q, {"hips.y": .42 * u * k, "hips.pitch": -2, "spine.pitch": -4, "hB.y": .44 * u * k, "hB.z": -.40 * u, "hB.cannon": 64, "hB.foot": 68, "fB.y": .46 * u * k, "fB.z": .32 * u, "fB.cannon": 44, "tail_1.pitch": t + 30, "ears.pitch": -22}),
             (.64 * q, {"hips.y": .15 * u * k, "hips.pitch": 18, "spine.pitch": 0, "fB.y": 0, "fB.z": .20 * u, "fB.cannon": -20, "fB.foot": 0, "hB.y": .36 * u * k, "hB.z": -.02 * u, "neck.pitch": n - 13, "tail_1.pitch": t + 22}),
             (.73 * q, {"hips.y": -.14 * u, "hips.pitch": 6, "fB.z": .05 * u, "fB.cannon": 0, "hB.y": 0, "hB.z": .12 * u, "hB.cannon": -22, "hB.foot": 0}),
             (T, {"hips.y": 0, "hips.pitch": 0, "chest.pitch": 0, "neck.pitch": n, "head.pitch": h, "tail_1.pitch": t, "ears.pitch": 0, "aB.cannon": 0, **{k_: v for k_, v in self.st.items() if k_[:5] in ("front", "hind_") and k_.endswith(".z")}})]
        self.C["jump"] = keyed(self.sk, T, J, self.st)
        land(self.sk, self.S, self.C["jump"])

    # ---- afterwards
    def tails(self):
        """The tail is lifted at its root by just as much as keeps the brush off the snow."""
        sk, S = self.sk, self.S
        ids = [i for i, w in enumerate(S.w) if w and all(b.startswith("tail_") for b in w)]
        if not ids:
            return
        pts = np.array([S.v[i] for i in ids])
        for c in self.C.values():
            R, X = fk(sk, c)
            P = np.zeros((len(c["t"]), len(pts), 3))
            for b in ("tail_1", "tail_2", "tail_3"):
                w = np.array([S.w[i].get(b, 0.0) for i in ids])
                P += (((pts - sk.J[b]) @ xf.T(R[b]) + (X[b] - X["tail_1"])[:, None]) @ R["tail_1"]) * w[None, :, None]
            low = lambda a: np.einsum("fvi,fi->fv", P, (R["tail_1"] @ xf.rx(a))[:, 1]).min(1) + X["tail_1"][:, 1]
            z = np.zeros(len(P))
            if low(z).min() >= self.tailmin:
                continue
            lo, hi = z.copy(), z + 60.0
            for _ in range(12):
                m = (lo + hi) / 2
                ok = low(m) >= self.tailmin
                lo, hi = np.where(ok, lo, m), np.where(ok, m, hi)
            hi = np.where(low(z) >= self.tailmin, 0, hi)
            c["rot"]["tail_1"] = c["rot"]["tail_1"] @ xf.rx(np.maximum(hi, smooth(hi, c["loop"], 3)))

    def report(self):
        """-> {clip: (worst slide %, lowest paw mm, lowest tail mm, least knee bend)}, measured on the finished curves."""
        sk, S, out = self.sk, self.S, {}
        V = np.array(S.v)
        for n, c in self.C.items():
            G, X = fk(sk, c)
            low, slide = 9.0, 0.0
            for e, k, _ in LEGS:
                b = "%s_foot_%s" % (e, k)
                p = V[[i for i, w in enumerate(S.w) if w.get(b, 0) > .99]]
                q = (p - sk.J[b]) @ xf.T(G[b]) + X[b][:, None]
                low = min(low, q[..., 1].min())
                if n in self.speeds:
                    v = self.speeds[n]
                    dt = np.diff(c["t"])
                    y = np.maximum(q[1:, :, 1], q[:-1, :, 1])
                    j = y.argmin(1)
                    r = np.arange(len(j))
                    on = y[r, j] < .004
                    d = (q[1:] - q[:-1])[r, j] / dt[:, None]
                    if on.any():
                        slide = max(slide, float(np.hypot(d[on, 0], d[on, 2] + v).max()) / v * 100)
            t = V[[i for i, w in enumerate(S.w) if any(b.startswith("tail_") for b in w)]]
            tl = 9.0
            if len(t):
                W = [w for w in S.w if any(b.startswith("tail_") for b in w)]
                q = sum(((t - sk.J[b]) @ xf.T(G[b]) + X[b][:, None])[..., 1] * np.array([w.get(b, 0) for w in W]) for b in {b for w in W for b in w})
                tl = q.min()
            bend = 180.0
            for e, k, _ in LEGS:
                a, b, d = (X["%s_%s_%s" % (e, s, k)] for s in SEG[:3])
                x, y = xf.unit(b - a), xf.unit(d - b)
                bend = min(bend, float(np.degrees(np.arccos(np.clip((x * y).sum(1), -1, 1))).min()))
            out[n] = (round(slide, 1), round(low * 1000, 1), round(tl * 1000), round(bend))
        return out
