"""Buildings and big props. Local space: y up, front +Z, origin on the ground.
ANCHORS hold gameplay spots in local space: (x, y, z, yaw)."""
import math
import random
import numpy as np
import rooms
from wo import palette as P
from wo.build import B, UP
from wo.mesh import Mesh, rot, euler, ring

GEN = "tools/art/structures.py"
PI = math.pi
RED = (P.PLANK, P.PLANK, P.PLANK_DARK, P.PLANK_PALE, P.lin("#A9604F"))
LOG = (P.WOOD, P.WOOD_PALE, P.lin("#7C5A4B"), P.WOOD)
SLATE = (P.lin("#737B92"), P.lin("#636B83"), P.lin("#84889B"), P.lin("#6C748A"))
OCHRE = (P.lin("#B08A5C"), P.lin("#9A7852"), P.lin("#BD9A70"), P.lin("#8F7258"))
CONC = (P.lin("#B0AAB6"), P.lin("#A39FAE"), P.lin("#BAB3BB"), P.lin("#9A96A8"))
INN = (P.WOOD_PALE, P.WOOD, P.WOOD_PALE)

ANCHORS = {
    "lodge": {"board": (-2.4, .4, 4.5, PI), "clue_refuge": (3.55, 1.18, 3.95, 0), "npc_runa": (-3.5, 0, 9.0, .5)},
    "cabin": {"clue_cabin": (-1.7, 1.13, -1.55, 0), "npc_mira": None},
    "storage_office": {"clue_storage": (2.35, 1.03, -1.3, 0), "npc_soren": (.9, .25, -.5, 0)},
    "relay_station": {"console_a": (-4.9, .2, .4, -PI / 2), "console_b": (4.9, .2, .4, PI / 2), "clue_relay_a": (-2.2, .98, -2.5, 0),
                      "clue_relay_b": (2.6, .98, -2.5, 0), "npc_mira": (.4, .2, -1.0, 0)},
    "observatory": {"clue_archive_a": (-2.3, .98, -1.9, 0), "clue_archive_b": (2.5, .98, -1.5, 0)},
    "pass_gate": {"lift": (-8.2, .35, 1.0, PI), "extract": (0, 0, 2.6, PI), "clue_pass": (4.3, .84, 3.4, 0)},
}


def stones(b, c, s, col=P.STONE_COOL, M=None, n=1, jit=.05):
    """One rough block."""
    b.m.box(c, s, P.mix(col, P.STONE, b.rnd.random() * .28), M, (1 - b.rnd.random() * .08, 1 - b.rnd.random() * .08), bevel=min(s) * .09)


def base(b, W, D, h, over=.12):
    for x0, z0, x1, z1 in ((-1, 1, 1, 1), (1, 1, 1, -1), (1, -1, -1, -1), (-1, -1, -1, 1)):
        a = np.array([x0 * (W / 2 + over / 2), 0, z0 * (D / 2 + over / 2)])
        e = np.array([x1 * (W / 2 + over / 2), 0, z1 * (D / 2 + over / 2)])
        L = np.linalg.norm(e - a)
        n = max(3, int(L / 1.1))
        for i in range(n):
            q = a + (e - a) * (i + .5) / n
            hh = h * b.rnd.uniform(.9, 1.06)
            s = (L / n * .99, hh + .4, .34) if z0 == z1 else (.34, hh + .4, L / n * .99)
            b.m.box(q + [0, hh / 2 - .2, 0], s, P.mix(P.STONE_COOL, P.STONE, b.rnd.random() * .7), None, (.98, .98))
    b.m.box((0, h / 2 - .25, 0), (W + over - .1, h, D + over - .1), P.STONE_DARK)          # behind the joints, or one sees through under the house


def corners(b, W, D, y, h, col=P.WOOD_PALE, s=.17):
    for x in (-1, 1):
        for z in (-1, 1):
            b.m.box((x * W / 2, y + h / 2, z * D / 2), (s, h, s), col)


def box_room(W, D, y):
    """What the walls and the floor of a room hide."""
    return [(np.array(n, float), d) for n, d in (((0, -1, 0), -y), ((1, 0, 0), W / 2), ((-1, 0, 0), W / 2), ((0, 0, 1), D / 2), ((0, 0, -1), D / 2))]


def furnish(b, fn, *a):
    """The things in a room: their own mesh, their own dice, so that nothing outside changes when a cup is moved."""
    b.room, b.inner_glow, b.lit = B(b.rnd.randrange(1000)), .46, True
    fn(b.room, *a)


def turn_in(b, n):
    """The last n faces look the other way: a ring seen from inside."""
    b.m.f[-n:] = [(i[::-1], c[::-1], e[::-1], s) for i, c, e, s in b.m.f[-n:]]


def floor(b, W, D, y, cols=(P.WOOD, P.WOOD_PALE)):
    r = random.Random(int(W * 100 + D * 10))          # its own dice: the roof above does not change with the boards
    b.inside(lambda: planks(b, [(-D / 2 + D * i / n, -D / 2 + D * (i + 1) / n, W / 2) for n in (round(D / .34),) for i in range(n)], y, cols, r))
    b.collide((0, y - .15, 0), (W, .30, D))


def planks(b, rows, y, cols, r, under=True):
    """rows: (z0, z1, half length). Boards with a dark gap between them, no two rows broken at the same place; in pieces short enough to hold a pool of lamplight."""
    gap = P.mix(cols[0], P.WOOD_DARK, .85)
    for z0, z1, w in rows:
        if under:
            b.quad([-w, y - .012, z1], [w, y - .012, z1], [w, y - .012, z0], [-w, y - .012, z0], gap)
        at = r.uniform(-.45, .45) * w
        for x0, x1 in ((-w, at - .008), (at + .008, w)):
            c, n = P.mix(*cols, r.random()) * r.uniform(.72, 1.0), max(1, round((x1 - x0) / 2.1))
            for k in range(n):
                a, e = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                b.quad([a, y, z1 - .009], [e, y, z1 - .009], [e, y, z0 + .009], [a, y, z0 + .009], c)


def skirt(b, W, D, y, h, ops, col=P.WOOD):
    """Where the walls of a room meet its floor, its ceiling and each other. W x D is the room, ops the doors in the front wall as x0, x1."""
    x, z = W / 2, D / 2
    dark = P.mix(col, P.WOOD_DARK, .4)

    def run(p, q, y0, y1, t):
        p, q = np.array([p[0], 0, p[1]], float), np.array([q[0], 0, q[1]], float)
        n = np.cross((q - p) / np.linalg.norm(q - p), UP) * t
        b.quad(p + n + UP * y0, q + n + UP * y0, q + n + UP * y1, p + n + UP * y1, col)
        e = UP * (y1 if y0 < y + .5 else y0)
        b.quad(*([p + n + e, q + n + e, q + e, p + e] if y0 < y + .5 else [p + e, q + e, q + n + e, p + n + e]), dark)
    for p, q in (((-x, -z), (x, -z)), ((x, -z), (x, z)), ((-x, z), (-x, -z))):
        run(p[:], q[:], y, y + .13, .03)
        run(p, q, y + h - .16, y + h, .05)
    a = x
    for x0, x1 in ops:
        run((a, z), (x1, z), y, y + .13, .03)
        a = x0
    run((a, z), (-x, z), y, y + .13, .03)
    run((x, z), (-x, z), y + h - .16, y + h, .05)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k = .10
            q = [np.array([sx * (x - k), yy, sz * z]) for yy in (y, y + h)] + [np.array([sx * (x - k), yy, sz * (z - k)]) for yy in (y, y + h)] + [np.array([sx * x, yy, sz * (z - k)]) for yy in (y, y + h)]
            for f in ((0, 2, 3, 1), (2, 4, 5, 3)):
                b.quad(*[q[i] for i in (f if sx * sz < 0 else f[::-1])], dark)


def house_walls(b, W, D, y, h, t, ops, ext, gable_axis, rise, inner=True, bw=.42, inn=INN):
    """ops: dict side -> openings. Sides f, r, b, l (counter-clockwise from the front)."""
    hw, hd = W / 2 - t / 2, D / 2 - t / 2
    pts = {"f": ((-hw - t / 2, hd), (hw + t / 2, hd)), "r": ((hw, hd), (hw, -hd)), "b": ((hw + t / 2, -hd), (-hw - t / 2, -hd)), "l": ((-hw, -hd), (-hw, hd))}
    out = {}
    for k, (a, c) in pts.items():
        g = rise if (gable_axis == "z" and k in "fb") or (gable_axis == "x" and k in "lr") else None
        if g and gable_axis == "x":
            a, c = (a[0], a[1] + math.copysign(t / 2, a[1])), (c[0], c[1] + math.copysign(t / 2, c[1]))
        out[k] = b.wall(a, c, y, h, t, ops.get(k, ()), ext, inn, gable=g, inner=inner, bw=bw)
        if g:          # a board over the joint between the wall and its gable
            o, u, n, L = out[k]
            b.m.box(o + u * L / 2 + UP * h + n * (t / 2 + .02), (L + .06, .17, .07), P.WOOD_DARK, np.stack([u, UP, n], 1))
    return out


def plank_door(b, w, s0, s1, y1, t, col, open_deg=None, y0=0.0):
    a, u, n, L = w
    W = s1 - s0
    if open_deg is None:
        M = np.stack([u, UP, n], 1)
        c = a + u * (s0 + s1) / 2 + UP * (y0 + y1) / 2 - n * .02
    else:
        R = rot("y", open_deg)
        u2 = R @ -u
        M = np.stack([u2, UP, np.cross(u2, UP)], 1)
        c = a + u * s1 + UP * (y0 + y1) / 2 + n * (t / 2 + .02) + u2 * W / 2
        b.collide(c, (W - .04, y1 - y0 - .04, .11), M)
    n0, k, H = len(b.m.v), 4, y1 - y0 - .04
    w_ = (W - .04) / k
    for i in range(k):          # boards of uneven length and shade, iron straps across them, a ring to pull
        b.m.box(c + M[:, 0] * w_ * (i - (k - 1) / 2), (w_ - .022, H, .06), P.mix(col, P.WOOD_DARK, (.06, .30, .0, .20)[i]), M)
    b.m.box(c, (W - .10, H - .10, .03), P.mix(col, P.CHARCOAL, .8), M)
    s = 1 if open_deg is None else -1
    for y in (-.32, .32):
        b.m.box(c + UP * y * (y1 - y0) - M[:, 0] * s * .05 * W, (W * .84, .085, .085), P.CHARCOAL, M)
    b.m.box(c + M[:, 0] * W * .36 * s, (.07, .20, .13), P.BRASS, M)
    return n0


