"""Where everything stands. Pure function of the height field, shared by the terrain bake and the layout writer."""
import math
import random
import numpy as np
from wo import world as W
from wo.noise import fbm, value, sstep

PI = math.pi
_bd = W.BRIDGE_N - W.BRIDGE_S
BRIDGE_YAW = math.atan2(_bd[0], _bd[1])
_mid = (W.BRIDGE_N + W.BRIDGE_S) / 2
_dir = _bd / np.linalg.norm(_bd)
ARCH = W.BRIDGE_N + _dir * 4.6

# model: (x, z, yaw, fixed y or None, half x, half z) half sizes are local, for clearance
STATIC = {
    "lodge": (-16.5, 117.5, PI / 2, 14.0, 6.6, 6.0),
    "cabin": (95.5, -10, -PI / 2, 1.8, 4.2, 5.6),
    "storage_office": (134.5, 86, -PI / 2 - .25, 2.67, 4.6, 3.6),
    "hamlet_house_a": (144, 69, -PI / 2 + .3, 2.7, 4.6, 4.4),
    "hamlet_house_b": (128, 102, PI + .45, 3.0, 5.2, 3.6),
    "pier": (112.8, 66.5, -2.15, 0.0, 1.6, 1.0),
    "boat": (97.6, 65.4, .75, 0.0, 1.6, 3.4),
    "trestle": (float(_mid[0]), float(_mid[1]), BRIDGE_YAW, W.BRIDGE_Y, 2.2, 32),
    "arch": (float(ARCH[0]), float(ARCH[1]), BRIDGE_YAW + PI, None, 9.0, 1.6),
    "relay_station": (-54, -143.5, 0.0, 38.0, 8.6, 4.6),
    "relay_mast": (-72, -150, .3, None, 3.0, 3.0),
    "observatory": (72, -147, 0.0, 44.0, 8.4, 8.4),
    "sanctuary": (*W.SITES["sanctuary"][:2], W.SITES["sanctuary"][3], W.SITES["sanctuary"][2], 5.2, 6.4),
    "eyrie": (*W.SITES["eyrie"][:2], W.SITES["eyrie"][3], W.SITES["eyrie"][2], 7.6, 7.6),
    "pass_gate": (168, -161.2, math.atan2(-34, 18), 30.0, 11.5, 4.0),
}

PINES = [(-24, -116, 1.1), (-66, -126, .9), (-151, -84, 1.2), (-90, -52, 1.1), (112, -122, 1.0), (118, -136, 1.2), (30, 100, 1.0), (-88, -66, .9),
         (150, -120, 1.1), (174, -30, 1.2), (-168, 30, 1.1), (86, -52, 1.2), (-8, -96, 1.0), (44, -78, .9)]
SNAGS = [(76.5, -29, 1.1), (-62, 24, 1.0), (28, 76, 1.05), (-30, 52, 1.2), (126, -62, 1.0), (-76, -26, 1.1), (36, -96, 1.0), (108, 44, .9)]
WORLD_SPACE = ["wayside", "stones", "cliffs", "crags", "fringe", "falls", "ice_arch", "viaduct", "floes", "shore"]          # modelled where they stand, against the real terrain mesh
# frozen water and the feet of the arch keep clear of trees and stones
STREAMS = [([(90, -130.5), (88.8, -121.4), (89, -112.5), (84, -101), (80, -88)], 3.0), ([(-46, -118), (-45.5, -110), (-46, -101), (-37, -88), (-26, -72)], 3.2),
           ([(79, -112.5), (99, -114.5)], 3.5), ([(-57, -106), (-35, -103.5)], 3.0), ([(-29, -151), (-19, -151)], 4.5), ([(40, -148), (56, -150)], 5.0)]
