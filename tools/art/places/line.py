"""The Long Line: what the railway and the cable left behind on the way up. Everything that is travelled along runs along z."""
from craft import *
from house import *

GEN = "tools/art/places/line.py"


def watchtower(p):
    """Stone to 6 m, timber to 9.2, an open platform under a pyramid roof. The stair climbs round the outside: right, back, left, and in at the front."""
    m = p.m
    r = m.r
    H1, H2, H3 = 6.0, 9.2, 11.75
    B0, B1, PL = 2.62, 2.28, 2.62
    q = lambda k, h, yaw: rot("y", yaw) @ np.array([k, h, 0])
    W = lambda y: B0 + (B1 - B0) * y / H1
    # ---- stone
    for a in range(4):
        R = rot("y", 90 * a)
        c = lambda x, y, z: R @ np.array([x, y, z])
        d = .30 if not p.lod else 0
        m.masonry([c(-B0 + d, -.1, B0), c(B0 - d, -.1, B0), c(B1 - d, H1, B1), c(-B1 + d, H1, B1)], 6, 3, ROCK, proud=.14, relief=.10, gap=.02, moss=.10)
        if not p.lod:
            for i in range(6):        # corner stones, long and short by turns
                y0, y1 = H1 * i / 6 - (.1 if i == 0 else 0), H1 * (i + 1) / 6
                k0, k1 = W(max(y0, 0)) + .05, W(y1) + .05
                l0, l1 = (.95, .50) if (i + a) % 2 else (.50, .95)
                co = m.tone(ROCK, .10) * 1.06
                P_ = [c(k - x, y, k - z) for k, y in ((k0, y0 + .003), (k1, y1 - .003)) for x, z in ((0, 0), (l0, 0), (l0, .3), (.3, l1), (0, l1))]
                m.hull(P_, lambda n, _, co=co: np.clip(co * (1 + .16 * n[1] + r.uniform(-.05, .05)), 0, 1), skip=lambda n, ct, cc=c(1, 0, 1): n @ cc < .25)
    # string course the timber stands on
    for a in range(4):
        R = rot("y", 90 * a)
        m.timber(R @ np.array([-B1 - .22, H1 + .12, B1 + .02]), R @ np.array([B1 + .22, H1 + .12, B1 + .02]), .34, .30, WOOD_D, ch=0)
        m.snowstrip(R @ np.array([-B1 - .1, H1 + .26, B1 + .08]), R @ np.array([B1, H1 + .26, B1 + .08]), .30, .13, seg=1)
    # ---- timber shaft
    s = B1 - .12
    for a in range(4):
        R = rot("y", 90 * a)
        c = lambda x, y, z: R @ np.array([x, y, z])
        m.planks([c(-s, H1 + .25, s - .08), c(s, H1 + .25, s - .08), c(s, H2 - .3, s - .08), c(-s, H2 - .3, s - .08)], 11, RED if a == 0 else WOOD, cut=0, dirt=.3)
        m.timber(c(s, H1 + .1, s), c(s, H3 + .1, s), .28, .28, WOOD, up=R @ np.array([0, 0, 1.0]), skip="zZ")
        if not p.lod:
            m.timber(c(-s, H1 + .45, s + .02), c(s, H2 - .55, s + .02), .15, .16, WOOD_D, ch=0, up=c(0, 0, 1), skip="zZ")
            for x in (-1, 1):         # brackets under the platform
                m.timber(c(x * (s - .02), H2 - 1.15, s), c(x * (s - .02), H2 - .22, PL + .12), .16, .18, WOOD, ch=0, up=c(1, 0, 0), skip="zZ")
        S = Side(c(-s, 0, s - .08)[[0, 2]], c(s, 0, s - .08)[[0, 2]])
        if a in (1, 3):
            window(p, S, (s - .30, s + .30, H1 + 1.25, H1 + 2.0), nx=1, ny=2, snow=.05, deep=-.02)
    # ---- platform
    y = H2
    for a in range(4):
        R = rot("y", 90 * a)
        m.timber(R @ np.array([-PL - .1, y - .20, PL]), R @ np.array([PL + .1, y - .20, PL]), .22, .26, WOOD, ch=0)
    p.inside(lambda: m.planks([(-PL, y, PL), (PL, y, PL), (PL, y, -PL), (-PL, y, -PL)], 11, GREY_WOOD, gap=.02))
    m.face([(-PL, y - .1, PL), (PL, y - .1, PL), (PL, y - .1, -PL), (-PL, y - .1, -PL)], WOOD_D[0] * .8, n=-UP)
    e = PL - .03
    K = dict(h=1.0, mid=1, w=.12, snow=.06)
    rail(p, (e, y, e), (e, y, -e), posts=3, **K)
    rail(p, (e, y, -e), (-e, y, -e), posts=3, ends=(False, True), **K)
    rail(p, (-e, y, -e), (-e, y, e - 1.42), posts=3, ends=(False, True), **K)
    rail(p, (-e, y, e), (e, y, e), posts=3, ends=(True, False), **K)
    for a in range(4):        # knee braces under the eaves
        R = rot("y", 90 * a)
        for x in (-1, 1):
            if not p.lod:
                m.timber(R @ np.array([x * s, H3 - .85, s]), R @ np.array([x * (s - .75), H3 - .02, s]), .12, .14, WOOD, ch=0, skip="zZ")
        m.timber(R @ np.array([-s - .3, H3 + .08, s]), R @ np.array([s + .3, H3 + .08, s]), .20, .24, WOOD, ch=0)
    # ---- roof: four slopes
    ap, ea, X = 13.95, H3 + .02, 3.05
    top = np.array([0, ap, 0])
    for a in range(4):
        R = rot("y", 90 * a)
        c = lambda x, y, z: R @ np.array([x, y, z])
        A, B_ = c(-X, ea, X), c(X, ea, X)
        n = unit(np.cross(B_ - A, top - A))
        und = lambda: [m.face([A * (1 - t0) + top * t0 - n * .06, B_ * (1 - t0) + top * t0 - n * .06] + ([B_ * (1 - t1) + top * t1 - n * .06, A * (1 - t1) + top * t1 - n * .06] if t1 < 1 else [top - n * .06]), m.tone(GREY_WOOD, .08), n=-n) for t0, t1 in ((0, .3), (.3, .6), (.6, 1))]
        p.inside(und)
        if p.lod:
            m.face([A - n * .06, B_ - n * .06, top - n * .06], WOOD_D[0], n=-n)
        rows = 1 if p.lod else 3
        for j in range(rows):
            t0, t1 = j / rows, (j + 1) / rows
            tabs = 1 if p.lod else (4, 3, 2)[j]
            for i in range(tabs):
                e0 = lambda t, u: (A * (1 - u) + B_ * u) * (1 - t) + top * t
                k = m.tone(WOOD_D + (SLATE[0],), .12)
                lo = [e0(max(0, t0 - .03), i / tabs) + n * .07, e0(max(0, t0 - .03), (i + 1) / tabs) + n * .07]
                hi = [e0(t1, (i + 1) / tabs), e0(t1, i / tabs)]
                m.face(lo + (hi if t1 < 1 else [top]), k, n=n)
                if not p.lod:
                    m.face([lo[0], lo[1], lo[1] - n * .08, lo[0] - n * .08], k * .5, n=c(0, 0, 1))
        # snow: a sheet with a torn lower edge
        N = 2 if p.lod else 4
        us = np.linspace(0, 1, N + 1)
        tt = [r.uniform(-.03, .22) if 0 < i < N else -.03 for i in range(N + 1)]
        lo = [(A * (1 - u) + B_ * u) * (1 - t) + top * t + n * .16 for u, t in zip(us, tt)]
        md = [(A * (1 - u) + B_ * u) * (1 - max(.42, t + .18)) + top * max(.42, t + .18) + n * r.uniform(.20, .28) for u, t in zip(us, tt)]
        for i in range(N):
            m.face([lo[i], lo[i + 1], md[i + 1], md[i]], [SNOW_SIDE, SNOW_SIDE, SNOW, SNOW], n=n)
            m.face([lo[i], lo[i + 1], lo[i + 1] - n * .10 - UP * .08, lo[i] - n * .10 - UP * .08], [SNOW_SIDE, SNOW_SIDE, SNOW_LOW, SNOW_LOW], n=c(0, 0, 1))
            m.face([md[i], md[i + 1], top + UP * .22], [SNOW, SNOW, mix(SNOW, SNOW_SIDE, .1)], n=n)
        m.icicles(A + c(.25, 0, 0), B_ - c(.25, 0, 0), 5, .18, .60, .05)
    m.pole([(0, ap - .1, 0), (0, 15.6, 0)], [.07, .045], WOOD, 5 if not p.lod else 3)
    m.pennant((.03, 15.2, 0), 1.7, .62, 28)
    # ---- the stair round the outside
    w, o = 1.15, B0 + .12
    xo = o + w / 2 + .09
    ld = xo + w / 2 + .09
    ys = [0, H2 / 3, 2 * H2 / 3, H2]
    F = [((xo, xo - .75), (xo, -o)), ((o, -xo), (-o, -xo)), ((-xo, -o), (-xo, o - .22 - .75 + .75))]
    F[0] = ((xo, o + .2), (xo, -o))
    F[2] = ((-xo, -o), (-xo, e - 1.40))
    for i, (a, b) in enumerate(F):
        A, B_ = np.array([a[0], ys[i], a[1]]), np.array([b[0], ys[i + 1], b[1]])
        stairs(p, A, B_, w, 10, WOOD if i != 1 else GREY_WOOD, snow=.045, hug="x")
        f = unit((B_ - A) * [1, 0, 1])
        out = np.cross(f, UP)
        rail(p, A + out * (w / 2 + .05), B_ + out * (w / 2 + .05), h=1.0, posts=3, mid=1, w=.10, snow=0)
        g = -out * (w / 2 + .05)
        p.lump([x + g * k + UP * y_ for x in (A, B_) for k in (1, 1.12) for y_ in (.0, 1.0)])
    corner = [(xo, ys[1], -xo), (-xo, ys[2], -xo)]
    for i, (x, y_, z) in enumerate(corner):
        k = w / 2 + .09
        a, b = x - k * (1 if x > 0 else 1), x + k
        m.planks([(x - k, y_, z + k), (x + k, y_, z + k), (x + k, y_, z - k), (x - k, y_, z - k)], 5, GREY_WOOD, gap=.02)
        m.bar((x, y_ - .10, z), (2 * k, .16, 2 * k), WOOD_D[0], skip="Y")
        p.wall((x, y_ - .125, z), (2 * k, .25, 2 * k))
        sx = 1 if x > 0 else -1
        m.timber((x + sx * (k - .10), 0, z - k + .10), (x + sx * (k - .10), y_ - .1, z - k + .10), .20, .20, WOOD, ch=0, up=(0, 0, 1), skip="zZ")
        if not p.lod:
            m.timber((x - sx * .55, y_ - 1.35, z + .55), (x + sx * .35, y_ - .15, z - .35), .14, .16, WOOD_D, ch=0, skip="zZ")
        rail(p, (x - k if i == 0 else x + k, y_, z - k + .05) if i else (x + k - .05, y_, z + k), (x + k - .05, y_, z - k + .05) if i == 0 else (x - k + .05, y_, z - k + .05), h=1.0, posts=2, w=.10, snow=.05)
        if i == 0:
            rail(p, (x + k - .05, y_, z - k + .05), (x - k, y_, z - k + .05), h=1.0, posts=2, ends=(False, True), w=.10, snow=.05)
    # where a bridge can be hung: these two rails are a node of their own
    x, y_, z = corner[1]
    k = w / 2 + .09
    br = p.part("BridgeRail", (x - k + .05, y_, z))
    rail(p, (x - k + .05, y_, z - k + .06), (x - k + .05, y_, z + k), h=1.0, posts=2, ends=(False, True), w=.10, snow=.05, m=br, part="BridgeRail")
    p.points["Bridge"] = (x - k, y_, z)
    # the last landing: from the stair onto the platform
    zt, zb = e + .03, e - 1.40
    m.planks([(-xo - k, y, zt), (-PL, y, zt), (-PL, y, zb), (-xo - k, y, zb)], 5, GREY_WOOD, gap=.02)
    m.bar(((-xo - k - PL) / 2, y - .10, (zt + zb) / 2), (xo + k - PL, .16, zt - zb), WOOD_D[0], skip="Y")
    p.wall(((-xo - k - PL) / 2, y - .125, (zt + zb) / 2), (xo + k - PL, .25, zt - zb))
    for zz in (zt - .15, zb + .15):
        if not p.lod:
            m.timber((-s, H2 - 1.35, zz), (-xo - k + .15, y - .15, zz), .14, .18, WOOD, ch=0, skip="zZ")
    rail(p, (-xo - k + .05, y, zb), (-xo - k + .05, y, zt - .05), h=1.0, posts=2, w=.10, snow=.05)
    rail(p, (-xo - k + .05, y, zt - .05), (-e, y, zt - .05), h=1.0, posts=2, ends=(False, False), w=.10, snow=.05)
    # ---- the life of it
    brazier(p, (.35, y, -.35), 1.15)
    if not p.lod:
        m.block((0, .22, B0 + .42), (1.7, .30, .7), ROCK, cut=.12, sink=True)
        for x in (-1, 1):
            m.block((x * .82, 1.2, B0 - .03), (.42, 2.5, .34), ROCK, cut=.10, jit=.02, cuts=2, sink=True)
        m.block((0, 2.62, B0 - .03), (2.2, .42, .42), ROCK, cut=.12, jit=.03)
        m.snowbox((0, 2.83, B0 + .02), (2.0, .36), .13)
        D = Side((-.62, B0 + .02), (.62, B0 + .02))
        m.planks(D.quad(0, 1.24, .36, 2.42, .05), 5, RED, dirt=.35)
        for yy in (.8, 2.0):
            m.bar(D.at(.62, yy, .075), (1.1, .10, .05), IRON, D.M, skip="z")
        m.bar(D.at(1.02, 1.35, .10), (.04, .18, .05), IRON_L, D.M, skip="z")
        crate(m, (-1.55, y, -1.75), .62, 12, snow=.05)
        barrel(m, (1.75, y, -1.75), .30, .78, snow=0)
        m.lantern((s - .75, H3 - .06, -s + .02), 1.0)
        m.timber((1.5, y + .42, .5), (1.5, y + .42, 1.6), .36, .06, WOOD, ch=0)
        for zz in (.65, 1.45):
            m.bar((1.5, y + .2, zz), (.30, .40, .07), WOOD_D[0], skip="yY")
    m.banner((0, H2 - .45, s + .16), 1.15, 2.5, 0)
    m.bar((0, H2 - .42, s + .14), (1.4, .08, .08), WOOD_D[1])
    boulders(m, [(-2.3, 3.1, 1.5)] if p.lod else [(-2.3, 3.1, 1.5), (-3.3, 2.5, 1.0)])
    m.drift((-1.9, 0, 3.0), 2.4, 1.3, .55, 15)
    m.drift((-3.1, 0, -.4), 1.3, 2.6, .60, 0)
    if not p.lod:
        m.tuft((-3.9, .25, 3.3), .5)
    # ---- collision
    p.lump([(x * W(yy), yy, z * W(yy)) for x in (-1, 1) for z in (-1, 1) for yy in (-.1, H1)])
    p.wall((0, (H1 + H2) / 2, 0), (2 * s, H2 - H1, 2 * s))
    p.wall((0, y - .15, 0), (2 * PL, .30, 2 * PL))
    for x in (-1, 1):
        for z in (-1, 1):
            p.wall((x * s, (y + H3) / 2, z * s), (.28, H3 - y, .28))
    p.lump([(x * X, ea, z * X) for x in (-1, 1) for z in (-1, 1)] + [(0, ap + .1, 0)])
    p.lump([(.35 + math.cos(t) * .38, yy, -.35 + math.sin(t) * .38) for t in np.arange(6) * PI / 3 for yy in (y, y + 1.0)])
    p.wall((-1.55, y + .3, -1.75), (.74, .62, .74))
    p.wall((1.75, y + .4, -1.75), (.56, .8, .56))
    p.wall((1.5, y + .2, 1.05), (.36, .5, 1.1))
    p.points["Fire"] = (.35, y + 1.1, -.35)


