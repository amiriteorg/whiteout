"""Hair, beards and hats for the people: a few big locks that overlap in one flow from the crown, never an even fringe of spikes.
Places are in head heights from the chin: x to her left, y up, z forward."""
import math
import numpy as np
from . import xf
from .sculpt import Sculpt, dk, lt, mix, lin, rnd, nw, wmix, oval
from .heads import Hair, HEAD

X = lambda x, y, z: ("x", x, y, z)






def mir(path):
    return [X(-p[1], p[2], p[3]) for p in path]


def ends(o, H, y0, y1, amt, bones=("hair_1", "hair_2")):
    """Head hair that hands over to the hair bones towards its ends."""
    def f(p):
        t = amt * float(xf.sm(o[1] + y0 * H, o[1] + y1 * H, p[1]))
        return nw(("head", 1 - t), (bones[0], t * .55), (bones[1], t * .45))
    return f


# ------------------------------------------------------------------ hats
def ribbed_hat(S, o, H, col, brim=.645, tall=.225, rx=.415, zf=.440, zb=.505, tilt=.235, ribs=13, crown=.31, slouch=(-.12, .02), lean=0.0, w=None, seed=31):
    """Knitted hat: a thick turn-up of broad ribs with a dark line between them, a soft crown in big folded planes above it."""
    w = w or HEAD
    rg = rnd(seed)
    dark = dk(col, .34)
    T = lambda q: np.stack([q[:, 0], q[:, 1] + q[:, 2] * tilt + q[:, 0] * lean, q[:, 2]], 1) * H + o
    n = ribs * 3
    a = []
    for i in range(ribs):
        c = 2 * math.pi * (i + .5) / ribs
        d = 2 * math.pi / ribs
        a += [c - d * .5, c - d * .40, c + d * .40]
    a = np.array(a)

    def ring(y, k, groove=.955):
        s, c = np.sin(a), np.cos(a)
        g = np.where(np.arange(n) % 3 == 0, groove, 1.0) * k
        x = np.sign(s) * np.abs(s) ** .92 * rx * g
        z = np.sign(c) * np.abs(c) ** .92 * np.where(c > 0, zf, zb) * g
        return np.stack([x, np.full(n, float(y)), z], 1)
    wob = np.repeat(rg.uniform(-.010, .010, ribs), 3)
    R = [ring(brim + .02, .90, 1), ring(brim, 1.0), ring(brim + tall * .5, 1.055), ring(brim + tall, 1.03), ring(brim + tall + .004, .90, 1)]
    for r in R[1:4]:
        r[:, 1] += wob * .6
    tone = rg.uniform(-.06, .08, ribs)

    def cc(i, j):
        r = (j // 3)
        if i == 0:
            return dk(col, .42)
        if j % 3 != 1:
            return dark if i < 3 else dk(col, .30)
        c = lt(col, .10 + tone[r]) if i == 2 else (col * (1 + tone[r]) if i == 1 else lt(col, .14))
        return c
    S.shell([T(r) for r in R], cc, w)
    # the crown: nine planes, folded over to one side
    m = 9
    rows = []
    for y, k, sz, sx in ((brim + tall - .03, .95, 0, 0), (brim + tall + crown * .32, .985, slouch[0] * .3, slouch[1] * .3), (brim + tall + crown * .66, .80, slouch[0] * .7, slouch[1] * .7), (brim + tall + crown * .92, .44, slouch[0], slouch[1])):
        q = oval(y, rx * k, zf * k * .96, zb * k, m, ph=.35, pw=2.1, cz=sz, cx=sx)
        q += rg.uniform(-.018, .018, q.shape) * [1, .8, 1]
        q[:, [0, 2]] *= (1 + .035 * (np.arange(m) % 2))[:, None]
        rows.append(T(q))
    S.shell(rows, lambda i, j: (col, lt(col, .10), dk(col, .09))[(i * 2 + j) % 3], w, False, False)
    top = T(np.array([[slouch[1] * 1.02, brim + tall + crown, slouch[0] * 1.02]]))[0]
    b = S.add_v(rows[-1], w)
    t = S.add_v([top], w)
    s = 1 if np.cross(rows[-1][1] - rows[-1][0], top - rows[-1][0])[1] > 0 else -1
    for j in range(m):
        S.add_f([b + j, b + (j + 1) % m, t][::s], (lt(col, .12), col)[j % 2])
    return top


def yarn(S, c, r, col, w, seed=12):
    """The bobble: a cut-stone ball, wider than tall."""
    rg = rnd(seed)
    c = np.asarray(c, float)
    rows = []
    for y, k in ((-.86, .52), (-.35, .98), (.32, 1.0), (.82, .60)):
        q = oval(y * r * .92, r * k, r * k, r * k, 7, ph=.5 * (len(rows) % 2), pw=2)
        rows.append(c + q * [1.08, 1, 1.0] + rg.uniform(-.07, .07, q.shape) * r)
    S.shell(rows, lambda i, j: (col, lt(col, .12), dk(col, .12))[(i + j * 2) % 3], w, True, True, capcol=lt(col, .10))


# ------------------------------------------------------------------ KIRA
def kira(S, skull, o, H, col=lin("#6F2E22"), wool=None, crown=None):
    """A red bob parted in the middle under a ribbed hat; its ends kick out at the jaw."""
    K = Hair(S, skull, o, H, ends(o, H, .50, .0, .70))
    c, hi, lo = col, lt(col, .13), dk(col, .24)
    # the mass at the back: an under layer, dark, and an upper layer that breaks up into pointed ends
    for a, y1, r1, wd in ((108, .07, .54, .30), (142, .03, .60, .34), (180, .02, .62, .36), (218, .04, .61, .34), (252, .08, .54, .30)):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        K.lock([X(s * .33, .70, k * .42), X(s * .375, .44, k * .47), X(s * .39, .20, k * .46), X(s * r1 * .95, y1, k * r1)], [wd * .8, wd, wd, wd * .5], .06, lo, tip=False)
    for a, y1, r1, wd, q in ((98, .15, .65, .31, 0), (131, .09, .74, .38, 1), (166, .15, .69, .36, 2), (203, .06, .76, .40, 1), (237, .14, .70, .37, 0), (264, .10, .67, .30, 2)):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        tw = 9 if q == 1 else -8
        s2, k2 = math.sin(math.radians(a + tw)), math.cos(math.radians(a + tw))
        K.lock([X(s * .36, .74, k * .46), X(s * .425, .50, k * .53), X(s * .435, .27, k * .525), X(s2 * r1 * .80, y1 + .055, k2 * r1 * .82), X(s2 * r1 * 1.02, y1, k2 * r1 * 1.0)], [wd * .8, wd * 1.05, wd, wd * .62, 0], .070, (c, hi, dk(c, .08))[q], side=.3 if q else -.3)
    # the front: two broad curtains from the parting, the outer one behind it, one short piece falling free
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.055, .84, .400), X(.150, .765, .405), X(.262, .635, .315), X(.325, .44, .235), X(.352, .22, .215), X(.425, .06 if s > 0 else .10, .235)]), [.12, .20, .19, .17, .13, 0], .050, hi if s > 0 else c, side=-.35 * s)
        K.lock(m([X(.26, .78, .260), X(.345, .62, .165), X(.378, .42, .105), X(.392, .20, .100), X(.535, .06 if s > 0 else .02, .12)]), [.16, .22, .20, .15, 0], .060, dk(c, .10) if s > 0 else hi, side=.2 * s)
    K.lock([X(-.03, .83, .415), X(-.075, .755, .425), X(-.155, .675, .400), X(-.215, .60, .36)], [.07, .12, .09, 0], .030, hi, side=.3)


def tips(o, H, y0, y1, amt, bones=("hair_1", "hair_2")):
    """The hair belongs to the head; only what hangs free below y0 is lent to the hair bones."""
    def f(p):
        t = amt * float(xf.sm(o[1] + y0 * H, o[1] + y1 * H, p[1]))
        return nw(("head", 1 - t), (bones[0], t * .5), (bones[1], t * .5))
    return f


def kira3(S, skull, o, H, free, col=lin("#74352A")):
    """A bob in twelve wedges that all start under the hat and swing out at the jaw; a soft hat with a broad turn-up."""
    from . import wander
    K = Hair(S, skull, o, H, tips(o, H, .20, -.08, .55))
    c, hi, lo = col, lt(col, .10), dk(col, .16)
    pol = lambda a, r, y: X(math.sin(math.radians(a)) * r, y, math.cos(math.radians(a)) * r)
    K.cap([(0, 52), (30, 47), (54, 34), (72, 10), (86, -2), (112, -16), (145, -28), (180, -30)], lo, lift=.016, rows=3, seed=4, tones=(0,), w=HEAD)          # no skin between the hat and the wedges
    for a, y1, r1, wd, q, sd in ((180, .10, .57, .50, lo, 0), (146, .06, .63, .46, c, .4), (214, .09, .63, .46, c, -.4), (117, .10, .66, .36, hi, .3), (243, .07, .66, .36, hi, -.3)):
        t = 12 * np.sign(180 - a)
        K.lock([pol(a, .36, .74), pol(a, .455, .52), pol(a, .480, .32), pol(a - t * .5, .54, .17), pol(a - t, r1 + .04, y1)], [wd * .8, wd, wd, wd * .74, wd * .16], .070, q, side=sd, tip=False)
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        # the parting, then the piece in front of the ear
        K.lock(m([X(.015, .875, .375), X(.130, .790, .400), X(.246, .660, .328), X(.312, .48, .250), X(.330, .34, .215)]), [.10, .22, .24, .16, .04], .045, hi if s > 0 else c, side=-.3 * s)
        K.lock(m([X(.245, .76, .240), X(.322, .62, .150), X(.350, .44, .110), X(.356, .22, .130), X(.405, .06, .165)]), [.26, .30, .24, .15, .02], .046, c if s > 0 else hi, side=.3 * s)
    for ch, sg in zip(free, (1, -1)):        # one strand on each side of the nape that will not lie down
        J, nm = wander.chain_of(ch)
        loose(S, J, wander.along(J, nm), hi if sg > 0 else c, [(0, .010 * sg, -.25, 1.05, .044, 0)], .010)
    top = soft_hat(S, o, H, CREAM_)
    yarn3(S, top + np.array([0, .020, -.004]), .050, CREAM_, {"crown_1": 1.0})