# where the owl comes down: open ground, x, z, yaw (it faces out over the drop)
PERCHES = [(9, 137.5, 3.14), (122, 75, -1.9), (95, -38, -2.4), (-44, -114.5, .25), (156, -149, -2.6), (-62, 36, 1.2)]
WALKER = [(-60, 90), (-58, 76), (-60, 64), (-55, 54), (-57, 42), (-51, 34), (-44, 42), (-41, 56), (-44, 72), (-52, 86)]      # along the edge of the west woods and back over the snow
LEDGE = (-191.0, -65.0)
# the old viaduct: "at" lies on the path to the trestle, in the middle of the second arch; first = local x of the first pier
VIADUCT = {"at": (-126.3, 37.3), "yaw": .10, "first": -17.4, "pitch": 11.6, "bays": 4, "deck": 21.0, "thick": 3.4}
STANDS = [
    ((112, 66), (150, 78), [("terrain_drift", 5.5, 4.4, .2, .85), ("bush", 6.2, 3.2, 0, 1.35), ("bush", 8.6, -4.0, 1, 1.4), ("verge_a", 10.5, 6.6, .3, 1.0), ("terrain_drift", 9.5, -6.2, -.2, 1.0), ("grass", 7.0, 2.0, 0, 1.2), ("grass", 8.0, -3.0, 0, 1.2), ("grass", 13.0, 3.0, 0, 1.1)]),
    ((150, 40), (190, 28), [("terrain_drift", 6.0, 4.0, .2, 1.0), ("bush", 6.4, 2.8, 0, 1.4), ("verge_d", 11.5, -5.6, .3, 1.1), ("terrain_drift", 9.0, -4.0, -.2, 1.2), ("bush", 9.6, -2.8, 1, 1.3), ("verge_a", 12.5, 5.4, .4, 1.15), ("grass", 7.4, 1.8, 0, 1.2), ("grass", 8.4, -1.9, 0, 1.2), ("grass", 13.0, 1.6, 0, 1.2)]),
    ((-43.1, -157.6), (-51.7, -176.0), [("verge_d", 6.0, 4.6, .3, 1.25), ("verge_a", 7.5, -5.2, -.4, 1.2), ("terrain_drift", 5.0, -1.8, .2, .9), ("grass", 5.6, 2.9, 0, 1.2), ("grass", 6.4, -3.4, 0, 1.2)]),
    ((.5, 126.5), (6, 60), [("terrain_drift", 4.6, 3.6, .2, .72), ("verge_a", 7.8, 5.4, .3, 1.05), ("terrain_drift", 3.4, -3.4, -.2, .62), ("verge_b", 8.2, -3.6, .5, .9), ("grass", 5.4, 1.9, 0, 1.2), ("grass", 6.2, -2.0, 0, 1.15), ("grass", 2.6, 2.7, 0, 1.0), ("bush", 4.2, 2.5, 0, 1.25), ("bush", 6.6, -2.7, 1, 1.35), ("bush", 9.0, 3.4, 2, 1.2),
                            ("terrain_drift", 12.5, 1.5, 0, .9), ("terrain_drift", 13.5, -7.0, .3, 1.1)]),
    ((-134.3, -31.5), (-100, -84), [("verge_a", .8, 4.9, .4, 1.1), ("terrain_drift", -.6, 3.0, .1, .55), ("terrain_drift", .4, -3.9, -.2, .75), ("grass", 1.0, 2.7, 0, 1.2), ("grass", .6, -2.6, 0, 1.1), ("grass", 2.2, 5.6, 0, 1.3), ("bush", 1.6, 3.5, 0, 1.3), ("bush", 1.8, -3.0, 2, 1.1), ("terrain_drift", 2.0, -6.2, .3, 1.0)]),
    ((-116.2, 59.5), (-124, 50), [("terrain_drift", 3.8, 2.5, .2, .62), ("terrain_drift", 3.0, -2.7, -.3, .70), ("verge_b", 7.0, -4.2, .8, .95), ("grass", 4.4, 1.9, 0, 1.1), ("grass", 5.6, -2.1, 0, 1.15), ("bush", 4.6, 2.9, 0, 1.35), ("bush", 6.0, -2.9, 1, 1.4), ("bush", 9.4, 2.9, 2, 1.2), ("verge_a", 8.6, 4.4, .3, .9)]),
    ((-37, -86), (-49, -112), [("verge_a", 5.4, 5.6, .5, 1.15), ("terrain_drift", 2.6, 4.6, .1, .7), ("verge_d", 9.5, -7.6, .2, 1.2), ("terrain_drift", 4.6, -5.0, -.2, .9), ("grass", 3.8, 5.0, 0, 1.2), ("grass", 4.2, -4.4, 0, 1.2), ("bush", 4.6, 4.0, 0, 1.3), ("verge_d", 13.5, 8.6, -.4, 1.35)]),
    ((-74, -124), (-56, -141), [("terrain_drift", 3.4, 2.7, .1, .65), ("verge_a", 5.6, 5.2, .2, 1.0), ("grass", 3.6, 2.0, 0, 1.2), ("terrain_drift", 6.6, -2.9, .4, .6), ("grass", 5.2, -2.1, 0, 1.0), ("bush", 4.4, 3.2, 0, 1.3), ("bush", 6.0, -2.6, 1, 1.2), ("terrain_drift", 9.5, 3.2, 0, .8)]),
    ((-104.5, -103.3), (-121, -112), [("terrain_drift", 2.4, 4.4, .2, .72), ("terrain_drift", 3.4, -4.3, -.2, .78), ("grass", 3.2, 3.6, 0, 1.15), ("grass", 4.2, -3.5, 0, 1.2), ("terrain_drift", 7.8, 6.4, .3, .95), ("terrain_drift", 8.4, -6.6, 0, .9), ("grass", 8.6, 5.4, 0, 1.2)]),
]
SPAWNS = [(-1.6, 128.6), (1.6, 128.6), (-.7, 126.2), (2.4, 126.0)]


def to_world(model, p):
    x, z, yaw, y, *_ = STATIC[model]
    c, s = math.cos(yaw), math.sin(yaw)
    return (x + c * p[0] + s * p[2], p[1], z - s * p[0] + c * p[2])


def spots():
    """name -> (x, z, yaw, y or None for ground, model or None)"""
    from structures import ANCHORS
    out = {}
    for m, d in ANCHORS.items():
        for k, v in d.items():
            if v is None:
                continue
            x, y, z = to_world(m, v)
            base = STATIC[m][3]
            ground = v[1] == 0
            out[k] = (x, z, v[3] + STATIC[m][2], None if ground else base + v[1])
    out["body"] = (83.6, -19.5, 2.2, None)
    out["clue_woods"] = (-116.8, 50.5, .6, None)
    out["clue_ridge"] = (92, -139.5, 1.2, None)
    out["npc_ivar"] = (-104.5, 67.5, -1.2, None)
    out["npc_tor"] = (-266.3, 163.2, -.60, None)          # by his fire in the wide land (wide_place.CAMPS), looking at the bridge
    out["npc_mira"] = out["npc_mira"]
    return out


