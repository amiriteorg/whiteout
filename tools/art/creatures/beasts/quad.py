"""Four-legged animals from forms: the rig that follows from the masses, and the parts a mass cannot give: ears, eyes, nose, toes, locks of fur."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .kit import Beast, LEGS, leaf, _face, xf, lin, mix, dk, lt, rnd, Sculpt  # noqa: F401
from .motion import Mover  # noqa: F401
from .form import Form, Coat, dress, ramp, blendc, relief  # noqa: F401

Q = np.array


section = lambda R, H, mid=0.0: [[(x * H, y * H, (r[0] - mid) * H) for x, y in r[1:]] for r in R]      # rows of (z, (x, y), ...) in shares -> rings for loft()


def part(form, *zones, drop=()):
    """The masses of some zones only."""
    f = Form(form.name, form.soft)
    f.p = [m for m in form.p if m.zone in zones and m.name not in drop]
    f.scale, f.knee = form.scale, form.knee
    return f


class Four(Beast):
    """Its paws are as long as they were modelled: heel and toes stay out of the snow."""

    def paw_pts(self, e):
        h = self.leg[e][3][1]
        return [Q([0, -h, z]) for z in (self.sole[e][0], self.g[e + "_toe"], self.sole[e][1])]


def rig(form, head, jaw, ears, neck=None, extra=(), seat=None, tail=None, joints=None, cls=None):
    """Bones at the middles of the masses. head, jaw, ears: positions in metres. tail: three points, else the nodes 0, 1, 2 of the tail."""
    t = form["torso"]
    f, h = form["front"], form["hind"]
    fp, hp = form["front_paw"], form["hind_paw"]
    T = [form["tail"][i, :3] for i in range(3)] if tail is None else tail
    g = dict(hips=t[0, :3], spine=t[1, :3], chest=t[2, :3], neck=form["neck"][0, :3] if neck is None else neck, head=head, jaw=jaw, ear=ears, tail=T,
             front=[(z, y) for y, z in f[:4, 1:3]], front_x=float(f[2, 0]), front_toe=float(fp[2] + .97 * fp[5] - f[3, 2]),
             hind=[(z, y) for y, z in h[:4, 1:3]], hind_x=float(h[2, 0]), hind_toe=float(hp[2] + .97 * hp[5] - h[3, 2]))
    g.update(joints or {})
    for e, q in (("front", fp), ("hind", hp)):
        g[e + "_toe"] = float(q[2] + .97 * q[5] - g[e][3][0])
    sk = (cls or Four)(g, extra, seat)
    sk.sole = {e: (float(q[2] - .95 * q[5] - g[e][3][0]), float(q[2] + 1.10 * q[5] - g[e][3][0])) for e, q in (("front", fp), ("hind", hp))}
    return sk


def tuck(z0, z1, y, k=.80):
    """For hide(): the skin narrows towards the line at height y in front of z0, so that it ends well inside a face laid over it."""
    def f(V):
        t = (xf.sm(z0, z1, V[:, 2]) * (1 - k))[:, None]
        return V - (V - Q([0, y, 0])) * t * [1, 1, 0]
    return f


def hide(S, form, tris, res, paint, dense=None, sole=.018, crisp=.35, relax=6, sink=None, light=.30):
    """The one continuous skin. The soles are pressed flat onto the ground and belong to the foot alone."""
    V, T = form.skin(tris, res, dense, relax)
    H = form.scale
    feet = np.concatenate([[(m.n[2] - m.n[5], m.n[2] + m.n[5])] for m in form.p if m.leg and m.egg]) if any(m.leg and m.egg for m in form.p) else []
    low = V[:, 1] < sole * H
    for a, b in feet:
        k = low & (V[:, 2] > a - .02 * H) & (V[:, 2] < b + .02 * H)
        V[k, 1] = 0
    W = form.weights(V)
    if sink is not None:
        V = sink(V)
    for i in np.nonzero(V[:, 1] == 0)[0]:
        e = min((m for m in form.p if m.leg and m.egg), key=lambda m: abs(m.n[2] - V[i, 2]))
        W[i] = {"%s_foot_%s" % (e.leg, "l" if V[i, 0] > 0 else "r"): 1.0}
    dress(S, form, V, T, paint, crisp, lambda _: W, light=light)
    return Net(V, T)


class Net:
    """The finished skin, to lay things on."""

    def __init__(self, V, T):
        self.V, self.T = np.zeros((0, 3)), []
        self.join(np.asarray(V, float), [tuple(t) for t in T])

    def join(self, V, T):
        self.V, self.T = np.concatenate([self.V, V]), self.T + [tuple(i + len(self.V) for i in t) for t in T]
        self.t = BVHTree.FromPolygons([Vector(v) for v in self.V], self.T, all_triangles=True)

    def ray(self, o, d):
        h = self.t.ray_cast(Vector(o), Vector(xf.unit(Q(d, float))))
        return None if h[0] is None else (Q(h[0]), Q(h[1]))

    def near(self, p):
        h = self.t.find_nearest(Vector(p))
        return Q(h[0]), Q(h[1])


def loft(S, rings, paint, w, net=None, crisp=.6, front=True, rear=False):
    """A symmetric piece from cross-sections, for what must be drawn exactly: muzzles, jaws. rings: from the nose backwards, each a list of (x, y, z) in metres
    down the left half, the first and the last on the middle. paint(P, N) as in dress. w: weights, or one per ring."""
    R = [Q(r, float) for r in rings]
    k = len(R[0])
    full = [np.concatenate([r, r[-2:0:-1] * [-1, 1, 1]]) for r in R]
    m = 2 * k - 2
    V = np.concatenate(full)
    mid = Q([r.mean(0) for r in full])
    T = []

    def put(a, b, c, o):
        n = np.cross(V[b] - V[a], V[c] - V[a])
        T.append((a, b, c) if n @ o > 0 else (a, c, b))
    for i in range(len(R) - 1):
        for j in range(m):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
            o = V[[a, b, c, d]].mean(0) - (mid[i] + mid[i + 1]) / 2
            if (j < k - 1):                                                 # the same cut on both sides
                put(a, b, c, o), put(a, c, d, o)
            else:
                put(a, b, d, o), put(b, c, d, o)
    for on, i, o in ((front, 0, Q([0, 0, 1.0])), (rear, len(R) - 1, Q([0, 0, -1.0]))):
        if on:
            for j in range(k - 2):
                put(i * m + 0, i * m + j + 1, i * m + j + 2, o), put(i * m + 0, i * m + m - 1 - j, i * m + (m - 2 - j), o)
    t = Q(T)
    fn = xf.unit(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]))
    N = np.zeros_like(V)
    for q in range(3):
        np.add.at(N, t[:, q], fn)
    A, B = paint(V, xf.unit(N)) * relief(xf.unit(N), .15), paint(V[t].mean(1), fn) * relief(fn, .39)
    A, B = np.clip(A, 0, 1), np.clip(B, 0, 1)
    i0 = S.mark()
    for i in range(len(R)):
        S.add_v(full[i], w[i] if isinstance(w, list) else w)
    for f, c in zip(T, B):
        S.add_f([i0 + i for i in f], A[list(f)] * (1 - crisp) + c * crisp)
    if net is not None:
        net.join(V, T)
    return V, T


def lay(S, net, c, n, pts, col, w, lift, u=None, dome=0.0, em=0.0):
    """A flat shape pressed onto the skin round c, seen along -n. pts: (u, v) in metres. col: one, or one per corner. dome: how far its middle swells."""
    n = xf.unit(Q(n, float))
    u = xf.unit(np.cross([0, 1.0, 0], n)) if u is None else u
    v = np.cross(n, u)
    P = []
    for a, b in pts:
        q = c + u * a + v * b
        h = net.ray(q + n * .3, -n)
        q = q if h is None or np.linalg.norm(h[0] - q) > .5 * np.ptp(Q(pts)) + .02 else h[0]
        P.append(q)
    m = np.mean(P, 0)
    P = [p + n * lift for p in P]
    top = m + n * (lift + dome)
    i = S.add_v([top] + P, w)
    k = len(P)
    cs = col if isinstance(col, list) else [col] * k
    mid = np.mean(cs, 0)
    for a in range(k):
        b = (a + 1) % k
        f = (0, 1 + a, 1 + b)
        r = [S.v[i + x] for x in f]
        if np.cross(r[1] - r[0], r[2] - r[0]) @ n < 0:
            S.add_f([i, i + 1 + b, i + 1 + a], [mid, cs[b], cs[a]], 0, em)
        else:
            S.add_f([i, i + 1 + a, i + 1 + b], [mid, cs[a], cs[b]], 0, em)
    return m


def ring(r, k=8, sy=1.0, ph=0.0):
    a = (np.arange(k) + ph) * 2 * np.pi / k
    return [(np.cos(x) * r, np.sin(x) * r * sy) for x in a]


def eyes(S, net, at, n, half, high, slant, iris, rim, w=None, pupil=lin("#121015"), glint=lin("#F6F2EC"), em=0.0, round_=.62, lid=.55, gaze=(0, 0), tail=0.0, catch=.17, sink=.35, slit=1.0, brow=1.38, shape=None):
    """An almond with a dark rim, a flat card on the skin. at, n: the left eye's place and the way it looks; half, high: half its length and height, slant: degrees the
    outer corner stands higher; round_: the iris as a share of the half length; lid: how much of it the upper lid leaves open; tail: how far the rim is drawn out behind;
    sink: how deep the card lies in the skin (0: over its highest place, 1: at its middle); slit: width of the pupil against its height."""
    w = w or {"head": 1.0}
    shape = shape or [(1.0 + tail, .05), (.50, .80), (-.30, .90), (-1.0, -.12), (-.40, -.74), (.50, -.70)]
    for s in (1, -1):
        M = Q([s, 1.0, 1.0])
        nn = xf.unit(Q(n, float) * M)
        c = Q(at, float) * M
        h = net.ray(c + nn * half * 8, -nn)
        c = c if h is None else h[0]
        out = xf.unit(np.cross([0, 1.0, 0], nn)) * s                       # towards the outer corner
        a = np.radians(slant)
        up = np.cross(nn, out) * s
        u = xf.unit(out * np.cos(a) + up * np.sin(a))
        v = np.cross(nn, u) * s
        hits = [net.ray(c + u * x * half + v * y * high + nn * half * 6, -nn) for x, y in shape]
        hs = [(q[0] - c) @ nn for q in hits if q is not None]
        base = max(0.0, max(hs)) * (1 - sink) if hs else 0.0

        def card(pts, col, lift, e=0.0):
            P = [c + u * x + v * y + nn * (base + lift * half) for x, y in pts]
            i = S.add_v(P, w)
            _face(S, i, P, [((0, k, k + 1), col) for k in range(1, len(P) - 1)], nn, e)
        card([(x * half * 1.16, (y * brow + .06) * high) for x, y in shape], rim, .03)
        r = half * round_
        lim = lambda x: high * np.sqrt(max(0.0, 1 - min(1.0, abs(x) / half) ** 2))
        cut = lambda pts: [(x, float(np.clip(y, -lim(x) * .80, lim(x) * lid * 1.5))) for x, y in pts]
        gx, gy = gaze[0] * half, gaze[1] * half
        card(cut([(x + gx, y + gy) for x, y in ring(r, 8)]), iris, .09, em)
        if pupil is not None:
            card(cut([(x * slit + gx, y + gy) for x, y in ring(r * .52, 6)]), pupil, .14)
        card([(x - .20 * half * s + gx, y + .34 * high + gy) for x, y in ring(half * catch, 4)], glint, .19)


def ear(S, k, inner, outer, tip, back, col, inn, rim=None, belly=(.10, .16), deep=.35, w=None, bend=.5, edge=.24, full=.62):
    """A cupped ear. inner, outer: where its front edge meets the skull; tip; back: how far its shell stands out behind (a vector), all for the left side.
    belly: how far the two edges bow outwards. rim: colour of the edge. bend: height of the widest place."""
    s = 1 if k == "l" else -1
    w = w or {"ear_" + k: 1.0}
    M = Q([s, 1.0, 1.0])
    I, O, T, B = (Q(a, float) for a in (inner, outer, tip, back))
    L = np.linalg.norm(T - (I + O) / 2)
    sd = xf.unit(O - I)
    im, om = I + (T - I) * bend - sd * L * belly[0], O + (T - O) * bend + sd * L * belly[1]
    im2, om2 = I + (T - I) * (bend + .30) - sd * L * belly[0] * .55, O + (T - O) * (bend + .30) + sd * L * belly[1] * .62
    front = [I, im, im2, T, om2, om, O]
    c = np.mean(front, 0) * .5 + (I + O) / 2 * .5
    hole = c + B * deep
    ins = [p + (hole - p) * edge + B * .04 for p in front]
    shell = [c + B, (c + T) / 2 + B * full]
    P = [p * M for p in front + ins + [hole] + shell]
    i = S.add_v(P, w)
    n = len(front)
    ctr = np.mean(P[:n], 0) + B * M * .4
    rim = col if rim is None else rim

    def put(f, c_, ref):
        a, b, d = (P[x] for x in f)
        S.add_f([i + x for x in (f if np.cross(b - a, d - a) @ ref > 0 else (f[0], f[2], f[1]))], c_)
    fr = -B * M
    for a in range(n):
        b = (a + 1) % n
        if a < n - 1:
            put((a, b, n + b), rim, fr)
            put((a, n + b, n + a), rim, fr)
        put((n + a, n + b, 2 * n), inn, fr)
    h, h2 = 2 * n + 1, 2 * n + 2
    for a, b, q in ((0, 1, h), (1, 2, h2), (2, 3, h2), (3, 4, h2), (4, 5, h2), (5, 6, h), (6, 0, h)):
        m = (P[a] + P[b] + P[q]) / 3 - ctr
        put((a, b, q), col, m)
    put((1, h2, h), col, P[h] - ctr)
    put((5, h, h2), col, P[h] - ctr)


def toes(S, form, col, claw=None, n=4, high=.80, w=.84, gap=.12, reach=1.0, clawl=.10, pad=None, square=.62):
    """Round toes on the front half of every paw, on the ground; claws as small dark wedges."""
    for e, k, s in LEGS:
        x0, y0, z0, rx, ry, rz = form[e + "_paw"]
        b = {"%s_foot_%s" % (e, k): 1.0}
        h = (y0 + ry) * high
        for i in range(n):
            t = (i + .5) / n * 2 - 1
            x = s * x0 + t * rx * w
            a = rx * w / n * (1 - gap)
            zf = z0 + rz * reach * (1 - .30 * t * t)
            zb, zm = z0 - rz * .15, z0 + rz * .58
            xb = s * x0 + t * rx * w * .60
            f = lambda z, y, k_, x=x: Q([[x - a * k_, 0, z], [x - a * square * k_, y, z], [x + a * square * k_, y, z], [x + a * k_, 0, z]])
            R = [f(zb, h * .74, .70, xb), f(zm, h * .92, 1.05), f(zf, h * .46, .72)]
            j = [S.add_v(r, b) for r in R]
            for q in (0, 1):
                for g in range(3):
                    F = [j[q] + g, j[q] + g + 1, j[q + 1] + g + 1, j[q + 1] + g]
                    p = [S.v[c] for c in F]
                    o = np.cross(p[1] - p[0], p[2] - p[0]) @ (np.mean(p, 0) - Q([x, h * .3, zb]))
                    cs = [col if pad is None or S.v[c][1] > 0 else mix(col, pad, .75) for c in F]
                    S.add_f(F if o > 0 else F[::-1], cs if o > 0 else cs[::-1])
            F = [j[2] + g for g in range(4)]
            F = F if np.cross(S.v[F[1]] - S.v[F[0]], S.v[F[2]] - S.v[F[0]])[2] > 0 else F[::-1]
            S.add_f(F, [col if pad is None or S.v[c][1] > 0 else mix(col, pad, .75) for c in F])
            if claw is not None:
                c = Q([x, h * .26, zf - .02 * rz])
                q = [c + [-a * .42, h * .10, 0], c + [a * .42, h * .10, 0], c + [0, -h * .22, 0], c + [0, -h * .20, rz * clawl]]
                j2 = S.add_v(q, b)
                _face(S, j2, q, [((0, 1, 3), claw)], Q([0, 1.0, .4]))
                _face(S, j2, q, [((0, 1, 2), claw)], Q([0, 0, 1.0]))


def paws(S, form, col, sole, slit, n=4, high=1.8, band=.19, w=1.0, dark=None, heel=1.3):
    """Whole paws over the masses called front_paw and hind_paw: a rounded block in few planes, a dark sole, and slits between the n toes.
    high: height of the instep in half heights of the mass; band: height of the sole. The masses are drawn in, so that the leg's skin ends inside."""
    for e in ("front", "hind"):
        m = next(m for m in form.p if m.name == e + "_paw")
        x0, y0, z0, rx, ry, rz = m.n
        t, lo = ry * high, ry * band
        rows = [(1.00, .42, .74), (.72, .78, .96), (.10, 1.00, 1.0), (-.72 * heel, 1.06, .86), (-.98 * heel, .80, .62)]          # z, height, width
        for k, s in (("l", 1), ("r", -1)):
            b = {"%s_foot_%s" % (e, k): 1.0}
            R = []
            for z, h, q in rows:
                a = rx * w * q
                z = z0 + z * rz
                half = [(0, t * h), (a * .62, t * h * .92), (a, max(t * h * .52, lo * 1.3)), (a, lo), (a * .97, 0), (0, 0)]
                R.append([(x, y, z) for x, y in half])
            P = Sculpt()
            low = lo * 1.02
            loft(P, R, lambda V, N: np.where((V[:, 1] < low)[:, None], sole, np.where((N[:, 1] > .3)[:, None], lt(col, .05), col)), b, crisp=1.0, rear=True)
            S.add(P, None, Q([s * x0, 0, 0]))
            net = Net(P.v, [tuple(f[0]) for f in P.f])
            for i in range(1, n):
                x = (i / n * 2 - 1) * rx * w * .74
                wd = rx * .085
                pts = [(x - wd, lo, 0), (x + wd, lo, 0), (x + wd * .8, t * .44, 0), (x - wd * .8, t * .44, 0), (x * 1.12, t * .80, 0)]
                V = []
                for j, (a, y, _) in enumerate(pts):
                    d = Q([0, 0, -1.0]) if j < 2 else xf.unit(Q([0, -.7, -1.0]))
                    q = net.ray(Q([a, y, z0 + rz]) - d * rz * 2 + (Q([0, 0, -.02 * rz]) if j < 2 else 0), d)
                    V.append((q[0] if q else Q([a, y, z0 + rz])) + Q([0, .010, .022]) * rx)
                V = Q(V) + [s * x0, 0, 0]
                i0 = S.add_v(V, b)
                _face(S, i0, V, [((0, 1, 2, 3), slit), ((3, 2, 4), slit)], Q([0, .5, 1.0]))
        m.n[3:] *= .80, .80, .82


