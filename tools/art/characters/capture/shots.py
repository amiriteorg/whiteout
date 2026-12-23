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
BRUSH = os.path.join(ROOT, "game/assets/textures/brush.png")
GODOT = os.path.join(ROOT, ".toolchain/Godot.app/Contents/MacOS/Godot")
M, OUT, SETS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3].split(",")
NAMES = sys.argv[4].split(",") if len(sys.argv) > 4 else ["scout", "tracker", "courier", "ranger"]
ch = lambda n: "%s/characters/%s.glb" % (M, n)
wl = lambda n: "%s/wildlife/%s.glb" % (M, n)
os.makedirs(OUT, exist_ok=True)


def stage(folder):
    """The scratch project: the game's character shader as it is today, without the air between the camera and the figure."""
    for f in ("project.godot", "main.tscn", "capture.gd"):
        shutil.copy(os.path.join(HERE, f), folder)
    mat = os.path.join(ROOT, "game/assets/materials/")
    s = open(mat + "figure.gdshader").read()
    s = s.replace('#include "air.gdshaderinc"', "uniform vec4 to_sun_dark = vec4(-0.80661, 0.40674, -0.42888, 0.0);").replace('#include "brush.gdshaderinc"', open(mat + "brush.gdshaderinc").read().replace("global uniform", "uniform")).replace('#include "cel.gdshaderinc"', open(mat + "cel.gdshaderinc").read())
    s = s.replace("global uniform vec4 people_light;", "uniform vec4 people_light = vec4(0.52, 0.59, 0.85, 1.0);")      # a clear day, as in project.godot
    s = "\n".join("\tcloud = 1.0;" if "cloud_light(" in x else x for x in s.splitlines() if "FOG = " not in x)
    open(os.path.join(folder, "figure.gdshader"), "w").write(s)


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


def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0), 1)
    return u * u * (3 - 2 * u)


def held(clip, t, who=""):
    """What the game would put in the hands during an upper clip, weapon clips in step."""
    p = clip.split("_")[0]
    R = lambda m, **k: dict(model=ch(m), bone="hand_socket_r", **k)
    if who == "orm":
        return [R("lamp_staff")]
    if clip == "lantern":
        return [dict(model=ch("lantern"), bone="hand_socket_l", clip="swing", time=t)]
    L_ = lambda m, **k: dict(model=ch(m), bone="hand_socket_l", **k)
    if p == "bow":
        k = {"bow_draw": t, "bow_aim": .65}.get(clip, .65 if t < .01 else 0)
        return [L_("short_bow", clip="draw", time=k, attach=[dict(model=ch("arrow"), bone="string")] if clip != "bow_loose" else [])]
    if p == "crossbow":
        k = {"crossbow_aim": 1.8, "crossbow_reload": t}.get(clip, 1.8 if t < .01 else 0)
        b = clip == "crossbow_aim" or (clip == "crossbow_reload" and t > 1.36) or (clip == "crossbow_fire" and t < .01)
        return [R("crossbow", clip="reload", time=k, attach=[dict(model=ch("bolt"), bone="string")] if b else [])]
    if clip in ("rifle_cycle", "rifle_reload", "launcher_reload"):
        return [R("longbow_rifle" if p == "rifle" else "launcher", clip=clip.split("_")[1], time=t)]
    if p == "staff":
        return [R("frost_staff")]
    if p == "sword" or p == "plunge" and who == "scout":
        return [R("short_sword", scale=.8)]
    if p in ("axe", "shield", "plunge") or clip == "slam":
        return [R("axe"), L_("shield")]
    return []


