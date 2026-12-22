"""Shared parts: the four-legged rig with extra chains and a rider's seat, leaves and feathers, light seams, hooves, ice and snow."""
import math
import numpy as np
from chars import xf
from chars.rig import Skel
from chars.sculpt import Sculpt, nw, wmix, dk, lt, mix, lin, rnd, P
from chars.wildlife import Quad, LEGS, SEG, gait, keyed, expand, quad_bones, FPS

SNOW, ICE = lin("#F1F0F7"), lin("#BFE3F2")
CYAN = lin("#5FF4F2")
CYAN_D = lin("#2FC3D6")
E3 = np.eye(3)


class Clean(Sculpt):
    """Bakes like Sculpt, then evens out the shadow inside each facet: crisp painted planes instead of smudges."""
    flat = .8

    def bake(self, **k):
        p, n, c, t, w = super().bake(**k)
        _, _, r, u, _ = super().bake(**dict(k, ao=False))
        i, j = np.asarray(t).reshape(-1), np.asarray(u).reshape(-1)
        assert len(i) == len(j)
        p, n, c, r, w = p[i], n[i], np.array(c)[i], np.array(r)[j], [w[a] for a in i]
        e = np.clip((1 - c[:, 3:]) * 1.25, 0, 1)             # light is not dimmed by the folds it sits in
        c = np.concatenate([c[:, :3] * (1 - e) + r[:, :3] * e, c[:, 3:]], 1).reshape(-1, 3, 4)
        c[..., :3] = c[..., :3] * (1 - self.flat) + c[..., :3].mean(1, keepdims=True) * self.flat
        return p, n, c.reshape(-1, 4), np.arange(len(i)).reshape(-1, 3), w


# ------------------------------------------------------------------ rigs
class Beast(Quad):
    """Quad plus extra bones. extra: [(name, parent, position)] turned by '<name>.yaw/pitch/roll' in the parent's frame.
    seat: rest position of the rider's hips; the bone rides between spine and chest and takes only part of their turn."""
    flex = .975

    def __init__(self, g, extra=(), seat=None):
        super().__init__(g)
        self.base = list(self.names)
        self.extra = [n for n, _, _ in extra]
        for n, p, j in extra:
            self._add(n, p, j)
        self.seat = None if seat is None else np.array(seat, float)
        if seat is not None:
            self._add("seat", "spine", seat)
        self.damp = (.45, .35, .30)      # share of the back's pitch, yaw, roll the rider takes

    def _add(self, n, p, j):
        self.names.append(n)
        self.parent[n], self.J[n], self.R[n] = p, np.array(j, float), np.eye(3)

    def solve(self, P, t, loop):
        full, self.names = self.names, self.base
        F = len(t)
        P = {k: np.array(np.broadcast_to(np.asarray(x, float), (F,))) for k, x in P.items()}
        lim = self.flex + .006
        for i in range(24):          # a planted leg that would lock tilts its cannon towards the body; if that is not enough the body sinks
            c = super().solve(P, t, loop)
            worst = max(float(e.max()) for e, _ in self.ext.values())
            if worst < lim + .004:
                break
            for q, (e, z) in self.ext.items():
                over = np.maximum(e - lim, 0)
                if over.max() > 0:
                    P[q + ".cannon"] = P.get(q + ".cannon", np.zeros(F)) + np.clip(smooth(over, loop, 1) * 90, 0, 5) * np.where(z > 0, 1.0, -1.0)
                    if i > 5:
                        P["hips.y"] = P.get("hips.y", np.zeros(F)) - np.minimum(smooth(over, loop, 2), .02) * self.leg["front"][0][1] * .5
        self.names = full
        v = lambda n: np.broadcast_to(np.asarray(P.get(n, 0.0), float), (F,))
        for n in self.extra:
            c["rot"][n] = xf.ypr(v(n + ".yaw"), v(n + ".pitch"), v(n + ".roll"))
        if self.seat is not None:
            ride(self, c, "spine", "chest", self.seat, self.damp, v("seat.y"), v("seat.pitch"))
        c["reach"] = self.reach
        return c


