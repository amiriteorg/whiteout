"""Checks the exported GLBs against docs/contracts/art-characters.md, reading only the files, never the generator.
python3 check.py [--models DIR]   (re-runs itself in Blender's Python when numpy is missing)"""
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
MODELS = sys.argv[sys.argv.index("--models") + 1] if "--models" in sys.argv else os.path.join(ROOT, "game/assets/models")
SLIDE = 8.0            # percent, from the ticket
STEP = 3.0             # the same for people, from docs/contracts/art-adventure.md
PEOPLE = "scout tracker freya courier ranger mira ivar runa soren aksel sentinel warden orm edda tor".split()
BONES = ("root hips spine chest neck head shoulder_l shoulder_r upper_arm_l upper_arm_r lower_arm_l lower_arm_r hand_l hand_r upper_leg_l upper_leg_r lower_leg_l lower_leg_r foot_l foot_r "
         "hand_socket_r back_socket scarf_1 scarf_2 scarf_3 scarf_4 coat_l_1 coat_l_2 coat_r_1 coat_r_2 coat_b_1 coat_b_2").split()
LOOPS = "idle idle_look walk run sprint walk_back strafe_l strafe_r fall slide glide aim_idle talk talk_b sit downed revive dead".split()
SHOTS = "turn_l turn_r jump double_jump land land_hard roll dash flap fire reload interact hit victory windup strike throw".split()
FIXED = {"double_jump": .45, "dash": .35, "flap": .5, "reload": 1.1, "windup": .8, "strike": .35, "throw": .9}
PLAY = "scout tracker freya courier ranger edda tor".split()     # the playable can also ride, hang from the glider and cast
SHEETS = PLAY + ["orm", "mira"]                               # Orm and Mira are made from the owner's sheets like the heroes, there is one of each in a scene and they are seen up close: they may have as many triangles as those
PLOOPS, PSHOTS = "ride ride_fast hang cast_hold".split(), "cast veil mount".split()
PFIXED = {"cast": .6, "veil": .7, "mount": .6}
# the adventure's weapons: clips for the upper body, laid by the game over running legs
ULOOPS = "bow_aim crossbow_aim staff_aim staff_charge axe_ready shield_up lantern sword_ready sword_guard".split()
UFIXED = {"bow_draw": .65, "bow_loose": .35, "crossbow_fire": .4, "crossbow_reload": 1.8, "staff_bolt": .35, "staff_orb": .5, "staff_gather": 26 / 30, "axe_a": .45, "axe_b": .45, "axe_c": .7, "shield_hit": .3, "shield_parry": .35, "shield_bash": .65,
          "sword_a": .45, "sword_b": .45, "sword_c": .7, "sword_thrust": .55, "sword_parry": .35}
FLOOPS = "glide_l glide_r glide_dive glide_flare".split()
DIVE = {"plunge": 2.0, "plunge_land": .7}              # one falls into the next, so neither starts in the plain stance
FFIXED = {"slam": .7, "call": .9, "plant": .6, "mantle": .5, "stagger": .6, "open": 1.0}
NEWBONES = "hand_socket_l finger_l_1 finger_l_2 finger_r_1 finger_r_2".split()
ELOOPS, ESHOTS = "lean sit_fire".split(), {"point": 1.2, "lift_lamp": 1.4, "laugh": 1.5}          # orm's own
STAFF_DOWN = "idle idle_look talk talk_b interact sit downed revive lean point laugh sit_fire".split()       # his staff stands on one spot
# what streams behind a player (docs/04e): bones of their own after all the older ones, for the springs of the game
TAILS = ["skirt_%s_%d" % (k, i) for k in "fl fr l r bl br".split() for i in (1, 2)] + ["scarf_b_%d" % i for i in (1, 2, 3, 4)] + ["skirt_lamp"]
LOCKS = ["hair_%s_%d" % (k, i) for k in "bc" for i in (1, 2, 3)]
EXTRA = {"scout": TAILS + LOCKS, "tracker": TAILS + LOCKS, "freya": TAILS + LOCKS, "ranger": TAILS + LOCKS, "courier": TAILS, "edda": TAILS, "tor": TAILS}
TWIST = ["upper_arm_twist_l", "lower_arm_twist_l", "upper_arm_twist_r", "lower_arm_twist_r"]      # the very last: they keep sleeves from wringing
TWISTED = {"scout", "tracker", "freya", "courier", "ranger", "edda", "tor"}                                    # who has them; the others follow
FREE = "idle walk run sprint".split()                              # with empty hands: <clip>_free
FREED = {"scout", "tracker", "freya", "courier", "ranger"}                                               # who has them; the other playable people follow
# the guns that are worked by hand (chars/works.py): their own bones and clips, and from when to when which part of a hand is on which bone of them
GUNS = {"launcher": (["sleeve", "charge", "spent"], {"reload": 1.1, "fire": .12}), "longbow_rifle": (["bolt", "handle", "rounds", "round", "case"], {"cycle": .8, "reload": 5 / 3})}
WFIXED = {"rifle_cycle": .8, "rifle_reload": 5 / 3, "launcher_reload": 1.1}
TOUCH = 25.0                                            # mm
KNOB, CHARGE = (-.056, -.030, .002), (.043, 0, 0)       # the ball on the bolt's handle, the outer end of a charge
FIST, TIPS, CROOK, PALM = (.016, 0, .012), (.020, .004, .030), (-.018, 0, .018), (-.006, 0, .004)      # of a hand, in the axes of its socket
WORKS = [("rifle_cycle", "longbow_rifle", "cycle", "r", FIST, "handle", KNOB, .24, .68), ("rifle_reload", "longbow_rifle", "reload", "r", FIST, "handle", KNOB, .18, .40),
         ("rifle_reload", "longbow_rifle", "reload", "r", TIPS, "rounds", (-.010, .012, -.004), .66, 1.20), ("rifle_reload", "longbow_rifle", "reload", "r", FIST, "handle", KNOB, 1.30, 1.52),
         ("launcher_reload", "launcher", "reload", "l", CROOK, "spent", CHARGE, .17, .34), ("launcher_reload", "launcher", "reload", "l", CROOK, "charge", CHARGE, .52, .82), ("launcher_reload", "launcher", "reload", "l", PALM, "charge", CHARGE, .92, .95)]
