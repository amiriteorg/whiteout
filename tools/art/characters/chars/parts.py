"""Body parts and clothing shared by everyone: head, hands, boots, legs, sleeves, bags."""
import math
import numpy as np
from mathutils import Vector
from . import xf
from .sculpt import (Sculpt, Cast, strap, stroke, patch, mountain, oval, nw, wmix, dk, lt, mix, lin, rnd, P)

SKIN, BLUSH = lin("#EBB594"), lin("#DD8C6E")
SKIN_PALE, SKIN_TAN = lin("#E6BBA2"), lin("#C98D6B")
IVORY, IVORY_D = lin("#DDD0C1"), lin("#B9AA9C")
RUST, RUST_D, RUST_L = lin("#B14B31"), lin("#853627"), lin("#C5603F")
LEA, LEA_D, LEA_L = lin("#70503F"), lin("#4B3733"), lin("#94704F")
BRASS = lin("#B99A6B")
PLUM = lin("#5A464D")
INK = lin("#2E2B37")
FUR, FUR_D = lin("#DFD0C2"), lin("#B9A697")
TEAL, TEAL_D = lin("#3E686A"), lin("#2C4C52")
OCHRE, OCHRE_D = lin("#C08532"), lin("#90602A")
NAVY, NAVY_D = lin("#474C76"), lin("#30345A")
BOOT, BOOT_D = lin("#664A40"), lin("#443331")
EMBER = lin("#B6503A")
GLOVE = lin("#54413C")


def flip(b):
    """Left bone name to right."""
    return b[:-2] + "_r" if b.endswith("_l") else b.replace("coat_l_", "coat_r_").replace("finger_l_", "finger_r_")


# ------------------------------------------------------------------ weights
def torso_w(rig, soft=.05):
    d = rig.J
    ys = [(d["spine"][1], "hips", "spine"), (d["chest"][1], "spine", "chest"), (d["neck"][1] + .02, "chest", "neck")]
    sx, sy = d["upper_arm_l"][0], d["upper_arm_l"][1]

    def f(p):
        w = {"hips": 1.0}
        for y, a, b in ys:
            t = float(xf.sm(y - soft, y + soft, p[1]))
            if t > 0:
                w = wmix(w, {b: 1.0}, t)
        k = "l" if p[0] > 0 else "r"
        s = float(xf.sm(.55, 1.05, abs(p[0]) / sx) * xf.sm(sy - .13, sy - .02, p[1]))
        if s > 0:
            w = wmix(w, {"shoulder_" + k: .65, "upper_arm_" + k: .35}, .7 * s)
        return w
    return f


def skirt_w(rig, ytop, yhem, soft=.12, split=False, legs=0.0):
    """Below the belt: hips give way to the three coat chains by angle, second bone lower down."""
    j2 = {k: rig.J["coat_%s_2" % k][1] for k in "lrb"}

    def f(p):
        a = math.degrees(math.atan2(p[0], p[2] + .001))
        t = float(xf.sm(0, soft, ytop - p[1]))
        aa = abs(a)
        b = float(xf.sm(82, 136, aa))
        k = "l" if a > 0 else "r"
        o = "r" if a > 0 else "l"
        m = .5 * (1 - float(xf.sm(0, 26 if not split else 3, aa)))
        w = []
        for q, v in ((k, (1 - b) * (1 - m)), (o, (1 - b) * m), ("b", b)):
            if v > 0:
                s = float(xf.sm(j2[q] + .07, j2[q] - .07, p[1]))
                w += [("coat_%s_1" % q, v * (1 - s) * t), ("coat_%s_2" % q, v * s * t)]
        return nw(("hips", 1 - t), *w)
    return f


def garment_w(rig, ybelt, yhem, **k):
    a, b = torso_w(rig), skirt_w(rig, ybelt, yhem, **k)
    return lambda p: a(p) if p[1] >= ybelt else b(p)


