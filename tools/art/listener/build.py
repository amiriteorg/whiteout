"""The Still One (sentinel): somebody who stood on the ice listening until it had them.

  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python tools/art/listener/build.py -- IN.glb OUT.glb

Only the body is made here. The skeleton, all its clips, the blade it grows and the frost that comes and goes are taken from IN as they
are (tools/art/characters, tools/art/enemies), so nothing that plays or strikes changes. IN may be a file this has already been run on.
The flesh is rounded cones melted together and hollowed out; rags, ears and ice are cut from flat planes. Metres, y up, it faces +z.
"""
import json
import struct
import sys

import bpy
import numpy as np
import openvdb

IN, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
VOXEL, BAND = 0.005, 0.06
LOOSE = ("blade", "rime_hood", "rime_l", "rime_r")
rnd = np.random.default_rng(11)
V = lambda *a: np.array(a, float)
unit = lambda a: a / max(np.linalg.norm(a), 1e-9)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


SKIN, SKIN_D, BONE = lin("#7F8EA3"), lin("#4C586E"), lin("#A79F92")
HOLLOW, RED, RED_D, RED_ICE = lin("#0B0D15"), lin("#8E1322"), lin("#4A0E19"), lin("#C4202F")
CLOTH, CLOTH_D, CLOTH_L, RUST, RUST_D = lin("#2C2C3B"), lin("#1B1B27"), lin("#3E3F52"), lin("#8A3C2A"), lin("#5A2A23")
ICE, ICE_D, SNOW = lin("#A9DCE8"), lin("#5FA9C0"), lin("#DCE6F2")

