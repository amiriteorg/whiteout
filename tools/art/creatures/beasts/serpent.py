"""Glacier Serpent: 46 m of old ice. A chain of plates over a body of light, crystals along the back, a long jaw. Under the lake it is a moving glow."""
from .kit import *
from .kit import _face
from .clay import Clay

N, D = 16, 2.55
Z0 = 18.4                         # spine_01, right behind the head; the chain runs back along -Z
DEEP, BLUE, PALE, FROST = lin("#4F7FB4"), lin("#83B8DC"), lin("#C4E4F2"), lin("#EFF6FB")
GLOW, GLOW_L = lin("#8CF6F2"), lin("#DDFFFB")
TAIL = -23.0
NAMES = ["spine_%02d" % (i + 1) for i in range(N)]


def radius(z):
    return float(xf.pchip([TAIL, -20, -12, -2, 8, 14, 18.4, 21], [.10, .42, .98, 1.46, 1.62, 1.36, 1.05, .9], np.array([z]))[0])


def wt(z):
    t = (Z0 - z) / D
    if t <= .0:
        return {NAMES[0]: 1.0}
    i = min(int(t), N - 1)
    f = t - i
    a = {NAMES[i]: 1.0}
    if f < .5 and i > 0:
        return wmix(a, {NAMES[i - 1]: 1.0}, .5 - f)
    if f > .5 and i < N - 1:
        return wmix(a, {NAMES[i + 1]: 1.0}, f - .5)
    return a


def crystal(S, a, d, l, r, w, rg, col=None, em=0.0, n=5):
    """A leaning shard: prism with a slanted point."""
    a, d = np.array(a, float), xf.unit(np.array(d, float))
    x = xf.unit(np.cross(d, [.3, .2, 1.0]))
    y = np.cross(d, x)
    ph = rg.uniform(0, 6)
    ring = lambda t, k: [a + d * l * t * (1 + (.10 * math.cos(q * 2 + ph) if t > .3 else 0)) + (x * math.cos(q) * .75 + y * math.sin(q)) * r * k for q in ph + np.arange(n) * 2 * math.pi / n]
    v = ring(0, .80) + ring(.60, 1.0) + [a + d * l + x * r * .25]
    i0 = S.add_v(v, w)
    for i in range(n):
        j = (i + 1) % n
        o = np.mean([v[i], v[j]], 0) - a
        c = mix(BLUE, PALE, rg.rand()) if col is None else col
        _face(S, i0, v, [((i, j, n + j, n + i), c), ((n + i, n + j, 2 * n), lt(c, .25))], o + d * .1, em)


