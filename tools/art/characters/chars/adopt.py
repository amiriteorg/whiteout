"""Puts a finished, textured mesh on our skeleton, with our clips.

In: the folder adopted/NAME of a hero. In it one .glb, a figure in an A-pose cut into named pieces (body, head, hair, hat, hands, coat_l, coat_r,
coat_back, scarf_front, scarf_back, cape, braid, beard, sash_l, sash_r; a piece that is not there is skipped) with one colour texture; one
*_joints.json, the joints as whoever cut the mesh measured them; and fit.json, which says what that leaves open: how tall they stand in the game
(stand, without what sits on top of the cap), where hair, cape and the catch are. Everything in metres of the mesh. And the hero's way of moving and
what hangs on them, in code below. Out: (rig, figure, st) like every person of heroes.py: same bones, sockets, clips and file name.

The mesh is bound where it stands, the weights are smoothed along its own surface, and then it is turned into our rest pose with those same weights:
by angle, not by matrix, so a shoulder that is turned keeps its girth. What the hero carries is built by us, in vertex colours, and hangs on the
finished figure; it reads one white spot of the texture."""
import glob
import json
import math
import os
import struct
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from soften import rounded
from . import xf, folk, form, others, cloth, soft, wander, clearance
from .form import sh
from .parts import *
from .players import dims
from .rig import Human
from .trail import name as bone_name

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adopted")
CLOTH = ("coat_l", "coat_r", "coat_back", "sash_l", "sash_r")
PIECES = CLOTH + ("body", "head", "hair", "hands", "scarf_front", "scarf_back", "cape", "braid", "hat", "beard")
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


# ------------------------------------------------------------------ the file
def read(path):
    """[(piece, corners' places (n,3), triangles, uv)], (picture bytes, mime type). Places in the scene, as glTF has them."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    raw = b[28 + n:]
    odd = set(g.get("extensionsRequired", ())) - {"KHR_mesh_quantization", "KHR_texture_transform"}
    assert not odd, "%s: decode %s first" % (path, sorted(odd))

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, k = np.dtype(CT[a["componentType"]]), NC[a["type"]]
        at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", t.itemsize * k)
        x = np.stack([np.frombuffer(raw, t, k, at + j * step) for j in range(a["count"])]) if step != t.itemsize * k else np.frombuffer(raw, t, a["count"] * k, at).reshape(-1, k)
        return x / float(np.iinfo(t).max) if a.get("normalized") else x.astype(float)

    def local(q):
        if "matrix" in q:
            return np.array(q["matrix"], float).reshape(4, 4).T
        m = np.eye(4)
        x, y, z, w = q.get("rotation", (0, 0, 0, 1))
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(q.get("scale", (1, 1, 1)), float)
        m[:3, 3] = q.get("translation", (0, 0, 0))
        return m
    out = []

    def walk(i, M):
        q = g["nodes"][i]
        M = M @ local(q)
        if "mesh" in q:
            nm = q["name"].lower().split(".")[0]
            assert nm in PIECES, "%s: piece %s is none of %s" % (path, q["name"], " ".join(PIECES))
            for pr in g["meshes"][q["mesh"]]["primitives"]:
                at = pr["attributes"]
                p = acc(at["POSITION"]) @ M[:3, :3].T + M[:3, 3]
                ix = (acc(pr["indices"]).astype(int).reshape(-1) if "indices" in pr else np.arange(len(p))).reshape(-1, 3)
                out.append((nm, p, ix[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else ix, acc(at["TEXCOORD_0"])))
        for c in q.get("children", ()):
            walk(c, M)
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    pics = {g["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"] for m in g["materials"]}
    assert len(pics) == 1, "%s: %d colour textures, want one" % (path, len(pics))
    im = g["images"][pics.pop()]
    v = g["bufferViews"][im["bufferView"]]
    return out, (raw[v.get("byteOffset", 0):][:v["byteLength"]], im["mimeType"])


PLAIN = {"height", "stand", "scale", "arms_at", "toes_out", "toes_left", "hair_front", "jaw", "slim", "coat_leg", "smooth", "hand_in", "hand_s", "cape_arm", "cape_side", "thumb_grown", "fingers", "shirt", "picture", "clean"}          # angles, shares and what is not measured on the mesh


def measures(folder):
    """What was measured on the mesh, *_joints.json put in our words and fit.json over it, in metres of the game."""
    js = {}
    for f in glob.glob(os.path.join(folder, "*_joints.json")):
        m = json.load(open(f))
        j = m["joints"]
        js = dict(joints=dict({a: j[a + "_l"] for a in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")}, knuckle=j["knuckles_l"], fingertip=j["finger_tips_l"], neck=j["neck_base"], head=j["head_base"]),
                  thumb=[j["thumb_base_l"], j["thumb_tip_l"]], sole=[j[a + "_l"][2] for a in ("heel", "ball", "toe")], belt=m["belt"]["bottom"], hem=m["coat_hem"], crotch=m["trouser_crotch"], chin=j["chin"],
                  height=m.get("height_without_pompom", m.get("height")))
    js.update(json.load(open(os.path.join(folder, "fit.json"))))
    k = js["scale"] = js["stand"] / js["height"]

    def grown(v):
        return {a: grown(x) for a, x in v.items()} if isinstance(v, dict) else [grown(x) for x in v] if isinstance(v, list) else v * k
    return {a: v if a in PLAIN else grown(v) for a, v in js.items()}


def mouth(folder):
    """Height and depth of the lips, from the face that faces.py moves."""
    p = os.path.join(folder, "face.json")
    if not os.path.exists(p):
        return None
    m = json.load(open(p))["mouth"]
    return float(np.mean([y for _, y in m["line"]])), m["chin"][2] + .012


def white_spot(pic, uv, tri, side=2048):
    """Paints a white square where no triangle of the figure looks at the picture; what we build ourselves is coloured by its corners and reads that.
    Returns (picture bytes, mime type, uv of the spot)."""
    import bpy
    import tempfile
    n = 128
    used = np.zeros((n + 1, n + 1), bool)
    T = uv[tri]
    for a in np.linspace(0, 1, 13):
        for b in np.linspace(0, 1 - a, max(2, int(13 * (1 - a)))):
            q = np.clip(((T[:, 0] * (1 - a - b) + T[:, 1] * a + T[:, 2] * b) * n).astype(int), 0, n - 1)
            used[q[:, 1], q[:, 0]] = True
    spot = next(((i, j) for i in range(1, n - 2) for j in range(1, n - 2) if not used[i - 1:i + 3, j - 1:j + 3].any()), None)
    assert spot, "no free place in the texture for the white spot"
    d = tempfile.mkdtemp()
    f = os.path.join(d, "a.jpg" if "jpeg" in pic[1] else "a.png")
    open(f, "wb").write(pic[0])
    im = bpy.data.images.load(f)
    w, h = im.size
    if max(w, h) > side:
        im.scale(side, side)
        w = h = side
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    i, j = spot
    px[h - (i + 2) * h // n:h - i * h // n, j * w // n:(j + 2) * w // n] = 1.0          # Blender counts rows from below, glTF from above
    im.pixels.foreach_set(px.reshape(-1))
    im.update()
    r = bpy.context.scene.render.image_settings
    r.file_format, r.quality, r.color_mode = "JPEG", 90, "RGB"
    o = os.path.join(d, "b.jpg")
    im.file_format = "JPEG"
    im.save(filepath=o, quality=90)
    data = open(o, "rb").read()
    bpy.data.images.remove(im)
    return data, "image/jpeg", np.array([(j + 1) / n, (i + 1) / n])


# ------------------------------------------------------------------ the figure
class Figure(Sculpt):
    """The adopted body first, then whatever we hang on it. Everything that asks where cloth and limbs are sees one mesh; the body is neither painted nor
    shaded by us: white corners, its own picture."""
    people = soft = True

    def adopt(self, V, W, F, uv, pic):
        """V, W: places and weights; F, uv: triangles and the uv of their corners (n,3,2)."""
        self.add_v(V, W)
        for f in F:
            self.add_f([int(i) for i in f], np.ones(3))
        self.nv, self.nf, self.body_uv, self.image = len(V), len(F), uv, pic

    def _own(self):
        o = Sculpt()
        o.people = o.soft = True
        o.v, o.w, o.f, o._sg, o.over = self.v, self.w, self.f[self.nf:], self._sg, [f for f in self.f if not f[2][0] > 0]
        return o

    def finish(self, **k):
        if len(self.f) > self.nf:
            self.f = self.f[:self.nf] + self._own().finish(**k).f
        return self

    def bake(self, **k):
        F = np.array([f[0] for f in self.f[:self.nf]])
        key = np.concatenate([F.reshape(-1, 1).astype(float), np.round(self.body_uv.reshape(-1, 2), 6)], 1)
        _, first, at = np.unique(key, axis=0, return_index=True, return_inverse=True)
        src = F.reshape(-1)[first]
        tri = at.reshape(-1, 3)
        p = np.array(self.v)[src]
        w = [self.w[i] for i in src]
        c = np.ones((len(p), 4))
        uv = self.body_uv.reshape(-1, 2)[first]
        n = rounded(p, tri.reshape(-1))
        if len(self.f) > self.nf:
            q = self._own().bake()
            tri = np.concatenate([tri, q[3] + len(p)])
            p, n, c, w = np.concatenate([p, q[0]]), np.concatenate([n, q[1]]), np.concatenate([c, q[2]]), w + list(q[4])
            uv = np.concatenate([uv, np.tile(self.image[2], (len(q[0]), 1))])
        self.uv = uv
        return p, n, c, tri, w


# ------------------------------------------------------------------ binding
def _turned(P, o, a, b, k):
    """The places P turned about o by the share k (n,) of the turn that brings direction a to b."""
    a, b = xf.unit(a), xf.unit(b)
    v = np.cross(a, b)
    s = np.linalg.norm(v)
    if s < 1e-6:
        return P
    R = xf.axis(v / s, np.degrees(math.atan2(s, a @ b)) * k)
    return o + np.einsum("nij,nj->ni", R, P - o)


def _off(P, a, b):
    """For every place: how far along a-b (0 to 1), the vector from the line to it, its length."""
    d = b - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    v = P - a - t[:, None] * d
    return t, v, np.linalg.norm(v, axis=1)


def smooth(W, F, held, rounds, amount=.6):
    """Weights run on over the surface: every corner goes some of the way to the mean of its neighbours. held: corners that keep what they have."""
    n = len(W)
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    deg = np.bincount(E.reshape(-1), minlength=n).astype(float)
    k = np.where(held | (deg == 0), 0, amount)[:, None]
    for _ in range(rounds):
        s = np.zeros_like(W)
        np.add.at(s, E[:, 0], W[E[:, 1]])
        np.add.at(s, E[:, 1], W[E[:, 0]])
        W = W * (1 - k) + s / np.maximum(deg, 1)[:, None] * k
    return W


def part(P, F, uv, piece, a, b):
    """Opens the seam where facets of the pieces a and b hang together, and closes both sides with a lid: hair that lies on a collar must be able to leave it."""
    A, B_ = np.isin(piece, a), np.isin(piece, b)
    both = np.intersect1d(F[A], F[B_])
    if not len(both):
        return P, F, uv, piece
    new = np.full(len(P), -1)
    new[both] = np.arange(len(both)) + len(P)
    P = np.concatenate([P, P[both]])
    F = F.copy()
    F[A] = np.where(new[F[A]] >= 0, new[F[A]], F[A])
    pair = {int(new[i]): int(i) for i in both}
    way = {}
    edges = {(int(f[j]), int(f[(j + 1) % 3])) for f in F[A] for j in range(3)}
    for i, j in edges:          # open edges of a that b had as well
        if i in pair and j in pair and (j, i) not in edges:
            way.setdefault(j, []).append(i)
    lids = []
    while way:
        i = next(iter(way))
        ring = [i]
        while ring[-1] in way:
            nx = way[ring[-1]].pop()
            if not way[ring[-1]]:
                del way[ring[-1]]
            if nx == i:
                break
            ring.append(nx)
        if len(ring) > 2:
            lids.append(ring)
    nf, nu, npc = [F], [uv], [piece]
    for ring in lids:
        for r, q in ((ring, a[0]), ([pair[i] for i in ring][::-1], b[0])):
            c = len(P)
            P = np.concatenate([P, P[r].mean(0)[None]])
            t = uv[np.isin(piece, a if q == a[0] else b)[:len(uv)] & np.isin(F[:len(uv)], r).any(1)]          # the colour of the facets round it
            t = t.mean(1)[np.argmax(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, None], axis=1))]
            for j in range(len(r)):
                k = (j + 1) % len(r)
                nf.append(np.array([[c, r[j], r[k]]])), nu.append(np.array([[t, t, t]])), npc.append(np.array([q]))
    return P, np.concatenate(nf), np.concatenate(nu), np.concatenate(npc)


def unseen(P, F, still, rays=64):
    """Which facets of what never moves against each other (still: per corner) can't be seen from anywhere: the crown under a cap, the skull under hair."""
    ix = np.nonzero(np.all(still[F], 1))[0]
    lost = np.zeros(len(F), bool)
    if not len(ix):
        return lost
    tree = BVHTree.FromPolygons(P.tolist(), F[ix].tolist())
    k = np.arange(rays) + .5
    up, a = np.sqrt(1 - k / rays), np.pi * (1 + 5 ** .5) * k
    D = np.stack([np.sqrt(k / rays) * np.cos(a), np.sqrt(k / rays) * np.sin(a), up], 1)
    for i in ix:
        A, B, C = P[F[i]]
        n = np.cross(B - A, C - A)
        if np.linalg.norm(n) < 1e-10:
            continue
        n = xf.unit(n)
        u = xf.unit(np.cross(n, [1, 0, 0] if abs(n[0]) < .8 else [0, 1, 0]))
        M = np.stack([u, np.cross(n, u), n], 1)
        lost[i] = all(tree.ray_cast(Vector(q + n * 5e-4), Vector(M @ e), .6)[0] is not None for q in ((A + B + C) / 3, A * .8 + B * .1 + C * .1, B * .8 + A * .1 + C * .1, C * .8 + A * .1 + B * .1) for e in D)
    return lost