# --- the file it goes into ----------------------------------------------------------------------------------------------
raw = open(IN, "rb").read()
n = struct.unpack("<I", raw[12:16])[0]
G, B = json.loads(raw[20:20 + n]), raw[28 + n:]
KIND = {5126: "<f4", 5123: "<u2", 5122: "<i2", 5121: "u1", 5120: "i1", 5125: "<u4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(k):
    a = G["accessors"][k]
    v = G["bufferViews"][a["bufferView"]]
    w = WIDE[a["type"]]
    t = np.dtype(KIND[a["componentType"]])
    at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = v.get("byteStride", w * t.itemsize)
    if stride == w * t.itemsize:
        return np.frombuffer(B, t, a["count"] * w, at).reshape(-1, w)
    return np.array([np.frombuffer(B, t, w, at + i * stride) for i in range(a["count"])])


prim = G["meshes"][0]["primitives"][0]
BONES = [G["nodes"][i]["name"] for i in G["skins"][0]["joints"]]
old = {k: read(i) for k, i in prim["attributes"].items()}
old_index = read(prim["indices"]).ravel().reshape(-1, 3)
main = old["JOINTS_0"][np.arange(len(old["JOINTS_0"])), old["WEIGHTS_0"].argmax(1)]
kept = np.isin(main, [BONES.index(b) for b in LOOSE])
kept_tris = old_index[kept[old_index].all(1)]

# --- flesh --------------------------------------------------------------------------------------------------------------
FLESH, CUTS = [], []  # (bone, from, to, radius, radius, softness, colour)
flip = lambda p: p * V(-1, 1, 1)
other = lambda b: b[:-2] + "_r" if b.endswith("_l") else b


def cone(bone, a, b, ra, rb, k=0.03, col=SKIN, both=False, into=None):
    into = FLESH if into is None else into
    a, b = np.array(a, float), np.array(b, float)
    into.append((bone, a, b, ra, rb, k, col))
    if both:
        into.append((other(bone), flip(a), flip(b), ra, rb, k, col))


def cut(bone, a, b, ra, rb, k=0.015, col=HOLLOW, both=False):
    cone(bone, a, b, ra, rb, k, col, both, CUTS)


cone("hips", (0, .945, -.015), (0, .885, -.005), .062, .055, .04, SKIN_D)
cone("hips", (.050, .965, -.012), (.088, .895, -.002), .034, .044, .03, SKIN_D, True)
cone("spine", (0, .95, -.040), (0, 1.13, -.052), .042, .044, .03, SKIN_D)
cone("spine", (.030, .97, -.02), (.052, 1.10, -.015), .024, .030, .03, SKIN_D, True)
for y in np.linspace(.96, 1.36, 9):  # the backbone stands out
    cone("spine" if y < 1.14 else "chest", (0, y, -.092 - .012 * np.sin((y - .96) * 7)), (0, y + .02, -.097 - .012 * np.sin((y - .96) * 7)), .013, .011, .010, BONE)
cone("chest", (.048, 1.15, -.018), (.060, 1.30, -.012), .080, .074, .05, SKIN, True)
cone("chest", (.03, 1.33, -.02), (.145, 1.345, -.012), .046, .036, .04, SKIN, True)
cone("chest", (.02, 1.350, .052), (.150, 1.358, .010), .012, .013, .012, SKIN, True)
cut("chest", (.010, 1.105, .095), (-.006, 1.270, .088), .058, .040, .014, RED_D)  # what is not there any more
cut("chest", (.006, 1.12, .038), (0, 1.255, .035), .046, .034, .014, RED_D)
cone("chest", (.008, 1.165, .012), (-.006, 1.215, .020), .030, .024, .006, RED_ICE)  # and what is
for side in (1, -1):  # ribs: closed on its right, forced open on its left
    for i, y in enumerate((1.135, 1.172, 1.209, 1.246, 1.283)):
        open_ = (.075, .105, .115, .090, .040)[i] if side > 0 else (.012, .0, .0, .008, .0)[i]
        w = (.104, .118, .124, .122, .112)[i]
        path = [V(side * .050, y + .035, -.085), V(side * w, y + .012, -.030), V(side * (w + open_ * .25), y - .008, .045), V(side * (.052 + open_), y - .024, .112 + open_ * .32)]
        if side < 0 and i == 1:
            path = path[:3]  # one of them is gone
        for q in range(len(path) - 1):
            cone("chest", path[q], path[q + 1], .0110 - .0022 * q, .0088 - .0022 * q, .006, BONE)

# neck and head: longer than it was, the jaw fallen open and frozen there
cone("neck", (0, 1.345, -.022), (0, 1.47, -.006), .040, .034, .03, SKIN)
cone("neck", (.040, 1.355, .025), (.014, 1.46, .018), .012, .010, .010, SKIN, True)
cone("head", (0, 1.655, -.030), (0, 1.645, .018), .090, .084, .05)
cone("head", (0, 1.610, .038), (0, 1.530, .052), .074, .050, .04)
cone("head", (.050, 1.565, .072), (.066, 1.570, .030), .020, .020, .02, SKIN, True)  # cheekbones
cone("head", (.022, 1.622, .112), (.060, 1.628, .080), .015, .012, .012, SKIN, True)  # brow
cone("head", (.040, 1.520, .034), (.021, 1.375, .078), .020, .018, .018, SKIN, True)  # the jaw, far too long
cone("head", (.020, 1.372, .080), (-.020, 1.372, .080), .019, .019, .015)
cone("head", (0, 1.60, .122), (0, 1.572, .132), .010, .012, .012)
cut("head", (.037, 1.600, .128), (.044, 1.594, .080), .027, .020, .008, HOLLOW, True)
cut("head", (0, 1.515, .125), (0, 1.415, .105), .021, .030, .010, RED_D)
cut("head", (0, 1.508, .080), (0, 1.420, .078), .019, .026, .010, HOLLOW)
cut("head", (.090, 1.515, .075), (.080, 1.480, .060), .024, .018, .02, SKIN_D, True)

cone("upper_arm_l", (.152, 1.342, -.008), (.160, 1.30, -.008), .040, .034, .03, SKIN, True)
cone("upper_arm_l", (.160, 1.30, -.008), (.191, 1.11, -.008), .032, .021, .03, SKIN, True)
cone("lower_arm_l", (.193, 1.105, -.020), (.194, 1.082, -.012), .027, .025, .02, SKIN_D, True)
cone("lower_arm_l", (.194, 1.075, -.008), (.228, .885, -.008), .026, .017, .02, SKIN, True)
cone("hand_l", (.229, .880, -.008), (.236, .815, -.002), .020, .027, .015, SKIN_D, True)
cone("upper_leg_l", (.088, .885, 0), (.088, .50, .004), .052, .030, .03, SKIN_D, True)
cone("lower_leg_l", (.088, .478, .010), (.088, .452, .008), .037, .034, .02, SKIN, True)
cone("lower_leg_l", (.088, .45, .0), (.088, .11, -.004), .031, .021, .03, SKIN_D, True)
cone("foot_l", (.088, .075, -.015), (.090, .032, .085), .030, .026, .02, SKIN_D, True)
FINGERS = [((.030, .030), .115), ((.014, .008), .135), ((.010, -.016), .130), ((.012, -.038), .105)]
TIPS = []
for s in (1, -1):
    hand = "hand_l" if s > 0 else "hand_r"
    for i, ((out, fwd), long) in enumerate(FINGERS):
        a = V(s * (.236 + out * .2), .808, fwd * .8)
        knee = a + V(s * out * .5, -long * .5, fwd * .35 + .010)
        end = a + V(s * out * .2, -long, fwd * .5 + .004)
        cone(hand, a, knee, .0115, .0100, .008, SKIN_D)
        cone(hand, knee, end, .0098, .0080, .006, SKIN_D)
        TIPS.append((hand, end, unit(end - knee), .17 + .05 * (i == 1) - .03 * (i == 3)))


def far(p, a, b, ra, rb):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


class Lump:
    """A field, the mesh drawn on it, and what colour and bone is nearest."""

    def __init__(self, cones, cuts, tris):
        self.cones, self.cuts = cones, cuts
        every = cones + cuts
        self.lo = np.min([np.minimum(c[1], c[2]) for c in cones], axis=0) - .16
        hi = np.max([np.maximum(c[1], c[2]) for c in cones], axis=0) + .16
        shape = np.ceil((hi - self.lo) / VOXEL).astype(int)
        self.field = np.full(shape, BAND, np.float32)
        for c in cones:
            self._add(c, False)
        for c in cuts:
            self._add(c, True)
        # the frozen heart stands free inside the hollow it was cut from
        for c in cones:
            if c[6] is RED_ICE or c[6] is BONE and c[0] == "chest":
                self._add(c, False)
        grid = openvdb.FloatGrid(BAND)
        grid.copyFromArray(self.field, tolerance=1e-4)
        p, t, q = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        self.points, self.tris = thin(p * VOXEL + self.lo, [list(map(int, f)) for f in q] + [list(map(int, f)) for f in t], tris)

    def _add(self, c, away):
        _, a, b, ra, rb, k, _ = c
        reach = max(ra, rb) + BAND
        i0 = np.maximum(((np.minimum(a, b) - reach - self.lo) / VOXEL).astype(int), 0)
        i1 = np.minimum(((np.maximum(a, b) + reach - self.lo) / VOXEL).astype(int) + 2, self.field.shape)
        g = np.stack(np.meshgrid(*[np.arange(i0[n], i1[n]) for n in range(3)], indexing="ij"), -1) * VOXEL + self.lo
        s = tuple(slice(i0[n], i1[n]) for n in range(3))
        d, o = np.minimum(far(g, a, b, ra, rb), BAND).astype(np.float32), self.field[s]
        if away:
            h = np.maximum(k - np.abs(o + d), 0) / k
            self.field[s] = np.maximum(o, -d) + h * h * k * .25
        else:
            h = np.maximum(k - np.abs(o - d), 0) / k
            self.field[s] = np.minimum(o, d) - h * h * k * .25

    def at(self, p):
        i = np.clip(np.round((p - self.lo) / VOXEL).astype(int), 0, np.array(self.field.shape) - 1)
        return self.field[i[:, 0], i[:, 1], i[:, 2]]

    def open_sky(self, p, nrm):
        """1 out in the open, down to 0 deep in a fold."""
        out = np.zeros(len(p))
        for d, w in ((.012, .35), (.025, .35), (.045, .30)):
            out += w * np.clip(self.at(p + nrm * d) / d, 0, 1)
        return out

    def colour(self, p):
        d = np.stack([far(p, *c[1:5]) for c in self.cones], 1)
        col = np.array([c[6] for c in self.cones])[d.argmin(1)]
        for c in self.cuts:
            inside = np.abs(far(p, *c[1:5])) < .006
            free = d[np.arange(len(p)), d.argmin(1)] < -.004  # on a cut face, not on the skin beside it
            col = np.where((inside & free)[:, None], c[6], col)
        for c in self.cones:
            if c[6] is RED_ICE or c[6] is BONE:
                col = np.where((np.abs(far(p, *c[1:5])) < .004)[:, None], c[6], col)
        return col

    def weights(self, p):
        names = sorted({c[0] for c in self.cones})
        near = np.full((len(p), len(names)), 9.0)
        for c in self.cones:
            k = names.index(c[0])
            near[:, k] = np.minimum(near[:, k], far(p, *c[1:5]))
        near = np.maximum(near, -.02)
        pull = np.exp(-(near - near.min(1, keepdims=True)) / .016)
        for side, sign in (("_l", 1), ("_r", -1)):
            pull[np.ix_(p[:, 0] * sign < -.015, np.array([m.endswith(side) for m in names]))] = 0
        full = np.zeros((len(p), len(BONES)))
        for k, m in enumerate(names):
            full[:, BONES.index(m)] = pull[:, k]
        return full


def thin(points, faces, tris):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new("m")
    mesh.from_pydata(points.tolist(), [], faces)
    ob = bpy.data.objects.new("m", mesh)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    m = ob.modifiers.new("thin", "DECIMATE")
    m.ratio = tris / sum(len(f) - 2 for f in faces)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="thin")
    mesh = ob.data
    mesh.calc_loop_triangles()
    return np.array([v.co[:] for v in mesh.vertices]), np.array([t.vertices[:] for t in mesh.loop_triangles])