def knit_hat(S, c, pitch, st, col, ribs=14, w=None):
    """A knitted hat pulled down behind, in metres. c: middle of its opening, pitch: how far it leans back. st: [(height along its axis, half width, front, back)]:
    the first four are the turn-up from its lower inner edge round to the top, the rest the crown."""
    from . import soft, form
    w = w or HEAD
    a = math.radians(pitch)
    n, f = np.array([0, math.cos(a), -math.sin(a)]), np.array([0, math.sin(a), math.cos(a)])
    c = np.asarray(c, float)

    def R(h, x, zf, zb):
        q = oval(0, x, zf, -zb, ribs, ph=.5, pw=2.1)
        return c + q[:, :1] * [1, 0, 0] + q[:, 2:3] * f + n * h
    mid = c + n * .05

    def lines(m, P_, wd):
        for j in range(ribs):
            q = [r[j] + xf.unit(r[j] - mid) * .0009 for r in P_]
            for u, v in zip(q[:-1], q[1:]):
                ax = xf.unit(np.cross(v - u, (u + v) / 2 - mid)) * wd
                i0 = m.add_v([u - ax, u + ax, v + ax, v - ax], w)
                ff = [i0, i0 + 1, i0 + 2, i0 + 3]
                m.add_f(ff if np.cross(2 * ax, v - u) @ ((u + v) / 2 - mid) > 0 else ff[::-1], dk(col, .24), 0, .001)
    A, B = [R(*q) for q in st[:5]], [R(*q) for q in st[5:]]
    m = Sculpt()
    m.shell(A, lambda i, j: dk(col, .40) if i == 0 else col, w)
    m = soft.bevel(m, .005, 48, .08)
    lines(m, A[1:4], .0019)
    S.add(soft.grade(form.planes(m, .035, 4, .4, .6, 0, .5), .92, 1.04))
    m = Sculpt()
    m.shell(B, col, w, False, True)
    lines(m, B[:-1], .0014)
    S.add(soft.grade(form.planes(m, .035, 4, 1.4, .6, 0, .5), .94, 1.04))


def kira4(S, skull, o, H, free, col, wool, bob, r, skin):
    """The sheet's head: a knitted hat pulled down behind, its big bobble at the back of the crown; under it a short bob, parted in the middle like a curtain,
    that turns out at the jaw and flips up at the nape. bob: where the bobble sits."""
    from . import wander, form, soft
    K = Hair(S, skull, o, H, tips(o, H, .20, -.08, .55))
    c, hi, lo = col, lt(col, .09), dk(col, .16)
    K.cap([(0, 50), (30, 46), (54, 32), (72, 8), (86, -4), (112, -18), (145, -30), (180, -32)], lo, lift=.012, rows=3, seed=4, tones=(0,), w=HEAD)
    at = np.array([0, o[1] + .111, o[2] + .001])
    ax, fw = np.array([0, math.cos(math.radians(36.5)), -math.sin(math.radians(36.5))]), np.array([0, math.sin(math.radians(36.5)), math.cos(math.radians(36.5))])
    for v in S.v:          # what the hat covers of the head is pressed in under it; the ears stand clear
        t, f_ = (v - at) @ ax, (v - at) @ fw
        u = math.hypot(v[0] / .105, f_ / (.105 if f_ > 0 else .111)) * (1 + max(0.0, t - .05) * 3.2)
        if v[1] > o[1] + .07 and t > -.012 and u < 1.5:
            q = min(1.0, .955 / max(u, 1e-6))
            q = 1 + (q - 1) * min(1.0, (t + .012) / .014)
            v[:] = at + ax * t + np.array([v[0], 0, 0]) * q + fw * f_ * q
    mass(S, o, H, [(-.095, .27, -.44, -.12), (-.04, .32, -.45, -.08), (.08, .355, -.43, .03), (.20, .385, -.42, .06), (.32, .385, -.36, .10), (.44, .37, -.30, .14)], lo)
    mid, W = (0, 1.300, -.010), K.w
    for a_, g, r1, y1, far, y, q_ in ((122, 21, .112, 1.236, .142, 1.206, lo), (-122, 21, .112, 1.236, .142, 1.206, lo), (160, 23, .112, 1.230, .138, 1.203, c), (-160, 23, .112, 1.230, .138, 1.203, lo),
                                      (104, 20, .118, 1.254, .150, 1.232, c), (-104, 20, .118, 1.254, .150, 1.232, c), (140, 25, .122, 1.250, .160, 1.232, hi), (-140, 25, .122, 1.250, .160, 1.232, hi), (180, 24, .122, 1.247, .160, 1.241, c)):
        pol = lambda a, r_, y: (math.sin(math.radians(a)) * r_ * .94, y, -.004 + math.cos(math.radians(a)) * r_)          # behind: broad locks that swing out from under the hat, their points turned up
        side = lambda e: [pol(a_ + e * g, .084, 1.286 - .012 * (g > 22)), pol(a_ + e * g, r1, y1 + .012), pol(a_ + e * g * .62, r1 + .55 * (far - r1), y1 - .010), pol(a_ + 5 * (1 if a_ < 0 else -1) * (abs(a_) < 180), far, y)]
        leaf(S, side(-1), side(1), .010, q_, mid, W)
    F = lambda x, y, d=.006: (x, y, skin.z(x, y) + d)
    for s in (1, -1):
        m = lambda P: [(s * q[0],) + tuple(q[1:]) for q in P]
        L = lambda A, B, lift, q, **k: leaf(S, m(A), m(B), lift, q, mid, W, **k)
        L([(.072, 1.266, .012), (.082, 1.244, .018), (.080, 1.214, .014), (.106, 1.200, .000)], [(.080, 1.266, -.050), (.106, 1.250, -.044), (.118, 1.224, -.034), (.106, 1.200, .000)], .010, lo)        # below the ear, two points
        L([(.078, 1.262, .000), (.098, 1.252, .006), (.114, 1.236, .000), (.136, 1.222, -.022)], [(.080, 1.268, -.060), (.112, 1.262, -.054), (.130, 1.246, -.046), (.136, 1.222, -.022)], .009, c)
        # before the ear: the long lock, its point beside the jaw
        L([(.070, 1.340, .080), (.0705, 1.300, .074), (.0690, 1.262, .068), (.062, 1.230, .058), (.056, 1.202, .050)], [(.100, 1.345, .030), (.1020, 1.300, .034), (.1010, 1.262, .026), (.088, 1.228, .026), (.056, 1.202, .050)], .010, c, lit=.06)
        # the curtain: from the parting over the temple down to the cheek
        L([F(-.002, 1.391, .002), F(.0235, 1.3680), F(.0540, 1.3440), F(.0660, 1.3200, .008), (.0680, 1.290, .082), (.0690, 1.258, .076)], [F(.030, 1.398, .001), (.072, 1.377, .086), (.1010, 1.342, .056), (.1040, 1.312, .046), (.0940, 1.284, .052), (.0690, 1.258, .076)], .009, hi, r=.55, n=8)
    for ch, sg in zip(free, (1, -1)):
        J, nm = wander.chain_of(ch)
        loose(S, J, wander.along(J, nm), hi if sg > 0 else c, [(0, .008 * sg, -.25, .95, .036, 0)], .010)
    knit_hat(S, at, 36.5, [(.012, .100, .102, -.106), (.000, .110, .112, -.118), (.034, .120, .120, -.129), (.067, .114, .111, -.128), (.070, .107, .104, -.120),
                           (.060, .110, .107, -.124), (.104, .093, .086, -.117), (.132, .066, .057, -.094), (.150, .028, .020, -.046)], wool)
    q = Sculpt()
    b_ = np.asarray(bob, float)
    q.shell([b_ + oval(y * r, r * k, r * k, r * k, 8, ph=p, pw=2) for y, k, p in ((-.93, .36, 0), (-.52, .86, .5), (.08, 1.02, 0), (.62, .80, .5), (.96, .30, 0))], wool, {"crown_1": 1.0}, True, True)
    S.add(soft.grade(form.planes(q, .05, 3, .4, 1.0, .03), .88, 1.04))


CREAM_ = lin("#B4A793")


def soft_hat(S, o, H, col, brim=.655, tall=.215, rx=.432, zf=.462, zb=.505, tilt=.20, ribs=14, w=None, dome=None):
    """The hat of the sheet: a turn-up in broad flat ribs parted by a thin dark line, over it a round crown cut along the same ribs."""
    from . import soft
    w = w or HEAD
    T = lambda q: np.stack([q[:, 0], q[:, 1] + q[:, 2] * tilt, q[:, 2]], 1) * H + o
    R = lambda y, k, cz=0.0: T(oval(y, rx * k, zf * k, zb * k, ribs, ph=.5, pw=2.1, cz=cz))
    C_ = o + np.array([0, .75, 0]) * H

    def lines(m, prof, wd):
        """Thin dark lines down the edges between the planes. prof: [(y, k, cz)]"""
        P_ = [R(*q) for q in prof]
        for j in range(ribs):
            q = [r[j] + xf.unit(r[j] - C_) * .0008 for r in P_]
            for u, v in zip(q[:-1], q[1:]):
                ax = xf.unit(np.cross(v - u, (u + v) / 2 - C_)) * wd
                i0 = m.add_v([u - ax, u + ax, v + ax, v - ax], w)
                ff = [i0, i0 + 1, i0 + 2, i0 + 3]
                n = np.cross(2 * ax, v - u)
                m.add_f(ff if n @ ((u + v) / 2 - C_) > 0 else ff[::-1], dk(col, .26), 0, .001)
    m = Sculpt()
    m.shell([R(brim + .03, .91), R(brim, .955), R(brim, 1.04), R(brim + tall * .5, 1.045), R(brim + tall, 1.0), R(brim + tall + .004, .90)], lambda i, j: dk(col, .40) if i == 0 else col, w)
    m = soft.bevel(m, .0055, 48, .10)
    lines(m, [(brim + .016, 1.0402), (brim + tall * .5, 1.0452), (brim + tall - .016, 1.0067)], .0021)
    soft.grade(m, .88, 1.05)
    S.add(m)
    m = Sculpt()
    y0 = brim + tall
    prof = [(y0 + q[0],) + tuple(q[1:]) for q in (dome or [(-.02, .945), (.10, .92, -.02), (.22, .74, -.055), (.295, .44, -.085), (.325, .15, -.105)])]
    m.shell([R(*q) for q in prof], col, w, False, True)
    lines(m, prof[:4], .0016)
    S.add(soft.grade(m, .92, 1.06))
    return T(np.array([[0, y0 + .325, -.12]]))[0]


def yarn3(S, c, r, col, w):
    """The bobble: an uneven cut stone, wider than it is tall."""
    from . import soft
    m = Sculpt()
    m.shell([c + oval(y * r, r * k, r * k, r * k, 7, ph=p, pw=2) * [1.06, 1, 1] for y, k, p in ((-.80, .55, 0), (-.05, 1.05, .5), (.72, .62, 0))], col, w, True, True)
    S.add(soft.grade(m, .90, 1.05))


