"""Expedition kit: the pieces the new cast shares. Laced boots, rolled cuffs, packs, bedrolls, a hood lying on the shoulders,
a braid, a bobble hat, map tubes and tools."""
import math
import numpy as np
from . import xf
from .parts import *
from .parts import RINGS

# painted a step darker than they should read: the sun and the lilac ambient lift them
CREAM, CREAM_D = lin("#BCAB92"), lin("#A29179")
RUSTC, RUSTC_D = lin("#8A4C3D"), lin("#6B382D")
SCARF, SCARF_D = lin("#924E3C"), lin("#723B2F")
TEALC, TEALC_D = lin("#40565A"), lin("#2A3F46")
GOLD, GOLD_D = lin("#95723E"), lin("#705630")
SLATEC, SLATEC_D = lin("#4A4B50"), lin("#313237")
NIGHT, NIGHT_D = lin("#343842"), lin("#262931")
PLUMC, PLUMC_D = lin("#4F2937"), lin("#381D28")
BARK, BARK_D = lin("#54423A"), lin("#3D302C")
OLIVE, OLIVE_D = lin("#625A3E"), lin("#48432F")
ROLL, ROLL_D = lin("#968E80"), lin("#766F65")
STRAP, STRAP_D = lin("#4A3630"), lin("#352724")
HIDE, HIDE_D = lin("#624A3A"), lin("#47362D")
BOOTC, BOOTC_D = lin("#504036"), lin("#312822")
IRON, IRON_D = lin("#8D8E94"), lin("#64666F")
MITT, MITT_D = lin("#3D312F"), lin("#2C2324")
PAPER = lin("#C9B48D")
SILVER, SILVER_D = lin("#9C9A9C"), lin("#7E7C80")

BACK = {"chest": .78, "spine": .22}


def edge_lit(c, t=.12):
    return lt(c, t)


# ------------------------------------------------------------------ boots and trousers
def laced_boots(S, rig, top, r, col=BOOTC, wid=.050, lace=CREAM, cuff=None, cuff_h=.055, cuff_r=None, rows=3, hi=None, sock=None, instep=1.0):
    """Ankle-high lacing on the front, a rolled cuff at the top. r: shaft radius at the calf."""
    a = rig.d["ankle"]
    B = Sculpt()
    hi = a * 1.05 if hi is None else hi
    boots(B, rig, [(top, r * 1.06, r * 1.08, r * 1.16), (a + (top - a) * .5, r * .98, r * 1.0, r * 1.10), (a + .035, r * .92, r * 1.0, r * 1.02), (a - .004, r * .90, r * 1.08, r * 1.0)], col, wid=wid, hi=hi, cap=lt(col, .10), instep=instep)
    if lace is not None:
        y0, y1 = a + .030, top - .02
        for s in (1, -1):
            C = Cast(B, (s * rig.d["hipx"], 0))
            L = Sculpt()
            for i in range(rows):
                q0, q1 = y0 + (y1 - y0) * i / rows, y0 + (y1 - y0) * (i + .82) / rows
                strap(L, C, [(-24, q0), (0, (q0 + q1) / 2), (24, q1)], .009, .004, lace, .002)
                strap(L, C, [(24, q0), (0, (q0 + q1) / 2), (-24, q1)], .009, .004, lace, .002)
            k = "l" if s > 0 else "r"
            L.w = [nw(("lower_leg_" + k, 1.0)) if v[1] > a + .035 else nw(("lower_leg_" + k, .7), ("foot_" + k, .3)) for v in L.v]
            S.add(L)
    S.add(B)
    if cuff is not None:
        cr = r * 1.22 if cuff_r is None else cuff_r
        rolled(S, rig, top - cuff_h * .38, top + cuff_h * .62, cr, cuff)
    if sock is not None:
        leg_ring(S, rig, top + cuff_h * .95, top + cuff_h * .45, r * 1.12, r * 1.16, sock, 8)


def rolled(S, rig, y0, y1, r, col, n=8, seed=3):
    """Turned-down cuff at the top of a boot; the inside runs in to the leg so no gap shows from above."""
    for s in (1, -1):
        rg = rnd(seed + s)
        R = []
        for y, k in ((y0, .78), (y0 - .004, 1.02), ((y0 + y1) / 2, 1.08), (y1, 1.0), (y1 + .004, .80), (y1 - .016, .50)):
            q = oval(y, r * k, r * k * 1.05, r * k * 1.08, n, ph=.5, pw=2.4) + rg.uniform(-.0022, .0022, (n, 3))
            q[:, 0] = q[:, 0] * s + s * rig.d["hipx"]
            R.append(q if s > 0 else q[::-1])
        S.shell(R, [dk(col, .3), col, lt(col, .05), lt(col, .10), dk(col, .3)], leg_w(rig, side="l" if s > 0 else "r"))


