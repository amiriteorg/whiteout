"""Heads, second generation: every face is its own sculpt. A face is a grid of rows (chin to crown) and columns (midline to the back of the skull) whose
profile, widths and features come from one table per person; eyes, lashes and brows are cut plates that follow it. All in head heights: chin 0, crown 1.

Hair is laid in locks along the skull: a path is given in degrees round the head and up it, so a lock hugs the bone and only its end stands free."""
import math
import numpy as np
from mathutils import Vector
from . import xf
from .sculpt import Sculpt, Cast, dk, lt, mix, lin, rnd, nw, wmix, oval

HEAD = {"head": 1.0}

# what may differ from one face to the next; FACE is nobody
FACE = dict(
    cheek=.340, temple=.330, jaw=.285, jawy=.20, chin=.088, chinz=0.0, mouthw=.155, bone=.262, boney=.385, fore=.262, back=.450,
    ridge=0.0, socket=.020, flat=1.8,                                                    # brow ridge, depth of the eye sockets, how flat the face is across
    ex=.150, ey=.475, ew=.180, eh=.105, etilt=.10, lid=.0, iris=1.0, look=0.0,           # eyes: place, size, outer corner up, how far the lid hangs
    lash=1.0, flick=1.0, bag=0.0,
    by=.585, bl=.215, bt=.044, btilt=.0, barch=.012, bx=.052, bend=.40,                  # brows: height, length, thickness, inner end down, arch, gap, outer thickness
    ntop=.500, ny=.325, nl=.105, nw=.058, nb=.026, nup=.0, bump=0.0,                     # nose: root, tip height, how far out, width, bridge, turned up, hook
    my=.180, mw=.082, mup=.0, lip=.35, liph=.026,                                        # mouth
    blush=.45, nose_blush=.55, freckles=0, ear=.58, earup=8, earback=.42, earh=1.0, hollow=.0, age=0.0)

ROWS = (0.0, .062, .128, .185, .262, .330, .400, .475, .545, .625, .735, .850, .940, .985)


def _face(h, F, skin, blush):
    """The skull and the face in one skin; returns nothing, adds to h."""
    f = F
    Y = np.array(ROWS)
    ip = lambda pts: np.interp(Y, [p[0] for p in pts], [p[1] for p in pts])
    zm = ip([(0, .312 + f["chinz"]), (.062, .356 + f["chinz"]), (.128, .350 + .6 * f["chinz"]), (.185, .374), (.262, .366), (.33, .364), (.40, .360), (.475, .352), (.545, .366 + f["ridge"] * .6), (.625, .384), (.735, .378), (.85, .315), (.94, .195), (.985, .07)])
    xc = ip([(0, f["chin"]), (.062, f["chin"] * 1.18), (.128, (f["chin"] * 1.18 + f["mouthw"]) / 2), (.185, f["mouthw"]), (.262, f["mouthw"] * .45 + f["bone"] * .55), (f["boney"], f["bone"]), (.475, f["bone"] * .985), (.545, f["fore"] * 1.03), (.625, f["fore"]), (.735, f["fore"] * .95), (.85, f["fore"] * .78), (.94, f["fore"] * .48), (.985, f["fore"] * .20)])
    zc = ip([(0, .240 + f["chinz"]), (.062, .290 + f["chinz"]), (.128, .296 + .5 * f["chinz"]), (.185, .308), (.262, .305 - f["hollow"]), (f["boney"], .308), (.475, .278), (.545, .300 + f["ridge"]), (.625, .300), (.735, .285), (.85, .225), (.94, .130), (.985, .03)])
    xs = ip([(0, f["jaw"]), (.262, f["jaw"] * .4 + f["cheek"] * .6), (.40, f["cheek"]), (.545, f["temple"] * 1.01), (.735, f["temple"] * .985), (.85, f["temple"] * .84), (.94, f["temple"] * .55), (.985, f["temple"] * .24)])
    zb = ip([(0, -.18), (.12, -.25), (.262, -.36), (.40, -f["back"] * .93), (.60, -f["back"]), (.735, -f["back"] * .98), (.85, -f["back"] * .83), (.94, -f["back"] * .55), (.985, -f["back"] * .30)])
    # the lower edge climbs from the chin to the corner of the jaw and on to the nape
    jy = [0, 0, .006, .028, .46 * f["jawy"], f["jawy"], f["jawy"] + .060, f["jawy"] + .080, f["jawy"] + .080]
    top = .52
    n = len(ROWS)
    g = np.zeros((n, 9, 3))
    for i, y in enumerate(ROWS):
        e = [0, .30, .64, 1.0]
        for c, q in enumerate(e):
            x = xc[i] * q
            g[i, c] = [x, 0, zm[i] - (zm[i] - zc[i]) * q ** f["flat"]]
        g[i, 4] = [xc[i] * .28 + xs[i] * .72, 0, zc[i] * .50 + .055]
        g[i, 5] = [xs[i], 0, .010]
        g[i, 6] = [xs[i] * (1.0 if y > .3 else .94), 0, zb[i] * .42]
        g[i, 7] = [xs[i] * .66, 0, zb[i] * .86]
        g[i, 8] = [0, 0, zb[i]]
        for c in range(9):
            g[i, c, 1] = jy[c] + y * (top - jy[c]) / top if y < top else y
    # eye sockets: the brow stands over them, the inner corner lies deepest
    r = {y: k for k, y in enumerate(ROWS)}
    for y, k in ((.400, .55), (.475, 1.0), (.545, .35)):
        g[r[y], 1, 2] -= f["socket"] * k * 1.05
        g[r[y], 2, 2] -= f["socket"] * k * .80
    g[r[.185], 1, 2] -= .004
    if f.get("simple"):
        return _skin(h, f, g, skin, blush)
    half = g
    L, Rr = {}, {}
    sm1, sm2, sm3 = h.sg(), h.sg(), h.sg()
    ids = np.zeros((2, n, 9), int)
    for i in range(n):
        for c in range(9):
            ids[0, i, c] = h.add_v([half[i, c]], HEAD)
            ids[1, i, c] = ids[0, i, c] if c in (0, 8) else h.add_v([half[i, c] * [-1, 1, 1]], HEAD)
    warm = lambda t: mix(skin, blush, t)

    def tone(i, c):
        """Painted planes: the front lit, the side a step down, the hollow under the cheekbone and the jaw warmer."""
        y = (ROWS[i] + ROWS[i + 1]) / 2
        if f.get("simple"):
            return skin if c <= 2 else warm(.08) * (.97 if c == 3 else .94)
        if c <= 2:
            if y < .03:
                return warm(.10) * .95
            return skin * (1.03 if y > .55 else 1.0)
        if c == 3:
            return warm(.18) * (.90 if y < f["boney"] - .02 else .95)
        return warm(.16) * (.86 if y < .3 else .90)
    for s in (0, 1):
        for i in range(n - 1):
            for c in range(8):
                q = [ids[s, i, c], ids[s, i, c + 1], ids[s, i + 1, c + 1], ids[s, i + 1, c]]
                k = sm1 if c <= 2 else (sm2 if c == 3 else sm3)
                h.add_f(q if s == 0 else q[::-1], tone(i, c), k)
    # crown and the underside of the jaw
    cr = h.add_v([[0, 1.0, -.06]], HEAD)
    un = h.add_v([[0, .10, .06]], HEAD)
    for s in (0, 1):
        for c in range(8):
            q = [ids[s, n - 1, c], ids[s, n - 1, c + 1], cr]
            h.add_f(q if s == 0 else q[::-1], skin, sm3)
            q = [ids[s, 0, c + 1], ids[s, 0, c], un]
            h.add_f(q if s == 0 else q[::-1], warm(.25) * .74)