def build():
    B = [("root", None, (0, 0, 0))]
    p = "root"
    for i, n in enumerate(NAMES):
        B.append((n, p, (0, 0, Z0 - D * i)))
        p = n
    B += [("head", NAMES[0], (0, .10, 19.7)), ("jaw", "head", (0, -.25, 20.0))]
    for k, s in (("l", 1), ("r", -1)):
        B += [("fin_%s_1" % k, NAMES[2], (s * 1.25, -.35, 13.6)), ("fin_%s_2" % k, "fin_%s_1" % k, (s * 2.9, -.55, 12.2)), ("fin_%s_3" % k, NAMES[8], (s * 1.05, -.30, -2.2))]
    sk = Free(B)
    S = Sculpt()
    rg = rnd(46)
    # the core: lit bands between darker ice, brightest along spine and flanks
    m, sides = 42, 10
    zs = np.linspace(20.2, TAIL, m)
    rings = []
    for i, z in enumerate(zs):
        r = radius(z)
        a = (np.arange(sides) + .5 * (i % 2)) * 2 * math.pi / sides
        rings.append(np.stack([np.sin(a) * r * .90, np.cos(a) * r * 1.02 + .05 * r, np.full(sides, z) + rg.uniform(-.12, .12, sides)], 1) * [1, 1, 1] + rg.uniform(-.05, .05, (sides, 3)) * r)
    i0 = S.add_v(np.concatenate(rings))
    V = np.concatenate(rings)
    for i, z in enumerate(zs):
        w = wt(z)
        for j in range(sides):
            S.w[i0 + i * sides + j] = w
    for i in range(m - 1):
        for j in range(sides):
            k = (j + 1) % sides
            a, b, c, d = i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j
            for t in (((a, b, c), (a, c, d)) if i % 2 else ((a, b, d), (b, c, d))):
                q = V[list(t)].mean(0)
                n = q * [1, 1, 0]
                y = n[1] / max(np.linalg.norm(n), 1e-6)
                lit = rg.rand() < (.62 if y > .75 else (.46 if abs(y) < .35 else .22))
                cc = mix(GLOW, GLOW_L, .6 * rg.rand()) if lit else (mix(DEEP, BLUE, rg.rand()) if y > -.5 else mix(BLUE, PALE, rg.rand()))
                _face(S, i0, V, [(t, cc)], n, .93 if lit else 0.0)
    # plates of ice, overlapping backwards: three rows a side and a belly row
    nz = 30
    for i in range(nz):
        z = 18.6 - (18.6 - TAIL - 2.6) * i / (nz - 1)
        r = radius(z)
        w = wt(z - .35)
        for row, (an, k, l) in enumerate(((36, .98, 1.55), (78, .92, 1.45), (124, .92, 1.30), (180, .95, 1.2))):
            if row in (0, 2) and i % 2 or row == 1 and not i % 2:          # brickwork, so light shows between them
                continue
            for s in (1, -1) if row < 3 else (1,):
                a = math.radians(an + rg.uniform(-5, 5)) * s
                o = np.array([math.sin(a), math.cos(a), 0])
                b = np.array([0, .05 * r, z]) + o * r * [.92, 1.03, 1]
                c = mix(mix(BLUE, PALE, rg.rand()), FROST, .75 if row == 0 else (.25 if row == 1 else .1)) if row < 3 else mix(PALE, FROST, .5)
                leaf(S, b, o * .16 + [0, 0, -1], (.55 + .95 * r) * l, r * (1.02 if row < 3 else 1.25), o, c, w, .20, sink=-.03 if row < 2 else .06 * r, curl=.03 if row < 2 else 0, back=False, wide=.45)
    # crystals along the back, tallest over the shoulders
    for i in range(27):
        z = 17.6 - 1.42 * i
        r = radius(z)
        h = (.55 + 1.75 * math.exp(-((z - 9) / 8.5) ** 2) + .5 * math.exp(-((z + 12) / 4) ** 2)) * (1.0 if i % 2 == 0 else .62)
        x = 0 if i % 2 == 0 else r * .34 * (1 if i % 4 == 1 else -1)
        crystal(S, (x, r * 1.0, z), (x * .5, 1.0, -.95), h * 1.5, .16 + .15 * h, wt(z), rg)
        if i % 3 == 0:
            crystal(S, (-r * .30 * (1 if i % 2 else -1), r * .98, z - .4), (-.35 * (1 if i % 2 else -1), .9, -1.1), h * .9, .10 + .10 * h, wt(z), rg, GLOW_L, .93, 4)
    # fins
    for k, s in (("l", 1), ("r", -1)):
        q = lambda x, y, z: np.array([s * x, y, z], float)
        f1, f2, f3 = "fin_%s_1" % k, "fin_%s_2" % k, "fin_%s_3" % k
        rays = [((2.95, -.55, 12.3), (5.6, -1.0, 9.4)), ((2.75, -.55, 11.9), (4.9, -1.0, 7.9)), ((2.45, -.52, 11.7), (3.9, -.9, 6.9)), ((2.05, -.48, 11.7), (2.8, -.75, 6.6))]
        root = [(1.05, -.33, 14.2), (1.08, -.35, 13.5), (1.10, -.36, 12.8), (1.12, -.36, 12.1)]
        for i, (r0, (a, b)) in enumerate(zip(root, rays)):
            c = mix(BLUE, PALE, .3 + .2 * i)
            blade(S, [q(*r0), q(*a), q(*(np.array(a) * .4 + np.array(b) * .6)), q(*b)], [.55, .95, .80, 0], (0, 1, 0), [c, mix(c, GLOW_L, .4), mix(c, FROST, .6)], [{f1: .8, NAMES[2]: .2}, {f1: .5, f2: .5}, {f2: 1.0}, {f2: 1.0}], .12, under=[c, GLOW, GLOW_L], glow=.90)
        S.pole([q(1.0, -.30, 14.3), q(3.0, -.52, 12.75), q(4.6, -.80, 11.0), q(5.7, -1.0, 9.3)], [.26, .19, .12, .02], [FROST, FROST, PALE, PALE], 5, [{f1: 1.0}, {f1: .5, f2: .5}, {f2: 1.0}, {f2: 1.0}])
        for i in range(3):
            c = mix(BLUE, PALE, .3 * i)
            a = q(.95, -.28, -2.0 - .5 * i)
            b = q(2.9 - .5 * i, -.8, -4.4 - 1.0 * i)
            blade(S, [a, a * .45 + b * .55, b], [.45, .72, 0], (0, 1, 0), [c, mix(c, FROST, .5)], [{f3: 1.0}] * 3, .12, under=[GLOW, GLOW_L], glow=.90)
    for i in range(9):          # the tail opens into a fan of splinters
        a = i / 8 * 2 - 1
        b = np.array([0, .02, -20.9 - .25 * abs(a)])
        d = np.array([.30 * a, .62 * a, -1.0])
        l = 3.6 - 1.1 * abs(a) + .4 * (i % 2)
        blade(S, [b, b + d * l * .5, b + d * l * .5 + np.array([.2 * a, .5 * a, -1]) * l * .32], [.24, .55, 0], (1, -.2 * a, 0), [BLUE, mix(PALE, FROST, .5)], {NAMES[15]: 1.0}, .12, under=[GLOW, GLOW_L], glow=.9)
    head(S, sk.J, rg)
    return sk, S, clips(sk), {}


