"""Heavy winter cloth, second generation: sleeves and trousers that bunch like folded paper, thick turned cuffs, boots with a sole, a welt and a toe cap,
small aged buckles, lapels with a lining, stitched seams, embroidery, and snow that has settled on whatever looks up."""
import math
import numpy as np
from mathutils import Vector
from . import xf
from .parts import arm_w, leg_w, tuck, flip, Sculpt, Cast, strap, stroke, oval, nw, wmix, dk, lt, mix, lin, rnd

PEWTER, OLDBRASS = lin("#77736C"), lin("#7C6544")
SNOW = lin("#A9AFBF")
LACE = lin("#8A7B66")


def cool(c, t=.10):
    """The facet turned from the light: a step down and towards slate."""
    return np.asarray(c, float) * (1 - t) * np.array([1 - .25 * t, 1, 1 + .55 * t])


def warm(c, t=.10):
    """The facet turned to it: a step up and towards straw."""
    return np.asarray(c, float) * (1 + t) * np.array([1 + .30 * t, 1, 1 - .45 * t])


def planes(col, seed=1, amt=.075, over={}):
    """Flat washes for a sheet of cloth: each fold keeps its own tone from top to bottom, a facet here and there strays. over: rows of another colour."""
    rg = rnd(seed)
    c, f = rg.uniform(-1, 1, 64), rg.uniform(-1, 1, (32, 64))
    c = np.where(np.arange(64) % 2, np.abs(c), -np.abs(c) * .9)

    def g(i, j):
        t = amt * (.72 * c[j % 64] + .45 * f[i % 32, j % 64])
        return (warm if t > 0 else cool)(over.get(i, col), abs(t))
    return g


# ------------------------------------------------------------------ bunched tubes
def fold_rings(prof, bands, n=9, seed=3, jit=.003, ph=.25, pw=2.2, inside=.5, sign=1):
    """Rings of a cloth tube along Y. prof: [(y, half width x, half depth z[, dz])]. bands: [(y0, y1, folds, depth)]: between y0 and y1 the cloth piles up
    in that many creases. Every other ring is turned half a facet, so the planes between them are lozenges. sign: -1 when y counts down an arm."""
    rg = rnd(seed)
    p = sorted((list(q) + [0] * (4 - len(q)) for q in prof), key=lambda q: q[0])
    ys = [q[0] for q in p]
    f = lambda y: [float(np.interp(y, ys, [q[k] for q in p])) for k in (1, 2, 3)]
    st = [(y, 0.0) for y in ys if not any(b[0] - .004 < y < b[1] + .004 for b in bands)]
    for y0, y1, k, dp in bands:
        for i in range(2 * k + 1):
            st.append((y0 + (y1 - y0) * i / (2 * k), dp if i % 2 else -dp * .55))
    st.sort()
    out, info = [], []
    for i, (y, am) in enumerate(st):
        a, b, dz = f(y)
        r = oval(sign * y, 1, 1, 1, n, ph=ph + .5 * (i % 2), pw=pw)
        c = r[:, 2] / np.maximum(np.hypot(r[:, 0], r[:, 2]), 1e-6)
        k = am * (1 + inside * c * (1 if sign < 0 else -1)) + rg.uniform(-1, 1, n) * (jit + abs(am) * .30)
        r[:, 0] *= a + k
        r[:, 2] = r[:, 2] * (b + k) + dz
        r[:, 1] += rg.uniform(-1, 1, n) * (jit + abs(am) * .8)
        out.append(r)
        info.append(am)
    return out, info


def washes(col, info, seed=1, amt=.055):
    """Colours for the bands of a bunched tube: the plane above a fold is lit, the one below it sinks."""
    rg = rnd(seed)
    n = len(info)
    tab = rg.uniform(-1, 1, (n, 40))

    def f(i, j):
        s = (1 if info[i + 1] > info[i] + 1e-6 else (-1 if info[i + 1] < info[i] - 1e-6 else 0)) if i + 1 < n else 0
        t = amt * (.75 * s + .7 * tab[i, j % 40])
        return warm(col, t) if t > 0 else cool(col, -t)
    return f


def sleeve(m, rig, prof, bands, col, n=9, seed=3, jit=.003, inner=None):
    """In the straight-down arm frame, y counted down from the shoulder."""
    R, info = fold_rings(prof, bands, n, seed, jit, sign=-1)
    w = arm_w(rig)
    m.shell(R, washes(col, info, seed), w, True, False)
    last = R[-1]
    c = last.mean(0)
    m.shell([last, c + (last - c) * .84, c + (last - c) * .70 + np.array([0, .04, 0])], [lt(col, .1), dk(col, .5) if inner is None else inner], w, False, True, capcol=dk(col, .6), flip=True)


