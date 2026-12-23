"""One of the heroes beside expedition-cast.jpg or the sheet of their own, at the size of the sheet: three quarters, front, back and side, then the head.
python3 beside.py MODELS_DIR OUT.jpg NAME [clip]   (needs Godot in .toolchain and ImageMagick)"""
import json
import os
import subprocess
import sys
import tempfile
import shutil
HERE = os.path.dirname(os.path.abspath(__file__))
M, JPG, WHO = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
CLIP = sys.argv[4] if len(sys.argv) > 4 else "idle"
sys.argv = [sys.argv[0], M, ".", "none"]
src = open(os.path.join(HERE, "shots.py")).read().split("P = tempfile.mkdtemp")[0]
exec(compile(src, os.path.join(HERE, "shots.py"), "exec"))
SHEET = os.path.join(ROOT, "docs/concept/expedition-cast.jpg")
# crop of the sheet; metres per pixel of the sheet; row of the soles; head crop; height of the eyes
REF = {"scout": ("390x590+20+150", .003311, 722, "150x150+62+212", 1.44), "tracker": ("400x590+410+150", .003311, 722, "150x150+440+155", 1.66),
       "courier": ("520x850+42+15", .002494, 847, "200x200+202+15", 1.86, "tripo/sheet-boden-body.jpg"), "ranger": ("420x850+92+15", .002233, 848, "190x190+205+35", 1.64, "tripo/sheet-silva-body.jpg"),
       "freya": ("400x840+118+20", .00214, 835, "190x190+222+45", 1.53, "tripo/sheet-freya-body.jpg"),
       "orm": ("460x850+22+15", .002414, 818, "200x200+162+45", 1.70, "tripo/sheet-orm-body.jpg"),
       "ivar": ("480x850+36+15", .002155, 844, "190x190+181+30", 1.55, "tripo/sheet-ivar-body.jpg"),
       "runa": ("440x850+42+15", .002141, 849, "190x190+167+15", 1.54, "tripo/sheet-runa-body.jpg"),
       "tor": ("460x850+22+15", .002202, 857, "190x190+157+15", 1.62, "tripo/sheet-tor-body.jpg"),
       "soren": ("540x850+15+15", .002326, 826, "200x200+185+60", 1.55, "tripo/sheet-soren-body.jpg")}
crop, mpp, sole, hcrop, ey = REF[WHO][:5]
if len(REF[WHO]) > 5:          # who came later has a sheet of their own
    SHEET = os.path.join(ROOT, "docs/concept", REF[WHO][5])
w, h, x, y = (int(v) for v in crop.replace("x", "+").split("+"))
PX = 1000
H = h * mpp
cy = H / 2 - (y + h - sole) * mpp
tmp = tempfile.mkdtemp(prefix="wo_up_")
bg = dict(bg="#ede0da", ground_color="#ede0da")
item = lambda yaw: [dict(model="%s/characters/%s.glb" % (M, WHO), yaw=yaw, clip=CLIP, time=0.0)]
shots = [dict(out="%s/%s.png" % (tmp, n), size=(int(PX * .53), PX), items=item(yw), cam=dict(pos=[0, cy + .5, 9], target=[0, cy, 0], ortho=H), **bg) for n, yw in (("a", 24), ("b", 0), ("c", 180), ("d", 90))]
hs = int(hcrop.split("x")[0]) * mpp
shots += [dict(out="%s/%s.png" % (tmp, n), size=(PX, PX), ground=False, items=item(yw), cam=dict(pos=[0, ey + .1, 6], target=[0, ey, 0], ortho=hs), **bg) for n, yw in (("e", 28), ("f", 0), ("g", 90), ("h", 200))]
stage(tmp)
json.dump(dict(shots=shots, brush=BRUSH, sun_energy=.50, ambient=.50, sun=-32, sun_pitch=38), open(tmp + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", tmp, "--rendering-method", "gl_compatibility", "--", tmp + "/shots.json"], capture_output=True, text=True)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l.upper())[:2000])
top = ["(", "(", SHEET, "-crop", crop, "+repage", "-resize", "x%d" % PX, ")"] + ["%s/%s.png" % (tmp, n) for n in "abcd"] + ["+append", ")"]
low = ["(", "(", SHEET, "-crop", hcrop, "+repage", "-resize", "x%d" % PX, ")"] + ["%s/%s.png" % (tmp, n) for n in "efgh"] + ["+append", ")"]
for q in range(90, 30, -6):
    subprocess.run(["magick"] + top + low + ["-resize", "2400x", "-append", "-quality", str(q), JPG], check=True)
    if os.path.getsize(JPG) < 400e3:
        break
print("wrote", JPG, os.path.getsize(JPG))
shutil.rmtree(tmp)
