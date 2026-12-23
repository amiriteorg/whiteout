"""What fills the first fifteen metres in front of a player: drifts with a lip, planed boulders under thick snow, half-buried logs, berry twigs.
Each model is one small still life, so a stretch of path costs one draw call and not five. Origin at ground contact, skirts reach under the ground for slopes."""
import math
import random
import numpy as np
from wo import palette as P
from wo.mesh import Mesh
from wo.noise import value
import botany as BO

GEN = "tools/art/verge.py"
LEE = P.lin("#B9BFE6")          # the side of a drift that faces away from the wind
LIT, MID, DEEP = P.lin("#BDAAA4"), P.lin("#8B899F"), P.lin("#666A90")      # the three values of the sheet's rock


def V3(x, y, z):
    return np.array([x, y, z], float)


def boulder(m, c, w, h, d, rnd, n=6, cap=.17, tilt=.20, turn=None, lean=0.0, warm=.0):
    """A block split along flat planes: battered sides, one broken shoulder, a pillow of snow that overhangs the edge."""
    c = np.asarray(c, float)
    a0 = rnd.uniform(0, 6.28) if turn is None else turn
    an = [a0 + 6.283 * (i + rnd.uniform(-.24, .24)) / n for i in range(n)]
    tx, tz = rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt)
    rad = [rnd.uniform(.88, 1.08) for _ in an]

    def ringat(k, y, j, sx=0.0):
        r = []
        for a, q in zip(an, rad):
            x, z = math.cos(a) * w / 2 * q * k, math.sin(a) * d / 2 * q * k
            r.append(c + V3(x * (1 + rnd.uniform(-j, j)) + lean * y, y * (1 + tx * x / w * 2 + tz * z / d * 2), z * (1 + rnd.uniform(-j, j))))
        return np.array(r)
    rows = [ringat(1.24, -.45, .02), ringat(1.10, h * .42, .09), ringat(.80, h * .97, .07)]
    ids = [m.add_v(r) for r in rows]
    # value goes with the facing, so a stone turned any way still has a light, a middle and a dark side
    for j in range(2):
        for i in range(n):
            k = (i + 1) % n
            f = .5 + .5 * math.sin(an[i] * 1.0 + 1.1 + a0)
            col = P.mix(DEEP, MID, min(f * 2, 1)) if f < .5 else P.mix(MID, LIT, (f - .5) * 2)
            col = P.mix(col, P.lin("#A58474"), warm * f) * rnd.uniform(.90, 1.08)
            a, b, e, g = ids[j] + i, ids[j] + k, ids[j + 1] + k, ids[j + 1] + i
            if (i + j) % 2:
                m.add_f([a, g, b], col, 0)
                m.add_f([b, g, e], P.mix(col, DEEP, .16), 0)
            else:
                m.add_f([a, g, e], P.mix(col, LIT, .10), 0)
                m.add_f([a, e, b], col, 0)
    top = rows[2]
    mid = top.mean(0)
    t = cap * min(w, d) ** .5 * 1.15
    lip = mid + (top - mid) * 1.13 + V3(0, -.05 * h ** .5, 0)
    lip[:, 1] -= np.array([(.05 + .34 * max(0.0, math.cos(a - a0 - 2.0)) ** 2) * h * rnd.uniform(.7, 1.2) for a in an])         # the wind plasters one side
    out = np.array([1 + .20 * max(0.0, math.cos(a - a0 - 2.0)) ** 2 for a in an])[:, None]
    lip[:, [0, 2]] = mid[[0, 2]] + (lip[:, [0, 2]] - mid[[0, 2]]) * out
    roll = mid + (top - mid) * 1.04 + V3(0, t * .62, 0)
    crown = mid + (top - mid) * .58 + V3(0, t * 1.05, 0)
    pillow(m, [lip, roll, crown], mid + V3(0, t * 1.14, 0))
    under = m.add_v(mid + (top - mid) * .92 + V3(0, -.06 * h, 0))
    l0 = m.add_v(lip)
    for i in range(n):
        k = (i + 1) % n
        m.add_f([under + i, l0 + i, l0 + k, under + k], P.mix(LEE, DEEP, .25), 0)


