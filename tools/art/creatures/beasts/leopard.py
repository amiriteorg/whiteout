"""The snow leopard of docs/concept/turnaround-beasts-large.jpg: long and low, a slender face with dark-rimmed gold eyes, a tail as heavy as a leg, slate spots cut into the coat.
snow_leopard.py, the standalone model of assets/creatures, came first; its proportions, colours and clips were the start of this one."""
from mathutils.geometry import delaunay_2d_cdt
from .quad import *
from .kit import _face

TALL, MID = .845, .05            # metres, ground to ear tips; share of the height that becomes z = 0
HIGH, FUR, SIDE, LOW, DEEP = lin("#DACDC2"), lin("#CFC1B5"), lin("#C2B3A6"), lin("#A89989"), lin("#857868")
SPOT, INK, WHITE, NOSE = lin("#62626C"), lin("#25232A"), lin("#EADCCB"), lin("#9A6A5C")


def form():
    f = Form("leopard")
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.stag = {"hind": .042}
    f.tube("torso", [(0, .570, -.230, .205, .144), (0, .574, .00, .205, .182), (0, .550, .25, .228, .212), (0, .560, .41, .208, .165)], [hip, sp, ch, ch], .06)
    f.tube("neck", [(0, .650, .41, .212, .170), (0, .745, .55, .145, .145), (0, .800, .63, .120, .110)], [ch, nk, {"neck": .4, "head": .6}], .05)
    f.tube("skull", (0, .825, .655, .115, .088, .10), hd, .04)
    f.tube("front", [(.130, .55, .36, .105, .13), (.128, .38, .368, .085, .104), (.126, .22, .384, .073, .092), (.128, .09, .400, .070, .083)], [{"chest": .5, "front_upper_l": .5}, {"front_upper_l": .5, "front_lower_l": .5}, {"front_lower_l": .5, "front_cannon_l": .5}, {"front_cannon_l": .5, "front_foot_l": .5}], .035, both=True, leg="front")
    f.tube("front_paw", (.138, .052, .462, .100, .054, .118), {"front_foot_l": 1.0}, .02, both=True, leg="front")
    f.tube("hind", [(.120, .57, -.23, .115, .17), (.130, .40, -.135, .092, .120), (.130, .26, -.242, .072, .086), (.130, .09, -.236, .070, .078)], [{"hips": .5, "hind_upper_l": .5}, {"hind_upper_l": .5, "hind_lower_l": .5}, {"hind_lower_l": .5, "hind_cannon_l": .5}, {"hind_cannon_l": .5, "hind_foot_l": .5}], .035, both=True, leg="hind")
    f.tube("hind_paw", (.138, .050, -.160, .098, .052, .112), {"hind_foot_l": 1.0}, .02, both=True, leg="hind")
    f.tube("tail", [(0, .592, -.300, .088, .092), (0, .425, -.388, .095, .092), (0, .262, -.468, .100, .098), (0, .152, -.590, .105, .108), (0, .130, -.738, .105, .118)], [{"hips": .5, "tail_1": .5}, {"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_2": .4, "tail_3": .6}, {"tail_3": 1.0}], .03)
    f.tube("ear", [(.105, .90, .66, .04, .04), (.118, .95, .65, .03, .03)], {"ear_l": 1.0}, .02, both=True, zone="ear")
    return f


# half cross-sections of the face from the nose back: z, then (x, y) from the ridge down to the lip
FACE = [(.850, (0, .784), (.022, .783), (.030, .772), (.038, .758), (.036, .738), (0, .736)),
        (.830, (0, .834), (.023, .832), (.032, .806), (.056, .768), (.050, .728), (0, .724)),
        (.800, (0, .860), (.026, .858), (.041, .824), (.070, .778), (.058, .722), (0, .720)),
        (.768, (0, .892), (.033, .888), (.056, .846), (.080, .788), (.064, .720), (0, .718)),
        (.745, (0, .908), (.042, .902), (.092, .864), (.098, .800), (.074, .720), (0, .716)),
        (.700, (0, .926), (.052, .918), (.116, .874), (.126, .806), (.090, .722), (0, .710)),
        (.650, (0, .936), (.066, .926), (.132, .876), (.142, .806), (.105, .720), (0, .700)),
        (.600, (0, .930), (.070, .918), (.132, .866), (.142, .800), (.112, .715), (0, .690)),
        (.535, (0, .880), (.055, .872), (.105, .830), (.115, .780), (.085, .710), (0, .690))]
