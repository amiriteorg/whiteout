"""Snow leopard, measured in shoulder heights. Front is +Z, all distances exported in metres."""

import itertools
from collections import Counter

import numpy as np
from chars.sculpt import Sculpt, lin, mix, wmix
from mathutils.bvhtree import BVHTree

from .clay import Clay
from .hunter import Beast, geometry, moves
from .kit import fk, skin, smooth, xf

H = 0.64
FUR, WHITE, SHADE, SPOT, INK = map(lin, ("#E4D9CF", "#FFF4E4", "#B6ABA8", "#626472", "#24212B"))
SPEC = {"height": H, "budget": 6000, "notes": "Winter coat. Tail has three independently weighted sections."}
HEAD = {"head": 1.0}


def detail(mesh, rim, front, back, normal, color):
    # Closed, tapered inlays. Winding follows the entire rim, including the
    # concave corners of the eyelids. The back point sits inside the skull.
    base = mesh.add_v([front, back, *rim], HEAD)
    offsets = np.asarray(rim) - front
    flip = np.cross(np.roll(offsets, 1, axis=0), offsets).sum(axis=0) @ normal < 0
    for i in range(len(rim)):
        a, b = base + 2 + (i - 1) % len(rim), base + 2 + i
        if flip:
            a, b = b, a
        mesh.add_f([base, a, b], color[i] if isinstance(color, list) else color)
        mesh.add_f([base + 1, b, a], color[0] if isinstance(color, list) else color)


def ear(mesh, s, k):
    # Rolled rim, pale fur on the front and an inset warm concha, charcoal rear.
    w = {"ear_" + k: 1.0}
    rim = np.array(
        [
            [0.087, 0.114, -0.006],
            [0.106, 0.167, -0.017],
            [0.148, 0.203, -0.024],
            [0.17, 0.206, -0.028],
            [0.19, 0.196, -0.030],
            [0.203, 0.174, -0.032],
            [0.205, 0.147, -0.032],
            [0.20, 0.11, -0.032],
            [0.18, 0.053, -0.032],
        ]
    ) * [s, 1, 1]
    core = np.array([s * 0.162, 0.138, -0.036])
    rings = [
        core + (rim - core) * a + [0, 0, d]
        for a, d in ((0.42, -0.054), (0.89, -0.033), (1, 0), (0.89, 0.023), (0.55, 0.024), (0.22, 0.007))
    ]
    rings = [core + (r - core) @ xf.ry(16 * s).T for r in rings]
    mesh.shell(rings, [SPOT, SPOT, lin("#4C4952"), FUR, lin("#BBA090")], w, True, True, capcol=SPOT)