def head(S, J, rg):
    o = J["head"]
    w = {"head": 1.0}
    H = Sculpt()
    c = Clay(.08)
    c.egg((0, .20, .10), (1.00, .80, 1.10), w, .2)
    c.limb((0, .18, .7), (0, -.05, 3.10), (.82, .62), (.34, .26), w, .3)
    c.egg((.50, .52, .85), (.34, .22, .75), w, .15, xf.ry(12), both=True)
    c.egg((.72, .24, 1.10), (.30, .20, .42), w, .12, xf.ry(22), both=True, cut=True)
    c.egg((.20, .10, 2.95), (.16, .16, .24), w, .10, both=True)
    skin(H, c, 230, .085, lambda p, n: (GLOW, .92) if n[1] < -.55 and p[2] > .8 else (mix(FROST, PALE, rg.rand()) if n[1] > .35 else mix(BLUE, PALE, .7 * rg.rand())))
    j = Clay(.08)
    j.limb((0, -.42, .30), (0, -.62, 2.75), (.66, .26), (.26, .15), {"jaw": 1.0}, .1)
    skin(H, j, 64, .085, lambda p, n: (GLOW, .92) if n[1] > .6 else mix(BLUE, PALE, .3 + .5 * rg.rand()))
    for s in (1, -1):
        q = lambda *a: np.array(a, float) * [s, 1, 1]
        n = xf.unit(q(.86, .18, .46))
        p, _ = c.cast(q(.62, .24, 1.12) + n * 2, -n)
        eye(H, (p + n * .05) * [s, 1, 1], n * [s, 1, 1], .26, w, GLOW_L, lin("#2E4A78"), 1.0, 16, sides=(s,), pupil=lin("#1E3358"))
        for a, d, l, r in (((.42, .75, .30), (.34, .52, -1), 3.0, .26), ((.72, .50, .10), (.72, .24, -1), 2.3, .22), ((.80, .05, .05), (.80, -.22, -1), 1.7, .19), ((.18, .85, .55), (.10, .62, -1), 1.9, .18), ((.62, .62, 1.05), (.34, .42, -1), 1.1, .13)):
            crystal(H, q(*a), q(*d), l, r, w, rg)
        crystal(H, q(.60, .30, -.1), q(.62, .55, -1), 1.6, .13, w, rg, GLOW_L, .93, 4)
        for i in range(7):          # teeth of ice
            z = 2.92 - .30 * i
            x = .20 + .062 * i
            icicle(H, q(x, -.17 + .012 * i, z), .34 - .10 * (i % 2) if i else .46, w, .055, FROST)
            if i < 5:
                a = np.array(q(x * .86, -.46, z - .24))
                v = [a + [.05, 0, 0], a + [-.05, 0, 0], a + [0, 0, .07], a + [0, .28, .02]]
                k = H.add_v(v, {"jaw": 1.0})
                for f, g in (((0, 2, 3), (1, 0, 1)), ((2, 1, 3), (-1, 0, 1)), ((1, 0, 3), (0, 0, -1))):
                    _face(H, k, v, [(f, FROST)], np.array(g, float))
        for i in range(3):          # beard of icicles on the jaw
            crystal(H, q(.16 + .14 * i, -.72 + .03 * i, 2.1 - .65 * i), q(.15, -1.0, -.55), .75 - .1 * i, .085, {"jaw": 1.0}, rg, None, 0, 4)
    S.add(H, None, o)