def cuff(m, w, y0, y1, r, col, th=.014, n=9, seed=5, sign=-1, depth=1.06, jit=.0022, lip=.10, fur=0.0, at=(0, 0), mirror=1):
    """A turned-up cuff with real thickness: full in the middle, rolled at the edge, open to a dark inside. y0 to y1 along the limb; r: the sleeve under it."""
    rg = rnd(seed)
    h = y1 - y0
    R = []
    for i, (t, k) in enumerate(((.06, -.35), (.0, .45), (.16, .95), (.62, 1.12), (.93, .95), (1.0, .35), (.93, -.55))):
        q = oval(sign * (y0 + h * t), 1, 1, 1, n, ph=.25 + .5 * (i in (3, 4)), pw=2.3)
        rr = r + th * k + rg.uniform(-jit, jit, n) * (i not in (0, 6))
        q = q * np.stack([rr, np.ones(n), rr * depth], 1)
        q[:, 1] += rg.uniform(-jit, jit, n) * (0 < i < 6)
        if fur and i in (3, 4, 5):
            z = np.arange(n) % 2
            q[:, 1] += sign * fur * z * rg.uniform(.6, 1.3, n) * (i - 2) / 3
            q[:, [0, 2]] *= (1 + .10 * z)[:, None]
        q[:, 0] = q[:, 0] * mirror + at[0]
        q[:, 2] += at[1]
        R.append(q if mirror > 0 else q[::-1])
    tab = rg.uniform(-.06, .06, (6, n))
    tone = (dk(col, .35), lt(col, lip), col, lt(col, .05), lt(col, lip * 1.2), dk(col, .55))
    m.shell(R, lambda i, j: (warm if tab[i, j] > 0 else cool)(tone[i], abs(tab[i, j])), w)


def glove(m, rig, s, col, cuffcol=None, wrist=.034, flare=.044, long=.075):
    """Glove with four fingers that can be counted, knuckle planes and a stitched gauntlet. Fingers ride the two finger bones."""
    y0 = -(rig.d["uarm"] + rig.d["farm"])
    w = lambda p: nw(("lower_arm_l", float(xf.sm(y0 + .012, y0 + .035, p[1]))), ("hand_l", 1 - float(xf.sm(y0 + .012, y0 + .035, p[1]))))
    ring = lambda y, x, hx, hz, z=0.0, n=6: oval(y0 + y * s, hx * s, hz * s, hz * s, n, cx=x * s, cz=z * s, ph=.5, pw=2.6)
    cc = col if cuffcol is None else cuffcol
    # gauntlet
    G = [oval(y0 + long * s, flare * s * .82, flare * s * .86, flare * s * .86, 8, ph=.5), oval(y0 + long * s, flare * s, flare * s * 1.05, flare * s * 1.05, 8, ph=.5), oval(y0 + long * .45 * s, flare * s * .92, flare * s * .96, flare * s * .96, 8, ph=.5), oval(y0 + .010 * s, wrist * s * .80, wrist * s * .92, wrist * s * .92, 8, ph=.5)]
    m.shell(G, [lt(cc, .12), lt(cc, .05), cc], arm_w(rig))
    # palm and back of the hand
    m.shell([ring(.020, 0, .023, .028), ring(-.008, 0, .0225, .031), ring(-.036, -.001, .0235, .0395, .001), ring(-.066, -.004, .0215, .0405, .001), ring(-.074, -.006, .016, .036, .001)], lambda i, j: lt(col, .07) if (i * 2 + j) % 3 == 0 else col, w, True, True)
    k1 = lambda t: nw(("hand_l", 1 - t), ("finger_l_1", t))
    root_, mid_, tip_ = k1(.5), nw(("finger_l_1", .5), ("finger_l_2", .5)), {"finger_l_2": 1.0}
    for i, (z0, hz, L) in enumerate(((.0275, .0105, .070), (.0075, .0108, .074), (-.0125, .0103, .070), (-.0305, .0092, .058))):
        k = L / .07
        m.shell([ring(-.062, -.004, .0165, hz * 1.05, z0, 5), ring(-.062 - .031 * k, -.013, .0150, hz, z0 * .98, 5)], (lt(col, .06), col)[i % 2], [root_, mid_], True, False)
        m.shell([ring(-.062 - .031 * k, -.013, .0142, hz * .97, z0 * .98, 5), ring(-.062 - .056 * k, -.029, .0125, hz * .90, z0 * .95, 5), ring(-.062 - .069 * k, -.040, .008, hz * .66, z0 * .92, 5)], (col, lt(col, .05))[i % 2], [mid_, tip_, tip_], False, True)
    m.shell([ring(-.010, -.002, .0150, .0130, .030, 5), ring(-.046, -.014, .0140, .0135, .050, 5), ring(-.066, -.022, .0125, .0120, .055, 5), ring(-.084, -.030, .0080, .0080, .054, 5)], lambda i, j: lt(col, .06) if j % 2 else col, w, True, True)


# ------------------------------------------------------------------ legs
def trousers(S, rig, prof, bands, col, pelvis, under, coat=None, n=9, seed=6, jit=.004, outseam=None):
    """Trouser legs that bunch at the knee and balloon over the boot. What the coat hides at rest is painted like the coat, so a leg that brushes the cloth
    for a frame never shows as a dark patch."""
    w = leg_w(rig)
    hx = rig.d["hipx"]
    Q = Sculpt()
    for s in (1, -1):
        q = Sculpt()
        R, info = fold_rings(prof, bands, n, seed, jit, pw=2.3, inside=-.5)
        rings = []
        for r in R[::-1]:
            r = r.copy()
            r[:, 0] = r[:, 0] * s + s * hx
            r[:, 0] = np.where(r[:, 0] * s < .006, s * .006, r[:, 0])
            rings.append(r if s > 0 else r[::-1])
        q.shell(rings, washes(col, info[::-1], seed + s), w, False, True)
        tuck(q, under)
        if outseam is not None:
            C = Cast(q, (s * hx, 0))
            y1, y0 = outseam
            strap(q, C, [(s * 88, y1 + (y0 - y1) * i / 7) for i in range(8)], .010, .0025, cool(col, .16), .001)
        Q.add(q)
    yb, yt, rx, zf, zb = pelvis
    q = Sculpt()
    q.shell([oval(yt, rx * .92, zf * .92, zb * .92, 10), oval((yt + yb) * .5, rx, zf, zb, 10), oval(yb, rx * .8, zf * .75, zb * .8, 10)], col, {"hips": 1.0}, True, True)
    tuck(q, under)
    Q.add(q)
    if coat is not None:
        Q.split()
        V = np.array(Q.v)
        for i, (idx, cs, es, sg) in enumerate(Q.f):
            p = V[list(idx)]
            nn = xf.unit(np.cross(p[1] - p[0], p[2] - p[0]))
            c = p.mean(0)
            a = math.atan2(c[0], c[2])
            o = np.array([math.sin(a), 0, math.cos(a)]) * 1.5
            away = nn[0] * math.sin(a) + nn[2] * math.cos(a) > .25          # not the inside of a thigh, which shows between the open fronts
            hit = lambda y: under.tree.ray_cast(Vector((o[0], y, o[2])), Vector((-o[0], 0, -o[2])), 1.45)[0] is not None
            if away and abs(a) > 1.2 and nn[2] < .45 and nn[1] > -.5 and hit(c[1]) and hit(p[:, 1].min() - .02):
                Q.f[i] = (idx, [np.asarray(coat)] * len(idx), es, sg)
    S.add(Q)


