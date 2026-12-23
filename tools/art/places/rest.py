"""The rest of the places: a chapel that has let go on one side, a hut on runners, a stable, a dock, a stone bridge, and a bell in its frame."""
import random
from craft import *
from house import *
from drowned import pane

GEN = "tools/art/places/rest.py"
CHALK = (lin("#A79B94"), lin("#B4A79D"), lin("#998E8A"))
OCHRE = (lin("#C2914C"), lin("#B58244"))
EARTH = lin("#4A3B35")


# ---- cut stone ---------------------------------------------------------
def courses(p, S, y0, y1, left, right, holes=(), h=.5, w=.85, z=0.0, back=False, col=ROCK, proud=.12, relief=.06, gap=.014, moss=0.0, joint=True):
    """Coursed stone between two edges left(y) and right(y), round openings (y0, y1, left(y), right(y))."""
    m, r = p.m, p.m.r
    ys = sorted({y0, y1} | {min(max(v, y0), y1) for o in holes for v in o[:2]})
    out = [ys[0]]
    for a, b in zip(ys, ys[1:]):
        if b - a < .03:
            continue
        k = max(1, int(round((b - a) / (h * (3 if p.lod else 1)))))
        t = np.cumsum([0] + [r.uniform(.82, 1.2) for _ in range(k)])
        out += list(a + (b - a) * t[1:] / t[-1])
    N = -S.n if back else S.n
    for i, (a, b) in enumerate(zip(out, out[1:])):
        seg = [(left(a), right(a), left(b), right(b))]
        for h0, h1, hl, hr in () if p.lod else holes:
            if h0 < (a + b) / 2 < h1:
                new = []
                for g in seg:
                    if g[0] - .01 <= (hl(a) + hr(a)) / 2 <= g[1] + .01:
                        new += [(g[0], hl(a), g[2], hl(b)), (hr(a), g[1], hr(b), g[3])]
                    else:
                        new.append(g)
                seg = new
        for g in seg:
            W = max(g[1] - g[0], g[3] - g[2])
            if W < .03:
                continue
            at = lambda t, y, e=0.0: S.at((g[0] + (g[1] - g[0]) * t) * (1 - y) + (g[2] + (g[3] - g[2]) * t) * y, a + (b - a) * y, z) + N * e
            k = max(1, int(round(W / w))) if not p.lod else 1
            if joint and not p.lod:
                m.face([at(0, 0, -.012), at(1, 0, -.012), at(1, 1, -.012), at(0, 1, -.012)], P.STONE_DARK * .5, n=N)
            t = np.cumsum([0] + [r.uniform(.7, 1.3) * (.55 if j == 0 and i % 2 and k > 1 else 1) for j in range(k)])
            t = t / t[-1]
            gx, gy = (0, 0) if p.lod else (gap / W, gap / (b - a))
            for u0, u1 in zip(t, t[1:]):
                c = m.tone(col, .09)
                if moss and r.random() < moss:
                    c = mix(c, m.tone(MOSS), .55)
                q = [at(u0 + gx, gy), at(u1 - gx, gy), at(u1 - gx, 1 - gy), at(u0 + gx, 1 - gy)]
                cs = [c * .88, c * .92, c * 1.05, c * 1.02]
                if r.random() < proud and not p.lod:
                    e = relief * r.uniform(.6, 1.3)
                    md = np.mean(q, 0)
                    o = [md + (x - md) * .93 + N * e for x in q]
                    m.face(o, cs, n=N)
                    for j in range(4):
                        v = (j + 1) % 4
                        m.face([q[j], q[v], o[v], o[j]], mix(c, P.STONE_LIGHT, .35) if j == 2 else c * (.62 if j == 0 else .85), n=(q[j] + q[v]) / 2 - md)
                else:
                    m.face(q, cs, n=N)


def ogive(c, w, y0, ys, y1):
    """A pointed opening, as courses wants it."""
    f = lambda y: w / 2 * (1 - max(0.0, (y - ys) / (y1 - ys)) ** 1.8)
    return (y0, y1, lambda y: c - f(y), lambda y: c + f(y))


def outline(o, ys, n=3):
    """Its edge from the lower left over the point to the lower right."""
    y = [o[0]] + list(ys + (o[1] - ys) * np.linspace(0, 1, n + 1) ** .8)
    return [(o[2](v), v) for v in y] + [(o[3](v), v) for v in y[-2::-1]]


def trim(p, S, o, ys, th=.4, w=.15, z=.06, sill=True, col=ROCK, n=3, lip=True):
    """The depth of a pointed opening and the dressed stones round it."""
    if p.lod:
        return
    m = p.m
    q = outline(o, ys, n)
    c = np.array([(o[2](o[0]) + o[3](o[0])) / 2, (o[0] + ys) / 2])
    for (x0, a), (x1, b) in zip(q, q[1:]):
        d = np.array([(x0 + x1) / 2, (a + b) / 2]) - c
        m.face([S.at(x0, a, z), S.at(x1, b, z), S.at(x1, b, -th - .015), S.at(x0, a, -th - .015)], [ROCK[1]] * 2 + [ROCK[1] * .55] * 2, n=-S.d * d[0] - UP * max(d[1], 0) * .3)
    e = lambda x, y: (c[0] + (x - c[0]) * (1 + 2 * w / (o[3](o[0]) - o[2](o[0]))), y if y <= ys else ys + (y - ys) * (1 + w * 1.5 / (o[1] - ys)))
    for (x0, a), (x1, b) in zip(q, q[1:]):
        k = m.tone(col, .09) * 1.12
        f = [S.at(x0, a, z), S.at(x1, b, z), S.at(*e(x1, b), z), S.at(*e(x0, a), z)]
        m.face(f, k, n=S.n)
        if not lip:
            continue
        m.face([f[3], f[2], f[2] - S.n * z, f[3] - S.n * z], np.minimum(k * (1.2 if (a + b) / 2 > ys else .9), 1), n=S.at(*e(x0, a)) + S.at(*e(x1, b)) - 2 * S.at(*c))
    if sill:
        a, b = q[0][0] - w, q[-1][0] + w
        m.bar(S.at((a + b) / 2, o[0] - .07, .04), (b - a, .14, .26), ROCK[2], S.M, skip="z")
        m.snowstrip(S.at(a + .05, o[0], .02), S.at(b - .05, o[0], .02), .24, .09, seg=1)


def clip(poly, conv):
    """The part of poly inside the convex conv (counter-clockwise)."""
    for i in range(len(conv)):
        a, b = np.asarray(conv[i]), np.asarray(conv[(i + 1) % len(conv)])
        f = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        out = []
        for j in range(len(poly)):
            u, v = np.asarray(poly[j]), np.asarray(poly[(j + 1) % len(poly)])
            fu, fv = f(u), f(v)
            if fu >= 0:
                out.append(u)
            if (fu >= 0) != (fv >= 0):
                out.append(u + (v - u) * fu / (fu - fv))
        poly = out
        if len(poly) < 3:
            return []
    return poly


SUN = [lin("#FFD98A"), lin("#FFB957")]
MID = [lin("#F08A42"), lin("#D9603A"), lin("#FFB04E"), lin("#E47A3C")]
OUTER = [lin("#3F9FB0"), lin("#5C7FC8"), lin("#7FC0B0"), lin("#4A68B0"), lin("#8FB56A")]


def glass(p, S, o, ys, z, back, em, sun=None):
    """The coloured window: a low sun, its rays, and the cold round it."""
    m = p.m
    q = outline(o, ys, 3)[::-1]
    c = np.array(sun or ((o[2](o[0]) + o[3](o[0])) / 2, ys - .35))
    N = -S.n if back else S.n
    m.face([S.at(x, y, z) for x, y in q], P.SHADOW * .30, n=N)
    rs = [0, .36, .86, 1.42, 3.4]
    r = random.Random(7)
    n = 10
    for i in range(4):
        for j in range(n if i else 1):
            t0, t1 = (2 * PI * (j + (.5 if i == 2 else 0) + e) / n for e in (0, 1))
            if i == 0:
                pl = [c + rs[1] * np.array([math.cos(t), math.sin(t)]) * .93 for t in np.arange(8) * PI / 4]
            else:
                pl = [c + R * np.array([math.cos(t), math.sin(t)]) for R, t in ((rs[i], t0), (rs[i + 1], t0), (rs[i + 1], t1), (rs[i], t1))]
            pl = clip(pl, q)
            if len(pl) < 3 or area(pl) < .012:
                continue
            md = np.mean(pl, 0)
            g = .03 / math.sqrt(area(pl)) * 1.1
            pl = [md + (v - md) * (1 - g) for v in pl]
            k = (SUN[0] if i == 0 else mix(SUN[1], SUN[0], r.random()) if i == 1 and j % 2 else MID[r.randrange(4)] if i < 3 else OUTER[r.randrange(5)]) if not (i == 2 and j % 2) else OUTER[r.randrange(5)]
            m.face([S.at(x, y, z) + N * .012 for x, y in pl], [np.minimum(k * r.uniform(.85, 1.1), 1)] * len(pl), em, n=N)


def lancet(p, S, o, ys, lit=True, th=.4, sill=True, nb=2):
    """A narrow pointed window with leaded panes."""
    m = p.m
    q = outline(o, ys, 2)
    if p.lod:
        m.face([S.at(x, y, .02) for x, y in q], P.GLOW if lit else GLASS_D, .97 if lit else 0, n=S.n)
        return
    trim(p, S, o, ys, th, .12, .05, sill, n=2, lip=False)
    c = [mix(P.GLOW_HOT, P.GLOW, np.clip((y - o[0]) / (o[1] - o[0]), 0, 1)) if lit else mix(GLASS_D, GLASS, (y - o[0]) / (o[1] - o[0])) for _, y in q]
    m.face([S.at(x, y, -.14) for x, y in q], c, .97 if lit else 0, n=S.n)
    p.inside(lambda: m.face([S.at(x, y, -th + .04) for x, y in q], PANE[0], .96, n=-S.n))
    x = q[0][0], q[-1][0]
    m.face(S.quad(sum(x) / 2 - .02, sum(x) / 2 + .02, o[0], o[1] - .05, -.12), IRON_D)
    for i in range(nb):
        y = o[0] + (ys - o[0]) * (i + .8) / nb
        m.face(S.quad(x[0], x[1], y - .018, y + .018, -.118), IRON_D)


