"""Four-legged animals from forms: the rig that follows from the masses, and the parts a mass cannot give: ears, eyes, nose, toes, locks of fur."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .kit import Beast, LEGS, leaf, _face, xf, lin, mix, dk, lt, rnd, Sculpt  # noqa: F401
from .motion import Mover  # noqa: F401
from .form import Form, Coat, dress, ramp, blendc, relief  # noqa: F401

Q = np.array


# rows of (z, (x, y), ...) in shares -> rings for loft(); a point may have a third number: how far it lies in front of its row
section = lambda R, H, mid=0.0: [[(q[0] * H, q[1] * H, (r[0] + (q[2] if len(q) > 2 else 0) - mid) * H) for q in r[1:]] for r in R]


def part(form, *zones, drop=()):
    """The masses of some zones only."""
    f = Form(form.name, form.soft)
    f.p = [m for m in form.p if m.zone in zones and m.name not in drop]
    f.scale, f.knee = form.scale, form.knee
    return f


class Four(Beast):
    """Its paws are as long as they were modelled: heel and toes stay out of the snow."""
    swivel = True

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


def onto(form, V, L, near, back=False):
    """Corners of the skin near a closed line (z, y) are moved onto it, along the surface. back: the line is (x, y), its left half, seen from behind."""
    a, b = L, np.roll(L, -1, 0)
    P = np.stack([np.abs(V[:, 0]), V[:, 1]], 1) if back else V[:, [2, 1]]
    t = np.clip(((P[:, None] - a) * (b - a)).sum(2) / np.maximum(((b - a) ** 2).sum(1), 1e-12), 0, 1)
    q = a + (b - a) * t[..., None]
    d = np.linalg.norm(q - P[:, None], axis=2)
    i = d.argmin(1)
    r = np.arange(len(V))
    n = form.grad(V)
    k = (d[r, i] < near) & (V[:, 1] > 0) & ((n[:, 2] < -.45) & (np.abs(V[:, 0]) > 1e-6) if back else np.abs(n[:, 0]) > .45)
    U, q = V.copy(), q[r, i]
    if k.any():
        s = np.sign(V[k, 0])
        U[k, 0 if back else 2], U[k, 1] = q[k, 0] * (s if back else 1), q[k, 1]
        e = form.onto(U[k], 4)[0]
        if back:
            U[k, 2] = e[:, 2]
        else:
            U[k, 0] = np.where(np.sign(e[:, 0]) == s, e[:, 0], V[k, 0])
    return U


def hide(S, form, tris, res, paint, dense=None, sole=.018, crisp=.35, relax=6, sink=None, light=.30, step=None, long_=False, floor=.0, lines=(), snap=.03, behind=()):
    """The one continuous skin; floor: what is no foot stays so high above the ground;
    lines: borders of the coat's pattern seen from the side, polygons of (z, y) in metres: corners closer than snap (share of the height) move onto them; behind: the same seen
    from behind, (x, y). The soles are pressed flat onto the ground and belong to the foot alone."""
    V, T = form.skin(tris, res, dense, relax, long_)
    H = form.scale
    feet = np.concatenate([[(m.n[2] - m.n[5], m.n[2] + m.n[5])] for m in form.p if m.leg and m.egg]) if any(m.leg and m.egg for m in form.p) else []
    low = V[:, 1] < sole * H
    for a, b in feet:
        k = low & (V[:, 2] > a - .02 * H) & (V[:, 2] < b + .02 * H)
        V[k, 1] = 0
    for L in lines:
        V = onto(form, V, Q(L, float), snap * H)
    for L in behind:
        V = onto(form, V, Q(L, float), snap * H, True)
    W = form.weights(V)
    if sink is not None:
        V = sink(V)
    for i in np.nonzero(V[:, 1] == 0)[0]:
        e = min((m for m in form.p if m.leg and m.egg), key=lambda m: abs(m.n[2] - V[i, 2]))
        W[i] = {"%s_foot_%s" % (e.leg, "l" if V[i, 0] > 0 else "r"): 1.0}
    V[(V[:, 1] > 0) & (V[:, 1] < floor * H), 1] = floor * H
    dress(S, form, V, T, paint, crisp, lambda _: W, light=light, step=step)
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


def loft(S, rings, paint, w, net=None, crisp=.6, front=True, rear=False, light=.39):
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
    A, B = paint(V, xf.unit(N)) * relief(xf.unit(N), light * .4), paint(V[t].mean(1), fn) * relief(fn, light)
    A, B = np.clip(A, 0, 1), np.clip(B, 0, 1)
    i0 = S.mark()
    for i in range(len(R)):
        S.add_v(full[i], w[i] if isinstance(w, list) else w)
    for f, c in zip(T, B):
        S.add_f([i0 + i for i in f], A[list(f)] * (1 - crisp) + c * crisp)
    if net is not None:
        net.join(V, T)
    return V, T


def column(S, rows, paint, w, n=6, crisp=.95, light=.30, both=True):
    """A leg as a column with long planes. rows from the top down: (x, y, z, side radius, fore radius), metres, the left leg; w: weights per row, of the left leg.
    The corners stand fore and aft, a plane looks to each side."""
    R = Q(rows, float)
    a = (np.arange(n) + .5) * 2 * np.pi / n
    ring_ = np.stack([np.sin(a), np.zeros(n), np.cos(a)], 1)
    k = 1 / np.cos(np.pi / n) * .97
    V = np.concatenate([r[:3] + ring_ * [r[3] * k, 0, r[4] * k] for r in R])
    T, F = [], []
    for i in range(len(R) - 1):
        for j in range(n):
            q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            o = V[list(q)].mean(0) - (R[i, :3] + R[i + 1, :3]) / 2
            T.append(q if np.cross(V[q[2]] - V[q[0]], V[q[3]] - V[q[1]]) @ o > 0 else q[::-1])
    for s in (1, -1) if both else (1,):
        P = V * [s, 1.0, 1.0]
        t = [q if s > 0 else q[::-1] for q in T]
        fn = xf.unit(Q([np.cross(P[q[2]] - P[q[0]], P[q[3]] - P[q[1]]) for q in t]))
        C = np.clip(paint(Q([P[list(q)].mean(0) for q in t]), fn) * relief(fn, light), 0, 1)
        i0 = S.mark()
        for i in range(len(R)):
            S.add_v(P[i * n:(i + 1) * n], w[i] if s > 0 else flip(w[i]))
        for q, c in zip(t, C):
            S.add_f([i0 + i for i in q], c)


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


def eyes(S, net, at, n, half, high, slant, iris, rim, w=None, pupil=lin("#121015"), glint=lin("#F6F2EC"), em=0.0, round_=.62, lid=.55, gaze=(0, 0), tail=0.0, catch=.17, sink=.35, slit=1.0, brow=1.38, shape=None, front=False):
    """An almond with a dark rim, a flat card on the skin. at, n: the left eye's place and the way it looks; half, high: half its length and height, slant: degrees the
    outer corner stands higher; round_: the iris as a share of the half length; lid: how much of it the upper lid leaves open; tail: how far the rim is drawn out behind;
    front: at is the place seen from the front, else seen along n. sink: how deep the card lies in the skin (0: over its highest place, 1: at its middle); slit: width of the pupil against its height."""
    w = w or {"head": 1.0}
    shape = shape or [(1.0 + tail, .05), (.50, .80), (-.30, .90), (-1.0, -.12), (-.40, -.74), (.50, -.70)]
    for s in (1, -1):
        M = Q([s, 1.0, 1.0])
        nn = xf.unit(Q(n, float) * M)
        c = Q(at, float) * M
        h = net.ray(c + Q([0, 0, half * 12]), Q([0, 0, -1.0])) if front else net.ray(c + nn * half * 8, -nn)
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


def ear(S, k, inner, outer, tip, back, col, inn, rim=None, belly=(.10, .16), deep=.35, w=None, bend=.5, edge=.24, full=.62, blunt=.0):
    """A cupped ear. inner, outer: where its front edge meets the skull; tip; back: how far its shell stands out behind (a vector), all for the left side.
    belly: how far the two edges bow outwards. rim: colour of the edge. bend: height of the widest place. blunt: width of the cut tip."""
    s = 1 if k == "l" else -1
    w = w or {"ear_" + k: 1.0}
    M = Q([s, 1.0, 1.0])
    I, O, T, B = (Q(a, float) for a in (inner, outer, tip, back))
    L = np.linalg.norm(T - (I + O) / 2)
    sd = xf.unit(O - I)
    im, om = I + (T - I) * bend - sd * L * belly[0], O + (T - O) * bend + sd * L * belly[1]
    im2, om2 = I + (T - I) * (bend + .30) - sd * L * belly[0] * .55, O + (T - O) * (bend + .30) + sd * L * belly[1] * .62
    front = [I, im, im2, T, om2, om, O] if not blunt else [I, im, im2, T - sd * L * blunt * .5, T + sd * L * blunt * .5 - (T - (I + O) / 2) * .02, om2, om, O]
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
    for a, b, q in ((a, (a + 1) % n, h if a in (0, n - 2, n - 1) else h2) for a in range(n)):
        m = (P[a] + P[b] + P[q]) / 3 - ctr
        put((a, b, q), col, m)
    put((1, h2, h), col, P[h] - ctr)
    put((n - 2, h, h2), col, P[h] - ctr)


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


def paws(S, form, col, sole, n=4, high=1.8, band=.16, w=1.0, heel=1.25, gap=.16, claw=None, dark=.30, toe=(.80, .66, .30), clawy=(.20, .02, .13)):
    """Paws over the masses called front_paw and hind_paw: a broad instep, and in front of it n toes with a gap between them that one can see.
    high: height of the instep in half heights of the mass; band: height of the dark sole; gap: share of a toe's width. The masses are drawn in, so that the
    leg's skin ends inside. toe: heights of a toe at its root, its knuckle and its front. clawy: top, foot and reach of the claws."""
    for e in ("front", "hind"):
        m = next(m for m in form.p if m.name == e + "_paw")
        x0, y0, z0, rx, ry, rz = m.n
        t, lo = ry * high, ry * band
        rows = [(.60, .56, .80), (.05, .98, .96), (-.98 * heel, .80, .66)]                               # the instep: z, height, width
        for k, s in (("l", 1), ("r", -1)):
            b = {"%s_foot_%s" % (e, k): 1.0}
            R = [[(0, t * h, z0 + z * rz), (rx * w * q * .66, t * h * .95, z0 + z * rz), (rx * w * q, lo, z0 + z * rz), (rx * w * q * .97, 0, z0 + z * rz), (0, 0, z0 + z * rz)] for z, h, q in rows]
            P = Sculpt()
            loft(P, R, lambda V, N: np.where((V[:, 1] < lo * 1.02)[:, None], sole, col), b, crisp=1.0, rear=True)
            for i in range(n):
                u = (i + .5) / n * 2 - 1
                a = rx * w / n * (1 - gap)
                x, zf = u * rx * w * .98, z0 + rz * (1.0 - .16 * u * u)
                f = lambda z, y, q, c: Q([[c - a * q, 0, z], [c - a * q * .70, y, z], [c + a * q * .70, y, z], [c + a * q, 0, z]])
                V = np.concatenate([f(z0 + rz * .12, t * toe[0], .95, x * .82), f(z0 + rz * .66, t * toe[1], 1.0, x), f(zf, t * toe[2], .80, x)])
                i0 = P.add_v(V, b)
                m_ = Q([x, t * .2, z0 + rz * .4])
                for q in (0, 4):
                    for g, c in ((0, dk(col, dark)), (1, lt(col, .07)), (2, dk(col, dark))):
                        F = (q + g, q + g + 1, q + g + 5, q + g + 4)
                        _face(P, i0, V, [(F, c)], V[list(F)].mean(0) - m_)
                _face(P, i0, V, [((8, 9, 10, 11), dk(col, .10))], Q([0, 0, 1.0]))
                if toe[0] > .80:                                                                         # tall enough to be seen from behind
                    _face(P, i0, V, [((0, 1, 2, 3), dk(col, dark))], Q([0, 0, -1.0]))
                if claw is not None:
                    c = Q([x, 0, zf])
                    V = Q([[-a * .30, t * clawy[0], .0], [a * .30, t * clawy[0], .0], [0, t * clawy[1], rz * clawy[2]]]) + c
                    _face(P, P.add_v(V, b), V, [((0, 1, 2), claw)], Q([0, .7, .7]))
            S.add(P, None, Q([s * x0, 0, 0]))
        m.n[3:] *= .62, .74, .70


