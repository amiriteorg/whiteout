"""Third generation, after the expedition sheet: few, large, calm planes that follow the form, small bevels wherever a hard edge would be, a slow gradient from
the top of a garment to its hem. No jitter: what is irregular is irregular in the outline, on purpose."""
import math
import bmesh
import numpy as np
from . import xf, cloth
from .sculpt import Sculpt, Cast, strap, stroke, oval, nw, wmix, dk, lt, mix, lin, rnd
from .parts import arm_w, leg_w, tuck, flip
from .cloth import warm, cool, PEWTER, OLDBRASS


WASH = (0, .6, -.5, .2, -.8, .9, -.2)
TONE = 0.0             # what is left of the old habit of tinting every plane: the light does that now


# ------------------------------------------------------------------ the finish of a piece
def bevel(m, width=.005, angle=38, light=.15, only=None):
    """Every convex edge sharper than `angle` gets one narrow plane that catches the light. Works on a whole piece; weights and paint come along."""
    names, V, F, key = [], [], [], {}
    ix = []
    for p, w in zip(m.v, m.w):
        k = tuple(np.round(p, 5))
        if k not in key:
            key[k] = len(V)
            V.append((p, w or {}))
        ix.append(key[k])
    for _, w in V:
        for b in w:
            if b not in names:
                names.append(b)
    bm = bmesh.new()
    dl, cl, sl = bm.verts.layers.deform.new(), bm.loops.layers.float_color.new("c"), bm.faces.layers.int.new("g")
    bv = []
    for p, w in V:
        v = bm.verts.new([float(x) for x in p])
        for b, x in w.items():
            v[dl][names.index(b)] = float(x)
        bv.append(v)
    for idx, cs, es, sg in m.f:
        q = []
        for i, c, e in zip(idx, cs, es):
            if not q or q[-1][0] != ix[i]:
                q.append((ix[i], c, e))
        if len(q) > 1 and q[0][0] == q[-1][0]:
            q.pop()
        if len({a for a, _, _ in q}) < 3:
            continue
        try:
            f = bm.faces.new([bv[a] for a, _, _ in q])
        except ValueError:
            continue
        f[sl] = sg
        for l, (_, c, e) in zip(f.loops, q):
            l[cl] = (float(c[0]), float(c[1]), float(c[2]), float(e))
    bm.normal_update()
    lim = math.radians(angle)
    ed = [e for e in bm.edges if e.is_manifold and e.is_convex and e.calc_face_angle(0) > lim and (only is None or only(np.array(e.verts[0].co), np.array(e.verts[1].co)))]
    new = set()
    if ed:
        r = bmesh.ops.bevel(bm, geom=ed, offset=width, offset_type="OFFSET", segments=1, profile=.5, affect="EDGES", clamp_overlap=True, loop_slide=True)
        new = set(r["faces"])
    o = Sculpt()
    o._sg = m._sg
    bm.verts.index_update()
    for v in bm.verts:
        w = {names[g]: x for g, x in v[dl].items() if x > 1e-4}
        o.add_v([list(v.co)], nw(*w.items()) if w else None)
    for f in bm.faces:
        if f.calc_area() < 1e-9:
            continue
        cs, es = [np.array(l[cl][:3]) for l in f.loops], [l[cl][3] for l in f.loops]
        if f in new:
            c = lt(np.mean(cs, 0), light)
            cs = [c] * len(cs)
        o.f.append((tuple(v.index for v in f.verts), cs, es, f[sl]))
    bm.free()
    return o


def grade(m, lo=.84, hi=1.08, y0=None, y1=None, axis=1, tint=(.97, 1.0, 1.05)):
    """The slow wash of a garment: lighter where it starts, deeper and a touch cooler at its hem."""
    y = np.array([v[axis] for v in m.v])
    y0, y1 = y.min() if y0 is None else y0, y.max() if y1 is None else y1
    t = np.clip((y - y0) / max(y1 - y0, 1e-6), 0, 1)
    k = (lo + (hi - lo) * t)[:, None] * (np.asarray(tint) * (1 - t)[:, None] + t[:, None])
    m.f = [(idx, [np.asarray(c) * k[i] for i, c in zip(idx, cs)], es, sg) if not es[0] > 0 else (idx, cs, es, sg) for idx, cs, es, sg in m.f]
    return m


def loft(m, prof, n, col, w, sign=1, cx=0.0, pw=2.4, cap0=False, cap1=False, tones=None, amt=TONE, mirror=1):
    """A garment as a stack of clean rings. prof: [(y, half width, half depth[, dz[, turn[, dx]]])], turn .5 puts a ring's corners over the planes of the
    last one: that is how a fold gets its large triangles. tones: per band, which planes are a wash lighter or deeper."""
    R = []
    for q in prof:
        y, a, b, dz, tn, dx = list(q) + [0, 0, 0][len(q) - 3:]
        r = oval(sign * y, a, b, b, n, cx=dx, cz=dz, ph=.5 + tn, pw=pw)
        r[:, 0] = r[:, 0] * mirror + cx
        R.append(r if mirror > 0 else r[::-1])
    tab = np.zeros((len(R), n)) if tones is None else np.array([[tones[(i * 5 + j * 3) % len(tones)] for j in range(n)] for i in range(len(R))])
    m.shell(R, lambda i, j: warm(col, amt * tab[i, j]) if tab[i, j] > 0 else cool(col, -amt * tab[i, j]), w, cap0, cap1)
    return R