# ---- the bell ----------------------------------------------------------
def bellbody(m, b, s=1.0, n=10, mark=True):
    """Bronze, green where the weather has got at it. b: the pin it swings on."""
    b = np.asarray(b, float)
    V = lin("#6F8A72")
    if m.lod:
        m.lathe([(.5 * s, -1.12 * s, BRASS_D), (.3 * s, -.5 * s, BRASS), (.1 * s, -.16 * s)], 6, t=b)
        return
    m.lathe([(.50, -1.14, BRASS_D), (.515, -1.10, BRASS_L), (.43, -.92, BRASS), (.405, -.89, BRASS_L), (.345, -.62, mix(BRASS, V, .25)), (.30, -.38, mix(BRASS, V, .45)), (.21, -.25, mix(BRASS, V, .6)), (.06, -.20, BRASS_D)] if s == 1 else
            [(.50 * s, -1.14 * s, BRASS_D), (.51 * s, -1.08 * s, BRASS_L), (.37 * s, -.72 * s, BRASS), (.30 * s, -.38 * s, mix(BRASS, V, .45)), (.08 * s, -.21 * s, mix(BRASS, V, .6))], n, t=b, shine=.38, cap0=False, phase=1.5 * PI - PI / n)
    m.lathe([(.07 * s, -.36 * s), (.47 * s, -1.13 * s)][::-1], max(6, n - 3), t=b, col=P.SHADOW * .35, cap0=False, cap1=False)
    f = m.f[-max(6, n - 3):]
    m.f[-len(f):] = [(q[0][::-1], q[1][::-1], q[2][::-1], q[3]) for q in f]


def yoke(m, b, s=1.0, col=WOOD_D):
    """The wooden stock the bell is bolted to, its pins and straps."""
    b = np.asarray(b, float)
    m.bar(b + UP * .02 * s, (.98 * s, .24 * s, .24 * s), m.tone(col, .05), tap=(.72, .9))
    if m.lod:
        return
    for x in (-.17, .17):
        m.bar(b + np.array([x * s, -.02 * s, 0]), (.055 * s, .36 * s, .29 * s), IRON)
    m.pole([b - np.array([.64 * s, 0, 0]), b + np.array([.64 * s, 0, 0])], .035 * s, IRON_L, 5, cap0=True)


def bell(p):
    """Origin at the pins: turn the whole of it about X. The clapper lags behind on its own node."""
    m = p.m
    bellbody(m, (0, 0, 0), 1.0, 11)
    yoke(m, (0, 0, 0))
    Mk = rot("x", -12.5)
    m.strokes([[(x * .10, y * .10) for x, y in l] for l in MARKS["bell"]], .017, BRASS_L, Mk, (0, -.70, .352), lift=.004)
    for a in range(3):          # what it is hung by
        t = a * 2 * PI / 3 + PI / 2
        m.pole([(math.cos(t) * .11, -.24, math.sin(t) * .11), (math.cos(t) * .10, -.09, math.sin(t) * .10)], .03, BRASS_D, 4, cap=False)
    c = p.part("Clapper", (0, -.34, 0))
    c.lathe([(.05, -1.24, IRON_D), (.085, -1.16, IRON), (.095, -1.08, IRON_L), (.03, -.96), (.022, -.34)], 6, col=IRON, shine=.3)
    m.snowstrip((-.42, .125, 0), (.40, .125, 0), .15, .07, seg=1)
    p.lump([(math.cos(t) * R, y, math.sin(t) * R) for t in np.arange(8) * PI / 4 for R, y in ((.5, -1.14), (.33, -.4), (.1, -.05))])
    p.wall((0, .02, 0), (1.0, .26, .26))


def bell_frame(p):
    """Two trestles, a beam and a little roof, so that the snow does not choke the bell. It wants to be rung."""
    m = p.m
    H, X = 2.85, 1.0
    for s in (-1, 1):
        x = s * X
        for z in (-1, 1):
            m.timber((x * 1.12, -.15, z * .95), (x, H + .22, z * .16), .20, .22, WOOD, ch=.2, up=(0, 0, 1), skip="z")
        m.timber((x * 1.07, .85, -.82), (x * 1.07, .85, .82), .13, .17, WOOD_D, ch=0)
        m.bar((x, H - .02, 0), (.24, .20, .56), m.tone(WOOD_D, .05))
        m.pole([(x - s * .02, H + .11, -.10), (x - s * .02, H + .11, .10)], .09, IRON, 5, cap0=True)
        m.timber((x * 1.03, 1.95, -.38), (x * .28, H + .42, -.02), .10, .12, WOOD_D, ch=0, skip="zZ")
        for z in (-1, 1):
            m.block((x * 1.14, .05, z * .98), (.52, .34, .50), ROCK, rot("y", m.r.uniform(-20, 20)), cuts=2, sink=True)
            p.lump([(x * 1.12 + a, y, z * .95 + b) for y in (-.1, .22) for a in (-.24, .24) for b in (-.24, .24)] + [(x + a, H, z * .12) for a in (-.1, .1)])
        m.snowstrip((x * 1.07, .935, -.7), (x * 1.07, .935, .5), .14, .07, seg=1)
        p.wall((x * 1.07, .5, 0), (.16, 1.0, 1.6))
    m.timber((-X - .42, H + .42, 0), (X + .42, H + .42, 0), .20, .22, WOOD, ch=.2)
    # the roof
    k = .78
    for s in (-1, 1):
        o, u, v = np.array([-X - .55, H + 1.02, 0]), np.array([2 * X + 1.1, 0, 0]), np.array([0, -k * .92, s * .92])
        n = unit([0, .92, s * k * .92])
        m.shingles(o + n * .05, u, v, 3, 5, (WOOD_D[0], GREY_WOOD[2], WOOD_D[1]), .04)
        m.face([o, o + u, o + u + v, o + v], WOOD_D[2], n=-n)
        m.blanket(o + n * .07, u, v * .95, .17, nu=4, nv=2, lap=.0, rag=.22)
        for x in (-X - .55, X + .55):
            m.timber((x, H + 1.04, 0), (x, H + 1.02 - k * .95, s * .95), .07, .15, WOOD, ch=0, up=n)
        m.icicles((-X - .4, H + .28, s * .93), (X + .4, H + .28, s * .93), 3, .12, .4, .035)
    for x in (-X, X):
        m.timber((x, H + .38, -.55), (x, H + .38, .55), .12, .12, WOOD_D, ch=0)
        m.timber((x, H + .4, 0), (x, H + 1.0, 0), .12, .12, WOOD_D, ch=0, skip="zZ", up=(0, 0, 1))
    p.lump([(x, y, z) for x in (-X - .55, X + .55) for y, z in ((H + 1.14, 0), (H + .34, -.95), (H + .34, .95), (H + .28, 0))])
    # the rope, and the mallet for when it freezes
    if not p.lod:
        m.cord([(X * .62, H + .04, .26), (X * .60, 1.9, .34), (X * .66, .95, .30)], .02, STRAW, STRAW * .7, 3)
        m.lathe([(.05, -.05, STRAW * .7), (.06, .02, STRAW)], 5, t=(X * .66, .92, .30))
        m.timber((-X * 1.16, .95, .66), (-X * 1.22, 1.72, .50), .045, .045, WOOD[3:], ch=0)
        m.lathe([(.10, -.15, WOOD_D[0]), (.105, .15, WOOD_D[1])], 6, rot("x", 90), (-X * 1.235, 1.78, .49), shine=.2)
    m.drift((1.25, 0, .35), 1.0, 1.5, .26, n=8)
    m.drift((-1.35, 0, -.5), .9, 1.1, .22, n=7)
    p.points["Bell"] = (0, H + .11, 0)


