"""Brings an adopted mesh down to a number of triangles and sets its soles flat on the ground.
blender -b --python-exit-code 1 -P thin.py -- IN.npz OUT.npz TRIANGLES
Skull, hands and the open ribs keep theirs; the cloth gives, the antlers a little. Colours are taken from the nearest face of the mesh it came from."""
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
src, dst, want = sys.argv[sys.argv.index("--") + 1:]
z = np.load(src)
V, F, C = z["v"].astype(float), z["f"].astype(int), z["c"]
for side in (1, -1):  # each foot down to the snow, its sole level
    on = V[:, 0] * side > 0
    low = V[on, 1].min()
    k = np.clip(1 - V[:, 1] / .30, 0, 1) * on
    V[:, 1] -= low * k
    V[on & (V[:, 1] < .016) & (abs(V[:, 0]) < .45), 1] = 0
me = bpy.data.meshes.new("m")
me.from_pydata(V.tolist(), [], F.tolist())
ob = bpy.data.objects.new("m", me)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
g = ob.vertex_groups.new(name="gives")
for i, p in enumerate(V):
    keep = p[1] > 1.86 or (abs(p[0]) > .80 and p[1] > .9) or p[1] < .02
    ribs = abs(p[0]) < .17 and 1.38 < p[1] < 1.80 and p[2] > -.02
    g.add([i], .02 if ribs else (.30 if p[1] > 2.12 else .12) if keep else 1.0, "REPLACE")
d = ob.modifiers.new("d", "DECIMATE")
d.ratio = int(want) / len(F)
d.vertex_group = "gives"
d.use_collapse_triangulate = True
new = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
v = np.array([p.co[:] for p in new.vertices])
f = np.array([p.vertices[:] for p in new.polygons])
tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
c = np.array([C[tree.find_nearest(Vector(m))[2]] for m in v[f].mean(1)], dtype=C.dtype)
np.savez_compressed(dst, v=v.astype(np.float32), f=f.astype(np.int32), c=c)
print("thinned %d to %d" % (len(F), len(f)))