def face(S):
    # The bridge and the two whisker pads meet under the nose. The cheek breaks
    # away from the narrower cranium below eye level.
    head = Sculpt()
    c = Clay(0.018)
    c.egg((0, 0.026, -0.012), (0.193, 0.161, 0.191), HEAD, 0.023)
    c.egg((0.113, -0.015, 0.026), (0.104, 0.085, 0.121), HEAD, 0.027, both=True)
    c.egg((0.127, -0.032, 0.088), (0.087, 0.061, 0.082), HEAD, 0.016, both=True)
    c.egg((0, -0.071, 0.098), (0.103, 0.091, 0.095), HEAD, 0.03)
    c.limb((0, 0.074, 0.144), (0, -0.027, 0.255), (0.061, 0.041), (0.048, 0.037), HEAD, 0.018)
    c.egg((0.047, -0.057, 0.204), (0.056, 0.060, 0.073), HEAD, 0.012, both=True)
    c.egg((0.088, 0.096, 0.122), (0.072, 0.033, 0.038), HEAD, 0.014, xf.ry(29), both=True)
    c.egg((0.087, 0.055, 0.173), (0.045, 0.033, 0.028), HEAD, 0.008, xf.ry(30), both=True, cut=True)

    def paint(p, n):
        x, y, z = p
        if z > 0.167 and y < 0.001 or y < -0.083 and abs(x) > 0.09:
            return WHITE
        if abs(x) < 0.053 and z > 0.15:
            return mix(FUR, lin("#AD8A79"), 0.19)
        return mix(FUR, SHADE, 0.18 if y > 0 else 0.03)

    v, f = skin(head, c, 640, 0.009, paint)
    remove_mirror_faces(head)
    surface = BVHTree.FromPolygons(v, f, all_triangles=True)

    def freckle(o, direction, width, height, angle=0):
        n = xf.unit(np.array(direction, float))
        u = xf.unit(np.cross([0, 1, 0], n))
        b = np.cross(n, u)
        ring = []
        for a in np.arange(6) * np.pi / 3:
            delta = u * (width * np.cos(a) + angle * height * np.sin(a)) + b * height * np.sin(a)
            p, _, _, _ = surface.ray_cast(o + n * 0.45 + delta, -n)
            if p is None:
                return
            ring.append(np.array(p) + 0.003 * n)
        ctr = np.array(surface.ray_cast(o + n * 0.45, -n)[0]) + (0.010 if n[2] < 0 else 0.0056) * n
        detail(head, ring, ctr, ctr - 0.017 * n, n, SPOT)

    freckle(np.array([0, 0.146, 0.1]), (0, 0.8, 0.7), 0.044, 0.031)
    freckle(np.array([0, 0.148, -0.10]), (0, 0.66, -0.81), 0.048, 0.038)
    for s, k in ((1, "l"), (-1, "r")):
        ear(head, s, k)
        freckle(np.array([0.078 * s, 0.098, -0.15]), (s * 0.42, 0.4, -1), 0.034, 0.024, -0.7 * s)

        def q(x, y, z, sign=s):
            return np.array([x * sign, y, z])

        for x, y, z, a, b, tilt in (
            (0.070, 0.141, 0.098, 0.025, 0.007, -1.7),
            (0.109, 0.116, 0.103, 0.015, 0.006, -1.6),
            (0.063, 0.101, 0.147, 0.006, 0.016, -0.1),
            (0.033, 0.098, 0.166, 0.006, 0.016, 0.2),
            (0.13, 0.01, 0.133, 0.012, 0.018, 0.7),
            (0.168, 0.021, 0.093, 0.017, 0.029, -0.5),
            (0.177, -0.027, 0.094, 0.012, 0.013, -0.5),
        ):
            freckle(q(x, y, z), q(x * 5, y * 4, z * 6), a, b, tilt * s)
        # A low, arched upper lid over the gold iris. Taper both corners.
        n = xf.unit(q(0.56, 0.02, 0.83))
        u = xf.unit(q(0.83, 0, -0.56))
        center = q(0.086, 0.059, 0.165)

        def lid(outline, color, lift, center=center, u=u, n=n):
            rim = [center + u * x + [0, y, 0] + n * lift for x, y in outline]
            c = np.mean(rim, axis=0)
            detail(head, rim, c, c - n * (0.034 - lift * 2), n, color)

        lid(
            [
                (-0.037, -0.031),
                (-0.036, 0.005),
                (-0.03, 0.019),
                (-0.013, 0.028),
                (0.011, 0.029),
                (0.034, 0.026),
                (0.053, 0.017),
                (0.054, 0.012),
                (0.039, 0.010),
                (0.026, -0.008),
                (0.009, -0.018),
                (-0.017, -0.021),
            ],
            INK,
            0,
        )
        lid(
            [
                (-0.028, -0.010),
                (-0.025, 0.008),
                (-0.013, 0.016),
                (0.009, 0.017),
                (0.029, 0.011),
                (0.021, -0.004),
                (0.009, -0.012),
                (-0.009, -0.015),
            ],
            lin("#FBE09B"),
            0.0021,
        )

        def disc(x, y, r):
            return [(x + np.cos(a) * r, y + np.sin(a) * r) for a in np.arange(10) * np.pi / 5]

        lid(disc(-0.003, 0.005, 0.0125), INK, 0.0042)
        lid(disc(-0.010, 0.011, 0.0046), WHITE, 0.0063)
        # Down-turned cheek tufts and a split line between the chin and pads.
        # Two swept planes taper into each ruff. The upper fold extends
        # back past the zygoma, while the lower tuft frames the chin.
        for points, ridge, inner, color in (
            (
                [
                    (0.062, -0.058, 0.201),
                    (0.130, -0.017, 0.182),
                    (0.209, -0.024, 0.116),
                    (0.222, -0.059, 0.017),
                    (0.208, -0.126, -0.053),
                    (0.145, -0.097, 0.087),
                ],
                (0.183, -0.047, 0.156),
                (0.121, -0.046, 0.058),
                WHITE,
            ),
            (
                [
                    (0.074, -0.068, 0.173),
                    (0.136, -0.041, 0.16),
                    (0.177, -0.075, 0.114),
                    (0.167, -0.139, 0.019),
                    (0.111, -0.103, 0.10),
                ],
                (0.151, -0.088, 0.141),
                (0.099, -0.064, 0.047),
                mix(FUR, WHITE, 0.45),
            ),
        ):
            detail(head, [q(*p) for p in points], q(*ridge), q(*inner), q(0.74, 0, 0.68), color)
        head.pole(
            [
                q(0, -0.088, 0.266),
                q(0.026, -0.101, 0.261),
                q(0.063, -0.112, 0.239),
                q(0.081, -0.107, 0.229),
                q(0.102, -0.087, 0.177),
            ],
            [0.005, 0.0045, 0.004, 0.003, 0.0015],
            INK,
            5,
            HEAD,
            up=(0, 1, 0),
        )
    head.pole(
        [(0, -0.116, 0.115), (0, -0.13, 0.182), (0, -0.126, 0.223), (0, -0.113, 0.247)],
        [(0.082, 0.043), (0.071, 0.045), (0.058, 0.04), (0.033, 0.017)],
        WHITE,
        8,
        {"jaw": 1.0},
        up=(0, 1, 0),
    )
    # Nose leather, nostrils, philtrum.
    nose = [
        (-0.053, -0.021, 0.265),
        (-0.033, -0.015, 0.287),
        (0.033, -0.015, 0.287),
        (0.053, -0.021, 0.265),
        (0.038, -0.049, 0.276),
        (0, -0.069, 0.278),
        (-0.038, -0.049, 0.276),
    ]
    nose = np.array(nose) * [0.94, 1, 1] + [0, 0, 0.009]
    detail(
        head,
        nose,
        np.array([0, -0.036, 0.31]),
        (0, -0.042, 0.24),
        (0, 0, 1),
        [lin("#A37263") if i in (1, 2, 3) else INK for i in range(7)],
    )
    head.pole([(0, -0.057, 0.287), (0, -0.073, 0.272), (0, -0.09, 0.26)], [0.006, 0.004, 0.005], INK, 5, HEAD)
    S.merge(head, np.diag([1.055, 1.055, 1.09]), (0, 1.11, 0.575))