def fk(sk, c):
    """Global rotation and position of every bone over a clip."""
    F = len(c["t"])
    G, X = {}, {}
    for b in sk.names:
        p = sk.parent[b]
        r = c["rot"].get(b, np.broadcast_to(E3, (F, 3, 3)))
        Rl, tl = sk.local_rest(b)
        t = c["pos"].get(b, np.broadcast_to(tl, (F, 3)))
        if p is None:
            G[b], X[b] = r @ Rl, np.broadcast_to(t, (F, 3))
        else:
            G[b], X[b] = G[p] @ r @ Rl, X[p] + xf.mv(G[p], t)
    return G, X


def smooth(a, loop, k=1):
    for _ in range(k):
        if loop:
            b = np.concatenate([a[-2:-1], a, a[1:2]])
        else:
            b = np.concatenate([a[:1], a, a[-1:]])
        a = (b[:-2] + 2 * b[1:-1] + b[2:]) / 4
    return a


def euler_of(m):
    """yaw, pitch, roll (degrees) of ypr()."""
    return np.degrees(np.arctan2(m[:, 0, 2], m[:, 2, 2])), np.degrees(np.arcsin(np.clip(-m[:, 1, 2], -1, 1))), np.degrees(np.arctan2(m[:, 1, 0], m[:, 1, 1]))


def ride(sk, c, a, b, at, damp, up=0.0, nod=0.0, k=1):
    """Seat: sits on the mean of what bones a and b do to the point, lightly smoothed, turning less than the back does."""
    c["rot"].pop("seat", None)
    c["pos"].pop("seat", None)
    G, X = fk(sk, c)
    pt = lambda q: X[q] + xf.mv(G[q], at - sk.J[q])
    p = smooth((pt(a) + pt(b)) / 2, c["loop"], k)
    p = p + np.stack([0 * p[:, 0], np.broadcast_to(up, p[:, 0].shape), 0 * p[:, 0]], 1)
    y, x, r = euler_of(xf.blend(G[a], G[b], np.full(len(p), .5)))
    y, x, r = (smooth(q, c["loop"], k) for q in (y, x, r))
    R = xf.ypr(y * damp[1], x * damp[0] + nod, r * damp[2])
    q = sk.parent["seat"]
    c["rot"]["seat"] = xf.T(G[q]) @ R
    c["pos"]["seat"] = xf.mv(xf.T(G[q]), p - X[q])


def chain(name, n, parent, a, d, l):
    """Bones for a loose part: name_1..n from a along d (list of directions or one), each l long."""
    out, p, q = [], parent, np.array(a, float)
    for i in range(n):
        b = "%s_%d" % (name, i + 1)
        out.append((b, p, q.copy()))
        u = xf.unit(np.array(d[i] if np.ndim(d) == 2 else d, float))
        q = q + u * (l[i] if np.ndim(l) else l)
        p = b
    return out


def sway(C, names, kv, ph=0.0, lag=.12, h=1):
    """Small travelling motion for a chain. kv: {'yaw': (amp first, amp last)}; every bone a little later than the one before."""
    o = {}
    for i, n in enumerate(names):
        for k, (a0, a1) in kv.items():
            o["%s.%s" % (n, k)] = (a0 + (a1 - a0) * i / max(1, len(names) - 1)) * C(ph + i * lag, h)
    return o


