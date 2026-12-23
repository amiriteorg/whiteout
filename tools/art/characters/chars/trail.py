"""Everything that streams behind a player: the tails of the coat, both ends of the scarf, loose hair and the lantern on the pack. These are bones of their
own, added after all the older ones (see EXTRA), and they are simulated last, when the body, the coat's clearance from the legs and the height above the
snow are settled. The game may drive the same bones with springs; what is baked here is a sensible pose for every frame.

A chain: dict(name, parent, joints [(x, y, z)...], tip, own=False when its bones exist already) and its cloth:
 k, k2      stiffness of the first and of the further bones towards their rest pose     damp, drag, quad, flut   as in pose.simulate
 fan        how much moving air spreads it outwards     limit   degrees it may turn from the parent     r   half its thickness, for collisions
 hits       which of torso, pack, legs, mount it collides with"""
import math
import numpy as np
from . import xf

SUB = 4
FLOOR = .035
SKIRT = ("skirt_fl", "skirt_fr", "skirt_l", "skirt_r", "skirt_bl", "skirt_br")
CLOTH = dict(skirt=dict(k=150.0, k2=60.0, damp=7.0, grav=9.8, drag=1.5, quad=.10, flut=.70, fan=.22, limit=62, r=.012, hits=("legs", "mount")),
             scarf=dict(k=9.0, k2=5.0, damp=2.2, grav=9.8, drag=1.0, quad=.42, flut=1.0, fan=0, limit=170, r=.03, hits=("torso", "pack", "legs", "mount")),
             hair=dict(k=26.0, k2=14.0, damp=4.0, grav=9.8, drag=1.3, quad=.18, flut=.8, fan=0, limit=130, r=.03, hits=("torso", "pack")),
             lamp=dict(k=6.0, k2=0.0, damp=1.6, grav=9.8, drag=.25, quad=0, flut=.25, fan=0, limit=75, r=.055, hits=("pack", "legs")))


def bones(trails):
    """[(bone, parent)] of the chains that are new."""
    out = []
    for c in trails:
        if not c.get("own"):
            p = c["parent"]
            for i in range(len(c["joints"])):
                b = name(c, i)
                out.append((b, p))
                p = b
    return out


def posed(trails):
    """Every bone these chains pose, the older ones too."""
    return {name(c, i) for c in trails for i in range(len(c["joints"]))}


def name(c, i):
    return c["name"] if c.get("single") else "%s_%d" % (c["name"], i + 1)


def _between(a, b):
    v = np.cross(a, b)
    k = 1.0 / np.maximum(1.0 + (a * b).sum(-1), 1e-4)
    m = np.zeros(a.shape[:-1] + (3, 3))
    m[..., 0, 1], m[..., 0, 2], m[..., 1, 0] = -v[..., 2], v[..., 1], v[..., 2]
    m[..., 1, 2], m[..., 2, 0], m[..., 2, 1] = -v[..., 0], -v[..., 1], v[..., 0]
    return np.eye(3) + m + m @ m * k[..., None, None]


def capsules(rig, c, clip, off):
    """[(kind, a (F,3), b (F,3), radius)] the cloth may not enter."""
    d, X, G = rig.d, c["X"], c["G"]
    F = len(c["t"])
    at = lambda b, p: X[b] + off + xf.mv(np.broadcast_to(G[b], (F, 3, 3)), np.asarray(p, float) - rig.J[b])
    j = lambda b: np.broadcast_to(X[b] + off, (F, 3))
    out = [("torso", j("hips"), j("neck"), d["body_r"]), ("torso", j("neck"), at("head", rig.J["head"] + [0, .12, -.02]), .085)]
    out += [("torso", j("shoulder_" + k), j("upper_arm_" + k), .085) for k in "lr"]
    if "pack" in d:
        for p, q, r in d["pack"]:
            out.append(("pack", at("chest", p), at("chest", q), r))
    for k in "lr":
        out += [("legs", j("upper_leg_" + k), j("lower_leg_" + k), d.get("thigh_r", .095)), ("legs", j("lower_leg_" + k), j("foot_" + k), d.get("shin_r", .080))]
    if clip.startswith("ride"):
        h = j("hips") - [0, .42, 0]
        out.append(("mount", h - [0, 0, .75], h + [0, 0, .6], .33))
    return out