def pillow(m, rings, apex, top=None, low=None):
    sg = m.sg()
    n = len(rings[0])
    q = [m.add_v(r) for r in rings]
    cs = [P.mix(P.SNOW_DEEP, LEE, .5) if low is None else low] + [P.SNOW] * (len(rings) - 1)
    for j in range(len(q) - 1):
        for i in range(n):
            k = (i + 1) % n
            m.add_f([q[j] + i, q[j + 1] + i, q[j + 1] + k, q[j] + k], [cs[j], cs[j + 1], cs[j + 1], cs[j]], sg)
    a = m.add_v([apex])
    for i in range(n):
        m.add_f([q[-1] + i, a, q[-1] + (i + 1) % n], P.SNOW, sg)


def drift(m, c, L, D, H, bend, rnd, yaw=0.0, nu=9):
    """A wave of snow: a long back up the wind, a crisp lip, a hollow lee in shade. bend curls the horns."""
    c = np.asarray(c, float)
    prof = [(-1.0, -.30, 0), (-.72, .10, 0), (-.36, .48, 0), (-.04, .86, 0), (.16, 1.0, 1), (.24, .84, 2), (.38, .36, 2), (.64, .08, 2), (1.0, -.30, 2)]
    s_, c_ = math.sin(yaw), math.cos(yaw)
    ph = rnd.uniform(0, 9)
    rows = []
    for i in range(nu):
        u = -1 + 2 * i / (nu - 1)
        e = math.cos(u * math.pi / 2) ** 1.5 if abs(u) < .999 else 0.0         # the horns run out into the snow
        h = H * e * (.88 + .24 * float(value(np.array(u * 1.7 + ph), np.array(ph), 1.0, 3)))
        r = []
        for v, y, _ in prof:
            x = u * L / 2 * (1 + .04 * v)
            z = v * D / 2 * (.22 + .78 * e ** .6) + bend * (u * u - .33)
            yy = y * h - .16 * (1 - e) if y > 0 else -.42
            r.append(c + V3(c_ * x + s_ * z, yy, -s_ * x + c_ * z))
        rows.append(r)
    back, lee = m.sg(), m.sg()
    ids = [m.add_v(r) for r in rows]
    ids2 = [m.add_v([r[4]]) for r in rows]        # the lip belongs to both sides, with its own shading
    for i in range(nu - 1):
        for j in range(len(prof) - 1):
            a, b, e, g = ids[i] + j, ids[i] + j + 1, ids[i + 1] + j + 1, ids[i + 1] + j
            if j == 4:
                a, g = ids2[i], ids2[i + 1]
            t0, t1 = [P.SNOW, P.SNOW, P.SNOW, P.SNOW, P.SNOW, P.mix(P.SNOW_DEEP, LEE, .6), LEE, P.mix(P.SNOW_DEEP, LEE, .4), P.SNOW][j:j + 2]
            m.add_f([a, b, e, g], [t0, t1, t1, t0], back if j < 4 else lee)


