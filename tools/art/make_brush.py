"""Paints game/assets/textures/brush.png, the one texture every painted surface shares. Tiles both ways.
R  overlapping dabs of a flat brush, each its own value      G  ragged dry-brush edge, for breaking the line between light and shade
B  short bristle grain                                       A  big soft washes of pigment
Run: Blender -b --factory-startup -P tools/art/make_brush.py
"""
import os
import struct
import zlib
import numpy as np

N = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "textures", "brush.png")
r = np.random.default_rng(20261223)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def wash(cells, octaves=4):
    """Tiling value noise."""
    out, amp, tot = np.zeros((N, N)), 1.0, 0.0
    for o in range(octaves):
        c = cells << o
        g = r.uniform(0, 1, (c, c))
        x = np.arange(N) / N * c
        i = x.astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        a = g[np.ix_(i % c, i % c)]; b = g[np.ix_(i % c, (i + 1) % c)]; d = g[np.ix_((i + 1) % c, i % c)]; e = g[np.ix_((i + 1) % c, (i + 1) % c)]
        fx, fy = f[None, :], f[:, None]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (d * (1 - fx) + e * fx) * fy)
        tot += amp
        amp *= 0.5
    return out / tot


def dabs(canvas, count, length, width, angle, spread, cover, value):
    """Lays strokes over one another. A stroke is a bar with bristle streaks along it and a worn far end."""
    for _ in range(count):
        L, W = r.uniform(*length), r.uniform(*width)
        a = angle + r.normal(0, spread)
        cx, cy = r.uniform(0, N, 2)
        R = int(L * 0.75 + W) + 2
        ys, xs = np.mgrid[-R:R + 1, -R:R + 1]
        u = xs * np.cos(a) + ys * np.sin(a)
        v = -xs * np.sin(a) + ys * np.cos(a) + r.uniform(-0.12, 0.12) * u * u / L     # a slight bend in the wrist
        k = 24
        bristle = np.interp((v / W + 0.5) * k, np.arange(k + 1), r.uniform(0.0, 1.0, k + 1))
        end = L * (0.36 + 0.14 * bristle)
        body = smooth(1.5, -1.0, np.abs(v) - W * 0.5) * smooth(2.0, -2.0, u - end) * smooth(2.0, -2.0, -u - L * (0.40 + 0.08 * bristle))
        alpha = body * (cover[0] + (cover[1] - cover[0]) * bristle)
        val = value(cx, cy) + 0.05 * (bristle - 0.5)
        yi, xi = (int(cy) + ys) % N, (int(cx) + xs) % N
        canvas[yi, xi] = canvas[yi, xi] * (1 - alpha) + val * alpha


def level(c, spread):
    c = (c - c.mean()) / c.std()
    return np.clip(0.5 + c * spread, 0, 1)


big = wash(3, 4)
field = level(wash(5, 3), 0.16)
R = np.full((N, N), 0.5)
dabs(R, 1500, (70, 130), (20, 38), 0.42, 0.42, (0.55, 0.95), lambda x, y: field[int(y) % N, int(x) % N] + r.normal(0, 0.13))
dabs(R, 1300, (34, 74), (9, 20), 0.42, 0.55, (0.35, 0.90), lambda x, y: field[int(y) % N, int(x) % N] + r.normal(0, 0.15))
G = np.full((N, N), 0.5)
dabs(G, 2600, (40, 110), (5, 14), 0.30, 0.50, (0.10, 1.00), lambda x, y: r.uniform(0, 1))
B = np.full((N, N), 0.5)
dabs(B, 7000, (14, 34), (2, 4), 0.42, 0.6, (0.3, 0.9), lambda x, y: r.uniform(0, 1))
px = np.stack([level(R, 0.17), level(G, 0.20), level(B, 0.18), level(big, 0.19)], -1)
px = (px * 255 + 0.5).astype(np.uint8)
raw = b"".join(b"\0" + row.tobytes() for row in px)
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
with open(OUT, "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
print("brush.png", os.path.getsize(OUT))
