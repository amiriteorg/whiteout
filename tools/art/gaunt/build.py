"""The Gaunt: the thing that hunts the party. Black, faceless, one joint too many in each leg.

  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python tools/art/gaunt/build.py -- OUT.glb

Sculpted from rounded cones melted into one another, measured off the owner's turnaround (docs/concept/gaunt/). It is built standing
straight with every limb held clear, so that nothing sticks together and every joint can fold either way. There are no clips: the game
works out how it moves (game/scripts/client/gaunt.gd). Lengths are metres, y is up, it faces +z.
"""
import sys

import bpy
import numpy as np
import openvdb

OUT = sys.argv[sys.argv.index("--") + 1]
VOXEL = 0.0075
BAND = 0.09
TRIS = 7000

J = {  # joints of the middle and of its left side (+x)
    "hips": (0, 2.27, 0), "spine1": (0, 2.36, 0), "spine2": (0, 2.52, 0), "spine3": (0, 2.68, 0), "spine4": (0, 2.84, 0), "chest": (0, 2.99, 0),
    "neck1": (0, 3.14, 0), "neck2": (0, 3.26, 0), "neck3": (0, 3.38, 0), "neck4": (0, 3.50, 0), "neck5": (0, 3.62, 0), "head": (0, 3.74, 0), "chin": (0, 3.66, 0.40),
    "clav": (0.05, 3.03, 0.03), "arm": (0.265, 3.02, 0.0),
    "thigh": (0.155, 2.25, 0), "shin": (0.24, 1.48, 0), "shank": (0.275, 0.82, 0), "foot": (0.295, 0.15, 0), "toes": (0.32, 0.045, 0.17), "toe_end": (0.35, 0.03, 0.40),
}
J = {k: np.array(v, float) for k, v in J.items()}
down = np.array([0.574, -0.819, 0.0])
J["fore"] = J["arm"] + down * 0.57
J["hand"] = J["fore"] + down * 0.87
SIDE = np.cross(down, [0, 0, 1.0])  # across the back of the hand is z, SIDE is out of the palm
FINGERS = []
for i, (angle, long, start) in enumerate([(0.62, 0.36, 0.05), (0.27, 0.50, 0.17), (0.06, 0.55, 0.19), (-0.13, 0.52, 0.18), (-0.34, 0.43, 0.15)]):
    d = down * np.cos(angle) + np.array([0, 0, 1.0]) * np.sin(angle)
    base = J["hand"] + down * start * 0.9 + np.array([0, 0, 1.0]) * (0.075 * np.sin(angle * 2.2))
    FINGERS.append([base, base + d * long * 0.36, base + d * long * 0.70, base + d * long])
    J["f%da" % i], J["f%db" % i], J["f%dc" % i] = FINGERS[-1][:3]
TOES = []
for angle in (0.62, 0.30, 0.04, -0.20, -0.46):
    d = np.array([np.sin(angle + 0.12), 0, np.cos(angle + 0.12)])
    base = J["foot"] + np.array([0, -0.075, 0.05]) + d * 0.09
    TOES.append([base, base + d * 0.14 + [0, 0.012, 0], base + d * (0.33 - 0.10 * abs(angle)) + [0, -0.05, 0]])

BONES = [("hips", None, "spine1"), ("spine1", "hips", "spine2"), ("spine2", "spine1", "spine3"), ("spine3", "spine2", "spine4"), ("spine4", "spine3", "chest"),
         ("chest", "spine4", "neck1"), ("neck1", "chest", "neck2"), ("neck2", "neck1", "neck3"), ("neck3", "neck2", "neck4"), ("neck4", "neck3", "neck5"),
         ("neck5", "neck4", "head"), ("head", "neck5", "chin")]
LIMB = [("clav", "chest", "arm"), ("arm", "clav", "fore"), ("fore", "arm", "hand"), ("hand", "fore", None), ("thigh", "hips", "shin"), ("shin", "thigh", "shank"),
        ("shank", "shin", "foot"), ("foot", "shank", "toes"), ("toes", "foot", "toe_end")]
for i in range(5):
    LIMB += [("f%da" % i, "hand", "f%db" % i), ("f%db" % i, "f%da" % i, "f%dc" % i), ("f%dc" % i, "f%db" % i, None)]

