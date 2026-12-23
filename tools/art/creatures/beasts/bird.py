"""Birds that stand with folded wings: their rig, plates and blades of feathers, and how they move. The folded wing and the spread one are two shapes on two bones that
change places by scale. The feet stand where they are put; the body moves over them."""
import math
from chars.pose import two_bone
from chars.rig import Skel
from .quad import *
from .kit import FPS, _face


class Perch(Skel):
    """J: places in metres (left side): body, neck, head, jaw, tail, leg (hip), shank (ankle), foot, fold, wing (four points: shoulder, elbow, wrist, end of the hand).
    stag: how far the left foot stands ahead of the middle and the right one behind it."""

    def __init__(self, J, stag=0.0):
        B, P = [("root", None)], {"root": (0, 0, 0)}
        for n, p in (("body", "root"), ("neck", "body"), ("head", "neck"), ("jaw", "head"), ("tail", "body")):
            B.append((n, p))
            P[n] = J[n]
        for k, s in (("l", 1), ("r", -1)):
            M = Q([s, 1.0, 1.0])
            for n, p in (("leg", "body"), ("shank", "leg_" + k), ("foot", "shank_" + k)):
                B.append((n + "_" + k, p))
                P[n + "_" + k] = Q(J[n], float) * M + [0, 0, s * stag * (n != "leg")]
            p = "body"
            for i in range(3):
                n = "wing_%s_%d" % (k, i + 1)
                B.append((n, p))
                P[n] = Q(J["wing"][i], float) * M
                p = n
            B.append(("fold_" + k, "body"))
            P["fold_" + k] = Q(J["fold"], float) * M
        super().__init__(B, P)
        self.wing = Q(J["wing"], float)
        self.u = float(P["body"][1])
        # the spread wing laid along the flank while it is still small
        self.lay = xf.fold_chain([((.30, .02, -1), (0, -1, -.3)), ((.06, -.44, .90), (.05, -.90, -.44)), ((-.10, .30, -.95), (0, -.95, -.30))], True)

    def solve(self, P, t, loop):
        """Curves: body.x .y .z in heights of the body; <bone>.yaw .pitch .roll; tuck: 0 the feet stand on the ground, 1 they are drawn up to the body; foot_l.y .z .pitch;
        fold: 1 folded, 0 spread; w1..w3 .up .sw .tw: the spread wing; ruffle: the folded wings are shaken."""
        F, u, J = len(t), self.u, self.J
        v = lambda n, d=0.0: np.broadcast_to(np.asarray(P.get(n, d), float), (F,))
        R3 = lambda n: xf.ypr(v(n + ".yaw"), v(n + ".pitch"), v(n + ".roll"))
        rot, G, X = {"root": np.broadcast_to(np.eye(3), (F, 3, 3))}, {}, {}
        for b in ("body", "neck", "head", "jaw", "tail"):
            rot[b] = R3(b)
        G["body"], X["body"] = rot["body"], J["body"] + np.stack([v("body.x"), v("body.y"), v("body.z")], 1) * u
        k_ = np.clip(v("tuck"), 0, 1)[:, None]
        for s, k in ((1, "l"), (-1, "r")):
            a, b, f = ("%s_%s" % (n, k) for n in ("leg", "shank", "foot"))
            root = X["body"] + xf.mv(G["body"], J[a] - J["body"])
            la, lb = np.linalg.norm(J[b] - J[a]), np.linalg.norm(J[f] - J[b])
            stand = J[f] + np.stack([0 * t, v(f + ".y"), v(f + ".z")], 1) * u
            up = root + xf.mv(G["body"], Q([0, -.26 * (la + lb), -.66 * (la + lb)]))
            to = stand * (1 - k_) + up * k_
            d = to - root
            n = np.linalg.norm(d, axis=1)
            to = root + d * np.minimum(1, .985 * (la + lb) / np.maximum(n, 1e-9))[:, None]
            q, w, _, _ = two_bone(root, to, la, lb, xf.mv(G["body"], Q([0, 0, -1.0])))
            U, L = xf.between(xf.unit(J[b] - J[a]), q), xf.between(xf.unit(J[f] - J[b]), w)
            Rf = xf.blend(np.broadcast_to(xf.rx(v(f + ".pitch")), (F, 3, 3)), G["body"] @ xf.rx(np.full(F, 148.0)), k_[:, 0])
            rot[a], rot[b], rot[f] = xf.T(G["body"]) @ U, xf.T(U) @ L, xf.T(L) @ Rf
            m = np.diag([s, 1.0, 1.0])
            fo = np.clip(v("fold"), 0, 1)
            for i in (1, 2, 3):
                o = xf.rz(s * v("w%d.up" % i)) @ xf.ry(s * v("w%d.sw" % i)) @ xf.rx(v("w%d.tw" % i))
                rot["wing_%s_%d" % (k, i)] = xf.blend(o, np.broadcast_to(m @ self.lay[i - 1] @ m, o.shape), fo)
            rot["fold_" + k] = xf.rz(s * v("ruffle")) @ xf.ry(-s * .4 * v("ruffle"))
        sc = {}
        for k in "lr":
            sc["wing_%s_1" % k] = np.repeat(np.maximum(xf.sm(.75, .25, fo), .01)[:, None], 3, 1)
            sc["fold_" + k] = np.repeat(np.maximum(xf.sm(.35, .75, fo), .01)[:, None], 3, 1)
        return dict(t=t, rot={b: rot[b] for b in self.names}, pos={"body": X["body"]}, scale=sc, loop=loop)

    def clip(self, T, keys, base=None, loop=False, f=None, fps=FPS):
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
        for k, x in (f(t / T, lambda ph, h=1: np.cos(2 * np.pi * h * (t / T - ph))) if f else {}).items():
            P[k] = P.get(k, 0) + x
        c = self.solve(P, t, loop)
        c["fps"] = fps
        return c