# ------------------------------------------------------------------ ELI
def leaf(S, A, B, lift, col, c, w=HEAD, r=.5, n=6, lit=.10, shade=.14, tip=True):
    """A big crisp lock between two drawn edges. A, B: its edges from the root to the point, in metres of the figure; between them a ridge that stands lift off, one
    plane lit and one in shade. c: a place inside the head, away from which the lock faces. tip: both edges end in one point."""
    def even(P):
        P = np.asarray(P, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        q = np.linspace(0, 1, n)
        return np.stack([xf.pchip(list(t / t[-1]), list(P[:, k]), q) for k in range(3)], -1)
    A, B, c = even(A), even(B), np.asarray(c, float)
    s0, rows = S.mark(), []
    for i in range(n):
        if tip and i == n - 1:
            e = S.add_v([(A[i] + B[i]) / 2], None)
            rows.append([e] * 4)
            continue
        m = A[i] * (1 - r) + B[i] * r
        t = xf.unit(A[min(i + 1, n - 1)] + B[min(i + 1, n - 1)] - A[max(i - 1, 0)] - B[max(i - 1, 0)])
        u = np.cross(t, B[i] - A[i])
        u = xf.unit(u if u @ (m - c) > 0 else -u)
        k = lift * (.55, 1.0)[min(i, 1)] * (1 - .55 * (i / (n - 1)) ** 2)
        b = S.add_v([A[i], m + u * k, B[i], m - u * k * .7], None)
        rows.append([b, b + 1, b + 2, b + 3])
    tone = (lt(col, lit), dk(col, shade), dk(col, .40), dk(col, .40))
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(4):
            f = [a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]]
            f = [x for m, x in enumerate(f) if x != f[m - 1]]
            if len(f) > 2:
                S.add_f(f, tone[j])
    for q in (rows[0], rows[-1]):
        if len(set(q)) == 4:
            S.add_f(q, tone[1])
    S._outward(s0)
    S.weigh(s0, w)


def mass(S, o, H, st, col, w=HEAD, n=12, lo=.88):
    """The body of the hair as one closed form. st in head heights: [(y, half width, back, front)] from the nape up."""
    from . import soft, form
    m = Sculpt()
    form.tube(m, [(y * H, -x * H, x * H, zb * H, zf * H) for y, x, zb, zf in st], col, w, n, True, True, 2.2)
    m.v = [v + o for v in m.v]
    S.add(soft.grade(m, lo, 1.05))


def eli4(S, skull, o, H, free, col, skin):
    """Uncombed, in few big leaves with crisp points, parted over his left eye. Every edge is read off the enlarged sheet, across and up from the front, in depth from
    the side."""
    from . import wander, form, soft
    K = Hair(S, skull, o, H, HEAD)
    c, hi, lo = col, lt(col, .10), dk(col, .12)
    K.cap([(0, 58), (26, 52), (50, 33), (70, 12), (86, -2), (112, -14), (140, -26), (180, -30)], lo, lift=.012, rows=3, seed=6, tones=(0,), w=HEAD)
    m = Sculpt()          # the body of it: big planes, widest above the ears, cut in to the nape
    body = [(1.512, .034, -.062, -.018), (1.545, .058, -.092, -.012), (1.590, .076, -.118, .012), (1.630, .083, -.116, .046), (1.664, .080, -.102, .080), (1.690, .062, -.080, .088), (1.706, .034, -.050, .066)]
    form.tube(m, [(y, -x, x, zb, zf) for y, x, zb, zf in body], lo, HEAD, 10, True, True, 2.2)
    S.add(soft.grade(m, .90, 1.05))
    mid = (0, 1.610, -.010)
    F = lambda x, y, d=.006: (x, y, skin.z(x, y) + d)
    L = lambda A, B, lift, q, **k: leaf(S, A, B, lift, q, mid, HEAD, **k)
    for s in (1, -1):
        M = lambda P: [(s * q[0],) + tuple(q[1:]) for q in P]
        # behind: two big points over each other, and the plane under them down to the nape
        L(M([(.000, 1.560, -.092), (.000, 1.530, -.080), (.004, 1.497, -.050)]), M([(.062, 1.565, -.070), (.056, 1.530, -.056), (.004, 1.497, -.050)]), .010, lo, n=5)
        L(M([(.040, 1.575, -.090), (.034, 1.535, -.076), (.050, 1.499, -.036)]), M([(.078, 1.580, -.040), (.070, 1.535, -.030), (.050, 1.499, -.036)]), .010, c, n=5)
        L(M([(.004, 1.660, -.092), (.004, 1.625, -.116), (.026, 1.590, -.138)]), M([(.074, 1.660, -.062), (.078, 1.610, -.082), (.026, 1.590, -.138)]), .012, c)
        L(M([(.040, 1.672, -.050), (.050, 1.630, -.096), (.076, 1.585, -.108)]), M([(.080, 1.660, -.010), (.092, 1.612, -.050), (.076, 1.585, -.108)]), .012, hi if s > 0 else c)
        L(M([(.000, 1.698, -.040), (.000, 1.672, -.092), (.012, 1.628, -.142)]), M([(.058, 1.690, -.030), (.066, 1.656, -.080), (.012, 1.628, -.142)]), .012, hi)
        # over the ear and down before it
        L(M([(.066, 1.655, .064), (.0705, 1.610, .056), (.0710, 1.580, .050), (.0680, 1.541, .036)]), M([(.084, 1.655, .020), (.088, 1.612, .010), (.084, 1.588, .014), (.0680, 1.541, .036)]), .008, lo if s > 0 else c)
        L(M([(.070, 1.545, -.010), (.070, 1.525, .000), (.073, 1.505, -.004)]), M([(.074, 1.545, -.044), (.076, 1.525, -.036), (.073, 1.505, -.004)]), .007, lo, n=4)          # the tuft under the ear
    # his left: from the parting out over the temple, two points
    L([F(.052, 1.648), (.070, 1.622, .080), (.088, 1.606, .052), (.1150, 1.598, .008)], [(.074, 1.672, .050), (.090, 1.648, .024), (.104, 1.622, .008), (.1150, 1.598, .008)], .010, lo)
    L([F(.033, 1.678, .010), F(.054, 1.646, .012), (.084, 1.632, .060), (.1290, 1.632, .006)], [(.040, 1.700, .060), (.072, 1.688, .026), (.098, 1.664, .006), (.1290, 1.632, .006)], .012, hi)
    # his right: the big sweep, three points
    L([(-.022, 1.662, .104), (-.050, 1.638, .098), (-.078, 1.612, .076), (-.1530, 1.601, .024)], [(-.040, 1.692, .072), (-.080, 1.676, .044), (-.110, 1.650, .020), (-.1530, 1.601, .024)], .013, c)
    L([(-.010, 1.690, .090), (-.050, 1.676, .078), (-.088, 1.660, .056), (-.1270, 1.677, .024)], [(-.004, 1.708, .050), (-.040, 1.708, .030), (-.080, 1.694, .012), (-.1270, 1.677, .024)], .012, hi)
    # over the brow: swept off the parting to his right
    L([(.028, 1.688, .092), (-.010, 1.670, .118), (-.040, 1.640, .116), (-.066, 1.612, .092), (-.076, 1.590, .070)], [(.018, 1.700, .070), (-.036, 1.690, .090), (-.074, 1.660, .080), (-.092, 1.622, .056), (-.076, 1.590, .070)], .010, c, n=7, lit=.05)
    L([(.034, 1.676, .108), (.022, 1.659, .128), (.006, 1.638, .134), (-.012, 1.620, .128)], [(-.006, 1.694, .092), (-.018, 1.672, .124), (-.021, 1.648, .136), (-.012, 1.620, .128)], .010, hi)
    # the crown: one lock combed back, one forward, a wisp that stands up
    L([(-.038, 1.694, .040), (-.038, 1.690, -.010), (-.014, 1.692, -.086)], [(.052, 1.692, .040), (.046, 1.690, -.010), (-.014, 1.692, -.086)], .024, c)
    L([(.046, 1.690, .080), (.006, 1.696, .094), (-.040, 1.697, .086), (-.0790, 1.721, .062)], [(.044, 1.708, .026), (.006, 1.719, .018), (-.038, 1.716, .020), (-.0790, 1.721, .062)], .010, hi)
    L([(.002, 1.712, .060), (.010, 1.724, .054), (.019, 1.740, .040)], [(.040, 1.704, .044), (.032, 1.720, .040), (.019, 1.740, .040)], .007, c, n=4)
    for ch, sg in zip(free, (1, -1)):
        J, nm = wander.chain_of(ch)
        loose(S, J, wander.along(J, nm), c, [(0, .006 * sg, -.2, .72, .040, 0)], .012)


# ------------------------------------------------------------------ BODEN
def beard3(S, o, H, col, r0=.352, long=1.0, tuft=True):
    """A full beard cut from one block: it climbs from under the lip over the cheeks to the ears, juts at the chin and ends blunt."""
    from . import soft
    A = np.array([-106, -84, -62, -40, -15, 15, 40, 62, 84, 106.0])
    t = np.abs(A)
    at = lambda ys, q: np.interp(t, [15, 40, 62, 84, 106], ys) if q else None
    rs = np.interp(t, [15, 40, 62, 84, 106], [r0 + .018, r0 + .004, r0 - .016, r0 - .022, r0 - .010])
    rows = []
    for ys, k in (((.105, .215, .330, .500, .600), (-.030, -.030, -.024, -.020, -.02)), ((.095, .190, .305, .470, .560), (.045, .050, .048, .034, .018)), ((-.020, .060, .185, .325, .430), (.092, .078, .058, .040, .020)),
                  ((-.165 * long, -.110 * long, .030, .185, .320), (.050, .030, .020, .010, .000)), ((-.150 * long, -.095 * long, .035, .180, .310), (-.06, -.06, -.06, -.06, -.06))):
        r = rs + np.interp(t, [15, 40, 62, 84, 106], k)
        rows.append(np.stack([np.sin(np.radians(A)) * r, at(ys, 1), np.cos(np.radians(A)) * r + .010], 1))
    m = Sculpt()
    m.sheet(np.array(rows) * H + o, col, .016, w=HEAD, ref=o + np.array([0, .1, .02]) * H, inner=dk(col, .3))
    S.add(soft.grade(soft.bevel(m, .0035, 45, .10), .84, 1.10))


