#!/usr/bin/env python3
"""Paints game/assets/textures/cloudscape.png: one round of cumulus for the sky, original work, made of cut spheres.
  /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 tools/art/make_clouds.py     (needs numpy)
u: once round the horizon. v: height, sine of the elevation from TOP (first row) to LOW (last row); story_sky.gdshader uses the same two numbers.
r, g: which way the surface faces, right and up. b: how solid. a: how high in its own cloud, 0 at the flat underside, 1 at the crown."""
import os
import struct
import zlib
import numpy as np

W, H, TOP, LOW = 3072, 512, 0.62, -0.02
SS = 2
rng = np.random.default_rng(1871)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "textures", "cloudscape.png")


def cuts(n):
    """Directions of the planes a puff is cut into: even over the half that faces us, then shaken."""
    i = np.arange(n) + 0.5
    z = 1 - i / n * 0.98
    a = np.pi * (1 + 5 ** 0.5) * i + rng.uniform(0, 6.28)
    d = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1) + rng.normal(0, 0.10, (n, 3))
    return d / np.linalg.norm(d, axis=1)[:, None]


w, h = W * SS, H * SS
depth = np.full((h, w), -1e9, np.float32)
face = np.zeros((h, w, 2), np.float32)
crown = np.zeros((h, w), np.float32)
PER_Y = h / (TOP - LOW)                    # pixels per unit of sine
PER_X = w / (2 * np.pi)                    # pixels per radian


def puff(u, y, r, far, base, tall):
    """u radians, y sine, r radians; far: larger is nearer."""
    cx, cy, rx, ry = u * PER_X, (TOP - y) * PER_Y, r * PER_X * 1.30, r * PER_Y  # lying down a little
    x0, x1, y0, y1 = int(cx - rx) - 1, int(cx + rx) + 2, max(int(cy - ry) - 1, 0), min(int(cy + ry) + 2, h)
    if y1 <= y0:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    nx, ny = (gx - cx) / rx, (cy - gy) / ry
    rr = nx * nx + ny * ny
    ok = rr < 1
    nz = np.sqrt(np.maximum(1 - rr, 0))
    d = cuts(int(rng.integers(9, 17)))
    which = np.argmax(nx[..., None] * d[:, 0] + ny[..., None] * d[:, 1] + nz[..., None] * d[:, 2], axis=2)
    cut = d[which]
    z = far + nz * r
    under = (TOP - gy / PER_Y) > base + 0.006 * np.sin(gx * 0.004 + base * 90) + 0.003 * np.sin(gx * 0.013)  # a flat floor
    col = gx % w
    new = ok & under & (z > depth[gy, col])
    yy, xx = gy[new], col[new]
    depth[yy, xx] = z[new]
    soft = 0.40                             # planes, with a breath of the round shape left in them
    face[yy, xx, 0] = cut[new][:, 0] * (1 - soft) + nx[new] * soft
    face[yy, xx, 1] = cut[new][:, 1] * (1 - soft) + ny[new] * soft
    crown[yy, xx] = np.clip(((TOP - gy / PER_Y)[new] - base) / tall, 0, 1)


def cloud(u, base, wide, tall, far):
    """A heap: a few broad masses in front, and knuckles that look out from behind them along the outline, blown to one side."""
    towers = [(rng.uniform(-0.55, 0.5), rng.uniform(0.5, 1.0)) for _ in range(int(rng.integers(2, 4)))]
    profile = lambda t: max(0.24 * (1 - t * t), max(k * np.exp(-((t - c) / 0.34) ** 2) for c, k in towers)) * (1 - abs(t) ** 4)
    lean = rng.uniform(0.10, 0.30)
    stretch = wide / tall
    for _ in range(int(26 + 34 * stretch)):      # the rim
        t = rng.uniform(-1, 1)
        top = profile(t) * tall
        r = tall * rng.uniform(0.07, 0.15) * (1 - 0.45 * abs(t))
        puff(u + t * wide + lean * top, base + top - r * 0.25, r, far - 0.4, base, tall)
    for _ in range(int(14 + 9 * stretch)):       # the shoulders
        t = rng.uniform(-0.94, 0.94)
        top = profile(t) * tall
        r = min(tall * rng.uniform(0.17, 0.27), top * 0.75 + tall * 0.03)
        puff(u + t * wide + lean * top, base + top - r * 0.95, r, far - 0.2, base, tall)
    for _ in range(int(9 + 6 * stretch)):        # the body
        t = rng.uniform(-0.88, 0.88)
        top = profile(t) * tall
        r = min(tall * rng.uniform(0.28, 0.46), top * 0.8 + tall * 0.04)
        puff(u + t * wide + lean * top * 0.6, base + max(top * rng.uniform(0.15, 0.7) - r * 0.4, r * 0.1), r, far, base, tall)


# far to near: a low bank along the whole horizon, then heaps, then a few giants
for k in range(26):
    cloud(k / 26 * 2 * np.pi + rng.uniform(-0.12, 0.12), rng.uniform(0.018, 0.05), rng.uniform(0.10, 0.24), rng.uniform(0.03, 0.065), -3)
for k in range(12):
    cloud(k / 12 * 2 * np.pi + rng.uniform(-0.2, 0.2), rng.uniform(0.07, 0.15), rng.uniform(0.16, 0.32), rng.uniform(0.07, 0.13), -2)
for k in range(5):
    cloud(k / 5 * 2 * np.pi + rng.uniform(-0.3, 0.3), rng.uniform(0.17, 0.26), rng.uniform(0.34, 0.55), rng.uniform(0.14, 0.23), -1)

solid = (depth > -1e8).astype(np.float32)
small = lambda q: q.reshape(H, SS, W, SS, -1).mean((1, 3))
a = small(solid)[..., 0]
over = np.maximum(a, 1e-3)[..., None]
n = small(face * solid[..., None]) / over
c = small(crown * solid)[..., 0] / over[..., 0]
# colour outside the clouds is carried on from the nearest edge, so mipmaps have no dark rim
hole = a < 0.02
for _ in range(24):
    for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        near = np.roll(~hole, s, ax) & hole
        n[near] = np.roll(n, s, ax)[near]
        c[near] = np.roll(c, s, ax)[near]
        hole = hole & ~near
img = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, a, c], 2)
img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
rows = b"".join(b"\1" + np.concatenate([r[:1], np.diff(r.astype(np.int16), axis=0).astype(np.uint8)]).tobytes() for r in img)
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
open(OUT, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
print("cloudscape.png", W, H, os.path.getsize(OUT) // 1024, "KB, covered", round(float(a.mean()), 3))
