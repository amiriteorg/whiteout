"""Every human clip. Gaits are computed from speed; everything else is keyed poses with overlap.
Shorthand in key dicts: aL aR aB = arm left/right/both, lL.. = leg, fL.. = foot, hL.. = hand target, h = hips."""
import numpy as np
from . import xf, combat, feats, elder, works
from .pose import Curves, evaluate

RIDE_H = .80          # metres: the hips bone in every riding clip, straight above the root, whoever rides

FPS = 30.0
BREEZE = {"wind.x": .7, "wind.y": 0.15, "wind.z": -.8}
SHORT = {"a": "arm_", "l": "leg_", "f": "foot_", "h": "hand_"}


def ex(d):
    """Expand shorthand."""
    out = {}
    for k, v in d.items():
        a, b = k.split(".")
        if a == "h":
            out["hips." + b] = v
        elif len(a) == 2 and a[0] in SHORT and a[1] in "LRB":
            for s in ("lr" if a[1] == "B" else a[1].lower()):
                out["%s%s.%s" % (SHORT[a[0]], s, b)] = v
        else:
            out[k] = v
    return out


def mirror(d):
    """Left/right swap of an expanded dict."""
    o = {}
    for k, v in d.items():
        if "_l." in k:
            k = k.replace("_l.", "_r.")
        elif "_r." in k:
            k = k.replace("_r.", "_l.")
        elif k.endswith((".yaw", ".roll")) or k in ("hips.x", "wind.x", "gun.x"):
            v = -v
        o[k] = v
    return o


LAG = {"spine": 0.012, "chest": 0.028, "neck": 0.045, "head": 0.055, "arm": 0.040, "hand": 0.03}


def keyed(T, keys, base, loop=False, lag=1.0, fps=FPS):
    """keys: [(time, {param: value})]. A parameter is only keyed where it is named; base fills the rest."""
    n = T * fps
    F = int(np.ceil(n - 1e-6)) + 1
    t = np.minimum(np.arange(F) / fps, T)
    P = Curves(F, ex(base))
    tr = {}
    for tk, d in keys:
        for k, v in ex(d).items():
            tr.setdefault(k, []).append((tk, v))
    for k, kv in tr.items():
        kv.sort(key=lambda a: a[0])
        ts, vs = [a for a, _ in kv], [b for _, b in kv]
        b0 = P[k][0] if k in P else (1.0 if k.endswith(".ik") and k.startswith("leg") else 0.0)
        L = 0.0
        for g, s in LAG.items():
            if k.startswith(g) and not k.endswith((".ik", ".stab")):
                L = s * lag
        if loop:
            if ts[0] > 1e-6:
                ts, vs = [0.0] + ts, [vs[0] if len(vs) == 1 else b0] + vs
            if ts[-1] < T - 1e-6:
                ts, vs = ts + [T], vs + [vs[0]]
            else:
                vs[-1] = vs[0]
            P[k] = xf.pchip(ts, vs, np.mod(t - L, T) if L else t, True)
        else:
            if ts[0] > 1e-6:
                ts, vs = [0.0] + ts, [b0] + vs
            # overlap without breaking the first and last pose: warp time in the middle only
            w = np.sin(np.pi * np.clip(t / T, 0, 1)) if L else 0
            P[k] = xf.pchip(ts, vs, t - L * w)
    return P, t, loop


# ------------------------------------------------------------------ gaits
def gait(rig, st, speed, N, duty, heading=0.0, stance=((0, 18), (.18, 0), (.5, 0), (1, -45)), lift=(.22, .30, .10),
         fsw=-50, mid=0.0, bob=.035, bobp=.12, sway=.03, hyaw=8, cyaw=9, lean=6, clean=4, roll=3, arm=(5, 32), elbow=(35, 22),
         abd=10, width=0.0, pelvis=0.0, fyaw=6, tilt=0, hcross=0, track=0.0, zoff=0.0, k1=.55, k2=.35, base=None, hpitch=0):
    """Left foot lands at phase 0, right at 0.5. Lengths in leg lengths, speed in m/s. The planted foot moves at exactly
    -speed; heel, ball and toe roll over the snow."""
    N += N % 2                                    # contact and toe-off fall on whole frames for both feet
    duty = max(2, round(duty * N)) / N
    T = N / FPS
    F = N + 1
    p = np.arange(F) / N
    P = Curves(F, ex(base if base is not None else st["base"]))
    L = rig.L
    v = speed / L
    hd = np.array([np.sin(heading * xf.D2R), np.cos(heading * xf.D2R)])    # x, z
    half = v * T * duty / 2
    sk, sv = zip(*stance)
    for k, s, off in (("l", 1, 0.0), ("r", -1, 0.5)):
        q = np.mod(p - off + 1e-6, 1.0)
        on = q <= duty + 1e-5
        sfrac = np.clip(q / duty, 0, 1)
        u = np.clip((q - duty) / (1 - duty), 0, 1)
        ph_st = xf.pchip(sk, sv, sfrac)
        ph_sw = xf.pchip([0, .30, .70, 1], [sv[-1], fsw, 2 if sv[0] >= 0 else sv[0], sv[0]], u)
        ph = np.where(on, ph_st, ph_sw)
        anc = mid + half * (1 - 2 * sfrac)
        # swing: ankle path between the toe-off and contact poses with matched velocity
        z1, y1 = rig.roll(sv[-1], (mid - half) * L)
        z0, y0 = rig.roll(sv[0], (mid + half) * L)
        z1, y1, z0, y0 = [float(a) / L for a in (z1, y1, z0, y0)]
        fc = 1.0 if abs(heading) < 91 else -1.0
        if fc < 0:      # rolling happens along the foot, not along the travel
            z1, z0 = (mid - half) - (z1 - (mid - half)), (mid + half) - (z0 - (mid + half))
        Ts = T * (1 - duty)
        m1, m0 = -v * Ts * k1, -v * Ts * k2
        h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
        h01, h11 = 1 - h00, u ** 3 - u ** 2
        zs = h00 * z1 + h10 * m1 + h01 * z0 + h11 * m0
        ys = xf.pchip([0, .28, .62, 1], [y1, y1 + lift[0], max(y0, 0) + lift[1] * .8, y0], u) + lift[2] * np.sin(np.pi * u) ** 2
        rz, ry = rig.roll(ph, 0.0)
        along = np.where(on, anc, zs - fc * rz / L)
        up = np.where(on, 0.0, ys - ry / L)
        P["foot_%s.y" % k] = np.where(on, 0.0, np.maximum(up, 0.007))     # clear of the snow whenever it is not planted
        P["foot_%s.pitch" % k] = ph
        P["foot_%s.yaw" % k] = np.full(F, float(fyaw + s * pelvis))
        hx = rig.J["upper_leg_l"][0] / L
        c, sn = np.cos(pelvis * xf.D2R), np.sin(pelvis * xf.D2R)
        # foot track: under the rotated hip joints, pulled towards the centre line by `track`
        bx, bz = s * hx * (1 - track) * c, -s * hx * (1 - track) * sn
        wx = bx + along * hd[0] + s * width
        P["foot_%s.x" % k] = s * wx - hx
        P["foot_%s.z" % k] = bz + along * hd[1] + zoff
        P["leg_%s.ik" % k] = np.ones(F)
        P["leg_%s.out" % k] = np.full(F, st.get("knee_out", 4.0))
    w = 2 * np.pi
    C = lambda ph, h=1: np.cos(w * h * (p - ph))
    ms = duty / 2
    P["hips.y"] = P.g("hips.y") + bob * C(ms + bobp / 2 if bob >= 0 else ms, 2)
    P["hips.x"] = P.g("hips.x") + sway * C(ms)
    P["hips.z"] = P.g("hips.z") + 0.012 * C(ms + .10, 2)
    P["hips.yaw"] = pelvis - hyaw * C(.02)
    P["hips.roll"] = roll * C(ms - .02) + tilt
    P["hips.pitch"] = lean + hpitch + 1.6 * C(ms + .15, 2)
    tot = cyaw * C(.05) + st.get("cy0", 0)
    P["spine.yaw"] = 0.45 * (tot + hyaw * C(.03) - pelvis)
    P["chest.yaw"] = 0.55 * (tot + hyaw * C(.05) - pelvis)
    P["spine.pitch"] = clean * .5 + 1.5 * C(ms + .22, 2)
    P["chest.pitch"] = clean * .5 + 1.5 * C(ms + .27, 2)
    P["spine.roll"] = -roll * .8 * C(ms + .01) - tilt * .5
    P["chest.roll"] = -roll * .7 * C(ms + .04) - tilt * .5
    P["head.stab"] = np.full(F, 0.88)
    P["gaze.pitch"] = np.full(F, st.get("gaze", 2.0)) + 1.2 * C(ms + .3, 2)
    P["gaze.yaw"] = np.zeros(F) + st.get("gy", 0)
    P["gaze.roll"] = 1.5 * C(ms + .1)
    for k, s in (("l", -1), ("r", 1)):
        ph = .045
        c1 = s * C(ph)
        lagc = s * C(ph + .055)
        P["arm_%s.swing" % k] = arm[0] + arm[1] * c1 + 4 * C(ph + .02, 2)
        P["arm_%s.elbow" % k] = elbow[0] + elbow[1] * lagc
        P["arm_%s.abd" % k] = abd - hcross * np.maximum(lagc, 0) + 3.0 * C(ms + .1, 2)
        P["arm_%s.twist" % k] = 10 + hcross * .8 * np.maximum(lagc, 0)
        P["arm_%s.hflex" % k] = 14 + 9 * s * C(ph + .13)
        P["arm_%s.hdev" % k] = 8 * s * C(ph + .10)
        P["arm_%s.shfwd" % k] = 7 * c1
        P["arm_%s.shup" % k] = 2 + 2.5 * C(ms + bobp / 2 + .1, 2)
    if st.get("hold") == "one":       # the launcher stays level in front of the hip while the free arm does the swinging
        c1 = C(.045)
        P["arm_r.swing"] = 4 + .34 * arm[1] * c1 + 3 * C(.06, 2)
        P["arm_r.elbow"] = 76 + 7 * C(.12) + 4 * C(ms, 2)
        P["arm_r.abd"] = abd + 7 + 2 * C(ms + .1, 2)
        P["arm_r.twist"] = np.full(F, 4.0)
        P["arm_r.hdev"] = -10 + 5 * C(.16)
        P["arm_r.hflex"] = np.full(F, 4.0)
    P["wind.x"] = np.full(F, .8 - speed * hd[0])
    P["wind.y"] = np.full(F, .4)
    P["wind.z"] = np.full(F, -speed * hd[1] - .4)
    return P, p * T, True


