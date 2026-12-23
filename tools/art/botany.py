"""Trees and undergrowth of the botany sheet (docs/concept/botany.jpg). One mesh, one material, origin at ground contact.
A conifer is a trunk with separate drooping boughs: each bough is a tent of needles with ragged hanging tips and a mound of snow on its back."""
import math
import random
import numpy as np
from wo import palette as P
from wo.mesh import Mesh, rot, ring

GEN = "tools/art/botany.py"
NEEDLE = P.lin("#3F545A")          # near black-green, sampled off the sheets: #303843 in the folds, #43535C on the backs
NEEDLE_LIGHT = P.lin("#53696C")
NEEDLE_DARK = P.lin("#2E3A44")
BOUGH, BOUGH_LIGHT, BOUGH_DARK = P.lin("#50706F"), P.lin("#6D8C80"), P.lin("#3B4F5A")          # boughs within 60 m: between the close tree's greens and the far one's near-black
BARK = P.lin("#7D6051")
BARK_DARK = P.lin("#584642")
DEADWOOD = P.lin("#8A7468")
TWIG_RED = P.lin("#8C4F3F")
HEATHER = P.lin("#8E5A78")
HEATHER_LIGHT = P.lin("#B0809A")
LEAF = P.lin("#6B5A3C")
BERRY = P.lin("#C23A33")
MOSS = P.lin("#75794C")
MOSS_PALE = P.lin("#A9AF93")
ICE = P.lin("#BFE3EE")


def bough(m, c, az, L, W, rnd, rise=.16, droop=.62, tent=.42, hang=.12, snow=1.0, pile=.16, small=False, tone=0.0):
    """c: where it leaves the trunk. snow 0..1: how much of its back is covered; pile: height of the mound relative to L."""
    d = np.array([math.cos(az), 0, math.sin(az)])
    s = np.array([-d[2], 0, d[0]])
    skew = rnd.uniform(-.14, .14)

    def at(u, w, dy=0.0):
        y = L * (rise * u - droop * u * u) - tent * abs(w) * W + dy
        return c + d * (L * u) + s * (w * W + skew * L * u * u) + np.array([0, y, 0])
    j = lambda a: rnd.uniform(-a, a)
    h = hang * L + .05
    if small:
        N = [at(.04, -.16), at(.56 + j(.06), -.62), at(.62 + j(.06), .60), at(.04, .16)]
        T = [at(.60 + j(.08), -1.05, -h), at(1.04 + j(.08), j(.16), -h * 1.2), at(.58 + j(.08), 1.05, -h)]
        C = [at(.42, j(.1), .05 * L)]
        top = [(0, 0, 1), (0, 1, 2), (0, 2, 3), (0, 3, 0)]
        U = at(.42, 0, -.30 * W - .04 * L)
    else:
        N = [at(.03, -.14), at(.40 + j(.05), -.70), at(.76 + j(.05), -.56), at(.80 + j(.05), .52), at(.42 + j(.05), .70), at(.03, .14)]
        T = [at(.36 + j(.07), -1.10, -h), at(.74 + j(.06), -1.06, -h * 1.15), at(1.05 + j(.06), j(.2), -h * 1.35), at(.78 + j(.06), 1.04, -h * 1.15), at(.34 + j(.07), 1.10, -h)]
        C = [at(.26, j(.08), .05 * L), at(.63, j(.12), .06 * L)]
        top = [(0, 0, 1), (1, 1, 2), (1, 2, 3), (1, 3, 4), (0, 4, 5), (0, 5, 0)]
        U = at(.46, 0, -.34 * W - .05 * L)
    n, t, k, u = m.add_v(N), m.add_v(T), m.add_v(C), m.add_v([U])
    g = P.mix(BOUGH, BOUGH_LIGHT, float(np.clip(rnd.uniform(-.1, .7) + tone, 0, 1)))
    sn = P.mix(P.SNOW, P.SNOW_DEEP, rnd.uniform(0, .18))

    def back(f, q):
        m.add_f(f, P.mix(g, BOUGH, rnd.random() * .6), 0)
    for z, (q, a, b) in enumerate(top):
        back([k + q, n + b, n + a], z)
    if not small:
        back([k, k + 1, n + 1], 6)
        back([k + 1, k, n + 4], 7)
    for i in range(len(T)):
        m.add_f([n + i, n + i + 1, t + i], P.mix(g, BOUGH_DARK, rnd.random() * .35), 0)
        if small:
            m.add_f([u, n + i, n + i + 1], P.mix(BOUGH_DARK, BOUGH, rnd.random() * .3), 0)
        else:
            m.add_f([u, n + i, t + i], P.mix(BOUGH_DARK, BOUGH, rnd.random() * .45), 0)
            m.add_f([u, t + i, n + i + 1], P.mix(BOUGH_DARK, BOUGH, rnd.random() * .25), 0)
    # the snow is a body of its own: a rounded loaf that lies along the bough and sags over its sides, with the green showing all round it
    laden = rnd.random() < snow
    if laden:
        lee = rnd.uniform(-.14, .14)
        low = P.mix(sn, P.SNOW_DEEP, .75)
        sg = m.sg()
        if small:
            r = m.add_v([at(.02, lee * .3, .02 * L), at(.50, lee - .66, -.03 * L), at(.93, lee * .6, -.02 * L), at(.50, lee + .66, -.03 * L)])
            k = m.add_v([at(.44, lee, pile * L + .06)])
            for i in range(4):
                m.add_f([k, r + (i + 1) % 4, r + i], [sn, low, low], sg)
        else:
            r = m.add_v([at(.03, lee * .3, .02 * L), at(.36, lee - .66, -.03 * L), at(.76, lee - .54, -.03 * L), at(1.0, lee * .7, -.03 * L), at(.76, lee + .54, -.03 * L), at(.36, lee + .66, -.03 * L)])
            k = m.add_v([at(.28, lee * .6, pile * L * .9 + .05), at(.68, lee, pile * L * 1.05 + .05)])
            for q, a, b in ((0, 0, 1), (1, 1, 2), (1, 2, 3), (1, 3, 4), (0, 4, 5), (0, 5, 0)):
                m.add_f([k + q, r + b, r + a], [sn, low, low], sg)
            m.add_f([k, k + 1, r + 1], [sn, sn, low], sg)
            m.add_f([k + 1, k, r + 4], [sn, sn, low], sg)
    return laden