def hooves(S, form, col, top, cleft, high=2.0, claws=True, spread=1.0, block=False):
    """Cloven hooves over the masses called front_paw and hind_paw (drawn in afterwards): a dark wedge, a cleft in front, two dewclaws behind."""
    for e in ("front", "hind"):
        m = next(m for m in form.p if m.name == e + "_paw")
        x0, y0, z0, rx, ry, rz = m.n
        t = ry * high
        for k, s in (("l", 1), ("r", -1)):
            b = {"%s_foot_%s" % (e, k): 1.0}
            R = [[(0, t * h, z0 + a * rz), (rx * q * .72, t * h * .96, z0 + a * rz), (rx * q * spread, 0, z0 + g * rz), (0, 0, z0 + g * rz)] for a, g, h, q in (((.66, 1.0, .92, .90), (.10, .20, 1.0, 1.0), (-.80, -.92, .96, .94)) if block else ((.70, 1.0, .34, .72), (.20, .45, .86, 1.0), (-.55, -.75, 1.0, .92)))]
            P = Sculpt()
            loft(P, R, lambda V, N: np.where((N[:, 1] > .45)[:, None], top, col), b, crisp=1.0, rear=True)
            S.add(P, None, Q([s * x0, 0, 0]))
            c = Q([s * x0, 0, z0])
            wd = rx * .09
            V = Q([[-wd, 0, rz * 1.02], [wd, 0, rz * 1.02], [wd, t * .36, rz * (.90 if block else .73)], [-wd, t * .36, rz * (.90 if block else .73)], [0, t * .93, rz * .68] if block else [0, t * .87, rz * .22]]) + c
            _face(S, S.add_v(V, b), V, [((0, 1, 2, 3), cleft), ((3, 2, 4), cleft)], Q([0, .6, 1.0]))
            for q in (1, -1) if claws else ():
                V = Q([[q * rx * .18, t * 1.22, -rz * .50], [q * rx * .70, t * 1.18, -rz * .45], [q * rx * .46, t * .74, -rz * .98], [q * rx * .45, t * .80, -rz * .45]]) + c
                i = S.add_v(V, b)
                _face(S, i, V, [((0, 1, 2), col)], Q([0, .2, -1.0]))
                _face(S, i, V, [((1, 3, 2), col)], Q([1.0 * q, 0, .2]))
        m.n[3:] *= .72, .85, .70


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