# ------------------------------------------------------------------ feathers
def plate(S, rows, col, w, inner, both=True, close=True, seam=False):
    """A closed shell of large planes. rows: lines of places (metres, left side), all equally long, the first at the top. col(i, j): colour of the plane between the rows
    i, i+1 and the places j, j+1. w: weights, or w(i, j) of a corner. inner: how far its underside lies further in (a vector).
    seam: the first row meets its mirror image, so it needs no edge."""
    R = Q(rows, float)
    n, m = R.shape[:2]
    V = np.concatenate([R.reshape(-1, 3), (R + Q(inner, float)).reshape(-1, 3)])
    at = lambda i, j, k=0: k * n * m + i * m + j
    mid = V.mean(0)
    for s in (1, -1) if both else (1,):
        P = V * [s, 1.0, 1.0]
        i0 = S.mark()
        for k in range(2):
            for i in range(n):
                for j in range(m):
                    q = w(i, j) if callable(w) else w
                    S.add_v([P[at(i, j, k)]], q if s > 0 else flip(q))

        def put(f, c, ref):
            f = [a for x, a in enumerate(f) if not any(np.allclose(P[a], P[b]) for b in f[:x])]
            for x in range(1, len(f) - 1):
                g = (f[0], f[x], f[x + 1])
                o = np.cross(P[g[1]] - P[g[0]], P[g[2]] - P[g[0]])
                if np.linalg.norm(o) > 1e-9:
                    S.add_f([i0 + a for a in (g if o @ ref > 0 else g[::-1])], c)
        out = -Q(inner, float) * [s, 1.0, 1.0]
        for i in range(n - 1):
            for j in range(m - 1):
                c = col(i, j)
                put((at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)), c, out)
                if close:
                    put((at(i, j, 1), at(i, j + 1, 1), at(i + 1, j + 1, 1), at(i + 1, j, 1)), c * .55, -out)
        rim = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            if seam and a[0] == b[0] == 0:
                continue
            c = col(min(a[0], b[0], n - 2), min(a[1], b[1], m - 2)) * .72
            put((at(*a), at(*b), at(*b, 1), at(*a, 1)), c, (P[at(*a)] + P[at(*b)]) / 2 - mid * [s, 1.0, 1.0])


def blade(S, a, d, l, wide, up, col, w, ridge=.10, root=.7, at=.62, tip=.22, light=.10, under=.62, both=True):
    """One feather: two planes that meet on a ridge, a flat underside, a blunt tip. a: its root, d: the way it points, up: the side one sees."""
    a, d = Q(a, float), xf.unit(Q(d, float))
    up = xf.unit(Q(up, float) - d * (Q(up, float) @ d))
    g = np.cross(d, up)
    b, t = a + d * l * at, a + d * l
    V = Q([a - g * wide * root / 2, a + g * wide * root / 2, b - g * wide / 2, b + up * ridge * wide, b + g * wide / 2, t - g * wide * tip / 2, t + g * wide * tip / 2])
    hi, lo = np.clip(col * (1 + light), 0, 1), col * (1 - light)
    if g[1] > 0 or abs(g[1]) < 1e-6 and g[2] < 0:
        hi, lo = lo, hi
    for s in (1, -1) if both else (1,):
        P = V * [s, 1.0, 1.0]
        i = S.add_v(P, w if s > 0 else flip(w))
        o = up * [s, 1.0, 1.0]
        _face(S, i, P, [((0, 3, 2), hi), ((0, 1, 3), col), ((1, 4, 3), lo), ((2, 3, 5), hi), ((3, 6, 5), col), ((3, 4, 6), lo)], o)
        _face(S, i, P, [((0, 1, 4, 2), col * under), ((2, 4, 6, 5), col * under)], -o)


