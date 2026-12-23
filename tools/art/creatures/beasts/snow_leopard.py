"""Snow leopard, measured in shoulder heights. Front is +Z, all distances exported in metres."""

import itertools
from collections import Counter

import numpy as np
from chars.sculpt import Sculpt, lin, mix, wmix
from mathutils.bvhtree import BVHTree

from .clay import Clay
from .hunter import Beast, geometry, moves
from .kit import _face, fk, leaf, skin, smooth, xf

H = 0.64
FUR, WHITE, SHADE, SPOT, INK = map(lin, ("#E4D9CF", "#FFF4E4", "#B6ABA8", "#626472", "#24212B"))
SPEC = {"height": H, "budget": 6000, "notes": "Winter coat. Tail has three independently weighted sections."}
HEAD = {"head": 1.0}


def patch(mesh, points, color, normal=(0, 0, 1), w=HEAD):
    p = np.array(points)
    _face(mesh, mesh.add_v(p, w), p, [(tuple(range(len(p))), color)], normal)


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
            [0.20,0.11,-0.032],
            [0.18, 0.053, -0.032],
        ]
    ) * [s, 1, 1]
    core = np.array([s * 0.162, 0.138, -0.036])
    rings = [
        core + (rim - core) * a + [0, 0, d]
        for a, d in ((0.42, -0.054), (0.89, -0.033), (1, 0), (0.89, 0.023), (0.55, 0.024), (0.22, 0.007))
    ]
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
    c.egg((0.049, -0.057, 0.204), (0.058, 0.062, 0.073), HEAD, 0.012, both=True)
    c.egg((0.088, 0.096, 0.122), (0.072, 0.033, 0.038), HEAD, 0.014, xf.ry(29), both=True)
    c.egg((0.087, 0.055, 0.173), (0.050, 0.035, 0.031), HEAD, 0.008, xf.ry(30), both=True, cut=True)

    def paint(p, n):
        x, y, z = p
        if z > 0.167 and y < 0.001 or y < -0.083 and abs(x) > 0.09:
            return WHITE
        if abs(x) < 0.053 and z > 0.15:
            return mix(FUR, lin("#AD8A79"), 0.19)
        return mix(FUR, SHADE, 0.18 if y > 0 else 0.03)

    v, f = skin(head, c, 620, 0.0095, paint)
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
            ring.append(np.array(p) + 0.0026 * n)
        ctr = np.array(surface.ray_cast(o + n * 0.45, -n)[0]) + 0.004 * n
        for i in range(6):
            patch(head, [ctr, ring[i - 1], ring[i]], SPOT, n)
            patch(head, [ctr-0.017*n, ring[i], ring[i-1]], SPOT, -n)

    freckle(np.array([0, 0.146, 0.1]), (0, 0.8, 0.7), 0.044, 0.031)
    for s, k in ((1, "l"), (-1, "r")):
        ear(head, s, k)

        def q(x, y, z, sign=s):
            return np.array([x * sign, y, z])

        for x, y, z, a, b, tilt in (
            (0.070, 0.141, 0.098, 0.025, 0.007, -1.7),
            (0.102, 0.122, 0.103, 0.021, 0.006, -2.0),
            (0.063, 0.101, 0.147, 0.006, 0.016, -0.1),
            (0.033, 0.098, 0.166, 0.006, 0.016, 0.2),
            (0.13, 0.01, 0.133, 0.012, 0.018, 0.7),
            (0.168, 0.021, 0.093, 0.017, 0.029, -0.5),
            (0.177, -0.027, 0.094, 0.012, 0.013, -0.5),
        ):
            freckle(q(x, y, z), q(x * 5, y * 4, z * 6), a, b, tilt * s)
        # A low, arched upper lid over the gold iris. Taper both corners.
        n = xf.unit(q(.56,.02,.83))
        u = xf.unit(q(.83,0,-.56))
        center = q(.086,.059,.165)
        def lid(outline, color, lift, center=center, u=u, n=n):
            rim = [center + u*x + [0,y,0] + n*lift for x,y in outline]
            patch(head,rim,color,n)
            for i,point in enumerate(rim):
                patch(head,[center-n*.036,point,rim[i-1]],color,-n)
        lid([(-.037,-.031),(-.036,.005),(-.03,.019),(-.013,.028),(.011,.029),(.034,.026),
             (.053,.017),(.054,.012),(.039,.010),(.026,-.008),(.009,-.018),(-.017,-.021)],INK,0)
        lid([(-.028,-.010),(-.025,.008),(-.013,.016),(.009,.017),(.029,.011),(.021,-.004),
             (.009,-.012),(-.009,-.015)],lin("#FBE09B"),.0021)
        def disc(x,y,r):
            return [(x+np.cos(a)*r,y+np.sin(a)*r) for a in np.arange(10)*np.pi/5]
        lid(disc(-.003,.005,.0125),INK,.0042)
        lid(disc(-.010,.011,.0046),WHITE,.0063)
        # Down-turned cheek tufts and a split line between the chin and pads.
        leaf(head,q(.123,-.033,.143),q(.44,-.37,-1),.192,.076,q(1,.03,.41),WHITE,HEAD,.19,sink=.012,curl=.064)
        leaf(head,q(.123,-.043,.114),q(.2,-.91,-.6),.122,.087,q(.61,.01,.75),FUR,HEAD,.18,sink=.011,curl=.024)
        head.pole([q(0,-.088,.266),q(.026,-.101,.261),q(.063,-.112,.239),q(.081,-.107,.229),q(.102,-.087,.177)],
                  [.005,.0045,.004,.003,.0015],INK,5,HEAD,up=(0,1,0))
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
    nose = np.array(nose) * [.94,1,1]+ [0, 0, 0.009]
    for i in range(7):
        patch(head, [nose[i-1],nose[i],(0,-.042,.24)],INK,(0,0,-1))
        patch(head, [nose[i - 1], nose[i], (0, -0.036, 0.31)], lin("#A37263") if i in (1, 2, 3) else INK)
    head.pole([(0, -0.057, 0.287), (0, -0.073, 0.272), (0, -0.09, 0.26)], [0.006, 0.004, 0.005], INK, 5, HEAD)
    S.merge(head, np.diag([1.055, 1.055, 1.09]), (0, 1.11, 0.575))


