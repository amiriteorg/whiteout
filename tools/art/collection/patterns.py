"""Field coats adapted from WHITEOUT's 249a889 player patterns for the standalone party."""

import math

import numpy as np
import portrait
from chars import cloth, hair, heads, soft, xf
from chars.cloth import OLDBRASS, PEWTER, cool, warm
from chars.kit import (
    BACK,
    BARK,
    BOOTC,
    CREAM,
    CREAM_D,
    GOLD,
    HIDE,
    HIDE_D,
    MITT,
    NIGHT,
    NIGHT_D,
    OLIVE,
    OLIVE_D,
    PLUMC,
    ROLL,
    RUSTC,
    SCARF,
    SILVER,
    SLATEC,
    SLATEC_D,
    STRAP,
    TEALC,
    map_tube,
    spanner,
)
from chars.parts import arm_part, arm_w, cape_w, garment_w, leg_w, polar, skirt, torso_w
from chars.players import dims, eli_coat, line, tail
from chars.rig import Human
from chars.sculpt import (
    Cast,
    Sculpt,
    dk,
    lin,
    lt,
    nw,
    oval,
    strap,
)


def coat_weights(rig, belt, hem):
    """Let the full side panel share the pull of the rear hem during a stride."""
    fit = garment_w(rig, belt, hem, split=True)

    def weight(p):
        x, y, z = p
        if y >= belt:
            return fit(p)
        # Remap the 82–136 degree transition in the shared three-chain skirt
        # pattern. Ease the weight change across the whole side, preserving
        # the independently swinging leading edges and the centre back.
        angle = math.degrees(math.atan2(abs(x), z + 0.001))
        if not 48 < angle < 168:
            return fit(p)
        phi = math.radians(82 + (angle - 48) * 54 / 120)
        return fit((math.copysign(math.sin(phi), x), y, math.cos(phi) - 0.001))

    return weight


def turned_coat(mesh, weight, top, waist, length, radius, colour, lining, opening, trim=None):
    """Two front edges separate progressively down from the belt, with a folded return inside."""
    angles = np.linspace(0, 360, 21)
    panel = skirt(top, waist, length, radius, angles, 6, 0.003, 4)
    if trim is not None:
        panel[-2] = panel[-1] * 0.68 + panel[-3] * 0.32
    else:
        panel[-2] = panel[-1] * 0.72 + panel[-3] * 0.28
    for row in panel:
        t = (top - row[0, 1]) / (top - length(0))
        row[0, 0], row[-1, 0] = opening * t**1.6, -opening * t**1.6
        row[[0, -1], 2] += 0.005
        if trim is not None:
            row[[1, -2], 2] += 0.007 * t
            row[[3, 7, 13, 17], 2] *= 1 - 0.085 * t

    def paint(i, j):
        if i == 4 and trim is not None:
            return trim
        return colour * (1.06, 1, 0.98, 0.95, 0.89)[i]

    start = mesh.sheet(panel, paint, 0.012, inner=lining, edge=dk(colour, 0.12), w=weight)
    if trim is not None:
        # The two plackets are closer than the skinning falloff at the centre.
        # Sample just inside each panel, keeping its lining on the same chain.
        rows, cols = panel.shape[:2]
        for side in range(2):
            for row in range(rows):
                first = start + (side * rows + row) * cols
                for index, sign in ((first, 1), (first + cols - 1, -1)):
                    _, y, z = mesh.v[index]
                    mesh.w[index] = weight((sign * 0.015, y, z))
    # Back the opening with the shadow of the undercoat above the trouser line.
    flap = panel[:3, [19, 20, 0, 1]].copy()
    flap[:, :, 2] -= 0.024
    flap[:, 1, 0] = -0.007
    flap[:, 2, 0] = 0.007
    # The undercoat stays on the pelvis as the two outer panels swing apart.
    mesh.sheet(flap, dk(colour, 0.35), 0.006, w={"hips": 1.0})


def collar(mesh, y, radius, depth, colour, edge, wool, weight, turned=False):
    """A wrapped gaiter between the lapels and the chin. Both folds follow the collar."""
    rings = []
    for dy, rw, drop, tilt in (
        (-0.136, 0.81, 0.032, 0),
        (-0.064, 1.01, 0.058, 0.06),
        (-0.035, 0.96, 0.053, 0.08),
        (-0.032, 0.975, 0.050, -0.04),
        (0.002, 0.79, 0.037, -0.07),
        (0.005, 0.52, 0.025, -0.09),
    ):
        ring = oval(y + dy, radius * rw, depth * rw, radius * 0.85 * rw, 12, pw=2.1)
        ring[:, 1] += ring[:, 0] * tilt - np.maximum(0, ring[:, 2] / depth) ** 3 * drop
        rings.append(ring)
    mesh.shell(rings, [dk(wool, 0.12), wool, dk(wool, 0.20), lt(wool, 0.04), dk(wool, 0.25)], weight)
    if turned:
        # The return of Kira's hood crosses the harness at the shoulders,
        # showing a narrow russet border around the pale lining.
        for sign in (-1, 1):
            grid = np.array(
                [
                    [[0.063, 1.220, -0.038], [0.105, 1.208, -0.044], [0.117, 1.199, -0.05]],
                    [[0.084, 1.218, 0.041], [0.114, 1.201, 0.049], [0.129, 1.187, 0.051]],
                    [[0.077, 1.192, 0.087], [0.106, 1.169, 0.100], [0.12, 1.155, 0.096]],
                    [[0.057, 1.145, 0.117], [0.075, 1.125, 0.124], [0.086, 1.117, 0.121]],
                    [[0.001, 1.102, 0.128], [0.005, 1.092, 0.129], [0.010, 1.083, 0.127]],
                ]
            )
            if sign < 0:
                grid = grid[:, ::-1] * [-1, 1, 1]
            mesh.sheet(
                grid,
                lambda i, j, sign=sign: dk(edge, 0.105) if j == int(sign < 0) else dk(colour, 0.08),
                0.009,
                inner=colour,
                edge=dk(colour, 0.15),
                w=weight,
                ref=(0, 1, 0),
                top=True,
            )
        return
    # Fold the pale facing to a point, over the outer jacket.
    for sign in (-1, 1):
        grid = []
        for x, dy, z, w, fall in (
            (0.72, 0.006, -0.046, 0.49, 0.024),
            (0.83, -0.032, 0.56, 0.37, 0.032),
            (0.62, -0.069, 0.88, 0.29, 0.038),
            (0.025, -0.155, 1.07, 0.08, 0.008),
        ):
            grid.append(
                [
                    [sign * (x + w * u) * radius, y + dy - fall * u, depth * (z - 0.115 * u + 0.032 * (u == 0.5))]
                    for u in (0, 0.5, 1)
                ]
            )
        grid = np.array(grid)
        if sign < 0:
            grid = grid[:, ::-1]
        m = Sculpt()
        m.sheet(grid, edge, 0.012, inner=colour, ref=(0, y - 0.2, 0), w=weight, top=True, edge=lt(colour, 0.07))
        mesh.add(soft.grade(soft.bevel(m, 0.002, 52), 0.92, 1.06))


