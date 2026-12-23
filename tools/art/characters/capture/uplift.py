"""Before-the-sheet proof: one person, three quarters, bust and back, 1600 px high, beside the crop of the reference sheet.
python3 uplift.py MODELS_DIR OUT.jpg NAME [clip]   (needs Godot in .toolchain and ImageMagick)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
GODOT = os.path.join(ROOT, ".toolchain/Godot.app/Contents/MacOS/Godot")
M, OUT, WHO = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
CLIP = sys.argv[4] if len(sys.argv) > 4 else "idle"
SHEET = os.path.join(ROOT, "docs/concept")
# sheet, crop; height shown, height of the eyes, half height of the bust
REF = {"scout": ("expedition-cast.jpg", "390x590+20+150"), "tracker": ("expedition-cast.jpg", "410x590+410+150"), "courier": ("expedition-cast.jpg", "525x590+815+150"), "ranger": ("expedition-cast.jpg", "410x590+1350+150"),
       "ivar": ("inhabitants.jpg", "325x490+5+95"), "mira": ("inhabitants.jpg", "340x510+345+85"), "soren": ("inhabitants.jpg", "400x480+690+110"), "runa": ("inhabitants.jpg", "320x490+1097+100"), "aksel": ("inhabitants.jpg", "325x465+1427+120")}
# the gameplay concepts of docs/04e: the figure from behind, which is what the player sees
BEHIND = {"scout": ("play-frozen-crossing.jpg", "620x700+380+110"), "tracker": ("play-golden-woods.jpg", "620x720+150+180"), "ranger": ("play-silent-village.jpg", "480x700+330+150"), "courier": ("play-golden-woods.jpg", "620x720+150+180")}
SIZE = {"scout": (1.86, 1.36), "tracker": (2.02, 1.60), "courier": (2.05, 1.61), "ranger": (2.04, 1.62), "mira": (2.0, 1.57), "ivar": (1.95, 1.49), "runa": (1.95, 1.48), "soren": (1.95, 1.49), "aksel": (1.92, 1.48), "orm": (2.1, 1.55), "edda": (2.0, 1.5), "tor": (2.0, 1.6)}
h, ey = SIZE.get(WHO, (2.0, 1.5))
tmp = tempfile.mkdtemp(prefix="wo_up_")
item = lambda yaw: [dict(model="%s/characters/%s.glb" % (M, WHO), yaw=yaw, clip=CLIP, time=0.0)]
bg = dict(bg="#ede0da", ground_color="#ede0da")
shots = [dict(out=tmp + "/a.png", size=(1000, 1600), items=item(33), cam=dict(pos=[0, h * .56, 9], target=[0, h * .475, 0], ortho=h), **bg),
         dict(out=tmp + "/b.png", size=(1000, 1600), items=item(28), ground=False, cam=dict(pos=[0, ey - .02, 6], target=[0, ey - .10, 0], ortho=.80), **bg),
         dict(out=tmp + "/c.png", size=(1000, 1600), items=item(188), cam=dict(pos=[0, h * .56, 9], target=[0, h * .475, 0], ortho=h), **bg)]
if WHO in BEHIND:
    run = [dict(model="%s/characters/%s.glb" % (M, WHO), yaw=207, clip="run", time=.17)]
    shots.append(dict(out=tmp + "/d.png", size=(1250, 1600), items=run, cam=dict(pos=[-.12, h * .62, 9], target=[-.12, h * .475, 0], ortho=h), **bg))
src = open(os.path.join(HERE, "shots.py")).read()
exec(src[src.index("def stage("):src.index("def dur(")])          # the scratch project is made in one place
stage(tmp)
json.dump(dict(shots=shots, brush=os.path.join(ROOT, "game/assets/textures/brush.png"), sun_energy=.50, ambient=.50, sun=40, sun_pitch=30), open(tmp + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", tmp, "--rendering-method", "gl_compatibility", "--", tmp + "/shots.json"], capture_output=True, text=True)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l.upper())[:2000])
cmd = ["magick", tmp + "/a.png", tmp + "/b.png", tmp + "/c.png"]
if WHO in BEHIND:
    f, crop = BEHIND[WHO]
    cmd += [tmp + "/d.png", "(", os.path.join(SHEET, f), "-crop", crop, "+repage", "-resize", "x1600", ")"]
elif WHO in REF:
    f, crop = REF[WHO]
    cmd += ["(", os.path.join(SHEET, f), "-crop", crop, "+repage", "-resize", "x1600", ")"]
for q in range(88, 30, -6):
    subprocess.run(cmd + ["+append", "-resize", "x1600", "-quality", str(q), OUT], check=True)
    if os.path.getsize(OUT) < 400e3:
        break
print("wrote", OUT, os.path.getsize(OUT))
shutil.rmtree(tmp)
