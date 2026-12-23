"""Ribbon Fox: 0.7 m to the ears, white, slender, with two silk tails of light."""
from .hunter import *

WHITE, WARM, COOL = lin("#F2EEF0"), lin("#E4D9D6"), lin("#C9CADC")
R = [lin("#F4F1F6"), lin("#E2F1FB"), lin("#C4EDFB"), lin("#BDE6FF"), lin("#CFD6FF"), lin("#EBD3FA")]
H = .47


TL = np.array([(.020, .435, -.28), (.055, .57, -.41), (.105, .80, -.54), (.150, .98, -.78), (.190, .99, -1.12), (.215, .90, -1.46)])      # high, falling over
TR = np.array([(-.020, .425, -.29), (-.060, .50, -.46), (-.115, .64, -.66), (-.165, .72, -.94), (-.205, .66, -1.26), (-.235, .70, -1.60)])    # low, trailing


def build():
    g = geometry(H, .95, (1.20, .62), .115, ((.90, -.66), (.92, -.74), (.95, -.82)), .86)
    ex = []
    for k, s in (("l", 1), ("r", -1)):
        par = "hips"
        for i in range(5):
            n = "ribbon_%s_%d" % (k, i + 1)
            ex.append((n, par, (TL if s > 0 else TR)[i]))
            par = n
    sk = Beast(g, ex)
    S = Sculpt()
    rg = rnd(4)
    c = body(sk, H, .98, .90, 1.0, long=.86)

    def paint(p, n):
        if n[1] < -.4:
            return mix(WARM, COOL, .5)
        return mix(WHITE, WARM, .55 if p[1] < .5 * H else .22)
    skin(S, c, 760, .014, paint)
    paws(S, sk, H, .062, WHITE, WHITE, 3)
    canine(S, sk.J, .172, WHITE, WHITE, COOL, lin("#7FD9FF"), lin("#D9C6CC"), rg, 230, .74, (.74, .48), .9, slim=.98)
    coat(S, c, sk.J["head"] - [0, .035, .01], sk.J["chest"] + [0, .05, .02], ((.10, 8, .15, .105), (.42, 9, .17, .110), (.75, 9, .16, .105), (1.02, 8, .13, .095)), rg, lambda p, th, u, r: mix(WHITE, WARM, .10 + .35 * r.rand()), droop=.62)
    for s in (1, -1):         # breeches
        for y, z, l in ((.64, -.58, .13), (.52, -.50, .11)):
            p, n = c.cast(np.array([s * .6, y * H, z * H]), (-s, 0, 0))
            leaf(S, p, (0, -.75, -.6), l, .075, n, mix(WHITE, WARM, .3), c.weights(p[None])[0], .16, sink=.006)
    for k, s in (("l", 1), ("r", -1)):
        P0 = TL if s > 0 else TR
        t = np.linspace(0, 5, 14)
        pts = np.stack([xf.pchip(np.arange(6), P0[:, a], t) for a in range(3)], 1)
        w = [.034 + .150 * math.sin(math.pi * min(1, (q / 5 * 1.0) ** .72)) ** 1.1 for q in t]
        nr = [np.array([s * (.9 + .3 * math.sin(q * 1.5 + s)), .55 + .5 * math.cos(q * 1.1), .25]) for q in t]
        cs = [mix(R[int(min(q, 4.999))], R[int(min(q, 4.999)) + 1], min(q, 4.999) % 1) * (1.0 + .05 * (-1) ** i) for i, q in enumerate(t[:-1])]
        ribbon(S, pts, w, nr, cs, [.86] * 13, ["ribbon_%s_%d" % (k, i + 1) for i in range(5)], {"hips": 1.0})
    for a in (-.7, 0, .7):      # a tuft where they begin
        leaf(S, (a * .02, .435, -.26), (a, .45, -1), .15, .085, (a, 1, .2), WHITE, {"hips": 1.0}, .2)

    def drift(p, C_, a):
        o = {}
        for k, ph in (("l", 0.0), ("r", .37)):
            for i in range(5):
                o["ribbon_%s_%d.yaw" % (k, i + 1)] = a * (3 + 1.6 * i) * C_(ph + .13 * i)
                o["ribbon_%s_%d.pitch" % (k, i + 1)] = a * (2 + 1.2 * i) * C_(ph + .22 + .15 * i)
                o["ribbon_%s_%d.roll" % (k, i + 1)] = a * 2.0 * C_(ph + .5 + .12 * i)
        return o
    C, st, key = moves(sk, H, 1.5, 8.5, 15, 24, -4, -2, 0, 26, loose=drift, gallop=(.085, .09), want=("jump",))
    u = H
    C["beckon"] = key(2.6, [(0, {"neck.pitch": -4, "head.pitch": -2, "head.yaw": 0, "neck.yaw": 0, "front_l.y": 0, "front_l.z": .035 * u, "front_l.cannon": 0, "front_l.foot": 0, "hips.y": -.02 * u, "head.roll": 0}), (.30, {"neck.pitch": -12, "head.pitch": 6, "ears.yaw": -12, "front_l.y": .02 * u}), (.62, {"front_l.y": .30 * u, "front_l.z": .16 * u, "front_l.cannon": 62, "front_l.foot": 50, "head.roll": 12}), (.95, {"head.roll": 12, "neck.pitch": -10}),
                            (1.20, {"neck.pitch": 8, "head.pitch": 4, "head.roll": 0, "chest.pitch": 5, "neck.yaw": 0}), (1.55, {"neck.yaw": -48, "head.yaw": -44, "chest.yaw": -8, "neck.pitch": -14, "head.pitch": -4, "chest.pitch": -2, "front_l.y": .26 * u}), (1.95, {"neck.yaw": -46, "head.yaw": -40, "chest.yaw": -8, "front_l.y": 0, "front_l.z": .06 * u, "front_l.cannon": 0, "front_l.foot": 0}),
                            (2.6, {"neck.pitch": -4, "head.pitch": -2, "head.yaw": 0, "neck.yaw": 0, "chest.yaw": 0, "chest.pitch": 0, "ears.yaw": 0, "front_l.z": .035 * u})], st)
    C["vanish"] = key(1.1, [(0, {"hips.y": -.02 * u, "hips.yaw": 0}), (.18, {"hips.y": -.22 * u, "neck.pitch": 16, "ears.pitch": -14, "hips.yaw": -10}), (.42, {"hips.y": .30 * u, "hips.pitch": -24, "fB.y": .5 * u, "fB.z": .16 * u, "fB.cannon": 96, "fB.foot": 60, "hB.y": .10 * u, "hB.foot": 40, "hB.cannon": 40, "hips.yaw": 40}), (.75, {"hips.y": .62 * u, "hips.pitch": -34, "hips.yaw": 190, "hB.y": .70 * u, "hB.z": .10 * u, "chest.pitch": 22, "neck.pitch": 40}), (1.1, {"hips.y": .80 * u, "hips.yaw": 330, "hips.pitch": -30, "hB.y": .85 * u})], st, False, 3.0)
    p = C["vanish"]["t"] / 1.1
    C["vanish"]["scale"] = {"hips": np.repeat(np.maximum(1 - xf.sm(.48, 1.0, p), .01)[:, None], 3, 1)}
    C["vanish"]["reach"] = .97
    return sk, S, C, dict(walk=1.5, run=8.5)


SPEC = dict(height=.7, budget=2500, ao=.11, loops=["idle", "walk", "run"], notes="vanish ends with the hips bone scaled to 0.01; spawn the snow puff there")