def breeches(S, rig, prof, col, pelvis, under, coat=None, n=8, seed=6, jit=.006):
    """Trousers. Whatever the coat hides at rest and faces sideways or back is painted like the coat, so a leg that brushes the
    cloth for a frame never shows as a dark patch."""
    q = Sculpt()
    legs(q, rig, prof, col, n, seed, jit, pelvis, under=under)
    if coat is not None:
        q.split()
        V = np.array(q.v)
        for i, (idx, cs, es, sg) in enumerate(q.f):
            p = V[list(idx)]
            nn = xf.unit(np.cross(p[1] - p[0], p[2] - p[0]))
            c = p.mean(0)
            phi = math.degrees(math.atan2(c[0], c[2]))
            o = np.array([math.sin(math.radians(phi)), 0, math.cos(math.radians(phi))]) * 1.5
            h = under.tree.ray_cast(Vector((o[0], c[1], o[2])), Vector((-o[0], 0, -o[2])), 1.45)
            lo = p[:, 1].min()
            e = under.tree.ray_cast(Vector((o[0], lo - .02, o[2])), Vector((-o[0], 0, -o[2])), 1.45)
            if h[0] is not None and e[0] is not None and nn[2] < .45 and nn[1] > -.5:
                q.f[i] = (idx, [np.asarray(coat)] * len(idx), es, sg)
    S.add(q)


# ------------------------------------------------------------------ on the back
def roll(S, c, r, hl, col=ROLL, strapcol=STRAP, straps=(-.55, .55), w=BACK, n=9, spiral=True):
    """Bedroll lying along X with a wound end and two straps."""
    c = np.asarray(c, float)
    B = Sculpt()
    a = (np.arange(n) + .3) * 2 * math.pi / n
    rings = []
    for x, k in ((-hl, .86), (-hl * .965, 1.0), (-hl * .33, 1.0), (hl * .33, 1.0), (hl * .965, 1.0), (hl, .86)):
        rings.append(np.stack([np.full(n, x), np.cos(a) * r * k, np.sin(a) * r * k], 1) + c)
    B.shell(rings, lambda i, j: col if j % 3 else lt(col, .12), None, True, True, capcol=dk(col, .10))
    if spiral:
        for s in (1, -1):
            sp = [np.array([s * (hl + .0025), math.cos(i * 1.05) * r * (.80 - .72 * i / 11), math.sin(i * 1.05) * r * (.80 - .72 * i / 11)]) + c for i in range(12)]
            for p, q in zip(sp[:-1], sp[1:]):
                u = np.cross([s, 0, 0], xf.unit(q - p)) * r * .075
                i0 = B.add_v([p - u, p + u, q + u, q - u])
                f = [i0, i0 + 1, i0 + 2, i0 + 3]
                B.add_f(f if np.cross(2 * u, q - p)[0] * s > 0 else f[::-1], dk(col, .45))
    for x in straps:
        x *= hl
        rg = [np.stack([np.full(n, x + e), np.cos(a) * (r + g), np.sin(a) * (r + g)], 1) + c for e, g in ((-.013, -.003), (-.013, .007), (.013, .007), (.013, -.003))]
        B.shell(rg, strapcol)
    B.weigh(0, w)
    S.add(B)


def pack(S, c, size, col=OLIVE, flap=None, strapcol=STRAP, metal=IRON, pockets=True, w=BACK, xs=.27, fl=.50):
    """Canvas pack: body, side pockets, a lid folded over the top, two straps with buckles. size (width, height, depth), c its centre."""
    c = np.asarray(c, float)
    W, H, D = size
    flap = lt(col, .08) if flap is None else flap
    B = Sculpt()
    B.block((0, 0, 0), (W, H, D), col, None, min(W, D) * .17, (.93, .88))
    if pockets:
        for s in (1, -1):
            B.block((s * W * .56, -H * .12, .01), (W * .20, H * .58, D * .72), dk(col, .12), None, .012, (.88, .9))
    y1 = H / 2 - H * fl
    z = -D / 2
    g = np.array([[[x * W * a, y, zz] for x in (-.5, 0, .5)] for a, y, zz in ((.96, H * .46, D * .46), (1.05, H * .55, D * .15), (1.06, H * .54, z * .62), (1.07, H * .40, z - .010), (1.04, y1, z - .014))])
    g[:, 1, 1] += H * .02
    g[-1, 1, 1] -= .010
    g[2:, 1, 2] -= .006
    B.sheet(g, flap, .010, ref=(0, 0, 0), edge=dk(flap, .15))
    for s in (1, -1):
        x = s * W * xs
        B.block((x, H * .16, z - .022), (.024, H * .52, .008), strapcol)
        B.block((x, y1 - .006, z - .026), (.032, .034, .012), metal)
        B.block((x, y1 - .055, z - .014), (.022, .07, .008), strapcol)
    B.weigh(0, w)
    S.add(B, t=c)