def remove_mirror_faces(S):
    # At the mirror plane the decimator can leave two coincident triangles
    # with opposing normals. Neither is an exterior face of the solid.
    faces = [tuple(sorted(tuple(S.v[i]) for i in f[0])) for f in S.f]
    counts = Counter(faces)
    S.f = [f for f, key in zip(S.f, faces, strict=True) if counts[key] == 1]


def coat(S):
    # A continuous surface through the shoulders, haunches, toes and tail root.
    c = Clay(0.029)
    hips, spine, chest, neck = ({n: 1.0} for n in ("hips", "spine", "chest", "neck"))
    c.egg((0, 0.738, 0.14), (0.246, 0.258, 0.39), {"chest": 0.68, "spine": 0.32}, 0.047)
    c.egg((0, 0.776, -0.165), (0.216, 0.229, 0.424), spine, 0.067)
    c.egg((0, 0.775, -0.491), (0.255, 0.21, 0.273), hips, 0.05)
    c.limb((0, 0.931, -0.49), (0, 0.93, 0.204), (0.118, 0.063), (0.14, 0.07), (hips, spine), 0.038)
    c.egg((0, 0.786, 0.303), (0.178, 0.277, 0.179), chest, 0.05)
    c.limb((0, 0.886, 0.225), (0, 1.086, 0.558), (0.234, 0.225), (0.19, 0.168), (chest, neck), 0.052)
    c.egg((0, 1.065, 0.488), (0.192, 0.181, 0.22), {"neck": 0.65, "head": 0.35}, 0.035)
    for end, row, anchor in (
        (
            "front",
            [
                (0.299, 0.78, 0.148, 0.172),
                (0.246, 0.532, 0.113, 0.137),
                (0.295, 0.266, 0.103, 0.095),
                (0.316, 0.103, 0.093, 0.083),
            ],
            chest,
        ),
        (
            "hind",
            [
                (-0.516, 0.78, 0.137, 0.188),
                (-0.425, 0.56, 0.117, 0.146),
                (-0.62, 0.29, 0.078, 0.099),
                (-0.576, 0.098, 0.078, 0.084),
            ],
            hips,
        ),
    ):
        upper, lower, cannon, foot = ({end + "_" + b + "_l": 1.0} for b in ("upper", "lower", "cannon", "foot"))
        x = 0.1725
        a, b, d, e = [(x, y, z) for z, y, _, _ in row]
        r, t, u, v = [p[2:] for p in row]
        c.egg(
            (x, 0.75, a[2]),
            (r[0] * 1.09, 0.314 if end == "front" else 0.25, r[1] * 1.15),
            wmix(anchor, upper, 0.45),
            0.049,
            xf.rx(12 if end == "front" else -21),
            both=True,
        )
        c.limb(a, b, r, t, upper, 0.04, both=True)
        c.limb(b, d, t, u, lower, 0.028, both=True)
        c.limb(d, e, u, v, cannon, 0.022, both=True)
        c.egg((x, 0.072, e[2] + 0.051), (0.125, 0.076, 0.132), foot, 0.026, both=True, pw=2.55)
    # Downward curve with a broad, blunt, upturned brush.
    tail = [
        (0.812, -0.65, 0.095),
        (0.685, -0.791, 0.108),
        (0.428, -0.888, 0.111),
        (0.269, -0.987, 0.124),
        (0.184, -1.14, 0.151),
        (0.18, -1.31, 0.168),
    ]
    weights = [
        {"tail_1": 1.0},
        {"tail_1": 1.0},
        {"tail_2": 1.0},
        {"tail_2": 0.37, "tail_3": 0.63},
        {"tail_3": 1.0},
        {"tail_3": 1.0},
    ]
    for i, ((y, z, r), (yy, zz, rr)) in enumerate(itertools.pairwise(tail)):
        c.limb((0, y, z), (0, yy, zz), r, rr, (weights[i], weights[i + 1]), 0.033, fore=(1, 0, 0))

    def paint(p, n):
        x, y, z = p
        if z < -0.87:
            return mix(FUR, SHADE, 0.18 if n[1] > 0.2 else 0.46)
        if z > 0.32 and abs(x) < 0.205 and 0.48 < y < 1.005:
            return mix(FUR, lin("#BC9D7C"), 0.30)
        if abs(x) < 0.13 and y < 0.50 and z < 0:
            return mix(FUR, lin("#846B54"), 0.76)
        if y < 0.14 or n[1] < -0.5 and -0.4 < z < 0.44:
            return WHITE
        return mix(FUR, SHADE, max(0, n[1]) * 0.37)

    skin(S, c, 1690, 0.0225, paint)
    for i, p in enumerate(S.v):
        if p[1] < 0.05 and p[2] > -0.82:
            p[1] = max(0, p[1] - 0.015)
            p[2] = min(p[2], (0.313 if p[2] > 0 else -0.576) + 0.185)
            side = "l" if p[0] > 0 else "r"
            S.w[i] = {("hind" if p[2] < 0 else "front") + "_foot_" + side: 1.0}
    remove_mirror_faces(S)
    # Give the breast a ridge and two cream chevrons, inlaid in the same
    # skin so the pattern follows the forelegs as the shoulders roll.
    for p in S.v:
        if p[2] > 0.32:
            p[2] += 0.028 * max(0, 1 - abs(p[0]) / 0.16) * max(0, 1 - abs(p[1] - 0.68) / 0.25)
    for low, high, shade in [(0.536, 0.775, 0.47), (0.626, 0.748, 1.0)]:
        x, y, z = np.array(S.v).T
        level = y - 0.92 * abs(x)
        distances = np.maximum.reduce([low - level, level - high, abs(x) - 0.163, 0.358 - z])
        inlay(S, distances, 0, mix(FUR, WHITE, shade))
    spots(S)

    for z, bone in ((0.313, "front"), (-0.576, "hind")):
        for s, k in ((1, "l"), (-1, "r")):
            w = {bone + "_foot_" + k: 1.0}
            for i in (-1.5, -0.5, 0.5, 1.5):
                x = 0.1725 * s + i * 0.067
                reach = z + 0.185 - (0.026 if abs(i) > 1 else 0)
                S.pole(
                    [(x, 0.067, z + 0.058), (x, 0.055, reach - 0.047), (x, 0.036, reach - 0.018), (x, 0.021, reach)],
                    [(0.034, 0.035), (0.039, 0.048), (0.037, 0.035), (0.026, 0.02)],
                    WHITE,
                    7,
                    w,
                    up=(0, 1, 0),
                )
                S.pole(
                    [(x, 0.054, reach - 0.029), (x, 0.035, reach + 0.005), (x, 0.010, reach + 0.004)],
                    [0.009, 0.010, 0.007],
                    mix(SPOT, INK, 0.48),
                    4,
                    w,
                    up=(1, 0, 0),
                )


