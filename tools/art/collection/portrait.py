"""Kira’s expedition sculpt. Coordinates are fractions of the chin-to-crown height."""

import itertools
import math

import numpy as np
from chars import hair, heads, xf
from chars.heads import HEAD
from chars.sculpt import Sculpt, dk, lin, lt, mix, oval


def eyes(p, f, skin, brow, iris):
    """The upper lid makes the expression. Leave the lower rim in reflected skin colour."""
    w, h = f["ew"] / 2, f["eh"]
    cx, cy = f["ex"], f["ey"]
    for s in (-1, 1):

        def at(u, v):
            return cx + u * w, cy + v * h + u * w * f["etilt"]

        upper = [
            at(u, v - f["lid"] * (1 - abs(u) ** 3))
            for u, v in [
                (-1, -0.14),
                (-0.74, 0.19),
                (-0.37, 0.404),
                (0.07, 0.465),
                (0.53, 0.392),
                (0.87, 0.194),
                (1, 0.07),
            ]
        ]
        lower = [at(u, v) for u, v in [(-0.72, -0.29), (-0.32, -0.44), (0.11, -0.47), (0.55, -0.34), (0.86, -0.15)]]
        aperture = lower + upper[::-1]
        on = p.level(aperture, s)
        p.flat(aperture, lin("#F8EBD6"), 0.002, s, on=on)
        # Clip each disc to the same curved opening. Both glints face the same light.
        radius = h * f["iris"] * 0.51
        ix, iy = cx - w * 0.053, cy + h * (0.05 - f["lid"] * 0.35)
        for r, dy, col, lift in [
            (1, 0, dk(iris, 0.19), 0.004),
            (0.84, -0.06, lt(iris, 0.13), 0.0056),
            (0.54, 0.08, dk(iris, 0.32), 0.0072),
        ]:
            q = [
                (ix + radius * r * math.cos(a), iy + radius * (dy + r * 1.26 * math.sin(a)))
                for a in np.arange(14) * math.tau / 14
            ]
            p.flat(heads._clip(q, aperture), col, lift, s, on=on)
        glint = [
            (ix + s * radius * u, iy + radius * v)
            for u, v in [(-0.45, 0.14), (-0.24, 0.12), (-0.19, 0.31), (-0.41, 0.33)]
        ]
        p.flat(glint if s > 0 else glint[::-1], lin("#F2DCC2"), 0.009, s, 0.03, on=on)
        # Sweep the lash to a single fine outer corner.
        lash = mix(brow, lin("#24171B"), 0.62)
        edge = upper + [at(1 + 0.39 * f["flick"], 0.178 + 0.05 * f["flick"])]
        high = [
            (x, y + t * f["lash"]) for (x, y), t in zip(edge, (0.002, 0.011, 0.018, 0.023, 0.027, 0.029, 0.022, 0.002))
        ]
        p.slab(
            edge,
            high,
            lash,
            0.009,
            [0.003, 0.005, 0.006, 0.007, 0.008, 0.009, 0.008, 0.002],
            s,
            top=mix(lash, skin, 0.075),
        )
        # A soft ochre fold between the lashes and the brow.
        crease = [at(u, v) for u, v in [(-0.78, 0.44), (-0.39, 0.76), (0.11, 0.85), (0.6, 0.747), (0.91, 0.49)]]
        p.slab(
            crease,
            [(x, y + l) for (x, y), l in zip(crease, (0.001, 0.005, 0.006, 0.005, 0.001))],
            mix(skin, lin("#AC5940"), 0.38),
            0.002,
            0.001,
            s,
        )
        # Flatten the brow crest and bevel the inner corner.
        a, b = [], []
        for u, th in ((0, 0.64), (0.08, 0.99), (0.44, 1), (0.72, 0.86), (1, f["bend"])):
            x = f["bx"] + f["bl"] * u
            y = f["by"] + f["btilt"] * (u - 0.5) + f["barch"] * math.sin(math.pi * u) - 0.015 * u**5
            a.append((x + 0.005 * (u == 0), y))
            b.append((x, y + f["bt"] * th))
        p.slab(a, b, brow, 0.006, [0.008, 0.012, 0.014, 0.011, 0.003], s, top=lt(brow, 0.13))


