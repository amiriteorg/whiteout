"""The valley: places, routes, and one analytic height field shared by terrain, outer landscape and layout.
x east, z south (north is -Z), metres."""
import math
import numpy as np
from .noise import fbm, value, sstep

BOUND = 200.0
EXTENT = 212.0          # the walkable mesh runs a little past the boundary
PLACES = {
    "refuge": (0, 128, 14.0), "lake": (18, 0, 0.0), "cabin": (94, -10, 1.8), "hamlet": (130, 82, 2.5),
    "woods": (-112, 64, 8.0), "bridge": (-117, -58, 22.0), "relay": (-54, -140, 38.0), "archive": (72, -144, 44.0),
    "pass": (162, -158, 30.0)}
BRIDGE_S, BRIDGE_N, BRIDGE_Y = np.array([-134.0, -32.0]), np.array([-100.0, -84.0]), 22.0

# Each route point carries its ground height; the terrain follows it.
ROUTES = {
    "refuge_woods": [(0, 128, 14), (-22, 124, 13.6), (-48, 112, 12), (-74, 98, 10), (-92, 80, 8.6), (-112, 64, 8)],
    "woods_bridge": [(-112, 64, 8), (-126, 46, 9), (-126, 24, 12), (-141, 6, 16.5), (-146, -14, 20.5), (-139, -26, 22), (-134, -32, 22)],
    "arch_relay": [(-100, -84, 22), (-92, -96, 23), (-88, -112, 27), (-74, -124, 33), (-60, -131, 37.6), (-54, -134, 38)],
    "relay_notch": [(-54, -134, 38), (-42, -134.5, 37.6), (-30, -130.5, 32.4), (-18, -123.5, 25.6), (-7, -112.5, 17.8), (4, -107, 11.6), (14, -108, 7)],
    "notch_archive": [(14, -108, 7), (30, -101, 13.5), (48, -102, 22.5), (62, -112, 31), (70, -126, 39.5), (72, -137, 44)],
    "archive_pass": [(72, -137, 44), (80, -134.5, 43), (91, -135.5, 39.6), (112, -144, 33), (136, -151, 30), (162, -158, 30)],
    "pass_cabin": [(162, -158, 30), (161, -144, 28.9), (160, -134, 26.4), (152, -104, 17), (140, -74, 10), (124, -46, 5), (108, -25, 2.4), (90, -18, 1.4), (83, -10, 1.0)],
    "cabin_hamlet": [(83, -10, 1.0), (88, 3, 1.3), (104, 14, 2), (118, 38, 2.2), (126, 60, 2.5), (128, 82, 2.5)],
    "hamlet_refuge": [(128, 82, 2.5), (108, 98, 5), (82, 113, 9), (54, 123, 12.4), (26, 128, 13.8), (0, 128, 14)],
    "refuge_lake": [(0, 128, 14), (6, 108, 10.4), (10, 86, 5.4), (14, 68, 1.8), (16, 50, .3)],
    "woods_lake": [(-112, 64, 8), (-94, 48, 6), (-76, 30, 3), (-60, 14, .6)],
    "lake_notch": [(16, -50, .3), (12, -78, 3), (14, -108, 7), (15, -140, 6.6), (17, -172, 6)],
    "arch_sanctuary": [(-93, -94.5, 22.9), (-99, -99, 25), (-105, -103.5, 27.6), (-109, -106, 28)],
    "archive_eyrie": [(72, -137, 44), (64, -137.5, 44), (59.4, -145, 45.0), (60.4, -152, 48.0), (57.8, -159.2, 49.5)],
}
# the two sealed places: x, z, ground height, yaw of the way in (+Z of the model)
SITES = {"sanctuary": (-123.0, -113.0, 28.0, 1.22), "eyrie": (53.0, -164.0, 49.5, math.pi / 4)}
LOOP = ["refuge_woods", "woods_bridge", None, "arch_relay", "relay_notch", "notch_archive", "archive_pass", "pass_cabin",
        "cabin_hamlet", "hamlet_refuge"]

RAVINE = np.array([(-206, -118, 24), (-176, -94, 14), (-150, -79, 8), (-117, -58, 4), (-90, -40, 1.6), (-66, -24, .4), (-52, -14, .2)], float)
# the river valley: out of the notch and away to the north-west, between the two great massifs
FJORD = np.array([(16, -196, 46), (20, -290, 62), (-30, -430, 84), (-130, -600, 108), (-270, -790, 140), (-440, -1000, 185), (-680, -1330, 260), (-1000, -1750, 380)], float)