def lined_anew(P, F, uv, piece, cz, th, belt, low=0.0):
    """The coat's lining was cut into other facets than the cloth, and where the two bend it comes through. So it is taken out, and the cloth's own facets come
    again on the inside, th further in and sewn on along every edge, in the lining's colours; what hangs lower than low, an under-robe,
    has its own colour on both sides. Returns also the pairs (new corners, the corners they copy)."""
    on = np.isin(piece, CLOTH)
    n = xf.unit(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]))
    mid = P[F].mean(1)
    away = (xf.unit((mid - [0, 0, cz]) * [1, 0, 1]) * n).sum(1)
    inner = on & (away < -.25)
    cloth = on & ~inner
    e = np.sort(np.concatenate([F[cloth][:, [0, 1]], F[cloth][:, [1, 2]], F[cloth][:, [2, 0]]]), 1)
    e, c = np.unique(e, axis=0, return_counts=True)
    edge = np.unique(e[c == 1])
    face = cloth & (away > .25)          # the rim keeps the thickness it has
    use = np.setdiff1d(np.unique(F[face]), edge)
    N = np.zeros_like(P)
    for j in range(3):
        np.add.at(N, F[face][:, j], n[face])
    new = np.arange(len(P))
    new[use] = len(P) + np.arange(len(use))
    Q = P[use] - xf.unit(N[use] * [1, .3, 1]) * th * xf.sm(belt + .01, belt - .05, P[use][:, 1])[:, None]
    tree = BVHTree.FromPolygons(P.tolist(), F[inner].tolist())
    own = np.nonzero(inner)[0]
    t = np.array([uv[own[tree.find_nearest(Vector(m))[2]]].mean(0) for m in mid[face]])
    own_ = P[F[face]][..., 1].min(1) < low
    t[own_] = uv[face][own_].mean(1)
    G = new[F[face]][:, ::-1]
    P, F = np.concatenate([P, Q]), np.concatenate([F[~inner], G])
    left = np.unique(F)          # the old lining's own corners go
    at = np.full(len(P), -1)
    at[left] = np.arange(len(left))
    return P[left], at[F], np.concatenate([uv[~inner], np.repeat(t[:, None], 3, 1)]), np.concatenate([piece[~inner], piece[face]]), (at[new[use]], at[use])


def wiped(P, F, uv, piece, pic, near=.045):
    """The picture of the cloth under a braid still has the braid's shadow and scraps of its colour. Such facets take the plain colour of the nearest clean one like them."""
    import bpy
    import tempfile
    f = os.path.join(tempfile.mkdtemp(), "a.jpg" if "jpeg" in pic[1] else "a.png")
    open(f, "wb").write(pic[0])
    im = bpy.data.images.load(f)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    bpy.data.images.remove(im)
    B = np.array([(a, b, 1 - a - b) for a in np.linspace(.08, .84, 5) for b in np.linspace(.08, .92 - a, 4)])
    T = np.einsum("kj,njc->nkc", B, uv)
    C = px[np.clip(((1 - T[..., 1]) * h).astype(int), 0, h - 1), np.clip((T[..., 0] * w).astype(int), 0, w - 1), :3]
    mean, off = np.median(C, 1), np.abs(C - np.median(C, 1)[:, None]).max((1, 2))
    mid = P[F].mean(1)
    n = xf.unit(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]))
    tree = BVHTree.FromPolygons(P.tolist(), F[piece == "braid"].tolist())
    d = np.array([min(tree.find_nearest(Vector(p))[3] for p in np.vstack([m, P[f_]])) if q in CLOTH + ("body", "cape", "scarf_front") else 9.0 for m, f_, q in zip(mid, F, piece)])
    uv = uv.copy()
    for i in np.nonzero(d < near)[0]:
        ok = np.nonzero((piece == piece[i]) & (d >= near) & (off < .10) & (n @ n[i] > .5) & (np.abs(mid[:, 1] - mid[i, 1]) < .16))[0]
        ok = ok[np.argsort(np.linalg.norm(mid[ok] - mid[i], axis=1))[:10]]
        if len(ok):
            j = ok[np.argmin(np.abs(mean[ok] - (mean[i] if piece[i] == "body" else np.median(mean[ok], 0))).max(1))]          # the body has a belt and a coat front to choose from
            if max(np.abs(mean[j] - mean[i]).max(), off[i]) > .07:
                uv[i] = uv[j].mean(0)
    return uv


def grown(M, F, side, on, a, b, tip):
    """The corners of the thumb a-b on each hand: from its tip along the surface, as far up as one gets without coming to the fingertips."""
    d, out = xf.unit(b - a), np.zeros(len(M), bool)
    h = (M - a) @ d
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    for s in (1, -1):
        mine = on & (side == s)
        i0, i1 = (np.where(mine, np.linalg.norm(M - q, axis=1), 9).argmin() for q in (b, tip))
        for low in np.linspace(.0, .9, 46) * np.linalg.norm(b - a):
            may = mine & (h > low)
            e = E[may[E].all(1)]
            got = np.zeros(len(M), bool)
            got[i0] = True
            while True:
                n = got.sum()
                got[e[got[e].any(1)].reshape(-1)] = True
                if got.sum() == n:
                    break
            if not got[i1]:
                out |= got
                print("thumb", s, "web %.3f" % low, got.sum(), "corners")
                break
    return out


