"""Checks the exported creatures against docs/contracts/art-ancient-wilds.md, reading only the files, never the generator.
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
SLIDE, LOCK = 8.0, 6.0          # percent (ticket); a knee or hock bent less than this many degrees counts as locked

QUAD = ["%s_%s_%s" % (e, s, k) for e in ("front", "hind") for s in ("upper", "lower", "cannon", "foot") for k in "lr"]
TWO = ["%s_%s" % (s, k) for s in ("upper_leg", "lower_leg", "foot") for k in "lr"]
n_ = lambda f, a, b=None: [f % i for i in range(a, (b or a) + 1)] if b else [f % i for i in range(1, a + 1)]
#            budget, loops, one-shots, speeds from the contract, fixed lengths, legs, other bones, (what is measured, metres, tolerance)
C = {
    "elk": (8000, "idle graze walk run", "look jump land bow rear", {"walk": 2.0, "run": 14.0}, {}, "quad", ["seat", "neck", "head"] + n_("mane_%d", 3), ("withers", 2.6)),
    "owl": (8000, "perch fly soar dive", "look ruffle takeoff land", {}, {}, "two", ["seat", "neck", "head"], ("height", 2.2)),
    "manta": (3000, "glide", "turn", {}, {"glide": 6.0}, None, ["head"] + n_("ribbon_l_%d", 5) + n_("ribbon_r_%d", 5), ("span", 14.0)),
    "ribbon_fox": (2500, "idle walk run", "look beckon jump vanish", {"walk": 1.5, "run": 8.5}, {}, "quad", ["neck", "head"] + n_("ribbon_l_%d", 5) + n_("ribbon_r_%d", 5), ("height", .7)),
    "lynx": (7000, "idle crouch prowl run", "look leap", {"prowl": 1.8, "run": 11.0}, {}, "quad", ["seat", "neck", "head", "jaw"] + n_("tuft_l_%d", 2) + n_("tuft_r_%d", 2), ("withers", 1.1)),
    "wisp": (600, "drift", "open fade", {}, {}, None, [], ("height", .6)),
    "branchwalker": (6000, "stand walk", "look bend", {"walk": 1.6}, {}, "two", ["neck", "head"] + ["arm_%s_%d" % (k, i) for k in "lr" for i in (1, 2, 3)], ("height", 17.0)),
    "guardian": (5000, "rubble stand walk", "rise block slam settle", {"walk": 1.8}, {"rise": 3.0}, "two", ["neck", "head"], ("height", 4.5)),
    "serpent": (5000, "swim", "breach", {}, {"breach": 7.0}, None, ["head"] + n_("spine_%02d", 16), ("length", 46.0)),
    "spirit_wolf": (7000, "idle walk run growl", "howl fade", {"walk": 1.8, "run": 9.5}, {}, "quad", ["seat", "neck", "head", "jaw", "mane"] + n_("wisp_%d", 2), ("withers", 1.3)),
    "moth": (60, "", "", {}, {}, None, [], ("span", .16)),
    "musk_ox": (2500, "idle graze walk run", "look stamp", {"walk": 1.2, "run": 6.0}, {}, "quad", ["neck", "head"], ("withers", 1.4)),
    "cloud_whale": (6000, "swim", "", {}, {"swim": 12.0}, None, ["body", "neck", "head"] + n_("spine_%d", 5) + ["%s_%s_%d" % (a, k, i) for a, m in (("fin", 3), ("fluke", 2)) for k in "lr" for i in range(1, m + 1)], ("length", 90.0)),
    "ptarmigan": (700, "idle fly", "hop takeoff", {}, {}, "two", ["neck", "head"], ("height", .3)),
    "snow_leopard": (4000, "idle walk trot run stalk growl", "look jump", {"walk": 1.05, "trot": 2.85, "run": 7.5, "stalk": .7}, {}, "quad", ["neck", "head", "jaw"] + n_("tail_%d", 3), ("withers", .64)),
    "stoat": (2000, "idle walk run sniff", "look stand jump", {"walk": .55, "run": 3.6}, {}, "quad", ["neck", "head", "jaw"] + n_("tail_%d", 3), ("withers", .17)),
    "snowy_owl": (3500, "perch fly soar dive", "look ruffle takeoff land", {}, {}, "two", ["neck", "head", "jaw"], ("height", .62)),
    "bear": (7000, "idle walk run growl lie", "look stand strike", {"walk": 1.4, "run": 6.5}, {"strike": .9}, "quad", ["seat", "neck", "head", "jaw"], ("withers", 1.5)),
}
PLAIN = ("musk_ox", "ptarmigan", "snow_leopard", "stoat", "snowy_owl")          # ordinary animals: nothing on them glows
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
        x = np.frombuffer(self.b, CT[a["componentType"]], a["count"] * k, v["byteOffset"]).reshape(a["count"], k).astype(float)
        if a.get("normalized"):
            x = x / {5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a["componentType"]]
        return x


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


def frames(g, clip):
    T, tr = g.tr[clip]
    n = max(len(t) for t, _ in tr.values()) - 1          # the clip's own key rate
    return T, n, [pose(g, tr, i * T / n) for i in range(n + 1)]


def soles(g, at, bones, h):
    sk = g.j["skins"][0]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    out = {}
    for b in bones:
        ji = sk["joints"].index(g.id[b])
        w = (at["WEIGHTS_0"] * (at["JOINTS_0"] == ji)).sum(1)
        p = at["POSITION"][w > .99]
        p = np.unique(np.round(p[p[:, 1] < p[:, 1].min() + .015 * h], 5), axis=0)
        out[b] = (g.id[b], (ib[ji] @ np.c_[p, np.ones(len(p))].T))
    return out


def slide(g, at, clip, bones, speed, h):
    """Mean and worst horizontal speed error of the sole point that carries the foot while it is on the ground."""
    T, n, fr = frames(g, clip)
    eps = .004 * max(1.0, h)
    want, v, low, per = np.array([0, -speed]), [], 9.0, {}
    for b, (i, p) in soles(g, at, bones, h).items():
        w = np.array([(f(i) @ p)[:3].T for f in fr])
        low = min(low, w[..., 1].min())
        for a in range(n):
            y = np.maximum(w[a, :, 1], w[a + 1, :, 1])
            k = int(np.argmin(y))
            if y[k] < eps:
                d = (w[a + 1, k] - w[a, k]) * n / T
                v.append([d[0], d[2]])
                per[b] = per.get(b, 0) + 1
    if len(per) < len(bones):
        return None, None, low, per
    v = np.array(v)
    e = np.linalg.norm(v - want, axis=1) / speed * 100
    return abs(np.linalg.norm(v.mean(0)) - speed) / speed * 100, e.max(), low, per


def closure(g, clip):
    r = p = 0.0
    for (n, path), (t, v) in g.tr[clip][1].items():
        if path == "rotation":
            r = max(r, np.degrees(2 * np.arccos(min(1.0, abs(v[0] @ v[-1]) / np.linalg.norm(v[0]) / np.linalg.norm(v[-1])))))
        else:
            p = max(p, np.linalg.norm(v[0] - v[-1]))
    return r, p


def bends(g, clip, legs):
    """Smallest bend at knee (and hock) over a clip, degrees."""
    fr = frames(g, clip)[2]
    pr = [("%s_%s_%s" % (e, a, k), "%s_%s_%s" % (e, b, k), "%s_%s_%s" % (e, c, k)) for e in ("front", "hind") for k in "lr" for a, b, c in (("upper", "lower", "cannon"),)] if legs == "quad" else [("upper_leg_" + k, "lower_leg_" + k, "foot_" + k) for k in "lr"]
    lo = 180.0
    for f in fr:
        for a, b, c in pr:
            x, y, z = (f(g.id[q])[:3, 3] for q in (a, b, c))
            u, v = y - x, z - y
            lo = min(lo, np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))
    return lo


def seat(g, clip, loop):
    """Range of the seat's pitch and its largest jump in speed per key, m/s."""
    T, n, fr = frames(g, clip)
    m = np.array([f(g.id["seat"]) for f in fr])
    p = m[:, :3, 3]
    pit = np.degrees(np.arcsin(np.clip(-m[:, 1, 2], -1, 1)))
    v = np.diff(p, axis=0) * n / T
    if loop:
        v = np.concatenate([v, v[:1]])
    return np.ptp(pit), np.linalg.norm(np.diff(v, axis=0), axis=1).max(), np.abs(pit).max(), np.ptp(p[:, 1])