def cape_w(rig, y0, arm=.62, tail=None, chain="scarf"):
    """Shoulder cape: chest, with the sides carried by the upper arms. tail: (y_start, y_end) hands over to the scarf chain."""
    sx = rig.J["upper_arm_l"][0]
    tw = torso_w(rig)
    ys = [rig.J["%s_%d" % (chain, i)][1] for i in range(1, 5)] if chain == "scarf" else None

    def f(p):
        k = "l" if p[0] > 0 else "r"
        s = float(xf.sm(.55, 1.35, abs(p[0]) / sx)) * arm * float(xf.sm(y0 + .02, y0 - .08, p[1]))
        base = nw(("chest", 1.0)) if p[1] < rig.J["neck"][1] else nw(("chest", .7), ("neck", .3))
        w = wmix(base, {"upper_arm_" + k: 1.0}, s)
        if tail and p[2] < .02:
            t = float(xf.sm(tail[0], tail[1], p[1]))
            if t > 0:
                w = wmix(w, chain_w(ys, "scarf")(p), t)
        return w
    return f


def chain_w(vals, name, axis=1, desc=True):
    """Blend along a chain of joints by coordinate."""
    def f(p):
        v = p[axis]
        w = {name + "_1": 1.0}
        for i in range(1, len(vals)):
            h = abs(vals[i] - vals[i - 1]) * .5
            t = float(xf.sm(vals[i] + h, vals[i] - h, v))
            if t > 0:
                w = wmix(w, {"%s_%d" % (name, i + 1): 1.0}, t)
        return w
    return f


# ------------------------------------------------------------------ head
RINGS = [(-.02, .10, .34, .02), (.045, .185, .405, -.10), (.17, .265, .415, -.20), (.31, .318, .405, -.36), (.47, .345, .385, -.44), (.62, .350, .375, -.47),
         (.78, .335, .372, -.46), (.91, .265, .285, -.38), (1.0, .12, .10, -.20)]