PENDING = "sentinel warden".split()                    # rebuilt by the enemy artist: until then they lack the new bones
AXE_HEAD, SHIELD_MID = (.012, .375, .065), (.098, 0, -.150)
BLADE = (.012, .37, -.012)                              # two thirds up the short sword, at the size the game gives it
# ticks from the press to the blow: BLOWS.land in weapon.gd times the pace of the weapon
LANDS = {"shield_bash": 6, "sword_a": 7, "sword_b": 7, "sword_c": 13, "sword_thrust": 6}
SHUT = "Ice Lock Runes Hum".split()                     # how a chest is shut: the game shows one of them
ARMS = {  # triangles, nodes, bones, clips, and the size the contract gives: axis, metres
    "short_bow": (1200, [], ["limb_u", "limb_l", "string"], {"draw": .65}, None), "arrow": (1200, ["Tip"], [], {}, (2, .75)), "crossbow": (1200, ["Muzzle"], ["arm_l", "arm_r", "string"], {"reload": 1.8}, None),
    "bolt": (1200, ["Tip"], [], {}, (2, .40)), "frost_staff": (1200, ["Muzzle"], [], {}, (1, 1.70)), "axe": (1200, ["Edge"], [], {}, None), "shield": (1200, [], [], {}, (1, .75)), "bell_mace": (1200, ["Bell"], [], {}, None),
    "short_sword": (1200, ["Edge", "Guard"], [], {}, None),
    "lamp_staff": (1200, ["Flame"], ["stone"], {}, None),
    "lantern": (1200, ["Flame"], ["swing"], {"swing": 2.4}, None), "chest": (1700, ["Lid"] + SHUT, [], {}, None)}
PAINTED = ["scout", "tracker", "freya", "courier", "ranger", "orm", "ivar", "edda", "mira", "runa", "tor", "soren"]                       # who wears a picture of their own (chars/adopt.py)
BRUSHED = [n for n in PEOPLE if n not in PENDING + PAINTED] + list(ARMS)          # the painterly brush is laid on with their own coordinates
SEAT, BAR = (0, .80, 0), (.27, .60, .34)               # hips bone while riding; left fist from back_socket, chest axes, right is mirrored
SPEED = {"walk": (2.8, 0), "run": (4.7, 0), "sprint": (6.5, 0), "walk_back": (2.6, 180), "strafe_l": (2.6, 90), "strafe_r": (2.6, -90)}
WINGS = dict(sets="wings wings_crystal wings_owl wings_raven wings_moth wings_aurora".split(), bones=["wing_%s_%d" % (s, i) for s in "lr" for i in (1, 2, 3)], clips=["fold", "unfold", "glide", "flap"], loops=["glide"], fixed={"fold": .3, "unfold": .3, "flap": .5})
GROUND = "idle look walk run jump".split()
WILD = {a: GROUND + (["howl", "growl", "bite"] if a == "wolf" else []) for a in ("reindeer", "reindeer_cow", "fox", "hare", "wolf")}
WILD.update({a: "idle hop takeoff fly soar".split() for a in ("raven", "eagle")})
WLOOPS = "idle graze sniff walk run growl fly soar".split()
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
fails, rows, waits = [], [], []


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
    for c in ["hang", "glide"] + FLOOPS:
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


def world(g, tr, t, node, p=(0, 0, 0)):
    return (pose(g, tr, t)(g.id[node]) @ np.array([*p, 1.0]))[:3]


def lower(g, tr, t):
    """Hips and legs: where the joints are and how they are turned."""
    f = pose(g, tr, t)
    return np.concatenate([np.concatenate([f(g.id[b])[:3, 3] * 100, np.degrees(f(g.id[b])[:3, :3].ravel())]) for b in ("hips", "upper_leg_l", "lower_leg_l", "foot_l", "upper_leg_r", "lower_leg_r", "foot_r")])


def body(g, f, but=("arm_", "hand_", "finger_")):
    """Every triangle of the figure as it stands in pose f, those of the arms left out."""
    pr, at, ix = g.mesh()
    sk = g.j["skins"][0]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    J, w = at["JOINTS_0"].astype(int), at["WEIGHTS_0"]
    v = np.einsum("nk,nkij,nj->ni", w, np.array([f(j) @ b for j, b in zip(sk["joints"], ib)])[J], np.c_[at["POSITION"], np.ones(len(J))])[:, :3]
    arm = np.array([any(b in g.nodes[j]["name"] for b in but) for j in sk["joints"]])[J[np.arange(len(J)), w.argmax(1)]]
    return v[ix[~arm[ix].any(1)]]


def clear(tri, a, b, n=60, far=.05):
    """How far the straight line from a to b stays from the triangles, at most far; 0 if it goes through one."""
    P = a + (b - a) * np.linspace(0, 1, n)[:, None]
    T = tri[((tri.max(1) > P.min(0) - far) & (tri.min(1) < P.max(0) + far)).all(1)]
    if not len(T):
        return far
    A, u, v = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    # through one of them?
    d = b - a
    h, q = np.cross(d, v), np.cross(a - A, u)
    det = (u * h).sum(1)
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    x, y, z = ((a - A) * h).sum(1) / det, q @ d / det, (v * q).sum(1) / det
    if ((x >= 0) & (y >= 0) & (x + y <= 1) & (z >= 0) & (z <= 1)).any():
        return 0.0
    # else the nearest: over the middle of a triangle, or to one of its sides
    m = np.cross(u, v)
    mm = np.maximum((m * m).sum(1), 1e-18)
    p = P[:, None] - A
    s, t = (np.cross(p, v) * m).sum(-1) / mm, (np.cross(u, p) * m).sum(-1) / mm
    D = np.where((s >= 0) & (t >= 0) & (s + t <= 1), np.abs((p * m).sum(-1)) / np.sqrt(mm), far)
    for i in range(3):
        e = T[:, (i + 1) % 3] - T[:, i]
        p = P[:, None] - T[:, i]
        k = np.clip((p * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-18), 0, 1)
        D = np.minimum(D, np.linalg.norm(p - e * k[..., None], axis=-1))
    return float(D.min())


