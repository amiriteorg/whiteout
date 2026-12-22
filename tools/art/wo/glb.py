"""Minimal deterministic GLB writer: float32 positions/normals, linear unorm8 COLOR_0, skins, animations."""
import json
import struct
import numpy as np

FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125


class Glb:
    def __init__(self, generator):
        self.bin = bytearray()
        self.g = {"asset": {"version": "2.0", "generator": generator}, "scene": 0,
                  "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "materials": [],
                  "accessors": [], "bufferViews": []}

    def _view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.g["bufferViews"].append(v)
        return len(self.g["bufferViews"]) - 1

    def accessor(self, arr, ctype, typ, target=None, norm=False, minmax=False):
        dt = {FLOAT: "<f4", UBYTE: "u1", USHORT: "<u2", UINT: "<u4"}[ctype]
        a = np.ascontiguousarray(arr, dtype=dt)
        acc = {"bufferView": self._view(a.tobytes(), target), "componentType": ctype,
               "count": int(a.shape[0]), "type": typ}
        if norm:
            acc["normalized"] = True
        if minmax:
            b = a.reshape(a.shape[0], -1)
            acc["min"] = [float(x) for x in b.min(0)]
            acc["max"] = [float(x) for x in b.max(0)]
        self.g["accessors"].append(acc)
        return len(self.g["accessors"]) - 1

    def material(self, name, unlit=False, double=False, rough=1.0):
        m = {"name": name, "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1],
                                                     "metallicFactor": 0.0, "roughnessFactor": rough}}
        if double:
            m["doubleSided"] = True
        if unlit:
            m["extensions"] = {"KHR_materials_unlit": {}}
            self.g["extensionsUsed"] = ["KHR_materials_unlit"]
        self.g["materials"].append(m)
        return len(self.g["materials"]) - 1

    def mesh(self, name, pos, nrm, col, idx, mat, joints=None, weights=None):
        att = {"POSITION": self.accessor(pos, FLOAT, "VEC3", 34962, minmax=True),
               "NORMAL": self.accessor(nrm, FLOAT, "VEC3", 34962)}
        if col is not None:
            c = np.clip(np.round(np.asarray(col) * 255), 0, 255)
            att["COLOR_0"] = self.accessor(c, UBYTE, "VEC4", 34962, norm=True)
        if joints is not None:
            att["JOINTS_0"] = self.accessor(joints, UBYTE, "VEC4", 34962)
            att["WEIGHTS_0"] = self.accessor(weights, FLOAT, "VEC4", 34962)
        it = USHORT if len(pos) < 65535 else UINT
        prim = {"attributes": att, "indices": self.accessor(np.asarray(idx).reshape(-1), it, "SCALAR", 34963),
                "mode": 4}
        if mat is not None:
            prim["material"] = mat
        self.g["meshes"].append({"name": name, "primitives": [prim]})
        return len(self.g["meshes"]) - 1

    def node(self, name, parent=None, **kw):
        n = {"name": name}
        n.update(kw)
        self.g["nodes"].append(n)
        i = len(self.g["nodes"]) - 1
        if parent is None:
            self.g["scenes"][0]["nodes"].append(i)
        else:
            self.g["nodes"][parent].setdefault("children", []).append(i)
        return i

    def skin(self, joints, ibm, name, skeleton=None):
        # glTF matrices are column-major
        m = np.stack([np.asarray(x).T.reshape(16) for x in ibm])
        s = {"name": name, "joints": joints, "inverseBindMatrices": self.accessor(m, FLOAT, "MAT4")}
        if skeleton is not None:
            s["skeleton"] = skeleton
        self.g.setdefault("skins", []).append(s)
        return len(self.g["skins"]) - 1

    def animation(self, name, times, tracks):
        """tracks: list of (node, path, array)"""
        t = self.accessor(np.asarray(times), FLOAT, "SCALAR", minmax=True)
        an = {"name": name, "samplers": [], "channels": []}
        for node, path, arr in tracks:
            o = self.accessor(arr, FLOAT, "VEC4" if path == "rotation" else "VEC3")
            an["samplers"].append({"input": t, "output": o, "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node, "path": path}})
        self.g.setdefault("animations", []).append(an)

    def save(self, path):
        g = {k: v for k, v in self.g.items() if v != []}
        while len(self.bin) % 4:
            self.bin.append(0)
        g["buffers"] = [{"byteLength": len(self.bin)}]
        j = json.dumps(g, separators=(",", ":"), sort_keys=True).encode()
        j += b" " * (-len(j) % 4)
        out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(self.bin))
        out += struct.pack("<I4s", len(j), b"JSON") + j
        out += struct.pack("<I4s", len(self.bin), b"BIN\0") + bytes(self.bin)
        with open(path, "wb") as f:
            f.write(out)
