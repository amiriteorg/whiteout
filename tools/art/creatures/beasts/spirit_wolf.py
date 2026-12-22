"""Wolf Spirit: 1.3 m at the shoulder. Solid from the eyes to the ribs, then coming apart: the hind half is loose facets of snow
drifting off a body of light."""
from .hunter import *

FROST, FROST_D, DEEP, SNOWY = lin("#D5DEEF"), lin("#A3B1D6"), lin("#7484B4"), lin("#F3F4FA")
LIGHT, LIGHT_D = lin("#C6F4FF"), lin("#9FDFFA")
H = 1.20


def build():
    g = geometry(H, 1.05, (1.20, .68), .125, ((.90, -.70), (.80, -.96), (.66, -1.20)), 1.0, .080)
    sk = Beast(g, [("wisp_1", "tail_3", (0, .55 * H, -1.42 * H)), ("wisp_2", "wisp_1", (0, .50 * H, -1.64 * H))])
    J = sk.J
    S = Sculpt()
    rg = rnd(31)
    c = body(sk, H, 1.06, 1.05, 1.02)
    V, T = c.skin(840, .030)
    W = c.weights(V)
    gone = lambda p: float(xf.sm(.02, -.78, p[2] / H)) * .62 * float(xf.sm(.10, .42, p[1] / H)) + .10 * float(xf.sm(.2, -.1, p[2] / H))
    i0 = S.add_v(V)
    for k, w in enumerate(W):
        S.w[i0 + k] = w
    for t in T:
        p = V[list(t)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        l = np.linalg.norm(n)
        if l < 1e-12:
            continue
        n, m, y = n / l, p.mean(0), p.mean(0)[1] / H
        k = gone(m)
        col = mix(FROST_D, DEEP, .55 * rg.rand()) if n[1] > .55 else (mix(SNOWY, FROST, rg.rand()) if n[1] < -.2 or y < .35 else mix(FROST, FROST_D, .7 * rg.rand()))
        if rg.rand() > k:
            S.add_f([i0 + a for a in t], mix(col, SNOWY, k), 0, 0)
            continue
        if rg.rand() < .30:                             # already blown away
            continue
        away = rg.uniform(.02, .10) * (.5 + 1.6 * k)
        q = m + (p - m) * rg.uniform(.45, .80) + (n + [0, .25, -.55]) * away * H
        j = S.add_v(q, W[t[0]])
        lit = rg.rand() < .6
        for f, nn in (((0, 1, 2), n), ((0, 2, 1), -n)):
            S.add_f([j + a for a in f], LIGHT if lit else SNOWY, 0, .92 if lit else 0)
    # the light inside, seen through the gaps
    inner = Clay(c.soft)
    for q in c.p:
        b = q.w if isinstance(q.w, dict) else {**q.w[0], **q.w[1]}
        if any(a in b for a in ("hips", "spine", "hind_upper_l", "hind_upper_r")) and "chest" not in b:
            inner.p.append(q)
    Vi, Ti = inner.skin(150, .045)
    N = inner.grad(Vi)
    i1 = S.add_v(Vi - N * .028 * H)
    for k, w in enumerate(c.weights(Vi)):
        S.w[i1 + k] = w
    for t in Ti:
        if Vi[list(t)].mean(0)[2] < .05 * H:
            S.add_f([i1 + a for a in t], mix(LIGHT_D, LIGHT, rg.rand()), 0, .95)
    paws(S, sk, H, .080, FROST, SNOWY, 4)
    canine(S, J, .325, FROST, SNOWY, FROST_D, lin("#8FF7FF"), lin("#B9C4E4"), rg, 210, .90, (.66, .40), .97, pupil=None, snout=1.35)
    coat(S, c, J["head"] - [0, .08, .02], J["chest"] + [0, .12, .02], ((.06, 9, .30, .20), (.36, 11, .36, .22), (.68, 11, .36, .21), (1.0, 10, .32, .19)), rg,
         lambda p, th, u, r: mix(mix(FROST_D, DEEP, .5 * r.rand()), mix(SNOWY, FROST, r.rand()), float(xf.sm(-.7, .2, th))), droop=.7, crest=.5)
    for z, y, l in ((.22, .62, .26), (.02, .64, .24), (-.16, .68, .22)):           # hanging belly fringe
        for s in (1, -1):
            p, n = c.cast(np.array([s * .7, y * H, z * H]), (-s, 0, 0))
            leaf(S, p, (0, -.8, -.7), l, .16, n, mix(SNOWY, FROST, rg.rand()), c.weights(p[None])[0], .15, sink=.01)
    # tail: locks that turn into light, then into flakes
    C0 = [J["tail_1"] + [0, .02, .10], J["tail_1"], J["tail_2"], J["tail_3"], J["wisp_1"]]
    S.pole(C0[:4], [.07, .085, .085, .03], [FROST_D, FROST, FROST, SNOWY], 6, [{"hips": .6, "tail_1": .4}, {"tail_1": 1.0}, {"tail_1": .5, "tail_2": .5}, {"tail_3": 1.0}])
    ch = ["tail_1", "tail_2", "tail_3", "wisp_1", "wisp_2"]
    for i in range(26):
        u = i / 25 * 3.3
        k = min(int(u), 3)
        a, b = J[ch[k]], J[ch[k + 1]]
        an = i * 2.4
        o = np.array([math.sin(an), math.cos(an), 0])
        d = xf.unit(b - a)
        r = .07 * (1.2 - .2 * abs(u - 1.2))
        lit = u > 1.3 and i % 2 == 0 or u > 2.4
        leaf(S, a + (b - a) * (u - k) + o * r, d + o * .28, .34 - .05 * u, .15 - .022 * u, o, (LIGHT if lit else mix(FROST_D if o[1] > .3 else SNOWY, SNOWY, .3 * u)), {ch[k]: .7, ch[min(k + 1, 4)]: .3}, .17, em=.92 if lit else 0.0)
    for i in range(26):               # loose flakes behind the haunches
        z = -rg.uniform(.45, 1.65)
        p = np.array([rg.uniform(-.26, .26), (.88 + .22 * rg.uniform(-1, 1) + .10 * z), z]) * H
        w = {"hips": 1.0} if z > -.8 else ({"tail_2": 1.0} if z > -1.1 else ({"tail_3": .5, "wisp_1": .5} if z > -1.4 else {"wisp_2": 1.0}))
        r = rg.uniform(.012, .036) * H
        M = xf.ry(rg.uniform(0, 180)) @ xf.rx(rg.uniform(-60, 60))
        q = np.array([[-r * .6, 0, 0], [0, r * 1.5, 0], [r * .6, 0, 0], [0, -r * 1.2, 0]]) @ M.T + p
        j = S.add_v(q, w)
        for f in ((0, 1, 2, 3), (3, 2, 1, 0)):
            S.add_f([j + a for a in f], LIGHT if i % 3 else SNOWY, 0, .92)

    def drift(p, C_, a):
        return {"wisp_1.yaw": a * 9 * C_(.3), "wisp_2.yaw": a * 14 * C_(.46), "wisp_1.pitch": a * 6 * C_(.1), "wisp_2.pitch": a * 9 * C_(.26), "tail_2.pitch": 2 * a * C_(.0), "tail_3.pitch": 3 * a * C_(.05)}
    C, st, key = moves(sk, H, 1.8, 9.5, 26, 27, 6, -6, -6, 24, duty=(.60, .60), loose=drift, gallop=(.112, .112), lift=(.12, .09), sink=(.03, .10))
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


SPEC = dict(height=1.3, budget=2500, ao=.26, loops=["idle", "walk", "run", "growl"], notes="fade ends with the hips bone scaled to 0.01, blown up and back; spawn snow over the last half")
