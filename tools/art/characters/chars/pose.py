"""Turns animation curves (named parameters per frame) into bone rotations: FK spine, IK legs and hands, simulated cloth.

Conventions, same for both sides so poses mirror by swapping _l and _r:
 hips.x/y/z       offset in leg lengths        *.yaw/pitch/roll   degrees, see xf.ypr
 head.stab        1 keeps the gaze (gaze.*) in model space whatever the body does
 arm.swing fwd+  abd out+  twist  elbow  pron  hflex hdev; arm.ik blends to hand.x/y/z (arm lengths from the shoulder)
 foot.x out+  foot.y up  foot.z fwd  foot.pitch toe-up+  foot.yaw toe-out+ ; leg.ik=0 uses swing/abd/twist/knee/ankle
 lance.w          1 keeps a pole in the right fist at lance.pitch (0 upright, 90 level) and lance.yaw; lance.butt: metres down to its end, which then stays above y = 0
 gun.w            1 puts both hands on a two-handed weapon at gun.x/y/z (arm lengths from the chest) gun.yaw/pitch/roll
 hand.turn        rolls the palm down about the fingers; arm.world=1 reads hand.x/y/z as metres from the root
 bar.w            both fists close round the glider's bar, which is fixed to back_socket (see BAR)
 coat.set         1 lays the coat by hand: coat.side out+ coat.fwd fwd+ for the front panels, coat.back back+ for the tail,
                  coat.side2/fwd2/back2 the same for the lower halves; coat.lap 1 lets the front panels follow the thighs
 wind.x/y/z       air speed the cloth feels, m/s
 grip_l/r.w       1 closes that fist round something. By itself (on=0) the hand goes to grip.x/y/z, arm lengths from the chest joint along the
                  model's axes (world=1: metres from the root); with on=1 to grip.ox/oy/oz, metres in the other hand's socket frame (left on the haft, right on the string).
                  grip.hx/hy/hz the way the thumb side points, along a haft held in the fist; grip.ex/ey/ez the way the fingers point, the edge of an axe.
                  auto 1 takes the fingers from the forearm instead, so the wrist stays straight. face 1 is a shield arm: h is then the way
                  the shield looks and the fist stays in line with the forearm. cx/cy/cz: what touches the target, in socket axes (SEAT)
                 gun=1 reads grip.o, h and e in the axes of the two-handed weapon (gun.w) instead: a hand that works a part of it. When the right one
                 does, hand_socket_r stays with the weapon and not with the hand, so the weapon does not follow it to the bolt
 fing_l/r.curl    0 the open hand as sculpted, 1 a fist, down to -.25 for one spread flat
 cloth.calm       0..1, how much of the body's own jerks the cloth is spared (it is carried along instead of whipped)
 cloth.heavy      0..1, a plait or scarf end goes down and up with the back in a deep bow, as if it lay on it, and is not thrown over the head
"""
import math
import numpy as np
from . import xf

SIDES = (("l", 1.0), ("r", -1.0))
SUB = 4
BAR = np.array([.27, .60, .34])      # left fist on the glider's bar, metres from back_socket in the chest's axes; mirror x for the right
BAR_R = .017
SEAT = np.array([.012, 0, -.012])      # where a haft lies in the closed right fist, metres in the socket's axes; mirror x for the left


class Curves(dict):
    def __init__(self, F, base=None):
        super().__init__()
        self.F = F
        for k, v in (base or {}).items():
            self[k] = np.full(F, float(v))

    def g(self, k, d=0.0):
        return self[k] if k in self else np.full(self.F, float(d))


def two_bone(root, target, a, b, pole, maxr=0.9995):
    """Returns the two segment directions. pole: direction the middle joint pokes towards."""
    v = target - root
    D = np.linalg.norm(v, axis=-1)
    dc = np.clip(D, abs(a - b) + 1e-3, (a + b) * maxr)
    n = v / np.maximum(D, 1e-6)[:, None]
    pole = xf.unit(pole - n * np.sum(pole * n, -1, keepdims=True))
    ca = np.clip((a * a + dc * dc - b * b) / (2 * a * dc), -1, 1)
    sa = np.sqrt(1 - ca * ca)
    u = n * ca[:, None] + pole * sa[:, None]
    e = root + u * a
    w = xf.unit(root + n * dc[:, None] - e)
    return u, w, pole, D / (a + b)