def armed(name, g, W):
    """The weapon clips against the weapons themselves: stance, grip, aim and the moment of the blow. Returns the worst grip in mm."""
    base = lower(g, g.clip("bow_aim")[1], 0)           # the plain stance, the same in every one of them and in the older clips
    d = np.abs(base - lower(g, g.clip("cast")[1], 0)).max()
    if d > 3:
        bad("%s/bow_aim: stands otherwise than cast (%.1f)" % (name, d))
    for c in ULOOPS + list(UFIXED):
        T, tr = g.clip(c)
        for t in (0, T):
            d = np.abs(lower(g, tr, t) - base).max()
            if d > .5:
                bad("%s/%s: not in the plain stance from the hips down at %.2f s (%.1f cm or degrees)" % (name, c, t, d))
    worst = 0.0
    hold = lambda f, k, p: f(g.id["hand_socket_" + k]) @ np.array([*p, 1.0])

    def grip(c, ts, holder, weapon, wclip, wt, node, off, touch, lim, other):
        """How far one hand is from its place on the weapon in the other hand."""
        nonlocal worst
        T, tr = g.clip(c)
        wg = W[weapon]
        wtr = wg.clip(wclip)[1] if wclip else {}
        for t in ts:
            f = pose(g, tr, t)
            q = pose(wg, wtr, wt(t))(wg.id[node]) @ np.array([*off, 1.0]) if node else np.array([*off, 1.0])
            d = np.linalg.norm((f(g.id["hand_socket_" + holder]) @ q)[:3] - hold(f, other, touch)[:3]) * 1000
            worst = max(worst, d)
            if d > lim:
                bad("%s/%s: hand is %.0f mm off the %s at %.2f s" % (name, c, d, weapon, t))
    string = (.014, 0, .026)
    grip("bow_draw", np.arange(20) / 30, "l", "short_bow", "draw", lambda t: t, "string", (0, 0, 0), string, 12, "r")
    grip("bow_aim", np.linspace(0, 2.4, 9), "l", "short_bow", "draw", lambda t: .65, "string", (0, 0, 0), string, 12, "r")
    # the string at full draw, from both limbs to the fingers: past the face, the hair, the scarf and the chest, not through them. The arrow too
    b_, wt = W["short_bow"], W["short_bow"].clip("draw")[1]
    for c, t in [("bow_draw", .60), ("bow_draw", .65), ("bow_loose", 0)] + [("bow_aim", t) for t in np.linspace(0, 2.4, 9)]:
        f = pose(g, g.clip(c)[1], t)
        w = pose(b_, wt, t if c == "bow_draw" else .65)
        H, tri = f(g.id["hand_socket_l"]), body(g, f)
        nock = (H @ w(b_.id["string"]))[:3, 3]
        ends = [(H @ w(b_.id[l]) @ np.array([*(np.array([0, s * .535, -.150]) - b_.nodes[b_.id[l]]["translation"]), 1.0]))[:3] for s, l in ((1, "limb_u"), (-1, "limb_l"))]
        d = min(clear(tri, nock, e) for e in ends + [nock + H[:3, 2] * .75]) * 1000
        if d < 5:
            bad("%s/%s: the string passes %.0f mm from face or chest at %.2f s (want 5)" % (name, c, d, t))
    grip("crossbow_aim", np.linspace(0, 2.4, 9), "r", "crossbow", None, None, None, (0, .012, .235), (-.012, 0, -.012), 12, "l")
    grip("crossbow_reload", np.arange(16, 27) / 30, "r", "crossbow", "reload", lambda t: t, "string", (0, .004, 0), (-.014, 0, .024), 18, "l")
    grip("staff_charge", np.linspace(0, 1.2, 9), "r", "frost_staff", None, None, None, (.012, -.34, -.012), (-.012, 0, -.012), 30, "l")
    # gathering a charge: from the ready pose into the first frame of the raised one, the crystal higher at every step, and the lower hand never off the haft once it has it
    tr = g.clip("staff_gather")[1]
    for c, t in (("staff_aim", 0), ("staff_charge", 26 / 30)):
        a, b = pose(g, g.clip(c)[1], 0), pose(g, tr, t)
        d = max(np.linalg.norm((a(g.id[k]) - b(g.id[k]))[:3, 3]) for k in ("head", "chest", "hand_l", "hand_r", "hand_socket_r")) * 1000
        if d > 5:
            bad("%s/staff_gather: %.0f mm from the first frame of %s at %.2f s" % (name, d, c, t))
    q = np.array([(np.linalg.inv(f(g.id["hand_socket_r"])) @ hold(f, "l", (-.012, 0, -.012)), (f(g.id["hand_socket_r"]) @ np.array([.012, .755, .044, 1.0]))) for f in (pose(g, tr, i / 60) for i in range(53))])
    off = np.linalg.norm(q[18:, 0, [0, 2]] - [.012, -.012], axis=1).max() * 1000
    if off > 30 or q[18:, 0, 1].max() > -.08 or q[18:, 0, 1].min() < -.38:
        bad("%s/staff_gather: the lower hand is %.0f mm off the haft" % (name, off))
    if np.diff(q[::4, 1, 1]).min() < 0:
        bad("%s/staff_gather: the crystal sinks on its way up" % name)
    # what points where
    for c, k, ax, lim in (("bow_aim", "l", 2, 6), ("crossbow_aim", "r", 2, 4), ("shield_up", "l", 0, 15)):
        a = np.degrees(np.arccos(np.clip(pose(g, g.clip(c)[1], 0)(g.id["hand_socket_" + k])[2, ax], -1, 1)))
        if a > lim:
            bad("%s/%s: looks %.0f degrees away from straight ahead" % (name, c, a))
    f = pose(g, g.clip("lantern")[1], 0)                 # out to the left and ahead, the back of the hand up, so that the lamp hangs plumb
    q = f(g.id["hand_socket_l"])
    tilt = np.degrees(np.arccos(np.clip(q[1, 0], -1, 1)))
    if tilt > 10 or q[0, 3] < .32 or q[2, 3] < .20:
        bad("%s/lantern: hangs %.0f degrees askew, %.2f m to the left, %.2f m ahead" % (name, tilt, q[0, 3], q[2, 3]))
    # blows land when the manifest says: the head is out in front and within a frame of its best speed
    for c, k, p, ev in (("axe_a", "r", AXE_HEAD, "strike"), ("axe_b", "r", AXE_HEAD, "strike"), ("axe_c", "r", AXE_HEAD, "strike"), ("staff_bolt", "r", (.012, .755, .044), "release"), ("staff_orb", "r", (.012, .755, .044), "release"), ("shield_parry", "l", SHIELD_MID, "strike"),
                        ("shield_bash", "l", SHIELD_MID, "strike"), ("sword_a", "r", BLADE, "strike"), ("sword_b", "r", BLADE, "strike"), ("sword_c", "r", BLADE, "strike"), ("sword_thrust", "r", BLADE, "strike")):
        T, tr = g.clip(c)
        t0 = man["files"].get(name, {}).get("clips", {}).get(c, {}).get("events", {}).get(ev)
        if t0 is None:
            bad("%s/%s: manifest has no %s time" % (name, c, ev))
            continue
        q = np.array([world(g, tr, i / 60, "hand_socket_" + k, p) for i in range(int(round(T * 60)) + 1)])
        v = np.linalg.norm(np.diff(q, axis=0), axis=1) * 60
        i = int(round(t0 * 60))
        near = v[max(i - 3, 0):i + 3].max()
        if near < .8 * v.max():
            bad("%s/%s: %s at %.3f s, but the fastest moment is %.3f s" % (name, c, ev, t0, (v.argmax() + .5) / 60))
        if q[i, 2] < (.45 if c != "shield_parry" else .3) * g.nodes[g.id["hips"]]["translation"][1]:
            bad("%s/%s: %.2f m in front at the %s" % (name, c, q[i, 2], ev))
        if c in LANDS:
            if abs(t0 * 60 - LANDS[c]) > .1:
                bad("%s/%s: strikes after %.1f ticks, the game counts %d" % (name, c, t0 * 60, LANDS[c]))
            aside = abs(np.degrees(np.arctan2(q[i, 0], q[i, 2])))
            if aside > 25:
                bad("%s/%s: %.0f degrees beside straight ahead at the strike" % (name, c, aside))
    return worst


