"""Six animals: modelled as faceted volumes, legs solved with IK, gaits built from footfall patterns."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *
from .pose import two_bone

FPS = 30.0
LEGS = [("front", "l", 1), ("front", "r", -1), ("hind", "l", 1), ("hind", "r", -1)]
SEG = ("upper", "lower", "cannon", "foot")


def quad_bones():
    b = [("root", None), ("hips", "root"), ("spine", "hips"), ("chest", "spine"), ("neck", "chest"), ("head", "neck"), ("jaw", "head"), ("ear_l", "head"), ("ear_r", "head"), ("tail_1", "hips"), ("tail_2", "tail_1"), ("tail_3", "tail_2")]
    for e, k, _ in LEGS:
        p = "chest" if e == "front" else "hips"
        for s in SEG:
            n = "%s_%s_%s" % (e, s, k)
            b.append((n, p))
            p = n
    return b


def even(d, up, loop, n=14):
    """d: from the hip to the hock over time. Its angle and length are evened out while the foot is off the ground (up); planted frames stay as they are."""
    if not up.any() or len(d) < 5:
        return d
    a, l = np.unwrap(np.arctan2(d[:, 2], -d[:, 1])), np.hypot(d[:, 1], d[:, 2])
    if loop and abs(a[-1] - a[0]) > 1:
        return d
    for _ in range(n):
        for c in (a, l):
            b = np.r_[c[-2], c, c[1]] if loop else np.r_[c[0], c, c[-1]]
            c[up] = ((b[:-2] + 2 * b[1:-1] + b[2:]) / 4)[up]
    return np.stack([d[:, 0], -np.cos(a) * l, np.sin(a) * l], 1)


class Quad(Skel):
    """g: geometry dict. Leg joints are (z, y) in the rest pose: root, mid, carpus/hock, fetlock, and toe contact (z, 0)."""

    fold = {"front": .60, "hind": .72}      # smallest share of its length a lifted leg may fold to
    flex = None         # largest share of its length a lifted leg may stretch to
    swivel = False      # the joints' direction turns with the leg

    def __init__(self, g):
        self.g, self.ext = g, {}
        J = {"root": (0, 0, 0), "hips": g["hips"], "spine": g["spine"], "chest": g["chest"], "neck": g["neck"], "head": g["head"], "jaw": g["jaw"], "tail_1": g["tail"][0], "tail_2": g["tail"][1], "tail_3": g["tail"][2]}
        ex, ey, ez = g["ear"]
        J["ear_l"], J["ear_r"] = (ex, ey, ez), (-ex, ey, ez)
        self.leg = {}
        for e, k, s in LEGS:
            pts = g[e]
            x = g[e + "_x"]
            for n, (z, y) in zip(SEG, pts):
                J["%s_%s_%s" % (e, n, k)] = (s * x, y, z)
            self.leg[e] = [np.array([0, y, z]) for z, y in pts]
        super().__init__(quad_bones(), J)

    def paw_pts(self, e):
        """Heel, contact and tip of the paw relative to the fetlock, measured on the mesh sections."""
        h, toe = self.leg[e][3][1], self.g[e + "_toe"]
        return [np.array([0, -h, z]) for z in (toe - 1.35 * toe, toe, toe + .012)]

    def solve(self, P, t, loop):
        """P: dict of curves (F,), see keys used below. Returns rotations and hips translation."""
        F = len(t)
        v = lambda n, d=0.0: np.broadcast_to(np.asarray(P.get(n, d), float), (F,))
        R3 = lambda n: xf.ypr(v(n + ".yaw"), v(n + ".pitch"), v(n + ".roll"))
        G, X = {"root": np.broadcast_to(np.eye(3), (F, 3, 3))}, {"root": np.zeros((F, 3))}
        J = self.J
        X["hips"] = J["hips"] + np.stack([v("hips.x"), v("hips.y"), v("hips.z")], -1)
        G["hips"] = R3("hips")
        for b in ("spine", "chest", "neck", "head", "jaw", "ear_l", "ear_r", "tail_1", "tail_2", "tail_3"):
            p = self.parent[b]
            X[b] = X[p] + xf.mv(G[p], J[b] - J[p])
            r = R3(b)
            if b == "ear_r":
                r = xf.ypr(-v("ear_r.yaw"), v("ear_r.pitch"), -v("ear_r.roll"))
            G[b] = G[p] @ r
        self.reach = 0
        for e, k, s in LEGS:
            n = ["%s_%s_%s" % (e, q, k) for q in SEG]
            q = "%s_%s" % (e, k)
            p = self.parent[n[0]]
            X[n[0]] = X[p] + xf.mv(G[p], J[n[0]] - J[p])
            L = self.leg[e]
            toe = self.g[e + "_toe"]          # (z of the toe contact ahead of the fetlock)
            hf = L[3][1]
            Rf = xf.rx(v(q + ".foot"))
            Rc = xf.rx(v(q + ".cannon"))
            tl = np.array([0, -hf, toe])
            gnd = np.stack([np.full(F, J[n[3]][0]) + s * v(q + ".x"), v(q + ".y"), J[n[3]][2] + toe + v(q + ".z")], -1)
            fet = gnd - xf.mv(Rf, tl)
            car = fet - xf.mv(Rc, L[3] - L[2])
            a, b = np.linalg.norm(L[1] - L[0]), np.linalg.norm(L[2] - L[1])
            # a lifted leg never folds so far that the knee rides over the back
            d_ = car - X[n[0]]
            l_ = np.linalg.norm(d_, axis=1)
            need = self.fold[e] * (a + b)
            up_ = xf.sm(.0, .05 * L[0][1], v(q + ".y") - .006)
            car = X[n[0]] + d_ * (1 + up_ * (np.maximum(need / np.maximum(l_, 1e-6), 1) - 1))[:, None]
            if self.flex:      # and never stretches until the knee locks
                l_ = np.linalg.norm(car - X[n[0]], axis=1)
                car = X[n[0]] + (car - X[n[0]]) * (1 + up_ * (np.minimum(self.flex * (a + b) / np.maximum(l_, 1e-6), 1) - 1))[:, None]
            if self.swivel:      # a lifted leg swings through evenly instead of rushing past the body within a frame or two
                car = X[n[0]] + even(car - X[n[0]], v(q + ".y") > .003, loop)
            # nor does the paw, wherever it is turned, dip into the snow on its way forward
            pts = self.paw_pts(e)
            low = np.min([(car + xf.mv(Rc, L[3] - L[2]) + xf.mv(Rf, q_))[:, 1] for q_ in pts], 0)
            sw = np.where(v(q + ".y") > .003, 1.0, 0.0)
            car = car + np.stack([0 * low, sw * np.maximum(.007 - low, 0), 0 * low], -1)
            pole = xf.mv(G[p], np.array([0, 0.0, -1.0 if e == "front" else 1.0]))
            if self.swivel:      # square to the leg, so that the joint never snaps over when a leg points straight ahead or behind
                d_ = xf.mv(xf.T(G[p]), car - X[n[0]])
                pole = xf.mv(G[p], np.stack([0 * d_[:, 0], d_[:, 2], -d_[:, 1]], -1) * (-1.0 if e == "front" else 1.0))
            u, w, _, ext = two_bone(X[n[0]], car, a, b, np.broadcast_to(pole, (F, 3)))
            self.reach = max(self.reach, float(ext.max()))
            self.ext[q] = ext, X[n[0]][:, 2] - fet[:, 2]
            G[n[0]] = xf.between(xf.unit(L[1] - L[0]), u)
            G[n[1]] = xf.between(xf.unit(L[2] - L[1]), w)
            G[n[2]], G[n[3]] = Rc, Rf
        rot = {b: G[b] if self.parent[b] is None else xf.T(G[self.parent[b]]) @ G[b] for b in self.names}
        return dict(t=t, rot=rot, pos={"hips": X["hips"]}, loop=loop)


def gait(sk, speed, N, duty, phase, lift, body, mid=(0, 0), cannon=None, foot=None, base=None, k=(.5, .35), fps=FPS):
    """phase: footfall time of fl, fr, hl, hr. lift: (front, hind) in metres. body(p, C) -> extra curves."""
    F = N + 1
    T = N / fps
    p = np.arange(F) / N
    P = dict(base or {})
    cannon = cannon or {"front": ([0, .5, 1], [-24, 4, 34], [0, .35, .75, 1], [34, 96, 30, -24]), "hind": ([0, .5, 1], [-30, 0, 38], [0, .3, .7, 1], [38, 62, 6, -30])}
    foot = foot or ([0, .6, 1], [0, 0, 46], [0, .4, .8, 1], [46, 80, 10, 0])
    for i, (e, s, _) in enumerate(LEGS):
        q = np.mod(p - round(phase[i] * N) / N + 1e-6, 1.0)          # footfalls on whole frames
        d = duty[0 if e == "front" else 1] if isinstance(duty, tuple) else duty
        d = max(2 if fps == FPS else 1, round(d * N)) / N
        on = q <= d + 1e-5
        a, u = np.clip(q / d, 0, 1), np.clip((q - d) / (1 - d), 0, 1)
        half = speed * T * d / 2
        m = mid[0 if e == "front" else 1]
        h = lift[0 if e == "front" else 1]
        z0, z1 = m + half, m - half
        Ts = T * (1 - d)
        h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
        zs = h00 * z1 + h10 * (-speed * Ts * k[0]) + (1 - h00) * z0 + (u ** 3 - u ** 2) * (-speed * Ts * k[1])
        n = "%s_%s" % (e, s)
        P[n + ".z"] = np.where(on, z0 + (z1 - z0) * a, zs)
        P[n + ".y"] = np.where(on, 0, np.maximum(h * np.sin(np.pi * u ** .85) ** 1.3, .006))
        c = cannon[e]
        P[n + ".cannon"] = np.where(on, xf.pchip(c[0], c[1], a), xf.pchip(c[2], c[3], u))
        P[n + ".foot"] = np.where(on, xf.pchip(foot[0], foot[1], a), xf.pchip(foot[2], foot[3], u))
    w = 2 * np.pi
    C = lambda ph, h=1: np.cos(w * h * (p - ph))
    for kx, vv in body(p, C).items():
        P[kx] = np.asarray(P.get(kx, 0)) + vv
    return sk.solve(P, p * T, True)


def keyed(sk, T, keys, base, loop=False):
    F = int(math.ceil(T * FPS - 1e-6)) + 1
    t = np.minimum(np.arange(F) / FPS, T)
    P = {k: np.full(F, float(v)) for k, v in base.items()}
    tr = {}
    for tk, d in keys:
        for k, v in d.items():
            for kk in expand(k):
                tr.setdefault(kk, []).append((tk, v))
    for k, kv in tr.items():
        ts, vs = [a for a, _ in kv], [b for _, b in kv]
        b0 = float(base.get(k, 0))
        if ts[0] > 1e-6:
            ts, vs = [0.0] + ts, [b0] + vs
        if loop and ts[-1] < T - 1e-6:
            ts, vs = ts + [T], vs + [vs[0]]
        elif loop:
            vs[-1] = vs[0]
        P[k] = xf.pchip(ts, vs, t, loop)
    return sk.solve(P, t, loop)


def expand(k):
    """fB / hB / aB: both fronts, both hinds, all four."""
    if k[:3] in ("fB.", "hB.", "aB."):
        e = {"f": ["front"], "h": ["hind"], "a": ["front", "hind"]}[k[0]]
        return ["%s_%s.%s" % (x, s, k[3:]) for x in e for s in "lr"]
    if k.startswith("ears."):
        return ["ear_l." + k[5:], "ear_r." + k[5:]]
    return [k]


# ------------------------------------------------------------------ modelling helpers
def loft_z(S, secs, col, w, n=10, jit=.0, seed=1, cap=True, pw=2.2, ph=.5):
    """Volume along Z. secs: (z, y centre, half width, up, down)."""
    rg = rnd(seed)
    rings = []
    for z, yc, rx, u, d in secs:
        a = (np.arange(n) + ph) * 2 * math.pi / n
        s, c = np.sin(a), np.cos(a)
        x = np.sign(s) * np.abs(s) ** (2 / pw) * rx
        y = np.sign(c) * np.abs(c) ** (2 / pw) * np.where(c > 0, u, d)
        rings.append(np.stack([x, yc + y, np.full(n, float(z))], 1) + rg.uniform(-jit, jit, (n, 3)))
    S.shell(rings, col, w, cap, cap)
    return rings


def spine_w(sk, soft=.10):
    zs = [(sk.J["spine"][2], "hips", "spine"), (sk.J["chest"][2], "spine", "chest")]

    def f(p):
        w = {"hips": 1.0}
        for z, a, b in zs:
            t = float(xf.sm(z - soft, z + soft, p[2]))
            if t:
                w = wmix(w, {b: 1.0}, t)
        return w
    return f


def limb(S, sk, e, radii, cols, n=6, foot=None, extra=0.0):
    """radii: at root, mid-upper, elbow, mid-lower, carpus, mid-cannon, fetlock. cols per band. foot(S, joint, k, s)."""
    L = sk.leg[e]
    for k, s in (("l", 1), ("r", -1)):
        x = sk.g[e + "_x"] * s
        j = [q + np.array([x, 0, 0]) for q in L]
        pts = [j[0], (j[0] + j[1]) / 2, j[1], (j[1] + j[2]) / 2, j[2], (j[2] + j[3]) / 2, j[3]]
        N = ["%s_%s_%s" % (e, q, k) for q in SEG]
        par = "chest" if e == "front" else "hips"
        ws = [{par: .55, N[0]: .45}, {N[0]: 1}, {N[0]: .5, N[1]: .5}, {N[1]: 1}, {N[1]: .5, N[2]: .5}, {N[2]: 1}, {N[2]: .5, N[3]: .5}]
        m = Sculpt()
        rings = []
        for i, (p, r) in enumerate(zip(pts, radii)):
            r = r if isinstance(r, tuple) else (r * .82, r)
            a = (np.arange(n) + .5) * 2 * math.pi / n
            d = xf.unit(pts[min(i + 1, 6)] - pts[max(i - 1, 0)])
            fw = xf.unit(np.array([0, 0, 1.0]) - d * d[2])
            rings.append(p + np.outer(np.sin(a) * r[0], [1, 0, 0]) + np.outer(np.cos(a) * r[1], fw))
        m.shell(rings, lambda i, q: cols[i], ws, True, True)
        S.add(m)
        foot(S, j[3], {N[3]: 1.0}, s)


def hoof(size, col, split=True):
    def f(S, j, w, s):
        h = j[1]
        for d in (1, -1) if split else (0,):
            x = d * size * .42
            sz = size * (.40 if split else .75)
            m = Sculpt()
            m.shell([np.array([[j[0] + x - sz, 0, j[2] - size * .55], [j[0] + x + sz, 0, j[2] - size * .55], [j[0] + x + sz * 1.05, 0, j[2] + size * .75], [j[0] + x, 0, j[2] + size * 1.25], [j[0] + x - sz * 1.05, 0, j[2] + size * .75]]),
                     np.array([[j[0] + x * .8 - sz * .8, h * .98, j[2] - size * .5], [j[0] + x * .8 + sz * .8, h * .98, j[2] - size * .5], [j[0] + x * .8 + sz * .8, h * .95, j[2] + size * .30], [j[0] + x * .8, h * .90, j[2] + size * .55], [j[0] + x * .8 - sz * .8, h * .95, j[2] + size * .30]])], col, w, True, True)
            S.add(m)
    return f


def paw(size, col, length=1.0):
    def f(S, j, w, s):
        h = j[1]
        x0 = j[0]
        m = Sculpt()
        m.shell([np.array([[x0 - size * .8, 0, j[2] - size * .7], [x0 + size * .8, 0, j[2] - size * .7], [x0 + size * .95, 0, j[2] + size * .8 * length], [x0, 0, j[2] + size * 1.5 * length], [x0 - size * .95, 0, j[2] + size * .8 * length]]),
                 np.array([[x0 - size * .75, h * .75, j[2] - size * .75], [x0 + size * .75, h * .75, j[2] - size * .75], [x0 + size * .85, h * .62, j[2] + size * .7 * length], [x0, h * .55, j[2] + size * 1.25 * length], [x0 - size * .85, h * .62, j[2] + size * .7 * length]]),
                 np.array([[x0 - size * .5, h * 1.2, j[2] - size * .5], [x0 + size * .5, h * 1.2, j[2] - size * .5], [x0 + size * .5, h * 1.15, j[2] + size * .2], [x0, h * 1.12, j[2] + size * .4], [x0 - size * .5, h * 1.15, j[2] + size * .2]])], col, w, True, True)
        S.add(m)
    return f


def tuft(S, base, d, l, wd, out, col, w, th=.3):
    d = xf.unit(np.array(d, float))
    b = np.array(base, float)
    S.clump([b, b + d * l * .45, b + d * l], [wd * .8, wd, 0], [wd * th, wd * th, 0], out, col, w)


def eyes(S, x, y, z, r, w, col=lin("#1E1A20"), glint=True, out=(1, .1, .35)):
    o = xf.unit(np.array(out, float))
    for s in (1, -1):
        n = o * [s, 1, 1]
        u = xf.unit(np.cross([0, 1, 0], n))
        v = np.cross(n, u)
        c = np.array([x * s, y, z])
        q = [c + n * .003 + u * a * r + v * b * r * .8 for a, b in ((-1.2, 0), (-.4, .8), (.5, .8), (1.2, .1), (.5, -.7), (-.5, -.7))]
        i = S.add_v(q, w)
        f = [i + k for k in range(6)]
        S.add_f(f, col)
        if glint:
            q = [c + n * .0045 + u * a * r + v * b * r for a, b in ((-.1, .15), (.25, .15), (.25, .45), (-.1, .45))]
            i = S.add_v(q, w)
            S.add_f([i, i + 1, i + 2, i + 3], lin("#D8DCE8"))


def ear(S, sk, k, l, wd, d, col, inn):
    s = 1 if k == "l" else -1
    j = sk.J["ear_" + k]
    dd = xf.unit(np.array(d, float) * [s, 1, 1])
    out = xf.unit(np.array([s * .35, 0, 1.0]))
    out = xf.unit(out - dd * (out @ dd))
    sd = np.cross(dd, out)
    w = {"ear_" + k: 1.0}
    p = [j - sd * wd * .42, j + sd * wd * .42, j + dd * l * .45 - sd * wd * .5, j + dd * l * .45 + sd * wd * .5, j + dd * l, j + dd * l * .35 - out * wd * .35, j + dd * l * .12 + out * .001 - out * wd * .1]
    s0 = S.mark()
    i = S.add_v(p, w)
    fr = [(0, 1, 6), (1, 3, 6), (3, 4, 6), (4, 2, 6), (2, 0, 6)]
    bk = [(0, 2, 5), (2, 4, 5), (4, 3, 5), (3, 1, 5), (1, 0, 5)]
    for q in fr:
        S.add_f([i + a for a in q], inn)
    for q in bk:
        S.add_f([i + a for a in q], col)
    S._outward(s0)


# ------------------------------------------------------------------ clip sets
def walk_body(b, yaw=3, roll=2, nod=5, tail=10):
    """b: bob in metres. Walk: two bobs per stride, head nods with the forefeet."""
    return lambda p, C: {"hips.y": b * C(.12, 2), "hips.yaw": yaw * C(.10), "hips.roll": roll * C(.30), "spine.yaw": -yaw * .9 * C(.12), "chest.yaw": -yaw * .6 * C(.15), "chest.roll": -roll * 1.4 * C(.35), "hips.pitch": .8 * C(.2, 2), "chest.pitch": -1.2 * C(.22, 2),
                         "neck.pitch": nod * C(.30, 2), "head.pitch": -nod * .7 * C(.36, 2), "neck.yaw": yaw * .6 * C(.2), "tail_1.yaw": tail * C(.25), "tail_2.yaw": tail * 1.2 * C(.37), "tail_3.yaw": tail * 1.2 * C(.48), "ears.pitch": 0 * p}


def run_body(b, flex, neck=8, tail=14, pitch=5):
    """Gallop: the back coils when the hind legs reach under, uncoils as they drive."""
    return lambda p, C: {"hips.y": b * C(.36) + b * .35 * C(.1, 2), "hips.pitch": -flex * .55 * C(.02) + pitch * .4 * C(.3), "spine.pitch": flex * .55 * C(.03), "chest.pitch": flex * .50 * C(.05) - pitch * C(.28), "neck.pitch": -neck * C(.12), "head.pitch": neck * .8 * C(.18),
                         "hips.z": b * .5 * C(.62), "tail_1.pitch": tail * C(.22), "tail_2.pitch": tail * 1.1 * C(.36), "tail_3.pitch": tail * C(.50), "ears.pitch": -8 * C(.3)}


def beast(name, fn="build"):
    """The animals of the turnaround sheets are modelled next door, in tools/art/creatures/beasts, on this module's rig and gaits: loaded when needed."""
    import importlib
    import os
    import sys
    d = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "creatures"))
    if d not in sys.path:
        sys.path.append(d)
    return getattr(importlib.import_module("beasts." + name), fn)()