# ---- the chapel --------------------------------------------------------
def chapel(p):
    """Half of the roof has gone, the snow has come in, and somebody has hung the bell in front of the coloured window and lit candles under it."""
    m = p.m
    r = m.r
    X, Z, EA, RI, FL, T = 2.95, 4.7, 3.0, 6.5, .16, .42
    BW = .82                            # the bell gable: half its width
    CT = 8.35
    # ---- front
    S = Side((-X, Z), (X, Z))
    gl = lambda y, top=RI + .25: 0.0 if y < EA + .35 else (X - BW) * min(1.0, (y - EA - .35) / (top - EA - .35))
    lf, rt = lambda y: gl(y), lambda y: 2 * X - gl(y)
    dr = ogive(X, 1.44, FL, 2.12, 3.25)
    cote = ogive(X, .86, 6.85, 7.45, 8.05)
    courses(p, S, -.3, CT, lf, rt, [dr, cote], .56, .98, moss=.05, proud=.08)
    p.inside(lambda: courses(p, S, FL, RI - .1, lf, rt, [dr], 1.5, 2.6, -T, True, CHALK, 0))
    if not p.lod:
        courses(p, S, EA + .6, CT, lambda y: max(gl(y), X - BW - .45), lambda y: min(2 * X - gl(y), X + BW + .45), [cote], .9, 1.0, -T, True, proud=0, joint=False, gap=0)
    ys = [-.3, EA + .35, RI + .25, CT]
    for a, b in zip(ys, ys[1:]):
        for f, s in ((lf, -1), (rt, 1)):
            m.face([S.at(f(a), a), S.at(f(b), b), S.at(f(b), b, -T), S.at(f(a), a, -T)], m.tone(ROCK, .05) * .95, n=S.d * s + UP * .3)
    for s in (-1, 1):                   # the coping up the gable, and what lies on it
        a, b = S.at(X + s * (X + .06), EA + .30, -T / 2), S.at(X + s * (BW - .02), RI + .30, -T / 2)
        m.timber(a, b, T + .16, .15, (ROCK[2], ROCK[4]), ch=0)
        m.blanket(b + UP * .09 + np.array([0, 0, -T / 2 - .05]), np.array([0, 0, T + .10]), a - b, .13, nu=1, nv=2, lap=-.15, rag=.03)
        m.block(S.at(X + s * (X + .02), EA + .25, -T / 2), (.42, .50, T + .24), ROCK, cuts=2)
        m.bar(S.at(X + s * (X - .30), 1.25, .16), (.66, 3.1, .42), m.tone(ROCK, .06), S.M, skip="zy", tap=(.94, .62))
        m.snowbox(S.at(X + s * (X - .30), 2.80, .13), (.60, .26), .14, n=5)
        p.wall(S.at(X + s * (X - .30), 1.25, .16), (.66, 3.1, .42), S.M)
        # the cap of the bell gable
        q = [S.at(X, CT + .62, .10), S.at(X + s * (BW + .16), CT - .05, .10), S.at(X + s * (BW + .16), CT - .05, -T - .10), S.at(X, CT + .62, -T - .10)]
        n = unit([s * .67, BW + .16, 0])
        m.face(q, ROCK[3], n=n)
        m.face([v - n * .13 for v in q], ROCK[1] * .6, n=-n)
        m.face([q[0], q[1], q[1] - n * .13, q[0] - UP * .16], ROCK[2], n=S.n)
        m.face([q[3], q[2], q[2] - n * .13, q[3] - UP * .16], ROCK[2], n=-S.n)
        m.face([q[1], q[2], q[2] - n * .13, q[1] - n * .13], ROCK[2], n=(s, 0, 0))
        m.blanket(q[3] + n * .01, q[0] - q[3], q[1] - q[0], .15, nu=2, nv=2, lap=-.03, rag=.06)
    if not p.lod:
        m.face([S.at(X - BW, CT, 0), S.at(X + BW, CT, 0), S.at(X, CT + .52, 0)], ROCK[0], n=S.n)
        m.face([S.at(X - BW, CT, -T), S.at(X + BW, CT, -T), S.at(X, CT + .52, -T)], ROCK[0], n=-S.n)
    trim(p, S, cote, 7.45, T, .13, .05)
    ringcross(p, np.array([0, CT + .55, Z - T / 2]), 1.15, 5)
    trim(p, S, dr, 2.12, T, .24, .09, sill=False)
    # the light over the door
    if p.lod:
        m.face([S.at(x, y, .02) for x, y in outline(dr, 2.12, 2)], WOOD_D[2] * .6, n=S.n)
    else:
        f = [(x, max(y, 2.38)) for x, y in outline(dr, 2.12, 3)[1:-1]]
        m.face([S.at(x, y, -.16) for x, y in f], [mix(P.GLOW_HOT, P.GLOW, (y - 2.3) / .9) for _, y in f], .97, n=S.n)
        for x in (-.26, 0, .26):
            m.timber(S.at(X, 2.36, -.13), S.at(X + x * 1.8, 3.2 - abs(x) * 1.2, -.13), .035, .04, WOOD_D, ch=0, up=S.n, skip="zZ")
        m.bar(S.at(X, 2.33, -.14), (1.46, .13, .16), m.tone(WOOD, .05), S.M)
        p.inside(lambda: m.face([S.at(x, y, -T + .10) for x, y in f], PANE[0], .96, n=-S.n))
    door(p, S, (X - .70, X + .70, FL, 2.26), "Door", WOOD, 96, 0, th=.08, z=-.12)
    m.block((0, .02, Z + .40), (2.0, .22, .72), (ROCK[2], ROCK[4]), cut=.10, cuts=2, sink=True)
    p.wall((0, -.1, Z + .38), (2.0, .40, .84))
    for s0, s1, y0, y1 in ((0, X - .72, -.3, EA + .4), (X + .72, 2 * X, -.3, EA + .4), (X - .72, X + .72, 2.34, EA + .4)):
        p.wall(S.at((s0 + s1) / 2, (y0 + y1) / 2, -T / 2), (s1 - s0, y1 - y0, T), S.M)
    p.lump([S.at(s, y, z) for z in (0, -T) for s, y in ((0, EA + .4), (2 * X, EA + .4), (X - BW, RI + .3), (X + BW, RI + .3))])
    p.wall(S.at(X, (RI + CT + .6) / 2, -T / 2), (2 * BW, CT + .6 - RI, T), S.M)
    # ---- the long walls: the one on the left whole, the one on the right broken down
    L = 2 * Z - T
    for s in (-1, 1):
        S = Side((-X, -Z), (-X, Z - T)) if s < 0 else Side((X, Z - T), (X, -Z))
        spans = [(0, L, EA)] if s < 0 else [(0, 5.3, EA), (5.3, 6.5, 2.45), (6.5, 7.5, 1.75), (7.5, L, 2.7)]
        ws = [(1.9, 1), (4.4, 1), (6.9, 1)] if s < 0 else [(2.0, 1), (4.3, 0)]
        os_ = [ogive(c, .74, 1.15, 1.95, 2.62) for c, _ in ws]
        for i, (a, b, h) in enumerate(spans):
            courses(p, S, -.3, h, lambda y: a, lambda y: b, os_ if i == 0 else (), .62, 1.35, moss=.08, proud=.06)
            p.inside(lambda: courses(p, S, FL, h, lambda y: a, lambda y: b, os_ if i == 0 else (), 1.5, 2.8, -T, True, CHALK, 0, joint=False, gap=0))
            p.wall(S.at((a + b) / 2, (h - .3) / 2, -T / 2), (b - a, h + .3, T), S.M)
            if s > 0 and i:
                m.face([S.at(a, h), S.at(b, h), S.at(b, h, -T), S.at(a, h, -T)], ROCK[4], n=UP)
                m.snowbox(S.at((a + b) / 2, h, -T / 2), (b - a, T), .20, S.M, n=6)
                for e, o in ((a, spans[i - 1][2]), (b, spans[i + 1][2] if i < 3 else 0)):
                    if o < h:
                        m.face([S.at(e, max(o, 0)), S.at(e, h), S.at(e, h, -T), S.at(e, max(o, 0), -T)], ROCK[1], n=S.d * (-1 if e == a else 1))
        m.face([S.at(5.3, 2.45), S.at(5.3, EA), S.at(5.3, EA, -T), S.at(5.3, 2.45, -T)], ROCK[1], n=S.d) if s > 0 else None
        for (c, lit), o in zip(ws, os_):
            lancet(p, S, o, 1.95, bool(lit), T)
        for c in (3.15, 5.65) if s < 0 else (3.15,):
            m.bar(S.at(c, .95, .26), (.52, 2.5, .60), m.tone(ROCK, .06), S.M, skip="zy", tap=(.92, .55))
            m.snowbox(S.at(c, 2.2, .20), (.46, .34), .15, S.M, n=5)
            p.wall(S.at(c, .95, .26), (.52, 2.5, .60), S.M)
    # ---- the far end, and the window
    S = Side((X, -Z), (-X, -Z))
    gb = lambda y: 0.0 if y < EA + .2 else (X - .30) * min(1.0, (y - EA - .2) / (RI + .35 - EA - .2))
    big = ogive(X, 2.15, 1.35, 3.35, 4.95)
    courses(p, S, -.3, RI + .35, lambda y: gb(y), lambda y: 2 * X - gb(y), [big], .60, 1.2, moss=.06, proud=.06)
    p.inside(lambda: courses(p, S, FL, RI + .35, lambda y: gb(y), lambda y: 2 * X - gb(y), [big], 1.3, 2.2, -T, True, CHALK, 0))
    for a, b in ((-.3, EA + .2), (EA + .2, RI + .35)):
        for f, s in ((lambda y: gb(y), -1), (lambda y: 2 * X - gb(y), 1)):
            m.face([S.at(f(a), a), S.at(f(b), b), S.at(f(b), b, -T), S.at(f(a), a, -T)], m.tone(ROCK, .05), n=S.d * s + UP * .3)
    for s in (-1, 1):
        a, b = S.at(X + s * (X + .04), EA + .18, -T / 2), S.at(X + s * .24, RI + .38, -T / 2)
        m.timber(a, b, T + .12, .13, (ROCK[2], ROCK[4]), ch=0)
        m.blanket(b + UP * .08 + np.array([0, 0, -T / 2 - .03]), np.array([0, 0, T + .06]), a - b, .14, nu=1, nv=2, lap=-.1, rag=.03)
    m.block(S.at(X, RI + .46, -T / 2), (.66, .30, T + .12), ROCK, cuts=1)
    m.snowbox(S.at(X, RI + .60, -T / 2), (.6, .5), .16, n=5)
    trim(p, S, big, 3.35, T, .20, .07)
    if p.lod:
        m.face([S.at(x, y, .02) for x, y in outline(big, 3.35, 2)], mix(MID[2], OUTER[0], .3), .9, n=S.n)
    else:
        glass(p, S, big, 3.35, -.18, False, .49)
        p.inside(lambda: glass(p, S, big, 3.35, -.24, True, .97))
    p.wall(S.at(X, (EA + .2) / 2 - .15, -T / 2), (2 * X, EA + .5, T), S.M)
    p.lump([S.at(s, y, z) for z in (0, -T) for s, y in ((0, EA + .2), (2 * X, EA + .2), (X, RI + .5))])
    # ---- roof
    half = X - .02
    roof(p, -Z + T, Z - T, RI, EA, half, .22, snow=.26, tiles=(4, 5), col=SLATE, sides=(0, 1), ice=(0, 8), barge=(False, False), nu=6, rag=.16, rafters=3)
    roof(p, .55, Z - T, RI, EA, half, .22, snow=.26, tiles=(4, 2), col=SLATE, sides=(1, 0), ice=(4, 0), barge=(False, False), nu=3, rag=.16, rafters=2)
    kk = (RI - EA) / half
    n = unit([kk, 1, 0])
    for z, t in ((-.35, 1.0), (-1.45, .62), (-2.55, 1.0), (-3.6, .35)):
        a, b = np.array([half + .1, EA - .05, z]), np.array([.05, RI - .10, z])
        m.timber(a, a + (b - a) * t, .13, .17, WOOD, ch=0, up=n, skip="z")
        if t == 1:
            m.snowstrip(a + n * .08, a + (b - a) * .8 + n * .08, .14, .07, seg=1)
    m.timber((.0, RI - .08, -Z + T), (.0, RI - .08, .6), .16, .22, WOOD_D, ch=0, skip="zZ")
    if not p.lod:
        for i in range(3):              # laths where the slates let go
            t = .16 + i * .2
            a = np.array([half * t, RI - kk * half * t + .09, .60])
            m.timber(a, a - np.array([0, 0, r.uniform(.4, 1.3)]), .05, .05, WOOD, ch=0, up=n)
        for z in (2.2, -.35):           # ties across
            p.inside(lambda: m.timber((-X + T, EA + .12, z), (X - T, EA + .12, z), .18, .22, WOOD, ch=0, skip="zZ"))
    # ---- inside
    p.wall((0, -.12, 0), (2 * X - .3, .56, 2 * Z - .3))
    if not p.lod:
        fz = np.linspace(Z - .02, -Z + T, 9)
        fx = np.array([-X + T, -1.5, -.62, .62, 1.5, X - T])

        def floor():
            m.face([(-X + T - .06, FL - .012, Z), (X - T + .06, FL - .012, Z), (X - T + .06, FL - .012, -Z + T - .06), (-X + T - .06, FL - .012, -Z + T - .06)], P.STONE_DARK * .5, n=UP)
            for i in range(8):
                for j in range(5):
                    if i == 0 and j != 2:
                        continue
                    k = m.tone(SLATE if j != 2 else ROCK, .12) * .85
                    x0, x1, z0, z1 = fx[j] + .015, fx[j + 1] - .015, fz[i] - .015, fz[i + 1] + .015
                    m.face([(x0, FL, z0), (x1, FL, z0), (x1, FL, z1), (x0, FL, z1)], k, n=UP)
        p.inside(floor)

        def pew(x, z, M=E, y=FL):
            c = np.array([x, y, z])
            f = lambda *v: c + M @ np.array(v)
            k = m.tone(WOOD, .08)
            m.bar(f(0, .43, 0), (1.66, .06, .38), k, M, skip="xX")
            m.bar(f(0, .76, .19), (1.66, .34, .05), k * .9, M @ rot("x", 8), skip="xX")
            for s in (-1, 1):
                m.cut([(-.21, 0), (.25, 0), (.27, .98), (.14, 1.0), (-.21, .50)], -.035, .035, m.tone(WOOD_D, .06), M @ rot("y", -90), f(s * .83, 0, 0), ch=0)
        for z in (2.15, 1.0, -.15):
            for s in (-1, 1):
                if s > 0 and z < 0:
                    continue
                p.inside(lambda: pew(s * 1.58, z))
                p.wall((s * 1.72, .5, z + .03), (1.95, .95, .46))
        m.bar((1.72, FL + .26, -.72), (1.66, .06, .40), WOOD[2] * .8, rot("y", 14) @ rot("x", 64), skip="xX")      # one that did not stand it
        m.bar((1.66, FL + .13, -.42), (1.66, .05, .34), WOOD[0] * .8, rot("y", 6) @ rot("x", -18), skip="xX")
        # hymn book left on a seat, and a pair of mittens
        p.inside(lambda: (m.bar((-1.2, FL + .485, 2.12), (.17, .05, .23), RUST_D, rot("y", 20), skip="y"), m.bar((1.35, FL + .48, .98), (.12, .05, .20), RED[1], rot("y", -30), skip="y"), m.bar((1.52, FL + .48, 1.0), (.12, .05, .20), RED[2], rot("y", 12), skip="y")))
        # what came down with the roof
        m.drift((1.7, FL, -2.0), 1.15, 1.7, .62, n=10, y0=-.02)
        m.timber((.55, FL + .10, -1.15), (2.45, 2.35, -2.35), .16, .19, WOOD, snow=.06, ch=0)
        m.timber((.75, FL + .16, -2.75), (2.5, 1.55, -1.75), .13, .16, WOOD_D, snow=.05, ch=0)
        for x, z, s in ((2.1, -3.2, .5), (1.15, -.95, .34)):
            m.block((x, FL + s * .3, z), (s * 1.1, s * .75, s), ROCK, rot("y", r.uniform(0, 90)), cuts=3, sink=True)
        # ---- the bell before the window
        zb, yb = -2.85, 3.12

        def frame_():
            for s in (-1, 1):
                x = s * .98
                m.timber((x, FL, zb), (x, yb + .30, zb), .20, .20, WOOD, ch=0, up=(0, 0, 1), skip="z")
                m.timber((x, FL + .07, zb - .46), (x, FL + .07, zb + .46), .18, .16, WOOD_D, ch=0)
                for e in (-1, 1):
                    m.timber((x, FL + .12, zb + e * .40), (x, 1.35, zb + e * .06), .10, .12, WOOD_D, ch=0, skip="zZ")
                m.timber((x, 2.35, zb), (x * .45, yb + .24, zb), .10, .13, WOOD_D, ch=0, skip="zZ")
            m.timber((-1.35, yb + .36, zb), (1.35, yb + .36, zb), .22, .24, WOOD, ch=.2)
            for x, z, h in ((-.62, .30, .22), (-.46, .42, .14), (.52, .34, .18), (.68, .40, .12)):
                m.lathe([(.035, 0, BONE), (.03, h, BONE)], 4, t=(x, FL, zb + z), shine=.05, cap0=False)
                m.crystal((x, FL + h, zb + z), (x, FL + h + .11, zb + z), .018, 3, (LANTERN, FLAME, FLAME), 1.0, .4)
        p.inside(frame_)
        for s in (-1, 1):
            p.wall((s * .98, 1.6, zb), (.22, 3.3, .22))
            p.wall((s * .98, .45, zb), (.20, .75, .9))
        p.wall((0, yb + .36, zb), (2.7, .24, .24))
        b = p.part("Bell", (0, yb, zb))
        bellbody(b, (0, yb, zb), .92, 10)
        yoke(b, (0, yb, zb), .92)
        b.lathe([(.06, -1.12, IRON), (.08, -1.02), (.02, -.4)], 5, t=(0, yb, zb), col=IRON, shine=.2)
        p.fires += [(np.array([0, 1.0, zb + .4]), 3.6), (np.array([0, 2.6, -Z + .9]), 3.6)]
        p.lump([(1.7 + a * 1.1, y, -2.0 + b_ * 1.6) for a in (-1, 1) for b_ in (-1, 1) for y in (0, FL + .02)] + [(1.75, FL + .55, -2.0), (1.95, FL + .55, -2.3)])
        p.lump([(1.0, FL, -1.5), (1.0, FL, -2.8), (2.55, FL, -1.0), (2.55, FL, -3.0), (2.55, 2.3, -2.4), (2.55, 1.6, -1.75), (1.5, 1.1, -2.1)])
        p.lump([(.95, FL, -.35), (2.5, FL, -.35), (2.5, FL, -1.15), (.95, FL, -1.0), (1.0, .75, -.45), (2.5, .75, -.45), (2.5, .7, -1.05)])
    p.points["Fire"] = (0, .55, -2.45)
    # ---- outside: rubble, drifts, dead grass
    boulders(m, [(3.55, -2.5, .72)] if not p.lod else [(3.55, -2.5, .72)])
    m.drift((-X - 1.05, 0, -.8), .95, 3.2, .55, n=10)
    m.drift((X + .85, 0, 2.4), .8, 1.6, .42, n=8)
    m.timber((3.2, .05, -.6), (4.6, .16, -2.9), .15, .17, WOOD, snow=.07, ch=0)
    for q in ((2.35, .05, Z + .5),):
        m.tuft(q, .5, 5)
    p.lump([(3.55 + a * .4, y, -2.5 + b * .36) for a in (-1, 1) for b in (-1, 1) for y in (-.1, .5)])


