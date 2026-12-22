"""Frame sheets of the enemies, rendered in a scratch Godot project with the game's own shader and character.tres.
python3 shots.py OUT.png name:clip[+clip..]:view[:frames[:light]] [more rows ..] [--models DIR] [--at t0,t1,..] [--width px] [--dist metres]
One row per clip, evenly spaced frames, seconds under each. view: side back front q (behind, three quarter) fq (front, three quarter).
name `views:<name>[:clip[:time[:light]]]` gives side, front three-quarter and back instead."""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
GODOT = os.path.join(ROOT, ".toolchain/Godot.app/Contents/MacOS/Godot")
FONT = os.path.join(ROOT, "game/assets/fonts/Barlow-Medium.ttf")
STAGE = os.path.join(ROOT, "tools/art/creatures/capture")
a = sys.argv[1:]


def opt(n, d):
    if n in a:
        i = a.index(n)
        a.pop(i)
        return a.pop(i)
    return d


M = opt("--models", os.path.join(ROOT, "game/assets/models"))
AT = [float(x) for x in opt("--at", "").split(",") if x]
WIDTH = int(opt("--width", 1800))
DIST = float(opt("--dist", 0))
OUT, ROWS = os.path.abspath(a[0]), a[1:]
#        look height, frame height, spacing
SIZE = {"sentinel": (.98, 2.45, 1.75), "warden": (1.25, 3.1, 2.5), "drifter": (1.45, 3.7, 3.3), "first": (2.7, 7.6, 6.4), "shards_still": (.9, 2.4, 2.4), "shards_warden": (1.2, 3.2, 3.0), "shards_first": (2.6, 7.0, 7.0)}
YAW = {"side": 90, "back": 180, "front": 0, "q": 140, "fq": 38}
LOOPS = set("idle idle_look walk run sprint stalk chase search listen hover drift circle_l circle_r still stand loom".split())
AIR = set()


T = tempfile.mkdtemp(prefix="wo_enemy_")


def path(n):
    if "@" in n:                               # shards_still@apart: laid out by burst.py
        n, how = n.split("@")
        o = "%s/%s_%s.glb" % (T, n, how)
        subprocess.run([sys.executable, os.path.join(HERE, "burst.py"), path(n), o, how], check=True)
        return o
    for d in ("enemies", "characters", "creatures"):
        p = os.path.join(M, d, n + ".glb")
        if os.path.exists(p):
            return p
    sys.exit("no model " + n)


def info(n):
    b = open(path(n), "rb").read()
    g = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
    return {x["name"]: max(g["accessors"][s["input"]]["max"][0] for s in x["samplers"]) for x in g.get("animations", [])}


shots, rows, FAR = [], [], []
for w in ROWS:
    p = w.split(":")
    if p[0] == "views":
        n = p[1]
        y, h, _ = SIZE[n.split("@")[0]]
        clip = p[2] if len(p) > 2 else ""
        t = float(p[3]) if len(p) > 3 else 0.0
        light = p[4] if len(p) > 4 else "clear"
        r = []
        for v in ("side", "fq", "back"):
            f = "%s/%d_%d.png" % (T, len(rows), len(r))
            shots.append(dict(out=f, size=[700, 700], light=light, shadow=h * 8, ground=n not in AIR, items=[dict(model=path(n), yaw=YAW[v], clip=clip, time=t)], cam=dict(pos=[0, y + h * .25, h * 2.6], target=[0, y, 0], fov=24)))
            r.append((f, ""))
        rows.append((r, "%s %s" % (n, clip)))
        continue
    if p[0] == "far":                          # far:name:clip:metres:light:haze%  a 720p screen, 60 degrees high, cut out and enlarged; the haze is laid on evenly
        n, clip, m, light, hz = p[1:6]
        r = []
        for q, t in enumerate((0.0, info(n)[clip] * .55)):
            f = "%s/%d_%d.png" % (T, len(rows), q)
            shots.append(dict(out=f, size=[1280, 720], light=light, shadow=600, ground=False, items=[dict(model=path(n), yaw=20 * q, clip=clip, time=t)], cam=dict(pos=[0, 6, float(m)], target=[0, 2.6, 0], fov=60)))
            FAR.append((f, float(hz)))
            r.append((f, ""))
        rows.append((r, "%s %s at %s m, haze %s %%" % (n, clip, m, hz)))
        continue
    n, cl, view = p[:3]
    k = int(p[3]) if len(p) > 3 else 8
    light = p[4] if len(p) > 4 else "clear"
    y, h, gap = SIZE[n.split("@")[0]]
    d = info(n)
    for c in cl.split("+"):
        ts = AT or [d[c] * i / (k if c in LOOPS else k - 1) for i in range(k)]
        r = []
        for i, t in enumerate(ts):
            f = "%s/%d_%d.png" % (T, len(rows), i)
            if DIST:
                cam = dict(pos=[0, 1.7, DIST], target=[0, y, 0], fov=2 * 57.3 * h / 2 / DIST * 1.6)
            else:
                cam = dict(pos=[0, y + h * .30, 40], target=[0, y, 0], ortho=h)
            shots.append(dict(out=f, size=[int(WIDTH / len(ts)), int(WIDTH / len(ts) * h / gap)], light=light, shadow=60, ground=n not in AIR, items=[dict(model=path(n), yaw=YAW[view], clip=c, time=t)], cam=cam))
            r.append((f, "%.2f" % t))
        rows.append((r, "%s %s %.2fs" % (n, c, d[c])))
P = tempfile.mkdtemp(prefix="wo_enemy_p_")
for f in ("project.godot", "main.tscn", "capture.gd"):
    shutil.copy(os.path.join(STAGE, f), P)
os.makedirs(P + "/assets/materials")
for f in ("painterly.gdshader", "character.tres"):
    shutil.copy(os.path.join(ROOT, "game/assets/materials", f), P + "/assets/materials")
open(P + "/assets/materials/ground.tres", "w").write('[gd_resource type="ShaderMaterial" load_steps=2 format=3]\n[ext_resource type="Shader" path="res://assets/materials/painterly.gdshader" id="1"]\n[resource]\nshader = ExtResource("1")\n')
json.dump({"shots": shots}, open(P + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", P, "--rendering-method", "gl_compatibility", "--", P + "/shots.json"], capture_output=True, text=True)
t = r.stdout + r.stderr
e = [l for l in t.splitlines() if "ERROR" in l.upper() or "WARN" in l or "at:" in l]
if e:
    print("\n".join(e)[:3000])
strips = []
for f, hz in FAR:
    c = subprocess.run(["magick", f, "-format", "%[pixel:p{2,2}]", "info:"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["magick", f, "-fill", c, "-colorize", str(hz), "-gravity", "center", "-crop", "150x84+0+0", "+repage", "-filter", "point", "-resize", "600%", f], check=True)
for i, (r, name) in enumerate(rows):
    s = "%s/row%d.png" % (T, i)
    c = ["magick", "-font", FONT]
    for f, lab in r:
        c += ["(", f, "-gravity", "southwest", "-pointsize", "15", "-fill", "#1b2030", "-annotate", "+6+3", lab, ")"]
    subprocess.run(c + ["+append", "-gravity", "northwest", "-pointsize", "20", "-fill", "#1b2030", "-annotate", "+8+6", name, s], check=True)
    strips.append(s)
subprocess.run(["magick"] + strips + ["-append", OUT], check=True)
shutil.rmtree(P)
shutil.rmtree(T)
print(OUT)
sys.exit(1 if e else 0)
