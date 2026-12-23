"""Fifth-generation faces: Kira and Eli. Every number is read off docs/concept/turnaround-expedition.jpg on a 1 cm grid, in metres of the figure:
the outline from the front, the profile from the side, each feature where it is drawn. The skin is one surface cut into the planes of the drawing (front,
side, under the brow, the wedge of the nose); eyes, lashes, brows and mouth are strips laid on that same surface, so none of them can float or sink."""
import math
import numpy as np
from . import xf
from .sculpt import Sculpt, dk, lt, mix, oval
from .form import sh

HEAD = {"head": 1.0}
PLATE = .001          # painted marks: no facet noise, no baked shade

# chin: its lowest point; out: half width of the face at a height; prof: how far forward the middle line runs, without the nose; drop: how far the face turns away
# at its edge, and how late; nose: root (y), tip (y, z), base (y), half width, half width of the bridge; eye: middle of the iris (x, y), inner and outer corner (x, y),
# upper and lower lid (y), half width and height of the iris; brow: inner end (x, low, high), knee, outer end; mouth: y, half width; ear: top and bottom of its root (x, y, z), tip
KIRA = dict(chin=1.213, out=[(1.213, .016), (1.219, .027), (1.226, .036), (1.236, .048), (1.252, .0605), (1.272, .0680), (1.300, .0705), (1.330, .0690), (1.350, .0665)],
            prof=[(1.213, .1120), (1.218, .1165), (1.230, .1195), (1.243, .1215), (1.250, .1235), (1.257, .1255), (1.264, .1265), (1.276, .1265), (1.300, .1250), (1.322, .1215), (1.345, .1245), (1.370, .1220)],
            drop=(.046, 1.75), jaw=(1.232, 1.252, .032), nose=(1.322, 1.2915, .1435, 1.2745, .0125, .0052),
            eye=dict(x=.0390, y=1.3185, i=(.0225, 1.3190), o=(.0630, 1.3222), up=1.3310, lo=1.3065, r=(.0108, .0122)), lash=1.0, wing=(.0050, .0030),
            brow=((.0130, 1.3440, 1.3545), (.0330, 1.3455, 1.3560), (.0540, 1.3405, 1.3460)), mouth=(1.2570, .0180, .0010),
            ear=((.0900, 1.3130, .026), (.0840, 1.2600, .026), (.1640, 1.2990, -.030)), neck=.0375)
ELI = dict(chin=1.477, out=[(1.477, .016), (1.483, .026), (1.491, .035), (1.501, .0435), (1.515, .0525), (1.535, .0590), (1.565, .0650), (1.600, .0680), (1.630, .0670)],
           prof=[(1.477, .1060), (1.482, .1105), (1.497, .1140), (1.511, .1165), (1.519, .1180), (1.527, .1195), (1.533, .1202), (1.545, .1200), (1.565, .1175), (1.590, .1140), (1.620, .1100), (1.650, .1030)],
           top=.90, back=.40, drop=(.049, 1.75), jaw=(1.490, 1.516, .022), nose=(1.612, 1.5565, .1410, 1.5440, .0130, .0062),
           eye=dict(x=.0385, y=1.5985, i=(.0215, 1.5985), o=(.0605, 1.6010), up=1.6075, lo=1.5895, r=(.0085, .0098)), lash=.95, wing=(.0030, .0008),
           brow=((.0150, 1.6165, 1.6275), (.0360, 1.6175, 1.6290), (.0600, 1.6140, 1.6205)), mouth=(1.5270, .0185, .0000),
           ear=((.0800, 1.5890, .012), (.0660, 1.5280, .018), (.1520, 1.5920, -.056)), neck=.043)