def flush(F, skin, blush):
    """The colour of the skin at a place: one even tone, a step warmer and deeper where the face turns away, blood in the cheeks and the tip of the nose."""
    cx, cy = F["ex"] + .040, F["boney"] - .050

    def f(p):
        x, y, z = abs(p[0]), p[1], p[2]
        c = F["blush"] * math.exp(-((x - cx) / .085) ** 2 - ((y - cy) / .062) ** 2) if z > .12 else 0.0
        q = F["nose_blush"] * math.exp(-(x / .060) ** 2 - ((y - F["ny"] + .008) / .052) ** 2) if z > .2 else 0.0
        t = float(xf.sm(.33, .02, z)) * float(xf.sm(.20, .34, x)) + .8 * float(xf.sm(.10, -.01, y)) * float(xf.sm(.34, .22, z))
        return mix(skin, blush, min(.8, c + q + .10 * t)) * (1 - .07 * t)
    return f


def _skin(h, F, g, skin, blush):
    """The same face as one soft form: twice as many planes in front, so none of them stands out, and colour that runs from corner to corner."""
    Y = np.arange(len(ROWS), dtype=float)
    g = g.copy()
    for _ in range(3):          # no ledge at the mouth nor under the cheekbone: the lower face is one swell
        q = g.copy()
        for i in range(2, 7):
            g[i, 1:5, 0] = .5 * q[i, 1:5, 0] + .25 * (q[i - 1, 1:5, 0] + q[i + 1, 1:5, 0])
            g[i, 0:5, 2] = .5 * q[i, 0:5, 2] + .25 * (q[i - 1, 0:5, 2] + q[i + 1, 0:5, 2])
    vi = sorted(set(Y) | {i + .5 for i, y in enumerate(ROWS[:-1]) if .05 < y < .60})
    ui = [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8]
    a = np.stack([np.stack([xf.pchip(Y, g[:, c, k], np.array(vi)) for k in range(3)], -1) for c in range(9)], 1)
    U = np.arange(-8, 9, dtype=float)
    m = np.concatenate([a[:, :0:-1] * [-1, 1, 1], a], 1)
    b = np.stack([np.stack([xf.pchip(U, m[i, :, k], np.array(ui, float)) for k in range(3)], -1) for i in range(len(vi))])
    n, C = len(vi), len(ui)
    tone = flush(F, skin, blush)
    sg = h.sg()
    ids = np.zeros((2, n, C), int)
    for i in range(n):
        for c in range(C):
            ids[0, i, c] = h.add_v([b[i, c]], HEAD)
            ids[1, i, c] = ids[0, i, c] if c in (0, C - 1) else h.add_v([b[i, c] * [-1, 1, 1]], HEAD)
    cr, un = h.add_v([[0, 1.0, -.06]], HEAD), h.add_v([[0, .10, .06]], HEAD)

    def face(q, s, k=1.0):
        q = q if s == 0 else q[::-1]
        h.add_f(q, [tone(h.v[i]) * k for i in q], sg)
    for s in (0, 1):
        for c in range(C - 1):
            for i in range(n - 1):
                face([ids[s, i, c], ids[s, i, c + 1], ids[s, i + 1, c + 1], ids[s, i + 1, c]], s)
            face([ids[s, n - 1, c], ids[s, n - 1, c + 1], cr], s)
            q = [ids[s, 0, c + 1], ids[s, 0, c], un]
            h.add_f(q if s == 0 else q[::-1], mix(skin, blush, .20) * .80)


def _clip(poly, clip):
    """The part of poly inside the convex polygon clip, both counter-clockwise."""
    out = [np.array(p, float) for p in poly]
    m = len(clip)
    for i in range(m):
        a, b = np.array(clip[i], float), np.array(clip[(i + 1) % m], float)
        ins = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j - 1], src[j]
            if ins(p) != ins(q):
                d = q - p
                t = ((b[0] - a[0]) * (a[1] - p[1]) - (b[1] - a[1]) * (a[0] - p[0])) / ((b[0] - a[0]) * d[1] - (b[1] - a[1]) * d[0])
                out.append(p + d * t)
            if ins(q):
                out.append(q)
        if not out:
            return []
    return out


