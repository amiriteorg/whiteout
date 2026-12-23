"""Foxes, the wolf spirit and the lynx: one anatomy measured in shoulder heights, different weight, coat, head and temper."""
from .kit import *
from .kit import _face
from .clay import Clay

DARK = lin("#23242E")


def geometry(H, wide=1.0, head=(1.24, .66), paw=.105, tail=None, long=1.0, toe_h=.075):
    q = lambda z, y: (z * H * long, y * H)
    p = lambda y, z: (0, y * H, z * H * long)
    t = tail or ((.92, -.72), (.84, -.92), (.72, -1.10))
    return dict(hips=p(.88, -.48), spine=p(.92, -.08), chest=p(.90, .28), neck=p(1.0, .46), head=p(*head), jaw=p(head[0] - .05, head[1] + .06), ear=(.07 * H, (head[0] + .1) * H, (head[1] * long - .01) * H), tail=tuple(p(*x) for x in t),
                front=[q(.38, .80), q(.25, .53), q(.335, .26), q(.335, toe_h)], front_x=.125 * H * wide, front_toe=paw * H, hind=[q(-.48, .83), q(-.31, .54), q(-.63, .29), q(-.565, toe_h)], hind_x=.125 * H * wide, hind_toe=paw * H)


def body(sk, H, wide=1.0, leg=1.0, deep=1.0, soft=.02, long=1.0):
    Z = np.array([1, 1, long])
    J = sk.J
    c = Clay(soft * H * 1.6)
    hip, sp, ch, nk = {"hips": 1.0}, {"spine": 1.0}, {"chest": 1.0}, {"neck": 1.0}
    e = lambda p, r, w, k, M=None, **o: c.egg(np.array(p) * Z * H, np.array(r) * H * [wide, 1, (1 + long) / 2], w, k * H, M, **o)
    l = lambda a, b, ra, rb, w, k, **o: c.limb(np.array(a) * Z * H, np.array(b) * Z * H, np.array(ra) * H * [wide, 1], np.array(rb) * H * [wide, 1], w, k * H, **o)
    e((0, .81, .20), (.175, .225 * deep, .33), {"chest": .75, "spine": .25}, .05)
    e((0, .84, -.16), (.135, .165, .32), sp, .08)
    e((0, .84, -.47), (.135, .17, .23), hip, .07)
    l((0, .93, -.55), (0, .95, -.05), (.085, .075), (.075, .065), (hip, sp), .08)
    l((0, .95, -.05), (0, .97, .30), (.075, .065), (.085, .085), (sp, ch), .07)
    e((0, .82, .42), (.135, .20 * deep, .15), ch, .06)
    hd = J["head"] / H / Z
    l((0, .90, .34), hd - [0, .02, .05], (.165, .19), (.125, .135), (ch, nk), .07)
    e((.112, .82, .33), (.070, .215, .14), {"chest": .7, "front_upper_l": .3}, .035, xf.rx(-16), both=True)
    e((.100, .72, -.45), (.085, .235, .185), {"hips": .45, "hind_upper_l": .55}, .04, xf.rx(-22), both=True)
    f, h = ([J["%s_%s_l" % (a, s)] / H / Z for s in SEG] for a in ("front", "hind"))
    b = lambda n: {n + "_l": 1.0}
    g = lambda *r: tuple(x * leg for x in r)
    l(f[0], f[1], g(.070, .10), g(.050, .068), b("front_upper"), .03, both=True)
    l(f[1], f[2], g(.050, .068), g(.036, .042), b("front_lower"), .025, both=True)
    l(f[2], f[3] + [0, .0, 0], g(.038, .043), g(.036, .040), b("front_cannon"), .02, both=True)
    l(h[0] + [0, -.06, .03], h[1], g(.080, .15), g(.054, .080), b("hind_upper"), .035, both=True)
    l(h[1], h[2], g(.054, .082), g(.032, .042), b("hind_lower"), .025, both=True)
    l(h[2] + [0, .025, -.015], h[3], g(.034, .046), g(.036, .041), b("hind_cannon"), .018, both=True)
    return c


