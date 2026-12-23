"""What the ancient wilds add to the layout: seals, the places creatures use, paths, memories and secrets. Heights come from the finished terrain."""
import math
import numpy as np
import falls
import placement as PL
from wo import world as W

R3 = lambda v: round(float(v), 3)
turn = lambda a: R3((a + math.pi) % (2 * math.pi) - math.pi)

def level_near(ground, x, z, r):
    """The nearest spot where an animal stands level: never on the short side of a drift."""
    for d in range(7):
        for a in range(8 if d else 1):
            qx, qz = x + d * math.cos(a * .785), z + d * math.sin(a * .785)
            h = [ground(qx + i, qz + j) for i, j in ((-.8, 0), (.8, 0), (0, -.8), (0, .8))]
            if math.hypot(h[1] - h[0], h[3] - h[2]) / 1.6 < .32:
                return [R3(qx), R3(ground(qx, qz)), R3(qz), r]
    return [R3(x), R3(ground(x, z)), R3(z), r]


# kinds the server does not know yet: see "wildlife_new" below
WILDLIFE_NEW = {
    "musk_ox": [(58, 100, 13), (124, -76, 13)],
    "ptarmigan": [(-22, 94, 9), (84, -48, 9), (-110, -100, 7), (40, 78, 8)],
    "elk": [(-38, 44, 14), (24, -70, 14)],
    "lynx": [(-134, -20, 12), (163, -152, 10)],
}


def at(model, x, y, z, yaw=0.0):
    """A place in a building's own space, in the world."""
    q = PL.to_world(model, (x, y, z))
    return [R3(q[0]), R3(PL.STATIC[model][3] + y), R3(q[2]), turn(PL.STATIC[model][2] + yaw)]


def walk(pts, step=1.6):
    """Evenly spaced points along a line of x, z."""
    p = np.array(pts, float)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(1, round(cum[-1] / step))
    return [[float(np.interp(cum[-1] * i / n, cum, p[:, k])) for k in (0, 1)] for i in range(n + 1)]


def part_of(route, s0, s1):
    """A stretch of a route in metres; negative counts from its end."""
    r = W.route(route)[:, :2]
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
    a, b = (cum[-1] + s if s < 0 else s for s in (s0, s1))
    b = cum[-1] if s1 == 0 else b
    return [[np.interp(s, cum, r[:, k]) for k in (0, 1)] for s in np.linspace(a, b, max(2, int((b - a) / 2) + 1))]


def smooth(pts, n):
    """Closed curve through pts, n points on it."""
    p = np.array(pts, float)
    p = np.concatenate([p[-1:], p, p[:2]])
    out = []
    m = len(pts)
    for i in range(n):
        t = i / n * m
        k, u = int(t), t - int(t)
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[min(k + 3, len(p) - 1)] if k + 3 < len(p) else p[(k + 3) % m + 1]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return out


def build(ground):
    on = lambda line, up=0.0: [[R3(x), R3(ground(x, z) + up), R3(z)] for x, z in line]
    local = lambda model, pts: [list(PL.to_world(model, (x, 0, z)))[::2] for x, z in pts]
    cliff = falls.Cliff(W.SCARPS[0], ground)
    s = cliff.s_of(94.0)
    c, n, _, _, end, _ = cliff.at(s)
    hollow = c + n * (end + 1.9)          # in front of the glaze on the rock, not under it
    crown = falls.spine(.52)[0]
    apse = local("sanctuary", [(0, -7.6)])[0]
    ring = [(10 + 122 * math.cos(t), 63 + 7 * math.sin(2 * t + .6), -8 + 100 * math.sin(t)) for t in np.arange(24) * 2 * math.pi / 24]
    deep = [(18 + 43 * math.cos(t), -7.5 - 2 * math.sin(3 * t), 1 + 23 * math.sin(t) + 5 * math.sin(2 * t)) for t in np.arange(24) * 2 * math.pi / 24]

    def moths(line, rise=1.5):
        out = []
        for i, (x, z) in enumerate(walk(line, 3.0)):
            x, z = x + .7 * math.sin(i * 1.9), z + .7 * math.cos(i * 1.4)
            out.append([R3(x), R3(ground(x, z) + rise + .45 * math.sin(i * 1.3)), R3(z)])
        return out
    return {
        "revision": 3,                                   # the third layout; "version" stays 2 until the loader accepts another number
        "seals": {"sanctuary": at("sanctuary", 0, .5, 4.0), "eyrie": at("eyrie", 0, .3, 6.2)},
        "guardian": at("sanctuary", 0, 0, 12.0),
        "nest": at("eyrie", 0, .3 + 3.10, -3.1),
        "perches": [[R3(x), R3(ground(x, z)), R3(z), turn(yaw)] for x, z, yaw in PL.PERCHES],
        "memories": {
            "lake_edge": on(walk([(-2, 65.5), (6, 63.5), (14, 61.5), (22, 61)])),
            "woods": on(walk(part_of("woods_bridge", 1.0, 20.0))),
            "relay": on(walk(part_of("arch_relay", -17.0, 0) + [(-54, -137.6)])),
            "sanctuary": on(walk(local("sanctuary", [(-2.6, 25.5), (-1.0, 21.8), (0, 16), (0, 7.2)]))),
        },
        "secrets": [
            [R3(crown[0]), R3(crown[1] + .45), R3(crown[2])],                      # the crown of the ice arch
            [R3(hollow[0]), R3(ground(*hollow)), R3(hollow[1])],                  # the hollow behind the great fall
            [-117.8, R3(ground(-117.8, -56.7)), -56.7],                              # the ravine floor under the trestle
            [R3(apse[0]), R3(ground(*apse)), R3(apse[1])],                        # behind the sanctuary
            [R3(PL.LEDGE[0]), R3(ground(*PL.LEDGE)), R3(PL.LEDGE[1])],            # a bench high in the west wall
            [72.0, R3(44.0 + 5.32), -147.0],                                       # on the observatory roof, inside the broken dome
        ],
        "manta_path": [[R3(v) for v in p] for p in ring],
        "walker_path": on(smooth(PL.WALKER, 28)),
        "serpent_path": [[R3(v) for v in p] for p in deep],
        "moth_trails": {
            "relay": moths(part_of("arch_relay", 8, 0) + [(-54, -137.8)]),
            "archive": moths(part_of("notch_archive", 18, 0) + [(72, -140.5)]),
            "pass": moths(part_of("archive_pass", 34, 0) + [(163.0, -164.5)]),
        },
        # the four kinds of the contract's `wildlife` additions, kept apart: the server looks every key of `wildlife` up in Animal.SPECS and fails on a stranger
        "wildlife_new": {k: [level_near(ground, x, z, r) for x, z, r in v] for k, v in WILDLIFE_NEW.items()},
    }