def face(h, skin):
    """Continuous cheek, nose, jaw and cranium. Each row gives the chin-relative
    height, half width, depth of the front plane, temple and back of the skull.
    Three extra longitudinal edges model the nose without a separate bridge."""
    sections = [
        (0.000, 0.027, 0.311, 0.278, 0.236),
        (0.029, 0.092, 0.332, 0.244, 0.15),
        (0.083, 0.202, 0.341, 0.176, -0.04),
        (0.138, 0.269, 0.352, 0.101, -0.144),
        (0.195, 0.294, 0.362, 0.038, -0.243),
        (0.242, 0.302, 0.362, 0.022, -0.290),
        (0.270, 0.307, 0.363, 0.018, -0.323),
        (0.296, 0.311, 0.361, 0.014, -0.345),
        (0.323, 0.316, 0.361, 0.010, -0.373),
        (0.369, 0.322, 0.359, 0.008, -0.402),
        (0.425, 0.322, 0.352, 0.007, -0.428),
        (0.482, 0.323, 0.349, 0.006, -0.443),
        (0.537, 0.329, 0.359, 0.003, -0.451),
        (0.585, 0.328, 0.373, 0.002, -0.454),
        (0.649, 0.327, 0.377, 0, -0.453),
        (0.734, 0.315, 0.366, 0, -0.435),
        (0.84, 0.278, 0.303, -0.012, -0.376),
        (0.932, 0.195, 0.19, -0.022, -0.261),
    ]
    # Height, outward relief and return of the nostril at the cheek.
    relief = {
        0.270: (0.004, 0.003, 0.001),
        0.296: (0.031, 0.024, 0.012),
        0.323: (0.052, 0.039, 0.015),
        0.369: (0.032, 0.016, 0.004),
        0.425: (0.013, 0.009, 0.001),
        0.482: (0.006, 0.003, 0),
    }
    tones = {0.270: (0.12, 0.16, 0.08), 0.296: (0.88, 0.98, 0.62), 0.323: (0.29, 0.61, 0.60), 0.369: (0.07, 0.12, 0.19)}
    rows = []
    for y, width, front, temple, back in sections:
        profile = []
        for j, (u, d) in enumerate(
            [
                (0, 0),
                (0.082, 0.002),
                (0.149, 0.006),
                (0.228, 0.012),
                (0.382, 0.028),
                (0.538, 0.046),
                (0.669, 0.064),
                (0.792, 0.099),
                (0.902, 0.183),
                (0.974, 0.263),
                (1, 0.35),
            ]
        ):
            z = front - d * (front - temple) / 0.35
            if j < 3:
                z += relief.get(y, (0, 0, 0))[j]
            socket = math.exp(-(((y - 0.482) / 0.055) ** 2) - ((u - 0.39) / 0.33) ** 2)
            v = y + (min(j, 4 - j) * {0.270: 0.008, 0.296: 0.009, 0.323: 0.004}.get(y, 0) if j < 4 else 0)
            profile.append([u * width, v, z - 0.011 * socket])
        profile.extend(
            [
                [width * u, y, temple + (back - temple) * t]
                for u, t in [(0.94, 0.44), (0.70, 0.81), (0.40, 0.955), (0, 1)]
            ]
        )
        rows.append(np.array(profile))
    ids = []
    for row in rows:
        k = h.add_v(np.concatenate([row, row[-2:0:-1] * [-1, 1, 1]]), HEAD)
        ids.append(k)
    group = h.sg()
    n = len(rows[0]) * 2 - 2
    warm = lin("#CE7251")

    def paint(i, j):
        y = sections[i][0]
        u = min(j, n - j)
        flush = tones.get(y, (0, 0, 0))[u] if u < 3 else 0
        # The warm plane under the eye broadens towards the temple.
        cheek = math.exp(-(((y - 0.374) / 0.063) ** 2)) * np.interp(
            u, [0, 3, 5, 7, 9, 10], [0, 0.01, 0.35, 0.53, 0.21, 0]
        )
        lid = math.exp(-(((y - 0.533) / 0.045) ** 2) - ((u - 5) / 2.0) ** 2)
        return mix(skin, warm, flush + cheek + 0.28 * lid) * (1 - 0.052 * lid - 0.154 * xf.sm(6, 9, u))

    for i, (lo, hi) in enumerate(itertools.pairwise(ids)):
        for j in range(n):
            k = (j + 1) % n
            col = [paint(i, j), paint(i, k), paint(i + 1, k), paint(i + 1, j)]
            # A narrow turn of reflected warmth along the cheekbone.
            if i in (8, 9) and min(j, n - 1 - j) == 7:
                col = [mix(c, warm, 0.16) * 0.94 for c in col]
            if i == 6 and min(j, n - 1 - j) < 2:
                col = [mix(c, warm, 0.30) * 1.045 for c in col]
            h.add_f([lo + j, lo + k, hi + k, hi + j], col, group)
    for edge, tip, lower in [(ids[0], [0, 0.012, 0.27], True), (ids[-1], [0, 1, -0.05], False)]:
        center = h.add_v([tip], HEAD)
        for j in range(n):
            tri = [edge + j, edge + (j + 1) % n, center]
            h.add_f(tri[::-1] if lower else tri, skin * 0.86)


