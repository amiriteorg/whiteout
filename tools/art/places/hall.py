"""The Hall under the lake. Pieces on a 6 m grid, dark stone that glacial ice has grown over. Every channel cut into the stone is one node, Channels:
hide it and the cuts are dark.
Grid: floor, vault and stair fill a cell and stand at its middle. Wall, niche and arch stand on the middle of a cell's edge with the room at +Z.
Pillar and corner stand on the grid's crossings. The vault springs at 4.1 m and closes at 7 m; the stair rises towards -Z."""
from craft import *

GEN = "tools/art/places/hall.py"
H, SPRING, HEAD = 7.0, 4.1, 6.6
PALE = (lin("#5D6A7E"), lin("#68748A"), lin("#556178"))
DARK = lin("#1B2230")
DEEP = tuple(c * 1.22 for c in DEEP)


def icefall(m, tops, lens, out=.22, n=(0, 0, 1), em=.10):
    """Ice that has come down a wall and stopped: a row of ridged tongues hanging from the points `tops`."""
    n = unit(n)
    r = m.r
    for i in range(len(tops) - 1):
        a, b = np.asarray(tops[i], float), np.asarray(tops[i + 1], float)
        L = lens[i]
        o = out * r.uniform(.6, 1.2)
        c = (a + b) / 2
        s = (b - a) / 2
        k = r.uniform(.45, .75)
        A, B_, T = a - UP * L * k * r.uniform(.8, 1.1), b - UP * L * k * r.uniform(.8, 1.1), c + s * r.uniform(-.5, .5) - UP * L
        p0, p1 = c + n * o * .55 + UP * .02, c + n * o - UP * L * k * r.uniform(.7, 1.0) + s * r.uniform(-.4, .4)
        c0, c1, c2 = mix(ICE_DEEP, ICE, r.uniform(0, .5)), mix(ICE, ICE_PALE, r.uniform(.1, .5)), ICE_PALE
        nl, nr = n - unit(s) * .8, n + unit(s) * .8
        m.face([a, A, p1, p0], [c0, c0, c1, c2], em, n=nl)
        m.face([b, B_, p1, p0], [c0 * .8, c0 * .8, c1 * .9, c1], em, n=nr)
        m.face([A, T, p1], [c0, c1, c1], em, n=nl)
        m.face([B_, T, p1], [c0 * .8, c1 * .9, c1 * .9], em, n=nr)
        m.face([a, p0, b], c2, em, n=UP)


def icefoot(m, c, rx, rz, h, n=7, em=.08):
    """Ice that has spread over the floor, thick in the middle."""
    r = m.r
    c = np.asarray(c, float)
    R = [[c + [math.cos(a) * rx * k * r.uniform(.8, 1.15), y, math.sin(a) * rz * k * r.uniform(.8, 1.15)] for a in np.arange(n) * 2 * PI / n] for k, y in ((1.0, .012), (.52, h * .75))]
    t = c + [0, h, 0]
    for i in range(n):
        j = (i + 1) % n
        k = r.uniform(.8, 1.15)
        m.face([R[0][i], R[0][j], R[1][j], R[1][i]], [np.minimum(ICE_PALE * k, 1), np.minimum(ICE_PALE * k, 1), ICE * k, ICE * k], em, n=UP)
        m.face([R[1][i], R[1][j], t], [ICE * k, ICE * k, ICE_DEEP * 1.2], em, n=UP)


def groove(p, ch, lines, wd, M=E, t=(0, 0, 0)):
    """A channel: a dark cut in the stone, and the light in it on the Channels node."""
    p.m.strokes(lines, wd * 1.9, DARK, M, t, lift=.006)
    ch.strokes(lines, wd, RUNE_D, M, t, em=.92, lift=.012)


def plinth(m, y0, y1, d, n, x0=-3.0, x1=3.0, z=0.0, col=PALE, gap=.02):
    w = (x1 - x0) / n
    for i in range(n):
        m.bar((x0 + w * (i + .5), (y0 + y1) / 2, z + d / 2 - .1), (w - gap, y1 - y0, d + .2), (lambda c: {"Y": np.minimum(c * 1.35, 1), "Z": c, "x": c, "X": c, "y": c * .6})(m.tone(col, .08)), skip="z", tap=(1, .94))


def frame_wall(p, rows, gap=None, back=True):
    """What every wall piece shares: plinth, great blocks, a string course, the rough side and the ends."""
    m = p.m
    for x0, x1, n in [(-3, 3, 3)] if gap is None else [(-3, -gap[0], 1), (gap[0], 3, 1)]:
        plinth(m, 0, .55, .20, n, x0, x1)
    st = dict(proud=.34, relief=.07, gap=.022, back=DARK)
    if gap is None:
        m.masonry([(-3, .55, 0), (3, .55, 0), (3, 5.5, 0), (-3, 5.5, 0)], rows, 3, DEEP, **st)
    else:       # stones either side of an opening `gap` = (half its width, its height), and over it
        for x0, x1 in ((-3, -gap[0]), (gap[0], 3)):
            m.masonry([(x0, .55, 0), (x1, .55, 0), (x1, gap[1], 0), (x0, gap[1], 0)], rows - 2, 2, DEEP, **st)
        m.masonry([(-3, gap[1], 0), (3, gap[1], 0), (3, 5.5, 0), (-3, 5.5, 0)], 2, 3, DEEP, **st)
    plinth(m, 5.5, 5.86, .16, 4)
    m.masonry([(-3, 5.86, 0), (3, 5.86, 0), (3, H, 0), (-3, H, 0)], 1, 4, DEEP, proud=0, gap=.022, back=DARK)
    if back:
        for i in range(3):
            m.face([(3, i * H / 3, -.8), (-3, i * H / 3, -.8), (-3, (i + 1) * H / 3, -.8), (3, (i + 1) * H / 3, -.8)], m.tone(DEEP, .08) * .8, n=[0, 0, -1])
    for x in (-3, 3):
        m.face([(x, 0, 0), (x, 0, -.8), (x, H, -.8), (x, H, 0)], DEEP[1] * .8, n=[x, 0, 0])
    m.face([(-3, H, 0), (3, H, 0), (3, H, -.8), (-3, H, -.8)], DEEP[2], n=UP)