def belt(mesh, cast, y, h, col, metal, size, angle, lift=0.006):
    """Fold the keeper over one edge of the frame and expose its tongue."""
    strap(mesh, cast, [(a, y) for a in range(0, 360, 24)], h, 0.012, col, lift, edge=lt(col, 0.16), closed=True)
    p, _, w = cast.ring(angle, y, 0.024 + lift)
    buckle = Sculpt()
    for sign in (-1, 1):
        buckle.block((0, sign * h * 0.462, 0), (size, 0.013, 0.012), metal, None, 0.002)
    buckle.block((size * 0.443, 0, 0), (0.014, h * 0.92, 0.012), metal, None, 0.002)
    buckle.block((0.003, 0, 0.001), (size * 0.62, 0.009, 0.009), lt(metal, 0.08), None, 0.002)
    mesh.add(buckle, xf.ry(angle), p, w)
    for phi in (angle - 26, angle + 44, -71):
        q, _, weights = cast.ring(phi, y, lift + 0.021)
        mesh.block(q, (0.017, h * 1.04, 0.011), lt(col, 0.15), xf.ry(phi), 0.003, w=weights)


def harness(mesh, cast, path, width, size, end):
    y = path[0][1]
    across = [(139, end), (123, y - 0.01), (95, y + 0.005), (76, y + 0.004)]
    for sign in (-1, 1):
        m = Sculpt()
        strap(m, cast, [(sign * a, y) for a, y in across + path], width, 0.010, STRAP, 0.008, edge=lt(STRAP, 0.12))
        mesh.add(soft.bevel(m, 0.002, 55))
        angle, height = path[1]
        soft.buckle(mesh, cast, angle * sign, height, size, 0.86, PEWTER, 0.023)


def field_pack(mesh, center, size, lid, clasp, weight):
    soft.knapsack(mesh, center, size, OLIVE_D, lid, clasp, weight, STRAP, pockets=False)
    # The tabs extend below the floating lid. Back them with leather down to the bag.
    width, height, depth = size
    for side in (-1, 1):
        p = np.array(center) + [side * width * 0.27, -0.12 * height, -0.51 * depth]
        mesh.block(p, (0.024, 0.24 * height, 0.28 * depth + 0.016), STRAP, None, 0.003, w=weight)


def gathered_trousers(mesh, rig, rows, colour, pelvis, coat, gathered=False):
    """Bind the baggy folds after the tailor has tucked them inside each leg."""
    start = mesh.mark()
    soft.trousers(mesh, rig, rows, colour, pelvis, coat)
    weight = leg_w(rig)
    for i in range(start, mesh.mark()):
        if any("_leg_" in bone for bone in mesh.w[i]):
            v = mesh.v[i]
            if gathered:
                # The outside of the knee fold drops lower than the inside.
                x, y, z = v
                fold = np.interp(y, [0.31, 0.38, 0.43, 0.50, 0.56, 0.67], [0, 0.09, -0.19, 0.115, -0.11, 0])
                v[1] += fold * (abs(x) - rig.d["hipx"] - 0.44 * z)
                # Take in the upper thigh under the jacket without changing the knee.
                taper = np.interp(y, [0.42, 0.545, 0.61, 0.67], [0, 1, 1, 0])
                v[2] -= 0.16 * taper * max(z, 0)
                v[0] += 0.15 * taper * math.copysign(max(0, rig.d["hipx"] - abs(x)), x)
            mesh.w[i] = weight(v)


def field_boot(mesh, rig, top, width, height, band, cuff, sole, rows=3):
    soft.boots(
        mesh,
        rig,
        top,
        width * 0.91,
        BOOTC,
        width,
        height,
        sole,
        rows=rows,
        lace=lin("#CBAB8C"),
        cuffcol=band,
        cuff_h=cuff,
        cuff_r=width * 1.22,
        bev=0.004,
    )


def cowl(mesh, colour, rows, weight):
    """Continuous backing under crossed folds, turned inward at the neck."""
    rings = [oval(y, rx, rz, rz, 14, ph=0.5, pw=2.35) for y, rx, rz in rows]
    mesh.shell(rings, dk(colour, 0.16), weight, True, True)


def wrap(mesh, colour, y, rx, rz, h, slope, weight, drop=0.018):
    """Bias-cut wool, broad across the front, rising diagonally over the last fold."""
    rings = []
    for t, k in (
        (0, 0.84),
        (0.04, 0.97),
        (0.14, 1),
        (0.72, 0.975),
        (0.96, 0.935),
        (1, 0.85),
        (0.90, 0.73),
        (0.65, 0.31),
    ):
        ring = oval(
            y + h * t, rx * k * (1 - 0.15 * t), rz * k * (1 - 0.05 * t), rz * k * (1 - 0.06 * t), 14, ph=0.5, pw=2.35
        )
        ring[:, 1] += slope * ring[:, 0] - drop * np.maximum(0, ring[:, 2] / rz) ** 2
        rings.append(ring)
    mesh.shell(
        rings,
        [
            dk(colour, 0.28),
            dk(colour, 0.11),
            colour,
            lt(colour, 0.08),
            lt(colour, 0.13),
            dk(colour, 0.25),
            dk(colour, 0.33),
        ],
        weight,
    )


def hip_bag(mesh, cast, angle, y, size, belt, gusset=False):
    # Keep Kira's stiff leather pouch on the same panel as the raised knee.
    weight = {"coat_r_1": 1.0} if gusset else {"hips": 0.82, "coat_r_1": 0.18}
    strap(
        mesh,
        cast,
        [(angle * 0.55, belt), (angle * 0.70, belt - 0.026), (angle, y + size[1] * 0.32)],
        0.029,
        0.008,
        STRAP,
        0.012,
        edge=lt(STRAP, 0.1),
    )
    if gusset:
        cloth.satchel(
            mesh, cast, angle, y, size, HIDE, weight, 0.001, -12, metal=PEWTER, flap=0.44, piping=lt(HIDE, 0.18)
        )
        return
    soft.belt_bag(mesh, cast, angle, y, size, HIDE, PEWTER, weight, -10, -0.009)