# --- everything ends up here, one colour to a face ----------------------------------------------------------------------
OUT_P, OUT_N, OUT_C, OUT_W = [], [], [], []


def put(points, tris, colour, weights, normals=None, glow=0.0, soft=.6):
    """`colour` per face, `weights` per point as rows over BONES. Normals are rounded by `soft` where none are given."""
    a, b, c = (points[tris[:, i]] for i in range(3))
    flat = np.cross(b - a, c - a)
    area = np.linalg.norm(flat, axis=1, keepdims=True)
    ok = area[:, 0] > 1e-9
    tris, colour, flat = tris[ok], np.asarray(colour)[ok], (flat / np.maximum(area, 1e-12))[ok]
    if normals is None:
        normals = np.zeros_like(points)
        for i in range(3):
            np.add.at(normals, tris[:, i], flat)
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    w = weights / weights.sum(1, keepdims=True)
    for i in range(3):
        OUT_P.append(points[tris[:, i]])
        mixed = normals[tris[:, i]] * soft + flat * (1 - soft)
        OUT_N.append(mixed / np.linalg.norm(mixed, axis=1, keepdims=True))
        OUT_C.append(np.concatenate([colour, np.full((len(tris), 1), 1 - glow) if np.isscalar(glow) else 1 - glow[ok][:, None]], 1))
        OUT_W.append(w[tris[:, i]])
    order = np.arange(len(tris) * 3).reshape(3, -1).T.ravel()  # corners of a face side by side
    for L in (OUT_P, OUT_N, OUT_C, OUT_W):
        L[-3:] = [np.concatenate(L[-3:])[order]]