JAW = [(.838, (0, .724), (.026, .724), (.025, .692), (0, .688)), (.800, (0, .726), (.050, .726), (.037, .676), (0, .671)), (.740, (0, .726), (.070, .726), (.050, .698), (0, .692)), (.650, (0, .724), (.085, .724), (.058, .698), (0, .692))]

# the spots: seen from the side (z, y, half length, half height, degrees), from the front and from behind (x, y, ...), in pixels of the 900 px drawing
FLANK = [(535, 312, 50, 27, 33), (705, 268, 52, 25, 4), (870, 264, 52, 25, -3), (775, 335, 42, 42, 0), (630, 378, 40, 42, 0), (710, 458, 43, 45, 0), (912, 360, 35, 34, 0), (1012, 302, 45, 42, 0), (1040, 402, 25, 27, 20), (965, 423, 15, 14, 0),
         (1122, 247, 36, 28, 40), (1212, 207, 35, 28, 0), (1172, 317, 34, 34, 0), (1187, 461, 38, 41, 0), (1290, 273, 24, 37, 0), (1300, 186, 23, 21, 25), (1292, 130, 34, 14, 24),
         (1141, 644, 28, 30, 0), (600, 518, 28, 37, 15), (737, 555, 31, 21, 42), (643, 600, 27, 21, 35), (562, 695, 26, 29, 0),
         (455, 455, 37, 45, 0), (411, 590, 37, 42, 0), (343, 692, 38, 41, 0), (193, 742, 72, 74, 0)]
FRONT = [(173, 768, 26, 25, 0)]
# over the corner between front and side: x, y, z in shares, half length, half height
CORNER = [(.150, .372, .440, 40, 40), (.150, .238, .440, 30, 34), (.170, .575, .455, 30, 40)]
# marks on the face, from the front: x, y in shares, half length, half height in pixels, degrees
MARKS = [(0, .922, 30, 17, 0), (.019, .886, 4.5, 11, 0), (.041, .894, 4.5, 9, 8), (.060, .912, 24, 4.5, -30), (.124, .848, 10, 19, -18), (.092, .830, 12, 10, -30), (.128, .800, 8, 10, 0)]
BACK = [(270, 310, 54, 48, 0), (270, 485, 50, 46, 0), (270, 612, 55, 48, 0), (270, 203, 52, 26, 0), (172, 390, 23, 43, 0), (190, 137, 24, 22, 35)]