def bare(g, b):
    """A bone where the skeleton has it when no clip moves it, from its parent."""
    n = g.nodes[g.id[b]]
    x = np.eye(4)
    x[:3, :3], x[:3, 3] = qmat(np.array(n.get("rotation", [0, 0, 0, 1]), float)), n.get("translation", [0, 0, 0])
    return x


def worked(name, g, W):
    """Hands that work a gun, 60 times a second: on the part for as long as it is said to be held, the other one never off the fore stock, and the gun in
    the fist again at the end. The gun hangs on hand_socket_r, which stays with it when the hand goes, so the hand is measured from its bone."""
    palm = {k: bare(g, "hand_socket_" + k) for k in "lr"}
    hand = lambda f, k, p: (f(g.id["hand_" + k]) @ palm[k] @ np.array([*p, 1.0]))[:3]
    worst = slip = 0.0
    for c, gun, wc, k, touch, bone, at, t0, t1 in WORKS:
        tr, wt = g.clip(c)[1], W[gun].clip(wc)[1]
        for t in np.arange(np.ceil(t0 * 60 - 1e-6), t1 * 60 + 1e-6) / 60:
            f = pose(g, tr, t)
            d = np.linalg.norm((f(g.id["hand_socket_r"]) @ posed(W[gun], wt, t)(W[gun].id[bone]) @ np.array([*at, 1.0]))[:3] - hand(f, k, touch)) * 1000
            worst = max(worst, d)
            if d > TOUCH:
                bad("%s/%s: hand is %.0f mm off the %s at %.3f s" % (name, c, d, bone, t))
    f = pose(g, g.clip("aim_idle")[1], 0)
    aim = np.array([f(g.id[b])[:3, 3] for b in ("hand_socket_r", "hand_r", "hand_l", "head", "hips", "foot_l", "foot_r")])
    for c, T in WFIXED.items():
        tr = g.clip(c)[1]
        for t in (0, T):
            f = pose(g, tr, t)
            d = np.linalg.norm(np.array([f(g.id[b])[:3, 3] for b in ("hand_socket_r", "hand_r", "hand_l", "head", "hips", "foot_l", "foot_r")]) - aim, axis=1).max() * 1000
            if d > 5:
                bad("%s/%s: %.0f mm from the aim at %.2f s" % (name, c, d, t))
        q = []
        for t in np.arange(int(T * 60) + 1) / 60:
            f = pose(g, tr, t)
            q.append((np.linalg.inv(f(g.id["hand_socket_r"])) @ np.array([*hand(f, "l", (-.012, 0, -.012)), 1.0]))[:3])
        if c.startswith("rifle"):
            q = np.array(q)
            slip = max(slip, np.linalg.norm(q - q[0], axis=1).max() * 1000)
            if slip > TOUCH or not .165 < q[:, 2].min() < q[:, 2].max() < .40:
                bad("%s/%s: the left hand slips %.0f mm on the fore stock, %.2f to %.2f m ahead of the grip" % (name, c, slip, q[:, 2].min(), q[:, 2].max()))
    return worst, slip


def moved(g, shape):
    """How far a shape of the face moves each vertex. It is stored sparsely: only those that move."""
    m = g.j["meshes"][0]
    a = g.j["accessors"][m["primitives"][0]["targets"][m["extras"]["targetNames"].index(shape)]["POSITION"]]
    s, w = a["sparse"], np.zeros(a["count"])
    rd = lambda q, t, k: np.frombuffer(g.b, t, s["count"] * k, g.j["bufferViews"][q["bufferView"]].get("byteOffset", 0) + q.get("byteOffset", 0))
    w[rd(s["indices"], CT[s["indices"]["componentType"]], 1).astype(int)] = np.linalg.norm(rd(s["values"], "<f4", 3).reshape(-1, 3), axis=1)
    return w


