#!/usr/bin/env python3
"""Rounds the surface normals of finished GLBs, so light rolls over an edge instead of being cut by it.
  blender -b -P tools/art/soften.py -- FILE.glb ...     (or any Python with numpy: soften.py FILE.glb ...)
Geometry, colours, weights and clips are untouched. figure.gdshader puts the planes back in, as strongly as it wants to.
Running it twice gives the same file."""
import json
import struct
import sys
import numpy as np

CREASE = np.cos(np.radians(80.0))  # a sharper fold than this stays a fold
TYPES = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def rounded(pos, idx):
    tri = idx.reshape(-1, 3)
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    face = np.cross(b - a, c - a)
    area = np.linalg.norm(face, axis=1)
    unit = face / np.maximum(area, 1e-12)[:, None]
    # every corner weighs in with its angle times the area of its facet
    corner = np.zeros((len(tri), 3))
    for k, (p, q, r) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
        u, v = q - p, r - p
        d = (u * v).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1), 1e-12)
        corner[:, k] = np.arccos(np.clip(d, -1, 1)) * area
    own = np.zeros_like(pos)
    np.add.at(own, tri.reshape(-1), np.repeat(unit, 3, 0) * corner.reshape(-1, 1))
    own /= np.maximum(np.linalg.norm(own, axis=1), 1e-12)[:, None]
    place = np.unique(np.round(pos * 20000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    at = place[tri.reshape(-1)]                      # the place of every corner
    order = np.argsort(at, kind="stable")
    start = np.searchsorted(at[order], np.arange(place.max() + 2))
    out = own.copy()
    for v in range(len(pos)):
        near = order[start[place[v]]:start[place[v] + 1]]
        if len(near) == 0:
            continue
        n = unit[near // 3]
        keep = n @ own[v] > CREASE
        s = (n * (corner.reshape(-1)[near] * keep)[:, None]).sum(0)
        l = np.linalg.norm(s)
        if l > 1e-12:
            out[v] = s / l
    return out


def soften(path):
    raw = open(path, "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + size])
    start = 28 + size
    data = bytearray(raw)

    def span(i):
        acc = doc["accessors"][i]
        view = doc["bufferViews"][acc["bufferView"]]
        assert "byteStride" not in view or view["byteStride"] == np.dtype(TYPES[acc["componentType"]]).itemsize * WIDTH[acc["type"]], path
        return start + view.get("byteOffset", 0) + acc.get("byteOffset", 0), acc["count"], WIDTH[acc["type"]], TYPES[acc["componentType"]]

    def read(i):
        at, count, width, kind = span(i)
        return np.frombuffer(raw, kind, count * width, at).reshape(count, width)

    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            n = part["attributes"]["NORMAL"]
            at, count, _, kind = span(n)
            assert kind == "<f4", path
            new = rounded(read(part["attributes"]["POSITION"]).astype(float), read(part["indices"]).reshape(-1).astype(int))
            data[at:at + count * 12] = new.astype("<f4").tobytes()
    open(path, "wb").write(data)


if __name__ == "__main__":
    for f in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]):
        soften(f)
        print("softened", f.rsplit("/", 1)[-1])
