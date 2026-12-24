"""Run inside Blender: builds every asset. `-- --only name,name` builds a subset."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
MODELS = os.path.join(ROOT, "game", "assets", "models")
MATS = os.path.join(ROOT, "game", "assets", "materials")
META = os.path.join(ROOT, "game", "public_content", "world_metadata")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
only = args[args.index("--only") + 1].split(",") if "--only" in args else None
for d in (MODELS, MATS, META):
    os.makedirs(d, exist_ok=True)


def want(n):
    return only is None or n in only


def step(n, fn):
    if want(n):
        t = time.time()
        r = fn()
        print("built %-16s %6.1fs tris=%s" % (n, time.time() - t, r))


import importlib
mp = lambda n: os.path.join(MODELS, n + ".glb")
step("materials", lambda: len(importlib.import_module("materials").build(MATS)))
kit = importlib.import_module("kit")
st = importlib.import_module("structures")
for n in kit.KIT:
    step(n, lambda: kit.build(n, mp(n)))
for n in st.STRUCTURES:
    step(n, lambda: st.build(n, mp(n)))
cp = importlib.import_module("camp")
for n in cp.CAMP:
    step(n, lambda: cp.build(n, mp(n)))
an = importlib.import_module("ancient")
for n in an.BUILD:
    step(n, lambda: an.build(n, mp(n)))
ef = importlib.import_module("effigy")
for n in ef.KIND:
    step(n, lambda: ef.build(n, mp(n)))
step("terrain", lambda: importlib.import_module("terrain").build(mp("terrain"), mp("ice"), mp("wide"), mp("ice_wide")))
step("cliffs", lambda: importlib.import_module("cliffs").build(mp("cliffs")))
step("crags", lambda: importlib.import_module("cliffs").build_far(mp("crags")))
step("wayside", lambda: importlib.import_module("roadside").wayside(mp("wayside"), mp("terrain")))
step("fringe", lambda: importlib.import_module("roadside").fringe(mp("fringe"), mp("terrain")))
step("falls", lambda: importlib.import_module("falls").build_falls(mp("falls"), mp("terrain")))
step("ice_arch", lambda: importlib.import_module("falls").build_arch(mp("ice_arch"), mp("terrain")))
step("viaduct", lambda: importlib.import_module("viaduct").build(mp("viaduct"), mp("terrain")))
fp = importlib.import_module("far_places")
step("far_fall", lambda: fp.far_fall(mp("far_fall"), importlib.import_module("roadside").ground_of(mp("terrain"), mp("wide"))))
step("glacier_front", lambda: importlib.import_module("glacier_front").build(mp("glacier_front"), importlib.import_module("roadside").ground_of(mp("terrain"), mp("wide"))))
for n in fp.MAKE:
    step(n, lambda: fp.build(n, mp(n)))
step("floes", lambda: importlib.import_module("floes").build(mp("floes")))
step("shore", lambda: importlib.import_module("shore").build(mp("shore"), mp("terrain")))
step("outer", lambda: importlib.import_module("outer").build(mp("outer")))
step("backdrop", lambda: importlib.import_module("backdrop").build(mp("backdrop")))
step("layout", lambda: importlib.import_module("layout").build(MODELS, os.path.join(META, "valley_layout.json")))
step("stones", lambda: importlib.import_module("roadside").stones(mp("stones"), os.path.join(META, "valley_layout.json"), mp("terrain")))