CONES = []  # bone, from, to, radius, radius, how softly it melts


def cone(bone, a, b, ra, rb, k=0.05, both=False):
    a, b = np.array(a, float), np.array(b, float)
    sided = both and bone not in {b[0] for b in BONES}
    CONES.append((bone + ("_l" if sided else ""), a, b, ra, rb, k))
    if both:
        m = np.array([-1.0, 1, 1])
        CONES.append((bone + ("_r" if sided else ""), a * m, b * m, ra, rb, k))


def on(a, b, t, off=(0, 0, 0)):
    return J[a] * (1 - t) + J[b] * t + np.array(off, float)


# --- the trunk: a cage of ribs on a waist one could close two hands round ----------------------------------------------
cone("hips", (0, 2.30, -0.02), (0, 2.20, 0.0), 0.105, 0.085, 0.08)
cone("hips", (0.085, 2.33, -0.015), (0.125, 2.22, -0.03), 0.070, 0.085, 0.06, True)
cone("spine1", (0, 2.38, -0.005), (0, 2.52, 0), 0.090, 0.082, 0.07)
cone("spine2", (0, 2.52, 0), (0, 2.66, 0), 0.082, 0.095, 0.07)
cone("spine3", (0.030, 2.66, 0.005), (0.062, 2.84, 0.01), 0.085, 0.112, 0.06, True)
cone("spine4", (0.062, 2.84, 0.015), (0.088, 2.97, 0.02), 0.112, 0.108, 0.06, True)
cone("chest", (0.088, 2.97, 0.02), (0.075, 3.06, 0.0), 0.108, 0.080, 0.06, True)
cone("chest", (0, 3.02, -0.03), (0, 3.13, -0.01), 0.095, 0.085, 0.08)
cone("chest", (0.055, 2.96, 0.090), (0.19, 3.01, 0.055), 0.050, 0.045, 0.03, True)  # breast
cone("spine4", (0.17, 2.96, -0.045), (0.085, 2.64, -0.04), 0.050, 0.025, 0.035, True)  # the long muscle down the side
cone("chest", (0.09, 3.06, -0.085), (0.12, 2.93, -0.105), 0.040, 0.025, 0.03, True)  # shoulder blade
cone("clav", (0.02, 3.075, 0.075), (0.235, 3.06, 0.035), 0.022, 0.026, 0.025, True)
cone("clav", (0.05, 3.15, -0.03), (0.23, 3.06, -0.01), 0.048, 0.055, 0.06, True)
for i, y in enumerate(np.linspace(2.42, 3.06, 9)):  # the backbone shows
    cone(["spine1", "spine1", "spine2", "spine2", "spine3", "spine3", "spine4", "spine4", "chest"][i], (0, y, -0.088 - 0.016 * np.sin(i / 8 * np.pi)), (0, y + 0.03, -0.092 - 0.016 * np.sin(i / 8 * np.pi)), 0.020, 0.018, 0.022)

# --- neck and head ----------------------------------------------------------------------------------------------------
R = [0.092, 0.078, 0.070, 0.067, 0.070, 0.084]
N = ["neck1", "neck2", "neck3", "neck4", "neck5", "head"]
for i in range(5):
    cone(N[i], J[N[i]], J[N[i + 1]], R[i], R[i + 1], 0.05)
cone("neck1", (0.07, 3.10, 0.045), (0.02, 3.34, 0.040), 0.026, 0.018, 0.03, True)
cone("head", (0, 3.75, 0.035), (0, 3.755, 0.12), 0.112, 0.128, 0.09)
cone("head", (0, 3.755, 0.12), (0, 3.70, 0.27), 0.128, 0.092, 0.06)
cone("head", (0, 3.70, 0.27), (0, 3.655, 0.385), 0.092, 0.036, 0.05)

