"""What somebody left beyond the rim: a slit ridge tent with the snow already on it, and a fire that went out."""
import math
import random
import numpy as np
from wo import palette as P
from wo.mesh import Mesh, rot, euler, ring, save_single, add_box_colliders

GEN = "tools/art/camp.py"


def tent():
    """3.2 m ridge tent, open end toward +z. One wall is sagging under snow; the door has been cut, not untied."""
    m = Mesh()
    L, W, H = 1.65, 1.22, 1.62
    cloth, worn, inside = P.IVORY_DARK, P.mix(P.IVORY_DARK, P.LEATHER_LIGHT, .35), P.mix(P.CHARCOAL, P.NAVY_DARK, .4)
    zs = [-L, -L * .33, L * .33, L]
    dip = [0, .09, .13, 0]

    def wall(side, sag, off, col, flip):
        rows = []
        for z, d in zip(zs, dip):
            q = []
            for t in (0.0, .42, .78, 1.0):
                x = W * t
                y = (H - d) * (1 - t) - sag * math.sin(math.pi * t) * (.4 if abs(z) > 1.6 else 1.0)
                q.append([side * (x - off), max(y - off * .6, 0.0), z * (1 - .02 * t)])
            rows.append(m.add_v(q))
        for i in range(3):
            for j in range(3):
                f = [rows[i] + j, rows[i] + j + 1, rows[i + 1] + j + 1, rows[i + 1] + j]
                c = col if (i + j) % 2 else P.mix(col, worn, .55)
                m.add_f(f if flip else f[::-1], c, 0)

    for side, sag in ((-1, .20), (1, .07)):
        wall(side, sag, 0.0, cloth, side < 0)
        wall(side, sag, .025, inside, side > 0)
    # an ember band along the skirt, so it can be seen from the air
    for side in (-1, 1):
        for i in range(3):
            q = m.add_v([[side * (W * .86 + .02), H * .14 + .02, zs[i]], [side * (W * .99 + .02), .03, zs[i]], [side * (W * .99 + .02), .03, zs[i + 1]], [side * (W * .86 + .02), H * .14 + .02, zs[i + 1]]])
            f = [q, q + 1, q + 2, q + 3]
            m.add_f(f if side < 0 else f[::-1], P.EMBER if i != 1 else P.EMBER_DARK, 0)
    # back wall
    q = m.add_v([[-W, 0, -L], [W, 0, -L], [0, H, -L], [-W + .05, 0, -L + .03], [W - .05, 0, -L + .03], [0, H - .06, -L + .03]])
    m.add_f([q + 1, q, q + 2], worn, 0)
    m.add_f([q + 3, q + 4, q + 5], inside, 0)
    # front: one flap still tied, the other cut and hanging outward
    q = m.add_v([[-W, 0, L], [-.16, 0, L + .02], [0, H, L]])
    m.add_f([q, q + 1, q + 2], cloth, 0)
    m.add_f([q + 2, q + 1, q], inside, 0)
    q = m.add_v([[W, 0, L], [W * .52, H * .48, L], [.98, .02, L + .75], [.62, .34, L + .52], [.50, .05, L + .34]])
    for f, c in (((0, 2, 3), cloth), ((0, 3, 1), worn), ((3, 2, 4), cloth)):
        m.add_f([q + k for k in f], c, 0)
        m.add_f([q + k for k in f[::-1]], inside, 0)
    # poles, ridge and lines
    for z in (-L - .02, L + .04):
        m.tube([(0, -.2, z), (.01, H + .16, z)], [.034, .026], P.WOOD, 5, smooth=False)
    m.tube([(0, H, -L - .1), (0, H - .11, 0), (0, H, L + .12)], [.026] * 3, P.WOOD_DARK, 4, smooth=False)
    for sx, z in ((-1, -L), (1, -L), (-1, L), (1, L)):
        m.tube([(0, H + .1, z), (sx * 1.9, .04, z * 1.42)], [.009, .009], P.TWIG, 3)
        m.tube([(sx * 1.9, -.12, z * 1.42), (sx * 1.98, .24, z * 1.45)], [.026, .018], P.WOOD_DARK, 4, smooth=False)
    # floor, and what is on it
    q = m.add_v([[-W, .02, -L], [W, .02, -L], [W, .02, L], [-W, .02, L]])
    m.add_f([q + 3, q + 2, q + 1, q], P.mix(P.CHARCOAL, P.LEATHER_DARK, .5), 0)
    m.box((-.52, .10, -.35), (.62, .16, 1.9), P.TEAL, bevel=.05)
    m.box((-.52, .20, .42), (.56, .10, .34), P.FUR, bevel=.04)
    m.box((.55, .16, -.9), (.42, .30, .34), P.LEATHER, bevel=.04)
    # snow: a drift against the sagging side and a cap on the ridge
    m.loft([ring((-1.18, -.05, -.1), .55, 1.75, 9), ring((-1.04, .26, -.15), .34, 1.35, 9), ring((-.92, .44, -.2), .12, .8, 9)], [P.SNOW_DEEP, P.SNOW, P.SNOW], cap0=False, smooth=False)
    m.box((-.24, H - .22, -.5), (.44, .09, 1.5), P.SNOW, rot("z", 50), (.8, .8))
    m.box((.02, H - .02, -.35), (.20, .09, 2.1), P.SNOW, None, (.5, .92))
    m.loft([ring((0, -.06, -1.75), 1.35, .42, 8), ring((.1, .24, -1.75), .8, .2, 8)], [P.SNOW_DEEP, P.SNOW], cap0=False, smooth=False)
    return m, dict(dist=.8, strength=.6, ground=0.0)