ENEMIES = [
    (-137.5, -26.5, 0), (-117, -58, 1), (-96.5, -91.5, 0), (-91, -103, 0), (-60, -128, 0), (-43, -139, 0), (-72, -138, 0), (-24, -127, 0),
    (64, -116, 0), (80, -138, 0), (104, -141, 0), (146, -153.5, 0), (157, -144, 0), (-127, 30, 0)]
UPDRAFTS = [(-117, -52, 9, 60), (-84, -38, 9, 45), (-40, -106, 10, 55), (58, -124, 9, 55), (-150, -24, 9, 50), (128, -132, 10, 50),
            (60, -56, 11, 45), (-54, 22, 11, 45), (-20, 96, 9, 45)]
WILDLIFE = {
    "reindeer": [(34, 96, 14), (112, -66, 16), (62, 90, 12)],
    "fox": [(-70, 86, 12), (96, 30, 9), (-20, -92, 10)],
    "hare": [(-34, 104, 9), (-98, 56, 9), (120, 24, 8), (40, -92, 9)],
    "raven": [(-97, -88, 10), (84, -20, 8), (74, -147, 12), (134, 84, 10)],
    "wolf": [(-142, 57, 12), (-30, -114, 12), (140, -110, 16)],
}


def _clear(x, z, pad, sp):
    ok = np.ones(x.shape, bool)
    for m, (cx, cz, yaw, _, hx, hz) in STATIC.items():
        c, s = math.cos(yaw), math.sin(yaw)
        dx, dz = x - cx, z - cz
        lx, lz = c * dx - s * dz, s * dx + c * dz
        front = 7.0 if m in ("lodge", "cabin") else 17.0 if m == "relay_station" else 10.0 if m == "observatory" else (3.0 if m not in ("trestle", "pier", "boat", "relay_mast") else 0)
        ok &= ~((np.abs(lx) < hx + pad) & (lz > -hz - pad) & (lz < hz + pad + front))
        if m == "pier":
            ok &= ~((np.abs(lx) < 3) & (lz > -4) & (lz < 16))
    for v in sp.values():
        ok &= np.hypot(x - v[0], z - v[1]) > 1.9 + pad
    ok &= (np.hypot(x - 53, z + 164) > 10.5 + pad) & (np.hypot(x + 124.5, z + 113.5) > 11 + pad) & (np.hypot(x + 111.7, z + 108.9) > 14 + pad)   # eyrie, sanctuary, its forecourt
    for px, pz, _ in PERCHES:
        ok &= np.hypot(x - px, z - pz) > 5.5 + pad
    ok &= W.dist_poly(x, z, np.array(WALKER + WALKER[:1], float))[0] > 2.6 + pad
    ok &= W.dist_poly(x, z, np.array([(-2, 65.5), (6, 63.5), (14, 61.5), (22, 61)], float))[0] > .7 + pad      # the memory walked along the shore
    for line, r in STREAMS:
        ok &= W.dist_poly(x, z, np.array(line, float))[0] > r + pad * .6
    for x0, z0 in SPAWNS:
        ok &= np.hypot(x - x0, z - z0) > 4.0 + pad
    for x0, z0, _ in ENEMIES:
        ok &= np.hypot(x - x0, z - z0) > 1.7 + pad
    return ok


def slope(x, z, e=.8):
    return np.hypot(W.height(x + e, z) - W.height(x - e, z), W.height(x, z + e) - W.height(x, z - e)) / (2 * e)


def under_viaduct(x, z, tall):
    """True where a tree would grow through the viaduct, or a small thing would stand inside one of its piers or its fallen stones."""
    v = VIADUCT
    c, s = math.cos(v["yaw"]), math.sin(v["yaw"])
    dx, dz = x - v["at"][0], z - v["at"][1]
    a, b = c * dx - s * dz, abs(s * dx + c * dz)
    end = v["first"] + v["pitch"] * v["bays"]
    if tall:
        return b < 5.5 and v["first"] - 12 < a < end + 12
    return b < 4.2 and (v["first"] - 10 < a < v["first"] or min(abs(a - v["first"] - v["pitch"] * k) for k in range(v["bays"] + 1)) < 3.2 or end < a < end + 11.5)


def view_open(x, z, half=24.0):
    """True where a tall thing would not block the opening view down to the lake."""
    dx, dz = x - 0.0, 132.0 - z
    a = np.degrees(np.arctan2(dx, np.maximum(dz, .01)))
    return ~((dz > 0) & (dz < 92) & (a > -half) & (a < half + 13))


GLADE = ((-41.0, -153.0), -25.0, 23.0)          # behind the relay: from here the river valley lies open to the north-west


def glade(x, z):
    """True where a tree would stand in the view from the relay down the river valley."""
    (gx, gz), b, half = GLADE
    a = np.degrees(np.arctan2(x - gx, gz - z)) - b
    return (z < gz + 3) & (np.abs(a) < half) | (np.hypot(x - gx, z - gz) < 9)