def feats(name, g):
    """The clips of the whole body: where they start and end, and the ledge, the chest and the ground they are made for."""
    base = lower(g, g.clip("bow_aim")[1], 0)
    say = []
    for c in FFIXED:
        T, tr = g.clip(c)
        for t in ((T,) if c == "mantle" else (0, T)):
            d = np.abs(lower(g, tr, t) - base).max()
            if d > .5:
                bad("%s/%s: not in the plain stance from the hips down at %.2f s (%.1f cm or degrees)" % (name, c, t, d))
    clip = man["files"].get(name, {}).get("clips", {})
    st = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
    pr, at, _ = g.mesh()
    S = soles(g, at, ["foot_l", "foot_r"])
    foot = lambda f: np.concatenate([(f(i) @ p)[:3].T for i, p in S.values()])
    # over the ledge: the palms rest on it until they let go, and no foot sinks into it
    r = clip["mantle"]["root"]
    T, tr = g.clip("mantle")
    root = lambda t: np.array([0, r["up"][0] * st(*r["up"][1:], t), r["forward"][0] * st(*r["forward"][1:], t)])
    P = np.array([[world(g, tr, i / 30, "hand_socket_" + k) + root(i / 30) for k in "lr"] for i in range(8)])
    drift = np.ptp(P[3:], axis=0).max() * 1000
    high = (P[3:, :, 1] - r["up"][0]) * 1000
    if drift > 25 or high.min() < 0 or high.max() > 90 or P[3:, :, 2].min() < r["ledge_ahead"]:
        bad("%s/mantle: hands wander %.0f mm, %.0f to %.0f mm over the ledge" % (name, drift, high.min(), high.max()))
    deep = 0.0
    for i in range(31):
        q = foot(pose(g, tr, i / 60)) + root(i / 60)
        q = q[q[:, 2] > r["ledge_ahead"] + .02]
        deep = max([deep] + list(np.minimum(r["up"][0] - q[:, 1], q[:, 2] - r["ledge_ahead"])))
    if deep > .03:
        bad("%s/mantle: a foot goes %.0f mm into the ledge" % (name, deep * 1000))
    # the slam: both feet off the ground, then the head meets it at the strike, near its best speed
    T, tr = g.clip("slam")
    t0 = clip["slam"]["events"]["strike"]
    q = np.array([world(g, tr, i / 60, "hand_socket_r", AXE_HEAD) for i in range(43)])
    v = np.linalg.norm(np.diff(q, axis=0), axis=1) * 60
    air = min(foot(pose(g, tr, t))[:, 1].min() for t in (.2333, .2667, .3))
    i = int(round(t0 * 60))
    if abs(t0 - .4) > .001 or v[i - 4:i + 1].max() < .8 * v.max():
        bad("%s/slam: strike at %.3f s, the fastest moment is %.3f s" % (name, t0, (v.argmax() + .5) / 60))
    if air < .06 or not -.05 < q[i, 1] < .14:
        bad("%s/slam: %.2f m off the ground, axe head at %.2f m at the strike" % (name, air, q[i, 1]))
    # the dive: both fists over the head and on the grip, the feet drawn up for as long as it lasts; the landing goes on from that very pose and is on the ground at the strike
    T, tr = g.clip("plunge")
    U, tl = g.clip("plunge_land")
    for t in np.linspace(.2, T, 13):
        f = pose(g, tr, t)
        r_, l_ = f(g.id["hand_socket_r"]), f(g.id["hand_socket_l"])
        far = np.linalg.norm((r_ @ np.array([.012, -.086, -.012, 1.0]) - l_ @ np.array([-.012, 0, -.012, 1.0]))[:3]) * 1000
        if r_[1, 3] < f(g.id["head"])[1, 3] or far > 25 or foot(f)[:, 1].min() < .12:
            bad("%s/plunge: at %.2f s the fist is at %.2f m, the other one %.0f mm from its grip, the feet at %.2f m" % (name, t, r_[1, 3], far, foot(f)[:, 1].min()))
    f, h = pose(g, tr, T), pose(g, tl, 0)
    jump = max(np.linalg.norm((f(j) - h(j))[:3, 3]) for j in (g.id[b] for b in ("hips", "head", "hand_r", "hand_l", "foot_l", "foot_r"))) * 1000
    if jump > 5:
        bad("%s/plunge_land: starts %.0f mm from where plunge ends" % (name, jump))
    s0 = clip["plunge_land"]["events"]["strike"]
    f = pose(g, tl, s0)
    tip = (f(g.id["hand_socket_r"]) @ np.array([.012, .484, -.012, 1.0]))[:3]
    if not -.15 < tip[1] < .15 or tip[2] < .5 or not -.03 < foot(f)[:, 1].min() < .05:
        bad("%s/plunge_land: at the strike the point is at %.2f m, %.2f m ahead, the feet at %.2f m" % (name, tip[1], tip[2], foot(f)[:, 1].min()))
    d = np.abs(lower(g, tl, U) - base).max()
    if d > .5:
        bad("%s/plunge_land: not in the plain stance at the end (%.1f)" % (name, d))
    # the lid: from the moment it is gripped until it is let go the hands go with it
    T, tr = g.clip("open")
    l, e = clip["open"]["lid"], clip["open"]["events"]
    off = 0.0
    hinge = l["chest_ahead"] + (.56 - .28)
    for t in np.arange(8, int(e["let_go"] * 30) + 1) / 30:
        a = np.radians(l["degrees"] * sum(p[0] * st(p[1], p[2], t) for p in (l["gives"], l["flies"])))
        rim = np.array([.36 + .56 * np.sin(a), hinge - .56 * np.cos(a)])
        off = max([off] + [np.linalg.norm(world(g, tr, t, "hand_socket_" + k)[1:] - rim) for k in "lr"])
    if off > .06:
        bad("%s/open: hands %.0f mm from the rim of the lid" % (name, off * 1000))
    low = min(world(g, g.clip("plant")[1], clip["plant"]["events"]["place"], "hand_socket_" + k)[1] for k in "lr")
    if low > .2:
        bad("%s/plant: hands stay %.2f m above the ground" % (name, low))
    palm = lambda f, k: f(g.id["hand_socket_" + k]) @ np.array([.022 if k == "r" else -.022, 0, .01, 1.0])      # its skin, and which way it looks
    down = lambda f, k: f(g.id["hand_socket_" + k])[1, 0] * (-1 if k == "r" else 1)
    F = [pose(g, g.clip("plant")[1], t) for t in np.arange(.30, .401, 1 / 60)]
    q = np.array([[palm(f, k)[1] for k in "lr"] for f in F])
    flat = min(down(f, k) for f in F for k in "lr")
    if q.min() < -.012 or q.max() > .020 or flat < .95:
        bad("%s/plant: the palms are %.0f to %.0f mm above the snow and %.0f degrees askew while they lie on it" % (name, q.min() * 1000, q.max() * 1000, np.degrees(np.arccos(np.clip(flat, -1, 1)))))
    # the friend on the ground: one hand on the near shoulder (short arms: as low as the upper arm), the other under the chest, all the way round
    held, pt = 0.0, clip["revive"]["patient"]
    for t in np.linspace(0, 1.2, 25):
        f = pose(g, g.clip("revive")[1], t)
        a, b = palm(f, "r")[:3] - pt["shoulder"], palm(f, "l")[:3] - pt["chest"]
        a[1] = max(a[1], 0) if a[1] > 0 else min(a[1] + .10, 0)
        held = max(held, np.linalg.norm(a) * 1000, np.linalg.norm(b) * 1000)
    if held > TOUCH:
        bad("%s/revive: a hand is %.0f mm from the friend it holds" % (name, held))
    # the call: the hollow of the hand beside the mouth and a little ahead of it, never on the face. The mouth is what the face shape "talk" moves
    if name in PAINTED:
        w = moved(g, "talk")
        sk = g.j["skins"][0]
        ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)[sk["joints"].index(g.id["head"])]
        f = pose(g, g.clip("call")[1], clip["call"]["events"]["voice"])
        m = (np.linalg.inv(f(g.id["head"]) @ ib) @ palm(f, "l"))[:3] - (at["POSITION"] * w[:, None]).sum(0) / w.sum()
        if not .03 < m[0] < .09 or not 0 < m[2] < .07 or np.linalg.norm(m) > .10:
            bad("%s/call: the hand is %.0f mm beside the mouth, %.0f mm ahead and %.0f mm from it" % (name, m[0] * 1000, m[2] * 1000, np.linalg.norm(m) * 1000))
    # banked to the side the name says
    for c, s in (("glide_l", 1), ("glide_r", -1)):
        b = -s * np.degrees(np.arcsin(pose(g, g.clip(c)[1], 0)(g.id["chest"])[1, 0]))
        if not 15 < b < 35:
            bad("%s/%s: banks %.0f degrees" % (name, c, b))
    return "leap %.2f m, ledge: hands %.0f mm, feet %.0f mm, lid %.0f mm, friend %.0f mm" % (air, drift, deep * 1000, off * 1000, held)