def spread(S, sk, H, cols, chord=1.0, prim=6, sec=6, hand=.80, tips=None, arm=.045, fine=True, wide=1.0):
    """The open wing: coverts as a plate from the leading edge back, under them the flight feathers of arm and hand. cols: coverts, second row, flight feathers."""
    A, (c0, c1, c2) = sk.wing, cols

    def along(t):
        i = min(int(t), 2)
        return A[i] + (A[i + 1] - A[i]) * (t - i)

    def wt(t):
        if t < 1.5:
            k = float(xf.sm(.8, 1.2, t))
            return {"wing_l_1": 1 - k, "wing_l_2": k} if 0 < k < 1 else {"wing_l_%d" % (1 + (k > .5)): 1.0}
        k = float(xf.sm(1.8, 2.2, t))
        return {"wing_l_2": 1 - k, "wing_l_3": k} if 0 < k < 1 else {"wing_l_%d" % (2 + (k > .5)): 1.0}
    ts = [0, .55, 1.0, 1.5, 2.0, 2.45, 2.9] if fine else [0, 1.0, 2.0, 2.9]
    ch = lambda t: H * chord * (.36 - .030 * t if t < 2 else .30 - .20 * (t - 2))
    up = Q([0, 1.0, 0])
    lean = lambda t: xf.unit(Q([.05 + .10 * t if t < 2 else .25 + .6 * (t - 2), -.04, -1.0]))
    rows = [[along(t) + lean(t) * ch(t) * q + up * H * arm * h * (1 - .25 * t) for t in ts] for q, h in (((-.10, -.1), (.12, 1.0), (.52, .55), (.98, .0)) if fine else ((-.10, 0), (.16, 1.0), (.98, .0)))]
    plate(S, rows, lambda i, j: ((lt(c0, .06), c0, c1) if fine else (c0, c1))[i] * (1 + .05 * (-1) ** (i + j)), lambda i, j: wt(ts[j]), (0, -.018 * H, 0))
    for i in range(sec):
        t = .10 + 1.80 * i / max(1, sec - 1)
        blade(S, along(t) + lean(t) * ch(t) * .55 - up * .010 * H, lean(t), H * chord * (.60 - .012 * i), H * .245, up, c2 * (1.05 - .10 * (i % 2)), wt(t), ridge=.05, tip=.55, at=.75)
    for i in range(prim):
        q = i / (prim - 1)
        t = 2.02 + .88 * q
        an = np.radians(14 + 58 * q)
        blade(S, along(t) - up * (.012 + .004 * (i % 2)) * H, (np.sin(an), -.02, -np.cos(an)), H * chord * hand * (1.18 - .10 * abs(q - .55) - .10 * (1 - q)), H * .165 * wide, up,
              (c2 if tips is None else mix(c2, tips, .3 + .7 * q)) * (1.05 - .10 * (i % 2)), wt(2.6), ridge=.05, root=.5, tip=.30)


def foot(S, J, col, k, s, length, thick, toes=((-30, 1.0), (0, 1.12), (30, 1.0), (180, .85)), claw=None, lie=.45):
    """Toes that lie on the ground and end in a claw."""
    w = {"foot_" + k: 1.0}
    c = Q([J[0], 0, J[2]])
    for an, q in toes:
        d = xf.ry(an * s) @ Q([0, 0, 1.0])
        l = length * q
        S.pole([c + d * thick * .1 + [0, thick * 1.1, 0], c + d * l * .55 + [0, thick * .86, 0], c + d * l * .80 + [0, thick * .60, 0], c + d * l + [0, thick * .05, 0]],
               [(thick * 1.05, thick * .80), (thick * .85, thick * .72), (thick * .62, thick * .52), thick * .05], [col, col, col if claw is None else claw, col if claw is None else claw], 4, w)


def rename(sk, S, C, new):
    """Bones under the names the game's contract has for them."""
    f = lambda b: next((n + b[len(o):] for o, n in new.items() if b == o or b.startswith(o + "_")), b)
    sk.parent = {f(b): p if p is None else f(p) for b, p in sk.parent.items()}
    sk.J, sk.R = ({f(b): x for b, x in d.items()} for d in (sk.J, sk.R))
    sk.names = [f(b) for b in sk.names]
    S.w = [{f(b): x for b, x in w.items()} for w in S.w]
    for c in C.values():
        for q in ("rot", "pos", "scale"):
            c[q] = {f(b): x for b, x in c[q].items()}


