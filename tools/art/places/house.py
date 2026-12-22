"""What houses share: walls with openings in them, windows, doors, stairs, railings, roofs. Everything brings its own collision."""
from craft import *

INN = (lin("#A07C60"), lin("#B08A6C"), lin("#937055"))       # boards that never saw weather
PANE = [lin("#66749F")] * 2 + [lin("#526295")] * 2      # frosted glass seen from the room, the cold evening behind it
GLASS, GLASS_D = lin("#5C7C94"), lin("#3A5268")


class Side:
    """A wall's own space: s along it, y up, z out. Outdoors lies to the right of the way from a to b."""

    def __init__(self, a, b):
        self.a = np.array([a[0], 0.0, a[1]])
        d = np.array([b[0] - a[0], 0.0, b[1] - a[1]])
        self.L = float(np.linalg.norm(d))
        self.d = d / self.L
        self.n = np.cross(self.d, UP)
        self.M = np.stack([self.d, UP, self.n], 1)

    def at(self, s, y, z=0.0):
        return self.a + self.d * s + UP * y + self.n * z

    def quad(self, s0, s1, y0, y1, z=0.0, back=False):
        q = [self.at(s0, y0, z), self.at(s1, y0, z), self.at(s1, y1, z), self.at(s0, y1, z)]
        return [q[1], q[0], q[3], q[2]] if back else q


def rects(L, y0, y1, holes):
    out, x = [], 0.0
    for a, b, c, d in sorted(h[:4] for h in holes):
        c, d = max(c, y0), min(d, y1)
        if d <= c:
            continue
        if a - x > .02:
            out.append((x, a, y0, y1))
        if c - y0 > .02:
            out.append((a, b, y0, c))
        if y1 - d > .02:
            out.append((a, b, d, y1))
        x = b
    if L - x > .02:
        out.append((x, L, y0, y1))
    return out


def clad(m, S, y0, y1, holes, kind, col, dens, z=0.0, back=False, **k):
    for a, b, c, d in rects(S.L, y0, y1, holes):
        q = S.quad(a, b, c, d, z, back)
        if kind == "planks":
            m.planks(q, max(1, int(round((b - a) * dens))), col, **k)
        elif kind == "lying":       # boards that lie: the quad turned a quarter
            m.planks([q[1], q[2], q[3], q[0]], max(1, int(round((d - c) * dens))), col, **k)
        elif kind == "stone":
            m.masonry(q, max(1, int(round((d - c) * dens))), max(1, int(round((b - a) * dens * .62))), col, **k)
        else:
            m.face(q, m.tone(col, .05))


def wall(p, a, b, y0, y1, holes=(), th=.2, out=("planks", WOOD, 3.2), inn=("planks", WOOD_D, 2.0), reveal=None, solid=True, outk=None, m=None):
    """holes: (s0, s1, y0, y1, 'door' | 'window'). Only a door can be walked through."""
    S = Side(a, b)
    m = p.m if m is None else m
    if out:
        clad(m, S, y0, y1, [] if p.lod else holes, *out, **(outk or {}))
    if inn:
        p.inside(lambda: clad(m, S, y0, y1, holes, *inn, z=-th, back=True), m)
    if not p.lod:
        c = mix(WOOD_D[1], EDGE, .12) if reveal is None or reveal is False else reveal
        for s0, s1, h0, h1, *_ in holes:
            if h1 <= y0 or h0 >= y1 or (reveal is False and _[0] == "window"):
                continue
            for q, n in (((s0, h0, s0, h1), S.d), ((s1, h0, s1, h1), -S.d), ((s0, h1, s1, h1), -UP), ((s0, h0, s1, h0), UP)):
                if h0 <= y0 and n is UP:
                    continue
                m.face([S.at(q[0], q[1]), S.at(q[2], q[3]), S.at(q[2], q[3], -th), S.at(q[0], q[1], -th)], c * (1.1 if n is UP else .85), n=n)
    if solid:
        for s0, s1, h0, h1 in rects(S.L, y0, y1, [h for h in holes if h[4] == "door"]):
            p.wall(S.at((s0 + s1) / 2, (h0 + h1) / 2, -th / 2), (s1 - s0, h1 - h0, th), S.M)
    return S