def boots(S, rig, top, r, col, wid=.052, hi=None, sole=None, cap=None, welt=None, lace=LACE, rows=4, cuffcol=None, cuff_h=.066, cuff_r=None, cuff_th=.018, fur=0.0, sth=.024, seed=9, wrap=None, recess=0.0):
    """Work boots: a thick sole with a heel and an arch, a paler welt, a round toe box under its own cap, a shaft that creases at the ankle, laces drawn
    through two facings, and a turned cuff on top."""
    d = rig.d
    h, zh, zb, zt, ty = d["ankle"], d["heel"], d["ball"], d["toe"], d["toe_y"]
    hi = h * 1.02 if hi is None else hi
    sole = dk(col, .50) if sole is None else sole
    cap = lt(col, .10) if cap is None else cap
    welt = mix(lt(col, .35), LACE, .35) if welt is None else welt
    B = Sculpt()
    # --- foot, left, about its own centre line; x > 0 is the outside
    q = Sculpt()
    fl = lambda z: 0.0 if z <= zb else ty * ((z - zb) / (zt - zb)) ** 1.4
    out = [(zh - .004, .46), (zh + .010, .80), (zh + .030, .90), (zh + .048, .88), (zb * .45, .90), (zb * .80, 1.10), (zb + .3 * (zt - zb), 1.15), (zb + .70 * (zt - zb), .98), (zt - .006, .66), (zt + .004, .30)]
    arch = {3: .000, 4: .010}
    L_ = [(-a * wid * (.96 if z > 0 else 1), z) for z, a in out]
    R_ = [(a * wid * (1.02 if z > 0 else 1), z) for z, a in out]
    m = len(out)
    lay = []
    for y, g in ((recess, .94), (sth * .72, 1.02), (sth * .72, 1.075), (sth, 1.075), (sth + .001, .98)):
        ring = [[x * g, fl(z) + (y if y > recess else recess + arch.get(i, 0) * (not recess)), z * (1 + (g - 1) * .35)] for i, (x, z) in enumerate(R_)] + [[x * g, fl(z) + (y if y > recess else recess + arch.get(m - 1 - i, 0) * (not recess)), z * (1 + (g - 1) * .35)] for i, (x, z) in enumerate(L_[::-1])]
        lay.append(np.array(ring))
    q.shell(lay, [sole, dk(welt, .35), welt, lt(welt, .12)], None, True, False)
    # heel block: a dark notch where the heel ends
    q.block((0, .006, zh + .052), (wid * 1.70, .013, .006), dk(sole, .5))
    # upper: half sections from heel to toe over the welt
    sec = [(zh + .000, .42, .92, .30), (zh + .014, .82, 1.10, .52), (zh + .040, .90, 1.16, .60), (zb * .42, .90, 1.02, .52), (zb * .80, 1.06, .82, .52), (zb + .16 * (zt - zb), 1.11, .72, .56)]
    tip = [(zb + .20 * (zt - zb), 1.16, .75, .60), (zb + .62 * (zt - zb), 1.02, .70, .56), (zt - .010, .70, .52, .40), (zt - .001, .34, .30, .16)]
    def loft(sc, c, endcap):
        ids = []
        for z, a, t, b in sc:
            y = fl(z) + sth
            H_ = hi * t - sth
            ids.append(q.add_v([[a * wid, y, z], [a * wid * 1.03, y + H_ * .40, z - .001], [(a * .55 + b * .45) * wid * 1.05, y + H_ * .82, z - .003], [b * .42 * wid, y + H_, z - .004],
                                [-b * .42 * wid, y + H_, z - .004], [-(a * .55 + b * .45) * wid, y + H_ * .82, z - .003], [-a * wid * .98, y + H_ * .40, z - .001], [-a * wid * .95, y, z]]))
        s0 = ids[0]
        for i in range(len(ids) - 1):
            for j in range(7):
                q.add_f([ids[i] + j, ids[i] + j + 1, ids[i + 1] + j + 1, ids[i + 1] + j], c(i, j))
        q.add_f([ids[-1] + j for j in range(8)], c(len(ids) - 2, 0))
        q.add_f([ids[0] + j for j in range(8)][::-1], c(0, 0))
        return s0
    mk = q.mark()
    loft(sec, lambda i, j: (warm(col, .05) if (i + j) % 2 else cool(col, .05)) if i else dk(col, .12), False)
    q._outward(mk)
    mk = q.mark()
    loft(tip, lambda i, j: warm(cap, .06) if j in (2, 3) else (cap if (i + j) % 2 else cool(cap, .06)), True)
    q._outward(mk)
    for i in range(len(q.v)):
        t = float(xf.sm(h * .85, h * 1.35, q.v[i][1])) * .5
        q.w[i] = nw(("foot_l", 1 - t), ("lower_leg_l", t))
    for s, k in ((1, "l"), (-1, "r")):
        o = Sculpt()
        o.merge(q, np.diag([float(s), 1, 1]), [s * d["hipx"], 0, 0])
        if s < 0:
            o.w = [{flip(b): v for b, v in w_.items()} for w_ in o.w]
        # shaft
        pr = [(h * .55, r * .86, r * 1.02), (h * .92, r * .92, r * 1.08), (h * 1.55, r * .98, r * 1.03), (h + (top - h) * .55, r * 1.02, r * 1.05), (top, r * 1.10, r * 1.14)]
        R, info = fold_rings(pr, [(h * .95, h * 1.75, 1, .0045)], 10, seed + s, .0018, pw=2.4, inside=0)
        wl = leg_w(rig, side=k)
        rr = []
        for x in R:
            x = x.copy()
            x[:, 2] -= .004
            x[:, 0] = x[:, 0] * s + s * d["hipx"]
            rr.append(x if s > 0 else x[::-1])
        o.shell(rr, washes(col, info, seed, .06), wl, False, True)
        C = Cast(o, (s * d["hipx"], -.004))
        y0, y1 = h * .98, top - .012
        K = Sculpt()
        if wrap is None:
            for a in (30, -30):          # facings either side of the lacing, and the seam behind
                strap(K, C, [(a * .92, y0 + .002), (a, y0 + (y1 - y0) * .35), (a, y0 + (y1 - y0) * .7), (a, y1)], .015, .0035, cool(col, .14), .0008)
            strap(K, C, [(180, h * .75), (180, y0 + (y1 - y0) * .5), (180, y1)], .011, .003, cool(col, .14), .0008)
            strap(K, C, [(a, y0 + (y1 - y0) * .06 + (.010 if abs(a) < 60 else 0)) for a in (-150, -110, -75, -45)], .008, .002, cool(col, .18), .0008)
            strap(K, C, [(a, y0 + (y1 - y0) * .06 + (.010 if abs(a) < 60 else 0)) for a in (45, 75, 110, 150)], .008, .002, cool(col, .18), .0008)
        if lace is not None and rows:
            for i in range(rows):
                a, b = y0 + (y1 - y0) * (i + .10) / rows, y0 + (y1 - y0) * (i + .86) / rows
                for g in (1, -1):
                    strap(K, C, [(-27 * g, a), (0, (a + b) / 2), (27 * g, b)], .0062, .003, lace, .0036 + .001 * (g > 0))
            bw = y1 - .004
            for g in (1, -1):            # the bow
                K.clump([C.ring(0, bw, .008)[0], C.ring(16 * g, bw + .002, .016)[0], C.ring(27 * g, bw - .014, .010)[0]], [.007, .013, .005], [.003, .004, .002], (0, 0, 1), lace, None, tip=False)
        K.w = [wl(v) for v in K.v]
        o.add(K)
        if cuffcol is not None:
            cr = r * 1.18 if cuff_r is None else cuff_r
            cuff(o, wl, top - cuff_h * .42, top + cuff_h * .58, cr, cuffcol, cuff_th, 10, seed + 3 + s, 1, 1.05, fur=-fur, at=(s * d["hipx"], -.003), mirror=s)
        B.add(o)
    S.add(B)


