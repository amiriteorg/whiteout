"""What a cache can hold and what the puzzles are made of. About life size, each lying or standing the way it would be found."""
from craft import *

GEN = "tools/art/places/relics.py"
LEATHER, LEATHER_D, LEATHER_L = lin("#6E4334"), lin("#4C2F28"), lin("#96644A")
IVORY = lin("#EADFC9")
OAK, OAK_D, OAK_L = lin("#7A4331"), lin("#54302A"), lin("#A0644A")
SILVER, SILVER_D = lin("#AEB8C4"), lin("#69737F")
DARK = lin("#2B2830")


def lay(m, M, t=(0, 0, 0), start=0):
    """Turn what has been made since `start` and set it down: lowest point on the ground."""
    v = np.array(m.v[start:]) @ M.T
    v += np.asarray(t, float) - [0, v[:, 1].min(), 0]
    for i, q in enumerate(v):
        m.v[start + i] = q


def torus(m, c, R, r, n, k, M=E, col=BRASS, a0=0.0, a1=2 * PI, flat=1.0, shine=.2, wave=None, em=0.0):
    """Ring in local x, y."""
    c = np.asarray(c, float)
    full = abs(a1 - a0 - 2 * PI) < 1e-6
    rows = []
    for i in range(n if full else n + 1):
        a = a0 + (a1 - a0) * i / n
        q = wave(a) if wave else 1.0
        d = np.array([math.cos(a), math.sin(a), 0])
        rows.append(m.add_v([c + M @ (d * R + (d * math.cos(b) + np.array([0, 0, flat]) * math.sin(b)) * r * q) for b in PI / k + np.arange(k) * 2 * PI / k]))
    for i in range(n):
        s, e = rows[i], rows[(i + 1) % len(rows)]
        for j in range(k):
            w = (j + 1) % k
            b, a = PI / k + (j + .5) * 2 * PI / k, a0 + (a1 - a0) * (i + .5) / n
            f = 1 + shine * (math.cos(b - .9) * .6 + math.cos(2 * a - 1.2) * .5)
            m.add_f([s + j, e + j, e + w, s + w], np.clip(np.asarray(col) * f, 0, 1), 0, em)
    return rows


def rag(m, pts, w0, w1, n, col=RUST):
    """A strip of cloth along points; n: the way its flat side faces."""
    pts = [np.asarray(p, float) for p in pts]
    n = unit(n)
    q = []
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        s = unit(np.cross(n, d)) * (w0 + (w1 - w0) * i / (len(pts) - 1)) / 2
        q.append((p - s, p + s))
    for i in range(len(q) - 1):
        c = m.tone(col, .12)
        m.two([q[i][0], q[i][1], q[i + 1][1], q[i + 1][0]], c)
    a, b = q[-1]
    d = unit(pts[-1] - pts[-2]) * w1
    m.two([a, b, b + d * .9, (a + b) / 2 + d * .15, a + d * .6][:3], m.tone(col, .1))
    m.two([a, (a + b) / 2, a + d * .7], m.tone(col, .1))


# ---- relics ----------------------------------------------------------
def owl_feather(p):
    """A snowy owl's flight feather, barred, with the thread somebody tied to it. Curls off the ground at both ends."""
    m = p.m
    L, n = .36, 15
    at = lambda t: np.array([.020 * math.sin(t * 2.6), .012 + .055 * (t - .42) ** 2 * 4 * (1 if t > .42 else .55), (.5 - t) * L])
    wl = lambda t: .031 * min(1, (t - .20) * 7) * (1 - max(0, t - .62) ** 2 * 5.6)
    wr = lambda t: .047 * min(1, (t - .17) * 6) * (1 - max(0, t - .58) ** 2 * 4.9)
    bar, white, warm = lin("#6E5F5C"), lin("#EFEAE0"), lin("#D9C9B2")
    ts = [.20 + .80 * (i / n) ** .96 for i in range(n + 1)]
    for s, w in ((-1, wl), (1, wr)):
        for i in range(n):
            t0, t1 = ts[i], ts[i + 1]
            dark = i % 3 == 2
            split = (s > 0 and i in (6, 10)) or (s < 0 and i in (8,))
            a0, a1 = at(t0), at(t1)
            sweep = np.array([0, 0, -.018])
            f = lambda a, k, t, dz=0.0: a + np.array([s * w(t) * k, .013 * k * k * (1 if s > 0 else .8), 0]) + sweep * k + [0, 0, dz]
            for k0, k1 in ((0, .5), (.5, 1.0)):
                e1 = .011 if split else 0
                c = mix(white, warm, .5 * (1 - k1) + m.r.uniform(0, .2)) if not dark else mix(bar, warm, .10 + .25 * (1 - k1))
                q = [f(a0, k0, t0), f(a0, k1, t0), f(a1, k1, t1, e1 * k1), f(a1, k0, t1, e1 * k0)]
                q = [x for j, x in enumerate(q) if j == 0 or np.linalg.norm(x - q[j - 1]) > 1e-6]
                if len(q) > 2:
                    m.two(q, c, c * .80)
    sh = [at(t) + [0, .003, 0] for t in (0, .1, .2, .4, .6, .8, .97)]
    m.pole(sh, [.0032, .0042, .0040, .0032, .0025, .0016, .0008], [lin("#C9A77A"), lin("#D8BE94"), IVORY, IVORY, IVORY, IVORY, IVORY], 4, cap0=True)
    for i in range(11):       # down at the foot of the vane
        s = 1 if i % 2 else -1
        a = at(.17 + .012 * i / 2)
        b = a + [s * m.r.uniform(.018, .034), m.r.uniform(.006, .022), m.r.uniform(-.012, .012)]
        m.two([a, a + [0, 0, -.007], b], lin("#F4F0E8"))
    k = at(.105)
    for i in range(4):
        m.lathe([(.0066, -.0026), (.0075, 0), (.0066, .0026)], 5, frame([0, 0, 1]) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), k + [0, 0, .006 * (i - 1.5)], m.tone(RUST), cap0=False, cap1=False)
    m.cord([k, k + [.012, .0, .016], k + [.030, -.012, .022], k + [.044, -.014, .012]], .0018, RUST, lin("#8A5A3E"), 3)
    m.lathe([(.002, -.007), (.0062, -.003), (.0062, .003), (.002, .007)], 6, rot("z", 90), k + [.050, -.013, .010], lin("#7FB7BE"), .3)
    lay(m, E)


def ember_heart(p):
    """A coal in the shape of a heart that never went out. An iron cradle keeps it off the skin."""
    m = p.m
    hot, core, crust = lin("#FFC261"), lin("#F0813A"), (lin("#3A3234"), lin("#4A3C3A"), lin("#322C31"), lin("#57443E"))
    n, C = 10, np.array([0, .088, 0])

    def heart(a):
        x, y = math.sin(a) ** 3 * 16, 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        return np.array([x, y + 1.6]) * .0044
    lat = [(.36, .050), (.74, .036), (.98, .012), (.98, -.012), (.74, -.036), (.34, -.050)]

    def at(k, j, g=1.0):
        q = heart(2 * PI * (j + (.5 if False else 0)) / n + .001) * lat[k][0]
        return C + np.array([q[0], q[1] + (1 - lat[k][0]) * .010, lat[k][1]]) * g
    R = [[at(k, j) for j in range(n)] for k in range(6)]
    for k in range(5):
        for j in range(n):
            q = [R[k][j], R[k][(j + 1) % n], R[k + 1][(j + 1) % n], R[k + 1][j]]
            o = np.mean(q, 0)
            m.face(q, [core, hot, core, hot], .97, n=o - C)
            if (k, j) in ((1, 4), (3, 7), (0, 5)):       # crust gone: straight into the fire
                continue
            u = unit(np.cross(q[2] - q[0], q[3] - q[1]))
            u = u if u @ (o - C) > 0 else -u
            s = m.r.uniform(.78, .88)
            h = m.r.uniform(.006, .011)
            t = [o + (x - o) * s * m.r.uniform(.92, 1.05) + u * h for x in q]
            b = [o + (x - o) * (s + .10) for x in q]
            c = m.tone(crust, .10)
            m.face(t, c, n=u)
            for i in range(4):
                w = (i + 1) % 4
                m.face([b[i], b[w], t[w], t[i]], [mix(c, core, .75), mix(c, core, .75), c, c], [.6, .6, 0, 0], n=(b[i] + b[w]) / 2 - o)
    for k in (0, 5):
        o = np.mean(R[k], 0) + [0, 0, .004 if k == 0 else -.004]
        for j in range(n):
            m.face([R[k][j], R[k][(j + 1) % n], o], [core, core, hot], .97, n=[0, 0, 1 if k == 0 else -1])
        z = np.array([0, 0, 1 if k == 0 else -1])
        t = [o + (R[k][j] - o) * .80 + z * .010 for j in range(n)]
        b = [o + (R[k][j] - o) * .92 + z * .002 for j in range(n)]
        c = m.tone(crust, .1)
        m.face(t, c * 1.1, n=z)
        for j in range(n):
            w = (j + 1) % n
            m.face([b[j], b[w], t[w], t[j]], c, n=(b[j] + b[w]) / 2 - o)
    # cradle: two hoops, a foot ring and a loop to carry it by
    for a, s in ((0, 1.0), (90, .86)):
        M = rot("y", a)
        q = [C + M @ np.array([x * (1.0 if a == 0 else .92) * s, y, .0]) for x, y in ((0, .085), (.052, .080), (.083, .042), (.078, -.012), (.040, -.062), (0, -.083), (-.040, -.062), (-.078, -.012), (-.083, .042), (-.052, .080), (0, .085))]
        m.pole(q, .0052, IRON, 4, cap=False)
    m.lathe([(.041, 0), (.040, .012)], 8, col=IRON, shine=.3)
    torus(m, C + [0, .104, 0], .017, .0045, 8, 4, rot("y", 35), IRON_L)
    p.points["Flame"] = C


