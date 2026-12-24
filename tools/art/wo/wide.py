"""The wide land: everything between the old valley (world.py, 200 m from the middle, untouched) and the mountains at 400 m.

world.height() is the old valley with its wall right round it. Here the wall is opened where `opened()` says so, the ground goes on outward, and a new wall
of mountains stands at `rim()` = 0. height() is the whole of it and is exactly world.height() wherever world.edge() <= 0, so nothing that stood there moves.
x east, z south, metres."""
import math
import numpy as np
from . import world as W
from .noise import fbm, value, sstep

BOUND = 400.0
EXTENT = 424.0          # the mesh runs a little past the boundary, up the mountains
SEAM = W.EXTENT         # the old mesh ends here, the new one begins

# Seven places, each to be seen from a long way off. x, z, ground height.
PLACES = {
    "wreck": (6, -286, 0.0), "canyon": (318, -290, 32.0), "plateau": (318, 26, 47.0), "farm": (300, 262, 24.0),
    "oldwood": (-22, 300, 20.0), "stones": (-292, 238, 59.0), "steeple": (-302, -26, 11.0)}

# Trodden lines out of the old valley to each of them, and one long way round. The first point takes its height from the old ground.
ROUTES = {
    "hamlet_farm": [(168, 108, None), (198, 136, 10), (230, 168, 13), (260, 204, 17), (284, 238, 21.5), (300, 262, 24)],
    "hamlet_plateau": [(176, 44, None), (204, 38, 9), (228, 32, 14), (252, 26, 24), (272, 24, 34), (292, 24, 43.5), (312, 26, 47)],
    "lodge_oldwood": [(-2, 178, None), (-4, 198, 27), (-12, 222, 26), (-12, 250, 23), (-18, 278, 20.5), (-22, 300, 20)],
    "woods_stones": [(-174, 98, None), (-198, 114, 19), (-222, 142, 24), (-244, 174, 33), (-262, 202, 44), (-277, 224, 54), (-292, 238, 59)],
    "woods_steeple": [(-176, 46, None), (-204, 36, 19), (-230, 22, 16), (-252, 8, 13.4), (-266, -4, 11.8)],
    "notch_wreck": [(16, -180, None), (15, -188, 9.6), (13.5, -199, 6.2), (12, -211, 2.2), (11, -221, .2)],
    "east_canyon": [(176, -28, None), (206, -50, 14), (230, -80, 18), (248, -112, 20.5), (260, -146, 23), (274, -182, 25), (288, -216, 27.5), (303, -250, 30), (314, -276, 31.6)],
    "farm_oldwood": [(300, 262, 24), (262, 292, 22), (214, 306, 20), (160, 300, 21), (104, 296, 22), (46, 304, 21), (-22, 300, 20)],
    "stones_oldwood": [(-292, 238, 59), (-262, 268, 52), (-222, 296, 42), (-176, 310, 32), (-126, 312, 25), (-72, 306, 21), (-22, 300, 20)],
}

# Broad ground, (x, z, h). Between these a smooth sheet is drawn.
_CTRL = np.array([
    # east: a meadow that rises to the plateau
    (214, 66, 9), (212, 100, 10), (222, 0, 12), (240, 74, 11), (246, 118, 13), (216, -24, 13), (262, -20, 16), (300, 118, 17), (344, 128, 24), (300, -66, 24), (352, -60, 34), (366, 90, 30),
    # south-east: terrace of the farm and the slopes round it
    (206, 176, 12), (236, 226, 15), (200, 228, 15), (270, 170, 16), (330, 190, 26), (352, 262, 36), (326, 310, 34), (270, 330, 27), (212, 350, 26), (220, 266, 17),
    # south: a bowl you look down into from the rise behind the lodge
    (-60, 206, 27), (44, 204, 27), (96, 214, 22), (150, 226, 17), (-110, 212, 27), (60, 252, 25), (120, 254, 20), (-70, 250, 25), (40, 340, 24), (110, 346, 26), (-30, 352, 25), (-96, 350, 29), (170, 346, 25),
    (-130, 256, 27), (-60, 330, 22),
    # south-west: the ridge with the stones, and the valley before it
    (-206, 176, 27), (-214, 216, 32), (-176, 236, 28), (-170, 274, 30), (-330, 190, 56), (-352, 236, 62), (-320, 290, 60), (-262, 318, 52), (-206, 346, 44), (-300, 160, 44), (-336, 132, 40),
    # west: the long lake and its shores
    (-210, 76, 20), (-250, 92, 22), (-286, 110, 24), (-222, -30, 27), (-226, -70, 34), (-242, -110, 30), (-346, -20, 17), (-356, 60, 24), (-350, -90, 20), (-300, 84, 17),
    # north-west: empty snow, one long slope down to the ice
    (-300, -152, 16), (-304, -186, 27), (-306, -226, 43), (-304, -266, 59), (-300, -306, 75), (-352, -210, 48), (-352, -290, 80), (-252, -180, 40), (-250, -236, 56), (-246, -300, 74), (-350, -140, 26),
    (-204, -250, 52), (-196, -310, 60), (-190, -360, 66), (-140, -262, 42), (-130, -330, 46), (-150, -210, 40), (-84, -226, 30), (-76, -290, 32), (-80, -350, 34), (-210, -200, 48), (-104, -200, 30),
    # north-east: high ground, cut by the canyon
    (90, -226, 46), (110, -280, 48), (100, -330, 44), (160, -240, 56), (170, -310, 58), (180, -360, 62), (216, -230, 60), (232, -290, 66), (230, -350, 68), (216, -180, 50), (300, -340, 72), (352, -330, 72),
    (340, -240, 66), (352, -180, 60), (310, -160, 48), (330, -110, 40), (280, -100, 28), (212, -120, 34)], float)