def head(S, rig, skin=SKIN, blush=BLUSH, brow=INK, eye=lin("#33262B"), H=.235, ear=.42, earup=14, wide=1.0, brow_t=1.0, frown=0.0, mouth=0.0, jaw=1.0,
         old=False, white=True, freckles=False, neck_r=.047, neckcol=None, lids=0.0, brow_y=0.0):
    """Builds the head around the head joint; returns (Cast of the skull, to-model function)."""
    o = rig.J["head"] + np.array([0, -.022, .012])
    h = Sculpt()
    rings = []
    ang = [(0, 1.0, None), (.50, .965, None), (.87, .60, None), (1.0, .04, None), (.90, None, .55), (.52, None, .93), (0, None, 1.0)]
    for i, (y, w, zf, zb) in enumerate(RINGS):
        if i in (1, 2):
            w = w * jaw
        w *= wide
        half = []
        for fx, a, b in ang:
            z = zf * a if a is not None and a > .1 else (zb * b if b is not None else .06 * (zf + zb))
            half.append((fx * w, z))
        pts = half + [(-x, z) for x, z in half[-2:0:-1]]
        rings.append(np.array([[x * H, y * H, z * H] for x, z in pts]))
    hc = {"head": 1.0}
    skd = mix(skin, blush, .35)
    h.shell(rings, lambda i, j: (dk(skin, .12) if i == 0 else skin), hc, True, True)
    c0 = Cast(h)
    zf = lambda x, y: c0.front(x, y)[0][2]
    # nose: a small wedge
    ny, nt = .335 * H, .55 * H
    n0, n1 = [0, nt, zf(0, nt) - .002], [0, .375 * H, zf(0, .375 * H) + .095 * H]
    n2, n3 = [.062 * H, ny, zf(.06 * H, ny) - .001], [-.062 * H, ny, zf(.06 * H, ny) - .001]
    n4 = [0, .315 * H, zf(0, .315 * H) + .02 * H]
    b = h.add_v([n0, n1, n2, n3, n4], hc)
    h.add_f([b, b + 1, b + 2], lt(skin, .10))
    h.add_f([b, b + 3, b + 1], skin)
    h.add_f([b + 1, b + 4, b + 2], mix(skin, blush, .75))
    h.add_f([b + 1, b + 3, b + 4], mix(skin, blush, .75))
    for s in (1, -1):
        m = lambda q: [(s * x * H, y * H) for x, y in (q if s > 0 else q[::-1])]
        # cheek: a breath of colour, high enough above the skin not to sink into the next facet
        patch(h, c0, m([(.175, .335), (.255, .315), (.265, .385), (.200, .405)]), mix(skin, blush, .24), lift=.0030)
        # eye: a calm, half-lidded almond; the iris fills it and the upper lid lies on it
        ey = .497 - lids * .01
        patch(h, c0, m([(.088, ey - .004), (.112, ey - .030), (.182, ey - .034), (.228, ey - .002), (.205, ey + .030), (.122, ey + .028)]), lin("#CFBFB6") if white else dk(skin, .3), lift=.0016)
        patch(h, c0, m([(.122, ey + .030), (.126, ey - .031), (.184, ey - .033), (.190, ey + .030)]), eye, lift=.0026)
        patch(h, c0, m([(.140, ey + .014), (.142, ey - .001), (.156, ey - .001), (.156, ey + .014)]), lin("#B9AAA6"), lift=.0032)
        lash = mix(dk(brow, .1), lin("#3A2C2C"), .6)
        patch(h, c0, m([(.074, ey + .000), (.120, ey + .016 - lids * .02), (.205, ey + .018 - lids * .02), (.258, ey + .006), (.214, ey + .046), (.114, ey + .044)]), lash, lift=.0036)
        # brow
        f = frown * .03
        by = .588 + brow_y
        patch(h, c0, m([(.062, by - f), (.150, by + .012), (.255, by - .012 + f), (.262, by + .006 + f), (.160, by + .012 + .032 * brow_t), (.068, by - f + .034 * brow_t)]), brow, lift=.0040)
        if old:
            patch(h, c0, m([(.10, .30), (.115, .30), (.175, .22), (.160, .215)]), dk(skin, .28), lift=.0012)
        if freckles:
            for x, y in ((.12, .37), (.20, .385), (.155, .345)):
                patch(h, c0, m([(x, y), (x + .012, y - .010), (x + .022, y + .002), (x + .010, y + .012)]), mix(skin, blush, 1.0) * .8, lift=.0040)
        # ear: a long leaf, hollow at the front
        if ear > 0:
            e = ear * H
            u = math.radians(earup)
            dr = xf.unit(np.array([s * math.cos(u) * .86, math.sin(u), -.50]))
            up = xf.unit(np.array([0, 1, 0]) - dr * dr[1])
            fr = np.cross(up, dr) * s
            if fr[2] < 0:
                fr = -fr
            r = np.array([s * .325 * H * wide, .43 * H, -.035 * H])
            s0 = h.mark()
            hh = .105 * H
            P_ = [r - up * hh, r + up * hh * .9, r + dr * e * .38 - up * hh * .80, r + dr * e * .38 + up * hh * .95, r + dr * e]
            bk = [p - fr * .10 * H * k for p, k in zip(P_, (.6, .6, .5, .5, 0))]
            q = h.add_v([p + fr * .015 for p in P_], hc)
            k = h.add_v(bk[:4], hc)
            hol = h.add_v([r + dr * e * .16 - fr * .004, r + dr * e * .52 - fr * .003 + up * hh * .05], hc)
            inn = mix(skin, blush, .8)
            rim = lt(skin, .05)
            # front: rim to hollow
            for a_, b_, c_ in ((q + 1, q + 3, hol), (q + 3, hol + 1, hol), (q + 3, q + 4, hol + 1), (q, hol, q + 2), (q + 2, hol, hol + 1), (q + 2, hol + 1, q + 4), (q, q + 1, hol)):
                h.add_f([a_, b_, c_] if s < 0 else [a_, c_, b_], inn if (hol in (a_, b_, c_) and hol + 1 in (a_, b_, c_)) or a_ == q else rim)
            for f in ((q + 1, k + 1, k + 3, q + 3), (q + 3, k + 3, q + 4), (q, q + 2, k + 2, k), (q + 2, q + 4, k + 2), (k + 1, k, k + 2, k + 3), (k + 3, k + 2, q + 4)):
                h.add_f(list(f) if s < 0 else list(f)[::-1], mix(skin, blush, .22))
    # mouth
    mz = mouth * .016
    patch(h, c0, [(-.085 * H, (.205 + mz) * H), (0, .198 * H), (.085 * H, (.205 + mz) * H), (.080 * H, (.222 + mz) * H), (0, .218 * H), (-.080 * H, (.222 + mz) * H)], dk(blush, .38), lift=.0014)
    patch(h, c0, [(-.040 * H, .158 * H), (.040 * H, .158 * H), (.030 * H, .176 * H), (-.030 * H, .176 * H)], mix(skin, blush, .5) * .92, lift=.0012)
    S.add(h, t=o)
    # neck
    nj = rig.J["neck"]
    nc = dk(skin, .14) if neckcol is None else neckcol
    S.shell([oval(nj[1] - .05, neck_r * 1.25, neck_r * 1.1, neck_r * 1.2, 8, cz=nj[2]), oval(nj[1] + .02, neck_r, neck_r, neck_r, 8, cz=nj[2] + .002), oval(rig.J["head"][1] + .035, neck_r * .95, neck_r * .8, neck_r, 8, cz=o[2] - .018)],
            nc, [{"chest": .8, "neck": .2}, {"neck": 1.0}, {"head": 1.0}])
    return h, o, H


