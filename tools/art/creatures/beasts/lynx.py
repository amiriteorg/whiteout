"""Auroral Lynx: 1.1 m at the shoulder, night-blue and spotted, cream ruff, big snow paws, and the aurora burning on its ear tips."""
from .hunter import *

NIGHT, NIGHT_D, NIGHT_L, SPOT = lin("#565F88"), lin("#3A4166"), lin("#7C86AC"), lin("#2B3050")
CREAM, CREAM_D = lin("#E6DDDA"), lin("#BDB3BE")
AUR = [lin("#C9A6FF"), lin("#A6C4FF"), lin("#8FF5E6"), lin("#C8FFE9")]
H = 1.10
EAR = (.78, .44)
U = .262


def build():
    g = geometry(H, 1.12, (1.13, .71), .150, ((.93, -.70), (.92, -.80), (.88, -.89)), .98, .085)
    d = lambda s: xf.unit(np.array([s * .30, 1, -.16]))
    ex = []
    for k, s in (("l", 1), ("r", -1)):
        e = np.array(g["ear"]) * [s, 1, 1]
        t = e + d(s) * EAR[0] * U * .93
        ex += chain("tuft_" + k, 2, "ear_" + k, t, [(s * .30, 1, -.45), (s * .22, .75, -1)], [.12, .14])
    sk = Beast(g, ex)
    S = Sculpt()
    rg = rnd(17)
    c = body(sk, H, 1.16, 1.24, 1.0, long=.98)

    def paint(p, n):
        y = p[1] / H
        if n[1] < -.35 and y > .45 or y > .55 and y < .70 and n[1] < 0 and abs(p[0]) < .12:
            return mix(CREAM_D, NIGHT_L, .3)
        if y < .30:
            return mix(NIGHT_L, CREAM_D, .25)
        return mix(NIGHT, NIGHT_D, .75) if n[1] > .55 else mix(NIGHT, NIGHT_L, .30 * (rg.rand() > .55) + .1)
    skin(S, c, 900, .028, paint)
    paws(S, sk, H, .098, CREAM_D, CREAM, 4)
    feline(S, sk.J, U, NIGHT, CREAM, NIGHT_D, SPOT, lin("#F6E9A8"), lin("#C9B4C6"), EAR)

    def ruff(p, th, u, r):
        k = float(xf.sm(-.35, .45, th))
        return mix(mix(NIGHT, NIGHT_D, .5 * r.rand()), mix(CREAM, CREAM_D, .4 * r.rand()), k)
    coat(S, c, sk.J["head"] - [0, .10, .01], sk.J["chest"] + [0, .13, .06], ((.02, 10, .30, .20), (.34, 11, .34, .20), (.66, 11, .32, .19), (.98, 10, .24, .17)), rg, ruff, droop=.8, crest=-.6, drop=lambda p, th: th < -.93)
    for s in (1, -1):               # shaggy elbows, belly and breeches
        for y, z, l, wd, cc in ((.62, .16, .22, .16, NIGHT_D), (.62, -.12, .20, .15, CREAM_D), (.68, -.24, .18, .14, CREAM_D), (.70, -.62, .24, .16, NIGHT), (.58, -.58, .22, .15, NIGHT_D), (.60, .30, .20, .14, NIGHT)):
            p, n = c.cast(np.array([s * .7, y * H, z * H]), (-s, 0, 0))
            leaf(S, p, (s * .05, -.8, -.75), l, wd, n, cc, c.weights(p[None])[0], .15, sink=.01, curl=.05)
    pts = []
    for z, y in ((.36, .86), (.30, .74), (.20, .90), (.12, .78), (.06, .92), (-.04, .84), (-.12, .74), (-.18, .92), (-.26, .82), (-.34, .92), (-.38, .74), (-.46, .84), (-.52, .70), (-.56, .92), (-.36, .60), (-.46, .50), (.34, .56), (.27, .44), (-.62, .82), (.42, .68)):
        for s in (1, -1):
            pts.append((s * .19 * H, (y + rg.uniform(-.02, .02)) * H, (z + rg.uniform(-.03, .03)) * H * .98))
    spots(S, c, pts, .048, SPOT, rg)
    # bobbed tail, dark-tipped
    J = sk.J
    tw = [{"tail_1": 1.0}, {"tail_1": .5, "tail_2": .5}, {"tail_2": .5, "tail_3": .5}, {"tail_3": 1.0}]
    S.pole([J["tail_1"] + [0, -.01, .06], J["tail_2"], J["tail_3"], J["tail_3"] + [0, -.06, -.09]], [.066, .080, .076, .02], [NIGHT, NIGHT, NIGHT_L, CREAM_D], 7, tw)
    for i in range(7):
        a = 2 * math.pi * i / 7
        o = np.array([math.sin(a), math.cos(a), 0])
        leaf(S, J["tail_2"] + o * .05, o * .30 + [0, -.35, -1], .22, .11, o, (NIGHT, CREAM_D, NIGHT_L)[i % 3], {"tail_2": .4, "tail_3": .6}, .2, tip=SPOT)
    # the aurora
    for k, s in (("l", 1), ("r", -1)):
        a, b = J["tuft_%s_1" % k], J["tuft_%s_2" % k]
        e = b + xf.unit(np.array([s * .22, .75, -1])) * .15
        P0 = np.array([a - d(s) * .05, a, b, e, e + [s * .02, .02, -.13]])
        t = np.linspace(0, 4, 8)
        pts = np.stack([xf.pchip(np.arange(5), P0[:, x], t) for x in range(3)], 1)
        ribbon(S, pts, [.03, .052, .066, .064, .056, .042, .026, 0], [np.array([s, .3 * math.sin(q * 1.6), .45]) for q in t], [mix(AUR[min(int(q * .75), 2)], AUR[min(int(q * .75), 2) + 1], (q * .75) % 1) for q in t[:-1]], .93, ["tuft_%s_1" % k, "tuft_%s_2" % k], {"ear_" + k: 1.0})
        for m, (l, dx) in enumerate(((.16, .12), (.12, -.10))):
            leaf(S, a - d(s) * .02, (s * (.3 + dx), 1, -.5 - dx), l, .035, (s, 0, .4), AUR[m * 2], {"tuft_%s_1" % k: 1.0}, .1, em=.93)

    def flame(p, C_, a):
        o = {}
        for k, ph in (("l", 0.0), ("r", .31)):
            for i in (1, 2):
                o["tuft_%s_%d.yaw" % (k, i)] = a * 7 * i * C_(ph + .16 * i, 2)
                o["tuft_%s_%d.pitch" % (k, i)] = a * 6 * i * C_(ph + .3 + .16 * i, 2)
        return o
    C, st, key = moves(sk, H, 1.8, 11.0, 26, 27, 2, -2, 0, 26, duty=(.60, .60), loose=flame, gallop=(.112, .112), walkname="prowl", stealth=1.0, bob=.012, sink=(.0, .11), lift=(.09, .06), wphase=(.22, .72, 0, .5))
    u = H
    low = {"hips.y": -.33 * u, "hips.pitch": 2, "chest.pitch": 6, "neck.pitch": 34, "head.pitch": -32, "front_l.z": .16 * u, "front_r.z": .08 * u, "hind_l.z": .10 * u, "hind_r.z": .02 * u, "ears.pitch": -14, "hB.cannon": -22, "tail_1.pitch": -6}
    C["crouch"] = key(3.2, [(0, dict(low, **{"hips.x": 0, "hips.roll": 0, "tail_1.yaw": 0, "tail_2.yaw": 0, "head.yaw": 0, "ear_l.yaw": 0})), (.7, {"chest.pitch": 7.2, "head.yaw": 3, "tail_2.yaw": 18}), (1.0, {"tail_1.yaw": 14, "tail_2.yaw": -16}), (1.3, {"tail_1.yaw": -10, "tail_2.yaw": 14, "ear_l.yaw": 0}), (1.45, {"ear_l.yaw": 22}), (1.7, {"ear_l.yaw": 0, "chest.pitch": 5.6, "hips.x": 0, "tail_1.yaw": 0}),
                            (1.95, {"hips.x": .022 * u, "hips.roll": 3.5}), (2.2, {"hips.x": -.022 * u, "hips.roll": -3.5}), (2.45, {"hips.x": .018 * u, "hips.roll": 3, "tail_2.yaw": -12}), (2.7, {"hips.x": 0, "hips.roll": 0, "head.yaw": -2}), (3.2, {})], {}, True)
    C["leap"] = key(1.2, [(0, dict(low)), (.20, {"hips.y": -.39 * u, "hips.pitch": -3, "chest.pitch": 9, "ears.pitch": -26, "hips.z": -.07 * u, "front_l.z": .12 * u}),
                          (.36, {"hips.y": .06 * u, "hips.z": .10 * u, "hips.pitch": -30, "chest.pitch": -2, "neck.pitch": 10, "head.pitch": 2, "fB.y": .60 * u, "fB.z": .34 * u, "fB.cannon": 70, "fB.foot": 40, "hB.y": 0, "hB.z": -.24 * u, "hB.foot": 46, "hB.cannon": 44, "tail_1.pitch": 24}),
                          (.56, {"hips.y": .62 * u, "hips.z": .10 * u, "hips.pitch": -10, "spine.pitch": -6, "chest.pitch": -8, "neck.pitch": -2, "head.pitch": 4, "jaw.pitch": 22, "fB.y": .86 * u, "fB.z": .52 * u, "fB.cannon": 4, "fB.foot": -16, "front_l.x": .05 * u, "front_r.x": .05 * u, "hB.y": .50 * u, "hB.z": -.56 * u, "hB.cannon": 72, "hB.foot": 76}),
                          (.76, {"hips.y": .30 * u, "hips.z": .06 * u, "hips.pitch": 20, "spine.pitch": 4, "chest.pitch": 8, "neck.pitch": -6, "jaw.pitch": 26, "fB.y": .10 * u, "fB.z": .34 * u, "fB.cannon": -22, "fB.foot": -8, "hB.y": .58 * u, "hB.z": -.12 * u, "hB.cannon": 50, "hB.foot": 40}),
                          (.84, {"fB.y": 0, "fB.z": .24 * u, "fB.foot": 0, "hips.y": .06 * u, "jaw.pitch": 8}), (.96, {"hips.y": -.28 * u, "hips.z": .02 * u, "hips.pitch": 8, "chest.pitch": 14, "neck.pitch": 20, "head.pitch": -18, "fB.cannon": 8, "hB.y": 0, "hB.z": .16 * u, "hB.cannon": -26, "hB.foot": 0, "front_l.x": 0, "front_r.x": 0, "jaw.pitch": 0, "tail_1.pitch": 10}),
                          (1.2, dict(low, **{"hips.z": 0, "spine.pitch": 0, "fB.cannon": 0, "hips.y": -.30 * u}))], {})
    return sk, S, C, dict(prowl=1.8, run=11.0)


SPEC = dict(height=1.1, budget=3000, ao=.24, loops=["idle", "crouch", "prowl", "run"], notes="leap starts and ends in the crouch, body stays over the root: move the root about 6 m between 0.30 and 0.84 s")