# ================================================================== REINDEER
def reindeer():
    return beast("reindeer")


def reindeer_cow():
    return beast("reindeer", "cow")


# ================================================================== FOX, WOLF, HARE
def fox():
    return beast("arctic_fox")


def wolf():
    return beast("black_wolf")


def hare():
    return beast("hare")


# ================================================================== BIRDS
def bird(k, col, dark, head_c, beak, breast, tail_c, span=1.0, hook=False, eye=lin("#2A2228"), leg_c=lin("#3A3640"), chunky=1.0, flap=(.40, 38)):
    """Rest pose: standing, wings spread along X, chord along Z. k scales a 0.42 m bird."""
    v = lambda *a: np.array(a, float) * k
    J = {"root": v(0, 0, 0), "body": v(0, .20, .0), "neck": v(0, .275, .105), "head": v(0, .335, .150), "jaw": v(0, .325, .175), "tail": v(0, .165, -.135), "leg_l": v(.035, .145, .005), "leg_r": v(-.035, .145, .005), "foot_l": v(.035, .015, .010), "foot_r": v(-.035, .015, .010)}
    sp = span
    A = [v(.050, .245, .065), v(.050 + .165 * sp, .262, .085), v(.050 + .36 * sp, .258, .070), v(.050 + .60 * sp, .245, -.01)]
    bones = [("root", None), ("body", "root"), ("neck", "body"), ("head", "neck"), ("jaw", "head"), ("tail", "body"), ("leg_l", "body"), ("foot_l", "leg_l"), ("leg_r", "body"), ("foot_r", "leg_r")]
    for s, q in ((1, "l"), (-1, "r")):
        p = "body"
        for i in range(3):
            n = "wing_%s_%d" % (q, i + 1)
            bones.append((n, p))
            J[n] = A[i] * [s, 1, 1]
            p = n
        bones.append(("fold_" + q, "body"))
        J["fold_" + q] = v(s * .050, .245, .065)
    sk = Skel(bones, J)
    S = Sculpt()
    c = chunky
    bw = lambda p: (lambda t, h, a: nw(("body", 1 - max(t, a)), ("neck", t * (1 - h)), ("head", h * t), ("tail", a)))(float(xf.sm(.085 * k, .135 * k, p[2])), float(xf.sm(.13 * k, .165 * k, p[2])), float(xf.sm(-.10 * k, -.16 * k, p[2])))
    m = Sculpt()
    z = lambda *a: tuple(x * k for x in a)
    loft_z(m, [z(-.17, .165, .020, .012, .016), z(-.12, .180, .045 * c, .034, .040), z(-.04, .200, .066 * c, .050, .066), z(.04, .222, .070 * c, .056, .074), z(.10, .262, .054 * c, .050, .062), z(.14, .308, .040, .036, .044)], lambda i, j: (col if j in (0, 1, 2, 7, 8, 9) else breast) if i < 4 else head_c, bw, 10, .002 * k, 4)
    S.add(m)
    hw = {"head": 1.0}
    h = J["head"]
    m = Sculpt()
    loft_z(m, [z(-.035, -.004, .026, .024, .026), z(.0, .006, .036, .032, .034), z(.03, .004, .032, .026, .028), z(.048, -.002, .018, .014, .018)], head_c, hw, 8, 0, 5)
    S.add(m, None, h)
    if hook:
        S.pole([h + v(0, .004, .040), h + v(0, .002, .072), h + v(0, -.014, .090), h + v(0, -.030, .088)], [.015 * k, .012 * k, .007 * k, .001], beak, 6, hw)
        S.pole([h + v(0, -.010, .038), h + v(0, -.014, .068)], [.009 * k, .003 * k], dk(beak, .2), 5, {"jaw": 1.0})
    else:
        S.pole([h + v(0, .004, .038), h + v(0, .000, .075), h + v(0, -.012, .105)], [.013 * k, .010 * k, .001], beak, 6, hw)
        S.pole([h + v(0, -.008, .036), h + v(0, -.014, .090)], [.009 * k, .001], dk(beak, .2), 5, {"jaw": 1.0})
    eyes(S, h[0] + .031 * k, h[1] + .010 * k, h[2] + .018 * k, .0070 * k, hw, eye, True, (1, .1, .4))
    if hook:     # brow ridge
        for s in (1, -1):
            S.block(h + v(s * .030, .021, .018), v(.012, .006, .030), dk(head_c, .1), xf.ry(s * 20), w=hw)
    for i in range(5):       # nape and breast feathers
        s = (i % 3) - 1
        tuft(S, v(s * .03, .285 - .012 * i, .10 - .016 * i), (s * .3, -.4, -1), .055 * k, .035 * k, (s * .4, 1, 0), head_c if i < 3 else col, bw)
    # tail fan
    for i in range(5):
        a = (i - 2) * 11
        d = xf.ry(a) @ np.array([0, -.10, -1.0])
        S.clump([v(0, .170, -.12) + d * .01 * k, v(0, .170, -.12) + d * .11 * k, v(0, .170, -.12) + d * .175 * k, v(0, .170, -.12) + d * .195 * k], [.026 * k, .044 * k, .046 * k, .004 * k], [.003 * k] * 3 + [.001], (0, 1, .0), tail_c if i % 2 else lt(tail_c, .08), {"tail": 1.0}, tip=False)
    for s, q in ((1, "l"), (-1, "r")):
        lw = lambda a, b: {("leg_" + q): a, ("foot_" + q): b}
        S.pole([v(s * .034, .170, .004), v(s * .036, .115, .002), v(s * .035, .075, .004)], [.024 * k, .019 * k, .008 * k], col if not hook else breast, 6, {"leg_" + q: 1.0})
        S.pole([v(s * .035, .085, .004), v(s * .035, .015, .010)], [.006 * k, .005 * k], leg_c, 5, [lw(1, 0), lw(.5, .5)])
        for a in (-28, 0, 28, 180):
            d = xf.ry(a) @ np.array([0, 0, 1.0])
            b = v(s * .035, .012, .010)
            S.pole([b, b + d * .030 * k + v(0, -.002, 0), b + d * .046 * k + v(0, -.010, 0)], [.0060 * k, .0050 * k, .001], leg_c, 3, {"foot_" + q: 1.0})
    # wings
    m = Sculpt()

    def along(t):
        t = min(max(t, 0), 2.999)
        i = int(t)
        return A[i] + (A[i + 1] - A[i]) * (t - i)

    def wt(t):
        w = {"wing_l_1": 1.0}
        for i in (1, 2):
            u = float(xf.sm(i - .2, i + .2, t))
            if u:
                w = wmix(w, {"wing_l_%d" % (i + 1): 1.0}, u)
        return w
    ts = [0, .5, 1, 1.5, 2, 2.5, 2.95]
    m.pole([along(t) for t in ts], [(a * k, b * k) for a, b in ((.026, .018), (.024, .016), (.022, .015), (.018, .012), (.015, .010), (.010, .006), (.003, .002))], col, 5, [wt(t) for t in ts], up=(0, 1, 0))

    def feather(t, l, wd, ang, y, cc, tc):
        b = along(t) + v(0, y, -.004)
        d = np.array([math.sin(math.radians(ang)), -.03, -math.cos(math.radians(ang))])
        m.clump([b, b + d * l * .5 * k, b + d * l * .86 * k, b + d * l * k], [wd * .7 * k, wd * k, wd * .9 * k, wd * .12 * k], [.0035 * k, .0045 * k, .003 * k, .001 * k], (0, 1, 0), cc, wt(t), tip=False)
    for i in range(6):
        feather(2.03 + i * .17, (.225 - .012 * i) * (.75 + .25 * sp), .056, 20 + i * 9.5, -.004 + .002 * (i % 2), dark if i % 2 else dk(dark, .12), dark)
    for i in range(6):
        feather(.12 + i * .345, .108 + .010 * i, .070 * (.7 + .3 * sp), i * 2.5, -.003 + .002 * (i % 2), dark if i % 2 else mix(dark, col, .5), dark)
    for i in range(5):
        feather(.12 + i * .48, .078, .074 * (.7 + .3 * sp), 2 + i * 5, .007 + .002 * (i % 2), col if i % 2 else lt(col, .10), col)
    S.add(m)
    o = Sculpt()
    o.merge(m, np.diag([-1.0, 1, 1]))
    o.w = [{b.replace("_l_", "_r_"): x for b, x in w.items()} for w in o.w]
    S.merge(o)

    # the closed wing: a shield of coverts over long flight feathers, on its own bone. It swaps with the spread wing by scale.
    m = Sculpt()
    fw_ = {"fold_l": 1.0}
    out = [(.092, .262, .050), (.02, .272, .048), (-.075, .245, .044), (-.150, .205, .036), (-.115, .158, .050), (-.02, .140, .064), (.065, .165, .064), (.105, .215, .058)]
    rim = m.add_v([v(x * c, y, z_) for z_, y, x in out], fw_)
    cen = m.add_v([v(.092 * c, .212, .045), v(.080 * c, .198, -.055)], fw_)
    inn = m.add_v([v(.040, .20, -.02)], fw_)
    sh = lambda i: col if i in (6, 7, 0) else (lt(col, .10) if i in (1, 5) else mix(col, dark, .6))
    for i in range(8):
        a, b = rim + i, rim + (i + 1) % 8
        near = cen if i in (0, 5, 6, 7) else cen + 1
        m.add_f([a, b, near], sh(i))
        m.add_f([b, a, inn], dark)
    m.add_f([rim + 1, cen + 1, cen], col)
    m.add_f([rim + 5, cen, cen + 1], col)
    m._outward(0)
    for z_, y, x, l, an_, wd_, cc in ((-.04, .188, .069, .165, -17, .060, mix(dark, col, .45)), (-.07, .218, .058, .205, -22, .046, dark), (-.08, .234, .046, .225, -23, .040, dk(dark, .15))):
        d = xf.unit(np.array([-.17, math.sin(math.radians(an_)), -math.cos(math.radians(an_))]))
        b = v(x * c, y, z_)
        m.clump([b, b + d * l * .5 * k, b + d * l * .85 * k, b + d * l * k], [wd_ * .8 * k, wd_ * k, wd_ * .8 * k, wd_ * .15 * k], [.006 * k, .007 * k, .005 * k, .001], (1, .25, 0), cc, fw_, tip=False)
    S.add(m)
    o = Sculpt()
    o.merge(m, np.diag([-1.0, 1, 1]))
    o.w = [{"fold_r": 1.0} for _ in o.w]
    S.merge(o)

    # ---- clips. wing: up (deg), sweep back (deg), twist
    # folded: upper arm back, forearm forward to the breast, hand back along the flank; feathers always trail down and back
    LAY = xf.fold_chain([((.30, .02, -1), (0, -1, -.3)), ((.06, -.44, .90), (.05, -.90, -.44)), ((-.10, .30, -.95), (0, -.95, -.30))], True)
    FOLD = {"fold": 1}
    OPEN = {"fold": 0, "w1.up": 6, "w1.sw": 0, "w1.tw": 0, "w2.up": 0, "w2.sw": 0, "w3.up": 0, "w3.sw": 0}
    AIR = {"legs": 78, "feet": 40, "body.pitch": 12, "tail.pitch": 0, "neck.pitch": 16, "head.pitch": -20}

    def clip(T, keys, base, loop=False):
        F = int(math.ceil(T * FPS - 1e-6)) + 1
        t = np.minimum(np.arange(F) / FPS, T)
        tr = {n: [(0, x)] for n, x in base.items()}
        for n in {n for _, d in keys for n in d}:
            kv = [(a, d[n]) for a, d in keys if n in d]
            if kv[0][0] > 1e-6:
                kv = [(0, base.get(n, 0))] + kv
            if loop and kv[-1][0] < T - 1e-6:
                kv.append((T, kv[0][1]))
            elif loop:
                kv[-1] = (T, kv[0][1])
            tr[n] = kv
        g_ = lambda n: xf.pchip([a for a, _ in tr[n]], [b for _, b in tr[n]], t, loop) if n in tr else np.zeros(F)
        r = {"root": np.broadcast_to(np.eye(3), (F, 3, 3))}
        for b in ("body", "neck", "head", "jaw", "tail"):
            r[b] = xf.ypr(g_(b + ".yaw"), g_(b + ".pitch"), g_(b + ".roll"))
        for s, q in ((1, "l"), (-1, "r")):
            r["leg_" + q] = xf.rx(g_("legs"))
            r["foot_" + q] = xf.rx(g_("feet"))
            for i in (1, 2, 3):
                m_ = np.diag([s, 1.0, 1.0])
                o_ = xf.rz(s * g_("w%d.up" % i)) @ xf.ry(s * g_("w%d.sw" % i)) @ xf.rx(g_("w%d.tw" % i))
                r["wing_%s_%d" % (q, i)] = xf.blend(o_, np.broadcast_to(m_ @ LAY[i - 1] @ m_, o_.shape), np.clip(g_("fold"), 0, 1))
        f_ = np.clip(g_("fold"), 0, 1)
        sc = {}
        for s, q in ((1, "l"), (-1, "r")):
            r["fold_" + q] = xf.rz(s * g_("ruffle")) @ xf.ry(-s * .4 * g_("ruffle"))
            sc["wing_%s_1" % q] = np.repeat(np.maximum(xf.sm(.75, .25, f_), .01)[:, None], 3, 1)
            sc["fold_" + q] = np.repeat(np.maximum(xf.sm(.35, .75, f_), .01)[:, None], 3, 1)
        pos = J["body"] + np.stack([g_("x") * k, g_("y") * k, g_("z") * k], -1)
        return dict(t=t, rot=r, pos={"body": pos}, scale=sc, loop=loop)
    st = dict(FOLD, **{"body.pitch": -8, "legs": 8, "neck.pitch": 0, "head.pitch": 8, "tail.pitch": -4})
    C = {}
    C["idle"] = clip(3.2, [(0, {"head.yaw": 0, "head.pitch": 8, "neck.pitch": 0, "y": 0, "tail.pitch": -4}), (.30, {"head.yaw": 0}), (.40, {"head.yaw": 34, "head.pitch": 4}), (1.0, {"head.yaw": 34, "y": -.003}), (1.1, {"head.yaw": 26, "head.pitch": 12, "head.roll": 0}), (1.22, {"head.roll": 16}), (1.6, {"head.roll": 16, "head.yaw": 26, "tail.pitch": -4}), (1.7, {"head.roll": 0, "head.yaw": -30, "head.pitch": 6, "tail.pitch": 8}),
                           (1.85, {"tail.pitch": -4}), (2.4, {"head.yaw": -30, "neck.pitch": 0, "y": .002}), (2.5, {"head.yaw": -12, "neck.pitch": -8, "ruffle": 0}), (2.60, {"ruffle": 13}), (2.68, {"ruffle": 4}), (2.76, {"ruffle": 12}), (2.88, {"ruffle": 0}), (2.9, {"head.yaw": 0, "neck.pitch": 0}), (3.2, {})], st, True)
    C["look"] = clip(1.4, [(0, {"head.yaw": 0}), (.12, {"head.yaw": 50, "neck.pitch": -8}), (.6, {"head.yaw": 50}), (.72, {"head.yaw": -46}), (1.2, {"head.yaw": -46, "neck.pitch": -8}), (1.4, {"head.yaw": 0, "neck.pitch": 0})], st)
    C["graze"] = clip(1.8, [(0, {"body.pitch": 34, "neck.pitch": 40, "head.pitch": 10, "tail.pitch": -18, "legs": -34}), (.2, {"body.pitch": 42, "neck.pitch": 54, "legs": -42}), (.36, {"body.pitch": 32, "neck.pitch": 34, "legs": -32, "head.yaw": 0}), (.55, {"body.pitch": 42, "neck.pitch": 54, "legs": -42}), (.8, {"body.pitch": 6, "neck.pitch": 0, "legs": -6, "head.yaw": 20}), (1.3, {"body.pitch": 6, "neck.pitch": -2, "legs": -6, "head.yaw": -22}), (1.8, {"head.yaw": 0})], st, True)
    C["hop"] = clip(.5, [(0, {"y": 0, "body.pitch": -8, "legs": 8}), (.10, {"y": -.030, "body.pitch": 12, "legs": -12, "neck.pitch": 10, "tail.pitch": -14}), (.24, {"y": .085, "body.pitch": -14, "legs": 30, "feet": 24, "neck.pitch": -6, "tail.pitch": 10, "ruffle": 24}), (.36, {"y": -.018, "body.pitch": 2, "legs": -2, "feet": 0, "ruffle": 0, "tail.pitch": -10}), (.5, {"y": 0, "body.pitch": -8, "legs": 8, "neck.pitch": 0, "tail.pitch": -4})], st)
    per, amp = flap
    fl = dict(OPEN, **AIR)
    n = 4.0
    # downstroke with the wing open, upstroke with the wrist folded and the tip trailing
    C["fly"] = clip(per, [(0, {"w1.up": amp, "w2.up": 8, "w3.up": 10, "w2.sw": 0, "w3.sw": 0, "y": -.02, "w1.tw": -4}), (per * .22, {"w1.up": 4, "w2.up": 10, "w3.up": 22, "w1.tw": 10, "y": .0}), (per * .45, {"w1.up": -amp * .85, "w2.up": -10, "w3.up": 4, "y": .035, "w1.tw": 6, "w2.sw": 0, "w3.sw": 4}), (per * .70, {"w1.up": -4, "w2.up": -30, "w3.up": -42, "w2.sw": -16, "w3.sw": 34, "w1.tw": -14, "y": .012}), (per, {})], fl, True)
    C["soar"] = clip(3.6, [(0, {"w1.up": 8, "w2.up": 2, "w3.up": 8, "body.roll": 0, "tail.yaw": 0, "y": 0}), (.9, {"w1.up": 11, "w3.up": 12, "body.roll": 4, "tail.roll": -6, "tail.yaw": 4, "head.yaw": 8}), (1.8, {"w1.up": 7, "w2.up": 4, "w3.up": 7, "body.roll": 0, "tail.roll": 0, "y": .02, "head.yaw": 0}), (2.7, {"w1.up": 10, "w3.up": 13, "body.roll": -4, "tail.roll": 6, "tail.yaw": -4, "head.yaw": -10}), (3.6, {})], fl, True)
    C["takeoff"] = clip(.7, [(0, {"y": 0}), (.14, {"y": -.050, "body.pitch": 14, "legs": -14, "neck.pitch": 12, "w1.up": 40, "fold": .75}), (.28, {"y": .06, "body.pitch": -34, "legs": 30, "feet": 30, "w1.up": 62, "fold": 0, "w2.up": 10, "w3.up": 12, "neck.pitch": 10}), (.40, {"y": .20, "w1.up": -44, "w2.up": -6, "w3.up": 14, "legs": 44, "body.pitch": -24}),
                             (.54, {"w1.up": 52, "w2.up": -8, "w3.up": -16, "y": .22, "legs": 66, "body.pitch": -6}), (.64, {"w1.up": -20}), (.7, dict({"w1.up": -amp * .4, "w2.up": 0, "w3.up": 12, "y": .22}, **AIR))], st)
    return sk, S, C, {"hop": .4, "fly": 9.0} if not hook else {"fly": 9.0, "soar": 12.0}


def raven():
    return bird(1.15, lin("#3B3D50"), lin("#2A2B3B"), lin("#34364A"), lin("#23232D"), lin("#303244"), lin("#272838"), 1.05, eye=lin("#C9CBD8"), flap=(.40, 40))


def eagle():
    return bird(1.75, lin("#6B5648"), lin("#46393A"), lin("#C9B08A"), lin("#D9A548"), lin("#5D4A42"), lin("#D9D2CC"), 1.42, True, eye=lin("#E3B552"), leg_c=lin("#D1A04C"), chunky=1.08, flap=(.80, 34))


ALL = {f.__name__: f for f in (reindeer, reindeer_cow, fox, wolf, hare, raven, eagle)}