PLATE = .001          # "emission" of a painted mark: it takes no facet noise and throws no baked shade


class Plates:
    """Cut plates on a face, laid on from the front."""

    def __init__(self, h, F):
        self.h, self.c, self.F = h, Cast(h), F

    def z(self, x, y):
        return self.c.front(x, y)[0][2]

    def level(self, poly, s=1):
        """A plane that lies over the face everywhere inside poly: what is painted on one of these never sinks into the next facet."""
        p = np.array([(x * s, y) for x, y in poly])
        p = np.concatenate([p, p * .5 + p.mean(0) * .5, [p.mean(0)]])
        z = np.array([self.z(x, y) for x, y in p])
        A = np.c_[p, np.ones(len(p))]
        k = np.linalg.lstsq(A, z, rcond=None)[0]
        k[2] += max(0, (z - A @ k).max())
        return lambda x, y: k[0] * x + k[1] * y + k[2]

    def flat(self, poly, col, lift, s=1, em=PLATE, dome=0.0, on=None):
        """One polygon; it follows the face through a middle point, or lies on the plane `on`."""
        p = [(x * s, y) for x, y in poly]
        if s < 0:
            p = p[::-1]
        if on is not None:
            a = self.h.add_v([[x, y, on(x, y) + lift] for x, y in p], HEAD)
            self.h.add_f([a + i for i in range(len(p))], col, 0, em)
            return
        a = self.h.add_v([[x, y, self.z(x, y) + lift] for x, y in p], HEAD)
        n = len(p)
        if n <= 4:
            self.h.add_f([a + i for i in range(n)], col, 0, em)
            return
        m = np.mean(p, 0)
        zz = max(self.z(*m), np.mean([self.z(x, y) for x, y in p]))
        k = self.h.add_v([[m[0], m[1], zz + lift + dome]], HEAD)
        for i in range(n):
            self.h.add_f([a + i, a + (i + 1) % n, k], col, 0, em)

    def slab(self, lo, hi, col, lift, th, s=1, top=None, under=None):
        """A bar between a lower and an upper edge [(x, y)], with thickness, a lit upper side and a dark lower one. th: one value or one per point."""
        n = len(lo)
        th = [th] * n if np.isscalar(th) else th
        P = lambda q, e: [[x * s, y, self.z(x * s, y) + e[i]] for i, (x, y) in enumerate(q)]
        a, b = self.h.add_v(P(lo, [lift + t for t in th]), HEAD), self.h.add_v(P(hi, [lift + t * .8 for t in th]), HEAD)
        c, d = self.h.add_v(P(lo, [-.004] * n), HEAD), self.h.add_v(P(hi, [-.004] * n), HEAD)
        top, under = lt(col, .16) if top is None else top, dk(col, .25) if under is None else under
        for i in range(n - 1):
            for q, k in (((a + i, a + i + 1, b + i + 1, b + i), col), ((b + i, b + i + 1, d + i + 1, d + i), top), ((c + i, c + i + 1, a + i + 1, a + i), under)):
                self.h.add_f(q if s > 0 else q[::-1], k, 0, PLATE)
        for q in ((c, a, b, d), (a + n - 1, c + n - 1, d + n - 1, b + n - 1)):
            self.h.add_f(q if s > 0 else q[::-1], under, 0, PLATE)