def boden4(S, skull, o, H, col):
    """The sheet's head: hair swept back in a few heavy leaves with points standing out behind and over the temples, a forelock like a rolled board, and a beard cut from
    one block, wider than the jaw and round at the bottom, with a moustache over a small stern mouth. Every tip is read off the sheet, in head heights."""
    from . import soft, form
    K = Hair(S, skull, o, H, HEAD)
    c, hi, lo = col, lt(col, .10), dk(col, .12)
    K.cap([(0, 60), (22, 57), (44, 46), (58, 26), (72, 8), (86, -4), (112, -16), (140, -26), (180, -30)], lo, lift=.020, rows=3, seed=8, tones=(0,), w=HEAD)
    mass(S, o, H, [(.17, .22, -.44, -.18), (.32, .33, -.55, -.12), (.48, .385, -.60, -.06), (.62, .405, -.60, .00), (.75, .395, -.55, .10), (.86, .33, -.43, .20), (.925, .20, -.24, .17)], lo)
    for p, w_, q, sd in (([(.02, .93, .00), (.04, .92, -.24), (.03, .80, -.48), (.01, .60, -.74)], (.28, .50, .46, 0), hi, .3),              # behind
                         ([(.10, .90, -.10), (.22, .82, -.34), (.26, .64, -.54), (.22, .43, -.75)], (.26, .44, .40, 0), c, -.3),
                         ([(-.10, .90, -.10), (-.22, .82, -.34), (-.26, .64, -.54), (-.22, .45, -.74)], (.26, .44, .40, 0), c, .3),
                         ([(.02, .72, -.52), (.02, .56, -.61), (.00, .42, -.60), (-.02, .27, -.60)], (.36, .50, .40, 0), lo, -.3),
                         ([(.16, .52, -.54), (.20, .38, -.52), (.18, .26, -.46), (.15, .08, -.44)], (.30, .38, .32, 0), c, .3),
                         ([(-.16, .52, -.54), (-.20, .38, -.52), (-.18, .26, -.46), (-.15, .08, -.44)], (.30, .38, .32, 0), c, -.3),
                         ([(-.04, .90, .14), (-.03, .965, -.06), (-.01, .955, -.28), (.01, .875, -.50)], (.24, .40, .36, 0), c, .3),               # along the crown
                         ([(.13, .87, .16), (.25, .89, .06), (.33, .87, -.08), (.40, .87, -.24)], (.20, .32, .26, 0), hi, .3),
                         ([(-.13, .87, .16), (-.25, .89, .06), (-.33, .87, -.08), (-.40, .87, -.24)], (.20, .32, .26, 0), hi, -.3)):
        K.lock([X(*a) for a in p], list(w_), .070, q, side=sd, n=6)
    for s in (1, -1):          # over the temples and down to the beard
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.20, .86, .20), X(.33, .80, .13), X(.41, .74, .05), X(.535, .685, .00)]), [.20, .30, .26, 0], .055, c, side=.3 * s)
        K.lock(m([X(.27, .80, .18), X(.375, .68, .12), X(.425, .58, .05), X(.475, .46, .02)]), [.22, .28, .24, 0], .050, lo, side=.3 * s)
        K.lock(m([X(.330, .74, .150), X(.372, .60, .125), X(.385, .46, .110), X(.380, .33, .110)]), [.16, .18, .16, .12], .040, c, side=.2 * s, tip=False)
        K.lock(m([X(.15, .85, .235), X(.27, .83, .205), X(.35, .79, .13), X(.415, .885, .06)]), [.14, .22, .20, 0], .050, hi, side=-.3 * s)
    for p, w_, q, sd in (([(.12, .850, .255), (.13, .935, .285), (.12, .985, .170), (.10, .990, .02), (.02, 1.045, -.05)], (.15, .22, .24, .20, 0), c, .3),          # the forelock
                         ([(-.10, .850, .255), (-.11, .935, .280), (-.10, .980, .160), (-.06, .985, .01), (.00, 1.020, -.06)], (.15, .22, .24, .20, 0), hi, -.3),
                         ([(.00, .820, .275), (.01, .910, .310), (.01, .985, .200), (.02, 1.000, .02)], (.13, .22, .24, 0), lo, .3)):
        K.lock([X(*a) for a in p], list(w_), .070, q, side=sd, n=6)
    # the beard: ears to ears, bulging, closed underneath
    A = np.array([-102, -84, -64, -42, -21, 0, 21, 42, 64, 84, 102.0])
    T_ = [0, 21, 42, 64, 84, 102]
    rows = []
    for ys, rs in (((.150, .175, .270, .375, .470, .520), (.425, .425, .392, .378, .372, .355)), ((.105, .120, .210, .315, .400, .450), (.530, .520, .465, .425, .405, .380)),
                   ((.020, .030, .075, .150, .240, .330), (.615, .595, .520, .455, .415, .385)), ((-.090, -.080, -.045, .005, .080, .190), (.600, .580, .490, .425, .390, .365)),
                   ((-.145, -.136, -.105, -.050, .025, .130), (.470, .460, .390, .340, .310, .310)), ((-.120, -.110, -.085, -.035, .040, .140), (.200, .200, .200, .200, .220, .240))):
        t = np.abs(A)
        r = np.interp(t, T_, rs) * (1 + .014 * np.sin(A * .16 + len(rows)))
        rows.append(np.stack([np.sin(np.radians(A)) * r, np.interp(t, T_, ys), np.cos(np.radians(A)) * r], 1))
    m = Sculpt()
    m.sheet(np.array(rows) * H + o, c, .012, w=HEAD, ref=o + np.array([0, .1, .05]) * H, inner=lo)
    S.add(soft.grade(form.planes(m, .07, 3, .7, .8, .03), .84, 1.08))
    for s in (1, -1):
        m_ = (lambda p: p) if s > 0 else mir
        K.lock(m_([X(-.02, .322, .425), X(.12, .310, .420), X(.24, .245, .378), X(.33, .165, .330)]), [.08, .130, .115, 0], .050, hi if s > 0 else c, side=.25 * s)


def boden3(S, skull, o, H, col=lin("#372C2B"), grey=lin("#736C69")):
    """Swept back off a broad brow in a few heavy planes, short at the neck, a streak of grey over each ear, a beard like a block of dark wood."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .12), dk(col, .14)
    pol = lambda a, r, y: X(math.sin(math.radians(a)) * r, y, math.cos(math.radians(a)) * r)
    K.cap([(0, 56), (24, 53), (46, 38), (62, 18), (80, 0), (112, -14), (140, -26), (180, -30)], lo, lift=.040, rows=5, seed=8, tones=(0,))
    for a, y1, wd, q, sd in ((106, .30, .30, c, .3), (140, .20, .42, lo, -.3), (180, .15, .44, c, .2), (220, .20, .42, lo, .3), (254, .30, .30, c, -.3)):
        t = 6 * np.sign(180.5 - a)
        K.lock([pol(a, .43, .78), pol(a, .478, .58), pol(a, .466, .34), pol(a - t, .458, y1)], [wd * .8, wd, wd * .85, wd * .45], .050, q, side=sd, tip=False)
    for p, w_, q, sd in (([(-.045, .870, .372), (-.03, 1.03, .280), (-.02, 1.07, .02), (.00, .98, -.27), (.01, .74, -.50)], (.13, .26, .34, .36, .10), c, .3),
                         ([(.085, .872, .362), (.13, 1.01, .260), (.17, 1.03, .02), (.17, .95, -.26), (.14, .72, -.49)], (.13, .25, .32, .34, .10), hi, -.3),
                         ([(-.165, .855, .325), (-.21, .97, .220), (-.24, .99, .00), (-.22, .90, -.26), (-.17, .68, -.48)], (.13, .25, .30, .32, .10), hi, .3),
                         ([(.195, .835, .305), (.275, .93, .200), (.325, .92, -.02), (.300, .82, -.25), (.24, .62, -.44)], (.13, .24, .28, .28, .10), c, -.3),
                         ([(-.255, .800, .270), (-.325, .89, .160), (-.365, .86, -.05), (-.420, .79, -.26)], (.13, .24, .28, 0), c, .3),
                         ([(.02, .90, .370), (.01, 1.08, .370), (-.07, 1.16, .240), (-.20, 1.175, .06)], (.12, .22, .20, 0), hi, .3),
                         ([(.12, .92, .330), (.17, 1.06, .290), (.21, 1.10, .130), (.25, 1.09, -.05)], (.11, .19, .17, 0), c, -.3),
                         ([(-.12, .97, .200), (-.24, 1.06, .110), (-.35, 1.03, -.05), (-.46, .97, -.20)], (.13, .24, .20, 0), c, -.3)):
        K.lock([X(*a) for a in p], list(w_), .062, q, side=sd, n=6)
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.285, .775, .235), X(.362, .775, .080), X(.392, .690, -.100), X(.400, .56, -.24)]), [.07, .15, .15, 0], .048, grey, side=.2)
        K.lock(m([X(.330, .74, .165), X(.366, .62, .110), X(.374, .48, .090)]), [.16, .19, .17], .040, c, side=.2, tip=False)
    beard3(S, o, H, c)
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.000, .262, .452), X(.095, .252, .458), X(.200, .185, .420), X(.268, .080, .372)]), [.075, .125, .120, 0], .058, lt(c, .12) if s > 0 else lt(c, .06), side=-.3)


# ------------------------------------------------------------------ SILVA
def braid(S, pts, wid, th, col, wf, n, out, tie=None, tail=.12, taper=.66):
    """A plait as the sheet draws it: hearts laid over each other, each of two fat lobes that meet in a groove and run to a point. pts: its line from the top down,
    out: the way it faces, one per point; wid: its width at the top."""
    from . import soft
    P_, out = np.asarray(pts, float), np.asarray(out, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
    at = lambda t: np.array([xf.pchip(list(L / L[-1]), list(P_[:, k]), np.array([min(t, 1.0)]))[0] for k in range(3)]) + max(0, t - 1) * (P_[-1] - P_[-2]) / max(L[-1] - L[-2], 1e-6) * L[-1]
    ou = lambda t: xf.unit(np.array([np.interp(min(t, 1), L / L[-1], out[:, k]) for k in range(3)]))
    kk = lambda t: 1 - (1 - taper) * min(1.0, max(0.0, t)) ** 1.1
    B = Sculpt()
    step = 1.0 / n
    # half of a heart: (across, along, height above the core); the groove in the middle, the shoulder, the point
    H_ = [(0, .10, .60), (.20, -.10, .72), (.42, .04, .66), (.53, .34, .52), (.40, .72, .56), (.17, 1.12, .60), (0, 1.38, .46)]
    ridge = [(.24, .30, 1.08), (.17, .74, 1.00)]
    for i in range(n):
        t = i * step
        k = kk(t + step * .5)
        W, T, l = wid * k, th * k, step * L[-1]
        for s in (1, -1):
            m = Sculpt()

            def q(u, v, h):
                tt = t + step * v * .92
                c = at(tt)
                d = xf.unit(at(min(tt + .03, 1.02)) - at(max(0, tt - .03)))
                o = xf.unit(ou(tt) - d * (ou(tt) @ d))
                return c + np.cross(d, o) * s * u * W + o * h * T
            r = m.add_v([q(*a) for a in H_])
            e = m.add_v([q(*a) for a in ridge])
            bk = m.add_v([q(u * .86, v, -.42) for u, v, _ in H_])
            c = lt(col, .05) if (i + (s > 0)) % 2 else col
            lo = dk(col, .12)
            F = [((r, r + 1, e), c), ((r + 1, r + 2, e), lt(c, .06)), ((r + 2, r + 3, e), c), ((r + 3, e + 1, e), c), ((r + 3, r + 4, e + 1), lo), ((r + 4, r + 5, e + 1), lo), ((r + 5, r + 6, e + 1), lo), ((r + 6, r, e + 1), dk(col, .06)), ((r, e, e + 1), c)]
            for f, cc in F:
                m.add_f(list(f), cc, 1)
            for j in range(6):
                m.add_f([r + j, bk + j, bk + j + 1, r + j + 1], dk(col, .26))
            m.add_f([r + 6, bk + 6, bk, r], dk(col, .30))
            m.add_f([bk + j for j in range(7)][::-1], dk(col, .22))
            m._outward(0)
            B.add(m)
    B.w = [wf(v) for v in B.v]
    S.add(B)
    e, d, o = at(1.0), xf.unit(P_[-1] - P_[-2]), ou(1)
    o = xf.unit(o - d * (o @ d))
    k = wid * kk(1)
    M = xf.frame_yz(-d, o)
    ring = lambda y, a, b: oval(y, a, b, b, 8, ph=.5) @ M.T + e
    if tie is not None:
        m = Sculpt()
        m.shell([ring(.012, k * .30, k * .26), ring(.010, k * .38, k * .34), ring(-.024, k * .38, k * .34), ring(-.026, k * .28, k * .24)], tie, wf, True, True)
        S.add(m)
    m = Sculpt()
    m.shell([ring(-.020, k * .24, k * .22), ring(-.024 - tail * .34, k * .52, k * .40), ring(-.024 - tail * .66, k * .44, k * .34), ring(-.024 - tail, k * .05, k * .05)], lambda i, j: lt(col, .06) if (i + j) % 3 == 0 else (col if j % 2 else dk(col, .08)), wf, True, True)
    S.add(m)


def silva4(S, skull, o, H, col):
    """The sheet's head: silver hair parted a little to her left of the middle, two broad leaves over the temples, the rest drawn back in long planes to the plaits. Returns nothing;
    the plaits are set on by the caller. Read off the sheet, in head heights."""
    from . import soft, form
    K = Hair(S, skull, o, H, HEAD)
    c, hi, lo = col, lt(col, .06), dk(col, .09)
    K.cap([(0, 62), (22, 56), (46, 40), (62, 18), (78, 2), (92, -8), (116, -18), (145, -26), (180, -30)], lo, lift=.024, rows=3, seed=8, tones=(0,), w=HEAD)
    mass(S, o, H, [(-.02, .28, -.66, -.36), (.10, .39, -.76, -.28), (.25, .465, -.85, -.18), (.42, .500, -.875, -.09), (.60, .525, -.84, .00), (.77, .505, -.74, .10), (.92, .42, -.57, .22), (1.03, .27, -.38, .22), (1.085, .12, -.22, .10)], c, n=14, lo=.90)
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        # drawn back from the crown in long planes that meet over the plait
        K.lock(m([X(.03, 1.03, -.02), X(.22, .99, -.34), X(.30, .75, -.70), X(.10, .42, -.89), X(.00, .24, -.86)]), [.14, .32, .38, .26, 0], .050, hi if s > 0 else c, side=.25 * s, n=7)
        K.lock(m([X(.14, 1.00, .10), X(.40, .88, -.18), X(.50, .62, -.48), X(.30, .30, -.80), X(.03, .12, -.80)]), [.16, .34, .40, .30, 0], .050, c if s > 0 else hi, side=.25 * s, n=7)
        K.lock(m([X(.34, .84, .14), X(.50, .62, -.05), X(.50, .38, -.40), X(.30, .12, -.70), X(.05, .00, -.72)]), [.18, .32, .36, .28, 0], .048, lo, side=.25 * s, n=7)
    for p, w_, q, sd in (([(.05, 1.04, .10), (-.05, 1.00, .335), (-.21, .85, .440), (-.375, .68, .355), (-.525, .545, .11)], (.16, .30, .33, .26, 0), hi, .3),
                         ([(.02, 1.05, .10), (.09, 1.01, .325), (.22, .86, .425), (.365, .67, .345), (.505, .500, .10)], (.14, .24, .27, .23, 0), c, -.3)):
        K.lock([X(*a) for a in p], list(w_), .060, q, side=sd, n=7)
    K.lock([X(-.335, .62, .225), X(-.372, .42, .235), X(-.365, .22, .225), X(-.320, .02, .215)], [.09, .11, .08, 0], .034, c, side=.2)          # the loose strand before her right ear


def silva(S, skull, o, H, col, knot=(-.10, .30, -.475)):
    """Silver hair parted on her left, swept back over the ears in broad planes and gathered low behind; long loose pieces at the temples."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .16), dk(col, .20)
    swept(K, c, hi, lo, knot)
    # loose at the temples: her left long, the right one shorter and finer
    K.lock([X(.090, .930, .285), X(.205, .850, .325), X(.300, .660, .270), X(.355, .420, .215), X(.385, .200, .215), X(.345, .010, .240)], [.07, .13, .13, .11, .08, 0], .032, hi, side=-.4, n=8)
    K.lock([X(-.110, .905, .315), X(-.255, .760, .285), X(-.325, .560, .205), X(-.350, .330, .175), X(-.325, .130, .195)], [.06, .11, .11, .08, 0], .030, c, side=.4, n=7)
    return o + np.array(knot) * H