# ------------------------------------------------------------------ arms
def arm_part(rig, k, build):
    """build(m) sculpts in the straight-down frame of the LEFT arm (origin at the shoulder, palm towards -X, thumb +Z)."""
    m = Sculpt()
    build(m)
    s = 1 if k == "l" else -1
    if s < 0:
        o = Sculpt()
        o.merge(m, np.diag([-1.0, 1, 1]))
        o.w = [None if w is None else {flip(b): v for b, v in w.items()} for w in o.w]
        m = o
    M = rig.A[k]
    out = Sculpt()
    out.merge(m, M, rig.J["upper_arm_" + k])
    return out


def arm_w(rig, soft=.055):
    ua, fa = rig.d["uarm"], rig.d["farm"]

    def f(p):
        y = -p[1]
        a = float(xf.sm(.055, -.045, y))
        e = float(xf.sm(ua - soft, ua + soft, y))
        h = float(xf.sm(ua + fa - .018, ua + fa + .022, y))
        return nw(("shoulder_l", a * .55), ("upper_arm_l", (1 - e) * (1 - a * .55)), ("lower_arm_l", e * (1 - h)), ("hand_l", h))
    return f


def sleeve(m, rig, prof, col, n=8, cuff=None, inner=None, seed=3, jit=.004, ph=.5):
    """prof: [(distance down the arm, half width across (x), half depth (z), dz)]. cuff: list of colours per last bands."""
    rg = rnd(seed)
    rings = []
    for (y, a, b, *dz) in prof:
        r = oval(-y, a, b, b, n, cz=dz[0] if dz else 0, ph=ph, pw=2.2)
        r += rg.uniform(-jit, jit, r.shape) * [1, 1.6, 1]
        rings.append(r)
    nb = len(rings) - 1

    def cc(i, j):
        if cuff and i >= nb - len(cuff):
            c = cuff[i - (nb - len(cuff))]
            if c is not None:
                return c
        return col
    w = arm_w(rig)
    m.shell(rings, cc, w, True, False)
    # turn the hem inwards so the sleeve looks hollow
    a, b, *dz = prof[-1][1:]
    y = prof[-1][0]
    last = rings[-1]
    c = last.mean(0)
    r2 = c + (last - c) * .82
    r3 = c + (last - c) * .70 + np.array([0, .05, 0])
    ic = inner if inner is not None else dk(col, .45)
    m.shell([last, r2, r3], [lt(cc(nb - 1, 0), .1), ic], w, False, True, capcol=ic * .7, flip=True)