def ringcross(p, o, h, n=6):
    """The iron cross in its ring, as on the bell gable of every church round the lake."""
    m = p.m
    ir = mix(IRON, RUST_D, .3)
    m.bar(o + UP * h / 2, (.10, h, .09), ir)
    m.bar(o + UP * h * .62, (h * .62, .10, .09), ir)
    if not p.lod:
        q = [o + np.array([math.cos(t) * h * .2, h * .62 + math.sin(t) * h * .2, 0]) for t in np.arange(7) * PI / 3]
        for a, b in zip(q, q[1:]):
            m.timber(a, b, .06, .07, (ir,), ch=0, up=(0, 0, 1), skip="zZ")
        m.snowstrip(o + UP * (h * .62 + .05) - np.array([h * .30, 0, 0]), o + UP * (h * .62 + .05) + np.array([h * .30, 0, 0]), .10, .05, seg=1)


# ---- the hut on the ice ------------------------------------------------
def fish(m, c, s=1.0, yaw=0):
    """Hung by the tail, frozen as it hung."""
    pl = [(0, -.52), (.085, -.34), (.025, -.06), (.085, .03), (-.085, .03), (-.025, -.06), (-.085, -.34)]
    k = m.tone((lin("#7F90A2"), lin("#A7B0B8")), .1)
    m.cut([(x * s, y * s) for x, y in pl], -.02 * s, .02 * s, k, rot("y", yaw), c, ch=0, side=k * .7)