def flip(w):
    """Weights of the right side for those of the left."""
    o = {"l": "r", "r": "l"}
    return {"_".join(o.get(a, a) for a in q.split("_")): x for q, x in w.items()}


def wedge(S, form, net, root, tip, wide, col, view=True, thick=.016, roof=.10, lift=.030, at=.40, rootw=.62, w=None, both=True, ridge=.05, skew=0.0, light=.09, edge=.55, lead=None, far=.05, free=False, out=False):
    """One lock of fur as a closed wedge: a broad root that lies under the next lock, two flat planes on top, a thick edge that reaches down to the skin, a free
    pointed tip. root, tip: places in metres, or (y, z) seen from the side (view True) / (x, y) seen from the front (view False) / along a direction; then the
    skin is looked up there and the tip stands off it by `lift` (shares of the height, like thick). roof: how far the two flanks fall off from the ridge (share
    of the width). skew: moves the ridge towards the upper flank. lead: which way the lock looks, instead of the skin's own normal. far: how far the skin may lie
    from the straight way between root and tip and still carry the lock. free: root and
    tip are taken as given and the skin is not asked. out: a tip beside the skin stays there. The left lock is made; the right one is its mirror image."""
    H = form.scale
    d = Q([1.0, 0, 0]) if view is True else Q([0, 0, 1.0]) if view is False else xf.unit(Q(view, float))
    full = lambda q: Q(q, float) if len(q) == 3 else Q([0, q[0], q[1]], float) if view is True else Q([q[0], q[1], 0], float)
    th = thick * H

    def see(q):
        h = net.ray(q + d * H, -d)
        return h if h is not None else net.near(q)
    if free:
        far, p, n, e = 0.0, Q(root, float), d, Q(tip, float)
    else:
        p, n = see(full(root))
    if free:
        pass
    elif len(tip) == 3:
        e = Q(tip, float)
    else:
        e, n2 = see(full(tip))
        n = xf.unit(n + n2)
        if out and net.ray(full(tip) + d * H, -d) is None:
            e = full(tip) + d * (e @ d)
        else:
            e = e + n * lift * H
    if not both:
        n[0] = 0.0
    if lead is not None:
        n = xf.unit(Q(lead, float))
    L = np.linalg.norm(e - p)
    t = (e - p) / L
    n = xf.unit(n - t * (n @ t))
    g = np.cross(t, n)
    g = g if g[1] > 1e-6 or abs(g[1]) < 1e-6 and g[0] > 0 else -g                                          # g points up: the upper flank

    def deep(q):                                                                                            # height of the skin over q along n
        h = net.ray(q + n * far * H, -n)
        return -far * H if h is None else float(np.clip((h[0] - q) @ n, -far * H, far * H))
    m = p + (e - p) * at
    mr = m + g * skew * wide
    k = max(deep(mr), -.2 * th) + th + ridge * wide
    A, B = m + g * wide / 2, m - g * wide / 2
    fl = lambda q: float(np.clip(deep(q) + .5 * th, k - (ridge + roof * 1.6) * wide, k - ridge * wide * .5))
    ka, kb = (k - (ridge + roof) * wide,) * 2 if free else (fl(A), fl(B))
    if not both:
        ka = kb = min(ka, kb)
    r0 = lambda q: q + n * (min(deep(q), .3 * th) + .1 * th)
    A0, B0 = r0(p + g * wide * rootw / 2), r0(p - g * wide * rootw / 2)
    A1, B1 = A + n * ka, B + n * kb
    dn = lambda q, z: q + n * (min(deep(q), z - th) - .25 * th)
    A2, B2 = dn(A - g * wide * .10, ka), dn(B + g * wide * .10, kb)
    V = Q([A0, B0, A1, mr + n * k, B1, e, A2, B2])
    ww = form.weights(p[None])[0] if w is None else w
    hi, lo = np.clip(col * (1 + light), 0, 1), col * (1 - light * 1.4)
    dim = lambda c: c * .80
    F = (((0, 2, 3), (dim(hi), hi, hi), n), ((0, 3, 1), (dim(hi), (hi + lo) / 2, dim(lo)), n), ((1, 3, 4), (dim(lo), lo, lo), n), ((2, 5, 3), (hi, hi, hi), n), ((3, 5, 4), (lo, lo, lo), n),
         ((0, 6, 2), (lo * edge * 1.3,) * 3, g), ((2, 6, 5), (lo * edge * 1.3,) * 3, g), ((1, 4, 7), (lo * edge,) * 3, -g), ((4, 5, 7), (lo * edge,) * 3, -g), ((6, 7, 5), (lo * edge,) * 3, -n))
    for s in (1, -1) if both else (1,):
        P = V * [s, 1.0, 1.0]
        i = S.add_v(P, ww if s > 0 else flip(ww))
        for f, c, o in F:
            q = P[list(f)]
            ok = np.cross(q[1] - q[0], q[2] - q[0]) @ (o * [s, 1.0, 1.0]) > 0
            S.add_f([i + x for x in (f if ok else f[::-1])], list(c if ok else c[::-1]))