def coat(S):
    # A continuous surface through the shoulders, haunches, toes and tail root.
    c = Clay(0.029)
    hips, spine, chest, neck = ({n: 1.0} for n in ("hips", "spine", "chest", "neck"))
    c.egg((0, 0.738, 0.14), (0.246, 0.258, 0.39), {"chest": 0.68, "spine": 0.32}, 0.047)
    c.egg((0, 0.776, -0.165), (0.216, 0.229, 0.424), spine, 0.067)
    c.egg((0, 0.775, -0.491), (0.255, 0.21, 0.273), hips, 0.05)
    c.limb((0, 0.931, -0.49), (0, 0.93, 0.204), (0.118, 0.063), (0.14, 0.07), (hips, spine), 0.038)
    c.egg((0, 0.786, 0.303), (0.211, 0.258, 0.168), chest, 0.05)
    c.limb((0, 0.886, 0.225), (0, 1.086, 0.558), (0.255, 0.234), (0.19, 0.168), (chest, neck), 0.052)
    c.egg((0, 1.065, 0.488), (0.192, 0.181, 0.22), {"neck": 0.65, "head": 0.35}, 0.035)
    for end, row, anchor in (
        (
            "front",
            [
                (0.299, 0.78, 0.141, 0.174),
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
        if z > 0.36 and y < 0.96 and abs(x) < (y - 0.52) * 0.5:
            return mix(FUR, WHITE, 0.76)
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
    spots(S)
    for z, bone in ((0.313, "front"), (-0.576, "hind")):
        for s, k in ((1, "l"), (-1, "r")):
            w = {bone + "_foot_" + k: 1.0}
            for i in (-1.5, -0.5, 0.5, 1.5):
                x = 0.1725 * s + i * 0.064
                reach = z + 0.185 - (0.026 if abs(i) > 1 else 0)
                S.pole(
                    [(x, 0.067, z + 0.058), (x, 0.055, reach - 0.047), (x, 0.036, reach - 0.018), (x, 0.021, reach)],
                    [(0.04, 0.035), (0.042, 0.051), (0.037, 0.035), (0.026, 0.02)],
                    WHITE,
                    7,
                    w,
                    up=(0, 1, 0),
                )
                S.pole(
                    [(x, 0.06, reach - 0.02), (x, 0.031, reach - 0.002), (x, 0.008, reach - 0.002)],
                    [0.011, 0.009, 0.006],
                    SPOT,
                    5,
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
            (0.906, 0.032, 0.048),
            (0.852, 0.193, 0.047),
            (0.709, 0.229, 0.065),
            (0.725, -0.014, 0.039),
            (0.862, -0.115, 0.056),
            (0.781, -0.246, 0.05),
            (0.852, -0.422, 0.062),
            (0.765, -0.62, 0.054),
            (0.89, -0.586, 0.05),
            (0.68, -0.168, 0.021),
            (0.627, -0.512, 0.062),
            (0.56, -0.647, 0.044),
            (0.494, -0.46, 0.041),
            (0.41, -0.534, 0.029),
            (0.297, -0.65, 0.04),
            (0.509, 0.331, 0.042),
            (0.391, 0.203, 0.044),
            (0.28, 0.311, 0.037),
            (0.586, -0.846, 0.066),
            (0.395, -0.926, 0.071),
            (0.255, -1.055, 0.052),
            (0.208, -1.247, 0.118),
        ):
            add((s, y, z), (-s, 0, 0), r)
        for x, y, r in (
            (0.241, 0.931, 0.039),
            (0.264, 0.739, 0.04),
            (0.292, 0.838, 0.029),
            (0.174, 0.503, 0.055),
            (0.223, 0.362, 0.039),
            (0.134, 0.209, 0.037),
        ):
            add((s * x, y, 1), (0, 0, -1), r)
        for z in (0.205, -0.255, -0.515):
            add((s * 0.128, 1.5, z), (0, -1, 0), 0.064)
    for z in (0.29, -0.038, -0.431, -1.24):
        add((0, 1.45, z), (0, -1, 0), 0.078)
    for y in (0.762, 0.563, 0.325):
        add((0, y, -2), (0, 0, 1), 0.072)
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
        cuts = {}
        distances = list(np.linalg.norm(np.array(S.v) - center, axis=1))
        if min(distances) > r * 0.85:
            center = S.v[np.argmin(distances)]
            distances = list(np.linalg.norm(np.array(S.v) - center, axis=1))
        faces, S.f = S.f, []
        for face in faces:
            tri, cols, _, _ = face
            if min(distances[i] for i in tri) >= r:
                S.f.append(face)
                continue
            inside = [distances[i] < r for i in tri]
            if all(inside):
                S.add_f(tri, SPOT)
                continue
            unique = inside.count(True) == 1
            index = inside.index(unique)
            i, j, k = [tri[(index + d) % 3] for d in range(3)]
            for v in (j, k):
                key = tuple(sorted((i, v)))
                if key not in cuts:
                    delta = S.v[v] - S.v[i]
                    q = S.v[i] - center
                    b = q @ delta
                    t = (-b + (1 if unique else -1) * np.sqrt(max(0, b * b - (delta @ delta) * (q @ q - r * r)))) / (
                        delta @ delta
                    )
                    t = np.clip(t, 0.012, 0.988)
                    cuts[key] = S.add_v([S.v[i] + t * delta], wmix(S.w[i], S.w[v], t))
            a, b = (cuts[tuple(sorted((i, v)))] for v in (j, k))
            S.add_f((i, a, b), SPOT if unique else cols[0])
            S.add_f((a, j, k), cols[0] if unique else SPOT)
            S.add_f((a, k, b), cols[0] if unique else SPOT)


def tail_balance(sk, S, name, clip):
    # First swing the tail as a counterbalance. Then find the smallest extra
    # elevation that clears the ground, including the brush at full flexion.
    t = clip["t"] / clip["t"][-1]
    rot = clip["rot"]
    wave = lambda offset: np.sin(2 * np.pi * (t - offset))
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
    # At the mirror plane the decimator can leave two coincident triangles
    # with opposing normals. Neither is an exterior face of the solid.
    faces = [tuple(sorted(tuple(S.v[i]) for i in f[0])) for f in S.f]
    counts = Counter(faces)
    S.f = [f for f, key in zip(S.f, faces, strict=True) if counts[key] == 1]
    clips, _, _ = moves(sk, H, 1.05, 7.5, 21, 22, head=3, duty=(0.53, 0.53), gallop=(0.093, 0.093), want=("jump",))
    for name, clip in clips.items():
        tail_balance(sk, S, name, clip)
    # The broad heel lands before the toe. Let the body rise the last few
    # millimetres at contact, keeping the root stationary for gameplay.
    jump = clips["jump"]
    # Resolve the rotation of the heel through the landing at 60 Hz. Between
    # the original keys a bent limb extends slightly as its joints interpolate.
    times = np.linspace(0, jump["t"][-1], round(jump["t"][-1] * 60) + 1)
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
    jump["pos"]["hips"][:, 1] -= minimum
    return sk, S, clips, {"walk": 1.05, "run": 7.5}
