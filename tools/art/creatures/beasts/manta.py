"""The sky manta, 14 m across, made from the owner's sheet (adopted/manta.npz): the mask, the body, the horns and the wings are one skin that bends.
The sheet's views disagree about the tails; there are four, two on each side, as in its front and back views, and they are modelled here.
It draws them hanging in the front view and trailing in the side view, so the glide passes through both: hanging at 5.2 s, trailing at 0.8 s.
The tails' numbers are shares of the height of the drawing (7.1 m), the origin of the model lies in the body's middle, at y = .70."""
from .quad import *
from .kit import wmix, math, Free, euler_of
from .painted import Painted

H, MID = 7.1, .70
SILK, SILK1 = lin("#A8C3E4"), lin("#C6E0EE")
P = lambda x, y, z: Q([x, y - MID, z]) * H
SEAT = (0, .90, -.40)           # level snow-white back between the horns, .77 high; the rider lies or kneels, facing the head
# joints of the wing in metres: in the middle of the pale band, and those the sail below it swings on
WING = [(.95, .28, -.10), (2.15, .62, -1.10), (3.70, 1.25, -2.40), (5.30, 1.55, -3.15)]
TRAIL = [(1.50, .10, -.75), (2.95, .75, -1.75), (4.40, 1.25, -2.70)]
# the tails' courses at the two moments: x, y hanging, y trailing, z
SILKS = dict(ribbon=[(.068, .690, .690, .020), (.095, .500, .400, -.17), (.160, .280, .315, -.46), (.195, .140, .370, -.75), (.150, -.050, .355, -1.01), (.217, -.237, .202, -1.23)],
             silk=[(.090, .690, .690, -.030), (.125, .520, .485, -.27), (.200, .360, .470, -.56), (.262, .210, .540, -.82), (.258, .110, .585, -1.09), (.231, .052, .515, -1.30)])


def bind(v, top):
    """Weights of a place of the skin. top: height of the pale band over it."""
    x, y, z = abs(v[0]), v[1], v[2]
    k = "l" if v[0] > 0 else "r"
    f = lambda a, b, q: float(xf.sm(a, b, q))
    w = {"chest": 1.0}
    for n, a, b in (("neck", .9, 1.7), ("head", 1.7, 2.5)):
        w = wmix(w, {n: 1.0}, f(a, b, z))
    for n, a, b in (("body", -.9, -1.5), ("tail_1", -1.5, -2.1), ("tail_2", -2.3, -3.0)):
        w = wmix(w, {n: 1.0}, f(-a, -b, -z))
    r = f(.60, 1.60, x) * (1 - f(1.4, 2.2, z)) * (1 - f(1.5, 2.0, -z) * f(-1.35, -1.15, -x))          # neither the cheeks nor the rump fly
    if r:
        g = {"wing_%s_1" % k: 1.0}
        for i in (1, 2, 3):
            g = wmix(g, {"wing_%s_%d" % (k, i + 1): 1.0}, f(WING[i][0] - .55, WING[i][0] + .55, x))
        a = f(.55, 1.35, top - y) * f(1.0, 1.6, x)
        if a:
            q = {"wing_%s_trail_1" % k: 1.0}
            for i, u in ((2, 2.2), (3, 3.7)):
                q = wmix(q, {"wing_%s_trail_%d" % (k, i): 1.0}, f(u - .6, u + .6, x))
            g = wmix(g, q, a)
        w = wmix(w, g, r)
    a = f(.42, .70, -y) * f(.45, .62, x) * (z > .5 - .5 * x)          # the sand-coloured fins under the chest
    return wmix(w, {"fin_%s_1" % k: 1.0}, a) if a else w


