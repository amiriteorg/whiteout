"""A body made from the owner's sheet: a low mesh with one baked colour picture (adopted/NAME.npz), then whatever we model ourselves.
The npz holds v, t, uv (three corners each, v = 0 at the top as in glTF), picture (JPEG), white (uv of a white spot, for our own parts)."""
import os
import numpy as np
from chars.sculpt import Sculpt, rounded
from .kit import Clean
ADOPTED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "adopted")


class Painted(Clean):
    """adopt() first; every facet added after that is ours and coloured by its corners. The adopted body is neither painted nor shaded by us."""

    @staticmethod
    def load(name):
        return dict(np.load(os.path.join(ADOPTED, name + ".npz")))

    def adopt(self, d, weights, glow=None):
        """weights: one {bone: share} per place; glow: how much each place shines by itself, 0 to 1."""
        self.add_v(list(d["v"].astype(float)), list(weights))
        for f in d["t"]:
            self.add_f([int(i) for i in f], np.ones(3))
        self.nv, self.nf, self.own_uv, self.white = len(d["v"]), len(d["t"]), d["uv"].astype(float), d["white"]
        self.glow = np.zeros(self.nv) if glow is None else np.asarray(glow, float)
        self.image = (d["picture"].tobytes(), "image/jpeg")
        return self

    def _ours(self):
        o = Clean()
        o.v, o.w, o.f, o._sg = self.v, self.w, self.f[self.nf:], self._sg
        return o

    def finish(self, **k):
        if len(self.f) > self.nf:
            self.f = self.f[:self.nf] + self._ours().finish(**k).f
        return self

    def bake(self, **k):
        F = np.array([f[0] for f in self.f[:self.nf]])
        _, first, at = np.unique(np.c_[F.reshape(-1), np.round(self.own_uv.reshape(-1, 2), 6)], axis=0, return_index=True, return_inverse=True)
        src, tri = F.reshape(-1)[first], at.reshape(-1, 3)
        p, w = np.array(self.v)[src], [self.w[i] for i in src]
        n, c, uv = rounded(p, tri.reshape(-1)), np.c_[np.ones((len(p), 3)), 1 - self.glow[src]], self.own_uv.reshape(-1, 2)[first]
        if len(self.f) > self.nf:
            q = self._ours().bake(**dict(k, ao=False))
            tri = np.concatenate([tri, np.asarray(q[3]) + len(p)])
            p, n, c, w = np.concatenate([p, q[0]]), np.concatenate([n, q[1]]), np.concatenate([c, q[2]]), w + list(q[4])
            uv = np.concatenate([uv, np.tile(self.white, (len(q[0]), 1))])
        self.uv = uv
        return p, n, c, tri, w
