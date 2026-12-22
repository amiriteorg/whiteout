"""backdrop.glb: layered massifs, one faceted hero mountain off-centre, far lights. Sunlight and haze are painted into COLOR_0 (unlit)."""
import math
import random
import numpy as np
from wo import palette as P, light
from wo.glb import Glb
from wo.noise import fbm, value, sstep
import terrain as T

LIT = P.lin("#FBDDD3")
LIT_ROSE = P.lin("#F0B6B6")
SHADE = P.lin("#949DD0")
SHADE_DEEP = P.lin("#7B87C0")
ROCK_LIT = P.lin("#BD9BA6")
ROCK_SHADE = P.lin("#6F7AAE")
HAZE = P.lin("#C9C2E3")
HAZE_WARM = P.lin("#E8C3D0")
WOODS = P.lin("#6F86AC")


def ridge_field(S, D, ridges, slope, seed, crag):
    """Height = max over ridge lines of (line height - slope * distance); planes meet in sharp arretes and couloirs."""
    h = np.full(S.shape, -80.0)
    wx = 30 * value(S, D, 170, seed)
    wz = 30 * value(S, D, 170, seed + 1)
    for line, k in ridges:
        for a, b in zip(line, line[1:]):
            a, b = np.array(a, float), np.array(b, float)
            e = (b - a)[:2]
            t = np.clip(((S + wx - a[0]) * e[0] + (D + wz - a[1]) * e[1]) / (e @ e), 0, 1)
            d = np.hypot(S + wx - a[0] - t * e[0], D + wz - a[1] - t * e[1])
            y = a[2] + (b[2] - a[2]) * t
            h = np.maximum(h, y - slope * k * d ** .97)
    return h + crag * (1 - np.abs(value(S, D, 70, seed + 2))) * sstep(-20, 120, h) + crag * .6 * value(S, D, 34, seed + 3)


def colour(pos, nrm, haze0, haze_h, to_cam, seed, wood=0.0):
    """Per-face paint, per-corner haze."""
    s = light.to_sun(60, 26)
    c = pos.mean(1)
    l = nrm @ s
    up = nrm[:, 1]
    k = sstep(.10, .34, l)[:, None]
    rose = sstep(.62, .20, l)[:, None]
    lit = LIT * (1 - .55 * rose) + LIT_ROSE * .55 * rose
    deep = np.clip(.5 - l, 0, 1)[:, None]
    shd = SHADE * (1 - deep) + SHADE_DEEP * deep
    snow = shd * (1 - k) + lit * k
    n = value(c[:, 0] * .9 + c[:, 1] * .5, c[:, 2] * .9 - c[:, 1] * .7, 60, seed)
    rk = sstep(.66, .60, up + .13 * n)[:, None] * (.35 + .65 * sstep(.95, .35, c[:, 1] / max(c[:, 1].max(), 1)))[:, None]
    rock = ROCK_SHADE * (1 - k) + ROCK_LIT * k
    col = snow * (1 - rk) + rock * rk
    out = np.repeat(col[:, None, :], 3, 1)
    y = pos[:, :, 1]
    if wood > 0:
        w = (wood * (1 - sstep(30, 85, y + 26 * value(pos[:, :, 0], pos[:, :, 2], 60, seed + 5))))[..., None]
        out = out * (1 - w) + WOODS * w
    hz = (haze0 + (1 - haze0) * np.exp(-np.maximum(y, 0) / haze_h) * .92)[..., None]
    b = np.arctan2(pos[:, :, 0], -pos[:, :, 2])
    sunward = (.5 + .5 * np.cos(b + math.radians(light.AZIMUTH_LEFT_OF_NORTH)))[..., None] ** 2
    H = HAZE * (1 - .7 * sunward) + HAZE_WARM * .7 * sunward
    return out * (1 - hz) + H * hz


