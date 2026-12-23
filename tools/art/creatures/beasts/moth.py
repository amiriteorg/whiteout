"""Lantern Moth: 16 cm of folded light. One mesh, no bones; the game flutters it."""
from .kit import *
from .kit import _face
LAMP, PALE_, EDGE, BODY = lin("#FFD98E"), lin("#FFF0CB"), lin("#F2B88C"), lin("#8A7F92")


def build():
    S = Sculpt()
    up = lambda x, z: np.array([x, .10 * x * (1 + 6 * x) + .004, z])
    fore = [up(.006, .014), up(.042, .040), up(.079, .036), up(.066, .004), up(.034, -.006), up(.006, -.004)]
    hind = [up(.006, -.002), up(.036, -.008), up(.055, -.030), up(.036, -.058), up(.020, -.036), up(.006, -.016)]
    for s in (1, -1):
        for w, dy in ((fore, 0.0), (hind, -.003)):
            v = [p * [s, 1, 1] + [0, dy, 0] for p in w]
            f = [((0, 1, 5), PALE_), ((1, 4, 5), LAMP), ((1, 3, 4), lt(LAMP, .2)), ((1, 2, 3), EDGE)]
            for o in (1, -1):
                i = S.add_v(v, None)
                _face(S, i, v, [(q, c if o > 0 else dk(c, .06)) for q, c in f], np.array([0, float(o), 0]), .9)
    ring = lambda z, r: np.array([[r, .002, z], [0, .002 + r, z], [-r, .002, z], [0, .002 - r, z]])
    S.shell([ring(.018, .0045), ring(.004, .0075), ring(-.030, .003)], BODY, None, True, True)
    for s in (1, -1):
        v = [np.array(p) for p in ((s * .002, .005, .018), (s * .005, .005, .018), (s * .019, .016, .036))]
        i = S.add_v(v, None)
        S.add_f([i, i + 1, i + 2], BODY)
        S.add_f([i, i + 2, i + 1], BODY)
    return None, S, {}, {}


SPEC = dict(height=.02, budget=60, ao=.01, loops=[], notes="wings lie in the XZ plane, raised slightly; fold them about the Z axis by |x|")
