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


class Quad(Skel):
    """g: geometry dict. Leg joints are (z, y) in the rest pose: root, mid, carpus/hock, fetlock, and toe contact (z, 0)."""

    flex = None         # largest share of its length a lifted leg may stretch to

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
            need = (.72 if e == "hind" else .60) * (a + b)
            up_ = xf.sm(.0, .05 * L[0][1], v(q + ".y") - .006)
            car = X[n[0]] + d_ * (1 + up_ * (np.maximum(need / np.maximum(l_, 1e-6), 1) - 1))[:, None]
            if self.flex:      # and never stretches until the knee locks
                l_ = np.linalg.norm(car - X[n[0]], axis=1)
                car = X[n[0]] + (car - X[n[0]]) * (1 + up_ * (np.minimum(self.flex * (a + b) / np.maximum(l_, 1e-6), 1) - 1))[:, None]
            # nor does the paw, wherever it is turned, dip into the snow on its way forward
            pts = self.paw_pts(e)
            low = np.min([(car + xf.mv(Rc, L[3] - L[2]) + xf.mv(Rf, q_))[:, 1] for q_ in pts], 0)
            sw = np.where(v(q + ".y") > .003, 1.0, 0.0)
            car = car + np.stack([0 * low, sw * np.maximum(.007 - low, 0), 0 * low], -1)
            pole = xf.mv(G[p], np.array([0, 0.0, -1.0 if e == "front" else 1.0]))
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