def window(p, S, h, lit=True, nx=2, ny=2, th=.2, fr=.07, col=WOOD, sill=True, snow=.05, m=None, deep=.05, broken=False, em=.97):
    m = p.m if m is None else m
    s0, s1, y0, y1 = h[:4]
    r = m.r
    if p.lod:
        m.face(S.quad(s0, s1, y0, y1, .02), mix(P.GLOW, P.GLOW_HOT, .4) if lit else GLASS_D, em if lit else 0)
        return
    c = m.tone(col, .06)
    for i in range(nx):
        for j in range(ny):
            q = S.quad(s0 + (s1 - s0) * i / nx, s0 + (s1 - s0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny, -deep)
            if broken and r.random() < .45:
                continue
            if lit:
                k = [mix(P.GLOW_HOT, P.GLOW, np.clip(r.uniform(-.1, .35) + .5 * j / ny, 0, 1)) for _ in range(2)]
                m.face(q, [k[0], k[1], mix(k[1], P.GLOW, .5), mix(k[0], P.GLOW, .5)], em)
            else:
                g = r.uniform(.8, 1.25)
                m.face(q, [GLASS_D * g, GLASS_D * g, GLASS * g, GLASS * g])
    if not broken:
        p.inside(lambda: m.face(S.quad(s0, s1, y0, y1, -th + .05, True), PANE, .96), m)
    e = c * 1.12
    mid = lambda s, y, z=0.0: S.at(s, y, z)
    for s in (s0 - fr / 2, s1 + fr / 2):
        m.bar(mid(s, (y0 + y1) / 2, .025), (fr, y1 - y0, .09), c, S.M, skip="zyY")
    m.bar(mid((s0 + s1) / 2, y1 + fr * .55, .035), (s1 - s0 + fr * 2.6, fr * 1.1, .11), e, S.M, skip="z")
    if sill:
        m.bar(mid((s0 + s1) / 2, y0 - fr * .5, .06), (s1 - s0 + fr * 2.8, fr, .18), e, S.M, skip="z")
        if snow:
            m.snowstrip(mid(s0 - fr, y0, .09), mid(s1 + fr, y0, .09), .13, snow, seg=1)
    else:
        m.bar(mid((s0 + s1) / 2, y0 - fr * .5, .025), (s1 - s0 + fr * 2, fr, .09), c, S.M, skip="z")
    for i in range(1, nx):
        m.bar(mid(s0 + (s1 - s0) * i / nx, (y0 + y1) / 2, -deep + .015), (.045, y1 - y0, .05), c, S.M, skip="zyY")
    for j in range(1, ny):
        m.bar(mid((s0 + s1) / 2, y0 + (y1 - y0) * j / ny, -deep + .012), (s1 - s0, .04, .045), c, S.M, skip="zxX")


def band(p, S, hs, nx=2, ny=1, th=.14, col=WOOD, snow=.05, bar_=.05, deep=.008):
    """A row of lit windows under one lintel and over one sill: what a wall of glass costs when it is seen from close by."""
    m = p.m
    y0, y1 = hs[0][2:4]
    a, b = min(h[0] for h in hs) - .10, max(h[1] for h in hs) + .10
    for h in hs:
        s0, s1 = h[:2]
        c = mix(P.GLOW_HOT, P.GLOW, m.r.uniform(0, .3))
        m.face(S.quad(s0, s1, y0, y1, .02 if p.lod else deep), [c, c, P.GLOW, mix(c, P.GLOW, .6)], .97)
        if p.lod:
            continue
        p.inside(lambda: m.face(S.quad(s0 - .08, s1 + .08, y0 - .08, y1 + .08, -th + .04, True), PANE, .96))
        for i in range(1, nx):
            m.bar(S.at(s0 + (s1 - s0) * i / nx, (y0 + y1) / 2, deep + .02), (bar_, y1 - y0, .05), WOOD[0], S.M, skip="zyY")
        for j in range(1, ny):
            m.bar(S.at((s0 + s1) / 2, y0 + (y1 - y0) * j / ny, deep + .017), (s1 - s0, bar_ * .9, .045), WOOD[0], S.M, skip="zxX")
    if p.lod:
        return
    c = m.tone(col, .06)
    m.bar(S.at((a + b) / 2, y1 + .04, .035), (b - a, .10, .11), c, S.M, skip="z")
    m.bar(S.at((a + b) / 2, y0 - .04, .06), (b - a + .06, .08, .18), c, S.M, skip="z")
    if snow:
        m.snowstrip(S.at(a, y0, .09), S.at(b, y0, .09), .13, snow, seg=1)


def frame_door(p, S, h, w=.12, col=WOOD_D, th=.2, out=.05, m=None):
    """Posts and lintel round a doorway, outside; h as in wall."""
    m = p.m if m is None else m
    s0, s1, y0, y1 = h[:4]
    if p.lod:
        m.face(S.quad(s0, s1, y0, y1, .02), WOOD_D[2] * .5)
        return
    for s in (s0 - w / 2, s1 + w / 2):
        m.bar(S.at(s, (y0 + y1) / 2, out / 2), (w, y1 - y0, out + .06), m.tone(col, .06), S.M, skip="zyY")
    c = m.tone(col, .06)
    m.bar(S.at((s0 + s1) / 2, y1 + w * .6, out / 2 + .02), (s1 - s0 + w * 3, w * 1.2, out + .12), {**{k: c for k in "xXyzZ"}, "Y": mix(c, EDGE, .3)}, S.M, skip="z")


def door(p, S, h, name="Door", col=RED, open_=0.0, hinge=0, th=.06, em=0.0, solid=True, pane=False, z=-.08):
    """A plank door as a node of its own that turns about Y at its hinge (0: at s0, 1: at s1). open_: degrees it already stands open, inwards."""
    s0, s1, y0, y1 = h[:4]
    if p.lod:
        return None
    g = .015
    w = s1 - s0 - 2 * g
    piv = S.at(s1 - g if hinge else s0 + g, y0, z)
    e = -1 if hinge else 1
    R = rot("y", open_ * e)
    M = R @ S.M
    d = p.part(name, piv, M)
    put = lambda x, y, zz: piv + M @ np.array([x * e, y, zz])
    H = y1 - y0 - 2 * g
    f = [put(0, g, th / 2), put(w, g, th / 2), put(w, g + H, th / 2), put(0, g + H, th / 2)]
    bk = [q - M[:, 2] * th for q in f]
    n = max(3, int(round(w * 3.4)))
    d.planks(f if e > 0 else [f[1], f[0], f[3], f[2]], n, col, gap=.014)
    d.planks([bk[1], bk[0], bk[3], bk[2]] if e > 0 else bk, n, col, gap=.014, dirt=.1)
    k = d.tone(WOOD_D, .05)
    for a, b, nn in ((0, 1, -UP), (1, 2, M[:, 0] * e), (2, 3, UP), (3, 0, -M[:, 0] * e)):
        d.face([f[a], f[b], bk[b], bk[a]], k, n=nn)
    for y in (.32, H - .32):
        d.bar(put(w / 2, y, th / 2 + .012), (w * .94, .11, .03), d.tone(WOOD_D, .06), M, skip="z")
        d.bar(put(w * .34, y, th / 2 + .032), (w * .62, .035, .012), IRON, M, skip="zyY")
    for zz in (th / 2 + .05, -th / 2 - .04):
        d.bar(put(w - .12, H * .47, zz), (.035, .16, .035), IRON_L, M)
    if pane:
        q = [put(w / 2 + a * .15, H * .72 + b * .15, th / 2 + .012) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d.face(q, P.GLOW_HOT, .97, n=M[:, 2])
    if solid:
        p.wall(put(w / 2, y1 / 2 - y0 / 2, 0), (w, H, th + .02), M, part=name)
    return d


def stairs(p, a, b, w, n, col=WOOD, th=.07, snow=0.0, solid=True, stringer=(.09, .28), closed=False, hug=""):
    """Open stair from the floor at a up to the floor at b (middle of its width). The last tread lies level with b. hug: the side (x left, X right going up) that stands against a wall."""
    m = p.m
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = np.array([b[0] - a[0], 0, b[2] - a[2]])
    L = np.linalg.norm(f)
    f /= L
    M = np.stack([np.cross(UP, f), UP, f], 1)
    st, h = L / n, (b[1] - a[1]) / n
    if p.lod:
        s = M[:, 0] * w / 2
        c = m.tone(col, .04)
        m.face([a - s, a + s, b + s, b - s], c, n=UP)
        m.face([a - s, a + s, b + s, b - s], c * .5, n=-UP)
    else:
        for i in range(n):
            c = m.tone(col, .10)
            t = a + f * st * (i + .5) + UP * h * (i + 1)
            m.bar(t - UP * th / 2, (w, th, st * 1.12), {"Y": np.minimum(c * 1.18, 1), "z": mix(c, EDGE, .35), "Z": c * .6, "y": c * .5, "x": mix(c, GREY_WOOD[1], .3), "X": mix(c, GREY_WOOD[1], .3)}, M, skip="Z" + hug)
            if closed:
                m.face([a + f * st * (i + .1) + UP * h * k + M[:, 0] * w / 2 * e for k, e in ((i, -1), (i, 1), (i + 1, 1), (i + 1, -1))], c * .5, n=-f)
            if snow and m.r.random() < .4:
                k = m.r.uniform(.3, .8)
                e = m.r.choice((-1, 1))
                m.snowbox(t + M[:, 0] * e * w * (1 - k) * .48, (w * k, st * .8), snow, M, n=4)
        for s in (-1, 1):
            if hug == ("x" if s < 0 else "X"):
                continue
            o = M[:, 0] * s * (w / 2 + stringer[0] / 2)
            m.timber(a + o + UP * (h * .4 - .05), b + o + UP * (-.10), stringer[0], stringer[1], WOOD_D, ch=0, skip="z")
    if solid:
        k = f * st * .5
        p.ramp(a - k, b - k, w + stringer[0] * 2, .25)
        p.wall(b - k / 2 - UP * .1, (w + stringer[0] * 2, .2, st * .5 + .02), M)


def rail(p, a, b, h=1.0, posts=3, mid=1, col=WOOD, w=.09, snow=.05, solid=True, ends=(True, True), th=.10, m=None, part=None):
    """Handrail from floor a to floor b."""
    m = p.m if m is None else m
    a, b = np.asarray(a, float), np.asarray(b, float)
    if p.lod:
        for y in (h, h * .5):
            m.bar((a + b) / 2 + UP * y, (w, w, np.linalg.norm(b - a)), m.tone(col, .05), frame(b - a), skip="zZy")
        return
    for i in range(posts):
        t = i / (posts - 1)
        if (i == 0 and not ends[0]) or (i == posts - 1 and not ends[1]):
            continue
        q = a + (b - a) * t
        m.bar(q + UP * h / 2, (w * 1.15, h, w * 1.15), m.tone(col, .08), rot("y", m.r.uniform(-4, 4)) @ frame([b[0] - a[0], 0, b[2] - a[2]]), skip="yY", tap=(.86, .86))
    m.timber(a + UP * h, b + UP * h, w * 1.05, w * .8, col, ch=0, skip="zZ")
    if snow:
        d = (b - a) * m.r.uniform(.05, .25)
        m.snowstrip(a + UP * (h + w * .38) + d, b + UP * (h + w * .38) - d * m.r.uniform(.3, 1), w * 1.15, snow, seg=1)
    for i in range(mid):
        y = h * (i + 1) / (mid + 1)
        m.timber(a + UP * (y + m.r.uniform(-.03, .03)), b + UP * (y + m.r.uniform(-.03, .03)), w * .5, w * .85, col, ch=0, skip="zZ")
    if solid:
        s = unit(np.cross(UP, b - a)) * th / 2
        q = [x + e * s + UP * y for x in (a, b) for e in (-1, 1) for y in (-.05, h + .05)]
        if part is None:
            p.lump(q)
        else:
            sh = Shape(1)
            sh.hull(q, SNOW)
            p._solid(part).merge(sh)


def gable(p, S, y0, half, rise, col=WOOD, dens=3.2, z=0.0, back=False, flip=0.0, hole=None, m=None, n=None):
    """Boards under a pitched roof: from the level y0 up to the slope. The ridge stands over the middle of S."""
    m = p.m if m is None else m
    c = S.L / 2
    n = n or max(2, int(round(S.L * dens)))
    if p.lod:
        n = 2
    top = lambda s: y0 + rise * max(0.0, 1 - abs(s - c) / half)
    xs = np.linspace(0, S.L, n + 1)
    if n % 2:
        xs = np.sort(np.append(xs, c))
    base = m.tone(lin("#2E2A33"), 0)
    if not p.lod:
        q = [S.at(0, y0, z), S.at(S.L, y0, z), S.at(c, top(c), z)]
        o = S.n * (.01 if back else -.01)
        m.face([x + o for x in q], base, n=-S.n if back else S.n)
    for s0, s1 in zip(xs, xs[1:]):
        if s1 - s0 < .01:
            continue
        k = m.tone(col, .11)
        g = 0 if p.lod else .006
        q = [S.at(s0 + g, y0, z), S.at(s1 - g, y0, z), S.at(s1 - g, top(s1), z), S.at(s0 + g, top(s0), z)]
        if top(s0) - y0 < .01:
            q = q[:3]
        elif top(s1) - y0 < .01:
            q = [q[0], q[1], q[3]]
        m.face(q, k, n=-S.n if back else S.n)


def roof(p, z0, z1, ridge, eave, half, over=.45, M=E, t=(0, 0, 0), th=.10, snow=.24, tiles=(3, 5), col=WOOD_D, inside=True, sides=(1, 1), ice=(10, 10), barge=(True, True), nu=6, bare=None, rag=.10, lap=.10, solid=True,
         under=WOOD_D, rafters=0, m=None):
    """Pitched roof whose ridge runs along z from z0 to z1. eave: height at half; over: how far it goes on past the walls."""
    m = p.m if m is None else m
    t = np.asarray(t, float)
    k = (ridge - eave) / half
    X, Y = half + over, eave - k * over
    put = lambda x, y, z: t + M @ np.array([x, y, z])
    v3 = lambda x, y, z: M @ np.array([x, y, z], float)
    L = z1 - z0
    for s, on, ic in ((1, sides[0], ice[0]), (-1, sides[1], ice[1])):
        if not on:
            continue
        nn = unit(v3(s * k, 1, 0))
        if inside and not p.lod:
            c = under
            q = [put(0, ridge - .02, z0), put(0, ridge - .02, z1), put(s * X, Y - .02, z1), put(s * X, Y - .02, z0)]
            f = lambda q=q: m.planks([q[3], q[2], q[1], q[0]] if s > 0 else [q[2], q[3], q[0], q[1]], max(3, int(L * 1.1)), c, dirt=0)
            p.inside(f, m)
        elif p.lod:
            m.face([put(0, ridge - .02, z0), put(0, ridge - .02, z1), put(s * X, Y - .02, z1), put(s * X, Y - .02, z0)], WOOD_D[2] * .7, n=-nn)
        o = put(0, ridge + th, z0)
        if tiles and not p.lod:
            m.shingles(o, v3(0, 0, L), v3(s * X, Y - ridge, 0), tiles[0], tiles[1], col, .05)
        elif not p.lod:
            m.face([o, o + v3(0, 0, L), o + v3(s * X, Y - ridge, L), o + v3(s * X, Y - ridge, 0)], m.tone(col, .05), n=nn)
        e = [put(s * X, Y + th, z0), put(s * X, Y + th, z1), put(s * X, Y - .03, z1), put(s * X, Y - .03, z0)]
        m.face(e, m.tone(WOOD, .05), n=v3(s, 0, 0))
        m.blanket(o + nn * (.03 if tiles else .0), v3(0, 0, L), v3(s * X, Y - ridge, 0) * 1.0, snow, nu=nu, nv=3, lap=lap, rag=rag, bare=bare)
        if ic:
            m.icicles(put(s * (X + .02), Y - .02, z0 + .2), put(s * (X + .02), Y - .02, z1 - .2), ic, .15, .60, .045)
        if not p.lod:
            for z, on2, d in ((z0, barge[0], -1), (z1, barge[1], 1)):
                if on2:
                    m.timber(put(0, ridge + .02, z + d * .04), put(s * (X + .04), Y - .01, z + d * .04), .09, .26, WOOD, ch=0, up=nn)
            for i in range(rafters):
                z = z0 + L * (i + .5) / rafters
                p.inside(lambda z=z: m.timber(put(s * .05, ridge - .12, z), put(s * (half - .02), eave - .10, z), .09, .13, WOOD, ch=0, up=nn, skip="zZ"), m)
        if solid:
            a, b = put(0, ridge + th, (z0 + z1) / 2), put(s * X, Y + th, (z0 + z1) / 2)
            R = np.stack([unit(b - a), nn, np.cross(unit(b - a), nn)], 1)
            p.wall((a + b) / 2 - nn * .11, (np.linalg.norm(b - a), .22, L), R)
    if not p.lod and tiles:
        pass


def brazier(p, c, s=1.0, wood=True):
    """Iron basket on three legs, burning."""
    m = p.m
    c = np.asarray(c, float)
    if p.lod:
        m.lathe([(.20 * s, .5 * s), (.32 * s, .82 * s)], 5, t=c, col=IRON, cap1=False)
        m.lathe([(.26 * s, .82 * s, LANTERN), (0, 1.3 * s, FLAME)], 5, t=c, em=1, cap0=False)
        return
    for i in range(3):
        a = i * 2 * PI / 3 + .4
        d = np.array([math.cos(a), 0, math.sin(a)])
        m.pole([c + d * .40 * s, c + d * .20 * s + UP * .66 * s], .026 * s, IRON, 3, cap=False)
    m.lathe([(.15 * s, .48 * s, IRON_D), (.28 * s, .60 * s, IRON), (.33 * s, .84 * s, IRON_L)], 8, t=c, cap1=False)
    m.lathe([(.32 * s, .80 * s, mix(LANTERN, RUST, .5)), (.12 * s, .86 * s, FLAME)], 8, t=c, em=.95, cap0=False, shine=.3)
    for i in range(3):
        a = i * 2.1 + .8
        d = np.array([math.cos(a), 0, math.sin(a)])
        m.pole([c + d * .30 * s + UP * .80 * s, c - d * .10 * s + UP * 1.02 * s], .045 * s, [WOOD_D[2], mix(WOOD_D[0], LANTERN, .5)], 4)
    for i, (x, z, h, w) in enumerate(((0, 0, .62, .15), (.13, .06, .40, .10), (-.12, .08, .46, .11), (.02, -.14, .36, .10))):
        b = c + np.array([x * s, .84 * s, z * s])
        q = [b + np.array([math.cos(t) * w * s, 0, math.sin(t) * w * s]) for t in (i, i + 2.1, i + 4.2)]
        mid = [b + (x_ - b) * .8 + UP * h * .35 * s for x_ in q]
        tip = b + UP * h * s + np.array([.04, 0, .03]) * s
        for j in range(3):
            k = (j + 1) % 3
            o = (q[j] + q[k]) / 2 - b
            m.face([q[j], q[k], mid[k], mid[j]], [mix(LANTERN, RUST, .3)] * 2 + [LANTERN] * 2, 1, n=o)
            m.face([mid[j], mid[k], tip], [LANTERN, LANTERN, FLAME], 1, n=o + UP * .1)
    p.fires.append((c + UP * 1.1 * s, 3.4 * s))


def snowramp(p, a, b, w, flare=1.5):
    """A drift that has made itself a way up: from the ground at b to the sill at a, w wide and rounded at the sides."""
    m, r = p.m, p.m.r
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = b - a
    H = a[1] - b[1]
    f = f * [1, 0, 1]
    L = np.linalg.norm(f)
    f /= L
    s = np.cross(UP, f)
    rows = ((0, .97), (.30, .72), (.62, .38), (1.06, -.10)) if not p.lod else ((0, .97), (1.06, -.10))
    cols = ((-1.9, -.12), (-1.28, .52), (-.92, .97), (0, 1.02), (.92, .97), (1.28, .52), (1.9, -.12)) if not p.lod else ((-1.7, -.12), (-.92, .97), (.92, .97), (1.7, -.12))
    G = []
    for i, (t, h) in enumerate(rows):
        k = w / 2 * (1 + t * .45)
        G.append([a * [1, 0, 1] + UP * b[1] + f * (L * t + (r.uniform(-.1, .1) + (.25 * abs(c) - .3) * (i == len(rows) - 1) if i else 0)) + s * (c * k + r.uniform(-.06, .06)) + UP * (H * h * g if h > 0 and g > 0 else -.12) for c, g in cols])
    for i in range(len(rows) - 1):
        for j in range(len(cols) - 1):
            q = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]
            m.face(q, [mix(SNOW, SNOW_SIDE, (.55 if abs(cols[e][0]) > 1.5 else .15 if abs(cols[e][0]) > 1 else 0) + r.uniform(0, .08)) for e in (j, j + 1, j + 1, j)], n=UP)
    p.ramp(b, a - f * .02, w * .98, .6)


def crate(m, c, s=.55, yaw=0, snow=.06, col=GREY_WOOD, fine=False):
    M = rot("y", yaw)
    c = np.asarray(c, float)
    if m.lod:
        m.bar(c + UP * s / 2, (s, s, s), m.tone(col, .05), M, skip="y")
        return
    k = m.tone(col, .08)
    m.bar(c + UP * s / 2, (s * .92, s * .94, s * .92), {"Y": k * 1.1, **{q: k * v for q, v in zip("xXzZ", (.85, .95, .9, 1.0))}}, M, skip="y")
    if not fine:
        for y in (.2, .8):
            m.bar(c + UP * s * y, (s * .97, s * .13, s * .97), m.tone(WOOD, .06), M, skip="yY")
    for x in (-1, 1) if fine else ():
        for z in (-1, 1):
            m.bar(c + M @ np.array([x * s * .44, s / 2, z * s * .44]), (s * .15, s, s * .15), m.tone(WOOD, .06), M, skip="y")
    if snow:
        m.snowbox(c + UP * s * .97, (s * .9, s * .9), snow, M, n=5)


def barrel(m, c, r=.28, h=.72, col=WOOD, snow=.05):
    c = np.asarray(c, float)
    k = m.tone(col, .07)
    n = 5 if m.lod else 7
    m.lathe([(r * .84, 0, k * .7), (r, h * .5, k), (r * .84, h, k * 1.08)], n, t=c, shine=.14, cap0=False, col=k)
    if not m.lod:
        for y in (.24, .76):
            m.lathe([(r * (.965 if y < .5 else .965), h * (y - .04), IRON), (r * .975, h * (y + .04), IRON_L)], n, t=c, cap0=False, cap1=False, scale=(1.03, 1.03))
        if snow:
            m.snowbox(c + UP * h, (r * 1.5, r * 1.5), snow, n=5)


def boulders(m, spots, col=ROCK, snow=True):
    for x, z, s in spots:
        h = s * m.r.uniform(.6, .9)
        M = rot("y", m.r.uniform(0, 90))
        m.block((x, h * .36, z), (s * 1.2, h, s), col, M, cut=.24, jit=.09, cuts=3, sink=True)
        if snow:
            m.snow_on((x, h * 1.25, z), s * .55, s * .48, s * .14, n=6, deep=.3)


def bake(p, path, name, gen, **k):
    big = dict(dist=1.6, strength=.58, ground=0.0, rays=36, tone=.07)
    big.update(k)
    return p.save(path, name, gen, **big)