def weigh(spec, count=1):
    w = np.zeros((count, len(BONES)))
    for k, x in spec.items():
        w[:, BONES.index(k)] = x
    return w


body = Lump(FLESH, CUTS, 3000)
p, t = body.points, body.tris
mid = p[t].mean(1)
flat = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-9)
col = body.colour(mid)
glow = np.where((col == RED_ICE).all(1), .55, 0.0)
frost = (flat[:, 1] > .74) & (mid[:, 1] > 1.28) & (glow == 0)
col = np.where(frost[:, None], SNOW, col * (1 + rnd.uniform(-.07, .07, (len(t), 1))))
col = col * (.42 + .58 * body.open_sky(mid, flat))[:, None]
put(p, t, col, body.weights(p), glow=glow)

# the cowl: a torn shell round the skull, open in front, with the collar it hangs from
COWL, OPEN = [], []
cone("head", (0, 1.655, -.045), (0, 1.640, .025), .128, .120, .05, CLOTH, into=COWL)
cone("head", (0, 1.62, -.03), (0, 1.52, -.03), .124, .098, .05, CLOTH, into=COWL)
cone("head", (0, 1.74, -.06), (0, 1.735, -.155), .060, .022, .06, CLOTH, into=COWL)  # the point it falls back into
cone("neck", (0, 1.50, -.03), (0, 1.41, -.018), .094, .110, .05, CLOTH, into=COWL)
cone("chest", (.075, 1.385, -.020), (.150, 1.362, -.015), .058, .048, .05, CLOTH_D, True, COWL)
cone("head", (0, 1.650, -.040), (0, 1.640, .040), .112, .105, .01, HOLLOW, into=OPEN)
cone("head", (0, 1.62, -.02), (0, 1.52, -.02), .106, .082, .01, HOLLOW, into=OPEN)
cone("neck", (0, 1.50, -.02), (0, 1.36, -.012), .078, .084, .01, HOLLOW, into=OPEN)
cone("head", (0, 1.625, .16), (0, 1.500, .17), .108, .092, .01, CLOTH_L, into=OPEN)
cone("neck", (0, 1.500, .15), (0, 1.330, .125), .098, .088, .01, CLOTH_L, into=OPEN)
for q in ((.085, 1.70, .10, .018), (-.10, 1.66, .085, .024), (.112, 1.58, .06, .022), (-.105, 1.50, .06, .026), (.10, 1.44, .06, .022), (.02, 1.752, .08, .016)):
    cone("head", q[:3], q[:3], q[3], q[3], .004, CLOTH_D, into=OPEN)  # bites out of the edge
