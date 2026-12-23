"""Snow Wisp: snow petals turning round a star. The open side looks along +Z."""
from .kit import *
from .kit import _face
SN, SHADE, ROSE, GOLD = lin("#F3F1F6"), lin("#C9CCE2"), lin("#EBDDE4"), lin("#F3E8D8")
STAR, HALO, HALO_D = lin("#FFFFFF"), lin("#CFE9FF"), lin("#93C6FB")


def petal(S, a, r0, r1, z0, z1, turn, wd, w, col, col2, seed):
    """From the back of the star outwards and forwards, sweeping round as it goes; cupped towards the light."""
    pts, out, n = [], [], 5
    for i in range(n):
        u = i / (n - 1)
        an = a + math.radians(turn) * u ** 1.3
        r = r0 + (r1 - r0) * math.sin(u * 1.9) / math.sin(1.9)
        z = z0 + (z1 - z0) * u ** 1.25
        d = np.array([math.cos(an), math.sin(an), 0])
        pts.append(d * r + [0, 0, z])
        out.append(xf.unit(d * (.5 + .5 * u) + [0, 0, -.75 + .5 * u]))
    ws = [wd * k for k in (.42, .90, 1.0, .58, 0)]
    cs = [mix(col2, col, .4), col, lt(col, .1), mix(col, col2, .25)]
    blade(S, pts, ws, np.array(out), cs, w, .16, cols2=[dk(c, .07) for c in cs], under=[mix(lin("#A9D6FF"), lin("#D9EEFF"), (seed * .37) % 1), lin("#CDE6FF"), mix(lin("#DDE4FF"), lin("#EAF3FF"), (seed * .61) % 1), lin("#EBE6FA")], glow=.92)


