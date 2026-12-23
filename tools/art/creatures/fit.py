"""Fits the masses of a form to the outlines of its turnaround sheet, and writes beasts/forms/<name>.json.

  Blender -b --python-exit-code 1 -P fit.py -- NAME SUBJECT [rounds]

NAME: a module in beasts/ with `form()`. SUBJECT: a row in ../likeness.py. The drawing's front and back outlines give widths, its two sides
give profiles; the legs that stand apart in the side view are kept apart by the form's `stag`. What the outlines do not show stays as laid out."""
import os
import sys
import importlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import beasts  # noqa: E402,F401
from beasts.form import fold, MIR  # noqa: E402
LK = os.path.join(HERE, "..", "likeness.py")
_src = open(LK).read()
lk = {"__file__": LK, "__name__": "likeness"}
exec(compile(_src[:_src.rindex("\nmain()")], LK, "exec"), lk)


HIDDEN = None


def shift(m, s, P, form):
    """A staggered leg: whole below the hock, nothing at the hip."""
    a = form.stag.get(m.leg, 0.0) * s
    if m.egg:
        return P - [0, 0, a]
    top, low = m.n[0, 1], m.n[form.knee, 1]
    return P - np.stack([0 * P[:, 0], 0 * P[:, 0], a * np.clip((top - P[:, 1]) / (top - low), 0, 1)], 1)


def unseen(m, view):
    """What stands behind the rest is left out: hind legs and tail from the front, forelegs from the back. A module may say otherwise: HIDDEN = {view: (names of masses or legs,)}."""
    if HIDDEN is not None:
        return any(m.name.startswith(h) for h in HIDDEN.get(view, ()))
    return view == "front" and (m.leg == "hind" or m.name.startswith("tail")) or view == "back" and m.leg == "front"


def values(form, P, view):
    E, side = [], view == "side"
    for m, s in form.each():
        if unseen(m, view):
            continue
        Q = shift(m, -s, P, form) if side and m.leg else P
        E.append((m, m.d(Q if s > 0 else Q * MIR)))
    return E


def total(E):
    out = None
    for m, e in E:
        out = fold(out, e, m)
    return out


