"""Keep long coats off the legs. After a clip is baked, every frame is tested: points of the coat against tapered capsules
around thigh, shin and foot. Where a leg would come through, the coat bone turns outwards until it does not."""
import numpy as np
from . import xf
from .combat import UPPER          # there the legs stand still and the coat already hangs clear of them

CH = ("coat_l", "coat_r", "coat_b")
MARGIN = .017
FLAT = ("roll", "dead", "slide", "glide", "hang", "flap", "glide_l", "glide_r", "glide_dive", "glide_flare", "plunge")          # lying down or flying: cloth has nowhere to hang
STILL = ("sit", "strike", "windup", "throw", "revive", "downed", "interact", "land_hard", "plant", "open", "slam", "mantle", "plunge_land")
CAP = 1.15          # radians, most any coat bone may turn


def _rot(w):
    """Rotation vectors (F,3) to matrices."""
    a = np.linalg.norm(w, axis=-1)
    k = w / np.maximum(a, 1e-9)[..., None]
    K = np.zeros(w.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0] = -k[..., 2], k[..., 1], k[..., 2]
    K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -k[..., 0], -k[..., 1], k[..., 0]
    s, c = np.sin(a)[..., None, None], np.cos(a)[..., None, None]
    return np.eye(3) + s * K + (1 - c) * K @ K


def _samples(rig, S):
    """Coat vertices and facet centres with their weights. The loose tails count as the panel they hang from; trail.run poses them afterwards."""
    up = {}
    for c in rig.d.get("trails", ()):
        if c["cloth"] == "skirt":
            up.update({"%s_%d" % (c["name"], i + 1): c["parent"] for i in range(len(c["joints"]))})
    def panel(w):
        o = {}
        for b, v in w.items():
            o[up.get(b, b)] = o.get(up.get(b, b), 0) + v
        return o
    SW = [panel(w) for w in S.w]
    coat = [sum(v for b, v in w.items() if b.startswith("coat")) for w in SW]
    P, W = [], []
    for v, w, c in zip(S.v, SW, coat):
        if c > .25:
            P.append(np.array(v, float)), W.append(w)
    for f in S.f:
        ix = list(f[0])
        if min(coat[i] for i in ix) > .15:
            m = {}
            for i in ix:
                for b, v in SW[i].items():
                    m[b] = m.get(b, 0) + v / len(ix)
            P.append(np.mean([S.v[i] for i in ix], 0)), W.append(m)
    thin = rig.d.get("thin")          # a dense mesh: one place in every cell of this size speaks for its neighbours
    if thin and P:
        k = np.unique(np.round(np.array(P) / thin).astype(int), axis=0, return_index=True)[1]
        P, W = [P[i] for i in k], [W[i] for i in k]
    return np.array(P), W


def _legs(rig, S):
    """Capsules: (bone, start, end, radii at 9 stations), from the leg meshes themselves."""
    d = rig.d
    out = []
    V = np.array(S.v)
    dom = [max(w.items(), key=lambda a: a[1])[0] for w in S.w]
    for k in "lr":
        ul, ll, ft = ("%s_%s" % (n, k) for n in ("upper_leg", "lower_leg", "foot"))
        toe = np.array([rig.J[ft][0], d["toe_y"] + .02, d["toe"]])
        for b, a, e in ((ul, rig.J[ul], rig.J[ll]), (ll, rig.J[ll], rig.J[ft]), (ft, rig.J[ft] * [1, .7, 1], toe)):
            q = V[[i for i, n in enumerate(dom) if n == b]]
            ax = e - a
            u = (q - a) @ ax / (ax @ ax)
            r = np.linalg.norm(q - a - np.clip(u, 0, 1)[:, None] * ax, axis=1)
            st = np.linspace(0, 1, 9)
            rad = np.array([np.percentile(r[np.abs(u - s) < .16], 85) if (np.abs(u - s) < .16).sum() > 2 else np.nan for s in st])
            ok = ~np.isnan(rad)
            rad = np.interp(st, st[ok], rad[ok]) if ok.any() else np.full(9, .04)
            out.append((b, a, e, np.minimum(rad, .14)))
    return out


