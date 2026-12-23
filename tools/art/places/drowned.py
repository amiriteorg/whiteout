"""The Drowned Street: what stands out of the ice of a village the lake took. y = 0 is the ice. Nothing stands quite straight any more."""
from craft import *
from house import *

GEN = "tools/art/places/drowned.py"
PLASTER = (lin("#A79C92"), lin("#B5A99B"), lin("#988E88"))
WASH = (lin("#A8745A"), lin("#B07C5E"), lin("#9E6C56"))
BRICK = (lin("#7E5546"), lin("#8B6150"), lin("#71493D"), lin("#94705E"))
SLATES = (lin("#4E5566"), lin("#5B6274"), lin("#444A5B"), lin("#666A78"))


def lean(p, rx=0.0, rz=0.0, at=(0, 0, 0)):
    """The whole thing has settled: turned about a point in the ice."""
    R = rot("x", rx) @ rot("z", rz)
    at = np.asarray(at, float)
    f = lambda v: R @ (np.asarray(v, float) - at) + at
    for m in [p.m, p.solid] + list(p.part_solid.values()) + [q[0] for q in p.parts.values()]:
        m.v[:] = [f(v) for v in m.v]
    p.parts = {k: (m, f(piv), R @ M) for k, (m, piv, M) in p.parts.items()}
    p.points = {k: tuple(f(v)) for k, v in p.points.items()}
    p.fires = [(f(q), r) for q, r in p.fires]