def folded(d, root, target, pole):
    """The frame of a segment pointing along d in a two-bone chain: -y along it, z out over the bent joint. The hinge is the chain's own, so a
    limb folded past a right angle keeps its front in front; measuring from the pole alone turns it half round about its own axis there."""
    hinge = xf.unit(np.cross(pole, target - root))
    y = -xf.unit(d)
    return np.stack([hinge, y, np.cross(hinge, y)], -1)


def evaluate(rig, P, fps=30.0, loop=False, T=None, chains=None, autodrop=True):
    """-> dict(bone -> (F,3,3) local delta rotation from rest), hips translation (F,3), report"""
    F, L, A = P.F, rig.L, rig.arm
    J = rig.J
    G, X = {}, {}      # global rotation (relative to rest), global joint position
    G["root"] = np.broadcast_to(np.eye(3), (F, 3, 3))
    X["root"] = np.zeros((F, 3))
    rep = {}

    def joint(b, p):
        X[b] = X[p] + xf.mv(G[p], J[b] - J[p])

    def e(n):
        return xf.ypr(P.g(n + ".yaw"), P.g(n + ".pitch"), P.g(n + ".roll"))

    Rh = e("hips")
    hip = np.stack([P.g("hips.x") * L, P.g("hips.y") * L, P.g("hips.z") * L], -1)
    # ---- feet first: they may pull the hips down so planted feet are reachable
    foot, Rf = {}, {}
    for k, s in SIDES:
        yaw = P.g("foot_%s.yaw" % k)
        ph = P.g("foot_%s.pitch" % k)
        z, y = rig.roll(ph, 0.0)
        Ry = xf.ry(s * yaw)
        Rf[k] = Ry @ xf.rx(-ph) @ xf.rz(-s * P.g("foot_%s.roll" % k))
        base = np.stack([s * (J["upper_leg_l"][0] + P.g("foot_%s.x" % k) * L), P.g("foot_%s.y" % k) * L,
                         P.g("foot_%s.z" % k) * L], -1)
        foot[k] = base + xf.mv(Ry, np.stack([0 * z, y, z], -1))
    if autodrop:
        cap = np.full(F, 9.0)
        for k, s in SIDES:
            off = xf.mv(Rh, J["upper_leg_" + k] - J["hips"])
            h = J["hips"] + hip + off
            hz = np.hypot(h[:, 0] - foot[k][:, 0], h[:, 2] - foot[k][:, 2])
            top = foot[k][:, 1] + np.sqrt(np.maximum((0.994 * L) ** 2 - hz ** 2, 1e-4))
            w = P.g("leg_%s.ik" % k, 1.0)
            cap = np.minimum(cap, np.where(w > 0.5, top - (h[:, 1] - hip[:, 1]), 9.0))
        over = np.maximum(hip[:, 1] - cap, 0.0)
        if over.max() > 1e-5:
            if autodrop == "const":
                hip[:, 1] -= over.max()
            else:
                pad = np.concatenate([over[-9:-1], over, over[1:9]]) if loop and F > 9 else np.pad(over, 8, mode="edge")
                w5 = np.array([1, 2, 3, 2, 1]) / 9.0
                dil = np.max(np.stack([np.roll(pad, i) for i in range(-2, 3)]), 0)
                hip[:, 1] -= np.convolve(dil, w5, "same")[8:-8]
        rep["drop"] = float(over.max() / L)
    X["hips"] = J["hips"] + hip
    G["hips"] = Rh
    joint("spine", "hips")
    G["spine"] = Rh @ e("spine")
    joint("chest", "spine")
    G["chest"] = G["spine"] @ e("chest")
    joint("neck", "chest")
    fkn = G["chest"] @ e("neck")
    fkh = fkn @ e("head")
    st = P.g("head.stab", 0.0)
    gaze = xf.ypr(P.g("gaze.yaw"), P.g("gaze.pitch"), P.g("gaze.roll")) @ e("head")
    G["head"] = xf.blend(fkh, gaze, st)
    G["neck"] = xf.blend(fkn, xf.blend(fkn, G["head"], np.full(F, 0.45)), st)
    joint("head", "neck")
    joint("back_socket", "chest")
    G["back_socket"] = G["chest"]
    # ---- weapon frame
    gw = P.g("gun.w")
    Gg = xf.ypr(P.g("gun.yaw"), -P.g("gun.pitch"), P.g("gun.roll"))
    gp = X["chest"] + np.stack([P.g("gun.x"), P.g("gun.y"), P.g("gun.z")], -1) * A
    for k, s in SIDES:
        p = lambda n, d=0.0: P.g("arm_%s.%s" % (k, n), d)
        sh, ua, la, ha = ["%s_%s" % (n, k) for n in ("shoulder", "upper_arm", "lower_arm", "hand")]
        joint(sh, "chest")
        G[sh] = G["chest"] @ xf.ry(-s * p("shfwd")) @ xf.rz(s * p("shup"))
        joint(ua, sh)
        Ar = rig.A[k]
        Du = G[sh] @ xf.rx(-p("swing")) @ xf.rz(s * p("abd")) @ xf.ry(-s * p("twist"))
        Dl = Du @ xf.rx(-p("elbow")) @ xf.ry(-s * p("pron"))
        Dh = Dl @ xf.rz(-s * p("hflex")) @ xf.rx(-p("hdev"))
        ik = np.clip(p("ik") + gw + P.g("bar.w"), 0, 1)
        if ik.max() > 0:
            S = X[ua]
            hp = np.stack([s * P.g("hand_%s.x" % k), P.g("hand_%s.y" % k), P.g("hand_%s.z" % k)], -1) * A
            W = S + xf.mv(G["chest"], hp)
            hr = xf.ry(-s * P.g("hand_%s.yaw" % k)) @ xf.rx(-P.g("hand_%s.pitch" % k)) @ xf.rz(s * P.g("hand_%s.roll" % k)) @ xf.ry(-s * P.g("hand_%s.turn" % k))
            Dh2 = G["chest"] @ hr
            ww = p("world")
            if ww.max() > 0:
                W = W * (1 - ww)[:, None] + hp / A * ww[:, None]
                Dh2 = xf.blend(Dh2, hr, ww)
            bw = P.g("bar.w")
            if bw.max() > 0:       # the hand comes over the bar from behind: palm on it, curled fingers down the front; a short arm reaches up to it
                Db = G["chest"] @ xf.rx(46 - 44 * rig.reach) @ np.array([[0, 0, -s], [0, -1.0, 0], [-1.0 * s, 0, 0]]).T
                Wb = X["back_socket"] + xf.mv(G["chest"], BAR * [s, 1, 1]) - xf.mv(Db, np.array([-s * .032, rig.grip[1], 0.0]))
                W = W * (1 - bw)[:, None] + Wb * bw[:, None]
                Dh2 = xf.blend(Dh2, Db, bw)
            if gw.max() > 0:
                if k == "r":
                    Dg = Gg @ rig.SOCK.T
                    Wg = gp - xf.mv(Dg, rig.grip)
                else:
                    fx, fy, fz = P.g("gun.fx", 0.0), P.g("gun.fy", 0.0), P.g("gun.fz", 0.30)
                    f = xf.unit(xf.mv(Gg, np.array([-0.62, 0.10, 0.78])))
                    y = -f
                    x = xf.unit(-Gg[..., 1] - y * np.sum(-Gg[..., 1] * y, -1, keepdims=True))
                    Dg = np.stack([x, y, np.cross(x, y)], -1)
                    Wg = gp + xf.mv(Gg, np.stack([fx, fy, fz], -1)) - xf.mv(Dg, np.array([-0.03, -0.055, 0.0]))
                W = W * (1 - gw)[:, None] + Wg * gw[:, None]
                Dh2 = xf.blend(Dh2, Dg, gw)
            out, dn, bk = P.g("arm_%s.pout" % k, 0.55), P.g("arm_%s.pdown" % k, 1.0), P.g("arm_%s.pback" % k, 0.35)
            pole = xf.mv(G["chest"], np.stack([s * out, -dn, -bk], -1))
            u, w, pd, ext = two_bone(S, W, rig.d["uarm"], rig.d["farm"], pole)
            rep["reach_" + k] = float((ext * (ik > .99)).max())
            Du2 = xf.frame_yz(-u, -pd)
            Dl2 = xf.frame_yz(-w, -pd - w * 0)
            # half of the hand's turn about the forearm goes into the forearm: no candy wrapper at the wrist
            tw = xf.frame_yz(-w, Dh2[..., 2] + 1e-6)
            Dl2 = xf.blend(Dl2, tw, np.full(F, 0.4))
            Du, Dl, Dh = xf.blend(Du, Du2, ik), xf.blend(Dl, Dl2, ik), xf.blend(Dh, Dh2, ik)
        G[ua], G[la], G[ha] = Du @ Ar.T, Dl @ Ar.T, Dh @ Ar.T
        lw = P.g("lance.w")
        if k == "r" and lw.max() > 0:      # a pole in the fist points where it is told: 0 up, 90 forward
            la_, ly = np.radians(P.g("lance.pitch")), np.radians(P.g("lance.yaw"))
            to = np.stack([np.sin(la_) * np.sin(ly), np.cos(la_), np.sin(la_) * np.cos(ly)], -1)
            butt = P.g("lance.butt")
            if butt.max() > 0:              # its lower end stays above the snow: the lower the fist, the flatter it lies
                y = (X[ua] + xf.mv(G[ua], rig.J[la] - rig.J[ua]) + xf.mv(G[la], rig.J[ha] - rig.J[la]) + xf.mv(G[ha], rig.J["hand_socket_r"] - rig.J[ha]))[:, 1]
                c_ = np.minimum(to[:, 1], np.clip((y - .02) / butt, -1, 1))
                f_ = np.sqrt(np.maximum(1 - c_ ** 2, 0)) / np.maximum(np.hypot(to[:, 0], to[:, 2]), 1e-6)
                to = np.stack([to[:, 0] * f_, c_, to[:, 2] * f_], -1)
            G[ha] = xf.blend(G[ha], xf.between(xf.mv(G[ha], rig.R["hand_socket_r"][:, 1]), to) @ G[ha], lw)
        mw = P.g("muzzle.w")
        if k == "r" and mw.max() > 0:      # a long gun swung in one hand: the muzzle keeps this heading, 0 level, 90 up
            la_, ly = np.radians(P.g("muzzle.pitch")), np.radians(P.g("muzzle.yaw"))
            to = np.stack([np.cos(la_) * np.sin(ly), np.sin(la_), np.cos(la_) * np.cos(ly)], -1)
            G[ha] = xf.blend(G[ha], xf.between(xf.mv(G[ha], rig.R["hand_socket_r"][:, 2]), to) @ G[ha], mw)
        joint(la, ua)
        joint(ha, la)
    if max(P.g("grip_l.w").max(), P.g("grip_r.w").max()) > 0:
        grips(rig, P, G, X, rep, Gg, gp)
    for k, s in SIDES:
        joint("hand_socket_" + k, "hand_" + k)
        G["hand_socket_" + k] = G["hand_" + k]
        if k == "r" and "grip_r.gun" in P:
            G["hand_socket_r"], X["hand_socket_r"] = Gg @ rig.R["hand_socket_r"].T, gp
        c = np.clip(P.g("fing_%s.curl" % k) + .75 * P.g("bar.w") + (.85 if k == "r" else .35) * gw * (1 - P.g("grip_%s.gun" % k)), -.25, 1)
        Ar = rig.A[k]
        joint("finger_%s_1" % k, "hand_" + k)
        G["finger_%s_1" % k] = G["hand_" + k] @ Ar @ xf.rz(-s * 52 * c) @ Ar.T
        joint("finger_%s_2" % k, "finger_%s_1" % k)
        G["finger_%s_2" % k] = G["finger_%s_1" % k] @ Ar @ xf.rz(-s * 72 * c) @ Ar.T
    # ---- legs
    for k, s in SIDES:
        p = lambda n, d=0.0: P.g("leg_%s.%s" % (k, n), d)
        ul, ll, ft = ["%s_%s" % (n, k) for n in ("upper_leg", "lower_leg", "foot")]
        joint(ul, "hips")
        Qt = Rh @ xf.rx(-p("swing")) @ xf.rz(s * p("abd")) @ xf.ry(s * p("twist"))
        Qs = Qt @ xf.rx(p("knee"))
        Qf = Qs @ xf.rx(-p("ankle"))
        w = p("ik", 1.0)
        if w.max() > 0:
            fw = xf.mv(xf.ry(s * p("out")), xf.unit(0.5 * Rh[..., 2] + 0.5 * Rf[k][..., 2] + np.array([0, 0.0, 1e-3])))
            u, v, pd, ext = two_bone(X[ul], foot[k], rig.d["thigh"], rig.d["shin"], fw)
            rep["leg_" + k] = float((ext * (w > .99)).max())
            q1, q2 = folded(u, X[ul], foot[k], pd), folded(v, X[ul], foot[k], pd)
            Qt, Qs, Qf = xf.blend(Qt, q1, w), xf.blend(Qs, q2, w), xf.blend(Qf, Rf[k], w)
        G[ul], G[ll], G[ft] = Qt, Qs, Qf
        joint(ll, ul)
        joint(ft, ll)
    # ---- cloth
    ch = []
    thf = {}
    cs = P.g("coat.set")
    for k, s in SIDES:
        d = xf.mv(xf.T(Rh), -G["upper_leg_" + k][..., 1])      # thigh direction in hips space
        thf[k] = np.degrees(np.arctan2(d[:, 2], np.maximum(-d[:, 1], 0.02)))
        thf[k + "o"] = np.degrees(np.arctan2(s * d[:, 0], np.maximum(-d[:, 1], 0.2)))
    for k, s in SIDES:
        f = thf[k]
        a = np.where(f > 0, 0.80 * f, 0.38 * f)
        out = np.clip(np.maximum(thf[k + "o"], 0) + 0.17 * np.abs(f), 0, 50) * 0.8
        lift = P.g("coat.lift")
        tg, bend = xf.rx(-a) @ xf.rz(s * (out + lift)), None
        if cs.max() > 0:
            hand = xf.rx(-P.g("coat.fwd")) @ xf.rz(s * P.g("coat.side"))
            bend = xf.rx(-P.g("coat.fwd2")) @ xf.rz(s * P.g("coat.side2"))
            lap = P.g("coat.lap")
            if lap.max() > 0:      # lies along the thigh, the lower half falls from the knee
                rd = xf.unit(rig.tips["coat_" + k] - J["coat_%s_1" % k])
                td = xf.mv(xf.T(Rh), -G["upper_leg_" + k][..., 1])
                over = xf.between(np.broadcast_to(rd, td.shape), xf.unit(td + np.array([0, .16, 0])))
                hand = xf.blend(hand, over, lap)
                dn = xf.mv(xf.T(over) @ xf.T(Rh), np.array([s * .10, -1.0, -.12]))
                bend = xf.blend(bend, xf.between(np.broadcast_to(rd, td.shape), xf.unit(.35 * rd + .65 * dn)), lap)
            tg = xf.blend(tg, hand, cs)
            bend = xf.blend(np.broadcast_to(np.eye(3), (F, 3, 3)), bend, cs)
        ch.append(dict(name="coat_" + k, parent="hips", target=tg, bend=bend,
                       k=380.0, k2=170.0, damp=14.0, grav=9.0, drag=1.1, flut=0.25))
    bk = np.maximum(-thf["l"], -thf["r"])
    fwd = np.maximum(np.minimum(thf["l"], thf["r"]), 0)
    b = np.maximum(bk, 0) * 0.85 - 0.55 * fwd
    # a heel kicked up behind lifts the back panel with it, as far as the coat reaches
    o, tip = J["coat_b_1"], rig.tips["coat_b"]
    ln, rest = np.hypot(tip[1] - o[1], tip[2] - o[2]), np.degrees(np.arctan2(o[2] - tip[2], o[1] - tip[1]))
    for k, s in SIDES:
        a_ = xf.mv(xf.T(Rh), X["foot_" + k] - X["hips"]) + J["hips"] - o
        r_ = np.hypot(a_[:, 1], a_[:, 2] - .10)
        ang = np.degrees(np.arctan2(.15 - a_[:, 2], np.maximum(-a_[:, 1], .05))) - rest
        w = xf.sm(ln * 1.25, ln * .95, r_) * (P.g("leg_%s.swing" % k) < 60)
        b = np.maximum(b, np.minimum(ang, 76) * w)
    b = b * (1 - cs) + P.g("coat.back") * cs
    ch.append(dict(name="coat_b", parent="hips", target=xf.rx(b + P.g("coat.lift")), bend=xf.rx(P.g("coat.back2") * cs) if cs.max() > 0 else None, k=620.0, k2=240.0, damp=20.0,
                   grav=9.0, drag=1.7, flut=0.35))
    ch.append(dict(name="scarf", parent="chest", target=None, **rig.d.get("scarf_sim", dict(
        k=5.0, k2=1.5, damp=1.2, grav=9.8, drag=3.4, flut=1.0))))
    ch.append(dict(name="hair", parent="head", target=None, **rig.d.get("hair_sim", dict(
        k=60.0, k2=25.0, damp=4.0, grav=9.8, drag=1.6, flut=0.5))))
    if "crown" in rig.tips:
        ch.append(dict(name="crown", parent="head", target=None, k=420.0, k2=0.0, damp=9.0, grav=9.8, drag=2.2, flut=.35))
    else:
        joint("crown_1", "head")
        G["crown_1"] = G["head"]
    simulate(rig, G, X, P, ch, fps, loop, T)
    if rig.hair_n == 2:
        for b in ("hair_3", "hair_4"):
            joint(b, rig.parent[b])
            G[b] = G["hair_2"]
    for b, p in rig.extra:          # posed later, by trail.run
        joint(b, p)
        G[b] = G[p]
    # ---- locals
    out = {}
    for b in rig.names:
        p = rig.parent[b]
        out[b] = G[b] if p is None else xf.T(G[p]) @ G[b]
    return out, X["hips"], rep, G, X