# ------------------------------------------------------------------ hardware, seams, marks
def buckle(S, cast, phi, y, s=.040, col=PEWTER, w=None, lift=.014, tall=1.0, prong=True):
    """A small forged frame: four round-cornered bars with thickness, a tongue across it, its near edges worn bright."""
    p, n, ww = cast.ring(phi, y)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1)
    m = Sculpt()
    W, H, t, th = s / 2, s * tall / 2, s * .13, .0062
    k = t * .9
    o = [(W - k, H), (W, H - k), (W, -H + k), (W - k, -H), (-W + k, -H), (-W, -H + k), (-W, H - k), (-W + k, H)]
    i_ = [(max(-W + t, min(W - t, x)), max(-H + t, min(H - t, y_))) for x, y_ in o]
    A, B_, C_, D_ = m.add_v([[x, y_, 0] for x, y_ in o]), m.add_v([[x * .94, y_ * .94, th] for x, y_ in o]), m.add_v([[x, y_, th * .8] for x, y_ in i_]), m.add_v([[x, y_, 0] for x, y_ in i_])
    for j in range(8):
        l = (j + 1) % 8
        up = j in (6, 7, 5)
        m.add_f([A + l, A + j, B_ + j, B_ + l], lt(col, .22) if up else dk(col, .20))
        m.add_f([B_ + l, B_ + j, C_ + j, C_ + l], lt(col, .14) if up else col)
        m.add_f([C_ + l, C_ + j, D_ + j, D_ + l], dk(col, .35))
    m._outward(0)
    if prong:
        m.block((-t * .3, 0, th * .7), (s * .92, t * .62, .0045), lt(col, .10))
    S.add(m, M, p + f * lift, w or ww)