def calm(m, cols, keep=.18):
    """Older parts tint each facet at random. Bring every facet back towards the colour of its panel; cols are the panels' colours."""
    C_ = np.array([np.asarray(c, float) for c in cols])
    ln = C_ / np.linalg.norm(C_, axis=1, keepdims=True)

    def f(c):
        c = np.asarray(c, float)
        u = c / max(np.linalg.norm(c), 1e-6)
        d = np.linalg.norm(ln - u, axis=1) * 2.0 + np.abs(np.log(np.linalg.norm(C_, axis=1) / max(np.linalg.norm(c), 1e-6))) * .5
        k = d.argmin()
        return C_[k] + (c - C_[k]) * keep if d[k] < .30 else c
    m.f = [(i, [f(c) for c in cs], es, sg) if not es[0] > 0 else (i, cs, es, sg) for i, cs, es, sg in m.f]
    return m


def arm_t(rig, soft=.050):
    """Sleeve weights with the twist bones: at the shoulder the cloth swings without turning, at the wrist it turns with the hand."""
    ua, fa = rig.d["uarm"], rig.d["farm"]

    def f(p):
        y = -p[1]
        a = float(xf.sm(.050, -.050, y)) * .55
        e = float(xf.sm(ua - soft, ua + soft, y))
        h = float(xf.sm(ua + fa - .016, ua + fa + .020, y))
        t = float(xf.sm(ua * .85, .02, y))
        q = float(xf.sm(ua + fa * .25, ua + fa * .95, y)) * .9
        return nw(("shoulder_l", a), ("upper_arm_twist_l", (1 - e) * (1 - a) * t), ("upper_arm_l", (1 - e) * (1 - a) * (1 - t)), ("lower_arm_l", e * (1 - h) * (1 - q)), ("lower_arm_twist_l", e * (1 - h) * q), ("hand_l", h))
    return f


# ------------------------------------------------------------------ garments
def torso(m, prof, col, w, n=10):
    """prof: [(y, half width, front, back)]"""
    R = []
    for y, a, f, b in prof:
        R.append(oval(y, a, f, b, n, ph=.5, pw=2.5))
    m.shell(R, lambda i, j: (warm if WASH[(i * 3 + j) % 7] > 0 else cool)(col, abs(WASH[(i * 3 + j) % 7]) * TONE), w, True, True)
    return R


def yoke(m, rig, col, secs, n=8, th=.012, inner=None):
    """The sloping shoulder of a coat: planes from the collar out to a set-in edge that stands a little over the sleeve.
    secs: [(x, top, bottom, front, back)] from the neck outwards."""
    sx = rig.J["upper_arm_l"][0]
    for s, k in ((1, "l"), (-1, "r")):
        w = lambda p, k=k: wmix({"chest": 1.0}, {"shoulder_" + k: .55, "upper_arm_" + k: .45}, .85 * float(xf.sm(.35 * sx, 1.12 * sx, abs(p[0]))))
        R = []
        a = (np.arange(n) + .5) * 2 * math.pi / n
        for x, t, b, f, bk in secs:
            c, q = np.cos(a), np.sin(a)
            y = np.sign(c) * np.abs(c) ** .80 * (t - b) / 2 + (t + b) / 2
            z = np.sign(q) * np.abs(q) ** .80 * np.where(q > 0, f, bk)
            R.append(np.stack([np.full(n, s * x), y, z - .006], 1))
        e = R[-1]
        c = e.mean(0)
        R += [c + (e - c) * (1 - th / .07) + [-s * .001, 0, 0], c + (e - c) * .80 + [-s * .030, 0, 0]]
        k_ = len(secs)
        dark = dk(col, .5) if inner is None else inner
        o = Sculpt()
        o.shell(R, lambda i, j: dark if i >= k_ else ((warm if WASH[(i * 2 + j) % 7] > 0 else cool)(col, abs(WASH[(i * 2 + j) % 7]) * TONE)), w)
        o._outward(0)
        m.add(o)


def cuff(m, w, y0, y1, r0, r1, col, th=.013, n=8, sign=-1, at=(0, 0), depth=1.06, mirror=1, bev=.006, tone=TONE):
    """A turned cuff: eight flat planes, real thickness, soft edges. y0 near the body, y1 the open end."""
    o = Sculpt()
    R = []
    for y, r in ((y0 + .010, r0 - th), (y0, r0 - th * .4), (y0, r0), (y1, r1), (y1, r1 - th), (y1 - (y1 - y0) * .5, r1 - th * 1.4)):
        q = oval(sign * y, r, r * depth, r * depth, n, ph=.5, pw=2.5)
        q[:, 0] = q[:, 0] * mirror + at[0]
        q[:, 2] += at[1]
        R.append(q if mirror > 0 else q[::-1])
    o.shell(R, lambda i, j: dk(col, .5) if i == 4 else ((warm if j % 2 else cool)(col, tone * (.5 + .5 * (j % 3)))), w)
    m.add(grade(bevel(o, bev, 50, .12), .90, 1.05))