def rime_ring(p):
    """An arm ring of twisted silver. The cold grows out of the place where its ends don't meet."""
    m = p.m
    R, k = .072, 16
    tl = rot("x", 90)
    c = np.array([0, .016, 0])
    for ph in (0, PI):       # two strands wound round each other
        q = []
        for i in range(k + 1):
            a = -.5 * PI + .34 + (2 * PI - .68) * i / k
            w = a * 7 + ph
            d = np.array([math.cos(a), 0, math.sin(a)])
            q.append(c + d * (R + .0062 * math.cos(w)) + UP * .0062 * math.sin(w))
        m.pole(q, .0078, [SILVER if i % 2 else SILVER_D for i in range(k + 1)], 4, cap0=True, shade=.25)
    for s in (-1, 1):       # beast heads biting the ice
        a = -.5 * PI + s * .30
        d, t = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)]) * -s
        o = c + d * R
        m.hull([o + d * x + UP * y + t * z for x, y, z in ((-.012, -.011, -.012), (.012, -.011, -.012), (-.013, .012, -.012), (.013, .012, -.012), (-.008, .009, .016), (.008, .009, .016), (-.007, -.010, .018), (.007, -.010, .018), (0, .017, -.004))], lambda n, _: SILVER * (1 + .2 * n[1]))
        for e in (-1, 1):
            m.hull([o + d * e * x + UP * y + t * z for x, y, z in ((.009, .008, -.002), (.0125, .006, -.002), (.0105, .012, .002), (.010, .007, .004))], RUNE, .9)
        torus(m, o - t * .018, .0125, .0036, 8, 4, frame(t), BRASS)
    o = c + np.array([0, 0, -R])
    for a, b, w in (((0, -.010, 0), (.004, .098, -.018), .0150), ((.012, -.008, .002), (.046, .062, -.012), .0110), ((-.012, -.008, .002), (-.040, .072, .006), .0115), ((.004, -.006, -.010), (.016, .044, -.052), .0100),
                    ((-.006, -.006, -.010), (-.030, .034, -.044), .0085), ((.002, -.004, .010), (.012, .040, .034), .0080), ((-.010, -.006, .006), (-.018, .028, .032), .0070), ((.020, -.006, -.004), (.062, .022, -.022), .0075), ((-.020, -.006, -.004), (-.062, .026, -.018), .0075)):
        m.crystal(o + a, o + b, w, 5, em=.18)
    m.drift((0, 0, -R - .004), .044, .030, .020, n=9, y0=-.001)
    for i in range(7):       # rime along the inner edge
        a = -.5 * PI + (.6 + i * .22) * (1 if i % 2 else -1)
        d = np.array([math.cos(a), 0, math.sin(a)])
        q = c + d * R + UP * .010
        m.crystal(q, q + UP * m.r.uniform(.010, .022) + d * m.r.uniform(-.006, .008), .0034, 4, em=.15)


def wolf_tooth(p):
    """A canine as long as a hand, capped in silver and worn on a cord by several people in turn."""
    m = p.m
    pts = [np.array(q, float) for q in ((0, 0, 0), (.003, .020, 0), (.004, .044, 0), (.000, .070, 0), (-.010, .096, 0), (-.026, .119, 0), (-.045, .134, 0))]
    rad = [.0205, .0212, .0190, .0155, .0112, .0064, .0010]
    cols = [lin("#A8865C"), lin("#C4A67A"), lin("#DCC7A2"), lin("#EADCC2"), lin("#F2E9D6"), lin("#F5EFE2"), lin("#F7F3EA")]
    m.pole(pts, rad, cols, 8, cap0=True, shade=.13)
    m.strokes([[(-.004, .030), (.000, .052), (-.003, .066), (.001, .082)]], .0013, lin("#8A6A48"), t=(0, 0, .0205))
    I = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    m.lathe([(.0225, -.016), (.0245, -.013), (.0238, .002), (.0262, .005), (.0250, .010)], 10, I, (0, 0, 0), SILVER, .35)
    m.lathe([(.0246, -.010, lin("#4A5560")), (.0246, -.002)], 10, I, (0, .0006, 0), lin("#4A5560"), .1, cap0=False, cap1=False, scale=(1.01, 1.01))
    for i in range(5):       # small signs round the cap
        M = rot("y", i * 72 + 18)
        m.strokes([[(0, -.0095), (0, .0005)], [(-.003, -.003), (0, -.006)], [(.003, -.003), (0, -.006)]], .0011, SILVER, M, M @ np.array([0, 0, .0250]))
    torus(m, (0, -.022, 0), .0075, .0024, 8, 4, rot("y", 30), SILVER)
    for y, r in ((.013, .0225), (.018, .0225), (.023, .0220)):
        torus(m, (.002, y, 0), r, .0030, 9, 4, rot("x", 90), m.tone(RUST), shine=.15)
    start = len(m.v)
    lay(m, rot("y", 24) @ rot("z", 80) @ rot("y", 35), (0, 0, 0))
    o = np.mean(np.array(m.v)[:8], 0)
    rag(m, [o + [-.004, .012, .014], o + [-.012, .002, .034], o + [-.026, -.012, .046], o + [-.040, -.016, .050]], .012, .014, UP)
    e = np.array(m.v)
    ring_c = e[np.argmax(e[:, 0])] * [1, 0, 1] + [0, .006, 0]
    q = [ring_c + np.array(v) for v in ((-.004, .006, .0), (.022, .004, -.012), (.040, 0, -.040), (.030, -.001, -.075), (-.010, -.001, -.092), (-.055, 0, -.084), (-.078, .000, -.058), (-.070, .001, -.036), (-.040, .000, -.040), (-.018, .000, -.030), (-.002, .004, -.006))]
    q = [np.array([x, max(y, .0032), z]) for x, y, z in q]
    m.cord(q, .0030, LEATHER, LEATHER_D, 4)
    for i, c in ((3, lin("#6FA9B4")), (4, BONE), (6, BRASS)):
        d = unit(q[i + 1] - q[i])
        m.lathe([(.004, -.007), (.0085, -.003), (.0085, .003), (.004, .007)], 6, frame(d) @ rot("x", 90), (q[i] + q[i + 1]) / 2 + [0, .005, 0], c, .3)


def moth_lantern(p):
    """Somebody made a lamp for a moth: glass for its body, iron for its wings. The light is not a flame."""
    m = p.m
    pale, mid = lin("#F3F7DC"), lin("#BFE3D8")
    C = np.array([0, .150, 0])
    iron = lin("#4A4650")
    m.lathe([(.056, 0), (.060, .010), (.042, .022), (.018, .032), (.016, .050), (.034, .060)], 8, col=iron, shine=.3)
    m.lathe([(.030, -.090, mid), (.048, -.055, mid), (.054, -.010, pale), (.044, .035, pale), (.026, .060, mid)], 8, t=C, em=.96, shine=.05, cap0=False, cap1=False)
    for y, r in ((-.055, .050), (-.010, .0565), (.035, .046)):      # the segments of the abdomen
        m.lathe([(r, -.0035), (r + .003, 0), (r, .0035)], 8, t=C + [0, y, 0], col=iron, shine=.3, cap0=False, cap1=False)
    m.lathe([(.030, .055), (.036, .066), (.026, .088), (.008, .098)], 8, t=C, col=iron, shine=.3)
    for s in (-1, 1):       # eyes, then feathered antennae that hold the ring
        m.lathe([(.0095, -.004), (.0105, .001), (.004, .007)], 6, rot("y", s * 38) @ rot("x", 90), C + [s * .019, .075, .023], RUNE, .1, em=.9)
        q = [C + [s * x, y, z] for x, y, z in ((.012, .092, .006), (.034, .128, .010), (.040, .165, .006), (.018, .192, 0), (0, .196, 0))]
        m.pole(q, [.0040, .0036, .0032, .0030, .0030], iron, 4)
        for i in (1, 2):
            for k in range(3):
                a = q[i] + (q[i + 1] - q[i]) * k / 3
                m.two([a, a + [0, .006, 0], a + [s * (.021 - .003 * k), .011, .004]], IRON_L)
    torus(m, C + [0, .210, 0], .015, .0035, 8, 4, E, BRASS)
    # wings: iron frames with painted panes that let a little light through
    up = [(.022, .035), (.070, .098), (.118, .122), (.152, .112), (.150, .066), (.120, .022), (.070, .000), (.024, .002)]
    lo = [(.024, -.004), (.074, -.008), (.110, -.030), (.112, -.070), (.090, -.098), (.056, -.084), (.026, -.040)]
    for s in (-1, 1):
        for w, sweep, eye, er in ((up, 26, (.108, .078), .0165), (lo, 16, (.080, -.055), .0125)):
            M = rot("y", -s * sweep)
            poly = [(s * x, y) for x, y in w]
            m.cut(poly, -.004, .004, iron, M, C, .0018, IRON_L)
            inner = inset(np.array(poly if area(poly) > 0 else poly[::-1]), .0085)
            ctr = np.mean(inner, 0)
            for f in (1, -1):
                for i in range(len(inner)):
                    a, b = inner[i], inner[(i + 1) % len(inner)]
                    put = lambda q: C + M @ np.array([q[0], q[1], f * .0056])
                    c = [lin("#C99A5E"), lin("#A8472E"), lin("#D9BE8C")][i % 3]
                    m.face([put(a), put(b), put(ctr)], [c, c, mix(c, pale, .75)], [.12, .12, .55], n=M @ np.array([0, 0, f]))
                T = C + M @ np.array([s * eye[0], eye[1], f * .0068])
                F = M if f > 0 else M @ rot("y", 180)
                for r, c, e in ((er, iron, 0), (er * .72, pale, .9), (er * .34, iron, 0)):
                    T = T + F @ np.array([0, 0, .0012])
                    m.face([T + F @ np.array([x, y, 0]) for x, y in ngon(7, r)], c, e, n=F[:, 2])
    p.points["Flame"] = C


