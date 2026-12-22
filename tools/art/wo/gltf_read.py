"""Read triangles back out of our own GLBs (stdlib + numpy)."""
import json
import struct
import numpy as np


def load(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    g = json.loads(d[20:20 + n])
    return g, d[20 + n + 8:]


def acc(g, b, i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    dt = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
    k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    r = np.frombuffer(b, dt, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0))
    return r.reshape(-1, k) if k > 1 else r


def load_tris(path, prefix=""):
    g, b = load(path)
    vs, fs, o = [], [], 0
    for n in g["nodes"]:
        if "mesh" in n and n["name"].startswith(prefix):
            p = g["meshes"][n["mesh"]]["primitives"][0]
            v = acc(g, b, p["attributes"]["POSITION"])
            vs.append(v)
            fs.append(acc(g, b, p["indices"]).reshape(-1, 3).astype(int) + o)
            o += len(v)
    return np.concatenate(vs), np.concatenate(fs)