def swept(K, c, hi, lo, knot):
    """Long hair from a parting on the left, back over the ears to a knot at the neck."""
    kx, ky, kz = knot
    # what shows between the big planes
    K.cap([(0, 52), (24, 48), (48, 33), (66, 12), (88, 2), (112, -14), (140, -27), (180, -31)], dk(c, .12), lift=.018, rows=4, seed=4, tones=(0, .06, -.08))
    # planes from the parting (x = .07) over the skull to the knot; the first of each side lies on the brow and turns back over the ear
    P0 = [(.075, .935, .270), (.080, 1.010, .130), (.075, 1.055, -.020), (.060, 1.060, -.180)]
    left = [[(.215, .845, .300), (.345, .640, .090), (.300, .440, -.260)],
            [(.265, .935, .150), (.385, .715, -.060), (.270, .485, -.390)],
            [(.265, .995, -.050), (.365, .790, -.230), (.170, .520, -.480)],
            [(.200, 1.015, -.230), (.240, .830, -.420), (.060, .540, -.535)]]
    right = [[(-.115, .885, .325), (-.300, .680, .205), (-.365, .555, -.020), (-.300, .410, -.280)],
             [(-.150, .985, .160), (-.355, .770, .030), (-.375, .585, -.210), (-.250, .420, -.420)],
             [(-.150, 1.050, -.030), (-.345, .860, -.140), (-.330, .610, -.370), (-.170, .430, -.505)],
             [(-.110, 1.060, -.200), (-.235, .905, -.360), (-.200, .640, -.520), (-.100, .450, -.560)]]
    for i, q in enumerate(left):
        K.lock([X(*P0[i])] + [X(*p) for p in q] + [X(kx * .7, ky + .09, kz + .02)], [.15, .25, .27, .22, .12], .050, (hi, c, lt(c, .07), dk(c, .06))[i], side=(-.4, .3, -.2, .3)[i], n=7)
    for i, q in enumerate(right):
        K.lock([X(*P0[i])] + [X(*p) for p in q] + [X(kx, ky + .07, kz + .01)], [.15, .26, .27, .22, .12], .055, (c, hi, dk(c, .05), lt(c, .10))[i], side=(.4, -.3, .3, -.2)[i], n=8)
    K.lock([X(.045, 1.045, -.090), X(.035, .985, -.330), X(-.020, .800, -.515), X(-.060, .560, -.565), X(kx, ky + .06, kz - .02)], [.16, .26, .27, .24, .14], .055, c, side=.2, n=7)




# ------------------------------------------------------------------ ELI
def eli(S, skull, o, H, col=lin("#2D2628")):
    """Dark and uncombed: everything falls from one parting on his left, the fringe across the brow to the other side; ragged points all round."""
    K = Hair(S, skull, o, H, ends(o, H, .55, .10, .30))
    c, hi, lo = col, lt(col, .24), dk(col, .16)
    K.cap([(0, 48), (26, 46), (50, 30), (70, 8), (84, -4), (112, -20), (140, -33), (180, -36)], lo, lift=.030, rows=4, seed=6, tones=(0, .08, -.08))
    # short at the neck and round the ears
    for a, y0, y1, r1, wd, q in ((86, .74, .30, .47, .22, 0), (112, .70, .14, .51, .25, 1), (140, .66, .06, .53, .26, 2), (170, .66, .03, .55, .27, 0), (200, .66, .06, .54, .26, 1), (226, .68, .09, .53, .26, 2), (252, .70, .16, .51, .25, 0), (276, .74, .30, .47, .22, 1)):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        K.lock([X(s * .35, y0 + .06, k * .44), X(s * .395, y0 * .62 + y1 * .38, k * .515), X(s * .40, y0 * .25 + y1 * .75, k * .50), X(s * r1, y1, k * r1 * 1.02)], [wd * .7, wd, wd * .8, 0], .060, (c, hi, lo)[q], side=.3 if q else -.3)
    # the crown: big planes blown back and out, their tips stand off
    for p, w_, q in (([(.06, 1.02, .16), (.22, 1.09, .02), (.36, .97, -.12), (.47, .80, -.20)], (.16, .30, .26, 0), 1), ([(.06, 1.03, .10), (.17, 1.12, -.12), (.28, 1.00, -.36), (.38, .80, -.55)], (.16, .32, .28, 0), 0),
                     ([(.04, 1.03, .06), (.02, 1.14, -.16), (.05, 1.02, -.44), (.02, .78, -.63)], (.18, .34, .30, 0), 1), ([(.02, 1.03, .08), (-.16, 1.14, -.10), (-.27, 1.02, -.34), (-.37, .82, -.55)], (.18, .32, .28, 0), 2),
                     ([(.02, 1.02, .14), (-.20, 1.13, .02), (-.36, 1.00, -.14), (-.52, .86, -.24)], (.18, .30, .26, 0), 0), ([(.03, 1.02, .20), (-.19, 1.09, .15), (-.37, .94, .06), (-.53, .74, .04)], (.18, .28, .25, 0), 1),
                     ([(.16, .98, -.30), (.27, .86, -.46), (.30, .66, -.57), (.34, .46, -.64)], (.16, .28, .24, 0), 2), ([(-.14, .98, -.32), (-.24, .84, -.49), (-.27, .64, -.58), (-.33, .46, -.64)], (.16, .28, .24, 0), 1),
                     ([(.0, .98, -.40), (.02, .82, -.57), (.0, .60, -.61), (-.03, .40, -.65)], (.18, .30, .26, 0), 0), ([(-.02, 1.06, .02), (-.08, 1.20, -.06), (-.17, 1.22, -.20), (-.24, 1.16, -.34)], (.12, .20, .16, 0), 1)):
        K.lock([X(*a) for a in p], list(w_), .075, (c, hi, lo)[q], side=.3 if q == 1 else -.3)
    # the fringe, from the parting across the brow
    for p, w_, q in (([(.13, .97, .22), (.09, 1.02, .34), (-.03, .86, .445), (-.135, .665, .425)], (.12, .24, .24, 0), 1), ([(.13, .98, .20), (.06, 1.05, .30), (-.12, .90, .405), (-.265, .640, .345)], (.12, .25, .25, 0), 0),
                     ([(.12, .99, .18), (.00, 1.08, .24), (-.22, .92, .310), (-.365, .600, .235)], (.12, .25, .24, 0), 2), ([(.12, .96, .24), (.15, .98, .35), (.115, .83, .445), (.045, .700, .440)], (.10, .20, .19, 0), 0),
                     ([(.14, .98, .20), (.23, .98, .27), (.300, .80, .270), (.310, .585, .270)], (.12, .23, .22, 0), 1), ([(.15, .98, .14), (.30, .94, .12), (.385, .74, .10), (.450, .58, .10)], (.12, .25, .24, 0), 0)):
        K.lock([X(*a) for a in p], list(w_), .055, (c, hi, lo)[q], side=.35 if p[-1][0] < 0 else -.35, n=6)
    for s in (1, -1):          # before the ears
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.325, .74, .175), X(.350, .58, .130), X(.352, .42, .115), X(.330, .22 if s > 0 else .26, .150)]), [.16, .19, .14, 0], .045, lo if s > 0 else c, side=.2)


