"""Kit pieces: one mesh, one material, origin at ground contact."""
import math
import random
import numpy as np
from wo import palette as P
from wo.mesh import Mesh, rot, euler, ring, save_single
from wo.noise import value
import botany as BO
import conifers as CO
import verge as VG

GEN = "tools/art/kit.py"


GOLD = [P.lin(c) for c in ("#EDB545", "#E0A030", "#D48E28", "#C87820")]
BIRCH_MOSS = P.lin("#7D7F3E")


def leaf(m, p, d, s, rnd, col):
    """One pointed leaf, a kite. Its material shows it from both sides."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    w = np.cross(d, [rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)])
    w *= s * .26 / (np.linalg.norm(w) + 1e-9)
    p = np.asarray(p, float)
    q = m.add_v([p, p + d * s * .36 + w, p + d * s, p + d * s * .36 - w])
    m.add_f([q, q + 1, q + 2, q + 3], col, 0)


def spray(m, c, r, rnd, n=7, warm=.3):
    """A tuft of leaves that radiate from one point, drooping: gold on top, burnt orange toward the bottom. Drawn from both sides by its material."""
    c = np.asarray(c, float)
    t0 = rnd.uniform(0, 6.28)
    for i in range(n):
        a = t0 + 2.4 * i
        d = np.array([math.cos(a), .75 - 1.6 * (i + .5) / n + rnd.uniform(-.2, .2), math.sin(a)])
        d /= np.linalg.norm(d)
        w = np.cross(d, [rnd.uniform(-.5, .5), 1, rnd.uniform(-.5, .5)])
        w /= np.linalg.norm(w) + 1e-9
        L = r * rnd.uniform(.80, 1.25)
        p = c + d * r * .12
        q = m.add_v([p, p + d * L * .36 + w * L * .26, p + d * L * 1.08 + [0, -.16 * L, 0], p + d * L * .36 - w * L * .26])
        k = min(max(warm + .45 * (i / n) + rnd.uniform(-.25, .25), 0), .999)
        m.add_f([q, q + 1, q + 2, q + 3], GOLD[int(k * 4)], 0)


def birch_line(H, lean, ang, u):
    """The trunk's axis at height u (0 to 1), shared by the tree and its far version."""
    return np.array([lean * u ** 1.5 * math.cos(ang) + .05 * math.sin(u * 7), -.2 + (H + .2) * u, lean * u ** 1.5 * math.sin(ang)])


