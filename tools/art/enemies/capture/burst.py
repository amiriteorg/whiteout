"""Lays the chunks of a shards file out for a picture. burst.py IN.glb OUT.glb whole|apart|inside
apart: pushed away from the axis, a little turned. inside: all in rows, fracture side to the camera."""
import json
import math
import struct
import sys
b = open(sys.argv[1], "rb").read()
n = struct.unpack("<I", b[12:16])[0]
g = json.loads(b[20:20 + n])
K = [x for x in g["nodes"] if "mesh" in x]
top = max(k["translation"][1] for k in K)


def q(ax, a):
    s = math.sin(a / 2)
    return [ax[0] * s, ax[1] * s, ax[2] * s, math.cos(a / 2)]


for i, k in enumerate(K):
    x, y, z = k["translation"]
    if sys.argv[3] == "apart":
        d = .18 * top
        r = math.hypot(x, z)
        u = (x / r, z / r) if r > .06 else (0, 0)
        k["translation"] = [x + u[0] * d, y * 1.22, z + u[1] * d]
        k["rotation"] = q((u[1], 0, -u[0]), .35)
    elif sys.argv[3] == "inside":
        c = 4
        k["translation"] = [(i % c - 1.5) * .42 * top, (2.45 - i // c) * .42 * top, 0]
        k["rotation"] = q((0, 1, 0), math.pi - math.atan2(x, z) + .45)
j = json.dumps(g).encode()
j += b" " * (-len(j) % 4)
r = b[20 + n:]
open(sys.argv[2], "wb").write(struct.pack("<III", 0x46546C67, 2, 20 + len(j) + len(r)) + struct.pack("<II", len(j), 0x4E4F534A) + j + r)