def spots(S):
    # Inset separate panels in the actual coat. Neighbouring facets share the
    # same edge splits and interpolated skin weights even at full extension.
    P = np.array(S.v)
    tree = BVHTree.FromPolygons(P, [f[0] for f in S.f], all_triangles=True)
    sites = []

    def add(o, d, radius):
        p = tree.ray_cast(o, d)[0]
        if p is not None:
            sites.append((np.array(p), radius))

    for s in (-1, 1):
        for y, z, r in (
            (1.10, 0.36, 0.039),
            (0.99, 0.361, 0.036),
            (1.023, 0.211, 0.05),
            (0.917, 0.033, 0.061),
            (0.858, 0.182, 0.055),
            (0.709, 0.229, 0.065),
            (0.725, -0.014, 0.039),
            (0.853, -0.124, 0.059),
            (0.804, -0.28, 0.059),
            (0.813, -0.498, 0.063),
            (0.905, -0.635, 0.047),
            (0.68, -0.168, 0.021),
            (0.670, -0.381, 0.067),
            (0.591, -0.553, 0.052),
            (0.518, -0.416, 0.043),
            (0.427, -0.586, 0.038),
            (0.509, 0.331, 0.042),
            (0.385, 0.177, 0.048),
            (0.29, 0.33, 0.046),
            (0.625, -0.828, 0.074),
            (0.404, -0.906, 0.067),
            (0.259, -1.041, 0.051),
            (0.204, -1.232, 0.132),
        ):
            add((s, y, z), (-s, 0, 0), r)
        for x, y, r in (
            (0.199, 0.939, 0.044),
            (0.217, 0.726, 0.050),
            (0.293, 0.858, 0.033),
            (0.186, 0.492, 0.058),
            (0.223, 0.362, 0.039),
            (0.134, 0.209, 0.037),
        ):
            add((s * x, y, 1), (0, 0, -1), r)
        for z in (0.126, -0.278, -0.574):
            add((s * 0.107, 1.5, z), (0, -1, 0), 0.064)
    for z in (0.435, -0.092, -1.24):
        add((0, 1.45, z), (0, -1, 0), 0.078)
    add((0, 0.222, -2), (0, 0, 1), 0.123)
    for y in (0.783, 0.586, 0.366):
        add((0, y, -2), (0, 0, 1), 0.09)
    # Split each affected facet once per boundary. Paint whole interior facets.
    for center, r in sites:
        # Split an edge that crosses the entire spot. Both ends can be outside
        # while its middle lies inside, leaving a pale slash across the spot.
        d = np.linalg.norm(np.array(S.v) - center, axis=1)
        split = {}
        for tri, *_ in S.f:
            if min(d[i] for i in tri) > r + 0.10:
                continue
            for i, j in zip(tri, tri[1:] + tri[:1]):
                if i > j or min(d[i], d[j]) < r:
                    continue
                a = S.v[j] - S.v[i]
                t = (center - S.v[i]) @ a / (a @ a)
                if 0.01 < t < 0.99 and np.linalg.norm(S.v[i] + a * t - center) < 0.9 * r:
                    split[i, j] = S.add_v([S.v[i] + t * a], wmix(S.w[i], S.w[j], t))
        if split:
            stack, S.f = S.f, []
            while stack:
                f = stack.pop()
                tri, colors, em, sg = f
                for m in range(3):
                    a, b, c = tri[m:] + tri[:m]
                    index = split.get(tuple(sorted((a, b))))
                    if index is not None:
                        stack.extend([((a, index, c), colors, em, sg), ((index, b, c), colors, em, sg)])
                        break
                else:
                    S.f.append(f)
        distances = list(np.linalg.norm(np.array(S.v) - center, axis=1))
        if min(distances) > r * 0.85:
            center = S.v[np.argmin(distances)]
            distances = list(np.linalg.norm(np.array(S.v) - center, axis=1))
        inlay(S, distances, r, SPOT, center)