def scout():
    # the loose end of her neck cloth lies over the left shoulder, beside the pack
    sc = [
        (0.063, 1.186, -0.104),
        (0.068, 1.161, -0.132),
        (0.075, 1.137, -0.141),
        (0.083, 1.108, -0.159),
        (0.084, 1.078, -0.165),
    ]
    d = dims(
        0.085,
        0.315,
        0.345,
        0.080,
        0.835,
        0.985,
        1.195,
        1.265,
        0.134,
        1.140,
        0.205,
        0.190,
        15,
        (-0.060, 0.081, 0.182, 0.010),
        (0.0, 0.900, -0.115),
        sc,
        0.955,
        0.665,
        0.19,
        0.13,
        calm=0.30,
        scarf_sim={"k": 16.0, "k2": 9.0, "damp": 2.6, "grav": 9.8, "drag": 1.0, "quad": 0.50, "flut": 1.0},
        hair_1=(0, 1.36, -0.085),
        hair_2=(0, 1.30, -0.135),
        hair_tip=(0, 1.215, -0.165),
        hair_sim={"k": 70.0, "k2": 30.0, "damp": 4.0, "grav": 9.8, "drag": 2.4, "flut": 0.6},
        crown_1=(0, 1.485, -0.087),
        crown_tip=(0, 1.537, -0.140),
    )
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = coat_weights(rig, 0.925, 0.665)
    T = Sculpt()
    cloth.body(
        T,
        [
            (0.915, 0.122, 0.104, 0.102),
            (0.955, 0.114, 0.098, 0.098),
            (1.005, 0.142, 0.118, 0.120),
            (1.075, 0.152, 0.118, 0.124),
            (1.135, 0.152, 0.102, 0.118),
            (1.185, 0.106, 0.078, 0.092),
            (1.225, 0.062, 0.054, 0.062),
        ],
        [(0.972, 1.030, 1, 0.0065)],
        RUSTC,
        gw,
        14,
        2,
        0.0035,
    )
    # jacket skirt: broad planes with narrow returns, the front edge overlapped, hem and front edge turned
    K = Sculpt()
    turned_coat(
        K,
        gw,
        0.965,
        polar([(0, 0.106), (90, 0.120), (180, 0.104), (270, 0.120)]),
        polar([(0, 0.654), (90, 0.662), (180, 0.648), (270, 0.662)]),
        polar([(0, 0.17), (90, 0.208), (180, 0.181), (270, 0.208)]),
        RUSTC,
        dk(CREAM_D, 0.32),
        0.004,
        CREAM,
    )
    KC, TC = Cast(K), Cast(T)
    cloth.pocket(S, KC, 45, 0.806, (0.073, 0.097), dk(RUSTC, 0.027), 0.38, gw, button=RUSTC, th=0.005)
    for a in (0, 1):
        p, _n, w = TC.ring(1, 1.054 - 0.049 * a, 0.007)
        S.block(p, (0.013, 0.013, 0.006), lt(RUSTC, 0.28), None, 0.004, w=w)
    strap(S, TC, line((4, 1.085), (4, 0.985), 6), 0.012, 0.004, warm(RUSTC, 0.05), 0.003, edge=lt(RUSTC, 0.22))
    for s in (1, -1):  # yoke seams over the chest and the shoulder blades
        cloth.seam(S, TC, [(s * 24, 1.118), (s * 44, 1.112), (s * 66, 1.118)], RUSTC, 0.007)
        cloth.seam(S, TC, [(s * 112, 1.120), (s * 140, 1.108), (s * 172, 1.102)], RUSTC, 0.007)
    belt(S, TC, 0.955, 0.064, STRAP, PEWTER, 0.064, 6)
    harness(S, TC, [(59, 1.155), (49, 1.119), (45, 1.045), (49, 0.98)], 0.035, 0.041, 1.105)
    hip_bag(S, KC, -43, 0.813, (0.121, 0.141, 0.045), 0.943, gusset=True)
    for sign in (-1, 1):
        cloth.seam(S, KC, line((sign * 11, 0.921), (sign * 9, 0.708), 6), RUSTC, 0.0055)
        cloth.stitches(S, KC, [(sign * a, 0.715) for a in range(5, 90, 9)], lt(RUSTC, 0.23), gap=0.015)
    S.add(T)
    S.add(K)
    # pack with the bedroll slung under it
    bw = {"spine": 0.46, "chest": 0.54}
    field_pack(S, (0, 1.000, -0.151), (0.213, 0.189, 0.112), OLIVE, CREAM, bw)
    soft.bedroll(S, (0, 0.843, -0.177), 0.064, 0.120, ROLL, STRAP, bw)
    gathered_trousers(
        S,
        rig,
        [
            (0.75, 0.081, 0.090),
            (0.598, 0.086, 0.098),
            (0.528, 0.076, 0.081),
            (0.468, 0.079, 0.086),
            (0.414, 0.097, 0.098, 0, 0.5),
            (0.352, 0.068, 0.073),
            (0.299, 0.051, 0.056),
        ],
        SLATEC,
        (0.658, 0.90, 0.118, 0.096, 0.098),
        KC,
        gathered=True,
    )
    field_boot(S, rig, 0.276, 0.062, 0.113, CREAM, 0.073, 0.030)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.034, 0.034, 0.044),
                    (0.004, 0.060, 0.068),
                    (0.070, 0.062, 0.070),
                    (0.135, 0.062, 0.067),
                    (0.168, 0.069, 0.079),
                    (0.200, 0.064, 0.072),
                    (0.255, 0.077, 0.080),
                    (0.298, 0.060, 0.065),
                    (0.312, 0.056, 0.062),
                ],
                [],
                RUSTC,
                8,
                6,
                0.0045,
            )
            soft.cuff(m, arm_w(rig), 0.296, 0.361, 0.072, 0.076, CREAM)
            start = m.mark()
            cloth.glove(m, rig, 1.105, SLATEC_D, flare=0.043, long=0.070)
            for v in m.v[start:]:
                v[0] *= 1.18
                v[2] *= 1.06

        S.add(arm_part(rig, k, arm))
    cw = {"chest": 0.84, "neck": 0.16}
    collar(S, 1.232, 0.094, 0.117, RUSTC, CREAM, dk(SLATEC, 0.165), cw, turned=True)
    soft.hood(
        S,
        [
            (0.078, 1.211, 0.027, 1.235, -0.063),
            (0.115, 1.199, 0.014, 1.249, -0.115),
            (0.116, 1.170, -0.003, 1.216, -0.153),
            (0.114, 1.143, -0.045, 1.176, -0.160),
            (0.069, 1.125, -0.083, 1.112, -0.169),
            (0.012, 1.106, -0.096, 1.055, -0.167),
        ],
        RUSTC,
        cw,
    )
    hd, o, H = portrait.head(S, rig, "scout", neck=0.045)
    portrait.bob(S, hd, o, H)
    # A running stitch binds the hood cord to the left side of the pack.
    cord = [np.array(q) for q in sc]
    S.pole(
        cord,
        [0.010, 0.010, 0.009, 0.009, 0.007],
        SLATEC,
        6,
        lambda v: {"scarf_" + str(min(4, 1 + np.argmin([np.linalg.norm(v - q) for q in cord]))): 1.0},
    )
    st = {"glider": 1, "stance": {"h.y": -0.016}, "gait": {"run": {"arm": (2, 48)}, "sprint": {"lean": 18}}, "gaze": 2}
    return rig, S, st