def stitches(S, cast, path, col, width=.0032, gap=.012, dash=.011, lift=.0022, front=None):
    """A broken line of thread. path: [(phi, y)] close enough to follow the cloth."""
    P_ = np.array(path, float)
    q = np.array([cast.ring(a, y)[0] for a, y in P_])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = 0.0
    while t + dash < L[-1]:
        a = [np.interp(v, L, P_[:, 0]) for v in (t, t + dash)]
        y = [np.interp(v, L, P_[:, 1]) for v in (t, t + dash)]
        A, B_ = cast.ring(a[0], y[0], lift), cast.ring(a[1], y[1], lift)
        d = xf.unit(B_[0] - A[0])
        s = np.cross(d, xf.unit(A[1] + B_[1])) * width / 2
        i = S.add_v([A[0] - s, A[0] + s, B_[0] + s, B_[0] - s], [A[2], A[2], B_[2], B_[2]])
        f = [i, i + 1, i + 2, i + 3]
        nn = np.cross(S.v[i + 1] - S.v[i], S.v[i + 2] - S.v[i])
        S.add_f(f if nn @ A[1] > 0 else f[::-1], col, 0, .001)
        t += dash + gap


def seam(S, cast, path, col, width=.0085, lift=.0012, thread=None, side=6):
    """A felled seam: a low ridge, darker than the cloth, with a line of thread beside it."""
    strap(S, cast, path, width, .0028, cool(col, .15), lift, edge=lt(col, .10))
    if thread is not None:
        stitches(S, cast, [(a + side, y) for a, y in path], thread)


def frieze(S, cast, y, col, amp=.018, period=.062, width=.0055, phis=(0, 360), lift=.003, tops=True, line=True, slope=None):
    """Embroidery round a hem: a chain of peaks, each second one with a small peak inside, over a single thread. y: height or f(phi)."""
    yy = y if callable(y) else (lambda p: y)
    r = np.linalg.norm((cast.ring((phis[0] + phis[1]) / 2, yy((phis[0] + phis[1]) / 2))[0])[[0, 2]])
    n = max(3, int(round(math.radians(phis[1] - phis[0]) * r / period)))
    st = (phis[1] - phis[0]) / n
    for i in range(n):
        a = phis[0] + st * i
        pk = lambda u, v: (a + st * u, yy(a + st * u) + v * amp)
        path = [pk(0, 0), pk(.25, .5), pk(.5, 1), pk(.75, .5), pk(1, 0)]
        _thread(S, cast, path, width, col, lift)
        if tops and i % 2 == 0:
            _thread(S, cast, [pk(.32, 0), pk(.5, .38), pk(.68, 0)], width * .9, col, lift)
    if line:
        k = n * 2
        _thread(S, cast, [(phis[0] + (phis[1] - phis[0]) * i / k, yy(phis[0] + (phis[1] - phis[0]) * i / k) - amp * .55) for i in range(k + 1)], width * .8, col, lift)


def _thread(S, cast, path, width, col, lift):
    q = [cast.ring(a, y, lift) for a, y in path]
    n = len(q)
    L, Rr = [], []
    for i in range(n):
        d = xf.unit(q[min(i + 1, n - 1)][0] - q[max(i - 1, 0)][0])
        s = np.cross(d, xf.unit(q[i][1])) * width / 2
        L.append(q[i][0] - s)
        Rr.append(q[i][0] + s)
    a, b = S.add_v(L, [x[2] for x in q]), S.add_v(Rr, [x[2] for x in q])
    for i in range(n - 1):
        f = [a + i, b + i, b + i + 1, a + i + 1]
        nn = np.cross(S.v[f[1]] - S.v[f[0]], S.v[f[2]] - S.v[f[0]])
        S.add_f(f if nn @ q[i][1] > 0 else f[::-1], col, 0, .001)


def lapels(S, cast, path, col, lining, w, th=.010, neck=(0, -.01), edge=None):
    """The two halves of an open collar, turned out over the chest. path: [(phi inside, y inside, radius inside or None, phi outside, y outside, lift outside)] from
    behind the neck to the point of the V."""
    for s in (1, -1):
        g = []
        for pi, yi, ri, po, yo, lo in path:
            a = math.radians(pi * s)
            I = np.array([math.sin(a) * ri + neck[0], yi, math.cos(a) * ri + neck[1]]) if ri is not None else cast.ring(pi * s, yi, .006)[0]
            O = cast.ring(po * s, yo, lo)[0]
            M = I * .5 + O * .5
            M = M + xf.unit(np.array([M[0], .03, M[2]])) * np.linalg.norm(O - I) * .16
            g.append([I, M, O])
        g = np.array(g)
        g = g if s > 0 else g[:, ::-1]
        S.sheet(g, lambda i, j: warm(lining, .06) if (i + j) % 2 else cool(lining, .04), th, inner=dk(col, .1), ref=(0, g[..., 1].mean() - .3, 0), w=w, top=True, edge=lt(lining, .16) if edge is None else edge)


