"""Gives the people with a mesh of their own (adopted/<id>/face.json) the face shapes the client moves: `blink` 0 open, 1 both lids shut; `talk` 0 mouth shut, 1 open.
blender -b --python-exit-code 1 -P faces.py -- MODELS/characters/NAME.glb ...

The eyes are painted on one closed skin, so a lid can't slide over an eyeball; instead the lash band goes down to the lower lid, the skin under the brow stretches
after it and the painted eye folds away into the line between. The shape is a function of the place alone, without a jump anywhere: corners that lie on each other
stay on each other and nothing tears. The shapes come to the finished file as sparse accessors, and every corner that was there keeps its values: the face at rest is the old one."""
import glob
import json
import os
import struct
import sys
import numpy as np
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adopted")
KIND = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
MOST = 16000                                     # facets a hero may have (check.py)
CELL = .00025                                    # of the picture of depths


def split(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    m = struct.unpack("<I", b[20 + n:24 + n])[0]
    return json.loads(b[20:20 + n]), b[28 + n:28 + n + m]


def values(g, b, i):
    a = g["accessors"][i]
    v, t, w = g["bufferViews"][a["bufferView"]], np.dtype(KIND[a["componentType"]]), WIDE[a["type"]]
    o, s = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0) or t.itemsize * w
    return np.ndarray((a["count"], w), t, b, o, (s, t.itemsize)).copy()


def head_of(name):
    """The head as it came, its corners in metres of the finished figure, and the scale."""
    folder = os.path.join(HERE, name)
    g, b = split(glob.glob(os.path.join(folder, "*.glb"))[0])
    fit = json.load(open(os.path.join(folder, "fit.json")))
    m = json.load(open(glob.glob(os.path.join(folder, "*_joints.json"))[0]))
    k = fit["stand"] / m.get("height_without_pompom", m.get("height"))
    off = np.array([0, 0, m["joints"]["hip_l"][2] * k])
    P, F, at = [], [], 0
    for n in g["nodes"]:
        if "mesh" in n and n["name"].split(".")[0] == "head":
            for q in g["meshes"][n["mesh"]]["primitives"]:
                p = values(g, b, q["attributes"]["POSITION"]).astype(float)
                P.append(p), F.append(values(g, b, q["indices"]).reshape(-1, 3).astype(int) + at)
                at += len(p)
    return np.concatenate(P) * k - off, np.concatenate(F), k, off