def railway_spike(p):
    """Pulled out of the line by hand, which can't be done. Bent, rusted, wound with signal wire."""
    m = p.m
    rust = (lin("#7C4B38"), lin("#8F5A40"), lin("#623D33"), lin("#A06A48"))
    st = [(0, .0105, 0), (.050, .0105, .001), (.095, .0105, .006), (.130, .0100, .015), (.150, .0060, .022), (.163, .0012, .028)]
    k = .62
    R = [[np.array([z_, x, -y]) for x, z_ in ()] for *_, in ()]
    prev = None
    for i, (y, r, b) in enumerate(st):
        w = .0105 if i < 5 else .0095
        q = [np.array([b + x * r, -y, z * w]) for x, z in ((1, -k), (1, k), (k, 1), (-k, 1), (-1, k), (-1, -k), (-k, -1), (k, -1))]
        if prev is not None:
            for j in range(8):
                n = (j + 1) % 8
                c = mix(m.tone(rust, .10), EDGE, .30 if j % 2 else 0) * (1.0 if i < 5 else 1.35)
                o = (q[j] + q[n]) / 2 - [b, -y, 0]
                m.face([prev[j], prev[n], q[n], q[j]], c, n=o)
        prev = q
    m.face(prev, IRON_L, n=[0, -1, 0])
    m.hull([(x * .021 + .004, y, z * .019) for x in (-.8, 1) for z in (-1, 1) for y in (-.004, .008)] + [(x * .013 + .004, .016, z * .012) for x in (-1, 1) for z in (-1, 1)], lambda n, _: mix(m.tone(rust, .1), EDGE, .3 if n[1] > .9 else .0))
    m.hull([(.024, .004, -.014), (.024, .004, .014), (.034, -.006, 0), (.024, -.004, -.012), (.024, -.004, .012)], lambda n, _: m.tone(rust, .1))
    copper = lin("#C07B4C")
    turns = [np.array([.0012 * i / 8 + (.0145) * math.cos(a), -.034 - .0052 * a / PI, .0145 * math.sin(a)]) for i, a in enumerate(np.linspace(0, 6 * PI, 25))]
    m.pole(turns, .0024, [copper if i % 2 else copper * .72 for i in range(25)], 3, cap0=True)
    lay(m, rot("y", 30) @ rot("z", 90) @ rot("y", 20))
    e = np.array(m.v[-3:]).mean(0)
    q = [e, e + [.004, -.004, .018], e + [.018, -.012, .032]]
    m.pole(q, .0022, copper, 3)
    M = rot("y", 18) @ rot("x", -90)
    o = np.array([q[-1][0], .0026, q[-1][2]]) + M @ np.array([.020, 0, 0])
    m.cut([(-.020, -.011), (.018, -.013), (.021, .010), (-.018, .012), (-.026, 0)], -.0016, .0016, lin("#B9BDC4"), M, o, .0008, SILVER)
    m.strokes([[(-.010, -.005), (-.010, .006)], [(-.002, -.005), (-.005, .001), (-.002, .006), (.002, .001), (-.002, -.005)], [(.007, .006), (.013, .006), (.009, -.006)]], .0021, DARK, M, o + [0, .0017, 0])


def stone_eye(p):
    """River stone with an eye cut into it, older than the hand that found it. It is looking the other way until you turn."""
    m = p.m
    r = m.r
    pts = []
    for i in range(34):
        z = 1 - 2 * (i + .5) / 34
        a = i * 2.39996
        q = math.sqrt(1 - z * z)
        d = np.array([q * math.cos(a), q * math.sin(a), z]) * [.073, .060, .052] * r.uniform(.94, 1.04)
        d[2] = min(d[2], .035)
        pts.append(d)
    pts += [np.array([x, y, .035]) for x, y in ngon(9, .044, .2, 1.05, .72)]
    base = lin("#6D6F80")
    m.hull(pts, lambda n, c: np.clip(m.tone((base, lin("#7D7C8A"), lin("#5C6074")), .08) * (1 + .16 * n[1]), 0, 1))
    al = lambda t, k: (t * .042, k * .023 * (1 - abs(t) ** 2.1))
    ts = np.linspace(-1, 1, 9)
    F = lambda q, z: np.array([q[0], q[1], .035 + z])
    # socket, then ball, iris and pupil, each a little further out
    rim = [al(t, 1) for t in ts] + [al(t, -1) for t in ts[::-1][1:-1]]
    m.face([F(q, .0008) for q in rim], lin("#2E3444"), n=[0, 0, 1])
    white = lin("#B9C6CC")
    c0 = np.array([0, 0, .035 + .0125])
    n = len(rim)
    b = [F(np.array(q) * .90, .0015) for q in rim]
    t_ = [F(np.array(q) * .52, .0095) for q in rim]
    for i in range(n):
        j = (i + 1) % n
        m.face([b[i], b[j], t_[j], t_[i]], [white * .62, white * .62, white, white], n=[0, 0, 1])
        m.face([t_[i], t_[j], c0], white, n=[0, 0, 1])
    for rad, z, c, e in ((.0185, .0132, ICE_DEEP, .25), (.0150, .0142, lin("#8FE6E8"), .85), (.0100, .0150, lin("#4FB4C4"), .7), (.0072, .0160, lin("#141B28"), 0)):
        q = [F((x, y), z) for x, y in ngon(9, rad)]
        if c is not None and rad == .0150:
            for i in range(9):
                m.face([q[i], q[(i + 1) % 9], F((0, 0), z)], [mix(c, ICE_DEEP, .45 * (i % 2)), c, c], e, n=[0, 0, 1])
        else:
            m.face(q, c, e, n=[0, 0, 1])
        if rad == .0185:
            lo = [F((x, y), .006) for x, y in ngon(9, rad)]
            for i in range(9):
                m.face([lo[i], lo[(i + 1) % 9], q[(i + 1) % 9], q[i]], c * .7, n=q[i] - [0, 0, .035])
    m.face([F((x + .005, y + .006), .0166) for x, y in ngon(5, .0024)], lin("#F4FBFF"), .9, n=[0, 0, 1])
    # lids: heavy above, thin below
    for k, w, h in ((1, .010, .012), (-1, .007, .008)):
        rows = []
        for t in ts:
            q = np.array(al(t, k))
            o = unit(np.array([q[0] * .35, q[1] + k * .006]))
            rows.append([F(q - o * .003, .003), F(q, h), F(q + o * w * .55, h * .92), F(q + o * w * 1.25, -.002)])
        for i in range(8):
            for j in range(3):
                c = m.tone((base, lin("#8A8896")), .06) * (.75, 1.25, 1.0)[j]
                m.face([rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]], np.clip(c, 0, 1), n=[0, k * (-.8, .1, .8)[j], (.4, 1, .4)[j]])
    for a in (40, 65, 90, 115, 140):      # rays cut over the brow
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        q = [m.hit([*(d * k), .2], [0, 0, -1.0], .0012) for k in ([.056, .041], [.064, .048])]
        if all(x[0] is not None for x in q):
            u, w = unit(q[1][0] - q[0][0]), unit(q[0][1] + q[1][1])
            s = np.cross(w, u)
            for wd, c, e, up in ((.0030, lin("#2E3444"), 0, 0), (.0016, RUNE_D, .7, .0006)):
                m.face([q[0][0] - s * wd + w * up, q[0][0] + s * wd + w * up, q[1][0] + s * wd * .5 + w * up, q[1][0] - s * wd * .5 + w * up], c, e, n=w)
    lay(m, rot("x", -12))
    out = []
    for i in range(8):
        t = i * PI / 4
        h, _ = m.hit([-.010 + math.cos(t) * .034 * m.r.uniform(.8, 1.2), 1, -.022 + math.sin(t) * .017 * m.r.uniform(.8, 1.2)], [0, -1.0, 0])
        if h is not None:
            out.append(h)
    m.snowcap(out, .013, lip=.25)
    m.drift((-.044, 0, .030), .034, .022, .016, n=8, y0=-.001)
    m.drift((.046, 0, -.006), .030, .034, .019, n=8, y0=-.001)


