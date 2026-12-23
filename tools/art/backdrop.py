"""backdrop.glb: layered massifs, one faceted hero mountain off-centre, far lights. Sunlight and haze are painted into COLOR_0 (unlit)."""
import math
import random
import numpy as np
from wo import palette as P, light
from wo.glb import Glb
from wo.noise import fbm, value, sstep
import terrain as T

LIT = P.lin("#FFE0D0")
LIT_GOLD = P.lin("#F9BFA6")
SHADE = P.lin("#939BCF")
SHADE_DEEP = P.lin("#6D7AB9")
ROCK_LIT = P.lin("#C08F92")
ROCK_SHADE = P.lin("#48538A")
ROCK_DEEP = P.lin("#36406E")
HAZE = P.lin("#B9B8E0")
HAZE_WARM = P.lin("#E8C3D0")
WOODS = P.lin("#5A6C97")
WOODS_FAR = P.lin("#8590BD")
SUN = -light.AZIMUTH_LEFT_OF_NORTH


def jag(line, rnd, step=62, amp=.050):
    """A ridge line broken into teeth: every step a notch or a tower, never a smooth curve."""
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(np.hypot(*(b - a)[:2]) / step))
        for i in range(1, n + 1):
            p = a + (b - a) * i / n
            if i < n:
                p = p + [rnd.uniform(-14, 14), rnd.uniform(-14, 14), (rnd.uniform(.3, 1) if i % 2 else -rnd.uniform(.5, 1)) * amp * p[2]]
            out.append(tuple(p))
    return out


def field(S, D, ribs, steep, gentle, wall):
    """Height = max over ribs of a rock wall that eases into a snow slope; the planes meet in sharp aretes and couloirs."""
    h = np.full(S.shape, -80.0)
    for line, k in ribs:
        for a, b in zip(line, line[1:]):
            a, b = np.array(a, float), np.array(b, float)
            e = (b - a)[:2]
            t = np.clip(((S - a[0]) * e[0] + (D - a[1]) * e[1]) / (e @ e + 1e-9), 0, 1)
            d = np.hypot(S - a[0] - t * e[0], D - a[1] - t * e[1])
            y = a[2] + (b[2] - a[2]) * t
            w = wall * (.55 + .45 * np.clip(y / 500, 0, 1))
            h = np.maximum(h, y - k * (steep * np.minimum(d, w) + gentle * np.maximum(d - w, 0)))
    return h


def colour(pos, nrm, bear, top, seed):
    """Per face: snow or rock, sun or shade. The valley is in shadow already, only the upper third still has the sun."""
    # the mountain nearest the sun would be a black silhouette: light it from the side it leans to
    off = (bear - SUN + 180) % 360 - 180
    az = SUN if abs(off) > 74 else bear - 74 * (1 if off >= 0 else -1)
    s = light.to_sun(-az, 20)
    c = pos.mean(1)
    l = nrm @ s
    up = nrm[:, 1]
    y = c[:, 1] / top
    n = value(c[:, 0] * .8 + c[:, 1] * .6, c[:, 2] * .8 - c[:, 1] * .6, 95, seed)
    k = (sstep(.06, .26, l) * sstep(.30, .56, y + .10 * n))[:, None]
    gold = sstep(.95, .45, y)[:, None]
    lit = LIT * (1 - .6 * gold) + LIT_GOLD * .6 * gold
    deep = np.clip(.45 - .9 * l, 0, 1)[:, None]
    snow = (SHADE * (1 - deep) + SHADE_DEEP * deep) * (1 - k) + lit * k
    rock = (ROCK_SHADE * (1 - deep) + ROCK_DEEP * deep) * (1 - k) + ROCK_LIT * k
    # snow lies on everything that the wind lets it; the shaded walls are bare
    rk = (sstep(.655, .60, up + .20 * n + .10 * k[:, 0]) * (1 - .35 * k[:, 0]))[:, None]
    out = np.repeat((snow * (1 - rk) + rock * rk)[:, None, :], 3, 1)
    yy = pos[:, :, 1]
    hz = (.03 + .55 * np.exp(-np.maximum(yy, 0) / (top * .20)))[..., None]
    b = np.arctan2(pos[:, :, 0], -pos[:, :, 2])
    sunward = (.5 + .5 * np.cos(b - math.radians(SUN)))[..., None] ** 3
    H = HAZE * (1 - .6 * sunward) + HAZE_WARM * .6 * sunward
    return out * (1 - hz) + H * hz