# ------------------------------------------------------------------ the clip list
def make(rig, st):
    """st: style dict from cast.py (base stance, tempo, attitude). Returns {name: (P, t, loop, autodrop)}"""
    C = {}
    L, d = rig.L, rig.d
    B = dict({"h.y": -.012, "fL.x": .05, "fR.x": .05, "fL.yaw": 14, "fR.yaw": 16, "lB.out": 4,
              "aB.swing": -2, "aB.abd": 9, "aB.elbow": 20, "aB.hflex": 14, "aB.twist": 12, "head.pitch": -1}, **st.get("stance", {}))
    B.update(BREEZE)
    if st.get("glider"):                # whoever carries a weapon has a fist round it; the left hand hangs half closed
        B.update({"fing_r.curl": .88, "fing_l.curl": .5})
    st = dict(st)
    st["base"] = dict(B)
    q = st.get("tempo", 1.0)            # >1 slower and heavier
    heavy = st.get("heavy", 0.0)
    air = dict(B, **{"lB.ik": 0, "head.stab": .75, "gaze.pitch": 6})
    R = lambda s: max(6, int(round(s * q * FPS)))

    def add(name, r, drop=True):
        C[name] = r + (drop,)
    g = st.get("gait", {})
    G = lambda s: R(s * g.get("pace", 1.0))         # pace < 1: quicker, shorter steps at the same speed

    # ---- idle: weight on one leg, breath travels hips > chest > shoulders > head
    I = st.get("idle", {})
    a = dict({"h.x": -.105, "h.y": -.030, "h.roll": -6.5, "h.yaw": -7, "spine.roll": 5, "chest.roll": 4.5, "chest.yaw": 6,
              "fL.x": .13, "fL.z": .13, "fL.yaw": 28, "fR.x": .010, "fR.z": -.02, "fR.yaw": 12, "lL.out": 8,
              "aL.swing": 3, "aL.abd": 10, "aL.elbow": 24, "aR.swing": -3, "aR.abd": 12, "aR.elbow": 17, "head.roll": -2,
              "head.yaw": 6, "chest.pitch": 0, "spine.pitch": 0, "aB.shup": 0, "neck.pitch": 2}, **I)
    ia = ex(a)

    def off(dd, **k):
        o = {}
        for n, v in ex({x.replace("__", "."): y for x, y in k.items()}).items():
            o[n] = ia.get(n, ex(B).get(n, 0.0)) + v
        return o
    T = 4.0
    add("idle", keyed(T, [
        (0, a),
        (.9, off(a, spine__pitch=-1.8, chest__pitch=-3.6, aB__shup=5.5, h__y=.008, aB__abd=2.5, head__pitch=1.5, head__yaw=5)),
        (1.9, off(a, spine__pitch=.9, chest__pitch=1.4, aB__shup=-.5, h__y=-.010, h__x=.020, h__roll=.8, aB__abd=0, head__pitch=-1.5, head__yaw=-15, neck__yaw=-5,
                  aL__elbow=4, aL__hflex=4)),
        (2.9, off(a, spine__pitch=-1.4, chest__pitch=-3.2, aB__shup=5, h__y=.004, h__x=.026, h__roll=1.2, aB__abd=2, head__yaw=-20, neck__yaw=-7, head__roll=3,
                  chest__yaw=-3, h__yaw=2, aR__swing=3)),
        (4.0, a)], B, True, 2.2))
    T = 5.0
    add("idle_look", keyed(T, [
        (0, a),
        (.7, off(a, head__yaw=30, neck__yaw=12, chest__yaw=3, aL__elbow=0, chest__pitch=-1)),
        (1.15, off(a, head__yaw=42, neck__yaw=17, chest__yaw=14, spine__yaw=8, h__yaw=5, h__x=.02, head__pitch=-5, chest__pitch=-2, aR__swing=8)),
        (2.1, off(a, head__yaw=40, neck__yaw=17, chest__yaw=15, spine__yaw=8, h__yaw=5, h__x=.03, head__pitch=-6, chest__pitch=0, aR__swing=8)),
        (2.75, off(a, head__yaw=-34, neck__yaw=-14, chest__yaw=2, spine__yaw=0, h__yaw=2, h__x=.10, h__y=-.012, head__pitch=3, chest__pitch=1)),
        (3.2, off(a, head__yaw=-52, neck__yaw=-18, chest__yaw=-17, spine__yaw=-9, h__yaw=-2, h__x=.115, h__y=0, head__pitch=-3,
                  aL__swing=10, aL__elbow=16, aR__swing=-6, chest__pitch=-2)),
        (4.1, off(a, head__yaw=-50, neck__yaw=-18, chest__yaw=-17, spine__yaw=-9, h__yaw=-2, h__x=.11, h__y=-.004, head__pitch=-4,
                  aL__swing=10, aL__elbow=16, aR__swing=-6, chest__pitch=0)),
        (5.0, a)], B, True, 2.0))

    # ---- gaits
    gb = {k: v for k, v in B.items()}
    walk = dict(stance=((0, 20), (.16, 0), (.50, -2), (1, -48)), lift=(.10, .14, .02), fsw=-42, bob=.030, bobp=.10, sway=.045, hyaw=11,
                cyaw=11, lean=4, clean=3, roll=5.5, arm=(2, 30), elbow=(30, 14), abd=9, track=.45, hcross=5)
    walk.update(g.get("walk", {}))
    add("walk", gait(rig, st, 2.8, G(.60), .50, base=gb, **walk), "const")
    run = dict(stance=((0, 7), (.14, 0), (.42, -5), (1, -58)), lift=(.34, .34, .06), fsw=-95, bob=-.066, sway=.024, hyaw=14, cyaw=17, lean=6,
               clean=3, roll=6.5, arm=(4, 44), elbow=(78, 24), abd=12, track=.6, hcross=12, mid=-.075)
    run.update(g.get("run", {}))
    add("run", gait(rig, st, 4.7, G(.533), .28, base=dict(gb, **{"h.y": -.055}), **run), "const")
    spr = dict(stance=((0, -6), (.2, -5), (.45, -14), (1, -64)), lift=(.46, .46, .06), fsw=-112, bob=-.060, sway=.012, hyaw=16, cyaw=18, lean=10.5,
               clean=5, roll=5, arm=(6, 62), elbow=(88, 26), abd=10, track=.75, hcross=14, mid=-.12)
    spr.update(g.get("sprint", {}))
    add("sprint", gait(rig, st, 6.5, G(.467), .215, base=dict(gb, **{"h.y": -.06}), **spr), "const")
    add("walk_back", gait(rig, st, 2.6, R(.533), .50, heading=180, base=dict(gb, **{"h.y": -.05}),
                          stance=((0, -26), (.25, -2), (.70, 0), (1, 8)), lift=(.10, .16, .02), fsw=6, bob=.02, sway=.03, hyaw=-6, cyaw=-6,
                          lean=-2, clean=9, roll=3, arm=(8, -18), elbow=(48, 6), abd=16, track=.3, k1=.5, k2=.4), "const")
    sd = dict(stance=((0, 4), (.15, 0), (.5, -4), (1, -48)), lift=(.16, .20, .04), fsw=-48, bob=-.032, sway=.015, hyaw=8, cyaw=5, lean=3, clean=5,
              roll=3, arm=(12, 18), elbow=(58, 10), abd=15, track=.5, fyaw=0)
    add("strafe_l", gait(rig, st, 2.6, R(.533), .42, heading=90, pelvis=58, tilt=4, base=dict(gb, **{"h.y": -.05}), **sd), "const")
    add("strafe_r", gait(rig, st, 2.6, R(.533), .42, heading=-90, pelvis=-58, tilt=-4, base=dict(gb, **{"h.y": -.05}), **sd), "const")

    # ---- the same steps with nothing in the hands: hips and legs to the last digit those of the clip without _free, both arms swing alike
    if st.get("free") is not None:
        fr = st["free"]
        loose = {"fing_l.curl": .34, "fing_r.curl": .34}
        sf = dict(st, hold=None)
        for n_, kw, v_, T_, du, hy in (("walk", walk, 2.8, .60, .50, None), ("run", run, 4.7, .533, .28, -.055), ("sprint", spr, 6.5, .467, .215, -.06)):
            b_ = dict(gb, **loose, **({} if hy is None else {"h.y": hy}))
            if n_ != "walk":         # a runner's hand is closed further, without a grip
                b_.update({"fing_l.curl": .55, "fing_r.curl": .55})
            only = {k: v for k, v in fr.get(n_, {}).items() if k in ("arm", "elbow", "abd", "hcross", "cyaw")}
            add(n_ + "_free", gait(rig, sf, v_, G(T_), du, base=b_, **dict(kw, **only)), "const")
        P, t, lp, dr = C["idle"]
        P, src = Curves(P.F), P
        P.update(src)
        for k, v in loose.items():
            P[k] = np.full(P.F, v)
        C["idle_free"] = (P, t, lp, dr)

    # ---- turning in place, 90 degrees over 0.5 s: planted feet counter-turn, then step round
    def turn(s):
        T = .5
        F = 16
        P = Curves(F, ex(B))
        t = np.arange(F) / FPS
        rate = 90.0 / T
        hx = rig.J["upper_leg_l"][0] / L + .05
        first, second = ("l", "r") if s > 0 else ("r", "l")
        for k, t0, t1 in ((first, .07, .27), (second, .25, .45)):
            sg = 1 if k == "l" else -1
            u = xf.sm(t0, t1, t)
            # world heading of the foot minus the body heading the game applies
            ang = s * (90 * u - rate * t)
            r = np.array([sg * hx, 0.0])
            a_ = ang * xf.D2R
            x, z = r[0] * np.cos(a_), -r[0] * np.sin(a_)
            P["foot_%s.x" % k] = sg * x - rig.J["upper_leg_l"][0] / L
            P["foot_%s.z" % k] = z
            P["foot_%s.yaw" % k] = sg * ang + 14
            up = np.sin(np.pi * np.clip((t - t0) / (t1 - t0), 0, 1))
            P["foot_%s.y" % k] = .11 * up
            P["foot_%s.pitch" % k] = -22 * up
        w = np.sin(np.pi * t / T)
        P["head.yaw"] = s * 24 * w
        P["chest.yaw"] = s * 10 * np.sin(np.pi * np.clip(t / T * 1.1, 0, 1))
        P["hips.yaw"] = -s * 12 * np.sin(np.pi * np.clip(t / T * 1.3, 0, 1)) ** 1
        P["hips.y"] = P["hips.y"] - .045 * w
        P["hips.x"] = s * .05 * np.sin(2 * np.pi * t / T)
        for k, sg in (("l", 1), ("r", -1)):
            P["arm_%s.swing" % k] = P["arm_%s.swing" % k] - s * sg * 14 * w
            P["arm_%s.abd" % k] = P["arm_%s.abd" % k] + 9 * w
            P["arm_%s.elbow" % k] = P["arm_%s.elbow" % k] + 14 * w
        P["wind.x"] = BREEZE["wind.x"] - s * 2.5 * w
        return P, t, False
    add("turn_l", turn(1))
    add("turn_r", turn(-1))

    # ---- air
    rise = {"h.pitch": 4, "spine.pitch": -4, "chest.pitch": -8, "lL.swing": 62, "lL.knee": 86, "lL.ankle": -18, "lR.swing": -14, "lR.knee": 34,
            "lR.ankle": -38, "lB.abd": 5, "aL.swing": 60, "aL.abd": 34, "aL.elbow": 48, "aR.swing": 22, "aR.abd": 48, "aR.elbow": 42, "h.y": .02,
            "h.yaw": 8, "chest.yaw": -10, "aB.shup": 10, "wind.y": -3.5}
    add("jump", keyed(.35, [
        (0, {"h.y": -.17, "h.pitch": 20, "spine.pitch": 10, "chest.pitch": 6, "lB.swing": 58, "lB.knee": 92, "lB.ankle": 30, "aB.swing": -46, "aB.abd": 18,
             "aB.elbow": 26, "wind.y": 0}),
        (.10, {"h.y": .05, "h.pitch": 5, "spine.pitch": -6, "chest.pitch": -9, "lL.swing": 14, "lL.knee": 18, "lR.swing": -12, "lR.knee": 8, "lB.ankle": -48,
               "aB.swing": 48, "aB.abd": 26, "aB.elbow": 40, "aB.shup": 12, "wind.y": -5}),
        (.35, rise)], air))
    fl = {"h.pitch": 7, "spine.pitch": 2, "chest.pitch": -3, "lL.swing": 38, "lL.knee": 62, "lL.ankle": -12, "lR.swing": 8, "lR.knee": 46, "lR.ankle": -28,
          "lB.abd": 9, "aL.swing": 30, "aL.abd": 78, "aL.elbow": 38, "aR.swing": 18, "aR.abd": 84, "aR.elbow": 44, "aB.shup": 14, "aB.hflex": -14, "aB.twist": -20,
          "h.yaw": 0, "gaze.pitch": 16, "coat.lift": 10}
    add("fall", keyed(.8, [
        (0, fl),
        (.2, {"aL.abd": 92, "aR.abd": 74, "aL.swing": 38, "aR.swing": 10, "lL.swing": 30, "lR.swing": 16, "h.roll": 3}),
        (.4, {"aL.abd": 80, "aR.abd": 90, "aL.swing": 24, "aR.swing": 26, "lL.swing": 24, "lL.knee": 52, "lR.swing": 26, "lR.knee": 58, "h.pitch": 9, "h.roll": 0, "h.yaw": -3}),
        (.6, {"aL.abd": 72, "aR.abd": 94, "aL.swing": 18, "aR.swing": 30, "lL.swing": 32, "lR.swing": 15, "h.roll": -3}),
        (.8, fl)], dict(air, **{"wind.y": 7.0, "wind.z": -2.5, "wind.x": .6}), True))
    if st.get("twist"):
        tuck = {"lB.swing": 78, "lB.knee": 104, "aB.swing": 42, "aB.abd": 2, "aB.elbow": 118, "aB.twist": 40, "spine.pitch": 12, "chest.pitch": 8}
        dj = [(0, dict(rise, **{"h.yaw": 0, "lB.swing": 40, "lB.knee": 70, "aB.swing": -20, "aB.abd": 50, "aB.elbow": 30})),
              (.06, {"h.yaw": -14, "aB.abd": 66, "aB.elbow": 24}),
              (.17, dict(tuck, **{"h.yaw": 118, "h.pitch": 12, "h.roll": 10, "h.y": .06})),
              (.31, {"h.yaw": 305, "lB.swing": 58, "lB.knee": 88, "aB.elbow": 84, "aB.abd": 24, "h.roll": -4, "h.y": .06}),
              (.45, dict({k: v for k, v in rise.items() if k != "h.yaw"}, **{"h.yaw": 360, "aL.abd": 62, "aR.abd": 70, "h.y": .02, "h.roll": 0}))]
        add("double_jump", keyed(.45, dj, dict(air, **{"head.stab": 0, "wind.y": -5}), lag=.5))
    else:
        tuck = {"lB.swing": 112, "lB.knee": 128, "lB.ankle": -20, "aB.swing": 74, "aB.abd": 6, "aB.elbow": 62, "spine.pitch": 24, "chest.pitch": 20, "neck.pitch": 14, "head.pitch": 12}
        dj = [(0, dict(rise, **{"h.pitch": 0, "lB.swing": 30, "lB.knee": 60, "aB.swing": 96, "aB.abd": 24, "aB.elbow": 26, "h.yaw": 0})),
              (.05, {"h.pitch": 14, "aB.swing": 140, "h.y": .05}),
              (.15, dict(tuck, **{"h.pitch": 110, "h.y": .12, "h.z": -.06})),
              (.30, {"h.pitch": 278, "lB.swing": 106, "lB.knee": 122, "aB.swing": 60, "h.y": .12, "h.z": .05, "spine.pitch": 18, "chest.pitch": 14}),
              (.45, dict({k: v for k, v in rise.items() if k != "h.pitch"}, **{"h.pitch": 364, "h.y": .02, "h.z": 0, "neck.pitch": 0, "head.pitch": -2, "aL.abd": 60, "aR.abd": 66}))]
        add("double_jump", keyed(.45, dj, dict(air, **{"head.stab": 0, "wind.y": -5}), lag=.3))
    gl = {"h.pitch": 66, "spine.pitch": 5, "chest.pitch": 3, "h.y": .10, "aB.abd": 84, "aB.swing": -14, "aB.elbow": 14, "aB.twist": -24, "aB.shup": 6, "aB.hflex": -8,
          "lL.swing": -3, "lL.knee": 14, "lR.swing": 4, "lR.knee": 26, "lB.ankle": -52, "lB.abd": 5, "h.roll": 0, "h.yaw": 0}
    glb = dict(air, **{"head.stab": .9, "gaze.pitch": 14, "wind.z": -8.5, "wind.y": 2.2, "wind.x": .3})
    add("glide", keyed(2.4, [
        (0, gl),
        (.6, {"h.roll": 5, "h.y": .125, "aL.abd": 88, "aR.abd": 79, "h.pitch": 64, "lL.knee": 20, "lR.knee": 18, "chest.yaw": 3, "gaze.roll": 2}),
        (1.2, {"h.roll": 0, "h.y": .09, "aL.abd": 83, "aR.abd": 85, "h.pitch": 68, "lL.swing": 3, "lR.swing": -3, "lL.knee": 26, "lR.knee": 12, "chest.yaw": 0, "gaze.roll": 0}),
        (1.8, {"h.roll": -5, "h.y": .12, "aL.abd": 79, "aR.abd": 88, "h.pitch": 65, "chest.yaw": -3, "gaze.roll": -2}),
        (2.4, gl)], glb, True))
    add("flap", keyed(.5, [
        (0, gl),
        (.13, {"h.pitch": 52, "spine.pitch": -4, "chest.pitch": -9, "h.y": .04, "aB.abd": 128, "aB.elbow": 34, "aB.swing": -10, "aB.shup": 18, "lB.swing": 16, "lL.knee": 44, "lR.knee": 52}),
        (.28, {"h.pitch": 46, "spine.pitch": 14, "chest.pitch": 12, "h.y": .22, "aB.abd": 36, "aB.elbow": 10, "aB.swing": 8, "aB.shup": -4, "lB.swing": -10, "lB.knee": 8}),
        (.5, gl)], glb))
    add("dash", keyed(.35, [
        (0, {"h.pitch": 16, "h.y": -.14, "lL.swing": 44, "lL.knee": 62, "lR.swing": -4, "lR.knee": 46, "aB.swing": 14, "aB.elbow": 62, "aB.abd": 14}),
        (.07, {"h.pitch": 44, "h.y": -.17, "spine.pitch": 8, "chest.pitch": 4, "lL.swing": 88, "lL.knee": 72, "lL.ankle": 8, "lR.swing": -16, "lR.knee": 6, "lR.ankle": -58,
               "aB.swing": -58, "aB.elbow": 12, "aB.abd": 26, "aB.twist": -10, "h.yaw": -10, "chest.yaw": 8}),
        (.22, {"h.pitch": 40, "h.y": -.13, "lL.swing": 78, "lL.knee": 64, "lR.swing": -22, "lR.knee": 14, "aB.swing": -66, "aB.abd": 30, "h.yaw": -12}),
        (.35, {"h.pitch": 18, "h.y": -.06, "spine.pitch": 4, "chest.pitch": 3, "lL.swing": 34, "lL.knee": 30, "lL.ankle": 0, "lR.swing": -12, "lR.knee": 62, "lR.ankle": -30, "aL.swing": -30,
               "aR.swing": 30, "aB.elbow": 66, "aB.abd": 14, "h.yaw": -6, "chest.yaw": 8})],
        dict(air, **{"wind.z": -11, "wind.y": .5, "gaze.pitch": 4, "head.stab": .85}), lag=.5))

    # ---- ground contact
    add("land", keyed(.3, [
        (0, {"h.y": -.06, "h.pitch": 8, "aB.abd": 56, "aB.swing": 22, "aB.elbow": 34, "aB.shup": 8, "fL.z": .10, "fR.z": -.08, "fB.x": .09, "fB.pitch": -12, "wind.y": 5}),
        (.07, {"h.y": -.27 - .05 * heavy, "h.pitch": 24, "spine.pitch": 9, "chest.pitch": 7, "aB.abd": 28, "aB.swing": -18, "aB.elbow": 22, "aB.shup": -4, "fB.pitch": 0, "head.pitch": -14, "wind.y": 1}),
        (.18, {"h.y": -.13, "h.pitch": 12, "spine.pitch": 5, "chest.pitch": 3, "aB.abd": 20, "aB.swing": 6, "aB.elbow": 34}),
        (.3, {"h.y": -.02, "h.pitch": 1, "spine.pitch": 0, "chest.pitch": 0, "aB.abd": 11, "aB.swing": -1, "aB.elbow": 22, "aB.shup": 0, "head.pitch": -1, "wind.y": .35})], B, lag=.6))
    add("land_hard", keyed(.7, [
        (0, {"h.y": -.10, "h.pitch": 10, "aB.abd": 66, "aB.swing": 20, "aB.elbow": 30, "aB.shup": 10, "fL.z": .22, "fR.z": -.20, "fB.x": .14, "fL.pitch": 0, "fR.pitch": -14, "wind.y": 7}),
        (.09, {"h.y": -.52, "h.pitch": 44, "spine.pitch": 16, "chest.pitch": 10, "h.yaw": -14, "aR.abd": 6, "aR.swing": 62, "aR.elbow": 10, "aL.abd": 62, "aL.swing": -50, "aL.elbow": 16,
               "fR.pitch": -46, "head.pitch": -18, "neck.pitch": -10, "aB.shup": 0, "wind.y": 1}),
        (.22, {"h.y": -.58, "h.pitch": 50, "spine.pitch": 19, "chest.pitch": 12, "aR.swing": 70, "aL.swing": -58, "fR.pitch": -50, "head.pitch": -22}),
        (.44, {"h.y": -.30, "h.pitch": 30, "spine.pitch": 12, "chest.pitch": 8, "aR.swing": 34, "aR.elbow": 26, "aL.swing": -20, "aL.abd": 30, "fR.pitch": -26, "h.yaw": -8}),
        (.7, {"h.y": -.02, "h.pitch": 2, "spine.pitch": 1, "chest.pitch": 0, "h.yaw": 0, "aB.swing": -2, "aB.abd": 11, "aB.elbow": 22, "fR.pitch": 0, "head.pitch": -1, "neck.pitch": 0, "wind.y": .35})],
        B, lag=.8))
    hip0 = rig.J["hips"][1] / L
    hh = lambda m: m / L - hip0                 # hips height in metres -> hips.y
    br = d["body_r"]
    curl = {"spine.pitch": 34, "chest.pitch": 30, "neck.pitch": 26, "head.pitch": 26, "lB.swing": 118, "lB.knee": 132, "aB.swing": 78, "aB.elbow": 74, "aB.abd": 12}
    add("roll", keyed(.6, [
        (0, {"h.y": -.18, "h.pitch": 26, "lL.swing": 60, "lL.knee": 70, "lR.swing": 4, "lR.knee": 40, "aB.swing": 60, "aB.elbow": 40, "h.z": 0}),
        (.12, dict(curl, **{"h.pitch": 92, "h.y": hh(.36), "h.z": -.05, "aB.swing": 120, "aB.elbow": 50, "lB.swing": 88, "lB.knee": 92})),
        (.24, {"h.pitch": 190, "h.y": hh(.34 + br * .5), "h.z": 0, "lB.swing": 116, "lB.knee": 120, "aB.swing": 84, "aB.elbow": 84}),
        (.38, dict(curl, **{"h.pitch": 292, "h.y": hh(br + .07), "h.z": .05})),
        (.48, {"h.pitch": 356, "h.y": hh(.24 * L / .63 + .02), "h.z": 0, "spine.pitch": 26, "chest.pitch": 16, "neck.pitch": 0, "head.pitch": -6, "lB.swing": 112, "lB.knee": 128, "lB.ankle": 20,
               "aB.swing": 40, "aB.elbow": 50}),
        (.6, {"h.pitch": 374, "h.y": -.14, "spine.pitch": 6, "chest.pitch": 4, "lL.swing": 58, "lL.knee": 68, "lL.ankle": 8, "lR.swing": 2, "lR.knee": 44, "lR.ankle": -20, "aL.swing": -20, "aR.swing": 26,
              "aB.elbow": 60, "aB.abd": 14, "head.pitch": -4})],
        dict(air, **{"head.stab": 0, "wind.z": -5}), lag=.3))
    sl = {"h.pitch": -30, "h.y": hh(.17 + br * .35), "h.z": -.10, "h.yaw": -16, "h.roll": -7, "spine.pitch": 14, "chest.pitch": 14, "chest.yaw": 10, "lL.swing": 58, "lL.knee": 10, "lL.ankle": 6,
          "lL.abd": 6, "lR.swing": 92, "lR.knee": 112, "lR.abd": 16, "lR.ankle": -20, "aR.swing": -44, "aR.abd": 34, "aR.elbow": 14, "aL.swing": 38, "aL.abd": 46, "aL.elbow": 52,
          "aB.hflex": -10}
    if d.get("coat_open"):       # an open coat is swept back and spreads on the snow behind instead of standing on the raised knee
        sl.update({"coat.set": 1, "coat.side": 34, "coat.fwd": -34, "coat.side2": 6, "coat.fwd2": -16, "coat.back": 66, "coat.back2": 14})
    add("slide", keyed(.6, [
        (0, sl), (.15, {"h.y": hh(.185 + br * .35), "h.roll": -5, "aL.abd": 52, "spine.pitch": 16, "lL.swing": 60}),
        (.3, {"h.y": hh(.165 + br * .35), "h.roll": -8, "aL.abd": 44, "spine.pitch": 13, "lL.swing": 57, "lL.knee": 14}),
        (.45, {"h.y": hh(.18 + br * .35), "h.roll": -6, "aL.abd": 50, "aR.swing": -40, "lL.swing": 59}), (.6, sl)],
        dict(air, **{"wind.z": -7.5, "wind.y": 1, "gaze.pitch": 4, "head.stab": .8}), True))

    # ---- weapon
    am = {"gun.w": 1, "gun.x": -.30, "gun.y": .26, "gun.z": .80, "gun.pitch": 0, "gun.yaw": 0, "gun.roll": 0, "gun.fz": min(.30, .72 * rig.arm), "gun.fy": .0, "h.yaw": -22, "spine.yaw": -7, "chest.yaw": -9,
          "h.y": -.075, "h.pitch": 3, "spine.pitch": 3, "chest.pitch": 5, "fL.x": .07, "fL.z": .24, "fL.yaw": 8, "fR.x": .10, "fR.z": -.20, "fR.yaw": 38, "fR.pitch": 0,
          "head.stab": 1, "gaze.yaw": -3, "gaze.pitch": 3, "gaze.roll": 6, "aR.pout": .9, "aR.pdown": .75, "aL.pout": .35, "aL.pdown": 1.0, "aR.shup": 5, "aL.shfwd": 14, "aR.shfwd": -2,
          "h.x": .0, "h.z": .03, "neck.pitch": 4}
    am.update(st.get("aim", {}))
    ab = dict(B, **am)
    add("aim_idle", keyed(2.4, [
        (0, {"h.y": -.075, "chest.pitch": 5, "gun.y": am["gun.y"], "gun.pitch": 0, "aB.shup": 5, "h.x": 0}),
        (.8, {"h.y": -.069, "chest.pitch": 3.4, "gun.y": am["gun.y"] + .022, "gun.pitch": .7, "gun.x": am["gun.x"] + .008, "aB.shup": 7, "h.x": .006}),
        (1.6, {"h.y": -.080, "chest.pitch": 5.6, "gun.y": am["gun.y"] - .012, "gun.pitch": -.4, "gun.x": am["gun.x"] - .006, "aB.shup": 4, "h.x": -.004}),
        (2.4, {})], ab, True, 1.2))
    gz = am["gun.z"]
    add("fire", keyed(.2, [
        (0, {"gun.z": gz, "gun.pitch": 0, "chest.pitch": 5, "gaze.pitch": 3, "aR.shfwd": -2, "gun.y": am["gun.y"], "h.z": .03, "gun.roll": 0, "chest.yaw": -9}),
        (.034, {"gun.z": gz - .24, "gun.pitch": 9, "gun.y": am["gun.y"] + .06, "chest.pitch": -3, "gaze.pitch": -1, "aR.shfwd": -13, "h.z": -.005, "gun.roll": -3, "chest.yaw": -15}),
        (.10, {"gun.z": gz - .10, "gun.pitch": 3.5, "gun.y": am["gun.y"] + .03, "chest.pitch": 2, "gaze.pitch": 2, "aR.shfwd": -7}),
        (.2, {"gun.z": gz, "gun.pitch": 0, "gun.y": am["gun.y"], "chest.pitch": 5, "gaze.pitch": 3, "aR.shfwd": -2, "h.z": .03, "gun.roll": 0, "chest.yaw": -9})], ab, lag=.25))
    fz = am["gun.fz"]
    add("reload", keyed(1.1, [
        (0, {"gun.pitch": 0, "gun.roll": 0, "gun.z": gz, "gun.y": am["gun.y"], "gun.x": am["gun.x"], "gun.yaw": 0, "gun.fx": 0, "gun.fy": 0, "gun.fz": fz, "gaze.pitch": 3, "gaze.yaw": -3, "chest.pitch": 5}),
        (.16, {"gun.pitch": 24, "gun.roll": 26, "gun.z": gz - .16, "gun.y": am["gun.y"] - .20, "gun.x": am["gun.x"] + .12, "gun.yaw": 14, "gaze.pitch": 22, "gaze.yaw": 2, "chest.pitch": 8}),
        (.38, {"gun.fx": .13, "gun.fy": -.24, "gun.fz": .02, "gun.pitch": 28, "gun.roll": 30, "gaze.pitch": 26}),
        (.56, {"gun.fx": .04, "gun.fy": -.12, "gun.fz": .10}),
        (.68, {"gun.fx": .0, "gun.fy": -.035, "gun.fz": .12, "gun.pitch": 30, "gun.y": am["gun.y"] - .22}),
        (.74, {"gun.fy": -.02, "gun.pitch": 36, "gun.y": am["gun.y"] - .14, "gun.roll": 16, "chest.pitch": 4}),
        (.92, {"gun.fx": 0, "gun.fy": 0, "gun.fz": fz, "gun.pitch": 10, "gun.roll": 4, "gun.yaw": 4, "gun.y": am["gun.y"] - .05, "gaze.pitch": 8, "gun.z": gz - .04}),
        (1.1, {"gun.pitch": 0, "gun.roll": 0, "gun.yaw": 0, "gun.z": gz, "gun.y": am["gun.y"], "gun.x": am["gun.x"], "gaze.pitch": 3, "gaze.yaw": -3, "chest.pitch": 5})], ab, lag=.4))

    # ---- hands and people. Whoever carries a weapon has it in the right hand: they reach out with the left one, open until it is there, and close it on what they came for
    reach = [
        (0, {"h.y": -.012, "h.pitch": 0, "aR.ik": 0, "hR.x": .1, "hR.y": -.75, "hR.z": .3, "fL.z": 0}),
        (.14, {"h.y": -.03, "h.pitch": -2, "chest.yaw": -10, "aR.swing": -14, "aR.elbow": 50}),
        (.34, {"h.y": -.13, "h.pitch": 16, "spine.pitch": 10, "chest.pitch": 6, "chest.yaw": 16, "aR.ik": 1, "hR.x": -.12, "hR.y": -.42, "hR.z": .84, "hR.pitch": 78, "hR.roll": 10, "aL.swing": -20, "aL.abd": 20,
               "head.pitch": 6, "h.z": .10, "fL.z": .16, "fR.z": -.06, "fR.pitch": -14}),
        (.46, {"hR.x": -.02, "hR.y": -.38, "hR.z": .86, "hR.roll": 48, "chest.yaw": 14}),
        (.56, {"hR.x": -.02, "hR.y": -.42, "hR.z": .80, "hR.roll": 48, "aR.ik": 1}),
        (.8, {"h.y": -.012, "h.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "chest.yaw": 0, "aR.ik": 0, "aR.swing": -2, "aR.elbow": 20, "aL.swing": -2, "aL.abd": 9, "head.pitch": -1, "h.z": 0, "fL.z": 0, "fR.z": 0,
              "fR.pitch": 0, "hR.y": -.75, "hR.z": .3})]
    if st.get("glider"):
        shut = {.0: .5, .14: .25, .34: .04, .46: .8, .56: .85, .8: .5}
        reach = [(t_, dict(mirror(ex(k)), **{"fing_l.curl": shut[t_]})) for t_, k in reach]
    add("interact", keyed(.8, reach, B))
    tb = dict(B, **a)
    add("talk", keyed(3.6, [
        (0, {"aR.swing": 18, "aR.elbow": 72, "aR.abd": 14, "aR.pron": 10, "aR.hflex": 6, "aL.swing": 0, "aL.elbow": 26, "head.pitch": -2, "head.yaw": 0, "chest.yaw": 4, "h.x": -.08}),
        (.45, {"aR.swing": 34, "aR.elbow": 84, "aR.abd": 24, "aR.pron": 62, "aR.hflex": -16, "head.pitch": 4, "head.roll": 4, "chest.pitch": 2}),
        (.85, {"aR.swing": 26, "aR.elbow": 70, "aR.abd": 26, "aR.pron": 70, "aR.hflex": -4, "head.pitch": -4, "chest.pitch": -2, "chest.yaw": -4}),
        (1.35, {"aR.swing": 38, "aR.elbow": 88, "aR.abd": 30, "aR.pron": 74, "aR.hflex": -20, "aL.swing": 14, "aL.elbow": 54, "aL.pron": 20, "head.pitch": 3, "head.yaw": -8, "head.roll": -3, "h.x": -.05}),
        (1.9, {"aL.swing": 26, "aL.elbow": 76, "aL.pron": 62, "aL.abd": 24, "aR.elbow": 74, "aR.swing": 26, "head.pitch": -3, "chest.yaw": 6, "chest.pitch": 1}),
        (2.5, {"aL.swing": 22, "aL.elbow": 66, "aL.pron": 60, "aL.abd": 26, "aR.elbow": 66, "aR.pron": 40, "head.pitch": 5, "head.yaw": 5, "head.roll": 3, "h.x": -.09, "chest.pitch": -2}),
        (3.1, {"aL.swing": 4, "aL.elbow": 32, "aL.pron": 10, "aL.abd": 14, "aR.swing": 16, "aR.elbow": 64, "aR.hflex": 6, "head.pitch": -1}),
        (3.6, {})], tb, True, 1.8))
    ox = br / rig.arm
    fold = {"aL.ik": 1, "aR.ik": 1, "hL.x": -.40, "hL.y": -.46, "hL.z": .44 + ox * .5, "hR.x": -.38, "hR.y": -.58, "hR.z": .36 + ox * .5, "hL.pitch": 60, "hL.yaw": 80, "hR.pitch": 60, "hR.yaw": 80, "aB.pout": .9, "aB.pdown": .8, "aB.pback": 0,
            "aB.shfwd": 10}
    add("talk_b", keyed(3.6, [
        (0, dict(fold, **{"head.pitch": 2, "head.yaw": 6, "chest.pitch": 0, "h.x": -.08})),
        (.5, {"head.pitch": -5, "head.roll": -5, "chest.pitch": -3, "aB.shup": 4}),
        (1.0, {"head.pitch": 5, "head.roll": 2, "head.yaw": 0, "chest.pitch": 2, "aB.shup": 0, "aR.ik": 1, "hR.x": -.38, "hR.y": -.58, "hR.z": .36 + ox * .5, "hR.pitch": 60, "hR.yaw": 80}),
        (1.45, {"hR.x": .10, "hR.y": -.28, "hR.z": .72, "hR.pitch": 96, "hR.yaw": 0, "head.pitch": -3, "head.yaw": -6, "chest.yaw": 10, "h.x": -.05}),
        (1.75, {"hR.x": .14, "hR.y": -.42, "hR.z": .76, "hR.pitch": 78, "hR.yaw": -6, "head.pitch": 5}),
        (2.05, {"hR.x": .12, "hR.y": -.26, "hR.z": .74, "hR.pitch": 100, "head.pitch": -2, "head.roll": 4}),
        (2.7, {"hR.x": -.38, "hR.y": -.58, "hR.z": .36 + ox * .5, "hR.pitch": 60, "hR.yaw": 80, "head.pitch": 3, "head.yaw": 4, "chest.yaw": 4, "h.x": -.09, "head.roll": 0}),
        (3.6, {})], tb, True, 1.5))
    # seated: the pelvis is settled into the seat and tipped back, the back rounds over it, forearms rest on the thighs
    seat = .42
    pr = st.get("sit_r", .072 + .4 * st.get("leg_r", 0))           # half a thigh
    sy = hh(seat + pr + .05 * L)
    hz = -.30 * L
    kx, kz = d["hipx"] + .10, hz + d["thigh"] * .97
    ky_ = min(seat + pr, d["ankle"] + d["shin"] * .985)
    hand_ = lambda sd, dx, dz: {"h%s.x" % sd: kx - .025 + dx, "h%s.y" % sd: ky_ + pr + .045, "h%s.z" % sd: kz - .17 + dz}
    sit = {"h.y": sy, "h.pitch": -15, "h.z": hz / L, "spine.pitch": 17, "chest.pitch": 13, "neck.pitch": 2, "fL.z": (kz + .02) / L, "fR.z": (kz - .05) / L, "fL.x": .15, "fR.x": .11, "fL.yaw": 16, "fR.yaw": 10, "lB.out": 10,
           "aB.ik": 1, "aB.world": 1, "hB.pitch": 78, "hB.turn": 78, "hB.yaw": -14, "aB.pout": .9, "aB.pdown": .7, "aB.pback": .5, "aB.shup": 0, "head.pitch": -4, "head.yaw": 4, "coat.lift": 0}
    sit.update(hand_("L", 0, .02)), sit.update(hand_("R", .0, -.04))
    if d.get("coat_open"):       # the coat falls open over the knees and hangs down beside the seat
        sit.update(dict({"coat.set": 1, "coat.side": 30, "coat.fwd": 12, "coat.side2": -16, "coat.fwd2": -6, "coat.back": 34, "coat.back2": -14}, **d.get("sit_coat", {})))
    add("sit", keyed(4.0, [
        (0, sit), (1.0, {"chest.pitch": 10.6, "spine.pitch": 16, "aB.shup": 3.5, "head.yaw": -4, "head.pitch": -2}),
        (2.0, {"chest.pitch": 14, "spine.pitch": 17.5, "aB.shup": 0, "head.yaw": -10, "head.pitch": -6, "head.roll": 3}),
        (3.0, {"chest.pitch": 11.2, "spine.pitch": 16.4, "aB.shup": 3, "head.yaw": 2, "head.pitch": -1, "head.roll": 0}), (4.0, sit)], B, True, 2, ), False)
    add("hit", keyed(.3, [
        (0, {"h.y": -.02}),
        (.05, {"h.y": -.07, "h.z": -.09, "h.pitch": -8, "spine.pitch": -9, "chest.pitch": -14, "chest.yaw": -18, "chest.roll": 6, "head.pitch": 16, "neck.pitch": 8, "aB.abd": 34, "aL.swing": 24, "aR.swing": 34, "aB.elbow": 54,
               "aB.shup": 12, "fR.z": -.14, "fR.pitch": -14}),
        (.13, {"h.y": -.10, "h.z": -.08, "h.pitch": 5, "spine.pitch": 8, "chest.pitch": 7, "chest.yaw": -10, "head.pitch": -5}),
        (.3, {"h.y": -.015, "h.z": 0, "h.pitch": 0, "spine.pitch": 0, "chest.pitch": 0, "chest.yaw": 0, "chest.roll": 0, "head.pitch": -1, "neck.pitch": 0, "aB.abd": 9, "aB.swing": -2, "aB.elbow": 20, "aB.shup": 0, "fR.z": 0,
              "fR.pitch": 0})], B, lag=.5))
    # kneeling: knee radius above the snow, shin flat behind
    kr = .055 * L / .63 + .02 + .5 * st.get("leg_r", 0)
    ky = lambda a_: hh(kr + d["thigh"] * np.cos(np.radians(a_)) + .05 * L)
    kn = lambda sd, a_: {"l%s.ik" % sd: 0, "l%s.swing" % sd: a_, "l%s.knee" % sd: 90 + a_ - 4, "l%s.ankle" % sd: -62}
    dn = dict(kn("L", 26), **kn("R", 26))
    hp_ = 24
    dn = {k: (v + hp_ if k.endswith("swing") else v) for k, v in dn.items()}      # thigh angle is relative to the pitched hips
    dn.update({"lB.abd": 9, "h.pitch": hp_, "h.y": ky(26), "h.z": -.05, "spine.pitch": 24, "chest.pitch": 20, "h.roll": 3, "chest.roll": 4, "chest.yaw": 8, "head.pitch": 10, "neck.pitch": 8,
               "aL.swing": 74, "aL.abd": 10, "aL.elbow": 8, "aL.hflex": -30, "aL.hdev": 60, "aR.ik": 1, "hR.x": -.42, "hR.y": -.72, "hR.z": .30 + ox * .3, "hR.pitch": 40, "hR.yaw": 70, "aR.pout": .8})
    add("downed", keyed(2.4, [
        (0, dn), (.7, {"spine.pitch": 20, "chest.pitch": 14, "aB.shup": 8, "head.pitch": 4, "h.roll": 5, "aL.elbow": 4}),
        (1.3, {"spine.pitch": 26, "chest.pitch": 22, "aB.shup": 0, "head.pitch": 16, "h.roll": 2, "aL.elbow": 13, "head.roll": 4}),
        (1.8, {"spine.pitch": 23, "chest.pitch": 17, "aB.shup": 5, "head.pitch": 2, "head.yaw": 10, "head.roll": 0}), (2.4, dn)], B, True, 1.2))
    rv = dict(kn("R", 8 + 26))
    rv.update({"lR.swing": 8 + 26, "lR.knee": 94, "h.pitch": 26, "h.y": ky(8), "h.z": -.12, "fL.z": .40, "fL.x": .12, "fL.yaw": 12, "spine.pitch": 22, "chest.pitch": 18, "head.pitch": 6, "aB.ik": 1, "hL.x": -.34, "hR.x": -.34, "hB.y": -.80, "hB.z": .50,
               "hB.pitch": 40, "hB.yaw": 30, "aB.pout": .9, "aB.pdown": .3})
    add("revive", keyed(1.2, [
        (0, rv), (.3, {"spine.pitch": 28, "chest.pitch": 23, "hB.y": -.90, "h.y": ky(8) - .015, "head.pitch": 2, "aB.shup": -4}),
        (.6, {"spine.pitch": 20, "chest.pitch": 15, "hB.y": -.76, "h.y": ky(8), "head.pitch": 8, "aB.shup": 6}),
        (.9, {"spine.pitch": 28, "chest.pitch": 24, "hB.y": -.90, "h.y": ky(8) - .015, "head.pitch": -4, "aB.shup": -4}), (1.2, rv)], B, True, .6))
    if st.get("glider"):
        feats.tend(rig, st, dict(rv, **{"h.y": ky(8)}), B, add, keyed)
    add("victory", keyed(1.6, [
        (0, {"h.y": -.012, "lB.ik": 1}),
        (.22, {"h.y": -.24, "h.pitch": 18, "spine.pitch": 12, "chest.pitch": 8, "aB.swing": -34, "aB.elbow": 40, "aB.abd": 16, "head.pitch": 8, "fB.y": 0, "fB.pitch": 0}),
        (.36, {"fB.y": 0, "fB.pitch": -30}),
        (.50, {"h.y": .30, "h.pitch": -2, "spine.pitch": -8, "chest.pitch": -12, "aR.swing": 172, "aR.elbow": 10, "aR.abd": 14, "aL.swing": 40, "aL.elbow": 88, "aL.abd": 26, "head.pitch": -12, "fL.y": .34, "fR.y": .22, "fL.pitch": -46, "fR.pitch": -50, "aR.shup": 18}),
        (.64, {"fB.y": 0, "fB.pitch": -18}),
        (.74, {"h.y": -.17, "h.pitch": 9, "spine.pitch": 4, "chest.pitch": -2, "aR.swing": 150, "aR.elbow": 46, "head.pitch": -2, "fB.pitch": 0}),
        (1.02, {"h.y": -.02, "h.pitch": -2, "chest.pitch": -10, "spine.pitch": -5, "aR.swing": 170, "aR.elbow": 14, "head.pitch": -10, "aL.elbow": 74, "chest.yaw": 8}),
        (1.6, {"h.y": -.03, "h.pitch": -1, "chest.pitch": -8, "spine.pitch": -4, "aR.swing": 164, "aR.elbow": 22, "head.pitch": -7, "aL.elbow": 78, "chest.yaw": 8, "h.x": -.05, "h.roll": -3})], B))
    dd = {"lB.ik": 0, "h.pitch": 88, "h.y": hh(br * .85 + .02), "h.roll": 6, "h.yaw": 0, "spine.pitch": -3, "chest.pitch": -3, "chest.roll": -5, "lL.swing": 2, "lL.knee": 6, "lL.abd": 12, "lR.swing": 20, "lR.knee": 48, "lR.abd": 34, "lR.twist": -30,
          "lB.ankle": -66, "aL.swing": 0, "aL.abd": 128, "aL.elbow": 46, "aL.twist": 70, "aR.swing": -4, "aR.abd": 30, "aR.elbow": 16, "aR.twist": -60, "neck.pitch": -10, "head.yaw": 62, "neck.yaw": 18, "head.pitch": -6, "aB.shup": 8,
          "wind.x": .5, "wind.y": 0, "wind.z": -.6}
    if d.get("coat_open"):       # face down: the tail lies on the legs, the skirts flat on the snow to either side
        dd.update({"coat.set": 1, "coat.side": 10, "coat.fwd": 13, "coat.side2": 4, "coat.fwd2": 4, "coat.back": d.get("dead_back", -9), "coat.back2": d.get("dead_back2", -5)}, **d.get("dead_coat", {}))
    add("dead", keyed(2.0, [(0, dd), (2.0, dd)], B, True))

    if st.get("glider"):
        extras(rig, st, B, air, rise, add)
        works.guns(rig, st, C["aim_idle"][0], add, keyed)
        combat.upper(rig, st, B, add, keyed)
        feats.moves(rig, st, B, air, add, keyed)

    # ---- hostiles use these three; everyone has them
    WU = {"h.yaw": -34, "spine.yaw": -14, "chest.yaw": -22, "h.z": -.12, "h.y": -.10, "h.pitch": -6, "spine.pitch": -6, "chest.pitch": -10, "aR.swing": 150, "aR.abd": 26, "aR.elbow": 74, "aR.shup": 16, "aL.swing": 62, "aL.abd": 12, "aL.elbow": 34,
          "fL.z": .22, "fL.x": .06, "fR.z": -.24, "fR.x": .10, "fR.yaw": 46, "fL.pitch": 14, "head.stab": .9, "gaze.pitch": 6}
    add("windup", keyed(.8, [
        (0, {"h.y": -.012, "fL.pitch": 0}),
        (.16, {"h.y": -.09, "h.pitch": 8, "chest.pitch": 6, "chest.yaw": 8, "aR.swing": 20, "aR.elbow": 40, "fR.y": .06}),
        (.30, {"fR.z": -.24, "fR.y": 0, "fR.x": .10}),
        (.52, dict(WU)),
        (.8, {"h.z": -.15, "h.y": -.125, "chest.yaw": -26, "chest.pitch": -12, "aR.swing": 156, "aR.elbow": 82, "fL.pitch": 18, "aL.swing": 68})], B))
    armed = bool(st.get("glider"))                # their fists are closed: this one opens and lets fly
    we = dict(WU, **{"h.z": -.15, "h.y": -.125, "chest.yaw": -26, "chest.pitch": -12, "aR.swing": 156, "aR.elbow": 82, "fL.pitch": 18, "aL.swing": 68})
    add("strike", keyed(.35, [
        (0, we),
        (.07, {"h.yaw": -4, "h.z": .02, "chest.yaw": -16, "fL.y": .08, "fL.z": .36, "aR.swing": 158, "aR.elbow": 60}),
        (.13, {"h.yaw": 20, "h.z": .16, "h.y": -.24, "h.pitch": 20, "spine.yaw": 10, "spine.pitch": 14, "chest.yaw": 18, "chest.pitch": 14, "aR.swing": 74, "aR.abd": 0, "aR.elbow": 14, "aR.shup": -4, "aR.hdev": -30, "aL.swing": -34, "aL.abd": 34, "aL.elbow": 40,
               "fL.y": 0, "fL.z": .44, "fL.pitch": 0, "fR.pitch": -30}),
        (.20, {"h.y": -.29, "h.pitch": 28, "spine.pitch": 18, "chest.pitch": 18, "chest.yaw": 24, "aR.swing": 34, "aR.elbow": 10, "fR.pitch": -40, "h.z": .19, "aR.hdev": -40}),
        (.35, {"h.y": -.25, "h.pitch": 24, "spine.pitch": 14, "chest.pitch": 14, "chest.yaw": 20, "aR.swing": 30, "aR.elbow": 18, "h.z": .16})], B, lag=.4))
    add("throw", keyed(.9, [
        (0, {"h.y": -.012}),
        (.24, {"h.yaw": -40, "spine.yaw": -12, "chest.yaw": -20, "h.z": -.14, "h.y": -.12, "h.pitch": -4, "chest.pitch": -8, "aR.swing": -20, "aR.abd": 62, "aR.elbow": 70, "aL.swing": 64, "aL.abd": 10, "aL.elbow": 16, "fR.z": -.20, "fR.yaw": 50, "fL.z": .10, "fL.pitch": 0,
               "head.stab": .9, "fing_r.curl": .7 if armed else 0}),
        (.44, {"h.yaw": -46, "chest.yaw": -28, "h.z": -.18, "h.y": -.13, "chest.pitch": -13, "aR.swing": 20, "aR.abd": 98, "aR.elbow": 96, "aR.shup": 12, "aL.swing": 76, "fL.y": .10, "fL.z": .26}),
        (.52, {"h.yaw": -14, "h.z": .02, "chest.yaw": -20, "fL.y": 0, "fL.z": .42, "aR.swing": 70, "aR.abd": 78, "aR.elbow": 104}),
        (.60, {"h.yaw": 18, "h.z": .14, "h.y": -.16, "h.pitch": 10, "spine.yaw": 10, "chest.yaw": 16, "spine.pitch": 8, "chest.pitch": 8, "aR.swing": 128, "aR.abd": 16, "aR.elbow": 22, "aR.hflex": 0, "aL.swing": 6, "aL.abd": 24, "aL.elbow": 60, "fR.pitch": -34, "fing_r.curl": .6 if armed else 0}),
        (.70, {"fing_r.curl": .05 if armed else 0, "h.yaw": 28, "h.z": .19, "h.y": -.20, "h.pitch": 22, "chest.yaw": 26, "chest.pitch": 16, "aR.swing": 34, "aR.abd": -14, "aR.elbow": 20, "aR.hflex": 40, "aL.swing": -30, "fR.pitch": -46}),
        (.9, {"h.yaw": 8, "h.z": .10, "h.y": -.10, "h.pitch": 8, "spine.yaw": 2, "chest.yaw": 6, "spine.pitch": 3, "chest.pitch": 4, "aR.swing": 8, "aR.abd": 8, "aR.elbow": 28, "aR.hflex": 14, "aR.shup": 0, "aL.swing": -8, "aL.abd": 12, "aL.elbow": 30, "fR.pitch": -28})],
        B, lag=.5))
    # a long rifle is carried across the body in both hands; it follows the chest, late and softened
    pa = st.get("port")
    if pa:
        for name in ("idle", "idle_look", "walk", "run", "sprint", "walk_back", "strafe_l", "strafe_r", "turn_l", "turn_r"):
            P, t, lp, dr = C[name]
            tw = P.g("hips.yaw") + P.g("spine.yaw") + P.g("chest.yaw")
            ln = P.g("hips.pitch") + P.g("spine.pitch") + P.g("chest.pitch")
            if lp:
                tw = .5 * tw + .5 * np.roll(tw[:-1], 1)[np.arange(P.F) % (P.F - 1)]
            z = np.zeros(P.F)
            pa = dict(st["port"], **(st["port"].get("fast", {}) if name in ("run", "sprint") else {}))
            P["gun.w"] = z + 1
            a_ = np.radians(.8 * tw)
            gx, gz_ = pa["x"], pa["z"]
            P["gun.x"], P["gun.z"] = gx * np.cos(a_) + gz_ * np.sin(a_), -gx * np.sin(a_) + gz_ * np.cos(a_) + .004 * (ln - ln.mean())
            P["gun.y"] = pa["y"] + 1.2 * (P.g("hips.y") - P.g("hips.y").mean())
            P["gun.yaw"] = pa["yaw"] + .8 * tw
            P["gun.pitch"] = pa["pitch"] - .5 * (ln - ln.mean()) + 90 * (P.g("hips.y") - P.g("hips.y").mean())
            P["gun.roll"] = z + pa.get("roll", 0)
            P["gun.fz"] = z + pa.get("fz", .30)
            for k, v in (("arm_r.pout", 1.1), ("arm_r.pdown", .8), ("arm_r.pback", .7), ("arm_l.pout", .7), ("arm_l.pdown", 1.0)):
                P[k] = z + v
            for k in "lr":
                P["arm_%s.shfwd" % k] = .3 * P.g("arm_%s.shfwd" % k)
    # the fist that takes the landing holds a gun: it turns level and outwards instead of going into the snow
    if st.get("port") or st.get("hold"):
        P, t = C["land_hard"][:2]
        P["muzzle.w"] = xf.sm(.0, .06, t) * (1 - xf.sm(.60 * t[-1], .95 * t[-1], t))
        P["muzzle.pitch"], P["muzzle.yaw"] = np.full(P.F, 6.0), np.full(P.F, -52.0)
    if st.get("staff"):
        elder.clips(rig, st, C, B, add, keyed)
    # style overrides, e.g. the warden always carries the lance upright
    ov = st.get("override")
    if ov:
        for name in list(C):
            P, t, lp, dr = C[name]
            for sel, dct in ov:
                if name in sel:
                    for k, v in ex(dct).items():
                        P[k] = np.full(P.F, float(v)) if not callable(v) else v(P, t)
    return C