def _eyes(P, F, skin, blush, brow, eye, lashc):
    f = F
    w, hh = f["ew"] / 2, f["eh"]
    for s in (1, -1):
        cx, cy = f["ex"], f["ey"]
        T = lambda u, v: (cx + u * w, cy + v * hh + u * f["etilt"] * w)
        up = [(-1.0, -.10), (-.62, .30), (-.05, .52), (.52, .43), (1.0, .06)]
        up = [(u, v - f["lid"] * (1 - abs(u) ** 3) * .5) for u, v in up]
        lo = [(.70, -.30), (.15, -.48), (-.48, -.42)]
        alm = [T(u, v) for u, v in lo[::-1]] + [T(u, v) for u, v in up[::-1]]              # counter-clockwise: along below to the outer corner, back above
        on = P.level(alm, s)
        P.flat(alm, lin("#C2B2A8"), .0015, s, on=on)
        # the iris fills the eye from lid to lid; dark, warmer towards the bottom
        r = hh * .53 * f["iris"]
        ix, iy = cx + f["look"] * s * w - .02 * w, cy + (.07 - .10 * f["lid"]) * hh
        ring = lambda k, dy=0, n=10: [(ix + r * k * math.cos(2 * math.pi * (j + .5) / n), iy + dy + r * k * 1.06 * math.sin(2 * math.pi * (j + .5) / n)) for j in range(n)]
        P.flat(_clip(ring(1.0), alm), dk(eye, .35), .0040, s, on=on)
        P.flat(_clip(ring(.80, -r * .10), alm), eye, .0065, s, on=on)
        P.flat(_clip(ring(.46), alm), dk(eye, .75), .0090, s, on=on)
        g = [(-.62, .10), (-.20, .04), (-.12, .42), (-.50, .50)] if s > 0 else [(.20, .04), (.62, .10), (.50, .50), (.12, .42)]         # one catch light, on the sun's side of both eyes
        gk = f.get("glint", 1.0)
        P.flat([(ix + a * r * gk, iy + b * r * gk) for a, b in g], lin("#E9E2DC"), .0115, s, .12, on=on)
        # upper lash: one heavy plane, thick over the outer half, drawn out past the corner
        L = f["lash"]
        a = [T(u, v) for u, v in up]
        tip = T(1.0 + .24 * f["flick"], .20 + .10 * f["flick"])
        lo_ = [(a[0][0] - (0 if f.get("simple") else .004), a[0][1] - (0 if f.get("simple") else .004))] + a[1:4] + [(a[4][0] + .002, a[4][1] - .006), (tip[0], tip[1] + .002)]
        th = [.002 if f.get("simple") else .010, .016, .021, .025, .027, .004]
        hi_ = [(x - (.004 if i == 0 else 0), y + t * L) for i, ((x, y), t) in enumerate(zip(lo_, th))]
        P.slab(lo_, hi_, lashc, .010, [.004, .010, .013, .013, .012, .003], s, top=mix(lashc, skin, .22), under=dk(lashc, .3))
        # the fold above it, and the edge of the lower lid
        fo = [(x + (.004 if i else -.002), y + .014 + .010 * math.sin(math.pi * (i + .6) / 5.6)) for i, (x, y) in enumerate(hi_[:5])]
        P.slab([(x, y) for x, y in fo], [(x, y + .007) for x, y in fo], mix(skin, blush, .75) * .74, .0035, .002, s)
        b = [T(u, v) for u, v in ((.94, -.10), (.66, -.36), (.12, -.54), (-.46, -.48))][::-1]
        P.slab([(x, y - .006) for x, y in b], b, mix(skin, blush, .7) * .82, .0045, .002, s)
        if f["bag"]:
            b = [T(u, v) for u, v in ((-.70, -.86), (-.10, -1.06), (.55, -.92))]
            P.slab([(x, y - .008) for x, y in b], b, mix(skin, blush, .6) * .82, .003, .002, s)
        # brow: a wedge, thick at the nose end
        x0, l, y0 = f["bx"], f["bl"], f["by"]
        lo_, hi_, tt = [], [], []
        for k, u in enumerate((0, .30, .66, 1.0)):
            t = f["bt"] * (1 - (1 - f["bend"]) * max(0, u - .25) / .75) * (.86 if k == 0 else 1)
            y = y0 + f["btilt"] * (u - .5) + f["barch"] * math.sin(math.pi * min(u * 1.25, 1)) - (.018 if u == 1 else 0)
            lo_.append((x0 + l * u + (.010 if k == 0 else 0), y))
            hi_.append((x0 + l * u - (.004 if k == 3 else 0), y + t))
            tt.append(.020 - .010 * u)
        P.slab(lo_, hi_, brow, .013 if f.get("simple") else .008, tt, s)


def _nose(h, P, F, skin, blush):
    f = F
    if f.get("simple"):
        return _nose3(h, P, F, skin, blush)
    zf = P.z
    t, y, l, wd, br = f["ntop"], f["ny"], f["nl"], f["nw"], f["nb"]
    ym = (t + y) / 2 + .01
    tipz = zf(0, y) + l
    root = zf(0, t)
    warm = lambda k: mix(skin, blush, k)
    pts = {}
    F_ = lambda q, c: h.add_f(q, c, 0, PLATE)
    for s in (1, -1):
        pts[s] = h.add_v([[s * br * .60, t + .02, root - .003], [s * br, ym, root + (tipz - root) * (.50 + f["bump"])], [s * br * 1.10, y + .012 + f["nup"], tipz], [s * br * .80, y - .030 + f["nup"] * .5, tipz - .022],
                          [s * wd, y - .008, zf(s * wd, y) + .028], [s * wd * .86, y - .050, zf(s * wd * .8, y - .05) + .002], [s * wd * 1.22, y + .030, zf(s * wd * 1.2, y + .03) - .003], [s * (br + .034), t - .035, zf(s * (br + .03), t - .035) - .003],
                          [s * wd * .55, y - .052, zf(s * wd * .5, y - .05) + .018]], HEAD)
    a, b = pts[1], pts[-1]
    F_([b, b + 1, a + 1, a][::-1], lt(skin, .05))
    F_([b + 1, b + 2, a + 2, a + 1][::-1], [warm(.10), warm(f["nose_blush"]), warm(f["nose_blush"]), warm(.10)])
    F_([b + 2, b + 3, a + 3, a + 2][::-1], warm(f["nose_blush"]))
    F_([b + 3, b + 8, a + 8, a + 3][::-1], warm(.8) * .72)
    nb = f["nose_blush"]
    for s, q in ((1, a), (-1, b)):
        for idx, c in (((0, 7, 1), warm(.10) * .98), ((1, 7, 6), warm(.14) * .97), ((1, 6, 4, 2), warm(nb * .7) * .95), ((2, 4, 3), warm(nb) * .93), ((3, 4, 5, 8), warm(.8) * .70), ((4, 6, 5), warm(.35) * .84)):
            i = [q + k for k in idx]
            F_(i[::-1] if s > 0 else i, c)


def _nose3(h, P, F, skin, blush):
    """The nose of the sheet: a lit bridge, one plane down each side, a small underside. Part of the face's own surface, so the light rolls over it."""
    f, zf = F, P.z
    t, y, l, wd, br = f["ntop"], f["ny"], f["nl"], f["nw"], f["nb"]
    root, tip = zf(0, t), zf(0, y) + l
    tone = flush(F, skin, blush)
    for s in (1, -1):
        q = [[0, t + .015, root - .004], [0, (t + y) / 2 + .02, root + (tip - root) * .50], [0, y + .010 + f["nup"], tip], [0, y - .030, tip - .024], [0, y - .050, zf(0, y - .05) - .003]]
        e = [[s * (br + .012), t + .010, zf(s * (br + .012), t) - .004], [s * br * .85, (t + y) / 2 + .015, root + (tip - root) * .42], [s * br, y + .006 + f["nup"], tip - .010], [s * wd * .55, y - .032, tip - .036]]
        c = [[s * (br + .034), (t + y) / 2 + .01, zf(s * (br + .03), (t + y) / 2) - .004], [s * wd * 1.25, y + .006, zf(s * wd * 1.25, y) - .004], [s * wd * .95, y - .046, zf(s * wd * .95, y - .046) - .004]]
        a = h.add_v(q + e + c, HEAD)
        F_ = lambda ix, k=1.0: h.add_f([a + i for i in (ix if s < 0 else ix[::-1])], [tone(h.v[a + i]) * k for i in (ix if s < 0 else ix[::-1])], 0, PLATE)
        F_((0, 5, 6, 1), 1.01)
        F_((1, 6, 7, 2), 1.01)
        F_((2, 7, 8, 3))
        F_((3, 8, 11, 4), .88)
        F_((5, 9, 6), 1.0)
        F_((6, 9, 10, 7), .98)
        F_((7, 10, 11, 8), .96)