class Skin:
    """The surface of one face: where it is, for a place across and a height."""

    def __init__(self, T):
        self.T = T
        self.yo, self.xo = zip(*T["out"])
        self.yp, self.zp = zip(*T["prof"])

    def half(self, y):
        return float(xf.pchip(list(self.yo), list(self.xo), np.array([min(max(y, self.yo[0]), self.yo[-1])]))[0])

    def mid(self, y):
        return float(xf.pchip(list(self.yp), list(self.zp), np.array([min(max(y, self.yp[0]), self.yp[-1])]))[0])

    def z(self, x, y):
        h = self.half(y)
        a, p = self.T["drop"]
        k = min(1.0, .25 + .75 * h / max(self.xo))
        return self.mid(y) - a * k * min(1.2, abs(x) / h) ** p

    def at(self, x, y, d=0.0):
        """A place on the skin, lifted off it by d along the direction it faces."""
        e = .003
        n = np.array([-(self.z(x + e, y) - self.z(x - e, y)) / (2 * e), -(self.z(x, y + e) - self.z(x, y - e)) / (2 * e), 1.0])
        return np.array([x, y, self.z(x, y)]) + n / np.linalg.norm(n) * d


def _strip(h, K, s, st, col, lift, thick=0.0, top=None, under=None):
    """A mark on the skin: st [(x, lower edge, upper edge)] from the nose outwards. thick: a bar that stands off the skin, one value or one per station."""
    n = len(st)
    th = [thick] * n if np.isscalar(thick) else list(thick)
    a = h.add_v([K.at(s * x, lo, lift + t) for (x, lo, _), t in zip(st, th)], HEAD)
    b = h.add_v([K.at(s * x, max(hi, lo), lift + t * .7) for (x, lo, hi), t in zip(st, th)], HEAD)
    f = lambda q: q if s > 0 else q[::-1]
    for i in range(n - 1):
        lo0, lo1 = st[i][2] - st[i][1] < 1e-5, st[i + 1][2] - st[i + 1][1] < 1e-5
        if lo0 and lo1:
            continue
        q = [a + i, a + i + 1, b + i] if lo1 else [a + i, a + i + 1, b + i + 1] if lo0 else [a + i, a + i + 1, b + i + 1, b + i]
        h.add_f(f(q), col, 0, PLATE)
    if max(th) > 0:
        c, d = h.add_v([K.at(s * x, lo, -.002) for x, lo, _ in st], HEAD), h.add_v([K.at(s * x, hi, -.002) for x, _, hi in st], HEAD)
        for i in range(n - 1):
            h.add_f(f([b + i, b + i + 1, d + i + 1, d + i]), lt(col, .14) if top is None else top, 0, PLATE)
            h.add_f(f([c + i, c + i + 1, a + i + 1, a + i]), dk(col, .25) if under is None else under, 0, PLATE)
        h.add_f(f([c, a, b, d]), col, 0, PLATE)
        h.add_f(f([a + n - 1, c + n - 1, d + n - 1, b + n - 1]), col, 0, PLATE)


