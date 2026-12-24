"""What stands about in the wide land: groves, stones, camps, the far farm. Written by hand as groves with a middle and a size, never sprinkled evenly: between them
the snow stays empty. Pure function of wo/wide.py; layout.py puts everything on the finished ground."""
import math
import numpy as np
import far_places as FP
from kit import COLLIDERS
from wo import wide as D, world as W

PI = math.pi
# (x, z, radius, trees, share of birch)
GROVES = [(-74, 264, 36, 52, 0), (38, 258, 32, 42, 0), (-26, 346, 52, 58, 0), (-22, 316, 30, 26, 1), (152, 248, 38, 46, .1), (222, 300, 42, 42, 0), (268, 334, 36, 30, 0), (338, 214, 32, 28, 0), (300, 244, 30, 12, 1),
          (240, 128, 34, 28, .2), (238, -18, 24, 20, 0), (352, -42, 28, 20, 0), (350, 104, 30, 20, 0),
          (236, -196, 38, 28, 0), (352, -230, 32, 24, 0), (262, -300, 38, 28, 0), (182, -292, 38, 24, 0),
          (-228, 62, 22, 16, .3), (-262, 134, 30, 26, 0), (-344, 112, 28, 20, 0), (-234, -62, 28, 24, 0), (-348, -76, 24, 16, 0), (-256, -150, 28, 14, 0),
          (-222, 252, 34, 32, 0), (-152, 250, 38, 38, .15), (-306, 302, 38, 20, 0), (-182, 342, 38, 26, 0), (-214, -306, 28, 9, 0), (-82, -254, 20, 12, 0), (-98, -332, 28, 13, 0)]
# single trees in the empty country: something for the eye to measure by
LONE = [(-306, -240, 1.3), (-196, -214, 1.1), (-256, -262, 1.0), (270, 96, 1.2), (206, 236, 1.2), (120, 330, 1.1), (-250, 296, 1.0), (292, -120, 1.1), (-190, -330, 1.2), (330, 160, 1.0)]
# camps where somebody was before you: x, z, yaw
CAMPS = [(-268, -168, 2.2), (262, -142, .6), (-240, 84, -1.0), (-268, 164, 2.54)]          # the last one is Tor's: he keeps the night watch there, with the railway bridge in sight
FARM = D.PLACES["farm"]


def spot(at, off, yaw=0.0):
    c, s = math.cos(at[2]), math.sin(at[2])
    return at[0] + c * off[0] + s * off[1], at[1] - s * off[0] + c * off[1], at[2] + yaw


def statics():
    """(model, x, z, yaw, height or None, scale)."""
    out = [("far_fall", None, None, 0, None, 1.0), ("glacier_front", None, None, 0, None, 1.0)]
    out += [(m, x, z, yaw, y, 1.0) for m, (x, z, yaw, y) in FP.WHERE.items()]
    f = (FARM[0], FARM[1], 0.0)
    for m, dx, dz in (("hamlet_house_a", 10.5, 7.5), ("hamlet_house_b", -11.5, 6.5), ("hamlet_house_b", 5.0, -13.0)):
        out.append((m, f[0] + dx, f[1] + dz, math.atan2(-dx, -dz), None, 1.0))
    return out


