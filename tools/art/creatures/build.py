"""blender -b --python-exit-code 1 -P build.py -- --only name [--out DIR] [--info DIR]"""
import json
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import beasts  # noqa: E402,F401
from beasts import registry  # noqa: E402

av = sys.argv[sys.argv.index("--") + 1:]
opt = {av[i][2:]: av[i + 1] for i in range(0, len(av), 2)}
out = opt.get("out", os.path.abspath(os.path.join(HERE, "..", "..", "..", "game", "assets", "models")))
for name in opt["only"].split(","):
    t = time.time()
    info = registry.build(name, out)
    if "info" in opt:
        json.dump(info, open(os.path.join(opt["info"], "." + name + ".json"), "w"), sort_keys=True)
    print("built %-13s %5d tris %3d bones  %.1fs  %s" % (name, info["triangles"], info["bones"], time.time() - t, info.get("reach", "")))