def listeners_bell(p):
    """Bronze, small enough for a sleeve. Rings only when something hears it."""
    m = p.m
    br, ve, li = lin("#94713F"), lin("#5E8C80"), lin("#CFA763")
    n = 10
    m.lathe([(.060, 0, li), (.0625, .006, br), (.056, .014, br), (.047, .030, mix(br, ve, .25)), (.0415, .052, br), (.0385, .072, mix(br, ve, .45)), (.0345, .086, br), (.0245, .097, li), (.010, .102, br)], n, cap0=False, shine=.30)
    m.lathe([(.052, .001), (.044, .028), (.036, .070), (.022, .090), (0, .092)][::-1], n, col=lin("#4A3A2C"), cap0=False, cap1=False, shine=.1)
    m.lathe([(.060, 0), (.052, .001)], n, col=li, cap0=False, cap1=False)
    for y, r in ((.017, .0550), (.080, .0372)):
        m.lathe([(r, -.0022), (r + .0026, 0), (r, .0022)], n, t=(0, y, 0), col=li, cap0=False, cap1=False, shine=.3)
    for i in range(6):       # signs round the waist, still a little bright
        M = rot("y", i * 60 + 15)
        T = M @ np.array([0, .046, .0435])
        k = ("listener", "ear", "wave")[i % 3]
        s = .0115
        m.strokes([[(x * s, y * s) for x, y in ln] for ln in MARKS[k]], .0020, RUNE_D, M @ rot("x", -9), T, .45, deep=lin("#3A3026"), lift=.0012)
    m.pole([(0, .092, 0), (0, .020, 0)], .0030, IRON, 4)
    m.lathe([(.003, -.012), (.011, -.004), (.011, .004), (.004, .011)], 7, t=(0, .010, 0), col=IRON, shine=.3)
    # crown: two long ears bent together into a loop
    for s in (-1, 1):
        q = [np.array([s * x, y, 0]) for x, y in ((.004, .098), (.015, .106), (.022, .120), (.018, .136), (.006, .147), (-.001, .150))]
        m.pole(q, [.0062, .0070, .0066, .0056, .0042, .0026], [br, li, br, li, br, li], 6, shade=.22)
    q = [np.array(v) for v in ((-.004, .139, .006), (.006, .144, .006), (.019, .134, .009), (.034, .104, .020), (.049, .062, .034), (.0665, .018, .040), (.078, .004, .036), (.092, .003, .018))]
    for i in range(len(q) - 1):
        c = m.tone(LEATHER, .08)
        s = np.array([-.002, 0, .0058])
        m.two([q[i] - s, q[i] + s, q[i + 1] + s, q[i + 1] - s], c)
    torus(m, (.004, .141, 0), .0085, .0028, 7, 4, rot("y", 80), LEATHER_L)
    rag(m, [(-.020, .134, .004), (-.034, .112, .012), (-.046, .078, .020), (-.050, .052, .018)], .011, .016, (-.6, .2, 1))
    p.points["Clapper"] = (0, .092, 0)


# ---- tools -----------------------------------------------------------
def bone_key(p):
    """Cut from one long bone. The handle is a window with a small window in it."""
    m = p.m
    c = (BONE, lin("#D8C4A2"), lin("#EFE3CE"))
    T = .017
    hexa = np.array([(x * .043, y * .040) for x, y in ngon(6, 1.0, 0)]) + [0, .112]
    hole = np.array([(x * .0225, y * .021) for x, y in ngon(6, 1.0, 0)]) + [0, .112]
    b = .0045
    put = lambda q, z: np.array([q[0], q[1], z])
    ins = lambda P_, k: np.array([0, .112]) + (P_ - [0, .112]) * k
    for i in range(6):       # ring of the bow, chamfered both sides
        j = (i + 1) % 6
        k = m.tone(c, .06)
        for s in (1, -1):
            z0, z1 = s * (T / 2 - b), s * T / 2
            A, B_, C_, D = hexa, ins(hexa, .90), ins(hole, 1.20), hole
            m.face([put(B_[i], z1), put(B_[j], z1), put(C_[j], z1), put(C_[i], z1)], k, n=[0, 0, s])
            m.face([put(A[i], z0), put(A[j], z0), put(B_[j], z1), put(B_[i], z1)], mix(k, lin("#FFFFFF"), .35), n=put((A[i] + A[j]) / 2 - [0, .112], s * .03))
            m.face([put(D[i], z0), put(D[j], z0), put(C_[j], z1), put(C_[i], z1)], k * .75, n=put([0, .112] - (D[i] + D[j]) / 2, s * .02))
        m.face([put(hexa[i], -T / 2 + b), put(hexa[j], -T / 2 + b), put(hexa[j], T / 2 - b), put(hexa[i], T / 2 - b)], k * .88, n=put((hexa[i] + hexa[j]) / 2 - [0, .112], 0))
        m.face([put(hole[i], -T / 2 + b), put(hole[j], -T / 2 + b), put(hole[j], T / 2 - b), put(hole[i], T / 2 - b)], k * .6, n=put([0, .112] - (hole[i] + hole[j]) / 2, 0))
    m.cut([(-.0125, .1000), (.0125, .1240), (.0090, .1275), (-.0160, .1035)], -.004, .004, BONE_D, ch=.001)       # the bar across it, set askew
    m.cut([(-.010, .102), (.006, .100), (.010, .116), (-.006, .120)], -.0055, .0055, lin("#EFE3CE"), ch=.0015)
    m.timber((0, .078, 0), (0, .050, 0), .024, .019, c, up=[0, 0, 1], ch=.28)
    m.timber((0, .052, 0), (0, -.128, 0), .0175, .0165, c, up=[0, 0, 1], ch=.28)
    m.timber((0, -.040, 0), (0, -.047, 0), .0225, .0205, c, up=[0, 0, 1], ch=.25)
    m.cut([(.006, -.062), (.040, -.062), (.040, -.078), (.030, -.078), (.030, -.071), (.018, -.071), (.018, -.084), (.034, -.084), (.034, -.100), (.022, -.100), (.022, -.094), (.006, -.094)], -.0065, .0065, lin("#E3D2B4"), ch=.0022, edge=lin("#F6EEDF"), side=BONE_D)
    m.cut([(.006, -.106), (.028, -.106), (.028, -.120), (.006, -.120)], -.0060, .0060, lin("#DCC9A8"), ch=.0022, edge=lin("#F6EEDF"), side=BONE_D)
    for y, a in ((.020, 8), (.011, -5), (.002, 6), (-.007, -4)):
        m.box((0, y, 0), (.0235, .0098, .0215), m.tone(RUST, .10), rot("z", a), bevel=.003)
    m.strokes([[(0, -.018), (0, -.036)], [(-.004, -.024), (0, -.029)], [(.004, -.024), (0, -.029)]], .0016, lin("#8A6A48"), t=(0, 0, .0083))
    lay(m, rot("y", -38) @ rot("x", -90) @ rot("y", 4))
    o = np.array([0.0, .012, .004])
    rag(m, [o + [.008, .003, .004], o + [.020, .003, .020], o + [.034, -.006, .036], o + [.040, -.0105, .056]], .013, .017, UP)
    rag(m, [o + [.004, .004, .008], o + [.008, .002, .028], o + [.004, -.008, .046]], .011, .015, UP)