def fishing_hut(p):
    """It is dragged to where the fish are. One room, one stove, one stool, and a hole in the floor."""
    m = p.m
    X, Z, FL, EA, RI, T = 1.40, 1.25, .30, 2.62, 3.30, .12
    # ---- runners and deck
    for z in (-1.0, 1.0):
        m.timber((-1.75, .13, z), (1.75, .13, z), .13, .17, WOOD_D, ch=0, skip="y")
        m.timber((1.72, .11, z), (2.10, .42, z), .13, .15, WOOD_D, ch=0, up=(-1, 1, 0), skip="z")
    m.planks([(-X - .05, FL, Z + .80), (X + .05, FL, Z + .80), (X + .05, FL, Z - .02), (-X - .05, FL, Z - .02)], 8, GREY_WOOD, gap=.02)
    m.bar((0, FL - .09, Z + .78), (2 * X + .12, .16, .07), WOOD[0], skip="z")
    for s in (-1, 1):
        m.bar((s * (X + .03), FL - .09, .38), (.07, .16, 2 * Z + .82), WOOD[2], skip="zZ")
    m.bar((0, FL - .09, -Z + .02), (2 * X + .12, .16, .07), WOOD[2], skip="ZyYxX")
    p.wall((0, FL / 2 - .05, .40), (2 * X + .1, FL + .1, 2 * Z + .80))
    # ---- walls
    F, R_, B, L_ = Side((-X, Z), (X, Z)), Side((X, Z), (X, -Z)), Side((X, -Z), (-X, -Z)), Side((-X, -Z), (-X, Z))
    dh = (.20, 1.34, FL, FL + 2.13)
    wf, ws = (1.78, 2.42, 1.35, 2.05), (.85, 1.60, 1.30, 2.02)
    red = ("planks", RED, 2.9)
    for S, hs, y1 in ((F, [(*dh, "door"), (*wf, "window")], EA), (R_, [(*ws, "window")], EA), (B, [], EA), (L_, [], EA)):
        wall(p, S.a[[0, 2]], (S.a + S.d * S.L)[[0, 2]], FL, y1, hs, T, red, ("planks", INN, 1.1), reveal=False, outk=dict(dirt=.4))
        for s in (0,):
            m.bar(S.at(s, (FL + EA) / 2, 0), (.13, EA - FL, .13), m.tone(WOOD_D, .05), S.M, skip="yY")
    for S, h in ((F, wf), (R_, ws)):
        pane(p, S, h, 2, 2, .03, WOOD, .06, lit=True)
        p.inside(lambda: m.face(S.quad(h[0] - .04, h[1] + .04, h[2] - .04, h[3] + .04, -T - .004, True), PANE, .96))
    frame_door(p, F, dh, .10, WOOD_D, T, .04)
    if not p.lod:
        for a, n in ((dh[0], F.d), (dh[1], -F.d)):
            m.face([F.at(a, FL), F.at(a, dh[3]), F.at(a, dh[3], -T), F.at(a, FL, -T)], WOOD[2], n=n)
    door(p, F, dh, "Door", (WOOD[0], WOOD[1]), 98, 0, th=.05, z=-T)
    # gables (the ridge runs along x)
    for S, on in ((R_, 1), (L_, 1)):
        gable(p, S, EA, Z, RI - EA, RED, 3.0)
        p.inside(lambda: gable(p, S, EA, Z, RI - EA, INN, 1.2, z=-T, back=True))
    roof(p, -X - .30, X + .30, RI, EA, Z, .30, M=rot("y", 90), th=.07, snow=.22, tiles=(2, 3), col=(lin("#5E7F83"), lin("#6E8C8C"), WOOD_D[0]), ice=(4, 3), nu=3, rag=.12, lap=.04)
    # stovepipe
    sx, sz = -.95, -.80
    m.lathe([(.075, 0, IRON), (.075, 1.15, IRON_D)], 6, t=(sx, 2.55, sz), cap0=False, shine=.3)
    m.lathe([(.075, 1.05, IRON_D), (.15, 1.12, IRON), (.03, 1.30, IRON_L)], 6, t=(sx, 2.62, sz), col=IRON, shine=.3)
    # ---- inside
    hx, hz = .42, -.30

    def room():
        q = [(-X, Z - .02), (X, Z - .02), (X, -Z), (-X, -Z)]
        a, b = .33, .33
        for x0, x1, z0, z1 in ((-X, hx - a, Z, -Z), (hx + a, X, Z, -Z), (hx - a, hx + a, Z, hz + b), (hx - a, hx + a, hz - b, -Z)):
            m.planks([(x0, FL + .004, z0), (x1, FL + .004, z0), (x1, FL + .004, z1), (x0, FL + .004, z1)], max(1, int(round((x1 - x0) * 3))), GREY_WOOD, gap=.02)
        for x, z, l, y in ((hx, hz + b, 2 * a, 0), (hx, hz - b, 2 * a, 0), (hx - a, hz, 2 * b, 90), (hx + a, hz, 2 * b, 90)):
            m.bar((x, FL - .10, z), (l + .06, .26, .06), WOOD_D[1], rot("y", y), skip="y")
        m.face([(hx + x, .03, hz + z) for x, z in ((-a, b), (a, b), (a, -b), (-a, -b))], [ICE_DEEP * .7, ICE_DEEP, ICE, ICE_DEEP], .5, n=UP)
        # stove
        c = np.array([sx, FL, sz])
        m.bar(c + UP * .33, (.44, .50, .40), {**{k: IRON_D * 1.25 for k in "xXzZ"}, "Y": IRON}, skip="y")
        m.face([c + [x, y, .205] for x, y in ((-.13, .20), (.13, .20), (.13, .38), (-.13, .38))], [LANTERN, LANTERN, FLAME, FLAME], 1.0, n=(0, 0, 1))
        m.lathe([(.07, .58, IRON), (.07, 2.5, IRON_D)], 5, t=c, cap0=False, cap1=False)
        # stool, rod over the hole, bucket
        m.lathe([(.17, .40, WOOD[1]), (.17, .45, WOOD[3])], 5, t=(.35, FL, .42))
        for i in range(3):
            t = i * 2.1 + .4
            m.pole([(.35 + math.cos(t) * .17, FL, .42 + math.sin(t) * .17), (.35 + math.cos(t) * .09, FL + .41, .42 + math.sin(t) * .09)], .02, WOOD_D, 3, cap=False)
        m.pole([(1.0, FL + .02, .05), (.46, FL + .75, -.28)], .014, WOOD[1], 3)
        m.pole([(.46, FL + .75, -.28), (.44, .05, -.30)], .004, BONE, 3, cap=False)
        m.bar((.0, 1.95, -Z + T + .11), (1.3, .04, .20), WOOD[1], skip="z")
        for x, h, k in ((.32, .20, BRASS),):
            m.lathe([(.05, 0, k * .8), (.05, h, k)], 5, t=(x, 1.97, -Z + T + .11), cap0=False)
    p.inside(room)
    p.fires += [(np.array([sx + .1, .75, sz + .5]), 1.9), (np.array([.2, 1.9, .3]), 1.7)]
    if not p.lod:
        m.lantern((.35, 2.72, .35), .8)
    p.wall((sx, FL + .5, sz), (.46, 1.1, .42))
    p.points["Fire"] = (sx, FL + .32, sz + .24)
    p.points["Hole"] = (hx, .03, hz)
    # ---- what stands about outside: rack, crate, auger, flag
    for z in (-.55, .75):
        for s in (-1, 1):
            m.timber((2.75 + s * .34, -.05, z), (2.75 - s * .05, 1.98, z), .07, .08, WOOD, ch=0, up=(0, 0, 1), skip="z")
        p.lump([(2.75 + s * .36, 0, z + e) for s in (-1, 1) for e in (-.06, .06)] + [(2.75 + s * .06, 1.98, z + e) for s in (-1, 1) for e in (-.06, .06)])
    m.timber((2.75, 1.90, -.80), (2.75, 1.90, 1.0), .07, .07, WOOD, ch=0)
    if not p.lod:
        for z, s in ((-.22, 1.0), (.25, 1.15)):
            fish(m, (2.75, 1.82, z), s, 90 + m.r.uniform(-25, 25))
        m.pole([(-1.62, 0, 1.55), (-1.50, 1.05, 1.30)], .022, IRON_L, 3)
        for i in range(4):
            y = .12 + i * .13
            a = i * 1.6
            m.face([(-1.61 + .012 * i * 1.0, y, 1.53 - .03 * i), (-1.61 + math.cos(a) * .10, y + .03, 1.53 + math.sin(a) * .10), (-1.61 + math.cos(a + 1.4) * .10, y + .09, 1.53 + math.sin(a + 1.4) * .10)], IRON_L, n=UP)
        m.bar((-1.50, 1.07, 1.30), (.34, .04, .04), WOOD[1], rot("y", 30), skip="yzZ")
    crate(m, (X - .28, FL, Z + .42), .42, 12, .05)
    p.wall((X - .28, FL + .21, Z + .42), (.46, .44, .46), rot("y", 12))
    m.pole([(X + .08, .3, -Z - .06), (X + .10, 4.15, -Z - .10)], [.035, .022], WOOD, 4)
    m.pennant((X + .10, 3.95, -Z - .10), .85, .30, -20, RUST)
    m.drift((-X - .55, 0, -.35), .5, 1.2, .32, n=6)


# ---- the stable --------------------------------------------------------
def antlers(m, c, s=1.0):
    for e in (-1, 1):
        q = [np.asarray(c, float) + np.array([e * x, y, z]) * s for x, y, z in ((.05, 0, .05), (.38, .12, .12), (.70, .42, .10), (.74, .92, .0))]
        k = [BONE_D, BONE_D, mix(BONE, BONE_D, .4), BONE]
        m.pole(q, [.055 * s, .05 * s, .04 * s, .012 * s], k, 4)
        if m.lod:
            continue
        for a, b in (((.36, .11, .12), (.34, .46, .24)), ((.58, .30, .11), (.95, .40, .20)), ((.72, .60, .06), (1.02, .84, .06)), ((.55, .27, .11), (.50, .62, .16))):
            m.pole([np.asarray(c, float) + np.array([e * v[0], v[1], v[2]]) * s for v in (a, b)], [.034 * s, .008 * s], [BONE_D, BONE], 3)


def turf(p, o, u, v, th=.16, nu=6, nv=3, snow=((0, .5), (.74, .97))):
    """A roof that grows: sod, its ragged edge, and the snow that has stayed on it. snow: bands from ridge (0) to eave (1)."""
    m, r = p.m, p.m.r
    o, u, v = [np.asarray(q, float) for q in (o, u, v)]
    n = unit(np.cross(v, u))
    n = n if n[1] > 0 else -n
    if p.lod:
        nu, nv = 2, 2
    G = [[o + u * i / nu + v * (j / nv + (r.uniform(-.02, .05) if j == nv else 0)) + n * th * r.uniform(.75, 1.25) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            c = [m.tone(MOSS, .16) for _ in range(4)]
            m.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], c, n=n)
        a, b = o + u * i / nu + v, o + u * (i + 1) / nu + v
        m.face([G[i][nv], G[i + 1][nv], b - n * .05, a - n * .05], [MOSS[2], MOSS[2], EARTH, EARTH], n=unit(v))
        if not p.lod:
            for k in range(2):
                q = a + (b - a) * r.uniform(.1, .9) + n * th
                m.face([q - u / nu * .10, q + u / nu * .12, q + unit(v) * .16 - UP * r.uniform(.05, .18)], m.tone(MOSS, .2), n=n + unit(v))
    for i in (0, nu):
        for j in range(nv):
            a, b = o + u * i / nu + v * j / nv, o + u * i / nu + v * (j + 1) / nv
            m.face([G[i][j], G[i][j + 1], b, a], [MOSS[2], MOSS[2], EARTH, EARTH], n=u * (1 if i else -1))
    for a, b in snow:
        m.blanket(o + v * a + n * th * 1.05, u, v * (b - a), .15, nu=5, nv=2 if a == 0 else 1, lap=0, rag=.24 if a == 0 else .10, fray=.35 if a else 0)


def bale(m, c, s=(1.0, .46, .52), yaw=0, snow=0.0):
    M = rot("y", yaw)
    c = np.asarray(c, float)
    k = m.tone((STRAW, STRAW * .85), .08)
    m.bar(c + UP * s[1] / 2, s, {"Y": np.minimum(k * 1.12, 1), "x": k * .75, "X": k * .8, "z": k * .88, "Z": k * .95}, M, skip="y", tap=(.97, .95))
    if not m.lod:
        for x in (-.26, .26):
            m.bar(c + UP * s[1] / 2 + M @ np.array([x * s[0], 0, 0]), (.03, s[1] * 1.02, s[2] * 1.02), WOOD_D[1], M, skip="yxX")
    if snow:
        m.snowbox(c + UP * s[1], (s[0] * .9, s[2] * .9), snow, M, n=6)