def astride(rig, st, hpitch, half=.35, fwd=0.0):
    """Leg angles that put the thighs over a back `half` wide to each side and let the shins hang down its flanks."""
    d = rig.d
    th, k = d["thigh"], .5 * st.get("leg_r", 0)
    tx = min(half + .012 + k - d["hipx"], .80 * th) / th
    ty = -(.27 - fwd * .10)
    t = np.array([tx, ty, np.sqrt(max(1 - tx * tx - ty * ty, .05))])
    u = xf.unit(np.array([.10, -1.0, -.30 - fwd * .35]))
    Ri = xf.rx(-hpitch)                       # both directions are wanted upright, the hips are pitched
    t, u = Ri @ t, Ri @ u
    abd = np.degrees(np.arcsin(t[0]))
    sw = np.degrees(np.arctan2(t[2], -t[1]))
    Q = xf.rx(-sw) @ xf.rz(abd)
    v = Q.T @ u
    tw = np.degrees(np.arctan2(-v[0], -v[2]))
    kn = np.degrees(np.arctan2(np.hypot(v[0], v[2]), -v[1]))
    F_ = (xf.rx(hpitch) @ Q @ xf.ry(tw) @ xf.rx(kn))
    best = min(range(-60, 61), key=lambda a: abs((F_ @ xf.rx(-a))[1, 2] - np.sin(np.radians(12 - 10 * fwd))))
    return {"lB.ik": 0, "lB.abd": abd, "lB.swing": sw, "lB.twist": tw, "lB.knee": kn, "lB.ankle": best}


