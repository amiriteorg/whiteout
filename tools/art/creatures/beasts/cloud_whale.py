"""Cloud Whale: 90 m of quiet. A body the colour of evening cloud, a pleated throat, long fins and flukes with daylight in them, and the weather it carries on its back."""
from .kit import *
from .kit import _face
from .clay import Clay
LAV, BLUE, CREAM, ROSE, DUSK = lin("#EDF0FC"), lin("#D6E0F8"), lin("#FFFBF4"), lin("#FAEDEE"), lin("#BCC7EA")
PLEAT, GROOVE, LIP = lin("#FFFDFB"), lin("#C3CCEA"), lin("#7C86B0")
AQUA, AQUA_L, MINT = lin("#84D2EC"), lin("#AEEAF8"), lin("#E2FFFB")
NOSE, TAIL = 45.0, -37.5
JZ = (0.0, -8.5, -16.5, -24.0, -31.0)           # the back half of the spine
Z_ = [-37.5, -30, -20, -10, 0, 10, 20, 25, 29, 34, 40, 43, 44.4, 45]
cur = lambda v: (lambda z: float(xf.pchip(Z_, v, np.array([z]))[0]))
TOP = cur([4.9, 4.9, 5.6, 6.8, 7.8, 8.3, 7.9, 7.3, 6.8, 6.2, 5.4, 4.8, 4.3, 3.8])
BOT = cur([3.4, 2.1, -1.0, -4.6, -7.4, -9.0, -9.4, -8.9, -8.2, -6.9, -3.6, -.6, 1.6, 3.2])
MID = cur([4.15, 3.5, 2.4, 1.0, -.2, -.9, -.8, .1, 1.5, 3.0, 3.9, 3.8, 3.7, 3.5])         # where it is widest; over the head this is the mouth
WID = cur([.95, 1.9, 3.9, 6.2, 8.1, 9.0, 8.8, 8.3, 7.7, 6.8, 5.2, 3.7, 2.4, .9])
EDGE = lambda z: float(xf.pchip([-6, 6, 16, 21, 25, 46], [158, 132, 112, 101, 90, 90], np.array([z]))[0])         # where the throat begins, degrees from the back


def sec(z, a, out=0.0):
    """A point of the skin: a degrees round from the back, to +x."""
    t = math.radians(a)
    s, c = math.sin(t), math.cos(t)
    p = .74 if c > 0 else .86
    y, w = MID(z), WID(z)
    h = (TOP(z) if c > 0 else BOT(z)) - y
    q = np.array([math.copysign(abs(s) ** p, s) * w, y + h * abs(c) ** p, z])
    if out:
        n = xf.unit(np.array([s * abs(h), c * w, 0]) + [0, 1e-6, 0])
        q = q + n * out
    return q


def wt(z):
    """Spine weights by where along it one is."""
    J = [("head", 31.0), ("neck", 21.0), ("body", 8.0)] + [("spine_%d" % (i + 1), q) for i, q in enumerate(JZ)]
    for (a, za), (b, zb) in zip(J, J[1:]):
        if z >= za:
            return {a: 1.0}
        if z > zb:
            return wmix({b: 1.0}, {a: 1.0}, float(xf.sm(zb, za, np.array([z]))[0]))
    return {J[-1][0]: 1.0}