def tracker():
    sc = [
        (-0.08, 1.431, -0.095),
        (-0.091, 1.382, -0.138),
        (-0.098, 1.319, -0.149),
        (-0.104, 1.238, -0.152),
        (-0.107, 1.154, -0.148),
    ]
    d = dims(
        0.085,
        0.400,
        0.430,
        0.084,
        1.005,
        1.165,
        1.420,
        1.492,
        0.158,
        1.355,
        0.252,
        0.232,
        12,
        (-0.062, 0.080, 0.166, 0.011),
        (0, 1.185, -0.115),
        sc,
        1.075,
        0.375,
        0.285,
        0.135,
        coat_open=1,
        hand_s=1.04,
        calm=0.30,
        scarf_sim={"k": 7.0, "k2": 5.0, "damp": 2.6, "grav": 9.8, "drag": 0.9, "quad": 0.30, "flut": 1.1},
        hair_1=(0, 1.62, -0.10),
        hair_2=(0, 1.57, -0.14),
        hair_tip=(0, 1.51, -0.155),
    )
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = coat_weights(rig, 1.045, 0.375)
    T = Sculpt()
    cloth.body(
        T,
        [
            (1.03, 0.120, 0.096, 0.098),
            (1.075, 0.112, 0.090, 0.093),
            (1.13, 0.138, 0.110, 0.113),
            (1.23, 0.156, 0.114, 0.120),
            (1.315, 0.162, 0.100, 0.112),
            (1.385, 0.116, 0.076, 0.090),
            (1.44, 0.060, 0.054, 0.060),
        ],
        [(1.095, 1.150, 1, 0.006)],
        TEALC,
        gw,
        14,
        3,
        0.0035,
    )
    hem = polar(
        [
            (12, 0.586),
            (40, 0.466),
            (90, 0.373),
            (140, 0.362),
            (172, 0.365),
            (180, 0.400),
            (188, 0.365),
            (220, 0.362),
            (270, 0.373),
            (320, 0.466),
            (348, 0.586),
        ]
    )
    K = eli_coat(
        rig,
        S,
        gw,
        1.078,
        hem,
        polar(
            [
                (12, 0.195),
                (50, 0.262),
                (90, 0.274),
                (140, 0.288),
                (180, 0.268),
                (220, 0.288),
                (270, 0.274),
                (310, 0.262),
                (348, 0.195),
            ]
        ),
        polar([(0, 0.098), (90, 0.118), (180, 0.096), (270, 0.118)]),
        [15, 36, 46, 72, 82, 108, 118, 146, 156, 180, 204, 214, 242, 252, 278, 288, 314, 324, 345],
        TEALC,
        CREAM,
        band=0.032,
        fold=0.014,
        lining=lin("#4C3B35"),
    )
    KC, TC = Cast(K), Cast(T)
    # brown tunic under the coat, seen down the whole front
    S.sheet(
        skirt(1.075, 0.090, 0.694, 0.143, range(-66, 67, 22), 4, 0.009, 6),
        lambda i, j: (warm if (i + j) % 2 else cool)(BARK, 0.05),
        0.009,
        w=garment_w(rig, 1.045, 0.60),
        edge=lt(BARK, 0.25),
    )
    S.sheet(
        np.array([[TC.ring(p, y, 0.006)[0] for p in (-17, -6, 6, 17)] for y in (1.36, 1.30, 1.20, 1.09)]),
        BARK,
        0.006,
        ref=(0, 1.2, 0),
        w=torso_w(rig),
    )
    for y in (1.265, 1.205, 1.145):
        p, _n, w = TC.ring(0, y, 0.012)
        S.block(p, (0.013, 0.013, 0.007), OLDBRASS, None, 0.004, w=w)
    lw = lambda p: nw(("chest", 0.85), ("neck", 0.15)) if p[1] > 1.2 else torso_w(rig)(p)
    cloth.lapels(
        S,
        TC,
        [
            (120, 1.430, 0.072, 112, 1.392, 0.008),
            (74, 1.412, 0.070, 72, 1.363, 0.006),
            (40, 1.385, None, 52, 1.325, 0.017),
            (22, 1.290, None, 37, 1.225, 0.015),
            (15, 1.155, None, 22, 1.125, 0.011),
        ],
        TEALC,
        CREAM_D,
        lw,
        0.010,
    )
    cloth.seam(S, KC, line((180, 1.03), (180, 0.45), 9), TEALC, 0.008)
    cloth.seam(S, TC, line((180, 1.34), (180, 1.10), 5), TEALC, 0.008)
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 94, 1.03), (s * 98, 0.42), 9), TEALC, 0.007)
    soft.girdle(S, TC, 1.075, 0.061, STRAP, PEWTER, 0.070, 7)
    # strap from the left shoulder down to the map bag on the right hip, both sides
    strap(
        S,
        TC,
        [(46, 1.355), (32, 1.30), (12, 1.235), (-14, 1.17), (-42, 1.115), (-66, 1.085)],
        0.041,
        0.010,
        HIDE,
        0.025,
        edge=lt(HIDE, 0.22),
    )
    strap(
        S,
        TC,
        [(136, 1.355), (150, 1.30), (170, 1.235), (-168, 1.17), (-142, 1.115), (-116, 1.085)],
        0.030,
        0.009,
        HIDE,
        0.009,
        edge=lt(HIDE, 0.22),
    )
    cloth.buckle(S, TC, 24, 1.272, 0.036, OLDBRASS, None, 0.028)
    hw = {"hips": 0.74, "coat_r_1": 0.14, "coat_b_1": 0.12}
    cloth.satchel(S, KC, -152, 0.940, (0.270, 0.207, 0.086), OLIVE, hw, 0.009, -10, flap=0.60, straps=2)
    c, _n, _ = KC.ring(-142, 0.985)
    for i, (dx, dz, l, a) in enumerate(
        ((-0.060, -0.030, 0.200, 26), (-0.028, -0.040, 0.221, 12), (-0.088, -0.010, 0.165, 38))
    ):
        t = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), -0.12])
        b = c + [dx, -0.03, dz]
        map_tube(S, b, b + t * l, 0.0175, hw, n=7)
    hip_bag(S, KC, -38, 0.854, (0.135, 0.19, 0.064), 1.054)
    c, _n, _ = KC.ring(-37, 0.958)
    for dx, a in ((0.0, 16), (0.034, 3)):
        t = xf.unit(np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0.18]))
        map_tube(
            S,
            c + [-0.012 + dx, -0.02, 0.024],
            c + [-0.012 + dx, -0.02, 0.024] + t * 0.148,
            0.026,
            {"hips": 0.8, "coat_r_1": 0.2},
            col=lin("#FFEACA"),
            n=7,
        )
    S.add(T)
    S.add(K)
    cloth.trousers(
        S,
        rig,
        [
            (0.92, 0.086, 0.089),
            (0.78, 0.088, 0.093),
            (0.64, 0.083, 0.089),
            (0.555, 0.090, 0.097),
            (0.495, 0.081, 0.089),
            (0.430, 0.096, 0.105),
            (0.375, 0.083, 0.090),
            (0.335, 0.056, 0.062),
            (0.305, 0.046, 0.052),
        ],
        [],
        BARK,
        (0.76, 1.04, 0.114, 0.090, 0.094),
        KC,
        cool(TEALC, 0.1),
        8,
        6,
        0.0045,
    )
    field_boot(S, rig, 0.272, 0.063, 0.123, CREAM_D, 0.062, 0.032, 4)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.049, 0.036, 0.041),
                    (0.006, 0.064, 0.068),
                    (0.09, 0.070, 0.076),
                    (0.175, 0.060, 0.066),
                    (0.22, 0.069, 0.076),
                    (0.258, 0.060, 0.067),
                    (0.325, 0.066, 0.071),
                    (0.380, 0.059, 0.065),
                    (0.398, 0.050, 0.056),
                ],
                [],
                TEALC,
                8,
                7,
                0.0045,
            )
            # storm flap over the shoulder
            rg = [
                oval(-y, a, a * 1.12, a * 1.12, 8, ph=0.5)
                for y, a in (
                    (-0.023, 0.046),
                    (-0.003, 0.065),
                    (0.047, 0.079),
                    (0.089, 0.080),
                    (0.094, 0.079),
                    (0.084, 0.038),
                )
            ]
            for q in (3, 4, 5):
                rg[q][:, 1] += rg[q][:, 0] * 0.27 - 0.008
            m.shell(
                rg,
                [lt(TEALC, 0.06), warm(TEALC, 0.05), cool(TEALC, 0.03), lt(TEALC, 0.22), dk(TEALC, 0.5)],
                lambda p: nw(("shoulder_l", 0.45), ("upper_arm_l", 0.55)),
                cap1=True,
                capcol=dk(TEALC, 0.3),
            )
            soft.cuff(m, arm_w(rig), 0.364, 0.458, 0.075, 0.078, CREAM)
            cloth.glove(m, rig, 1.06, MITT, cuffcol=lt(MITT, 0.06), flare=0.041, long=0.080)

        S.add(arm_part(rig, k, arm))
    nk = {"chest": 0.70, "neck": 0.30}
    cowl(
        S,
        SCARF,
        [
            (1.312, 0.086, 0.102),
            (1.369, 0.128, 0.130),
            (1.427, 0.110, 0.117),
            (1.45, 0.095, 0.102),
            (1.44, 0.044, 0.051),
        ],
        nk,
    )
    wrap(S, SCARF, 1.359, 0.146, 0.146, 0.082, 0.13, nk, 0.030)
    wrap(S, lt(SCARF, 0.08), 1.405, 0.127, 0.124, 0.064, -0.12, nk, 0.026)
    # Short end tucked under the outer fold
    fg = np.array(
        [
            [TC.ring(p, y, l + (0.010 if q_ == 1 else 0) * (1 if i % 2 else -0.6))[0] for q_, p in enumerate(q)]
            for i, (y, q, l) in enumerate(
                (
                    (1.40, (-2, 11, 24), 0.032),
                    (1.33, (-3, 11, 25), 0.038),
                    (1.24, (-5, 10, 26), 0.034),
                    (1.195, (-6, 10, 26), 0.038),
                    (1.160, (-6, 9, 25), 0.048),
                )
            )
        ]
    )
    fwt = lambda p: nw(("chest", float(xf.sm(1.08, 1.22, p[1]))), ("spine", 1 - float(xf.sm(1.08, 1.22, p[1]))))
    FE = Sculpt()
    fg = fg[:, ::-1] * [-1.12, 1, 1] + [-0.025, 0, 0]
    FE.sheet(
        fg,
        lambda i, j: (warm if (i + j) % 2 else cool)(SCARF, 0.08),
        0.012,
        ref=(0, 1.2, 0),
        w=fwt,
        top=True,
        edge=lt(SCARF, 0.22),
    )
    S.add(FE)
    tail(S, d, (0.078, 0.094, 0.102), SCARF, 0.013, fringe=0, fold=0.005, col2=dk(SCARF, 0.08))
    hd, o, H = heads.player_head(S, rig, "tracker")
    mark = S.mark()
    hair.eli(S, hd, o, H, col=lin("#413238"))
    for v in S.v[mark:]:
        _x, y, z = (v - o) / H
        if z < 0.12 and y > 0.71:
            v[1] -= H * 0.04 * xf.sm(0.91, 1.20, y)
        if z < 0.15:
            v[1] += H * max(0, 0.52 - y) * 0.25
            v[0] *= 1 + 0.10 * max(0, 1 - abs(y - 0.58) * 3) - 0.13 * xf.sm(0.8, 1.05, y)
            v[2] += H * max(0, -z - 0.4) * 0.12
    st = {
        "glider": 1,
        "stance": {"h.y": -0.006, "aB.abd": 8, "head.pitch": 0},
        "gait": {
            "walk": {"roll": 3.5, "arm": (0, 28), "bob": 0.024},
            "run": {"arm": (2, 44), "lean": 9},
            "sprint": {"lean": 16, "arm": (4, 60)},
        },
    }
    return rig, S, st


