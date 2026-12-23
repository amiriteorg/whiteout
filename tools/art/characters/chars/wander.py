"""What a wanderer wears, third generation, cut for the camera behind them: a coat whose skirt splits into six pointed tails with a pale border, a big
buckled pack with a bedroll and a lantern, a broad torn scarf with two ends, a ragged fur mantle, strapped gauntlets and boots with a tread."""
import math
import numpy as np
from . import xf, cloth, arsenal
from .parts import *
from .kit import *
from .cloth import warm, cool, PEWTER, OLDBRASS
from .trail import name as bone_name

PALE = lin("#A2937A")


# ------------------------------------------------------------------ threads on a free surface
def surf(g):
    """f(u, v) -> (point, normal) on a grid of (rows, cols, 3): v down the rows, u across, both 0..1."""
    R, C, _ = g.shape

    def f(u, v):
        a, b = np.clip(v * (R - 1), 0, R - 1.0001), np.clip(u * (C - 1), 0, C - 1.0001)
        i, j = int(a), int(b)
        s, t = a - i, b - j
        p, q, r, o = g[i, j], g[i, j + 1], g[i + 1, j], g[i + 1, j + 1]
        # the two triangles of the facet, as the mesh is cut
        n = np.cross(o - p, r - q)
        return (p * (1 - t) + q * t) * (1 - s) + (r * (1 - t) + o * t) * s, xf.unit(n)
    return f


def embroider(S, f, paths, width, col, wf, lift=.0035, both=0.0, out=None, grid=None):
    """Bands of thread on surf f. paths: lists of (u, v). out: a point the cloth faces away from, or None to keep the grid's side; both: the cloth's
    thickness, to show the pattern on its back too."""
    for path in paths:
        q = []
        for a, b in zip(path[:-1], path[1:]):
            if grid:          # broken wherever it crosses a fold of the cloth: (rows, columns)
                k = {0.0}
                for u, v, n in ((a[0], b[0], grid[1] - 1), (a[1], b[1], grid[0] - 1)):
                    if abs(v - u) > 1e-6:
                        k |= {(g / n - u) / (v - u) for g in range(n + 1)}
                k = sorted(x for x in k if 0 <= x < .985)
                k = [x for i, x in enumerate(k) if i == 0 or x - k[i - 1] > .015]
                q += [(a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x) for x in k]
                continue
            q += [(a[0] + (b[0] - a[0]) * k / 3, a[1] + (b[1] - a[1]) * k / 3) for k in range(3)]
        q.append(path[-1])
        P = [f(*x) for x in q]
        for sd in ((1, -1) if both else (1,)):
            L, Rr = [], []
            for i, (p, n) in enumerate(P):
                if out is not None and n @ (p - out) < 0:
                    n = -n
                n = n * sd
                d = xf.unit(P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0])
                s = np.cross(d, n) * width / 2
                o = p + n * (lift + (both if sd < 0 else 0))
                L.append(o - s)
                Rr.append(o + s)
            ws = [wf(p) for p, _ in P]
            a, b = S.add_v(L, ws), S.add_v(Rr, ws)
            for i in range(len(P) - 1):
                F_ = [a + i, b + i, b + i + 1, a + i + 1]
                n = P[i][1] * (1 if out is None or P[i][1] @ (P[i][0] - out) > 0 else -1) * sd
                nn = np.cross(S.v[F_[1]] - S.v[F_[0]], S.v[F_[2]] - S.v[F_[0]])
                S.add_f(F_ if nn @ n > 0 else F_[::-1], col, 0, .001)


# ------------------------------------------------------------------ the coat
AZ = (("fl", 3.0, 64.0), ("l", 60.0, 123.0), ("bl", 119.0, 179.0))
CUT = (.60, .80)              # where the two bones of a tail sit, belt to point