def _exit(p, n, a, e, rad):
    """How far each point must travel along n to leave the capsule a-e. p (F,N,3), n (F,N,3), a and e (F,3)."""
    ax = (e - a)[:, None]
    L2 = (ax ** 2).sum(-1)
    # radius from where the ray passes closest to the axis
    npar = (n * ax).sum(-1) / L2
    m = p - a[:, None]
    mpar = (m * ax).sum(-1) / L2
    np_, mp = n - npar[..., None] * ax, m - mpar[..., None] * ax
    A, B = (np_ ** 2).sum(-1), (np_ * mp).sum(-1)
    s0 = np.clip(-B / np.maximum(A, 1e-6), 0, .3)
    u = np.clip(mpar + s0 * npar, 0, 1)
    r = np.interp(u, np.linspace(0, 1, 9), rad) + MARGIN
    disc = B * B - A * ((mp ** 2).sum(-1) - r * r)
    s = np.where((disc > 0) & (A > .05), (-B + np.sqrt(np.maximum(disc, 0))) / np.maximum(A, 1e-6), 0)
    ue = mpar + s * npar
    s = np.where((ue > -.05) & (ue < 1.08), s, 0)
    return np.clip(s, 0, .30)


LAID = ("slide", "sit", "dead")                    # an open coat is laid by hand in these
ASTRIDE = ("ride", "ride_fast", "mount")


def clear(rig, S, cl, skip=()):
    skip = tuple(skip) + tuple(UPPER) + ASTRIDE + (LAID if rig.d.get("coat_open") else ())
    P0, W = _samples(rig, S)
    if len(P0) == 0:
        return
    legs = _legs(rig, S)
    # outward normals at rest: radial, on the ellipse of the skirt
    N0 = P0 * [1, 0, 1.25]
    N0 = N0 / np.linalg.norm(N0, axis=1, keepdims=True)
    bones = sorted({b for w in W for b in w})
    M = np.array([[w.get(b, 0.0) for b in bones] for w in W])
    M /= M.sum(1, keepdims=True)
    GW = np.array([[sum(w.get("%s_%d" % (c, i), 0) for i in (1, 2)) for c in CH] for w in W])
    own = GW.argmax(1)
    rest = {b: _exit(P0[None], N0[None], a[None], e[None], r)[0] for b, a, e, r in legs}
    for name, c in cl.items():
        if name in skip:
            continue
        F = len(c["t"])
        G = {b: c["G"][b].copy() if c["G"][b].ndim == 3 else np.broadcast_to(c["G"][b], (F, 3, 3)).copy() for b in rig.names}
        X = {b: np.array(c["X"][b]) for b in rig.names}
        G0 = {b: G[b].copy() for q in CH for b in (q + "_1", q + "_2")}
        X0 = {q: X[q + "_2"].copy() for q in CH}
        om = {q: np.zeros((F, 3)) for q in CH}

        def pose():
            for q in CH:
                R = _rot(om[q])
                G[q + "_1"] = R @ G0[q + "_1"]
                G[q + "_2"] = R @ G0[q + "_2"]
                X[q + "_2"] = X[q + "_1"] + xf.mv(R, X0[q] - X[q + "_1"])

        def depth():
            p, n = np.zeros((F, len(P0), 3)), np.zeros((F, len(P0), 3))
            for i, b in enumerate(bones):
                j = np.nonzero(M[:, i])[0]
                p[:, j] += M[j, i][None, :, None] * (X[b][:, None] + np.einsum("fab,nb->fna", G[b], P0[j] - rig.J[b]))
                n[:, j] += M[j, i][None, :, None] * np.einsum("fab,nb->fna", G[b], N0[j])
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
            s = np.zeros((F, len(P0)))
            for b, a, e, r in legs:
                wa, we = X[b] + xf.mv(G[b], a - rig.J[b]), X[b] + xf.mv(G[b], e - rig.J[b])
                s = np.maximum(s, _exit(p, n, wa, we, r) - rest[b])
            return p, n, s

        def push(iters):
            for _ in range(iters):
                p, n, s = depth()
                if s.max() < .003:
                    break
                for g, q in enumerate(CH):
                    j = np.nonzero(own == g)[0]
                    if not len(j):
                        continue
                    r = p[:, j] - X[q + "_1"][:, None]
                    t = np.cross(r, n[:, j])
                    # points close under the belt have no lever: they cannot ask for a big turn
                    lv = np.linalg.norm(t, axis=-1)
                    ask = np.where(lv > .10, s[:, j] / np.maximum(lv * GW[j, g], .05), 0)
                    k = ask.argmax(1)
                    f = np.arange(F)
                    om[q] += .8 * np.minimum(ask[f, k], .5)[:, None] * t[f, k] / np.maximum(lv[f, k], 1e-6)[:, None]
                    a = np.linalg.norm(om[q], axis=1, keepdims=True)
                    om[q] *= np.minimum(1, (.22 if name == "dead" else CAP) / np.maximum(a, 1e-9))
                pose()

        def relax():
            """Take back whatever turn does not buy clearance: cloth should lift no more than the leg asks."""
            for g, q in enumerate(CH):
                j = np.nonzero(own == g)[0]
                if not len(j):
                    continue
                full = om[q].copy()
                top = lambda: np.sort(depth()[2][:, j], 1)[:, -min(4, len(j)):].mean(1)
                goal = np.maximum(top(), .004) + .008
                k = np.ones(F)
                for f_ in (.85, .7, .55, .4, .25, .1, 0.0):
                    om[q] = full * f_
                    pose()
                    k = np.where((top() <= goal) & (k > f_), f_, k)
                om[q] = full * k[:, None]
                pose()

        before = float(depth()[2].max())
        push(14)
        relax()
        for _ in range(2):          # no popping: ease in and out over neighbouring frames, then make sure again
            for q in CH:
                if c["loop"]:
                    w = om[q][:-1]
                    w = (np.roll(w, 2, 0) + 2 * np.roll(w, 1, 0) + 3 * w + 2 * np.roll(w, -1, 0) + np.roll(w, -2, 0)) / 9
                    om[q] = np.concatenate([w, w[:1]])
                else:
                    w = np.pad(om[q], ((2, 2), (0, 0)), mode="edge")
                    om[q] = (w[:-4] + 2 * w[1:-3] + 3 * w[2:-2] + 2 * w[3:-1] + w[4:]) / 9
            pose()
            push(3)
        if name not in FLAT:       # below a lifted knee the cloth hangs down again, as far as the shins let it
            for g, q in enumerate(CH[:2]):
                jj = np.nonzero(own == g)[0]
                ax = np.broadcast_to(G["hips"][..., 0], (F, 3))
                base = G[q + "_2"].copy()
                rest_d = rig.tips[q] - rig.J[q + "_2"]
                d = xf.mv(base, np.broadcast_to(rest_d / np.linalg.norm(rest_d), (F, 3)))
                fw = xf.unit(G["hips"][..., 2] * [1, 0, 1])
                want = np.clip(np.degrees(np.arctan2((d * fw).sum(1), -d[:, 1])) - 14, 0, 80) * (1 if name in STILL else .7)
                ref = np.maximum(depth()[2][:, jj].max(1), 0) + .012
                hang, live = np.zeros(F), np.ones(F, bool)
                for k_ in np.linspace(.1, 1, 10):
                    G[q + "_2"] = _rot(ax * np.radians(want * k_)[:, None]) @ base
                    live &= depth()[2][:, jj].max(1) < ref
                    hang[live] = (want * k_)[live]
                pad = (lambda v: np.concatenate([v[-4:-1], v, v[1:4]])) if c["loop"] else (lambda v: np.pad(v, 3, mode="edge"))
                h = pad(hang)
                h = np.minimum(np.minimum(np.roll(h, 1), np.roll(h, -1)), h)
                hang = np.convolve(h, np.array([1, 2, 3, 2, 1]) / 9, "same")[3:-3]
                if c["loop"]:
                    hang[-1] = hang[0]
                G[q + "_2"] = _rot(ax * np.radians(hang)[:, None]) @ base
        s = depth()[2]
        c["rep"]["coat_before"], c["rep"]["coat_after"] = before, float(s.max())
        c["rep"]["coat_bad"] = float((s > .012).mean())
        for q in CH:
            c["G"][q + "_1"], c["G"][q + "_2"], c["X"][q + "_2"] = G[q + "_1"], G[q + "_2"], X[q + "_2"]
            c["rot"][q + "_1"] = xf.T(G[rig.parent[q + "_1"]]) @ G[q + "_1"]
            c["rot"][q + "_2"] = xf.T(G[q + "_1"]) @ G[q + "_2"]