# ================================================================== BODEN, mechanic
def wrench(mesh, *args):
    """Remove the two internal walls where the mirrored jaws of each wrench meet."""
    start = len(mesh.f)
    spanner(mesh, *args)
    exterior = {}
    for face in mesh.f[start:]:
        key = tuple(sorted(tuple(mesh.v[i]) for i in face[0]))
        if key in exterior:
            del exterior[key]
        else:
            exterior[key] = face
    mesh.f[start:] = exterior.values()


def courier():
    # the spanner on the pack swings from the scarf chain
    sc = [(0, 0.970 - 0.045 * i, -0.342 - 0.002 * i) for i in range(5)]
    d = dims(
        0.095,
        0.390,
        0.425,
        0.118,
        1.000,
        1.165,
        1.430,
        1.500,
        0.228,
        1.340,
        0.262,
        0.242,
        16,
        (-0.074, 0.096, 0.183, 0.012),
        (0, 1.235, -0.115),
        sc,
        1.045,
        0.660,
        0.27,
        0.18,
        calm=0.30,
        scarf_sim={"k": 26.0, "k2": 60.0, "damp": 5.0, "grav": 9.8, "drag": 0.8, "flut": 0.15},
        grip=0.085,
        hand_s=1.46,
    )
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = coat_weights(rig, 1.01, 0.66)
    T = Sculpt()
    cloth.body(
        T,
        [
            (0.995, 0.186, 0.152, 0.150),
            (1.045, 0.178, 0.146, 0.146),
            (1.11, 0.214, 0.176, 0.170),
            (1.21, 0.252, 0.186, 0.186),
            (1.30, 0.256, 0.164, 0.176),
            (1.375, 0.194, 0.118, 0.138),
            (1.435, 0.096, 0.078, 0.086),
        ],
        [(1.072, 1.140, 1, 0.009)],
        GOLD,
        gw,
        14,
        4,
        0.005,
    )
    K = Sculpt()
    turned_coat(
        K,
        gw,
        1.055,
        polar([(0, 0.150), (90, 0.182), (180, 0.150), (270, 0.182)]),
        polar([(0, 0.680), (90, 0.670), (180, 0.658), (270, 0.670)]),
        polar([(0, 0.214), (90, 0.283), (180, 0.231), (270, 0.283)]),
        GOLD,
        dk(GOLD, 0.44),
        0.022,
    )
    KC, TC = Cast(K), Cast(T)
    strap(S, TC, line((2, 1.265), (2, 1.07), 6), 0.022, 0.006, warm(GOLD, 0.05), 0.002, edge=lt(GOLD, 0.2))
    for s in (1, -1):
        cloth.seam(S, TC, [(s * 104, 1.330), (s * 135, 1.312), (s * 172, 1.305)], GOLD, 0.008)
        cloth.seam(S, KC, line((s * 96, 1.02), (s * 98, 0.69), 6), GOLD, 0.008)
    soft.girdle(S, TC, 1.045, 0.079, STRAP, PEWTER, 0.082, 6, 0.010)
    harness(S, TC, [(58, 1.36), (47, 1.289), (43, 1.18), (49, 1.082)], 0.052, 0.067, 1.229)
    hip_bag(S, KC, -37, 0.863, (0.177, 0.179, 0.067), 1.017)
    p, n, _w = KC.ring(-37, 1.03)
    wrench(S, p + n * 0.045 + [0, 0.081, 0], 0.24, {"hips": 0.82, "spine": 0.18}, PEWTER, xf.ry(-37) @ xf.rz(6))
    cloth.satchel(
        S, KC, 128, 0.940, (0.118, 0.100, 0.056), HIDE_D, {"hips": 0.82, "coat_l_1": 0.10, "coat_b_1": 0.08}, 0.008, -3
    )
    S.add(T)
    S.add(K)
    # the pack: grey roll on top, olive bag, a big spanner hung from it
    field_pack(S, (0, 1.116, -0.226), (0.355, 0.313, 0.162), OLIVE_D, CREAM_D, BACK)
    soft.bedroll(S, (0, 1.274, -0.303), 0.082, 0.182, ROLL, STRAP, BACK)
    S.pole(
        [(0, 1.051, -0.288), (0, 1.007, -0.318), (0, 0.982, -0.329), (0, 0.933, -0.345)],
        [0.015] * 4,
        STRAP,
        6,
        lambda p: BACK if p[1] > 0.99 else {"scarf_1": 1.0},
    )
    wrench(S, (0, 0.965, -0.343), 0.210, {"scarf_1": 1.0}, lt(PEWTER, 0.10))
    # Work trousers with a full knee
    gathered_trousers(
        S,
        rig,
        [
            (0.92, 0.109, 0.123),
            (0.79, 0.12, 0.128),
            (0.673, 0.111, 0.117),
            (0.565, 0.122, 0.129),
            (0.496, 0.101, 0.110),
            (0.438, 0.126, 0.134, 0, 0.5),
            (0.345, 0.103, 0.112),
            (0.296, 0.078, 0.082),
        ],
        NIGHT,
        (0.74, 1.02, 0.184, 0.138, 0.142),
        KC,
    )
    field_boot(S, rig, 0.286, 0.089, 0.129, CREAM_D, 0.093, 0.037)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.050, 0.042, 0.054),
                    (-0.014, 0.078, 0.090),
                    (0.060, 0.098, 0.108),
                    (0.125, 0.092, 0.101),
                    (0.175, 0.102, 0.111),
                    (0.225, 0.091, 0.097),
                    (0.265, 0.084, 0.089),
                    (0.290, 0.070, 0.076),
                ],
                [],
                GOLD,
                9,
                8,
                0.006,
            )
            soft.cuff(m, arm_w(rig), 0.233, 0.336, 0.101, 0.105, lt(GOLD, 0.06), 0.022, 9)
            # dark knitted sleeve with ribs, a strapped gauntlet, huge work gloves
            m.shell(
                [
                    oval(-y, r, r * 1.05, r * 1.05, 10, ph=0.5 * (i % 2))
                    for i, (y, r) in enumerate(
                        ((0.290, 0.062), (0.330, 0.072), (0.365, 0.067), (0.400, 0.072), (0.430, 0.062))
                    )
                ],
                lambda i, j: (warm if (i + j) % 2 else cool)(NIGHT_D, 0.06),
                arm_w(rig),
            )
            soft.cuff(m, arm_w(rig), 0.389, 0.464, 0.072, 0.076, SLATEC, 0.012, 9)
            # Sleeve patch, carried by the upper arm
            m.block((0.094, -0.104, 0), (0.020, 0.107, 0.091), dk(GOLD, 0.08), None, 0.005, w={"upper_arm_l": 1.0})
            m.block((0.104, -0.070, 0), (0.014, 0.032, 0.094), lt(GOLD, 0.075), None, 0.003, w={"upper_arm_l": 1.0})
            cloth.glove(m, rig, 1.49, MITT, cuffcol=lt(MITT, 0.05), flare=0.040, long=0.040)

        S.add(arm_part(rig, k, arm))
    cw = {"chest": 0.84, "neck": 0.16}
    collar(S, 1.445, 0.154, 0.191, GOLD, lt(GOLD, 0.12), SLATEC, cw)
    soft.hood(
        S,
        [
            (0.122, 1.455, 0.03, 1.47, -0.09),
            (0.190, 1.464, 0.043, 1.486, -0.132),
            (0.225, 1.427, 0.016, 1.448, -0.202),
            (0.205, 1.383, -0.027, 1.404, -0.235),
            (0.164, 1.357, -0.105, 1.37, -0.225),
            (0.03, 1.320, -0.151, 1.337, -0.212),
        ],
        GOLD,
        cw,
    )
    hd, o, H = heads.player_head(S, rig, "courier", neck=0.076)
    mark = S.mark()
    hair.boden(S, hd, o, H, col=lin("#4F3A31"), grey=lin("#6D5950"))
    for v in S.v[mark:]:
        x, y, z = (v - o) / H
        if z < 0:
            v[2] += H * 0.10 * z * xf.sm(0.21, 0.72, y)
        if y < 0.12 and z > 0:
            v[0] *= 1 + 0.17 * xf.sm(0.12, -0.115, y)
            v[1] -= H * 0.045 * xf.sm(0.12, -0.02, y) * xf.sm(0.032, 0.21, abs(x))
    st = {
        "glider": 1,
        "heavy": 1.0,
        "leg_r": 0.08,
        "stance": {"fB.x": 0.07, "aB.abd": 19, "h.y": -0.014, "aB.twist": 4},
        "gait": {
            "walk": {"sway": 0.055, "roll": 5, "abd": 21, "arm": (3, 22), "track": 0.25, "bob": 0.03, "hcross": 2},
            "run": {
                "abd": 24,
                "roll": 6,
                "sway": 0.04,
                "track": 0.35,
                "arm": (6, 34),
                "hcross": 6,
                "lean": 10,
                "elbow": (66, 20),
            },
            "sprint": {
                "abd": 24,
                "roll": 6,
                "sway": 0.03,
                "track": 0.4,
                "arm": (8, 48),
                "hcross": 8,
                "lean": 17,
                "elbow": (74, 22),
            },
        },
        "aim": {"gun.x": -0.3, "gun.z": 0.9, "gun.y": 0.2},
    }
    return rig, S, st


