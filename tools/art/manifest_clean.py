"""Deletes exactly the files this pipeline generates, so a build can prove it starts from nothing."""
import os
import manifest as M

n = 0
for p in [os.path.join(M.A, "models", k + ".glb") for k in list(M.WORLD) + M.STRUCT + M.KIT + M.PROPS + M.EFFIGIES] + [os.path.join(M.A, "materials", m) for m in M.MATS] + \
        [os.path.join(M.ROOT, M.LAYOUT), os.path.join(M.A, "MANIFEST.json")]:
    if os.path.exists(p):
        os.remove(p)
        n += 1
print("removed %d generated files" % n)