def twig(m, c, h, rnd, lean=0.0, n=4):
    """A bare forked twig hung with red berries, the one warm red a player meets at every turn."""
    c = np.asarray(c, float)
    top = c + V3(lean, h, rnd.uniform(-.1, .1))
    BO.spike(m, c - V3(0, .2, 0), top, .022, P.mix(P.WOOD_DARK, P.TWIG, .4), P.TWIG)
    for i in range(n):
        u = .34 + .58 * i / max(n - 1, 1)
        p = c + (top - c) * u
        a = i * 2.5 + rnd.uniform(-.4, .4)
        L = h * rnd.uniform(.30, .46) * (1.15 - .4 * u)
        e = p + V3(math.cos(a) * L, L * rnd.uniform(.45, .85), math.sin(a) * L)
        BO.spike(m, p, e, .012, P.TWIG)
        for q in ((e, .040), (p + (e - p) * .55 + V3(.02, .03, .01), .034)):
            BO.gem(m, q[0] + V3(0, q[1], 0), q[0] - V3(0, q[1] * 1.1, 0), q[1], BO.BERRY, P.mix(BO.BERRY, P.EMBER_LIGHT, .5), 3, .5)
    BO.gem(m, top + V3(0, .05, 0), top - V3(0, .04, 0), .042, BO.BERRY, P.mix(BO.BERRY, P.EMBER_LIGHT, .5), 3, .5)


def log(m, a, b, r, rnd, stubs=2):
    """A fallen trunk: broken pale end, bark in planes, snow lying along its back."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts = [a, a * .55 + b * .45 + V3(0, .05, .06), b]
    bark = P.mix(BO.BARK_DARK, P.WOOD, .25)
    m.tube(pts, [r, r * .92, r * .74], [bark, P.mix(bark, P.WOOD, .4), bark], 6, cap0=False, cap1=False, smooth=False)
    ax = (b - a) / np.linalg.norm(b - a)
    side = np.cross(ax, V3(0, 1, 0))
    up = np.cross(side, ax)
    for p, k, s in ((a, r, -1), (b, r * .74, 1)):
        rim = m.add_v([p + (side * math.cos(t) + up * math.sin(t)) * k + ax * s * rnd.uniform(-.02, .14) for t in np.arange(6) * 1.0472 * s])
        mid = m.add_v([p + ax * s * .03])
        for i in range(6):
            m.add_f([mid, rim + i, rim + (i + 1) % 6], P.mix(P.WOOD_PALE, P.WOOD, rnd.random() * .5), 0)
    rows, n = [], 6
    for i in range(n):
        u = i / (n - 1)
        p = a + (b - a) * (.04 + .90 * u) + V3(0, .05 * math.sin(u * 3.14), .06 * math.sin(u * 3.14))
        k = r * (1 - .26 * u)
        e = math.sin(max(u, .02) * 3.05) ** .5
        rows.append([p + side * -k * .84 + up * k * .52, p + side * -k * .55 * e + up * (k * .86 + .11 * e), p + side * k * .45 * e + up * (k * .88 + .13 * e), p + side * k * .86 + up * k * .50])
    sg = m.sg()
    ids = [m.add_v(q) for q in rows]
    for i in range(n - 1):
        for j in range(3):
            f = [ids[i] + j, ids[i] + j + 1, ids[i + 1] + j + 1, ids[i + 1] + j]
            m.add_f(f, [P.SNOW_DEEP if j == 0 else P.SNOW, P.SNOW if j < 2 else P.SNOW_DEEP, P.SNOW if j < 2 else P.SNOW_DEEP, P.SNOW_DEEP if j == 0 else P.SNOW], sg)
    for i in range(stubs):
        p = a + (b - a) * rnd.uniform(.25, .8)
        t = rnd.choice((-1, 1)) * rnd.uniform(.5, 1.1)
        BO.spike(m, p, p + (side * math.sin(t) + up * math.cos(t)) * rnd.uniform(.45, .75) + ax * .12, r * .26, bark, P.WOOD_PALE)


def stones():
    """Two planed boulders in the crook of a drift."""
    r, m = random.Random(41), Mesh()
    boulder(m, (0, 0, 0), 1.75, 1.05, 1.35, r, 7, .20)
    boulder(m, (1.18, 0, .50), .95, .56, .80, r, 6, .15, warm=.5)
    boulder(m, (-.95, 0, .78), .52, .26, .46, r, 5, .10)
    drift(m, (-.15, 0, -.92), 4.3, 1.7, .50, .55, r)
    twig(m, (-1.30, .05, .15), .80, r, -.12, 4)
    return m, BAKE


def fallen():
    """A half-buried trunk with a drift against it."""
    r, m = random.Random(52), Mesh()
    log(m, (-1.55, .10, .10), (1.50, .22, -.12), .25, r, 3)
    drift(m, (.10, 0, -.62), 3.9, 1.5, .42, .30, r)
    boulder(m, (1.30, 0, .62), .62, .34, .52, r, 5, .12, warm=.4)
    twig(m, (-.85, .0, .60), .92, r, .16, 5)
    return m, BAKE


def wave():
    """A long lipped drift, a stone in its lee, berries at the horn."""
    r, m = random.Random(63), Mesh()
    drift(m, (0, 0, 0), 5.0, 2.3, .66, .75, r, nu=11)
    drift(m, (1.5, 0, 1.45), 2.6, 1.3, .34, .35, r, .25, 7)
    boulder(m, (-.55, 0, 1.12), .80, .36, .62, r, 6, .14)
    twig(m, (-1.75, .0, 1.10), .95, r, -.18, 5)
    return m, BAKE


def outcrop():
    """Three split columns shoulder to shoulder, a cliff's child."""
    r, m = random.Random(74), Mesh()
    boulder(m, (-.35, 0, -.10), 1.45, 2.25, 1.30, r, 6, .20, .10, lean=.05)
    boulder(m, (.88, 0, .22), 1.10, 1.45, 1.05, r, 6, .18, .14, lean=.04, warm=.5)
    boulder(m, (-1.12, 0, .62), .95, .72, .85, r, 5, .16)
    boulder(m, (.30, 0, 1.12), .55, .30, .50, r, 5, .10)
    drift(m, (.1, 0, -.95), 4.4, 1.7, .55, .5, r)
    return m, BAKE