def lodge():
    b = B(3)
    W, D, y, h, t, rise = 11.4, 6.6, .4, 2.9, .22, 4.0
    base(b, W, D, y)
    ops = {"f": [], "l": [], "r": []}
    w = house_walls(b, W, D, y, h, t, {}, LOG, "x", rise, inner=False, bw=.5)
    corners(b, W, D, y, h, P.WOOD_DARK, .24)
    b.collide((0, 1.8, 0), (W, 3.6, D))
    f = w["f"]
    for q in range(plank_door(b, f, 5.0, 6.5, 2.3, t, P.EMBER), len(b.m.v)):
        b.m.v[q] = b.m.v[q] + np.array([0, 0, .13])
    b.trim_door(f, 5.0, 6.5, 2.3, t)
    b.window(f, 7.3, 8.8, .75, 2.15, t, deep=t / 2 + .01, lattice=4)
    b.window(f, 9.35, 10.6, .75, 2.15, t, deep=t / 2 + .01, lattice=3)
    for k in ("l", "r"):
        b.window(w[k], 1.2, 2.4, .95, 2.05, t, deep=t / 2 + .01)
        b.window(w[k], 4.2, 5.4, .95, 2.05, t, deep=t / 2 + .01)
        b.window(w[k], 2.7, 3.9, 3.35, 4.7, t, deep=t / 2 + .01, lattice=3)
    b.window(w["b"], 7, 8.4, .95, 2.05, t, deep=t / 2 + .01)
    b.window(w["b"], 3, 4.4, .95, 2.05, t, deep=t / 2 + .01)
    b.gable_roof((0, y + h, 0), D, W, rise, over=.55, snow=.46, along="x", ends=.6, stations=7, icicles=22, drip=1.9)
    # the great gable over the door: timber frame, two tall leaded windows, its roof running back into the main one
    gx, gw, gz, gy, gr = .75, 5.8, D / 2 + 1.75, y + h - .02, 3.35
    fx_, fz_ = np.array([1., 0, 0]), np.array([0, 0, 1.])
    o = np.array([gx - gw / 2, gy, gz])
    tri = lambda z: np.array([(gx - gw / 2, gy, z), (gx + gw / 2, gy, z), (gx, gy + gr, z)])
    b.m.loft([tri(.2), tri(gz - .02)], [LOG[0], LOG[0]], smooth=False)
    b.boards(o, fx_, UP, gw, gr, .42, LOG, lambda s: gr * (1 - abs(2 * s / gw - 1)))
    face = (o, fx_, fz_, gw)
    b.window(face, gw / 2 - 1.12, gw / 2 - .12, .42, 1.92, .04, deep=.03, lattice=3)
    b.window(face, gw / 2 + .12, gw / 2 + 1.12, .42, 1.92, .04, deep=.03, lattice=3)
    q = lambda s, yy: o + fx_ * (gw / 2 + s) + UP * yy + fz_ * .10
    for a_, b_, k in ((q(-gw / 2, .06), q(gw / 2, .06), .26), (q(-1.52, 0), q(-1.52, 1.62), .18), (q(1.52, 0), q(1.52, 1.62), .18), (q(-1.30, 2.12), q(1.30, 2.12), .18), (q(0, 2.12), q(0, gr - .1), .18),
                      (q(-.95, 2.16), q(-.08, 2.95), .12), (q(.95, 2.16), q(.08, 2.95), .12), (q(-2.55, .16), q(-1.60, 1.10), .12), (q(2.55, .16), q(1.60, 1.10), .12)):
        b.beam(a_, b_, k, .14, P.WOOD_DARK)
    for s in (-1, 1):          # brackets that carry it out over the porch
        b.beam((gx + s * (gw / 2 - .15), gy - .72, D / 2 + .95), (gx + s * (gw / 2 - .15), gy + .02, gz - .05), .16, .16, P.WOOD_DARK)
    b.gable_roof((gx, gy, gz / 2 + .10), gw, gz - .20, gr, over=.50, snow=.40, ends=.45, stations=5, icicles=16, drip=2.0)
    b.collide((gx, gy + 1.0, gz / 2), (gw * .62, 2.0, gz))
    b.chimney((-3.4, y + h + 1.2, -.9), 1.0, 4.65)
    # the hill falls away under two of its sides
    for p_, q_, hh, re, gr_ in (((-W / 2, -D / 2), (-W / 2, D / 2), .85, .85, None), ((W / 2, D / 2), (W / 2, -D / 2), 1.0, 1.1, (.50, .85, 1.70, 2.10, 1.95)), ((W / 2, -D / 2), (-W / 2, -D / 2), 1.25, 1.5, (1.95, 1.75, 1.20, .52, .38))):
        b.banked(p_, q_, hh, re, ground=gr_)
    # porch with the evidence board
    b.porch((0, y, D / 2), 9.6, 2.7, 2.45, posts=4, rail=("f", "l", "r"), gap=1.50, col=P.WOOD, hi=.40, step_w=2.9, step_n=3)
    z = D / 2 + .06
    b.m.box((-2.4, y + 1.45, z), (2.7, 1.45, .07), P.WOOD_DARK)
    b.m.box((-2.4, y + 1.45, z + .03), (2.5, 1.26, .05), P.lin("#B78B66"))
    pin = []
    for i, (px, py, pw, ph, c) in enumerate([(-.95, .30, .34, .42, P.PORCELAIN), (-.45, -.22, .42, .30, P.IVORY), (.05, .28, .30, .36, P.WINTER_SUN),
                                             (.50, -.18, .36, .44, P.PORCELAIN), (.95, .25, .34, .30, P.GLACIER), (-.95, -.30, .30, .24, P.IVORY), (.98, -.36, .26, .2, P.WINTER_SUN)]):
        b.m.box((-2.4 + px, y + 1.45 + py, z + .065), (pw, ph, .012), c, rot("z", b.rnd.uniform(-6, 6)))
        pin.append(np.array([-2.4 + px, y + 1.45 + py + ph * .4, z + .085]))
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (1, 5)):
        b.beam(pin[i], pin[j], .018, .012, P.EMBER)
    b.hanging_lamp((-2.4, y + 2.75, D / 2 + 1.3), .30)
    b.hanging_lamp((3.0, y + 2.75, D / 2 + 1.3), .30)
    b.lamps.clear()
    b.table((3.6, y, D / 2 + .62), (1.5, .78, .75))
    b.box((-4.3, y + .24, D / 2 + .5), (.7, .06, .4), P.WOOD_PALE)
    b.collide((-4.3, y + .135, D / 2 + .5), (.7, .27, .4))
    # fire ring and log seats, to the side: the way from the shelter to the steps stays open
    fx, fz = -5.0, 7.9
    for i in range(9):
        a = i * 2 * PI / 9
        stones(b, (fx + .68 * math.cos(a), .10, fz + .68 * math.sin(a)), (.32, .28, .26), P.STONE_DARK, rot("y", -math.degrees(a)))
    for i in range(4):
        a = i * PI / 4 + .3
        b.beam((fx - .42 * math.cos(a), .08, fz - .42 * math.sin(a)), (fx + .42 * math.cos(a), .30, fz + .42 * math.sin(a)), .11, .11, P.WOOD_DARK)
    for i, (r, hh, em) in enumerate(((.26, .95, P.GLOW), (.17, .70, P.GLOW_HOT), (.20, .62, P.lin("#F07F3C")))):
        a = i * 2.1
        c = np.array([fx + .12 * math.cos(a), .12, fz + .12 * math.sin(a)])
        b.m.loft([ring(c, r * .7, r * .7, 5), ring(c + [0, hh * .35, 0], r, r, 5, phase=.4), ring(c + [.04, hh, .02], .01, .01, 5, phase=.8)],
                 [em, em, P.lin("#F07F3C")], smooth=False, em=1.0, cap1=False)
    b.collide((fx, .25, fz), (1.3, .5, 1.3))
    for a in (200, 320, 85):
        r = math.radians(a)
        c = np.array([fx + 1.95 * math.cos(r), .22, fz + 1.95 * math.sin(r)])
        t_ = np.array([-math.sin(r), 0, math.cos(r)])
        b.m.tube([c - t_ * .8, c + t_ * .8], [.21, .20], P.WOOD, 7, smooth=False)
        b.m.box(c + [0, .22, 0], (.24, .06, 1.2), P.SNOW, np.stack([np.cross(UP, t_), UP, t_], 1), (.6, .9))
        b.beam_collider(c - t_ * .8, c + t_ * .8, .42, .44)
    # field stone from the sill down to the slope, on the two sides where the hill drops
    deep, w2, d2 = 2.6, W / 2 + .20, D / 2 + .20
    b.courses((w2, -deep, d2), (0, 0, -1), UP, 2 * d2, deep + .06, 1.25, (P.STONE_COOL, P.STONE, P.STONE_COOL, P.STONE_DARK))
    b.courses((w2, -deep, -d2), (-1, 0, 0), UP, 2 * w2, deep + .06, 1.25, (P.STONE_COOL, P.STONE, P.STONE_COOL, P.STONE_DARK))
    b.collide((0, -deep / 2, 0), (W + .4, deep, D + .4))
    return b


def cabin():
    b = B(5)
    W, D, y, h, t, rise = 6.6, 5.8, .35, 2.7, .18, 3.0
    base(b, W, D, y)
    # door on the left as you face it, big window on the right
    ops = {"f": [(1.05, 2.70, 0, 2.35), (3.9, 5.5, .85, 1.95)], "r": [(.45, 1.65, .9, 1.95)], "l": [(2.6, 4.0, .9, 1.95)], "b": [(2.6, 3.9, .95, 1.9)]}
    w = house_walls(b, W, D, y, h, t, ops, RED, "z", rise, inn=rooms.HONEY)
    corners(b, W, D, y, h)
    for k, o in ops.items():
        for q in o:
            if q[2] > 0:
                b.window(w[k], *q, t)
    b.window(w["f"], 2.75, 3.85, h + .62, h + 1.6, t, deep=t / 2 + .01)
    b.window(w["b"], 2.75, 3.85, h + .62, h + 1.6, t, deep=t / 2 + .01, lit=.0)
    b.trim_door(w["f"], 1.05, 2.70, 2.35, t)
    plank_door(b, w["f"], 1.05, 2.70, 2.33, t, P.PLANK_DARK, open_deg=112)
    floor(b, W - 2 * t, D - 2 * t, y, rooms.LONG_BOARDS)
    b.gable_roof((0, y + h, 0), W, D, rise, over=.55, snow=.36, ends=.55, icicles=16)
    b.chimney((2.42, y + h + .52, .3), .72, 3.3, P.lin("#8E5B52"))          # over the stove, whose pipe goes up into it
    b.porch((0, y, D / 2), W + .5, 2.9, 2.35, posts=3, rail=("f", "l", "r"), gap=(-3.32, -.06), hi=.38, step_w=3.1, step_n=5, col=P.WOOD)

    def inn():
        # tie beams and ceiling boards under the ridge
        for z in (-1.7, 0, 1.7):
            b.beam((-W / 2 + .1, y + h, z), (W / 2 - .1, y + h, z), .16, .18, P.WOOD_PALE)
        for sx in (-1, 1):
            x_, e = W / 2, D / 2 - t / 2          # tight to the walls, or daylight shows along the eaves
            q = [[sx * x_, y + h - .02, e], [sx * x_, y + h - .02, -e], [0, y + h + rise - .06, -e], [0, y + h + rise - .06, e]]
            b.quad(*(q if sx < 0 else q[::-1]), rooms.HONEY[1])
        b.table((-1.7, y, -1.65), (1.5, .78, .8))
        b.chair((-1.7, y, -.75), 180)
        b.stove((2.62, y, .3), -90, 2.75)
        b.bunk((2.55, y, -1.65), 0)
        b.shelf((1.42, y, -2.55), 1.05, 0)
        skirt(b, W - 2 * t, D - 2 * t, y, h, [(-2.25, -.60)])
        # a sea chest under the window: lid, two iron bands and a lock
        b.m.box((-2.92, y + .23, 1.25), (.44, .46, .92), P.mix(P.WOOD, P.TEAL_DARK, .45))
        b.m.box((-2.92, y + .50, 1.25), (.50, .09, .98), P.WOOD_PALE, None, (.9, .96))
        for z in (.95, 1.55):
            b.m.box((-2.92, y + .27, z), (.47, .54, .05), P.CHARCOAL)
        b.m.box((-2.69, y + .42, 1.25), (.03, .12, .10), P.BRASS)
        b.hanging_lamp((-.6, y + h - .05, 0), .45)
    b.shut = box_room(W - 2 * t, D - 2 * t, y)
    b.inside(inn)
    furnish(b, rooms.cabin, y)
    return b