def wrap(bear, R, V, F, paint):
    a = math.radians(bear) + V[:, 0] / R
    r = R - V[:, 2]
    W_ = np.stack([np.sin(a) * r, V[:, 1], -np.cos(a) * r], 1)
    fn = T.face_normals(W_, F)
    if fn[:, 1].mean() < 0:
        F, fn = F[:, ::-1], -fn
    nn = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9)
    # drop faces turned away from everywhere a player can be
    c = W_[F].mean(1)
    away = (nn * (np.array([0, 60, 0]) - c)).sum(1) < -.30 * np.linalg.norm(c, axis=1)
    F, nn = F[~away], nn[~away]
    pos = W_[F]
    return pos.reshape(-1, 3), np.repeat(nn, 3, 0), paint(pos, nn).reshape(-1, 3)


def massif(bear, R, H, spine, seed, tris, res=24, steep=2.0, gentle=1.22, wall=60):
    """spine: (offset along the horizon, depth, height), all as fractions of H. Every summit throws two or three ribs toward the valley."""
    rnd = random.Random(seed)
    p = [(x * H, d * H, h * H) for x, d, h in spine]
    ribs = [(jag(p, rnd), 1.0)]
    for i, (x, d, h) in enumerate(p[1:-1], 1):
        peak = h > p[i - 1][2] and h > p[i + 1][2]
        for dx in ((-.86, -.22, .34, .92) if peak else (rnd.uniform(-.5, .5),)):
            dx += rnd.uniform(-.1, .1)
            L = h * (1.30 if peak else 1.05)
            line = [(x, d, h), (x + dx * L * .26, d + L * .20, h * .72), (x + dx * L * .55, d + L * .48, h * .43), (x + dx * L * 1.0, d + L * .95, h * .12)]
            ribs.append((jag(line, rnd, 78, .06), 1.0))
            if peak:
                a = line[1]                      # a rib splits once more
                q = (1 if dx > 0 else -1) * rnd.choice((-1, 1, 1)) * L
                ribs.append((jag([a, (a[0] + q * .17, a[1] + L * .17, a[2] * .70), (a[0] + q * .40, a[1] + L * .44, a[2] * .26)], rnd, 78, .05), 1.05))
    xs = [q[0] for r in ribs for q in r[0]]
    ax = np.arange(min(xs) - 260, max(xs) + 260 + res, res)
    ad = np.arange(-150, max(q[1] for r in ribs for q in r[0]) + 160, res)

    def hf(S, D):
        return np.maximum(field(S, D, ribs, steep, gentle, wall), -30)
    V, F = T.grid(ax, ad, hf, .30, lambda S, D: hf(S, D) <= -29)
    V, F = T.decimate(V, F, tris)
    return wrap(bear, R, V, F, lambda pos, nn: colour(pos, nn, bear, H, seed))