# ------------------------------------------------------------------ motion: the chain is laid along a curve
def follow(sk, pts_at, t, loop, extra=None):
    """pts_at(frame) -> (17, 3) joint places from the head end to the tail tip, about D apart; the last one only gives a direction."""
    F = len(t)
    X = np.array([pts_at(i) for i in range(F)])
    d = xf.unit(X[:, :-1] - X[:, 1:])              # each bone looks forward
    rot, pos = {n: np.broadcast_to(E3, (F, 3, 3)) for n in sk.names}, {}
    ex = extra or (lambda n: None)
    G = None
    for i, n in enumerate(NAMES):
        yaw = np.degrees(np.arctan2(d[:, i, 0], d[:, i, 2]))
        pit = np.degrees(-np.arcsin(np.clip(d[:, i, 1], -1, 1)))
        g = xf.ypr(yaw, pit, ex(n + ".roll") if ex(n + ".roll") is not None else 0 * yaw)
        rot[n] = g if G is None else xf.T(G) @ g
        G = g
    pos[NAMES[0]] = X[:, 0]
    for n in sk.names:
        if n not in NAMES and n != "root":
            v = lambda a: (ex(n + a) if ex(n + a) is not None else np.zeros(F))
            rot[n] = xf.ypr(v(".yaw"), v(".pitch"), v(".roll"))
    return dict(t=t, rot=rot, pos=pos, loop=loop)