def stable(p):
    """Reindeer sleep here. Open to the south, boarded against the wind, hay up to the rafters."""
    m = p.m
    r = m.r
    X, Z, EA, RI = 3.3, 2.5, 2.55, 4.55
    k = (RI - EA) / X
    # ---- posts and frame
    for x in (-X, 0, X):
        for z in (Z, 0, -Z):
            if x == 0 and z > -Z or p.lod and z == 0:
                continue
            m.timber((x, -.1, z), (x, EA, z), .22, .22, WOOD, ch=.2 if z == Z else 0, up=(0, 0, 1), skip="zZ")
            p.wall((x, EA / 2, z), (.24, EA, .24))
    for s in (-1, 1):
        m.timber((s * X, EA + .02, -Z - .35), (s * X, EA + .02, Z + .45), .22, .24, WOOD, ch=0)
        if p.lod:
            continue
        m.timber((s * X, 1.75, Z), (s * (X - .85), EA + .02, Z), .13, .15, WOOD_D, ch=0, skip="zZ")
        m.timber((s * X, 1.75, Z - .05), (s * X, EA - .05, Z - .85), .13, .15, WOOD_D, ch=0, skip="zZ")
    for z in (Z, 0, -Z) if not p.lod else (Z,):
        m.timber((-X, EA + .05, z), (X, EA + .05, z), .20, .24, WOOD, ch=0, skip="zZ")
        m.timber((0, EA + .1, z), (0, RI - .1, z), .18, .18, WOOD_D, ch=0, up=(0, 0, 1), skip="zZ")
        for s in (-1, 1) if z == Z else ():
            m.timber((s * 1.55, EA + .12, z), (s * .12, RI - .55, z), .12, .14, WOOD_D, ch=0, skip="zZ")
    # ---- walls: the back and the left boarded, the right only as high as a deer's back
    Bk, Lf, Rt = Side((X, -Z), (-X, -Z)), Side((-X, -Z), (-X, Z)), Side((X, Z), (X, -Z))
    wall(p, (X, -Z), (-X, -Z), -.1, EA, (), .10, ("planks", WOOD, 2.6), ("planks", WOOD_D, 1.6), outk=dict(dirt=.4))
    wall(p, (-X, -Z), (-X, Z), -.1, EA, (), .10, ("planks", WOOD, 2.6), ("planks", WOOD_D, 1.6), outk=dict(dirt=.4))
    gable(p, Bk, EA, X, RI - EA, WOOD, 2.2)
    p.inside(lambda: gable(p, Bk, EA, X, RI - EA, WOOD_D, 1.4, z=-.10, back=True))
    wall(p, (X, 0), (X, -Z), -.1, EA, (), .10, ("planks", WOOD, 2.6), ("planks", WOOD_D, 1.6))
    # ---- roof
    zb, zf = -Z - .45, Z + .70
    for s in (-1, 1):
        o, u, v = np.array([0, RI, zb]), np.array([0, 0, zf - zb]), np.array([s * (X + .55), -k * (X + .55), 0])
        n = unit([s * k, 1, 0])
        q = [o - n * .03, o + u - n * .03, o + u + v - n * .03, o + v - n * .03]
        if not p.lod:
            p.inside(lambda: m.planks([q[3], q[2], q[1], q[0]] if s > 0 else [q[2], q[3], q[0], q[1]], 6, WOOD_D, dirt=0))
        else:
            m.face(q, WOOD_D[2] * .7, n=-n)
        turf(p, o, u, v, snow=((0, .46), (.80, .98)) if s > 0 else ((0, .62),))
        for z in (zb, zf):
            e = np.array([0, 0, .04 if z > 0 else -.04])
            m.timber(o * [1, 1, 0] + [0, .10, z] + e, o * [1, 1, 0] + v + [0, .02, z] + e, .10, .30, WOOD, ch=0 if z < 0 else .2, up=n)
        if not p.lod:
            for z in (-1.3, 1.3):
                p.inside(lambda: m.timber((s * .05, RI - .13, z), (s * X, EA + .05, z), .11, .14, WOOD, ch=0, up=n, skip="zZ"))
        m.icicles((s * (X + .57), EA - k * .55, zb + .3), (s * (X + .57), EA - k * .55, zf - .3), 6, .15, .5, .04)
        c = o + u / 2 + v / 2 + n * .05
        p.wall(c, (np.linalg.norm(v), .24, zf - zb), np.stack([unit(v), n, np.cross(unit(v), n)], 1))
        m.timber((-s * .10, RI - .05, zf + .05), (s * .62, RI + .72, zf + .05), .13, .20, WOOD, ch=.2, up=(0, 0, 1))
    p.lump([(x, y, z) for z in (-Z, -Z + .1) for x, y in ((-X, EA), (X, EA), (0, RI))])
    antlers(m, (0, RI - .42, zf + .14), 1.25)
    if not p.lod:
        m.block((0, RI - .46, zf + .12), (.26, .34, .18), BONE_D, cuts=2)
    # ---- the light, hung where the boy can reach it
    m.pole([(0, EA + 1.0, Z + .02), (0, EA + .98, Z + .46)], .022, IRON, 3) if not p.lod else None
    m.lantern((0, EA + .97, Z + .44), 1.15)
    p.points["Lantern"] = (0, EA + .97 - .34, Z + .44)
    # ---- rails across the front, a gap to walk in by
    rail(p, (-X, 0, Z + .02), (-1.15, 0, Z + .02), 1.10, 2, 2, WOOD, .11, .06, ends=(False, True))
    rail(p, (X, 0, Z - .1), (X, 0, .1), 1.15, 2, 2, WOOD, .11, .05, ends=(False, False))
    # ---- lean-to of ochre cloth, bales under it
    xo = X + 2.35
    for z in (-1.0, Z - .1):
        m.timber((xo, -.1, z), (xo, 1.95, z), .13, .13, WOOD, ch=0, up=(0, 0, 1), skip="z")
        p.wall((xo, 1.0, z), (.16, 2.0, .16))
    m.timber((xo, 1.90, -1.2), (xo, 1.90, Z + .1), .10, .12, WOOD, ch=0)
    ns, nt = (4, 3) if not p.lod else (1, 1)
    f = lambda i, j: np.array([X + .1 + (xo + .22 - X - .1) * i / ns, 2.40 + (1.96 - 2.40) * i / ns - .17 * math.sin(PI * i / ns) * (.5 + math.sin(PI * j / nt)) - (.16 if i == ns else 0) * (1 + .5 * math.cos(PI * j)), -1.25 + (Z + 1.35) * j / nt])
    for i in range(ns):
        for j in range(nt):
            c = m.tone(OCHRE, .07)
            m.two([f(i, j), f(i + 1, j), f(i + 1, j + 1), f(i, j + 1)] if f(0, 0)[2] > f(0, 1)[2] else [f(i, j), f(i, j + 1), f(i + 1, j + 1), f(i + 1, j)], c, c * .62)
    if not p.lod:
        m.snowcap([f(1, 1) + UP * .01, f(1, 2) + UP * .01, f(2.6, 2.2) + UP * .02, f(3, 1.3) + UP * .02, f(2, .6) + UP * .02], .10)
    for q, y, s_ in (((X + .75, 0, .1), 4, .06), ((X + .80, 0, -.55), -5, 0), ((X + .78, .46, -.24), 9, 0), ((X + .85, 0, 1.0), 84, .06))[:2 if p.lod else 4]:
        bale(m, q, yaw=y, snow=s_)
    p.wall((X + .78, .23, -.23), (1.05, .46, 1.24))
    p.wall((X + .78, .69, -.24), (1.0, .46, .52), rot("y", 9))
    p.wall((X + .85, .23, 1.0), (.54, .46, 1.02))
    # ---- inside
    if not p.lod:
        def room():
            gx, gz = np.linspace(-X, X, 9), np.linspace(-Z, Z + .1, 7)      # trodden earth, and the straw they lie on
            V = [[(np.array([x + (r.uniform(-.2, .2) if 0 < i < 8 else 0), .02 + (r.uniform(0, .05) if 0 < i < 8 and 0 < j < 6 else 0), z + (r.uniform(-.2, .2) if 0 < j < 6 else 0)]), mix(EARTH * 1.3, STRAW * .85, np.clip(1.25 - math.hypot(abs(x) - 1.8, (z + .9) * .8) * .75 + r.uniform(-.3, .3), .05, 1))) for j, z in enumerate(gz)] for i, x in enumerate(gx)]
            for i in range(8):
                for j in range(6):
                    q = [V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]
                    m.face([v[0] for v in q], [v[1] for v in q], n=UP)
            for _ in range(16):
                a, t = np.array([r.uniform(-2.6, 2.6), .075, r.uniform(-1.8, 2.1)]), r.uniform(0, 6.3)
                d = np.array([math.cos(t), 0, math.sin(t)])
                m.face([a, a + d * .34, a + d * .30 + np.array([-d[2], 0, d[0]]) * .035], STRAW, n=UP)
            # the hay is up under the roof
            m.planks([(-X, EA + .18, -.55), (X, EA + .18, -.55), (X, EA + .18, -Z), (-X, EA + .18, -Z)], 9, WOOD, gap=.03)
            m.planks([(-X, EA + .16, -Z), (X, EA + .16, -Z), (X, EA + .16, -.55), (-X, EA + .16, -.55)], 7, WOOD_D, gap=.02)
            m.timber((-X, EA + .10, -.55), (X, EA + .10, -.55), .14, .20, WOOD, ch=0, skip="zZ")
            for cx, w, h in ((-1.35, 1.2, .95), (.9, 1.5, 1.15)):
                m.hull([(cx + w * a * (1 - .5 * b), EA + .18 + h * b * r.uniform(.8, 1.1), z) for a in (-1, -.4, .5, 1) for b in (0, 1) for z in (-Z + .1, -.75 - .45 * b)], lambda n, c: np.minimum(m.tone((STRAW, STRAW * .85), .08) * (.9 + .15 * n[1]), 1))
            for x in (1.62, 2.12):
                m.timber((x, 0, .12), (x, EA + .75, -.50), .06, .08, WOOD, ch=0, up=(1, 0, 0), skip="z")
            for i in range(8):
                t = (i + .7) / 9
                m.bar((1.87, (EA + .75) * t, .12 - .62 * t), (.48, .05, .05), WOOD[3], skip="xX")
            m.lantern((0, 1.52, -.20), .9)
            # stall between the two
            for y in (.55, .95, 1.32):
                m.timber((0, y, -Z + .1), (0, y, -.35), .06, .15, WOOD, ch=0, skip="z")
            m.timber((0, 0, -.35), (0, 1.55, -.35), .16, .16, WOOD, ch=0, up=(0, 0, 1), skip="z")
            # manger and hay
            for s in (-1, 1):
                x = s * 1.7
                m.bar((x, .72, -Z + .32), (1.7, .34, .05), WOOD[1], rot("x", 14))
                m.bar((x - .8, .45, -Z + .24), (.08, .9, .36), WOOD_D[0], skip="yz")
                m.bar((x + .8, .45, -Z + .24), (.08, .9, .36), WOOD_D[0], skip="yz")
                m.hull([(x + a, y, -Z + z) for a, y, z in ((-.75, .72, .12), (.75, .72, .12), (-.7, .75, .34), (.7, .75, .34), (-.4, 1.05, .16), (.3, 1.12, .18), (.05, 1.0, .34))], STRAW * .95)
            bale(m, (-X + .45, 0, .9), yaw=90)
            bale(m, (-X + .47, 0, 1.75), yaw=86)
            bale(m, (-X + .45, .46, 1.3), yaw=94)
            # harness, blanket, bucket
            for i, x in enumerate((-.7, .75)):
                m.lathe([(.20, -.025), (.20, .025)], 7, rot("x", 90) @ rot("z", 0), (x, 1.75, -Z + .16), col=RUST_D, cap0=False, cap1=False)
            m.bar((0, 1.24, -1.25), (.12, .34, .75), RUST, skip="y")
            m.bar((0, 1.13, -1.25), (.125, .06, .752), BONE, skip="yY")
            m.lathe([(.12, 0, WOOD_D[0]), (.16, .28, WOOD[1])], 7, t=(-1.15, .02, .65), cap1=False)
            m.face([(-1.15 + math.cos(t) * .145, .24, .65 - math.sin(t) * .145) for t in np.arange(7) * 2 * PI / 7], ICE, n=UP)
        p.inside(room)
    p.fires += [(np.array([0, 2.4, Z - .3]), 4.2), (np.array([0, 1.4, .2]), 4.2)]
    p.lump([(x, y, z) for x in (1.58, 2.16) for y, z in ((0, .16), (0, .02), (EA + .7, -.54), (EA + .7, -.40))])
    p.wall((0, EA + .1, (-Z - .55) / 2), (2 * X, .2, Z - .55))
    p.wall((0, .8, -1.45), (.16, 1.6, 2.2))
    for s in (-1, 1):
        p.wall((s * 1.7, .5, -Z + .25), (1.72, 1.1, .42))
    p.wall((-X + .45, .23, 1.32), (.56, .46, 1.9))
    p.wall((-X + .45, .69, 1.3), (.54, .46, 1.0))
    # ---- outside
    m.pole([(-X - .12, 0, -Z - .12), (-X - .15, 5.3, -Z - .15)], [.05, .03], WOOD, 4)
    m.pennant((-X - .15, 5.05, -Z - .15), 1.15, .38, 25, RUST)
    m.drift((-X - .75, 0, .1), .7, 2.4, .55, n=9)
    m.drift((0, 0, -Z - .7), 2.9, .65, .48, n=9)
    m.drift((-2.3, 0, Z + .75), 1.1, .6, .26, n=7)
    m.tuft((-1.25, .05, Z + .6), .5, 5)
    m.tuft((xo + .3, 0, .5), .5, 5)