def lined(P, F, W, inner, outer):
    """The corners inner get the weights of the nearest place on the facets outer."""
    if not len(outer) or not inner.any():
        return
    tree = BVHTree.FromPolygons(P.tolist(), outer.tolist())
    for i in np.nonzero(inner)[0]:
        q, _, k, _ = tree.find_nearest(Vector(P[i]))
        a, b, c = outer[k]
        l = np.linalg.lstsq(np.stack([P[b] - P[a], P[c] - P[a]], 1), np.array(q) - P[a], rcond=None)[0]
        l = np.clip([1 - l.sum(), l[0], l[1]], 0, 1)
        W[i] = (l[0] * W[a] + l[1] * W[b] + l[2] * W[c]) / l.sum()


def skirt_of(P, belt, hem):
    """A form.Skirt with the girth of the coat pieces, for its six chains and their weights."""
    az = np.degrees(np.arctan2(P[:, 0], P[:, 2]))
    ys = np.linspace(hem, belt, 7)
    X, F, B = [], [], []
    for y in ys:
        on = np.abs(P[:, 1] - y) < max(.03, (belt - hem) / 10)
        for T, m, v in ((X, np.abs(np.abs(az) - 90) < 30, np.abs(P[:, 0])), (F, np.abs(az) < 40, P[:, 2]), (B, np.abs(az) > 140, -P[:, 2])):
            q = v[on & m]
            T.append((y, float(np.percentile(q, 80)) if len(q) > 2 else (T[-1][1] if T else .15)))
    return form.Skirt(belt, lambda a: hem, X, F, [(y, -b) for y, b in B], lambda y: (0, 0))


def _chains(names, joints, tip):
    """Weights along a chain of bones, by the nearest place on it."""
    J = [np.asarray(p, float) for p in joints] + [np.asarray(tip, float)]
    ln = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(J[:-1], J[1:])])]

    def f(p):
        best = (9.0, 0.0)
        for i, (a, b) in enumerate(zip(J[:-1], J[1:])):
            d = b - a
            t = float((p - a) @ d / (d @ d))
            t = min(max(t, 0 if i else -9), 1)
            best = min(best, (float(np.linalg.norm(p - a - max(t, 0) * d)), ln[i] + max(t, 0) * (ln[i + 1] - ln[i])))
        w = {names[0]: 1.0}
        for i in range(1, len(names)):
            h = .45 * min(ln[i] - ln[i - 1], ln[i + 1] - ln[i])
            w = wmix(w, {names[i]: 1.0}, float(xf.sm(ln[i] - h, ln[i] + h, best[1])))
        return w
    return f