def mitt(m, rig, s, col, cc=None, wrist=.036, flare=.043, long=.080, thumb=0.0, lean=0.0):
    """A big relaxed glove: a broad back in four planes, two finger masses on the finger bones, a thumb. Palm to -X, thumb +Z, in the straight-down arm frame."""
    y0 = -(rig.d["uarm"] + rig.d["farm"])
    cc = col if cc is None else cc
    n0 = len(m.v)
    w = lambda p: nw(("lower_arm_l", float(xf.sm(y0 + .010, y0 + .040, p[1]))), ("hand_l", 1 - float(xf.sm(y0 + .010, y0 + .040, p[1]))))
    o = Sculpt()
    R = [oval(y0 + y, a, b, b, 8, ph=.5, pw=2.5) for y, a, b in ((long, flare * .75, flare * .80), (long, flare, flare * 1.06), (long * .42, flare * .90, flare * .97), (.006, wrist * .86, wrist))]
    o.shell(R, [cc, lt(cc, .04), cc], arm_t(rig))
    m.add(bevel(o, .004, 60))
    ring = lambda y, x, hx, hz, z=0.0, n=6: oval(y0 + y * s, hx * s, hz * s, hz * s, n, cx=x * s, cz=z * s, ph=.5, pw=2.9)
    o = Sculpt()
    o.shell([ring(.016, 0, .0235, .0290), ring(-.026, .001, .0255, .0395), ring(-.064, -.004, .0225, .0410), ring(-.072, -.006, .0170, .0370)], lambda i, j: col, w, True, True)
    m.add(bevel(o, .0045 * s, 48))
    a, b, c = nw(("hand_l", .5), ("finger_l_1", .5)), nw(("finger_l_1", .5), ("finger_l_2", .5)), {"finger_l_2": 1.0}
    for z0, hz, k, t in ((.0190, .0205, 1.04, .05), (-.0205, .0190, .94, -.03)):
        o = Sculpt()
        o.shell([ring(-.060, -.003, .0185, hz, z0), ring(-.092 * (.5 + .5 * k), -.012, .0175, hz * .97, z0 * .97), ring(-.092 * (.5 + .5 * k), -.012, .0175, hz * .97, z0 * .97), ring(-.120 * k, -.026, .0150, hz * .90, z0 * .94), ring(-.134 * k, -.036, .0095, hz * .66, z0 * .92)],
                lambda i, j: col, [a, b, b, c, c], True, True)
        m.add(bevel(o, .004 * s, 48))
    o = Sculpt()
    o.shell([ring(-.004, -.002 - thumb * .4, .0170, .0155, .026, 5), ring(-.040, -.014 - thumb, .0165, .0160, .050, 5), ring(-.070, -.024 - thumb * 1.25, .0145, .0140, .057, 5), ring(-.090, -.031 - thumb * 1.2, .0090, .0090, .055, 5)], lambda i, j: col, w, True, True)
    m.add(bevel(o, .0035 * s, 50))
    if lean:          # relaxed, the hand hangs straighter than the arm
        for i in range(n0, len(m.v)):
            v = m.v[i]
            m.v[i] = np.array([v[0] - lean * max(0.0, y0 - v[1]), v[1], v[2]])


def trousers(S, rig, prof, col, pelvis, under, n=8, seam=None, planes=0):
    """Three stacked volumes: the thigh, the knee that has slid down, the end that is gathered into the boot."""
    w = leg_w(rig)
    hx = rig.d["hipx"]
    Q = Sculpt()
    for s in (1, -1):
        q = Sculpt()
        R = loft(q, prof[::-1], n, col, w, 1, s * hx, 2.3, False, True, None, TONE, s)
        for i, v in enumerate(q.v):          # the two legs do not cross the middle
            if v[0] * s < .004:
                q.v[i] = np.array([s * .004, v[1], v[2]])
        tuck(q, under)
        Q.add(q)
    yb, yt, rx, zf, zb = pelvis
    q = Sculpt()
    q.shell([oval(yt, rx * .92, zf * .92, zb * .92, 10, ph=.5), oval((yt + yb) * .5, rx, zf, zb, 10, ph=.5), oval(yb, rx * .55, zf * .45, zb * .5, 10, ph=.5)], col, {"hips": 1.0}, True, True)
    tuck(q, under)
    Q.add(q)
    if planes:
        from . import form
        form.planes(Q, planes, 3, 1.1, 1.0, .11)
    grade(Q, .80, 1.06)
    S.add(Q)