# ---- the dock ----------------------------------------------------------
def dock(p):
    """Runs out along +Z. The land end has a drift to walk up; the lamp is for whoever is still out."""
    m = p.m
    r = m.r
    W, Z0, Z1, Y = 1.05, -3.9, 3.9, .62
    n = 15 if not p.lod else 3
    z = np.linspace(Z0, Z1, n + 1)
    for i in range(n):
        k = m.tone(GREY_WOOD if i % 4 else WOOD, .10)
        a = r.uniform(-.07, .07)
        m.bar((a, Y - .035, (z[i] + z[i + 1]) / 2), (2 * W + .2, .07, z[i + 1] - z[i] - (.03 if not p.lod else 0)), {"Y": k * 1.1, "x": mix(k, EDGE, .3), "X": mix(k, EDGE, .3), "z": k * .55, "Z": k * .7}, rot("y", r.uniform(-1.2, 1.2)), skip="yz" if i else "y")
    m.face([(-W, Y - .08, Z0), (W, Y - .08, Z0), (W, Y - .08, Z1), (-W, Y - .08, Z1)], WOOD_D[2] * .5, n=-UP)
    p.wall((0, Y - .15, 0), (2 * W + .2, .30, Z1 - Z0))
    for s in (-1, 1):
        m.timber((s * (W - .02), Y - .19, Z0), (s * (W - .02), Y - .19, Z1), .12, .22, WOOD_D, ch=0)
        for i, zz in enumerate((-3.5, -1.2, 1.25, 3.65)):
            h = Y + (.50 + r.uniform(-.06, .2)) if not (s < 0 and i == 1) else 0
            x = s * (W + .13)
            if not h:
                continue
            m.pole([(x + s * .05, -.4, zz), (x, h, zz)], [.115, .10], WOOD, 6)
            m.lathe([(.125, h - .03, SNOW_LOW), (.10, h + .06, SNOW), (.02, h + .10)], 5, t=(x, 0, zz), shine=.03, cap0=False)
            p.lump([(x + a, y, zz + b) for a in (-.1, .1) for b in (-.1, .1) for y in (-.2, h)])
            if not p.lod:       # ice where the water stood last
                m.lathe([(.20, -.05, ICE_DEEP), (.15, .10, ICE_PALE)], 5, t=(x + s * .04, 0, zz), shine=.1, cap0=False, cap1=False)
    # the lamp mast
    x, zz = -W - .13, -1.2
    m.pole([(x, -.4, zz), (x - .02, 3.75, zz)], [.13, .085], WOOD, 6)
    p.wall((x, 1.8, zz), (.22, 4.0, .22))
    m.timber((x - .05, 3.15, zz), (x + .80, 3.15, zz), .09, .10, WOOD, snow=.05, ch=0)
    m.timber((x + .04, 2.70, zz), (x + .45, 3.10, zz), .06, .08, WOOD_D, ch=0, skip="zZ")
    m.lantern((x + .68, 3.10, zz), 1.25)
    p.points["Lantern"] = (x + .68, 3.10 - .37, zz)
    m.pennant((x, 3.55, zz), 1.15, .36, 150, RUST)
    if not p.lod:
        rope = lambda a, b, d=.22: m.pole([a, (np.asarray(a) + b) / 2 - UP * d, b], .022, STRAW * .75, 3, cap=False)
        rope(np.array([x, 1.35, zz]), np.array([x, .95, -3.5]))
        rope(np.array([W + .13, .98, 1.25]), np.array([W + .13, 1.0, 3.65]))
        for i in range(2):      # coil
            m.lathe([(.24 - .03 * i, .0, STRAW * .65), (.25 - .03 * i, .07, STRAW * .85)], 8, t=(.62, Y + .06 * i, 3.05), cap0=False)
        m.pole([(.62, Y + .12, 3.05), (W + .05, Y + .32, 3.4), (W + .13, Y + .3, 3.65)], .022, STRAW * .75, 3, cap=False)
    barrel(m, (.72, Y, -2.55), .28, .72)
    crate(m, (.70, Y, -1.80), .52, 9, .07, fine=False)
    p.wall((.71, Y + .33, -2.18), (.62, .72, 1.3))
    # snow it has kept, and the way up
    for zc, w in ((2.2, .9), (.2, .7), (-1.0, .6)):
        m.snowbox((-.62 if zc != .2 else .75, Y, zc), (w, 1.1), .07, n=6)
    snowramp(p, (0, Y, Z0 + .03), (0, 0, Z0 - 2.3), 1.9)
    boulders(m, [(-1.75, -4.4, .8), (1.85, -4.6, .62)])
    for q, s in (((-1.75, 0, -4.4), .40), ((1.85, 0, -4.6), .3)):
        p.lump([(q[0] + a * s, y, q[2] + b * s) for a in (-1, 1) for b in (-1, 1) for y in (-.1, s * 1.2)])
    for a, b, s in ((2.0, .6, .7), (-1.9, 2.6, .8), (.4, 5.0, .9)) if not p.lod else ():
        m.face([(a + math.cos(t) * s * r.uniform(.7, 1.1), .05, b - math.sin(t) * s * .7 * r.uniform(.7, 1.1)) for t in np.arange(6) * PI / 3], [ICE_PALE] * 6, n=UP)


def spandrel(p, x, s, y0, zn, hs, top, low, h=.52, w=1.05):
    """The side of the bridge: level courses, cut to the arch below and to the road above."""
    m, r = p.m, p.m.r
    put = lambda z, y, o=0.0: np.array([x + s * o, y, z])
    N = (s, 0, 0)
    under = lambda z: low(z) if abs(z) < hs else y0
    cs = sorted({round(float(v), 4) for v in np.concatenate([np.linspace(-zn, zn, 5 if p.lod else 13), [-hs, hs]])})
    for a, b in zip(cs, cs[1:]):            # dark joints behind
        md = (a + b) / 2
        la, lb = (y0, y0) if abs(md) > hs else (low(a), low(b))
        k = P.STONE_DARK * .5 if not p.lod else m.tone(ROCK, .06)
        m.face([put(a, la, -.012), put(b, lb, -.012), put(b, top(b), -.012), put(a, top(a), -.012)], k, n=N)
    if p.lod:
        return
    y, i = y0, 0
    while y < top(0):
        y1 = y + h * r.uniform(.86, 1.12)
        z = -zn - (w * .5 if i % 2 else 0)
        while z < zn:
            z1 = z + w * r.uniform(.75, 1.3)
            a, b = max(z, -zn), min(z1, zn)
            for e in (-hs, hs):             # a stone ends where the foot begins
                if a < e < b and y < low(hs):
                    a, b = (a, e) if e < 0 else (e, b)
            z = z1
            md = (a + b) / 2
            if b - a < .06 or (abs(md) < hs and y1 < low(a) and y1 < low(b)):
                continue
            q = [(a, y), (b, y), (b, y1), (a, y1)]
            big_ = 50
            q = clip(q, [(a - big_ * 0 - 1, top(a) + (top(a) - top(b)) / (b - a)), (a - 1, -big_), (b + 1, -big_), (b + 1, top(b) + (top(b) - top(a)) / (b - a))])
            if len(q) > 2 and abs(md) < hs:
                q = clip(q, [(a - 1, low(a) + (low(a) - low(b)) / (b - a)), (b + 1, low(b) + (low(b) - low(a)) / (b - a)), (b + 1, big_), (a - 1, big_)])
            if len(q) < 3 or area(q) < .02:
                continue
            c = np.mean(q, 0)
            g = 1 - .022 / math.sqrt(area(q))
            q = [c + (np.asarray(v) - c) * g for v in q]
            k = m.tone(ROCK, .10)
            if r.random() < .15:
                k = mix(k, m.tone(MOSS), .55)
            m.face([put(*v) for v in q], [k * (.9 + .14 * (v[1] - y) / (y1 - y)) for v in q], n=N)
        y, i = y1, i + 1