# ================================================================== REINDEER
def reindeer():
    g = dict(hips=(0, 1.02, -.42), spine=(0, 1.03, -.08), chest=(0, 1.02, .30), neck=(0, 1.10, .52), head=(0, 1.40, .80), jaw=(0, 1.33, .84), ear=(.050, 1.448, .770), tail=((0, 1.09, -.70), (0, 1.04, -.77), (0, .98, -.81)),
             front=[(.36, .86), (.27, .635), (.31, .36), (.285, .085)], front_x=.125, front_toe=.050, hind=[(-.44, .93), (-.32, .66), (-.565, .43), (-.52, .085)], hind_x=.125, hind_toe=.050)
    sk = Quad(g)
    S = Sculpt()
    CO, CD, PALE = lin("#8D7567"), lin("#685549"), lin("#DCD0C4")
    HF = lin("#4A3F42")
    w = spine_w(sk, .13)
    # barrel: pale back and rump patch, darker flank, by side of the loft
    secs = [(-.72, 1.03, .06, .06, .09), (-.66, 1.02, .145, .115, .16), (-.50, 1.02, .180, .140, .205), (-.28, 1.01, .185, .140, .225), (-.02, 1.00, .195, .140, .245), (.22, 1.01, .185, .150, .245), (.42, 1.04, .155, .150, .235), (.56, 1.09, .110, .120, .20)]
    pal = lambda i, j: (PALE if (i < 2 or i > 4) else mix(PALE, CO, .25)) if j in (0, 1, 8, 9) else (mix(CO, PALE, .35) if j in (2, 7) else (CO if i > 0 else PALE))
    loft_z(S, secs, pal, w, 10, .008, 4)
    # neck and mane
    nk = [(.44, 1.07, .125, .145, .215), (.56, 1.16, .100, .120, .180), (.68, 1.28, .080, .095, .135), (.80, 1.395, .066, .075, .095)]
    nw_ = lambda p: (lambda t, h: nw(("chest", 1 - t), ("neck", t * (1 - h)), ("head", h)))(float(xf.sm(.46, .62, p[2])), float(xf.sm(.74, .84, p[2])))
    loft_z(S, nk, lambda i, j: PALE if j not in (4, 5) else lt(PALE, .2), nw_, 10, .006, 5)
    rg = rnd(3)
    for i in range(16):
        u = (i % 8) / 7
        s = -1 if i < 8 else 1
        b = np.array([s * (.030 + .045 * (1 - u)), 1.29 - .30 * u, .690 - .20 * u])
        tuft(S, b, (s * .10, -1, .04 - .05 * u), .15 + .09 * u + rg.uniform(-.02, .03), .075, (s * .5, 0, 1), PALE if i % 3 else lt(PALE, .25), nw_)
    for i in range(6):
        s = 1 if i % 2 else -1
        tuft(S, (s * .10, 1.02 - .05 * (i // 2), .50 - .04 * (i // 2)), (s * .2, -1, .1), .22, .09, (s, 0, .6), PALE if i % 3 else CO, nw_)
    # head
    hw = {"head": 1.0}
    hh = np.array(g["head"])
    hc = lambda i, j: (lt(CO, .05) if j in (0, 9, 1, 8) else (mix(CO, PALE, .5) if i < 3 else CD)) if i < 4 else dk(CD, .15)
    R = [(-.075, .015, .060, .055, .085), (.0, .030, .070, .060, .095), (.085, .015, .062, .052, .080), (.175, -.022, .046, .040, .052), (.255, -.055, .040, .036, .038), (.290, -.065, .028, .024, .026)]
    m = Sculpt()
    loft_z(m, R, hc, hw, 10, .002, 6)
    S.add(m, xf.rx(12), hh)
    jm = Sculpt()
    loft_z(jm, [(.02, -.055, .034, .02, .028), (.13, -.075, .026, .018, .018), (.225, -.086, .020, .014, .010)], PALE, {"jaw": 1.0}, 6, 0, 7)
    S.add(jm, xf.rx(12), hh)
    eyes(S, .064, 1.418, .855, .015, hw)
    nz = hh + xf.rx(12) @ np.array([0, -.055, .286])
    S.block(nz, (.044, .026, .014), lin("#2E282E"), xf.rx(12), .004, w=hw)
    for k in "lr":
        ear(S, sk, k, .125, .062, (1, .22, -.30), CO, mix(PALE, BLUSH, .3))
        s = 1 if k == "l" else -1
        q = lambda x, y, z: np.array([s * x, y, z]) + hh
        q = lambda x, y, z, s=s: np.array([s * x * 1.25, y * (.80 if y > .12 else 1), z * 1.15 - .01]) + hh       # wide and swept back, not tall
        antler = lambda pts, rad, *a_: S.pole(pts, [r_ * 1.25 for r_ in rad], *a_)
        AN = lin("#6E564A")
        antler([q(.030, .075, -.015), q(.075, .18, -.075), q(.165, .33, -.155), q(.225, .52, -.135), q(.205, .70, -.045)], [.019, .018, .016, .013, .006], AN, 5, hw)
        antler([q(.050, .120, -.035), q(.075, .17, .09), q(.060, .25, .175)], [.014, .011, .005], AN, 5, hw)
        antler([q(.060, .25, .175) - [0, .035, .03], q(.105, .25, .20)], [.009, .003], lt(AN, .1), 4, hw)
        antler([q(.165, .33, -.155), q(.255, .39, -.215), q(.315, .49, -.215)], [.012, .010, .004], AN, 5, hw)
        antler([q(.215, .49, -.140), q(.30, .59, -.125), q(.325, .68, -.075)], [.012, .009, .003], lt(AN, .12), 5, hw)
        antler([q(.222, .57, -.115), q(.150, .66, -.10), q(.130, .74, -.06)], [.010, .008, .003], AN, 4, hw)
    # legs
    limb(S, sk, "front", [(.070, .100), (.062, .082), (.050, .058), (.034, .038), (.032, .037), (.021, .025), (.026, .030)], [CO, CO, CD, CD, mix(CD, PALE, .2), PALE], 6, hoof(.052, HF))
    limb(S, sk, "hind", [(.085, .150), (.080, .120), (.056, .080), (.036, .046), (.034, .042), (.022, .028), (.027, .031)], [CO, CO, CD, CD, mix(CD, PALE, .2), PALE], 6, hoof(.052, HF))
    for i, (d, l) in enumerate((((0, -.7, -1), .15), ((.35, -1, -.8), .12), ((-.35, -1, -.8), .12))):
        tuft(S, (.02 * (i - 1), 1.07, -.70), d, l, .075, (0, .6, -1), lt(PALE, .2), {"tail_1": 1.0})
    # blanket and harness
    B = Sculpt()
    loft_z(B, secs, PALE, w, 10, 0, 4)
    BC = [BVH_ring(secs, z, .012) for z in (-.34, -.12, .12)]
    an = [-126, -92, -48, 0, 48, 92, 126]
    grid = np.array([[BC[i](a, .014 if abs(a) < 120 else .030) for i in range(3)] for a in an])
    S.sheet(np.swapaxes(grid, 0, 1), RUST, .010, ref=(0, .95, 0), w=w, top=True, edge=RUST_D)
    for s in (1, -1):
        pts = [(-.085, 0), (-.045, .055), (-.028, .035), (0, .085), (.030, .035), (.045, .052), (.085, 0)]
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.array(a), np.array(b)
            d = xf.unit(b - a)
            n = np.array([-d[1], d[0]]) * .008
            put = lambda q: BVH_side(BC, s, -.11 + q[0], .905 + q[1])
            q = [put(a + n), put(b + n), put(b - n), put(a - n)]
            i0 = S.add_v(q)
            S.weigh(i0, w)
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            nr = np.cross(q[1] - q[0], q[2] - q[0])
            S.add_f(f if nr[0] * s > 0 else f[::-1], FUR_D)
    for z0, z1, wd in ((.16, .17, .036), (.40, .22, .034)):
        path = [(a, z0 + (z1 - z0) * abs(a) / 180) for a in range(-180, 180, 24)]
        girth(S, secs, path, wd, LEA, w)
    C = {}
    b = {"ears.roll": 0, "tail_1.pitch": 0}
    stand = {"front_l.z": .03, "front_r.z": -.03, "hind_l.z": -.04, "hind_r.z": .05}
    C["idle"] = keyed(sk, 4.0, [(0, {"chest.pitch": 0, "neck.pitch": 0, "head.pitch": 2, "hips.y": -.006, "ear_l.yaw": 0, "ear_r.yaw": 0, "tail_1.yaw": 0, "head.yaw": 0}),
                                (.9, {"chest.pitch": -1.0, "neck.pitch": -2.5, "hips.y": 0, "ear_l.yaw": 25, "head.yaw": 5}), (1.3, {"ear_l.yaw": 0, "tail_1.yaw": 18}), (1.6, {"tail_1.yaw": -18, "ear_r.yaw": 0}), (1.9, {"tail_1.yaw": 0, "ear_r.yaw": 28}),
                                (2.2, {"chest.pitch": .6, "neck.pitch": 1.5, "hips.y": -.010, "ear_r.yaw": 0, "head.yaw": -4, "hips.x": .012}), (3.1, {"chest.pitch": -.8, "neck.pitch": -2, "hips.y": -.002, "head.pitch": -1}), (4.0, {})], stand, True)
    dn = {"neck.pitch": 70, "chest.pitch": 15, "head.pitch": -14, "hips.pitch": 15, "front_l.z": .20, "front_r.z": -.10, "hips.y": -.07}
    C["graze"] = keyed(sk, 4.0, [(0, dict(dn, **{"jaw.pitch": 2, "head.yaw": 0, "neck.yaw": 0})), (.35, {"jaw.pitch": 12, "head.pitch": -8}), (.7, {"jaw.pitch": 2, "head.pitch": -18}), (1.05, {"jaw.pitch": 12, "head.yaw": 6}), (1.4, {"jaw.pitch": 2, "neck.yaw": 9, "head.pitch": -12}), (1.8, {"jaw.pitch": 12}),
                                 (2.2, {"jaw.pitch": 2, "neck.pitch": 67, "neck.yaw": 5, "head.yaw": -5, "ear_l.yaw": 30, "tail_1.yaw": 20}), (2.5, {"jaw.pitch": 12, "ear_l.yaw": 0, "tail_1.yaw": -20}), (2.9, {"jaw.pitch": 2, "neck.yaw": -8, "tail_1.yaw": 0}), (3.4, {"jaw.pitch": 12, "head.pitch": -8}), (4.0, dict(dn, **{"jaw.pitch": 2}))], stand, True)
    C["look"] = keyed(sk, 2.0, [(0, {"neck.pitch": 0, "head.pitch": 2}), (.22, {"neck.pitch": -20, "head.pitch": 10, "ears.yaw": -20, "chest.pitch": -3, "hips.y": .004}), (.55, {"neck.yaw": 26, "head.yaw": 24, "chest.yaw": 5}), (1.25, {"neck.yaw": 26, "head.yaw": 26, "neck.pitch": -21, "ears.yaw": -24}), (1.45, {"ear_r.yaw": 20}),
                                (2.0, {"neck.pitch": 0, "head.pitch": 2, "ears.yaw": 0, "chest.pitch": 0, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "hips.y": 0})], stand)
    C["walk"] = gait(sk, 1.3, 36, .64, (.25, .75, 0, .5), (.10, .09), walk_body(.012, 3, 2, 4, 8), (.02, -.02), base={"hips.y": -.035}, cannon={"front": ([0, .5, 1], [-16, 2, 26], [0, .4, .8, 1], [26, 62, 6, -16]), "hind": ([0, .5, 1], [-18, 4, 30], [0, .35, .75, 1], [30, 44, -4, -18])})
    C["run"] = gait(sk, 8.5, 16, (.20, .21), (.52, .64, 0, .12), (.26, .24), run_body(.055, 15, 8, 10, 6), (.05, .02), base={"hips.y": -.11, "neck.pitch": 20, "head.pitch": -14}, cannon={"front": ([0, .5, 1], [-34, 4, 44], [0, .35, .72, 1], [44, 112, 40, -34]), "hind": ([0, .5, 1], [-40, 0, 48], [0, .3, .7, 1], [48, 74, 0, -40])})
    C["jump"] = keyed(sk, .8, [(0, {"hips.y": -.04}), (.16, {"hips.y": -.17, "hips.pitch": -4, "chest.pitch": -4, "neck.pitch": 14, "hB.cannon": -14}), (.30, {"hips.y": .10, "hips.pitch": -24, "neck.pitch": 4, "fB.y": .42, "fB.z": .20, "fB.cannon": 96, "fB.foot": 70, "hB.y": 0, "hB.z": -.10, "hB.foot": 40, "hB.cannon": 36}),
                               (.46, {"hips.y": .34, "hips.pitch": 0, "hB.y": .40, "hB.z": -.34, "hB.cannon": 60, "hB.foot": 70, "fB.y": .46, "fB.z": .24, "fB.cannon": 60}), (.62, {"hips.y": .13, "hips.pitch": 16, "fB.y": 0, "fB.z": .20, "fB.cannon": -22, "fB.foot": 0, "hB.y": .32, "hB.z": -.05, "neck.pitch": -14}),
                               (.72, {"hips.y": -.12, "hips.pitch": 5, "fB.z": .06, "fB.cannon": -4, "hB.y": 0, "hB.z": .08, "hB.cannon": -20, "hB.foot": 0}), (.8, {"hips.y": -.04, "hips.pitch": 0, "chest.pitch": 0, "neck.pitch": 0, "aB.z": 0, "aB.cannon": 0})], {})
    return sk, S, C, {"walk": 1.3, "run": 8.5}


def _sec(secs, z):
    a = np.array(secs)
    return [float(np.interp(z, a[:, 0], a[:, i])) for i in range(1, 5)]


def BVH_ring(secs, z, _):
    """Point on the barrel at angle a (0 = back, + = left) with an offset."""
    yc, rx, u, d = _sec(secs, z)

    def f(a, off=.012):
        r = math.radians(a)
        s, c = math.sin(r), math.cos(r)
        p = 2 / 2.2
        return np.array([math.copysign(abs(s) ** p, s) * (rx + off), yc + math.copysign(abs(c) ** p, c) * ((u if c > 0 else d) + off), z])
    f.z = z
    return f


def BVH_side(rings, s, z, y):
    """Point on the blanket's side at (z, y)."""
    i = 0 if z < rings[1].z else 1
    t = (z - rings[i].z) / (rings[i + 1].z - rings[i].z)

    def x(r):
        best = min((abs(r(a, .014)[1] - y), r(a, .030)[0]) for a in np.linspace(40, 126, 60))
        return best[1]
    return np.array([s * (x(rings[i]) * (1 - t) + x(rings[i + 1]) * t), y, z])


def girth(S, secs, path, wd, col, w):
    """Strap round the barrel. path: (angle, z)."""
    n = len(path)
    rows = []
    for a, z in path:
        rows.append([BVH_ring(secs, z - wd / 2, 0)(a, .004), BVH_ring(secs, z - wd / 2, 0)(a, .016), BVH_ring(secs, z + wd / 2, 0)(a, .016), BVH_ring(secs, z + wd / 2, 0)(a, .004)])
    m = Sculpt()
    ids = [m.add_v(r, None) for r in rows]
    for i in range(n):
        k = (i + 1) % n
        for j in range(3):
            m.add_f([ids[i] + j, ids[k] + j, ids[k] + j + 1, ids[i] + j + 1], col if j == 1 else dk(col, .2))
    # outward by comparing with the barrel centre
    s = 0
    for idx, *_ in m.f:
        p = [m.v[k] for k in idx]
        c = np.mean(p, 0)
        s += np.cross(p[1] - p[0], p[2] - p[0]) @ (c - [0, _sec(secs, c[2])[0], c[2]])
    if s < 0:
        m.f = [(a[::-1], b, c, d) for a, b, c, d in m.f]
    m.weigh(0, w)
    S.add(m)


# ================================================================== CANIDS
def canid(k, col, dark, pale, eye, bulk=1.0, tailw=1.0, muzzle=1.0, ruff=0, speeds=(1.5, 7.5), Ns=(28, 13), legl=1.0, wolf=False):
    """k: overall scale, shoulder height about 0.62 m at 1."""
    q = lambda *a: tuple(x * k for x in a)
    Ly = legl
    g = dict(hips=q(0, .56, -.30), spine=q(0, .575, -.05), chest=q(0, .57, .20), neck=q(0, .63, .35), head=q(0, .755, .50), jaw=q(0, .725, .545), ear=q(.040, .812, .470), tail=(q(0, .60, -.44), q(0, .54, -.60), q(0, .47, -.76)),
             front=[q(.25, .50), q(.185, .345), q(.215, .165), q(.225, .045)], front_x=.075 * k * bulk, front_toe=.045 * k, hind=[q(-.30, .52), q(-.21, .35), q(-.395, .195), q(-.355, .045)], hind_x=.075 * k * bulk, hind_toe=.045 * k)
    sk = Quad(g)
    S = Sculpt()
    w = spine_w(sk, .09 * k)
    B = bulk
    z = lambda *a: tuple(x * k for x in a)
    secs = [z(-.47, .585, .035, .035, .045), z(-.42, .58, .078 * B, .062, .085), z(-.30, .575, .096 * B, .072, .115), z(-.12, .57, .090 * B, .070, .110), z(.06, .565, .103 * B, .078, .145), z(.22, .575, .108 * B, .090, .170), z(.34, .60, .090 * B, .090, .150), z(.42, .64, .062 * B, .070, .100)]
    secs = [(a, b, c * 1.16, u * 1.14, d * 1.12) for a, b, c, u, d in secs]
    HS = 1.16
    pat = lambda i, j: (dark if j in (0, 9) else (mix(dark, col, .5) if j in (1, 8) else (col if j in (2, 7, 3, 6) else pale)))
    loft_z(S, secs, pat, w, 10, .005 * k, 5)
    nk = [z(.26, .60, .112 * B, .108, .170), z(.35, .655, .100 * B, .096, .140), z(.44, .72, .084 * B, .080, .102), z(.51, .765, .066, .062, .068)]
    nw_ = lambda p: (lambda t, h: nw(("chest", 1 - t), ("neck", t * (1 - h)), ("head", h)))(float(xf.sm(.28 * k, .39 * k, p[2])), float(xf.sm(.46 * k, .53 * k, p[2])))
    loft_z(S, nk, pat, nw_, 10, .004 * k, 6)
    rg = rnd(9)
    for i in range(14 if not ruff else 22):
        a = (i % 11) / 10 * 260 - 130
        r = math.radians(a)
        l = .5 if i < 11 else .15
        c = np.array([math.sin(r) * .082 * B, .655 + math.cos(r) * .085 - .02 * l, .40 - .08 * (i // 11)]) * k
        dd = np.array([math.sin(r) * .8, math.cos(r) * .5 - .45, -.75])
        tuft(S, c, dd, (.10 + .05 * ruff + rg.uniform(-.015, .015)) * k, .055 * k, (math.sin(r), math.cos(r), .2), (dark if abs(a) < 40 else (col if abs(a) < 100 else pale)), nw_, .3)
    hw = {"head": 1.0}
    hh = np.array(g["head"])
    M = muzzle
    R = [z(-.045, .0, .050, .045, .050), z(.0, .010, .062, .055, .060), z(.055, .005, .056, .045, .055), z(.085, -.008, .034, .026, .038), z(.085 + .055 * M, -.018, .026, .020, .026), z(.085 + .095 * M, -.022, .018, .014, .018)]
    m = Sculpt()
    loft_z(m, R, lambda i, j: (dark if j in (0, 9) and i < 3 else (col if j in (0, 1, 2, 7, 8, 9) else pale)), hw, 10, .001, 7)
    S.add(m, xf.rx(8) * HS, hh)
    jm = Sculpt()
    loft_z(jm, [z(.03, -.045, .026, .012, .014), z(.085 + .04 * M, -.046, .019, .010, .010), z(.085 + .082 * M, -.044, .012, .008, .007)], pale, {"jaw": 1.0}, 6, 0, 8)
    S.add(jm, xf.rx(8) * HS, hh)
    nz = hh + HS * xf.rx(8) @ (np.array([0, -.016, .085 + .098 * M]) * k)
    S.block(nz, np.array([.026, .020, .016]) * k, lin("#26232B"), None, .003 * k, w=hw)
    e = hh + HS * xf.rx(8) @ (np.array([.044, .020, .062]) * k)
    eyes(S, e[0], e[1], e[2], .0095 * k, hw, eye, False, (.75, .25, .65))
    e = hh + HS * xf.rx(8) @ (np.array([.0455, .020, .0635]) * k)
    eyes(S, e[0], e[1], e[2] + .002 * k, .0048 * k, hw, lin("#16141A"), False, (.75, .25, .65))
    for s in (1, -1):   # cheek ruff
        for a, l in ((-.012, .085), (-.040, .075)):
            tuft(S, hh + np.array([s * .050, a, .005]) * k * HS, (s * .7, -.35, -.75), l * k, .045 * k, (s, 0, .5), pale, hw)
    for kk in "lr":
        ear(S, sk, kk, (.118 if not wolf else .108) * k, .082 * k, (.30, 1, -.08), dark if wolf else col, mix(pale, BLUSH, .35))
    leg = mix(col, pale, .35)
    limb(S, sk, "front", [z(.045, .068), z(.040, .056), z(.030, .036), z(.021, .025), z(.020, .023), z(.016, .018), z(.019, .021)], [col, col, leg, leg, pale, pale], 6, paw(.027 * k, pale))
    limb(S, sk, "hind", [z(.055, .105), z(.052, .085), z(.034, .050), z(.021, .028), z(.020, .025), z(.016, .019), z(.019, .021)], [col, col, leg, leg, pale, pale], 6, paw(.027 * k, pale))
    # tail: a brush built from a spindle and tufts
    T = [np.array(x) for x in g["tail"]] + [np.array(q(0, .42, -.90))]
    tw = [{"hips": .5, "tail_1": .5}, {"tail_1": 1.0}, {"tail_1": .5, "tail_2": .5}, {"tail_2": .5, "tail_3": .5}, {"tail_3": 1.0}, {"tail_3": 1.0}]
    S.pole([T[0] + np.array(q(0, .0, .03)), (T[0] + T[1]) / 2, T[1], T[2], (T[2] + T[3]) / 2, T[3]], [x * k * tailw for x in (.022, .042, .056, .062, .044, .004)], [dark, col, col, mix(col, pale, .3), pale, lt(pale, .2)], 7, tw)
    for i in range(8):
        a = i * 137.5
        r = math.radians(a)
        t = i / 7
        b = T[1] + (T[2] - T[1]) * (t * 1.25 - .1) if t < .88 else T[2]
        tuft(S, b + np.array([math.sin(r), math.cos(r), 0]) * .040 * k * tailw, (math.sin(r) * .5, math.cos(r) * .4 - .35, -1), .13 * k, .055 * k * tailw, (math.sin(r), math.cos(r), 0), pale if i > 4 else col, {"tail_2": .6, "tail_3": .4} if i > 2 else {"tail_1": .4, "tail_2": .6})
    C = {}
    u = k
    carry = {"tail_1.pitch": -6 if wolf else -14, "neck.pitch": 10 if wolf else 0, "head.pitch": -8 if wolf else 0}
    st = dict(carry, **{"front_l.z": .02 * u, "front_r.z": -.015 * u, "hind_l.z": -.03 * u, "hind_r.z": .03 * u})
    n0, h0, t0 = carry["neck.pitch"], carry["head.pitch"], carry["tail_1.pitch"]
    C["idle"] = keyed(sk, 3.6, [(0, {"chest.pitch": 0, "neck.pitch": n0, "head.pitch": h0, "head.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "tail_1.yaw": -6, "tail_2.yaw": -8, "tail_3.yaw": -8, "hips.y": -.004 * u, "jaw.pitch": 0}),
                                (.7, {"chest.pitch": -1.6, "neck.pitch": n0 - 3, "head.yaw": 8, "ear_l.yaw": 28}), (1.0, {"ear_l.yaw": 0, "hips.y": .002 * u}), (1.7, {"chest.pitch": .8, "neck.pitch": n0 + 2, "head.yaw": 10, "tail_1.yaw": 9, "tail_2.yaw": 6, "hips.x": .006 * u}), (2.1, {"tail_2.yaw": 12, "tail_3.yaw": 10, "ear_r.yaw": 26}),
                                (2.4, {"ear_r.yaw": 0, "head.yaw": -7, "chest.pitch": -1.4, "neck.pitch": n0 - 3}), (3.6, {})], st, True)
    dn = {"neck.pitch": 66, "head.pitch": -14, "chest.pitch": 15, "hips.pitch": 14, "hips.y": -.055 * u, "front_l.z": .06 * u, "front_r.z": -.03 * u, "tail_1.pitch": t0 - 8}
    sn = [(0, dict(dn, **{"neck.yaw": -8, "head.yaw": -4})), (.25, {"head.pitch": -8}), (.5, {"head.pitch": -17, "neck.yaw": -2}), (.75, {"head.pitch": -8}), (1.0, {"head.pitch": -17, "neck.yaw": 8, "head.yaw": 6}), (1.3, {"head.pitch": -10, "neck.pitch": 63}), (1.55, {"head.pitch": -16, "neck.pitch": 67, "tail_2.yaw": 10}),
          (1.9, {"head.pitch": -9, "neck.yaw": 11}), (2.3, {"head.pitch": -16, "neck.yaw": 2, "tail_2.yaw": -10}), (2.6, {"head.pitch": -9}), (3.0, dict(dn))]
    C["sniff"] = keyed(sk, 3.0, sn, st, True)
    C["graze"] = C["sniff"]
    C["look"] = keyed(sk, 1.8, [(0, {"neck.pitch": n0, "head.pitch": h0, "tail_1.pitch": t0}), (.16, {"neck.pitch": n0 - 16, "head.pitch": h0 + 8, "ears.yaw": -14, "tail_1.pitch": t0 - 10}), (.42, {"neck.yaw": 30, "head.yaw": 26, "chest.yaw": 5}), (1.0, {"neck.yaw": 30, "head.yaw": 28, "head.roll": 0}), (1.15, {"head.roll": 10}),
                                (1.8, {"neck.pitch": n0, "head.pitch": h0, "ears.yaw": 0, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "head.roll": 0, "tail_1.pitch": t0})], st)
    cw = {"front": ([0, .5, 1], [-20, 4, 34], [0, .4, .8, 1], [34, 70, 0, -20]), "hind": ([0, .5, 1], [-22, 4, 34], [0, .35, .75, 1], [34, 46, -6, -22])}
    C["walk"] = gait(sk, speeds[0], Ns[0], .60, (.25, .75, 0, .5), (.055 * u, .05 * u), walk_body(.008 * u, 4, 2.5, 4, 9), (.01 * u, -.01 * u), base=dict(carry, **{"hips.y": -.03 * u}), cannon=cw)
    cr = {"front": ([0, .5, 1], [-36, 4, 50], [0, .35, .72, 1], [50, 118, 30, -36]), "hind": ([0, .5, 1], [-46, 0, 52], [0, .3, .7, 1], [52, 72, -8, -46])}
    C["run"] = gait(sk, speeds[1], Ns[1] * (1 if wolf else 2), (.17, .18) if wolf else (.09, .10), (.50, .61, 0, .10), (.16 * u, .15 * u), run_body(.045 * u, 26, 10, 12, 7), (.06 * u, .05 * u), base={"hips.y": -.085 * u, "neck.pitch": 14, "head.pitch": -10, "tail_1.pitch": 26, "tail_2.pitch": 8, "ears.pitch": -20}, cannon=cr, fps=FPS if wolf else 60)
    C["jump"] = keyed(sk, .7, [(0, {"hips.y": -.03 * u}), (.15, {"hips.y": -.15 * u, "hips.pitch": -6, "chest.pitch": 2, "neck.pitch": n0 + 10, "hB.cannon": -24, "ears.pitch": -14}), (.28, {"hips.y": .08 * u, "hips.pitch": -30, "chest.pitch": 6, "fB.y": .28 * u, "fB.z": .14 * u, "fB.cannon": 90, "fB.foot": 60, "hB.y": 0, "hB.z": -.10 * u, "hB.foot": 44, "hB.cannon": 40, "neck.pitch": n0}),
                               (.42, {"hips.y": .28 * u, "hips.pitch": 2, "hB.y": .30 * u, "hB.z": -.26 * u, "hB.cannon": 64, "hB.foot": 70, "fB.y": .28 * u, "fB.z": .20 * u, "fB.cannon": 44, "tail_1.pitch": 24}), (.55, {"hips.y": .09 * u, "hips.pitch": 20, "fB.y": 0, "fB.z": .13 * u, "fB.cannon": -20, "fB.foot": 0, "hB.y": .24 * u, "hB.z": -.02 * u, "neck.pitch": n0 - 16}),
                               (.63, {"hips.y": -.10 * u, "hips.pitch": 6, "fB.z": .02 * u, "fB.cannon": 0, "hB.y": 0, "hB.z": .08 * u, "hB.cannon": -26, "hB.foot": 0}), (.7, {"hips.y": -.03 * u, "hips.pitch": 0, "chest.pitch": 0, "neck.pitch": n0, "tail_1.pitch": t0, "ears.pitch": 0, "aB.z": 0, "aB.cannon": 0})], carry)
    if wolf:
        up = {"neck.pitch": -46, "head.pitch": -40, "chest.pitch": -8, "hips.pitch": 0, "jaw.pitch": 16, "ears.pitch": -34, "tail_1.pitch": 10, "hips.y": -.02 * u}
        C["howl"] = keyed(sk, 3.2, [(0, {"neck.pitch": n0, "head.pitch": h0, "jaw.pitch": 0, "chest.pitch": 0}), (.4, {"neck.pitch": n0 + 14, "head.pitch": h0 + 6, "chest.pitch": 3, "jaw.pitch": 4}), (1.0, dict(up)), (1.4, {"neck.pitch": -50, "head.pitch": -44, "jaw.pitch": 20, "chest.pitch": -10}), (1.9, {"neck.pitch": -48, "head.pitch": -41, "jaw.pitch": 15, "neck.yaw": 4}),
                                    (2.35, {"neck.pitch": -50, "head.pitch": -44, "jaw.pitch": 19, "chest.pitch": -9, "neck.yaw": 0}), (2.75, {"neck.pitch": -26, "head.pitch": -18, "jaw.pitch": 6, "ears.pitch": -14}), (3.2, {"neck.pitch": n0, "head.pitch": h0, "jaw.pitch": 0, "chest.pitch": 0, "ears.pitch": 0, "tail_1.pitch": t0, "hips.y": 0})], st)
        gr = {"neck.pitch": 34, "head.pitch": -22, "chest.pitch": 8, "hips.pitch": 4, "hips.y": -.07 * u, "ears.pitch": -46, "jaw.pitch": 7, "tail_1.pitch": 16, "tail_2.pitch": -10, "front_l.z": .09 * u, "front_r.z": .02 * u}
        C["growl"] = keyed(sk, 1.6, [(0, gr), (.2, {"jaw.pitch": 10, "head.yaw": 1.5}), (.4, {"jaw.pitch": 6, "head.yaw": -1.5, "chest.pitch": 9}), (.65, {"jaw.pitch": 11, "head.yaw": 1.5, "neck.pitch": 32}), (.9, {"jaw.pitch": 7, "head.yaw": -1}), (1.2, {"jaw.pitch": 12, "head.yaw": 1, "chest.pitch": 7}), (1.6, gr)], st, True)
        C["bite"] = keyed(sk, .6, [(0, dict(gr)), (.14, {"hips.y": -.10 * u, "hips.z": -.07 * u, "neck.pitch": 26, "jaw.pitch": 14, "chest.pitch": 4}), (.26, {"hips.z": .16 * u, "hips.y": -.03 * u, "hips.pitch": -8, "neck.pitch": 6, "head.pitch": -12, "jaw.pitch": 36, "front_l.y": .07 * u, "front_l.z": .20 * u}), (.32, {"jaw.pitch": 0, "neck.pitch": 20, "head.pitch": 2, "hips.z": .18 * u, "front_l.y": 0, "head.roll": 12}),
                                   (.42, {"head.roll": -12, "neck.pitch": 26, "hips.pitch": 2, "hips.z": .12 * u}), (.6, dict(gr, **{"hips.z": 0, "head.roll": 0}))], st)
    return sk, S, C, {"walk": speeds[0], "run": speeds[1]}


def fox():
    return canid(.60, lin("#A7A6B6"), lin("#6A6D86"), lin("#DEDADF"), lin("#B98A45"), .98, 1.35, .85, 1, (1.5, 7.5), (20, 11))


def wolf():
    return canid(1.22, lin("#8E8C96"), lin("#5D5F6E"), lin("#C9C5C6"), lin("#D9A94E"), 1.10, .92, 1.10, 1, (1.6, 8.0), (30, 14), wolf=True)


# ================================================================== HARE
def hare():
    k = .5
    q = lambda *a: tuple(x * k for x in a)
    g = dict(hips=q(0, .36, -.20), spine=q(0, .39, .0), chest=q(0, .35, .20), neck=q(0, .40, .31), head=q(0, .50, .38), jaw=q(0, .47, .42), ear=q(.030, .575, .345), tail=(q(0, .37, -.37), q(0, .39, -.42), q(0, .41, -.46)),
             front=[q(.22, .29), q(.165, .20), q(.215, .10), q(.225, .030)], front_x=.058 * k, front_toe=.05 * k, hind=[q(-.20, .33), q(-.03, .22), q(-.245, .105), q(-.215, .035)], hind_x=.090 * k, hind_toe=.13 * k)
    sk = Quad(g)
    S = Sculpt()
    W, WD, WL = lin("#BDB4B4"), lin("#8F8791"), lin("#E8E3E2")
    w = spine_w(sk, .09 * k)
    z = lambda *a: tuple(x * k for x in a)
    pat = lambda i, j: WD if j in (0, 9) else (W if j in (1, 2, 7, 8) else WL)
    loft_z(S, [z(-.39, .345, .045, .05, .06), z(-.32, .345, .105, .10, .13), z(-.18, .355, .130, .13, .17), z(-.02, .36, .118, .125, .17), z(.13, .345, .098, .105, .14), z(.25, .35, .078, .085, .105), z(.32, .39, .055, .06, .07)], pat, w, 10, .004 * k, 3)
    nw_ = lambda p: (lambda t, h: nw(("chest", 1 - t), ("neck", t * (1 - h)), ("head", h)))(float(xf.sm(.22 * k, .32 * k, p[2])), float(xf.sm(.34 * k, .40 * k, p[2])))
    loft_z(S, [z(.22, .355, .080, .085, .11), z(.30, .42, .062, .065, .085), z(.37, .49, .052, .05, .06)], pat, nw_, 8, .002 * k, 4)
    hw = {"head": 1.0}
    m = Sculpt()
    loft_z(m, [z(-.055, .005, .040, .040, .040), z(-.01, .012, .058, .055, .055), z(.05, .006, .054, .046, .050), z(.10, -.010, .036, .030, .036), z(.128, -.016, .018, .016, .020)], pat, hw, 10, .0005, 5)
    S.add(m, xf.rx(14), np.array(g["head"]))
    S.block(np.array(g["head"]) + xf.rx(14) @ (np.array([0, -.008, .128]) * k), np.array([.018, .012, .010]) * k, BLUSH, w=hw)
    jm = Sculpt()
    loft_z(jm, [z(.03, -.045, .026, .012, .010), z(.10, -.040, .016, .010, .006)], WL, {"jaw": 1.0}, 6, 0, 6)
    S.add(jm, xf.rx(14), np.array(g["head"]))
    e = np.array(g["head"]) + xf.rx(14) @ (np.array([.052, .022, .035]) * k)
    eyes(S, e[0], e[1], e[2], .0125 * k, hw)
    for kk in "lr":
        ear(S, sk, kk, .27 * k, .070 * k, (.16, 1, -.38), W, mix(WL, BLUSH, .4))
        s = 1 if kk == "l" else -1
        j = np.array(sk.J["ear_" + kk])
        d = xf.unit(np.array([s * .16, 1, -.38]))
        S.clump([j + d * .20 * k, j + d * .245 * k, j + d * .285 * k], [.042 * k, .036 * k, 0], [.010 * k, .010 * k, 0], (0, .2, -1), INK, {"ear_" + kk: 1.0})
    for s in (1, -1):
        tuft(S, np.array([s * .045, .48, .40]) * k, (s * .6, -.6, -.5), .07 * k, .05 * k, (s, 0, .4), WL, hw)
    limb(S, sk, "front", [z(.036, .055), z(.032, .045), z(.024, .028), z(.019, .022), z(.018, .020), z(.017, .019), z(.018, .020)], [W, W, W, WL, WL, WL], 6, paw(.025 * k, WL, 1.1))
    limb(S, sk, "hind", [z(.075, .13), z(.072, .125), z(.052, .080), z(.030, .044), z(.024, .030), z(.022, .026), z(.022, .026)], [W, W, W, WL, WL, WL], 6, paw(.034 * k, WL, 2.4))
    S.blob(np.array([0, .395, -.415]) * k, np.array([.050, .055, .055]) * k, WL, 6, 4, {"tail_1": 1.0}, smooth=False)
    C = {}
    sit = {"hips.y": -.085 * k, "hips.pitch": -16, "chest.pitch": 6, "neck.pitch": 4, "hB.z": .10 * k, "hB.cannon": -52, "fB.z": -.01 * k}
    C["idle"] = keyed(sk, 3.0, [(0, {"chest.pitch": 6, "head.pitch": 4, "ear_l.pitch": 0, "ear_r.pitch": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "hips.y": -.085 * k}), (.35, {"head.pitch": 1, "chest.pitch": 4.6}), (.5, {"head.pitch": 4, "ear_l.yaw": 34}), (.8, {"ear_l.yaw": 30, "chest.pitch": 6}), (1.0, {"ear_l.yaw": 0, "head.yaw": 0}), (1.2, {"head.pitch": 1, "head.yaw": 14}),
                                (1.7, {"head.yaw": 16, "ear_r.yaw": 30, "chest.pitch": 4.6, "hips.y": -.080 * k}), (2.2, {"ear_r.yaw": 0, "head.yaw": -8, "head.pitch": 4, "ear_l.pitch": -14}), (2.6, {"ear_l.pitch": 0, "chest.pitch": 6}), (3.0, {})], sit, True)
    nb = dict(sit, **{"neck.pitch": 66, "head.pitch": 6, "chest.pitch": 26, "hips.pitch": 0, "ears.pitch": -26, "jaw.pitch": 0})
    C["graze"] = keyed(sk, 2.4, [(0, {k_: v for k_, v in nb.items() if not k_.startswith(("hB", "fB"))})] + [(.15 * i, {"jaw.pitch": 9 if i % 2 else 0, "head.pitch": 6 + 3 * (i % 2)}) for i in range(1, 16)] + [(1.0, {"neck.yaw": 0, "ear_l.yaw": 0}), (1.3, {"neck.yaw": 10, "ear_l.yaw": 30}), (1.7, {"ear_l.yaw": 0}), (2.4, {"neck.yaw": 0, "jaw.pitch": 0, "head.pitch": 6})], sit, True)
    C["look"] = keyed(sk, 1.6, [(0, {"hips.pitch": -16, "chest.pitch": 6, "neck.pitch": 4, "hips.y": -.085 * k}), (.18, {"hips.pitch": -62, "chest.pitch": -14, "neck.pitch": 44, "head.pitch": 22, "hips.y": -.03 * k, "fB.y": .34 * k, "fB.z": -.06 * k, "fB.cannon": 60, "fB.foot": 70, "ears.pitch": 14}), (.6, {"head.yaw": 24}), (.9, {"head.yaw": -26, "ear_l.yaw": 20}), (1.25, {"head.yaw": -20, "hips.pitch": -60, "ear_l.yaw": 0, "fB.y": .33 * k, "fB.cannon": 60, "fB.foot": 70}),
                                (1.6, {"hips.pitch": -16, "chest.pitch": 6, "neck.pitch": 4, "head.pitch": 0, "head.yaw": 0, "hips.y": -.085 * k, "fB.y": 0, "fB.z": -.01 * k, "fB.cannon": 0, "fB.foot": 0, "ears.pitch": 0})], sit)
    hop = lambda b, fl: (lambda p, C_: {"hips.y": b * C_(.34) + b * .2 * C_(.1, 2), "hips.pitch": -fl * C_(.0) - 3, "spine.pitch": fl * .7 * C_(.02), "chest.pitch": fl * .8 * C_(.06), "neck.pitch": -fl * .4 * C_(.1), "head.pitch": fl * .3 * C_(.14), "ears.pitch": -10 + 14 * C_(.45), "tail_1.pitch": 10 * C_(.2)})
    chh = {"front": ([0, .5, 1], [-26, 4, 40], [0, .4, .8, 1], [40, 90, 10, -26]), "hind": ([0, .4, 1], [-56, -20, 40], [0, .3, .7, 1], [40, 40, -40, -56])}
    ft = ([0, .5, 1], [0, 0, 50], [0, .4, .8, 1], [50, 60, 5, 0])
    C["walk"] = gait(sk, 1.0, 15, (.42, .46), (.46, .56, .0, .02), (.035 * k * 2, .026 * k * 2), hop(.030 * k * 2, 12), (-.01 * k, .05 * k), cannon=chh, foot=ft, base={"hips.y": -.055 * k})
    C["run"] = gait(sk, 9.0, 22, (.05, .05), (.44, .54, .0, .03), (.055 * k * 2, .045 * k * 2), hop(.055 * k * 2, 30), (.04 * k, .10 * k), cannon=chh, foot=ft, base={"hips.y": -.02 * k, "ears.pitch": -34}, fps=60)
    C["jump"] = keyed(sk, .6, [(0, {"hips.y": -.085 * k, "hips.pitch": -16}), (.12, {"hips.y": -.15 * k, "hips.pitch": -22, "ears.pitch": -20}), (.24, {"hips.y": .30 * k, "hips.pitch": -34, "chest.pitch": 0, "hB.z": -.22 * k, "hB.cannon": 44, "hB.foot": 60, "hB.y": .06 * k, "fB.y": .36 * k, "fB.z": .06 * k, "fB.cannon": 70, "fB.foot": 50}), (.36, {"hips.y": .52 * k, "hips.pitch": 0, "hB.y": .46 * k, "hB.z": -.12 * k, "ears.pitch": -40, "fB.y": .40 * k}),
                               (.48, {"hips.y": .16 * k, "hips.pitch": 22, "fB.y": 0, "fB.z": .06 * k, "fB.cannon": -20, "fB.foot": 0, "hB.y": .30 * k, "hB.z": .20 * k, "hB.cannon": -30, "hB.foot": 0}), (.6, {"hips.y": -.085 * k, "hips.pitch": -16, "chest.pitch": 6, "hB.y": 0, "hB.z": .10 * k, "hB.cannon": -52, "fB.z": -.01 * k, "fB.cannon": 0, "ears.pitch": 0})], sit)
    return sk, S, C, {"walk": 1.0, "run": 9.0}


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


ALL = {f.__name__: f for f in (reindeer, fox, wolf, hare, raven, eagle)}