def bridge_y(z, sag=.85):
    return -sag * (1 - (z / 6) ** 2)


def footbridge(p):
    """Twelve metres of rope and plank. The deck's ends lie at (0, 0, -6) and (0, 0, 6) and it sags between them."""
    m = p.m
    r = m.r
    w = 1.25
    n = 30
    for i in range(n):
        z = -6 + 12 * (i + .5) / n
        y = bridge_y(z)
        if i in (8, 20):        # one is gone: the gap is a hand wide, nobody falls through
            continue
        c = m.tone(GREY_WOOD if i % 4 else WOOD, .13)
        k = 12 * z / 36 * .85 * 0 + 2 * .85 * z / 36
        M = rot("y", r.uniform(-2.5, 2.5)) @ np.stack([[1, 0, 0], unit([0, 1, -k]), unit([0, k, 1])], 1)
        ln = w + r.uniform(-.06, .16)
        m.bar((r.uniform(-.03, .03), y - .035 + r.uniform(-.008, .008), z), (ln, .06, 12 / n * r.uniform(.80, .92)), {"Y": np.minimum(c * 1.1, 1), "y": c * .55, "z": c * .75, "Z": c * .8, "x": c * .9, "X": c * .9}, M, skip="" if i % 3 == 0 else "xX")
        if r.random() < .5:
            q = r.uniform(.3, .75)
            m.snowbox((r.choice((-1, 1)) * w * (1 - q) * .5, y - .008, z), (w * q, 12 / n * .75), .045, M, n=4)
    zs = np.linspace(-6, 6, 13)
    hy = lambda z: 1.02 - .95 * (1 - (z / 6) ** 2) * .98
    for s in (-1, 1):
        x = s * (w / 2 + .06)
        rp = (STRAW * .8, STRAW * .55)
        for i in range(12):
            z0, z1 = zs[i], zs[i + 1]
            m.pole([(x + s * .05, hy(z0), z0), (x + s * .05, hy(z1), z1)], .038, rp[i % 2], 3, cap=False)
            m.pole([(x, bridge_y(z0) - .07, z0), (x, bridge_y(z1) - .07, z1)], .032, rp[(i + 1) % 2] * .9, 3, cap=False)
        for i in range(12):
            z = (zs[i] + zs[i + 1]) / 2
            z2 = z + (.42 if i % 2 else -.42)
            m.pole([(x, bridge_y(z) - .08, z), (x + s * .05, hy(z2) + .02, z2)], .016, STRAW * .62, 3, cap=False)
        for e in (-1, 1):
            q = np.array([x + s * .06, 0, e * 6.0])
            m.timber(q - UP * .9, q + UP * 1.32 + [s * .03, 0, e * .10], .19, .19, WOOD, up=(0, 0, 1), skip="z")
            m.lathe([(.125, -.07), (.135, 0), (.125, .07)], 6, t=q + UP * 1.02 + [s * .02, 0, e * .07], col=STRAW * .8, shine=.2, cap0=False, cap1=False)
            m.snowbox(q + UP * 1.32 + [s * .03, 0, e * .10], (.24, .24), .09, n=5)
            m.lathe([(.125, -.05), (.125, .06)], 5, t=q - UP * .05, col=STRAW * .7, shine=.2, cap0=False, cap1=False)
            m.pole([q + UP * 1.05 + [0, 0, e * .1], q + [s * .15, -.15, e * 1.15]], .028, STRAW * .7, 3, cap=False)
            p.lump([q + [a * .11, y, b * .11] for a in (-1, 1) for b in (-1, 1) for y in (-.6, 1.3)])
    for e in (-1, 1):
        m.timber((-w / 2 - .25, -.10, e * 6.0), (w / 2 + .25, -.10, e * 6.0), .22, .20, WOOD_D)
    # one length of cloth, so that it can be found in the snow
    m.pennant((w / 2 + .1, 1.22, 6.08), .8, .16, -65)
    k = 10
    zs = np.linspace(-6, 6, k + 1)
    for z0, z1 in zip(zs, zs[1:]):
        p.ramp((0, bridge_y(z0), z0), (0, bridge_y(z1), z1), w + .1, .16)
        for s in (-1, 1):
            x = s * (w / 2 + .10)
            p.lump([(x + a, y(z), z) for a in (-.04, .04) for z in (z0, z1) for y in (lambda z: bridge_y(z) - .1, lambda z: hy(z) + .02)])
    p.points["EndA"], p.points["EndB"] = (0, 0, -6), (0, 0, 6)