def adopt(name, st, wear=None, sim=None, **more):
    """st: how they move, as in heroes.py. wear(S, rig, cast, k): builds what hangs on them. sim: springs of their chains, {"cape": {...}, "scarf": {...}}.
    more: further dimensions for players.dims."""
    folder = os.path.join(HERE, name)
    js = measures(folder)
    mesh = glob.glob(os.path.join(folder, "*.glb"))
    assert len(mesh) == 1, "%s: want one .glb, found %d" % (folder, len(mesh))
    parts, pic = read(mesh[0])
    sim = sim or {}
    # ---------------- one mesh, standing on the ground, as tall as the hero, looking along +Z
    Q = np.concatenate([p for _, p, _, _ in parts])
    Q = Q * js["scale"]
    J = {a: np.array(v, float) for a, v in js["joints"].items()}
    z0 = J["hip"][2]                                 # the hip joint stands over the middle of the skeleton
    Q[:, 2] -= z0
    for a in J:
        J[a] = J[a] - [0, 0, z0]
    F, uv, piece, at = [], [], [], 0
    for nm, p, ix, t in parts:
        F.append(ix + at), uv.append(t[ix]), piece.extend([nm] * len(ix))
        at += len(p)
    F, uv, piece = np.concatenate(F), np.concatenate(uv), np.array(piece)
    _, first, same = np.unique(np.round(Q * 10000).astype(int), axis=0, return_index=True, return_inverse=True)          # one place, one corner: seams of uv and pieces close
    P, F = Q[first], same.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, uv, piece = F[ok], uv[ok], piece[ok]
    P, F, uv, piece = part(P, F, uv, piece, ["hair", "braid", "beard"], ["cape", "body", "scarf_front", "scarf_back"])
    if "braid" in piece:                             # a long one lies on the coat as well
        P, F, uv, piece = part(P, F, uv, piece, ["braid"], ["coat_r", "coat_l", "coat_back"])
        uv = uv if js.get("clean") else wiped(P, F, uv, piece, pic)          # clean: whoever made the picture has painted that place already
    twin = None
    if "lining" in js:
        P, F, uv, piece, twin = lined_anew(P, F, uv, piece, js["trunk"][2] - z0, js["lining"], js["belt"], js.get("under_robe", 0))
    nV = len(P)
    N = np.zeros((nV, 3))
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for j in range(3):
        np.add.at(N, F[:, j], fn)
    N = xf.unit(N)
    has = set(piece)
    of = {q: np.zeros(nV, bool) for q in PIECES}
    for q in has:
        of[q][F[piece == q].reshape(-1)] = True

    # ---------------- the skeleton, from the joints as measured
    sho, elb, wri, knu, tip = (J[a] for a in ("shoulder", "elbow", "wrist", "knuckle", "fingertip"))
    u1, u2, u3 = xf.unit(elb - sho), xf.unit(wri - elb), xf.unit(tip - wri)
    ua, fa = np.linalg.norm(elb - sho), np.linalg.norm(wri - elb)
    ank, kne, hip = J["ankle"], J["knee"], J["hip"]
    heel, ball, toe = (float(a - ank[2] - z0) for a in js["sole"])
    belt, hem = js["belt"], js["hem"]
    hx = js.get("legs_at", float(hip[0]))
    coat = np.any([of[q] for q in CLOTH], 0)
    sk = skirt_of(P[coat], belt, hem) if coat.any() else form.Skirt(belt, lambda a: hem, [(hem, .16), (belt, .12)], [(hem, .15), (belt, .11)], [(hem, -.14), (belt, -.09)], lambda y: (0, 0))
    lift = lambda L: [np.array(p, float) - [0, 0, z0] for p in L]
    apron = []
    if "apron" in js:                                # the piece coat_l is one, down to that height: the two front chains are its own then and begin at the belt; the coat has none in front
        sk.AZ = tuple(q for q in sk.AZ if q[0] not in ("skirt_fl", "skirt_fr"))
        q = P[of["coat_l"]]
        for s, k in ((1, "l"), (-1, "r")):
            J_ = [np.array([s * hx * .82, y, np.percentile(q[(np.abs(q[:, 1] - y) < .05) & (np.abs(np.abs(q[:, 0]) - hx * .82) < .04)][:, 2], 80)]) for y in np.append(belt - .025 - np.array([0, .48]) * (belt - .025 - js["apron"]), js["apron"])]
            apron.append(dict(name="skirt_f" + k, parent="hips", cloth="skirt", joints=J_[:2], tip=J_[2], **dict(dict(k=60.0, k2=40.0, hits=()), **sim.get("apron", {}))))
    nk = J["neck"]
    sc = lift(js["scarf_back"]) if "scarf_back" in js else [nk + q for q in ((.070, -.015, -.095), (.125, -.090, -.160), (.145, -.265, -.215), (.158, -.465, -.205), (.140, -.645, -.250))]
    cape = lift(js["cape"]) if "cape" in js else None
    sb = cape or [nk + q for q in ((.030, -.005, -.120), (.055, -.080, -.225), (.062, -.220, -.285), (.085, -.365, -.290), (.072, -.505, -.320))]
    hr = js.get("hair", {})
    locks = [dict(name="hair_" + a, parent="head", cloth="hair", joints=lift(hr[a])[:3], tip=lift(hr[a])[3], **dict(dict(k=60.0, hits=()), **sim.get("locks", {}))) for a in "bc" if a in hr]
    a_ = dict(name="scarf", parent="chest", cloth="scarf", own=True, joints=sc[:4], tip=sc[4], **sim.get("scarf", {}))
    b_ = dict(name="scarf_b", parent="chest", cloth="scarf", joints=sb[:4], tip=sb[4], **(dict(dict(k=150.0, k2=80.0, damp=9.0, drag=.8, quad=.15, flut=.3, limit=20, hits=()), **sim.get("cape", {})) if cape else dict(k=8.0)))
    hk = lift([js.get("lamp", (-.150, belt, -.190 + z0))])[0]
    bk = lift(js["braid"]) if "braid" in js else lift(hr["back"]) if "back" in hr else None          # a braid has the chain to itself, the rest of the hair keeps to the head
    if bk is not None:
        more.update({"hair_%d" % (i + 1): p for i, p in enumerate(bk[:-1])}, hair_tip=bk[-1])
    if "crown" in js:                                # the bobble on a cap
        cr = lift(js["crown"])
        more.update(crown_1=cr[0], crown_tip=cr[1])
    if "pack" in js:                                 # what the hair and the scarf lie on, as thick lines
        more["pack"] = js["pack"]
    cth = lift([js["catch"]])[0]
    back = BVHTree.FromPolygons(P.tolist(), F.tolist()).ray_cast(Vector((cth[0], cth[1], -2.0)), Vector((0, 0, 1)))[0]
    if len(js["catch"]) < 3 or not js["catch"][2]:       # just clear of whatever covers the back
        cth[2] = back.z - .020
    hs = js.get("hand_s", float(np.linalg.norm(knu - wri)) / .066)
    d = dims(ank[1], kne[1] - ank[1], hip[1] - kne[1], hx, js["spine"], js["chest"], nk[1], J["head"][1], sho[0], sho[1], ua, fa, js.get("arms_at", 17.0),
             (heel, ball, toe, js.get("toe_y", .012)), tuple(cth), sc, belt, hem, js.get("coat_r", float(sk.X(hem))), js.get("body_r", .12),
             **dict(dict(coat_open=1, twist=1, hand_s=hs, headz=float(J["head"][2]), calm=.30, thin=.022, trails=apron + sk.trails() + [a_, b_] + locks + [wander.lamp_trail(hk, .56)], thigh_r=.088, shin_r=.078), **more))
    rig = Human(d)
    rig.mouth = mouth(folder)

    # ---------------- who goes with what, where the mesh stands
    gw = soft.coat_w(rig, garment_w(rig, belt - .03, hem, split=True), belt, js.get("coat_leg", .30))
    cw, tw, lw, aw = gw if apron else sk.weights(gw), torso_w(rig), leg_w(rig), soft.arm_t(rig)
    side = np.where(P[:, 0] > 0, 1.0, -1.0)
    M = P * np.stack([side, 0 * side + 1, 0 * side + 1], 1)          # both sides seen as the left one
    Nm = N * np.stack([side, 0 * side + 1, 0 * side + 1], 1)
    _, v1, d1 = _off(M, sho, elb)
    _, v2, d2 = _off(M, elb, tip)
    off, dA = np.where((d1 < d2)[:, None], v1, v2), np.minimum(d1, d2)
    fore = (M - elb) @ xf.unit(u1 + u2) > 0
    along = np.where(fore, ua + (M - elb) @ u2, (M - sho) @ u1)          # metres down the arm from the shoulder
    ra, rx, rz, cz = js.get("sleeve_r", .062), js["trunk"][0], js["trunk"][1], js["trunk"][2] - z0
    eT = np.hypot(M[:, 0] / rx, (P[:, 2] - cz) / rz)
    facing = (Nm * xf.unit(off)).sum(1)
    isarm = xf.sm(-.25, .75, eT - dA / ra) * np.where(eT < 1.8, xf.sm(-.45, .25, facing), 1.0) * xf.sm(-.055, .045, along) * (dA < ra * 2.1)
    isarm = np.where((P[:, 1] > sho[1] + .10) | (along < -.055), 0, isarm)
    lx = lambda y: np.interp(y, [ank[1], kne[1], hip[1]], [ank[0], kne[0], hip[0]])
    lz = lambda y: np.interp(y, [ank[1], kne[1], hip[1]], [ank[2], kne[2], hip[2]])
    q = np.stack([M[:, 0] - lx(P[:, 1]), 0 * side, P[:, 2] - lz(P[:, 1])], 1)
    isleg = (P[:, 1] < js["crotch"] + .03) & ((P[:, 1] < hem - .005) | (((q * Nm).sum(1) > 0) & (np.hypot(q[:, 0], q[:, 2]) < js.get("thigh", .10) * 1.12)))
    isleg &= ~of["hands"]                            # long arms: the fingers hang beside the thigh
    isleg &= ~(np.any([of[a] for a in CLOTH], 0) & ~of["body"])          # a corner of the coat that hangs lower than its hem is still coat
    if coat.any():                                   # whatever is under a coat of its own is trousers
        isleg |= (P[:, 1] < belt - .004) & ~coat & (isarm < .02) & ~np.any([of[a] for a in ("hands", "cape", "scarf_back", "scarf_front")], 0) & (M[:, 0] < max(sk.X(hem), sk.X(belt)) + .02)
        # and gives way a little where nobody sees it, so that the cloth has room
        k = (1 - js.get("slim", .87)) * isleg * xf.sm(hem - .005 - js.get("slim_low", 0), hem + .045 - js.get("slim_low", 0), P[:, 1])
        low = xf.sm(js["crotch"] + .05, js["crotch"] - .03, P[:, 1])
        P = P.copy()
        P[:, 0] -= k * side * (M[:, 0] - low * lx(P[:, 1]))
        P[:, 2] -= k * (P[:, 2] - low * lz(P[:, 1]) - (1 - low) * cz)
    hd = u3
    if "thumb" in js:
        t0, t1 = lift(js["thumb"])
        dt, df = _off(M, t0, t1)[2], np.minimum(_off(M, wri + (knu - wri) * .55, knu)[2], _off(M, knu, tip)[2])
        thumb = (dt < df - .004) & ((M - t0) @ xf.unit(t1 - t0) > .006)
        if js.get("thumb_grown"):                    # fingers curled in front of the thumb: then it is what hangs together from its tip up to the web
            thumb = grown(M, F, side, of["hands"], t0, t1, tip)
    else:
        thumb = np.zeros(nV, bool)
    f1, f2 = .066 * hs, .094 * hs
    chin = lift([js["chin"]])[0]

    def hand(i):
        y = (M[i] - wri) @ hd
        w = {"lower_arm_twist_l": 1.0}
        w = wmix(w, {"hand_l": 1.0}, float(xf.sm(-.022, .012, y)))
        if not thumb[i]:
            w = wmix(w, {"finger_l_1": 1.0}, float(xf.sm(f1 - .016, f1 + .012, y)))
            w = wmix(w, {"finger_l_2": 1.0}, float(xf.sm(f2 - .010, f2 + .014, y)))
        return w

    gloved = "hands" in has          # then a cuff ends where the glove begins, and stays on the forearm

    def arm(i):
        w = {"lower_arm_twist_l": 1.0} if gloved and not of["hands"][i] and along[i] > ua + fa - .03 else hand(i) if along[i] > ua + fa - .022 and (M[i] - wri) @ hd > -.022 else aw(np.array([0, -along[i], 0]))
        return w if side[i] > 0 else {flip(b): x for b, x in w.items()}

    def body(i):
        if isleg[i]:
            return lw(P[i])
        w = tw(P[i]) if P[i][1] >= belt - .03 else cw(P[i]) if P[i][1] > hem - .02 else lw(P[i])
        return wmix(w, arm(i), float(isarm[i])) if isarm[i] > 0 else w

    def face(i):
        under = P[i][1] - (chin[1] + js.get("jaw", .45) * max(0.0, chin[2] - P[i][2]))          # over or under the plane from the chin to the ear
        return wmix(tw(P[i]), {"head": 1.0}, float(xf.sm(-.040, -.004, under)))
    ends = [(math.degrees(math.atan2(c["joints"][0][0], c["joints"][0][2])) % 360, _chains([bone_name(c, j) for j in range(3)], c["joints"], c["tip"]), c["joints"][0][1], c["tip"][1]) for c in locks]
    if bk is not None and "braid" not in js:
        ends.append((180.0, _chains(["hair_%d" % (i + 1) for i in range(len(bk) - 1)], bk[:-1], bk[-1]), bk[0][1], bk[-1][1]))
    ends.sort(key=lambda a: a[0])

    def hair(i):
        p = P[i]
        if not ends:
            return {"head": 1.0}
        az = math.degrees(math.atan2(p[0], p[2])) % 360
        lo = max([e for e in ends if e[0] <= az], default=ends[0], key=lambda e: e[0])
        up = min([e for e in ends if e[0] >= az], default=ends[-1], key=lambda e: e[0])
        t = 0.0 if up[0] - lo[0] < 1 else float(xf.sm(.2, .8, (az - lo[0]) / (up[0] - lo[0])))
        w = wmix(lo[1](p), up[1](p), t)
        y0, y1 = lo[2] * (1 - t) + up[2] * t, lo[3] * (1 - t) + up[3] * t
        out_ = float(xf.sm(js.get("hair_front", 60), js.get("hair_front", 60) + 30, min(az, 360 - az)))          # what frames the face stays with it
        return wmix({"head": 1.0}, w, .9 * out_ * float(xf.sm(y0 + .02, y0 + .7 * (y1 - y0), p[1])))

    def hat(i):
        if "crown" not in js:
            return {"head": 1.0}
        r = np.linalg.norm(cr[1] - cr[0]) / 2          # the bobble: a ball between the two places; it nods, but it stays on its thread
        return wmix({"head": 1.0}, {"crown_1": 1.0}, .5 * float(xf.sm(1.45 * r, 1.1 * r, np.linalg.norm(P[i] - (cr[0] + cr[1]) / 2))))
    if cape:
        cf = _chains([bone_name(b_, i) for i in range(4)], sb[:4], sb[4])
        cy0, cy1 = sb[0][1], sb[4][1]

    def over(i):
        """A cape lies on chest and shoulders, goes some of the way with the arms, and its back swings."""
        p = P[i]
        s = float(xf.sm(*js.get("cape_side", (.55, 1.45)), M[i][0] / sho[0]))
        w = wmix(tw(np.array([p[0] * .4, p[1], p[2]])) if p[1] > nk[1] - .06 else {"chest": 1.0}, {"upper_arm_twist_l" if side[i] > 0 else "upper_arm_twist_r": .75, "shoulder_l" if side[i] > 0 else "shoulder_r": .25}, js.get("cape_arm", .62) * s * float(xf.sm(sho[1] + .05, sho[1] - .07, p[1])))
        if "cape_low" in js:                         # a long one: what hangs below the chest goes with the coat under it
            w = wmix(w, tw(p) if p[1] > belt else cw(p), float(xf.sm(*js["cape_low"], p[1])) * (1 - .6 * s))
        if cape:
            back = float(xf.sm(cz + .01, cz - .07, p[2]))
            w = wmix(w, cf(p), .85 * back * float(xf.sm(cy0, cy0 - .6 * (cy0 - cy1), p[1])) * (1 - .6 * s))
        return w
    if "braid" in js:
        br = _chains(["hair_%d" % (i + 1) for i in range(len(bk) - 1)], bk[:-1], bk[-1])
    sf = _chains(["scarf_%d" % (i + 1) for i in range(4)], sc[:4], sc[4])
    how = dict({q: (lambda i: cw(P[i])) for q in CLOTH}, body=body, head=face, hair=hair, hands=arm, cape=over, scarf_back=lambda i: sf(P[i]), braid=(lambda i: br(P[i])) if "braid" in js else hair,
               hat=hat, beard=lambda i: {"head": 1.0}, scarf_front=lambda i: cw(P[i]) if P[i][1] < belt - .02 else wmix(tw(P[i] * [.5, 1, 1]), {"neck": 1.0}, .4 * float(xf.sm(nk[1] - .06, nk[1] + .02, P[i][1]))))
    if apron:                                        # one cloth across the front: between the two chains it goes over from one to the other
        al, ar = (_chains([bone_name(c, i) for i in range(2)], c["joints"], c["tip"]) for c in apron)
        ax, ay = apron[0]["joints"][0][:2]
        how["coat_l"] = lambda i: wmix({"hips": 1.0}, wmix(ar(P[i] * [0, 1, 1] - [ax, 0, 0]), al(P[i] * [0, 1, 1] + [ax, 0, 0]), float(xf.sm(-ax, ax, P[i][0]))), float(xf.sm(ay + .012, ay - .02, P[i][1])))
    ix = {b: i for i, b in enumerate(rig.names)}
    W, n_ = np.zeros((nV, len(ix))), np.zeros(nV)
    for q in has:
        for i in np.nonzero(of[q])[0]:
            for b, x in how[q](i).items():
                W[i, ix[b]] += x
            n_[i] += 1
    W /= n_[:, None]
    held = (W[:, ix["head"]] > .97) | ((P[:, 1] < ank[1] + .01) & isleg) | (of["hands"] & (along > ua + fa + .02))
    W = smooth(W, F, held, js.get("smooth", 4))
    for on in [of[q] for q in CLOTH + ("cape",)]:                    # the two sides of one cloth go together: the inner takes what the outer has there
        if on.any():
            out = P - np.array([0, 0, cz])
            out[:, 1] = .05
            away = (xf.unit(out) * N).sum(1)
            lined(P, F, W, on & (away < -.2), F[np.all(on[F], 1) & (away[F].mean(1) > .2)])
    if twin:
        W[twin[0]] = W[twin[1]]
    # four bones each, the soles wholly on the foot
    cut = np.sort(W, 1)[:, -4][:, None]
    W = np.where((W >= cut) & (W > .01), W, 0)
    W /= W.sum(1, keepdims=True)

    # ---------------- into our rest pose, by the same weights
    B = P.copy()
    col = lambda *n: W[:, [ix[a] for a in n if a in ix]].sum(1)
    for s, k in ((1, "l"), (-1, "r")):
        m = np.array([s, 1, 1])
        fin = col("hand_" + k, "finger_%s_1" % k, "finger_%s_2" % k)
        low = fin + col("lower_arm_" + k, "lower_arm_twist_" + k)
        all_ = low + col("upper_arm_" + k, "upper_arm_twist_" + k)
        B = _turned(B, wri * m, u3 * m, u2 * m, np.minimum(fin, 1) * js.get("hand_in", .6))
        B = _turned(B, elb * m, u2 * m, u1 * m, np.minimum(low, 1))
        B = _turned(B, sho * m, u1 * m, rig.A[k] @ [0, -1.0, 0], np.minimum(all_, 1))
        B += np.minimum(all_, 1)[:, None] * (rig.J["upper_arm_" + k] - sho * m)
        if js.get("fingers"):                        # drawn half closed: opened by this share, since our clips close them from flat
            down, fg = rig.A[k] @ [0, -1.0, 0], of["hands"] & ~thumb & (side == s)
            y = (B - rig.J["hand_" + k]) @ down
            c1, c2, c3 = (B[fg & (np.abs(y - q) < .014)].mean(0) for q in (f1, f2, y[fg].max() - .008))
            B = _turned(B, c2, c3 - c2, c2 - c1, col("finger_%s_2" % k) * js["fingers"])
            B = _turned(B, c1, c2 - c1, down, np.minimum(col("finger_%s_1" % k, "finger_%s_2" % k), 1) * js["fingers"])
        # legs side by side and straight under the hips; the foot turned to where it walks, but for a few degrees
        ft, leg = col("foot_" + k), col("upper_leg_" + k, "lower_leg_" + k, "foot_" + k)
        out_ = js.get("toes_out", 0.0) - js.get("toes_left", 5.0)
        if out_ > 0:
            yaw = -s * out_ * np.clip(ft + col("lower_leg_" + k) * xf.sm(kne[1], ank[1], P[:, 1]), 0, 1)
            B = np.where((leg > .5)[:, None], ank * m + np.einsum("nij,nj->ni", xf.ry(yaw), B - ank * m), B)
        mine = np.minimum(leg, 1) * (~coat | isleg)
        B[:, 0] += mine * s * (hx - lx(P[:, 1]))
        B[:, 2] -= mine * lz(P[:, 1])
        # soles: heel, ball and toe where the gait rolls over them, flat to the ball and then rising
        on = (ft > .5) & (P[:, 1] < ank[1] + .10)
        lie = 1 - xf.sm(.03, .16, B[:, 1])
        B[:, 1] = np.where(on & (P[:, 1] < .014), 0.0, B[:, 1])
        B[:, 1] += np.where(on, np.clip((B[:, 2] - ball) / (toe - ball), 0, 1.2) ** 1.4 * d["toe_y"] * lie, 0)

    gone = unseen(P, F, W[:, ix["head"]] > .9)
    if js.get("shirt"):                              # the chest under a cape and a wound scarf: those three hardly move against each other
        gone |= unseen(P, F, W[:, [ix[b] for b in ("chest", "neck", "spine", "shoulder_l", "shoulder_r")]].sum(1) > js["shirt"]) & (piece == "body")
    if "hollow" in js:                               # what the coat always covers behind and at the sides, close under the belt: there the seat came through
        tree = BVHTree.FromPolygons(P.tolist(), F[np.isin(piece, CLOTH)].tolist())
        for i in np.nonzero((piece == "body") & np.all((P[F][..., 1] < belt + .003) & (P[F][..., 1] > belt - js["hollow"]), 1) & np.any(P[F][..., 1] < belt - .008, 1))[0]:
            q = P[F[i]].mean(0)
            r = xf.unit((q - [0, 0, cz]) * [1, 0, 1])
            gone[i] = (r[2] < .35 or np.all(P[F[i]][:, 1] > belt - js.get("hollow_front", 0))) and tree.ray_cast(Vector(q), Vector(r), .30)[0] is not None
    if gone.any():
        F, uv, piece = F[~gone], uv[~gone], piece[~gone]
    S = Figure()
    names = rig.names
    S.adopt(B, [nw(*[(names[j], W[i, j]) for j in np.nonzero(W[i])[0]]) for i in range(nV)], F, uv, white_spot(pic, uv.reshape(-1, 2), np.arange(len(F) * 3).reshape(-1, 3), js.get("picture", 2048)))
    S.rest = dict(piece=piece, joints=J)
    if wear:
        c = Sculpt()
        trunk = ~np.any((isarm[F] > .3) | isleg[F], 1) & ~np.isin(piece, ("hair", "head", "hands", "hat", "beard", "scarf_front", "scarf_back"))
        c.v, c.w, c.f = S.v[:nV], S.w[:nV], [f for f, t in zip(S.f, trunk) if t]
        wear(S, rig, Cast(c), js["scale"])
    return rig, S, st


