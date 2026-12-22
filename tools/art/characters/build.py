"""blender -b --python-exit-code 1 -P build.py -- [--out DIR] [--only a,b] [--clips idle,run]"""
import json
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from chars import registry  # noqa: E402

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {av[i][2:]: av[i + 1] for i in range(0, len(av), 2)}
root = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
out = opt.get("out", os.path.join(root, "game", "assets", "models"))
only = opt["only"].split(",") if "only" in opt else None
clips = opt["clips"].split(",") if "clips" in opt else None
for name in registry.ALL:
    if only and name not in only:
        continue
    t = time.time()
    info = registry.build(name, out, clips)
    part = os.path.join(opt.get("info", out), "." + name + ".json") if "info" in opt else None
    if part:
        json.dump(info, open(part, "w"), sort_keys=True)
    print("built %-15s %5d tris %3d bones %2d clips  %.1fs" % (name, info["triangles"], info["bones"], len(info.get("clips", {})), time.time() - t), flush=True)
