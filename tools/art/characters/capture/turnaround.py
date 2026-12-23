"""A person beside their row of a turnaround sheet, in the game's own shader: the drawing's four sides, ours below them, then the head from the front, half
turned, from the side and from behind.   python3 turnaround.py MODELS_DIR OUT.jpg NAME [clip]   (needs Godot in .toolchain and ImageMagick)"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
M, JPG, WHO = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
CLIP = sys.argv[4] if len(sys.argv) > 4 else "rest"
sys.argv = [sys.argv[0], M, ".", "none"]
src = open(os.path.join(HERE, "shots.py")).read().split("P = tempfile.mkdtemp")[0]
exec(compile(src, os.path.join(HERE, "shots.py"), "exec"))
SUBJ = {"scout": ("kira", 1.50, 1.24), "tracker": ("eli", 1.74, 1.60), "courier": ("boden", 2.02, 1.84), "ranger": ("silva", 1.88, 1.74), "orm": ("wayfarer", 1.86, 1.66), "ivar": ("weather_observer", 1.76, 1.56), "soren": ("lodge_keeper", 1.80, 1.62)}
who, tall, ey = SUBJ[WHO]
# the rows and columns of the sheets are those of likeness.py
like = open(os.path.join(ROOT, "tools/art/likeness.py")).read()
ns = {}
exec(like[like.index("P4 = ["):like.index("TALL = ")], ns)
sheet, y0, y1, cols = ns["ROWS"][who]
SHEET = os.path.join(ROOT, "docs/concept/turnaround-%s.jpg" % sheet)
w, h = (int(v) for v in subprocess.check_output(["magick", "identify", "-format", "%w %h", SHEET], text=True).split())
rh = (y1 - y0) * h
PX = 900
mpp = tall / (rh * .965)          # the figures fill nearly the whole row
tmp = tempfile.mkdtemp(prefix="wo_turn_")
bg = dict(bg="#fff6ef", ground=False)
H = rh * mpp
wd = [(b - a) * w * mpp for a, b in cols]
it = lambda yaw: [dict(model="%s/characters/%s.glb" % (M, WHO), yaw=yaw, clip=CLIP, time=0.0)]
shots = [dict(out="%s/%d.png" % (tmp, i), size=(int(PX * wd[i] / H), PX), items=it(yw), cam=dict(pos=[0, H / 2 - .02, 9], target=[0, H / 2 - .02, 0], ortho=H), **bg) for i, yw in enumerate((0, -90, 180, 90))]
shots += [dict(out="%s/h%d.png" % (tmp, i), size=(700, 700), items=it(yw), cam=dict(pos=[0, ey, 6], target=[0, ey, 0], ortho=.46), **bg) for i, yw in enumerate((0, 30, -90, 180))]
stage(tmp)
json.dump(dict(shots=shots, brush=BRUSH, sun_energy=.50, ambient=.50, sun=-24, sun_pitch=38), open(tmp + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", tmp, "--rendering-method", "gl_compatibility", "--", tmp + "/shots.json"], capture_output=True, text=True)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l.upper() and "rest" not in l)[:2000])
top, head = ["("], ["("]
k = PX / rh
for i, (a, b) in enumerate(cols):
    top += ["(", SHEET, "-crop", "%dx%d+%d+%d" % ((b - a) * w, rh, a * w, y0 * h), "+repage", "-resize", "x%d" % PX, ")"]
hs = int(.46 / mpp)
for i, q in ((0, 0), (1, 1), (2, 2)):          # heads of the drawing: front, left, back
    a, b = cols[q]
    top_ = y0 * h + (rh - ey / mpp) - hs / 2 + .012 * rh
    head += ["(", SHEET, "-crop", "%dx%d+%d+%d" % (hs, hs, (a + b) / 2 * w - hs / 2, max(0, top_)), "+repage", "-resize", "700x700!", ")"]
top += ["+append", ")"]
head += ["+append", ")"]
own = ["("] + ["%s/%d.png" % (tmp, i) for i in range(4)] + ["+append", ")"]
hown = ["("] + ["%s/h%d.png" % (tmp, i) for i in (0, 2, 3, 1)] + ["+append", ")"]
for q in range(90, 30, -6):
    subprocess.run(["magick", "(", *top, *own, "-append", ")", "(", *head, "-resize", "x480", ")", "(", *hown, "-resize", "x480", ")", "-background", "#fff6ef", "-append", "-quality", str(q), JPG], check=True)
    if os.path.getsize(JPG) < 400e3:
        break
print("wrote", JPG, os.path.getsize(JPG))
shutil.rmtree(tmp)