def woods(bear, R, width, h0, h1, seed, far):
    """A forested ridge that steps down toward the river: a dark plane whose upper edge is tree tops. h0, h1: height at its left and right end."""
    rnd = random.Random(seed)
    n = int(width / 17)
    pos, nrm, col = [], [], []
    base = P.mix(WOODS, WOODS_FAR, far)
    foot = P.mix(base, HAZE, .55)
    X = [(-.5 + i / n) * width for i in range(n + 1)]
    roll = [rnd.uniform(-1, 1) for _ in range(n // 6 + 3)]

    def crest(i):
        u = i / n
        q = i / 6
        k = int(q)
        return (h0 + (h1 - h0) * (u ** 1.25 if h1 < h0 else 1 - (1 - u) ** 1.25)) * (1 + .13 * (roll[k] + (roll[k + 1] - roll[k]) * (q - k)))

    def at(x, y, d=0.0):
        a = math.radians(bear) + x / R
        return [math.sin(a) * (R - d), y, -math.cos(a) * (R - d)]
    N = [-math.sin(math.radians(bear)), 0, math.cos(math.radians(bear))]
    for i in range(n):
        a, b = crest(i), crest(i + 1)
        t = 17 + rnd.uniform(-5, 13)
        tone = P.mix(base, P.SNOW_DEEP, rnd.uniform(0, .10) + (.16 if rnd.random() < .2 else 0))
        A, B, C, D = at(X[i], -20, 90), at(X[i + 1], -20, 90), at(X[i + 1], b), at(X[i], a)
        pos += [A, B, C, A, C, D, at(X[i] - 3, a - 4), at(X[i + 1] + 3, b - 4), at(X[i] + 8.5, (a + b) / 2 + t)]
        nrm += [N] * 9
        col += [foot, foot, tone, foot, tone, tone, tone, tone, tone]
    return np.array(pos), np.array(nrm, float), np.array(col)


def lights():
    """A beacon on the far headland and two lit windows that nobody should be living behind."""
    pos, col = [], []

    def quad(c, w, h, k):
        c = np.array(c, float)
        f = np.array([-c[0], 0, -c[2]])
        f /= np.linalg.norm(f)
        u = np.cross([0, 1, 0], f)
        a, b, c_, d = c - u * w, c + u * w, c + u * w + [0, h, 0], c - u * w + [0, h, 0]
        pos.extend([a, b, c_, a, c_, d])
        col.extend([k] * 6)
    dark = P.lin("#5C6A98")
    from wo import world as W
    for bx, bz in ((250, -905), (-470, -560), (560, 330)):
        y = float(W.outer_height(bx, bz))
        n = np.array([-bx, 0, -bz]) / math.hypot(bx, bz)
        quad((bx, y - 2, bz), 5.5, 8, dark)
        quad((bx + n[0], y + 6, bz + n[2]), 6.4, 2.6, P.SNOW_DEEP)
        quad((bx + n[0] * 2, y + 1.4, bz + n[2] * 2), 1.3, 2.4, P.lin("#FFC46E"))
    bx, bz = 190, -860
    y = float(W.outer_height(bx, bz))
    quad((bx, y - 2, bz), 1.6, 26, dark)
    quad((bx + .5, y + 24, bz + 2), 2.8, 4, P.lin("#FF9A6A"))
    pos = np.array(pos)
    return pos, np.tile([0, 0, 1.0], (len(pos), 1)), np.array(col)


def build(path):
    parts = [
        # the mountain: 25 degrees above the horizon from the lake, seen from everywhere
        massif(9, 2060, 960, [(-1.02, .10, .20), (-.74, .02, .43), (-.56, -.02, .36), (-.36, 0, .66), (-.24, .02, .57), (0, 0, 1.0), (.13, .02, .77), (.25, 0, .85), (.42, .05, .55), (.58, .02, .63), (.82, .08, .33), (1.05, .10, .16)], 5, 2700),
        # its brother beyond the river, beside the sun
        massif(-60, 2000, 650, [(-1.0, .1, .22), (-.66, 0, .58), (-.45, .02, .47), (-.12, 0, .86), (.06, .02, .74), (.20, 0, 1.0), (.42, .04, .56), (.62, .02, .64), (.95, .1, .15)], 12, 900),
        massif(62, 2050, 560, [(-1.1, .1, .20), (-.70, 0, .66), (-.42, .03, .50), (0, 0, 1.0), (.22, .03, .66), (.50, 0, .78), (1.0, .1, .18)], 23, 560),
        massif(-112, 2000, 590, [(-1.0, .1, .20), (-.60, 0, .80), (-.35, .03, .58), (.05, 0, 1.0), (.36, .03, .55), (.62, 0, .66), (1.1, .1, .18)], 31, 520),
        massif(112, 2050, 480, [(-1.2, .1, .20), (-.70, 0, .72), (-.35, .03, .50), (.10, 0, 1.0), (.50, .03, .52), (1.1, .1, .2)], 37, 380),
        massif(166, 2050, 580, [(-1.1, .1, .20), (-.60, 0, .62), (-.30, .03, .52), (.02, 0, 1.0), (.30, .03, .62), (.60, 0, .74), (1.1, .1, .18)], 43, 480),
        massif(-154, 2050, 440, [(-1.2, .1, .22), (-.60, 0, .84), (-.25, .03, .56), (.15, 0, 1.0), (.60, .03, .5), (1.1, .1, .2)], 47, 360),
        # pale teeth at the head of the river valley
        massif(-27, 2260, 330, [(-1.3, 0, .35), (-.80, 0, .78), (-.45, .03, .50), (-.05, 0, 1.0), (.30, .03, .60), (.75, 0, .84), (1.3, 0, .35)], 53, 640, res=22, wall=40),
        # stepped forest ridges, left bank and right bank by turns, down to the river
        woods(-40, 1560, 620, 190, 40, 1, .15), woods(-15, 1640, 560, 40, 175, 2, .28), woods(-37, 1760, 560, 215, 60, 3, .45), woods(-19, 1860, 460, 60, 190, 4, .62),
        lights(),
    ]
    pos = np.concatenate([p[0] for p in parts])
    nrm = np.concatenate([p[1] for p in parts])
    col = np.concatenate([p[2] for p in parts])
    col = np.concatenate([np.clip(col, 0, 1), np.ones((len(col), 1))], 1)
    first, inv = T.weld(pos, nrm, col)
    g = Glb("tools/art/backdrop.py")
    g.node("Backdrop", mesh=g.mesh("Backdrop", pos[first], nrm[first], col[first], inv.reshape(-1, 3), g.material("backdrop_unlit", unlit=True)))
    g.save(path)
    return len(pos) // 3