cowl = Lump(COWL, OPEN, 520)
p, t = cowl.points, cowl.tris
mid = p[t].mean(1)
flat = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-9)
inward = cowl.colour(mid)
col = np.where((flat[:, 1] > .84)[:, None], SNOW * .86, inward * (1 + rnd.uniform(-.10, .10, (len(t), 1))))
put(p, t, col * (.55 + .45 * cowl.open_sky(mid, flat))[:, None], cowl.weights(p), soft=.35)


# --- cut from planes ----------------------------------------------------------------------------------------------------
def spike(a, b, r, col, w, n=5, bend=V(0, 0, 0), glow=0.0, tip=None):
    """An icicle, a tooth, a splinter."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    u = unit(np.cross(d, V(.3, .2, .9)))
    v = np.cross(d, u)
    turn = rnd.uniform(0, 6.28)
    ring = lambda c, k: [c + (u * np.cos(turn + i * 6.283 / n) + v * np.sin(turn + i * 6.283 / n)) * k for i in range(n)]
    pts = ring(a, r) + ring(a * .55 + b * .45 + bend, r * .62) + [b]
    tr = []
    for i in range(n):
        j = (i + 1) % n
        tr += [[i, j, n + j], [i, n + j, n + i], [n + i, n + j, 2 * n]]
    tr = np.array(tr)
    shades = np.array([col, col * 1.12, (tip if tip is not None else col * 1.25)] * n) * (1 + rnd.uniform(-.10, .10, (len(tr), 1)))
    put(np.array(pts), tr, shades, np.repeat(weigh(w), len(pts), 0), glow=glow, soft=.1)


def leaf(points, widths, across, thick, cols, weigh_at, soft=.15):
    """A long flat thing with a ridge: an ear, a rag. `across` one direction, or one to a point; a width of 0 ends in a point."""
    pts, rows = [], len(points)
    across = [np.asarray(across, float)] * rows if np.ndim(across) == 1 else across
    for i, (c, w) in enumerate(zip(points, widths)):
        c = np.asarray(c, float)
        along = unit(np.asarray(points[min(i + 1, rows - 1)], float) - np.asarray(points[max(i - 1, 0)], float))
        x = unit(across[i] - along * (across[i] @ along))
        z = np.cross(x, along)
        k = thick * (1 if i < rows - 1 else .3)
        pts += [c - x * w, c + z * k, c + x * w, c - z * k]
    tr, co = [], []
    for i in range(rows - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            tr += [[a, a + 4, b + 4], [a, b + 4, b]]
            c = cols[i % len(cols)] * (1.0 if j in (0, 1) else .55)
            co += [c * rnd.uniform(.92, 1.08), c * rnd.uniform(.92, 1.08)]
    tr += [[0, 1, 2], [0, 2, 3]]
    co += [cols[0], cols[0]]
    pts = np.array(pts)
    m = np.concatenate([weigh_at(q) for q in pts])
    put(pts, np.array(tr), np.array(co), m, soft=soft)


solid = lambda spec: (lambda q: weigh(spec))
# ears: what they listened with. The left one is torn.
leaf([(.075, 1.590, -.005), (.150, 1.632, -.030), (.235, 1.690, -.075), (.330, 1.725, -.135)], [.030, .046, .032, .0], V(-.35, .9, .15), .010, [SKIN_D, SKIN, SKIN * .9], solid({"head": 1}))
leaf([(-.075, 1.590, -.005), (-.148, 1.625, -.030), (-.215, 1.668, -.070)], [.030, .044, .020], V(.35, .9, .15), .010, [SKIN_D, SKIN], solid({"head": 1}))
leaf([(-.200, 1.640, -.055), (-.250, 1.640, -.085), (-.285, 1.605, -.110)], [.010, .007, .0], V(.35, .9, .15), .005, [RED_D, RED_D * .8], solid({"head": 1}))
for x in (-.026, -.013, .001, .014, .027):  # teeth of ice, above and below
    spike((x, 1.532 - abs(x) * .3, .108 - abs(x) * .4), (x * .9, 1.494 + abs(x) * .5 - rnd.uniform(0, .022), .108 - abs(x) * .4), .0052, ICE, {"head": 1}, 4)
for x in (-.018, .003, .019):
    spike((x, 1.386, .096), (x * .9, 1.412 + rnd.uniform(0, .012), .104), .0050, ICE_D, {"head": 1}, 4)
for s in (1, -1):  # what is left of its eyes
    spike((s * .041, 1.596, .088), (s * .040, 1.596, .098), .0058, V(.75, .95, 1.0), {"head": 1}, 5, glow=.9)
# red ice run down out of the chest and frozen
for x, z, top, end, r in ((.010, .072, 1.135, .930, .013), (-.024, .066, 1.140, 1.010, .010), (.036, .060, 1.140, 1.045, .009), (-.006, .080, 1.128, 1.040, .008), (.052, .030, 1.120, 1.020, .008)):
    spike((x, top, z), (x * 1.1, end, z + .008), r, RED, {"spine": .5, "chest": .5}, 5, tip=RED_ICE)
for hand, at, d, long in TIPS:  # the fingers go on as ice
    spike(at - d * .012, at + d * long + V(0, 0, .010), .0088, ICE_D, {hand: 1}, 5, tip=ICE)
for s in (1, -1):  # it broke out of the lake and took some of it along
    foot = {"foot_l" if s > 0 else "foot_r": 1.0}
    for ang, out, high, r in ((.2, .055, .120, .034), (1.3, .060, .085, .030), (2.4, .050, .150, .032), (3.6, .055, .100, .034), (4.7, .060, .130, .030), (5.6, .065, .070, .028)):
        at = V(s * .088 + np.sin(ang) * out * .75, .0, .022 + np.cos(ang) * out * 1.5)
        spike(at, at + V(np.sin(ang) * .035, high, np.cos(ang) * .035), r, ICE_D, foot, 5, tip=ICE)


def skirt_weight(q):
    a = np.arctan2(q[0], q[2])
    y = q[1]
    low, high = np.clip((.62 - y) / .20, 0, 1), np.clip((y - .84) / .10, 0, 1)
    back = np.clip((abs(a) - 1.75) / .7, 0, 1)
    left = np.clip(.5 + q[0] / .08, 0, 1)
    w = {"hips": high}
    for name, share in (("coat_b", back), ("coat_l", (1 - back) * left), ("coat_r", (1 - back) * (1 - left))):
        w[name + "_1"] = (1 - high) * (1 - low) * share
        w[name + "_2"] = (1 - high) * low * share
    return weigh(w)


def cloak_weight(q):
    if q[1] > .94:
        t = np.clip((q[1] - 1.02) / .20, 0, 1)
        return weigh({"chest": t, "spine": (1 - t) * .7, "hips": (1 - t) * .3})
    return skirt_weight(q)


def rag(angle, top, end, r0, r1, wide, col, weigh_at, flat=.86, ice=True):
    """One strip of cloth, stiff with frost, ending in points."""
    s, c = np.sin(angle), np.cos(angle)
    rows = 5
    pts, ws, ac = [], [], []
    drift = rnd.uniform(-.035, .035)
    for i in range(rows):
        t = i / (rows - 1)
        r = r0 + (r1 - r0) * t ** .75 + (.012 if i % 2 else -.006)
        aa = angle + drift * t * 3
        pts.append(V(np.sin(aa) * r, top + (end - top) * t, np.cos(aa) * r * flat - .012))
        ws.append(wide * (1.0, 1.10, 1.06, .72, .0)[i])
        ac.append(V(np.cos(aa), rnd.uniform(-.12, .12), -np.sin(aa)))
    cols = [col, col * 1.12, col * .92, CLOTH_L * .8 if col is not RUST else RUST_D]
    leaf(pts, ws, ac, .008, cols, weigh_at)
    if ice:
        spike(pts[-1] + V(0, .035, 0), pts[-1] - V(0, rnd.uniform(.05, .11), 0), .0085, ICE_D, {BONES[int(weigh_at(pts[-1])[0].argmax())]: 1.0}, 4, tip=ICE)


for i, a in enumerate((.42, .78, 1.15, 1.52, 1.90, 2.28, 2.66, 3.04, 3.42, 3.80, 4.18, 4.55, 4.92, 5.30, 5.72)):  # round the hips, open before the legs
    rag(a, 1.015, (.30, .16, .24, .12, .34, .14, .20, .11, .22, .13, .36, .15, .27, .12, .42)[i], .098, .225 + .02 * (i % 3), .046, (CLOTH, CLOTH_D)[i % 2], skirt_weight, ice=i % 2 == 0)
for i, a in enumerate((1.75, 2.15, 2.60, 3.14, 3.68, 4.13, 4.53)):  # what is left of the cloak
    rag(a, 1.375, (.98, .72, .46, .30, .52, .80, 1.02)[i], .135, .255, .064, (CLOTH_L * .72, CLOTH)[i % 2], cloak_weight, .80, i % 2 == 1)
for s in (1, -1):  # over the shoulders
    up = "_l" if s > 0 else "_r"
    for i, (a, end) in enumerate(((.95, 1.20), (1.45, 1.13), (1.95, 1.17))):
        rag(a * s, 1.392, end, .105, .205, .042, (CLOTH, CLOTH_L * .72, CLOTH_D)[i], lambda q, up=up: weigh({"shoulder" + up: .55, "upper_arm" + up: .20 * (q[1] < 1.25), "chest": .45}), .62, False)
# the sash of the watch, rust, still knotted at the hip
sash = [V(-.118, 1.318, .040), V(-.105, 1.25, .085), V(-.045, 1.10, .098), V(.045, 1.04, .098), V(.088, 1.055, .085)]
leaf(sash, [.022, .024, .024, .024, .022], V(.3, .8, .1), .008, [RUST, RUST * .9], lambda q: weigh({"chest": np.clip((q[1] - 1.04) / .16, 0, 1) + .01, "spine": 1 - np.clip((q[1] - 1.04) / .16, 0, 1)}))
belt = [V(np.sin(a) * .100, 1.040, np.cos(a) * .088 - .010) for a in np.linspace(0, 6.283, 11)]
leaf(belt, [.024] * 11, V(0, 1, 0), .008, [RUST, RUST_D, RUST], solid({"hips": .5, "spine": .5}), .5)
chain = [("scarf_1", V(.085, 1.055, .108)), ("scarf_2", V(.090, .93, .150)), ("scarf_3", V(.095, .82, .172)), ("scarf_4", V(.100, .71, .188)), ("scarf_4", V(.106, .55, .200))]


def sash_weight(q):
    y = [c[1][1] for c in chain[:4]]
    k = int(np.clip(np.searchsorted([-v for v in y], -q[1]) - 1, 0, 3))
    return weigh({chain[k][0]: 1.0})


leaf([c[1] for c in chain], [.030, .036, .032, .034, .0], V(1, 0, -.2), .007, [RUST, RUST * 1.1, RUST * .85, RUST_D], sash_weight)

# --- into the file -------------------------------------------------------------------------------------------------------
P, N, C, W = (np.concatenate(x) for x in (OUT_P, OUT_N, OUT_C, OUT_W))
feet = np.isin(W.argmax(1), [BONES.index("foot_l"), BONES.index("foot_r")])
# The clips roll the foot over a sole that lies on the ground from z -0.066 to 0.082 and from x 0.045 to 0.135 and lifts towards the toes. Flesh and ice are cut
# off along that sole, and beyond it they rise like the edge of a boot, or a rolling foot would push them into the snow.
beyond = np.hypot(.25 * np.maximum(np.abs(np.abs(P[:, 0]) - .090) - .045, 0), np.maximum(.25 * (-.066 - P[:, 2]), np.maximum(.4 * (P[:, 2] - .082), 0)))
P[feet, 1] = np.maximum(P[feet, 1], beyond[feet])
top4 = np.argsort(-W, 1)[:, :4]
w4 = np.take_along_axis(W, top4, 1)
w4[w4 < .03] = 0
w4 /= w4.sum(1, keepdims=True)
top4 = np.where(w4 > 0, top4, 0)
like = lambda k: old[k].dtype
w_max = 1.0 if like("WEIGHTS_0") == np.dtype("<f4") else np.iinfo(like("WEIGHTS_0")).max
c_max = 1.0 if like("COLOR_0") == np.dtype("<f4") else np.iinfo(like("COLOR_0")).max
wi = w4 * w_max
if w_max > 1:
    wi = np.round(wi)
    wi[np.arange(len(wi)), wi.argmax(1)] += w_max - wi.sum(1)
new = {"POSITION": P, "NORMAL": N, "COLOR_0": np.round(np.clip(C, 0, 1) * c_max) if c_max > 1 else np.clip(C, 0, 1), "JOINTS_0": top4, "WEIGHTS_0": wi}
rows = np.concatenate([np.round(new[k].astype(float), 5) for k in new], 1)
_, first, index = np.unique(rows, axis=0, return_index=True, return_inverse=True)
index = index.ravel()
used, inv = np.unique(kept_tris, return_inverse=True)
data = {k: np.concatenate([new[k][first], old[k][used]]).astype(old[k].dtype) for k in new}
index = np.concatenate([index, inv.ravel() + len(first)]).astype("<u4")
assert set(data) == set(prim["attributes"]), set(prim["attributes"])

swap = {prim["attributes"][k]: v for k, v in data.items()}
swap[prim["indices"]] = index
blob, views = bytearray(), []
for i, a in enumerate(G["accessors"]):
    v = swap[i] if i in swap else read(i)
    while len(blob) % 4:
        blob.append(0)
    view = {"buffer": 0, "byteOffset": len(blob), "byteLength": v.nbytes}
    target = G["bufferViews"][a["bufferView"]].get("target")
    if target:
        view["target"] = target
    blob += v.tobytes()
    views.append(view)
    a["bufferView"] = i
    a.pop("byteOffset", None)
    if i in swap:
        a["count"] = v.size if i == prim["indices"] else len(v)
        a["componentType"] = 5125 if i == prim["indices"] else a["componentType"]
        if "min" in a:
            a["min"], a["max"] = v.min(0).tolist() if v.ndim > 1 else [int(v.min())], v.max(0).tolist() if v.ndim > 1 else [int(v.max())]
G["bufferViews"], G["buffers"] = views, [{"byteLength": len(blob)}]
text = json.dumps(G, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
blob += b"\0" * (-len(blob) % 4)
open(OUT, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
print("STILL ONE %d triangles, %d points, %.2f m tall" % (len(index) // 3, len(data["POSITION"]), P[:, 1].max()))