def pocket(S, cast, phi, y, size, col, flap=.36, w=None, lift=.004, button=None, tilt=0.0, th=.010):
    """A patch pocket with its flap: laid on the cloth, stitched, buttoned."""
    W, H = size
    R = np.linalg.norm((cast.ring(phi, y)[0])[[0, 2]])
    dg = lambda x: math.degrees(x / R)
    pt = lambda x, yy, l: cast.ring(phi + dg(x * math.cos(tilt) - yy * math.sin(tilt)), y + yy * math.cos(tilt) + x * math.sin(tilt), l)[0]
    g = np.array([[pt(x * W, yy * H, lift + th * k) for x, k in ((-.5, .5), (-.18, 1), (.2, 1), (.5, .5))] for yy in (.5, .05, -.40, -.5)])
    S.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(col, .05), th, ref=(0, y, 0), w=w, top=True)
    g = np.array([[pt(x * W * 1.08, yy * H + (-.05 * H if abs(x) < .1 and i == 2 else 0), lift + th * (1.5 + .3 * i)) for x in (-.5, 0, .5)] for i, yy in enumerate((.56, .30, .5 - flap))])
    S.sheet(g, lt(col, .07), .007, ref=(0, y, 0), w=w, top=True, edge=lt(col, .22))
    if button is not None:
        c = pt(0, (.5 - flap) * H + .010, lift + th * 2.2)
        S.block(c, (.012, .012, .007), button, xf.ry(phi), .003, w=w if not callable(w) else w(c))


def dust(S, spots, seed=2, col=SNOW, up=.50, lift=.0035, keep=.75, size=(.45, .95)):
    """Snow caught on what looks up: each such facet inside one of the spots [(centre, radius)] carries a smaller, crooked flake of itself."""
    rg = rnd(seed)
    S.split()
    V = np.array(S.v)
    for idx, cs, es, sg in list(S.f):
        if es[0] > 0:
            continue
        p = V[list(idx)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        l = np.linalg.norm(n)
        if l < 6e-5 or n[1] / l < up:
            continue
        c = p.mean(0)
        if not any(np.linalg.norm((c - np.asarray(o)) / np.asarray(r, float)) < 1 for o, r in spots) or rg.uniform() > keep:
            continue
        k = rg.uniform(size[0], size[1], len(p))[:, None]
        q = c + (p - c) * k + n / l * lift
        a = S.add_v(q, None)
        for i, j in enumerate(idx):
            S.w[a + i] = S.w[j]
        S.add_f([a + i for i in range(len(p))], col * rg.uniform(.94, 1.04))


def fringe(S, e0, e1, down, n, length, th, col, w, seed=3):
    """Knotted tassels along the end of a scarf from e0 to e1."""
    rg = rnd(seed)
    e0, e1, down = np.asarray(e0, float), np.asarray(e1, float), xf.unit(np.asarray(down, float))
    a = xf.unit(e1 - e0)
    o = np.cross(a, down)
    W = np.linalg.norm(e1 - e0) / n
    for i in range(n):
        c = e0 + (e1 - e0) * (i + .5) / n
        l = length * rg.uniform(.82, 1.18)
        d = xf.unit(down + a * rg.uniform(-.10, .10))
        S.clump([c, c + d * l * .22, c + d * l * .62, c + d * l], [W * .50, W * .62, W * .86, W * .30], [th * .7, th * .9, th * .8, th * .3], o, col if i % 2 else lt(col, .10), w, tip=False)


# ------------------------------------------------------------------ garments
def body(S, prof, bands, col, w, n=14, seed=2, jit=.004, cap=True):
    """A jacket from the hips to the neck. prof: [(y, half width, front, back)]; bands as in fold_rings: where it bunches over a belt."""
    R, info = fold_rings([(y, a, (f + b) / 2, (f - b) / 2) for y, a, f, b in prof], bands, n, seed, jit, ph=0, pw=2.35, inside=.2, sign=1)
    S.shell(R, washes(col, info, seed, .06), w, cap, cap)


def pleats(n_wide, narrow=.30, start=0.0, span=360.0, seed=1, jit=.12):
    """Angles for a skirt whose folds are broad planes with a narrow return between them."""
    rg = rnd(seed)
    st = span / n_wide
    out = []
    for i in range(n_wide):
        k = rg.uniform(-jit, jit) * st
        out += [start + i * st + k * (i > 0), start + (i + 1 - narrow) * st + k]
    return out + ([start + span] if span < 359 else [])


def hem_band(S, cast, y, phis, col, width=.026, closed=False, lift=.002):
    """A turned hem: a band of the same cloth, a shade off, with thread above it."""
    yy = y if callable(y) else (lambda p: y)
    path = [(p, yy(p) + width * .55) for p in phis]
    strap(S, cast, path, width, .003, col, lift, edge=lt(col, .15), closed=closed)


# ------------------------------------------------------------------ bags
def satchel(S, cast, phi, y, size, col, w=None, lift=.004, tilt=0, metal=PEWTER, flap=.58, straps=1, piping=None, seed=3):
    """A leather bag against the body: a full belly, darker gussets, a flap that folds over the edge, a strap with a small buckle. Returns (centre, frame)."""
    p, n, ww = cast.ring(phi, y)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1) @ xf.rz(tilt)
    W, H, D = size
    c = p + f * (D * .5 + lift)
    w = w or ww
    m = Sculpt()
    rg = rnd(seed)
    rows = []
    for yy, kx, kz in ((.5, .90, .74), (.30, .97, .92), (-.10, 1.02, 1.06), (-.36, 1.0, 1.02), (-.5, .86, .66)):
        x, z, b = W / 2 * kx, D / 2 * kz, min(W, D) * .16
        rows.append(np.array([[x - b, yy * H, z], [x, yy * H, z - b], [x, yy * H, -z + b], [x - b, yy * H, -z], [-x + b, yy * H, -z], [-x, yy * H, -z + b], [-x, yy * H, z - b], [-x + b, yy * H, z]]) + rg.uniform(-.0015, .0015, (8, 3)))
    m.shell(rows, lambda i, j: cool(col, .16) if j in (0, 1, 2, 4, 5, 6) else ((warm if i % 2 else cool)(col, .04)), None, True, True, capcol=dk(col, .3))
    zf = D / 2
    fy = H / 2 - H * flap
    X = (-.5, -.2, .2, .5)
    g = np.array([[[x * W * k, yy + (0 if abs(x) > .3 else e), z + (0 if abs(x) > .3 else b)] for x in X] for k, yy, z, e, b in
                  ((.94, H * .47, -zf * .80, .004, 0), (1.03, H * .535, -zf * .10, .005, 0), (1.05, H * .50, zf * .80, .004, .002), (1.06, H * .34, zf * 1.02, 0, .005), (1.06, fy + H * .12, zf * 1.13, 0, .006), (1.0, fy, zf * 1.14, -H * .035, .006))])
    m.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(lt(col, .07), .05), .006, ref=(0, 0, 0), edge=lt(col, .26) if piping is None else piping)
    for x in ((0,) if straps == 1 else (-.26, .26)):
        x *= W
        sw = max(.012, min(.018, W * .15))
        m.block((x, fy + H * .10, zf * 1.14 + .010), (sw, H * .34, .005), dk(col, .28))
        m.block((x, fy - H * .10, zf * 1.05 + .006), (sw * .9, H * .20, .005), dk(col, .34))
        b = sw * .86
        yb = fy + H * .02
        for dx, dy, sx, sy in ((0, b, 2.2 * b, .0045), (0, -b, 2.2 * b, .0045), (b, 0, .0045, 2 * b), (-b, 0, .0045, 2 * b)):
            m.block((x + dx, yb + dy, zf * 1.14 + .014), (sx, sy, .0055), lt(metal, .18) if dy > 0 else metal)
    S.add(m, M, c, w)
    return c, M