def paws(S, sk, H, size, col, toe=None, toes=3, claw=None):
    """Flat soles, separate toes. The front of the paw is where the foot rolls off."""
    for e, k, s in LEGS:
        j = sk.J["%s_foot_%s" % (e, k)]
        w = {"%s_foot_%s" % (e, k): 1.0}
        h, r, z1 = j[1], size * H, sk.g[e + "_toe"]
        m = Sculpt()
        ring = lambda y, a, zb, zf: np.array([[j[0] - a, y, j[2] + zb], [j[0] + a, y, j[2] + zb], [j[0] + a * 1.12, y, j[2] + zf], [j[0] - a * 1.12, y, j[2] + zf]])
        m.shell([ring(0, r * .72, -r * .75, z1 * .62), ring(h * .75, r * .74, -r * .80, z1 * .50), ring(h * 1.35, r * .55, -r * .55, r * .35)], col, w, True, True)
        S.add(m)
        for i in range(toes):
            x = j[0] + (i - (toes - 1) / 2) * r * 1.62 / toes
            a = r * .86 / toes
            zf = z1 - (.10 * z1 if toes > 2 and i in (0, toes - 1) else 0)
            m = Sculpt()
            m.shell([np.array([[x - a, 0, j[2] + z1 * .45], [x + a, 0, j[2] + z1 * .45], [x + a * .9, 0, j[2] + zf], [x - a * .9, 0, j[2] + zf]]),
                     np.array([[x - a, h * .74, j[2] + z1 * .40], [x + a, h * .74, j[2] + z1 * .40], [x + a * .7, h * .50, j[2] + zf * .93], [x - a * .7, h * .50, j[2] + zf * .93]])], toe if toe is not None else col, w, False, True)
            S.add(m)


def coat(S, c, a0, a1, rows, rg, col, W=None, side=1.0, crest=1.0, curl=.10, droop=.75, ridge=.17, em=None, back=True, drop=None):
    """Rings of locks from a0 (under the head) to a1 (withers). rows: (along, count, length, width)."""
    a0, a1 = np.array(a0, float), np.array(a1, float)
    ax = xf.unit(a1 - a0)
    fr = xf.unit(np.array([0, 0, 1.0]) - ax * ax[2])
    L0 = np.linalg.norm(a1 - a0)
    for r, (u, m, L, wd) in enumerate(rows):
        for i in range(m):
            a = (i + (.5 if r % 2 else 0)) / m * 2 * math.pi
            th, sd = math.cos(a), math.sin(a)
            off = fr * th + np.array([1.0, 0, 0]) * sd
            p, n = c.cast(a0 + ax * L0 * u + off * L0 * 1.6, -off)
            if drop is not None and drop(p, th):
                continue
            t, k = max(0.0, th), max(0.0, -th)
            d = ax * (1 - .1 * t) + np.array([0, -droop - .1 * t, -.10 * k]) + off * .16
            if k > .5:
                d = ax + np.array([0, .16 * crest, -.35])
            cc = col(p, th, u, rg)
            e = 0.0 if em is None else em(p, th, u, rg)
            leaf(S, p, d, L * (1 + .22 * t - (.14 if crest > 0 else .38) * k) * (1 + rg.uniform(-.13, .13)), wd * (1 + rg.uniform(-.1, .12)), n + rg.uniform(-.1, .1, 3), cc, (W or (lambda q: c.weights(q[None])[0]))(p), ridge, col2=dk(cc, .10 + .10 * rg.rand()), curl=curl, wide=.46, sink=.04 * L, em=e, back=back)


