#!/usr/bin/env python3
"""Independent check of the world art contract (docs/contracts/art-world.md). Standard library only; reads the shipped files, not the generators.
Exit code 1 if anything fails."""
import json
import math
import os
import re
import struct
import sys

import manifest as M

ROOT = M.ROOT
FAIL, NOTE = [], []
STAND_R, STAND_H = .32, 1.6      # the gameplay capsule


def ok(c, msg):
    print(("  ok    " if c else "  FAIL  ") + msg)
    if not c:
        FAIL.append(msg)


class Glb:
    def __init__(self, path):
        d = open(path, "rb").read()
        assert d[:4] == b"glTF"
        n = struct.unpack("<I", d[12:16])[0]
        self.g = json.loads(d[20:20 + n])
        self.b = d[20 + n + 8:]

    def acc(self, i):
        a = self.g["accessors"][i]
        v = self.g["bufferViews"][a["bufferView"]]
        c, s = {5126: ("f", 4), 5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        r = struct.unpack_from("<%d%s" % (a["count"] * k, c), self.b, v.get("byteOffset", 0))
        return r if k == 1 else [r[j:j + k] for j in range(0, len(r), k)]

    def tris(self, node):
        p = self.g["meshes"][node["mesh"]]["primitives"][0]
        v, i = self.acc(p["attributes"]["POSITION"]), self.acc(p["indices"])
        return v, [i[j:j + 3] for j in range(0, len(i), 3)]


class Ground:
    """Triangle soup with a 2 m hash: height and slope at any x, z."""
    def __init__(self, *of, cell=2.0):
        self.c, self.h, self.t = cell, {}, []
        for glb, prefix in zip(of[::2], of[1::2]):
            for n in glb.g["nodes"]:
                if not n["name"].startswith(prefix):
                    continue
                v, f = glb.tris(n)
                for a, b, c in f:
                    t = (v[a], v[b], v[c])
                    k = len(self.t)
                    self.t.append(t)
                    xs, zs = [p[0] for p in t], [p[2] for p in t]
                    for i in range(int(min(xs) // cell), int(max(xs) // cell) + 1):
                        for j in range(int(min(zs) // cell), int(max(zs) // cell) + 1):
                            self.h.setdefault((i, j), []).append(k)

    def at(self, x, z):
        best = None
        for k in self.h.get((int(x // self.c), int(z // self.c)), ()):
            a, b, c = self.t[k]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-12:
                continue
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            w = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            q = 1 - u - w
            if min(u, w, q) < -1e-6:
                continue
            y = u * a[1] + w * b[1] + q * c[1]
            if best is None or y > best[0]:
                e, f = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
                n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
                best = (y, math.degrees(math.acos(min(1, abs(n[1]) / (math.sqrt(sum(p * p for p in n)) + 1e-12)))))
        return best


def slits(glb, prefix):
    """Places in a sheet of ice with nothing under them and ice within a hand's breadth all round: a ray goes through, and so does whatever is put down by one."""
    out = []
    for n in [n for n in glb.g["nodes"] if n["name"].startswith(prefix)]:
        v, f = glb.tris(n)
        flat = Ground(glb, n["name"], cell=1.0)
        at = {(round(v[i][0] + r * math.cos(a), 4), round(v[i][2] + r * math.sin(a), 4)) for t in f for i in t for r in (.02, .06, .12) for a in [k * math.pi / 6 + .1 for k in range(12)]}
        for t in f:
            for i, j in ((0, 1), (1, 2), (2, 0)):
                (x, _, z), (x2, _, z2) = v[t[i]], v[t[j]]
                d = math.hypot(x2 - x, z2 - z) or 1
                for k in range(int(d / .1)):
                    for s in (-.012, .012):
                        at.add((round(x + (x2 - x) * k * .1 / d - (z2 - z) / d * s, 4), round(z + (z2 - z) * k * .1 / d + (x2 - x) / d * s, 4)))
        ice = lambda x, z: flat.at(x, z) is not None
        out += [p for p in at if not ice(*p) and all(ice(p[0] + .25 * math.cos(k * math.pi / 4), p[1] + .25 * math.sin(k * math.pi / 4)) for k in range(8))]
    return sorted(out)


class Convex:
    """World-space convex collider as face planes; distance test by the most separating plane."""
    def __init__(self, v, f, pos, yaw):
        c, s = math.cos(yaw), math.sin(yaw)
        self.v = [(pos[0] + c * p[0] + s * p[2], pos[1] + p[1], pos[2] - s * p[0] + c * p[2]) for p in v]
        m = [sum(p[i] for p in self.v) / len(self.v) for i in range(3)]
        self.p = []
        for t in f:
            a, b, d = (self.v[i] for i in t)
            e, g = [b[i] - a[i] for i in range(3)], [d[i] - a[i] for i in range(3)]
            n = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]]
            L = math.sqrt(sum(q * q for q in n))
            if L < 1e-9:
                continue
            n = [q / L for q in n]
            o = sum(n[i] * a[i] for i in range(3))
            if sum(n[i] * m[i] for i in range(3)) > o:
                n, o = [-q for q in n], -o
            self.p.append((n, o))
        self.lo = [min(p[i] for p in self.v) for i in range(3)]
        self.hi = [max(p[i] for p in self.v) for i in range(3)]

    def dist(self, q):
        return max(n[0] * q[0] + n[1] * q[1] + n[2] * q[2] - o for n, o in self.p)

    def ray(self, o, d):
        """True when a ray from o along d meets this solid."""
        a, b = 0.0, 1e9
        for n, k in self.p:
            den = n[0] * d[0] + n[1] * d[1] + n[2] * d[2]
            s = k - n[0] * o[0] - n[1] * o[1] - n[2] * o[2]
            if abs(den) < 1e-12:
                if s < 0:
                    return False
            elif den > 0:
                b = min(b, s / den)
            else:
                a = max(a, s / den)
            if a > b:
                return False
        return True

    def top_at(self, x, z, y0):
        """Highest surface point under (x, y0, z), or None."""
        if not (self.lo[0] <= x <= self.hi[0] and self.lo[2] <= z <= self.hi[2]):
            return None
        lo, hi = -1e9, 1e9
        for n, o in self.p:
            r = o - n[0] * x - n[2] * z
            if abs(n[1]) < 1e-9:
                if r < 0:
                    return None
            elif n[1] > 0:
                hi = min(hi, r / n[1])
            else:
                lo = max(lo, r / n[1])
        return hi if hi >= lo and hi <= y0 else None


# the four rooms the case is worked out in: what they held before they were furnished; 2,500 triangles each on top of that
FURNISHED = {"cabin": 3416, "storage_office": 3288, "relay_station": 3384, "observatory": 4974}


def main():
    models = os.path.join(M.A, "models")
    man = json.load(open(os.path.join(M.A, "MANIFEST.json")))
    by = {f["id"]: f for f in man["files"]}
    L = json.load(open(os.path.join(ROOT, M.LAYOUT)))
    G = {}
    print("1. files, node names, budgets")
    budget = {"effigy_a": 900, "effigy_b": 600, "falls": 8000, "ice_arch": 5000, "viaduct": 3600, "floes": 2200, "shore": 3500, "wayside": 16000, "cliffs": 11000, "fringe": 9000, **{k: 320 for k in M.PLANTS + ["shrub_a", "berry_a"]}, **{k + "_lod": 8 for k in M.PLANTS}, "ice": 3000, "outer": 14000, "backdrop": 6000, "terrain": 26000, "wide": 24000, "ice_wide": 2500, "crags": 11000, "far_fall": 2500, "glacier_front": 5000, "wreck": 1900, "steeple": 1900, "bones": 3400, "old_tree": 3300, **{k: 5000 for k in M.STRUCT if k not in ("pier", "boat")}, **{k: v + 2500 for k, v in FURNISHED.items()}, "pier": 1500, "boat": 1500,
              **{k: 450 for k in M.TREES}, **{k: 1320 for k in M.NEAR}, **{k + "_lod": 90 for k in M.TREES}, **{k: 450 for k in M.VERGES}, **{k + "_lod": 24 for k in M.VERGES}, **{k: 200 for k in ("rock_a", "rock_b", "rock_c", "snowbank_a", "snowbank_b", "fence", "crate", "lantern")},
              "grass_tuft": 24}
    missing = [k for k in list(M.WORLD) + M.STRUCT + M.KIT + M.PROPS + M.ANCIENT + M.EFFIGIES if not os.path.exists(os.path.join(models, k + ".glb"))]
    ok(not missing, "all %d contract models exist%s" % (len(M.WORLD) + len(M.STRUCT) + len(M.KIT) + len(M.PROPS) + len(M.ANCIENT), (" missing: %s" % missing) if missing else ""))
    if missing:
        return
    over, bad_mat, multi, nocol = [], [], [], []
    for k in list(M.WORLD) + M.STRUCT + M.KIT + M.PROPS + M.ANCIENT + M.EFFIGIES:
        g = G[k] = Glb(os.path.join(models, k + ".glb"))
        t = M.triangles(g.g)
        if t > budget.get(k, 1500):
            over.append("%s %d > %d" % (k, t, budget.get(k, 1500)))
        dn = M.drawn(g.g)
        if k in M.KIT + M.PROPS and (len(g.g["meshes"]) != 1 or len(g.g["nodes"]) != 1):
            multi.append(k)
        for n in dn:
            for p in g.g["meshes"][n["mesh"]]["primitives"]:
                if "COLOR_0" not in p["attributes"]:
                    nocol.append(k)
        if len({p.get("material") for n in dn for p in g.g["meshes"][n["mesh"]]["primitives"]}) > (2 if k == "ice" else 1):
            bad_mat.append(k)
        if g.g.get("images"):
            bad_mat.append(k + " has images")
    ok(not over, "triangle budgets %s" % (over or "all within limits"))
    ok(not multi, "kit and prop GLBs hold exactly one mesh and node %s" % (multi or ""))
    ok(not nocol, "every drawn primitive has COLOR_0 %s" % (nocol or ""))
    ok(not bad_mat, "one material per drawn mesh, no images %s" % (bad_mat or ""))
    tn = [n["name"] for n in G["terrain"].g["nodes"]]
    ok(16 <= len(tn) <= 25 and all(n.startswith("Terrain_") and n.endswith("-col") for n in tn), "terrain has %d Terrain_*-col tiles" % len(tn))
    tn = [n["name"] for n in G["wide"].g["nodes"]]
    ok(len(tn) == 16 and all(n.startswith("Wide_") and n.endswith("-col") for n in tn), "the wide land has %d Wide_*-col tiles round them" % len(tn))
    ok({n["name"] for n in G["ice_wide"].g["nodes"]} == {"IceFjord-col", "IceSteeple-col"}, "ice_wide.glb has the fjord's ice and the long lake's")
    gaps = {k: slits(G[k], "Ice") for k in ("ice", "ice_wide")}
    ok(not any(gaps.values()), "no slits between the plates of ice %s" % ({k: (len(p), p[:2]) for k, p in gaps.items() if p} or ""))
    ok(any(n["name"] == "IceLake-col" for n in G["ice"].g["nodes"]), "ice.glb has IceLake-col")
    ok(all(not n["name"].endswith(("-col", "-colonly", "-convcolonly")) for k in ("outer", "backdrop") for n in G[k].g["nodes"]), "outer and backdrop have no colliders")
    # the pieces the game puts down itself
    box = lambda k: [f(p[i] for n in M.drawn(G[k].g) for p in G[k].tris(n)[0]) for f in (min, max) for i in range(3)]
    b, hulls = box("bloom"), lambda k: [n["name"] for n in G[k].g["nodes"] if n["name"].endswith("-convcolonly")]
    ok(abs(b[3] - b[0] - 5) < .35 and abs(b[4] - 2.2) < .1 and abs(b[0] + b[3]) < .2 and not hulls("bloom"), "bloom is %.2f m wide, %.2f m high, centred, without a collider" % (b[3] - b[0], b[4]))
    ok(M.triangles(G["shard"].g) == 40 and not hulls("shard"), "shard is one crystal of 40 triangles")
    far = [k for k in M.NEAR if max(abs(p - q) for p, q in zip(box(k), box(k[:-5]))) > .75 or abs(box(k)[4] - box(k[:-5])[4]) > .2]
    ok(not far, "the close conifers fill the same space as the plain ones, height within 0.2 m %s" % (far or ""))
    d = {n["name"]: n for n in G["seal_door"].g["nodes"]}
    kids = {k: [G["seal_door"].g["nodes"][c]["name"] for c in d.get(k, {}).get("children", [])] for k in ("Left", "Right")}
    ok(all(len(v) == 1 and v[0].endswith("-convcolonly") for v in kids.values()) and d["Left"]["translation"] == [-1.8, 0, 0] and d["Right"]["translation"] == [1.8, 0, 0],
       "seal_door has Left and Right on their hinges at x = -1.8 and 1.8, each with its own collider")
    ok(len(hulls("perch")) >= 1, "perch has colliders")
    nc = [k for k in M.STRUCT if not any(n["name"].endswith("-convcolonly") for n in G[k].g["nodes"])]
    far = [k for k in FURNISHED if '"PATH:%sRoom": {\n"mesh_instance/cast_shadow": 0,\n"mesh_instance/visibility_range_end": 34.0' % "".join(w.capitalize() for w in k.split("_")) not in open(os.path.join(models, k + ".glb.import")).read()
           or not any(n["name"] == "".join(w.capitalize() for w in k.split("_")) + "Room" for n in M.drawn(G[k].g))]
    ok(not far, "the furnishings of all %d rooms are a mesh of their own that is not drawn beyond 34 m %s" % (len(FURNISHED), far or ""))
    ok(not nc, "every structure has -convcolonly boxes %s" % (nc or ""))
    bad = [f["path"] for f in man["files"] if not os.path.exists(os.path.join(ROOT, f["path"])) or M.sha(os.path.join(ROOT, f["path"])) != f["sha256"]]
    ok(not bad, "manifest sha256 matches all %d files %s" % (len(man["files"]), bad or ""))
    bad = [f["id"] for f in man["files"] if not all(f.get(k) for k in ("generator", "creator", "licence")) or not os.path.exists(os.path.join(ROOT, f["generator"]))]
    ok(not bad, "manifest provenance complete, generators exist %s" % (bad or ""))
    bad = [k for k in G if by[k]["triangles"] != M.triangles(G[k].g)]
    ok(not bad, "manifest triangle counts match the GLBs %s" % (bad or ""))
    t = {k: M.triangles(G[k].g) for k in G}
    print("        triangles: terrain %d, ice %d, outer %d, backdrop %d, structures %d (max %s), kit+props %d" % (
        t["terrain"], t["ice"], t["outer"], t["backdrop"], sum(t[k] for k in M.STRUCT), max((t[k], k) for k in M.STRUCT), sum(t[k] for k in M.KIT + M.PROPS)))

    print("2. layout shape")
    ground, ice = Ground(G["terrain"], "Terrain", G["wide"], "Wide"), Ground(G["ice"], "Ice", G["ice_wide"], "Ice")

    def surf(x, z):
        a, b = ground.at(x, z), ice.at(x, z)
        c = [q for q in (a, b) if q]
        return max(c) if c else None
    ok(L["version"] == 2 and L["bounds"] == 400 and L["core"] == 200, "version 2, bounds 400, the old valley 200")
    want = {"refuge": (0, 128, 14), "lake": (18, 0, 0), "cabin": (94, -10, 1.8), "hamlet": (130, 82, 2.5), "woods": (-112, 64, None), "bridge": (-117, -58, 22), "relay": (-54, -140, 38),
            "archive": (72, -144, 44), "pass": (162, -158, 30)}
    bad = [k for k, (x, z, y) in want.items() if k not in L["landmarks"] or math.hypot(L["landmarks"][k][0] - x, L["landmarks"][k][2] - z) > 1 or (y is not None and abs(L["landmarks"][k][1] - y) > .6)]
    ok(not bad, "nine landmarks at contract positions and heights %s" % (bad or ""))
    need = "body board clue_cabin clue_woods clue_relay_a clue_relay_b clue_archive_a clue_archive_b clue_storage clue_refuge clue_ridge clue_pass npc_mira npc_ivar npc_runa npc_soren npc_tor console_a console_b lift extract".split()
    miss = [k for k in need if k not in L["spots"]]
    ok(not miss, "all %d spots present %s" % (len(need), miss or ""))
    ok(len(L["enemies"]) == 26 and len(L["updrafts"]) == 30, "14 enemies and 9 updrafts in the old valley, 12 and 21 in the wide land (got %d, %d)" % (len(L["enemies"]), len(L["updrafts"])))
    old = lambda k, n, r: all(max(abs(q[0]), abs(q[2])) < r for q in L[k][:n])
    ok(old("enemies", 14, 200) and old("updrafts", 9, 200), "the old valley's enemies and updrafts still come first, so the cases' numbers hold")
    ok(set(L["wildlife"]) == {"reindeer", "fox", "hare", "raven", "wolf"}, "five wildlife kinds")
    ok(set(L["far_wildlife"]) == {*L["wildlife"], "elk", "lynx", "musk_ox", "ptarmigan"} and all(max(abs(q[0]), abs(q[2])) > 200 for v in L["far_wildlife"].values() for q in v), "and nine in the wide land")
    bad = [(k, i) for g in ("wildlife", "far_wildlife") for k, v in L[g].items() for i, (x, y, z, r) in enumerate(v) if abs(surf(x, z)[0] - y) > .05 or surf(x, z)[1] > 46]
    ok(not bad, "every home of theirs has ground under it %s" % (bad or ""))
    n = {k: len(v["items"]) for k, v in L["scatter"].items()}
    trees = sum(n.get(k, 0) for k in M.TREES)
    tufts = sum(n.get(k, 0) for k in ("grass_tuft", "shrub_a", "berry_a"))
    ok(1400 <= trees <= 1900, "about 1600 trees (%d)" % trees)
    ok(2600 <= tufts <= 3400, "about 3000 tufts and shrubs (%d)" % tufts)
    ok(all(k in M.KIT for k in n), "every scatter key is a kit model")
    loose = {k: (len(L["scatter"][k]["items"]), L["scatter"][k]["collider"] is not None) for k in ("crate", "barrel")}
    ok(all(c >= 5 and solid for c, solid in loose.values()), "crates and barrels are loose scatter items with colliders %s" % loose)
    ok(len(L["lamps"]["lantern"]) >= 15 and all(len(q) == 5 for q in L["lamps"]["lantern"]), "%d lamps with position, yaw and scale" % len(L["lamps"]["lantern"]))
    off = [(k, i) for k, v in L["scatter"].items() for i in v["items"] if abs(i[1] - surf(i[0], i[2])[0]) > .35]
    ok(not off, "scatter y matches the terrain mesh within 0.35 m %s" % (off[:3] or ""))

    print("3. standing room")
    solids = []
    for s in L["static"]:
        g = G[s["model"]]
        for q in g.g["nodes"]:
            if q["name"].endswith("-convcolonly"):
                solids.append((s["model"], Convex(*g.tris(q), s["pos"], s["yaw"])))
    for k, v in L["scatter"].items():
        c = v["collider"]
        if not c:
            continue
        for x, y, z, yaw, sc in v["items"]:
            sx, sy, sz = (c["size"] if c["shape"] == "box" else (c["r"] * 1.8, c["h"], c["r"] * 1.8))
            b = [(a * sx / 2 * sc, h * sy * sc, d * sz / 2 * sc) for h in (0, 1) for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            solids.append((k, Convex(b, [(0, 1, 2), (4, 5, 6), (0, 1, 5), (1, 2, 6), (2, 3, 7), (3, 0, 4)], (x, y, z), yaw)))
    cell = {}
    for s in solids:
        for i in range(int((s[1].lo[0] - 1) // 6), int((s[1].hi[0] + 1) // 6) + 1):
            for j in range(int((s[1].lo[2] - 1) // 6), int((s[1].hi[2] + 1) // 6) + 1):
                cell.setdefault((i, j), []).append(s)
    near = lambda x, z: cell.get((int(x // 6), int(z // 6)), ())

    def floor(x, z, y):
        c = [surf(x, z)[0]] if surf(x, z) and surf(x, z)[0] <= y + .35 else []
        c += [t for _, s in near(x, z) for t in [s.top_at(x, z, y + .35)] if t is not None]
        return max(c) if c else None

    def blocked(x, y, z, r=STAND_R):
        """Name of the first solid the capsule standing at y would touch (0.35 m step allowed)."""
        for m, s in near(x, z):
            for h in (.35 + r, .9, STAND_H - r):
                if s.dist((x, y + h, z)) < r - .02:
                    return m
        for h in (0, 90, 180, 270):
            a = surf(x + r * math.cos(math.radians(h)), z + r * math.sin(math.radians(h)))
            if a and a[0] > y + .75 and a[0] < y + 4:
                return "terrain"
        return None
    tables = [k for k in need if k.startswith("clue_") and k not in ("clue_woods", "clue_ridge")]
    bad, info = [], []
    for k in need:
        x, y, z, _ = L["spots"][k]
        if k in tables:
            f = floor(x, z, y - .3)
            free = 0
            for a in range(0, 360, 20):
                for d in (.8, 1.0, 1.2):
                    px, pz = x + d * math.sin(math.radians(a)), z + d * math.cos(math.radians(a))
                    fl = floor(px, pz, y - .45)
                    if fl is not None and .5 < y - fl < 1.25 and not blocked(px, fl, pz):
                        free += 1
                        break
            info.append("%s %.2f/%d" % (k, y - (floor(x + 0, z, y - .45) or 0), free))
            if free < 3:
                bad.append((k, "standing directions", free))
        else:
            f = floor(x, z, y)
            if f is None or abs(f - y) > .12:
                bad.append((k, "floor", None if f is None else round(f - y, 2)))
            b = blocked(x, y, z, .5)
            if b:
                bad.append((k, "inside or within 0.5 m of", b))
    ok(not bad, "spots: on a floor with 1 m free width; table clues have standing room beside them %s" % (bad or ""))
    under = lambda e: 99 if floor(e[0], e[2], e[1]) is None else floor(e[0], e[2], e[1])          # the ice lies at 0.0, which is a floor too
    bad = [(i, blocked(e[0], e[1], e[2]), round(under(e) - e[1], 2)) for i, e in enumerate(L["enemies"]) if blocked(e[0], e[1], e[2]) or abs(under(e) - e[1]) > .15]
    ok(not bad, "enemies stand on a floor, clear of colliders %s" % (bad or ""))
    bad = []
    for s in L["spawns"]:
        sl = max(surf(s[0] + dx, s[2] + dz)[1] for dx in (-.6, 0, .6) for dz in (-.6, 0, .6))
        if math.hypot(s[0], s[2] - 128) > 3.2 or sl > 8 or abs(surf(s[0], s[2])[0] - s[1]) > .05 or blocked(*s[:3]):
            bad.append((s, round(sl, 1)))
    ok(len(L["spawns"]) == 4 and not bad, "four spawns within 3.2 m of the refuge, slope <= 8 deg, clear %s" % (bad or ""))

    print("4. walkable loop")
    LOOP = ["refuge_woods", "woods_bridge", "arch_relay", "relay_notch", "notch_archive", "archive_pass", "pass_cabin", "cabin_hamlet", "hamlet_refuge"]
    for name in LOOP + ["refuge_lake", "woods_lake", "lake_notch"]:
        r = L["routes"][name]
        worst, at, hit = 0, None, []
        for a, b in zip(r, r[1:]):
            d = math.hypot(b[0] - a[0], b[2] - a[2])
            if d < .01:
                continue
            u = ((b[0] - a[0]) / d, (b[2] - a[2]) / d)
            for s in range(max(1, int(d))):
                q = s / max(1, int(d))
                cx, cz = a[0] + (b[0] - a[0]) * q, a[2] + (b[2] - a[2]) * q
                for o in (-1.5, -.75, 0, .75, 1.5):
                    x, z = cx - u[1] * o, cz + u[0] * o
                    # slope over a stride, so a single tiny facet cannot fail or pass a path
                    h = [surf(x + dx, z + dz)[0] for dx, dz in ((.5, 0), (-.5, 0), (0, .5), (0, -.5))]
                    sl = math.degrees(math.atan(math.hypot(h[0] - h[1], h[2] - h[3])))
                    if sl > worst:
                        worst, at = sl, (round(x, 1), round(z, 1))
                    if abs(o) <= 1.2:
                        w = blocked(x, surf(x, z)[0], z, .3)
                        if w and w not in ("arch", "trestle"):
                            hit.append((w, round(x, 1), round(z, 1)))
        ok(worst <= 38 and not hit, "%-14s max slope %4.1f deg at %s over 3 m width, obstacles: %s" % (name, worst, at, hit[:3] or "none"))
    lead = L["lead"]["outline"]
    away = min(math.hypot(x - p[0], z - p[2]) for x, z in lead for r in L["routes"].values() for p in r)
    ok(away >= 4 and all(abs(surf(x, z)[0]) < .7 for x, z in lead), "the open lead lies in the ice, %.1f m from the nearest path" % away)
    # the trestle deck joins both rims
    s = next(q for q in L["static"] if q["model"] == "trestle")
    c, sn = math.cos(s["yaw"]), math.sin(s["yaw"])
    prev, step, hole = None, 0, 0
    for i in range(-37 * 2, 37 * 2 + 1):
        z = i / 2
        x_, z_ = s["pos"][0] + sn * z, s["pos"][2] + c * z
        f = floor(x_, z_, 22.6)
        if f is None or f < 20:
            hole += 1
        elif prev is not None:
            step = max(step, abs(f - prev))
        prev = f
    ok(hole == 0 and step <= .35, "bridge deck continuous rim to rim: gaps %d, largest step %.2f m" % (hole, step))

    print("5. on foot from the shelter to every spot")
    # the way in, not just the standing room: flood from the nearest path with the player's capsule and 0.34 m step
    G4 = .4

    def reach(target, table):
        pts = [p for r in L["routes"].values() for p in r]
        x0, _, z0 = min(pts, key=lambda p: math.hypot(p[0] - target[0], p[2] - target[2]))
        s0 = (round(x0 / G4), round(z0 / G4))
        y0 = floor(s0[0] * G4, s0[1] * G4, surf(x0, z0)[0] + .5)
        lim = math.hypot(x0 - target[0], z0 - target[2]) + 9
        seen, todo = {s0: y0}, [s0]
        for c in todo:
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = (c[0] + d[0], c[1] + d[1])
                x, z = k[0] * G4, k[1] * G4
                if k in seen or math.hypot(x - target[0], z - target[2]) > lim:
                    continue
                f = floor(x, z, seen[c])
                if f is None or f - seen[c] > max(.34, G4 * .95) or f - seen[c] < -.6 or blocked(x, f, z):
                    continue
                seen[k] = f
                todo.append(k)
                if math.hypot(x - target[0], z - target[2]) < (1.3 if table else .5) and (abs(f - target[1]) < .3 if not table else .4 < target[1] - f < 1.3):
                    return True
        return False
    bad = [k for k in need if not reach(L["spots"][k], k in tables)]
    ok(not bad, "all %d spots can be walked to from the nearest path %s" % (len(need), bad or ""))
    lodge = next(s for s in L["static"] if s["model"] == "lodge")
    c, sn = math.cos(lodge["yaw"]), math.sin(lodge["yaw"])
    bad = []
    for lx in (-2.6, -2, -1.3, -.6, 0, .6, 1.3, 2, 2.6):
        for lz in (7.6, 8.4, 9.2, 10):
            x, z = lodge["pos"][0] + c * lx + sn * lz, lodge["pos"][2] - sn * lx + c * lz
            w = blocked(x, surf(x, z)[0], z)
            if w or math.hypot(x - L["spots"]["npc_runa"][0], z - L["spots"]["npc_runa"][2]) < .9:
                bad.append((lx, lz, w or "npc_runa"))
    ok(not bad, "lodge approach open 1.1 m or more past both sides of the steps %s" % (bad[:4] or ""))

    print("6. sealed places")
    for name, inside, r in (("sanctuary", [(0, 1.4, 1.5), (-2.4, 3.6, -1.0), (2.6, .9, 2.6), (0, 4.6, 3.0)], 13), ("eyrie", [(0, 1.5, 0), (0, 1.4, 4.6), (-4.0, 5.6, 1.0), (3.2, 2.0, -3.4)], 17)):
        s = next(q for q in L["static"] if q["model"] == name)
        X = lambda q: (s["pos"][0] + math.cos(s["yaw"]) * q[0] + math.sin(s["yaw"]) * q[2], s["pos"][1] + q[1], s["pos"][2] - math.sin(s["yaw"]) * q[0] + math.cos(s["yaw"]) * q[2])
        here = [c for m, c in solids if m == name]
        x, y, z, yaw = L["seals"][name]
        for n in G["seal_door"].g["nodes"]:
            if n["name"] in ("Left", "Right"):
                h, t = G["seal_door"].g["nodes"][n["children"][0]], n["translation"][0]
                here.append(Convex(*G["seal_door"].tris(h), (x + math.cos(yaw) * t, y, z - math.sin(yaw) * t), yaw))
        N, out = 9000, []
        for p0 in inside:
            o = X(p0)
            if any(c.dist(o) < 0 for c in here):
                out.append(("start inside a wall", p0))
            for i in range(N):
                dy = 1 - 2 * (i + .5) / N
                a = i * 2.399963
                k = math.sqrt(1 - dy * dy)
                d = (k * math.cos(a), dy, k * math.sin(a))
                if not any(c.ray(o, d) for c in here):
                    out.append((p0, tuple(round(v, 2) for v in d)))
        ok(not out, "%s: %d rays from inside, none finds a way out with the doors shut %s" % (name, N * len(inside), out[:3] or ""))
        ok(reach([*X((0, .5 if name == "sanctuary" else .3, 0))], False), "%s: its room can be walked into with the doors open" % name)

    far = {"wreck": (6, -286, 0), "canyon": (318, -290, 32), "plateau": (318, 26, 47), "farm": (300, 262, 24), "oldwood": (-22, 300, 20), "stones": (-292, 238, 59), "steeple": (-302, -26, 11)}
    bad = [k for k, (x, z, y) in far.items() if k not in L["landmarks"] or math.dist(L["landmarks"][k], (x, y, z)) > .8]
    ok(not bad and len(L["landmarks"]) == 16, "seven landmarks more, in the wide land %s" % (bad or ""))
    S_, bad = L["starts"], []
    for i, (x, y, z, yaw) in enumerate(S_):
        sl = max(surf(x + dx, z + dz)[1] for dx in (-1.5, 0, 1.5) for dz in (-1.5, 0, 1.5))
        apart = min(math.hypot(x - q[0], z - q[2]) for j, q in enumerate(S_) if j != i)
        foe = min(math.hypot(x - q[0], z - q[2]) for q in L["enemies"])
        see = [k for k, p in L["landmarks"].items() if (p[0] - x) * -math.sin(yaw) + (p[2] - z) * -math.cos(yaw) > .99 * math.hypot(p[0] - x, p[2] - z)]
        if sl > 8 or abs(surf(x, z)[0] - y) > .05 or blocked(x, y, z) or not 120 <= apart <= 300 or foe < 45 or not see or max(abs(x), abs(z)) < 200 and math.hypot(x, z - 128) < 60:
            bad.append((i, "slope %.0f, off %.2f, nearest other %.0f, nearest enemy %.0f, looks toward %s" % (sl, surf(x, z)[0] - y, apart, foe, see)))
    ok(8 <= len(S_) <= 10 and not bad, "%d places to start from: level, clear, 120 to 300 m from the next one, 45 m from the nearest enemy, looking toward a landmark %s" % (len(S_), bad or ""))

    print("7. containment on foot")
    # the player's own rule: every place stood on is at most 46 deg steep, and no rise along the way is steeper either.
    # Sampled every 0.75 m so a narrow ramp through the cliffs is found.
    st, H = .75, {}

    def hh(k):
        if k not in H:
            H[k] = surf(k[0] * st, k[1] * st)
        return H[k]
    s0 = (0, round(128 / st))
    seen, todo, esc = {s0}, [s0], []
    lim = math.tan(math.radians(46)) * st
    while todo:
        c = todo.pop()
        if max(abs(c[0]), abs(c[1])) * st > 400:
            esc.append((round(c[0] * st), round(c[1] * st)))
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = (c[0] + d[0], c[1] + d[1])
            if k in seen:
                continue
            q = hh(k)
            if q and q[1] <= 46 and q[0] - hh(c)[0] <= lim * math.hypot(*d):
                seen.add(k)
                todo.append(k)
    ok(not esc, "no walkable way past the 400 m boundary %s" % (("escapes near %s" % sorted(set(esc))[::max(1, len(set(esc)) // 8)]) if esc else "(%d m2 reachable)" % (len(seen) * st * st)))
    bad = [k for k, p in [*L["landmarks"].items(), *(("start %d" % i, q) for i, q in enumerate(L["starts"]))] if not any((round(p[0] / st) + i, round(p[2] / st) + j) in seen for i in range(-6, 7) for j in range(-6, 7))]
    ok(not bad, "every landmark and every start can be walked to from the shelter %s" % (bad or ""))

    print("8. the ancient wilds")
    trees = [(i[0], i[2]) for k, v in L["scatter"].items() if k in M.TREES for i in v["items"]]
    tree = lambda x, z: min(math.hypot(a - x, b - z) for a, b in trees)
    top = lambda x, z: max([surf(x, z)[0] if surf(x, z) else 0] + [t for _, s in near(x, z) for t in [s.top_at(x, z, 999)] if t is not None])
    ok(L.get("revision") == 3 and set(L["seals"]) == {"sanctuary", "eyrie"}, "revision 3, two seals")
    P, bad = L["perches"], []
    placed = sorted((s["pos"], s["yaw"]) for s in L["static"] if s["model"] == "perch")
    for i, (x, y, z, yaw) in enumerate(P):
        around = [surf(x + 2.5 * math.cos(a), z + 2.5 * math.sin(a)) for a in (0, .8, 1.6, 2.4, 3.1, 3.9, 4.7, 5.5)]
        out = (x + 1.6 * math.sin(yaw), 0, z + 1.6 * math.cos(yaw))
        if max(q[1] for q in around) > 16 or abs(surf(x, z)[0] - y) > .05:
            bad.append((i, "uneven", round(max(q[1] for q in around))))
        if tree(x, z) < 5:
            bad.append((i, "tree at", round(tree(x, z), 1)))
        if not reach((out[0], surf(out[0], out[2])[0], out[2]), False):
            bad.append((i, "not reachable on foot"))
    ok(len(P) == 6 and placed == sorted((p[:3], p[3]) for p in P) and not bad, "6 perches stand on open, even ground and can be walked to %s" % (bad or ""))
    bad = []
    for k in ("lake_edge", "woods", "relay", "sanctuary"):
        m = L["memories"][k]
        n = sum(math.dist(a, b) for a, b in zip(m, m[1:]))
        if not 12 <= n <= 30:
            bad.append((k, "length", round(n, 1)))
        for i, (x, y, z) in enumerate(m):
            f = floor(x, z, y + .1)
            if f is None or abs(f - y) > .12 or blocked(x, f, z, .3):
                bad.append((k, i, "blocked by %s" % blocked(x, f, z, .3) if f is not None else "no floor"))
            if i and abs(y - m[i - 1][1]) > math.hypot(x - m[i - 1][0], z - m[i - 1][2]) * .9:
                bad.append((k, i, "too steep"))
        if not reach(m[0], False) or not reach(m[-1], False):
            bad.append((k, "ends not reachable"))
    ok(set(L["memories"]) == {"lake_edge", "woods", "relay", "sanctuary"} and not bad, "4 memories are lines of 12 to 30 m that can be walked %s" % (bad or ""))
    bad = [(i, blocked(x, y, z, .3), None if floor(x, z, y) is None else round(floor(x, z, y) - y, 2)) for i, (x, y, z) in enumerate(L["secrets"]) if floor(x, z, y) is None or abs(floor(x, z, y) - y) > .3 or blocked(x, y, z, .3)]
    print("  note  secrets with a short walk from a path: %s; the others need wings or a longer way round" % ([i for i, p in enumerate(L["secrets"]) if reach(p, False)]))
    ok(len(L["secrets"]) == 6 and not bad, "6 secrets, each with a floor under it and room to stand %s" % (bad or ""))

    def loop(k, step=2.0):
        p = L[k]
        for a, b in zip(p, p[1:] + p[:1]):
            n = max(1, int(math.dist(a, b) / step))
            for i in range(n):
                yield [a[j] + (b[j] - a[j]) * i / n for j in range(3)]
    low = min(y - max(top(x + dx, z + dz) for dx in (-7, 0, 7) for dz in (-7, 0, 7)) for x, y, z in loop("manta_path", 4))
    ok(low > 8, "manta path clears ground, trees' height aside, and buildings by %.1f m over its whole span" % low)
    w = [(tree(x, z), surf(x, z)[1], abs(surf(x, z)[0] - y)) for x, y, z in loop("walker_path")]
    ok(min(q[0] for q in w) > 2.5 and max(q[1] for q in w) < 35 and max(q[2] for q in w) < .8, "walker path: nearest tree %.1f m, steepest ground %.0f deg, off the ground by at most %.2f m between points" % (
        min(q[0] for q in w), max(q[1] for q in w), max(q[2] for q in w)))
    bad = [(round(x), round(z)) for x, y, z in loop("serpent_path") if not ice.at(x, z) or y > -4 or (ground.at(x, z) and ground.at(x, z)[0] > y)]
    ok(not bad, "serpent path stays under the ice of the big lake %s" % (bad[:4] or ""))
    bad = [(k, i, round(y - surf(x, z)[0], 1)) for k in ("relay", "archive", "pass") for i, (x, y, z) in enumerate(L["moth_trails"][k]) if not .7 < y - surf(x, z)[0] < 3 or any(s.dist((x, y, z)) < .15 for _, s in near(x, z))]
    ok(set(L["moth_trails"]) == {"relay", "archive", "pass"} and not bad, "3 moth trails run at head height with nothing in the way %s" % (bad[:4] or ""))
    bad = [(k, i) for k, v in L["wildlife_new"].items() for i, (x, y, z, r) in enumerate(v) if abs(surf(x, z)[0] - y) > .05 or surf(x, z)[1] > 25]
    ok(set(L["wildlife_new"]) == {"musk_ox", "ptarmigan", "elk", "lynx"} and not bad, "4 new kinds of wildlife have ground %s" % (bad or ""))

    E, lodge = L["effigies"], next(q for q in L["static"] if q["model"] == "lodge")["pos"]
    walked = [(p[0], p[2]) for r in L["routes"].values() for a, b in zip(r, r[1:]) for p in [[a[j] + (b[j] - a[j]) * t / 4 for j in range(3)] for t in range(5)]]
    away = [(p[0], p[2]) for k in ("spots", "seals") for p in L[k].values()] + [(p[0], p[2]) for k in ("secrets", "perches", "spawns") for p in L[k]] + [(L[k][0], L[k][2]) for k in ("guardian", "nest")]
    bad = []
    for i, e in enumerate(E):
        x, y, z = e["pos"]
        d, c = min(math.hypot(x - a, z - b) for a, b in walked), min(math.hypot(x - a, z - b) for a, b in away)
        g_, look = surf(x, z), (x - lodge[0]) * math.sin(e["yaw"]) + (z - lodge[2]) * math.cos(e["yaw"])
        if not 3 <= d <= 9 or c < 6 or (ice.at(x, z) and ice.at(x, z)[0] > ground.at(x, z)[0] - .1) or g_[1] > 25 or not -.32 <= y - g_[0] <= .02 or look < .99 * math.hypot(x - lodge[0], z - lodge[2]) or blocked(x, y, z, .5) or tree(x, z) < 1.5:
            bad.append((i, round(d, 1), round(c, 1), round(g_[1]), round(y - g_[0], 2), blocked(x, y, z, .5), round(tree(x, z), 1)))
    two = min(math.dist(a["pos"], b["pos"]) for i, a in enumerate(E) for b in E[:i] if a["model"] == b["model"] == "effigy_b")
    ok(len(E) == 9 and {e["model"] for e in E} == set(M.EFFIGIES) and two < 3 and not bad, "9 effigies 3 to 9 m beside the paths, 6 m from anything to reach, off the ice, backs to the lodge; two children %.1f m apart %s" % (two, bad or ""))
    shape = {}
    for k in M.EFFIGIES:
        q = M.drawn(G[k].g)
        v = [p for n in q for p in G[k].tris(n)[0]]
        shape[k] = (len(q), len(G[k].g["nodes"]), sum(len(G[k].g["meshes"][n["mesh"]]["primitives"]) for n in q), max(p[1] for p in v))
    ok(all(q[:3] == (1, 1, 1) for q in shape.values()) and abs(shape["effigy_a"][3] - 1.75) < .06 and abs(shape["effigy_b"][3] - 1.05) < .06, "effigies: one surface, no collider, %.2f m and %.2f m tall" % (shape["effigy_a"][3], shape["effigy_b"][3]))

    # a build writes the shaders over the game's: whoever changes one has to change it here too, or the next build takes it back
    bare = lambda p: re.sub(r"to_sun = vec3\([^)]*\)", "", open(p).read())
    src = os.path.join(M.HERE, "materials_src")
    behind = [f for f in sorted(os.listdir(src)) if bare(os.path.join(src, f)) != bare(os.path.join(M.A, "materials", f))]
    ok(not behind, "the shaders in materials_src are the ones in the game %s" % (behind or ""))

    print("\n%s: %d failed" % ("FAILED" if FAIL else "PASSED", len(FAIL)))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    sys.path.insert(0, M.HERE)
    main()