def skirt_plan(belt, top, points, rad, notch, seed=3):
    """The cut of a coat: for each of the six tails its azimuths, hem line and hem radius. points: height of the point in front, at the side, behind."""
    rg = rnd(seed)
    out = {}
    for k, (n, a0, a1) in enumerate(AZ):
        for s in (1, -1):
            j = rg.uniform(-1, 1, 7)
            nt = notch * (1 + .18 * j[0])
            hem = np.array([nt * (.72 if n == "fl" else 1), nt * .48, 0, nt * .50, nt * (.80 if n == "bl" else 1)]) + points[k] + .018 * j[1]
            nm = "skirt_" + (n if s > 0 else n[:-1] + "r")
            out[nm] = dict(a=np.linspace(a0, a1, 5) * s, hem=hem, r=rad[k] * (1 + .03 * j[2]), top=top, belt=belt, odd=k % 2, s=s, panel="coat_b_2" if n == "bl" else "coat_%s_2" % ("l" if s > 0 else "r"))
    return out


def _at(t, j, f):
    a = math.radians(t["a"][j])
    r0 = t["top"](t["a"][j] % 360)
    r = r0 + (t["r"] - r0) * f ** .80
    return np.array([math.sin(a) * r, t["belt"] + (t["hem"][j] - t["belt"]) * f, math.cos(a) * r])


def skirt_trails(plan):
    return [dict(name=n, parent=t["panel"], cloth="skirt", joints=[_at(t, 2, CUT[0]), _at(t, 2, CUT[1])], tip=_at(t, 2, 1.0)) for n, t in plan.items()]


def coat_tails(S, plan, col, trim, lining, gw, band=.055, mark=None, th=.013, seed=5, peaks=True):
    """Six overlapping cuts of cloth, each folded along its middle, with a turned pale border along the zigzag of the hem and a woven line above it."""
    rg = rnd(seed)
    K = Sculpt()
    for q, (n, t) in enumerate(plan.items()):
        rows = [0, .16, .36, .56, .76]
        g = np.zeros((len(rows) + 2, 5, 3))
        fold = np.array([-.002, -.013, .020, -.013, -.002]) + (.007 if t["odd"] else -.003)
        for j in range(5):
            L = t["belt"] - t["hem"][j]
            fr = rows + [1 - band / L, 1.0]
            if fr[-2] < fr[-3] + .05:
                fr[-3] = fr[-2] - .06
            a = math.radians(t["a"][j])
            for i, f in enumerate(fr):
                p = _at(t, j, f)
                k = fold[j] * min(1, f * 1.5 + .10) + rg.uniform(-.004, .004) * (0 < i < len(fr) - 2)
                g[i, j] = p + np.array([math.sin(a), 0, math.cos(a)]) * k
        J1, J2 = _at(t, 2, CUT[0])[1], _at(t, 2, CUT[1])[1]

        def w(p, n=n, J1=J1, J2=J2):
            h = (J1 - J2) * .5
            k = float(xf.sm(J1 + .05, J1 - .05, p[1]))
            v = gw(p)
            if k > 0:
                u = float(xf.sm(J2 + h, J2 - h, p[1]))
                v = wmix(v, nw((n + "_1", 1 - u), (n + "_2", u)), k)
            return v
        gg = g if t["s"] > 0 else g[:, ::-1]
        K.sheet(gg, cloth.planes(col, seed + q * 7, .075, {len(rows): trim}), th, inner=lining, w=w, edge=lt(trim, .20))
        if mark is not None:
            f = surf(g)
            R = len(rows) + 1
            v0 = len(rows) / R          # the row where the border begins
            o = np.array([0, .9, 0])
            embroider(K, f, [[(0, v0 - .030), (.25, v0 - .030), (.5, v0 - .030), (.75, v0 - .030), (1, v0 - .030)]], .0075, mark, w, out=o)
            if peaks:
                embroider(K, f, [[(.24, v0 - .058), (.37, v0 - .100), (.5, v0 - .145), (.63, v0 - .100), (.76, v0 - .058)], [(.41, v0 - .060), (.5, v0 - .088), (.59, v0 - .060)]], .0065, mark, w, out=o)
    S.add(K)
    return K


