"""Field coats adapted from WHITEOUT's 249a889 player patterns for the standalone party."""

import math

import numpy as np
from chars import cloth, hair, heads, xf
from chars.cloth import OLDBRASS, PEWTER, cool, warm
from chars.kit import (
    BACK,
    BARK,
    BOOTC,
    CREAM,
    CREAM_D,
    GOLD,
    GOLD_D,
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
    SCARF_D,
    SILVER,
    SLATEC,
    SLATEC_D,
    STRAP,
    STRAP_D,
    TEALC,
    map_tube,
    spanner,
)
from chars.parts import arm_part, arm_w, cape_w, garment_w, polar, skirt, torso_w
from chars.players import dims, eli_coat, line, tail
from chars.rig import Human
from chars.sculpt import (
    Cast,
    Sculpt,
    dk,
    lin,
    lt,
    mountain,
    nw,
    oval,
    rnd,
    strap,
    stroke,
)


def scout():
    # the loose end of her neck cloth lies over the left shoulder, beside the pack
    sc = [
        (0.085, 1.215, -0.085),
        (0.118, 1.150, -0.150),
        (0.138, 1.065, -0.180),
        (0.150, 0.975, -0.196),
        (0.158, 0.885, -0.205),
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
        (-0.060, 0.076, 0.142, 0.020),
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
        crown_1=(0, 1.525, -0.035),
        crown_tip=(0, 1.605, -0.055),
    )
    rig = Human(d)
    S = Sculpt()
    S.people = True
    gw = garment_w(rig, 0.925, 0.665)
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
    ph = cloth.pleats(9, 0.30, 6, 360, 4)
    K = Sculpt()
    hemy = polar([(0, 0.668), (60, 0.660), (90, 0.655), (180, 0.648), (270, 0.655), (310, 0.664)])
    # Sew the facing into the coat so both edges deform with the same weights.
    panel = skirt(
        0.965,
        polar([(0, 0.106), (90, 0.120), (180, 0.104), (270, 0.120)]),
        hemy,
        polar([(0, 0.188), (60, 0.222), (90, 0.234), (140, 0.218), (180, 0.200), (270, 0.234)]),
        ph,
        6,
        0.005,
        4,
    )
    panel[-2] = panel[-1] * 0.74 + panel[-3] * 0.26
    K.sheet(panel, lambda i, j: CREAM if i == 4 else RUSTC, 0.013, inner=dk(CREAM_D, 0.30), closed=True, w=gw)
    KC, TC = Cast(K), Cast(T)
    strap(S, KC, line((2, 0.940), (3, 0.672), 7), 0.012, 0.005, warm(RUSTC, 0.05), 0.002, edge=lt(RUSTC, 0.22))
    for a in (0, 1):
        p, _n, w = TC.ring(3, 1.055 - 0.052 * a, 0.010)
        S.block(p, (0.015, 0.015, 0.007), OLDBRASS, None, 0.004, w=w)
    strap(S, TC, line((10, 1.085), (8, 0.985), 6), 0.012, 0.004, warm(RUSTC, 0.05), 0.002, edge=lt(RUSTC, 0.22))
    for s in (1, -1):  # yoke seams over the chest and the shoulder blades
        cloth.seam(S, TC, [(s * 24, 1.118), (s * 44, 1.112), (s * 66, 1.118)], RUSTC, 0.007)
        cloth.seam(S, TC, [(s * 112, 1.120), (s * 140, 1.108), (s * 172, 1.102)], RUSTC, 0.007)
    # belt with a loose tongue
    strap(S, TC, [(a, 0.955) for a in range(0, 360, 24)], 0.036, 0.010, STRAP, 0.006, closed=True, edge=lt(STRAP, 0.20))
    cloth.buckle(S, TC, 4, 0.955, 0.063, PEWTER, {"hips": 0.5, "spine": 0.5}, 0.020)
    strap(S, KC, [(-9, 0.945), (-12, 0.915), (-14, 0.880)], 0.024, 0.006, STRAP, 0.012, edge=lt(STRAP, 0.2))
    cloth.lapels(
        S,
        TC,
        [
            (140, 1.232, 0.076, 128, 1.196, 0.020),
            (92, 1.232, 0.078, 84, 1.176, 0.020),
            (56, 1.212, 0.080, 56, 1.142, 0.018),
            (30, 1.168, None, 40, 1.098, 0.016),
            (9, 1.092, None, 15, 1.050, 0.014),
        ],
        RUSTC,
        CREAM,
        lambda p: nw(("chest", 0.85), ("neck", 0.15)),
        0.011,
    )
    cloth.braces(S, TC, (53, 1.150), (52, 0.985), 0.035, STRAP, PEWTER, 1.115)
    # bag at the right hip on a strap from the belt
    cloth.satchel(S, KC, -42, 0.838, (0.126, 0.124, 0.056), HIDE, {"hips": 0.82, "coat_r_1": 0.18}, 0.006, 4)
    strap(S, KC, [(-20, 0.945), (-26, 0.915), (-32, 0.885)], 0.016, 0.005, STRAP, 0.010)
    S.add(T)
    S.add(K)
    # pack with the bedroll slung under it
    cloth.pack(S, (0, 1.028, -0.190), (0.210, 0.190, 0.120), OLIVE, lt(OLIVE, 0.05), STRAP, fl=0.46)
    cloth.roll(S, (0, 0.890, -0.182), 0.056, 0.158, ROLL, STRAP, w={"spine": 0.8, "chest": 0.2})
    # trousers that bunch at the knee and balloon over laced boots
    cloth.trousers(
        S,
        rig,
        [
            (0.74, 0.096, 0.099),
            (0.645, 0.091, 0.096),
            (0.545, 0.090, 0.099),
            (0.500, 0.101, 0.111),
            (0.455, 0.089, 0.099),
            (0.405, 0.106, 0.117),
            (0.360, 0.091, 0.099),
            (0.336, 0.062, 0.068),
            (0.320, 0.050, 0.055),
        ],
        [],
        SLATEC,
        (0.60, 0.90, 0.118, 0.096, 0.098),
        KC,
        RUSTC,
        8,
        6,
        0.005,
        outseam=(0.66, 0.40),
    )
    cloth.boots(S, rig, 0.312, 0.056, BOOTC, 0.057, rows=4, cuffcol=CREAM, cuff_h=0.074, cuff_r=0.064, cuff_th=0.018)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.034, 0.034, 0.044),
                    (0.004, 0.060, 0.068),
                    (0.070, 0.075, 0.081),
                    (0.135, 0.066, 0.073),
                    (0.168, 0.074, 0.082),
                    (0.200, 0.064, 0.072),
                    (0.255, 0.086, 0.092),
                    (0.298, 0.077, 0.083),
                    (0.312, 0.056, 0.062),
                ],
                [],
                RUSTC,
                8,
                6,
                0.0045,
            )
            cloth.cuff(m, arm_w(rig), 0.286, 0.355, 0.074, CREAM, 0.016, 8, jit=0.0015)
            cloth.glove(m, rig, 1.06, SLATEC_D, flare=0.043, long=0.070)

        S.add(arm_part(rig, k, arm))
    # neck cloth, hood on the shoulders
    nk = lambda p: nw(("chest", 0.5), ("neck", 0.5))
    S.torus(
        (0, 1.222, 0.000),
        0.066,
        0.064,
        lambda j: 0.024 + 0.005 * (j % 2),
        lambda j, k: (warm if (j + k) % 2 else cool)(SLATEC, 0.07),
        10,
        5,
        xf.rx(8),
        nk,
        1.35,
        3,
        0.003,
    )
    S.torus(
        (0, 1.262, 0.004),
        0.056,
        0.054,
        lambda j: 0.018 + 0.004 * ((j + 1) % 2),
        lambda j, k: (warm if (j + k) % 2 else cool)(SLATEC, 0.07),
        10,
        4,
        xf.rx(-4),
        nk,
        1.25,
        5,
        0.003,
    )
    cloth.hood(S, 1.186, 0.070, 0.154, 0.205, 0.100, RUSTC, CREAM_D, zf=0.092, vee=0.100, puff=1.15, point=0.045)
    tail(S, d, (0.050, 0.072, 0.066), SLATEC, 0.009, fringe=0, side=(1, 0.0, 0.35), fold=0.012, rows=8, col2=SLATEC_D)
    cloth.dust(S, [((0, 0.945, -0.19), (0.17, 0.03, 0.09))], 3, keep=0.7)
    hd, o, H = heads.player_head(S, rig, "scout")
    hair.kira(S, hd, o, H)
    top = hair.ribbed_hat(S, o, H, CREAM, tilt=0.32, slouch=(-0.05, 0.02))
    hair.yarn(S, top + np.array([0, 0.018, -0.006]), 0.059, CREAM, {"crown_1": 1.0})
    st = {"glider": 1, "stance": {"h.y": -0.016}, "gait": {"run": {"arm": (2, 48)}, "sprint": {"lean": 18}}, "gaze": 2}
    return rig, S, st