def boots(S, rig, top, r, col, wid, hi, sth=.034, sole=None, lace=None, rows=3, cuffcol=None, cuff_h=.080, cuff_r=.078, strap_y=None, metal=PEWTER, bev=.006, splay=0.0, cuff_d=1.05, cuff_th=.018, shaft_d=1.0, lace_w=.0115, lace_a=27):
    """Boots cut from blocks: a slab of a sole with a heel, a rounded toe box in a few planes, a straight shaft, flat laces in crosses."""
    d = rig.d
    h, zh, zb, zt, ty = d["ankle"], d["heel"], d["ball"], d["toe"], d["toe_y"]
    sole = dk(col, .52) if sole is None else sole
    lace = lin("#A08C70") if lace is None else lace
    fl = lambda z: 0.0 if z <= zb else ty * ((z - zb) / (zt - zb)) ** 1.4
    # the outline of the sole, heel to toe: x > 0 outside
    O = [(-.62, zh), (.62, zh), (.90, zh + .020), (.88, zh + .062), (.90, zb * .55), (1.12, zb), (1.10, zb + .45 * (zt - zb)), (.80, zt - .012), (.42, zt), (-.36, zt), (-.72, zt - .012), (-1.00, zb + .45 * (zt - zb)), (-1.02, zb), (-.88, zb * .55), (-.86, zh + .062), (-.88, zh + .020)]
    arch = {3: 0, 4: .012, 13: .012, 14: 0}
    q = Sculpt()
    lay = [np.array([[x * wid * .96, fl(z) + arch.get(i, 0), z] for i, (x, z) in enumerate(O)]), np.array([[x * wid * 1.05, fl(z) + sth, z * 1.02] for x, z in O])]
    b0 = q.shell(lay, sole, None, False, True)[0]
    q._outward(0)
    pr = [(0, 1), (15, 2), (14, 3), (13, 4), (12, 5), (11, 6), (10, 7), (9, 8)]
    for i, (e, f) in enumerate(zip(pr[:-1], pr[1:])):          # the tread: strips across the foot, every other one a shade lighter
        ix = [b0 + e[0], b0 + e[1], b0 + f[1], b0 + f[0]]
        n = np.cross(q.v[ix[1]] - q.v[ix[0]], q.v[ix[2]] - q.v[ix[0]])
        q.add_f(ix if n[1] < 0 else ix[::-1], lt(sole, .10) if i % 2 else sole)
    q = bevel(q, bev, 40, .20)
    K = Sculpt()          # welt
    K.shell([np.array([[x * wid * k, fl(z) + sth + y, z * (1 + (k - 1) * .4)] for x, z in O]) for k, y in ((1.00, -.001), (1.00, .007), (.92, .008))], mix(col, lin("#A08C70"), .30), None)
    q.add(K)
    # the upper: sections across the foot
    def sec(z, a, t, b):
        y = fl(z) + sth + .004
        H_ = hi * t - sth
        return [[a * wid, y, z], [a * wid * 1.02, y + H_ * .46, z], [b * wid, y + H_, z - .003], [-b * wid, y + H_, z - .003], [-a * wid * .98, y + H_ * .46, z], [-a * wid * .95, y, z]]
    U = Sculpt()
    rows_ = [sec(zh + .004, .60, 1.05, .40), sec(zh + .030, .88, 1.18, .62), sec(zb * .50, .88, 1.08, .52), sec(zb * .98, 1.02, .86, .54), sec(zb + .42 * (zt - zb), 1.02, .80, .62), sec(zt - .020, .82, .60, .50), sec(zt - .004, .50, .34, .30)]
    ids = [U.add_v(r_) for r_ in rows_]
    for i in range(len(ids) - 1):
        for j in range(5):
            c = lt(col, .09) if i >= 3 else col
            U.add_f([ids[i] + j, ids[i] + j + 1, ids[i + 1] + j + 1, ids[i + 1] + j], c)
        U.add_f([ids[i], ids[i + 1], ids[i + 1] + 5, ids[i] + 5], dk(col, .3))
    U.add_f([ids[0] + j for j in range(6)][::-1], col)
    U.add_f([ids[-1] + j for j in range(6)], lt(col, .05))
    U._outward(0)
    q.add(bevel(U, bev, 42, .13))
    if splay:          # the toes point out a little
        q.v = [np.array([v[0] + splay * float(xf.sm(-.02, zt, v[2])), v[1], v[2]]) for v in q.v]
    for i in range(len(q.v)):
        t = float(xf.sm(h * .95, h * 1.45, q.v[i][1])) * .5
        q.w[i] = nw(("foot_l", 1 - t), ("lower_leg_l", t))
    B = Sculpt()
    for s, k in ((1, "l"), (-1, "r")):
        o = Sculpt()
        o.merge(q, np.diag([float(s), 1, 1]), [s * d["hipx"], 0, 0])
        if s < 0:
            o.w = [{flip(b): v for b, v in w_.items()} for w_ in o.w]
        wl = leg_w(rig, side=k)
        sh = Sculpt()
        loft(sh, [(h * .52, r * .92, r * 1.10 * shaft_d, -.002), (h * 1.10, r * .93, r * 1.06 * shaft_d, -.004), (h + .052, r * .95, r * 1.05 * shaft_d, -.004), (h + .075, r * .98, r * 1.04 * shaft_d, -.005), (top, r * 1.08, r * 1.12 * shaft_d, -.004)], 10, col, wl, 1, s * d["hipx"], 2.5, False, True, None, TONE, s)
        o.add(sh)
        C = Cast(o, (s * d["hipx"], -.004))
        K = Sculpt()
        y0, y1 = h * 1.40, top - .030
        for a in (34, -34) if lace_w > .010 else ():
            strap(K, C, [(a * .95, y0), (a, (y0 + y1) / 2), (a, y1 + .012)], .012, .004, cool(col, .14), .0006)
        for i in range(rows):
            a, b = y0 + (y1 - y0) * (i + .06) / rows, y0 + (y1 - y0) * (i + (.90 if lace_w > .010 else .70)) / rows
            for g in (1, -1):
                strap(K, C, [(-lace_a * g, a), (0, (a + b) / 2), (lace_a * g, b)], lace_w, .0045, lace, .0025 + .0022 * (g > 0), edge=dk(lace, .15))
        if strap_y:
            strap(K, C, [(a, strap_y + .004 * math.sin(math.radians(a))) for a in range(0, 360, 45)], .022, .006, dk(col, .28), .004, edge=dk(col, .1), closed=True)
            cloth.buckle(K, C, s * 72, strap_y + .004 * math.sin(math.radians(s * 72)), .030, metal, None, .013)
        K.w = [wl(v) for v in K.v]
        o.add(K)
        grade(o, .86, 1.06)
        if cuffcol is not None:
            cuff(o, wl, top - cuff_h * .30, top + cuff_h * .70, cuff_r * .97, cuff_r * 1.03, cuffcol, cuff_th, 10, 1, (s * d["hipx"], -.003), cuff_d, s, .007)
        B.add(o)
    S.add(B)


