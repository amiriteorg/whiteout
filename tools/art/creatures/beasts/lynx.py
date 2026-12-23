"""Auroral Lynx: 1.1 m at the shoulder, night-blue and spotted, cream ruff, big snow paws, and the aurora burning on its ear tips. The skin comes from the
owner's sheet (adopted.py)."""
from .hunter import *
from .adopted import Skin, Bound, bind, _along, sm

H = 1.05
GLOW = .85


def geometry_():
    """Joints measured on the skin, metres. The sheet shows the lynx leaning forward with its hind feet far behind it: `stand` brings them in."""
    p = lambda y, z: (0, y, z)
    return dict(hips=p(.92, -.42), spine=p(.95, -.14), chest=p(.95, .16), neck=p(1.05, .42), head=p(1.24, .60), jaw=p(1.14, .72), ear=(.14, 1.41, .54), tail=(p(.92, -.62), p(.87, -.74), p(.81, -.84)), wide=1.0, stand=(0, .27),
                front=[(.40, .97), (.27, .66), (.405, .30), (.41, .13)], front_x=.19, hind=[(-.40, .93), (-.36, .57), (-.71, .43), (-.775, .13)], hind_x=.175)


def build():
    g = geometry_()
    S = Skin("lynx")
    S.plant(g)
    ex = []
    for k, s in (("l", 1), ("r", -1)):
        ex += [("tuft_%s_1" % k, "ear_" + k, (s * .155, 1.54, .46)), ("tuft_%s_2" % k, "tuft_%s_1" % k, (s * .23, 1.655, .32))]
    sk = Bound(g, ex, seat=SPEC["seat"])
    sk.fold = {"front": .60, "hind": .95}          # its shanks are long: folded further, the knees would come out over its back
    J = sk.J
    S.open_mouth((1.15, .77), (1.13, .87), .715)
    c, m = S.colours(), S.middles()
    S.glow = np.where((m[:, 1] > 1.5) & (c.max(1) > .72), GLOW, 0)

    tail = lambda p: sm(-.60, -.70, p[:, 2]) * sm(.62, .67, p[:, 1])
    ears = lambda p: sm(1.38, 1.46, p[:, 1]) * sm(.05, .09, p[:, 0]) * (1 - sm(.57, .63, p[:, 2]))
    held = lambda p: (p[:, 2] > .70) & (p[:, 1] > 1.08)

    def extra(p, W, at):
        """The aurora hangs on the tip of each ear."""
        for k, s in (("l", 1), ("r", -1)):
            q = (p[:, 1] > 1.47) & (p[:, 0] * s > 0)
            n = ["ear_" + k, "tuft_%s_1" % k, "tuft_%s_2" % k]
            x = [J[b] for b in n]
            W[q] = 0
            W[np.ix_(q, [at[b] for b in n])] = _along(p[q], x + [2 * x[2] - x[1]], n, [0, .035, .08])
        return W
    bind(S, sk, {"front": (.54, 1.05, .26), "hind": (.64, 1.05, .34)}, dict(wide=[.18, .18, .15, .10], dirs=[None, (0, 0, 1), (0, .1, 1), (0, .35, 1), (0, .35, 1)], split=.79, tail_at=(0, .75, -.88), tail_wide=.08), tail, ears, extra, held)

    def flame(p, C_, a):
        o = {}
        for k, ph in (("l", 0.0), ("r", .31)):
            for i in (1, 2):
                o["tuft_%s_%d.yaw" % (k, i)] = a * 7 * i * C_(ph + .16 * i, 2)
                o["tuft_%s_%d.pitch" % (k, i)] = a * 6 * i * C_(ph + .3 + .16 * i, 2)
        return o
    C, st, key = moves(sk, H, 1.8, 11.0, 26, 27, 2, -2, 0, 26, duty=(.60, .60), loose=flame, gallop=(.112, .112), walkname="prowl", stealth=.75, bob=.012, sink=(.0, .11), lift=(.09, .06), wphase=(.22, .72, 0, .5))
    u = H
    low = {"hips.y": -.29 * u, "hips.pitch": 2, "chest.pitch": 6, "neck.pitch": 34, "head.pitch": -32, "front_l.z": .16 * u, "front_r.z": .08 * u, "hind_l.z": .10 * u, "hind_r.z": .02 * u, "ears.pitch": -14, "hB.cannon": -22, "tail_1.pitch": -6}
    C["crouch"] = key(3.2, [(0, dict(low, **{"hips.x": 0, "hips.roll": 0, "tail_1.yaw": 0, "tail_2.yaw": 0, "head.yaw": 0, "ear_l.yaw": 0})), (.7, {"chest.pitch": 7.2, "head.yaw": 3, "tail_2.yaw": 18}), (1.0, {"tail_1.yaw": 14, "tail_2.yaw": -16}), (1.3, {"tail_1.yaw": -10, "tail_2.yaw": 14, "ear_l.yaw": 0}), (1.45, {"ear_l.yaw": 22}), (1.7, {"ear_l.yaw": 0, "chest.pitch": 5.6, "hips.x": 0, "tail_1.yaw": 0}),
                            (1.95, {"hips.x": .022 * u, "hips.roll": 3.5}), (2.2, {"hips.x": -.022 * u, "hips.roll": -3.5}), (2.45, {"hips.x": .018 * u, "hips.roll": 3, "tail_2.yaw": -12}), (2.7, {"hips.x": 0, "hips.roll": 0, "head.yaw": -2}), (3.2, {})], {}, True)
    C["leap"] = key(1.2, [(0, dict(low)), (.20, {"hips.y": -.25 * u, "hips.pitch": 3, "chest.pitch": 9, "ears.pitch": -26, "hips.z": .02 * u, "hB.cannon": -30, "front_l.z": .12 * u}),
                          (.36, {"hips.y": .06 * u, "hips.z": .10 * u, "hips.pitch": -30, "chest.pitch": -2, "neck.pitch": 10, "head.pitch": 2, "fB.y": .60 * u, "fB.z": .34 * u, "fB.cannon": 70, "fB.foot": 40, "hB.y": 0, "hB.z": -.24 * u, "hB.foot": 46, "hB.cannon": 44, "tail_1.pitch": 24}),
                          (.56, {"hips.y": .62 * u, "hips.z": .10 * u, "hips.pitch": -10, "spine.pitch": -6, "chest.pitch": -8, "neck.pitch": -2, "head.pitch": 4, "jaw.pitch": 22, "fB.y": .86 * u, "fB.z": .52 * u, "fB.cannon": 4, "fB.foot": -16, "front_l.x": .05 * u, "front_r.x": .05 * u, "hB.y": .50 * u, "hB.z": -.56 * u, "hB.cannon": 72, "hB.foot": 76}),
                          (.76, {"hips.y": .30 * u, "hips.z": .06 * u, "hips.pitch": 20, "spine.pitch": 4, "chest.pitch": 8, "neck.pitch": -6, "jaw.pitch": 26, "fB.y": .10 * u, "fB.z": .34 * u, "fB.cannon": -22, "fB.foot": -8, "hB.y": .58 * u, "hB.z": -.12 * u, "hB.cannon": 50, "hB.foot": 40}),
                          (.84, {"fB.y": 0, "fB.z": .24 * u, "fB.foot": 0, "hips.y": .06 * u, "jaw.pitch": 8}), (.96, {"hips.y": -.28 * u, "hips.z": .02 * u, "hips.pitch": 8, "chest.pitch": 14, "neck.pitch": 20, "head.pitch": -18, "fB.cannon": 8, "hB.y": 0, "hB.z": .16 * u, "hB.cannon": -26, "hB.foot": 0, "front_l.x": 0, "front_r.x": 0, "jaw.pitch": 0, "tail_1.pitch": 10}),
                          (1.2, dict(low, **{"hips.z": 0, "spine.pitch": 0, "fB.cannon": 0, "hips.y": -.27 * u}))], {})
    return sk, S, C, dict(prowl=1.8, run=11.0)


SPEC = dict(height=1.1, budget=7000, seat=(0, 1.20, -.12), loops=["idle", "crouch", "prowl", "run"], notes="leap starts and ends in the crouch, body stays over the root: move the root about 6 m between 0.30 and 0.84 s")