def disc_lock(p):
    """The Listeners' lock. Three rings turn on one pin; when their signs line up the shackle lets go."""
    m = p.m
    C = np.array([0, .150, 0])
    br, brd, brl = lin("#8E6A45"), lin("#755640"), lin("#AD8858")
    m.cut([(-.105, .040), (.105, .040), (.112, .075), (.112, .225), (.090, .250), (-.090, .250), (-.112, .225), (-.112, .075)], -.034, .028, lin("#55544F"), ch=.006, edge=lin("#76736A"), side=lin("#66625A"))
    m.cut([(-.070, .080), (.070, .080), (.070, .215), (-.070, .215)], 0, .006, brd, rot("y", 180), (0, 0, -.034), .004, brl, back=False)
    # the frame: heavy castings, each with its worn edge
    for s in (-1, 1):
        for poly, z in (([(.022, .002), (.092, .002), (.106, .016), (.082, .048), (.022, .044)], .046), ([(.096, .010), (.150, .064), (.150, .122), (.110, .122), (.110, .074), (.078, .046)], .050),
                        ([(.108, .178), (.150, .178), (.150, .232), (.112, .270), (.084, .246), (.108, .222)], .048), ([(.034, .238), (.080, .238), (.104, .262), (.092, .278), (.034, .278)], .052), ([(.146, .110), (.176, .118), (.176, .184), (.146, .192)], .036)):
            c = m.tone((br, brd, brl), .07)
            m.cut([(s * x, y) for x, y in poly], -z, z, c, ch=.0075, edge=mix(c, EDGE, .55), side=c * .82)
    # shackle: an arch of eight stones, but in bronze
    n = 8
    ang = [PI * i / n for i in range(n + 1)]
    f = lambda a, ra, z: np.array([ra * math.cos(a), .276 + ra * 1.12 * math.sin(a), z])
    for i in range(n):
        c = m.tone((br, brl), .08)
        a0, a1 = ang[i] + .012, ang[i + 1] - .012
        r0, r1, z = .047, .086, .0185
        k = .007
        for s in (1, -1):
            m.face([f(a0, r0 + k, s * z), f(a1, r0 + k, s * z), f(a1, r1 - k, s * z), f(a0, r1 - k, s * z)], c, n=[0, 0, s])
            m.face([f(a0, r1, s * (z - k)), f(a1, r1, s * (z - k)), f(a1, r1 - k, s * z), f(a0, r1 - k, s * z)], mix(c, EDGE, .6), n=f((a0 + a1) / 2, 1, s))
            if s > 0:
                m.face([f(a0, r0, s * (z - k)), f(a1, r0, s * (z - k)), f(a1, r0 + k, s * z), f(a0, r0 + k, s * z)], c * .7, n=[0, 0, s])
        m.face([f(a0, r1, z - k), f(a1, r1, z - k), f(a1, r1, k - z), f(a0, r1, k - z)], c, n=f((a0 + a1) / 2, 1, 0))
        m.face([f(a0, r0, z - k), f(a1, r0, z - k), f(a1, r0, k - z), f(a0, r0, k - z)], c * .6, n=[0, .276, 0] - f((a0 + a1) / 2, .1, 0))
    for x, z, a, b, th in ((-.070, 0, .036, .046, .020), (.074, 0, .030, .040, .015), (.161, 0, .017, .032, .015), (-.161, 0, .017, .032, .017), (-.014, 0, .030, .018, .013)):
        m.snow_on((x, 1, z), a, b, th, n=6)
    m.drift((-.085, 0, .046), .070, .042, .030, n=7, y0=-.001)
    m.drift((.110, 0, .034), .056, .042, .024, n=7, y0=-.001)

    def disc(name, r0, r1, z1, seg, col, signs, step):
        """One ring: segments with dark joints; those that carry a sign stand a little higher."""
        d = p.part(name, C)
        d.face([C + [x, y, z1 - .006] for x, y in ngon(seg, r1 - .002)], lin("#35281F"), n=[0, 0, 1])
        for i in range(seg):
            am = PI / 2 - i * 2 * PI / seg
            h = PI / seg
            g = .0022
            k = d.tone(col, .08)
            big = i % step == 0
            z = z1 + (.005 if big else 0)
            c = .0040
            q = lambda ra, sd, zz: C + np.array([ra * math.cos(am + sd * (h - g / ra)), ra * math.sin(am + sd * (h - g / ra)), zz])
            top = [q(r0 + g, 1, z), q(r1 - c, 1, z), q(r1 - c, -1, z), q(r0 + g, -1, z)]
            d.face(top, np.clip(k * (1.15 if big else .95), 0, 1), n=[0, 0, 1])
            low = [q(r1, 1, z - c), q(r1, -1, z - c)]
            d.face([low[0], low[1], top[2], top[1]], mix(k, lin("#F0D49A"), .5), n=q(r1, 0, 1) - C)
            d.face([q(r1, 1, .026), q(r1, -1, .026), low[1], low[0]], k * .7, n=q(r1, 0, 0) - C)
            if big:
                for sd in (1, -1):
                    d.face([q(r0 + g, sd, z), q(r1 - c, sd, z), q(r1 - c, sd, z1 - .005), q(r0 + g, sd, z1 - .005)], k * .55, n=np.cross([0, 0, sd], q(1, 0, 0) - C))
                rm = (r0 + r1) / 2
                s = (r1 - r0) * .40
                d.strokes([[(x * s, y * s) for x, y in ln] for ln in LOCK[signs[(i // step) % len(signs)]]], s * .24, lin("#33241A"), rot("z", math.degrees(am) - 90), C + [rm * math.cos(am), rm * math.sin(am), z], lift=.0008)
        return d
    disc("RingOuter", .070, .104, .050, 12, (BRASS, BRASS_L), ("tri", "peak", "hex", "bars"), 3)
    disc("RingMiddle", .040, .069, .057, 8, (lin("#A79A86"), lin("#C2B59F")), ("bars", "hex", "tri", "peak"), 2)
    d = disc("RingInner", .012, .039, .064, 6, (BRASS, BRASS_L), ("tri", "hex"), 3)
    d.lathe([(.0125, .060), (.0125, .068), (.006, .072)], 6, rot("x", 90), C, IRON, .3, cap0=False)


LOCK = {"tri": [[(-.62, -.5), (.62, -.5), (0, .62), (-.62, -.5)]], "peak": [[(-.8, -.4), (-.25, .4), (.15, -.1), (.45, .3), (.8, -.4)]], "hex": [[(math.cos(a) * .55, math.sin(a) * .55) for a in np.arange(7) * PI / 3]], "bars": [[(-.5, .35), (.5, .35)], [(-.5, -.35), (.5, -.35)]]}


def rune_tablet(p):
    """A Listener, drawn by one of them: the head is a ring because it is all ear."""
    m = p.m
    st = (lin("#717684"), lin("#80848F"), lin("#666B7B"))
    poly = np.array([(-.150, .006), (-.176, .120), (-.150, .300), (-.092, .362), (.030, .420), (.104, .402), (.150, .300), (.168, .120), (.146, .006)])
    P_ = [np.array([x, y, .034 + m.r.uniform(-.001, .001) * 0]) for x, y in inset(poly[::-1] if area(poly) < 0 else poly, .016)]
    B_ = [np.array([x * m.r.uniform(.94, 1.03), y * m.r.uniform(.96, 1.01), z]) for z in (.012, -.040) for x, y in poly] + [np.array([x * .8, y * .92, -.062]) for x, y in poly]
    lean = rot("x", -9)
    front = lean[:, 2]
    m.hull([lean @ q for q in P_ + B_], lambda n, c: np.clip(m.tone(st, .09) * (1.12 + .30 * n[1]) + .02, 0, 1), skip=lambda n, c: n @ front > .99)
    F = [lean @ q for q in P_]       # the smoothed face still shows the strokes of the tool: broad flat facets
    mids = [lean @ np.array([x, y, .034 + z]) for x, y, z in ((-.070, .100, .003), (.050, .110, .004), (.070, .250, .003), (-.050, .290, .004))]
    ctr = [min(range(4), key=lambda k: np.linalg.norm((F[i] + F[(i + 1) % len(F)]) / 2 - mids[k])) for i in range(len(F))]
    for i in range(len(F)):
        j = (i + 1) % len(F)
        m.face([F[i], F[j], mids[ctr[i]]], m.tone(st, .07) * 1.06, n=front)
        if ctr[j] != ctr[i]:
            m.face([F[j], mids[ctr[i]], mids[ctr[j]]], m.tone(st, .07) * 1.06, n=front)
    m.face(mids[:3], m.tone(st, .05) * 1.06, n=front)
    m.face([mids[0], mids[2], mids[3]], m.tone(st, .05) * 1.06, n=front)
    s = .098
    lines = [[(x * s, y * s * 1.12) for x, y in ln] for ln in MARKS["listener"]]
    m.strokes(lines, .0135, lin("#E2DAC8"), lean, lean @ np.array([-.004, .205, .0382]), .10, deep=lin("#454A5A"), lift=.0012)
    for x, y, a, b in ((-.105, .318, .040, .020), (.100, .060, .046, .022), (.120, .092, .024, .020), (-.128, .070, .020, .034)):       # rust-coloured lichen
        q = [lean @ np.array([x + a * math.cos(t) * m.r.uniform(.6, 1.1), y + b * math.sin(t) * m.r.uniform(.6, 1.1), .0385]) for t in np.arange(6) * PI / 3]
        m.face(q, m.tone(lin("#9A6A48"), .12), n=lean[:, 2])
    m.strokes([[(.110, .390), (.070, .330), (.082, .262), (.052, .205)]], .0045, lin("#454A5A"), lean, lean @ np.array([0, 0, .0370]))
    for x, z, sx, sy, sz, a in ((-.175, .030, .110, .130, .100, 20), (-.120, .088, .070, .050, .060, -15), (.150, .072, .080, .050, .060, 30), (.010, .105, .060, .034, .050, 8)):
        m.block((x, sy * .48, z), (sx, sy, sz), st, rot("y", a) @ rot("z", 8), .22, .07, 3, sink=True)
    m.snow_on((.040, 1, -.020), .062, .034, .017)
    m.snow_on((-.176, 1, .026), .040, .034, .016)
    m.drift((.030, 0, .070), .130, .058, .046, n=9, y0=-.002, crest=(-.2, .1))
    m.drift((-.120, 0, .050), .080, .060, .034, n=8, y0=-.002)
    m.drift((.02, 0, -.075), .19, .060, .045, n=9, y0=-.002)


def music_box(p):
    """Plays one tune, and it isn't the one on the label. Moon over the peaks inside the lid."""
    m = p.m
    W, D, H = .150, .112, .062
    y0 = .010
    t = .010
    for s in (-1, 1):
        m.timber((s * (W / 2 - t / 2), y0 + H / 2, -D / 2 + t), (s * (W / 2 - t / 2), y0 + H / 2, D / 2 - t), t, H, OAK, ch=.25, up=UP)
        m.timber((-W / 2, y0 + H / 2, s * (D / 2 - t / 2)), (W / 2, y0 + H / 2, s * (D / 2 - t / 2)), t, H, OAK, ch=.25, up=UP)
    m.face([(-W / 2, y0 + .012, -D / 2), (W / 2, y0 + .012, -D / 2), (W / 2, y0 + .012, D / 2), (-W / 2, y0 + .012, D / 2)], lin("#3A2622"), n=UP)
    m.face([(-W / 2, y0, -D / 2), (W / 2, y0, -D / 2), (W / 2, y0, D / 2), (-W / 2, y0, D / 2)], OAK_D, n=-UP)
    for a in (-1, 1):
        for b in (-1, 1):
            c = np.array([a * (W / 2 - .008), 0, b * (D / 2 - .008)])
            m.bar(c + [0, .009, 0], (.031, .018, .031), m.tone(OAK_L, .06), skip="y", tap=(.84, .84))
            m.bar(c + [a * .0035, y0 + H * .54, b * .0035], (.016, H * .86, .016), m.tone(LEATHER_L, .1), skip="y")
    M = rot("z", 45)
    m.cut([(-.0135, -.0135), (.0135, -.0135), (.0135, .0135), (-.0135, .0135)], 0, .0035, BRASS_L, M, (0, y0 + H * .46, D / 2), .0012)
    m.cut([(-.0065, -.0065), (.0065, -.0065), (.0065, .0065), (-.0065, .0065)], 0, .0045, IRON, M, (0, y0 + H * .46, D / 2), .001)
    # the works
    cy = np.array([0, y0 + H - .016, -.006])
    A = rot("z", -90)
    m.lathe([(.0165, -.044), (.0165, -.036), (.0140, -.035), (.0140, .035), (.0165, .036), (.0165, .044)], 9, A, cy, BRASS, .35)
    for i in range(3):
        m.lathe([(.0150, -.0016), (.0150, .0016)], 9, A, cy + [-.018 + .018 * i, 0, 0], BRASS_D, .2, cap0=False, cap1=False)
    for i in range(14):
        a, x = m.r.uniform(-.2, 2.6), -.032 + .0048 * i
        d = np.array([0, math.sin(a), math.cos(a)])
        w = np.array([0, d[2], -d[1]])
        q = [cy + d * .0135 + v for v in (np.array([-.0014, 0, 0]) - w * .001, np.array([.0014, 0, 0]) - w * .001, w * .0014)]
        for u in range(3):
            m.face([q[u], q[(u + 1) % 3], cy + d * .0180], BRASS_L, n=(q[u] + q[(u + 1) % 3]) / 2 - cy - d * .0135)
        for v in range(len(m.v) - 9, len(m.v)):
            m.v[v] = m.v[v] + [x, 0, 0]
    m.pole([cy + [-.066, 0, 0], cy + [-.044, 0, 0]], .004, IRON, 5)
    m.pole([cy + [.044, 0, 0], cy + [.068, 0, 0]], .004, IRON, 5)
    for i in range(11):
        x = -.036 + .0072 * i
        m.face([(x - .0026, cy[1] - .004, .034), (x + .0026, cy[1] - .004, .034), (x + .0014, cy[1] + .001, .0105), (x - .0014, cy[1] + .001, .0105)], m.tone(SILVER, .15), n=UP)
    m.bar((0, cy[1] - .008, .037), (.088, .010, .010), IRON_L)
    # lid, open; its node is the hinge
    hinge = np.array([0, y0 + H, -D / 2])
    L = p.part("Lid", hinge, E)
    R = rot("x", -14)
    T = lambda q: hinge + R @ np.array(q, float)
    lw, lh = W / 2, D
    for s in (-1, 1):
        L.timber(T((s * (lw - .006), .002, .009)), T((s * (lw - .006), lh, .009)), .020, .013, OAK, up=R[:, 2], ch=.3)
        L.timber(T((-lw + .014, .006 if s < 0 else lh - .006, .009)), T((lw - .014, .006 if s < 0 else lh - .006, .009)), .020, .013, OAK, up=R[:, 2], ch=.3)
        L.bar(T((s * .040, 0, .004)), (.022, .010, .012), BRASS, R)
    L.face([T((-lw, 0, -.001)), T((lw, 0, -.001)), T((lw, lh, -.001)), T((-lw, lh, -.001))], OAK_D, n=-R[:, 2])
    L.face([T(q) for q in ((-lw + .012, .012, .009), (lw - .012, .012, .009), (lw - .012, lh - .012, .009), (-lw + .012, lh - .012, .009))], [lin("#4E5468"), lin("#4E5468"), lin("#2C3142"), lin("#2C3142")], n=R[:, 2])
    for poly, c, z in (([(-.058, .030), (-.034, .050), (-.024, .044), (-.004, .072), (.012, .050), (.022, .058), (.050, .032), (.030, .026), (-.030, .025)], lin("#D9D2C2"), .0096), ([(-.004, .072), (.012, .050), (.004, .046), (-.006, .034), (-.010, .052)], lin("#9FA6B4"), .0100)):
        L.cut(poly, z - .001, z, c, R, hinge, back=False)
    L.face([T((x + .024, y + .084, .0097)) for x, y in ngon(8, .0085)], LANTERN, .25, n=R[:, 2])
    k = p.part("Crank", cy + [W / 2 + .002, 0, 0])
    q = cy + [W / 2, 0, 0]
    k.lathe([(.0085, 0), (.0085, .008), (.0065, .010)], 8, A, q, BRASS, .3)
    k.pole([q + [.008, 0, 0], q + [.018, 0, 0], q + [.022, -.006, .002], q + [.024, -.030, .010], q + [.028, -.036, .012], q + [.036, -.036, .012]], .0036, BRASS_D, 5)
    k.lathe([(.0060, 0), (.0085, .004), (.0092, .018), (.0060, .024)], 7, A, q + [.034, -.036, .012], OAK, .2)


def puzzle_box(p):
    """Six faces of keyed blocks. Two of them have been pushed; the third won't move."""
    m = p.m
    S = .070
    woods = (lin("#8A5038"), lin("#C0924E"), lin("#6E3D30"), lin("#A2683F"))
    # keyed outlines on a 6 x 6 grid; wood; how far it stands out
    A = [([(0, 0), (4, 0), (4, 1), (2, 1), (2, 3), (0, 3)], 0, 0), ([(4, 0), (6, 0), (6, 4), (5, 4), (5, 2), (3, 2), (3, 1), (4, 1)], 2, 0), ([(2, 1), (3, 1), (3, 2), (5, 2), (5, 3), (3, 3), (3, 4), (1, 4), (1, 3), (2, 3)], 1, 1),
         ([(0, 3), (1, 3), (1, 4), (2, 4), (2, 6), (0, 6)], 3, 0), ([(3, 3), (5, 3), (5, 4), (6, 4), (6, 5), (4, 5), (4, 4), (3, 4)], 0, 0), ([(2, 4), (4, 4), (4, 5), (6, 5), (6, 6), (2, 6)], 2, 0)]
    B_ = [([(0, 0), (2, 0), (2, 2), (1, 2), (1, 4), (0, 4)], 3, 0), ([(2, 0), (6, 0), (6, 1), (4, 1), (4, 3), (3, 3), (3, 1), (2, 1)], 0, 0), ([(2, 1), (3, 1), (3, 3), (4, 3), (4, 4), (2, 4), (2, 3), (1, 3), (1, 2), (2, 2)], 1, 0),
          ([(4, 1), (6, 1), (6, 6), (5, 6), (5, 2), (4, 2)], 2, 0), ([(4, 2), (5, 2), (5, 5), (3, 5), (3, 4), (4, 4)], 3, 1), ([(1, 3), (2, 3), (2, 4), (3, 4), (3, 5), (5, 5), (5, 6), (0, 6), (0, 4), (1, 4)], 0, 0)]
    m.box((0, S, 0), (2 * S - .008,) * 3, lin("#241A19"))
    g, u = .0010, 2 * S / 6
    for i, M in enumerate((E, rot("y", 90), rot("y", 180), rot("y", -90), rot("x", -90))):
        for poly, w, o in (B_ if i % 2 else A):
            q = inset(np.array([(x * u - S, y * u - S) for x, y in poly]), g)
            c = m.tone(woods[w], .07)
            z = S + o * .0065
            m.cut(q, S - .004, z, c, M, (0, S, 0), .0022, mix(c, lin("#E8BE88"), .5), c * .5, back=False, wall=o > 0)
    m.strokes([[(math.cos(a) * .0062, math.sin(a) * .0062) for a in np.arange(7) * PI / 3], [(0, .003), (0, -.003)]], .0020, lin("#3A2622"), t=(-S + 3.5 * u, S - .5 * u, S + .0065))
    lay(m, rot("y", -24))


def telescope(p):
    """Brass on three legs. Whoever set it up was looking down, not up."""
    m = p.m
    top = np.array([0, .360, 0])
    for a in (90, 210, 330):
        d = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
        s = np.cross(UP, d)
        a0, a1, a2 = top + d * .028 - UP * .010, d * .105 + UP * .165, d * .172 + UP * .006
        m.timber(a0, a1, .030, .022, OAK, up=d, ch=.25)
        m.timber(a1, a2, .021, .018, OAK_L, up=d, ch=.25)
        M = frame(a1 - a0, d)
        m.bar(a1, (.035, .027, .024), BRASS, M)
        m.bar(a2 + UP * .002, (.028, .016, .028), IRON, tap=(.7, .7))
        m.box((a0 + a1) / 2 + d * .010, (.034, .007, .012), BRASS_D, M)
    m.lathe([(.036, -.024), (.040, .004), (.028, .014), (.020, .034), (.024, .040)], 8, t=top, col=OAK_D, shine=.15)
    m.lathe([(.042, -.010), (.042, -.002)], 8, t=top, col=BRASS, shine=.3, cap0=False, cap1=False)
    piv = top + [0, .062, 0]
    for s in (-1, 1):
        m.bar(piv + [s * .036, -.012, 0], (.007, .052, .022), BRASS)
    m.pole([piv + [-.046, 0, 0], piv + [.046, 0, 0]], .006, IRON_L, 6, cap0=True)
    t = p.part("Tube", piv)
    R = rot("x", -16)
    A = R @ rot("x", 90)       # local y runs along the barrel, towards +Z
    glass = lin("#3F7F9A")
    t.lathe([(.019, -.200, BRASS), (.022, -.176), (.016, -.170, BRASS_D), (.0165, -.120), (.0235, -.118, BRASS), (.0235, -.100), (.0222, -.098, OAK), (.0285, -.028, BRASS), (.0285, -.012), (.0265, -.010, LEATHER), (.0285, .072), (.0345, .074, BRASS), (.0345, .092),
             (.0320, .094, OAK), (.0345, .150), (.0410, .152, BRASS_L), (.0430, .180), (.0430, .190), (.0370, .192, BRASS), (.0360, .184, lin("#5A4630"))], 9, A, piv, BRASS, .30, cap1=False)
    f = piv + A @ np.array([0, .1835, 0])
    q = [f + A @ np.array([x, 0, y]) for x, y in ngon(9, .0365)]
    for i in range(9):
        a, b = q[i], q[(i + 1) % 9]
        c = mix(glass, lin("#A9DCE8"), (.55, .30, .05, 0, .1, .25, .1, .05, .2, .45)[i])
        t.face([a, b, f + A @ np.array([0, .004, 0])], [c * .8, c * .8, c], .12, n=A[:, 1])
    t.lathe([(.013, -.2035, lin("#26323E")), (.0, -.2036)], 8, A, piv, lin("#26323E"), 0, cap1=False, cap0=False)
    o = piv + A @ np.array([0, .030, 0])
    for i, y in enumerate((.014, .029, .044)):
        t.lathe([(.0300, -.007), (.0318, 0), (.0300, .007)], 8, A @ rot("z", 5 * (-1) ** i), piv + A @ np.array([0, y, 0]), t.tone(RUST, .1), .12, cap0=False, cap1=False)
    rag(t, [o + [.026, -.012, .006], o + [.036, -.045, .012], o + [.036, -.100, .010]], .016, .022, (1, .1, .3))
    rag(t, [o + [.028, -.010, -.010], o + [.040, -.036, -.018], o + [.046, -.066, -.030]], .014, .018, (1, .1, -.1))
    t.lathe([(.0075, -.045), (.0085, .037)], 6, A, piv + R @ np.array([-.022, .034, .0]), BRASS, .3)
    m.snowbox(top + [.0, .012, .0], (.058, .058), .006, n=7)


def signal_flare(p):
    """One left. Knock the white end, hold it away from you, and they will all know where you are."""
    m = p.m
    red, body = lin("#B9472C"), lin("#6A4638")
    m.lathe([(.0190, -.150, lin("#8E959C")), (.0205, -.146, lin("#C6CBD0")), (.0205, -.112), (.0170, -.110, body), (.0170, -.052), (.0195, -.051, BRASS), (.0195, -.040), (.0178, -.039, body), (.0178, .052), (.0200, .053, BRASS), (.0200, .062), (.0185, .063, lin("#8C5038")), (.0185, .080), (.0215, .081, red),
             (.0215, .136), (.0190, .142, lin("#C95238")), (.0120, .144, lin("#E8C9A0"))], 10, shine=.24)
    M = rot("y", 90) @ rot("z", 90)
    m.strokes([[(x * .0082, y * .0082) for x, y in ln] for ln in ([(-1.3, -.55), (-.45, .55), (-.1, 0), (.25, .75), (1.3, -.55)],)], .0024, IVORY, M, (.0172, .004, 0))
    for y in (-.026, -.020, .030):
        m.lathe([(.0184, -.0012), (.0184, .0012)], 10, t=(0, y, 0), col=lin("#8A5A46"), cap0=False, cap1=False)
    lay(m, rot("y", 24) @ rot("z", 88.5))
    d = rot("y", 24) @ np.array([1.0, 0, 0])          # towards the white end
    s = np.cross(UP, d)
    o = d * .140 - UP * 0 + [0, .0205, 0]
    hang = [o + d * a + s * b + UP * (h - .0205) for a, b, h in ((.012, -.004, .018), (.026, -.018, .006), (.030, -.044, .0034), (.010, -.066, .0034), (-.020, -.070, .0034), (-.036, -.054, .0034), (-.022, -.036, .0034), (.002, -.026, .0045), (.010, -.010, .012))]
    m.cord(hang, .0032, lin("#A84A34"), lin("#8A5A3E"), 4)


def flask(p):
    """Meltwater from under the lake. It doesn't freeze and it doesn't slosh."""
    m = p.m
    gl, liq, dp = lin("#A9D8D8"), lin("#2FA8B0"), lin("#1F7C8C")
    n = 8
    prof = [(.030, 0, dp), (.054, .022, liq), (.058, .042, liq), (.050, .058, lin("#6FD0CE"))]
    m.lathe(prof, n, col=liq, shine=.30, em=.30, cap1=False)
    c = [lin("#8FE2DC")] * 1
    m.lathe([(.050, .058, lin("#CDEFEA")), (.030, .080, gl), (.0165, .090, lin("#CFE9E8")), (.0150, .112, gl), (.0215, .115, lin("#E2F3F0")), (.0215, .121), (.0130, .122)], n, col=gl, shine=.22, em=.10, cap0=False)
    for az, y0, y1, w in ((-22.5, .0245, .0400, .0075), (-9, .0265, .0385, .0030), (-22.5, .061, .077, .0060)):       # light caught in the glass
        d = np.array([math.sin(math.radians(az)), 0, math.cos(math.radians(az))])
        (p0, n0), (p1, n1) = [m.hit(d * .2 + UP * y, -d, .0009) for y in (y0, y1)]
        s = unit(np.cross(p1 - p0, n0)) * w / 2
        m.face([p0 - s, p0 + s, p1 + s * .6, p1 - s * .6], lin("#EFFFFB"), .5, n=n0)
    m.lathe([(.0125, .118, lin("#8A6244")), (.0140, .124, lin("#B58A5E")), (.0155, .146, lin("#C79C6C")), (.0120, .150, lin("#D8B484"))], 7, shine=.15)
    for y, r in ((.091, .0185), (.096, .0180), (.101, .0176)):
        torus(m, (0, y, 0), r, .0026, 8, 4, rot("x", 90), m.tone(LEATHER_L, .1), shine=.1)
    m.cord([(.010, .094, .016), (.018, .084, .030), (.022, .072, .044)], .0018, LEATHER_L, LEATHER, 3)
    M = frame([.32, -.25, 1.0]) @ rot("z", 14)
    m.cut([(-.0095, -.030), (.0105, -.028), (.0115, .000), (.0010, .009), (-.0105, .001)], -.0008, .0008, lin("#D8BE92"), M, (.0225, .066, .0475), .0004, lin("#EBD9B6"))
    m.strokes([[(x * .0055, y * .0055 - .0115) for x, y in ln] for ln in MARKS["wave"][:2]], .0015, lin("#7A4A38"), M, (.0225, .066, .0475) + M[:, 2] * .001)


def compass(p):
    """Its needle doesn't point north."""
    m = p.m
    n, R, H = 12, .044, .026
    m.lathe([(.040, 0, BRASS_D), (R, .004, BRASS), (R, H - .008, BRASS), (R + .003, H - .006, BRASS_L), (R + .003, H, BRASS_L), (R - .003, H, BRASS), (R - .005, H - .006, BRASS_D)], n, shine=.28, cap1=False, phase=PI / n)
    y = H - .006
    face = lin("#DDD2BC")
    m.face([(x, y, z) for x, z in ngon(n, R - .0045, PI / n)], face, n=UP)
    F = rot("x", -90)
    for i in range(12):
        a = i * PI / 6
        d = np.array([math.cos(a), math.sin(a)])
        big = i % 3 == 0
        m.strokes([[d * (.0290 if big else .0325), d * .0365]], .0022 if big else .0012, DARK, F, (0, y, 0), lift=.0004)
    for i in range(8):
        a = i * PI / 4 + PI / 2
        L = .026 if i % 2 == 0 else .016
        d, s = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        w = .0062 if i % 2 == 0 else .0042
        k = unit(d + s) * w, unit(d - s) * w
        q = lambda v: F @ np.array([v[0], v[1], 0]) + [0, y + .0008, 0]
        m.face([q(np.zeros(2)), q(k[1]), q(d * L)], lin("#5E6A7A"), n=UP)
        m.face([q(np.zeros(2)), q(k[0]), q(d * L)], lin("#A2A8AC"), n=UP)
    for a in (35, 125, 215, 305):
        M = rot("y", a)
        m.box(M @ np.array([0, .011, R + .001]), (.013, .013, .006), BRASS_L, M, bevel=.002)
    L = p.part("Lid", (0, H, -R - .002))
    hinge = np.array([0, H, -R - .002])
    T = rot("x", -24) @ rot("x", 90)      # the lid stands open; local y looks out of its hollow side... towards the reader
    c = hinge + rot("x", -24) @ np.array([0, R + .004, .0])
    L.lathe([(R + .003, -.001, BRASS_L), (R + .003, .006, BRASS), (R - .001, .012, BRASS), (.020, .017, BRASS_D), (0, .018)], n, T @ rot("x", 180), c, BRASS, .28, phase=PI / n, cap0=False, cap1=False)
    L.lathe([(R - .001, .000, BRASS_L), (R - .003, .008, BRASS_D), (0, .012, lin("#8E744C"))][::-1], n, T @ rot("x", 180), c, BRASS_D, .22, phase=PI / n, cap0=False, cap1=False)
    L.lathe([(R - .001, .0), (R + .003, -.001)], n, T @ rot("x", 180), c, BRASS_L, .2, phase=PI / n, cap0=False, cap1=False)
    m.pole([hinge + [-.012, 0, 0], hinge + [.012, 0, 0]], .0042, BRASS_L, 6, cap0=True)
    tip = c + rot("x", -24) @ np.array([0, R + .007, 0])
    L.box(tip, (.022, .008, .010), BRASS_L, rot("x", -24), bevel=.002)
    k = p.part("Needle", (0, y + .0052, 0))
    o = np.array([0, y + .0052, 0])
    for s, c0, c1 in ((-1, lin("#B9402A"), lin("#8E3020")), (1, lin("#3E4A5C"), lin("#2B3444"))):
        q = [o + [0, .0016, 0], o + [.0050, 0, 0], o + [0, 0, s * .031], o + [-.0050, 0, 0]]
        k.face([q[0], q[1], q[2]], c0, n=UP)
        k.face([q[0], q[3], q[2]], c1, n=UP)
        k.face([q[1], q[2], q[3]], c1 * .6, n=-UP)
    k.lathe([(.0044, -.003), (.0044, .0012), (.0020, .0030)], 6, t=o, col=BRASS_L, shine=.2)
    a = np.array([-R - .002, .012, .010])
    m.lathe([(.004, 0), (.006, .003), (.004, .006)], 6, rot("z", 90), a + [.002, 0, 0], BRASS_L)
    m.cord([a, a + [-.010, .0, .004], a + [-.018, -.007, .016], a + [-.016, -.0095, .034], a + [-.006, -.0095, .046], a + [-.002, -.0095, .058]], .0026, LEATHER, LEATHER_D, 4)
    m.cord([a + [-.004, .001, .0], a + [-.012, -.004, .014], a + [-.010, -.0095, .030], a + [-.012, -.0095, .046], a + [-.008, -.0095, .058]], .0026, LEATHER_D, LEATHER, 4)
    m.box(a + [-.005, -.007, .060], (.010, .008, .008), LEATHER_L, None, bevel=.002)
    for x in (-.004, 0, .004):
        m.two([a + [-.005 + x - .0015, -.008, .064], a + [-.005 + x + .0015, -.008, .064], a + [-.005 + x * 2.0, -.0112, .078]], LEATHER_L)


def field_journal(p):
    """Aksel's, or one like it: oilcloth pages, a strap that has been buckled with cold hands, a pencil worn short."""
    m = p.m
    W, D, H = .150, .205, .036
    c = LEATHER
    # leather boards with a rounded spine, and the pages between them
    for y, k in ((.004, .92), (H - .003, 1.10)):
        m.box((.004, y, 0), (W, .007, D), m.tone(c * k, .03), None, bevel=.0022)
    m.pole([(-W / 2 + .004, H / 2, -D / 2 + .001), (-W / 2 + .004, H / 2, D / 2 - .001)], H * .52, [c, c * .92], 8, cap0=True, shade=.12)
    page = lin("#DCCBA6")
    for i, (o, w) in enumerate(((0, 0), (.003, .004), (-.002, .001))):
        y0 = .0075 + i * .0072
        k = m.tone(page, .05)
        m.bar((.002 + o, y0 + .0036, w), (W - .014, .0070, D - .014), {"X": k, "Z": k * .94, "z": k * .9, "x": k, "Y": k, "y": k}, skip="xyY")
    for q in ((-.020, .030, .010), (.010, .055, -.006)):      # loose sheets
        m.bar((W / 2 - .010, .0145 + q[1] * .1, q[0]), (.030, .0012, .050), lin("#EFE6D2"), rot("y", q[2] * 900))
    y = H + .0006
    m.strokes([[(x * .030, z * .030 + .010) for x, z in ln] for ln in ([(-1.2, -.7), (-.45, .55), (-.1, 0), (.28, .85), (1.2, -.7)], [(-.45, .55), (-.32, -.1), (-.1, 0), (.02, .20)], [(.28, .85), (.18, .10), (.42, -.1)])], .0040, IVORY, rot("x", -90), (.010, y, 0), lift=.0006)
    for a in (-1, 1):       # corners
        q = [(0, 0), (-.026, 0), (0, .026 * a)]
        m.cut([(x, z) for x, z in q], 0, .0022, BRASS, rot("x", -90), (W / 2 + .0050, H + .0002, a * (D / 2 + .0008)), .0008, BRASS_L)
    # strap and buckle
    z = -.052
    s = LEATHER_D
    m.box((.004, H + .0022, z), (W + .012, .0040, .020), s, None, bevel=.0012)
    m.box((W / 2 + .0085, H / 2, z), (.004, H + .006, .020), s * .9)
    m.box((.004, -.0004 + .001, z), (W + .012, .002, .020), s * .8)
    k = np.array([.044, H + .0050, z])
    for x, dz, w, d in ((0, .0135, .024, .0038), (0, -.0135, .024, .0038), (.0105, 0, .0038, .030), (-.0105, 0, .0038, .030)):
        m.bar(k + [x, 0, dz], (w, .0042, d), BRASS_L if x == 0 else BRASS)
    m.bar(k + [.000, .001, 0], (.022, .0028, .0030), BRASS_L)
    # pencil under the strap, a rust ribbon to keep the page
    M = rot("y", 82)
    m.pole([(-.052, H + .0085, z - .040), (-.044, H + .0085, z + .062)], .0040, lin("#C08A3E"), 6)
    m.lathe([(.0040, 0, lin("#DDBE92")), (.0010, .010, DARK)], 6, frame([.008, 0, .102]) @ rot("x", 90), (-.044, H + .0085, z + .062), lin("#DDBE92"), .1, cap0=False)
    rag(m, [(.020, H * .52, D / 2 - .012), (.022, H * .44, D / 2 + .010), (.026, .010, D / 2 + .020), (.036, .0016, D / 2 + .038)], .009, .010, (0, 1, .6))
    lay(m, rot("y", 20))


# where the painter stands for the icon: yaw and height of the eye in degrees, roll of the picture, turn of the thing itself (euler), all chosen so the silhouette fills a square
ICONS = {"owl_feather": dict(yaw=20, pitch=78, roll=-40), "ember_heart": dict(yaw=28, pitch=14), "rime_ring": dict(yaw=205, pitch=34), "wolf_tooth": dict(yaw=-10, pitch=62, roll=0), "moth_lantern": dict(yaw=22, pitch=12), "railway_spike": dict(yaw=16, pitch=55),
         "stone_eye": dict(yaw=24, pitch=14), "listeners_bell": dict(yaw=24, pitch=16), "bone_key": dict(yaw=0, pitch=74), "disc_lock": dict(yaw=24, pitch=14), "rune_tablet": dict(yaw=-24, pitch=14), "music_box": dict(yaw=30, pitch=26), "puzzle_box": dict(yaw=10, pitch=30),
         "telescope": dict(yaw=48, pitch=12), "signal_flare": dict(yaw=24, pitch=52, roll=-42), "flask": dict(yaw=22, pitch=16), "compass": dict(yaw=28, pitch=36), "field_journal": dict(yaw=34, pitch=44)}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)))
    globals()[name](p)
    v = np.array(p.m.v)
    size = float(np.max(v.max(0) - v.min(0)))
    t = p.save(path, name, GEN, dist=size * .35, strength=.62, ground=0.0, rays=48, tone=.05, floor=.5)
    return t, {}