def build():
    B = [("root", None, (0, 0, 0)), ("body", "root", (0, 0, 0)), ("chest", "body", (0, .15, .30)), ("neck", "chest", (0, .20, 1.35)), ("head", "neck", (0, .25, 2.10)), ("tail_1", "body", (0, .30, -1.60)), ("tail_2", "tail_1", (0, .10, -2.60))]
    bend = {}
    for k, s in (("l", 1), ("r", -1)):
        p = "chest"
        for i, (x, y, z) in enumerate(WING):
            B.append(("wing_%s_%d" % (k, i + 1), p, (s * x, y, z)))
            p = "wing_%s_%d" % (k, i + 1)
        for i, (x, y, z) in enumerate(TRAIL):
            B.append(("wing_%s_trail_%d" % (k, i + 1), "wing_%s_%d" % (k, i + 1), (s * x, y, z)))
        B.append(("fin_%s_1" % k, "chest", (s * .70, -.35, .85)))
        B.append(("fin_%s_2" % k, "head", (s * .90, .10, 2.00)))
        for n, R in SILKS.items():
            a = [P(s * x, y, z) for x, y, _, z in R]
            b = [P(s * x, y, z) for x, _, y, z in R]
            r = [(u + v) / 2 for u, v in zip(a, b)]
            p, W = "body", dict(a=np.eye(3), b=np.eye(3))
            for i in range(5):
                m = "%s_%s_%d" % (n, k, i + 1)
                B.append((m, p, r[i]))
                p = m
                e = {}
                for q, c in (("a", a), ("b", b)):                                      # how each bone turns to reach the course
                    w = np.asarray(xf.between(xf.unit(r[i + 1] - r[i]), xf.unit(c[i + 1] - c[i]))).reshape(3, 3)
                    e[q] = Q([float(np.ravel(v)[0]) for v in euler_of((W[q].T @ w)[None])])
                    W[q] = w
                bend[m] = e
    B.append(("seat", "chest", SEAT))
    sk = Free(B)
    d = Painted.load("manta")
    v = d["v"].astype(float)
    a = np.linspace(0, 7, 57)          # the pale band's height along the wing, from the places that look up
    ridge = Q([v[np.abs(np.abs(v[:, 0]) - u) < .30][:, 1].max() if u > 1.2 else 0 for u in a])
    top = np.interp(np.abs(v[:, 0]), a[a > 1.2], ridge[a > 1.2])
    S = Painted().adopt(d, [bind(p, t) for p, t in zip(v, top)], d["glow"])
    for n in SILKS:
        for k in "lr":
            silk(S, sk, n, k)
    return sk, S, clips(sk, bend), {}


def silk(S, sk, n, k):
    """A ribbon: a flat lens of four planes that narrows to a point."""
    nm = ["%s_%s_%d" % (n, k, i + 1) for i in range(5)]
    s = 1 if k == "l" else -1
    end = SILKS[n][5]
    N = Q([sk.J[b] for b in nm] + [P(s * end[0], (end[1] + end[2]) / 2, end[3])])
    t = np.linspace(0, 5, 19)
    pts = [Q([xf.pchip(np.arange(6), N[:, a], Q([u]))[0] for a in range(3)]) for u in t]
    W = []
    for u in t:
        i = min(int(round(u)), 5)
        if i in (0, 5):
            W.append({nm[0 if i == 0 else 4]: 1.0})
        else:
            q = float(np.clip(u - i + .5, 0, 1))
            W.append(wmix({nm[i - 1]: 1.0}, {nm[i]: 1.0}, q))
    wd = [xf.pchip([0, 1, 2.5, 4, 5], [.030, .036, .032, .027, .002], Q([u]))[0] * H for u in t]
    i = S.pole(pts, [(a, a * .92) for a in wd], [mix(SILK, SILK1, u / 5) * (1 + .04 * (-1) ** j) for j, u in enumerate(t)], 4, W, up=(0, 1, 0), phase=0)
    return i