def props():
    """model: [(x, z, yaw, scale)]"""
    p = {k: [] for k in ("tent", "firepit", "crate", "barrel", "woodpile", "fence", "lantern", "banner", "scarf_branch")}
    for c in CAMPS:
        for m, off, yaw, s in (("tent", (-.6, -3.0), .25, 1), ("firepit", (.9, .6), 0, 1), ("crate", (2.6, -1.8), .5, 1), ("lantern", (1.9, 2.2), 2.0, 1), ("woodpile", (-3.4, .4), 1.2, .7), ("banner", (-3.6, -2.6), .3, 1)):
            p[m].append((*spot(c, off, yaw), s))
    x, z, _ = FARM
    p["firepit"].append((x + 1.5, z - .5, 0, 1))
    p["woodpile"] += [(x + 14.5, z + 2.0, 1.9, 1), (x - 8.0, z - 6.5, .4, 1)]
    p["lantern"] += [(x + 4.2, z + 5.0, .4, 1), (x - 6.5, z + 2.2, 2.6, 1)]
    p["barrel"] += [(x + 1.6, z - 9.4, 0, 1), (x + 2.6, z - 9.0, 1, 1)]
    p["crate"] += [(x - 7.4, z + 9.6, .3, 1), (x - 6.3, z + 10.2, .9, .8)]
    for i in range(7):          # two sides of a field that is only snow now
        p["fence"] += [(x - 15.0 + i * 2.25, z - 17.0 + .25 * math.sin(i * 2), .08 * math.sin(i * 1.7), 1)]
        if i != 3:
            p["fence"] += [(x - 17.0 + .2 * math.sin(i), z - 15.6 + i * 2.25, PI / 2 + .07 * math.sin(i * 2.3), 1)]
    p["scarf_branch"] += [(-12.5, -226, .5, 1), (-262, 70, 1.3, 1)]
    p["banner"] += [(255, 48, .4, 1), (270, 6, 2.0, 1), (6, 214, 1.0, 1), (-206, 132, 2.2, 1)]
    return p


def _free(x, z, pad):
    ok = (D.route_field(x, z)[0] > 4.5 + pad) & (D.lakes(x, z)[0] > 3 + pad) & (D.rim(x, z) < -7) & (W.edge(x, z) > 8) & ~D.level(x, z, pad + 1.5) & (D.glacier(x, z)[0] < .01) & (D.glacier(x, z)[2] < .01)
    old = D.W.edge(x, z) < 30          # where the old wall stands nothing grows on its flank
    ok &= ~(old & (D.opened(x, z) < .9))
    for m, a, b, *_ in statics():
        if a is not None:
            ok &= np.hypot(x - a, z - b) > pad + {"bones": 17, "wreck": 20, "old_tree": 9, "giants": 13}.get(m, 8)
    for v in props().values():
        for a, b, *_ in v:
            ok &= np.hypot(x - a, z - b) > pad + 2.4
    e = 1.5
    ok &= np.hypot(D.height(x + e, z) - D.height(x - e, z), D.height(x, z + e) - D.height(x, z - e)) / (2 * e) < .80
    return ok


def meadows(out, kept):
    """The open snowfields: dry grass in drifts of a dozen or two, with a dwarf birch or some berries among it, thick in the middle and thin at the hem.
    Its own dice, so that nothing that already stands somewhere moves. None of it is solid, and grass is drawn only close by."""
    r = np.random.RandomState(4471)
    hearts = []
    for x, z in r.uniform(-372, 372, (9000, 2)):
        if len(hearts) >= 380:
            break
        if max(abs(x), abs(z)) > 205 and all(math.hypot(x - a, z - b) > 15 for a, b in hearts) and bool(_free(np.array([x]), np.array([z]), -2.5)[0]):
            hearts.append((x, z))
    trees = [(a, b) for a, b, g in kept if g >= 1.0]
    for cx, cz in hearts:
        n, wide, lie = int(r.randint(8, 20)), r.uniform(4, 11), r.uniform(0, PI)          # longer one way, as the wind has sown it
        a, d = r.uniform(0, 2 * PI, n * 2), wide * r.uniform(0, 1, n * 2) ** .7
        u, w = d * np.cos(a), d * np.sin(a) * .5
        x, z = cx + u * math.cos(lie) - w * math.sin(lie), cz + u * math.sin(lie) + w * math.cos(lie)
        what, size, turn = r.uniform(0, 1, n * 2), r.uniform(.75, 1.35, n * 2), r.uniform(0, 2 * PI, n * 2)
        ok, k = _free(x, z, -2.8), 0
        for i in np.where(ok)[0]:
            if k >= n:
                break
            if any(math.hypot(x[i] - q[0], z[i] - q[1]) < 1.0 for q in trees):
                continue
            out["grass_tuft" if what[i] < .74 else "shrub_a" if what[i] < .89 else "berry_a"].append((float(x[i]), float(z[i]), float(turn[i]), float(size[i])))
            k += 1


