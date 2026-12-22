"""Checks the enemies against section E of docs/contracts/art-adventure.md, reading only the files, never the generator.
python3 check.py [--models DIR] [--info DIR] [--only name,name]   (re-runs itself in Blender's Python when numpy is missing)

foot slide   the sole point that carries a foot may differ by 3 % at most from the speed the clip is made for, mean and worst
planted      in clips that stay in place (or move by the way given in the manifest) a foot on the ground stays where it is
strike       the point of the weapon is measured: it passes the front, or meets the ground, at the time the contract names"""
import glob
import hashlib
import json
import os
import re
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
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
MODELS = arg("--models", os.path.join(ROOT, "game/assets/models"))
ONLY = [x for x in arg("--only", "").split(",") if x]
SLIDE, PLANT, WHEN = 3.0, .012, .035       # percent; metres a planted sole may creep per clip; seconds a blow may miss its time
FEET = ["foot_l", "foot_r"]

HUMAN = {"wake": .9, "stagger": .6, "knockdown": .8, "get_up": 1.1, "sidestep_l": .45, "sidestep_r": .45}
OLD = "idle idle_look walk run sprint walk_back strafe_l strafe_r fall slide glide aim_idle talk talk_b sit downed revive dead turn_l turn_r jump double_jump land land_hard roll dash flap fire reload interact hit victory windup strike throw".split()
# strikes: clip -> (bone that carries the weapon, contract time, what is measured)
C = {
    "sentinel": dict(dir="characters", tris=(3000, 6000), height=None, loops="stalk chase search listen", fixed=dict(HUMAN, lunge=1.1, cut_a=.75, cut_b=.6), old=OLD, speeds={"stalk": 6.4, "chase": 5.2}, feet=FEET,
                     strikes={"cut_a": ("blade", .45, "front"), "cut_b": ("blade", .30, "front"), "lunge": ("blade", .85, "land")}, still="wake stagger cut_a cut_b search listen", side=("sidestep_l", "sidestep_r"), flat="knockdown get_up", chains=()),
    "warden": dict(dir="characters", tris=(3000, 6000), height=None, loops="stalk chase search listen", fixed=dict(HUMAN, fan=1.3, ground_slam=1.4, horn=1.6), old=OLD, speeds={"stalk": 2.2, "chase": 2.6}, feet=FEET,
                   strikes={"fan": ("hand_socket_r", .90, "front"), "ground_slam": ("hand_socket_r", .95, "ground")}, still="wake stagger fan ground_slam horn search listen", side=("sidestep_l", "sidestep_r"), flat="", chains=()),
    "drifter": dict(dir="enemies", tris=(1500, 2500), height=(2.4, .15), loops="hover drift circle_l circle_r", fixed={"dive": 1.0, "grab": .5, "stagger": .6, "scatter": .9, "gather": 1.2}, old=[], speeds={}, feet=[],
                    strikes={"dive": ("hand_r", None, "front"), "grab": ("hand_r", None, "front")}, still="", side=(), flat="", chains=("ribbon_l", "ribbon_r", "coat_l", "coat_r", "coat_b", "tail")),
    "first": dict(dir="enemies", tris=(3500, 6000), height=(5.2, .25), loops="listen walk still stand loom", fixed={"turn": 1.5, "stand_up": 4.0, "sweep": 1.8, "ring": 2.0, "call": 2.4, "cast": 1.4, "stagger": 1.0, "kneel": 2.5, "shatter": 2.0}, old=[], speeds={"walk": 1.4}, feet=FEET,
                  strikes={"sweep": ("stone", 1.1, "front"), "ring": ("stone", 1.3, "ground")}, still="listen sweep ring call cast stagger", side=(), flat="", chains=("coat_l", "coat_r", "coat_b", "scarf", "hair")),
}
SHARDS = {"shards_still": ("sentinel", 1.85), "shards_warden": ("warden", 2.5), "shards_first": ("first", 5.2)}
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
fails = []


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
        self.tr = {}
        for a in self.j.get("animations", []):
            tr = {}
            for c in a["channels"]:
                s = a["samplers"][c["sampler"]]
                tr[(c["target"]["node"], c["target"]["path"])] = (self.acc(s["input"])[:, 0], self.acc(s["output"]))
            self.tr[a["name"]] = (max(t[-1] for t, _ in tr.values()), tr)

    def acc(self, i):
        a = self.j["accessors"][i]
        v = self.j["bufferViews"][a["bufferView"]]
        k = NC[a["type"]]
        x = np.frombuffer(self.b, CT[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], k).astype(float)
        if a.get("normalized"):
            x = x / {5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a["componentType"]]
        return x

    def mesh(self, i=0):
        pr = self.j["meshes"][i]["primitives"]
        return pr, {k: self.acc(v) for k, v in pr[0]["attributes"].items()}, self.acc(pr[0]["indices"]).astype(int).reshape(-1, 3)