BAKE = dict(dist=.9, strength=.60, ground=0.0)


def hint(blocks, ridge):
    """The same still life from 62 m on: a capped wedge for each large stone, a fold for the drift."""
    m = Mesh()
    for x, z, w, h, d in blocks:
        a = [V3(x + math.cos(t) * w / 2, -.2, z + math.sin(t) * d / 2) for t in (.4, 1.97, 3.54, 5.11)]
        b = [V3(x + math.cos(t) * w * .44, h, z + math.sin(t) * d * .44) for t in (.4, 1.97, 3.54, 5.11)]
        i, j = m.add_v(a), m.add_v(b)
        for k in range(4):
            q = (k + 1) % 4
            m.add_f([i + k, j + k, j + q, i + q], (LIT, MID, DEEP, MID)[k], 0)
        m.add_f([j, j + 3, j + 2, j + 1], P.SNOW, 0)
    if ridge:
        x, z, L, D, H = ridge
        i = m.add_v([(x - L / 2, 0, z), (x, -.1, z - D / 2), (x + L / 2, 0, z), (x, -.1, z + D / 2), (x, H, z)])
        m.add_f([i, i + 4, i + 1], P.SNOW, 0), m.add_f([i + 1, i + 4, i + 2], P.SNOW, 0), m.add_f([i + 2, i + 4, i + 3], LEE, 0), m.add_f([i + 3, i + 4, i], LEE, 0)
    return m, dict(ao=False)


MODELS = {
    "verge_a": stones, "verge_a_lod": lambda: hint([(0, 0, 1.9, 1.2, 1.5)], None),
    "verge_b": fallen, "verge_b_lod": lambda: hint([], (0, -.3, 3.2, 1.5, .45)),
    "verge_c": wave, "verge_c_lod": lambda: hint([], (0, 0, 4.6, 2.2, .66)),
    "verge_d": outcrop, "verge_d_lod": lambda: hint([(-.35, -.1, 1.5, 2.4, 1.3), (.88, .22, 1.15, 1.6, 1.1)], None),
}