def scatter():
    """model: [(x, z, yaw, scale)] of all that grows or lies."""
    if "wide_scatter" in W._ALL:
        return W._ALL["wide_scatter"]
    r = np.random.RandomState(8123)
    out = {k: [] for k in ("spruce_a", "spruce_b", "spruce_c", "birch_a", "birch_b", "birch_c", "pine_a", "rock_a", "rock_b", "rock_c", "snowbank_a", "snowbank_b", "grass_tuft", "shrub_a", "berry_a")}
    kept = []

    def far_from(x, z, gap):
        return all((x - a) ** 2 + (z - b) ** 2 > (gap + g) ** 2 for a, b, g in kept)

    def put(x, z, pad, gap, k, s, free=None):
        if (free if free is not None else bool(_free(np.array([x]), np.array([z]), pad)[0])) and far_from(x, z, gap):
            kept.append((x, z, gap))
            out[k].append((x, z, float(r.uniform(0, 2 * PI)), s))
            return True
        return False
    for gx, gz, rad, n, gold in GROVES:
        m = n * 9
        a, d = r.uniform(0, 2 * PI, m), rad * r.uniform(0, 1, m) ** .62          # thicker toward the middle, thin at the hem
        x, z, u, s = gx + d * np.cos(a) * 1.15, gz + d * np.sin(a) * .88, r.uniform(0, 1, m), r.uniform(.80, 1.42, m)
        ok, k = _free(x, z, 1.2), 0
        for i in range(m):
            if k >= n:
                break
            if u[i] < gold:
                name = "birch_abc"[:6] + "abc"[int(u[i] * 977) % 3]
            else:
                q = (u[i] - gold) / max(1 - gold, .001)
                name = "spruce_b" if q < .46 else "spruce_a" if q < .80 else "spruce_c"
            k += put(x[i], z[i], 1.2, 1.35, name, float(s[i] * (1.12 if d[i] < rad * .4 else .92)), bool(ok[i]))
    for x, z, s in LONE:
        put(x, z, 1.0, 1.5, "pine_a" if int(x) % 2 else "spruce_a", s)
    # stones: what has come down from the walls lies at their feet, big ones first; a few erratics stand alone far out
    n = 5200
    x, z = r.uniform(-388, 388, (2, n))
    e, u, s = D.rim(x, z), r.uniform(0, 1, n), r.uniform(0, 1, n)
    old = (D.opened(x, z) < .1) & (W.edge(x, z) > 24) & (W.edge(x, z) < 44)
    foot = (e < -7) & (e > -26)
    ok = _free(x, z, 2.0) & (np.maximum(np.abs(x), np.abs(z)) > 190)
    k = 0
    for i in np.where(ok & (foot | old | (u < .006)))[0]:
        if k >= 92:
            break
        k += put(x[i], z[i], 2, 5.0, "rock_a" if u[i] * 1000 % 1 < .5 else "rock_b" if u[i] * 1000 % 1 < .85 else "rock_c", float(1.3 + 1.9 * s[i] ** 2))
    k = 0
    for i in np.where(ok & (u > .955))[0]:
        if k >= 34:
            break
        k += put(x[i], z[i], 2, 9.0, "snowbank_a" if s[i] < .5 else "snowbank_b", float(1.2 + 1.1 * s[i]))
    # grass that stands out of the snow, only where somebody comes past: round the starts, the places and along the ways out
    near = [(q[0], q[1], 13) for q in D.STARTS] + [(q[0], q[1], 20) for q in D.PLACES.values()] + [(*D.route(m, 4.0)[int(len(D.route(m, 4.0)) * f)][:2], 9) for m in D.ROUTES for f in (.25, .5, .75)]
    for cx, cz, rad in near:
        a, d, u, s = r.uniform(0, 2 * PI, 40), rad * r.uniform(.3, 1, 40) ** .5, r.uniform(0, 1, 40), r.uniform(.8, 1.3, 40)
        x, z = cx + d * np.cos(a), cz + d * np.sin(a)
        ok = (D.route_field(x, z)[0] > 1.6) & (D.lakes(x, z)[0] > 2) & (D.rim(x, z) < -7) & (W.edge(x, z) > 4)
        for m, p0, *_ in ():
            pass
        k = 0
        for i in np.where(ok)[0]:
            if k >= 11:
                break
            if any(math.hypot(x[i] - q[0], z[i] - q[1]) < 1.8 for q in D.STARTS) or any(q[0] is not None and math.hypot(x[i] - q[0], z[i] - q[1]) < 7 for q in ((b, c) for _, b, c, *_ in statics())):
                continue
            k += put(x[i], z[i], 0, .35, "grass_tuft" if u[i] < .74 else "shrub_a" if u[i] < .88 else "berry_a", float(s[i]), True)
    meadows(out, kept)
    W._ALL["wide_scatter"] = out
    print("wide land:", {k: len(v) for k, v in out.items()})
    return out