man = json.load(open(os.path.join(ROOT, "game/assets/MANIFEST-creatures.json")))["files"]
only = [n for n in C if os.path.exists("%s/creatures/%s.glb" % (MODELS, n))]
if "--partial" not in sys.argv:
    for n in C:
        if n not in only:
            bad("%s: file missing" % n)
print("%-13s %5s/%-5s %5s %5s %6s %7s  %s" % ("creature", "tris", "max", "bones", "clips", "loop°", "size m", "foot slide % mean/worst, lowest sole mm | least bend"))
for n in only:
    bud, loops, shots, sp, fixed, legs, bones, (what, size) = C[n]
    loops, shots = loops.split(), shots.split()
    g = G("%s/creatures/%s.glb" % (MODELS, n))
    e = man.get(n, {})
    pr = g.j["meshes"][0]["primitives"]
    at = {k: g.acc(v) for k, v in pr[0]["attributes"].items()}
    idx = g.acc(pr[0]["indices"]).astype(int).reshape(-1, 3)
    if len(g.j["meshes"]) != 1 or len(pr) != 1 or len(g.j["materials"]) != 1:
        bad("%s: needs one mesh, one primitive, one material" % n)
    if not .5 * bud <= len(idx) <= bud:
        bad("%s: %d triangles outside %d-%d" % (n, len(idx), bud // 2, bud))
    if "COLOR_0" not in at or at["COLOR_0"][:, 3].min() > .6 and n not in PLAIN:
        bad("%s: no vertex colour, or nothing glows" % n)
    P = at["POSITION"]
    if not np.isfinite(P).all():
        bad("%s: broken vertices" % n)
    want = QUAD if legs == "quad" else (TWO if legs == "two" else [])
    for b in want + bones:
        if b not in g.id:
            bad("%s: bone %s missing" % (n, b))
    have = list(g.tr)
    if set(have) != set(loops + shots):
        bad("%s: clips %s differ from the contract" % (n, sorted(set(have) ^ set(loops + shots))))
    if n == "moth":
        if "skins" in g.j:
            bad("moth: must not have a skeleton")
    elif np.abs(at["WEIGHTS_0"].sum(1) - 1).max() > 1e-3:
        bad("%s: weights do not sum to one" % n)
    if what == "withers":
        ch = at["JOINTS_0"][:, 0] == g.j["skins"][0]["joints"].index(g.id["chest"])
        got = P[ch & (np.abs(P[:, 0]) < .15 * size)][:, 1].max()
    else:
        got = {"height": np.ptp(P[:, 1]), "span": np.ptp(P[:, 0]), "length": np.ptp(P[:, 2])}[what]
    if n in ("ribbon_fox",):       # ears, not the ribbons
        q = {i for i, j in enumerate(g.j["skins"][0]["joints"]) if "ribbon" in g.nodes[j]["name"]}
        got = P[~np.isin(at["JOINTS_0"][:, 0], list(q))][:, 1].max()
    if abs(got - size) / size > .15:
        bad("%s: %s is %.2f m, contract says %.2f" % (n, what, got, size))
    worst, o = 0, []
    for c in have:
        T = g.tr[c][0]
        if c in fixed and abs(T - fixed[c]) > .002:
            bad("%s/%s: %.3f s, contract says %.2f" % (n, c, T, fixed[c]))
        if e.get("clips", {}).get(c, {}).get("loop") != (c in loops):
            bad("%s/%s: loop flag in the manifest is wrong" % (n, c))
        if c in loops:
            r, p = closure(g, c)
            worst = max(worst, r)
            if r > .5 or p > .001 * max(1, size):
                bad("%s/%s: loop does not close (%.2f deg, %.4f m)" % (n, c, r, p))
    dt = min((float(np.diff(t).min()) for _, tr in g.tr.values() for t, _ in tr.values() if len(t) > 2), default=1)
    im = "%s/creatures/%s.glb.import" % (MODELS, n)
    if dt < 1 / 45 and os.path.exists(im) and "animation/fps=60" not in open(im).read():
        bad("%s: has clips keyed at 60 fps, but its .import resamples at 30 (set animation/fps=60)" % n)
    feet = [b for b in want if "foot" in b]
    if want:
        h = size
        for c, s in sp.items():
            if e.get("speeds", {}).get(c) != s:
                bad("%s: manifest speed of %s is %s, contract %.1f" % (n, c, e.get("speeds", {}).get(c), s))
            if c not in g.tr:
                continue
            m, w, low, per = slide(g, at, c, feet, s, h)
            if m is None:
                bad("%s/%s: a foot never touches the ground %s" % (n, c, per))
                continue
            o.append("%s@%.1f %.1f/%.1f %+.0f" % (c, s, m, w, low * 1000))
            if w > SLIDE:
                bad("%s/%s: planted foot off by %.1f%% (limit %.0f)" % (n, c, w, SLIDE))
            if low < -.006 * max(2, h):
                bad("%s/%s: foot %.0f mm under the ground" % (n, c, -low * 1000))
        b = {c: bends(g, c, legs) for c in have}
        k = min(b, key=b.get)
        o.append("bend %.0f° (%s)" % (b[k], k))
        if b[k] < LOCK:
            bad("%s/%s: a leg locks straight (%.1f deg)" % (n, k, b[k]))
        a = e.get("ankle")
        for b in feet[::2]:
            y = pose(g, {}, 0)(g.id[b])[1, 3] - P[:, 1].min() * (n != "owl")
            m = a.get(b) if isinstance(a, dict) else a
            if m is None or abs(m - y) > .03 * max(1, size) or m <= 0:
                bad("%s: manifest ankle %s, file says %.3f" % (n, a, y))
    if n == "serpent" and "breach" in g.tr:
        T, _, fr = frames(g, "breach")
        y = np.array([[f(g.id[q])[1, 3] for q in ["head"] + n_("spine_%02d", 16)] for f in fr])
        on = np.nonzero(y.max(1) > 0)[0] * T / (len(fr) - 1)
        root = [f(g.id["root"])[:3, 3] for f in fr]
        o.append("breach: over the ice %.2f-%.2f s, top %.1f m" % (on[0], on[-1], y.max()))
        if y[0].max() > -2.5 or y[-1].max() > -2.5 or y.max() < 10 or np.ptp(root, axis=0).max() > 1e-6:
            bad("serpent/breach: must start and end under the ice and leave the root in place (%.1f, %.1f, top %.1f)" % (y[0].max(), y[-1].max(), y.max()))
    if "head" in g.id and e.get("face_axis") != "+Z":
        bad("%s: face_axis missing" % n)
    if "seat" in bones and "seat" in g.id:
        for c in have:
            p, j, top, dy = seat(g, c, c in loops)
            if c in loops:
                o.append("seat %s %.0f° %.2f m" % (c, p, dy))
                if p > 14 or j > 1.6:
                    bad("%s/%s: rough seat (pitch range %.1f deg, jump %.2f m/s per key)" % (n, c, p, j))
            if top > 35:
                bad("%s/%s: seat tips %.0f deg" % (n, c, top))
    if e.get("sha256") != hashlib.sha256(open("%s/creatures/%s.glb" % (MODELS, n), "rb").read()).hexdigest():
        bad("%s: manifest hash does not match" % n)
    print("%-13s %5d/%-5d %5d %5d %6.2f %7.2f  %s" % (n, len(idx), bud, len(g.j["skins"][0]["joints"]) if "skins" in g.j else 0, len(have), worst, got, " | ".join(o)))
# the ordinary animals next door: ../characters/check.py measures their gaits and loops, this adds what the ancient wilds contract asks
WILD = {"reindeer": ("graze", 30), "reindeer_cow": ("graze", 30), "fox": ("sniff", 60), "hare": ("graze", 60)}
wman = json.load(open(os.path.join(ROOT, "game/assets/MANIFEST-characters.json")))["files"]
for n, (eat, fps) in WILD.items():
    path = "%s/wildlife/%s.glb" % (MODELS, n)
    if not os.path.exists(path):
        bad("%s: file missing" % n)
        continue
    g = G(path)
    for b in ["neck", "head"] + ["%s_%s_%s" % (e, q, k) for e in ("front", "hind") for q in ("upper", "lower", "cannon", "foot") for k in "lr"]:
        if b not in g.id:
            bad("%s: bone %s missing" % (n, b))
    if not set("idle look walk run jump".split() + [eat]) <= set(g.tr):
        bad("%s: clips %s" % (n, sorted(g.tr)))
    b = {c: bends(g, c, "quad") for c in g.tr}
    k = min(b, key=b.get)
    if b[k] < LOCK:
        bad("%s/%s: a leg locks straight (%.1f deg)" % (n, k, b[k]))
    a = wman.get(n, {}).get("ankle", {})
    for f in ("front_foot_l", "hind_foot_l"):
        if abs(a.get(f, 0) - pose(g, {}, 0)(g.id[f])[1, 3]) > .01:
            bad("%s: manifest ankle %s does not match the file" % (n, a))
    if os.path.exists(path + ".import") and "animation/fps=%d" % fps not in open(path + ".import").read():
        bad("%s: imported at the wrong key rate (want %d)" % (n, fps))
    print("%-13s bend %.0f° (%s)" % (n, b[k], k))
if set(man) - set(C):
    bad("manifest lists %s" % sorted(set(man) - set(C)))
if fails:
    print("\nFAILED %d" % len(fails))
    for f in fails:
        print("  " + f)
    sys.exit(1)
print("\nOK: %d of %d creatures present, all checks passed" % (len(only), len(C)))