def inlay(S, distances, r, color, center=None):
    """Split each crossed edge once. Use exact sphere intersections for spots."""
    cuts = {}
    faces, S.f = S.f, []
    for face in faces:
        tri, cols, _, _ = face
        if min(distances[i] for i in tri) >= r:
            S.f.append(face)
            continue
        inside = [distances[i] < r for i in tri]
        if all(inside):
            S.add_f(tri, color)
            continue
        unique = inside.count(True) == 1
        index = inside.index(unique)
        i, j, k = [tri[(index + d) % 3] for d in range(3)]
        for v in (j, k):
            key = tuple(sorted((i, v)))
            if key not in cuts:
                delta = S.v[v] - S.v[i]
                if center is None:
                    t = (r - distances[i]) / (distances[v] - distances[i])
                else:
                    q = S.v[i] - center
                    b = q @ delta
                    t = (-b + (1 if unique else -1) * np.sqrt(max(0, b * b - (delta @ delta) * (q @ q - r * r)))) / (
                        delta @ delta
                    )
                t = np.clip(t, 0.012, 0.988)
                cuts[key] = S.add_v([S.v[i] + t * delta], wmix(S.w[i], S.w[v], t))
        a, b = (cuts[tuple(sorted((i, v)))] for v in (j, k))
        S.add_f((i, a, b), color if unique else cols[0])
        S.add_f((a, j, k), cols[0] if unique else color)
        S.add_f((a, k, b), cols[0] if unique else color)