SOLID = {**COLLIDERS, "tent": {"shape": "box", "size": [2.0, 1.3, 3.2]}, "firepit": None}

# Air that rises, a ring of it: from any of these the next one can be reached with a wing that only sinks. x, z, radius, height
LIFTS = [(208, 146, 11, 58), (258, 196, 11, 62), (246, 96, 12, 66), (346, 20, 12, 60), (262, -34, 11, 64), (246, -128, 12, 72), (304, -236, 12, 76), (196, -206, 12, 62), (74, -318, 12, 66), (-34, -258, 11, 60),
         (-132, -232, 13, 60), (-226, -206, 12, 62), (-292, -132, 12, 58), (-258, 22, 11, 62), (-256, 118, 12, 62), (-262, 214, 12, 62), (-186, 286, 12, 60), (-82, 236, 11, 58), (14, 286, 12, 64), (128, 282, 12, 60), (222, 276, 11, 60)]
# Still Ones who stand out here, by the places and never by a start. x, z
GUARDS = [(-14, -262), (44, -276), (296, -262), (336, -278), (300, 44), (278, 282), (326, 250), (12, 318), (-262, 262), (-318, 222), (-288, -58), (-330, 10)]
# Homes of what lives here, on top of what lives in the old valley: x, z, radius
HOMES = {"reindeer": [(232, 220, 18), (-300, -206, 18), (60, 330, 16)], "wolf": [(-206, 300, 16), (276, -86, 15)], "hare": [(262, 150, 10), (-240, 160, 10), (180, 320, 10)], "fox": [(-140, 300, 12), (250, 30, 11)],
         "raven": [(312, 256, 10), (-300, 60, 10), (20, -270, 12)], "elk": [(196, 262, 14), (-230, 110, 14)], "lynx": [(238, -170, 11), (-330, 270, 12)], "musk_ox": [(-250, -230, 14), (340, 70, 13)], "ptarmigan": [(-190, -240, 10), (112, 316, 10)]}
# Something to find at each place, beyond the four chests of the night: x, z, height over the ground (None: on top of what stands there)
PAGES = [(22.8, -298.4, None), (331.0, -304.0, None), (318, 45.0, None), (306.6, 249.5, None), (-25.4, 317.0, None), (-292, 238, None), (-311, -44, "belfry")]
CHESTS = [(66, -345), (322, -300), (326, 10), (288, 276), (-14, 326), (-284, 252), (-300, -58), (-268, -176)]