# ------------------------------------------------------------------ the pack
def rucksack(S, c, size, col, rollcol, leather=STRAP, metal=PEWTER, r=.072, hl=None, xs=.27, w=None, lid=None, snow=True, seed=5):
    """The pack, its bedroll strapped on top. Returns the capsules that loose cloth must stay out of."""
    c = np.asarray(c, float)
    W, H, D = size
    hl = W * .56 if hl is None else hl
    w = w or {"chest": .80, "spine": .20}
    cloth.pack(S, c, size, col, lid, leather, metal, w, .50, xs, True, seed)
    y = c[1] + H * .54 + r * .78
    z = c[2] - D * .08
    cloth.roll(S, (0, y, z), r, hl, rollcol, leather, (-W * xs / hl, W * xs / hl), w, 11, metal, seed)
    m = Sculpt()
    for s in (1, -1):          # the straps run from the roll down over the lid
        x = s * W * xs
        P_ = [np.array(p) for p in ((x, y - r * .55, z - r * .92), (x, c[1] + H * .40, c[2] - D * .62), (x, c[1] + H * .10, c[2] - D * .69))]
        for a, b in zip(P_[:-1], P_[1:]):
            d = xf.unit(b - a)
            n = np.cross([1.0, 0, 0], d)
            n = n if n[2] < 0 else -n
            m.prism([a - [.011, 0, 0], a + [.011, 0, 0], b + [.011, 0, 0], b - [.011, 0, 0]], n, .006, leather)
    # side buckles and a coil of cord on the right
    m.torus((-W * .60, c[1] - H * .05, c[2] - D * .1), .050, .050, .009, lin("#8A7A5E"), 9, 4, xf.rz(90), None, 1.0, 3, .002)
    m.torus((-W * .615, c[1] - H * .06, c[2] - D * .1), .043, .043, .009, lin("#7A6B52"), 9, 4, xf.rz(84), None, 1.0, 5, .002)
    m.weigh(0, w)
    S.add(m)
    if snow:
        cloth.dust(S, [((0, y + r, z), (hl * 1.1, r * .6, r * 1.1))], seed + 2, keep=.75)
    return [(np.array([-hl, y, z]), np.array([hl, y, z]), r + .012), (np.array([-W * .22, c[1] + H * .12, c[2]]), np.array([W * .22, c[1] + H * .12, c[2]]), D * .60 + .02), (np.array([-W * .22, c[1] - H * .24, c[2]]), np.array([W * .22, c[1] - H * .24, c[2]]), D * .60 + .02)]


def lamp_trail(at, size=.66):
    at = np.asarray(at, float)
    return dict(name="skirt_lamp", single=True, parent="chest", cloth="lamp", joints=[at], tip=at - [0, .30 * size + .035, 0])


def lamp(S, at, size=.66, w=None):
    """The small lantern on its chain at the left of the pack. All of it below the hook is on the bone skirt_lamp."""
    at = np.asarray(at, float)
    _, L, _, _ = arsenal.lantern()
    o = arsenal.SEAT * [-1, 1, 1]
    M = np.array([[0, 1.0, 0], [1, 0, 0], [0, 0, -1]])
    top = at - [0, .050, 0]
    L.v = [(M.T @ (np.asarray(v, float) - o)) * size + top for v in L.v]
    S.add(L, w={"skirt_lamp": 1.0})
    m = Sculpt()
    for i in range(3):          # three links
        y = at[1] - .010 - .017 * i
        m.torus((at[0], y, at[2]), .0085, .0085, .0030, lin("#8A7E68"), 6, 3, xf.rx(90) if i % 2 else xf.rx(90) @ xf.rz(90))
    m.weigh(0, {"skirt_lamp": 1.0})
    S.add(m)
    S.block(at + [0, .008, .012], (.020, .030, .040), STRAP, None, .004, w=w or {"chest": .80, "spine": .20})


# ------------------------------------------------------------------ scarf, fur
def along(J, names):
    """Weights along a chain by the nearest place on its line of joints."""
    P_ = [np.asarray(p, float) for p in J]
    n = len(names)

    def f(p):
        best = (9e9, 0)
        for i in range(n):
            ab = P_[i + 1] - P_[i]
            u = float(np.clip((p - P_[i]) @ ab / (ab @ ab), 0, 1))
            q = np.linalg.norm(p - P_[i] - ab * u)
            if q < best[0]:
                best = (q, i + u)
        w = {names[0]: 1.0}
        for i in range(1, n):
            k = float(xf.sm(i - .5, i + .5, best[1]))
            if k > 0:
                w = wmix(w, {names[i]: 1.0}, k)
        return w
    return f