def qmat(q):
    x, y, z, w = q / np.linalg.norm(q)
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
        if i not in M:
            n = g.nodes[i]
            x = np.eye(4)
            x[:3, :3] = qmat(key(tr, (i, "rotation"), t, n.get("rotation", [0, 0, 0, 1]))) * key(tr, (i, "scale"), t, n.get("scale", [1, 1, 1]))
            x[:3, 3] = key(tr, (i, "translation"), t, n.get("translation", [0, 0, 0]))
            M[i] = (m(g.par[i]) @ x) if i in g.par else x
        return M[i]
    return m


def frames(g, clip, k=1):
    T, tr = g.tr[clip]
    n = (max(len(t) for t, _ in tr.values()) - 1) * k
    return T, n, [pose(g, tr, i * T / n) for i in range(n + 1)]


def bound(g, at, b):
    """Vertices bound to bone b alone, in the bone's own frame."""
    sk = g.j["skins"][0]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    ji = sk["joints"].index(g.id[b])
    p = at["POSITION"][(at["WEIGHTS_0"] * (at["JOINTS_0"] == ji)).sum(1) > .98]
    p = np.unique(np.round(p, 5), axis=0)
    return p, ib[ji] @ np.c_[p, np.ones(len(p))].T


def soles(g, at, feet, h):
    o = {}
    for b in feet:
        p, q = bound(g, at, b)
        o[b] = (g.id[b], q[:, p[:, 1] < p[:, 1].min() + .015 * h])
    return o


def slide(g, at, clip, feet, want, h):
    """Mean and worst error of the planted soles against the speed wanted (x, z in m/s), in percent; lowest sole point."""
    T, n, fr = frames(g, clip)
    eps, v, low, per = .004 * max(1.0, h / 2), [], 9.0, {}
    for b, (i, p) in soles(g, at, feet, h).items():
        w = np.array([(f(i) @ p)[:3].T for f in fr])
        low = min(low, w[..., 1].min())
        for a in range(n):
            y = np.maximum(w[a, :, 1], w[a + 1, :, 1])
            k = int(np.argmin(y))
            if y[k] < eps:
                d = (w[a + 1, k] - w[a, k]) * n / T
                v.append([d[0], d[2]])
                per[b] = per.get(b, 0) + 1
    if len(per) < len(feet):
        return None, None, low
    v, s = np.array(v), np.linalg.norm(want)
    e = np.linalg.norm(v - want, axis=1) / s * 100
    return abs(np.linalg.norm(v.mean(0)) - s) / s * 100, e.max(), low


def planted(g, at, clip, feet, h, way=None):
    """Largest distance a sole creeps during one stay on the ground. way(t): what the body has travelled by then."""
    T, n, fr = frames(g, clip)
    eps, worst, low = .003 * max(1.0, h / 2), 0.0, 9.0
    go = np.array([way(i * T / n) if way else (0, 0) for i in range(n + 1)], float)
    for b, (i, p) in soles(g, at, feet, h).items():
        w = np.array([(f(i) @ p)[:3].T for f in fr])
        low = min(low, w[..., 1].min())
        w = w[..., :] + np.stack([go[:, 0], 0 * go[:, 0], go[:, 1]], -1)[:, None]
        run = np.zeros(2)
        for a in range(n):
            y = np.maximum(w[a, :, 1], w[a + 1, :, 1])
            k = int(np.argmin(y))
            if y[k] < eps:
                run = run + (w[a + 1, k] - w[a, k])[[0, 2]]
                worst = max(worst, np.linalg.norm(run))
            else:
                run = np.zeros(2)
    return worst, low