def canine(S, J, u, col, pale, dark, iris, inner, rg, tris=150, muzzle=1.0, ears=(.62, .40), glow=.9, cheeks=True, jaw_em=0.0, em=0.0, nose=DARK, slim=1.0, pupil=DARK, tip=None, snout=1.0):
    """Head in units u about the head joint: broad skull, straight muzzle, cheek ruff, slanted eyes."""
    H = Clean()
    w = {"head": 1.0}
    c = Clay(.03)
    M = muzzle
    c.egg((0, .05, .0), (.47 * slim, .43, .48), w, .08)
    c.egg((.25 * slim, -.12, .08), (.24, .25, .34), w, .10, both=True)
    c.limb((0, .02, .28), (0, -.13, .40 + .58 * M), (.23 * slim * snout ** .5, .20 * snout ** .5), (.098 * snout, .092 * snout), w, .12)
    c.egg((.17 * slim, .17, .33), (.13, .07, .18), w, .06, xf.ry(16), both=True)
    c.egg((.27 * slim, .055, .44), (.10, .08, .13), w, .04, xf.ry(30), both=True, cut=True)

    def paint(p, n):
        if n[1] > .45 and p[2] < .5:
            return (mix(col, dark, .35), em)
        if p[1] < -.10 or p[2] > .62 and n[1] < .3:
            return (pale, em)
        return (mix(col, pale, .35), em)
    skin(H, c, tris, .035, paint)
    j = Clay(.03)
    j.limb((0, -.23, .25), (0, -.245, .30 + .50 * M), (.15, .09), (.060 * snout, .042 * snout), {"jaw": 1.0}, .03)
    skin(H, j, 26, .035, lambda p, n: (pale, em))
    H.block((0, -.075, .40 + .655 * M), (.15, .11, .10), nose, xf.rx(10), .02, w=w)
    n = xf.unit(np.array([.60, .16, .78]))
    p, _ = c.cast(np.array([.262 * slim, .060, .42]) + n * .8, -n)
    eye(H, p + n * .03, n, .135, w, iris, dark if em else DARK, glow, 20, pupil=pupil)
    if cheeks:
        for s in (1, -1):
            for y, z, l, a in ((.02, -.10, .46, -.30), (-.16, .02, .50, -.62), (-.30, .12, .42, -.95)):
                leaf(H, (s * .40 * slim, y, z), (s * .62, a, -.62), l, .30, (s, .1, .35), mix(col, pale, .75), w, .2, em=em, curl=.05)
    H2 = Sculpt()
    H2.add(H, np.eye(3) * u, J["head"])
    S.add(H2)
    for k, s in (("l", 1), ("r", -1)):
        ear(S, J["ear_" + k], (s * .26, 1, -.10), ears[0] * u, ears[1] * u, (s * .42, .1, 1), mix(col, dark, .3) if tip is None else tip, inner, {"ear_" + k: 1.0})


def ribbon(S, pts, wid, normals, cols, em, names, w0, rows=2, ridge=.05):
    """Flat silky band. names: chain bones; pts are spread evenly along them. w0: weights of the root."""
    n = len(pts)
    ws = []
    for i in range(n):
        t = i / (n - 1) * len(names)
        k = min(int(t), len(names) - 1)
        f = t - k
        a = {names[k]: 1.0}
        if f > .5 and k + 1 < len(names):
            a = wmix(a, {names[k + 1]: 1.0}, f - .5)
        elif f < .5:
            a = wmix(a, w0 if k == 0 else {names[k - 1]: 1.0}, .5 - f)
        ws.append(a)
    return blade(S, pts, wid, normals, cols, ws, ridge, em=em, cols2=[lt(c, .12) for c in cols], under=cols)


