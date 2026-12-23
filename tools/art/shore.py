"""Where the path from the lodge comes down to the lake. shore.glb: an old landing stage the ice has lifted and broken, an ice fisher's sledge left where the
snow ends, the track of its runners all the way down the slope, and boot prints that go on from it to the ice. It is one place, so nothing of it is drawn from
farther than 90 m (visibility range in the .glb.import)."""
import math
import numpy as np
from ancient import Part
from roadside import PRINTS, ground_of, walk
from verge import drift
from wo import palette as P, world as W
from wo.glb import Glb
from wo.mesh import Mesh, rot

GEN = "tools/art/shore.py"
V = np.array
GREY, GREY_PALE = P.lin("#8A6B62"), P.lin("#B0917F")          # timber the weather has had for thirty winters
SLEDGE = (19.6, 56.4, 161.0)          # x, z, and the way it points: out over the ice
DOWN = [(13.7, 70.0), (14.6, 66.2), (16.2, 62.4), (18.3, 59.3), (19.25, 57.4)]          # the runners leave the path for the last few steps


def pillow(m, c, a, b, h, M, rnd, n=7):
    """Snow that has lain where it fell: a soft slab with a round shoulder."""
    t = [2 * math.pi * i / n + rnd.uniform(-.2, .2) for i in range(n)]
    k = [rnd.uniform(.85, 1.08) for _ in t]
    r = lambda q, y: V([V(c) + M @ V([math.cos(-s) * a * w * q, y, math.sin(-s) * b * w * q]) for s, w in zip(t, k)])
    m.loft([r(1.0, 0), r(.96, h * .62), r(.62, h)], [P.SNOW_DEEP, P.SNOW, P.SNOW], cap0=False)


def post(p, x, z, foot, top, lean, r=.10, snow=True):
    a, b = V([x, foot, z]), V([x + lean[0], top, z + lean[1]])
    p.m.tube([a, b], [r * 1.12, r], P.mix(GREY, P.WOOD_DARK, p.rnd.uniform(.0, .5)), 6, smooth=False)
    if snow:
        pillow(p.m, b, r * 1.35, r * 1.35, .13, np.eye(3), p.rnd, 6)
    p.solid((a + b) / 2, (r * 2, top - foot, r * 2))
    return b


def stage(p, at):
    """Eight metres of boards on posts. The first bays still stand; the ice has heaved the third and let the end drop."""
    x0, z0, turn = 9.4, 59.6, rot("y", 7)
    q = lambda s, a, y: V([x0, y, z0]) + turn @ V([a, 0, -s])
    deck = [(0, .80, 0), (2.6, .80, 0), (4.7, .98, 5), (6.9, .34, -9)]          # how far out, height, roll
    lvl = lambda s: (np.interp(s, [d[0] for d in deck], [d[1] for d in deck]), np.interp(s, [d[0] for d in deck], [d[2] for d in deck]))
    for i in range(3):
        (s0, y0, _), (s1, y1, _) = deck[i], deck[i + 1]
        for a in (-.52, .52):
            p.m.tube([q(s0 - .08, a, y0 - .13), q(s1 + .08, a, y1 - .13)], [.075, .075], P.WOOD_DARK, 4, smooth=False)
        M = turn @ rot("x", math.degrees(math.atan2(y1 - y0, s1 - s0)))
        p.solid(q((s0 + s1) / 2, 0, (y0 + y1) / 2 - .06), (1.5, .14, math.hypot(s1 - s0, y1 - y0)), M)
    s = .12
    while s < 6.95:
        w = p.rnd.uniform(.30, .38)
        y, roll = lvl(s + w / 2)
        if not (4.0 < s < 4.3 or 5.5 < s < 6.0):          # boards that went into the lake
            pitch = math.degrees(math.atan2(lvl(s + .4)[0] - lvl(s)[0], .4))
            p.m.box(q(s + w / 2, p.rnd.uniform(-.07, .07), y), (p.rnd.uniform(1.46, 1.72), .07, w), P.mix(GREY, GREY_PALE, p.rnd.random()), turn @ rot("x", pitch) @ rot("z", roll + p.rnd.uniform(-1.5, 1.5)) @ rot("y", p.rnd.uniform(-3, 3)))
        s += w + .05
    tops = []
    for s, a, top, l in ((.35, -.80, 1.35, (.02, .0)), (.35, .80, 1.25, (.03, .02)), (2.6, -.82, 1.75, (-.05, .04)), (2.6, .80, 1.55, (.06, -.03)), (4.75, -.84, 1.62, (-.16, -.10)), (4.7, .84, 1.95, (.20, -.06)), (7.0, -.70, 1.05, (-.30, -.22)), (6.9, .82, 1.30, (.24, -.30))):
        c = q(s, a, 0)
        tops.append(post(p, c[0], c[2], -.5, top, l))
    for x, z, top, l in ((7.0, 49.0, .95, (-.18, -.1)), (6.5, 46.6, .62, (.16, -.12)), (8.9, 48.6, .5, (.2, .1))):          # what is left of the rest, going out
        post(p, x, z, -.4, top, l, .09)
    for a, b, d in ((0, 2, .30), (2, 4, .42), (5, 7, .34), (3, 5, .5)):          # a hand rope, gone slack
        u = np.linspace(0, 1, 6)
        line = [tops[a] * (1 - t) + tops[b] * t + [0, -.10 - 4 * d * t * (1 - t), 0] for t in u]
        p.m.tube(line, [.022] * 6, P.lin("#C9AE92"), 3, smooth=False)
        for t in (.35, .5, .68):          # and iced over
            c = tops[a] * (1 - t) + tops[b] * t + V([0, -.12 - 4 * d * t * (1 - t), 0])
            p.m.tube([c, c - [0, p.rnd.uniform(.14, .30), 0]], [.022, .003], P.lin("#BFE3EA"), 3, smooth=False, cap0=False, cap1=False, em=.06)
    for s, a, w, d, h in ((1.0, -.30, .42, .80, .20), (2.3, .35, .34, .62, .16), (3.3, -.25, .46, .55, .17)):
        y, roll = lvl(s)
        pillow(p.m, q(s, a, y + .03), w, d, h, turn, p.rnd)


