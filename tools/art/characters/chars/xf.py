"""Batched rotation maths. Matrices are (..., 3, 3) acting on column vectors, angles are degrees, quaternions xyzw."""
import numpy as np

D2R = np.pi / 180.0


def _r(a, i, j):
    a = np.asarray(a, float) * D2R
    m = np.zeros(a.shape + (3, 3))
    m[..., 0, 0] = m[..., 1, 1] = m[..., 2, 2] = 1.0
    c, s = np.cos(a), np.sin(a)
    m[..., i, i] = m[..., j, j] = c
    m[..., i, j] = -s
    m[..., j, i] = s
    return m


def rx(a): return _r(a, 1, 2)
def ry(a): return _r(a, 2, 0)
def rz(a): return _r(a, 0, 1)


def axis(a, deg):
    """Turns of deg (F,) about the unit axis a."""
    t = np.asarray(deg, float) * D2R
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t)[..., None, None] * K + (1 - np.cos(t))[..., None, None] * (K @ K)


def ypr(yaw, pitch, roll):
    """yaw + turns left (+Z to +X), pitch + bends forward (+Y to +Z), roll + leans to the model's right (+Y to -X)."""
    return ry(yaw) @ rx(pitch) @ rz(roll)


def T(m): return np.swapaxes(m, -1, -2)


def mv(m, v): return np.einsum("...ij,...j->...i", m, v)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def frame_yz(y, z):
    """Rotation whose Y axis is y and whose Z axis is as close to z as possible."""
    y = unit(y)
    z = z - y * np.sum(y * z, -1, keepdims=True)
    z = unit(z)
    return np.stack([np.cross(y, z), y, z], -1)


def frame_zy(z, y):
    z = unit(z)
    y = unit(y - z * np.sum(y * z, -1, keepdims=True))
    return np.stack([np.cross(y, z), y, z], -1)


def between(a, b):
    """Smallest rotation taking a to b."""
    a, b = np.broadcast_arrays(unit(a), unit(b))
    v = np.cross(a, b)
    c = np.sum(a * b, -1)
    k = 1.0 / np.maximum(1.0 + c, 1e-6)
    m = np.zeros(c.shape + (3, 3))
    m[..., 0, 1], m[..., 0, 2] = -v[..., 2], v[..., 1]
    m[..., 1, 0], m[..., 1, 2] = v[..., 2], -v[..., 0]
    m[..., 2, 0], m[..., 2, 1] = -v[..., 1], v[..., 0]
    return np.eye(3) + m + m @ m * k[..., None, None]


def quat(m):
    """Matrix to xyzw, continuous in sign along the first axis."""
    m = np.asarray(m, float)
    q = np.empty(m.shape[:-2] + (4,))
    t = np.stack([1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2],
                  1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]], -1)
    k = np.argmax(t, -1)
    a, b, c = m[..., 2, 1], m[..., 0, 2], m[..., 1, 0]
    A, B, C = m[..., 1, 2], m[..., 2, 0], m[..., 0, 1]
    opts = [np.stack([t[..., 0], C + c, b + B, a - A], -1), np.stack([C + c, t[..., 1], A + a, b - B], -1),
            np.stack([b + B, A + a, t[..., 2], c - C], -1), np.stack([a - A, b - B, c - C, t[..., 3]], -1)]
    for i in range(4):
        q = np.where((k == i)[..., None], opts[i], q)
    q = unit(q)
    if q.ndim == 2:
        d = np.sum(q[1:] * q[:-1], -1)
        s = np.cumprod(np.where(d < 0, -1.0, 1.0))
        q[1:] *= s[:, None]
    return q


def mat(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def blend(a, b, w):
    """Normalised lerp of two rotation matrices, w in 0..1 per frame."""
    qa, qb = quat(a), quat(b)
    s = np.sign(np.sum(qa * qb, -1, keepdims=True))
    s[s == 0] = 1
    w = np.asarray(w, float)[..., None]
    return mat(unit(qa * (1 - w) + qb * s * w))


def pchip(t, y, x, loop=False):
    """Shape-preserving cubic: no overshoot, eases at every extreme. t sorted, y (n,), x query."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    if len(t) == 1:
        return np.full(np.shape(x), y[0])
    if loop:   # t[0]=0 and t[-1]=period with y equal
        P = t[-1] - t[0]
        t = np.concatenate([t[:-1] - P, t, t[1:] + P])
        y = np.concatenate([y[:-1], y, y[1:]])
    h = np.diff(t)
    d = np.diff(y) / h
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(h) - 1)
    s = (np.asarray(x, float) - t[i]) / h[i]
    s = np.clip(s, 0, 1)
    a, b = s * s * (3 - 2 * s), s * s * s
    return y[i] * (1 - a) + y[i + 1] * a + h[i] * (m[i] * (b - 2 * s * s + s) + m[i + 1] * (b - s * s))


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fold_chain(segs, back):
    """Local rotations that lay a wing chain along given directions. segs: [(span, trail)] per bone in model space for the left
    side; back: +1 when the rest trailing edge is -Z (birds), otherwise -Y (the glider). -> [R1, R2, R3]"""
    G, out = np.eye(3), []
    for span, trail in segs:
        x = unit(np.asarray(span, float))
        t = np.asarray(trail, float)
        t = unit(t - x * (t @ x))
        n = np.cross(x, t)                     # rest: X x (-Z) = Y, X x (-Y) = -Z
        M = np.stack([x, n, -t], 1) if back else np.stack([x, -t, -n], 1)
        out.append(G.T @ M)
        G = M
    return out
