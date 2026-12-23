#!/usr/bin/env python3
"""How close is a model to its turnaround sheet? Draws the exported GLB flat-on from the sheet's four sides at the sheet's own scale, puts each view beside the drawing, and measures the outlines.

  Blender -b --python-exit-code 1 -P tools/art/likeness.py -- OUT.png SUBJECT MODEL.glb [clip@seconds]

SUBJECT is a row of a sheet in docs/concept/turnaround-*.jpg (see ROWS). The model faces +Z in the file (Blender -Y). Without a clip it stands in its bind pose.
Each view prints: outline overlap (1.00 = the same), width against the drawing, and where the outlines part most, as a height from the ground (0) to the crown (1).
Row 1 of the picture: the drawing. Row 2: the model. Row 3: both outlines; grey = both, red = the drawing only, blue = the model only."""
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SHEETS = os.path.join(HERE, "..", "..", "docs", "concept")
# subject: sheet, top and bottom of its row, then the four column bands (front, left side, back, right side), as shares of the picture
P4 = [(0.13, 0.33), (0.38, 0.52), (0.58, 0.75), (0.82, 0.96)]
B1 = [(0.17, 0.31), (0.33, 0.55), (0.60, 0.71), (0.755, 0.98)]
B2 = [(0.15, 0.27), (0.30, 0.54), (0.58, 0.70), (0.742, 0.98)]
G1 = [(0.14, 0.27), (0.31, 0.53), (0.57, 0.70), (0.745, 0.97)]
S1 = [(0.09, 0.32), (0.32, 0.54), (0.545, 0.77), (0.775, 0.98)]
V1 = [(0.145, 0.36), (0.40, 0.52), (0.56, 0.78), (0.81, 0.94)]
W1 = [(0.11, 0.32), (0.345, 0.525), (0.545, 0.755), (0.78, 0.98)]
ROWS = {
    "kira": ("expedition", 0.036, 0.268, P4), "eli": ("expedition", 0.277, 0.511, P4), "boden": ("expedition", 0.519, 0.756, P4), "silva": ("expedition", 0.764, 0.999, P4),
    "weather_observer": ("villagers", 0.034, 0.216, V1), "ranger": ("villagers", 0.225, 0.415, V1), "lodge_keeper": ("villagers", 0.422, 0.608, V1), "traveler": ("villagers", 0.614, 0.800, V1), "courier": ("villagers", 0.806, 0.995, V1),
    "wayfarer": ("wayfarer", 0.058, 0.515, W1), "staff": ("wayfarer", 0.537, 0.980, W1),
    "fox": ("beasts-small", 0.070, 0.292, B1), "hare": ("beasts-small", 0.310, 0.536, B1), "raven": ("beasts-small", 0.555, 0.752, B1), "ptarmigan": ("beasts-small", 0.775, 0.985, B1),
    "snow_leopard": ("beasts-large", 0.060, 0.294, B2), "stoat": ("beasts-large", 0.310, 0.490, B2), "snowy_owl": ("beasts-large", 0.508, 0.725, B2), "black_wolf": ("beasts-large", 0.738, 0.988, B2),
    "reindeer": ("grazers", 0.055, 0.425, G1), "reindeer_doe": ("grazers", 0.440, 0.708, G1), "musk_ox": ("grazers", 0.720, 0.990, G1),
    "manta": ("spirits", 0.095, 0.335, S1), "wisp": ("spirits", 0.350, 0.615, S1), "moonfeather_owl": ("spirits", 0.620, 0.965, S1),
}
TALL = 560                                  # pixels a figure stands high in the comparison
TURN = (0, -90, 180, 90)                    # the camera walks round the model; in the drawing named LEFT SIDE the nose points to the left of the page