def skinbody(S, rg):
    zs = [45, 44.2, 42.6, 40, 36.6, 33, 29.4, 25.6, 21.6, 17.4, 13, 8.6, 4.2, -.2, -4.6, -9, -13.4, -17.8, -22, -26, -30, -34, -37.5]
    n = 16
    V, W = [], []
    for i, z in enumerate(zs):
        for j in range(n):
            a = 360 * (j + .5 * (i % 2)) / n
            zz = z + (rg.uniform(-.7, .7) if 2 < i < len(zs) - 2 else 0)
            a += rg.uniform(-3, 3) if 2 < i < len(zs) - 2 else 0
            V.append(sec(zz, a))
            W.append(wt(zz))
    i0 = S.mark()
    for p, w in zip(V, W):
        S.add_v([p], w)
    for i in range(len(zs) - 1):
        for j in range(n):
            k = (j + 1) % n
            a, b, c, d = i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j
            for t in (((a, b, c), (a, c, d)) if i % 2 else ((a, b, d), (b, c, d))):
                q = np.array([V[x] for x in t])
                m = q.mean(0)
                o = np.array([m[0], m[1] - MID(m[2]), 0])
                an = abs(math.degrees(math.atan2(o[0], o[1])))
                if m[2] > 0 and an > EDGE(m[2]) + 24:
                    continue
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                u = abs(nn[1]) / (np.linalg.norm(nn) + 1e-9) * (1 if o[1] > 0 else -1)
                g = float(np.clip(.5 + .42 * math.sin(m[2] * .21 + m[1] * .35) + .30 * math.sin(m[2] * .47 - m[0] * .5) + rg.uniform(-.22, .22), 0, 1))       # large soft patches, like the shade in a cloud
                col = mix(LAV, BLUE, g)
                if u > .55:
                    col = mix(col, CREAM, .45 + .5 * rg.rand())
                elif g < .22:
                    col = mix(col, ROSE, .35)
                elif u < -.3:
                    col = mix(col, DUSK, .25 + .3 * rg.rand())
                _face(S, i0, V, [(t, col)], o, .06)
    c = sec(45.4, 0) * [0, 0, 1] + [0, 3.55, 0]
    k = S.add_v([c], wt(45))
    for j in range(n):
        f = [i0 + j, i0 + (j + 1) % n, k]
        S.add_f(f[::-1], mix(LAV, CREAM, .5), 0, .06)


def throat(S, rg):
    """The pleats: long plates with a shadow between each and the next, from the chin to the middle of the belly."""
    zs = [44.95, 44.3, 42.6, 39.8, 36.2, 32, 27.6, 23, 18, 13, 8, 3, -2, -6]
    n = 15
    V, W = [], []
    for z in zs:
        e = EDGE(z)
        d = float(xf.pchip([-6, 0, 12, 30, 42, 45.2], [-.35, .10, .42, .55, .36, -.10], np.array([z]))[0])
        for i in range(n):
            for f, k in ((.0, 1.0), (.78, 1.0), (.89, 0)):
                a = e + (360 - 2 * e) * (i + f) / (n - .30)
                V.append(sec(z, a, d if k else d - .62 * min(1, WID(z) / 5)))
                W.append(wt(z))
    m = 3 * n
    i0 = S.mark()
    for p, w in zip(V, W):
        S.add_v([p], w)
    for i in range(len(zs) - 1):
        for j in range(m - 2):
            q = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            c = np.mean([V[x] for x in q], 0)
            o = np.array([c[0], c[1] - MID(c[2]) - .01, 0])
            k = (PLEAT if j % 3 == 0 else GROOVE)
            if j % 3 == 0:
                k = mix(k, mix(ROSE, LAV, rg.rand()), .10 + .35 * rg.rand())
            _face(S, i0, V, [(q, k)], o if j % 3 == 0 else o + np.array([(-1 if j % 3 == 1 else 1) * o[1], (1 if j % 3 == 1 else -1) * o[0], 0]) * -.6, .08 if j % 3 == 0 else .05)
    # the mouth: one long dark line, turned down past the eye
    ml = [45.3, 44.4, 42.6, 39.8, 36.2, 32, 28.6, 25.8, 23.4, 21.8]
    for s in (1, -1):
        L = []
        for i, z in enumerate(ml):
            a = 90 + (0 if z > 26 else (26 - z) ** 1.5 * 1.9)
            h = (.26, .30, .34, .38, .40, .42, .42, .38, .30, .04)[i]
            p = sec(z, a, .50 if z < 44 else .3)
            L += [p + [0, -h * .4, 0], p + [.12, h * .3, 0], sec(z, a, .02) + [0, h * 1.3, 0]]
        L = [p * [s, 1, 1] for p in L]
        k = S.mark()
        for i, p in enumerate(L):
            S.add_v([p], wt(p[2]))
        for i in range(len(ml) - 1):
            for u in (0, 1):
                q = [3 * i + u, 3 * i + u + 1, 3 * i + u + 4, 3 * i + u + 3]
                _face(S, k, L, [(q, LIP if u == 0 else mix(LIP, LAV, .35))], np.array([s, .1 + .8 * u, .05]), .04)