def chain_of(c):
    return [np.asarray(p, float) for p in c["joints"]] + [np.asarray(c["tip"], float)], [bone_name(c, i) for i in range(len(c["joints"]))]


def streamer(S, c, wid, col, mark, out=(0, 0, -1), torn=.09, th=.010, rows=13, seed=3, motif=True, ripple=.020, lift=.0035):
    """One end of the scarf: broad, rippled, woven with a pale pattern, its edge torn into points. wid: widths along it. out: the way it faces at rest, one
    vector or one per joint."""
    J, names = chain_of(c)
    rg = rnd(seed)
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(J[:-1], J[1:])])])
    tt = np.linspace(0, 1, rows)
    P_ = np.stack([xf.pchip(list(L / L[-1]), [p[k] for p in J], tt) for k in range(3)], -1)
    out = np.asarray(out, float)
    O_ = np.broadcast_to(out, (rows, 3)) if out.ndim == 1 else np.stack([np.interp(tt, L / L[-1], out[:, k]) for k in range(3)], -1)
    W = np.interp(tt, np.linspace(0, 1, len(wid)), wid)
    U = np.array([-.5, -.27, 0, .27, .5])
    end = np.array([.55, -.75, 1.0, -.55, .20]) * torn + rg.uniform(-.012, .012, 5)
    g = np.zeros((rows, 5, 3))
    for i in range(rows):
        t = xf.unit(P_[min(i + 1, rows - 1)] - P_[max(i - 1, 0)])
        n = xf.unit(O_[i] - t * (O_[i] @ t))
        s = np.cross(t, n)
        k = min(1, i / 2.5)
        for j, u in enumerate(U):
            z = ripple * k * math.sin(i * 1.15 + j * 1.5 + seed) + ripple * .5 * (1 if j % 2 else -1) * k
            g[i, j] = P_[i] + s * W[i] * u + n * z + t * end[j] * float(xf.sm(.84, 1.0, tt[i]))
    wf = along(J, names)
    S.sheet(g, cloth.planes(col, seed, .11), th, inner=cool(col, .16), ref=P_.mean(0) - O_[rows // 2] * .6, w=wf, top=True, edge=lt(col, .22))
    if not motif:
        return g
    f = surf(g)
    # the grid's side that the sheet took as its face
    n0 = f(.5, .5)[1]
    face = 1 if n0 @ O_[rows // 2] > 0 else -1
    base = P_ - O_ * .6
    # a border, a big peak over it with a solid tooth inside, a diamond above
    v = .87
    P2 = [[(.05, v + .012), (.95, v + .012)], [(.05, v - .022), (.28, v - .070), (.5, v - .135), (.72, v - .070), (.95, v - .022)], [(.32, v - .020), (.5, v - .062), (.68, v - .020)],
          [(.5, v - .262), (.70, v - .212), (.5, v - .160), (.30, v - .212), (.5, v - .262)], [(.05, v - .290), (.95, v - .290)]]
    embroider(S, f, P2, .0125, mark, wf, lift, both=th, out=base[int(v * (rows - 1))])
    return g


def mane(S, w, rings, col, n=26, seed=3, jag=.045, th=.016, inner=None, amt=.12):
    """A mantle of ragged fur: each layer is a collar cut into points of uneven length. rings: per layer [(y, rx, rz)] from the neck out to the edge."""
    rg = rnd(seed)
    for L, lay in enumerate(rings):
        R = len(lay)
        g = np.zeros((R + 1, n, 3))
        lg = rg.uniform(.45, 1.35, n) * jag
        for j in range(n):
            a = 2 * math.pi * (j + .5 * (L % 2)) / n
            s, c = math.sin(a), math.cos(a)
            for i, (y, rx, rz) in enumerate(lay):
                k = 1 + (.035 if j % 2 else -.03) * (i > 0) + rg.uniform(-.015, .015) * (i > 0)
                g[i, j] = [s * rx * k, y(math.degrees(a)) if callable(y) else y, c * rz * k - .012]
                g[i, j][1] += (.010 if j % 2 else -.006) * (i > 0)
            d = g[R - 1, j] - g[R - 2, j]
            g[R, j] = g[R - 1, j] + xf.unit(d + [0, -.02, 0]) * (lg[j] if j % 2 else -lg[j] * .25)
        S.sheet(g, cloth.planes(col, seed + L, amt), th, closed=True, inner=dk(col, .35) if inner is None else inner, w=w, edge=lt(col, .14))


# ------------------------------------------------------------------ hands and feet
def bracers(m, rig, ys, r, col=HIDE_D, metal=PEWTER, wd=.018):
    """Straps round a gauntlet, each with a small buckle on the back of the arm. In the straight-down arm frame."""
    for k, y in enumerate(ys):
        rr = r[k] if isinstance(r, (list, tuple)) else r
        m.shell([oval(-y + e, q, q * 1.06, q * 1.06, 9, ph=.5) for e, q in ((wd / 2, rr - .004), (wd / 2, rr + .004), (-wd / 2, rr + .004), (-wd / 2, rr - .004))], [col, lt(col, .10), dk(col, .2)], arm_w(rig))
        for dy, dz, sy, sz in ((.009, 0, .004, .022), (-.009, 0, .004, .022), (0, .010, .020, .004), (0, -.010, .020, .004)):
            m.block((rr + .007, -y + dy, dz - .012), (.005, sy, sz), lt(metal, .18) if dy > 0 else metal, w=arm_w(rig))


def boot_straps(S, rig, ys, col=HIDE_D, metal=PEWTER, wd=.020, tilt=6):
    """Leather straps round the shafts, buckled on the outside. ys: [(height, radius)]."""
    hx = rig.d["hipx"]
    for s, k in ((1, "l"), (-1, "r")):
        wl = leg_w(rig, side=k)
        for i, (y, r) in enumerate(ys):
            t = math.tan(math.radians(tilt)) * (1 if i % 2 else -1)
            m = Sculpt()
            R = []
            for e, q in ((wd / 2, r - .004), (wd / 2, r + .005), (-wd / 2, r + .005), (-wd / 2, r - .004)):
                o = oval(0, q, q * 1.08, q * 1.10, 10, ph=.5)
                o[:, 1] = y + e + o[:, 2] * t
                o[:, 2] -= .004
                R.append(o)
            m.shell(R, [col, lt(col, .12), dk(col, .2)])
            a = math.radians(118)
            f = np.array([math.sin(a), 0, math.cos(a)])
            M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1)
            c = f * (r + .009) + [0, y + f[2] * r * t, -.004]
            for dx, dy, sx, sy in ((0, .012, .030, .0045), (0, -.012, .030, .0045), (.013, 0, .0045, .022), (-.013, 0, .0045, .022)):
                m.block(c + M @ [dx, dy, 0], (sx, sy, .006), lt(metal, .18) if dy > 0 else metal, M)
            m.v = [np.array([v[0] * s + s * hx, v[1], v[2]]) for v in m.v]
            if s < 0:
                m.f = [(i_[::-1], c_[::-1], e_[::-1], g_) for i_, c_, e_, g_ in m.f]
            m.weigh(0, wl)
            S.add(m)


def tread(S, rig, wid, col, h=.014):
    """Lugs under the sole: what one sees of a boot from behind at every step."""
    d = rig.d
    zh, zb, zt, ty = d["heel"], d["ball"], d["toe"], d["toe_y"]
    fl = lambda z: 0.0 if z <= zb else ty * ((z - zb) / (zt - zb)) ** 1.4
    for s, k in ((1, "l"), (-1, "r")):
        for z, a, dz in ((zh + .016, .78, .020), (zh + .044, .86, .020), (zb * .72, 1.0, .018), (zb * 1.02, 1.10, .018), (zb + (zt - zb) * .38, 1.08, .018), (zb + (zt - zb) * .74, .84, .016)):
            for q in (1, -1):
                x = q * a * wid * .50
                S.block((s * d["hipx"] + x, fl(z) + h / 2, z), (a * wid * .84, h, dz), lt(col, .10) if q > 0 else col, None, .002, w={"foot_" + k: 1.0})
