"""Writes shot lists for capture.gd and runs Godot in a scratch project.
python3 shots.py MODELS_DIR OUT_DIR set[,set...] [names]"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
GODOT = os.path.join(ROOT, ".toolchain/Godot.app/Contents/MacOS/Godot")
M, OUT, SETS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3].split(",")
NAMES = sys.argv[4].split(",") if len(sys.argv) > 4 else ["scout", "tracker", "courier", "ranger"]
ch = lambda n: "%s/characters/%s.glb" % (M, n)
wl = lambda n: "%s/wildlife/%s.glb" % (M, n)
os.makedirs(OUT, exist_ok=True)


def dur(path):
    import struct
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    return {a["name"]: max(g["accessors"][s["input"]]["max"][0] for s in a["samplers"]) for a in g["animations"]}


def lineup(names, yaw, out, gap=1.12, size=(1600, 800), clip="idle", h=2.35, path=ch, cy=.95):
    n = len(names)
    if n > 4:
        h, cy, size = 3.0, 1.30, (int(800 * (n + .4) * gap / 3.0), 800)
    return dict(out=out, size=size, items=[dict(model=path(a), pos=[(i - (n - 1) / 2) * gap, 0, 0], yaw=yaw, clip=clip, time=.0) for i, a in enumerate(names)],
                cam=dict(pos=[0, 1.25, 9], target=[0, cy, 0], fov=2 * 57.3 * h / 2 / 9))


def sheet(name, clip, out, view="side", n=8, path=ch, gap=1.25, h=2.3, attach=None, cy=.85, size=(2000, 400)):
    d = dur(path(name))[clip]
    yaw = {"side": 90, "back": 180, "front": 0, "q": 145}[view]
    w = gap * n
    return dict(out=out, size=size, items=[dict(model=path(name), pos=[(i - (n - 1) / 2) * gap, 0, 0], yaw=yaw, clip=clip, time=d * i / n if clip in LOOPS else d * i / (n - 1), attach=attach or []) for i in range(n)],
                cam=dict(pos=[0, 1.3, 20], target=[0, cy, 0], ortho=w * size[1] / size[0]))


LOOPS = set("idle idle_look walk run sprint walk_back strafe_l strafe_r fall slide glide aim_idle talk talk_b sit downed revive dead graze sniff growl fly soar ride ride_fast hang cast_hold".split())
shots = []
for s in SETS:
    if s == "lineup":
        shots += [lineup(NAMES, 28, OUT + "/lineup_front.png"), lineup(NAMES[::-1], 180, OUT + "/lineup_back.png")]
    elif s == "behind":
        for a in NAMES:
            shots.append(dict(out=OUT + "/behind_%s.png" % a, size=(1280, 720), items=[dict(model=ch(a), yaw=180, clip="idle", time=0.0)], cam=dict(pos=[.45, 1.9, 3.8], target=[.35, 1.2, 0], fov=45)))
    elif s == "close":
        for a in NAMES:
            for v, y in (("f", 0), ("q", 35), ("b", 180)):
                shots.append(dict(out=OUT + "/close_%s_%s.png" % (a, v), size=(700, 900), items=[dict(model=ch(a), yaw=y, clip="idle", time=0.0)], cam=dict(pos=[0, 1.15, 6], target=[0, .92, 0], fov=20)))
    elif s == "face":
        for a in NAMES:
            y = {"scout": 1.36, "tracker": 1.60, "courier": 1.61, "ranger": 1.62, "mira": 1.46, "ivar": 1.53, "runa": 1.31, "soren": 1.35, "aksel": 1.53, "sentinel": 1.57, "warden": 1.85}.get(a, 1.5)
            for v, r in (("f", 0), ("q", 50)):
                shots.append(dict(out=OUT + "/face_%s_%s.png" % (a, v), size=(600, 600), items=[dict(model=ch(a), yaw=r, clip="idle", time=0.0)], cam=dict(pos=[0, y, 4], target=[0, y, 0], fov=9)))
    elif s == "grip":                    # both fists on the bar, from the front and from behind
        for a in NAMES:
            for v, r in (("f", 20), ("b", 160)):
                shots.append(dict(out=OUT + "/grip_%s_%s.png" % (a, v), size=(700, 500), ground=False, items=[dict(model=ch(a), yaw=r, clip="hang", time=0.0, attach=[dict(model=ch("wings"), bone="back_socket", clip="glide", time=0.0)])], cam=dict(pos=[0, 1.95, 5], target=[0, 1.85, 0], fov=13)))
    elif s == "wild":
        z = [("reindeer", -2.5, 0), ("wolf", -1.0, .1), ("fox", .15, .3), ("hare", .95, .5), ("raven", 1.6, .4), ("eagle", 2.4, .2)]
        for v, yw in (("side", 62), ("back", 205)):
            shots.append(dict(out=OUT + "/wildlife_%s.png" % v, size=(1800, 800), items=[dict(model=wl(a), pos=[x, 0, zz], yaw=yw, clip="idle", time=0.0) for a, x, zz in z], cam=dict(pos=[0, 1.5, 9], target=[0, .85, 0], fov=17.5)))
    elif s.startswith("wclip:"):
        _, clip, view = s.split(":")
        for a in NAMES:
            g = {"reindeer": 2.6, "wolf": 2.0, "fox": 1.1, "hare": .8, "raven": 1.5, "eagle": 3.0}[a]
            shots.append(sheet(a, clip, OUT + "/%s_%s_%s.png" % (a, clip, view), view, path=wl, gap=g, cy=g * (.33 if a not in ("raven", "eagle") else .18), size=(2000, 300)))
    elif s == "gear":
        for a, sc in (("launcher", .7), ("longbow_rifle", 1.3)):
            shots.append(dict(out=OUT + "/%s.png" % a, size=(1100, 520), ground=False, items=[dict(model=ch(a), pos=[0, 0, 0], yaw=90), dict(model=ch(a), pos=[0, -sc * .33, 0], yaw=-60)], cam=dict(pos=[0, .1, 5], target=[.0, -sc * .13, 0], ortho=sc * .85)))
        it = [dict(model=ch("wings"), pos=[(i % 4 - 1.5) * 4.6, 2.2 - 2.4 * (i // 4), 0], yaw=155, clip=c, time=t) for i, (c, t) in enumerate((("fold", .3), ("unfold", .1), ("unfold", .2), ("glide", 0), ("flap", .13), ("flap", .2), ("flap", .26), ("flap", .4)))]
        shots.append(dict(out=OUT + "/wings.png", size=(1900, 620), ground=False, items=it, cam=dict(pos=[0, 3.2, 12], target=[0, 1.6, 0], ortho=6.0)))
    elif s.startswith("rows:"):          # rows:<clip+clip+..>:<view>[:out]  one clip per row, 8 frames each, weapon in hand, glider overhead, stand-in mount and seat
        _, cl, view = s.split(":")[:3]
        cl = cl.split("+")
        yaw = {"side": 90, "back": 180, "front": 0, "q": 145, "fq": 35}[view]
        fly = [c in ("glide", "flap", "hang") for c in cl]
        for a in NAMES:
            gun = {"ranger": "longbow_rifle"}.get(a, "launcher" if a in ("scout", "tracker", "courier") else None)
            d, gx, it, pr = dur(ch(a)), 1.45, [], []
            if any(fly):
                gx = 2.6 if view == "side" else 4.4
            n = 8 if gx < 2 else (6 if gx < 3 else 4)
            H, W = 0, n * gx
            for c, f in list(zip(cl, fly))[::-1]:
                y0 = H
                H += 2.95 if f else 2.25
                for i in range(n):
                    at = [dict(model=ch(gun), bone="hand_socket_r")] if gun and c in "idle idle_look walk run sprint walk_back strafe_l strafe_r turn_l turn_r jump double_jump fall land land_hard roll slide dash aim_idle fire reload".split() else []
                    t = d[c] * (i / n if c in LOOPS else i / (n - 1))
                    if f:
                        at.append(dict(model=ch("wings"), bone="back_socket", clip="glide" if c == "hang" else c, time=t))
                    x = (i - (n - 1) / 2) * gx
                    it.append(dict(model=ch(a), pos=[x, y0, 0], yaw=yaw, clip=c, time=t, attach=at))
                    if c in ("ride", "ride_fast") or (c == "mount" and i == n - 1):
                        pr.append(dict(kind="barrel", pos=[x, y0 + .80 - .115 - .43, 0], size=[.70, .86, .80], yaw=yaw))
                    if c == "sit":
                        r = math.radians(yaw)
                        pr.append(dict(kind="box", pos=[x - math.sin(r) * .30, y0 + .21, -math.cos(r) * .30], size=[.62, .42, .44], yaw=yaw, color="#8a7a70"))
            H += .15
            shots.append(dict(out=OUT + "/%s_%s.png" % (a, s.split(":")[3] if s.count(":") > 2 else cl[0] + "_" + view), size=(1800, int(1800 * H / W)), items=it, prims=pr, cam=dict(pos=[0, H / 2 + .5, 24], target=[0, H / 2 - .12, 0], ortho=H)))
    elif s.startswith("clip:"):
        _, clip, view = s.split(":")
        for a in NAMES:
            shots.append(sheet(a, clip, OUT + "/%s_%s_%s.png" % (a, clip, view), view))
P = tempfile.mkdtemp(prefix="wo_char_")
for f in ("project.godot", "main.tscn", "capture.gd", "painterly.gdshader"):
    shutil.copy(os.path.join(HERE, f), P)
json.dump({"shots": shots}, open(P + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", P, "--rendering-method", "gl_compatibility", "--", P + "/shots.json"], capture_output=True, text=True)
t = r.stdout + r.stderr
print("\n".join(l for l in t.splitlines() if "shot " in l or "ERROR" in l.upper() or "WARN" in l or "at:" in l)[:3000])
shutil.rmtree(P)