def clips(sk):
    C = {}
    T = 5.0
    t = np.arange(int(T * FPS) + 1) / FPS
    p = t / T
    c = lambda ph, h=1: np.cos(2 * np.pi * h * (p - ph))
    s = np.arange(N + 1) * D                       # distance behind the head joint

    def swim(i):
        """The wave starts small at the neck and grows towards the tail, moving backwards; the coils also rise and sink a little."""
        w = 2 * np.pi * (p[i] - s / 25.0)
        x = (.45 + 2.5 * (s / 41) ** 1.1) * np.sin(w)
        y = (.10 + .55 * s / 41) * np.cos(w * 1.0 + .8) - .1
        z = Z0 - np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(D ** 2 - np.diff(x) ** 2 - np.diff(y) ** 2, .1)))])
        return np.stack([x, y, z + .9], 1)
    ex = {"head.yaw": 9 * c(.46), "head.pitch": 3 * c(.1), "jaw.pitch": 4 + 2 * c(.3)}
    for k, sg in (("l", 1), ("r", -1)):
        ex.update({"fin_%s_1.roll" % k: sg * (-4 + 13 * c(.10)), "fin_%s_2.roll" % k: sg * 15 * c(.23), "fin_%s_1.pitch" % k: 7 * c(.32), "fin_%s_3.roll" % k: sg * 14 * c(.45)})
    for i, n in enumerate(NAMES):
        ex[n + ".roll"] = 9 * c(.25 + i * D / 25.0)
    C["swim"] = follow(sk, swim, t, True, ex.get)
    # breach: one arc over the ice, from the hole behind the root to the one in front of it
    K = np.array([(-90, -22), (-62, -21), (-40, -17), (-26, -9.5), (-18.5, 0), (-12.5, 9), (-6, 14.6), (0, 16.4), (6, 14.6), (12.5, 9), (18.5, 0), (26, -9.5), (40, -17), (62, -21), (90, -22)], float)
    u = np.linspace(0, len(K) - 1, 1500)
    path = np.stack([0 * u, xf.pchip(np.arange(len(K)), K[:, 1], u), xf.pchip(np.arange(len(K)), K[:, 0], u)], 1)
    for _ in range(200):
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    at = lambda q: np.stack([np.interp(q, L, path[:, a]) for a in range(3)], -1)
    s_in = float(np.interp(-18.5, path[:750, 2], L[:750])) - 9
    s_out = float(np.interp(18.5, path[750:, 2], L[750:])) + 46 + 9
    T = 7.0
    t = np.arange(int(T * FPS) + 1) / FPS
    p = t / T
    q = s_in + (s_out - s_in) * xf.pchip([0, .10, .42, .60, .86, 1], [0, .075, .46, .62, .91, 1.0], p)      # bursts out, hangs, dives
    air = np.sin(np.pi * np.clip((p - .06) / .66, 0, 1))

    def arc(i):
        x = at(q[i] - s)
        x[:, 0] += 2.2 * np.sin((q[i] - s) / 13.0 + .6) * np.clip((x[:, 1] + 16) / 30, 0, 1)         # it does not leave in a flat plane
        for k in range(1, N + 1):            # keep the links their length
            d = x[k] - x[k - 1]
            x[k] = x[k - 1] + d / np.linalg.norm(d) * D
        return x
    ex = {n + ".roll": 34 * np.sin(np.pi * np.clip((p - .10 - .018 * i) / .62, 0, 1)) for i, n in enumerate(NAMES)}
    hold = xf.pchip([0, .10, .20, .40, .52, 1], [0, 0, 1, .8, 0, 0], p)
    ex.update({"head.pitch": -14 * hold + 10 * xf.pchip([0, .34, .46, .60, 1], [0, 0, 1, 0, 0], p), "head.yaw": 16 * np.sin(2 * np.pi * np.clip((p - .14) / .32, 0, 1)), "jaw.pitch": 4 + 26 * hold})
    for k, sg in (("l", 1), ("r", -1)):
        ex.update({"fin_%s_1.roll" % k: sg * (-20 + 46 * air), "fin_%s_2.roll" % k: sg * (-14 + 32 * air), "fin_%s_1.yaw" % k: sg * 34 * (1 - air), "fin_%s_3.roll" % k: sg * (-10 + 34 * np.sin(np.pi * np.clip((p - .2) / .66, 0, 1)))})
    C["breach"] = follow(sk, arc, t, False, ex.get)
    return C


SPEC = dict(height=3.6, budget=5000, ao=1.3, loops=["swim"], notes="spine_01 is right behind the head and carries head, jaw and the rest of the chain, 2.55 m apart; root at the middle, on the ice line. breach leaves the ice 18.5 m behind the root at about 0.6 s and enters 18.5 m in front of it, top of the arc about 16 m")
