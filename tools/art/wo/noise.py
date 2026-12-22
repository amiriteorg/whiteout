"""Deterministic value noise on numpy arrays."""
import numpy as np


def _h(ix, iz, seed):
    n = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def value(x, z, scale, seed=0):
    x, z = np.asarray(x, float) / scale, np.asarray(z, float) / scale
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10)
    a, b = _h(ix, iz, seed), _h(ix + 1, iz, seed)
    c, d = _h(ix, iz + 1, seed), _h(ix + 1, iz + 1, seed)
    return ((a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz) * 2 - 1


def fbm(x, z, scale, oct=3, seed=0):
    s, a, t = 0, 1.0, 0
    for i in range(oct):
        s = s + a * value(x, z, scale / 2 ** i, seed + i * 17)
        t += a
        a *= 0.5
    return s / t


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
