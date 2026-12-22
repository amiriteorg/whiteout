"""Checks the exported GLBs against docs/contracts/art-characters.md, reading only the files, never the generator.
python3 check.py [--models DIR]   (re-runs itself in Blender's Python when numpy is missing)"""
import glob
import hashlib
import json
import os
import struct
import subprocess
import sys
try:
    import numpy as np
except ImportError:
    py = sorted(glob.glob("/Applications/Blender.app/Contents/Resources/*/python/bin/python3*"))
    if not py or os.environ.get("WO_REEXEC"):
        sys.exit("check.py needs numpy (Blender's Python was not found)")
    sys.exit(subprocess.call([py[-1], "-B"] + sys.argv, env=dict(os.environ, WO_REEXEC="1")))
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MODELS = sys.argv[sys.argv.index("--models") + 1] if "--models" in sys.argv else os.path.join(ROOT, "game/assets/models")
SLIDE = 8.0            # percent, from the ticket
PEOPLE = "scout tracker courier ranger mira ivar runa soren aksel sentinel warden".split()
BONES = ("root hips spine chest neck head shoulder_l shoulder_r upper_arm_l upper_arm_r lower_arm_l lower_arm_r hand_l hand_r upper_leg_l upper_leg_r lower_leg_l lower_leg_r foot_l foot_r "
         "hand_socket_r back_socket scarf_1 scarf_2 scarf_3 scarf_4 coat_l_1 coat_l_2 coat_r_1 coat_r_2 coat_b_1 coat_b_2").split()
LOOPS = "idle idle_look walk run sprint walk_back strafe_l strafe_r fall slide glide aim_idle talk talk_b sit downed revive dead".split()
SHOTS = "turn_l turn_r jump double_jump land land_hard roll dash flap fire reload interact hit victory windup strike throw".split()
FIXED = {"double_jump": .45, "dash": .35, "flap": .5, "reload": 1.1, "windup": .8, "strike": .35, "throw": .9}
PLAY = "scout tracker courier ranger".split()          # the playable four can also ride, hang from the glider and cast
PLOOPS, PSHOTS = "ride ride_fast hang cast_hold".split(), "cast veil mount".split()
PFIXED = {"cast": .6, "veil": .7, "mount": .6}
SEAT, BAR = (0, .80, 0), (.27, .60, .34)               # hips bone while riding; left fist from back_socket, chest axes, right is mirrored
SPEED = {"walk": (2.8, 0), "run": (4.7, 0), "sprint": (6.5, 0), "walk_back": (2.6, 180), "strafe_l": (2.6, 90), "strafe_r": (2.6, -90)}
WINGS = dict(bones=["wing_%s_%d" % (s, i) for s in "lr" for i in (1, 2, 3)], clips=["fold", "unfold", "glide", "flap"], loops=["glide"], fixed={"fold": .3, "unfold": .3, "flap": .5})
GROUND = "idle look walk run jump".split()
WILD = {a: GROUND + (["howl", "growl", "bite"] if a == "wolf" else []) for a in ("reindeer", "reindeer_cow", "fox", "hare", "wolf")}
WILD.update({a: "idle hop takeoff fly soar".split() for a in ("raven", "eagle")})
WLOOPS = "idle graze sniff walk run growl fly soar".split()
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}
fails, rows = [], []


def bad(m):
    fails.append(m)


class G:
    def __init__(self, path):
        b = open(path, "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.b = b[28 + n:]
        self.nodes = self.j["nodes"]
        self.id = {x["name"]: i for i, x in enumerate(self.nodes)}
        self.par = {c: i for i, x in enumerate(self.nodes) for c in x.get("children", [])}

    def acc(self, i):
        a = self.j["accessors"][i]
        v = self.j["bufferViews"][a["bufferView"]]
        k = NC[a["type"]]
        x = np.frombuffer(self.b, CT[a["componentType"]], a["count"] * k, v["byteOffset"]).reshape(a["count"], k).astype(float)
        if a.get("normalized"):
            x = x / {5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a["componentType"]]
        return x

    def mesh(self):
        pr = self.j["meshes"][0]["primitives"]
        at = pr[0]["attributes"]
        return pr, {k: self.acc(v) for k, v in at.items()}, self.acc(pr[0]["indices"]).astype(int).reshape(-1, 3)

    def clip(self, name):
        a = next(x for x in self.j["animations"] if x["name"] == name)
        T = max(self.j["accessors"][s["input"]]["max"][0] for s in a["samplers"])
        tr = {}
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            tr[(c["target"]["node"], c["target"]["path"])] = (self.acc(s["input"])[:, 0], self.acc(s["output"]))
        return T, tr


def qmat(q):
    q = q / np.linalg.norm(q)
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def key(tr, k, t, d):
    if k not in tr:
        return np.array(d, float)
    ts, v = tr[k]
    if len(ts) == 1:
        return v[0]
    i = min(max(int(np.searchsorted(ts, t, side="right")) - 1, 0), len(ts) - 2)
    u = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1)
    a, b = v[i], v[i + 1]
    if len(a) == 4 and a @ b < 0:
        b = -b
    return a * (1 - u) + b * u


