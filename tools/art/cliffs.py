"""cliffs.glb: the valley's walls as cut stone. Columns stand shoulder to shoulder against the rim in two rows, each a few broad planes with a
bevelled edge that catches the light and a soft weight of snow on top. Eight stretches, so what is behind the camera isn't drawn; solid to the touch."""
import math
import random
import numpy as np
import placement as PL
from botany import spike
from wo import light, palette as P, wide, world as W
from wo.glb import Glb
from wo.mesh import Mesh
from wo.noise import sstep

GEN = "tools/art/cliffs.py"
CHUNKS = 8
# clusters of one stone: (warm where a face looks toward the sun, slate-lilac where it looks away, foot)
STONE = [tuple(P.lin(c) for c in q) for q in (("#A08A80", "#6C688C", "#565680"), ("#94838A", "#66658E", "#50527E"), ("#A89086", "#716A8A", "#5A5880"), ("#8C8090", "#5F618C", "#4C4F7C"))]
SUN = light.to_sun()[[0, 2]] / np.linalg.norm(light.to_sun()[[0, 2]])
EDGE = P.lin("#C9B3AC")
CANYON = np.array([(150, -153), (162, -158), (196, -176), (238, -186)], float)


def at_edge(a, e):
    """The point in direction a (from the middle) that lies e metres beyond the foot of the wall."""
    c, s = math.cos(a), math.sin(a)
    k = (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7)
    base = float(W.edge(np.array(c * 100.0), np.array(s * 100.0)))          # edge = q - (182 + wobble); the wobble depends on the angle alone
    r = (100.0 * k - base + e) / k
    return np.array([c * r, s * r])