# --- arms ---------------------------------------------------------------------------------------------------------------
cone("arm", J["arm"] + [-0.02, 0.0, 0], J["arm"] + down * 0.12, 0.082, 0.062, 0.07, True)
cone("arm", J["arm"] + down * 0.12, on("arm", "fore", 0.86), 0.058, 0.043, 0.04, True)
cone("fore", on("arm", "fore", 0.93), on("fore", "hand", 0.05), 0.054, 0.058, 0.04, True)
cone("fore", on("arm", "fore", 0.98) - np.array([0, 0, 0.035]), on("fore", "hand", 0.03) - np.array([0, 0, 0.035]), 0.026, 0.026, 0.03, True)  # elbow
cone("fore", on("fore", "hand", 0.05), on("fore", "hand", 0.30), 0.056, 0.053, 0.04, True)
cone("fore", on("fore", "hand", 0.30), on("fore", "hand", 0.94), 0.052, 0.031, 0.04, True)
cone("hand", on("fore", "hand", 0.97), J["hand"] + down * 0.05, 0.036, 0.038, 0.03, True)
for i, f in enumerate(FINGERS):
    r = 0.021 if i else 0.023
    cone("hand", J["hand"] + down * 0.03 + (f[0] - J["hand"]) * 0.15, f[0], 0.030, r + 0.004, 0.022, True)
    cone("f%da" % i, f[0], f[1], r + 0.003, r - 0.002, 0.012, True)
    cone("f%db" % i, f[1], f[2], r + 0.001, r - 0.005, 0.010, True)
    cone("f%dc" % i, f[2], f[3], r - 0.003, 0.0065, 0.010, True)

# --- legs ---------------------------------------------------------------------------------------------------------------
cone("thigh", J["thigh"] + [0.005, 0.02, -0.02], on("thigh", "shin", 0.30, (0.012, 0, 0.0)), 0.112, 0.118, 0.07, True)
cone("thigh", on("thigh", "shin", 0.30, (0.012, 0, 0)), on("thigh", "shin", 0.90), 0.116, 0.066, 0.06, True)
cone("thigh", on("thigh", "shin", 0.12, (0.045, 0, 0.05)), on("thigh", "shin", 0.72, (0.02, 0, 0.035)), 0.055, 0.045, 0.04, True)
cone("shin", on("thigh", "shin", 0.95, (0, 0, 0.012)), on("shin", "shank", 0.05, (0, 0, 0.012)), 0.074, 0.072, 0.04, True)
cone("shin", on("shin", "shank", 0.05), on("shin", "shank", 0.34, (0.006, 0, -0.012)), 0.066, 0.074, 0.05, True)
cone("shin", on("shin", "shank", 0.34, (0.006, 0, -0.012)), on("shin", "shank", 0.90), 0.074, 0.046, 0.05, True)
cone("shank", on("shin", "shank", 0.96, (0, 0, -0.012)), on("shank", "foot", 0.05, (0, 0, -0.016)), 0.060, 0.062, 0.04, True)
cone("shank", on("shank", "foot", 0.05), on("shank", "foot", 0.45), 0.054, 0.043, 0.04, True)
cone("shank", on("shank", "foot", 0.45), on("shank", "foot", 0.96), 0.043, 0.040, 0.04, True)
cone("foot", J["foot"] + [0, 0, -0.012], J["foot"] + [0, -0.085, -0.035], 0.050, 0.044, 0.04, True)
for t in TOES:
    cone("foot", J["foot"] + [0, -0.03, 0.02], t[0], 0.044, 0.030, 0.03, True)
    cone("toes", t[0], t[1], 0.029, 0.023, 0.014, True)
    cone("toes", t[1], t[2], 0.023, 0.007, 0.012, True)


def far(p, a, b, ra, rb):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


lo = np.min([np.minimum(c[1], c[2]) for c in CONES], axis=0) - 0.25
hi = np.max([np.maximum(c[1], c[2]) for c in CONES], axis=0) + 0.25
shape = np.ceil((hi - lo) / VOXEL).astype(int)
field = np.full(shape, BAND, np.float32)
for _, a, b, ra, rb, k in CONES:
    reach = max(ra, rb) + BAND
    i0 = np.maximum(((np.minimum(a, b) - reach - lo) / VOXEL).astype(int), 0)
    i1 = np.minimum(((np.maximum(a, b) + reach - lo) / VOXEL).astype(int) + 2, shape)
    g = np.stack(np.meshgrid(*[np.arange(i0[n], i1[n]) for n in range(3)], indexing="ij"), -1) * VOXEL + lo
    d = np.minimum(far(g, a, b, ra, rb), BAND).astype(np.float32)
    s = tuple(slice(i0[n], i1[n]) for n in range(3))
    old = field[s]
    h = np.maximum(k - np.abs(old - d), 0) / k
    field[s] = np.minimum(old, d) - h * h * k * 0.25