def pose(g, tr, t):
    M = {}

    def m(i):
        if i in M:
            return M[i]
        n = g.nodes[i]
        x = np.eye(4)
        x[:3, :3] = qmat(key(tr, (i, "rotation"), t, n.get("rotation", [0, 0, 0, 1])))
        x[:3, 3] = key(tr, (i, "translation"), t, n.get("translation", [0, 0, 0]))
        M[i] = (m(g.par[i]) @ x) if i in g.par else x
        return M[i]
    return m


def soles(g, at, bones):
    """Lowest vertices bound to each foot bone, with the matrices to skin them."""
    sk = g.j["skins"][0]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    out = {}
    for b in bones:
        ji = sk["joints"].index(g.id[b])
        w = (at["WEIGHTS_0"] * (at["JOINTS_0"] == ji)).sum(1)
        p = at["POSITION"][w > .99]
        p = np.unique(np.round(p[p[:, 1] < p[:, 1].min() + .03], 5), axis=0)
        out[b] = (g.id[b], (ib[ji] @ np.c_[p, np.ones(len(p))].T))
    return out


def slide(g, at, name, bones, speed, heading, eps=.004):
    """Mean and worst horizontal speed error of the sole point that carries the foot while it is on the ground."""
    T, tr = g.clip(name)
    n = max(len(t) for t, _ in tr.values()) - 1          # sampled at the clip's own key rate: 30, or 60 for the quickest gallops
    S = soles(g, at, bones)
    fr = [pose(g, tr, i * T / n) for i in range(n + 1)]
    want = -speed * np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))])
    v, low, per = [], 9.0, {}
    for b, (i, p) in S.items():
        w = np.array([(f(i) @ p)[:3].T for f in fr])
        low = min(low, w[..., 1].min())
        for a in range(n):
            y = np.maximum(w[a, :, 1], w[a + 1, :, 1])
            k = int(np.argmin(y))
            if y[k] < eps:
                d = (w[a + 1, k] - w[a, k]) * n / T
                v.append(np.array([d[0], d[2]]))
                per[b] = per.get(b, 0) + 1
    if len(per) < len(bones):
        return None, None, low, per
    v = np.array(v)
    e = np.linalg.norm(v - want, axis=1) / speed * 100
    return abs(np.linalg.norm(v.mean(0)) - speed) / speed * 100, e.max(), low, per


def closure(g, name):
    T, tr = g.clip(name)
    r = p = 0.0
    for (n, path), (t, v) in tr.items():
        if path == "rotation":
            r = max(r, np.degrees(2 * np.arccos(min(1.0, abs(v[0] @ v[-1]) / np.linalg.norm(v[0]) / np.linalg.norm(v[-1])))))
        else:
            p = max(p, np.linalg.norm(v[0] - v[-1]))
    return r, p


def rider(name, g):
    """The hips stay on the seat in the riding clips, and both fists stay on the glider's bar."""
    far = off = 0.0
    for c in ("ride", "ride_fast"):
        T, tr = g.clip(c)
        far = max([far] + [np.linalg.norm(pose(g, tr, t)(g.id["hips"])[:3, 3] - SEAT) for t in np.linspace(0, T, 25)])
    for c in ("hang", "glide"):
        T, tr = g.clip(c)
        for t in np.linspace(0, T, 25):
            f = pose(g, tr, t)
            B, C = f(g.id["back_socket"]), f(g.id["chest"])[:3, :3]
            for i, s in ((g.id["hand_socket_r"], -1),):
                off = max(off, np.linalg.norm(C.T @ (f(i)[:3, 3] - B[:3, 3]) - np.array(BAR) * [s, 1, 1]))
    if far > .002:
        bad("%s: hips leave the seat by %.0f mm while riding" % (name, far * 1000))
    if off > .035:
        bad("%s: right fist is %.0f mm off the glider's bar" % (name, off * 1000))
    return far, off


def common(name, path, lo, hi):
    if not os.path.exists(path):
        bad("%s: file missing" % name)
        return None
    g = G(path)
    pr, at, idx = g.mesh()
    if len(g.j["meshes"]) != 1 or len(pr) != 1 or len(g.j["materials"]) != 1:
        bad("%s: %d meshes, %d primitives, %d materials (want 1 each)" % (name, len(g.j["meshes"]), len(pr), len(g.j["materials"])))
    if not lo <= len(idx) <= hi:
        bad("%s: %d triangles outside %d-%d" % (name, len(idx), lo, hi))
    if "COLOR_0" not in at:
        bad("%s: no vertex colour" % name)
    if "WEIGHTS_0" in at and np.abs(at["WEIGHTS_0"].sum(1) - 1).max() > 1e-3:
        bad("%s: weights do not sum to one" % name)
    return g, at, idx