def sledge(p, at):
    x, z, yaw = SLEDGE
    M = rot("y", yaw)
    slope = (at(x + .6 * math.sin(math.radians(yaw)), z + .6 * math.cos(math.radians(yaw))) - at(x - .6 * math.sin(math.radians(yaw)), z - .6 * math.cos(math.radians(yaw)))) / 1.2
    M = M @ rot("x", -math.degrees(math.atan(slope)))
    o = V([x, at(x, z) + .02, z])
    q = lambda a, y, b: o + M @ V([a, y, b])
    for s in (-1, 1):
        p.m.tube([q(s * .34, .03, -.95), q(s * .34, .02, .55), q(s * .34, .10, .92), q(s * .33, .30, 1.10), q(s * .32, .46, 1.06)], [.035] * 5, P.WOOD_PALE, 4, smooth=False)
        p.m.tube([q(s * .32, .36, -.92), q(s * .32, .36, 1.00)], [.03, .03], P.WOOD, 4, smooth=False)
        for b in (-.75, -.05, .62):
            p.m.tube([q(s * .34, .03, b), q(s * .32, .36, b)], [.028, .028], P.WOOD, 4, smooth=False)
        p.m.tube([q(s * .32, .36, -.86), q(s * .30, 1.02, -1.12)], [.028, .024], P.WOOD_PALE, 4, smooth=False)          # the handles
    p.m.tube([q(-.32, 1.00, -1.12), q(.32, 1.00, -1.12)], [.026, .026], P.WOOD, 4, smooth=False)
    for i, a in enumerate((-.24, 0, .24)):
        p.m.box(q(a, .40, .02), (.19, .035, 1.86 - .1 * (i == 1)), P.mix(P.WOOD_PALE, GREY_PALE, i * .4), M)
    # his things: a box to sit on with a folded blanket, a coil of rope, the auger he drills with
    p.m.box(q(.02, .60, -.42), (.52, .36, .42), P.lin("#8F5A44"), M, bevel=.02)
    p.m.box(q(.02, .815, -.42), (.50, .07, .40), P.EMBER, M @ rot("y", 5), (.96, .94))
    pillow(p.m, q(.0, .85, -.42), .22, .17, .07, M, p.rnd, 6)
    a = np.arange(8) * math.pi / 3.5
    for k in range(2):
        p.m.tube([q(-.05 + (.17 - .02 * k) * math.cos(t), .45 + .05 * k, .30 + (.17 - .02 * k) * math.sin(t)) for t in a], [.028] * 8, P.lin("#D2B48E"), 3, smooth=False)
    p.m.tube([q(.24, .47, -.12), q(.20, .50, 1.18)], [.022, .022], P.STEEL, 4, smooth=False)
    p.m.tube([q(.20, .50, 1.18), q(.19, .505, 1.46)], [.06, .018], P.STEEL_LIGHT, 5, smooth=False)
    pillow(p.m, q(.02, .42, .72), .30, .20, .09, M, p.rnd, 6)
    # the rope he pulled it by lies where it fell
    r = [q(-.3, .30, 1.10), q(-.16, .02, 1.45), q(.10, .02, 1.72), q(.42, .02, 1.80), q(.50, .02, 1.55), q(.32, .03, 1.34), q(.31, .30, 1.10)]
    r = [V([v[0], max(v[1], at(v[0], v[2]) + .02), v[2]]) for v in r]
    p.m.tube(r, [.018] * 7, P.lin("#C9AE92"), 3, smooth=False)
    p.solid(q(0, .22, 0), (.74, .44, 2.1), M)
    p.solid(q(.02, .66, -.42), (.54, .44, .44), M)
    p.solid(q(0, .72, -1.02), (.68, .64, .22), M)