def _mouth(P, F, skin, blush):
    f = F
    y, w, u = f["my"], f["mw"], f["mup"]
    dark = mix(blush, lin("#5A2C28"), .62)
    li = [(-w, y + u), (-w * .45, y + .003), (0, y - .002), (w * .45, y + .003), (w, y + u)]
    P.slab([(x, yy - (.004 if abs(x) == w else .007)) for x, yy in li], li, dark, .003, .001)
    if f["lip"] > 0:
        c = mix(skin, blush, f["lip"])
        lh = f["liph"]
        P.slab([(-w * .50, y - lh * .8), (0, y - lh), (w * .50, y - lh * .8)], [(-w * .72, y - .008), (0, y - .009), (w * .72, y - .008)], c * .95, .004, [.004, .009, .004], top=c * 1.04, under=mix(skin, blush, .5) * .72)
        P.slab([(-w * .66, y + .004), (0, y + .002), (w * .66, y + .004)], [(-w * .40, y + lh * .55), (0, y + lh * .42), (w * .40, y + lh * .55)], c * .88, .003, [.001, .005, .001])


def _ear(h, F, skin, blush, s):
    """A leaf with a rolled rim and a deep warm hollow that looks forward and out."""
    f = F
    L, k = f["ear"], f["earh"]
    u = math.radians(f["earup"])
    b = f["earback"]
    dr = xf.unit(np.array([s * math.cos(u) * math.sqrt(1 - b * b), math.sin(u), -b]))
    up = xf.unit(np.array([0, 1, 0]) - dr * dr[1])
    fr = np.cross(up, dr) * s
    fr = fr if fr[2] > 0 else -fr
    r = np.array([s * (f["cheek"] * .97), f.get("eary", .435), -.015])
    out = [(-.02, -.105), (.10, -.118), (.34, -.082), (.70, -.018), (1.0, .062), (.66, .088), (.34, .120), (.12, .118), (-.02, .075)]
    inn = [(.03, -.060), (.11, -.074), (.33, -.046), (.62, .006), (.80, .038), (.60, .056), (.33, .076), (.14, .072), (.04, .035)]
    pt = lambda q, d: [r + dr * (a * L if a > 0 else a) + up * c * k + fr * d_ for (a, c), d_ in zip(q, d)]
    A = h.add_v(pt(out, [.012, .018, .020, .012, 0, .012, .020, .018, .012]), HEAD)
    B = h.add_v(pt(inn, [.000, .002, .004, .004, .002, .004, .004, .002, .0]), HEAD)
    D = h.add_v(pt([(.10, -.01), (.40, .018)], [-.045, -.030]), HEAD)
    K = h.add_v(pt(out, [-.030, -.034, -.034, -.022, 0, -.022, -.034, -.034, -.030]), HEAD)
    warm = lambda t: mix(skin, blush, t)
    n = len(out)
    fl = lambda q: q if s > 0 else q[::-1]
    ek = 1.0 if not f.get("simple") else 1.05
    tone = lambda i: ek * warm(.10 + .42 * min(1, max(out[i][0], out[(i + 1) % n][0])) ** 1.5)          # warmer to the tip
    for i in range(n - 1):
        h.add_f(fl([A + i, A + i + 1, B + i + 1, B + i]), tone(i) * (.94 if i < 4 else 1.04))
        h.add_f(fl([A + i + 1, A + i, K + i, K + i + 1]), tone(i) * .90)
    deep = warm(.85) * .66 if not f.get("simple") else mix(skin, blush, .62) * .90          # on the sheets the shell glows, it is not a hole
    for i in range(n - 1):
        m = D if i in (0, 1, 7) else D + 1
        h.add_f(fl([B + i, B + i + 1, m]), deep * (1.18 if i in (4, 5) else 1.0))
    h.add_f(fl([D, B + 2, D + 1]), deep)
    h.add_f(fl([D, D + 1, B + 7]), deep * 1.1)
    h.add_f(fl([B + 8, B, D]), deep)
    for q in ((0, 1, 7, 8), (1, 2, 6, 7), (2, 3, 5, 6)):
        h.add_f(fl([K + j for j in q[::-1]]), warm(.22) * .92)
    h.add_f(fl([K + 5, K + 4, K + 3]), warm(.45) * .92)