def tracker():
    sc = [
        (-0.070, 1.475, -0.085),
        (-0.098, 1.375, -0.165),
        (-0.108, 1.255, -0.190),
        (-0.112, 1.130, -0.205),
        (-0.114, 1.000, -0.215),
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
        (-0.062, 0.080, 0.152, 0.021),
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
    gw = garment_w(rig, 1.045, 0.375, split=True)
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
            (12, 0.558),
            (40, 0.465),
            (90, 0.366),
            (140, 0.362),
            (172, 0.365),
            (180, 0.400),
            (188, 0.365),
            (220, 0.362),
            (270, 0.366),
            (320, 0.465),
            (348, 0.558),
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
                (90, 0.290),
                (140, 0.288),
                (180, 0.268),
                (220, 0.288),
                (270, 0.290),
                (310, 0.262),
                (348, 0.195),
            ]
        ),
        polar([(0, 0.096), (90, 0.118), (180, 0.096), (270, 0.118)]),
        [13, 36, 46, 72, 82, 108, 118, 146, 156, 180, 204, 214, 242, 252, 278, 288, 314, 324, 347],
        TEALC,
        CREAM,
        band=0.032,
        fold=0.014,
        lining=lin("#4C3B35"),
    )
    KC, TC = Cast(K), Cast(T)
    # brown tunic under the coat, seen down the whole front
    S.sheet(
        skirt(1.075, 0.090, 0.60, 0.150, range(-66, 67, 22), 4, 0.009, 6),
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
            (120, 1.430, 0.072, 112, 1.392, 0.020),
            (74, 1.424, 0.076, 72, 1.366, 0.020),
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
    strap(
        S, TC, [(a, 1.075) for a in range(0, 360, 24)], 0.038, 0.010, HIDE_D, 0.007, closed=True, edge=lt(HIDE_D, 0.2)
    )
    cloth.buckle(S, TC, 3, 1.075, 0.060, PEWTER, {"hips": 0.5, "spine": 0.5}, 0.024)
    strap(S, KC, [(14, 1.065), (19, 1.02), (21, 0.975)], 0.026, 0.006, HIDE_D, 0.012, edge=lt(HIDE_D, 0.2))
    # strap from the left shoulder down to the map bag on the right hip, both sides
    strap(
        S,
        TC,
        [(46, 1.355), (32, 1.30), (12, 1.235), (-14, 1.17), (-42, 1.115), (-66, 1.085)],
        0.030,
        0.009,
        HIDE,
        0.016,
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
    cloth.satchel(S, KC, -152, 0.940, (0.230, 0.180, 0.074), HIDE, hw, 0.012, 3, flap=0.60, straps=2)
    c, _n, _ = KC.ring(-142, 0.985)
    for i, (dx, dz, l, a) in enumerate(
        ((-0.060, -0.030, 0.200, 26), (-0.028, -0.040, 0.245, 12), (-0.088, -0.010, 0.165, 38))
    ):
        t = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), -0.12])
        b = c + [dx, -0.03, dz]
        map_tube(S, b, b + t * l, 0.0175, hw, n=7)
    cloth.satchel(S, KC, -40, 0.955, (0.124, 0.165, 0.058), HIDE_D, {"hips": 0.8, "coat_r_1": 0.2}, 0.012, 3)
    c, _n, _ = KC.ring(-40, 1.0)
    for dx, a in ((0.0, 16), (0.034, 3)):
        t = xf.unit(np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0.18]))
        map_tube(
            S,
            c + [-0.012 + dx, -0.02, 0.024],
            c + [-0.012 + dx, -0.02, 0.024] + t * 0.156,
            0.019,
            {"hips": 0.8, "coat_r_1": 0.2},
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
    cloth.boots(S, rig, 0.298, 0.054, BOOTC, 0.055, rows=4, cuffcol=CREAM_D, cuff_h=0.072, cuff_r=0.060, cuff_th=0.017)
    for k in "lr":

        def arm(m):
            cloth.sleeve(
                m,
                rig,
                [
                    (-0.034, 0.034, 0.044),
                    (0.006, 0.056, 0.064),
                    (0.09, 0.067, 0.074),
                    (0.175, 0.060, 0.066),
                    (0.22, 0.069, 0.076),
                    (0.258, 0.060, 0.067),
                    (0.325, 0.080, 0.086),
                    (0.380, 0.072, 0.078),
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
                    (-0.052, 0.034),
                    (-0.014, 0.069),
                    (0.050, 0.090),
                    (0.108, 0.104),
                    (0.112, 0.100),
                    (0.104, 0.076),
                )
            ]
            for q in (3, 4, 5):
                rg[q][:, 1] += np.array([0, 0.014, 0, -0.020, -0.020, 0, 0.014, 0])
            m.shell(
                rg,
                [lt(TEALC, 0.06), warm(TEALC, 0.05), cool(TEALC, 0.03), lt(TEALC, 0.22), dk(TEALC, 0.5)],
                lambda p: nw(("shoulder_l", 0.45), ("upper_arm_l", 0.55)),
            )
            cloth.cuff(m, arm_w(rig), 0.363, 0.442, 0.073, CREAM_D, 0.015, 8, jit=0.0015)
            cloth.glove(m, rig, 1.06, MITT, cuffcol=lt(MITT, 0.06), flare=0.041, long=0.080)

        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", 0.55), ("neck", 0.45))
    fold2 = lambda c: lambda j, k: (warm if (j + k) % 2 else cool)(c, 0.09)
    S.torus(
        (0, 1.405, -0.004),
        0.102,
        0.098,
        lambda j: 0.038 + 0.011 * (j % 2),
        fold2(SCARF),
        9,
        5,
        xf.rx(9) @ xf.rz(-6),
        nk,
        1.10,
        3,
        0.006,
    )
    S.torus(
        (0, 1.458, 0.000),
        0.080,
        0.078,
        lambda j: 0.030 + 0.008 * ((j + 1) % 2),
        fold2(lt(SCARF, 0.05)),
        9,
        5,
        xf.rx(-4) @ xf.rz(8),
        nk,
        1.15,
        5,
        0.005,
    )
    # short end in front, a pair of ridges on it, tassels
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
    fg = fg[:, ::-1] * [-1, 1, 1]
    FE.sheet(
        fg,
        lambda i, j: (warm if (i + j) % 2 else cool)(SCARF, 0.08),
        0.012,
        ref=(0, 1.2, 0),
        w=fwt,
        top=True,
        edge=lt(SCARF, 0.22),
    )
    FC = Cast(FE)
    mx = float(fg[-1, 1, 0])
    for dy in (0, 0.020):
        stroke(
            FE,
            FC,
            [(-0.030, dy), (-0.015, 0.016 + dy), (0, dy), (0.015, 0.016 + dy), (0.030, dy)],
            0.005,
            CREAM_D,
            mx,
            1.173,
            lift=0.003,
            front=1,
        )
    cloth.fringe(FE, fg[-1, 0], fg[-1, -1], (0, -1, 0.05), 6, 0.017, 0.008, SCARF, fwt)
    S.add(FE)
    A = Sculpt()
    tail(
        A, d, (0.090, 0.130, 0.140), SCARF, 0.013, fringe=6, flen=0.060, side=(1, 0.06, -0.10), fold=0.019, col2=SCARF_D
    )
    AC = Cast(A)
    mountain(A, AC, -0.113, 1.050, 0.084, CREAM_D, 0.007, front=-1)  # his mark
    stroke(A, AC, [(-0.050, -0.016), (0.050, -0.016)], 0.006, CREAM_D, -0.113, 1.050, lift=0.004, front=-1)
    S.add(A)
    hd, o, H = heads.player_head(S, rig, "tracker")
    hair.eli(S, hd, o, H)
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
    sc = [
        (0.085, 0.985, -0.385),
        (0.088, 0.930, -0.388),
        (0.090, 0.875, -0.390),
        (0.091, 0.820, -0.392),
        (0.092, 0.765, -0.394),
    ]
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
        (-0.074, 0.096, 0.176, 0.023),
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
    gw = garment_w(rig, 1.010, 0.66)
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
    ph = cloth.pleats(9, 0.30, 5, 360, 9)
    K = Sculpt()
    hemy = polar([(0, 0.664), (60, 0.658), (90, 0.652), (180, 0.646), (270, 0.652), (310, 0.660)])
    K.sheet(
        skirt(
            1.055,
            polar([(0, 0.150), (90, 0.182), (180, 0.150), (270, 0.182)]),
            hemy,
            polar([(0, 0.226), (60, 0.266), (90, 0.282), (140, 0.274), (180, 0.250), (270, 0.282)]),
            ph,
            5,
            0.013,
            9,
        ),
        GOLD,
        0.015,
        inner=dk(GOLD, 0.5),
        closed=True,
        w=gw,
    )
    KC, TC = Cast(K), Cast(T)
    cloth.hem_band(S, KC, hemy, range(0, 360, 15), cool(GOLD, 0.07), 0.028, True)
    strap(S, KC, line((4, 1.03), (7, 0.668), 8), 0.024, 0.007, warm(GOLD, 0.05), 0.002, edge=lt(GOLD, 0.2))
    strap(S, TC, line((4, 1.33), (4, 1.07), 6), 0.022, 0.006, warm(GOLD, 0.05), 0.002, edge=lt(GOLD, 0.2))
    for y in (1.285, 1.205, 1.125):
        p, n, w = TC.ring(4, y, 0.010)
        S.block(p, (0.017, 0.017, 0.008), HIDE_D, None, 0.004, w=w)
    for s in (1, -1):
        cloth.seam(S, TC, [(s * 104, 1.330), (s * 135, 1.312), (s * 172, 1.305)], GOLD, 0.008)
        cloth.seam(S, KC, line((s * 96, 1.02), (s * 98, 0.69), 6), GOLD, 0.008)
    strap(S, TC, [(a, 1.045) for a in range(0, 360, 24)], 0.052, 0.012, STRAP, 0.009, closed=True, edge=lt(STRAP, 0.2))
    for a in (48, 128, -128, -56):
        strap(S, TC, [(a, 1.080), (a, 1.045), (a, 1.010)], 0.020, 0.005, HIDE_D, 0.022, edge=lt(HIDE_D, 0.2))
    cloth.buckle(S, TC, 3, 1.045, 0.080, PEWTER, {"hips": 0.5, "spine": 0.5}, 0.028)
    cloth.lapels(
        S,
        TC,
        [
            (120, 1.446, 0.104, 112, 1.400, 0.024),
            (74, 1.440, 0.110, 70, 1.366, 0.024),
            (39, 1.392, None, 38, 1.312, 0.030),
            (15, 1.322, None, 22, 1.268, 0.018),
        ],
        GOLD,
        lt(GOLD, 0.06),
        lambda p: nw(("chest", 0.88), ("neck", 0.12)),
        0.014,
    )
    cloth.braces(S, TC, (47, 1.340), (50, 1.075), 0.046, STRAP, PEWTER, 1.282, 0.011, bs=1.28)
    # tool pouch and a spanner at the right hip, a spare pouch at the back
    cloth.satchel(S, KC, -40, 0.880, (0.156, 0.144, 0.068), HIDE, {"hips": 0.82, "coat_r_1": 0.18}, 0.012, 3)
    p, n, w = KC.ring(-37, 1.03)
    wrench(S, p + n * 0.034 + [0, 0.045, 0], 0.20, {"hips": 0.82, "spine": 0.18}, PEWTER, xf.ry(-37) @ xf.rz(6))
    cloth.satchel(
        S, KC, 128, 0.940, (0.118, 0.100, 0.056), HIDE_D, {"hips": 0.82, "coat_l_1": 0.10, "coat_b_1": 0.08}, 0.008, -3
    )
    S.add(T)
    S.add(K)
    # the pack: grey roll on top, olive bag, a big spanner hung from it
    cloth.roll(S, (0, 1.330, -0.278), 0.086, 0.212, ROLL, STRAP, straps=(-0.48, 0.48), n=11)
    cloth.pack(S, (0, 1.130, -0.262), (0.340, 0.280, 0.170), OLIVE_D, OLIVE, STRAP, fl=0.52, xs=0.28)
    cw = lambda p: (
        nw(
            *[
                (f"scarf_{i + 1}", v)
                for i, v in enumerate(
                    np.clip(
                        [
                            1 - (0.985 - p[1]) / 0.055,
                            1 - abs(0.930 - p[1]) / 0.055,
                            1 - abs(0.875 - p[1]) / 0.055,
                            (0.875 - p[1]) / 0.055,
                        ],
                        0,
                        1,
                    )
                )
            ]
        )
        if p[1] < 0.984
        else {"scarf_1": 1.0}
    )
    S.pole(
        [(0.085, 1.03, -0.360), (0.085, 1.005, -0.378), (0.085, 0.965, -0.390)],
        [0.008, 0.008, 0.008],
        STRAP,
        5,
        lambda p: BACK if p[1] > 0.99 else {"scarf_1": 1.0},
    )
    wrench(S, (0.086, 0.985, -0.392), 0.235, cw, lt(PEWTER, 0.10))
    # Work trousers with a full knee
    cloth.trousers(
        S,
        rig,
        [
            (0.92, 0.128, 0.133),
            (0.80, 0.130, 0.138),
            (0.66, 0.119, 0.132),
            (0.58, 0.130, 0.142),
            (0.505, 0.115, 0.128),
            (0.435, 0.132, 0.142),
            (0.385, 0.112, 0.120),
            (0.345, 0.078, 0.084),
            (0.320, 0.066, 0.072),
        ],
        [],
        NIGHT,
        (0.74, 1.02, 0.184, 0.138, 0.142),
        KC,
        cool(GOLD, 0.12),
        8,
        6,
        0.007,
        outseam=(0.60, 0.42),
    )
    cloth.boots(
        S,
        rig,
        0.322,
        0.078,
        BOOTC,
        0.080,
        hi=0.112,
        rows=4,
        cuffcol=CREAM_D,
        cuff_h=0.090,
        cuff_r=0.086,
        cuff_th=0.024,
        sth=0.030,
    )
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
                    (0.225, 0.094, 0.102),
                    (0.265, 0.092, 0.098),
                    (0.290, 0.070, 0.076),
                ],
                [],
                GOLD,
                9,
                8,
                0.006,
            )
            cloth.cuff(m, arm_w(rig), 0.234, 0.324, 0.093, lt(GOLD, 0.05), 0.022, 9, jit=0.002)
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
            cloth.cuff(m, arm_w(rig), 0.398, 0.470, 0.061, cool(SLATEC, 0.15), 0.012, 9, seed=8)
            for y in (0.434,):
                m.shell(
                    [
                        oval(-y + e, r, r * 1.06, r * 1.06, 9, ph=0.5)
                        for e, r in ((0.008, 0.074), (0.008, 0.083), (-0.008, 0.083), (-0.008, 0.074))
                    ],
                    STRAP_D,
                    arm_w(rig),
                )
            cloth.glove(m, rig, 1.49, MITT, cuffcol=lt(MITT, 0.05), flare=0.040, long=0.040)

        S.add(arm_part(rig, k, arm))
    nk = lambda p: nw(("chest", 0.5), ("neck", 0.5))
    fold2 = lambda c: lambda j, k: (warm if (j + k) % 2 else cool)(c, 0.09)
    S.torus(
        (0, 1.440, 0.002),
        0.098,
        0.096,
        lambda j: 0.036 + 0.009 * (j % 2),
        fold2(NIGHT),
        9,
        5,
        xf.rx(10),
        nk,
        1.20,
        3,
        0.006,
    )
    S.torus(
        (0, 1.488, 0.006),
        0.084,
        0.082,
        lambda j: 0.024 + 0.006 * ((j + 1) % 2),
        fold2(lt(NIGHT, 0.06)),
        9,
        4,
        xf.rx(-4),
        nk,
        1.25,
        5,
        0.005,
    )
    S.sheet(
        np.array(
            [
                [TC.ring(p, y, l + (0.012 if p == 0 else 0))[0] for p in q]
                for y, q, l in ((1.43, (-26, 0, 26), 0.032), (1.37, (-22, 0, 22), 0.036), (1.29, (-6, 0, 6), 0.026))
            ]
        ),
        lambda i, j: (warm if (i + j) % 2 else cool)(NIGHT, 0.07),
        0.012,
        ref=(0, 1.3, 0),
        w={"chest": 1.0},
        top=True,
    )
    cloth.hood(S, 1.408, 0.104, 0.236, 0.232, 0.060, GOLD, GOLD_D, zf=0.140, vee=0.10, puff=1.35, point=0.0, jit=0.008)
    cloth.dust(S, [((0, 1.42, -0.28), (0.23, 0.04, 0.10))], 3, keep=0.8)
    hd, o, H = heads.player_head(S, rig, "courier", neck=0.076)
    hair.boden(S, hd, o, H)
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
        (0.098, 1.470, -0.080),
        (0.142, 1.370, -0.165),
        (0.158, 1.245, -0.192),
        (0.166, 1.115, -0.206),
        (0.172, 0.985, -0.215),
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
        (-0.060, 0.078, 0.148, 0.021),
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
        hair_3=(-0.112, 1.405, 0.153),
        hair_4=(-0.092, 1.265, 0.190),
        hair_tip=(-0.086, 1.115, 0.192),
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
    gw = garment_w(rig, 1.085, 0.385, split=True)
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
            (6, 0.500),
            (30, 0.430),
            (60, 0.385),
            (90, 0.370),
            (140, 0.385),
            (180, 0.395),
            (220, 0.385),
            (270, 0.370),
            (300, 0.385),
            (330, 0.430),
            (354, 0.500),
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
                (6, 0.180),
                (40, 0.236),
                (70, 0.268),
                (90, 0.280),
                (140, 0.270),
                (180, 0.250),
                (220, 0.270),
                (270, 0.280),
                (290, 0.268),
                (320, 0.236),
                (354, 0.180),
            ]
        ),
        polar([(0, 0.092), (90, 0.110), (180, 0.094), (270, 0.110)]),
        [8, 30, 40, 66, 76, 102, 112, 138, 148, 172, 188, 212, 222, 248, 258, 284, 294, 320, 330, 352],
        COAT,
        COAT,
        band=0.034,
        fold=0.014,
        lining=lin("#5E4A42"),
    )
    KC, TC = Cast(K), Cast(T)
    S.sheet(
        skirt(1.112, 0.088, 0.58, 0.152, range(-60, 61, 20), 4, 0.008, 6), BARK, 0.008, w=garment_w(rig, 1.085, 0.58)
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
    strap(S, KC, line((-22, 1.085), (-19, 0.80), 7), 0.022, 0.006, STRAP, 0.014, edge=lt(STRAP, 0.2))
    cloth.satchel(S, KC, -46, 0.985, (0.112, 0.150, 0.056), HIDE, {"hips": 0.82, "coat_r_1": 0.18}, 0.008, 4)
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
        (0.185, 0.185, 0.074),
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
        [(0, 1.275), (40, 1.245), (90, 1.205), (140, 1.235), (180, 1.262), (220, 1.235), (270, 1.205), (320, 1.245)]
    )
    cg = np.zeros((4, 14, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(
            ((1.400, 0.100, 0.080), (1.360, 0.146, 0.102), (1.310, 0.181, 0.125), (None, 0.248, 0.180))
        ):
            f = 0.004 * (1 if j % 2 else -1) * i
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
    rg = rnd(9)
    ph = [i * 360 / 13 for i in range(13)]
    sy = polar(
        [(0, 1.290), (45, 1.320), (90, 1.312), (135, 1.300), (180, 1.318), (225, 1.300), (270, 1.312), (315, 1.325)]
    )
    sh = np.zeros((4, 13, 3))
    for j, a in enumerate(ph):
        r = math.radians(a)
        for i, (y, rx, rz) in enumerate(
            ((1.480, 0.078, 0.076), (1.450, 0.160, 0.128), (1.392, 0.212, 0.164), (None, 0.251, 0.188))
        ):
            f = 0.004 * (1 if (j + i) % 2 else -1) * min(i, 2)
            sh[i, j] = [
                math.sin(r) * (rx + f),
                (sy(a) if y is None else y + 0.5 * f) + (rg.uniform(-0.007, 0.007) if i else 0),
                math.cos(r) * (rz + f) - 0.012,
            ]
    S.sheet(
        sh,
        lambda i, j: (warm if (i * 2 + j) % 3 else cool)(PLUMC, 0.10),
        0.017,
        closed=True,
        inner=dk(PLUMC, 0.4),
        w=cape_w(rig, 1.40, 0.55),
        edge=lt(PLUMC, 0.24),
    )
    nk = lambda p: nw(("chest", 0.5), ("neck", 0.5))
    S.torus(
        (0, 1.455, 0.002),
        0.092,
        0.090,
        lambda j: 0.036 + 0.010 * (j % 2),
        lambda j, k: (warm if (j + k) % 2 else cool)(PLUMC, 0.10),
        9,
        5,
        xf.rx(10) @ xf.rz(5),
        nk,
        1.05,
        3,
        0.006,
    )
    S.torus(
        (0, 1.497, 0.004),
        0.072,
        0.070,
        lambda j: 0.024 + 0.006 * ((j + 1) % 2),
        lambda j, k: (warm if (j + k) % 2 else cool)(lt(PLUMC, 0.05), 0.10),
        9,
        4,
        xf.rx(-3) @ xf.rz(-7),
        nk,
        1.15,
        5,
        0.004,
    )
    # the short end in front, embroidered and fringed
    fp = [
        (0.050, 1.40, 0.152),
        (0.062, 1.31, 0.180),
        (0.070, 1.20, 0.170),
        (0.078, 1.09, 0.164),
        (0.086, 0.99, 0.184),
        (0.092, 0.915, 0.198),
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
    FC = Cast(FE)
    mark = lin("#A08078")
    for dy in (0, 0.020):
        stroke(
            FE,
            FC,
            [(-0.036, dy), (-0.018, 0.018 + dy), (0, dy), (0.018, 0.018 + dy), (0.036, dy)],
            0.005,
            mark,
            0.090,
            0.940,
            lift=0.003,
            front=1,
        )
    cloth.fringe(FE, fg[-1, 0], fg[-1, -1], (0, -1, 0.05), 6, 0.040, 0.008, PLUMC, fwt)
    S.add(FE)
    A = Sculpt()
    tail(A, d, (0.090, 0.114, 0.110), PLUMC, 0.013, fringe=0, side=(1, 0.10, -0.12), fold=0.018, col2=lt(PLUMC, 0.10))
    AC = Cast(A)
    mountain(A, AC, 0.169, 1.030, 0.070, mark, 0.006, front=-1)
    stroke(A, AC, [(-0.040, -0.014), (0.040, -0.014)], 0.005, mark, 0.169, 1.030, lift=0.004, front=-1)
    S.add(A)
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
    cloth.boots(
        S, rig, 0.298, 0.052, BOOTC, 0.053, rows=4, cuffcol=lin("#4C3B33"), cuff_h=0.066, cuff_r=0.056, cuff_th=0.015
    )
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
                    (0.315, 0.075, 0.081),
                    (0.360, 0.068, 0.074),
                    (0.378, 0.048, 0.054),
                ],
                [],
                COAT,
                8,
                7,
                0.004,
            )
            cloth.cuff(m, arm_w(rig), 0.338, 0.414, 0.064, lt(COAT, 0.06), 0.016, 8, jit=0.0015)
            cloth.glove(m, rig, 1.02, MITT, cuffcol=lt(MITT, 0.06), flare=0.040, long=0.085)

        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "ranger", neck=0.044)
    knot = hair.silva(S, hd, o, H, SILVER)
    hair.silva_plait(S, d, knot, SILVER)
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