# ------------------------------------------------------------------ how they move
def clips(sk, air, flap=(.40, 38), pitch=0.0, peck=(46, 52), leap=.40, names=("idle", "look", "graze", "hop", "fly", "soar", "takeoff"), calm=1.0):
    """air: the pose in flight. flap: period and height of the stroke. peck: how far body and neck bow to the ground. calm: how lively the head turns."""
    C, (per, amp) = {}, flap
    st = {"fold": 1.0}
    y = calm
    C["idle"] = sk.clip(4.8, [(0, {"head.yaw": 0, "head.pitch": 0, "head.roll": 0, "neck.pitch": 0, "neck.yaw": 0, "tail.pitch": 0, "body.pitch": 0}), (.55, {"head.yaw": 0, "neck.yaw": 0}), (.68, {"head.yaw": 30 * y, "neck.yaw": 8 * y, "head.pitch": -4}), (1.5, {"head.yaw": 30 * y, "neck.yaw": 9 * y}), (1.62, {"head.yaw": 22 * y, "head.pitch": 7, "head.roll": 0}), (1.76, {"head.roll": 17 * y}), (2.3, {"head.roll": 17 * y, "head.yaw": 22 * y, "neck.yaw": 8 * y, "tail.pitch": 0}),
                              (2.44, {"head.roll": 0, "head.yaw": -28 * y, "neck.yaw": -8 * y, "head.pitch": -2, "tail.pitch": 7}), (2.6, {"tail.pitch": 0}), (3.3, {"head.yaw": -28 * y, "neck.yaw": -8 * y, "neck.pitch": 0, "ruffle": 0, "body.pitch": 0}), (3.46, {"head.yaw": -10 * y, "neck.pitch": -7, "body.pitch": -2}), (3.52, {"ruffle": 0}), (3.61, {"ruffle": 9}), (3.70, {"ruffle": 2}), (3.79, {"ruffle": 8}), (3.92, {"ruffle": 0}), (4.1, {"head.yaw": 0, "neck.yaw": 0, "neck.pitch": 0, "body.pitch": 0}), (4.8, {})], st, True,
                        lambda p, W: {"body.pitch": .8 * (W(.1, 2) - W(.1, 2)[0]), "body.y": .006 * (W(.0, 2) - W(.0, 2)[0]), "neck.pitch": -.6 * (W(.15, 2) - W(.15, 2)[0]), "tail.pitch": -.9 * (W(.22, 2) - W(.22, 2)[0])})
    C["look"] = sk.clip(1.8, [(0, {"head.yaw": 0, "neck.yaw": 0, "neck.pitch": 0, "body.pitch": 0, "body.y": 0}), (.16, {"neck.pitch": -9, "head.pitch": 5, "body.pitch": -4, "body.y": .03}), (.26, {"head.yaw": 42 * y, "neck.yaw": 14 * y}), (.80, {"head.yaw": 43 * y, "neck.yaw": 14 * y}), (.94, {"head.yaw": -40 * y, "neck.yaw": -14 * y}), (1.42, {"head.yaw": -41 * y, "neck.yaw": -14 * y, "neck.pitch": -9, "head.pitch": 5, "body.pitch": -4, "body.y": .03}), (1.8, {"head.yaw": 0, "neck.yaw": 0, "neck.pitch": 0, "head.pitch": 0, "body.pitch": 0, "body.y": 0})], st)
    b, n = peck
    dn, up = {"body.pitch": b, "neck.pitch": n, "head.pitch": 6, "tail.pitch": -b * .35, "body.y": -.10}, {"body.pitch": b * .80, "neck.pitch": n * .62, "head.pitch": 2, "tail.pitch": -b * .25, "body.y": -.05}
    C["graze"] = sk.clip(3.0, [(0, dict(up, **{"head.yaw": 0})), (.20, dn), (.36, up), (.56, dn), (.74, dict(up, **{"head.yaw": 0})), (1.05, {"body.pitch": 4, "neck.pitch": -4, "head.pitch": 0, "tail.pitch": 0, "body.y": 0, "head.yaw": 24 * y}), (1.55, {"head.yaw": 24 * y}), (1.68, {"head.yaw": -20 * y}), (2.15, {"head.yaw": -20 * y, "body.pitch": 4, "neck.pitch": -4, "head.pitch": 0, "tail.pitch": 0, "body.y": 0}), (2.5, dict(up, **{"head.yaw": 0})), (2.68, dn), (3.0, {})], st, True)
    a, z = {"foot_l.y": 0, "foot_r.y": 0}, {"foot_l.pitch": 0, "foot_r.pitch": 0}
    C["hop"] = sk.clip(.5, [(0, dict({"body.y": 0, "body.pitch": 0, "neck.pitch": 0, "tail.pitch": 0, "ruffle": 0}, **a, **z)), (.10, dict({"body.y": -.17, "body.pitch": 11, "neck.pitch": 5, "tail.pitch": -9, "ruffle": 0}, **a, **z)), (.17, dict({"body.y": .02, "body.pitch": -3, "foot_l.pitch": 24, "foot_r.pitch": 24}, **a)), (.26, {"body.y": .27, "body.pitch": -9, "neck.pitch": -5, "tail.pitch": 9, "ruffle": 16, "foot_l.y": .24, "foot_r.y": .21, "foot_l.pitch": 26, "foot_r.pitch": 30}),
                            (.36, dict({"body.y": .02, "body.pitch": 0}, **a, **z)), (.41, {"body.y": -.12, "body.pitch": 6, "tail.pitch": -7, "ruffle": 0}), (.5, {"body.y": 0, "body.pitch": 0, "neck.pitch": 0, "tail.pitch": 0})], st)
    fl = dict(air, fold=0.0, tuck=1.0)

    def beat(W, k=1.0):
        """W(lag) is 1 at the top of the stroke: open and flat on the way down, wrist folded on the way up, the hand always late."""
        rise = np.clip(W(-.26), 0, 1)
        return {"w1.up": k * (amp * W(0) + 5), "w2.up": k * (amp * .30 * W(.10) - 24 * rise + 2), "w3.up": k * (amp * .42 * W(.18) - 26 * rise + 4), "w1.tw": k * 11 * W(.24), "w2.sw": -k * 12 * rise, "w3.sw": k * 32 * rise,
                "body.y": -.10 * k * W(.06), "body.pitch": -2.5 * k * W(.3), "head.pitch": 2.5 * k * W(.3), "tail.pitch": 4 * k * W(.4)}
    C["fly"] = sk.clip(per, [], fl, True, lambda p, W: beat(W), 60)
    if "soar" in names:
        C["soar"] = sk.clip(4.0, [(0, {"w1.up": 9, "w2.up": 1, "w3.up": 9, "body.roll": 0, "tail.yaw": 0, "tail.roll": 0, "head.yaw": 0, "body.y": 0}), (1.0, {"w1.up": 11, "w3.up": 13, "body.roll": 5, "tail.roll": -7, "tail.yaw": 5, "head.yaw": 9}), (2.0, {"w1.up": 8, "w2.up": 3, "w3.up": 8, "body.roll": 0, "tail.roll": 0, "tail.yaw": 0, "body.y": .06, "head.yaw": 0}), (3.0, {"w1.up": 11, "w3.up": 14, "body.roll": -5, "tail.roll": 7, "tail.yaw": -5, "head.yaw": -11}), (4.0, {})], dict(fl, **{"w1.tw": 2}), True)
    T = math.ceil((.27 + per) * 60 - 1e-6) / 60
    n = round(T * 60) + 1
    t = np.arange(n) / 60
    on = xf.sm(.14, .26, t)
    lift = lambda p, W: {k: (np.where(x < 0, .45 * x, x) if k[2:] == ".up" else x) * on for k, x in beat(lambda ph, h=1: np.cos(2 * np.pi * ((t - T) / per - ph))).items()}
    C["takeoff"] = sk.clip(T, [(0, {k: 0 for k in air} | {"body.y": 0, "tuck": 0, "fold": 1, "foot_l.pitch": 0, "foot_r.pitch": 0}), (.13, {"body.y": -.22, "body.pitch": 14, "neck.pitch": 8, "tail.pitch": -10, "tuck": 0, "fold": 1, "foot_l.pitch": 0, "foot_r.pitch": 0}), (.22, {"fold": .2}), (.26, {"body.y": .14, "body.pitch": -26, "neck.pitch": 12, "tuck": 0, "fold": 0, "tail.pitch": 22, "foot_l.pitch": 30, "foot_r.pitch": 30}),
                                    (.27 + per * .45, {"body.y": leap * .8, "body.pitch": -14, "tuck": .5, "tail.pitch": 20}), (T, dict(air, **{"body.y": leap, "tuck": 1, "fold": 0}))], dict(st), False, lift, 60)
    return {k: v for k, v in C.items() if k in names}