def inlay(S, at, look, a, b, tilt, col, seed=0, corners=6, shape=None, base=None):
    """A patch of another colour cut into the skin itself: the facets under a polygon are divided along its edges, so the pattern lies in the coat and bends with it.
    at: a place in front of the skin, look: the way to it; a, b: half its length and height, or shape: its corners (u, v), metres. base: the coat's own tone, against which its light and dark carry over."""
    base = FUR if base is None else base
    look = xf.unit(Q(look, float))
    n = -look
    u = np.cross([0, 1.0, 0], n) if abs(n[1]) < .9 else Q([1.0, 0, 0])
    u = xf.unit(u)
    v = np.cross(n, u)
    r = rnd(seed)
    if shape is None:
        ph, t = r.uniform(0, 1) * .5 + np.pi / 6, np.radians(tilt)
        shape = [(a * k * np.cos(q) * np.cos(t) - b * k * np.sin(q) * np.sin(t), a * k * np.cos(q) * np.sin(t) + b * k * np.sin(q) * np.cos(t)) for q, k in ((ph + 2 * np.pi * i / corners, r.uniform(1.0, 1.14)) for i in range(corners))]
    poly = Q(shape, float)
    if (np.cross(poly, np.roll(poly, -1, 0))).sum() < 0:
        poly = poly[::-1]
    V = Q(S.v)
    tri = [f[0] for f in S.f]
    t3 = [i for i, f in enumerate(tri) if len(f) == 3]
    tree = BVHTree.FromPolygons([Vector(p) for p in V], [tuple(tri[i]) for i in t3], all_triangles=True)
    h = tree.ray_cast(Vector(at), Vector(look))
    if h[0] is None:
        return False
    reach = .9 * np.ptp(poly, 0).max() / 2
    P = np.stack([(V - Q(h[0])) @ u, (V - Q(h[0])) @ v], 1)
    e0, e1 = poly, np.roll(poly, -1, 0)

    def inside(q):
        d = e1 - e0
        return bool((d[:, 0] * (q[1] - e0[:, 1]) - d[:, 1] * (q[0] - e0[:, 0]) > -1e-12).all())

    def cut(p, q):
        """Shares of the way p-q at which it crosses the polygon."""
        o = []
        for x, y in zip(e0, e1):
            d, e = q - p, y - x
            k = d[0] * e[1] - d[1] * e[0]
            if abs(k) > 1e-15:
                s, w = ((x[0] - p[0]) * e[1] - (x[1] - p[1]) * e[0]) / k, ((x[0] - p[0]) * d[1] - (x[1] - p[1]) * d[0]) / k
                if 1e-4 < s < 1 - 1e-4 and -1e-9 <= w <= 1 + 1e-9:
                    o.append(s)
        return sorted(o)
    own = {}
    for i in t3:
        f = tri[i]
        for k in range(3):
            own.setdefault(tuple(sorted((f[k], f[(k + 1) % 3]))), []).append(i)

    def hit(i):
        p = P[list(tri[i])]
        return any(inside(q) for q in p) or any(cut(p[k], p[(k + 1) % 3]) for k in range(3)) or all((lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))(p[k], p[(k + 1) % 3], np.zeros(2)) > 0 for k in range(3))
    todo, seen = [t3[h[2]]], {t3[h[2]]}
    while todo:                                                     # over the skin from the place that was hit, as far as it looks this way
        i = todo.pop()
        f = tri[i]
        for k in range(3):
            for j in own[tuple(sorted((f[k], f[(k + 1) % 3])))]:
                if j not in seen:
                    m = V[list(tri[j])]
                    if xf.unit(np.cross(m[1] - m[0], m[2] - m[0])) @ n > .12 and np.abs((m - Q(h[0])) @ n).min() < reach and hit(j):
                        seen.add(j), todo.append(j)
    new, share = [], {}
    for i in seen:
        f, cs, em, sg = S.f[i]
        p = P[list(f)]
        c = np.mean(Q(cs, float), 0)
        ids, pts, edges = list(f), [q for q in p], []
        for k in range(3):
            x, y = f[k], f[(k + 1) % 3]
            key = (min(x, y), max(x, y))
            if key not in share:
                share[key] = [S.add_v([V[key[0]] + (V[key[1]] - V[key[0]]) * s], wmix_(S.w[key[0]], S.w[key[1]], s)) for s in cut(P[key[0]], P[key[1]])]
            on = share[key] if x < y else share[key][::-1]
            ch = [k]
            for g in on:
                ids.append(g), pts.append(Q([(S.v[g] - Q(h[0])) @ u, (S.v[g] - Q(h[0])) @ v])), ch.append(len(ids) - 1)
            ch.append((k + 1) % 3)
            edges += list(zip(ch[:-1], ch[1:]))
        M = np.linalg.inv(np.concatenate([p.T, np.ones((1, 3))]))
        cor = {}
        for k, q in enumerate(poly):
            l = M @ [q[0], q[1], 1]
            if l.min() > 1e-4:
                w = {}
                for z, m in zip(l, f):
                    for bn, x in S.w[m].items():
                        w[bn] = w.get(bn, 0) + x * z
                ids.append(S.add_v([sum(z * V[m] for z, m in zip(l, f))], w)), pts.append(q)
                cor[k] = len(ids) - 1
        brim = [k for k in range(len(ids)) if k not in cor.values() and k > 2]
        for k in range(len(poly)):                                  # the polygon's edges within this facet
            d = e1[k] - e0[k]
            L = d @ d
            row = [(((pts[m] - e0[k]) @ d) / L, m) for m in brim if abs(d[0] * (pts[m][1] - e0[k][1]) - d[1] * (pts[m][0] - e0[k][0])) < 1e-7 * L ** .5 + 1e-9]
            row += [(0.0, cor[k])] if k in cor else []
            row += [(1.0, cor[(k + 1) % len(poly)])] if (k + 1) % len(poly) in cor else []
            row.sort()
            edges += [(x[1], y[1]) for x, y in zip(row[:-1], row[1:])]
        sc = 1 / max(np.ptp(p[:, 0]), np.ptp(p[:, 1]))
        o = np.mean(p, 0)
        out = delaunay_2d_cdt([Vector((q - o) * sc) for q in pts], edges, [], 0, 1e-7)
        if len(out[0]) != len(pts):
            new.append(S.f[i])
            continue
        back = [q[0] for q in out[3]]
        up = np.cross(p[1] - p[0], p[2] - p[0]) > 0
        for t in out[2]:
            g = [back[x] for x in t]
            q = [pts[x] for x in g]
            ar = np.cross(q[1] - q[0], q[2] - q[0])
            if abs(ar) < 1e-10:
                continue
            g = g if (ar > 0) == up else g[::-1]
            k = np.clip(c.mean() / base.mean(), .55, 1.2) ** .8
            new.append(([ids[x] for x in g], [np.clip(col * k, 0, 1) if inside(np.mean(q, 0)) else c] * 3, em, sg))
    S.f = [f for i, f in enumerate(S.f) if i not in seen] + new
    return True


