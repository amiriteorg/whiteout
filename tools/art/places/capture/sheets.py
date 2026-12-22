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


def P(name, pos=(0, 0, 0), yaw=0, **k):
    return dict(model=spec.path(name), pos=list(pos), yaw=yaw, **k)


def hall():
    """Three cells by three, and each piece on its own."""
    cold = "#8FD8E0"
    it = [P(n, (x, 0, z)) for x in (-6, 0, 6) for z in (-6, 0, 6) for n in ("hall_floor", "hall_vault") if (x, z) != (0, -6)] + [P("hall_stair", (0, 0, -6)), P("hall_floor", (0, 3, -12)), P("bell_stone")]
    it += [P("hall_arch", (0, 3, -9)), P("hall_arch", (0, 0, 9), 180)] + [P("hall_wall", (x, 0, -9)) for x in (-6, 6)] + [P("hall_wall", (x, 0, 9), 180) for x in (-6, 6)]
    it += [P(n, (s * 9, 0, z), s * -90) for s in (-1, 1) for z, n in ((-6, "hall_wall_niche"), (0, "hall_wall"), (6, "hall_wall_niche"))]
    it += [P("hall_pillar", (x, 0, z)) for x in (-3, 3) for z in (-3, 3)] + [P("hall_corner", (x, 0, z)) for x in (-9, 9) for z in (-9, 9)]
    it += [person((-1.7, 0, 2.2), 150), person((-9.4, .34, 6), 90, "sentinel")]
    lt = [[0, 3.6, .5, 13, 1.3, cold], [-6, 2.5, 6, 9, .8, cold], [6, 2.5, -4, 9, .8, cold], [-2.6, 1.2, 2.6, 7, 1.0]]
    cams = [([5.2, 1.9, 7.6], [-1.5, 2.0, -1], 70), ([-1.2, 1.7, 5.6], [0, 1.6, -3], 62), ([-4.2, 1.7, 2.6], [-9, 1.5, 6], 62), ([2, 1.6, 2.2], [-3, 6.2, -3], 75)]
    sh = [dict(mood="night", ground="none", sun=False, items=it, lights=lt, cam=dict(pos=p, target=t, fov=f)) for p, t, f in cams]
    sheet("hall", sh, "2x", [1000, 600])
    sh = [dict(mood="dusk", ground="none", items=[P(n), person((2.2 if n not in ("hall_pillar", "bell_stone", "hall_corner") else 1.6, 0, 1.6), 200)], cam=dict(pos=[4.5 * d, 3.0 if n != "hall_vault" else .6, 8.5 * d], target=[0, h, 0], fov=50))
          for n, h, d in (("hall_floor", .6, .9), ("hall_wall", 3.2, 1.15), ("hall_wall_niche", 3.2, 1.15), ("hall_arch", 3.2, 1.15), ("hall_pillar", 1.9, .8), ("hall_corner", 3.2, 1.15), ("hall_stair", 1.6, 1.0), ("hall_vault", 4.6, 1.1), ("bell_stone", 1.4, .65))]
    sheet("hall-pieces", sh, "3x", [660, 560])


SHEETS = {"relics": relics, "hall": hall}
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or SHEETS:
        SHEETS[w]()