def free(name, g):
    """<clip>_free against <clip>: the same length, the same hips and legs, and both hands swing against the hips, equally far."""
    legs = ["hips"] + ["%s_%s" % (b, s) for b in ("upper_leg", "lower_leg", "foot") for s in "lr"]
    out = []
    for c in FREE:
        (T, a), (U, b) = g.clip(c), g.clip(c + "_free")
        if abs(T - U) > 1e-4:
            bad("%s/%s_free: %.3f s, its pair %.3f" % (name, c, U, T))
        off = far = 0.0
        H = []
        for t in np.linspace(0, T, 25):
            f, h = pose(g, a, t), pose(g, b, t)
            for j in legs:
                off = max(off, np.abs(f(g.id[j]) - h(g.id[j])).max())
            r = np.linalg.inv(h(g.id["root"])) @ np.eye(4)
            H.append([((r @ h(g.id["hand_" + s]))[:3, 3] - (r @ h(g.id["hips"]))[:3, 3]) for s in "lr"])
        if off > 2e-3:
            bad("%s/%s_free: hips and legs differ from %s by %.4f" % (name, c, c, off))
        H = np.array(H)
        l, r = [np.linalg.norm(np.ptp(H[:, i], axis=0)) for i in (0, 1)]
        if c != "idle":
            if min(l, r) < .30 or abs(l - r) > .10 * max(l, r):
                bad("%s/%s_free: the hands travel %.2f and %.2f m (want 0.30 or more, equal)" % (name, c, l, r))
            out.append("%.0f/%.0f" % (l * 100, r * 100))
    return "free hands %s cm" % " ".join(out)


def trails(name, g):
    """The swinging bones: the agreed ones and no other, last in the skin, posed in every clip, blown back at a run and never under the ground."""
    J = [g.nodes[i]["name"] for i in g.j["skins"][0]["joints"]]
    if name in TWISTED:
        if J[-4:] != TWIST:
            bad("%s: the skin ends with %s, expected %s" % (name, " ".join(J[-4:]), " ".join(TWIST)))
        for a in g.j["animations"]:
            tr = g.clip(a["name"])[1]
            lack = [b for b in TWIST if (g.id[b], "rotation") not in tr]
            if lack:
                bad("%s/%s: %s not posed" % (name, a["name"], " ".join(lack)))
        J = J[:-4]
    old = set(BONES + NEWBONES) | {b for b in J if re.fullmatch(r"hair_[1-4]|crown_1|root", b)}
    more = [b for b in J if b not in old]
    if sorted(more) != sorted(EXTRA.get(name, [])) or len(more) > 24:
        bad("%s: extra bones %s, expected %s" % (name, " ".join(sorted(more)), " ".join(sorted(EXTRA.get(name, [])))))
    if not more:
        return None
    if J[-len(more):] != more:
        bad("%s: extra bones stand between the older ones" % name)
    low = 9.0
    for a in g.j["animations"]:
        T, tr = g.clip(a["name"])
        lack = [b for b in more if (g.id[b], "rotation") not in tr]
        if lack:
            bad("%s/%s: %s not posed" % (name, a["name"], " ".join(lack)))
        for i in range(0, int(T * 30) + 1, 3):
            f = pose(g, tr, i / 30)
            low = min([low] + [f(g.id[b])[1, 3] for b in more if g.nodes[g.par[g.id[b]]]["name"] in more])          # the first joint of a chain sits on the body
    if low < 0:
        bad("%s: a swinging bone goes %.0f mm under the ground" % (name, -low * 1000))
    # blown back: the last joints of the scarf lie further behind the neck at a run than when standing
    z = {c: np.mean([(lambda f: f(g.id["neck"])[2, 3] - f(g.id[b])[2, 3])(pose(g, g.clip(c)[1], i / 10)) for i in range(5) for b in ("scarf_4", "scarf_b_4")]) for c in ("idle", "run")}
    if z["run"] < z["idle"] + .15:
        bad("%s: the scarf does not stream at a run (%.2f m behind, %.2f standing)" % (name, z["run"], z["idle"]))
    return "%d swinging bones, scarf %.2f m behind at a run, lowest %.0f mm" % (len(more), z["run"], low * 1000)


def elder(name, g, staff):
    """The Wayfarer's staff: it is in his fist in every clip, stands still where he stands, goes with the ground where he walks and never sinks into it."""
    P = staff.mesh()[1]["POSITION"]
    tip = P[P[:, 1] < P[:, 1].min() + .004].mean(0)
    worst, low = 0.0, 9.0
    for a in g.j["animations"]:
        c = a["name"]
        T, tr = g.clip(c)
        n = int(round(T * 30))
        q = np.array([world(g, tr, i / 30, "hand_socket_r", tip) for i in range(n + 1)])
        low = min(low, q[:, 1].min())
        if q[:, 1].min() < -.03:
            bad("%s/%s: the staff goes %.0f mm into the ground" % (name, c, -q[:, 1].min() * 1000))
        if c in STAFF_DOWN:
            d = max(np.ptp(q, axis=0).max(), abs(q[:, 1]).max()) * 1000
            worst = max(worst, d)
            if d > 20:
                bad("%s/%s: the staff should stand, but wanders %.0f mm" % (name, c, d))
        if c == "walk":
            on = [i for i in range(n) if max(q[i, 1], q[i + 1, 1]) < .012]
            v = np.array([(q[i + 1] - q[i])[[0, 2]] * 30 for i in on])
            e = np.linalg.norm(v - [0, -SPEED[c][0]], axis=1).max() / SPEED[c][0] * 100 if len(v) else 999
            if len(on) < .3 * n or e > SLIDE:
                bad("%s/walk: the staff is down %d of %d frames and off by %.0f%%" % (name, len(on), n, e))
    return "staff stands within %.0f mm, walks within %.1f%%, lowest %+.0f mm" % (worst, e, low * 1000)