def pack(S, c, size, col, lid=None, leather=None, metal=PEWTER, w=None, fl=.50, xs=.27, pockets=True, seed=5):
    """A canvas pack with a round belly, side pockets under their own flaps, a lid that folds over the top and two straps with small buckles."""
    w = w or {"chest": .78, "spine": .22}
    c = np.asarray(c, float)
    W, H, D = size
    lid = lt(col, .07) if lid is None else lid
    leather = lin("#4A3630") if leather is None else leather
    rg = rnd(seed)
    m = Sculpt()
    rows = []
    for yy, kx, kf, kb in ((-.5, .84, .80, .62), (-.40, 1.0, .96, .94), (-.12, 1.04, 1.0, 1.10), (.20, 1.0, 1.0, 1.02), (.44, .94, .98, .86), (.50, .84, .80, .60)):
        x, zf, zb, b = W / 2 * kx, D / 2 * kf, D / 2 * kb, min(W, D) * .20
        rows.append(np.array([[x - b, yy * H, zf], [x, yy * H, zf - b], [x, yy * H, -zb + b], [x - b, yy * H, -zb], [0, yy * H, -zb * 1.04], [-x + b, yy * H, -zb], [-x, yy * H, -zb + b], [-x, yy * H, zf - b], [-x + b, yy * H, zf]]) + rg.uniform(-.003, .003, (9, 3)))
    m.shell(rows, lambda i, j: (warm if (i + j) % 2 else cool)(col, .06), None, True, True, capcol=dk(col, .2))
    if pockets:
        for s in (1, -1):
            q = Sculpt()
            q.block((s * W * .56, -H * .16, .004), (W * .22, H * .50, D * .66), cool(col, .10), None, .012, (.86, .84))
            q.block((s * W * .575, H * .075, .002), (W * .25, H * .10, D * .72), lt(col, .10), None, .007)
            m.add(q)
    y1 = H / 2 - H * fl
    X = (-.5, -.18, .18, .5)
    g = np.array([[[x * W * k, yy + (0 if abs(x) > .3 else e), z - (0 if abs(x) > .3 else b)] for x in X] for k, yy, z, e, b in
                  ((.92, H * .46, D * .46, .004, 0), (1.03, H * .555, D * .18, .010, 0), (1.05, H * .56, -D * .26, .010, .002), (1.07, H * .44, -D * .50, .004, .008), (1.07, (H * .40 + y1) / 2, -D * .585, 0, .010), (1.03, y1, -D * .59, -.010, .008))])
    m.sheet(g, lambda i, j: (warm if (i + j) % 2 else cool)(lid, .06), .009, ref=(0, 0, 0), edge=lt(lid, .24))
    m.block((0, -H * .20, -D * .5 - .012), (W * .46, H * .32, .020), cool(col, .08), None, .006, (.96, .9))          # pocket under the lid
    for s in (1, -1):
        x = s * W * xs
        z = -D * .60
        m.block((x, (H * .40 + y1) / 2 + .004, z - .012), (.021, H * .40, .006), leather)
        m.block((x, y1 - H * .11, z + .006), (.019, H * .22, .006), dk(leather, .2))
        yb, b = y1 + .012, .0125
        for dx, dy, sx, sy in ((0, b, 2.5 * b, .005), (0, -b, 2.5 * b, .005), (b * 1.1, 0, .005, 2 * b), (-b * 1.1, 0, .005, 2 * b)):
            m.block((x + dx, yb + dy, z - .017), (sx, sy, .006), lt(metal, .20) if dy > 0 else metal)
    m.pole([(-.022, H * .54, -D * .02), (-.014, H * .60, -D * .02), (.014, H * .60, -D * .02), (.022, H * .54, -D * .02)], [.006] * 4, leather, 4)
    S.add(m, None, c, w)


