"""Renders creatures in a scratch Godot project with the game's own shader and character.tres.
python3 shots.py OUT_DIR shot[,shot...] [--models DIR]
shot: views:<name>[:clip[:t]]  gait:<name>:<clip>:<side|back|q|fq>[:frames]  ride:<name>:<clip>[:t]  around:<name>[:clip[:t:t:t]] (seconds; front, side, back, square on, as on the sheets)  rideseq:<name>:<clip>[:n]  or a name from SETS below"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
GODOT = os.path.join(ROOT, ".toolchain/Godot.app/Contents/MacOS/Godot")
a = sys.argv[1:]
M = a.pop(a.index("--models") + 1) if "--models" in a else os.path.join(ROOT, "game/assets/models")
a = [x for x in a if x != "--models"]
OUT, WANT = os.path.abspath(a[0]), a[1].split(",")
os.makedirs(OUT, exist_ok=True)
#        look height, frame height for the views, spacing in a frame sheet (side), frame height of that sheet
SIZE = {"elk": (2.35, 5.8, 5.6, 5.6), "owl": (1.35, 3.6, 10.0, 7.0), "manta": (0, 15, 17, 9), "ribbon_fox": (.55, 1.8, 2.6, 1.7), "wisp": (.0, .95, 1.0, .9), "moth": (0, .24, .3, .24), "lynx": (.75, 2.2, 2.7, 1.9),
        "spirit_wolf": (.85, 2.5, 3.2, 2.3), "guardian": (2.5, 6.4, 6.5, 6.4), "branchwalker": (9, 22, 14, 21), "serpent": (4, 46, 52, 34), "musk_ox": (.8, 2.4, 3.0, 2.0), "ptarmigan": (.16, .5, .6, .46),
        "reindeer": (1.1, 2.9, 2.8, 2.7), "reindeer_cow": (.9, 2.3, 2.4, 2.0), "fox": (.3, .95, 1.2, .8), "hare": (.25, .7, .9, .6), "wolf": (.5, 1.5, 2.0, 1.3), "raven": (.2, .7, 1.4, .8), "eagle": (.4, 1.4, 3.0, 1.6)}
AIR = {"manta", "wisp", "moth", "serpent"}
YAW = {"side": 90, "back": 180, "front": 0, "q": 140, "fq": 38}


def path(n):
    for d in ("creatures", "wildlife", "characters"):
        p = os.path.join(M, d, n + ".glb")
        if os.path.exists(p):
            return p
    sys.exit("no model " + n)


def info(n):
    b = open(path(n), "rb").read()
    g = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
    return {x["name"]: max(g["accessors"][s["input"]]["max"][0] for s in x["samplers"]) for x in g.get("animations", [])}


def views(n, clip="", t=0.0, light="clear"):
    y, h, gap, _ = SIZE[n]
    d = info(n)
    clip = clip or next(iter(d), "")
    o = []
    for i, v in enumerate(("side", "fq", "back")):
        o.append(dict(out="%s/_v%d_%d.png" % (OUT, len(joins), i), size=(900, 900), light=light, shadow=h * 8, ground=n not in AIR and clip not in ("fly", "soar", "dive"), items=[dict(model=path(n), yaw=YAW[v], clip=clip, time=float(t) * d.get(clip, 0))],
                      cam=dict(pos=[0, y + h * .35, h * 2.6], target=[0, y, 0], fov=24)))
    return o, ("%s/%s_%s_%d.png" % (OUT, n, clip or "rest", len(joins)), [x["out"] for x in o], "+append")


def gaits(n, clip, view="side", k=8, light="clear"):
    k = int(k)
    y, _, gap, h = SIZE[n]
    d = info(n)[clip]
    loop = clip in LOOPS
    cols = k if view in ("back", "front") or n not in ("owl", "manta") else 4
    if view in ("back", "front") and n not in ("owl", "manta"):
        gap *= .62
    rows = -(-k // cols)
    it = [dict(model=path(n), pos=[(i % cols - (cols - 1) / 2) * gap, 0, 0], yaw=YAW[view], clip=clip, time=d * i / (k if loop else k - 1)) for i in range(k)]
    W = gap * cols
    o = []
    for r in range(rows):
        o.append(dict(out="%s/_g%d.png" % (OUT, r), size=(2000, int(2000 * h / W)), light=light, shadow=W * 3, ground=n not in AIR and clip not in ("fly", "soar", "dive"), items=it[r * cols:(r + 1) * cols], cam=dict(pos=[0, y + h * .25, 60], target=[0, y, 0], ortho=h)))
    return o, ("%s/%s_%s_%s.png" % (OUT, n, clip, view), [x["out"] for x in o], "-append")


def ride(n, clip, t=0.0, light="clear", out=None, size=(1280, 720), lean=14):
    """What the player sees: 5 m behind the seat."""
    d = info(n)[clip]
    y = {"elk": 2.6, "owl": 1.9, "guardian": 3.0, "manta": .3}[n]
    air = clip in ("fly", "soar", "dive", "takeoff", "land") and n == "owl"
    return dict(out=out or "%s/ride_%s_%s.png" % (OUT, n, clip), size=size, light=light, shadow=40, ground=not air, sun=[-.80661, .40674, -.42888], items=[dict(model=path(n), yaw=180, clip=clip, time=float(t) * d, rider=dict(model=path("scout"), lean=lean))],
                cam=dict(pos=[.45, y + 1.75, 5.0], target=[.25, y + .55, -2.5], fov=60))


LOOPS = set("idle graze walk run perch fly soar dive glide crouch prowl drift stand rubble swim growl sniff".split())
shots, joins = [], []
for w in WANT:
    p = w.split(":")
    if p[0] == "views":
        s, j = views(*p[1:])
        shots += s
        joins.append(j)
    elif p[0] == "gait":
        s, j = gaits(*p[1:])
        for i, x in enumerate(s):
            nx = "%s/_%d_%d.png" % (OUT, len(joins), i)
            x["out"], j[1][i] = nx, nx
        shots += s
        joins.append(j)
    elif p[0] == "ride":
        shots.append(ride(*p[1:]))
    elif p[0] == "around":
        y, h = SIZE[p[1]][:2]
        n = len(shots)
        for i, v in enumerate(("front", "side", "back")):
            x = -2.2 if p[1] == "manta" and v == "side" else 0          # its tails trail far behind
            shots.append(dict(out="%s/_a%d_%d.png" % (OUT, n, i), size=(900, 900), light="clear", shadow=h * 8, ground=p[1] not in AIR, sun=[(-.8, .2, -.8)[i], .5, (.55, .85, -.55)[i]], items=[dict(model=path(p[1]), yaw=YAW[v], clip=p[2] if len(p) > 2 else "", time=float(p[3 + i]) if len(p) > 3 else 0)], cam=dict(pos=[x, y, h * 4], target=[x, y, 0], ortho=h)))
        joins.append(("%s/%s_around.png" % (OUT, p[1]), [x["out"] for x in shots[n:]], "+append"))
    elif p[0] == "rideseq":
        k = int(p[3]) if len(p) > 3 else 6
        s = [ride(p[1], p[2], i / k, out="%s/_r%d_%d.png" % (OUT, len(joins), i), size=(640, 400)) for i in range(k)]
        shots += s
        joins.append(("%s/ride_%s_%s_seq.png" % (OUT, p[1], p[2]), [x["out"] for x in s], "grid"))
P = tempfile.mkdtemp(prefix="wo_creature_")
for f in ("project.godot", "main.tscn", "capture.gd"):
    shutil.copy(os.path.join(HERE, f), P)
os.makedirs(P + "/assets/materials")
MAT = os.path.join(ROOT, "game/assets/materials/")
shutil.copy(MAT + "character.tres", P + "/assets/materials")
for name in ("figure", "painterly"):          # the game's shaders as they are today, without the air between the camera and the animal
    sh = open(MAT + name + ".gdshader").read().replace('#include "air.gdshaderinc"', "")
    for f in ("snow", "brush", "cel"):
        sh = sh.replace('#include "%s.gdshaderinc"' % f, open(MAT + f + ".gdshaderinc").read())
    sh = sh.replace("global uniform vec4 people_light;", "uniform vec4 people_light = vec4(0.52, 0.59, 0.85, 1.0);").replace("to_sun_dark", "vec4(0.0)").replace("global uniform", "uniform")
    sh = re.sub(r"texture\(snow_detail, [^;]*\);", "vec4(0.5);", sh)          # a clear day, as in project.godot
    open(P + "/assets/materials/" + name + ".gdshader", "w").write("\n".join("\tcloud = 1.0;" if "cloud_light(" in x else x for x in sh.splitlines() if "FOG = " not in x))
open(P + "/assets/materials/ground.tres", "w").write('[gd_resource type="ShaderMaterial" load_steps=2 format=3]\n[ext_resource type="Shader" path="res://assets/materials/painterly.gdshader" id="1"]\n[resource]\nshader = ExtResource("1")\n')
json.dump({"shots": shots, "brush": os.path.join(ROOT, "game/assets/textures/brush.png")}, open(P + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", P, "--rendering-method", "gl_compatibility", "--", P + "/shots.json"], capture_output=True, text=True)
t = r.stdout + r.stderr
print("\n".join(l for l in t.splitlines() if "ERROR" in l.upper() or "WARN" in l or "at:" in l)[:3000])
shutil.rmtree(P)
for out, src, how in joins:
    c = ["magick"] + src + [how, out]
    if how == "grid":
        c = ["magick"]
        for i in range(0, len(src), 3):
            c += ["("] + src[i:i + 3] + ["+append", ")"]
        c += ["-append", out]
    subprocess.run(c, check=True)
    for q in src:
        os.remove(q)
    print(out)
for s in shots:
    if os.path.exists(s["out"]):
        print(s["out"])