def cable_station(p):
    """A winch room of stone and red boards, and in front of it an open dock where the car comes in under the big wheel. The cable leaves the top of the wheel at 4.5 m."""
    m = p.m
    r = m.r
    X, Z0, ZW, Z1, FL = 3.0, -5.2, .5, 5.2, .28
    EA, RI = 4.35, 7.0
    # ---- plinth and floors
    for (z0, z1) in ((Z0 - .15, ZW), (ZW, Z1 + .1)):
        for s in (-1, 1):
            m.masonry([(s * (X + .15), -.1, z1 if s > 0 else z0), (s * (X + .15), -.1, z0 if s > 0 else z1), (s * (X + .15), FL, z0 if s > 0 else z1), (s * (X + .15), FL, z1 if s > 0 else z0)], 1, 4, ROCK, proud=0)
    for z, d in ((Z0 - .15, -1), (Z1 + .1, 1)):
        m.masonry([(-d * (X + .15), -.1, z), (d * (X + .15), -.1, z), (d * (X + .15), FL, z), (-d * (X + .15), FL, z)], 1, 5, ROCK, proud=0)
    m.planks([(-X - .15, FL, Z1 + .1), (X + .15, FL, Z1 + .1), (X + .15, FL, ZW - .2), (-X - .15, FL, ZW - .2)], 13, GREY_WOOD, gap=.02)
    p.inside(lambda: m.planks([(-X, FL, ZW), (X, FL, ZW), (X, FL, Z0), (-X, FL, Z0)], 9, INN, gap=.02))
    # ---- walls of the winch room: stone to the sill, boards above
    dz = lambda a, b, y0, y1, k: (a, b, y0, y1, k)
    east = [dz(1.0, 1.9, 1.65, 2.75, "window"), dz(3.8, 4.7, 1.65, 2.75, "window")]
    west = [dz(1.9, 2.8, 1.65, 2.75, "window")]
    back = [dz(1.2, 2.1, 1.65, 2.75, "window")]
    front = [dz(3.95, 5.15, FL, 2.55, "door"), dz(1.6, 3.4, 3.35, 4.75, "window")]
    sides = [((X, ZW), (X, Z0), east, RED), ((X, Z0), (-X, Z0), back, WOOD), ((-X, Z0), (-X, ZW), west, WOOD), ((-X, ZW), (X, ZW), front, WOOD)]
    for i, (a, b, h, col) in enumerate(sides):
        if i < 3:
            S = wall(p, a, b, FL, 1.35, h, .28, ("stone", ROCK, 2.0), None, reveal=ROCK[2], outk=dict(proud=.2, relief=.07, moss=.12))
            wall(p, a, b, 1.35, EA, h, .28, ("planks", col, 2.5), None, solid=True)
            p.inside(lambda S=S, h=h: clad(m, S, FL, EA, h, "planks", INN, 1.5, z=-.28, back=True, dirt=.1))
            if not p.lod:
                m.timber(S.at(-.05, 1.36, .05), S.at(S.L + .05, 1.36, .05), .16, .14, WOOD_D, ch=0, up=UP)
        else:
            S = wall(p, a, b, FL, EA, h, .24, ("planks", WOOD, 2.4), ("planks", INN, 1.5))
            frame_door(p, S, h[0], .14)
        for q in h:
            if q[4] == "window" and i < 3:
                window(p, S, q, nx=2, ny=2, th=.28)
    # corner posts
    for x in (-1, 1):
        for z in (Z0, ZW):
            m.timber((x * (X + .02), FL, z), (x * (X + .02), EA + .05, z), .26, .26, WOOD, ch=0, up=(0, 0, 1), skip="zZ")
    SB = Side((X, Z0), (-X, Z0))
    gable(p, SB, EA, X, RI - EA, WOOD, 2.0)
    SF = Side((-X, ZW), (X, ZW))
    gable(p, SF, EA, X, RI - EA, WOOD_D, 1.6)
    p.inside(lambda: gable(p, SB, EA, X, RI - EA, INN, 1.0, z=-.28, back=True))
    m.timber((-X - .1, EA, Z0 - .04), (X + .1, EA, Z0 - .04), .14, .20, WOOD_D, ch=0)
    # the emblem on the long side
    if not p.lod:
        SE = Side((X, ZW), (X, Z0))
        k = .86
        c = SE.at(2.85, 3.45, .02)
        m.strokes([[(x * k, y * k) for x, y in ln] for ln in [[(-1.35, -.55), (-.45, .72), (-.08, .22), (.22, .55), (1.25, -.55)], [(-.72, .02), (-.45, .18), (-.28, .0), (-.10, .22)], [(.02, .10), (.22, .18), (.48, .0)]]], .085, mix(P.IVORY, RED[0], .15), SE.M, c, lift=.006)
    # ---- the dock: four stone piers carry posts, plates and a king-post truss
    for x in (-1, 1):
        for z in (ZW + 1.15, Z1 - .45):
            w0, w1, h = .62, .46, 1.75
            for i in range(3):
                y0, y1 = FL * 0 + h * i / 3, h * (i + 1) / 3
                q = lambda y: w0 + (w1 - w0) * y / h
                co = m.tone(ROCK, .10)
                m.hull([(x * (X - .28) + a * q(y) * r.uniform(.94, 1.04), y, z + b * q(y) * r.uniform(.94, 1.04)) for y in (y0 + .002, y1 - .002) for a in (-1, 1) for b in (-1, 1)], lambda n, _, co=co: np.clip(co * (1 + .2 * n[1] + r.uniform(-.05, .05)), 0, 1), skip=lambda n, _, i=i: n[1] < -.5 or (i < 2 and n[1] > .5))
            if x > 0 or z > 3:
                m.snowbox((x * (X - .28), h, z), (.84, .84), .12, n=6)
            m.timber((x * (X - .28), h - .05, z), (x * (X - .28), EA + .02, z), .28, .28, WOOD, up=(0, 0, 1), skip="zZ")
            if not p.lod:
                for d in (-1, 1):
                    m.timber((x * (X - .28), EA - .95, z), (x * (X - .28), EA - .08, z + d * .85), .13, .15, WOOD, ch=0, skip="zZ")
                m.timber((x * (X - .28), EA - .95, z), (x * (X - 1.15), EA - .08, z), .13, .15, WOOD, ch=0, skip="zZ")
            p.lump([(x * (X - .28) + a * w0, y, z + b * w0) for a in (-1, 1) for b in (-1, 1) for y in (0, h * .6)] + [(x * (X - .28) + a * w1, h, z + b * w1) for a in (-1, 1) for b in (-1, 1)])
            p.wall((x * (X - .28), (h + EA) / 2, z), (.28, EA - h, .28))
        m.timber((x * (X - .1), EA + .02, ZW), (x * (X - .1), EA + .02, Z1 + .55), .24, .26, WOOD, ch=0)
    for z in (Z1 - .45,) if p.lod else (ZW + 1.15, Z1 - .45):
        m.timber((-X, EA + .05, z), (X, EA + .05, z), .24, .28, WOOD, ch=0)
        m.timber((0, EA + .15, z), (0, RI - .1, z), .20, .20, WOOD, ch=0, up=(0, 0, 1), skip="zZ")
        for x in (-1, 1):
            m.timber((0, EA + .55, z), (x * 1.55, EA + 1.30, z), .15, .16, WOOD, ch=0, skip="zZ")
    # ---- roof
    roof(p, Z0 - .45, Z1 + .75, RI, EA, X, .62, snow=.26, tiles=(2, 5), ice=(9, 9), nu=7, rag=.14, under=INN)
    # a louvre on the ridge, with what is left of a wind vane
    m.bar((0, RI + .42, -2.6), (.85, .85, 1.05), {**{k: WOOD_D[1] for k in "xXy"}, "z": WOOD_D[0], "Z": WOOD_D[0], "Y": WOOD_D[2]}, skip="yY")
    for s in (-1, 1):
        m.face([(0, RI + 1.14, -3.25), (0, RI + 1.14, -1.95), (s * .60, RI + .76, -1.95), (s * .60, RI + .76, -3.25)], WOOD_D[0], n=(s * .5, 1, 0))
        m.face([(0, RI + 1.14, -3.25), (0, RI + 1.14, -1.95), (s * .60, RI + .76, -1.95), (s * .60, RI + .76, -3.25)], WOOD_D[2], n=(s * -.5, -1, 0))
        m.face([(0, RI + 1.12, -2.6 + s * .53), (.45, RI + .84, -2.6 + s * .53), (-.45, RI + .84, -2.6 + s * .53)], WOOD_D[0], n=(0, 0, s))
        m.blanket((0, RI + 1.16, -3.28), (0, 0, 1.36), (s * .64, -.40, 0), .15, nu=2, nv=2, lap=.05)
    if not p.lod:
        m.pole([(0, RI + 1.2, -2.6), (0, RI + 2.35, -2.6)], .03, IRON, 3)
        m.bar((0, RI + 1.95, -2.6), (.04, .04, 1.1), IRON, rot("y", 35), skip="")
        m.face([(0, RI + 2.12, -2.95), (.0, RI + 1.78, -2.95), (.28, RI + 1.95, -2.55)], RUST)
        m.face([(0, RI + 1.78, -2.95), (.0, RI + 2.12, -2.95), (.28, RI + 1.95, -2.55)], RUST_D)
    # ---- the big wheel: turns about x
    wc, R = np.array([0, 3.35, ZW + 1.75]), 1.15
    wh = p.part("Wheel", wc)
    n = 14 if not p.lod else 8
    A = np.arange(n) * 2 * PI / n
    at = lambda rad, a, x: wc + np.array([x, math.sin(a) * rad, math.cos(a) * rad])
    for i in range(n):
        a, b = A[i], A[i] + 2 * PI / n
        c = mix(IRON, RUST_D, .25 + .35 * r.random())
        wh.face([at(R, a, -.09), at(R, b, -.09), at(R, b, .09), at(R, a, .09)], IRON_D, n=at(1, (a + b) / 2, 0) - wc)
        if not p.lod:
            wh.face([at(R - .20, a, -.07), at(R - .20, b, -.07), at(R - .20, b, .07), at(R - .20, a, .07)], c * .6, n=wc - at(1, (a + b) / 2, 0))
        for x in (-1, 1):
            wh.face([at(R - .20, a, x * .07), at(R - .20, b, x * .07), at(R + .05, b, x * .11), at(R + .05, a, x * .11)], [c, c, c * 1.25, c * 1.25], n=(x, 0, 0))
    for i in range(3 if not p.lod else 2):
        a = i * PI / (3 if not p.lod else 2)
        d = np.array([0, math.sin(a), math.cos(a)]) * (R - .16)
        wh.timber(wc - d, wc + d, .09, .13, (IRON,), ch=0, up=(1, 0, 0), skip="zZ")
    wh.lathe([(.20, -.17), (.20, .17)], 7 if not p.lod else 4, rot("z", 90), wc, col=IRON_L, shine=.3)
    for x in (-1, 1):       # what carries it: two hanging timbers and the axle
        m.timber((x * .42, 2.9, wc[2]), (x * .42, EA + 1.0, wc[2]), .16, .24, WOOD_D, ch=0, up=(0, 0, 1), skip="Z")
    m.timber((-.75, EA + .22, wc[2]), (.75, EA + .22, wc[2]), .3, .22, WOOD_D, ch=0) if p.lod else m.timber((-X, EA + .22, wc[2]), (X, EA + .22, wc[2]), .26, .24, WOOD, ch=0, skip="zZ")
    m.timber((-.55, wc[1], wc[2]), (.55, wc[1], wc[2]), .11, .11, (IRON_L,), ch=0)
    cab = lin("#3A3E48")
    m.pole([(0, wc[1] + R, wc[2]), (0, wc[1] + R, Z1 + .9)], .035, cab, 3)
    # rope from under the wheel to the drum
    dr = np.array([0, FL + .85, -1.7])
    m.pole([(0, wc[1] - R, wc[2]), (.1, dr[1] + .42, dr[2] + .1)], .03, cab, 3, cap=False)
    p.wall((0, wc[1], wc[2]), (.95, 2 * R - .1, 1.6))
    p.points["CableTop"] = (0, wc[1] + R, Z1 + .9)
    p.points["Dock"] = (0, wc[1] + R, Z1 - 1.0)
    # ---- indoors
    wi = p.part("Winch", dr)

    def drum():
        wi.lathe([(.62, -.72, IRON), (.62, -.62), (.36, -.60, STRAW * .5), (.36, .60, STRAW * .5), (.62, .62, IRON), (.62, .72)], 10, rot("z", 90), dr, col=IRON, shine=.25)
        for i in range(5):
            x = -.48 + i * .24
            wi.lathe([(.40, -.05, STRAW * .62), (.40, .05, STRAW * .5)], 8, rot("z", 90), dr + [x, 0, 0], shine=.2, cap0=False, cap1=False)

    def room():
        for x in (-1, 1):
            m.timber((x * .92, FL, dr[2] - .62), (x * .92, dr[1] + .16, dr[2]), .16, .22, WOOD_D, ch=0, up=(0, 1, .3), skip="z")
            m.timber((x * .92, FL, dr[2] + .62), (x * .92, dr[1] + .16, dr[2]), .16, .22, WOOD_D, ch=0, up=(0, 1, -.3), skip="z")
        m.timber((-1.05, dr[1], dr[2]), (1.35, dr[1], dr[2]), .10, .10, (IRON_L,), ch=0)
        m.lathe([(.50, -.05), (.54, .0), (.50, .05)], 9, rot("z", 90), dr + [1.28, 0, 0], col=mix(IRON, RUST_D, .4), shine=.3)
        for i, x in enumerate((2.32, 2.56)):          # brakes
            m.timber((x, FL, -.95), (x + .02, FL + 1.12, -.78 - .25 * i), .05, .07, (IRON,), ch=0, up=(1, 0, 0), skip="z")
            m.bar((x + .02, FL + 1.18, -.77 - .26 * i), (.07, .20, .07), RUST, skip="y")
        m.bar((2.44, FL + .10, -.95), (.54, .20, .42), IRON_D, skip="y")
        # stove
        st = np.array([-2.35, FL, -4.35])
        m.lathe([(.30, .12), (.34, .30), (.34, .78), (.22, .90)], 8, t=st, col=IRON_D, shine=.25)
        m.pole([st + UP * .88, st + UP * 5.0], .085, IRON, 5, cap=False)
        m.face([st + [x, y, .345] for x, y in ((-.13, .36), (.13, .36), (.13, .60), (-.13, .60))], [LANTERN, LANTERN, FLAME, FLAME], 1, n=(0, 0, 1))
        p.fires.append((st + [0, .6, .5], 2.6))
        # a bed, somebody's
        b = np.array([-2.30, FL, -1.75])
        m.bar(b + [0, .22, 0], (.82, .16, 2.0), m.tone(WOOD_D, .05), skip="y")
        m.bar(b + [0, .36, .16], (.76, .14, 1.55), {"Y": lin("#6E7F6B"), "x": lin("#56654F"), "X": lin("#56654F"), "Z": lin("#56654F"), "z": lin("#56654F")}, skip="y")
        m.bar(b + [0, .38, -.80], (.62, .16, .34), BONE * .85, skip="y", tap=(.85, .7))
        # table with the log book, a lamp over it
        t = np.array([.9, FL, -4.55])
        m.bar(t + [0, .76, 0], (1.6, .07, .74), m.tone(WOOD, .05))
        for x in (-.7, .7):
            m.bar(t + [x, .36, 0], (.08, .74, .62), m.tone(WOOD_D, .05), skip="yY")
        m.bar(t + [-.2, .82, .05], (.42, .05, .30), {"Y": BONE, **{k: RUST_D for k in "xXzZ"}}, rot("y", 12), skip="y")
        m.bar(t + [.05, .25, .62], (.42, .06, .36), m.tone(WOOD, .05), skip="")
        m.bar(t + [.05, .11, .62], (.34, .22, .28), m.tone(WOOD_D, .05), skip="yY")
        m.lantern(t + [.45, 1.95, .1], 1.1)
        p.fires.append((t + [.45, 1.6, .1], 2.8))
        # map on the back wall, coat by the door
        q = Side((X - .28, Z0 + .28), (-X + .28, Z0 + .28))
        m.face([(-.5, 1.75, Z0 + .30), (.35, 1.72, Z0 + .30), (.33, 2.45, Z0 + .30), (-.52, 2.48, Z0 + .30)], [BONE * .8, BONE * .85, BONE, BONE * .9], n=(0, 0, 1))
        m.strokes([[(-.3, -.2), (-.1, .05), (.05, -.05), (.3, .25)]], .025, RUST_D, E, (-.08, 2.1, Z0 + .302))
        m.bar((2.64, FL + 1.35, ZW - .50), (.10, .95, .44), lin("#6B5A3A"), skip="y", tap=(.6, .6))
    p.inside(room)
    p.inside(drum, wi)
    m.lathe([(.11, 0, IRON), (.11, .55, IRON_D), (.18, .60, IRON), (.02, .78, IRON_L)], 6 if not p.lod else 4, t=(-2.35, EA + .75, -4.35), cap1=False, cap0=False)
    # ---- outside
    m.lantern((X - 1.15, EA - .12, Z1 - .45), 1.25)
    for z in (.9, 2.4) if not p.lod else ():
        pass
    crate(m, (-X + .45, FL, ZW + .55), .62, 8, snow=0)
    if not p.lod:
        crate(m, (-X + .42, FL + .62, ZW + .52), .42, -14, snow=0)
        m.bar((X + .52, .12, 2.9), (.75, .16, 1.5), m.tone(ROCK, .05), skip="y")
        m.snowbox((X + .55, .19, 2.9), (.66, 1.4), .05, n=6)
        m.tuft((X + .8, 0, -.5), .5)
    boulders(m, [(-X - .75, -3.9, 1.5), (X + .7, -5.0, 1.2)] if not p.lod else [(-X - .75, -3.9, 1.5)])
    m.drift((-X - 1.0, 0, -1.6), 1.2, 3.0, .75)
    m.drift((.3, 0, Z0 - 1.05), 3.2, 1.2, .85)
    if not p.lod:
        m.drift((X + .85, 0, -2.8), .9, 1.9, .45)
    p.points["Fire"] = (-2.35, FL + .6, -3.9)
    # ---- collision
    p.wall((0, FL / 2 - .1, 0), (2 * X + .3, FL + .2, Z1 - Z0 + .25))
    p.wall((X + .52, .05, 2.9), (.75, .26, 1.5))
    p.wall((0, FL + .65, dr[2]), (2.15, 1.3, 1.2))
    p.wall((-2.35, FL + .5, -4.35), (.7, 1.0, .7))
    p.wall((-2.30, FL + .24, -1.75), (.82, .48, 2.0))
    p.wall((.9, FL + .4, -4.52), (1.6, .8, .80))
    p.wall((2.46, FL + .55, -.98), (.52, 1.1, .5))
    p.wall((-X + .45, FL + .5, ZW + .52), (.72, 1.0, .72))
    for s in (Z0, ZW):
        p.lump([(x, y, s + k) for x, y in ((-X, EA), (X, EA), (0, RI)) for k in ((0, .28) if s < 0 else (0, -.24))])