def braces(S, C, tops, lows, wid, col, metal=PEWTER, buckle_at=None, lift=.006, n=7, bs=1.12):
    """Pack straps down the front of both shoulders, with a line of thread and a small buckle."""
    for s in (1, -1):
        P_ = [(s * (tops[0] + (lows[0] - tops[0]) * i / (n - 1)), tops[1] + (lows[1] - tops[1]) * i / (n - 1)) for i in range(n)]
        strap(S, C, P_, wid, .009, col, lift, edge=lt(col, .16))
        if buckle_at is not None:
            t = (buckle_at - tops[1]) / (lows[1] - tops[1])
            buckle(S, C, s * (tops[0] + (lows[0] - tops[0]) * t), buckle_at, wid * bs, metal, None, lift + .010)


def hood(S, y, rn, rs, zb, drop, col, lining, w=None, n=12, zf=.10, vee=.085, puff=1.0, seed=4, z0=-.01, point=.03, jit=.006, rim=None):
    """A hood thrown back: a thick rim round the neck with its lining showing, then broad folded planes that run together to a point between the shoulders."""
    rg = rnd(seed)
    w = w or (lambda p: nw(("chest", .84), ("neck", .16)))
    rows = []
    for k, (kn, kr, dy, kd) in enumerate(((1.0, 0, -.030, 0), (.98, .05, .030, 0), (.80, .22, .070 * puff, 0), (.52, .48, .070 * puff, .04), (.14, .86, .030 * puff, .16), (0, 1.0, -.020, .50), (.04, .92, -.055, .88), (.30, .62, -.066, 1.0), (.70, .22, -.050, .92))):
        r = []
        for j in range(n):
            a = 2 * math.pi * j / n
            b = .5 - .5 * math.cos(a)
            sx = math.sin(a)
            q = np.array([sx * rn, 0, math.cos(a) * rn]) * (1 - kr) + np.array([sx * rs * (.84 + .16 * b), 0, math.cos(a) * (zf if math.cos(a) > 0 else zb)]) * kr
            pt_ = point * kd * max(0, math.cos(math.pi - a)) ** 8
            yy = y + dy * (.55 + .45 * b) - (1 - b) ** 3 * vee * (.35 + kr) - (drop * kd + pt_) * b ** 2.2 - (1 - b) * .012 * kd
            f = (1 if (j + k) % 2 else -1) * .007 * puff * min(1, kr * 2) * b          # planes fold over one another
            r.append([q[0] * (1 + f * 4), yy + f, q[2] * (1 + f * 5) + z0])
        r = np.array(r)
        if 2 < k < 8:
            r += rg.uniform(-jit, jit, r.shape)
        rows.append(r)
    rim = lt(col, .10) if rim is None else rim
    tab = rg.uniform(-1, 1, (9, n))
    S.shell(rows, lambda i, j: dk(lining, .30) if i == 0 else (lining if i == 1 else (rim if i == 2 else (warm if tab[i, j] > 0 else cool)(col, abs(tab[i, j]) * .09))), w)


def roll(S, c, r, hl, col, leather, straps=(-.55, .55), w=None, n=10, metal=PEWTER, seed=2):
    """A wool bedroll: slightly crushed, wound ends, two straps with buckles, blanket edge hanging a little."""
    w = w or {"chest": .78, "spine": .22}
    c = np.asarray(c, float)
    rg = rnd(seed)
    B = Sculpt()
    a = (np.arange(n) + .3) * 2 * math.pi / n
    cr = np.stack([np.cos(a), np.sin(a)], 1)
    rings = []
    for x, k in ((-hl, .80), (-hl * .97, .98), (-hl * .74, 1.02), (straps[0] * hl, .95), (0, 1.03), (straps[1] * hl, .95), (hl * .74, 1.02), (hl * .97, .98), (hl, .80)):
        k = k + rg.uniform(-.025, .025, n)
        rings.append(np.stack([np.full(n, x), cr[:, 0] * r * k, cr[:, 1] * r * k], 1) + c)
    tab = rg.uniform(-1, 1, (9, n))
    B.shell(rings, lambda i, j: (warm if tab[i, j] > 0 else cool)(col, abs(tab[i, j]) * .09), None, True, True, capcol=dk(col, .10))
    for s in (1, -1):
        sp = [np.array([s * (hl + .003), math.cos(i * .95) * r * (.74 - .66 * i / 13), math.sin(i * .95) * r * (.74 - .66 * i / 13)]) + c for i in range(14)]
        for p, q in zip(sp[:-1], sp[1:]):
            u = np.cross([s, 0, 0], xf.unit(q - p)) * r * .065
            i0 = B.add_v([p - u, p + u, q + u, q - u])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            B.add_f(f if np.cross(2 * u, q - p)[0] * s > 0 else f[::-1], dk(col, .50))
    for x in straps:
        x *= hl
        B.shell([np.stack([np.full(n, x + e), cr[:, 0] * (r + g), cr[:, 1] * (r + g)], 1) + c for e, g in ((-.011, -.006), (-.011, .004), (.011, .004), (.011, -.006))], [leather, lt(leather, .08), leather])
        for dx, dy, sx, sy in ((0, .012, .030, .005), (0, -.012, .030, .005), (.013, 0, .005, .022), (-.013, 0, .005, .022)):
            B.block(c + [x + dx, r * .30 + dy, -r - .006], (sx, sy, .006), metal)
    B.weigh(0, w)
    S.add(B)