STEEPLE_Y = 11.0          # the long lake lies this high; its ice is a sheet of its own (ice_wide.glb)
CANYON = np.array([(252, -120, 20.5), (260, -146, 23), (274, -182, 25), (288, -216, 27.5), (303, -250, 30), (318, -290, 32)], float)
CIRQUE = (319.0, -291.0, 25.0)          # where it ends: a round hall under the frozen fall
FALL = [(CIRQUE[0] + 27.4 * math.cos(math.radians(a)), CIRQUE[1] + 27.4 * math.sin(math.radians(a)), 32) for a in range(-28, -160, -12)]          # the headwall, travelled so that the ground drops on the left
GLACIER = np.array([(58, -340, 0), (110, -356, 0), (190, -392, 0), (240, -424, 0)], float)
CAVE = (60.0, -338.0, 1.30)          # its mouth in the snout: x, z, yaw of the way out
MESA = (316.0, 28.0)


def route(name, step=1.0):
    k = ("wide", name, step)
    if k not in W._ALL:
        p = [(x, z, float(W.height(x, z)) if h is None else h) for x, z, h in ROUTES[name]]
        W._ALL[k] = W.spline(p, step)
    return W._ALL[k]


def route_field(x, z):
    """Distance to the nearest of the new routes and its ground height there."""
    x = np.asarray(x, float)
    w, h, dmin = np.zeros(x.shape), np.zeros(x.shape), np.full(x.shape, 1e9)
    for n in ROUTES:
        d, v, _ = W.dist_poly(x, z, route(n, 4.0))
        k = 1.0 / (d * d + .6) ** 2
        w += k
        h += k * v
        dmin = np.minimum(dmin, d)
    return dmin, h / w