def clips(sk, bend):
    A = 2 * math.pi * .8 / 6.0                                                          # 0.8 s before and after the top of the stroke the wings stand as they are modelled
    c0, s0 = math.cos(A), math.sin(A)

    def wave(p, C_=None):
        """One slow stroke in six seconds: the shoulder leads, the wave runs out to the tips; the sail streams back as the wings come down."""
        a = 2 * np.pi * np.asarray(p, float)
        w = (np.cos(a) - c0) / (1 + c0)                                                 # .2 at the top, 0 at the two moments of the sheet, -1 at the bottom
        v = np.sin(a) * (np.cos(a) - c0)                                                # 0 at the two moments as well
        o = {"root.y": .55 * v - .10 * w, "body.pitch": -2.2 * v, "chest.pitch": 2.0 * w, "neck.pitch": -2.5 * v, "head.pitch": 2.5 * v - 2 * w, "head.yaw": 4 * v, "neck.yaw": 3 * v, "tail_1.pitch": 6 * w, "tail_2.pitch": 8 * w + 6 * v}
        for k, s in (("l", 1), ("r", -1)):
            for i, (am, lag) in enumerate(((17, 3), (12, 7), (9, 10), (9, 13))):
                o["wing_%s_%d.roll" % (k, i + 1)] = s * (am * w - lag * v)
                o["wing_%s_%d.pitch" % (k, i + 1)] = -2.0 * v
                o["wing_%s_%d.yaw" % (k, i + 1)] = s * (11, 8, 5, 3)[i] * w      # and reaches forward
            for i in range(3):
                o["wing_%s_trail_%d.pitch" % (k, i + 1)] = -(13 + 3 * i) * w + (6 + 2 * i) * v
            o["fin_%s_1.pitch" % k] = -10 * w + 6 * v
            o["fin_%s_1.roll" % k] = s * 6 * v
            o["fin_%s_2.pitch" % k] = 3 * w - 2 * v
        for m, e in bend.items():
            i = int(m[-1])
            f = np.sin(a) / s0
            for j, x in enumerate(("yaw", "pitch", "roll")):
                o[m + "." + x] = (e["a"][j] + e["b"][j]) / 2 + (e["b"][j] - e["a"][j]) / 2 * f
            d = (-1) ** i
            o[m + ".pitch"] = o[m + ".pitch"] + d * (3 + 1.2 * i) * w + (1 + .7 * i) * (1 if m[0] == "r" else -1) * v
            o[m + ".yaw"] = o[m + ".yaw"] + (1 + .5 * i) * v * (1 if "_l_" in m else .6)
        return o
    C = {"glide": sk.clip(6.0, True, wave)}

    def turn(p, C_):
        z = wave(np.zeros(1))
        o = {k: np.full(len(p), float(np.atleast_1d(v)[0])) for k, v in z.items()}
        e = lambda lag=0.0: xf.sm(.02 + lag, .34 + lag, p) * xf.sm(.98, .62 + lag * .5, p)
        b = e()
        add = lambda k, v: o.__setitem__(k, o.get(k, 0) + v)
        for k, v in (("body.roll", -34 * b), ("body.yaw", 14 * b), ("body.pitch", -5 * b), ("neck.yaw", 16 * e(-.02)), ("head.yaw", 16 * e(-.02)), ("neck.roll", 14 * b), ("tail_1.yaw", 9 * e(.06)), ("tail_2.yaw", 10 * e(.10)), ("root.y", .25 * b)):
            add(k, v)                                                                   # leans into a turn to its left
        for i in range(4):
            add("wing_l_%d.roll" % (i + 1), -5 * e(.03 * i))
            add("wing_r_%d.roll" % (i + 1), -(4 + 2 * i) * e(.03 * i))
        for i in range(3):
            for k in "lr":
                add("wing_%s_trail_%d.pitch" % (k, i + 1), 16 * e(.04 * i))
        for m in bend:
            i = int(m[-1]) - 1
            add(m + ".yaw", 8 * e(.06 + .04 * i))
            add(m + ".pitch", 3 * np.sin(2 * np.pi * (p - .08 * i)) * np.sin(np.pi * p) ** 2)
        return o
    C["turn"] = sk.clip(4.0, False, turn)
    return C


SPEC = dict(height=2.2, budget=3000, ao=.6, loops=["glide"], notes="origin in the body's middle; a rider lies or kneels between the horns, hips on `seat`; the ribbons hang as on the sheet's front view at 5.2 s of glide and trail as on its side view at 0.8 s; `turn` banks to its own left and returns to the first frame of glide (mirror the node for the right)")
