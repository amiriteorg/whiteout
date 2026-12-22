"""Which module makes which model, and where it goes."""
import importlib
import os
import spec


def build(name, out):
    lod = name.endswith("_lod")
    stem = name[:-4] if lod else name
    d = os.path.join(out, "relics" if spec.is_relic(name) else "places")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, name + ".glb")
    tris, info = importlib.import_module(spec.SPEC[stem][0]).build(stem, f, lod)
    return dict(info, name=name, file=os.path.relpath(f, out), triangles=tris, generator="tools/art/places/%s.py" % spec.SPEC[stem][0])
