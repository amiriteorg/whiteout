#!/usr/bin/env python3
"""Independent check of section R of docs/contracts/art-adventure.md. Standard library only; reads the shipped files, not the generators. Exit code 1 if anything fails."""
import hashlib
import json
import math
import os
import struct
import sys
import zlib
import spec

FAIL = []


def ok(c, msg, bad=None):
    print(("  ok    " if c else "  FAIL  ") + msg + ("" if c or bad is None else " " + str(bad)[:600]))
    if not c:
        FAIL.append(msg)


class Glb:
    def __init__(self, p):
        d = open(p, "rb").read()
        assert d[:4] == b"glTF", p
        n = struct.unpack("<I", d[12:16])[0]
        self.g, self.b = json.loads(d[20:20 + n]), d[20 + n + 8:]
        self.nodes = self.g["nodes"]
        self.drawn = [q for q in self.nodes if "mesh" in q and not q["name"].endswith("-colonly")]
        self.solid = [q for q in self.nodes if "mesh" in q and q["name"].endswith("-colonly")]

    def acc(self, i):
        a = self.g["accessors"][i]
        v = self.g["bufferViews"][a["bufferView"]]
        c = {5126: "f", 5121: "B", 5123: "H", 5125: "I"}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        r = struct.unpack_from("<%d%s" % (a["count"] * k, c), self.b, v.get("byteOffset", 0))
        return r if k == 1 else [r[j:j + k] for j in range(0, len(r), k)]

    def prim(self, q):
        return self.g["meshes"][q["mesh"]]["primitives"]

    def tris(self, qs):
        return sum(self.g["accessors"][p["indices"]]["count"] // 3 for q in qs for p in self.prim(q))


def srgb(c):
    c /= 255
    return 255 * (c * 12.92 if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)


def png(p):
    """Width, height and the alpha channel."""
    d = open(p, "rb").read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n"
    i, w, h, kind, bits, raw = 8, 0, 0, None, 0, b""
    while i < len(d):
        n, t = struct.unpack(">I4s", d[i:i + 8])
        if t == b"IHDR":
            w, h, bits, kind = struct.unpack(">IIBB", d[i + 8:i + 18])
        elif t == b"IDAT":
            raw += d[i + 8:i + 8 + n]
        i += 12 + n
    if kind != 6 or bits != 8:
        return w, h, None
    raw, prev, alpha = zlib.decompress(raw), bytearray(w * 4), []
    for y in range(h):
        f, row = raw[y * (w * 4 + 1)], bytearray(raw[y * (w * 4 + 1) + 1:(y + 1) * (w * 4 + 1)])
        for x in range(w * 4):
            a, b, c = row[x - 4] if x >= 4 else 0, prev[x], prev[x - 4] if x >= 4 else 0
            if f == 1:
                row[x] = (row[x] + a) & 255
            elif f == 2:
                row[x] = (row[x] + b) & 255
            elif f == 3:
                row[x] = (row[x] + (a + b) // 2) & 255
            elif f == 4:
                q = a + b - c
                pa, pb, pc = abs(q - a), abs(q - b), abs(q - c)
                row[x] = (row[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        alpha.append(row[3::4])
        prev = row
    return w, h, alpha


def main():
    names = spec.everything()
    print("1. files, budgets, names")
    have = {os.path.join(spec.MODELS, d, f) for d in ("places", "relics") if os.path.isdir(os.path.join(spec.MODELS, d)) for f in os.listdir(os.path.join(spec.MODELS, d)) if f.endswith(".glb")}
    want = {spec.path(n) for n in names}
    ok(have == want, "%d models, none missing, none left over" % len(want), [os.path.basename(p) for p in have ^ want])
    if want - have:
        return done()
    G = {n: Glb(spec.path(n)) for n in names}
    T = {n: G[n].tris(G[n].drawn) for n in names}
    bad = [(n, T[n], s[1:3]) for n, s in spec.SPEC.items() if not s[1] <= T[n] <= s[2]]
    ok(not bad, "triangles within the contract", bad)
    if spec.LODS:
        bad = [(n, T[n + "_lod"], T[n]) for n in spec.LODS if not .12 <= T[n + "_lod"] / T[n] <= .32]
        ok(not bad, "far models are about a quarter of the near ones (%d)" % len(spec.LODS), bad)
    bad = [n for n, s in spec.SPEC.items() if s[2] > 1500 and n not in spec.LODS + spec.ALONE]
    ok(not bad, "everything above 1.5k has a far model, but for the rooms that are never seen from afar (%s)" % ", ".join(spec.ALONE), bad)
    bad = [(n, m) for n, s in spec.SPEC.items() for m in s[4] if m not in [q["name"] for q in G[n].nodes]]
    ok(not bad, "every named part and point is there", bad)
    bad = [n for n in names if G[n].nodes[G[n].g["scenes"][0]["nodes"][0]]["name"] != n or len(G[n].g["scenes"][0]["nodes"]) != 1]
    ok(not bad, "one root node, named after the file", bad)
    bad = [n for n in names if len({q["name"] for q in G[n].nodes}) != len(G[n].nodes)]
    ok(not bad, "node names unique in each file", bad)

    print("2. meshes")
    bad, red = [], []
    for n in names:
        g = G[n]
        if len(g.g["materials"]) != 1:
            bad.append((n, "materials"))
        for q in g.drawn:
            for p in g.prim(q):
                a = p["attributes"]
                if p.get("material") != 0 or "COLOR_0" not in a or "NORMAL" not in a:
                    bad.append((n, "attributes"))
                    continue
                v, c, no, ix = g.acc(a["POSITION"]), g.acc(a["COLOR_0"]), g.acc(a["NORMAL"]), g.acc(p["indices"])
                if any(not math.isfinite(x) for w in v for x in w) or any(abs(sum(x * x for x in w) - 1) > .01 for w in no):
                    bad.append((n, "numbers"))
                flat = 0
                for i in range(0, len(ix), 3):
                    A, B, C = v[ix[i]], v[ix[i + 1]], v[ix[i + 2]]
                    u, w = [b - a_ for a_, b in zip(A, B)], [b - a_ for a_, b in zip(A, C)]
                    k = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
                    flat += math.sqrt(sum(x * x for x in k)) < 1e-10
                if flat:
                    bad.append((n, "%d empty triangles" % flat))
                for w in c:
                    s = [srgb(x) for x in w[:3]]
                    # the two reds of 04c are for blood and nothing else
                    if any(sum((x - y) ** 2 for x, y in zip(s, z)) < 14 ** 2 for z in ((0x8E, 0x20, 0x2D), (0x48, 0x15, 0x1E))):
                        red.append((n, q["name"], [round(x) for x in s]))
                        break
    ok(not bad, "one material, linear vertex colour with alpha, unit normals, no broken triangles", bad)
    ok(not red, "neither of the two blood reds is used", red)

    if spec.SOLID:
        print("3. collision")
        bad = [n for n in spec.SOLID if n + "-colonly" not in [q["name"] for q in G[n].solid]]
        ok(not bad, "%d places carry <name>-colonly" % len(spec.SOLID), bad)
        bad = []
        for n in names:
            for q in G[n].solid:
                p = G[n].prim(q)[0]
                v, ix, e = G[n].acc(p["attributes"]["POSITION"]), G[n].acc(p["indices"]), {}
                for i in range(0, len(ix), 3):
                    t = ix[i:i + 3]
                    for a, b in ((0, 1), (1, 2), (2, 0)):
                        e[(t[a], t[b])] = e.get((t[a], t[b]), 0) + 1
                if any(e.get((b, a), 0) != k for (a, b), k in e.items()):
                    bad.append((n, q["name"], len(v)))
                if len(ix) // 3 > 900:
                    bad.append((n, "too heavy", len(ix) // 3))
        ok(not bad, "collision meshes are closed and light", bad)

    print("4. manifest and sizes")
    man = json.load(open(spec.MANIFEST))["files"]
    icons = ["icon_" + n for n in spec.RELICS + spec.TOOLS]
    ok(set(man) == set(names) | set(icons), "the manifest lists every file and nothing else", set(man) ^ (set(names) | set(icons)))
    bad = [k for k, e in man.items() if hashlib.sha256(open(os.path.join(spec.ROOT, e["path"]), "rb").read()).hexdigest() != e["sha256"]]
    ok(not bad, "sha256 of all %d files matches" % len(man), bad)
    bad = [k for k, e in man.items() if not all(e.get(q) for q in ("generator", "creator", "licence")) or not os.path.exists(os.path.join(spec.ROOT, e["generator"]))]
    ok(not bad, "provenance complete, generators exist", bad)
    bad = [n for n in names if man[n]["triangles"] != T[n]]
    ok(not bad, "triangle counts match the files", bad)
    bad = [(n, man[n]["size"], s[3]) for n, s in spec.SPEC.items() if s[3] and any(w is not None and not w[0] <= x <= w[1] for x, w in zip(man[n]["size"], s[3]))]
    ok(not bad, "sizes as asked", bad)
    bad = [(n, man[n]["low"][1]) for n in spec.RELICS + spec.TOOLS if not -.012 <= man[n]["low"][1] <= .004 or not .06 <= max(man[n]["size"]) <= .8]
    ok(not bad, "relics and tools stand on the ground and are about life size", bad)

    print("5. icons")
    bad = []
    for n in spec.RELICS + spec.TOOLS:
        w, h, a = png(os.path.join(spec.ICONS, n + ".png"))
        if (w, h) != (256, 256) or a is None:
            bad.append((n, w, h, "no alpha" if a is None else ""))
            continue
        full = sum(x > 128 for r in a for x in r) / 65536
        edge = max(max(a[0]), max(a[-1]), max(r[0] for r in a), max(r[-1] for r in a))
        if edge > 8 or not .10 <= full <= .80:
            bad.append((n, "edge %d cover %.2f" % (edge, full)))
    ok(not bad, "%d icons: 256 px, transparent, nothing cut off, filling 10 to 80 per cent" % len(icons), bad)
    done()


def done():
    print("\n%s: %d failed" % ("FAILED" if FAIL else "PASSED", len(FAIL)))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
