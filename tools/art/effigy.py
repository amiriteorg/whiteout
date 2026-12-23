"""Effigies: somebody in the hamlet has given old coats to the people who did not come back, and set them out along the paths with their backs to the lodge.
A birch pole, a bent bough for shoulders, a coat with nobody in it, a sack of straw under a tied cloth where the face would be. Origin on the ground, front is +Z
(the way the chest would face), one surface each, no collider. effigy_a is a grown-up, effigy_b a child. The game turns them; the layout only says where they stand."""
import math
import random
import numpy as np
from ancient import write
from wo import palette as P
from wo.mesh import Mesh, rot

GEN = "tools/art/effigy.py"
PI = math.pi
V = lambda x, y, z: np.array([x, y, z], float)
SACK, SACK_PALE, CORD = P.lin("#CDB294"), P.lin("#E2CFB6"), P.lin("#8A6A50")
STRAW, STRAW_PALE = P.lin("#D9AE62"), P.lin("#EBCB8C")
BARK, BARK_MARK = P.lin("#E4DAD6"), P.lin("#5A4E54")
HOLLOW = P.lin("#3A3340")          # the inside of a coat
RIME = P.lin("#E3E6F2")

# height of the shoulders, half their width, hem, how the coat looks, and the one thing that was theirs
KIND = {
    "effigy_a": dict(seed=4, top=1.36, wide=.255, hem=.38, foot=.285, deep=.140, arm=.50, wool=P.lin("#A08880"), dark=P.lin("#7C666A"), patch=P.lin("#A3876F"), sides=10, head=(.128, .162, .135), bow=27, tip=-9, lean=(2.0, -3.0), mitten=P.lin("#D9A24C"), hand=-1, scarf=.62),
    "effigy_b": dict(seed=11, top=.77, wide=.172, hem=.24, foot=.200, deep=.104, arm=.31, wool=P.lin("#8A95B8"), dark=P.lin("#6C749A"), patch=P.lin("#A3876F"), sides=8, head=(.108, .126, .112), bow=30, tip=12, lean=(3.0, 4.0), mitten=P.lin("#C9654B"), hand=1, scarf=.40),
}

# Where they stand: x, z, which. Four to six metres off the walked line, clear of everything people have to reach; all of them look away from the lodge.
PLACES = [(-36.9, 123.1, "effigy_a"), (-74.7, 92.3, "effigy_a"), (-102.9, 77.2, "effigy_b"), (-101.4, 77.2, "effigy_b"), (50.8, 118.9, "effigy_a"), (105.8, 94.7, "effigy_b"),
          (119.1, 29.4, "effigy_a"), (-41.5, -138.5, "effigy_a"), (167.1, -145.5, "effigy_a")]
LODGE = (-16.5, 117.5)


def stand(low):
    """The list for the layout. low(x, z, r): the lowest ground under a foot of radius r."""
    return [{"model": m, "pos": [round(x, 3), round(float(low(x, z, .25)), 3), round(z, 3)], "yaw": round(math.atan2(x - LODGE[0], z - LODGE[1]), 3)} for x, z, m in PLACES]


def around(c, rx, rz, n, fold=None, phase=0.0, M=None):
    """A level ring, wound so that a loft going up faces out."""
    r = []
    for i in range(n):
        t = phase + 2 * PI * i / n
        k = 1.0 if fold is None else fold[i % len(fold)]
        r.append(V(math.cos(t) * rx * k, 0, -math.sin(t) * rz * k))
    r = np.array(r)
    return (r if M is None else r @ np.asarray(M).T) + np.asarray(c, float)


def pillow(m, c, a, b, h, rnd, M=None, n=6):
    """Snow that nobody has brushed off."""
    k = [rnd.uniform(.86, 1.10) for _ in range(n)]
    m.loft([around(c, a, b, n, k, .3, M), around(V(*c) + [0, h * .62, 0], a * .92, b * .92, n, k, .3, M), around(V(*c) + [0, h, 0], a * .50, b * .50, n, k, .3, M)],
           [P.SNOW_DEEP, P.SNOW, P.SNOW], cap0=False)


