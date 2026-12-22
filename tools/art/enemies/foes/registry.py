"""Which enemies live here and how each is built. sentinel and warden are people: chars/registry.py builds them with the clips from standing.py."""
import os

ENEMIES = "shards_still shards_warden drifter first shards_first".split()


def build(name, out):
    path = os.path.join(out, "enemies", name + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if name.startswith("shards_"):
        from . import shards
        info = shards.build(name, path)
    elif name == "drifter":
        from . import drifter
        info = drifter.build(path)
    else:
        from . import first
        info = first.build(path)
    info["file"] = "enemies/%s.glb" % name
    return info