OPEN = ((-130.0, -17.5, 4.5),)          # x, z, r: from here people first see, and shoot at, the sentinel that keeps the trestle


def forest_density(x, z):
    """0..1 tree density and birch share."""
    n = .5 + .5 * fbm(x, z, 34, 3, 201)
    g = lambda cx, cz, r, k=1.0: k * np.exp(-(((x - cx) ** 2 + (z - cz) ** 2) / r ** 2))
    d = g(-112, 66, 40, 1.5) + g(-120, 26, 26, 1.1) + g(-86, 96, 24, .9) + g(-150, 90, 34, 1.1) + g(-160, 20, 30, .9)       # west woods
    d += g(-84, -8, 26, .75) + g(-160, -60, 28, .9) + g(-120, -112, 26, 1.0) + g(-84, -92, 16, .5)                           # ravine, arch
    d += g(-60, -108, 24, .8) + g(-92, -150, 26, .9) + g(-30, -156, 20, .7)                                                 # below the relay
    d += g(50, -118, 16, .55) + g(98, -166, 20, .8) + g(96, -104, 26, .7) + g(44, -150, 14, .7)                             # below the archive
    d += g(140, -122, 22, .9) + g(176, -96, 26, .9) + g(170, -40, 24, .6) + g(118, -26, 12, .55)                             # east hillside
    d += g(0, 172, 40, 1.0) + g(-50, 158, 34, 1.0) + g(52, 164, 32, .9) + g(168, 110, 26, .8) + g(168, 60, 22, .6) + g(-24, 88, 9, .5)
    # the emptiness is deliberate: snowfields kept bare
    for cx, cz, r in ((66, 92, 26), (112, -78, 22), (-30, 60, 26), (30, -86, 20), (140, 24, 22), (0, 110, 24)):
        d = d * (1 - .97 * np.exp(-(((x - cx) ** 2 + (z - cz) ** 2) / r ** 2) ** 2))
    d = np.clip(d, 0, 1) * sstep(.34, .60, n + .15 * np.clip(d, 0, 1.2))
    b = g(-112, 60, 32, 1.7) + g(-100, 84, 20, 1.1) + g(-124, 34, 20, 1.1) + g(-84, -8, 14, .5) + g(110, 34, 12, .8)
    return d, np.clip(b, 0, .96)


_cache = {}
CELL = 40.0          # the game batches scatter per cell and model, so a stand is kept to few species: fewer draw calls, and more like a real wood
LEE = 2.78           # trees shaped by the wind all point the same way
MERGED = ("fence", "rail_fence", "woodpile", "lantern", "banner", "scarf_branch", "rock_a", "rock_b", "rock_c")   # built into wayside.glb; crates and barrels are not: they are loose bodies in the game


BUSH = ("shrub_a", "berry_a", "shrub_a")


def cell(x, z):
    return math.floor(x / CELL), math.floor(z / CELL)


def stand(x, z):
    """The species of a cell: two conifers with their share, two birches, one snowbank, one low plant, one shore plant."""
    k = cell(x, z)
    if k not in _cache:
        q = random.Random(k[0] * 7919 + k[1] * 104729 + 17)
        a, b = q.choice((("b", "a"), ("b", "a"), ("a", "b"), ("b", "c"), ("c", "b"), ("a", "c")))
        b1, b2 = q.sample("abc", 2)
        _cache[k] = {"fir": ("spruce_" + a, "spruce_" + b), "share": q.uniform(.58, .80), "birch": ("birch_" + b1, "birch_" + b2),
                     "bank": "snowbank_" + q.choice("ab"), "low": (low := q.choice(("heather_a", "berry_a", "moss_a", "willow_a", "berry_a", "shrub_a"))), "bush": low if low in ("berry_a", "shrub_a") else BUSH[(k[0] * 7 + k[1] * 3) % 3], "wood": low, "shore": q.choice(("rushes_a", "reeds_a")),
                     "verge": q.choice((("verge_a", "terrain_drift"), ("verge_d", "terrain_drift"), ("verge_b", "terrain_drift"), ("verge_a", "verge_b"), ("verge_d", "verge_b")))}
    return _cache[k]


HUMPS = ((2.35, 2.15, 1.75), (.55, 2.95, 1.15), (-2.55, 1.75, 1.35))          # the mounds of terrain_drift: x, z, radius


def off_path(x, z, yaw, s):
    """Slides a drift aside until none of its mounds lies on a path."""
    c, n = math.cos(yaw), math.sin(yaw)
    for _ in range(6):
        worst, push = 0.0, None
        for lx, lz, r in HUMPS:
            p = np.array([x + (c * lx + n * lz) * s, z + (-n * lx + c * lz) * s])
            q = p[None] + np.array([[0, 0], [.4, 0], [-.4, 0], [0, .4], [0, -.4]])
            d = W.route_field(q[:, 0], q[:, 1])[0]
            lack = 1.15 + r * s - d[0]
            if lack > worst:
                g = np.array([d[1] - d[2], d[3] - d[4]])
                worst, push = lack, g / (np.linalg.norm(g) + 1e-9)
        if push is None:
            break
        x, z = x + push[0] * (worst + .05), z + push[1] * (worst + .05)
    return x, z