def closure(g, clip):
    r = p = 0.0
    for (n, path), (t, v) in g.tr[clip][1].items():
        if path == "rotation":
            r = max(r, np.degrees(2 * np.arccos(min(1.0, abs(v[0] @ v[-1]) / np.linalg.norm(v[0]) / np.linalg.norm(v[-1])))))
        else:
            p = max(p, np.linalg.norm(v[0] - v[-1]))
    return r, p


def blow(g, at, clip, bone, how, want, note):
    """When the weapon's point does what the contract says it does: passes straight ahead, or meets the ground."""
    T, n, fr = frames(g, clip, 4)
    p, q = bound(g, at, bone)
    i = g.id[bone]
    w = np.array([(f(i) @ q)[:3].T for f in fr])
    t = np.linspace(0, T, n + 1)
    tip = int(np.argmax(np.linalg.norm(p - p.mean(0), axis=1)))
    far = w[:, np.argmax(np.linalg.norm(q[:3].T, axis=1))]
    if how == "ground":
        y = w[..., 1].min(1)
        k = int(np.argmax(y <= y.min() + .01 * max(1, abs(y).max())))
        q_ = w[k, np.argmin(w[k, :, 1])]
        return t[k], "%.2f m above the snow, %.2f m ahead" % (y.min(), q_[2]), q_[2]
    if how == "land":
        y = np.minimum(*[np.array([f(g.id[b])[1, 3] for f in fr]) for b in FEET])
        a = note.get("moves", [0, T])
        air = (t > a[0] + .03) & (y > y[0] + .04)
        return t[np.nonzero(air)[0][-1] + 1], "leap from %.2f s, %.2f m high, reach %.2f m" % (t[np.nonzero(air)[0][0]], y.max() - y[0], far[int(np.argmin(abs(t - want))), 2]), far[int(np.argmin(abs(t - want))), 2]
    k = int(np.argmax(far[:, 2] >= far[:, 2].max() * .985))          # the moment it is out, not the end of the pause that follows
    return t[k], "reach %.2f m" % far[k, 2], far[k, 2]


man = {}
for f in ("characters", "enemies"):
    p = os.path.join(ROOT, "game/assets/MANIFEST-%s.json" % f)
    if os.path.exists(p):
        man.update(json.load(open(p))["files"])
if "--info" in sys.argv:                       # build notes of files that are not in the manifest yet
    for p in glob.glob(os.path.join(arg("--info", ""), ".*.json")):
        man[os.path.basename(p)[1:-5]] = json.load(open(p))


def common(name, g, lo, hi, skin=True):
    pr, at, idx = g.mesh()
    if skin and (len(g.j["meshes"]) != 1 or len(pr) != 1 or len(g.j["materials"]) != 1):
        bad("%s: %d meshes, %d primitives, %d materials (want 1 each)" % (name, len(g.j["meshes"]), len(pr), len(g.j["materials"])))
    if not lo <= len(idx) <= hi:
        bad("%s: %d triangles outside %d-%d" % (name, len(idx), lo, hi))
    if "COLOR_0" not in at:
        bad("%s: no vertex colour" % name)
    if skin and np.abs(at["WEIGHTS_0"].sum(1) - 1).max() > 1e-3:
        bad("%s: weights do not sum to one" % name)
    if g.j.get("images") or g.j.get("textures"):
        bad("%s: carries textures" % name)
    return at, idx