def _fix(m, i0, centre):
    """Turn every bough face added since i0 so its front looks away from the bough's inside point."""
    for q in range(i0, len(m.f)):
        idx, cs, es, sg = m.f[q]
        a, b, c = (m.v[i] for i in idx[:3])
        if np.cross(b - a, c - a) @ ((a + b + c) / 3 - centre) < 0:
            m.f[q] = (idx[::-1], cs[::-1], es[::-1], sg)


def put_bough(m, c, az, L, W, rnd, **k):
    i0 = len(m.f)
    laden = bough(m, np.asarray(c, float), az, L, W, rnd, **k)
    m.boughs = getattr(m, "boughs", []) + [(np.asarray(c, float), az, L, W, {**k, "snow": float(laden)})]          # conifers.py grows the close tree on the same skeleton
    d = np.array([math.cos(az), 0, math.sin(az)])
    rise, droop = k.get("rise", .16), k.get("droop", .62)
    y = L * (rise * .45 - droop * .2)
    _fix(m, i0, np.asarray(c, float) + d * L * .45 + np.array([0, y - .10 * W + (.02 if k.get("snow", 1) else 0) * L, 0]))


def trunk(m, pts, rad, col=BARK, n=6, snow_side=None):
    m.stem = pts
    cols = [P.mix(col, BARK_DARK, .55)] + [col] * (len(pts) - 1)
    m.tube(pts, rad, cols, n, cap0=False, cap1=False, smooth=False)


def along(pts, y):
    for a, b in zip(pts, pts[1:]):
        if a[1] <= y <= b[1]:
            f = (y - a[1]) / (b[1] - a[1])
            return np.array(a) * (1 - f) + np.array(b) * f
    return np.array(pts[-1])


def hood(m, c, r, h, n, rnd, lean=(0, 0), green=True):
    """The pointed snow hood on a leader, with a ring of hanging needles under it. 2n triangles (n without the needles)."""
    a0 = rnd.random() * 6.28
    sg = m.sg()
    b = m.add_v([[c[0] + math.cos(a0 + 6.283 * i / n) * r * rnd.uniform(.85, 1.15), c[1] + rnd.uniform(-.06, .06) * h, c[2] + math.sin(a0 + 6.283 * i / n) * r * rnd.uniform(.85, 1.15)] for i in range(n)])
    a = m.add_v([[c[0] + lean[0], c[1] + h, c[2] + lean[1]]])
    for i in range(n):
        m.add_f([b + (i + 1) % n, b + i, a], P.SNOW if i % 3 == 0 else P.mix(NEEDLE, NEEDLE_LIGHT, .3), sg if i % 3 == 0 else 0)
    if green:
        t = m.add_v([[c[0] + math.cos(a0 + 6.283 * (i + .5) / n) * r * 1.35, c[1] - h * rnd.uniform(.28, .42), c[2] + math.sin(a0 + 6.283 * (i + .5) / n) * r * 1.35] for i in range(n)])
        for i in range(n):
            m.add_f([b + i, b + (i + 1) % n, t + i], P.mix(NEEDLE, NEEDLE_DARK, rnd.random() * .5), 0)


def core(m, pts, y0, y1, r, n=5):
    """Dark heart so the sky doesn't show through the middle."""
    m.heart = r
    a, b = along(pts, y0), along(pts, y1)
    q = m.add_v(ring(a, r, r, n))
    k = m.add_v([b])
    for i in range(n):
        m.add_f([q + i, q + (i + 1) % n, k], NEEDLE_DARK, 0)