def brow(S, net, pts, col, under, drop=.010, w=None):
    """A heavy plane over the eye. pts: (x, y) of its lower edge from the bridge outwards, then of its upper edge back again, seen from the front, metres; four in all.
    Its lower edge stands out by drop and throws the eye into shade."""
    for s in (1, -1):
        P = []
        for i, (x, y) in enumerate(pts):
            h = net.ray(Q([s * x, y, 9.0]), Q([0, 0, -1.0])) or net.near(Q([s * x, y, P[0][2] if P else 0.0]))
            P.append(h[0] + h[1] * (drop if i < 2 else drop * .12))
        back = [P[0] - Q([0, .1, 1.0]) * drop * 1.6, P[1] - Q([s * .3, .1, 1.0]) * drop * 1.6]
        V = P + back
        i0 = S.add_v(V, w or {"head": 1.0})
        o = np.cross(P[1] - P[0], P[3] - P[0])
        o = o if o[2] > 0 else -o
        _face(S, i0, V, [((0, 1, 2, 3), col)], o)
        _face(S, i0, V, [((0, 4, 5, 1), under)], Q([0, -1.0, .3]))
        _face(S, i0, V, [((1, 5, 2), dk(col, .2))], Q([s, 0, 0]))
        _face(S, i0, V, [((0, 3, 4), dk(col, .1))], Q([-s, 0, .2]))


def mouth(S, net, pts, col, high=.006, w=None):
    """The line between the lips. pts: (y, z) seen from the side, from the front backwards, metres."""
    for s in (1, -1):
        P = []
        for i, (y, z) in enumerate(pts):
            h = net.ray(Q([s * 9.0, y, z]), Q([-s, 0, 0]))
            t = high * (.5 if 0 < i < len(pts) - 1 else .12)
            P += [h[0] + h[1] * .0012 + Q([0, k * t, 0]) for k in (1, -1)]
        i0 = S.add_v(P, w or {"head": 1.0})
        for a in range(0, len(P) - 2, 2):
            _face(S, i0, P, [((a, a + 1, a + 3, a + 2), col)], Q([s, 0, .3]))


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