def braces(S, C, x_top, y_top, x_low, y_low, wid=.034, col=STRAP, metal=IRON, y_buckle=None, lift=.006):
    """Pack straps down the front of both shoulders. Angles from the front."""
    for s in (1, -1):
        strap(S, C, line_((s * x_top, y_top), (s * x_low, y_low), 6), wid, .010, col, lift)
        if y_buckle:
            t = (y_buckle - y_top) / (y_low - y_top)
            buckle(S, C, s * (x_top + (x_low - x_top) * t), y_buckle, wid * 1.35, metal, None, lift + .012)


def line_(a, b, n=5):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return [tuple(a + (b - a) * i / (n - 1)) for i in range(n)]


def hood_down(S, rig, y, rn, rs, zb, drop, col, lining, w=None, n=14, zf=.10, vee=.085, puff=1.0, seed=4, z0=-.01, frontin=.62):
    """A hood lying on the shoulders: a rim round the neck, a full bag behind. y: height of the shoulders at the neck, rn neck radius,
    rs half width, zb how far it stands out behind, drop how deep the bag hangs, vee how far the collar opens at the throat."""
    rg = rnd(seed)
    w = w or (lambda p: nw(("chest", .82), ("neck", .18)))
    rows = []
    for (kn, kr, dy, kd) in ((1.0, 0, .012, 0), (.92, .10, .062, 0), (.55, .45, .074 * puff, .02), (.12, .88, .038 * puff, .12), (0, 1.0, -.012, .42), (0, .93, -.050, .80), (.22, .70, -.066, 1.0), (.6, .3, -.052, .92)):
        r = []
        for j in range(n):
            a = 2 * math.pi * j / n
            b = .5 - .5 * math.cos(a)            # 0 at the throat, 1 behind
            sx = math.sin(a)
            inn = np.array([sx * rn, 0, math.cos(a) * rn])
            out = np.array([sx * rs * (.84 + .16 * b), 0, math.cos(a) * (zf if math.cos(a) > 0 else zb)])
            p = inn * (1 - kr) + out * kr
            yy = y + dy * (.55 + .45 * b) - (1 - b) ** 3 * vee * (.35 + kr) - drop * kd * b ** 2.2 - (1 - b) * .012 * kd
            r.append([p[0], yy, p[2] + z0])
        r = np.array(r)
        if 1 < len(rows) < 6:
            r += rg.uniform(-.0045, .0045, r.shape)
        rows.append(r)
    S.shell(rows, lambda i, j: lining if i == 0 else (col if (i + j) % 3 else lt(col, .06)), w)


