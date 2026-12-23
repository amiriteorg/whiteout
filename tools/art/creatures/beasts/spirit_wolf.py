"""Winter Wolf Spirit: 1.3 m at the shoulder, pale and faceted, with a mane of ice that shines. The skin comes from the owner's sheet (adopted.py)."""
from .hunter import *
from .adopted import Skin, Bound, bind, sm

H = 1.20


def geometry_():
    """Joints measured on the skin, metres."""
    p = lambda y, z: (0, y, z)
    return dict(hips=p(1.05, -.44), spine=p(1.08, -.14), chest=p(1.06, .14), neck=p(1.13, .52), head=p(1.38, .80), jaw=p(1.285, .95), ear=(.115, 1.56, .80), tail=(p(1.02, -.52), p(.72, -.74), p(.44, -.95)), wide=1.0,
                front=[(.42, 1.06), (.29, .70), (.425, .33), (.42, .115)], front_x=.155, hind=[(-.42, 1.00), (-.285, .67), (-.525, .415), (-.525, .115)], hind_x=.145)


def build():
    g = geometry_()
    S = Skin("spirit_wolf")
    S.plant(g)
    sk = Bound(g, [("mane", "chest", (0, 1.24, .40)), ("wisp_1", "tail_3", (0, .30, -1.07)), ("wisp_2", "wisp_1", (0, .19, -1.19))], seat=SPEC["seat"])
    S.open_mouth((1.253, 1.035), (1.212, 1.20), .96)
    c = S.colours()
    m = S.middles()
    S.glow = np.where((c[:, 2] - c[:, 0] > .13) & (m[:, 2] < .80) | (m[:, 1] > 1.31) & (m[:, 2] < .42), GLOW, 0)      # up there even the pale ends are ice

    def tail(p):
        """Behind and between the haunches; the locks over its root go halfway."""
        return sm(-.50, -.62, p[:, 2]) * np.where(p[:, 1] < .5, sm(-.60, -.64, p[:, 2] - .10 * (p[:, 1] < .45)), 1) * (1 - .6 * sm(1.0, 1.15, p[:, 1]))

    ears = lambda p: sm(1.53, 1.61, p[:, 1]) * sm(.70, .74, p[:, 2]) * sm(.03, .06, p[:, 0])
    held = lambda p: (p[:, 2] > .92) & (p[:, 1] > 1.15)
    ice = np.unique(S.t[S.glow > 0])

    def extra(p, W, at):
        """The mane shares one mix of shoulders and neck, so that no blade bends along its length."""
        q = p[ice]
        n = .36 * sm(.95, 1.25, q[:, 1])
        W[ice] = 0
        W[ice, at["neck"]], W[ice, at["mane"]] = n, 1 - n
        return W
    bind(S, sk, {"front": (.72, 1.12, .30), "hind": (.74, 1.16, .34)}, dict(wide=[.20, .18, .16, .12], dirs=[None, (0, 0, 1), (0, .1, 1), (0, .35, 1), (0, .35, 1)], split=.84, tail_at=(0, .44, -.95), tail_wide=.10, tail_more=["wisp_1", "wisp_2"]), tail, ears, extra, held)

    def drift(p, C_, a):
        return {"wisp_1.yaw": a * 9 * C_(.3), "wisp_2.yaw": a * 14 * C_(.46), "wisp_1.pitch": a * 6 * C_(.1), "wisp_2.pitch": a * 9 * C_(.26), "tail_2.pitch": 2 * a * C_(.0), "tail_3.pitch": 3 * a * C_(.05)}
    C, st, key = moves(sk, H, 1.8, 9.5, 23, 27, 6, -6, -6, 24, duty=(.60, .60), loose=drift, gallop=(.112, .112), lift=(.12, .09), sink=(.045, .10))
    del C["look"]                    # not in the contract
    u = H
    n0, h0, t0 = 6, -6, -6
    C["howl"] = key(3.8, [(0, {"neck.pitch": n0, "head.pitch": h0, "jaw.pitch": 0, "chest.pitch": 0, "ears.pitch": 0}), (.45, {"neck.pitch": n0 + 16, "head.pitch": h0 + 8, "chest.pitch": 4, "jaw.pitch": 3, "hips.y": -.04 * u}), (1.05, {"neck.pitch": -40, "head.pitch": -40, "chest.pitch": -8, "jaw.pitch": 17, "ears.pitch": -34, "tail_1.pitch": -16, "hips.y": -.03 * u, "front_l.z": .06 * u}),
                          (1.5, {"neck.pitch": -45, "head.pitch": -45, "jaw.pitch": 23, "chest.pitch": -10}), (2.0, {"neck.pitch": -43, "head.pitch": -42, "jaw.pitch": 18, "neck.yaw": 5}), (2.6, {"neck.pitch": -45, "head.pitch": -45, "jaw.pitch": 22, "chest.pitch": -9, "neck.yaw": -4}), (3.1, {"neck.pitch": -30, "head.pitch": -26, "jaw.pitch": 7, "ears.pitch": -18, "neck.yaw": 0}),
                          (3.8, {"neck.pitch": n0, "head.pitch": h0, "jaw.pitch": 0, "chest.pitch": 0, "ears.pitch": 0, "tail_1.pitch": t0, "hips.y": -.02 * u, "front_l.z": .035 * u})], st)
    gr = {"neck.pitch": 36, "head.pitch": -28, "chest.pitch": 9, "hips.pitch": 3, "hips.y": -.13 * u, "ears.pitch": -44, "jaw.pitch": 8, "tail_1.pitch": -24, "front_l.z": .15 * u, "front_r.z": .03 * u, "hB.cannon": -8}
    C["growl"] = key(2.4, [(0, dict(gr, **{"head.yaw": 0, "hips.x": 0})), (.2, {"jaw.pitch": 12, "head.yaw": 1.6}), (.4, {"jaw.pitch": 8, "head.yaw": -1.6, "chest.pitch": 10}), (.7, {"jaw.pitch": 13, "head.yaw": 1.8, "neck.pitch": 33, "hips.x": .015 * u}), (1.0, {"jaw.pitch": 9, "head.yaw": -1.2}), (1.3, {"jaw.pitch": 14, "head.yaw": 1.2, "chest.pitch": 7.5}), (1.7, {"jaw.pitch": 9, "hips.x": -.015 * u, "neck.pitch": 38, "head.yaw": -1.5}), (2.05, {"jaw.pitch": 13, "head.yaw": 1}), (2.4, gr)], st, True)
    C["fade"] = key(1.6, [(0, {"hips.y": -.02 * u, "neck.pitch": n0, "neck.yaw": 0}), (.5, {"neck.pitch": -16, "head.pitch": 8, "neck.yaw": 24, "head.yaw": 16, "ears.pitch": -10, "hips.y": 0}), (1.0, {"hips.y": .06 * u, "neck.pitch": -24, "chest.pitch": -6, "aB.y": .05 * u, "aB.foot": 20, "tail_1.pitch": -30}), (1.6, {"hips.y": .55 * u, "aB.y": .62 * u, "hips.z": -.35 * u, "aB.z": -.35 * u})], st, False, 2.0)
    p = C["fade"]["t"] / 1.6
    s = np.maximum(1 - xf.sm(.42, 1.0, p), .01)
    C["fade"]["scale"] = {"hips": np.stack([s, np.maximum(s ** .8, .01), np.maximum(s ** .6 * (1 + .25 * np.sin(np.pi * np.clip((p - .4) / .6, 0, 1))), .01)], 1)}
    return sk, S, C, dict(walk=1.8, run=9.5)


GLOW = .55
SPEC = dict(height=1.3, budget=7000, seat=(0, 1.32, -.20), loops=["idle", "walk", "run", "growl"], notes="fade ends with the hips bone scaled to 0.01, blown up and back; spawn snow over the last half")
