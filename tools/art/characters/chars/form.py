"""Fourth generation: figures cut to the owner's turnaround sheets (docs/concept/turnaround-*.jpg). Every ring is given by where the drawing's outline is, in
metres: its left and right edge from the front view, its back and front edge from the side view. Closed, softly rounded forms; broad folds; no loose facets."""
import math
import numpy as np
from . import xf, soft
from .sculpt import Sculpt, oval, nw, wmix, dk, lt
from .kit import *

_K = np.array([[.946, -.005, .024, -.600], [.055, .860, .036, -.600], [.091, -.106, .964, -.574]])


def sh(hexa):
    """A colour as it stands on the sheet -> the paint that comes out like it in figure.gdshader under a neutral light (fitted on ten swatches, within 11 %)."""
    c = np.maximum(lin(hexa), 1e-4)
    return np.clip(np.exp(_K @ np.append(np.log(c), 1.0)), 0, 1)


def planes(m, amt=.045, k=3, seed=0.0, up=.8, band=0.0, side=.5, lo=-2, hi=2):
    """The folded planes of the sheets, painted: every face takes one of five small steps of tone, by where it looks and in which fold it lies; faces that
    share a step read as one plane. k: folds round the body, band: metres of height after which the pattern shifts (0: planes run the whole length)."""
    V = [np.asarray(v, float) for v in m.v]
    out = []
    for ix, cs, es, sg in m.f:
        if es[0] > 0:
            out.append((ix, cs, es, sg))
            continue
        p = [V[i] for i in ix]
        c = np.mean(p, 0)
        n = sum((np.cross(p[i] - c, p[(i + 1) % len(p)] - c) for i in range(len(p))), np.zeros(3))
        n = n / (np.linalg.norm(n) + 1e-12)
        az = math.atan2(n[0], n[2] + 1e-9)
        b = math.floor(c[1] / band) * 2.1 if band else 0.0
        lv = int(np.clip(round(up * 1.6 * n[1] - side * n[0] + 1.25 * math.sin(k * az + seed + b)), lo, hi))
        t = np.array([1.0, 1.0, 1.0]) * (1 + amt * lv) * (np.array([1.012, 1.0, .985]) if lv > 0 else np.array([.99, 1.0, 1.015]) if lv < 0 else 1)
        out.append((ix, [np.asarray(q) * t for q in cs], es, sg))
    m.f = out
    return m


def ring(y, x0, x1, z0, z1, n=12, pw=2.3, ph=.5, slope=0.0):
    """One ring through the four edges of the outline. slope: how much lower it lies in front, metres per metre."""
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    q = oval(0, (x1 - x0) / 2, (z1 - z0) / 2, (z1 - z0) / 2, n, cx=cx, cz=cz, ph=ph, pw=pw)
    q[:, 1] = y - (q[:, 2] - cz) * slope
    return q


def tube(m, st, col, w, n=12, cap0=False, cap1=False, pw=2.3, capcol=None):
    """st: [(y, x0, x1, z0, z1[, turn[, slope]])]"""
    R = []
    for s in st:
        y, x0, x1, z0, z1, tn, sl = list(s) + [0, 0][len(s) - 5:]
        R.append(ring(y, x0, x1, z0, z1, n, pw, .5 + tn, sl))
    m.shell(R, col, w, cap0, cap1, capcol=capcol)
    return R


