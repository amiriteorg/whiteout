"""Contact sheets of the shipped models in the game's own light: docs/captures/adventure/places-*.jpg, each under 400 kB. sheets.py [name ..]"""
import json
import math
import os
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec  # noqa: E402

OUT = os.path.join(spec.ROOT, "docs/captures/adventure")
PEOPLE = "res://assets/models/characters/"
T = tempfile.mkdtemp(prefix="wo_places_")


def person(pos, yaw=0, who="scout", clip="idle"):
    return dict(model=PEOPLE + who + ".glb", pos=list(pos), yaw=yaw, clip=clip, lamps=False)


def eye(target, dist, yaw, up=1.6, fov=50):
    """From `dist` metres away, `yaw` degrees round from the front (+Z)."""
    a = math.radians(yaw)
    return dict(pos=[target[0] + dist * math.sin(a), up, target[2] + dist * math.cos(a)], target=list(target), fov=fov)


def render(shots):
    p = T + "/shots.json"
    json.dump(dict(shots=shots), open(p, "w"))
    r = subprocess.run([os.path.join(spec.ROOT, "tools/godot.sh"), "--path", os.path.join(spec.ROOT, "game"), "--rendering-method", "gl_compatibility", "--script", os.path.join(HERE, "shot.gd"), "--", p], capture_output=True, text=True)
    bad = [ln for ln in (r.stdout + r.stderr).splitlines() if "SCRIPT ERROR" in ln or "SHADER ERROR" in ln or "Parse Error" in ln or "cannot read" in ln]
    if bad:
        sys.exit("\n".join(bad))


def sheet(name, shots, tile, size, bg="#20242c"):
    for i, s in enumerate(shots):
        s.setdefault("size", size)
        s["out"] = "%s/%s_%d.png" % (T, name, i)
    render(shots)
    big = "%s/%s.png" % (T, name)
    subprocess.run(["magick", "montage"] + [s["out"] for s in shots] + ["-background", bg, "-geometry", "+3+3", "-tile", tile, big], stderr=subprocess.DEVNULL)
    f = os.path.join(OUT, "places-%s.jpg" % name)
    for q in (86, 80, 74, 66, 58, 50):
        subprocess.run(["magick", big, "-resize", "2000x>", "-quality", str(q), f], check=True)
        if os.path.getsize(f) < 400000:
            break
    print("%7d %s" % (os.path.getsize(f), os.path.relpath(f, spec.ROOT)))


def relics():
    n = spec.RELICS + spec.TOOLS
    sh = []
    src = open(os.path.join(spec.HERE, "relics.py")).read()
    ns = {}
    exec(src[src.index("ICONS = {"):src.index("\n\n", src.index("ICONS = {"))], ns)
    for k in n:
        sh.append(dict(size=[440, 440], ground="none", items=[dict(model=spec.path(k))], cam=dict(icon=ns["ICONS"][k])))
    sheet("relics", sh, "6x", [440, 440], "#aeb4c0")
    it = [dict(model=spec.path(k), pos=[(i % 9 - 4) * .62, 0, (i // 9) * .75]) for i, k in enumerate(n)] + [person((1.0, 0, -1.3), 20)]
    sheet("relics-ground", [dict(mood=m, items=it, cam=c) for m in ("clear", "night") for c in (dict(pos=[0, 1.6, 3.6], target=[0, .15, .1], fov=52), dict(pos=[1.5, .8, 2.0], target=[1.2, .12, .3], fov=50))], "2x", [1000, 520])


SHEETS = {"relics": relics}
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or SHEETS:
        SHEETS[w]()