def hand(m, rig, s=1.0, col=GLOVE, tips=None, mitt=False, cuff=None):
    y0 = -(rig.d["uarm"] + rig.d["farm"])
    w = lambda p: nw(("lower_arm_l", float(xf.sm(y0 + .012, y0 + .035, p[1]))), ("hand_l", 1 - float(xf.sm(y0 + .012, y0 + .035, p[1]))))
    t = tips if tips is not None else col

    def ring(y, x, hx, hz, z=0.0, n=6):
        return oval(y0 + y * s, hx * s, hz * s, hz * s, n, cx=x * s, cz=z * s, ph=.5, pw=2.6)
    if mitt:
        m.shell([ring(.03, 0, .033, .040), ring(-.01, 0, .037, .046, .002, ), ring(-.055, -.004, .040, .056, .004), ring(-.10, -.014, .036, .050, .002), ring(-.13, -.026, .022, .034, 0)], col, w, True, True)
        m.shell([ring(-.02, -.004, .018, .016, .045, 5), ring(-.055, -.018, .020, .018, .062, 5), ring(-.085, -.028, .012, .012, .056, 5)], dk(col, .06), w, True, True)
        return
    m.shell([ring(.035, 0, .024, .028), ring(-.005, 0, .021, .028), ring(-.035, -.001, .022, .037, .001), ring(-.072, -.005, .020, .038, .001)], col, w, True, True)
    # fingers: index apart from the other three, relaxed curl; two hinges close them round a haft
    k1 = lambda t: nw(("hand_l", 1 - t), ("finger_l_1", t))
    root_, mid_, tip_ = k1(.5), nw(("finger_l_1", .5), ("finger_l_2", .5)), {"finger_l_2": 1.0}
    for z0, hz, L in ((.0245, .0125, .070), (-.012, .0235, .066)):
        k = L / .07
        m.shell([ring(-.064, -.005, .0165, hz, z0, 6), ring(-.064 - .030 * k, -.013, .0155, hz * .96, z0 * .97, 6)], col, [root_, mid_], False, tips is not None)
        m.shell([ring(-.064 - .030 * k, -.013, .0145, hz * .92, z0 * .97, 6), ring(-.064 - .056 * k, -.030, .0125, hz * .84, z0 * .93, 6), ring(-.064 - .068 * k, -.041, .008, hz * .62, z0 * .9, 6)], t, [mid_, tip_, tip_], False, True)
    m.shell([ring(-.018, -.004, .013, .012, .034, 5), ring(-.050, -.016, .012, .012, .051, 5), ring(-.078, -.027, .008, .008, .053, 5)], [col, t], w, True, True)


# ------------------------------------------------------------------ legs
def leg_w(rig, soft=.06, side=None):
    """side: "l" or "r" for parts of one leg that reach across the centre line, such as deep fur."""
    kn, an, hy = rig.J["lower_leg_l"][1], rig.J["foot_l"][1], rig.J["upper_leg_l"][1]

    def f(p):
        k = side or ("l" if p[0] > 0 else "r")
        h = float(xf.sm(hy - .05, hy + .06, p[1]))
        n = float(xf.sm(kn + soft, kn - soft, p[1]))
        a = float(xf.sm(an + .035, an - .01, p[1]))
        return nw(("hips", h), ("upper_leg_" + k, (1 - h) * (1 - n)), ("lower_leg_" + k, n * (1 - a)), ("foot_" + k, a))
    return f


def tuck(q, coat, gap=.024):
    """Pull trousers inside the coat that covers them, so nothing shows through when the legs swing."""
    lo = min(v[1] for v in coat.m.v)
    for i, v in enumerate(q.v):
        phi = math.degrees(math.atan2(v[0], v[2]))
        o = np.array([math.sin(math.radians(phi)), 0, math.cos(math.radians(phi))]) * 1.5
        h = coat.tree.ray_cast(Vector((o[0], v[1], o[2])), Vector((-o[0], 0, -o[2])), 1.45)
        if h[0] is None:
            continue
        r, R = math.hypot(v[0], v[2]), math.hypot(h[0][0], h[0][2])
        g = gap * float(xf.sm(lo + .02, lo + .14, v[1]))
        if g > 0 and r > R - g:
            k = max(R - g, .03) / r
            q.v[i] = np.array([v[0] * k, v[1], v[2] * k])