def wmix_(a, b, t):
    return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in dict.fromkeys([*a, *b])}


def build():
    H = TALL
    f = form().load()
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    zy = lambda *a: [((z - MID) * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .81, .63), jaw=p(0, .735, .70), ears=p(.10, .89, .66), joints=dict(front=zy((.35, .56), (.315, .38), (.385, .20), (.395, .07)), hind=zy((-.22, .59), (-.115, .40), (-.245, .245), (-.225, .07))))
    S = Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .12 * N[:, 1], [(.0, SIDE), (.30, mix(SIDE, FUR, .5)), (.60, FUR), (.86, HIGH)])
        c = blendc(c, LOW, .85 * xf.sm(-.15, -.75, N[:, 1]))
        c = blendc(c, DEEP, .75 * xf.sm(.42, .30, y) * xf.sm(.11, .06, x) * (N[:, 0] * P[:, 0] < 0) * xf.sm(-.36, -.30, z))
        c = blendc(c, LOW, .5 * xf.sm(.45, .60, z) * xf.sm(.74, .66, y) * xf.sm(.56, .64, y))                       # the shade under the chin
        return c
    paws(S, f, mix(SIDE, FUR, .7), LOW, claw=INK, heel=1.05, high=1.95, gap=.05, dark=.26, toe=(.95, .82, .52), clawy=(.34, .02, .05))
    hd = {"head": 1.0}
    skin = Coat()
    net = hide(skin, part(f, "body"), 620, .0105 * H, paint, lambda P: xf.sm(.46, .32, P[:, 1] / H) * (P[:, 2] / H > -.42), crisp=.95, light=.30, step=.085, long_=True, floor=.008, sink=tuck(.50 * H, .62 * H, .81 * H, .8))
    loft(skin, section(FACE, H, MID), paint, hd, net, crisp=.92, light=.26)
    # the breast: two pale chevrons
    for lo, hi, c in ((.500, .575, WHITE), (.455, .500, FUR)):
        inlay(skin, p(0, .54, 1.2), (0, 0, -1), 0, 0, 0, c, shape=[Q([x, y]) * H for x, y in ((0, lo - .54), (.115, hi - .54 + .005), (.115, hi - .54 + .06), (0, hi - .54))])
        inlay(skin, p(0, .54, 1.2), (0, 0, -1), 0, 0, 0, c, shape=[Q([x, y]) * H for x, y in ((0, lo - .54), (-.115, hi - .54 + .005), (-.115, hi - .54 + .06), (0, hi - .54))])
    k = H / 900
    n = 0
    for i, (x, y, a, b, t) in enumerate(FLANK):
        z, y = (x - 822) / 900, (904 - y) / 900
        for s in (1, -1):
            n += not inlay(skin, p(s * 1.0, y + .35 * (y > .70 and z < .3), z), (-s, -.35 * (y > .70 and z < .3), 0), a * k, b * k, t * (1 if s < 0 else -1), SPOT, seed=i)
    for i, (x, y, a, b, t) in enumerate(FRONT):
        for s in (1, -1):
            n += not inlay(skin, p(s * (268 - x) / 900, (916 - y) / 900, 1.5), (0, 0, -1), a * k, b * k, 0, SPOT, seed=40 + i)
    for i, (x, y, a, b, t) in enumerate(BACK):
        for s in (1, -1) if x < 260 else (1,):
            n += not inlay(skin, p(s * (268 - x) / 900, (916 - y) / 900, -1.5), (0, 0, 1), a * k, b * k, t * s, SPOT, seed=50 + i)
    for i, (x, y, z, a, b) in enumerate(CORNER):
        for s in (1, -1):
            n += not inlay(skin, p(s * (x + .7), y, z + .7), (-s, 0, -1), a * k, b * k, 0, SPOT, seed=70 + i)
    for i, (x, y, a, b, t) in enumerate(MARKS):
        for s in (1, -1) if x else (1,):
            n += not inlay(skin, p(s * x, y, 1.5), (0, 0, -1), a * k, b * k, t * s, mix(SPOT, INK, .35) if a < 5 else SPOT, seed=80 + i)
    n += not inlay(skin, p(0, 1.0, -.70), (0, -1, 0), 66 * k, 66 * k, 0, SPOT, seed=90)               # over the end of the tail
    print("SPOTS missed", n)
    S.merge(skin)
    face(S, net, H, p, paint)
    st = f.stag
    m = Mover(sk, S, .757 * H, (.0, st["hind"] * H), p(0, .785, .87), tailmin=.004)
    clips(m)
    return sk, S, m.C, m.speeds