def fin(S, rg, pts, chord, thick, bones, tint, nu, nv, up, knob=0.0):
    """A long blade between leading and trailing edge. pts(u): middle; chord(u): (ahead, behind); bones(u): weights."""
    U = np.linspace(0, 1, nu)
    G = {1: [], -1: []}
    W = []
    for i, u in enumerate(U):
        p = pts(u)
        f, b = chord(u)
        n = up(u)
        for k in range(nv):
            v = k / (nv - 1)
            uu = (rg.uniform(-.35, .35) / nu) if 0 < i < nu - 1 and 0 < k < nv - 1 else 0
            q = pts(u + uu) if uu else p
            q = q + f * (1 - v) + b * v
            if k == 0 and i % 2 and knob:
                q = q + xf.unit(f) * knob * (1 - u)
            h = thick * (1 - .85 * u) * (math.sin(math.pi * min(1, .12 + v ** .7 * .88)) if 0 < k < nv - 1 else .0)
            G[1].append(q + n * h)
            G[-1].append(q - n * h * .7)
            W.append(bones(u))
    for sg in (1, -1):
        V = G[sg]
        i0 = S.mark()
        for p, w in zip(V, W):
            S.add_v([p], w)
        for i in range(nu - 1):
            for k in range(nv - 1):
                a, b, c, d = i * nv + k, (i + 1) * nv + k, (i + 1) * nv + k + 1, i * nv + k + 1
                for t in (((a, b, c), (a, c, d)) if (i + k) % 2 else ((a, b, d), (b, c, d))):
                    q = np.array([V[x] for x in t])
                    if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-5:
                        continue
                    u = np.mean([U[x // nv] for x in t])
                    col, e = tint(u, np.mean([(x % nv) / (nv - 1) for x in t]), sg)
                    _face(S, i0, V, [(t, col)], up(u) * sg, e)


def fins(S, rg):
    def tint(u, v, sg):
        g = rg.rand()
        c = mix(mix(LAV, BLUE, g), AQUA, float(np.clip(u * 3.2 - .1, 0, 1)))
        c = mix(c, AQUA_L, float(np.clip((u - .25) * 1.2, 0, .8)) * (.4 + .6 * g))
        c = mix(c, MINT, float(np.clip((u - .55) * 1.6, 0, .85)) * (.5 + .5 * rg.rand()))
        if v < .2:
            c = mix(c, CREAM, .5)
        return c, (.08 if u < .16 else .72 + .20 * g)
    H = Sculpt()
    P0 = np.array([[5.2, -2.4, 16.2], [11.6, -6.6, 13.2], [16.6, -10.8, 8.2], [20.6, -15.0, 1.6], [22.6, -18.4, -5.6]])
    at = lambda u: np.array([xf.pchip([0, .25, .5, .75, 1], P0[:, a], np.array([np.clip(u, 0, 1)]))[0] for a in range(3)])
    w = lambda u: float(xf.pchip([0, .12, .35, .65, .88, 1], [2.8, 3.2, 3.9, 3.3, 1.8, .06], np.array([u]))[0])
    d_ = xf.unit(np.array([.42, .10, 1.0]))

    def bones(u):
        a = wmix({"body": 1.0}, {"fin_l_1": 1.0}, float(np.clip(u * 9, 0, 1)))
        a = wmix(a, {"fin_l_2": 1.0}, float(xf.sm(.22, .48, np.array([u]))[0]))
        return wmix(a, {"fin_l_3": 1.0}, float(xf.sm(.56, .82, np.array([u]))[0]))
    nrm = xf.unit(np.array([.62, .74, -.10]))
    fin(H, rg, at, lambda u: (d_ * w(u) * 1.0, -d_ * w(u) * 1.25), .95, bones, tint, 13, 6, lambda u: nrm, .55)
    # flukes: out, back and up at the tips
    Q = np.array([[.2, 4.2, -36.4], [4.2, 4.4, -38.4], [9.0, 5.2, -40.6], [13.4, 7.0, -42.8], [16.4, 9.8, -45.0]])
    at2 = lambda u: np.array([xf.pchip([0, .25, .5, .75, 1], Q[:, a], np.array([np.clip(u, 0, 1)]))[0] for a in range(3)])
    w2 = lambda u: float(xf.pchip([0, .2, .5, .8, 1], [2.8, 4.0, 3.9, 2.3, .05], np.array([u]))[0])
    d2 = xf.unit(np.array([.34, .0, 1.0]))
    b2 = lambda u: wmix(wmix({"spine_5": 1.0}, {"fluke_l_1": 1.0}, float(np.clip(u * 5, 0, 1))), {"fluke_l_2": 1.0}, float(xf.sm(.42, .75, np.array([u]))[0]))
    fin(H, rg, at2, lambda u: (d2 * w2(u), -d2 * w2(u) * .95), .55, b2, lambda u, v, sg: tint(min(1, .22 + u * .8), v, sg), 11, 5, lambda u: xf.unit(np.array([-.12 - .55 * u, 1, 0])))
    S.add(H)
    o = Sculpt()
    o.merge(H, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("_l_", "_r_"): x for b, x in w_.items()} for w_ in o.w]
    S.merge(o)


def clouds(S, rg):
    """What it carries: a bank of cumulus along the back, drawn out behind, and a little on the flanks."""
    c = Clay(1.0)
    w = {"body": 1.0}
    for p, r in (((0, 8.6, 11), (4.2, 2.4, 5.0)), ((2.6, 9.6, 6.5), (3.8, 3.0, 4.2)), ((-2.8, 9.4, 4.5), (3.6, 2.9, 4.4)), ((.3, 11.4, 3.2), (3.7, 3.3, 4.0)), ((-.6, 10.8, -2.4), (4.0, 3.2, 4.4)), ((3.0, 9.2, -.6), (3.4, 2.6, 4.0)), ((-3.4, 8.6, -4.2), (3.0, 2.4, 3.6)), ((2.0, 9.4, -7.4), (3.0, 2.6, 3.8)),
                 ((-.8, 8.8, -11.5), (2.6, 2.2, 3.6)), ((1.0, 8.0, -16.5), (1.9, 1.7, 3.0)), ((4.8, 7.6, 3.6), (2.6, 1.9, 3.4)), ((-5.0, 7.4, .8), (2.5, 1.9, 3.4))):
        c.egg(p, r, w, 1.1)
    for a, b, r0, r1 in (((.3, 12.8, .5), (.8, 15.4, -10.5), 1.9, .18), ((-1.4, 11.6, -5.5), (-2.4, 13.4, -16.5), 1.8, .16), ((2.0, 10.4, -9.5), (3.0, 11.6, -20.0), 1.5, .14), ((-.8, 9.2, -14), (-.9, 9.8, -24.0), 1.3, .12)):
        c.limb(a, b, r0, r1, w, 1.4)
    shade = lambda p, n: (mix(CREAM, lin("#FFFFFF"), .5 * rg.rand()), .06) if n[1] > .25 else ((mix(CREAM, LAV, .35 + .5 * rg.rand()), .06) if n[1] > -.35 else (mix(LAV, BLUE, rg.rand()), .06))
    inside = lambda p, n: abs(p[0]) < WID(p[2]) and p[1] < TOP(p[2]) - 1.6 and n[1] < .2
    skin(S, c, 900, .62, shade, sym=False, drop=inside, w=lambda p: wt(p[2]))
    for s in (1, -1):
        c = Clay(1.0)
        for p, r in (((7.6, -3.6, 1.5), (2.2, 1.7, 3.4)), ((7.6, -2.4, -1.6), (1.8, 1.7, 2.6)), ((6.4, -3.4, -5.6), (1.6, 1.2, 3.0)), ((8.4, -4.4, 4.6), (1.2, 1.0, 2.2))) if s > 0 else (((7.8, -2.6, -.6), (2.0, 1.7, 3.2)), ((7.0, -1.4, -4.2), (1.7, 1.6, 2.6)), ((5.6, -1.4, -8.6), (1.4, 1.1, 3.0))):
            c.egg(np.array(p) * [s, 1, 1], r, w, .9)
        skin(S, c, 150, .5, shade, sym=False, w=lambda p: wt(p[2]))


def eyes(S):
    for s in (1, -1):
        z, a = 25.4, 77
        p, q = sec(z, a, .06), sec(z, a, 1.0)
        n = xf.unit((q - p) * [1, .6, 0] + [0, 0, .22])
        f = xf.unit(np.array([0, -.12, 1.0]) - n * (np.array([0, -.12, 1.0]) @ n))
        u = np.cross(n, f)
        u = u if u[1] > 0 else -u
        w = {"neck": .5, "head": .5}
        w = wt(z)
        ring = lambda rx, ry, h, m, dy=0.0: [p + n * h + f * math.cos(t) * rx + u * (math.sin(t) * ry + dy) for t in np.arange(m) * 2 * math.pi / m]
        flip = np.array([s, 1, 1])
        for v, col, e in ((ring(1.15, .70, .10, 8), DUSK, .05), (ring(.60, .43, .22, 8), lin("#2A3052"), .0), (ring(.12, .12, .30, 5, .18), lin("#FFFFFF"), .6)):
            v = [x * flip for x in v]
            i = S.add_v(v, w)
            for k in range(1, len(v) - 1):
                _face(S, i, v, [((0, k, k + 1), col)], n * flip, e)
        lid = [p + n * .16 + f * 1.5 - u * .05, p + n * .42 + f * .5 + u * .62, p + n * .42 - f * .6 + u * .66, p + n * .16 - f * 1.7 + u * .1, p + n * .05 - f * .5 + u * 1.35, p + n * .05 + f * .7 + u * 1.25]
        lid = [x * flip for x in lid]
        i = S.add_v(lid, w)
        _face(S, i, lid, [((0, 1, 5), mix(LAV, CREAM, .3)), ((1, 2, 4), mix(LAV, CREAM, .5)), ((1, 4, 5), mix(LAV, CREAM, .5)), ((2, 3, 4), LAV)], n * flip, .06)


def build():
    B = [("root", None, (0, 0, 0)), ("body", "root", (0, 0, 8.0)), ("neck", "body", (0, .4, 21.0)), ("head", "neck", (0, 1.8, 31.0))]
    p = "body"
    for i, z in enumerate(JZ):
        n = "spine_%d" % (i + 1)
        B.append((n, p, (0, (TOP(z) + BOT(z)) / 2, z)))
        p = n
    for k, s in (("l", 1), ("r", -1)):
        B += [("fin_%s_1" % k, "body", (s * 7.6, -3.8, 15.0)), ("fin_%s_2" % k, "fin_%s_1" % k, (s * 13.4, -8.0, 11.4)), ("fin_%s_3" % k, "fin_%s_2" % k, (s * 18.6, -12.8, 5.4)),
              ("fluke_%s_1" % k, "spine_5", (s * .8, 4.2, -36.6)), ("fluke_%s_2" % k, "fluke_%s_1" % k, (s * 7.4, 5.2, -40.8))]
    sk = Free(B)
    S = Sculpt()
    rg = rnd(90)
    skinbody(S, rg)
    throat(S, rg)
    fins(S, rg)
    clouds(S, rg)
    eyes(S)

    def swim(p, C_):
        """One stroke, twelve seconds: it begins as a nod, runs down the back and ends in the flukes."""
        o = {"root.y": -1.1 * C_(.06), "body.pitch": 1.7 * C_(.20), "neck.pitch": -1.5 * C_(.16), "head.pitch": -1.6 * C_(.10) - .6, "body.roll": 1.6 * C_(.55), "body.yaw": .8 * C_(.30), "head.yaw": 1.6 * C_(.38)}
        for i in range(5):
            o["spine_%d.pitch" % (i + 1)] = (2.0, 3.0, 4.2, 5.4, 6.6)[i] * C_(.30 + .075 * i)
            o["spine_%d.yaw" % (i + 1)] = .9 * C_(.40 + .08 * i)
        for k, s in (("l", 1), ("r", -1)):
            d = .02 * s
            o["fin_%s_1.roll" % k] = s * (3 + 7 * C_(.10 + d))
            o["fin_%s_1.pitch" % k] = 4 * C_(.34 + d)
            o["fin_%s_2.roll" % k] = s * 6 * C_(.22 + d)
            o["fin_%s_3.roll" % k] = s * 7 * C_(.33 + d)
            o["fluke_%s_1.pitch" % k] = 9 * C_(.70)
            o["fluke_%s_1.roll" % k] = s * 5 * C_(.72 + d)
            o["fluke_%s_2.roll" % k] = s * 9 * C_(.80 + d)
        return o
    return sk, S, {"swim": sk.clip(12.0, True, swim)}, {}


FINISH = dict(var=.04)
SPEC = dict(height=34.0, budget=6000, ao=3.5, loops=["swim"], notes="origin in the middle of the body; 90 m from chin to flukes, looks along +Z; swim is one stroke of 12 s, good for about 8 m/s; it banks well with up to 15 degrees of roll on root")