def lips(p, f, skin, flush):
    """The upper lip, mouth line and reflected lower lip share the same edges."""
    w = f["mw"]
    rose = mix(skin, flush, f["lip"])
    profiles = [
        ([0.001, 0.008, 0.012, 0.010, 0.012, 0.008, 0.001], 0.001),
        ([0, 0, 0, -0.0008, 0, 0, 0], 0.0026),
        ([-0.002, -0.008, -0.009, -0.009, -0.009, -0.008, -0.002], 0.003),
        ([-0.004, -0.014, -0.021, -0.023, -0.021, -0.014, -0.004], 0.0034),
        ([-0.006, -0.017, -0.029, -0.032, -0.029, -0.017, -0.006], 0.003),
    ]
    start = []
    for offsets, d in profiles:
        row = []
        for u, dy in zip((-1, -0.66, -0.28, 0, 0.28, 0.66, 1), offsets):
            x = u * w
            y = f["my"] + dy + f["mup"] * abs(u) ** 2
            row.append([x, y, p.z(x, y) + 0.001 + d * (1 - 0.76 * u * u)])
        start.append(p.h.add_v(row, HEAD))
    for (a, b), c in zip(itertools.pairwise(start), [dk(rose, 0.06), lin("#9C5940"), lt(rose, 0.06), dk(rose, 0.055)]):
        for j in range(6):
            p.h.add_f([a + j, b + j, b + j + 1, a + j + 1], mix(c, skin, 0.28 if j in (0, 5) else 0.01), 0, heads.PLATE)


def head(mesh, rig, role, neck=0.048):
    form, tone, blush, brow, iris, height = heads.PAINT[role]
    f = dict(heads.FACE, **form)
    skin, flush = lin(tone), lin(blush)
    origin = rig.J["head"] + np.array([0, -0.022, 0.012])
    h = Sculpt()
    face(h, skin)
    p = heads.Plates(h, f)
    eyes(p, f, skin, lin(brow), lin(iris))
    lips(p, f, skin, flush)
    for sign in (-1, 1):
        start = h.mark()
        heads._ear(h, f, skin, flush, sign)
        for v in h.v[start:]:
            v[1] -= 0.051
            v[2] += 0.115
    h.v = [v * height for v in h.v]
    mesh.add(h, t=origin)
    y = rig.J["neck"][1]
    rings = [
        oval(v, r, r * 0.94, r * 1.08, 12, cz=dz)
        for v, r, dz in [(y - 0.052, neck * 1.29, 0), (y + 0.018, neck, 0), (origin[1] + 0.067, neck * 0.96, -0.008)]
    ]
    mesh.shell(rings, mix(skin, flush, 0.23) * 0.79, [{"chest": 0.76, "neck": 0.24}, {"neck": 1.0}, HEAD])
    return h, origin, height