# ================================================================== SILVA, guide
def ranger():
    # one end of the shawl is thrown back over the left shoulder
    sc = [
        (0.068, 1.470, -0.080),
        (0.085, 1.415, -0.128),
        (0.10, 1.363, -0.141),
        (0.126, 1.321, -0.148),
        (0.139, 1.276, -0.153),
    ]
    d = dims(
        0.085,
        0.415,
        0.440,
        0.082,
        1.030,
        1.190,
        1.445,
        1.515,
        0.146,
        1.375,
        0.250,
        0.232,
        12,
        (-0.060, 0.078, 0.160, 0.010),
        (0, 1.215, -0.115),
        sc,
        1.115,
        0.385,
        0.275,
        0.140,
        coat_open=1,
        calm=0.40,
        scarf_sim={"k": 9.0, "k2": 6.0, "damp": 2.6, "grav": 9.8, "drag": 0.9, "quad": 0.26, "flut": 1.0},
        hair_1=(-0.030, 1.545, -0.118),
        hair_2=(-0.122, 1.505, -0.020),
        hair_3=(-0.125, 1.405, 0.173),
        hair_4=(-0.107, 1.287, 0.203),
        hair_tip=(-0.099, 1.142, 0.211),
        hair_sim={
            "k": 260.0,
            "k2": 120.0,
            "damp": 26.0,
            "grav": 3.0,
            "drag": 0.4,
            "quad": 0.10,
            "flut": 0.3,
            "r": 0.13,
            "lean": "chest",
        },
    )
    rig = Human(d)
    S = Sculpt()
    S.people = True
    COAT = lin("#AD9C84")
    gw = coat_weights(rig, 1.085, 0.385)
    T = Sculpt()
    cloth.body(
        T,
        [
            (1.065, 0.114, 0.094, 0.096),
            (1.115, 0.106, 0.088, 0.091),
            (1.165, 0.130, 0.104, 0.108),
            (1.26, 0.142, 0.112, 0.114),
            (1.34, 0.148, 0.096, 0.108),
            (1.40, 0.106, 0.072, 0.086),
            (1.46, 0.056, 0.050, 0.056),
        ],
        [(1.136, 1.190, 1, 0.006)],
        COAT,
        gw,
        14,
        5,
        0.0035,
    )
    # wraps over to one side: the front opens only below the hip, and hangs longer at the sides
    hem = polar(
        [
            (6, 0.522),
            (30, 0.430),
            (60, 0.385),
            (90, 0.370),
            (140, 0.385),
            (180, 0.395),
            (220, 0.385),
            (270, 0.370),
            (300, 0.385),
            (330, 0.430),
            (354, 0.466),
        ]
    )
    K = eli_coat(
        rig,
        S,
        gw,
        1.118,
        hem,
        polar(
            [
                (6, 0.207),
                (40, 0.264),
                (70, 0.268),
                (90, 0.280),
                (140, 0.270),
                (180, 0.250),
                (220, 0.270),
                (270, 0.280),
                (290, 0.268),
                (320, 0.264),
                (354, 0.207),
            ]
        ),
        polar([(0, 0.102), (90, 0.114), (180, 0.094), (270, 0.110)]),
        [10, 30, 40, 66, 76, 102, 112, 138, 148, 172, 188, 212, 222, 248, 258, 284, 294, 320, 330, 350],
        COAT,
        COAT,
        band=0.034,
        fold=0.014,
        lining=lin("#5E4A42"),
    )
    KC, TC = Cast(K), Cast(T)
    S.sheet(
        skirt(1.112, 0.088, 0.621, 0.152, range(-60, 61, 20), 4, 0.008, 6),
        lin("#927668"),
        0.008,
        w=garment_w(rig, 1.085, 0.58),
    )
    cloth.seam(S, KC, line((180, 1.06), (180, 0.43), 9), COAT, 0.008)
    for s in (1, -1):
        cloth.seam(S, KC, line((s * 82, 1.05), (s * 86, 0.42), 9), COAT, 0.007)
        cloth.stitches(S, KC, line((s * 14.5, 1.03), (s * 12.5, 0.55), 10), lt(COAT, 0.28))
    strap(S, TC, [(18, 1.335), (12, 1.25), (6, 1.150)], 0.012, 0.004, cool(COAT, 0.12), 0.002, edge=lt(COAT, 0.2))
    for y, a in ((1.215, 14), (1.165, 11)):
        p, _n, w = TC.ring(a + 5, y, 0.008)
        S.block(p, (0.014, 0.014, 0.007), HIDE_D, None, 0.004, w=w)
    # broad belt wound twice, its end hanging at the right
    strap(
        S, TC, [(a, 1.128) for a in range(0, 360, 24)], 0.030, 0.009, HIDE_D, 0.006, closed=True, edge=lt(HIDE_D, 0.2)
    )
    strap(S, TC, [(a, 1.098) for a in range(0, 360, 24)], 0.030, 0.012, STRAP, 0.007, closed=True, edge=lt(STRAP, 0.2))
    cloth.buckle(S, TC, 9, 1.113, 0.046, OLDBRASS, {"hips": 0.5, "spine": 0.5}, 0.024, 1.15)
    strap(S, KC, line((-22, 1.085), (-42, 0.696), 7), 0.028, 0.006, STRAP, 0.014, edge=lt(STRAP, 0.2))
    hip_bag(S, KC, -40, 0.957, (0.153, 0.179, 0.059), 1.083)
    strap(
        S,
        TC,
        [(-132, 1.36), (-150, 1.30), (-172, 1.235), (166, 1.175), (146, 1.135)],
        0.026,
        0.007,
        STRAP,
        0.009,
        edge=lt(STRAP, 0.18),
    )
    cloth.satchel(
        S,
        KC,
        -146,
        0.950,
        (0.218, 0.216, 0.080),
        OLIVE,
        {"hips": 0.76, "coat_r_1": 0.10, "coat_b_1": 0.14},
        0.012,
        -3,
        flap=0.55,
        straps=2,
    )
    cloth.satchel(
        S, KC, 142, 0.975, (0.095, 0.110, 0.050), HIDE, {"hips": 0.82, "coat_l_1": 0.08, "coat_b_1": 0.10}, 0.008, -3
    )
    S.add(T)
    S.add(K)
    # cream shoulder cape, plum shawl wound over it
    ph = [i * 360 / 14 for i in range(14)]
    cy = polar(
        [(0, 1.275), (40, 1.245), (90, 1.225), (140, 1.231), (180, 1.262), (220, 1.235), (270, 1.225), (320, 1.245)]
    )
    cg = np.zeros((4, 14, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(
            ((1.400, 0.100, 0.080), (1.360, 0.146, 0.102), (1.310, 0.181, 0.125), (None, 0.260, 0.176))
        ):
            f = 0.002 * (1 if j % 2 else -1) * i
            cg[i, j] = [
                math.sin(r) * (rx + f),
                cy(a) + 0.006 * (j % 2) if y is None else y,
                math.cos(r) * (rz + f) - 0.012,
            ]
    C = Sculpt()
    C.sheet(
        cg,
        lambda i, j: (warm if (i + j) % 2 else cool)(lt(COAT, 0.05), 0.05),
        0.013,
        closed=True,
        inner=lin("#5E4A42"),
        w=cape_w(rig, 1.37, 0.62),
    )
    CC = Cast(C)
    cloth.stitches(S, CC, [(a, cy(a) + 0.020) for a in range(100, 262, 12)], cool(COAT, 0.30), lift=0.003)
    S.add(C)
    sw = cape_w(rig, 1.40, 0.56)
    cowl(
        S,
        PLUMC,
        [
            (1.252, 0.199, 0.138),
            (1.298, 0.236, 0.161),
            (1.35, 0.214, 0.158),
            (1.407, 0.156, 0.135),
            (1.452, 0.116, 0.111),
            (1.453, 0.047, 0.046),
        ],
        sw,
    )
    wrap(S, PLUMC, 1.267, 0.264, 0.184, 0.109, -0.095, sw, 0.003)
    wrap(S, lt(PLUMC, 0.07), 1.329, 0.236, 0.177, 0.105, 0.115, sw, 0.023)
    wrap(S, PLUMC, 1.392, 0.177, 0.151, 0.078, -0.12, sw, 0.017)
    # Asymmetric silk facing, folded diagonally under the shawl
    fp = [
        (0.050, 1.40, 0.139),
        (0.062, 1.31, 0.145),
        (0.070, 1.20, 0.141),
        (0.078, 1.09, 0.136),
        (0.086, 0.99, 0.150),
        (0.092, 0.915, 0.159),
    ]
    fw = [0.080, 0.092, 0.088, 0.092, 0.096, 0.100]
    fg = np.array(
        [
            [
                np.array(p)
                + [u * wd, -abs(u) * 0.010, -0.020 * abs(u) + (0.008 if i % 2 else -0.005) * (1 if u else -1)]
                for u in (-0.5, 0, 0.5)
            ]
            for i, (p, wd) in enumerate(zip(fp, fw))
        ]
    )
    fwt = lambda p: nw(
        ("chest", float(xf.sm(1.16, 1.30, p[1]))),
        ("spine", (1 - float(xf.sm(1.16, 1.30, p[1]))) * float(xf.sm(1.02, 1.12, p[1]))),
        ("hips", 1 - float(xf.sm(1.02, 1.12, p[1]))),
    )
    fg[-1, :, 1] += [0.035, 0.004, -0.023]
    FE = Sculpt()
    FE.sheet(
        fg,
        lambda i, j: (warm if (i + j) % 2 else cool)(PLUMC, 0.08),
        0.012,
        ref=(0, 1.2, 0),
        top=True,
        w=fwt,
        edge=lt(PLUMC, 0.22),
    )
    S.add(FE)
    tail(S, d, (0.060, 0.095, 0.094), PLUMC, 0.012, fringe=0, fold=0.008, col2=lt(PLUMC, 0.10))
    cloth.trousers(
        S,
        rig,
        [
            (0.94, 0.082, 0.083, 0),
            (0.80, 0.086, 0.092),
            (0.66, 0.082, 0.088),
            (0.56, 0.088, 0.094),
            (0.50, 0.080, 0.088),
            (0.440, 0.092, 0.100),
            (0.385, 0.080, 0.088),
            (0.340, 0.052, 0.058),
            (0.300, 0.044, 0.050),
        ],
        [],
        lin("#57463F"),
        (0.78, 1.08, 0.108, 0.088, 0.092),
        KC,
        cool(COAT, 0.12),
        8,
        6,
        0.0045,
    )
    field_boot(S, rig, 0.266, 0.065, 0.120, lin("#634B40"), 0.071, 0.032, 4)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.034, 0.030, 0.040),
                    (0.006, 0.050, 0.058),
                    (0.08, 0.060, 0.068),
                    (0.17, 0.055, 0.062),
                    (0.215, 0.063, 0.072),
                    (0.25, 0.056, 0.064),
                    (0.315, 0.068, 0.075),
                    (0.360, 0.062, 0.067),
                    (0.378, 0.048, 0.054),
                ],
                [],
                COAT,
                8,
                7,
                0.004,
            )
            soft.cuff(m, arm_w(rig), 0.343, 0.428, 0.071, 0.077, lt(COAT, 0.05), 0.015)
            cloth.glove(m, rig, 1.02, MITT, cuffcol=lt(MITT, 0.06), flare=0.040, long=0.085)

        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "ranger", neck=0.044)
    knot = hair.silva(S, hd, o, H, SILVER)
    start = S.mark()
    hair.silva_plait(S, d, knot, SILVER)
    for v in S.v[start:]:
        if v[2] > 0.06:
            v[0] = -0.106 + (v[0] + 0.106) * 1.24
            v[2] += 0.016
    st = {
        "glider": 1,
        "stance": {"h.y": -0.006, "aB.abd": 9, "fB.x": 0.05},
        "gait": {
            "walk": {"arm": (0, 24), "roll": 3, "bob": 0.022, "clean": 1, "lean": 3},
            "run": {"arm": (4, 38), "lean": 8, "clean": 6},
            "sprint": {"lean": 14},
        },
        "cy0": 0,
    }
    return rig, S, st