def _surface(h, K, T, skin, shade, blush, crown):
    """The skull and the face, cut into planes. crown: (height, depth) of the top of the head."""
    e, my = T["eye"], T["mouth"][0]
    c, nb = T["chin"], T["nose"][3]
    br = T["brow"]
    rows = [c, c + .34 * (my - c), my - .003, .45 * nb + .55 * e["lo"], e["lo"] - .002, e["up"] + .003, br[1][2] + .002, br[1][2] + .030]
    U = [0, .28, .56, .82, 1.0]          # the front of the face, then an edge from the corner of the eye to the chin, then the side
    side = len(U) - 1
    yj, ye, ze = T["jaw"]
    top, back = crown
    n0 = len(rows)
    wide = max(K.xo)
    zf = K.mid(rows[-1])
    G = []
    for i, y in enumerate(rows):
        w = K.half(y)
        r = [np.array([u * w, y, K.z(u * w, y)]) for u in U]
        lim = nb + .012                                      # the lower edge climbs from the chin to the lobe of the ear
        up = lambda y0: y0 + (y - c) * (lim - y0) / (lim - c) if y < lim else y
        y1, y2, y3 = up(yj), up(ye), up(ye + .020)
        zm = .5 * (K.z(w, y) + ze) if y > lim else .55 * K.z(w, max(y, c + .02)) + .45 * ze
        r += [np.array([K.half(y1) * 1.005, y1, zm]), np.array([K.half(y2) * 1.01, y2, ze]), np.array([wide * .96, y3, -back * .40]), np.array([wide * .62, y3, -back * .86]), np.array([0, y3, -back])]
        G.append(r)
    for q, w, zz, bk in ((.45, .95, .93, .99), (.72, .80, .72, .86), (.90, .52, .42, .60), (.98, .22, .12, .30)):          # over the forehead to the crown, under hair or hat
        y = rows[-1] + (top - rows[-1]) * q
        r = [np.array([u * wide * w, y, zf * zz - (zf * zz) * .42 * u ** 2.1]) for u in U]
        r += [np.array([wide * w * 1.03, y, .45 * zf * zz]), np.array([wide * w * 1.05, y, .1 * zf]), np.array([wide * w * .96, y, -back * bk * .40]), np.array([wide * w * .62, y, -back * bk * .86]), np.array([0, y, -back * bk])]
        G.append(r)
    G = np.array(G)
    n, C = G.shape[:2]
    ids = np.zeros((2, n, C), int)
    for i in range(n):
        for j in range(C):
            ids[0, i, j] = h.add_v([G[i, j]], HEAD)
            ids[1, i, j] = ids[0, i, j] if j in (0, C - 1) else h.add_v([G[i, j] * [-1, 1, 1]], HEAD)

    blood = e["lo"] - .010

    def red(p):          # blood in the cheeks and across the nose, laid softly over the planes
        x, y = abs(p[0]), p[1]
        q = math.exp(-((x - .60 * wide) / (.26 * wide)) ** 2 - ((y - blood) / .0125) ** 2) + .55 * math.exp(-(x / (.35 * wide)) ** 2 - ((y - blood) / .011) ** 2)
        return T.get("blush", .42) * min(1.0, q) if p[2] > .3 * zf else 0.0

    def plane(i, j):
        """How much of the shade a plane carries."""
        if j > side:
            return .75
        if j == side:
            return .60
        if j == side - 1:
            return .34 if i < 5 else .26
        if i == 0:
            return .06
        if i == 5 and j < 3:                                 # under the brow
            return (.10, .26, .22)[j]
        return -.04 if i >= 6 else 0.0
    sm = [h.sg() for _ in range(3)]
    for s in (0, 1):
        for i in range(n - 1):
            for j in range(C - 1):
                q = [ids[s, i, j], ids[s, i, j + 1], ids[s, i + 1, j + 1], ids[s, i + 1, j]]
                k = plane(i, j)
                cs = [mix(mix(skin, shade, max(k, 0)), blush, red(h.v[v]) * (1 - .4 * max(k, 0))) * (1 + max(-k, 0)) for v in q]
                h.add_f(q if s == 0 else q[::-1], cs if s == 0 else cs[::-1], sm[0 if j < side - 1 else 1 if j <= side else 2])
    cr, un = h.add_v([[0, top, -.10 * back]], HEAD), h.add_v([[0, c + .030, .030]], HEAD)
    for s in (0, 1):
        for j in range(C - 1):
            q = [ids[s, n - 1, j], ids[s, n - 1, j + 1], cr]
            h.add_f(q if s == 0 else q[::-1], skin, sm[2])
            q = [ids[s, 0, j + 1], ids[s, 0, j], un]
            h.add_f(q if s == 0 else q[::-1], shade * .72)