def face(S, net, H, p, paint):
    hd = {"head": 1.0}
    loft(S, section(JAW, H, MID), lambda P, N: np.where((N[:, 1] < -.6)[:, None], SIDE, HIGH), {"jaw": 1.0}, light=.2)
    eyes(S, net, p(.0600, .856, .77), (.42, .06, .90), .0285 * H, .0125 * H, 9, lin("#D6BC60"), INK, lid=.55, round_=.66, brow=1.22, front=True, sink=.0, catch=.12, glint=lin("#F4EFE0"), pupil=INK,
         shape=[(1.25, .50), (.50, .88), (-.45, .80), (-1.12, -.80), (-.50, -.82), (.45, -.66)])
    # lips: a line from under the nose outwards and up at its end
    for s in (1, -1):
        P = []
        for i, (x, y) in enumerate(((.0, .744), (.012, .739), (.026, .736), (.040, .735), (.052, .737), (.062, .743), (.069, .752))):
            d = xf.unit(Q([s * x * 9, 0, .55]))
            h = net.ray(p(s * x, y, .80) + d * H * .5, -d)
            q = h[0] if h else p(s * x, y, .80)
            P += [q + d * .0058 + Q([0, k * H * (.0036, .0038, .0040, .0040, .0036, .0026, .0004)[i], 0]) for k in (1, -1)]
        i0 = S.add_v(P, hd)
        for a in range(0, 12, 2):
            _face(S, i0, P, [((a, a + 1, a + 3, a + 2), INK)], Q([s * .4, 0, 1.0]))
    # the mouth behind the lips: a dark red roof and floor, four fangs that show when the jaw drops
    for w, y, o in ((hd, .7185, -1.0), ({"jaw": 1.0}, .7275, 1.0)):
        V = Q([p(x, y, z) for x, z in ((-.026, .832), (.026, .832), (.054, .79), (.066, .72), (-.066, .72), (-.054, .79))])
        _face(S, S.add_v(V, w), V, [((0, 1, 2, 3, 4, 5), lin("#4A1F26"))], Q([0, o, 0]))
        for s in (1, -1):
            x, z, l = (.038, .812, .036) if o < 0 else (.027, .812, .026)
            V = Q([p(s * (x + a), y - o * .002, z + b) for a, b in ((-.0085, .004), (.0085, .002), (0, -.012))] + [p(s * x, y + o * l, z)])
            i = S.add_v(V, w)
            for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
                _face(S, i, V, [(f, WHITE)], V[list(f)].mean(0) - V.mean(0))
    # the nose: warm leather on top, dark below, a line down to the lips
    V = Q([p(x, y, z) for x, y, z in ((-.034, .808, .832), (.034, .808, .832), (.024, .802, .856), (-.024, .802, .856), (-.034, .787, .842), (.034, .787, .842), (.011, .768, .856), (-.011, .768, .856), (-.005, .744, .855), (.005, .744, .855), (-.018, .764, .846), (.018, .764, .846))])
    i = S.add_v(V, hd)
    for f, c, o in (((0, 1, 2, 3), NOSE, (0, 1, .3)), ((3, 2, 6, 7), mix(INK, NOSE, .12), (0, 0, 1)), ((0, 3, 4), INK, (-1, 0, .5)), ((1, 2, 5), INK, (1, 0, .5)), ((3, 7, 4), INK, (-.5, -.2, 1)), ((2, 6, 5), INK, (.5, -.2, 1)), ((4, 7, 10), INK, (-.6, -.8, .3)), ((5, 6, 11), INK, (.6, -.8, .3)), ((7, 6, 9, 8), INK, (0, 0, 1))):
        _face(S, i, V, [(f, c)], Q(o, float))
    # the ruff: three tufts each side, their points behind the jaw
    for A, B, T, M, c in (((.134, .826, .690), (.104, .772, .748), (.152, .768, .572), (.139, .796, .685), HIGH), ((.108, .770, .750), (.072, .728, .755), (.143, .710, .573), (.126, .748, .680), WHITE), ((.092, .738, .725), (.056, .706, .735), (.106, .690, .606), (.098, .712, .680), FUR)):
        for s in (1, -1):
            V = Q([p(s * x, y, z) for x, y, z in (A, B, T, M)] + [p(s * (T[0] - .05), T[1] + .02, .66)])
            i = S.add_v(V, hd)
            o = Q([s, .1, .3])
            _face(S, i, V, [((0, 3, 2), c * 1.04), ((1, 3, 2), c * .90), ((0, 1, 3), c * .98)], o)
            _face(S, i, V, [((1, 2, 4), LOW), ((0, 2, 4), LOW)], Q([-s * .2, -1.0, -.3]))
    for k in "lr":
        round_ear(S, k, p, H)