# ------------------------------------------------------------------ surfaces
def skin(S, clay, tris, res, col, sym=True, soft=None, planar=0.0, drop=None, w=None):
    """Adds the reduced clay to the sculpt. col(centre, normal) -> colour or (colour, emission). drop(centre, normal): leave out."""
    V, T = clay.skin(tris, res, sym, planar)
    W = clay.weights(V, soft) if w is None else [w(p) if callable(w) else w for p in V]
    b = S.mark()
    for p, q in zip(V, W):
        S.add_v([p], q)
    for t in T:
        p = V[list(t)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        l = np.linalg.norm(n)
        if l < 1e-12:
            continue
        ctr = p.mean(0)
        if drop is not None and drop(ctr, n / l):
            continue
        c = col(ctr, n / l)
        e = 0.0
        if isinstance(c, tuple):
            c, e = c
        S.add_f([b + i for i in t], c, 0, e)
    return V, T


def leaf(S, base, d, l, wd, out, col, w, ridge=.16, col2=None, curl=0.0, wide=.42, root=.62, back=True, tip=None, em=0.0, sink=0.0, bend=0.0):
    """Angular lock or small feather: two painted halves meeting in a ridge, ending in a point. curl lifts the tip, sink buries the root."""
    t = xf.unit(np.asarray(d, float))
    o = np.asarray(out, float)
    o = xf.unit(o - t * (o @ t))
    s = np.cross(t, o)
    b = np.asarray(base, float) - o * sink
    m = b + t * l * wide + o * (sink + curl * l * .25) + s * bend * l * .5
    e = b + t * l + o * (sink + curl * l) + s * bend * l
    h = wd / 2
    v = [b - s * h * root, b + o * ridge * wd * .6, b + s * h * root, m - s * h, m + o * ridge * wd, m + s * h, e]
    i = S.add_v(v, w)
    c2 = dk(col, .16) if col2 is None else col2
    ct = (col, c2) if tip is None else (tip, dk(tip, .12))
    F = [((0, 1, 4, 3), col), ((1, 2, 5, 4), c2), ((3, 4, 6), ct[0]), ((4, 5, 6), ct[1])]
    _face(S, i, v, F, o, em)
    if back:
        _face(S, i, v, [((0, 3, 5, 2), dk(col, .3)), ((3, 6, 5), dk(ct[0], .3))], -o, em)
    return i


def blade(S, pts, wid, out, cols, w, ridge=.10, back=True, em=0.0, cols2=None, sharp=True, skew=0.0, under=None, glow=None):
    """Long feather or ribbon along pts with a raised quill. wid per point (last is the tip). cols per span. w: dict or list per point.
    skew moves the widest side: feathers have a narrow leading vane. glow: emission of the underside when it differs."""
    p = np.asarray(pts, float)
    n = len(p)
    o_ = np.asarray(out, float)
    v, ws = [], []
    for i in range(n):
        t = xf.unit(p[min(i + 1, n - 1)] - p[max(i - 1, 0)])
        o = o_ if o_.ndim == 1 else o_[i]
        o = xf.unit(o - t * (o @ t))
        s = np.cross(t, o)
        h = wid[i] / 2
        wi = w[i] if isinstance(w, list) else w
        if i == n - 1 and sharp:
            v.append(p[i])
            ws.append(wi)
        else:
            v += [p[i] - s * h * (1 - skew), p[i] + o * ridge * wid[i], p[i] + s * h * (1 + skew)]
            ws += [wi] * 3
    i0 = S.mark()
    for q, x in zip(v, ws):
        S.add_v([q], x)
    c = lambda i: cols[min(i, len(cols) - 1)] if isinstance(cols, list) else cols
    c2 = lambda i: (cols2[min(i, len(cols2) - 1)] if isinstance(cols2, list) else cols2) if cols2 is not None else dk(c(i), .10)
    ee = lambda i: em[min(i, len(em) - 1)] if isinstance(em, list) else em
    for i in range(n - 1):
        a, b = 3 * i, 3 * (i + 1)
        o = o_ if o_.ndim == 1 else o_[i]
        if i == n - 2 and sharp:
            f = [((a, a + 1, b), c(i)), ((a + 1, a + 2, b), c2(i))]
            g = [((a, a + 2, b), None)]
        else:
            f = [((a, a + 1, b + 1, b), c(i)), ((a + 1, a + 2, b + 2, b + 1), c2(i))]
            g = [((a, a + 2, b + 2, b), None)]
        _face(S, i0, v, f, o, ee(i))
        if back:
            u = dk(c(i), .22) if under is None else (under[min(i, len(under) - 1)] if isinstance(under, list) else under)
            _face(S, i0, v, [(q, u) for q, _ in g], -np.asarray(o), ee(i) if glow is None else glow)
    return i0


def _face(S, i0, v, F, o, em=0.0):
    for q, c in F:
        p = [v[k] for k in q]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if len(p) == 4:
            n = n + np.cross(p[2] - p[0], p[3] - p[0])
        q = q if n @ o > 0 else q[::-1]
        S.add_f([i0 + k for k in q], c, 0, em)


def seam(S, clay, pts, wd, col, w, em=.95, lift=.006, ray=(1, 0, 0), step=.06, taper=True, mirror=False):
    """Crack of light on the clay: pts are seen along `ray` (projected from outside along -ray)."""
    r = xf.unit(np.array(ray, float))
    P_ = [np.array(pts[0], float)]
    cor = [0]
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        k = max(1, int(round(np.linalg.norm(b - a) / step)))
        P_ += [a + (b - a) * (i + 1) / k for i in range(k)]
    P_ = np.array(P_)
    n = len(P_)
    L, R, N = [], [], []
    for i in range(n):
        d0 = xf.unit(P_[i] - P_[i - 1]) if i else xf.unit(P_[1] - P_[0])
        d1 = xf.unit(P_[i + 1] - P_[i]) if i < n - 1 else d0
        m = xf.unit(d0 + d1)
        s = xf.unit(np.cross(m, r))
        k = wd / 2 / max(.5, abs(s @ xf.unit(np.cross(d0, r))))
        if taper:
            k *= .35 + .65 * min(1.0, 4 * min(i, n - 1 - i) / n)
        out = []
        for sg in (1, -1):
            h, nn = clay.cast(P_[i] + s * k * sg + r * 1.2, -r)
            out.append((h + nn * lift, nn))
        L.append(out[0][0])
        R.append(out[1][0])
        N.append(out[0][1] + out[1][1])
    for sg in ((1, -1) if mirror else (1,)):
        M = np.array([sg, 1, 1])
        q = np.concatenate([np.array(L) * M, np.array(R) * M])
        wt = clay.weights(q) if w is None else [w] * len(q)
        i0 = S.mark()
        for p, x in zip(q, wt):
            S.add_v([p], x)
        for i in range(n - 1):
            f = [i, i + 1, n + i + 1, n + i]
            nn = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]])
            f = f if nn @ (N[i] * M) > 0 else f[::-1]
            S.add_f([i0 + k for k in f], col, 0, em)