# ------------------------------------------------------------------ motion shared by all of them; lengths in shoulder heights. foot: how the paws roll off, as in gait()
def moves(sk, H, walk, run, Nw=16, Nr=24, neck=0.0, head=0.0, tail=0.0, flex=24, duty=(.52, .52), loose=None, gallop=(.12, .13), want=(), walkname="walk", bob=.02, sink=(.05, .11), stealth=0.0, wphase=(.25, .75, 0, .5), lift=(.12, .10), foot=None):
    u = H
    C = {}
    st = {"neck.pitch": neck, "head.pitch": head, "tail_1.pitch": tail, "front_l.z": .035 * u, "front_r.z": -.03 * u, "hind_l.z": -.05 * u, "hind_r.z": .05 * u, "hips.y": -.02 * u}
    lo = loose or (lambda p, C_, a: {})
    frames = lambda T, lp=True: (np.minimum(np.arange(int(math.ceil(T * FPS - 1e-6)) + 1) / FPS, T))

    def key(T, keys, base, loop=False, a=1.0):
        """keyed() with the loose parts drifting along."""
        t = frames(T)
        p = t / T
        extra = lo(p, lambda ph, h=1: np.cos(2 * np.pi * h * (p - ph)), a)
        if not loop:        # starts and ends where the loops do
            e = np.sin(np.pi * p) ** .5
            extra = {k: v * e + v[0] * (1 - e) for k, v in extra.items()}
        old = sk.solve
        try:
            sk.solve = lambda P, t_, l: old(dict(P, **{k: P.get(k, 0) + v for k, v in extra.items()}), t_, l)
            return keyed(sk, T, keys, base, loop)
        finally:
            del sk.solve
    C["idle"] = key(4.8, [(0, {"chest.pitch": 0, "neck.pitch": neck, "head.pitch": head, "head.yaw": 0, "neck.yaw": 0, "ear_l.yaw": 0, "ear_r.yaw": 0, "hips.y": -.02 * u, "hips.x": 0}), (.9, {"chest.pitch": -1.5, "neck.pitch": neck - 2.5, "head.yaw": 7, "ear_l.yaw": 0}), (1.1, {"ear_l.yaw": 26}), (1.4, {"ear_l.yaw": 0, "hips.y": -.012 * u}),
                         (2.2, {"chest.pitch": .8, "neck.pitch": neck + 2, "head.yaw": 9, "neck.yaw": 4, "hips.x": .012 * u, "hips.y": -.03 * u}), (2.5, {"head.roll": 0, "ear_r.yaw": 0}), (2.8, {"head.roll": 6, "ear_r.yaw": 24}), (3.2, {"head.roll": 0, "ear_r.yaw": 0, "head.yaw": -8, "neck.yaw": -5}), (3.7, {"chest.pitch": -1.4, "neck.pitch": neck - 2}), (4.8, {})], st, True)
    C["look"] = key(2.2, [(0, {"neck.pitch": neck, "head.pitch": head, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "ears.yaw": 0, "head.roll": 0}), (.16, {"neck.pitch": neck - 12, "head.pitch": head + 6, "ears.yaw": -14}), (.50, {"neck.yaw": 34, "head.yaw": 30, "chest.yaw": 6}), (1.0, {"neck.yaw": 34, "head.yaw": 32, "head.roll": 0}), (1.22, {"head.roll": 14}), (1.6, {"head.roll": 12, "neck.yaw": 32, "head.yaw": 30, "neck.pitch": neck - 10}),
                         (2.2, {"neck.pitch": neck, "head.pitch": head, "neck.yaw": 0, "head.yaw": 0, "chest.yaw": 0, "ears.yaw": 0, "head.roll": 0})], st)
    cw = {"front": ([0, .5, 1], [-18, 4, 34], [0, .4, .8, 1], [34, 74, 4, -18]), "hind": ([0, .5, 1], [-20, 4, 36], [0, .35, .75, 1], [36, 50, -4, -20])}

    def wb(p, C_):
        k = 1 - .6 * stealth
        o = {"hips.y": bob * u * C_(.12, 2), "hips.x": .012 * u * C_(.32), "hips.yaw": 4 * C_(.10), "hips.roll": 2.5 * C_(.30), "spine.yaw": -3.6 * C_(.12), "chest.yaw": -2.4 * C_(.15), "chest.roll": -3.5 * C_(.35), "hips.pitch": .8 * k * C_(.2, 2), "chest.pitch": -1.2 * k * C_(.22, 2), "neck.pitch": 4 * k * C_(.30, 2), "head.pitch": -3 * k * C_(.36, 2), "neck.yaw": 2.4 * C_(.2), "head.yaw": -1.5 * C_(.24),
             "tail_1.yaw": 6 * C_(.25), "tail_2.yaw": 7 * C_(.37), "tail_3.yaw": 7 * C_(.48)}
        if stealth:      # shoulders roll under the skin, belly near the snow, eyes level
            o.update({"chest.roll": -6 * C_(.32), "hips.roll": 4.5 * C_(.28), "chest.yaw": -4.5 * C_(.13), "chest.y": 0 * p})
        for a, v in lo(p, C_, 1.0).items():
            o[a] = o.get(a, 0) + v
        return o
    b = {"neck.pitch": neck, "head.pitch": head, "tail_1.pitch": tail, "hips.y": -sink[0] * u}
    if stealth:
        b.update({"neck.pitch": neck + 30, "head.pitch": head - 24, "chest.pitch": 3, "hips.y": -(sink[0] + .16 * stealth) * u, "ears.pitch": -10})
    C[walkname] = gait(sk, walk, Nw, duty, wphase, (lift[0] * u, lift[1] * u), wb, (.02 * u, -.01 * u), base=b, cannon=cw, foot=foot)
    cr = {"front": ([0, .5, 1], [-34, 4, 50], [0, .32, .72, 1], [50, 116, 34, -34]), "hind": ([0, .5, 1], [-44, 0, 54], [0, .3, .7, 1], [54, 76, -6, -44])}

    def rb(p, C_):
        o = {"hips.y": .085 * u * C_(.38) + .025 * u * C_(.1, 2), "hips.z": .035 * u * C_(.62), "hips.pitch": -flex * .5 * C_(.03) + 2 * C_(.3), "spine.pitch": flex * .55 * C_(.03), "chest.pitch": flex * .46 * C_(.05) - 5 * C_(.29), "neck.pitch": -flex * .42 * C_(.12), "head.pitch": flex * .34 * C_(.18), "hips.roll": 2 * C_(.1), "chest.roll": -2 * C_(.6),
             "tail_1.pitch": 12 * C_(.22), "tail_2.pitch": 12 * C_(.36), "tail_3.pitch": 10 * C_(.5), "ears.pitch": -6 * C_(.3)}
        for a, v in lo(p, C_, 1.5).items():
            o[a] = o.get(a, 0) + v
        return o
    C["run"] = gait(sk, run, Nr, gallop, (.50, .62, 0, .11), (.27 * u, .25 * u), rb, (.10 * u, .07 * u), base={"hips.y": -sink[1] * u, "neck.pitch": neck + 18, "head.pitch": head - 14, "tail_1.pitch": 22, "tail_2.pitch": 6, "ears.pitch": -20}, cannon=cr, foot=foot, fps=60)
    crouch = {"hips.y": -.20 * u, "hips.pitch": -5, "chest.pitch": 3, "neck.pitch": neck + 14, "hB.cannon": -20, "ears.pitch": -12}
    J = [(0, {"hips.y": -.05 * u}), (.16, crouch), (.30, {"hips.y": .14 * u, "hips.pitch": -30, "chest.pitch": 4, "fB.y": .46 * u, "fB.z": .24 * u, "fB.cannon": 92, "fB.foot": 60, "hB.y": 0, "hB.z": -.16 * u, "hB.foot": 42, "hB.cannon": 40, "neck.pitch": neck}),
         (.48, {"hips.y": .46 * u, "hips.pitch": -2, "spine.pitch": -4, "hB.y": .48 * u, "hB.z": -.42 * u, "hB.cannon": 66, "hB.foot": 70, "fB.y": .50 * u, "fB.z": .34 * u, "fB.cannon": 44, "tail_1.pitch": tail + 26}), (.64, {"hips.y": .16 * u, "hips.pitch": 19, "spine.pitch": 0, "fB.y": 0, "fB.z": .22 * u, "fB.cannon": -20, "fB.foot": 0, "hB.y": .40 * u, "hB.z": -.02 * u, "neck.pitch": neck - 14}),
         (.73, {"hips.y": -.15 * u, "hips.pitch": 6, "fB.z": .05 * u, "fB.cannon": 0, "hB.y": 0, "hB.z": .12 * u, "hB.cannon": -24, "hB.foot": 0}), (.85, {"hips.y": -.05 * u, "hips.pitch": 0, "chest.pitch": 0, "neck.pitch": neck, "tail_1.pitch": tail, "ears.pitch": 0, "aB.z": 0, "aB.cannon": 0})]
    if "jump" in want:
        C["jump"] = key(.85, J, {"neck.pitch": neck, "head.pitch": head, "tail_1.pitch": tail})
    return C, st, key