def storage_office():
    b = B(9)
    W, D, y, h, t, rise = 7.8, 5.4, .25, 2.7, .18, 2.3
    base(b, W, D, y)
    ops = {"f": [(3.6, 5.3, 0, 2.35), (1.2, 2.5, .9, 1.9)], "r": [(1.9, 3.3, .9, 1.9)], "l": [(2.0, 3.2, 1.0, 1.9)]}
    w = house_walls(b, W, D, y, h, t, ops, SLATE, "x", rise, inn=rooms.PAINTED)
    corners(b, W, D, y, h)
    for k, o in ops.items():
        for q in o:
            if q[2] > 0:
                b.window(w[k], *q, t)
    b.trim_door(w["f"], 3.6, 5.3, 2.35, t)
    plank_door(b, w["f"], 3.6, 5.3, 2.33, t, P.EMBER_DARK, open_deg=105)
    floor(b, W - 2 * t, D - 2 * t, y, rooms.LONG_BOARDS)
    b.gable_roof((0, y + h, 0), D, W, rise, over=.5, snow=.34, along="x", ends=.5, icicles=14)
    b.chimney((3.2, y + h + .7, .9), .62, 2.7)          # over the stove
    hoist(b, W, y + h, rise)
    b.m.box((.55, y + 2.75, D / 2 + .10), (2.3, .42, .08), P.WOOD_DARK)
    b.m.box((.55, y + 2.75, D / 2 + .15), (1.7, .10, .02), P.IVORY)
    b.box((.55, y / 2 - .10, D / 2 + .45), (2.0, .18, .9), P.WOOD_PALE, solid=True)  # halfway between the snow and the floor

    def inn():
        b.table((2.35, y, -1.45), (1.7, .78, .8))
        b.chair((2.35, y, -2.05), 0)
        skirt(b, W - 2 * t, D - 2 * t, y, h - .02, [(-.30, 1.40)], P.mix(P.TEAL_DARK, P.WOOD, .35))
        b.shelf((-2.6, y, -2.35), 2.0, 0, 4, 2.1)
        b.shelf((-.4, y, -2.35), 1.8, 0, 4, 2.1, goods=False)          # the bay he keeps himself: rooms.storage
        b.shelf((-3.5, y, -.3), 1.8, 90, 2, .95)
        for q, s in (((-2.7, 1.5), .8), ((-1.8, 1.8), .6), ((-2.75, 1.52), .55)):
            yy = y + (.8 if s == .55 else 0)
            M, c = rot("y", b.rnd.uniform(-12, 12)), np.array([q[0], yy + s / 2, q[1]])
            b.box(c, (s - .05, s - .02, s - .05), P.mix(P.WOOD_PALE, P.WOOD, b.rnd.random()), M)
            b.collide(c, (s, s, s), M)
            for k in (-1, 1):          # battens round the top and the foot, and a stencil
                b.m.box(c + UP * k * (s / 2 - .06), (s, .10, s), P.WOOD, M)
            e = c + M @ np.array([0, 0, s / 2 - .018])
            b.quad(*[e + M @ np.array([u * s * .2, v * s * .16, 0]) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], P.EMBER_DARK)
        b.stove((3.2, y, .9), -90, 1.75)
        for z in (-1.3, 1.3):
            b.beam((-W / 2 + .1, y + h - .05, z), (W / 2 - .1, y + h - .05, z), .16, .18, P.WOOD_PALE)
        q = [[-W / 2, y + h - .015, D / 2], [W / 2, y + h - .015, D / 2], [W / 2, y + h - .015, -D / 2], [-W / 2, y + h - .015, -D / 2]]
        b.quad(*q[::-1], rooms.HONEY[1])
        b.hanging_lamp((.6, y + h, -.2), .45)
    b.shut = box_room(W - 2 * t, D - 2 * t, y)
    b.inside(inn)
    furnish(b, rooms.storage, y)
    return b