def column(m, c, u, w, d, y0, y1, stone, rnd, v=None):
    """c: foot of its front in plan, u: along the wall; the valley lies on the side of v. Only what can be seen is built."""
    if v is None:
        v = np.array([u[1], -u[0]])
        if v @ c > 0:
            v = -v
    f = d * rnd.uniform(.16, .30)
    apex = rnd.uniform(-.34, .34)
    broad = rnd.uniform(.40, .62)
    a0, a1 = apex - broad / 2, apex + broad / 2
    foot = [(-.50, -d), (-.50, -f * rnd.uniform(.5, 1.4)), (max(a0, -.42), rnd.uniform(0, .25) * f), (min(a1, .42), rnd.uniform(-.35, .10) * f), (.50, -f * rnd.uniform(.6, 1.6)), (.50, -d)]
    h = y1 - y0
    lean = rnd.uniform(-.01, .05) * h
    # the head is broken off at a slant: it falls toward the valley and to one side, so the snow lies on a slope and no two lids are level
    side_fall = rnd.choice((-1, 1)) * rnd.uniform(.05, .42) * min(1, h / 12)
    fore_fall = rnd.uniform(.10, .55) * min(1, h / 12)

    def ringat(k, y, back=0.0, tilt=0.0, kick=None):
        r = []
        for i, (x, z) in enumerate(foot):
            z_ = z * k - back + (kick[i] if kick else 0)
            r.append([c[0] + u[0] * x * w * k + v[0] * z_, y + tilt * (side_fall * x * w - fore_fall * (z + d * .6)), c[1] + u[1] * x * w * k + v[1] * z_])
        return np.array(r)
    bevel = min(.55, .06 * h + .2)
    splay = rnd.uniform(.02, .10) * h
    rows = [ringat(1.05, y0, 0, 0, [0, splay * .4, splay * rnd.uniform(.4, 1), splay * rnd.uniform(.4, 1), splay * .4, 0])]
    if h > 13:          # one great crease across the face
        y = y0 + h * rnd.uniform(.34, .66)
        z = [0, rnd.uniform(-.6, .4), rnd.uniform(-.5, 1.5), rnd.uniform(-.5, 1.5), rnd.uniform(-.6, .4), 0]
        q = ringat(1.0, y, lean * .4, 0, z)
        q[:, 1] += np.array([0, rnd.uniform(-.12, .12), rnd.uniform(-.14, .14), rnd.uniform(-.14, .14), rnd.uniform(-.12, .12), 0]) * h
        rows.append(q)
    rows += [ringat(.97, y1 - bevel, lean, 1), ringat(.89, y1, lean + .22, 1)]
    ids = [m.add_v(r) for r in rows]
    tone = rnd.uniform(.94, 1.06)
    cols = []
    for (xa, za), (xb, zb) in zip(foot, foot[1:]):          # one colour to a plane, by the way it faces
        e = np.array([(xb - xa) * w, zb - za])
        n_ = u * -e[1] + v * e[0]
        k = float(sstep(-.45, .55, n_ @ SUN / (np.linalg.norm(n_) + 1e-9)))
        cols.append(P.mix(stone[1], stone[0], k))
    order = 1 if (u[0] * v[1] - u[1] * v[0]) > 0 else -1

    def quad(i, j, k, l, cc):
        q, cc = [i, j, k, l], list(cc)
        if order < 0:
            q, cc = q[::-1], cc[::-1]
        m.add_f(q, cc, 0)
    n = len(rows) - 2
    for i in range(5):
        hi = cols[i] * tone
        for j in range(n):
            lo = P.mix(cols[i], stone[2], .62 * (1 - j / n)) * tone
            up = hi if j == n - 1 else P.mix(lo, hi, .6)
            turn = rnd.uniform(.93, 1.07)
            quad(ids[j] + i, ids[j] + i + 1, ids[j + 1] + i + 1, ids[j + 1] + i, [lo * turn, lo * turn, up * turn, up * turn])
        e = P.mix(cols[i], EDGE, .55)
        quad(ids[n] + i, ids[n] + i + 1, ids[n + 1] + i + 1, ids[n + 1] + i, [e, e, e, e])
    # the snow: a lip that sags over the bevel, a rounded shoulder, a full crown
    t = min(.95, .28 + .05 * w) * rnd.uniform(.8, 1.2)
    top = rows[-1]
    mid = top.mean(0)
    sag = np.array([0, rnd.uniform(.10, .5), rnd.uniform(.15, .8), rnd.uniform(.15, .8), rnd.uniform(.10, .5), 0]) * min(1, h / 8)
    lip = mid + (top - mid) * [1.10, 1, 1.10]
    lip[:, 1] -= sag * .8 + .10
    roll = mid + (top - mid) * [1.03, 1, 1.03] + [0, t * .60, 0]
    crown = mid + (top - mid) * [.60, 1, .60] + [0, t, 0]
    sg = m.sg()
    q = [m.add_v(r) for r in (lip, roll, crown)]
    cs = [P.SNOW_DEEP, P.SNOW, P.SNOW]
    for j in range(2):
        for i in range(5):
            f_ = [q[j] + i, q[j] + i + 1, q[j + 1] + i + 1, q[j + 1] + i]
            cc = [cs[j], cs[j], cs[j + 1], cs[j + 1]]
            m.add_f(f_ if order > 0 else f_[::-1], cc if order > 0 else cc[::-1], sg)
    f_ = [q[2] + i for i in range(6)]
    m.add_f(f_ if order > 0 else f_[::-1], P.SNOW, sg)
    hang(m.ice, lip, mid, v, h)


ICE, ICE_ROOT = P.lin("#A9DCE6"), P.lin("#E4EEF6")


def hang(m, lip, mid, v, h):
    """Icicles under the lip, where the sun has had the snow running: in groups, one long one with its shorter neighbours, and bare stone between."""
    if h < 7:
        return
    rnd = random.Random(int(abs(mid[0]) * 131 + abs(mid[2]) * 977))          # its own dice, so that no stone moves for them
    for i in (1, 2, 3):
        a, b = lip[i], lip[i + 1]
        wide = np.linalg.norm(b - a)
        if wide < 1.2 or rnd.random() < .82:
            continue
        n = rnd.randint(3, 5)
        at, span, long = rnd.uniform(.25, .75), min(.42, 2.6 / wide), min(7.0, .30 * h) * rnd.uniform(.65, 1.15)
        for k in range(n):
            g = (k + rnd.uniform(-.25, .25)) / (n - 1) * 2 - 1
            s = np.clip(at + g * span, .04, .96)
            L = long * (1 - .72 * abs(g) ** .8) * rnd.uniform(.75, 1.15)
            o = a * (1 - s) + b * s - np.array([v[0], 0, v[1]]) * .20 + [0, .16, 0]
            r = .10 + .075 * L
            spike(m, o, o + [rnd.uniform(-.03, .03) * L, -L, rnd.uniform(-.03, .03) * L], r, ICE_ROOT, ICE, 3)