def verges(add, r, sp, out):
    """Still lifes (verge.py) shoulder to shoulder along the paths: low drifts at the edge, stone and timber behind, thinning out at fifteen metres."""
    from wo import light
    L = light.to_sun()
    shade = math.atan2(-L[0], -L[2])          # drifts turn their hollow side away from the sun, so each shows a lit back and a blue lee
    trees = np.array([(q[0], q[1]) for k, v in out.items() if k[:4] in ("spru", "birc", "pine", "trun") for q in v])
    taken, grass, by_hand, bushes = [], [], [], []
    for name in W.ROUTES:
        p = W.route(name, 1.0)
        n = len(p)
        for near, far, every in ((2.7, 3.9, 4.6), (5.0, 7.4, 5.4), (8.6, 11.5, 8.0), (12.5, 16.0, 11.0)):
            for side in (-1, 1):
                s = r.uniform(0, every)
                while s < n - 1:
                    i = int(s)
                    a, b = p[max(i - 1, 0)][:2], p[min(i + 1, n - 1)][:2]
                    u = (b - a) / (np.linalg.norm(b - a) + 1e-9)
                    q = p[i][:2] + np.array([-u[1], u[0]]) * side * r.uniform(near, far)
                    s += every * r.uniform(.7, 1.3)
                    v, sc, turn = r.uniform(), r.uniform(.78, 1.22) if near > 3 else r.uniform(.45, .72), r.uniform(-.55, .55)
                    x, z = q[None, 0], q[None, 1]
                    dr = float(W.route_field(x, z)[0][0])
                    if dr < near - .2 or float(W.lake_sd(x, z)[0]) < 5.5 or float(W.edge(x, z)[0]) > -3 or float(slope(x, z, 1.6)[0]) > .55:
                        continue
                    if not _clear(x, z, 1.9 if near > 3 else .5, sp)[0] or float(W.dist_poly(x, z, W.RAVINE)[0][0]) < 13:
                        continue
                    if any(math.hypot(q[0] - t[0], q[1] - t[1]) < (3.6 if near > 3 else 2.9) for t in taken) or np.min(np.hypot(trees[:, 0] - q[0], trees[:, 1] - q[1])) < 1.7:
                        continue
                    kinds = stand(q[0], q[1])["verge"]
                    k = "terrain_drift" if near < 3 or (v > .80 and near < 9) else kinds[0] if v < .5 else kinds[1]        # what is solid keeps off the path
                    if k == "verge_d" and (dr < 5.4 or math.hypot(q[0] - 131, q[1] - 80) < 13):          # nor does a rock hide the hamlet from its square
                        k = "terrain_drift"
                    taken.append(q)
                    add(k, q[0], q[1], shade + turn * (2.2 if k == "verge_b" else 1.0), sc)
                    if k != "terrain_drift":          # whatever stands in the wind has a drift behind it
                        add("terrain_drift", q[0] - math.sin(shade) * 1.1 * sc, q[1] - math.cos(shade) * 1.1 * sc, shade + turn * .5, sc * r.uniform(.55, .80))
                    for g in range(2 if near < 9 else 1):
                        t, d = r.uniform(0, 6.28), r.uniform(1.0, 2.3) * sc
                        c = q + np.array([math.sin(t), math.cos(t)]) * d
                        grass.append((c, r.uniform(.9, 1.45)))
                        if g == 0 and k != "terrain_drift" and v * 7 % 1 < .45:          # a dwarf birch or a berry bush in the shelter of the stone
                            bushes.append((c, r.uniform(1.0, 1.4)))
                        elif g == 0:
                            grass.append((c + r.uniform(-.45, .45, 2), r.uniform(.7, 1.1)))
    # where people stop and look: composed by hand. feet, way they face, then (kind, metres ahead, metres to the right, turn, size)
    for (fx, fz), (tx, tz), still in STANDS:
        u = np.array([tx - fx, tz - fz], float)
        u /= np.linalg.norm(u)
        for k, ahead, right, turn, sc in still:
            q = np.array([fx, fz]) + u * ahead + np.array([-u[1], u[0]]) * right
            for kk in out:
                if kk.startswith(("verge", "snowbank", "terrain_drift")):
                    out[kk] = [o for o in out[kk] if math.hypot(o[0] - q[0], o[1] - q[1]) > 2.6]
            if k == "bush":
                add("shrub_a", q[0], q[1], shade + turn, sc)
            elif k == "grass":
                by_hand += [(q + r.uniform(-.5, .5, 2), sc * r.uniform(.8, 1.2)) for _ in range(5)]
            else:
                add(k, q[0], q[1], shade + turn, sc)
                by_hand += [(q + np.array([math.sin(t), math.cos(t)]) * 1.5 * sc, r.uniform(1.0, 1.4)) for t in r.uniform(0, 6.28, 2)]
    for c, sc in grass:
        x, z = c[None, 0], c[None, 1]
        if W.route_field(x, z)[0][0] > 1.4 and W.lake_sd(x, z)[0] > 4.5 and _clear(x, z, .1, sp)[0]:
            add("grass_tuft", c[0], c[1], r.uniform(0, 6.28), sc)
    for c, sc in bushes:
        x, z = c[None, 0], c[None, 1]
        if W.route_field(x, z)[0][0] > 2.2 and W.lake_sd(x, z)[0] > 4.5 and _clear(x, z, .4, sp)[0]:
            add(stand(c[0], c[1])["bush"], c[0], c[1], r.uniform(0, 6.28), sc)
    for c, sc in by_hand:
        if W.route_field(c[None, 0], c[None, 1])[0][0] > 1.2:
            add("grass_tuft", c[0], c[1], r.uniform(0, 6.28), sc)