def winged(n, g, at):
    """Open, a set spans 3.6 to 5 m; shut, it hangs behind the back, no wider than 1.3 m, off the snow and not over the head. Every clip begins where the
    one before it ends, and the grips lie where the fists are."""
    sk = g.j["skins"][0]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    P = np.c_[at["POSITION"], np.ones(len(at["POSITION"]))]
    J, Wt = at["JOINTS_0"].astype(int), at["WEIGHTS_0"] / at["WEIGHTS_0"].sum(1, keepdims=True)

    def shape(c, end):
        T, tr = g.clip(c)
        f = posed(g, tr, T if end else 0.0)
        A = np.array([f(j) @ b for j, b in zip(sk["joints"], ib)])
        return np.einsum("nk,nkab,nb->na", Wt, A[J], P)[:, :3], f
    op, f = shape("glide", 0)
    shut, _ = shape("fold", 1)
    for a, b in ((("fold", 0), ("glide", 0)), (("unfold", 0), ("fold", 1)), (("unfold", 1), ("glide", 0)), (("flap", 0), ("glide", 0)), (("flap", 1), ("glide", 0))):
        d = np.abs(shape(*a)[0] - shape(*b)[0]).max()
        if d > .004:
            bad("%s: %s and %s do not meet, %.0f mm" % (n, a, b, d * 1000))
    span, wide = np.ptp(op[:, 0]), np.ptp(shut[:, 0])
    if not 3.6 <= span <= 5.0:
        bad("%s: spans %.2f m open (want 3.6 to 5)" % (n, span))
    if wide > 1.3 or shut[:, 1].min() < -1.15 or shut[:, 1].max() > .45 or shut[:, 2].max() > .05:
        bad("%s: shut it is %.2f m wide, from %.2f to %.2f up and to %.2f forward of back_socket" % (n, wide, shut[:, 1].min(), shut[:, 1].max(), shut[:, 2].max()))
    q = f(g.id["grip"])[:3, 3]
    if np.linalg.norm(q - [0, .60, .34]) > .02:
        bad("%s: grips at %s, not at the fists" % (n, np.round(q, 3)))
    return "open %.2f m, shut %.2f m wide, hangs %.2f m" % (span, wide, -shut[:, 1].min())


def posed(g, tr, t):
    """pose(), with the scale tracks that only the wings have."""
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