# ------------------------------------------------------------------ BODEN
def boden(S, skull, o, H, col=lin("#352A2B"), grey=lin("#77706F")):
    """Swept back off a broad brow, short at the neck, grey over the ears; a beard of a dozen heavy wedges."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .22), dk(col, .16)
    K.cap([(0, 53), (24, 50), (46, 36), (62, 18), (80, 2), (112, -18), (140, -30), (180, -33)], lo, lift=.024, rows=4, seed=8, tones=(0, .08, -.06))
    for a, y0, y1, r1, wd, q in ((100, .64, .22, .46, .24, 1), (128, .62, .12, .49, .27, 0), (156, .60, .08, .515, .28, 2), (184, .60, .06, .52, .28, 1), (212, .60, .09, .51, .28, 0), (240, .62, .14, .49, .26, 2), (262, .64, .24, .46, .24, 1)):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        K.lock([X(s * .36, y0 + .08, k * .44), X(s * .395, y0 * .6 + y1 * .4, k * .50), X(s * .39, y0 * .25 + y1 * .75, k * .49), X(s * r1 * .95, y1, k * r1)], [wd * .7, wd, wd * .8, 0], .055, (c, hi, lo)[q], side=.3 if q else -.3)
    for p, w_, q in (([(.02, .865, .385), (.04, 1.02, .330), (.05, 1.12, .12), (.04, 1.08, -.14), (.02, .90, -.40)], (.13, .24, .28, .28, .10), 1), ([(-.09, .875, .365), (-.13, 1.02, .28), (-.16, 1.09, .06), (-.16, 1.02, -.20), (-.10, .86, -.44)], (.12, .22, .27, .27, .10), 0),
                     ([(.13, .870, .345), (.18, 1.00, .25), (.21, 1.06, .04), (.19, .99, -.22), (.12, .83, -.45)], (.12, .22, .27, .27, .10), 2), ([(-.20, .83, .305), (-.27, .94, .20), (-.31, .97, .00), (-.29, .88, -.24), (-.20, .72, -.45)], (.12, .22, .26, .26, .10), 1),
                     ([(.225, .82, .290), (.295, .92, .18), (.330, .94, -.02), (.300, .86, -.24), (.21, .70, -.45)], (.12, .22, .26, .26, .10), 0), ([(.0, .95, -.34), (.02, .80, -.52), (.0, .60, -.55), (.02, .42, -.57)], (.20, .30, .28, 0), 2),
                     ([(.17, .90, -.36), (.24, .74, -.47), (.25, .56, -.49), (.29, .38, -.52)], (.18, .28, .26, 0), 1), ([(-.17, .90, -.36), (-.24, .74, -.47), (-.26, .56, -.49), (-.29, .40, -.52)], (.18, .28, .26, 0), 0)):
        K.lock([X(*a) for a in p], list(w_), .065, (c, hi, lo)[q], side=.3 if q == 1 else -.3, n=6)
    K.lock([X(.03, .885, .375), X(.02, 1.06, .400), X(-.04, 1.17, .300), X(-.12, 1.21, .16)], [.10, .18, .16, 0], .055, hi, side=.3)          # the tuft that will not lie down
    for s in (1, -1):          # grey over the ears, running into the beard
        m = (lambda p: p) if s > 0 else mir
        K.lock(m([X(.285, .80, .235), X(.360, .81, .080), X(.385, .74, -.100), X(.385, .60, -.24)]), [.08, .15, .16, 0], .050, grey, side=.2)
        K.lock(m([X(.335, .70, .175), X(.372, .54, .105), X(.385, .36, .110), X(.360, .16, .150)]), [.14, .18, .19, .13], .050, dk(c, .05), side=.2, tip=False)
    whiskers(S, K, o, H, c, lo, hi)


def whiskers(S, K, o, H, c, lo, hi, L=1.0, W=1.0, point=0.0, fwd=0.0):
    """A beard of heavy wedges. L: length, W: width, point: how much it runs together towards the end, fwd: how far it juts out."""
    def f(p):
        x, y, z = p[-3:]
        t = max(0.0, .30 - y)
        return X(x * (1 + (W - 1) * min(1, t * 4 + .3)) * (1 - point * min(1, t * 1.7)), y if y > .30 else .30 - t * L, z + fwd * min(1, t * 2))
    loc = K.lock
    lock = lambda path, *a_, **k_: loc([f(p) for p in path], *a_, **k_)
    # the beard: a dark body under the jaw, then wedges from the cheeks down to a blunt end
    b = []
    for y, rx, zf in ((.20, .335, .330), (.06, .325, .375), (-.08, .255, .370), (-.17, .130, .300)):
        _, rx, y, zf = f((rx, y, zf))
        a = np.radians(np.linspace(-105, 105, 9))
        b.append(np.stack([np.sin(a) * rx, np.full(9, y), np.where(np.cos(a) > 0, np.cos(a) ** .8 * zf if False else np.abs(np.cos(a)) ** .8 * zf, np.cos(a) * .10)], 1) * H + o)
    S.sheet(np.array(b), lo, .02, w=HEAD, ref=o + np.array([0, .1, .02]) * H, inner=dk(lo, .3))
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        A, B_ = (hi, c) if s > 0 else (c, lt(c, .12))
        lock(m([X(.355, .38, .130), X(.372, .20, .175), X(.335, .03, .225), X(.255, -.105, .245)]), [.17, .22, .21, .06], .065, B_, side=.2, tip=False)
        lock(m([X(.300, .285, .260), X(.320, .13, .310), X(.258, -.030, .355), X(.150, -.175, .310)]), [.14, .24, .26, .10], .070, A, side=-.3)
        lock(m([X(.180, .150, .375), X(.185, .03, .425), X(.130, -.105, .425), X(.060, -.225, .335)]), [.14, .23, .24, .08], .070, B_, side=.3)
        # moustache
        lock(m([X(.006, .262, .445), X(.095, .248, .455), X(.200, .180, .405), X(.262, .070, .365)]), [.055, .105, .105, 0], .060, lt(c, .16) if s > 0 else lt(c, .08), side=-.3)
    lock([X(.0, .118, .385), X(.010, .01, .445), X(-.005, -.120, .440), X(.0, -.250, .335)], [.12, .19, .20, .05], .055, lt(c, .10), side=.3)


def plait(S, pts, wid, th, col, wf, n=8, taper=.62, tie=None, out=None, tail=.10):
    """A thick plait that can be read from across a clearing: fat lobes that lean in from either side in turn, each a cut stone of three planes, over a dark
    core. pts: its line; out: which way it faces, one per point."""
    P_ = np.asarray(pts, float)
    out = np.asarray(out, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
    tt = np.linspace(0, 1, 41)
    C_ = np.stack([xf.pchip(list(L / L[-1]), list(P_[:, k]), tt) for k in range(3)], -1)
    at = lambda t: np.array([np.interp(t, tt, C_[:, k]) for k in range(3)]) + max(0, t - 1) * L[-1] * xf.unit(C_[-1] - C_[-2])
    ou = lambda t: xf.unit(np.array([np.interp(min(t, 1), L / L[-1], out[:, k]) for k in range(3)]))
    kk = lambda t: 1 - (1 - taper) * max(0, t) ** 1.3
    s0 = S.mark()
    S.pole([at(t) for t in np.linspace(0, .97, 9)], [wid * .19 * kk(t) for t in np.linspace(0, .97, 9)], dk(col, .45), 5)
    S.weigh(s0, wf)
    step = 1.0 / (n + .6)
    for i in range(n):
        s = 1 if i % 2 else -1
        t0 = i * step
        k = kk(t0 + step * .7) * (.74 if i == 0 else 1)
        a, m, b = at(t0 - step * .10), at(t0 + step * .90), at(t0 + step * 2.15)
        d = xf.unit(b - a)
        o = xf.unit(ou(t0 + step * .8) - d * (ou(t0 + step * .8) @ d))
        sd = np.cross(d, o) * s
        W, T = wid * k, th * k
        ln = np.linalg.norm(b - a)
        # outline of a lobe, from the outer shoulder round to the tip under the next one
        ring = [a - sd * W * .20 - d * ln * .02, a + sd * W * .34 + d * ln * .02, m + sd * W * .55 - d * ln * .10, m + sd * W * .42 + d * ln * .24, b - sd * W * .06, m - sd * W * .34 + d * ln * .16, a - sd * W * .40 + d * ln * .16]
        lift = [.16, .34, .38, .26, .02, .30, .22]
        s0 = S.mark()
        f = S.add_v([p + o * T * l for p, l in zip(ring, lift)])
        g = S.add_v([p - o * T * .55 - (p - m) * .12 for p in ring])
        r1 = S.add_v([m + sd * W * .22 - d * ln * .20 + o * T * 1.02, m + sd * W * .04 + d * ln * .16 + o * T * .94])
        q = len(ring)
        c0, c1, c2 = lt(col, .16), col, dk(col, .20)
        for x, cc in (((f, f + 1, r1), c0), ((f + 1, f + 2, r1), c0), ((f + 2, r1 + 1, r1), c1), ((f + 2, f + 3, r1 + 1), c1), ((f + 3, f + 4, r1 + 1), c2), ((f + 4, f + 5, r1 + 1), c1), ((f + 5, r1, r1 + 1), lt(col, .06)), ((f + 5, f + 6, r1), lt(col, .10)), ((f + 6, f, r1), c0)):
            S.add_f(x, cc)
        for j in range(q):
            l = (j + 1) % q
            S.add_f([f + j, g + j, g + l, f + l], dk(col, .30))
        S.add_f([g + j for j in range(q)][::-1], dk(col, .35))
        S._outward(s0)
        S.weigh(s0, wf)
    e, d, o = at(.985), xf.unit(C_[-1] - C_[-3]), ou(1)
    k = wid * kk(1)
    if tie is not None:
        M = xf.frame_yz(-d, xf.unit(o - d * (o @ d)))
        for dy, q in ((.10, 1.0), (-.10, .92)):
            S.block(e - d * k * dy, (k * .80 * q, k * .26, k * .78 * q), tie if dy > 0 else lt(tie, .12), M, k * .07, w=wf)
    sd = np.cross(d, xf.unit(o - d * (o @ d)))
    for u, l, c in ((-.30, .85, dk(col, .1)), (.32, .92, col), (.02, 1.15, lt(col, .12))):          # the tuft
        S.clump([e + d * k * .1, e + d * tail * .45 * l + sd * k * u * .9, e + d * tail * l + sd * k * u * .5], [k * .40, k * .58, 0], [k * .16, k * .30, 0], o, c, wf)


def chain(d, names, tip, soft=.5):
    """Weights along a chain of bones, by the nearest place on its line of joints."""
    P_ = [np.array(d[n], float) for n in names] + [np.array(d[tip], float)]
    n = len(names)

    def f(p):
        best = None
        for i in range(n):
            ab = P_[i + 1] - P_[i]
            u = float(np.clip((p - P_[i]) @ ab / (ab @ ab), 0, 1))
            q = np.linalg.norm(p - P_[i] - ab * u)
            if best is None or q < best[0]:
                best = (q, i + u)
        t = best[1]
        w = {names[0]: 1.0}
        for i in range(1, n):
            k = float(xf.sm(i - soft, i + soft, t))
            if k > 0:
                w = wmix(w, {names[i]: 1.0}, k)
        return w, t
    return f


def silva_plait(S, d, knot, col):
    """From the knot behind her right ear over the shoulder and down on the chest."""
    J = [np.array(d["hair_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["hair_tip"])]
    ch = chain(d, ["hair_1", "hair_2", "hair_3", "hair_4"], "hair_tip")

    def wf(p):
        w, t = ch(p)
        h = float(xf.sm(.40, .02, t))
        return wmix(w, {"head": 1.0}, h) if h > 0 else w
    plait(S, [knot + [.012, .026, .010], J[0]] + J[1:], .118, .056, col, wf, 9, .60, lin("#6E2B22"), [(-.2, .3, -1), (-.55, .45, -.7), (-.75, .55, .35), (-.32, .22, 1), (-.22, .05, 1), (-.15, 0, 1)], tail=.105)


# ------------------------------------------------------------------ the people of the valley
def _round(K, H_, rows, cols, th=.060):
    """Short pieces at the neck and over the ears. rows: (azimuth, top, end, how far out at the end, width, tone)."""
    for a, y0, y1, r1, wd, q in rows:
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        K.lock([X(s * .35, y0 + .06, k * .44), X(s * .395, y0 * .62 + y1 * .38, k * .515), X(s * .40, y0 * .25 + y1 * .75, k * .50), X(s * r1, y1, k * r1 * 1.02)], [wd * .7, wd, wd * .8, 0], th, cols[q], side=.3 if q else -.3)


def ivar(S, skull, o, H, col=lin("#A9A49D")):
    """White, thin over the brow, blown straight back into points; a long beard under a moustache that hides the mouth."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .12), dk(col, .17)
    cs = (c, hi, lo)
    K.cap([(0, 66), (24, 61), (46, 44), (64, 22), (82, 4), (112, -17), (140, -30), (180, -33)], lo, lift=.024, rows=4, seed=5, tones=(0, .08, -.06))
    _round(K, H, ((96, .62, .22, .50, .24, 1), (122, .60, .10, .56, .27, 0), (150, .58, .04, .60, .28, 2), (180, .56, .02, .60, .28, 1), (210, .58, .05, .59, .28, 0), (238, .60, .11, .56, .27, 2), (264, .62, .24, .50, .24, 1)), cs)
    for s in (1, -1):          # wings over the ears, three deep
        m = (lambda p: p) if s > 0 else mir
        e = .03 * s
        K.lock(m([X(.285, .80, .235), X(.370, .74, .080), X(.430, .62 + e, -.140), X(.580, .50 + e, -.340)]), [.10, .22, .24, 0], .060, hi if s > 0 else c, side=.3)
        K.lock(m([X(.235, .90, .230), X(.355, .88, .040), X(.450, .78 - e, -.190), X(.610, .74 - e, -.400)]), [.12, .25, .26, 0], .065, c if s > 0 else hi, side=-.3)
        K.lock(m([X(.170, .965, .200), X(.285, 1.00, .000), X(.385, .92 + e, -.270), X(.500, .90 + e, -.520)]), [.12, .26, .27, 0], .065, lt(c, .06) if s > 0 else dk(c, .05), side=.3)
        K.lock(m([X(.335, .70, .170), X(.372, .54, .105), X(.385, .36, .110), X(.350, .16, .150)]), [.13, .18, .19, .13], .050, c, side=.2, tip=False)
    for p, w_, q in (([(.05, .985, .240), (.10, 1.09, .060), (.12, 1.05, -.230), (.16, 1.00, -.560)], (.14, .28, .29, 0), 1), ([(-.06, .985, .240), (-.11, 1.08, .050), (-.14, 1.03, -.240), (-.20, .97, -.560)], (.14, .28, .29, 0), 0),
                     ([(.0, 1.02, .100), (.0, 1.10, -.130), (-.02, .97, -.420), (-.04, .84, -.690)], (.16, .29, .28, 0), 2), ([(.14, .93, -.340), (.20, .78, -.490), (.24, .62, -.560), (.33, .50, -.680)], (.18, .28, .26, 0), 0),
                     ([(-.14, .93, -.340), (-.21, .78, -.490), (-.25, .60, -.560), (-.34, .46, -.670)], (.18, .28, .26, 0), 1), ([(.0, .88, -.420), (.01, .72, -.560), (.0, .54, -.600), (.02, .36, -.690)], (.20, .30, .27, 0), 1)):
        K.lock([X(*a) for a in p], list(w_), .065, cs[q], side=.3 if q == 1 else -.3, n=6)
    for p, q in (([(.04, .965, .290), (.02, 1.10, .290), (-.05, 1.20, .180), (-.13, 1.25, .040)], 1), ([(-.05, .970, .270), (-.10, 1.10, .240), (-.19, 1.17, .120), (-.29, 1.19, .000)], 0), ([(.09, .965, .260), (.12, 1.08, .240), (.10, 1.17, .110), (.08, 1.22, -.040)], 0)):          # thin tufts that the wind has hold of
        K.lock([X(*a) for a in p], [.10, .16, .13, 0], .045, cs[q], side=.3)
    b = lt(col, .16)
    whiskers(S, K, o, H, b, dk(b, .20), lt(b, .10), L=1.50, W=.94, point=.30, fwd=.015)