def _nose(h, K, T, skin, shade, blush):
    """A wedge: a lit bridge, a plane down either side, a warm tip, an underside in shadow."""
    yr, yt, zt, yb, w, b = T["nose"]
    P = lambda x, y, d=0.0: K.at(x, y, d)
    m = .42 * yr + .58 * yt
    tip = mix(skin, blush, .62)
    for s in (1, -1):
        zr = K.mid(yr)
        zm = zr + (zt - zr) * T.get("bridge", .46)
        v = [[0, yr, zr + .0012], [s * b * .62, yr, zr], [0, m, zm], [s * b * .72, m, zm - .0012], [0, yt + .0015, zt], [s * b, yt + .0010, zt - .0030], [0, yt - .45 * (yt - yb), zt - .0040], [s * b * .95, yt - .45 * (yt - yb), zt - .0062]]
        o = [P(s * (b * .62 + .0065), yr - .002, -.0012), P(s * w * .84, m - .002, -.0010), P(s * w * 1.16, yt - .001, -.0010), P(s * w, yb + .0045, .0042), P(s * w * .82, yb - .0005, -.0010), P(0, yb - .0010, -.0010)]
        a = h.add_v(np.array(v + o), HEAD)

        def F(ix, col):
            i = [a + k for k in ix]
            c = [col] * len(i) if not isinstance(col, list) else col
            h.add_f(i if s > 0 else i[::-1], c if s > 0 else c[::-1], 0, PLATE)
        side, low = mix(skin, shade, T.get("nose_side", .46)), mix(mix(skin, shade, .5), blush, .45)
        lit = skin * 1.045
        F((0, 2, 3, 1)[::-1], lit)
        F((2, 4, 5, 3)[::-1], [mix(lit, tip, .45), mix(lit, tip, .75), mix(lit, tip, .75), mix(lit, tip, .1)][::-1])
        F((4, 6, 7, 5)[::-1], tip)
        F((1, 3, 9, 8)[::-1], side)
        F((3, 5, 10, 9)[::-1], [side, low, low, side][::-1])
        F((5, 7, 11, 10)[::-1], low)
        F((7, 6, 13, 12, 11), mix(low, shade, .25) * .94)
        F((10, 11, 12)[::-1], low * .92)


def _eyes(h, K, T, skin, shade, blush, iris, lashc):
    e = T["eye"]
    ix, ox = e["i"][0], e["o"][0]
    w = ox - ix
    ux = [ix, ix + .14 * w, ix + .34 * w, ix + .56 * w, ix + .80 * w, ox]
    uy = [e["i"][1], e["up"] - .30 * (e["up"] - e["i"][1]), e["up"] - .0004, e["up"], e["up"] - .28 * (e["up"] - e["o"][1]), e["o"][1]]
    lx = [ix, ix + .22 * w, ix + .52 * w, ix + .82 * w, ox]
    ly = [e["i"][1], e["lo"] + .28 * (e["i"][1] - e["lo"]), e["lo"], e["lo"] + .26 * (e["o"][1] - e["lo"]), e["o"][1]]
    up, lo = (lambda x: float(xf.pchip(ux, uy, np.array([x]))[0])), (lambda x: float(xf.pchip(lx, ly, np.array([x]))[0]))
    X = [ix + w * t for t in (0, .09, .22, .38, .54, .70, .84, .94, 1.0)]
    white, dim = sh("#F1E6DD"), sh("#C2A498")
    t0 = e["up"] - e["lo"]
    rx, ry = e["r"]
    for s in (1, -1):
        _strip(h, K, s, [(x, lo(x), up(x)) for x in X], white, .0006)
        _strip(h, K, s, [(x, max(lo(x), up(x) - .17 * t0), up(x)) for x in X], dim, .0009)          # the lid throws a shadow on the eye
        cx, cy = e["x"], e["y"]

        def disc(k, dx, dy, col, d, n=8):
            q = []
            for i in range(n + 1):
                a = math.pi * (1 - i / n)
                x = cx + dx + k * rx * math.cos(a)
                g = k * ry * math.sin(a)
                q.append((x, max(cy + dy - g, lo(x) + .0002), min(cy + dy + g, up(x))))
            _strip(h, K, s, [v if v[2] > v[1] else (v[0], (v[1] + v[2]) / 2, (v[1] + v[2]) / 2) for v in q], col, d)
        disc(1.0, 0, 0, dk(iris, .30), .0012)
        disc(.80, 0, -.10 * ry, lt(iris, .06), .0017)
        disc(.52, 0, .06 * ry, dk(iris, .72), .0024)
        gx = (.34 if s < 0 else -.34) * rx          # one light, on the same side of both eyes
        gy = cy + .36 * ry
        r = T.get("glint", .20) * rx
        _strip(h, K, s, [(cx + gx - r, gy, gy), (cx + gx - r * .1, gy - r * 1.15, gy + r * 1.15), (cx + gx + r, gy, gy)], sh("#FFF8F0"), .0031)
        # the lash line: one dark leaf, thin at the nose, thick over the outer half, run out past the corner
        L, (wx, wy) = T["lash"], T["wing"]
        k = .0052 * L * (t0 / .0245) ** .5
        q = [(ux[0] - .0008, uy[0] - .0004, uy[0] + .0006)] + [(x, up(x) - .0003, up(x) + k * f) for x, f in ((X[1], .42), (X[2], .74), (X[3], .92), (X[4], 1.0), (X[5], 1.04), (X[6], 1.04))]
        q += [(ox + .0004, uy[-1] - .0006, uy[-1] + k * .92), (ox + wx, uy[-1] + wy, uy[-1] + wy + .0004)]
        _strip(h, K, s, q, lashc, .0014, [.0004] + [.0012] * 6 + [.0010, .0002], top=lashc, under=dk(lashc, .2))
        # the fold of the lid over it
        q = [(x, up(x) + k * f + .0030 * g, up(x) + k * f + .0030 * g + .0015 * g) for x, f, g in ((X[1], .5, .55), (X[2], .8, .9), (X[3], .95, 1.0), (X[4], 1.0, 1.0), (X[5], 1.0, 1.0), (X[6], 1.0, .9), (X[8], .9, .5))]
        _strip(h, K, s, q, mix(skin, shade, .85) * .94, .0007)