def foe(name, c):
    path = "%s/%s/%s.glb" % (MODELS, c["dir"], name)
    if not os.path.exists(path):
        return bad("%s: file missing" % name)
    g = G(path)
    at, idx = common(name, g, *c["tris"])
    loops = c["loops"].split()
    for q in loops + list(c["fixed"]) + c["old"]:
        if q not in g.tr:
            bad("%s: clip %s missing" % (name, q))
    worst = 0.0
    for q in loops:
        if q in g.tr:
            r, p = closure(g, q)
            worst = max(worst, r)
            if r > .5 or p > .001:
                bad("%s/%s: loop does not close (%.2f deg, %.4f m)" % (name, q, r, p))
    for q, T in c["fixed"].items():
        if q in g.tr and abs(g.tr[q][0] - T) > .002:
            bad("%s/%s: %.3f s, contract says %.2f" % (name, q, g.tr[q][0], T))
    print("%-13s %5d tris  %3d bones  %2d clips, new loops close within %.2f deg" % (name, len(idx), len(g.j["skins"][0]["joints"]), len(g.tr), worst))
    note = man.get(name, {}).get("clips", {})
    if name in man:
        for q in loops + list(c["fixed"]):
            if note.get(q, {}).get("loop") is not (q in loops):
                bad("%s/%s: manifest says loop %s" % (name, q, note.get(q, {}).get("loop")))
    y = at["POSITION"][:, 1]
    h = y.max() - y.min()
    if c["height"] and abs(h - c["height"][0]) > c["height"][1]:
        bad("%s: %.2f m tall, contract says %.1f" % (name, h, c["height"][0]))
    if c["dir"] == "enemies":
        print("  height %.2f m" % h)
    for s in c["chains"]:
        n = [b for b in g.id if b.startswith(s + "_") and b[len(s) + 1:].isdigit()]
        if len(n) < 2 or sorted(int(b[len(s) + 1:]) for b in n) != list(range(1, len(n) + 1)):
            bad("%s: chain %s is %s, want %s_1..n" % (name, s, sorted(n), s))
    for q, v in c["speeds"].items():
        if q not in g.tr:
            continue
        m, w, low = slide(g, at, q, c["feet"], np.array([0, -v]), h)
        if m is None:
            bad("%s/%s: a foot never touches the ground" % (name, q))
            continue
        print("  %-12s %.1f m/s  foot slide %.2f %% mean, %.2f %% worst, lowest sole %+.0f mm" % (q, v, m, w, low * 1000))
        if max(m, w) > SLIDE:
            bad("%s/%s: planted foot off by %.1f %% (limit %.0f)" % (name, q, max(m, w), SLIDE))
        if low < -.012 * max(1, h / 2):
            bad("%s/%s: sole %.0f mm under the ground" % (name, q, -low * 1000))
        if note and abs(note[q].get("speed", 0) - v) > 1e-6:
            bad("%s/%s: manifest speed %s, contract %.1f" % (name, q, note[q].get("speed"), v))
    if "stone" in g.id:
        q_ = bound(g, at, "stone")[1]
        deep = {q: min(float((f(g.id["stone"]) @ q_)[1].min()) for f in frames(g, q)[2]) for q in g.tr}
        print("  lowest point of the stone, m: " + ", ".join("%s %.2f" % a for a in deep.items()))
        for q, y_ in deep.items():
            if y_ < -.14:
                bad("%s/%s: the stone goes %.2f m into the snow" % (name, q, -y_))
    lim = PLANT * max(1, h / 2)
    out = []
    for q in c["still"].split() + list(c["side"]):
        if q not in g.tr:
            continue
        way = None
        if q in c["side"]:
            tv = note.get(q, {}).get("travel")
            if not tv:
                bad("%s/%s: no travel in the manifest" % (name, q))
                continue
            sm = lambda u: u * u * (3 - 2 * u)
            way = lambda t, tv=tv: (tv[0] * sm(min(max((t - tv[1]) / (tv[2] - tv[1]), 0), 1)), 0)
        d, low = planted(g, at, q, c["feet"], h, way)
        out.append("%s %.0f" % (q, d * 1000))
        if d > lim:
            bad("%s/%s: a standing foot creeps %.0f mm (limit %.0f)" % (name, q, d * 1000, lim * 1000))
        if low < -.012 * max(1, h / 2):
            bad("%s/%s: sole %.0f mm under the ground" % (name, q, -low * 1000))
    if out:
        print("  standing feet creep, mm: " + ", ".join(out))
    for q, (b, T, how) in c["strikes"].items():
        if q not in g.tr:
            continue
        T = note.get(q, {}).get("strike") if T is None else T
        if T is None:
            continue
        t, say, reach = blow(g, at, q, b, how, T, note.get(q, {}))
        print("  %-12s strike %.2f s, measured %.3f s (%s)" % (q, T, t, say))
        if abs(t - T) > WHEN:
            bad("%s/%s: the blow comes at %.3f s, contract says %.2f" % (name, q, t, T))
        if note and abs(note[q].get("reach", 9) - reach) > .15:
            bad("%s/%s: the point reaches %.2f m, the manifest says %s" % (name, q, reach, note[q].get("reach")))
        if note and note[q].get("strike") != T:
            bad("%s/%s: manifest strike %s, contract %.2f" % (name, q, note[q].get("strike"), T))