def tail_balance(sk, S, name, clip):
    # First swing the tail as a counterbalance. Then find the smallest extra
    # elevation that clears the ground, including the brush at full flexion.
    t = clip["t"] / clip["t"][-1]
    rot = clip["rot"]

    def wave(offset):
        return np.sin(2 * np.pi * (t - offset))

    if name in ("idle", "look"):
        rot["tail_2"] = rot["tail_2"] @ xf.ry(5 * wave(0))
        rot["tail_3"] = rot["tail_3"] @ xf.ry(11 * wave(0.16))
    if name == "run":
        rot["tail_1"] = xf.rx(32 + 11 * wave(0.12))
        rot["tail_2"] = xf.rx(6 + 8 * wave(0.25))
        rot["tail_3"] = xf.rx(-6 + 7 * wave(0.38))
    if name == "jump":
        rot["tail_1"] = xf.rx(xf.pchip([0, 0.18, 0.38, 0.62, 0.85, 1], [4, 32, 41, 12, 24, 4], t))
    target = {"idle": 0.012, "look": 0.012, "walk": 0.04, "run": 0.06, "jump": 0.025}[name]
    tail = [i for i, w in enumerate(S.w) if all(b.startswith("tail_") for b in w)]
    pts = np.array([S.v[i] for i in tail])
    R, X = fk(sk, clip)
    # Express all three tail sections in the frame of the tail root.
    points = np.zeros((len(t), len(pts), 3))
    for i in (1, 2, 3):
        bone = "tail_" + str(i)
        weights = np.array([S.w[j].get(bone, 0.0) for j in tail])
        xyz = (pts - sk.J[bone]) @ xf.T(R[bone]) + (X[bone] - X["tail_1"])[:, None, :]
        points += (xyz @ R["tail_1"]) * weights[None, :, None]
    lo, hi = np.zeros_like(t), np.full_like(t, 55.0)
    for _ in range(10):
        mid = (lo + hi) * 0.5
        row = (R["tail_1"] @ xf.rx(mid))[:, 1]
        height = np.einsum("fvi,fi->fv", points, row).min(axis=1) + X["tail_1"][:, 1]
        lo, hi = np.where(height < target, mid, lo), np.where(height < target, hi, mid)
    lift = np.maximum(hi, smooth(hi, clip["loop"], 3))
    rot["tail_1"] = rot["tail_1"] @ xf.rx(lift)