# Clean cliffs. Along each line (x, z, height at the foot) the ground on the left of travel drops in one step; `top` lifts the lip, `reach` is how far the foot runs out.
SCARPS = [
    dict(line=[(112, -115, 23), (104, -119, 20), (94, -121, 18.5), (84, -119.5, 18), (76, -115.5, 20), (73, -108, 24)], top=37.5, reach=15, fade=16),          # under the archive: the great fall
    dict(line=[(-26, -108, 16), (-36, -107, 13.5), (-46, -108, 13), (-56, -110, 14), (-66, -113, 18), (-74, -112, 26)], top=29.5, reach=13, fade=15),       # under the relay: the lower fall
    dict(line=[(-28, -121.5, 29), (-38, -122, 29.5), (-50, -120.5, 29.5), (-60, -121, 30), (-67, -120, 31)], top=37.6, reach=6, fade=6),                      # and the one above it
    dict(line=[(54.5, -114.5, 24), (58, -119, 21), (60, -123.5, 20), (61, -130, 22), (60, -138, 22), (54.5, -143, 21), (47, -150, 20), (43, -158, 19),
               (42.5, -168, 20), (46, -177, 24)], top=None, reach=9, fade=12),                                                                                       # west flank of the archive hill
]

# extra ground control: (x, z, h)
_CTRL = np.array([
    # south rim and refuge shoulder
    (-20, 160, 20), (24, 160, 19), (0, 176, 24), (60, 160, 18), (-60, 150, 19), (-104, 140, 22), (-150, 130, 24), (110, 150, 14), (150, 130, 9),
    (170, 100, 7), (165, 60, 6), (178, 20, 9), (170, -30, 12), (178, -80, 19), (176, -120, 27), (100, 70, 1.4), (74, 72, 2.2), (46, 84, 5.4), (20, 66, 1.5),
    (40, 104, 9), (-16, 100, 9.2), (-24, 74, 4), (-44, 58, 2.5), (-60, 80, 6.2), (-34, 92, 7.4), (-84, 116, 13), (-120, 100, 13), (-150, 80, 14),
    (-90, 62, 6.4), (-140, 58, 12), (-165, 40, 19), (-108, 20, 9), (-82, 8, 4.5), (-100, -4, 11), (-118, -8, 17), (-160, 0, 24), (-170, -40, 28), (-120, -36, 21.5),
    (-90, -14, 9), (-72, -44, 9), (-84, -64, 18), (-60, -66, 14), (-44, -58, 6), (-120, -100, 25), (-150, -120, 31), (-110, -140, 34), (-90, -165, 40),
    (-54, -140, 38), (-40, -160, 38), (-62, -112, 27), (-40, -100, 17), (-24, -84, 7), (-12, -152, 20), (0, -160, 10), (0, -84, 4), (30, -84, 4.4), (15, -160, 6.4),
    (34, -150, 20), (30, -126, 13), (50, -80, 7), (48, -62, 2.6), (72, -62, 4), (74, -96, 15), (72, -144, 44), (54, -160, 38), (92, -164, 42), (96, -112, 24), (110, -84, 12),
    (120, -116, 22), (100, -56, 5), (84, -40, 2), (130, -168, 36), (162, -158, 30), (130, -10, 4.2), (112, -4, 2.8), (140, 40, 4), (130, 82, 2.5), (150, 88, 4)], float)

_ALL = {}


def spline(pts, step=1.0):
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(np.linalg.norm((c - b)[:2]) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-1])
    return np.array(out)


def route(name, step=1.0):
    k = (name, step)
    if k not in _ALL:
        _ALL[k] = spline(ROUTES[name], step)
    return _ALL[k]


def dist_poly(x, z, poly):
    """Distance to a polyline, interpolated third column (if any), signed side (>0 right of travel)."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.full(x.shape, 1e9)
    val = np.zeros(x.shape)
    side = np.ones(x.shape)
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        d = (b - a)[:2]
        t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d + 1e-12), 0, 1)
        qx, qz = x - a[0] - t * d[0], z - a[1] - t * d[1]
        q = np.hypot(qx, qz)
        m = q < best
        best = np.where(m, q, best)
        if len(a) > 2:
            val = np.where(m, a[2] + (b[2] - a[2]) * t, val)
        side = np.where(m, np.sign(d[0] * qz - d[1] * qx), side)
    return best, val, side


def route_field(x, z):
    """Distance to the nearest route and that route's ground height there (smoothly blended)."""
    x = np.asarray(x, float)
    w = np.zeros(x.shape)
    h = np.zeros(x.shape)
    dmin = np.full(x.shape, 1e9)
    for n in ROUTES:
        d, v, _ = dist_poly(x, z, route(n, 3.0))
        k = 1.0 / (d * d + 0.6) ** 2
        w += k
        h += k * v
        dmin = np.minimum(dmin, d)
    return dmin, h / w