def patch(m, src, c, d, up, hw, hh, col, th=.012, nu=3, nv=5):
    """A pocket or patch sewn onto src: a small grid is laid on its faces along the direction d and takes their weights, so it goes wherever the cloth goes.
    c: a point outside, d: towards the cloth, up: the patch's long axis, hw and hh its half sizes."""
    c, d, up = (np.asarray(v, float) for v in (c, d, up))
    d = d / np.linalg.norm(d)
    sx = np.cross(up, d)
    sx = sx / np.linalg.norm(sx)
    up = np.cross(d, sx)
    T = [(ix[0], ix[i], ix[i + 1]) for ix, _, _, _ in src.f for i in range(1, len(ix) - 1)]
    A = np.array([[src.v[i] for i in t] for t in T], float)
    e1, e2 = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    P, W = [], []
    for i in range(nu):
        for j in range(nv):
            o = c + sx * hw * (2 * i / (nu - 1) - 1) + up * hh * (2 * j / (nv - 1) - 1)
            s = o - A[:, 0]
            u = (s * h).sum(1) / det
            q = np.cross(s, e1)
            v, t = q @ d / det, (e2 * q).sum(1) / det
            ok = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)
            k = int(np.where(ok, t, 9e9).argmin())
            assert ok[k], "patch misses the cloth"
            P.append(o + d * t[k])
            w = {}
            for a, i_ in zip((1 - u[k] - v[k], u[k], v[k]), T[k]):
                for b, x in src.w[i_].items():
                    w[b] = w.get(b, 0) + max(a, 0) * x
            W.append(w)
    P = np.array(P).reshape(nu, nv, 3)
    rim = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)]
    mid = P[nu // 2, nv // 2]
    e = Sculpt()
    ring_ = lambda k, o: np.array([mid + (P[i, j] - mid) * k - d * o for i, j in rim])
    near = lambda p: W[int(np.linalg.norm(P.reshape(-1, 3) - np.asarray(p), axis=1).argmin())]
    R = [ring_(1.03, -.004), ring_(1.03, th * .6), ring_(.94, th)]
    e.shell(R, lambda i, j: dk(col, .10) if i == 0 else col, near)
    top = [P[i, j] - d * th for i in range(1, nu - 1) for j in range(1, nv - 1)]
    e.shell([R[2], np.repeat([np.mean(top, 0)], len(rim), 0)], col, near)
    m.add(e)
    return m


class Skirt:
    """The skirt of a coat: one cloth from front edge to front edge, hung on the six skirt chains. X, F, B: tables [(height, half width / front / back)];
    hem(azimuth) and edges(height) -> (right edge, left edge) in degrees say where it ends; azimuth 0 is the front, + her left."""
    AZ = (("skirt_fl", 34.0, "coat_l_2"), ("skirt_l", 90.0, "coat_l_2"), ("skirt_bl", 150.0, "coat_b_2"), ("skirt_br", 210.0, "coat_b_2"), ("skirt_r", 270.0, "coat_r_2"), ("skirt_fr", 326.0, "coat_r_2"))

    def __init__(self, belt, hem, X, F, B, edges, pw=2.3, cut=(.58, .80)):
        self.belt, self.hem, self.edges, self.pw, self.cut = belt, hem, edges, pw, cut
        t = lambda T: (lambda y, T=sorted(T): float(np.interp(y, [a for a, _ in T], [b for _, b in T])))
        self.X, self.F, self.B = t(X), t(F), t(B)

    def pt(self, az, y, out=0.0):
        a = math.radians(az)
        s, c = math.sin(a), math.cos(a)
        e = 2 / self.pw
        x = math.copysign(abs(s) ** e, s) * (self.X(y) + out)
        z = c and (abs(c) ** e) * ((self.F(y) + out) if c > 0 else (self.B(y) - out))
        return np.array([x, y, z])

    def down(self, az, f):
        return self.belt + (self.hem((az + 180) % 360 - 180) - self.belt) * f

    def trails(self):
        return [dict(name=n, parent=p, cloth="skirt", joints=[self.pt(a, self.down(a, self.cut[0])), self.pt(a, self.down(a, self.cut[1]))], tip=self.pt(a, self.down(a, 1.0))) for n, a, p in self.AZ]

    def weights(self, gw):
        ch = [(n, a, self.down(a, self.cut[0]), self.down(a, self.cut[1])) for n, a, _ in self.AZ]

        def one(p, c):
            n, _, y1, y2 = c
            k = float(xf.sm(y1 + .06, y1 - .06, p[1]))
            h = (y1 - y2) * .6
            u = float(xf.sm(y2 + h, y2 - h, p[1]))
            return k, nw((n + "_1", 1 - u), (n + "_2", u))

        def f(p):
            az = math.degrees(math.atan2(p[0], p[2])) % 360
            v = gw(p)
            i = max([j for j, c in enumerate(ch) if c[1] <= az], default=None)
            if i is None or i == len(ch) - 1:
                a, b, t = (ch[0], ch[0], 0) if i is None else (ch[-1], ch[-1], 0)
            else:
                a, b = ch[i], ch[i + 1]
                t = float(xf.sm(.15, .85, (az - a[1]) / (b[1] - a[1])))
            (k1, w1), (k2, w2) = one(p, a), one(p, b)
            k = k1 * (1 - t) + k2 * t
            return wmix(v, wmix(w1, w2, t), k) if k > 0 else v
        return f

    def cloth(self, gw, col, trim, lining, band=.034, facing=.036, vent=None, cols=11, th=.012, folds=.005, lo=.86, hem_trim=True, seed=1.0):
        """vent: height up to which the back is slit open."""
        w = self.weights(gw)
        K = Sculpt()
        fr = [0, .10, .28, .48, .70, None, 1.0]
        fac = facing if isinstance(facing, (tuple, list)) else (facing, facing)          # her left edge, her right edge
        for s in (1, -1):
            facing = fac[0 if s > 0 else 1]
            g = np.zeros((len(fr), cols, 3))
            for i, f in enumerate(fr):
                for j in range(cols):
                    az = 90.0 * s
                    for _ in range(4):
                        if f is None:          # the band is as wide across a slanting hem as along a level one
                            d_ = 2.5
                            q0, q1 = self.pt(az - d_, self.down(az - d_, 1.0)), self.pt(az + d_, self.down(az + d_, 1.0))
                            sl = abs(q1[1] - q0[1]) / max(math.hypot(q1[0] - q0[0], q1[2] - q0[2]), 1e-4)
                            ff = 1 - band * math.sqrt(1 + min(sl, 1.6) ** 2) / max(self.belt - self.down(az, 1.0), .05)
                        else:
                            ff = f
                        y = self.down(az, ff)
                        e = self.edges(y)[1 if s > 0 else 0]
                        end = 180.0 * s
                        if vent is not None and y < vent:
                            g_ = .001 + .085 * (vent - y)
                            end -= s * math.degrees(math.asin(min(.9, (g_ / self.X(y)) ** (self.pw / 2))))
                        arc = abs(math.radians(end - e)) * self.X(y)
                        t1 = min(.2, facing / arc) if facing else 1 / (cols - 1)
                        t = 0 if j == 0 else t1 + (1 - t1) * ((j - 1) / (cols - 2))
                        az = e + (end - e) * t
                    o = folds * ff ** .7 * math.sin(math.radians(az) * 6 + seed) * (0 if j in (0, 1) else 1)
                    g[i, j] = self.pt(az, y, o)
            m = Sculpt()
            tr = lambda i, j: trim if (hem_trim and i == len(fr) - 2) or (facing and j == 0) else col
            m.sheet(g if s > 0 else g[:, ::-1], tr if s > 0 else (lambda i, j: tr(i, cols - 2 - j)), th, inner=lining, w=w, ref=(0, self.belt - .3, 0))
            K.add(soft.grade(planes(m, .05, 5, seed, .2, 0, .4), lo, 1.03))
        if vent is not None:         # a gusset behind the slit: it opens on shade, not on daylight
            ys = [min(vent + .09, self.belt - .05), (vent + self.down(180, 1.0)) / 2, self.down(180, 1.0) + .018]
            m = Sculpt()
            m.sheet(np.array([[[x * (.022 + .10 * max(vent - y, 0)), y, self.B(y) + .016 + .012 * (1 - abs(x))] for x in (-1, 0, 1)] for y in ys]), dk(lining, .1), .006, w=w, ref=(0, vent, 0))
            K.add(m)
        return K


def scarf(S, st, col, w, n=16, tilt=(), lump=.004, seed=.7, inner=None, lifts=(), vee=()):
    """A wound scarf as one body. st: [(y in front, y behind, half width, front, back)] from inside the opening over the rim and down."""
    # tilt: how far each ring climbs towards his left; neighbours that climb differently read as cloth wound over itself
    R = []
    for k, (yf, yb, x, zf, zb) in enumerate(st):
        q = ring(0, -x, x, zb, zf, n, 2.2)
        t = np.clip((q[:, 2] - zb) / max(zf - zb, 1e-6), 0, 1)
        a = np.arctan2(q[:, 0] / x, (q[:, 2] - (zf + zb) / 2) / ((zf - zb) / 2))
        q[:, 1] = yb + (yf - yb) * t + (tilt[k] if k < len(tilt) else 0) * np.sin(a) + (lifts[k] if k < len(lifts) else 0) * np.sin(a) ** 2          # lifts: a hood hangs to a point behind
        if k < len(vee) and vee[k]:          # the two edges meet in a point in front, as lapels do
            f_ = np.cos(a) > 0
            q[:, 0] = np.where(f_, np.sign(np.sin(a)) * x * ((1 - vee[k]) * np.abs(np.sin(a)) + vee[k] * (1 - np.cos(a))), q[:, 0])
        if 0 < k < len(st) - 1:
            q[:, [0, 2]] *= (1 + lump / x * np.sin(3 * a + seed + k * 1.3))[:, None]
        R.append(q)
        R.append(q)
    m = Sculpt()
    m.shell(R, lambda i, j: (dk(col, .45) if inner is None else inner) if i == 0 else col, w)
    S.add(soft.grade(planes(m, .05, 2, seed, 1.0, .030), .86, 1.06))
    return R


def cowl(S, secs, col, lining, w, sub=2, seed=.4):
    """A hood lying open round the neck, its front edges turned out like lapels and meeting in a point. secs: from the point in front round his left side to the middle behind,
    each [inside, edge at the neck, rim, belly, lower edge] as (x, y, z); the first two strips show the lining."""
    P = np.asarray(secs, float)
    full = np.concatenate([P, P[-2:0:-1] * [-1, 1, 1]])          # closed loop, front point first
    n = len(full)
    Q = []
    for i in range(n):          # rounded between the sections, sharp at the point in front
        p0, p1, p2, p3 = full[i - 1], full[i], full[(i + 1) % n], full[(i + 2) % n]
        if i == 0:
            p0 = p1
        if i == n - 1:
            p3 = p2
        for t in np.arange(sub) / sub:
            Q.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    Q = np.array(Q).transpose(1, 0, 2)
    R = []
    for k in range(5):
        R += [Q[k], Q[k]] if k == 2 else [Q[k]]
    m = Sculpt()
    m.shell(R[::-1], lambda i, j: col if i < 3 else lining, w)
    S.add(soft.grade(planes(m, .06, 3, seed, 1.0, .030), .88, 1.05))


def wrench(S, a, b, r, col, w, face=(0, 0, 1), th=.016, jaw=False):
    """A big spanner from a (the plain end) to b (the ring, its middle). r: outer radius of the ring. jaw: the ring is open at the far side."""
    a, b, face = (np.asarray(q, float) for q in (a, b, face))
    y = xf.unit(b - a)
    x = xf.unit(np.cross(y, face))
    z = np.cross(x, y)
    P = lambda u, v, k: a + x * u + y * v + z * k
    L = np.linalg.norm(b - a)
    m = Sculpt()
    m.shell([np.array([P(sx * r * k, v, sz * t) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]) for v, k, t in ((0, .42, th * .4), (L * .45, .34, th * .4), (L - r * .72, .52, th * .5))], col, w, True, True)
    n = 12
    span = np.linspace(-math.pi / 2 + (0 if not jaw else .0), 2 * math.pi - math.pi / 2, n + 1)
    if jaw:
        span = np.linspace(math.pi / 2 + .62, math.pi / 2 + 2 * math.pi - .62, n + 1)
    R = [np.array([P(math.cos(t) * q, L + math.sin(t) * q, k) for q, k in ((r, th * .5), (r, -th * .5), (r * .52, -th * .5), (r * .52, th * .5))]) for t in span]
    m.shell(R, col, w, jaw, jaw)
    S.add(soft.bevel(m, .0025, 45, .20))


def end(S, rows, wid, col, w, face, th=.014, fold=.006, slit=.05, seed=0.0, lo=.86):
    """A short scarf end: rows [(x, y, z)] down its middle, widths, and the way it faces; two folds, cut straight, one slit."""
    rows = np.asarray(rows, float)
    g = []
    U = (-.5, -.22, .04, .28, .5)
    for i, (p, a) in enumerate(zip(rows, wid)):
        t = xf.unit(rows[min(i + 1, len(rows) - 1)] - rows[max(i - 1, 0)])
        n = xf.unit(np.asarray(face, float) - t * (np.asarray(face, float) @ t))
        s = np.cross(t, n)
        g.append([p + s * a * u * (1 if n[2] > 0 else 1) + n * fold * math.cos(j * 2.1 + i * .7 + seed) for j, u in enumerate(U)])
    g = np.array(g)
    m = Sculpt()
    c = g.mean((0, 1)) - np.asarray(face, float) * .5
    m.sheet(g, col, th, inner=dk(col, .2), ref=c, w=w, top=True, edge=lt(col, .06))
    t = xf.unit(rows[-1] - rows[-2])
    for a, b, k in ((0, 2, 1.0), (2, 4, .92)):
        m.sheet(np.array([g[-1, a:b + 1], g[-1, a:b + 1] + t * slit * k]) + (np.array([0, 0, 0])), col, th, inner=dk(col, .2), ref=c, w=w, edge=lt(col, .06))
    S.add(soft.grade(m, lo, 1.05))