def grips(rig, P, G, X, rep, Gg, gp):
    """Hands on weapons: solves the arm so that the fist lies on its target and the wrist follows the forearm. See the grip.* notes above."""
    F = P.F
    vec = lambda n, d: np.stack([P.g(n + a, b) for a, b in zip("xyz", d)], -1)
    sock = lambda k: "hand_socket_" + k
    for k, s in sorted(SIDES, key=lambda q: P.g("grip_%s.on" % q[0]).max()):
        g = "grip_%s." % k
        w = np.clip(P.g(g + "w"), 0, 1)
        if w.max() <= 0:
            continue
        o = "r" if k == "l" else "l"
        ua, la, ha = ["%s_%s" % (n, k) for n in ("upper_arm", "lower_arm", "hand")]
        at = X["chest"] + vec(g, (0, 0, .5)) * rig.arm
        wo = P.g(g + "world")
        if wo.max() > 0:
            at = at * (1 - wo)[:, None] + vec(g, (0, 0, .5)) * wo[:, None]
        h, e = xf.unit(vec(g + "h", (0, 1, 0))), xf.unit(vec(g + "e", (0, 0, 1)))
        on = P.g(g + "on")
        if on.max() > 0:
            Q = G["hand_" + o] @ rig.R[sock(o)]
            q = X["hand_" + o] + xf.mv(G["hand_" + o], rig.J[sock(o)] - rig.J["hand_" + o])
            u = on[:, None]
            at = at * (1 - u) + (q + xf.mv(Q, vec(g + "o", (0, 0, 0)))) * u
            h, e = xf.unit(h * (1 - u) + xf.mv(Q, h) * u), xf.unit(e * (1 - u) + xf.mv(Q, e) * u)
        gun = P.g(g + "gun")
        if gun.max() > 0:
            u = gun[:, None]
            at = at * (1 - u) + (gp + xf.mv(Gg, vec(g + "o", (0, 0, 0)))) * u
            h, e = xf.unit(h * (1 - u) + xf.mv(Gg, h) * u), xf.unit(e * (1 - u) + xf.mv(Gg, e) * u)
        face, auto = P.g(g + "face")[:, None], P.g(g + "auto")[:, None]
        c = vec(g + "c", SEAT * [-s, 1, 1]) * (1 - face)
        S = X[ua]
        out, dn, bk = P.g("arm_%s.pout" % k, .55), P.g("arm_%s.pdown" % k, 1.0), P.g("arm_%s.pback" % k, .35)
        pole = xf.mv(G["chest"], np.stack([s * out, -dn, -bk], -1))
        f = e
        calm = P.g(g + "calm").max() > 0                                # an elbow that can settle in two ways changes over within a few frames, not in one
        for i in range(7 if calm else 6):
            if i == 6:
                q = np.pad(f, ((3, 3), (0, 0)), mode="edge")
                f = xf.unit(sum(v * q[j:j + F] for j, v in enumerate((1, 2, 3, 4, 3, 2, 1))))
            z = xf.unit(e * (1 - auto) + f * auto)
            R1 = xf.frame_yz(h, z)                                     # fist round a haft: thumb side exactly on h
            fx = xf.unit(h - f * np.sum(h * f, -1, keepdims=True))      # shield arm: fingers exactly along the forearm
            R2 = np.stack([fx, np.cross(f, fx), f], -1)
            R = np.where(face[..., None] > .5, R2, R1)
            D = R @ rig.SOCK.T
            W = at - xf.mv(R, c) - xf.mv(D, rig.grip)
            u, f2, pd, ext = two_bone(S, W, rig.d["uarm"], rig.d["farm"], pole)
            f = xf.unit(.5 * f + .5 * f2)
        rep["grip_" + k] = float((ext * (w > .99)).max())
        rep["wrist_" + k] = float((np.degrees(np.arccos(np.clip(np.sum(R[..., 2] * f2, -1), -1, 1))) * (w > .99)).max())
        Ar = rig.A[k]
        n_ = xf.unit(W - S)
        ca = np.sum(u * n_, -1, keepdims=True)
        side = np.where(ca < .3, pd * ca - n_ * np.sum(u * pd, -1, keepdims=True), pd)      # a fist closer to the shoulder than the elbow: there the pole lies along the upper arm and says nothing about its turn
        Du, Dl = xf.frame_yz(-u, -side), xf.frame_yz(-f2, -pd)
        Dl = xf.blend(Dl, xf.frame_yz(-f2, D[..., 2] + 1e-6), np.full(F, .4))
        for b, M in ((ua, Du), (la, Dl), (ha, D)):
            G[b] = xf.blend(G[b], M @ Ar.T, w)
        X[la] = X[ua] + xf.mv(G[ua], rig.J[la] - rig.J[ua])
        X[ha] = X[la] + xf.mv(G[la], rig.J[ha] - rig.J[la])