def spruce_laden(H=9.0, R=2.85, seed=5):
    """Snow-laden spruce: few big boughs, each carrying a thick mound."""
    rnd = random.Random(seed)
    m = Mesh()
    pts = [(0, -.3, 0), (.05, H * .45, .03), (.18, H * .93, .10)]
    trunk(m, pts, [.34, .20, .05], n=4)
    core(m, pts, H * .17, H * .80, R * .36, 4)
    tiers = [(.225, 4, 1.0), (.39, 4, .88), (.555, 4, .72), (.70, 4, .56), (.825, 3, .42)]
    az = .4
    for k, (u, n, r) in enumerate(tiers):
        az += math.pi / n + rnd.uniform(-.2, .2)
        for i in range(n):
            a = az + 2 * math.pi * i / n + rnd.uniform(-.16, .16)
            y = H * u + rnd.uniform(-.035, .035) * H
            L = R * r * rnd.uniform(.86, 1.14)
            put_bough(m, along(pts, y), a, L, L * .68 * rnd.uniform(.94, 1.1), rnd, rise=.24, droop=.74, tent=.50, hang=.13, snow=.78, pile=.22, small=k > 2)
    hood(m, along(pts, H * .875), .46, H * .125, 4, rnd, (.12, .05))
    return m, dict(dist=1.2, strength=.45, floor=.45)


def spruce_asym(H=11.0, seed=11):
    """Asymmetrical spruce: long boughs on the lee side, a bare trunk with dead stubs to the wind."""
    rnd = random.Random(seed)
    m = Mesh()
    pts = [(0, -.3, 0), (.12, H * .30, .02), (.42, H * .66, .06), (.95, H * .97, .1)]
    trunk(m, pts, [.40, .29, .17, .04], n=4)
    lee = math.pi
    #        height, angle from the lee, length
    rows = [(.215, (-1.15, -.25, .75), (2.7, 4.1, 3.3)), (.345, (-1.55, -.35, 1.0), (2.2, 3.3, 3.2)), (.48, (-1.1, -.1, .9, 2.4), (2.3, 3.0, 2.5, 1.74)),
            (.61, (-1.5, 0, 1.6), (1.8, 2.3, 1.9)), (.735, (-1.4, .1, 1.9), (1.65, 1.74, 1.5)), (.845, (-.2, 2.6), (1.4, 1.2))]
    for k, (u, an, ln) in enumerate(rows):
        for a, L in zip(an, ln):
            y = H * u + rnd.uniform(-.03, .03) * H
            L *= rnd.uniform(.94, 1.08)
            put_bough(m, along(pts, y), lee + a + rnd.uniform(-.1, .1), L, L * rnd.uniform(.42, .50), rnd, rise=.12, droop=.52, tent=.55, hang=.15, snow=.80 if k < 4 else .6, pile=.10,
                      small=k > 3 or L < 2.05)
    for y, a, L in ((.17, .5, 1.3), (.30, -.4, 1.5)):
        c = along(pts, H * y)
        e = c + np.array([math.cos(a) * L, L * .1, math.sin(a) * L])
        m.tube([c, e], [.055, .012], [BARK, BARK_DARK], 3, cap0=False, cap1=False, smooth=False)
    hood(m, along(pts, H * .90), .32, H * .09, 4, rnd, (.16, .02))
    return m, dict(dist=1.2, strength=.45, floor=.45)


def fir(H=10.5, R=1.95, seed=37, tiers=8, per=4, snow=.72, wood=.24):
    """Alpine fir: a narrow spire of short, close tiers."""
    rnd = random.Random(seed)
    m = Mesh()
    pts = [(0, -.25, 0), (.03, H * .5, 0), (.05, H * .97, .03)]
    trunk(m, pts, [wood, wood * .6, .03], n=4)
    core(m, pts, H * .15, H * .9, R * .30, 4)
    az = 0
    for k in range(tiers):
        u = k / (tiers - 1)
        y = H * (.17 + .73 * u ** .95)
        r = R * (1 - u) ** .85 + R * .24
        n = per if k < tiers - 1 else per - 1
        az += math.pi / n + rnd.uniform(-.25, .25)
        for i in range(n):
            a = az + 2 * math.pi * i / n + rnd.uniform(-.2, .2)
            L = r * rnd.uniform(.80, 1.16)
            put_bough(m, along(pts, y + rnd.uniform(-.018, .018) * H), a, L, L * .62, rnd, rise=.12, droop=.54, tent=.42, hang=.13, snow=snow, pile=.13, small=True, tone=.05)
    hood(m, along(pts, H * .925), .22, H * .075, 3, rnd)
    return m, dict(dist=1.0, strength=.45, floor=.45)