def lake_sd(x, z):
    """Signed distance-ish in metres to the shore, negative on the ice. Ellipse, hamlet bay, stream mouth and cabin bank."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    dx, dz = (x - 18) / 74.0, (z - 0) / 51.5
    r = np.hypot(dx, dz)
    a = np.arctan2(dz, dx)
    wob = 2.6 * np.sin(3 * a + 0.7) + 2.0 * np.sin(5 * a + 2.1) + 1.3 * np.sin(9 * a) + .7 * np.sin(17 * a + 1)
    e = (r - 1.0) * (51.5 + 22.5 * np.cos(a) ** 2) + wob * np.minimum(r, 1.3)
    bay = np.hypot((x - 97) / 1.15, z - 52) - 19.5 + 1.2 * np.sin(5 * np.arctan2(z - 52, x - 97))
    k = 9.0
    t = np.clip(0.5 + 0.5 * (bay - e) / k, 0, 1)
    d = bay * (1 - t) + e * t - k * t * (1 - t)
    bank = 7.0 * np.exp(-(((x - 88) / 11) ** 2 + ((z + 9) / 15) ** 2))
    return d + bank


def edge(x, z):
    """>0 beyond the foot of the boundary wall."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    a = np.arctan2(z, x)
    q = (np.abs(x) ** 7 + np.abs(z) ** 7) ** (1 / 7)
    wob = 4.0 * np.sin(3 * a + 1.0) + 3.6 * np.sin(8 * a + 0.3) + 2.6 * np.sin(19 * a + 2.0) + 1.8 * np.sin(43 * a)
    return q - (182 + wob)