def lashes(S, clay, seeds, d, l, wd, col, w=None, rg=None, sink=.02, curl=.06, ridge=.16, jit=.12, back=True, tip=None, out=0.0, em=0.0):
    """Rows of leaves on the clay. seeds: points near the surface; d(p, n) direction; l, wd, col may be f(p)."""
    P_, N = clay.onto(seeds)
    W = clay.weights(P_) if w is None else [w(p) if callable(w) else w for p in P_]
    for p, n, x in zip(P_, N, W):
        t = xf.unit(np.asarray(d(p, n), float))
        t = xf.unit(t - n * (t @ n) + n * out)
        f = lambda q: q(p) if callable(q) else q
        j = 1 + (rg.uniform(-jit, jit) if rg is not None else 0)
        nn = n + (rg.uniform(-jit, jit, 3) if rg is not None else 0)
        leaf(S, p, t, f(l) * j, f(wd) * (2 - j), nn, f(col), x, ridge, sink=sink, curl=curl, back=back, tip=f(tip) if tip is not None else None, em=em)


# ------------------------------------------------------------------ props that grow on them
def hoof(S, j, w, size, h, col, cuff, back=.55):
    """Cloven hoof under fetlock j: two wedges, a dewclaw each and a fetlock cuff above."""
    for d in (1, -1):
        x = j[0] + d * size * .40
        sz = size * .40
        zf, zb = j[2] + size * 1.15, j[2] - size * back
        m = Sculpt()
        lo = np.array([[x - sz, 0, zb], [x + sz, 0, zb], [x + sz * 1.15, 0, j[2] + size * .55], [x - d * sz * .25, 0, zf], [x - sz * 1.15, 0, j[2] + size * .55]])
        up = np.array([[x - sz * .8, h * .62, zb + size * .06], [x + sz * .8, h * .62, zb + size * .06], [x + sz * .85, h * .60, j[2] + size * .30], [x - d * sz * .2, h * .52, j[2] + size * .66], [x - sz * .85, h * .60, j[2] + size * .30]])
        m.shell([lo, up], col, w, True, True)
        S.add(m)