def conifer_lod(H, R, tiers, base=.12, lean=(0, 0), off=(0, 0), snow=1.0, seed=1, n=4, wood=.2):
    """The same tree far away: close skirts of n planes, each turned and uneven so the outline stays ragged, snow at the root of every fourth. n triangles a tier and a trunk."""
    rnd = random.Random(seed)
    m = Mesh()
    spike(m, (0, -.3, 0), (0, H * .7, 0), wood * 1.15, BARK_DARK)
    q = 0
    for t in range(tiers):
        u = t / tiers
        yb = H * (base + (.93 - base) * u ** .92)
        top = min(H, yb + H * (1 - base) / tiers * 1.75) if t < tiers - 1 else H
        r = R * (1 - u) ** .85 + R * .13
        c = np.array([lean[0] * u + off[0] * (1 - u), 0, lean[1] * u + off[1] * (1 - u)])
        ph = t * 1.9
        a = m.add_v([[lean[0] * top / H, top, lean[1] * top / H]])
        w = [rnd.uniform(.74, 1.16) for _ in range(n)]
        e = m.add_v([[c[0] + math.cos(ph + 6.283 * i / n) * r * w[i], yb - r * .20 * w[i] + rnd.uniform(-.05, .05) * r, c[2] + math.sin(ph + 6.283 * i / n) * r * w[i]] for i in range(n)])
        for i in range(n):
            g = P.mix(NEEDLE_DARK, NEEDLE_LIGHT, rnd.random() * .75)
            q += 1
            if (q * 5 + t) % 13 < 3 and rnd.random() < snow:
                m.add_f([a, e + (i + 1) % n, e + i], [P.SNOW, P.mix(P.SNOW, g, .72), P.mix(P.SNOW, g, .35)], 0)
            else:
                m.add_f([a, e + (i + 1) % n, e + i], [P.mix(g, NEEDLE_LIGHT, .3), P.mix(g, NEEDLE_DARK, .5), g], 0)
    return m, dict(ao=False)