def build():
    P7 = [2 * math.pi * i / 7 + .2 for i in range(7)]
    P5 = [2 * math.pi * i / 5 + .6 for i in range(5)]
    B = [("root", None, (0, 0, 0)), ("core", "root", (0, 0, 0)), ("whorl", "root", (0, 0, 0)), ("whorl_in", "root", (0, 0, 0)), ("orbit", "root", (0, 0, 0))]
    B += [("petal_%d" % (i + 1), "whorl", (.06 * math.cos(a), .06 * math.sin(a), -.09)) for i, a in enumerate(P7)]
    B += [("petal_in_%d" % (i + 1), "whorl_in", (.05 * math.cos(a), .05 * math.sin(a), -.07)) for i, a in enumerate(P5)]
    SH = [(.27, .13, .05, .075), (-.10, .285, .09, .055), (-.29, -.05, .03, .070), (.06, -.31, -.02, .080), (.23, -.19, .12, .050), (-.21, .20, -.12, .045)]
    B += [("shard_%d" % (i + 1), "orbit", s[:3]) for i, s in enumerate(SH)]
    sk = Free(B)
    S = Sculpt()
    rg = rnd(12)
    # the star: a faceted ball with a four-pointed flare standing out of it
    S.blob(np.zeros(3), np.array([.088, .088, .088]), HALO, 8, 5, {"core": 1.0}, smooth=False, em=.97)
    S.f = [(q, [mix(HALO_D, HALO, float(rg.uniform(.1, 1)))] * len(q), e, g) for q, _, e, g in S.f]
    for d in ((1, 0, 0), (0, 1, 0)):
        d = np.array(d, float)
        e = np.cross(d, [0, 0, 1.0])
        v = [d * .125, e * .026 + [0, 0, .080], -d * .125, -e * .026 + [0, 0, .080], np.array([0, 0, .118]), np.array([0, 0, -.118])]
        i = S.add_v(v, {"core": 1.0})
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            _face(S, i, v, [((a, b, 4), STAR)], (v[a] + v[b]) / 2 + [0, 0, .1], 1.0)
    for i, a in enumerate(P7):
        c = (SN, ROSE, SN, GOLD, SN, lt(SHADE, .4), SN)[i]
        petal(S, a, .055, .262 + .035 * (i % 2), -.105, .045 + .055 * (i % 3), 74, .205, {"petal_%d" % (i + 1): 1.0}, c, SHADE, i)
    for i, a in enumerate(P5):
        petal(S, a, .045, .150, -.075, .105, 70, .150, {"petal_in_%d" % (i + 1): 1.0}, (SN, SN, ROSE, SN, GOLD)[i], HALO, i)
    for i, (x, y, z, l) in enumerate(SH):
        c = np.array([x, y, z])
        d = xf.unit(np.array([-y, x, .03]) * (1 if i % 2 else .5) + c * .8)
        o = xf.unit(np.cross(d, [0.2, .1, 1]))
        v = [c - d * l * .5, c + o * l * .22, c + d * l * .5, c - o * l * .22, c + np.cross(d, o) * l * .12, c - np.cross(d, o) * l * .12]
        k = S.add_v(v, {"shard_%d" % (i + 1): 1.0})
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            for t in (4, 5):
                m = (v[a] + v[b] + v[t]) / 3 - c
                _face(S, k, v, [((a, b, t), mix(SN, HALO, .2 if t == 4 else .9))], m, .85)
    C = {}

    def flex(o, name, n, r, a):
        """Opens (+) or closes petals: each turns about the tangent of its place on the ring."""
        A = P7 if n == 7 else P5
        for i in range(n):
            o["%s_%d.pitch" % (name, i + 1)] = r[i] * math.sin(A[i]) * -a
            o["%s_%d.yaw" % (name, i + 1)] = r[i] * math.cos(A[i]) * a
        return o

    def drift(p, C_):
        o = {"root.y": .035 * C_(.0) + .008 * C_(.3, 2), "root.x": .012 * C_(.25), "root.yaw": 7 * C_(.4), "root.pitch": 5 * C_(.15), "root.roll": 4 * C_(.6), "whorl.roll": 9 * C_(.2), "whorl_in.roll": -12 * C_(.27), "core.roll": 360 * p, "core.s": 1 + .05 * C_(.1, 2) + .02 * C_(.4, 3), "orbit.roll": -360 * p, "orbit.yaw": 9 * C_(.3)}
        flex(o, "petal", 7, [5 * C_(.1 + i * .143) + 2 * C_(.3, 2) for i in range(7)], 1)
        flex(o, "petal_in", 5, [5 * C_(.45 + i * .2) for i in range(5)], 1)
        for i in range(6):
            o["shard_%d.yaw" % (i + 1)] = 360 * p * (1 if i % 2 else -1)
            o["shard_%d.y" % (i + 1)] = .018 * C_(i * .17)
        return o
    C["drift"] = sk.clip(6.0, True, drift)
    r0 = drift(np.zeros(1), lambda ph, h=1: np.cos(-2 * np.pi * h * ph))
    r0 = {k: float(np.atleast_1d(v)[0]) for k, v in r0.items()}

    def opened(e, spin, burst):
        """e: 0 as drifting, 1 wide open, below 0 closed."""
        def f(p, C_):
            k = np.interp(p, *e)
            k = smooth(k, False, 4)
            o = {n: np.full(len(p), v) for n, v in r0.items()}
            a = {}
            flex(a, "petal", 7, [np.interp(np.clip(p - .02 * i, 0, 1), *e) * (46 + 6 * (i % 3)) for i in range(7)], 1)
            flex(a, "petal_in", 5, [np.interp(np.clip(p - .03 * i, 0, 1), *e) * 58 for i in range(5)], 1)
            for n, v in a.items():
                o[n] = o[n] + smooth(v, False, 3)
            for i in range(6):
                q = np.array(SH[i][:3])
                for j, ax in enumerate("xyz"):
                    n = "shard_%d.%s" % (i + 1, ax)
                    o[n] = o.get(n, 0) + q[j] * burst(p)
            o["whorl.roll"] = o["whorl.roll"] + spin * xf.sm(0, 1, p)
            o["whorl_in.roll"] = o["whorl_in.roll"] - spin * .7 * xf.sm(0, 1, p)
            o["orbit.roll"] = o["orbit.roll"] - spin * 1.4 * xf.sm(0, 1, p)
            return o, k
        return f

    def op(p, C_):
        o, k = opened(([0, .16, .58, .75, 1], [0, -.35, 1.12, .96, 1.0]), 70, lambda p: .55 * xf.sm(.15, .7, p))(p, C_)
        o["core.s"] = o["core.s"] + np.interp(p, [0, .16, .5, 1], [0, -.18, .62, .45])
        o["core.roll"] = 180 * xf.sm(0, .9, p)
        return o
    C["open"] = sk.clip(1.8, False, op)

    def fade(p, C_):
        o, k = opened(([0, .2, .7, 1], [0, .25, -.55, -.75]), 210, lambda p: -.1 * xf.sm(0, .3, p) + 1.3 * xf.sm(.35, 1, p))(p, C_)
        o["core.s"] = o["core.s"] * np.interp(p, [0, .25, .8, 1], [1, 1.35, .25, .01])
        o["root.y"] = o["root.y"] + .22 * xf.sm(.1, 1, p)
        s = np.interp(p, [0, .3, .85, 1], [1, 1, .10, .01])
        o["whorl.s"], o["whorl_in.s"] = s, s
        for i in range(6):
            o["shard_%d.s" % (i + 1)] = np.interp(p, [0, .5, .98, 1], [1, 1, .05, .01])
        return o
    C["fade"] = sk.clip(1.6, False, fade)
    return sk, S, C, {}


SPEC = dict(height=.6, budget=600, ao=.10, loops=["drift"], notes="origin at the light; `open` ends wide open and holds there; `fade` starts from drift and ends scaled to 0.01")