def round_ear(S, k, p, H):
    """Short and round: a pale rim, a grey hollow, a dark back."""
    s = 1 if k == "l" else -1
    w = {"ear_" + k: 1.0}
    rim = [(.050, .926, .668), (.068, .960, .672), (.092, .978, .662), (.120, .977, .650), (.144, .955, .640), (.151, .916, .636), (.136, .862, .640)]
    c = Q([.104, .908, .652])
    ring_ = lambda k, d, back=0.0: [p(s * (c[0] + (x - c[0]) * k), c[1] + (y - c[1]) * k, c[2] + (z - c[2]) * k + d) for x, y, z in rim]
    n = len(rim)
    V = ring_(1.0, 0) + ring_(.86, .002) + ring_(.52, -.010) + [p(s * .106, .905, .628)] + ring_(.92, -.038) + [p(s * .100, .900, .588)]
    i = S.add_v(V, w)
    f, b = Q([.25 * s, 0, 1.0]), Q([0, .2, -1.0])
    for a in range(n - 1):
        _face(S, i, V, [((a, a + 1, n + a + 1, n + a), INK * 1.5 if a < 5 else HIGH)], f)
        _face(S, i, V, [((n + a, n + a + 1, 2 * n + a + 1, 2 * n + a), HIGH * (1.0 if a > 2 else .92))], f)
        _face(S, i, V, [((2 * n + a, 2 * n + a + 1, 3 * n), lin("#7E736C"))], f)
        m = (V[a] + V[a + 1]) / 2 - p(s * c[0], c[1], c[2])
        q = 3 * n + 1 + a
        _face(S, i, V, [((a, a + 1, q + 1, q), INK * 1.5)], m)
        _face(S, i, V, [((q, q + 1, 4 * n + 1), INK * (1.8 if a in (2, 3) else 1.4))], m * .5 + b * .02)


def clips(m):
    u = m.u
    m.idle(4.8)
    m.look(2.2, up=7)
    m.go("walk", 1.05, 46, "walk")
    m.go("trot", 2.85, 30, "trot")
    m.go("run", 7.5, 26, "run", sink=.02)
    m.go("stalk", .70, 64, "walk", sink=.17, high=1.0, add={"neck.pitch": 26, "head.pitch": -22, "chest.pitch": 4, "ears.pitch": -16, "tail_1.pitch": 4})
    m.jump(.85)
    g = {"neck.pitch": 20, "head.pitch": -16, "chest.pitch": 7, "hips.pitch": 3, "hips.y": -.09 * u, "ears.pitch": -40, "jaw.pitch": 14, "tail_1.pitch": 10, "front_l.z": .08 * u, "front_r.z": -.03 * u}
    m.key("growl", 1.6, [(0, g), (.2, {"jaw.pitch": 24, "head.yaw": 1.5}), (.45, {"jaw.pitch": 18, "head.yaw": -1.5, "chest.pitch": 8}), (.7, {"jaw.pitch": 30, "head.yaw": 1.5, "neck.pitch": 18}), (1.0, {"jaw.pitch": 19, "head.yaw": -1}), (1.25, {"jaw.pitch": 25, "head.yaw": 1, "chest.pitch": 6}), (1.6, g)], True, breath=2, tail=2.0)
    m.tails()
    print("MOVE", m.report())


SPEC = dict(height=.64, budget=4000, ao=.15, loops=["idle", "walk", "trot", "run", "stalk", "growl"], notes="height at the shoulder; jump height is animated on the hips, the root stays")