def outer_height(x, z):
    """Landscape beyond the walls, defined everywhere, continuous with the wall tops."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    R = np.hypot(x, z)
    far = sstep(180, 900, R)
    big = fbm(x, z, 520, 4, 101)
    ridge = 1 - np.abs(value(x, z, 330, 131))
    h = 42 + 30 * fbm(x, z, 150, 3, 77) + far * (70 * big + 120 * ridge ** 2 * (0.4 + .6 * far) - 20)
    # broad empty snowfields: east shelf and south basin
    for cx, cz, r, lv in ((520, 160, 330, 34), (-120, 560, 330, 40), (-560, -180, 260, 58), (330, -420, 170, 30), (-120, -330, 210, 12)):
        q = 1 - sstep(.45, 1.0, np.hypot(x - cx, z - cz) / r)
        h = h * (1 - .85 * q) + (lv + 5 * value(x, z, 90, 4)) * .85 * q
    d, w, _ = dist_poly(x, z, FJORD)
    w = w * (1 + .22 * value(x, z, 120, 8) + .10 * value(x, z, 45, 9))
    head = 26 * np.exp(-((d - w - 45) / 40) ** 2) * sstep(0, 260, -z - 150)
    head = head * (1 - .9 * np.exp(-(((x + 150) / 150) ** 2 + ((z + 390) / 150) ** 2) ** 2))          # the near bank stays low where the relay looks over it
    s = sstep(0, 1, (d - w) / (34 + 0.12 * w))
    h = np.maximum(h + head, 6)
    h = h * s - 1.0 * (1 - s)
    # the pass road leaves through a canyon to the north-east
    c = np.array([(162, -158, 30), (196, -176, 31), (238, -186, 33), (290, -230, 36), (330, -300, 32)], float)
    d, v, _ = dist_poly(x, z, c)
    k = 1 - sstep(6.5, 17, d)
    return h * (1 - k) + np.minimum(h, v) * k


def scarps(x, z, h, dr):
    for sc in SCARPS:
        p = np.array(sc["line"], float)
        d, floor, side = dist_poly(x, z, p)
        d = np.where(side < 0, d, -d)            # > 0 on the low side
        # the ends melt into the hill
        end = np.minimum(np.hypot(x - p[0, 0], z - p[0, 1]), np.hypot(x - p[-1, 0], z - p[-1, 1]))
        k = sstep(1.0, 9.0, end) * sstep(3.5, 7.0, dr)
        d = d + .9 * value(x, z, 9, 71) + .5 * value(x, z, 4, 72)
        if sc["top"] is not None:
            q = k * sstep(-13, -3, d) * (d < 2.4) * sstep(7.0, 14.0, dr)
            h = np.where(q > 0, h + np.maximum(sc["top"] + .5 * value(x, z, 7, 73) - h, 0) * q, h)
        q = k * sstep(.0, 2.2, d) * (1 - sstep(sc["reach"], sc["reach"] + sc["fade"], d))
        h = h + np.minimum(floor - .10 * np.maximum(d, 0) - h, 0) * q
    return h


def on_scarp(x, z):
    """True on the face of a clean cliff, where nobody should find a way up or down."""
    r = np.zeros(np.shape(x), bool)
    dr = route_field(x, z)[0]
    for sc in SCARPS:
        p = np.array(sc["line"], float)
        d, _, side = dist_poly(x, z, p)
        d = np.where(side < 0, d, -d) + .9 * value(x, z, 9, 71) + .5 * value(x, z, 4, 72)
        end = np.minimum(np.hypot(x - p[0, 0], z - p[0, 1]), np.hypot(x - p[-1, 0], z - p[-1, 1]))
        r |= (d > -.6) & (d < 2.8) & (end > 5.5) & (dr > 5.5)
    return r


def notch(x, z):
    """1 where the valley opens north to the fjord."""
    return np.exp(-(np.maximum(np.abs(np.asarray(x, float) - 17) - 15, 0) / 12.0) ** 2) * sstep(-140, -170, z)


DUNE = 12.5
LIP = .80


def dune_phase(x, z):
    a = x * .87 + z * .49
    b = -x * .49 + z * .87
    return a / DUNE + .55 * value(b, a, 17.0, 111) + .16 * value(b, a, 6.0, 112), b


def to_lip(x, z, reach):
    """Moves points that lie close to the lip of a drift onto it, so the mesh has an edge where the drift has one."""
    f = dune_phase(x, z)[0]
    d = (LIP - (f - np.floor(f))) * DUNE
    k = np.abs(d) < reach
    return np.where(k, x + d * .87, x), np.where(k, z + d * .49, z)


def in_lee(x, z):
    """How much a point lies in the short shaded side of a drift, 0..1."""
    p = dune_phase(x, z)[0]
    f = p - np.floor(p)
    dr = route_field(x, z)[0]
    return ((f > LIP) & (dunes(x, z, dr) > .06)).astype(float)


def dunes(x, z, dr):
    """Wind drifts beside the ways people walk: a long soft back that rises with the wind, a cut lip, a short lee in the shade. The lee looks away from the sun."""
    p, b = dune_phase(x, z)
    f = p - np.floor(p)
    k = .5 + .5 * value(np.floor(p) * 5.3, b / 11.0, 1.0, 113)            # each drift has its own height and runs out at the ends
    s = np.where(f < LIP, (f / LIP) ** 1.5, np.maximum(1 - (f - LIP) / (1 - LIP), 0) ** 1.25)
    near = sstep(1.3, 4.0, dr) * (.35 + .65 * (1 - sstep(14, 26, dr)))
    # none on hillside paths, where they would make a steep way steeper
    r0 = route_field(x, z)[1]
    g = np.hypot(route_field(x + 2.5, z)[1] - r0, route_field(x, z + 2.5)[1] - r0) / 2.5
    near = near * (1 - sstep(.14, .30, g))
    return 1.05 * s * sstep(.22, .75, k) * near


def low_rim(x, z):
    """1 behind the relay, where the wall is only a step high and the river valley lies open."""
    return sstep(-116, -98, x) * (1 - sstep(-14, -2, x)) * sstep(-140, -165, z)


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    w = np.zeros(x.shape)
    h = np.zeros(x.shape)
    for cx, cz, ch in _CTRL:
        k = 1.0 / (((x - cx) ** 2 + (z - cz) ** 2) + 200.0) ** 2.0
        w += k
        h += k * ch
    for n in ROUTES:
        for cx, cz, ch in route(n, 14.0):
            k = 0.5 / (((x - cx) ** 2 + (z - cz) ** 2) + 200.0) ** 2.0
            w += k
            h += k * ch
    h = h / w
    dr, rh = route_field(x, z)
    lk = lake_sd(x, z)
    free = sstep(4.0, 15.0, dr)
    # rolling ground, long wind drifts, crisp on the lee side
    h = h + free * (2.6 * fbm(x, z, 46, 3, 21))
    u = value((x * .8 + z * .6) * .35, -x * .6 + z * .8, 13.0, 3)
    drift = 1.0 * np.where(u > 0, np.abs(u) ** .75, u * .45) + .30 * value(x, z, 6.5, 6)
    h = h + drift * (.12 + .88 * sstep(2.5, 11, dr)) * sstep(-2, 9, lk)
    h = h + dunes(x, z, dr) * sstep(5, 13, lk)
    # cliff bands: hills become stacked rock shelves away from the paths
    S = 9.5
    ph = h + 1.8 * value(x, z, 24, 61)
    fr = ph / S - np.floor(ph / S)
    ter = (np.floor(ph / S) + sstep(.30, .62, fr) * .93 + fr * .07) * S
    cl = np.zeros(x.shape)
    for cx, cz, r, k in ((-54, -138, 52, 1.0), (72, -146, 46, 1.0), (-128, -110, 48, .9), (162, -160, 40, .9), (-160, -10, 44, .8), (-150, 70, 36, .5), (130, -120, 34, .5)):
        cl = np.maximum(cl, k * (1 - sstep(.62, 1.0, np.hypot(x - cx, z - cz) / r)))
    cl = cl * sstep(8.0, 15.0, dr) * sstep(8, 13, h)   # no rock nose within a few steps of a path: a walker cuts corners
    h = h * (1 - cl) + (ter + (h - ph) * .3) * cl
    h = scarps(x, z, h, dr)
    # behind the relay the ground breaks off in one step to a low shelf, so that the river valley lies open
    lip = z + 164.5 + 1.6 * value(x, z, 11, 95)
    q = sstep(-92, -80, x) * (1 - sstep(-24, -12, x)) * (1 - sstep(-2.4, 0, lip)) * sstep(8, 14, dr)
    h = h + np.minimum(27.5 + .05 * (z + 165) + .8 * value(x, z, 14, 96) - h, 0) * q
    # sunk, trodden route
    q = np.exp(-(dr / 5.5) ** 4)
    h = h * (1 - q) + rh * q
    h = h - .16 * np.exp(-(dr / 1.2) ** 2) + .14 * np.exp(-((dr - 2.6) / .8) ** 2) * sstep(0, 3, lk)
    # ravine under the trestle
    d, v, _ = dist_poly(x, z, RAVINE)
    d = d + 1.6 * value(x, z, 17, 43) + .6 * value(x, z, 7, 45)
    # routes other than the bridge never cross the ravine
    b = BRIDGE_N - BRIDGE_S
    k = 1 - sstep(9.5, 23.0, d)
    near_lake = sstep(-58, -84, x)
    k = k * near_lake + (1 - near_lake) * (1 - sstep(4, 22, d))
    step = .30 * sstep(.35, .5, k) + .70 * k
    h = h * (1 - step) + np.minimum(h, v + .5 * value(x, z, 8, 9)) * step
    # flat pads
    for (px, pz, ph_, rx, rz, soft) in PADS:
        dx, dz = np.maximum(np.abs(x - px) - rx, 0), np.maximum(np.abs(z - pz) - rz, 0)
        q = 1 - sstep(0.0, soft, np.hypot(dx, dz))
        h = h * (1 - q) + ph_ * q
    for px, pz, ph_, r, soft in ROUND_PADS:
        q = 1 - sstep(0.0, soft, np.hypot(x - px, z - pz) - r + .8 * value(x, z, 5, 74) - .4)
        h = h * (1 - q) + ph_ * q
    for e, dirn in ((BRIDGE_S, -1), (BRIDGE_N, 1)):
        t = b / np.linalg.norm(b)
        al = ((x - e[0]) * t[0] + (z - e[1]) * t[1]) * dirn
        ac = np.abs((x - e[0]) * t[1] - (z - e[1]) * t[0])
        q = sstep(-3.2, -1.2, al) * (1 - sstep(5, 12, al)) * (1 - sstep(4.0, 8.0, ac))
        h = h * (1 - q) + (BRIDGE_Y - .02) * q
    # lake basin
    h = np.maximum(h, .30)
    k = sstep(-2.2, 9.0, lk)
    h = -1.0 * (1 - k) + h * k
    # the snow ends in a soft rolled lip over the ice, thicker here, thinner there
    roll = (.34 + .16 * value(x, z, 15, 97)) * sstep(-1.4, 1.3, lk) * (1 - .8 * sstep(3, 9, lk)) - .55 * sstep(.2, -1.6, lk)
    h = np.where(lk < 12, np.maximum(h, roll), h)
    # a trodden bank in front of the cabin steps, above the shore
    dx, dz = np.maximum(np.abs(x - 88.9) - 1.6, 0), np.maximum(np.abs(z + 11.5) - 3.0, 0)
    q = 1 - sstep(0.0, 6.0, np.hypot(dx, dz))
    h = h * (1 - q) + np.maximum(h, 1.55) * q
    # boundary
    e = edge(x, z)
    # the wind has banked snow against the foot of the walls
    bank = np.exp(-(np.maximum(-e, 0) / 5.0) ** 1.7) * (1.5 + .9 * value(x, z, 21, 98)) * sstep(6, 13, dr) * sstep(6, 14, lk) * (1 - notch(x, z))
    h = h + bank
    o = outer_height(x, z)
    nt = notch(x, z)
    wall_top = np.maximum(o * .8, h + np.maximum(18, 25 + 15 * value(x, z, 64, 88) + 7 * value(x, z, 23, 89)))
    wall_top = wall_top * (1 - nt) + (h + 6.2) * nt
    lr = low_rim(x, z) * (1 - nt)
    wall_top = wall_top * (1 - lr) + (h + 7.0 + 1.6 * value(x, z, 19, 90)) * lr
    # narrow enough that both cliff bands stay steeper than the 46 degrees a player can walk
    wid = (10.5 + 2.5 * value(x, z, 27, 15)) * (1 - nt) + 1.9 * nt
    wid = wid * (1 - lr) + 2.6 * lr
    # gullies cut back into the wall between buttresses; the foot never comes further in
    gully = 6.5 * sstep(.12, .62, value(x, z, 17, 94)) * (1 - nt) * (1 - lr)
    t = np.clip((e + 2.2 * value(x, z, 12, 47) * sstep(0, 3, e) - gully * sstep(0, 2, e)) / wid, 0, 1)
    low = np.clip(.52 + .40 * value(x, z, 49, 46), .15, .9)
    bench = .88 * low
    prof = low * sstep(0, bench, t) + (1 - low) * sstep(bench + .12, 1.0, t)
    hw = h + (wall_top - h) * prof
    past = sstep(wid + 7, wid + 28, e)
    hw = hw * (1 - past) + o * past
    # canyon mouth at the pass stays open
    c = np.array([(150, -153, 30), (162, -158, 30), (196, -176, 31), (238, -186, 33)], float)
    d, v, _ = dist_poly(x, z, c)
    gate = 9.5 * np.exp(-((x - 168) ** 2 + (z + 161) ** 2) / 17.0 ** 2)
    k = (1 - sstep(5.5 + gate, 13 + gate, d)) * sstep(146, 156, x)
    r = np.where(e > 0, hw, h)
    # an avalanche has closed the road beyond the gate
    s = ((x - 168) * 34 - (z + 161) * 18) / 38.47
    plug = 6.5 * sstep(17.0, 21.0, s + .8 * value(x, z, 5, 51)) * (1 + .25 * value(x, z, 9, 52))
    return r * (1 - k) + (v + plug - .1 * np.exp(-(d / 1.5) ** 2)) * k


def level(x, z, grow=0.0):
    """True on ground that something is built on."""
    r = np.zeros(np.shape(x), bool)
    for px, pz, _, rx, rz, _s in PADS:
        r |= (np.abs(x - px) < rx + .6 + grow) & (np.abs(z - pz) < rz + .6 + grow)
    for px, pz, _, rad, _s in ROUND_PADS:
        r |= np.hypot(x - px, z - pz) < rad + grow
    return r


# level building ground: x, z, h, half x, half z, soft edge
PADS = [
    (0, 128, 14.0, 8, 7, 8), (-10, 118, 14.0, 4, 5, 4), (4, 143, 14.0, 10, 6, 5), (95, -10, 1.8, 6.5, 5.5, 5), (131, 80, 2.5, 7, 7, 7),
    (142, 70, 2.7, 4.5, 4.5, 4), (145, 92, 3.2, 4.5, 4.5, 4), (124, 98, 3.0, 5.5, 4.5, 4), (-54, -141, 38.0, 11, 8, 7),
    (-72, -150, 39.5, 4, 4, 5), (72, -146.6, 44.0, 8.8, 8.6, 4.5), (162, -158, 30.0, 6, 6, 6)]
ROUND_PADS = [(SITES["eyrie"][0], SITES["eyrie"][1], 49.5, 8.6, 3.6), (-116.5, -110.6, 28.0, 16.0, 6.0)]