def hall_floor(p):
    """Paving with the channels every cell shares: they leave through the middle of each edge."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    r = m.r
    m.face([(-3, -.03, 3), (3, -.03, 3), (3, -.03, -3), (-3, -.03, -3)], DARK, n=UP)
    g = .022
    # ring of the middle, then slabs cut to it
    n, R0, R1 = 12, .62, 1.62
    ring_ = lambda rad, k: np.array([math.cos(PI / n + k * 2 * PI / n) * rad, 0, math.sin(PI / n + k * 2 * PI / n) * rad])
    for i in range(n):
        c = m.tone(PALE, .10)
        a, b, c_, d = ring_(R0 + g, i + .012), ring_(R0 + g, i + .988), ring_(R1 - g, i + .992), ring_(R1 - g, i + .008)
        m.face([a, b, c_, d], [c * .9, c * .9, c * 1.06, c * 1.06], n=UP)
    m.face([ring_(R0 - .02, i) for i in range(n)], m.tone(DEEP, .05) * 1.1, n=UP)
    # the square round it: four sides of three slabs, four corners
    xs = [-3, -1.0, 1.0, 3]
    for q in range(4):
        M = rot("y", 90 * q)
        put = lambda x, z: M @ np.array([x, r.uniform(-.008, .004), z])
        for x0, x1 in ((-1.62, -.07), (.07, 1.62)):
            c = m.tone(DEEP, .12) * 1.12
            m.face([put(x0 + g, 3 - g), put(x1 - g, 3 - g), put(x1 - g, 2.32), put(x0 + g, 2.32)], [c * 1.05, c, c * .92, c], n=UP)
        for s in (-1, 1):
            c = m.tone(DEEP, .12) * 1.12
            m.face([put(s * x, z) for x, z in ((.07, 2.32 - g), (.07, 1.585), (.42, 1.585), (1.165, 1.165), (1.62 - g, 1.62 - g), (1.62 - g, 2.32 - g))], [c, c, c * .95, c * .92, c, c * 1.05], n=UP)
        for (x0, x1, z0, z1) in ((1.62, 3, 1.62, 3),):
            zm = r.uniform(2.1, 2.5)
            for a, b in ((z0, zm), (zm, z1)):
                c = m.tone(DEEP, .13) * 1.12
                m.face([put(x0 + g, b - g), put(x1 - g, b - g), put(x1 - g, a + g), put(x0 + g, a + g)], [c, c * 1.06, c, c * .93], n=UP)
    for x, z in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        m.face([(x * 3 + z * 3, 0, z * 3 - x * 3), (x * 3 - z * 3, 0, z * 3 + x * 3), (x * 3 - z * 3, -.5, z * 3 + x * 3), (x * 3 + z * 3, -.5, z * 3 - x * 3)], DEEP[1] * .8, n=(x, 0, z))
    F = rot("x", -90)
    for q in range(4):
        M = rot("y", 90 * q) @ F
        m.strokes([[(0, -2.947), (0, -.66)]], .1045, DARK, M, lift=.006)
        ch.strokes([[(0, -2.972), (0, -.66)]], .055, RUNE_D, M, em=.92, lift=.012)
    groove(p, ch, [[(math.cos(a) * .64, math.sin(a) * .64) for a in np.arange(13) * PI / 6]], .050, F, (0, 0, 0))
    s = .34
    groove(p, ch, [[(x * s, y * s) for x, y in ln] for ln in (MARKS["listener"][1:6])], .040, F, (0, .002, .02))
    icefoot(m, (-1.75, -.004, -1.9), 1.0, .85, .055)
    icefoot(m, (2.25, -.004, 1.3), .55, .8, .035, 6)
    p.wall((0, -.25, 0), (6, .5, 6))


def hall_wall(p):
    """Great blocks, one sign as tall as a person, and a channel that runs from piece to piece at the height of a hand."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    frame_wall(p, 5)
    m.cut([(-.95, 0), (.95, 0), (1.08, .4), (1.08, 2.5), (.70, 3.05), (0, 3.35), (-.70, 3.05), (-1.08, 2.5), (-1.08, .4)], .0, .13, lin("#5A667C"), t=(0, 1.72, 0), ch=.05, edge=lin("#7F8BA0"), side=DEEP[1] * .7, back=False)
    s = 1.02
    groove(p, ch, [[(x * s, y * s) for x, y in ln] for ln in MARKS["listener"]], .062, E, (0, 3.30, .13))
    for x0, x1 in ((-3, -1.35), (1.35, 3)):
        m.bar(((x0 + x1) / 2, 1.30, .045), (x1 - x0, .20, .09), m.tone(PALE, .05), skip="z")
        groove(p, ch, [[(x0, 0), (x1, 0)]], .05, E, (0, 1.30, .09))
    for s_ in (-1, 1):
        groove(p, ch, [[(s_ * 1.35, 1.30), (s_ * 1.22, 1.30), (s_ * 1.22, .62)]], .05, E, (0, 0, .085))
    xs = np.linspace(-3, -1.2, 5)
    icefall(m, [(x, H - .9 - .12 * i, .12) for i, x in enumerate(xs)], [3.4, 2.5, 3.0, 1.5], .30)
    icefall(m, [(x, 5.55, .16) for x in (1.6, 2.1, 2.55, 3.0)], [1.2, .8, 1.9], .20)
    icefoot(m, (-2.1, .0, .28), .75, .5, .26, 6)
    p.wall((0, H / 2, -.36), (6, H, .84))
    p.wall((0, .27, .05), (6, .55, .30))