def build():
    g = geometry(1.0, 1.38, (1.11, 0.575), 0.185, ((0.78, -0.72), (0.48, -0.88), (0.23, -1.10)), 1.0, 0.098)
    g.update(
        ear=(0.145, 1.23, 0.55),
        jaw=(0, 1.03, 0.69),
        neck=(0, 0.96, 0.354),
        front=[(0.282, 0.78), (0.203, 0.53), (0.284, 0.267), (0.313, 0.098)],
        hind=[(-0.51, 0.80), (-0.378, 0.56), (-0.62, 0.29), (-0.576, 0.098)],
    )
    for bone in g:
        g[bone] = np.asarray(g[bone]) * H
    sk = Beast(g)
    S = Sculpt()
    coat(S)
    face(S)
    S.v = [p * H for p in S.v]
    clips, _, _ = moves(sk, H, 1.05, 7.5, 21, 22, head=3, duty=(0.53, 0.53), gallop=(0.093, 0.093), want=("jump",))
    for name, clip in clips.items():
        tail_balance(sk, S, name, clip)
    # The broad heel lands before the toe. Let the body rise the last few
    # millimetres at contact, keeping the root stationary for gameplay.
    jump = clips["jump"]
    # Sample contact at twice the playback rate. Even between corrected
    # keys a bent limb extends slightly as its joints interpolate.
    times = np.linspace(0, jump["t"][-1], round(jump["t"][-1] * 120) + 1)
    i = np.clip(np.searchsorted(jump["t"], times) - 1, 0, len(jump["t"]) - 2)
    u = (times - jump["t"][i]) / (jump["t"][i + 1] - jump["t"][i])
    jump["rot"] = {k: xf.blend(r[i], r[i + 1], u) for k, r in jump["rot"].items()}
    jump["pos"] = {k: mix(p[i], p[i + 1], u[:, None]) for k, p in jump["pos"].items()}
    jump["t"] = times
    rotations, positions = fk(sk, jump)
    minimum = np.zeros(len(jump["t"]))
    for end in ("front", "hind"):
        for side in "lr":
            bone = end + "_foot_" + side
            sole = np.array([p for p, w in zip(S.v, S.w) if w.get(bone, 0) > 0.99])
            y = (sole - sk.J[bone]) @ rotations[bone][:, 1, :].T + positions[bone][:, 1]
            minimum = np.minimum(minimum, y.min(0))
    # Share the midpoint correction with both neighbours so a 60 Hz
    # import still clears the floor when its keys are interpolated.
    lift = -minimum[::2]
    extra = np.maximum(0, -minimum[1::2] - (lift[:-1] + lift[1:]) * 0.5)
    lift += np.maximum(np.r_[0, extra], np.r_[extra, 0])
    jump["t"] = times[::2]
    for group in ("rot", "pos"):
        jump[group] = {k: v[::2].copy() for k, v in jump[group].items()}
    jump["pos"]["hips"][:, 1] += lift
    return sk, S, clips, {"walk": 1.05, "run": 7.5}