def extras(rig, st, B, air, rise, add):
    """What only the four playable people can do: hang from the glider, ride, and work the winter magic."""
    L, d = rig.L, rig.d
    port = bool(st.get("port"))
    hh = lambda m: (m - rig.J["hips"][1]) / L
    # ---- the glider. It is fixed to the chest, so chest pitch is the pitch of the sail: 20 degrees is level flight.
    hg = {"bar.w": 1, "h.pitch": 31, "spine.pitch": -5, "chest.pitch": -6, "h.y": .06, "aB.shup": 20 + st.get("shrug", 0), "aB.shfwd": 33 * rig.reach, "aB.pout": 1.0, "aB.pdown": .35, "aB.pback": .25, "neck.pitch": -4,
          "lL.swing": -10, "lL.knee": 20, "lR.swing": 2, "lR.knee": 42, "lB.ankle": -46, "lB.abd": 4, "h.roll": 0, "h.yaw": 0, "spine.roll": 0, "chest.roll": 0}
    hb = dict(air, **{"bar.w": 1, "head.stab": .85, "gaze.pitch": 6, "wind.z": -7.5, "wind.y": 1.6, "wind.x": .3})
    add("hang", keyed(3.0, [
        (0, hg),
        (.75, {"h.roll": 5, "spine.roll": -3, "chest.roll": -1, "h.pitch": 33, "chest.pitch": -8, "lL.swing": -5, "lL.knee": 28, "lR.swing": -4, "lR.knee": 32, "h.yaw": 3, "gaze.roll": 2}),
        (1.5, {"h.roll": 0, "spine.roll": 0, "chest.roll": 1, "h.pitch": 30, "chest.pitch": -5, "lL.swing": 1, "lL.knee": 38, "lR.swing": -9, "lR.knee": 20, "h.yaw": 0, "gaze.roll": 0}),
        (2.25, {"h.roll": -5, "spine.roll": 3, "chest.roll": 0, "h.pitch": 33, "chest.pitch": -7, "lL.swing": -6, "lR.swing": -3, "h.yaw": -3, "gaze.roll": -2}),
        (3.0, hg)], hb, True, 1.6))
    # the same grip at speed: laid out flatter, one knee drawn up now and then to steer
    gl = dict(hg, **{"h.pitch": 47, "spine.pitch": -9, "chest.pitch": -12, "lL.swing": -8, "lL.knee": 10, "lR.swing": -2, "lR.knee": 24, "lB.ankle": -52})
    gb = dict(hb, **{"gaze.pitch": 10, "wind.z": -9.5, "wind.y": 2.0})
    add("glide", keyed(2.4, [
        (0, gl),
        (.6, {"h.roll": 5, "spine.roll": -3, "h.pitch": 45, "lL.knee": 18, "lR.knee": 14, "chest.yaw": 2, "gaze.roll": 2}),
        (1.2, {"h.roll": 0, "spine.roll": 0, "h.pitch": 48, "lL.swing": -2, "lR.swing": -8, "lL.knee": 26, "lR.knee": 9, "chest.yaw": 0, "gaze.roll": 0}),
        (1.8, {"h.roll": -5, "spine.roll": 3, "h.pitch": 46, "chest.yaw": -2, "gaze.roll": -2}),
        (2.4, gl)], gb, True, 1.4))
    add("flap", keyed(.5, [          # hauls the nose up, then kicks through
        (0, gl),
        (.13, {"h.pitch": 22, "spine.pitch": 2, "chest.pitch": -14, "h.y": .02, "aB.shup": 30 + st.get("shrug", 0), "lL.swing": 34, "lL.knee": 62, "lR.swing": 26, "lR.knee": 66, "lB.ankle": -20}),
        (.29, {"h.pitch": 50, "spine.pitch": -12, "chest.pitch": -14, "h.y": .13, "aB.shup": 12 + st.get("shrug", 0), "lL.swing": -20, "lL.knee": 6, "lR.swing": -16, "lR.knee": 10, "lB.ankle": -56}),
        (.5, gl)], gb))

    feats.flight(rig, st, hg, hb, add, keyed)

    # ---- riding. The hips bone never leaves (0, RIDE_H, 0); the mount's seat bone brings the bounce, the body gives with it.
    def rider(hp, fwd, **k):
        r = dict({"h.x": 0, "h.y": hh(RIDE_H), "h.z": 0, "h.yaw": 0, "h.roll": 0, "h.pitch": hp, "coat.set": 1, "coat.lap": 1}, **astride(rig, st, hp, fwd=fwd))
        r.update({a.replace("__", "."): b for a, b in k.items()})
        return r
    rb = dict(B, **{"fB.x": 0, "bar.w": 0, "head.stab": .85, "gaze.pitch": 4, "wind.x": .6, "wind.y": .3, "wind.z": -3.2, "aB.pout": .7, "aB.pdown": 1.0, "aB.pback": .5})
    chest_y = RIDE_H + rig.J["chest"][1] - rig.J["hips"][1]
    reins = lambda y, z, x=.075: {"aB.ik": 1, "aB.world": 1, "hB.x": x, "hB.y": y, "hB.z": z, "hB.pitch": 66, "hB.turn": 38, "hB.yaw": 14}
    ra = min(.40, .74 * rig.arm)
    rd = rider(-3, 0, spine__pitch=5, chest__pitch=4, neck__pitch=1, coat__back=38, coat__back2=20, **{"aB.shup": 0})
    rd.update(reins(chest_y - .10, ra))
    add("ride", keyed(1.2, [
        (0, rd),
        (.3, {"h.roll": 2.5, "spine.roll": -2, "chest.roll": -1.5, "h.pitch": -1, "spine.pitch": 7, "chest.pitch": 6, "hB.y": chest_y - .115, "hB.z": ra + .015, "aB.shup": 1, "h.yaw": 2, "head.pitch": 1}),
        (.6, {"h.roll": 0, "spine.roll": 0, "chest.roll": 0, "h.pitch": -4, "spine.pitch": 3.5, "chest.pitch": 2.5, "hB.y": chest_y - .09, "hB.z": ra - .012, "aB.shup": 3, "h.yaw": 0, "head.pitch": -1}),
        (.9, {"h.roll": -2.5, "spine.roll": 2, "chest.roll": 1.5, "h.pitch": -1, "spine.pitch": 7, "chest.pitch": 6, "hB.y": chest_y - .115, "hB.z": ra + .015, "aB.shup": 1, "h.yaw": -2, "head.pitch": 1}),
        (1.2, rd)], rb, True, .8), False)
    fa = min(.56, .60 + .5 * (rig.arm - .47))
    rf = rider(22, 1, spine__pitch=12, chest__pitch=9, neck__pitch=-6, coat__back=50, coat__back2=10, **{"aB.shup": 4})
    rf.update(reins(chest_y - .16, fa, .085))
    add("ride_fast", keyed(.5, [       # one gallop bound: folds as the back rises, reaches as it stretches
        (0, rf),
        (.14, dict({"h.pitch": 17, "spine.pitch": 17, "chest.pitch": 14, "hB.z": fa - .035, "hB.y": chest_y - .13, "aB.shup": 8, "head.pitch": 2, "coat.back": 58, "coat.back2": 0})),
        (.34, dict({"h.pitch": 26, "spine.pitch": 8, "chest.pitch": 6, "hB.z": fa + .035, "hB.y": chest_y - .19, "aB.shup": 1, "head.pitch": -2, "coat.back": 44, "coat.back2": 20})),
        (.5, rf)], dict(rb, **{"wind.z": -11, "wind.y": 1.0, "gaze.pitch": 5, "head.stab": .9}), True, .5), False)
    # up from the left side: hands on the withers, the right leg over, settle
    st0 = {"h.y": -.012, "h.pitch": 0, "h.z": 0, "spine.pitch": 0, "chest.pitch": 0, "lL.swing": 3, "lL.knee": 4, "lL.abd": 4, "lL.ankle": 2, "lL.twist": 0, "lR.swing": 0, "lR.knee": 2, "lR.abd": 4, "lR.ankle": 2, "lR.twist": 0, "aB.ik": 0,
           "hB.x": .12, "hB.y": rig.J["hips"][1], "hB.z": .25, "h.roll": 0, "h.yaw": 0, "coat.set": 0}
    A_ = astride(rig, st, -3)
    add("mount", keyed(.6, [
        (0, st0),
        (.11, {"h.y": -.17, "h.pitch": 26, "spine.pitch": 10, "chest.pitch": 6, "lL.swing": 62, "lL.knee": 80, "lL.ankle": 16, "lR.swing": 54, "lR.knee": 78, "lR.ankle": 18, "aB.ik": .6, "hB.y": rig.J["chest"][1] - .02, "hB.z": .40, "aB.shup": 4}),
        (.27, {"h.y": .06, "h.pitch": 30, "h.roll": 20, "h.yaw": 14, "spine.pitch": 8, "chest.pitch": 4, "lL.swing": 14, "lL.knee": 20, "lL.ankle": -40, "lL.abd": 8, "lR.swing": -18, "lR.abd": 62, "lR.knee": 34, "lR.ankle": -40, "aB.ik": 1,
               "hB.y": rig.J["chest"][1] - .16, "hB.z": .36, "aB.shup": 12, "coat.set": .5}),
        (.42, {"h.y": hh(RIDE_H + .07), "h.pitch": 10, "h.roll": 5, "h.yaw": 4, "spine.pitch": 8, "chest.pitch": 6, "lR.abd": A_["lB.abd"] + 8, "lR.swing": A_["lB.swing"] - 26, "lR.knee": A_["lB.knee"] - 20, "lL.swing": A_["lB.swing"] - 12, "lL.abd": A_["lB.abd"] - 6,
               "lL.knee": A_["lB.knee"] - 14, "aB.shup": 6, "coat.set": .9}),
        (.51, {"h.y": hh(RIDE_H - .018), "h.pitch": 1, "spine.pitch": 9, "chest.pitch": 8, "h.roll": 0, "h.yaw": 0}),
        (.6, rd)], dict(rb, **{"lB.ik": 0, "coat.lap": 1, "coat.back": 38, "coat.back2": 20, "aB.world": 1, "wind.z": -1.5, "head.stab": .6, "cloth.calm": .8}), lag=.3), False)

    # ---- magic. The left hand speaks, open, because the right one has the weapon; the poses below are written for the right and mirrored
    push = {"aR.ik": 1, "hR.pitch": 172, "hR.yaw": -84, "hR.turn": 0, "aR.pout": 1.0, "aR.pdown": .8, "aR.pback": .2}
    base = {"h.y": -.012, "h.z": 0, "h.yaw": 0, "h.pitch": 0, "spine.yaw": 0, "chest.yaw": 0, "chest.pitch": 0, "spine.pitch": 0, "aR.ik": 0, "hR.x": .05, "hR.y": -.55, "hR.z": .35, "aL.swing": -2, "aL.abd": 9, "aL.elbow": 20, "aR.shfwd": 0, "aL.hflex": 14,
            "fL.z": 0, "fR.z": 0, "fR.pitch": 0, "head.pitch": -1}
    cb = dict(B, **{"head.stab": .8, "gaze.pitch": 2, "cloth.calm": .7})
    out = dict(push, **{"h.z": .11, "h.y": -.085, "h.yaw": 8, "h.pitch": 5, "spine.yaw": 6, "spine.pitch": 3, "chest.yaw": 17, "chest.pitch": 4, "hR.x": -.02, "hR.y": .02, "hR.z": .90, "aR.shfwd": 14, "aR.shup": 4,
                        "aL.swing": -34, "aL.abd": 30, "aL.elbow": 34, "aL.hflex": -24, "fL.z": .24, "fR.z": -.16, "fR.pitch": -16, "head.pitch": 1})
    palm = {0: .5, .12: .55, .25: -.12, .36: -.08, .6: .5}      # half shut as it is drawn back, flung open
    cast = [
        (0, base),
        (.12, dict(push, **{"h.z": -.07, "h.y": -.06, "h.yaw": -14, "spine.yaw": -6, "chest.yaw": -18, "chest.pitch": -5, "hR.x": .20, "hR.y": -.16, "hR.z": .26, "aR.shfwd": -12, "aL.swing": 40, "aL.abd": 14, "aL.elbow": 40, "fL.z": .12, "fR.z": -.12})),
        (.25, out),
        (.36, {"hR.z": .84, "hR.y": .06, "chest.yaw": 14, "h.z": .10, "aL.swing": -30, "aR.ik": 1}),
        (.6, base)]
    add("cast", keyed(.6, [(t_, dict(mirror(ex(k)), **{"fing_l.curl": palm[t_]})) for t_, k in cast], cb, lag=.25))
    hold = dict(out, **{"h.z": .07, "h.y": -.11, "h.pitch": 7, "chest.yaw": 13, "hR.z": .84, "hR.y": .05, "fL.z": .27, "fL.x": .06, "fR.z": -.24, "fR.x": .09, "fR.yaw": 34, "fR.pitch": 0, "aL.swing": -26, "aL.abd": 34, "aL.elbow": 40})
    hold.update({"hR.pitch": 98, "hR.yaw": 0, "hR.roll": 0, "fing_r.curl": 1, "fing_l.curl": .2})        # the fist is round the thread, thumb up
    add("cast_hold", keyed(1.6, [       # leans into a pull that comes and goes
        (0, hold),
        (.4, {"h.z": .095, "h.y": -.122, "hR.z": .87, "hR.y": .035, "hR.x": .0, "chest.yaw": 15, "chest.pitch": 6, "aL.abd": 38, "aL.elbow": 34, "aR.shup": 7}),
        (.8, {"h.z": .065, "h.y": -.104, "hR.z": .82, "hR.y": .065, "hR.x": -.04, "chest.yaw": 11, "chest.pitch": 3, "aL.abd": 33, "aR.shup": 3}),
        (1.2, {"h.z": .085, "h.y": -.117, "hR.z": .855, "hR.y": .045, "hR.x": -.01, "chest.yaw": 14, "chest.pitch": 5, "aL.abd": 36, "aL.elbow": 44, "aR.shup": 6}),
        (1.6, hold)], cb, True, .8))
    add("veil", keyed(.7, [            # gathers low on the right, sweeps both arms round and up, and lets go
        (0, {"h.y": -.012, "aB.swing": -2, "aB.abd": 9, "aB.elbow": 20, "fing_l.curl": .5}),
        (.15, {"fing_l.curl": .3, "h.y": -.17, "h.yaw": -30, "h.pitch": 12, "spine.yaw": -12, "chest.yaw": -22, "spine.pitch": 8, "chest.pitch": 8, "aR.swing": 6, "aR.abd": 40, "aR.elbow": 28, "aL.swing": 46, "aL.abd": -26, "aL.elbow": 30, "aB.hflex": 20, "fL.x": .10, "fR.x": .12,
               "fL.pitch": 0, "head.pitch": 6}),
        (.30, {"h.y": -.08, "h.yaw": 8, "chest.yaw": 8, "spine.yaw": 4, "h.pitch": 2, "chest.pitch": -6, "spine.pitch": -2, "aR.swing": 62, "aR.abd": 52, "aR.elbow": 14, "aL.swing": 50, "aL.abd": 62, "aL.elbow": 16, "aB.shup": 10, "aB.hflex": -16}),
        (.44, {"fing_l.curl": -.1, "h.y": -.02, "h.yaw": 30, "chest.yaw": 24, "spine.yaw": 12, "chest.pitch": -12, "aR.swing": 116, "aR.abd": 34, "aR.elbow": 24, "aL.swing": 40, "aL.abd": 104, "aL.elbow": 14, "aB.shup": 14, "head.pitch": -8}),
        (.7, {"h.y": -.012, "h.yaw": 0, "h.pitch": 0, "spine.yaw": 0, "chest.yaw": 0, "spine.pitch": 0, "chest.pitch": 0, "aB.swing": -2, "aB.abd": 9, "aB.elbow": 20, "aB.shup": 0, "aB.hflex": 14, "fB.x": .05, "head.pitch": -1, "fing_l.curl": .5})], cb, lag=.45))