def drawing(subject):
    sheet, y0, y1, cols = ROWS[subject]
    img = bpy.data.images.load(os.path.abspath(os.path.join(SHEETS, f"turnaround-{sheet}.jpg")))
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1, :, :3]
    out = []
    for x0, x1 in cols:
        c = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
        paper = np.median(np.concatenate([c[:, :3].reshape(-1, 3), c[:, -3:].reshape(-1, 3)]), axis=0)
        m = solid(np.abs(c - paper).max(2) > (0.022 if sheet in ("beasts-small", "beasts-large", "spirits") else 0.045))  # white fur on cream paper
        out.append((c, m))
    return out


def solid(m):
    """The figure without specks: whatever hangs together with the paper round the edge is paper."""
    out = np.zeros_like(m)
    out[0], out[-1], out[:, 0], out[:, -1] = ~m[0], ~m[-1], ~m[:, 0], ~m[:, -1]
    while True:
        g = out.copy()
        g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
        g &= ~m
        if (g == out).all():
            break
        out = g
    f = ~out
    n = f[1:-1, 1:-1].astype(int) + f[:-2, 1:-1] + f[2:, 1:-1] + f[1:-1, :-2] + f[1:-1, 2:]
    f[1:-1, 1:-1] &= n >= 3
    f[0], f[-1], f[:, 0], f[:, -1] = False, False, False, False
    return f


def box(m):
    # rows and columns that hold more than a hair
    ys, xs = np.where(m.sum(1) > 1)[0], np.where(m.sum(0) > 1)[0]
    return ys[0], ys[-1] + 1, xs[0], xs[-1] + 1


def fit(c, m, scale, side):
    """Onto a square, feet on the floor, the middle of the outline's box in the middle."""
    y0, y1, x0, x1 = box(m)
    c, m = c[y0:y1, x0:x1], m[y0:y1, x0:x1]
    h, w = int(round((y1 - y0) * scale)), int(round((x1 - x0) * scale))
    yi, xi = np.minimum((np.arange(h) / scale).astype(int), m.shape[0] - 1), np.minimum((np.arange(w) / scale).astype(int), m.shape[1] - 1)
    C, M = np.full((side, side, 3), 0.975, np.float32), np.zeros((side, side), bool)
    h, w = min(h, side), min(w, side)
    x = (side - w) // 2
    C[side - h:, x:x + w] = np.where(m[yi][:, xi][:h, :w, None], c[yi][:, xi][:h, :w], 0.975)
    M[side - h:, x:x + w] = m[yi][:, xi][:h, :w]
    return C, M