def legs(S, rig, prof, col, n=8, seed=5, jit=.004, pelvis=None, wrap=None, under=None):
    """prof: [(y, rx, zf, zb)] of the trouser leg, top to bottom. under: Cast of the coat skirt that hides the thighs."""
    w = leg_w(rig)
    hx = rig.d["hipx"]
    m = {}
    for s in (1, -1):
        rg = rnd(seed)
        q = Sculpt()
        rings = []
        for (y, rx, zf, zb) in prof:
            r = oval(y, rx, zf, zb, n, ph=.5, pw=2.3) + rg.uniform(-jit, jit, (n, 3)) * [1, 1.5, 1]
            r[:, 0] = r[:, 0] * s + s * hx
            # keep the thighs from crossing the centre line
            r[:, 0] = np.where(r[:, 0] * s < .006, s * .006, r[:, 0])
            rings.append(r if s > 0 else r[::-1])
        q.shell(rings, col, w, False, True)
        if under:
            tuck(q, under)
        S.add(q)
        m["l" if s > 0 else "r"] = q
    if pelvis:
        yb, yt, rx, zf, zb = pelvis
        q = Sculpt()
        q.shell([oval(yt, rx * .92, zf * .92, zb * .92, 10), oval((yt * .5 + yb * .5), rx, zf, zb, 10), oval(yb, rx * .8, zf * .75, zb * .8, 10)], col if not callable(col) else col(0, 0), {"hips": 1.0}, True, True)
        if under:
            tuck(q, under)
        S.add(q)
    return m


def boots(S, rig, shaft, col, sole=None, wid=.047, hi=None, toe_up=0.0, n=8, cap=None, instep=1.0, straps=0, seed=9):
    """Foot built as sections from heel to toe, plus a shaft. shaft: [(y, rx, zf, zb)] from the top down to the ankle."""
    d = rig.d
    h, zh, zb, zt, ty = d["ankle"], d["heel"], d["ball"], d["toe"], d["toe_y"]
    sole = dk(col, .42) if sole is None else sole
    cap = lt(col, .12) if cap is None else cap
    hi = h * .98 if hi is None else hi
    w = leg_w(rig)
    for s, k in ((1, "l"), (-1, "r")):
        q = Sculpt()
        # (z, half width, floor, top height, top half width)
        sec = [(zh, wid * .70, 0, hi * .80, wid * .42), (zh + .018, wid * .86, 0, hi * 1.05, wid * .66), (0.0, wid * .88, 0, hi * 1.12, wid * .74), (zb * .52, wid * .95, 0, hi * .86 * instep, wid * .62),
               (zb, wid * 1.10, 0, hi * .60 * instep, wid * .62), ((zb + zt) / 2, wid * 1.0, ty * .45, hi * .50 * instep, wid * .56), (zt, wid * .58, ty, ty + hi * .24, wid * .34)]
        rows = []
        for z, a, f, t, b in sec:
            st = f + min(.020, h * .24)
            out = .006 if z > .02 else 0
            rows.append(np.array([[-a * .94, f, z], [a * .94 + out, f, z], [a + out, st, z], [a * .97 + out, st + .002, z], [(a + b) / 2 * 1.03, (st * .45 + t * .55), z], [b, t, z], [-b, t, z], [-(a + b) / 2, st * .45 + t * .55, z], [-a * .97, st + .002, z], [-a, st, z]]))
        ids = [q.add_v(r) for r in rows]
        for i in range(len(rows) - 1):
            for j in range(10):
                l = (j + 1) % 10
                c = sole if j in (0, 1, 9) else (dk(col, .30) if j in (2, 8) else (cap if i >= 4 else (lt(col, .05) if i == 3 else col)))
                q.add_f([ids[i] + j, ids[i] + l, ids[i + 1] + l, ids[i + 1] + j], c)
        q.add_f([ids[0] + j for j in range(10)][::-1], col)
        q.add_f([ids[-1] + j for j in range(10)], dk(cap, .1))
        q._outward(0)
        for i in range(len(q.v)):
            y = q.v[i][1]
            t = float(xf.sm(h * .85, h * 1.35, y)) * .5
            q.w[i] = nw(("foot_l", 1 - t), ("lower_leg_l", t))
        o = Sculpt()
        if s < 0:
            o.merge(q, np.diag([-1.0, 1, 1]), [s * d["hipx"], 0, 0])
            o.w = [{flip(b): v for b, v in w_.items()} for w_ in o.w]
        else:
            o.merge(q, None, [s * d["hipx"], 0, 0])
        rg = rnd(seed)
        rings = []
        for (y, rx, zf, zb_) in shaft:
            r = oval(y, rx, zf, zb_, n, ph=.5, pw=2.4) + rg.uniform(-.0025, .0025, (n, 3))
            r[:, 0] = r[:, 0] * s + s * d["hipx"]
            rings.append(r if s > 0 else r[::-1])
        o.shell(rings, col, leg_w(rig, side="l" if s > 0 else "r"), True, False)
        S.add(o)