def run(rig, cl, skip=()):
    trails = rig.d.get("trails")
    if not trails:
        return
    C = len(trails)
    M = max(len(c["joints"]) for c in trails)
    par = [c["parent"] for c in trails]
    pts = [[np.array(p, float) for p in c["joints"]] + [np.array(c["tip"], float)] for c in trails]
    m = np.array([len(c["joints"]) for c in trails])
    for p in pts:                 # shorter chains are padded with stubs that nobody reads
        while len(p) < M + 1:
            p.append(p[-1] + xf.unit(p[-1] - p[-2]) * .02)
    pts = np.array(pts)
    rest = pts[:, 1:] - pts[:, :-1]
    ln = np.linalg.norm(rest, axis=-1)
    rd = rest / ln[..., None]
    q = lambda n: np.array([c.get(n, CLOTH[c["cloth"]][n]) for c in trails], float)
    k1, k2, damp, grav, drag, quad, flut, fan, lim, rad = (q(n) for n in ("k", "k2", "damp", "grav", "drag", "quad", "flut", "fan", "limit", "r"))
    hits = [c.get("hits", CLOTH[c["cloth"]]["hits"]) for c in trails]
    K = np.where(np.arange(M)[None] == 0, k1[:, None], k2[:, None])
    lim = np.radians(lim)
    phase = np.arange(M)[None] * 1.1 + np.arange(C)[:, None] * 1.7
    outw = xf.unit(pts[:, 0] * [1, 0, 1] - [0, 0, 0] + [0, 0, -1e-3])       # away from the body, at rest
    for clip, c in cl.items():
        if clip in skip:
            continue
        F, loop = len(c["t"]), c["loop"]
        off = c["hips"] - c["X"]["hips"]          # settle() moved the hips alone
        G = {b: np.broadcast_to(c["G"][b], (F, 3, 3)) for b in set(par) | {"chest", "hips"}}
        O = np.stack([c["X"][p] + off + xf.mv(G[p], pts[i, 0] - rig.J[p]) for i, p in enumerate(par)], 1)      # F,C,3
        B = np.stack([G[p] for p in par], 1)                                                                          # F,C,3,3
        caps = capsules(rig, c, clip, off)
        cA, cB = np.stack([a for _, a, _, _ in caps], 1), np.stack([b for _, _, b, _ in caps], 1)
        cR = np.array([r for *_, r in caps])
        cm = np.array([[kd in h for kd, *_ in caps] for h in hits])                                              # C,caps
        wind = np.broadcast_to(c.get("wind", np.zeros((F, 3))), (F, 3))
        calm = float(c.get("calm", 0))
        N = F - 1 if loop else F
        dt = 1 / 30.0 / SUB
        period = N / 30.0
        reps = max(2, int(math.ceil(2.4 / period))) if loop else 0
        pre = 0 if loop else 50 * SUB
        total = (reps + 1) * N * SUB if loop else (F - 1) * SUB + 1
        x = O[0][:, None] + np.cumsum(np.einsum("cab,cmb->cma", B[0], rest), 1)
        v = np.zeros_like(x)
        out = np.zeros((F, C, M, 3))
        prev_o = prev_b = None
        for step in range(-pre, total):
            tt = max(step, 0) / SUB
            i0 = int(tt) % N if loop else min(int(tt), F - 1)
            fr = tt - int(tt)
            i1 = min(i0 + 1, F - 1)
            o, b = O[i0] * (1 - fr) + O[i1] * fr, B[i0] * (1 - fr) + B[i1] * fr
            if calm and prev_o is not None:           # carried along with the body's jerks, turned with it
                dR = b @ np.swapaxes(prev_b, -1, -2)
                x = x + calm * (o[:, None] + np.einsum("cab,cmb->cma", dR, x - prev_o[:, None]) - x)
            prev_o, prev_b = o, b
            if step >= 0 and step % SUB == 0:
                fi = step // SUB
                if not loop:
                    out[fi] = x
                elif fi >= reps * N:
                    out[fi - reps * N] = x
            w = wind[i0] * (1 - fr) + wind[i1] * fr
            sp = float(np.linalg.norm(w))
            pw = 2 * math.pi * step * dt / period
            h1, h2 = max(1, round(period * (1.2 + .28 * sp))), max(1, round(period * (.6 + .15 * sp)))
            a1, a2 = np.sin(h1 * pw - phase * 1.2), np.sin(h2 * pw - phase + .8)
            fl = flut[:, None] * (.05 * sp + .03 * sp * min(sp, 5.0))
            wv = w + np.stack([fl * a1, fl * .36 * a2, 0 * a1], -1) + (fan[:, None] * sp)[..., None] * np.einsum("cab,cb->ca", b, outw)[:, None]
            rel = wv - v
            acc = (drag[:, None, None] + quad[:, None, None] * np.linalg.norm(rel, axis=-1, keepdims=True)) * rel - (damp * (1 + .5 * calm))[:, None, None] * v
            # each bone aims to continue the rest shape from where its parent points now
            p, R = o, b
            goal = np.empty_like(x)
            for i in range(M):
                g = np.einsum("cab,cb->ca", R, rd[:, i])
                goal[:, i] = p + g * ln[:, i, None]
                if i < M - 1:
                    e = xf.unit(x[:, i] - p)
                    R = _between(xf.unit(g), e) @ R
                p = x[:, i]
            acc += K[..., None] * (goal - x)
            hold = np.minimum(K, 80.0) / np.maximum(K, 1e-6) * (K > 30)            # stiff cloth is cut to hang as it does: its own weight is in the rest pose
            acc[..., 1] -= grav[:, None] * (1 - .85 * hold)
            v = v + acc * dt
            xn = x + v * dt
            a_, b_ = cA[i0] * (1 - fr) + cA[i1] * fr, cB[i0] * (1 - fr) + cB[i1] * fr
            ax = b_ - a_
            L2 = np.maximum((ax * ax).sum(-1), 1e-9)
            p, R = o, b
            for i in range(M):
                g = xf.unit(np.einsum("cab,cb->ca", R, rd[:, i]))
                z = xn[:, i]
                for _ in range(2):
                    for y in ((z, (z + p) / 2) if ln[:, i].max() > .10 else (z,)):           # the joint, and the middle of the cloth above it
                        r = y[:, None] - a_[None]
                        u = np.clip((r * ax[None]).sum(-1) / L2, 0, 1)
                        dd = r - u[..., None] * ax[None]
                        l = np.linalg.norm(dd, axis=-1)
                        need = np.where(cm, cR[None] + rad[:, None] - l, -1.0)
                        j = need.argmax(1)
                        n_ = need[np.arange(C), j]
                        push = np.where(n_ > 0, n_, 0)[:, None] * dd[np.arange(C), j] / np.maximum(l[np.arange(C), j], 1e-6)[:, None]
                        z = z + push * (1 if y is z else 1.6)
                    z[:, 1] = np.maximum(z[:, 1], FLOOR)
                e = xf.unit(z - p)
                co = np.clip((e * g).sum(-1), -1, 1)
                side = xf.unit(e - g * co[:, None])
                cap = np.stack([np.cos(lim), np.sin(lim)], -1)
                e = np.where((co < cap[:, 0])[:, None], g * cap[:, :1] + side * cap[:, 1:], e)
                # over the snow, whatever the limit says: lifted about its own joint
                L_ = ln[:, i]
                up = np.clip(np.maximum(e[:, 1], (FLOOR - p[:, 1]) / L_), -1, .98)
                flat = xf.unit(e * [1, 0, 1] + [0, 0, -1e-6])
                e = np.where((up > e[:, 1])[:, None], flat * np.sqrt(np.maximum(1 - up ** 2, 0))[:, None] + up[:, None] * np.array([0, 1.0, 0]), e)
                xn[:, i] = p + e * ln[:, i, None]
                R = _between(g, e) @ R
                p = xn[:, i]
            v = (xn - x) / dt
            s2 = np.linalg.norm(v, axis=-1, keepdims=True)
            v = v * np.minimum(1.0, 13.0 / np.maximum(s2, 1e-6))
            x = xn
        if loop:
            out[F - 1] = x
            u = np.linspace(0, 1, F)[:, None, None, None]
            out = out - (out[F - 1] - out[0]) * u
        for i, ch in enumerate(trails):
            Q, pp = B[:, i], O[:, i]
            for j in range(m[i]):
                bn = name(ch, j)
                d = xf.unit(out[:, i, j] - pp)
                Gn = xf.between(xf.mv(Q, rd[i, j]), d) @ Q
                c["rot"][bn] = xf.T(Q) @ Gn
                c["G"][bn], c["X"][bn] = Gn, pp - off
                Q = Gn
                pp = pp + d * ln[i, j]
        c["rep"]["trail"] = float(np.abs(out).max())