def keep_off(p, r):
    """Nothing stands in the ways out, on the perches, or where the ground is given to something else."""
    x, z = np.array(p[0]), np.array(p[1])
    if float(W.notch(x, z)) > .12 or float(W.dist_poly(x, z, CANYON)[0]) < 15 + r:
        return True
    if float(W.route_field(x, z)[0]) < 5 + r:
        return True
    return any(math.hypot(p[0] - q[0], p[1] - q[1]) < 8 + r for q in PL.PERCHES) or math.hypot(p[0] - PL.LEDGE[0], p[1] - PL.LEDGE[1]) < 10 + r


def columns():
    """(front centre, along, width, depth, foot, top, stone) all round the valley."""
    rnd = random.Random(4117)
    out = []
    g = lambda q: float(W.height(np.array(q[0]), np.array(q[1])))
    a = -math.pi
    left, stone, swell = 0, STONE[0], 1.0
    while a < math.pi:
        if left <= 0:          # a buttress: a few columns of one stone that rise and fall together
            left, stone, swell = rnd.randint(3, 6), rnd.choice(STONE), rnd.uniform(.82, 1.12)
        left -= 1
        w = rnd.uniform(10.0, 21.0)
        p, q = at_edge(a, 0), at_edge(a + .01, 0)
        speed = np.linalg.norm(q - p) / .01
        da = w / speed
        mid = a + da / 2
        n0, n1 = at_edge(mid - da / 2, 0), at_edge(mid + da / 2, 0)
        u = (n1 - n0) / np.linalg.norm(n1 - n0)
        a += da * .94
        foot, crest = g(at_edge(mid, -2)), g(at_edge(mid, 17))
        tall = crest - foot
        if tall < 4.5:
            continue
        # the back row carries the skyline
        c = at_edge(mid, rnd.uniform(4.2, 7.0) if tall > 12 else rnd.uniform(1.8, 3.0))
        if not keep_off(c, w / 2):
            y1 = foot + tall * (rnd.uniform(.74, 1.18) * swell if tall > 12 else rnd.uniform(.92, 1.12))
            out.append((c, u, w * 1.12, rnd.uniform(8, 11) if tall > 12 else 5.0, foot - 1.5, y1, stone))
        if tall < 12:
            continue
        # the front row: lower, broken, a ledge for the snow
        x = 0.0
        while x < w * .8:
            fw = rnd.uniform(5.5, 13.0)
            if rnd.random() < .60:
                b = mid + (x + fw / 2 - w / 2) / speed
                c = at_edge(b, rnd.uniform(.4, 2.2))
                if not keep_off(c, fw / 2):
                    out.append((c, u, fw * 1.05, rnd.uniform(6, 8), g(at_edge(b, -1.5)) - 1.5, foot + tall * rnd.uniform(.20, .72) * swell, stone))
            x += fw
    return out


FALLS = {0: ((98.9, 79.6),), 1: ((-35.6, -56.4),), 2: ((-39.6, -53.4),), 3: ()}          # where ice hangs over the clean cliffs (x from, x to): no stone in front of it


def flanks():
    """The clean cliffs beside the frozen falls and under the archive: the same cut stone, in smaller blocks."""
    rnd = random.Random(88)
    out = []
    g = lambda q: float(W.height(np.array(q[0]), np.array(q[1])))
    for i, sc in enumerate(W.SCARPS):
        p = np.array(sc["line"], float)[:, :2]
        cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        at = lambda s: np.array([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])])
        s, stone = 2.0, rnd.choice(STONE)
        while s < cum[-1] - 2:
            w = rnd.uniform(4.2, 8.0)
            c = at(s + w / 2)
            e = at(s + w / 2 + 1) - at(s + w / 2 - 1)
            u = e / np.linalg.norm(e)
            v = np.array([u[1], -u[0]])          # the ground drops on the left of travel
            s += w * .92
            if rnd.random() < .3:
                stone = rnd.choice(STONE)
            if any(b - w * .42 < c[0] < a + w * .42 for a, b in FALLS[i]):
                continue
            top, foot = g(c - v * 3.4), g(c + v * 4.0)
            if top - foot < 3.0 or float(W.route_field(np.array(c[0]), np.array(c[1]))[0]) < 6 + w / 2:
                continue
            if keep_off(c, w / 2):
                continue
            out.append((c + v * rnd.uniform(1.2, 2.4), u, w * 1.08, 5.5, foot - 1.5, top + rnd.uniform(-.8, .5), stone, v))
            if top - foot > 7 and rnd.random() < .55:
                k = rnd.uniform(3.4, 5.6)
                out.append((c + v * rnd.uniform(3.2, 4.4) + u * rnd.uniform(-2, 2), u, k, 4.5, foot - 1.5, foot + (top - foot) * rnd.uniform(.22, .6), stone, v))
    return out