# ================================================================== FREYA
def freya():
    """1.68 m. Moves like Eli, but warmer and calmer: she stands on one hip with her hands easy, and does not hurry her walk. She carries little: a pouch on
    the left, so that the small launcher has the right hip, and under the point of the cape the catch for mace and shield."""
    LEATH, POU, STEEL = sh("#5E4A3C"), sh("#7A5C46"), sh("#A9A6A4")

    def wear(S, rig, cast, k):
        p = rig.J["back_socket"]
        soft.catch(S, p, cast.ring(180, p[1], 0)[0][2] + .012, STEEL, {"chest": 1.0}, pad=LEATH)
        soft.belt_bag(S, cast, 40, .955 * k, (.108 * k, .136 * k, .044 * k), POU, lt(POU, .22), {"hips": .84, "coat_l_1": .16}, 4, -.008)
    st = dict(bow=dict(x=-.044, z=.012), hold="one", glider=1, shrug=30, shield=.05, cross=.4, step=.035, press=14, deep=.5, tempo=.98, stance={"h.y": -.008, "aB.abd": 7, "head.pitch": 1}, idle={"h.x": -.045, "h.roll": -3.5, "aR.ik": 0, "aL.elbow": 20, "aL.swing": 3, "fL.x": .025, "fL.z": .07, "head.yaw": 4, "head.roll": 2},
              gait=dict(walk=dict(roll=4, arm=(0, 26), bob=.026), run=dict(arm=(2, 42), bob=-.072), sprint=dict(arm=(4, 58))),
              free=dict(walk=dict(arm=(0, 28), cyaw=11), run=dict(arm=(-6, 48), elbow=(82, 20), cyaw=18), sprint=dict(arm=(-4, 62), elbow=(90, 24), cyaw=20)))
    return adopt("freya", st, wear, reach=.6, sim=dict(cape=dict(k=34.0, k2=30.0, damp=4.5, drag=1.2, quad=1.15, flut=.5, limit=56)))