def soft(S, build, width=.004, angle=50, light=.15, lo=None, hi=1.05, cols=None):
    """Whatever build(m) makes, with bevelled edges and, if lo is given, the garment's gradient. cols: quiet its facets down to these."""
    m = Sculpt()
    build(m)
    if cols:
        calm(m, cols)
    m = bevel(m, width, angle, light)
    if lo is not None:
        grade(m, lo, hi)
    S.add(m)
    return m


# ------------------------------------------------------------------ the coat below the belt, the hood, the pack
def coat_w(rig, gw, belt, share=.30):
    """Coat weights that also know the thigh under the cloth: in front and at the side it goes some of the way with it, so a knee does not come through."""
    hy = rig.J["upper_leg_l"][1]

    def f(p):
        w = gw(p)
        a = abs(math.degrees(math.atan2(p[0], p[2] + .001)))
        t = share * float(xf.sm(hy + .10, hy - .06, p[1])) * float(xf.sm(150, 80, a)) * float(xf.sm(4, 22, a))
        return wmix(w, {"upper_leg_" + ("l" if p[0] > 0 else "r"): 1.0}, t) if t > 0 else w
    return f


def tails(S, plan, col, trim, lining, gw, band=.030, th=.012, cut=(.60, .80), lo=.80, plain=(), front=0.0):
    """The skirt of a coat in its six cuts: each is two or three long planes from belt to hem, folded once along the middle, with a turned pale border."""
    from .wander import _at
    K = Sculpt()
    for n, t in plan.items():
        g = np.zeros((5, 5, 3))
        fold = np.array([-.001, .003, .012, .003, -.001]) + (.006 if t["odd"] else -.003)
        if n == "skirt_bl":          # the vent behind: one side goes under the other
            t = dict(t, a=np.append(t["a"][:4], 184.0))
            fold = fold - np.array([0, 0, 0, .002, .012])
        for j in range(5):
            L = t["belt"] - t["hem"][j]
            a = math.radians(t["a"][j])
            for i, f in enumerate((0, .30, .66, 1 - band / L, 1.0)):
                g[i, j] = _at(t, j, f) + np.array([math.sin(a), 0, math.cos(a)]) * fold[j] * min(1, f * 1.5 + .10)
        J1, J2 = _at(t, 2, cut[0])[1], _at(t, 2, cut[1])[1]

        def w(p, n=n, J1=J1, J2=J2):
            h = (J1 - J2) * .5
            k = float(xf.sm(J1 + .05, J1 - .05, p[1]))
            v = gw(p)
            if k > 0:
                u = float(xf.sm(J2 + h, J2 - h, p[1]))
                v = wmix(v, nw((n + "_1", 1 - u), (n + "_2", u)), k)
            return v
        k0 = K.mark()
        tr = col if n in plain else trim
        q = Sculpt()
        q.sheet(g if t["s"] > 0 else g[:, ::-1], lambda i, j: tr if i == 3 else col, th, inner=lining, w=w)
        K.add(grade(q, lo, 1.03))
        if front and n in ("skirt_fl", "skirt_fr"):          # the pale facing down the open front edge
            e, r = g[:, 0], g[:, 1] - g[:, 0]
            o = np.array([xf.unit([v[0], 0, v[2]]) for v in e]) * .007
            k = (front / np.linalg.norm(r, axis=1))[:, None]
            f_ = np.stack([e + o - r * .04, e + o + r * k], 1)
            q = Sculpt()
            q.sheet(f_ if t["s"] > 0 else f_[:, ::-1], trim, .008, inner=trim, w=w, edge=lt(trim, .10), ref=(0, e[:, 1].mean(), 0), top=True)
            K.add(grade(q, .88, 1.05))
    S.add(K)
    return K