def gorge():
    """Both walls of the ravine under the trestle: blocks shoulder to shoulder, their lids level with the snow above."""
    rnd = random.Random(231)
    out = []
    p = W.RAVINE[:, :2]
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    at = lambda s: np.array([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])])
    g = lambda q: float(W.height(np.array(q[0]), np.array(q[1])))
    b = (W.BRIDGE_N - W.BRIDGE_S) / np.linalg.norm(W.BRIDGE_N - W.BRIDGE_S)
    for side in (-1, 1):
        s, stone = 34.0, rnd.choice(STONE)
        while s < cum[-1] - 38:
            w = rnd.uniform(6.0, 11.0)
            e = at(s + w / 2 + 5) - at(s + w / 2 - 5)
            u = e / np.linalg.norm(e)
            v = np.array([-u[1], u[0]]) * -side          # toward the stream
            o = at(s + w / 2)
            s += w * .94
            if rnd.random() < .35:
                stone = rnd.choice(STONE)
            hs = [g(o - v * k) for k in range(6, 27)]
            foot, top = min(hs[:5]), max(hs)
            if top - foot < 5.0:
                continue
            k = next(i for i, h in enumerate(hs) if h > foot + .45 * (top - foot)) + 6
            c = o - v * (k - 1.2)
            rel = c - W.BRIDGE_S
            if abs(rel[0] * b[1] - rel[1] * b[0]) < 5.5 + w / 2 or float(W.route_field(np.array(c[0]), np.array(c[1]))[0]) < 5 + w / 2 or keep_off(c, w / 2):
                continue
            out.append((c, u, w * 1.08, 6.5, foot - 1.5, g(o - v * (k + 5)) + rnd.uniform(-1.6, .3), stone, v))
            if rnd.random() < .5:
                q = rnd.uniform(3.6, 6.0)
                out.append((c + v * rnd.uniform(1.6, 2.8) + u * rnd.uniform(-2, 2), u, q, 4.5, foot - 1.5, foot + (top - foot) * rnd.uniform(.20, .60), stone, v))
    return out


def at_rim(a, e):
    """The same for the mountains round the wide land."""
    c, s = math.cos(a), math.sin(a)
    k = (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7)
    r = (e - float(wide.rim(c * 100.0, s * 100.0)) + 100.0 * k) / k
    return np.array([c * r, s * r])