def feline(S, J, u, col, pale, dark, spot, iris, inner, ears=(.80, .46), tris=190, glow=.9):
    """Broad short face about the head joint: wide cheekbones, blunt muzzle, side whiskers hanging like a beard."""
    H = Clean()
    w = {"head": 1.0}
    c = Clay(.03)
    c.egg((0, .08, .0), (.50, .43, .46), w, .08)
    c.egg((.27, -.06, .14), (.24, .24, .28), w, .10, both=True)
    c.limb((0, .10, .25), (0, -.06, .66), (.20, .17), (.13, .10), w, .10)
    c.egg((.095, -.13, .60), (.135, .115, .15), w, .05, both=True)
    c.egg((.18, .22, .33), (.15, .07, .18), w, .06, xf.ry(16), both=True)
    c.egg((.27, .085, .47), (.105, .085, .12), w, .04, xf.ry(26), both=True, cut=True)

    def paint(p, n):
        if p[2] > .50 and p[1] < .02 or p[1] < -.16:
            return pale
        if n[1] > .5 and abs(p[0]) < .16:
            return mix(col, dark, .6)
        return mix(col, lt(col, .3), .25 if p[1] > .1 else .6)
    skin(H, c, tris, .035, paint)
    j = Clay(.03)
    j.limb((0, -.25, .22), (0, -.27, .60), (.17, .08), (.09, .055), {"jaw": 1.0}, .03)
    skin(H, j, 28, .035, lambda p, n: pale)
    H.block((0, -.035, .755), (.13, .08, .07), lin("#8A6A78"), xf.rx(18), .015, w=w)
    n = xf.unit(np.array([.46, .10, .88]))
    p, _ = c.cast(np.array([.235, .070, .42]) + n * .8, -n)
    eye(H, p + n * .03, n, .125, w, iris, DARK, glow, 16, pupil=DARK, high=.62)
    for s in (1, -1):
        q = lambda *a: np.array(a, float) * [s, 1, 1]
        for y, z, dx, dy, l, wd, cc in ((.10, -.02, .75, -.35, .50, .34, col), (-.08, .08, .72, -.70, .66, .36, mix(pale, col, .25)), (-.22, .20, .46, -1.0, .72, .34, pale), (-.30, .32, .18, -1.0, .52, .28, pale)):
            leaf(H, q(.40 if y > -.2 else .28, y, z), q(dx, dy, -.35), l, wd, q(1, .1, .5), cc, w, .2, curl=.04, tip=dark if y > -.2 else None)
        for x, y, z, l in ((.10, .40, .30, .30), (.20, .36, .22, .26)):              # stripes over the brow
            p, nn = c.cast(q(x, y + .5, z), (0, -1, 0))
            leaf(H, p, q(.25, .1, -1), l, .085, nn, spot, w, .05, sink=-.012, back=False)
        p, nn = c.cast(q(.8, .02, .22), q(-1, 0, 0))
        leaf(H, p, q(.1, -.35, -1), .34, .09, nn, spot, w, .05, sink=-.012, back=False)
    H2 = Sculpt()
    H2.add(H, np.eye(3) * u, J["head"])
    S.add(H2)
    for k, s in (("l", 1), ("r", -1)):
        ear(S, J["ear_" + k], (s * .30, 1, -.16), ears[0] * u, ears[1] * u, (s * .40, .1, 1), mix(col, dark, .4), inner, {"ear_" + k: 1.0})


def spots(S, c, pts, size, col, rg, d=(0, -.3, -1)):
    """Dark facets laid on the coat."""
    P_, N = c.onto(np.array(pts, float))
    W = c.weights(P_)
    for p, n, w in zip(P_, N, W):
        t = xf.unit(np.array(d, float) + rg.uniform(-.4, .4, 3))
        t = xf.unit(t - n * (t @ n))
        s = np.cross(n, t)
        l, b = size * rg.uniform(.7, 1.25), size * rg.uniform(.35, .55)
        q, m = c.onto(np.array([p + t * l, p + s * b + t * l * .1, p - t * l * .8, p - s * b - t * l * .15]))
        q = q + m * size * .10
        i = S.add_v(q, w)
        _face(S, i, list(q), [((0, 1, 2, 3), col)], n)