def common(name, path, lo, hi, meshes=1):
    if not os.path.exists(path):
        bad("%s: file missing" % name)
        return None
    g = G(path)
    pr, at, idx = g.mesh()
    if len(g.j["meshes"]) != meshes or max(len(m["primitives"]) for m in g.j["meshes"]) != 1 or len(g.j["materials"]) != 1:
        bad("%s: %d meshes, %d primitives, %d materials (want %d, 1, 1)" % (name, len(g.j["meshes"]), len(pr), len(g.j["materials"]), meshes))
    tris = sum(g.j["accessors"][m["primitives"][0]["indices"]]["count"] // 3 for m in g.j["meshes"])
    if name == "chest":                  # what is seen at once: box, lid and one of the ways it is shut
        each = [g.j["accessors"][m["primitives"][0]["indices"]]["count"] // 3 for m in g.j["meshes"] if m["name"] in SHUT]
        if max(each, default=0) >= 500:
            bad("chest: a node that shows how it is shut has %d triangles (want under 500)" % max(each))
        tris += max(each, default=0) - sum(each)
    if not lo <= tris <= hi:
        bad("%s: %d triangles outside %d-%d" % (name, tris, lo, hi))
    if name in BRUSHED:                  # strokes lie on the bind pose, in metres
        if "TEXCOORD_0" not in at:
            bad("%s: no TEXCOORD_0 for the brush" % name)
        else:
            uv, ps = at["TEXCOORD_0"], at["POSITION"]
            if not np.all(np.min(np.stack([np.abs(uv - ps[:, c]).max(1) for c in ([0, 2], [2, 1], [0, 1])]), 0) < 1e-4):
                bad("%s: TEXCOORD_0 is not the bind pose seen along an axis" % name)
    if name in PAINTED:                  # one picture; the body is white under it, and what we hung on reads one white spot of it
        uv, c = at.get("TEXCOORD_0"), at["COLOR_0"]
        if len(g.j.get("images", [])) != 1 or "baseColorTexture" not in g.j["materials"][0]["pbrMetallicRoughness"]:
            bad("%s: %d pictures, or none on the material (want one)" % (name, len(g.j.get("images", []))))
        if uv is None or uv.min() < 0 or uv.max() > 1:
            bad("%s: TEXCOORD_0 is missing or leaves the picture" % name)
        else:
            own = np.any(c[:, :3] < .999, axis=1)
            if own.mean() > .5 or own.any() and np.ptp(uv[own], axis=0).max() > 1e-5:
                bad("%s: vertex colours lie over the picture" % name)
        if c.shape[1] < 4 or c[:, 3].min() < .999:
            bad("%s: COLOR_0 alpha is not 1 everywhere" % name)
    elif g.j.get("images"):
        bad("%s: carries a picture nobody asked for" % name)
    if "COLOR_0" not in at:
        bad("%s: no vertex colour" % name)
    if "WEIGHTS_0" in at and np.abs(at["WEIGHTS_0"].sum(1) - 1).max() > 1e-3:
        bad("%s: weights do not sum to one" % name)
    return g, at, idx


def gun(n, g, at):
    """The parts of a gun: all of them where they belong at both ends of a clip, the bolt as far back as its travel, and the case seen only while it flies."""
    for b in GUNS[n][0]:
        if b not in g.id:
            return bad("%s: bone %s missing" % (n, b))
    clips(n, g, list(GUNS[n][1]), [], GUNS[n][1])
    big = lambda f, b: np.linalg.norm(f(g.id[b])[:3, 0])
    rest = posed(g, {}, 0)
    for c, T in GUNS[n][1].items():
        tr = g.clip(c)[1]
        for t in (0, T):
            f = posed(g, tr, t)
            for b in GUNS[n][0]:
                if big(f, b) > .01 and big(rest, b) > .01 and np.linalg.norm((f(g.id[b]) - rest(g.id[b]))[:3, 3]) > .001:
                    bad("%s/%s: %s is not in its place at %.2f s" % (n, c, b, t))
    if n == "longbow_rifle":
        tr = g.clip("cycle")[1]
        z = {t: posed(g, tr, t)(g.id["bolt"])[2, 3] for t in (.18, .40, .68)}
        if not .06 < z[.18] - z[.40] < .10 or abs(z[.18] - z[.68]) > .001:
            bad("%s/cycle: the bolt goes back %.0f mm" % (n, (z[.18] - z[.40]) * 1000))
        away = lambda t: (lambda f: np.linalg.norm((f(g.id["case"]) - f(g.id["bolt"]) - rest(g.id["case"]) + rest(g.id["bolt"]))[:3, 3]) if big(f, "case") > .01 else 0.0)(posed(g, tr, t))
        case = [away(t) for t in (0, .20, .41, .60, .80)]
        if max(case[:3] + case[4:]) > .03 or case[3] < .20:
            bad("%s/cycle: the case is seen %s m from the bolt at 0, 0.20, 0.41, 0.60 and 0.80 s" % (n, " ".join("%.2f" % v for v in case)))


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


MAN = os.path.join(ROOT, "game/assets/MANIFEST-characters.json")
man = json.load(open(MAN)) if os.path.exists(MAN) else {"files": {}}
WG = {}
for n, (hi, nodes, bones, cl, size) in ARMS.items():
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 1, hi, 2 + len(SHUT) if n == "chest" else 1)
    if not r:
        continue
    g, at, idx = r
    WG[n] = g
    P = at["POSITION"]
    for b in nodes + bones:
        if b not in g.id:
            bad("%s: %s missing" % (n, b))
    clips(n, g, list(cl), ["swing"], cl)
    if size and abs(np.ptp(P[:, size[0]]) - size[1]) > .03 * size[1]:
        bad("%s: %.3f m, contract says %.2f" % (n, np.ptp(P[:, size[0]]), size[1]))
    if n not in ("chest", "shield") and np.linalg.norm(P, axis=1).min() > .05:
        bad("%s: nothing to hold at the origin" % n)
    note = ""
    if n == "short_bow":                 # linear, so that code can scrub it
        t, v = g.clip("draw")[1][(g.id["string"], "translation")]
        off = np.abs(v[:, 2] - (v[0, 2] + (v[-1, 2] - v[0, 2]) * t / t[-1])).max() * 1000
        note = "string comes %.0f mm, %.1f mm off a straight line" % (abs(np.ptp(v[:, 2])) * 1000, off)
        if off > 1:
            bad("short_bow: the draw is not linear (%.1f mm)" % off)
    if n in ("crossbow", "frost_staff"):
        m, ax = g.nodes[g.id["Muzzle"]]["translation"], 2 if n == "crossbow" else 1
        if m[ax] < P[:, ax].max() - .12:
            bad("%s: Muzzle is not at the business end" % n)
    print("%-14s %6d  %s" % (n, sum(g.j["accessors"][m["primitives"][0]["indices"]]["count"] // 3 for m in g.j["meshes"]), note))
for n in ("launcher", "longbow_rifle"):
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 1, 1000)
    if r:
        g, at, idx = r
        WG[n] = g
        gun(n, g, at)
        if "Muzzle" not in g.id:
            bad("%s: no Muzzle node" % n)
        else:
            z = g.nodes[g.id["Muzzle"]]["translation"][2]
            if z < at["POSITION"][:, 2].max() - .02:
                bad("%s: Muzzle is not at the front (+Z)" % n)
        print("%-14s %6d" % (n, len(idx)))
print("%-14s %6s %6s %6s  %s" % ("people", "tris", "clips", "loop°", "foot-slide % mean/worst, lowest sole mm"))
for n in PEOPLE:
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 3000, 16000 if n in SHEETS else 12000)          # the art budget of the uplift brief
    if not r:
        continue
    g, at, idx = r
    for b in BONES:
        if b not in g.id:
            bad("%s: bone %s missing" % (n, b))
    lack = [b for b in NEWBONES if b not in g.id]
    if lack and n in PENDING:
        waits.append(n)
    elif lack:
        bad("%s: bones %s missing" % (n, " ".join(lack)))
    pl, el = n in PLAY, n == "orm"
    k, lw = clips(n, g, LOOPS + SHOTS + (PLOOPS + PSHOTS + ULOOPS + list(UFIXED) + FLOOPS + list(FFIXED) + list(DIVE) + list(WFIXED) if pl else ELOOPS + list(ESHOTS) if el else []), LOOPS + PLOOPS + ULOOPS + FLOOPS + ELOOPS, dict(FIXED, **PFIXED, **UFIXED, **FFIXED, **DIVE, **WFIXED, **ESHOTS))
    o = []
    for c, (s, h) in SPEED.items():
        m, w, low, per = slide(g, at, c, ["foot_l", "foot_r"], s, h)
        if m is None:
            bad("%s/%s: a foot never touches the ground %s" % (n, c, per))
            continue
        o.append("%s %.1f/%.1f %+.0f" % (c, m, w, low * 1000))
        if w > STEP:
            bad("%s/%s: planted foot off by %.1f%% (limit %.0f)" % (n, c, w, STEP))
        if low < -.012:
            bad("%s/%s: sole %.0f mm under the ground" % (n, c, -low * 1000))
    if el and "lamp_staff" in WG:
        o.append(elder(n, g, WG["lamp_staff"]))
    if n in PLAY:
        t = trails(n, g)
        o += [t] if t else []
    if n in FREED:
        clips(n, g, [c + "_free" for c in FREE], [c + "_free" for c in FREE], {})
        for c in FREE[1:]:
            m, w, low, per = slide(g, at, c + "_free", ["foot_l", "foot_r"], *SPEED[c])
            if m is None or w > STEP or low < -.012:
                bad("%s/%s_free: foot off by %s%%, sole %.0f mm" % (n, c, w, low * 1000))
        o.append(free(n, g))
    if pl:
        o.append("seat %.1f mm, bar %.0f mm" % tuple(1000 * v for v in rider(n, g)))
        if "mantle" in man["files"].get(n, {}).get("clips", {}):
            o.append(feats(n, g))
        if set(ARMS) <= set(WG):
            o.append("grips within %.0f mm" % armed(n, g, WG))
        if set(GUNS) <= set(WG):
            o.append("works the guns within %.0f mm, the left hand slips %.0f" % worked(n, g, WG))
    print("%-14s %6d %6d %6.2f  %s" % (n, len(idx), k, lw, " | ".join(o)))
for n in WINGS["sets"]:
    r = common(n, "%s/characters/%s.glb" % (MODELS, n), 900, 1800)
    if r:
        g, at, idx = r
        for b in WINGS["bones"]:
            if b not in g.id:
                bad("%s: bone %s missing" % (n, b))
        k, lw = clips(n, g, WINGS["clips"], WINGS["loops"], WINGS["fixed"])
        print("%-14s %6d %6d %6.2f  %s" % (n, len(idx), k, lw, winged(n, g, at)))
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
names = set(PEOPLE) | set(ARMS) | set(WINGS["sets"]) | {"launcher", "longbow_rifle"} | set(WILD)
if set(man["files"]) != names:
    bad("manifest lists %s" % sorted(set(man["files"]) ^ names))
for n, e in man["files"].items():
    p = os.path.join(ROOT, "game/assets", e["file"])
    if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != e["sha256"]:
        bad("manifest: hash of %s does not match" % n)
print("manifest: %d files, hashes compared" % len(man["files"]))
if waits:
    print("not rebuilt yet, so without %s: %s" % (", ".join(NEWBONES), ", ".join(waits)))
if fails:
    print("\nFAILED %d" % len(fails))
    for f in fails:
        print("  " + f)
    sys.exit(1)
print("\nOK: all checks passed")