def far_columns():
    """The foot of the mountains at 400 m: half as many stones to the hundred metres, and larger, because they are seen from further away."""
    rnd = random.Random(9143)
    g = lambda q: float(wide.height(q[0], q[1]))
    out, a, left = [], -math.pi, 0
    while a < math.pi:
        if left <= 0:
            left, stone, swell = rnd.randint(3, 6), rnd.choice(STONE), rnd.uniform(.80, 1.15)
        left -= 1
        w = rnd.uniform(19.0, 36.0)
        p, q = at_rim(a, 0), at_rim(a + .01, 0)
        speed = np.linalg.norm(q - p) / .01
        mid = a + w / speed / 2
        n0, n1 = at_rim(a, 0), at_rim(a + w / speed, 0)
        u = (n1 - n0) / np.linalg.norm(n1 - n0)
        a += w / speed * .95
        c = at_rim(mid, rnd.uniform(6, 11))
        if float(wide.pressure(*at_rim(mid, 4))) > .05 or float(wide.fjord_sd(*c)) < w / 2 + 4 or float(wide.glacier(*c)[0]) > .02 or float(wide.route_field(*c)[0]) < w / 2 + 6:
            continue
        foot, crest = g(at_rim(mid, -3)), g(at_rim(mid, 27))
        tall = crest - foot
        if tall < 12 or math.sin(5 * mid + .8) + .6 * math.sin(13 * mid) > .62:          # in between there are long bare slopes of rock and snow
            continue
        out.append((c, u, w * 1.12, rnd.uniform(11, 16), foot - 3, foot + tall * rnd.uniform(.66, 1.10) * swell, stone))
        if rnd.random() < .72:
            fw = w * rnd.uniform(.42, .72)
            c = at_rim(mid + rnd.uniform(-.3, .3) * w / speed, rnd.uniform(.5, 3.5))
            out.append((c, u, fw, rnd.uniform(9, 12), g(at_rim(mid, -2)) - 3, foot + tall * rnd.uniform(.20, .62) * swell, stone))
    # the plateau's sheer sides
    cx, cz = wide.MESA
    s, stone = -2.05, rnd.choice(STONE)          # east is 0, south is positive; the ramp lies to the west
    while s < 2.05:
        d = np.array([math.cos(s), math.sin(s)])
        out_ = next((q for q in np.arange(30, 110, 1.0) if g(d * q + [cx, cz]) < 47 - 7), None)
        w = rnd.uniform(9, 17)
        if out_ is None:
            s += .1
            continue
        s += w / out_ * .93
        if rnd.random() < .35:
            stone = rnd.choice(STONE)
        c = np.array([cx, cz]) + d * (out_ + rnd.uniform(1.5, 3.5))
        foot = min(g(c + d * k) for k in (4, 7, 10))
        if 47 - foot < 9 or float(wide.route_field(*c)[0]) < 10 + w / 2 or np.min([math.hypot(c[0] - q[0], c[1] - q[1]) for q in wide.STARTS]) < 14 + w / 2:
            continue
        u = np.array([-d[1], d[0]])
        out.append((c, u, w * 1.1, 9.0, foot - 2, 47 + rnd.uniform(-3.5, .6), stone, d))
        if rnd.random() < .6:
            out.append((c + d * rnd.uniform(3, 5) + u * rnd.uniform(-3, 3), u, w * rnd.uniform(.4, .7), 7.0, foot - 2, foot + (47 - foot) * rnd.uniform(.25, .7), stone, d))
    return out


def build_far(path, chunks=12):
    parts, ice = {}, Mesh()
    for c, u, w, d, y0, y1, stone, *v in far_columns():
        k = int((math.atan2(c[1], c[0]) + math.pi) / (2 * math.pi) * chunks) % chunks
        m, r = parts.setdefault(k, (Mesh(), random.Random(700 + k)))
        m.ice = ice
        column(m, c, u, w, d, y0, y1, stone, r, *v)
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    n = 0
    for k in sorted(parts):
        p, nn, c, t, _ = parts[k][0].bake(dist=9.0, strength=.55, rays=16)
        g.node("Crags%d-col" % k, mesh=g.mesh("Crags%d" % k, p, nn, c, t, mat))
        n += len(t)
    p, nn, c, t, _ = ice.bake(ao=False)
    g.node("CragIcicles", mesh=g.mesh("CragIcicles", p, nn, c, t, mat))
    g.save(path)
    return n + len(t)


def build(path):
    parts, ice = {}, Mesh()
    for c, u, w, d, y0, y1, stone, *v in columns() + flanks() + gorge():
        k = int((math.atan2(c[1], c[0]) + math.pi) / (2 * math.pi) * CHUNKS) % CHUNKS
        m, r = parts.setdefault(k, (Mesh(), random.Random(900 + k)))
        m.ice = ice
        if not v and float(wide.opened(*c)) > .3:          # the wall is gone here; its stones are still thrown for, so that those that stay are the same as ever
            m = Mesh()
            m.ice = Mesh()
        column(m, c, u, w, d, y0, y1, stone, r, *v)
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    n = 0
    for k in sorted(parts):
        p, nn, c, t, _ = parts[k][0].bake(dist=5.0, strength=.55, rays=24)
        g.node("Cliffs%d-col" % k, mesh=g.mesh("Cliffs%d" % k, p, nn, c, t, mat))
        n += len(t)
    p, nn, c, t, _ = ice.bake(ao=False)
    g.node("CliffIcicles", mesh=g.mesh("CliffIcicles", p, nn, c, t, mat))          # one mesh for them all, and nothing to walk into
    n += len(t)
    print("icicles", len(t))
    g.save(path)
    print("columns", sum(len(q[0].f) for q in parts.values()) // 21)
    return n