def branch(S, pts, rad, col, w, n=5, snow=0.0, ice=(), rg=None, seed=0, tipcol=None):
    """Angular antler piece; snow lies on the parts that are not too steep. ice: [(t along, length)] hanging below."""
    p = np.asarray(pts, float)
    m = len(p)
    cs = [col if tipcol is None else mix(col, tipcol, (i / (m - 1)) ** 1.5) for i in range(m)]
    S.pole(p, [(r, r * .86) for r in rad], cs, n, w, phase=seed % 2 * .5)
    if snow:
        for i in range(m - 1):
            a, b = p[i], p[i + 1]
            d = b - a
            L = np.linalg.norm(d)
            u = d / L
            if abs(u[1]) > .90:
                continue
            up = xf.unit(np.array([0, 1.0, 0]) - u * u[1])
            sd = np.cross(u, up)
            k = max(1, int(round(L / (snow * 3.2))))
            r = lambda t: rad[i] + (rad[i + 1] - rad[i]) * t
            st = []
            e0, e1 = (0 if i else .12), (1 if i < m - 2 else .9)
            for q in range(k + 1):
                t = e0 + (e1 - e0) * q / k
                hh = snow * (rg.uniform(.55, 1.15)) * (1 - .55 * abs(u[1]))
                ww = max(r(t) * .95, snow * .35) * rg.uniform(.85, 1.1)
                c = a + d * t + up * r(t) * .55
                if (i == m - 2 and q == k) or (i == 0 and q == 0):
                    hh, ww = hh * .5, ww * .55
                st.append((c - sd * ww, c + up * (r(t) * .35 + hh), c + sd * ww))
            i0 = S.mark()
            for s_ in st:
                S.add_v(np.array(s_), w)
            v = [x for s_ in st for x in s_]
            for q in range(k):
                a_, b_ = 3 * q, 3 * q + 3
                _face(S, i0, v, [((a_, a_ + 1, b_ + 1, b_), SNOW)], up - sd)
                _face(S, i0, v, [((a_ + 1, a_ + 2, b_ + 2, b_ + 1), SNOW)], up + sd)
            _face(S, i0, v, [((0, 1, 2), SNOW)], -u)
            z = 3 * k
            _face(S, i0, v, [((z, z + 1, z + 2), SNOW)], u)
    for t, l in ice:
        t = t * (m - 1)
        i = min(int(t), m - 2)
        c = p[i] + (p[i + 1] - p[i]) * (t - i) - np.array([0, rad[i] * .5, 0])
        icicle(S, c, l, w)


def icicle(S, c, l, w, r=None, col=ICE, em=0.0):
    r = r or l * .11
    a = np.arange(3) * 2 * math.pi / 3 + c[0] * 7
    i = S.add_v([np.array(c) + [math.cos(x) * r, 0, math.sin(x) * r] for x in a] + [np.array(c) - [0, l, 0]], w)
    v = [S.v[i + k] for k in range(4)]
    for k in range(3):
        q = (k, (k + 1) % 3, 3)
        ctr = np.mean([v[x] for x in q], 0) - np.array(c)
        _face(S, i, v, [(q, mix(col, SNOW, .35 * k))], ctr * [1, 0, 1], em)