def hood(S, rows, col, w, th=.016, lining=None, n=7):
    """A hood that lies on the back: rows from the rim at the neck over the ridge to the point between the shoulders, [(x at the side, y side, z side, y middle, z middle)]."""
    g = []
    for xs, ys, zs, ym, zm in rows:
        r = []
        for u in np.linspace(-1, 1, n):
            a = math.radians(90 * u)
            c = math.cos(a)
            r.append([math.sin(a) * xs, ys + (ym - ys) * c ** 1.5, zs + (zm - zs) * c])
        g.append(r)
    m = Sculpt()
    m.sheet(np.array(g), col, th, inner=dk(col, .35) if lining is None else lining, w=w, top=True, ref=(0, 1.0, 0), edge=lt(col, .10))
    m = bevel(m, .006, 60, .12)
    grade(m, .86, 1.06)
    S.add(m)


def knapsack(S, c, size, col, lid, clasp, w, leather, pockets=True, xs=.27, M=None, flap=.02, taper=0.0, plain=False):
    """A pack cut from one block: broad flat sides, a lid folded over it in two planes, two pale clasps. plain: the straps behind the clasps and the studs keep sharp edges."""
    W, H, D = size
    c = np.asarray(c, float)
    b = D * .22
    m = Sculpt()

    bk = lambda y: 1 - taper * max(0.0, y / H + flap) / (.5 + flap)          # taper: how much the back slopes in towards the top

    def ring(y, k, kz):
        x, z = W / 2 * k, D / 2 * kz
        q = D / 2 * (kz + 1) * bk(y) - D / 2 if taper else z
        return np.array([[x - b, y, z], [x, y, z - b], [x, y, -q + b], [x - b, y, -q], [-x + b, y, -q], [-x, y, -q + b], [-x, y, z - b], [-x + b, y, z]])
    m.shell([ring(-H / 2, .94, .88), ring(-H * .36, 1.02, 1.04), *([ring(-H * flap, 1.01, 1.02)] if taper else []), ring(H * .18, 1.0, 1.0), ring(H / 2, .95, .86)], col, None, True, True, capcol=dk(col, .15))
    q = Sculpt()
    yl = -H * flap
    X = (-.5, 0, .5)
    q.sheet(np.array([[[x * W * k, y, z] for x in X] for k, y, z in ((1.00, H * .48, D * .40), (1.05, H * .535, D * .22), (1.06, H * .53, D / 2 - D * .86 * bk(H * .5)), (1.07, H * .40, D / 2 - D * bk(H * .4) - .0055), (1.07, yl, -D * .5 - .0085))]), lid, .010, ref=(0, 0, 0), edge=lt(lid, .12), top=True)
    m.add(q)
    if pockets:
        for s in (1, -1):
            m.block((s * W * .565, -H * .17, 0), (W * .15, H * .50, D * .66), dk(col, .05), None, .0, (.88, .84))
            m.block((s * W * .572, H * .075, 0), (W * .18, H * .13, D * .72), lid, None, .0)
    t = Sculpt() if plain else m
    for s in (1, -1):
        x = s * W * xs
        m.block((x, yl - H * .05, -D * .5 - .0125), (.027, H * .30, .008), clasp)
        t.block((x, yl + H * .10, -D * .5 - .0095), (.013, H * .14, .005), leather)
        t.block((x, yl - H * .10, -D * .5 - .0190), (.012, .012, .006), dk(clasp, .45))
    m = bevel(m, .0055, 40, .14)
    if plain:
        m.add(t)
    grade(m, .84, 1.05)
    S.add(m, M, c, w)


def catch(S, p, root, col, w, r=.026, pad=None):
    """The steel plate a weapon snaps to: p is the middle of its outer face (the back socket), root the depth z it is bolted to. An eight-sided plate on a short block, a sunk ring."""
    p = np.asarray(p, float)
    a = (np.arange(8) + .5) * math.pi / 4
    ring = lambda k, z: np.stack([p[0] + np.cos(a) * r * k, p[1] + np.sin(a) * r * k, np.full(8, z)], 1)
    z = p[2]
    m = Sculpt()
    m.shell([ring(.70, root), ring(.62, z + .010)], pad if pad is not None else dk(col, .45), w)
    q = Sculpt()
    q.shell([ring(.60, z + .010), ring(1.0, z + .009), ring(1.0, z + .001), ring(.70, z), ring(.62, z + .003), ring(.34, z + .003), ring(.28, z)], lambda i, j: dk(col, .30) if i in (3, 4) else col, w, True, True)
    m.add(bevel(q, .0014, 50, .20))
    S.add(m)


def bedroll(S, c, r, hl, col, leather, w, xs=(-.42, .42), n=9, mid=.5):
    """A tight roll in nine long planes, the winding seen at its ends, two broad straps. mid: where its inner corners lie; under a strap they darken the whole plane."""
    c = np.asarray(c, float)
    a = (np.arange(n) + .3) * 2 * math.pi / n
    cr = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
    m = Sculpt()
    m.shell([cr * r * k + [x, 0, 0] for x, k in ((-hl, .97), (-hl * mid, 1.0), (hl * mid, 1.0), (hl, .97))], col, None, True, True, capcol=dk(col, .12))
    m = bevel(m, .007, 60, .10)
    for s in (1, -1):
        sp = [np.array([s * (hl + .002), math.cos(i * 1.05) * r * (.72 - .056 * i), math.sin(i * 1.05) * r * (.72 - .056 * i)]) for i in range(12)]
        for p, q in zip(sp[:-1], sp[1:]):
            u = np.cross([s, 0, 0], xf.unit(q - p)) * r * .055
            i0 = m.add_v([p - u, p + u, q + u, q - u])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            m.add_f(f if np.cross(2 * u, q - p)[0] * s > 0 else f[::-1], dk(col, .45), 0, .001)
    for x in xs:
        q = Sculpt()
        q.shell([cr * (r + g) + [x * hl + e, 0, 0] for e, g in ((-.013, -.004), (-.013, .006), (.013, .006), (.013, -.004))], leather)
        m.add(bevel(q, .003, 60, .14))
    grade(m, .84, 1.05)
    S.add(m, None, c, w)