# ------------------------------------------------------------------ heads
def braid(S, pts, wid, th, col, wf, n=9, taper=.55, tie=None, tieat=.93, out=(0, 0, -1)):
    """Plaited locks along a curve: fat wedges that lean left and right in turn and overlap like shingles."""
    P_ = np.asarray(pts, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
    at = lambda t: np.array([np.interp(np.clip(t, 0, 1.05) * L[-1], L, P_[:, k]) for k in range(3)])
    out = np.asarray(out, float)
    for i in range(n):
        t0, t1 = i / n, (i + 1.55) / n
        s = 1 if i % 2 else -1
        a, b, c = at(t0), at((t0 * .5 + t1 * .5)), at(min(t1, 1.0))
        d = xf.unit(c - a)
        side = xf.unit(np.cross(d, out)) * s
        k = 1 - (1 - taper) * t0
        wd, tt = wid * k, th * k
        o = xf.unit(out - d * (out @ d))
        S.clump([a + side * wd * .30 + o * tt * .15, b + side * wd * .16 + o * tt * .30, c - side * wd * .30 + o * tt * .02], [wd * .62, wd * .98, wd * .42], [tt * .55, tt * .95, tt * .4], o,
                col if i % 2 else lt(col, .09), wf, tip=False, col2=dk(col, .10))
    if tie is not None:
        e = at(tieat)
        d = xf.unit(at(1.0) - at(tieat - .1))
        k = wid * taper
        M = xf.frame_yz(-d, -out)
        S.block(e, (k * .82, k * .52, k * .70), tie, M, k * .12, w=wf)
        for u, l in ((-.35, .85), (.3, 1.0), (0, 1.2)):
            q = xf.unit(np.cross(d, out))
            S.clump([e, e + d * wid * .55 * l + q * wid * u * .35, e + d * wid * 1.35 * l + q * wid * u * .30], [k * .45, k * .62, 0], [k * .2, k * .3, 0], out, col, wf)


def combed(S, skull, o, H, col, root, line=None, lift=(.004, .040, .055, .055, .050, .030), n=9, jit=.010, w=None, seed=5, shade=None):
    """Hair drawn from the whole hairline to one point: a single skin over the skull. root: (y, z) of the knot behind the head,
    line: [(angle from the front, height)] of the hairline from the brow to the nape, in head heights."""
    line = line or [(0, .935), (22, .905), (42, .82), (58, .68), (74, .575), (92, .53), (108, .34), (132, .17), (158, .12), (180, .10)]
    rg = rnd(seed)
    c = np.array([0, .52, -.05]) * H
    C = Cast(skull)
    pts = [(a, y) for a, y in line] + [(-a, y) for a, y in line[-2:0:-1]]
    rd = xf.unit(np.array([0, root[0], root[1]]) * H - c)
    rows = []
    for t, up in zip(np.linspace(0, 1, len(lift)), lift):
        r = []
        for k, (a, y) in enumerate(pts):
            p0, _, _ = C.ring(a, y * H)
            d0 = xf.unit(p0 - c)
            u = .92 * t
            d = xf.unit(d0 * (1 - u) + rd * u + 1e-9)
            h = C.tree.ray_cast(Vector(c), Vector(d), 1.0)
            q = np.array(h[0]) if h[0] is not None else p0
            q = q + d * (up + (rg.uniform(-jit, jit) + (.012 if k % 2 else -.004)) * (0 < t < 1)) * H
            r.append(q + o)
        rows.append(np.array(r))
    m = len(pts)
    cols = shade or (lambda i, j: (col, lt(col, .13), dk(col, .10), col, lt(col, .06))[(min(j, m - j) * 2 + (j > m // 2)) % 5])
    S.shell(rows, cols, w or {"head": 1.0}, False, True)


def beard(S, o, H, col, wide=1.0, length=.30, top=.46, full=1.0, lip=.265, seed=6, tips=7, stache=True):
    """A beard in one piece: grows out of the cheeks, wraps the jaw and tapers under the chin. length below the chin, in head heights."""
    rg = rnd(seed)
    ph = np.array([-88, -68, -48, -30, -14, 0, 14, 30, 48, 68, 88], float)
    sk = np.array([(y, w, f) for y, w, f, _ in RINGS])
    at = lambda y: (np.interp(y, sk[:, 0], sk[:, 1]) * wide, np.interp(y, sk[:, 0], sk[:, 2]))
    line = lambda a: lip + (top - lip) * (min(abs(a), 88) / 88) ** 1.5 + (.05 if 20 < abs(a) < 55 else 0)
    rows = []
    for k, (yy, grow) in enumerate(((0, .99), (.30, 1.12), (.72, 1.22), (1.0, 1.10), (1.0, .60))):
        r = []
        for a in ph:
            c = math.cos(math.radians(a))
            s_ = math.sin(math.radians(a))
            y0 = line(a)
            y1 = -length * (.30 + .70 * c ** 1.5) + .06 * (1 - c)
            y = y0 + (y1 - y0) * yy + (.02 if k == 4 else 0)
            w, f = at(max(y, .06))
            g = 1 + (grow - 1) * full
            taper = 1 - .30 * max(0, -y / max(length, .05)) ** 1.0
            j = rg.uniform(.97, 1.04) if 0 < k < 4 else 1
            r.append([math.copysign(abs(s_) ** .80, s_) * w * g * taper * j, y + (rg.uniform(-.02, .02) if k == 3 else 0), (.05 * (1 - c) + c ** .7 * f * g * (taper if y < 0 else 1)) * j - (0 if y > 0 else .05)])
        rows.append(np.array(r) * H + o)
    S.sheet(np.array(rows), lambda i, j: (col, lt(col, .10), dk(col, .10))[(i * 2 + j) % 3], .012, ref=o + np.array([0, .1, .05]) * H, w={"head": 1.0}, inner=dk(col, .3))
    for i in range(tips):
        a = math.radians(-60 + 120 * i / (tips - 1))
        c, s_ = math.cos(a), math.sin(a)
        b = np.array([s_ * .27 * wide, -length * (.30 + .70 * c ** 1.5) + .07, .10 + c * .29])
        lock(S, o, H, [b + [0, .10, .01], b + [s_ * .02, -.02, .015], b + [-s_ * .03, -.13 - .05 * (i % 2), -.04]], (.12, .15, 0), (.04, .055, 0), (s_, .1, c), lt(col, .08) if i % 2 else col)
    if stache:
        for s in (1, -1):
            lock(S, o, H, [(s * .004, .290, .480), (s * .12, .262, .485), (s * .25, .17, .43)], (.075, .11, 0), (.03, .05, 0), (0, .3, 1), lt(col, .12))


def lock(S, o, H, pts, wid, th, out, col, w=None):
    S.clump([o + np.array(p) * H for p in pts], [a * H for a in wid], [a * H for a in th], np.array(out, float), col, w or {"head": 1.0})


def bobble_hat(S, o, H, col, tilt=.07, w=None):
    """Knitted hat with a ribbed turn-up; the bobble rides its own springy bone."""
    w = w or {"head": 1.0}
    n = 14
    rg = rnd(31)

    def r(y, rx, zf, zb, cz=0, rib=0.0):
        q = oval(0, rx, zf, zb, n, cz=cz)
        q[:, [0, 2]] *= (1 + rib * (np.arange(n) % 2))[:, None]
        q[:, 1] = y + q[:, 2] * tilt
        return (q + rg.uniform(-.006, .006, q.shape)) * H + o
    S.shell([r(.70, .37, .40, .49), r(.69, .42, .45, .545, 0, .035), r(.79, .435, .465, .56, 0, .035), r(.90, .42, .445, .54, 0, .035), r(.905, .37, .39, .48)],
            lambda i, j: (lt(col, .10) if j % 2 else col) if i in (1, 2) else dk(col, .18), w)
    S.shell([r(.88, .385, .41, .50), r(1.02, .385, .39, .49, -.02), r(1.15, .315, .30, .42, -.07), r(1.235, .18, .16, .26, -.13)], lambda i, j: col if (i + j) % 2 else dk(col, .08), w, False, True)


def bobble(S, c, r, col, w):
    """A yarn ball: a faceted globe with every other corner pushed out."""
    rg = rnd(12)
    c = np.asarray(c, float)
    s0 = S.mark()
    S.blob(c, r, col, 7, 5, None, smooth=False)
    for i in range(s0, len(S.v)):
        d = S.v[i] - c
        S.v[i] = c + d * rg.uniform(.90, 1.12)
    S._outward(s0)
    S.weigh(s0, w)


# ------------------------------------------------------------------ tools
def map_tube(S, a, b, r, w, col=PAPER, n=6):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = xf.unit(b - a)
    S.pole([a, b], [r, r], col, n, w)
    S.pole([b - d * .001, b + d * .003], [r * .62, r * .5], dk(col, .45), n, w)
    m = (a * .45 + b * .55)
    S.pole([m - d * .008, m + d * .008], [r * 1.12] * 2, SCARF_D, n, w)


def spanner(S, c, l, w, col=IRON, M=None, ring=True):
    """Open-ended wrench hanging along -Y in the XY plane, thick along Z. c is the top end."""
    m = Sculpt()
    M = np.eye(3) if M is None else M
    m.block((0, -l * .5, 0), (l * .13, l * .70, .012), col, None, .003)
    if ring:          # ring end down, jaw up
        m.torus((0, -l * .93, 0), l * .105, l * .105, l * .05, col, 7, 4, xf.rx(90), squash=.6)
    for s in (1, -1):
        m.prism([[s * l * .04, -l * .17, -.007], [s * l * .15, -l * .13, -.007], [s * l * .165, -l * .02, -.007], [s * l * .095, l * .02, -.007], [s * l * .070, -l * .06, -.007], [0, -l * .10, -.007], [0, -l * .17, -.007]], (0, 0, 1), .014, col, side=dk(col, .2))
    S.add(m, M, c, w)