def strip(bear, R, width, depth, ridges, slope, seed, crag, tris, haze0, haze_h, res, wood=0.0):
    """Build in arc coordinates (s along the horizon, d toward the viewer), wrap to the ring, decimate, paint."""
    ax = np.arange(-width / 2, width / 2 + res, res)
    top = max(p[2] for line, _ in ridges for p in line)
    ad = np.arange(-depth, top / slope * 1.15 + 160, res)

    def hf(S, D):
        h = ridge_field(S, D, ridges, slope, seed, crag)
        return np.maximum(h, -40)
    V, F = T.grid(ax, ad, hf, .34, lambda S, D: hf(S, D) <= -39)
    V, F = T.decimate(V, F, tris)
    a = math.radians(bear) + V[:, 0] / R
    r = R - V[:, 2]
    W_ = np.stack([np.sin(a) * r, V[:, 1], -np.cos(a) * r], 1)
    fn = T.face_normals(W_, F)
    if fn[:, 1].mean() < 0:
        F, fn = F[:, ::-1], -fn
    nn = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9)
    # drop faces turned away from the valley
    c = W_[F].mean(1)
    away = (nn * (np.array([0, 60, 0]) - c)).sum(1) < -.06 * np.linalg.norm(c, axis=1)
    F, nn = F[~away], nn[~away]
    pos = W_[F]
    return pos.reshape(-1, 3), np.repeat(nn, 3, 0), colour(pos, nn, haze0, haze_h, None, seed, wood).reshape(-1, 3)


def hero():
    p = [(-1010, 120, 90), (-760, 60, 205), (-520, 20, 300), (-330, -20, 415), (-190, 30, 365), (0, 0, 560), (150, 40, 470), (300, 10, 505), (450, 60, 370), (640, 40, 300), (860, 110, 170), (1080, 140, 70)]
    R = [(p, 1.0)]
    for x, d, h, dx, w in ((-760, 60, 205, -60, 1.0), (-520, 20, 300, 60, 1.05), (-330, -20, 415, -110, .95), (0, 0, 560, -90, .9), (0, 0, 560, 130, 1.1), (300, 10, 505, 60, .95), (450, 60, 370, 150, 1.05), (640, 40, 300, -30, 1.0), (860, 110, 170, 60, 1.0)):
        R.append(([(x, d, h), (x + dx * .45, d + 130, h * .66), (x + dx * .7, d + 235, h * .42), (x + dx * 1.35, d + 400, h * .10)], w))
    return strip(11.5, 2050, 2500, 200, R, .92, 11, 8, 2000, .10, 85, 24)


def range_(bear, R0, width, hmin, hmax, seed, tris, haze0, haze_h, depth=170, res=36, wood=0.0):
    rnd = random.Random(seed)
    n = max(4, int(width / 260))
    p = []
    for i in range(n + 1):
        u = i / n
        env = min(1, 5 * min(u, 1 - u) + .15)
        h = (hmin + (hmax - hmin) * rnd.random()) * env * (1.0 if i % 2 else .72)
        p.append((-width / 2 + width * u + rnd.uniform(-60, 60), rnd.uniform(-60, 60), h))
    R = [(p, 1.0)]
    for x, d, h in p[1:-1]:
        dx = rnd.uniform(-130, 130)
        R.append(([(x, d, h), (x + dx * .5, d + 150, h * .55), (x + dx, d + 330, h * .06)], 1.0))
    return strip(bear, R0, width, depth, R, .85, seed, 9, tris, haze0, haze_h, res, wood)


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
        # farthest, palest
        range_(-22, 2850, 1500, 230, 420, 61, 300, .50, 170),
        range_(52, 2850, 1900, 220, 430, 67, 340, .50, 170),
        range_(108, 2800, 1900, 200, 380, 71, 300, .50, 170),
        range_(172, 2800, 2300, 200, 400, 73, 320, .50, 170),
        range_(-118, 2800, 2100, 240, 460, 79, 320, .46, 170),
        range_(-68, 2750, 1500, 220, 420, 83, 260, .48, 170),
        hero(),
        # nearer shoulders
        range_(-34, 1950, 1150, 130, 250, 21, 360, .26, 105, wood=.25),
        range_(-78, 1850, 1300, 150, 290, 27, 340, .26, 105, wood=.2),
        range_(42, 1900, 1000, 110, 230, 33, 300, .27, 105, wood=.25),
        range_(80, 1850, 1300, 140, 270, 39, 320, .28, 105, wood=.2),
        range_(135, 1850, 1500, 130, 270, 45, 330, .28, 105, wood=.2),
        range_(190, 1850, 1500, 150, 300, 51, 330, .28, 105, wood=.2),
        range_(-128, 1850, 1300, 160, 310, 57, 330, .27, 105, wood=.2),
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