def depths(P, F, x0, x1, y0, y1):
    """What one sees from the front: the z nearest to the eye for every cell."""
    w, h = int((x1 - x0) / CELL) + 1, int((y1 - y0) / CELL) + 1
    Z = np.full((h, w), -9.0)
    T = P[F]
    T = T[(T[..., 0].max(1) > x0) & (T[..., 0].min(1) < x1) & (T[..., 1].max(1) > y0) & (T[..., 1].min(1) < y1) & (T[..., 2].max(1) > 0)]
    for A, B, C in T:
        lo, hi = np.floor((np.minimum(np.minimum(A, B), C)[:2] - [x0, y0]) / CELL).astype(int), np.ceil((np.maximum(np.maximum(A, B), C)[:2] - [x0, y0]) / CELL).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, [w - 1, h - 1])
        det = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0])
        if abs(det) < 1e-12 or np.any(hi < lo):
            continue
        X, Y = np.meshgrid(x0 + np.arange(lo[0], hi[0] + 1) * CELL, y0 + np.arange(lo[1], hi[1] + 1) * CELL)
        u = ((X - A[0]) * (C[1] - A[1]) - (Y - A[1]) * (C[0] - A[0])) / det
        v = ((B[0] - A[0]) * (Y - A[1]) - (B[1] - A[1]) * (X - A[0])) / det
        z = np.where((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6), A[2] + u * (B[2] - A[2]) + v * (C[2] - A[2]), -9)
        S = Z[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
        np.maximum(S, z, S)
    return Z


def seen(Z, x0, y0, x, y):
    i, j = np.clip(((y - y0) / CELL).round().astype(int), 0, Z.shape[0] - 1), np.clip(((x - x0) / CELL).round().astype(int), 0, Z.shape[1] - 1)
    return Z[i, j]


def smooth(Z, r):
    """The picture of depths without its steps: the lash band stands a millimetre off the skin, and a lid must not follow that wall."""
    n = int(3 * r / CELL)
    w = np.exp(-.5 * (np.arange(-n, n + 1) * CELL / r) ** 2)
    on = (Z > -1).astype(float)
    A, B = np.where(on > 0, Z, 0), on
    for ax in (0, 1):
        A, B = (np.apply_along_axis(lambda q: np.convolve(np.pad(q, n), w, "valid"), ax, q) for q in (A, B))
    return np.where(B > 1e-3, A / np.maximum(B, 1e-9), -9)


def blink(P, N, head, F, face, k, off):
    """How far every corner of P goes when the lids shut, and how its normal turns."""
    D, T = np.zeros_like(P), np.zeros_like(P)
    for e in ("eye_l", "eye_r"):
        lid, top = (np.array(face[e][a]) * k - off[:2] for a in ("lid", "lash_top"))
        x0, x1 = max(lid[0, 0], top[0, 0]), min(lid[-1, 0], top[-1, 0])
        gap, lash, end, over = face["gap"] * k, face["lash"] * k, face.get("end", .003) * k, face.get("over", .0015) * k
        X0, Y0 = x0 - .02, lid[:, 1].min() - .03
        Z = smooth(depths(head, F, X0, x1 + .02, Y0, top[:, 1].max() + gap + .02), .0025 * k)
        x, y = P[:, 0], P[:, 1]
        lo, hi = np.interp(x, lid[:, 0], lid[:, 1]), np.interp(x, top[:, 0], top[:, 1])
        L = np.maximum(hi - lash, lo)                    # the under edge of the lashes
        q = np.clip(np.minimum(x - x0, x1 - x) / end + 1, 0, 1)
        q = q * q * (3 - 2 * q)                          # past the corners of the eye it dies away
        size = np.clip((L - lo) / (.004 * k), 0, 1)
        over = over * size                               # the lashes lap over the lower lid
        shut = lo + face.get("rise", .15) * (L - lo)     # where the two lids meet
        drop, rise = L - shut + over, shut - lo
        soft = .010 * k
        eye, band, above = (y >= lo) & (y < L), (y >= L) & (y < hi), (y >= hi) & (y < hi + gap)
        u = np.clip((hi + gap - y) / gap, 0, 1)
        t = np.where(y < lo, rise * np.clip((y - lo + soft) / soft, 0, 1) ** 2, 0)
        t = np.where(eye, shut - over * (y - lo) / np.maximum(L - lo, 1e-6) - y, t)
        t = np.where(band, -drop, np.where(above, -drop * u, t)) * q
        front = seen(Z, X0, Y0, x, y)
        on = (q > 0) & (np.abs(t) > 1e-6) & (front > -1) & (P[:, 2] > front - .012 * k)
        lift = np.where(band, .0012, np.where(above, .0012 * u, np.where(eye, -.0012, 0))) * k * size * q
        to = seen(Z, X0, Y0, x, y + t)
        D[on, 1] += t[on]
        D[on, 2] += (np.where(to > -1, to - front, 0) + lift)[on]
        h = .001
        n = np.stack([seen(Z, X0, Y0, x - h, y + t) - seen(Z, X0, Y0, x + h, y + t), seen(Z, X0, Y0, x, y + t - h) - seen(Z, X0, Y0, x, y + t + h), np.full(len(x), 2 * h)], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        w = (np.clip(np.abs(t) / (.003 * k), 0, 1) * on)[:, None]     # a lid is round, whatever facets it is stretched from
        m = N * (1 - w) + n * w
        T += (m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9) - N) * on[:, None]
    return D, T


def buried(P, I, rigid, count):
    """`count` facets nobody can see: from three corners and the middle of each, every way out ends within 8 cm at another part. Only among those that hang on the
    trunk, so no pose brings them out. The most deeply buried first."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(p) for p in P], I.tolist())
    n = np.arange(160) + .5
    a, h = np.pi * (1 + 5 ** .5) * n, 1 - n / 80
    R = np.stack([np.cos(a) * np.sqrt(1 - h * h), np.sin(a) * np.sqrt(1 - h * h), h], 1)
    out = []
    for t in np.nonzero(rigid[I].all(1))[0]:
        A = P[I[t]]
        f = np.cross(A[1] - A[0], A[2] - A[0])
        if np.linalg.norm(f) < 1e-12:
            continue
        f /= np.linalg.norm(f)
        far = 0
        for w in ((1 / 3, 1 / 3, 1 / 3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)):
            for r in R[R @ f > .02]:
                far = max(far, tree.ray_cast(Vector(w @ A + f * 2e-4), Vector(r), 1)[3] or 9)
            if far > .08:
                break
        else:
            out.append((far, t))
    assert len(out) >= count, "only %d buried facets, %d wanted" % (len(out), count)
    return [t for _, t in sorted(out)[:count]]


def cut(g, b, p, face, k, off, own):
    """Parts the skin along the crease of the mouth and hangs a dark strip between the two edges. Shut, the edges lie on each other and the strip has no area at all, so
    nothing of it is seen; the corners that were there keep their place, their number and every value. Gives back the file and the two edges as (upper, lower) corners."""
    m = face["mouth"]
    line = np.array(m["line"]) * k - off[:2]
    A = {a: values(g, b, i) for a, i in p["attributes"].items()}
    P, I = A["POSITION"].astype(float), values(g, b, p["indices"]).reshape(-1, 3).astype(int)
    _, weld = np.unique(np.round(P * 1e5).astype(int), axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    Q = np.zeros((weld.max() + 1, 3))
    Q[weld] = P
    near = lambda q: np.abs(q[..., 1] - np.interp(q[..., 0], line[:, 0], line[:, 1]))
    T = I[own[I].all(1)]
    T = T[(P[T][:, :, 2] > 0).all(1) & (near(P[T]).min(1) < .006 * k)]
    ways = {}
    for t in weld[T]:
        for i, j in ((0, 1), (1, 2), (2, 0)):
            ways.setdefault(t[i], set()).add(t[j]), ways.setdefault(t[j], set()).add(t[i])
    ends = [min(ways, key=lambda v: np.linalg.norm(Q[v, :2] - e)) for e in (line[0], line[-1])]
    best, back, todo = {ends[0]: 0.0}, {}, {ends[0]}
    while todo:                                      # the way along the crease: the edges that lie on the painted line
        v = min(todo, key=best.get)
        todo.discard(v)
        for u in (u for u in ways[v] if Q[u, 0] > Q[v, 0]):
            mid = (Q[u] + Q[v]) / 2
            c = best[v] + np.linalg.norm(Q[u] - Q[v]) * (1 + ((near(Q[u]) + near(mid)) / (.0006 * k)) ** 2)
            if c < best.get(u, 1e9):
                best[u], back[u] = c, v
                todo.add(u)
    way = [ends[1]]
    while way[-1] != ends[0]:
        way.append(back[way[-1]])
    way = way[::-1]
    R = Q[way]
    inner = set(way[1:-1])
    twin, extra = {}, []
    I = I.copy()
    face_ = own[I].all(1) & np.array([any(v in inner for v in t) for t in weld[I]])
    for t in np.nonzero(face_)[0]:
        c = P[I[t]].mean(0)
        if c[1] < np.interp(c[0], R[:, 0], R[:, 1]):
            for j in range(3):
                v = I[t, j]
                if weld[v] in inner:
                    if v not in twin:
                        twin[v] = len(P) + len(extra)
                        extra.append(v)
                    I[t, j] = twin[v]
    first = {}
    for v in np.nonzero(own)[0]:
        first.setdefault(weld[v], v)
    n0 = len(P) + len(extra)
    strip, tri = [], []
    up, low = {}, {}
    for v in way:
        up[v] = n0 + len(strip)
        strip.append(first[v])
        low[v] = up[v]
        if v in inner:
            low[v] = n0 + len(strip)
            strip.append(first[v])
    for v, u in zip(way, way[1:]):
        for t in ((up[v], low[v], low[u]), (up[v], low[u], up[u])):
            if len(set(t)) == 3:
                tri.append(t)
    im = m["dark"]
    for a in A:
        A[a] = np.concatenate([A[a], A[a][extra], A[a][strip]])
    A["TEXCOORD_0"][n0:] = im
    A["NORMAL"][n0:] = [0, -.8, .6]
    over = len(I) + len(tri) - MOST
    if over > 0:
        trunk = [i for i, j in enumerate(g["skins"][0]["joints"]) if g["nodes"][j]["name"] in ("spine", "chest")]
        w = (A["WEIGHTS_0"] * np.isin(A["JOINTS_0"], trunk)).sum(1)
        I = np.delete(I, buried(A["POSITION"].astype(float), I, w > .9, over), 0)
    I = np.concatenate([I, np.array(tri)])
    new = {g["accessors"][p["attributes"][a]]["bufferView"]: v.tobytes() for a, v in A.items()}
    new[g["accessors"][p["indices"]]["bufferView"]] = I.reshape(-1).astype("<u2" if len(A["POSITION"]) < 65536 else "<u4").tobytes()
    assert g["accessors"][p["indices"]]["componentType"] == 5123 and len(A["POSITION"]) < 65536
    out = bytearray()
    for i, v in enumerate(g["bufferViews"]):
        o = v.get("byteOffset", 0)
        d = new.get(i, b[o:o + v["byteLength"]])
        while len(out) % 4:
            out.append(0)
        v["byteOffset"], v["byteLength"] = len(out), len(d)
        out.extend(d)
    for i in p["attributes"].values():
        g["accessors"][i]["count"] = len(A["POSITION"])
    g["accessors"][p["indices"]]["count"] = I.size
    stay = np.isin(np.arange(len(A["POSITION"])), [v for v in np.nonzero(own)[0] if weld[v] in inner] + [up[v] for v in way])
    drop = np.isin(np.arange(len(A["POSITION"])), list(twin.values()) + [low[v] for v in inner])
    return bytes(out), np.concatenate([own, own[extra], own[strip]]), R[:, :2], stay, drop, (len(tri), max(over, 0))


def talk(P, N, face, k, off, edges=None, skin=True):
    """The jaw goes down and a little back: the crease between the lips opens, the chin follows, the neck and the cheeks take up the rest."""
    m = face["mouth"]
    line, chin = np.array(m["line"]) * k - off[:2] if edges is None else edges[0], np.array(m["chin"]) * k - off
    x, y, z = P.T
    a, b = line[0, 0], line[-1, 0]
    c, half = (a + b) / 2, (b - a) / 2
    s = np.interp(x, line[:, 0], line[:, 1]) - y            # how far under the mouth
    over = s <= np.where(skin, 1e-4, m.get("beard", 0) * k)
    over &= True if edges is None else ~edges[2]
    s = s - np.where(skin, 0, m.get("beard", 0) * k)                       # the moustache hangs lower than the lip behind it
    s = s + .0005 * k if edges is None else np.where(edges[1], -1, np.where(edges[2], np.maximum(s, 1e-5), np.where(s < 1e-5, -1, s)))
    ease = lambda v, lo, hi: (lambda q: q * q * (3 - 2 * q))(np.clip((v - lo) / (hi - lo), 0, 1))
    lip = np.clip(1 - ((x - c) / half) ** 2, 0, 1) ** .75
    jaw = m.get("jaw", .7) * (1 - ease(np.abs(x - c), .012 * k, m.get("wide", .058) * k))
    q = ease(s, .002 * k, .024 * k)
    w = np.where(s > 0, lip * (1 - q) + jaw * q, 0) * ease(z, chin[2] - .055 * k, chin[2] - .015 * k)
    D = np.zeros_like(P)
    D[:, 1], D[:, 2] = -m["open"] * k * w, -m["open"] * k * w * .25
    if "upper" in m:                                 # and the moustache goes up a little, most in the middle, with nothing left of it at the nose
        D[:, 1] += np.where(over, m["upper"] * k * lip * (1 - ease(-s, .004 * k, .028 * k)) * ease(z, chin[2] - .055 * k, chin[2] - .015 * k), 0)
    if edges is not None:                            # the edges the scan left ragged run along the painted line when they part
        rag = edges[1] | edges[2]
        D[rag, 1] += ((np.interp(x, *(np.array(m["line"]) * k - off[:2]).T) - y) * np.clip(2 * lip, 0, 1))[rag]
    elif "beard" not in m:                         # a mouth painted as one dark field: its lower edge only goes a little in
        crease = (s > 0) & (s < .0017 * k)
        D[crease, 2] -= .002 * k * lip[crease]
    return D, np.zeros_like(P)


def append(g, b, shapes, count):
    b = bytearray(b)

    def view(data):
        while len(b) % 4:
            b.append(0)
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=len(data)))
        b.extend(data)
        return len(g["bufferViews"]) - 1
    out = []
    for name, D, N in shapes:
        i = np.nonzero(np.any(D != 0, 1) | (np.abs(N) > 1e-5).any(1))[0]
        where = view(i.astype("<u4").tobytes())
        t = {}
        for key, V in (("POSITION", D), ("NORMAL", N)):
            v = V[i].astype("<f4")
            full = np.vstack([v, np.zeros((1, 3), "<f4")])
            g["accessors"].append(dict(componentType=5126, count=count, type="VEC3", min=[float(a) for a in full.min(0)], max=[float(a) for a in full.max(0)],
                                       sparse=dict(count=len(i), indices=dict(bufferView=where, componentType=5125), values=dict(bufferView=view(v.tobytes())))))
            t[key] = len(g["accessors"]) - 1
        out.append(t)
    while len(b) % 4:
        b.append(0)
    g["buffers"][0]["byteLength"] = len(b)
    return out, bytes(b)


def give(path):
    name = os.path.basename(path)[:-4]
    f = os.path.join(HERE, name, "face.json")
    if not os.path.exists(f):
        return
    g, b = split(path)
    m = next(q for q in g["meshes"] if q.get("name") == "Body")
    p = m["primitives"][0]
    if p.get("targets"):
        return                                   # has them already
    face = json.load(open(f))
    head, F, k, off = head_of(name)
    P, N = values(g, b, p["attributes"]["POSITION"]).astype(float), values(g, b, p["attributes"]["NORMAL"]).astype(float)
    known = {tuple(q) for q in np.round(head * 5000).astype(int)}
    near = [tuple(np.add(q, d)) for q in known for d in np.ndindex(3, 3, 3)]
    known = {(a - 1, c - 1, d - 1) for a, c, d in near}
    own = np.array([tuple(q) in known for q in np.round(P * 5000).astype(int)])          # hair that hangs before an eye stays where it is
    assert own.sum() > 500, "%s: the head was not found again (%d corners)" % (name, own.sum())
    edges = None
    if "dark" in face.get("mouth", {}):
        b, own, *edges, more = cut(g, b, p, face, k, off, own)
        P, N = (values(g, b, p["attributes"][a]).astype(float) for a in ("POSITION", "NORMAL"))
        print("mouth  %-9s %d facets more, %d buried ones gone" % (name, *more))
    shapes = []
    if "eye_l" in face:
        D, T = blink(P, N, head, F, face, k, off)
        shapes.append(("blink", D * own[:, None], T * own[:, None]))
    if "mouth" in face:
        D, T = talk(P, N, face, k, off, edges, own)
        if "beard" in face["mouth"]:               # the jaw takes the beard along
            head_ = [g["nodes"][j]["name"] for j in g["skins"][0]["joints"]].index("head")
            own = (values(g, b, p["attributes"]["WEIGHTS_0"]) * (values(g, b, p["attributes"]["JOINTS_0"]) == head_)).sum(1)
        shapes.append(("talk", D * own[:, None], T * own[:, None]))
    p["targets"], b = append(g, b, shapes, len(P))
    m["extras"] = dict(m.get("extras") or {}, targetNames=[s[0] for s in shapes])
    m["weights"] = [0.0] * len(shapes)
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(b), b"BIN\0") + b)
    print("shapes %-9s %s" % (name, " ".join("%s: %d corners, %.1f mm" % (n, (D != 0).any(1).sum(), 1000 * np.linalg.norm(D, axis=1).max()) for n, D, _ in shapes)))


if __name__ == "__main__":
    for path in sys.argv[sys.argv.index("--") + 1:]:
        give(path)