# ================================================================== KIRA
def scout():
    """1.46 m without the bobble, as she always stood in the game. Quick, short, bouncy: more steps for the same way, high knees, arms close and fast. She carries the house on her back."""
    LEATH, POU, PACK, LID, ROLLC, TRIM = sh("#6B5145"), sh("#735B4C"), sh("#6E5C4A"), sh("#9E8263"), sh("#CDBAA6"), sh("#E5CDB6")
    BUCK, STEEL = sh("#9C8B78"), sh("#A9A6A4")

    def wear(S, rig, cast, k):
        bw = {"chest": .80, "spine": .20}
        p = rig.J["back_socket"]
        q = lambda *v: tuple(x * k for x in v)
        for s in (1, -1):
            m = Sculpt()
            strap(m, cast, [(s * a, y * k) for a, y in ((44, .950), (42, .990), (42, 1.040), (48, 1.080), (62, 1.104), (86, 1.114))], .034, .009, LEATH, .008, edge=lt(LEATH, .10))
            strap(m, cast, [(s * a, y * k) for a, y in ((90, 1.114), (114, 1.106), (132, 1.076), (143, 1.020))], .034, .009, LEATH, .010, edge=lt(LEATH, .10))
            buckle(m, cast, s * 42, 1.030 * k, .036, BUCK, lift=.019)
            S.add(m)
        soft.knapsack(S, q(0, .930, -.140), q(.226, .174, .094), PACK, LID, TRIM, bw, LEATH, pockets=False, xs=.25, flap=.16, taper=.46)
        soft.catch(S, p, -.180 * k, STEEL, {"chest": 1.0}, pad=LEATH)
        soft.bedroll(S, q(0, .775, -.168), .064 * k, .118 * k, ROLLC, LEATH, bw, mid=.68)
        soft.belt_bag(S, cast, -34, .846 * k, q(.104, .126, .044), POU, lt(POU, .25), {"hips": .84, "coat_r_1": .16}, 4, -.008)
    st = dict(bow=dict(x=-.065, z=-.02, up=5, turn=18), hold="one", glider=1, shrug=42, tempo=1.0, stance={"h.y": -.014}, gaze=2,
              gait=dict(pace=.84, walk=dict(bob=.046, lift=(.16, .20, .04), arm=(2, 30), roll=4.5, hyaw=13), run=dict(arm=(0, 46), elbow=(74, 20), bob=-.092, lift=(.42, .42, .08)), sprint=dict(bob=-.080)),
              free=dict(walk=dict(arm=(2, 36), elbow=(38, 18), cyaw=13), run=dict(arm=(-8, 50), elbow=(94, 18), cyaw=20, abd=15), sprint=dict(arm=(-6, 66), elbow=(98, 20), cyaw=22, abd=13)))
    return adopt("scout", st, wear, hair_sim=dict(k=90.0, k2=40.0, damp=5.0, grav=9.8, drag=2.0, flut=.5))


# ================================================================== ELI
def tracker():
    """1.72 m, an even athletic build in a long coat. The bag for maps hangs behind on one strap over the left shoulder: both ends of the scarf are on the right."""
    LEATH, SAT, POU, PAP, TRIM, STEEL = sh("#5E4C42"), sh("#907658"), sh("#6E5848"), sh("#EED4B4"), sh("#DCC2A6"), sh("#A9A6A4")

    def wear(S, rig, cast, k):
        q = lambda *v: tuple(x * k for x in v)
        m = Sculpt()
        # over the shoulder it goes in under the scarf, and in front it comes out from under the collar
        strap(m, cast, [(a, y * k) for a, y in ((44, 1.284), (30, 1.225), (4, 1.145), (-46, 1.066))], .030, .008, LEATH, .009, edge=lt(LEATH, .12))
        strap(m, cast, [(a, y * k) for a, y in ((76, 1.370), (88, 1.352), (104, 1.340), (118, 1.319), (131, 1.288), (145, 1.215), (153, 1.120), (159, .900))], .030, .008, SAT, .015, edge=lt(SAT, .12))
        S.add(m)
        p = rig.J["back_socket"]
        soft.catch(S, p, p[2] + .034, STEEL, {"chest": 1.0}, pad=LEATH)
        bag = {"hips": .75, "coat_b_1": .25}
        c = cast.ring(180, .850 * k, 0)[0]
        R = xf.ry(4) @ xf.rz(-6)
        soft.knapsack(S, (.030 * k, .815 * k, c[2] - .026), q(.236, .212, .066), SAT, lt(SAT, .06), TRIM, bag, LEATH, pockets=False, xs=.27, M=R, plain=True)
        for x, l, a in ((-.112, .150, -5), (-.132, .180, -13)):
            t = xf.unit([math.sin(math.radians(a)), math.cos(math.radians(a)), -.06])
            p0 = np.array([x * k, .800 * k, c[2] - .012])
            soft.roll(S, p0, p0 + t * l * k, .0215 * k, bag, PAP, 6)
        soft.belt_bag(S, cast, -36, .940 * k, q(.112, .146, .044), POU, lt(POU, .25), {"hips": .84, "coat_r_1": .16}, 4, -.008)
    st = dict(bow=dict(x=-.02), hold="one", glider=1, shrug=30, shield=.05, cross=.4, step=.05, tempo=1.06, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.055, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .03, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.026), run=dict(arm=(2, 44), bob=-.070), sprint=dict(arm=(4, 60))),
              free=dict(walk=dict(arm=(0, 30), cyaw=12), run=dict(arm=(-6, 50), elbow=(84, 20), cyaw=19), sprint=dict(arm=(-4, 66), elbow=(92, 24), cyaw=21)))
    return adopt("tracker", st, wear, reach=.6, scarf_sim=dict(k=9.0, k2=5.0, damp=2.6, grav=9.8, drag=1.0, quad=1.5, flut=.9))


# ================================================================== BODEN
def courier():
    """2.02 m, broad and heavy. He carries what mends things: the pack with a roll on it, and the catch for axe and shield on the roll."""
    LEATH, PACK, ROLLC, STEEL, TRIM = sh("#524441"), sh("#6E5E4F"), sh("#CDB79F"), sh("#B4ABA3"), sh("#CFC4B8")

    def wear(S, rig, cast, k):
        bw = {"chest": .80, "spine": .20}
        for s in (1, -1):
            m = Sculpt()          # up the front and in under the hood, and below round the side to the foot of the pack
            strap(m, cast, [(s * a, y) for a, y in ((130, 1.262), (92, 1.262), (54, 1.275), (40, 1.340), (38, 1.500), (39, 1.600))], .058, .012, LEATH, .015, edge=lt(LEATH, .10))
            for i in range(-4, 0):
                m.v[i] = np.asarray(m.v[i], float) + [0, .02, -.045]
            buckle(m, cast, s * 38, 1.470, .056, STEEL, lift=.024)
            S.add(m)
        z = [cast.ring(180, y, 0)[0][2] for y in (1.24, 1.44)]
        soft.knapsack(S, (0, 1.265, z[0] - .062), (.400, .238, .136), PACK, lt(PACK, .05), TRIM, bw, LEATH, pockets=False, xs=.24, flap=-.08)
        soft.bedroll(S, (0, 1.450, z[1] - .066), .078, .200, ROLLC, LEATH, bw, xs=(-.49, .49), n=6)
        p = rig.J["back_socket"]
        soft.catch(S, p, p[2] + .028, STEEL, {"chest": 1.0}, pad=LEATH)
    pk = [((-.110, 1.300, -.235), (.090, 1.300, -.235), .100), ((-.110, 1.200, -.235), (.090, 1.200, -.235), .100), ((-.150, 1.457, -.250), (.130, 1.457, -.250), .085)]
    st = dict(bow=dict(x=-.03), hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, cross=.4, step=.12, stance={"fB.x": .02, "aB.abd": 21, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 23, "aR.abd": 21, "h.x": -.045, "fL.x": .02, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=23, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=26, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, elbow=(66, 20)),
                        sprint=dict(abd=26, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, elbow=(74, 22))),
              free=dict(walk=dict(arm=(2, 26), elbow=(24, 12), abd=24, cyaw=13), run=dict(arm=(-4, 40), elbow=(74, 20), abd=28, cyaw=20), sprint=dict(arm=(-4, 54), elbow=(82, 22), abd=27, cyaw=22)),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return adopt("courier", st, wear, pack=pk, grip=.085, thigh_r=.112, shin_r=.115, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15))


# ================================================================== SILVA
def ranger():
    """1.80 m, long and quiet in a coat to the shins. The braid lies over her right shoulder and stays there; the scarf hangs down the left. The rifle has the catch under the capelet."""
    LEATH, POU, STEEL = sh("#5B463B"), sh("#75594A"), sh("#A9A6A4")

    def wear(S, rig, cast, k):
        p = rig.J["back_socket"]
        soft.catch(S, p, p[2] + .034, STEEL, {"chest": 1.0}, pad=LEATH)
        soft.belt_bag(S, cast, 62, 1.005, (.100, .126, .042), POU, lt(POU, .22), {"hips": .84, "coat_l_1": .16}, 4, -.008)
    st = dict(shield=.12, port=dict(x=-.22, y=-.38, z=.46, yaw=52, pitch=34, roll=-10, fast=dict(x=-.25, y=-.29, pitch=20, yaw=46)), glider=1, tempo=1.12, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .03}, idle={"h.x": -.050, "h.roll": -4, "spine.roll": 3, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .05},
              gait=dict(walk=dict(arm=(0, 24), roll=3, bob=.022, clean=1, lean=3), run=dict(arm=(4, 38), lean=6, clean=6), sprint=dict(lean=12)),
              free=dict(walk=dict(arm=(0, 28), cyaw=11), run=dict(arm=(-6, 46), elbow=(82, 20), cyaw=18), sprint=dict(arm=(-4, 62), elbow=(90, 24), cyaw=20)), cy0=0,
              aim={"gun.x": -.24, "gun.y": .55, "gun.z": .84, "neck.pitch": 20, "gaze.roll": 14, "gaze.pitch": 7, "aR.pout": 1.1, "aR.pdown": .45})
    return adopt("ranger", st, wear, thigh_r=.105, hair_sim=dict(k=260.0, k2=160.0, damp=60.0, grav=2.0, drag=.4, quad=.10, flut=.3, r=.10, lean="chest", limit=9), sim=dict(locks=dict(k=160.0, k2=120.0, damp=9.0, flut=.2, limit=14)))