def spike(m, a, b, r, col, tip=None, n=3, em=0.0):
    """A thin pointed stem: n triangles, closed enough to be seen from every side."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    u = np.cross(d, [0.0, 0, 1]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    q = m.add_v([a + (u * math.cos(6.283 * i / n) + w * math.sin(6.283 * i / n)) * r for i in range(n)])
    t = m.add_v([b])
    tip = col if tip is None else tip
    for i in range(n):
        m.add_f([q + i, q + (i + 1) % n, t], [col, col, tip], 0, em)


def gem(m, a, b, r, col, tip=None, n=3, at=.45, em=0.0, start=True):
    """Two-ended crystal or bud from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    u = np.cross(d, [0.0, 0, 1]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    c = a + (b - a) * at
    q = m.add_v([c + (u * math.cos(6.283 * i / n) + w * math.sin(6.283 * i / n)) * r for i in range(n)])
    s, t = m.add_v([a]), m.add_v([b])
    tip = col if tip is None else tip
    for i in range(n):
        j = (i + 1) % n
        m.add_f([q + i, q + j, t], [col, col, tip], 0, em)
        if start:
            m.add_f([q + j, q + i, s], col, 0, em)


def mound(m, c, rx, rz, h, n, rnd, col=P.SNOW, low=None, top=.55):
    """A soft low heap: ring, smaller ring, crown."""
    low = P.mix(col, P.SNOW_DEEP, .3) if low is None else low
    c = np.asarray(c, float)
    j = [rnd.uniform(.86, 1.14) for _ in range(n)]
    sg = m.sg()
    a = m.add_v([c + [math.cos(6.283 * i / n) * rx * j[i], -.05, -math.sin(6.283 * i / n) * rz * j[i]] for i in range(n)])
    b = m.add_v([c + [math.cos(6.283 * i / n) * rx * top * j[i - 1], h * .78, -math.sin(6.283 * i / n) * rz * top * j[i - 1]] for i in range(n)])
    t = m.add_v([c + [rnd.uniform(-.1, .1) * rx, h, 0]])
    for i in range(n):
        k = (i + 1) % n
        m.add_f([a + i, a + k, b + k, b + i], [low, low, col, col], sg)
        m.add_f([b + i, b + k, t], col, sg)


def pad(m, c, rx, rz, h, rnd, n=7, white=.7):
    """A flat cloud of pine needles: ragged hem, domed back, snow lying on it."""
    c = np.asarray(c, float)
    j = [rnd.uniform(.82, 1.16) for _ in range(n)]
    pt = lambda i, k, y, o=0.0: c + [math.cos(6.283 * (i + o) / n) * rx * k * j[i % n], y, math.sin(6.283 * (i + o) / n) * rz * k * j[i % n]]
    e = m.add_v([pt(i, .92, .02) for i in range(n)])
    t = m.add_v([pt(i, 1.10, -.16 * h - .08, .5) for i in range(n)])
    s = m.add_v([pt(i, .66, h * .66) for i in range(n)])
    u, k = m.add_v([c + [0, -.12 * h, 0]]), m.add_v([c + [rnd.uniform(-.1, .1), h, 0]])
    sg = m.sg()
    for i in range(n):
        q = (i + 1) % n
        g = P.mix(BOUGH, BOUGH_LIGHT, rnd.random())
        m.add_f([e + q, e + i, s + i, s + q], P.SNOW if rnd.random() < white * .55 else g, 0)
        m.add_f([s + q, s + i, k], P.SNOW if rnd.random() < white + .25 else g, sg)
        m.add_f([e + i, e + q, t + i], P.mix(BOUGH, BOUGH_DARK, rnd.random() * .5), 0)
        m.add_f([u, e + i, t + i], BOUGH_DARK, 0)
        m.add_f([u, t + i, e + q], BOUGH_DARK, 0)


PINE = [(0, -.3, 0), (.50, .70, .05), (1.45, 1.45, .15), (1.55, 2.60, .10), (2.10, 3.65, -.05), (3.25, 4.45, -.1)]
PADS = [((4.05, 4.85, -.2), 1.45, 1.20, 1.0), ((2.45, 4.75, .45), 1.55, 1.30, 1.15), ((.70, 3.85, -.75), 1.30, 1.10, .90), ((-1.45, 2.75, .35), 1.45, 1.15, .95)]


def pine(seed=61):
    """Wind-bent ridge pine: the trunk leans and doubles back, needles sit in flat clouds."""
    rnd = random.Random(seed)
    m = Mesh()
    m.tube(PINE, [.40, .30, .25, .20, .14, .07], [BARK_DARK, BARK, BARK, BARK, BARK, BARK], 6, cap0=False, cap1=False, smooth=False)
    for a, b, e, r in ((3, (.35, 2.55, .45), PADS[3][0], .14), (3, (1.05, 3.4, -.45), PADS[2][0], .11), (4, (2.2, 4.3, .2), PADS[1][0], .08), (2, (.9, 1.5, .9), (1.5, 1.7, 1.5), .06), (4, (2.8, 3.8, -.6), (3.5, 3.9, -1.0), .05)):
        m.tube([PINE[a], b, e], [r, r * .75, r * .35], [BARK, BARK, BARK_DARK], 4, cap0=False, cap1=False, smooth=False)
    for c, rx, rz, h in PADS:
        pad(m, c, rx, rz, h, rnd)
    for a, w in ((1, .20), (2, .15)):   # snow on the leaning trunk
        p, q = np.array(PINE[a]), np.array(PINE[a + 1])
        m.box((p + q) / 2 + [-.10, .22, 0], (w * 1.7, .10, .7), P.SNOW, rot("z", 50 if a == 1 else 72), (.6, .8))
    n = len(m.v)
    mound(m, (.1, 0, 0), 1.0, .8, .26, 7, rnd)
    m.heaps = [np.array(m.v[n:])]
    return m, dict(dist=1.0, strength=.5, floor=.4)


def pine_lod():
    m = Mesh()
    m.tube([PINE[0], PINE[2], PINE[4], PINE[5]], [.36, .24, .14, .06], BARK_DARK, 3, cap0=False, cap1=False, smooth=False)
    m.tube([PINE[3], PADS[3][0]], [.11, .05], BARK_DARK, 3, cap0=False, cap1=False, smooth=False)
    for c, rx, rz, h in PADS:
        n = 5
        c = np.array(c)
        e = m.add_v([c + [math.cos(6.283 * i / n) * rx, -.05, math.sin(6.283 * i / n) * rz] for i in range(n)])
        k, u = m.add_v([c + [0, h, 0]]), m.add_v([c + [0, -.3, 0]])
        for i in range(n):
            m.add_f([e + (i + 1) % n, e + i, k], P.SNOW if i % 3 == 0 else NEEDLE_LIGHT, 0)
            m.add_f([e + i, e + (i + 1) % n, u], NEEDLE_DARK, 0)
    return m, dict(ao=False)


SNAGS = [(1.9, 2.6, .9, .35), (2.9, .2, 1.3, .25), (3.7, 3.5, .9, .30), (4.3, .9, 1.25, .45), (5.1, 5.2, .7, .35)]


def dead_trunk(H=6.6, seed=71):
    """Dead standing trunk: silvered wood, split top, broken arms with snow on them."""
    rnd = random.Random(seed)
    m = Mesh()
    n = 7
    prof = [(-.3, .62), (.35, .46), (1.2, .36), (3.4, .30), (H * .86, .22)]
    rs = []
    for y, r in prof:
        rs.append(np.array([[math.cos(6.283 * i / n) * r * (1 + (.22 if y < .5 else .08) * math.sin(i * 2.6 + 1)) + .03 * y, y, -math.sin(6.283 * i / n) * r * (1 + (.22 if y < .5 else .08) * math.sin(i * 2.6 + 1))] for i in range(n)]))
    for a in range(len(rs) - 1):
        for i in range(n):
            k = (i + 1) % n
            q = m.add_v([rs[a][i], rs[a][k], rs[a + 1][k], rs[a + 1][i]])
            m.add_f([q, q + 1, q + 2, q + 3], P.mix(DEADWOOD, BARK_DARK, (.15, .5, .3, .05, .6, .2, .4)[i]), 0)
    # splintered top: uneven teeth round a hollow
    top = rs[-1]
    c = top.mean(0)
    for i in range(n):
        k = (i + 1) % n
        h = (.9, .25, .5, .15, .65, .3, .1)[i]
        q = m.add_v([top[i], top[k], (top[i] + top[k]) / 2 * .8 + c * .2 + [0, h, 0], c - [0, .2, 0]])
        m.add_f([q, q + 1, q + 2], P.mix(DEADWOOD, P.WOOD_PALE, .4), 0)
        m.add_f([q + 1, q, q + 3][::-1] if False else [q + 1, q + 3, q + 2], BARK_DARK, 0)
        m.add_f([q + 3, q, q + 2], BARK_DARK, 0)
    for y, a, L, up in SNAGS:
        d = np.array([math.cos(a), 0, math.sin(a)])
        p = np.array([.03 * y, y, 0]) + d * .24
        k = p + d * L * .55 + [0, L * up * .3, 0]
        e = k + d * L * .5 + np.array([rnd.uniform(-.2, .2), L * up, rnd.uniform(-.2, .2)])
        m.tube([p, k, e], [.10, .065, .012], [DEADWOOD, DEADWOOD, BARK_DARK], 4, cap0=False, cap1=False, smooth=False)
        w = np.array([-d[2], 0, d[0]]) * .075
        q = m.add_v([p + w + [0, .06, 0], p - w + [0, .06, 0], k - w * .7 + [0, .04, 0], k + w * .7 + [0, .04, 0], (p + k) / 2 + [0, .15, 0]])
        for i in range(4):
            m.add_f([q + (i + 1) % 4, q + i, q + 4], P.SNOW, 0)
    # a splinter of the old bark still standing beside it, and drifted snow
    spike(m, (.62, -.2, .18), (.80, 1.5, .24), .17, P.mix(DEADWOOD, BARK_DARK, .3), DEADWOOD, 4)
    m.solid = [np.array([(.62 + a, -.2, .18 + b) for a, b in ((.15, 0), (0, .15), (-.15, 0), (0, -.15))] + [(.80, 1.5, .24)])]
    n = len(m.v)
    mound(m, (-.1, 0, .1), 1.15, .95, .34, 7, rnd)
    m.heaps = [np.array(m.v[n:])]          # solid and heaps: see roadside.stones
    return m, dict(dist=.8, strength=.5, floor=.4)


def dead_trunk_lod(H=6.6):
    m = Mesh()
    m.loft([ring((0, -.3, 0), .52, .52, 4), ring((.1, H * .5, 0), .30, .30, 4), ring((.2, H * .98, 0), .14, .14, 4)], [BARK_DARK, DEADWOOD, DEADWOOD], cap0=False, smooth=False)
    for y, a, L, up in SNAGS:
        spike(m, (.03 * y, y, 0), (math.cos(a) * L * 1.2, y + L * up * 1.2, math.sin(a) * L * 1.2), .08, DEADWOOD)
    return m, dict(ao=False)


def sapling():
    return fir(H=2.3, R=.92, seed=44, tiers=4, per=4, snow=.75, wood=.07)


def rushes(seed=81):
    """Cattails at the water's edge."""
    rnd = random.Random(seed)
    m = Mesh()
    for i in range(12):
        a = i * 2.4
        r = .05 + .20 * rnd.random()
        h = rnd.uniform(.5, 1.05)
        b = np.array([math.cos(a) * r, -.06, math.sin(a) * r])
        spike(m, b, b + [math.cos(a) * h * .30, h, math.sin(a) * h * .30], .022, P.mix(P.GRASS, P.WOOD, .35), P.GRASS_LIGHT)
    for i in range(5):
        a = i * 2.4 + .8
        r = .04 + .14 * rnd.random()
        h = rnd.uniform(1.0, 1.55)
        b = np.array([math.cos(a) * r, -.06, math.sin(a) * r])
        t = b + np.array([math.cos(a) * h * .11, h, math.sin(a) * h * .11])
        spike(m, b, t + [0, .12, 0], .013, P.mix(P.GRASS, P.WOOD, .5), P.GRASS)
        d = (t - b) / np.linalg.norm(t - b)
        m.tube([t - d * .26, t - d * .02], [.034, .030], P.lin("#6B4231"), 4, smooth=False)
    mound(m, (0, 0, 0), .42, .36, .07, 6, rnd)
    return m, dict(dist=.3, strength=.4)


def lingonberry(seed=33):
    """Three bare forked twigs hung with red berries out of a low mat of dark leaves."""
    rnd = random.Random(seed)
    m = Mesh()
    for k, (x, z, h) in enumerate(((0, 0, .95), (.22, .10, .66), (-.16, .18, .50))):
        c = np.array([x, 0.0, z])
        a = k * 2.2 + .5
        top = c + np.array([math.cos(a) * .22 * h, h, math.sin(a) * .22 * h])
        spike(m, c - np.array([0, .15, 0]), top, .017, P.mix(P.WOOD_DARK, P.TWIG, .4), P.TWIG)
        tips = [(top, .036)]
        for i in range(4 if k == 0 else 3):
            p = c + (top - c) * (.36 + .17 * i)
            t = a + i * 2.4 + rnd.uniform(-.3, .3)
            L = h * rnd.uniform(.26, .42)
            e = p + np.array([math.cos(t) * L, L * rnd.uniform(.5, .9), math.sin(t) * L])
            spike(m, p, e, .010, P.TWIG)
            tips += [(e, .036), (p + (e - p) * .55 + [.02, .02, 0], .030)]
        for p, r in tips:
            gem(m, p + [0, r, 0], p - [0, r * 1.1, 0], r, BERRY, P.mix(BERRY, P.EMBER_LIGHT, .5), 3, .5)
    for i in range(6):
        t = i * 1.05
        d, w = np.array([math.cos(t), .30, math.sin(t)]) * .26, np.array([-math.sin(t), 0, math.cos(t)]) * .06
        q = m.add_v([[0, .0, .06], d * .5 + w, d, d * .5 - w])
        m.add_f([q + 3, q + 2, q + 1, q], P.mix(LEAF, P.lin("#8A5A3E"), rnd.random()), 0)
    return m, dict(ao=False)


def heather(seed=91):
    """Frozen heather: plum spikes standing out of a snow cushion."""
    rnd = random.Random(seed)
    m = Mesh()
    for i in range(19):
        a = i * 2.4
        r = .05 + .33 * math.sqrt(i / 19)
        h = rnd.uniform(.26, .48) * (1.15 - r)
        b = np.array([math.cos(a) * r, -.02, math.sin(a) * r])
        e = b + np.array([math.cos(a) * r * .55, h, math.sin(a) * r * .55])
        c = P.mix(HEATHER, HEATHER_LIGHT, rnd.random())
        gem(m, b, e, .030, P.mix(c, P.WOOD_DARK, .25), P.mix(c, P.SNOW, .35), 3, .42)
    mound(m, (.12, 0, .06), .36, .30, .16, 6, rnd)
    return m, dict(dist=.25, strength=.35)


def fallen_branch(seed=101):
    rnd = random.Random(seed)
    m = Mesh()
    main = [(-1.35, .05, .1), (-.55, .15, 0), (.25, .24, .05), (.95, .20, -.12), (1.55, .34, -.05)]
    m.tube(main, [.13, .115, .085, .05, .012], [BARK_DARK, BARK, BARK, BARK, DEADWOOD], 5, cap1=False, smooth=False)
    for a, e, r in ((1, (-.05, .52, .55), .055), (2, (.75, .72, .30), .05), (2, (.80, .10, -.75), .045), (3, (1.35, .62, -.45), .032), (1, (-.35, .10, -.55), .04)):
        p, e = np.array(main[a]), np.array(e)
        m.tube([p, (p + e) / 2 + [0, .05, 0], e], [r, r * .7, .008], [BARK, BARK, DEADWOOD], 3, cap0=False, cap1=False, smooth=False)
    for i in range(3):
        p, q = np.array(main[i]), np.array(main[i + 1])
        d = (q - p) / np.linalg.norm(q - p)
        w = np.array([-d[2], 0, d[0]]) * (.10 - .02 * i)
        k = m.add_v([p + w + [0, .09, 0], p - w + [0, .09, 0], q - w + [0, .06, 0], q + w + [0, .06, 0], (p + q) / 2 + [0, .19, 0]])
        for j in range(4):
            m.add_f([k + (j + 1) % 4, k + j, k + 4], P.SNOW, 0)
    mound(m, (-.9, 0, .05), .62, .36, .13, 6, rnd)
    return m, dict(dist=.4, strength=.45, ground=0.0)


def frosted_moss(seed=111):
    """Moss cushions over small stones, frost on their crowns."""
    rnd = random.Random(seed)
    m = Mesh()
    mound(m, (-.22, 0, .05), .42, .34, .26, 7, rnd, P.mix(MOSS_PALE, P.SNOW, .35), MOSS)
    mound(m, (.28, 0, -.12), .50, .40, .38, 7, rnd, P.mix(MOSS_PALE, P.SNOW, .6), P.mix(MOSS, P.TEAL_DARK, .3))
    for x, z, r in ((.72, .16, .17), (.10, .38, .12), (-.62, -.12, .13)):
        gem(m, (x, -.08, z), (x + .02, r * 1.0, z), r, P.STONE_DARK, P.STONE_COOL, 5, .55, start=False)
    return m, dict(dist=.4, strength=.45, ground=0.0)


def icy_reeds(seed=121):
    """Reeds sheathed in ice, each with a frozen flag at the bend."""
    rnd = random.Random(seed)
    m = Mesh()
    for i in range(8):
        a = i * 2.4
        r = .06 + .26 * rnd.random()
        h = rnd.uniform(.55, 1.15)
        b = np.array([math.cos(a) * r, -.05, math.sin(a) * r])
        k = b + np.array([.05, h, .02])
        spike(m, b, k + [.03, .03, 0], .013, P.WOOD, P.WOOD_PALE)
        e = k + np.array([.17, -.12, .03]) * rnd.uniform(.7, 1.2)
        gem(m, k + [-.03, .05, 0], e + [.02, -.10, 0], .045, ICE, P.SNOW, 3, .4, em=.12)
        if i % 2:
            gem(m, b + [.01, .02, 0], b + [.03, h * .5, .01], .030, ICE, None, 3, .3, em=.12, start=False)
    mound(m, (0, 0, 0), .55, .45, .06, 7, rnd, P.mix(ICE, P.SNOW, .45), ICE)
    return m, dict(ao=False)


def willow(seed=131, snow=3):
    """Arctic willow: rust-brown stems that fork and fork again, pillows of snow caught in it."""
    rnd = random.Random(seed)
    m = Mesh()
    fork = []
    for i in range(6):
        a = i * 2.4 + rnd.uniform(-.25, .25)
        o = (.18, .42, .62)[i % 3] * rnd.uniform(.85, 1.15)
        L = rnd.uniform(.85, 1.15) * (1.12 - .35 * o)
        d = np.array([math.cos(a), 0, math.sin(a)])
        b = d * .08 - [0, .05, 0]
        k = b + (d * o * .75 + [0, .40, 0]) * L
        m.tube([b, k], [.030, .022], [BARK_DARK, TWIG_RED], 3, cap0=False, cap1=False, smooth=False)
        for s, w in ((-1, .9), (1, .65)):
            t = a + s * rnd.uniform(.45, .95)
            q = k + np.array([math.cos(t) * .24, .24 + .10 * w, math.sin(t) * .24]) * L
            m.tube([k, q], [.018, .013], [TWIG_RED, TWIG_RED], 3, cap0=False, cap1=False, smooth=False)
            for z in (-.7, .6):
                e = q + np.array([math.cos(t + z) * .15, rnd.uniform(.20, .36), math.sin(t + z) * .15]) * L
                spike(m, q, e, .012, TWIG_RED, P.mix(TWIG_RED, P.SNOW, .3))
        fork.append(k)
    for i in range(snow):
        mound(m, fork[(1, 4, 5)[i]] * [1.1, 1, 1.1] + [0, .16, 0], .30, .26, .17, 5, rnd)
    mound(m, (0, 0, 0), .55, .48, .12, 7, rnd)
    return m, dict(dist=.35, strength=.4)


def dwarf_birch(seed=207):
    """Dwarf birch: low wiry stems that spread from one root, small golden leaves still on the twigs, a few of them rust."""
    rnd = random.Random(seed)
    m = Mesh()
    gold = [P.lin(c) for c in ("#E0A030", "#D08C28", "#C87820", "#B25F2A")]
    bark = P.lin("#5A4044")

    def leaf(p, d, s):
        d = np.asarray(d, float) / np.linalg.norm(d)
        w = np.cross(d, [rnd.uniform(-.4, .4), 1, rnd.uniform(-.4, .4)])
        w /= np.linalg.norm(w)
        q = m.add_v([p, p + d * s * .38 + w * s * .30, p + d * s * 1.1, p + d * s * .38 - w * s * .30])
        m.add_f([q, q + 1, q + 2, q + 3], gold[min(int(rnd.random() ** 1.6 * 4), 3)], 0)
    for i in range(8):
        a = i * 2.4 + rnd.uniform(-.3, .3)
        o = (.30, .62, .85)[i % 3] * rnd.uniform(.85, 1.15)
        L = rnd.uniform(.70, 1.0) * (1.15 - .35 * o)
        d = np.array([math.cos(a), 0, math.sin(a)])
        b = d * .06 - [0, .08, 0]
        k = b + (d * o * .62 + [0, .52, 0]) * L
        spike(m, b, k + (k - b) * .10, .019, bark)
        for s in (-.75, .1, .8):
            t = np.array([math.cos(a + s) * .30, rnd.uniform(.16, .34), math.sin(a + s) * .30]) * L
            p = b + (k - b) * rnd.uniform(.70, 1.0)
            spike(m, p, p + t, .009, bark, TWIG_RED)
            for u in (.35, .62, .84, 1.04):
                leaf(p + t * u, t / np.linalg.norm(t) + [rnd.uniform(-.7, .7), rnd.uniform(-.5, .3), rnd.uniform(-.7, .7)], rnd.uniform(.11, .16))
    return m, dict(ao=False)


def grass():
    """A knee-high clump: eighteen fine blades and two taller stalks with a seed head. 24 triangles, seen from both sides."""
    rnd = random.Random(5)
    m = Mesh()
    lo = P.mix(P.GRASS, P.WOOD, .45)
    for i in range(20):
        stalk = i % 9 == 4
        a = i * 2.399
        r = .02 + .19 * (i / 19) ** .8
        h = rnd.uniform(.72, .90) if stalk else rnd.uniform(.34, .68) * (1.1 - .25 * i / 19)
        d = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-d[2], 0, d[0]]) * (.007 if stalk else rnd.uniform(.015, .021))
        b, lean = d * r, rnd.uniform(.10, .30) + .16 * i / 19
        c, hi = P.mix(P.GRASS, P.GRASS_LIGHT, rnd.uniform(.0, .5)), P.mix(P.GRASS_LIGHT, P.GRASS, rnd.uniform(0, .45))
        t = b + d * lean * .8 + [0, h, 0]
        q = m.add_v([b - s - [0, .16, 0], b + s - [0, .16, 0], t])
        m.add_f([q, q + 1, q + 2], [lo, lo, hi], m.sg())
        if stalk:
            u = d * .10 + [0, .13, 0]
            w = s * 3.4
            q = m.add_v([t - u * .55, t + w, t + u, t - w])
            m.add_f([q, q + 1, q + 2, q + 3], [c, hi, hi, hi], m.sg())
    return m, dict(ao=False)


def tuft_lod(col, r, h, white=.5):
    """Two crossed slivers and nothing more: a dark fleck on the snow from 60 m. Lets the loader switch low plants off with distance."""
    m = Mesh()
    c = P.mix(col, P.SNOW, white)
    for a in (.4, 1.9):
        d = np.array([math.cos(a) * r, 0, math.sin(a) * r])
        q = m.add_v([-d * .8 - [0, .06, 0], d * .8 - [0, .06, 0], d * .2 + [0, h, 0]])
        m.add_f([q, q + 1, q + 2], c, 0)
        m.add_f([q + 1, q, q + 2], c, 0)
    return m, dict(ao=False)