def bob(mesh, skull, origin, height):
    """A continuous bob beneath the ears, swept back at the nape."""
    start = mesh.mark()
    c = lin("#963F2D")
    tips = hair.tips(origin, height, 0.32, 0.035, 0.58)
    k = hair.Hair(mesh, skull, origin, height, tips)
    rows = []
    for y, width, depth, front, flow in [
        (0.84, 0.296, 0.345, 0.33, 0),
        (0.68, 0.377, 0.447, 0.29, 0),
        (0.51, 0.382, 0.469, 0.165, 0),
        (0.355, 0.354, 0.459, 0.079, 0),
        (0.226, 0.397, 0.482, 0.097, 0),
        (0.112, 0.450, 0.548, 0.068, 0.021),
        (-0.007, 0.399, 0.509, 0.043, 0.026),
        (-0.036, 0.342, 0.442, 0.037, 0.036),
    ]:
        row = []
        for j, a in enumerate(np.linspace(-math.pi / 2, math.pi / 2, 15)):
            sweep = math.cos(a)
            x = math.sin(a) * width
            z = front * (1 - sweep) - depth * sweep
            row.append([x, y + sweep * flow + (0.014 if j % 2 else 0), z])
        rows.append(row)
    shell = Sculpt()
    shell.sheet(
        np.array(rows) * height + origin,
        lambda i, j: c * (0.79 + 0.035 * (j % 3) - 0.14 * (i > 4)),
        0.017,
        inner=dk(c, 0.42),
        w=tips,
    )
    mesh.add(shell)
    for s in (-1, 1):
        k.lock(
            [
                hair.X(x * s, y, z)
                for x, y, z in [
                    (0.261, 0.645, 0.193),
                    (0.356, 0.564, 0.105),
                    (0.392, 0.486, 0.024),
                    (0.404, 0.436, -0.062),
                ]
            ],
            [0.164, 0.165, 0.135, 0.117],
            0.033,
            dk(c, 0.13),
            side=s * 0.16,
            tip=False,
        )
        for path, width, tone, lean in [
            (
                [
                    (0.022, 0.858, 0.313),
                    (0.181, 0.782, 0.312),
                    (0.297, 0.658, 0.218),
                    (0.339, 0.556, 0.108),
                    (0.369, 0.456, 0.028),
                ],
                [0.134, 0.195, 0.205, 0.211, 0.155],
                c,
                -0.23,
            ),
            (
                [
                    (0.273, 0.65, 0.209),
                    (0.324, 0.506, 0.193),
                    (0.336, 0.369, 0.181),
                    (0.335, 0.228, 0.182),
                    (0.316, 0.035, 0.191),
                ],
                [0.103, 0.155, 0.145, 0.117, 0],
                lt(c, 0.04),
                0.27,
            ),
            (
                [
                    (0.328, 0.424, 0.132),
                    (0.358, 0.294, 0.090),
                    (0.446, 0.223, 0.042),
                    (0.49, 0.161, 0.021),
                    (0.476, 0.085, 0.001),
                ],
                [0.12, 0.156, 0.138, 0.080, 0],
                lt(c, 0.125),
                -0.31,
            ),
            (
                [
                    (0.306, 0.337, -0.146),
                    (0.369, 0.211, -0.17),
                    (0.416, 0.108, -0.14),
                    (0.413, 0.037, -0.104),
                    (0.382, -0.019, -0.090),
                ],
                [0.18, 0.182, 0.145, 0.098, 0],
                dk(c, 0.05),
                0.28,
            ),
            (
                [
                    (0.286, 0.43, -0.232),
                    (0.33, 0.282, -0.254),
                    (0.335, 0.171, -0.376),
                    (0.278, 0.114, -0.490),
                    (0.213, 0.18, -0.623),
                ],
                [0.19, 0.25, 0.211, 0.139, 0],
                lt(c, 0.07),
                -0.27,
            ),
            (
                [
                    (0.153, 0.372, -0.36),
                    (0.193, 0.224, -0.448),
                    (0.161, 0.16, -0.52),
                    (0.115, 0.128, -0.591),
                    (0.045, 0.198, -0.656),
                ],
                [0.186, 0.234, 0.195, 0.122, 0],
                c,
                0.27,
            ),
            (
                [
                    (0.003, 0.85, 0.383),
                    (0.093, 0.769, 0.403),
                    (0.209, 0.681, 0.351),
                    (0.31, 0.574, 0.272),
                    (0.407, 0.477, 0.152),
                ],
                [0.072, 0.094, 0.093, 0.092, 0],
                lt(c, 0.268),
                -0.35,
            ),
        ]:
            k.lock(
                [hair.X(x * s, y, z) for x, y, z in path],
                width,
                0.038,
                tone,
                side=s * lean,
                n=6 if path[-1][2] > 0 else 5,
            )
    # Keep every upper tuft under the rolled edge. The opening is lower
    # over the temples than at the forehead.
    for v in mesh.v[start:]:
        x, y, z = (v - origin) / height
        level = 0.541 + 0.283 * (z + 0.014) / 0.51 - 0.063 * (x / 0.449) ** 2
        envelope = math.hypot(x / 0.431, (z + 0.023) / 0.497)
        if envelope > 0.985 and y > level - 0.042 and z > -0.26:
            scale = 1 + (0.981 / envelope - 1) * xf.sm(level - 0.042, level + 0.001, y)
            v[0] = origin[0] + x * scale * height
            v[2] = origin[2] + ((z + 0.023) * scale - 0.023) * height
    cap(mesh, origin, height)