def head(S, rig, F, skin, blush, brow, eye, H=.24, lash=None, neck=.050, neckcol=None, dy=0.0):
    """Builds the head on the head joint. Returns (sculpt in head metres, origin, H) for hair and hats."""
    F = dict(FACE, **F)
    o = rig.J["head"] + np.array([0, -.022 + dy, .012])
    h = Sculpt()
    _face(h, F, skin, blush)
    P = Plates(h, F)
    lash = mix(dk(brow, .55), lin("#1E1618"), .6) if lash is None else lash
    warm = lambda t: mix(skin, blush, t)
    for s in (1, -1) if not F.get("simple") else ():                # the warmth of the cold: a cut plate on each cheek
        cx, cy = F["ex"] + .045, F["boney"] - .055
        ch = [(cx - .070, cy - .012), (cx - .030, cy - .046), (cx + .036, cy - .034), (cx + .050, cy + .020), (cx + .005, cy + .036), (cx - .050, cy + .028)]
        on = P.level(ch, s)
        big = [(cx + (x - cx) * 1.38, cy + (y - cy) * 1.30) for x, y in ch]
        P.flat(big, warm(F["blush"] * .30), .0008, s, on=P.level(big, s))           # it fades out in two steps
        P.flat(ch, warm(F["blush"] * .58), .0022, s, on=on)
        if F["freckles"]:
            rg = rnd(7 + s)
            for i in range(F["freckles"]):
                x, y = cx - .065 + .100 * rg.uniform(), cy - .028 + .066 * rg.uniform()
                d = .0062
                P.flat([(x, y - d), (x + d, y), (x, y + d), (x - d, y)], mix(mix(skin, blush, .8), lin("#8A4630"), .28), .0050, s, on=P.level(ch, s))
    if F["age"]:                     # creases: across the forehead, beside the eyes, from the nose to the corners of the mouth
        c = warm(.65) * (1 - .20 * F["age"])
        for y, l, d in ((F["by"] + F["bt"] + .062, .165, .010), (F["by"] + F["bt"] + .115, .120, .008)):
            q = [(-l, y - d), (-l * .4, y + d * .4), (l * .1, y), (l * .6, y + d * .5), (l, y - d)]
            P.slab([(x, yy - .009) for x, yy in q], q, c, .003, .002)
        for s in (1, -1):
            x0, y0 = F["ex"] + F["ew"] * .60, F["ey"]
            for dy, e in ((.004, .012), (-.026, -.020)):
                P.slab([(x0, y0 + dy - .006), (x0 + .050, y0 + dy + e - .003)], [(x0, y0 + dy), (x0 + .050, y0 + dy + e)], c, .003, .001, s)
            q = [(F["nw"] * 1.25, F["ny"] - .010), (F["nw"] * 1.25 + .034, F["ny"] - .070), (F["mw"] + .040, F["my"] - .010)]
            P.slab([(x - .004, yy - .009) for x, yy in q], q, c, .003, .003, s)
    _nose(h, P, F, skin, blush)
    _mouth(P, F, skin, blush)
    _eyes(P, F, skin, blush, brow, eye, lash)
    if F["ear"] > 0:
        for s in (1, -1):
            _ear(h, F, skin, blush, s)
    if "warp" in F:          # (height of the eyes, stretch below them, stretch above): a long face under a low skull
        k, a, b = F["warp"]
        h.v = [np.array([v[0], v[1] * a if v[1] < k else k * a + (v[1] - k) * b, v[2]]) for v in h.v]
    h.v = [v * H for v in h.v]
    S.add(h, t=o)
    nj = rig.J["neck"]
    nc = mix(skin, blush, .22) * .80 if neckcol is None else neckcol
    R = [oval(nj[1] - .05, neck * 1.30, neck * 1.15, neck * 1.25, 10, cz=nj[2]), oval(nj[1] + .02, neck, neck * 1.0, neck * 1.05, 10, cz=nj[2] + .004), oval(rig.J["head"][1] + .045, neck * 1.02, neck * .95, neck * 1.05, 10, cz=o[2] - .016)]
    S.shell(R, nc, [{"chest": .8, "neck": .2}, {"neck": 1.0}, HEAD])
    return h, o, H


# ------------------------------------------------------------------ the four who play
KIRA = dict(lid=.12, cheek=.350, temple=.334, jaw=.246, jawy=.185, chin=.088, chinz=-.002, mouthw=.196, bone=.272, boney=.375, fore=.264, simple=1,
            ex=.156, ey=.448, ew=.216, eh=.122, etilt=.08, iris=1.06, lash=.55, flick=.7, glint=1.35, by=.548, bl=.170, bt=.042, btilt=.006, bx=.064, barch=.012, bend=.60,
            ntop=.460, ny=.312, nl=.078, nw=.036, nb=.021, nup=.012, my=.186, mw=.068, mup=.009, lip=.30, liph=.020, blush=.40, nose_blush=.44, freckles=0, ear=.430, eary=.320, earup=-1, earback=.46, earh=1.0)
ELI = dict(simple=1, cheek=.316, temple=.320, jaw=.222, jawy=.190, chin=.098, chinz=.004, mouthw=.180, bone=.248, boney=.385, fore=.252, hollow=.004,
           ex=.154, ey=.500, ew=.204, eh=.108, etilt=.05, lid=.15, iris=1.06, lash=.50, flick=.3, glint=1.35, by=.590, bl=.190, bt=.046, btilt=.004, bx=.062, barch=.012, bend=.62,
           ntop=.520, ny=.335, nl=.070, nw=.040, nb=.024, nup=.006, my=.182, mw=.074, mup=.008, lip=.16, liph=.020, blush=.24, nose_blush=.32, ear=.455, earup=-5, earback=.50, earh=1.12)
BODEN = dict(simple=1, warp=(.478, 1.13, .72), cheek=.372, temple=.352, jaw=.330, jawy=.115, chin=.170, chinz=.010, mouthw=.250, bone=.286, boney=.395, fore=.290, ridge=.016, socket=.022, back=.44,
             ex=.158, ey=.482, ew=.152, eh=.094, etilt=-.03, lid=.14, iris=1.10, lash=.6, flick=.1, glint=1.2, by=.545, bl=.240, bt=.090, btilt=.010, bx=.038, barch=.012, bend=.66,
             ntop=.510, ny=.335, nl=.134, nw=.074, nb=.042, bump=.04, my=.170, mw=.080, mup=-.006, lip=.16, blush=.34, nose_blush=.60, ear=.400, eary=.355, earup=9, earback=.50, earh=1.05)