def rim(x, z):
    """> 0 beyond the foot of the mountains that close the wide land."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    a = np.arctan2(z, x)
    q = (np.abs(x) ** 7 + np.abs(z) ** 7) ** (1 / 7)
    return q - (381 + 5.5 * np.sin(3 * a + 2.2) + 4.0 * np.sin(8 * a + 1.1) + 3.0 * np.sin(21 * a + .4) + 1.6 * np.sin(47 * a))


# Where the old wall stays, as rock that stands free in the wide land: degrees round the middle, east 0, south 90. In between it is gone.
KEPT = ((-76.0, -23.0), (-175.0, -117.0), (127.0, 141.5), (44.5, 58.0))


def opened(x, z):
    """0 where the old wall still stands, 1 where the valley runs on."""
    a = np.degrees(np.arctan2(np.asarray(z, float), np.asarray(x, float)))
    k = np.ones(a.shape)
    for lo, hi in KEPT:
        k = np.minimum(k, 1 - sstep(-7, 0, a - lo) * (1 - sstep(0, 7, a - hi)))
    return k


_sheet = {}


def _broad(x, z):
    """A thin plate through the control points, the routes and the ground just inside the old wall."""
    if not _sheet:
        p = [tuple(q) for q in _CTRL]
        for n in ROUTES:
            p += [tuple(q) for q in route(n, 22.0)]
        for i in range(72):          # hold it to the old ground all round
            a = i * 2 * math.pi / 72
            c, s = math.cos(a), math.sin(a)
            r = np.linspace(150, 260, 111)
            e = W.edge(c * r, s * r)
            r = r[int(np.argmin(np.abs(e + 6)))]
            if not -96 < math.degrees(a if a < math.pi else a - 2 * math.pi) < -72:
                p.append((c * r, s * r, float(W.height(c * r, s * r))))
        p = np.array(p, float)
        keep = [i for i in range(len(p)) if i == 0 or np.min(np.hypot(p[:i, 0] - p[i, 0], p[:i, 1] - p[i, 1])) > 6]
        p = p[keep]
        s = 100.0
        r2 = ((p[:, None, 0] - p[None, :, 0]) ** 2 + (p[:, None, 1] - p[None, :, 1]) ** 2) / s ** 2
        K = .5 * r2 * np.log(r2 + 1e-12) + .012 * np.eye(len(p))
        T = np.stack([np.ones(len(p)), p[:, 0] / s, p[:, 1] / s], 1)
        A = np.block([[K, T], [T.T, np.zeros((3, 3))]])
        _sheet["p"], _sheet["w"] = p, np.linalg.solve(A, np.concatenate([p[:, 2], np.zeros(3)]))
    p, w, s = _sheet["p"], _sheet["w"], 100.0
    x, z = np.asarray(x, float), np.asarray(z, float)
    h = w[-3] + w[-2] * x / s + w[-1] * z / s
    for (px, pz, _), k in zip(p, w):
        r2 = ((x - px) ** 2 + (z - pz) ** 2) / s ** 2
        h = h + k * .5 * r2 * np.log(r2 + 1e-12)
    return h


def steeple_sd(x, z):
    """Metres to the shore of the long lake in the west, negative on its ice."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    p = np.array([(-292, 62), (-300, 20), (-306, -30), (-304, -78), (-296, -122)], float)
    d, _, _ = W.dist_poly(x, z, p)
    a = np.arctan2(z + 28, x + 302)
    return d - (31 + 5 * np.sin(z / 27.0) + 2.4 * np.sin(5 * a + 1) + 1.2 * np.sin(13 * a))


def fjord_sd(x, z):
    """Metres to the shore of the frozen fjord, negative on its ice."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    d, w, _ = W.dist_poly(x, z, W.FJORD)
    w = w * (1 + .22 * value(x, z, 120, 8) + .10 * value(x, z, 45, 9))
    return d - w


def glacier(x, z):
    """(how much of the ground is glacier 0..1, height of its surface). It comes down between the hills and breaks off over the fjord."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    d, _, side = W.dist_poly(x, z, GLACIER)
    a = (GLACIER[1] - GLACIER[0])[:2]
    a = a / np.linalg.norm(a)
    s = (x - GLACIER[0, 0]) * a[0] + (z - GLACIER[0, 1]) * a[1]          # metres up from the snout
    wide = 27 + .10 * np.maximum(s, 0)
    front = s + 2.2 * np.sin(z / 7.5) + 1.5 * value(x, z, 9, 611)
    k = (1 - sstep(wide - 4, wide + 7, d + 2 * value(x, z, 14, 612))) * sstep(-1.0, 1.6, front)
    crack = np.abs(((s + 3 * value(x, z, 22, 613)) / 13.0) % 1.0 - .5)
    top = 20 + .13 * np.maximum(s, 0) + 1.2 * value(x, z, 18, 614) - 1.6 * sstep(.09, .02, crack) * sstep(8, 16, s)
    # the cave: a bay cut into the snout, floored with ice; falls_far.py builds its roof
    cx, cz, yaw = CAVE
    u, v = math.sin(yaw + math.pi), math.cos(yaw + math.pi)          # into the ice
    al, ac = (x - cx) * u + (z - cz) * v, np.abs((x - cx) * v - (z - cz) * u)
    bay = (1 - sstep(5.6, 7.4, ac + .8 * value(x, z, 5, 615) + .10 * np.maximum(al - 8, 0))) * (1 - sstep(20, 23, al)) * sstep(-9, -6, al)
    return k, top, bay


def lakes(x, z):
    """The nearest ice of the wide land: signed metres to its shore, and its level."""
    a, b = steeple_sd(x, z), fjord_sd(x, z)
    return np.minimum(a, b), np.where(a < b, STEEPLE_Y, 0.0)