grid = openvdb.FloatGrid(BAND)
grid.copyFromArray(field, tolerance=1e-4)
points, tris, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
points = points * VOXEL + lo

to_blender = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bpy.data.meshes.new("Gaunt")
mesh.from_pydata(to_blender(points).tolist(), [], [list(map(int, q)) for q in quads] + [list(map(int, t)) for t in tris])
mesh.update()
body = bpy.data.objects.new("Gaunt", mesh)
bpy.context.scene.collection.objects.link(body)
bpy.context.view_layer.objects.active = body
body.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
thin = body.modifiers.new("thin", "DECIMATE")
tri_count = sum(len(p.vertices) - 2 for p in mesh.polygons)
thin.ratio = TRIS / tri_count
thin.use_symmetry = True
thin.symmetry_axis = "X"
bpy.ops.object.modifier_apply(modifier="thin")
mesh = body.data
mesh.shade_smooth()

# --- skeleton -----------------------------------------------------------------------------------------------------------
arm = bpy.data.armatures.new("Bones")
rig = bpy.data.objects.new("Rig", arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, parent, head, tail):
    b = arm.edit_bones.new(name)
    b.head, b.tail = to_blender(np.asarray(head)).tolist(), to_blender(np.asarray(tail)).tolist()
    if parent:
        b.parent = arm.edit_bones[parent]


for name, parent, end in BONES:
    bone(name, parent, J[name], J[end])
middle = {b[0] for b in BONES}
for s, m in (("_l", np.ones(3)), ("_r", np.array([-1.0, 1, 1]))):
    for name, parent, end in LIMB:
        if end:
            tail = J[end]
        elif name == "hand":
            tail = J["f2a"]
        else:
            tail = FINGERS[int(name[1])][3]
        bone(name + s, parent if parent in middle else parent + s, J[name] * m, tail * m)
bpy.ops.object.mode_set(mode="OBJECT")

# --- weights: each bone pulls by how near its own flesh is ---------------------------------------------------------------
v = np.empty(len(mesh.vertices) * 3)
mesh.vertices.foreach_get("co", v)
v = v.reshape(-1, 3)
v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], -1)
names = sorted({c[0] for c in CONES})
near = np.full((len(v), len(names)), 9.0)
for name, a, b, ra, rb, _ in CONES:
    n = names.index(name)
    near[:, n] = np.minimum(near[:, n], far(v, a, b, ra, rb))
soft = np.array([0.010 if n[0] == "f" and n[1].isdigit() else 0.012 if n[:4] in ("toes", "hand") else 0.022 for n in names])
near = np.maximum(near, -0.02)
pull = np.exp(-(near - near.min(1, keepdims=True)) / soft)
for side, sign in (("_l", 1), ("_r", -1)):  # one leg never pulls on the other
    wrong = np.array([n.endswith(side) for n in names])
    pull[np.ix_(v[:, 0] * sign < -0.02, wrong)] = 0
keep = np.argsort(-pull, 1)[:, 4:]
np.put_along_axis(pull, keep, 0, 1)
pull[pull < 0.03] = 0
pull /= pull.sum(1, keepdims=True)
for n, name in enumerate(names):
    group = body.vertex_groups.new(name=name)
    for i in np.nonzero(pull[:, n])[0]:
        group.add([int(i)], float(pull[i, n]), "REPLACE")
body.parent = rig
body.modifiers.new("Rig", "ARMATURE").object = rig

skin = bpy.data.materials.new("Gaunt")
mesh.materials.append(skin)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_animations=False, export_yup=True, export_skins=True, export_materials="PLACEHOLDER", export_texcoords=False)
size = v.max(0) - v.min(0)
print("GAUNT %d triangles, %d bones, %.2f x %.2f x %.2f m" % (sum(len(p.vertices) - 2 for p in mesh.polygons), len(arm.bones), *size))