def _brows(h, K, T, col):
    (x0, l0, h0), (x1, l1, h1), (x2, l2, h2) = T["brow"]
    lo = lambda x: float(xf.pchip([x0, x1, x2], [l0, l1, l2], np.array([x]))[0])
    hi = lambda x: float(xf.pchip([x0, x1, x2], [h0, h1, h2], np.array([x]))[0])
    for s in (1, -1):
        q = [(x0, l0 + .0010, h0 - .0026)] + [(x, lo(x), hi(x)) for x in (x0 + .0022, x0 + .30 * (x2 - x0), x0 + .58 * (x2 - x0), x0 + .82 * (x2 - x0))] + [(x2, l2, l2 + .0012)]
        _strip(h, K, s, q, col, .0006, [.0016, .0026, .0028, .0026, .0020, .0008])


def _mouth(h, K, T, skin, shade, blush):
    y, w, c = T["mouth"]
    dark = mix(shade, sh("#6B352B"), .62)
    for s in (1, -1):          # from the middle to each corner
        _strip(h, K, s, [(0, y - .0014, y + .0008), (w * .45, y - .0010 + .15 * c, y + .0008 + .15 * c), (w * .82, y - .0004 + .6 * c, y + .0010 + .6 * c), (w, y + c, y + c + .0002)], dark, .0007)
        _strip(h, K, s, [(0, y - .0056, y - .0016), (w * .40, y - .0050, y - .0012), (w * .74, y - .0010, y - .0006)], mix(skin, blush, .34), .0004)          # the lower lip
        _strip(h, K, s, [(0, y - .0092, y - .0060), (w * .30, y - .0086, y - .0056), (w * .55, y - .0066, y - .0060)], mix(skin, shade, .62), .0004)          # and its shadow