# ------------------------------------------------------------------ the sleeves
def _twist(R, a):
    """The part of the turns R (F,3,3) that goes round axis a, and how far the axis itself has swung (degrees)."""
    q = xf.quat(R)
    v = q[:, :3] @ a
    w = q[:, 3]
    ang = 2 * np.arctan2(v, w)
    ang = (ang + np.pi) % (2 * np.pi) - np.pi
    swing = np.degrees(np.arccos(np.clip((R @ a) @ a, -1, 1)))
    return np.degrees(ang), swing


def twists(rig, cl):
    """upper_arm_twist takes the turn about its own length back out of the upper arm, so cloth at the shoulder swings but does not wring;
    lower_arm_twist passes on what the hand turns. Run after every change to the arms."""
    if not rig.d.get("twist"):
        return
    for c in cl.values():
        F = len(c["t"])
        for k in "lr":
            a = rig.A[k] @ np.array([0, -1.0, 0])
            for b, src, sg in (("upper_arm_twist_" + k, "upper_arm_" + k, -1.0), ("lower_arm_twist_" + k, "hand_" + k, 1.0)):
                R = np.broadcast_to(c["rot"][src], (F, 3, 3))
                t, sw = _twist(R, a)
                t = np.clip(t, -130, 130) * xf.sm(172, 125, sw) * sg             # an arm straight overhead has no twist to speak of
                m = xf.axis(a, t)
                p = rig.parent[b]
                c["rot"][b] = m
                c["G"][b] = np.broadcast_to(c["G"][p], (F, 3, 3)) @ m
                c["X"][b] = c["X"][p]