# level ground: x, z, h, radius, soft edge
PADS = [(300, 262, 24.0, 18, 9), (318, 27, 47.0, 24, 9), (-292, 238, 59.0, 13, 9), (-22, 300, 20.0, 12, 8), (-22, 315, 20.0, 9, 8), (-268, -168, 20.6, 6, 9), (262, -142, 22.8, 6, 7), (-240, 84, 19.6, 6, 9), (-268, 164, 38.3, 6, 9)]
# Lost people wake here: x, z, height, and what they see first. The ground is made level for them.
STARTS = [
    (222, 216, 13.4, "farm"), (224, 92, 10.6, "hamlet"), (284, -58, 22.4, "lake"), (268, -178, 24.6, "canyon"), (-58, -236, 13.6, "wreck"),
    (-262, 96, 21.0, "steeple"), (-196, 214, 27.9, "oldwood"), (92, 268, 21.8, "oldwood"), (-300, -168, 21.0, "steeple"), (-84, 276, 22.3, "steeple")]


def _open_ground(x, z):
    """The wide land without its mountains."""
    dr, rh = route_field(x, z)
    free = sstep(4.0, 16.0, dr)
    h = _broad(x, z)
    h = h + free * (2.4 * fbm(x, z, 58, 3, 521) + 1.5 * value(x, z, 27, 522))
    # long drifts laid by the wind, sharper on the lee side
    u = value((x * .8 + z * .6) * .35, -x * .6 + z * .8, 19.0, 523)
    h = h + (.12 + .88 * free) * (1.15 * np.where(u > 0, np.abs(u) ** .75, u * .45))
    # the plateau: a long ramp to the west, sheer to every other side
    ex, ez = (x - MESA[0]) / 54.0, (z - MESA[1]) / 66.0
    r = np.hypot(ex, ez)
    a = np.arctan2(z - MESA[1], x - MESA[0])
    west = sstep(.45, .9, -np.cos(a))
    d = (r - 1) * 58 + 4.5 * np.sin(5 * a + .6) * (1 - west) + 2.6 * value(x, z, 13, 531) * (1 - west) + 13 * west
    wide = 9.0 + 71.0 * west
    top = 47 + .9 * value(x, z, 30, 532) * free
    k = 1 - sstep(0, 1, d / wide)
    k = np.where(west > .5, np.clip(1 - d / wide, 0, 1) * west + k * (1 - west), k)
    h = h + np.maximum(top - h, 0) * k
    # stacked shelves where the ground is high and nobody walks: canyon rims, the west shore, the backs of the hills
    S = 11.0
    ph = h + 2.4 * value(x, z, 31, 541)
    fr = ph / S - np.floor(ph / S)
    ter = (np.floor(ph / S) + sstep(.34, .60, fr) * .93 + fr * .07) * S
    cl = np.zeros(np.shape(x))
    for cx, cz, rr, kk in ((300, -220, 118, 1.0), (170, -290, 96, .9), (-160, -250, 84, .8), (-370, 0, 60, .9), (-330, 300, 60, .8), (340, 330, 60, .8), (-96, -300, 60, .8)):
        cl = np.maximum(cl, kk * (1 - sstep(.66, 1.0, np.hypot(x - cx, z - cz) / rr)))
    cl = cl * sstep(9, 18, dr)
    h = h * (1 - cl) + (ter + (h - ph) * .3) * cl
    # the canyon, and the hall it ends in
    d, floor, _ = W.dist_poly(x, z, CANYON)
    d = d + 2.2 * value(x, z, 15, 551) + 1.0 * value(x, z, 6, 552)
    along = sstep(-108, -176, z)
    half, soft = 13.5 - 2.0 * along, 26 - 17 * along
    k = 1 - sstep(half, half + soft, d)
    d2 = np.hypot(x - CIRQUE[0], z - CIRQUE[1]) + 1.6 * value(x, z, 12, 553)
    k2 = 1 - sstep(CIRQUE[2], CIRQUE[2] + 6.5, d2)
    floor = floor + .5 * value(x, z, 9, 554)
    h = h - np.maximum(h - floor, 0) * np.maximum(k, k2)
    # trodden way
    q = np.exp(-(dr / 6.0) ** 4)
    h = h * (1 - q) + rh * q
    h = h - .14 * np.exp(-(dr / 1.2) ** 2)
    # the fjord, and the ice that comes down to it
    f = fjord_sd(x, z)
    s = sstep(0, 1, f / 40.0)
    h = np.maximum(h, 4) * s - 1.0 * (1 - s)
    h = np.where((f > 0) & (f < 7), np.maximum(h, .10 + .10 * f), h)
    g, top, bay = glacier(x, z)
    h = h + np.maximum(top - h, 0) * g
    h = h * (1 - bay) + np.minimum(h, -.6) * bay
    # the long lake
    f = steeple_sd(x, z)
    k = sstep(-2.0, 15.0, f)
    low = STEEPLE_Y - 1.0
    h = low * (1 - k) + np.where(f < 16, np.maximum(h, STEEPLE_Y + .30 + .05 * np.clip(f, 0, 12)), h) * k
    for px, pz, ph_, r_, soft in PADS + [(sx, sz, sh, 4.5, 11.0) for sx, sz, sh, _ in STARTS]:
        q = 1 - sstep(0.0, soft, np.hypot(x - px, z - pz) - r_)
        h = h * (1 - q) + ph_ * q
    return h