def cable_car(p):
    """Hangs from its cable at the origin; its floor is 3.9 m below, a step above the station's dock. The way in is on +X; doors stand open."""
    m = p.m
    r = m.r
    F, W, LZ, HT = -3.90, 1.05, 1.35, 2.28
    y1 = F + HT
    zs = (-LZ, -.58, .58, LZ)
    sill, head = F + .95, F + 1.80
    # floor and keel
    m.bar((0, F - .09, 0), (2 * W, .18, 2 * LZ), {"Y": GREY_WOOD[0], "y": IRON_D, **{k: IRON for k in "xXzZ"}}, skip="Y")
    m.hull([(x * (W - .22) * k, y, z * (LZ - .25) * k) for k, y in ((1, F - .18), (.8, F - .36)) for x in (-1, 1) for z in (-1, 1)], lambda n, _: IRON_D * (1.1 + .2 * n[2]), skip=lambda n, _: n[1] > .5)
    p.inside(lambda: m.planks([(-W, F, LZ), (W, F, LZ), (W, F, -LZ), (-W, F, -LZ)], 6, GREY_WOOD, gap=.02))
    for yaw, half, d in ((0, W, LZ), (90, LZ, W), (180, W, LZ), (270, LZ, W)):
        R = rot("y", yaw)
        a, b = R @ np.array([-half, 0, d]), R @ np.array([half, 0, d])
        S = Side(a[[0, 2]], b[[0, 2]])
        L = 2 * half
        if yaw == 90:
            holes = [(L / 2 - .62, L / 2 + .62, F, F + 2.14, "door")]
            win = [(.10, L / 2 - .70, sill, head), (L / 2 + .70, L - .10, sill, head)]
        else:
            holes, win = [], [(.10, L / 2 - .04, sill, head), (L / 2 + .04, L - .10, sill, head)]
        for s0, s1, h0, h1 in [(a_, b_, max(c_, u), min(d_, v)) for a_, b_, c_, d_ in rects(L, F, y1, holes + win) for u, v in ((F, sill), (sill, head), (head, y1)) if min(d_, v) - max(c_, u) > .01]:
            q = S.quad(s0, s1, h0, h1)
            c = m.tone(RED, .06) * (1.0 if h0 < sill else .9)
            m.face(q, [c * .80, c * .80, c * 1.06, c * 1.06])
            p.inside(lambda: m.face(S.quad(s0, s1, h0, h1, -.05, True), m.tone(WOOD, .06)))
        for h in win:
            g = S.quad(*h, -.03)
            m.face(g, [P.GLOW, P.GLOW, P.GLOW_HOT, P.GLOW_HOT] if yaw == 270 or h[0] > 1 else [mix(P.GLOW, P.GLOW_HOT, .5), P.GLOW, mix(P.GLOW, RUST, .15), P.GLOW_HOT], .97)
            p.inside(lambda h=h: m.face(S.quad(*h, -.045, True), PANE, .96))
        m.bar(S.at(L / 2, sill - .05, .03), (L + .06, .09, .07), RED[3] * 1.15, S.M, skip="zxX") if yaw != 90 else [m.bar(S.at(x, sill - .05, .03), (L / 2 - .60, .09, .07), RED[3] * 1.15, S.M, skip="zxX") for x in ((L / 2 - .58) / 2, L - (L / 2 - .58) / 2)]
        for s0, s1, h0, h1 in rects(L, F, y1, holes):
            p.wall(S.at((s0 + s1) / 2, (h0 + h1) / 2, -.03), (s1 - s0, h1 - h0, .08), S.M)
        for u, v in ((F - .1, sill), (sill, y1)):
            m.timber(S.at(0, u, 0), S.at(0, v, 0), .16, .16, (IRON,), ch=0, up=S.n, skip="zZ")
        if yaw == 90:
            for s, k in ((L / 2 - .62, -1), (L / 2 + .62, 1)):       # the doors, folded back
                m.bar(S.at(s + k * .27, F + 1.03, .06), (.54, 2.04, .05), {**{q: RED[1] for q in "xXyzYZ"}}, S.M)
                m.face(S.quad(s + k * .27 - .17, s + k * .27 + .17, sill + .02, head, .088), GLASS)
    # the sides lean in to the floor and a little to the roof
    ks = ([F - .4, F, sill, head, y1 + .05], [.86, .90, 1.0, .985, .95])
    for mm in [m]:
        for i, v in enumerate(mm.v):
            k = float(np.interp(v[1], *ks))
            mm.v[i] = np.array([v[0] * k, v[1], v[2] * k])
    mark = [[(-.42, -.22), (-.14, .24), (.0, .06), (.10, .16), (.42, -.22)], [(-.22, .06), (-.13, .10), (-.06, .03)]]
    for s in (-1, 1):
        R = rot("y", 0 if s > 0 else 180) @ rot("x", 6.0)
        m.strokes(mark, .045, mix(P.IVORY, RED[0], .12), R, (0, F + .46, s * (LZ * .955 + .012)), lift=.006)
    m.strokes([[(-.10, .14), (-.10, -.14)], [(.10, .14), (.02, 0), (.10, -.14), (.18, 0), (.10, .14)]], .035, mix(P.IVORY, RED[0], .12), rot("y", 270) @ rot("x", 6.0), (-(W * .955 + .012), F + .46, .1), lift=.006)
    prof = [(1.10, 1.0, y1 - .02), (1.12, 1.0, y1 + .10), (.62, .74, y1 + .34)]
    R_ = [[np.array([x * W * a, y, z * LZ * (1.05 if i < 2 else .74)]) for x, z in ((1, 1), (1, -1), (-1, -1), (-1, 1))] for i, (a, b, y) in enumerate(prof)]
    for i in range(2):
        for j in range(4):
            k = (j + 1) % 4
            m.face([R_[i][j], R_[i][k], R_[i + 1][k], R_[i + 1][j]], IRON * (1.2 if i else .9), n=(R_[i][j] + R_[i][k]) / 2 - [0, y1, 0] + UP * .2)
    p.inside(lambda: m.face(R_[0], WOOD[1], n=-UP))
    m.face(R_[2], IRON, n=UP)
    m.snowcap([q * [.96, 1, .97] for q in [R_[1][0], (R_[1][0] + R_[1][1]) / 2, R_[1][1], (R_[1][1] + R_[1][2]) / 2, R_[1][2], (R_[1][2] + R_[1][3]) / 2, R_[1][3], (R_[1][3] + R_[1][0]) / 2]], .40, dome=.3)
    m.icicles((W * 1.12, y1, -LZ), (W * 1.12, y1, LZ), 3, .12, .32, .03)
    m.icicles((-W, y1, LZ * 1.05), (W, y1, LZ * 1.05), 4, .12, .32, .03)
    # hanger: an arm that swings out round the wheels, a carriage of four grips
    m.timber((0, y1 + .2, 0), (0, y1 + .95, 0), .16, .30, (IRON_L,), ch=0, up=(0, 0, 1), skip="zZ")
    m.timber((0, y1 + .9, 0), (.34, -.42, 0), .12, .24, (IRON_L,), ch=0, up=(0, 0, 1), skip="z")
    m.timber((.34, -.45, 0), (.16, -.02, 0), .12, .24, (IRON_L,), ch=0, up=(0, 0, 1), skip="zZ")
    m.bar((.13, .0, 0), (.10, .20, 1.30), {**{k: RUST for k in "xXyzZ"}, "Y": RUST_D})
    for z in (-.50, -.17, .17, .50):
        m.lathe([(.13, -.05), (.13, .05)], 7, rot("z", 90), (0, .13 if abs(z) > .3 else .13, z), col=IRON_L, shine=.35)
    m.bar((0, y1 + .5, 0), (.9, .07, .07), IRON, skip="")
    for x in (-.42, .42):
        m.timber((x, y1 + .5, 0), (x * 1.5, y1 + .12, 0), .05, .05, (IRON,), ch=0, skip="zZ")
    # indoors: two benches and a lamp
    lamp = np.array([-.55, y1 - .02, 0])
    m.lantern(lamp, .9)
    p.fires.append((lamp - UP * .3, 1.8))

    def room():
        m.bar((-W + .28, F + .42, 0), (.42, .06, 2.3), m.tone(WOOD, .05), skip="x")
        for z in (-.95, .95):
            m.bar((-W + .26, F + .2, z), (.34, .40, .06), m.tone(WOOD_D, .05), skip="yYx")
        m.bar((-W + .30, F + .52, .62), (.32, .14, .5), lin("#6E7F6B"), skip="y", tap=(.8, .85))
    p.inside(room)
    p.wall((0, F - .12, 0), (2 * W, .24, 2 * LZ))
    p.wall((0, y1 + .12, 0), (2.2 * W, .30, 2.1 * LZ))
    p.wall((-W + .28, F + .22, 0), (.44, .46, 2.3))
    p.points["Floor"] = (0, F, 0)


def pylon(p):
    """Carries the cable at 9 m, one line either side. A car passes under the arms."""
    m = p.m
    H, X = 9.0, 1.9
    n = 4
    for i in range(3):
        y0, y1 = i * .42 - .1 * (i == 0), (i + 1) * .42
        w = 1.02 - .10 * i
        m.block((0, (y0 + y1) / 2, 0), (2 * w, y1 - y0, 2 * w), ROCK, cut=.12, jit=.02, cuts=2, sink=True)
    m.snowbox((0, 1.25, 0), (1.5, 1.5), .13)
    legs = [(x, z) for x in (-1, 1) for z in (-1, 1)]
    q = lambda x, z, y: np.array([x * (.62 - .38 * (y - 1.2) / (H - 1.2)), y, z * (.62 - .38 * (y - 1.2) / (H - 1.2))])
    for x, z in legs:
        m.timber(q(x, z, 1.15), q(x, z, H + .1), .19, .19, WOOD, ch=0, up=(0, 0, 1), skip="zZ")
    ys = np.linspace(1.35, H - .5, n + 1)
    for i in range(n):
        for a in range(4):
            R = rot("y", 90 * a)
            s = 1 if (i + a) % 2 else -1
            A, B_ = q(1, 1, ys[i]), q(1, 1, ys[i + 1])
            m.timber(R @ (A * [s, 1, 1]), R @ (B_ * [-s, 1, 1]), .07, .11, WOOD_D, ch=0, up=R @ np.array([0, 0, 1.0]), skip="zZ")
            if i:
                m.timber(R @ (A * [-1, 1, 1]), R @ (A * [1, 1, 1]), .08, .12, WOOD, ch=0, skip="zZ")
    m.timber((-X - .35, H - .02, 0), (X + .35, H - .02, 0), .34, .30, WOOD, snow=.13)
    for s in (-1, 1):
        m.timber((s * .3, H - 1.15, 0), (s * (X - .35), H - .15, 0), .15, .17, WOOD, ch=0, skip="zZ")
        x = s * X
        m.bar((x - s * .20, H + .02, 0), (.06, .30, 1.25), mix(IRON, RUST_D, .3))
        for z in (-.42, 0, .42):
            m.lathe([(.16, -.05), (.12, 0), (.16, .05)], 7, rot("z", 90), (x, H - .02 - .0 * abs(z), z), col=IRON_L, shine=.35)
        m.icicles((s * .5, H - .17, .16), (s * X, H - .17, .16), 4, .15, .5, .04)
        p.points["CableR" if s > 0 else "CableL"] = (x, H + .14, 0)
    m.timber((0, H + .1, 0), (0, H + .95, 0), .14, .14, WOOD, ch=0, up=(0, 0, 1), skip="z")
    m.snowbox((0, H + .95, 0), (.2, .2), .10, n=4)
    # rungs up one side, and the number of the mast
    for i in range(7):
        y = 1.5 + i * .75
        m.bar(q(0, 1, y) + [0, 0, .10], (.46, .045, .045), IRON, skip="yxX")
    m.bar(q(0, 1, 2.55) + [0, 0, .16], (.62, .44, .04), RED[1], skip="z")
    m.strokes([[(-.16, .12), (-.16, -.12)], [(0, .12), (0, -.12)], [(.10, .12), (.18, -.12)], [(.24, .12), (.18, -.12)]], .035, P.IVORY, E, q(0, 1, 2.55) + [-.02, 0, .182], lift=.003)
    m.drift((-.7, 0, .5), 1.7, 1.3, .55, 20)
    p.lump([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for w, y in ((1.02, -.1), (.82, 1.26))])
    p.lump([q(x, z, y) * [1.12, 1, 1.12] for x in (-1, 1) for z in (-1, 1) for y in (1.2, H)])
    p.wall((0, H - .02, 0), (2 * X + .7, .30, .5))


def arc_roof(W, y0, h, n=7, over=.0):
    """Outline of a carriage roof, from the right eave to the left."""
    return [(math.cos(a) * (W + over), y0 + math.sin(a) * h) for a in np.linspace(0, PI, n + 1)]


def bogie(m, z, W=.72, r_=.42, detail=True):
    for s in (-1, 1):
        for dz in (-.85, .85):
            m.lathe([(r_, -.05), (r_, .05), (r_ * .72, .06, IRON), (r_ * .25, .10, IRON_L)], 9 if detail else 6, rot("z", -90 * s), (s * W, r_, z + dz), col=mix(IRON_D, RUST_D, .35), shine=.3, cap0=False)
        m.bar((s * (W + .16), .52, z), (.10, .22, 2.1), mix(IRON, RUST_D, .3))
        if detail:
            for dz in (-.85, .85):
                m.bar((s * (W + .23), .44, z + dz), (.14, .24, .28), IRON_D)
            m.hull([(s * (W + .20) + x, y, z + dz) for x in (0, s * .06) for dz, y in ((-.36, .62), (.36, .62), (0, .46), (-.2, .70), (.2, .70))], IRON_L)