SILVA = dict(simple=1, warp=(.478, 1.15, .865), cheek=.338, temple=.334, jaw=.226, jawy=.205, chin=.082, chinz=.002, mouthw=.176, bone=.250, boney=.395, fore=.250, hollow=.006,
             ex=.166, ey=.478, ew=.194, eh=.096, etilt=.12, lid=.20, iris=1.10, lash=.70, flick=1.0, glint=1.3, by=.588, bl=.215, bt=.044, btilt=.006, bx=.066, barch=.018, bend=.40,
             ntop=.500, ny=.310, nl=.086, nw=.038, nb=.020, nup=.006, my=.178, mw=.072, mup=.005, lip=.36, liph=.024, blush=.30, nose_blush=.38, ear=.66, eary=.255, earup=9, earback=.62, earh=.86)
# ------------------------------------------------------------------ the people of the valley
IVAR = dict(cheek=.332, temple=.330, jaw=.262, jawy=.18, chin=.120, chinz=.010, mouthw=.205, bone=.262, boney=.405, fore=.262, hollow=.026, ridge=.022, socket=.028, age=1.0,
            ex=.146, ey=.478, ew=.156, eh=.080, etilt=-.10, lid=.14, lash=.7, flick=.0, bag=1, by=.560, bl=.235, bt=.070, btilt=-.075, bx=.048, barch=.014, bend=.75,
            ntop=.515, ny=.312, nl=.150, nw=.072, nb=.032, bump=.10, nup=-.012, my=.165, mw=.080, mup=-.012, lip=.25, blush=.60, nose_blush=.75, ear=.60, earup=2, earback=.34, earh=1.05)
MIRA = dict(cheek=.326, temple=.322, jaw=.252, jawy=.185, chin=.124, chinz=.012, mouthw=.205, bone=.260, boney=.410, fore=.252, hollow=.014, ridge=.010,
            ex=.146, ey=.482, ew=.166, eh=.076, etilt=.10, lid=.20, lash=1.1, flick=.8, by=.552, bl=.235, bt=.056, btilt=.072, bx=.040, barch=.012, bend=.34,
            ntop=.510, ny=.325, nl=.112, nw=.047, nb=.021, bump=.03, my=.176, mw=.076, mup=-.010, lip=.42, liph=.026, blush=.34, nose_blush=.45, ear=.54, earup=12, earback=.42, earh=.98)
RUNA = dict(cheek=.316, temple=.318, jaw=.246, jawy=.18, chin=.116, chinz=.006, mouthw=.196, bone=.246, boney=.400, fore=.250, hollow=.016,
            ex=.142, ey=.478, ew=.158, eh=.074, etilt=.0, lid=.26, lash=1.0, flick=.4, bag=1, by=.560, bl=.210, bt=.046, btilt=.010, bx=.050, barch=.006,
            ntop=.515, ny=.325, nl=.112, nw=.046, nb=.021, my=.175, mw=.072, mup=-.006, lip=.30, liph=.024, blush=.30, nose_blush=.48, ear=.0)
SOREN = dict(cheek=.366, temple=.340, jaw=.336, jawy=.12, chin=.180, chinz=.012, mouthw=.262, bone=.304, boney=.385, fore=.280, ridge=.020, socket=.020, age=.8,
             ex=.152, ey=.480, ew=.150, eh=.050, etilt=-.16, lid=.10, lash=.9, flick=.1, by=.572, bl=.225, bt=.066, btilt=-.030, bx=.058, barch=.034, bend=.60,
             ntop=.520, ny=.318, nl=.142, nw=.088, nb=.038, bump=.05, my=.168, mw=.098, mup=.022, lip=.45, blush=.75, nose_blush=.85, ear=.50, earup=0, earback=.36, earh=1.12)
AKSEL = dict(lid=.10, cheek=.336, temple=.326, jaw=.252, jawy=.18, chin=.116, chinz=-.002, mouthw=.215, bone=.264, boney=.382, fore=.256,
             ex=.150, ey=.475, ew=.172, eh=.098, etilt=.08, iris=.94, lash=.9, flick=.7, by=.585, bl=.190, bt=.042, btilt=-.040, bx=.064, barch=.010,
             ntop=.495, ny=.330, nl=.092, nw=.048, nb=.021, nup=.012, my=.182, mw=.070, mup=-.006, lip=.36, liph=.026, blush=.55, nose_blush=.62, freckles=6, ear=.52, earup=14, earback=.40, earh=.95)
PAINT = {"scout": (KIRA, "#C89D89", "#B96A5C", "#4A2A26", "#3A2E2C", .240), "tracker": (ELI, "#C4967F", "#B2654F", "#2B2325", "#3A2E2A", .247),
         "courier": (BODEN, "#BC8A72", "#A65A46", "#2F2628", "#2F2624", .256), "ranger": (SILVA, "#C0927A", "#AE6753", "#3B373E", "#36404A", .250),
         "ivar": (IVAR, "#BE8568", "#A8573F", "#B4ADA4", "#4A4038", .256), "mira": (MIRA, "#C28E72", "#A8614A", "#33282A", "#3B4038", .250), "runa": (RUNA, "#C59179", "#A8634F", "#2C2628", "#3A3A46", .250),
         "soren": (SOREN, "#BD8061", "#A8523B", "#3D3533", "#33272A", .264), "aksel": (AKSEL, "#CB9A80", "#B9674E", "#4A2A22", "#4C5446", .256)}


def player_head(S, rig, name, **k):
    F, skin, blush, brow, eye, H = PAINT[name]
    return head(S, rig, F, lin(skin), lin(blush), lin(brow), lin(eye), H, **k)