def soren(S, skull, o, H, col=lin("#4B4340")):
    """Going thin on top with one tuft left standing; thick at the sides and swept out behind the ears; a broad short beard round a smile."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .20), dk(col, .17)
    cs = (c, hi, lo)
    K.cap([(0, 72), (24, 66), (46, 47), (64, 24), (82, 4), (112, -18), (140, -30), (180, -33)], lo, lift=.022, rows=4, seed=5, tones=(0, .08, -.06))
    _round(K, H, ((98, .62, .20, .53, .26, 1), (124, .60, .10, .57, .28, 0), (152, .58, .05, .58, .28, 2), (180, .56, .03, .58, .28, 1), (208, .58, .06, .58, .28, 0), (236, .60, .11, .57, .28, 2), (262, .62, .21, .53, .26, 1)), cs, .070)
    for s in (1, -1):
        m = (lambda p: p) if s > 0 else mir
        e = .03 * s
        K.lock(m([X(.290, .79, .240), X(.385, .74, .080), X(.450, .62 + e, -.120), X(.575, .52 + e, -.290)]), [.12, .24, .26, 0], .075, c if s > 0 else hi, side=.3)
        K.lock(m([X(.245, .89, .230), X(.365, .90, .040), X(.450, .80 - e, -.180), X(.565, .77 - e, -.380)]), [.13, .26, .28, 0], .075, hi if s > 0 else c, side=-.3)
        K.lock(m([X(.190, .955, .100), X(.300, .97, -.080), X(.360, .86, -.320), X(.420, .76, -.550)]), [.14, .27, .28, 0], .065, dk(c, .06), side=.3)
        K.lock(m([X(.335, .70, .180), X(.380, .54, .110), X(.395, .36, .120), X(.370, .16, .160)]), [.15, .20, .21, .14], .055, c, side=.2, tip=False)
    for p, w_, q in (([(.06, .97, -.180), (.10, .94, -.380), (.12, .76, -.530), (.15, .58, -.640)], (.18, .28, .28, 0), 1), ([(-.08, .97, -.180), (-.12, .92, -.390), (-.14, .72, -.540), (-.18, .54, -.640)], (.18, .28, .28, 0), 0),
                     ([(.0, .86, -.440), (.0, .68, -.560), (.0, .50, -.590), (.01, .34, -.660)], (.20, .30, .27, 0), 2)):
        K.lock([X(*a) for a in p], list(w_), .065, cs[q], side=.3 if q == 1 else -.3, n=6)
    for p, w_, q in (([(.03, .945, .300), (.03, 1.12, .310), (-.03, 1.20, .220), (-.12, 1.21, .100)], .18, 1), ([(-.06, .945, .290), (-.11, 1.09, .290), (-.19, 1.14, .190), (-.29, 1.13, .080)], .17, 0), ([(.11, .940, .280), (.15, 1.08, .280), (.15, 1.18, .170), (.10, 1.24, .040)], .17, 0),
                     ([(.18, .915, .250), (.25, 1.02, .230), (.29, 1.09, .110), (.31, 1.12, -.030)], .16, 2), ([(.02, .98, .200), (.02, 1.10, .160), (-.02, 1.15, .020), (-.08, 1.13, -.130)], .18, 2)):
        K.lock([X(*a) for a in p], [.10, w_, w_ * .8, 0], .060, cs[q], side=.3)
    whiskers(S, K, o, H, c, lo, hi, L=1.02, W=1.10, point=.0, fwd=.012)


def mira(S, skull, o, H, col=lin("#33272A"), knot=(-.13, .26, -.450)):
    """Dark brown and half undone by the wind: long pieces fall from the parting past both eyes, the mass is caught low behind for the plait."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .26), dk(col, .16)
    swept(K, c, hi, lo, knot)
    for p, w_, q in (([(.085, .945, .290), (.175, .935, .345), (.285, .740, .345), (.330, .520, .290), (.300, .330, .310)], (.10, .20, .20, .15, 0), 1), ([(.095, .985, .230), (.260, .950, .230), (.385, .730, .200), (.430, .480, .170), (.500, .300, .190)], (.12, .24, .23, .16, 0), 0),
                     ([(.090, 1.015, .120), (.290, .980, .060), (.440, .800, .020), (.560, .660, .000)], (.12, .25, .22, 0), 1), ([(-.020, .945, .320), (-.130, .930, .370), (-.255, .740, .355), (-.330, .530, .280), (-.330, .350, .280)], (.10, .20, .20, .15, 0), 0),
                     ([(-.040, .985, .260), (-.230, .960, .250), (-.375, .740, .215), (-.425, .500, .180), (-.480, .270, .200)], (.12, .24, .24, .17, 0), 1), ([(-.050, 1.020, .130), (-.270, 1.000, .080), (-.450, .820, .040), (-.590, .640, .030)], (.12, .25, .23, 0), 2),
                     ([(-.060, 1.040, -.020), (-.270, 1.030, -.140), (-.450, .860, -.260), (-.600, .720, -.330)], (.12, .26, .24, 0), 0), ([(.090, 1.040, -.020), (.260, 1.030, -.150), (.410, .880, -.290), (.530, .780, -.400)], (.12, .26, .24, 0), 2),
                     ([(.030, 1.050, .060), (.000, 1.105, -.060), (-.080, 1.090, -.240), (-.190, 1.040, -.420)], (.14, .26, .23, 0), 1), ([(-.070, .980, .280), (-.100, .960, .370), (-.105, .820, .440), (-.060, .690, .440)], (.07, .12, .10, 0), 1)):
        K.lock([X(*a) for a in p], list(w_), .055, (c, hi, lo)[q], side=.3 if q == 1 else -.3, n=7 if len(p) > 4 else 6)
    # short ends left out at the neck
    _round(K, H, ((108, .42, .10, .50, .20, 0), (136, .40, .02, .56, .22, 1), (164, .38, -.03, .58, .22, 0), (232, .40, .04, .56, .22, 2), (256, .42, .12, .50, .20, 1)), (c, hi, lo), .050)
    return o + np.array(knot) * H