def girdle(S, cast, y, h, col, metal, size=.062, phi=4, lift=.006, keeper=-24, w=None, high=None):
    """A broad belt with real edges, a big square buckle, a keeper."""
    m = Sculpt()
    strap(m, cast, [(a, y) for a in range(0, 360, 30)], h, .011, col, lift, edge=lt(col, .10), closed=True)
    m = bevel(m, .004, 60, .16)
    buckle(m, cast, phi, y, size, (h * 1.18 if high is None else high) / size, metal, lift + .014)
    p, n, ww = cast.ring(phi + keeper, y, lift + .014)
    a = math.radians(phi + keeper)
    k = Sculpt()
    k.block((0, 0, 0), (.022, h * 1.10, .010), lt(col, .05))
    m.add(bevel(k, .003, 40, .15), xf.ry(phi + keeper), p, ww)
    S.add(m)


def buckle(S, cast, phi, y, s, tall, col, lift, w=None):
    """Four bars with soft edges and a tongue."""
    p, n, ww = cast.ring(phi, y, 0)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1)
    W, H, t, th = s / 2, s * tall / 2, s * .17, .009
    o, i_ = [(W, H), (W, -H), (-W, -H), (-W, H)], [(W - t, H - t), (W - t, -H + t), (-W + t, -H + t), (-W + t, H - t)]
    m = Sculpt()
    R = [m.add_v([[x, yy, z] for x, yy in q]) for q, z in ((o, 0), (o, th), (i_, th), (i_, 0))]
    for A, B in zip(R, R[1:] + R[:1]):
        for j in range(4):
            k = (j + 1) % 4
            m.add_f([A + j, A + k, B + k, B + j], col)
    m._outward(0)
    m.block((t * .3, 0, th * .75), (s * .72, t * .75, .006), lt(col, .08))
    S.add(bevel(m, .0022, 40, .18), M, p + f * lift, w or ww)


def belt_bag(S, cast, phi, y, size, col, metal, w, tilt=0, lift=.004):
    """The satchel on the hip: a block with soft edges, a flap over its upper half, one tab."""
    p, n, ww = cast.ring(phi, y)
    a = math.radians(phi)
    f = np.array([math.sin(a), 0, math.cos(a)])
    M = np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f], 1) @ xf.rz(tilt)
    W, H, D = size
    m = Sculpt()
    m.block((0, 0, 0), (W, H, D), col, None, .0, (.93, .80))
    q = Sculpt()
    X = (-.5, 0, .5)
    q.sheet(np.array([[[x * W * k, yy - (0 if x else e), z] for x in X] for k, yy, z, e in ((.96, H * .46, -D * .34, 0), (1.0, H * .55, 0, 0), (1.03, H * .47, D * .46, 0), (1.07, -H * .02, D * .60, H * .035))]), lt(col, .05), .009, ref=(0, 0, 0), edge=lt(col, .12), top=True)
    m.add(q)
    m.block((0, -H * .02, D * .60 + .012), (W * .15, H * .30, .010), lt(col, .16))
    m.block((0, -H * .09, D * .60 + .018), (W * .07, W * .07, .006), metal)
    m = bevel(m, .005, 40, .16)
    grade(m, .84, 1.06)
    S.add(m, M, p + f * (D * .5 + lift), w or ww)