# ================================================================== EDDA
def edda():
    """1.68 m, the lamp-tender: sturdy, unhurried, warm. A mustard coat that swings from the waist, the copper ponytail bobs behind. The sheet leaves her tools off;
    from us she has the pouch for wicks and flint on the left and the catch on her back, under the hood."""
    LEATH, POU, STEEL = sh("#5E4A3C"), sh("#6B5145"), sh("#A9A6A4")

    def wear(S, rig, cast, k):
        p = rig.J["back_socket"]
        soft.catch(S, p, p[2] + .034, STEEL, {"chest": 1.0}, pad=LEATH)
        soft.belt_bag(S, cast, 32, .990, (.096, .108, .040), POU, lt(POU, .22), {"hips": .84, "coat_l_1": .16}, 4, -.008)
    st = dict(bow=dict(x=-.055, z=.038), hold="one", glider=1, shrug=36, shield=.05, cross=.4, step=.05, press=18, deep=.5, tempo=1.14, stance={"h.y": -.012, "aB.abd": 19, "fB.x": .055, "chest.pitch": 1}, idle={"h.x": .050, "h.roll": 3, "spine.roll": -2, "aL.swing": 2, "aL.abd": 23, "aR.abd": 25, "head.yaw": -4, "head.roll": 2, "fR.x": .10, "fR.z": .06},
              gait=dict(walk=dict(arm=(0, 24), roll=4, bob=.026, sway=.030, lean=4), run=dict(arm=(4, 40), lean=10, clean=5, roll=4), sprint=dict(lean=17)))
    return adopt("edda", st, wear, reach=.6, thigh_r=.112, shin_r=.095, hair_sim=dict(k=70.0, k2=40.0, damp=7.0, grav=6.0, drag=1.2, quad=.15, flut=.4, r=.12, limit=35))


# ================================================================== ORM
def orm():
    """1.83 m, old and unhurried, in a coat to the shins. The staff is never out of his hand, so nothing hangs on his back; the short braid lies on the hood."""
    st = dict(staff=1, sink=(.0467, .0458), tempo=1.18, stance={"h.y": -.012, "aB.abd": 13, "fB.x": .055, "chest.pitch": 2}, idle={"h.x": -.045, "h.roll": -3, "spine.roll": 2, "chest.roll": 1.5, "aL.swing": 1, "aL.abd": 15, "head.yaw": 4, "fL.x": .10, "fL.z": .06, "chest.pitch": 2},
              gait=dict(walk=dict(arm=(0, 20), roll=3, bob=.022, clean=2, lean=4), run=dict(arm=(4, 34), lean=6, clean=6), sprint=dict(lean=12)))
    return adopt("orm", st, None, thigh_r=.112, shin_r=.095, sit_coat={"coat.fwd": 38, "coat.back": 54}, dead_coat={"coat.side": 14, "coat.fwd": -5, "coat.back": -15, "coat.back2": -8},
                 hair_sim=dict(k=120.0, k2=80.0, damp=40.0, grav=4.0, drag=.8, quad=.10, flut=.3, r=.17, limit=16))


# ================================================================== IVAR
def ivar():
    """1.72 m, the weather observer: old, upright, his coat open in front below the belt. The sheet shows him without his instruments; he has them from us:
    the binoculars on the chest, the wind gauge on his back, satchels and rolled readings at the belt."""
    LEATH, SAT, POU, PAP, IRON = sh("#5B463B"), sh("#7E6650"), sh("#6B5145"), sh("#EED4B4"), sh("#5A5A62")

    def wear(S, rig, cast, k):
        m = Sculpt()          # from under the beard over the scarf and down to the glasses
        for s in (1, -1):
            strap(m, cast, [(s * a, y) for a, y in ((19, 1.345), (17, 1.280), (14, 1.200), (12, 1.105))], .014, .006, LEATH, .006, edge=lt(LEATH, .12))
        S.add(m)
        others.binoculars(S, np.array(cast.front(0, 1.060, .040)[0]), {"chest": .55, "spine": .45}, dk(LEATH, .25))
        others.anemometer(S, (-.135, 1.000, -.176), (-.215, 1.485, -.232), {"chest": .75, "spine": .25}, IRON)
        S.block((-.145, 1.050, -.160), (.034, .026, .066), LEATH, w={"chest": .75, "spine": .25})          # the loop it is stuck through
        right, left = {"hips": .84, "coat_r_1": .16}, {"hips": .84, "coat_l_1": .16}
        soft.belt_bag(S, cast, -44, .900, (.128, .140, .050), SAT, lt(SAT, .22), right, 4, -.008)
        c = cast.ring(-58, .930, 0)[0]
        for x, z, h, r in ((-.004, .000, .085, .0165), (.020, .026, .062, .0130)):
            a = c + [x - .012, -.040, z + .004]
            soft.roll(S, a, a + [-.010, .040 + h, .008], r, right, PAP, 6)
        soft.belt_bag(S, cast, 46, .915, (.092, .118, .042), POU, lt(POU, .22), left, -3, -.008)
        soft.belt_bag(S, cast, 158, .885, (.176, .158, .062), SAT, lt(SAT, .22), {"hips": .80, "coat_b_1": .20}, -2, -.008)
    st = dict(tempo=1.10, heavy=.4, leg_r=.03, stance={"aB.abd": 13, "fB.x": .05, "chest.pitch": 3, "neck.pitch": 2, "head.pitch": -4}, idle={"aL.abd": 15, "h.x": -.03, "chest.pitch": 3, "aR.ik": 0, "head.pitch": -5})
    return adopt("ivar", st, wear, thigh_r=.112, shin_r=.095, sit_coat={"coat.fwd": 34, "coat.back": 50}, dead_coat={"coat.side": 14, "coat.fwd": -6, "coat.back": -13, "coat.back2": -8})


# ================================================================== MIRA
def mira():
    """1.76 m, upright and a little turned away. The plait lies in the middle of the fur and the coat's back, so the quiver hangs to the right of it. The sheet
    leaves off what they carry; they have it from us: satchel and quiver on one strap that comes out from under the fur, and a pouch."""
    LEATH, SAT, POU = sh("#5B463B"), sh("#7A5C46"), sh("#6B5145")

    def wear(S, rig, cast, k):
        m = Sculpt()
        strap(m, cast, [(-50, 1.010), (-34, 1.040), (-14, 1.085), (6, 1.130), (16, 1.158), (24, 1.185), (31, 1.212), (36, 1.240), (39, 1.265), (42, 1.290)], .030, .008, LEATH, .012, edge=lt(LEATH, .12))
        for i in range(-4, 0):          # its upper end goes in under the fur
            m.v[i] = np.asarray(m.v[i], float) + [-.004, .045, -.022]
        strap(m, cast, [(-50, 1.010), (-70, 1.012), (-95, 1.020), (-120, 1.032), (-140, 1.043)], .030, .008, LEATH, .007, edge=lt(LEATH, .12))          # and on round the hip to the quiver
        S.add(m)
        soft.belt_bag(S, cast, -52, .925, (.120, .146, .050), SAT, lt(SAT, .22), {"hips": .84, "coat_r_1": .16}, 4, -.006)
        soft.belt_bag(S, cast, 56, .945, (.090, .112, .042), POU, lt(POU, .22), {"hips": .84, "coat_l_1": .16}, -3, -.006)
        q, M = Sculpt(), xf.rx(-8) @ xf.rz(-24)
        folk.quiver(q, None)
        S.add(q, M, np.array([-.122, 1.110, -.172]) - M @ [0, 1.225, -.2025], {"chest": .6, "spine": .4})
    st = dict(tempo=1.08, stance={"aB.abd": 11, "fB.x": .03, "chest.pitch": -2}, idle={"h.x": -.045, "h.roll": -3, "spine.roll": 2, "chest.roll": 1, "fL.x": .06, "fL.z": .06, "chest.pitch": -3, "head.pitch": -1},
              gait=dict(pace=.9))          # legs shorter than Eli's: at his length of step the planted foot slid when running aslant
    return adopt("mira", st, wear, thigh_r=.112, shin_r=.095, sit_coat={"coat.fwd": 72, "coat.back": 58}, dead_coat={"coat.side": 14, "coat.fwd": -4, "coat.back": -15, "coat.back2": -8},
                 hair_sim=dict(k=160.0, k2=100.0, damp=40.0, grav=3.0, drag=.6, quad=.10, flut=.3, r=.12, lean="chest", limit=12))