def floes(p, x, z, n, lo=.3, hi=.8, skip=()):
    """Plates of ice pushed up against the walls of a plan 2x by 2z. skip: spans of the way round (0..1 from the front left corner) that stay clear."""
    m = p.m
    r = m.r
    if p.lod:
        n = max(4, n // 3)
    per = [((-x, z), (x, z)), ((x, z), (x, -z)), ((x, -z), (-x, -z)), ((-x, -z), (-x, z))]
    L = [2 * x, 2 * z, 2 * x, 2 * z]
    for i in range(n):
        t = (i + r.uniform(.2, .8)) / n
        if any(a < t < b for a, b in skip):
            continue
        d, k = t * sum(L), 0
        while d > L[k]:
            d -= L[k]
            k += 1
        S = Side(*per[k])
        h, w, o = r.uniform(lo, hi), r.uniform(.45, 1.0), r.uniform(.35, .85)
        s0, s1 = d - w * r.uniform(.4, .7), d + w * r.uniform(.4, .7)
        a, b, c, e = S.at(s0, -.1, o * r.uniform(.8, 1.2)), S.at(s1, -.1, o * r.uniform(.8, 1.2)), S.at(s1 - w * r.uniform(.0, .4), h * r.uniform(.7, 1), .05), S.at(s0 + w * r.uniform(.0, .4), h, .05)
        g = r.uniform(.85, 1.15)
        m.face([a, b, c, e], [np.minimum(q * g, 1) for q in (ICE, ICE, ICE_PALE, ICE_PALE)], .06, n=S.n + UP)
        u = np.array([0, -.16, .0]) - S.n * .05
        for q0, q1, nn in ((a, e, -S.d), (b, c, S.d)):
            m.face([q0, q1, q1 + u, q0 + u], [ICE_DEEP * 1.1, ICE, ICE_DEEP, ICE_DEEP * .8], .06, n=nn + UP * .2)
    # a collar of snow where the wind has dropped it
    for j, (S, l) in enumerate(zip([Side(*q) for q in per], L)):
        if p.lod:
            break
        k = max(2, int(l / 2.4))
        for i in range(k):
            s0, s1 = l * i / k + r.uniform(0, .5), l * (i + 1) / k - r.uniform(0, .5)
            mid = (sum(L[:j]) + (s0 + s1) / 2) / sum(L)
            if any(a < mid < b for a, b in skip):
                continue
            h, o = r.uniform(.16, .34), r.uniform(.5, .9)
            m.face([S.at(s0, -.05, o * .8), S.at(s1, -.05, o), S.at(s1, h * .7, .0), S.at((s0 + s1) / 2, h, .0), S.at(s0, h * .6, .0)], [SNOW_SIDE, SNOW_SIDE, SNOW, SNOW, SNOW], n=S.n + UP)


def framed(p, S, y0, y1, holes, studs, col=PLASTER, wood=WOOD_D, w=.16, braces=(), inn=None, th=.16):
    """Plaster between timbers. studs: where the uprights stand; braces: (s0, y0, s1, y1)."""
    m = p.m
    for a, b, c, d in rects(S.L, y0, y1, [] if p.lod else holes):
        k = m.tone(col, .06)
        m.face(S.quad(a, b, c, d), [k * .86, k * .86, k * 1.04, k * 1.04])
    bar = lambda a, b: m.timber(S.at(a[0], a[1], .02), S.at(b[0], b[1], .02), w, .10, wood, ch=0, up=S.n, skip="zZy")
    for s in studs:
        bar((s, y0), (s, y1))
    bar((0, y1 - w / 2), (S.L, y1 - w / 2))
    if not p.lod:
        for a, b, c, d in braces:
            bar((a, b), (c, d))


def pane(p, S, h, nx=2, ny=1, deep=.04, col=WOOD_D, snow=.07, broken=False, lit=False):
    """A dark window as cheap as one that is seen from every side can be."""
    m, r = p.m, p.m.r
    s0, s1, y0, y1 = h[:4]
    if p.lod:
        m.face(S.quad(s0, s1, y0, y1, .02), GLASS_D)
        return
    c = m.tone(col, .06)
    for i in range(nx):
        for j in range(ny):
            q = S.quad(s0 + (s1 - s0) * i / nx, s0 + (s1 - s0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny, -deep)
            g = r.uniform(.8, 1.3)
            if broken and r.random() < .5:
                m.face(q, P.SHADOW * .35)
            else:
                m.face(q, [GLASS_D * g, GLASS_D * g, GLASS * g, GLASS * g] if not lit else [P.GLOW_HOT, P.GLOW_HOT, P.GLOW, P.GLOW], .97 if lit else 0)
    for s, k in ((s0 - .045, "x"), (s1 + .045, "X")):
        m.bar(S.at(s, (y0 + y1) / 2, .0), (.09, y1 - y0, .13), c, S.M, skip="zyY" + k)
    m.bar(S.at((s0 + s1) / 2, y1 + .05, .03), (s1 - s0 + .26, .10, .14), c * 1.1, S.M, skip="zY")
    m.bar(S.at((s0 + s1) / 2, y0 - .04, .05), (s1 - s0 + .26, .08, .20), c * 1.1, S.M, skip="zY")
    a, b = S.at(s0 - .10, y0, .15), S.at(s1 + .10, y0, .15)
    u, v = S.at(s0 + .03, y0 + snow * 1.6, -deep), S.at(s1 - .05, y0 + snow * r.uniform(1, 2.2), -deep)
    m.face([a, b, b + UP * snow * .7, a + UP * snow * .8], [SNOW_LOW, SNOW_LOW, SNOW_SIDE, SNOW_SIDE], n=S.n)
    m.face([a + UP * snow * .8, b + UP * snow * .7, v, u], SNOW, n=UP)
    for i in range(1, nx):
        x = s0 + (s1 - s0) * i / nx
        m.face(S.quad(x - .025, x + .025, y0, y1, -deep + .02), c)
    for j in range(1, ny):
        y = y0 + (y1 - y0) * j / ny
        m.face(S.quad(s0, s1, y - .022, y + .022, -deep + .025), c)


def limewash(p, S, y0, y1, holes=(), s0=0.0, s1=None, col=None, spots=(), z=0.0):
    """Limewashed brick, darker towards the ice; at the spots (s, y, courses) the wash has come off."""
    m, r = p.m, p.m.r
    s1 = S.L if s1 is None else s1
    for a, b, c, d in rects(s1 - s0, y0, y1, [] if p.lod else [(h[0] - s0, h[1] - s0, h[2], h[3]) for h in holes]):
        k = m.tone(col or WASH, .05)
        f = lambda y: k * (.72 + .30 * min(1.0, max(0.0, y + .3) / 1.6))
        m.face(S.quad(s0 + a, s0 + b, c, d, z), [f(c), f(c), f(d), f(d)])
    for s, y, n in spots if not p.lod else ():
        for i in range(n):
            w = r.uniform(.24, .34)
            for j in range(2 if i % 2 else 1):
                x = s + (j - .5 * (i % 2)) * .34 + r.uniform(-.03, .03)
                m.face(S.quad(x - w / 2, x + w / 2, y + i * .13, y + i * .13 + .11, z + .018), m.tone(BRICK, .1) * 1.1)


def drowned_house_a(p):
    """A farmhouse in up to its upper windows. Someone tied a boat to the chimney before the ice came."""
    m = p.m
    X, Z, EA, RI = 2.5, 3.4, 1.75, 5.35
    for a, b, h, st, br in (((-X, Z), (X, Z), [(.75, 1.65, .30, 1.30), (3.35, 4.25, .30, 1.30)], (.08, 2.5, 4.92), ((1.9, -.3, 2.4, 1.6), (3.1, -.3, 2.6, 1.6))),
                            ((X, Z), (X, -Z), [(1.1, 2.0, .30, 1.30), (4.6, 5.5, .30, 1.30)], (.08, 3.3, 6.72), ((2.3, 1.6, 3.2, -.2),)),
                            ((X, -Z), (-X, -Z), [(2.05, 2.95, .30, 1.30)], (.08, 1.4, 3.6, 4.92), ()),
                            ((-X, -Z), (-X, Z), [(2.9, 3.8, .30, 1.30)], (.08, 2.2, 4.6, 6.72), ((.2, -.2, 1.5, 1.6), (6.6, -.2, 5.3, 1.6)))):
        S = Side(a, b)
        framed(p, S, -.3, EA, h, st, braces=br)
        for i, q in enumerate(h):
            pane(p, S, q)
        p.wall(S.at(S.L / 2, .75, -.1), (S.L, 2.0, .2), S.M)
    for z, s in ((Z, 1), (-Z, -1)):
        S = Side((-X * s, z), (X * s, z))
        gable(p, S, EA, X, RI - EA, WOOD if s > 0 else GREY_WOOD, 2.2)
        m.timber(S.at(0, EA, .03), S.at(2 * X, EA, .03), .20, .14, WOOD_D, ch=0, up=S.n, skip="zZ")
    S = Side((-X, Z), (X, Z))
    pane(p, S, (2.1, 2.9, 2.65, 3.65), 2, 2, deep=-.03)
    roof(p, -Z - .5, Z + .55, RI, EA, X, .50, snow=.28, tiles=(4, 5), col=SLATES, inside=False, ice=(5, 6), nu=5, rag=.30, lap=.02)
    for s in (-1, 1):
        k = (RI - EA) / X
        q = [(0, RI - .03, -Z - .5), (0, RI - .03, Z + .55), (s * (X + .5), EA - k * .5 - .03, Z + .55), (s * (X + .5), EA - k * .5 - .03, -Z - .5)]
        m.face(q, WOOD_D[0], n=(-s * k, -1, 0))
    # chimney and the boat's rope
    c = np.array([-.95, 0, -1.5])
    m.masonry([(c[0] - .38, 3.2, c[2] + .38), (c[0] + .38, 3.2, c[2] + .38), (c[0] + .38, 6.2, c[2] + .38), (c[0] - .38, 6.2, c[2] + .38)], 7, 2, BRICK, proud=.1, relief=.03, gap=.012)
    for x0, x1, z0, z1, n in ((-.38, -.38, .38, -.38, (-1, 0, 0)), (.38, .38, .38, -.38, (1, 0, 0)), (.38, -.38, -.38, -.38, (0, 0, -1))):
        k = m.tone(BRICK, .05)
        m.face([c + [x0, 3.2, z0], c + [x1, 3.2, z1], c + [x1, 6.2, z1], c + [x0, 6.2, z0]], k, n=n)
    m.bar(c + [0, 6.26, 0], (.92, .16, .92), BRICK[3], skip="")
    m.snowbox(c + [0, 6.33, 0], (.86, .86), .18, n=7)
    if not p.lod:
        for y in (5.05, 5.12):
            m.lathe([(.60, -.03), (.60, .03)], 4, t=c + [0, y, 0], col=STRAW * .7, phase=PI / 4, cap0=False, cap1=False)
        knots = [c + [-.44, 5.05, .1], np.array([-2.2, 3.35, .2]), np.array([-3.05, 1.62, .9]), np.array([-3.75, .55, 1.6])]
        m.pole(knots, .03, STRAW * .75, 3, cap=False)
    # the boat, frozen in where it was tied
    M = rot("y", 14) @ rot("z", 13)
    o = np.array([-4.0, .06, 2.5])
    n = 6 if not p.lod else 3
    ts = np.linspace(-1, 1, n + 1)
    rib = []
    for t in ts:
        w = .62 * (1 - abs(t) ** 2.4) + .03
        rib.append([o + M @ np.array([-w, .50 + .16 * t * t, t * 1.75]), o + M @ np.array([-w * .62, .06, t * 1.62]), o + M @ np.array([w * .62, .06, t * 1.62]), o + M @ np.array([w, .50 + .16 * t * t, t * 1.75])])
    for i in range(n):
        for j in range(3):
            k = m.tone((GREY_WOOD[2], WOOD[0]) if j != 1 else WOOD_D, .07)
            q = [rib[i][j], rib[i + 1][j], rib[i + 1][j + 1], rib[i][j + 1]]
            nn = M @ np.array([(-1, 0, 1)[j], -.4 if j != 1 else -1, 0])
            m.face(q, k, n=nn)
            if not p.lod:
                m.face(q, k * .7 if j != 1 else SNOW, n=-nn)
    if not p.lod:
        for z in (-.7, .55):
            m.bar(o + M @ np.array([0, .40, z]), (1.1, .05, .24), WOOD[1], M, skip="xX")
        m.snowcap([o + M @ np.array([x, .10, z]) for x, z in ((-.3, -1.2), (.3, -1.2), (.42, 0), (.3, 1.2), (-.3, 1.2), (-.42, 0))], .16)
        m.timber(o + M @ np.array([-.9, .56, -.6]), o + M @ np.array([1.3, .50, .8]), .05, .05, WOOD[3], ch=0, skip="zZ")
    p.lump([o + M @ np.array([x, y, z]) for x, y, z in ((-.6, .5, -.7), (-.6, .5, .7), (.6, .5, -.7), (.6, .5, .7), (0, .6, 1.75), (0, .6, -1.75), (0, -.2, 1.2), (0, -.2, -1.2))])
    p.wall(c + [0, 4.8, 0], (.8, 3.1, .8))
    p.lump([(x, y, z) for z in (-Z, Z) for x, y in ((-X, EA), (X, EA), (0, RI))])
    floes(p, X, Z, 13)
    lean(p, 2.0, 2.6)


def drowned_house_b(p):
    """In up to the eaves. A drift leads to the dormer, and the attic behind it is dry: somebody has wintered here."""
    m = p.m
    r = m.r
    X, Z, RI, EA, FL = 3.7, 3.1, 4.95, .12, .52          # ridge along x
    k = (RI - EA) / Z
    ro = lambda z: RI - k * abs(z)
    DW, DF, DH, DR = .92, 2.62, 2.80, 3.62          # dormer: half width, front, eave, ridge
    zt = (RI - DH) / k          # where the dormer's eave line runs into the roof
    zr = (RI - DR) / k
    over = .42
    nn = lambda s: unit([0, 1, s * k])
    # ---- the two slopes; the front one is left open behind the dormer
    ev = Z + over
    sl = lambda x0, x1, z0, z1, s=1, off=0.0: [np.array([x, ro(z), s * z]) + nn(s) * off for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    parts = [(-X - .4, -DW, 0, ev, 1), (DW, X + .4, 0, ev, 1), (-DW, DW, 0, zr, 1), (-X - .4, X + .4, 0, ev, -1)]
    for x0, x1, z0, z1, s in parts:
        o, a, _, b = sl(x0, x1, z0, z1, s, .10)
        big = z1 > 2
        if big:
            m.shingles(o, a - o, b - o, 4, 3 if s > 0 else 6, (WOOD_D[0], WOOD_D[1], GREY_WOOD[2], SLATES[1]), .05)
        else:
            m.face([o, a, a + (b - o), b], WOOD_D[0], n=nn(s))
        q = sl(x0, x1, z0, z1, s, -.03)
        if big:
            p.inside(lambda: m.planks([q[2], q[3], q[0], q[1]] if s > 0 else [q[3], q[2], q[1], q[0]], max(2, int((x1 - x0) * .8)), INN, dirt=0))
        else:
            p.inside(lambda: m.face(q, INN[1], n=-nn(s)))
        e = [sl(x0, x1, z0, z1, s, t)[i] for t in (.10, -.05) for i in (3, 2)]
        if big:
            m.face([e[0], e[1], e[3], e[2]], WOOD[1], n=(0, 0, s))
        q = sl(x0, x1, z0, z1 * (.94 if big else 1), s, .13)
        m.blanket(q[0], q[1] - q[0], q[3] - q[0], .26, nu=3 if s > 0 else 6, nv=3 if big else 1, lap=0, rag=.26 if big else .02, ends=(x0 < -DW, x1 > DW) if s > 0 else (True, True))
        R = np.stack([np.array([1.0, 0, 0]), nn(s), np.cross([1.0, 0, 0], nn(s))], 1)
        c = np.mean(sl(x0, x1, z0, z1, s, .0), 0)
        p.wall(c, (x1 - x0, .20, (z1 - z0) * math.hypot(1, k)), R)
    for e in (-1, 1):       # beside the dormer, between its ridge and its walls
        t = [np.array([x, ro(z), z]) for x, z in ((0, zr), (e * DW, zr), (e * DW, zt))]
        m.face([v + nn(1) * .10 for v in t], WOOD_D[1], n=nn(1))
        p.inside(lambda: m.face([v - nn(1) * .03 for v in t], INN[2], n=-nn(1)))
        m.face([v + nn(1) * .27 for v in t], [SNOW, SNOW, SNOW_SIDE], n=nn(1))
        p.lump([v + nn(1) * q for v in t for q in (.10, -.03)])
    # ---- gable ends
    for s in (1, -1):
        S = Side((s * X, s * Z), (s * X, -s * Z))
        gable(p, S, EA, Z, RI - EA, GREY_WOOD, 2.0)
        m.face(S.quad(0, S.L, -.3, EA), GREY_WOOD[2], n=S.n)
        pane(p, S, (2.65, 3.55, 1.75, 2.75), 2, 2, deep=-.03, col=RED, lit=s > 0)
        p.inside(lambda: gable(p, S, EA, Z, RI - EA, INN, .9, z=-.16, back=True))
        p.inside(lambda: m.face(S.quad(2.65, 3.55, 1.75, 2.75, -.175, True), PANE, .96))
        p.lump([S.at(q, y, z) for z in (0, -.18) for q, y in ((0, EA), (2 * Z, EA), (Z, RI))])
        for e in (1, -1):
            m.timber((s * (X + .43), RI + .05, 0), (s * (X + .43), ro(ev) + .02, e * ev), .09, .26, WOOD, ch=0, up=nn(e))
        # crossed horns on the ridge
        for e in (1, -1):
            m.timber((s * (X + .43), RI - .10, e * .14), (s * (X + .43), RI + .75, -e * .48), .10, .17, WOOD, ch=0, up=(1, 0, 0))
    # ---- dormer
    S = Side((-DW, DF), (DW, DF))
    h = (DW - .60, DW + .60, FL, FL + 2.14)
    yb = ro(DF) - .02
    for a, b, c, d in rects(2 * DW, min(yb, FL) - .1, DH, [h]):
        m.planks(S.quad(a, b, c, d), max(1, int(round((b - a) * 4))), RED, dirt=.3)
        p.inside(lambda: m.face(S.quad(a, b, c, d, -.12, True), INN[0]))
        p.wall(S.at((a + b) / 2, (c + d) / 2, -.06), (b - a, d - c, .12), S.M)
    m.face([S.at(0, DH), S.at(2 * DW, DH), S.at(DW, DR)], m.tone(RED, .05), n=S.n)
    p.inside(lambda: m.face([S.at(0, DH, -.12), S.at(2 * DW, DH, -.12), S.at(DW, DR, -.12)], INN[1], n=-S.n))
    frame_door(p, S, h, .13, WOOD, th=.12, out=.06)
    for a, n in ((h[0], S.d), (h[1], -S.d)):
        m.face([S.at(a, FL), S.at(a, h[3]), S.at(a, h[3], -.12), S.at(a, FL, -.12)], WOOD[0], n=n)
    for s in (-1, 1):
        x = s * DW
        m.face([(x, DH, zt), (x, DH, DF), (x, yb, DF)], m.tone(RED, .06), n=(s, 0, 0))
        p.inside(lambda: m.face([(x * .93, DH, zt - .15), (x * .93, DH, DF), (x * .93, yb - .40, DF), (x * .93, DH - .30, zt - .05)], INN[0], n=(-s, 0, 0)))
        p.lump([(x * q, y, z) for q in (.93, 1.05) for y, z in ((DH, zt), (DH, DF), (yb, DF), (yb - .2, DF - .3))])
        # its own little roof
        ex, ey = DW + .26, DH - .26 * (DR - DH) / DW
        zq = lambda y: (RI - y) / k
        q = [np.array([0, DR, zq(DR) - .1]), np.array([0, DR, DF + .34]), np.array([s * ex, ey, DF + .34]), np.array([s * ex, ey, zq(ey) - .1])]
        n = unit([s * (DR - DH), DW, 0])
        m.face([v + n * .09 for v in q], WOOD_D[0], n=n)
        m.face([v - n * .02 for v in q], INN[0], n=-n)
        m.face([q[3] + n * .09, q[2] + n * .09, q[2] - n * .02, q[3] - n * .02], WOOD[0], n=(s, 0, 0))
        G = [[a + (b - a) * u + n * t for u, t in ((0, .16), (.5, .20 * r.uniform(.9, 1.2)), (r.uniform(.94, 1.04), .10))] for a, b in ((q[0] + n * .1, q[3] + n * .1), ((q[0] + q[1]) / 2 + n * .1, (q[3] + q[2]) / 2 + n * .1), (q[1] + n * .1, q[2] + n * .1))]
        for i in range(2):
            for j in range(2):
                m.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], [SNOW, SNOW, SNOW if j == 0 else SNOW_SIDE, SNOW if j == 0 else SNOW_SIDE], n=n)
            m.face([G[i][2], G[i + 1][2], G[i + 1][2] - n * .16, G[i][2] - n * .16], [SNOW_SIDE, SNOW_SIDE, SNOW_LOW, SNOW_LOW], n=(s, 0, 0))
        m.face([G[2][0], G[2][1], G[2][2], G[2][2] - n * .16, q[1] + n * .05], SNOW_SIDE, n=(0, 0, 1))
        m.timber((0, DR + .02, DF + .37), (s * (ex + .03), ey, DF + .37), .07, .18, WOOD, ch=0, up=n)
        m.icicles((s * ex, ey - .02, 1.6), (s * ex, ey - .02, DF + .3), 2, .12, .4, .035)
        p.lump([v + n * t for v in q for t in (.12, -.03)])
    snowramp(p, (0, FL, DF + .04), (0, 0, DF + 2.9), 1.75)
    # ---- the attic
    fw = (RI - FL) / k
    p.inside(lambda: m.planks([(-X, FL, fw), (X, FL, fw), (X, FL, -fw), (-X, FL, -fw)], 9, GREY_WOOD, gap=.02))
    p.wall((0, FL - .25, 0), (2 * X, .5, 2 * fw))

    def attic():
        for x in (-2.3, 2.3):
            m.timber((x, 3.05, -1.2), (x, 3.05, 1.2), .14, .16, WOOD, ch=0, skip="zZ")
        b = np.array([-2.75, FL, -.55])
        m.bar(b + [0, .14, 0], (.92, .26, 1.95), {"Y": lin("#7A8269"), **{q: lin("#5E664F") for q in "xXzZ"}}, skip="y", tap=(.94, .97))
        m.bar(b + [0, .30, -.72], (.66, .15, .34), BONE * .85, skip="y", tap=(.85, .7))
        m.bar(b + [.05, .30, .35], (.86, .08, 1.0), RUST_D, rot("y", -4), skip="y")
        c = np.array([2.65, FL, -.5])
        m.bar(c + [0, .22, 0], (.62, .44, 1.0), m.tone(WOOD, .05), skip="y")
        m.lathe([(.31, 0), (.31, 1.0)], 8, rot("x", 90), c + [0, .44, -.5], col=WOOD[0], shine=.12)
        for z in (-.3, .3):
            m.lathe([(.325, -.03), (.325, .03)], 8, rot("x", 90), c + [0, .44, z], col=IRON, shine=.3, cap0=False, cap1=False)
        m.bar((2.55, FL + .21, 1.1), (.5, .42, .4), m.tone(GREY_WOOD, .05), rot("y", 20), skip="y")
        m.bar((2.55, FL + .45, 1.1), (.30, .06, .22), {"Y": BONE, **{q: RUST_D for q in "xXzZ"}}, rot("y", -8), skip="y")
        # the stairwell: the lake stands in it, frozen to the boards
        w = np.array([.75, FL + .012, -1.15])
        m.face([w + [x, 0, z] for x, z in ((-.62, -.45), (.62, -.45), (.62, .45), (-.62, .45))], [ICE_DEEP * .8, ICE_DEEP, ICE, ICE_DEEP], .42, n=UP)
        for x, z, a, l in ((0, -.48, 0, 1.36), (0, .48, 0, 1.36), (-.65, 0, 90, 1.0), (.65, 0, 90, 1.0)):
            m.bar(w + [x, .03, z], (l, .09, .10), WOOD[3], rot("y", a), skip="y")
        m.snowcap([(-.55, FL + .01, 2.3), (.5, FL + .01, 2.35), (.65, FL + .01, 1.6), (.1, FL + .01, 1.25), (-.5, FL + .01, 1.7)], .07)
    p.inside(attic)
    l = np.array([-1.0, RI - 1.25, 0])
    m.pole([l, l + UP * 1.1], .012, IRON, 3, cap=False)
    m.lantern(l, 1.05)
    p.fires.append((l - UP * .7, 5.5))
    p.points["Fire"] = tuple(l - UP * .32)
    p.wall((-2.75, FL + .15, -.55), (.94, .34, 1.97))
    p.wall((2.65, FL + .38, 0), (.66, .76, 2.0))
    # chimney
    m.bar((2.1, RI + .25, -.75), (.72, 2.1, .62), {**{q: m.tone(BRICK, .05) for q in "xXzZ"}, "Y": BRICK[0]}, skip="y")
    m.bar((2.1, RI + 1.26, -.75), (.86, .14, .76), BRICK[3])
    m.snowbox((2.1, RI + 1.32, -.75), (.82, .72), .17, n=6)
    p.wall((2.1, RI + .1, -.75), (.86, 2.5, .76))
    floes(p, X, Z + .1, 12, .2, .55, skip=((.02, .27),))
    lean(p, -1.2, -1.6)


def drowned_house_c(p):
    """A merchant's house with a stepped gable. The roof behind it has let go; the hoist over the loft door has not."""
    m = p.m
    r = m.r
    X, Z, EA, RI = 2.4, 3.3, 2.3, 5.2
    # ---- the front: stepped, a head higher than the roof
    S = Side((-X, Z), (X, Z))
    steps = [(0, 2.75), (.72, 3.75), (1.44, 4.75), (1.95, 5.75)]
    door_ = (1.82, 2.98, 1.35, 3.25)
    win = [(.45, 1.25, .35, 1.75), (3.55, 4.35, .35, 1.75)]
    hs = win + [door_]
    for i, (s0, top) in enumerate(steps):
        lo = -.3 if i == 0 else steps[i - 1][1]
        a, b = s0, 2 * X - s0
        rows = 6 if i == 0 else 2
        limewash(p, S, lo, top, [h for h in hs if h[0] > a], a, b, spots=(((.3, 1.95, 4), (4.42, -.05, 3)), ((3.5, 2.85, 4),), ((1.75, 3.85, 3),), ((2.62, 5.0, 3),))[i])
        for e in (-1, 1):       # the end of each step and its coping
            x = S.at(a if e < 0 else b, 0)[0]
            m.face([(x, lo, Z), (x, lo, Z - .42), (x, top, Z - .42), (x, top, Z)], WASH[2] * .9, n=(e, 0, 0))
        m.face(S.quad(a, b, lo, top, -.42, True), m.tone(WASH, .04) * .85, n=-S.n)
        nx = steps[i + 1][0] if i < 3 else None
        for e in (-1, 1) if nx is not None else (0,):
            x0, x1 = (a - .06, nx + .02) if nx is not None else (a - .06, b + .06)
            c = S.at((x0 + x1) / 2, top + .06, -.2)
            c[0] *= 1 if e <= 0 else -1
            m.bar(c, (x1 - x0, .14, .60), {"Y": ROCK[2], **{k: ROCK[0] for k in "xXzZy"}}, skip="y" + ("" if nx is None else "X" if e < 0 else "x"))
            m.snowbox(c + UP * .06, (x1 - x0, .56), .20, n=4)
        p.wall(S.at((a + b) / 2, (lo + top) / 2, -.21), (b - a, top - lo, .44), S.M)
    for h in win:
        pane(p, S, h, 2, 3, deep=.10)
        if not p.lod:
            for e in (-1, 1):       # shutters, one hanging
                s = h[0] - .27 if e < 0 else h[1] + .27
                M = S.M @ rot("z", -14 if (e > 0 and h is win[0]) else 0)
                m.bar(S.at(s, (h[2] + h[3]) / 2, .05), (.42, h[3] - h[2] + .06, .05), m.tone(RED, .05), M, skip="zy")
    # loft door and hoist
    if not p.lod:
        m.planks(S.quad(*door_[:4], -.10), 5, WOOD, dirt=.3)
        frame_door(p, S, door_, .14, WOOD_D, th=.1, out=.05)
        for a, n in ((door_[0], S.d), (door_[1], -S.d)):
            m.face([S.at(a, door_[2]), S.at(a, door_[3]), S.at(a, door_[3], -.10), S.at(a, door_[2], -.10)], BRICK[2] * .8, n=n)
        for y in (1.7, 2.8):
            m.bar(S.at(2.4, y, -.075), (1.05, .09, .03), IRON, S.M, skip="z")
        m.snowstrip(S.at(door_[0], door_[2], .02), S.at(door_[1], door_[2], .02), .2, .09, seg=1)
    m.timber((0, 4.35, Z - .3), (0, 4.35, Z + 1.35), .18, .22, WOOD, ch=0, snow=.09)
    m.timber((0, 3.75, Z + .02), (0, 4.28, Z + .75), .11, .13, WOOD_D, ch=0, skip="zZ")
    if not p.lod:
        m.lathe([(.13, -.05), (.13, .05)], 6, rot("z", 90), (0, 4.10, Z + 1.15), col=IRON_L, shine=.3)
        m.pole([(0, 4.0, Z + 1.15), (0, 2.35, Z + 1.20)], .022, STRAW * .7, 3, cap=False)
        m.pole([(0, 2.38, Z + 1.20), (0, 2.12, Z + 1.20), (.10, 2.04, Z + 1.20), (.17, 2.14, Z + 1.20)], .024, IRON, 3)
        # the shop's sign: a fish, for whoever could not read
        m.pole([(1.98, 2.35, Z), (1.98, 2.35, Z + .95)], .025, IRON, 3)
        fish = [(-.42, .0), (-.18, .16), (.12, .14), (.30, .03), (.46, .15), (.46, -.15), (.30, -.03), (.12, -.14), (-.18, -.16)]
        Mf = rot("y", 90)
        m.cut(fish, -.02, .02, BRASS, Mf, (1.98, 2.05, Z + .52), ch=0, side=BRASS_D)
    # iron ties
    for x in (-1.75, 1.75) if not p.lod else ():
        m.strokes([[(-.14, .16), (.14, -.16)], [(-.14, -.16), (.14, .16)]], .05, IRON_D, E, (x, 2.35, Z), lift=.035)
    # ---- the long walls and what is left of the roof
    for s in (1, -1):
        q = Side((X, Z - .42), (X, -Z)) if s > 0 else Side((-X, -Z), (-X, Z - .42))
        h = [(1.0, 1.8, .45, 1.55), (4.0, 4.8, .45, 1.55)]
        limewash(p, q, -.3, EA, h, spots=((2.7, .5, 5), (5.6, 1.5, 4)))
        for w in h:
            pane(p, q, w, 1, 2, deep=.08, broken=s < 0)
        p.wall(q.at(q.L / 2, 1.0, -.14), (q.L, 2.6, .28), q.M)
    B_ = Side((X, -Z), (-X, -Z))
    limewash(p, B_, -.3, EA, spots=((1.1, .9, 5),))
    gable(p, B_, EA, X, RI - EA, WOOD, 1.8)
    p.lump([B_.at(s, y, z) for z in (0, -.2) for s, y in ((0, -.2), (2 * X, -.2), (0, EA), (2 * X, EA), (X, RI))])
    zm = .35         # behind this the roof still holds
    roof(p, -Z - .35, zm, RI, EA, X, .35, snow=.27, tiles=(3, 3), col=SLATES, inside=False, ice=(4, 4), nu=3, rag=.2, barge=(True, False))
    k = (RI - EA) / X
    for s in (-1, 1):
        n = unit([-s * k, -1, 0])
        m.face([(0, RI - .03, -Z - .35), (0, RI - .03, zm), (s * (X + .35), EA - k * .35 - .03, zm), (s * (X + .35), EA - k * .35 - .03, -Z - .35)], WOOD_D[0], n=n)
        for i, z in enumerate((.95, 1.65, 2.35)):
            t = 1.0 if (i + (s > 0)) % 3 else .55
            a, b = np.array([s * (X + .1), EA - .02, z]), np.array([0, RI - .06, z])
            m.timber(a, a + (b - a) * t, .12, .16, WOOD, ch=0, up=-n, skip="z")
            if t == 1 and i == 1 and not p.lod:
                m.snowstrip(a - n * .08, a + (b - a) * t * .9 - n * .08, .13, .06, seg=1)
    m.timber((0, RI - .1, zm - .1), (0, RI - .1, Z - .4), .14, .18, WOOD_D, ch=0)
    # the loft below the hole is full of snow
    G = [[np.array([x, EA - .35 + .75 * math.exp(-((x + .5) ** 2) / 2.2 - (z - 1.3) ** 2 / 2.5) + r.uniform(-.08, .08), z]) for x in np.linspace(-X + .02, X - .02, 4 if not p.lod else 2)] for z in np.linspace(-Z + .1 if p.lod else -.6, Z - .42, 4 if not p.lod else 2)]
    for i in range(len(G) - 1):
        for j in range(len(G[0]) - 1):
            m.face([G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]], [mix(SNOW, SNOW_SIDE, r.uniform(0, .25)) for _ in range(4)], n=UP)
    p.wall((0, EA - .30, 0), (2 * X - .1, .5, 2 * Z - .3))
    floes(p, X, Z, 9)
    lean(p, -2.4, 1.5)


