"""How the joints bear it: the hardest frames of the hardest clips, near, from the front and from behind, with bare hands so nothing hides a wrist.
python3 deform.py MODELS_DIR OUT.jpg NAME"""
import json
import os
import subprocess
import sys
import tempfile
import shutil
HERE = os.path.dirname(os.path.abspath(__file__))
M, JPG, WHO = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
sys.argv = [sys.argv[0], M, ".", "none"]
src = open(os.path.join(HERE, "shots.py")).read().split("P = tempfile.mkdtemp")[0]
exec(compile(src, os.path.join(HERE, "shots.py"), "exec"))
# clip, share of its length, height of the middle of the picture
SET = (("run", .02, .9), ("run", .40, .9), ("sprint", .55, .9), ("slide", .3, .5), ("land_hard", .28, .6), ("aim_idle", 0, .9), ("sit", 0, .8), ("hang", 0, 1.0), ("ride", 0, .9), ("bow_aim", 0, 1.0))
SET = [q for q in SET if q[0] in dur(ch(WHO))]          # Orm neither rides nor flies
h_ = (len(SET) + 1) // 2
tmp = tempfile.mkdtemp(prefix="wo_de_")
shots, rows = [], []
for v, yaw in (("f", 38), ("b", 152)):
    fs = []
    for i, (c, u, cy) in enumerate(SET):
        f = "%s/%s%d.png" % (tmp, v, i)
        shots.append(dict(out=f, size=(480, 600), ground=False, items=[dict(model="%s/characters/%s.glb" % (M, WHO), yaw=yaw, clip=c, time=u * dur(ch(WHO))[c])], cam=dict(pos=[0, cy + .5, 9], target=[0, cy, 0], ortho=2.0)))
        fs.append(f)
    rows += [fs[:h_], fs[h_:]]
stage(tmp)
json.dump(dict(shots=shots, brush=BRUSH), open(tmp + "/shots.json", "w"))
r = subprocess.run([GODOT, "--path", tmp, "--rendering-method", "gl_compatibility", "--", tmp + "/shots.json"], capture_output=True, text=True)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l.upper())[:2000])
cmd = ["magick"]
for a in (0, 2, 1, 3):
    cmd += ["("] + rows[a] + ["+append", ")"]
for q in range(88, 30, -6):
    subprocess.run(cmd + ["-append", "-quality", str(q), JPG], check=True)
    if os.path.getsize(JPG) < 400e3:
        break
print("wrote", JPG, os.path.getsize(JPG))
shutil.rmtree(tmp)