def simulate(rig, G, X, P, ch, fps, loop, T):
    """Damped pendulum chains with wind, integrated at SUB steps per frame. Loops run until they repeat."""
    F = P.F
    n = {"scarf": 4, "hair": rig.hair_n, "crown": 1}
    dt = 1.0 / fps / SUB
    wind = np.stack([P.g("wind.x"), P.g("wind.y"), P.g("wind.z")], -1)
    N = F - 1 if loop else F
    calm = float(P.g("cloth.calm", rig.d.get("calm", 0)).max())
    heavy = float(P.g("cloth.heavy").max())
    period = N / fps
    chest_c = X["chest"]
    for c in ch:
        m = n.get(c["name"], 2)
        bones = ["%s_%d" % (c["name"], i + 1) for i in range(m)]
        joints = [rig.J[b] for b in bones] + [rig.tips[c["name"]]]
        rest = [joints[i + 1] - joints[i] for i in range(m)]
        ln = np.array([np.linalg.norm(r) for r in rest])
        rdir = np.array([r / l for r, l in zip(rest, ln)])
        par = c["parent"]
        O = X[par] + xf.mv(G[par], joints[0] - rig.J[par])
        B = G[par] if c["target"] is None else G[par] @ c["target"]
        if c.get("lean"):                  # hangs from the head but lies on the body: a braid over the shoulder
            B = G[c["lean"]]
        out = np.zeros((F, m, 3))
        x = O[0] + np.cumsum(np.array([B[0] @ r for r in rest]), 0)
        v = np.zeros_like(x)
        kk = np.array([c["k"]] + [c["k2"]] * (m - 1))
        reps = max(3, int(np.ceil(3.0 / period))) if loop else 0
        pre = 0 if loop else 60 * SUB
        total = (reps + 1) * N * SUB if loop else (F - 1) * SUB + 1
        phase = np.arange(m) * 1.15
        scarf = c["name"] == "scarf" or m == 4
        r_body = c.get("r", rig.d.get("body_r", 0.13))
        for step in range(-pre, total):
            tt = max(step, 0) / SUB
            i0 = int(tt) % N if loop else min(int(tt), F - 1)
            fr = tt - int(tt)
            i1 = i0 + 1 if i0 + 1 < F else i0
            o = O[i0] * (1 - fr) + O[i1] * fr
            b = B[i0] * (1 - fr) + B[i1] * fr
            cb = G["chest"][i0] * (1 - fr) + G["chest"][i1] * fr if heavy else None
            if calm and step > -pre:
                R = b @ b_.T           # turns with the body, but a bow must not throw it over the head
                ry = math.atan2(R[0, 2] - R[2, 0], R[0, 0] + R[2, 2])
                turn = np.array([[math.cos(ry), 0, -math.sin(ry)], [0, 1, 0], [math.sin(ry), 0, math.cos(ry)]])
                if heavy:
                    turn = (1 - heavy) * turn + heavy * (cb @ cb_.T).T
                x = x + calm * (o + (x - o_) @ turn - x)
            o_, b_, cb_ = o, b, cb
            bd = c["bend"][i0] * (1 - fr) + c["bend"][i1] * fr if c.get("bend") is not None else None
            w = wind[i0] * (1 - fr) + wind[i1] * fr
            if step >= 0 and step % SUB == 0:
                fi = step // SUB
                if not loop:
                    out[fi] = x
                elif fi >= reps * N:
                    out[fi - reps * N] = x
            tm = step * dt
            sp = np.linalg.norm(w)
            # flutter: a wave that travels down the cloth, whole periods per loop
            h1 = max(1, round(period * (1.3 + 0.30 * sp)))
            h2 = max(1, round(period * (0.6 + 0.17 * sp)))
            pw = 2 * np.pi * tm / period
            a1 = np.sin(h1 * pw - phase * 1.3)
            a2 = np.sin(h2 * pw - phase + 0.8)
            fl = c["flut"] * (0.04 * sp + 0.035 * sp * min(sp, 5.0))      # a breeze only stirs it, speed makes it snap
            wv = w + np.stack([fl * a1, fl * 0.32 * a2, 0 * a1], -1)
            goal = np.empty_like(x)
            # each bone aims to continue the rest shape of its parent's current direction
            prev, Rb = o, b
            for i in range(m):
                if i == 1 and bd is not None:
                    Rb = Rb @ bd
                goal[i] = prev + (Rb @ rdir[i]) * ln[i]
                if i < m - 1:
                    d = x[i] - prev
                    d = d / (np.linalg.norm(d) + 1e-9)
                    Rb = xf.between(Rb @ rdir[i], d) @ Rb
                prev = x[i]
            acc = kk[:, None] * (goal - x) + (c["drag"] + c.get("quad", 0) * np.linalg.norm(wv - v, axis=1, keepdims=True)) * (wv - v) - (c["damp"] * (0.25 if scarf else 1) + 8 * calm) * v
            acc[:, 1] -= c["grav"]
            v = v + acc * dt
            xn = x + v * dt
            prev = o
            for i in range(m):
                q = xn[i]
                if scarf and i >= 0:
                    # stay out of the torso: a vertical-ish capsule from hips to neck
                    hp, nk = X["hips"][i0], X["neck"][i0]
                    if heavy:              # a body that shoots up must not run into the cloth it takes along
                        hp, nk = hp * (1 - fr) + X["hips"][i1] * fr, nk * (1 - fr) + X["neck"][i1] * fr
                    ax = nk - hp
                    u = np.clip(((q - hp) @ ax) / (ax @ ax), 0, 1)
                    cc = hp + ax * u
                    dd = q - cc
                    l = np.linalg.norm(dd)
                    if l < r_body:
                        q = cc + dd / (l + 1e-9) * r_body
                    if q[1] < 0.04:
                        q = np.array([q[0], 0.04, q[2]])
                d = q - prev
                if "limit" in c:       # how many degrees it may leave its place on the body, whatever pulls at it
                    g_, d = b @ rdir[i], d / (np.linalg.norm(d) + 1e-9)
                    co, lm = float(d @ g_), math.radians(c["limit"])
                    if co < math.cos(lm):
                        d = g_ * math.cos(lm) + xf.unit(d - g_ * co) * math.sin(lm)
                xn[i] = prev + d / (np.linalg.norm(d) + 1e-9) * ln[i]
                prev = xn[i]
            v = (xn - x) / dt
            sp2 = np.linalg.norm(v, axis=1, keepdims=True)
            v = v * np.minimum(1.0, 14.0 / np.maximum(sp2, 1e-6))
            x = xn
        if loop:
            # last frame equals the first; spread the remaining drift over the cycle
            out[F - 1] = x
            u = np.linspace(0, 1, F)[:, None, None]
            out = out - (out[F - 1] - out[0]) * u
        prevp, Q = O, G[par]
        for i, bn in enumerate(bones):
            X[bn] = prevp
            d = xf.unit(out[:, i] - prevp)
            G[bn] = xf.between(xf.mv(Q, rdir[i]), d) @ Q
            Q = G[bn]
            prevp = prevp + d * ln[i]