def pressure(x, z):
    """1 on the fjord's ice at the rim, where broken floes are piled up instead of mountains: low, so that the river valley stays in sight."""
    return sstep(26, 2, fjord_sd(x, z)) * (np.asarray(z) < -300) * (1 - glacier(x, z)[0])


def land(x, z):
    """The wide land with the mountains round it, and past them the country that is only looked at."""
    h = _open_ground(x, z)
    e = rim(x, z)
    dr = route_field(x, z)[0]
    bank = np.exp(-(np.maximum(-e, 0) / 8.0) ** 1.7) * (2.2 + 1.2 * value(x, z, 25, 561)) * sstep(8, 16, dr) * sstep(4, 16, lakes(x, z)[0])
    h = h + bank
    o = W.outer_height(x, z)
    ice = pressure(x, z)
    top = np.maximum(o * .85, h + 40 + 14 * value(x, z, 90, 562) + 9 * value(x, z, 31, 563))
    top = np.minimum(top, 122 + 5 * value(x, z, 40, 564))
    top = top * (1 - ice) + (h + 11.5 + 1.5 * value(x, z, 17, 565)) * ice
    wide = (17 + 4 * value(x, z, 33, 566)) * (1 - ice) + 2.6 * ice
    gully = 8 * sstep(.12, .62, value(x, z, 24, 567)) * (1 - ice)
    t = np.clip((e + 2.6 * value(x, z, 15, 568) * sstep(0, 3, e) - gully * sstep(0, 2, e)) / wide, 0, 1)
    low = np.clip(.52 + .36 * value(x, z, 60, 569), .18, .88)
    prof = low * sstep(0, .88 * low, t) + (1 - low) * sstep(.88 * low + .12, 1.0, t)
    up = h + (top - h) * prof
    past = sstep(wide + 8, wide + 46, e)
    return np.where(e > 0, up * (1 - past) + o * past, h)


def height(x, z):
    """The whole ground. Exactly world.height() inside the old wall."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    e = W.edge(x, z)
    old = W.height(x, z)
    if not np.any(e > 0):
        return old
    new = land(x, z)
    k = opened(x, z)
    # where the wall is gone the old ground eases into the new over forty metres, and over half of that down to the fjord
    b = _inner(x, z)
    t = sstep(0, 44 - 18 * np.exp(-((x - 14) / 60) ** 2) * (z < 0), e)
    run = b * (1 - t) + new * t
    dr, rh = route_field(x, z)          # the ways out are trodden through that slope too
    q = np.exp(-(dr / 6.5) ** 4) * sstep(0, 7, e)
    run = run * (1 - q) + rh * q
    # where it stays, its back falls to the new ground instead of the old outer country
    wid = 10.5 + 2.5 * value(x, z, 27, 15)
    past = sstep(wid + 7, wid + 26, e)
    stay = old * (1 - past) + new * past
    return np.where(e > 0, stay * (1 - k) + run * k, old)


def _inner(x, z):
    """The old valley's ground carried on past its wall."""
    keep = W.edge
    try:
        W.edge = lambda a, b: np.minimum(keep(a, b), 0.0)
        return W.height(x, z)
    finally:
        W.edge = keep


def level(x, z, grow=0.0):
    r = np.zeros(np.shape(x), bool)
    for px, pz, _, rad, _s in PADS + [(sx, sz, 0, 4.5, 0) for sx, sz, _, _ in STARTS]:
        r |= np.hypot(np.asarray(x) - px, np.asarray(z) - pz) < rad + grow
    return r