def track(at):
    """Two runners and the feet of whoever pulled, then the feet alone."""
    line = [p[:2] for p in W.route("refuge_lake", 1.0)]
    line = [q for q in line[30:] if q[1] > 71.5] + DOWN
    m = Mesh()
    p = V(line, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    s = np.arange(0, d[-1], .75)
    c = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)
    c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    u = np.gradient(c, axis=0)
    u /= np.hypot(*u.T)[:, None]
    w = np.stack([-u[:, 1], u[:, 0]], 1)
    fade = np.clip(s / 3.0, .12, 1)          # the wind has filled its beginning
    for side in (-.34, .34):
        for a, b, col, up in ((-.034, .034, P.mix(PRINTS[0], P.SNOW, .22), .030), (.034, .066, P.mix(PRINTS[1], P.SNOW, .6), .034), (-.066, -.034, P.mix(PRINTS[1], P.SNOW, .6), .034)):
            l, r = (c + w * (side + k * fade[:, None]) for k in (a, b))
            i, j = (m.add_v([(x, at(x, z) + up, z) for x, z in e]) for e in (l, r))
            for k in range(len(c) - 1):
                f = [i + k, j + k, j + k + 1, i + k + 1]
                g, h, o = (m.v[t] for t in f[:3])
                m.add_f(f if np.cross(h - g, o - g)[1] > 0 else f[::-1], col, 0)
    walk(m, at, line, 0.0)
    walk(m, at, [(18.9, 55.6), (20.1, 53.8), (21.6, 51.6), (22.6, 49.2)], 0.0)
    return m


def build(path, terrain_path):
    at = ground_of(terrain_path)
    p = Part(613)
    stage(p, at)
    sledge(p, at)
    for x, z, L, D, H, bend, yaw in ((26.6, 57.4, 7.0, 2.8, .62, .5, .10), (4.0, 57.8, 6.4, 2.6, .55, -.4, -.12)):          # wind-laid snow along the edge
        n = len(p.m.v)
        drift(p.m, (x, at(x, z) - .04, z), L, D, H, bend, p.rnd, yaw)
        v = np.array(p.m.v[n:n + 81]).reshape(9, 9, 3)
        for i in range(0, 8, 2):
            p.hull(v[i:i + 3].reshape(-1, 3))
    g = Glb(GEN)
    mat = g.material("vertex_paint")
    a, b, c, t, _ = p.m.bake(dist=.9, strength=.7, rays=32, floor=.30)
    root = g.node("ShoreLanding", mesh=g.mesh("ShoreLanding", a, b, c, t, mat))
    for i, (v, f) in enumerate(p.hulls):
        q = Mesh()
        k = q.add_v(v)
        for face in f:
            q.add_f([k + j for j in face], P.SNOW)
        a, b, _, h, _ = q.bake(ao=False)
        g.node("ShoreWall_%02d-convcolonly" % i, parent=root, mesh=g.mesh("ShoreWall_%02d" % i, a, b, None, h, None))
    a, b, c, h, _ = track(at).bake(ao=False)
    g.node("ShoreTrack", mesh=g.mesh("ShoreTrack", a, b, c, h, mat))
    g.save(path)
    print("shore landing", len(t), "track", len(h))
    return len(t) + len(h)
