"""Glacier Bear: 1.5 m at the shoulder, cream and heavy, with ice grown into its shoulders; a person can ride it. The skin comes from the owner's sheet (adopted.py)."""
from .hunter import *
from .adopted import Skin, Bound, bind, sm

H = 1.12
GLOW = .5


def geometry_():
    """Joints measured on the skin, metres."""
    p = lambda y, z: (0, y, z)
    return dict(hips=p(1.05, -.68), spine=p(1.10, -.32), chest=p(1.10, .06), neck=p(1.24, .44), head=p(1.50, .70), jaw=p(1.41, .88), ear=(.20, 1.67, .70), tail=(p(1.08, -1.02), p(.88, -1.09), p(.68, -1.08)), wide=1.3, bend=.09, stand=(0, .06),
                front=[(.24, 1.08), (.07, .68), (.23, .31), (.27, .14)], front_x=.31, hind=[(-.72, 1.02), (-.56, .60), (-.93, .33), (-.92, .14)], hind_x=.245)


def build():
    g = geometry_()
    S = Skin("bear")
    S.plant(g)
    sk = Bound(g, seat=SPEC["seat"])
    sk.fold = {"front": .60, "hind": .80}
    S.open_mouth((1.40, .95), (1.385, 1.08), .87)
    c, m = S.colours(), S.middles()
    ice = (c[:, 2] - c[:, 0] > .04) & (np.abs(m[:, 0]) > .30) & (m[:, 1] > .95) & (m[:, 2] > .03)
    S.glow = np.where(ice, GLOW, 0)
    ice = np.unique(S.t[ice])

    tail = lambda p: sm(-.98, -1.06, p[:, 2]) * sm(1.12, .90, p[:, 1]) * sm(.20, .10, np.abs(p[:, 0]))
    ears = lambda p: sm(1.64, 1.70, p[:, 1]) * sm(.11, .15, p[:, 0]) * sm(.60, .64, p[:, 2]) * (1 - sm(.77, .81, p[:, 2]))
    held = lambda p: (p[:, 2] > .86) & (p[:, 1] > 1.28)

    def extra(p, W, at):
        """The ice sits fast on the shoulders."""
        W[ice] = 0
        W[ice, at["chest"]] = 1
        return W
    bind(S, sk, {"front": (.60, 1.12, .36), "hind": (.43, 1.05, .46)}, dict(wide=[.24, .24, .20, .14], dirs=[None, (0, 0, 1), (0, .1, 1), (0, .35, 1), (0, .35, 1)], split=.58, tail_at=(0, .52, -1.07), tail_wide=.10), tail, ears, extra, held, rounds=9)

    # ------------------------------------------------------------------ how it moves: heavy, rolling, the head low
    u = H
    n0, h0 = 10, -8
    foot = ([0, .62, 1], [0, 0, 30], [0, .35, .8, 1], [30, 46, 2, 0])
    roll = lambda p, C_, a: {"hips.roll": 2.5 * C_(.30), "chest.roll": -2.5 * C_(.36), "hips.x": .016 * u * C_(.32), "neck.yaw": 2.5 * C_(.22), "neck.pitch": 2 * C_(.3, 2)}
    walk, _, _ = moves(sk, H, 1.4, 6.5, 32, 34, n0 + 6, h0 - 2, 0, 16, duty=(.64, .64), loose=roll, lift=(.13, .10), sink=(.05, .09), foot=foot)
    calm = lambda p, C_, a: {"tail_1.pitch": -14 + 0 * p} if a > 1 else {}          # a short tail does not stream behind it at a run
    C, st, key = moves(sk, H, 1.4, 6.5, 32, 34, n0, h0, 0, 17, loose=calm, duty=(.64, .64), gallop=(.18, .18), sink=(.05, .09), foot=foot)
    C["walk"] = walk["walk"]
    gr = {"neck.pitch": 26, "head.pitch": -20, "chest.pitch": 7, "hips.pitch": 2, "hips.y": -.12 * u, "ears.pitch": -30, "jaw.pitch": 13, "front_l.z": .12 * u, "front_r.z": .02 * u, "hips.x": 0, "head.yaw": 0}
    C["growl"] = key(2.6, [(0, gr), (.25, {"jaw.pitch": 18, "head.yaw": 2}), (.5, {"jaw.pitch": 13, "head.yaw": -2, "chest.pitch": 8}), (.85, {"jaw.pitch": 20, "head.yaw": 3, "neck.pitch": 22, "hips.x": .025 * u}), (1.2, {"jaw.pitch": 14, "head.yaw": -1.5}), (1.55, {"jaw.pitch": 20, "head.yaw": 1.5, "chest.pitch": 5.5}), (1.95, {"jaw.pitch": 14, "hips.x": -.025 * u, "neck.pitch": 28, "head.yaw": -2}), (2.3, {"jaw.pitch": 18, "head.yaw": 1}), (2.6, gr)], st, True)
    base = {k: v for k, v in st.items()}
    paws = lambda y, z, c, f, dy=0, dz=0: {"front_l.y": y, "front_l.z": z, "front_l.cannon": c, "front_l.foot": f, "front_r.y": y + dy, "front_r.z": z + dz, "front_r.cannon": c + 8 * (dy != 0), "front_r.foot": f}
    four = {"hips.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "hips.z": 0, "neck.pitch": n0, "head.pitch": h0, "jaw.pitch": 0, "hips.y": st["hips.y"], "ears.pitch": 0, "hB.cannon": 0, "front_l.y": 0, "front_l.z": st["front_l.z"], "front_l.cannon": 0, "front_l.foot": 0, "front_r.y": 0, "front_r.z": st["front_r.z"], "front_r.cannon": 0, "front_r.foot": 0}
    up = dict({"hips.pitch": -52, "spine.pitch": -7, "chest.pitch": -5, "hips.y": -.04, "hips.z": -.06, "neck.pitch": 34, "head.pitch": 24, "ears.pitch": -20}, **paws(1.12, -.66, 62, 40, .05, -.02))
    C["stand"] = key(3.4, [(0, four), (.35, dict({"hips.y": -.20, "hips.pitch": 3, "chest.pitch": 6, "neck.pitch": 22, "head.pitch": -14, "hips.z": -.10})), (.62, dict({"hips.pitch": -20, "hips.y": -.14, "hips.z": -.12}, **paws(.42, -.20, 50, 40, .06))), (1.05, up), (1.35, {"neck.pitch": 22, "head.pitch": 14, "jaw.pitch": 22, "hips.pitch": -55}), (1.75, dict({"jaw.pitch": 24, "neck.yaw": 6, "head.yaw": 5, "hips.pitch": -53}, **paws(1.18, -.60, 56, 34, -.06, .02))), (2.15, dict(up, **{"jaw.pitch": 8, "neck.yaw": -4, "head.yaw": -4})),
                           (2.45, dict({"hips.pitch": -34, "hips.y": -.08, "neck.yaw": 0, "head.yaw": 0, "jaw.pitch": 0, "neck.pitch": 20, "head.pitch": 4}, **paws(.72, -.20, 24, 10, .05))), (2.68, dict({"hips.pitch": 4, "hips.y": -.16, "hips.z": -.02, "spine.pitch": 0, "chest.pitch": 6, "neck.pitch": 24, "head.pitch": -18}, **paws(0, .06, -8, 0))), (3.4, four)], base)
    C["strike"] = key(.9, [(0, four), (.14, {"hips.y": -.12, "hips.pitch": 2, "chest.yaw": 4, "neck.pitch": 18, "head.pitch": -12, "front_r.y": .10, "front_r.x": .02, "front_r.cannon": 20}), (.32, {"hips.pitch": -15, "hips.y": -.05, "chest.pitch": -7, "chest.yaw": -12, "chest.roll": 5, "neck.yaw": 10, "neck.pitch": 8, "head.pitch": -2, "jaw.pitch": 16, "ears.pitch": -28, "front_r.y": .92, "front_r.z": .02, "front_r.x": .14, "front_r.cannon": 46, "front_r.foot": 16, "front_l.y": .16, "front_l.z": .06, "front_l.cannon": 14, "front_l.foot": 24}),
                           (.46, {"hips.pitch": 5, "hips.y": -.15, "hips.z": .10, "chest.pitch": 9, "chest.yaw": 13, "chest.roll": -5, "neck.yaw": -8, "neck.pitch": 16, "head.pitch": -14, "jaw.pitch": 22, "front_r.y": .22, "front_r.z": .56, "front_r.x": -.10, "front_r.cannon": -34, "front_r.foot": 6, "front_l.y": 0, "front_l.cannon": 0, "front_l.foot": 0}), (.54, {"front_r.y": 0, "front_r.z": .42, "front_r.x": -.08, "front_r.cannon": -22, "front_r.foot": 0, "hips.y": -.17, "chest.yaw": 10}), (.72, {"jaw.pitch": 4, "front_r.y": .05, "front_r.z": .18, "front_r.x": 0, "front_r.cannon": 4, "chest.yaw": 2}), (.9, dict(four, **{"chest.yaw": 0, "chest.roll": 0, "neck.yaw": 0, "front_r.x": 0, "front_l.z": st["front_l.z"]}))], base)
    lie = {"hips.y": -.50, "hips.pitch": 1, "chest.pitch": 2, "neck.pitch": 34, "head.pitch": -22, "front_l.z": .30, "front_r.z": .22, "front_l.cannon": -58, "front_r.cannon": -54, "hind_l.z": .22, "hind_r.z": .28, "hB.cannon": -34, "hB.x": .05, "ears.pitch": -8, "tail_1.pitch": 16}
    C["lie"] = key(5.0, [(0, dict(lie, **{"head.yaw": 0, "ear_l.yaw": 0, "spine.pitch": 0})), (1.3, {"chest.pitch": 3.2, "hips.y": -.488, "neck.pitch": 32.5}), (2.4, {"chest.pitch": 1.8, "hips.y": -.502, "neck.pitch": 35, "head.yaw": 3, "ear_l.yaw": 0}), (2.6, {"ear_l.yaw": 22}), (2.9, {"ear_l.yaw": 0}), (3.7, {"chest.pitch": 3.2, "hips.y": -.488, "neck.pitch": 33, "head.yaw": 2}), (5.0, {})], {}, True)
    return sk, S, C, dict(walk=1.4, run=6.5)


SPEC = dict(height=1.5, budget=7000, seat=(0, 1.56, -.16), loops=["idle", "walk", "run", "growl", "lie"],
            notes="stand: up by 1.05 s, roars until 2.15, all four feet down again at 2.68; strike: the right paw lands at 0.46-0.54 s, about 1.1 m before the root; lie is the resting pose itself, breathing: blend into it over about half a second")