def carriage(p):
    """A railway carriage the winter stopped. Buried to the axles; the drift on its right side lies up to the open door. Somebody has been sleeping in it."""
    m = p.m
    r = m.r
    W, Z, F, E1, HR = 1.36, 5.0, .85, 3.05, .62
    sill, head = 1.72, 2.62
    D = (Z - 3.55, Z - 2.35)       # the door in s, going from +z to -z along the right side
    wx = [(.42, 1.12)] + [(3.05 + i * 1.12, 3.05 + i * 1.12 + .78) for i in range(6)]
    wl = [(.45 + i * 1.18, .45 + i * 1.18 + .80) for i in range(8) if i != 4]
    wx.pop(4)
    # ---- the two long sides
    for s in (1, -1):
        S = Side((W, Z), (W, -Z)) if s > 0 else Side((-W, -Z), (-W, Z))
        win = [(a, b, sill, head, "window") for a, b in (wx if s > 0 else wl)]
        dr = [(D[0], D[1], F, 2.98, "door")] if s > 0 else []
        holes = win + dr
        if p.lod:
            m.face(S.quad(0, S.L, F - .15, sill, 0), RED[0], n=S.n)
            m.face(S.quad(0, S.L, sill, head, 0), GLASS_D * .8, n=S.n)
            m.face(S.quad(0, S.L, head, E1, 0), RED[1], n=S.n)
            for i in range(5):
                m.face(S.quad(1.2 + i * 1.9, 1.2 + i * 1.9 + .8, sill, head, .02), RED[0], n=S.n)
        else:
            for a, b, c, d in rects(S.L, F - .15, sill, dr):
                m.planks(S.quad(a, b, c, d), max(1, int((b - a) * 2.6)), RED, dirt=.45, back=RED[2] * .4)
            for a, b, c, d in rects(S.L, sill, E1, holes):
                k = m.tone(RED, .10)
                m.face(S.quad(a, b, c, d), [k * .92, k * .92, k, k])
            p.inside(lambda: [m.face(S.quad(a, b, c, d, -.09, True), m.tone(INN if c < sill else GREY_WOOD, .07)) for a, b, c, d in rects(S.L, F, E1, holes)])
        for i, h in enumerate(win):
            if p.lod:
                break
            broken = (s, i) in ((1, 2), (1, 4), (-1, 1), (-1, 5))
            lit = (s, i) in ((1, 5), (-1, 2), (-1, 3))
            if broken:      # what is left of the pane
                q = S.quad(*h[:4], -.05)
                for t in ((q[0], q[0] * .55 + q[1] * .45, q[0] * .4 + q[3] * .6), (q[2], q[2] * .7 + q[3] * .3, q[2] * .55 + q[1] * .45)):
                    m.face(t, GLASS * 1.3, n=S.n)
                    m.face(t, GLASS, n=-S.n)
                m.snowstrip(S.at(h[0], sill, -.05), S.at(h[1], sill, -.05), .12, .09, seg=1)
            else:
                k = [P.GLOW_HOT, P.GLOW_HOT, P.GLOW, P.GLOW] if lit else [GLASS_D * 1.1, GLASS_D, GLASS * 1.1, GLASS]
                m.face(S.quad(*h[:4], -.05), k, .97 if lit else 0)
                p.inside(lambda h=h: m.face(S.quad(*h[:4], -.07, True), PANE, .96))
            for a in h[:2]:
                m.bar(S.at(a, (sill + head) / 2, .012), (.07, head - sill, .05), WOOD[3], S.M, skip="zyY")
            m.bar(S.at((h[0] + h[1]) / 2, head - .24, -.03), (h[1] - h[0], .045, .04), WOOD[3], S.M, skip="zxXy")
        # rails that run the length of it, with snow on the lower one
        for y, w in ((sill - .05, .07), (head + .05, .05)):
            for a, b, c, d in rects(S.L, y, y + .07, dr):
                m.bar(S.at((a + b) / 2, y, w / 2), (b - a, .09, w), {**{k: mix(RED[1], EDGE, .25) for k in "xXyZ"}, "Y": SNOW if y < 2 else EDGE}, S.M, skip="zxX")
        m.bar(S.at(S.L / 2, F - .2, -.02), (S.L, .22, .14), mix(IRON_D, RUST_D, .3), S.M, skip="zxX")
        for a, b, c, d in rects(S.L, F, E1, dr):
            p.wall(S.at((a + b) / 2, (c + d) / 2, -.05), (b - a, d - c, .12), S.M)
        # the mark
        if not p.lod:
            k = .55
            c = S.at(3.05 + 3 * 1.12 + .39 if s > 0 else .45 + 4 * 1.18 + .40, 2.02, .012)
            m.strokes([[(x * k * .85, y * k) for x, y in ln] for ln in MARKS["tree"]], .060, mix(P.IVORY, RED[0], .18), S.M, c, lift=.085)
    # ---- ends
    for e in (1, -1):
        S = Side((-W, Z), (W, Z)) if e > 0 else Side((W, -Z), (-W, -Z))
        top = [(x, y) for x, y in arc_roof(W, E1, HR)]
        if p.lod:
            m.face([S.at(0, F - .15), S.at(2 * W, F - .15)] + [S.at(x + W, y) for x, y in top], RED[1], n=S.n)
        else:
            dh = (W - .42, W + .42, F, 2.9, "x")
            wn = [(.26, .78, sill, head, "window"), (2 * W - .78, 2 * W - .26, sill, head, "window")]
            for a, b, c, d in rects(2 * W, F - .15, E1, wn):
                m.planks(S.quad(a, b, c, d), max(1, int((b - a) * 3.2)), RED, dirt=.4, back=RED[2] * .4)
            m.face([S.at(x + W, y) for x, y in top], RED[2], n=S.n)
            p.inside(lambda: [m.face([S.at(W - x, y, -.09) for x, y in [(-W, F), (W, F)] + top], INN[2], n=-S.n)])
            for h in wn:
                m.face(S.quad(*h[:4], .008), [GLASS_D, GLASS_D, GLASS, GLASS])
                m.bar(S.at((h[0] + h[1]) / 2, sill - .03, .04), (h[1] - h[0] + .12, .07, .1), {**{k: WOOD[3] for k in "xXyZ"}, "Y": SNOW}, S.M, skip="z")
            m.planks(S.quad(*dh[:4], .03), 4, WOOD, dirt=.4)
            m.bar(S.at(W, 2.95, .05), (1.05, .11, .10), WOOD[3], S.M, skip="z")
            for x in (.62, 2 * W - .62):
                m.lathe([(.07, 0, IRON), (.07, .34, IRON), (.17, .36, IRON_L), (.17, .42, IRON)], 7, S.M @ rot("x", 90), S.at(x, F - .10, 0), shine=.3, cap0=False)
            m.bar(S.at(W, F - .12, .05), (2 * W + .1, .26, .14), mix(IRON_D, RUST_D, .4), S.M)
        p.wall(S.at(W, (F + E1 + HR) / 2, -.05), (2 * W, E1 + HR - F, .12), S.M)
    # ---- floor and roof
    p.inside(lambda: m.planks([(-W, F, Z), (W, F, Z), (W, F, -Z), (-W, F, -Z)], 6, GREY_WOOD, gap=.02))
    m.face([(-W, F - .2, Z), (W, F - .2, Z), (W, F - .2, -Z), (-W, F - .2, -Z)], IRON_D * .7, n=-UP)
    n = 3 if p.lod else 6
    A = arc_roof(W, E1, HR, n, .10)
    B_ = arc_roof(W + .01, E1 - .03, HR - .05, n)
    zs = [-Z - .16, Z + .16] if p.lod else [-Z - .16, -1.7, 1.7, Z + .16]
    for i in range(n):
        (x0, y0), (x1, y1) = A[i], A[i + 1]
        nn = ((x0 + x1) / 2, (y0 + y1) / 2 - E1 + .1, 0)
        for z0, z1 in zip(zs, zs[1:]):
            m.face([(x0, y0, z0), (x0, y0, z1), (x1, y1, z1), (x1, y1, z0)], m.tone(SLATE[:2], .07), n=nn)
        (u0, v0), (u1, v1) = B_[i], B_[i + 1]
        p.inside(lambda: m.face([(u0, v0, -Z), (u0, v0, Z), (u1, v1, Z), (u1, v1, -Z)], m.tone(GREY_WOOD, .05) * 1.05, n=-np.array(nn)))
        for z in (zs[0], zs[-1]):
            m.face([(x0, y0, z), (x1, y1, z), (x1 * .93, y1 - .10, z), (x0 * .93, y0 - .10, z)], WOOD_D[1], n=(0, 0, z))
    # snow on the roof, thick in the middle, torn along the edges
    nz = 3 if p.lod else 9
    zz = np.linspace(-Z - .22, Z + .22, nz + 1)
    ang = np.linspace(.42, PI - .42, 3 if p.lod else 5)
    G = []
    for j, z in enumerate(zz):
        row = []
        lo, hi = r.uniform(.12, .55), PI - r.uniform(.12, .55)
        for i, a in enumerate(np.linspace(lo, hi, len(ang) + 2)):
            edge = i in (0, len(ang) + 1)
            t = 0.02 if edge else .20 * r.uniform(.8, 1.25) * (.75 if j in (0, nz) else 1)
            row.append(np.array([math.cos(a) * (W + .10 + t), E1 + math.sin(a) * (HR + t) + .01, z]))
        G.append(row)
    for j in range(nz):
        for i in range(len(G[0]) - 1):
            edge = i in (0, len(G[0]) - 2)
            q = [G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]]
            lowc = [SNOW_LOW if k in (0, len(G[0]) - 1) else mix(SNOW, SNOW_SIDE, r.uniform(0, .2)) for k in (i, i, i + 1, i + 1)]
            m.face(q, lowc, n=(q[0] + q[2]) / 2 - [0, E1 - .4, (q[0][2] + q[2][2]) / 2])
    for j in (0, nz):
        m.face(G[j], SNOW_SIDE, n=(0, 0, zz[j]))
    for s in (-1, 1):
        for a, b, k in ((-4.6, -1.2, 6), (.4, 4.6, 6)):
            m.icicles((s * (W + .10), E1 + .0, a), (s * (W + .10), E1 + .0, b), k, .12, .50, .038)
    for z in (-3.0, 0.2, 3.1) if not p.lod else ():
        y = E1 + HR + .12
        m.lathe([(.13, 0), (.13, .20), (.22, .24, IRON_L), (.05, .34)], 6, t=(0, y, z), col=IRON, cap0=False, shine=.2)
        m.snowbox((0, y + .30, z), (.26, .26), .08, n=5)
    # ---- underneath
    for z in (-3.3, 3.3):
        bogie(m, z, detail=not p.lod)
    # ---- the open door: slid back along the side
    S = Side((W, Z), (W, -Z))
    if not p.lod:
        d = p.part("Door", S.at(D[1] + .62, F, .05), S.M)
        q = lambda a, b, y0, y1, z: [S.at(a, y0, z), S.at(b, y0, z), S.at(b, y1, z), S.at(a, y1, z)]
        d0 = D[1] + .04
        d.planks(q(d0, d0 + 1.16, F + .03, 2.94, .085), 4, WOOD, dirt=.4)
        for a, b in ((d0, 0), (d0 + 1.16, 1)):
            d.face([S.at(a, F + .03, .04), S.at(a, 2.94, .04), S.at(a, 2.94, .085), S.at(a, F + .03, .085)], WOOD_D[0], n=S.d * (1 if b else -1))
        for y in (F + .25, 2.70):
            d.bar(S.at(d0 + .58, y, .10), (1.1, .12, .03), WOOD_D[1], S.M, skip="z")
        d.bar(S.at(d0 + .14, F + 1.0, .11), (.04, .24, .05), IRON_L, S.M, skip="z")
        m.bar(S.at((D[0] + D[1]) / 2 + .6, 3.02, .09), (2.5, .06, .05), IRON, S.M)
        for a in D:
            m.face([S.at(a, F), S.at(a, 2.98), S.at(a, 2.98, -.09), S.at(a, F, -.09)], WOOD[3], n=S.d * (1 if a == D[0] else -1))
    # ---- indoors: benches face to face, an aisle, and a camp at the far end
    def bench(x, z, d):
        c = m.tone(lin("#6B3F34"), .06)
        m.bar((x, F + .42, z), (.78, .10, .46), {**{k: c * .8 for k in "xXzZ"}, "Y": c * 1.15}, skip="y")
        m.bar((x, F + .20, z), (.70, .38, .10), WOOD_D[1], skip="yY")
        m.bar((x, F + .84, z - d * .20), (.78, .78, .07), {**{k: c for k in "xXzZ"}, "Y": WOOD[3]}, skip="y")
        p.wall((x, F + .22, z), (.78, .48, .46))
        p.wall((x, F + .62, z - d * .20), (.78, 1.24, .09))

    def room():
        for z, d in ((-.55, 1), (.75, -1), (-2.35, -1)):
            bench(-W + .49, z, d)
        for z, d in ((-.55, 1), (-2.35, -1), (.75, -1)):
            bench(W - .49, z, d)
        bench(-W + .49, 4.45, -1)
        for z in (-3.6, -1.4, 1.2, 3.8):       # hoops of the roof
            m.timber((-W + .06, E1 - .02, z), (W - .06, E1 - .02, z), .06, .10, WOOD, ch=0, skip="zZ")
        # the camp
        b = np.array([-W + .50, F, -4.0])
        m.bar(b + [0, .09, 0], (.84, .18, 1.85), {"Y": lin("#7A8269"), **{k: lin("#5E664F") for k in "xXzZ"}}, skip="y", tap=(.92, .97))
        m.bar(b + [0, .21, -.68], (.60, .16, .34), BONE * .85, skip="y", tap=(.85, .7))
        m.bar(b + [.06, .22, .35], (.80, .09, .95), RUST_D, rot("y", 5), skip="y", tap=(.95, .95))
        c = np.array([W - .42, F, -4.35])
        crate(m, c, .50, 8, snow=0)
        m.lathe([(.06, 0, BONE), (.07, .11, BONE)], 6, t=c + [.1, .5, .14], col=BONE)
        m.lathe([(.09, 0, IRON), (.10, .16, IRON_L)], 7, t=c + [-.12, .5, -.02], col=IRON)
        m.bar(c + [-.05, .06, .75], (.40, .10, .30), {"Y": BONE, **{k: RUST_D for k in "xXzZ"}}, rot("y", 25), skip="y")
        # snow that has come in at the door
        m.snowcap([(W - .1, F + .01, 3.3), (W - .1, F + .01, 2.5), (.7, F + .01, 2.45), (.35, F + .01, 2.9), (.75, F + .01, 3.35)], .10)
        m.snowcap([(W - .1, F + .01, -.75 + .0), (W - .1, F + .01, -1.45), (.75, F + .01, -1.4), (.6, F + .01, -.95)], .07)
    lp = np.array([-.05, E1 + .40, -3.75])
    p.inside(room)
    m.lantern(lp, 1.0)
    p.fires.append((lp - UP * .5, 3.0))
    p.points["Fire"] = tuple(lp - UP * .3)
    p.wall((-W + .50, F + .12, -4.0), (.84, .26, 1.85))
    p.wall((W - .42, F + .25, -4.35), (.52, .5, .52))
    # ---- the drifts that hold it
    zd = Z - (D[0] + D[1]) / 2
    snowramp(p, (W - .02, F, zd), (W + 3.0, 0, zd), 2.1)
    m.drift((-W - .55, 0, -.6), 1.35, 3.6, .95)
    m.drift((-W - .3, 0, 3.6), 1.1, 1.7, .60)
    m.drift((W + .5, 0, -2.6), 1.15, 2.9, .72)
    m.drift((.2, 0, -Z - .7), 2.0, 1.1, .80)
    if not p.lod:
        m.drift((-.3, 0, Z + .75), 1.7, .95, .55)
        m.tuft((W + 1.6, .05, -.1), .5)
        m.tuft((-W - 1.7, .05, 2.4), .5)
    # ---- collision
    p.wall((0, F - .15, 0), (2 * W, .30, 2 * Z))
    p.wall((0, F / 2 - .1, 0), (2 * W - .3, F - .1, 2 * Z - .1))
    top = arc_roof(W + .1, E1, HR + .15, 6)
    for i in range(6):
        (x0, y0), (x1, y1) = top[i], top[i + 1]
        p.lump([(x * k, y - (0 if k == 1 else .10), z) for x, y in ((x0, y0), (x1, y1)) for k in (1, .94) for z in (-Z - .16, Z + .16)])
    p.wall(S.at(D[1] + .62, (F + 2.94) / 2, .06), (1.16, 2.94 - F, .08), S.M, part="Door")