def apron(rig, S, cl, half, z, gap=.022, top=112):
    """An apron hangs before both thighs, wider than they are, so a leg must lift it as a board and never slip past its chain. After the springs: for every frame each of the
    two front chains (from the belt, two bones) is turned forward until no corner of the trousers stands before the cloth. half: x up to which it reaches (left, right);
    z(x): how much further forward (+) than the chains the cloth lies at x."""
    J = {k: (rig.J["skirt_f%s_1" % k], rig.J["skirt_f%s_2" % k], next(np.asarray(c["tip"], float) for c in rig.d["trails"] if c["name"] == "skirt_f" + k)) for k in "lr"}
    ax = J["l"][0][0]
    ln = [np.linalg.norm(J["l"][i + 1] - J["l"][i]) for i in (0, 1)]
    r0 = [np.arctan2(*(J["l"][i + 1] - J["l"][i])[[2, 1]] * [1, -1]) for i in (0, 1)]
    legs = [i for i, w in enumerate(S.w) if sum(v for b, v in w.items() if "_leg_" in b) > .5]
    V, bones = np.array([S.v[i] for i in legs]), sorted({b for i in legs for b in S.w[i]})
    W = np.array([[S.w[i].get(b, 0) for b in bones] for i in legs])
    W /= W.sum(1, keepdims=True)
    hang = lambda d: np.arctan2(d[..., 2], -d[..., 1])
    for name, c in cl.items():
        F = len(c["t"])
        full = lambda b: np.broadcast_to(c["G"][b], (F, 3, 3))
        H, X = full("hips"), np.asarray(c["X"]["hips"])
        P = np.zeros((F, len(V), 3))
        for i, b in enumerate(bones):
            j = np.nonzero(W[:, i])[0]
            P[:, j] += W[j, i][None, :, None] * (np.asarray(c["X"][b])[:, None] + np.einsum("fab,nb->fna", full(b), V[j] - rig.J[b]))
        P = np.einsum("fba,fnb->fna", H, P - X[:, None])          # as the hips see them
        A, side = np.zeros((F, 2, 2)), np.zeros((F, 2, 2))          # frame, chain, bone: forward and to the left
        for i, k in enumerate("lr"):
            R = np.broadcast_to(c["rot"]["skirt_f%s_1" % k], (F, 3, 3))
            for b, Q in enumerate((R, R @ np.broadcast_to(c["rot"]["skirt_f%s_2" % k], (F, 3, 3)))):
                d = xf.mv(Q, np.broadcast_to(xf.unit(J[k][b + 1] - J[k][b]), (F, 3)))
                A[:, i, b], side[:, i, b] = hang(d), np.clip(np.arcsin(np.clip(d[:, 0], -1, 1)), -.2, .2)
        A = np.clip(A, -.1, 1.2)
        o = J["l"][0] - rig.J["hips"]
        for f in range(F):
            p = P[f][(P[f, :, 0] < half[0]) & (P[f, :, 0] > -half[1])]
            t = xf.sm(-ax, ax, p[:, 0])
            m = z(p[:, 0]) - gap
            q = p[:, 1:] - o[1:]
            share = np.stack([t, 1 - t], 1)
            for b in (0, 1):
                for _ in range(8):
                    if b:                            # the second bone begins where the first one ends, at each corner's own share of the two
                        a = share @ A[f, :, 0]
                        u = q - np.stack([-np.cos(a), np.sin(a)], 1) * ln[0]
                    else:
                        u = q
                    r = np.linalg.norm(u, axis=1)
                    on = (r > (.10 if b == 0 else .02)) & (r < ln[b] + .03) & (u[:, 1] > -.05)
                    want = np.arctan2(u[:, 1], -u[:, 0]) - np.arcsin(np.clip(m / np.maximum(r, 1e-6), -1, 1))
                    lack = np.where(on & (want < 2.6), want - share @ A[f, :, b], 0)
                    done = True
                    for i in (0, 1):
                        mine = lack * (share[:, i] >= .5)
                        if len(mine) and mine.max() > .004:
                            A[f, i, b] += mine.max()
                            done = False
                    if done:
                        break
                A[f, :, b] = np.maximum(np.minimum(A[f, :, b], np.radians(top)), A[f, ::-1, b].clip(max=np.radians(top)) - .4)
        n = 2
        if c["loop"]:
            w = np.concatenate([A[-2 * n - 1:-1], A, A[1:2 * n + 1]])
        else:
            w = np.pad(A, ((2 * n, 2 * n), (0, 0), (0, 0)), mode="edge")
        w = np.max([w[i:len(w) - 2 * n + i] for i in range(2 * n + 1)], 0)
        A = np.mean([w[i:len(w) - 2 * n + i] for i in range(2 * n + 1)], 0)
        for i, k in enumerate("lr"):
            G = []
            for b in (0, 1):
                a, s = -(A[:, i, b] - r0[b]), side[:, i, b]
                ca, sa, cs, ss, e, n0 = np.cos(a), np.sin(a), np.cos(s), np.sin(s), np.ones(F), np.zeros(F)
                Rx = np.stack([np.stack([e, n0, n0], 1), np.stack([n0, ca, -sa], 1), np.stack([n0, sa, ca], 1)], 1)
                G.append(np.stack([np.stack([cs, -ss, n0], 1), np.stack([ss, cs, n0], 1), np.stack([n0, n0, e], 1)], 1) @ Rx)
            n1, n2 = "skirt_f%s_1" % k, "skirt_f%s_2" % k
            c["rot"][n1], c["rot"][n2] = G[0], xf.T(G[0]) @ G[1]
            c["G"][n1], c["G"][n2] = H @ G[0], H @ G[1]
            c["X"][n1] = X + xf.mv(H, np.broadcast_to(J[k][0] - rig.J["hips"], (F, 3)))
            c["X"][n2] = c["X"][n1] + xf.mv(c["G"][n1], np.broadcast_to(J[k][1] - J[k][0], (F, 3)))
        c["rep"]["apron"] = float(np.degrees(A.max()))