def hoist(b, W, y, rise):
    """What makes the stores the stores from across the lake: a lantern turret on the ridge with a fish for the wind, and at the east gable a beam that lifts goods to the loft."""
    top, x = y + rise + .30, -1.3
    b.m.box((x, top + .40, 0), (1.10, 1.2, 1.10), P.EMBER)          # painted, so that it stands out from the wood behind
    for sx, sz, s in ((1, 0, (.03, .52, .56)), (-1, 0, (.03, .52, .56)), (0, 1, (.56, .52, .03)), (0, -1, (.56, .52, .03))):
        b.m.box((x + sx * .56, top + .62, sz * .56), s, P.CHARCOAL)
    sq = lambda k, yy: np.array([(x + a * k, yy, c * k) for a, c in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    b.m.loft([sq(.84, top + 1.0), sq(.86, top + 1.14), sq(.03, top + 2.35)], [P.WOOD_DARK, P.SNOW, P.SNOW], smooth=False, cap1=False)
    b.collide((x, top + 1.0, 0), (1.1, 2.4, 1.1))
    b.m.tube([(x, top + 2.2, 0), (x, top + 3.15, 0)], [.03, .02], P.CHARCOAL, 4, smooth=False)
    for z in (.02, -.02):          # the fish, cut out of sheet iron
        q = b.m.add_v([(x + a * 1.25, top + 2.95 + c * 1.25, z) for a, c in ((-.62, .02), (-.20, -.16), (.25, -.05), (.58, -.20), (.50, .02), (.58, .22), (.25, .08), (-.20, .19))])
        for f in ((0, 1, 7), (1, 2, 6, 7), (2, 3, 4), (2, 4, 6), (4, 5, 6)):
            b.m.add_f([q + i for i in (f if z > 0 else f[::-1])], P.EMBER_DARK, 0)
    e = W / 2
    b.beam((e - .3, y + rise - .62, 0), (e + 1.55, y + rise - .62, 0), .20, .22, P.WOOD_DARK, snow=True)
    b.beam((e + .05, y + rise - 1.35, 0), (e + 1.05, y + rise - .72, 0), .12, .12, P.WOOD_DARK)
    b.m.box((e + .02, y + .62, 0), (.08, 1.05, .95), P.EMBER_DARK)          # the hatch it serves
    b.m.box((e + .05, y + .62, 0), (.08, .10, .90), P.CHARCOAL)
    b.m.tube([(e + 1.35, y + rise - .7, 0), (e + 1.35, y + .15, 0)], [.018, .018], P.lin("#C9AE92"), 3, smooth=False)
    b.m.box((e + 1.35, y + .05, 0), (.10, .26, .10), P.CHARCOAL)


def hamlet_house_a():
    b = B(12)
    W, D, y, h, t, rise = 5.6, 6.0, .35, 2.5, .16, 2.7
    base(b, W, D, y)
    w = house_walls(b, W, D, y, h, t, {}, RED, "z", rise, inner=False)
    corners(b, W, D, y, h)
    b.collide((0, 1.5, 0), (W, 3.0, D))
    d = t / 2 + .01
    b.window(w["f"], 3.2, 4.8, .85, 1.85, t, deep=d)
    b.window(w["f"], 2.3, 3.3, h + .5, h + 1.35, t, deep=d)
    b.window(w["r"], 1.0, 2.2, .85, 1.85, t, deep=d)
    b.window(w["r"], 3.6, 4.8, .85, 1.85, t, deep=d)
    b.window(w["l"], 2.2, 3.6, .85, 1.85, t, deep=d, lit=0)
    n0 = plank_door(b, w["f"], .75, 1.75, 2.15, t, P.TEAL)
    for q in range(n0, len(b.m.v)):
        b.m.v[q] = b.m.v[q] + np.array([0, 0, t / 2 + .04])
    b.trim_door(w["f"], .75, 1.75, 2.15, t)
    b.shed_roof((-1.55, y + 2.75, D / 2), 1.9, 1.2, .40, snow=.22, icicles=4)
    for x in (-2.35, -.75):
        b.m.box((x, 1.05, D / 2 + 1.05), (.12, 3.3, .12), P.WOOD)
        b.collide((x, 1.35, D / 2 + 1.05), (.12, 2.7, .12))
    b.m.box((-1.55, .14, D / 2 + .55), (1.5, .28, 1.1), P.WOOD_PALE)
    b.collide((-1.55, .14, D / 2 + .55), (1.5, .28, 1.1))
    b.gable_roof((0, y + h, 0), W, D, rise, over=.55, snow=.56, ends=.5, icicles=22)
    # drifts to the sills, except where people go in
    b.banked((-W / 2, -D / 2), (-W / 2, D / 2), .95)
    b.banked((-.4, D / 2), (W / 2, D / 2), .80)
    b.banked((W / 2, D / 2), (W / 2, -D / 2), 1.0)
    b.banked((W / 2, -D / 2), (-W / 2, -D / 2), 1.15, 1.4)
    b.chimney((1.4, y + h + .9, -1.0), .62, 2.7, P.lin("#8E5B52"))
    # fish rack on the side wall
    for z in (-1.2, .9):
        b.m.box((3.9, .60, z), (.11, 2.6, .11), P.WOOD)          # well down into the slope
        b.collide((3.9, .95, z), (.11, 1.9, .11))
    b.beam((3.9, 1.85, -1.5), (3.9, 1.85, 1.2), .09, .09, P.WOOD, snow=True)
    b.collide((3.9, 1.62, -.15), (.11, .56, 2.7))
    for i in range(5):
        z = -1.0 + i * .42
        b.m.box((3.9, 1.55, z), (.05, .46, .13), P.STEEL, rot("y", b.rnd.uniform(-20, 20)), (.4, .3))
    return b


def hamlet_house_b():
    """The abandoned one: boarded windows, drift against the door, and a single lit pane upstairs."""
    b = B(17)
    W, D, y, h, t, rise = 6.2, 5.0, .30, 2.4, .16, 2.9
    base(b, W, D, y)
    w = house_walls(b, W, D, y, h, t, {}, OCHRE, "x", rise, inner=False)
    corners(b, W, D, y, h, P.WOOD_DARK)
    b.collide((0, 1.4, 0), (W, 2.8, D))
    d = t / 2 + .01
    for k, s0, s1 in (("f", .7, 1.9), ("f", 4.4, 5.6), ("l", 1.8, 3.0), ("b", 2.4, 3.6)):
        b.window(w[k], s0, s1, .85, 1.8, t, deep=d, lit=0)
        a, u, n, L = w[k]
        M = np.stack([u, UP, n], 1)
        for yy, r in ((1.12, 9), (1.52, -7)):
            b.m.box(a + u * (s0 + s1) / 2 + UP * yy + n * (t / 2 + .09), (s1 - s0 + .5, .17, .04), P.WOOD_PALE, M @ rot("z", r))
    b.window(w["r"], 2.0, 3.0, h + .45, h + 1.35, t, deep=d, lit=1.0)
    for q in range(plank_door(b, w["f"], 2.55, 3.55, 2.1, t, P.WOOD), len(b.m.v)):
        b.m.v[q] = b.m.v[q] + np.array([0, 0, t / 2 + .04])
    b.trim_door(w["f"], 2.55, 3.55, 2.1, t)
    b.gable_roof((0, y + h, 0), D, W, rise, over=.50, snow=.62, along="x", ends=.45, icicles=28)
    b.banked((.8, D / 2), (W / 2, D / 2), .85)
    b.banked((W / 2, D / 2), (W / 2, -D / 2), 1.05)
    b.banked((W / 2, -D / 2), (-W / 2, -D / 2), 1.3, 1.5)
    b.chimney((1.9, y + h + 1.2, -.7), .6, 2.3)
    b.shed_roof((-W / 2, y + 2.1, -.3), 3.6, 1.7, .55, yaw=-90, snow=.34, icicles=6)
    for z in (-1.9, 1.3):
        b.m.box((-W / 2 - 1.55, .45, z), (.13, 2.5, .13), P.WOOD)
        b.collide((-W / 2 - 1.55, .85, z), (.13, 1.7, .13))
    for x in (-.55, -1.1):          # the stack lies on two bearers that reach the ground
        b.m.box((-W / 2 + x, -.18, -1.06), (.14, .56, .92), P.WOOD_DARK)
    for i in range(9):
        b.m.tube([(-W / 2 - .35, .16 + .22 * (i // 3), -1.4 + .24 * (i % 3) + .1 * (i // 3)), (-W / 2 - 1.3, .16 + .22 * (i // 3), -1.4 + .24 * (i % 3) + .1 * (i // 3))],
                 [.11, .11], P.WOOD_PALE, 6, smooth=False)
    b.collide((-W / 2 - .82, .35, -1.06), (.95, .70, .90))
    # the drift nobody has dug out
    heap = [ring((.1, -.1, D / 2 + .5), 1.9, .95, 10), ring((.0, .42, D / 2 + .28), 1.25, .52, 10), ring((-.1, .75, D / 2 + .12), .5, .16, 10)]
    b.m.loft(heap, [P.SNOW] * 3, smooth=True, cap0=False)
    b.hull(np.concatenate(heap))
    return b


def pier():
    """Runs out over the ice along +Z. One empty chair at the end, facing the lake."""
    b = B(21)
    L, W, y = 15.0, 2.3, .95
    n = 34
    for i in range(n):
        z = L * (i + .5) / n
        if i in (19, 26):
            continue
        b.m.box((b.rnd.uniform(-.04, .04), y - .04, z), (W * b.rnd.uniform(.97, 1.04), .08, L / n - .05), P.mix(P.WOOD_PALE, P.WOOD, b.rnd.random()), rot("y", b.rnd.uniform(-1.2, 1.2)))
    for x in (-.85, .85):
        b.beam((x, y - .17, 0), (x, y - .17, L), .16, .18, P.WOOD_DARK)
    b.collide((0, y - .15, L / 2), (W, .30, L))
    b.collide((0, y / 2 - .22, -1.35), (W, .2, 2.9), rot("x", -19))
    b.m.box((0, y / 2 - .10, -1.3), (W - .1, .10, 2.8), P.WOOD_PALE, rot("x", -19))
    for z in (.6, 4.6, 8.6, 12.4, 14.7):
        for x in (-1.12, 1.12):
            top = y + (.75 if z in (8.6, 14.7) or x < 0 else .12)
            b.m.tube([(x, -.5, z), (x * 1.01, top, z)], [.115, .10], P.WOOD_DARK, 6, smooth=False)
            b.m.box((x, top + .05, z), (.25, .11, .25), P.SNOW, None, (.6, .6))
            b.m.loft([ring((x, -.02, z), .34, .34, 6), ring((x, .10, z), .20, .20, 6)], [P.SNOW] * 2, smooth=False, cap0=False)
            b.collide((x, top / 2, z), (.22, top, .22))
    for z0, z1 in ((.6, 4.6), (4.6, 8.6), (8.6, 12.4), (12.4, 14.7)):
        b.beam((-1.12, y + .62, z0), (-1.12, y + .60, z1), .07, .09, P.WOOD, snow=True)
        b.collide((-1.12, y + .4, (z0 + z1) / 2), (.1, .8, z1 - z0))
    for (z, w, x) in ((3.2, 1.0, .3), (7.0, 1.4, -.2), (11.0, .8, .4)):
        b.m.box((x, y + .035, z), (w, .07, 1.3), P.SNOW, rot("y", b.rnd.uniform(-20, 20)), (.75, .7))
    b.chair((.15, y, 13.9), 4)
    b.m.box((.15, y + .49, 13.9), (.36, .05, .34), P.SNOW, rot("y", 4), (.8, .8))
    # lamp post at the end
    b.m.tube([(1.0, y, 14.6), (1.0, y + 2.2, 14.6)], [.06, .05], P.WOOD, 5, smooth=False)
    b.beam((1.0, y + 2.1, 14.6), (.55, y + 2.15, 14.6), .05, .05, P.WOOD)
    b.hanging_lamp((.6, y + 2.1, 14.6), .12)
    # coil of rope
    b.m.tube([(.7 + .2 * math.cos(a), y + .06 + a * .006, 10.0 + .2 * math.sin(a)) for a in np.linspace(0, 12, 20)], [.035] * 20, P.STONE, 4)
    return b


def boat():
    """Fishing boat frozen in, listing slightly."""
    b = B(23)
    L = 6.2
    M = rot("z", 7) @ rot("x", -2)
    SINK = -.47          # frozen in to the turn of the bilge
    st = []
    for i, (u, w, d, sh) in enumerate([(-1, .62, .55, .10), (-.7, .95, .72, .02), (-.2, 1.12, .80, 0), (.35, .98, .74, .10), (.75, .55, .56, .30), (1.0, .06, .20, .56)]):
        z = u * L / 2
        top = .95 + sh
        st.append(np.array([[-w, top, z], [-w * .93, top - d * .42, z], [-w * .55, top - d * .92, z], [0, top - d * 1.1, z], [w * .55, top - d * .92, z], [w * .93, top - d * .42, z], [w, top, z]]))
    T = lambda r, s=1.0, dy=0: (np.array(r) * [s, 1, 1 if s == 1 else .97] + [0, dy, 0]) @ M.T + [0, SINK, 0]
    for (i0, i1, c) in ((0, 2, P.PLANK_DARK), (2, 4, P.PLANK_DARK), (4, 6, P.PLANK_DARK)):
        b.m.loft([T(r)[i0:i1 + 1] for r in st], [c] * 6, smooth=False, cap0=False, cap1=False, closed=False)
    for (i0, i1) in ((0, 1), (5, 6)):
        q = [T(r, 1.012)[i0:i1 + 1] for r in st]
        b.m.loft(q, [P.EMBER] * 6, smooth=False, cap0=False, cap1=False, closed=False)
    b.m.loft([T(r, .9)[::-1] for r in st], [P.WOOD] * 6, smooth=False, cap0=False, cap1=False, closed=False)
    b.m.add_f([b.m.add_v([p]) for p in T(st[0])][::-1], P.PLANK, 0)
    # fix winding of the transom by adding the other side too
    b.m.add_f([b.m.add_v([p]) for p in T(st[0], .98)], P.WOOD, 0)
    for s in (0, 6):
        for i in range(5):
            b.beam(T(st[i])[s], T(st[i + 1])[s], .10, .07, P.WOOD_PALE, snow=i in (1, 2, 3))
    deck = [T(r, .86, -.30) for r in st[:5]]
    for i in range(4):
        b.quad(deck[i][0], deck[i + 1][0], deck[i + 1][6], deck[i][6], P.SNOW)
    R = lambda p: M @ np.array(p, float) + [0, SINK, 0]
    b.m.box(R((0, 1.15, -1.5)), (1.25, 1.1, 1.3), P.IVORY_DARK, M, (.94, .94))
    b.m.box(R((0, 1.76, -1.5)), (1.5, .10, 1.55), P.TEAL_DARK, M)
    b.m.box(R((0, 1.88, -1.5)), (1.45, .18, 1.5), P.SNOW, M, (.8, .8))
    for sx in (-.33, .33):
        b.m.box(R((sx, 1.35, -.86)), (.40, .36, .03), P.lin("#4B5674"), M)
    b.m.tube([R((0, .9, .35)), R((0, 4.6, .30))], [.075, .045], P.WOOD, 6, smooth=False)
    b.beam(R((0, 3.9, .32)), R((0, 2.0, -1.4)), .018, .018, P.CHARCOAL)
    b.beam(R((0, 4.4, .30)), R((0, 1.5, 2.95)), .018, .018, P.CHARCOAL)
    b.beam(R((0, 1.9, .35)), R((0, 2.15, -1.9)), .06, .06, P.WOOD, snow=True)
    for i in range(4):          # the hull as far up as the snow that lies in it
        b.hull(np.concatenate([np.array([T(r)[1:6][k] for k in range(5)]) for r in st[i:i + 2]] + [np.array(deck[k])[[0, 6]] for k in (i, i + 1)]))
    b.hull(np.concatenate([T(st[4])[1:6], T(st[5])]))
    b.collide(R((0, 1.35, -1.5)), (1.3, 1.1, 1.35), M)
    b.collide(R((0, 2.7, .3)), (.2, 3.8, .2), M)
    # broken ice collar
    n = 14          # snow blown up against the planks, all the way round
    hug = [np.array([[1.24 * k * math.cos(2 * PI * i / n) * (1 - .22 * math.sin(2 * PI * i / n) ** 2), h * (1 + .35 * math.sin(i * 2.3)), -3.25 * k ** .5 * math.sin(2 * PI * i / n)] for i in range(n)]) for k, h in ((1.62, -.05), (1.25, .10), (.92, .27))]
    b.m.loft(hug, [P.SNOW, P.SNOW, P.SNOW_DEEP], smooth=True, cap0=False, cap1=False)
    for i in range(12):
        a = i * 2 * PI / 12
        c = np.array([2.15 * math.cos(a), .02, 4.1 * math.sin(a)])
        b.m.box(c, (.7, .12, .5), P.mix(P.ICE_CRACK, P.SNOW, .5), euler(b.rnd.uniform(-12, 12), b.rnd.uniform(0, 90), b.rnd.uniform(-12, 12)), (.8, .7))
    return b


def trestle():
    """Railway trestle: deck top at y = 0 on the origin, 62 m along Z, bents down into the ravine."""
    b = B(29)
    L, W = 62.4, 3.6
    RW = P.lin("#8E4F42")
    b.collide((0, -.25, 0), (W, .5, L))
    for x in (-1.45, -.5, .5, 1.45):
        if abs(x) > 1:
            b.beam((x, -.36, -L / 2), (x, -.36, L / 2), .24, .40, P.WOOD_DARK)
    n = 70
    for i in range(n):
        z = -L / 2 + L * (i + .5) / n
        w = W * b.rnd.uniform(.93, 1.05)
        b.m.box((b.rnd.uniform(-.06, .06), -.11, z), (w, .16, .46), P.mix(P.WOOD, P.WOOD_DARK, b.rnd.random() * .8), rot("y", b.rnd.uniform(-2, 2)))
    for x in (-.72, .72):
        # the last metres of deck lie under the bank: the rails go down into it instead of showing through
        e = L / 2 - 3.6
        b.beam((x, .035, -e), (x, .035, e), .09, .13, P.lin("#7B5A58"))
        for s_ in (-1, 1):
            b.beam((x, .035, s_ * e), (x, -.30, s_ * (e + 1.5)), .09, .13, P.lin("#7B5A58"))
    # snow between the sleepers
    for i in range(26):
        z = b.rnd.uniform(-L / 2 + 1, L / 2 - 1)
        x = b.rnd.choice((-1.25, 0, 0, 1.25))
        b.m.box((x, -.015, z), (.85 if x == 0 else .6, .07, b.rnd.uniform(.9, 2.6)), P.SNOW, None, (.7, .85))
    # railing
    nb = 14
    for sx in (-1, 1):
        x = sx * (W / 2 - .05)
        for i in range(nb + 1):
            z = -L / 2 + .3 + (L - .6) * i / nb
            b.m.box((x, .42, z), (.20, 1.45, .20), RW)
            b.m.box((x, 1.18, z), (.25, .08, .25), P.SNOW, None, (.6, .6))
        for y, tk in ((.98, .14), (.52, .10)):
            for i in range(nb):
                if (sx, i, y) in ((1, 8, .98), (1, 8, .52), (-1, 4, .52)):
                    continue
                z0, z1 = -L / 2 + .3 + (L - .6) * i / nb, -L / 2 + .3 + (L - .6) * (i + 1) / nb
                b.beam((x, y, z0), (x, y, z1), .10, tk, RW, snow=y > .9)
        b.collide((x, .55, 0), (.16, 1.1, L))
    # where the rail is gone somebody has strung a line from post to post
    for sx, i, ys in ((1, 8, (.98, .52)), (-1, 4, (.52,))):
        x, z0, z1 = sx * (W / 2 - .05), -L / 2 + .3 + (L - .6) * i / nb, -L / 2 + .3 + (L - .6) * (i + 1) / nb
        for y in ys:
            b.m.tube([(x, y - .56 * t * (1 - t), z0 + (z1 - z0) * t) for t in (0, .25, .5, .75, 1)], [.03] * 5, P.lin("#C9AE92"), 4, smooth=False)
    # the broken rail hangs
    b.beam((1.75, .9, 4.6), (2.15, -.9, 7.6), .10, .12, RW)
    # bents
    depth = [6.5, 13.5, 18.5, 19.5, 18.5, 13.5, 6.5]
    for k, d in enumerate(depth):
        z = -L / 2 + L * (k + 1) / (len(depth) + 1)
        b.beam((-2.1, -.68, z), (2.1, -.68, z), .32, .32, RW, snow=True, solid=True)
        spread = .16
        legs = [(-1.5, -1.5 - d * spread), (-.55, -.55 - d * .05), (.55, .55 + d * .05), (1.5, 1.5 + d * spread)]
        for x0, x1 in legs:
            b.beam((x0, -.8, z), (x1, -d - 1.5, z), .30, .30, P.mix(RW, P.WOOD_DARK, .35), solid=True)
        lv = max(1, int(d / 5.5))
        for i in range(1, lv + 1):
            y = -.8 - d * i / (lv + .35)
            x = 1.5 + (d * spread) * (-y - .8) / (d + .7)
            b.beam((-x - .3, y, z), (x + .3, y, z), .22, .26, RW, snow=True, solid=True)
            y0 = -.8 - d * (i - 1) / (lv + .35)
            xp = 1.5 + (d * spread) * (-y0 - .8) / (d + .7)
            b.beam((-xp, y0 - .2, z + .2), (x, y + .1, z + .2), .13, .16, P.WOOD, solid=True)
            b.beam((xp, y0 - .2, z - .2), (-x, y + .1, z - .2), .13, .16, P.WOOD, solid=True)
        if k < len(depth) - 1:
            z1 = z + L / (len(depth) + 1)
            for sx in (-1, 1):
                m = min(d, depth[k + 1])
                b.beam((sx * 1.6, -1.0, z), (sx * (1.6 + m * .10), -m * .62, z1), .14, .16, P.WOOD, solid=True)
    return b


def arch():
    """Ruined stone arch: 4.4 m clear opening, broken side walls, torn ember banners."""
    b = B(31)
    st = lambda c, s, M=None: stones(b, c, s, b.rnd.choice((P.STONE_COOL, P.STONE_LIGHT, P.STONE_COOL, P.STONE_LIGHT)), M)
    T = 1.7
    # piers
    for sx in (-1, 1):
        y = -.3
        for i in range(5):
            h = .86
            w = 1.9 * b.rnd.uniform(.96, 1.05)
            st((sx * 3.15 + b.rnd.uniform(-.05, .05), y + h / 2, b.rnd.uniform(-.05, .05)), (w, h * .985, T * b.rnd.uniform(.95, 1.06)))
            y += h
        b.m.box((sx * 3.15, .15, 0), (2.4, .7, T + .5), P.STONE_DARK, None, (.93, .9))
        b.collide((sx * 3.15, 3.6, 0), (1.9, 7.4, T))
    # voussoirs
    n = 9
    cy, r0, r1 = 3.95, 2.2, 3.35
    for i in range(n):
        a = PI * (i + .5) / n
        c = np.array([math.cos(a) * (r0 + r1) / 2, cy + math.sin(a) * (r0 + r1) / 2 * 1.02, 0])
        st(c, (r1 - r0, PI * (r0 + r1) / 2 / n * .97, T * b.rnd.uniform(1.0, 1.1)), rot("z", math.degrees(a)))
    b.collide((0, 6.75, 0), (6.2, 1.1, T))
    # masonry above, stepped and broken
    for row, (y, xs) in enumerate(((5.05, (-3.75, 3.75)), (5.95, (-3.6, -2.75, 2.8, 3.65)), (6.85, (-3.6, -2.5, 2.3, 3.4)), (7.65, (-3.4, -2.2, -1.1, .1, 1.2)), (8.4, (-3.3, -2.4)))):
        for x in xs:
            st((x, y, 0), (1.05, .85, T * b.rnd.uniform(.86, .98)))
    for x, y, w in ((-2.85, 8.92, 2.1), (.1, 8.16, 2.9), (2.9, 7.40, 2.0)):
        b.m.box((x, y, 0), (w, .28, T * .98), P.SNOW, None, (.86, .7))
    # side walls falling away
    for sx, runs in ((-1, (3.4, 2.5, 1.6, .8)), (1, (2.6, 1.7, .9))):
        for i, h in enumerate(runs):
            x = sx * (4.75 + i * 1.35)
            k = max(1, round(h / .8))
            for j in range(k):
                st((x + b.rnd.uniform(-.06, .06), -.1 + h * (j + .5) / k, b.rnd.uniform(-.08, .08)), (1.33, h / k * .99, 1.2))
            b.m.box((x, h - .02, 0), (1.3, .24, 1.15), P.SNOW, None, (.85, .7))
            b.collide((x, h / 2, 0), (1.35, h, 1.2))
    # fallen blocks
    for x, z, s, a in ((-5.6, 1.7, .8, 30), (5.2, 1.9, .9, -20), (6.6, -1.4, .7, 50), (-3.6, 2.1, .55, 12)):
        st((x, s * .32, z), (s * 1.3, s * .8, s), euler(8, a, 5))
        b.m.box((x, s * .74, z), (s, .14, s * .8), P.SNOW, rot("y", a), (.7, .7))
        b.collide((x, s * .35, z), (s * 1.2, s * .8, s))
    # banners with the ridge mark
    for sx, z in ((1, 1), (-1, 1), (1, -1)):
        banner_cloth(b, (sx * 3.15, 6.55, z * (T / 2 + .12)), 1.35, 4.0, 0 if z > 0 else 180)
    # dry grass on the ledges
    for x, y in ((-4.4, 3.4), (-3.6, 6.3), (3.5, 7.4), (4.9, 2.6), (2.0, 7.4)):
        for i in range(5):
            a = b.rnd.uniform(-.6, .6)
            p = np.array([x + b.rnd.uniform(-.3, .3), y, T / 2 - .15])
            q = b.m.add_v([p - [.03, 0, 0], p + [.03, 0, 0], p + [a, .5 + b.rnd.random() * .3, .2]])
            b.m.add_f([q, q + 1, q + 2], [P.GRASS, P.GRASS, P.GRASS_LIGHT], 0)
            b.m.add_f([q + 2, q + 1, q], [P.GRASS, P.GRASS, P.GRASS_LIGHT], 0)
    return b


def banner_cloth(b, c, w, h, yaw=0, col=P.EMBER):
    """Torn hanging cloth with a pale mountain mark; double sided."""
    R = rot("y", yaw)
    c = np.asarray(c, float)
    put = lambda x, y, z=0: c + R @ np.array([x, y, z])
    b.beam(put(-w / 2 - .15, .05), put(w / 2 + .15, .05), .09, .09, P.WOOD_DARK)
    rows = [0, .3, .62, .82]
    wav = [.0, .05, -.03, .06]
    ids = [b.m.add_v([put(x * w / 2, -h * r, wav[i] + .03 * math.sin(x * 3 + i)) for x in (-1, -.33, .33, 1)]) for i, r in enumerate(rows)]
    tips = b.m.add_v([put(x * w / 2, -h * y, .05) for x, y in ((-.86, .97), (-.42, .88), (-.12, 1.0), (.25, .86), (.62, .98), (.9, .84))])
    f = []
    for i in range(3):
        for j in range(3):
            f.append((ids[i] + j, ids[i + 1] + j, ids[i + 1] + j + 1, ids[i] + j + 1))
    k = ids[3]
    f += [(k, tips, tips + 1, k + 1), (k + 1, tips + 1, tips + 2), (k + 1, tips + 2, tips + 3, k + 2), (k + 2, tips + 3, tips + 4), (k + 2, tips + 4, tips + 5, k + 3)]
    for q in f:
        cc = P.mix(col, P.EMBER_DARK, b.rnd.random() * .6)
        b.m.add_f(q, cc, 0)
        b.m.add_f(q[::-1], P.mix(cc, P.EMBER_DARK, .4), 0)
    s = w * .30
    y0 = -h * .42
    for poly in ([(-1.0, 0), (-.72, 0), (-.30, .78), (-.02, .30), (.02, .62), (-.30, 1.15)], [(-.02, .30), (.30, .86), (.72, 0), (1.0, 0), (.30, 1.25), (-.16, .56)]):
        q = b.m.add_v([put(x * s, y0 + y * s, .085) for x, y in poly])
        b.m.add_f([q + i for i in range(len(poly))][::-1] if _area(poly) < 0 else [q + i for i in range(len(poly))], P.IVORY, 0)


def _area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def dish(b, c, r, yaw, pitch, mount=1.4):
    """Parabolic dish looking along local +Z after yaw/pitch, with feed horn and struts."""
    M = rot("y", yaw) @ rot("x", -pitch)
    c = np.asarray(c, float)
    put = lambda p: c + M @ np.asarray(p, float)
    n = 14
    dep = r * .34
    prof = [(.06, 0), (.45, .20), (.80, .64), (1.0, 1.0)]
    rings = [[put((k * r * math.cos(2 * PI * i / n), k * r * math.sin(2 * PI * i / n), d * dep)) for i in range(n)] for k, d in prof]
    front = P.lin("#D9D3DC")
    b.m.loft([np.array(q)[::-1] for q in rings][::-1], [front, front, P.mix(front, P.STEEL, .25), P.mix(front, P.STEEL, .4)], smooth=False, cap0=False)
    back = [[put((k * r * 1.01 * math.cos(2 * PI * i / n), k * r * 1.01 * math.sin(2 * PI * i / n), d * dep - .07)) for i in range(n)] for k, d in prof]
    b.m.loft([np.array(q)[::-1] for q in back], [P.STONE_LIGHT, P.STONE_LIGHT, P.STEEL_LIGHT, P.STEEL_LIGHT], smooth=False, cap1=False)
    b.m.loft([np.array(back[-1]), np.array(rings[-1])], [P.EMBER_DARK, P.EMBER_DARK], smooth=False, cap0=False, cap1=False)
    f = put((0, 0, r * .95))
    for a in (90, 210, 330):
        q = math.radians(a)
        b.beam(put((r * .86 * math.cos(q), r * .86 * math.sin(q), dep * .78)), f, .05, .05, P.STEEL)
    b.m.box(f, (.22, .22, .34), P.CHARCOAL, M)
    b.m.box(put((0, 0, -.35)), (r * .32, r * .32, .6), P.STEEL, M)
    g = c.copy()
    g[1] -= mount
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.beam(g + [sx * .75, 0, sz * .75], put((sx * .12, -.1, -.45)), .13, .13, P.WOOD_DARK)
    b.collide(c, (r * 1.5, r * 1.5, r * .5), M)


def recorder(b, x, y, z):
    """The face of a tape machine: two big reels, the tape between them over its heads, a meter and a row of keys."""
    face = lambda c, r, n, col, d, em=0.0: b.m.add_f(range(k := b.m.add_v([(c[0] + r * math.cos(2 * PI * i / n), c[1] + r * math.sin(2 * PI * i / n), z + d) for i in range(n)]), k + n), col, 0, em)
    b.quad((x - .36, y + .78, z + .006), (x + .36, y + .78, z + .006), (x + .36, y + 2.0, z + .006), (x - .36, y + 2.0, z + .006), P.mix(P.STEEL_LIGHT, P.CHARCOAL, .35))
    for sx, wound in ((-1, .10), (1, .155)):
        c = (x + sx * .175, y + 1.74)
        face(c, .168, 10, P.STEEL_LIGHT, .030)
        face(c, wound, 8, P.lin("#5A3B33"), .036)
        face(c, .05, 6, P.EMBER, .042)
        b.quad((c[0] - .012 + sx * .16, y + 1.70, z + .02), (c[0] + .012 + sx * .16, y + 1.70, z + .02), (x + sx * .13 + .012, y + 1.42, z + .05), (x + sx * .13 - .012, y + 1.42, z + .05), P.lin("#5A3B33"))
    b.m.box((x, y + 1.40, z + .04), (.34, .12, .08), P.CHARCOAL)
    for sx in (-1, 1):
        b.quad(*[(x + sx * .17 + u * .13, y + 1.17 + v * .08, z + .012) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], P.lin("#E3C48C"), .44)
    b.m.box((x, y + .92, z + .03), (.52, .09, .06), P.IVORY_DARK)


def relay_station():
    b = B(37)
    W, D, y, h, t = 13.4, 7.6, .20, 3.2, .34
    ops = {"f": [(5.85, 7.55, 0, 2.40), (1.4, 4.4, 1.0, 2.2), (9.0, 12.0, 1.0, 2.2)], "l": [(2.4, 4.6, 1.1, 2.2)], "r": [(2.4, 4.6, 1.1, 2.2)]}
    w = house_walls(b, W, D, y, h, t, ops, CONC, None, None, bw=1.3, inn=rooms.PLASTER)
    b.box((0, -.06, 0), (W + .5, .48, D + .5), P.STONE_DARK, solid=True, taper=(.99, .98))
    for k, o in ops.items():
        for q in o:
            if q[2] > 0:
                b.window(w[k], *q, t, frame=P.EMBER_DARK, mx=2, my=0)
    b.trim_door(w["f"], 5.85, 7.55, 2.40, t, P.EMBER)
    plank_door(b, w["f"], 5.85, 7.55, 2.38, t, P.EMBER, open_deg=100)
    floor(b, W - 2 * t, D - 2 * t, y, rooms.LONG_BOARDS)
    # buttress ribs
    for x in (-6.6, -1.75, 1.75, 6.6):          # clear of the windows
        b.box((x, y + h / 2, D / 2 + .16), (.42, h + .1, .42), P.lin("#8B8798"), solid=True, taper=(.9, .7))
    # flat roof, parapet, snow
    b.box((0, y + h + .16, 0), (W + .5, .36, D + .5), P.lin("#7E7B90"), solid=True)
    b.m.box((0, y + h + .52, 0), (W + .3, .42, D + .3), P.SNOW, None, (.95, .92), bevel=.10)
    b.collide((0, y + h + .5, 0), (W, .40, D))
    b.banked((W / 2 - .4, -D / 2 - .1), (-1.6, -D / 2 - .1), 1.35, 1.7, k=3)          # what the north wind has packed against the back of it
    # timber lookout
    tx, tz, ty = -3.4, -.9, y + h + .5
    for (a, c) in (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1))):
        ww = b.wall((tx + a[0] * 2.3, tz + a[1] * 1.9), (tx + c[0] * 2.3, tz + c[1] * 1.9), ty, 2.3, .16, (), RED, solid=False, inner=False)
        b.window(ww, .5, ww[3] - .5, .85, 1.75, .16, mx=3, my=0, deep=.09)
    b.collide((tx, ty + 1.2, tz), (4.7, 2.4, 3.9))
    b.gable_roof((tx, ty + 2.3, tz), 3.9, 4.6, 1.1, over=.45, snow=.32, along="x", ends=.4, icicles=8)
    dish(b, (3.5, ty + 2.35, -.4), 2.35, -38, 32, 2.35)
    b.beam((-1.0, ty + 2.6, -.6), (3.0, ty + 1.2, -.8), .05, .05, P.CHARCOAL)
    # railing stair hint and cable drum outside
    b.m.tube([(7.6, .75, 2.0), (7.6, .75, 3.0)], [.75, .75], P.WOOD_PALE, 10, smooth=False)
    b.m.tube([(7.6, .75, 2.15), (7.6, .75, 2.85)], [.80, .80], P.CHARCOAL, 10, smooth=False)
    b.collide((7.6, .7, 2.5), (1.5, 1.5, 1.0))

    def console(x, yaw, seed):
        R = rot("y", yaw)
        o = np.array([x, y, .4])
        p = lambda a, c, d: o + R @ np.array([a, c, d])
        b.m.box(p(0, .42, 0), (2.4, .84, .75), P.mix(P.TEAL, P.TEAL_DARK, .5), R)
        b.m.box(p(0, .92, .10), (2.4, .12, .80), P.STEEL, R @ rot("x", 14))
        b.m.box(p(0, 1.45, -.24), (2.4, 1.0, .30), P.mix(P.TEAL, P.TEAL_DARK, .5), R)
        for i in range(3):          # three round gauges with a needle each; the middle one is lit
            rr = lambda k, z: np.array([p(-.8 + i * .8 + k * math.cos(q), 1.55 + k * math.sin(q), z) for q in np.arange(8) * PI / 4 + PI / 8])
            b.m.loft([rr(.31, -.10), rr(.29, -.04), rr(.25, -.04)], [P.STEEL, P.BRASS, P.CHARCOAL], smooth=False, cap0=False, cap1=False)
            b.m.add_f(range(k := b.m.add_v(rr(.25, -.06)), k + 8), P.GLOW if i == 1 else P.lin("#7FB9B8"), 0, .85 if i == 1 else .55)
            t_ = (.7, 2.6, 1.9)[(i + seed) % 3]
            q0, q1 = np.array([math.cos(t_), math.sin(t_)]), np.array([-math.sin(t_), math.cos(t_)])
            b.quad(*[p(-.8 + i * .8 + v[0], 1.50 + v[1], -.05) for v in (q0 * -.05 - q1 * .014, q0 * .22 - q1 * .005, q0 * .22 + q1 * .005, q0 * -.05 + q1 * .014)][:: 1], P.CHARCOAL)
        for i in range(6):
            b.m.box(p(-1.0 + i * .4, 1.02, .22), (.12, .08, .12), (P.EMBER, P.IVORY, P.BRASS)[i % 3], R @ rot("x", 14), (.8, .8))
        for x_ in (-.8, 0, .8):          # doors in its foot
            b.quad(*[p(x_ + u * .37, .44 + v * .33, .382) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], P.TEAL)
        b.collide(p(0, .50, 0), (2.4, 1.0, .86), R)
        b.collide(p(0, 1.45, -.24), (2.4, 1.0, .34), R)
        b.lamps.append((p(0, 1.5, .5), 1.9))

    def inn():
        console(-5.95, 90, 1)
        console(5.95, -90, 2)
        b.table((-2.2, y, -2.75), (1.9, .78, .85))
        b.table((2.6, y, -2.75), (1.9, .78, .85))
        for x in (-.2, .75):
            b.box((x, y + 1.05, -3.1), (.85, 2.1, .6), P.STEEL, solid=True)
            recorder(b, x, y, -2.80)
        skirt(b, W - 2 * t, D - 2 * t, y, h - .06, [(-.85, .85)])
        b.shelf((-4.4, y, -3.15), 1.5, 0, 4, 2.1, goods="books")
        q = [[-W / 2 + .2, y + h - .06, D / 2 - .2], [W / 2 - .2, y + h - .06, D / 2 - .2], [W / 2 - .2, y + h - .06, -D / 2 + .2], [-W / 2 + .2, y + h - .06, -D / 2 + .2]]
        b.quad(*q[::-1], rooms.PLASTER[1])
        for x in (-3.4, 0, 3.4):
            b.beam((x, y + h - .14, -D / 2 + .3), (x, y + h - .14, D / 2 - .3), .26, .26, P.WOOD_PALE)
        b.hanging_lamp((-2.0, y + h - .02, -.8), .45)
        b.hanging_lamp((2.4, y + h - .02, -.8), .45)
    b.shut = box_room(W - 2 * t, D - 2 * t, y)
    b.inside(inn)
    furnish(b, rooms.relay, y)
    return b


def relay_mast():
    """31 m mast: braced timber foot, steel lattice, twin dishes, ember warning lamp."""
    b = B(41)
    H = [0, 4.2, 8.4, 12.2, 15.6, 18.8, 21.8, 24.6, 27.2]
    r = lambda y: 2.1 * (1 - y / 30) ** 1.15 + .22
    for lv in range(len(H) - 1):
        y0, y1 = H[lv], H[lv + 1]
        timber = lv < 3
        c, w = (P.WOOD, .26) if timber else (P.lin("#8C4C42") if lv % 2 else P.STEEL_LIGHT, .13)
        p = lambda i, y: np.array([(1, -1, -1, 1)[i % 4] * r(y), y, (1, 1, -1, -1)[i % 4] * r(y)])
        for i in range(4):
            b.beam(p(i, y0 - (.6 if lv == 0 else 0)), p(i, y1), w, w, c, solid=lv == 0)
            b.beam(p(i, y1), p(i + 1, y1), w * .8, w * .8, c, snow=timber)
            b.beam(p(i, y0), p(i + 1, y1), w * .55, w * .55, P.WOOD_DARK if timber else P.STEEL, solid=lv == 0)
            if lv < 6:
                b.beam(p(i + 1, y0), p(i, y1), w * .55, w * .55, P.WOOD_DARK if timber else P.STEEL, solid=lv == 0)
    for i in range(4):
        q = np.array([(1, -1, -1, 1)[i] * r(0), 0, (1, 1, -1, -1)[i] * r(0)])
        stones(b, q + [0, .1, 0], (.9, .9, .9), P.STONE_COOL)
        b.collide(q + [0, .1, 0], (.9, .9, .9))
    b.collide((0, 14, 0), (2.4, 20, 2.4))
    b.m.box((0, 12.3, 0), (3.6, .14, 3.6), P.WOOD_PALE)
    b.m.box((0, 12.42, 0), (3.4, .14, 3.4), P.SNOW, None, (.9, .9))
    b.m.tube([(0, 27.0, 0), (0, 32.5, 0)], [.10, .04], P.STEEL_LIGHT, 5)
    for y, w in ((28.6, 2.4), (29.6, 1.8), (30.5, 1.2)):
        b.beam((-w / 2, y, 0), (w / 2, y, 0), .05, .05, P.STEEL_LIGHT)
    b.m.blob((0, 27.35, 0), .34, P.lin("#FF8A5C"), 6, 4, smooth=False, em=1.0)
    for c, rr, yaw in (((1.0, 19.6, .9), .95, 25), ((-1.0, 22.6, .8), .75, -30), ((-.2, 15.0, 1.7), 1.15, 0)):
        M = rot("y", yaw)
        n = 10
        for s, col in ((1, P.lin("#D9D3DC")), (-1, P.STEEL)):
            rs = [np.array([np.array(c) + M @ np.array([k * rr * math.cos(2 * PI * i / n), k * rr * math.sin(2 * PI * i / n), d + (0 if s > 0 else -.05)]) for i in range(n)]) for k, d in ((.1, .0), (1.0, .28))]
            b.m.loft([q[::-1] for q in rs][::-s], [col, col], smooth=False, cap0=s > 0 and False, cap1=False)
    for a in (45, 165, 285):
        q = math.radians(a)
        b.beam((.3 * math.cos(q), 25.5, .3 * math.sin(q)), (11.5 * math.cos(q), .1, 11.5 * math.sin(q)), .035, .035, P.STEEL)
        stones(b, (11.5 * math.cos(q), .15, 11.5 * math.sin(q)), (.6, .6, .6))
        b.collide((11.5 * math.cos(q), .15, 11.5 * math.sin(q)), (.6, .6, .6))
    return b


def old_dome(b):
    """What the observatory was built inside: twelve arches in a ring and the ribs of a dome that let the sky in long ago. Ring radius 7.6 m, crown 13.2 m."""
    n, R, r = 12, 7.6, b.rnd
    A, AD, AL, AW = P.lin("#8D8798"), P.lin("#6A677E"), P.lin("#A79FAB"), P.lin("#A08E82")
    tone = lambda: P.mix(r.choice((A, A, AL, AW)), AD, r.random() * .25)
    ang = lambda i: 2 * PI * (i + .5) / n                    # a pier stands on each side of the door's bay
    at = lambda a, rr, yy: np.array([math.sin(a) * rr, yy, math.cos(a) * rr])
    Rc, half, spring, ra = R * math.cos(PI / n), R * math.sin(PI / n), 3.55, 1.50
    fallen = {4, 5, 8}                                        # bays whose arch and cornice are gone
    for i in range(n):
        M = rot("y", math.degrees(ang(i)))
        low = i == 4                                          # this pier went down with them
        b.m.box(at(ang(i), R, .25), (1.25, 1.1, 1.35), P.mix(AD, A, .3), M, (.92, .92))
        b.m.box(at(ang(i), R, 1.95 if low else 2.9), (.92, 2.5 if low else 4.4, 1.0), tone(), M, (.95, .95))
        if low:
            b.m.box(at(ang(i), R, 3.25), (.8, .26, .9), P.SNOW, M, (.7, .7))
            b.collide(at(ang(i), R, 1.6), (.95, 3.2, 1.05), M)
            continue
        b.m.box(at(ang(i), R, 5.30), (1.12, .55, 1.25), tone(), M)
        b.m.box(at(ang(i), R, 6.12), (1.02, 1.1, 1.1), tone(), M, (.92, .92))
        b.collide(at(ang(i), R, 3.3), (1.0, 6.7, 1.1), M)
    for k in range(n):
        if k in fallen:
            continue
        a = 2 * PI * k / n
        M, t = rot("y", math.degrees(a)), at(a, Rc, 0)
        m, seg, T, top = Mesh(), 6, .74, 5.32
        c0, c1 = tone(), tone()
        cur = [(math.cos(PI * j / seg) * ra, spring + math.sin(PI * j / seg) * ra) for j in range(seg + 1)]
        out = [(math.cos(PI * j / seg) * half, spring + (top - spring) * min(1, math.sin(PI * j / seg) * 1.3)) for j in range(seg + 1)]
        for j in range(seg):
            q = [cur[j], out[j], out[j + 1], cur[j + 1]]
            f, g = m.add_v([(x, yy, T / 2) for x, yy in q]), m.add_v([(x, yy, -T / 2) for x, yy in q])
            cc = P.mix(c0, c1, j % 2)
            m.add_f([f, f + 1, f + 2, f + 3], cc)
            m.add_f([g + 3, g + 2, g + 1, g], cc)
            m.add_f([f + 3, g + 3, g, f], P.mix(cc, AD, .4))
        b.m.merge(m, M, t)
        p = lambda x, yy, z=0: t + M @ np.array([x, yy, z])
        b.m.box(p(0, 5.62), (half * 2 - .5, .62, .92), tone(), M)
        if k not in (3, 9):
            b.m.box(p(0, 6.18), (half * 2 + .1, .50, 1.22), AL, M @ rot("z", r.uniform(-.8, .8)))
            b.m.box(p(0, 6.50), (half * 2 - .3, .24, 1.0), P.SNOW, M, (.92, .6))
        b.collide(p(0, 5.75), (half * 2, 1.4, 1.0), M)
        for s_ in (-1, 1):
            b.collide(p(s_ * 1.72, 4.4), (.75, 1.6, .74), M)
    # ribs: how far up each one still goes
    prof = [(1.0, 0), (.955, .30), (.80, .59), (.54, .83), (.20, .97)]
    reach = [4, 4, 4, 2, 0, 1, 4, 4, 2, 3, 4, 4]
    Y, H = 6.35, 6.9
    pt = lambda i, j: at(ang(i % n), R * .985 * prof[j][0], Y + H * prof[j][1])
    for i in range(n):
        for j in range(reach[i]):
            b.beam(pt(i, j), pt(i, j + 1) + (pt(i, j + 1) - pt(i, j)) * .03, .52 - .06 * j, .60 - .05 * j, tone(), solid=True)
        if 0 < reach[i] < 4:                                  # snapped, not cut
            q = pt(i, reach[i])
            d = (q - pt(i, reach[i] - 1)) / np.linalg.norm(q - pt(i, reach[i] - 1))
            b.beam(q, q + d * .55, .30, .34, AD)
    for j, w in ((1, .34), (2, .30), (3, .26)):
        for i in range(n):
            if min(reach[i], reach[(i + 1) % n]) >= j and (i, j) not in ((1, 2), (6, 3)):
                b.beam(pt(i, j), pt(i + 1, j), w, w * 1.1, tone(), solid=True)
    c = [at(ang(i), R * .985 * prof[4][0], Y + H * prof[4][1]) for i in range(n)]
    for i in range(n):
        if reach[i] == 4 or reach[(i + 1) % n] == 4:
            b.beam(c[i], c[(i + 1) % n], .36, .40, AL)
    # the weather side still has its skin, in pieces, with the winter on it
    for i, j in ((6, 1), (6, 2), (7, 1), (7, 2), (7, 3), (10, 2), (10, 3), (11, 3), (0, 2)):
        if min(reach[i], reach[(i + 1) % n]) <= j:
            continue
        q = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
        up = [v * [1.03, 1, 1.03] + [0, .16, 0] for v in q]
        b.quad(*up, P.SNOW)
        b.quad(*q[::-1], P.lin("#6F8C93"))
    # what came down
    for x, z, s_, a in ((-8.6, -4.6, 1.0, 20), (-9.3, -1.2, .8, 50), (5.6, -8.4, .9, -15)):
        b.m.box((x, s_ * .25, z), (s_ * 1.5, s_ * .9, s_), tone(), euler(10, a, 6))
        b.m.box((x, s_ * .74, z), (s_ * 1.1, .16, s_ * .8), P.SNOW, rot("y", a), (.7, .7))
        b.collide((x, s_ * .25, z), (s_ * 1.5, s_ * .9, s_), euler(10, a, 6))


def telescope(b, at, axle, brass):
    """The end of it that is in the room: the tube rides in a fork on the pier, and its eyepiece comes down to where somebody can look."""
    b.m.tube([at(-.55), at(1.0)], [.21, .25], brass, 8, smooth=False)
    for s in (-.50, .42, .98):
        b.m.tube([at(s), at(s + .09)], [.27 + .02 * max(s, 0)] * 2, P.mix(brass, P.BRASS, .7), 8, smooth=False)
    b.m.tube([at(-.80), at(-.55)], [.09, .12], P.CHARCOAL, 7, smooth=False)
    b.m.tube([at(-1.02), at(-.80)], [.075, .055], P.BRASS, 7, smooth=False)
    M = np.stack([axle, UP, np.cross(axle, UP)], 1)
    for s in (-1, 1):
        b.m.box(at(0) + axle * s * .30 - UP * .14, (.07, .56, .24), P.CHARCOAL, M)
    b.m.tube([at(0) - axle * .42, at(0) + axle * .42], [.055, .055], P.BRASS, 6, smooth=False)


def observatory():
    b = B(43)
    N, R, y, h, t = 14, 4.7, .20, 3.3, .42
    pts = [(R * math.sin(2 * PI * (i - .5) / N), R * math.cos(2 * PI * (i - .5) / N)) for i in range(N + 1)]
    ext = (P.STONE_COOL, P.STONE_LIGHT, P.STONE_LIGHT, P.STONE_COOL)
    k = 1 - t / 2 / R
    ws = []
    for i in range(N):
        a, c = pts[i], pts[i + 1]
        a, c = (a[0] * k, a[1] * k), (c[0] * k, c[1] * k)
        L = math.hypot(a[0] - c[0], a[1] - c[1])
        ops = []
        if i == 0:
            ops = [(L / 2 - .80, L / 2 + .80, 0, 2.35)]
        elif i in (2, 5, 9, 12):
            ops = [(L / 2 - .38, L / 2 + .38, 1.0, 2.2)]
        w = b.wall(a, c, y, h, t, ops, ext, rooms.LIMED, bw=1.25, stone=True)
        ws.append(w)
        for o in ops:
            if o[2] > 0:
                b.window(w, *o, t, mx=1, my=1)
        # pilasters
        a2 = 2 * PI * (i - .5) / N
        b.m.box((math.sin(a2) * (R + .05), y + h / 2 - .1, math.cos(a2) * (R + .05)), (.42, h + .5, .42), P.STONE_DARK, rot("y", math.degrees(a2)), (.9, .8))
        b.collide((math.sin(a2) * (R + .05), y + h / 2 - .1, math.cos(a2) * (R + .05)), (.40, h + .5, .40), rot("y", math.degrees(a2)))
    b.trim_door(ws[0], ws[0][3] / 2 - .80, ws[0][3] / 2 + .80, 2.35, t)
    plank_door(b, ws[0], ws[0][3] / 2 - .80, ws[0][3] / 2 + .80, 2.33, t, P.TEAL_DARK, open_deg=108)
    rg = lambda rr, yy: ring((0, yy, 0), rr, rr, N, phase=PI / N + PI / 2)
    b.m.loft([rg(R + .45, -.35), rg(R + .30, y)], [P.STONE_DARK, P.STONE_COOL], smooth=False, cap0=False, capcol=P.mix(rooms.BOARDS[0], P.WOOD_DARK, .85))
    half = lambda z: math.sqrt(max((R - .22) ** 2 - z * z, .2))
    rows = [(-R + .24 + (2 * R - .48) * i / 22, -R + .24 + (2 * R - .48) * (i + 1) / 22) for i in range(22)]
    b.inside(lambda: planks(b, [(p, q, min(half(p), half(q))) for p, q in rows], y + .018, rooms.BOARDS, random.Random(5), False))
    b.hull(np.concatenate([rg(R + .45, -.35), rg(R + .30, y)]))
    b.m.loft([rg(R + .15, y + h), rg(R + .50, y + h + .10), rg(R + .50, y + h + .30), rg(R + .1, y + h + .42)], [P.WOOD_DARK] * 4, smooth=False, cap0=False, cap1=False)
    b.m.loft([rg(R + .46, y + h + .30), rg(R + .30, y + h + .52), rg(R - .3, y + h + .50)], [P.SNOW] * 3, smooth=False, cap0=False, cap1=False)
    # the keepers roofed the core low, under what was left of the old dome
    Y0, slit = y + h + .42, N // 2 + 2
    b.m.loft([rg(R + .22, Y0 - .02), rg(R * .55, Y0 + .85), rg(.5, Y0 + 1.25)], [P.TEAL_DARK, P.TEAL, P.TEAL], smooth=False, cap0=False)
    b.m.loft([rg(R + .44, Y0 - .06), rg(R + .34, Y0 + .16), rg(R * .60, Y0 + 1.16), rg(.4, Y0 + 1.62)], [P.SNOW_DEEP, P.SNOW, P.SNOW, P.SNOW], smooth=False, cap0=False)
    b.hull(np.concatenate([rg(R + .42, Y0 - .02), rg(R + .30, Y0 + .12), rg(R * .60, Y0 + 1.16), [(0, Y0 + 1.62, 0)]]))
    b.inside(lambda: b.m.loft([rg(R + .2, Y0 - .02), rg(R * .5, Y0 + .02)][::-1], [rooms.BOARDS[0], rooms.BOARDS[1]], smooth=False, cap1=False))
    b.inside(lambda: b.m.loft([rg(R - .30, y + h - .12), rg(R - .30, y + h + .06), rg(R + .1, Y0)], [P.WOOD_PALE, P.WOOD_PALE, rooms.LIMED[0]], smooth=False, cap0=False, cap1=False))
    turn_in(b, N * 2)
    old_dome(b)
    sa = 2 * PI * (slit + .5) / N
    d = np.array([math.sin(sa) * .75, .66, math.cos(sa) * .75])
    o, brass, axle = np.array([0, y + 2.42, 0]), P.lin("#8C7A62"), np.cross(UP, d) / np.linalg.norm(np.cross(UP, d))          # brass gone dull
    at = lambda s: o + d * s
    b.m.tube([at(1.0), at(6.9)], [.25, .36], brass, 8, smooth=False)
    b.m.tube([at(6.4), at(7.0)], [.43, .43], P.CHARCOAL, 8, smooth=False)
    b.inside(lambda: telescope(b, at, axle, brass))
    # the boot of boards and snow it leaves the roof by
    M = np.stack([axle, np.cross(d, axle) / np.linalg.norm(d), d / np.linalg.norm(d)], 1)
    e = (Y0 + .62 - o[1]) / d[1]
    b.m.box(at(e + .12), (.96, .96, .95), P.WOOD_DARK, M)
    b.m.box(at(e + .10) + UP * .60, (1.0, .22, .9), P.SNOW, rot("y", math.degrees(math.atan2(axle[0], axle[2])) - 90), (.8, .8))

    def inn():
        b.m.box((0, y + .15, 0), (.92, .30, .92), P.STONE_DARK, None, (.9, .9))
        b.m.tube([(0, y + .28, 0), (0, y + 2.02, 0)], [.36, .25], P.STONE_LIGHT, 8, smooth=False)
        b.m.tube([(0, y + 2.0, 0), (0, y + 2.12, 0)], [.33, .33], P.CHARCOAL, 8, smooth=False)
        b.collide((0, y + 1.2, 0), (.8, 2.4, .8))
        b.table((-2.35, y, -2.15), (1.6, .78, .8), yaw=48)
        b.table((2.55, y, -1.75), (1.6, .78, .8), yaw=-56)
        for a, w in ((180, 1.7), (205, 1.5), (90, 1.6), (270, 1.6)):
            q = math.radians(a)
            if a in (90, 270):
                b.shelf((math.sin(q) * (R - .75), y, math.cos(q) * (R - .75) + .9), w, a + 180, 3, 2.0, goods="books")
            else:
                b.shelf((math.sin(q) * (R - .75), y, math.cos(q) * (R - .75)), w, a + 180, 3, 2.0, goods="books")
        b.chair((-1.75, y, -1.5), 228)
        b.hanging_lamp((-1.6, y + h + .5, .8), .9)
        b.hanging_lamp((1.8, y + h + .5, .4), .9)
    b.shut = [(-UP, -y)]
    b.inside(inn)
    furnish(b, rooms.archive, y, R)
    return b


def pass_gate():
    """The way out: two stone towers, a timber gate standing ajar, and the cable lift beside it."""
    b = B(47)
    for sx in (-1, 1):
        x = sx * 4.6
        y = -.4
        for i in range(9):
            hh = 1.02
            k = 1 - i * .018
            sp = b.rnd.uniform(-.35, .35)
            for q0, q1 in ((-1.55 * k, sp), (sp, 1.55 * k)):
                w_ = q1 - q0
                if i % 2:
                    stones(b, (x + (q0 + q1) / 2, y + hh / 2, 0), (w_ * .985, hh * .985, 3.1 * k * b.rnd.uniform(.97, 1.03)), b.rnd.choice((P.STONE_COOL, P.STONE_LIGHT)))
                else:
                    stones(b, (x, y + hh / 2, (q0 + q1) / 2), (3.1 * k * b.rnd.uniform(.97, 1.03), hh * .985, w_ * .985), b.rnd.choice((P.STONE_COOL, P.STONE_LIGHT)))
            y += hh
        if sx < 0:          # one tower keeps its steep cap of boards and snow
            sq = lambda k, yy: np.array([(x + a * k, yy, c * k) for a, c in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
            b.m.loft([sq(1.50, y), sq(1.50, y + .55)], [P.WOOD_DARK] * 2, smooth=False, cap0=False)
            b.m.loft([sq(1.98, y + .42), sq(2.02, y + .60), sq(1.02, y + 2.5), sq(.05, y + 5.1)], [P.WOOD_DARK, P.SNOW, P.SNOW, P.SNOW], smooth=False, cap1=False)
            b.hull(np.concatenate([sq(1.98, y + .42), sq(2.02, y + .60), sq(1.02, y + 2.5), sq(.05, y + 5.1)]))
            b.m.tube([(x, y + 4.9, 0), (x, y + 6.0, 0)], [.05, .03], P.CHARCOAL, 4, smooth=False)
        else:               # the other its battlements, and in an iron basket the fire that is kept for whoever is still out there
            for qx in (-1, 1):
                for qz in (-1, 1):
                    b.m.box((x + qx * 1.05, y + .35, qz * 1.05), (.75, .75, .75), P.STONE_COOL)
                    b.m.box((x + qx * 1.05, y + .80, qz * 1.05), (.72, .2, .72), P.SNOW, None, (.7, .7))
            b.m.box((x, y + .10, 0), (2.6, .24, 2.6), P.SNOW, None, (.8, .8))
            for a in range(3):
                q = np.array([math.cos(a * 2.094), 0, math.sin(a * 2.094)])
                b.beam((x + q[0] * .75, y + .1, q[2] * .75), (x + q[0] * .22, y + 2.2, q[2] * .22), .10, .10, P.CHARCOAL)
            c = np.array([x, y + 2.15, 0])
            b.m.loft([ring(c, .30, .30, 6), ring(c + [0, .55, 0], .52, .52, 6)], [P.CHARCOAL, P.CHARCOAL], smooth=False, cap1=False)
            b.m.loft([ring(c + [0, .35, 0], .40, .40, 5), ring(c + [0, .80, 0], .42, .42, 5, phase=.5), ring(c + [.06, 1.75, .02], .02, .02, 5)], [P.GLOW, P.GLOW_HOT, P.lin("#F07F3C")], smooth=False, em=1.0, cap0=False)
        b.collide((x, 4.2, 0), (3.1, 9.2, 3.1))
        b.window((np.array([x - 1.55, 0, 1.40]), np.array([1., 0, 0]), np.array([0, 0, 1.]), 3.1), 1.2, 1.9, 5.4, 6.6, .22, deep=.10, mx=0)
        banner_cloth(b, (x, 4.9, 1.66), 1.3, 3.4)
    b.beam((-3.4, 6.9, .3), (3.4, 6.9, .3), .5, .55, P.WOOD, snow=True)
    b.beam((-3.4, 6.0, .3), (3.4, 6.0, .3), .34, .34, P.WOOD_DARK)
    for x in (-2, 0, 2):
        b.beam((x, 6.0, .3), (x, 6.9, .3), .24, .24, P.WOOD_DARK)
    b.collide((0, 6.5, .3), (6.4, 1.3, .6))
    # gate leaves, both ajar, outer side
    for sx, a in ((-1, 62), (1, -78)):
        R = rot("y", a if sx < 0 else a)
        hinge = np.array([sx * 3.05, 0, -.8])
        d = R @ np.array([-sx, 0, 0])
        M = np.stack([d, UP, np.cross(d, UP)], 1)
        for i in range(6):
            b.m.box(hinge + d * (.22 + .44 * i) + UP * 2.6, (.42, 5.0 + .25 * math.sin(i * 1.7), .14), P.mix(P.PLANK_DARK, P.PLANK, b.rnd.random()), M)
        for yy in (1.0, 2.7, 4.3):
            b.m.box(hinge + d * 1.32 + UP * yy, (2.6, .26, .24), P.CHARCOAL, M)
        b.collide(hinge + d * 1.32 + UP * 2.6, (2.65, 5.2, .24), M)
    # way table with the ledger clue
    b.table((4.3, 0, 3.2), (1.2, .82, .7))
    # cable lift: deck, wheel frame, cabin
    b.m.box((-8.2, .17, 0), (4.4, .34, 5.2), P.WOOD_PALE)
    b.collide((-8.2, .17, 0), (4.4, .34, 5.2))
    b.box((-8.2, .13, 3.08), (4.3, .1, 1.1), P.WOOD, rot("x", 18), solid=True)
    for sx in (-1, 1):
        for z in (-2.3, .1):
            b.box((-8.2 + sx * 1.95, 2.6, z), (.28, 5.0, .28), P.WOOD, solid=sx < 0)
        b.beam((-8.2 + sx * 1.95, 1.0, -2.3), (-8.2 + sx * 1.95, 4.8, .1), .16, .16, P.WOOD_DARK, solid=sx < 0)
        b.beam((-8.2 + sx * 1.95, 5.0, -2.5), (-8.2 + sx * 1.95, 5.0, .4), .26, .26, P.WOOD)
    b.collide((-6.25, 2.6, -1.10), (.28, 5.0, 2.68))  # the two posts against the western tower and the brace between them, one solid: nobody is squeezed in behind
    for k in range(6):          # boarded up to head height, so that what stops you there can be seen
        b.m.box((-6.25 + .012 * (k % 2), .52 + .30 * k, -1.10), (.07, .27, 2.16), P.WOOD if k % 3 else P.WOOD_DARK)
    b.gable_roof((-8.2, 5.1, -1.1), 4.5, 3.0, 1.2, over=.4, snow=.30, ends=.3, stations=3, icicles=6)
    c = np.array([-8.2, 4.1, -1.1])
    for s, rr in ((-.10, 1.05), (.10, 1.05)):
        b.m.tube([c + [s - .03, 0, 0], c + [s + .03, 0, 0]], [rr, rr], P.EMBER_DARK, 12, smooth=False)
    b.m.tube([c + [-.06, 0, 0], c + [.06, 0, 0]], [.9, .9], P.CHARCOAL, 12, smooth=False)
    b.beam(c + [-1.95, 0, 0], c + [1.95, 0, 0], .14, .14, P.STEEL)
    for dy, dz in ((1.0, 0), (-1.0, 0)):
        b.beam(c + [0, dy, 0], c + [0, dy + 22, -46], .05, .05, P.CHARCOAL)
    g = np.array([-8.2, 1.45, -1.6])
    b.m.box(g, (1.7, 1.9, 1.5), P.EMBER, None, (.92, .92), bevel=.12)
    b.m.box(g + [0, .28, 0], (1.74, .62, 1.54), P.lin("#4B5674"), None, (.96, .96))
    b.m.box(g + [0, 1.08, 0], (1.75, .26, 1.55), P.SNOW, None, (.7, .7))
    b.beam(g + [0, .95, 0], c + [0, -1.0, -.3], .10, .10, P.CHARCOAL)
    b.collide(g, (1.7, 2.0, 1.5))
    b.box((-10.6, .85, 1.6), (.5, 1.3, .5), P.TEAL_DARK, solid=True)
    b.m.box((-10.6, 1.56, 1.6), (.46, .12, .46), P.GLOW, None, em=1.0)
    return b


STRUCTURES = {"lodge": lodge, "cabin": cabin, "hamlet_house_a": hamlet_house_a, "hamlet_house_b": hamlet_house_b, "storage_office": storage_office,
              "pier": pier, "boat": boat, "trestle": trestle, "arch": arch, "relay_station": relay_station, "relay_mast": relay_mast,
              "observatory": observatory, "pass_gate": pass_gate}


def build(name, path):
    b = STRUCTURES[name]()
    kw = dict(ground=0.0)
    if name == "trestle":
        kw = dict(ground=None)
    camel = "".join(s.capitalize() for s in name.split("_"))
    return b.save(path, camel, GEN, **kw)