def locomotive(p):
    """Buried to the footplate, front +Z. The cab is open behind: a drift leads up to it."""
    m = p.m
    r = m.r
    lod = p.lod
    BLK = (lin("#3F444D"), lin("#4A4F59"), lin("#373C46"))
    F, W = 1.12, 1.32
    yb, rb = 2.22, .86
    Zf, Zc = 4.1, -1.5         # front of the smokebox, front of the cab
    X90 = rot("x", 90)
    # ---- footplate, buffer beam
    m.bar((0, F - .08, .1), (2 * W, .14, 8.6), {"Y": mix(BLK[1], SNOW_SIDE, .15), **{k: mix(BLK[0], RUST_D, .35) for k in "xXyzZ"}})
    m.bar((0, F - .28, 4.42), (2 * W + .1, .52, .16), RED[1])
    for s in (-1, 1):
        m.lathe([(.09, 0, IRON), (.09, .30, IRON), (.22, .32, IRON_L), (.22, .39, IRON)], 8 if not lod else 5, X90, (s * .82, F - .25, 4.48), shine=.3, cap0=False)
        m.snowstrip((s * (W - .20), F, -1.2), (s * (W - .20), F, 4.2), .52, .20, seg=3 if not lod else 1)
        m.icicles((s * (W + .02), F - .12, -1.0), (s * (W + .02), F - .12, 4.2), 9, .12, .5, .04)
        # splashers and the tops of the driving wheels
        for z in (-.55, 1.15) if not lod else (.3,):
            n = 6 if not lod else 3
            a = np.linspace(.12, PI - .12, n + 1)
            R = .86 if not lod else 1.3
            pts = [(math.cos(t) * R, F - .22 + math.sin(t) * R * (1 if not lod else .7)) for t in a]
            for i in range(n):
                (u0, v0), (u1, v1) = pts[i], pts[i + 1]
                m.face([(s * .78, v0, z + u0), (s * .78, v1, z + u1), (s * 1.14, v1, z + u1), (s * 1.14, v0, z + u0)], mix(SNOW, SNOW_SIDE, .3) if n == 6 and i in (2, 3) else BLK[1], n=(0, v0 + v1 - 2 * F + .6, u0 + u1))
            m.face([(s * 1.14, v, z + u) for u, v in pts], m.tone(RED, .05), n=(s, 0, 0))
            if not lod:
                m.lathe([(.44, 0, BLK[2]), (.40, .03, BLK[0]), (.16, .035, IRON_L)], 9, rot("z", -90 * s), (s * 1.145, F + .02, z), shine=.2, cap0=False)
        if not lod:
            m.timber((s * 1.24, F + .12, -.75), (s * 1.24, F + .30, 1.75), .06, .13, (IRON_L,), ch=0)
            m.bar((s * 1.08, F + .20, 3.05), (.46, .50, .95), {**{k: BLK[0] for k in "xXzZ"}, "Y": SNOW_SIDE}, skip="y")
            m.snowbox((s * 1.08, F + .44, 3.05), (.44, .9), .13, n=6)
            m.timber((s * 1.16, F + .28, 2.6), (s * 1.16, F + .24, 1.7), .05, .05, (IRON_L,), ch=0, skip="zZ")
    # ---- boiler: barrel, bands, smokebox and its door
    n = 14 if not lod else 7
    m.lathe([(rb, 0, BLK[0]), (rb, 4.2, BLK[1])], n, X90, (0, yb, Zc), col=BLK[0], shine=.22, cap0=False, cap1=False, phase=PI / n)
    if not lod:
        for z in (-.55, .55, 1.65):
            m.lathe([(rb + .025, -.05), (rb + .025, .05)], n, X90, (0, yb, z), col=mix(BRASS_D, BLK[0], .3), shine=.3, cap0=False, cap1=False, phase=PI / n)
    m.lathe([(rb + .07, 0, BLK[2]), (rb + .07, 1.40, BLK[2]), (rb - .02, 1.50, mix(BLK[2], EDGE, .2))], n, X90, (0, yb, 2.65), col=BLK[2], shine=.25, cap0=False, phase=PI / n)
    m.lathe([(rb - .16, 0, BLK[1]), (rb - .30, .12, mix(BLK[1], IRON_L, .3)), (.12, .20, IRON_L)], n, X90, (0, yb, 4.15), col=BLK[1], shine=.25, cap0=False, phase=PI / n)
    if not lod:
        for a in (0, 120, 240):
            R = rot("z", a + 20)
            m.bar(np.array([0, yb, 4.33]) + R @ np.array([0, .13, 0]), (.05, .26, .05), IRON_L, R)
        for a in range(8):
            t = a * PI / 4 + .3
            m.bar((math.cos(t) * (rb - .09), yb + math.sin(t) * (rb - .09), 4.17), (.07, .07, .05), IRON_L, skip="z")
        m.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((.62, F, 2.75), (.62, F, 4.05), (.46, yb - .62, 2.75), (.46, yb - .62, 4.05))], BLK[2], skip=lambda n_, c: abs(n_[1]) > .8)
    # number plate and head lamp
    m.bar((0, F + .04, 4.52), (.62, .26, .05), BRASS_D, skip="z")
    if not lod:
        m.strokes([[(-.2, -.08), (-.2, .08)], [(-.08, -.08), (-.08, .08), (.02, .08), (.02, 0), (-.08, 0)], [(.13, .08), (.21, .08), (.13, -.08)]], .028, BRASS_L, E, (0, F + .04, 4.547), lift=.003)
    lp = np.array([0, yb + rb + .32, 3.72])
    m.bar(lp + [0, 0, 0], (.36, .38, .34), {**{k: BLK[0] for k in "xXzZ"}, "Y": SNOW_SIDE}, tap=(.9, .9))
    m.lathe([(.15, 0, BRASS), (.17, .09, BRASS_L)], 8 if not lod else 5, X90, lp + [0, -.01, .16], shine=.3, cap0=False, cap1=False)
    m.face([lp + [math.cos(t) * .145, math.sin(t) * .145 - .01, .20] for t in np.arange(8) * PI / 4], [GLASS * 1.4] * 8, n=(0, 0, 1))
    m.snowbox(lp + UP * .19, (.36, .34), .12, n=6)
    # chimney, dome, safety valve
    m.lathe([(.36, 0, BLK[2]), (.24, .12), (.21, .55), (.25, .92, BLK[0]), (.33, .96, BRASS_D), (.33, 1.06, BRASS)], 9 if not lod else 5, t=(0, yb + rb - .06, 3.05), col=BLK[2], shine=.3, cap0=False)
    m.snowbox((0, yb + rb + 1.0, 3.05), (.50, .50), .16, n=7)
    m.lathe([(.42, 0, BRASS_D), (.36, .10, BRASS), (.36, .42), (.24, .60, BRASS_L), (0, .66)], 9 if not lod else 5, t=(0, yb + rb - .10, .95), col=BRASS, shine=.35, cap0=False)
    if not lod:
        m.lathe([(.20, 0, BLK[1]), (.20, .28), (.10, .36, IRON_L)], 7, t=(0, yb + rb - .06, -.45), col=BLK[1], shine=.3, cap0=False)
        m.lathe([(.07, 0, BRASS), (.09, .16, BRASS_L), (.02, .24)], 6, t=(.28, yb + rb - .14, -1.05), col=BRASS, shine=.3, cap0=False)
        for s in (-1, 1):
            m.pole([(s * (rb + .10) * .93, yb + .42, -1.4), (s * (rb + .10) * .93, yb + .42, 4.0)], .022, BRASS, 3, cap=False)
    # snow along the barrel's back
    seg = [(-1.45, .62), (1.28, 2.72), (3.42, 4.05)] if not lod else [(-1.4, 2.6)]
    for z0, z1 in seg:
        k = max(2, int((z1 - z0) / .62)) if not lod else 1
        zz = np.linspace(z0, z1, k + 1)
        G = []
        for j, z in enumerate(zz):
            a = [PI / 2 - r.uniform(.62, .95), PI / 2 - .32, PI / 2 + .28, PI / 2 + r.uniform(.62, .95)]
            e = .6 if j in (0, k) else 1
            G.append([np.array([math.cos(t) * (rb + .08 + h), yb + math.sin(t) * (rb + .08 + h), z]) for t, h in zip(a, (.0, .20 * e, .22 * e, .0))])
        for j in range(k):
            for i in range(3):
                q = [G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]]
                cs = [SNOW, SNOW, SNOW, SNOW] if i == 1 else ([SNOW_LOW, SNOW_LOW, SNOW, SNOW] if i == 0 else [SNOW, SNOW, SNOW_LOW, SNOW_LOW])
                m.face(q, cs, n=(q[0] + q[2]) / 2 - [0, yb, (q[0][2] + q[2][2]) / 2])
        for j in (0, k):
            m.face(G[j], SNOW_SIDE, n=(0, 0, -1 if j == 0 else 1))
    # ---- cab
    Zb, E1, HR = -3.55, 3.55, .42
    for s in (1, -1):
        S = Side((W, Zc), (W, Zb)) if s > 0 else Side((-W, Zb), (-W, Zc))
        L = S.L
        h = [(.42, 1.35, 2.35, 3.15, "window") if s > 0 else (L - 1.35, L - .42, 2.35, 3.15, "window")]
        for a, b, c, d in rects(L, F, E1, [] if lod else h):
            k = m.tone(RED, .05)
            m.face(S.quad(a, b, c, d), [k * .82, k * .82, k * 1.05, k * 1.05])
            p.inside(lambda: m.face(S.quad(a, b, c, d, -.06, True), m.tone(BLK, .05) * 1.5))
        if lod:
            m.face(S.quad(*h[0][:4], .02), GLASS_D, n=S.n)
        else:
            w = h[0]
            for a, b, c, d in ((w[0] - .06, w[1] + .06, w[2] - .06, w[2]), (w[0] - .06, w[1] + .06, w[3], w[3] + .06), (w[0] - .06, w[0], w[2], w[3]), (w[1], w[1] + .06, w[2], w[3])):
                m.bar(S.at((a + b) / 2, (c + d) / 2, .0), (b - a, d - c, .13), BRASS_D, S.M)
            m.snowstrip(S.at(w[0] - .05, w[2] + .005, .03), S.at(w[1] + .05, w[2] + .005, .03), .13, .06, seg=1)
            q = S.quad(w[0], (w[0] + w[1]) / 2, w[2], w[3], -.02)
            m.face(q, [GLASS_D, GLASS_D, GLASS, GLASS], n=S.n)
            p.inside(lambda q=q: m.face([x - S.n * .02 for x in q], PANE, .96, n=-S.n))
            k = .28
            m.strokes([[(x * k, y * k) for x, y in ln] for ln in MARKS["tree"][:7]], .035, mix(P.IVORY, RED[0], .2), S.M, S.at(L / 2 + (.0), 1.72, .004), lift=.005)
            for y in (F + .06, E1 - .06):
                m.bar(S.at(L / 2, y, .012), (L, .07, .03), BRASS_D, S.M, skip="zxX")
        m.timber(S.at(0 if s < 0 else L, F, -.03), S.at(0 if s < 0 else L, E1, -.03), .10, .10, BLK, ch=0, up=S.n, skip="zZ")
        p.wall(S.at(L / 2, (F + E1) / 2, -.03), (L, E1 - F, .10), S.M)
    # its front wall, with two round windows over the barrel
    S = Side((-W, Zc), (W, Zc))
    top = arc_roof(W, E1, HR, 6)
    m.face([S.at(0, F), S.at(2 * W, F)] + [S.at(x + W, y) for x, y in top], RED[1], n=S.n)
    p.inside(lambda: m.face([S.at(0, F, -.06), S.at(2 * W, F, -.06)] + [S.at(x + W, y, -.06) for x, y in top], BLK[1] * 1.4, n=-S.n))
    for x in (-.86, .86):
        if not lod:
            c = S.at(W + x, 3.22, 0)
            m.face([c + [math.cos(t) * .21, math.sin(t) * .21, .012] for t in np.arange(8) * PI / 4], [BRASS] * 8, n=(0, 0, 1))
            m.face([c + [math.cos(t) * .16, math.sin(t) * .16, .018] for t in np.arange(8) * PI / 4], [P.GLOW_HOT, P.GLOW] * 4, .97, n=(0, 0, 1))
            p.inside(lambda: m.face([c + [math.cos(t) * .16, math.sin(t) * .16, -.07] for t in np.arange(8) * PI / 4], PANE[0], .96, n=(0, 0, -1)))
    # roof
    A = arc_roof(W, E1, HR, 6 if not lod else 3, .14)
    B_ = arc_roof(W - .05, E1, HR - .05, 6 if not lod else 3, .0)
    z0, z1 = Zb - .38, Zc + .25
    for i in range(len(A) - 1):
        (x0, y0), (x1, y1) = A[i], A[i + 1]
        nn = np.array([(x0 + x1) / 2, (y0 + y1) / 2 - E1 + .1, 0])
        m.face([(x0, y0, z0), (x0, y0, z1), (x1, y1, z1), (x1, y1, z0)], m.tone(BLK, .06), n=nn)
        (u0, v0), (u1, v1) = B_[i], B_[i + 1]
        p.inside(lambda: m.face([(u0, v0, z0), (u0, v0, z1), (u1, v1, z1), (u1, v1, z0)], m.tone(BLK, .05) * 1.3, n=-nn))
        for z in (z0, z1):
            m.face([(x0, y0, z), (x1, y1, z), (u1, v1, z), (u0, v0, z)], BRASS_D, n=(0, 0, z - (z0 + z1) / 2))
        o = lambda x, y, t=.0: np.array([x * (1 + t * .02), y + t * (.22 if 0 < i or 1 else .1), 0])
    out = [np.array([x * .97, y + .01, z]) for z in (z0 + .04,) for x, y in A] + [np.array([x * .97, y + .01, z1 - .04]) for x, y in A[::-1]]
    N = len(A)
    th = [r.uniform(.02, .10) if i in (0, N - 1) else r.uniform(.16, .26) for i in range(N)]
    zz = [z0 - .05, z0 + .8, z1 - .8, z1 + .06] if not lod else [z0, z1]
    G = [[np.array([x * .98, y + th[i] * (1 if 0 < j < len(zz) - 1 or lod else .72) * r.uniform(.85, 1.15), z]) for i, (x, y) in enumerate(A)] for j, z in enumerate(zz)]
    for j in range(len(zz) - 1):
        for i in range(N - 1):
            q = [G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]]
            m.face(q, [SNOW_SIDE if k in (0, N - 1) else SNOW for k in (i, i, i + 1, i + 1)], n=UP)
    for j in (0, len(zz) - 1):
        m.face(G[j] + [np.array([x, y, zz[j]]) for x, y in A[::-1]], SNOW_SIDE, n=(0, 0, 1 if j else -1))
    for s in (-1, 1):
        m.icicles((s * (W + .13), E1, z0 + .1), (s * (W + .13), E1, z1 - .1), 5, .12, .42, .04)
        m.timber((s * (W - .03), F, Zb), (s * (W - .03), E1 + .05, Zb), .09, .09, BLK, ch=0, up=(0, 0, 1), skip="zZ")
        m.timber((s * (W + .06), F + .2, Zb - .06), (s * (W + .06), 2.6, Zb - .06), .035, .035, BRASS, ch=0, skip="zZ")

    def cab():
        m.planks([(-W, F + .005, Zc), (W, F + .005, Zc), (W, F + .005, Zb - .1), (-W, F + .005, Zb - .1)], 6, WOOD, gap=.02)
        z = Zc - .06
        m.lathe([(.72, 0, BLK[0]), (.72, .30, BLK[2] * 1.2)], 10, rot("x", -90), (0, yb - .1, z), col=BLK[0], shine=.2, cap0=False)
        f = np.array([0, F + .62, z - .31])
        m.bar(f, (.62, .46, .05), IRON, skip="Z")
        m.face([f + [x, y, -.03] for x, y in ((-.22, -.14), (.22, -.14), (.22, .13), (-.22, .13))], [P.GLOW, P.GLOW, RUST, RUST], .97, n=(0, 0, -1))
        for x, y, k in ((-.34, 2.62, .10), (0, 2.76, .13), (.34, 2.62, .10)):
            m.lathe([(k, 0, BRASS), (k, .05, BRASS_L)], 8, rot("x", -90), (x, y, z - .28), col=BRASS, shine=.3, cap0=False, cap1=False)
            m.face([(x + math.cos(t) * k * .86, y + math.sin(t) * k * .86, z - .325) for t in np.arange(8) * PI / 4], BONE, n=(0, 0, -1))
            m.strokes([[(0, 0), (k * .5, k * .45)]], .018, RUST_D, rot("y", 180), (x, y, z - .327), lift=.003)
        m.timber((-.46, 2.02, z - .34), (.40, 2.30, z - .34), .05, .06, (IRON_L,), ch=0)
        m.pole([(.62, F + 1.0, z - .1), (.62, F + 1.35, z - .52)], .025, IRON_L, 3)
        m.bar((-.94, F + .28, Zb + .75), (.56, .56, .7), m.tone(WOOD_D, .06), skip="y")
        m.bar((-.94, F + .60, Zb + .75), (.56, .10, .66), lin("#6E7F6B"), skip="y", tap=(.9, .9))
        m.timber((.95, F + .05, Zb + .5), (1.18, F + 1.25, Zb + .62), .05, .05, WOOD, ch=0)
        m.bar((.92, F + .16, Zb + .49), (.26, .32, .05), IRON_L, rot("z", -10))
        p.fires.append((f + [0, .1, -.5], 2.1))
    p.inside(cab)
    p.points["Fire"] = (0, F + .62, Zc - .75)
    # ---- drifts: it is in to the footplate
    m.bar((0, F * .45, .3), (1.5, F * .9, 7.9), mix(IRON_D, P.SHADOW, .3) * .7, skip="yY")
    m.drift((-W - .12, 0, .9), 1.7, 4.4, 1.22, crest=(.1, .1), n=11)
    m.drift((W + .15, 0, -.5), 1.6, 2.9, 1.16, n=9)
    m.drift((.35, 0, 4.75), 2.5, 1.5, 1.0, crest=(0, -.2))
    if not lod:
        m.drift((W + .15, 0, 2.9), 1.45, 2.1, 1.05)
        m.drift((-1.1, 0, -3.2), 1.3, 1.5, .85)
        m.pole([(0, F - .2, 4.5), (0, F - .24, 4.72), (0, F - .36, 4.74), (0, F - .40, 4.62)], .035, IRON_L, 4)
        for s in (-1, 1):
            m.pole([(s * .55, F - .42, 4.52), (s * .56, F - .56, 4.62), (s * .55, F - .78, 4.66)], .045, IRON, 4)
            m.pole([(s * (rb - .05), yb - .55, -1.4), (s * (rb - .02), yb - .58, 1.6), (s * (rb - .05), F + .5, 2.65)], .045, mix(BRASS_D, BLK[0], .4), 4)
            m.bar((s * (W - .25), F + .34, -.98), (.42, .62, .55), {**{k: RED[1] for k in "xXzZ"}, "Y": SNOW_SIDE}, skip="y")
        for i in range(6):
            t = PI / 2 + (i - 2.5) * .34
            for z in (2.72, 4.02):
                m.bar((math.cos(t) * (rb + .08), yb + math.sin(t) * (rb + .08), z), (.05, .05, .05), IRON_L, rot("z", math.degrees(t) - 90), skip="y")
        m.tuft((W + 1.7, .05, 2.6), .5)
        m.tuft((-W - 1.9, .1, -2.4), .55)
    # the one that leads to the cab
    snowramp(p, (0, F, Zb + .02), (0, 0, Zb - 3.6), 2.3)
    # ---- collision
    p.wall((0, F / 2 - .1, .1), (2 * W, F + .2, 8.6))
    p.lump([(math.cos(t) * (rb + .05), yb + math.sin(t) * (rb + .05), z) for t in np.arange(8) * PI / 4 for z in (Zc, 4.3)])
    p.lump([(x * .62, y, z) for x in (-1, 1) for y in (F, yb) for z in (Zc, 4.2)])
    for s in (-1, 1):
        p.wall((s * .96, F + .32, .4), (.40, .70, 2.6))
        p.wall((s * 1.08, F + .22, 3.05), (.46, .54, .95))
        for x0, x1, h, z0_, z1_ in ((W - .02, W + 1.35, F, -2.4, 4.3),):
            p.lump([(s * x, y, z) for x, y in ((x0, -.1), (x0, h), (x1, -.1)) for z in (z0_, z1_)])
    p.wall((0, (F + E1) / 2, Zc - .18), (2 * W, E1 - F, .42))
    p.lump([(x, y, z) for x, y in arc_roof(W, E1, HR + .15, 6, .1) for z in (z0, z1)])
    p.lump([(math.cos(t) * .28, y, 3.05 + math.sin(t) * .28) for t in np.arange(6) * PI / 3 for y in (yb, yb + rb + .95)])
    p.lump([(math.cos(t) * .36, y, .95 + math.sin(t) * .36) for t in np.arange(6) * PI / 3 for y in (yb, yb + rb + .5)])
    p.wall((-.94, F + .32, Zb + .75), (.56, .66, .7))