def hall_wall_niche(p):
    """One of them stood here. The frost still shows where."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    w, y0, sp, top, D = .82, .34, 2.35, 3.15, 1.10
    frame_wall(p, 5, (1.05, 3.45), back=False)
    arc = [(-w, y0), (-w, sp)] + [(-w * math.cos(a), sp + (top - sp) * math.sin(a)) for a in np.linspace(0, PI, 7)[1:-1]] + [(w, sp), (w, y0)]
    # cut-out: hood stones, jambs, the hollow itself
    k = 1.34
    out = [(-w * k, 0), (-w * k, sp)] + [(-w * k * math.cos(a), sp + (top - sp + .28) * math.sin(a)) for a in np.linspace(0, PI, 7)[1:-1]] + [(w * k, sp), (w * k, 0)]
    arc0 = [(-w, 0)] + arc[1:-1] + [(w, 0)]
    for i in range(len(arc) - 1):
        c = m.tone(PALE, .09)
        q = [np.array([*arc0[i], .16]), np.array([*arc0[i + 1], .16]), np.array([*out[i + 1], .16]), np.array([*out[i], .16])]
        m.face(q, [c * .85, c * .85, c * 1.1, c * 1.1], n=[0, 0, 1])
        o = np.array([(out[i][0] + out[i + 1][0]) / 2, (out[i][1] + out[i + 1][1]) / 2 - 1.8, 0])
        m.face([q[3], q[2], q[2] - [0, 0, .3], q[3] - [0, 0, .3]], np.minimum(c * 1.25, 1), n=o)
        a, b = np.array([*arc[i], .16]), np.array([*arc[i + 1], .16])
        a2, b2 = a * [.86, 1, 0] - [0, 0, D], b * [.86, 1, 0] - [0, 0, D]
        m.face([a, b, b2, a2], [c * .7, c * .7, DARK, DARK], n=[0, 1.7, 0] - (a + b) / 2 * [1, 1, 0])
    bk = [np.array([x * .86, y, -D]) for x, y in arc]
    m.face(bk, [mix(DARK, PALE[0], .75 if y < 2 else .35) for _, y in arc], n=[0, 0, 1])
    for s_ in (-1, 1):       # the stones the hood is let into
        m.face([(s_ * 1.06, 3.46, 0), (s_ * .01, 3.46, 0)] + [(s_ * w * 1.3 * math.cos(a), sp + (top - sp + .22) * math.sin(a), 0) for a in (PI / 2, PI / 4, 0)], m.tone(DEEP, .10), n=[0, 0, 1])
    m.bar((0, y0 / 2, .14), (w * 2.05, y0, .56), {"Y": lin("#8794A8"), "Z": PALE[0], "x": PALE[1], "X": PALE[1]}, skip="zy")
    m.face([(-w, y0, -.1), (w, y0, -.1), (w * .86, y0, -D), (-w * .86, y0, -D)], [PALE[1], PALE[1], DEEP[1], DEEP[1]], n=UP)
    # what is left of whoever stood here: a shape in rime
    s = [(-.26, .0), (-.34, .9), (-.40, 1.42), (-.20, 1.62), (-.16, 1.86), (0, 1.98), (.16, 1.86), (.20, 1.62), (.40, 1.42), (.34, .9), (.26, .0)]
    m.face([(x, y0 + .02 + y, -D + .02) for x, y in s], [mix(ICE_DEEP, ICE_PALE, .30 + .35 * (y / 2)) for _, y in s], .10, n=[0, 0, 1])
    groove(p, ch, [[(x * .22, y * .22) for x, y in ln] for ln in MARKS["ear"]], .040, E, (0, y0 + 1.62, -D + .02))
    for s_ in (-1, 1):
        groove(p, ch, [[(s_ * 3, 1.30), (s_ * 1.16, 1.30), (s_ * 1.16, .10)]], .05, E, (0, 0, .165))
        m.bar((s_ * 2.07, 1.30, .08), (1.86, .20, .165), m.tone(PALE, .05), skip="z")
    icefall(m, [(x, 3.42 - .3 * abs(x), .17) for x in (-.80, -.42, .02, .40)], [.95, .55, 1.15], .12)
    icefall(m, [(x, 5.55, .16) for x in (1.5, 2.0, 2.5, 3.0)], [1.7, 2.6, 1.4], .24)
    icefoot(m, (.95, .0, .50), .70, .42, .20, 6)
    for i in range(2):
        m.face([(3, i * H / 2, -1.3), (-3, i * H / 2, -1.3), (-3, (i + 1) * H / 2, -1.3), (3, (i + 1) * H / 2, -1.3)], m.tone(DEEP, .08) * .8, n=[0, 0, -1])
    for x in (-3, 3):
        m.face([(x, 0, -.8), (x, 0, -1.3), (x, H, -1.3), (x, H, -.8)], DEEP[1] * .8, n=[x, 0, 0])
    m.face([(-3, H, -.8), (3, H, -.8), (3, H, -1.3), (-3, H, -1.3)], DEEP[2], n=UP)
    p.points["Stand"] = (0, y0, -.45)
    for s_ in (-1, 1):
        p.wall((s_ * (3 + w) / 2, H / 2, -.60), (3 - w, H, 1.36))
        p.wall((s_ * (3 + w) / 2, .27, .05), (3 - w, .55, .30))
    p.wall((0, (top + H) / 2, -.60), (w * 2, H - top, 1.36))
    p.wall((0, y0 / 2, -.44), (w * 2, y0, 1.70))
    p.wall((0, 1.7, -D - .09), (w * 2, 3.4, .18))


def hall_arch(p):
    """The way from one part of the hall to the next: 3.4 m wide, 5 m under the keystone."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    w, sp, rise, T = 1.7, 2.9, 2.15, .8
    f = lambda a, k: np.array([-math.cos(a) * (w + k), sp + math.sin(a) * (rise + k) + (.16 * (1 - abs(2 * a / PI - 1)) if k >= 0 else 0), 0])
    n = 9
    for i in range(n):
        a0, a1 = PI * i / n + .012, PI * (i + 1) / n - .012
        e = .10 if i == n // 2 else m.r.uniform(0, .04)
        k = .62 + (.18 if i == n // 2 else m.r.uniform(-.03, .05))
        c = m.tone(PALE if i % 2 else DEEP, .08) * 1.05
        P_ = [f(a, q) + [0, 0, z] for a in (a0, a1) for q in (0, k) for z in (.10 + e, -T - .02 - e)]
        m.hull(P_, lambda nn, _, c=c: np.clip(c * (1 + .14 * nn[1] + m.r.uniform(-.04, .04)), 0, 1))
    for s in (-1, 1):
        y = 0
        for i, h in enumerate((.62, .78, .74, .76)):
            d = .20 if i == 0 else .10
            c = m.tone(PALE if i % 2 == 0 else DEEP, .07) * 1.05
            x0, x1 = w - (.10 if i == 0 else 0), w + .66 + (.12 if i % 2 == 0 else 0)
            m.bar((s * (x0 + x1) / 2, y + h / 2, (-T) / 2), (x1 - x0, h - .02, T + 2 * d), {"Y": np.minimum(c * 1.3, 1), "Z": c, "z": c, "x": c * .9, "X": c * .9}, skip="y")
            y += h
        # the masonry beside and above, front and back
        for z, d in ((0, 1), (-T, -1)):
            m.masonry([(s * 3 if s * d < 0 else s * 2.3, 0, z), (s * 2.3 if s * d < 0 else s * 3, 0, z), (s * 2.3 if s * d < 0 else s * 3, sp, z), (s * 3 if s * d < 0 else s * 2.3, sp, z)], 4, 1, DEEP, proud=.2, gap=.02, back=DARK)
        m.face([(s * 3, 0, 0), (s * 3, 0, -T), (s * 3, H, -T), (s * 3, H, 0)], DEEP[1] * .8, n=[s, 0, 0])
    for z, d in ((0, 1), (-T, -1)):
        pr = [(-3, sp)] + [tuple(f(PI * i / 6, .58)[:2]) for i in range(7)] + [(3, sp)]
        for i in range(len(pr) - 1):
            (x0, y0), (x1, y1) = pr[i], pr[i + 1]
            if x1 - x0 < .02:
                continue
            c = m.tone(DEEP, .10)
            ym = 5.5
            if i in (0, len(pr) - 2):
                m.face([(x0, y0, z), (x1, y1, z), (x1, ym - 1.2, z), (x0, ym - 1.2, z)], c, n=[0, 0, d])
                c = m.tone(DEEP, .10)
                m.face([(x0, ym - 1.18, z), (x1, ym - 1.18, z), (x1, ym, z), (x0, ym, z)], c, n=[0, 0, d])
            elif min(y0, y1) < ym:
                m.face([(x0, min(y0, ym), z), (x1, min(y1, ym), z), (x1, ym, z), (x0, ym, z)], c, n=[0, 0, d])
        m.masonry([(-3 * d, 5.86, z), (3 * d, 5.86, z), (3 * d, H, z), (-3 * d, H, z)], 1, 4, DEEP, proud=0, gap=.02, back=DARK)
        c = m.tone(PALE, .06)
        m.bar((0, 5.68, z + d * .03), (6, .36, .26), {"Y": np.minimum(c * 1.3, 1), "Z": c, "z": c, "y": c * .6}, skip="xX" + ("z" if d > 0 else "Z"))
    m.face([(-3, H, 0), (3, H, 0), (3, H, -T), (-3, H, -T)], DEEP[2], n=UP)
    groove(p, ch, [[(x * .20, y * .20) for x, y in ln] for ln in MARKS["ear"]], .040, E, (0, 5.42, .215))
    for s in (-1, 1):
        groove(p, ch, [[(s * 3, 1.30), (s * 2.44, 1.30), (s * 2.44, .10)]], .05, E, (0, 0, .10))
        m.bar((s * 2.72, 1.30, .04), (.56, .20, .12), m.tone(PALE, .05), skip="z")
    a_ = [.30, .55, .82, 1.10, 1.36]
    icefall(m, [f(a, .02) + [0, 0, .06] for a in a_], [1.5, .9, 1.7, .6], .16)
    icefall(m, [f(a, .02) + [0, 0, .06] for a in (2.0, 2.3, 2.62)], [.7, 1.25], .14)
    icefoot(m, (-2.35, 0, .35), .65, .45, .22, 6)
    for s in (-1, 1):
        p.wall((s * 2.36, sp / 2 + .1, -T / 2), (1.28, sp + .2, T + .2))
        p.lump([(s * x, y, z) for x, y in ((1.7, sp), (3, sp), (3, H), (1.38, 4.15), (1.0, 4.62)) for z in (.08, -T - .08)])
        p.lump([(s * x, y, z) for x, y in ((1.0, 4.62), (0, 5.12), (0, H), (3, H)) for z in (.08, -T - .08)])


def hall_pillar(p):
    """Three drums and a capital. The signs go round it one below the other; nobody has read them all."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    n, ph = 8, PI / 8
    for y0, h, s, k in ((0, .30, 1.70, 1.0), (.30, .22, 1.44, .94)):
        c = m.tone(PALE, .06)
        m.bar((0, y0 + h / 2, 0), (s, h, s), {"Y": np.minimum(c * 1.35, 1), **{q: c * v for q, v in zip("xXzZ", (.9, 1.0, .95, 1.05))}}, skip="y", tap=(k, k))
    y = .52
    for i, (h, r0, r1) in enumerate(((1.05, .585, .555), (.98, .565, .54), (.86, .555, .535))):
        q = .035 if i == 1 else 0
        cx = np.array([q, 0, -q])
        R = [np.array([[math.cos(a) * r_ + cx[0], yy, -math.sin(a) * r_ + cx[2]] for a in ph + np.arange(n) * 2 * PI / n]) for r_, yy in ((r0 - .03, y), (r0, y + .05), (r1, y + h - .06), (r1 - .03, y + h - .01))]
        base = m.tone(DEEP, .06)
        for j in range(n):
            u = (j + 1) % n
            c = base * m.r.uniform(.90, 1.14)
            m.face([R[0][j], R[0][u], R[2][u], R[2][j]], [c * .80, c * .80, c * 1.08, c * 1.08])
            m.face([R[2][j], R[2][u], R[3][u], R[3][j]], np.minimum(c * 1.45, 1))
        y += h
    top = SPRING + .02
    R = [np.array([[math.copysign(min(1, abs(math.cos(a)) * k), math.cos(a)) * r_, yy, -math.copysign(min(1, abs(math.sin(a)) * k), math.sin(a)) * r_] for a in ph + np.arange(n) * 2 * PI / n]) for r_, k, yy in ((.55, 1, y), (.64, 1, y + .10), (.76, 1.082, y + .42), (.80, 1.082, y + .46), (.80, 1.082, top))]
    base = m.tone(PALE, .05)
    for i in range(4):
        for j in range(n):
            u = (j + 1) % n
            c = base * m.r.uniform(.92, 1.10) * (.8, .95, 1.25, 1.05)[i]
            m.face([R[i][j], R[i][u], R[i + 1][u], R[i + 1][j]], np.minimum(c, 1))
    m.face(R[-1], PALE[1], n=UP)
    for j, a in enumerate((0, 90, 180, 270)):
        M = rot("y", a)
        r_ = .555 * math.cos(PI / 8)
        for i, (k, yy) in enumerate((("ear", 1.98), ("wave", 1.06), ("bell", 2.90)) if j % 2 else (("listener", 1.98), ("gate", 1.05), ("ring", 2.92))):
            if j % 2 and i == 1 or not j % 2 and i == 2:
                continue
            s = (.155, .115, .115)[i]
            groove(p, ch, [[(x * s, v * s) for x, v in ln] for ln in MARKS[k]][:6 if k == "listener" else 9], .026, M, M @ np.array([.035 if i == 0 else 0, yy, r_ + .030]))
    icefall(m, [np.array([math.cos(a) * .70, top - .20, -math.sin(a) * .70]) for a in (.2, .8, 1.35, 1.9)], [1.5, 2.3, 1.1], .14, (.4, 0, -.8))
    icefoot(m, (.35, .30, -.55), .70, .60, .35, 7)
    p.wall((0, .26, 0), (1.62, .52, 1.62))
    p.lump([(math.cos(a) * .57, yy, math.sin(a) * .57) for a in ph + np.arange(n) * 2 * PI / n for yy in (0, SPRING)])
    p.wall((0, SPRING - .28, 0), (1.56, .56, 1.56))


def hall_corner(p):
    """Square pier where two walls meet; the same from all four sides."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    c = m.tone(PALE, .05)
    m.bar((0, .30, 0), (1.86, .60, 1.86), {"Y": np.minimum(c * 1.35, 1), **{q: c * v for q, v in zip("xXzZ", (.9, 1.0, .95, 1.05))}}, skip="y", tap=(.94, .94))
    y = .60
    hs = (.88, .74, .92, .70)
    for i, h in enumerate(hs):
        b = m.tone(DEEP, .08)
        s = 1.52 + (.05 if i % 2 else -.03)
        k, r0 = .16, s / 2
        q = [(r0, -r0 + k), (r0, r0 - k), (r0 - k, r0), (-r0 + k, r0), (-r0, r0 - k), (-r0, -r0 + k), (-r0 + k, -r0), (r0 - k, -r0)]
        lo, hi = [[np.array([x, yy, -z]) for x, z in q] for yy in (y + .015, y + h - .015)]
        for j in range(8):
            u = (j + 1) % 8
            t = b * m.r.uniform(.94, 1.08) * (1.0 if j % 2 == 0 else 1.28)
            m.face([lo[j], lo[u], hi[u], hi[j]], [np.minimum(t * .92, 1)] * 2 + [np.minimum(t * 1.05, 1)] * 2)
        m.face(hi, b * 1.4, n=UP)
        y += h
    for yy, s, h in ((y, 1.74, .22), (y + .22, 1.90, SPRING + .04 - y - .22)):
        c = m.tone(PALE, .05)
        m.bar((0, yy + h / 2, 0), (s, h, s), {"Y": np.minimum(c * 1.35, 1), "y": c * .55, **{q: c * v for q, v in zip("xXzZ", (.9, 1.0, .95, 1.05))}})
    b = m.tone(DEEP, .05)
    m.bar((0, (SPRING + H) / 2, 0), (1.50, H - SPRING, 1.50), {"Y": b, **{q: b * v for q, v in zip("xXzZ", (.9, 1.0, .95, 1.05))}}, skip="y")
    for a in range(4):
        M = rot("y", 90 * a)
        T = M @ np.array([0, 0, .790])
        k = ("listener", "wave", "listener", "bell")[a]
        s = .27
        groove(p, ch, [[(x * s, v * s) for x, v in ln] for ln in MARKS[k]], .036, M, T + [0, 2.42, 0])
        groove(p, ch, [[(-.60, 0), (.60, 0)]], .05, M, T + [0, 1.30, 0])
        groove(p, ch, [[(0, 1.30), (0, .72)]], .05, M, T)
    icefall(m, [(x, SPRING - .1, .95) for x in (-.9, -.5, -.05, .3)], [2.3, 1.2, 1.7], .16)
    icefall(m, [(.95, SPRING - .1, x) for x in (.8, .35, -.1)], [1.1, 1.9], .16, (1, 0, 0))
    icefoot(m, (.75, 0, .95), .8, .65, .32, 7)
    p.wall((0, .30, 0), (1.80, .60, 1.80))
    p.wall((0, H / 2, 0), (1.56, H, 1.56))


def hall_stair(p):
    """Twelve steps, each a quarter of a metre. Rises 3 m towards -Z."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    n, w = 12, 2.25
    d, h = 6 / n, 3 / n
    for i in range(n):
        z, y = 3 - d * i, h * i
        c = m.tone(PALE if i % 3 else DEEP, .08)
        x = [-w, m.r.uniform(-1.3, -.5) if i % 2 else m.r.uniform(.5, 1.3), w]
        for x0, x1 in (zip(x, x[1:]) if i % 3 != 1 else [(-w, w)]):
            c = m.tone((PALE + DEEP)[:5], .10)
            m.face([(x0 + .008, y, z), (x1 - .008, y, z), (x1 - .008, y + h, z - .02), (x0 + .008, y + h, z - .02)], [c * .62, c * .62, c * .95, c * .95], n=[0, 0, 1])
            m.face([(x0 + .008, y + h, z - .02), (x1 - .008, y + h, z - .02), (x1 - .008, y + h, z - d - .02), (x0 + .008, y + h, z - d - .02)], [np.minimum(c * 1.45, 1), np.minimum(c * 1.45, 1), c * 1.0, c * 1.0], n=UP)
        for q, e in ((.055, 0), (.030, 1)):
            tgt = ch if e else m
            k = dict(em=.92) if e else {}
            col = RUNE_D if e else DARK
            up = .006 * (e + 1)
            tgt.face([(-q, y, z + up), (q, y, z + up), (q, y + h + up, z + up - .02), (-q, y + h + up, z + up - .02)], col, n=[0, 0, 1], **k)
            tgt.face([(-q, y + h + up, z + up - .02), (q, y + h + up, z + up - .02), (q, y + h + up, z - d + up - .02), (-q, y + h + up, z - d + up - .02)], col, n=UP, **k)
    for s in (-1, 1):       # the cheeks: four great blocks a side, stepping up
        for i in range(4):
            z1, z0, y = 3 - 1.5 * i, 1.5 - 1.5 * i, .75 * (i + 1) + .42
            c = m.tone(PALE if i % 2 else DEEP, .07) * 1.05
            m.bar((s * (w + .375), y / 2, (z0 + z1) / 2), (.75, y, 1.5 - .02), {"Y": np.minimum(c * 1.4, 1), "Z": c * 1.05, "z": c * .9, "x": c * .9, "X": c * .9}, skip="yz" if i < 3 else "y")
            groove(p, ch, [[(x * .17, v * .17) for x, v in ln] for ln in MARKS[("wave", "ear", "bell", "gate")[i]]], .028, rot("y", -90 * s), (s * w - s * .002, y - .36, (z0 + z1) / 2))
    for x in (-w, 0):
        m.face([(x, 0, -3), (x + w, 0, -3), (x + w, 3, -3), (x, 3, -3)], m.tone(DEEP, .06) * .85, n=[0, 0, -1])
    icefall(m, [(x, 3 - .02, -2.46) for x in (1.3, 1.75, 2.2)], [.24, .3], .10)
    icefoot(m, (1.75, .0, 3.0 - .35), .9, .7, .27, 6)
    p.ramp((0, 0, 3.0), (0, 3.0, -3.0), 4.5, .6)
    p.wall((0, 1.2, -2.55), (4.5, 2.4, .9))
    p.wall((0, 2.75, -2.86), (4.5, .5, .28))
    for s in (-1, 1):
        for i in range(4):
            y = .75 * (i + 1) + .42
            p.wall((s * (w + .375), y / 2, 2.25 - 1.5 * i), (.75, y, 1.5))


def hall_vault(p):
    """Ceiling of one cell, seen only from below. Ribs come down on the grid's crossings."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    g = lambda t: SPRING + (HEAD - SPRING) * (1 - abs(t) ** 2.1) ** .62
    vs = np.array([-1, -.86, -.62, -.32, 0, .32, .62, .86, 1])
    crown = .35       # the middle stands a little higher than the edges
    at = lambda u, v: np.array([u * 3, g(v if abs(u) >= abs(v) else u) + crown * (1 - max(abs(u), abs(v))) ** 1.4, v * 3])
    for q in range(4):
        M = rot("y", 90 * q)
        for i in range(len(vs) - 1):
            v0, v1 = vs[i], vs[i + 1]
            a, b, c_, d = at(1, v0), at(1, v1), at(abs(v1), v1), at(abs(v0), v0)
            c = m.tone(DEEP, .10)
            pts = [a, b, c_, d]
            if np.linalg.norm(a - d) < 1e-6:
                pts = [a, b, c_]
            if np.linalg.norm(b - c_) < 1e-6:
                pts = [a, b, d]
            m.face([M @ x for x in pts], c, n=-UP)
        # edge rib: half of it, the next cell brings the other half
        for i in range(len(vs) - 1):
            a, b = at(1, vs[i]) - [0, 0, 0], at(1, vs[i + 1])
            c = m.tone(PALE, .09)
            dn = lambda x, k: x + unit([0, SPRING - x[1] - .6, -x[2]]) * k
            A, B_ = dn(a, .30), dn(b, .30)
            i0 = [M @ x for x in (A, B_, B_ - [.26, 0, 0], A - [.26, 0, 0])]
            m.face(i0, c * .85, n=M @ ([0, 1.4, 0] - (A + B_) / 2 * [0, 1, 1]) + [0, -.01, 0])
            m.face([M @ x for x in (A - [.26, 0, 0], B_ - [.26, 0, 0], b - [.26, 0, 0], a - [.26, 0, 0])], [c * .85, c * .85, c * 1.15, c * 1.15], n=M @ np.array([-1.0, 0, 0]))
    t = np.array([-1, -.88, -.66, -.36, -.09])
    cl = lambda x: np.clip(x, [-3, 0, -3], [3, 9, 3])
    for q in range(4):       # diagonal ribs
        M = rot("y", 90 * q)
        s = M @ unit([1, 0, -1]) * .17
        for i in range(len(t) - 1):
            a, b = [M @ (at(x, x) - [0, .0, 0]) for x in (t[i], t[i + 1])]
            c = m.tone(PALE, .09)
            A, B_ = a - UP * .24 + (M @ unit([1, 0, 1])) * .12, b - UP * .24
            m.face([cl(A - s), cl(B_ - s), cl(B_ + s), cl(A + s)], c * .85, n=-UP)
            for e in (1, -1):
                m.face([cl(A + s * e), cl(B_ + s * e), cl(b + s * e * 1.2 + UP * .1), cl(a + s * e * 1.2 + UP * .1)], c, n=s * e)
    y = HEAD + crown - .16
    m.lathe([(.34, -.34), (.50, -.20), (.50, .12)], 8, t=(0, y, 0), col=PALE[1], shine=.12, cap1=False)
    F = rot("x", 90)
    groove(p, ch, [[(math.cos(a) * .25, math.sin(a) * .25) for a in np.arange(9) * PI / 4]], .045, F, (0, y - .34, 0))
    for i in range(4):
        a = i * PI / 2 + .5
        q = np.array([math.cos(a) * .36, y - .26, math.sin(a) * .36])
        m.crystal(q + UP * .15, q - UP * m.r.uniform(.5, 1.0), .07, 4, em=.12)
    m.face([(-3, H + .1, 3), (3, H + .1, 3), (3, H + .1, -3), (-3, H + .1, -3)], DEEP[1], n=UP)
    for x, z in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        m.face([(x * 3 + z * 3, H + .1, z * 3 - x * 3), (x * 3 - z * 3, H + .1, z * 3 + x * 3), (x * 3 - z * 3, HEAD, z * 3 + x * 3), (x * 3 + z * 3, HEAD, z * 3 - x * 3)], DEEP[1], n=(x, 0, z))
    p.wall((0, H + .05, 0), (6, .3, 6))


def bell_stone(p):
    """What they are listening to stands under this. Three metres, cut to the shape of a bell by people who had never seen one; the great sign is the door the guardians wear."""
    m, ch = p.m, p.part("Channels", (0, 0, 0))
    r = m.r
    n = 10
    prof = [(0, .98), (.16, 1.06), (.36, .92), (.92, .74), (1.60, .66), (2.20, .60), (2.62, .50), (2.90, .30), (3.02, .10)]
    R = []
    for i, (y, q) in enumerate(prof):
        R.append([np.array([math.cos(a) * q * r.uniform(.95, 1.05), y + r.uniform(-.03, .03) * (0 < i < 8), -math.sin(a) * q * .86 * r.uniform(.95, 1.05)]) for a in PI / n - PI / 2 + np.arange(n) * 2 * PI / n])
    for i in range(len(prof) - 1):
        for j in range(n):
            k = (j + 1) % n
            c = m.tone(DEEP + PALE[:1], .09) * (1.25 if i in (1,) else 1.0)
            q = [R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]]
            if (i + j) % 2:
                m.face([q[0], q[1], q[2]], c * 1.04)
                m.face([q[0], q[2], q[3]], c * .95)
            else:
                m.face([q[0], q[1], q[3]], c * 1.04)
                m.face([q[1], q[2], q[3]], c * .95)
    m.face(R[-1], PALE[0], n=UP)
    # the sign plate, set into the front; the stone was dressed flat for it
    lean = rot("x", -4.2)
    pl = [(-.37, .0), (.37, .0), (.40, .22), (.38, 1.20), (.26, 1.52), (0, 1.70), (-.26, 1.52), (-.38, 1.20), (-.40, .22)]
    T = np.array([0, .62, .735])
    m.cut(pl, -.28, .03, lin("#55627A"), lean, T, .035, lin("#8492A8"), DEEP[1], back=False)
    f = T + lean @ np.array([0, .10, .032])
    arch = [(-.27, 0), (-.27, .90)] + [(-.27 * math.cos(a), .90 + .36 * math.sin(a)) for a in np.linspace(0, PI, 7)[1:-1]] + [(.27, .90), (.27, 0)]
    groove(p, ch, [arch, [(0, .0), (0, 1.08)], [(-.16, .46), (0, .70)], [(.16, .46), (0, .70)], [(-.16, .74), (0, 1.0)], [(.16, .74), (0, 1.0)], [(-.12, .14), (0, .32)], [(.12, .14), (0, .32)]], .030, lean, f)
    for a, k, y, s in ((72, "listener", 1.35, .17), (-72, "wave", 1.30, .17), (144, "bell", 1.25, .16), (-144, "ear", 1.35, .18), (108, "still", 1.95, .12), (-108, "sun", 1.92, .14)):
        M = rot("y", a)
        o, w = m.hit(M @ np.array([0, y, 2.0]), M @ np.array([0, 0, -1.0]), .02)
        if o is not None:
            F = frame(w)
            groove(p, ch, [[(x * s, v * s) for x, v in ln] for ln in MARKS[k]][:7], .022, F, o)
    # ice that has climbed it
    for i in range(9):
        a = .5 + i * .22 + r.uniform(-.05, .05)
        o = np.array([math.cos(a) * 1.02, 0, math.sin(a) * .92])
        q = np.array([math.cos(a) * (.80 if i % 2 else .98), r.uniform(.7, 1.75) if i % 2 else r.uniform(.35, .8), math.sin(a) * (.72 if i % 2 else .9)])
        m.crystal(o * [1, 0, -1], q * [1, 1, -1], r.uniform(.10, .19), 5, em=.12)
    icefoot(m, (.55, 0, -.72), 1.0, .75, .16, 8)
    icefoot(m, (-.9, 0, .55), .55, .45, .09, 6)
    p.lump([(math.cos(a) * q, y, math.sin(a) * q * .88) for a in np.arange(8) * PI / 4 for y, q in ((0, 1.02), (.4, .92), (2.2, .60), (3.0, .16))])


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    globals()[name](p)
    t = p.save(path, name, GEN, dist=1.3, strength=.62, ground=None if name in ("hall_floor", "hall_vault") else 0.0, rays=36, tone=.10)
    note = {"hall_floor": "a cell, 6 x 6 m; its top is y = 0", "hall_vault": "a cell; springs at 4.1 m, closes at 7 m; origin on the floor below it", "hall_stair": "a cell; walk up towards -Z, 0 to 3 m",
            "hall_pillar": "stands on a crossing of the grid", "hall_corner": "stands on a crossing of the grid where walls meet", "bell_stone": "front +Z"}.get(name, "stands on the middle of a cell's edge, the room at +Z")
    if name == "hall_wall_niche":
        note += "; whoever stands in it stands at the node Stand, facing +Z"
    return t, dict(note=note)