def firepit():
    """A ring of stones, three charred logs, and snow that has fallen in since."""
    rnd = random.Random(19)
    m = Mesh()
    for i in range(8):
        a = i * math.pi / 4 + rnd.uniform(-.12, .12)
        s = rnd.uniform(.13, .20)
        m.box((math.cos(a) * .62, s * .5, math.sin(a) * .62), (s * 1.7, s * 1.3, s * 1.35), P.mix(P.STONE_COOL, P.STONE_DARK, rnd.random()), euler(rnd.uniform(-9, 9), rnd.uniform(0, 90), rnd.uniform(-9, 9)), (.72, .7))
        if i % 3 != 1:
            m.box((math.cos(a) * .62, s * 1.13, math.sin(a) * .62), (s * 1.1, .05, s * .9), P.SNOW, euler(0, rnd.uniform(0, 90), 0), (.7, .7))
    m.loft([ring((0, .01, 0), .5, .5, 8), ring((.02, .08, 0), .26, .3, 8)], [P.mix(P.CHARCOAL, P.SNOW_DEEP, .25), P.CHARCOAL], cap0=False, smooth=False)
    for a, y in ((.3, .12), (2.2, .16), (4.4, .2)):
        d = np.array([math.cos(a), 0, math.sin(a)])
        m.tube([d * .52 + [0, y * .5, 0], -d * .22 + [0, y + .08, 0]], [.07, .055], [P.WOOD_DARK, P.CHARCOAL], 5, smooth=False)
    m.box((.12, .15, .1), (.34, .05, .24), P.SNOW, euler(0, 30, 0), (.6, .6))
    # the pot is still there, on its side
    m.loft([ring((.98, .13, .3), .13, .13, 7, frame=euler(0, 0, 80)), ring((1.2, .15, .3), .12, .12, 7, frame=euler(0, 0, 80))], [P.STEEL, P.STEEL_LIGHT], cap1=False, smooth=False)
    return m, dict(dist=.35, strength=.55, ground=0.0)


CAMP = {"tent": tent, "firepit": firepit}


def build(name, path):
    m, bk = CAMP[name]()
    return save_single(path, name, m, GEN, double=False, **bk)