def shards(name, like, tall):
    path = "%s/enemies/%s.glb" % (MODELS, name)
    if not os.path.exists(path):
        return bad("%s: file missing" % name)
    g = G(path)
    kids = [n for n in g.nodes if "mesh" in n]
    if not 8 <= len(kids) <= 12:
        bad("%s: %d chunks, contract says 8-12" % (name, len(kids)))
    lo, hi, tris, off, red, ice, dark = np.full(3, 9.0), np.full(3, -9.0), [], 0.0, 0, 0, 0
    want = np.array([int("48151E"[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    want = np.where(want <= .04045, want / 12.92, ((want + .055) / 1.055) ** 2.4)
    whole = {k for k, v in man.get(name, {}).get("chunks", {}).items() if v.get("whole")}      # crown and lance: broken off, no inside
    for n in kids:
        at, idx = common("%s/%s" % (name, n["name"]), One(g, n["mesh"]), 20, 60, False)
        p = at["POSITION"]
        tris.append(len(idx))
        c = (p.min(0) + p.max(0)) / 2
        off = max(off, np.linalg.norm(c) / np.linalg.norm(p.max(0) - p.min(0)))
        w = p + np.array(n.get("translation", [0, 0, 0]))
        lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
        col = at["COLOR_0"][:, :3]
        r = np.abs(col - want).max(1) < .012
        red += r.any()
        if not r.any() and n["name"] not in whole:
            bad("%s/%s: no dried red in the core" % (name, n["name"]))
        ice += (col.min(1) > .25).any()
        dark += (col.max(1) < .12).any()
        a, b, d = (p[idx[:, i]] for i in range(3))
        vol = np.einsum("ij,ij->i", a, np.cross(b, d)).sum() / 6
        if vol <= 0:
            bad("%s/%s: turned inside out" % (name, n["name"]))
    print("%-13s %d chunks, %d-%d tris (%d in all), %.2f x %.2f x %.2f m, origins within %.0f %% of the middle; ice in %d, dark cloth in %d, dried red in %d" % (name, len(kids), min(tris), max(tris), sum(tris), *(hi - lo), off * 100, ice, dark, red))
    if off > .15:
        bad("%s: an origin is %.0f %% away from its chunk's centre" % (name, off * 100))
    if abs(hi[1] - lo[1] - tall) > .15 * tall:
        bad("%s: %.2f m high, the body is %.2f" % (name, hi[1] - lo[1], tall))
    if red < 8 or ice < 8 or dark < 8:
        bad("%s: at least 8 chunks need cloth outside, ice and dried red inside" % name)


class One:
    """One mesh of a file with several."""
    def __init__(self, g, i):
        self.g, self.i, self.j = g, i, {}

    def mesh(self):
        return self.g.mesh(self.i)


LISTED = re.search(r'^ENEMIES = "(.*)"', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "foes/registry.py")).read(), re.M).group(1).split() + ["sentinel", "warden"]
todo = [n for n in list(C) + list(SHARDS) if n not in LISTED]
if todo:
    print("in the contract but not made yet, NOT checked: " + " ".join(todo) + "\n")
for n, c in C.items():
    if n in LISTED and (not ONLY or n in ONLY):
        foe(n, c)
for n, (like, tall) in SHARDS.items():
    if n in LISTED and (not ONLY or n in ONLY):
        shards(n, like, tall)
if not ONLY and MODELS == os.path.join(ROOT, "game/assets/models"):
    own = {n for n, c in C.items() if c["dir"] == "enemies"} | set(SHARDS)
    own -= set(todo)
    p = os.path.join(ROOT, "game/assets/MANIFEST-enemies.json")
    e = json.load(open(p))["files"] if os.path.exists(p) else {}
    if set(e) != own:
        bad("manifest lists %s" % sorted(set(e) ^ own))
    for n in list(e) + ["sentinel", "warden"]:
        q = os.path.join(ROOT, "game/assets", man[n]["file"])
        if not os.path.exists(q) or hashlib.sha256(open(q, "rb").read()).hexdigest() != man[n]["sha256"]:
            bad("manifest: hash of %s does not match" % n)
    print("manifest: %d files, hashes compared" % (len(e) + 2))
if fails:
    print("\nFAILED %d" % len(fails))
    for f in fails:
        print("  " + f)
    sys.exit(1)
print("\nOK: all checks passed")