def ribbon(S, c, wid, col, mark, out, seed=3, rows=12, deep=.020, torn=.060, th=.009, tone=(.80, 1.08), motif=True):
    """One end of a scarf as cloth: gathered where it leaves the neck, three soft folds running down it that wander and open, a slow turn, and an end that has
    torn into three blunt tongues. out: the way it faces at each joint."""
    from .wander import chain_of, along, surf, embroider
    J, names = chain_of(c)
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(J[:-1], J[1:])])])
    tt = np.linspace(0, 1, rows)
    P_ = np.stack([xf.pchip(list(L / L[-1]), [p[k] for p in J], tt) for k in range(3)], -1)
    O_ = np.stack([np.interp(tt, L / L[-1], np.asarray(out, float)[:, k]) for k in range(3)], -1)
    W = np.interp(tt, np.linspace(0, 1, len(wid)), wid)
    U = np.array([-.5, -.34, -.17, .02, .19, .35, .5])
    end = np.array([.30, .05, -1.0, .45, .10, -.80, -.10]) * torn
    g = np.zeros((rows, 7, 3))
    for i in range(rows):
        t = xf.unit(P_[min(i + 1, rows - 1)] - P_[max(i - 1, 0)])
        n = xf.unit(O_[i] - t * (O_[i] @ t))
        s = np.cross(t, n)
        d = deep * (1.0 - .75 * tt[i]) * min(1, W[i] / .09)
        for j, u in enumerate(U):
            z = d * math.cos(u * 9.5 + .9 * math.sin(tt[i] * 4.2 + seed)) + deep * .45 * math.sin(tt[i] * 8 + u * 2.4 + seed)
            g[i, j] = P_[i] + s * W[i] * u + n * z + t * end[j] * float(xf.sm(.86, 1.0, tt[i]))
    wf = along(J, names)
    m = Sculpt()
    m.sheet(g, col, th, inner=dk(col, .22), ref=P_.mean(0) - O_[rows // 2] * .6, w=wf, top=True, edge=lt(col, .12))
    if motif:
        v = .86
        f = surf(g)
        Q = [[(.03, v + .02), (.97, v + .02)], [(.03, v - .020), (.26, v - .075), (.5, v - .140), (.74, v - .075), (.97, v - .020)], [(.5, v - .275), (.70, v - .225), (.5, v - .172), (.30, v - .225), (.5, v - .275)], [(.03, v - .310), (.97, v - .310)]]
        embroider(m, f, Q, .0125, mark, wf, .0055, both=th, out=(P_ - O_ * .6)[int(.7 * rows)], grid=(rows, 7))
    y = [p[1] for p in m.v]
    S.add(grade(m, tone[0], tone[1]))
    return g


def wrap(S, turns, col, w, n=8, z=-.004, bev=.006):
    """A scarf wound round the neck. turns: [(y low, y high, r low, r high, droop in front, turn)], each a thick band of large triangles, the lower ones first."""
    for yl, yh, rl, rh, dr, ph in turns:
        R = []
        for y, r, p in ((yh - .020, rh - .026, 0), (yh, rh - .012, 0), (yh - .003, rh, 0), (yl + (yh - yl) * .40, rl * .66 + rh * .34 + .008, .22), (yl, rl, 0), (yl + .002, rl - .016, 0), (yl + .022, rl - .034, 0)):
            q = oval(0, r, r * 1.04, r * .98, n, cz=z, ph=ph + p, pw=2.1)
            c = q[:, 2] / max(r, 1e-6)
            f = np.clip((y - yl) / max(yh - yl, 1e-6), 0, 1)
            q[:, 1] = y - dr * np.clip(c, 0, 1) ** 2 * (1 - .55 * f) + .014 * np.clip(-c, 0, 1) + (.10 if ph else -.13) * q[:, 0] * (1 - .6 * f)
            R.append(q)
        o = Sculpt()
        o.shell(R, lambda i, j: dk(col, .35) if i == 0 else col, w)
        S.add(grade(bevel(o, bev, 62, .10), .80, 1.07))


def hang(S, cast, x, ys, wid, col, lift=.010, th=.013, slit=.055, lean=0.0, z0=None):
    """The end of the scarf that lies on the chest: four planes folded once, cut straight, with a slit. Its top end starts at z0 if given."""
    g = []
    for i, (y, a) in enumerate(zip(ys, wid)):
        r = []
        for j, u in enumerate((-.5, -.12, .08, .5)):
            px = x + lean * i / (len(ys) - 1) + u * a
            pz = cast.front(px, y)[0][2] + lift + (.008 if j == 1 else .003 if j == 2 else 0)
            if i == 0 and z0 is not None:
                pz = z0
            r.append([px, y - (.012 * j / 3 if i == len(ys) - 1 else 0), pz])
        g.append(r)
    g = np.array(g)
    o = Sculpt()
    ww = lambda p: cast.ring(math.degrees(math.atan2(p[0], p[2])), min(p[1], ys[1]))[2]
    o.sheet(g, col, th, inner=dk(col, .25), ref=(0, 1.0, 0), w=ww, top=True, edge=lt(col, .10))
    for a, b in ((0, 1), (2, 3)):          # two tongues below the slit
        o.sheet(np.array([[g[-1, a], g[-1, b]], [g[-1, a] - [0, slit, -.002], g[-1, b] - [0, slit * (.86 if a else 1.05), -.002]]]), col, th, inner=dk(col, .25), ref=(0, 1.0, 0), w=ww, edge=lt(col, .10))
    S.add(grade(bevel(o, .003, 60, .10), .86, 1.06))


def roll(S, a, b, r, w, col, n=8):
    """A map, rolled: a tube one can look into, its last turn standing off a little. Six sides or fewer keep their edges sharp."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = xf.unit(b - a)
    u = xf.unit(np.cross(d, [0, 0, 1.0]))
    v = np.cross(d, u)
    t = (np.arange(n) + .5) * 2 * math.pi / n
    c = np.stack([np.cos(t)] * 3, 1) * u + np.stack([np.sin(t)] * 3, 1) * v
    m = Sculpt()
    m.shell([a + c * r * .96, a + (b - a) * .5 + c * r * 1.0, b + c * r * 1.06, b + c * r * .80, b - d * r * 1.6 + c * r * .74], lambda i, j: dk(col, .42) if i == 3 else (dk(col, .20) if i == 2 else dk(col, .13) if j % n in (1, 2, 5) else col), w, True, True, capcol=dk(col, .62))
    m._outward(0) if False else None
    S.add(grade(bevel(m, .003, 60, .08) if n > 6 else m, .88, 1.05, axis=1))
