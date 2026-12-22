"""blender -b --factory-startup --python-exit-code 1 -P build.py -- --only name[,name] [--out DIR] [--info DIR]"""
import json
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
sys.dont_write_bytecode = True
import registry  # noqa: E402

av = sys.argv[sys.argv.index("--") + 1:]
opt = {av[i][2:]: av[i + 1] for i in range(0, len(av), 2)}
out = opt.get("out", os.path.abspath(os.path.join(HERE, "..", "..", "..", "game", "assets", "models")))
for name in opt["only"].split(","):
    t = time.time()
    info = registry.build(name, out)
    if "info" in opt:
        json.dump(info, open(os.path.join(opt["info"], name + ".json"), "w"), sort_keys=True)
    print("built %-20s %5d tris  %.1fs" % (name, info["triangles"], time.time() - t))