def effigy(name):
    k = KIND[name]
    p_ = random.Random(k["seed"])
    m = Mesh()
    n, top, W, hem, big = k["sides"], k["top"], k["wide"], k["hem"], name == "effigy_a"
    s = top / 1.36
    # the pole: birch, bark still on it
    m.tube([(0, -.30, 0), (.012, top * .5, 0), (0, top + .05, 0)], [.034 * s ** .5, .031 * s ** .5, .026 * s ** .5], BARK, 5, smooth=False, cap0=False, cap1=False)
    for y, a in ((hem * .28, .5), (hem * .62, 2.4), (hem * .80, .9)):
        q = .037 * s ** .5
        i = m.add_v([(math.sin(a + t) * q, y + dy, math.cos(a + t) * q) for t, dy in ((-.55, 0), (0, -.012), (.55, 0), (0, .014))])
        m.add_f([i, i + 1, i + 2, i + 3], BARK_MARK, 0)
    # shoulders: one bent bough, lower on one side
    sag = .40 * s
    bough = lambda u: V(u * k["arm"] * 1.12, top - .055 * s - sag * abs(u) ** 1.35 + .040 * s * u, .015 + .03 * abs(u))
    m.tube([bough(u) for u in (-1, -.72, 0, .72, 1)], [.012, .017, .024, .017, .010], P.mix(BARK, BARK_MARK, .35), 4, smooth=False)
    # the coat, stiff with frost. Its folds run all the way down; the hem hangs unevenly.
    f = [p_.uniform(.90, 1.10) for _ in range(n)]
    deepf = [1 + (q - 1) * 1.7 for q in f]
    ring = lambda y, rx, rz, fo, z=0.0: around((0, y, z), rx, rz, n, fo, PI / n)
    low = ring(hem, k["foot"], k["foot"] * .74, deepf, -.012)
    low[:, 1] += [p_.uniform(-.035, .045) * s for _ in range(n)]
    mid = (top - hem)
    rows = [low, ring(hem + mid * .16, k["foot"] * .93, k["foot"] * .68, f, -.008), ring(hem + mid * .52, W * .97, k["deep"] * 1.12, f), ring(top - .16 * s, W * 1.04, k["deep"] * 1.12, None), ring(top - .055 * s, W * .90, k["deep"] * .84, None), ring(top + .045 * s, W * .30, k["deep"] * .50, None)]
    m.loft(rows, [P.mix(RIME, k["wool"], .18), P.mix(k["wool"], RIME, .20), k["wool"], k["wool"], P.mix(k["wool"], k["dark"], .3), k["dark"]], cap0=False, cap1=False)
    m.add_f([m.add_v([q * [.93, 1, .93] + [0, .05 * s, 0]]) for q in low][::-1], HOLLOW, 0)          # and nobody inside
    # where it buttons, in a line that has slipped to one side; one button is gone
    front = lambda x, y: V(x, y, np.interp(y, [hem, hem + mid * .52, top - .15 * s, top], [k["foot"] * .74, k["deep"] * 1.12, k["deep"] * 1.10, k["deep"] * .5]) * 1.03 + .004)
    ys = [hem + .03 * s, hem + mid * .30, hem + mid * .60, top - .10 * s]
    a = m.add_v([front(.030 * s + .014 * j, y) for j, y in enumerate(ys)])
    b = m.add_v([front(.056 * s + .014 * j * .6, y) for j, y in enumerate(ys)])
    for j in range(3):
        m.add_f([a + j, b + j, b + j + 1, a + j + 1], P.mix(k["dark"], HOLLOW, .45), 0)
    for u in ((.34, .52, .86) if big else (.40, .78)):
        c = front(.004 * s, hem + mid * u) + [0, 0, .006]
        i = m.add_v([c + V(math.cos(t), math.sin(t), 0) * .017 * s ** .5 for t in (0, PI / 2, PI, 3 * PI / 2)])
        m.add_f([i, i + 1, i + 2, i + 3], P.BRASS, 0)
    y = hem + mid * .30          # a patch, sewn on by someone who took care
    c = front(-.13 * s, y) + [0, 0, -.020 * s]
    M = rot("y", -24) @ rot("z", 7)
    i = m.add_v([c + M @ V(x * .055 * s, h_ * .062 * s, .012) for x, h_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    m.add_f([i, i + 1, i + 2, i + 3], k["patch"], 0)
    # sleeves with no hands in them: they stay as they froze
    ns = 6 if big else 5
    for side in (-1, 1):
        d = [bough(side * u) for u in ((.24, .55, .86) if big else (.28, .84))]
        rr = [(.094 * s, .080 * s), (.074 * s, .064 * s), (.082 * s, .054 * s)] if big else [(.098 * s, .082 * s), (.090 * s, .062 * s)]
        d = [q - V(0, (.018 + .022 * j) * s, 0) for j, q in enumerate(d)]
        cs = [k["wool"], k["wool"], P.mix(k["wool"], RIME, .55)] if big else [k["wool"], P.mix(k["wool"], RIME, .5)]
        m.tube(d, rr, cs, ns, cap0=False, cap1=False, up=(0, 1, 0))
        e = d[-1] + (d[-2] - d[-1]) * .10
        ax = (d[-1] - d[-2]) / np.linalg.norm(d[-1] - d[-2])
        w = np.cross(ax, V(0, 0, 1)); w /= np.linalg.norm(w)
        i = m.add_v([e + w * math.cos(t) * rr[-1][0] * .9 + np.cross(ax, w) * math.sin(t) * rr[-1][1] * .9 for t in np.arange(ns) * 2 * PI / ns])
        fc = [i + j for j in range(ns)]
        v = [m.v[q] for q in fc]
        m.add_f(fc if np.cross(v[1] - v[0], v[2] - v[0]) @ ax > 0 else fc[::-1], HOLLOW, 0)
        for q in range(4 if big else 3):          # what they are stuffed with
            t = p_.uniform(0, 2 * PI)
            o = e + (w * math.cos(t) * rr[-1][0] + np.cross(ax, w) * math.sin(t) * rr[-1][1]) * .55
            j = m.add_v([o - w * .007, o + w * .007, o + ax * p_.uniform(.07, .13) * s ** .5 + V(p_.uniform(-.02, .02), -.03, p_.uniform(-.03, .03))])
            m.add_f([j, j + 1, j + 2], STRAW_PALE, 0)
            m.add_f([j + 2, j + 1, j], STRAW, 0)
        if side == k["hand"]:          # one mitten, pulled over the end of the bough so that it would not get lost
            g = bough(side * 1.0)
            h = lambda t, x=0.0: g + V(side * .012 + x, .012 - t, 0)
            z_ = s ** .7
            m.loft([around(h(.150 * z_), .030 * z_, .018 * z_, 6), around(h(.105 * z_), .046 * z_, .026 * z_, 6), around(h(.045 * z_), .042 * z_, .026 * z_, 6), around(h(.0), .034 * z_, .024 * z_, 6), around(h(-.030 * z_), .040 * z_, .029 * z_, 6)],
                   [k["mitten"]] * 3 + [P.mix(k["mitten"], P.IVORY, .55)] * 2)
            m.tube([h(.050 * z_, side * .034 * z_), h(.092 * z_, side * .064 * z_)], [.017 * z_, .010 * z_], k["mitten"], 4, cap0=False)
    # the head: straw in a sack, a cloth drawn over it and tied. It hangs a little, as if it were looking at the ground.
    hx, hy, hz = k["head"]
    H = rot("z", k["tip"]) @ rot("x", k["bow"])
    c = V(0, top + .055 * s + hy * .86, .020 * s)
    nh = 10 if big else 8
    lv = lambda y, w_, z=0.0, fold=0.0, d=1.0: around(c + H @ V(0, y * hy, z * hz), hx * w_, hz * w_ * d, nh, [1 + fold * (1 if q % 2 else -1) + p_.uniform(-.03, .03) for q in range(nh)], PI / nh, H)
    # below the cord the cloth stands out in stiff pleats; above it the pleats run up and are lost over the straw
    m.loft([lv(-1.34, .80, .02, .20), lv(-1.02, .47, .0, .10), lv(-.60, .86, .03, .05), lv(-.02, 1.04, .05, .03, .95), lv(.54, .90, -.04), lv(.92, .48, -.14)],
           [P.mix(SACK_PALE, RIME, .5), P.mix(SACK, CORD, .35), SACK, P.mix(SACK, SACK_PALE, .7), SACK_PALE, SACK_PALE], cap0=False)
    m.tube([c + H @ V(math.cos(t) * hx * .52, -hy * 1.00, math.sin(t) * hz * .52) for t in np.linspace(0, 2 * PI, 7)], [.013 * s ** .5] * 7, CORD, 3, smooth=False, cap0=False, cap1=False)
    for x, y, z, l in ((-.30, -.98, -.96, .52), (.26, -1.04, -1.0, .60)):          # the two ends of the knot, at the nape
        q = c + H @ V(x * hx * .3, -hy * .80, -hz * .55)
        e = c + H @ V(x * hx * 1.4, y * hy * 1.55, z * hz * (1 + l * .5))
        u = V(.028 * s ** .5, 0, 0)
        i = m.add_v([q - u * .4, q + u * .4, e + u, e - u])
        m.add_f([i, i + 1, i + 2, i + 3], SACK_PALE, 0)
        m.add_f([i + 3, i + 2, i + 1, i], P.mix(SACK, CORD, .2), 0)
    for i in range(9 if big else 6):          # straw working out at the neck
        t = p_.uniform(0, 2 * PI)
        q = c + H @ V(math.cos(t) * hx * .42, -hy * .92, math.sin(t) * hz * .42)
        e = q + V(math.cos(t) * .075, -p_.uniform(.02, .075), math.sin(t) * .075) * s ** .5
        o = V(-math.sin(t), 0, math.cos(t)) * .008
        j = m.add_v([q - o, q + o, e])
        m.add_f([j, j + 1, j + 2], P.mix(STRAW, STRAW_PALE, p_.random()), 0)
        m.add_f([j + 2, j + 1, j], STRAW, 0)
    # the scarf, in the red everyone here wears; one end has frozen out on the wind
    r0 = V(0, top + .030 * s, .006)
    nk = 8 if big else 6
    turn = lambda dy, w_, up_: [r0 + V(math.cos(-t) * W * w_, dy + .020 * s * math.sin(t * 2 + 1), math.sin(-t) * k["deep"] * w_ * 1.30) for t in np.arange(nk) * 2 * PI / nk]
    m.loft([np.array(turn(-.050 * s, .50, 0)), np.array(turn(-.010 * s, .62, 0)), np.array(turn(.050 * s, .50, 0))], [P.EMBER_DARK, P.EMBER, P.EMBER_LIGHT], cap0=False, cap1=False)
    L = k["scarf"]
    ends = [[V(.055 * s, top - .02 * s, k["deep"] * .95), V(.075 * s, top - L * .36, k["deep"] * 1.24), V(.055 * s, top - L * .72, k["deep"] * 1.42)],
            [V(.085 * s, top + .0, k["deep"] * .55), V(.20 * s, top - .06 * s, k["deep"] * 1.30), V(.36 * s, top - .05 * s, k["deep"] * 1.75), V(.50 * s, top - .13 * s, k["deep"] * 1.65)]]
    for q, (line, u) in enumerate(zip(ends, (V(.046 * s, .004, 0), V(.006, .046 * s, .012)))):
        a = [m.add_v([c_ - u * (1 + .12 * j), c_ + u * (1 + .12 * j)]) for j, c_ in enumerate(line)]
        for j in range(len(a) - 1):
            col = [P.EMBER, P.EMBER_LIGHT, P.EMBER][j]
            tip = P.mix(P.EMBER, RIME, .45) if j == len(a) - 2 else col
            fc, cc = [a[j], a[j] + 1, a[j + 1] + 1, a[j + 1]], [col, col, tip, tip]
            m.add_f(fc, cc, 0)
            m.add_f(fc[::-1], [P.mix(x, P.EMBER_DARK, .5) for x in cc[::-1]], 0)
    if big:
        up_ = [around((0, top - .045 * s, -.004), W * .56, k["deep"] * .88, 8, None, PI / 8), around((0, top + .055 * s, -.022), W * .66, k["deep"] * 1.06, 8, None, PI / 8)]
        for q in range(8):          # open at the throat
            if q not in (5, 6):
                a = m.add_v([up_[0][q], up_[0][(q + 1) % 8], up_[1][(q + 1) % 8], up_[1][q]])
                m.add_f([a, a + 1, a + 2, a + 3], [k["dark"], k["dark"], k["wool"], k["wool"]], 0)
                m.add_f([a + 3, a + 2, a + 1, a], HOLLOW, 0)
    # snow where it would lie on anyone who had stood here since it began
    for side, w_ in ((-1, 1.0), (1, .78)):
        q = V(side * W * .66, top - .075 * s, 0)
        A = rot("z", -side * 22)
        pillow(m, q + V(0, .040 * s, -.004), .125 * s * w_, .105 * s, .058 * s * w_ + .014, p_, A)
    pillow(m, c + H @ V(.0, hy * .36, -hz * .16), hx * .97, hz * .97, .118 * s ** .5, p_, H @ rot("x", -20), 8 if big else 6)
    # and drifted up against the pole
    kf = [p_.uniform(.82, 1.12) for _ in range(8)]
    r_ = .36 * s ** .6
    m.loft([around((0, -.14, 0), r_ * 1.25, r_ * 1.12, 8, kf), around((.01, .035 * s, .0), r_ * .74, r_ * .68, 8, kf), around((.0, .105 * s, .0), r_ * .26, r_ * .24, 8, kf)], [P.SNOW, P.SNOW, P.SNOW], cap0=False)
    # none of them stands quite straight
    T = rot("z", k["lean"][0]) @ rot("x", k["lean"][1])
    m.v = [np.asarray(q) if q[1] < .12 * s else T @ np.asarray(q) for q in m.v]
    return m


class _Alone:
    """What ancient.write wants: a mesh and its colliders. There are none; people walk past these, not into them."""
    def __init__(self, m):
        self.m, self.hulls, self.skin = m, [], []


BUILD = {k: (lambda path, k=k: write(path, [(k.title().replace("_", ""), _Alone(effigy(k)), (0, 0, 0))], gen=GEN, dist=.35, strength=.55, ground=0.0)) for k in KIND}


def build(name, path):
    return BUILD[name](path)