def stage(path, pose):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    s = bpy.context.scene
    rig = next((o for o in s.objects if o.type == "ARMATURE"), None)
    if rig and not pose:
        rig.data.pose_position = "REST"
    elif rig:
        clip, _, t = pose.partition("@")
        rig.animation_data_create()
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)
        act = bpy.data.actions[clip]
        rig.animation_data.action = act
        if hasattr(act, "slots") and act.slots:
            rig.animation_data.action_slot = act.slots[0]
        s.frame_set(int(round(float(t or 0) * s.render.fps)))
    meshes = [o for o in s.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
    for o in meshes:
        for slot in o.material_slots:
            m = slot.material
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out, d, col = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeVertexColor")
            nt.links.new(col.outputs[0], d.inputs[0])
            nt.links.new(d.outputs[0], out.inputs[0])
            m.use_backface_culling = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        pts.append(v.reshape(-1, 3) @ np.array(e.matrix_world.to_3x3()).T + np.array(e.matrix_world.translation))
        e.to_mesh_clear()
    return s, np.concatenate(pts)


def views(s, pts, side):
    s.render.engine = "BLENDER_EEVEE"
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = side
    s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 0.97, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 1.5
    s.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    s.collection.objects.link(cam)
    s.camera = cam
    lo, hi = pts.min(0), pts.max(0)
    size = float(max(hi - lo)) * 1.08
    cam.data.ortho_scale = size
    mid = Vector((lo + hi) / 2)
    out = []
    for a in TURN:
        turn = Matrix.Rotation(math.radians(-a), 4, "Z")
        cam.matrix_world = Matrix.Translation(mid) @ turn @ Matrix.Translation((0, -size * 3, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        sun.matrix_world = turn @ Matrix.Rotation(math.radians(38), 4, "X") @ Matrix.Rotation(math.radians(24), 4, "Y")
        s.render.filepath = os.path.join(bpy.app.tempdir, f"v{a}.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(s.render.filepath)
        p = np.empty(side * side * 4, np.float32)
        im.pixels.foreach_get(p)
        p = p.reshape(side, side, 4)[::-1]
        bpy.data.images.remove(im)
        out.append((p[..., :3], p[..., 3] > 0.5))
    return out


def main():
    out, subject, model, *pose = sys.argv[sys.argv.index("--") + 1:]
    s, pts = stage(model, pose[0] if pose else "")
    mine = views(s, pts, 1100)
    theirs = drawing(subject)
    tall = lambda v: max(b[1] - b[0] for b in (box(m) for _, m in v))
    side = int(TALL * 1.62)
    ka, kb = TALL / tall(theirs), TALL / tall(mine)
    widest = max(max(b[3] - b[2] for b in (box(m) for _, m in v)) * k for v, k in ((theirs, ka), (mine, kb)))
    if widest > side - 8:
        ka, kb = ka * (side - 8) / widest, kb * (side - 8) / widest
    columns, marks = [], []
    for name, (dc, dm), (mc, mm) in zip(("front", "left", "back", "right"), theirs, mine):
        dc, dm = fit(dc, dm, ka, side)
        mc, mm = fit(mc, mm, kb, side)
        best, move = -1.0, 0                  # the boxes may be centred differently: slide sideways to the best fit
        for dx in range(-60, 61, 2):
            k = np.roll(mm, dx, 1)
            v = (k & dm).sum() / max((k | dm).sum(), 1)
            if v > best:
                best, move = v, dx
        mm, mc = np.roll(mm, move, 1), np.roll(mc, move, 1)
        off = (mm ^ dm).sum(1).astype(float)
        off = np.convolve(off, np.ones(15) / 15, "same")
        top = np.where(dm.any(1))[0][0]
        worst = []
        for _ in range(3):
            y = int(off.argmax())
            worst.append(f"{(side - y) / (side - top):.2f} ({'model wider' if mm[max(y-7,0):y+8].sum() > dm[max(y-7,0):y+8].sum() else 'drawing wider'} by {off[y] / (side - top) * 100:.0f}% of height)")
            off[max(y - 45, 0):y + 45] = 0
        a, b = box(dm), box(mm)
        marks.append(best)
        print(f"LIKENESS {subject} {name}: overlap {best:.3f}, width {(b[3] - b[2]) / (a[3] - a[2]):.2f}, height {(b[1] - b[0]) / (a[1] - a[0]):.2f}; parts most at " + ", ".join(worst))
        both = np.full((side, side, 3), 0.975, np.float32)
        both[dm & mm] = (0.72, 0.72, 0.74)
        both[dm & ~mm] = (0.86, 0.22, 0.20)
        both[mm & ~dm] = (0.20, 0.42, 0.88)
        keep = slice(max(side - int(max(TALL, 1) * 1.04), 0), side)
        wide = np.where((dm | mm).any(0))[0]
        cols = slice(max(wide[0] - 14, 0), wide[-1] + 15)
        columns.append(np.concatenate([np.pad(v[keep, cols], ((0, 16), (0, 0), (0, 0)), constant_values=0.975) for v in (dc, mc, both)]))
    print(f"LIKENESS {subject} mean {sum(marks) / 4:.3f}")
    a = np.concatenate(columns, 1)
    h, w = a.shape[:2]
    a = np.concatenate([a, np.ones((h, w, 1), np.float32)], 2)[::-1]
    im = bpy.data.images.new("likeness", w, h)
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw, im.file_format = os.path.abspath(out), "PNG"
    im.save()


main()