def drowned_spire(p):
    """The church, or the last of it: the tower stands in the lake up to its bell openings. The bell is still up there."""
    m = p.m
    r = m.r
    W, H = 2.05, 4.9
    op = (W - .68, W + .68, .75, 3.05)
    rise = .85
    for a in range(4):
        R = rot("y", 90 * a)
        c = lambda x, z: tuple((R @ np.array([x, 0, z]))[[0, 2]])
        S = Side(c(-W, W), c(W, W))
        if p.lod:
            m.face(S.quad(0, S.L, -.3, H), m.tone(ROCK, .04), n=S.n)
            m.face(S.quad(*op[:3], op[3] + .6, .02), P.SHADOW * .35, n=S.n)
        else:
            arch = [(op[0] + (op[1] - op[0]) * (1 - math.cos(t)) / 2, op[3] + rise * math.sin(t) ** .8) for t in np.linspace(0, PI, 7)]
            for q in ((0, op[0], -.3, op[3], 6, 1), (op[1], S.L, -.3, op[3], 6, 1), (op[0], op[1], -.3, op[2], 2, 2)):
                m.masonry(S.quad(*q[:4]), q[4], q[5], ROCK, proud=.12, relief=.06, gap=.018, moss=.10)
            top = H - .35
            for (x0, y0), (x1, y1) in zip([(0, op[3])] + arch, arch + [(S.L, op[3])]):
                if x1 - x0 > .01:
                    k = m.tone(ROCK, .10)
                    m.face([S.at(x0, y0), S.at(x1, y1), S.at(x1, top), S.at(x0, top)], k, n=S.n)
            for (x0, y0), (x1, y1) in zip([(op[0], op[2])] + arch, arch + [(op[1], op[2])]):       # the depth of the opening
                o = np.array([(x0 + x1) / 2 - W, (y0 + y1) / 2 - 2.2])
                m.face([S.at(x0, y0), S.at(x1, y1), S.at(x1, y1, -.42), S.at(x0, y0, -.42)], [ROCK[1]] * 2 + [ROCK[1] * .4] * 2, n=S.d * -o[0] - UP * o[1])
            for i in range(len(arch) - 1):       # voussoirs, proud of the wall
                (x0, y0), (x1, y1) = arch[i], arch[i + 1]
                e = lambda x, y: (W + (x - W) * 1.32, op[3] + (y - op[3]) * 1.28 + .02)
                k = m.tone(ROCK, .10) * 1.12
                q = [S.at(x0, y0, .07), S.at(x1, y1, .07), S.at(*e(x1, y1), .07), S.at(*e(x0, y0), .07)]
                m.face(q, k, n=S.n)
                m.face([q[3], q[2], q[2] - S.n * .07, q[3] - S.n * .07], np.minimum(k * 1.2, 1), n=S.at(*e(x0, y0)) - S.at(W, op[3]))
            m.bar(S.at(W, op[2] - .06, .05), (1.75, .16, .34), ROCK[2], S.M, skip="z")
            m.snowstrip(S.at(op[0], op[2] + .02, -.02), S.at(op[1], op[2] + .02, -.02), .34, .13, seg=1)
            for s in (.0, S.L):       # buttress strips on the corners
                m.bar(S.at(s + (.28 if s == 0 else -.28), (H - .35) / 2 - .15, .06), (.56, H - .1, .14), m.tone(ROCK, .06), S.M, skip="zyY")
        m.bar(S.at(W, H - .20, .08), (2 * W + .42, .34, .30), ROCK[2] * .95, S.M, skip="z")
        m.snowstrip(S.at(-.1, H - .04, .12), S.at(S.L + .1, H - .04, .12), .24, .12, seg=1)
        m.icicles(S.at(.2, H - .36, .16), S.at(S.L - .2, H - .36, .16), 5, .2, .7, .05)
        p.wall(S.at(W, -.05 + op[2] / 2, -.2), (2 * W, op[2] + .3, .4), S.M)
        for s in (op[0] / 2, S.L - op[0] / 2):
            p.wall(S.at(s, H / 2, -.2), (op[0], H, .4), S.M)
        p.wall(S.at(W, (op[3] + .4 + H) / 2, -.2), (2 * W, H - op[3] - .4, .4), S.M)
    # ---- inside: a frozen floor and the bell
    if not p.lod:
        m.face([(-W + .4, .42, W - .4), (W - .4, .42, W - .4), (W - .4, .42, -W + .4), (-W + .4, .42, -W + .4)], [ICE_DEEP, ICE, ICE_DEEP, ICE * .9], .25, n=UP)
        for a in range(4):
            R = rot("y", 90 * a)
            q = Side(tuple((R @ np.array([W - .42, 0, -W + .42]))[[0, 2]]), tuple((R @ np.array([-W + .42, 0, -W + .42]))[[0, 2]]))
            for x0, x1, y0, y1 in ((0, .95, .3, H), (q.L - .95, q.L, .3, H), (.95, q.L - .95, 3.7, H)):
                m.face(q.quad(x0, x1, y0, y1), ROCK[3] * .35, n=-q.a)
        m.timber((-W + .3, 3.72, 0), (W - .3, 3.72, 0), .26, .28, WOOD_D, ch=0, skip="zZ")
        b = np.array([0, 3.5, 0])
        m.lathe([(.56, -1.05, BRASS_D), (.53, -.98, BRASS), (.40, -.55, BRASS_D), (.33, -.22, BRASS_D), (.20, -.06, BRASS), (.07, .0)], 9, t=b, shine=.35, cap0=False)
        m.lathe([(.50, -1.03), (.36, -.6)], 7, t=b, col=P.SHADOW * .3, cap0=False, cap1=True)
        m.lathe([(.09, -1.22, IRON), (.11, -1.12), (.03, -.9)], 5, t=b, col=IRON, cap1=False)
    p.wall((0, .1, 0), (2 * W - .7, .64, 2 * W - .7))
    # ---- the spire: square at the foot, eight sides above
    n = 8
    y0, y1, y2 = H - .04, H + 1.25, 12.0
    sq = [np.array([math.cos(t) * (W + .30) / max(abs(math.cos(t)), abs(math.sin(t))), y0, -math.sin(t) * (W + .30) / max(abs(math.cos(t)), abs(math.sin(t)))]) for t in PI / 8 + np.arange(n) * PI / 4]
    oc = lambda R, y: [np.array([math.cos(t) * R, y, -math.sin(t) * R]) for t in PI / 8 + np.arange(n) * PI / 4]
    ring_ = [sq, oc(1.52, y1), oc(1.02, 6.15 + 2.0), oc(.52, 10.1), [np.array([0, y2, 0])] * n] if not p.lod else [sq, oc(1.52, y1), [np.array([0, y2, 0])] * n]
    for i in range(len(ring_) - 1):
        for j in range(n):
            k = (j + 1) % n
            a, b, c, d = ring_[i][j], ring_[i][k], ring_[i + 1][k], ring_[i + 1][j]
            if i == 0 and j % 2 == 0:       # the corner of the square belongs to this side
                t = PI / 8 + (j + .5) * PI / 4
                cr = np.array([math.copysign(W + .30, math.cos(t)), y0, -math.copysign(W + .30, math.sin(t))])
                m.face([a, cr, d], m.tone(SLATES, .10), n=[math.cos(t), 1, -math.sin(t)])
                m.face([cr, b, c], m.tone(SLATES, .10), n=[math.cos(t), 1, -math.sin(t)])
                m.face([cr, c, d], m.tone(SLATES, .10), n=[math.cos(t), 1, -math.sin(t)])
                continue
            out = (a + b) / 2 * [1, 0, 1] + UP * .5
            last = i == len(ring_) - 2
            if p.lod or last:
                m.face([a, b, c] if last else [a, b, c, d], m.tone(SLATES, .10), n=out)
                continue
            for u in range(2):        # two courses of slate
                e = lambda p0, p1, v: p0 + (p1 - p0) * v
                q = [e(a, d, u / 2), e(b, c, u / 2), e(b, c, (u + 1) / 2), e(a, d, (u + 1) / 2)]
                k_ = m.tone(SLATES, .12)
                m.face([q[0] + unit(out) * .05, q[1] + unit(out) * .05, q[2], q[3]], [k_, k_, k_ * .85, k_ * .85], n=out)
    if not p.lod:       # dark behind the joints between the slates
        for i in range(len(ring_) - 2):
            for j in range(n):
                f = lambda v: v * [.955, 1, .955] - UP * .02
                k = (j + 1) % n
                m.face([f(ring_[i][j]), f(ring_[i][k]), f(ring_[i + 1][k]), f(ring_[i + 1][j])], SLATES[2] * .45, n=(ring_[i][j] + ring_[i][k]) * [1, 0, 1])
    # snow on the side the wind does not reach
    for j in (1, 2, 3, 6) if not p.lod else (2,):
        k = (j + 1) % n
        for i, (t0, t1, th) in enumerate(((.05, .85, .16), (.08, .70, .13)) if not p.lod else ((.1, .8, .16),)):
            a, b, c, d = ring_[i][j], ring_[i][k], ring_[i + 1][k], ring_[i + 1][j]
            o = unit((a + b) / 2 * [1, 0, 1] + UP * .5)
            e = lambda u, v: (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
            lo = [e(u, t0 + r.uniform(0, .14)) + o * .06 for u in (.02, .5, .98)]
            hi = [e(u, t1 + r.uniform(-.15, .1)) + o * .06 for u in (.10, .5, .90)]
            md = [(x + y) / 2 + o * th for x, y in zip(lo, hi)]
            for v in range(2):
                m.face([lo[v], lo[v + 1], md[v + 1], md[v]], [SNOW_LOW, SNOW_LOW, SNOW, SNOW], n=o - UP * .3)
                m.face([md[v], md[v + 1], hi[v + 1], hi[v]], [SNOW, SNOW, SNOW_SIDE, SNOW_SIDE], n=o + UP * .3)
    # ring cross, bent
    m.lathe([(.10, 0, BRASS_D), (.13, .12, BRASS), (.05, .24)], 6, t=(0, y2 - .22, 0), col=BRASS, shine=.3)
    Mx = rot("z", -9)
    o = np.array([0, y2 - .05, 0])
    ir = mix(IRON, RUST_D, .25)
    m.bar(o + Mx @ np.array([0, .75, 0]), (.09, 1.5, .08), ir, Mx)
    m.bar(o + Mx @ np.array([0, .95, 0]), (.95, .09, .08), ir, Mx)
    if not p.lod:
        q = [np.array([math.cos(t) * .30, .95 + math.sin(t) * .30, 0]) for t in np.arange(9) * PI / 4]
        for a, b in zip(q, q[1:]):
            m.timber(o + Mx @ a, o + Mx @ b, .06, .07, (ir,), ch=0, up=(0, 0, 1), skip="zZ")
    p.lump([v for v in sq] + [np.array([x * (W + .3), y0, z * (W + .3)]) for x in (-1, 1) for z in (-1, 1)] + oc(1.52, y1))
    p.lump(oc(1.52, y1) + [np.array([0, y2 + .8, 0])])
    p.points["Bell"] = (0, 3.5, 0)
    floes(p, W + .1, W + .1, 14, .35, .95)
    lean(p, -3.0, 4.2)


def street_lamp(p):
    """One of the street's lamps. The ice has it by the middle of the post, and it still burns."""
    m = p.m
    H = 2.35
    c = mix(IRON, P.SHADOW, .25)
    m.lathe([(.10, -.2, c), (.085, .35, c * 1.1), (.055, .50), (.045, H - .5, c * 1.15), (.075, H - .42), (.05, H - .30)], 6, col=c, shine=.25, cap0=False, cap1=False)
    m.timber((-.36, H - .62, 0), (.36, H - .62, 0), .035, .04, (c,), ch=0)
    for s in (-1, 1):
        m.pole([(s * .06, H - .95, 0), (s * .22, H - .78, 0), (s * .20, H - .62, 0)], .016, c, 3)
    y = H - .30
    m.lathe([(.10, 0, c), (.13, .04, c)], 6, t=(0, y, 0), col=c, cap0=True)
    m.lathe([(.115, 0, P.GLOW), (.165, .20, P.GLOW_HOT), (.19, .38, P.GLOW)], 6, t=(0, y + .04, 0), em=.98, shine=.05, cap0=False, cap1=False)
    for i in range(6):
        t = i * PI / 3
        m.timber((math.cos(t) * .125, y + .03, -math.sin(t) * .125), (math.cos(t) * .20, y + .44, -math.sin(t) * .20), .022, .022, (c,), ch=0, up=(math.cos(t), 0, -math.sin(t)), skip="zZ")
    m.lathe([(.25, 0, c), (.09, .17, c * 1.2), (.03, .33, IRON_L)], 6, t=(0, y + .43, 0), col=c, shine=.25, cap0=True)
    m.snowcap([(math.cos(t) * .23, y + .47, math.sin(t) * .23) for t in np.arange(5) * PI * .4], .10, lip=.5, dome=.9)
    m.icicles((-.2, y + .43, .12), (.22, y + .43, .1), 2, .10, .26, .022)
    m.snowstrip((-.33, H - .60, 0), (.33, H - .60, 0), .05, .045, seg=1)
    for i in range(5):
        a = i * 1.3 + .3
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]])
        h = m.r.uniform(.14, .34)
        m.face([d * .5 - s * .22 - UP * .05, d * .55 + s * .2 - UP * .05, d * .09 + s * .08 + UP * h, d * .09 - s * .1 + UP * h * .8], [ICE, ICE, ICE_PALE, ICE_PALE], .06, n=d + UP)
    m.drift((.12, 0, -.2), .75, .6, .2, n=6)
    p.lump([(math.cos(t) * .10, v, math.sin(t) * .10) for t in np.arange(6) * PI / 3 for v in (-.2, H - .3)])
    p.lump([(math.cos(t) * .2, v, math.sin(t) * .2) for t in np.arange(6) * PI / 3 for v in (H - .3, H + .3)])
    p.points["Flame"] = (0, y + .25, 0)
    lean(p, 2.5, -5.0)


NOTE = {
    "drowned_house_a": "stands in the ice up to its upper windows; not to be entered",
    "drowned_house_b": "the drift in front leads through the dormer into the attic, 0.52 m above the ice",
    "drowned_house_c": "stepped gable to +Z; not to be entered, but the snow in its broken roof can be stood on",
    "drowned_spire": "the bell hangs at Bell and is part of the tower",
    "street_lamp": "leans; the light is at Flame",
}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    globals()[name](p)
    t = bake(p, path, name + ("_lod" if lod else ""), GEN)
    return t, ({} if lod else dict(note=NOTE[name] + "; y = 0 is the ice"))