def leg_ring(S, rig, y0, y1, r0, r1, col, n=8, fur=0.0, seed=1, th=.012, w=None, lift=0):
    """Cuff round both shins: a hollow band, or fur with a ragged lower edge."""
    for s in (1, -1):
        rg = rnd(seed + (s > 0))
        m = n * (2 if fur else 1)
        a = oval(y0 - .012, r0 * .80, r0 * .80, r0 * .80, m)
        b = oval(y0, r0, r0 * 1.04, r0 * 1.04, m)
        c = oval((y0 + y1) / 2, r1 * 1.06, r1 * 1.1, r1 * 1.1, m)
        e = oval(y1, r1, r1 * 1.04, r1 * 1.04, m)
        f = oval(y1 + .012, r1 * .80, r1 * .8, r1 * .8, m)
        if fur:
            zig = np.where(np.arange(m) % 2 == 0, 1.0, 0.0)
            e[:, 1] -= zig * fur * rg.uniform(.7, 1.3, m)
            e[:, [0, 2]] *= (1 + .10 * zig)[:, None]
            b[:, 1] += (1 - zig) * fur * .35
            c[:, [0, 2]] *= (1 + .05 * (1 - zig))[:, None]
            c += rg.uniform(-.004, .004, c.shape)
        rings = [a, b, c, e, f]
        out = []
        for r in rings:
            r = r.copy()
            r[:, 0] = r[:, 0] * s + s * rig.d["hipx"]
            out.append(r if s > 0 else r[::-1])
        S.shell(out, [lt(col, .1), col, dk(col, .05), dk(col, .35)], w or leg_w(rig, side="l" if s > 0 else "r"))


# ------------------------------------------------------------------ kit
def satchel(S, cast, phi, y, size, col=LEA, w=None, lift=.0, tilt=0, buckle=BRASS, out=0.0, flap=.55, strapcol=None):
    """Bag hanging against the body at angle phi. size (width, height, depth)."""
    p, n, ww = cast.ring(phi, y)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1) @ xf.rz(tilt)
    W, H, D = size
    c = p + f * (D * .45 + lift)
    w = w or ww
    m = Sculpt()
    m.block((0, 0, 0), (W, H, D), col, None, min(W, H, D) * .16, (.90, .82))
    # flap: a folded plate over the top and front
    zf = D / 2 + .004
    fy = H / 2 - H * flap
    g = np.array([[[-W * .47, H * .47, -D * .42], [0, H * .51, -D * .42], [W * .47, H * .47, -D * .42]],
                  [[-W * .50, H * .53, 0], [0, H * .56, 0], [W * .50, H * .53, 0]],
                  [[-W * .51, H * .44, zf * .95], [0, H * .46, zf * 1.05], [W * .51, H * .44, zf * .95]],
                  [[-W * .50, fy + .012, zf + .004], [0, fy - .004, zf + .010], [W * .50, fy + .012, zf + .004]]])
    m.sheet(g, lt(col, .10), .008, ref=(0, 0, 0), edge=dk(col, .1))
    m.block((0, fy + .004, zf + .012), (W * .17, H * .22, .010), buckle)
    S.add(m, M, c, w)
    return c, M