def rail_straight(p):
    """Six metres of line along z. The rails run through from piece to piece."""
    m = p.m
    r = m.r
    G = .72
    for i in range(8):
        z = -2.625 + i * .75
        c = m.tone(GREY_WOOD if i % 3 else WOOD_D, .12)
        k = r.uniform(-.06, .06)
        m.bar((k, .055, z + r.uniform(-.03, .03)), (2.35 + r.uniform(-.12, .12), .13, .25), {"Y": np.minimum(c * 1.12, 1), "z": c * .7, "Z": c * .75, "x": mix(c, EDGE, .3), "X": mix(c, EDGE, .3)}, rot("y", r.uniform(-1.8, 1.8)), skip="y")
    top, web = mix(IRON_L, SNOW_SIDE, .25), mix(IRON, RUST_D, .55)
    for s in (-1, 1):
        x = s * G
        m.face([(x - .035, .27, 3), (x + .035, .27, 3), (x + .035, .27, -3), (x - .035, .27, -3)], top, n=UP)
        for e in (-1, 1):
            m.face([(x + e * .035, .27, 3), (x + e * .035, .27, -3), (x + e * .035, .225, -3), (x + e * .035, .225, 3)], top * .7, n=(e, 0, 0))
            m.face([(x + e * .03, .225, 3), (x + e * .03, .225, -3), (x + e * .07, .12, -3), (x + e * .07, .12, 3)], web, n=(e, .3, 0))
        for i in range(8):
            z = -2.625 + i * .75
            if i % 3 == 0:
                m.bar((x, .135, z), (.26, .035, .16), IRON_D, skip="y")
    for x, z, rx, rz, h, yaw in ((-.05, -1.7, .58, 1.25, .20, 6), (1.18, .6, .50, 1.7, .26, -4), (-1.22, 1.5, .52, 1.4, .24, 5), (.1, 2.0, .50, .85, .16, -10)):
        m.drift((x, 0, z), rx, rz, h, yaw, n=7, y0=-.05)
    p.ramp((0, .12, -3), (0, .12, 3), 2.3, .22)
    for s in (-1, 1):
        p.lump([(s * G + x, y, z) for x, y in ((-.34, .1), (.34, .1), (-.05, .27), (.05, .27)) for z in (-3, 3)])
        p.lump([(s * x, y, z) for x, y in ((1.14, -.1), (1.14, .12), (1.45, -.1)) for z in (-3, 3)])