def lock(S, form, net, root, tip, wide, col, side=True, w=None, tipcol=None, ridge=.13, back=None, sink=.10, wideat=.40, both=True, lift=.02, lay_=.0, dark=None, blunt=.0):
    """A pointed lock of fur: a kite with a ridge, from a place on the skin to its tip. Metres.
    side: the way the skin is looked at to find the root (True: from the side, False: from the front, or a direction). tip: a place, or (y, z) / (x, y) in the
    same view, then it hugs the skin and stands off it by lift (share of its length). back: a rear face for locks that stand free of the skin."""
    H = form.scale
    d0 = Q([1.0, 0, 0]) if side is True else Q([0, 0, 1.0]) if side is False else xf.unit(Q(side, float))
    free = len(tip) == 3
    back = free if back is None else back
    for s in (1, -1) if both else (1,):
        M = Q([s, 1.0, 1.0])
        d = d0 * M

        def see(q):
            h = net.ray(q + d * H, -d)
            return h if h is not None else net.near(q)
        full = lambda q: Q(q, float) if len(q) == 3 else Q([0, q[0], q[1]], float) if side is True else Q([q[0], q[1], 0], float)
        p, n = see(full(root) * M)
        e = Q(tip, float) * M if free else None
        if e is None:
            e, n2 = see(full(tip) * M)
            n = xf.unit(n + n2)
            e = e + n * lift * np.linalg.norm(e - p)
        L = np.linalg.norm(e - p)
        t = (e - p) / L
        n = xf.unit(n - t * (n @ t))
        g = np.cross(t, n)
        m = p + (e - p) * wideat

        def seat(q, up):                                                    # onto the skin where it is near, else on the straight way to the tip
            h, _ = see(q)
            k = (h - q) @ n
            return q + n * ((k if k > -.35 * wide else 0.0) + up * wide)
        v = [p - n * sink * wide, seat(m - g * wide / 2, -lay_), seat(m, ridge), seat(m + g * wide / 2, -lay_), e]
        ww = form.weights(p[None])[0] if w is None else w if s > 0 or not isinstance(w, dict) else {k[:-2] + ("_r" if k.endswith("_l") else "_l") if k[-2:] in ("_l", "_r") else k: x for k, x in w.items()}
        i = S.add_v(v, ww)
        a, b = (1, 3) if (v[1] - v[3])[1] >= 0 else (3, 1)                  # the upper flank catches the light
        tc = col if tipcol is None else tipcol
        dc = dk(col, .20) if dark is None else dark
        dt = dk(tc, .20) if dark is None else dark
        rc = dk(col, .22)
        for f, cs in (((0, a, 2), (rc, col, col)), ((0, 2, b), (dk(rc, .1), dc, dc)), ((a, 4, 2), (col, lt(tc, .04), col)), ((2, 4, b), (dc, dt, dc))):
            q = [v[x] for x in f]
            ok = np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0
            S.add_f([i + x for x in (f if ok else f[::-1])], list(cs if ok else cs[::-1]))
        if back:
            _face(S, i, v, [((1, 3, 4), dk(tc, .30)), ((0, 1, 3), dk(col, .35))], -n)


def nose(S, c, wide, high, deep, col, w=None, tilt=0.0, wet=None):
    """A small leather nose: broad on top, narrow below, blunt in front."""
    a, h, d = wide / 2, high / 2, deep
    P = Q([[-a, h, 0], [a, h, 0], [a * 1.05, h * .25, -d * .1], [a * .45, -h, 0], [-a * .45, -h, 0], [-a * 1.05, h * .25, -d * .1], [-a * .62, h * .62, d], [a * .62, h * .62, d], [a * .34, -h * .45, d * .86], [-a * .34, -h * .45, d * .86]])
    P = P @ xf.rx(tilt).T + Q(c, float)
    i = S.add_v(P, w or {"head": 1.0})
    m = P.mean(0) - Q([0, 0, d])
    wet = lt(col, .16) if wet is None else wet
    for f, k in (((0, 1, 7, 6), wet), ((6, 7, 8, 9), col), ((1, 2, 7), col), ((2, 8, 7), col), ((2, 3, 8), col), ((3, 4, 9, 8), col), ((4, 5, 9), col), ((5, 6, 9), col), ((5, 0, 6), col)):
        q = P[list(f)]
        _face(S, i, P, [(f, k)], q.mean(0) - m)