LOOPS = set("glide_l glide_r glide_dive glide_flare lantern lean sit_fire bow_aim crossbow_aim staff_aim staff_charge axe_ready shield_up sword_ready sword_guard idle idle_look walk run sprint walk_back strafe_l strafe_r fall slide glide aim_idle talk talk_b sit downed revive dead graze sniff growl fly soar ride ride_fast hang cast_hold".split())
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
                shots.append(dict(out=OUT + "/close_%s_%s.png" % (a, v), size=(700, 900), items=[dict(model=ch(a), yaw=y, clip="idle", time=0.0, attach=held("idle", 0, a))], cam=dict(pos=[0, 1.15, 6], target=[0, .92, 0], fov=20)))
    elif s == "face":
        for a in NAMES:
            y = {"scout": 1.36, "tracker": 1.60, "freya": 1.53, "courier": 1.61, "ranger": 1.60, "mira": 1.46, "ivar": 1.53, "runa": 1.31, "soren": 1.35, "aksel": 1.53, "sentinel": 1.57, "warden": 1.85}.get(a, 1.5)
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
    elif s == "arms":                    # every new weapon and prop: the side, and three quarters from behind
        A = [("short_bow", 1.25, "draw"), ("crossbow", .85, "reload"), ("frost_staff", 1.8, ""), ("axe", .8, ""), ("shield", .95, ""), ("bell_mace", .8, ""), ("short_sword", .9, ""), ("lamp_staff", 2.1, ""), ("arrow", .8, ""), ("bolt", .45, "")]
        for a, sc, cl in [x for x in A if os.path.exists(ch(x[0]))]:
            t = {"draw": (0, .65), "reload": (0, 1.8)}.get(cl, (0,))
            it = []
            for i, (yw, tt) in enumerate([(90, 0), (35, 0), (215, t[-1]), (270, t[-1])]):
                it.append(dict(model=ch(a), pos=[(i - 1.5) * sc * .95, 0, 0], yaw=yw, clip=cl, time=tt))
            y = {"frost_staff": 0, "lamp_staff": -.12, "axe": .14, "bell_mace": .16, "short_sword": .24}.get(a, 0)
            shots.append(dict(out=OUT + "/arm_%s.png" % a, size=(1500, 420), ground=False, items=it, cam=dict(pos=[0, y + .6 * sc, 5], target=[0, y, 0], ortho=sc * 1.09)))
        it = [dict(model=ch("chest"), pos=[-1.5, 0, 0], yaw=25, show=""), dict(model=ch("chest"), pos=[0, 0, 0], yaw=25, show="", turn=dict(node="Lid", x=-100)), dict(model=ch("chest"), pos=[1.5, 0, 0], yaw=200, show="")]
        shut = [dict(model=ch("chest"), pos=[(i - 1.5) * 1.25, 0, 0], yaw=18, show=n) for i, n in enumerate(("Ice", "Lock", "Runes", "Hum"))]
        shots.append(dict(out=OUT + "/arm_chest.png", size=(1500, 520), items=it, cam=dict(pos=[0, 2.0, 5], target=[0, .32, 0], ortho=1.6)))
        shots.append(dict(out=OUT + "/arm_shut.png", size=(2000, 520), items=shut, cam=dict(pos=[0, 2.0, 5], target=[0, .32, 0], ortho=1.3)))
    elif s == "lantern":                 # stood upright (it hangs along -X, as the hand wants it)
        q = lambda d: [math.sin(math.radians(d) / 2) * math.sqrt(.5), math.sin(math.radians(d) / 2) * math.sqrt(.5), math.cos(math.radians(d) / 2) * math.sqrt(.5), math.cos(math.radians(d) / 2) * math.sqrt(.5)]
        shots.append(dict(out=OUT + "/lantern.png", size=(1500, 620), ground=False, items=[dict(model=ch("lantern"), pos=[(i - 1.5) * .30, 0, 0], quat=q(d)) for i, d in enumerate((90, 60, 20, 0))], cam=dict(pos=[0, .10, 5], target=[0, -.17, 0], ortho=.46)))
    elif s.startswith("wings:"):         # wings:<person>  behind that person, open and shut; NAMES are the sets
        who = s.split(":")[1]
        for a in NAMES:
            on = lambda x, y, yw, pc, wc, t: dict(model=ch(who), pos=[x, y, 0], yaw=yw, clip=pc, time=0, attach=[dict(model=ch(a), bone="back_socket", clip=wc, time=t)])
            it = [on(-2.35, 1.35, 180, "glide_flare", "glide", 0), on(2.35, 1.35, 215, "glide", "glide", 0)] + [on((k - 1.5) * 2.1, -1.25, yw, "idle", "fold", .3) for k, yw in enumerate((180, 215, 90, 0))]
            shots.append(dict(out=OUT + "/set_%s.png" % a, size=(1300, 720), ground=False, items=it, cam=dict(pos=[0, 3.4, 12], target=[0, .95, 0], ortho=5.3)))
    elif s.startswith("wingclips:"):     # wingclips:<person>  fold, unfold and flap in five frames each, from behind
        who = s.split(":")[1]
        for a in NAMES:
            it = [dict(model=ch(who), pos=[(k - 2) * 4.9, -r * 2.75, 0], yaw=180, clip="flap" if c == "flap" else "fall", time=T * k / 4, attach=[dict(model=ch(a), bone="back_socket", clip=c, time=T * k / 4)])
                  for r, (c, T) in enumerate((("fold", .3), ("unfold", .3), ("flap", .5))) for k in range(5)]
            shots.append(dict(out=OUT + "/frames_%s.png" % a, size=(1900, 720), ground=False, items=it, cam=dict(pos=[0, .5, 14], target=[0, -1.7, 0], ortho=9.2)))
    elif s == "gear":
        for a, sc in (("launcher", .7), ("longbow_rifle", 1.3)):
            shots.append(dict(out=OUT + "/%s.png" % a, size=(1100, 520), ground=False, items=[dict(model=ch(a), pos=[0, 0, 0], yaw=90), dict(model=ch(a), pos=[0, -sc * .33, 0], yaw=-60)], cam=dict(pos=[0, .1, 5], target=[.0, -sc * .13, 0], ortho=sc * .85)))
        it = [dict(model=ch("wings"), pos=[(i % 4 - 1.5) * 4.6, 2.2 - 2.4 * (i // 4), 0], yaw=155, clip=c, time=t) for i, (c, t) in enumerate((("fold", .3), ("unfold", .1), ("unfold", .2), ("glide", 0), ("flap", .13), ("flap", .2), ("flap", .26), ("flap", .4)))]
        shots.append(dict(out=OUT + "/wings.png", size=(1900, 620), ground=False, items=it, cam=dict(pos=[0, 3.2, 12], target=[0, 1.6, 0], ortho=6.0)))
    elif s.startswith("rows:"):          # rows:<clip+clip+..>:<view>[:out]  one clip per row, 8 frames each, weapon in hand, glider overhead, stand-in mount and seat
        _, cl, view = s.split(":")[:3]
        cl = cl.split("+")
        yaw = {"side": 90, "back": 180, "front": 0, "q": 145, "fq": 35, "lq": -145}[view]
        fly = [c in ("glide", "flap", "hang") or c.startswith("glide_") for c in cl]
        for a in NAMES:
            gun = {"ranger": "longbow_rifle"}.get(a, "launcher" if a in ("scout", "tracker", "freya", "courier", "edda", "tor") else None)
            d, gx, it, pr = dur(ch(a)), 1.45, [], []
            if any(fly):
                gx = 2.6 if view == "side" else 4.4
            n = 8 if gx < 2 else (6 if gx < 3 else 4)
            H, W = 0, n * gx
            for c, f in list(zip(cl, fly))[::-1]:
                y0 = H
                H += 2.95 if f else (4.0 if c == "mantle" else 2.25)
                for i in range(n):
                    at = [dict(model=ch(gun), bone="hand_socket_r")] if gun and c in "idle idle_look walk run sprint walk_back strafe_l strafe_r turn_l turn_r jump double_jump fall land land_hard roll slide dash aim_idle fire reload".split() else []
                    t = d[c] * (i / n if c in LOOPS else i / (n - 1))
                    at += held(c, t, a)
                    if f:
                        at.append(dict(model=ch("wings"), bone="back_socket", clip="glide" if c == "hang" or c.startswith("glide_") else c, time=min(t, 2.4)))
                    x = (i - (n - 1) / 2) * gx
                    r, up, fw = math.radians(yaw), 0, 0
                    if c == "mantle":     # the root moves as the game moves it (feats.root_path), past a ledge that stands still
                        up, fw = 1.6 * smooth(.04, .35, t), .56 * smooth(.20, .47, t)
                        pr.append(dict(kind="box", pos=[x + math.sin(r) * .76, y0 + .80, math.cos(r) * .76], size=[1.0, 1.6, .80], yaw=yaw))
                    it.append(dict(model=ch(a), pos=[x + math.sin(r) * fw, y0 + up, math.cos(r) * fw], yaw=yaw, clip=c, time=t, attach=at))
                    if c == "open":
                        lid = 62 * (.06 * smooth(.30, .58, t) + .94 * smooth(.58, .84, t))
                        it.append(dict(model=ch("chest"), pos=[x + math.sin(r) * .64, y0, math.cos(r) * .64], yaw=yaw + 180, turn=dict(node="Lid", x=-lid)))
                    if c == "revive" and a not in ("orm", "sentinel", "warden"):      # a friend who kneels where feats.PATHS says, one's own size
                        X, Z = -.20, .74
                        it.append(dict(model=ch(a), pos=[x + math.cos(r) * X + math.sin(r) * Z, y0, -math.sin(r) * X + math.cos(r) * Z], yaw=yaw + 90, clip="downed", time=t))
                    if c in ("ride", "ride_fast") or (c == "mount" and i == n - 1):
                        pr.append(dict(kind="barrel", pos=[x, y0 + .80 - .115 - .43, 0], size=[.70, .86, .80], yaw=yaw))
                    if c in ("sit", "sit_fire"):
                        r = math.radians(yaw)
                        pr.append(dict(kind="box", pos=[x - math.sin(r) * .30, y0 + .21, -math.cos(r) * .30], size=[.62, .42, .44], yaw=yaw, color="#8a7a70"))
            H += .15
            shots.append(dict(out=OUT + "/%s_%s.png" % (a, s.split(":")[3] if s.count(":") > 2 else cl[0] + "_" + view), size=(1800, int(1800 * H / W)), items=it, prims=pr, cam=dict(pos=[0, H / 2 + .5, 24], target=[0, H / 2 - .12, 0], ortho=H)))
    elif s.startswith("hold:"):          # hold:<clip@seconds+clip@seconds..>:<view>  close on the hands, one person per row
        _, cl, view = s.split(":")
        yaw = {"side": 90, "back": 180, "front": 0, "q": 145, "fq": 35, "lq": -145, "lfq": -35}[view]
        cl = [(c.split("@")[0], float(c.split("@")[1])) for c in cl.split("+")]
        gx, gy = 1.5, 1.35
        it = [dict(model=ch(a), pos=[(i - (len(cl) - 1) / 2) * gx, -j * gy * 10, 0], yaw=yaw, clip=c, time=t, attach=held(c, t, a)) for j, a in enumerate(NAMES) for i, (c, t) in enumerate(cl)]
        for j, a in enumerate(NAMES):
            shots.append(dict(out=OUT + "/hold_%s_%s.png" % (a, view), size=(int(420 * len(cl)), int(420 * gy / gx)), ground=False, items=it[j * len(cl):(j + 1) * len(cl)],
                              cam=dict(pos=[0, -j * gy * 10 + 1.75, 9], target=[0, -j * gy * 10 + (1.0 if a == "scout" else 1.2), 0], ortho=gy)))
    elif s.startswith("zoom:"):          # zoom:<clip@seconds>:<yaw>:<x/y/z>:<size>  one spot, near
        _, c, yw, at_, sz = s.split(":")
        c, t = c.split("@")
        p = [float(v) for v in at_.split("/")]
        for a in NAMES:
            shots.append(dict(out=OUT + "/zoom_%s.png" % a, size=(800, 800), ground=False, items=[dict(model=ch(a), yaw=float(yw), clip=c, time=float(t), attach=held(c, float(t), a))], cam=dict(pos=[p[0], p[1] + .5, 6], target=p, ortho=float(sz))))
    elif s.startswith("clip:"):
        _, clip, view = s.split(":")
        for a in NAMES:
            shots.append(sheet(a, clip, OUT + "/%s_%s_%s.png" % (a, clip, view), view))
P = tempfile.mkdtemp(prefix="wo_char_")
stage(P)
json.dump({"shots": shots, "brush": BRUSH}, open(P + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", P, "--rendering-method", "gl_compatibility", "--", P + "/shots.json"], capture_output=True, text=True)
t = r.stdout + r.stderr
print("\n".join(l for l in t.splitlines() if "shot " in l or "ERROR" in l.upper() or "WARN" in l or "at:" in l)[:3000])
shutil.rmtree(P)