def eye(S, c, n, size, w, iris, rim=lin("#23242E"), em=.9, tilt=12.0, slit=0.0, sides=(1, -1), pupil=None, high=.55):
    """Almond eye as three stacked facets: dark rim, glowing iris, optional pupil. c, n for the left side."""
    for s in sides:
        o = xf.unit(np.array(n, float) * [s, 1, 1])
        u = xf.unit(np.cross([0, 1.0, 0], o)) * s          # points forward-ish/outward consistently on both sides
        v = np.cross(o, u) * s
        a = math.radians(tilt)
        u, v = u * math.cos(a) - v * math.sin(a), v * math.cos(a) + u * math.sin(a)
        c_ = np.array(c, float) * [s, 1, 1]

        def poly(k, lift, col, e, h=high):
            q = [(-1.0, .02), (-.35, h), (.4, h * .85), (1.0, -.10), (.35, -h * .8), (-.45, -h * .7)]
            p = [c_ + o * lift * size + u * x * size * k + v * y * size * k for x, y in q]
            i = S.add_v(p, w)
            _face(S, i, p, [(tuple(range(6)), col)], o, e)
        poly(1.25, .04, rim, 0)
        poly(.86, .10, iris, em)
        if pupil is not None:
            p = [c_ + o * .16 * size + u * x * size + v * y * size for x, y in ((-.22, 0), (0, high * .75), (.22, 0), (0, -high * .7))]
            i = S.add_v(p, w)
            _face(S, i, p, [((0, 1, 2, 3), pupil)], o)


def ear(S, j, d, l, wd, face, col, inn, w, cup=.35):
    """Cupped leaf-shaped ear. face: direction the opening looks."""
    d = xf.unit(np.array(d, float))
    f = np.array(face, float)
    f = xf.unit(f - d * (f @ d))
    s = np.cross(d, f)
    j = np.array(j, float)
    v = [j - s * wd * .32, j + s * wd * .32, j + d * l * .42 - s * wd * .5 + f * wd * .10, j + d * l * .42 + s * wd * .5 + f * wd * .10, j + d * l, j + d * l * .40 - f * wd * cup, j - f * wd * cup * .6]
    i = S.add_v(v, w)
    _face(S, i, v, [((0, 2, 5, 6), inn), ((6, 5, 3, 1), dk(inn, .12)), ((2, 4, 5), inn), ((5, 4, 3), dk(inn, .12))], f)
    o = [((0, 2, 5, 6), col), ((6, 5, 3, 1), dk(col, .10)), ((2, 4, 5), col), ((5, 4, 3), dk(col, .10))]
    for q, c in o:     # outer shell a little behind the inner one
        k = S.add_v([np.array(v[a]) - f * wd * (.16 if a in (5, 6) else .02) for a in q], w)
        p = [S.v[k + a] for a in range(len(q))]
        _face(S, k, p, [(tuple(range(len(q))), c)], -f)
    return i


# ------------------------------------------------------------------ rigs without legs
class Free(Skel):
    """Bones [(name, parent, position)] turned directly: curves '<bone>.yaw/pitch/roll' (degrees), '.x/.y/.z' (metres from rest), '.s' (scale)."""

    def __init__(self, bones):
        super().__init__([(n, p) for n, p, _ in bones], {n: j for n, _, j in bones})

    def pose(self, P, t, loop):
        F = len(t)
        v = lambda n: np.array(np.broadcast_to(np.asarray(P.get(n, 0.0), float), (F,)))
        bad = {k.rsplit(".", 1)[0] for k in P} - set(self.names)
        assert not bad, bad
        rot, pos, sc = {}, {}, {}
        for b in self.names:
            rot[b] = xf.ypr(v(b + ".yaw"), v(b + ".pitch"), v(b + ".roll"))
            if any(b + a in P for a in (".x", ".y", ".z")):
                pos[b] = self.local_rest(b)[1] + np.stack([v(b + ".x"), v(b + ".y"), v(b + ".z")], 1)
            if b + ".s" in P:
                sc[b] = np.repeat(np.maximum(v(b + ".s"), .01)[:, None], 3, 1)
        return dict(t=t, rot=rot, pos=pos, scale=sc, loop=loop)

    def clip(self, T, loop, f=None, keys=(), base=None, fps=FPS):
        """f(p, C) -> curves added to the keyed ones. p runs 0..1, C(phase, harmonic) is a cosine that closes with the loop."""
        t = np.minimum(np.arange(int(math.ceil(T * fps - 1e-6)) + 1) / fps, T)
        P = {k: np.full(len(t), float(x)) for k, x in (base or {}).items()}
        for n in {n for _, d in keys for n in d}:
            kv = [(a, d[n]) for a, d in keys if n in d]
            if kv[0][0] > 1e-6:
                kv = [(0, (base or {}).get(n, 0))] + kv
            if loop and kv[-1][0] < T - 1e-6:
                kv.append((T, kv[0][1]))
            elif loop:
                kv[-1] = (T, kv[0][1])
            P[n] = xf.pchip([a for a, _ in kv], [b for _, b in kv], t, loop)
        if f:
            p = t / T
            for k, x in f(p, lambda ph, h=1: np.cos(2 * np.pi * h * (p - ph))).items():
                P[k] = P.get(k, 0) + x
        return self.pose(P, t, loop)