# ---- the bridge --------------------------------------------------------
def stone_bridge(p):
    """Spans 14 m along z, from bank to bank at y = 0; its feet stand 2.6 m lower. Older than the road that uses it."""
    m = p.m
    r = m.r
    W, HS, EN, FT = 1.75, 7.0, 9.6, -2.6
    ri, sp = 2.85, -1.55                    # the arch: rise, springing
    R = (HS ** 2 + ri ** 2) / (2 * ri)
    yc = sp + ri - R
    arc = lambda z, e=0.0: yc + math.sqrt(max((R + e) ** 2 - z * z, 0))
    top = lambda z: 1.98 * (1 - min(1.0, abs(z) / EN) ** 2)
    D = .50                                 # depth of the arch stones
    a1 = math.asin(HS / R)
    for s in (-1, 1):
        spandrel(p, s * W, s, FT, EN, HS, top, lambda z: arc(z, D) - .06)
        n = 15 if not p.lod else 5          # the ring of the arch
        t = np.linspace(-a1, a1, n + 1)
        for i in range(n):
            q = [np.array([s * (W + .07), yc + (R + d) * math.cos(b), (R + d) * math.sin(b)]) for b, d in ((t[i], 0), (t[i + 1], 0), (t[i + 1], D + (.10 if i % 2 else 0)), (t[i], D + (.10 if i % 2 else 0)))]
            k = m.tone(ROCK, .10) * 1.08
            m.face([v if j in (2, 3) else v for j, v in enumerate(q)], [k * .9, k * .9, k * 1.08, k * 1.08], n=(s, 0, 0))
            if not p.lod:
                g_ = np.array([s * .07, 0, 0])
                m.face([q[3], q[2], q[2] - g_, q[3] - g_], np.minimum(k * 1.2, 1), n=(0, 1, 0))
                m.face([q[1], q[2], q[2] - g_, q[1] - g_], k * .5, n=(0, 0, 1)) if i % 2 == 0 else None
    n = 11 if not p.lod else 5
    t = np.linspace(-a1, a1, n + 1)
    for i in range(n):                      # its underside
        k = m.tone(ROCK, .10) * .62
        m.face([(x, yc + R * math.cos(b), R * math.sin(b)) for x, b in ((-W - .07, t[i]), (W + .07, t[i]), (W + .07, t[i + 1]), (-W - .07, t[i + 1]))], k, n=(0, -1, -(t[i] + t[i + 1])))
    for e in (-1, 1):                       # feet
        m.face([(-W, FT, e * HS), (W, FT, e * HS), (W, sp, e * HS), (-W, sp, e * HS)], [ROCK[1] * .5] * 2 + [ROCK[1] * .7] * 2, n=(0, 0, -e))
        m.face([(-W, FT, e * EN), (W, FT, e * EN), (W, 0, e * EN), (-W, 0, e * EN)], ROCK[1] * .8, n=(0, 0, e))
    # ---- the way across: worn stones down the middle, snow along the walls
    ns = 14 if not p.lod else 6
    zz = np.linspace(-EN, EN, ns + 1)
    xs = [-W + .32, -.62 + r.uniform(-.1, .1), .05, .66, W - .32]
    for i in range(ns):
        z0, z1 = zz[i], zz[i + 1]
        if p.lod:
            m.face([(-W, top(z0), z0), (W, top(z0), z0), (W, top(z1), z1), (-W, top(z1), z1)], SNOW, n=UP)
            continue
        for j in (1, 2):
            k = m.tone(ROCK, .10)
            g = .015
            j0, j1 = [xs[q] + ((.14 if i % 2 else -.10) if q == 2 else 0) for q in (j, j + 1)]
            m.face([(j0 + g, top(z0), z0 + g), (j1 - g, top(z0), z0 + g), (j1 - g, top(z1), z1 - g), (j0 + g, top(z1), z1 - g)], k, n=UP)
        m.face([(xs[1], top(z0) - .015, z0), (xs[3], top(z0) - .015, z0), (xs[3], top(z1) - .015, z1), (xs[1], top(z1) - .015, z1)], P.STONE_DARK * .5, n=UP)
    if not p.lod:                           # the two banks of snow
        for s in (-1, 1):
            ed = [s * (.50 + r.uniform(-.14, .10)) for _ in range(ns + 1)]
            hh = [r.uniform(.10, .24) for _ in range(ns + 1)]
            for i in range(ns):
                a, b = i, i + 1
                P0 = lambda i: [np.array([ed[i], top(zz[i]) + .004, zz[i]]), np.array([ed[i] + s * .30, top(zz[i]) + hh[i] * .75, zz[i]]), np.array([s * (W - .30), top(zz[i]) + hh[i] * 1.3, zz[i]])]
                u, v = P0(a), P0(b)
                for j in range(2):
                    c = [mix(SNOW, SNOW_SIDE, (.35 if j == 0 else 0) + r.uniform(0, .1)) for _ in range(4)]
                    m.face([u[j], u[j + 1], v[j + 1], v[j]], c, n=UP)
    # ---- walls along it, with pillars
    np_ = 7 if not p.lod else 1
    for s in (-1, 1):
        x = s * (W - .15)
        for e in (-1, 1):
            zs = np.linspace(0, EN, np_ + 1) * e
            for i in range(np_):
                a, b = zs[i], zs[i + 1]
                ha, hb = .72 + r.uniform(-.05, .05), .72 + r.uniform(-.05, .05)
                if s > 0 and e < 0 and i == 4 and not p.lod:
                    ha, hb = .42, .22       # a piece that has gone over
                k = m.tone(ROCK, .10)
                g = 0
                q = lambda dx, z, h: np.array([x + dx, top(z) + h, z])
                m.face([q(s * .15, a + g, -.12), q(s * .15, b - g, -.12), q(s * .15, b - g, hb), q(s * .15, a + g, ha)], [k * .88] * 2 + [k * 1.05] * 2, n=(s, 0, 0))
                m.face([q(-s * .15, a + g, 0), q(-s * .15, b - g, 0), q(-s * .15, b - g, hb), q(-s * .15, a + g, ha)], [k * .8] * 2 + [k] * 2, n=(-s, 0, 0))
                m.face([q(s * .15, a + g, ha), q(s * .15, b - g, hb), q(-s * .15, b - g, hb), q(-s * .15, a + g, ha)], k * 1.12, n=UP)
                if abs(ha - hb) > .1 and not p.lod:
                    for zq, h0 in ((a, ha), (b, hb)):
                        m.face([q(s * .15, zq, h0), q(-s * .15, zq, h0), q(-s * .15, zq, .72), q(s * .15, zq, .72)], ROCK[1] * .8, n=(0, 0, (a + b) / 2 - zq))
                if r.random() < .8 or p.lod:
                    m.snowstrip(q(0, a, ha - .01), q(0, b, hb - .01), .30, .12, seg=1)
                p.lump([q(d, z, h) for d in (-.15, .15) for z in (a, b) for h in (-.2, .74)])
        for zq in (-EN + .1, -4.3, 4.3, EN - .1):
            h = 1.22 if abs(zq) > 5 else 1.05
            y = top(zq)
            m.bar((x + s * .04, y + h / 2 - .2, zq), (.52, h + .4, .56), {**{c: m.tone(ROCK, .06) for c in "xXzZ"}, "Y": ROCK[2]}, skip="yY", tap=(.94, .94))
            m.bar((x + s * .04, y + h + .05, zq), (.62, .15, .66), m.tone((ROCK[2], ROCK[4]), .05))
            m.snowbox((x + s * .04, y + h + .12, zq), (.58, .62), .20, n=6)
            p.wall((x + s * .04, y + h / 2, zq), (.54, h + .3, .58))
        for zq in (-4.3, 4.3):              # cloth of whoever keeps the road
            m.banner((s * (W + .14), top(zq) + .55, zq), .72, 1.95, 90 * s, RUST, "tree", both=False)
            m.timber((s * (W + .14), top(zq) + .57, zq - .45), (s * (W + .14), top(zq) + .57, zq + .45), .05, .05, WOOD_D, ch=0)
        m.icicles((s * (W - .1), arc(2.2) + .02, -2.2), (s * (W - .1), arc(2.2) + .02, 2.2), 5, .2, .6, .045)
        for zq, y in ((-6.6, -.1), (6.3, .3), (-8.6, -1.2)):
            m.mosspatch((s * (W + .01), y, zq), .55, .34, rot("y", 90 * s), 6)
    # ---- solid: the arch and its shoulders in slices, so that one can walk under it as well as over
    cut_ = list(np.linspace(-HS, HS, 11))
    for a, b in zip(cut_, cut_[1:]):
        p.lump([(x, y, z) for x in (-W, W) for z in (a, b) for y in (arc(z) if abs(z) < HS else sp, top(z))])
    for e in (-1, 1):
        p.lump([(x, y, z * e) for x in (-W, W) for z, y in ((HS, FT), (EN, FT), (HS, top(HS)), (8.3, top(8.3)), (EN, 0))])
    # ---- the banks it leans on
    bl = [(2.5, 8.7, 1.25), (2.75, 7.2, .85), (-2.6, 8.9, 1.15), (2.6, -8.8, 1.2), (-2.55, -8.4, 1.3), (-2.9, -7.0, .8)] if not p.lod else [(2.5, 8.7, 1.25), (-2.55, -8.4, 1.3)]
    for x, z, s in bl:
        h = .35 - FT + .1 + s * .1
        m.block((x, .35 - h / 2, z), (s * 1.25, h, s * 1.3), ROCK, rot("y", r.uniform(0, 90)), cut=.30, jit=.13, cuts=4, sink=True)
        m.snow_on((x, 1.2, z), s * .56, s * .54, s * .16, n=6, deep=.3)
        p.lump([(math.copysign(W - .2, x) if a < 0 else x + math.copysign(s * k, x), y, z + b * s * k) for a in (-1, 1) for b in (-1, 1) for y, k in ((FT, .64), (.22, .50))])
    m.tuft((2.15, .1, 9.4), .5, 5)
    m.tuft((-2.2, .1, -9.5), .5, 5)


NOTE = {
    "chapel": "door in +Z, floor 0.16 m up; Bell hangs before the coloured window and swings about X; the light is at Fire",
    "fishing_hut": "on runners; door in +Z, floor 0.30 m up; Hole is the water in the floor, which can be stood over",
    "stable": "open to +Z; the lean-to is on +X; the light is at Lantern",
    "dock": "runs out along +Z, deck 0.62 m up, a drift to walk up at the land end; y = 0 is the ice",
    "stone_bridge": "runs along z, spans 14 m; both ends at y = 0 at z = +-9.6, 1.98 m at the crown, its feet reach 2.6 m down",
    "bell_frame": "hang bell at Bell",
    "bell": "origin at the pins: swing it about X; Clapper lags on its own pivot",
}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    globals()[name](p)
    t = bake(p, path, name + ("_lod" if lod else ""), GEN, **(dict(ground=-2.6) if name == "stone_bridge" else dict(ground=-9.0) if name == "bell" else {}))
    return t, ({} if lod else dict(note=NOTE[name]))