def birch(seed, H, lean, fork, sprays=17, leaves=4):
    """Golden birch: a thick white trunk with broad torn patches, moss at its foot, sprays of golden leaves along the boughs, a few loose ones falling."""
    rnd = random.Random(seed)
    m = Mesh()
    n = 5
    ang = rnd.random() * 6.28
    us = [0, .10, .30, .54, .78, 1.0]
    pts = [birch_line(H, lean, ang, u) for u in us]
    R = .205 * (H / 6) ** .9
    rad = [R * 1.32, R * 1.0, R * .86, R * .62, R * .34, .02]
    cols = [P.mix(BIRCH_MOSS, P.BIRCH_MARK, .35), P.BIRCH, P.BIRCH, P.BIRCH, P.mix(P.BIRCH, P.TWIG, .35), P.TWIG]
    m.tube(pts, rad, cols, n, cap0=False, cap1=False)
    axis = lambda u: birch_line(H, lean, ang, u)
    thick = lambda u: float(np.interp(u, us, rad))
    # torn bark: broad dark patches that wrap half round the trunk, thickest near the ground
    for k in range(5):
        u = max(.05 + .60 * (k / 4) ** 1.15 + rnd.uniform(-.02, .02), .05)
        c, r = axis(u), thick(u) * 1.05
        a = k * 2.1 + rnd.uniform(-.5, .5)
        w = rnd.uniform(.8, 1.4) * (1.15 - .5 * u)
        h = H * rnd.uniform(.022, .044) * (1.35 - 1.2 * u) * (1.4 if k < 2 else 1)
        up, dn = [.10, rnd.uniform(.5, 1.0), rnd.uniform(.7, 1.2), .15], [.12, rnd.uniform(.6, 1.2), rnd.uniform(.3, .9), .10]
        an = [a - w, a - w * .30, a + w * .35, a + w]
        lo_ = m.add_v([c + [math.cos(t) * r, -h * d, math.sin(t) * r] for t, d in zip(an, dn)])
        hi_ = m.add_v([c + [math.cos(t) * r * .99, h * d, math.sin(t) * r * .99] for t, d in zip(an, up)])
        col = P.mix(P.BIRCH_MARK, P.TWIG, rnd.uniform(0, .35))
        for q in range(3):
            m.add_f([lo_ + q, hi_ + q, hi_ + q + 1, lo_ + q + 1], col, 0)
    # roots that spread under the snow, mossy on their backs
    for i in range(4):
        a = i * 1.571 + rnd.uniform(-.3, .3)
        d = np.array([math.cos(a), 0, math.sin(a)])
        BO.spike(m, d * R * .7 + [0, .24, 0], d * R * rnd.uniform(3.0, 4.2) + [0, -.16, 0], R * .42, P.mix(BIRCH_MOSS, P.BIRCH_MARK, rnd.uniform(0, .5)), P.mix(BIRCH_MOSS, GOLD[3], .3))
    twigs = []
    for k in range(fork):
        u = .40 + .54 * k / (fork - 1)
        c = axis(u)
        a = k * 2.4 + rnd.uniform(-.4, .4)
        L = H * (.36 - .20 * u) * rnd.uniform(.85, 1.15)
        d = np.array([math.cos(a), rnd.uniform(.45, .85), math.sin(a)])
        d /= np.linalg.norm(d)
        r = thick(u) * .34 + .008
        q = c + d * L * .55
        e = q + (d * [1, .55, 1] + [rnd.uniform(-.2, .2), 0, rnd.uniform(-.2, .2)]) * L * .45
        m.tube([c, q], [r, r * .6], [P.mix(P.BIRCH, P.TWIG, .6), P.TWIG], 3, cap0=False, cap1=False)
        BO.spike(m, q, e, r * .6, P.TWIG)
        twigs += [(q, e, 1.0)]
        for s in range(2):
            f = c + (q - c) * rnd.uniform(.45, 1.0)
            t = f + (d * .5 + [rnd.uniform(-.8, .8), rnd.uniform(.0, .55), rnd.uniform(-.8, .8)]) * L * rnd.uniform(.40, .55)
            BO.spike(m, f, t, r * .42, P.TWIG)
            twigs += [(f, t, .8)]
    twigs.append((axis(.80), axis(1.0), .8))
    for i in range(sprays):
        a_, b_, k = twigs[(i * 7 + 3 * (i // len(twigs))) % len(twigs)]
        c = a_ + (b_ - a_) * (rnd.uniform(.86, 1.02) if i < len(twigs) else rnd.uniform(.35, .7))
        spray(m, c, H * rnd.uniform(.058, .080) * (1.2 - .35 * c[1] / H), rnd, 6, rnd.uniform(-.05, .45))
    for i in range(leaves):
        a_, b_, k = twigs[(i * 5) % len(twigs)]
        leaf(m, b_ + [rnd.uniform(-.7, .7), rnd.uniform(-2.2, -.3), rnd.uniform(-.7, .7)], (rnd.uniform(-1, 1), rnd.uniform(-1.0, .3), rnd.uniform(-1, 1)), .24, rnd, GOLD[i % 4])
    # what has fallen lies round the foot
    for i in range(7):
        a, r = i * 2.4 + rnd.uniform(-.4, .4), rnd.uniform(.45, 1.35)
        s, t = rnd.uniform(.13, .20), rnd.uniform(0, 6.28)
        c = np.array([math.cos(a) * r, .05, math.sin(a) * r])
        x, z = np.array([math.cos(t), rnd.uniform(-.15, .15), math.sin(t)]) * s, np.array([-math.sin(t), rnd.uniform(-.15, .15), math.cos(t)]) * s * .75
        q = m.add_v([c - x, c + z, c + x, c - z])
        m.add_f([q, q + 1, q + 2, q + 3], P.mix(GOLD[2 + i % 2], P.lin("#A85C22"), rnd.random() * .5), 0)
    return m, dict(dist=.6, strength=.35, ground=0.0)


def hull_rock(seed, size, npts, snow_line=.62, sink=.2):
    """Convex chiselled boulder: flat stone planes, snow on the upward ones."""
    import bmesh
    rnd = random.Random(seed)
    bm = bmesh.new()
    for i in range(npts):
        z = rnd.uniform(-1, 1)
        a = rnd.random() * 6.28
        r = math.sqrt(1 - z * z)
        k = rnd.uniform(.86, 1.0)
        p = np.array([r * math.cos(a), z, r * math.sin(a)]) * k
        p = np.sign(p) * np.abs(p) ** .8
        bm.verts.new((p * np.array(size) + np.array([0, size[1] * (1 - sink) - size[1] * .15, 0])).tolist())
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    dead = {g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(dead), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=.22, verts=bm.verts, edges=bm.edges)
    bm.normal_update()
    bm.verts.index_update()
    m = Mesh()
    m.add_v([v.co[:] for v in bm.verts])
    fs = []
    for f in bm.faces:
        n = np.array(f.normal[:])
        t = .5 + .5 * n[0] * -.6 + .2 * rnd.uniform(-1, 1)
        c = P.mix(P.mix(P.STONE_DARK, P.STONE_LIGHT, float(np.clip(t, 0, 1))), P.STONE, .25)
        ids = [v.index for v in f.verts]
        if n[1] > snow_line:
            fs.append(ids)
        else:
            m.add_f(ids, c, 0)
    # raised snow caps with a soft lip
    if fs:
        lift = .10 * min(size)
        edge = {}
        for ids in fs:
            for a, b in zip(ids, ids[1:] + ids[:1]):
                edge[(a, b)] = 1
        up = {}
        for ids in fs:
            for i in ids:
                if i not in up:
                    p = m.v[i]
                    ctr = np.mean([m.v[j] for q in fs for j in q], 0)
                    d = p - ctr
                    d[1] = 0
                    up[i] = m.add_v([p + np.array([0, lift, 0]) - d * .05])
        sg = m.sg()
        for ids in fs:
            m.add_f([up[i] for i in ids], P.SNOW, sg)
        for (a, b) in edge:
            if (b, a) not in edge:
                m.add_f([a, b, up[b], up[a]], P.SNOW_DEEP, 0)
    bm.free()
    return m, dict(dist=.8, strength=.55, ground=0.0)


def snowbank(seed, L, D, H, crest):
    """Wind-carved drift with one crisp crest."""
    m = Mesh()
    nx, prof = 13, [(-1.0, -.18), (-.62, .16), (-.24, .62), (.02, 1.0), (.20, .93), (.40, .45), (.72, .10), (1.0, -.18)]
    rows = []
    for i in range(nx):
        u = -1 + 2 * i / (nx - 1)
        e = max(0, 1 - abs(u) ** 2.2)
        s = .8 + .35 * float(value(u * 3, seed, 1, seed))
        row = []
        for (d, h) in prof:
            row.append([u * L / 2, max(h * H * e * s, -.12) if h > 0 else -.12, d * D / 2 * (.35 + .65 * e) + crest * (u * u - .3) * D])
        rows.append(m.add_v(row))
    sgs = [m.sg(), m.sg()]
    for i in range(nx - 1):
        for j in range(len(prof) - 1):
            a, b, c, d = rows[i] + j, rows[i] + j + 1, rows[i + 1] + j + 1, rows[i + 1] + j
            m.add_f([a, b, c, d], P.SNOW if j < 4 else P.mix(P.SNOW, P.SNOW_DEEP, .35), sgs[0] if j < 4 else sgs[1])
    return m, dict(dist=.8, strength=.55, ground=-.02)


def fence():
    """Two-metre rail section: ember-brown posts, two rails, snow lying on top."""
    m = Mesh()
    for x, ry in ((-1.0, 4), (0.0, -6)):
        m.box((x, .42, 0), (.15, 1.24, .15), P.WOOD, euler(0, ry, 2 if x else -1), (.9, .9))
        m.box((x, 1.075, 0), (.20, .09, .20), P.SNOW, euler(0, ry, 0), (.6, .6))
    for y, rz in ((.80, 1.2), (.44, -1.6)):
        m.box((0, y, .095), (2.12, .105, .06), P.mix(P.WOOD, P.WOOD_PALE, .35), rot("z", rz))
        m.box((0, y + .075, .10), (2.02, .05, .085), P.SNOW, rot("z", rz), (.97, .4))
    return m, dict(dist=.5, strength=.55, ground=0.0)


def crate():
    """Supply crate, ~0.9 m, corner boards and an ember stencil mark, snow on the lid."""
    m = Mesh()
    s = .84
    m.box((0, s / 2, 0), (s, s, s), P.WOOD_PALE)
    b, t = .13, .045
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * (s / 2 - b / 2 + t / 2 + .01), s / 2, sz * (s / 2 - b / 2 + t / 2 + .01)), (b + t, s + .05, b + t), P.WOOD)
    for y in (.07, s - .07):
        m.box((0, y, s / 2 + t / 2 - .01), (s - .2, .13, t), P.WOOD)
        m.box((0, y, -s / 2 - t / 2 + .01), (s - .2, .13, t), P.WOOD)
        m.box((s / 2 + t / 2 - .01, y, 0), (t, .13, s - .2), P.WOOD)
        m.box((-s / 2 - t / 2 + .01, y, 0), (t, .13, s - .2), P.WOOD)
    for sz in (1, -1):
        z = sz * (s / 2 + .006)
        pts = [(-.2, .30), (-.07, .52), (0, .42), (.10, .58), (.22, .30), (.15, .30), (.09, .45), (.0, .31), (-.07, .40), (-.13, .30)]
        q = m.add_v([[x * sz, y, z] for x, y in pts])
        m.add_f([q + i for i in range(len(pts))][::-1], P.EMBER, 0)
    m.box((0.01, s + .055, 0), (s + .02, .10, s + .02), P.SNOW, None, (.80, .80))
    return m, dict(dist=.5, strength=.55, ground=0.0)


def lantern():
    """Trail lantern: storm lamp hanging from a crooked post."""
    m = Mesh()
    m.tube([(0, -.2, 0), (.02, .9, 0), (-.02, 1.85, 0)], [.075, .062, .055], P.WOOD, 5, smooth=False)
    m.tube([(-.04, 1.70, 0), (.44, 1.86, 0)], [.036, .03], P.WOOD, 4, smooth=False)
    m.box((.0, 1.90, 0), (.17, .08, .17), P.SNOW, None, (.6, .6))
    x, y = .38, 1.40
    m.tube([(x, y + .40, 0), (x, y + .30, 0)], [.012, .012], P.CHARCOAL, 3)
    m.loft([ring((x, y + .19, 0), .125, .125, 6), ring((x, y + .27, 0), .055, .055, 6), ring((x, y + .31, 0), .05, .05, 6)],
           [P.CHARCOAL] * 3, smooth=False)
    m.loft([ring((x, y - .04, 0), .088, .088, 6), ring((x, y + .19, 0), .078, .078, 6)], [P.GLOW, P.GLOW_HOT], cap0=False, cap1=False, smooth=False, em=[1.0, 1.0])
    m.loft([ring((x, y - .09, 0), .115, .115, 6), ring((x, y - .04, 0), .105, .105, 6)], [P.CHARCOAL] * 2, smooth=False)
    for i in range(3):
        a = 2 * math.pi * i / 3
        m.box((x + .092 * math.cos(a), y + .075, .092 * math.sin(a)), (.016, .24, .016), P.CHARCOAL)
    return m, dict(dist=.4, strength=.55, ground=0.0)


def birch_lod(H, lean, seed):
    """From 62 m: the white stem and a scatter of gold."""
    rnd = random.Random(seed)
    m = Mesh()
    ang = rnd.random() * 6.28          # the same first draw as birch(), so it leans the same way
    r = .205 * (H / 6) ** .9
    c = [birch_line(H, lean, ang, u) for u in (0, 1.0)]
    m.loft([ring(c[0], r * 1.05, r * 1.05, 3), ring(c[1], r * .16, r * .16, 3)], [P.BIRCH, P.mix(P.BIRCH, P.TWIG, .5)], cap0=False, cap1=False)
    for k in range(24):          # one triangle to a leaf: from here only their number and colour count
        u = .44 + .56 * k / 23
        a = k * 2.4 + .6
        L = H * (.36 - .28 * u) * rnd.uniform(.45, 1.1)
        p = birch_line(H, lean, ang, u) + np.array([math.cos(a) * L, L * rnd.uniform(.2, .7), math.sin(a) * L])
        d = np.array([rnd.uniform(-1, 1), rnd.uniform(-.5, .5), rnd.uniform(-1, 1)])
        d *= H * rnd.uniform(.085, .115) / np.linalg.norm(d)
        w = np.cross(d, [rnd.uniform(-.6, .6), 1, rnd.uniform(-.6, .6)]) * .55
        q = m.add_v([p - w, p + w, p + d])
        m.add_f([q, q + 1, q + 2], GOLD[min(int(rnd.random() ** 1.3 * 4), 3)], 0)
    return m, dict(ao=False)


def rail_fence():
    """Split-rail zigzag section, 3 m, for the hamlet and lake road."""
    m = Mesh()
    for x in (-1.5, 1.5):
        m.box((x, .5, 0), (.14, 1.3, .13), P.WOOD_DARK, euler(0, 10 * x, 2), (.8, .8))
        m.box((x, 1.18, 0), (.18, .08, .18), P.SNOW, None, (.6, .6))
    for k, (y0, y1) in enumerate(((.30, .36), (.62, .58), (.92, .96))):
        z = .09 if k % 2 else -.09
        m.tube([(-1.62, y0, z), (0, (y0 + y1) / 2 + .02, z), (1.62, y1, z)], [.055, .062, .05], P.mix(P.WOOD, P.WOOD_PALE, .3 * k), 5, smooth=False)
    m.box((0, 1.02, -.09), (2.8, .06, .10), P.SNOW, rot("z", .7), (.97, .4))
    return m, dict(dist=.5, strength=.55, ground=0.0)


def barrel():
    m = Mesh()
    r = [(0, .29), (.14, .335), (.42, .36), (.70, .335), (.84, .29)]
    n = 9
    for i in range(len(r) - 1):
        m.loft([ring((0, r[i][0], 0), r[i][1], r[i][1], n), ring((0, r[i + 1][0], 0), r[i + 1][1], r[i + 1][1], n)],
               [P.mix(P.WOOD, P.WOOD_PALE, .25 * (i % 2))] * 2, cap0=False, cap1=False, smooth=False)
    for y in (.15, .67):
        m.loft([ring((0, y - .035, 0), .352, .352, n), ring((0, y + .035, 0), .352, .352, n)], [P.CHARCOAL] * 2, cap0=False, cap1=False, smooth=False)
    m.loft([ring((0, .84, 0), .31, .31, n), ring((.02, .95, 0), .20, .20, n)], [P.SNOW] * 2, cap0=False, smooth=False)
    return m, dict(dist=.4, strength=.55, ground=0.0)


def woodpile():
    rnd = random.Random(8)
    m = Mesh()
    for row in range(4):
        for i in range(6 - row % 2):
            x = -.75 + i * .30 + (.15 if row % 2 else 0)
            r = rnd.uniform(.125, .15)
            y = .14 + row * .255
            z = rnd.uniform(-.04, .04)
            m.loft([ring((x, y, z + .45), r, r, 5, phase=rnd.random(), frame=rot("x", 90)), ring((x, y, z - .45), r, r, 5, phase=rnd.random() * .2, frame=rot("x", 90))][::-1],
                   [P.WOOD, P.WOOD], smooth=False, capcol=P.mix(P.WOOD_PALE, P.IVORY, .35))
    m.box((0.02, 1.13, 0), (1.55, .16, .95), P.SNOW, rot("z", -2), (.8, .75))
    return m, dict(dist=.4, strength=.55, ground=0.0)


def banner():
    """Trail banner on a leaning pole."""
    from structures import banner_cloth
    from wo.build import B
    b = B(3)
    b.m.tube([(0, -.3, 0), (.04, 3.4, 0)], [.065, .05], P.WOOD, 5, smooth=False)
    b.beam((-.08, 3.2, .02), (.92, 3.24, .02), .06, .06, P.WOOD)
    banner_cloth(b, (.50, 3.12, .05), .78, 2.0)
    b.m.box((.0, .06, 0), (.6, .22, .6), P.SNOW, None, (.4, .4))
    return b.m, dict(dist=.4, strength=.55)


def scarf_branch():
    """The torn ember scarf caught on a snowy birch bough. Origin at the trunk, bough at eye height."""
    m = Mesh()
    m.tube([(0, -.3, 0), (.02, 2.2, 0), (-.05, 4.6, .05), (.05, 6.6, .1)], [.24, .19, .12, .03], [P.mix(P.BIRCH, P.BIRCH_MARK, .4), P.BIRCH, P.BIRCH, P.TWIG], 7, cap0=False)
    m.tube([(.05, 1.95, 0), (.75, 2.25, .10), (1.7, 2.62, .05), (2.5, 3.1, .2)], [.085, .06, .035, .01], [P.BIRCH_MARK, P.TWIG, P.TWIG, P.TWIG], 5, cap0=False, cap1=False)
    m.tube([(1.2, 2.42, .08), (1.8, 2.45, .5)], [.03, .008], [P.TWIG] * 2, 3, cap0=False, cap1=False)
    m.box((.75, 2.35, .08), (1.2, .08, .12), P.SNOW, rot("z", 21), (.9, .4))
    for y, a, s in ((.5, .4, .16), (1.1, 1.8, .13), (1.6, -.6, .14), (2.7, .9, .11), (3.4, -.3, .09)):
        r = .235 - y * .022
        q = [[math.sin(a + t) * r * k, y + dy, math.cos(a + t) * r * k] for t, dy, k in ((-.6, 0, 1.0), (0, -s * .5, 1.07), (.6, 0, 1.0), (0, s * .6, 1.07))]
        i = m.add_v(q)
        m.add_f([i, i + 1, i + 2, i + 3], P.BIRCH_MARK, 0)
    x = 1.12
    strips = [[(x - .15, 2.50, .16), (x + .17, 2.62, .16), (x + .15, 2.05, .24), (x - .13, 1.98, .24)],
              [(x - .13, 1.98, .24), (x + .15, 2.05, .24), (x + .20, 1.52, .16), (x - .05, 1.50, .16)],
              [(x - .05, 1.50, .16), (x + .20, 1.52, .16), (x + .14, 1.12, .22), (x + .06, 1.24, .22)],
              [(x - .15, 2.50, .00), (x + .17, 2.62, .00), (x + .11, 2.16, -.07), (x - .13, 2.10, -.07)],
              [(x - .13, 2.10, -.07), (x + .11, 2.16, -.07), (x + .02, 1.80, -.04), (x - .06, 1.94, -.04)],
              [(x - .15, 2.50, .16), (x - .15, 2.50, .0), (x + .17, 2.62, .0), (x + .17, 2.62, .16)]]
    for k, s in enumerate(strips):
        c = [P.EMBER, P.EMBER_LIGHT, P.EMBER, P.EMBER_DARK, P.EMBER_DARK, P.EMBER_LIGHT][k]
        i = m.add_v(s)
        m.add_f([i + 3, i + 2, i + 1, i], c, 0)
        m.add_f([i, i + 1, i + 2, i + 3], P.mix(c, P.EMBER_DARK, .4), 0)
    return m, dict(dist=.5, strength=.55)


def _book(cover, page, mark, w=.24, h=.045, d=.32):
    m = Mesh()
    m.box((0, h / 2, 0), (w, h, d), cover)
    m.box((.008, h / 2, 0), (w, h * .72, d * .94), page)
    m.box((-.02, h + .003, .02), (w * .45, .006, d * .3), mark)
    m.box((w * .28, h + .003, 0), (.02, .008, d), mark)
    return m, dict(dist=.1, strength=.55)


def journal():
    m = Mesh()
    for s in (-1, 1):
        m.box((s * .125, .018, 0), (.25, .035, .33), P.LEATHER, rot("z", s * -3))
        m.box((s * .120, .040, 0), (.225, .018, .30), P.WINTER_SUN, rot("z", s * -4))
        for i in range(4):
            m.box((s * .118, .0505, -.09 + .055 * i), (.16 - .03 * (i == 3), .002, .012), P.SHADOW, rot("z", s * -4))
    m.box((.02, .046, .10), (.03, .012, .22), P.EMBER)
    return m, dict(dist=.1, strength=.55)


def ledger():
    return _book(P.TEAL_DARK, P.IVORY, P.BRASS, .30, .07, .40)


def radio():
    m = Mesh()
    m.box((0, .15, 0), (.46, .30, .20), P.TEAL, None, (.97, .92), bevel=.025)
    m.box((-.10, .16, .098), (.18, .18, .02), P.CHARCOAL)
    for i in range(4):
        m.box((-.10, .10 + .04 * i, .110), (.16, .012, .008), P.STEEL)
    m.box((.12, .21, .100), (.15, .07, .02), P.GLOW, None, em=.9)
    for x in (.07, .17):
        m.tube([(x, .10, .09), (x, .10, .125)], [.030, .026], P.BRASS, 6, smooth=False)
    m.tube([(.18, .29, -.05), (.26, .62, -.05)], [.008, .005], P.STEEL_LIGHT, 3)
    m.tube([(-.16, .30, 0), (-.13, .36, 0), (.13, .36, 0), (.16, .30, 0)], [.012] * 4, P.LEATHER, 4)
    return m, dict(dist=.15, strength=.55)


def tape():
    m = Mesh()
    m.box((0, .025, 0), (.30, .05, .22), P.STEEL_LIGHT, None, bevel=.01)
    m.box((0, .051, .0), (.26, .006, .17), P.CHARCOAL)
    for x in (-.065, .065):
        m.tube([(x, .05, 0), (x, .062, 0)], [.055, .055], P.EMBER, 8, smooth=False)
        m.tube([(x, .06, 0), (x, .068, 0)], [.018, .018], P.IVORY, 6, smooth=False)
    m.box((0, .056, .085), (.16, .006, .03), P.WINTER_SUN)
    return m, dict(dist=.1, strength=.55)


def satchel():
    m = Mesh()
    m.box((0, .15, 0), (.42, .30, .18), P.LEATHER, None, (.90, .80), bevel=.03)
    m.box((0, .235, .035), (.44, .16, .17), P.LEATHER_LIGHT, rot("x", -8), (.92, .9), bevel=.02)
    for x in (-.11, .11):
        m.box((x, .17, .115), (.035, .15, .02), P.LEATHER_DARK)
        m.box((x, .15, .127), (.045, .035, .015), P.BRASS)
    m.tube([(-.21, .26, 0), (-.30, .10, .10), (-.22, .02, .26), (.05, .015, .30), (.26, .03, .20), (.21, .26, 0)], [.014] * 6, P.LEATHER_DARK, 4)
    q = m.add_v([(-.08, .235, .128), (-.02, .295, .118), (.0, .26, .123), (.03, .31, .116), (.09, .235, .128)])
    m.add_f([q, q + 4, q + 3, q + 2, q + 1], P.EMBER, 0)
    return m, dict(dist=.15, strength=.55, ground=0.0)


def map_note():
    m = Mesh()
    xs = [-.21, -.07, .07, .21]
    ys = [.012, .035, .008, .03]
    for i in range(3):
        q = m.add_v([(xs[i], ys[i], .15), (xs[i + 1], ys[i + 1], .15), (xs[i + 1], ys[i + 1], -.15), (xs[i], ys[i], -.15)])
        m.add_f([q, q + 1, q + 2, q + 3], P.mix(P.WINTER_SUN, P.IVORY, .3 * i), 0)
        m.add_f([q + 3, q + 2, q + 1, q], P.IVORY_DARK, 0)
    m.box((-.02, .030, .02), (.30, .003, .012), P.EMBER, rot("y", 25))
    for a in (45, -45):
        m.box((.12, .030, -.07), (.07, .004, .014), P.EMBER, rot("y", a))
    q = m.add_v([(-.17, .04, -.03), (-.12, .045, -.10), (-.07, .042, -.03)])
    m.add_f([q, q + 2, q + 1], P.SHADOW, 0)
    return m, dict(ao=False)


def crystal_prism():
    """Cut prism on a brass foot: the observatory's signal key."""
    m = Mesh()
    m.loft([ring((0, 0, 0), .13, .13, 6), ring((0, .05, 0), .10, .10, 6), ring((0, .09, 0), .05, .05, 6)], [P.BRASS] * 3, smooth=False)
    a, b_ = P.lin("#BFEAF0"), P.lin("#F2C9D2")
    r0, r1, r2 = ring((0, .10, 0), .05, .05, 6), ring((0, .20, 0), .115, .115, 6), ring((0, .42, 0), .085, .085, 6)
    m.loft([r0, r1, r2, ring((.01, .52, 0), .008, .008, 6)], [a, a, b_, P.WINTER_SUN], smooth=False, em=.45)
    return m, dict(ao=False)


KIT = {
    **VG.MODELS, **CO.MODELS,
    "spruce_a": BO.spruce_asym, "spruce_b": BO.spruce_laden, "spruce_c": BO.fir,
    "birch_a": lambda: birch(4, 8.8, .9, 8, 18),
    "birch_b": lambda: birch(9, 7.2, -.8, 7, 19),
    "birch_c": lambda: birch(14, 5.2, 1.0, 6, 20),
    "spruce_a_lod": lambda: BO.conifer_lod(11.0, 2.6, 6, .15, (.9, .1), (-.7, 0), .9, 3), "spruce_b_lod": lambda: BO.conifer_lod(9.0, 2.5, 6, .13, (.2, .1), snow=1.0, seed=5),
    "spruce_c_lod": lambda: BO.conifer_lod(10.5, 1.8, 8, .12, snow=.8, seed=8, n=3),
    "birch_a_lod": lambda: birch_lod(8.8, .9, 4), "birch_b_lod": lambda: birch_lod(7.2, -.8, 9), "birch_c_lod": lambda: birch_lod(5.2, 1.0, 14),
    "rock_a": lambda: hull_rock(3, (1.55, 1.05, 1.2), 26),
    "rock_b": lambda: hull_rock(8, (.95, 1.6, .9), 24),
    "rock_c": lambda: hull_rock(15, (.70, .46, .6), 18),
    "snowbank_a": lambda: snowbank(2, 5.4, 2.6, .85, .12),
    "snowbank_b": lambda: snowbank(6, 3.4, 1.9, .6, -.15),
    "shrub_a": BO.dwarf_birch, "berry_a": BO.lingonberry, "grass_tuft": BO.grass,
    "pine_a": BO.pine, "pine_a_lod": BO.pine_lod, "trunk_a": BO.dead_trunk, "trunk_a_lod": BO.dead_trunk_lod, "sapling_a": BO.sapling,
    "sapling_a_lod": lambda: BO.conifer_lod(2.3, .95, 4, .10, seed=4, n=3, wood=.05),
    "rushes_a": BO.rushes, "heather_a": BO.heather, "branch_a": BO.fallen_branch, "moss_a": BO.frosted_moss, "reeds_a": BO.icy_reeds, "willow_a": BO.willow,
    "rushes_a_lod": lambda: BO.tuft_lod(P.GRASS, .10, 1.1, .1), "heather_a_lod": lambda: BO.tuft_lod(BO.HEATHER, .30, .26, .35), "branch_a_lod": lambda: BO.tuft_lod(BO.BARK, .45, .25, .2),
    "moss_a_lod": lambda: BO.tuft_lod(BO.MOSS, .40, .28, .35), "reeds_a_lod": lambda: BO.tuft_lod(BO.ICE, .10, .9, .2), "willow_a_lod": lambda: BO.tuft_lod(BO.TWIG_RED, .28, .9, .2),
    "fence": fence, "rail_fence": rail_fence, "crate": crate, "barrel": barrel, "woodpile": woodpile, "lantern": lantern,
    "banner": banner, "scarf_branch": scarf_branch,
    "journal": journal, "ledger": ledger, "radio": radio, "tape": tape, "satchel": satchel, "map_note": map_note, "crystal_prism": crystal_prism,
}
COLLIDERS = {
    "verge_a": {"shape": "box", "size": [1.6, 1.15, 1.25]}, "verge_b": {"shape": "box", "size": [3.0, .30, .42]}, "terrain_drift": None, "verge_d": {"shape": "box", "size": [2.5, 2.1, 1.35]},
    "spruce_a": {"shape": "cylinder", "r": .34, "h": 6.0}, "spruce_b": {"shape": "cylinder", "r": .30, "h": 5.0}, "spruce_c": {"shape": "cylinder", "r": .24, "h": 5.0},
    "pine_a": {"shape": "cylinder", "r": .42, "h": 2.2}, "trunk_a": {"shape": "cylinder", "r": .42, "h": 6.0}, "sapling_a": None,
    "birch_a": {"shape": "cylinder", "r": .24, "h": 6.0}, "birch_b": {"shape": "cylinder", "r": .20, "h": 5.0}, "birch_c": {"shape": "cylinder", "r": .16, "h": 4.0},
    "rock_a": {"shape": "box", "size": [2.3, 1.5, 1.8]}, "rock_b": {"shape": "box", "size": [1.4, 2.4, 1.3]}, "rock_c": {"shape": "box", "size": [1.0, .6, .85]},
    "fence": {"shape": "box", "size": [2.2, 1.1, .3]}, "rail_fence": {"shape": "box", "size": [3.2, 1.1, .3]},
    "crate": {"shape": "box", "size": [.95, .95, .95]}, "barrel": {"shape": "cylinder", "r": .36, "h": .9}, "woodpile": {"shape": "box", "size": [1.8, 1.15, .95]},
    "lantern": {"shape": "cylinder", "r": .12, "h": 1.9}, "banner": {"shape": "cylinder", "r": .10, "h": 3.3}, "scarf_branch": {"shape": "cylinder", "r": .26, "h": 5.0},
}


def build(name, path):
    m, bk = KIT[name]()
    from manifest import BOTANY
    return save_single(path, name, m, BO.GEN if name in BOTANY else VG.GEN if name in VG.MODELS else GEN, double=name in ("grass_tuft",), **bk)