GROUND_SPEED = {"walk": 2.8, "run": 4.7, "sprint": 6.5, "walk_free": 2.8, "run_free": 4.7, "sprint_free": 6.5, "walk_back": 2.6, "strafe_l": 2.6, "strafe_r": 2.6}


def bake(rig, st, only=None):
    out = {}
    for name, (P, t, loop, drop) in make(rig, st).items():
        if only and name not in only:
            continue
        rots, hips, rep, G, X = evaluate(rig, P, FPS, loop, None, autodrop=drop)
        out[name] = dict(t=t, rot=rots, hips=hips, loop=loop, rep=rep, X=X, G=G, wind=np.stack([P.g("wind." + a) for a in "xyz"], -1), calm=float(P.g("cloth.calm", rig.d.get("calm", 0)).max()))
        if "grip_r.gun" in P:                 # the right hand works the weapon and the weapon stays where it is: its socket leaves the palm
            out[name]["pos"] = {"hand_socket_r": xf.mv(xf.T(G["hand_r"]), X["hand_socket_r"] - X["hand_r"])}
    return out


BODY = ("hips", "spine", "chest", "neck", "head", "shoulder", "upper", "lower", "hand", "foot", "finger")


def settle(rig, S, cl, names=("roll", "slide", "downed", "revive", "dead")):
    """Body-contact clips: raise or lower the hips so the lowest point of the skinned body (cloth excluded) rests on the snow."""
    V, B = [], []
    for v, w in zip(S.v, S.w):
        b, x = max(w.items(), key=lambda a: a[1])
        if b.startswith(BODY):
            V.append(v), B.append(b)
    V, B = np.array(V), np.array(B)
    for n in names:
        if n not in cl:
            continue
        c = cl[n]
        low = np.full(len(c["t"]), 9.0)
        for b in set(B):
            p = V[B == b] - rig.J[b]
            y = c["X"][b][:, 1][:, None] + np.einsum("fk,nk->fn", c["G"][b][:, 1, :], p)
            low = np.minimum(low, y.min(1))
        k = low + .006
        if n == "roll":          # airborne at both ends is fine, under the snow is not
            k = np.minimum(k, 0)
        if c["loop"]:
            k = np.full_like(k, k.min())
        else:
            q = np.pad(k, 3, mode="edge")
            q = np.min(np.stack([np.roll(q, i) for i in (-1, 0, 1)]), 0)
            k = np.convolve(q, np.array([1, 2, 1]) / 4, "same")[3:-3]
        c["hips"] = c["hips"] - np.stack([0 * k, k, 0 * k], -1)
        c["rep"]["settle"] = float(k.min())