def clips(name, g, want, loops, fixed):
    have = [a["name"] for a in g.j.get("animations", [])]
    for c in want:
        if c not in have:
            bad("%s: clip %s missing" % (name, c))
    worst = 0
    for c in have:
        T, _ = g.clip(c)
        if c in fixed and abs(T - fixed[c]) > .002:
            bad("%s/%s: %.3f s, contract says %.2f" % (name, c, T, fixed[c]))
        if c in loops:
            r, p = closure(g, c)
            worst = max(worst, r)
            if r > .5 or p > .001:
                bad("%s/%s: loop does not close (%.2f deg, %.4f m)" % (name, c, r, p))
    return len(have), worst


print("%-14s %6s %6s %6s  %s" % ("people", "tris", "clips", "loop°", "foot-slide % mean/worst, lowest sole mm"))
for n in PEOPLE:
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 3000, 6000)
    if not r:
        continue
    g, at, idx = r
    for b in BONES:
        if b not in g.id:
            bad("%s: bone %s missing" % (n, b))
    pl = n in PLAY
    k, lw = clips(n, g, LOOPS + SHOTS + (PLOOPS + PSHOTS if pl else []), LOOPS + PLOOPS, dict(FIXED, **PFIXED))
    o = []
    for c, (s, h) in SPEED.items():
        m, w, low, per = slide(g, at, c, ["foot_l", "foot_r"], s, h)
        if m is None:
            bad("%s/%s: a foot never touches the ground %s" % (n, c, per))
            continue
        o.append("%s %.1f/%.1f %+.0f" % (c, m, w, low * 1000))
        if w > SLIDE:
            bad("%s/%s: planted foot off by %.1f%% (limit %.0f)" % (n, c, w, SLIDE))
        if low < -.012:
            bad("%s/%s: sole %.0f mm under the ground" % (n, c, -low * 1000))
    if pl:
        o.append("seat %.1f mm, bar %.0f mm" % tuple(1000 * v for v in rider(n, g)))
    print("%-14s %6d %6d %6.2f  %s" % (n, len(idx), k, lw, " | ".join(o)))
r = common("wings", MODELS + "/characters/wings.glb", 1, 1500)
if r:
    g, at, idx = r
    for b in WINGS["bones"]:
        if b not in g.id:
            bad("wings: bone %s missing" % b)
    k, lw = clips("wings", g, WINGS["clips"], WINGS["loops"], WINGS["fixed"])
    print("%-14s %6d %6d %6.2f" % ("wings", len(idx), k, lw))
for n in ("launcher", "longbow_rifle"):
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 1, 1000)
    if r:
        g, at, idx = r
        if "Muzzle" not in g.id:
            bad("%s: no Muzzle node" % n)
        else:
            z = g.nodes[g.id["Muzzle"]]["translation"][2]
            if z < at["POSITION"][:, 2].max() - .02:
                bad("%s: Muzzle is not at the front (+Z)" % n)
        print("%-14s %6d" % (n, len(idx)))
man = json.load(open(os.path.join(ROOT, "game/assets/MANIFEST-characters.json"))) if os.path.exists(os.path.join(ROOT, "game/assets/MANIFEST-characters.json")) else {"files": {}}
for n, want in WILD.items():
    r = common(n, "%s/wildlife/%s.glb" % (MODELS, n), 500, 2000)
    if not r:
        continue
    g, at, idx = r
    k, lw = clips(n, g, want, WLOOPS, {})
    have = [a["name"] for a in g.j["animations"]]
    if n not in ("raven", "eagle") and not ({"graze", "sniff"} & set(have)):
        bad("%s: needs graze or sniff" % n)
    o = []
    sp = man["files"].get(n, {}).get("speeds", {})
    if n not in ("raven", "eagle"):
        feet = ["%s_foot_%s" % (e, s) for e in ("front", "hind") for s in "lr"]
        for c in ("walk", "run"):
            if c not in sp:
                bad("%s: manifest has no speed for %s" % (n, c))
                continue
            m, w, low, per = slide(g, at, c, feet, sp[c], 0)
            if m is None:
                bad("%s/%s: a foot never touches the ground %s" % (n, c, per))
                continue
            o.append("%s@%.1f %.1f/%.1f %+.0f" % (c, sp[c], m, w, low * 1000))
            if w > SLIDE:
                bad("%s/%s: planted foot off by %.1f%% (limit %.0f)" % (n, c, w, SLIDE))
            if low < -.012:
                bad("%s/%s: foot %.0f mm under the ground" % (n, c, -low * 1000))
    print("%-14s %6d %6d %6.2f  %s" % (n, len(idx), k, lw, " | ".join(o)))
names = set(PEOPLE) | {"wings", "launcher", "longbow_rifle"} | set(WILD)
if set(man["files"]) != names:
    bad("manifest lists %s" % sorted(set(man["files"]) ^ names))
for n, e in man["files"].items():
    p = os.path.join(ROOT, "game/assets", e["file"])
    if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != e["sha256"]:
        bad("manifest: hash of %s does not match" % n)
print("manifest: %d files, hashes compared" % len(man["files"]))
if fails:
    print("\nFAILED %d" % len(fails))
    for f in fails:
        print("  " + f)
    sys.exit(1)
print("\nOK: all checks passed")