def outline(mask, tall, floor, cx, sgn, step, trim):
    """Points on the outline in shares of the height, and which way is out."""
    m = mask.copy()
    for _ in range(trim):
        m[1:-1, 1:-1] &= mask_n(m, all_=True)
    for _ in range(trim):
        m[1:-1, 1:-1] |= mask_n(m, all_=False)
    f = np.pad(m, 1).astype(float)
    g = f.copy()
    for _ in range(3):
        g[1:-1, 1:-1] = (g[1:-1, 1:-1] * 4 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 8
    g = g[1:-1, 1:-1]
    pts = []
    for ax in (0, 1):
        a, b = (g[:-1], g[1:]) if ax == 0 else (g[:, :-1], g[:, 1:])
        for i, j in np.argwhere((a > .5) != (b > .5)):
            t = (a[i, j] - .5) / (a[i, j] - b[i, j])
            pts.append((i + t, j) if ax == 0 else (i, j + t))
    pts = np.array(pts)[::step]
    return np.stack([(pts[:, 1] + .5 - cx) * sgn, floor - pts[:, 0] - .5], 1) / tall


def mask_n(m, all_):
    n = [m[:-2, 1:-1], m[2:, 1:-1], m[1:-1, :-2], m[1:-1, 2:]]
    return np.logical_and.reduce(n) if all_ else np.logical_or.reduce(n)


def views(subject, trim=0, step=3):
    v = lk["drawing"](subject)
    bx = [lk["box"](m) for _, m in v]
    tall = max(b[1] - b[0] for b in bx)
    out = []
    for i, sgn in ((0, 1), (2, 1), (1, -1), (3, 1)):
        m = v[i][1]
        b = bx[i]
        if i in (0, 2):                     # the axis of symmetry
            best, cx = -1, 0
            for c2 in range(b[2] + b[3] - 40, b[2] + b[3] + 41):
                x = np.arange(m.shape[1])
                y = c2 - x
                ok = (y >= 0) & (y < m.shape[1])
                k = np.zeros_like(m)
                k[:, x[ok]] = m[:, y[ok]]
                s = (k & m).sum() / (k | m).sum()
                if s > best:
                    best, cx = s, (c2 + 1) / 2
        else:
            cx = (b[2] + b[3]) / 2
        out.append(({0: "front", 2: "back"}.get(i, "side"), outline(m, tall, b[1], cx, sgn, step, trim)))
    return out


def fit(form, subject, rounds=30, hold=.05, trim=1, step=3, lock=()):
    V = views(subject, trim, step)
    seen = {v: np.concatenate([p for s, p in V if s == v]) for v in ("side", "front", "back")}
    lo = np.min([m.box()[0] for m, _ in form.each()], 0) - .05
    hi = np.max([m.box()[1] for m, _ in form.each()], 0) + .05
    hi[0] = max(hi[0], -lo[0])
    depth = lambda v: np.linspace(-hi[0], hi[0], 41) if v == "side" else np.linspace(lo[2], hi[2], 61)

    def place(pts, sd, t):
        t = np.broadcast_to(t, (len(pts),))
        return np.stack([t, pts[:, 1], pts[:, 0]], 1) if sd == "side" else np.stack([pts[:, 0], pts[:, 1], t], 1)
    par = []
    for m in form.p:
        if m.name in lock:
            continue
        for idx in np.ndindex(m.n.shape):
            c = idx[-1]
            if c == 0 and abs(m.n[idx]) < 1e-9:
                continue
            par.append((m, idx, c >= 3))
    legs = sorted(form.stag)
    p0 = np.array([m.n[i] for m, i, _ in par] + [form.stag[k] for k in legs])

    def put(p):
        for (m, i, r), x in zip(par, p):
            m.n[i] = max(x, .008) if r else x
        for k, x in zip(legs, p[len(par):]):
            form.stag[k] = x
    p, lam = p0.copy(), 1.0

    def near():
        """The point along each line of sight that comes closest to the form."""
        o = []
        for sd, pts in seen.items():
            best = None
            for t in depth(sd):
                d = total(values(form, place(pts, sd, t), sd))
                best = (d, np.full(len(pts), t)) if best is None else (np.minimum(best[0], d), np.where(d < best[0], t, best[1]))
            h = depth(sd)[1] - depth(sd)[0]
            t, d0 = best[1], best[0]
            for h in (h / 2, h / 4, h / 8):
                for s in (-h, h):
                    d = total(values(form, place(pts, sd, t + s), sd))
                    t, d0 = np.where(d < d0, t + s, t), np.minimum(d0, d)
            o.append((sd, place(pts, sd, t)))
        return o
    cost = lambda r, p: (np.minimum(np.abs(r), .06) ** 2).sum() + hold ** 2 * ((p - p0) ** 2).sum() * 100
    for it in range(rounds):
        put(p)
        N = near()
        R, Js = [], []
        for sd, P in N:
            E = values(form, P, sd)
            r = total(E)
            J = np.zeros((len(P), len(p)))
            for q, (m, i, _) in enumerate(par):
                if unseen(m, sd):
                    continue
                x, h = m.n[i], 1e-4
                m.n[i] = x + h
                E2 = [(n, (n.d((lambda Q: Q if s > 0 else Q * MIR)(shift(n, -s, P, form) if sd == "side" and n.leg else P)) if n is m else e)) for (n, s), (_, e) in zip([a for a in form.each() if not unseen(a[0], sd)], E)]
                J[:, q] = (total(E2) - r) / h
                m.n[i] = x
            if sd == "side":
                for q, k in enumerate(legs):
                    x = form.stag[k]
                    form.stag[k] = x + 1e-4
                    J[:, len(par) + q] = (total(values(form, P, sd)) - r) / 1e-4
                    form.stag[k] = x
            R.append(r)
            Js.append(J)
        r, J = np.concatenate(R), np.concatenate(Js)
        w = 1 / np.maximum(1, np.abs(r) / .02)          # what is far off pulls no harder than what is a little off
        c0 = cost(r, p)
        A = J.T @ (J * w[:, None])
        g = J.T @ (w * r) + hold ** 2 * 100 * (p - p0)
        for _ in range(6):
            st = np.linalg.solve(A + np.eye(len(p)) * (hold ** 2 * 100 + lam), -g)
            st = np.clip(st, -.03, .03)
            put(p + st)
            r2 = np.concatenate([total(values(form, P, sd)) for sd, P in N])
            if cost(r2, p + st) < c0:
                p, lam = p + st, lam * .4
                break
            lam *= 4
        else:
            put(p)
            break
        if it % 5 == 0 or it == rounds - 1:
            print("  round %2d: mean gap %.4f, worst %.3f" % (it, np.abs(r2).mean(), np.abs(r2).max()), flush=True)
    put(p)
    return form


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    m = importlib.import_module("beasts." + a[0])
    HIDDEN = getattr(m, "HIDDEN", None)
    f = m.form()
    if "fresh" not in a:
        f.load()
    fit(f, a[1], int(a[2]) if len(a) > 2 else 30, **getattr(m, "FIT", {})).save()
    print("fitted", a[0], {k: round(v, 3) for k, v in f.stag.items()})