def _ears(h, T, skin, shade, blush):
    """A pointed leaf with a pale rim; the shell lies deeper and warmer, darkest under the upper rim."""
    t0, b0, p = (np.array(q, float) for q in T["ear"])
    ln = np.linalg.norm(p - t0)
    for s in (1, -1):
        m = np.array([s, 1, 1])
        n = np.cross(b0 - t0, p - t0)
        n = n / np.linalg.norm(n)
        n = n if n[2] > 0 else -n
        dn = b0 - t0
        dn = dn / np.linalg.norm(dn)
        # round the leaf: along the upper edge to the point, back below to the lobe
        O = [t0 - (p - t0) * .05, t0 + (p - t0) * .34 - dn * .030 * ln, t0 + (p - t0) * .70 - dn * .016 * ln, p, b0 + (p - b0) * .62 + dn * .060 * ln, b0 + (p - b0) * .30 + dn * .085 * ln, b0 - (p - b0) * .04]
        cen = t0 * .36 + b0 * .30 + p * .34
        I = [q + (cen - q) * k - n * .002 for q, k in zip(O, (.30, .28, .27, .30, .27, .30, .34))]
        D = [q + (cen - q) * k - n * d for q, k, d in ((I[0], .35, .012), (I[2], .40, .008), (I[5], .40, .011))]
        B = [q - n * d for q, d in zip(O, (.012, .012, .008, 0, .008, .012, .012))]
        a, b, c, d = (h.add_v(np.array(q) * m, HEAD) for q in (np.array(O) + n * .001, I, D, B))
        F = lambda ix, col: h.add_f(ix if s < 0 else ix[::-1], col)
        k = len(O)
        for i in range(k - 1):
            rim = (skin * 1.03, skin * 1.03, mix(skin, blush, .25), mix(skin, blush, .45), mix(skin, blush, .22), mix(skin, shade, .20))[i]
            F([a + i, a + i + 1, b + i + 1, b + i][::-1], rim)
            F([a + i + 1, a + i, d + i, d + i + 1][::-1], mix(skin, shade, .55))
        deep = mix(shade, blush, .35)
        F([b, b + 1, b + 2, c + 1, c][::-1], deep * .86)
        F([b + 2, b + 3, c + 1][::-1], deep * .98)
        F([b + 3, b + 4, c + 1][::-1], mix(skin, blush, .60))
        F([b + 4, b + 5, c + 2, c + 1][::-1], mix(skin, blush, .55))
        F([b + 5, b + 6, b, c, c + 2][::-1], deep)
        F([c, c + 1, c + 2][::-1], mix(deep, blush, .4))
        F([d + i for i in range(k)], mix(skin, shade, .6))


def head(S, rig, T, H, skin, shade, blush, brow, iris, lash=None, neckcol=None):
    """Builds the head on the head joint, in the place of the drawing. Returns (sculpt, origin, H) for hair and hats, like heads.head."""
    K = Skin(T)
    o = rig.J["head"] + np.array([0, -.022, .012])
    h = Sculpt()
    lash = sh("#231A1A") if lash is None else lash
    _surface(h, K, T, skin, shade, blush, (o[1] + T.get("top", 1.0) * H, T.get("back", .45) * H - o[2]))
    _nose(h, K, T, skin, shade, blush)
    _eyes(h, K, T, skin, shade, blush, iris, lash)
    _brows(h, K, T, brow)
    _mouth(h, K, T, skin, shade, blush)
    _ears(h, T, skin, shade, blush)
    h.v = [np.asarray(v, float) - o for v in h.v]
    S.add(h, t=o)
    nj, r = rig.J["neck"], T["neck"]
    nc = shade * .80 if neckcol is None else neckcol
    R = [oval(nj[1] - .05, r * 1.25, r * 1.15, r * 1.20, 10, cz=nj[2]), oval(nj[1] + .02, r, r, r * 1.05, 10, cz=nj[2] + .004), oval(max(rig.J["head"][1] + .03, T["chin"] + .034), r * 1.0, r * .95, r * 1.05, 10, cz=o[2] - .012)]
    S.shell(R, nc, [{"chest": .8, "neck": .2}, {"neck": 1.0}, HEAD])
    return h, o, H