def scatter():
    if _cache:
        return _cache["s"]
    rnd = random.Random(2026)
    sp = spots()
    out = {}
    add = lambda k, x, z, yaw, s, dy=0.0: out.setdefault(k, []).append((float(x), float(z), float(yaw), float(s), float(dy)))
    # ---- trees on a jittered grid --------------------------------
    g = 4.15
    xs = np.arange(-208, 208, g)
    X, Z = np.meshgrid(xs, xs)
    r = np.random.RandomState(7)
    X = (X + r.uniform(-.46, .46, X.shape) * g).ravel()
    Z = (Z + r.uniform(-.46, .46, Z.shape) * g).ravel()
    d, b = forest_density(X, Z)
    e = W.edge(X, Z)
    # the rim above the walls carries a dark fringe, broken by gaps
    rim = (e > 15) & (e < 28) & (value(X, Z, 30, 303) > .05)
    d = np.where(rim, .55, np.where(e > 1, 0, d))
    d = d * (1 - W.notch(X, Z))
    dr, _ = W.route_field(X, Z)
    in_woods = np.hypot(X + 112, Z - 58) < 48
    keep = (r.uniform(0, 1, X.shape) < d) & (dr > np.where(in_woods, 3.2, 4.4)) & (W.lake_sd(X, Z) > 5)
    keep &= (np.abs(X) < 209) & (np.abs(Z) < 209)
    X, Z, d, b, dr, rim = (q[keep] for q in (X, Z, d, b, dr, rim))
    s = slope(X, Z)
    ok = (s < .95) & _clear(X, Z, 1.6, sp) & view_open(X, Z) & ~glade(X, Z)
    for (fx, fz), (tx, tz), _ in STANDS:          # room for the camera behind whoever stands here, and for the first look ahead
        k_ = math.hypot(tx - fx, tz - fz)
        ux, uz = (tx - fx) / k_, (tz - fz) / k_
        al, ac = (X - fx) * ux + (Z - fz) * uz, np.abs((X - fx) * uz - (Z - fz) * ux)
        ok &= ~((al > -7) & (al < 9) & (ac < 4.6 + .25 * np.maximum(al, 0)))
    for ox, oz, r_ in OPEN:
        ok &= np.hypot(X - ox, Z - oz) > r_
    rv, _, _ = W.dist_poly(X, Z, W.RAVINE)
    ok &= rv > 11
    cn, _, _ = W.dist_poly(X, Z, np.array([(150, -153, 0), (162, -158, 0), (196, -176, 0), (238, -186, 0)], float))
    ok &= cn > 9
    X, Z, d, b, rim = (q[ok] for q in (X, Z, d, b, rim))
    u = r.uniform(0, 1, (4, len(X)))
    count = {}
    for i in range(len(X)):
        count[cell(X[i], Z[i])] = count.get(cell(X[i], Z[i]), 0) + 1
    # a cell with one or two strays costs as much to draw as a full stand: leave that snow empty
    wooded = {k for k, c in count.items() if c > 3}
    for i in range(len(X)):
        if cell(X[i], Z[i]) not in wooded and max(abs(X[i]), abs(Z[i])) < W.BOUND:
            continue
        yaw = u[0, i] * 2 * PI
        st = stand(X[i], Z[i])
        if max(abs(X[i]), abs(Z[i])) >= W.BOUND:      # out of reach: merged into fringe.glb
            add("_fringe", X[i], Z[i], yaw, .80 + .55 * u[3, i])
        elif u[1, i] < b[i] and not rim[i]:
            add(st["birch"][int(u[2, i] > .6)], X[i], Z[i], yaw, .85 + .4 * u[3, i])
        elif u[2, i] < .012:
            add("trunk_a", X[i], Z[i], yaw, .8 + .5 * u[3, i])
        elif (d[i] < .52 or u[2, i] > .93) and u[1, i] > .80:
            add("sapling_a", X[i], Z[i], yaw, .7 + .7 * u[3, i])
        else:
            k = st["fir"][int(u[2, i] > st["share"])]
            add(k, X[i], Z[i], LEE + (yaw - PI) * .16 if k == "spruce_a" else yaw, .74 + .52 * u[3, i])
    # hand-placed composition trees: frame of the opening view, lone sentinels on the snow
    for k, x, z, s_ in (("spruce_b", 15.5, 115, 1.20), ("spruce_a", 21.5, 119.5, 1.05), ("spruce_b", 21.5, 109, .92),
                        ("spruce_b", -25, 104, 1.05), ("spruce_a", -20.5, 100, .85),
                        ("spruce_a", 66, 84, 1.25), ("sapling_a", 69.5, 86.5, 1.2), ("spruce_b", 104, -24.5, 1.0), ("spruce_b", 107, -14, 1.1), ("spruce_a", 105.5, -1.5, .85),
                        ("birch_a", 86.5, 13, 1.0), ("spruce_b", -56, -159, 1.1), ("spruce_a", 60, -128, .7),
                        ("spruce_b", 150, 60, 1.15), ("spruce_a", 154, 64, .95), ("spruce_b", 142, 100, 1.1), ("spruce_a", 147, 104, .9), ("birch_b", 115, 103, 1.0)):
        add(k, x, z, LEE + rnd.uniform(-.5, .5) if k == "spruce_a" else rnd.random() * 6.28, s_)
    # pines lean out from the lips of the cliffs, dead trunks stand where nothing else does
    for x, z, s_ in PINES:
        add("pine_a", x, z, LEE - PI + rnd.uniform(-.35, .35), s_)
    for x, z, s_ in SNAGS:
        add("trunk_a", x, z, rnd.random() * 6.28, s_)
    # ---- the first fifteen metres beside every path ----------------
    verges(add, r, sp, out)
    for k, x_, z_, y_, s_ in (("rock_a", 8.5, 113, .4, 1.3), ("rock_c", 6.4, 114.5, 1.4, 1.2), ("rock_b", 104, -17.2, .5, 1.4), ("rock_a", 87.8, -20.5, 2.0, 1.1), ("rock_c", 85.9, -22, .3, 1.2)):
        add(k, x_, z_, y_, s_, -.1)
    # ---- golden grass, shrubs, berries ----------------------------
    n = 60000
    x, z = r.uniform(-184, 184, n), r.uniform(-184, 184, n)
    dr, _ = W.route_field(x, z)
    lk = W.lake_sd(x, z)
    f, _ = forest_density(x, z)
    clump = .5 + .5 * value(x, z, 5.0, 401)
    big = .5 + .5 * value(x, z, 23.0, 402)
    p = sstep(.60, .86, clump) * (.10 + .75 * np.exp(-((lk - 8.5) / 4.0) ** 2) + .55 * np.exp(-((dr - 4.2) / 1.8) ** 2) + .18 * sstep(.5, .8, big)) * (1 - .6 * f)
    ref = np.exp(-(((x - 3) / 14) ** 2 + ((z - 117) / 9) ** 2)) + np.exp(-(((x - 88) / 9) ** 2 + ((z + 16) / 8) ** 2)) + .8 * np.exp(-(((x - 120) / 14) ** 2 + ((z - 72) / 10) ** 2))
    p = np.clip(p + .30 * ref * sstep(.52, .75, clump), 0, 1)
    ok = (r.uniform(0, 1, n) < p * .80) & (dr > 1.7) & (lk > 5.0) & (W.edge(x, z) < -2)
    x, z, dr, lk, f = x[ok], z[ok], dr[ok], lk[ok], f[ok]
    ok = (slope(x, z) < .85) & _clear(x, z, .2, sp) & (W.dist_poly(x, z, W.RAVINE)[0] > 13)
    x, z, dr, lk, f = x[ok], z[ok], dr[ok], lk[ok], f[ok]
    q = r.uniform(0, 1, (3, len(x)))
    for i in range(len(x)):
        if q[0, i] < .86:
            add("grass_tuft", x[i], z[i], q[1, i] * 6.28, .75 + .55 * q[2, i])
        elif dr[i] > 2.4:
            st = stand(x[i], z[i])
            k = st["shore"] if lk[i] < 9 and q[0, i] < .93 else st["low"] if q[0, i] < .888 and dr[i] > 3 else st["wood"] if f[i] > .2 else st["bush"]
            if k not in ("shrub_a", "berry_a") and cell(x[i], z[i]) not in wooded:
                k = st["bush"]
            add(k, x[i], z[i], q[1, i] * 6.28, .8 + .7 * q[2, i])
    # reeds and rushes stand in beds along the shore, willow behind them
    n = 9000
    x, z = r.uniform(-75, 135, n), r.uniform(-72, 92, n)
    lk = W.lake_sd(x, z)
    bed = value(x, z, 15.0, 411)
    dr, _ = W.route_field(x, z)
    ok = (bed > .30) & (((lk > 3.2) & (lk < 6.5)) | ((lk > 9) & (lk < 15) & (r.uniform(0, 1, n) < .22))) & (dr > 3) & (r.uniform(0, 1, n) < .34)
    ok &= _clear(x, z, .6, sp)
    for i in np.where(ok)[0]:
        if cell(x[i], z[i]) in wooded:
            add(stand(x[i], z[i])["shore"] if lk[i] < 7 else "shrub_a", x[i], z[i], r.uniform(0, 6.28), r.uniform(.8, 1.35))
    # ---- snowbanks along walls and shore ---------------------------
    n = 1500
    x, z = r.uniform(-182, 182, n), r.uniform(-182, 182, n)
    e = W.edge(x, z)
    dr, _ = W.route_field(x, z)
    lk = W.lake_sd(x, z)
    ok = ((e > -8) & (e < -3)) & (dr > 5.5) & (lk > 6) & (e < -2.5) & (slope(x, z) < .5) & _clear(x, z, 2.6, sp)
    for i in np.where(ok)[0][:150]:
        add(stand(x[i], z[i])["bank"], x[i], z[i], r.uniform(0, 6.28), r.uniform(.8, 1.5), -.05)
    # ---- lived-in props --------------------------------------------
    at = lambda m, k, x, z, yaw=0.0, s=1.0: add(k, *(lambda q: (q[0], q[2]))(to_world(m, (x, 0, z))), yaw + STATIC[m][2], s)
    at("lodge", "woodpile", 6.6, 1.0, PI / 2); at("lodge", "woodpile", 6.6, -1.0, PI / 2); at("lodge", "barrel", -5.4, 4.15); at("lodge", "barrel", -5.5, 5.95, 1)
    at("lodge", "crate", 6.0, 4.4, .3); at("lodge", "crate", -6.2, 5.0, -.2, .8); at("lodge", "lantern", -7.4, 6.9, -.4); at("lodge", "lantern", 4.2, 10.2, 2.6)
    at("cabin", "woodpile", -4.4, -.4, PI / 2); at("cabin", "barrel", 4.3, 1.9); at("cabin", "crate", 4.5, .7, .4, .85); at("cabin", "lantern", -4.5, 7.3, .3)
    at("storage_office", "crate", -3.2, 3.7, .2); at("storage_office", "crate", -2.0, 4.0, -.4, .8); at("storage_office", "barrel", 3.6, 3.5); at("storage_office", "barrel", 4.3, 3.2, 1)
    at("hamlet_house_a", "woodpile", -3.6, 0, PI / 2); at("hamlet_house_a", "barrel", 2.6, 4.3); at("hamlet_house_b", "barrel", 2.4, 4.0); at("hamlet_house_b", "crate", 3.9, 3.6, .7, .8)
    at("relay_station", "crate", -5.2, 4.9, .1); at("relay_station", "crate", -4.1, 5.0, -.3, .8); at("relay_station", "barrel", 3.6, 4.9); at("relay_station", "barrel", 4.4, 4.7, 2)
    at("observatory", "lantern", 3.4, 7.6, 2.2); at("observatory", "barrel", -3.6, 4.9); at("pass_gate", "lantern", 2.4, 3.4, 2.4); at("pass_gate", "crate", -5.4, 3.9, .3); at("pass_gate", "barrel", 6.6, 2.6)
    # trail lanterns and ember banners mark the way, sparse
    for rn, t, side in (("refuge_woods", .30, 1), ("refuge_woods", .72, -1), ("woods_bridge", .45, 1), ("arch_relay", .55, 1), ("relay_notch", .5, -1), ("notch_archive", .55, 1),
                        ("archive_pass", .5, 1), ("pass_cabin", .45, -1), ("cabin_hamlet", .55, 1), ("hamlet_refuge", .35, -1), ("hamlet_refuge", .75, 1), ("refuge_lake", .55, 1)):
        p = W.route(rn)
        i = int(t * (len(p) - 2))
        a = (p[i + 1] - p[i])[:2]
        a /= np.linalg.norm(a)
        q = p[i][:2] + np.array([-a[1], a[0]]) * 2.5 * side
        add("lantern", q[0], q[1], math.atan2(-a[1] * -side, a[0] * -side) if False else math.atan2(a[1] * side, -a[0] * side) + PI / 2, 1.0)
    for x, z, yw in ((-136.5, -27.2, BRIDGE_YAW + PI), (-129.6, -26.0, BRIDGE_YAW + PI), (148, -149, -1.2), (-47, -131, .2), (66, -133, .2), (9, 84, .2), (-6, -103, -.6)):
        add("banner", x, z, yw, 1.0)
    # scarf branch beside the woods path
    add("scarf_branch", -118.6, 49.3, .5, 1.0)
    # fences: refuge lip, hamlet lanes, cabin shore
    def run(k, L, pts, gaps=()):
        for j in range(len(pts) - 1):
            a, c = np.array(pts[j], float), np.array(pts[j + 1], float)
            n_ = max(1, round(np.linalg.norm(c - a) / L))
            for i in range(n_):
                if (j, i) in gaps:
                    continue
                q = a + (c - a) * (i + .5) / n_
                add(k, q[0], q[1], math.atan2(-(c - a)[1], (c - a)[0]), 1.0)
    run("fence", 2.0, [(-6.5, 114.0), (1.5, 113.6)], ((0, 2),))
    run("rail_fence", 3.1, [(120.5, 88), (117, 100), (121, 109)], ((0, 0), (0, 1)))
    run("rail_fence", 3.1, [(137, 62), (150, 58.5), (154, 70)], ())
    run("rail_fence", 3.1, [(98.5, 2.5), (104, 7.5)], ())
    run("fence", 2.0, [(-66, -131.5), (-73, -136)], ((0, 1),))
    out["terrain_drift"] = [(*off_path(x, z, yaw, k), yaw, k, dy) for x, z, yaw, k, dy in out["terrain_drift"]]
    for k, items in out.items():
        out[k] = [t for t in items if not under_viaduct(t[0], t[1], k.split("_")[0] in ("spruce", "birch", "pine", "trunk", "sapling"))]
    for k in ("verge_a", "verge_b", "verge_d"):          # whoever comes to an owl's perch stands in front of it
        out[k] = [t for t in out[k] if all(math.hypot(t[0] - x - 1.6 * math.sin(a), t[1] - z - 1.6 * math.cos(a)) > 1.6 + 1.2 * t[3] for x, z, a in PERCHES)]
    _cache["s"] = out
    return out
