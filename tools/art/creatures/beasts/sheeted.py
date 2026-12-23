"""Creatures whose body comes from the owner's sheet by way of Tripo Studio: a finished low mesh with its own colour picture, put on our skeleton.

adopted/NAME.npz: v (n,3) and t (m,3) in metres of the game (+Z ahead, +Y up, +X the animal's left), l (m,) what every facet is made of, uv (m,3,2) with
v counted from above, as glTF does. adopted/NAME.jpg: the picture. adopted/NAME.provenance.json: where they come from.
A facet that shines says so in its corners (alpha = 1 - emission); everything else is white and shows the picture as it is."""
import json
import os
import numpy as np
from chars.sculpt import Sculpt
from soften import rounded

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adopted")


class Painted(Sculpt):
    def adopt(self, V, W, F, uv, shine, name):
        """W: weights (n,bones) with the bones' names, or a list of dicts. shine (m,): how much each facet glows."""
        self.v, self.w = [np.array(p, float) for p in V], list(W)
        self.tri, self.body_uv, self.shine = np.asarray(F, int), np.asarray(uv, float), np.asarray(shine, float)
        self.image = open(os.path.join(HERE, name + ".jpg"), "rb").read(), "image/jpeg"
        return self

    def finish(self, **k):
        return self

    def bake(self, **k):
        F = self.tri
        key = np.concatenate([F.reshape(-1, 1).astype(float), np.round(self.body_uv.reshape(-1, 2), 6), np.repeat(self.shine, 3)[:, None]], 1)
        _, first, at = np.unique(key, axis=0, return_index=True, return_inverse=True)
        src, tri = F.reshape(-1)[first], at.reshape(-1, 3)
        p = np.array(self.v)[src]
        c = np.ones((len(p), 4))
        c[:, 3] = 1 - np.repeat(self.shine, 3)[first]
        self.uv = self.body_uv.reshape(-1, 2)[first]
        return p, rounded(p, tri.reshape(-1)), c, tri, [self.w[i] for i in src]


def load(name):
    z = np.load(os.path.join(HERE, name + ".npz"))
    return {k: z[k] for k in z.files}


def off(P, a, b):
    """How far every place is from the line a-b, and how far along it (0 to 1) it stands."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip((P - a) @ d / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=1), t


def near(P, bones, names, soft=.04, power=3.0):
    """Weights (n, names) by how close a place is to each bone. bones: (name, a, b, radius at a, radius at b, mask or None); a place inside the radius is
    as good as on the bone. The nearer bone wins, more so the higher the power; masks keep a bone off what it doesn't own."""
    W = np.zeros((len(P), len(names)))
    for n, a, b, ra, rb, m in bones:
        d, t = off(P, a, b)
        w = (soft / (soft + np.maximum(d - ra - (rb - ra) * t, 0) + .25 * d)) ** power
        j = names.index(n)
        W[:, j] = np.maximum(W[:, j], w if m is None else np.where(m, w, 0))
    return W / np.maximum(W.sum(1, keepdims=True), 1e-12)


def smooth(W, F, held, rounds, amount=.6):
    """Weights run on over the surface: every corner goes some of the way to the mean of its neighbours. held: corners that keep what they have."""
    n = len(W)
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    deg = np.bincount(E.reshape(-1), minlength=n).astype(float)
    k = np.where(held | (deg == 0), 0, amount)[:, None]
    for _ in range(rounds):
        s = np.zeros_like(W)
        np.add.at(s, E[:, 0], W[E[:, 1]])
        np.add.at(s, E[:, 1], W[E[:, 0]])
        W = W * (1 - k) + s / np.maximum(deg, 1)[:, None] * k
    return W


def named(W, names, most=4):
    """(n,bones) -> one dict for every place, its strongest bones only."""
    out = []
    for r in W:
        k = np.argsort(-r)[:most]
        k = k[r[k] > .004]
        s = r[k].sum()
        out.append({names[i]: float(r[i] / s) for i in k})
    return out


def corners(F, facets, n):
    """Which of n corners belong to these facets."""
    m = np.zeros(n, bool)
    m[F[facets].reshape(-1)] = True
    return m


def provenance(name):
    p = os.path.join(HERE, name + ".provenance.json")
    return "tools/art/creatures/adopted/%s.provenance.json" % name if os.path.exists(p) and json.load(open(p)) else None