class Giant(Skel):
    """Two-legged rig. Legs upper_leg / lower_leg / foot are placed by IK from where the foot stands; every other bone is turned directly and
    may also be moved ('.x .y .z' in its parent's frame). toe: how far the front edge of the sole lies ahead of the ankle; it is the point the foot
    rolls over. knee: +1 bends forward, -1 backward."""

    def __init__(self, bones, toe, knee=1.0, lim=.985, sole=None):
        super().__init__([(n, p) for n, p, _ in bones], {n: j for n, _, j in bones})
        self.toe, self.knee, self.lim, self.sole = toe, knee, lim, sole or 1.6 * toe          # sole: its whole length

    def solve(self, P, t, loop):
        F = len(t)
        P = {k: np.array(np.broadcast_to(np.asarray(x, float), (F,))) for k, x in P.items()}
        bad = {k.rsplit(".", 1)[0] for k in P} - set(self.names)
        assert not bad, bad
        for _ in range(16):          # a leg that would lock lets the hips sink
            c, over = self._solve(P, t, loop)
            if over.max() < .003:
                break
            P["hips.y"] = P.get("hips.y", np.zeros(F)) - smooth(over, loop, 2) * self.J["upper_leg_l"][1] * .7
        c["reach"] = self.lim + float(over.max())
        return c

    def _solve(self, P, t, loop):
        F = len(t)
        v = lambda n: P[n] if n in P else np.zeros(F)
        R3 = lambda n: xf.ypr(v(n + ".yaw"), v(n + ".pitch"), v(n + ".roll"))
        mv3 = lambda n: np.stack([v(n + ".x"), v(n + ".y"), v(n + ".z")], 1)
        J, rot, pos, sc = self.J, {}, {}, {}
        G, X = {}, {}
        for b in self.names:
            if b[:-2] in ("upper_leg", "lower_leg", "foot"):
                continue
            p = self.parent[b]
            rot[b] = R3(b)
            o = mv3(b)
            if p is None:
                G[b], X[b] = rot[b], J[b] + o
            else:
                G[b], X[b] = G[p] @ rot[b], X[p] + xf.mv(G[p], J[b] - J[p] + o)
            if b == "hips" or np.abs(o).max() > 0:
                pos[b] = self.local_rest(b)[1] + o
            if b + ".s" in P:
                sc[b] = np.repeat(np.maximum(v(b + ".s"), .01)[:, None], 3, 1)
        over = np.zeros(F)
        for s, k in ((1, "l"), (-1, "r")):
            u, l, f = ("%s_%s" % (n, k) for n in ("upper_leg", "lower_leg", "foot"))
            h = J[f][1]
            Rf = xf.ypr(v(f + ".yaw"), v(f + ".pitch"), v(f + ".roll"))
            tl = np.array([0, -h, self.toe])
            foot = J[f] + tl + np.stack([s * v(f + ".x"), v(f + ".y"), v(f + ".z")], 1) - xf.mv(Rf, tl)
            root = X["hips"] + xf.mv(G["hips"], J[u] - J["hips"])
            a, b = np.linalg.norm(J[l] - J[u]), np.linalg.norm(J[f] - J[l])
            d = foot - root
            n = np.linalg.norm(d, axis=1)
            e = n / (a + b)
            lifted = xf.sm(.0, .06 * J[u][1], v(f + ".y"))
            foot = root + d * (1 + lifted * (np.minimum(self.lim * (a + b) / n, 1) - 1))[:, None]        # in the air it simply does not reach that far
            over = np.maximum(over, np.maximum(e - self.lim, 0) * (1 - lifted))
            pole = xf.mv(G["hips"], np.array([0, 0, self.knee])) + np.stack([s * v(l + ".out"), 0 * n, 0 * n], 1)
            from chars.pose import two_bone
            q, w, _, _ = two_bone(root, foot, a, b, pole, .9995)
            U, L = xf.between(xf.unit(J[l] - J[u]), q), xf.between(xf.unit(J[f] - J[l]), w)
            rot[u], rot[l], rot[f] = xf.T(G["hips"]) @ U, xf.T(U) @ L, xf.T(L) @ Rf
        return dict(t=t, rot={b: rot[b] for b in self.names}, pos=pos, scale=sc, loop=loop), over

    def clip(self, T, loop, f=None, keys=(), base=None):
        t = np.minimum(np.arange(int(math.ceil(T * FPS - 1e-6)) + 1) / FPS, T)
        P = {k: np.full(len(t), float(x)) for k, x in (base or {}).items()}
        for n in {n for _, d in keys for n in d}:
            kv = [(a, d[n]) for a, d in keys if n in d]
            if kv[0][0] > 1e-6:
                kv = [(0, (base or {}).get(n, 0))] + kv
            if loop and kv[-1][0] < T - 1e-6:
                kv.append((T, kv[0][1]))
            elif loop:
                kv[-1] = (T, kv[0][1])
            P[n] = xf.pchip([a for a, _ in kv], [b for _, b in kv], t, loop)
        if f:
            p = t / T
            for k, x in f(p, lambda ph, h=1: np.cos(2 * np.pi * h * (p - ph))).items():
                P[k] = P.get(k, 0) + x
        return self.solve(P, t, loop)

    def gait(self, speed, N, duty, lift, body, base=None, mid=0.0, strike=-8.0, push=34.0, swing=26.0, wide=0.0, fps=FPS, back=(.5, .35), arc=1.2):
        """back: share of the ground's speed the foot already has when it leaves and when it lands. Left foot lands at phase 0, the right one half a turn later."""
        p = np.arange(N + 1) / N
        T = N / fps
        P = dict(base or {})
        d = round(duty * N) / N
        for i, k in enumerate("lr"):
            q = np.mod(p - .5 * i + 1e-6, 1.0)
            on = q <= d + 1e-5
            a, u = np.clip(q / d, 0, 1), np.clip((q - d) / (1 - d), 0, 1)
            half = speed * T * d / 2
            z0, z1, Ts = mid + half, mid - half, T * (1 - d)
            h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
            zs = h00 * z1 + h10 * (-speed * Ts * back[0]) + (1 - h00) * z0 + (u ** 3 - u ** 2) * (-speed * Ts * back[1])
            n = "foot_" + k
            P[n + ".z"] = np.where(on, z0 + (z1 - z0) * a, zs)
            P[n + ".y"] = np.where(on, 0, np.maximum(lift * np.maximum(np.sin(np.pi * u ** .8), 0) ** arc, .003 * lift))
            P[n + ".pitch"] = np.where(on, xf.pchip([0, .58, 1], [0, 0, push], a), xf.pchip([0, .3, .75, 1], [push, push * .9 + swing * .3, strike, 0], u))
            P[n + ".y"] = P[n + ".y"] + self.sole * np.sin(np.radians(np.maximum(-P[n + ".pitch"], 0)))           # the heel leads, above the ground
            P[n + ".x"] = np.where(on, 0, wide * np.sin(np.pi * u))
        for k, x in body(p, lambda ph, h=1: np.cos(2 * np.pi * h * (p - ph))).items():
            P[k] = P.get(k, 0) + x
        return self.solve(P, p * T, True)