def cap(mesh, o, h):
    """A double layer of rib knit. The turn-up arches over the parting,
    slopes behind the ears and rolls in under the crown."""
    wool = lin("#D2B99C")
    count = 16

    def ring(y, rx, depth, z, arch):
        r = oval(y, rx, depth, depth, count, cz=z, pw=2.06)
        r[:, 1] += arch * (r[:, 2] - z) / depth - 0.063 * arch / 0.295 * (r[:, 0] / rx) ** 2
        return r * h + o

    brim = [
        ring(*q)
        for q in [
            (0.595, 0.36, 0.448, -0.012, 0.265),
            (0.537, 0.401, 0.472, -0.012, 0.283),
            (0.537, 0.449, 0.510, -0.014, 0.283),
            (0.56, 0.453, 0.519, -0.014, 0.284),
            (0.719, 0.445, 0.510, -0.039, 0.275),
            (0.75, 0.431, 0.49, -0.053, 0.268),
            (0.755, 0.395, 0.459, -0.068, 0.256),
        ]
    ]
    mesh.shell(brim, [dk(wool, 0.58), lin("#754B36"), lt(wool, 0.025), wool, lt(wool, 0.07), dk(wool, 0.06)], HEAD)
    dome = [
        ring(*q)
        for q in [
            (0.704, 0.418, 0.474, -0.048, 0.257),
            (0.828, 0.405, 0.456, -0.077, 0.248),
            (0.966, 0.350, 0.389, -0.144, 0.21),
            (1.075, 0.255, 0.278, -0.201, 0.135),
            (1.13, 0.14, 0.163, -0.254, 0.075),
            (1.127, 0.059, 0.069, -0.287, 0.033),
        ]
    ]
    mesh.shell(dome, dk(wool, 0.038), HEAD, False, True)
    # Narrow channels follow the taper of the hat all the way to the crown.
    for rings, width in [(brim[3:6], 0.00145), (dome[1:5], 0.001)]:
        for j in range(count):
            strip = []
            for row in rings:
                tangent = xf.unit(row[(j + 1) % count] - row[j - 1])
                n = xf.unit(row[j] - o - [0, 0.60 * h, 0])
                center = row[j] + 0.0007 * n
                strip.extend([center - width * tangent, center + width * tangent])
            start = mesh.add_v(strip, HEAD)
            for i in range(len(rings) - 1):
                k = start + 2 * i
                mesh.add_f([k, k + 1, k + 3, k + 2], dk(wool, 0.28))
    hair.yarn3(mesh, o + np.array([0, 1.185, -0.447]) * h, 0.044, wool, {"crown_1": 1.0})