def buckle(S, cast, phi, y, s, col=BRASS, w=None, lift=.018):
    """Square belt buckle, a frame with a dark middle."""
    p, n, ww = cast.ring(phi, y)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1)
    m = Sculpt()
    t = s * .20
    for x, yy, sx, sy in ((0, s / 2 - t / 2, s, t), (0, -s / 2 + t / 2, s, t), (s / 2 - t / 2, 0, t, s - 2 * t), (-s / 2 + t / 2, 0, t, s - 2 * t)):
        m.block((x, yy, 0), (sx, sy, .012), col)
    m.block((-.1 * s, 0, .003), (s * .5, t * .6, .010), lt(col, .2))
    S.add(m, M, p + f * lift, w or ww)


def torso(S, prof, col, w, n=12, seed=2, jit=.004, cap=True, ph=0.0):
    rg = rnd(seed)
    rings = [oval(y, rx, zf, zb, n, cz=cz, ph=ph) + rg.uniform(-jit, jit, (n, 3)) for (y, rx, zf, zb, cz) in prof]
    S.shell(rings, col, w, cap, cap)
    return rings


def skirt(ytop, rtop, hem, rhem, phis, rows=4, fold=.012, seed=4, bulge=0.0, ztop=1.0, zhem=1.0, belly=0.0, sharp=0.0):
    """Grid for a coat skirt. rtop/rhem: radius or f(phi); hem: height or f(phi). Folds grow towards the hem."""
    rg = rnd(seed)
    f = lambda v, p: v(p) if callable(v) else v
    g = np.zeros((rows, len(phis), 3))
    nj = rg.uniform(-1, 1, len(phis))
    for j, p in enumerate(phis):
        a = math.radians(p)
        for i in range(rows):
            t = i / (rows - 1)
            y = ytop + (f(hem, p) - ytop) * t
            r = f(rtop, p) + (f(rhem, p) - f(rtop, p)) * (t ** (1 - bulge) if t else 0)
            r += fold * t * ((1 if j % 2 else -1) + .5 * nj[j])
            zz = ztop + (zhem - ztop) * t
            g[i, j] = [math.sin(a) * r, y, math.cos(a) * r * zz]
    return g


def polar(a, b=None):
    """Piecewise linear f(phi) from (phi, value) points on 0..360."""
    k = sorted(a)
    x = np.array([q for q, _ in k], float)
    v = np.array([q for _, q in k], float)
    x2 = np.concatenate([x - 360, x, x + 360])
    v2 = np.concatenate([v, v, v])
    return lambda p: float(np.interp(p % 360, x2, v2))


def fur_collar(S, rows, col, w, n=22, seed=11, thick=.03):
    """Layered jagged fur. rows: [(y, rx, zf, zb, spike)] top to bottom; spike lengthens every other point downwards and out."""
    rg = rnd(seed)
    for r_i in range(len(rows) - 1):
        (y0, a0, f0, b0, _), (y1, a1, f1, b1, sp) = rows[r_i], rows[r_i + 1]
        ph = .5 * (r_i % 2)
        up = oval(y0, a0, f0, b0, n, ph=ph)
        lo = oval(y1, a1, f1, b1, n, ph=ph)
        mid = (up + lo) / 2
        c = np.array([0, 0, 0])
        o = xf.unit(mid * [1, 0, 1])
        mid = mid + o * thick * .5 + [0, thick * .3, 0]
        z = (np.arange(n) % 2 == 0).astype(float)
        jr = rg.uniform(.65, 1.35, n)
        lo = lo + (o * [.35, 0, .35] + [0, -1, 0]) * (sp * z * jr)[:, None]
        mid = mid + o * ((z * .5 - .2) * thick)[:, None] + rg.uniform(-.005, .005, mid.shape)
        inn = lo * [.86, 1, .86] + [0, .012, 0]
        S.shell([up, mid, lo, inn], [lt(col, .08), col, dk(col, .35)], w)