def signal_box(p):
    """Stone below, glass and boards above, the stair on the right. The levers still stand; one of them is thrown."""
    m = p.m
    r = m.r
    X, Z, F, E1, RI = 1.9, 2.3, 2.55, 4.95, 6.35
    b = X + .12
    # ---- lower storey: stone, shut
    for a, c, w in (((-b, Z + .12), (b, Z + .12), 4), ((b, Z + .12), (b, -Z - .12), 4), ((b, -Z - .12), (-b, -Z - .12), 4), ((-b, -Z - .12), (-b, Z + .12), 4)):
        S = Side(a, c)
        m.masonry(S.quad(0, S.L, -.1, F - .12), 5, 3, ROCK, proud=.08, relief=.07, gap=.02, moss=.12)
        if not p.lod and a[1] + c[1] + a[0] + c[0] > 0:
            for i in range(5):
                y0, y1 = (F - .02) * i / 5 - .1, (F - .02) * (i + 1) / 5 - .1
                l = .52 if i % 2 else .30
                m.face(S.quad(0, l, y0 + .01, y1 - .01, .05), m.tone(ROCK, .08) * 1.08, n=S.n)
                m.face(S.quad(S.L - (.82 - l), S.L, y0 + .01, y1 - .01, .05), m.tone(ROCK, .08) * 1.08, n=S.n)
    SF = Side((-b, Z + .12), (b, Z + .12))
    h = (.55, 1.65, .02, 2.02, "door")
    if not p.lod:
        frame_door(p, SF, h, .13, th=0, out=.06)
        m.planks(SF.quad(h[0], h[1], .02, 2.02, .03), 4, RED, dirt=.4)
        for y in (.4, 1.6):
            m.bar(SF.at(1.1, y, .045), (1.0, .10, .03), WOOD_D[1], SF.M, skip="z")
        m.bar(SF.at(1.5, 1.0, .06), (.035, .16, .04), IRON_L, SF.M, skip="z")
        window(p, SF, (2.55, 3.35, 1.0, 1.75), nx=1, ny=1, deep=-.02, lit=False)
    m.timber((-b - .16, F - .06, Z + .14), (b + .16, F - .06, Z + .14), .20, .22, WOOD_D, ch=0)
    m.timber((-b - .16, F - .06, -Z - .14), (b + .16, F - .06, -Z - .14), .20, .22, WOOD_D, ch=0)
    for s in (-1, 1):
        m.timber((s * (b + .02), F - .06, -Z - .1), (s * (b + .02), F - .06, Z + .1), .20, .22, WOOD_D, ch=0, skip="zZ")
    # ---- upper storey: windows on three sides
    wy = (F + 1.02, F + 2.05)
    fr = [(.22 + i * 1.18, .22 + i * 1.18 + 1.0, *wy, "window") for i in range(3)]
    dh = (.20, 1.36, F, F + 2.14, "door")       # near the front corner, where the stair arrives
    si = [dh, (1.95, 2.95, *wy, "window"), (3.18, 4.18, *wy, "window")]
    lf = [(.42, 1.42, *wy, "window"), (1.80, 2.80, *wy, "window"), (3.18, 4.18, *wy, "window")]
    for a, c, hs in (((-X, Z), (X, Z), fr), ((X, Z), (X, -Z), si), ((X, -Z), (-X, -Z), []), ((-X, -Z), (-X, Z), lf)):
        S = wall(p, a, c, F, E1, hs, .14, ("planks", RED, 1.7), ("flat", INN, 1), reveal=False)
        q = [h_ for h_ in hs if h_[4] == "window"]
        if q:
            band(p, S, q, 2, 2 if hs is fr else 1, snow=.05 if hs is not lf else 0)
        m.timber(S.at(0, F, 0), S.at(0, E1, 0), .18, .18, WOOD, ch=0, up=S.n, skip="zZ")
    SR = Side((X, Z), (X, -Z))
    frame_door(p, SR, dh, .11, th=.14)
    door(p, SR, dh, open_=86, hinge=0, col=WOOD, th=.05, pane=False, z=-.12)
    p.inside(lambda: m.planks([(-X, F, Z), (X, F, Z), (X, F, -Z), (-X, F, -Z)], 6, GREY_WOOD, gap=.02))
    # ---- roof
    SG = Side((-X, Z), (X, Z))
    gable(p, SG, E1, X, RI - E1, WOOD, 1.6)
    gable(p, Side((X, -Z), (-X, -Z)), E1, X, RI - E1, WOOD, 1.6)
    p.inside(lambda: m.face([(-X, E1, Z), (X, E1, Z), (X, E1, -Z), (-X, E1, -Z)], INN[0], n=-UP))
    roof(p, -Z - .42, Z + .5, RI, E1, X, .45, snow=.24, tiles=None, inside=False, ice=(4, 4), nu=4, rag=.13)
    for s in (-1, 1):
        for z0, z1 in ((-Z - .42, -Z), (Z, Z + .5)):
            m.face([(0, RI - .02, z0), (0, RI - .02, z1), (s * 2.35, E1 - .35, z1), (s * 2.35, E1 - .35, z0)], WOOD[2], n=(-s * .7, -1, 0))
        m.face([(s * X, E1 - .02, -Z), (s * X, E1 - .02, Z), (s * 2.35, E1 - .35, Z), (s * 2.35, E1 - .35, -Z)], WOOD[2], n=(-s * .7, -1, 0))
    m.bar((-.75, RI + .05, -1.2), (.5, 1.3, .5), {**{k: m.tone(ROCK, .06) for k in "xXzZ"}, "Y": ROCK[1]}, skip="y")
    m.snowbox((-.75, RI + .69, -1.2), (.54, .54), .14, n=6)
    if not p.lod:       # its board, and the arm on the roof that says stop
        m.bar((0, E1 + .42, Z + .05), (1.5, .36, .05), P.IVORY * .85, skip="z")
        m.strokes([[(-.52 + i * .26, -.10), (-.52 + i * .26, .10)] for i in range(5)] + [[(-.55, .0), (.55, .0)]], .035, WOOD_D[2], E, (0, E1 + .42, Z + .078), lift=.003)
    sg = p.part("Signal", (.0, RI + 1.55, Z - .05))
    m.pole([(0, RI - .1, Z - .05), (0, RI + 1.85, Z - .05)], .05, WOOD, 4)
    sg.face([(-.06, RI + 1.46, Z + .02), (.92, RI + 1.44, Z + .02), (.92, RI + 1.70, Z + .02), (-.06, RI + 1.64, Z + .02)], [RUST, RUST, RUST, RUST], n=(0, 0, 1))
    sg.face([(-.06, RI + 1.46, Z + .01), (.92, RI + 1.44, Z + .01), (.92, RI + 1.70, Z + .01), (-.06, RI + 1.64, Z + .01)], [RUST_D] * 4, n=(0, 0, -1))
    sg.face([(.66, RI + 1.446, Z + .024), (.76, RI + 1.444, Z + .024), (.76, RI + 1.69, Z + .024), (.66, RI + 1.683, Z + .024)], P.IVORY, n=(0, 0, 1))
    # ---- stair along the right side, up to the door
    xs = b + .16 + .60
    zd = Z - (dh[0] + dh[1]) / 2
    k = .70
    A, B_ = np.array([xs, 0, zd - k - 3.15]), np.array([xs, F, zd - k])
    stairs(p, A, B_, 1.15, 8, WOOD, snow=.05, hug="X")
    m.planks([(X, F, zd + k), (xs + .66, F, zd + k), (xs + .66, F, zd - k), (X, F, zd - k)], 5, GREY_WOOD, gap=.02)
    m.bar(((X + xs + .66) / 2, F - .11, zd), (xs + .66 - X, .17, 2 * k), WOOD_D[0], skip="Yx")
    p.wall(((X + xs + .66) / 2, F - .12, zd), (xs + .66 - X, .24, 2 * k))
    for z in (zd - k + .1, zd + k - .1):
        m.timber((xs + .56, 0, z), (xs + .56, F - .1, z), .15, .15, WOOD, ch=0, up=(0, 0, 1), skip="zZ")
    rail(p, A + [.62, 0, 0], B_ + [.62, 0, 0], posts=3, w=.09, snow=0)
    rail(p, (xs + .62, F, zd - k), (xs + .62, F, zd + k - .04), posts=2, w=.09, snow=.05, ends=(False, True))
    rail(p, (xs + .62, F, zd + k - .04), (X + .12, F, zd + k - .04), posts=2, w=.09, snow=.05, ends=(False, True))
    # ---- indoors
    def room():
        fx = -.62
        m.bar((fx, F + .16, Z - .62), (2.3, .32, .42), IRON_D, skip="y")
        for i in range(5):
            x = fx - 1.0 + i * .48
            t = .34 if i == 3 else -.12
            c = (RUST, lin("#3F5C78"), lin("#6E7F6B"))[(i * 2) % 3]
            m.timber((x, F + .30, Z - .62), (x, F + 1.02, Z - .62 - t), .045, .035, (c,), ch=0, up=(1, 0, 0), skip="zZ")
            m.bar((x, F + 1.09, Z - .62 - t * 1.1), (.04, .18, .04), IRON_L, skip="yz")
        m.bar((fx, F + 1.98 - .75 + .0, -Z + .30), (1.5, .06, .52), m.tone(WOOD, .05))     # desk against the back wall
        for x in (-.68, .68):
            m.bar((fx + x, F + .60, -Z + .32), (.07, 1.2, .44), WOOD_D[1], skip="yY")
        m.bar((fx - .15, F + 1.29, -Z + .32), (.40, .05, .28), {"Y": BONE, **{q: RUST_D for q in "xXzZ"}}, rot("y", -9), skip="y")
        m.bar((fx + .1, F + .30, -Z + .85), (.34, .62, .34), m.tone(WOOD, .05), skip="y", tap=(1.1, 1.1))
        c = np.array([fx + .95, F + 1.85, -Z + .15])
        m.lathe([(.20, 0, BRASS_D), (.20, .06, BRASS)], 9, rot("x", 90), c, col=BRASS, shine=.3, cap0=False, cap1=False)
        m.face([c + [math.cos(t) * .17, math.sin(t) * .17, .045] for t in np.arange(9) * 2 * PI / 9], BONE, n=(0, 0, 1))
        s = np.array([1.35, F, -1.75])
        m.lathe([(.22, .10), (.25, .24), (.25, .66), (.16, .76)], 6, t=s, col=IRON_D, shine=.25)
        m.face([s + [-.235, y, x] for x, y in ((-.09, .30), (.09, .30), (.09, .50), (-.09, .50))], [P.GLOW, P.GLOW, P.GLOW_HOT, P.GLOW_HOT], .97, n=(-1, 0, 0))
        m.pole([s + UP * .74, s + UP * 1.75, s + [-.0, 1.95, -.4]], .06, IRON, 3, cap=False)
        p.fires.append((s + [-.4, .5, .1], 1.9))
    p.inside(room)
    l = np.array([-.2, E1 - .02, -.2])
    m.lantern(l, 1.0)
    p.fires.append((l - UP * .35, 2.3))
    p.points["Fire"] = tuple(np.array([1.35, F + .45, -1.75]) + [-.4, 0, 0])
    # ---- outside
    crate(m, (-b - .5, 0, 1.4), .62, 14)
    m.drift((-1.1, 0, -Z - .65), 2.4, 1.2, .8, 14)
    # ---- collision
    p.wall((0, F / 2 - .05, 0), (2 * b, F + .1, 2 * Z + .24))
    p.wall((-.62, F + .55, Z - .60), (2.3, 1.1, .56))
    p.wall((-.62, F + .62, -Z + .34), (1.5, 1.26, .62))
    p.wall((1.35, F + .4, -1.75), (.5, .8, .5))
    p.wall((-b - .5, .31, 1.4), (.66, .62, .66))
    p.wall((0, E1 + .05, 0), (2 * X, .1, 2 * Z))


NOTE = {
    "watchtower": "stair from the right of the front, round the back, onto the platform at 9.2 m; hide BridgeRail and hang a footbridge from Bridge (it leads off to -X at 6.13 m)",
    "footbridge": "runs along z; its deck begins at EndA (0, 0, -6) and ends at EndB (0, 0, 6)",
    "cable_station": "enter the dock from either side, the winch room through the doorway on its right; Wheel and Winch turn about X; the cable leaves along +Z from CableTop at 4.5 m; Dock is where the car hangs when it is in",
    "cable_car": "origin on the cable, floor at Floor 3.9 m below; the way in is on +X; travels along z",
    "pylon": "the cable lies on CableL and CableR, 9.14 m up; the line runs along z",
    "carriage": "runs along z; the drift at +X leads up to the open doorway 0.85 m above the ground; Door is the slid-back door",
    "locomotive": "front +Z; the drift behind leads up into the cab, 1.12 m above the ground",
    "rail_straight": "6 m along z, gauge 1.44 m, rail heads 0.27 m up; walk along it or over it",
    "signal_box": "the stair on +X leads to the room 2.55 m up; Door turns about Y and stands open; Signal turns about Z",
}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    globals()[name](p)
    stem = name + ("_lod" if lod else "")
    t = bake(p, path, stem, GEN, **({"ground": None} if name in ("footbridge", "cable_car") else {}))
    return t, ({} if lod else dict(note=NOTE.get(name, "")))