# ================================================================== RUNA
def runa():
    """1.75 m to the tip of the hood, which is always up and goes with the head. Poncho over a longer coat, the long end of the scarf on the scarf's bones.
    The sheet shows her without her satchel; she has it from us, on its strap across the poncho."""
    LEATH, SAT = sh("#5B463B"), sh("#7A5C46")

    def wear(S, rig, cast, k):
        for turn in ([(42, 1.300), (28, 1.210), (8, 1.135), (-16, 1.050), (-34, .985)], np.linspace((136, 1.300), (216, .985), 9)):
            m = Sculpt()
            strap(m, cast, turn, .030, .008, LEATH, .007, edge=lt(LEATH, .16))
            S.add(m)
        cloth.satchel(S, cast, -34, .900, (.165, .165, .066), SAT, {"hips": .62, "spine": .28, "coat_r_1": .10}, .010, 3)
    st = dict(tempo=1.04, stance={"aB.abd": 9, "h.y": -.006}, idle={"h.x": -.045, "h.roll": -3, "fL.x": .05, "fL.z": .05, "head.roll": -3, "head.pitch": 2})
    return adopt("runa", st, wear, thigh_r=.108, shin_r=.092, scarf_sim=dict(k=9.0, k2=6.0, damp=2.8, grav=9.8, drag=.9, quad=.28, flut=.9, r=.20))


# ================================================================== TOR
def tor():
    """1.83 m, the trapper: long and lean, calm, walks without a sound. The goggles stay pushed up and go with the head like a hat. The sheet shows him without his
    gear; he has it from us, as it always was: the flat pack on the braces the sheet draws, snowshoes crossed over it, a fox's brush on bones of its own and the coil
    of snare wire at the hip."""
    from .kit import pack, BACK, rnd
    from .newcomers import snowshoe, coil, FOX, FOX_D, CREAM, CREAM_D, WIRE, TWILL, HIDE, HIDE_D
    LEATH = sh("#60463A")

    def wear(S, rig, cast, k):
        z = cast.ring(180, 1.200, 0)[0][2]
        pack(S, (0, 1.185, z - .050), (.205, .240, .098), TWILL, lt(TWILL, .06), LEATH, WIRE, fl=.44)
        for s in (1, -1):
            snowshoe(S, (s * .004, 1.215, z - .132 - .012 * (s > 0)), xf.rz(25 * s) @ xf.rx(-3), .620, .228, BACK)
        for s, c in ((1, HIDE), (-1, HIDE_D)):
            S.pole([(-.058 * s, 1.198, z - .122), (.058 * s, 1.232, z - .160)], [.016, .016], c, 5, BACK)
        ch = [np.array(rig.d["scarf_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(rig.d["scarf_tip"])]
        cw = _chains(["scarf_%d" % i for i in (1, 2, 3, 4)], ch[:4], ch[4])
        S.pole([ch[0] + [.012, .055, .010], ch[0] + [0, -.015, 0]], [.007, .007], HIDE, 4, lambda p: BACK if p[1] > ch[0][1] + .02 else {"scarf_1": 1.0})
        rings, rg = [], rnd(17)
        for t, r in ((-.02, .012), (.35, .030), (1.1, .046), (2.0, .058), (2.9, .056), (3.6, .040), (4.15, .004)):
            c = np.array([np.interp(t, range(5), [q[j] for q in ch]) for j in range(3)]) - [0, max(t - 4, 0) * .09 - max(-t, 0) * .05, 0]
            rings.append(oval(c[1], r, r * .92, r * .92, 7, cx=c[0], cz=c[2]) + rg.uniform(-.004, .004, (7, 3)))
        S.shell(rings, lambda i, j: (CREAM if i == 5 else lt(CREAM_D, .05)) if i >= 4 + (j % 2) else (FOX if (i + j) % 3 else FOX_D), cw, True, True)
        p = cast.ring(-122, .955, .032)[0]
        hip = S.w[int(np.argmin(np.linalg.norm(np.array(S.v[:S.nv]) - p, axis=1)))]          # with the cloth it lies on, or the skirt swings through it
        coil(S, p + [0, -.012, 0], xf.ry(-122) @ xf.rx(-14), .098, .0085, hip)
        q = cast.ring(-122, 1.070, .012)[0]
        S.pole([q, p + [0, .080, 0]], [.012, .012], HIDE, 5, hip)
    st = dict(bow=dict(x=-.03), hold="one", glider=1, shrug=30, shield=.05, cross=.4, deep=1, step=.049, press=38, tempo=1.06, stance={"h.y": -.010, "aB.abd": 14, "head.pitch": -1}, idle={"h.x": -.055, "h.roll": -4, "spine.roll": 3, "aL.swing": -4, "aL.abd": 15, "aR.abd": 19, "aL.elbow": 30, "chest.pitch": 3, "head.yaw": -6, "fL.x": .085, "fL.z": .02, "fR.yaw": 12},
              gait=dict(walk=dict(arm=(0, 30), roll=3, bob=.022, clean=1, lean=6), run=dict(arm=(2, 46), lean=12), sprint=dict(lean=20, arm=(4, 62))))
    return adopt("tor", st, wear, reach=.6, thigh_r=.095, shin_r=.085, sim=dict(scarf=dict(k=34.0, k2=55.0, damp=8.0, drag=.5, quad=.07, flut=.4, r=.03, limit=65, hits=("legs",))),
                 sit_coat={"coat.fwd": 82, "coat.side": 20, "coat.back": 52}, dead_coat={"coat.side": 14, "coat.fwd": -4, "coat.back": -15, "coat.back2": -8})


# ================================================================== SOREN
def soren():
    """1.74 m, the lodge keeper: broad, short-legged, pleased with it. Sleeves rolled, waistcoat open over the jersey, and an apron that hangs free before the thighs on
    the two front chains. The sheet leaves off the towel and the apron's strings; he has them from us: the towel over the belt at his right hip, the bow behind."""
    LINEN, RED, TAPE = sh("#E9E4DC"), sh("#B5483C"), sh("#B08E74")

    def wear(S, rig, cast, k):
        # the towel: four folds that lie over the apron's right edge, stiff across, so it swings with the apron and never folds into it
        rows = [.915, .872, .800, .720, .610, .575, .560, .545, .530, .490]
        low = {y: cast.ring(-42, max(y, .43))[2] for y in rows}
        fz = lambda y: float(np.interp(y, *zip(*sorted([(q[1], q[2]) for q in (rig.J["skirt_fr_1"], rig.J["skirt_fr_2"], rig.tips.get("skirt_fr", rig.J["skirt_fr_2"] - [0, .2, 0]))])))) + .020
        T = Sculpt()
        g = np.zeros((len(rows), 5, 3))
        for i, y in enumerate(rows):
            for j in range(5):
                x, yy = -.135 - .033 * j - .02 * max(0, .80 - y) * j / 4, y - (.020 if j > 2 else 0) * (y < .62)
                h = cast.front(x, max(yy, .735))[0]
                g[i, j] = [x, yy, max(fz(yy), h[2] + .012 if abs(h[0] - x) < .01 else -1) + (.011 if j % 2 else 0) * min(1, i / 3)]
        T.sheet(g, lambda i, j: RED if i in (5, 7) else dk(LINEN, .07) if j % 2 else LINEN, .008, ref=(0, .7, 0), w=lambda p: wmix({"hips": 1.0}, low[min(rows, key=lambda y: abs(y - p[1]))], float(xf.sm(.90, .80, p[1]))), top=True, inner=dk(LINEN, .14))
        S.add(T)
        # the strings run back under the belt and are tied in the middle
        kw = {"hips": .75, "coat_b_1": .25}
        m = Sculpt()
        strap(m, cast, [(a, .876) for a in range(57, 304, 19)], .024, .006, TAPE, .004, edge=lt(TAPE, .16))
        S.add(m)
        q = cast.ring(180, .872, .014)[0]
        for s in (1, -1):
            S.clump([q, q + [s * .040, .026, -.018], q + [s * .076, -.004, -.006]], [.020, .050, .016], [.008, .016, .008], (0, 0, -1), TAPE, kw)
            S.clump([q, q + [s * .016, -.080, -.018], q + [s * .036, -.185, -.022]], [.024, .040, .034], [.007, .009, .007], (0, 0, -1), lt(TAPE, .06), kw)
        S.block(q + [0, 0, -.006], (.030, .028, .022), dk(TAPE, .1), None, .005, w=kw)
    st = dict(tempo=.98, heavy=.8, leg_r=.05, sit_r=.125, stance={"aB.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "fB.x": .02, "fB.yaw": 10}, idle={"aL.abd": 24, "aR.abd": 22, "chest.pitch": -4, "spine.pitch": -3, "h.x": -.04, "fB.yaw": 12, "head.pitch": -2},
              gait=dict(walk=dict(sway=.055, roll=5, clean=-1, lean=1, abd=22, track=.3), run=dict(abd=26, clean=2, lean=6, elbow=(66, 18)), sprint=dict(abd=26, clean=5, lean=11)))

    def more(rig, S, st, cl, only):
        q = np.array([S.v[i] for i in {int(i) for f, p in zip(S.f, S.rest["piece"]) if p == "coat_l" for i in f[0]}])
        c = [rig.J["skirt_fl_1"], rig.J["skirt_fl_2"], [0, .40, rig.J["skirt_fl_2"][2]]]
        q = q[(q[:, 1] < c[0][1] - .03)]
        lie = q[:, 2] - np.interp(q[:, 1], [p[1] for p in c[::-1]], [p[2] for p in c[::-1]])
        xs = np.linspace(0, .20, 9)
        zs = [np.percentile(lie[np.abs(np.abs(q[:, 0]) - x) < .02], 30) for x in xs]
        print("apron lies at", np.round(zs, 3))
        clearance.apron(rig, S, cl, (.20, .27), lambda x: np.where(x < -.20, .012, np.interp(np.abs(x), xs, zs)), gap=.012)
    st["more"] = more
    return adopt("soren", st, wear, thigh_r=.100, shin_r=.100, sit_coat={"coat.fwd": 30, "coat.back": 38}, dead_coat={"coat.side": 14, "coat.fwd": -6, "coat.back": -13, "coat.back2": -8})
