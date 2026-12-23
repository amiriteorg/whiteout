"""Mesh and skeleton and clips to GLB."""
import numpy as np
from wo.glb import Glb, FLOAT
from . import xf

SHORT = 5122


class Out(Glb):
    def accessor(self, arr, ctype, typ, target=None, norm=False, minmax=False):
        if ctype != SHORT:
            return super().accessor(arr, ctype, typ, target, norm, minmax)
        a = np.ascontiguousarray(np.clip(np.round(np.asarray(arr) * 32767), -32767, 32767), dtype="<i2")
        self.g["accessors"].append({"bufferView": self._view(a.tobytes()), "componentType": SHORT, "count": int(a.shape[0]), "type": typ, "normalized": True})
        return len(self.g["accessors"]) - 1

    def mesh(self, name, pos, nrm, col, idx, mat, joints=None, weights=None, uv=None):
        """uv: the mesh's own, for a picture. Without it, adds TEXCOORD_0: metres on the bind pose, seen along the axis each facet faces most (y: x,z; x: z,y; z: x,y). The painterly shader lays its
        brush strokes with them. A corner shared by facets that face different axes is doubled."""
        if uv is not None:
            i = super().mesh(name, pos, nrm, col, idx, mat, joints, weights)
            self.g["meshes"][i]["primitives"][0]["attributes"]["TEXCOORD_0"] = self.accessor(uv, FLOAT, "VEC2", 34962)
            return i
        pos, idx = np.asarray(pos, float), np.asarray(idx).reshape(-1, 3)
        fn = np.abs(np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]]))
        ax = np.where((fn[:, 1] >= fn[:, 0]) & (fn[:, 1] >= fn[:, 2]), 1, np.where(fn[:, 0] >= fn[:, 2], 0, 2))
        key, inv = np.unique(idx.reshape(-1) * 3 + np.repeat(ax, 3), return_inverse=True)
        src, a = key // 3, key % 3
        pick = lambda q: None if q is None else np.asarray(q)[src]
        p = pos[src]
        uv = np.where((a == 1)[:, None], p[:, [0, 2]], np.where((a == 0)[:, None], p[:, [2, 1]], p[:, [0, 1]]))
        i = super().mesh(name, p, pick(nrm), pick(col), inv.reshape(-1), mat, pick(joints), pick(weights))
        self.g["meshes"][i]["primitives"][0]["attributes"]["TEXCOORD_0"] = self.accessor(uv, FLOAT, "VEC2", 34962)
        return i

    def picture(self, mat, name, data, mime):
        """Gives material mat a colour texture."""
        self.g["images"] = [{"name": name, "bufferView": self._view(data), "mimeType": mime}]
        self.g["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
        self.g["textures"] = [{"source": 0, "sampler": 0}]
        self.g["materials"][mat]["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}

    def clip(self, name, t, tracks, thin=()):
        """tracks: [(node, path, array)]; tracks that never move keep a single key. thin: nodes that get along with every third key."""
        cache = {}

        def tm(a):
            k = np.asarray(a, float).tobytes()
            if k not in cache:
                cache[k] = self.accessor(np.asarray(a, float), FLOAT, "SCALAR", minmax=True)
            return cache[k]
        an = {"name": name, "samplers": [], "channels": []}
        for node, path, arr in tracks:
            arr = np.asarray(arr)
            if np.abs(arr - arr[:1]).max() < 1e-5:
                arr, tt = arr[:1], t[:1]
            elif node in thin and len(t) > 7:
                k = sorted(set(range(0, len(t), 3)) - {len(t) - 2} | {len(t) - 1})
                arr, tt = arr[k], np.asarray(t)[k]
            else:
                tt = t
            o = self.accessor(arr, SHORT, "VEC4") if path == "rotation" else self.accessor(arr, FLOAT, "VEC3")
            an["samplers"].append({"input": tm(tt), "output": o, "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node, "path": path}})
        self.g.setdefault("animations", []).append(an)


GEN = "WHITEOUT tools/art/characters"


def skinned(path, name, sculpt, skel, clips, trans=("hips",), ao=None, material="character", empties=(), thin=()):
    """clips: {name: {t, rot: {bone: (F,3,3) delta from rest}, pos: {bone: (F,3)}}}"""
    g = Out(GEN)
    p, n, c, tri, w = sculpt.bake(**(ao or dict(ao=True, dist=.22, rays=28, strength=.50, bias=.004, floor=.35)))
    idx = {b: i for i, b in enumerate(skel.names)}
    J = np.zeros((len(p), 4), int)
    W = np.zeros((len(p), 4))
    for i, d in enumerate(w):
        for k, (b, v) in enumerate(sorted(d.items(), key=lambda a: -a[1])[:4]):
            J[i, k], W[i, k] = idx[b], v
    W /= W.sum(1, keepdims=True)
    mat, image = g.material(material), getattr(sculpt, "image", None)
    if image:
        g.picture(mat, name + "_colour", image[0], image[1])
    mesh = g.mesh("Body", p, n, c, tri, mat, J, W, uv=sculpt.uv if image else None)
    top = g.node(name)
    nodes = {}
    for b in skel.names:
        R, t = skel.local_rest(b)
        kw = {"translation": [float(x) for x in t]}
        if np.abs(R - np.eye(3)).max() > 1e-9:
            kw["rotation"] = [float(x) for x in xf.quat(R)]
        par = skel.parent[b]
        nodes[b] = g.node(b, top if par is None else nodes[par], **kw)
    skin = g.skin([nodes[b] for b in skel.names], [skel.ibm(b) for b in skel.names], "Skin", nodes[skel.names[0]])
    g.node("Body", top, mesh=mesh, skin=skin)
    for nm, par, pos in empties:         # par: a bone that carries the empty, or None
        g.node(nm, top if par is None else nodes[par], translation=[float(x) for x in pos])
    for cn in clips:
        cl = clips[cn]
        tr = []
        for b in skel.names:
            if b not in cl["rot"]:
                continue
            Rl = skel.local_rest(b)[0]
            m = cl["rot"][b]
            if np.abs(Rl - np.eye(3)).max() > 1e-9:
                # delta is expressed with rest-parent axes; append the bone's own rest turn
                m = m @ Rl
            tr.append((nodes[b], "rotation", xf.quat(m)))
        for b, a in cl["pos"].items():
            tr.append((nodes[b], "translation", a))
        for b, a in cl.get("scale", {}).items():
            tr.append((nodes[b], "scale", a))
        g.clip(cn, cl["t"], tr, {nodes[b] for b in thin})
    g.save(path)
    return dict(triangles=int(len(tri)), vertices=int(len(p)), materials=1, bones=len(skel.names))


def static(path, name, sculpt, empties=(), ao=None, material="character", parts=()):
    """parts: [(node, pivot, sculpt about the pivot)] are further meshes that share the material, such as a lid."""
    g = Out(GEN)
    p, n, c, tri, _ = sculpt.bake(**(ao or dict(ao=True, dist=.12, rays=28, strength=.6, bias=.003, floor=.35)))
    mat = g.material(material)
    r = g.node(name, mesh=g.mesh(name, p, n, c, tri, mat))
    nt, nv = len(tri), len(p)
    for nm, pos, sc in parts:
        p, n, c, tri, _ = sc.bake(**(ao or dict(ao=True, dist=.12, rays=28, strength=.6, bias=.003, floor=.35)))
        g.node(nm, r, mesh=g.mesh(nm, p, n, c, tri, mat), translation=[float(x) for x in pos])
        nt, nv = nt + len(tri), nv + len(p)
    for nm, pos in empties:
        g.node(nm, r, translation=[float(x) for x in pos])
    g.save(path)
    return dict(triangles=int(nt), vertices=int(nv), materials=1, bones=0)