def aksel(S, skull, o, H, col=lin("#5E3124"), knot=(0.0, .77, -.590)):
    """Red-brown, tied up in a knot high behind that bursts into points; a fringe swept to one side and ends that have come loose at the ears."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .20), dk(col, .18)
    cs = (c, hi, lo)
    kx, ky, kz = knot
    K.cap([(0, 52), (24, 48), (48, 33), (66, 12), (88, 0), (112, -16), (140, -28), (180, -32)], lo, lift=.018, rows=4, seed=4, tones=(0, .06, -.08))
    # drawn up from the neck and back from the face to the knot
    for a, e, q in ((70, 18, 1), (92, 0, 0), (114, -17, 2), (138, -28, 1), (164, -32, 0), (192, -32, 2), (218, -29, 1), (244, -18, 0), (268, 0, 2), (290, 18, 1)):
        t = 180 + (a - 180) * .50
        K.lock([(a, e, .006), (180 + (a - 180) * .80, e * .55 + 9, .060), (t, e * .20 + 19, .070), X(kx + math.sin(math.radians(t)) * .10, ky - .02 - .06 * abs(math.cos(math.radians(t))), kz + .08)], [.15, .25, .23, .12], .050, cs[q], side=.3 if q == 1 else -.3, n=6)
    for p, q in (([(.08, .95, .28), (.19, 1.01, .10), (.24, .99, -.20), (.10, .87, -.49)], 1), ([(.02, .99, .22), (.03, 1.09, .02), (.03, 1.06, -.24), (.02, .90, -.52)], 0), ([(-.05, .97, .26), (-.16, 1.04, .08), (-.21, 1.01, -.20), (-.09, .88, -.50)], 2), ([(.18, .90, .24), (.31, .89, .05), (.33, .84, -.22), (.12, .82, -.48)], 0), ([(-.18, .90, .26), (-.31, .90, .05), (-.33, .84, -.22), (-.12, .82, -.48)], 1)):
        K.lock([X(*a) for a in p], [.14, .26, .27, .12], .055, cs[q], side=.3 if q == 1 else -.3, n=7)
    kn = np.array(knot)
    kw = {"head": .85, "hair_1": .15}
    for i in range(6):          # the knot: six fat turns round its middle
        a = math.radians(60 * i + 15)
        d = np.array([math.cos(a), math.sin(a), 0])
        q = np.array([-d[1], d[0], 0])
        K.lock([X(*(kn + d * .13 - q * .16 + [0, 0, .03])), X(*(kn + d * .20 + [0, 0, -.04])), X(*(kn + d * .12 + q * .15 + [0, 0, -.13]))], [.14, .24, .10], .090, cs[i % 3], out=d + [0, 0, -.5], w=kw, tip=False)
    for (x, y, z), l, q in (((.62, .55, -.35), .36, 1), ((-.70, .45, -.40), .40, 0), ((.10, .85, -.45), .34, 1), ((-.30, .80, -.40), .36, 2), ((.85, -.10, -.35), .36, 0), ((-.90, -.15, -.35), .42, 1), ((.45, -.60, -.55), .36, 2), ((-.45, -.55, -.60), .38, 0), ((0, .1, -1), .34, 1)):          # and its loose ends
        d = xf.unit(np.array([x, y, z]))
        K.lock([X(*(kn + d * .10)), X(*(kn + d * (.12 + l * .5) + [0, .02, 0])), X(*(kn + d * (.12 + l) + [0, -.03, 0]))], [.13, .15, 0], .055, cs[q], out=np.cross(d, [d[1], -d[0], .3]), w=kw)
    for p, w_, q in (([(.10, .97, .23), (.07, 1.03, .34), (-.06, .87, .440), (-.180, .690, .410)], (.11, .22, .22, 0), 1), ([(.10, .98, .20), (.03, 1.05, .30), (-.17, .90, .385), (-.330, .640, .320)], (.11, .24, .24, 0), 0), ([(.09, .99, .18), (-.04, 1.06, .23), (-.27, .90, .290), (-.430, .580, .250)], (.11, .24, .23, 0), 2),
                     ([(.12, .97, .22), (.17, .99, .32), (.215, .84, .385), (.215, .690, .400)], (.10, .19, .17, 0), 1), ([(.13, .98, .18), (.26, .96, .25), (.350, .78, .250), (.410, .580, .260)], (.11, .22, .21, 0), 0),
                     ([(.30, .74, .200), (.365, .58, .170), (.385, .40, .160), (.455, .22, .200)], (.10, .15, .13, 0), 1), ([(-.31, .74, .200), (-.375, .56, .165), (-.405, .36, .160), (-.500, .16, .190)], (.11, .17, .15, 0), 1), ([(-.02, 1.03, .12), (-.12, 1.08, .06), (-.26, 1.04, -.06), (-.40, 1.00, -.17)], (.12, .22, .19, 0), 1)):
        K.lock([X(*a) for a in p], list(w_), .050, cs[q], side=.35 if p[-1][0] < 0 else -.35, n=6)
    _round(K, H, ((128, .34, .04, .50, .15, 0), (176, .30, -.05, .54, .15, 1), (226, .34, .02, .51, .16, 2)), cs, .040)


def runa(S, skull, o, H, col=lin("#2A2326")):
    """What shows under the hood: a ragged fringe over the eyes and long pieces beside the cheeks."""
    K = Hair(S, skull, o, H)
    c, hi, lo = col, lt(col, .24), dk(col, .16)
    K.cap([(0, 50), (26, 46), (50, 30), (70, 8), (84, -4), (112, -16), (150, -24), (180, -26)], lo, lift=.020, rows=3, seed=6, tones=(0, .08, -.08))
    for p, w_, q in (([(.05, .97, .24), (.05, 1.00, .36), (.010, .82, .440), (-.045, .575, .450)], (.10, .19, .17, 0), 1), ([(.05, .97, .22), (-.02, 1.01, .34), (-.130, .84, .425), (-.215, .610, .405)], (.10, .21, .20, 0), 0), ([(.05, .98, .20), (-.08, 1.02, .28), (-.265, .82, .335), (-.350, .500, .290)], (.10, .22, .22, 0), 2),
                     ([(.07, .97, .24), (.12, 1.00, .34), (.140, .84, .430), (.125, .620, .435)], (.10, .19, .18, 0), 0), ([(.07, .98, .20), (.18, .98, .29), (.285, .80, .330), (.330, .520, .300)], (.10, .22, .21, 0), 1), ([(-.27, .82, .22), (-.365, .62, .210), (-.390, .36, .210), (-.440, .080, .270)], (.13, .22, .20, 0), 1),
                     ([(.27, .82, .22), (.365, .62, .200), (.385, .38, .195), (.420, .120, .260)], (.13, .22, .19, 0), 0), ([(-.31, .70, .16), (-.385, .46, .130), (-.390, .20, .140), (-.400, -.06, .190)], (.14, .21, .18, 0), 2), ([(.31, .70, .16), (.385, .46, .120), (.385, .22, .130), (.385, -.02, .180)], (.14, .21, .18, 0), 2)):
        K.lock([X(*a) for a in p], list(w_), .050, (c, hi, lo)[q], side=.35 if p[-1][0] < 0 else -.35, n=6)


# ------------------------------------------------------------------ hair that streams
def loose(S, joints, w, col, locks, th=.026, out=(0, .35, -1)):
    """Long loose hair along a chain: a few broad clumps side by side that part towards their ends. locks: [(side offset at the root, at the end, start 0..1,
    length 0..1+, width, tone -1..1)]."""
    J = [np.asarray(p, float) for p in joints]
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(J[:-1], J[1:])])])
    L /= L[-1]
    at = lambda t: np.array([np.interp(t, L, [p[k] for p in J]) for k in range(3)]) + max(0, t - 1) * (J[-1] - J[-2]) * 2
    out = np.asarray(out, float)
    for a, b, t0, t1, wd, q in locks:
        pts, W, T = [], [], []
        for i, u in enumerate((0, .22, .48, .76, 1.0)):
            t = t0 + (t1 - t0) * u
            d = xf.unit(at(t + .02) - at(t - .02))
            o = xf.unit(out - d * (out @ d))
            s = np.cross(d, o)
            pts.append(at(t) + s * (a + (b - a) * u ** 1.4) + o * (.006 * math.sin(u * 7 + a * 90) + abs(q) * .004))
            W.append(wd * (.62, 1.0, 1.02, .72, 0)[i])
            T.append(th * (.6, 1.0, 1.0, .7, 0)[i])
        S.clump(pts, W, T, out, lt(col, .15 * q) if q > 0 else dk(col, -.18 * q), w)