# ------------------------------------------------------------------ hair
class Hair:
    """Locks on a skull. A point of a path is (degrees from the front towards her left, degrees up from the horizon, lift) in head heights, or
    ("x", x, y, z) for a free end."""
    C = np.array([0, .54, -.045])

    def __init__(self, S, skull, o, H, w=None):
        self.S, self.o, self.H = S, o, H
        self.cast = Cast(skull)
        self.w = w or HEAD

    def at(self, p):
        """Place and the way out there, in head heights."""
        if p[0] == "x":
            q = np.array(p[1:4], float)
            return q, xf.unit(q - self.C)
        a, e = math.radians(p[0]), math.radians(p[1])
        d = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        c = self.C * self.H
        # from outside in, so that features and ears do not catch it: the furthest skull point under .5 head heights
        h = self.cast.tree.ray_cast(Vector(c), Vector(d), 1.0)
        k = np.linalg.norm(np.array(h[0]) - c) / self.H if h[0] is not None else .42
        k = min(k, .56)
        return self.C + d * (k + p[2]), d

    def lock(self, path, wid, th=.05, col=None, w=None, out=None, shade=.16, lit=.12, n=None, tip=True, side=0.0):
        """A big leaf of hair: two broad planes over a ridge that lies off centre, one lit and one in shade, thin at the edges. wid: widths along it, 0 ends
        in a point. side: -1..1 moves the ridge."""
        raw = [self.at(p) for p in path]
        P0, D0 = np.array([a for a, _ in raw]), np.array([b for _, b in raw])
        n = n or max(4, len(path) + 1)
        t0, t1 = np.linspace(0, 1, len(path)), np.linspace(0, 1, n)
        P = np.stack([xf.pchip(list(t0), list(P0[:, k]), t1) for k in range(3)], -1)
        D = np.stack([np.interp(t1, t0, D0[:, k]) for k in range(3)], -1)
        W = np.interp(t1, np.linspace(0, 1, len(wid)), wid)
        T = th * np.interp(t1, [0, .25, .7, 1], [.45, 1.0, .85, .15])
        S, o, H = self.S, self.o, self.H
        rows = []
        s0 = S.mark()
        for i in range(n):
            t = xf.unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
            u = D[i] if out is None else np.asarray(out, float)
            u = xf.unit(u - t * (u @ t))
            sd = np.cross(t, u)
            hw = W[i] / 2
            if hw < 1e-4:
                rows.append(None)
                e = S.add_v([o + P[i] * H], None)
                rows[-1] = [e] * 4
                continue
            r = side * hw * .6
            q = [P[i] - sd * hw - u * T[i] * .55, P[i] + sd * r + u * T[i], P[i] + sd * hw - u * T[i] * .55, P[i] + sd * r * .5 - u * T[i] * 1.0]
            b = S.add_v([o + x * H for x in q], None)
            rows.append([b, b + 1, b + 2, b + 3])
        cl, cs, cu = lt(col, lit), dk(col, shade), dk(col, .42)
        for a, b in zip(rows[:-1], rows[1:]):
            for j, c in ((0, cl), (1, cs), (2, cu), (3, cu)):
                k = (j + 1) % 4
                f = [a[j], b[j], b[k], a[k]]
                f = [x for m, x in enumerate(f) if x != f[m - 1]]
                if len(f) > 2:
                    S.add_f(f, c)
        for r_ in (rows[0], rows[-1]):
            if len(set(r_)) == 4:
                S.add_f(r_, cs)
        S._outward(s0)
        S.weigh(s0, w or self.w)

    def cap(self, line, col, lift=.030, rows=5, crown=(180, 78), seed=3, w=None, tones=(0, .10, -.10)):
        """The hair close to the skull: one skin from the crown down to the hairline. line: [(degrees, degrees up)] on her left, mirrored."""
        rg = rnd(seed)
        pts = [tuple(p) for p in line] + [(-a, e) for a, e in line[::-1] if 0 < a < 180]
        cr = self.at((crown[0], crown[1], lift * 1.2))[0]
        R = []
        for i in range(1, rows + 1):
            t = i / rows
            r = []
            for k, (a, e) in enumerate(pts):
                ed, _ = self.at((a, e, lift * .25 if i == rows else lift))
                # along the skull from the crown to the edge of the hair
                d0, d1 = xf.unit(cr - self.C), xf.unit(ed - self.C)
                an = math.acos(np.clip(d0 @ d1, -1, 1))
                d = (math.sin((1 - t) * an) * d0 + math.sin(t * an) * d1) / math.sin(an)
                aa, ee = math.degrees(math.atan2(d[0], d[2])), math.degrees(math.asin(np.clip(d[1], -1, 1)))
                q, _ = self.at((aa, ee, (lift * .2 if i == rows else lift) + (rg.uniform(-.006, .006) + .008 * (k % 2)) * (i < rows)))
                r.append(self.o + q * self.H)
            R.append(np.array(r))
        s0 = self.S.mark()
        S = self.S
        b = [S.add_v(r) for r in R]
        c0 = S.add_v([self.o + cr * self.H])
        m = len(pts)
        cc = lambda k: (lambda q: lt(col, q) if q > 0 else (dk(col, -q) if q < 0 else col))(tones[(min(k, m - k) * 2 + (k > m // 2)) % len(tones)])
        for k in range(m):
            l = (k + 1) % m
            S.add_f([c0, b[0] + k, b[0] + l], cc(k))
            for i in range(rows - 1):
                S.add_f([b[i] + k, b[i + 1] + k, b[i + 1] + l, b[i] + l], cc(k))
        # out from the skull
        p = [S.v[i] for i in S.f[-1][0]]
        nn = np.cross(p[1] - p[0], p[2] - p[0])
        if nn @ (np.mean(p, 0) - self.o - self.C * self.H) < 0:
            for i in range(len(S.f) - m * rows, len(S.f)):
                a, c, e, g = S.f[i]
                S.f[i] = (a[::-1], c[::-1], e[::-1], g)
        S.weigh(s0, w or self.w)
